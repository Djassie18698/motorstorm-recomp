"""Tests check_shader_list.py: a good list passes; anything else in it does not. Optional argument: a real recorded list."""
import os, random, struct, sys, tempfile
import check_shader_list as C
F = struct.unpack("<I", struct.pack("<f", -1.5))[0]
def entry(i, **k):
    w = [0x1234 + i, 160, 99 + i, 0x777 + i, 320, 55 + i] + [0x40, 1, 2, 0x204] + [0x01010001] + [0] * 15 + [7, 0, 0, 0] + [0, 0x0F, 0, 0] + [2] + [0, 0, 0, 1280, 720, 1] + [0] * 42 + [0xF, 0] + [F, F] + [1 | 5 << 1 | 6 << 6 | 2 << 11 | 6 << 16 | 1 << 21 | 1 << 24, 1, 28, 15, 1]
    for a, v in k.items(): w[int(a[1:])] = v
    return w
line = lambda w: (lambda b: b + b"*%x" % C.line_sum(b))(C.write(w))
def verdict(data):
    p = os.path.join(tempfile.gettempdir(), "list_%d.txt" % os.getpid())
    open(p, "wb").write(data); r = C.check(p); os.remove(p); return r
H = b"rsx-shader-list 1\n"
if __name__ == "__main__":
    good = H + b"".join(line(entry(i)) + b"\n" for i in range(20)); bad = 0
    def want(ok, data, what):
        global bad
        r = verdict(data)
        if (r[0] is None) != ok: bad += 1; print("WRONG:", what, r)
    if len(sys.argv) > 1: good = open(sys.argv[1], "rb").read()
    want(True, good, "good")
    L = good.split(b"\n")
    want(True, good + H + b"", "joined")
    for what, d in {"comment": good + b"# hello\n", "twice": good + L[1] + b"\n", "no head": good[len(H):], "cut": good[:-5], "empty": b"", "only head": H, "version": good.replace(b"list 1", b"list 2"),
                    "crlf": good.replace(b"\n", b"\r\n"), "double space": good.replace(b"D ", b"D  ", 1), "upper case": good.replace(b"a", b"A"), "binary": good + bytes(range(256)) + b"\n",
                    "other spelling, right sum": H + (lambda b: b + b"*%x\n" % C.line_sum(b))(b"D 0" + L[1][2:L[1].rindex(b"*")])}.items(): want(False, d, what)
    base = C.read(L[1][2:L[1].rindex(b"*")])
    for i, v in [(1, 17), (1, 0), (1, 20000), (2, 0), (4, 1 << 20), (6, 0x100), (7, 0x10000), (9, 5), (10, 2), (10, 0x41414141), (26, 0x20), (30, 0x41414141), (34, 1 << 20), (35, 0x41414141), (83, 0x41414141), (84, 0x41414141), (85, 0x7F000000), (86, 0x7FC00000), (87, 0x80000000), (87, 2), (88, 5), (89, 87), (90, 16), (91, 8)]:
        w = list(base); w[i] = v; want(False, H + line(w) + b"\n", "word %d = %x" % (i, v))
    rnd = random.Random(1)
    for _ in range(3000):       # any byte changed is seen
        b = bytearray(good); i = rnd.randrange(len(b)); b[i] ^= 1 << rnd.randrange(8); want(False, bytes(b), "byte %d" % i)
    print("ok" if not bad else "%d wrong" % bad); sys.exit(bad != 0)
