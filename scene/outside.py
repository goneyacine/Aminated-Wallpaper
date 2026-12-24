"""The night outside: old brick houses in an autumn forest, a foggy valley, and a Maghrebi mosque in the same brick."""
import math
import random

import bpy
from mathutils import Vector

import layout as L
import materials
import models
from builder import Builder
from shapes import add, path, tube

SKY_AZ, SKY_EL = (-24, 42), (-2, 25)  # same angles as tools-src/clouds.cpp
STREET = -3.4  # our window is on the second floor
LIVE = False  # True when exporting for the live program, which draws weather, traffic and walkers itself


def item(name):
    return L.ITEMS[name].center, L.ITEMS[name].size


def ease(a, b, v):
    v = max(0.0, min(1.0, (v - a) / (b - a)))
    return v * v * (3 - 2 * v)


def sky(strength=0.30):
    m = bpy.data.materials.new("sky")
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    n.remove(n["Principled BSDF"])
    glow, tex, uv = n.new("ShaderNodeEmission"), n.new("ShaderNodeTexImage"), n.new("ShaderNodeTexCoord")
    tex.image, tex.extension = bpy.data.images.load(str(materials.TEX / "storm_sky.hdr"), check_existing=True), "EXTEND"
    glow.inputs["Strength"].default_value = strength
    link(uv.outputs["UV"], tex.inputs["Vector"])
    # push the dark parts of the clouds down to near black and keep the one bright break
    gamma, tint = n.new("ShaderNodeGamma"), n.new("ShaderNodeMix")
    gamma.inputs["Gamma"].default_value = 1.35
    tint.data_type, tint.blend_type = "RGBA", "ADD"
    tint.inputs["Factor"].default_value, tint.inputs[7].default_value = 1, (0.010, 0.014, 0.026, 1)
    link(tex.outputs["Color"], gamma.inputs["Color"])
    link(gamma.outputs["Color"], tint.inputs[6])
    link(tint.outputs[2], glow.inputs["Color"])
    link(glow.outputs[0], n["Material Output"].inputs["Surface"])
    verts, uvs, faces, a, b, eye = [], [], [], 48, 24, Vector(L.CAMERA["pos"])
    for j in range(b + 1):
        for i in range(a + 1):
            az, el = (math.radians(lo + (hi - lo) * t) for (lo, hi), t in ((SKY_AZ, i / a), (SKY_EL, j / b)))
            verts.append(eye + 1200 * Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))))
            uvs.append((i / a, j / b))
            if i < a and j < b:
                k = j * (a + 1) + i
                faces.append((k, k + 1, k + a + 2, k + a + 1))
    o = add("sky", verts, faces, m, smooth=True, uvs=uvs)
    o.visible_diffuse = o.visible_shadow = False
    world = bpy.data.worlds.new("night")
    bpy.context.scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.0060, 0.0085, 0.0165, 1)
    d = bpy.data.lights.new("moon", "SUN")  # from high behind the house, so it shapes roofs and walls but never enters the room
    d.energy, d.color, d.angle = 0.95, (0.50, 0.66, 1.0), 0.05
    o = bpy.data.objects.new("moon", d)
    o.rotation_mode, o.rotation_quaternion = "QUATERNION", Vector((0.42, 0.70, -0.78)).to_track_quat("-Z", "Y")
    o.visible_glossy = False
    bpy.context.collection.objects.link(o)
    d = bpy.data.lights.new("night", "AREA")
    d.shape, d.size, d.size_y, d.energy, d.color = "RECTANGLE", 2.0, 1.5, 2.4, (0.42, 0.58, 1.0)
    o = bpy.data.objects.new("night", d)
    o.location = (0.62, 1.25, 1.95)
    o.rotation_mode, o.rotation_quaternion = "QUATERNION", Vector((-0.10, -1.0, -0.55)).to_track_quat("-Z", "Y")
    o.visible_camera = o.visible_glossy = o.visible_transmission = False
    bpy.context.collection.objects.link(o)


def light(name, where, energy, color=(1.0, 0.60, 0.28), size=0.12):
    d = bpy.data.lights.new(name, "POINT")
    d.energy, d.color, d.shadow_soft_size = energy, color, size
    o = bpy.data.objects.new(name, d)
    o.location = where
    bpy.context.collection.objects.link(o)
    return o


def ground(x, y):
    """Flat street in front of us, then the land falls into the valley on the right and rises again behind."""
    valley = ease(3, 15, x - max(0, y - 40) * 0.05)
    z = STREET - 4.0 * ease(36, 78, y) * valley + 4.0 * ease(100, 127, y) * valley
    z += (1 - valley) * 7.0 * ease(58, 130, y)
    z += 30 * ease(165, 420, y) + 5 * math.sin(x * 0.021 + 1) * ease(150, 260, y) + 9 * ease(90, 240, x) * ease(120, 260, y)
    return z


def road_x(y):
    """Center of the road that leaves the street and runs down through the valley to the mosque."""
    return 12.5 + 18.5 * ease(32, 84, y) + 19 * ease(84, 124, y)


# ------------------------------------------------------------------ pieces

