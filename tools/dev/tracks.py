"""Drives every race of the game at its normal speed (30 fps) and gives one table: is it fast enough everywhere?

    tracks.py run SET --exe PROGRAM [--races 4.1,19.0] [--count N] [--minutes M]
    tracks.py table SET [--worst]            what is there so far, --worst: slowest first
    tracks.py list                           the races in the order they are run

SET is a name for one version of the program. A race takes 4 to 5 minutes, all 68 some 5 hours, so this runs in parts: a race
with a result is left out the next time, and the first races cover every track, then every track with every kind of vehicle.
Each race takes the shared lock build/agents/game.lock and leaves it free for 20 s afterwards. The game is muted and off screen.
A race that was not really driven, or where the program stopped, is no result: it is tried twice at most, and the table says so.

Results: build/tracks/SET/T.R.json (T ticket from 1, R race from 0, as in tk.sh). Logs and pictures: build/runs/tr_SET_T.R
"""
import argparse, collections, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

P = Path(r"I:\Recomps\MotorStorm")                                  # where the game, the saves and the runs are, also from a worktree
HERE = Path(__file__).resolve().parent
LOCK = P / "build/agents/game.lock"
SH = shutil.which("sh") or r"C:\Program Files\Git\usr\bin\sh.exe"
START = 15                                                          # readings of 20 pictures: intro and grid, as in the other figures
sys.path.insert(0, str(HERE.parent))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def races():
    """(ticket, race, track, vehicle, laps, name) of the disc's own list, a mix of all tracks and vehicles first."""
    from discfiles import Archive
    u = P / "game/disc/PS3_GAME/USRDIR"
    all_, last, t, r = [], None, 0, 0
    for line in Archive(u, u / "EBOOT.elf").read("data/databases/tickets.csv").decode("latin-1").splitlines():
        c = [x.strip() for x in line.split(",")]
        if len(c) < 10:
            continue
        r = r + 1 if c[1] == last else 0
        t += c[1] != last
        last = c[1]
        all_.append((t, r, c[6], c[8].lower(), int(c[9]), c[7]))
    seen, first, second, rest = collections.Counter(), [], [], []
    for x in all_:
        (first if not seen[x[2]] else second if not seen[x[2:4]] else rest).append(x)
        seen[x[2]] += 1
        seen[x[2:4]] += 1
    return first + second + rest


def speed(log):
    """The readings of the race: frame rates of 20 pictures each, silent sound per 5 s, errors."""
    waits, race, fps, silent, bad = 0, False, [], [], 0
    for l in open(log, encoding="latin-1"):
        if "semaphore_wait" in l:
            waits += 1
        elif "CreateTask(" in l:
            if waits > 3000 and not race:
                race, fps, silent = True, [], []
            waits = 0
        elif m := re.match(r"\[PERF\] +([\d.]+) fps", l):
            fps.append(float(m[1]))
        elif m := re.search(r"\[audio-rate\].*?silent +([\d.]+)%", l):
            silent.append(float(m[1]))
        if re.search(r"device removed|DXGI_ERROR|887A|index buffer full|FATAL", l):
            bad += 1
    return (fps, silent, bad) if race else ([], [], bad)


def drive(log):
    """What the test driver did: vehicles, laps, metres, times stuck."""
    d = {"vehicles": 0, "laps": 0, "metres": 0, "stuck": 0, "finished": False, "seconds": 0}
    old = None
    for l in open(log, encoding="latin-1") if Path(log).exists() else ():
        if m := re.search(r"total laps (\d+) vehicles (\d+)", l):
            d["laps"], d["vehicles"] = int(m[1]), int(m[2])
        elif m := re.match(r"\s*([\d.]+) p \[\s*(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)", l):
            at = [float(m[i]) for i in (2, 4)]
            if old:
                step = ((at[0] - old[0]) ** 2 + (at[1] - old[1]) ** 2) ** .5
                d["metres"] += step if step < 250 else 0            # further than that in 3 s: put back on the track
            old, d["seconds"] = at, float(m[1])
        d["stuck"] += " stuck " in l
        d["finished"] |= "FINISHED" in l
    d["metres"] = round(d["metres"])
    return d


def result(name, x):
    fps, silent, bad = speed(P / "build/runs" / name / "log.txt")
    d = drive(P / f"build/drive_{name}.txt")
    d["driven"] = d["vehicles"] >= 8 and (d["finished"] or d["metres"] >= 300)
    o = dict(zip(("ticket", "race", "track", "vehicle", "race_laps", "title"), x), run=name, drive=d, errors=bad, fps=fps, silent=silent)
    o["ok"] = d["driven"] and len(fps) > START + 10
    return o


