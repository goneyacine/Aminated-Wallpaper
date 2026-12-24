"""Everything that can be moved by hand: shapes, their own saved light, and what stands where on the desk.
blender -b --factory-startup -P scene/export_loose.py -- [--size 1024] [--samples 96] [--shapes]
Writes next to the layers: loose.npz (shapes and places) and loose_light.npz (one picture per kind of light)."""
import argparse
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scene"))
import desk_items  # noqa: E402
import extras  # noqa: E402
import layout as L  # noqa: E402
import loose  # noqa: E402
import modern  # noqa: E402
import room  # noqa: E402

args = argparse.ArgumentParser()
args.add_argument("--size", type=int, default=1024)
args.add_argument("--samples", type=int, default=96)
args.add_argument("--only", default="", help="bake only these, separated by commas, and keep the rest")
args.add_argument("--shapes", action="store_true", help="only shapes and places, keep the light")
args = args.parse_args(sys.argv[sys.argv.index("--") + 1:])
OUT, TOP, scene, start = ROOT / "live/data/raw", L.DESK["top"], bpy.context.scene, time.time()
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for module in (room, desk_items, modern, extras):
    module.build()
LIVE = ("glass_", "steam", "incense_smoke", "candle_flame", "led_blink")
for o in bpy.data.objects:
    if o.name.startswith(LIVE):
        o.hide_render = o.hide_viewport = True
bpy.context.view_layer.update()
graph = bpy.context.evaluated_depsgraph_get()

# ---- one mesh out of all loose things, still knowing which face belongs to what
verts, normals, faces, mats, owner, bones, slots, pictures = [], [], [], [], [], [], [], []
stage = lambda what: print(f"   [{time.time() - start:5.1f} s] {what}", flush=True)  # noqa: E731
stage("scene built")
for o in bpy.data.objects:  # round wires need fewer sides at this size
    if o.type == "CURVE" and loose.part_of(o):
        o.data.bevel_resolution, o.data.resolution_u = 1, 3
bpy.context.view_layer.update()
graph = bpy.context.evaluated_depsgraph_get()
parts = {k: [] for k in loose.NAMES}
for o in sorted(bpy.data.objects, key=lambda o: o.name):
    k = loose.part_of(o)
    if k and not o.name.startswith("glasses_lens"):
        parts[k].append(o)
for i, k in enumerate(loose.NAMES):
    assert parts[k], f"nothing belongs to {k}"
    for o in parts[k]:
        e = o.evaluated_get(graph)
        m = e.to_mesh()
        m.calc_loop_triangles()
        w, turn = o.matrix_world, o.matrix_world.to_3x3().normalized()
        first = len(verts)
        verts += [tuple(w @ v.co) for v in m.vertices]
        used, own_uv = {}, m.uv_layers.active
        for t in m.loop_triangles:
            pictures.append([tuple(own_uv.data[n].uv) for n in t.loops] if own_uv else [(0.0, 0.0)] * 3)  # where its own picture sits, such as the tablet's screen
            mat = m.materials[min(t.material_index, len(m.materials) - 1)].original  # not the temporary copy
            if mat.name not in used:
                if mat not in slots:
                    slots.append(mat)
                used[mat.name] = slots.index(mat)
            faces.append(tuple(first + v for v in t.vertices)), mats.append(used[mat.name]), owner.append(i), bones.append(int(o.get("bone", 0)))
            normals.append([tuple(turn @ Vector(n)) for n in t.split_normals])
        e.to_mesh_clear()
stage(f"{len(faces)} triangles collected")
data = bpy.data.meshes.new("loose")
data.from_pydata(verts, [], faces)
for m in slots:
    data.materials.append(m)
data.polygons.foreach_set("material_index", mats)
data.polygons.foreach_set("use_smooth", [True] * len(faces))
data.normals_split_custom_set([n for t in normals for n in t])
one = bpy.data.objects.new("loose", data)
scene.collection.objects.link(one)
for k in parts:
    for o in parts[k]:
        o.hide_render = o.hide_viewport = True
bpy.ops.object.select_all(action="DESELECT")
one.select_set(True)
bpy.context.view_layer.objects.active = one
first_uv = data.uv_layers.new(name="UVMap")
first_uv.data.foreach_set("uv", [v for t in pictures for c in t for v in c])
data.uv_layers.new(name="light")
data.uv_layers["UVMap"].active_render = True  # materials keep reading this one, the bake writes to the other
data.uv_layers.active = data.uv_layers["light"]
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
stage("mesh made")
bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.0022, area_weight=0.0)
bpy.ops.object.mode_set(mode="OBJECT")
stage("surface unfolded")
uv = np.empty(len(data.loops) * 2, np.float32)
data.uv_layers["light"].data.foreach_get("uv", uv)  # asked for again: editing moved it
uv = uv.reshape(-1, 3, 2)
P, F, own = np.array(verts, np.float32), np.array(faces, np.int32), np.array(owner, np.int32)
print(f"{len(F)} triangles in {time.time() - start:.0f}s, used space {uv.min():.3f}..{uv.max():.3f}", flush=True)

