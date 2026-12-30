"""Draws the icon: a knobbly wheel throwing up desert dust under a low sun. Writes icon.ico."""
import math, random
from PIL import Image, ImageDraw, ImageFilter
S = 1024
random.seed(7)
im = Image.new("RGBA", (S, S))
bg = Image.new("RGBA", (S, S))
d = ImageDraw.Draw(bg)
for y in range(S):
    t = y / S
    d.line([(0, y), (S, y)], fill=(int(255 - 90 * t), int(170 - 120 * t), int(50 - 30 * t), 255))
d.ellipse([560, 90, 900, 430], fill=(255, 226, 130, 255))
d.polygon([(0, 560), (90, 330), (300, 330), (350, 560), (640, 600), (700, 430), (860, 430), (920, 600), (1024, 620), (1024, 1024), (0, 1024)], fill=(122, 42, 22, 255))
d.polygon([(0, 850), (1024, 760), (1024, 1024), (0, 1024)], fill=(60, 20, 14, 255))
mask = Image.new("L", (S, S))
ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], 200, fill=255)
im.paste(bg, (0, 0), mask)
dust = Image.new("RGBA", (S, S))
d = ImageDraw.Draw(dust)
for _ in range(260):
    t = random.random()
    x, y, r = 470 - 470 * t + random.gauss(0, 30), 850 - 480 * t * random.random(), 30 + 90 * t
    d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 196, 110, 70))
dust = dust.filter(ImageFilter.GaussianBlur(9))
im = Image.composite(Image.alpha_composite(im, dust), im, mask)
d = ImageDraw.Draw(im)
cx, cy, R = 570, 560, 330
for k in range(18):
    a = 2 * math.pi * k / 18
    c, s = math.cos(a), math.sin(a)
    q = [(R - 30, -38), (R + 52, -28), (R + 52, 28), (R - 30, 38)]
    d.polygon([(cx + u * c - v * s, cy + u * s + v * c) for u, v in q], fill=(18, 16, 18, 255))
d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(24, 22, 24, 255))
d.ellipse([cx - 215, cy - 215, cx + 215, cy + 215], fill=(255, 190, 20, 255))
d.ellipse([cx - 175, cy - 175, cx + 175, cy + 175], fill=(40, 34, 34, 255))
for k in range(5):
    a = 2 * math.pi * k / 5 - math.pi / 2
    d.line([(cx, cy), (cx + 190 * math.cos(a), cy + 190 * math.sin(a))], fill=(255, 190, 20, 255), width=58)
d.ellipse([cx - 72, cy - 72, cx + 72, cy + 72], fill=(255, 240, 200, 255))
d.ellipse([cx - 30, cy - 30, cx + 30, cy + 30], fill=(24, 22, 24, 255))
out = __file__.replace("icon.py", "icon.ico")
im.resize((256, 256), Image.LANCZOS).save(out, sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
sheet = Image.new("RGB", (560, 270), (45, 45, 48))
x = 8
for n in (256, 128, 64, 32, 16):
    t = im.resize((n, n), Image.LANCZOS); sheet.paste(t, (x, 8), t); x += n + 10
sheet.save(__file__.replace("release", "build").replace("icon.py", "icon.png"))
