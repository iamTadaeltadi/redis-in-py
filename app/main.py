import socket  # noqa: F401
import asyncio
import time
from collections import defaultdict
from enum import Enum

ans = {}
listt = defaultdict(list)
shelf =  defaultdict(list)
xxxx = {}
OK = b'+OK\r\n'
PONG = b'+PONG\r\n'
queue = b'+QUEUED\r\n'
class Type(Enum):
    BULKSTRING = 'bulk_string'
    STRING = 'string'
    ARRAY = 'array'
    INT = 'int'

# def parser(bytes:bytes):
#     datas= bytes.split(b'\r\n')
#     if datas and datas[-1] != b'':
#         return []
#     datas =datas[:-1]
   
#     ans = [[]]
#     count = 0
#     for i in range(len(datas)):
      
#         if ((count ==0 or count ==1) or count %2 ==1):
#             if b'*' in datas[i]:
#                 count = 0
#                 if len(ans[-1]) != 0:
#                     ans.append([])
#         if  not ((count ==0 or count ==1) or count %2 ==1):
#                 ans[-1].append(datas[i])
#         count +=1
#     if 0 == len(ans[0]):
#         return []
#     return ans

def parser(bytes:bytes):

    n = len(bytes)
    result = []

    c = 0
    while c < n:
        if bytes[c] == '*':
            s = int(bytes[c+1])
            result.append([])
            for i in range(s):
                result[-1].append(bytes[c+2 + i])
            c= c +2 + s




def enc(*args):
    out = b'*' + str(len(args)).encode() + b'\r\n'
    for a in args:
        out += b'$' + str(len(a)).encode() + b'\r\n' + a + b'\r\n'
    return out


cases = [
    ("PING", enc(b'PING'), [[b'PING']], b''),
    ("SET foo bar", enc(b'SET', b'foo', b'bar'), [[b'SET', b'foo', b'bar']], b''),
    ("SET with px", enc(b'SET', b'k', b'v', b'px', b'100'),
        [[b'SET', b'k', b'v', b'px', b'100']], b''),
    ("lowercase command", enc(b'ping'), [[b'ping']], b''),
    # ("argument that is a command word", enc(b'ECHO', b'PING'), [[b'ECHO', b'PING']], b''),
    # ("argument with a space", enc(b'ECHO', b'hello world'), [[b'ECHO', b'hello world']], b''),
    # ("transaction in one read", enc(b'MULTI') + enc(b'INCR', b'n') + enc(b'EXEC'),
    #     [[b'MULTI'], [b'INCR', b'n'], [b'EXEC']], b''),
    # ("value containing \\r\\n", enc(b'ECHO', b'a\r\nbc'), [[b'ECHO', b'a\r\nbc']], b''),
    # ("empty value", enc(b'ECHO', b''), [[b'ECHO', b'']], b''),
    # ("value that looks like a header", enc(b'ECHO', b'*1'), [[b'ECHO', b'*1']], b''),
    # ("value that looks like a length", enc(b'ECHO', b'$3'), [[b'ECHO', b'$3']], b''),
    # ("cut in the middle of a value", b'*2\r\n$4\r\nECHO\r\n$3\r\nhe',
    #     [], b'*2\r\n$4\r\nECHO\r\n$3\r\nhe'),
    # ("cut after the command name", b'*2\r\n$4\r\nECHO\r\n',
    #     [], b'*2\r\n$4\r\nECHO\r\n'),
    # ("cut after a length line", b'*2\r\n$4\r\nECHO\r\n$3\r\n',
    #     [], b'*2\r\n$4\r\nECHO\r\n$3\r\n'),
    # ("cut inside the header", b'*2\r', [], b'*2\r'),
    # ("one complete, one cut", enc(b'PING') + b'*2\r\n$4\r\nEC',
    #     [[b'PING']], b'*2\r\n$4\r\nEC'),
    # ("empty input", b'', [], b''),
]

passed = 0
for n, (name, inp, exp_cmds, exp_left) in enumerate(cases, 1):
    got_cmds, got_left = parser(inp)
    if got_cmds == exp_cmds and got_left == exp_left:
        passed += 1
        print(f"{n:2} PASS  {name}")
    else:
        print(f"{n:2} FAIL  {name}")
        print(f"      input:     {inp}")
        print(f"      commands:  got {got_cmds}  expected {exp_cmds}")
        print(f"      leftover:  got {got_left}  expected {exp_left}")


