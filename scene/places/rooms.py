"""The rooms from which the places are seen. blender -b -P rooms.py -- PLACE OUT.npz WIDTH SAMPLES
Everything stands on the same table and is seen by the same camera as the desk."""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import desk_items  # noqa: E402
import extras  # noqa: E402
import layout as L  # noqa: E402
import lights  # noqa: E402
import materials as M  # noqa: E402
import tabletop  # noqa: E402
from shapes import add, ball, box, lathe, path, tube  # noqa: E402

TOP, WALL = L.DESK["top"], L.ROOM["wall_y"]


def pages():
    """White paper: the program prints the pages of the day on it."""
    for side in ("right", "left"):
        M._made[f"mushaf_{side}"] = M._plain(f"mushaf_{side}", (0.78, 0.76, 0.70), 0.75)


def photo(name, *args, **more):
    """A photographed surface as it is, without the brush strokes that the painted desk has."""
    if name not in M._made:
        m = M._made[name] = M._photo(name, *args, **more)
        n, b = m.node_tree.nodes, m.node_tree.nodes["Principled BSDF"]
        clean = next(k for k in n if k.type == "MIX" and k.blend_type == "MULTIPLY" and k.inputs[6].is_linked and k.inputs[6].links[0].from_node.type == "HUE_SAT")
        m.node_tree.links.new(clean.outputs[2], b.inputs["Base Color"])
    return name


def plain(name, color, rough=0.5, metal=0.0, **more):
    if name not in M._made:
        M._made[name] = M._plain(name, color, rough, metal, **more)
    return name


def cloth(name, color, through=0.35, see=0.0):
    """Woven cloth that lets light through. `see`: how much one can look through it."""
    if name in M._made:
        return name
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    out = n["Material Output"]
    n.remove(n["Principled BSDF"])
    a, b, mix = n.new("ShaderNodeBsdfDiffuse"), n.new("ShaderNodeBsdfTranslucent"), n.new("ShaderNodeMixShader")
    wave, bump, co = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeBump"), n.new("ShaderNodeTexCoord")
    wave.inputs["Scale"].default_value, wave.inputs["Detail"].default_value, bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 420, 2, 0.35, 0.001
    link(co.outputs["Object"], wave.inputs["Vector"]), link(wave.outputs["Fac"], bump.inputs["Height"])
    for s in (a, b):
        s.inputs["Color"].default_value = (*color, 1)
        link(bump.outputs[0], s.inputs["Normal"])
    mix.inputs[0].default_value = through
    link(a.outputs[0], mix.inputs[1]), link(b.outputs[0], mix.inputs[2])
    last = mix
    if see:
        t, mix2 = n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeMixShader")
        mix2.inputs[0].default_value = see
        link(mix.outputs[0], mix2.inputs[1]), link(t.outputs[0], mix2.inputs[2])
        last = mix2
    link(last.outputs[0], out.inputs["Surface"])
    M._made[name] = m
    return name


def curtain(name, x0, x1, y, z0, z1, folds, deep, mat, seed=1, gather=0.0):
    rng, nx, nz = random.Random(seed), folds * 14, 26
    phase = [rng.uniform(-0.5, 0.5) for _ in range(folds + 2)]
    verts, faces = [], []
    for j in range(nz + 1):
        v = j / nz
        for i in range(nx + 1):
            u = i / nx * folds
            k = int(u)
            wide = 1 - gather * math.sin(math.pi * min(1, v * 1.25)) ** 2
            x = x0 + (x1 - x0) * (i / nx) * wide + 0.010 * math.sin(v * 5 + phase[k] * 6)
            fold = math.sin(2 * math.pi * u + 0.5 * math.sin(v * 3 + phase[k] * 4))
            verts.append((x, y + deep * (0.75 + 0.25 * v) * fold * (1 + 0.35 * phase[k]) + 0.012 * math.sin(v * 7 + u), z0 + (z1 - z0) * v))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    return add(name, verts, faces, mat, smooth=True)


def shell(x, z, wall_mat, sill_mat, frame_mat, posts=(), thick=0.16):
    """Four walls, a ceiling and one large window opening from x[0] to x[1] and z[0] to z[1]."""
    (rx0, rx1), rz, y = L.ROOM["x"], L.ROOM["z"][1], WALL
    rx0, rx1 = min(rx0, x[0] - 0.3), max(rx1, x[1] + 0.3)
    for a, b, c, d in ((rx0, x[0], 0, rz), (x[1], rx1, 0, rz), (x[0], x[1], 0, z[0]), (x[0], x[1], z[1], rz)):
        if b > a and d > c:
            box("room_wall", ((a + b) / 2, y + thick / 2, (c + d) / 2), (b - a, thick, d - c), wall_mat, 0)
    for u in (rx0 - 0.05, rx1 + 0.05):
        box("room_side", (u, -1.2, rz / 2), (0.1, 4.0, rz), wall_mat, 0)
    box("room_ceiling", (0, -1.2, rz + 0.05), (6, 4.2, 0.1), wall_mat, 0)
    box("room_back", (0, -3.2, rz / 2), (6, 0.1, rz), wall_mat, 0)
    box("room_floor", (0, -1.2, -0.05), (6, 4.2, 0.1), "walnut", 0)
    box("window_sill", ((x[0] + x[1]) / 2, y + thick / 2 - 0.03, z[0] - 0.012), (x[1] - x[0] + 0.04, thick + 0.10, 0.024), sill_mat, 0.004)
    f, yy = 0.034, y + thick - 0.03
    for u in (x[0] + f / 2, x[1] - f / 2):
        box("window_frame", (u, yy, sum(z) / 2), (f, 0.06, z[1] - z[0]), frame_mat, 0.004)
    for v in (z[0] + f / 2, z[1] - f / 2):
        box("window_frame", (sum(x) / 2, yy, v), (x[1] - x[0], 0.06, f), frame_mat, 0.004)
    for u in posts:
        box("window_frame", (u, yy, sum(z) / 2), (0.026, 0.05, z[1] - z[0]), frame_mat, 0.004)


def table_wood():
    photo("table_wood", "walnut_veneer_02", 0.9, (0.62, 0.45, 0.31), 0.95, 0.95, (0.25, 0.45), 0.25, 0.10)


def table(mat, x=(-1.95, 1.95), y=(-0.70, 0.66), thick=0.045):
    if mat == "table_wood":
        table_wood()
    box("table", (sum(x) / 2, sum(y) / 2, TOP - thick / 2), (x[1] - x[0], y[1] - y[0], thick), mat, 0.006)


def shade_lamp(x, y, base, shade, high=0.46, r=0.135):
    """A bedside lamp with a cloth shade."""
    lathe("room_lamp_foot", (x, y, TOP), [(0.001, 0), (0.062, 0), (0.064, 0.008), (0.050, 0.018), (0.034, 0.036), (0.052, 0.085), (0.058, 0.13), (0.044, 0.18), (0.016, 0.205), (0.009, 0.222), (0.009, high - 0.12)], base, 72)
    z0, z1 = TOP + high - 0.20, TOP + high
    lathe("room_lamp_shade", (x, y, 0), [(r, z0), (r * 0.72, z1)], shade, 96)
    lathe("room_lamp_hem", (x, y, 0), [(r + 0.0012, z0 - 0.001), (r + 0.0012, z0 + 0.008), (r - 0.001, z0 + 0.008)], base, 96)
    d = bpy.data.lights.new("lamp_bulb", "POINT")
    d.energy, d.color, d.shadow_soft_size = 6.0, (1.0, 0.70, 0.42), 0.028
    o = bpy.data.objects.new("lamp_bulb", d)
    o.location = (x, y, TOP + high - 0.115)
    bpy.context.scene.collection.objects.link(o)


