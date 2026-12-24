"""The things that make the tables of the places lived in. Everything is put down at (x, y) and turned by `turn`.
Nothing ever lies on the mushaf, and food and drink keep away from it."""
import math
import random

from mathutils import Matrix, Vector

import desk_items
import extras
import layout as L
import materials as M
import models
import player
from shapes import add, ball, box, lathe, path, tube

TOP = L.DESK["top"]


def plain(name, color, rough=0.5, metal=0.0, **more):
    if name not in M._made:
        M._made[name] = M._plain(name, color, rough, metal, **more)
    return name


def glow(name, color, strength):
    if name not in M._made:
        M._made[name] = M._glow(name, color, strength)
    return name


def at(x, y, turn=0.0, z=None):
    base, rot = Vector((x, y, TOP if z is None else z)), Matrix.Rotation(turn, 3, "Z")
    return lambda u, v, h=0.0: base + rot @ Vector((u, v, h))


def moved(name, x, y):
    """Lets the things of the desk be used on another table."""
    i = L.ITEMS[name]
    L.ITEMS[name] = type(i)((x, y, i.center[2]), i.size, i.kind)


def candle_light(where, energy, name="lamp_candle"):
    import bpy
    d = bpy.data.lights.new(name, "POINT")
    d.energy, d.color, d.shadow_soft_size = energy, (1.0, 0.60, 0.28), 0.012
    o = bpy.data.objects.new(name, d)
    o.location = where
    bpy.context.scene.collection.objects.link(o)


def sweep(name, points, radii, mat, sides=22, steps=8):
    """A round, bent body that changes its thickness: spouts, handles, shoots."""
    p, r = [Vector(q) for q in points], list(radii)
    line, wide = [], []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
        for k in range(steps):
            t = k / steps
            line.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
            wide.append(r[i] + (r[i + 1] - r[i]) * t)
    line.append(p[-1]), wide.append(r[-1])
    verts, side = [], None
    for i, q in enumerate(line):
        d = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        side = (side - d * side.dot(d)).normalized() if side else d.orthogonal().normalized()
        up = d.cross(side)
        verts += [q + (side * math.cos(k * math.tau / sides) + up * math.sin(k * math.tau / sides)) * wide[i] for k in range(sides)]
    faces = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(len(line) - 1) for k in range(sides)]
    faces += [tuple(range(sides))[::-1], tuple(range((len(line) - 1) * sides, len(line) * sides))]
    return add(name, verts, faces, mat, smooth=True)


# ---------------------------------------------------------------- books, paper, pens

def book(x, y, z, turn, w, d, h, mat, lines="gold"):
    """A closed book lying flat. Gives back the height of its top."""
    p, r = at(x, y, turn, z), (0, 0, turn)
    for k in (0.0012, h - 0.0012):
        box("tt_cover", p(0, 0, k), (w, d, 0.0024), mat, 0.0009, r)
    box("tt_spine", p(-w / 2 + 0.0012, 0, h / 2), (0.0030, d, h), mat, 0.0012, r)
    box("tt_pages", p(0.001, 0, h / 2), (w - 0.008, d - 0.007, h - 0.0044), "page_edge", 0.0004, r)
    if lines:
        for u, v, a, b in ((0, d / 2 - 0.010, w - 0.018, 0.0011), (0, -d / 2 + 0.010, w - 0.018, 0.0011), (w / 2 - 0.010, 0, 0.0011, d - 0.020), (-w / 2 + 0.012, 0, 0.0011, d - 0.020)):
            box("tt_line", p(u, v, h + 0.0001), (a, b, 0.0004), lines, 0, r)
    return z + h


def books(x, y, them, z=None):
    z = TOP if z is None else z
    for mat, w, d, h, turn in them:
        z = book(x, y, z, turn, w, d, h, mat) + 0.0004
    return z


def glasses(x, y, top):
    moved("glasses", x, y)
    keep, extras.TOP = extras.TOP, top - 0.016
    extras.cozy()
    extras.TOP = keep


def pen(a, b, mat="black", ring="gold"):
    a, b = Vector(a), Vector(b)
    u, up = (b - a).normalized(), Vector((0, 0, 0.0056))
    tube("tt_pen", a, b, 0.0044, mat), tube("tt_pen_tip", a, a - u * 0.015, 0.0040, ring, 0.0008), tube("tt_pen_ring", a.lerp(b, 0.45), a.lerp(b, 0.49), 0.0048, ring)
    tube("tt_pen_end", b, b + u * 0.005, 0.0044, ring, 0.0030), tube("tt_pen_clip", a.lerp(b, 0.66) + up, a.lerp(b, 0.98) + up, 0.0009, ring)


def pencil(a, b, mat="pencil_a"):
    a, b = Vector(a), Vector(b)
    u = (b - a).normalized()
    tube("tt_pencil", a, b, 0.0036, mat, sides=6, smooth=False), tube("tt_pencil_wood", b, b + u * 0.013, 0.0036, "paper", 0.0010, 12), tube("tt_pencil_lead", b + u * 0.013, b + u * 0.017, 0.0010, "ink", 0.0003, 8)


