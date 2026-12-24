# Al-Masjid al-Haram, from a hotel room in the Safa tower. Places and sizes from the map, ornament from ornate.py.
exec(open(os.path.join(HERE, 'ornate.py'), encoding='utf8').read())
lamps_of_night(); lattice_mat((.74, .70, .62))
photo_stone('floor', 'marble_01', 9, (1.0, .985, .95), 1.62, .10, (.10, .28), .04, .25, over=round_floor(1.28, (.33, .29, .24), 12.8), dirt=.05)
photo_stone('stone', 'marble_01', 5.2, (1.0, .975, .93), 1.52, .13, (.35, .65), .35, glow=.085 * E); photo_stone('stone_dark', 'granite_tile_03', 2.2, (.92, .84, .78), 1.25, .5, (.25, .5), .25, glow=.05 * E); photo_stone('trim', 'marble_01', 7, (1.0, .985, .95), 1.75, .08, (.28, .5), .15, glow=.12 * E)
photo_stone('carved', 'marble_01', 6, (1.0, .98, .93), 1.60, .10, (.4, .6), .2, glow=.12 * E, over=carved(.86, (.36, .29, .21), .62)); photo_stone('court', 'marble_01', 6.5, (.98, .97, .94), 1.50, .09, (.25, .5), .10, glow=.02 * E, over=floor_stars(5.4, (.40, .33, .27)), dirt=.10)
photo_stone('outer', 'granite_tile', 3, (.80, .78, .74), 2.6, .1, (.4, .7), .2, over=floor_stars(9.6, (.62, .56, .48), .004, .4), dirt=.16)
mat('ground', (.50, .47, .43), .7, vary=.15, scale=.03); mat('inner', (.80, .56, .31), .8, glow=1.05 * E + .06, vary=.05, tex=galleries(9.4)); mat('gold', (.95, .62, .18), .20, 1, vary=.05, glow=.20 * E); mat('silver', (.8, .8, .82), .2, 1)
mat('kiswa', (.0062, .0060, .0066), .85, vary=.5, scale=2.5); MATS['kiswa'].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .08; mat('kiswa_band', (.80, .52, .17), .38, .75, vary=.12, tex=embroidery, glow=.05)
mat('tower', (.62, .54, .43), .6, vary=.05, scale=.05, tex=windows(night), glow=.75 * E); mat('hill', (.30, .22, .16), .95, vary=.35, scale=.02); mat('carpet', (.135, .026, .026), .95, vary=.12, tex=grid(1.2, .035, (.36, .25, .13))); mat('carpet_green', (.030, .085, .060), .95, vary=.12, tex=grid(1.2, .035, (.36, .28, .15)))
mat('glazing', (.10, .13, .15), .08, vary=.05, glow=.42 * E, glowcol=(1, .72, .40)); mat('steel', (.55, .56, .57), .4, .6, vary=.1); mat('white', (.78, .77, .74), .9, vary=0); mat('dark', (.03, .03, .035), .9, vary=0)
block('outer', 0, 0, 900, 900, -.42, -.40); block('ground', 0, 0, 3000, 3000, -2, -.42); prism('floor', [(84 * math.cos(i * math.tau / 128), 84 * math.sin(i * math.tau / 128)) for i in range(128)], -.4, 0)

# ---- the Kaaba: corners from the map, height 13.1 m. Its cover hangs in soft folds
S, W_, N, Ea = (.4, -7.0), (-6.3, 3.0), (2.3, 8.4), (8.8, -1.3); K = [S, Ea, N, W_]; cx, cy = mid(K + [K[0]]); big = lambda f: [(cx + (x - cx) * f, cy + (y - cy) * f) for x, y in K]
prism('trim', big(1.15), 0, .24); prism('stone_dark', big(1.12), .24, .30); prism('trim', big(1.085), .30, .66); prism('trim', big(1.0), .5, 13.0); prism('trim', big(.955), 13.0, 13.06)
def cloth_wall(name, a, b, z0, z1, off, u0=0.0, u1=1.0, fold=.050, nz=24, edge=.02):
    L = math.dist(a, b); ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L; nx, ny = uy, -ux; m = max(8, int(L * (u1 - u0) / .085)); vs = []
    for j in range(nz + 1):
        z = z0 + (z1 - z0) * j / nz
        for i in range(m + 1): u = (u0 + (u1 - u0) * i / m) * L; h = (13.1 - z) / 13.1; corner = min(1, min(u, L - u) / .5); w = fold * corner * (.25 + .9 * h) * (math.sin(u * 8.3 + .5 * math.sin(z * .55 + a[0])) + .45 * math.sin(u * 19.1 + z * .35 + a[1])) + off + .05 * h; vs.append((a[0] + ux * u + nx * w, a[1] + uy * u + ny * w, z + (.16 * abs(math.sin(u * 1.45)) if j == 0 and z0 < 1 else 0)))
    add(name, vs, [(j * (m + 1) + i, j * (m + 1) + i + 1, (j + 1) * (m + 1) + i + 1, (j + 1) * (m + 1) + i) for j in range(nz) for i in range(m)])
