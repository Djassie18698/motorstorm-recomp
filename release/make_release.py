"""Packs the download: python release/make_release.py VERSION. Leaves build/release/MotorStorm and the zip.

Needs a finished build/mingw (the runtime library comes from there) and these folders:
  RECOMP_TOOLS  the folder with ps3recomp (branch motorstorm)
  LLVM_MINGW    llvm-mingw-20261117-ucrt-x86_64
  PY312         an installed Python 3.12

Only named files and folders go in, and the end checks that nothing of the game did.
"""
import hashlib, os, re, shutil, subprocess, sys, zipfile
from pathlib import Path

V = sys.argv[1]
R = Path(__file__).resolve().parent
P = R.parent
SDK = Path(os.environ["RECOMP_TOOLS"]) / "ps3recomp"
TC, PY = Path(os.environ["LLVM_MINGW"]), Path(os.environ["PY312"])
OUT = P / "build/release/MotorStorm"
ARCH = "x86_64-w64-mingw32"


def tree(src, dst, *skip):
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", *skip), dirs_exist_ok=True)


def files(src, dst, *names):
    dst.mkdir(parents=True, exist_ok=True)
    for n in names:
        for f in [*src.glob(n)] or sys.exit(f"missing: {src / n}"):
            shutil.copy2(f, dst / f.name)


if OUT.exists():
    shutil.rmtree(OUT)
T = OUT / "tools"
T.mkdir(parents=True)

# our own part
clang = TC / "bin/clang.exe"
subprocess.run([TC / "bin/x86_64-w64-mingw32-windres.exe", "icon.rc", P / "build/icon.o"], check=True, cwd=R)
subprocess.run([clang, "-O2", "-s", "-static", "-municode", "-mwindows", "-Wall", R / "launcher.c", P / "build/icon.o",
                "-lshell32", "-o", OUT / "MotorStorm.exe"], check=True)
files(R, OUT, "recomplauncher.json")
(OUT / "README.txt").write_text((R / "README.txt").read_text(encoding="utf-8").replace("@VERSION@", V).replace(
    "@MINUTES@", "about 5 minutes on a 16-thread PC, longer on a smaller one"), encoding="utf-8", newline="\r\n")
files(R, T, "setup.py")
files(P / "tools", T, "lift.py", "discfiles.py")
files(P / "port", T / "port", "*.cpp", "*.h")
files(P / "build/mingw", T / "port", "ppu_hle_nids.cpp")

# the toolkit
for d in ("include", "runtime", "libs", "tools"):
    tree(SDK / d, T / "ps3recomp" / d, "tests", "test_*", "*.md", "host_window")
files(SDK, T / "ps3recomp", "LICENSE")
tree(SDK / "third_party", T / "ps3recomp/third_party")
files(P / "build/mingw/ps3recomp_sdk", T / "lib", "libps3recomp_runtime.a")
(T / "lib/libs.txt").write_text("dbghelp user32 gdi32 winmm ws2_32 ole32 bcrypt mfplat mfuuid d3d12 dxgi d3dcompiler_47 dxguid\n")

# the compiler
L = T / "llvm"
files(TC / "bin", L / "bin", "clang.exe", "clang++.exe", "clang-[0-9]*.exe", "ld.lld.exe", "libLLVM-*.dll", "libclang-cpp.dll", "libc++.dll", "libunwind.dll",
      "libwinpthread-1.dll", "x86_64-w64-windows-gnu.cfg", "mingw32-common.cfg")
tree(TC / "include", L / "include")
tree(TC / ARCH / "lib", L / ARCH / "lib")
res = next((TC / "lib/clang").iterdir())
tree(res / "include", L / "lib/clang" / res.name / "include")
files(res / "lib/windows", L / "lib/clang" / res.name / "lib/windows", "libclang_rt.builtins-x86_64.a")

# Python
files(PY, T / "python", "python.exe", "python3.dll", "python312.dll", "vcruntime140*.dll", "LICENSE.txt")
files(PY / "DLLs", T / "python/DLLs", "_ctypes.pyd", "libffi-8.dll", "_hashlib.pyd", "libcrypto-3.dll", "_socket.pyd", "select.pyd", "_multiprocessing.pyd",
      "_overlapped.pyd", "_asyncio.pyd", "_queue.pyd", "_bz2.pyd", "_lzma.pyd")
tree(PY / "Lib", T / "python/Lib", "site-packages", "test", "tests", "idlelib", "tkinter", "turtledemo", "ensurepip", "lib2to3", "pydoc_data")

# licenses
lic = OUT / "licenses"
lic.mkdir()
for src, name in ((SDK / "LICENSE", "ps3recomp-MIT.txt"), (SDK / "third_party/at3_standalone/COPYING.LGPLv2.1", "at3_standalone-LGPL-2.1.txt"),
                  (TC / "LICENSE.TXT", "llvm-mingw.txt"), (PY / "LICENSE.txt", "python.txt")):
    shutil.copy2(src, lic / name)
for f in (TC / "share").rglob("COPYING*"):
    shutil.copy2(f, lic / f"mingw-w64-{f.name}.txt")

# the build id changes when anything that makes the game does
h = hashlib.sha256()
for f in sorted(p for d in ("port", "ps3recomp", "lib") for p in (T / d).rglob("*") if p.is_file()) + [T / "lift.py", T / "discfiles.py", T / "setup.py"]:
    h.update(f.relative_to(T).as_posix().encode() + f.read_bytes())
(T / "build-id.txt").write_text(h.hexdigest()[:16])

# nothing of the game, and nothing about this PC
bad = []
for f in OUT.rglob("*"):
    if not f.is_file():
        continue
    if f.suffix.lower() in (".elf", ".self", ".sprx", ".prx", ".iso", ".m2v", ".rap", ".pkg", ".at3", ".pam") or re.search(r"ppu_recomp|spu_recomp|EBOOT\.", f.name, re.I) or "dev_flash" in f.parts:
        bad.append(f)
    elif "llvm" not in f.parts and "python" not in f.parts and re.search(rb"[\\/]Users[\\/](?!Public)[a-z0-9_.]+[\\/]", f.read_bytes(), re.I):
        bad.append(f)
if bad:
    sys.exit("must not be in the download:\n" + "\n".join(map(str, bad)))

z = P / f"build/release/MotorStorm-v{V}-Windows-x64.zip"
with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as o:
    for f in sorted(OUT.rglob("*")):
        if f.is_file():
            o.write(f, f.relative_to(OUT).as_posix())
print(z, f"{z.stat().st_size / 1e6:.0f} MB", hashlib.sha256(z.read_bytes()).hexdigest())
