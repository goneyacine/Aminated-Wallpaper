"""Save one layer of the scene for the live program: light split by source, depth, and surface data.
blender -b --factory-startup -P scene/export_layers.py -- --layer outside|room|items --samples N [--day] [--width W]
Without --day: every lamp, the moon and lightning. With --day: the sky and the sun from five directions, plus the
color and slope of every surface. Both parts are kept in the same file."""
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
import materials  # noqa: E402
import modern  # noqa: E402
import outside  # noqa: E402
import room  # noqa: E402

args = argparse.ArgumentParser()
args.add_argument("--layer", required=True, choices=("outside", "room", "items"))
args.add_argument("--samples", type=int, default=64)
args.add_argument("--width", type=int, default=2048)
args.add_argument("--day", action="store_true")
args.add_argument("--only", help="u0,v0,u1,v1 from the top left: render just this part and set it into the saved layer")
args = args.parse_args(sys.argv[sys.argv.index("--") + 1:])
OUT = ROOT / "live/data/raw"
OUT.mkdir(parents=True, exist_ok=True)
OVERSCAN = 2048 / 1920  # a margin around the picture for the camera drift

start, scene = time.time(), bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
outside.LIVE = True
for module in (room, desk_items, modern, extras):
    module.build()
indoor = set(bpy.data.objects)
outside.build()
outdoor = set(bpy.data.objects) - indoor
for o in indoor:  # what can be moved by hand is drawn live
    if loose.part_of(o):
        o.hide_render = True

# Drawn live by the program, so they must not be in the saved picture.
LIVE = ("glass_", "steam", "incense_smoke", "candle_flame", "digit", "led_blink", "maple_", "wire")
for o in list(bpy.data.objects):
    if o.name.startswith(LIVE) and not (o.name.startswith("digit") and "clock" not in o.name and o.data.materials[0].name != "digits"):
        if o.name.startswith("maple_"):
            o.visible_camera = False  # still shades the street, but is drawn live
        else:
            o.hide_render = True
for name in ("mushaf_right", "mushaf_left"):  # white paper here; the page of the day is laid on live
    m = materials.get(name)
    m.node_tree.links.remove(m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].links[0])
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.86, 0.79, 0.66, 1)
for name in ("calendar", "verse_large", "verse_small", *(n for n in L.ITEMS if n.startswith("card_"))):  # empty paper, the texts are laid on live
    m = materials.get(name)
    m.node_tree.links.remove(m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].links[0])
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.80, 0.68, 0.46, 1)

# ---- light sources, each in its own group
GROUPS = ("lamp", "led", "candle", "fill", "screens", "street", "rooms", "mosque", "night", "haze", "lightning")
SUNS = ((-101, 12), (-62, 11), (-34, 23), (0, 30), (34, 23), (62, 11), (101, 12))  # degrees from south toward west, degrees above the horizon. The outer two light the house fronts and never reach the room
if args.day:
    GROUPS = ("day", *(f"sun{i}" for i in range(len(SUNS))), "other")
for g in GROUPS:
    bpy.context.view_layer.lightgroups.add(name=g)


def group_of(o):
    n = o.name
    if o.type == "LIGHT":
        for starts, g in ((("lamp",), "lamp"), (("led",), "led"), (("candle",), "candle"), (("fill",), "fill"), (("mosque_light", "minaret_light", "roof_light"), "mosque"), (("moon", "night"), "night"),
                          (("shop_light",), "rooms"), (("street_light", "porch_light"), "street"), (("bolt",), "lightning")):
            if n.startswith(starts):
                return g
        raise SystemExit(f"no light group for {n}")
    if o in outdoor:
        return "night" if n == "sky" else "rooms" if n in ("town_room", "town_cafe", "town_bookshop") else "mosque" if n in ("town_mosque_glow", "town_gold_far", "crescent") else "street" if n in ("town_lamp_glass", "town_bulb_warm") else "haze"
    return "lamp" if n.startswith("lamp_glow") else "screens"