WALLS_ = ((S, Ea), (Ea, N), (N, W_), (W_, S))
for a, b in WALLS_:
    cloth_wall('kiswa', a, b, .62, 13.35, .05, nz=30); cloth_wall('kiswa_band', a, b, 8.55, 9.50, .085, nz=4); [cloth_wall('gold', a, b, z, z + .07, .095, nz=1) for z in (8.42, 9.56)]
    L = math.dist(a, b)
    for i in range(1, 6): u = i / 6; w = .36 / L; cloth_wall('kiswa_band', a, b, 7.32, 8.12, .085, u - w, u + w, nz=3); [cloth_wall('gold', a, b, z, z + .045, .097, u - w, u + w, nz=1) for z in (7.26, 8.13)]
    for q in (.045, .955): cloth_wall('kiswa_band', a, b, 7.2, 8.3, .085, q - .036, q + .036, nz=3)
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    for i in range(int(L / .95)): u = (i + .7) * .95; x, y = a[0] + ux * u + uy * .62, a[1] + uy * u - ux * .62; lathe('gold', x, y, [(.02, .66), (.075, .70), (.075, .80), (.02, .84)], 8)
cloth_wall('kiswa_band', Ea, N, 2.02, 8.40, .10, 1.42 / 11.7, 4.78 / 11.7, .02, 20); cloth_wall('gold', Ea, N, 1.94, 2.02, .12, 1.36 / 11.7, 4.84 / 11.7, .02, 1); [cloth_wall('gold', Ea, N, 2.0, 8.4, .115, q / 11.7, (q + .09) / 11.7, .0, 8) for q in (1.36, 4.76)]; cloth_wall('gold', Ea, N, 2.13, 5.23, .16, 2.15 / 11.7, 4.05 / 11.7, 0, 4)
for q in (2.62, 3.10, 3.58): cloth_wall('kiswa_band', Ea, N, 2.5, 4.9, .175, (q - .16) / 11.7, (q + .16) / 11.7, 0, 3)
prism('kiswa', big(1.012), 13.0, 13.34, 'trim'); [block('gold', (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, math.dist(a, b) + .3, .10, 13.30, 13.38, math.atan2(b[1] - a[1], b[0] - a[0])) for a, b in WALLS_]
lathe('silver', Ea[0] + .16, Ea[1] - .06, [(.0, .95), (.36, 1.1), (.44, 1.4), (.36, 1.7), (0, 1.85)], 18); m_ = ((N[0] + W_[0]) / 2, (N[1] + W_[1]) / 2); d_ = (-.532, .847); a_ = math.atan2(d_[1], d_[0]); block('gold', m_[0] + d_[0] * .9, m_[1] + d_[1] * .9, 2.1, .30, 12.72, 13.0, a_); block('gold', m_[0] + d_[0] * 1.95, m_[1] + d_[1] * 1.95, .12, .5, 12.45, 12.85, a_)
prism('trim', way(315911894), 0, 1.31); prism('stone_dark', way(315911894), 0, .30); P_ = way(315911894); prism('stone_dark', [(p[0] + (p[0] + 4.2) * .012, p[1] + (p[1] - 9.6) * .012) for p in P_], 1.31, 1.40)                 # Hijr Ismail: 1.31 m high
for q in (0, 5, 11): lathe('bronze', *P_[11 + q], [(.10, 1.4), (.05, 1.5), (.05, 2.2)], 8); lathe('lamp_white', *P_[11 + q], [(.05, 2.2), (.16, 2.3), (.16, 2.6), (0, 2.75)], 8)
mx, my = 14.0, 7.6; lathe('trim', mx, my, [(.80, 0), (.80, .30), (.70, .35), (.70, .85), (.62, .90)], 8); lathe('gold', mx, my, [(.62, .90), (.62, 1.0)], 8); lathe('glazing', mx, my, [(.55, 1.0), (.55, 2.05)], 8); [lathe('gold', mx + .57 * math.cos(i * math.pi / 4), my + .57 * math.sin(i * math.pi / 4), [(.045, .95), (.045, 2.1)], 6) for i in range(8)]; lathe('gold', mx, my, [(.70, 2.08), (.72, 2.2), (.62, 2.32), (.45, 2.7), (.12, 3.0), (0, 3.05)], 16); finial(mx, my, 3.0, .8)

# ---- the galleries around the court, three levels
r = way(925367096)[:-1]; ring = [p for p in r if math.hypot(*p) < 86] + [(76, -34), (84, 6), (70, 46)]; ring.sort(key=lambda p: math.atan2(p[1], p[0]) % math.tau); ring = [p for i, p in enumerate(ring) if math.dist(p, ring[i - 1]) > 3]
low, high = bay('gallery', 5.2, 9.4, 7, True), bay('gallery_top', 2.9, 5.6, 5, True, lamps=False, spring=.46)
sky_, post, unit, stair = roof_things()
far = lambda p, k: (p[0] * (1 + k / math.hypot(*p)), p[1] * (1 + k / math.hypot(*p)))
for i in range(len(ring)):
    b, a = ring[i], ring[(i + 1) % len(ring)]
    along(low, 5.2, a, b, 0); along(low, 5.2, a, b, 9.4); along(high, 2.9, a, b, 18.8); L = math.dist(a, b); ang = math.atan2(b[1] - a[1], b[0] - a[0])
    prism('stone', [far(a, .9), far(b, .9), far(b, 60), far(a, 60)], 23.4, 24.4, 'court'); prism('stone', [far(a, 6), far(b, 6), far(b, 60), far(a, 60)], 0, 23.4)
    for k, me, gap, z in ((9, post, 15, 24.4), (20, sky_, 7.8, 24.4), (33, sky_, 7.8, 24.4), (27, post, 17, 24.4), (45, unit, 9.5, 24.4), (52, stair, 34, 24.4)):
        p, q = far(a, k), far(b, k); M = max(1, int(math.dist(p, q) / gap))
        for t in range(M): u = (t + .5) / M; put(me, p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u, z, ang)
    for k0, k1, c in ((3.2, 6.8, 'carpet'), (37.5, 41, 'carpet_green')): p0, p1, q0, q1 = far(a, k0), far(b, k0), far(a, k1), far(b, k1); e = .06; mixp = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t); prism(c, [mixp(p0, p1, e), mixp(p0, p1, 1 - e), mixp(q0, q1, 1 - e), mixp(q0, q1, e)], 24.4, 24.43)
