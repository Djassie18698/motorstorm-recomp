"""Files out of the disc's packed archive (cache_ps3.dat), for the sound plugins that tools/lift.py translates.

The archive is a row of chunks of 32 KB, each packed with the game's own method. The game's program holds the routine that
unpacks one (0x68CE7C); it is run here as it is, from the player's EBOOT.elf, by a translation of the few PowerPC
instructions it uses. Nothing of the game is in this file.
"""
import re, struct
from pathlib import Path

START, END, COPY = 0x68CE7C, 0x68F69C, 0x68967C      # the routine; the memcpy it calls for a chunk that is stored as it is
M = "0xFFFFFFFFFFFFFFFF"
OUT, IN, STACK = 0x100000, 0x200000, 0x300000


def sx(v, n):
    return v - (1 << n) if v >> (n - 1) & 1 else v


def translate(w, pc):
    """Python for one instruction; the last value is True where a block ends."""
    op, d, a, b = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31
    si, ui = sx(w & 0xFFFF, 16), w & 0xFFFF
    base = f"r[{a}]" if a else "0"
    bad = ValueError(f"instruction {w:08X} at {pc:X}")
    if op == 14: return f"r[{d}]=({base}+{si})&{M}", False
    if op == 15: return f"r[{d}]=({base}+{si << 16})&{M}", False
    if op in (10, 11):
        cr, long = d >> 2, d & 1
        if op == 10: return f"x=r[{a}]{'' if long else '&0xFFFFFFFF'};c[{cr}]=(x>{ui})-(x<{ui})", False
        return f"x={'s64' if long else 's32'}(r[{a}]);c[{cr}]=(x>{si})-(x<{si})", False
    if op in (16, 19):
        if op == 19 and (w >> 1 & 0x3FF) != 16: raise bad
        to = "lr" if op == 19 else hex((sx(w & 0xFFFC, 16) + pc) & 0xFFFFFFFF)
        if w & 1: raise bad
        t = []
        pre = ""
        if not d & 4:
            pre = f"r[32]=(r[32]-1)&{M};"
            t.append(f"(r[32]&0xFFFFFFFF){'==' if d & 2 else '!='}0")
        if not d & 16:
            t.append(f"(c[{a >> 2}]{('<0', '>0', '==0')[a & 3]})=={bool(d & 8)}")
        to = "r[33]" if to == "lr" else to
        return pre + (f"return {to} if {' and '.join(t)} else {pc + 4}" if t else f"return {to}"), True
    if op == 18:
        to = (sx(w & 0x3FFFFFC, 26) + pc) & 0xFFFFFFFF
        if w & 1:
            if to != COPY: raise bad
            return "m[r[3]:r[3]+r[5]]=m[r[4]:r[4]+r[5]]", False
        return f"return {to}", True
    if op in (20, 21):                                  # rlwimi, rlwinm
        sh, mb, me = b, w >> 6 & 31, w >> 1 & 31
        if op == 20 or w & 1: raise bad
        mask = (0xFFFFFFFF >> mb) & (0xFFFFFFFF << (31 - me)) if mb <= me else (0xFFFFFFFF >> mb) | (0xFFFFFFFF << (31 - me) & 0xFFFFFFFF)
        return f"x=r[{d}]&0xFFFFFFFF;r[{a}]=((x<<{sh})|(x>>{32 - sh}))&{mask & 0xFFFFFFFF}", False
    if op == 30:
        sh, mb, kind = b | (w >> 1 & 1) << 5, (w >> 6 & 31) | (w >> 5 & 1) << 5, w >> 2 & 7
        if w & 1 or kind > 3: raise bad
        mask = (1 << (64 - mb)) - 1 if kind != 1 else (1 << 64) - (1 << (63 - mb))      # rldicl, rldicr, rldic, rldimi
        if kind > 1: mask &= ~((1 << sh) - 1)
        rot = f"((r[{d}]<<{sh})|(r[{d}]>>{64 - sh}))" if sh else f"r[{d}]"
        return (f"r[{a}]={rot}&{mask}" if kind != 3 else f"r[{a}]=(r[{a}]&{~mask & 0xFFFFFFFFFFFFFFFF})|({rot}&{mask})"), False
    if op == 34: return f"r[{d}]=m[({base}+{si})&0xFFFFFFFF]", False
    if op == 38: return f"m[({base}+{si})&0xFFFFFFFF]=r[{d}]&255", False
    if op in (58, 62):
        at = f"({base}+{sx(w & 0xFFFC, 16)})&0xFFFFFFFF"
        if op == 58 and w & 3 == 0: return f"x={at};r[{d}]=int.from_bytes(m[x:x+8],'big')", False
        if op == 62 and w & 3 < 2: return f"x={at};m[x:x+8]=r[{d}].to_bytes(8,'big')" + (f";r[{a}]=x" if w & 1 else ""), False
        raise bad
    if op == 4 and w & 0x7FF == 780: return f"v[{d}]=bytes([{sx(a, 5) & 255}])*16", False         # vspltisb
    if op == 31:
        x = w >> 1 & 0x3FF
        if x == 231: return f"x=({base}+r[{b}])&0xFFFFFFF0;m[x:x+16]=v[{d}]", False                  # stvx
        if w & 1: raise bad
        if x == 0: return f"x={'s64' if d & 1 else 's32'}(r[{a}]);y={'s64' if d & 1 else 's32'}(r[{b}]);c[{d >> 2}]=(x>y)-(x<y)", False
        if x == 32:
            k = "" if d & 1 else "&0xFFFFFFFF"
            return f"x=r[{a}]{k};y=r[{b}]{k};c[{d >> 2}]=(x>y)-(x<y)", False
        if x == 266: return f"r[{d}]=(r[{a}]+r[{b}])&{M}", False
        if x == 40: return f"r[{d}]=(r[{b}]-r[{a}])&{M}", False
        if x == 444: return f"r[{a}]=r[{d}]|r[{b}]", False
        if x == 124: return f"r[{a}]=(r[{d}]|r[{b}])^{M}", False
        if x == 986: return f"r[{a}]=s32(r[{d}])&{M}", False
        if x == 536: return f"x=r[{b}]&63;r[{a}]=(r[{d}]&0xFFFFFFFF)>>x if x<32 else 0", False
        if x == 824: return f"r[{a}]=(s32(r[{d}])>>{b})&{M}", False
        if x in (339, 467):
            spr = {8: 33, 9: 32}[(w >> 16 & 31) | (w >> 11 & 31) << 5]
            return (f"r[{d}]=r[{spr}]" if x == 339 else f"r[{spr}]=r[{d}]"), False
        if x == 19: return f"r[{d}]=sum((8 if c[i]<0 else 4 if c[i]>0 else 2)<<(28-4*i) for i in range(8))", False
    raise bad


