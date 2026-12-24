"""What stands on the desk: the Quran, the lights, notebooks, plants, mug and clock."""
import math
import random

from mathutils import Matrix, Vector

import layout as L
import models
from shapes import add, ball, box, circle, lathe, path, tube

TOP = L.DESK["top"]


def item(name):
    return L.ITEMS[name].center, L.ITEMS[name].size


# ---------------------------------------------------------------- the Quran

PAGE_W, PAGE_L = 0.230, 0.3287  # true page proportions, 1531 x 2188


def quran():
    """An open mushaf lying on the desk: flat cover, two blocks of pages that swell gently from the spine."""
    (cx, cy, _), _ = item("quran")
    turn = Matrix.Rotation(-0.035, 3, "Z")

    def at(x, along, up):
        return Vector((cx, cy, TOP)) + turn @ Vector((x, along, up))

    def top(t):
        return 0.0125 + 0.0185 * (1 - math.exp(-t * 10)) - 0.0065 * t + 0.0022 * math.sin(math.pi * min(1, t * 1.1))

    n = 40
    for side, label in ((-1, "left"), (1, "right")):
        def surface(name, mat, height, grow, uv=True):
            verts, uvs, faces = [], [], []
            for i in range(n + 1):
                t = i / n
                for v in (0, 1):
                    verts.append(at(side * (0.0010 + t * (PAGE_W + grow)), (v - 0.5) * (PAGE_L + 2 * grow), height(t)))
                    uvs.append((t if side > 0 else 1 - t, v))
            for i in range(n):
                q = (2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1)
                faces.append(q if side > 0 else q[::-1])
            return add(name, verts, faces, mat, smooth=True, uvs=uvs if uv else None)

        surface(f"quran_page_{label}", f"mushaf_{label}", top, 0)
        rows = 9  # the edges of the pages, in fine layers
        for kind in ("front", "back", "outer"):
            verts, faces = [], []
            for r in range(rows + 1):
                k = r / rows
                for i in range(n + 1 if kind != "outer" else 2):
                    t = i / n if kind != "outer" else 1
                    v = (-0.5 if kind == "front" else 0.5) if kind != "outer" else i - 0.5
                    out = 0.0009 * (r % 2) + 0.004 * (1 - k) * (kind == "outer")
                    x = side * (0.0010 + t * PAGE_W + (out if kind == "outer" else 0))
                    y = v * PAGE_L + (out * (-1 if kind == "front" else 1) if kind != "outer" else 0)
                    verts.append(at(x, y, 0.0040 + (top(t) - 0.0002 - 0.0040) * k))
            m = n + 1 if kind != "outer" else 2
            for r in range(rows):
                for i in range(m - 1):
                    faces.append((r * m + i, r * m + i + 1, (r + 1) * m + i + 1, (r + 1) * m + i))
            add(f"quran_edge_{label}", verts, faces, "page_edge")
        c = at(side * (PAGE_W + 0.008) / 2, 0, 0.0020)
        box(f"quran_cover_{label}", c, (PAGE_W + 0.008, PAGE_L + 0.014, 0.0038), "leather_green", 0.0014, (0, 0, -0.035))
        for a, b, w, h in ((0, -1, PAGE_W - 0.010, 0.0010), (0, 1, PAGE_W - 0.010, 0.0010)):  # gold line along the cover's edge
            box("quran_gold", at(side * PAGE_W / 2, b * (PAGE_L / 2 + 0.0040), 0.0041), (w, h, 0.0004), "gold", 0, (0, 0, -0.035))
    ribbon = [at(0.0, PAGE_L * 0.46, 0.0150), at(0.001, 0, 0.0142), at(0.003, -PAGE_L * 0.47, 0.0142), at(0.006, -PAGE_L * 0.515, 0.0090), at(0.012, -PAGE_L * 0.545, 0.0014), at(0.022, -PAGE_L * 0.575, 0.0010)]
    path("quran_ribbon", ribbon, 0.0012, "gold")


