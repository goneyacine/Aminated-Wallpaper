# The bay of Algiers from a terrace in the upper Casbah. Real houses, real ground heights, 1 unit = 1 metre.
import numpy as np
DEM = np.load(os.path.join(HERE, 'data', 'algiers-heights.npy')); Z = 2 ** 13; TX, TY = 4164, 3192
def ground(x, y):
    la, lo = LAT + y / 110574, LON + x / kx; u = ((lo + 180) / 360 * Z - TX) * 256; v = ((1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * Z - TY) * 256
    if not (2 < u < DEM.shape[1] - 3 and 2 < v < DEM.shape[0] - 3): return -6
    i, j, a, b = int(u), int(v), u % 1, v % 1; c = lambda q, r: float(DEM[r - 1:r + 2, q - 1:q + 2].mean())
    h = (c(i, j) * (1 - a) + c(i + 1, j) * a) * (1 - b) + (c(i, j + 1) * (1 - a) + c(i + 1, j + 1) * a) * b
    return h if h > 1.6 else -6
def facade(su, sz, share, lit):              # small windows, scattered, some lit at night
    def t(n, l, co, src):
        s = n.new('ShaderNodeSeparateXYZ'); l.new(co, s.inputs[0]); u = math_node(n, l, 'DIVIDE', math_node(n, l, 'ADD', s.outputs[0], math_node(n, l, 'MULTIPLY', s.outputs[1], .83)), su); v = math_node(n, l, 'DIVIDE', s.outputs[2], sz)
        c = n.new('ShaderNodeCombineXYZ'); l.new(math_node(n, l, 'FLOOR', u), c.inputs[0]); l.new(math_node(n, l, 'FLOOR', v), c.inputs[1]); w = n.new('ShaderNodeTexWhiteNoise'); w.noise_dimensions = '2D'; l.new(c.outputs[0], w.inputs['Vector'])
        fu, fv = math_node(n, l, 'FRACT', u), math_node(n, l, 'FRACT', v); f = math_node(n, l, 'LESS_THAN', w.outputs['Value'], share)
        for a, lo, hi in ((fu, .32, .64), (fv, .30, .72)): f = math_node(n, l, 'MULTIPLY', f, math_node(n, l, 'MULTIPLY', math_node(n, l, 'GREATER_THAN', a, lo), math_node(n, l, 'LESS_THAN', a, hi)))
        if not lit: return mixc(n, l, f, src, (.09, .13, .17))
        on = math_node(n, l, 'MULTIPLY', f, math_node(n, l, 'LESS_THAN', w.outputs['Value'], share * .42)); return mixc(n, l, on, src, (9, 5.2, 2.2))
    return t
WALLS = [('w0', (.80, .78, .73)), ('w1', (.72, .67, .58)), ('w2', (.66, .55, .42)), ('w3', (.58, .56, .53)), ('w4', (.78, .74, .66))]
for n_, c_ in WALLS: mat(n_, tuple(v * 1.12 for v in c_), .85, vary=.16, scale=.22, tex=facade(2.7, 3.0, .42, night), glow=.022 * E)
mat('tall', (.80, .78, .74), .7, vary=.06, scale=.1, tex=facade(3.0, 3.6, .86, night), glow=.026 * E); mat('roof', (.60, .53, .45), .9, vary=.25, scale=.3, glow=.01 * E); mat('tile', (.50, .20, .12), .8, vary=.25, scale=.6)
mat('white', (.84, .82, .77), .6, vary=.06, glow=.16 * E); mat('trim', (.74, .68, .56), .6, vary=.05, glow=.18 * E); mat('gold', (.95, .62, .18), .22, 1, vary=.05); mat('blue', (.10, .28, .34), .4, vary=.1, glow=.2 * E); mat('dish', (.72, .72, .70), .5, vary=.05)
mat('earth', (.42, .36, .29), .95, vary=.3, scale=.05); mat('land', (.24, .24, .16), .95, vary=.5, scale=.0016); mat('far', (.70, .67, .61), .8, vary=.1, scale=.01, tex=facade(9, 6, .5, night), glow=.30 * E); mat('quay', (.46, .44, .41), .9, vary=.2, scale=.05); mat('hull', (.34, .08, .06), .5); mat('lampg', (1, .8, .5), .5, glow=30 * E + .01, glowcol=(1, .74, .42))
def terrain(name, x0, x1, y0, y1, st, dz=0, hole=None):
    nx, ny = int((x1 - x0) / st), int((y1 - y0) / st); vs = [(x0 + i * st, y0 + j * st, ground(x0 + i * st, y0 + j * st) + dz) for j in range(ny + 1) for i in range(nx + 1)]
    fs = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx) if not hole or not (hole[0] < x0 + (i + .5) * st < hole[1] and hole[2] < y0 + (j + .5) * st < hole[3])]; add(name, vs, fs)
