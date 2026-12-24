# The great sand sea: dunes with sharp crests, a few palms, seen from an open tent.
exec(open(os.path.join(HERE, 'nature.py'), encoding='utf8').read())
EYE = (0, 0)
def dune(u):                                                        # a gentle windward side, a steep lee side
    u %= 1; return (u / .72) ** 1.25 if u < .72 else (1 - (u - .72) / .28) ** 1.15
def ground(x, y):
    r = math.hypot(x, y); w = 90 * soft(x / 420, y / 420, 3, 3); a = dune((x * .55 + y * .84 + w) / 330 + .30); b = dune((x * -.42 + y * .91 + w * 1.5) / 1050 + .1); c = dune((x * .20 + y * .98 + w * 2.2) / 3300)
    big = .60 + .9 * (soft(x / 1500, y / 1500, 2, 7) + .5); return (29 * a * big + 84 * b * min(1, r / 900) + 250 * c * min(1, r / 3600)) * min(1, (r / 95) ** 1.4) + 17 * math.exp(-(r / 70) ** 2) + .5 * soft(x / 14, y / 14, 3, 1)
def sandy():
    mat('sand', (.62, .39, .20), .92, vary=.10, scale=.02); m = MATS['sand']; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']; co = n.new('ShaderNodeTexCoord').outputs['Object']
    w = n.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 1.15; w.inputs['Distortion'].default_value = 5.5; w.inputs['Detail'].default_value = 3; w.inputs['Detail Scale'].default_value = .5; m2 = n.new('ShaderNodeMapping'); m2.inputs['Rotation'].default_value[2] = 1.0; l.new(co, m2.inputs[0]); l.new(m2.outputs[0], w.inputs['Vector'])
    u = n.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .55; u.inputs['Distance'].default_value = .07; l.new(w.outputs['Fac'], u.inputs['Height']); l.new(u.outputs[0], b.inputs['Normal'])
sandy(); land('sand', ground, EYE, near=2.2, far=17000, wide=58, rays=620, rings=520)
mat('trunk', (.16, .10, .06), .95, vary=.3, scale=3); mat('leaf_palm', (.055, .085, .030), .6, vary=.3, scale=2); mat('ember', (1, .35, .08), .9, glow=(9 * E + .4), glowcol=(1, .32, .06)); mat('wood', (.05, .035, .028), .95, vary=.3, scale=8); mat('stones', (.27, .22, .18), .9, vary=.25, scale=3)
for i in range(9):                                                # palms in a hollow
    x, y = -46 + 6.5 * i + 5 * random.random(), 118 + 34 * random.random(); z, h, lean = ground(x, y) - .4, random.uniform(7, 12), random.uniform(-.9, .9); K = 12; vs = [(x + lean * (k / K) ** 2 + (.20 - .07 * k / K) * math.cos(j * math.tau / 8), y + (.20 - .07 * k / K) * math.sin(j * math.tau / 8), z + h * k / K) for k in range(K + 1) for j in range(8)]
    add('trunk', vs, [(k * 8 + j, k * 8 + (j + 1) % 8, (k + 1) * 8 + (j + 1) % 8, (k + 1) * 8 + j) for k in range(K) for j in range(8)]); tx, tz = x + lean, z + h
    for q in range(34):
        a = q * 2.4; up = 1.25 - 1.75 * (q / 34); L = random.uniform(2.6, 3.7); P = [(L * u * math.cos(up) if up < 1.4 else 0, L * (u * math.sin(up) - .62 * u ** 2.1)) for u in [k / 9 for k in range(10)]]
        for k in range(9):
            (r0, z0), (r1, z1) = P[k], P[k + 1]; w = .62 * math.sin(math.pi * min(1, (k + .8) / 9.6)) ** .7; c, s = math.cos(a), math.sin(a)
            for side in (-1, 1):
                for t in range(3): e, g = t / 3, (t + .62) / 3; p0, p1 = (r0 + (r1 - r0) * e, z0 + (z1 - z0) * e), (r0 + (r1 - r0) * g, z0 + (z1 - z0) * g); add('leaf_palm', [(tx + p0[0] * c, y + p0[0] * s, tz + p0[1]), (tx + p1[0] * c, y + p1[0] * s, tz + p1[1]), (tx + (p1[0] + .22) * c - side * w * s, y + (p1[0] + .22) * s + side * w * c, tz + p1[1] - w * .42)], [(0, 1, 2)])
fx, fy = 2.9, 10.5; fz = ground(fx, fy)                            # the campfire
for i in range(11): a = i * math.tau / 11; lathe('stones', fx + .62 * math.cos(a), fy + .62 * math.sin(a), [(.14, fz - .06), (.17, fz + .05), (.11, fz + .15), (0, fz + .17)], 7, a)
for i in range(6): a = i * 1.05; L = .52; c, s = math.cos(a), math.sin(a); add('wood', [(fx + c * L - s * .05, fy + s * L + c * .05, fz + .03), (fx + c * L + s * .05, fy + s * L - c * .05, fz + .03), (fx + s * .04, fy - c * .04, fz + .36), (fx - s * .04, fy + c * .04, fz + .36), (fx + c * L, fy + s * L, fz + .13), (fx, fy, fz + .44)], [(0, 1, 2, 3), (1, 4, 5, 2), (4, 0, 3, 5)])
lathe('ember', fx, fy, [(.34, fz + .02), (.20, fz + .09), (0, fz + .11)], 14)
FIRE = (fx, fy, fz + .30)
C, target, f, hz = (0, 0, ground(0, 0) + 1.5), (6, 100), 1156, 300
if night: LIGHTS = lambda look: [light('POINT', 900, (1, .46, .16), (fx, fy, fz + .75), size_=.22)]; BG = (.013, .019, .040)
else: SUN = (24, 60); SKY = .10
