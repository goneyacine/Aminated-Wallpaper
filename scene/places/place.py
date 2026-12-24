# Real places, true to scale: 1 unit = 1 metre, x east, y north. Each place has its own file with the model.
# Outlines and positions: OpenStreetMap contributors (ODbL). blender -b -P place.py -- PLACE day|night OUT.png WIDTH SAMPLES   a quick look
#      or: ... PLACE lightday|lightnight OUT.npz WIDTH SAMPLES   the separate lights for the live program
import bpy, json, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
city, when, out, width, samples = sys.argv[sys.argv.index('--') + 1:][:5]
width, samples, night, export = int(width), int(samples), when.endswith('night'), when.startswith('light')
if export: sys.path.insert(0, HERE); import lights  # noqa: E702
OVERSCAN = 2048 / 1920 if export else 1
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
LAT, LON = {'makkah': (21.42251, 39.82617), 'madinah': (24.46780, 39.61115), 'algiers': (36.7851, 3.0605), 'ramadan': (36.7851, 3.0605), 'aqsa': (31.7780, 35.2354)}.get(city, (47.0, 0.0))     # invented places lie somewhere in the north
kx = math.cos(math.radians(LAT)) * 111320
MAP = []
known = os.path.join(HERE, 'data', city + '.json')
for e in json.load(open(known, encoding='utf8'))['elements'] if os.path.exists(known) else []:
    P = lambda p: ((p['lon'] - LON) * kx, (p['lat'] - LAT) * 110574)
    if e['type'] == 'way': MAP.append((e['id'], e.get('tags', {}), [P(p) for p in e['geometry']]))
def way(i): return next(r for n, t, r in MAP if n == i)
def num(v, d=0):
    try: return float(str(v).split()[0])
    except Exception: return d
def mid(r): r = r[:-1] if r[0] == r[-1] else r; return sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r)
def size(r): xs, ys = [p[0] for p in r], [p[1] for p in r]; return max(xs) - min(xs), max(ys) - min(ys)