def one(set_, x, exe):
    name = f"tr_{set_}_{x[0]}.{x[1]}"
    n = 2
    while (P / "build/runs" / name).exists():
        name = f"tr_{set_}_{x[0]}.{x[1]}_{n}"
        n += 1
    while True:
        try:
            LOCK.mkdir()
            break
        except FileExistsError:
            time.sleep(1)
    try:
        subprocess.run([sys.executable, str(P / "build/tools/load.py"), "wait", "40"])
        env = {**os.environ, "MS_EXE": str(exe), "EXTRA": "--set PERF=1 --set AUDIO_RATE=1 --set MS_FPS60=0"}
        subprocess.run([SH, str(HERE / "tk.sh").replace("\\", "/"), name, str(x[0]), str(x[1]), str(204 + 2 * x[0])], cwd=P, env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        LOCK.rmdir()
    return result(name, x)


def line(o):
    f, s, d = o["fps"], o["silent"], o["drive"]
    grid, rest = f[:START], f[START:]
    mean = lambda v: len(v) / sum(1 / a for a in v) if v else 0
    low = lambda v: min(v, default=0)
    under = 100 * sum(a < 29 for a in rest) / len(rest) if rest else 0
    did = "yes" if o["ok"] and d["stuck"] < 3 else "partly" if o["ok"] else "NO"
    note = [f"{o['errors']} errors"] * bool(o["errors"]) + [f"laps {d['laps']}, not {o['race_laps']}"] * (d["laps"] not in (0, o["race_laps"]))
    return (f"{o['ticket']:3}.{o['race']} {o['track']:17.17} {o['vehicle']:12.12} {mean(grid):6.1f} {low(grid):6.1f} |{mean(rest):6.1f} {low(rest):6.1f} {under:6.0f}% |"
            f"{sum(s[2:]) / max(1, len(s[2:])):6.1f}% {max(s[2:], default=0):5.0f}% | {did:6} {d['metres']:5} m {d['stuck']:2}x {'; '.join(note)}")


def table(set_, worst=False):
    got = [json.loads(p.read_text(encoding="utf-8")) for p in (P / "build/tracks" / set_).glob("*.json")]
    if not got:
        return print("nothing yet in", set_)
    good = [o for o in got if o["ok"]]
    got.sort(key=lambda o: min(o["fps"][START:], default=0) if worst else (o["ticket"], o["race"]))
    print(f"{set_}: {len(good)} of {len(races())} races measured, normal speed is 30.0 fps; a reading is 20 pictures\n"
          "                                        start        | the rest, after 300 pictures | no sound     | driven\n"
          " race  track             vehicle        mean lowest |  mean lowest below 29 |  mean  worst |        way  stuck")
    for o in got:
        print(line(o))
    rest = [a for o in good for a in o["fps"][START:]]
    if rest:
        print(f"\nall together: {100 * sum(a < 29 for a in rest) / len(rest):.1f}% of the readings after the start below 29 fps, lowest {min(rest):.1f}; "
              f"races that never go below 29: {sum(min(o['fps'][START:]) >= 29 for o in good)} of {len(good)}")
        by = collections.defaultdict(list)
        for o in good:
            by[o["track"]] += o["fps"][START:]
        print("per track, share below 29:", ", ".join(f"{t} {100 * sum(a < 29 for a in v) / len(v):.0f}%" for t, v in sorted(by.items())))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("what", choices=("run", "table", "list"))
    a.add_argument("set", nargs="?")
    a.add_argument("--exe", type=Path)
    a.add_argument("--races", default="")
    a.add_argument("--count", type=int, default=999)
    a.add_argument("--minutes", type=float, default=1e9)
    a.add_argument("--worst", action="store_true")
    o = a.parse_args()
    if o.what == "list":
        for x in races():
            print("%2d.%d %-17s %-13s %d laps  %s" % x)
        return
    if not o.set or not re.fullmatch(r"\w+", o.set):
        a.error("SET: letters, digits and _")
    if o.what == "run":
        if not (o.exe and o.exe.is_file()):
            a.error("--exe: the program to measure")
        out = P / "build/tracks" / o.set
        out.mkdir(parents=True, exist_ok=True)
        want, t, n = {w for w in o.races.split(",") if w}, time.time(), 0
        for x in races():
            key = f"{x[0]}.{x[1]}"
            f = out / f"{key}.json"
            old = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
            if (want and key not in want) or old.get("ok") or old.get("tries", 0) >= 2:
                continue
            if n >= o.count or time.time() - t > o.minutes * 60:
                break
            if n:
                time.sleep(20)                                      # others may have the lock first
            r = one(o.set, x, o.exe.resolve())
            r["tries"] = old.get("tries", 0) + 1
            f.write_text(json.dumps(r), encoding="utf-8")
            n += 1
            print(line(r), flush=True)
        print()
    table(o.set, o.worst)


if __name__ == "__main__":
    main()