# ---- where each thing stands: the tightest turned rectangle around it
places = []
for i, k in enumerate(loose.NAMES):
    p = P[np.unique(F[own == i])]
    best = None
    for deg in range(0, 90):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        a, b = p[:, 0] * c + p[:, 1] * s, p[:, 1] * c - p[:, 0] * s
        size = (a.max() - a.min()) * (b.max() - b.min())
        if best is None or size < best[0] - 1e-9:
            m, n = (a.max() + a.min()) / 2, (b.max() + b.min()) / 2
            best = (size, m * c - n * s, m * s + n * c, (a.max() - a.min()) / 2, (b.max() - b.min()) / 2, math.radians(deg))
    places.append((*best[1:], p[:, 2].min() - TOP, p[:, 2].max() - TOP))
    print(f"   {k:12} at {best[1]:.3f} {best[2]:.3f}  half {best[3]:.3f} x {best[4]:.3f}  from {places[-1][5] * 1000:.1f} to {places[-1][6] * 1000:.1f} mm", flush=True)

# ---- the height of everything that stays, seen from above
from mathutils.bvhtree import BVHTree  # noqa: E402

points, polys = [], []
for o in bpy.data.objects:  # one searchable mesh of what stands on the desk
    if o.type not in ("MESH", "CURVE") or o.hide_render or o == one or o.name.startswith(("wall", "ceiling", "desk", "frame_black", "reveal", "shelf", "verse_", "card_", "calendar")):
        continue
    e = o.evaluated_get(graph)
    box3 = [o.matrix_world @ Vector(c) for c in e.bound_box]
    if min(c.z for c in box3) > 1.2 or max(c.z for c in box3) < TOP:
        continue
    m, first = e.to_mesh(), len(points)
    points += [o.matrix_world @ v.co for v in m.vertices]
    polys += [[first + v for v in q.vertices] for q in m.polygons]
    e.to_mesh_clear()
tree = BVHTree.FromPolygons(points, polys)
stage(f"{len(polys)} faces stand on the desk")
(dx0, dx1), (dy0, dy1) = L.DESK["x"], L.DESK["y"]
x0, y0, cell, w, h, never = -1.25, -0.50, 0.005, 560, 240, 9.0
ground = np.full((h, w), never, np.float32)
(qx0, qy0, _), (qx1, qy1, _) = L.bounds("quran")
rx, ry, _ = L.ITEMS["robot_arm"].center
for j in range(h):
    for i in range(w):
        x, y = x0 + (i + 0.5) * cell, y0 + (j + 0.5) * cell
        u, v, _ = L.project((x, y, TOP))
        if not (0.012 < u < 0.988 and v < 0.985) or (qx0 - 0.022 < x < qx1 + 0.022 and qy0 - 0.022 < y < qy1 + 0.022):
            continue
        where = tree.ray_cast((x, y, 1.20), (0, 0, -1))[0]
        high = where.z - TOP if where else 0.0 if dx0 + 0.01 < x < dx1 - 0.01 and dy0 + 0.01 < y < dy1 - 0.10 else never
        if high > -0.01:
            ground[j, i] = 0.2 if math.hypot(x - rx, y - ry) < 0.047 else max(0.0, high) if high < 0.5 else never
for name in ("laptop", "plc", "organizer", "pcb", "breadboard", "multimeter", "book_pile", "book_pile_left", "mouse", "dates", "plant_left", "plant_right"):  # solid, without gaps to fall into
    (cx, cy, _), (sx, sy, _) = L.ITEMS[name].center, L.ITEMS[name].size
    for j in range(h):
        for i in range(w):
            a, b = (x0 + (i + 0.5) * cell - cx) / (sx / 2), (y0 + (j + 0.5) * cell - cy) / (sy / 2)
            if (a * a + b * b < 1.05 if name in ("dates", "plant_left", "plant_right", "mouse") else max(abs(a), abs(b)) < 1) and ground[j, i] < 0.2:
                ground[j, i] = 0.2
print(f"desk map: {100 * (ground < 0.028).mean():.0f}% free", flush=True)

stage("desk measured")
# ---- lights on the PLC, joints of the arm
light = next((o for o in bpy.data.objects if o.name.startswith("plc_case") and o.data.materials[0].name == "device_d7f0dd"), None)
pts = np.array([tuple(light.matrix_world @ v.co) for v in light.data.vertices] if light else [], np.float32).reshape(-1, 3)
lean, turn = math.radians(14), -0.13
out = np.array([math.sin(turn) * math.cos(lean), -math.cos(turn) * math.cos(lean), math.sin(lean)])  # straight out of the PLC's face
deep = pts @ out
face = pts - deep[:, None] * out
left, leds = list(range(len(pts))), []
while left:  # each light pipe once, at its outer end
    near = [n for n in left if np.linalg.norm(face[n] - face[left[0]]) < 0.0045]
    leds.append(face[near].mean(0) + out * (deep[near].max() + 0.0012)), left.__setitem__(slice(None), [n for n in left if n not in set(near)])
