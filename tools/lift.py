"""Step 3: translate the player's own EBOOT.elf (BCUS-98137 v01.00) to C++ and C.

    .venv/Scripts/python.exe tools/lift.py            everything
    .venv/Scripts/python.exe tools/lift.py --only spu

Writes generated/. That is the game's own code in another form: never publish it.
"""
import argparse, concurrent.futures as cf, hashlib, os, subprocess, sys, time
from pathlib import Path

P = Path(__file__).resolve().parent.parent
SDK = Path(os.environ.get("RECOMP_TOOLS", r"I:\Claude Projects\_SDKs\Recomp tools"))
T = SDK / "ps3recomp/tools"
ELF = Path(os.environ.get("MS_ELF", P / "game/disc/PS3_GAME/USRDIR/EBOOT.elf"))
SHA = "8e0abf4f611752f74f0f726f77f25e7bfef043c964451b96cffe5cf2089f3886"
G = Path(os.environ.get("MS_OUT", P / "generated"))
CODE_END = "0xCA776C"
SETJMP, LONGJMP = "0xBA7E58", "0xBA7F7C"      # the game's own pair; its Lua uses them for errors
# SPURS policy module of the job system: (file offset, size, link address, entry).
POLICY = ("spu_policy_F35180", 0xF35180, 0x2B80, 0xA00, 0xA00)
# Words of the program changed before it is translated: address: (file offset, old, new).
PATCHES = {
    # The game's wait for the graphics chip gives up after 4 s, resets it and goes on out of step. The first frame of a race
    # compiles its shaders and can take longer on a PC: wait 1024 s. sldi r28,r3,2 -> sldi r28,r3,10
    0xBFBC60: (0xBEBC60, 0x787C1764, 0x787C5564),
}
IMAGES = (("spu_multistream_E4C180", 0xE4C180, 57200), ("spu_havok_E75380", 0xE75380, 124150))


def run(name, *cmd):
    t = time.time()
    with open(G / f"{name}.log", "w", encoding="utf-8") as f:
        r = subprocess.run([sys.executable, *map(str, cmd)], stdout=f, stderr=subprocess.STDOUT)
    if r.returncode:
        raise SystemExit(f"{name} failed, see {G / name}.log\n" + (G / f"{name}.log").read_text(errors="replace")[-2500:])
    print(f"{name}: ok, {time.time() - t:.0f} s", flush=True)


def ppu():
    (G / "meta").mkdir(parents=True, exist_ok=True)
    (G / "ppu").mkdir(exist_ok=True)
    data = bytearray(ELF.read_bytes())
    for at, old, new in PATCHES.values():
        assert data[at:at + 4] == old.to_bytes(4, "big"), hex(at)
        data[at:at + 4] = new.to_bytes(4, "big")
    elf = G / "meta/EBOOT.elf"
    elf.write_bytes(data)
    run("loader", T / "ppu_loader.py", elf, "-o", G / "meta")
    run("find", T / "find_functions.py", elf, "--seed-json", G / "meta/EBOOT.functions.json", "--output", G / "meta/found.json")
    run("ppu", T / "ppu_lifter.py", elf, "--functions", G / "meta/found.json", "--hle-stubs", G / "meta/EBOOT.imports.json",
        "--code-end", CODE_END, "--source-name", "ppu_recomp.cpp", "--chunks", 64, "--jobs", os.environ.get("MS_JOBS", 12),
        "--setjmp", SETJMP, "--longjmp", LONGJMP, "-o", G / "ppu")


def spu():
    sys.path.insert(0, str(T))
    from wrap_spu_elf import wrap
    img, out = G / "images", G / "spu"
    img.mkdir(parents=True, exist_ok=True)
    out.mkdir(exist_ok=True)
    data = ELF.read_bytes()
    for name, at, size in IMAGES:
        assert data[at:at + 4] == b"\x7fELF", name
        (img / f"{name}.elf").write_bytes(data[at:at + size])
    name, at, size, base, entry = POLICY
    (img / f"{name}.elf").write_bytes(wrap(data[at:at + size], base=base, entry=entry, symbols=[]))
    run("spu", T / "build_spu_workloads.py", "--images", img, "--lifted", out, "--out", out / "spu_workloads.c",
        "--title", "MotorStorm", "--constructor", "--relift")
    run("jobs", T / "lift_jobmods.py", "--engine-elf", ELF, "--out", out, "--register", out / "jobmods_register.c",
        "--symbol-prefix", "ms1")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["ppu", "spu"])
    a = ap.parse_args()
    if hashlib.sha256(ELF.read_bytes()).hexdigest() != SHA:
        raise SystemExit("this is not the decrypted program of BCUS-98137 v01.00")
    G.mkdir(exist_ok=True)
    with cf.ThreadPoolExecutor(2) as ex:
        for f in [ex.submit(j) for n, j in (("ppu", ppu), ("spu", spu)) if a.only in (None, n)]:
            f.result()
