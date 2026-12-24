"""Renders the light of a place in separate pictures: sky, five positions of the sun, night. The live program mixes them.
far(): what is seen outside. near(): the room, from the camera of the desk."""
import math
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

SHARES = (0.04, 0.27, 0.50, 0.73, 0.96)  # when the five suns shine, as shares of the day. The same numbers are in live/place.h
PAGES = {"mushaf_right": 0.4, "mushaf_left": 0.6, "live_screen": 0.70, "live_laptop": 0.79, "note_large": 0.85, "note_wide": 0.92, "note_small": 1.0}  # the live program lays the pages of the day and the changing texts on these
KINDS = {"sea": 0.5, "leaf": 0.25, "pine": 0.25, "glass": 0.75, "kiswa": 0.37, "flag": 0.12}  # what moves by itself, by the first word of the material


def suns(lat, heading):
    """Azimuth from the view direction (right is positive) and height, in degrees, on a day in spring."""
    out = []
    for s in SHARES:
        h, la = (s - 0.5) * math.pi, math.radians(lat)
        high = math.asin(math.cos(la) * math.cos(h))
        south = math.atan2(math.sin(h), math.cos(h) * math.sin(la))  # from south toward west
        out.append((math.degrees((south + math.pi - math.radians(heading) + math.pi) % math.tau - math.pi), math.degrees(high)))
    return out


def world(color, strength, group):
    w = bpy.context.scene.world or bpy.data.worlds.new("w")
    bpy.context.scene.world, w.use_nodes = w, True
    b = w.node_tree.nodes["Background"]
    for link in list(b.inputs["Color"].links):
        w.node_tree.links.remove(link)
    b.inputs["Color"].default_value, b.inputs["Strength"].default_value = (*color, 1), strength
    w.lightgroup = group


def add_suns(lat, heading, energy=4.0):
    for i, (side, high) in enumerate(suns(lat, heading)):
        d = bpy.data.lights.new(f"sun{i}", "SUN")
        d.energy, d.angle = energy, math.radians(1.0)
        a, e = math.radians(side), math.radians(max(high, 4))
        o = bpy.data.objects.new(f"sun{i}", d)
        yield o, a, e
        o.lightgroup = f"sun{i}"
        bpy.context.scene.collection.objects.link(o)


def shoot(out, sockets, samples, denoise, width):
    """Render once and return each requested output as a picture, top row first."""
    scene, layer = bpy.context.scene, bpy.context.view_layer
    r, c = scene.render, scene.cycles
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.film_transparent = "CYCLES", width, round(width * 9 / 16), 100, True
    r.threads_mode, r.threads = "FIXED", 7
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold, c.use_denoising = "CPU", samples, True, 0.02, False
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 6, 4, 3, 4, 16
    c.sample_clamp_indirect, c.blur_glossy, c.caustics_reflective, c.caustics_refractive = 3, 0.6, False, False
    scene.view_settings.view_transform = "Raw"
    layer.cycles.denoising_store_passes = denoise
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()
    layers, files = tree.nodes.new("CompositorNodeRLayers"), tree.nodes.new("CompositorNodeOutputFile")
    tree.links.new(layers.outputs["Image"], tree.nodes.new("CompositorNodeComposite").inputs["Image"])
    base = Path(out).with_suffix("")
    files.base_path, files.format.file_format, files.format.color_depth, files.format.color_mode = str(base.parent), "OPEN_EXR", "32", "RGBA"
    files.file_slots.clear()
    for name, socket in sockets.items():
        files.file_slots.new(f"tmp_{base.name}_{name}_")
        source = layers.outputs[socket]
        if denoise and name != "alpha":
            d = tree.nodes.new("CompositorNodeDenoise")
            d.use_hdr, d.prefilter = True, "FAST"
            tree.links.new(source, d.inputs["Image"])
            tree.links.new(layers.outputs["Denoising Normal"], d.inputs["Normal"])
            tree.links.new(layers.outputs["Denoising Albedo"], d.inputs["Albedo"])
            source = d.outputs[0]
        tree.links.new(source, files.inputs[-1])
    bpy.ops.render.render(write_still=False)
    pictures = {}
    for name in sockets:
        path = next(base.parent.glob(f"tmp_{base.name}_{name}_*.exr"))
        img = bpy.data.images.load(str(path))
        img.colorspace_settings.name = "Non-Color"
        w, h = img.size
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        pictures[name] = px.reshape(h, w, 4)[::-1].copy()
        bpy.data.images.remove(img)
        path.unlink()
    return pictures


