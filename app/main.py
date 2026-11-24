import socket  # noqa: F401
import asyncio


async def handler(reader, writer):
    ans = {}
    while True:
        data = await reader.read(1024)
        parts = data.split(b'\r\n')
        if not data:
            break
        elif  parts[2] == b'SET':
            ans[parts[4]] = parts[6]
            writer.write(b'+OK' + b'\r\n')
        elif parts[2] == b'GET':
            arg = ans.get(parts[4], None)
            if arg:
                writer.write(b'$' + str(len(arg)).encode() + b'\r\n' + arg + b'\r\n')
            else:
                writer.write(b'$' + '-1'.encode() + b'\r\n')
                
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
