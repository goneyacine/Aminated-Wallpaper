"""pack_world.py PLACE [--keep] [--room] : turns the rendered light of one place into the pictures the live program reads, in data/worlds/PLACE.
The raw renders are large and are deleted afterwards, unless --keep is given. With --room only the room is packed again; the view outside stays as it is."""
import json
import struct
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "scene"), str(Path(__file__).resolve().parents[1] / "scene/places")]
import player  # noqa: E402

HERE = Path(__file__).resolve().parent
RAW, WORLDS = HERE / "data/raw/worlds", json.loads((HERE / "worlds.json").read_text(encoding="utf8"))
R11, RGBA8, RGBA16, R32 = 26, 28, 11, 41  # DXGI format numbers
place = sys.argv[1]
about, OUT = WORLDS[place], HERE / "data/worlds" / place
OUT.mkdir(parents=True, exist_ok=True)


def save(name, fmt, w, h, data):
    (OUT / f"{name}.tex").write_bytes(b"RDT1" + struct.pack("<III", w, h, fmt) + data.tobytes())


def light(name, x):
    bits = np.clip(np.nan_to_num(x.astype(np.float32)), 0, 60000).astype(np.float16).view(np.uint16).astype(np.uint32)
    save(name, R11, x.shape[1], x.shape[0], ((bits[..., 0] >> 4) & 0x7FF) | (((bits[..., 1] >> 4) & 0x7FF) << 11) | (((bits[..., 2] >> 5) & 0x3FF) << 22))


def spread(depth, solid, steps):
    """Continue the depth past the edges, so moving the eye never tears a silhouette."""
    d, known = np.where(solid, depth, 0).astype(np.float32), solid.copy()
    for _ in range(steps):
        near, count = np.full_like(d, 1e9), known.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sd, sk = np.roll(d, (dy, dx), (0, 1)), np.roll(known, (dy, dx), (0, 1))
            near = np.where(sk & (sd < near), sd, near)
            count |= sk
        d, known = np.where(known, d, np.where(count, near, 0)), count
    return np.where(known, d, d[known].max() if known.any() else 1)


def surface(k, z, far):
    h, w = z["alpha"].shape
    info = np.clip(np.stack([z["kind"], z["slope"], z["alpha"].astype(np.float32), z.get("v", np.zeros((h, w), np.float32))], -1), 0, 1)
    if k == "in":  # places on the pages of the mushaf need to be exact
        save("in_info", RGBA16, w, h, (info * 65535 + 0.5).astype(np.uint16))
    else:
        save(f"{k}_info", RGBA8, w, h, (info * 255 + 0.5).astype(np.uint8))
    d = z["depth"]
    save(f"{k}_depth", R32, w, h, spread(np.minimum(d, far), d < 1e8, 24).astype(np.float32))


def load(part):
    with np.load(RAW / f"{place}_{part}.npz") as z:
        return {k: z[k] for k in z}


room, only_room = load("room"), "--room" in sys.argv
open_air = about.get("open_air", 1.0)  # under the open sky the eye gets used to more light
LOW = (2.6, 1.15, 1.0, 1.15, 2.6)  # the low suns get help: that golden hour is worth it
light("in_day", room["day"].astype(np.float32) * open_air), light("in_lamp", room["lamp"].astype(np.float32) * about.get("lamp", 1.0))
for i in range(5):
    light(f"in_sun{i}", room[f"sun{i}"].astype(np.float32) * LOW[i] * open_air * about.get("room_sun", 1.0))
if "fire" in room:
    light("in_fire", room["fire"])
surface("in", room, 50)
if only_room:
    import subprocess
    subprocess.run([sys.executable, str(HERE / "words_only.py"), place], check=True)
    subprocess.run([sys.executable, str(HERE / "tiles.py"), place], check=True)
    if "--keep" not in sys.argv:
        (RAW / f"{place}_room.npz").unlink()
    print(place, "room", sum(f.stat().st_size for f in OUT.iterdir()) // 2 ** 20, "MB")
    sys.exit()

day, night = load("day"), load("night")
# The sea is drawn live. What Blender saw there (a blinding sun on the water) must not shine through at the shore.
wet = np.abs(day["kind"] - 0.5) < 0.08
if wet.any():
    shore = wet.copy()
    for _ in range(2):
        shore |= np.roll(shore, 1, 0) | np.roll(shore, -1, 0) | np.roll(shore, 1, 1) | np.roll(shore, -1, 1)
    for z in (day, night):
        for k in z:
            if k == "day" or k == "night" or k.startswith("sun"):
                v = z[k].astype(np.float32)
                z[k] = np.where(wet[..., None], 0, np.where(shore[..., None], np.minimum(v, np.percentile(v[~shore], 90)), v))
bright = about.get("bright", 1.0)  # white marble in the sun: the eye closes a little
light("out_day", day["day"].astype(np.float32) * bright * about.get("shade", 1.0)), light("out_night", night["night"].astype(np.float32) * about.get("night", 1.0))
for i in range(5):
    light(f"out_sun{i}", day[f"sun{i}"].astype(np.float32) * LOW[i] * bright)
surface("out", day, 60000)

view = about["view"]
if "view" in day:
    view.update(zip(("heading", "pitch", "half", "shift", "height"), (round(float(v), 6) for v in day["view"])))
if "fire_at" in day:
    view.update(zip(("firex", "firey", "firez"), (round(float(v), 3) for v in day["fire_at"])), firefar=1)
if "lamp_at" in about:  # where the lamp can be clicked
    sys.path.insert(0, str(HERE.parent / "scene"))
    import layout as L
    x, y, z, r = about["lamp_at"]
    u, v = L.project((x, y, z))[:2]
    view.update(lampx=round(u, 4), lampy=round(v, 4), lampr=r)
moth = about.get("moth") or (about["lamp_at"][:3] + [0.3] if "lamp_at" in about else [0.3, -0.75, 2.2, 1.2])
view.update(zip(("mothx", "mothy", "mothz", "mothreach"), moth))
lines = [f"{k}={v}" for k, v in about["view"].items()] + [f"place={about['place']}", f"order={about['order']}"] + [f"kind={k} {n}" for k, n in about["kinds"]] + [f"swarm={s}" for s in about.get("swarms", ())] + player.lines(place)
(OUT / "world.ini").write_text("\n".join([f"name={about['name']}"] + lines) + "\n", encoding="utf8")
import subprocess
subprocess.run([sys.executable, str(HERE / "tiles.py"), place], check=True)  # which parts of the screen need which drawing
print(place, sum(f.stat().st_size for f in OUT.iterdir()) // 2 ** 20, "MB")
if "--keep" not in sys.argv:
    for part in ("day", "night", "room"):
        (RAW / f"{place}_{part}.npz").unlink()
