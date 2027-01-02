"""Step 3: translate the player's own EBOOT.elf (BCUS-98137 v01.00) to C++ and C.

    .venv/Scripts/python.exe tools/lift.py            everything
    .venv/Scripts/python.exe tools/lift.py --only spu

Writes generated/. That is the game's own code in another form: never publish it.
"""
import argparse, concurrent.futures as cf, hashlib, json, os, re, struct, subprocess, sys, time
from pathlib import Path

P = Path(__file__).resolve().parent.parent
SDK = Path(os.environ.get("RECOMP_TOOLS", r"I:\Claude Projects\_SDKs\Recomp tools"))
T = SDK / os.environ.get("MS_TOOLKIT", "ps3recomp") / "tools"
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
# Words that are swapped while the game runs, by a switch in port/main.cpp: address: (old, new, switch), and for some a byte
# of the object at hand that has to be set too. The game's clock steps
# n/60 s per picture. The race sets n = 2 and the menus n = 1; ms_fps60 gives the race n = 1 as well. A clock can also follow
# the real time a picture took instead of counting on n (the game's own FrameRateMode "Compensation"): ms_compensate.
SWITCHES = {
    0x4EE718: (0x38800002, 0x38800001, "ms_fps60"),       # li r4,2 -> li r4,1  start of a race
    0x013034: (0x39000002, 0x39000001, "ms_fps60"),       # li r8,2 -> li r8,1  start of the game
    0x013030: (0x38C00000, 0x38C00001, "ms_compensate"),  # li r6,0 -> li r6,1  for each of the three clocks
    0x400400: (0x38C00000, 0x38C00001, "ms_compensate"),
    0x40044C: (0x38C00000, 0x38C00001, "ms_compensate"),
    # ShadowsEnabled(true) in scripts/globalparams.lua: the game stores 0 instead of what the script says. Ten places of the game
    # read it, so it does not build, cull or draw the shadow map at all.
    0x3DC7B8: (0x54000FFE, 0x38000000, "ms_no_shadows"),  # srwi r0,r0,31 -> li r0,0
    # WorldMotionBlurBase, CarMotionBlurBase and BoostBlurEnabled there: stored as 0, 0 and false. They are the strength of the
    # motion vectors the scene draws next to its colours; the boost raises the first two only when it is enabled.
    0x3DCF38: (0xFC200818, 0xEC210828, "ms_no_blur"),     # frsp f1,f1 -> fsubs f1,f1,f1
    0x3DCE60: (0xFC200818, 0xEC210828, "ms_no_blur"),
    0x3DCDC0: (0x54000FFE, 0x38000000, "ms_no_blur"),
    # Cheats, for the player's vehicle only: byte 0x12C of a vehicle says whether it is the player's.
    # Boosting adds to the vehicle's heat (+0x42C) up to 1 at one speed and from 1 to 2 at another; at 2 it explodes.
    0x2D871C: (0xEC2D083A, 0x60000000, "ms_endless_boost", "r31+0x12C"),    # fmadds f1,f13,f0,f1 -> nop
    0x2D8A6C: (0xEC21002A, 0x60000000, "ms_endless_boost", "r31+0x12C"),    # fadds f1,f1,f0 -> nop
    # The one function for hits and explosions does nothing below a strength of 1 (the strongest is 100): ask for 10000.
    # And a hit no longer lowers the vehicle's condition (+0x214, from 100 down).
    0x2D6128: (0xC002D794, 0xC002D950, "ms_no_damage", "r3+0x12C"),         # lfs f0,-10348(r2) -> lfs f0,-9904(r2)
    0x2D96D4: (0xD01D0214, 0x60000000, "ms_no_damage", "r29+0x12C"),        # stfs f0,532(r29) -> nop
}
IMAGES = (("spu_multistream_E4C180", 0xE4C180, 57200), ("spu_havok_E75380", 0xE75380, 124150))

