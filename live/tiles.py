"""tiles.py [PLACE...] : which parts of the screen show only the window, only the room, or both. Written as tiles.bin next to the pictures.
The eye wanders a little and near things shift with it, so every tile is tried with all the places the eye can be.
The live program then draws the outside only where it can be seen, and the room only where there is any."""
import math
import struct
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
NX, NY = 120, 68  # tiles of 16 points on a screen of 1920 x 1080 (the last row is cut)
EYE = (0.0285, 0.0105, 0.0125)  # how far the eye wanders: right, forward, up. A little more than in place.h
OPEN, ROOM, SEEN = 1, 2, 0.997


def tex(file):
    b = file.read_bytes()
    _, w, h, _ = struct.unpack("<4sIII", b[:16])
    return w, h, b[16:]


def spread(m, r):
    """The largest value within r points."""
    for axis in (0, 1):
        k, out = 1, m
        while k <= r:
            step = min(k, r - k + 1)
            a, b = np.roll(out, step, axis), np.roll(out, -step, axis)
            out, k = np.maximum(out, np.maximum(a, b)), k + step
        m = out
    return m


def tiles(folder):
    w, h, b = tex(folder / "in_info.tex")
    info = np.frombuffer(b, np.uint16).reshape(h, w, 4) / 65535.0
    depth = np.frombuffer(tex(folder / "in_depth.tex")[2], np.float32).reshape(h, w)
    there = (info[..., 2] > 0) | (info[..., 0] > 0)
    for f in folder.glob("in_*.tex"):
        if f.stem not in ("in_info", "in_depth"):
            there = there | (np.frombuffer(tex(f)[2], np.uint32).reshape(h, w) != 0)
    open_ = info[..., 2] < SEEN
    moves = (info[..., 0] > 0.05) & (info[..., 0] < 0.34)  # leaves and the flag move by themselves
    there, open_ = spread(there, 4), spread(open_, 4)
    if moves.any():
        near = spread(moves, 40)
        there, open_ = there | near, open_ | near
    lx = 18 / 26 * 2048 / 1920
    ly, zoom, tilt = lx * 9 / 16, 2048 / 1920, math.atan((1.42 - 1.111) / 2.2)
    cp, sp = math.cos(tilt), -math.sin(tilt)
    u, v = np.meshgrid((np.arange(960) + 0.5) / 960, (np.arange(540) + 0.5) / 540)
    sx, sy = (u * 2 - 1) * lx / zoom, (1 - 2 * v) * ly / zoom
    out = np.zeros((NY, NX), np.uint8)
    for ex in (-1, 0, 1):
        for ey in (-1, 0, 1):
            for ez in (-1, 0, 1):
                a, f, up = ex * EYE[0], ey * EYE[1], ez * EYE[2]
                mx, my, ahead, z = a, up * cp - f * sp, f * cp + up * sp, 2.0
                for _ in range(4):
                    px = 0.5 + 0.5 * (sx * (z - ahead) + mx) / z / lx
                    py = 0.5 - 0.5 * (sy * (z - ahead) + my) / z / ly
                    i, j = np.clip((px * w).astype(int), 0, w - 1), np.clip((py * h).astype(int), 0, h - 1)
                    z = depth[j, i]
                for bit, m in ((OPEN, open_), (ROOM, there)):
                    s = np.maximum.reduceat(np.maximum.reduceat(m[j, i], np.arange(0, 540, 8), 0), np.arange(0, 960, 8), 1)
                    out |= (s * bit).astype(np.uint8)
    return out


