"""patch.py FULL.npz PART.npz u0,v0,u1,v1: put a re-rendered part back into the full picture, with soft edges."""
import sys

import numpy as np

full, part = dict(np.load(sys.argv[1])), np.load(sys.argv[2])
H, W = full["keep"].shape
u0, v0, _, _ = map(float, sys.argv[3].split(","))
h, w = part["keep"].shape
x, y, f = round(u0 * W), round(v0 * H), 14
ramp = lambda n, lo, hi: np.minimum(np.where(lo, np.clip((np.arange(n) + 0.5) / f, 0, 1), 1), np.where(hi, np.clip((n - np.arange(n) - 0.5) / f, 0, 1), 1))  # noqa: E731
m = np.outer(ramp(h, y > 0, y + h < H), ramp(w, x > 0, x + w < W)).astype(np.float32)
box = (slice(y, y + h), slice(x, x + w))
full["light"][box] = full["light"][box] * (1 - m[..., None]) + part["light"] * m[..., None]
full["keep"][box] = np.where(m > 0.5, part["keep"], full["keep"][box])
np.savez(sys.argv[1], **full)
print("patched", (w, h), "at", (x, y))