MIXER = "spu_multistream_E4C180"               # Sony's sound mixer; it loads its effects as separate programs
PLUGIN_ID = 300                                # first image id of those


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
    (G / "meta/switches.json").write_text(json.dumps({"patches": [
        {"addr": hex(a), "orig": hex(o), "new": hex(n), "guard": g, **({"when": w[0]} if w else {})}
        for a, (o, n, g, *w) in SWITCHES.items()]}))
    run("ppu", T / "ppu_lifter.py", elf, "--functions", G / "meta/found.json", "--hle-stubs", G / "meta/EBOOT.imports.json",
        "--code-end", CODE_END, "--source-name", "ppu_recomp.cpp", "--chunks", 64, "--jobs", os.environ.get("MS_JOBS", 12),
        "--setjmp", SETJMP, "--longjmp", LONGJMP, "--insn-patches", G / "meta/switches.json", "--reg-locals", "-o", G / "ppu")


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
    plugins(img, out)


def plugin_starts(e):
    """Every place in a plugin's code where a function can start that nothing calls directly: behind a jump, after the padding."""
    sho, (n, names) = struct.unpack_from(">I", e, 32)[0], struct.unpack_from(">HH", e, 48)
    sh = [struct.unpack_from(">10I", e, sho + 40 * i) for i in range(n)]
    text = next(s for s in sh if e[sh[names][4] + s[0]:].split(b"\0")[0] == b".text")
    out, after = [], False
    for i in range(0, text[5], 4):
        w = struct.unpack_from(">I", e, text[4] + i)[0]
        if after and w and w >> 21 not in (0x001, 0x201):
            out.append(text[3] + i)
            after = False
        after |= w >> 21 == 0x1A8 or w >> 23 in (0x64, 0x60)
    return out


def plugins(img, out):
    """The mixer's effects (echo, filter, compressor, ...) are files in the disc's archive."""
    from build_spu_workloads import debase_includes
    from discfiles import Archive
    disc = ELF.parent
    if not all((disc / f"cache_ps3.{x}").exists() for x in ("dat", "cnk", "txt")):
        print("plugins: no cache_ps3.dat, .cnk and .txt beside the program, the sound effects stay interpreted (slower)", flush=True)
        return
    arc, seen, todo = Archive(disc, ELF), {}, []
    for name in sorted(n for n in arc.files if n.endswith(".pic")):
        e = arc.read(name)
        assert e[:4] == b"\x7fELF", name
        off, va, _, size = struct.unpack_from(">4I", e, 56)
        code = e[off:off + size]
        if code in seen.values():
            continue
        key = "mplug_" + re.sub(r"\W", "_", Path(name).stem.replace("mstream_dsp_", "")) + "_" + hashlib.sha256(code).hexdigest()[:8]
        seen[key] = code
        (img / "plugins").mkdir(exist_ok=True)
        (img / "plugins" / f"{key}.elf").write_bytes(e)
        todo.append((key, va, plugin_starts(e)))
    def lift(t):
        key, va, starts = t
        elf = img / "plugins" / f"{key}.elf"
        (out / key).mkdir(exist_ok=True)
        run(key, T / "spu_lifter.py", elf, "--auto-functions", elf, "--reloc", "--extra-funcs", ",".join(map(hex, starts)),
            "--symbol-prefix", key + "_", "-o", out / key)
        for f in ("spu_recomp.c", "spu_recomp.h"):
            debase_includes(str(out / key / f))
    with cf.ThreadPoolExecutor(int(os.environ.get("MS_JOBS", 12))) as ex:
        list(ex.map(lift, todo))
    host = int(re.search(rf"spu_begin_image\((\d+)\); {MIXER}_", (out / "spu_workloads.c").read_text(encoding="utf-8"))[1])
    c = ["/* Generated by tools/lift.py: the sound mixer's effects, recognized by content when it loads them. */",
         '#include "spu_overlay_residency.h"', "extern void spu_begin_image(int);"]
    for key, va, _ in todo:
        c += [f"extern void {key}_spu_recomp_register(void);", f"static const unsigned char {key}[{len(seen[key])}] = {{",
              *(",".join(map(str, seen[key][i:i + 32])) + "," for i in range(0, len(seen[key]), 32)), "};"]
    c += ["__attribute__((constructor)) static void register_plugins(void)", "{"]
    for i, (key, va, _) in enumerate(todo, PLUGIN_ID):
        c += [f"    spu_begin_image({i}); {key}_spu_recomp_register();",
              f"    spu_overlay_register_plugin({key}, sizeof {key}, 0x{va:X}, {i}, {host});"]
    (out / "plugins_register.c").write_text("\n".join(c + ["    spu_begin_image(0);", "}", ""]), encoding="utf-8", newline="\n")
    print(f"plugins: {len(todo)} sound effects", flush=True)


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
