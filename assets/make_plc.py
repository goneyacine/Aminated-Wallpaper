"""Turn the open preview mesh of the user's own "Compact PLC enclosure" (3D Builds, enclosure v3) into arrays for the scene.
make_plc.py preview.mesh.txt  ->  assets/models/plc/plc.npz, in meters, one mesh per color"""
import base64
import gzip
import json
import sys
from pathlib import Path

import numpy as np

STEP = 1 / 32 / 1000  # the file counts in 1/32 of a millimeter
out = Path(__file__).resolve().parent / "models/plc/plc.npz"
text = Path(sys.argv[1]).read_text("ascii")
parts = json.loads(gzip.decompress(base64.b64decode(text.split(",", 1)[1])))
verts, faces = {}, {}


def stl(file):
    """Triangles of one paint file, in millimeters."""
    t = file.read_text("ascii")
    b = base64.b64decode(t.split(",", 1)[1] if t.startswith("data:") else t)
    b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
    n = int.from_bytes(b[80:84], "little")
    if len(b) != 84 + 50 * n:
        raise SystemExit(f"{file.name} is not a binary STL")
    return np.frombuffer(b[84:], np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]), n)["v"].reshape(-1, 3, 3).astype(float)


# The engraved letters and logos exist as exact files. The preview holds them roughly, which is enough to know where each belongs.
paint = {f.name: stl(f) for f in sorted(Path(sys.argv[1]).parent.glob("paint_*.stl.txt"))}
used = set()


def exact(rough, loose=0.8):
    """The paint file with the same shape as this rough mesh (sizes agree within 0.8 mm; the rough one may have lost an outer corner), moved into place."""
    lo, hi = rough.min(0), rough.max(0)
    for name, t in paint.items():
        a, b = t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)
        if name not in used and np.abs((hi - lo) - (b - a)).max() < loose:
            used.add(name)
            return t + (lo + hi - a - b) / 2
    if "-v" in sys.argv:
        print("no paint file for", (hi - lo).round(2), "left:", {n: np.ptp(t.reshape(-1, 3), 0).round(2).tolist() for n, t in paint.items() if n not in used})
    return None


for p in parts:
    v = np.cumsum(np.array(p["points"], np.int64).reshape(-1, 3), 0).astype(float)
    f = np.cumsum(np.array(p["corners"], np.int64)).reshape(-1, 3)
    if f.min() < 0 or f.max() >= len(v):
        raise SystemExit("the mesh file is not read correctly")
    for c in p["copies"] if isinstance(p["copies"], list) else []:
        m = np.array(c["matrix"], float).reshape(4, 4)
        w = (np.c_[v, np.ones(len(v))] @ m)[:, :3] * STEP
        k = f"{c['color']:06x}"
        n = sum(len(a) for a in verts.get(k, []))
        sharp = exact(w * 1000) if k in ("eef1f4", "009999") and len(f) > 60 else None
        if sharp is not None:
            verts.setdefault(k, []).append(sharp.reshape(-1, 3) / 1000), faces.setdefault(k, []).append(np.arange(len(sharp) * 3).reshape(-1, 3) + n)
            continue
        verts.setdefault(k, []).append(w), faces.setdefault(k, []).append((f if np.linalg.det(m[:3, :3]) > 0 else f[:, ::-1]) + n)
print("exact paint used:", len(used), "of", len(paint), "missing:", sorted(set(paint) - used))
data = {}
for k in verts:
    data[f"v_{k}"], data[f"f_{k}"] = np.concatenate(verts[k]).astype(np.float32), np.concatenate(faces[k]).astype(np.int32)
every = np.concatenate([data[k] for k in data if k[0] == "v"])
print("size in mm", ((every.max(0) - every.min(0)) * 1000).round(1), "from", (every.min(0) * 1000).round(1))
for k in sorted(verts, key=lambda k: -len(data[f"f_{k}"])):
    print(k, len(data[f"f_{k}"]), "triangles")
np.savez_compressed(out, **data)
