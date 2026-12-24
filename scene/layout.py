"""Every position and size in the room. Meters, Z up, the camera looks toward +Y.

Plain Python on purpose: the tests, Blender and the C++ export all read this.
"""
import math
from dataclasses import dataclass
from itertools import product

ASPECT = 16 / 9
ROOM = {"x": (-2.2, 2.2), "wall_y": 0.70, "z": (0.0, 2.7)}
DESK = {"x": (-1.95, 1.95), "y": (-0.70, 0.70), "top": 0.76, "thick": 0.045}
SILL_TOP = 0.90
WINDOW = {"x": (-0.36, 1.50), "z": (0.92, 2.45), "frame": 0.030, "post_x": 0.285, "post_w": 0.020}

CAMERA = {
    "pos": (0.10, -1.50, 1.42),
    "target": (0.15, 0.70, 1.111),
    "lens": 26.0,
    "sensor": 36.0,
    "drift": (0.030, 0.012, 0.018),
}


@dataclass(frozen=True)
class Item:
    center: tuple
    size: tuple
    kind: str


def _sub(a, b):
    return tuple(i - j for i, j in zip(a, b))


def _dot(a, b):
    return sum(i * j for i, j in zip(a, b))


def _unit(a):
    n = math.sqrt(_dot(a, a))
    return tuple(i / n for i in a)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _basis(cam_pos):
    forward = _unit(_sub(CAMERA["target"], cam_pos))
    right = _unit(_cross(forward, (0, 0, 1)))
    return forward, right, _cross(right, forward)


def _half():
    h = CAMERA["sensor"] / 2 / CAMERA["lens"]
    return h, h / ASPECT


def project(point, cam_pos=None):
    """Screen position (0..1 from the top left) and depth of a point."""
    cam_pos = cam_pos or CAMERA["pos"]
    forward, right, up = _basis(cam_pos)
    d = _sub(point, cam_pos)
    depth = _dot(d, forward)
    hw, hh = _half()
    return 0.5 + _dot(d, right) / depth / hw / 2, 0.5 - _dot(d, up) / depth / hh / 2, depth


def ray(uv, cam_pos=None):
    cam_pos = cam_pos or CAMERA["pos"]
    forward, right, up = _basis(cam_pos)
    hw, hh = _half()
    a, b = (uv[0] - 0.5) * 2 * hw, (0.5 - uv[1]) * 2 * hh
    return _unit(tuple(f + a * r + b * u for f, r, u in zip(forward, right, up)))


def at_distance(u, v, y):
    """World point seen at screen position (u, v) on the plane at this y."""
    d, p = ray((u, v)), CAMERA["pos"]
    t = (y - p[1]) / d[1]
    return tuple(i + t * j for i, j in zip(p, d))


def ray_hits_room(uv, cam_pos=None):
    p, d = cam_pos or CAMERA["pos"], ray(uv, cam_pos)
    if d[2] < 0:
        t = (DESK["top"] - p[2]) / d[2]
        x, y = p[0] + t * d[0], p[1] + t * d[1]
        if DESK["x"][0] < x < DESK["x"][1] and DESK["y"][0] < y < DESK["y"][1]:
            return True
    if d[1] <= 0:
        return False
    t = (ROOM["wall_y"] - p[1]) / d[1]
    x, z = p[0] + t * d[0], p[2] + t * d[2]
    return ROOM["x"][0] < x < ROOM["x"][1] and DESK["top"] < z < ROOM["z"][1]


def drift_positions():
    p, a = CAMERA["pos"], CAMERA["drift"]
    return [tuple(i + s * j for i, s, j in zip(p, signs, a)) for signs in product((-1, 1), repeat=3)]


def bounds(name):
    item = ITEMS[name]
    return (
        tuple(c - s / 2 for c, s in zip(item.center, item.size)),
        tuple(c + s / 2 for c, s in zip(item.center, item.size)),
    )


def screen_box(name, cam_pos=None):
    lo, hi = bounds(name)
    pts = [project(p, cam_pos) for p in product(*zip(lo, hi))]
    us, vs = [p[0] for p in pts], [p[1] for p in pts]
    return min(us), min(vs), max(us), max(vs)


def _on(z, x, y, sx, sy, sz, kind):
    """An item standing on height z."""
    return Item((x, y, z + sz / 2), (sx, sy, sz), kind)


