"""The things that make the desk lived in: dates, an engineering corner, glasses and small study things."""
import math
import random

from mathutils import Matrix, Vector

import layout as L
from shapes import add, ball, box, lathe, path, tube, with_uv_around

TOP = L.DESK["top"]
PROBES_ASIDE = 0.0  # how far the test probes are moved to the right


def item(name):
    return L.ITEMS[name].center, L.ITEMS[name].size


def flat(name, center, size, mat, turn=0.0, lift=0.0):
    """A flat picture lying on the desk."""
    x, y = size[0] / 2, size[1] / 2
    return add(name, [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)], [(0, 1, 2, 3)], mat, (center[0], center[1], center[2] + lift), (0, 0, turn), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])


# ---------------------------------------------------------------- dates

def dates():
    rng = random.Random(4)
    (dx, dy, _), (ds, _, _) = item("dates")
    r = ds / 2
    with_uv_around(lathe("dates_bowl", (dx, dy, TOP), [(r * 0.46, 0.003), (r * 0.66, 0.012), (r * 0.88, 0.028), (r, 0.044)], "pottery", 72), 1)
    lathe("dates_bowl_in", (dx, dy, TOP), [(r, 0.044), (r * 1.01, 0.046), (r * 0.96, 0.045), (r * 0.80, 0.026), (r * 0.40, 0.012), (0.001, 0.010)], "clay", 72)
    lathe("dates_foot", (dx, dy, TOP), [(0.001, 0), (r * 0.46, 0), (r * 0.46, 0.004)], "clay")
    for i in range(24):
        ring = 0 if i < 3 else 1 if i < 11 else 2
        a, d = i * 2.4 + rng.uniform(-0.3, 0.3), (0.14, 0.42, 0.68)[ring] * r
        o = ball("date", (dx + d * math.cos(a), dy + d * math.sin(a), TOP + (0.052, 0.046, 0.040)[ring] + rng.uniform(-0.003, 0.003)), (0.033, 0.0165, 0.0155), "date")
        o.rotation_euler = (rng.uniform(-0.4, 0.4), rng.uniform(-0.35, 0.35), rng.uniform(0, 3.14))
        for v in o.data.vertices:  # wrinkles run along each date
            k = 1 + 0.055 * math.sin(math.atan2(v.co.z, v.co.y) * 7 + v.co.x * 160 + i)
            v.co.y, v.co.z = v.co.y * k, v.co.z * k


# ---------------------------------------------------------------- engineering corner

def wire(name, a, b, mat, rise=0.022, r=0.0011, sway=0.0):
    a, b = Vector(a), Vector(b)
    m, s = (a + b) / 2, (b - a).cross(Vector((0, 0, 1))).normalized() * sway
    path(name, [a, a + Vector((0, 0, rise * 0.7)), m + Vector((0, 0, rise)) + s, b + Vector((0, 0, rise * 0.7)), b], r, mat)


