# Al-Aqsa, the whole Haram, from the hotel on the Mount of Olives. Outlines, terraces, arcades and groves from the map, real ground heights.
# Heights: Dome of the Rock 34 m, Qibli mosque 20 m and 35 m with its dome (map); minarets 38.5 and 35 m (Wikipedia), 28.5 and 23 m.
import numpy as np
exec(open(os.path.join(HERE, 'ornate.py'), encoding='utf8').read())
exec(open(os.path.join(HERE, 'nature.py'), encoding='utf8').read())
_a = open(os.path.join(HERE, 'algiers.py'), encoding='utf8').read(); _i = _a.index('def facade('); _j = _i + 1 + next(k for k, c in enumerate(_a[_i + 1:]) if c == '\n' and _a[_i + 2 + k] not in ' \n'); exec(_a[_i:_j])
_p = open(os.path.join(HERE, 'place.py'), encoding='utf8').read(); _i = _p.index('def windows('); _w = _p[_i:_p.index('def galleries(')]
for _a, _b in (('def windows', 'def old_windows'), ("inside_(fu, .20, .80), inside_(fv, .20, .84)", "inside_(fu, .34, .66), inside_(fv, .26, .70)"), ("w.outputs['Value'], .30)", "w.outputs['Value'], .15)"), ('(1.5, .72, .28), (1.25, 1.0, .72)', '(1.5, .66, .22), (1.3, .92, .56)'), ('.default_value = .055', '.default_value = .105')):
    assert _w.count(_a) == 1, _a; _w = _w.replace(_a, _b)
