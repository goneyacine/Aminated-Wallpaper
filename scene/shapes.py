"""Small building blocks shared by every model."""
import math

import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

import materials


def add(name, verts, faces, mat, location=(0, 0, 0), rot=None, quat=None, bevel=0.0, smooth=False, uvs=None, thick=0.0,
        thick_offset=-1.0):
    """Make an object. `uvs` holds one (u, v) for each vertex."""
    data = bpy.data.meshes.new(name)
    data.from_pydata([tuple(v) for v in verts], [], faces)
    if uvs:
        layer = data.uv_layers.new(name="UVMap")
        for loop in data.loops:
            layer.data[loop.index].uv = uvs[loop.vertex_index]
    o = bpy.data.objects.new(name, data)
    o.location = location
    if quat is not None:
        o.rotation_mode, o.rotation_quaternion = "QUATERNION", quat
    elif rot:
        o.rotation_euler = rot
    bpy.context.collection.objects.link(o)
    data.materials.append(materials.get(mat) if isinstance(mat, str) else mat)
    if smooth:
        data.polygons.foreach_set("use_smooth", [True] * len(data.polygons))
    if thick:
        m = o.modifiers.new("solid", "SOLIDIFY")
        m.thickness, m.offset = thick, thick_offset
    if bevel:
        m = o.modifiers.new("bevel", "BEVEL")
        m.width, m.segments, m.limit_method, m.angle_limit = bevel, 2, "ANGLE", 0.6
        m.harden_normals = False
    return o


def box(name, center, size, mat, bevel=0.0015, rot=(0, 0, 0)):
    x, y, z = (i / 2 for i in size)
    verts = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return add(name, verts, faces, mat, center, rot, bevel=bevel)


def tube(name, a, b, r, mat, r2=None, sides=24, caps=True, smooth=True):
    a, b = Vector(a), Vector(b)
    h, r2 = (b - a).length / 2, r if r2 is None else r2
    ring = [(math.cos(2 * math.pi * i / sides), math.sin(2 * math.pi * i / sides)) for i in range(sides)]
    verts = [(r * c, r * s, -h) for c, s in ring] + [(r2 * c, r2 * s, h) for c, s in ring]
    faces = [(i, (i + 1) % sides, sides + (i + 1) % sides, sides + i) for i in range(sides)]
    if caps:
        faces += [tuple(range(sides))[::-1], tuple(range(sides, 2 * sides))]
    o = add(name, verts, faces, mat, (a + b) / 2, quat=(b - a).to_track_quat("Z", "Y"))
    for f in o.data.polygons[:sides]:
        f.use_smooth = smooth
    return o


def path(name, points, r, mat, closed=False):
    """A round wire through the points."""
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.resolution_u = "3D", r, 3, 6
    s = c.splines.new("NURBS")
    s.points.add(len(points) - 1)
    for p, q in zip(s.points, points):
        p.co = (*q, 1)
    s.use_endpoint_u, s.use_cyclic_u, s.order_u = not closed, closed, 3
    o = bpy.data.objects.new(name, c)
    c.materials.append(materials.get(mat) if isinstance(mat, str) else mat)
    bpy.context.collection.objects.link(o)
    return o


def ball(name, center, size, mat, detail=3):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=0.5)
    verts = [tuple(c * s for c, s in zip(v.co, size)) for v in bm.verts]
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return add(name, verts, faces, mat, center, smooth=True)


def lathe(name, base, profile, mat, sides=56, smooth=True):
    """Turn a list of (radius, height) into a round object."""
    verts = [(r * math.cos(2 * math.pi * i / sides), r * math.sin(2 * math.pi * i / sides), h)
             for r, h in profile for i in range(sides)]
    faces = [(j * sides + i, j * sides + (i + 1) % sides, (j + 1) * sides + (i + 1) % sides, (j + 1) * sides + i)
             for j in range(len(profile) - 1) for i in range(sides)]
    o = add(name, verts, faces, mat, base, smooth=smooth)
    if smooth:
        o.data.set_sharp_from_angle(angle=math.radians(38))
    return o


def star(cx, cy, r, points=8, inner=0.55, turn=0.0):
    return [(cx + (r if i % 2 == 0 else r * inner) * math.cos(turn + math.pi * i / points),
             cy + (r if i % 2 == 0 else r * inner) * math.sin(turn + math.pi * i / points)) for i in range(2 * points)]


def circle(cx, cy, r, n=14):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def pierced(name, outline, holes, to_3d, mat, thick):
    """A flat plate with holes cut through it, bent into place by to_3d(x, y)."""
    loops = [[Vector((x, y, 0)) for x, y in loop] for loop in (outline, *holes)]
    flat = [v for loop in loops for v in loop]
    faces = [tuple(f) for f in tessellate_polygon(loops)]
    o = add(name, [to_3d(v.x, v.y) for v in flat], faces, mat, thick=thick, thick_offset=0)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    return o


def with_uv_around(o, repeats=1.0, z0=None, z1=None):
    """Wrap a round object's surface: u goes around, v goes up."""
    data, zs = o.data, [v.co.z for v in o.data.vertices]
    z0, z1 = min(zs) if z0 is None else z0, max(zs) if z1 is None else z1
    layer = data.uv_layers.new(name="UVMap")
    for poly in data.polygons:
        us = [math.atan2(data.vertices[i].co.y, data.vertices[i].co.x) / (2 * math.pi) for i in poly.vertices]
        if max(us) - min(us) > 0.5:
            us = [u + 1 if u < 0 else u for u in us]
        for loop, u, i in zip(poly.loop_indices, us, poly.vertices):
            layer.data[loop].uv = (u * repeats, (data.vertices[i].co.z - z0) / (z1 - z0))
    return o
