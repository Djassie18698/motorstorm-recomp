"""Step 0 for MotorStorm: read-only survey of a decrypted PS3 program.

    .venv/Scripts/python.exe tools/survey.py game/EBOOT.elf

Runs the ps3recomp readers and the porting playbook's scanners side by side and
writes analysis/<name>/ with summary.md. It never changes the program.
"""
import argparse, collections, concurrent.futures as cf, hashlib, json, os, re, subprocess, sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
SDK = Path(os.environ.get("RECOMP_TOOLS", r"I:\Claude Projects\_SDKs\Recomp tools"))
KIT, SCAN = SDK / "ps3recomp", SDK / "ps3-porting-playbook/kit/tools/scan"


def known_nids(work):
    """NIDs that have a handler in the toolkit, from its own table generator."""
    out = work / "hle_nids.cpp"
    r = subprocess.run([sys.executable, str(KIT / "tools/gen_hle_nids.py"), "--all", "--out", str(out)],
                       capture_output=True, text=True, cwd=KIT)
    if r.returncode or not out.exists():
        raise SystemExit("gen_hle_nids.py failed:\n" + r.stdout + r.stderr)
    known = {int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{8})", out.read_text(errors="replace"))}
    # Handlers registered by hand in the runtime, by number or by name.
    for src in [*KIT.glob("runtime/**/*.c*"), *KIT.glob("libs/**/*.c*")]:
        if {"tests", "host"} & set(src.parts):
            continue
        text = src.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r"ps3_hle_register\w*\(\s*(?:0x([0-9A-Fa-f]{8})u?|ps3_compute_nid\(\s*\"(\w+)\"\s*\))\s*,", text):
            known.add(int(m[1], 16) if m[1] else nid_of(m[2]))
    return known


def nid_of(name):
    salt = bytes.fromhex("6759659904250490566427499489741A")
    return int.from_bytes(hashlib.sha1(name.encode() + salt).digest()[:4], "little")


def name_of(nid):
    r = subprocess.run([sys.executable, str(KIT / "tools/nid_database.py"), "--lookup", f"0x{nid:08X}"],
                       capture_output=True, text=True)
    return r.stdout.strip().split("->")[-1].strip() if "->" in r.stdout else "unknown name"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("elf", type=Path)
    elf = ap.parse_args().elf.resolve()
    data = elf.read_bytes()
    if data[:4] == b"SCE\0":
        raise SystemExit("still encrypted: decrypt it with RPCS3 first (Utilities > Decrypt PS3 Binaries)")
    if data[:6] != b"\x7fELF\x02\x02":
        raise SystemExit("not a 64-bit big-endian ELF: not a PS3 main program")
    work = PROJECT / "analysis" / elf.stem
    work.mkdir(parents=True, exist_ok=True)
    py = [sys.executable]
    jobs = {
        "loader": py + [str(KIT / "tools/ppu_loader.py"), str(elf), "-o", str(work)],
        "elf": py + [str(KIT / "tools/elf_parser.py"), str(elf), "--all"],
        "spu_images": py + [str(KIT / "tools/extract_spu_images.py"), str(elf), "--output", str(work / "spu")],
        "scan_eboot": py + ["-I", str(SCAN / "scan_eboot.py"), str(elf)],
        "raw_spu": py + ["-I", str(SCAN / "raw_spu.py"), str(elf)],
        "spu_programs": py + ["-I", str(SCAN / "spu_programs.py"), str(elf), str(work / "spu_kit")],
    }

    def run(item):
        name, cmd = item
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        (work / f"{name}.txt").write_text(r.stdout + r.stderr, encoding="utf-8")
        none = name == "spu_images" and "No SPU images found" in r.stdout  # an answer, not a failure
        return name, 0 if none else r.returncode

    with cf.ThreadPoolExecutor(4) as ex:
        nids = ex.submit(known_nids, work)
        codes = dict(ex.map(run, jobs.items()))
        known = nids.result()

    lines = [f"# Survey of {elf.name}", "", f"- size {len(data):,} bytes",
             f"- SHA-256 `{hashlib.sha256(data).hexdigest()}`"]
    lines += [f"- step `{n}`: " + ("ok" if c == 0 else f"FAILED ({c}), see {n}.txt") for n, c in codes.items()]
    if codes["loader"] == 0:
        funcs = json.loads((work / f"{elf.stem}.functions.json").read_text())
        per, missing = collections.Counter(), []
        for i in json.loads((work / f"{elf.stem}.imports.json").read_text()):
            nid = i["nid"] if isinstance(i["nid"], int) else int(i["nid"], 16)
            per[i["library"]] += 1
            if nid not in known:
                missing.append((i["library"], nid))
        lines += [f"- functions: {len(funcs):,}",
                  f"- imports: {sum(per.values())} in {len(per)} libraries, {len(missing)} without a handler in ps3recomp",
                  "", "| Library | Imports |", "|---|---|"]
        lines += [f"| {k} | {v} |" for k, v in per.most_common()]
        lines += ["", "## Imports without a handler", ""] + ([f"- {l} 0x{n:08X} {name_of(n)}" for l, n in missing] or ["none"])
    texts = {m.decode() for m in re.findall(rb"[ -~]{6,160}", data)}
    pat = re.compile(r"havok|multistream|spurs|bink|psarc|\bSDK\b|cellgcm|vsync|scaleform", re.I)
    lines += ["", "## Telling texts", ""] + [f"- `{t}`" for t in sorted(t for t in texts if pat.search(t))[:60]]
    (work / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 1 if any(codes.values()) else 0


sys.exit(main())
