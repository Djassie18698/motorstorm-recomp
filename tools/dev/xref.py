"""xref.py ADDR...: code that loads a pointer to ADDR through the TOC (r2=0xdf9068), or by lis/addi"""
import sys,struct,numpy as np
b=open("game/disc/PS3_GAME/USRDIR/EBOOT.elf","rb").read(); ph=struct.unpack(">Q",b[32:40])[0]; S=[]
for i in range(struct.unpack(">H",b[56:58])[0]):
    t,f,o,va,pa,fs,ms,al=struct.unpack(">IIQQQQQQ",b[ph+56*i:ph+56*i+56])
    if t==1: S.append((va,o,fs))
code=[s for s in S if s[0]==0x10000][0]; W=np.frombuffer(b[code[1]:code[1]+(0xCA776C-0x10000)],">u4").astype("i8")
for x in sys.argv[1:]:
    a=int(x,0)-0x10000                      # file offset -> address
    a=next(va+a-o for va,o,fs in S if o<=a<o+fs)
    out=[]
    for va,o,fs in S:
        w=np.frombuffer(b[o:o+fs//4*4],">u4")
        for i in np.where(w==a)[0]:
            p=va+4*int(i); d=p-0xdf9068
            if -0x8000<=d<0x8000:
                h=np.where(((W>>26)==32)&(((W>>16)&31)==2)&((W&0xffff)==(d&0xffff)))[0]; out+=[f"code {0x10000+4*int(x):#x}" for x in h]
            else: out.append(f"data {p:#x}")
    print(hex(a),out[:14])