def surfaces(out, width):
    """Depth, what kind of thing it is, and how much it faces the sky."""
    layer = bpy.context.view_layer
    for m in bpy.data.materials:
        if not m.use_nodes or not m.node_tree.nodes.get("Material Output"):
            continue
        n, link = m.node_tree.nodes, m.node_tree.links.new
        glow, mix, geo, slope = n.new("ShaderNodeEmission"), n.new("ShaderNodeCombineXYZ"), n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeSeparateXYZ")
        if m.name in PAGES:  # where on the page
            link(n.new("ShaderNodeTexCoord").outputs["UV"], slope.inputs[0]), link(slope.outputs["X"], mix.inputs[1]), link(slope.outputs["Y"], mix.inputs[2])
        else:
            link(geo.outputs["True Normal"], slope.inputs[0]), link(slope.outputs["Z"], mix.inputs[1])
        mix.inputs[0].default_value = PAGES.get(m.name) or KINDS.get(m.name.split("_")[0].split(".")[0], 0)
        link(mix.outputs[0], glow.inputs["Color"]), link(glow.outputs[0], n["Material Output"].inputs["Surface"])
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.hide_render = True
    bpy.context.scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0
    layer.use_pass_z = True
    bpy.context.scene.render.filter_size = bpy.context.scene.cycles.filter_width = 0.01
    p = shoot(out, {"data": "Image", "depth": "Depth"}, 1, False, width)
    return {"kind": np.clip(p["data"][..., 0], 0, 1), "slope": np.clip(p["data"][..., 1], 0, 1), "v": np.clip(p["data"][..., 2], 0, 1), "depth": p["depth"][..., 0]}


def groups(names):
    layer = bpy.context.view_layer
    for g in names:
        layer.lightgroups.add(name=g)


def write(out, light, alpha, info, start):
    half = {k: v[..., :3].astype(np.float16) for k, v in light.items()}
    np.savez(out, alpha=alpha.astype(np.float16), **half, **{k: v.astype(np.float32) for k, v in info.items()})
    print(Path(out).name, f"done in {time.time() - start:.0f}s,", {k: round(float(v.mean()), 4) for k, v in half.items()}, flush=True)


def far(scene, cam, co, place, night, lat, night_lights, night_sky, out, width, samples, fire=None):
    start = time.time()
    heading = -math.degrees(co.rotation_euler[2])  # compass direction of the view
    names = ["night"] if night else ["day"] + [f"sun{i}" for i in range(5)]
    groups(names)
    if night:
        world(night_sky, 1, "night")
        for o in list(scene.collection.objects) + (night_lights(co.rotation_euler[2]) and []):
            pass
        for o in scene.collection.objects:
            o.lightgroup = "night"
    else:
        world((1, 1, 1), 1, "day")
        for o, a, e in add_suns(lat, heading):
            a += math.radians(heading)  # back to the compass
            o.rotation_mode, o.rotation_quaternion = "QUATERNION", (-Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))).to_track_quat("-Z", "Y")
    light = shoot(out, {"alpha": "Image", **{g: f"Combined_{g}" for g in names}}, samples, True, width)
    alpha = light.pop("alpha")[..., 3]
    if night:
        write(out, light, alpha, {}, start)
        return
    bpy.context.view_layer.update()
    turn = co.matrix_world.to_3x3()
    ahead = turn @ Vector((0, 0, -1))
    half = cam.sensor_width / 2 / cam.lens
    info = surfaces(out, width)
    info["view"] = np.array([heading, math.degrees(math.asin(ahead.z)), half, 2 * cam.shift_y * half, co.location.z])
    if fire:  # seen from the eye: right, forward, up
        d, h = Vector(fire) - co.location, math.radians(heading)
        info["fire_at"] = np.array([d.x * math.cos(h) - d.y * math.sin(h), d.x * math.sin(h) + d.y * math.cos(h), d.z])
    write(out, light, alpha, info, start)


def near(build, place, lat, heading, out, width, samples, extra=("lamp",)):
    """The room. `build` makes it; lamps carry their light group in their name: lamp_..., fire_..."""
    import layout as L

    start, scene = time.time(), bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    groups(["day"] + [f"sun{i}" for i in range(5)] + list(extra))
    build()
    for o in bpy.data.objects:
        if o.type == "LIGHT" or any(o.name.startswith(g + "_") for g in extra):
            o.lightgroup = next((g for g in extra if o.name.startswith(g)), extra[0])
    world((1, 1, 1), 1, "day")
    for o, a, e in add_suns(lat, heading):
        o.rotation_mode, o.rotation_quaternion = "QUATERNION", (-Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))).to_track_quat("-Z", "Y")
    data = bpy.data.cameras.new("camera")
    data.lens, data.sensor_width, data.clip_start = L.CAMERA["lens"], L.CAMERA["sensor"] * 2048 / 1920, 0.02
    camera = bpy.data.objects.new("camera", data)
    camera.location, camera.rotation_mode = L.CAMERA["pos"], "QUATERNION"
    camera.rotation_quaternion = (Vector(L.CAMERA["target"]) - Vector(L.CAMERA["pos"])).to_track_quat("-Z", "Y")
    scene.collection.objects.link(camera)
    scene.camera = camera
    names = ["day"] + [f"sun{i}" for i in range(5)] + list(extra)
    light = shoot(out, {"alpha": "Image", **{g: f"Combined_{g}" for g in names}}, samples, True, width)
    alpha = light.pop("alpha")[..., 3]
    write(out, light, alpha, surfaces(out, width), start)
