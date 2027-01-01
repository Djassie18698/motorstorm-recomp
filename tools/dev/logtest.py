"""logtest.py: what the launcher's log (release/log.h) keeps when a game writes far too much. Needs a C compiler: CC, or clang-cl."""
import os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
GAME, USER = r"D:\Spiele\Motor Storm", r"C:\Users\Jane Doe"
MOST = 2_000_000                                    # RecompLauncher sends the last 2 MB
bad = []


def check(name, ok):
    print("ok  " if ok else "FAIL", name)
    if not ok:
        bad.append(name)


def words(i):
    """Letters only: every line its own kind, so none is left out as a repeat."""
    return "".join(chr(97 + i // 26 ** k % 26) for k in range(5))


def run(exe, tmp, text, all_lines):
    src, out = os.path.join(tmp, "in.txt"), os.path.join(tmp, "out.log")
    with open(src, "wb") as f:
        f.write(text.encode())
    env = dict(os.environ, USERPROFILE=USER)
    env.pop("MS_LOG_ALL", None)
    if all_lines:
        env["MS_LOG_ALL"] = "1"
    subprocess.run([exe, src, out, GAME], check=True, env=env)
    with open(out, "rb") as f:
        raw = f.read()
    return raw, raw.decode().split("\r\n")


def status(i):
    return f"[status] {i // 6}:{i % 6}0 30.0 fps, lowest 29.8, longest picture 41 ms, silent 0.0%, gaps 0, underruns 0, draws lost {i}"


with tempfile.TemporaryDirectory() as tmp:
    exe = os.path.join(tmp, "logtest.exe")
    cc = os.environ.get("CC", "clang-cl")
    src = os.path.join(HERE, "logtest.c")
    subprocess.run([cc, "/nologo", "/O2", "/D_CRT_SECURE_NO_WARNINGS", src, "/Fe" + exe, "/Fo" + os.path.join(tmp, "logtest.obj"), "/link", "advapi32.lib"] if "clang-cl" in cc
                   else [cc, "-O2", "-municode", src, "-o", exe, "-ladvapi32"], check=True)

    # A small log: nothing is left out but repeats.
    raw, got = run(exe, tmp, "".join(f"[x] step {i}\n" for i in range(20)) + status(3) + "\n", False)
    check("small: five of a kind, and no word about a full file", sum(l.startswith("[x]") for l in got[:got.index("[log] the last lines, complete:")]) == 5
          and b"is full" not in raw)
    check("small: the last lines and the end", "[log] the game ended after 2:35 with code 3221225477 (0xC0000005)" in got)

    # Far too much, in both ways of writing. The normal way keeps one line of each kind here, up to its 4096 kinds; paths with the player's names among those that matter.
    late = [f"[D3D12] Present failed: 0x887A0005, device removed (reason 0x887A0006); in {USER}\\AppData and {GAME}\\game",
            f"[CRASH] module {GAME.replace(chr(92), '/').lower()}/game/MotorStorm-game.exe", "[quit] ending it"]
    lines, n = [], 0
    for i in range(30_000):
        lines.append(f"[{words(i)}] a line of its own in {USER}\\Saved Games, {'x' * 400}")
        if i % 250 == 249:
            lines.append(status(n))
            n += 1
        if i == 25_000:
            lines += late
    for all_lines in (False, True):
        how = "all lines" if all_lines else "normal"
        raw, got = run(exe, tmp, "\n".join(lines) + "\n", all_lines)
        end = got.index("[log] the last lines, complete:")
        body = got[:end]
        at = [i for i, l in enumerate(body) if "this file is full" in l]
        check(f"{how}: says once that it is full", len(at) == 1)
        check(f"{how}: every status line is there, whole and in order", [l for l in body if l.startswith("[status]")] == [status(i) for i in range(n)])
        after = body[at[0] + 1:] if at else []
        check(f"{how}: after that only lines that matter", bool(after) and all(l.startswith(("[status]", "[D3D12] Present failed", "[CRASH]", "[quit]")) or not l for l in after))
        check(f"{how}: a failed Present, a crash and the end are among them", sum(l.startswith(("[D3D12] Present failed", "[CRASH]", "[quit]")) for l in after) == 3)
        check(f"{how}: no names", b"jane" not in raw.lower() and b"spiele" not in raw.lower() and b"<user>" in raw and b"<game>" in raw)
        check(f"{how}: the last 150 lines and how it ended", got[end + 1:end + 151] == [l.replace(USER, "<user>") for l in lines[-150:]]
              and "the game ended after" in got[-2])
        check(f"{how}: {len(raw):,} bytes, under {MOST:,}", len(raw) < MOST)

    # The reserve full as well, and the longest lines there are.
    raw, got = run(exe, tmp, "".join(f"[{words(i)}] {'y' * 1100}\n" for i in range(3000)) + "".join(status(i) + "\n" for i in range(9000)) + "".join(f"[{words(i)}] {'z' * 1100}\n" for i in range(3000, 3200)), False)
    check(f"everything full: {len(raw):,} bytes, under {MOST:,}", len(raw) < MOST)
    check("everything full: a good part of the status lines, and the end", sum(l.startswith("[status]") for l in got) > 2500 and "the game ended after" in got[-2])

print("FAIL" if bad else "PASS")
sys.exit(bool(bad))