def room_light(energy, where=(0.25, -0.75, 2.45), wide=0.9):
    """The quiet ceiling light of the room, so that the mushaf can be read."""
    d = bpy.data.lights.new("lamp_room", "AREA")
    d.energy, d.color, d.size = energy, (1.0, 0.76, 0.52), wide
    o = bpy.data.objects.new("lamp_room", d)
    o.location = where
    o.visible_glossy = False
    bpy.context.scene.collection.objects.link(o)


def glass_of_water(x, y, r=0.033, h=0.105):
    lathe("cup_glass", (x, y, TOP), [(0.001, 0.0005), (r * 0.82, 0.0005), (r * 0.86, 0.004), (r, h), (r - 0.0014, h), (r * 0.82, 0.009), (0.001, 0.008)], "glass", 72)
    lathe("cup_water", (x, y, TOP), [(0.001, 0.0085), (r * 0.81, 0.0095), (r * 0.945, h * 0.68), (0.001, h * 0.68)], "water", 72)


def rug(x, y, turn, colors, w=0.34, d=0.24):
    """A prayer rug, folded, with its fringe."""
    main, line = colors
    for i in range(4):
        box("rug_fold", (x + 0.004 * (-1) ** i, y + 0.003 * i, TOP + 0.009 + i * 0.0165), (w - 0.006 * i, d - 0.004 * i, 0.0155), main, 0.007, (0, 0, turn))
    c, s = math.cos(turn), math.sin(turn)
    z = TOP + 0.009 + 3 * 0.0165 + 0.0079
    for k, t in ((0.84, 0.010), (0.70, 0.004)):
        for a in (-1, 1):
            u, v = a * (w - 0.018) * k / 2, a * (d - 0.012) * k / 2
            box("rug_line", (x + 0.004 * -1 + u * c, y + 0.009 + u * s, z), (t, (d - 0.012) * k, 0.0012), line, 0.0004, (0, 0, turn))
            box("rug_line", (x - 0.004 - v * s, y + 0.009 + v * c, z), ((w - 0.018) * k, t, 0.0012), line, 0.0004, (0, 0, turn))


def hotel(place):
    makkah, aqsa = place == "makkah", place == "aqsa"
    plain("room_paint", (0.62, 0.56, 0.47) if makkah else (0.63, 0.57, 0.46) if aqsa else (0.60, 0.58, 0.50), 0.8)
    if aqsa:
        photo("olive_wood", "walnut_veneer_02", 0.35, (0.95, 0.68, 0.36), 1.75, 1.05, (0.30, 0.50), 0.2, 0.15), plain("tt_blue_glaze", (0.018, 0.075, 0.235), 0.14, 0.0, Coat_Weight=0.9)
    plain("frame_bronze", (0.10, 0.075, 0.05), 0.35, 0.8)
    plain("marble_plain", (0.72, 0.67, 0.60), 0.18, 0.0, Coat_Weight=0.4)
    plain("ceramic", (0.62, 0.58, 0.50) if makkah else (0.018, 0.075, 0.235) if aqsa else (0.045, 0.16, 0.12), 0.16, 0.0, Coat_Weight=0.8)
    plain("rug_main", (0.028, 0.10, 0.070) if makkah else (0.23, 0.030, 0.034), 0.95)
    plain("rug_edge", (0.60, 0.42, 0.17), 0.8)
    cloth("drape", (0.44, 0.33, 0.20) if makkah else (0.30, 0.050, 0.042) if aqsa else (0.075, 0.17, 0.12), 0.16)
    cloth("sheer", (0.86, 0.83, 0.77), 0.5, 0.42)
    cloth("shade", (0.62, 0.50, 0.34), 0.30)
    photo("table_wood", "walnut_veneer_02", 0.9, (0.62, 0.45, 0.31), 0.95, 0.95, (0.25, 0.45), 0.25, 0.10)
    x, z = (-1.42, 1.62), (0.80, 2.62)
    shell(x, z, "room_paint", "marble_plain", "frame_bronze", (0.10,) if False else ())
    table("table_wood")
    room_light(16)
    curtain("drape_left", -1.62, -1.10, 0.60, 0.55, 2.68, 7, 0.030, "drape", 3)
    curtain("drape_right", 1.46 if aqsa else 1.36, 1.86, 0.60, 0.55, 2.68, 7, 0.030, "drape", 5)
    curtain("sheer_left", -1.36, -1.10 if aqsa else -0.92, 0.655, 0.80, 2.66, 9, 0.016, "sheer", 8)
    curtain("sheer_right", 1.36 if aqsa else 1.18, 1.52 if aqsa else 1.50, 0.655, 0.80, 2.66, 7, 0.016, "sheer", 9)
    tube("rail", (-1.8, 0.62, 2.66), (1.9, 0.62, 2.66), 0.012, "brushed_brass")
    desk_items.quran()
    desk_items.misbaha()
    extras.dates()
    glass_of_water(-0.395, -0.075)
    shade_lamp(-0.80, 0.36, "ceramic", "shade")
    if not aqsa:
        rug(1.06, 0.10, -0.12, ("rug_main", "rug_edge"))