terrain('earth', -800, 1500, -1500, 900, 12); terrain('land', -2600, 21000, -19500, 5000, 130, -1.5, (-790, 1490, -1490, 890))
FROM, TOWARD, ZOOM = globals().get('VIEW', ((-466, -52), -15, 1250)); EYE = FROM; ez0 = ground(*EYE) + 15
def house(r, h, wall, roofbits=True):
    r = r[:-1] if r[0] == r[-1] else list(r)
    if len(r) < 3: return
    a = sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r))); r = r if a > 0 else r[::-1]; c = mid(r); d = math.dist(c, EYE)
    if d < 17: return
    z = max(ground(*c), 1.5); top = z + h
    if d < 150: top = min(top, ez0 - 3.2 - d * .035)
    n = len(r); inn = []
    for p in r: q = math.dist(p, c) or 1; k = max(.4, 1 - .38 / q * 1.3); inn.append((c[0] + (p[0] - c[0]) * k, c[1] + (p[1] - c[1]) * k))
    vs = [(*p, z - 9) for p in r] + [(*p, top) for p in r] + [(*p, top) for p in inn] + [(*p, top - .95) for p in inn]
    add(wall, vs, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]); add('white' if wall in ('w0', 'w4', 'tall') else wall, vs, [(k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i) for k in (n, 2 * n) for i in range(n)]); add('roof', vs[3 * n:], [tuple(range(n))])
    if roofbits and d < 900:
        ang = math.atan2(r[1][1] - r[0][1], r[1][0] - r[0][0]); w = math.sqrt(abs(a) / 2)
        if w > 7: block(wall, c[0] + (random.random() - .5) * w * .35, c[1] + (random.random() - .5) * w * .35, 2.6 + random.random() * 1.4, 2.4 + random.random(), top - 1, top + 1.5 + random.random(), ang)
        for _ in range(random.choice((0, 1, 1, 2)) if d < 420 else 0):
            x, y = c[0] + (random.random() - .5) * w * .55, c[1] + (random.random() - .5) * w * .55; t = math.radians(-60 + random.random() * 24); lathe('dish', x, y, [(.03, top - 1), (.03, top + .5)], 5); R0 = .5; k = 10
            ux, uy = math.cos(t), math.sin(t); add('dish', [(x + ux * .1, y + uy * .1, top + .75)] + [(x + ux * .3 - uy * R0 * math.cos(i * math.tau / k), y + uy * .3 + ux * R0 * math.cos(i * math.tau / k), top + .85 + R0 * math.sin(i * math.tau / k)) for i in range(k)], [(0, i + 1, (i + 1) % k + 1) for i in range(k)])
