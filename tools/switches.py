"""List switch jumps in EBOOT.elf whose translation still goes through the run-time function lookup."""
import json, re, struct
from pathlib import Path
P = Path(__file__).resolve().parent.parent
d = (P / "game/disc/PS3_GAME/USRDIR/EBOOT.elf").read_bytes()
T0, T1, OFF = 0x10200, 0xCA776C, 0x10000
w = struct.unpack(f">{(T1 - T0) // 4}I", d[T0 - OFF:T1 - OFF])
sites = []
for i, x in enumerate(w):
    if x == 0x4E800420:                                   # bctr
        back = w[max(0, i - 8):i]
        # table form: lwax/lwzx (or lwz) + add + mtctr
        if any((b >> 26) == 31 and (b >> 1 & 0x3FF) == 266 for b in back):
            sites.append(T0 + i * 4)
print(len(sites), "table-shaped bctr sites")
fn = json.loads((P / "generated/meta/found.json").read_text())
fn = fn if isinstance(fn, list) else fn.get("functions", fn)
num = lambda v: v if isinstance(v, int) else int(v, 16)
starts = sorted((num(f.get("start", f.get("address"))), num(f["end"])) for f in fn)
import bisect
keys = [s for s, _ in starts]
body = {}
for c in (P / "generated/ppu").glob("*.cpp"):
    for m in re.finditer(r"^(?:void|static void|extern \"C\" void) func_([0-9A-F]{8})\([^\n]*\)\s*\{(.*?)^\}", c.read_text(), re.M | re.S):
        body[int(m[1], 16)] = m[2]
bad = []
for s in sites:
    f = keys[bisect.bisect_right(keys, s) - 1]
    b = body.get(f)
    if b is None or "switch" not in b:
        bad.append((s, f, b is None))
print(len(body), "bodies;", len(bad), "sites without a switch in their function")
for s, f, n in bad[:40]:
    print(f"  {s:08X} in func_{f:08X}{' (no body found)' if n else ''}")