if not args.day:
    bolt = bpy.data.lights.new("bolt", "SUN")  # lightning over the town, and through the window into the room
    bolt.energy, bolt.color, bolt.angle = 5.0, (0.72, 0.82, 1.0), 0.3
    o = bpy.data.objects.new("bolt", bolt)
    o.rotation_mode, o.rotation_quaternion = "QUATERNION", Vector((0.35, 0.72, -0.70)).to_track_quat("-Z", "Y")
    scene.collection.objects.link(o)
    flash = bpy.data.lights.new("bolt_room", "AREA")
    flash.shape, flash.size, flash.size_y, flash.energy, flash.color = "RECTANGLE", 1.9, 1.4, 60, (0.72, 0.82, 1.0)
    o = bpy.data.objects.new("bolt_room", flash)
    o.location, o.rotation_mode, o.rotation_quaternion = (0.57, 1.35, 1.95), "QUATERNION", Vector((-0.12, -1.0, -0.50)).to_track_quat("-Z", "Y")
    o.visible_camera = o.visible_glossy = False
    scene.collection.objects.link(o)
if not args.day:
    for o in bpy.data.objects:
        if o.type == "LIGHT" or (o.type in ("MESH", "CURVE") and not o.hide_render):
            o.lightgroup = group_of(o)
    scene.world.lightgroup = "night"
else:
    for o in list(bpy.data.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)
        else:
            o.lightgroup = "other"
    VEILS = ("halo_warm", "halo_red", "chimney_smoke", "incense", "steam", "flame")
    for o in bpy.data.objects:
        if o.type == "MESH" and o.data.materials and o.data.materials[0] and (o.data.materials[0].name in VEILS or o.name == "sky" or "mist" in o.data.materials[0].name):
            o.hide_render = True
    # by day nothing glows: window panes become dark glass that mirrors the sky, lamps are pale glass
    unlit = {"room": ((0.035, 0.036, 0.040), 0.06), "cafe": ((0.05, 0.045, 0.04), 0.08), "bookshop": ((0.05, 0.045, 0.04), 0.08), "mosque_glow": ((0.05, 0.048, 0.045), 0.12), "lamp_glass": ((0.42, 0.40, 0.34), 0.25), "bulb_warm": ((0.42, 0.40, 0.34), 0.25)}
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        for k in m.node_tree.nodes:
            if k.type == "BSDF_PRINCIPLED":
                for link in list(k.inputs["Emission Strength"].links):
                    m.node_tree.links.remove(link)
                k.inputs["Emission Strength"].default_value = 0
                if m.name in unlit:
                    k.inputs["Base Color"].default_value, k.inputs["Roughness"].default_value = (*unlit[m.name][0], 1), unlit[m.name][1]
            elif k.type == "EMISSION":
                k.inputs["Strength"].default_value = 0
    world = scene.world.node_tree.nodes["Background"]
    world.inputs["Color"].default_value, world.inputs["Strength"].default_value = (1, 1, 1, 1), 1.0  # a white sky, its color is chosen live
    scene.world.lightgroup = "day"
    for i, (side, high) in enumerate(SUNS):
        d = bpy.data.lights.new(f"sun{i}", "SUN")
        d.energy, d.angle = 4.0, math.radians(1.1)
        a, e = math.radians(side), math.radians(high)
        o = bpy.data.objects.new(f"sun{i}", d)
        o.rotation_mode, o.rotation_quaternion = "QUATERNION", (-Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))).to_track_quat("-Z", "Y")
        o.lightgroup = f"sun{i}"
        scene.collection.objects.link(o)
    if args.layer != "outside":  # tells the renderer where the daylight enters
        (x0, x1), (z0, z1) = L.WINDOW["x"], L.WINDOW["z"]
        d = bpy.data.lights.new("portal", "AREA")
        d.shape, d.size, d.size_y = "RECTANGLE", x1 - x0, z1 - z0
        o = bpy.data.objects.new("portal", d)
        o.location, o.rotation_mode, o.rotation_quaternion = ((x0 + x1) / 2, L.ROOM["wall_y"] + 0.15, (z0 + z1) / 2), "QUATERNION", Vector((0, -1, 0)).to_track_quat("-Z", "Z")
        scene.collection.objects.link(o)
        d.cycles.is_portal = True
bpy.context.view_layer.update()

# ---- what this layer shows. Hidden things still cast shadows and reflect light.
ROOM = ("wall", "ceiling", "desk", "sill", "frame_black", "reveal", "handle", "shelf_", "verse_", "calendar", "card_")
for o in bpy.data.objects:
    if o.type == "LIGHT" or not o.visible_camera:
        continue
    kind = "outside" if o in outdoor else "room" if o.name.startswith(ROOM) and not o.name.startswith("card_hamd") else "items"
    if kind != args.layer:
        o.visible_camera = False

