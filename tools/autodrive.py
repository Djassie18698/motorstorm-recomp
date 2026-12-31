"""Drives the player behind the computer drivers, from the race records (up to 15). autodrive.py PID PADFILE LOG SECS"""
import sys,time,math,os,numpy as np; sys.path.insert(0,"tools"); from guestmem import Mem
pid,pad,secs=int(sys.argv[1]),sys.argv[2],float(sys.argv[4]); L=open(sys.argv[3],"w",buffering=1); m=Mem(pid); T0=time.time(); ME=14; N=15
def say(*a): print("%7.1f"%(time.time()-T0),*a,file=L)
def put(mask,lx=128):
    s=f"{mask:#06x} {lx} 128 128 128 .\n".ljust(40)
    with open(pad,"r+" if os.path.exists(pad) else "w") as f: f.write(s)
R2,L2=0x0200,0x0100; put(0)                       # nothing pressed while the menus and the loading screen run
g4=lambda a:int.from_bytes(m.read(a,4),"big")
def ready(look,limit=120,still=3,step=.5):
    """The game fills the records in while it loads: wait until list, count and player have stood still for `still` seconds and make sense."""
    old=None; t=t0=time.time()
    while time.time()-t0<limit:
        try: new=look()
        except Exception: new=None
        if new!=old: old=new; t=time.time()
        elif new and time.time()-t>=still: return new
        time.sleep(step)
    return None
def look():
    """(records, vehicles, player, laps) from the game's own pointer to the race: vehicle count at +4, records at +0x5170, player's number at +0x60a0.
    Nothing inside a record marks it as in use for a whole race: words 5 and 7 are clocks. Positions are checked, as 1..20."""
    o=g4(0x101380f8); n=g4(o+4) if o else 0
    if not 2<=n<=20: return None
    pos=np.frombuffer(m.read(o+0x5170,n*0xC0),">u4").reshape(n,48)[:,1]; laps=g4(g4(0x10138098)+0xC4); me=g4(o+0x60a0)
    return (o+0x5170,n,me,laps) if me<n and 1<=laps<=9 and ((pos>=1)&(pos<=20)).all() else None
got=ready(look)
if not got: say("no usable records: not driving"); print("AUTODRIVE FAILED: no usable records"); put(0); sys.exit(1)
b0,N=got[:2]; put(R2); TR=time.time()
say("records",hex(b0 or 0))
def recs():
    d=m.read(b0,N*0xC0)
    if len(d)<N*0xC0: return None,None
    f=np.frombuffer(d,">f4").reshape(N,48); u=np.frombuffer(d,">u4").reshape(N,48); return f[:,32:35].astype("f8"),u.astype("i8")