exec(_w)                          # the small, few windows of the old houses at night
LEVEL, UP = 738.0, 4.2            # the esplanade above the sea, and the platform of the Rock above it
DEM = np.load(os.path.join(HERE, 'data', 'aqsa-heights.npy')); Z14 = 2 ** 14; TX, TY = 9793, 6664
def height(x, y):
    la, lo = LAT + y / 110574, LON + x / kx; u = min(max(((lo + 180) / 360 * Z14 - TX) * 256, 2), DEM.shape[1] - 4); v = min(max(((1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * Z14 - TY) * 256, 2), DEM.shape[0] - 4)
    i, j, a, b = int(u), int(v), u % 1, v % 1; c = lambda q, r: float(DEM[r - 1:r + 2, q - 1:q + 2].mean())
    return (c(i, j) * (1 - a) + c(i + 1, j) * a) * (1 - b) + (c(i, j + 1) * (1 - a) + c(i + 1, j + 1) * a) * b - LEVEL
HARAM, ROCK = way(984067684)[:-1], way(137725307)[:-1]; hc = mid(HARAM + HARAM[:1])
grown = [(hc[0] + (x - hc[0]) * .965, hc[1] + (y - hc[1]) * .975) for x, y in HARAM]
def ground(x, y):
    if inside_(grown, x, y): return -7.0
    h = height(x, y); return h - (3.0 if x < -100 else 0)

# ---- stone, tiles, lead and gold
lamps_of_night(); lattice_mat((.30, .26, .20)); FL = E
def ashlar(high, long_, dark, deep=.5):      # courses of cut stone, every second row shifted, each block a little different
    def t(n, l, co, src):
        g = n.new('ShaderNodeSeparateXYZ'); l.new(co, g.inputs[0]); v = math_node(n, l, 'DIVIDE', g.outputs[2], high); row = math_node(n, l, 'FLOOR', v); u = math_node(n, l, 'ADD', math_node(n, l, 'DIVIDE', math_node(n, l, 'ADD', g.outputs[0], g.outputs[1]), long_), math_node(n, l, 'MULTIPLY', row, .37))
        line_ = math_node(n, l, 'MAXIMUM', math_node(n, l, 'LESS_THAN', math_node(n, l, 'FRACT', v), .13), math_node(n, l, 'LESS_THAN', math_node(n, l, 'FRACT', u), .055)); c = n.new('ShaderNodeCombineXYZ'); l.new(math_node(n, l, 'FLOOR', u), c.inputs[0]); l.new(row, c.inputs[1]); w = n.new('ShaderNodeTexWhiteNoise'); w.noise_dimensions = '2D'; l.new(c.outputs[0], w.inputs['Vector'])
        x = n.new('ShaderNodeVectorMath'); x.operation = 'SCALE'; l.new(src, x.inputs[0]); l.new(math_node(n, l, 'ADD', .72, math_node(n, l, 'MULTIPLY', w.outputs['Value'], .46)), x.inputs['Scale']); return mixc(n, l, math_node(n, l, 'MULTIPLY', line_, deep), x.outputs[0], dark)
    return t
photo_stone('oldstone', 'marble_01', 9, (1.0, .85, .64), 1.15, .30, (.6, .9), .5, glow=.10 * FL, dirt=.16, over=ashlar(1.0, 2.2, (.20, .155, .10))); photo_stone('court', 'granite_tile', 5, (.95, .86, .70), 2.35, .35, (.5, .8), .3, glow=.05 * FL, over=floor_stars(7, (.42, .36, .27), .016, .35), dirt=.25)
photo_stone('platform', 'granite_tile', 4, (.96, .91, .80), 2.75, .25, (.45, .75), .25, glow=.09 * FL, over=floor_stars(5, (.50, .44, .35), .016, .3), dirt=.18); photo_stone('trim', 'marble_01', 7, (1.0, .93, .80), 1.45, .20, (.4, .7), .25, glow=.16 * FL)
photo_stone('marble_vein', 'marble_01', 3.2, (.95, .93, .90), 1.25, .55, (.2, .45), .15, glow=.20 * FL); photo_stone('marble_dark', 'granite_tile_03', 1.6, (.74, .70, .72), .95, .5, (.2, .45), .2, glow=.16 * FL); photo_stone('lead', 'granite_tile', 2.6, (.80, .86, .94), 2.0, .4, (.35, .6), .3, glow=.05 * FL)
def tiles(base, second, third, size):      # glazed tiles: small stars and flowers that melt into one colour from afar
    def t(n, l, co, src):
        g = n.new('ShaderNodeSeparateXYZ'); l.new(co, g.inputs[0]); c = n.new('ShaderNodeCombineXYZ'); l.new(math_node(n, l, 'ADD', g.outputs[0], g.outputs[1]), c.inputs[0]); l.new(g.outputs[2], c.inputs[1])
        v = n.new('ShaderNodeTexVoronoi'); v.voronoi_dimensions = '2D'; v.inputs['Scale'].default_value = 1 / size; v.inputs['Randomness'].default_value = .15; l.new(c.outputs[0], v.inputs['Vector'])
        a = mixc(n, l, math_node(n, l, 'LESS_THAN', v.outputs['Distance'], .30), src, second); return mixc(n, l, math_node(n, l, 'LESS_THAN', v.outputs['Distance'], .13), a, third)
    return t
mat('tile_blue', (.018, .085, .235), .22, vary=.18, scale=.5, tex=tiles(None, (.030, .215, .270), (.62, .55, .30), .62), glow=.17 * FL); mat('tile_teal', (.022, .185, .215), .22, vary=.15, scale=.5, tex=tiles(None, (.55, .56, .50), (.030, .085, .25), .50), glow=.17 * FL)
mat('tile_white', (.58, .60, .56), .25, vary=.08, glow=.13 * FL); mat('tile_band', (.012, .050, .175), .25, vary=.10, tex=tiles(None, (.62, .62, .55), (.62, .62, .55), .36), glow=.17 * FL)      # the real band is Quran: here only a quiet pattern
mat('gold', (.95, .525, .125), .24, 1, vary=.07, scale=.8, glow=.10 * FL, glowcol=(1, .48, .12)); mat('gold_rib', (.78, .405, .095), .30, 1, vary=.05, glow=.10 * FL, glowcol=(1, .55, .15)); mat('inner', (.62, .42, .24), .85, glow=.9 * FL + .02, vary=.1, tex=galleries(7.0)); mat('dark', (.050, .042, .034), .9, vary=0, glow=.05 * FL)
mat('dome_grey', (.27, .285, .295), .58, .12, vary=.14, scale=.5, glow=.10 * FL); mat('dome_white', (.62, .57, .48), .8, vary=.12, glow=.07 * FL)
for i, c in enumerate(((.60, .50, .37), (.52, .42, .30), (.66, .57, .44), (.57, .48, .38))): mat(f'house{i}', c, .85, vary=.16, scale=.10, tex=old_windows(True) if night else facade(3.1, 3.3, .46, False), glow=.85 * FL)
mat('roof', (.60, .53, .42), .9, vary=.20, scale=.12); mat('tileroof', (.36, .165, .095), .85, vary=.2, scale=.4); mat('tower', (.60, .53, .43), .75, vary=.08, scale=.05, tex=windows(night), glow=.60 * FL); mat('leaf_olive', (.082, .098, .052), .75, vary=.35, scale=.8); mat('leaf_cypress', (.026, .050, .022), .85, vary=.3, scale=.8); mat('leaf_pine', (.040, .072, .030), .8, vary=.35, scale=.8); mat('bark', (.12, .085, .055), .95, vary=.3)
slope_mix('earth', (.185, .185, .080), (.42, .35, .24), vary=.55, scale=.035, lo=.80, hi=.96, bump=.5, bumpscale=.5)

EYE = (772, -207); C, target, f, hz = (*EYE, height(*EYE) + 13.5), (-20, -116), 853.33 / .258, 185; look_ = math.degrees(math.atan2(target[0] - EYE[0], target[1] - EYE[1]))
land('earth', ground, EYE, near=6, far=5600, wide=26, rays=420, rings=330, heading=look_)

# ---- the Haram: retaining walls, the city wall on two sides, the platform of the Rock
prism('oldstone', HARAM, -46, -.02, 'court'); prism('trim', ROCK, 0, UP - .02, 'platform')
def wall_line(a, b, z0, z1, wide=1.6, stone='oldstone', battlement=True):
    L = math.dist(a, b); block(stone, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, L, wide, z0, z1, math.atan2(b[1] - a[1], b[0] - a[0]))
    if battlement: crenels(stone, a, b, z1, 2.3, 1.5)
NE, SE, SW = (153.2, 248.5), (204.0, -212.1), (-73.3, -259.3); wall_line(NE, SE, -.1, 3.6); wall_line(SE, SW, -.1, 3.2)
for i in range(46):         # buttresses and courses give the long wall its rhythm
    t = (i + .5) / 46; x, y = NE[0] + (SE[0] - NE[0]) * t, NE[1] + (SE[1] - NE[1]) * t
    if i % 6 == 2 and abs(y - 106) > 22: block('oldstone', x + 1.2, y, 3.2, 9.5, -40, 2.2, math.atan2(SE[1] - NE[1], SE[0] - NE[0]) + math.pi / 2)
gg = way(291836693)[:-1]; prism('oldstone', gg, -14, 7.2, 'roof'); gx, gy = mid(gg + gg[:1])      # Bab ar-Rahma, closed since long ago
for s in (-1, 1):
    A = arch_curve(3.1, 3.8, 14); y0 = gy - .6 + s * 4.3; add('trim', [(173.9, y0 + u * 1.16, -3.6 + v * 1.1) for u, v in A] + [(173.9, y0 + 3.6, -11), (173.9, y0 - 3.6, -11)], [tuple(range(len(A) + 2))]); add('dark', [(174.1, y0 + u, -3.8 + v) for u, v in A] + [(174.1, y0 + 3.1, -11), (174.1, y0 - 3.1, -11)], [tuple(range(len(A) + 2))])
    lathe('trim', gx - 3, gy + s * 4.2, [(3.4, 7.2), (3.4, 8.6), (3.6, 8.8)], 16); dome('dome_white', gx - 3, gy + s * 4.2, 3.4, 8.8, 2.8, 20)

# ---- the Dome of the Rock
OCT = way(4709536)[:-1]; cx, cy = mid(OCT + OCT[:1]); Ro = sum(math.dist(p, (cx, cy)) for p in OCT) / 8; a0 = math.atan2(OCT[0][1] - cy, OCT[0][0] - cx)
ring = lambda r: [(cx + r * math.cos(a0 + i * math.pi / 4), cy + r * math.sin(a0 + i * math.pi / 4)) for i in range(8)]
prism('trim', ring(Ro + 1.6), UP, UP + .35); prism('marble_vein', ring(Ro), UP + .3, UP + 5.7); prism('trim', ring(Ro + .18), UP + 5.5, UP + 5.95); prism('tile_blue', ring(Ro - .02), UP + 5.9, UP + 11.9, 'lead'); prism('tile_band', ring(Ro + .10), UP + 10.3, UP + 11.35); prism('tile_white', ring(Ro + .16), UP + 10.16, UP + 10.32); prism('tile_white', ring(Ro + .16), UP + 11.34, UP + 11.5); prism('trim', ring(Ro + .12), UP + 11.8, UP + 12.1, 'lead')
for i in range(8):
    p, q = ring(Ro)[i], ring(Ro)[(i + 1) % 8]; L = math.dist(p, q); ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L; nx, ny = uy, -ux; w = L / 7; at = lambda u, z, o: (p[0] + ux * u + nx * o, p[1] + uy * u + ny * o, UP + z)
    quad = lambda m, u0, u1, z0, z1, o: add(m, [at(u0, z0, o), at(u1, z0, o), at(u1, z1, o), at(u0, z1, o)], [(0, 1, 2, 3)])
    for k in range(7):
        c = (k + .5) * w; quad('marble_dark', c - w * .36, c + w * .36, .8, 2.3, .05); quad('marble_dark', c - w * .30, c + w * .30, 2.7, 5.1, .05); quad('marble_vein', c - w * .17, c + w * .17, 2.95, 4.85, .08)
        A = arch_curve(w * .37, w * .46, 12)
        for m, g, o in (('tile_white', 1.13, .06), ('tile_teal', 1.0, .10), ('lattice' if 0 < k < 6 else 'tile_blue', .72, .15)): add(m, [at(c + u * g, 8.35 + v * g, o) for u, v in A] + [at(c + w * .37 * g, 6.25 + (1 - g) * 1.4, o), at(c - w * .37 * g, 6.25 + (1 - g) * 1.4, o)], [tuple(range(len(A) + 2))])
        for e in (0, 1): block('tile_white', *at(k * w + e * w, 0, .06)[:2], .30, .16, UP + 5.95, UP + 10.2, math.atan2(uy, ux))
    if i % 2 == (0 if abs(math.cos(a0 + math.pi / 8)) > .92 or abs(math.sin(a0 + math.pi / 8)) > .92 else 1):      # the four gates look to the four sides
        c = L / 2; m = lambda u, o: at(u, 0, o)[:2]; ang = math.atan2(uy, ux)
        for s in (-1, 1): lathe('marble_vein', *m(c + s * 3.4, 2.6), [(.34, UP), (.30, UP + 4.1), (.45, UP + 4.5)], 12); block('trim', *m(c + s * 3.4, 1.4), .7, 2.8, UP + 4.4, UP + 5.4, ang)
        B = [(4.3 * math.cos(t), 2.6 * math.sin(t)) for t in [j * math.pi / 14 for j in range(15)]]; add('lead', [at(c + u, 5.4 + v, o) for o in (0, 3.0) for u, v in B], [(j, j + 1, 16 + j, 15 + j) for j in range(14)]); add('tile_teal', [at(c + u, 5.4 + v, 3.0) for u, v in B], [tuple(range(15))]); quad('dark', c - 1.5, c + 1.5, .3, 4.4, .12)
lathe('lead', cx, cy, [(Ro - 1.1, UP + 11.5), (11.6, UP + 15.0), (11.2, UP + 15.0)], 48, a0); lathe('tile_blue', cx, cy, [(10.9, UP + 14.6), (10.9, UP + 20.0)], 96); lathe('tile_band', cx, cy, [(11.0, UP + 18.75), (11.0, UP + 19.7)], 96); lathe('tile_white', cx, cy, [(11.05, UP + 18.6), (11.05, UP + 18.75)], 96); lathe('gold_rib', cx, cy, [(11.0, UP + 19.7), (11.45, UP + 19.95), (11.45, UP + 20.25), (10.9, UP + 20.4)], 96)
for i in range(20):
    a = a0 + i * math.tau / 20; q = lambda u, z, o: (cx + (10.9 + o) * math.cos(a + u / 10.9), cy + (10.9 + o) * math.sin(a + u / 10.9), UP + z); A = arch_curve(.98, 1.2, 10)
    if i % 5: [add(m, [q(u * g, 17.0 + v * g, o) for u, v in A] + [q(.98 * g, 15.35, o), q(-.98 * g, 15.35, o)], [tuple(range(len(A) + 2))]) for m, g, o in (('tile_white', 1.2, .05), ('lattice', .92, .11))]
    else: x, y = cx + 11.2 * math.cos(a), cy + 11.2 * math.sin(a); block('tile_teal', x, y, 1.3, 2.4, UP + 14.6, UP + 18.6, a)
prof = lambda t: (11.05 * (max(0, math.cos(t)) ** .80) * (1 + .035 * math.sin(2.6 * t)), UP + 20.4 + 13.3 * math.sin(t) ** 1.02 if t > 0 else UP + 20.4)
lathe('gold', cx, cy, [prof(i * math.pi / 2 / 30) for i in range(31)], 112); finial(cx, cy, UP + 33.6, 4.6)
for i in range(32):
    a = i * math.tau / 32; e = .010; r_ = [prof(j * 1.50 / 18) for j in range(19)]; add('gold_rib', [(cx + k * r * math.cos(a + d), cy + k * r * math.sin(a + d), z) for r, z in r_ for d, k in ((-e, 1.0), (0, 1.010), (e, 1.0))], [(3 * j + u, 3 * j + u + 1, 3 * j + u + 4, 3 * j + u + 3) for j in range(18) for u in (0, 1)])

# ---- the Dome of the Chain and the small domes around
def small_dome(x, y, r, z, walls, m='dome_grey', open_=0):
    if open_:
        for i in range(open_): a = i * math.tau / open_; lathe('marble_vein', x + r * math.cos(a), y + r * math.sin(a), [(.26, z), (.22, z + walls - 1.6), (.34, z + walls - 1.3)], 8)
        for i in range(open_):
            a, b = i * math.tau / open_, (i + 1) * math.tau / open_; A = arch_curve(1, 1.0, 8); P = lambda t: ((x + r * math.cos(a) * (1 - t) + r * math.cos(b) * t), (y + r * math.sin(a) * (1 - t) + r * math.sin(b) * t)); vs = [(*P(.5 + u * .44), z + walls - 1.4 + v * .9) for u, v in A]; add('tile_teal', vs + [(*P(.5 + u * .5), z + walls) for u, v in A], [(j, j + 1, len(A) + j + 1, len(A) + j) for j in range(len(A) - 1)])
    else: lathe('oldstone', x, y, [(r, z), (r, z + walls)], 8, math.pi / 8); [add('dark', [(x + (r * .926 + .05) * math.cos(a) - u * math.sin(a), y + (r * .926 + .05) * math.sin(a) + u * math.cos(a), z + walls * .48 + v) for u, v in arch_curve(r * .20, r * .24, 8)] + [(x + (r * .926 + .05) * math.cos(a) - s * r * .20 * math.sin(a), y + (r * .926 + .05) * math.sin(a) + s * r * .20 * math.cos(a), z + .1) for s in (1, -1)], [tuple(range(11))]) for a in [i * math.pi / 2 + math.pi / 4 for i in range(4)]]
    lathe('trim', x, y, [(r * 1.05, z + walls), (r * 1.05, z + walls + .3), (r * .80, z + walls + .35), (r * .80, z + walls + 1.3)], 24); dome(m, x, y, r * .80, z + walls + 1.3, r * .74, 24, .92); finial(x, y, z + walls + 1.25 + r * .74, 1.3)
sx, sy = mid(way(45099263)); [lathe('marble_vein', sx + 6.6 * math.cos(i * math.tau / 11), sy + 6.6 * math.sin(i * math.tau / 11), [(.26, UP), (.22, UP + 3.4), (.36, UP + 3.8)], 8) for i in range(11)]; lathe('tile_teal', sx, sy, [(6.9, UP + 4.0), (6.9, UP + 5.3)], 11); lathe('lead', sx, sy, [(7.2, UP + 5.3), (4.0, UP + 6.4)], 11); small_dome(sx, sy, 4.0, UP + 3.2, 3.4, 'dome_grey')
for i, r, h, z in ((137729566, 4.4, 5.2, UP), (291836680, 3.2, 4.8, UP), (291836713, 4.6, 5.6, UP), (291836678, 4.2, 5.0, 0), (291836679, 4.0, 4.8, 0), (291836718, 4.4, 5.2, 0), (291836719, 2.6, 4.2, 0), (291836681, 3.0, 4.6, 0), (291836733, 3.4, 7.5, 0)):
    try: small_dome(*mid(way(i)), r, z, h, 'dome_white' if i in (291836713, 291836718) else 'dome_grey')
    except StopIteration: pass

# ---- the arcades at the top of the stairs
def open_arches(a, b, z, h, n, thick=1.1):
    L = math.dist(a, b); ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L; w = L / n; at = lambda u, zz, o: (a[0] + ux * u + uy * o, a[1] + uy * u - ux * o, z + zz)
    for i in range(n):
        c, half = (i + .5) * w, w * .40; A = arch_curve(half, half * 1.05, 14); s = h * .50; m = len(A)
        for o in (-thick / 2, thick / 2): add('oldstone', [at(c + u, s + v, o) for u, v in A] + [at(c + u / half * w / 2, h, o) for u, v in A], [(j, j + 1, m + j + 1, m + j) for j in range(m - 1)])
        add('trim', [at(c + u, s + v, o) for o in (-thick / 2, thick / 2) for u, v in A], [(j, j + 1, m + j + 1, m + j) for j in range(m - 1)])
    for i in range(n + 1): u = i * w; block('oldstone' if i in (0, n) else 'marble_vein', *at(u, 0, 0)[:2], 1.5 if i in (0, n) else .62, thick, z, z + h * .53, math.atan2(uy, ux))
    block('trim', *at(L / 2, 0, 0)[:2], L + 1.6, thick + .5, z + h, z + h + .45, math.atan2(uy, ux))
for i in (291841778, 748953239, 748953246, 748953248, 748953252, 748953254, 748953257, 748953265):
    try: q = way(i)[:-1]
    except StopIteration: continue
    m = mid(q + q[:1]); far_ = max(((p, r) for p in q for r in q), key=lambda e: math.dist(*e)); d = math.dist(*far_); ex, ey = (far_[1][0] - far_[0][0]) / d, (far_[1][1] - far_[0][1]) / d; d = max(9.5, d - 1); a, b = (m[0] - ex * d / 2, m[1] - ey * d / 2), (m[0] + ex * d / 2, m[1] + ey * d / 2); open_arches(a, b, UP, 6.4, 4 if d > 12 else 3)
    ox, oy = (ey, -ex) if (ey * (m[0] - cx) - ex * (m[1] - cy)) > 0 else (-ey, ex)      # steps down, away from the Rock
    for s in range(14): block('trim', m[0] + ox * (1.6 + s * .62), m[1] + oy * (1.6 + s * .62), d + 4, .64, 0, UP - s * .30, math.atan2(ey, ex))

# ---- the Qibli mosque: a long hall with seven aisles, the grey dome in front of the mihrab
o_, eu, nu = (13.95, -160.75), (.9859, .1676), (-.1676, .9859); Q = lambda u, v: (o_[0] + eu[0] * u + nu[0] * v, o_[1] + eu[1] * u + nu[1] * v); qa = math.atan2(eu[1], eu[0])
hall = lambda m, u0, u1, v0, v1, z0, z1, top=None: prism(m, [Q(u0, v0), Q(u1, v0), Q(u1, v1), Q(u0, v1)], z0, z1, top)
def gable(m, u0, u1, v0, v1, z0, z1, over=.5):       # a lead roof along the hall
    c = (u0 + u1) / 2; add('lead', [(*Q(u, v), z) for v in (v0, v1) for u, z in ((u0 - over, z0), (c, z1), (u1 + over, z0))], [(0, 1, 4, 3), (1, 2, 5, 4)]); [add(m, [(*Q(u0, v), z0), (*Q(u1, v), z0), (*Q(c, v), z1)], [(0, 1, 2)]) for v in (v0, v1)]
prism('oldstone', way(280309331), -.1, 7.6, 'roof'); hall('oldstone', -27.8, 27.8, -82, 0, 0, 10.2, 'roof')
for u0, u1, z0, z1 in ((-27.4, -20.8, 10.2, 11.6), (-20.4, -13.9, 10.2, 11.8), (13.9, 20.4, 10.2, 11.8), (20.8, 27.4, 10.2, 11.6)): gable('oldstone', u0, u1, -56, -2, z0, z1)
for s in (-1, 1): hall('oldstone', *sorted((s * 6.4, s * 13.4)), -58, 0, 10, 11.4); gable('oldstone', *sorted((s * 6.4, s * 13.4)), -58, 0, 11.4, 13.4)
hall('oldstone', -6.2, 6.2, -58, .3, 10, 17.0); gable('oldstone', -6.2, 6.2, -58, .3, 17.0, 20.4); hall('oldstone', -27.8, 27.8, -82, -57, 9, 11.6, 'lead'); hall('oldstone', -8.6, 8.6, -78, -60.5, 11, 16.8, 'lead')
for s in (-1, 1):
    for i in range(12): x, y = Q(s * 6.26, -5 - i * 4.5); add('lattice', [(*Q(s * 6.3, -5 - i * 4.5 + u), 14.2 + v) for u, v in arch_curve(.9, 1.1, 8)] + [(*Q(s * 6.3, -5 - i * 4.5 + u), 12.6) for u in (.9, -.9)], [tuple(range(11))])
    for i in range(15): add('lattice', [(*Q(s * 27.9, -4 - i * 5.3 + u), 6.6 + v) for u, v in arch_curve(1.0, 1.2, 8)] + [(*Q(s * 27.9, -4 - i * 5.3 + u), 3.6) for u in (1.0, -1.0)], [tuple(range(11))]); block('oldstone', *Q(s * 28.2, -1.4 - i * 5.3), 1.2, 1.5, 0, 9.6, qa)
A_, B_ = Q(-27.8, 6.6), Q(27.8, 6.6); hall('oldstone', -27.8, 27.8, .2, 6.4, 8.6, 10.8, 'roof'); arcade('oldstone', 'inner', B_, A_, 0, 9.4, 7.94, 6.2, .22, .50); crenels('trim', A_, B_, 9.6 + 1.2, 1.7, 1.2); hall('oldstone', -4.8, 4.8, 6.0, 7.2, 9, 13.4)
dx, dy = mid(way(291844838)); lathe('oldstone', dx, dy, [(8.0, 16.6), (8.0, 18.2), (7.5, 18.4), (7.5, 23.0), (7.9, 23.2), (7.9, 23.6)], 48)
for i in range(16): a = i * math.tau / 16; q = lambda u, z: (dx + 7.58 * math.cos(a + u / 7.5), dy + 7.58 * math.sin(a + u / 7.5), z); add('lattice', [q(u, 21.0 + v) for u, v in arch_curve(.72, .95, 8)] + [q(.72, 19.2), q(-.72, 19.2)], [tuple(range(11))])
lathe('dome_grey', dx, dy, [(7.75 * max(0, math.cos(t)) ** .84 * (1 + .03 * math.sin(2.6 * t)), 23.6 + 8.9 * math.sin(t)) for t in [i * math.pi / 2 / 24 for i in range(25)]], 72); finial(dx, dy, 32.4, 3.4)

# ---- the minarets
def tower_minaret(x, y, h, w, z=0, round_=False):
    k = h / 38.5; b = w / 2; r2 = math.sqrt(2); a = math.radians(9.6) * -1 + math.pi / 4
    if round_: lathe('oldstone', x, y, [(b * r2, z), (b * r2, z + .30 * h)], 4, a); lathe('oldstone', x, y, [(b * .92, z + .30 * h), (b * .84, z + .70 * h)], 32)
    else: lathe('oldstone', x, y, [(b * r2, z), (b * r2, z + .70 * h)], 4, a); [lathe('trim', x, y, [(b * r2 * 1.04, z + q * h), (b * r2 * 1.04, z + (q + .012) * h)], 4, a) for q in (.18, .34, .50, .62)]
    if not round_:
        for q in (.40, .54):
            for s in range(4): t = a + math.pi / 4 + s * math.pi / 2; add('dark', [(x + (b + .06) * math.cos(t) - u * math.sin(t), y + (b + .06) * math.sin(t) + u * math.cos(t), z + q * h + v) for u, v in arch_curve(b * .34, b * .42, 8)] + [(x + (b + .06) * math.cos(t) - s_ * b * .34 * math.sin(t), y + (b + .06) * math.sin(t) + s_ * b * .34 * math.cos(t), z + (q - .045) * h) for s_ in (1, -1)], [tuple(range(11))])
    lathe('trim', x, y, [(b * 1.1, z + .69 * h), (b * 1.75, z + .72 * h), (b * 1.75, z + .755 * h), (b * 1.62, z + .755 * h), (b * 1.62, z + .725 * h), (b * .7, z + .725 * h)], 24); lathe('oldstone', x, y, [(b * .72, z + .72 * h), (b * .68, z + .86 * h)], 8); lathe('lamp_soft', x, y, [(b * 1.5, z + .757 * h), (b * 1.5, z + .765 * h)], 24)
    lathe('trim', x, y, [(b * .7, z + .86 * h), (b * 1.0, z + .875 * h), (b * .66, z + .89 * h)], 16); dome('dome_grey', x, y, b * .64, z + .885 * h, .075 * h, 20, .8); finial(x, y, z + .955 * h, .07 * h)
for x, y, h, w, r in ((-150, 230, 38.5, 5.2, False), (-104, -68, 35, 4.9, False), (-57, -234, 23, 4.2, False), (113, 243, 28.5, 5.0, True)): tower_minaret(x, y, h, w, 0, r)

# ---- halls and porticoes around the esplanade, the museum, small houses inside
SKIP = {4709536, 45099263, 137729566, 280309331, 291836678, 291836679, 291836680, 291836681, 291836713, 291836718, 291836719, 291836733, 291836693, 291836699, 291844838, 749005397, 291841778, 748953239, 748953246, 748953248, 748953252, 748953254, 748953257, 748953265, 984067684, 137725307, 1}
def portico(q, h=6.6):
    q = q[:-1]; s = sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q))); q = q if s > 0 else q[::-1]; prism('oldstone', q, 0, h, 'roof'); m = max(range(len(q)), key=lambda i: math.dist(q[i], q[(i + 1) % len(q)]) * (1 if ((q[(i + 1) % len(q)][1] - q[i][1]) * (hc[0] - q[i][0]) - (q[(i + 1) % len(q)][0] - q[i][0]) * (hc[1] - q[i][1])) > 0 else .01)); a, b = q[m], q[(m + 1) % len(q)]
    L = math.dist(a, b); nx, ny = (b[1] - a[1]) / L, -(b[0] - a[0]) / L
    if L > 9: arcade('oldstone', 'inner', (a[0] + nx * .25, a[1] + ny * .25), (b[0] + nx * .25, b[1] + ny * .25), 0, h - .7, 4.8, 3.6, .24, .52)