data = bpy.data.cameras.new("camera")
data.lens, data.sensor_width, data.clip_start, data.clip_end = L.CAMERA["lens"], L.CAMERA["sensor"] * OVERSCAN, 0.02, 3000
camera = bpy.data.objects.new("camera", data)
camera.location, camera.rotation_mode = L.CAMERA["pos"], "QUATERNION"
camera.rotation_quaternion = (Vector(L.CAMERA["target"]) - Vector(L.CAMERA["pos"])).to_track_quat("-Z", "Y")
scene.collection.objects.link(camera)
scene.camera = camera

r, c, layer = scene.render, scene.cycles, bpy.context.view_layer
if args.layer == "outside":  # only the part the window can ever show
    r.use_border, r.use_crop_to_border = True, False
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = 0.29, 0.97, 0.36, 1.0
part = [float(v) for v in args.only.split(",")] if args.only else None
if part:
    r.use_border, r.use_crop_to_border = True, False
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = part[0], part[2], 1 - part[3], 1 - part[1]
r.resolution_x, r.resolution_y, r.engine, r.film_transparent = args.width, round(args.width * 9 / 16), "CYCLES", args.layer != "outside"
c.device, c.use_adaptive_sampling, c.adaptive_threshold = "CPU", True, 0.02
c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 7, 4, 3, 4, 24
c.sample_clamp_indirect, c.blur_glossy, c.caustics_reflective, c.caustics_refractive = 3, 0.6, False, False
scene.view_settings.view_transform = "Raw"
scene.use_nodes = True
tree = scene.node_tree


def shoot(tag, sockets, samples, denoise):
    """Render once and return each requested output as a numpy picture, top row first."""
    c.samples, c.use_denoising = samples, False
    tree.nodes.clear()
    layers, files = tree.nodes.new("CompositorNodeRLayers"), tree.nodes.new("CompositorNodeOutputFile")
    tree.links.new(layers.outputs["Image"], tree.nodes.new("CompositorNodeComposite").inputs["Image"])
    files.base_path, files.format.file_format, files.format.color_depth, files.format.color_mode = str(OUT), "OPEN_EXR", "32", "RGBA"
    files.file_slots.clear()
    for name, socket in sockets.items():
        files.file_slots.new(f"tmp_{args.layer}_{tag}_{name}_")
        source = layers.outputs[socket]
        if denoise and name != "alpha":
            d = tree.nodes.new("CompositorNodeDenoise")
            d.use_hdr, d.prefilter = True, "FAST"
            tree.links.new(source, d.inputs["Image"])
            tree.links.new(layers.outputs["Denoising Normal"], d.inputs["Normal"])
            tree.links.new(layers.outputs["Denoising Albedo"], d.inputs["Albedo"])
            source = d.outputs[0]
        tree.links.new(source, files.inputs[-1])
    r.filepath = str(OUT / f"tmp_{args.layer}_{tag}.png")
    bpy.ops.render.render(write_still=False)
    pictures = {}
    for name in sockets:
        path = next(OUT.glob(f"tmp_{args.layer}_{tag}_{name}_*.exr"))
        img = bpy.data.images.load(str(path))
        img.colorspace_settings.name = "Non-Color"
        w, h = img.size
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        pictures[name] = px.reshape(h, w, 4)[::-1].copy()
        bpy.data.images.remove(img)
        path.unlink()
    return pictures


layer.cycles.denoising_store_passes = True
print(f"built {len(bpy.data.objects)} objects in {time.time() - start:.0f}s", flush=True)
start = time.time()
used = [g for g in GROUPS if g != "other" and (args.layer != "outside" or g not in ("lamp", "led", "candle", "fill", "screens")) and (args.layer == "outside" or g not in ("sun0", "sun6"))]
extra = {}
if args.day:
    layer.use_pass_diffuse_color = True
    extra = {"albedo": "DiffCol"}
light = shoot("light", {"alpha": "Image", **{g: f"Combined_{g}" for g in used}, **extra}, args.samples, True)
alpha = light.pop("alpha")[..., 3]
print(f"light done in {time.time() - start:.0f}s", flush=True)

