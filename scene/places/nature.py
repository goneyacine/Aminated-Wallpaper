# Hills, forests, snow and dunes for the invented places. Runs inside place.py, like the places themselves.
from mathutils import Vector, noise as mnoise
import numpy as np

def ridged(x, y, octaves=6, gain=.5, lac=2.03, seed=0):
    v, a, f, w = 0, 1, 1, 1
    for _ in range(octaves):
        n = 1 - abs(mnoise.noise(Vector((x * f + seed, y * f - seed, seed * .37))) * 1.9); n = max(0, n) ** 2 * w; w = min(1, n * 2); v += n * a; a *= gain; f *= lac
    return v / 1.9
def soft(x, y, octaves=4, seed=0):
    v, a, f = 0, .5, 1
    for _ in range(octaves): v += a * mnoise.noise(Vector((x * f + seed, y * f + seed * 1.7, seed))); a *= .5; f *= 2.07
    return v
def land(name, h, eye, near=8, far=16000, wide=62, rays=420, rings=300, heading=0):
    """Ground as a fan that starts under the eye: fine close by, coarse far away."""
    vs, fs = [], []
    for j in range(rings + 1):
        r = near * (far / near) ** (j / rings)
        for i in range(rays + 1): a = math.radians(heading - wide + 2 * wide * i / rays); x, y = eye[0] + r * math.sin(a), eye[1] + r * math.cos(a); vs.append((x, y, h(x, y)))
    for j in range(rings):
        for i in range(rays): k = j * (rays + 1) + i; fs.append((k, k + 1, k + rays + 2, k + rays + 1))
    add(name, vs, fs)

def needle_tree(name, bark, green, tall=1.0, tiers=26, arms=11, seed=0, snow=None, full=.23):
    """One spruce of height 1: hanging branches made of many small needle fans. Snow lies on the upper side."""
    rng = random.Random(seed); V, F, M = [], [], []
    def push(p, f, m): o = len(V); V.extend(p); F.extend(tuple(i + o for i in q) for q in f); M.extend([m] * len(f))
    n = 7; push([(.011 * (1 - k) * math.cos(i * math.tau / n), .011 * (1 - k) * math.sin(i * math.tau / n), k * .97) for k in (0, 1) for i in range(n)], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], 0)
    for t in range(tiers):
        q = t / (tiers - 1); z = .07 + .90 * q ** .93; L = full * (1 - q) ** .82 * (.86 + .28 * rng.random()) + .010
        for k in range(max(5, round(arms * (1 - .45 * q)))):
            a = k * math.tau / max(5, round(arms * (1 - .45 * q))) + t * 1.7 + rng.uniform(-.22, .22); z = .07 + .90 * min(1, max(0, q + rng.uniform(-.7, .7) / tiers)) ** .93; l = L * rng.uniform(.72, 1.12); c, s = math.cos(a), math.sin(a); droop = rng.uniform(.30, .52) * (1.05 - .5 * q); parts = 5
            for i in range(parts):
                u0, u1 = i / parts, (i + 1) / parts; w = l * .30 * (1 - u0 * .72) * rng.uniform(.8, 1.2)
                at = lambda u, side, up=0: (c * l * u - s * side, s * l * u + c * side, z - droop * l * u * (1.25 - .45 * u) + up)
                mid0, mid1 = at(u0, 0, .004), at(min(1, u1 + .10), 0, .002)
                for side in (-1, 1): tip = at(u1 + .10, side * w, -w * .34); base = at(u0 + .02, side * w * .16, -.002); push([mid0, mid1, tip, base], [(0, 1, 2, 3)], 1)
                if snow and rng.random() < .82: push([at(u0 + .02, -w * .40, .007), at(u1, -w * .30, .005), at(u1, w * .30, .005), at(u0 + .02, w * .40, .007)], [(0, 1, 2, 3)], 2)
    me = bpy.data.meshes.new(name); me.from_pydata([(x, y, z * tall) for x, y, z in V], [], F)
    for m in (bark, green) + ((snow,) if snow else ()): me.materials.append(MATS[m])
    me.polygons.foreach_set('material_index', M); me.validate(); return me
def plant(meshes, spots):
    """Copies of a few trees that share their shape, so that a whole forest fits into memory."""
    for i, (x, y, z, h, turn) in enumerate(spots):
        o = bpy.data.objects.new('tree', meshes[i % len(meshes)]); o.location = (x, y, z); w = h * random.uniform(.85, 1.15); o.scale = (w, w, h); o.rotation_euler = (random.uniform(-.03, .03), random.uniform(-.03, .03), turn); scene.collection.objects.link(o)
def scatter(n, eye, near, far, wide, keep, power=1.0, heading=0):
    """Random places in view, dense near the eye."""
    out = []
    while len(out) < n:
        r = near * (far / near) ** (random.random() ** power); a = math.radians(heading + random.uniform(-wide, wide)); x, y = eye[0] + r * math.sin(a), eye[1] + r * math.cos(a)
        if keep(x, y, r): out.append((x, y, r))
    return out
def slope_mix(name, flat, steep, rough=.9, vary=.3, scale=.05, lo=.55, hi=.80, bump=0, bumpscale=1.0, glow=0):
    """Two colors: one where the ground is flat, one where it is steep."""
    mat(name, flat, rough, vary=vary, scale=scale, glow=glow); m = MATS[name]; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']; src = b.inputs['Base Color'].links[0].from_socket
    g, s, r = n.new('ShaderNodeNewGeometry'), n.new('ShaderNodeSeparateXYZ'), n.new('ShaderNodeMapRange'); l.new(g.outputs['Normal'], s.inputs[0]); r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = lo, hi
    z = n.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value = scale * 3; z.inputs['Detail'].default_value = 7; l.new(n.new('ShaderNodeTexCoord').outputs['Object'], z.inputs['Vector']); l.new(math_node(n, l, 'ADD', s.outputs[2], math_node(n, l, 'MULTIPLY', math_node(n, l, 'SUBTRACT', z.outputs['Fac'], .5), .5)), r.inputs['Value'])
    l.new(mixc(n, l, r.outputs[0], steep, src), b.inputs['Base Color'])
    if bump: u = n.new('ShaderNodeBump'); u.inputs['Strength'].default_value = bump; u.inputs['Distance'].default_value = bumpscale; l.new(z.outputs['Fac'], u.inputs['Height']); l.new(u.outputs[0], b.inputs['Normal'])
