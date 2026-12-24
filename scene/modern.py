"""The modern pieces: hidden LED light, slim lamp, laptop, tablet, organizer, robot arm, candle, vase, incense."""
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

import layout as L
import materials
from shapes import add, ball, box, lathe, path, tube

TOP, SILL = L.DESK["top"], L.SILL_TOP
PLC_SCALE = 1.15  # a little larger than life, so its name can be read from here
PLC_SIZE = tuple(v * PLC_SCALE for v in (0.1922, 0.1541, 0.0427))


def item(name):
    return L.ITEMS[name].center, L.ITEMS[name].size


def light(name, kind, where, energy, color, size, aim=None):
    d = bpy.data.lights.new(name, kind)
    d.energy, d.color, d.shadow_soft_size = energy, color, size
    o = bpy.data.objects.new(name, d)
    o.location = where
    if aim is not None:
        o.rotation_mode, o.rotation_quaternion = "QUATERNION", Vector(aim).to_track_quat("-Z", "Y")
    bpy.context.collection.objects.link(o)
    return d


def strip(name, center, length, aim, energy, wide=0.02, color=(1.0, 0.56, 0.25)):
    """A hidden LED strip along X. You see its glow, never the strip."""
    d = light(name, "AREA", center, energy, color, 0, aim)
    d.shape, d.size, d.size_y = "RECTANGLE", length, wide
    o = bpy.data.objects[name]
    x, z = Vector((1, 0, 0)), -Vector(aim).normalized()
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Matrix((x, z.cross(x), z)).transposed().to_quaternion()
    o.visible_camera = o.visible_glossy = False


def led():
    wall, (sx0, sx1), (dx0, dx1) = L.ROOM["wall_y"], L.SHELF["x"], L.DESK["x"]
    strip("led_desk", (-0.70, wall - 0.012, TOP + 0.012), 0.62, (0, 0.30, 1), 5.2, 0.012)  # washes up the brick behind the desk
    strip("led_desk_right", (0.55, wall - 0.075, TOP + 0.004), 1.9, (0, 0.5, 1), 2.6, 0.012)
    for i, z in enumerate(L.SHELF["boards"][1:]):  # under each shelf board, lighting the books
        strip(f"led_shelf_{i}", ((sx0 + sx1) / 2, L.SHELF["y"][0] + 0.035, z - 0.006), sx1 - sx0 - 0.05, (0, 0.85, -1), 5.0, 0.012)
    d = light("led_side", "AREA", (sx1 + 0.018, wall - 0.05, 1.50), 3.2, (1.0, 0.56, 0.25), 0, (1, 0.55, 0))  # glow from behind the shelf edge
    d.shape, d.size, d.size_y = "RECTANGLE", 0.012, 1.1
    bpy.data.objects["led_side"].visible_camera = False
    for name, where, aim, energy, size in (("fill_left", (-1.3, -1.7, 2.3), (-0.1, 1.0, -0.42), 4.2, 1.5), ("fill_right", (1.5, -1.8, 2.1), (-0.18, 1.0, -0.62), 6.5, 1.3)):
        light(name, "AREA", where, energy, (1.0, 0.58, 0.31), 0, aim).size = size
        bpy.data.objects[name].visible_glossy = False


def lamp():
    """One thin line of black metal that bends over the desk, with a warm light bar at its end."""
    (bx, by, _), (bs, _, bh) = item("lamp_base")
    (hx, hy, hz), (hs, _, _) = item("lamp_head")
    lathe("lamp_base", (bx, by, TOP), [(0.001, 0), (bs / 2, 0), (bs / 2, bh - 0.003), (bs / 2 - 0.003, bh), (0.001, bh)], "black_metal", 64)
    lathe("lamp_ring", (bx, by, TOP), [(bs / 2 + 0.0008, bh * 0.35), (bs / 2 + 0.0008, bh * 0.55)], "brushed_brass", 64)
    end = Vector((hx, hy, hz + 0.022))
    points = L.lamp_arm()
    path("lamp_arm", points, 0.0052, "black_metal")
    along = Vector((0.93, -0.37, 0)).normalized()
    turn = math.atan2(along.y, along.x)
    box("lamp_bar", (hx, hy, hz + 0.010), (hs * 0.98, 0.026, 0.013), "black_metal", 0.004, (0, 0, turn))
    box("lamp_trim", (hx, hy, hz + 0.0175), (hs * 0.98, 0.010, 0.0025), "brushed_brass", 0.0008, (0, 0, turn))
    b = box("lamp_glow", (hx, hy, hz + 0.0028), (hs * 0.93, 0.017, 0.0020), "led_bar", 0, (0, 0, turn))
    b.visible_diffuse = b.visible_shadow = False
    ball("lamp_joint", end, (0.018,) * 3, "brushed_brass", 2)
    aim = (Vector(L.ITEMS["quran"].center) - Vector((hx, hy, hz))).normalized() * 0.75 + Vector((0, 0, -0.62))
    d = light("lamp", "AREA", (hx, hy, hz), 9.5, (1.0, 0.71, 0.43), 0, aim)
    d.shape, d.size, d.size_y = "RECTANGLE", hs * 0.9, 0.03
    bpy.data.objects["lamp"].visible_camera = False


