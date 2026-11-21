import socket  # noqa: F401
import asyncio
import threading


async def handler(connection: socket.socket):
     while True:
        data = connection.recv(1024)
        if not data:
            break 
        connection.sendall(b'+PONG\r\n')
            


async def main():
    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!")

    # Uncomment the code below to pass the first stage
    #
    server_socket = socket.create_server(("localhost", 6379), reuse_port=True)
    while True:
        connection , _ = server_socket.accept()
        await handler(connection)


if __name__ == "__main__":
    main()
