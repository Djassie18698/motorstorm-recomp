"""allopen.py OUTDIR [N]: a test save with the first N race slots won, made from build/sv/won"""
import glob,zlib,sys,os,shutil
out=sys.argv[1]; n=int(sys.argv[2]) if len(sys.argv)>2 else 999
if os.path.exists(out): shutil.rmtree(out)
shutil.copytree("build/sv/won",out)
p=glob.glob(out+"/dev_hdd0/home/*/savedata/*/AUTOSAVE.DAT")[0]; b=bytearray(open(p,"rb").read()); win=bytes(b[0x3fa:0x40a])
pos=[i for i in range(0x40a,len(b)-16) if b[i:i+16]==b"\xff\xff\xff\x7f"+bytes(12)]
print("slots",len(pos),"steps",sorted({y-x for x,y in zip(pos,pos[1:])}))
for x in pos[:n]:
    b[x:x+16]=win
    if b[x-4:x]==b"\x7f\xff\xff\xff": b[x-4:x]=b"\0\0\0\1"
b[:4]=zlib.crc32(b[4:]).to_bytes(4,"big"); open(p,"wb").write(b); print("written",p)