# ---- second, instant picture: every surface glows with its own data instead of light
TEXTS = {"verse_large": 0.30, "verse_small": 0.32, "card_knowledge": 0.34, "card_time": 0.36, "card_days": 0.38, "card_dhikr": 0.40, "card_dua": 0.42, "card_steady": 0.44, "card_hamd": 0.65}
CLASS = {"room": 0.75, "cafe": 0.70, "bookshop": 0.70, "mosque_glow": 0.95, "road": 0.50, "paving": 0.50, "paving_round": 0.50, "puddle": 0.55, "forest_leaf": 0.25, "forest_pine": 0.25, "hedge_leaf": 0.20, "ivy": 0.15, "sky": 0.05, "lamp_glass": 0.85, "bulb_warm": 0.80}
PAGES = {"mushaf_right": 0.2, "mushaf_left": 0.4, "calendar": 0.6, "laptop_screen": 0.8, **TEXTS}
for m in bpy.data.materials:
    if not m.use_nodes:
        continue
    n, link = m.node_tree.nodes, m.node_tree.links.new
    out = n.get("Material Output")
    if not out:
        continue
    glow, mix = n.new("ShaderNodeEmission"), n.new("ShaderNodeCombineXYZ")
    if m.name in PAGES:
        uv = n.new("ShaderNodeTexCoord")
        split = n.new("ShaderNodeSeparateXYZ")
        link(uv.outputs["UV"], split.inputs[0]), link(split.outputs["X"], mix.inputs[0]), link(split.outputs["Y"], mix.inputs[1])
        mix.inputs[2].default_value = PAGES[m.name]
    else:
        geo = n.new("ShaderNodeNewGeometry")
        if m.name in ("room", "cafe", "bookshop", "lamp_glass"):
            link(geo.outputs["Random Per Island"], mix.inputs[0])
        if m.name not in ("room", "cafe", "bookshop"):  # how much the surface faces the sky, for snow
            slope = n.new("ShaderNodeSeparateXYZ")
            link(geo.outputs["True Normal"], slope.inputs[0]), link(slope.outputs["Z"], mix.inputs[1])
        mix.inputs[2].default_value = CLASS.get(m.name, 0.0)
    link(mix.outputs[0], glow.inputs["Color"])
    link(glow.outputs[0], out.inputs["Surface"])
for o in bpy.data.objects:
    if o.type == "LIGHT":
        o.hide_render = True
    if o.name == "sky":
        o.hide_render = False
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0
layer.use_pass_diffuse_color = False
layer.cycles.denoising_store_passes = False
layer.use_pass_z = True
r.filter_size = c.filter_width = 0.01
info = shoot("data", {"data": "Image", "depth": "Depth"}, 1, False)
info["data"][..., 1] = np.clip(info["data"][..., 1], 0, 1)
new = dict(alpha=alpha.astype(np.float16), depth=info["depth"][..., 0], data=info["data"][..., :3].astype(np.float32), **{g: v[..., :3].astype(np.float16) for g, v in light.items()})
if part:
    with np.load(OUT / f"{args.layer}{'_day' if args.day else ''}.npz") as z:
        old = {k: z[k] for k in z}
    h, w = alpha.shape
    x0, x1, y0, y1 = round(part[0] * w) + 4, round(part[2] * w) - 4, round(part[1] * h) + 4, round(part[3] * h) - 4
    ys, xs = np.mgrid[0:h, 0:w]
    soft = np.clip(np.minimum.reduce([xs - x0, x1 - xs, ys - y0, y1 - ys]) / 12, 0, 1).astype(np.float32)  # light melts in over 12 pixels, surfaces switch in the middle of that
    for k in old:
        if k in ("depth", "data"):
            hard = soft > 0.5
            old[k] = np.where(hard[..., None] if old[k].ndim == 3 else hard, new[k], old[k]).astype(old[k].dtype)
        else:
            m = soft[..., None] if old[k].ndim == 3 else soft
            old[k] = (old[k].astype(np.float32) * (1 - m) + new[k].astype(np.float32) * m).astype(old[k].dtype)
    new = old
if args.day and not part:  # next to the night light that is already there
    np.savez(OUT / f"{args.layer}_day.npz", **{k: v for k, v in new.items() if k not in ("alpha", "depth", "data")}, **({"data": new["data"], "depth": new["depth"]} if args.layer == "outside" else {}))
else:
    np.savez(OUT / f"{args.layer}{'_day' if args.day else ''}.npz", **new)
total = sum(v[..., :3] for v in light.values())
print(f"{args.layer}: saved, brightness {total.mean():.4f}, depth {np.percentile(info['depth'][..., 0], [1, 50, 99])}", flush=True)
for g, v in light.items():
    print(f"   {g:10} {v[..., :3].mean():.5f}")
