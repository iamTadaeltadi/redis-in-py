import socket  # noqa: F401
import asyncio
import time
from collections import defaultdict
ans = {}
listt = defaultdict(list)
shelf =  defaultdict(list)

async def handler(reader, writer):
  
    while True:
        data = await reader.read(1024)
        parts = data.split(b'\r\n')
        if not data:
            break
        elif parts[2] == b'BLPOP':
            key = parts[4]
            timee = (float(parts[6]) if len(parts)> 6 else None)  
            # if timee is None:
            #     timee = 0
            # if timee == 0:
            #     timee = None

            if listt[key]:
                val = listt[key].pop(0)
            else:
                try:
                    fut = asyncio.get_running_loop().create_future()
                    shelf[key].append(fut)
                    val = await asyncio.wait_for(fut, timee)
                except asyncio.TimeoutError:
                    writer.write(b'*' + b'-1' + b'\r\n') 
                    continue

             
            writer.write(
                b'*2\r\n'
                + b'$' + str(len(key)).encode() + b'\r\n' + key + b'\r\n'
                + b'$' + str(len(val)).encode() + b'\r\n' + val + b'\r\n'
            )

        elif  parts[2] == b'RPUSH':
            key = parts[4]
            for i in range(6,len(parts),2):
                listt[key].append(parts[i])
            
            writer.write(b':' + str(len(listt[key])).encode() + b'\r\n')

            while shelf[key] and listt[key]:
                shelf[key].pop(0).set_result(listt[key].pop(0))
                
        elif  parts[2] == b'LPUSH':
            for i in range(6,len(parts),2):
                listt[parts[4]].insert(0,parts[i])
            writer.write(b':' + str(len(listt[parts[4]])).encode() + b'\r\n')
        elif  parts[2] == b'LLEN':
            writer.write(b':' + str(len(listt[parts[4]])).encode() + b'\r\n')
        elif  parts[2] == b'LPOP':
            if len(listt[parts[4]]) ==0:
                writer.write(b'$-1\r\n')
                continue
            count = min(int(parts[6]), len(listt[parts[4]])) if len(parts) >6 else 0
            if count == 0:
                x = listt[parts[4]].pop(0)
                writer.write(b'$' + str(len(x)).encode() +  b'\r\n' + x + b'\r\n' )
                continue
            aaa = b'*' + str((count)).encode() +  b'\r\n'
            for i in range(count):
                x = listt[parts[4]].pop(0)
                aaa += b'$' + str(len(x)).encode() +  b'\r\n' + x + b'\r\n' 

            writer.write(aaa)
        elif  parts[2] == b'LRANGE':
            element = listt[parts[4]]
            first = int(parts[6])
            last = int(parts[8])
            if first < 0:
                first = -first 
                first = max(len(element) - first, 0)
            if last < 0:
                last = -last 
                last = max(len(element) - last,0)
            print(first, last)
            x = b"*" + str(len(element[first:last+1])).encode() + b"\r\n"
            for i in range(first, min(len(element), last +1)):
                x += b'$' + str(len(element[i])).encode() +  b"\r\n" +  element[i] + b'\r\n'
                # print(x),
            writer.write(x)

            

        elif  parts[2] == b'SET':
            if len(parts)> 9 and parts[8] == b'PX':
                times = time.time() +int( parts[10])/1000
                ans[parts[4]] = (parts[6], times)
            elif  len(parts)> 9  and parts[8] == b'EX':
                times = time.time() +int( parts[10])
                ans[parts[4]] = (parts[6], times)
            else:
                ans[parts[4]] = (parts[6], float("inf"))
            writer.write(b'+OK' + b'\r\n')

        elif parts[2] == b'GET':
            arg = ans.get(parts[4], None)
            if arg and arg[1] > time.time():
                writer.write(b'$' + str(len(arg[0])).encode() + b'\r\n' + arg[0] + b'\r\n')
            else:
                writer.write(b'$' + '-1'.encode() + b'\r\n')
                # del ans[arg]
                
        elif parts[2] == b'ECHO':
            arg = parts[4]
            writer.write(b'$' + str(len(arg)).encode() + b'\r\n' + arg + b'\r\n')
        else:
            writer.write(b'+PONG\r\n')  
        await writer.drain()     
    writer.close()
    




async def main():

    server = await asyncio.start_server(handler,'localhost', 6379)

    async with server:
        await server.serve_forever()


   
 


if __name__ == "__main__":
    asyncio.run(main())
