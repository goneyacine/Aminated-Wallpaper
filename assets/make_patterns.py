"""Draw every pattern in the scene ourselves: engraving, cloth, circuit board, carved stone, tiles."""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parent / "textures"
S = 2  # drawn larger, then reduced, for smooth edges


def star(d, x, y, r, fill=None, line=None, width=2, points=8, inner=0.62, turn=0.0):
    p = [(x + (r if i % 2 == 0 else r * inner) * math.cos(turn + math.pi * i / points),
          y + (r if i % 2 == 0 else r * inner) * math.sin(turn + math.pi * i / points)) for i in range(2 * points)]
    if fill is not None:
        d.polygon(p, fill=fill)
    if line is not None:
        d.line([*p, p[0], p[1]], fill=line, width=width, joint="curve")


def save(img, name, size):
    img.resize(size, Image.LANCZOS).save(OUT / name)


def engraving():
    """Round engraving for the tray and astrolabe. Dark lines on light metal."""
    n = 1024 * S
    img = Image.new("L", (n, n), 235)
    d, c = ImageDraw.Draw(img), n / 2
    w = 5 * S
    for r in (0.985, 0.95, 0.80, 0.77, 0.52, 0.49, 0.20):
        d.ellipse([c - r * c, c - r * c, c + r * c, c + r * c], outline=70, width=w)
    for i in range(48):  # leaf border
        a, b = 2 * math.pi * i / 48, 2 * math.pi * (i + 0.5) / 48
        pts = [(c + r * c * math.cos(t), c + r * c * math.sin(t)) for r, t in ((0.81, a), (0.87, a + 0.045), (0.945, b), (0.87, 2 * b - a - 0.045), (0.81, 2 * b - a))]
        d.line(pts, fill=80, width=w, joint="curve")
    for i in range(16):  # interlaced band
        a = 2 * math.pi * i / 16
        star(d, c + 0.645 * c * math.cos(a), c + 0.645 * c * math.sin(a), 0.112 * c, line=75, width=w, turn=a)
        star(d, c + 0.645 * c * math.cos(a), c + 0.645 * c * math.sin(a), 0.045 * c, fill=95, turn=a)
        d.ellipse([c + 0.555 * c * math.cos(a + 0.196) - 9 * S, c + 0.555 * c * math.sin(a + 0.196) - 9 * S, c + 0.555 * c * math.cos(a + 0.196) + 9 * S, c + 0.555 * c * math.sin(a + 0.196) + 9 * S], fill=90)
    for k, r in enumerate((0.47, 0.40, 0.30)):
        star(d, c, c, r * c, line=70, width=w, points=16 if k == 0 else 8, inner=(0.80, 0.70, 0.62)[k], turn=math.pi / 16 * k)
    star(d, c, c, 0.17 * c, fill=100, points=8, inner=0.55)
    save(img, "engraving.png", (1024, 1024))


def engraved_band():
    """A band that repeats around the teapot and lamps."""
    w, h = 1024 * S, 256 * S
    img = Image.new("L", (w, h), 235)
    d, t = ImageDraw.Draw(img), 4 * S
    for y in (0.06, 0.12, 0.88, 0.94):
        d.line([(0, y * h), (w, y * h)], fill=70, width=t)
    n = 8
    for i in range(n + 1):
        x = i * w / n
        star(d, x, h / 2, h * 0.30, line=70, width=t)
        star(d, x, h / 2, h * 0.13, fill=95)
        m = x + w / n / 2
        for s in (-1, 1):
            d.line([(m, h / 2 + s * h * 0.36), (m - h * 0.12, h / 2 + s * h * 0.17), (m, h / 2), (m + h * 0.12, h / 2 + s * h * 0.17), (m, h / 2 + s * h * 0.36)], fill=75, width=t, joint="curve")
    save(img, "engraved_band.png", (1024, 256))