(x, y, _), _ = L.ITEMS["robot_arm"].center, 0
joints = np.array([(x, y, TOP + 0.052), (x - 0.034, y + 0.010, TOP + 0.138), (x + 0.030, y - 0.018, TOP + 0.196), (x + 0.062, y - 0.030, TOP + 0.168)], np.float32)
print(len(leds), "status lights", flush=True)
corner = np.array(normals, np.float32)
np.savez(OUT / "loose.npz", names=np.array(loose.NAMES), at=P[F], normal=corner, uv=uv, owner=own, bone=np.array(bones, np.int32), places=np.array(places, np.float32), ground=ground, grid=np.array([x0, y0, cell], np.float32), leds=np.array(leds, np.float32), joints=joints)
if args.shapes:
    sys.exit(0)

# ---- their own light, baked at the first place
one.hide_viewport = False
picture = bpy.data.images.new("bake", args.size, args.size, alpha=True, float_buffer=True)
picture.colorspace_settings.name = "Non-Color"
for m in slots:
    n = m.node_tree.nodes.new("ShaderNodeTexImage")
    n.image = picture
    m.node_tree.nodes.active = n
camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
camera.location, camera.rotation_mode = L.CAMERA["pos"], "QUATERNION"
camera.rotation_quaternion = (Vector(L.CAMERA["target"]) - Vector(L.CAMERA["pos"])).to_track_quat("-Z", "Y")
scene.collection.objects.link(camera)
scene.camera = camera
scene.render.engine = "CYCLES"
c = scene.cycles
c.device, c.use_adaptive_sampling, c.adaptive_threshold, c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = "CPU", True, 0.02, 6, 3, 2, 16
c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = 3, False, False
b = scene.render.bake
b.margin, b.view_from, b.use_clear = 6, "ACTIVE_CAMERA", True
lamps = [o for o in bpy.data.objects if o.type == "LIGHT"]
glow = [o for o in bpy.data.objects if o.name.startswith(("lamp_glow", "led_", "digit", "laptop_screen", "incense_tip", "candle"))]
world = bpy.data.worlds.new("bake")
scene.world = world
world.use_nodes = True
sky = world.node_tree.nodes["Background"]
sky.inputs["Color"].default_value = (1, 1, 1, 1)
(ax, bx), (az, bz) = L.WINDOW["x"], L.WINDOW["z"]
d = bpy.data.lights.new("portal", "AREA")
d.shape, d.size, d.size_y = "RECTANGLE", bx - ax, bz - az
portal = bpy.data.objects.new("portal", d)
portal.location, portal.rotation_mode, portal.rotation_quaternion = ((ax + bx) / 2, L.ROOM["wall_y"] + 0.15, (az + bz) / 2), "QUATERNION", Vector((0, -1, 0)).to_track_quat("-Z", "Z")
scene.collection.objects.link(portal)
d.cycles.is_portal = True


def bake(name, lit, sky_on, samples, kind="COMBINED"):
    t = time.time()
    for o in lamps:
        o.hide_render = not lit(o.name)
    portal.hide_render = not sky_on
    for o in glow:
        o.hide_render = kind == "COMBINED" and not lit(o.name)
    sky.inputs["Strength"].default_value = 1.0 if sky_on else 0.0
    c.samples = samples
    if kind == "COMBINED":
        bpy.ops.object.bake(type="COMBINED", pass_filter={"DIRECT", "INDIRECT", "DIFFUSE", "GLOSSY", "TRANSMISSION"})
    elif kind == "COLOR":
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"})
    else:
        bpy.ops.object.bake(type="EMIT")
    px = np.empty(args.size * args.size * 4, np.float32)
    picture.pixels.foreach_get(px)
    px = px.reshape(args.size, args.size, 4)[::-1].copy()
    print(f"   {name}: average {px[..., :3].mean():.4f}, {time.time() - t:.0f}s", flush=True)
    return px[..., :3].astype(np.float16), px[..., 3]


jobs = {
    "albedo": lambda: bake("albedo", lambda n: False, False, 4, "COLOR"),
    "emit": lambda: bake("emit", lambda n: False, False, 1, "EMIT"),
    "lamp": lambda: bake("lamp", lambda n: n.startswith("lamp"), False, args.samples),
    "warm": lambda: bake("warm", lambda n: n.startswith(("led", "fill", "candle", "digit", "laptop", "incense")), False, args.samples),
    "day": lambda: bake("day", lambda n: False, True, args.samples),
}
out = {}
if args.only:
    with np.load(OUT / "loose_light.npz") as z:
        out = {k: z[k] for k in z}
for k, job in jobs.items():
    if not args.only or k in args.only.split(","):
        out[k], mask = job()
        if k == "albedo":
            out["used"] = mask > 0.5
np.savez(OUT / "loose_light.npz", **out)
print(f"loose things ready in {time.time() - start:.0f}s", flush=True)