def terrace():
    """An upper terrace of the Casbah: whitewashed parapet, iron railing, a tiled table."""
    plain("room_lime", (0.80, 0.77, 0.70), 0.9)
    plain("iron", (0.020, 0.022, 0.025), 0.45, 0.6)
    plain("rug_main", (0.23, 0.030, 0.034), 0.95), plain("rug_edge", (0.60, 0.42, 0.17), 0.8)
    plain("leaf_vine", (0.050, 0.115, 0.030), 0.5), plain("petal", (0.55, 0.030, 0.20), 0.6), plain("petal_light", (0.66, 0.10, 0.32), 0.6), plain("stem", (0.10, 0.065, 0.035), 0.9)
    plain("orange", (0.70, 0.22, 0.020), 0.42), plain("coffee", (0.022, 0.010, 0.005), 0.1), plain("cup", (0.70, 0.69, 0.66), 0.15, 0.0, Coat_Weight=0.8), plain("cup_line", (0.03, 0.10, 0.24), 0.2)
    cloth("linen", (0.86, 0.83, 0.76), 0.5)
    # floor, side walls that end at the parapet, an awning of linen above
    box("room_floor", (0, -0.6, -0.05), (6, 5.0, 0.1), "clay", 0)
    box("room_parapet", (0, 1.60, 0.31), (6.0, 0.20, 0.62), "room_lime", 0.02)
    box("room_cap", (0, 1.60, 0.635), (6.0, 0.26, 0.03), "clay", 0.008)
    for i in range(61):
        u = -3.0 + i * 0.1
        tube("iron_bar", (u, 1.60, 0.65), (u, 1.60, 0.955), 0.0062, "iron", sides=10)
    tube("iron_rail", (-3, 1.60, 0.96), (3, 1.60, 0.96), 0.013, "iron")
    box("room_left", (-1.98, 0.1, 1.5), (0.30, 3.2, 3.0), "room_lime", 0.02)
    box("room_back", (0, -2.9, 1.5), (6, 0.1, 3.0), "room_lime", 0)
    photo("table_wood", "walnut_veneer_02", 0.9, (0.62, 0.45, 0.31), 0.95, 0.95, (0.25, 0.45), 0.25, 0.10)
    table("table_wood", y=(-0.70, 0.60))
    curtain("linen_left", -1.80, -1.34, 0.95, 0.10, 2.9, 6, 0.045, "linen", 4, 0.35)
    curtain("linen_right", 1.95, 1.62, 0.95, 0.10, 2.9, 5, 0.045, "linen", 6, 0.25)
    # bougainvillea: long shoots that bend down under their own weight, with papery flowers in threes
    from builder import Builder
    rng, vine = random.Random(11), Builder("vine")
    for b in range(27):
        p = Vector((2.45 - 1.75 * rng.random() ** 1.3, 1.22 + rng.uniform(-0.16, 0.16), 2.72 + rng.uniform(-0.05, 0.10)))
        way, points = Vector((rng.uniform(-0.055, -0.010), rng.uniform(-0.012, 0.012), rng.uniform(-0.010, 0.012))), [p.copy()]
        for k in range(rng.randrange(14, 30)):
            way += Vector((rng.uniform(-0.010, 0.008), rng.uniform(-0.007, 0.007), -0.0075))
            way.length = min(way.length, 0.060)
            p = p + way
            points.append(p.copy())
            for _ in range(5):
                c = p + Vector((rng.gauss(0, 0.030), rng.gauss(0, 0.030), rng.gauss(0, 0.024)))
                if rng.random() < 0.40 + 0.02 * k:
                    face = Vector((rng.gauss(0, 0.7), -1 + rng.gauss(0, 0.5), rng.gauss(0.2, 0.7))).normalized()
                    u = face.cross(Vector((0.2, 0.1, 1))).normalized()
                    v, size, tint, spin = face.cross(u), rng.uniform(0.015, 0.024), "petal" if rng.random() < 0.6 else "petal_light", rng.random() * 6.28
                    for q in range(3):  # three bracts around one tiny white flower
                        a = spin + q * 2.094
                        d, e = u * math.cos(a) + v * math.sin(a), u * -math.sin(a) + v * math.cos(a)
                        vine.push(tint, [c, c + d * size * 0.55 + e * size * 0.52 + face * size * 0.22, c + d * size * 1.25 + face * size * 0.42, c + d * size * 0.55 - e * size * 0.52 + face * size * 0.22], [(0, 1, 2), (0, 2, 3)])
                    vine.ball("cup", c + face * 0.004, 0.0024, n=5)
                else:
                    d = Vector((rng.gauss(0, 1), rng.gauss(-0.3, 1), rng.gauss(-0.4, 0.8))).normalized()
                    e, size = d.cross(Vector((rng.gauss(0, 1), rng.gauss(0, 1), 1))).normalized(), rng.uniform(0.018, 0.030)
                    vine.push("leaf_vine", [c, c + d * size * 0.45 + e * size * 0.34, c + d * size * 1.1, c + d * size * 0.45 - e * size * 0.34], [(0, 1, 2), (0, 2, 3)])
        path("vine_stem", points, 0.0024, "stem")
    vine.finish()
    room_light(17, (0.25, -0.5, 2.4))
    desk_items.quran()
    desk_items.misbaha()
    # a plate of oranges and a small coffee
    x, y = -0.56, -0.06
    lathe("plate", (x, y, TOP), [(0.001, 0.004), (0.062, 0.004), (0.100, 0.015), (0.108, 0.022), (0.106, 0.024), (0.060, 0.008), (0.001, 0.008)], "cup", 72)
    lathe("plate_line", (x, y, TOP), [(0.0985, 0.0170), (0.1035, 0.0208)], "cup_line", 72)
    for a, r, up in ((0.3, 0.043, 0), (2.4, 0.044, 0), (4.5, 0.042, 0), (1.2, 0.006, 0.052)):
        ball("orange", (x + r * math.cos(a), y + r * math.sin(a), TOP + 0.046 + up), (0.074, 0.074, 0.069), "orange", 4)
    x, y = 0.96, 0.02
    lathe("saucer", (x, y, TOP), [(0.001, 0.003), (0.035, 0.003), (0.066, 0.013), (0.065, 0.015), (0.034, 0.006), (0.001, 0.006)], "cup", 72)
    lathe("cup_body", (x, y, TOP), [(0.001, 0.007), (0.022, 0.007), (0.034, 0.030), (0.037, 0.058), (0.0352, 0.058), (0.032, 0.030), (0.020, 0.011), (0.001, 0.010)], "cup", 72)
    lathe("cup_coffee", (x, y, TOP), [(0.001, 0.049), (0.0345, 0.049)], "coffee", 72)
    lathe("cup_ring", (x, y, TOP), [(0.0373, 0.050), (0.0373, 0.054)], "cup_line", 72)


def printed(name, file, rough=0.8, tint=(1, 1, 1), **more):
    if name not in M._made:
        M._made[name] = M._printed(name, file, rough, tint, **more)
    return name


def glowing(name, file, strength):
    if name not in M._made:
        M._made[name] = M._lit_picture(name, file, strength)
    return name


def sheet(name, x, y, w, d, mat, turn=0.0, lift=0.0008, wave=0.0, n=24, repeat=(1, 1)):
    """A cloth or paper lying on the table."""
    c, s, verts, uvs, faces = math.cos(turn), math.sin(turn), [], [], []
    for j in range(n + 1):
        for i in range(n + 1):
            u, v = i / n, j / n
            a, b = (u - 0.5) * w, (v - 0.5) * d
            verts.append((x + a * c - b * s, y + a * s + b * c, TOP + lift + wave * (0.5 + 0.5 * math.sin(a * 21 + 3 * v) * math.sin(b * 17 + 2 * u)) ** 3))
            uvs.append((u * repeat[0], v * repeat[1]))
    for j in range(n):
        for i in range(n):
            k = j * (n + 1) + i
            faces.append((k, k + 1, k + n + 2, k + n + 1))
    return add(name, verts, faces, mat, smooth=True, uvs=uvs)


def point_light(name, where, energy, color=(1.0, 0.70, 0.42), size=0.03):
    d = bpy.data.lights.new(name, "POINT")
    d.energy, d.color, d.shadow_soft_size = energy, color, size
    o = bpy.data.objects.new(name, d)
    o.location = where
    bpy.context.scene.collection.objects.link(o)


def wood(name, base, size, tint, value=0.9, rough=(0.3, 0.6), **more):
    return photo(name, base, size, tint, value, 0.95, rough, **more)