reads = [b'*2\r\n$4\r\nECHO\r\n$3\r\nhe', b'y\r\n*1\r\n$4\r\nPI', b'NG\r\n']
expected = [[], [[b'ECHO', b'hey']], [[b'PING']]]

buffer = b''
split_ok = True
for i, chunk in enumerate(reads):
    cmds, buffer = parser(buffer + chunk)
    if cmds != expected[i]:
        split_ok = False
        print(f"   FAIL  split read {i + 1}: got {cmds}  expected {expected[i]}")
if split_ok and buffer == b'':
    passed += 1
    print(f"{len(cases) + 1:2} PASS  command split across three reads")
elif split_ok:
    print(f"{len(cases) + 1:2} FAIL  leftover not empty at the end: {buffer}")

print(f"\n{passed} of {len(cases) + 1} passed")




# def build_resp(type:Type, contents, emptycaseNull = True, length = 0) -> bytes:
        
#     if type == Type.ARRAY:
#         if len(contents) == 0 and emptycaseNull == True:
#             return b'*' + b'-1' + b'\r\n'
#         elif len(contents) == 0 and emptycaseNull == False:
#                 return b'*0\r\n'
#         else:
#              res =  b'*' + str(len(contents)).encode() + b'\r\n'
#              for i in range(len(contents)):
#                  res += ( b'$' + str(len(contents[i])).encode() + b'\r\n' + contents[i] + b'\r\n' )
#              return res
#     elif type == Type.INT:
#        res = b':' + str(length).encode() + b'\r\n'
#        return res 

#     elif type == Type.BULKSTRING:
#         if len(contents) == 0 :
#             return b'$-1\r\n'
#         else:
#             res = b''
#             for i in range(len(contents)):
#                 res += b'$' + str(len(contents[i])).encode() +  b'\r\n' + contents[i] + b'\r\n' 
#             return res


# async def respone(parts, queued, watched_keys):
#     cmd = parts[0]

#     if cmd.upper() == b'WATCH':
#         if len(queued) >0:
#             res =b'-ERR WATCH inside MULTI is not allowed\r\n'
#         else:
#             res = OK
#             timee = time.time()
#             for i in range(1,len(parts)):
#                 watched_keys[parts[i]] = timee
#     elif cmd.upper() == b'DISCARD':
#         if len(queued) > 0:
#             res = b'+OK\r\n'
#             queued.clear()
#             watched_keys.clear()
#         else:
#             res = b'-ERR DISCARD without MULTI\r\n'

#     elif len(queued) > 0  :
#         queued.append(parts)
#         # if  cmd.upper() == b'SET':
#         #     xxxx[parts[1]] = time.time()
      
#         res = queue

#     elif cmd.upper() == b'UNWATCH':
#         watched_keys.clear()
#         res = OK

#     elif cmd.upper() == b'BLPOP':
#             key = parts[1]
#             timee = (float(parts[2]) if len(parts)> 2 else None)  
#             if timee == 0:
#                 timee = None
#             if listt[key]:
#                 val = listt[key].pop(0)
#                 res = build_resp(Type.ARRAY, [key,val])
#             else:
#                 res = b''
#                 try:
#                     fut = asyncio.get_running_loop().create_future()
#                     shelf[key].append(fut)
#                     val = await asyncio.wait_for(fut, timee)
#                     res = build_resp(Type.ARRAY, [key,val])
#                 except asyncio.TimeoutError:
#                     res = build_resp(Type.ARRAY, [])
#             xxxx[parts[1]] = time.time()

#     elif  cmd.upper() == b'RPUSH':
#         key = parts[1]
#         for i in range(2,len(parts)):
#             listt[key].append(parts[i])

#         res = build_resp(Type.INT,[],True, len(listt[key]))
        
#         while shelf[key] and listt[key]:
#             shelf[key].pop(0).set_result(listt[key].pop(0))

#         xxxx[parts[1]] = time.time()
            
#     elif  cmd.upper() == b'LPUSH':
#         key = parts[1]
#         for i in range(2,len(parts)):
#             listt[key].insert(0,parts[i])
#         res = build_resp(Type.INT,[], True, len(listt[key]))
#         xxxx[key] = time.time()

