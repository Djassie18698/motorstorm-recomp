import struct,sys,capstone
from pathlib import Path
b=next(Path("game").rglob("EBOOT.elf")).read_bytes(); ph=struct.unpack(">Q",b[32:40])[0]
t,fl,off,va,*_=struct.unpack(">IIQQQQQQ",b[ph:ph+56])
m=capstone.Cs(capstone.CS_ARCH_PPC,capstone.CS_MODE_64|capstone.CS_MODE_BIG_ENDIAN); m.skipdata=True
a,e=int(sys.argv[1],16),int(sys.argv[2],16)
for i in m.disasm(b[a-va+off:e-va+off],a): print(f"{i.address:x} {i.mnemonic} {i.op_str}")
