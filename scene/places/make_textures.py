"""Printed things for the rooms: the forest map, woven cloth, a plaid blanket, the screen of the oscilloscope."""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[2] / "assets/textures"
rng = np.random.default_rng(3)


def soft(w, h, cells, octaves=5):
    out, a = np.zeros((h, w), np.float32), 1.0
    for o in range(octaves):
        n = cells * 2 ** o
        g = rng.random((n * h // w + 2, n + 2)).astype(np.float32)
        out += a * np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC))
        a *= 0.48
    return (out - out.min()) / (out.max() - out.min())


# ---- a topographic map
W, H = 1800, 1350
z = soft(W, H, 4) * 26
green = soft(W, H, 6, 4)[..., None]
base = np.array([236, 226, 198]) * (1 - 0.35 * (green > 0.42)) + np.array([176, 200, 150]) * 0.35 * (green > 0.42)
frac = np.abs(z - np.round(z))
gy, gx = np.gradient(z)
line = np.clip(1.2 - frac / (np.hypot(gx, gy) * 0.9 + 1e-4), 0, 1)
index = np.clip(1.2 - np.abs(z / 5 - np.round(z / 5)) * 5 / (np.hypot(gx, gy) * 1.9 + 1e-4), 0, 1)
img = base * (1 - 0.45 * line[..., None]) + np.array([150, 96, 52]) * 0.45 * line[..., None]
img = img * (1 - 0.5 * index[..., None]) + np.array([128, 76, 40]) * 0.5 * index[..., None]
lake = (z < 5.2)[..., None]
img = np.where(lake, np.array([150, 190, 212]), img)
im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
d = ImageDraw.Draw(im)
for k in range(1, 12):
    d.line([(W * k / 12, 0), (W * k / 12, H)], fill=(120, 140, 160), width=1)
for k in range(1, 9):
    d.line([(0, H * k / 9), (W, H * k / 9)], fill=(120, 140, 160), width=1)
p = [(120, 1180), (360, 980), (520, 1010), (760, 760), (980, 740), (1240, 520), (1500, 470), (1700, 260)]
d.line(p, fill=(176, 52, 40), width=6, joint="curve")
for x, y in ((760, 760), (1500, 470)):
    d.polygon([(x, y - 20), (x + 18, y + 14), (x - 18, y + 14)], fill=(40, 40, 40))
f = ImageFont.truetype("C:/Windows/Fonts/georgia.ttf", 34)
for s, at in (("NORTH FOREST", (180, 180)), ("Long Lake", (1000, 1130)), ("Tower 2", (790, 700)), ("Tower 5", (1530, 410)), ("1 : 25 000", (1520, 1270))):
    d.text(at, s, (52, 44, 38), f)
d.rectangle((14, 14, W - 15, H - 15), outline=(52, 44, 38), width=5)
im.save(OUT / "place_map.png")


# ---- woven cloth of the tent table: stripes with small diamonds
def woven(name, stripes, size=(1400, 1400), diamonds=True):
    w, h = size
    im = Image.new("RGB", size)
    d = ImageDraw.Draw(im)
    x, k = 0, 0
    while x < w:
        wide, c = stripes[k % len(stripes)]
        d.rectangle((x, 0, x + wide, h), fill=c)
        if diamonds and wide > 90:
            for y in range(-40, h + 80, 84):
                m = x + wide / 2
                for r, e in ((36, (232, 206, 156)), (24, c), (12, (222, 168, 82))):
                    d.polygon([(m, y - r * 1.15), (m + r, y), (m, y + r * 1.15), (m - r, y)], fill=e)
        x, k = x + wide, k + 1
    a = np.asarray(im, np.float32)
    ys, xs = np.mgrid[0:h, 0:w]
    a *= (0.90 + 0.10 * np.sin(xs * 1.6) * np.sin(ys * 1.6))[..., None] * (0.92 + 0.16 * soft(w, h, 9, 3))[..., None]
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(OUT / name, quality=92)


woven("place_woven.jpg", [(120, (128, 34, 30)), (10, (232, 206, 156)), (26, (30, 34, 44)), (10, (232, 206, 156)), (120, (108, 28, 28)), (18, (30, 34, 44)), (14, (206, 142, 60)), (18, (30, 34, 44))])
woven("place_tent.jpg", [(210, (62, 44, 36)), (16, (214, 190, 150)), (60, (120, 40, 34)), (16, (214, 190, 150))], diamonds=False)

# ---- plaid
n = 900
v = np.zeros((n, n, 3), np.float32) + np.array([128, 28, 26])
ys, xs = np.mgrid[0:n, 0:n]
for q in (xs, ys):
    m = q % 300
    v = np.where((m < 90)[..., None], v * 0.45 + np.array([22, 28, 40]) * 0.55, v)
    v = np.where(((m > 190) & (m < 202))[..., None], v * 0.35 + np.array([226, 196, 130]) * 0.65, v)
v *= (0.86 + 0.14 * np.sin((xs + ys) * 1.1))[..., None]
Image.fromarray(np.clip(v, 0, 255).astype(np.uint8)).save(OUT / "place_plaid.jpg", quality=92)

# ---- the oscilloscope: grid, two traces, small numbers
w, h = 1000, 640
im = Image.new("RGB", (w, h), (4, 10, 12))
d = ImageDraw.Draw(im)
for k in range(1, 10):
    d.line([(k * w / 10, 40), (k * w / 10, h - 50)], fill=(26, 52, 52))
for k in range(0, 9):
    d.line([(0, 40 + k * 68), (w, 40 + k * 68)], fill=(26, 52, 52))
s = 3
big = Image.new("RGB", (w * s, h * s))
b = ImageDraw.Draw(big)
b.line([(x * s, (190 + 76 * math.sin(x * 0.0251)) * s) for x in range(w)], fill=(255, 206, 70), width=4 * s)
sq, y0 = [], None
for x in range(w):
    y = 390 if (x // 63) % 2 else 484
    if y0 is not None and y != y0:
        sq.append((x * s, y0 * s))
    sq.append((x * s, y * s))
    y0 = y
b.line(sq, fill=(80, 226, 214), width=4 * s)
im = Image.fromarray(np.maximum(np.asarray(im), np.asarray(big.resize((w, h), Image.LANCZOS))))
d, f = ImageDraw.Draw(im), ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 26)
d.text((14, 8), "CH1 1.00V", (255, 206, 70), f), d.text((200, 8), "CH2 2.00V", (80, 226, 214), f), d.text((420, 8), "M 250us", (220, 226, 230), f), d.text((620, 8), "Trig'd", (120, 230, 130), f)
d.text((14, h - 40), "f = 1.000 kHz   Vpp = 3.28 V", (220, 226, 230), f)
im.save(OUT / "place_scope.png")
print("textures ready")
