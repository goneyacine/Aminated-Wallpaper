"""Write everything the live program draws itself: leaves, lights, halos, smoke, camera and small room details."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scene"))
import layout as L  # noqa: E402
import outside  # noqa: E402

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
outside.LIVE = True
outside.build()
out = ROOT / "live/data"
leaves = np.array(outside.LEAVES, np.float32)
leaves.tofile(out / "leaves.bin")
lights = [(*o.location, o.data.energy, *o.data.color, 0.0) for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "POINT"]
halos = [(*c, size, power) for c, size, power in outside.HALOS]
smoke = [tuple(p) for p in outside.SMOKE]
road = [(outside.road_x(y), y, outside.ground(outside.road_x(y), y) + 0.08) for y in range(33, 128, 2)]
wires = [[tuple(o.matrix_world @ q.co.xyz) for q in o.data.splines[0].points] for o in bpy.data.objects if o.name.startswith("wire") and o.type == "CURVE"]
items = {k: {"center": list(v.center), "size": list(v.size)} for k, v in L.ITEMS.items()}
(out / "live.json").write_text(json.dumps({"camera": {k: list(v) if isinstance(v, tuple) else v for k, v in L.CAMERA.items()}, "lights": lights, "halos": halos, "smoke": smoke, "wires": wires, "road": road, "street": outside.STREET, "items": items,
                                           "window": {k: list(v) if isinstance(v, tuple) else v for k, v in L.WINDOW.items()}, "wall_y": L.ROOM["wall_y"]}), encoding="utf-8")
print(len(leaves), "leaves", len(lights), "lights", len(halos), "halos", len(smoke), "smoke", len(wires), "wires")
