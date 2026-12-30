import mmap,sys,os
from concurrent.futures import ThreadPoolExecutor
P={"2F010":"42004C02330000CF34000184408002073EC0018540800406","2F078":"040002AE120010A3040001B0340003820400033234000283","2F430":"42025C02330000CF3EC001844080000900200000","2F808":"127FC21224FFC0D00400035024FF80D104000251","2FDA0":"42005402330000CF34000184408002073EC00185","30010":"0400023B24FD40DA040001DA3400038304000322","32910":"42004C02330000CF238A77034232B80924FF4081"}
P={k:bytes.fromhex(v) for k,v in P.items()}
fs=[os.path.join(d,f) for r in sys.argv[1:] for d,_,n in os.walk(r) for f in n]
def go(p):
    out=[]
    if os.path.getsize(p)<64: return out
    with open(p,"rb") as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m:
        for k,b in P.items():
            i=m.find(b)
            while i>=0 and len(out)<40: out.append((p,k,hex(i))); i=m.find(b,i+1)
    return out
with ThreadPoolExecutor(6) as ex:
    for r in ex.map(go,fs):
        for x in r: print(*x)
print(len(fs),"files",sum(map(os.path.getsize,fs))>>20,"MB")
