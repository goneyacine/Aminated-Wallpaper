# Al-Masjid an-Nabawi, from the hotel row south of the mosque. Places and sizes from the map, ornament from ornate.py.
exec(open(os.path.join(HERE, 'ornate.py'), encoding='utf8').read())
lamps_of_night(); lattice_mat((.74, .70, .62))
photo_stone('floor', 'marble_01', 7, (1.0, .98, .94), 1.50, .10, (.14, .34), .06, .2, over=floor_stars(7.2, (.36, .27, .21), .010, .62), dirt=.08); photo_stone('court', 'marble_01', 6.5, (.98, .97, .94), 1.45, .10, (.3, .55), .10, glow=.02 * E, over=floor_stars(4.8, (.46, .38, .31), .012, .45), dirt=.10)
photo_stone('stone', 'marble_01', 5.0, (1.0, .97, .92), 1.42, .16, (.35, .65), .35, glow=.12 * E); photo_stone('stone_dark', 'granite_tile_03', 2.2, (.95, .84, .76), 1.20, .6, (.25, .5), .25, glow=.05 * E); photo_stone('trim', 'marble_01', 7, (1.0, .985, .95), 1.70, .08, (.28, .5), .15, glow=.15 * E)
photo_stone('old', 'marble_01', 4.2, (1.0, .83, .70), 1.18, .50, (.45, .75), .45, glow=.10 * E); photo_stone('carved', 'marble_01', 6, (1.0, .98, .93), 1.55, .10, (.4, .6), .2, glow=.14 * E, over=carved(.80, (.40, .30, .21), .60)); photo_stone('sliding', 'marble_01', 5, (.98, .93, .82), 1.35, .25, (.3, .5), .1, glow=.03 * E, over=carved(1.05, (.42, .33, .19), .7))
mat('ground', (.52, .47, .41), .8, vary=.15, scale=.02); mat('inner', (.78, .54, .30), .8, glow=1.15 * E + .04, vary=.05, tex=galleries(12.6)); mat('grille', (.085, .048, .026), .55, vary=.2, scale=2, tex=carved(.46, (.30, .17, .075), .95)); mat('gold', (.95, .62, .18), .20, 1, vary=.05, glow=.25 * E)
photo_stone('lead', 'granite_tile', 2.6, (.86, .92, 1.0), 3.1, .35, (.35, .6), .25, glow=.03 * E); mat('green', (.026, .215, .098), .40, vary=.16, scale=.55, glow=.50 * E); mat('green_edge', (.018, .150, .070), .45, vary=.10, glow=.30 * E)
mat('tower', (.62, .52, .42), .7, vary=.06, scale=.05, tex=windows(night), glow=.75 * E); mat('hill', (.33, .235, .185), .95, vary=.45, scale=.006); mat('carpet', (.135, .026, .026), .95, vary=.12, tex=grid(1.2, .035, (.36, .25, .13))); mat('glazing', (.10, .13, .15), .08, vary=.05, glow=.42 * E, glowcol=(1, .72, .40)); mat('steel', (.55, .56, .57), .4, .6, vary=.1); mat('dark', (.03, .03, .035), .9, vary=0)
block('floor', 0, 40, 860, 620, -.4, 0); block('ground', 0, 0, 14000, 14000, -2, -.42)

# ---- the walls: open halls around the wide building, latticed windows along the old hall
O = way(461699097); prism('stone', O, 0, 12.5, 'court'); T = 12.6; area = sum(O[j][0] * O[j + 1][1] - O[j + 1][0] * O[j][1] for j in range(len(O) - 1)); turn_ = 1 if area > 0 else -1
hall, old_ = bay('hall', 6.0, T, 5, True), bay('old_window', 5.2, T, 1.5, True, wall_='old', lamps=False, back='grille', spring=.52); edge_ = parapet(); sky_, post, unit, stair = roof_things()
PILLARS = []
for i in range(len(O) - 1):
    a, b = O[i], O[i + 1]
    if math.dist(a, b) < 4: continue
    if turn_ < 0: a, b = b, a
    older = max(a[1], b[1]) <= 1 and abs(a[0]) < 60 and abs(b[0]) < 60; ux, uy = (b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b); out_ = 1.6 if older else 5.1; a2, b2 = (a[0] + uy * out_, a[1] - ux * out_), (b[0] + uy * out_, b[1] - ux * out_); along(old_ if older else hall, 5.2 if older else 6.0, a2, b2, 0); along(edge_, 3.2, a2, b2, T + 1.15)
    for e in (a2, b2):
        if any(math.dist(e, q) < 1.2 for q in PILLARS): continue
        PILLARS.append(e); lathe('trim', *e, [(1.5, 0), (1.5, .6), (1.25, .7), (1.25, T - 1), (1.6, T - .6), (1.6, T + 2.6), (1.0, T + 3.0), (.5, T + 4.2), (0, T + 4.8)], 8, math.pi / 8)