Q=np.zeros((0,3)); D=np.zeros((0,2)); W=[]; prev=None; tp=0
hist=[]; H=np.array([1.,0]); sign=int(os.environ.get("SIGN","1")); SC=0.; Hp=H; stp=0.; tc=last=back=0.; stuck=time.time(); lapw=None; pb=-99; same=0; sp=np.zeros(3); rs=0.
poke=int(os.environ.get("LAPS","0")); done=0
total=g4(g4(0x10138098)+0xC4) if b0 else 0; ME=g4(b0-0x5170+0x60a0) if b0 else ME; say("total laps",total,"vehicles",N,"player",ME)
if not 1<=total<=9: total=2
if poke: poke=total
while time.time()-T0<secs:
    P,U=recs(); now=time.time()
    if P is not None and poke and now-TR>40:
        import ctypes as C; from guestmem import k
        h=C.c_void_p(k.OpenProcess(0x438,0,pid)); g=C.c_size_t(); r=k.WriteProcessMemory(h,C.c_uint64(m.base+b0+0xC0*ME+8),poke.to_bytes(4,"big")*2,C.c_size_t(8),C.byref(g)); say("lap counter set",r); poke=0
    if P is not None and not done and hist and int(U[ME][2])>total and int(U[ME][2])<19: done=now; say("FINISHED",int(U[ME][2]),"at",P[ME].round(0))
    if done:
        e=now-done; m0=0
        # KEYS="14:4000,30:4000": seconds after the finish : button mask, each held .25 s
        for x in os.environ.get("KEYS","14:4000,34:4000").split(","):
            t,k_=x.split(":"); t=float(t)
            if t<=e<t+.25: m0=int(k_,16)
        if m0!=globals().get("lastm",0): say("e %.1f press %#x"%(e,m0)); lastm=m0
        put(m0)
        time.sleep(.05); continue
    if P is None: say("game gone"); break
    if now-tp>.12:
        if prev is not None:
            w=P-prev; l=np.linalg.norm(w,axis=1)
            for i in range(N):
                if i!=ME and .5<l[i]<12: W.append((P[i],w[i][[0,2]]/(np.linalg.norm(w[i][[0,2]])+1e-9)))
            if W and len(W)>20: Q=np.vstack([Q]+[x[0][None] for x in W]); D=np.vstack([D]+[x[1][None] for x in W]); W=[]
        prev=P; tp=now
    p=P[ME]; lw=(int(U[ME][2]),int(U[ME][3]))
    if lw!=lapw: say("laps",lw,"node",int(U[ME][19])); lapw=lw
    if hist and np.linalg.norm(p-hist[-1][1])>9: say("put back on the track",p.round(0)); hist=[]; stuck=now; back=0; pb=now
    if not hist or (p!=hist[-1][1]).any(): hist.append((now,p)); hist=hist[-20:]
    o=next((h for h in reversed(hist) if now-h[0]>.15),hist[0]); dt=now-o[0]; vel=(p-o[1])/max(dt,.05); v=np.linalg.norm(vel)
    if v>2.5: H=vel[[0,2]]/(np.linalg.norm(vel[[0,2]])+1e-9)
    if v>1.5: stuck=now
    if now-tc>.25:
        if v>8 and abs(stp)>.3: SC=.96*SC+math.atan2(Hp[0]*H[1]-Hp[1]*H[0],Hp@H)*np.sign(stp)
        pass
        Hp=H; tc=now
    if len(Q)<30: time.sleep(.03); continue
    look=7+.55*v; s=0; c=p.copy(); off=None
    for _ in range(14):
        d=np.linalg.norm(Q-c,axis=1); i=np.argpartition(d,6)[:6]; b=i[np.argmin(d[i])]
        if off is None: off=d[b]; c=Q[b].copy()
        w=1/(d[i]+1); u=(D[i]*w[:,None]).sum(0); u/=np.linalg.norm(u)+1e-9; near=(Q[i]*w[:,None]).sum(0)/w.sum()
        c=.7*c+.3*near if d[b]<10 else c; c=c+np.array([u[0],0,u[1]])*4; s+=4
        if s>=look: break
    w=(c-p)[[0,2]]; ang=math.atan2(H[0]*w[1]-H[1]*w[0],H@w); st=max(-1,min(1,ang*1.25)); mask=R2
    if abs(ang)>.6 and v>14: mask=L2
    elif abs(ang)>.3 and v>20: mask=0
    if off>12 and now-pb<6: st=0; mask=R2      # just put back, facing the right way
    if now-stuck>2.5 and now-back>5:
        back=now; say("stuck",p.round(0)); same=same+1 if np.linalg.norm(p-sp)<6 else 0; sp=p; rs=float(np.random.uniform(-1,1))
        if same>=1: say("reset"); put(0x0001); time.sleep(.4)
    if now-back<1.8+(same%3): mask,st=L2,(-st if same<2 else rs)
    elif now-back<3.5+(same%3) and same>=2: mask,st=R2,-rs
    stp=st*sign; put(mask,int(128+127*stp))
    if now-last>3: last=now; say("p",p.round(0),"v %.0f"%v,"ang %.2f"%ang,"off %.1f"%off,"node",int(U[ME][19]),"laps",lw,"SC %.2f"%SC,"n",len(Q))
    time.sleep(.025)
put(0); say("end")
