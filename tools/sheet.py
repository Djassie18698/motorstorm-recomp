"""Put a run's pictures on one sheet: tools/sheet.py <run name> [columns]"""
import subprocess, sys
from pathlib import Path
P = Path(__file__).resolve().parent.parent
run = P / "build/runs" / sys.argv[1]
c = int(sys.argv[2]) if len(sys.argv) > 2 else 3
f = sorted(run.glob("shot_*.png"), key=lambda p: float(p.stem[5:]))
rows = -(-len(f) // c)
ff = next(Path(r"I:\Claude Projects\_SDKs\ffmpeg-9.1-essentials_build").rglob("ffmpeg.exe"))
args = [str(ff), "-v", "error", "-y"]
for p in f:
    args += ["-i", str(p)]
g = "".join(f"[{i}]scale=640:360[s{i}];" for i in range(len(f)))
lay = "|".join(f"{i % c * 640}_{i // c * 360}" for i in range(len(f)))
args += ["-filter_complex", g + "".join(f"[s{i}]" for i in range(len(f))) + f"xstack=inputs={len(f)}:layout={lay}:fill=gray", "-frames:v", "1", str(run / "sheet.png")]
subprocess.run(args, check=True)
print([p.stem for p in f], run / "sheet.png")
