import asyncio
from collections import defaultdict
import argparse
from app.config import settings

from app.resp import build_resp, Type
from app.store import blpop_waiters
from app.parser import parser
from app.commands import response

from app.resp import PONG, queue

WRITE_COMMANDS = {b'SET', b'INCR', b'RPUSH', b'LPUSH', b'LPOP', b'BLPOP'}

async def handler(reader, writer):
    queued = []
    watched_keys = {}
    buffer = b''
    while True:
        data =  await reader.read(1024) 
        res = b''
        if not data:
            break
        data = buffer + data
        commands, buffer = parser(data)

        for index in range(len(commands)):

          
            res = await response(commands[index], queued, watched_keys, writer)

            if res:
                writer.write(res)
                await writer.drain()
        if settings['role'] == 'master':
             if res and res == queue:
                 continue
             for part in commands:

                if part[0].upper() in WRITE_COMMANDS :
                    settings['offset'] += sum((len(i) +len(str(len(i))) + 5 ) for i in part)
                    settings['offset'] += len(str(len(part))) + 3
                    

    writer.close()

async def handshake(writer, reader,args):
    res = build_resp(Type.ARRAY, [b'REPLCONF', b'listening-port', str(int(args.port)).encode()])
    writer.write(res)
    await writer.drain()
    read = await reader.read(1024)
    data = build_resp(Type.ARRAY, [b'REPLCONF', b'capa', b'psync2'])
    writer.write(data)
    await writer.drain()
    read = await  reader.read(1024)
    res = build_resp(Type.ARRAY, [b'PSYNC', b'?',b'-1'])
    writer.write(res)
    await writer.drain()

async def main():
    parser_args = argparse.ArgumentParser()
    parser_args.add_argument('--port', type=int, default=6379)
    parser_args.add_argument('--replicaof', type=str, default=None)
    args = parser_args.parse_args()


    server = await asyncio.start_server(handler,'localhost', args.port)

    if args.replicaof is not None:
        settings['role'] = 'slave'
        host, port = args.replicaof.split()
        reader , writer = await asyncio.open_connection(host, int(port))
        writer.write(build_resp(Type.ARRAY, [b'PING']))
        await writer.drain()

        while True:
            data = await reader.read(1024)
            if not data:
                break

            if data == PONG:
                await handshake(writer, reader,args)
            else:
                parts , leftover = parser(data)


                for part in parts:
                    if part == [b'REPLCONF', b'GETACK', b'*']:
                        res = await response(part, [], {}, writer)
                        writer.write(res)
                        await writer.drain()
                    else:
                        await response(part, [], {}, writer)
                    settings['offset'] += sum((len(i) +len(str(len(i))) + 5 ) for i in part)
                    settings['offset'] += len(str(len(part))) + 3
                  


    async with server:
        await server.serve_forever()
        


if __name__ == "__main__":
    asyncio.run(main())