NAMED = {}
for e in json.load(open(os.path.join(HERE, 'data', 'algiers.json'), encoding='utf8'))['elements']:
    t = e['tags']; nm = t.get('name:fr') or t.get('name') or ''; r = [((p['lon'] - LON) * kx, (p['lat'] - LAT) * 110574) for p in e['geometry']]; c = mid(r); w = size(r)
    if t.get('man_made') in ('pier', 'breakwater', 'quay') and len(r) > 1:
        for a, b in zip(r, r[1:]):
            L = math.dist(a, b)
            if L > 1: block('quay', (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, L + 6, 13, -5, 3.4, math.atan2(b[1] - a[1], b[0] - a[0]))
    if night and 'highway' in t:                                                # street lamps, one every 30 m
        for a, b in zip(r, r[1:]):
            L = math.dist(a, b); m_ = int(L / 30 + random.random())
            for i in range(m_): u = (i + .5) / m_; x, y = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u; z = ground(x, y); (block('lampg', x, y, .45, .45, z + 5, z + 5.5) if z > 1 and math.dist((x, y), EYE) > 25 else None)
    if 'building' not in t or max(w) > 190: continue
    if 'osqu' in nm or 'Zerouali' in nm:
        NAMED[nm] = (c, w, r); continue
    lv = num(t.get('building:levels'), 0); low = c[0] < 10 or c[1] > 120; h = num(t.get('height'), 0) or lv * 3.1 or (7.5 + 5.5 * random.random() if low else 15 + 7 * random.random())
    house(r, h, random.choice(('w0', 'w0', 'w0', 'w4', 'w4', 'w1', 'w1', 'w2', 'w3')) if low else 'tall')
def square_minaret(x, y, w, h, crown=.22, a=0):                       # the square minarets of the Maghreb
    z = ground(x, y); t = z + h * (1 - crown); block('white', x, y, w, w, z - 4, t, a); block('trim', x, y, w * 1.06, w * 1.06, t - h * .10, t - h * .07, a); block('blue', x, y, w * 1.03, w * 1.03, t - h * .06, t - h * .03, a); block('trim', x, y, w * 1.12, w * 1.12, t, t + .5, a)
    for i in range(4):
        for k in (-.36, -.12, .12, .36): q = a + i * math.pi / 2; block('white', x + w * .52 * math.cos(q) - w * k * math.sin(q), y + w * .52 * math.sin(q) + w * k * math.cos(q), .5, w * .12, t + .5, t + 1.5, q)
    block('white', x, y, w * .5, w * .5, t, z + h * .93, a); dome('white', x, y, w * .27, z + h * .93, h * .05, 16); finial(x, y, z + h * .975, h * .07)
for nm, (c, w, r) in NAMED.items():
    z = ground(*c)
    if 'Ketchaoua' in nm:
        house(r, 15, 'w0', False); d = (math.cos(math.radians(-100)), math.sin(math.radians(-100))); f = (c[0] + d[0] * 17, c[1] + d[1] * 17)
        for s_ in (-1, 1):
            x, y = f[0] - d[1] * 11 * s_, f[1] + d[0] * 11 * s_; zz = ground(x, y); lathe('white', x, y, [(3.1, zz - 3), (3.1, zz + 27)], 8, math.pi / 8)
            for q in (9, 17, 25): lathe('trim', x, y, [(3.12, zz + q), (3.35, zz + q + .3), (3.35, zz + q + .9), (3.12, zz + q + 1.2)], 8, math.pi / 8)
            lathe('trim', x, y, [(3.1, zz + 27), (3.9, zz + 28.4), (3.9, zz + 29.4), (2.1, zz + 29.4)], 8, math.pi / 8); lathe('white', x, y, [(1.9, zz + 29.4), (1.9, zz + 35)], 8, math.pi / 8); dome('white', x, y, 2.0, zz + 35, 2.6, 16); finial(x, y, zz + 37.4, 2.4)
        lathe('white', *c, [(9, z + 14), (9, z + 18.5)], 8, math.pi / 8); dome('white', *c, 8.6, z + 18.5, 7.5, 28); finial(*c, z + 25.8, 3)
        for s_ in (-1, 1): x, y = c[0] + d[0] * 9 - d[1] * 12 * s_, c[1] + d[1] * 9 + d[0] * 12 * s_; dome('white', x, y, 3.4, z + 14.6, 3.4, 18)
    elif 'Nouvelle' in nm:
        house(r, 11, 'w0', False); lathe('white', *c, [(6.4, z + 10), (6.4, z + 14)], 16); dome('white', *c, 6.2, z + 14, 10, 28, .9); finial(*c, z + 23.8, 2.6)
        for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)): lathe('white', c[0] + 11 * sx, c[1] + 11 * sy, [(3.2, z + 10), (3.2, z + 12)], 12); dome('white', c[0] + 11 * sx, c[1] + 11 * sy, 3.1, z + 12, 3.4, 18)
        square_minaret(c[0] - 14, c[1] + 22, 5.6, 27)
    elif 'Grande' in nm:
        x0, x1, y0, y1 = min(p[0] for p in r), max(p[0] for p in r), min(p[1] for p in r), max(p[1] for p in r); house(r, 7, 'w0', False); n = 11; st = (x1 - x0 - 10) / n
        for i in range(n): x = x0 + 5 + st * (i + .5); add('tile', [(x - st / 2, y0 + 5, z + 6.4), (x, y0 + 5, z + 9.6), (x + st / 2, y0 + 5, z + 6.4), (x - st / 2, y1 - 16, z + 6.4), (x, y1 - 16, z + 9.6), (x + st / 2, y1 - 16, z + 6.4)], [(0, 1, 4, 3), (1, 2, 5, 4), (0, 2, 1), (3, 4, 5)])
        square_minaret(x0 + 6, y1 - 6, 6, 17)
    else:
        h = 8 if w[0] < 28 else 10; house(r, h, 'w0', False)
        if math.dist(c, EYE) > 60: dome('white', *c, min(w) * .22, z + h - .6, min(w) * .2, 20); finial(*c, z + h + min(w) * .19, 1.6); square_minaret(c[0] + w[0] * .3, c[1] - w[1] * .25, 3.6, 19)
