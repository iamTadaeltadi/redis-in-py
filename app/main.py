import socket  # noqa: F401
import asyncio
import time
from collections import defaultdict
ans = {}
listt = defaultdict(list)
shelf =  defaultdict(list)
from enum import Enum

OK = b'+OK\r\n'
PONG = b'+PONG\r\n'
queue = b'+QUEUED\r\n'
class Type(Enum):
    BULKSTRING = 'bulk_string'
    STRING = 'string'
    ARRAY = 'array'
    INT = 'int'
    
commands = {
    b'PING',
    b'ECHO',
    b'SET',
    b'GET',
    b'RPUSH',
    b'LPUSH',
    b'LLEN',
    b'LPOP',
    b'LRANGE',
    b'BLPOP',
    b'INCR',
}

def parser(bytes:bytes):
    datas= bytes.split(b'\r\n')
    if datas and datas[-1] != b'':
        return []

    datas =datas[:-1]
   
    ans = [[]]
    count = 0
    for i in range(len(datas)):
        if ((count ==0 or count ==1) or count %2 ==1):
            if b"*" in datas[i]:
                count = 0
                if len(ans[-1]) != 0:
                    ans.append([])
        if datas[i].upper() in commands and  ((count ==0 or count ==1) or count %2 ==1):
            if len(ans[-1]) != 0:
                ans.append([])
            ans[-1].append(datas[i])
            count = 1
            continue
        else:
            if  not ((count ==0 or count ==1) or count %2 ==1):
                ans[-1].append(datas[i])
        count +=1
    if 0 == len(ans[0]):
        return []
    return ans







def build_resp(type:Type, contents, emptycaseNull = True, length = 0) -> bytes:
        
    if type == Type.ARRAY:
        if len(contents) == 0 and emptycaseNull == True:
            return b'*' + b'-1' + b'\r\n'
        if len(contents) == 0 and emptycaseNull == False:
                return b'*0\r\n'
        else:
             res =  b'*' + str(len(contents)).encode() + b'\r\n'
             for i in range(len(contents)):
                 res +=( b'$' + str(len(contents[i])).encode() + b'\r\n' + contents[i] + b'\r\n' )
             return res
    if type == Type.INT:
       res = b':' + str(length).encode() + b'\r\n'
       return res 

    if type == Type.BULKSTRING:
        if len(contents) == 0 :
            return b'$-1\r\n'
    
        else:
            res = b''
            for i in range(len(contents)):
                res += b'$' + str(len(contents[i])).encode() +  b'\r\n' + contents[i] + b'\r\n' 
            return res