# ---- materials
MATS, GEO = {}, {}
def mat(name, color, rough=.6, metal=0, glow=0, glowcol=None, vary=.12, scale=.6, tex=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']
    b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = rough, metal
    c = n.new('ShaderNodeRGB'); c.outputs[0].default_value = (*color, 1); src = c.outputs[0]; co = n.new('ShaderNodeTexCoord').outputs['Object']
    if tex: src = tex(n, l, co, src)
    if vary:
        z = n.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value = scale; z.inputs['Detail'].default_value = 5; l.new(co, z.inputs['Vector'])
        r = n.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = 1 - vary * 1.6, 1 + vary * 1.6; l.new(z.outputs['Fac'], r.inputs['Value'])
        x = n.new('ShaderNodeVectorMath'); x.operation = 'SCALE'; l.new(src, x.inputs[0]); l.new(r.outputs[0], x.inputs['Scale']); src = x.outputs[0]
    l.new(src, b.inputs['Base Color'])
    if glow:
        if glowcol: b.inputs['Emission Color'].default_value = (*glowcol, 1)
        else: l.new(src, b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = glow
    MATS[name] = m; GEO[name] = ([], [])
def add(name, vs, fs):
    V, F = GEO[name]; o = len(V); V.extend(vs); F.extend(tuple(i + o for i in f) for f in fs)
def math_node(n, l, op, a, b=0):
    m = n.new('ShaderNodeMath'); m.operation = op
    for i, v in enumerate((a, b)):
        if isinstance(v, (int, float)): m.inputs[i].default_value = v
        else: l.new(v, m.inputs[i])
    return m.outputs[0]
def mixc(n, l, f, a, b):
    m = n.new('ShaderNodeMix'); m.data_type = 'RGBA'; l.new(f, m.inputs['Factor']) if not isinstance(f, float) else None
    for i, v in (('A', a), ('B', b)):
        s = next(q for q in m.inputs if q.name == i and q.type == 'RGBA'); s.default_value = (*v, 1) if isinstance(v, tuple) else s.default_value
        if not isinstance(v, tuple): l.new(v, s)
    return next(q for q in m.outputs if q.type == 'RGBA')
def rings(step, w, dark):                      # prayer rows that circle the Kaaba
    def t(n, l, co, src):
        s = n.new('ShaderNodeSeparateXYZ'); l.new(co, s.inputs[0]); x, y = s.outputs[0], s.outputs[1]
        r = math_node(n, l, 'SQRT', math_node(n, l, 'ADD', math_node(n, l, 'MULTIPLY', x, x), math_node(n, l, 'MULTIPLY', y, y)))
        return mixc(n, l, math_node(n, l, 'LESS_THAN', math_node(n, l, 'MODULO', r, step), w), src, dark)
    return t
def grid(step, w, dark, both=True):
    def t(n, l, co, src):
        s = n.new('ShaderNodeSeparateXYZ'); l.new(co, s.inputs[0]); f = [math_node(n, l, 'LESS_THAN', math_node(n, l, 'FLOORED_MODULO', s.outputs[i], step), w) for i in (0, 1)]
        return mixc(n, l, math_node(n, l, 'MAXIMUM', f[0], f[1]), src, dark)
    return t
def bands(step, w, dark):                      # courses of darker stone
    def t(n, l, co, src):
        s = n.new('ShaderNodeSeparateXYZ'); l.new(co, s.inputs[0]); return mixc(n, l, math_node(n, l, 'LESS_THAN', math_node(n, l, 'FLOORED_MODULO', s.outputs[2], step), w), src, dark)
    return t
def windows(lit):                              # tall buildings: bays between piers, some rooms lit, each in its own way
    def t(n, l, co, src):
        s = n.new('ShaderNodeSeparateXYZ'); l.new(co, s.inputs[0]); g = n.new('ShaderNodeSeparateXYZ'); l.new(n.new('ShaderNodeNewGeometry').outputs['True Normal'], g.inputs[0])
        side = math_node(n, l, 'GREATER_THAN', math_node(n, l, 'ABSOLUTE', g.outputs[0]), .7); u = math_node(n, l, 'ADD', math_node(n, l, 'MULTIPLY', s.outputs[0], math_node(n, l, 'SUBTRACT', 1, side)), math_node(n, l, 'MULTIPLY', s.outputs[1], side))
        cu, cv = math_node(n, l, 'DIVIDE', u, 3.7), math_node(n, l, 'DIVIDE', s.outputs[2], 3.5); fu, fv = math_node(n, l, 'FRACT', cu), math_node(n, l, 'FRACT', cv)
        inside_ = lambda a, lo, hi: math_node(n, l, 'MULTIPLY', math_node(n, l, 'GREATER_THAN', a, lo), math_node(n, l, 'LESS_THAN', a, hi))
        f = math_node(n, l, 'MULTIPLY', inside_(fu, .20, .80), inside_(fv, .20, .84)); bar = math_node(n, l, 'SUBTRACT', 1, inside_(fu, .485, .515)); f = math_node(n, l, 'MULTIPLY', math_node(n, l, 'MULTIPLY', f, bar), math_node(n, l, 'LESS_THAN', math_node(n, l, 'ABSOLUTE', g.outputs[2]), .5))
        c = n.new('ShaderNodeCombineXYZ'); l.new(math_node(n, l, 'FLOOR', cu), c.inputs[0]); l.new(math_node(n, l, 'FLOOR', cv), c.inputs[1]); l.new(side, c.inputs[2]); w = n.new('ShaderNodeTexWhiteNoise'); l.new(c.outputs[0], w.inputs['Vector']); r = n.new('ShaderNodeSeparateColor'); l.new(w.outputs['Color'], r.inputs[0])
        wall_ = mixc(n, l, math_node(n, l, 'MULTIPLY', math_node(n, l, 'GREATER_THAN', fv, .92), .5), src, (.36, .32, .27))
        if not lit: return mixc(n, l, f, wall_, mixc(n, l, r.outputs[0], (.050, .062, .078), (.17, .17, .16)))
        on = math_node(n, l, 'MULTIPLY', math_node(n, l, 'LESS_THAN', w.outputs['Value'], .30), math_node(n, l, 'ADD', .12, math_node(n, l, 'MULTIPLY', r.outputs[1], .95))); room_ = mixc(n, l, on, (.006, .008, .013), mixc(n, l, r.outputs[2], (1.5, .72, .28), (1.25, 1.0, .72)))
        x = n.new('ShaderNodeVectorMath'); x.operation = 'SCALE'; x.inputs['Scale'].default_value = .055; l.new(wall_, x.inputs[0]); return mixc(n, l, f, x.outputs[0], room_)
    return t
def galleries(storey, z0=0.0, bay=2.6):        # the depth of a lit hall behind its arches: lamps under the ceiling, columns, a darker floor
    def t(n, l, co, src):
        s = n.new('ShaderNodeSeparateXYZ'); l.new(co, s.inputs[0]); z = math_node(n, l, 'FRACT', math_node(n, l, 'DIVIDE', math_node(n, l, 'SUBTRACT', s.outputs[2], z0), storey)); u = math_node(n, l, 'ADD', s.outputs[0], math_node(n, l, 'MULTIPLY', s.outputs[1], 1.31))
        c = math_node(n, l, 'ABSOLUTE', math_node(n, l, 'SUBTRACT', math_node(n, l, 'FRACT', math_node(n, l, 'DIVIDE', u, bay)), .5)); column = math_node(n, l, 'LESS_THAN', c, .11); w = n.new('ShaderNodeTexWhiteNoise'); w.noise_dimensions = '1D'; l.new(math_node(n, l, 'FLOOR', math_node(n, l, 'DIVIDE', u, bay * 2)), w.inputs['W'])
        k = math_node(n, l, 'MULTIPLY', math_node(n, l, 'ADD', .16, math_node(n, l, 'MULTIPLY', math_node(n, l, 'POWER', z, 1.6), 1.15)), math_node(n, l, 'SUBTRACT', 1, math_node(n, l, 'MULTIPLY', column, .62))); k = math_node(n, l, 'MULTIPLY', k, math_node(n, l, 'ADD', .72, math_node(n, l, 'MULTIPLY', w.outputs['Value'], .42)))
        x = n.new('ShaderNodeVectorMath'); x.operation = 'SCALE'; l.new(src, x.inputs[0]); l.new(k, x.inputs['Scale']); return x.outputs[0]
    return t
def embroidery(n, l, co, src):                 # gold thread pattern only: the real band has Quran text, which must not be imitated
    v = n.new('ShaderNodeTexVoronoi'); v.feature = 'DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value = 5; l.new(co, v.inputs['Vector']); return mixc(n, l, math_node(n, l, 'GREATER_THAN', v.outputs['Distance'], .075), src, (.03, .022, .012))

# ---- shapes
def prism(name, r, z0, z1, top=None):
    r = r[:-1] if r[0] == r[-1] else list(r); a = sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))
    if a < 0: r = r[::-1]
    n = len(r); add(name, [(*p, z0) for p in r] + [(*p, z1) for p in r], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + ([] if top else [tuple(range(n, 2 * n))]))
    if top: add(top, [(*p, z1) for p in r], [tuple(range(n))])