# ---------------------------------------------------------------- plants

def leaves(name, mat, stalks):
    """stalks: (base, direction, length, width, droop) for each leaf."""
    verts, uvs, faces, rows = [], [], [], 7
    for base, direction, length, width, droop in stalks:
        d = Vector(direction).normalized()
        across = d.cross(Vector((0, 0, 1)))
        across = across.normalized() if across.length > 1e-3 else Vector((1, 0, 0))
        p, first = Vector(base), len(verts)
        for i in range(rows):
            t = i / (rows - 1)
            w = width * math.sin(math.pi * min(1, 0.06 + t * 0.94) ** 0.78) * 0.5
            fold = across.cross(d).normalized() * w * 0.34
            for j, u in ((-1, 0), (0, 0.5), (1, 1)):
                verts.append(p + across * w * j + (fold if j else Vector((0, 0, 0))))
                uvs.append((u, t))
            p = p + d * length / (rows - 1)
            d = (d + Vector((0, 0, -droop / rows))).normalized()
        for i in range(rows - 1):
            for j in (0, 1):
                a = first + 3 * i + j
                faces.append((a, a + 1, a + 4, a + 3))
    return add(name, verts, faces, mat, smooth=True, uvs=uvs)


def plants():
    """Two real potted plants from the model library."""
    for name, model, turn in (("plant_left", "potted_plant_04", 0.6), ("plant_right", "potted_plant_02", 2.2)):
        (x, y, z), (_, _, tall) = item(name)
        models.place(model, name, (x, y, z - tall / 2), tall * (0.86 if name == "plant_left" else 0.98), turn)


# ---------------------------------------------------------------- small things

def notebooks():
    (cx, cy, _), (sx, sy, _) = item("notebook_open")
    turn = Matrix.Rotation(0.10, 3, "Z")

    def on_page(u, v, side, up=0.0):
        t = abs(u)
        z = 0.012 + 0.010 * math.sin(math.pi * min(1, t * 1.15)) ** 0.8 + up
        return Vector((cx, cy, TOP)) + turn @ Vector((side * t * sx / 2, (v - 0.5) * sy, z))

    for side in (-1, 1):
        n, verts, uvs, faces = 16, [], [], []
        for i in range(n + 1):
            for v in (0, 1):
                verts.append(on_page(i / n, v, side))
                uvs.append((i / n * sx / 2, v * sy))
        for i in range(n):
            q = (2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1)
            faces.append(q if side > 0 else q[::-1])
        add("notebook_page", verts, faces, "ruled", smooth=True, uvs=uvs, thick=0.011)
        c = Vector((cx, cy, TOP + 0.0012)) + turn @ Vector((side * sx / 4, 0, 0))
        box("notebook_cover", c, (sx / 2 + 0.006, sy + 0.010, 0.0024), "leather_brown", 0.001, (0, 0, 0.10))
    # an engineer's page: a step response, with its axes, and a small feedback loop
    rng = random.Random(2)

    def draw(points, side=1, r=0.00042):
        path("sketch", [on_page(u, v, side, 0.0004) for u, v in points], r, "ink")

    draw([(0.16, 0.90), (0.16, 0.58)])
    draw([(0.13, 0.60), (0.88, 0.60)])
    draw([(0.16 + 0.66 * i / 40, 0.60 + 0.20 * (1 - math.exp(-i / 6.5) * math.cos(i / 2.6))) for i in range(41)], r=0.0006)
    draw([(0.16 + 0.66 * i / 20, 0.80) for i in range(0, 21, 20)], r=0.00025)
    for u0, u1, v0, v1 in ((0.32, 0.46, 0.34, 0.44), (0.58, 0.74, 0.34, 0.44)):
        draw([(u0, v0), (u1, v0)]), draw([(u1, v0), (u1, v1)]), draw([(u1, v1), (u0, v1)]), draw([(u0, v1), (u0, v0)])
    for a, b in (((0.12, 0.39), (0.32, 0.39)), ((0.46, 0.39), (0.58, 0.39)), ((0.74, 0.39), (0.92, 0.39)), ((0.84, 0.39), (0.84, 0.24)), ((0.84, 0.24), (0.21, 0.24)), ((0.21, 0.24), (0.21, 0.39))):
        draw([a, b])
    for row in range(11):  # loose pen lines, not letters of any language
        u, v = 0.12, 0.88 - row * 0.066
        while u < (0.90 if row % 4 != 3 else 0.55):
            n = rng.randint(4, 9)
            draw([(u + i * 0.0095, v + rng.uniform(-0.007, 0.009)) for i in range(n)], -1, 0.00036)
            u += n * 0.0095 + 0.022
    a, b = on_page(0.10, 0.20, 1, 0.006), on_page(0.62, 0.115, 1, 0.006)
    tube("pen", a, b, 0.0046, "black")
    d = (b - a).normalized()
    tube("pen_tip", a, a - d * 0.016, 0.0042, "gold", 0.0008)
    tube("pen_band", a.lerp(b, 0.42), a.lerp(b, 0.46), 0.0050, "gold")
    tube("pen_end", b, b + d * 0.007, 0.0046, "gold", 0.0030)
    tube("pen_clip", a.lerp(b, 0.62) + Vector((0, 0, 0.0058)), a.lerp(b, 0.98) + Vector((0, 0, 0.0058)), 0.0010, "gold")


