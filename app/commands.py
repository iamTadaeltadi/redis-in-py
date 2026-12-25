import asyncio
from collections import defaultdict
from enum import Enum
import time
from app.resp import NOT_QUEUED, WRITE_COMMANDS, Type, build_resp, queue, OK,PONG
from app.store import lists,last_modified,strings, blpop_waiters
import base64

from app.config import settings

async def cmd_watch(parts, queued, watched_keys , writer):
    if len(queued) > 0:
        return b'-ERR WATCH inside MULTI is not allowed\r\n'
    timee = time.time()
    for key in parts[1:]:
        watched_keys[key] = timee
    return OK


async def cmd_discard(parts, queued, watched_keys , writer):
    if len(queued) > 0:
        queued.clear()
        watched_keys.clear()
        return OK
    return b'-ERR DISCARD without MULTI\r\n'


async def cmd_unwatch(parts, queued, watched_keys , writer):
    watched_keys.clear()
    return OK


async def cmd_ping(parts, queued, watched_keys , writer):
    return PONG


async def cmd_echo(parts, queued, watched_keys , writer):
    return build_resp(Type.BULKSTRING, [parts[1]])


async def cmd_multi(parts, queued, watched_keys , writer):
    queued.append('')
    return OK


async def cmd_set(parts, queued, watched_keys , writer):
    timee = time.time()
    if len(parts) > 4 and parts[3].upper() == b'PX':
        strings[parts[1]] = (parts[2], timee + int(parts[4]) / 1000)
    elif len(parts) > 4 and parts[3].upper() == b'EX':
        strings[parts[1]] = (parts[2], timee + int(parts[4]))
    else:
        strings[parts[1]] = (parts[2], float("inf"))
    last_modified[parts[1]] = timee
    return OK


async def cmd_get(parts, queued, watched_keys , writer):
    arg = strings.get(parts[1])
    if arg and arg[1] > time.time():
        return b'$' + str(len(arg[0])).encode() + b'\r\n' + arg[0] + b'\r\n'
    strings.pop(parts[1], None)
    return b'$-1\r\n'


async def cmd_incr(parts, queued, watched_keys , writer):
    val = strings.get(parts[1], (b'0', float("inf")))
    count = val[0]
    if not count.isdigit():
        return b'-ERR value is not an integer or out of range\r\n'
    strings[parts[1]] = (str(int(count) + 1).encode(), val[1])
    last_modified[parts[1]] = time.time()
    return build_resp(Type.INT, [], True, int(count) + 1)


async def cmd_rpush(parts, queued, watched_keys , writer):
    key = parts[1]
    for item in parts[2:]:
        lists[key].append(item)
    res = build_resp(Type.INT, [], True, len(lists[key]))
    while blpop_waiters[key] and lists[key]:
        blpop_waiters[key].pop(0).set_result(lists[key].pop(0))
    last_modified[key] = time.time()
    return res

async def cmd_lpush(parts, queued, watched_keys , writer):
    key = parts[1]
    for item in parts[2:]:
        lists[key].insert(0, item)
    last_modified[key] = time.time()
    res = build_resp(Type.INT, [], True, len(lists[key]))
    while blpop_waiters[key] and lists[key]:
            blpop_waiters[key].pop(0).set_result(lists[key].pop(0))
    return res


async def cmd_llen(parts, queued, watched_keys , writer):
    return build_resp(Type.INT, [], True, len(lists[parts[1]]))


async def cmd_lpop(parts, queued, watched_keys , writer):
    key = parts[1]
    if len(lists[key]) == 0:
        return build_resp(Type.BULKSTRING, [])
    count = min(int(parts[2]), len(lists[key])) if len(parts) > 2 else 0
    last_modified[key] = time.time()
    if count == 0:
        return build_resp(Type.BULKSTRING, [lists[key].pop(0)])
    popped = [lists[key].pop(0) for _ in range(count)]
    return build_resp(Type.ARRAY, popped)


def clear(settings):
    # settings['global'].clear()
    settings['offset'] += 37

async def cmd_wait(parts, queued, watched_keys , writer):
    ta  = [b'REPLCONF' , b'GETACK' , b'*']
    try:
        timeout_ms = int(parts[2])/1000
        start = time.monotonic()
        count = 0
        target = settings['offset']
       
       
        for i in settings['global']:
            if target <= settings['global'][i]:
                count +=1
        if count >= int(parts[1]):
            return  build_resp(Type.INT, [], True, count)

            
        for i in list(settings['replicas']):
            try:
                i.write(build_resp(Type.ARRAY, ta))
                await i.drain()
            except:
                del settings['global'][i]
                settings['replicas'].remove(i)

      

        while time.monotonic() - start <= timeout_ms:
            await asyncio.sleep(0.001) 
            count = 0
            for i in settings['global']:
                if target <= settings['global'][i]:
                    count +=1
            if count >= int(parts[1]):
                settings['offset'] += 37
                return  build_resp(Type.INT, [], True, count)
        settings['offset'] += 37
    
        return build_resp(Type.INT, [], True, count) 
    except Exception as e:
        # print('error',repr(e))
        res = b'-ERR invalid arguments\r\n'
        return res

async def cmd_lrange(parts, queued, watched_keys , writer):
    element = lists[parts[1]]
    first = int(parts[2])
    last = int(parts[3])
    if first < 0:
        first = max(len(element) + first, 0)
    if last < 0:
        last = max(len(element) + last, 0)
    items = [element[i] for i in range(first, min(len(element), last + 1))]
    return build_resp(Type.ARRAY, items, emptycaseNull=False)


