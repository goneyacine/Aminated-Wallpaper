# A small settlement at the edge of the forest, as at the first desk: warm windows between dark trees.
exec(open(os.path.join(HERE, 'nature.py'), encoding='utf8').read())
EYE = (0, 0)
def ground(x, y): r = math.hypot(x, y); return -3.2 + 3 * soft(x / 60, y / 60, 3, 4) * min(1, r / 40) + 95 * (1 - math.exp(-(max(0, y - 170) / 420) ** 1.6)) * (.45 + .8 * ridged(x / 900, y / 900, 5, seed=6)) + 420 * (1 - math.exp(-(max(0, y - 1300) / 2600) ** 1.5)) * (.3 + .9 * ridged(x / 3600, y / 3600, 6, seed=8))
mat('bark', (.10, .065, .045), .95, vary=.2); mat('pine_a', (.044, .094, .040), .8, vary=.45, scale=1.2); mat('pine_b', (.062, .104, .036), .8, vary=.45, scale=1.2); mat('timber', (.24, .13, .075), .8, vary=.25, scale=.8); mat('timber2', (.36, .31, .25), .8, vary=.2, scale=.8); mat('slate', (.075, .080, .090), .6, vary=.3, scale=1.5); mat('trim', (.55, .50, .42), .6); mat('window', (.05, .06, .07), .1, glow=5.5 * E, glowcol=(1, .60, .26)); mat('lampg', (1, .8, .5), .5, glow=40 * E + .01, glowcol=(1, .70, .36)); mat('road', (.15, .14, .13), .8, vary=.2, scale=.3)
slope_mix('earth', (.055, .070, .032), (.18, .15, .12), vary=.4, scale=.03, lo=.50, hi=.75, bump=.5, bumpscale=.6)
land('earth', ground, EYE, near=2.5, far=9000, wide=58, rays=380, rings=300)
HOUSES = [(-19, 47, .25, 9, 7, 'timber'), (-3, 62, -.15, 10, 8, 'timber2'), (15, 52, -.45, 9, 7, 'timber'), (31, 78, .2, 11, 8, 'timber2'), (-36, 82, .5, 10, 8, 'timber'), (6, 104, .1, 11, 8, 'timber')]
for x, y, a, w, d, m_ in HOUSES:
    z = min(ground(x + u, y + v) for u in (-w / 2, w / 2) for v in (-d / 2, d / 2)); c, s = math.cos(a), math.sin(a); at = lambda u, v, h: (x + u * c - v * s, y + u * s + v * c, z + h); block(m_, x, y, w, d, z - 2, z + 4.6, a)
    for q in (-1, 1): add(m_, [at(q * w / 2, -d / 2, 4.6), at(q * w / 2, d / 2, 4.6), at(q * w / 2, 0, 8.4)], [(0, 1, 2)]); add('slate', [at(-w / 2 - .6, q * (d / 2 + .7), 4.0), at(w / 2 + .6, q * (d / 2 + .7), 4.0), at(w / 2 + .6, 0, 8.6), at(-w / 2 - .6, 0, 8.6)], [(0, 1, 2, 3)])
    for h in (.9, 3.0):
        for u in (-.33, -.05, .28):
            if h > 2 or u != -.05: add('trim', [at(u * w - .62, -d / 2 - .03, h - .1), at(u * w + .62, -d / 2 - .03, h - .1), at(u * w + .62, -d / 2 - .03, h + 1.3), at(u * w - .62, -d / 2 - .03, h + 1.3)], [(0, 1, 2, 3)]); [add('window', [at(u * w + e, -d / 2 - .06, h), at(u * w + e + .50, -d / 2 - .06, h), at(u * w + e + .50, -d / 2 - .06, h + 1.2), at(u * w + e, -d / 2 - .06, h + 1.2)], [(0, 1, 2, 3)]) for e in (-.53, .03)]
    add('timber', [at(-.05 * w - .5, -d / 2 - .05, 0), at(-.05 * w + .5, -d / 2 - .05, 0), at(-.05 * w + .5, -d / 2 - .05, 2.1), at(-.05 * w - .5, -d / 2 - .05, 2.1)], [(0, 1, 2, 3)]); block('timber2', *at(w * .28, 1, 0)[:2], 1.0, 1.0, z + 5, z + 9.6, a); lx, ly, _ = at(-.05 * w + .9, -d / 2 - .3, 0); block('lampg', lx, ly, .16, .16, z + 2.1, z + 2.35, a)
trees = [needle_tree(f'spruce{i}', 'bark', 'pine_a' if i % 2 else 'pine_b', tiers=22 + 3 * (i % 3), arms=9 + i % 4, seed=40 + i, full=.16 + .025 * (i % 4)) for i in range(6)]
free = lambda x, y, r: all(math.hypot(x - h[0], y - h[1]) > 8.5 for h in HOUSES) and not (r < 110 and abs(x - 2 - 4 * math.sin(y / 18)) < 6 + y * .10) and not (y > 0 and r < 128 and -40 < math.degrees(math.atan2(x, y)) < 30 and (r < 58 or int(abs(x * 7.3 + y * 3.1)) % 3))   # the window looks at the village, not into a tree
plant(trees, [(x, y, ground(x, y) - .3, random.uniform(9, 19), random.random() * 6.28) for x, y, r in scatter(9000, EYE, 22, 3200, 46, free, .85)])
C, target, f, hz = (0, 0, ground(0, 0) + 3.4), (24, 100), 1156, 300
if night: LIGHTS = lambda look: [light('POINT', 260, (1, .62, .30), (h[0], h[1] - 7, ground(h[0], h[1] - 7) + 2.6), size_=.3) for h in HOUSES]; BG = (.011, .017, .034)
else: SUN = (16, 40); SKY = .10