def block(name, x, y, w, d, z0, z1, a=0):
    c, s = math.cos(a), math.sin(a); prism(name, [(x + u * c - v * s, y + u * s + v * c) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))], z0, z1)
def lathe(name, x, y, prof, n=24, turn=0):
    vs = [(x + r * math.cos(turn + i * math.tau / n), y + r * math.sin(turn + i * math.tau / n), z) for r, z in prof for i in range(n)]
    add(name, vs, [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(prof) - 1) for i in range(n)])
def dome(name, x, y, r, z, h, n=28, point=1.0):
    lathe(name, x, y, [(r * math.cos(a) ** point, z + h * math.sin(a)) for a in [i * math.pi / 2 / 12 for i in range(13)]], n)
def finial(x, y, z, h):
    lathe('gold', x, y, [(.05 * h, z), (.12 * h, z + .12 * h), (.03 * h, z + .25 * h), (.09 * h, z + .38 * h), (.02 * h, z + .5 * h), (.02 * h, z + .62 * h)], 10)
    k = 16; R0 = .18 * h; vs, fs = [], []            # crescent, open to the sky
    for i in range(k + 1):
        a = math.radians(-245 + 310 * i / k); w = .05 * h * math.sin(math.pi * i / k) + .004 * h
        for r in (R0 - w, R0 + w): vs.append((x + r * math.cos(a), y, z + .8 * h + r * math.sin(a)))
    add('gold', vs, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(k)])