async def handler(reader, writer):
    queued = []
    while True:
        data = await reader.read(1024)
        queueList= []
        execed = False
        if not data:
            break
        ss = parser(data)
        if len(ss) ==1 and ss[0][0] ==  b'EXEC':
            if len(queued) ==0:
                writer.write(b'-ERR EXEC without MULTI\r\n')
                continue
            ss = queued[1:][:]
            queued = []
            execed = True
            if len(ss) ==0:
                writer.write(build_resp(Type.ARRAY,[],emptycaseNull=False))
                continue
            

        for i in range(len(ss)):
            cmd = ss[i][0]
            parts = ss[i]
            # print("asdad",parts)

            if len(queued) > 0:
                queued.append(parts)
                writer.write(queue)

            elif cmd.upper() == b'BLPOP':
                key = parts[1]
                timee = (float(parts[2]) if len(parts)> 2 else None)  
                if timee == 0:
                    timee = None

                if listt[key]:
                    val = listt[key].pop(0)
                else:
                    try:
                        fut = asyncio.get_running_loop().create_future()
                        shelf[key].append(fut)
                        val = await asyncio.wait_for(fut, timee)
                    except asyncio.TimeoutError:
                        res = build_resp(Type.ARRAY, [])
                        if not execed:
                            writer.write(res) 
                        else:
                            queueList.append(res)
                        continue

                res = build_resp(Type.ARRAY, [key,val])
                if not execed:
                    writer.write(res)
                else:
                    queueList.append(res)

            elif  cmd.upper() == b'RPUSH':
                key = parts[1]
                for i in range(2,len(parts)):
                    listt[key].append(parts[i])

                res = build_resp(Type.INT,[],True, len(listt[key]))
                
                if not execed:
                    writer.write(res)
                else:
                    queueList.append(res)

                while shelf[key] and listt[key]:
                    shelf[key].pop(0).set_result(listt[key].pop(0))
                    
            elif  cmd.upper() == b'LPUSH':
                key = parts[1]
                for i in range(2,len(parts)):
                    listt[key].insert(0,parts[i])
                res = build_resp(Type.INT,[], True, len(listt[key]))
                if not execed:
                    writer.write(res)
                else:
                    queueList.append(res)

            elif  cmd.upper() == b'LLEN':
                key = parts[1]
                res = build_resp(Type.INT, [], True, len(listt[key]))
                if not execed:
                    writer.write(res)
                else:
                    queueList.append(res)
            elif  cmd.upper() == b'LPOP':
                key = parts[1]
                if len(listt[key]) ==0:
                    res = build_resp(Type.BULKSTRING, [])
                    if not execed:
                        writer.write(res)
                    else:
                        queueList.append(res)
                    continue
                count = min(int(parts[2]), len(listt[key])) if len(parts) >2 else 0
                if count == 0:
                    x = listt[key].pop(0)
                    res = build_resp(Type.BULKSTRING, [x])
                    if not execed:
                        writer.write(res)
                    else:
                        queueList.append(res)
                    continue
                aaa = []
                for i in range(count):
                    x = listt[key].pop(0)
                    aaa.append(x)
                res = build_resp(Type.ARRAY,  aaa)
                if not execed:
                    writer.write(res)
                else:
                    queueList.append(res)
            elif  cmd.upper() == b'LRANGE':
                element = listt[parts[1]]
                first = int(parts[2])
                last = int(parts[3])
                if first < 0:
                    first = -first 
                    first = max(len(element) - first, 0)
                if last < 0:
                    last = -last 
                    last = max(len(element) - last,0)
                x = []
                for i in range(first, min(len(element), last +1)):
                    x.append(element[i])

                res = build_resp(Type.ARRAY, x, emptycaseNull=False)
                if not execed:  
                    writer.write(res)
                else:
                    queueList.append(res)

            elif  cmd.upper() == b'SET':
                if len(parts)> 4 and parts[3] == b'PX':
                    times = time.time() +int( parts[4])/1000
                    ans[parts[1]] = (parts[2], times)
                elif  len(parts)> 4  and parts[3] == b'EX':
                    times = time.time() +int( parts[4])
                    ans[parts[1]] = (parts[2], times)
                else:
                    ans[parts[1]] = (parts[2], float("inf"))
                if not execed:  
                    writer.write(OK)
                else:
                    queueList.append(OK)

            elif cmd.upper() == b'GET':
                arg = ans.get(parts[1], None)
                res = b''
                if arg and arg[1] > time.time():
                    res = b'$' + str(len(arg[0])).encode() + b'\r\n' + arg[0] + b'\r\n'
                else:
                    res = b'$' + '-1'.encode() + b'\r\n'
                if not execed:
                    writer.write(res)
                else:
                    queueList.append(res)
                    
            elif cmd.upper() == b'ECHO':
                arg = parts[1]
                x = build_resp(Type.BULKSTRING, [arg])
                if not execed:
                    writer.write(x)
                else:
                    queueList.append(x)
            elif cmd.upper() == b'MULTI':
                queued.append('')
                if not execed:
                    writer.write(OK)
                else:
                    queueList.append(OK)
                        
            elif cmd.upper() == b'INCR':
                val = ans.get(parts[1],(b'0',float("inf")))
                count =  val[0]
                if not count.isdigit():
                    writer.write(b'-ERR value is not an integer or out of range\r\n')
                    continue
                timee = val[1]
                ans[parts[1]] = ((str(int(count)+1).encode()),timee)
                res = build_resp(Type.INT,[], True, int(count)+1)
                if not execed:
                    writer.write(res)
                else:
                    queueList.append(res)

            else:
                if not execed:
                    writer.write(PONG)
                else:
                    queueList.append(PONG)
            
            if len(queueList) > 0 and execed and i == len(ss)-1:
                print(queueList, 'a')
                res = b'*' + str(len(queueList)).encode() + b'\r\n'
                for i in range(len(queueList)):
                    res += queueList[i] +  b'\r\n'



                writer.write(res)


            await writer.drain()   

    writer.close()
    
 
async def main():

    server = await asyncio.start_server(handler,'localhost', 6379)

    async with server:
        await server.serve_forever()



if __name__ == "__main__":
    asyncio.run(main())