async def cmd_blpop(parts, queued, watched_keys , writer):
    key = parts[1]
    timee = float(parts[2]) if len(parts) > 2 else None
    if timee == 0:
        timee = None
    if lists[key]:
        val = lists[key].pop(0)
        last_modified[key] = time.time()
        return build_resp(Type.ARRAY, [key, val])
    fut = asyncio.get_running_loop().create_future()
    blpop_waiters[key].append(fut)
    try:
        val = await asyncio.wait_for(fut, timee)
    except asyncio.TimeoutError:
        if fut in blpop_waiters[key]:
            blpop_waiters[key].remove(fut)
        return build_resp(Type.ARRAY, [])
    last_modified[key] = time.time()
    return build_resp(Type.ARRAY, [key, val])



async def cmd_info(parts, respone, watched_keys, writer):
    # print("ssss")
    res = build_resp(Type.BULKSTRING, [b'role:' + settings['role'].encode() + b'\r\n' +  b'master_replid:' + settings['replid'].encode() + b'\r\n' + b'master_repl_offset:'  + str(settings['offset']).encode()])
    return res


async def cmd_replicate(parts, respone, watched_keys, writer):
    if [b'REPLCONF', b'listening-port'] == parts[0:2]:
         settings['global'][writer] = 0
         return OK
    elif len(parts) == 3 and parts[-1].isdigit() and settings['role'] == 'master' and parts[1] == b'ACK':
        addr, port = writer.get_extra_info('peername')
        settings['global'][writer] = int(parts[-1])
    elif parts[-1] ==b'*':
        res =  build_resp(Type.ARRAY, [b'REPLCONF' , b'ACK', str(int(settings['offset'])).encode()])
        return res
    else:
        return OK

async def cmd_sync(parts, respone, watched_keys, writer):
    try:
        EMPTY_RDB = base64.b64decode(
        "UkVESVMwMDEx+glyZWRpcy12ZXIFNy4yLjD6CnJlZGlzLWJpdHPAQPoFY3RpbWXCbQi8ZfoIdXNlZC1tZW3CsMQQAPoIYW9mLWJhc2XAAP/wbjv+wP9aog=="
    )
        res = b'+FULLRESYNC ' +  settings['replid'].encode() + b' 0' + b'\r\n'
        res += b'$' + str(len(EMPTY_RDB)).encode() + b'\r\n' + EMPTY_RDB
        settings['replicas'].add(writer)
        return res
    except Exception as e:
        print(e, 'asdadsd')
        res = b'-ERR \r\n'
        return res



async def send_to_replicas(parts):
   
    res = build_resp(Type.ARRAY, parts)

    for i in list(settings['replicas']):
        try:
            i.write(res)
            await i.drain()
        except:
            del settings['global'][i]
            settings['replicas'].remove(i)
   



    for part in parts:
        settings['offset'] += len(part) +len(str(len(part))) + 5 
    
    settings['offset'] += len(str(len(parts))) + 3
    settings['last_write'] = time.monotonic()


async def response(parts, respone, watched_keys, writer):
    try:
        if len(respone) > 0 and parts[0].upper() not in  NOT_QUEUED:
            respone.append(parts)
            return queue
        # print("sega1", res)
        res = await COMMANDS[parts[0].upper()](parts, respone, watched_keys, writer)
        # print("sega", res)

        if parts[0].upper() in WRITE_COMMANDS and settings['role'] == 'master' and res and res[0:1] != b'-':
            if parts[0].upper() == b'BLPOP':
                if  res[0:5]  !=  b'*-1\r\n':
                    await send_to_replicas([ b"LPOP", parts[1]])
                return res
            
            
            await send_to_replicas(parts)
        return res  
    except:
        return b'-ERR unknown command\r\n'

async def cmd_exec(parts, queued, watched_keys , writer):
    if len(queued) == 0:
        res = b'-ERR EXEC without MULTI\r\n'

    elif len(queued) == 1:
        res = build_resp(Type.ARRAY,[],emptycaseNull=False)
    else:
        for wached_key, timee in watched_keys.items():
            if wached_key in last_modified and timee  < last_modified[wached_key]:
                res = build_resp(Type.ARRAY,[], emptycaseNull=True)
                break 
        else:
            res = b'*' + str(len(queued)-1).encode() + b'\r\n'
            for i in range(1, len(queued)):
                res += await response(queued[i], [], watched_keys,writer)
    queued.clear()
    watched_keys.clear()
    return res 
    

COMMANDS = {
    b'WAIT':cmd_wait, 
    b'PSYNC':cmd_sync,
    b'REPLCONF':cmd_replicate,
     b'INFO': cmd_info,
    b'PING': cmd_ping,
    b'ECHO': cmd_echo,
    b'SET': cmd_set,
    b'GET': cmd_get,
    b'INCR': cmd_incr,
    b'RPUSH': cmd_rpush,
    b'LPUSH': cmd_lpush,
    b'LLEN': cmd_llen,
    b'LPOP': cmd_lpop,
    b'LRANGE': cmd_lrange,
    b'BLPOP': cmd_blpop,
    b'MULTI': cmd_multi,
    b'WATCH': cmd_watch,
    b'DISCARD': cmd_discard,
    b'UNWATCH': cmd_unwatch,
     b'EXEC': cmd_exec,
}