_T, _W = DESK["top"], ROOM["wall_y"]
_g = WINDOW["frame"]
_gz = (WINDOW["z"][0] + _g, WINDOW["z"][1] - _g)
_post = (WINDOW["post_x"] - WINDOW["post_w"] / 2, WINDOW["post_x"] + WINDOW["post_w"] / 2)


def _glass(x0, x1):
    return Item(((x0 + x1) / 2, _W + 0.05, sum(_gz) / 2), (x1 - x0, 0.006, _gz[1] - _gz[0]), "window")


# The mosque stands across the valley. Its foot is placed by where it should appear on screen.
MOSQUE_Y = 135.0
_foot = at_distance(0.785, 0.368, MOSQUE_Y)
_minaret_foot = at_distance(0.700, 0.370, MOSQUE_Y - 6)
# four wide frames for the longer notes, two by two, as wide together as the row above them
_prints = {"card_knowledge": (-0.8345, 1.2885), "card_time": (-0.529, 1.2885), "card_days": (-0.8345, 1.134), "card_dhikr": (-0.529, 1.134)}

ITEMS = {
    # heart of the scene
    "quran": _on(_T, 0.445, -0.085, 0.475, 0.345, 0.036, "quran"),
    "misbaha": _on(_T, 0.115, 0.305, 0.16, 0.12, 0.012, "small"),
    # light
    "lamp_base": _on(_T, -0.232, 0.425, 0.12, 0.12, 0.016, "light"),
    "lamp_head": Item((0.065, 0.075, 1.375), (0.25, 0.14, 0.09), "light"),
    # work
    "laptop": _on(_T, -0.185, 0.175, 0.40, 0.27, 0.245, "device"),
    "plc": _on(_T, 0.415, 0.435, 0.260, 0.135, 0.220, "device"),  # the user's own compact PLC on a small rail holder
    "mouse": _on(_T, 0.068, 0.095, 0.060, 0.100, 0.036, "device"),
    "notebook_open": _on(_T, -0.235, -0.155, 0.42, 0.29, 0.022, "notebook"),
    "tablet": _on(_T, 0.088, -0.165, 0.170, 0.235, 0.007, "device"),
    "sticky_pads": _on(_T, -0.645, 0.045, 0.17, 0.10, 0.02, "small"),
    "leather_notebook": _on(_T, 0.455, 0.265, 0.19, 0.135, 0.016, "notebook"),
    "organizer": _on(_T, -0.548, 0.465, 0.18, 0.11, 0.19, "small"),
    "robot_arm": _on(_T, -0.565, 0.270, 0.15, 0.13, 0.25, "small"),
    "book_pile": _on(_T, 0.87, 0.16, 0.26, 0.20, 0.14, "book_pile"),
    "book_pile_left": _on(_T, -0.95, 0.21, 0.25, 0.19, 0.10, "book_pile"),
    "mug": _on(_T, 1.095, -0.03, 0.11, 0.085, 0.095, "mug"),
    "plant_left": _on(_T, -0.78, 0.45, 0.24, 0.24, 0.27, "plant"),
    "plant_right": _on(_T, 1.36, 0.42, 0.26, 0.26, 0.38, "plant"),
    # dates, far left, away from the Quran
    "dates": _on(_T, -0.530, -0.170, 0.125, 0.125, 0.055, "food"),
    # engineering corner, front right
    "pcb": _on(_T, 0.76, -0.16, 0.12, 0.10, 0.02, "tool"),
    "breadboard": _on(_T, 0.86, -0.265, 0.18, 0.08, 0.03, "tool"),
    "multimeter": _on(_T, 0.945, -0.125, 0.11, 0.16, 0.035, "tool"),
    "caliper": _on(_T, 0.820, 0.015, 0.21, 0.07, 0.008, "tool"),
    "calculator": _on(_T, -0.690, -0.150, 0.09, 0.14, 0.014, "tool"),
    # on the window sill
    "vase": _on(SILL_TOP, -0.245, 0.62, 0.10, 0.10, 0.31, "small"),
    "candle": _on(SILL_TOP, 0.095, 0.62, 0.075, 0.075, 0.085, "light"),
    "incense": _on(SILL_TOP, 0.205, 0.63, 0.090, 0.045, 0.020, "small"),
    "clock": _on(SILL_TOP, 1.055, 0.62, 0.19, 0.06, 0.10, "clock"),
    "card_hamd": _on(SILL_TOP, 1.232, 0.63, 0.122, 0.03, 0.090, "note"),
    "glasses": _on(_T + 0.016, 0.460, 0.275, 0.14, 0.12, 0.04, "small"),
    # wall: slim frames in one tidy group
    "verse_large": Item((-0.672, _W - 0.008, 1.782), (0.440, 0.016, 0.200), "frame"),
    "calendar": Item((-0.878, _W - 0.008, 1.500), (0.205, 0.016, 0.255), "frame"),
    "verse_small": Item((-0.664, _W - 0.008, 1.500), (0.178, 0.016, 0.255), "frame"),
    "card_dua": Item((-0.468, _W - 0.008, 1.567), (0.170, 0.016, 0.121), "frame"),
    "card_steady": Item((-0.468, _W - 0.008, 1.433), (0.170, 0.016, 0.121), "frame"),
    **{n: Item((x, _W - 0.008, z), (0.292, 0.016, 0.141), "frame") for n, (x, z) in _prints.items()},
    # shelf, religious books above the others
    "shelf_top": _on(1.70, -1.60, 0.57, 1.10, 0.18, 0.23, "shelf_islamic"),
    "shelf_middle": _on(1.36, -1.60, 0.57, 1.10, 0.18, 0.24, "shelf_islamic"),
    "shelf_low": _on(1.03, -1.60, 0.57, 1.10, 0.18, 0.24, "shelf_other"),
    # window
    "glass_left": _glass(WINDOW["x"][0] + _g, _post[0]),
    "glass_right": _glass(_post[1], WINDOW["x"][1] - _g),
    "window_post": Item((WINDOW["post_x"], _W, sum(WINDOW["z"]) / 2),
                        (WINDOW["post_w"], 0.05, WINDOW["z"][1] - WINDOW["z"][0]), "window"),
    # outside
    "mosque": Item((_foot[0], MOSQUE_Y, _foot[2] + 6.0), (27.0, 26.0, 12.0), "outside"),
    "minaret": Item((_minaret_foot[0], MOSQUE_Y - 6, _minaret_foot[2] + 14.0), (5.8, 5.8, 28.0), "outside"),
}

