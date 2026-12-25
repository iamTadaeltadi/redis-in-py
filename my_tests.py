import base64
import os
import re
import socket
import subprocess
import sys
import time

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
ONLY = sys.argv[2:]
RDB = base64.b64decode("UkVESVMwMDEx+glyZWRpcy12ZXIFNy4yLjD6CnJlZGlzLWJpdHPAQPoFY3RpbWXCbQi8ZfoIdXNlZC1tZW3CsMQQAPoIYW9mLWJhc2XAAP/wbjv+wP9aog==")


def enc(*args):
    out = b'*%d\r\n' % len(args)
    for a in args:
        a = a if isinstance(a, bytes) else str(a).encode()
        out += b'$%d\r\n' % len(a) + a + b'\r\n'
    return out


def start(port, extra=()):
    log = open(os.path.join(ROOT, f'test_server_{port}.log'), 'w')
    p = subprocess.Popen([sys.executable, '-u', '-m', 'app.main', '--port', str(port), *extra],
                         cwd=ROOT, stdout=log, stderr=log)
    if extra:
        return p
    for _ in range(60):
        try:
            socket.create_connection(('localhost', port)).close()
            return p
        except OSError:
            time.sleep(0.05)
    raise RuntimeError(f'server on {port} did not start, see test_server_{port}.log')


def conn(port):
    return socket.create_connection(('localhost', port))


def read(s, wait=0.4):
    s.settimeout(wait)
    out = b''
    try:
        while True:
            d = s.recv(65536)
            if not d:
                break
            out += d
    except socket.timeout:
        pass
    return out


def fake_replica(port):
    s = conn(port)
    for cmd in [enc('PING'), enc('REPLCONF', 'listening-port', '7000'), enc('REPLCONF', 'capa', 'psync2')]:
        s.sendall(cmd)
        read(s, 0.2)
    s.sendall(enc('PSYNC', '?', '-1'))
    read(s, 0.3)
    return s


def master_offset(port):
    c = conn(port)
    c.sendall(enc('INFO', 'replication'))
    r = read(c, 0.3)
    c.close()
    m = re.search(rb'master_repl_offset:(\d+)', r)
    return int(m.group(1)) if m else None


def fake_master(port):
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(('localhost', port))
    srv.listen()
    return srv


def handshake_as_master(m):
    m.settimeout(3)
    m.recv(1024)
    m.sendall(b'+PONG\r\n')
    m.recv(1024)
    m.sendall(b'+OK\r\n')
    m.recv(1024)
    m.sendall(b'+OK\r\n')
    m.recv(1024)


def t1():
    p = start(7101)
    try:
        r = fake_replica(7101)
        c = conn(7101)
        c.sendall(enc('MULTI') + enc('SET', 'a', '1') + enc('EXEC'))
        read(c)
        got = read(r)
        off = master_offset(7101)
        return off == len(got), f'expected master offset {len(got)} (bytes replica received), got {off}'
    finally:
        p.kill()


def t2():
    p = start(7102)
    try:
        r = fake_replica(7102)
        c = conn(7102)
        c.sendall(enc('SET', 'a', '1') + enc('MULTI'))
        read(c)
        got = read(r)
        off = master_offset(7102)
        return off == len(got), f'expected master offset {len(got)} (bytes replica received), got {off}'
    finally:
        p.kill()


def t3():
    p = start(7103)
    try:
        r = fake_replica(7103)
        c = conn(7103)
        for cmd in [enc('MULTI'), enc('SET', 'a', '1'), enc('EXEC')]:
            c.sendall(cmd)
            read(c, 0.2)
        read(r, 0.3)
        c.sendall(enc('WAIT', '1', '500'))
        got = read(r, 0.3)
        reply = read(c, 0.8)
        return b'GETACK' in got, f'expected replica to receive GETACK, replica got {got!r}, WAIT replied {reply!r}'
    finally:
        p.kill()


def t4():
    p = start(7104)
    try:
        r = fake_replica(7104)
        c = conn(7104)
        c.sendall(enc('SET', 'k', 'abc'))
        read(c, 0.2)
        read(r, 0.3)
        c.sendall(enc('INCR', 'k'))
        rep = read(c, 0.3)
        got = read(r, 0.3)
        return b'INCR' not in got, f'client got {rep!r}; expected nothing sent to replica, replica got {got!r}'
    finally:
        p.kill()


def t5():
    p = start(7105)
    try:
        r = fake_replica(7105)
        c = conn(7105)
        c.sendall(enc('SET', 'a', '1'))
        read(c, 0.2)
        read(r, 0.3)
        c.sendall(enc('WAIT', '2', '800'))
        time.sleep(0.2)
        read(r, 0.2)
        r.sendall(enc('REPLCONF', 'ACK', '31'))
        r.sendall(enc('REPLCONF', 'ACK', '31'))
        reply = read(c, 1.2)
        return reply == b':1\r\n', f'1 replica connected, sends ACK twice, WAIT 2 800: expected :1, got {reply!r}'
    finally:
        p.kill()


