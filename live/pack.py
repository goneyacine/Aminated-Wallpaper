"""pack.py [layers|loose] : turn the rendered layers into textures for the live program, with the brush work applied."""
import json
import math
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT, HERE = Path(__file__).resolve().parents[1], Path(__file__).resolve().parent
RAW, OUT = ROOT / "live/data/raw", HERE / "data/pack"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "scene"))
import layout as L  # noqa: E402

R11, RGBA16, R32 = 26, 11, 41  # DXGI format numbers
EXPOSURE, SCALE = 1.35, 2048 / 1920
LUM = np.array([0.2126, 0.7152, 0.0722], np.float32)


def save(name, fmt, w, h, data):
    (OUT / f"{name}.tex").write_bytes(b"RDT1" + struct.pack("<III", w, h, fmt) + data.tobytes())


def small_floats(x):
    """Three small floats in 32 bits, straight from half precision."""
    bits = np.clip(np.nan_to_num(x), 0, 60000).astype(np.float16).view(np.uint16).astype(np.uint32)
    return ((bits[..., 0] >> 4) & 0x7FF) | (((bits[..., 1] >> 4) & 0x7FF) << 11) | (((bits[..., 2] >> 5) & 0x3FF) << 22)


def light(name, x):
    save(name, R11, x.shape[1], x.shape[0], small_floats(x))


def brushed(full, keep, strength="0.95"):
    """How much the brush pass brightens or darkens every point of a finished picture."""
    h, w = keep.shape
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp) / "a", Path(tmp) / "b"
        np.concatenate([full, keep[..., None]], -1).astype("<f4").tofile(a)
        subprocess.run([ROOT / "build/paint.exe", a, b, str(w), str(h), strength, str(EXPOSURE), "light"], check=True, stdout=subprocess.DEVNULL)
        done = np.fromfile(b, "<f4").reshape(h, w, 3)
    return np.clip((done + 1e-4) / (full + 1e-4), 0.25, 4.0)


def spread(depth, solid, steps):
    """Continue the depth past the edges, so moving the camera never tears a silhouette."""
    d, known = np.where(solid, depth, 0).astype(np.float32), solid.copy()
    for _ in range(steps):
        near, count = np.full_like(d, 1e9), known.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sd, sk = np.roll(d, (dy, dx), (0, 1)), np.roll(known, (dy, dx), (0, 1))
            near = np.where(sk & (sd < near), sd, near)
            count |= sk
        d, known = np.where(known, d, np.where(count, near, 0)), count
    return np.where(known, d, d[known].max() if known.any() else 1)


def blur(a, r):
    """Soft blur of a picture of any brightness, r in pixels."""
    n = max(1, int(r * 3))
    k = np.exp(-0.5 * (np.arange(-n, n + 1) / r) ** 2).astype(np.float32)
    k /= k.sum()
    for axis in (0, 1):
        pad = [(n, n) if i == axis else (0, 0) for i in range(a.ndim)]
        b = np.pad(a, pad, "edge")
        a = sum(w * np.take(b, np.arange(i, i + a.shape[axis]), axis) for i, w in enumerate(k))
    return a


def load(name):
    with np.load(RAW / f"{name}.npz") as z:
        return {k: z[k].astype(np.float32) for k in z}


