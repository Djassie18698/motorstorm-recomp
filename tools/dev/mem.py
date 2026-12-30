"""Read (and nothing else) the guest memory of a game run started by us. mem.py PID -> prints things that move like a vehicle."""
import ctypes as C, sys, time, numpy as np
k=C.WinDLL("kernel32"); k.OpenProcess.restype=C.c_void_p; k.VirtualQueryEx.restype=C.c_size_t; k.VirtualQueryEx.argtypes=[C.c_void_p,C.c_uint64,C.c_void_p,C.c_size_t]
class MBI(C.Structure): _fields_=[("b",C.c_uint64),("ab",C.c_uint64),("ap",C.c_uint32),("pid",C.c_uint32),("sz",C.c_uint64),("st",C.c_uint32),("pr",C.c_uint32),("ty",C.c_uint32),("x",C.c_uint32)]
class Mem:
    def __init__(s,pid):
        s.h=C.c_void_p(k.OpenProcess(0x410,0,pid)); s.base=None; s.reg=[]
        a=0; m=MBI(); regs=[]
        while k.VirtualQueryEx(s.h,a,C.byref(m),C.sizeof(m)):
            if m.st==0x1000: regs.append((m.b,m.sz,m.ab,m.pr))
            a=m.b+m.sz
            if a>=1<<47: break
        text=open("game/disc/PS3_GAME/USRDIR/EBOOT.elf","rb").read()[0x1000:0x1040]
        for b,z,ab,pr in regs:                      # the program's code, loaded at guest 0x10000
            if pr&0xEE==0 : continue
            for off in (0,0x10000):
                s.base=b-0x10000+off
                if z>=0x100000 and s.read(0x11000,64)==text: break
                s.base=None
            if s.base is not None: break
        s.reg=[(b-s.base,z) for b,z,ab,pr in regs if s.base<=b<s.base+(1<<32) and pr in (4,0x40)] if s.base else []
    def read(s,a,n):
        buf=(C.c_char*n)(); g=C.c_size_t(); k.ReadProcessMemory(s.h,C.c_uint64(s.base+a),buf,C.c_size_t(n),C.byref(g)); return C.string_at(buf,g.value)
    def f(s,a,n): return np.frombuffer(s.read(a,4*n),">f4")
    def u(s,a): return int.from_bytes(s.read(a,4),"big")
if __name__=="__main__":
    m=Mem(int(sys.argv[1])); print(hex(m.base or 0),[(hex(a),hex(z)) for a,z in m.reg][:20])
    lo=0xDC0000; hi=max(a+z for a,z in m.reg if a<0x20000000 and a+z>lo and True); print(hex(hi))
    def snap():
        t=time.time(); d=bytearray(hi-lo)
        for a,z in m.reg:
            x,y=max(a,lo),min(a+z,hi)
            if x<y: q=m.read(x,y-x); d[x-lo:x-lo+len(q)]=q
        return t,np.frombuffer(d[:len(d)//4*4],">f4").astype("f4")
    S=[]
    for i in range(3): S.append(snap()); time.sleep(.35)
    n=min(len(s[1]) for s in S); print("floats",n,"dt",S[1][0]-S[0][0],S[2][0]-S[1][0])
    with np.errstate(all="ignore"):
        a,b,c=(s[1][:n] for s in S); d1=(b-a)/(S[1][0]-S[0][0]); d2=(c-b)/(S[2][0]-S[1][0])
        ok=np.isfinite(d1)&np.isfinite(d2)&(abs(c)<2e4)&(abs(c)>1e-3)
        d1=np.where(ok,d1,np.nan); d2=np.where(ok,d2,np.nan)
        s1=np.sqrt(d1[:-2]**2+d1[1:-1]**2+d1[2:]**2); s2=np.sqrt(d2[:-2]**2+d2[1:-1]**2+d2[2:]**2)
        dot=(d1[:-2]*d2[:-2]+d1[1:-1]*d2[1:-1]+d1[2:]*d2[2:])/(s1*s2)
        hit=np.where((s1>5)&(s1<90)&(s2>5)&(s2<90)&(dot>.9)&(abs(s1-s2)<.35*s1)&(abs(c[:-2])>5)&(abs(c[2:])>5))[0]
    print("hits",len(hit)); np.save("build/hits.npy",hit)
    seen=[]
    for i in hit:
        p=c[i:i+3]
        for q in seen:
            if np.linalg.norm(q[0]-p)<3: q[2].append(lo+4*int(i)); break
        else: seen.append([p,s2[i],[lo+4*int(i)]])
    seen.sort(key=lambda q:-len(q[2]))
    for p,v,ad in seen[:40]: print(np.round(p,1),"v %.0f"%v,len(ad),[hex(x) for x in ad[:7]])