def t6():
    p = start(7106)
    try:
        c = conn(7106)
        c.sendall(enc('SET', 'a', '1'))
        read(c, 0.2)
        c.sendall(enc('WAIT', 'x', 'y'))
        reply = read(c, 0.8)
        return reply.startswith(b'-'), f'WAIT x y: expected an error reply (-ERR ...), got {reply!r}'
    finally:
        p.kill()


def t7():
    p = start(7107)
    try:
        c = conn(7107)
        c.sendall(enc('INFO', 'replication'))
        info = read(c, 0.3)
        return b'\r\nmaster_repl_offset:' in info, f'expected a line "master_repl_offset:", got {info!r}'
    finally:
        p.kill()


def t8():
    srv = fake_master(7200)
    p = start(7201, ('--replicaof', 'localhost 7200'))
    try:
        m, _ = srv.accept()
        handshake_as_master(m)
        m.sendall(b'+FULLRESYNC ' + b'a' * 40 + b' 0\r\n' + b'$%d\r\n' % len(RDB) + RDB)
        time.sleep(0.3)
        cmd = enc('SET', 'split', 'yes')
        m.sendall(cmd[:10])
        time.sleep(0.3)
        m.sendall(cmd[10:])
        time.sleep(0.3)
        m.sendall(enc('REPLCONF', 'GETACK', '*'))
        ack = read(m, 0.6)
        cl = conn(7201)
        cl.sendall(enc('GET', 'split'))
        g = read(cl, 0.4)
        want_ack = enc('REPLCONF', 'ACK', str(len(cmd)))
        ok = g == b'$3\r\nyes\r\n' and ack == want_ack
        return ok, f'SET sent in 2 pieces: expected GET split -> $3 yes and ACK {len(cmd)}; got GET {g!r}, ACK {ack!r}'
    finally:
        p.kill()
        srv.close()


def t9():
    p = start(7109)
    try:
        r = fake_replica(7109)
        c = conn(7109)
        c.sendall(enc('BLPOP', 'q', '0.1'))
        read(c, 0.4)
        got = read(r, 0.3)
        return b'BLPOP' not in got, f'expected BLPOP not sent to replica as BLPOP, replica got {got!r}'
    finally:
        p.kill()


def t10():
    srv = fake_master(7300)
    p = start(7301, ('--replicaof', 'localhost 7300'))
    try:
        m, _ = srv.accept()
        handshake_as_master(m)
        head = b'+FULLRESYNC ' + b'a' * 40 + b' 0\r\n' + b'$%d\r\n' % len(RDB)
        m.sendall(head + RDB[:40])
        time.sleep(0.3)
        m.sendall(RDB[40:])
        time.sleep(0.3)
        cmd = enc('SET', 'after', 'rdb')
        m.sendall(cmd)
        time.sleep(0.3)
        m.sendall(enc('REPLCONF', 'GETACK', '*'))
        ack = read(m, 0.6)
        cl = conn(7301)
        cl.sendall(enc('GET', 'after'))
        g = read(cl, 0.4)
        want_ack = enc('REPLCONF', 'ACK', str(len(cmd)))
        ok = g == b'$3\r\nrdb\r\n' and ack == want_ack
        return ok, f'RDB split in 2 reads: expected GET after -> $3 rdb and ACK {len(cmd)}; got GET {g!r}, ACK {ack!r}'
    finally:
        p.kill()
        srv.close()


TESTS = [
    ('T1', 'pipelined MULTI+SET+EXEC: master offset', t1),
    ('T2', 'pipelined SET+MULTI: master offset', t2),
    ('T3', 'WAIT after EXEC sends GETACK', t3),
    ('T4', 'failed INCR is not propagated', t4),
    ('T5', 'one replica is counted once', t5),
    ('T6', 'WAIT with bad args gets a reply', t6),
    ('T7', 'INFO format', t7),
    ('T8', 'replica: command split across reads', t8),
    ('T9', 'BLPOP is not propagated as BLPOP', t9),
    ('T10', 'replica: RDB split across reads', t10),
]

if __name__ == '__main__':
    passed = 0
    selected = [t for t in TESTS if not ONLY or t[0] in ONLY]
    for code, name, fn in selected:
        try:
            ok, detail = fn()
        except Exception as e:
            ok, detail = False, f'test crashed: {e!r}'
        print(f'[{code}] {"PASS" if ok else "FAIL"}  {name}')
        if not ok:
            print(f'       {detail}')
        passed += ok
    print(f'\n{passed}/{len(selected)} passed. Server logs: test_server_<port>.log in {ROOT}')
    sys.exit(0 if passed == len(selected) else 1)