def desk():
    """The desk itself. 0: only glass, 1: room without items, 2: only items, 3: both, 4: both with plants that sway."""
    pack, raw = HERE / "data/pack", (HERE / "data/live.bin").read_bytes()
    f = np.frombuffer(raw, np.float32, 13)
    eye, target, drift, half = f[0:3].astype(float), f[3:6].astype(float), f[6:9].astype(float) * 1.01, float(f[10] / 2 / f[9])
    wide = half * 2048 / 1920

    def basis(e):
        a = (target - e) / np.linalg.norm(target - e)
        r = np.cross(a, (0, 0, 1.0))
        r /= np.linalg.norm(r)
        return a, r, np.cross(r, a)

    layers = {}
    for n in ("room", "items"):
        w, h, b = tex(pack / f"{n}_data.tex")
        d = np.frombuffer(b, np.uint16).reshape(h, w, 4)
        layers[n] = (w, h, np.frombuffer(tex(pack / f"{n}_depth.tex")[2], np.float32).reshape(h, w), spread((d[..., 3] > 0) | (d[..., 2] > 0), 4), spread(d[..., 3] < 65535 * 0.9995, 4))
    u, v = np.meshgrid((np.arange(960) + 0.5) / 960, (np.arange(540) + 0.5) / 540)
    f0, r0, u0 = basis(eye)
    any_room, any_item, gap, plants = (np.zeros((NY, NX), bool) for _ in range(4))
    cut = lambda m: np.logical_or.reduceat(np.logical_or.reduceat(m, np.arange(0, 540, 8), 0), np.arange(0, 960, 8), 1)
    for ex in (-1, 0, 1):
        for ey in (-1, 0, 1):
            for ez in (-1, 0, 1):
                e = eye + drift * (ex, ey, ez)
                f1, r1, u1 = basis(e)
                d = f1 + r1 * ((u * 2 - 1) * half)[..., None] + u1 * ((1 - 2 * v) * half * 9 / 16)[..., None]
                delta = e - eye
                df, off = d @ f0, delta @ f0
                for n in layers:
                    w, h, depth, there, open_ = layers[n]
                    z = np.full_like(u, 2.0)
                    for _ in range(4):
                        k = (z - off) / df
                        px = 0.5 + 0.5 * (delta @ r0 + (d @ r0) * k) / z / wide
                        py = 0.5 - 0.5 * (delta @ u0 + (d @ u0) * k) / z / (wide * 9 / 16)
                        i, j = np.clip((px * w).astype(int), 0, w - 1), np.clip((py * h).astype(int), 0, h - 1)
                        z = depth[j, i]
                    if n == "room":
                        any_room |= cut(there[j, i])
                    else:
                        any_item |= cut(there[j, i])
                        gap |= cut(open_[j, i])
                for x, y, foot, wide_ in ((-0.78, 0.45, 0.875, 0.13), (1.36, 0.42, 0.905, 0.20), (-0.245, 0.62, 1.035, 0.08)):  # plants lean away from the hand
                    q = e + d * ((y - e[1]) / d[..., 1])[..., None]
                    plants |= cut((abs(q[..., 0] - x) / wide_ < 1.36) & (q[..., 2] > foot) & (q[..., 2] - foot < 0.41))
    return np.where(plants, 4, np.where(any_item & ~gap, 2, np.where(any_item, 3, np.where(any_room, 1, 0)))).astype(np.uint8)


if __name__ == "__main__":
    if sys.argv[1:] in ([], ["desk"]):
        t = desk()
        (HERE / "data/pack/tiles.bin").write_bytes(b"RDA1" + struct.pack("<II", NX, NY) + t.tobytes())
        print("desk     " + ", ".join(f"{n} {100 * (t == k).mean():.0f} %" for k, n in enumerate(("only glass", "no item", "only items", "both", "with plants"))))
        if sys.argv[1:]:
            sys.exit()
    for p in sys.argv[1:] or sorted(d.name for d in (HERE / "data/worlds").iterdir()):
        t = tiles(HERE / "data/worlds" / p)
        (HERE / f"data/worlds/{p}/tiles.bin").write_bytes(b"RDA1" + struct.pack("<II", NX, NY) + t.tobytes())
        print(f"{p:8s} outside on {100 * ((t & OPEN) > 0).mean():.0f} %, only window {100 * (t == OPEN).mean():.0f} %, only room {100 * (t == ROOM).mean():.0f} %")