def engineering():
    (x, y, _), (sx, sy, _) = item("pcb")
    turn = Matrix.Rotation(0.14, 3, "Z")

    def on(u, v, h=0.0):  # board coordinates in meters from its center
        return Vector((x, y, TOP + 0.0075)) + turn @ Vector((u, v, h))

    w, d, tilt = sx * 0.90, sy * 0.80, (0, 0, 0.14)
    box("pcb_board", on(0, 0, -0.0009), (w, d, 0.0016), "circuit", 0.0002, tilt)
    flat("pcb_top", on(0, 0), (w, d), "circuit", 0.14, 0.0002)
    for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        p = on(u * w * 0.46, v * d * 0.45)
        tube("pcb_foot", p - Vector((0, 0, 0.0075)), p + Vector((0, 0, 0.0008)), 0.0022, "gold", sides=8)
    box("chip", on(-0.004, 0.002, 0.0011), (0.017, 0.017, 0.0018), "plastic_dark", 0.0003, tilt)
    for k in range(4):
        for i in range(12):
            e = (i - 5.5) * 0.00125
            u, v = ((e, 0.0094), (e, -0.0094), (0.0094, e), (-0.0094, e))[k]
            box("chip_pin", on(-0.004 + u, 0.002 + v, 0.0004), (0.0005, 0.0017, 0.0004) if k < 2 else (0.0017, 0.0005, 0.0004), "steel", 0, tilt)
    box("chip", on(0.031, 0.009, 0.0010), (0.009, 0.007, 0.0016), "plastic_dark", 0.0003, tilt)
    box("chip", on(-0.033, -0.006, 0.0010), (0.007, 0.010, 0.0016), "plastic_dark", 0.0003, tilt)
    for u, v, rr, h in ((-0.038, 0.014, 0.0042, 0.009), (0.036, -0.012, 0.0034, 0.007), (0.026, -0.013, 0.0034, 0.007)):
        tube("capacitor", on(u, v), on(u, v, h), rr, "steel")
        tube("capacitor_top", on(u, v, h - 0.0010), on(u, v, h + 0.0002), rr * 1.02, "plastic_dark")
    box("usb", on(-w * 0.47, 0.001, 0.0020), (0.0090, 0.0092, 0.0036), "steel", 0.0006, tilt)
    box("socket", on(w * 0.40, 0.000, 0.0060), (0.015, 0.016, 0.0125), "steel", 0.0006, tilt)
    for row in (-1, 1):
        box("header", on(0.0, row * d * 0.435, 0.0012), (w * 0.80, 0.0050, 0.0024), "plastic_dark", 0.0002, tilt)
        for i in range(20):
            for k in (-1, 1):
                p = on((i - 9.5) * w * 0.040, row * d * 0.435 + k * 0.00125, 0.001)
                tube("header_pin", p, p + Vector((0, 0, 0.0068)), 0.00036, "gold", sides=4, smooth=False)
    ball("led_power", on(0.014, 0.020, 0.0012), (0.0028, 0.0020, 0.0018), "led_red", 1)
    ball("led_blink", on(0.021, 0.020, 0.0014), (0.0034, 0.0026, 0.0024), "led_green", 1)

    (bx, by, _), (bw, bd, _) = item("breadboard")
    t2 = Matrix.Rotation(-0.10, 3, "Z")

    def bb(u, v, h=0.0):
        return Vector((bx, by, TOP + 0.0092)) + t2 @ Vector((u, v, h))

    bw, bd = bw * 0.92, bd * 0.70
    box("breadboard_body", bb(0, 0, -0.0046), (bw, bd, 0.0090), "rubber_white", 0.0010, (0, 0, -0.10))
    flat("breadboard_top", bb(0, 0), (bw * 0.985, bd * 0.97), "breadboard", -0.10, 0.0002)
    rng = random.Random(12)
    for i, mat in enumerate(("wire_red", "wire_blue", "wire_yellow", "wire_green", "wire_red", "plastic_dark", "wire_yellow", "wire_blue")):
        u = rng.uniform(-0.45, 0.30) * bw
        wire("jumper", bb(u, rng.choice((-0.32, 0.12, 0.30)) * bd), bb(u + rng.uniform(0.012, 0.055), rng.choice((-0.14, -0.40, 0.40)) * bd), mat, rng.uniform(0.010, 0.022), 0.0009, rng.uniform(-0.008, 0.008))
    box("dip_chip", bb(0.022, 0, 0.0024), (0.024, 0.0070, 0.0036), "plastic_dark", 0.0004, (0, 0, -0.10))
    for u in (-0.050, -0.040):
        a, b = bb(u, -0.012, 0.0036), bb(u, 0.006, 0.0036)
        tube("resistor", a.lerp(b, 0.25), a.lerp(b, 0.75), 0.0013, "parchment")
        for k, mat in ((0.36, "wire_red"), (0.48, "leather_brown"), (0.62, "gold")):
            tube("resistor_band", a.lerp(b, k), a.lerp(b, k + 0.05), 0.00136, mat)
        path("resistor_leg", [bb(u, -0.012), a, b, bb(u, 0.006)], 0.0003, "steel")
    for i, mat in enumerate(("wire_red", "wire_yellow", "wire_blue")):  # ribbon from the board to the breadboard
        wire("link", on(0.030 + i * 0.004, -d * 0.435, 0.006), bb(-0.062 + i * 0.006, 0.38 * bd), mat, 0.020, 0.0009, 0.006 - i * 0.004)

    (mx, my, _), _ = item("multimeter")
    t3 = 0.30
    rot = Matrix.Rotation(t3, 3, "Z")

    def mm(u, v, h):
        return Vector((mx, my, TOP)) + rot @ Vector((u, v, h))

    box("meter_shell", mm(0, 0, 0.0150), (0.072, 0.134, 0.0290), "plastic_yellow", 0.0075, (0, 0, t3))
    box("meter_face", mm(0, 0, 0.0293), (0.062, 0.122, 0.0030), "plastic_dark", 0.0040, (0, 0, t3))
    box("meter_screen", mm(0, 0.036, 0.0310), (0.050, 0.030, 0.0012), "lcd", 0.0010, (0, 0, t3))
    from desk_items import digits
    digits("3.30", mm(-0.002, 0.036, 0.0320), rot @ Vector((1, 0, 0)), rot @ Vector((0, 1, 0)), 0.0165, "ink")
    lathe("meter_dial", mm(0, -0.010, 0.0305), [(0.021, 0), (0.021, 0.0015), (0.0165, 0.0020), (0.0155, 0.0075), (0.0140, 0.0085), (0.001, 0.0085)], "plastic_grey", 36)
    box("meter_mark", mm(0.006, -0.005, 0.0394), (0.013, 0.0016, 0.0006), "rubber_white", 0, (0, 0, t3 + 0.7))
    for i in range(20):
        a = i * math.pi / 10
        box("meter_tick", mm(0.0235 * math.cos(a), -0.010 + 0.0235 * math.sin(a), 0.0309), (0.0026, 0.0006, 0.0003), "rubber_white" if i % 4 else "wire_red", 0, (0, 0, t3 + a))
    for u, mat in ((-0.018, "plastic_dark"), (0.0, "plastic_dark"), (0.018, "wire_red")):
        lathe("meter_jack", mm(u, -0.049, 0.0305), [(0.0052, 0), (0.0052, 0.0014), (0.0030, 0.0014), (0.0030, 0.0004), (0.001, 0.0004)], mat, 18)
    for u, mat, end in ((0.0, "plastic_dark", (0.690, -0.215)), (0.018, "wire_red", (0.700, -0.238))):
        tube("meter_plug", mm(u, -0.049, 0.031), mm(u, -0.049, 0.052), 0.0042, mat)
        s, e = mm(u, -0.049, 0.052), Vector((end[0] + PROBES_ASIDE, end[1], TOP + 0.004))
        path("meter_lead", [s, s + Vector((0.004, -0.010, 0.012)), s + Vector((0.030, -0.035, -0.020)), Vector((1.02, -0.215 - u, TOP + 0.003)), Vector((0.985, -0.335, TOP + 0.003)), Vector((0.86, -0.345 - u, TOP + 0.003)), Vector((0.74, -0.330 + u, TOP + 0.003)), e], 0.0014, mat)
        p = (Vector((0.62 + PROBES_ASIDE, end[1] + 0.03, TOP + 0.005)) - e).normalized()
        tube("meter_probe", e, e + p * 0.050, 0.0040, mat, 0.0032)
        tube("meter_tip", e + p * 0.050, e + p * 0.066, 0.0010, "steel", 0.0003)

    (cx, cy, _), _ = item("caliper")
    t4 = 0.16
    rot4 = Matrix.Rotation(t4, 3, "Z")

    def cal(points, h, name, mat, thick):
        add(name, [Vector((cx, cy, TOP + h)) + rot4 @ Vector((a, b, 0)) for a, b in points], [tuple(range(len(points)))], mat, thick=thick, bevel=0.0003)

    cal([(-0.085, -0.004), (0.100, -0.004), (0.100, 0.007), (-0.085, 0.007)], 0.0045, "caliper_beam", "steel", 0.003)
    cal([(-0.085, 0.012), (-0.085, -0.030), (-0.080, -0.030), (-0.073, -0.012), (-0.070, 0.007), (-0.076, 0.020)], 0.0048, "caliper_jaw", "steel", 0.0034)
    cal([(-0.052, 0.012), (-0.056, 0.020), (-0.060, 0.007), (-0.058, -0.012), (-0.052, -0.030), (-0.047, -0.030), (-0.044, -0.008), (-0.006, -0.008), (-0.006, 0.012)], 0.0062, "caliper_slide", "plastic_dark", 0.006)
    cal([(-0.044, -0.003), (-0.014, -0.003), (-0.014, 0.007), (-0.044, 0.007)], 0.0067, "caliper_lcd", "lcd", 0.0008)
    (kx, ky, _), _ = item("calculator")
    t5 = -0.16
    rot5 = Matrix.Rotation(t5, 3, "Z")

    def ca(u, v, h):
        return Vector((kx, ky, TOP)) + rot5 @ Vector((u, v, h))

    box("calculator", ca(0, 0, 0.0062), (0.072, 0.124, 0.0115), "plastic_dark", 0.0035, (0, 0, t5))
    box("calculator_screen", ca(0, 0.042, 0.0122), (0.058, 0.022, 0.0012), "lcd", 0.0008, (0, 0, t5))
    digits("3.1415", ca(0.004, 0.042, 0.0132), rot5 @ Vector((1, 0, 0)), rot5 @ Vector((0, 1, 0)), 0.0110, "ink")
    for r in range(6):
        for c in range(5):
            box("calculator_key", ca((c - 2) * 0.0125, 0.018 - r * 0.0140, 0.0128), (0.0095, 0.0085 if r else 0.0058, 0.0026), "wire_red" if (r, c) == (1, 4) else "plastic_grey" if r == 0 or c == 4 else "rubber_white", 0.0008, (0, 0, t5))


