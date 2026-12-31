"""check_shader_list.py FILE: is this a shader list and nothing else? For make_release.py: exit code 0 = yes, 1 = no.

The file may hold checksums and lengths of the game's shader programs and the drawing states they are used with.
Everything is a number with a known meaning and range (libs/video/rsx_shader_hints.h of the toolkit), every line is
written in the one way the game writes it, so there is no room for a comment, a name, a program or a picture."""
import struct, sys

VERSION, MAX_BYTES, MAX_LINES = 1, 4 << 20, 16384
FORMATS = {28, 2, 10, 34, 41}       # R8G8B8A8, R32G32B32A32F, R16G16B16A16F, R16G16F, R32F (DXGI numbers)
CTRL = 0x80000000 | 0x40 | 0x0E     # sRGB output (ours), 32-bit exports, depth export


def line_sum(b):
    h = 2166136261
    for c in b:
        h = (h ^ c) * 16777619 & 0xFFFFFFFF
    return h ^ h >> 15


def write(w):
    s, i = "D ", 0
    while i < len(w):
        z = 0
        while i + z < len(w) and not w[i + z]:
            z += 1
        if z > 1:
            s += "-%x " % z; i += z
        else:
            s += "%x " % w[i]; i += 1
    return s.encode()


def read(b):
    w = []
    for t in b.decode("ascii").split():
        n = int(t.lstrip("-"), 16)
        if t[0] == "-":
            if n > 92: raise ValueError
            w += [0] * n
        else:
            w.append(n)
    return w


def wrong(w):
    """The first field with a value it cannot have, or None."""
    it = iter(w)
    take = lambda n: [next(it) for _ in range(n)]
    vp, fp, (ctrl, cube, vol, alpha) = take(3), take(3), take(4)
    shadow, gamma, expand, (unnorm,), dim = take(16), take(4), take(4), take(1), take(48)
    zs, bias, (blend, nrt, rtfmt, cmask, cull) = take(2), take(2), take(5)
    for name, (h, size, head), most in (("vertex program", vp, 544 * 16), ("fragment program", fp, 16384)):
        if not h or not head or size % 16 or not 16 <= size <= most: return name
    if ctrl & ~CTRL: return "ctrl"
    if cube >> 16 or vol >> 16 or cube & vol: return "cube/vol"
    if alpha and not 0x200 <= alpha <= 0x207: return "alpha"
    for x in shadow:
        on, func, linear, unnormalized = struct.pack("<I", x)
        if on > 1 or func > 7 or linear > 1 or unnormalized > 1: return "shadow"
    if any(c > 15 for x in gamma + expand for c in struct.pack("<I", x)): return "gamma/expand"
    if unnorm >> 16: return "unnorm"
    for u in range(16):
        x, y, z = dim[u * 3:u * 3 + 3]
        if not (1 <= x <= 4096 and 1 <= y <= 4096 and 1 <= z <= 512 if unnorm >> u & 1 else x == y == z == 0): return "dim"
    if zs[0] >> 30 or zs[1] >> 16 or (not zs[0] & 0x20 and (zs[0] >> 6 or zs[1])) or (not zs[0] & 1 and zs[0] & 0x1E): return "zs"
    for x in bias:
        f = struct.unpack("<f", struct.pack("<I", x))[0]
        if not abs(f) <= 1e6 or f and abs(f) < 1e-9: return "bias"
    if blend >> 31 or (blend and not blend & 1): return "blend"
    if blend:
        if not all(1 <= blend >> s & 31 <= 19 for s in (1, 6, 11, 16)) or not all(1 <= blend >> s & 7 <= 5 for s in (21, 24)): return "blend"
    if nrt > 4: return "nrt"
    if rtfmt not in FORMATS: return "rtfmt"
    if cmask > 15: return "cmask"
    if cull > 7: return "cull"
    return None


def check(path):
    """(None, pipelines) or (what is wrong, 0)."""
    b = open(path, "rb").read(MAX_BYTES + 1)
    if len(b) > MAX_BYTES: return "too large", 0
    if not b.endswith(b"\n"): return "the last line is cut off", 0
    seen, heads = set(), {}
    for n, l in enumerate(b[:-1].split(b"\n"), 1):
        if l == b"rsx-shader-list %x" % VERSION: continue       # one for every list that was joined
        if n == 1: return "line 1 is not the head line", 0
        body, star, end = l.rpartition(b"*")
        try:
            w = read(body[2:])
            if len(w) != 92 or any(x >> 32 for x in w) or body != write(w) or end != b"%x" % line_sum(body): raise ValueError
        except (ValueError, UnicodeDecodeError):
            return "line %d is not an entry of a shader list" % n, 0
        bad = wrong(w)
        if bad: return "line %d: %s out of range" % (n, bad), 0
        for kind, (h, size, head) in (("v", w[:3]), ("f", w[3:6])):
            if heads.setdefault((kind, h, size), head) != head: return "line %d: two heads for one program" % n, 0
        if body in seen: return "line %d is there twice" % n, 0
        seen.add(body)
        if len(seen) > MAX_LINES: return "too many entries", 0
    return (None, len(seen)) if seen else ("no entries", 0)


def merge(paths, out):
    """Joins lists, each entry once."""
    lines = {}
    for p in paths:
        for l in open(p, "rb").read().split(b"\n"):
            if l.startswith(b"D "): lines.setdefault(l)
    with open(out, "wb") as f:
        f.write(b"rsx-shader-list %x\n" % VERSION + b"".join(l + b"\n" for l in lines))


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "--merge":         # --merge OUT IN..
        merge(sys.argv[3:], sys.argv[2]); sys.argv[1:] = [sys.argv[2]]
    if len(sys.argv) != 2: sys.exit(__doc__)
    problem, n = check(sys.argv[1])
    print("%s: %s" % (sys.argv[1], problem or "ok, %d pipelines" % n))
    sys.exit(1 if problem else 0)