class Unpacker:
    def __init__(self, elf):
        b, at = Path(elf).read_bytes(), None
        ph, n = struct.unpack_from(">Q", b, 32)[0], struct.unpack_from(">H", b, 56)[0]
        for i in range(n):
            t, _, off, va, _, size = struct.unpack_from(">IIQQQQ", b, ph + 56 * i)
            if t == 1 and va <= START < va + size: at = off + START - va
        words = struct.unpack_from(f">{(END - START) // 4}I", b, at)
        todo, src = [START], ["s32=lambda x:((x&0xFFFFFFFF)^0x80000000)-0x80000000", "s64=lambda x:(x^(1<<63))-(1<<63)"]
        self.blocks, names = {}, set()
        while todo:
            pc = at = todo.pop()
            if at in names or not START <= at < END: continue
            names.add(at); body = []
            while True:
                py, end = translate(words[(pc - START) // 4], pc)
                body.append(py); pc += 4
                if end: break
            todo += [int(x, 0) for x in re.findall(r"(?:return |else )(0x[0-9a-f]+|\d+)", body[-1])]
            src.append(f"def b{at}(r,m,c,v):\n " + "\n ".join(body))
        ns = {}
        exec("\n".join(src), ns)
        self.blocks = {a: ns[f"b{a}"] for a in names}

    def chunk(self, packed):
        assert packed[:4] == b"RA\0\5", "not a packed chunk"
        size = struct.unpack_from(">I", packed, 4)[0]
        r, m, c, v = [0] * 34, bytearray(STACK + 0x10000), [0] * 8, [bytes(16)] * 32
        m[IN:IN + len(packed)] = packed
        r[1], r[3], r[4], r[5] = STACK + 0x8000, OUT, IN, size
        pc, blocks = START, self.blocks
        r[33] = 0
        while pc: pc = blocks[pc](r, m, c, v)
        if r[3] & 0xFFFFFFFF != 1: raise ValueError("a chunk of the archive could not be unpacked")
        return bytes(m[OUT:OUT + size])


class Archive:
    def __init__(self, folder, elf):
        self.dir, self.un, self.done = Path(folder), Unpacker(elf), {}
        n, *sizes = struct.unpack(f">{(self.dir / 'cache_ps3.cnk').stat().st_size // 4}I", (self.dir / "cache_ps3.cnk").read_bytes())
        self.sizes, self.at = sizes[:n], [0]
        for s in self.sizes: self.at.append(self.at[-1] + s)
        self.files = {}
        for line in (self.dir / "cache_ps3.txt").read_text("latin-1").splitlines()[1:]:
            f = line.split("\t")                    # position, size, hash of the name, name; a file can be there several times
            if len(f) == 4: self.files.setdefault(f[3].strip(), (int(f[1]), int(f[0])))

    def read(self, name):
        size, at = self.files[name]
        out = b""
        with open(self.dir / "cache_ps3.dat", "rb") as f:
            for i in range(at >> 15, (at + size - 1 >> 15) + 1):
                if i not in self.done:
                    f.seek(self.at[i]); self.done[i] = self.un.chunk(f.read(self.sizes[i]))
                out += self.done[i]
        return out[(at & 0x7FFF):][:size]
