"""blender -b --factory-startup -P scene/render.py -- --out FILE.png --width N --samples N
Writes FILE.png for a quick look, and FILE.npz with the unprocessed light for the paint pass."""
import argparse
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk_items  # noqa: E402
import extras  # noqa: E402
import layout as L  # noqa: E402
import modern  # noqa: E402
import outside  # noqa: E402
import room  # noqa: E402

args = argparse.ArgumentParser()
args.add_argument("--out", required=True)
args.add_argument("--width", type=int, default=1280)
args.add_argument("--samples", type=int, default=64)
args.add_argument("--crop", help="u0,v0,u1,v1 from the top left")
args.add_argument("--exposure", type=float, default=0.0)
args.add_argument("--build-only", action="store_true")
args.add_argument("--skip", default="", help="parts to leave out: room,desk_items,modern,extras,outside")
args = args.parse_args(sys.argv[sys.argv.index("--") + 1:])

# Small finished things that keep most of their detail.
FINE = ("pcb", "chip", "header", "breadboard", "meter_", "digit", "sheet", "notebook_", "sketch", "tray_top", "glass_", "calculator", "caliper", "dates", "laptop", "tablet", "robot", "town_room", "town_cafe", "town_bookshop", "town_sebka", "town_zellige")

start, scene, out = time.time(), bpy.context.scene, Path(args.out)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for module in (room, desk_items, modern, extras, outside):
    if module.__name__ not in args.skip.split(","):
        module.build()
if "modern" not in args.skip:
    modern.keep_clean()

data = bpy.data.cameras.new("camera")
data.lens, data.sensor_width, data.clip_start, data.clip_end = L.CAMERA["lens"], L.CAMERA["sensor"], 0.02, 3000
camera = bpy.data.objects.new("camera", data)
camera.location, camera.rotation_mode = L.CAMERA["pos"], "QUATERNION"
camera.rotation_quaternion = (Vector(L.CAMERA["target"]) - Vector(L.CAMERA["pos"])).to_track_quat("-Z", "Y")
scene.collection.objects.link(camera)
scene.camera = camera
for o in bpy.data.objects:
    o.pass_index = 2 if o.name.startswith("quran_page_") or o.name.endswith("_paper") else 1 if o.name.startswith(FINE) or "_title" in o.name else 0

r = scene.render
r.resolution_x, r.resolution_y = args.width, round(args.width * 9 / 16)
bpy.context.view_layer.update()
for name in ("quran", "mosque", "clock"):  # Blender must agree with the layout module
    p = L.ITEMS[name].center
    b, (u, v, _) = world_to_camera_view(scene, camera, Vector(p)), L.project(p)
    assert abs(b.x - u) < 1e-3 and abs(1 - b.y - v) < 1e-3, name
if "outside" not in args.skip:  # how much of the mosque can really be seen?
    see_through = ("glass_", "mist", "halo", "rain", "falling", "chimney_smoke", "incense", "steam", "crescent")
    graph, eye = bpy.context.evaluated_depsgraph_get(), Vector(L.CAMERA["pos"])
    for name in ("mosque", "minaret"):
        (x, y, z), (w, d, h) = L.ITEMS[name].center, L.ITEMS[name].size
        seen, total, blocked = 0, 0, {}
        for i in range(15):
            for j in range(9):
                aim = Vector((x + ((i + 0.5) / 15 - 0.5) * w * 0.94, y - d / 2, z + ((j + 0.5) / 9 - 0.5) * h * (0.60 if name == "mosque" else 0.84) - h * (0.18 if name == "mosque" else 0.06)))
                ray, start_at, left = (aim - eye).normalized(), eye.copy(), (aim - eye).length
                total += 1
                for _ in range(40):
                    hit, where, _, _, o, _ = scene.ray_cast(graph, start_at, ray, distance=left)
                    if not hit or (where - eye).length > (aim - eye).length - 4:
                        seen += 1
                        break
                    if not o.name.startswith(see_through):
                        key = f"{o.name.split('.')[0]} at y={where.y:.0f}"
                        blocked[key] = blocked.get(key, 0) + 1
                        break
                    start_at, left = where + ray * 0.001, (aim - where).length
        print(f"{name} visible: {100 * seen // total}%  hidden by {sorted(blocked.items(), key=lambda k: -k[1])[:5]}", flush=True)
if args.crop:
    u0, v0, u1, v1 = map(float, args.crop.split(","))
    r.use_border, r.use_crop_to_border = True, True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = u0, u1, 1 - v1, 1 - v0

r.engine = "CYCLES"
c = scene.cycles
c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = "CPU", args.samples, True, 0.02
c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 7, 4, 3, 4, 24
c.sample_clamp_indirect, c.blur_glossy, c.caustics_reflective, c.caustics_refractive = 3, 0.6, False, False
scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - Medium High Contrast"
scene.view_settings.exposure = args.exposure
bpy.context.view_layer.use_pass_object_index = True

scene.use_nodes = True
tree = scene.node_tree
tree.nodes.clear()
layers = tree.nodes.new("CompositorNodeRLayers")
tree.links.new(layers.outputs["Image"], tree.nodes.new("CompositorNodeComposite").inputs["Image"])
files = tree.nodes.new("CompositorNodeOutputFile")
files.base_path, files.format.file_format, files.format.color_depth = str(out.parent), "OPEN_EXR", "32"
files.file_slots.clear()
for name, socket in (("light", "Image"), ("keep", "IndexOB")):
    files.file_slots.new(f"{out.stem}_{name}_")
    tree.links.new(layers.outputs[socket], files.inputs[-1])
print(f"built {len(bpy.data.objects)} objects in {time.time() - start:.1f}s", flush=True)
if args.build_only:
    sys.exit(0)

start = time.time()
r.image_settings.file_format, r.image_settings.color_mode, r.filepath = "PNG", "RGB", str(out)
bpy.ops.render.render(write_still=True)


def read(name):
    path = next(out.parent.glob(f"{out.stem}_{name}_*.exr"))
    img = bpy.data.images.load(str(path))
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    path.unlink()
    return px.reshape(h, w, 4)[::-1, :, :3]


np.savez(out.with_suffix(".npz"), light=read("light"), keep=np.clip(read("keep")[..., 0] / 2, 0, 1).astype(np.float32))
print(f"rendered in {time.time() - start:.1f}s -> {out}", flush=True)