# ---------------------------------------------------------------- cozy extras

def cozy():
    (x, y, _), _ = item("glasses")
    turn = Matrix.Rotation(0.42, 3, "Z")

    def g(a, b, c):
        return Vector((x, y, TOP + 0.016)) + turn @ Vector((a, b, c))

    for s in (-1, 1):
        ring = [(0.0225 * math.cos(t), 0.0205 * math.sin(t)) for t in (k * math.pi / 12 for k in range(24))]
        path("glasses_rim", [g(s * 0.031 + a, -0.040 + b * 0.12, 0.0225 + b) for a, b in ring], 0.0014, "matte_dark", closed=True)
        add("glasses_lens", [g(s * 0.031 + a * 0.97, -0.040 + b * 0.12, 0.0225 + b * 0.97) for a, b in ring], [tuple(range(24))], "lens").visible_shadow = False
        path("glasses_arm", [g(s * 0.0535, -0.040, 0.030), g(s * 0.058, -0.030, 0.031), g(s * 0.056, 0.030, 0.020), g(s * 0.050, 0.060, 0.008), g(s * 0.047, 0.074, 0.002)], 0.0014, "matte_dark")
    path("glasses_bridge", [g(-0.0090, -0.040, 0.027), g(-0.004, -0.041, 0.032), g(0.004, -0.041, 0.032), g(0.0090, -0.040, 0.027)], 0.0014, "matte_dark")