def hanging_lamp(x, y, z, shade_mat, r=0.15, energy=11):
    """An enamel shade on a cable."""
    path("hang_cable", [(x, y, 3.2), (x + 0.004, y, z + 0.4), (x, y, z + 0.13)], 0.0035, "black_metal")
    lathe("hang_shade", (x, y, z), [(0.018, 0.13), (0.030, 0.105), (0.040, 0.095), (r * 0.66, 0.060), (r, 0.0), (r * 1.01, -0.004), (r * 0.985, -0.002), (r * 0.62, 0.052), (0.034, 0.085)], shade_mat, 96)
    ball("lamp_globe", (x, y, z + 0.024), (0.058, 0.058, 0.064), "bulb_lamp", 4).visible_shadow = False
    point_light("lamp_hang", (x, y, z - 0.012), energy, size=0.03)


def tower():
    """The cab of a fire lookout: glass all round, a map with a fire finder, binoculars, a radio."""
    wood("pine_board", "walnut_veneer_02", 1.3, (0.72, 0.47, 0.28), 0.95, dab=0.08)
    wood("pine_dark", "dark_wood", 1.1, (0.62, 0.42, 0.29), 0.9)
    printed("forest_map", "place_map.png", 0.85, (0.80, 0.80, 0.80))
    plain("enamel_green", (0.030, 0.105, 0.080), 0.16, 0.0, Coat_Weight=0.9), plain("rubber", (0.014, 0.014, 0.015), 0.55), plain("lens_blue", (0.010, 0.020, 0.035), 0.03, 0.2), plain("radio_orange", (0.52, 0.17, 0.030), 0.34), plain("cream", (0.66, 0.60, 0.46), 0.4), plain("dial_ivory", (0.74, 0.69, 0.56), 0.5)
    M._made["bulb_lamp"] = M._glow("bulb_lamp", (1.0, 0.72, 0.42), 5.0)
    x, z = (-2.05, 2.25), (0.80, 2.50)
    shell(x, z, "pine_dark", "pine_board", "pine_dark", (-1.20, -0.36, 0.48, 1.32), 0.12)
    for u in (-1.20, -0.36, 0.48, 1.32):
        box("mullion", (u, WALL + 0.05, sum(z) / 2), (0.05, 0.07, z[1] - z[0]), "pine_dark", 0.004)
    box("mullion", (0.1, WALL + 0.055, 1.70), (4.4, 0.035, 0.030), "pine_dark", 0.003)
    table("pine_board")
    hanging_lamp(0.30, 0.22, 1.86, "enamel_green")
    room_light(12)
    sheet("map_sheet", -0.42, -0.03, 0.66, 0.50, "forest_map", 0.06, wave=0.0016)
    # the fire finder: a brass ring with degrees, a sighting bar and two sights
    fx, fy = -0.40, 0.02
    lathe("finder_base", (fx, fy, TOP), [(0.001, 0.006), (0.150, 0.006), (0.158, 0.012), (0.158, 0.026), (0.150, 0.030), (0.128, 0.030), (0.126, 0.024), (0.001, 0.024)], "brushed_brass", 120)
    lathe("finder_scale", (fx, fy, TOP), [(0.128, 0.0306), (0.149, 0.0306)], "dial_ivory", 120)
    lathe("finder_glass", (fx, fy, TOP), [(0.001, 0.0246), (0.125, 0.0246)], "forest_green_paper" if "forest_green_paper" in M._made else plain("forest_green_paper", (0.46, 0.50, 0.36), 0.6), 96)
    for i in range(72):
        a, long = i * math.tau / 72, 0.0135 if i % 6 == 0 else 0.0075
        c, s = math.cos(a), math.sin(a)
        tube("finder_mark", (fx + c * 0.1485, fy + s * 0.1485, TOP + 0.0311), (fx + c * (0.1485 - long), fy + s * (0.1485 - long), TOP + 0.0311), 0.0005, "matte_dark", sides=5)
    a = 0.62
    c, s = math.cos(a), math.sin(a)
    box("finder_bar", (fx, fy, TOP + 0.040), (0.300, 0.016, 0.007), "brushed_brass", 0.002, (0, 0, a))
    for q in (-1, 1):
        box("finder_sight", (fx + q * c * 0.143, fy + q * s * 0.143, TOP + 0.078), (0.006, 0.030, 0.072), "brushed_brass", 0.002, (0, 0, a))
    tabletop.binoculars(0.835, 0.235)
    desk_items.quran(), desk_items.misbaha(), desk_items.mug()


