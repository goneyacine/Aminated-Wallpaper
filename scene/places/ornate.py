# Marble, carving and lamps for the two holy mosques. Runs inside place.py. Rich pieces are made once and then repeated.
import bmesh
TEX = os.path.join(HERE, '..', '..', 'assets', 'textures')
def photo_stone(name, file, size, tint, light=1.0, sat=.25, rough=(.25, .55), bump=.25, coat=0, glow=0, over=None, dirt=.12):
    """A photographed stone, laid on from all sides at its real size. `over`: a drawn pattern on top of it."""
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']; co = n.new('ShaderNodeTexCoord').outputs['Object']; mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / size,) * 3; l.new(co, mp.inputs[0])
    def img(kind, color):
        t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, f'{file}_{kind}.jpg'), check_existing=True); t.image.colorspace_settings.name = 'sRGB' if color else 'Non-Color'; t.projection = 'BOX'; t.projection_blend = .2; l.new(mp.outputs[0], t.inputs[0]); return t.outputs['Color']
    c = img('color', True); h = n.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value, h.inputs['Value'].default_value = sat, light; l.new(c, h.inputs['Color']); x = n.new('ShaderNodeMix'); x.data_type, x.blend_type = 'RGBA', 'MULTIPLY'; x.inputs['Factor'].default_value = 1; x.inputs[7].default_value = (*tint, 1); l.new(h.outputs[0], x.inputs[6]); src = x.outputs[2]
    if over: src = over(n, l, co, src)
    z = n.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value = .11; z.inputs['Detail'].default_value = 7; l.new(co, z.inputs['Vector']); r = n.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = 1 - dirt * 1.8, 1 + dirt; l.new(z.outputs['Fac'], r.inputs[0]); v = n.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; l.new(src, v.inputs[0]); l.new(r.outputs[0], v.inputs['Scale']); src = v.outputs[0]
    l.new(src, b.inputs['Base Color']); q = n.new('ShaderNodeMapRange'); q.inputs['To Min'].default_value, q.inputs['To Max'].default_value = rough; l.new(img('rough', False), q.inputs[0]); l.new(q.outputs[0], b.inputs['Roughness']); u = n.new('ShaderNodeBump'); u.inputs['Strength'].default_value, u.inputs['Distance'].default_value = bump, .02; l.new(c, u.inputs['Height']); l.new(u.outputs[0], b.inputs['Normal']); b.inputs['Coat Weight'].default_value = coat
    if glow: l.new(src, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = glow
    MATS[name] = m; GEO[name] = ([], [])
def node_star(n, l, u, v, size):                 # an eight-pointed star in every tile: 0 outside, 1 on the lines of it
    a, b = (math_node(n, l, 'ABSOLUTE', math_node(n, l, 'SUBTRACT', math_node(n, l, 'FRACT', math_node(n, l, 'DIVIDE', q, size)), .5)) for q in (u, v)); sq = math_node(n, l, 'MAXIMUM', a, b); di = math_node(n, l, 'MULTIPLY', math_node(n, l, 'ADD', a, b), .7071)
    line = lambda d, r, w: math_node(n, l, 'LESS_THAN', math_node(n, l, 'ABSOLUTE', math_node(n, l, 'SUBTRACT', d, r)), w)
    k = math_node(n, l, 'MAXIMUM', line(sq, .30, .030), line(di, .30, .030)); k = math_node(n, l, 'MAXIMUM', k, line(sq, .485, .015)); return math_node(n, l, 'MAXIMUM', k, math_node(n, l, 'LESS_THAN', math_node(n, l, 'MAXIMUM', sq, di), .12))
def carved(size, dark, deep=.6):                 # walls covered with star carving
    def t(n, l, co, src):
        s = n.new('ShaderNodeSeparateXYZ'); l.new(co, s.inputs[0]); u = math_node(n, l, 'ADD', s.outputs[0], math_node(n, l, 'MULTIPLY', s.outputs[1], .9)); return mixc(n, l, math_node(n, l, 'MULTIPLY', node_star(n, l, u, s.outputs[2], size), deep), src, dark)
    return t
def floor_stars(size, dark, grout=.012, deep=.55):   # paving: slabs with inlaid stars
    def t(n, l, co, src):
        s = n.new('ShaderNodeSeparateXYZ'); l.new(co, s.inputs[0]); k = math_node(n, l, 'MULTIPLY', node_star(n, l, s.outputs[0], s.outputs[1], size), deep); g = [math_node(n, l, 'LESS_THAN', math_node(n, l, 'FRACT', math_node(n, l, 'DIVIDE', s.outputs[i], size / 8)), grout * 8) for i in (0, 1)]
        return mixc(n, l, math_node(n, l, 'MULTIPLY', math_node(n, l, 'MAXIMUM', g[0], g[1]), .30), mixc(n, l, k, src, dark), (.16, .14, .12))
    return t
def round_floor(rows, dark, band):               # the floor around the Kaaba: rings of slabs, a fine line for each row, darker bands
    def t(n, l, co, src):
        s = n.new('ShaderNodeSeparateXYZ'); l.new(co, s.inputs[0]); x, y = math_node(n, l, 'SUBTRACT', s.outputs[0], 1.2), math_node(n, l, 'SUBTRACT', s.outputs[1], .7); r = math_node(n, l, 'SQRT', math_node(n, l, 'ADD', math_node(n, l, 'MULTIPLY', x, x), math_node(n, l, 'MULTIPLY', y, y))); a = math_node(n, l, 'ARCTAN2', y, x)
        ring = math_node(n, l, 'FRACT', math_node(n, l, 'DIVIDE', r, rows)); line = math_node(n, l, 'LESS_THAN', ring, .055); joints = math_node(n, l, 'LESS_THAN', math_node(n, l, 'FRACT', math_node(n, l, 'MULTIPLY', a, 96 / math.tau)), .014)
        far = math_node(n, l, 'LESS_THAN', math_node(n, l, 'ABSOLUTE', math_node(n, l, 'SUBTRACT', math_node(n, l, 'FRACT', math_node(n, l, 'DIVIDE', r, band)), .5)), .035)
        w = n.new('ShaderNodeTexWhiteNoise'); w.noise_dimensions = '2D'; c = n.new('ShaderNodeCombineXYZ'); l.new(math_node(n, l, 'FLOOR', math_node(n, l, 'DIVIDE', r, rows)), c.inputs[0]); l.new(math_node(n, l, 'FLOOR', math_node(n, l, 'MULTIPLY', a, 96 / math.tau)), c.inputs[1]); l.new(c.outputs[0], w.inputs['Vector']); v = n.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; l.new(src, v.inputs[0]); l.new(math_node(n, l, 'ADD', .93, math_node(n, l, 'MULTIPLY', w.outputs['Value'], .10)), v.inputs['Scale'])
        return mixc(n, l, math_node(n, l, 'MAXIMUM', math_node(n, l, 'MULTIPLY', line, .55), math_node(n, l, 'MAXIMUM', math_node(n, l, 'MULTIPLY', joints, .30), math_node(n, l, 'MULTIPLY', far, .75))), v.outputs[0], dark)
    return t

class Piece:
    """A rich thing that is made once: collects faces for each material, then becomes one shape that can be repeated."""
    def __init__(s): s.v, s.f, s.m, s.names = [], [], [], []
    def push(s, mt, p, f):
        if mt not in s.names: s.names.append(mt)
        o = len(s.v); s.v.extend(p); s.f.extend(tuple(i + o for i in q) for q in f); s.m.extend([s.names.index(mt)] * len(f))
    def box(s, mt, x0, x1, y0, y1, z0, z1): s.push(mt, [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)])
    def turn(s, mt, x, y, prof, n=16, a0=0, wave=None):
        s.push(mt, [(x + r * (wave(i) if wave else 1) * math.cos(a0 + i * math.tau / n), y + r * (wave(i) if wave else 1) * math.sin(a0 + i * math.tau / n), z) for r, z in prof for i in range(n)], [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(prof) - 1) for i in range(n)])
    def mesh(s, name, smooth=()):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); [me.materials.append(MATS[q]) for q in s.names]; me.polygons.foreach_set('material_index', s.m); me.polygons.foreach_set('use_smooth', [s.names[i] in smooth for i in s.m]); me.validate(); return me
