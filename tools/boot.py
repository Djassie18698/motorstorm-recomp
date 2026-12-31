"""Boot the port for a fixed time, keep its log, and take pictures of its window.

    .venv/Scripts/python.exe tools/boot.py --seconds 60 --shot 20 --shot 50 [--set NAME=VALUE]

Logs and pictures go to build/runs/<name>/ (never published). Only the process
this script started is stopped.
"""
import argparse, ctypes, os, re, struct, subprocess, time, zlib
from ctypes import wintypes as w
from pathlib import Path

P = Path(__file__).resolve().parent.parent
EXE = Path(os.environ.get("MS_EXE", P / "build/port/MotorStorm.exe"))   # MS_EXE: another version of the program, also called MotorStorm.exe
ELF = P / "game/disc/PS3_GAME/USRDIR/EBOOT.elf"
ENV = {
    "PS3_TITLE": "MotorStorm",
    "PS3_GAMEDATA_ROOT": str(P / "saves"),
    "PS3_DEV_FLASH": os.environ.get("PS3_DEV_FLASH", r"I:\Emulators\RPCS3\dev_flash"),
    "SPU_INTERP_UNLIFTED": "1",
    "SPU_MFC_LOOKUP_CACHE": "1",
    "PS3RECOMP_SPURS_WORKER_WAKE": "1",
    "PS3RECOMP_SPURS_STORE_WAKE": "1",
    "PS3RECOMP_GCM_PPU_PUT_KICK": "1",
    "PS3RECOMP_GCM_SPU_PUT_KICK": "1",
    "PS3RECOMP_GCM_FLIP_PACING": "adaptive",
    "PS3RECOMP_SPU_TASK_POOL": "1",
    "PS3RECOMP_SPU_LIVE_HOLDERS": "1",
    "PS3_WINDOW_QUIET": "1",  # off the desktop, no focus: test runs do not get in the way
    "PS3_MUTE": "1",  # test runs make no sound; the game itself still mixes it
    "GCM_SEMA_ACQUIRE": "1",  # wait on RSX semaphores as the hardware does: SPU jobs fill the commands behind them
    "GCM_SEMA_ACQUIRE_MS": "10000",
    "PS3_EXIT_CHAIN": "1",
    "SPU_DMA_REPEAT_SECS": "86400",  # the job lanes poll one address for minutes in an idle menu
}
u, g = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
for f, r, a in ((u.GetDC, w.HDC, [w.HWND]), (u.PrintWindow, w.BOOL, [w.HWND, w.HDC, w.UINT]), (u.ReleaseDC, ctypes.c_int, [w.HWND, w.HDC]),
                (g.CreateCompatibleDC, w.HDC, [w.HDC]), (g.CreateCompatibleBitmap, w.HBITMAP, [w.HDC, ctypes.c_int, ctypes.c_int]),
                (g.SelectObject, w.HGDIOBJ, [w.HDC, w.HGDIOBJ]), (g.DeleteObject, w.BOOL, [w.HGDIOBJ]), (g.DeleteDC, w.BOOL, [w.HDC]),
                (g.GetDIBits, ctypes.c_int, [w.HDC, w.HBITMAP, w.UINT, w.UINT, ctypes.c_void_p, ctypes.c_void_p, w.UINT])):
    f.restype, f.argtypes = r, a
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))


def windows(pid):
    out = []

    @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def cb(h, _):
        p = w.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and u.IsWindowVisible(h):
            out.append(h)
        return True
    u.EnumWindows(cb, 0)
    return out


def shot(hwnd, path):
    r = w.RECT()
    u.GetClientRect(hwnd, ctypes.byref(r))
    W, H = r.right, r.bottom
    if not W or not H:
        return "window has no size"
    dc = u.GetDC(hwnd)
    m = g.CreateCompatibleDC(dc)
    b = g.CreateCompatibleBitmap(dc, W, H)
    old = g.SelectObject(m, b)
    u.PrintWindow(hwnd, m, 3)  # client area, with DirectX content
    g.SelectObject(m, old)
    hdr = ctypes.create_string_buffer(struct.pack("<IiiHHIIiiII", 40, W, -H, 1, 32, 0, 0, 0, 0, 0, 0))
    buf = ctypes.create_string_buffer(W * H * 4)
    g.GetDIBits(m, b, 0, H, buf, hdr, 0)
    g.DeleteObject(b), g.DeleteDC(m), u.ReleaseDC(hwnd, dc)
    raw = bytearray(W * H * 3)
    raw[0::3], raw[1::3], raw[2::3] = buf.raw[2::4], buf.raw[1::4], buf.raw[0::4]
    rows = b"".join(b"\0" + raw[y * W * 3:(y + 1) * W * 3] for y in range(H))
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(rows, 3)) + ch(b"IEND", b""))
    return f"{W}x{H}, {len(set(raw[::997]))} different byte values"


ap = argparse.ArgumentParser()
ap.add_argument("--seconds", type=float, default=40)
ap.add_argument("--shot", type=float, action="append", default=[])
ap.add_argument("--set", action="append", default=[], metavar="NAME=VALUE")
ap.add_argument("--name", default="last")
ap.add_argument("--tail", type=int, default=40)
a = ap.parse_args()
run = P / "build/runs" / a.name
run.mkdir(parents=True, exist_ok=True)
(P / "saves").mkdir(exist_ok=True)
env = {**os.environ, **ENV, **dict(s.split("=", 1) for s in a.set)}
log = run / "log.txt"
t0 = time.time()
with open(log, "wb") as f:
    p = subprocess.Popen([str(EXE), str(ELF)], cwd=run, env=env, stdout=f, stderr=subprocess.STDOUT)
    todo = sorted(a.shot)
    try:
        while p.poll() is None and time.time() - t0 < a.seconds:
            if todo and time.time() - t0 >= todo[0]:
                s = todo.pop(0)
                hs = windows(p.pid)
                print(f"[{s:g} s] " + (shot(hs[0], run / f"shot_{s:g}.png") if hs else "no window"))
            time.sleep(0.1)
    finally:
        ended = p.poll()
        if ended is None:
            p.kill()
            p.wait()
print("stopped after the time limit" if ended is None else f"ENDED BY ITSELF after {time.time() - t0:.1f} s, exit code {ended & 0xFFFFFFFF:#x}")
lines = log.read_text(errors="replace").splitlines()
kinds = {}
for l in lines:
    k = re.sub(r"0x[0-9A-Fa-f]+|\b[0-9A-Fa-f]{8,}\b|\d+", "#", l)
    kinds[k] = kinds.get(k, 0) + 1
print(f"log: {log}, {len(lines)} lines, {len(kinds)} kinds")
print("\n".join(lines[-a.tail:] if a.tail else []))