def cabin():
    """Log walls, a fire on the right, a blanket, a window on a frozen valley."""
    wood("log", "walnut_veneer_02", 0.9, (0.62, 0.40, 0.24), 0.85, (0.45, 0.8), bump=0.9, vary=0.16, dab=0.05), wood("log_end", "walnut_veneer_02", 0.5, (0.70, 0.50, 0.32), 0.9), wood("plank", "walnut_veneer_02", 1.0, (0.66, 0.42, 0.25), 0.92, (0.35, 0.65), dab=0.08)
    printed("plaid", "place_plaid.jpg", 0.95), plain("moss", (0.24, 0.20, 0.14), 0.95), plain("soot", (0.012, 0.010, 0.009), 0.9)
    for i, c in enumerate(((0.26, 0.235, 0.21), (0.32, 0.29, 0.25), (0.22, 0.21, 0.20), (0.36, 0.31, 0.26))):
        if f"rock{i}" not in M._made:
            photo(f"rock{i}", "grey_roof_01", 0.5, tuple(v * 2.1 for v in c), 0.9, 0.7, (0.6, 0.95), 0.9, dab=0.07)
    M._made["fire_coal"] = M._glow("fire_coal", (1.0, 0.30, 0.06), 3.0)
    x, z = (-1.12, 0.98), (0.96, 2.36)
    r, k = 0.105, 0
    y = WALL + r * 0.6
    while k * r * 1.86 < 2.8:
        h = 0.10 + k * r * 1.86
        spans = [(-2.4, 1.16)] if h + r * 0.7 < z[0] or h - r * 0.7 > z[1] else [(-2.4, x[0]), (x[1], 1.16)]
        for a, b in spans:
            tube("log_wall", (a, y, h), (b, y, h + 0.004 * (-1) ** k), r * (1.0 + 0.03 * math.sin(k * 2.3)), "log", sides=40)
        box("log_moss", (-0.6, y + 0.02, h + r * 0.93), (3.6, 0.05, 0.020), "moss", 0.004) if not (z[0] - 0.02 < h + r < z[1] + 0.02) else [box("log_moss", ((a + b) / 2, y + 0.02, h + r * 0.93), (b - a, 0.05, 0.020), "moss", 0.004) for a, b in ((-2.4, x[0]), (x[1], 1.16))]
        k += 1
    for u in (-2.35, 2.45):
        box("room_side", (u, -1.2, 1.35), (0.1, 4.0, 2.9), "plank", 0)
    box("room_ceiling", (0, -1.2, 2.85), (6, 4.2, 0.1), "plank", 0), box("room_back", (0, -3.2, 1.35), (6, 0.1, 2.9), "plank", 0), box("room_floor", (0, -1.2, -0.05), (6, 4.2, 0.1), "plank", 0)
    f, yy = 0.055, WALL + 0.06
    for u in (x[0] + f / 2, x[1] - f / 2, sum(x) / 2):
        box("window_frame", (u, yy, sum(z) / 2), (f if u != sum(x) / 2 else 0.036, 0.16, z[1] - z[0]), "plank", 0.005)
    for v in (z[0] + f / 2, z[1] - f / 2):
        box("window_frame", (sum(x) / 2, yy, v), (x[1] - x[0], 0.16, f), "plank", 0.005)
    box("window_frame", (sum(x) / 2, yy, 1.74), (x[1] - x[0], 0.09, 0.030), "plank", 0.004)
    box("window_sill", (sum(x) / 2, WALL - 0.03, z[0] - 0.018), (x[1] - x[0] + 0.16, 0.24, 0.036), "plank", 0.006)
    # snow that has climbed up the outside of the glass
    if "snow_soft" not in M._made:
        M._made["snow_soft"] = M._plain("snow_soft", (0.84, 0.87, 0.92), 0.6, 0.0, Subsurface_Weight=0.35, Subsurface_Scale=0.03)
    for a, b in ((x[0] + f, sum(x) / 2 - 0.018), (sum(x) / 2 + 0.018, x[1] - f)):
        n, verts = 40, []
        for i in range(n + 1):
            t = i / n
            up = 0.050 + 0.060 * abs(2 * t - 1) ** 2.4 + 0.012 * math.sin(t * 9 + a * 5)
            for dy, h in ((0.075, 0), (0.075, up * 0.92), (0.10, up), (0.24, up * 0.75), (0.30, 0)):
                verts.append((a + (b - a) * t, WALL + dy, z[0] + f + h))
        add("snow_bank", verts, [(5 * i + j, 5 * i + 5 + j, 5 * i + 6 + j, 5 * i + 1 + j) for i in range(n) for j in range(4)], "snow_soft", smooth=True)
    table("plank")
    # the fireplace
    rng = random.Random(4)
    fx0, fx1, fz0, fz1, face = 1.30, 1.86, 0.70, 1.24, WALL - 0.10
    h = 0.5
    while h < 2.8:
        tall, u = rng.uniform(0.085, 0.145), 1.08 + rng.uniform(-0.04, 0.03)
        while u < 2.4:
            w = rng.uniform(0.11, 0.24)
            if not (u + w > fx0 and u < fx1 and h + tall > fz0 and h < fz1):
                box("stone", (u + w / 2, face + 0.14 + rng.uniform(-0.012, 0.012), h + tall / 2), (w - 0.010, 0.30, tall - 0.010), f"rock{rng.randrange(4)}", 0.020, (0, 0, rng.uniform(-0.02, 0.02)))
            u += w
        h += tall
    box("mortar", (1.75, face + 0.24, 1.6), (1.30, 0.14, 2.4), "moss", 0) if False else None
    box("hearth_back", ((fx0 + fx1) / 2, face + 0.42, 0.98), (0.9, 0.04, 0.9), "soot", 0)
    for u in (fx0 - 0.05, fx1 + 0.05):
        box("hearth_side", (u, face + 0.28, 0.98), (0.10, 0.30, 0.9), "soot", 0)
    box("hearth_top", ((fx0 + fx1) / 2, face + 0.28, fz1 + 0.06), (0.8, 0.30, 0.10), "soot", 0), box("hearth_floor", ((fx0 + fx1) / 2, face + 0.24, fz0 + 0.05), (0.8, 0.40, 0.10), "rock2", 0.01)
    box("mantel", (1.72, face - 0.02, fz1 + 0.17), (1.30, 0.30, 0.075), "plank", 0.012)
    for a, b, q in (((1.36, face + 0.12, 0.835), (1.80, face + 0.24, 0.845), 0.040), ((1.38, face + 0.30, 0.840), (1.78, face + 0.14, 0.850), 0.036), ((1.42, face + 0.20, 0.905), (1.76, face + 0.24, 0.915), 0.034)):
        tube("log_fire", a, b, q, "soot", sides=16)
    for i in range(26):
        ball("fire_ember", (rng.uniform(1.38, 1.78), face + rng.uniform(0.10, 0.30), 0.812 + rng.uniform(0, 0.014)), (0.03, 0.026, 0.018), "fire_coal", 2)
    for i, (u, e) in enumerate(((1.46, 11), (1.58, 15), (1.70, 11))):
        point_light(f"fire_{i}", (u, face + 0.14, 0.97), e, (1.0, 0.42, 0.13), 0.07)
    point_light("lamp_candle", (-1.45, 0.42, 1.20), 5.0, (1.0, 0.60, 0.30), 0.02)
    room_light(10, (0.25, -0.6, 2.4))
    sheet("blanket", -1.10, -0.28, 0.80, 0.86, "plaid", 0.30, 0.004, 0.012, 40, (1.5, 1.6))
    desk_items.quran(), desk_items.misbaha(), desk_items.mug()
    import room as R
    R.pile("book_pile_left", [("leather_brown" if "leather_brown" in M.RECIPES else "walnut", 0.030, 0.10, 1.0, ""), ("leather_green", 0.026, -0.06, 0.94, "")]) if False else None


