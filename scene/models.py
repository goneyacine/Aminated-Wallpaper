"""Bring in downloaded models: load once, then place as many light copies as needed."""
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

FOLDER = Path(__file__).resolve().parents[1] / "assets/models"
_loaded = {}


def load(name, file=None):
    """Returns (mesh objects, lowest corner, highest corner) in the model's own space."""
    if name not in _loaded:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(file or FOLDER / name / f"{name}.gltf"))
        new = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()
        parts = [(o.data, o.matrix_world.copy()) for o in new if o.type == "MESH"]
        points = [m @ Vector(c) for o, (_, m) in zip([o for o in new if o.type == "MESH"], parts) for c in o.bound_box]
        for o in new:
            bpy.data.objects.remove(o, do_unlink=True)
        lo, hi = Vector([min(p[i] for p in points) for i in range(3)]), Vector([max(p[i] for p in points) for i in range(3)])
        _loaded[name] = (parts, lo, hi)
    return _loaded[name]


def place(name, label, at, height=None, turn=0.0, scale=None):
    """Stand a copy on the point `at`, `height` meters tall."""
    parts, lo, hi = load(name)
    s = scale or height / (hi.z - lo.z)
    move = Matrix.Translation(Vector(at)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Scale(s, 4) @ Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)))
    made = []
    for data, matrix in parts:
        o = bpy.data.objects.new(label, data)
        o.matrix_world = move @ matrix
        bpy.context.collection.objects.link(o)
        made.append(o)
    return made


_cars = {}


def cars():
    """The ten cars of the pack, each centered on the ground with its nose toward -X."""
    if _cars:
        return _cars
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(FOLDER / "sketchfab/car_pack/files/scene.gltf"))
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    meshes, bodies = [], {}
    for o in new:
        if o.type != "MESH" or o.name.startswith("Cylinder"):
            continue
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        mid = sum(pts, Vector()) / 8
        meshes.append((o, mid))
        if o.parent and "body" in o.parent.name.lower() and "_Body_" in o.name:
            bodies[o.parent.name] = mid
    for name, mid in bodies.items():
        parts = [(o.data, o.matrix_world.copy()) for o, m in meshes if min(bodies, key=lambda k: (bodies[k].xy - m.xy).length) == name]
        nose = Vector((-mid.x, -mid.y, 0)).normalized()  # in the pack every car faces the middle
        turn = Matrix.Rotation(Vector((-1, 0)).angle_signed(nose.xy), 4, "Z")
        _cars[name.split()[0].lower()] = [(d, turn @ Matrix.Translation(Vector((-mid.x, -mid.y, 0))) @ m) for d, m in parts]
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    return _cars


def place_car(kind, label, at, turn):
    move = Matrix.Translation(Vector(at)) @ Matrix.Rotation(turn, 4, "Z")
    for data, matrix in cars()[kind]:
        o = bpy.data.objects.new(label, data)
        o.matrix_world = move @ matrix
        bpy.context.collection.objects.link(o)