# ---------------------------------------------------------------- loose papers

def papers():
    """Sheets of notes and sketches, as they really lie on a working desk."""
    rng = random.Random(41)
    for i, (x, y, turn, w, h, what) in enumerate(L.PAPERS):
        c, rot = Vector((x, y, TOP + 0.0006 + 0.00035 * i)), Matrix.Rotation(turn, 3, "Z")
        n, m, verts, uvs, faces, lift = 12, 8, [], [], [], rng.uniform(0.004, 0.011)
        corner = rng.choice((-1, 1))

        def z(a, b, lift=lift, corner=corner):  # one corner curls up a little
            return lift * max(0.0, (a * corner + b - 1.05) / 0.95) ** 1.7 + 0.0006 * math.sin(a * 3 + b * 4 + lift * 900) ** 2

        for k in range(n + 1):
            for j in range(m + 1):
                a, b = 2 * j / m - 1, 2 * k / n - 1
                verts.append(c + rot @ Vector((a * w / 2, b * h / 2, z(a, b))))
                uvs.append((j / m, k / n))
                if k < n and j < m:
                    q = k * (m + 1) + j
                    faces.append((q, q + 1, q + m + 2, q + m + 1))
        add("sheet", verts, faces, "pad_yellow" if what == "small" else "sheet", smooth=True, uvs=uvs, thick=0.0002)

        def ink(points, r=0.00036, c=c, rot=rot, w=w, h=h, z=z):  # points in -1..1 across the sheet
            path("sheet_ink", [c + rot @ Vector((a * w / 2, b * h / 2, z(a, b) + 0.0004)) for a, b in points], r, "ink")

        def lines(top, bottom, step=0.095, left=-0.80, right=0.80):
            v = top
            while v > bottom:
                u, stop = left, right if rng.random() < 0.78 else right * 0.3
                while u < stop:
                    k = rng.randint(4, 9)
                    ink([(u + j * 0.040, v + rng.uniform(-0.016, 0.018)) for j in range(k)], 0.0003)
                    u += k * 0.040 + 0.07
                v -= step

        if what == "notes":
            lines(0.84, -0.82)
        elif what == "small":
            lines(0.55, -0.6, 0.38, -0.7, 0.7)
        elif what == "plot":
            ink([(-0.75, 0.80), (-0.75, 0.10)]), ink([(-0.82, 0.16), (0.78, 0.16)])
            ink([(-0.75 + 1.45 * k / 40, 0.16 + 0.42 * (1 - math.exp(-k / 6.0) * math.cos(k / 2.5))) for k in range(41)], 0.0005), ink([(-0.75, 0.58), (0.72, 0.58)], 0.0002)
            ink([(-0.75, -0.10), (-0.75, -0.62)]), ink([(-0.82, -0.36), (0.78, -0.36)]), ink([(-0.75 + 1.45 * k / 40, -0.36 + 0.20 * math.sin(k * 0.62)) for k in range(41)], 0.0005)
            lines(-0.72, -0.90)
        elif what == "circuit":
            ink([(-0.20, 0.62), (-0.20, 0.22), (0.32, 0.42), (-0.20, 0.62)], 0.0005), ink([(-0.80, 0.52), (-0.60, 0.52)]), ink([(-0.42, 0.52), (-0.20, 0.52)]), ink([(-0.50, 0.32), (-0.20, 0.32)]), ink([(-0.50, 0.32), (-0.50, 0.12)])
            ink([(-0.60 + k * 0.03, 0.52 + (0.028 if k % 2 else -0.028) * (0 < k < 6)) for k in range(7)]), ink([(-0.32, 0.52), (-0.32, 0.76), (-0.10, 0.76)]), ink([(0.08, 0.76), (0.46, 0.76), (0.46, 0.42)]), ink([(0.32, 0.42), (0.82, 0.42)])
            ink([(-0.10 + k * 0.03, 0.76 + (0.028 if k % 2 else -0.028) * (0 < k < 6)) for k in range(7)])
            for k in range(3):
                ink([(-0.59 + k * 0.03, 0.12 - k * 0.026), (-0.41 - k * 0.03, 0.12 - k * 0.026)])
            for a, b in ((-0.62, -0.30), (0.10, -0.30)):
                ink([(a, b), (a + 0.46, b), (a + 0.46, b + 0.20), (a, b + 0.20), (a, b)])
            ink([(-0.16, -0.20), (0.10, -0.20)]), ink([(0.56, -0.20), (0.82, -0.20)]), ink([(-0.85, -0.20), (-0.62, -0.20)])
            lines(-0.48, -0.86)
        elif what == "arm":  # a robot arm with its joint angles
            j = [(-0.45, -0.40), (-0.30, 0.18), (0.28, 0.46), (0.62, 0.16)]
            ink([(-0.70, -0.40), (-0.20, -0.40)], 0.0006), ink(j, 0.0007)
            for a, b in j[:3]:
                ink([(a + 0.075 * math.cos(t), b + 0.055 * math.sin(t)) for t in (k * math.pi / 6 for k in range(13))], 0.0004)
            ink([(j[1][0] + 0.24 * math.cos(t), j[1][1] + 0.17 * math.sin(t)) for t in (0.45 + k * 0.14 for k in range(8))]), ink([(j[0][0] + 0.26 * math.cos(t), j[0][1] + 0.19 * math.sin(t)) for t in (k * 0.18 for k in range(8))])
            ink([(-0.85, -0.52), (-0.85, 0.78)], 0.0002), ink([(-0.92, -0.46), (0.86, -0.46)], 0.0002)
            lines(-0.60, -0.86)
    for x, y, r, seed in ((0.625, 0.320, 0.023, 2), (-0.400, 0.255, 0.020, 5)):  # two crumpled attempts
        o, t = ball("sheet_ball", (x, y, TOP + r * 0.86), (2 * r,) * 3, "sheet", 4), random.Random(seed)
        ridges = [(Vector((t.gauss(0, 1), t.gauss(0, 1), t.gauss(0, 1))).normalized(), t.uniform(0.80, 0.97)) for _ in range(26)]
        for v in o.data.vertices:
            d = v.co.normalized()
            v.co = v.co * min(min(1.0, cut / max(0.05, d.dot(axis))) for axis, cut in ridges)
        o.data.polygons.foreach_set("use_smooth", [False] * len(o.data.polygons))


