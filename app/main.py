import asyncio
from collections import defaultdict
import argparse
from app.config import settings

from app.resp import build_resp, Type
from app.store import blpop_waiters
from app.parser import parser
from app.commands import response

from app.resp import PONG
async def handler(reader, writer):
    queued = []
    watched_keys = {}
    buffer = b''
    while True:
        data =  await reader.read(1024) 
        print("aasdada", data)

        res = b''
        if not data:
            break
        data = buffer + data
        commands, buffer = parser(data)

        for index in range(len(commands)):
          
            res = await response(commands[index], queued, watched_keys, writer)


            writer.write(res)
            await writer.drain()   

    writer.close()
    


async def handshake(writer, reader,args):
        res = build_resp(Type.ARRAY, [b'REPLCONF', b'listening-port', str(args.port).encode()])
        writer.write(res)
        await writer.drain()
        await reader.read(1024)

        res = build_resp(Type.ARRAY, [b'REPLCONF', b'capa', b'psync2'])
        writer.write(res)
        await writer.drain()
        res = build_resp(Type.ARRAY, [b'PSYNC', b'?', b'-1'])
        await reader.read(1024)
        writer.write(res)
        await writer.drain()
        d = await reader.read(1024)
        parts = parser(d)
        return parts 

async def caller(parts, writer, first = False):
    for i in parts:
        if i[-1] == b'*':
            if first:
                settings['offset'] = 0
            res = await response(i,[], {},writer)
            writer.write(res)
            await writer.drain()
        else:
            await response(i,[], {},writer)

async def main():
    parser_args = argparse.ArgumentParser()
    parser_args.add_argument('--port', type=int, default=6379)
    parser_args.add_argument('--replicaof', type=str, default=None)
    args = parser_args.parse_args()


    server = await asyncio.start_server(handler,'localhost', args.port)

    if args.replicaof is not None:
        settings["role"] = "slave"
        host, port = args.replicaof.split()
        reader, writer = await asyncio.open_connection(host, int(port))
        writer.write(b'*1\r\n$4\r\nPING\r\n')
        await writer.drain()
        while True:
            data = await reader.read(1024)
            if not data:
                break
            if data == PONG:
                parts, left = await handshake(writer, reader, args)
                x = await caller(parts, writer, True)
            else:
                parts , lefts = parser(data)
                await caller(parts, writer)

    async with server:
        await server.serve_forever()
        


if __name__ == "__main__":
    asyncio.run(main())