def laptop():
    (x, y, _), (w, depth, tall) = item("laptop")
    turn, front = 0.10, y - depth / 2 + 0.02
    rot = Matrix.Rotation(turn, 3, "Z")

    def at(a, e, h):
        return Vector((x, front, TOP)) + rot @ Vector((a, e, h))

    d, back = 0.215, 0.205
    box("laptop_base", at(0, d / 2, 0.0085), (w, d, 0.0125), "aluminium", 0.004, (0, 0, turn))
    box("laptop_well", at(0, d * 0.60, 0.0149), (w * 0.88, d * 0.50, 0.0006), "matte_dark", 0.002, (0, 0, turn)), box("laptop_pad", at(0, d * 0.17, 0.0150), (w * 0.33, d * 0.27, 0.0006), "robot_grey", 0.002, (0, 0, turn))
    for r in range(5):
        n = 14 if r else 14
        for c in range(n):
            if r == 4 and 3 < c < 9:
                continue
            box("laptop_key", at((c - 6.5) * w * 0.0615, d * (0.82 - r * 0.108), 0.0162), (w * 0.053, d * 0.090, 0.0016), "keys", 0.0008, (0, 0, turn))
    box("laptop_key", at(-0.004, d * 0.388, 0.0162), (w * 0.30, d * 0.090, 0.0016), "keys", 0.0008, (0, 0, turn))
    lean = math.radians(20)
    up, out = Vector((0, math.sin(lean), math.cos(lean))), Vector((0, -math.cos(lean), math.sin(lean)))

    def screen(a, h, o=0.0):
        p = up * h + out * o
        return at(a, back + p.y, 0.0150 + p.z)

    lid = [screen(a * w / 2, h, o) for o in (0.0, -0.006) for a, h in ((-1, 0), (1, 0), (1, tall - 0.012), (-1, tall - 0.012))]
    add("laptop_lid", lid, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], "matte_dark", bevel=0.002)
    m = 0.006
    s = add("laptop_screen", [screen(a * (w / 2 - m), h, 0.0006) for a, h in ((-1, 0.010), (1, 0.010), (1, tall - 0.012 - m), (-1, tall - 0.012 - m))], [(0, 1, 2, 3)], "laptop_screen", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    s.visible_shadow = False
    tube("laptop_hinge", at(-w * 0.40, back, 0.0145), at(w * 0.40, back, 0.0145), 0.0045, "matte_dark")
    (mx, my, _), (mw, ml, mh) = item("mouse")
    n, rows, verts, faces = 28, 9, [], []  # low shell, broad at the palm, with two buttons and a wheel
    for j in range(rows + 1):
        k = j / rows
        for i in range(n):
            a = 2 * math.pi * i / n
            c, d = math.cos(a), math.sin(a)
            r = (1 - k ** 2.6) ** 0.5 if k < 1 else 0.0
            px = mw / 2 * r * math.copysign(abs(c) ** 0.80, c) * (1 - 0.07 * d)
            py = ml / 2 * r * math.copysign(abs(d) ** 0.86, d)
            verts.append((px, py, mh * 0.94 * k ** 0.92 * (0.80 - 0.32 * py / (ml / 2)) + 0.0015))
    for j in range(rows):
        for i in range(n):
            faces.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    add("mouse", verts, faces, "matte_cream", (mx, my, TOP), (0, 0, -0.10), smooth=True)

    def shell(e):
        return TOP + mh * 0.94 * (0.80 - 0.32 * e / (ml / 2)) * (1 - 0.30 * (abs(e) / (ml / 2)) ** 2.4)

    for i in range(9):  # seam between the buttons
        e0, e1 = ml * (0.04 + i * 0.045), ml * (0.04 + (i + 1) * 0.045)
        tube("mouse_seam", (mx + e0 * 0.10, my + e0, shell(e0) + 0.0012), (mx + e1 * 0.10, my + e1, shell(e1) + 0.0012), 0.0007, "matte_dark", sides=6)
    e = ml * 0.25
    tube("mouse_wheel", (mx + e * 0.1 - 0.0035, my + e, shell(e) - 0.0015), (mx + e * 0.1 + 0.0035, my + e, shell(e) - 0.0015), 0.0062, "matte_dark", sides=20)


def tablet():
    (x, y, _), (w, h, t) = item("tablet")
    turn = -0.13
    w, h = w * 0.88, h * 0.92
    box("tablet", (x, y, TOP + t / 2), (w, h, t), "matte_dark", 0.004, (0, 0, turn))
    rot = Matrix.Rotation(turn, 3, "Z")
    c = Vector((x, y, TOP + t + 0.0003))
    s = add("tablet_screen", [c + rot @ Vector((a * (w / 2 - 0.007), b * (h / 2 - 0.008), 0)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], "tablet_screen", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    s.visible_shadow = False
    a, b = c + rot @ Vector((w * 0.30, -h * 0.30, 0.0052)), c + rot @ Vector((w * 0.02, h * 0.34, 0.0052))
    d = (b - a).normalized()
    tube("stylus", a, b, 0.0042, "matte_cream"), tube("stylus_tip", b, b + d * 0.012, 0.0040, "robot_grey", 0.0008)


def writing():
    (x, y, _), (w, d, h) = item("leather_notebook")
    turn = 0.14
    rot = Matrix.Rotation(turn, 3, "Z")
    c = Vector((x, y, TOP))
    w, d = w * 0.92, d * 0.90
    box("leather_cover", c + Vector((0, 0, 0.0010)), (w, d, 0.0020), "leather_brown", 0.0008, (0, 0, turn)), box("leather_pages", c + Vector((0, 0, h / 2)), (w - 0.006, d - 0.006, h - 0.004), "page_edge", 0.0008, (0, 0, turn))
    box("leather_cover", c + Vector((0, 0, h - 0.0010)), (w, d, 0.0020), "leather_brown", 0.0008, (0, 0, turn)), box("leather_band", c + rot @ Vector((w * 0.36, 0, h + 0.0004)), (0.0055, d + 0.001, 0.0012), "matte_dark", 0.0003, (0, 0, turn))
    a, b = c + rot @ Vector((-w * 0.40, d * 0.40, h + 0.0062)), c + rot @ Vector((w * 0.24, d * 0.26, h + 0.0062))
    u = (b - a).normalized()
    tube("fountain_pen", a, a.lerp(b, 0.52), 0.0056, "black"), tube("fountain_ring", a.lerp(b, 0.52), a.lerp(b, 0.56), 0.0059, "brushed_brass"), tube("fountain_cap", a.lerp(b, 0.56), b, 0.0061, "black"), ball("fountain_end", b, (0.0118,) * 3, "brushed_brass", 2)
    tube("fountain_clip", a.lerp(b, 0.66) + Vector((0, 0, 0.0068)), b + Vector((0, 0, 0.0068)), 0.0010, "brushed_brass"), ball("fountain_end", a, (0.0108,) * 3, "black", 2)
    tube("fountain_tail", a, a - u * 0.004, 0.0050, "brushed_brass", 0.0035)


def organizer():
    (x, y, _), (w, d, _) = item("organizer")
    h, t = 0.085, 0.006
    for a, b, sx, sy, tall in ((-1, 0, t, d, h), (1, 0, t, d, h * 0.62), (0, 1, w, t, h), (0, -1, w, t, h * 0.62)):
        box("organizer", (x + a * (w - t) / 2, y + b * (d - t) / 2, TOP + tall / 2), (sx, sy, tall), "walnut", 0.0015)
    box("organizer", (x - w * 0.08, y, TOP + h * 0.42), (t, d - t, h * 0.84), "walnut", 0.001), box("organizer", (x, y, TOP + 0.003), (w - t, d - t, 0.006), "walnut", 0)
    rng = random.Random(8)
    for i in range(7):
        lo = Vector((x - w * 0.42 + i * 0.0095, y + rng.uniform(-0.02, 0.02), TOP + 0.008))
        hi = lo + Vector((rng.uniform(-0.012, 0.016), rng.uniform(-0.012, 0.018), rng.uniform(0.135, 0.170)))
        u = (hi - lo).normalized()
        tube("pencil", lo, hi, 0.0036, ("matte_dark", "matte_cream", "pencil_a", "pencil_b")[i % 4], sides=6, smooth=False)
        tube("pencil_wood", hi, hi + u * 0.012, 0.0036, "paper", 0.0011, 12), tube("pencil_lead", hi + u * 0.012, hi + u * 0.016, 0.0011, "ink", 0.0003, 8)
    box("organizer_cards", (x + w * 0.20, y + 0.012, TOP + 0.052), (0.075, 0.018, 0.085), "mat_board", 0.0005, (0.12, 0, 0)), box("organizer_box", (x + w * 0.22, y - 0.024, TOP + 0.028), (0.062, 0.036, 0.044), "matte_dark", 0.003)


def robot_arm():
    """A small six-axis arm, posed as if it is thinking."""
    (x, y, _), _ = item("robot_arm")
    p = [Vector((x, y, TOP + h)) + Vector(o) for o, h in (((0, 0, 0), 0.0), ((0, 0, 0), 0.052), ((-0.034, 0.010, 0), 0.138), ((0.030, -0.018, 0), 0.196), ((0.062, -0.030, 0), 0.168), ((0.064, -0.031, 0), 0.146))]
    first = set(bpy.data.objects)

    def moves_with(bone):
        """Everything made since the last call turns with this joint. 0 stands still."""
        for o in set(bpy.data.objects) - first:
            o["bone"] = bone
        first.update(bpy.data.objects)

    lathe("robot_foot", p[0], [(0.001, 0), (0.042, 0), (0.042, 0.007), (0.034, 0.010), (0.030, 0.024), (0.026, 0.030), (0.026, 0.040), (0.001, 0.042)], "robot_grey", 40)
    side = Vector((0.33, 0.94, 0)).normalized()
    moves_with(0)
    for k, (a, b, r0, r1, r, w) in enumerate(((p[1], p[2], 0.0150, 0.0125, 0.0215, 0.030), (p[2], p[3], 0.0125, 0.0095, 0.0180, 0.026), (p[3], p[4], 0.0085, 0.0070, 0.0135, 0.021))):
        tube("robot_link", a, b, r0, "robot_orange", r1, 24)
        tube("robot_joint", a - side * w, a + side * w, r, "robot_orange", sides=28), tube("robot_cap", a - side * (w + 0.0022), a + side * (w + 0.0022), r * 0.62, "robot_grey", sides=24)
        moves_with(k + 1)
    q, r, w = p[4], 0.0100, 0.017
    tube("robot_joint", q - side * w, q + side * w, r, "robot_orange", sides=28), tube("robot_cap", q - side * (w + 0.0022), q + side * (w + 0.0022), r * 0.62, "robot_grey", sides=24)
    tube("robot_wrist", p[4], p[5], 0.0062, "robot_grey")
    for s in (-1, 1):
        a = p[5] + side * 0.009 * s
        tube("robot_finger", p[5], a + Vector((0, 0, -0.006)), 0.0026, "aluminium", sides=8), tube("robot_finger", a + Vector((0, 0, -0.006)), a + Vector((0, 0, -0.026)) - side * 0.003 * s, 0.0024, "aluminium", 0.0014, 8)
    moves_with(4)
    path("robot_cable", [p[1] + side * 0.02, (p[1] + p[2]) / 2 + side * 0.032 + Vector((-0.02, 0, 0)), p[2] + side * 0.026], 0.0017, "matte_dark")
    moves_with(1)
    path("robot_cable", [p[2] + side * 0.026, (p[2] + p[3]) / 2 + side * 0.022 + Vector((0, 0, 0.020)), p[3] + side * 0.018], 0.0017, "matte_dark")
    moves_with(2)
    return p, side


def plc():
    """The user's own compact PLC, clipped on a short rail so its face looks at us, with a USB cable to the laptop."""
    file = Path(__file__).resolve().parents[1] / "assets/models/plc/plc.npz"
    if not file.exists():  # the 3D model is not published. Without it that place on the desk stays empty.
        print("no PLC model, its place stays empty", flush=True)
        return None
    (x, y, _), (w, _, _) = item("plc")
    lean, turn = math.radians(14), Matrix.Rotation(-0.13, 3, "Z")
    up, out = Vector((0, math.sin(lean), math.cos(lean))), Vector((0, -math.cos(lean), math.sin(lean)))
    size = PLC_SIZE

    def at(a, h, o):
        """a: along the case from its left edge, h: up its face, o: out of its back plate. Meters, in the case's own directions."""
        return Vector((x, y + 0.012, TOP + 0.034)) + turn @ (Vector((a - size[0] / 2, 0, 0)) + up * h + out * o)

    data = np.load(file)
    for k in data:
        if k.startswith("v_"):
            add("plc_case", [at(*v) for v in (data[k] * PLC_SCALE).tolist()], data["f_" + k[2:]].tolist(), materials.device(k[2:]))
    # the rail and its holder
    for h in (0.0605, 0.0905):
        lo, hi = [], []
        for a in (-0.012, size[0] + 0.012):
            lo += [at(a, h - 0.004, -0.0005), at(a, h + 0.004, -0.0005)]
            hi += [at(a, h - 0.004, -0.0020), at(a, h + 0.004, -0.0020)]
        add("plc_rail", lo + hi, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 2, 6, 4), (1, 5, 7, 3), (0, 4, 5, 1), (2, 3, 7, 6)], "aluminium")
    for a in (0.012, size[0] - 0.012):
        foot, head = at(a, 0.0, -0.016), at(a, 0.100, -0.008)
        tube("plc_post", Vector((foot.x, foot.y, TOP + 0.010)), head, 0.0042, "black_metal")
        tube("plc_post", at(a, 0.0755, -0.012), at(a, 0.0755, -0.001), 0.0050, "brushed_brass")
    box("plc_foot", (x, y + 0.026, TOP + 0.006), (w * 0.96, 0.078, 0.012), "walnut", 0.002, (0, 0, -0.13))
    # USB: out of the bottom of the case, over the desk, into the side of the laptop
    (lx, ly, _), (lw, ld, _) = item("laptop")
    socket = at(0.1055 * PLC_SCALE, -0.001, 0.0205 * PLC_SCALE)
    plug = Vector((lx, ly - ld / 2 + 0.02, TOP)) + Matrix.Rotation(0.10, 3, "Z") @ Vector((lw / 2, 0.118, 0.0088))
    side = Matrix.Rotation(0.10, 3, "Z") @ Vector((1, 0, 0))
    tube("plc_plug", socket + up * 0.004, socket - up * 0.017, 0.0044, "matte_dark", sides=12), tube("plc_plug", plug - side * 0.002, plug + side * 0.022, 0.0046, "matte_dark", sides=12)
    z = TOP + 0.0022
    path("plc_cable", [socket - up * 0.016, socket - up * 0.026 - Vector((0, 0.006, 0)), Vector((socket.x - 0.012, socket.y - 0.016, z)), Vector((0.335, 0.372, z)), Vector((0.268, 0.330, z)), Vector((0.232, 0.255, z)),
                       Vector((0.190, 0.208, z)), Vector((0.120, 0.196, z)), Vector((0.070, 0.176, z)), plug + side * 0.040 - Vector((0, 0, 0.004)), plug + side * 0.020], 0.0021, "matte_dark")
    for k, mat in enumerate(("wire_red", "plastic_dark")):  # its 24 V supply comes from behind
        s = at(0.004, 0.112 - k * 0.009, 0.014)
        path("plc_power", [s, s + Vector((-0.022, 0.004, -0.002)), s + Vector((-0.036, 0.020, -0.050)), Vector((s.x - 0.030, s.y + 0.050, TOP + 0.003)), Vector((s.x - 0.010 + k * 0.006, 0.560, TOP + 0.003)), Vector((s.x + 0.12, 0.590 + k * 0.004, TOP + 0.003))], 0.0013, mat)
    return at


def sill_items():
    (x, y, z), (s, _, h) = item("candle")
    r, base = s / 2 * 0.95, (x, y, SILL)
    lathe("candle_wax", base, [(0.001, 0.004), (r * 0.90, 0.004), (r * 0.90, h * 0.58), (r * 0.5, h * 0.565), (0.001, h * 0.56)], "wax", 40)
    lathe("candle_jar", base, [(0.001, 0), (r * 0.94, 0), (r, 0.003), (r, h), (r * 0.95, h), (r * 0.93, 0.005)], "tea_glass", 48).visible_shadow = False
    f = lathe("candle_flame", (x, y, SILL + h * 0.62), [(0.0004, 0), (0.0036, 0.004), (0.0044, 0.008), (0.0030, 0.015), (0.0012, 0.022), (0.0003, 0.027)], "flame", 16)
    f.visible_shadow = f.visible_diffuse = False
    box("candle_label", (x, y - r - 0.0004, SILL + h * 0.34), (r * 0.9, 0.0006, h * 0.30), "mat_board", 0)
    light("candle", "POINT", (x, y - 0.002, SILL + h * 0.80), 1.1, (1.0, 0.52, 0.20), 0.007)
    (x, y, _), (w, _, _) = item("incense")
    box("incense_tray", (x, y, SILL + 0.004), (w * 0.95, 0.032, 0.008), "matte_dark", 0.003), ball("incense_ash", (x + 0.012, y, SILL + 0.008), (0.040, 0.012, 0.004), "matte_cream", 2)
    a, b = Vector((x - w * 0.34, y, SILL + 0.008)), Vector((x + w * 0.42, y, SILL + 0.072))
    tube("incense_stick", a, b, 0.0011, "stem", sides=8), ball("incense_tip", b, (0.0032,) * 3, "led_red", 1)
    look = (Vector(L.CAMERA["pos"]) - b).normalized()
    right = Vector((0, 0, 1)).cross(look).normalized()
    s = add("incense_smoke", [b + right * a2 * 0.075 + Vector((0, 0, e * 0.42)) for a2, e in ((-1, 0), (1, 0), (1, 1), (-1, 1))], [(0, 1, 2, 3)], "incense", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    s.visible_shadow = s.visible_diffuse = s.visible_glossy = False
    (x, y, _), (w, _, h) = item("vase")
    r, base = w / 2, (x, y, SILL)
    lathe("vase", base, [(0.001, 0), (r * 0.52, 0), (r * 0.70, 0.010), (r * 0.94, 0.040), (r * 0.98, 0.066), (r * 0.80, 0.094), (r * 0.40, 0.112), (r * 0.26, 0.124), (r * 0.27, 0.140), (r * 0.22, 0.140), (r * 0.20, 0.120), (0.001, 0.112)], "matte_cream", 56)
    from desk_items import leaves as grow
    rng, dried = random.Random(17), []
    for i in range(7):
        a = i * 2.4
        p, d, pts = Vector((x, y, SILL + 0.128)), Vector((math.cos(a) * 0.20, math.sin(a) * 0.12, 1)).normalized(), []
        for k in range(8):
            pts.append(p.copy())
            p = p + d * (h - 0.135) * rng.uniform(0.82, 1.0) / 7.4
            d = (d + Vector((math.cos(a) * 0.045, math.sin(a) * 0.02, 0))).normalized()
            if k > 2:
                for s in (-1, 1):
                    dried.append((pts[-1], (math.cos(a + s * 1.3) * 0.7, math.sin(a + s * 1.3) * 0.5, 0.75), rng.uniform(0.024, 0.036), rng.uniform(0.007, 0.011), 0.3))
        path("vase_stem", pts, 0.0008, "stem")
    grow("vase_leaves", "dried", dried)


def keep_clean():
    """No lamp may show up as a bare reflection in the window glass."""
    skip = bpy.data.collections.new("skip_glass")
    for o in bpy.data.objects:
        if o.name.startswith("glass_"):
            skip.objects.link(o)
    for entry in skip.collection_objects:
        entry.light_linking.link_state = "EXCLUDE"
    for name in ("lamp", "candle", "fill_left", "fill_right"):
        bpy.data.objects[name].light_linking.receiver_collection = skip


def build():
    for part in (led, lamp, laptop, tablet, writing, organizer, robot_arm, plc, sill_items):
        part()
