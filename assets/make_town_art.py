"""Small paintings for the town: rooms behind windows, shop fronts, light halos, green mosque tiles, laptop and tablet screens."""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parent / "textures"
W, H = 256, 384


def lit_room(seed, wall, kind):
    rng = random.Random(seed)
    img = Image.new("RGB", (W, H), wall)
    d = ImageDraw.Draw(img, "RGBA")
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    lx, ly = rng.uniform(0.25, 0.75) * W, rng.uniform(0.18, 0.40) * H
    dark = (38, 20, 10)
    if kind == "books":
        for r in range(4):
            top = 40 + r * 62
            d.rectangle([28, top + 50, 200, top + 55], fill=dark)
            bx = 30
            while bx < 194:
                w, h = rng.randint(6, 13), rng.randint(30, 47)
                d.rectangle([bx, top + 50 - h, bx + w - 1, top + 50], fill=rng.choice(((120, 44, 26), (64, 74, 60), (150, 104, 46), (54, 44, 60), (92, 60, 36))))
                bx += w
    if kind == "picture":
        d.rectangle([60, 60, 150, 128], fill=(70, 46, 28)), d.rectangle([68, 68, 142, 120], fill=(170, 134, 84))
        d.polygon([(68, 120), (96, 84), (118, 108), (142, 92), (142, 120)], fill=(96, 100, 76))
    if kind in ("reader", "standing", "couple"):
        for cx, s in {"reader": ((112, 1.0),), "standing": ((150, 1.12),), "couple": ((92, 1.0), (164, 0.94))}[kind]:
            base = H - (60 if kind == "reader" else 10)
            d.ellipse([cx - 17 * s, base - 168 * s, cx + 17 * s, base - 130 * s], fill=(32, 19, 13))
            d.polygon([(cx - 36 * s, base), (cx - 32 * s, base - 104 * s), (cx - 12 * s, base - 130 * s), (cx + 12 * s, base - 130 * s), (cx + 32 * s, base - 104 * s), (cx + 36 * s, base)], fill=(36, 22, 15))
        if kind == "reader":
            d.polygon([(78, 250), (112, 262), (146, 250), (146, 276), (112, 288), (78, 276)], fill=(214, 184, 132))
    if kind == "plant":
        d.rectangle([150, 300, 196, 360], fill=(74, 42, 26))
        for i in range(16):
            a = -math.pi * (0.12 + 0.76 * i / 15)
            ln = rng.uniform(60, 120)
            d.line([(173, 302), (173 + ln * 0.5 * math.cos(a), 302 + ln * 0.7 * math.sin(a)), (173 + ln * math.cos(a), 302 + ln * 0.8 * math.sin(a))], fill=(34, 48, 24), width=7, joint="curve")
    if kind == "lamp":
        d.rectangle([124, 190, 130, 330], fill=dark), d.polygon([(98, 194), (156, 194), (142, 146), (112, 146)], fill=(255, 226, 160))
        lx, ly = 127, 172
    if kind == "cat":
        d.ellipse([150, 318, 214, 384], fill=(20, 14, 12)), d.ellipse([186, 292, 218, 326], fill=(20, 14, 12))
        d.polygon([(188, 300), (190, 282), (200, 295)], fill=(20, 14, 12)), d.polygon([(205, 295), (215, 282), (217, 301)], fill=(20, 14, 12))
    a = np.asarray(img.filter(ImageFilter.GaussianBlur(1.6))).astype(np.float32)
    glow = np.exp(-np.hypot(x - lx, y - ly) / (0.62 * H))
    a *= (0.34 + 0.95 * glow)[..., None]
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img, "RGBA")
    style = rng.choice(("sides", "sides", "sheer", "blind", "half")) if kind not in ("cat", "standing") else "sides"
    cloth = rng.choice(((158, 92, 44), (176, 128, 78), (126, 58, 40), (150, 132, 96)))
    if style in ("sides", "half"):
        width = 62 if style == "sides" else 44
        for side in (0, 1):
            for i in range(width):
                k = 0.45 + 0.42 * abs(math.sin(i * 0.36))
                px = i if side == 0 else W - 1 - i
                d.line([(px, 0), (px, H)], fill=(*(int(c * k) for c in cloth), 235))
    if style == "sheer":
        for i in range(W):
            d.line([(i, 0), (i, H)], fill=(255, 214, 150, int(66 + 40 * math.sin(i * 0.22))))
    if style == "blind":
        for j in range(0, int(H * 0.55), 9):
            d.rectangle([0, j, W, j + 5], fill=(206, 160, 96, 215))
    return img