def journal(x, y, turn, drawing="", cover="leather_brown", w=0.32, d=0.215, seed=3, pencil_on=False):
    """An open notebook with written lines (no letters of any language) and perhaps a small drawing."""
    p, rng, r = at(x, y, turn), random.Random(seed), (0, 0, turn)

    def on(u, v, side, up=0.0):
        return p(side * u * w / 2, (v - 0.5) * d, 0.010 + 0.0085 * math.sin(math.pi * min(1, u * 1.15)) ** 0.8 + up)

    for side in (-1, 1):
        n, verts = 16, []
        for i in range(n + 1):
            verts += [on(i / n, 0, side), on(i / n, 1, side)]
        quads = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)]
        add("tt_page", verts, [q if side > 0 else q[::-1] for q in quads], "page", smooth=True, uvs=[(i // 2 / n, i % 2) for i in range(2 * n + 2)], thick=0.009)
        box("tt_journal", p(side * w / 4, 0, 0.0012), (w / 2 + 0.006, d + 0.010, 0.0024), cover, 0.001, r)

    def ink(points, side=1, size=0.00042):
        if len(points) < 7:  # straight strokes keep their corners
            points = [q for q in points for _ in range(2)]
        path("tt_ink", [on(u, v, side, 0.0004) for u, v in points], size, "ink")

    def lines(side, top, bottom):
        row = 0
        while top - row * 0.070 > bottom:
            u, v, stop = 0.12, top - row * 0.070, 0.90 if row % 4 != 3 else 0.52
            while u < stop:
                k = rng.randint(4, 9)
                ink([(u + i * 0.0095, v + rng.uniform(-0.008, 0.010)) for i in range(k)], side, 0.00036)
                u += k * 0.0095 + 0.022
            row += 1

    lines(-1, 0.88, 0.14)
    if drawing == "coast":  # white houses above a bay, a boat and the sun
        ink([(0.10, 0.56), (0.92, 0.56)], 1, 0.0003)
        ink([(0.70 + 0.050 * math.cos(t * 0.35), 0.78 + 0.062 * math.sin(t * 0.35)) for t in range(19)])
        for i, (u, v, a, b) in enumerate(((0.10, 0.30, 0.10, 0.16), (0.18, 0.38, 0.11, 0.18), (0.27, 0.30, 0.10, 0.15), (0.14, 0.52, 0.09, 0.15), (0.25, 0.50, 0.08, 0.20), (0.36, 0.34, 0.08, 0.11))):
            ink([(u, v), (u, v + b), (u + a, v + b), (u + a, v), (u, v)], 1, 0.0004), ink([(u + a * 0.4, v), (u + a * 0.4, v + b * 0.42), (u + a * 0.62, v + b * 0.42), (u + a * 0.62, v)], 1, 0.0003)
        ink([(0.60, 0.44), (0.64, 0.40), (0.76, 0.40), (0.80, 0.44), (0.60, 0.44)]), ink([(0.69, 0.44), (0.69, 0.60), (0.77, 0.47), (0.69, 0.47)])
        for v in (0.34, 0.26, 0.18):
            ink([(0.50 + i * 0.026, v + 0.012 * math.sin(i * 1.4)) for i in range(16)], 1, 0.0003)
    elif drawing == "dunes":
        for v, a, q in ((0.56, 0.08, 0.0), (0.46, 0.10, 1.3), (0.32, 0.11, 2.6)):
            ink([(0.10 + i * 0.0205, v + a * math.sin(i * 0.16 + q) * (0.5 + 0.5 * math.sin(i * 0.05 + q))) for i in range(41)])
        ink([(0.72 + 0.045 * math.cos(t * 0.35), 0.80 + 0.055 * math.sin(t * 0.35)) for t in range(19)]), lines(1, 0.20, 0.08)
    elif drawing == "trees":
        for u, v, a in ((0.20, 0.50, 0.30), (0.36, 0.46, 0.38), (0.55, 0.50, 0.28), (0.74, 0.48, 0.34)):
            ink([(u, v - 0.05), (u, v + a)], 1, 0.0004)
            for k in range(6):
                q = v + a * (0.05 + k * 0.155)
                s = 0.085 * (1 - k * 0.15)
                ink([(u - s, q), (u, q + 0.055), (u + s, q)], 1, 0.0004)
        ink([(0.10 + i * 0.041, 0.43 + 0.012 * math.sin(i)) for i in range(21)], 1, 0.0003), lines(1, 0.34, 0.12)
    else:
        lines(1, 0.88, 0.40)
    a, b = on(0.14, 0.17, 1, 0.0055), on(0.66, 0.10, 1, 0.0055)
    pencil(b, a, "pencil_b") if pencil_on else pen(a, b)
    ribbon = [on(0.02, 0.02, 1, 0.001), p(0.006, -d / 2 - 0.012, 0.004), p(0.012, -d / 2 - 0.030, 0.001)]
    path("tt_ribbon", ribbon, 0.0012, "ribbon_red")


# ---------------------------------------------------------------- tea, coffee, water, food

def teapot(x, y, turn, mat, r=0.060, knob="gold", over=False):
    """`over`: with a wire handle over the lid, as enamel pots have."""
    p = at(x, y, turn)
    lathe("tt_pot", p(0, 0), [(0.001, 0.001), (r * 0.62, 0), (r * 0.66, 0.004), (r * 0.90, r * 0.42), (r, r * 0.90), (r * 0.93, r * 1.32), (r * 0.66, r * 1.66), (r * 0.56, r * 1.72)], mat, 80)
    lathe("tt_lid", p(0, 0, r * 1.70), [(r * 0.60, 0), (r * 0.585, r * 0.07), (r * 0.36, r * 0.21), (r * 0.10, r * 0.28), (r * 0.07, r * 0.34)], mat, 72), ball("tt_knob", p(0, 0, r * 2.13), (r * 0.27, r * 0.27, r * 0.25), knob, 3)
    lathe("tt_line", p(0, 0, 0), [(r * 1.004, r * 0.86), (r * 1.005, r * 0.92)], knob, 80)
    sweep("tt_spout", [p(r * 0.80, 0, r * 0.62), p(r * 1.30, 0, r * 0.86), p(r * 1.62, 0, r * 1.36), p(r * 1.92, 0, r * 1.60)], (r * 0.27, r * 0.20, r * 0.135, r * 0.115), mat)
    if over:
        sweep("tt_handle", [p(-r * 0.62, 0, r * 1.62), p(-r * 0.80, 0, r * 2.35), p(0, 0, r * 2.95), p(r * 0.80, 0, r * 2.35), p(r * 0.62, 0, r * 1.62)], (0.0022,) * 5, "matte_dark"), tube("tt_grip", p(-r * 0.32, 0, r * 2.88), p(r * 0.32, 0, r * 2.88), 0.0062, "walnut")
    else:
        sweep("tt_handle", [p(-r * 0.84, 0, r * 1.42), p(-r * 1.42, 0, r * 1.52), p(-r * 1.62, 0, r * 1.02), p(-r * 1.32, 0, r * 0.56), p(-r * 0.90, 0, r * 0.48)], (r * 0.10, r * 0.105, r * 0.105, r * 0.095, r * 0.085), mat)


def cup(x, y, turn, mat, line, drink, saucer=True):
    p, z = at(x, y, turn), 0.004 if saucer else 0.0
    if saucer:
        lathe("tt_saucer", p(0, 0), [(0.001, 0.003), (0.035, 0.003), (0.068, 0.013), (0.067, 0.015), (0.034, 0.006), (0.001, 0.006)], mat, 72), lathe("tt_saucer_line", p(0, 0), [(0.0610, 0.0118), (0.0650, 0.0133)], line, 72)
    lathe("tt_cup", p(0, 0, z), [(0.001, 0.003), (0.020, 0.002), (0.022, 0.005), (0.036, 0.028), (0.0405, 0.056), (0.0390, 0.056), (0.0340, 0.028), (0.020, 0.008), (0.001, 0.007)], mat, 72)
    lathe("tt_drink", p(0, 0, z), [(0.001, 0.047), (0.0375, 0.047)], drink, 60), lathe("tt_cup_line", p(0, 0, z), [(0.0400, 0.0505), (0.0407, 0.0535)], line, 72)
    sweep("tt_ear", [p(0.036, 0, z + 0.046), p(0.058, 0, z + 0.047), p(0.060, 0, z + 0.026), p(0.034, 0, z + 0.021)], (0.0030, 0.0032, 0.0032, 0.0028), mat, 14)


def tea_glass(x, y, tall=0.075, fill="tea_amber", r=0.026):
    lathe("cup_glass", (x, y, TOP), [(0.001, 0.0005), (r * 0.74, 0.0005), (r * 0.78, 0.004), (r, tall), (r - 0.0013, tall), (r * 0.74, 0.008), (0.001, 0.007)], "glass", 60)
    lathe("tt_tea", (x, y, TOP), [(0.001, 0.0076), (r * 0.73, 0.0086), (r * 0.90, tall * 0.74), (0.001, tall * 0.74)], fill, 60)


def bottle(x, y, r=0.031, h=0.205, cap="tt_cap_blue"):
    lathe("cup_glass", (x, y, TOP), [(0.001, 0.0006), (r * 0.90, 0.0006), (r, 0.008), (r, h * 0.60), (r * 0.93, h * 0.70), (r * 0.52, h * 0.86), (r * 0.42, h * 0.89), (r * 0.42, h * 0.95), (r * 0.38, h * 0.95), (r * 0.38, h * 0.88), (r * 0.90, h * 0.69), (r * 0.95, h * 0.60), (r * 0.95, 0.010), (0.001, 0.008)], "glass", 72)
    lathe("cup_water", (x, y, TOP), [(0.001, 0.0086), (r * 0.94, 0.0105), (r * 0.94, h * 0.56), (0.001, h * 0.56)], "water", 60), lathe("tt_cap", (x, y, TOP), [(r * 0.49, h * 0.915), (r * 0.49, h), (r * 0.42, h * 1.008), (0.001, h * 1.008)], cap, 36)
    lathe("tt_label", (x, y, TOP), [(r * 1.006, h * 0.24), (r * 1.006, h * 0.45)], "sheet", 72), lathe("tt_label_line", (x, y, TOP), [(r * 1.011, h * 0.27), (r * 1.011, h * 0.29)], cap, 72), lathe("tt_label_line", (x, y, TOP), [(r * 1.011, h * 0.40), (r * 1.011, h * 0.42)], cap, 72)


def plate(x, y, r, mat, line=None):
    lathe("tt_plate", (x, y, TOP), [(0.001, 0.004), (r * 0.60, 0.004), (r * 0.94, 0.014), (r, 0.020), (r * 0.985, 0.022), (r * 0.58, 0.008), (0.001, 0.008)], mat, 84)
    if line:
        lathe("tt_plate_line", (x, y, TOP), [(r * 0.900, 0.0162), (r * 0.945, 0.0190)], line, 84)


def pastries(x, y, kind, seed=1):
    """kind: makroud (diamonds with honey), maamoul (round, ribbed), biscuits, bourek (rolls), cake (squares with an almond)."""
    rng = random.Random(seed)
    plain("tt_golden", (0.50, 0.255, 0.075), 0.42), plain("tt_honey", (0.36, 0.145, 0.028), 0.20, 0.0, Coat_Weight=0.7), plain("tt_pale", (0.66, 0.50, 0.29), 0.75), plain("tt_almond", (0.70, 0.52, 0.32), 0.6), plain("tt_choc", (0.050, 0.022, 0.010), 0.4)
    ring = [(0, 0.0, 0)] + [(k * math.tau / 6, 0.052, 0) for k in range(6)] + [(k * math.tau / 3 + 0.5, 0.027, 1) for k in range(3)]
    for a, r, up in ring:
        u, v, t = x + r * math.cos(a), y + r * math.sin(a), rng.uniform(-0.25, 0.25) + a
        if kind == "makroud":
            c, s, z = math.cos(t), math.sin(t), TOP + 0.009 + up * 0.0185
            q = [(0.027, 0), (0, 0.0155), (-0.027, 0), (0, -0.0155)]
            verts = [(u + a_ * c - b_ * s, v + a_ * s + b_ * c, z + h) for h in (0, 0.018) for a_, b_ in q]
            add("tt_makroud", verts, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "tt_honey", bevel=0.0022), ball("tt_sesame", (u, v, z + 0.0185), (0.010, 0.006, 0.003), "tt_almond", 2)
        elif kind == "maamoul":
            o = ball("tt_maamoul", (u, v, TOP + 0.020 + up * 0.021), (0.043, 0.043, 0.027), "tt_pale", 4)
            for w in o.data.vertices:
                k = 1 + 0.045 * math.cos(math.atan2(w.co.y, w.co.x) * 14) * min(1, math.hypot(w.co.x, w.co.y) / 0.012)
                w.co.x, w.co.y = w.co.x * k, w.co.y * k
        elif kind == "biscuits":
            lathe("tt_biscuit", (u, v, TOP + 0.009 + up * 0.012), [(0.001, 0), (0.024, 0), (0.0275, 0.004), (0.026, 0.009), (0.018, 0.0115), (0.001, 0.0120)], "tt_golden", 40)
            for _ in range(6):
                b, e = rng.random() * 6.28, rng.random() * 0.019
                ball("tt_chip", (u + e * math.cos(b), v + e * math.sin(b), TOP + 0.0205 + up * 0.012), (0.006, 0.005, 0.004), "tt_choc", 1)
        elif kind == "bourek":
            d = Vector((math.cos(t * 0.3 + 0.5), math.sin(t * 0.3 + 0.5), 0)) * 0.036
            c = Vector((x + (ring.index((a, r, up)) % 4 - 1.5) * 0.024 * (1 - 0.25 * up), y + (0.012 if ring.index((a, r, up)) >= 4 else -0.012) * (1 - up), TOP + 0.0195 + (0.021 if ring.index((a, r, up)) >= 6 else 0)))
            tube("tt_bourek", c - d, c + d, 0.0110, "tt_golden", sides=20), ball("tt_bourek_end", c - d, (0.021, 0.021, 0.021), "tt_golden", 2), ball("tt_bourek_end", c + d, (0.021, 0.021, 0.021), "tt_golden", 2)
        else:
            box("tt_cake", (u, v, TOP + 0.018 + up * 0.020), (0.034, 0.034, 0.019), "tt_golden", 0.003, (0, 0, t)), ball("tt_nut", (u, v, TOP + 0.0285 + up * 0.020), (0.015, 0.009, 0.004), "tt_almond", 2)


def fruit(x, y, bowl, inside, r=0.105, seed=2):
    """A bowl of oranges, apples and grapes."""
    rng = random.Random(seed)
    plain("tt_orange", (0.70, 0.22, 0.020), 0.42), plain("tt_apple", (0.42, 0.030, 0.020), 0.25), plain("tt_apple_green", (0.30, 0.42, 0.060), 0.28), plain("tt_grape", (0.110, 0.020, 0.060), 0.25)
    lathe("tt_bowl", (x, y, TOP), [(0.001, 0), (r * 0.45, 0), (r * 0.48, 0.006), (r * 0.80, 0.026), (r, 0.062), (r * 0.98, 0.063), (r * 0.76, 0.030), (r * 0.40, 0.012), (0.001, 0.011)], bowl, 84), lathe("tt_bowl_in", (x, y, TOP + 0.0006), [(r * 0.975, 0.062), (r * 0.755, 0.030), (r * 0.40, 0.012), (0.001, 0.011)], inside, 84)
    for a, d, up, m, s in ((0.4, 0.052, 0.052, "tt_orange", 0.072), (2.5, 0.054, 0.052, "tt_apple", 0.070), (4.6, 0.053, 0.052, "tt_orange", 0.071), (1.5, 0.012, 0.094, "tt_apple_green", 0.068)):
        ball("tt_fruit", (x + d * math.cos(a), y + d * math.sin(a), TOP + up), (s, s, s * 0.93), m, 4)
        if "apple" in m:
            tube("tt_stalk", (x + d * math.cos(a), y + d * math.sin(a), TOP + up + s * 0.42), (x + d * math.cos(a) + 0.004, y + d * math.sin(a), TOP + up + s * 0.42 + 0.014), 0.0012, "stem", sides=6)
    for i in range(26):
        t = i / 26
        ball("tt_grape", (x + 0.050 + 0.052 * t + rng.gauss(0, 0.007), y - 0.055 - 0.022 * t + rng.gauss(0, 0.008), TOP + 0.082 - 0.050 * t + rng.gauss(0, 0.005)), (0.0165, 0.0165, 0.0180), "tt_grape", 3)


def nuts(x, y, bowl="pottery", r=0.056, seed=6):
    rng = random.Random(seed)
    plain("tt_almond_skin", (0.30, 0.135, 0.050), 0.7), plain("tt_pistachio", (0.42, 0.36, 0.17), 0.7)
    lathe("tt_bowl", (x, y, TOP), [(0.001, 0), (r * 0.5, 0), (r * 0.80, 0.014), (r, 0.038), (r * 0.965, 0.0385), (r * 0.74, 0.017), (0.001, 0.010)], bowl, 72)
    for i in range(64):
        a, d = i * 2.4, r * 0.84 * math.sqrt(i / 64)
        o = ball("tt_nut", (x + d * math.cos(a), y + d * math.sin(a), TOP + 0.036 - 0.008 * (d / r) ** 2 + rng.uniform(-0.002, 0.003)), (0.0175, 0.0100, 0.0070), ("tt_almond_skin", "tt_almond_skin", "tt_pistachio")[i % 3], 2)
        o.rotation_euler = (rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), rng.random() * 3)


def jug(x, y, r=0.048, h=0.185, fill="tt_juice"):
    lathe("cup_glass", (x, y, TOP), [(0.001, 0.0006), (r * 0.82, 0.0006), (r * 0.88, 0.005), (r, h * 0.35), (r * 0.80, h * 0.78), (r * 0.90, h), (r * 0.865, h), (r * 0.765, h * 0.78), (r * 0.955, h * 0.35), (r * 0.82, 0.011), (0.001, 0.010)], "glass", 72)
    lathe("tt_juice", (x, y, TOP), [(0.001, 0.0106), (r * 0.81, 0.0118), (r * 0.945, h * 0.35), (r * 0.80, h * 0.66), (0.001, h * 0.66)], fill, 72)
    sweep("cup_glass", [(x - r * 0.80, y, TOP + h * 0.86), (x - r * 1.45, y, TOP + h * 0.84), (x - r * 1.60, y, TOP + h * 0.54), (x - r * 0.96, y, TOP + h * 0.32)], (0.0050, 0.0052, 0.0052, 0.0046), "glass", 16)


# ---------------------------------------------------------------- flowers and plants

def rose(verts, faces, c, axis, size, rng):
    side = axis.orthogonal().normalized()
    up = axis.cross(side)
    for ring, (count, r0, tall, curl) in enumerate(((3, 0.14, 0.92, -0.10), (4, 0.26, 0.98, 0.06), (5, 0.38, 0.94, 0.34), (6, 0.48, 0.78, 0.80))):
        for k in range(count):
            mid, half, n, m, first = k * math.tau / count + ring * 0.7 + rng.uniform(-0.15, 0.15), 2.5 / count, 6, 5, len(verts)
            for j in range(m + 1):
                v = j / m
                for i in range(n + 1):
                    q = 2 * i / n - 1
                    a, r = mid + q * half * (0.55 + 0.45 * math.sin(math.pi * min(1, 0.25 + 0.6 * v))), r0 * (0.35 + 0.65 * math.sin(math.pi / 2 * min(1, v * 1.25))) + curl * 0.42 * v ** 3
                    h = tall * v * (1 - 0.10 * q * q * v) - 0.16 * curl * v ** 4
                    verts.append(c + ((side * math.cos(a) + up * math.sin(a)) * r + axis * h) * size)
            for j in range(m):
                for i in range(n):
                    p = first + j * (n + 1) + i
                    faces.append((p, p + 1, p + n + 2, p + n + 1))


def roses(x, y, vase, petals, tall=0.13, seed=5, count=7):
    """A small bunch in a vase."""
    rng = random.Random(seed)
    lathe("tt_vase", (x, y, TOP), [(0.001, 0), (0.026, 0), (0.030, 0.004), (0.043, tall * 0.34), (0.036, tall * 0.68), (0.020, tall * 0.88), (0.026, tall), (0.0235, tall), (0.017, tall * 0.88), (0.001, tall * 0.7)], vase, 84)
    verts, faces, stalks = [], [], []
    for i in range(count):
        a, lean = i * 2.4 + 0.3, 0.02 + 0.038 * math.sqrt(i / count) + rng.uniform(-0.004, 0.004)
        root, head = Vector((x, y, TOP + tall * 0.86)), Vector((x + 1.45 * lean * math.cos(a), y + 1.45 * lean * math.sin(a), TOP + tall + 0.105 - lean * 0.9 + rng.uniform(-0.008, 0.012)))
        axis = (Vector((math.cos(a) * lean * 9, math.sin(a) * lean * 9, 1)) + Vector((0, -0.18, 0))).normalized()
        path("tt_stalk", [root, root.lerp(head, 0.55) + Vector((0, 0, 0.012)), head], 0.0017, "leaf_soft")
        rose(verts, faces, head, axis, 0.034 + rng.uniform(-0.003, 0.004), rng)
        for k in range(3):
            b = a + rng.uniform(-1.4, 1.4)
            stalks.append((root.lerp(head, rng.uniform(0.30, 0.80)), (math.cos(b), math.sin(b), 0.45), 0.055, 0.026, 0.8))
    add("tt_roses", verts, faces, petals, smooth=True), desk_items.leaves("tt_rose_leaf", "leaf_soft", stalks)


def pinecone(x, y, r, turn, seed=1):
    rng, verts, faces, n = random.Random(seed), [], [], 96
    plain("tt_cone", (0.150, 0.075, 0.034), 0.85)
    rot = Matrix.Rotation(turn, 3, "Z") @ Matrix.Rotation(math.radians(78), 3, "Y")
    c = Vector((x, y, TOP + r * 0.92))
    for i in range(n):
        t, a = i / (n - 1), i * 2.39996
        wide, h = r * (math.sin(math.pi * (0.10 + 0.86 * t)) ** 0.75), (t - 0.5) * r * 2.5
        o, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        k, w, first = r * 0.30, r * 0.25 * rng.uniform(0.9, 1.1), len(verts)
        base = o * wide * 0.50 + Vector((0, 0, h))
        for p in (base - s * w * 0.4, base + s * w * 0.4, o * wide * 0.86 + s * w + Vector((0, 0, h + k * 0.35)), o * wide + Vector((0, 0, h + k * 0.62)), o * wide * 0.86 - s * w + Vector((0, 0, h + k * 0.35))):
            verts.append(c + rot @ p)
        faces.append(tuple(range(first, first + 5)))
    add("tt_cone", verts, faces, "tt_cone", thick=r * 0.05), ball("tt_cone_core", c, (r * 0.9, r * 0.9, r * 0.9), "tt_cone", 3)


# ---------------------------------------------------------------- small belongings

def phone(x, y, turn, back=False):
    p = at(x, y, turn)
    plain("tt_phone_glass", (0.006, 0.007, 0.009), 0.04, 0.0, Coat_Weight=1.0), plain("tt_phone", (0.10, 0.11, 0.12), 0.3, 0.7)
    box("tt_phone", p(0, 0, 0.0040), (0.074, 0.154, 0.0078), "tt_phone", 0.0034, (0, 0, turn)), box("tt_phone_glass", p(0, 0, 0.0080), (0.070, 0.150, 0.0006), "tt_phone_glass", 0.0003, (0, 0, turn))


def keycard(x, y, turn, color):
    p = at(x, y, turn)
    box("tt_sleeve", p(0, 0, 0.0007), (0.098, 0.066, 0.0012), "sheet", 0.0002, (0, 0, turn)), box("tt_card", p(0.020, 0.004, 0.0018), (0.0856, 0.054, 0.0009), color, 0.0003, (0, 0, turn)), box("tt_card_line", p(0.020, 0.013, 0.0024), (0.0856, 0.0045, 0.0002), "gold", 0, (0, 0, turn))


def white_cap(x, y, z=None):
    """A knitted prayer cap."""
    p = at(x, y, 0, z)
    plain("tt_knit", (0.80, 0.78, 0.72), 0.95)
    lathe("tt_cap", p(0, 0), [(0.076, 0.000), (0.081, 0.004), (0.0826, 0.018), (0.080, 0.036), (0.072, 0.053), (0.056, 0.066), (0.034, 0.074), (0.001, 0.077)], "tt_knit", 96)
    for h, r, n in ((0.012, 0.0835, 26), (0.030, 0.0832, 26)):
        path("tt_stitch", [p((r + 0.0006) * math.cos(i * math.pi / n), (r + 0.0006) * math.sin(i * math.pi / n), h + (0.006 if i % 2 else -0.006)) for i in range(2 * n)], 0.0011, "tt_knit", closed=True)
    for r, h in ((0.0820, 0.003), (0.0795, 0.040), (0.0700, 0.0565), (0.0540, 0.0680), (0.0340, 0.0750), (0.0160, 0.0772)):
        path("tt_stitch", [p(r * math.cos(i * math.tau / 40), r * math.sin(i * math.tau / 40), h) for i in range(40)], 0.0012, "tt_knit", closed=True)


def folded(x, y, turn, mat, w=0.30, d=0.20, layers=4, thick=0.013):
    for i in range(layers):
        box("tt_folded", (x + 0.004 * (-1) ** i, y + 0.002 * i, TOP + thick * (i + 0.5)), (w - 0.005 * i, d - 0.004 * i, thick * 0.97), mat, thick * 0.42, (0, 0, turn + 0.012 * (-1) ** i))


def attar(x, y, turn, fill, tall=0.062, stopper="gold"):
    """A small cut bottle of perfume oil."""
    p, r = at(x, y, turn), tall * 0.30
    lathe("cup_glass", p(0, 0), [(0.001, 0.0005), (r, 0.0005), (r * 1.10, tall * 0.10), (r * 1.10, tall * 0.55), (r * 0.42, tall * 0.70), (r * 0.42, tall * 0.76)], "glass", 8, False)
    lathe("tt_attar", p(0, 0), [(0.001, 0.003), (r * 0.94, 0.003), (r * 0.98, tall * 0.42), (0.001, tall * 0.42)], fill, 8, False), lathe("tt_stopper", p(0, 0, tall * 0.76), [(r * 0.50, 0), (r * 0.50, tall * 0.05), (r * 0.20, tall * 0.08), (r * 0.36, tall * 0.17), (r * 0.20, tall * 0.27), (0.001, tall * 0.29)], stopper, 24)


def gift(x, y, turn, mat, ribbon="gold", w=0.105, d=0.080, h=0.052):
    p, r = at(x, y, turn), (0, 0, turn)
    box("tt_gift", p(0, 0, h * 0.42), (w, d, h * 0.84), mat, 0.0015, r), box("tt_gift_lid", p(0, 0, h * 0.86), (w + 0.004, d + 0.004, h * 0.28), mat, 0.0015, r)
    box("tt_band", p(0, 0, h * 0.505), (0.010, d + 0.0050, h * 1.005), ribbon, 0.0004, r), box("tt_band", p(0, 0, h * 0.505), (w + 0.0050, 0.010, h * 1.005), ribbon, 0.0004, r)
    for q in (-1, 1):
        path("tt_bow", [p(0, 0, h * 1.01), p(q * 0.012, 0.008, h * 1.01 + 0.016), p(q * 0.026, 0.004, h * 1.01 + 0.010), p(q * 0.014, -0.006, h * 1.01 + 0.003), p(0, 0, h * 1.01 + 0.001)], 0.0022, ribbon)


def candle(x, y, r=0.034, h=0.072, energy=0.9):
    lathe("candle_cup", (x, y, TOP), [(0.001, 0.0005), (r * 0.94, 0.0005), (r, 0.004), (r, h), (r - 0.0016, h), (r - 0.0016, 0.007), (0.001, 0.006)], "candle_glass", 72), lathe("tt_wax", (x, y, TOP), [(0.001, 0.007), (r - 0.002, 0.007), (r - 0.002, h * 0.52), (0.001, h * 0.50)], "wax", 60)
    tube("tt_wick", (x, y, TOP + h * 0.50), (x, y, TOP + h * 0.50 + 0.008), 0.0008, "ink", sides=6)
    glow("tt_flame", (1.0, 0.56, 0.20), 9.0)
    lathe("lamp_flame", (x, y, TOP + h * 0.50 + 0.005), [(0.0004, 0), (0.0036, 0.004), (0.0042, 0.008), (0.0030, 0.015), (0.0012, 0.022), (0.0002, 0.027)], "tt_flame", 20).visible_shadow = False
    candle_light((x, y, TOP + h * 0.50 + 0.020), energy)


def binoculars(bx, by):
    """Standing on their large lenses, the strap thrown around."""
    plain("rubber", (0.014, 0.014, 0.015), 0.55), plain("lens_blue", (0.010, 0.020, 0.035), 0.03, 0.2)
    for q in (-1, 1):
        lathe("glass_barrel", (bx + q * 0.034, by, TOP), [(0.001, 0.002), (0.031, 0.002), (0.0325, 0.006), (0.0325, 0.040), (0.029, 0.052), (0.023, 0.100), (0.0205, 0.108), (0.0205, 0.128), (0.0225, 0.131), (0.0225, 0.147), (0.019, 0.150), (0.016, 0.148)], "rubber", 64)
        lathe("glass_eye", (bx + q * 0.034, by, TOP), [(0.001, 0.1465), (0.0162, 0.1465)], "lens_blue", 48)
        lathe("glass_ring", (bx + q * 0.034, by, TOP), [(0.0214, 0.112), (0.0214, 0.117)], "brushed_brass", 48)
    box("glass_bridge", (bx, by, TOP + 0.078), (0.050, 0.018, 0.050), "rubber", 0.006), tube("glass_wheel", (bx, by - 0.010, TOP + 0.112), (bx, by - 0.010, TOP + 0.130), 0.0085, "rubber")
    path("glass_strap", [(bx - 0.055, by + 0.01, TOP + 0.10), (bx - 0.12, by - 0.03, TOP + 0.02), (bx - 0.10, by - 0.11, TOP + 0.004), (bx + 0.03, by - 0.13, TOP + 0.004), (bx + 0.13, by - 0.08, TOP + 0.004), (bx + 0.11, by + 0.01, TOP + 0.03), (bx + 0.055, by + 0.01, TOP + 0.10)], 0.0036, "rubber")


def thermos(x, y, mat, h=0.245):
    lathe("tt_thermos", (x, y, TOP), [(0.001, 0), (0.036, 0), (0.038, 0.004), (0.038, h * 0.66), (0.034, h * 0.72), (0.034, h * 0.74)], mat, 72), lathe("tt_thermos_cup", (x, y, TOP), [(0.0365, h * 0.74), (0.0365, h * 0.96), (0.033, h), (0.001, h)], "aluminium", 72), lathe("tt_thermos_ring", (x, y, TOP), [(0.0386, 0.012), (0.0386, 0.020)], "aluminium", 72)


def flashlight(x, y, turn, mat="matte_dark"):
    p = at(x, y, turn)
    tube("tt_torch", p(-0.075, 0, 0.0165), p(0.045, 0, 0.0165), 0.0130, mat), tube("tt_torch_head", p(0.045, 0, 0.0165), p(0.066, 0, 0.0190), 0.0135, mat, 0.0205, 36), tube("tt_torch_head", p(0.066, 0, 0.0205), p(0.088, 0, 0.0205), 0.0205, mat, sides=36), tube("tt_torch_lens", p(0.088, 0, 0.0205), p(0.0885, 0, 0.0205), 0.0180, "aluminium", sides=36)
    for i in range(7):
        tube("tt_torch_ring", p(-0.060 + i * 0.012, 0, 0.0165), p(-0.057 + i * 0.012, 0, 0.0165), 0.0138, mat)
    box("tt_torch_key", p(0.026, 0, 0.0300), (0.014, 0.008, 0.004), "robot_orange", 0.001, (0, 0, turn))


def walkie(x, y, turn):
    p, r = at(x, y, turn), (0, 0, turn)
    plain("tt_radio", (0.030, 0.034, 0.032), 0.55)
    box("tt_radio", p(0, 0, 0.0175), (0.058, 0.120, 0.034), "tt_radio", 0.007, r), box("tt_radio_lcd", p(0, 0.030, 0.0350), (0.036, 0.020, 0.0010), "lcd", 0.0006, r), tube("tt_radio_mast", p(-0.018, 0.058, 0.0175), p(-0.018, 0.205, 0.0195), 0.0062, "tt_radio", 0.0045, 20), tube("tt_radio_knob", p(0.016, 0.058, 0.0175), p(0.016, 0.076, 0.0175), 0.0072, "matte_dark", sides=24)
    for i in range(6):
        box("tt_radio_slot", p(0, 0.006 - i * 0.0068, 0.0348), (0.036, 0.0024, 0.0012), "black", 0.0003, r)
    box("tt_radio_key", p(0, -0.046, 0.0350), (0.030, 0.012, 0.0020), "robot_orange", 0.0008, r)


def yarn(x, y, r, mat, seed=1):
    rng, c = random.Random(seed), Vector((x, y, TOP + r * 0.98))
    ball("tt_yarn", c, (2 * r * 0.97,) * 3, mat, 4)
    for k in range(26):
        n = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
        a = n.orthogonal().normalized()
        b, off = n.cross(a), rng.uniform(-0.55, 0.55) * r
        q = math.sqrt(max(r * r - off * off, 0))
        path("tt_yarn_line", [c + n * off + (a * math.cos(i * math.tau / 22) + b * math.sin(i * math.tau / 22)) * q for i in range(22)], 0.0017, mat, closed=True)


def film_camera(x, y, turn):
    p, r = at(x, y, turn), (0, 0, turn)
    plain("tt_leatherette", (0.022, 0.021, 0.020), 0.75), plain("tt_lens", (0.012, 0.016, 0.030), 0.03, 0.0, Coat_Weight=1.0)
    box("tt_cam", p(0, 0, 0.033), (0.134, 0.034, 0.048), "tt_leatherette", 0.005, r), box("tt_cam_top", p(0, 0, 0.0645), (0.134, 0.034, 0.016), "aluminium", 0.004, r), box("tt_cam_foot", p(0, 0, 0.0050), (0.134, 0.034, 0.010), "aluminium", 0.003, r), box("tt_cam_finder", p(0, 0, 0.0780), (0.040, 0.030, 0.016), "aluminium", 0.005, r)
    for a, b, q, m in ((-0.016, -0.026, 0.0290, "aluminium"), (-0.026, -0.044, 0.0260, "matte_dark"), (-0.044, -0.050, 0.0275, "aluminium"), (-0.050, -0.0505, 0.0205, "tt_lens")):
        tube("tt_cam_lens", p(0, a, 0.036), p(0, b, 0.036), q, m, sides=60)
    for u, q, h in ((-0.048, 0.0105, 0.010), (0.046, 0.0090, 0.008), (0.026, 0.0050, 0.007)):
        tube("tt_cam_dial", p(u, 0, 0.0725), p(u, 0, 0.0725 + h), q, "aluminium", sides=36)
    path("tt_cam_strap", [p(-0.067, 0, 0.062), p(-0.100, -0.010, 0.030), p(-0.115, -0.050, 0.003), p(-0.040, -0.092, 0.003), p(0.060, -0.085, 0.003), p(0.118, -0.045, 0.003), p(0.098, 0, 0.030), p(0.067, 0, 0.062)], 0.0030, "leather_brown")


def straw_hat(x, y, r=0.165):
    plain("tt_straw", (0.52, 0.375, 0.185), 0.85), plain("tt_straw_dark", (0.40, 0.27, 0.12), 0.9)
    rows = [(r * (0.52 + 0.48 * i / 26), 0.006 + 0.014 * (i / 26 - 0.35) ** 2 + 0.0012 * (i % 2)) for i in range(27)][::-1]
    crown = [(r * 0.52 * (1 - 0.10 * i / 22), 0.008 + i * 0.0042 + 0.0) for i in range(22)]
    top = [(r * 0.455 * math.cos(i * math.pi / 2 / 12) ** 0.75 if i < 12 else 0.001, 0.100 + 0.014 * math.sin(i * math.pi / 2 / 12)) for i in range(13)]
    lathe("tt_hat", (x, y, TOP), [(q + 0.0008 * (i % 2), h) for i, (q, h) in enumerate(rows + crown + top)], "tt_straw", 120), lathe("tt_hat_band", (x, y, TOP), [(r * 0.530, 0.012), (r * 0.520, 0.034)], "leather_navy", 120)


def moka_pot(x, y, turn):
    p = at(x, y, turn)
    lathe("tt_moka", p(0, 0), [(0.001, 0), (0.044, 0), (0.045, 0.004), (0.036, 0.058), (0.038, 0.062)], "aluminium", 8, False), lathe("tt_moka_ring", p(0, 0), [(0.0385, 0.061), (0.0400, 0.064), (0.0400, 0.072), (0.0385, 0.075)], "aluminium", 60)
    lathe("tt_moka_top", p(0, 0), [(0.034, 0.074), (0.031, 0.082), (0.043, 0.142), (0.0415, 0.143)], "aluminium", 8, False), lathe("tt_moka_lid", p(0, 0), [(0.0435, 0.142), (0.030, 0.150), (0.007, 0.156), (0.006, 0.158)], "aluminium", 8, False), lathe("tt_moka_knob", p(0, 0, 0.157), [(0.005, 0), (0.009, 0.006), (0.0075, 0.015), (0.001, 0.017)], "matte_dark", 24)
    sweep("tt_moka_grip", [p(-0.040, 0, 0.134), p(-0.074, 0, 0.138), p(-0.082, 0, 0.112), p(-0.078, 0, 0.074)], (0.0060, 0.0072, 0.0072, 0.0060), "matte_dark", 16)
    add("tt_moka_spout", [p(0.040, -0.012, 0.142), p(0.040, 0.012, 0.142), p(0.060, 0, 0.143), p(0.034, 0, 0.112)], [(0, 3, 2), (1, 2, 3)], "aluminium", thick=0.0012)


def paint_box(x, y, turn):
    p, r = at(x, y, turn), (0, 0, turn)
    box("tt_tin", p(0, 0, 0.005), (0.176, 0.066, 0.010), "matte_dark", 0.002, r), box("tt_tin_lid", p(0, 0.066, 0.004), (0.176, 0.064, 0.007), "matte_cream", 0.002, r)
    for i, c in enumerate(((0.62, 0.44, 0.03), (0.60, 0.16, 0.02), (0.46, 0.02, 0.03), (0.30, 0.03, 0.16), (0.03, 0.07, 0.36), (0.02, 0.22, 0.42), (0.02, 0.25, 0.20), (0.10, 0.24, 0.03), (0.28, 0.13, 0.04), (0.06, 0.05, 0.05), (0.50, 0.32, 0.14), (0.66, 0.64, 0.60))):
        box("tt_pan", p(-0.068 + (i % 6) * 0.0272, -0.014 + (i // 6) * 0.028, 0.0098), (0.022, 0.023, 0.0030), plain(f"tt_paint{i}", c, 0.5), 0.0008, r)
    for u, c in ((-0.045, 5), (0.012, 1), (0.050, 7)):  # mixed colours in the lid
        add("tt_wash", [p(u + (0.017 + 0.003 * math.sin(k * 2.1)) * math.cos(k * math.tau / 18), 0.068 + 0.013 * math.sin(k * math.tau / 18), 0.0077) for k in range(18)], [tuple(range(18))], f"tt_paint{c}")


def brushes(x, y, fill="tt_paint5"):
    lathe("cup_glass", (x, y, TOP), [(0.001, 0.0005), (0.029, 0.0005), (0.031, 0.005), (0.031, 0.080), (0.0295, 0.080), (0.0295, 0.008), (0.001, 0.007)], "glass", 60), lathe("cup_water", (x, y, TOP), [(0.001, 0.0076), (0.029, 0.0086), (0.029, 0.045), (0.001, 0.045)], "water", 60)
    for a, m in ((0.4, "robot_orange"), (2.0, "matte_dark"), (3.4, "leather_red"), (5.0, "matte_cream")):
        lo, hi = Vector((x - 0.016 * math.cos(a), y - 0.016 * math.sin(a), TOP + 0.012)), Vector((x + 0.040 * math.cos(a), y + 0.030 * math.sin(a), TOP + 0.185))
        u = (hi - lo).normalized()
        tube("tt_brush", lo, hi, 0.0022, m, 0.0030, 14), tube("tt_brush_metal", hi, hi + u * 0.014, 0.0030, "aluminium", 0.0034, 14), tube("tt_brush_hair", hi + u * 0.014, hi + u * 0.036, 0.0036, "leather_brown", 0.0006, 14)


def canteen(x, y, turn):
    p = at(x, y, turn)
    lathe("tt_canteen", p(0, 0), [(0.001, 0), (0.064, 0.002), (0.080, 0.018), (0.080, 0.028), (0.064, 0.044), (0.001, 0.047)], "cloth_olive", 84), lathe("tt_canteen_ring", p(0, 0), [(0.0808, 0.0195), (0.0808, 0.0265)], "leather_brown", 84)
    tube("tt_canteen_neck", p(0.078, 0, 0.023), p(0.100, 0, 0.023), 0.0110, "aluminium", sides=36), tube("tt_canteen_cap", p(0.100, 0, 0.023), p(0.120, 0, 0.023), 0.0140, "matte_dark", sides=36)
    path("tt_canteen_strap", [p(0.0, 0.080, 0.022), p(0.050, 0.118, 0.006), p(0.120, 0.105, 0.003), p(0.165, 0.030, 0.003), p(0.140, -0.060, 0.003), p(0.060, -0.110, 0.005), p(0, -0.080, 0.022)], 0.0034, "leather_brown")


def rolled_map(x, y, turn, long=0.34, r=0.017):
    p = at(x, y, turn)
    tube("tt_roll", p(-long / 2, 0, r), p(long / 2, 0, r), r, "parchment", sides=40)
    for q in (-1, 1):
        path("tt_roll_edge", [p(q * long / 2, r * (1 - k / 44) * math.cos(k * 0.5), r + r * (1 - k / 44) * math.sin(k * 0.5)) for k in range(40)], 0.0006, "leather_brown")
    tube("tt_roll_band", p(-0.008, 0, r), p(0.008, 0, r), r * 1.05, "ribbon_red", sides=40)


def rope(x, y, r=0.052, turns=5):
    plain("rope", (0.46, 0.36, 0.22), 0.95)
    path("tt_rope", [(x + (r + 0.006 * math.sin(k * 0.37)) * math.cos(k * 0.35), y + (r + 0.006 * math.cos(k * 0.29)) * math.sin(k * 0.35), TOP + 0.005 + 0.0052 * (k // 18)) for k in range(18 * turns)] + [(x + r * 1.6, y - r * 0.9, TOP + 0.005), (x + r * 2.4, y - r * 0.7, TOP + 0.005)], 0.0050, "rope")


def desert_rose(x, y, r=0.048, seed=3):
    """The sand rose of the Sahara: plates of gypsum grown through each other."""
    rng = random.Random(seed)
    plain("tt_gypsum", (0.52, 0.355, 0.215), 0.85)
    for i in range(34):
        a, up = i * 2.4, rng.random()
        o = lathe("tt_rose_plate", (x + r * 0.62 * math.sqrt(i / 34) * math.cos(a), y + r * 0.62 * math.sqrt(i / 34) * math.sin(a), TOP + r * (0.34 + 0.40 * (1 - i / 34))), [(0.001, -0.0022), (0.55 * r, -0.0022), (0.66 * r * rng.uniform(0.8, 1.1), 0), (0.55 * r, 0.0022), (0.001, 0.0022)], "tt_gypsum", 18)
        o.rotation_euler = (rng.uniform(0.7, 1.57), rng.uniform(-0.5, 0.5), a)


def solder_reel(x, y, wire="steel", r=0.031):
    for a, b, q, m in ((0, 0.003, r, "matte_dark"), (0.003, 0.036, r * 0.80, wire), (0.036, 0.039, r, "matte_dark"), (0.039, 0.0394, r * 0.34, "black")):
        tube("tt_reel", (x, y, TOP + a), (x, y, TOP + b), q, m, sides=60)
    path("tt_reel_end", [(x + r * 0.8, y, TOP + 0.030), (x + r * 1.5, y - 0.018, TOP + 0.016), (x + r * 1.9, y - 0.050, TOP + 0.003), (x + r * 2.6, y - 0.060, TOP + 0.002)], 0.0008, wire)


def parts(x, y, seed=3, count=14):
    """Loose resistors, capacitors and lights, as they gather on a bench."""
    rng = random.Random(seed)
    plain("tt_resistor", (0.52, 0.39, 0.22), 0.5), plain("tt_led", (0.50, 0.030, 0.020), 0.15), plain("tt_led_green", (0.040, 0.34, 0.070), 0.15), plain("tt_disc", (0.56, 0.24, 0.035), 0.5)
    for i in range(count):
        t = rng.random() * 6.28
        p = at(x + rng.gauss(0, 0.034), y + rng.gauss(0, 0.024), t)
        kind = i % 4
        if kind < 2:
            tube("tt_part", p(-0.0034, 0, 0.0040), p(0.0034, 0, 0.0040), 0.0016, "tt_resistor", sides=14)
            for k, m in ((-0.0020, "wire_red"), (-0.0006, "leather_brown"), (0.0018, "gold")):
                tube("tt_part_band", p(k, 0, 0.0040), p(k + 0.0006, 0, 0.0040), 0.00168, m, sides=14)
            path("tt_part_leg", [p(-0.020, 0.001, 0.0026), p(0, 0, 0.0040), p(0.020, -0.001, 0.0026)], 0.00028, "aluminium")
        elif kind == 2:
            m = "tt_led" if i % 8 < 4 else "tt_led_green"
            tube("tt_part", p(-0.003, 0, 0.0046), p(0.003, 0, 0.0046), 0.0025, m, sides=18), ball("tt_part", p(0.003, 0, 0.0046), (0.0050,) * 3, m, 2)
            for q in (-1, 1):
                path("tt_part_leg", [p(-0.003, q * 0.0012, 0.0046), p(-0.014, q * 0.0014, 0.0030), p(-0.026, q * 0.0018, 0.0024)], 0.00028, "aluminium")
        else:
            tube("tt_part", p(0, 0, 0.0040), p(0.0105, 0, 0.0040), 0.0032, "wire_blue", sides=20), tube("tt_part_top", p(0.0105, 0, 0.0040), p(0.0107, 0, 0.0040), 0.0028, "aluminium", sides=20)


def tweezers(x, y, turn):
    p = at(x, y, turn)
    for q in (-1, 1):
        sweep("tt_tweezers", [p(-0.060, 0, 0.0040), p(-0.020, q * 0.0052, 0.0040), p(0.030, q * 0.0042, 0.0040), p(0.062, q * 0.0008, 0.0040)], (0.0026, 0.0024, 0.0018, 0.0006), "aluminium", 10)


SHAPES = {"large": 1024 / 409, "wide": 768 / 320, "small": 624 / 400}  # as the approved texts are printed


def quote(kind, x, y, w, wood="walnut", z=None, edge=0.010, margin=0.010):
    """A frame that stands on the table and looks at us, or hangs on the wall at height `z`. The live program writes the text."""
    plain(f"note_{kind}", (0.76, 0.72, 0.62), 0.75), plain("tt_mat", (0.70, 0.65, 0.54), 0.85)
    h, hung = w / SHAPES[kind], z is not None
    lean, turn = (0, 0) if hung else (0.20, 0.7 * math.atan2(0.1 - x, 1.5 + y))
    rot, up, out = Matrix.Rotation(turn, 3, "Z"), Vector((0, math.sin(lean), math.cos(lean))), Vector((0, -math.cos(lean), math.sin(lean)))
    all_h = h + 2 * (edge + margin)
    base = Vector((x, y, z - all_h / 2 if hung else TOP + 0.0015))
    p = lambda a, b, c: base + rot @ (Vector((a, 0, 0)) + up * b + out * c)

    def slab(name, a0, a1, b0, b1, c0, c1, mat, bevel=0.0):
        add(name, [p(a, b, c) for a in (a0, a1) for b in (b0, b1) for c in (c0, c1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat, bevel=bevel)

    a, i = w / 2 + margin + edge, edge
    for a0, a1, b0, b1 in ((-a, a, 0, i), (-a, a, all_h - i, all_h), (-a, -a + i, i, all_h - i), (a - i, a, i, all_h - i)):
        slab("tt_frame", a0, a1, b0, b1, -0.006, 0.008, wood, 0.0016)
    slab("tt_frame_mat", -a + i, a - i, i, all_h - i, -0.004, 0.0020, "tt_mat")
    b = i + margin
    add("tt_note", [p(u * w / 2, b + v * h, 0.0024) for u, v in ((-1, 0), (1, 0), (1, 1), (-1, 1))], [(0, 1, 2, 3)], f"note_{kind}", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    if not hung:
        foot = base + rot @ Vector((0, 0.030 + all_h * 0.42, 0))
        foot.z = TOP + 0.003
        tube("tt_frame_leg", p(0, all_h * 0.72, -0.006), foot, 0.0040, wood, sides=12)


def piece(p, name, u0, u1, h0, h1, o0, o1, mat, bevel=0.0):
    """A block in the own directions of a radio: right, up, toward us."""
    return add(name, [p(u, h, o) for u in (u0, u1) for h in (h0, h1) for o in (o0, o1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat, bevel=bevel)


def button_row(p, half, row, tall, o, mat, sign):
    """Back, play, next, quieter, louder. player.py knows the same places, so that they can be pressed."""
    step = 2 * half / 5
    for i in range(5):
        c, s = -half + (i + 0.5) * step, tall * 0.20
        piece(p, "tt_button", c - step * 0.41, c + step * 0.41, row - tall / 2, row + tall / 2, o - 0.004, o, mat, 0.0016)
        shapes = {0: [[(-1.5, -1), (-1.0, -1), (-1.0, 1), (-1.5, 1)], [(1.2, -1.1), (1.2, 1.1), (-0.8, 0)]], 1: [[(-1.7, -1.1), (0.1, 0), (-1.7, 1.1)], [(0.5, -1), (0.95, -1), (0.95, 1), (0.5, 1)], [(1.35, -1), (1.8, -1), (1.8, 1), (1.35, 1)]],
                  2: [[(1.0, -1), (1.5, -1), (1.5, 1), (1.0, 1)], [(-1.2, 1.1), (-1.2, -1.1), (0.8, 0)]], 3: [[(-1.1, -0.24), (1.1, -0.24), (1.1, 0.24), (-1.1, 0.24)]],
                  4: [[(-1.1, -0.24), (1.1, -0.24), (1.1, 0.24), (-1.1, 0.24)], [(-0.24, 0.24), (0.24, 0.24), (0.24, 1.1), (-0.24, 1.1)], [(-0.24, -1.1), (0.24, -1.1), (0.24, -0.24), (-0.24, -0.24)]]}[i]
        for q in shapes:
            add("tt_button_sign", [p(c + a * s, row + b * s, o + 0.0003) for a, b in q], [tuple(range(len(q)))], sign)


def screen(p, u0, u1, low, o):
    plain("live_screen", (0.010, 0.012, 0.015), 0.12, 0.0, Coat_Weight=0.6)
    h = low + (u1 - u0) * 9 / 16
    add("tt_live", [p(u0, low, o), p(u1, low, o), p(u1, h, o), p(u0, h, o)], [(0, 1, 2, 3)], "live_screen", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    return h


def quran_player(place):
    """A radio, or in Makkah and Madinah a television, that plays the Quran. The live program writes on its screen."""
    kind, _, _, _, _, colors_ = player.PLAYERS[place]
    p = player.frame(place)
    plain("tt_radio_teal", (0.045, 0.200, 0.190), 0.35, 0.0, Coat_Weight=0.4), plain("tt_radio_orange", (0.52, 0.17, 0.030), 0.34, 0.0, Coat_Weight=0.4), plain("tt_radio_sand", (0.42, 0.33, 0.19), 0.55), plain("tt_radio_green", (0.030, 0.120, 0.085), 0.35, 0.0, Coat_Weight=0.4), plain("tt_tv", (0.018, 0.019, 0.021), 0.30, 0.2), plain("case_grey", (0.52, 0.52, 0.49), 0.42), plain("tt_radio_olive", (0.115, 0.125, 0.045), 0.36, 0.0, Coat_Weight=0.4)
    if kind == "tv":
        t, h = player.TV, player.TV["bottom"] + player.TV["w"] * 9 / 16
        w = t["w"] / 2
        piece(p, "tt_tv", -w - 0.007, w + 0.007, t["bottom"] - 0.008, h + 0.007, -0.012, 0.0120, "tt_tv", 0.0035), screen(p, -w, w, t["bottom"], 0.0124)
        piece(p, "tt_tv_bar", -0.166, 0.166, t["bar"] - 0.024, t["bar"] + 0.022, -0.016, 0.0165, "tt_tv", 0.006), button_row(p, 0.150, t["bar"], t["tall"], 0.0200, "case_grey", "ink")
        piece(p, "tt_tv_neck", -0.030, 0.030, 0.004, 0.110, -0.026, -0.012, "tt_tv", 0.003), piece(p, "tt_tv_foot", -0.130, 0.130, 0.0004, 0.008, -0.070, 0.060, "tt_tv", 0.003)
        return
    body, front, keys = colors_
    r, o = player.RADIO, player.RADIO["d"] / 2
    w, h = r["w"] / 2, r["h"]
    light = "matte_dark" if front in ("matte_cream", "case_grey") else "matte_cream"
    piece(p, "tt_radio_body", -w, w, 0.006, h, -o, o, body, 0.016), piece(p, "tt_radio_front", -w + 0.009, w - 0.009, 0.011, h - 0.010, o - 0.002, o + 0.0022, front, 0.0018)
    a, b, low = r["screen"]
    piece(p, "tt_radio_rim", a - 0.0045, b + 0.0045, low - 0.0045, low + (b - a) * 9 / 16 + 0.0045, o, o + 0.0040, "black", 0.0012), screen(p, a, b, low, o + 0.0043)
    piece(p, "tt_radio_grille", -w + 0.013, a - 0.012, low - 0.004, low + 0.100, o, o + 0.0028, "black", 0.0008)
    for i in range(11):
        piece(p, "tt_radio_slat", -w + 0.015, a - 0.014, low + 0.0005 + i * 0.0088, low + 0.0050 + i * 0.0088, o + 0.002, o + 0.0046, light if light != "matte_dark" else body, 0.0008)
    button_row(p, w - 0.012, r["buttons"], r["tall"], o + 0.0065, keys, "ink")
    for q in (-1, 1):
        tube("tt_radio_foot", p(q * (w - 0.035), 0, 0), p(q * (w - 0.035), 0.008, 0), 0.010, "rubber" if "rubber" in M._made else "matte_dark", sides=20)
    sweep("tt_radio_handle", [p(-w * 0.72, h - 0.006, 0), p(-w * 0.70, h + 0.026, 0), p(0, h + 0.034, 0), p(w * 0.70, h + 0.026, 0), p(w * 0.72, h - 0.006, 0)], (0.0052,) * 5, "leather_brown", 16)
    tube("tt_radio_mast", p(w - 0.030, h - 0.004, -o + 0.012), p(w + 0.050, h + 0.200, -o + 0.004), 0.0019, "aluminium", 0.0014, 10), ball("tt_radio_mast", p(w + 0.050, h + 0.200, -o + 0.004), (0.0062,) * 3, "aluminium", 2)


# ---------------------------------------------------------------- the tables

def colors():
    plain("tt_juice", (0.72, 0.36, 0.045), 0.12, 0.0, Coat_Weight=0.5)
    plain("tt_porcelain", (0.72, 0.71, 0.67), 0.12, 0.0, Coat_Weight=0.9), plain("tt_blue", (0.030, 0.095, 0.25), 0.2), plain("tt_teal", (0.035, 0.13, 0.12), 0.2, 0.0, Coat_Weight=0.8), plain("tt_cap_blue", (0.030, 0.16, 0.42), 0.35), plain("tt_cap_green", (0.030, 0.26, 0.13), 0.35)
    plain("tt_towel", (0.80, 0.79, 0.75), 0.95), plain("tt_coffee", (0.022, 0.010, 0.005), 0.1), plain("tt_rose_pink", (0.62, 0.15, 0.20), 0.6), plain("tt_rose_white", (0.80, 0.77, 0.68), 0.6), plain("tt_wool_red", (0.33, 0.040, 0.035), 0.95), plain("tt_wool_grey", (0.36, 0.34, 0.31), 0.95), plain("tt_enamel", (0.050, 0.130, 0.190), 0.16, 0.0, Coat_Weight=0.9), plain("tt_scarf", (0.44, 0.31, 0.17), 0.95)


def makkah():
    teapot(-0.355, 0.300, -0.5, "tt_porcelain"), cup(-0.150, 0.215, -0.4, "tt_porcelain", "gold", "tea_amber")
    bottle(-1.000, 0.190), journal(-0.180, -0.130, 0.10, seed=4)
    quote("large", 0.115, 0.500, 0.36, "brushed_brass"), quote("wide", -0.600, 0.500, 0.27, "brushed_brass"), quote("small", 0.545, 0.500, 0.175, "brushed_brass")
    top = books(0.545, 0.365, [("leather_green", 0.135, 0.195, 0.022, 1.45), ("leather_brown", 0.125, 0.180, 0.016, 1.62)])
    glasses(0.545, 0.375, top)
    roses(0.880, 0.440, "tt_porcelain", "tt_rose_white"), white_cap(1.065, 0.110, TOP + 0.0755)
    phone(0.905, -0.185, 0.16), keycard(1.035, -0.150, -0.22, "leather_green")
    attar(0.760, 0.300, 0.2, "tea_amber"), attar(0.805, 0.270, 0.7, "tea", 0.048)
    folded(-0.860, 0.045, 0.16, "tt_towel", 0.27, 0.18, 4)


def madinah():
    teapot(-0.345, 0.310, -0.5, "tt_teal"), tea_glass(-0.180, 0.235), tea_glass(-0.110, 0.300)
    plate(-0.640, 0.075, 0.088, "tt_porcelain", "gold"), pastries(-0.640, 0.075, "maamoul")
    journal(-0.180, -0.130, 0.10, cover="leather_navy", seed=9)
    quote("large", 0.115, 0.500, 0.36), quote("wide", -0.600, 0.500, 0.27), quote("small", 0.545, 0.500, 0.175)
    top = books(0.545, 0.365, [("leather_navy", 0.135, 0.195, 0.024, 1.66), ("leather_red", 0.125, 0.180, 0.016, 1.47)])
    glasses(0.545, 0.375, top)
    roses(0.880, 0.440, "tt_porcelain", "tt_rose_pink", seed=8, count=9), white_cap(1.065, 0.110, TOP + 0.0755)
    phone(0.905, -0.185, 0.16), keycard(1.035, -0.150, -0.22, "leather_navy")
    for x, y, m, h in ((0.745, 0.300, "tea_amber", 0.062), (0.790, 0.265, "tea", 0.050), (0.700, 0.262, "tea_amber", 0.046)):
        attar(x, y, x * 9, m, h)
    bottle(-1.000, 0.190, cap="tt_cap_green"), gift(-0.985, 0.020, 0.3, "leather_green")


def algiers():
    journal(-0.170, -0.125, 0.10, "coast", "leather_navy", pencil_on=True), paint_box(-0.215, 0.105, 0.14), brushes(-0.345, 0.190)
    plain("tt_white_wood", (0.66, 0.65, 0.61), 0.6)
    quote("large", 0.095, 0.500, 0.34, "tt_white_wood"), quote("wide", -0.610, 0.500, 0.25, "tt_white_wood"), quote("small", 0.620, 0.500, 0.165, "tt_white_wood")
    straw_hat(0.880, 0.370), film_camera(0.420, 0.345, 0.12), moka_pot(-0.720, 0.270, 2.6)
    plate(0.930, -0.190, 0.090, "tt_porcelain", "tt_blue"), pastries(0.930, -0.190, "makroud")
    book(-0.840, 0.085, TOP, 0.20, 0.145, 0.210, 0.024, "leather_red"), book(-0.840, 0.085, TOP + 0.0244, 0.02, 0.130, 0.190, 0.018, "leather_navy")
    models.place("potted_plant_01", "tt_plant", (-1.040, 0.420, TOP), 0.24, 0.5)
    tea_glass(-0.395, -0.075, 0.105, "tt_juice", 0.031)


def tower():
    journal(0.905, -0.190, -0.10, "trees", "leather_green", 0.29, 0.200, pencil_on=True)
    top = books(-0.900, 0.250, [("leather_green", 0.150, 0.215, 0.030, 0.25), ("leather_brown", 0.140, 0.200, 0.022, 0.08), ("leather_navy", 0.120, 0.180, 0.018, 0.34)])
    glasses(-0.900, 0.255, top)
    walkie(0.505, 0.300, 0.35), flashlight(0.330, 0.400, 0.12), thermos(-0.700, 0.430, "tt_enamel")
    quote("large", 0.095, 0.510, 0.34), quote("wide", -0.440, 0.510, 0.27), quote("small", 0.590, 0.510, 0.175)
    pinecone(-0.170, 0.340, 0.028, 0.5, 1), pinecone(-0.095, 0.395, 0.024, 2.2, 2), pinecone(-0.245, 0.400, 0.022, 3.9, 3)
    pencil((-0.225, -0.215, TOP + 0.0060), (-0.110, -0.120, TOP + 0.0060)), box("tt_ruler", (-0.155, 0.020, TOP + 0.0050), (0.024, 0.260, 0.0024), "matte_cream", 0.0006, (0, 0, -0.35))
    for i in range(24):
        p = at(-0.155, 0.020, -0.35)
        box("tt_ruler_mark", p(0.0085 if i % 5 else 0.0065, -0.120 + i * 0.0104, 0.0064), (0.006 if i % 5 else 0.010, 0.0006, 0.0002), "ink", 0, (0, 0, -0.35))
    models.place("potted_plant_02", "tt_plant", (-1.120, 0.430, TOP), 0.25, 1.0)


def cabin():
    journal(-0.205, -0.125, 0.10, "trees", "leather_brown", seed=6)
    top = books(-0.560, 0.300, [("leather_navy", 0.155, 0.220, 0.034, 0.18), ("leather_red", 0.145, 0.205, 0.026, -0.04), ("leather_green", 0.125, 0.185, 0.020, 0.28)])
    glasses(-0.560, 0.305, top)
    quote("large", 0.105, 0.460, 0.34), quote("wide", 0.985, 0.450, 0.27), quote("small", 0.620, 0.440, 0.175)
    candle(-0.260, 0.330, energy=2.2), candle(-0.165, 0.385, 0.028, 0.056, 1.6)
    yarn(-0.545, 0.030, 0.043, "tt_wool_red", 1), yarn(-0.450, 0.090, 0.034, "tt_wool_grey", 2)
    for a, b in (((-0.640, -0.020, 0.030), (-0.440, 0.075, 0.105)), ((-0.470, -0.030, 0.026), (-0.600, 0.080, 0.110))):
        tube("tt_needle", Vector(a) + Vector((0, 0, TOP)), Vector(b) + Vector((0, 0, TOP)), 0.0024, "matte_cream", sides=14), ball("tt_needle_head", Vector(b) + Vector((0, 0, TOP)), (0.010,) * 3, "leather_red", 2)
    plate(0.930, -0.190, 0.090, "tt_enamel", "matte_cream"), pastries(0.930, -0.190, "biscuits")
    pinecone(0.470, 0.340, 0.030, 0.6, 4), pinecone(0.555, 0.390, 0.026, 2.4, 5), pinecone(0.395, 0.410, 0.023, 4.0, 6)
    thermos(-0.720, 0.420, "leather_green"), nuts(0.990, 0.190, "walnut")


def desert():
    teapot(-0.215, 0.235, -0.45, "tt_enamel", 0.056, "aluminium", True), tea_glass(-0.050, 0.150), tea_glass(0.010, 0.235)
    journal(0.920, -0.195, -0.10, "dunes", "leather_brown", 0.29, 0.200, seed=11)
    binoculars(0.490, 0.330), quote("large", 0.105, 0.470, 0.34, "brushed_brass"), quote("wide", -0.900, 0.450, 0.27, "brushed_brass"), quote("small", 0.735, 0.465, 0.165, "brushed_brass")
    canteen(-0.860, 0.270, 0.5), rolled_map(0.905, 0.330, 0.22), rope(1.215, 0.190), desert_rose(0.330, 0.390), nuts(-0.745, 0.010)
    folded(-0.955, 0.020, 0.2, "tt_scarf", 0.20, 0.15, 2, 0.018)


def lab():
    import modern
    moved("organizer", -0.690, 0.420), modern.organizer(), moved("robot_arm", -0.920, 0.230), modern.robot_arm()
    modern.plc(), modern.writing(), desk_items.notebooks()
    quote("large", 1.330, L.ROOM["wall_y"] - 0.030, 0.38, "black_metal", 1.455), quote("small", 0.470, L.ROOM["wall_y"] - 0.030, 0.185, "black_metal", 1.450), quote("wide", 0.875, L.ROOM["wall_y"] - 0.030, 0.27, "black_metal", 1.520)
    moved("mug", -0.545, 0.150), desk_items.mug(), moved("sticky_pads", -0.780, 0.080), extras.study()
    solder_reel(0.205, 0.450), solder_reel(0.140, 0.480, "copper_wire", 0.026)
    parts(-0.530, -0.060), parts(0.095, -0.215, 7, 9), tweezers(0.075, -0.080, 1.25)


def ramadan():
    quote("large", 0.130, 0.510, 0.34, "brushed_brass"), quote("wide", -0.690, 0.500, 0.25, "brushed_brass"), quote("small", 0.555, 0.500, 0.165, "brushed_brass")
    jug(-0.440, 0.330), tea_glass(-0.290, 0.330, 0.098, "tt_juice", 0.030), tea_glass(-0.205, 0.395, 0.098, "tt_juice", 0.030)
    plate(-0.150, -0.190, 0.090, "bowl_in", "bowl"), pastries(-0.150, -0.190, "bourek")
    plate(0.945, -0.175, 0.092, "bowl_in", "bowl"), pastries(0.945, -0.175, "cake")
    fruit(0.700, 0.350, "bowl", "bowl_in"), teapot(1.190, 0.020, 2.6, "tt_porcelain", 0.052), nuts(-0.800, 0.060, "bowl")
    candle(0.420, 0.380, 0.030, 0.060, 0.8), candle(0.330, 0.430, 0.026, 0.050, 0.6), candle(-0.060, 0.430, 0.026, 0.050, 0.6)
    folded(-0.700, -0.175, 0.15, "tt_towel", 0.13, 0.13, 2, 0.004)
    models.place("potted_plant_01", "tt_plant", (-0.880, 0.420, TOP), 0.24, 0.5)


# ---------------------------------------------------------------- the table at Al-Aqsa

def cloth_picture(name, file, rough=0.92, bump=0.35):
    if name not in M._made:
        M._made[name] = M._printed(name, file, rough, (1, 1, 1), bump=bump)
    return name


def flag(place):
    """The flag of Palestine on a small brass pole. The live program lets the cloth wave."""
    x, y, z, w, h = player.FLAGS[place]
    lathe("tt_flag_foot", (x, y, TOP), [(0.001, 0), (0.036, 0), (0.037, 0.005), (0.030, 0.012), (0.012, 0.018), (0.007, 0.030), (0.001, 0.030)], "olive_wood", 64)
    tube("tt_flag_pole", (x, y, TOP + 0.02), (x, y, z + h + 0.012), 0.0032, "brushed_brass", 0.0028, 20), ball("tt_flag_ball", (x, y, z + h + 0.017), (0.013, 0.013, 0.013), "brushed_brass", 3)
    n, m, verts, uvs, faces = 60, 24, [], [], []
    for j in range(m + 1):
        for i in range(n + 1):
            u, v = i / n, j / m
            verts.append((x + 0.004 + w * u, y - 0.004 + 0.010 * u ** 0.7 * math.sin(u * 8.5 + v * 0.8), z + h * v)), uvs.append((u, v))
    for j in range(m):
        for i in range(n):
            k = j * (n + 1) + i
            faces.append((k, k + 1, k + n + 2, k + n + 1))
    add("tt_flag", verts, faces, cloth_picture("flag_palestine", "flag_palestine.png", 0.75, 0.05), smooth=True, uvs=uvs)
    for q in (0.004, h - 0.004):
        ball("tt_flag_ring", (x, y, z + q), (0.0095, 0.0095, 0.0060), "brushed_brass", 2)


def spread_cloth(name, x, y, w, d, mat, turn=0.0, lift=0.0010, repeat=(1, 1), sag=0.0, wave=0.0012, fringe=None):
    """A cloth lying on the table or over something; `sag` lets its edges hang."""
    c, s, n, verts, uvs, faces = math.cos(turn), math.sin(turn), 40, [], [], []
    for j in range(n + 1):
        for i in range(n + 1):
            u, v = i / n, j / n
            a, b = (u - 0.5) * w, (v - 0.5) * d
            out = max(abs(u - 0.5), abs(v - 0.5)) * 2
            verts.append((x + a * c - b * s, y + a * s + b * c, TOP + lift + wave * (0.5 + 0.5 * math.sin(a * 23 + 4 * v) * math.sin(b * 19 + 3 * u)) ** 3 - sag * max(0.0, out - 0.93) ** 2 / 0.0049)), uvs.append((u * repeat[0], v * repeat[1]))
    for j in range(n):
        for i in range(n):
            k = j * (n + 1) + i
            faces.append((k, k + 1, k + n + 2, k + n + 1))
    add(name, verts, faces, mat, smooth=True, uvs=uvs)
    if fringe:
        rng = random.Random(4)
        for q in (-1, 1):
            for i in range(int(d / 0.0085)):
                b = -d / 2 + (i + 0.5) * 0.0085
                a, e = q * w / 2, q * (w / 2 + 0.022 + rng.uniform(-0.003, 0.003))
                f = b + rng.uniform(-0.003, 0.003)
                tube("tt_fringe", (x + a * c - b * s, y + a * s + b * c, TOP + lift), (x + e * c - f * s, y + e * s + f * c, TOP + 0.0012), 0.0011, fringe, 0.0007, 6)


def kaak(x, y, turn, long=0.250, wide=0.112, r=0.0155, seed=3):
    """Ka'ak al-Quds: a long ring of bread under sesame."""
    rng, p, n = random.Random(seed), at(x, y, turn), 72
    line = []
    for i in range(n + 1):
        t = i / n * math.tau
        line.append((math.copysign(abs(math.cos(t)) ** 0.82, math.cos(t)) * (long / 2 - r), math.copysign(abs(math.sin(t)) ** 0.92, math.sin(t)) * (wide / 2 - r)))
    sweep("tt_kaak", [p(a, b, r * 0.92) for a, b in line[::3]], [r * (1 + 0.07 * math.sin(i * 1.7)) for i in range(len(line[::3]))], "tt_bread", 22, 6)
    for _ in range(420):
        i, a = rng.random() * n, rng.uniform(-1.25, 1.25)
        (u0, v0), (u1, v1) = line[int(i)], line[int(i) + 1]
        u, v, l = u0 + (u1 - u0) * (i % 1), v0 + (v1 - v0) * (i % 1), math.hypot(u1 - u0, v1 - v0) or 1
        nx, ny = (v1 - v0) / l, -(u1 - u0) / l
        o = ball("tt_sesame", p(u + nx * r * math.sin(a) * 1.0, v + ny * r * math.sin(a), r * 0.92 + r * 1.01 * math.cos(a)), (0.0040, 0.0026, 0.0015), "tt_sesame_seed", 1)
        o.rotation_euler = (0, a * 0.8, rng.random() * 3)


def dish(x, y, r, mat, fill, h=0.022, lift=0.0, heap=0.0):
    lathe("tt_dish", (x, y, TOP + lift), [(0.001, 0), (r * 0.55, 0), (r * 0.60, 0.003), (r * 0.94, h * 0.75), (r, h), (r * 0.95, h), (r * 0.80, h * 0.55), (0.001, h * 0.32)], mat, 64)
    lathe("tt_dish_fill", (x, y, TOP + lift), [(0.001, h * 0.72 + heap), (r * 0.45, h * 0.72 + heap * 0.65), (r * 0.88, h * 0.72)], fill, 48)


def olives(x, y, r, mat, lift=0.0, seed=5):
    rng = random.Random(seed)
    dish(x, y, r, mat, "tt_olive_dark", 0.030, lift)
    for i in range(34):
        a, d = i * 2.4, r * 0.78 * math.sqrt(i / 34)
        o = ball("tt_olive", (x + d * math.cos(a), y + d * math.sin(a), TOP + lift + 0.031 - 0.007 * (d / r) ** 2 + rng.uniform(-0.002, 0.003)), (0.0215, 0.0160, 0.0155), ("tt_olive_green", "tt_olive_green", "tt_olive_dark")[i % 3], 3)
        o.rotation_euler = (rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.random() * 3)


def oil(x, y, r=0.029, h=0.215):
    """Olive oil in a bottle with a cork."""
    lathe("cup_glass", (x, y, TOP), [(0.001, 0.0006), (r * 0.92, 0.0006), (r, 0.006), (r, h * 0.55), (r * 0.80, h * 0.68), (r * 0.40, h * 0.80), (r * 0.36, h * 0.95), (r * 0.44, h * 0.96), (r * 0.44, h), (r * 0.30, h), (r * 0.28, h * 0.80), (r * 0.90, h * 0.54), (r * 0.92, 0.008), (0.001, 0.007)], "glass", 60)
    lathe("tt_oil", (x, y, TOP), [(0.001, 0.0078), (r * 0.91, 0.0092), (r * 0.91, h * 0.535), (r * 0.74, h * 0.655), (0.001, h * 0.655)], "tt_oil", 60), lathe("tt_cork", (x, y, TOP), [(r * 0.29, h * 0.93), (r * 0.36, h * 1.055), (0.001, h * 1.060)], "tt_cork", 30)


def oranges(x, y, bowl, inside, r=0.092):
    """Oranges from Jaffa, some with their leaves."""
    plain("tt_orange", (0.70, 0.22, 0.020), 0.42)
    lathe("tt_bowl", (x, y, TOP), [(0.001, 0), (r * 0.45, 0), (r * 0.48, 0.006), (r * 0.80, 0.022), (r, 0.052), (r * 0.98, 0.053), (r * 0.76, 0.026), (r * 0.40, 0.011), (0.001, 0.010)], bowl, 84), lathe("tt_bowl_in", (x, y, TOP + 0.0006), [(r * 0.975, 0.0525), (r * 0.77, 0.0266), (r * 0.40, 0.0116), (0.001, 0.0106)], inside, 84)
    shoots = []
    for i, (a, d, up, s) in enumerate(((0.3, 0.046, 0.047, 0.070), (2.4, 0.047, 0.047, 0.072), (4.5, 0.046, 0.047, 0.069), (1.3, 0.010, 0.098, 0.071))):
        q = Vector((x + d * math.cos(a), y + d * math.sin(a), TOP + up))
        ball("tt_orange", q, (s, s, s * 0.95), "tt_orange", 4), ball("tt_navel", q + Vector((0.004, -0.004, s * 0.462)), (0.007, 0.007, 0.004), "stem", 2)
        if i != 1:
            shoots += [(q + Vector((0.004, -0.004, s * 0.47)), (math.cos(a + k), math.sin(a + k), 0.35), 0.046, 0.020, 0.8) for k in ((0.4, 2.3) if i == 3 else (0.4,))]
    desk_items.leaves("tt_orange_leaf", "leaf_soft", shoots)


def olive_branch(x, y, vase, tall=0.120, seed=9):
    """Twigs of an olive tree in a jug. Their leaves stir in the wind."""
    rng = random.Random(seed)
    lathe("tt_vase", (x, y, TOP), [(0.001, 0), (0.024, 0), (0.028, 0.004), (0.040, tall * 0.36), (0.034, tall * 0.70), (0.018, tall * 0.88), (0.023, tall), (0.0205, tall), (0.015, tall * 0.88), (0.001, tall * 0.7)], vase, 84)
    shoots = []
    for i in range(6):
        a, lean = i * 2.4 + 0.5, 0.045 + 0.022 * (i % 3)
        root = Vector((x, y, TOP + tall * 0.85))
        head = root + Vector((lean * math.cos(a) * 1.5, lean * math.sin(a), 0.150 + 0.030 * math.sin(i * 1.9)))
        mid = root.lerp(head, 0.5) + Vector((0, 0, 0.020))
        path("tt_twig", [root, mid, head], 0.0014, "stem")
        for k in range(15):
            t = 0.18 + 0.82 * k / 14
            q = root * (1 - t) ** 2 + (mid * 2 - (root + head) / 2) * 2 * t * (1 - t) + head * t * t
            b = a + (1 if k % 2 else -1) * rng.uniform(0.7, 1.5)
            shoots.append((q, (math.cos(b), math.sin(b), rng.uniform(0.2, 0.9)), rng.uniform(0.036, 0.048), 0.0095, 0.35))
            if k % 5 == 3:
                ball("tt_olive", q + Vector((0.004, -0.006, -0.012)), (0.0100, 0.0100, 0.0145), "tt_olive_green" if k % 2 else "tt_olive_dark", 2)
    desk_items.leaves("tt_olive_leaf", "leaf_olive", shoots)


def carved_dome(x, y, s=0.052):
    """The Dome of the Rock as the carvers of the old city make it from olive wood."""
    z = [(s * 1.18, 0), (s * 1.18, s * 0.10), (s, s * 0.12), (s, s * 0.62), (s * 1.04, s * 0.64), (s * 1.04, s * 0.70), (s * 0.52, s * 0.86)]
    lathe("tt_carved", (x, y, TOP), z, "olive_wood", 8, False)
    lathe("tt_carved", (x, y, TOP), [(s * 0.50, s * 0.84), (s * 0.50, s * 1.14), (s * 0.54, s * 1.16)] + [(s * 0.54 * max(0.0, math.cos(t)) ** 0.8 * (1 + 0.035 * math.sin(2.6 * t)), s * (1.17 + 0.68 * math.sin(t))) for t in [i * math.pi / 32 for i in range(17)]], "olive_wood", 64)
    tube("tt_carved_top", (x, y, TOP + s * 1.84), (x, y, TOP + s * 2.05), 0.0011, "brushed_brass", 0.0006, 10)
    for i in range(8):  # arches cut into its eight sides
        a = (i + 0.5) * math.pi / 4
        for k in (-1, 0, 1):
            c = Vector((x + (s * 0.924) * math.cos(a) - k * s * 0.22 * math.sin(a), y + (s * 0.924) * math.sin(a) + k * s * 0.22 * math.cos(a), TOP + s * 0.36))
            box("tt_carved_arch", c, (s * 0.02, s * 0.13, s * 0.30), "walnut", 0.0006, (0, 0, a))


def aqsa():
    plain("tt_bread", (0.46, 0.215, 0.060), 0.55), plain("tt_sesame_seed", (0.74, 0.60, 0.38), 0.6), plain("tt_olive_green", (0.150, 0.170, 0.035), 0.25, 0.0, Coat_Weight=0.4), plain("tt_olive_dark", (0.042, 0.022, 0.024), 0.25, 0.0, Coat_Weight=0.4), plain("tt_zaatar", (0.120, 0.135, 0.040), 0.95)
    plain("tt_oil", (0.44, 0.36, 0.030), 0.05, 0.0, Transmission_Weight=0.75, IOR=1.47), plain("tt_oil_open", (0.40, 0.33, 0.030), 0.06, 0.0, Coat_Weight=0.6), plain("tt_cork", (0.45, 0.30, 0.17), 0.9), plain("leaf_olive", (0.150, 0.190, 0.105), 0.6), plain("tt_white_cotton", (0.74, 0.72, 0.67), 0.95), plain("tt_red_thread", (0.36, 0.022, 0.026), 0.95)
    runner, scarf = cloth_picture("tt_tatreez", "tatreez.png"), cloth_picture("tt_keffiyeh", "keffiyeh.png")
    # breakfast from the old city on an embroidered cloth
    spread_cloth("tt_runner", -0.705, 0.105, 0.660, 0.330, runner, 0.05, fringe="tt_red_thread")
    box("tt_board", (-0.770, 0.150, TOP + 0.0085), (0.290, 0.142, 0.014), "olive_wood", 0.006, (0, 0, 0.10)), lathe("tt_board_ring", (-0.640, 0.163, TOP + 0.0152), [(0.0075, 0), (0.0075, 0.0009), (0.0050, 0.0009)], "walnut", 32)
    before = _top(0.0155)
    kaak(-0.782, 0.150, 0.12)
    _top(before)
    olives(-0.520, 0.205, 0.048, "tt_blue_glaze"), dish(-0.555, 0.100, 0.033, "tt_porcelain", "tt_zaatar", heap=0.005), dish(-0.470, 0.115, 0.031, "tt_porcelain", "tt_oil_open")
    teapot(-0.330, 0.310, -0.5, "tt_blue_glaze", 0.056)
    for x, y in ((-0.170, 0.240), (-0.100, 0.305)):
        tea_glass(x, y)
        desk_items.leaves("tt_sage", "leaf_soft", [(Vector((x + 0.004, y - 0.004, TOP + 0.052)), (0.5, -0.4, 0.9), 0.030, 0.011, 0.5), (Vector((x - 0.004, y, TOP + 0.052)), (-0.6, 0.2, 0.9), 0.026, 0.010, 0.5)])
    oil(-1.010, 0.250)
    journal(-0.180, -0.130, 0.10, cover="leather_red", seed=12)
    quote("large", 0.115, 0.500, 0.36, "olive_wood"), quote("wide", -0.600, 0.500, 0.27, "olive_wood"), quote("small", 0.560, 0.500, 0.175, "olive_wood")
    top = books(0.560, 0.365, [("leather_green", 0.135, 0.195, 0.024, 1.66), ("leather_brown", 0.125, 0.180, 0.016, 1.47)])
    glasses(0.560, 0.375, top)
    flag("aqsa")
    olive_branch(0.800, 0.455, "tt_blue_glaze"), oranges(0.930, 0.285, "tt_blue_glaze", "tt_porcelain"), carved_dome(0.775, 0.245)
    phone(0.905, -0.185, 0.16), keycard(1.035, -0.150, -0.22, "leather_brown")
    # the keffiyeh, folded, and a small white cap on it
    folded(1.090, 0.080, -0.12, "tt_white_cotton", 0.300, 0.215, 3, 0.012)
    spread_cloth("tt_keffiyeh", 1.090, 0.083, 0.312, 0.226, scarf, -0.12, lift=0.0375, repeat=(0.52, 0.40), sag=0.010, wave=0.0025, fringe="tt_white_cotton"), white_cap(1.115, 0.110, TOP + 0.0395)


def _top(z):
    """Raises what is made next, to stand on something. Returns what puts it back."""
    global TOP
    old, TOP = TOP, z if z > 0.5 else TOP + z
    return old


TABLES = {"aqsa": aqsa, "makkah": makkah, "madinah": madinah, "algiers": algiers, "tower": tower, "cabin": cabin, "desert": desert, "lab": lab, "ramadan": ramadan}


def lay(place):
    """Puts everything on the table and makes sure that nothing touches the mushaf."""
    import bpy
    before = set(bpy.data.objects)
    colors(), TABLES[place](), quran_player(place)
    bpy.context.view_layer.update()
    (cx, cy, _), (w, d, _) = L.ITEMS["quran"].center, L.ITEMS["quran"].size
    for o in set(bpy.data.objects) - before:
        if o.type in ("MESH", "CURVE"):
            pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
            if max(p.x for p in pts) > cx - w / 2 and min(p.x for p in pts) < cx + w / 2 and max(p.y for p in pts) > cy - d / 2 and min(p.y for p in pts) < cy + d / 2:
                raise SystemExit(f"{o.name} is too close to the mushaf")
