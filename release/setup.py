"""Builds MotorStorm on this PC, from the player's own copy of the disc. MotorStorm.exe runs it.

    setup.py --game=PATH [--program=EBOOT.elf]      PATH: a decrypted .iso, or the folder with PS3_GAME
    setup.py DROPPED_FILE...                        the same, sorted out by what they are
    setup.py                                        builds again from the copy kept in game\\disc

Prints "progress 0.4 Text" lines and "wrong-input <id> <reason>" for RecompLauncher.
"""
import concurrent.futures as cf, ctypes, hashlib, msvcrt, os, shutil, struct, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
GAME, DISC, OBJ = ROOT / "game", ROOT / "game/disc", ROOT / "game/obj"
ELF = DISC / "PS3_GAME/USRDIR/EBOOT.elf"
EXE, READY = GAME / "bin/MotorStorm-game.exe", GAME / "ready.txt"
BUILD = (TOOLS / "build-id.txt").read_text().strip()
SHA = "8e0abf4f611752f74f0f726f77f25e7bfef043c964451b96cffe5cf2089f3886"
SERIAL = b"BCUS98137"
HOW = ("Make it with RPCS3 (rpcs3.net): Utilities, Decrypt PS3 Binaries, and choose EBOOT.BIN "
       "from PS3_GAME\\USRDIR of your disc copy. It writes EBOOT.elf beside it.")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def progress(x, text):
    print(f"progress {x:.3f} {text}", flush=True)


def stop(text, code=1):
    print(text, flush=True)
    raise SystemExit(code)


# --- the player's copy ---------------------------------------------------------------------------

