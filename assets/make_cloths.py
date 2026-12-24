"""Three cloths for the room at Al-Aqsa, drawn by ourselves: the flag of Palestine, cross-stitch embroidery (tatreez) and a keffiyeh."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parent / "textures"


def flag():
    """1 to 2. Three equal stripes, and a red triangle that reaches a third of the length."""
    w, h, s = 1536, 768, 2
    img = Image.new("RGB", (w * s, h * s), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, w * s, h * s // 3 - 1), fill=(12, 12, 13)), d.rectangle((0, h * s * 2 // 3, w * s, h * s), fill=(0, 151, 54))
    d.polygon([(0, 0), (w * s / 3, h * s / 2), (0, h * s)], fill=(238, 42, 53))
    a = np.asarray(img.resize((w, h), Image.LANCZOS)).astype(np.float32)
    y, x = np.mgrid[0:h, 0:w]
    weave = 1 - 0.05 * ((x // 2 + y // 2) % 2)
    hem = np.where((x > w - 14) & (x < w - 10) | (y < 14) & (y > 10) | (y > h - 14) & (y < h - 10), 0.86, 1)
    Image.fromarray(np.clip(a * (weave * hem)[..., None], 0, 255).astype(np.uint8)).save(OUT / "flag_palestine.png")


def tatreez():
    """Every stitch is a small cross. Eight-pointed stars, cypresses and a border of waves."""
    gw, gh, k = 144, 72, 12
    grid = np.zeros((gh, gw), int)  # 0 cloth, 1 red, 2 dark red, 3 green, 4 gold

    def put(x, y, c):
        if 0 <= x < gw and 0 <= y < gh:
            grid[y, x] = c

    for cx in range(12, gw, 24):
        for y in range(-10, 11):  # the star of Bethlehem
            for x in range(-10, 11):
                a, b = abs(x), abs(y)
                if max(a, b) <= 7 and (a + b <= 9) and not (min(a, b) == 0 and max(a, b) > 2 and max(a, b) < 6) and abs(a - b) != 0 or a + b <= 2 or (a == b and a <= 5 and a % 2):
                    put(cx + x, 36 + y, 1 if (a + b) % 5 else 2)
        put(cx, 36, 4), [put(cx + dx, 36 + dy, 4) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        for q in (-1, 1):  # diamonds above and below
            for y in range(-3, 4):
                for x in range(-3, 4):
                    if abs(x) + abs(y) in (3, 1):
                        put(cx + x, 36 + q * 14 + y, 3 if abs(x) + abs(y) == 3 else 1)
        for y in range(0, 21):  # a cypress between two stars
            wide = (y % 5) // 1 if y < 18 else 0
            for x in range(-min(wide, 4), min(wide, 4) + 1):
                put(cx + 12 + x, 26 + y, 3 if abs(x) < 3 else 1)
    for x in range(gw):
        z = abs((x % 12) - 6)
        for top in (3, gh - 11):
            put(x, top, 2), put(x, top + 7, 2), put(x, top + 1 + min(z, 5), 1), put(x, top + 6 - min(z, 5), 4 if x % 12 in (0, 6) else 1)
    colors = {1: (158, 22, 28), 2: (98, 12, 20), 3: (30, 92, 56), 4: (206, 150, 52)}
    y, x = np.mgrid[0:gh * k, 0:gw * k]
    img = np.empty((gh * k, gw * k, 3), np.float32)
    img[:] = (226, 214, 188)
    img *= (1 - 0.10 * ((x // 3 + y // 3) % 2))[..., None]
    u, v = x % k - (k - 1) / 2, y % k - (k - 1) / 2
    cross = (np.minimum(np.abs(u - v), np.abs(u + v)) < 3.1) & (np.maximum(np.abs(u), np.abs(v)) < k / 2 - 0.4)
    shade = np.where(np.abs(u - v) < 3.1, 1.08, 0.90)
    big = np.kron(grid, np.ones((k, k), int))
    for c, rgb in colors.items():
        m = cross & (big == c)
        img[m] = np.array(rgb) * shade[m][:, None]
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(OUT / "tatreez.png")


def keffiyeh():
    """White cotton with black: a net in the middle, olive leaves and broad lines along the edge."""
    n, s = 1200, 2
    img = Image.new("RGB", (n * s, n * s), (236, 233, 225))
    d, ink = ImageDraw.Draw(img), (22, 21, 22)
    edge = 250 * s
    for i in range(-n * s, 2 * n * s, 34 * s):  # the net
        d.line([(i, edge), (i + n * s, edge + n * s)], fill=ink, width=5 * s), d.line([(i, edge), (i - n * s, edge + n * s)], fill=ink, width=5 * s)
    for i in range(0, 2 * n, 34):
        for j in range(250, n, 17):
            x = (i + (17 if (j - 250) // 17 % 2 else 0)) * s
            d.ellipse((x - 7 * s, j * s - 7 * s, x + 7 * s, j * s + 7 * s), fill=ink)
    d.rectangle((0, 0, n * s, edge), fill=(236, 233, 225))
    for y, w in ((14, 6), (34, 20), (70, 6), (176, 6), (196, 20), (232, 6)):
        d.rectangle((0, y * s, n * s, (y + w) * s), fill=ink)
    for x in range(0, n, 48):  # leaves
        for q in (-1, 1):
            c = (x + 24 + q * 9) * s, (126 + q * 14) * s
            leaf = Image.new("L", (70 * s, 24 * s), 0)
            ImageDraw.Draw(leaf).ellipse((4 * s, 3 * s, 66 * s, 21 * s), fill=255)
            leaf = leaf.rotate(52, expand=True)
            img.paste(ink, (int(c[0] - leaf.width / 2), int(c[1] - leaf.height / 2)), leaf)
    a = np.asarray(img.resize((n, n), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))).astype(np.float32)
    y, x = np.mgrid[0:n, 0:n]
    Image.fromarray(np.clip(a * (1 - 0.09 * ((x // 3 + y // 3) % 2))[..., None], 0, 255).astype(np.uint8)).save(OUT / "keffiyeh.png")


if __name__ == "__main__":
    flag(), tatreez(), keffiyeh()