def tent():
    """A wool tent, open toward the dunes: a low table with woven cloth, a camping lamp, a compass."""
    printed("woven", "place_woven.jpg", 0.95, (0.92, 0.88, 0.84)), printed("tent_wool", "place_tent.jpg", 0.95, (0.85, 0.78, 0.70))
    plain("lamp_steel", (0.060, 0.085, 0.070), 0.35, 0.5), plain("ivory", (0.76, 0.71, 0.58), 0.5), plain("pole", (0.20, 0.13, 0.08), 0.7), plain("rope", (0.46, 0.36, 0.22), 0.95)
    M._made["lamp_milk"] = M._glow("lamp_milk", (1.0, 0.74, 0.44), 3.2)
    # two curtains of the tent gathered to the sides, and the roof that sags between the poles
    for name, x0, x1, seed in (("wool_left", -2.10, -1.02, 2), ("wool_right", 2.25, 1.16, 7)):
        n, m, verts, uvs = 90, 40, [], []
        for j in range(m + 1):
            v = j / m
            for i in range(n + 1):
                u = i / n
                pull = 1 - 0.42 * math.sin(math.pi * min(1, v * 0.9)) ** 1.5 * (1 - 0.6 * v)
                verts.append((x0 + (x1 - x0) * u * pull * (0.72 + 0.62 * v ** 1.6), 0.86 + 0.045 * math.sin(u * 34 + 2 * math.sin(v * 3 + seed)) * (1.1 - 0.5 * v), 0.0 + 2.9 * v))
                uvs.append((u * 1.6, v * 2.6))
        add(name, verts, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)], "tent_wool", smooth=True, uvs=uvs, thick=0.004)
    n, m, verts, uvs = 80, 24, [], []
    for j in range(m + 1):
        v = j / m
        for i in range(n + 1):
            u = i / n
            sag = 0.34 * (2 * u - 1) ** 2
            verts.append((-2.3 + 4.7 * u, 0.90 - 3.6 * v, 2.44 - sag + 0.55 * v - 0.05 * math.sin(u * 22) * (1 - v)))
            uvs.append((u * 6, v * 4))
    add("wool_roof", verts, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)], "tent_wool", smooth=True, uvs=uvs, thick=0.004)
    for i in range(60):  # tassels along the edge
        u = (i + 0.5) / 60
        px, pz = -2.3 + 4.7 * u, 2.44 - 0.34 * (2 * u - 1) ** 2 - 0.05 * math.sin(u * 22)
        tube("tassel", (px, 0.895, pz), (px + 0.004 * math.sin(i), 0.89, pz - 0.085), 0.006, "rope", 0.010, 8)
    box("room_floor", (0, -1.0, -0.05), (6, 4.6, 0.1), "tent_wool", 0), box("room_back", (0, -3.0, 1.5), (6, 0.1, 3.2), "tent_wool", 0)
    for u in (-2.45, 2.55):
        box("room_side", (u, -1.1, 1.5), (0.1, 3.8, 3.2), "tent_wool", 0)
    table("table_wood", y=(-0.70, 0.52))
    sheet("woven_cloth", 0.0, -0.09, 3.7, 1.16, "woven", 0, 0.0012, 0.003, 80, (3.6, 1.1))
    # the camping lamp
    lx, ly = -0.50, 0.12
    lathe("camp_foot", (lx, ly, TOP + 0.002), [(0.001, 0), (0.062, 0), (0.064, 0.006), (0.060, 0.036), (0.046, 0.046), (0.046, 0.054)], "lamp_steel", 72)
    lathe("lamp_glass", (lx, ly, TOP + 0.002), [(0.043, 0.054), (0.050, 0.080), (0.050, 0.130), (0.043, 0.156)], "lamp_milk", 72).visible_shadow = False
    lathe("camp_cap", (lx, ly, TOP + 0.002), [(0.047, 0.154), (0.060, 0.160), (0.058, 0.172), (0.036, 0.190), (0.014, 0.198), (0.001, 0.199)], "lamp_steel", 72)
    for k in range(4):
        a = k * math.pi / 2 + 0.5
        tube("camp_bar", (lx + 0.056 * math.cos(a), ly + 0.056 * math.sin(a), TOP + 0.045), (lx + 0.056 * math.cos(a), ly + 0.056 * math.sin(a), TOP + 0.164), 0.0022, "lamp_steel", sides=8)
    path("camp_handle", [(lx - 0.058, ly, TOP + 0.165), (lx - 0.060, ly, TOP + 0.235), (lx, ly, TOP + 0.275), (lx + 0.060, ly, TOP + 0.235), (lx + 0.058, ly, TOP + 0.165)], 0.0024, "lamp_steel")
    point_light("lamp_camp", (lx, ly, TOP + 0.107), 7.0, (1.0, 0.70, 0.40), 0.052)
    room_light(9, (0.3, -0.8, 2.2))
    point_light("fire_outside", (2.9, 10.5, 1.0), 1500, (1.0, 0.46, 0.16), 0.25)  # the campfire shines into the tent
    # a brass compass
    cx, cy = 0.98, 0.02
    lathe("compass_box", (cx, cy, TOP + 0.003), [(0.001, 0), (0.046, 0), (0.048, 0.004), (0.048, 0.017), (0.044, 0.019), (0.042, 0.016)], "brushed_brass", 84)
    lathe("compass_face", (cx, cy, TOP + 0.003), [(0.001, 0.0125), (0.0425, 0.0125)], "ivory", 72)
    for i in range(24):
        a, b = i * math.tau / 24, 0.034 if i % 6 == 0 else 0.037
        tube("compass_mark", (cx + 0.0405 * math.cos(a), cy + 0.0405 * math.sin(a), TOP + 0.0160), (cx + b * math.cos(a), cy + b * math.sin(a), TOP + 0.0160), 0.0004, "matte_dark", sides=5)
    a = 1.15
    c, s = math.cos(a), math.sin(a)
    for q, mt in ((1, "paint_red"), (-1, "matte_dark")):
        add("compass_needle", [(cx + q * c * 0.032, cy + q * s * 0.032, TOP + 0.0180), (cx - s * 0.0042, cy + c * 0.0042, TOP + 0.0180), (cx + s * 0.0042, cy - c * 0.0042, TOP + 0.0180)], [(0, 1, 2)], mt)
    lathe("compass_lid", (cx + 0.075, cy + 0.052, TOP + 0.003), [(0.001, 0.010), (0.044, 0.010), (0.047, 0.006), (0.047, 0), (0.045, 0)], "brushed_brass", 84)
    desk_items.quran(), desk_items.misbaha(), extras.dates()
    glass_of_water(-0.275, -0.20)


