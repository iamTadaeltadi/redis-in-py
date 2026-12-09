def parser(data:bytes):

    n = len(data)
    result = []
    c = 0
    try:
        while c < n:
            if data[c:c+1] == b'*':
                start = c
                result.append([])
                x = c +1 
                if x >= n :
                    if result:
                        result.pop()
                    return (result, data[start:])
                while data[x :x +1].isdigit():
                    x +=1
                num = int(data[c+1:x])
                c = x + 2
                for i in range(num):
                    if c+1 >=n:
                        if result:
                            result.pop()
                        return (result, data[start:])
                    xx = c +1
                    while data[xx: xx +1].isdigit():
                        xx +=1
                    count = int(data[c+1:xx])
                    c =xx + 2
                    if c + count + 2 > n :
                        if result:
                            result.pop()
                        return (result, data[start:])
                    result[-1].append(data[c:c + count])
                    c = c + count
                    
                    c += 2 
            elif data[c:c+1] == b'$':
                print("c",c)
                c+=1
                x =c
                while c < n and data[c:c+1].isdigit():
                    c+=1
                if not data[x:c]:
                    continue
                num = int(data[x:c])
                c = (c + num ) +2
                print("c",c)

            else:
                c+=1
        return (result, b'')
    except:
        return ([],data)