def arcade(stone, back, a, b, z0, h, bay, depth=5, pier=.24, spring=.55):
    L = math.dist(a, b); n = max(1, round(L / bay)); ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L; nx, ny = uy, -ux   # n points to the open side
    at = lambda u, z, d=0: (a[0] + ux * u - nx * d, a[1] + uy * u - ny * d, z)
    w = L / n
    for i in range(n):
        x0, x1 = i * w + w * pier / 2, (i + 1) * w - w * pier / 2; c, half = (x0 + x1) / 2, (x1 - x0) / 2; zs = z0 + h * spring; N = 10
        add(stone, [at(i * w, z0), at(x0, z0), at(x0, z0 + h), at(i * w, z0 + h), at(x1, z0), at((i + 1) * w, z0), at((i + 1) * w, z0 + h), at(x1, z0 + h)], [(0, 1, 2, 3), (4, 5, 6, 7)])
        arch = [(c + half * math.cos(math.pi * (1 - k / N)), zs + min(h * .36, half * 1.15) * (1 - abs(1 - 2 * k / N) ** 2.1)) for k in range(N + 1)]
        vs = [at(u, z) for u, z in arch] + [at(u, z0 + h) for u, z in arch] + [at(u, z, 1.1) for u, z in arch]; m = N + 1
        add(stone, vs, [(k, k + 1, m + k + 1, m + k) for k in range(N)] + [(k, 2 * m + k, 2 * m + k + 1, k + 1) for k in range(N)])
        for u in (x0, x1): add(stone, [at(u, z0), at(u, zs), at(u, zs, 1.1), at(u, z0, 1.1)], [(0, 1, 2, 3)])
    add(back, [at(0, z0, depth), at(L, z0, depth), at(L, z0 + h, depth), at(0, z0 + h, depth)], [(0, 1, 2, 3)]); add(stone, [at(0, z0 + h), at(L, z0 + h), at(L, z0 + h, depth), at(0, z0 + h, depth)], [(0, 1, 2, 3)])
def crenels(name, a, b, z, step=1.5, h=1.3):
    L = math.dist(a, b); ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    for i in range(int(L / step)):
        u = (i + .5) * step; q = lambda d, zz: (a[0] + ux * (u + d), a[1] + uy * (u + d), zz); add(name, [q(-.5, z), q(.5, z), q(.5, z + h * .55), q(0, z + h), q(-.5, z + h * .55)], [(0, 1, 2, 3, 4)])
def minaret(x, y, h, w, turn=0, stone='stone', trim='trim'):
    k = h / 104; b = w / 2; o = math.pi / 8 + turn; s4 = math.sqrt(2)
    lathe(stone, x, y, [(b * s4, 0), (b * s4, 27 * k)], 4, math.pi / 4 + turn); lathe(trim, x, y, [(b * s4 * 1.0, 27 * k), (b * s4 * 1.3, 29 * k), (b * s4 * 1.3, 30.4 * k), (b * .8, 30.4 * k)], 4, math.pi / 4 + turn)
    lathe(stone, x, y, [(b * 1.02, 30 * k), (b * 1.02, 48 * k)], 8, o); lathe(trim, x, y, [(b * 1.02, 48 * k), (b * 1.45, 50.4 * k), (b * 1.45, 51.8 * k), (b * .7, 51.8 * k)], 8, o)
    lathe(stone, x, y, [(b * .9, 51 * k), (b * .86, 69 * k)], 24); lathe(trim, x, y, [(b * .86, 69 * k), (b * 1.28, 71.2 * k), (b * 1.28, 72.6 * k), (b * .6, 72.6 * k)], 24)
    for i in range(8): a = i * math.tau / 8 + o; lathe(stone, x + b * .74 * math.cos(a), y + b * .74 * math.sin(a), [(b * .12, 72 * k), (b * .12, 81 * k)], 6)
    lathe('inner', x, y, [(b * .42, 72 * k), (b * .42, 81 * k)], 12); lathe(trim, x, y, [(b * .2, 81 * k), (b * 1.0, 81 * k), (b * 1.08, 82.4 * k), (b * .72, 82.4 * k)], 24)
    lathe(stone, x, y, [(b * .7, 82 * k), (b * .62, 90 * k), (b * .3, 96 * k)], 24); dome(trim, x, y, b * .4, 95 * k, 3.4 * k, 16, .8); finial(x, y, 98 * k, 7 * k)

