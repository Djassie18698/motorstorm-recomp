"""settingstest.py: data\\settings.ini as the launcher reads it (release/settings.h), and its settings against release/recomplauncher.json.
Needs a C compiler: CC (clang of llvm-mingw, as for the release), or clang-cl."""
import json, os, re, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
bad = []


def check(name, ok, *more):
    print("ok  " if ok else "FAIL", name, *([] if ok else more))
    if not ok:
        bad.append(name)


def table():
    """The settings of settings.h: name -> (default, variable or None, choices)."""
    src = (HERE / "../../release/settings.h").read_text(encoding="utf-8")
    src = src[src.index("} setting[] = {"):src.index("enum { SETTINGS")]
    row = r'\{ "([\w.]+)", "([^"]*)"(?:, (?:NULL|L"(\w+)"), \{ (NULL|[^}]*?) \})?'
    return {n: (d, v or None, re.findall(r'"([^"]*)"', c or "")) for n, d, v, c in re.findall(row, src)}


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    exe, cc = tmp / "settingstest.exe", os.environ.get("CC", "clang-cl")
    flags = ["/nologo", "/std:c17", "/D_CRT_SECURE_NO_WARNINGS", f"/Fe{exe}", f"/Fo{tmp}\\"] if Path(cc).stem == "clang-cl" else ["-municode", "-Wall", "-Werror", "-o", str(exe)]
    subprocess.run([cc, *flags, str(HERE / "settingstest.c")], check=True)
    ini = tmp / "settings.ini"

    def run(text=None):
        """-> (what the game gets, the file afterwards)"""
        if text is None:
            ini.unlink(missing_ok=True)
        else:
            ini.write_bytes(text.encode("latin1"))
        out = subprocess.run([exe, ini], check=True, capture_output=True, text=True).stdout
        return dict(l.split("=", 1) for l in out.splitlines()), ini.read_bytes().decode("latin1")

    def lines(text):
        return dict(l.split("=", 1) for l in text.replace("\r", "").split("\n") if "=" in l and not l.startswith(";"))

    T = table()
    base, new = run()
    check("a new file has every setting with its default", lines(new) == {n: t[0] for n, t in T.items()}, new)
    check("the game gets the defaults", all(base[t[1]] == t[0] for t in T.values() if t[1]), base)
    again, same = run(new)
    check("reading it again changes nothing", (again, same) == (base, new))

    for name, (default, var, choices) in T.items():
        if not var:
            continue
        for v in choices:
            check(f"{name}={v}", run(f"{name}={v}\n")[0] == {**base, var: v})
        for v in ("", "7", "abc", "-1", "1e9", "0 1", "\xff" * 90, choices[0] + "x"):
            check(f"{name}={v[:9]!r} counts as the default", run(f"{name}={v}\n")[0] == base)
    check("spaces and True are fine", run("  fullscreen =  True  \n")[0] == {**base, "PS3RECOMP_FULLSCREEN": "1"})
    check("a comment is not a setting", run("; fullscreen=1\n")[0] == base)

    old = "; my own words\r\nfullscreen=1\r\nkey.cross=Z|Space\r\nkey.up=Nonsense\r\nsomething=else"     # 0.5.3's file, no line end
    got, after = run(old)
    check("an older file: its text stays as it is", after.startswith(old + "\r\n"), after)
    check("an older file: what was missing is added once", lines(after) == {**{n: t[0] for n, t in T.items()}, "fullscreen": "1",
          "key.cross": "Z|Space", "key.up": "Nonsense", "something": "else"} and after.count("key.down=") == 1, after)
    keys = got["PAD_KEYS"].split(",")
    check("an older file: the player's values count", got["PS3RECOMP_FULLSCREEN"] == "1" and "cross=90" in keys and "cross=32" in keys, got)
    check("an unknown key counts as the default", "up=38" in keys, keys)
    check("no key for a button is allowed", "up=0" in run("key.up=\n")[0]["PAD_KEYS"].split(","))
    check("the second start adds nothing", run(after)[1] == after)

    # the same settings in RecompLauncher
    R = json.loads((HERE / "../../release/recomplauncher.json").read_text(encoding="utf-8"))
    check("recomplauncher.json: new file", R["config"][0]["new"] == {n: t[0] for n, t in T.items()}, R["config"][0]["new"])
    seen = {}
    for s in R["settings"]:
        for n, v in s["defaults"].items():
            seen[n] = (v, [c["set"][n] for c in s["choices"]] if "choices" in s else [])
    check("recomplauncher.json: settings", {n: (d, sorted(c)) for n, (d, c) in seen.items()} == {n: (t[0], sorted(t[2])) for n, t in T.items()}, seen)

print("all good" if not bad else f"{len(bad)} failed")
sys.exit(bool(bad))
