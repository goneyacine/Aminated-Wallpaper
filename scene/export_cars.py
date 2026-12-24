"""Turn four cars of the pack into simple colored triangles for the live program."""
import struct
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scene"))
import models  # noqa: E402

names = list(models.cars())
print("cars", names)
pick = [n for n in ("sedan", "wagon", "minivan", "suv", "offroad", "hatchback", "pickup") if n in names][:4]
images, blocks = {}, []


def pixels(img):
    if img.name not in images:
        a = np.empty(img.size[0] * img.size[1] * 4, np.float32)
        img.pixels.foreach_get(a)
        images[img.name] = a.reshape(img.size[1], img.size[0], 4)
    return images[img.name]


for name in pick:
    rows = []
    for data, matrix in models.cars()[name]:
        data.calc_loop_triangles()
        mat = data.materials[0]
        base = mat.node_tree.nodes.get("Principled BSDF")
        kind = "glass" if "glass" in mat.name.lower() else "optics" if "optic" in mat.name.lower() else "wheel" if "whee" in mat.name.lower() else "body"
        tex = next((n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and n.image.colorspace_settings.name == "sRGB"), None)
        flat = tuple(base.inputs["Base Color"].default_value)[:3] if base else (0.3, 0.3, 0.3)
        uv, turn = data.uv_layers.active, matrix.to_3x3().inverted().transposed()
        for tri in data.loop_triangles:
            for loop, corner in zip(tri.loops, tri.split_normals):
                p, n = matrix @ data.vertices[data.loops[loop].vertex_index].co, (turn @ __import__("mathutils").Vector(corner)).normalized()
                color = flat
                if tex and uv:
                    px, (u, v) = pixels(tex), uv.data[loop].uv
                    color = tuple(float(c) ** 2.2 for c in px[int(v % 1 * (px.shape[0] - 1)), int(u % 1 * (px.shape[1] - 1)), :3])
                shine, lamp = {"glass": 1.6, "optics": 1.0, "wheel": 0.25, "body": 1.0}[kind], 0.0
                if kind == "glass":
                    color = (0.006, 0.007, 0.009)
                if kind == "optics" and p.x < -1.5:
                    lamp = 1.0
                if kind == "optics" and p.x > 1.5:
                    lamp = 2.0
                rows.append((*p, lamp, *n, 0.0, *color, shine))
    blocks.append(np.array(rows, np.float32))
    print(name, len(rows) // 3, "triangles")
with open(ROOT / "live/data/cars.bin", "wb") as f:
    f.write(struct.pack(f"<{1 + len(blocks)}i", len(blocks), *(len(b) for b in blocks)))
    for b in blocks:
        f.write(b.tobytes())