corner = Piece(); corner.turn('stone', 0, 0, [(1.7, 0), (1.7, 25.2)], 8, math.pi / 8); [corner.turn('trim', 0, 0, [(1.72, z), (2.05, z + .3), (2.05, z + .8), (1.72, z + 1.1)], 8, math.pi / 8) for z in (0, 8.5, 17.9, 23.4)]; corner.turn('carved', 0, 0, [(1.76, 10.5), (1.76, 17)], 8, math.pi / 8); corner.turn('trim', 0, 0, [(1.9, 25.2), (1.5, 25.8), (1.0, 27.0), (.3, 28.2), (0, 28.6)], 16); corner = corner.mesh('corner')
for p in ring: put(corner, *far(p, .6), 0, math.atan2(p[1], p[0]))

# ---- the King Fahd wing in front, the later wings behind
prism('stone', way(967545523), 0, 25, 'court'); prism('stone', way(967545704), 0, 36, 'court'); big_dome = rich_dome('dome_fahd', 7.2, 4.2, 7.2); [(put(big_dome, *mid(way(i)), 25), finial(*mid(way(i)), 36.4, 4)) for i in (301818188, 301818189, 301818190)]
furnish(way(967545523), 25, 11, (sky_, post, sky_, unit), [mid(way(i)) for i in (301818188, 301818189, 301818190)]); furnish(way(967545704), 36, 24, (sky_, post, sky_, stair))
edge_ = parapet()
for q, z in ((way(967545523), 25), (way(967545704), 36)):
    for a, b in zip(q, q[1:]): along(edge_, 3.2, a, b, z) if math.dist(a, b) > 3 else None
sa, ma = (138.3, -74.7), (93.9, 302.7); block('stone', (sa[0] + ma[0]) / 2, (sa[1] + ma[1]) / 2, 24, 394, 0, 30, math.atan2(ma[1] - sa[1], ma[0] - sa[0]) - math.pi / 2)     # the walk between Safa and Marwa
hall = rich_dome('dome_safa', 14, 5, 7, 32); [(put(hall, *c, 30), finial(*c, 42, 4)) for c in (sa, ma)]
tall_ = rich_minaret('minaret', 89, 7.6)
for x, y in ((-205.7, -152.5), (-14.3, -158.5), (-50.0, -151.3), (16.0, 162.9), (50.3, 155.7), (111.8, -99.3), (-154.4, 51.0), (-161.8, 16.5), (-224.4, -124.1), (-352.7, 120.0), (28.8, 372.3), (-182.5, 322.7), (-225.4, 294.5)): put(tall_, x, y, 0, math.radians(33)); finial(x, y, 82.8, 4.6)
for n, t, r in MAP:
    h, w = num(t.get('height')), size(r)
    if h >= 45 and w[0] * w[1] > 900 and n not in (967545704, 967545523) and 'roof' not in str(t.get('building:part')) and math.hypot(*mid(r)) > 180 and n not in (457669754,) and mid(r)[1] > -290: prism('tower', r, 0, h)
mountains(800, 1500, math.radians(110), math.radians(430), 260, 0, 3)
C, target, f, hz = (-134, -302, 140), (2, 0), 2800, None      # a room in the Safa tower of the Clock Tower complex
LIGHTS = lambda look: [light('AREA', 60000, (1, .95, .86), (0, 0, 75), size_=130), light('AREA', 26000, (1, .88, .70), (-60, -110, 90), size_=120)]