def surface(k, data, depth, alpha, solid):
    h, w = depth.shape
    d = np.concatenate([np.clip(data, 0, 1), np.clip(alpha, 0, 1)[..., None]], -1)
    save(f"{k}_data", RGBA16, w, h, (d * 65535 + 0.5).astype(np.uint16))
    save(f"{k}_depth", R32, w, h, spread(np.minimum(depth, 3000), solid, max(6, w // 36)).astype(np.float32))


def outside():
    z, y = load("outside"), load("outside_day")
    data = y["data"]
    kind = data[..., 2]
    wet = ((kind > 0.45) & (kind < 0.60))[..., None]  # work lamps must not show up as white specks in the puddles
    top = z["street"].max(-1, keepdims=True)
    z["street"] = np.where(wet, z["street"] * np.minimum(1, 1.6 / np.maximum(top, 1e-4)), z["street"])
    spots = (wet & (z["mosque"].max(-1, keepdims=True) > 0.2))[..., 0].astype(np.float32)  # mirror images of the mosque's own work lamps
    spots = np.asarray(Image.fromarray((spots * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(2.5)), np.float32) / 255
    z["mosque"] *= np.where(wet, 1 - np.minimum(1, spots * 1.3)[..., None], 1)
    keep = (kind > 0.69).astype(np.float32) * 0.6
    night = sum(z[g] for g in ("street", "rooms", "mosque", "night", "haze"))
    day = y["day"] * np.array([0.62, 0.78, 1.0], np.float32) * 1.12 + (y["sun2"] + y["sun4"]) * 0.7
    with ThreadPoolExecutor(2) as pool:
        q, qd = pool.map(lambda a: brushed(*a), ((night, keep), (day, keep * 0)))
    light("outside_static", z["street"] * q), light("outside_rooms", z["rooms"] * q), light("outside_mosque", z["mosque"] * q), light("outside_night", z["night"] * q), light("outside_lightning", z["lightning"] * q)
    light("outside_day", y["day"] * qd), light("outside_color", y["albedo"])
    for i in range(7):  # the low suns only brush the house fronts, so they get help: that golden hour is worth it
        light(f"outside_sun{i}", y[f"sun{i}"] * qd * (6.5 if i in (0, 6) else 3.0 if i in (1, 5) else 1))
    surface("outside", data, y["depth"], np.ones(kind.shape, np.float32), y["depth"] < 1e9)
    return night


def inside(behind):
    Z, Y = {k: load(k) for k in ("room", "items")}, {k: load(f"{k}_day") for k in ("room", "items")}
    a_room, a_items = Z["room"]["alpha"][..., None], Z["items"]["alpha"][..., None]
    H, W = a_room.shape[:2]
    SUM = ("lamp", "led", "candle", "fill", "screens", "street", "rooms", "mosque", "night", "haze")
    total = {k: sum(z[g] for g in SUM) for k, z in Z.items()}
    sky = np.array([0.62, 0.78, 1.0], np.float32)
    lit = {k: Y[k]["day"] * sky * 4.6 + Y[k]["sun3"] * 0.75 + (Z[k]["led"] + Z[k]["fill"]) * 0.5 + Z[k]["lamp"] * 0.4 for k in Z}
    room = {0: behind * (1 - a_room) + total["room"], 1: 0.6 * (1 - a_room) + lit["room"]}
    full = {0: room[0] * (1 - a_items) + total["items"], 1: room[1] * (1 - a_items) + lit["items"]}
    kr, ki = Z["room"]["data"][..., 2], Z["items"]["data"][..., 2]
    text = (kr > 0.28).astype(np.float32) * (Z["room"]["alpha"] > 0.5)
    pages = ((ki > 0.15) & (ki < 0.45)).astype(np.float32)
    fine = (ki > 0.64).astype(np.float32)
    frames = np.zeros((H, W), np.float32)  # bright paper inside the frames must stay untouched
    for name, item in L.ITEMS.items():
        if item.kind == "frame" or name == "card_hamd":
            u0, v0, u1, v1 = ((c - 0.5) / SCALE + 0.5 for c in L.screen_box(name))
            frames[max(0, int(v0 * H)):int(v1 * H) + 1, max(0, int(u0 * W)):int(u1 * W) + 1] = 1
    u0, v0, u1, v1 = ((c - 0.5) / SCALE + 0.5 for c in L.screen_box("plc"))  # and the names on the PLC stay readable
    plc = np.zeros((H, W), np.float32)
    plc[int(v0 * H):int(v1 * H) + 1, int(u0 * W):int(u1 * W) + 1] = 0.75
    keep = {"room": np.maximum(text, frames), "items": np.maximum.reduce([pages, fine, plc, frames * (a_items[..., 0] > 0.5)])}
    with ThreadPoolExecutor(2) as pool:
        q = dict(zip((("room", 0), ("room", 1), ("items", 0), ("items", 1)), pool.map(lambda a: brushed(*a), ((room[0], keep["room"]), (room[1], keep["room"]), (full[0], keep["items"]), (full[1], keep["items"])))))
    for k, z in Z.items():
        n, d = q[k, 0], q[k, 1]
        light(f"{k}_static", sum(z[g] for g in ("screens", "haze", "street", "rooms", "mosque")) * n), light(f"{k}_lamp", z["lamp"] * n), light(f"{k}_led", (z["led"] + z["fill"]) * n)
        light(f"{k}_candle", z["candle"] * n), light(f"{k}_night", z["night"] * n), light(f"{k}_lightning", z["lightning"] * n), light(f"{k}_day", Y[k]["day"] * d)
        for i in range(1, 6):  # the polish may shine where the sun is mirrored, but not blind
            s = Y[k][f"sun{i}"]
            light(f"{k}_sun{i}", np.minimum(s, Y[k]["albedo"] * 1.27 + 0.10 + 0.25 * np.tanh(s / 6)) * d)
        surface(k, z["data"], z["depth"], z["alpha"], (z["depth"] < 5000) & (z["alpha"] > 0.5))
    # where the window can be touched, in coarse cells of the screen
    cells = np.zeros((135, 240), np.uint8)
    for j in range(135):
        for i in range(240):
            u, v = ((i + 0.5) / 240 - 0.5) / SCALE + 0.5, ((j + 0.5) / 135 - 0.5) / SCALE + 0.5
            y, x = int(v * H), int(u * W)
            if a_room[y, x, 0] < 0.5 and a_items[y, x, 0] < 0.3:
                cells[j, i] = 1
    (HERE / "data/window.bin").write_bytes(cells.tobytes())
    desk_light(Z["room"], Y["room"], a_items[..., 0])


def desk_light(z, y, covered):
    """How much of each light falls on every place of the desk, without its wood grain. First layer: lamp, LEDs, sky. Then five suns."""
    x0, y0, sx, sy, w, h = -1.25, -0.5, 2.8, 1.2, 256, 128
    H, W = covered.shape
    known, value = np.zeros((h, w), bool), np.zeros((6, h, w, 3), np.float32)
    color = blur(y["albedo"] @ LUM, 1.6)
    groups = [np.stack([z["lamp"] @ LUM, (z["led"] + z["fill"]) @ LUM, y["day"] @ LUM], -1)] + [np.repeat((y[f"sun{i}"] @ LUM)[..., None], 3, -1) for i in range(1, 6)]
    for j in range(h):
        for i in range(w):
            u, v, _ = L.project((x0 + (i + 0.5) / w * sx, y0 + (j + 0.5) / h * sy, L.DESK["top"]))
            px, py = int(((u - 0.5) / SCALE + 0.5) * W), int(((v - 0.5) / SCALE + 0.5) * H)
            if 2 < px < W - 3 and 2 < py < H - 3 and covered[py - 2:py + 3, px - 2:px + 3].max() < 0.05 and color[py, px] > 0.01 and z["alpha"][py, px] > 0.95 and y0 + (j + 0.5) / h * sy < 0.66:
                known[j, i] = True
                for g in range(6):
                    value[g, j, i] = groups[g][py - 1:py + 2, px - 1:px + 2].mean((0, 1)) / color[py, px]
    k = known.copy()
    for _ in range(300):  # grow into the places that are hidden under things
        if k.all():
            break
        s, c = np.zeros_like(value), np.zeros((h, w), np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            m = np.roll(k, (dy, dx), (0, 1)).astype(np.float32)
            s += np.roll(value, (dy, dx), (1, 2)) * m[..., None]
            c += m
        new = ~k & (c > 0)
        value[:, new] = s[:, new] / c[new][:, None]
        k |= new

    for i in range(5):  # a mirror image of the sun in the polish is not light that falls on things
        value[1 + i] = np.minimum(value[1 + i], 4 / math.pi * math.sin(math.radians((11, 23, 30, 23, 11)[i])))
    value = np.stack([blur(value[0], 2.2)] + [blur(v, 0.6) for v in value[1:]])
    (OUT / "desk_light.tex").write_bytes(b"RDT1" + struct.pack("<III", w, h, R11) + small_floats(value).tobytes())
    print(f"desk light: {100 * known.mean():.0f}% seen directly, lamp {value[0, ..., 0].max():.3f}, LED {value[0, ..., 1].max():.3f}, sky {value[0, ..., 2].max():.4f}, suns {[round(float(v.max()), 2) for v in value[1:]]}")


def loose():
    with np.load(RAW / "loose.npz") as z:
        s = {k: z[k] for k in z}
    with np.load(RAW / "loose_light.npz") as z:
        l = {k: z[k].astype(np.float32) for k in z}
    used = l.pop("used") > 0.5
    n = used.shape[0]
    total = l["lamp"] + l["warm"] + l["day"] * 2 + l["emit"]
    q = brushed(total, np.where(used, 0.25, 1).astype(np.float32), "0.75")
    q = np.where(used[..., None], q, 1)
    for k in ("lamp", "warm", "day"):
        light(f"loose_{k}", l[k] * q)
    light("loose_color", l["albedo"]), light("loose_glow", l["emit"])
    t = len(s["at"])
    v = np.zeros((t * 3, 12), np.float32)
    v[:, 0:3], v[:, 3], v[:, 4:7], v[:, 7] = s["at"].reshape(-1, 3), np.repeat(s["owner"], 3), s["normal"].reshape(-1, 3), np.repeat(s["bone"], 3)
    v[:, 8], v[:, 9] = s["uv"].reshape(-1, 2)[:, 0], 1 - s["uv"].reshape(-1, 2)[:, 1]
    v.tofile(HERE / "data/loose_mesh.bin")
    b = struct.pack("<I", len(s["names"])) + s["places"].astype("<f4").tobytes()  # x, y, half x, half y, turn, underside, top
    h, w = s["ground"].shape
    b += struct.pack("<3f2I", *s["grid"], w, h) + s["ground"].astype("<f4").tobytes() + s["joints"].astype("<f4").tobytes()
    (rx, ry, _), (ux, uy, _) = L.ITEMS["plc"].center, (0, 0, 0)
    leds = order_leds(s["leds"])
    b += struct.pack("<I", len(leds)) + leds.astype("<f4").tobytes()
    (HERE / "data/loose.bin").write_bytes(b)
    (HERE / "data/loose.json").write_text(json.dumps({"names": s["names"].tolist()}), encoding="utf-8")
    print(t, "triangles,", len(leds), "status lights,", n, "pixels of light")


def order_leds(p):
    """PWR, RUN, ERR, COMM first, then the eight inputs from the left, then the eight outputs from the top. The fourth number says which."""
    if not len(p):  # no PLC in this scene: one light that never shines, below the floor
        return np.array([(0, 0, -10, 2)], np.float32)
    lean = math.radians(14)
    turn = np.array([[math.cos(-0.13), math.sin(-0.13)], [-math.sin(-0.13), math.cos(-0.13)]])
    c = p.mean(0)
    a = (p[:, :2] - c[:2]) @ turn.T
    along, up = a[:, 0], (p[:, 2] - c[2]) / math.cos(lean)
    # inputs: a long row at the lower left. outputs: a column at the right. status: a short row right below the outputs
    rows = {}
    left = [i for i in range(len(p)) if along[i] < 0.01]
    right = [i for i in range(len(p)) if along[i] >= 0.01]
    base = min(up[right])
    status = sorted((i for i in right if up[i] < base + 0.006), key=lambda i: along[i])
    column = sorted((i for i in right if i not in status), key=lambda i: -up[i])
    row = sorted(left, key=lambda i: along[i])
    print("   lights: status", len(status), "inputs", len(row), "outputs", len(column), rows or "")
    out = [(*p[i], n) for n, i in enumerate(status[:4])] + [(*p[i], 4 + n) for n, i in enumerate(row[:8])] + [(*p[i], 12 + n) for n, i in enumerate(column[:8])]
    return np.array(out, np.float32)


if __name__ == "__main__":
    what = sys.argv[1:] or ["layers", "loose"]
    if "layers" in what:
        inside(outside())
    if "outside" in what:
        outside()
    if "desk" in what:
        desk_light(load("room"), load("room_day"), load("items")["alpha"])
    if "loose" in what:
        loose()
    print("packed", sum(f.stat().st_size for f in OUT.glob("*.tex")) // 2**20, "MB")
