import socket  # noqa: F401
import asyncio


async def handler(reader, writer):
    while True:
        data = await reader.read(1024)
        parts = data.split(b'\r\n')
        if not data:
            break
        if parts[2] == b'ECHO':
            writer.write(f"b'{parts[4]}\r\n'")  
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
