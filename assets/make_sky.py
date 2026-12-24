"""Paint the storm sky, and a soft smoke texture for steam and mist. Only numpy, no outside images."""
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent / "textures"
rng = np.random.default_rng(12)


def smooth_noise(h, w, cells_y, cells_x):
    """Random grid values joined by smooth curves. Wraps left to right so clouds can scroll."""
    grid = rng.random((cells_y + 2, cells_x)).astype(np.float32)
    y, x = np.linspace(0, cells_y, h, endpoint=False), np.linspace(0, cells_x, w, endpoint=False)
    yi, xi = y.astype(int), x.astype(int)
    fy, fx = (y - yi)[:, None], (x - xi)[None, :]
    fy, fx = fy * fy * fy * (fy * (fy * 6 - 15) + 10), fx * fx * fx * (fx * (fx * 6 - 15) + 10)
    a, b = grid[yi][:, xi], grid[yi][:, (xi + 1) % cells_x]
    c, d = grid[yi + 1][:, xi], grid[yi + 1][:, (xi + 1) % cells_x]
    return ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy).astype(np.float32)


def fbm(h, w, cy, cx, octaves, fall=0.5):
    total, amp, norm = np.zeros((h, w), np.float32), 1.0, 0.0
    for _ in range(octaves):
        total += amp * smooth_noise(h, w, cy, cx)
        norm, amp, cy, cx = norm + amp, amp * fall, cy * 2, cx * 2
    return total / norm


def warp(img, dy, dx):
    h, w = img.shape
    y, x = np.mgrid[0:h, 0:w]
    return img[np.clip(y + dy, 0, h - 1).astype(int), (x + dx).astype(int) % w]


def soften(img, r):
    """Repeated box blur, wrapping left to right."""
    for _ in range(3):
        for axis, mode in ((0, "edge"), (1, "wrap")):
            pad = [(r + 1, r), (0, 0)] if axis == 0 else [(0, 0), (r + 1, r)]
            c = np.cumsum(np.pad(img, pad, mode=mode), axis=axis, dtype=np.float64)
            n = 2 * r + 1
            img = ((c[n:] - c[:-n]) if axis == 0 else (c[:, n:] - c[:, :-n])).astype(np.float32) / n
    return img


# Clouds: soft masses with puffy edges. Light is dimmed by the cloud it passes through on its way
# from the moon, which is what gives bright rims and dark bellies.
H, W = 1024, 3072
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
bend_a, bend_b = fbm(H, W, 3, 8, 3), fbm(H, W, 3, 8, 3)
mass = warp(fbm(H, W, 3, 7, 4, 0.5), (bend_a - 0.5) * 120, (bend_b - 0.5) * 160)
puffs = sum(a * np.abs(2 * smooth_noise(H, W, c, 3 * c) - 1) for a, c in ((0.5, 7), (0.27, 14), (0.14, 29), (0.09, 58)))
puffs = warp(puffs, (bend_b - 0.5) * 60, (bend_a - 0.5) * 80)
mass = (mass - mass.mean()) / mass.std()
cover = 0.50 + 0.26 * mass - 0.55 * (puffs - puffs.mean()) / puffs.std() * 0.22
bx, by = 0.60 * W, 0.20 * H
cover -= 0.30 * np.exp(-(((xx - bx) / (0.07 * W)) ** 2 + ((yy - by) / (0.17 * H)) ** 2))
cloud = np.clip((cover - 0.26) / 0.55, 0, 1)
cloud = cloud * cloud * (3 - 2 * cloud)

dx, dy = bx - xx, by - yy
far = np.hypot(dx, dy) + 1
through, body = np.zeros_like(cloud), soften(cloud, 3)
for step in (5, 12, 22, 36, 55, 80, 115):
    k = np.minimum(step, far)
    through += warp(body, dy / far * k, dx / far * k)
through /= 7
glow = np.exp(-(far / (0.24 * W)) ** 1.15)
open_sky = (1 - cloud) * (0.05 + 0.62 * glow)
lit = cloud * np.exp(-3.4 * through) * (0.10 + 1.55 * glow)
belly = cloud * (0.030 + 0.030 * (1 - through) + 0.018 * (1 - yy / H))
light = soften(open_sky + lit + belly, 1)
t = np.clip(light * 1.5, 0, 1)[..., None]
dark, blue, pale = (np.array(c, np.float32) for c in ((0.50, 0.60, 0.92), (0.55, 0.68, 0.95), (0.80, 0.88, 1.0)))
color = np.where(t < 0.5, dark + (blue - dark) * t * 2, blue + (pale - blue) * (t - 0.5) * 2) * light[..., None]
Image.fromarray((np.clip(color, 0, 1) ** (1 / 2.2) * 255 + rng.random((H, W, 1)) * 0.99).astype(np.uint8)).save(OUT / "storm_sky.png")

# Steam: a few soft, rising wisps, faded at the edges so no border ever shows.
S = 512
v, u = np.mgrid[0:S, 0:S].astype(np.float32) / S
bend = fbm(S, S, 3, 3, 3) - 0.5
plume = np.zeros((S, S), np.float32)
for x0, sway, phase, wide in ((0.45, 0.07, 0.0, 0.050), (0.55, 0.09, 1.9, 0.042), (0.50, 0.05, 3.7, 0.075)):
    rise = 1 - v
    mid = x0 + sway * rise ** 0.8 * np.sin(rise * 6.5 + phase) + bend * 0.30 * rise
    w = wide * (0.45 + 1.7 * rise)
    plume += np.exp(-(((u - mid) / w) ** 2)) * (0.045 / w) * 0.8
plume *= 0.55 + 0.9 * fbm(S, S, 6, 4, 4)
plume *= np.clip((1 - v) / 0.10, 0, 1) * np.clip(v / 0.65, 0, 1) ** 1.5 * np.clip(np.minimum(u, 1 - u) / 0.12, 0, 1)
Image.fromarray((np.clip(soften(plume, 3), 0, 1) * 255).astype(np.uint8)).save(OUT / "steam.png")

mist = fbm(512, 1024, 3, 5, 5)
mist = np.clip((mist - 0.32) / 0.42, 0, 1)
Image.fromarray((mist * 255).astype(np.uint8)).save(OUT / "mist.png")
print("sky", color.mean().round(3), "ok")
