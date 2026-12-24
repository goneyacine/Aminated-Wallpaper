# A frozen valley between high mountains, seen from a cabin.
exec(open(os.path.join(HERE, 'nature.py'), encoding='utf8').read())
EYE = (0, 0)
def ground(x, y):
    r = math.hypot(x, y); v = 5 * soft(x / 120, y / 120, 4, 4) * min(1, r / 60) - 17 * (1 - math.exp(-(r / 170) ** 2)); d = max(0, y - 950 + 260 * soft(x / 900, y / 900, 3, 6)); side = max(0, abs(x - 60) - 420 - .10 * y)
    v += 860 * (1 - math.exp(-d / 2200)) * (.18 + .95 * ridged(x / 3300 + .35, y / 3300, 7, .52, seed=12)) ** 1.35 + side * .42 * (.5 + .8 * ridged(x / 1500, y / 1500, 5, seed=2)); return v
mat('bark', (.11, .075, .055), .95, vary=.2); mat('pine_a', (.038, .076, .048), .8, vary=.4, scale=1.2); mat('pine_b', (.050, .084, .048), .8, vary=.4, scale=1.2); mat('snowy', (.84, .87, .92), .6, vary=.03)
slope_mix('ice', (.84, .87, .92), (.17, .165, .17), rough=.7, vary=.03, scale=.010, lo=.56, hi=.74, bump=1.0, bumpscale=9)
land('ice', ground, EYE, near=3, far=15000, wide=58, rays=560, rings=420)
trees = [needle_tree(f'spruce{i}', 'bark', 'pine_a' if i % 2 else 'pine_b', tiers=20 + 3 * (i % 3), arms=9 + i % 3, seed=20 + i, snow='snowy', full=.17 + .025 * (i % 4)) for i in range(6)]
def keep(x, y, r): return (abs(x + 8 - 14 * math.sin(y / 90)) > 13 + y * .34 or random.random() < .004) if r < 620 else ground(x, y) < 300 and random.random() < .9
plant(trees, [(x, y, ground(x, y) - .3, random.uniform(9, 19) * (1 if r < 700 else 1.35), random.random() * 6.28) for x, y, r in scatter(9500, EYE, 30, 3400, 48, keep, .80)])
C, target, f, hz = (0, 0, ground(0, 0) + 3.1), (4, 100), 1180, 330
if night: LIGHTS = lambda look: []; BG = (.020, .030, .062)
else: SUN = (16, 50); SKY = .10