city_, roofs_ = 0, []
for n, t, r in MAP:
    if n in SKIP or 'building' not in t or len(r) < 4: continue
    c = mid(r); s = size(r)
    if inside_(HARAM, *c):
        if t['building'] == 'wall' and max(s) > 20: portico(r)
        else: prism('oldstone', r, 0, 11 if n == 291836691 else 5.4, 'roof')
        continue
    if c[0] > 120 and math.dist(c, EYE) < 210: continue                       # the hotel itself
    if t['building'] == 'wall' or -260 > c[1] > -340 and -80 < c[0] < 215 and min(s) < 14: continue      # ruins at the southern foot are not houses
    z = ground(*c); h = num(t.get('height'), num(t.get('building:levels'), 0) * 3.3) or 5.5 + 6.5 * random.random() ** 1.3; h = min(h, 34)
    prism(f'house{city_ % 4}', r, z - 9, z + h + 2, 'tileroof' if city_ % 13 == 0 else 'roof'); city_ += 1; roofs_.append((*c, z + h + 2, min(s)))
for x, y, z, s in roofs_:
    if s > 7 and -900 < x < -165 and random.random() < .24: q = min(3.4, s * .30); lathe('dome_white', x, y, [(q, z - .2), (q, z + .5)], 16); dome('dome_white', x, y, q, z + .5, q * .62, 16)
    elif s > 6 and random.random() < .40: block('roof', x + random.uniform(-2, 2), y + random.uniform(-2, 2), 3, 2.6, z, z + 2.3, random.random())
