from app.config import settings
def parser(data:bytes):

    n = len(data)
    result = []
    c = 0
    minus = 0
    try:
        while c < n:
            if data[c:c+1] == b'*':
                start = c
                result.append([])
                x = c +1 
                if x >= n :
                    if result:
                        result.pop()
                    if settings['role'] != 'master':
                        settings['offset'] += start
                    return (result, data[start:])
                while data[x :x +1].isdigit():
                    x +=1
                num = int(data[c+1:x])
                c = x + 2
                for i in range(num):
                    if c+1 >=n:
                        if result:
                            result.pop()
                        if settings['role'] != 'master':
                            settings['offset'] += start
                        return (result, data[start:])
                    xx = c +1
                    while data[xx: xx +1].isdigit():
                        xx +=1
                    count = int(data[c+1:xx])
                    c =xx + 2
                    if c + count + 2 > n :
                        if result:
                            result.pop()
                        if settings['role'] != 'master':
                            settings['offset'] += start
                        return (result, data[start:])
                    result[-1].append(data[c:c + count])
                    c = c + count
                    
                    c += 2 
            else:
                c+=1
                minus +=1
        if settings['role'] != 'master':
            settings['offset'] += (c-minus)
        return (result, b'')
    except:
        return ([],data)