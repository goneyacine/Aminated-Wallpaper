"""The room itself: walls, desk, window with wet glass, bookshelf and what hangs on the wall."""
import math
import random

from mathutils import Euler

import layout as L
from shapes import add, ball, box, star, tube


def item(name):
    return L.ITEMS[name].center, L.ITEMS[name].size


def walls():
    y, t = L.ROOM["wall_y"], 0.14
    (x0, x1), (z0, z1), (rx0, rx1), rz = L.WINDOW["x"], L.WINDOW["z"], L.ROOM["x"], L.ROOM["z"][1]
    for a, b, c, d in ((rx0, x0, 0, rz), (x1, rx1, 0, rz), (x0, x1, 0, z0), (x0, x1, z1, rz)):
        box("wall", ((a + b) / 2, y + t / 2 + 0.001, (c + d) / 2), (b - a, t, d - c), "wall", 0)
    for x in (rx0 - 0.05, rx1 + 0.05):
        box("wall_side", (x, -0.8, rz / 2), (0.1, 3.2, rz), "wall", 0)
    box("ceiling", (0, -0.8, rz + 0.05), (4.6, 3.2, 0.1), "wall", 0)
    box("wall_behind", (0, -2.45, rz / 2), (4.6, 0.1, rz), "wall", 0)


def desk():
    (x0, x1), (y0, y1), top = L.DESK["x"], L.DESK["y"], L.DESK["top"]
    box("desk", ((x0 + x1) / 2, (y0 + y1) / 2, top - L.DESK["thick"] / 2), (x1 - x0, y1 - y0, L.DESK["thick"]), "desk", 0.004)