#     elif  cmd.upper() == b'LLEN':
#         key = parts[1]
#         res = build_resp(Type.INT, [], True, len(listt[key]))
#     elif  cmd.upper() == b'LPOP':
#         key = parts[1]
#         res = b''
#         count = min(int(parts[2]), len(listt[key])) if len(parts) >2 else 0
#         aaa = []

#         if len(listt[key]) ==0:
#             res = build_resp(Type.BULKSTRING, [])
#         elif count == 0:
#             x = listt[key].pop(0)
#             res = build_resp(Type.BULKSTRING, [x])
#         else:
#             for i in range(count):
#                 x = listt[key].pop(0)
#                 aaa.append(x)
#             res = build_resp(Type.ARRAY,  aaa)
#         xxxx[key] = time.time()
        
#     elif  cmd.upper() == b'LRANGE':
#         element = listt[parts[1]]
#         first = int(parts[2])
#         last = int(parts[3])
#         if first < 0:
#             first = -first 
#             first = max(len(element) - first, 0)
#         if last < 0:
#             last = -last 
#             last = max(len(element) - last,0)
#         x = []
#         for i in range(first, min(len(element), last +1)):
#             x.append(element[i])

#         res = build_resp(Type.ARRAY, x, emptycaseNull=False)

#     elif  cmd.upper() == b'SET':
#         timee = time.time()
#         if len(parts)> 4 and parts[3] == b'PX':
#             times = timee +int( parts[4])/1000
#             ans[parts[1]] = (parts[2], times)
#         elif  len(parts)> 4  and parts[3] == b'EX':
#             times = timee+int( parts[4])
#             ans[parts[1]] = (parts[2], times)
#         else:
#             ans[parts[1]] = (parts[2], float("inf"))
#         res = OK
#         xxxx[parts[1]] = timee

#     elif cmd.upper() == b'GET':
#         arg = ans.get(parts[1], None)
#         res = b''
#         if arg and arg[1] > time.time():
#             res = b'$' + str(len(arg[0])).encode() + b'\r\n' + arg[0] + b'\r\n'
#         else:
#             res = b'$' + '-1'.encode() + b'\r\n'
#             del ans[arg]
            
#     elif cmd.upper() == b'ECHO':
#         arg = parts[1]
#         res = build_resp(Type.BULKSTRING, [arg])
        
#     elif cmd.upper() == b'MULTI':
#         queued.append('')
#         res = OK
        
#     elif cmd.upper() == b'INCR':
#         val = ans.get(parts[1],(b'0',float("inf")))
#         count =  val[0]
#         if not count.isdigit():
#             res = b'-ERR value is not an integer or out of range\r\n'
#         else:
#             timee = val[1]
#             ans[parts[1]] = ((str(int(count)+1).encode()),timee)
#             res = build_resp(Type.INT,[], True, int(count)+1)
#             xxxx[parts[1]] = time.time()


#     else:
#         res = PONG


#     return res


# async def handler(reader, writer):
#     queued = []
#     watched_keys = {}

#     while True:
#         data = await reader.read(1024)
#         res = b''
#         if not data:
#             break
#         commands = parser(data)

#         for index in range(len(commands)):
#             if  commands[index][0].upper() == b'EXEC':
#                 if len(queued) == 0:
#                     res = b'-ERR EXEC without MULTI\r\n'
#                     queued = []
#                     watched_keys.clear()


#                 elif len(queued) == 1:
#                     res = build_resp(Type.ARRAY,[],emptycaseNull=False)
#                     queued = []
#                     watched_keys.clear()

#                 else:
#                     for wached_key, timee in watched_keys.items():
#                         if wached_key in xxxx and timee  < xxxx[wached_key]:
#                             res = build_resp(Type.ARRAY,[], emptycaseNull=True)
#                             break 
#                     else:
#                         res = b'*' + str(len(queued)-1).encode() + b'\r\n'
#                         for i in range(1, len(queued)):
#                             res += await respone(queued[i], [], watched_keys)
#                     queued = []
#                     watched_keys.clear()
                
#             else:
#                 res = await respone(commands[index], queued, watched_keys)


#             writer.write(res)
#             await writer.drain()   

#     writer.close()
    
 
# async def main():

#     server = await asyncio.start_server(handler,'localhost', 6379)

#     async with server:
#         await server.serve_forever()



# if __name__ == "__main__":
#     asyncio.run(main())
