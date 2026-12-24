# The endless forest below a fire watchtower, with a lake, far ridges and another tower.
exec(open(os.path.join(HERE, 'nature.py'), encoding='utf8').read())
EYE = (0, 0); LAKE = -96
def ground(x, y):
    r = math.hypot(x, y); hill = 62 * math.exp(-(r / 150) ** 2); v = 210 * (ridged(x / 5200, y / 5200, 5, seed=3) - .42) * min(1, r / 1500) + 34 * soft(x / 700, y / 700, 4, 5) * min(1, r / 260) - 74 * (1 - math.exp(-(r / 420) ** 2)); far = max(0, r - 5200)
    v += min(far * .13, 1150) * (.30 + 1.0 * ridged(x / 6900, y / 6900, 6, seed=9)); lx, ly = x + 330, y - 1250; d = math.sqrt((lx / 520) ** 2 + (ly / 260) ** 2) + .22 * soft(x / 260, y / 260, 3, 2); v = v if d > 1.35 else LAKE - 6 + (max(v, LAKE + 3) - LAKE + 6) * max(0, (d - .8) / .55) ** 1.5 if d > .8 else LAKE - 6
    return v + hill
mat('bark', (.10, .065, .045), .95, vary=.2); mat('pine_a', (.046, .098, .040), .8, vary=.45, scale=1.2); mat('pine_b', (.066, .108, .036), .8, vary=.45, scale=1.2); mat('trim', (.30, .22, .15), .8); mat('lampg', (1, .8, .5), .5, glow=26 * E + .01, glowcol=(1, .70, .36))
slope_mix('earth', (.050, .066, .030), (.20, .17, .14), vary=.45, scale=.012, lo=.50, hi=.72, bump=.9, bumpscale=5)
land('earth', ground, EYE, near=6, far=24000, wide=60, rays=460, rings=330)
trees = [needle_tree(f'spruce{i}', 'bark', 'pine_a' if i % 2 else 'pine_b', tiers=22 + 3 * (i % 3), arms=9 + i % 4, seed=i, full=.15 + .025 * (i % 4)) for i in range(6)]
spots = [(x, y, ground(x, y) - .4, random.uniform(15, 27) * (.72 if r < 160 else 1 if r < 900 else 1.25 if r < 2600 else 1.9), random.random() * 6.28) for x, y, r in scatter(24000, EYE, 62, 7500, 48, lambda x, y, r: ground(x, y) > LAKE + 1.5 and random.random() < .55 + .9 * soft(x / 90, y / 90, 2, 8), .80)]; plant(trees, spots)
def lake():
    m = bpy.data.materials.new('sea'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.01, .04, .05, 1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .1; MATS['sea'] = m; GEO['sea'] = ([], []); add('sea', [(-5000, 420, LAKE), (5000, 420, LAKE), (5000, 5200, LAKE), (-5000, 5200, LAKE)], [(0, 1, 2, 3)])
lake()
tx, ty = 930, 1750; tz = ground(tx, ty)                                    # the neighbour tower, 2 km away
for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)): lathe('trim', tx + 5 * sx, ty + 5 * sy, [(.5, tz - 4), (.45, tz + 34)], 6)
for k in range(5): block('trim', tx, ty - 5, 11, .4, tz + k * 7, tz + k * 7 + .5); block('trim', tx - 5, ty, .4, 11, tz + k * 7, tz + k * 7 + .5)
block('trim', tx, ty, 15, 15, tz + 34, tz + 35); block('lampg', tx, ty, 9, 9, tz + 35, tz + 38.4); block('trim', tx, ty, 10, 10, tz + 35, tz + 35.9); lathe('trim', tx, ty, [(9, tz + 38.4), (.2, tz + 42)], 4, math.pi / 4)
C, target, f, hz = (0, 0, ground(0, 0) + 24), (8, 100), 1180, 215
if night: LIGHTS = lambda look: []; BG = (.010, .016, .034)
else: SUN = (18, 40); SKY = .10