wall_lamp = Piece(); wall_lamp.box('bronze', -.05, .05, -.7, 0, 0, .08); wall_lamp.turn('lamp_white', 0, -.7, [(.05, -.5), (.22, -.35), (.26, .1), (.14, .35), (0, .4)], 10); wall_lamp = wall_lamp.mesh('wall_lamp'); [put(wall_lamp, -46 + i * 5.2, -53.9, 8.1) for i in range(18)]

# ---- the old prayer hall: lead domes, the white dome, and the Green Dome with its drum
G, Wd = (30.0, -25.8), (8.0, -36.8); small = Piece(); small.turn('trim', 0, 0, [(2.75, 0), (2.75, .25), (2.62, .35), (2.62, .95), (2.80, 1.05), (2.80, 1.2), (2.6, 1.25)], 24)
for i in range(8): a = i * math.tau / 8 + .2; small.push('slit', [(2.64 * math.cos(a + u), 2.64 * math.sin(a + u), z) for u, z in ((-.10, .40), (.10, .40), (.10, .78), (0, .92), (-.10, .78))], [(0, 1, 2, 3, 4)])
small.turn('lead', 0, 0, [(2.62 * math.cos(t), 1.2 + 2.15 * math.sin(t)) for t in [i * math.pi / 2 / 9 for i in range(10)]], 48, 0, lambda i: 1.018 if i % 4 == 0 else 1); small.turn('gold', 0, 0, [(.10, 3.3), (.16, 3.5), (.05, 3.7), (.11, 3.95), (.02, 4.5)], 8); small = small.mesh('lead_dome', ('gold',))
for i in range(15):
    for j in range(8):
        x, y = -45.5 + i * 6.3, -48.5 + j * 6.2
        if math.dist((x, y), G) > 12.4 and math.dist((x, y), Wd) > 6.8: put(small, x, y, 12.5, random.random())
wd = rich_dome('white_dome', 4.5, 3.0, 4.7, 14); put(wd, *Wd, 12.5); finial(*Wd, 20.3, 2.3)
g = Piece(); g.turn('old', 0, 0, [(15.2, 0), (15.2, 1.5)], 4, math.pi / 4); g.turn('trim', 0, 0, [(15.6, 1.5), (15.6, 1.9), (13.6, 1.9)], 4, math.pi / 4); g.turn('old', 0, 0, [(9.6, 1.7), (9.6, 2.4)], 8, math.pi / 8); g.turn('trim', 0, 0, [(9.8, 2.4), (9.8, 2.7), (8.45, 2.8), (8.45, 3.1), (8.15, 3.2), (8.15, 6.9), (8.45, 7.1), (8.75, 7.35), (8.75, 7.75), (8.35, 7.9)], 72)
for i in range(18):
    a = i * math.tau / 18; c, s = math.cos(a), math.sin(a); at = lambda u, z, o: (c * (8.15 * math.cos(u / 8.15) + o) - s * u, s * (8.15 * math.cos(u / 8.15) + o) + c * u, z)
    for w_, o_, mt in ((.78, .03, 'stone_dark'), (.60, .06, 'slit')): A = arch_curve(w_, w_ * 1.2, 10); g.push(mt, [at(u, 5.55 + v, o_) for u, v in A] + [at(w_, 3.7, o_), at(-w_, 3.7, o_)], [tuple(range(len(A) + 2))])
    g.push('bronze', [at(u, z, .09) for u, z in ((-.03, 3.7), (.03, 3.7), (.03, 6.2), (-.03, 6.2))], [(0, 1, 2, 3)]); g.push('bronze', [at(u, z, .09) for u, z in ((-.6, 4.75), (.6, 4.75), (.6, 4.81), (-.6, 4.81))], [(0, 1, 2, 3)]); b_ = a + math.pi / 18; g.turn('trim', 8.2 * math.cos(b_), 8.2 * math.sin(b_), [(.16, 3.2), (.16, 6.9)], 8)
prof = lambda t: (8.35 * max(0, math.cos(t)) ** .92 * (1 + .03 * math.sin(3 * t)), 7.9 + 9.6 * math.sin(t)); g.turn('green', 0, 0, [prof(i * math.pi / 2 / 26) for i in range(27)], 96, 0, lambda i: 1.0 + .0035 * math.cos(i * math.tau / 4))
for i in range(24):
    a, e = i * math.tau / 24, .010; q = [prof(j * 1.45 / 16) for j in range(17)]; g.push('green_edge', [(k_ * r_ * math.cos(a + d), k_ * r_ * math.sin(a + d), z) for r_, z in q for d, k_ in ((-e, 1.0), (0, 1.014), (e, 1.0))], [(3 * j + u, 3 * j + u + 1, 3 * j + u + 4, 3 * j + u + 3) for j in range(16) for u in (0, 1)])