CELLS = {"warm": [(i % 4, i // 4) for i in range(12)], "tv": [(0, 3)], "night": [(1, 3)], "dark": [(2, 3)], "door": [(3, 3)]}


def pane(b, points, cell):
    """One window showing one painted room."""
    u, v = cell
    b.quad("room", points, [(u / 4 + 0.004, 1 - (v + 1) / 4 + 0.004), ((u + 1) / 4 - 0.004, 1 - (v + 1) / 4 + 0.004), ((u + 1) / 4 - 0.004, 1 - v / 4 - 0.004), (u / 4 + 0.004, 1 - v / 4 - 0.004)])


def window(b, at, x, z, w, h, cell, trim="trim", arch=False, shutters=None, bars=(2, 2), y=0.0):
    """Recessed sash window: room, bars, frame, stone lintel, sill and sometimes shutters."""
    f = y - 0.02
    pane(b, [at(x - w / 2, f, z), at(x + w / 2, f, z), at(x + w / 2, f, z + h), at(x - w / 2, f, z + h)], cell)
    for lo, hi in (((-w / 2 - 0.09, 0), (-w / 2, h)), ((w / 2, 0), (w / 2 + 0.09, h)), ((-w / 2 - 0.09, h), (w / 2 + 0.09, h + 0.09)), ((-w / 2, h / 2 - 0.035), (w / 2, h / 2 + 0.035))):
        b.box(trim, at, (x + lo[0], y - 0.11, z + lo[1]), (x + hi[0], y, z + hi[1]))
    for i in range(1, bars[0]):
        a = x - w / 2 + w * i / bars[0]
        b.box(trim, at, (a - 0.016, y - 0.06, z), (a + 0.016, y - 0.02, z + h))
    for i in range(1, bars[1] * 2):
        if i != bars[1]:
            c = z + h * i / bars[1] / 2
            b.box(trim, at, (x - w / 2, y - 0.055, c - 0.014), (x + w / 2, y - 0.02, c + 0.014))
    b.box("stone", at, (x - w / 2 - 0.20, y - 0.20, z - 0.13), (x + w / 2 + 0.20, y, z))
    if arch:  # fan of bricks over the window
        n = 9
        for i in range(n):
            t0, t1 = math.pi * (0.20 + 0.60 * i / n), math.pi * (0.20 + 0.60 * (i + 0.86) / n)
            r0, r1, c = w * 0.66, w * 0.66 + 0.30, z + h - w * 0.36
            p = [(x - r * math.cos(t), y - 0.05, c + r * math.sin(t)) for r, t in ((r0, t0), (r1, t0), (r1, t1), (r0, t1))]
            b.poly("stone" if i == n // 2 else "brick_trim", [at(*q) for q in p[::-1]])
    else:
        b.box("stone", at, (x - w / 2 - 0.16, y - 0.10, z + h + 0.09), (x + w / 2 + 0.16, y, z + h + 0.34))
    if shutters:
        for s in (-1, 1):
            c = x + s * (w / 2 + 0.36)
            b.box(shutters, at, (c - 0.23, y - 0.08, z - 0.02), (c + 0.23, y, z + h + 0.06))
            for i in range(int(h / 0.11)):
                b.box(shutters, at, (c - 0.18, y - 0.105, z + 0.05 + i * 0.11), (c + 0.18, y - 0.075, z + 0.085 + i * 0.11))


def gable_roof(b, at, x0, x1, y0, y1, z, rise, over=0.45, mat="shingle", along="x"):
    """Two slopes with a ridge along x or y, plus eaves, boards and a gutter."""
    if along == "x":
        m = (y0 + y1) / 2
        slopes = ([(x0 - over, y0 - over), (x1 + over, y0 - over), (x1 + over, m), (x0 - over, m)], [(x1 + over, y1 + over), (x0 - over, y1 + over), (x0 - over, m), (x1 + over, m)])
        run, drop = m - y0, rise * over / (m - y0)
    else:
        m = (x0 + x1) / 2
        slopes = ([(x0 - over, y1 + 0.05), (x0 - over, y0 - over), (m, y0 - over), (m, y1 + 0.05)], [(x1 + over, y0 - over), (x1 + over, y1 + 0.05), (m, y1 + 0.05), (m, y0 - over)])
        run, drop = m - x0, rise * over / (m - x0)
    slant = math.hypot(run + over, rise + drop)
    for s in slopes:
        long = math.dist(s[0], s[1])
        zs = (z - drop, z - drop, z + rise, z + rise)
        top = [at(a, c, h + 0.16) for (a, c), h in zip(s, zs)]
        low = [at(a, c, h) for (a, c), h in zip(s, zs)]
        b.quad(mat, top, ((0, 0), (long / 3.2, 0), (long / 3.2, slant / 3.2), (0, slant / 3.2)))
        b.push("trim", low + top, [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)])
    if along == "x":
        b.rod("gutter", at(x0 - over, y0 - over - 0.05, z - drop + 0.10), at(x1 + over, y0 - over - 0.05, z - drop + 0.10), 0.075)
        b.rod(mat, at(x0 - over, m, z + rise + 0.17), at(x1 + over, m, z + rise + 0.17), 0.09)


def lantern_light(b, at, x, y, z, energy=26):
    """Small wall light beside a door."""
    b.box("iron", at, (x - 0.07, y - 0.16, z + 0.16), (x + 0.07, y, z + 0.20)), b.box("bulb_warm", at, (x - 0.055, y - 0.15, z - 0.06), (x + 0.055, y - 0.04, z + 0.15))
    light("porch_light", at(x, y - 0.35, z), energy)
    HALOS.append((at(x, y - 0.12, z + 0.04), 0.9, 0.30))


HALOS = []


def family_house(b, x, y, z, turn, w, seed, brick, porch_side=1, cells=None, shutters=None, tower=False):
    """An old two-floor brick house: front gable, porch, bay window, chimney, and many small parts."""
    rng, c, s = random.Random(seed), math.cos(turn), math.sin(turn)
    d, floor, base = 9.0, 3.05, 0.75

    def at(a, e, h):
        return Vector((x + a * c - e * s, y + a * s + e * c, z + h))

    cells = iter(cells or [rng.choice(CELLS["warm"]) for _ in range(20)])
    look = lambda: next(cells, CELLS["dark"][0])  # noqa: E731
    top = base + 2 * floor
    b.box("stone", at, (-w / 2 - 0.08, -0.08, -1.2), (w / 2 + 0.08, d, base))
    b.box(brick, at, (-w / 2, 0, base), (w / 2, d, top))
    b.box("brick_trim", at, (-w / 2 - 0.05, -0.05, base + floor - 0.14), (w / 2 + 0.05, d, base + floor + 0.08))
    for i in range(int(w / 0.42)):  # toothed brick band under the eaves
        b.box("brick_trim", at, (-w / 2 + i * 0.42 + 0.06, -0.09, top - 0.30), (-w / 2 + i * 0.42 + 0.28, 0, top - 0.10))
    rise = 3.3
    gable_roof(b, at, -w / 2, w / 2, 0, d, top, rise)
    for side in (-1, 1):  # side gables
        b.poly(brick, [at(side * w / 2, e, h) for e, h in (((0, top), (d, top), (d / 2, top + rise)) if side > 0 else ((d, top), (0, top), (d / 2, top + rise)))])
        for e in (2.4, 6.2):
            for h in (base + 0.75, base + floor + 0.75):
                q = [at(side * (w / 2 + 0.02), e + k * 0.5, h + j * 1.65) for k, j in ((-1, 0), (1, 0), (1, 1), (-1, 1))]
                pane(b, q if side > 0 else [q[1], q[0], q[3], q[2]], rng.choice(CELLS["warm"] + CELLS["dark"] * 9))
                b.box("trim", at, (side * w / 2 - 0.03, e - 0.62, h - 0.12), (side * w / 2 + 0.06, e + 0.62, h))
    # projecting front wing with its own steep gable
    fx = -porch_side * w * 0.235
    fw, fd = w * 0.47, 1.35

    def wing(a, e, h):
        return at(fx + a, e - fd, h)

    b.box("stone", wing, (-fw / 2 - 0.08, -0.08, -1.2), (fw / 2 + 0.08, fd, base))
    b.box(brick, wing, (-fw / 2, 0, base), (fw / 2, fd, top))
    grise = fw * 0.66
    b.poly(brick, [wing(-fw / 2, 0, top), wing(fw / 2, 0, top), wing(0, 0, top + grise)])
    gable_roof(b, wing, -fw / 2, fw / 2, 0, fd + d / 2, top, grise, 0.38, along="y")
    for sgn in (-1, 1):  # carved boards along the gable, with a row of drops
        a, e = wing(sgn * (fw / 2 + 0.38), -0.42, top - grise * 0.76 / fw), wing(0, -0.42, top + grise)
        b.push("trim", [a, e, e - Vector((0, 0, 0.34)), a - Vector((0, 0, 0.30))], [(0, 1, 2, 3), (3, 2, 1, 0)])
        for i in range(9):
            b.ball("trim", a.lerp(e, (i + 0.5) / 9) - Vector((0, 0, 0.36)), 0.075, 1.2, 6)
    b.rod("trim", wing(0, -0.42, top + grise - 0.9), wing(0, -0.42, top + grise + 0.75), 0.05), b.ball("trim", wing(0, -0.42, top + grise + 0.8), 0.11)
    window(b, wing, 0, top + 0.55, 0.72, 1.25, look(), arch=True, bars=(2, 1))
    for sgn in (-1, 1):
        window(b, wing, sgn * fw * 0.235, base + floor + 0.72, 0.86, 1.72, look(), arch=True, shutters=None)
    # bay window on the ground floor
    bw, bd = fw * 0.80, 0.85
    ring = [(-bw / 2, 0), (-bw / 2 + 0.55, -bd), (bw / 2 - 0.55, -bd), (bw / 2, 0)]
    for h0, h1, mat in ((-0.4, base + 0.62, "stone"), (base + 2.42, base + 2.78, "trim")):
        for p, q in zip(ring, ring[1:]):
            b.quad(mat, [wing(p[0], p[1], h0), wing(q[0], q[1], h0), wing(q[0], q[1], h1), wing(p[0], p[1], h1)])
    for i, (p, q) in enumerate(zip(ring, ring[1:])):
        cell = look()
        pane(b, [wing(p[0], p[1], base + 0.62), wing(q[0], q[1], base + 0.62), wing(q[0], q[1], base + 2.42), wing(p[0], p[1], base + 2.42)], cell)
        for t in ((0, 1) if i != 1 else (0, 0.333, 0.667, 1)):
            g = (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
            b.box("trim", wing, (g[0] - 0.055, g[1] - 0.055, base + 0.62), (g[0] + 0.055, g[1] + 0.055, base + 2.42))
        for h in (1.22, 1.84):
            b.rod("trim", wing(p[0], p[1] - 0.02, base + h), wing(q[0], q[1] - 0.02, base + h), 0.022, sides=4)
    cap = [(-bw / 2 - 0.15, 0), (-bw / 2 + 0.48, -bd - 0.18), (bw / 2 - 0.48, -bd - 0.18), (bw / 2 + 0.15, 0)]
    for p, q in zip(cap, cap[1:]):
        b.quad("copper", [wing(p[0], p[1], base + 2.78), wing(q[0], q[1], base + 2.78), wing(q[0] * 0.55, 0, base + 3.35), wing(p[0] * 0.55, 0, base + 3.35)])
    # porch with posts, railing, steps, door and swing
    px, pw, pd = porch_side * w * 0.235, w * 0.53, 2.15

    def porch(a, e, h):
        return at(px + a, e - pd, h)

    b.box("planks", porch, (-pw / 2, 0, base - 0.18), (pw / 2, pd, base))
    for i in range(int(pw / 0.24)):
        b.box("trim", porch, (-pw / 2 + i * 0.24, 0.02, -0.5), (-pw / 2 + i * 0.24 + 0.17, 0.05, base - 0.18))
    posts = [-pw / 2 + 0.12, -pw / 2 + pw * 0.36, pw / 2 - pw * 0.22, pw / 2 - 0.12]
    for a in posts:
        b.box("trim", porch, (a - 0.085, 0.05, base), (a + 0.085, 0.22, base + 0.95)), b.rod("trim", porch(a, 0.135, base + 0.95), porch(a, 0.135, base + 2.45), 0.07)
        b.box("trim", porch, (a - 0.12, 0.02, base + 2.40), (a + 0.12, 0.25, base + 2.55))
        for sgn in (-1, 1):
            for i in range(4):  # curved brackets
                t0, t1 = i * math.pi / 8, (i + 1) * math.pi / 8
                b.rod("trim", porch(a + sgn * 0.48 * (1 - math.cos(t0)), 0.135, base + 2.0 + 0.45 * math.sin(t0)), porch(a + sgn * 0.48 * (1 - math.cos(t1)), 0.135, base + 2.0 + 0.45 * math.sin(t1)), 0.025, sides=4)
    door = (posts[1] + posts[2]) / 2
    for p, q in ((posts[0], posts[1]), (posts[2], posts[3])):
        b.box("trim", porch, (p, 0.10, base + 0.82), (q, 0.17, base + 0.90)), b.box("trim", porch, (p, 0.11, base + 0.12), (q, 0.16, base + 0.18))
        for i in range(int((q - p) / 0.13)):
            b.rod("trim", porch(p + 0.10 + i * 0.13, 0.135, base + 0.16), porch(p + 0.10 + i * 0.13, 0.135, base + 0.84), 0.020, sides=5)
    b.box("trim", porch, (-pw / 2 - 0.05, 0.0, base + 2.55), (pw / 2 + 0.05, 0.27, base + 2.82))
    lo, hi = base + 2.80, base + 3.55
    roof = [porch(-pw / 2 - 0.3, -0.35, lo), porch(pw / 2 + 0.3, -0.35, lo), porch(pw / 2 + 0.3, pd, hi), porch(-pw / 2 - 0.3, pd, hi)]
    b.quad("shingle", roof, ((0, 0), (pw / 3.2, 0), (pw / 3.2, 0.8), (0, 0.8)))
    b.push("trim", [*roof, *(p - Vector((0, 0, 0.12)) for p in roof)], [(4, 5, 1, 0), (7, 6, 5, 4)]), b.rod("gutter", roof[0] + Vector((0, 0, 0.02)), roof[1] + Vector((0, 0, 0.02)), 0.06)
    for i in range(4):
        b.box("stone", porch, (door - 0.85, -0.32 * (i + 1), -0.6), (door + 0.85, -0.32 * i, base - 0.19 * (i + 1)))
    for sgn in (-1, 1):
        b.rod("iron", porch(door + sgn * 0.80, 0.05, base + 0.88), porch(door + sgn * 0.80, -1.25, 0.95), 0.025), b.rod("iron", porch(door + sgn * 0.80, -1.25, 0.95), porch(door + sgn * 0.80, -1.25, 0.0), 0.022)
    b.box("door", porch, (door - 0.50, pd - 0.06, base), (door + 0.50, pd, base + 2.12))
    pane(b, [porch(door - 0.30, pd - 0.075, base + 1.05), porch(door + 0.30, pd - 0.075, base + 1.05), porch(door + 0.30, pd - 0.075, base + 1.90), porch(door - 0.30, pd - 0.075, base + 1.90)], CELLS["door"][0])
    pane(b, [porch(door - 0.50, pd - 0.07, base + 2.20), porch(door + 0.50, pd - 0.07, base + 2.20), porch(door + 0.50, pd - 0.07, base + 2.50), porch(door - 0.50, pd - 0.07, base + 2.50)], CELLS["door"][0])
    b.ball("brass_far", porch(door + 0.38, pd - 0.11, base + 1.0), 0.045), b.box("mat", porch, (door - 0.4, pd - 0.75, base), (door + 0.4, pd - 0.15, base + 0.02))
    for q in ((-0.62, 0), (0.56, 0)):
        b.box("trim", porch, (door + q[0], pd - 0.10, base), (door + q[0] + 0.07, pd, base + 2.62))
    lantern_light(b, porch, door + 0.86, pd, base + 1.75)
    window(b, porch, posts[0] + (posts[1] - posts[0]) * 0.40, base + 0.72, 0.95, 1.55, look(), y=pd)
    sx = (posts[2] + posts[3]) / 2  # porch chair and pots
    for i in range(5):
        b.box("trim", porch, (sx - 0.02 + (i - 2) * 0.10, pd - 0.50, base + 0.42), (sx + 0.05 + (i - 2) * 0.10, pd - 0.44, base + 1.10))
    b.box("trim", porch, (sx - 0.27, pd - 1.0, base + 0.38), (sx + 0.27, pd - 0.45, base + 0.43))
    for a, e in ((-0.25, 0.97), (0.22, 0.97), (-0.25, 0.48), (0.22, 0.48)):
        b.box("trim", porch, (sx + a, pd - e, base), (sx + a + 0.05, pd - e + 0.05, base + 0.40))
    for a in (door - 1.02, door + 1.02):
        b.rod("clay_far", porch(a, 0.45, base), porch(a, 0.45, base + 0.28), 0.12, 0.16)
        b.leaves("hedge_leaf", rng, lambda a=a: porch(a + rng.gauss(0, 0.13), 0.45 + rng.gauss(0, 0.13), base + 0.46 + rng.gauss(0, 0.13)), 90, 0.055)
    # upper windows over the porch
    n = 2 if pw > 4.2 else 1
    for i in range(n):
        window(b, at, px + (i - (n - 1) / 2) * pw * 0.48, base + floor + 0.72, 0.95, 1.72, look(), shutters=shutters)
    # chimneys with pots, a cap and a little smoke
    for a, e, tall in ((porch_side * w * 0.36, d * 0.45, 2.6), (-porch_side * w * 0.44, d * 0.75, 2.1)):
        t = top + rise * (1 - abs(e - d / 2) / (d / 2))
        b.box(brick, at, (a - 0.45, e - 0.32, t - 1.4), (a + 0.45, e + 0.32, t + tall - 1.0)), b.box("stone", at, (a - 0.55, e - 0.42, t + tall - 1.0), (a + 0.55, e + 0.42, t + tall - 0.84))
        for k in (-0.2, 0.2):
            b.rod("clay_far", at(a + k, e, t + tall - 0.84), at(a + k, e, t + tall - 0.38), 0.13, 0.10)
        if e < d / 2:
            SMOKE.append(at(a, e, t + tall - 0.4))
    for a in (-w / 2 - 0.09, w / 2 + 0.09):
        b.rod("gutter", at(a, -0.40, top + 0.02), at(a, -0.08, top - 0.55), 0.05), b.rod("gutter", at(a, -0.08, top - 0.55), at(a, -0.08, 0.1), 0.05)
    ax = at(-porch_side * w * 0.30, d * 0.60, top + rise * 0.78)  # aerial and dish
    b.rod("iron", ax, ax + Vector((0, 0, 2.2)), 0.022)
    for i, ln in enumerate((0.9, 0.75, 0.6, 0.5, 0.42)):
        b.rod("iron", ax + Vector((-ln / 2, -0.35 + i * 0.18, 2.1)), ax + Vector((ln / 2, -0.35 + i * 0.18, 2.1)), 0.012, sides=4)
    b.rod("iron", ax + Vector((0, -0.4, 2.1)), ax + Vector((0, 0.5, 2.1)), 0.014, sides=4)
    # ivy up one corner, already turning red
    ix = -porch_side * (w / 2 - 0.15)
    b.leaves("ivy", rng, lambda: at(ix + abs(rng.gauss(0, 0.55)) * porch_side, -0.06 - (fd if abs(ix - fx) < fw / 2 + 0.1 else 0), abs(rng.gauss(0, 2.4)) + 0.2), 900, 0.075)
    return at


SMOKE = []
LEAVES = []  # one row per live maple leaf
TINT = {"maple_red": 0, "maple_orange": 1, "maple_gold": 2}


def maple(name, x, y, z, tall, seed, count=16000, size=0.075, mat="maple", spread=0.36, detail=True):
    """A maple with limbs, twigs and real five-pointed leaves. Every leaf stores how it moves in the wind."""
    t, root = random.Random(seed), Vector((x, y, z + tall * 0.42))
    r = tall * spread
    tube("trunk", (x, y, z - 0.5), root, tall * 0.026, "bark", tall * 0.016, 12)
    limbs = []
    for i in range(12):
        a, up = i * 2.4 + t.uniform(-0.3, 0.3), t.uniform(0.15, 1.5)
        d = Vector((math.cos(a), math.sin(a), up)).normalized()
        start = root - Vector((0, 0, tall * t.uniform(0.0, 0.10)))
        end = start + d * tall * t.uniform(0.22, 0.36)
        path("limb", [start, (start + end) / 2 + Vector((0, 0, tall * 0.015)), end], tall * 0.0060, "bark")
        for _ in range(6):
            q = (d + Vector((t.gauss(0, 0.7), t.gauss(0, 0.7), t.gauss(0.05, 0.45)))).normalized()
            tip = end + q * tall * t.uniform(0.07, 0.17)
            if detail:
                path("twig", [end, (end + tip) / 2, tip], tall * 0.0018, "bark")
            limbs.append((start, end, tip, t.uniform(0, 6.283)))
    outline = [(0, -0.55), (0.10, -0.16), (0.52, -0.28), (0.40, 0.02), (0.78, 0.34), (0.34, 0.34), (0.26, 0.52), (0, 1.0), (-0.26, 0.52), (-0.34, 0.34), (-0.78, 0.34), (-0.40, 0.02), (-0.52, -0.28), (-0.10, -0.16)]
    simple = [(0, -0.6), (0.6, 0.0), (0, 1.0), (-0.6, 0.0)]
    shape = outline if detail else simple
    verts, uvs, faces, pivots, flex, phase = [], [], [], [], [], []
    for _ in range(count):
        start, end, tip, beat = t.choice(limbs)
        along = t.random() ** 0.6
        c = end.lerp(tip, along) if t.random() < 0.82 else start.lerp(end, 0.45 + 0.55 * along)
        at = c + Vector((t.gauss(0, 1), t.gauss(0, 1), t.gauss(0, 0.8))) * tall * 0.030
        out = ((tip - end).normalized() * 0.4 + Vector((t.gauss(0, 1), t.gauss(0, 1), t.gauss(-0.7, 0.6)))).normalized()
        across = out.cross(Vector((t.gauss(0, 0.8), t.gauss(0, 0.8), 1))).normalized()
        s, k = size * t.uniform(0.75, 1.3), len(verts)
        verts += [at + across * a * s + out * b * s for a, b in shape]
        uvs += [(0.5 + a / 1.6, (b + 0.6) / 1.6) for a, b in shape]
        faces.append(tuple(range(k, k + len(shape))))
        m = len(shape)
        LEAVES.append((*at, s, *across, TINT.get(mat, 1), *out, t.random(), *start, min(1.0, (at - start).length / r), beat + t.uniform(-0.4, 0.4), 0.0, 0.0, 0.0))
        pivots += [tuple(start)] * m
        flex += [min(1.0, (at - start).length / r)] * m
        phase += [beat + t.uniform(-0.4, 0.4)] * m
    o = add(name, verts, faces, mat, uvs=uvs)
    for key, kind, field, data in (("wind_pivot", "FLOAT_VECTOR", "vector", [c for p in pivots for c in p]), ("wind_flex", "FLOAT", "value", flex), ("wind_phase", "FLOAT", "value", phase)):
        o.data.attributes.new(key, kind, "POINT").data.foreach_set(field, data)
    return o


def street_lamp(b, x, y, z, energy, tall=4.6, side=1):
    if tall > 4:  # old cast-iron lamp from the model library, with our own light inside
        for o in models.place("street_lamp_01", "lamp_post", (x, y, z), 4.7, 0.3 * side):
            o.visible_shadow = False
        c = Vector((x, y, z + 4.7 * 0.885))
        b.ball("lamp_glass", c, 0.125, 1.5, 10)
        if energy:
            light("street_light", c - Vector((0, 0.25, 0.10)), energy, (1.0, 0.62, 0.30), 0.14)
        HALOS.append((c, 2.6, 0.55))
        return
    b.rod("iron", (x, y, z), (x, y, z + 0.55), 0.13, 0.09), b.rod("iron", (x, y, z + 0.5), (x, y, z + tall), 0.055, 0.042)
    b.rod("iron", (x, y, z + tall - 0.25), (x + side * 0.55, y, z + tall + 0.05), 0.030)
    c = Vector((x + side * 0.55, y, z + tall - 0.18))
    b.rod("iron", c + Vector((0, 0, 0.18)), c + Vector((0, 0, 0.30)), 0.24, 0.05, 10), b.ball("lamp_glass", c, 0.17, 1.25, 10)
    if energy:
        light("street_light", c - Vector((0, 0.0, 0.32)), energy, (1.0, 0.62, 0.30), 0.14)
    HALOS.append((c, 2.6, 0.55))


def car(x, y, z, turn, kind, lights=False):
    """A car from the pack, nose toward -X before turning. The live program drives the ones with lights on."""
    if LIVE and lights:
        return
    models.place_car(kind, "car", (x, y, z), turn)
    if lights:
        c, s = math.cos(turn), math.sin(turn)
        at = lambda a, e, h: Vector((x + a * c - e * s, y + a * s + e * c, z + h))  # noqa: E731
        for sgn in (-1, 1):
            HALOS.append((at(-2.4, sgn * 0.62, 0.68), 1.7, 0.60)), HALOS.append((at(2.4, sgn * 0.70, 0.78), 0.8, -0.35))
        light("headlights", at(-3.0, 0, 0.75), 95, (1.0, 0.90, 0.72), 0.10), light("tail_glow", at(2.9, 0, 0.7), 9, (1.0, 0.10, 0.04), 0.10)


def person(b, x, y, z, turn, coat, umbrella=None, tall=1.72):
    if LIVE:
        return
    c, s, k = math.cos(turn), math.sin(turn), tall / 1.72

    def at(a, e, h):
        return Vector((x + (a * c - e * s) * k, y + (a * s + e * c) * k, z + h * k))

    for sgn, step in ((-1, 0.14), (1, -0.12)):
        b.rod("trousers", at(sgn * 0.09, step, 0.04), at(sgn * 0.08, 0, 0.86), 0.065, 0.085, 7), b.box("trousers", at, (sgn * 0.09 - 0.05, step - 0.16, 0), (sgn * 0.09 + 0.05, step + 0.08, 0.08))
    b.rod(coat, at(0, 0, 0.62), at(0, 0, 1.18), 0.21, 0.19, 9), b.rod(coat, at(0, 0, 1.18), at(0, 0, 1.44), 0.20, 0.09, 9), b.rod(coat, at(-0.21, 0.0, 1.36), at(-0.26, 0.02, 0.86), 0.055, sides=6)
    b.ball("skin", at(0, 0, 1.60), 0.105 * k, 1.2, 8), b.ball("trousers", at(0, 0.03, 1.65), 0.112 * k, 0.95, 8)
    if umbrella:
        b.rod(coat, at(0.20, 0, 1.36), at(0.20, -0.22, 1.18), 0.05, sides=6), b.rod("iron", at(0.16, -0.24, 1.10), at(0.10, -0.10, 2.10), 0.010, sides=4)
        n, top, p, f = 10, at(0.10, -0.10, 2.14), [], []
        for r, h in ((0.02, 0.0), (0.30, -0.07), (0.50, -0.19), (0.60, -0.33)):
            p += [top + Vector((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), h - (0.035 if i % 2 and r > 0.4 else 0))) for i in range(n)]
        for j in range(3):
            f += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
        b.push(umbrella, p, f)
    else:
        b.rod(coat, at(0.21, 0.0, 1.36), at(0.25, -0.04, 0.86), 0.055, sides=6)


# ------------------------------------------------------------------ places

def near_street(b):
    """The part of town right below the window."""
    n, verts, uvs, faces = 90, [], [], []
    for j in range(n + 1):
        for i in range(n + 1):
            gx, gy = -110 + 330 * i / n, 8 + 470 * (j / n) ** 1.6
            verts.append((gx, gy, ground(gx, gy) - 0.05))
            uvs.append((gx / 6, gy / 6))
            if i < n and j < n:
                k = j * (n + 1) + i
                faces.append((k, k + 1, k + n + 2, k + n + 1))
    add("land", verts, faces, "forest_floor", smooth=True, uvs=uvs)
    flat = lambda a, e, h: Vector((a, e, STREET + h))  # noqa: E731
    for y0, y1, h, mat, tile in ((25.6, 33.0, 0.02, "road", 5.0), (23.2, 25.6, 0.16, "paving", 2.4), (33.0, 35.2, 0.16, "paving", 2.4)):
        for i in range(60):
            a, c = -60 + i * 2.0, -58 + i * 2.0
            if mat == "paving" and y0 > 30 and 9.3 < a + 1 < 15.7:
                continue
            b.quad(mat, [flat(a, y0, h), flat(c, y0, h), flat(c, y1, h), flat(a, y1, h)], ((a / tile, y0 / tile), (c / tile, y0 / tile), (c / tile, y1 / tile), (a / tile, y1 / tile)))
    for y0 in (25.6, 32.86):
        b.box("stone", flat, (-60, y0 - 0.02, 0), (60, y0 + 0.14, 0.18))
    for i in range(24):
        b.box("line", flat, (-48 + i * 4.0, 29.2, 0.024), (-46.2 + i * 4.0, 29.32, 0.030))
    for i in range(9):  # crossing
        b.box("line", flat, (3.2, 26.1 + i * 0.76, 0.024), (6.0, 26.5 + i * 0.76, 0.030))
    prev = None
    for i in range(64):  # the road down into the valley
        y = 33 + i * 1.5
        x, half = road_x(y), 3.1
        row = [Vector((x + e * half, y, ground(x, y) + 0.05)) for e in (-1.42, -1.0, 1.0, 1.42)]
        if prev:
            v0, v1 = (y - 1.5) / 5, y / 5
            b.quad("road", [prev[1], prev[2], row[2], row[1]], ((0, v0), (1.2, v0), (1.2, v1), (0, v1)))
            up = Vector((0, 0, 0.13))
            for k, side in ((1, -0.14), (2, 0.14)):  # stone curb: its face down to the road, and a narrow top
                low, lip = Vector((0, 0, -0.10)), Vector((side, 0, 0.135))
                b.quad("stone", [prev[k] + low, row[k] + low, row[k] + lip - Vector((side, 0, 0)), prev[k] + lip - Vector((side, 0, 0))])
                b.quad("stone", [prev[k] + lip - Vector((side, 0, 0)), row[k] + lip - Vector((side, 0, 0)), row[k] + lip, prev[k] + lip])
            for p, q in ((0, 1), (2, 3)):
                b.quad("paving", [prev[p] + up, prev[q] + up, row[q] + up, row[p] + up], ((0, v0 * 2), (0.6, v0 * 2), (0.6, v1 * 2), (0, v1 * 2)))
        prev = row
    street_lamp(b, -1.2, 34.0, STREET + 0.15, 620, side=-1), street_lamp(b, 8.6, 34.2, STREET + 0.15, 700), street_lamp(b, -15.5, 34.0, STREET + 0.15, 480), street_lamp(b, 17.2, 24.6, STREET + 0.15, 520, side=-1)
    car(-4.4, 31.7, STREET + 0.02, 0.0, "wagon"), car(-11.8, 31.8, STREET + 0.02, 0.0, "minivan"), car(3.2, 27.7, STREET + 0.02, 3.14, "sedan", lights=True), car(21.5, 31.7, STREET + 0.02, 0.0, "pickup")
    car(-14.6, 37.6, STREET + 0.12, 1.62, "suv" if "suv" in models.cars() else "compact")
    person(b, 7.3, 34.3, STREET + 0.16, 1.4, "coat_a", "umbrella_red"), person(b, -6.4, 34.4, STREET + 0.16, -1.6, "coat_b", "umbrella_dark"), person(b, -5.7, 34.5, STREET + 0.16, -1.6, "coat_a", None, 1.18)
    rng = random.Random(5)
    for x0, x1, y0 in ((-15.2, -2.6, 35.35), (0.2, 8.9, 35.35), (17.0, 30, 35.35)):  # low iron fences with hedges behind
        for i in range(int((x1 - x0) / 0.16)):
            if 0.30 < (i * 0.16 % 9.5) / 9.5 < 0.44:
                continue
            a = x0 + i * 0.16
            b.rod("iron", flat(a, y0, 0.1), flat(a, y0, 0.98), 0.012, sides=4), b.ball("iron", flat(a, y0, 1.01), 0.024, 1.4, 4)
        for h in (0.25, 0.85):
            b.rod("iron", flat(x0, y0, h), flat(x1, y0, h), 0.014, sides=4)
        b.leaves("hedge_leaf", rng, lambda: flat(rng.uniform(x0, x1), y0 + 0.75 + rng.uniform(-0.32, 0.32), 0.12 + rng.uniform(0, 0.85)), int((x1 - x0) * 420), 0.050)
    for x, y in ((-0.2, 35.0), (16.6, 34.9)):  # letter boxes and bins
        b.rod("iron", flat(x, y, 0.1), flat(x, y, 1.0), 0.035), b.box("paint_red", flat, (x - 0.13, y - 0.24, 1.0), (x + 0.13, y + 0.24, 1.26))
    models.place("metal_trash_can", "bins", flat(10.4, 35.9, 0.1), 0.98, 0.2)
    models.place("fire_hydrant", "hydrant", flat(1.6, 34.3, 0.16), 0.86, 0.15)
    models.place("power_box_01", "power_box", flat(-17.6, 35.7, 0.1), 1.15, 0.05)
    models.place("concrete_cat_statue", "stone_cat", flat(6.35, 37.4, 0.45), 0.42, 0.5)
    for i, (x, tall) in enumerate(((-14.4, 1.0), (-9.6, 0.9), (-5.6, 1.1), (1.4, 1.0), (7.4, 0.9), (24.0, 1.1))):
        models.place("shrub_04", "garden_shrub", flat(x, 36.6, 0.05), tall, i * 1.1)
    b.leaves("fallen", rng, lambda: flat(rng.uniform(-26, 26), rng.choice((rng.uniform(23.3, 35.2), rng.gauss(33.1, 0.35), rng.gauss(25.8, 0.35))), 0.19), 5200, 0.070, 0.12)
    # power poles and wires cross the street
    poles = [(-19, 24.4), (-1.8, 24.0), (15.2, 24.4), (36, 24.0)]
    for x, y in poles:
        b.rod("bark", flat(x, y, 0), flat(x, y, 8.4), 0.14, 0.10), b.rod("bark", flat(x - 1.1, y, 7.7), flat(x + 1.1, y, 7.7), 0.06)
    for (xa, ya), (xb, yb) in zip(poles, poles[1:]):
        for off in (-1.0, 0.0, 1.0):
            path("wire", [flat(xa + (xb - xa) * t + off, ya + (yb - ya) * t, 7.85 - 1.0 * 4 * t * (1 - t)) for t in (i / 10 for i in range(11))], 0.012, "iron")


def near_houses(b):
    w = CELLS["warm"]
    family_house(b, -8.4, 39.6, STREET + 0.1, 0.03, 9.6, 3, "brick_a", 1, [w[0], w[2], w[6], w[1], w[4], w[8], w[5], w[10], w[3]], "shutter")
    family_house(b, 3.9, 39.9, STREET + 0.1, -0.02, 8.6, 8, "brick_b", -1, [w[6], w[1], w[3], w[7], w[9], w[0], w[11], w[4], w[2]], None)
    family_house(b, 33.5, 42.5, STREET - 0.2, -0.22, 9.2, 14, "brick_a", 1, [w[3], w[10], w[5], w[8], w[0], w[2]], "shutter_blue")
    family_house(b, -21.5, 40.4, STREET + 0.1, 0.10, 9.0, 19, "brick_c", -1, None, None)
    maple("maple_near", -2.3, 37.3, STREET, 10.5, 1, 15000, 0.12, "maple_orange")
    maple("maple_near", 27.2, 38.5, STREET - 0.1, 9.0, 2, 14000, 0.12, "maple_red")
    maple("maple_near", -15.0, 37.4, STREET, 9.0, 4, 10000, 0.12, "maple_gold")
    for x, y, tall, seed, mat in ((-19.5, 53, 15.5, 21, "maple_orange"), (-13.0, 55, 17.0, 22, "maple_gold"), (-6.6, 52, 15.0, 23, "maple_red"), (-0.8, 56, 17.5, 24, "maple_orange"), (4.6, 53, 15.5, 25, "maple_gold"), (38.5, 49, 14.5, 26, "maple_orange"), (46.5, 55, 17.0, 27, "maple_red")):
        maple("maple_behind", x, y, ground(x, y) - 0.2, tall, seed, 8500, 0.17, mat, 0.40, detail=False)  # tall trees rising over the roofs
    maple("maple_garden", -7.9, 37.0, STREET, 5.6, 31, 6500, 0.10, "maple_gold"), maple("maple_garden", -20.0, 37.2, STREET, 7.5, 33, 6500, 0.11, "maple_red")
    maple("maple_window", 11.6, 11.6, -4.6, 10.0, 7, 21000, 0.080, "maple_orange")
    rng = random.Random(12)
    b.box("iron", lambda a, e, h: Vector((a, e, STREET + h)), (-5.3, 36.9, 0.4), (-3.9, 37.3, 0.46))
    c = Vector((9.1, 35.5, STREET + 1.03))  # a cat keeps watch on the fence
    b.ball("cat", c + Vector((0, 0, 0.16)), 0.13, 1.35, 8), b.ball("cat", c + Vector((-0.05, -0.05, 0.40)), 0.085, 0.95, 8)
    for s in (-1, 1):
        b.rod("cat", c + Vector((-0.05 + s * 0.045, -0.05, 0.45)), c + Vector((-0.05 + s * 0.055, -0.05, 0.54)), 0.028, 0.004, 5)
    b.leaves("fallen", rng, lambda: (rng.uniform(-14, 9), rng.uniform(35.6, 38.4), STREET + 0.12 + rng.uniform(0, 0.05)), 2600, 0.08, 0.12)


def shop(b, x, y, z, turn, w, brick, front, awning, seed):
    """Two-floor corner building: lit shop below, flat above."""
    c, s, rng = math.cos(turn), math.sin(turn), random.Random(seed)

    def at(a, e, h):
        return Vector((x + a * c - e * s, y + a * s + e * c, z + h))

    d, h = 9, 4.35
    b.box(brick, at, (-w / 2, 0, -2), (w / 2, d, h)), b.box("stone", at, (-w / 2 - 0.2, -0.2, h), (w / 2 + 0.2, d, h + 0.35))
    for i in range(int(w / 0.5)):
        b.box("brick_trim", at, (-w / 2 + i * 0.5 + 0.1, -0.14, h - 0.35), (-w / 2 + i * 0.5 + 0.34, 0, h - 0.02))
    b.quad(front, [at(-w / 2 + 0.5, -0.03, 0.75), at(w / 2 - 1.7, -0.03, 0.75), at(w / 2 - 1.7, -0.03, 2.95), at(-w / 2 + 0.5, -0.03, 2.95)])
    pane(b, [at(w / 2 - 1.35, -0.03, 0.15), at(w / 2 - 0.45, -0.03, 0.15), at(w / 2 - 0.45, -0.03, 2.95), at(w / 2 - 1.35, -0.03, 2.95)], CELLS["door"][0])
    b.box("shutter", at, (-w / 2 + 0.3, -0.12, 0.0), (w / 2 - 1.6, 0, 0.75)), b.box("shutter", at, (-w / 2 + 0.3, -0.16, 2.95), (w / 2 - 0.3, 0, 3.55))
    for a in (-w / 2 + 0.42, -w / 2 + 0.42 + (w - 2.2) / 3, -w / 2 + 0.42 + 2 * (w - 2.2) / 3, w / 2 - 1.62, w / 2 - 0.38):
        b.box("shutter", at, (a - 0.05, -0.12, 0), (a + 0.05, 0, 2.95))
    for i in range(12):  # striped awning
        a0, a1 = -w / 2 + 0.3 + (w - 0.6) * i / 12, -w / 2 + 0.3 + (w - 0.6) * (i + 1) / 12
        b.push(awning if i % 2 else "trim", [at(a0, -1.4, 2.55), at(a1, -1.4, 2.55), at(a1, -0.1, 3.15), at(a0, -0.1, 3.15), at(a0, -1.4, 2.33), at(a1, -1.4, 2.33)], [(0, 1, 2, 3), (4, 5, 1, 0)])
    for i in range(5):  # little lamps over the sign board
        a = -w / 2 + w * (i + 0.5) / 5
        b.rod("iron", at(a, 0, 3.95), at(a, -0.55, 4.0), 0.02), b.ball("lamp_glass", at(a, -0.55, 3.86), 0.085, 0.8, 6)
    for a in (-w * 0.25, w * 0.2):
        light("shop_light", at(a, -1.6, 2.1), 190, (1.0, 0.62, 0.30), 0.3), HALOS.append((at(a, -0.3, 1.9), 3.6, 0.36))
    return at


def valley(b):
    """Cafe, bookshop and little square at the foot of the hill, then houses thinning out into the trees."""
    cx, sx = road_x(84) - 9.0, road_x(84) + 9.2
    shop(b, cx, 84.5, ground(cx, 84), -0.08, 9.5, "brick_a", "cafe", "awning_red", 2), shop(b, sx, 86.5, ground(sx, 86), 0.14, 9.0, "brick_c", "bookshop", "awning_green", 5)
    for i, (dx, dy) in enumerate(((-3.0, -3.2), (0.0, -3.6), (2.6, -3.0))):  # tables under parasols
        p = Vector((cx + dx, 84.5 + dy, ground(cx + dx, 84.5 + dy)))
        b.rod("iron", p, p + Vector((0, 0, 2.35)), 0.03), b.rod("awning_red" if i % 2 else "trim", p + Vector((0, 0, 2.05)), p + Vector((0, 0, 2.55)), 1.15, 0.04, 8), b.rod("planks", p + Vector((0, 0, 0.72)), p + Vector((0, 0, 0.76)), 0.42, sides=12)
    square = Vector((road_x(74) - 11.5, 72.0, ground(road_x(74) - 11.5, 72.0) + 0.12))
    b.rod("paving_round", square - Vector((0, 0, 0.8)), square, 6.4, sides=40), b.rod("stone", square, square + Vector((0, 0, 0.5)), 1.5, sides=20), b.rod("puddle", square + Vector((0, 0, 0.42)), square + Vector((0, 0, 0.44)), 1.3, sides=20)
    b.rod("stone", square, square + Vector((0, 0, 1.5)), 0.20, 0.14, 10), b.rod("stone", square + Vector((0, 0, 1.45)), square + Vector((0, 0, 1.6)), 0.25, 0.62, 14)
    for a in (0.5, 2.2, 3.9, 5.5):  # benches
        c, s = math.cos(a), math.sin(a)
        at = lambda e, f, h, c=c, s=s: square + Vector(((4.3 + f) * c - e * s, (4.3 + f) * s + e * c, h))  # noqa: E731
        for i in range(4):
            b.box("planks", at, (-0.8, -0.05 + i * 0.12, 0.44), (0.8, 0.04 + i * 0.12, 0.48)), b.box("planks", at, (-0.8, 0.44, 0.58 + i * 0.11), (0.8, 0.48, 0.66 + i * 0.11))
        for e in (-0.7, 0.7):
            b.box("iron", at, (e - 0.03, -0.05, 0), (e + 0.03, 0.46, 0.44))
    for y, e, sd in ((46, 420, 1), (57, 420, -1), (68, 440, 1), (79, 460, -1), (91, 420, 1), (102, 360, -1), (113, 330, 1), (123, 300, -1)):
        x = road_x(y) + sd * 4.0
        street_lamp(b, x, y, ground(x, y), e, side=-sd)
    for dx, y, turn, coat, um in ((-4.0, 78.6, 0.4, "coat_a", "umbrella_yellow"), (-3.6, 74.0, 2.0, "coat_b", "umbrella_dark"), (4.1, 83.0, -1.0, "coat_b", "umbrella_red"), (4.8, 83.2, -1.0, "coat_a", None), (-3.9, 60.4, 3.0, "coat_a", "umbrella_dark"), (3.8, 50.5, 0.2, "coat_b", "umbrella_yellow")):
        x = road_x(y) + dx
        person(b, x, y, ground(x, y) + 0.12, turn, coat, um)
    car(road_x(56) + 1.5, 56, ground(road_x(56), 56) + 0.08, -1.20, "sedan", lights=True), car(road_x(74) - 1.6, 74, ground(road_x(74), 74) + 0.08, 1.95, "wagon", lights=True), car(sx - 1.0, 81.6, ground(sx, 81.6) + 0.06, 0.2, "hatchback"), car(cx + 7.6, 79.5, ground(cx + 7.6, 79.5) + 0.06, 1.2, "coupe")
    rng = random.Random(31)
    spots = []
    for _ in range(900):
        y = 52 + 175 * rng.random() ** 0.9
        x = rng.uniform(-0.30, 0.66) * y * 1.2 + rng.uniform(-8, 8)
        if abs(x - road_x(y)) < 9 or (y < 100 and 12 < x < 52) or y < 60 and x < 34:
            continue
        u, v, _ = L.project((x, y, ground(x, y) + 10.5))
        if 0.640 < u < 0.915 and y < L.MOSQUE_Y + 24 and v < 0.378 or any(math.hypot(x - a, y - e) < 14 for a, e in spots):
            continue
        spots.append((x, y))
        if len(spots) > 62:
            break
    for x, y in spots:
        cottage(b, x, y, ground(x, y), rng.uniform(-0.5, 0.5), rng, y < 120)


def cottage(b, x, y, z, turn, rng, fine):
    """Simpler brick house for the middle distance."""
    c, s, w, d = math.cos(turn), math.sin(turn), rng.uniform(7, 10), rng.uniform(7, 9)

    def at(a, e, h):
        return Vector((x + a * c - e * s, y + a * s + e * c, z + h))

    brick, h, rise = rng.choice(("brick_a", "brick_b", "brick_c")), rng.choice((3.4, 6.2, 6.2)), rng.uniform(2.6, 3.8)
    b.box(brick, at, (-w / 2, 0, -2), (w / 2, d, h)), gable_roof(b, at, -w / 2, w / 2, 0, d, h, rise, 0.4)
    for sgn in (-1, 1):
        b.poly(brick, [at(sgn * w / 2, e, q) for e, q in (((0, h), (d, h), (d / 2, h + rise)) if sgn > 0 else ((d, h), (0, h), (d / 2, h + rise)))])
    if rng.random() < 0.7:
        g = rng.uniform(-w * 0.2, w * 0.2)
        gw = w * 0.42
        b.poly(brick, [at(g - gw / 2, -0.35, h - 0.1), at(g + gw / 2, -0.35, h - 0.1), at(g, -0.35, h + gw * 0.62)]), b.box(brick, at, (g - gw / 2, -0.35, -1), (g + gw / 2, 0.1, h - 0.1))
        gable_roof(b, lambda a, e, q: at(g + a, e - 0.35, q), -gw / 2, gw / 2, 0, d / 2, h - 0.1, gw * 0.62, 0.3, along="y")
    a = rng.choice((-1, 1)) * w * 0.32
    b.box(brick, at, (a - 0.4, d * 0.5, h), (a + 0.4, d * 0.5 + 0.7, h + rise + 1.4)), b.box("stone", at, (a - 0.5, d * 0.5 - 0.1, h + rise + 1.4), (a + 0.5, d * 0.5 + 0.8, h + rise + 1.52))
    if rng.random() < 0.4:
        SMOKE.append(at(a, d * 0.5 + 0.3, h + rise + 1.7))
    for fl in range(1 if h < 4 else 2):
        for i in range(3):
            q = (i - 1) * w * 0.31
            cell = rng.choice(CELLS["warm"] + CELLS["dark"] * 12 + CELLS["warm"][:1])
            if fine:
                window(b, lambda a, e, r: at(a, e - 0.36, r), q, 0.85 + fl * 2.9, 0.95, 1.45, cell, bars=(2, 1))
            else:
                pane(b, [at(q - 0.5, -0.38, 0.85 + fl * 2.9), at(q + 0.5, -0.38, 0.85 + fl * 2.9), at(q + 0.5, -0.38, 2.3 + fl * 2.9), at(q - 0.5, -0.38, 2.3 + fl * 2.9)], cell)
    if rng.random() < 0.55:
        b.ball("lamp_glass", at(w * 0.16, -0.6, 2.3), 0.10, 1, 5), HALOS.append((at(w * 0.16, -0.7, 2.3), 1.5, 0.35))


def forest(b):
    """Autumn trees over every hill, thicker with distance, as copies of a few carefully made ones."""
    rng, kinds = random.Random(77), []
    for i in range(7):
        t, verts, uvs, faces, one = random.Random(200 + i), [], [], [], [(0.5, 0), (1, 0.4), (0.5, 1), (0, 0.4)]
        pine = i == 6
        clumps = [Vector((t.gauss(0, 0.13), t.gauss(0, 0.13), t.uniform(0.36, 0.94))) for _ in range(22)]
        for _ in range(1500):
            if pine:
                h = t.random() ** 0.8
                r = 0.20 * (1 - h) * (0.55 + 0.45 * ((h * 11) % 1))
                a = t.uniform(0, 6.283)
                p = Vector((r * math.cos(a), r * math.sin(a), 0.10 + 0.90 * h))
            else:
                p = t.choice(clumps) + Vector((t.gauss(0, 0.052), t.gauss(0, 0.052), t.gauss(0, 0.045)))
            o = Vector((t.gauss(0, 1), t.gauss(0, 1), t.gauss(-0.4, 0.7))).normalized()
            a, k = o.cross(Vector((t.gauss(0, 1), t.gauss(0, 1), t.gauss(0, 1)))).normalized(), len(verts)
            s = t.uniform(0.013, 0.024)
            verts += [p - o * s, p + a * s * 0.65, p + o * s, p - a * s * 0.65]
            uvs += one
            faces.append((k, k + 1, k + 2, k + 3))
        o = add(f"forest_kind_{i}", verts, faces, "forest_pine" if pine else "forest_leaf", uvs=uvs)
        k = tube(f"forest_trunk_{i}", (0, 0, -0.05), (0, 0, 0.62), 0.012, "bark", 0.004, 6)
        kinds.append((o, k))
        for q in (o, k):
            q.hide_render = True
    placed = 0
    for i in range(46):  # low young trees along the road and around the shops, kept under the view of the mosque
        y = 41 + i * 1.75
        x = road_x(y) + (-1 if i % 2 else 1) * rng.uniform(5.6, 9.5)
        u, v, _ = L.project((x, y, ground(x, y) + 3.9))
        if y > 74 or 0.64 < u < 0.92 and v < 0.40:
            continue
        o, k = kinds[rng.randrange(6)]
        for src in (o, k):
            q = bpy.data.objects.new("forest", src.data)
            tall = rng.uniform(2.6, 3.9)
            q.location, q.rotation_euler, q.scale = (x, y, ground(x, y) - 0.1), (0, 0, i * 1.3), (tall * 1.35, tall * 1.35, tall)
            bpy.context.collection.objects.link(q)
    for _ in range(16000):
        y = 47 + 390 * rng.random() ** 1.32
        x = rng.uniform(-0.42, 0.80) * y * 1.15 + rng.uniform(-10, 10)
        if abs(x - road_x(y)) < 5.5 and y < 128 or math.hypot(x - (road_x(74) - 11.5), y - 72) < 9 or (75 < y < 98 and 14 < x < 50):
            continue
        z, tall = ground(x, y), rng.uniform(8, 15)
        u, v, _ = L.project((x, y, z + tall))
        wide = tall * 0.46 / (y * 1.385)
        if 0.640 - wide < u < 0.905 + wide and y < L.MOSQUE_Y + 20 and v < 0.384:
            continue
        o, k = kinds[6 if rng.random() < 0.07 else rng.randrange(6)]
        turn = rng.uniform(0, 6.283)
        for src in (o, k):
            q = bpy.data.objects.new("forest", src.data)
            q.location, q.rotation_euler, q.scale = (x, y, z - 0.2), (0, 0, turn), (tall * rng.uniform(0.95, 1.25),) * 2 + (tall,)
            bpy.context.collection.objects.link(q)
        placed += 1
        if placed >= 3600:
            break


def horseshoe(w, h, n=12):
    """Maghrebi arch: the curve closes in again below its widest point."""
    r = w * 0.56
    cz, a0 = h - r, math.acos(min(1, w * 0.5 / r)) if w * 0.5 < r else 0
    arc = [(r * math.cos(t), cz + r * math.sin(t)) for t in (-a0 + (math.pi + 2 * a0) * i / n for i in range(n + 1))]
    return [(w / 2, 0), *arc, (-w / 2, 0)]


def green_roof(b, at, x0, x1, y0, y1, z, rise, over=0.45):
    """Pyramid roof in green glazed tiles with ridges."""
    m, e = ((x0 + x1) / 2, (y0 + y1) / 2), over
    ring = [(x0 - e, y0 - e), (x1 + e, y0 - e), (x1 + e, y1 + e), (x0 - e, y1 + e)]
    short = min(x1 - x0, y1 - y0) / 2 * 0.98
    top = [(x0 + short, y0 + short), (x1 - short, y0 + short), (x1 - short, y1 - short), (x0 + short, y1 - short)]
    for i in range(4):
        p, q, r, s = ring[i], ring[(i + 1) % 4], top[(i + 1) % 4], top[i]
        ln = math.dist(p, q)
        b.quad("green_tiles", [at(*p, z), at(*q, z), at(*r, z + rise), at(*s, z + rise)], ((0, 0), (ln / 3, 0), (ln / 3 - short / 3, short / 2.4), (short / 3, short / 2.4)))
        b.rod("green_tiles", at(*p, z + 0.05), at(*s, z + rise + 0.05), 0.12, sides=6), b.box("planks", at, (min(p[0], q[0]) - 0.05, min(p[1], q[1]) - 0.05, z - 0.22), (max(p[0], q[0]) + 0.05, max(p[1], q[1]) + 0.05, z))
    b.rod("green_tiles", at(*top[0], z + rise + 0.05), at(*top[1], z + rise + 0.05), 0.14, sides=6)
    return at(*m, z + rise)


def finial(b, p, s=1.0):
    """Three golden balls and a crescent, as on Maghrebi minarets."""
    p = Vector(p)
    b.rod("gold_far", p, p + Vector((0, 0, 2.3 * s)), 0.045 * s)
    for h, r in ((0.45, 0.26), (1.05, 0.20), (1.52, 0.14)):
        b.ball("gold_far", p + Vector((0, 0, h * s)), r * s, 1, 10)
    c = p + Vector((0, 0, 2.55 * s))
    path("crescent", [c + Vector((0.27 * s * math.sin(t), 0, -0.27 * s * math.cos(t))) for t in (-2.5 + i * 0.5 for i in range(11))], 0.055 * s, "gold_far")


def mosque(b):
    """Classic Maghrebi mosque built in the town's red brick: square minaret, horseshoe arches, green tiled roofs."""
    (x, y, z), (sx, sy, sz) = item("mosque")
    base, front = z - sz / 2, y - sy / 2

    def at(a, e, h):
        return Vector((x + a, front + e, base + h))

    b.box("stone", at, (-sx / 2 - 3.5, -9.5, -5), (sx / 2 + 3.5, sy + 1, -0.02)), b.box("paving", at, (-sx / 2 - 3.3, -9.3, -0.02), (sx / 2 + 3.3, sy, 0.04))
    wall = 6.4
    b.box("brick_mosque", at, (-sx / 2, 0, 0), (sx / 2, sy, wall))
    for a, w2, d2, h2, r2 in ((-9.0, 8.6, 9, wall, 2.4), (9.0, 8.6, 9, wall, 2.4), (0, 9.2, 12, wall + 1.7, 3.0)):  # three tiled roofs, the middle one taller
        if h2 > wall:
            b.box("brick_mosque", at, (a - w2 / 2, 1.0, wall), (a + w2 / 2, 1.0 + d2, h2))
            for i in range(7):
                p = horseshoe(0.62, 1.0, 8)
                b.poly("mosque_glow", [at(a - 3.6 + i * 1.2 + q, 0.97, wall + 0.35 + r) for q, r in p])
        green_roof(b, at, a - w2 / 2, a + w2 / 2, 0.6 if h2 <= wall else 1.0, d2 + (0.6 if h2 <= wall else 1.0), h2, r2)
    green_roof(b, at, -sx / 2, sx / 2, 13.5, sy, wall, 2.6)
    b.quad("zellige", [at(-sx / 2, -0.06, 4.95), at(sx / 2, -0.06, 4.95), at(sx / 2, -0.06, 5.85), at(-sx / 2, -0.06, 5.85)], ((0, 0), (sx / 4.8, 0), (sx / 4.8, 1), (0, 1)))
    b.quad("zellige", [at(-sx / 2, -0.06, 0), at(sx / 2, -0.06, 0), at(sx / 2, -0.06, 0.95), at(-sx / 2, -0.06, 0.95)], ((0, 0), (sx / 5, 0), (sx / 5, 1), (0, 1)))
    for i in range(int(sx / 0.9)):  # stepped battlements
        a = -sx / 2 + 0.45 + i * 0.9
        if abs(a) > 4.8:
            for k, (hw, h) in enumerate(((0.34, 0.28), (0.22, 0.56), (0.10, 0.84))):
                b.box("brick_trim", at, (a - hw, -0.05, wall + (0 if k == 0 else 0.28 * k)), (a + hw, 0.25, wall + h))
    # arcade of horseshoe arches, lit from inside
    step, n = 2.55, 10
    for i in range(n):
        a = (i - (n - 1) / 2) * step
        if abs(a) < 3.0:
            continue
        arch = horseshoe(1.55, 3.55)
        b.poly("mosque_glow", [at(a + q, -0.05, 0.95 + r) for q, r in arch])
        for k, (g, mat) in enumerate(((1.16, "stone"), (1.30, "brick_trim"))):  # striped surround
            pts = [(q * g, r * (g + 0.02) - 0.02) for q, r in arch[1:-1]]
            for j in range(len(pts) - 1):
                if (j + k) % 2 == 0 or k == 0:
                    c0, c1 = arch[1:-1][j], arch[1:-1][j + 1]
                    b.push(mat if (j % 2) else "stone", [at(a + c0[0], -0.09, 0.95 + c0[1]), at(a + c1[0], -0.09, 0.95 + c1[1]), at(a + pts[j + 1][0], -0.09, 0.95 + pts[j + 1][1]), at(a + pts[j][0], -0.09, 0.95 + pts[j][1])], [(3, 2, 1, 0), (0, 1, 2, 3)])
        for q in (-0.86, 0.86):
            b.rod("stone", at(a + q, -0.18, 0.0), at(a + q, -0.18, 2.25), 0.10, sides=8), b.box("stone", at, (a + q - 0.17, -0.35, 2.25), (a + q + 0.17, 0, 2.48))
        for j in range(5):  # lattice in front of the light
            b.box("planks", at, (a - 0.72 + j * 0.36 - 0.02, -0.075, 0.95), (a - 0.72 + j * 0.36 + 0.02, -0.055, 3.6)), b.box("planks", at, (a - 0.78, -0.075, 1.35 + j * 0.5), (a + 0.78, -0.055, 1.39 + j * 0.5))
    # tall entrance with nested arches, tile and a small green roof
    b.box("brick_mosque", at, (-3.0, -1.7, 0), (3.0, 0.4, wall + 1.5))
    b.quad("zellige", [at(-2.8, -1.76, wall + 0.35), at(2.8, -1.76, wall + 0.35), at(2.8, -1.76, wall + 1.25), at(-2.8, -1.76, wall + 1.25)], ((0, 0), (1.2, 0), (1.2, 1), (0, 1)))
    b.quad("sebka", [at(-2.7, -1.75, 0.95), at(2.7, -1.75, 0.95), at(2.7, -1.75, wall + 0.2), at(-2.7, -1.75, wall + 0.2)], ((0, 0), (1.5, 0), (1.5, 1.6), (0, 1.6)))
    for w2, h2, e, mat in ((4.3, 5.9, -1.80, "stone"), (3.9, 5.6, -1.84, "zellige_plain"), (3.4, 5.2, -1.88, "stone"), (3.0, 4.9, -1.92, "mosque_glow")):
        b.poly(mat, [at(q, e, r) for q, r in horseshoe(w2, h2, 18)])
    for i in range(9):
        b.box("planks", at, (-1.44 + i * 0.36 - 0.02, -1.96, 0), (-1.44 + i * 0.36 + 0.02, -1.93, 2.75))
    green_roof(b, at, -3.0, 3.0, -1.7, 0.4, wall + 1.55, 1.2, 0.55)
    for i in range(5):
        b.box("stone", at, (-3.2 - i * 0.3, -2.2 - i * 0.5, -0.02), (3.2 + i * 0.3, -1.7 - i * 0.5, 0.42 - i * 0.09))
    for a in (-10.5, -5.2, 5.2, 10.5):  # courtyard trees and lamps
        street_lamp(b, x + a, front - 7.8, base, 0, 3.4)
    for a, e in ((-8.6, 300), (0, 420), (8.6, 300)):
        light("mosque_light", at(a, -4.2, 1.1), e, (1.0, 0.62, 0.32), 0.4)
    HALOS.append((at(0, -2.4, 2.4), 8.5, 0.30))
    for a, e, h, power in ((-9.0, -2.0, wall + 4.5, 260), (9.0, -2.0, wall + 4.5, 260), (0, -4.0, wall + 6.5, 240)):  # soft light on the green roofs
        light("roof_light", at(a, e, h), power, (0.92, 0.88, 0.70), 0.6)
    minaret(b)


def minaret(b):
    (x, y, z), (w, _, tall) = item("minaret")
    base, h = z - tall / 2, w / 2

    def at(a, e, q):
        return Vector((x + a, y + e, base + q))

    top = 20.4
    b.box("stone", at, (-h - 0.35, -h - 0.35, -4), (h + 0.35, h + 0.35, 0.8)), b.box("brick_mosque", at, (-h, -h, 0.8), (h, h, top))
    for side in ("front", "left"):  # the two faces we can see
        def face(a, q, out=0.05, side=side):
            return at(a, -h - out, q) if side == "front" else at(-h - out, -a, q)

        def panel(mat, q0, q1, half, uv, out=0.05, face=face):
            b.quad(mat, [face(-half, q0, out), face(half, q0, out), face(half, q1, out), face(-half, q1, out)], ((0, 0), (uv[0], 0), uv, (0, uv[1])))

        panel("sebka", 10.6, 17.6, h - 0.55, (1.6, 2.5)), panel("zellige", 18.6, 19.9, h, (1.15, 1.0)), panel("zellige", 9.3, 10.1, h - 0.45, (1.2, 0.9))
        for a0, a1, q0, q1 in ((-h + 0.38, -h + 0.58, 9.1, 18.0), (h - 0.58, h - 0.38, 9.1, 18.0), (-h + 0.38, h - 0.38, 17.6, 17.9), (-h + 0.38, h - 0.38, 10.15, 10.45)):
            p = [face(a0, q0, 0.16), face(a1, q0, 0.16), face(a1, q1, 0.16), face(a0, q1, 0.16)]
            b.quad("brick_trim", p)
        for q, w2, h2 in ((3.0, 1.0, 2.3), (6.2, 1.0, 2.3)):
            for g, mat, out in ((1.55, "stone", 0.06), (1.30, "brick_trim", 0.08), (1.0, "mosque_glow", 0.10)):
                b.poly(mat, [face(p[0] * g, q + p[1] * g - (g - 1) * 0.5, out) for p in horseshoe(w2, h2, 12)])
        for a in (-1.05, 1.05):  # twin windows inside the lattice
            for g, mat, out in ((1.40, "stone", 0.10), (1.0, "mosque_glow", 0.13)):
                b.poly(mat, [face(a + p[0] * g, 12.4 + p[1] * g - (g - 1) * 0.6, out) for p in horseshoe(0.86, 2.4, 12)])
    b.box("stone", at, (-h - 0.28, -h - 0.28, top), (h + 0.28, h + 0.28, top + 0.35))
    for side in range(4):
        for i in range(7):
            a = -h + 0.42 + i * (2 * h - 0.84) / 6
            for k, hw in enumerate((0.34, 0.22, 0.10)):
                q = (top + 0.35 + k * 0.32, top + 0.35 + (k + 1) * 0.32)
                p0, p1 = ((a - hw, -h - 0.2), (a + hw, -h + 0.1)) if side == 0 else ((a - hw, h - 0.1), (a + hw, h + 0.2)) if side == 1 else ((-h - 0.2, a - hw), (-h + 0.1, a + hw)) if side == 2 else ((h - 0.1, a - hw), (h + 0.2, a + hw))
                b.box("brick_trim", at, (*p0, q[0]), (*p1, q[1]))
    s = h * 0.50  # the small upper tower
    b.box("brick_mosque", at, (-s, -s, top), (s, s, top + 4.9))
    for side in ("front", "left"):
        def face2(a, q, out=0.05, side=side):
            return at(a, -s - out, q) if side == "front" else at(-s - out, -a, q)

        b.quad("zellige", [face2(-s, top + 3.9), face2(s, top + 3.9), face2(s, top + 4.7), face2(-s, top + 4.7)], ((0, 0), (0.7, 0), (0.7, 1), (0, 1)))
        for g, mat, out in ((1.45, "stone", 0.06), (1.0, "mosque_glow", 0.09)):
            b.poly(mat, [face2(p[0] * g, top + 1.3 + p[1] * g - (g - 1) * 0.5, out) for p in horseshoe(0.95, 2.1, 12)])
    finial(b, green_roof(b, at, -s, s, -s, s, top + 4.9, 1.25, 0.25), 1.05)
    light("minaret_light", at(-0.6, -h - 3.4, 2.0), 900, (1.0, 0.62, 0.32), 0.4), light("minaret_light", at(-h - 3.0, -1.5, 2.0), 420, (1.0, 0.62, 0.32), 0.4)
    light("minaret_light", at(-1.2, -h - 2.2, top + 0.8), 170, (1.0, 0.66, 0.36), 0.3), light("minaret_light", at(0, -h - 5.0, 11.5), 520, (1.0, 0.62, 0.32), 0.5)
    HALOS.append((at(0, -h - 0.5, top + 2.6), 3.4, 0.34))


# ------------------------------------------------------------------ air

def weather():
    """Layers of fog, halos in the wet air, chimney smoke, falling leaves and rain."""
    eye = Vector(L.CAMERA["pos"])
    fogs = ((44, -5.5, 6.0, 0.050, 0.26, (0.62, 0.58, 0.62)), (62, -11, 7.5, 0.060, 0.40, (0.66, 0.56, 0.50)), (78, -12, 6.0, 0.066, 0.38, (0.80, 0.60, 0.42)), (100, -12, 8.0, 0.066, 0.50, (0.70, 0.62, 0.62)),
            (117, -8, 5.5, 0.064, 0.44, (0.74, 0.62, 0.54)), (152, -6, 13.0, 0.070, 0.60, (0.50, 0.57, 0.76)), (186, -4, 14.0, 0.074, 0.62, (0.46, 0.55, 0.78)), (232, 0, 17.0, 0.078, 0.66, (0.42, 0.53, 0.80)), (300, 8, 22.0, 0.080, 0.70, (0.40, 0.52, 0.82)))
    for i, (y, z0, h, strength, density, color) in enumerate(fogs):
        w, cx, shift = y * 1.9, y * 0.18, 0.137 * i
        o = add("mist", [(cx - w / 2, y, z0), (cx + w / 2, y, z0), (cx + w / 2, y, z0 + h), (cx - w / 2, y, z0 + h)], [(0, 1, 2, 3)], fading_mist(f"mist_{i}", color, strength, density),
                uvs=[(shift, 0.02), (shift + 1.7, 0.02), (shift + 1.7, 0.98), (shift, 0.98)])
        o.visible_diffuse = o.visible_shadow = o.visible_glossy = False
    warm, red = ([], [], []), ([], [], [])
    for c, size, power in HALOS:  # soft glow around every light in the fog
        verts, faces, uvs = warm if power > 0 else red
        look = (eye - Vector(c)).normalized()
        right = Vector((0, 0, 1)).cross(look).normalized()
        up, k = look.cross(right), len(verts)
        far = (eye - Vector(c)).length
        size *= 0.8 + far * 0.010
        p = Vector(c) + look * 0.4
        verts += [p + right * a * size + up * e * size for a, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        uvs += [(0, 0), (1, 0), (1, 1), (0, 1)]
        faces.append((k, k + 1, k + 2, k + 3))
    for name, (verts, faces, uvs) in (("halo_warm", warm), ("halo_red", red)):
        if verts:
            o = add(name, verts, faces, name, uvs=uvs)
            o.visible_diffuse = o.visible_shadow = o.visible_glossy = False
    for i, p in enumerate(SMOKE):
        look = (eye - Vector(p)).normalized()
        right = Vector((0, 0, 1)).cross(look).normalized()
        o = add("chimney_smoke", [Vector(p) + right * (a * 1.5 + e * 1.3) + Vector((0, 0, e * 4.6)) for a, e in ((-1, 0), (1, 0), (1, 1), (-1, 1))], [(0, 1, 2, 3)], "chimney_smoke", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)] if i % 2 else [(1, 0), (0, 0), (0, 1), (1, 1)])
        o.visible_diffuse = o.visible_shadow = o.visible_glossy = False
    rng, b = random.Random(9), Builder("falling")
    b.leaves("fallen", rng, lambda: L.at_distance(rng.uniform(0.33, 0.93), rng.uniform(0.02, 0.50), rng.uniform(18, 52)), 90, 0.065, 0.9)
    b.finish()
    verts, faces = [], []
    for _ in range(4200):
        y = 1.6 + 60 * rng.random() ** 2.0
        p = Vector(L.at_distance(rng.uniform(0.28, 0.97), rng.uniform(-0.05, 0.62), y))
        ln, w, k = rng.uniform(0.10, 0.34) * (0.6 + y * 0.06), 0.00040 * (1.2 + y * 0.80), len(verts)
        lean = Vector((-0.105, 0, -1)).normalized() * ln
        verts += [p - Vector((w, 0, 0)), p + Vector((w, 0, 0)), p + lean + Vector((w, 0, 0)), p + lean - Vector((w, 0, 0))]
        faces.append((k, k + 1, k + 2, k + 3))
    o = add("rain", verts, faces, "rain")
    o.visible_diffuse = o.visible_shadow = o.visible_glossy = False


def fading_mist(name, color, strength, density):
    """A fog bank: thickest near the ground, torn and thin at the top."""
    m = materials.mist(name, color, strength, density)
    n, link = m.node_tree.nodes, m.node_tree.links.new
    mixer = next(k for k in n if k.type == "MIX_SHADER")
    source = mixer.inputs["Fac"].links[0].from_socket
    geo, split, ramp, times, base = (n.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeValToRGB", "ShaderNodeMath", "ShaderNodeMath"))
    link(geo.outputs["Generated"], split.inputs[0])
    link(split.outputs["Z"], ramp.inputs["Fac"])
    e = ramp.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = 0.0, (0.7, 0.7, 0.7, 1), 1.0, (0, 0, 0, 1)
    k = e.new(0.28)
    k.color = (1, 1, 1, 1)
    k = e.new(0.62)
    k.color = (0.36, 0.36, 0.36, 1)
    base.operation, base.use_clamp = "MULTIPLY_ADD", True
    base.inputs[1].default_value, base.inputs[2].default_value = 0.70, 0.30 * density
    link(source, base.inputs[0])
    times.operation = "MULTIPLY"
    link(base.outputs[0], times.inputs[0])
    link(ramp.outputs["Color"], times.inputs[1])
    link(times.outputs[0], mixer.inputs["Fac"])
    return m


def build():
    before = set(bpy.data.objects)
    b = Builder("town")
    near_street(b), near_houses(b), valley(b), mosque(b)
    b.finish(smooth=("lamp_glass", "cat", "skin", "gold_far"))
    forest(b)
    solid = {o for o in bpy.data.objects if o not in before}
    materials.sink_into_fog({m for o in solid if getattr(o.data, "materials", None) for m in o.data.materials})
    if not LIVE:
        weather()
    sky()