for i in range(1500):       # the new city on the hills behind
    a = math.radians(look_ + random.uniform(-19, 19)); d = 2050 + 3300 * random.random() ** .8; x, y = EYE[0] + d * math.sin(a), EYE[1] + d * math.cos(a)
    z = ground(x, y); block('tower' if i % 3 else 'house2', x, y, random.uniform(14, 34), random.uniform(12, 20), z - 12, z + 9 + 16 * random.random() ** 2.2 + (34 * random.random() if i % 47 == 0 else 0), random.choice((0, .3, .8, 1.2)))

# ---- olives, cypresses and pines
def leafy(name, green, cards, shape, seed, leaf=.42):
    rng = random.Random(seed); vs, fs = [], []; clumps = [(rng.gauss(0, .30), rng.gauss(0, .30), rng.uniform(.42, .84), rng.uniform(.17, .28)) for _ in range(13)]
    for _ in range(cards):
        if shape == 'round': k = rng.choice(clumps); d = mathutils.Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized() * k[3] * rng.random() ** .33; p = mathutils.Vector((k[0] + d.x, k[1] + d.y, k[2] + d.z * .75))
        else: z = rng.random() ** .85; r = .115 * math.sin(math.pi * min(1, .10 + z * .92)) ** .6 * rng.random() ** .3; a = rng.random() * 6.28; p = mathutils.Vector((r * math.cos(a), r * math.sin(a), .06 + .94 * z))
        u = mathutils.Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized() * leaf * .1; v = u.orthogonal().normalized() * leaf * .06; k = len(vs); vs += [p - u - v, p + u - v * .3, p + u * .4 + v, p - u * .7 + v]; fs.append((k, k + 1, k + 2, k + 3))
    k = len(vs)
    for i in range(6): a = i * math.tau / 6; vs += [mathutils.Vector((.035 * math.cos(a), .035 * math.sin(a), 0)), mathutils.Vector((.02 * math.cos(a) + .03, .02 * math.sin(a), .55 if shape == 'round' else .2))]
    fs += [(k + 2 * i, k + 2 * ((i + 1) % 6), k + 2 * ((i + 1) % 6) + 1, k + 2 * i + 1) for i in range(6)]; me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in vs], [], fs); me.materials.append(MATS[green]); me.materials.append(MATS['bark'])
    for p in me.polygons: p.material_index = 1 if p.index >= len(fs) - 6 else 0
    return me