g.turn('green_edge', 0, 0, [(8.36, 7.9), (8.62, 7.95), (8.62, 8.25), (8.36, 8.4)], 72); g = g.mesh('green_dome', ('green',)); put(g, *G, 12.5); finial(*G, 29.8, 4.6)

# ---- the minarets
HEIGHT = {(40, -42): float(os.environ.get('RAIS', 60)), (-40, -43): float(os.environ.get('SALAM', 38.85))}; made = {}
for n, t, r in MAP:
    if t.get('tower:type') == 'minaret':
        c = mid(r); h = HEIGHT.get((round(c[0]), round(c[1])), num(t['height']))
        if h not in made: made[h] = rich_minaret(f'minaret{h:.0f}', h, 5.6 if h < 65 else 5.8 if h < 90 else 6.4, 'old' if h < 65 else 'stone')
        put(made[h], *c, 0); finial(*c, h * 97.2 / 104 - .3, h * 6.6 / 104)

# ---- the wide roof: 27 domes that can slide, lamps, skylights, carpets for the rows
sd = Piece(); sd.box('stone', -8.8, 8.8, -8.8, 8.8, 0, 1.5); sd.box('carved', -8.9, 8.9, -8.9, 8.9, .5, 1.25); sd.box('trim', -9.1, 9.1, -9.1, 9.1, 1.5, 1.85); sd.turn('trim', 0, 0, [(7.9, 1.8), (7.9, 2.9), (8.2, 3.1), (8.2, 3.4), (7.7, 3.5)], 64); sd.turn('sliding', 0, 0, [(7.65 * max(0, math.cos(t)) ** .94, 3.5 + 6.3 * math.sin(t)) for t in [i * math.pi / 2 / 18 for i in range(19)]], 80)
for i in range(16): a = i * math.tau / 16; q = [(7.65 * max(0, math.cos(t)) ** .94 * 1.010, 3.5 + 6.3 * math.sin(t) * 1.004) for t in [j * 1.48 / 14 for j in range(15)]]; sd.push('gold', [(r_ * math.cos(a + d), r_ * math.sin(a + d), z) for r_, z in q for d in (-.012, .012)], [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(14)])
sd = sd.mesh('sliding_dome', ('gold',)); tops = []
for n, t, r in MAP:
    w = size(r); c = mid(r)
    if 15 < w[0] < 21 and 15 < w[1] < 21 and 5 < c[1] < 215 and abs(c[0]) < 185: put(sd, *c, 12.5); finial(*c, 22.1, 2.4); tops.append(c)
    elif c[1] < -196 or abs(c[0]) > 250 or c[1] > 300:
        if w[0] * w[1] > 700 and abs(c[1] + 220) > 32 and 'mosque' not in str(t).lower(): prism('tower', r, 0, num(t.get('height'), num(t.get('building:levels'), 13) * 3.6))
furnish([p for p in O], 12.5, 17, (post, unit, post, stair), tops + [G, Wd, (0, -25), (-30, -25), (45, -30), (-20, -45), (20, -45)])
for i in range(8): [prism('carpet', [(s_ * x0, 13.6 + i * 1.4), (s_ * (x0 + 116), 13.6 + i * 1.4), (s_ * (x0 + 116), 14.4 + i * 1.4), (s_ * x0, 14.4 + i * 1.4)], 12.5, 12.53) for s_, x0 in ((1, 65), (-1, 65))]
court_post = lamp_post('court_post', 9.5, 4); [put(court_post, x, y) for x in range(-184, 190, 23) for y in (-61, -33) if y == -61 or abs(x) > 60]
for i in range(44): x = -760 + i * 36 + random.random() * 16; block('tower', x, 400 + 130 * random.random(), 24 + 12 * random.random(), 30, 0, 26 + 44 * random.random() ** 1.4, random.uniform(-.1, .1))
real_hills(2900, 5600, 40, 140, 470, 5, 92, 24)      # Mount Uhud, north of the city
C, target, f, hz = (-2, -198, 34), (10, -35), 1450, 250
LIGHTS = lambda look: [light('AREA', 52000, (1, .86, .66), (0, -120, 60), (math.radians(38), 0, 0), 220), light('AREA', 30000, (1, .90, .74), (0, 60, 85), size_=200), light('SPOT', 14000, (.92, 1, .82), (30, -72, 30), (math.radians(96), 0, 0))]
SUN = (34, -58)
