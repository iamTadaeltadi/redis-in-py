import socket  # noqa: F401
import asyncio


async def handler(reader, writer):   
     while True:
        data = await reader.read(1024)
        if not data:
            break
        writer.write(b'+PONG\r\n')  
        await writer.drain()     

     writer.close()
            


async def main():
    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!")

    # Uncomment the code below to pass the first stage
    #
    server = await asyncio.start_server(handler, "localhost", 6379) 

    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