import mathutils
OL = [leafy(f'olive{i}', 'leaf_olive', 1900, 'round', 11 + i) for i in range(4)]; CY = [leafy(f'cypress{i}', 'leaf_cypress', 1500, 'tall', 31 + i, .34) for i in range(3)]; PI = [leafy(f'pine{i}', 'leaf_pine', 2100, 'round', 51 + i) for i in range(3)]
clear_ = lambda x, y: math.dist((x, y), (cx, cy)) > 34 and not inside_(ROCK, x, y) and not inside_(way(280309331), x, y)
spots = {0: [], 1: [], 2: []}
for n, t, r in MAP:
    if n == 1:
        for x, y in r: spots[0 if random.random() < .7 else 1].append((x, y, (0 if inside_(HARAM, x, y) else ground(x, y)) - .2, random.uniform(5, 8), random.random() * 6.28)) if clear_(x, y) and math.dist((x, y), EYE) > 60 else None
    elif t.get('landuse') == 'forest' or t.get('natural') in ('wood', 'tree_group'):
        s = size(r); c = mid(r); xs, ys = min(p[0] for p in r), min(p[1] for p in r)
        if s[0] * s[1] > 60000: continue
        for _ in range(int(s[0] * s[1] / 62) + 1):
            x, y = xs + random.random() * s[0], ys + random.random() * s[1]
            if inside_(r[:-1], x, y) and clear_(x, y): k = random.choices((0, 1, 2), (.62, .22, .16))[0]; spots[k].append((x, y, (0 if inside_(HARAM, x, y) else ground(x, y)) - .2, random.uniform(5, 8.5) if k != 1 else random.uniform(9, 15), random.random() * 6.28))