def misbaha():
    (x, y, _), (sx, sy, _) = item("misbaha")
    n, r = 33, 0.0052
    points = []
    for i in range(n + 1):
        a = -math.pi / 2 + 2 * math.pi * (i + 0.5) / (n + 1)
        k = 1 + 0.10 * math.sin(2 * a + 0.6) + 0.07 * math.sin(3 * a)
        points.append(Vector((x + sx * 0.46 * k * math.cos(a), y + sy * 0.46 * k * math.sin(a), TOP + r)))
    for i, p in enumerate(points[:n]):
        ball("bead", p, (2 * r, 2 * r, 2 * r * 0.96), "gold" if i in (10, 21) else "bead", 2)
    path("bead_thread", points, 0.0008, "thread", closed=True)
    end = points[n]
    ball("bead_long", end + Vector((0.002, -0.010, 0.001)), (0.009, 0.024, 0.009), "bead")
    rng = random.Random(5)
    for _ in range(26):
        s = rng.uniform(-1, 1)
        path("tassel", [end + Vector((0.003, -0.021, 0)), end + Vector((0.004 + s * 0.004, -0.034, 0.001)), end + Vector((0.006 + s * 0.011, -0.052 - rng.uniform(0, 0.006), -r + 0.001))], 0.0006, "thread")


