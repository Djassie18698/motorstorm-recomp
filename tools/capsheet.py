"""One picture of a frame capture (RSX_CAP): the biggest targets side by side.

    python tools/capsheet.py build/runs/<name>/cap/frame_00 out.png     (needs Pillow)
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

files = sorted(Path(sys.argv[1]).glob("*.bmp"), key=lambda p: -p.stat().st_size)[:15]
W, H = 384, 240
im = Image.new("RGB", (W * 5, H * ((len(files) + 4) // 5)), "#404040")
dr = ImageDraw.Draw(im)
for i, f in enumerate(files):
    a = Image.open(f).convert("RGB")
    top, size = max(x[1] for x in a.getextrema()), a.size
    a.thumbnail((W, H - 14))
    im.paste(a, (i % 5 * W, i // 5 * H + 14))
    dr.text((i % 5 * W + 3, i // 5 * H + 1), f"{f.stem} {size} max {top}", fill="white")
im.save(sys.argv[2])