def cloth():
    """Embroidered cloth: deep green field, wine border, gold thread."""
    w, h = 1400 * S, 1000 * S
    green, wine, gold, pale = (22, 58, 46), (96, 22, 26), (196, 146, 62), (222, 198, 150)
    img = Image.new("RGB", (w, h), wine)
    d = ImageDraw.Draw(img)
    for i, c in ((0.012, gold), (0.020, wine), (0.105, gold), (0.112, green)):
        d.rectangle([i * w, i * w, w - i * w, h - i * w], fill=c)
    step, m = 0.0625 * w, 0.0625 * w
    for x in np.arange(m, w - m / 2, step):
        for y in (m, h - m):
            star(d, x, y, step * 0.36, fill=gold), star(d, x, y, step * 0.22, fill=wine), star(d, x, y, step * 0.10, fill=pale)
    for y in np.arange(m + step, h - m - step / 2, step * 0.98):
        for x in (m, w - m):
            star(d, x, y, step * 0.36, fill=gold), star(d, x, y, step * 0.22, fill=wine), star(d, x, y, step * 0.10, fill=pale)
    g = 0.086 * w
    for j, y in enumerate(np.arange(0.16 * w, h - 0.13 * w, g * 0.5)):
        for x in np.arange(0.16 * w + (g / 2 if j % 2 else 0), w - 0.14 * w, g):
            star(d, x, y, g * 0.30, line=gold, width=3 * S), star(d, x, y, g * 0.15, fill=(140, 98, 40)), star(d, x, y, g * 0.06, fill=pale)
    img = img.resize((1400, 1000), Image.LANCZOS)
    a = np.asarray(img).astype(np.float32)
    y, x = np.mgrid[0:1000, 0:1400]
    a *= (0.90 + 0.10 * np.sin(x * 1.9) * np.sin(y * 1.9))[..., None]  # weave
    a *= (0.94 + 0.12 * np.random.default_rng(1).random((1000, 1400)))[..., None]
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(OUT / "cloth.png")


def circuit():
    """Top side of a small development board."""
    n = 1000 * S
    img = Image.new("RGB", (n, int(n * 0.8)), (9, 58, 40))
    d, rng, h = ImageDraw.Draw(img), random.Random(4), int(n * 0.8)
    track, pad = (24, 104, 72), (196, 160, 84)
    for _ in range(150):  # tracks at 45 and 90 degrees
        x, y, pts = rng.uniform(0.05, 0.95) * n, rng.uniform(0.06, 0.94) * h, []
        pts.append((x, y))
        for _ in range(rng.randint(2, 5)):
            a, l = rng.randrange(8) * math.pi / 4, rng.uniform(0.03, 0.14) * n
            x, y = min(max(x + l * math.cos(a), 0.03 * n), 0.97 * n), min(max(y + l * math.sin(a), 0.04 * h), 0.96 * h)
            pts.append((x, y))
        d.line(pts, fill=track, width=rng.choice((3, 3, 6)) * S, joint="curve")
        r = 5 * S
        d.ellipse([x - r, y - r, x + r, y + r], fill=pad)
    for x0, y0, nx, ny in ((0.08, 0.05, 20, 2), (0.08, 0.90, 20, 2)):
        for i in range(nx):
            for j in range(ny):
                cx, cy, r = (x0 + i * 0.044) * n, (y0 + j * 0.055) * h, 9 * S
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=pad)
    for x, y in ((0.04, 0.05), (0.96, 0.05), (0.04, 0.95), (0.96, 0.95)):
        d.ellipse([x * n - 22 * S, y * h - 22 * S, x * n + 22 * S, y * h + 22 * S], fill=pad)
        d.ellipse([x * n - 13 * S, y * h - 13 * S, x * n + 13 * S, y * h + 13 * S], fill=(6, 8, 8))
    for _ in range(46):  # small parts
        x, y = rng.uniform(0.08, 0.9) * n, rng.uniform(0.2, 0.8) * h
        w, t = (16 * S, 9 * S) if rng.random() < 0.5 else (9 * S, 16 * S)
        d.rectangle([x - w * 1.4, y - t * 1.4, x + w * 1.4, y + t * 1.4], outline=(190, 200, 190), width=S)
        d.rectangle([x - w, y - t, x + w, y + t], fill=rng.choice(((18, 18, 20), (120, 92, 58), (28, 28, 30))))
    save(img, "circuit.png", (1000, 800))

    n = 1200 * S
    img = Image.new("RGB", (n, int(n * 0.36)), (216, 212, 200))
    d, h = ImageDraw.Draw(img), int(n * 0.36)
    for y, c in ((0.07, (176, 40, 36)), (0.19, (34, 60, 140)), (0.81, (176, 40, 36)), (0.93, (34, 60, 140))):
        d.line([(0.02 * n, y * h), (0.98 * n, y * h)], fill=c, width=3 * S)
    d.rectangle([0, 0.485 * h, n, 0.515 * h], fill=(170, 166, 154))
    for i in range(60):
        x = (0.028 + i * 0.016) * n
        rows = [0.10, 0.16, 0.84, 0.90] if i % 6 != 5 else []
        for y in [*rows, *(0.26 + k * 0.05 for k in range(5)), *(0.545 + k * 0.05 for k in range(5))]:
            d.rectangle([x - 4 * S, y * h - 4 * S, x + 4 * S, y * h + 4 * S], fill=(48, 46, 42))
    save(img, "breadboard.png", (1200, 432))