# The city around the bay, the port and the Great Mosque of Algiers with its 265 m minaret
n = 0
while n < 8500:
    a, d = math.radians(random.uniform(-62, 24)), 900 + 15000 * random.random() ** 1.7; x, y = EYE[0] + d * math.cos(a), EYE[1] + d * math.sin(a)
    if -790 < x < 420 and -900 < y < 890: continue
    h = ground(x, y)
    if h < (9 if x < 3200 and y > -2600 else 2) or random.random() > (1 if d < 9000 else .5) or h > 230: n += .02; continue
    w = 12 + 20 * random.random(); block('far', x, y, w, 12 + 9 * random.random(), h - 6, h + 9 + 26 * random.random() ** 2, random.random() * 3); n += 1
    if night and random.random() < .5: block('lampg', x + 12, y - 9, .8 + d * .00016, .8 + d * .00016, h + 5, h + 5.8 + d * .00016)
gx, gy = (3.1381 - LON) * kx, (36.7361 - LAT) * 110574; gz = 4; t = math.radians(14)
block('white', gx, gy, 27, 27, 0, gz + 215, t); block('far', gx, gy, 24, 24, gz + 215, gz + 252, t); block('white', gx, gy, 27.4, 27.4, gz + 236, gz + 240, t); block('trim', gx, gy, 20, 20, gz + 252, gz + 265, t); hx, hy = gx - 190, gy - 60; block('white', hx, hy, 145, 145, 0, gz + 22, t); block('white', hx, hy, 74, 74, gz + 22, gz + 45, t); dome('trim', hx, hy, 25, gz + 45, 25, 28)
for x, y, L, a in ((820, -640, 130, .5), (1250, -330, 170, 1.9), (2600, -900, 190, 2.6), (3900, 500, 160, .2), (6200, -1500, 210, 2.9)):
    c_, s_ = math.cos(a), math.sin(a); B = L * .15; q = lambda u, v: (x + u * c_ - v * s_, y + u * s_ + v * c_); prism('hull', [q(-L / 2, -B / 2), q(L * .36, -B / 2), q(L / 2, 0), q(L * .36, B / 2), q(-L / 2, B / 2)], -2, 9); block('white', *q(-L * .36, 0), L * .14, B * .8, 9, 27, a)
    for k in range(5): block(('blue', 'tile', 'trim', 'hull', 'w3')[k], *q(-L * .18 + k * L * .11, 0), L * .09, B * .8, 9, 13 + 5 * random.random(), a)
def sea():
    m = bpy.data.materials.new('sea'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']; b.inputs['Base Color'].default_value = (.012, .060, .085, 1); b.inputs['Roughness'].default_value = .16
    c = n.new('ShaderNodeTexCoord').outputs['Object']; w = n.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = .05; w.inputs['Detail'].default_value = 8; l.new(c, w.inputs['Vector']); u = n.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .55; u.inputs['Distance'].default_value = 1.6; l.new(w.outputs['Fac'], u.inputs['Height']); l.new(u.outputs[0], b.inputs['Normal'])
    MATS['sea'] = m; GEO['sea'] = ([], []); add('sea', [(-9000, -40000, 0), (60000, -40000, 0), (60000, 50000, 0), (-9000, 50000, 0)], [(0, 1, 2, 3)])
sea()
C, target, f, hz = (*EYE, ez0), (EYE[0] + math.cos(math.radians(TOWARD)) * 100, EYE[1] + math.sin(math.radians(TOWARD)) * 100), ZOOM, 205
if night: LIGHTS = lambda look: [light('AREA', 4.5e4, (1, .66, .36), (-150, -40, 260), size_=520), light('AREA', 3.6e4, (1, .85, .62), (60, 30, 130), size_=120)]; BG = (.013, .021, .050)
else: SUN = (30, 74); SKY = .105
HAZE = (14000, (.62, .72, .82) if not night else (.012, .018, .04))