for _ in range(4200):       # groves on the slopes of the valley
    a = math.radians(look_ + random.uniform(-24, 24)); d = 70 + 520 * random.random() ** .7; x, y = EYE[0] + d * math.sin(a), EYE[1] + d * math.cos(a)
    if x > 186 and soft(x / 70, y / 70, 3, 9) > .05 and not any(math.hypot(x - q[0], y - q[1]) < 9 for q in roofs_ if q[0] > 150): spots[0 if random.random() < .82 else 1].append((x, y, ground(x, y) - .3, random.uniform(3.6, 6.5), random.random() * 6.28))
low = lambda v, top: [(x, y, z, min(h, top) if x > 14 and abs(y - cy) < 66 and x < 200 else h, a) for x, y, z, h, a in v]; spots = {k: low(v, 6.4 if k == 1 else 5.2) for k, v in spots.items()}      # in front of the Rock the groves stay low, as one sees it from here
plant(OL, spots[0]); plant(CY, spots[1]); plant(PI, spots[2]); print('trees', [len(v) for v in spots.values()], 'houses', city_, 'eye', [round(v, 1) for v in C])
mat('lamp_white', (.9, .86, .78), .4, glow=9 * E + .02, glowcol=(1, .80, .54), vary=0); post_ = lamp_post('court_lamp', 7.5, 2)      # lamps on the esplanade and around the Rock
for i in range(7):
    for j in range(12):
        x, y = -84 + i * 43 + j * -3.4 + random.uniform(-7, 7), -190 + j * 37 + random.uniform(-7, 7)
        if inside_([(hc[0] + (p[0] - hc[0]) * .93, hc[1] + (p[1] - hc[1]) * .95) for p in HARAM], x, y) and not inside_(way(280309331), x, y) and math.dist((x, y), (cx, cy)) > 33: put(post_, x, y, UP if inside_(ROCK, x, y) else 0)