SHELF = {"x": (-2.18, -1.04), "y": (0.42, 0.70), "boards": (0.99, 1.32, 1.66, 2.00), "thick": 0.03}


def lamp_arm(n=26):
    """Points along the thin bent arm of the lamp, from its base to its head."""
    (bx, by, _), (_, _, bh) = ITEMS["lamp_base"].center, ITEMS["lamp_base"].size
    hx, hy, hz = ITEMS["lamp_head"].center
    start, end = (bx, by, DESK["top"] + bh), (hx, hy, hz + 0.022)
    a, b = (bx + 0.004, by, DESK["top"] + bh + 0.62), (end[0] - 0.30, end[1] + 0.20, end[2] + 0.17)
    return [tuple(s * (1 - t) ** 3 + p * 3 * t * (1 - t) ** 2 + q * 3 * t * t * (1 - t) + e * t ** 3 for s, p, q, e in zip(start, a, b, end)) for t in (i / n for i in range(n + 1))]


# Loose papers: x, y, turn, width, height, what is drawn on it. They may lie under things, never near the Quran.
PAPERS = (
    (-0.300, -0.145, 0.27, 0.210, 0.297, "notes"), (-0.590, -0.050, -0.34, 0.210, 0.297, "circuit"), (-0.800, 0.060, 0.18, 0.210, 0.297, "plot"), (-0.735, -0.235, 0.62, 0.210, 0.297, "notes"),
    (0.915, -0.130, 0.30, 0.210, 0.297, "circuit"), (0.855, -0.300, -0.22, 0.210, 0.297, "arm"), (0.055, 0.235, -0.42, 0.148, 0.210, "arm"), (0.735, 0.235, 0.36, 0.148, 0.210, "plot"),
    (0.640, 0.165, -0.55, 0.072, 0.072, "small"), (-0.440, 0.105, 0.48, 0.072, 0.072, "small"),
)


def paper_corners(x, y, turn, w, h, *_):
    c, s = math.cos(turn), math.sin(turn)
    return [(x + a * w / 2 * c - b * h / 2 * s, y + a * w / 2 * s + b * h / 2 * c) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