def put(me, x, y, z=0, a=0, s=(1, 1, 1)): o = bpy.data.objects.new(me.name, me); o.location, o.rotation_euler, o.scale = (x, y, z), (0, 0, a), s; scene.collection.objects.link(o); return o

def arch_curve(w, h, N=18):                     # a pointed arch that closes in a little at its foot, as in both mosques
    pts = []
    for k in range(N + 1): t = -1 + 2 * k / N; pts.append((w * t * (1 + .045 * math.sin(math.pi * abs(t)) * (abs(t) > .6)), h * (1 - abs(t) ** 2.25) ** .80))
    return pts
def bay(name, w, h, deep, light_, wall_='stone', dark='stone_dark', trim_='trim', rail=True, lamps=True, spring=.50, back='inner'):
    """One bay of a gallery, x along the wall, open side at y=0, looking to -y."""
    p = Piece(); half, zs = w * .5 - .62, h * spring; rise = min(half * 1.12, h * .34); A = arch_curve(half, rise); top = h - .95
    for sx in (-1, 1):
        x = sx * (w / 2); p.box(wall_, min(x, x - sx * .62), max(x, x - sx * .62), 0, .9, 0, zs); p.box(trim_, min(x, x - sx * .70), max(x, x - sx * .70), -.08, .98, 0, .55); p.box(trim_, min(x, x - sx * .72), max(x, x - sx * .72), -.10, 1.0, zs - .30, zs)
        c = x - sx * .40; p.turn(trim_, c, -.16, [(.25, .50), (.25, .62), (.19, .72), (.175, zs - .75), (.21, zs - .68), (.30, zs - .32), (.33, zs - .30), (.33, zs - .16), (0, zs - .16)], 12)
    front = [(x, 0, zs + z) for x, z in A]; up = [(x, 0, top) for x, z in A]; n = len(A); p.push(wall_, front + up, [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)]); p.push(wall_, front + [(x, .9, zs + z) for x, z in A], [(k, n + k, n + k + 1, k + 1) for k in range(n - 1)])
    for sx in (-1, 1): p.push(wall_, [(sx * half, 0, zs), (sx * w / 2, 0, zs), (sx * w / 2, 0, top), (sx * half, 0, top)], [(0, 1, 2, 3)])
    B = arch_curve(half + .42, rise + .46)                                          # wedge stones, light and dark in turn
    for k in range(n - 1): a, b, c, d = A[k], A[k + 1], B[k + 1], B[k]; q = [(e[0], y, zs + e[1]) for y in (-.09, 0) for e in (a, b, c, d)]; p.push(dark if k % 2 else trim_, q, [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
    for sx in (-1, 1): p.turn(dark, 0, 0, [], 3) if False else None; cx, cz = sx * (w / 2 - .55), top - .62; p.push(trim_, [(cx + .34 * math.cos(i * math.tau / 16), -.05, cz + .34 * math.sin(i * math.tau / 16)) for i in range(16)], [tuple(range(16))]); p.push(dark, [(cx + (.24 if i % 2 else .13) * math.cos(i * math.tau / 16), -.075, cz + (.24 if i % 2 else .13) * math.sin(i * math.tau / 16)) for i in range(16)], [tuple(range(16))])
    p.box('carved', -w / 2, w / 2, -.04, .9, top, top + .58); p.box(trim_, -w / 2, w / 2, -.16, .9, top + .58, h); p.box(trim_, -w / 2, w / 2, -.10, 0, top - .08, top)
    m = int(w / .42); [p.box(trim_, -w / 2 + (i + .28) * w / m, -w / 2 + (i + .72) * w / m, -.15, 0, top + .42, top + .58) for i in range(m)]
    p.push(back, [(-w / 2, deep, 0), (w / 2, deep, 0), (w / 2, deep, h), (-w / 2, deep, h)], [(0, 1, 2, 3)]); p.push(wall_, [(-w / 2, .9, h - .3), (w / 2, .9, h - .3), (w / 2, deep, h - .3), (-w / 2, deep, h - .3)], [(3, 2, 1, 0)])
    for sx in (-1, 1): p.box(wall_, sx * w / 2 - .35, sx * w / 2 + .35, deep * .55, deep * .55 + .7, 0, h - .3)
    if lamps: p.turn('lamp_warm', 0, deep * .38, [(.02, h * .62), (.20, h * .60), (.26, h * .55), (.18, h * .49), (.03, h * .47)], 10); p.turn('gold', 0, deep * .38, [(.02, h - .3), (.02, h * .62), (.10, h * .62)], 6)
    if rail:                                                                         # a pierced balustrade along the edge of the floor above
        z = h; p.box(trim_, -w / 2, w / 2, -.12, .05, z, z + .14); p.box(trim_, -w / 2, w / 2, -.15, .08, z + 1.02, z + 1.16); q = 4
        for i in range(q + 1): x = -w / 2 + i * w / q; p.box(trim_, x - .09, x + .09, -.15, .08, z, z + 1.24)
        for i in range(q):
            x0, x1 = -w / 2 + i * w / q + .09, -w / 2 + (i + 1) * w / q - .09; c, r = (x0 + x1) / 2, min((x1 - x0) / 2, .42)
            for a in range(8): u0, u1 = a * math.tau / 8 + .39, (a + 1) * math.tau / 8 + .39; e = lambda k, u: (c + k * math.cos(u), z + .58 + k * math.sin(u)); k0, k1 = r * .70, r * .98; s_ = [(*e(k0, u0),), (*e(k0, u1),), (*e(k1, u1),), (*e(k1, u0),)]; p.push(trim_, [(x, -.03, y) for x, y in s_], [(0, 1, 2, 3)])
            p.push(trim_, [(x0, -.03, z + .14), (x0 + .10, -.03, z + .14), (x1, -.03, z + 1.02), (x1 - .10, -.03, z + 1.02)], [(0, 1, 2, 3)]); p.push(trim_, [(x1 - .10, -.03, z + .14), (x1, -.03, z + .14), (x0 + .10, -.03, z + 1.02), (x0, -.03, z + 1.02)], [(0, 1, 2, 3)])
    return p.mesh(name)
def along(me, w, a, b, z=0, out=0):             # repeats a bay from a to b, stretched a little so that it fits. The open side is on the right hand
    L = math.dist(a, b); n = max(1, round(L / w)); ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L; ang = math.atan2(uy, ux)
    for i in range(n): u = (i + .5) * L / n; put(me, a[0] + ux * u + uy * out, a[1] + uy * u - ux * out, z, ang, (L / n / w, 1, 1))

def rich_minaret(name, h, w, stone='stone', dark='stone_dark', trim_='trim', slim=1.0):
    """Square foot, eight-sided middle, round top, three balconies on muqarnas, a crown of columns and an onion dome with its crescent."""
    p = Piece(); k = h / 104; b = w / 2 * slim; r2 = math.sqrt(2)
    def ring_boxes(mt, r, n, size, z0, z1, a0=0):
        for i in range(n):
            a = a0 + i * math.tau / n; c, s = math.cos(a), math.sin(a); u, v = size; p.push(mt, [(r * c + du * c * v - dv * s * u, r * s + du * s * v + dv * c * u, z) for z in (z0, z1) for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)])
    def balcony(z, r, n):
        for t in range(4): q = .22 * k * 3; rr = r * (1 + .115 * (t + 1)); p.turn(trim_ if t % 2 else stone, 0, 0, [(r * (1 + .115 * t), z + t * q), (rr, z + t * q + q * .25), (rr, z + (t + 1) * q)], n * 2); ring_boxes(dark if t % 2 else trim_, rr * .985, n * 2 + 8 * t, (r * .055, r * .06), z + t * q - q * .55, z + t * q + q * .35, .1 * t)
        zz, R_ = z + 4 * .66 * k, r * 1.50; p.turn(trim_, 0, 0, [(r * 1.44, zz), (R_, zz + .05), (R_, zz + .30 * k * 2), (r * .5, zz + .30 * k * 2)], 48); z1 = zz + .6 * k
        ring_boxes(trim_, R_ * .965, n * 2, (r * .022, r * .025), z1, z1 + 1.25 * k); p.turn(trim_, 0, 0, [(R_ * .99, z1 + 1.12 * k), (R_ * .99, z1 + 1.30 * k), (R_ * .92, z1 + 1.30 * k), (R_ * .92, z1 + 1.12 * k)], 48); p.turn('lattice', 0, 0, [(R_ * .955, z1 + .06), (R_ * .955, z1 + 1.12 * k)], 48); ring_boxes('lamp_warm', R_ * 1.0, n, (r * .035, r * .03), zz + .08, zz + .34 * k); return z1
    s4 = lambda r: r * r2                       # ---- the square foot, with tall blind arches
    p.turn(stone, 0, 0, [(s4(b), 0), (s4(b), 25 * k)], 4, math.pi / 4); p.turn(trim_, 0, 0, [(s4(b * 1.08), 0), (s4(b * 1.08), 1.6 * k), (s4(b), 2.0 * k)], 4, math.pi / 4)
    for q in range(4):
        c, s = math.cos(q * math.pi / 2), math.sin(q * math.pi / 2); at = lambda u, z, o: (c * (b + o) - s * u, s * (b + o) + c * u, z)
        for z0, z1 in ((3.2 * k, 12 * k), (13.6 * k, 23.4 * k)):
            A = arch_curve(b * .52, b * .72, 12); zz = z1 - b * .80; p.push(dark, [at(u, zz + v, .03) for u, v in A] + [at(b * .52, z0, .03), at(-b * .52, z0, .03)][::1], [tuple(range(len(A) + 2))]); I = arch_curve(b * .40, b * .56, 12); p.push('carved', [at(u, zz + v, .06) for u, v in I] + [at(b * .40, z0 + .3, .06), at(-b * .40, z0 + .3, .06)], [tuple(range(len(I) + 2))])
            p.push('slit', [at(-b * .09, z0 + (z1 - z0) * .30, .09), at(b * .09, z0 + (z1 - z0) * .30, .09), at(b * .09, z0 + (z1 - z0) * .62, .09), at(0, z0 + (z1 - z0) * .68, .09), at(-b * .09, z0 + (z1 - z0) * .62, .09)], [(0, 1, 2, 3, 4)])
        for u in (-1, 1): x, y, _ = at(u * b * .94, 0, .02); p.turn(trim_, x, y, [(b * .085, 1.6 * k), (b * .085, 24 * k)], 8)
    p.turn('carved', 0, 0, [(s4(b * 1.02), 24 * k), (s4(b * 1.02), 26.4 * k)], 4, math.pi / 4)
    z = balcony(26.4 * k, b * 1.02, 16)         # ---- eight sides
    p.turn(stone, 0, 0, [(b * .98, z), (b * .94, 47 * k)], 8, math.pi / 8); ring_boxes(trim_, b * .955, 8, (b * .055, b * .05), z, 47 * k, math.pi / 8)
    for i in range(8):
        a = i * math.tau / 8; c, s = math.cos(a), math.sin(a); at = lambda u, zz, o: (c * (b * .885 + o) - s * u, s * (b * .885 + o) + c * u, zz)
        for z0, z1 in ((z + 1.5 * k, z + 7.4 * k), (z + 8.6 * k, 45.4 * k)): A = arch_curve(b * .25, b * .34, 10); zz = z1 - b * .36; p.push(dark, [at(u, zz + v, .03) for u, v in A] + [at(b * .25, z0, .03), at(-b * .25, z0, .03)], [tuple(range(len(A) + 2))]); p.push('slit', [at(-b * .07, z0 + .8 * k, .06), at(b * .07, z0 + .8 * k, .06), at(b * .07, zz, .06), at(0, zz + b * .15, .06), at(-b * .07, zz, .06)], [(0, 1, 2, 3, 4)])
    p.turn('carved', 0, 0, [(b * .97, 45.6 * k), (b * .97, 47.6 * k)], 24)
    z = balcony(47.6 * k, b * .95, 16)          # ---- the round shaft, fluted, with spiral bands
    p.turn(stone, 0, 0, [(b * .80, z), (b * .76, 68 * k)], 48, 0, lambda i: 1 if i % 4 else .955)
    for t in range(5): zz = z + (68 * k - z) * (t + .5) / 5; p.turn(dark if t % 2 else 'carved', 0, 0, [(b * .80, zz - .55 * k), (b * .835, zz - .45 * k), (b * .835, zz + .45 * k), (b * .80, zz + .55 * k)], 36)
    p.turn('carved', 0, 0, [(b * .80, 66.6 * k), (b * .80, 68.2 * k)], 24); z = balcony(68.2 * k, b * .78, 14)
    for i in range(10): a = i * math.tau / 10; p.turn(trim_, b * .62 * math.cos(a), b * .62 * math.sin(a), [(b * .10, z), (b * .10, z + .4 * k), (b * .065, z + .6 * k), (b * .060, 79.6 * k), (b * .085, 80 * k), (b * .12, 80.8 * k)], 10)      # ---- the open lantern
    p.turn('lamp_soft', 0, 0, [(b * .34, z), (b * .34, 80.6 * k)], 16); p.turn(trim_, 0, 0, [(b * .2, 80.6 * k), (b * .80, 80.8 * k), (b * .92, 81.6 * k), (b * .92, 82.3 * k), (b * .70, 82.4 * k)], 40); ring_boxes(dark, b * .90, 28, (b * .035, b * .04), 80.7 * k, 81.6 * k)
    p.turn(stone, 0, 0, [(b * .60, 82.3 * k), (b * .58, 87 * k), (b * .63, 87.3 * k), (b * .63, 88 * k), (b * .50, 88.2 * k)], 32, 0, lambda i: 1 if i % 4 else .95); p.turn(trim_, 0, 0, [(b * r_, z_ * k) for r_, z_ in ((.44, 88.2), (.56, 89.2), (.60, 90.4), (.54, 91.8), (.38, 93.4), (.20, 94.9), (.08, 96.2), (.04, 97.2))], 32, 0, lambda i: 1 if i % 2 else .97)
    return p.mesh(name, ('gold',))
def lamp_post(name, h=7.5, arms=4):
    p = Piece(); p.turn('bronze', 0, 0, [(.30, 0), (.30, .5), (.14, .8), (.10, 1.2), (.075, h), (.02, h + .4)], 10)
    for i in range(arms): a = i * math.tau / arms; c, s = math.cos(a), math.sin(a); p.box('bronze', min(0, c * .85) - .035, max(0, c * .85) + .035, min(0, s * .85) - .035, max(0, s * .85) + .035, h - .35, h - .27); p.turn('lamp_white', c * .85, s * .85, [(.05, h - .25), (.24, h - .05), (.26, h + .22), (.12, h + .45), (.0, h + .5)], 10)
    return p.mesh(name)
def lamps_of_night():
    mat('lamp_warm', (1, .74, .42), .5, glow=16 * E + .02, glowcol=(1, .70, .36), vary=0); mat('lamp_soft', (.80, .60, .36), .6, glow=1.15 * E + .03, glowcol=(1, .72, .38), vary=0); mat('lamp_white', (.9, .88, .82), .4, glow=30 * E + .02, glowcol=(1, .90, .74), vary=0)
    mat('bronze', (.12, .085, .045), .4, .8, vary=.1); mat('slit', (.035, .030, .025), .3, glow=1.1 * E, glowcol=(1, .66, .30), vary=0)
def lattice_mat(color):                          # pierced stone: a pattern of holes
    mat('lattice', color, .6, vary=.05); m = MATS['lattice']; n, l = m.node_tree.nodes, m.node_tree.links; s = n.new('ShaderNodeSeparateXYZ'); l.new(n.new('ShaderNodeTexCoord').outputs['Object'], s.inputs[0]); a = math_node(n, l, 'ARCTAN2', s.outputs[1], s.outputs[0]); k = node_star(n, l, math_node(n, l, 'MULTIPLY', a, 5.2), s.outputs[2], .62); x, t = n.new('ShaderNodeMixShader'), n.new('ShaderNodeBsdfTransparent'); o = n['Material Output'].inputs['Surface']; b = o.links[0].from_socket; l.new(k, x.inputs[0]); l.new(t.outputs[0], x.inputs[1]); l.new(b, x.inputs[2]); l.new(x.outputs[0], o)

def rich_dome(name, R_, drum, high_, windows_=20):
    p = Piece(); p.turn('stone', 0, 0, [(R_ * 1.10, 0), (R_ * 1.10, .5), (R_ * 1.02, .7), (R_ * 1.02, drum)], 48); p.turn('trim', 0, 0, [(R_ * 1.02, drum - .5), (R_ * 1.12, drum - .2), (R_ * 1.12, drum + .15), (R_ * .98, drum + .3)], 48)
    for i in range(windows_): a = i * math.tau / windows_; c, s = math.cos(a), math.sin(a); A = arch_curve(R_ * .085, R_ * .11, 8); at = lambda u, z, o: (c * (R_ * 1.02 + o) - s * u, s * (R_ * 1.02 + o) + c * u, z); zz = drum * .62; p.push('slit', [at(u, zz + v, .06) for u, v in A] + [at(R_ * .085, 1.0, .06), at(-R_ * .085, 1.0, .06)], [tuple(range(len(A) + 2))])
    prof = [(R_ * .98 * max(0, math.cos(t)) ** .86, drum + .3 + high_ * math.sin(t)) for t in [i * math.pi / 2 / 16 for i in range(17)]]; p.turn('trim', 0, 0, prof, 72, 0, lambda i: 1 if i % 3 else 1.012); p.turn('carved', 0, 0, [(R_ * .995, drum + .3 + high_ * .10), (R_ * .985, drum + .3 + high_ * .22)], 72); return p.mesh(name)
def inside_(q, x, y):
    ok = False
    for i in range(len(q)): (x0, y0), (x1, y1) = q[i - 1], q[i]; ok ^= (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0
    return ok
def furnish(q, z, step, things, clear=()):
    c = mid(q); w = size(q); j = 0
    for u in range(-60, 61):
        for v in range(-60, 61):
            x, y = c[0] + (u * .848 - v * .53) * step, c[1] + (u * .53 + v * .848) * step
            if abs(x - c[0]) > w[0] or abs(y - c[1]) > w[1] or not inside_(q, x, y) or not all(inside_(q, x + dx, y + dy) for dx, dy in ((4, 0), (-4, 0), (0, 4), (0, -4))) or any(math.dist((x, y), k) < 12 for k in clear): continue
            put(things[(u * 3 + v * 5) % len(things)], x, y, z, .56)
def parapet():
    edge_ = Piece(); w_ = 3.2; edge_.box('trim', -w_ / 2, w_ / 2, -.18, .18, 0, .25); edge_.box('carved', -w_ / 2, w_ / 2, -.10, .10, .25, 1.05); edge_.box('trim', -w_ / 2, w_ / 2, -.20, .20, 1.05, 1.20); [edge_.push('trim', [(x + u, y, z) for y in (-.1, .1) for u, z in ((-.34, 1.2), (.34, 1.2), (.34, 1.55), (.16, 1.75), (0, 2.1), (-.16, 1.75), (-.34, 1.55))], [tuple(range(7))[::-1], tuple(range(7, 14))] + [(i, (i + 1) % 7, 7 + (i + 1) % 7, 7 + i) for i in range(7)]) for x in (-1.2, -.4, .4, 1.2)]; edge_ = edge_.mesh('edge')
    return edge_
def roof_things():
    sky_ = Piece(); sky_.box('trim', -1.9, 1.9, -1.9, 1.9, 0, .55); sky_.box('stone_dark', -2.0, 2.0, -2.0, 2.0, .55, .68); sky_.push('glazing', [(-1.75, -1.75, .7), (1.75, -1.75, .7), (1.75, 1.75, .7), (-1.75, 1.75, .7), (0, 0, 2.2)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])
    for q in range(4):
        c, s = math.cos(q * math.pi / 2), math.sin(q * math.pi / 2)
        for t in (-1, -.33, .33, 1): x0, y0 = 1.78, 1.78 * t; sky_.push('trim', [(c * x - s * y, s * x + c * y, z) for x, y, z in ((x0, y0 - .06, .72), (x0, y0 + .06, .72), (.06, t * .06 + .05, 2.27), (.06, t * .06 - .05, 2.27))], [(0, 1, 2, 3)])
    sky_ = sky_.mesh('skylight'); post = lamp_post('post', 6.5); unit = Piece(); unit.box('steel', -1.1, 1.1, -.8, .8, .2, 1.5); [unit.turn('dark', x, 0, [(.38, 1.51), (.38, 1.56), (0, 1.56)], 14) for x in (-.5, .5)]; unit = unit.mesh('unit')
    stair = Piece(); stair.box('stone', -2.6, 2.6, -1.9, 1.9, 0, 3.0); stair.box('carved', -2.7, 2.7, -2.0, 2.0, 2.5, 3.0); stair.box('trim', -2.85, 2.85, -2.15, 2.15, 3.0, 3.25); stair.box('slit', -.8, .8, -1.94, -1.9, 0, 2.2); [stair.box('trim', x - .16, x + .16, -2.0, -1.8, 0, 2.5) for x in (-2.5, -1.1, 1.1, 2.5)]; stair = stair.mesh('stair')
    return sky_, post, unit, stair
def real_hills(d0, d1, a0, a1, h, seed, middle, wide):
    """A mountain range with valleys and ridges, highest around the compass angle `middle` (counted from the east)."""
    from mathutils import Vector, noise as mn
    def rid(x, y):
        v, a, f, w = 0, 1, 1, 1
        for _ in range(7): q = max(0, 1 - abs(mn.noise(Vector((x * f + seed, y * f - seed, seed * .37))) * 1.9)) ** 2 * w; w = min(1, q * 2); v += q * a; a *= .52; f *= 2.05
        return v / 1.95
    N, M, vs = 620, 46, []
    for j in range(M + 1):
        q = j / M; d = d0 + (d1 - d0) * q
        for i in range(N + 1): ang = a0 + (a1 - a0) * i / N; a = math.radians(ang); x, y = d * math.cos(a), d * math.sin(a); e = h * math.sin(math.pi * min(1, q * .80 + .02)) ** .8 * (.34 + .80 * math.exp(-((ang - middle) / wide) ** 2)) * (.30 + .95 * rid(x / 1500, y / 1500)); vs.append((x, y, -12 + e))
    add('hill', vs, [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(M) for i in range(N)])