print('platform corners', [tuple(round(v, 1) for v in max(ROCK, key=lambda p: p[0] * a + p[1] * b)) for a, b in ((1, -1), (1, 1), (-1, 1), (-1, -1))], 'stairs', [(tuple(round(v, 1) for v in mid(way(i)))) for i in (291841778, 748953265, 748953254, 748953257, 748953239, 748953246, 748953248, 748953252)])
near_ = {}      # street lamps in the lanes of the old city, and more minarets, green at night as they are there
for n, t, r in MAP:
    if 'building' in t and len(r) > 3: c = mid(r); near_.setdefault((int(c[0] // 60), int(c[1] // 60)), []).append(r)
def in_house(x, y): return any(inside_(r[:-1], x, y) for a in (-1, 0, 1) for b in (-1, 0, 1) for r in near_.get((int(x // 60) + a, int(y // 60) + b), ()))
mat('street_lamp', (.9, .7, .4), .5, glow=26 * E + .02, glowcol=(1, .58, .22), vary=0); mat('green_lamp', (.10, .42, .20), .5, glow=5 * E + .02, glowcol=(.10, 1, .36), vary=0); lamps_ = 0
for _ in range(1500):
    x, y = random.uniform(-880, -170), random.uniform(-560, 640)
    if not in_house(x, y) and not inside_(HARAM, x, y): z = ground(x, y); lathe('street_lamp', x, y, [(.02, z + 4.6), (.42, z + 5.0), (.42, z + 5.4), (.02, z + 5.8)], 6); lamps_ += 1
for x, y, h in ((-330, 210, 32), (-420, -60, 30), (-560, 120, 27), (-300, 420, 30), (-640, -210, 28), (-245, -120, 26)):
    z = ground(x, y); tower_minaret(x, y, h, 4.2, z + 3); lathe('green_lamp', x, y, [(3.8, z + 3 + .757 * h), (3.8, z + 3.3 + .757 * h)], 20); lathe('green_lamp', x, y, [(1.7, z + 3 + .875 * h), (1.7, z + 3.3 + .875 * h)], 16)
print('street lamps', lamps_)
SUN = (30, 60)
def LIGHTS(look):
    L = [light('AREA', 170000, (1, .82, .56), (60, -60, 75), size_=230), light('AREA', 95000, (1, .82, .56), (60, -205, 60), size_=80), light('AREA', 150000, (1, .66, .36), (-520, 40, 150), size_=620)]
    for a in (0, 60, 120, 180, 240, 300): t = math.radians(a + 20); L.append(light('SPOT', 88000, (1, .74, .44), (cx + 66 * math.cos(t), cy + 66 * math.sin(t), 8), (math.radians(116), 0, t + math.pi / 2)))
    return L
BG = (.013, .020, .044)