def mountains(d0, d1, a0, a1, h, peak=0, seed=0):
    N, M, vs = 260, 7, []
    f = lambda t: sum(math.sin(t * k + seed * k) * w for k, w in ((7, .5), (17, .3), (41, .16), (97, .09), (211, .05)))
    for j in range(M):
        q = j / (M - 1)
        for i in range(N + 1):
            t = i / N; a = a0 + (a1 - a0) * t; e = h * (.62 + .38 * f(t + q * .012)) * (.55 + .45 * math.exp(-((t - peak) * 4) ** 2) if peak else 1); z = -20 + e * q ** 1.25 * (1 + .16 * math.sin(i * 1.7 + j * 2.1) * (1 - q)); d = d0 + (d1 - d0) * q; vs.append((d * math.cos(a), d * math.sin(a), max(-20, z)))
    add('hill', vs, [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(M - 1) for i in range(N)])
E = 1.0 if night else 0
LIGHTS, BG, SUN, SKY, HAZE = None, (.010, .017, .045), (34, 62), .085, None
def light(kind, energy, col, loc, rot=(0, 0, 0), size_=None):
    d = bpy.data.lights.new('l', kind); d.energy, d.color = energy, col; o = bpy.data.objects.new('l', d); scene.collection.objects.link(o); o.location, o.rotation_euler = loc, rot
    if size_: setattr(d, "shadow_soft_size" if kind == "POINT" else "size", size_)
    return d
exec(compile(open(os.path.join(HERE, city + '.py'), encoding='utf8').read(), city + '.py', 'exec'))
if HAZE and not export:                                       # far things fade into the air
    for m in MATS.values():
        n, l = m.node_tree.nodes, m.node_tree.links; o = n['Material Output'].inputs['Surface']; s = o.links[0].from_socket; d = n.new('ShaderNodeCameraData'); e = n.new('ShaderNodeEmission'); e.inputs[0].default_value = (*HAZE[1], 1); x = n.new('ShaderNodeMixShader')
        l.new(math_node(n, l, 'SUBTRACT', 1, math_node(n, l, 'EXPONENT', math_node(n, l, 'DIVIDE', d.outputs['View Distance'], -HAZE[0]))), x.inputs[0]); l.new(s, x.inputs[1]); l.new(e.outputs[0], x.inputs[2]); l.new(x.outputs[0], o)
for name, (vs, fs) in GEO.items():
    if not vs: continue
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.materials.append(MATS[name]); me.validate(); ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
    if name in ('green', 'gold', 'cloth', 'silver', 'dome_grey') or name == 'lead' and city != 'aqsa': me.shade_smooth()

cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); scene.collection.objects.link(co); scene.camera = co; co.location = C
co.rotation_euler = (math.pi / 2, 0, math.atan2(target[1] - C[1], target[0] - C[0]) - math.pi / 2); cam.lens = 36 * f / 1600 / OVERSCAN; cam.shift_y = 0 if hz is None else (hz - 450) / 1600 / OVERSCAN; cam.clip_end = 20000
if hz is None: co.rotation_euler[0] -= math.atan2(C[2] - 6.5, math.dist(C[:2], (1.2, .7))) + math.atan(120 / f)      # looking down, the Kaaba a little above the middle
w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links; bg = n['Background']
look = co.rotation_euler[2]
if export: lights.far(scene, cam, co, city, night, LAT, LIGHTS, BG, out, width, samples, globals().get('FIRE')); sys.exit(0)
if night:
    bg.inputs[0].default_value, bg.inputs[1].default_value = (*BG, 1), 1; LIGHTS(look)
else:
    sky = n.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'; sky.sun_elevation = math.radians(SUN[0]); sky.sun_rotation = -look + math.radians(SUN[1]); sky.sun_intensity = .6; sky.dust_density = 2.2; sky.altitude = 300; l.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = SKY
scene.render.engine = 'CYCLES'; cy = scene.cycles; cy.device = 'CPU'; cy.samples = samples; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 5; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .04; cy.sample_clamp_indirect = 6
scene.render.resolution_x, scene.render.resolution_y = width, width * 9 // 16; scene.render.threads_mode = 'FIXED'; scene.render.threads = 6
scene.render.film_transparent = True; scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Medium High Contrast'; scene.view_settings.exposure = .55 if night else .2
scene.render.image_settings.file_format = 'PNG'; scene.render.filepath = out; print('faces', sum(len(f) for v, f in GEO.values()), flush=True); bpy.ops.render.render(write_still=True)