def window():
    y, (x0, x1), (z0, z1) = L.ROOM["wall_y"], L.WINDOW["x"], L.WINDOW["z"]
    f, px, pw, mid = L.WINDOW["frame"], L.WINDOW["post_x"], L.WINDOW["post_w"], (z0 + z1) / 2
    box("sill", ((x0 + x1) / 2, y - 0.050, L.SILL_TOP - 0.014), (x1 - x0 + 0.06, 0.200, 0.028), "walnut", 0.003)
    for x in (x0 + f / 2, x1 - f / 2):
        box("frame_black", (x, y + 0.030, mid), (f, 0.070, z1 - z0), "black_metal", 0.0025)
    for z in (z0 + f / 2, z1 - f / 2):
        box("frame_black", ((x0 + x1) / 2, y + 0.030, z), (x1 - x0, 0.070, f), "black_metal", 0.0025)
    box("frame_black", (px, y + 0.030, mid), (pw, 0.060, z1 - z0 - 2 * f), "black_metal", 0.002)
    for x in (x0 - 0.004, x1 + 0.004):  # brick reveals
        box("reveal", (x, y + 0.075, mid), (0.010, 0.145, z1 - z0), "wall", 0)
    box("handle", (px, y - 0.012, 1.24), (0.010, 0.014, 0.120), "brushed_brass", 0.003)
    for name in ("glass_left", "glass_right"):
        c, (sx, _, sz) = item(name)
        add(name, [(c[0] + a * sx / 2, c[1], c[2] + b * sz / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
            [(0, 1, 2, 3)], "glass")
        drops(name, c, sx, sz)


def drops(name, center, sx, sz):
    """Real domes of water on the outside of the glass. Each one bends the view behind it."""
    rng, verts, faces = random.Random(name), [], []
    rings, sides = 4, 10

    def drop(x, z, r, tall):
        first, y = len(verts), center[1] + 0.002
        for i in range(rings):
            a = math.pi / 2 * i / rings
            for j in range(sides):
                b = 2 * math.pi * j / sides
                sag = 1 + 0.25 * (tall - 1) * -math.sin(b)
                verts.append((x + r * math.cos(a) * math.cos(b), y + r * 0.62 * math.sin(a),
                              z + r * tall * math.cos(a) * math.sin(b) * sag))
        verts.append((x, y + r * 0.62, z))
        for i in range(rings - 1):
            for j in range(sides):
                k = (j + 1) % sides
                faces.append((first + i * sides + j, first + i * sides + k, first + (i + 1) * sides + k, first + (i + 1) * sides + j))
        for j in range(sides):
            faces.append((first + (rings - 1) * sides + j, first + (rings - 1) * sides + (j + 1) % sides, len(verts) - 1))
        faces.append(tuple(first + j for j in range(sides))[::-1])

    x0, z0 = center[0] - sx / 2, center[2] - sz / 2
    visible = min(sz, 1.98 - z0)
    for _ in range(int(3100 * sx)):
        r = 0.0007 + 0.0024 * rng.random() ** 3.2
        drop(x0 + rng.random() * sx, z0 + rng.random() * visible, r, rng.uniform(1.0, 1.25))
    for _ in range(26):  # drops running down, each leaving a broken trail
        x, z, r = x0 + rng.uniform(0.02, sx - 0.02), z0 + rng.uniform(0.02, visible * 0.8), rng.uniform(0.0026, 0.0042)
        drop(x, z, r, 1.6)
        wander = 0
        for i in range(rng.randint(12, 38)):
            wander += rng.uniform(-0.0012, 0.0012)
            z += rng.uniform(0.005, 0.013)
            if z > z0 + visible:
                break
            drop(x + wander, z, r * rng.uniform(0.18, 0.42), rng.uniform(1, 1.8))
    add(name + "_drops", verts, faces, "water", smooth=True)


def book(name, center, size, mat, quat=None, bands=(0.10, 0.18, 0.82, 0.90), ornament=True, pages="page_edge", title=None, ornament_at=0.28):
    """Standing book: size is (thickness, depth, height), spine toward the room (-Y)."""
    w, d, h = size
    bulge, board, n = min(0.008, w * 0.24), 0.0024, 10
    outer = [(w / 2, d / 2)] + [(w / 2 * math.cos(math.pi * i / n), -d / 2 - bulge * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(-w / 2, d / 2)]
    count = len(outer)
    verts = [(x, y, z) for z in (-h / 2, h / 2) for x, y in outer]
    faces = [(i, i + 1, count + i + 1, count + i) for i in range(count - 1)]
    cover = add(name, verts, faces, mat, center, quat=quat, thick=board, thick_offset=1)
    for f in cover.data.polygons:
        f.use_smooth = True
    cover.data.set_sharp_from_angle(angle=math.radians(40))
    b = box(name + "_pages", center, (w - 2 * board, d - 0.004, h - 0.009), pages, 0)
    if quat is not None:
        b.rotation_mode, b.rotation_quaternion = "QUATERNION", quat

    def strip(z0, z1, lift=0.0007):
        v = [(x * 1.004, y - lift, z) for z in (z0, z1) for x, y in outer[1:-1]]
        m = len(outer) - 2
        add(name + "_gold", v, [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], "gold", center, quat=quat)

    for at in bands:
        strip((at - 0.5) * h - 0.0013, (at - 0.5) * h + 0.0013)
    if title:  # gold lettering that follows the curve of the spine
        lying, arabic = quat is not None, title.startswith("spine_ar")
        across = 0.92 if not arabic or lying else 0.98
        tall = w * across * (512 / 176 if arabic else 6) if lying or not arabic else w * across * 176 / 512
        tall = min(tall, h * (0.56 if arabic or lying else 0.62))
        mid = 0.0 if lying or not arabic else 0.17 * h
        verts, uvs, m = [], [], n + 1
        for z in (mid - tall / 2, mid + tall / 2):
            for x, y in outer[1:-1]:
                k, e = (z - mid) / tall + 0.5, 0.5 + x / (w * across)
                verts.append((x * 1.004, y - 0.0009, z))
                uvs.append((k, 1 - e) if lying else (e, k) if arabic else (1 - k, e))
        add(name + "_title", verts, [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], title, center, quat=quat, uvs=uvs)
    if ornament and w > 0.018:
        r = min(w * 0.26, 0.011)
        pts = star(0, 0, r, 8, 0.62, math.pi / 8)
        add(name + "_star", [(x, -d / 2 - bulge - 0.0012, (ornament_at - 0.5) * h + z) for x, z in pts], [tuple(range(len(pts)))], "gold", center, quat=quat)
    return cover


def shelf():
    rng, (x0, x1), (y0, y1) = random.Random(21), L.SHELF["x"], L.SHELF["y"]
    for z in L.SHELF["boards"]:
        box("shelf_board", ((x0 + x1) / 2, (y0 + y1) / 2, z + L.SHELF["thick"] / 2), (x1 - x0, y1 - y0, L.SHELF["thick"]), "walnut", 0.002)
    for x in (x1 - 0.006, x0 + 0.5):  # thin black metal uprights
        for y in (y0 + 0.012, y1 - 0.014):
            box("shelf_post", (x, y, 1.56), (0.013, 0.013, 1.60), "black_metal", 0.001)
    leathers, sets, others = ("leather_green", "leather_red", "leather_brown", "leather_navy"), iter((0, 4, 1, 6, 3, 2, 5, 7, 8) * 4), iter((4, 6, 0, 5, 7, 2, 1, 3) * 6)
    for name in ("shelf_top", "shelf_middle", "shelf_low"):
        (cx, cy, cz), (sx, sy, sz) = item(name)
        x, start, base = cx + sx / 2, cx - sx / 2, cz - sz / 2
        while x > start + 0.03:
            sacred = name != "shelf_low"
            if sacred:  # sets of matching volumes
                volumes, w, h, mat = rng.randint(3, 6), rng.uniform(0.030, 0.043), sz * rng.uniform(0.90, 0.99), rng.choice(leathers)
            else:
                volumes, w, h, mat = 1, rng.uniform(0.016, 0.040), sz * rng.uniform(0.76, 0.98), rng.choice(("cloth_olive", "cloth_grey", "leather_brown", "leather_navy", "cloth_grey"))
            title = f"spine_ar_{next(sets)}" if sacred else f"spine_en_{next(others)}"
            for _ in range(volumes):
                if x - w < start:
                    break
                book(name + "_book", (x - w / 2, cy + rng.uniform(-0.004, 0.004), base + h / 2 + 0.001), (w - 0.0015, sy * 0.9, h), mat,
                     bands=(0.09, 0.16, 0.42, 0.80, 0.90) if sacred else (0.12, 0.88), ornament=sacred, title=title)
                x -= w
            if not sacred and rng.random() < 0.18:
                x -= 0.012


def pile(name, books):
    (cx, cy, cz), (sx, sy, sz) = item(name)
    z = cz - sz / 2
    for i, (mat, w, turn, scale, title) in enumerate(books):
        q = Euler((0, 0, turn)).to_quaternion() @ Euler((0, math.pi / 2, 0)).to_quaternion()
        sacred = title.startswith("spine_ar")
        book(f"{name}_{i}", (cx, cy, z + w / 2 + 0.0015), (w, sy * 0.90 * scale, sx * 0.94 * scale), mat, quat=q, bands=(0.06, 0.10, 0.90, 0.94), ornament=sacred, title=title, ornament_at=0.17)
        z += w + 0.003


def book_piles():
    pile("book_pile", (("leather_green", 0.040, 0.05, 1.0, "spine_ar_4"), ("leather_red", 0.034, -0.07, 0.97, "spine_ar_3"), ("leather_navy", 0.034, 0.09, 0.94, "spine_ar_5"), ("leather_brown", 0.024, -0.02, 0.88, "spine_ar_7")))
    pile("book_pile_left", (("cloth_grey", 0.034, 0.04, 1.0, "spine_en_0"), ("leather_brown", 0.030, -0.06, 0.96, "spine_en_1"), ("cloth_olive", 0.026, 0.07, 0.92, "spine_en_2")))


def frame(name):
    """Slim black frame, cream mat, dark lettering."""
    (cx, cy, cz), (sx, sy, sz) = item(name)
    front, edge, mat = cy - sy / 2, 0.0065, 0.010 if min(sx, sz) < 0.15 else 0.014
    for a, b, w, h in ((0, 1, sx, edge), (0, -1, sx, edge), (1, 0, edge, sz - 2 * edge), (-1, 0, edge, sz - 2 * edge)):
        box(name + "_frame", (cx + a * (sx - edge) / 2, cy, cz + b * (sz - edge) / 2), (w, sy, h), "black_metal", 0.0008)

    def sheet(label, inset, depth, what):
        w, h = sx / 2 - inset, sz / 2 - inset
        add(name + label, [(cx + a * w, front + depth, cz + b * h) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], what, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])

    sheet("_mat", edge, 0.0052, "mat_board")
    sheet("_paper", edge + mat, 0.0048, name)


def frames():
    for name, i in L.ITEMS.items():
        if i.kind == "frame":
            frame(name)
    frame("card_hamd")
    (x, y, z), (_, sy, sz) = item("card_hamd")
    box("card_hamd_stand", (x, y + 0.018, z - sz * 0.10), (0.012, 0.036, 0.004), "black_metal", 0.001)


def build():
    for part in (walls, desk, window, shelf, book_piles, frames):
        part()
