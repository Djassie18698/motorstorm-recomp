"""poke.py PID LAPS: sets the player's lap counter in our own test run"""
import sys,time,ctypes as C,numpy as np; sys.path.insert(0,"build/tools"); from mem import Mem,k
pid,n=int(sys.argv[1]),int(sys.argv[2]); m=Mem(pid); h=C.c_void_p(k.OpenProcess(0x438,0,pid)); B=None
def find():
    for a,z in m.reg:
        if not 0x11000000<=a<0x1B000000: continue
        w=np.frombuffer(m.read(a,z),">u4"); f=w.astype("u4"); q=(f[5:-2]==0xBF800000)|(f[5:-2]==0xFFFFFFFF); hit=np.where(q&(f[7:]==0x41A00000)|q&(f[7:]==20))[0]
        s=set((hit).tolist())
        for h in hit:
            if all(h+0x30*i in s for i in range(15)) and h-0x30 not in s: return a+4*int(h)
b0=find(); print("records at",hex(b0) if b0 else None)
if not b0: sys.exit()
B=b0+14*0xC0
def rec(i):
    d=m.read(b0+0xC0*i,0xC0); u=np.frombuffer(d,">u4"); f=np.frombuffer(d,">f4")
    return " ".join(str(int(x)) if x<100000 else ("%.4g"%y if 1e-6<abs(y)<1e8 else hex(int(x))) for x,y in zip(u,f))
print("player before:",rec(14)); print("driver       :",rec(13))
if [m.u(B+8),m.u(B+12)]!=[0,0]: print("not a lap counter now:",m.u(B+8),m.u(B+12)); sys.exit()
d=n.to_bytes(4,"big")*2; g=C.c_size_t(); print("written",k.WriteProcessMemory(h,C.c_uint64(m.base+B+8),d,C.c_size_t(8),C.byref(g)),g.value)
for _ in range(4): time.sleep(3); print("player after :",rec(14)[:150],flush=True)