def lab():
    """The electronics bench: oscilloscope, soldering station, board under the lamp, tools on the wall."""
    import modern
    plain("wall_blue", (0.105, 0.135, 0.155), 0.85), plain("peg_board", (0.045, 0.052, 0.060), 0.7), plain("peg_hole", (0.004, 0.004, 0.005), 0.9), plain("mat_blue", (0.030, 0.080, 0.095), 0.75), plain("case_grey", (0.52, 0.52, 0.49), 0.42), plain("case_dark", (0.045, 0.050, 0.057), 0.45), plain("knob", (0.09, 0.095, 0.105), 0.35)
    plain("grip_orange", (0.56, 0.17, 0.020), 0.45), plain("grip_teal", (0.020, 0.19, 0.20), 0.45), plain("steel", (0.55, 0.56, 0.58), 0.25, 1.0), plain("copper_wire", (0.62, 0.27, 0.12), 0.3, 0.9), plain("bin_clear", (0.16, 0.19, 0.21), 0.3), plain("label", (0.74, 0.71, 0.62), 0.7), plain("socket_red", (0.45, 0.02, 0.015), 0.4)
    M._made["lamp_scope"] = M._lit_picture("lamp_scope", "place_scope.png", 1.5)
    M._made["lamp_digits"] = M._glow("lamp_digits", (1.0, 0.20, 0.05), 3.0)
    M._made["lamp_ring"] = M._glow("lamp_ring", (1.0, 0.90, 0.76), 7.0)
    x, z = (-1.50, 0.16), (0.96, 2.42)
    shell(x, z, "wall_blue", "case_dark", "black_metal", (-0.67,), 0.14)
    table("table_wood")
    sheet("bench_mat", 0.36, -0.12, 1.80, 0.92, "mat_blue", 0, 0.0016, 0)
    # tools on the pegboard
    y = WALL - 0.016
    box("peg", (1.02, y + 0.006, 1.62), (1.50, 0.012, 0.62), "peg_board", 0.003)
    for i in range(29):
        for j in range(11):
            lathe_at = (0.32 + i * 0.050, y - 0.0005, 1.37 + j * 0.050)
            add("peg_hole", [(lathe_at[0] + 0.006 * math.cos(k * math.tau / 8), lathe_at[1], lathe_at[2] + 0.006 * math.sin(k * math.tau / 8)) for k in range(8)], [tuple(range(8))], "peg_hole")
    yy = y - 0.018
    for i, (u, g, long) in enumerate(((0.38, "grip_orange", 0.15), (0.45, "grip_teal", 0.13), (0.52, "grip_orange", 0.11), (0.59, "label", 0.12))):
        tube("driver_grip", (u, yy, 1.880), (u, yy, 1.780), 0.014, g, 0.011, 24), tube("driver_neck", (u, yy, 1.780), (u, yy, 1.765), 0.0095, g, 0.005, 20), tube("driver_steel", (u, yy, 1.765), (u, yy, 1.765 - long), 0.0032, "steel", sides=14)
    for u, g in ((0.71, "grip_teal"), (0.86, "socket_red")):
        for q in (-1, 1):
            path("plier_grip", [(u + q * 0.010, yy, 1.780), (u + q * 0.030, yy, 1.730), (u + q * 0.034, yy, 1.660), (u + q * 0.022, yy, 1.595)], 0.0085, g)
            add("plier_jaw", [(u, yy - 0.006, 1.775), (u + q * 0.017, yy - 0.006, 1.795), (u + q * 0.010, yy - 0.006, 1.845), (u, yy - 0.006, 1.855), (u, yy + 0.006, 1.775), (u + q * 0.017, yy + 0.006, 1.795), (u + q * 0.010, yy + 0.006, 1.845), (u, yy + 0.006, 1.855)], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], "steel", bevel=0.001)
    for u, m, r in ((1.03, "copper_wire", 0.050), (1.17, "grip_teal", 0.050), (1.31, "socket_red", 0.050)):  # reels of wire
        for a, b, q, mm in ((-0.030, -0.026, r + 0.010, "case_dark"), (-0.026, 0.004, r, m), (0.004, 0.008, r + 0.010, "case_dark")):
            tube("reel", (u, yy + a, 1.810), (u, yy + b, 1.810), q, mm, sides=48)
        tube("reel_hub", (u, yy - 0.0315, 1.810), (u, yy - 0.029, 1.810), 0.014, "peg_hole", sides=32)
    for r_ in range(3):  # small drawers
        for i in range(12):
            u, h = 0.335 + i * 0.1245, 1.050 + r_ * 0.075
            box("drawer", (u, y - 0.055, h), (0.118, 0.110, 0.068), "bin_clear", 0.004), box("drawer_label", (u, y - 0.1105, h + 0.008), (0.060, 0.0012, 0.020), "label", 0), box("drawer_pull", (u, y - 0.114, h - 0.018), (0.036, 0.008, 0.007), "case_dark", 0.002)
    # oscilloscope
    ox, oy, t = 0.98, 0.405, -0.10
    c, s = math.cos(t), math.sin(t)
    on = lambda u, h, o=0.0: (ox + u * c + (0.0705 + o) * s, oy + u * s - (0.0705 + o) * c, TOP + h)
    box("scope_body", (ox, oy, TOP + 0.108), (0.370, 0.140, 0.196), "case_grey", 0.012, (0, 0, t)), box("scope_front", on(0, 0.108), (0.352, 0.005, 0.180), "case_dark", 0.006, (0, 0, t))
    corners = [on(-0.166, 0.040, 0.0034), on(0.046, 0.040, 0.0034), on(0.046, 0.186, 0.0034), on(-0.166, 0.186, 0.0034)]
    add("lamp_scope_screen", corners, [(0, 1, 2, 3)], "lamp_scope", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    for i in range(6):
        u, h = 0.082 + 0.052 * (i % 2), 0.165 - 0.044 * (i // 2)
        tube("scope_knob", on(u, h, 0.002), on(u, h, 0.017), 0.0135, "knob", 0.0120, 36)
    for i in range(4):
        tube("scope_socket", on(-0.140 + i * 0.046, 0.022, 0.002), on(-0.140 + i * 0.046, 0.022, 0.016), 0.0062, "steel", sides=24)
    path("scope_probe", [on(-0.140, 0.022, 0.016), on(-0.145, 0.012, 0.06), on(-0.22, 0.004, 0.12), on(-0.30, 0.004, 0.19), on(-0.22, 0.012, 0.30)], 0.0026, "matte_dark")
    # soldering station
    sx, sy = 1.36, 0.17
    box("solder_box", (sx, sy, TOP + 0.052), (0.120, 0.135, 0.100), "case_dark", 0.010, (0, 0, -0.3))
    c2, s2 = math.cos(-0.3), math.sin(-0.3)
    front = lambda u, h, o=0.0: (sx + u * c2 + (0.0685 + o) * s2, sy + u * s2 - (0.0685 + o) * c2, TOP + h)
    for i, ch in enumerate("350"):
        desk_items.digits(ch, Vector(front(-0.026 + i * 0.022, 0.074, 0.001)), Vector((c2, s2, 0)), Vector((0, 0, 1)), 0.020, "lamp_digits")
    tube("solder_knob", front(0.030, 0.030), front(0.030, 0.030, 0.014), 0.013, "grip_orange", sides=36)
    path("solder_stand", [(1.16 + 0.017 * math.cos(k * 0.9), 0.06 + k * 0.0016 + 0.0, TOP + 0.060 + 0.017 * math.sin(k * 0.9)) for k in range(56)], 0.0016, "steel")
    tube("solder_iron", (1.160, 0.128, TOP + 0.073), (1.162, 0.235, TOP + 0.108), 0.0095, "grip_teal", 0.0105, 28), tube("solder_tip", (1.160, 0.128, TOP + 0.073), (1.160, 0.045, TOP + 0.052), 0.0032, "steel", 0.0010, 16)
    path("solder_cable", [(1.162, 0.235, TOP + 0.108), (1.17, 0.30, TOP + 0.10), (1.24, 0.31, TOP + 0.02), (1.32, 0.26, TOP + 0.02)], 0.0034, "matte_dark")
    # ring lamp with a lens over the board
    ax, ay, az = 0.80, -0.12, 1.24
    path("ring_arm", [(0.62, 0.52, TOP), (0.62, 0.50, 1.30), (0.66, 0.36, 1.47), (0.76, 0.12, 1.39), (0.80, 0.02, az + 0.02)], 0.0062, "case_grey")
    lathe("ring_case", (ax, ay, az), [(0.058, -0.006), (0.058, 0.014), (0.064, 0.020), (0.090, 0.020), (0.096, 0.012), (0.096, -0.006), (0.092, -0.009)], "case_grey", 96), lathe("lamp_ring_tube", (ax, ay, az), [(0.064, -0.0065), (0.088, -0.0065)], "lamp_ring", 96), lathe("ring_lens", (ax, ay, az), [(0.001, 0.008), (0.058, 0.005)], "glass", 72)
    d = bpy.data.lights.new("lamp_over", "AREA")
    d.shape, d.size, d.energy, d.color = "DISK", 0.17, 9.0, (1.0, 0.90, 0.76)
    o = bpy.data.objects.new("lamp_over", d)
    o.location, o.visible_camera = (ax, ay, az - 0.012), False
    bpy.context.scene.collection.objects.link(o)
    room_light(13, (0.2, -0.7, 2.45), 1.1)
    extras.PROBES_ASIDE = 0.068
    modern.laptop(), extras.engineering(), desk_items.quran(), desk_items.misbaha(), extras.cozy()
    plain("live_laptop", (0.010, 0.012, 0.015), 0.15)  # the live program works on a circuit board there
    screen = next(o for o in bpy.data.objects if o.name.startswith("laptop_screen"))
    screen.data.materials.clear(), screen.data.materials.append(M._made["live_laptop"])


def rooftop():
    """A rooftop at the time of iftar: string lights, soup, dates and milk."""
    plain("room_lime", (0.74, 0.70, 0.62), 0.9), plain("bowl", (0.035, 0.115, 0.125), 0.15, 0.0, Coat_Weight=0.8), plain("bowl_in", (0.66, 0.62, 0.53), 0.2), plain("soup", (0.42, 0.115, 0.022), 0.18), plain("herb", (0.045, 0.14, 0.020), 0.6), plain("milk", (0.80, 0.79, 0.74), 0.25), plain("cable", (0.012, 0.012, 0.013), 0.6), plain("bread", (0.50, 0.29, 0.12), 0.85), plain("spoon", (0.62, 0.56, 0.44), 0.22, 1.0)
    printed("woven", "place_woven.jpg", 0.95, (0.92, 0.88, 0.84))
    M._made["bulb_string"] = M._glow("bulb_string", (1.0, 0.66, 0.34), 26.0)
    box("room_floor", (0, -0.6, -0.05), (6, 5.0, 0.1), "clay", 0), box("room_parapet", (0, 1.60, 0.30), (6.0, 0.22, 0.60), "room_lime", 0.02), box("room_cap", (0, 1.60, 0.615), (6.0, 0.28, 0.035), "clay", 0.008), box("room_back", (0, -2.9, 1.5), (6, 0.1, 3.0), "room_lime", 0)
    table("table_wood", y=(-0.70, 0.60))
    sheet("runner", 0.0, -0.02, 3.8, 0.44, "woven", 0, 0.0012, 0.002, 60, (4.2, 0.5))
    # string lights
    for k, (a, b, sag, n) in enumerate((((-2.6, 1.9, 2.36), (0.35, 2.3, 2.42), 0.36, 11), ((0.30, 2.3, 2.44), (3.0, 1.7, 2.22), 0.34, 10), ((-2.7, 1.2, 2.02), (0.9, 3.2, 2.72), 0.34, 13), ((-0.2, 3.3, 2.78), (3.1, 2.4, 2.50), 0.34, 11))):
        a, b = Vector(a), Vector(b)
        at = lambda t: a + (b - a) * t + Vector((0, 0, -4 * sag * t * (1 - t)))
        path("cable", [at(i / 24) for i in range(25)], 0.0038, "cable")
        for i in range(n):
            p = at((i + 0.5) / n)
            tube("socket", p, p + Vector((0, 0, -0.045)), 0.012, "cable", 0.013, 20)
            ball("lamp_bulb", p + Vector((0, 0, -0.078)), (0.050, 0.050, 0.066), "bulb_string", 3).visible_shadow = False
            if i % 2 == k % 2:
                point_light("lamp_string", p + Vector((0, 0, -0.08)), 1.5, (1.0, 0.66, 0.34), 0.027)
    room_light(8, (0.2, -0.6, 2.4))
    # soup
    x, y = -0.30, 0.05
    lathe("bowl_plate", (x, y, TOP + 0.003), [(0.001, 0.003), (0.070, 0.003), (0.118, 0.013), (0.117, 0.016), (0.069, 0.007), (0.001, 0.007)], "bowl_in", 96)
    lathe("bowl_out", (x, y, TOP + 0.009), [(0.001, 0.002), (0.036, 0), (0.040, 0.008), (0.066, 0.026), (0.082, 0.056), (0.084, 0.066)], "bowl", 96), lathe("bowl_inside", (x, y, TOP + 0.009), [(0.084, 0.066), (0.081, 0.066), (0.076, 0.050), (0.050, 0.020), (0.001, 0.012)], "bowl_in", 96), lathe("soup_top", (x, y, TOP + 0.009), [(0.001, 0.0515), (0.0772, 0.0510)], "soup", 72)
    rng = random.Random(9)
    for _ in range(26):
        a, r = rng.random() * 6.28, 0.060 * rng.random() ** 0.6
        p, q = Vector((x + r * math.cos(a), y + r * math.sin(a), TOP + 0.0612)), rng.random() * 3
        add("herb", [p + Vector((0.004 * math.cos(q), 0.004 * math.sin(q), 0)), p + Vector((-0.002 * math.sin(q), 0.002 * math.cos(q), 0.0006)), p - Vector((0.004 * math.cos(q), 0.004 * math.sin(q), 0)), p + Vector((0.002 * math.sin(q), -0.002 * math.cos(q), 0.0006))], [(0, 1, 2, 3)], "herb")
    ball("spoon_bowl", (x + 0.165, y - 0.030, TOP + 0.007), (0.030, 0.046, 0.008), "spoon", 3), tube("spoon_stem", (x + 0.165, y - 0.008, TOP + 0.007), (x + 0.172, y + 0.105, TOP + 0.006), 0.0024, "spoon", 0.0036, 14)
    # milk and bread
    mx, my = -0.62, 0.13
    lathe("cup_glass", (mx, my, TOP + 0.002), [(0.001, 0.0005), (0.027, 0.0005), (0.0285, 0.004), (0.0345, 0.118), (0.0332, 0.118), (0.0272, 0.009), (0.001, 0.008)], "glass", 72), lathe("cup_milk", (mx, my, TOP + 0.002), [(0.001, 0.0085), (0.0268, 0.0095), (0.0318, 0.092), (0.001, 0.092)], "milk", 72)
    for i in range(3):
        lathe("bread", (0.98 + 0.018 * i, 0.10 - 0.012 * i, TOP + 0.004 + i * 0.021), [(0.001, 0.0), (0.094, 0.001), (0.108, 0.008), (0.106, 0.015), (0.085, 0.020), (0.040, 0.0205), (0.001, 0.0195)], "bread", 72)
    desk_items.quran(), desk_items.misbaha(), extras.dates()


ROOMS = {"makkah": (lambda: hotel("makkah"), 21.42, 24.24), "madinah": (lambda: hotel("madinah"), 24.47, 4.2), "aqsa": (lambda: hotel("aqsa"), 31.78, 276.55), "algiers": (terrace, 36.79, 105.0),
         "tower": (tower, 47.0, -60.0), "cabin": (cabin, 47.0, 150.0), "desert": (tent, 24.0, -95.0), "lab": (lab, 47.0, 120.0), "ramadan": (rooftop, 36.79, 60.0)}
FIRES = {"cabin": ("lamp", "fire"), "desert": ("lamp", "fire")}

if __name__ == "__main__":
    place, out, width, samples = sys.argv[sys.argv.index("--") + 1:][:4]
    build, lat, heading = ROOMS[place]
    pages()
    lights.near(lambda: (build(), tabletop.lay(place)), place, lat, heading, out, int(width), int(samples), FIRES.get(place, ("lamp",)))