def stone():
    """Carved limestone: courses of blocks, worn edges, stains running down. Height map and color together."""
    w, h, rng = 1024, 1024, random.Random(9)
    tone = Image.new("L", (w, h), 150)
    d, y, row = ImageDraw.Draw(tone), 0, 0
    while y < h:
        t = rng.choice((56, 64, 72))
        x = -rng.randint(0, 90)
        while x < w:
            b = rng.randint(90, 170)
            d.rectangle([x + 2, y + 2, x + b - 2, y + t - 2], fill=rng.randint(128, 214))
            d.line([(x + 2, y + t - 3), (x + b - 2, y + t - 3)], fill=96, width=2)
            d.line([(x + 3, y + 3), (x + b - 3, y + 3)], fill=236, width=2)
            x += b
        d.line([(0, y), (w, y)], fill=52, width=4)
        y, row = y + t, row + 1
    a = np.asarray(tone.filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32) / 255
    g = np.random.default_rng(3)
    rough = np.asarray(Image.fromarray((g.random((128, 128)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)) / 255
    drip = np.asarray(Image.fromarray((g.random((6, 170)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)) / 255
    a = a * (0.80 + 0.30 * rough) * (0.78 + 0.34 * drip)
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(OUT / "stone_blocks.png")


def carving():
    """A carved frieze: stars and interlace, for bands and arch surrounds."""
    w, h = 1024 * S, 256 * S
    img = Image.new("L", (w, h), 205)
    d = ImageDraw.Draw(img)
    for y in (0.05, 0.95):
        d.line([(0, y * h), (w, y * h)], fill=60, width=9 * S)
    n = 8
    for i in range(n + 1):
        x = i * w / n
        star(d, x, h / 2, h * 0.36, fill=95), star(d, x, h / 2, h * 0.29, fill=225), star(d, x, h / 2, h * 0.16, fill=85), star(d, x, h / 2, h * 0.09, fill=235)
        m = x + w / n / 2
        d.polygon([(m, h * 0.12), (m + h * 0.13, h / 2), (m, h * 0.88), (m - h * 0.13, h / 2)], fill=100)
        d.polygon([(m, h * 0.22), (m + h * 0.08, h / 2), (m, h * 0.78), (m - h * 0.08, h / 2)], fill=230)
    save(img, "carving.png", (1024, 256))


def dome_tiles():
    """Lead sheets on the dome with raised ribs, and a tiled band at its foot."""
    w, h, rng = 1536, 768, random.Random(5)
    img = Image.new("L", (w, h), 140)
    d, ribs = ImageDraw.Draw(img), 32
    for i in range(ribs):
        x0, x1 = i * w / ribs, (i + 1) * w / ribs
        y = 0
        while y < h * 0.90:
            t = rng.uniform(44, 74)
            d.rectangle([x0 + 3, y + 2, x1 - 3, y + t - 2], fill=rng.randint(104, 180))
            d.line([(x0, y + t), (x1, y + t)], fill=66, width=3)
            y += t
        d.rectangle([x0 - 3, 0, x0 + 3, h * 0.90], fill=232)
        d.line([(x0 + 5, 0), (x0 + 5, h * 0.90)], fill=58, width=3)
    d.rectangle([0, h * 0.90, w, h], fill=90)
    for i in range(ribs * 2):
        star(d, (i + 0.5) * w / ribs / 2, h * 0.95, h * 0.036, fill=236)
    img.filter(ImageFilter.GaussianBlur(0.7)).save(OUT / "dome_tiles.png")


def bowl():
    """Blue and white Maghrebi pottery, wrapped around the date bowl and the vase."""
    w, h = 1024 * S, 320 * S
    blue, white, ochre = (24, 58, 122), (226, 218, 200), (188, 122, 40)
    img = Image.new("RGB", (w, h), white)
    d, n = ImageDraw.Draw(img), 10
    for y, c in ((0.05, blue), (0.14, ochre), (0.86, ochre), (0.95, blue)):
        d.line([(0, y * h), (w, y * h)], fill=c, width=10 * S)
    for i in range(n + 1):
        x = i * w / n
        star(d, x, h / 2, h * 0.29, fill=blue), star(d, x, h / 2, h * 0.20, fill=white), star(d, x, h / 2, h * 0.12, fill=ochre)
        m = x + w / n / 2
        for s in (-1, 1):
            d.pieslice([m - h * 0.15, h / 2 + s * h * 0.17 - h * 0.15, m + h * 0.15, h / 2 + s * h * 0.17 + h * 0.15], 0, 360, fill=blue)
            d.pieslice([m - h * 0.10, h / 2 + s * h * 0.17 - h * 0.10, m + h * 0.10, h / 2 + s * h * 0.17 + h * 0.10], 0, 360, fill=white)
            d.ellipse([m - h * 0.045, h / 2 + s * h * 0.17 - h * 0.045, m + h * 0.045, h / 2 + s * h * 0.17 + h * 0.045], fill=blue)
    save(img, "pottery.png", (1024, 320))


def smoke():
    """A thin line of incense smoke that breaks into curls."""
    n, img = 640, np.zeros((640, 320), np.float32)
    x = np.arange(320, dtype=np.float32)
    for strand in range(5):
        for j in range(n):
            t = 1 - j / n
            curl = max(0.0, t - 0.30)
            c = 160 + 7 * math.sin(t * 9 + strand) * t + curl * (52 * math.sin(t * 13 + strand * 0.55) + 24 * math.sin(t * 27 + strand * 0.9))
            w = 1.6 + 7.0 * curl ** 1.3
            img[j] += np.exp(-(((x - c) / w) ** 2)) * (1.9 / (1.6 + 10 * curl)) * min(1, (1 - t) * 6) * 0.42
    a = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6))
    a.save(OUT / "incense.png")


def roof_tiles():
    """Rows of curved clay tiles, wet and uneven."""
    n, rows, cols, rng = 1024, 16, 16, random.Random(2)
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    row, col = np.floor(y * rows), np.floor(x * cols)
    u, v = x * cols - col, y * rows - row
    tone = np.array([[rng.uniform(0.62, 1.12) for _ in range(cols)] for _ in range(rows)], np.float32)[row.astype(int), col.astype(int)]
    shape = np.sin(np.pi * u) ** 0.7 * (0.45 + 0.55 * v)
    edge = np.clip((1 - v) / 0.10, 0.25, 1)
    a = np.clip((0.22 + 0.72 * shape * edge) * tone, 0, 1)
    rgb = np.stack([a, a * (0.80 + 0.12 * tone), a * (0.70 + 0.16 * tone)], -1)
    Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).save(OUT / "roof_tiles.png")


OUT.mkdir(exist_ok=True)
for draw in (roof_tiles, engraving, engraved_band, cloth, circuit, stone, carving, dome_tiles, bowl, smoke):
    draw()
sheet = Image.new("RGB", (1500, 760), (40, 36, 32))
for name, box in {"engraving": (0, 0, 380, 380), "cloth": (390, 0, 530, 380), "circuit": (930, 0, 475, 380), "stone_blocks": (0, 390, 360, 360), "dome_tiles": (370, 390, 520, 260),
                  "carving": (900, 390, 480, 120), "pottery": (900, 520, 480, 150), "engraved_band": (370, 660, 480, 95), "breadboard": (900, 680, 220, 78), "incense": (1390, 390, 100, 360)}.items():
    sheet.paste(Image.open(OUT / f"{name}.png").convert("RGB").resize(box[2:]), box[:2])
sheet.save(OUT.parents[1] / "out/patterns.png")