def rooms():
    kinds = ("books", "lamp", "reader", "picture", "plant", "couple", "cat", "standing", "books", "picture", "lamp", "plant")
    walls = ((232, 160, 82), (240, 176, 100), (226, 146, 72), (238, 186, 118), (222, 158, 92), (236, 150, 70))
    sheet = Image.new("RGB", (W * 4, H * 4))
    for i in range(12):
        sheet.paste(lit_room(i + 3, walls[i % 6], kinds[i]), ((i % 4) * W, (i // 4) * H))
    # last row: television light, a night light, a dark room, a door with glass
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    for i, (color, cx, cy, size, base) in enumerate((((96, 150, 255), 0.35, 0.72, 0.42, 0.10), ((255, 120, 40), 0.7, 0.8, 0.30, 0.05), ((60, 74, 110), 0.5, 0.1, 0.8, 0.05), ((255, 176, 92), 0.5, 0.25, 0.7, 0.35))):
        g = base + np.exp(-np.hypot(x - cx * W, y - cy * H) / (size * H))
        a = Image.fromarray(np.clip(g[..., None] * np.array(color, np.float32) * 0.8, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(a, "RGBA")
        if i == 0:
            d.rectangle([50, 268, 140, 322], fill=(190, 220, 255)), d.ellipse([170, 246, 206, 290], fill=(8, 10, 20)), d.rectangle([156, 284, 222, H], fill=(8, 10, 20))
        for k in range(46):
            d.line([(k, 0), (k, H)], fill=(20, 16, 18, 200)), d.line([(W - 1 - k, 0), (W - 1 - k, H)], fill=(20, 16, 18, 200))
        sheet.paste(a, (i * W, 3 * H))
    sheet.save(OUT / "rooms.png")


def shops():
    """A cafe and a bookshop seen through their front windows. No readable sign text."""
    w, h, rng = 1024, 512, random.Random(8)
    for name, wall in (("cafe", (236, 162, 84)), ("bookshop", (228, 158, 90))):
        img = Image.new("RGB", (w, h), wall)
        d = ImageDraw.Draw(img)
        if name == "cafe":
            d.rectangle([0, 330, w, h], fill=(92, 50, 26)), d.rectangle([600, 250, 1000, 340], fill=(70, 38, 22)), d.rectangle([590, 240, 1010, 254], fill=(140, 90, 50))
            for i in range(9):
                d.rectangle([620 + i * 42, 90 + (i % 2) * 60, 646 + i * 42, 128 + (i % 2) * 60], fill=rng.choice(((130, 80, 44), (206, 178, 130), (110, 60, 36))))
            d.rectangle([610, 130, 1000, 136], fill=(80, 46, 26)), d.rectangle([610, 190, 1000, 196], fill=(80, 46, 26))
            for cx in (110, 300, 470):
                d.ellipse([cx - 62, 372, cx + 62, 396], fill=(66, 34, 18)), d.rectangle([cx - 5, 384, cx + 5, 480], fill=(48, 26, 14))
                for s in (-1, 1):
                    if rng.random() < 0.85:
                        px = cx + s * 82
                        d.ellipse([px - 20, 226, px + 20, 270], fill=(40, 24, 18)), d.polygon([(px - 40, 420), (px - 34, 300), (px - 12, 272), (px + 12, 272), (px + 34, 300), (px + 40, 420)], fill=(44, 27, 20))
                d.ellipse([cx - 34, 354, cx - 14, 374], fill=(236, 222, 196))
            d.ellipse([786, 150, 826, 194], fill=(40, 24, 18)), d.rectangle([772, 190, 842, 252], fill=(38, 44, 40))
        else:
            for r in range(5):
                d.rectangle([0, 84 + r * 84, w, 92 + r * 84], fill=(74, 42, 24))
                bx = 4
                while bx < w - 10:
                    bw, bh = rng.randint(9, 24), rng.randint(46, 72)
                    d.rectangle([bx, 84 + r * 84 - bh, bx + bw - 2, 84 + r * 84], fill=rng.choice(((132, 44, 28), (52, 70, 62), (164, 114, 48), (48, 46, 72), (112, 74, 44), (184, 160, 116))))
                    bx += bw
            d.rectangle([300, 330, 720, h], fill=(60, 34, 20))
            for i in range(12):
                d.polygon([(320 + i * 33, 330), (330 + i * 33, 286), (352 + i * 33, 286), (346 + i * 33, 330)], fill=rng.choice(((150, 52, 32), (200, 170, 110), (60, 84, 80))))
            d.ellipse([826, 196, 868, 244], fill=(38, 24, 18)), d.polygon([(800, 440), (808, 276), (836, 246), (860, 246), (886, 276), (894, 440)], fill=(42, 27, 20))
        for lx in (170, 512, 850):
            d.line([(lx, 0), (lx, 54)], fill=(40, 24, 14), width=3), d.ellipse([lx - 24, 48, lx + 24, 92], fill=(255, 240, 204))
        a = np.asarray(img.filter(ImageFilter.GaussianBlur(1.3))).astype(np.float32)
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        g = 0.42 + sum(0.75 * np.exp(-np.hypot(x - lx, (y - 70) * 0.8) / 210) for lx in (170, 512, 850))
        Image.fromarray(np.clip(a * g[..., None], 0, 255).astype(np.uint8)).save(OUT / f"{name}.png")


def halo():
    n = 256
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / (n - 1) * 2 - 1
    r = np.hypot(x, y)
    g = 0.55 * np.exp(-((r / 0.13) ** 1.2)) + 0.45 * np.exp(-((r / 0.40) ** 1.5))
    Image.fromarray((np.clip(g * np.clip((1 - r) / 0.25, 0, 1), 0, 1) * 255).astype(np.uint8)).save(OUT / "halo.png")
    beam = np.clip(1 - np.abs(x) / np.clip(0.10 + 0.90 * (1 - y) / 2, 0.02, 1), 0, 1) ** 1.6 * np.clip((1 + y) / 2, 0, 1) ** 2.2
    Image.fromarray((np.clip(beam, 0, 1) * 255).astype(np.uint8)).save(OUT / "beam.png")


def maghrebi():
    """Interlaced lozenge brickwork (sebka) with green tile, a star-and-cross tile band, and green roof tiles."""
    s, n = 3, 512
    img = Image.new("RGB", (n * s, n * s), (150, 66, 42))
    d = ImageDraw.Draw(img)
    rng = random.Random(1)
    for j in range(32):  # brick courses
        for i in range(-1, 9):
            x0 = (i + (0.5 if j % 2 else 0)) * n * s / 8
            c = rng.uniform(0.80, 1.14)
            d.rectangle([x0 + s, j * 16 * s + s, x0 + n * s / 8 - s, (j + 1) * 16 * s - s], fill=tuple(int(v * c) for v in (156, 68, 42)))
    step = n * s / 4
    for j in range(-1, 5):
        for i in range(-1, 5):
            cx, cy = (i + (0.5 if j % 2 else 0) + 0.5) * step, (j + 0.5) * step
            shape = []
            for k in range(41):  # curved lozenge
                a = 2 * math.pi * k / 40
                r = step * (0.40 + 0.085 * math.cos(4 * a))
                shape.append((cx + r * 0.86 * math.cos(a), cy + r * 1.12 * math.sin(a)))
            d.polygon(shape, fill=(66, 28, 20))
            d.polygon([(cx + (x - cx) * 0.62, cy + (y - cy) * 0.62) for x, y in shape], fill=(20, 92, 66))
            d.polygon([(cx + (x - cx) * 0.26, cy + (y - cy) * 0.26) for x, y in shape], fill=(206, 190, 150))
            d.line([*shape, shape[1]], fill=(206, 116, 74), width=9 * s, joint="curve")
    img.resize((n, n), Image.LANCZOS).save(OUT / "sebka.png")
    w, h = 1024, 192
    img = Image.new("RGB", (w * s, h * s), (218, 206, 172))
    d = ImageDraw.Draw(img)
    for y0, y1, c in ((0, 0.08, (18, 80, 60)), (0.92, 1, (18, 80, 60)), (0.10, 0.14, (190, 134, 50)), (0.86, 0.90, (190, 134, 50))):
        d.rectangle([0, y0 * h * s, w * s, y1 * h * s], fill=c)
    for i in range(9):
        cx, cy, r = i * w * s / 8, h * s / 2, h * s * 0.33
        for rr, c in ((1.0, (18, 88, 64)), (0.74, (226, 216, 186)), (0.50, (34, 72, 130)), (0.24, (200, 146, 56))):
            d.polygon([(cx + r * rr * (1 if k % 2 == 0 else 0.72) * math.cos(math.pi * k / 8), cy + r * rr * (1 if k % 2 == 0 else 0.72) * math.sin(math.pi * k / 8)) for k in range(16)], fill=c)
        m = cx + w * s / 16
        d.polygon([(m, cy - r * 0.9), (m + r * 0.42, cy), (m, cy + r * 0.9), (m - r * 0.42, cy)], fill=(18, 88, 64)), d.polygon([(m, cy - r * 0.5), (m + r * 0.22, cy), (m, cy + r * 0.5), (m - r * 0.22, cy)], fill=(200, 146, 56))
    img.resize((w, h), Image.LANCZOS).save(OUT / "zellige.png")
    n, rows, cols = 512, 12, 16
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    u, v = x * cols % 1, y * rows % 1
    tone = np.random.default_rng(2).uniform(0.65, 1.2, (rows, cols))[(y * rows).astype(int), (x * cols).astype(int)]
    a = (0.16 + 0.80 * np.sin(np.pi * u) ** 0.8 * (0.4 + 0.6 * v)) * tone
    Image.fromarray((np.clip(np.stack([a * 0.16, a * 0.58, a * 0.40], -1), 0, 1) * 255).astype(np.uint8)).save(OUT / "green_tiles.png")


def screens():
    """Laptop: a dark circuit-board layout. Tablet: handwritten-looking notes with a control diagram."""
    s, w, h, rng = 2, 1280, 800, random.Random(21)
    img = Image.new("RGB", (w * s, h * s), (13, 16, 24))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w * s, 34 * s], fill=(28, 32, 42)), d.rectangle([0, 34 * s, 46 * s, h * s], fill=(22, 26, 35)), d.rectangle([(w - 230) * s, 34 * s, w * s, h * s], fill=(20, 24, 32))
    for i in range(12):
        d.rounded_rectangle([12 * s, (52 + i * 44) * s, 34 * s, (74 + i * 44) * s], 4 * s, fill=(70, 80, 98) if i != 3 else (214, 130, 56))
    for i, c in enumerate(((196, 60, 52), (64, 120, 204), (218, 186, 70), (92, 180, 120), (170, 100, 190), (90, 190, 200), (200, 120, 70))):
        d.rectangle([(w - 212) * s, (60 + i * 30) * s, (w - 196) * s, (76 + i * 30) * s], fill=c), d.rectangle([(w - 184) * s, (64 + i * 30) * s, (w - 184 + rng.randint(60, 140)) * s, (71 + i * 30) * s], fill=(88, 96, 112))
    bx0, by0, bx1, by1 = 130, 90, 960, 740
    for gx in range(60, w - 240, 24):
        for gy in range(48, h, 24):
            d.point((gx * s, gy * s), fill=(40, 46, 60))
    d.rounded_rectangle([bx0 * s, by0 * s, bx1 * s, by1 * s], 18 * s, outline=(222, 196, 80), width=3 * s, fill=(17, 22, 32))
    red, blue = (188, 54, 48), (52, 96, 190)
    for k in range(120):
        c, x, y, pts = (red if rng.random() < 0.62 else blue), rng.uniform(bx0 + 30, bx1 - 30), rng.uniform(by0 + 30, by1 - 30), []
        pts.append((x * s, y * s))
        for _ in range(rng.randint(2, 5)):
            a, ln = rng.randrange(8) * math.pi / 4, rng.uniform(20, 110)
            x, y = min(max(x + ln * math.cos(a), bx0 + 16), bx1 - 16), min(max(y + ln * math.sin(a), by0 + 16), by1 - 16)
            pts.append((x * s, y * s))
        d.line(pts, fill=c, width=rng.choice((2, 3, 5)) * s, joint="curve")
        d.ellipse([(x - 5) * s, (y - 5) * s, (x + 5) * s, (y + 5) * s], fill=(200, 176, 92)), d.ellipse([(x - 2) * s, (y - 2) * s, (x + 2) * s, (y + 2) * s], fill=(13, 16, 24))
    for cx, cy, n, step in ((470, 390, 16, 11), (760, 250, 8, 14), (260, 570, 10, 12)):
        half = n * step / 2
        d.rectangle([(cx - half) * s, (cy - half) * s, (cx + half) * s, (cy + half) * s], outline=(150, 210, 190), width=2 * s, fill=(17, 22, 32))
        for i in range(n):
            e = -half + step * (i + 0.5)
            for a, b, q, r in ((e, -half - 9, 3, 8), (e, half + 9, 3, 8), (-half - 9, e, 8, 3), (half + 9, e, 8, 3)):
                d.rectangle([(cx + a - q) * s, (cy + b - r) * s, (cx + a + q) * s, (cy + b + r) * s], fill=(204, 70, 60))
    for i in range(20):
        for y in (by0 + 26, by1 - 26):
            d.ellipse([(bx0 + 70 + i * 37 - 9) * s, (y - 9) * s, (bx0 + 70 + i * 37 + 9) * s, (y + 9) * s], fill=(206, 176, 84)), d.ellipse([(bx0 + 70 + i * 37 - 4) * s, (y - 4) * s, (bx0 + 70 + i * 37 + 4) * s, (y + 4) * s], fill=(13, 16, 24))
    img.resize((w, h), Image.LANCZOS).save(OUT / "laptop_screen.png")
    w, h = 780, 1080
    img = Image.new("RGB", (w * s, h * s), (30, 31, 34))
    d = ImageDraw.Draw(img)
    ink, blue, orange = (222, 214, 196), (110, 170, 230), (236, 150, 74)
    for j in range(20, h, 30):
        d.line([(0, j * s), (w * s, j * s)], fill=(42, 44, 49), width=s)

    def scribble(x, y, n, c=ink):
        while n > 0:
            k = rng.randint(4, 9)
            d.line([((x + i * 7) * s, (y + rng.uniform(-7, 7)) * s) for i in range(k)], fill=c, width=3 * s, joint="curve")
            x, n = x + k * 7 + 14, n - k

    scribble(60, 70, 34, orange)
    for r in range(5):
        scribble(60, 130 + r * 42, rng.randint(50, 74))
    for x0, x1 in ((190, 330), (430, 580)):
        d.rounded_rectangle([x0 * s, 400 * s, x1 * s, 480 * s], 8 * s, outline=blue, width=4 * s)
    d.ellipse([84 * s, 418 * s, 128 * s, 462 * s], outline=blue, width=4 * s)
    for pts in ([(30, 440), (84, 440)], [(128, 440), (190, 440)], [(330, 440), (430, 440)], [(580, 440), (740, 440)], [(660, 440), (660, 570), (106, 570), (106, 462)]):
        d.line([(x * s, y * s) for x, y in pts], fill=blue, width=4 * s)
    d.line([(90 * s, 640 * s), (90 * s, 900 * s), (720 * s, 900 * s)], fill=ink, width=4 * s)
    d.line([((90 + i * 6) * s, (900 - 170 * (1 - math.exp(-i / 16) * math.cos(i / 6.2))) * s) for i in range(104)], fill=orange, width=5 * s, joint="curve")
    d.line([(90 * s, 730 * s), (720 * s, 730 * s)], fill=(120, 116, 106), width=2 * s)
    scribble(120, 960, 60), scribble(120, 1004, 44)
    img.resize((w, h), Image.LANCZOS).save(OUT / "tablet_screen.png")


for draw in (rooms, shops, halo, maghrebi, screens):
    draw()
sheet = Image.new("RGB", (1500, 900), (30, 30, 30))
for name, box in {"rooms": (0, 0, 600, 900), "cafe": (610, 0, 440, 220), "bookshop": (1055, 0, 440, 220), "sebka": (610, 230, 260, 260), "zellige": (880, 230, 600, 112), "green_tiles": (880, 350, 200, 140), "halo": (1090, 350, 140, 140),
                  "beam": (1240, 350, 140, 140), "laptop_screen": (610, 500, 600, 375), "tablet_screen": (1220, 500, 270, 375)}.items():
    sheet.paste(Image.open(OUT / f"{name}.png").convert("RGB").resize(box[2:]), box[:2])
sheet.save(OUT.parents[1] / "out/town-art.png")
print("ok")