def iso_files(f):
    """(path, offset, size) of every file on an ISO 9660 disc."""
    d, code = b"", "latin-1"
    for n in range(16, 48):
        f.seek(n * 2048)
        v = f.read(2048)
        if v[1:6] != b"CD001" or v[0] == 255:
            break
        if v[0] == 1 and not d:
            d = v
        elif v[0] == 2 and v[88:91] in (b"%/@", b"%/C", b"%/E"):
            d, code = v, "utf-16-be"                    # Joliet: the real names; the first list has them cut and in capitals
    if not d:
        return
    todo = [("", *struct.unpack("<I", d[158:162]), *struct.unpack("<I", d[166:170]))]
    while todo:
        base, at, size = todo.pop()
        f.seek(at * 2048)
        b, i, part = f.read(size), 0, None
        while i < size:
            n = b[i]
            if not n:                                   # records do not cross sectors
                i = (i // 2048 + 1) * 2048
                continue
            r = b[i:i + n]
            i += n
            name = r[33:33 + r[32]]
            if name in (b"\0", b"\1"):
                continue
            p = base + name.decode(code).split(";")[0].rstrip(".")
            lba, ln = struct.unpack("<I", r[2:6])[0], struct.unpack("<I", r[10:14])[0]
            if r[25] & 2:
                todo.append((p + "/", lba, ln))
            elif part:                                  # the rest of a file in several extents
                part[2] += ln
                if not r[25] & 0x80:
                    yield tuple(part)
                    part = None
            elif r[25] & 0x80:
                part = [p, lba * 2048, ln]
            else:
                yield p, lba * 2048, ln


def safe(rel):
    p = (DISC / rel).resolve()
    if DISC.resolve() not in p.parents:
        stop("wrong-input game This disc image has a file name that leaves the game's folder.")
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def wanted(rel):
    return rel.upper().startswith("PS3_GAME/") or rel.upper() == "PS3_DISC.SFB"      # not the system update


def check_serial(sfo):
    if SERIAL not in sfo:
        stop("wrong-input game This is not the USA disc of MotorStorm, BCUS-98137. Other versions do not work yet.")


def alone():
    """Two setups at a time would clear each other's work. The lock goes when this program ends, however it ends."""
    try:
        GAME.mkdir(exist_ok=True)
        f = open(GAME / "setup.lock", "w")
    except OSError:
        stop(f"Cannot write in {ROOT}. Move the whole MotorStorm folder to a place you can write to, not Program Files.")
    try:
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        stop("MotorStorm is already being set up in another window. Wait until that one is ready.")
    return f


def program_last(files, name):
    """EBOOT.elf comes last: a setup that was stopped halfway is then not taken for a whole copy."""
    return sorted(files, key=lambda x: name(x).upper().endswith("/EBOOT.ELF"))


def room(need):
    free = shutil.disk_usage(ROOT).free
    if free < need:
        stop(f"Not enough free space on this drive: {need / 1e9:.0f} GB needed, {free / 1e9:.0f} GB free.")


def take_iso(src):
    with open(src, "rb") as f:
        files = program_last([x for x in iso_files(f) if wanted(x[0])], lambda x: x[0])
        sfo = next((x for x in files if x[0].upper() == "PS3_GAME/PARAM.SFO"), None)
        if not sfo:
            stop("wrong-input game No PS3_GAME folder in this image. Choose a MotorStorm disc image.")
        f.seek(sfo[1])
        check_serial(f.read(sfo[2]))
        total, done = sum(x[2] for x in files), 0
        room(total + 3e9)
        for rel, at, size in files:
            p = safe(rel)
            if p.exists() and p.stat().st_size == size:
                done += size
                continue
            tmp = p.with_name(p.name + ".part")
            f.seek(at)
            with open(tmp, "wb") as o:
                while size:
                    b = f.read(min(size, 1 << 23))
                    if not b:
                        stop("wrong-input game The image ends too early. It is damaged or still being copied.")
                    o.write(b)
                    size -= len(b)
                    done += len(b)
                    progress(0.4 * done / total, f"Copying the disc, {done / 1e9:.1f} of {total / 1e9:.1f} GB")
            os.replace(tmp, p)


def take_folder(src):
    src = next((d for d in (src, src.parent, src.parent.parent) if (d / "PS3_GAME").is_dir()), None)
    if not src:
        stop("wrong-input game No PS3_GAME folder in there. Choose the folder that has PS3_GAME in it.")
    if src.resolve() == DISC.resolve():
        return
    try:
        check_serial((src / "PS3_GAME/PARAM.SFO").read_bytes())
    except OSError:
        stop("wrong-input game PS3_GAME has no PARAM.SFO. The copy is not complete.")
    files = program_last([p for p in src.rglob("*") if p.is_file() and wanted(p.relative_to(src).as_posix())], Path.as_posix)
    total, done, linked = sum(p.stat().st_size for p in files), 0, True
    for p in files:
        q, size = safe(p.relative_to(src).as_posix()), p.stat().st_size
        if not (q.exists() and q.stat().st_size == size):
            try:
                if not linked:
                    raise OSError
                os.link(p, q)                           # same drive: no extra space
            except OSError:
                if linked:
                    room(total - done + 3e9)
                linked = False
                tmp = q.with_name(q.name + ".part")
                shutil.copyfile(p, tmp)
                os.replace(tmp, q)
        done += size
        progress(0.4 * done / total, f"Taking over the disc copy, {done / 1e9:.1f} of {total / 1e9:.1f} GB")


def take_program(src):
    if src:
        b = src.read_bytes()
        if b[:4] == b"SCE\0":
            stop("wrong-input program This is the encrypted EBOOT.BIN. " + HOW)
        if hashlib.sha256(b).hexdigest() != SHA:
            stop("wrong-input program This is not the program of the USA disc, version 1.00. " + HOW)
        ELF.parent.mkdir(parents=True, exist_ok=True)
        if not (ELF.exists() and hashlib.sha256(ELF.read_bytes()).hexdigest() == SHA):
            ELF.unlink(missing_ok=True)                 # may be a link to the player's own file
            ELF.write_bytes(b)
    if not ELF.exists():
        stop("wrong-input program The game's decrypted program, EBOOT.elf, is needed too. " + HOW)
    if hashlib.sha256(ELF.read_bytes()).hexdigest() != SHA:
        stop("wrong-input program EBOOT.elf in this copy is not that of the USA disc, version 1.00. " + HOW)


# --- the build -----------------------------------------------------------------------------------

for v in ("PYTHONHOME", "PYTHONPATH"):                    # another Python's settings must not reach ours
    os.environ.pop(v, None)


def run(cmd, what, **kw):
    r = subprocess.run([str(c) for c in cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **kw)
    if r.returncode:
        stop(r.stdout.decode("utf-8", "replace")[-3000:] + f"\n{what} failed (code {r.returncode}).")
    return r.stdout.decode("utf-8", "replace")


def memory():
    """Free memory in bytes: in the chips, and with what Windows can still move to the disk."""
    class Mem(ctypes.Structure):
        _fields_ = [("n", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(x, ctypes.c_ulonglong) for x in ("all", "free", "all_disk", "free_disk", "v", "w", "x")]
    m = Mem(n=ctypes.sizeof(Mem))
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.free, m.free_disk


def jobs():
    """How many programs at a time. Measured: a compiler takes 0.35 GB at the most, the translation 2.1 GB and 0.1 GB more a job."""
    free, disk = memory()
    use = min(free, disk)
    if disk < 3e9:
        stop(f"Not enough free memory: the setup needs about 3 GB, {disk / 1e9:.1f} GB is free. Close other programs, or restart the PC, and try again.")
    if free < 3e9:
        print(f"NOTE: only {free / 1e9:.1f} GB of memory is free, the setup needs about 3 GB. It will be slow. Closing other programs helps.", flush=True)
    return max(1, min((os.cpu_count() or 2) - 1, int((use - 1e9) / 0.5e9)))


def avx2():
    # PF_AVX2_INSTRUCTIONS_AVAILABLE: the processor has it and Windows saves its registers. Older Windows 10 says no.
    return bool(ctypes.windll.kernel32.IsProcessorFeaturePresent(40)) and os.environ.get("MS_CPU") != "plain"


def v3():
    """AVX2, FMA, BMI, LZCNT and MOVBE, all of them: cpu.c asks the processor. MS_CPU=plain: build for any PC, slower."""
    if not avx2():
        return False
    exe = OBJ / "cpu.exe"
    try:
        run([TOOLS / "llvm/bin/clang.exe", "-O1", "-static", TOOLS / "cpu.c", "-o", exe], "The processor check")
        return subprocess.run([str(exe)]).returncode == 3
    except (OSError, SystemExit):                       # a virus scanner in the way: the slower build works too
        return False


def build():
    gen = OBJ / "generated"
    shutil.rmtree(OBJ, ignore_errors=True)
    gen.mkdir(parents=True)
    n = jobs()
    progress(0.41, "Translating the game's program (a few minutes)")
    said = run([sys.executable, "-u", TOOLS / "lift.py"], "Translating the program",
               env={**os.environ, "PYTHONUTF8": "1", "RECOMP_TOOLS": str(TOOLS), "MS_ELF": str(ELF), "MS_OUT": str(gen), "MS_JOBS": str(n)})
    if "plugins: no cache_ps3" in said:
        print("NOTE: this disc copy is not complete: cache_ps3.dat, .cnk or .txt is missing from PS3_GAME\\USRDIR. The game needs them. "
              "The setup goes on, but the sound effects are left slow and the game will probably not start.", flush=True)

    sdk, port = TOOLS / "ps3recomp", TOOLS / "port"
    inc = [f"-I{gen / 'ppu'}", f"-I{sdk / 'include'}", *(f"-I{sdk / 'runtime' / d}" for d in ("ppu", "spu", "memory", "syscalls", "platform")),
           f"-I{sdk / 'libs/video'}", f"-I{port}"]
    # An attribute the compiler does not know stops the build: an ignored __declspec(thread) gives all threads one variable. "-w" would hide that.
    base = ["-D_WIN32_WINNT=0x0A00", "-DNDEBUG", "-O2", "-Wno-everything", "-Werror=unknown-attributes", "-fno-strict-aliasing", "-fwrapv", "-msse4.1", *inc]
    fast = v3()
    print("Building for this processor's fast instructions (AVX2, FMA)." if fast else
          "This processor has no AVX2 or FMA: building for any processor, the game will be slower.", flush=True)
    cxx, cc = ["-std=gnu++20", *base], ["-std=gnu17", "-DSPU_USE_DISPATCH_MT", *base]
    # As in port/CMakeLists.txt (PPU_V3, PPU_FLAT). Never without -ffp-contract=off: with FMA there clang would round differently.
    order = ["-fms-volatile"]   # volatile accesses keep the ones around them in order, as the runtime expects; not needed in the translated PPU code, which has its own fences
    ppu = cxx + ["-ffp-contract=off", "-DPPU_MM_FLAT"] + (["-march=x86-64-v3"] if fast else [])
    todo = [(p, ppu) for p in (gen / "ppu").glob("*.cpp")]
    todo += [(p, cxx + order + (["-DMS_V3"] if fast else [])) for p in port.glob("*.cpp")]
    todo += [(sdk / f"runtime/ppu/{x}.cpp", cxx + order) for x in ("ppu_loader", "ppu_hle", "ppu_fs", "ppu_sysprx")]
    # The SPU code, with AVX2 where there is: the sound mixer has a deadline. The interpreter runs the sound plugins, so it is
    # built here too; the linker then leaves the runtime library's copy out.
    spu = cc + order + ["-ffp-contract=off"] + (["-mavx2"] if avx2() else [])
    todo += [(p, spu) for p in [*(gen / "spu").rglob("*.c"), *(sdk / f"runtime/spu/{x}.c" for x in ("spu_dispatch_mt", "spu_interp"))]]
    todo.sort(key=lambda t: -t[0].stat().st_size)       # the big ones first
    clang, objs = TOOLS / "llvm/bin", []

    def one(i, src, flags):
        o = OBJ / f"{i}.o"
        run([clang / ("clang++.exe" if src.suffix == ".cpp" else "clang.exe"), *flags, "-c", src, "-o", o], f"Compiling {src.name}")
        return o
    with cf.ThreadPoolExecutor(n) as ex:
        fs = [ex.submit(one, i, *t) for i, t in enumerate(todo)]
        try:
            for k, f in enumerate(cf.as_completed(fs), 1):
                objs.append(f.result())
                progress(0.5 + 0.47 * k / len(fs), f"Building the game, part {k} of {len(fs)}")
        except BaseException:
            ex.shutdown(cancel_futures=True)
            raise
    progress(0.98, "Putting the game together")
    rsp = OBJ / "link.rsp"
    rsp.write_text("\n".join(f'"{o.as_posix()}"' for o in sorted(objs)), encoding="utf-8")
    EXE.parent.mkdir(parents=True, exist_ok=True)
    run([clang / "clang++.exe", "-O2", "-static", "-s", f"@{rsp}", TOOLS / "lib/manifest.o", TOOLS / "lib/libps3recomp_runtime.a",
         *(f"-l{x}" for x in (TOOLS / "lib/libs.txt").read_text().split()), "-o", EXE], "Linking")
    shutil.rmtree(OBJ, ignore_errors=True)


def main():
    game = program = None
    for a in sys.argv[1:]:
        k, _, v = a.partition("=")
        if k == "--game" and v:
            game = Path(v)
        elif k == "--program" and v:
            program = Path(v)
        elif a.startswith("--"):
            stop(f"Unknown option {a}")
        elif Path(a).suffix.lower() in (".elf", ".bin"):
            program = Path(a)
        else:
            game = Path(a)
    built = READY.exists() and READY.read_text().strip() == BUILD and EXE.exists() and ELF.exists()
    if built and not (game or program):
        return progress(1, "Already built")
    for p, i in ((game, "game"), (program, "program")):
        if p and not p.exists():
            stop(f"wrong-input {i} {p} does not exist.")
    lock, t = alone(), time.time()
    if game:
        (take_folder if game.is_dir() else take_iso)(game)
    elif not (DISC / "PS3_GAME/PARAM.SFO").exists():
        stop("wrong-input game Choose your copy of the disc first.")
    take_program(program)
    if built:
        return progress(1, "Already built")
    room(3e9)
    READY.unlink(missing_ok=True)
    build()
    READY.write_text(BUILD)
    progress(1, f"Ready to play, built in {(time.time() - t) / 60:.0f} minutes")


if __name__ == "__main__":
    try:
        main()
    except OSError as e:                                    # a full disk, a file in use, no permission
        stop(f"The setup stopped: {e}")