def mug():
    (x, y, _), (_, sy, sz) = item("mug")
    r = sy / 2
    lathe("mug", (x, y, TOP), [(0.001, 0.003), (r * 0.80, 0.003), (r * 0.84, 0), (r * 0.94, 0.003), (r, 0.014), (r, sz - 0.004), (r * 0.985, sz), (r * 0.94, sz),
                             (r * 0.915, sz - 0.004), (r * 0.91, 0.012), (0.001, 0.008)], "glaze", 72)
    lathe("tea", (x, y, TOP + sz - 0.016), [(0.001, 0), (r * 0.912, 0)], "tea", 48)
    face = math.atan2(L.CAMERA["pos"][1] - y, L.CAMERA["pos"][0] - x)
    h = face + math.radians(98)
    out = Vector((math.cos(h), math.sin(h), 0))
    handle = [Vector((x, y, TOP + z)) + out * (r + d) for d, z in ((-0.004, 0.076), (0.014, 0.080), (0.029, 0.066), (0.029, 0.040), (0.016, 0.022), (-0.004, 0.020))]
    path("mug_handle", handle, 0.0058, "glaze")

    def wrap(u, v):
        a = face - u / r
        return (x + (r + 0.0004) * math.cos(a), y + (r + 0.0004) * math.sin(a), TOP + sz * 0.50 + v)

    def leaf(u, v, angle, length, width):
        side, n = [], 10
        for s in (1, -1):
            for i in range(n + 1):
                t = i / n if s > 0 else 1 - i / n
                side.append((t * length, s * width * math.sin(math.pi * t) ** 0.9 * (1 - 0.35 * t)))
        c, s = math.cos(angle), math.sin(angle)
        pts = [(u + a * c - b * s, v + a * s + b * c) for a, b in side]
        add("mug_leaf", [wrap(*p) for p in pts], [tuple(range(len(pts)))], "decal")

    leaf(0, -0.004, math.pi / 2, 0.030, 0.0085)
    leaf(-0.001, -0.007, math.radians(150), 0.021, 0.0062)
    leaf(0.001, -0.007, math.radians(30), 0.021, 0.0062)
    path("mug_stalk", [wrap(0, -0.022), wrap(0.0005, -0.012), wrap(0, 0.006)], 0.0007, "decal")
    look = (Vector(L.CAMERA["pos"]) - Vector((x, y, TOP + 0.2))).normalized()
    right = Vector((0, 0, 1)).cross(look).normalized()
    for k, (w, tall) in enumerate(((0.150, 0.230), (0.120, 0.180))):
        c = Vector((x, y, TOP + sz - 0.012)) + look * (0.006 - 0.02 * k)
        flip = -1 if k else 1
        o = add("steam", [c + right * a * w / 2 + Vector((0, 0, b * tall)) for a, b in ((-1, 0), (1, 0), (1, 1), (-1, 1))], [(0, 1, 2, 3)], "steam",
                uvs=[(0 if flip > 0 else 1, 0), (1 if flip > 0 else 0, 0), (1 if flip > 0 else 0, 1), (0 if flip > 0 else 1, 1)])
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False


SEGMENTS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}


def digits(text, center, right, up, height, mat):
    """Seven-segment numbers on any flat surface."""
    center, right, up = Vector(center), Vector(right), Vector(up)
    w, t = height * 0.50, height * 0.085
    widths = [height * 0.36 if c in ":." else w * 1.55 for c in text]
    cursor = -(sum(widths) - w * 0.55) / 2

    def patch(points):
        add("digit", [center + right * a + up * b for a, b in points], [tuple(range(len(points)))], mat)

    def bar(x, y, long, upright):
        a, b = long / 2 - t * 0.12, t / 2  # pointed ends, like a real display
        pts = [(-a, 0), (-a + b, -b), (a - b, -b), (a, 0), (a - b, b), (-a + b, b)]
        patch([(x + (q if upright else p), y + (p if upright else q)) for p, q in (pts if not upright else pts[::-1])])

    for ch, wide in zip(text, widths):
        if ch in ":.":
            for s in ((-1, 1) if ch == ":" else (-2.4,)):
                patch([(cursor + height * 0.07 + p, s * height * 0.20 + q) for p, q in circle(0, 0, t * 0.62, 12)])
        else:
            c, h = cursor + w / 2, height
            for name, (px, py, vertical) in {"a": (0, h / 2, 0), "g": (0, 0, 0), "d": (0, -h / 2, 0), "b": (w / 2, h / 4, 1), "c": (w / 2, -h / 4, 1), "e": (-w / 2, -h / 4, 1), "f": (-w / 2, h / 4, 1)}.items():
                if name in SEGMENTS[ch]:
                    bar(c + px, py, h / 2 if vertical else w, vertical)
        cursor += wide


def clock(text="20:15"):
    (x, y, z), (sx, sy, sz) = item("clock")
    box("clock", (x, y, z), (sx, sy, sz), "black", 0.012)
    digits(text, (x, y - sy / 2 - 0.0006, z), (1, 0, 0), (0, 0, 1), sz * 0.40, "digits")


def build():
    for part in (quran, plants, notebooks, misbaha, mug, clock):
        part()