# ---------------------------------------------------------------- papers and little study things

def study():
    (x, y, _), _ = item("sticky_pads")
    for dx, dy, mat, h, turn in ((-0.045, 0.005, "pad_pink", 0.012, 0.22), (0.018, 0.012, "pad_yellow", 0.015, -0.12), (0.058, -0.022, "pad_blue", 0.008, 0.35)):
        w = 0.046 if mat != "pad_blue" else 0.036
        box("pad", (x + dx, y + dy, TOP + h / 2), (w, w, h), mat, 0.0004, (0, 0, turn))
        rot = Matrix.Rotation(turn, 3, "Z")
        top = [Vector((x + dx, y + dy, TOP + h + 0.0003)) + rot @ Vector((a * w / 2, b * w / 2, 0.006 if (a, b) == (1, -1) else 0)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        add("pad_top", top, [(0, 1, 2), (0, 2, 3)], mat, smooth=True)
    box("eraser", (x - 0.010, y - 0.036, TOP + 0.006), (0.036, 0.017, 0.011), "rubber_white", 0.003, (0, 0, -0.3))
    box("eraser_sleeve", (x - 0.004, y - 0.038, TOP + 0.006), (0.022, 0.0176, 0.0116), "wire_blue", 0.002, (0, 0, -0.3))
    for a, b, mat in (((-0.47, 0.055), (-0.385, 0.185), "pencil_b"), ((-0.545, -0.045), (-0.435, 0.015), "pencil_a")):
        a, b = Vector((*a, TOP + 0.0042)), Vector((*b, TOP + 0.0042))
        d = (b - a).normalized()
        tube("loose_pencil", a, b, 0.0037, mat, sides=6, smooth=False)
        tube("pencil_wood", b, b + d * 0.013, 0.0037, "paper", 0.0011, 12)
        tube("pencil_lead", b + d * 0.013, b + d * 0.017, 0.0011, "ink", 0.0003, 8)
        tube("pencil_cap", a - d * 0.010, a, 0.0038, "gold", sides=12)
    rng = random.Random(6)
    for i in range(7):  # paper clips
        c, a = Vector((-0.765 + rng.uniform(-0.018, 0.018), 0.075 + rng.uniform(-0.014, 0.014), TOP + 0.0012)), rng.uniform(0, 6)
        rot = Matrix.Rotation(a, 3, "Z")
        path("clip", [c + rot @ Vector((u, v, 0.0004 * k)) for k, (u, v) in enumerate(((0.004, -0.003), (0.010, -0.003), (0.012, 0), (0.010, 0.003), (-0.010, 0.003), (-0.012, 0.0005), (-0.010, -0.002), (0.007, -0.002), (0.008, 0), (0.007, 0.0016), (-0.006, 0.0016)))], 0.00045, "steel")


def build():
    for part in (papers, dates, engineering, cozy, study):
        part()
