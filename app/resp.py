from enum import Enum


OK = b'+OK\r\n'
PONG = b'+PONG\r\n'
PING = b'+PING\r\n'

queue = b'+QUEUED\r\n'

NOT_QUEUED = {b'WATCH', b'DISCARD', b'EXEC'}
WRITE_COMMANDS = {b'SET', b'INCR', b'RPUSH', b'LPUSH', b'LPOP', b'BLPOP'}

class Type(Enum):
    BULKSTRING = 'bulk_string'
    STRING = 'string'
    ARRAY = 'array'
    INT = 'int'


def build_resp(type:Type, contents, emptycaseNull = True, length = 0) -> bytes:
        
    if type == Type.ARRAY:
        if len(contents) == 0 and emptycaseNull == True:
            return b'*' + b'-1' + b'\r\n'
        elif len(contents) == 0 and emptycaseNull == False:
                return b'*0\r\n'
        else:
             res =  b'*' + str(len(contents)).encode() + b'\r\n'
             for i in range(len(contents)):
                 res += ( b'$' + str(len(contents[i])).encode() + b'\r\n' + contents[i] + b'\r\n' )
             return res
    elif type == Type.INT:
       res = b':' + str(length).encode() + b'\r\n'
       return res 

    elif type == Type.BULKSTRING:
        if len(contents) == 0 :
            return b'$-1\r\n'
        else:
            res = b''
            for i in range(len(contents)):
                res += b'$' + str(len(contents[i])).encode() +  b'\r\n' + contents[i] + b'\r\n' 
            return res