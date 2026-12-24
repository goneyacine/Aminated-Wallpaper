"""Fetch the CC0 textures from Poly Haven and record where they came from."""
import hashlib
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path(__file__).resolve().parent / "textures"
WANT = {  # texture: resolution
    "walnut_veneer_02": "2k", "dark_wood": "2k", "rosewood_veneer1": "2k", "beige_wall_001": "2k",
    "leather_red_03": "1k", "brown_leather": "1k", "book_pattern": "1k",
    "red_brick": "2k", "red_brick_03": "2k", "castle_brick_02_red": "2k", "large_red_bricks": "1k", "roof_slates_03": "1k", "grey_roof_01": "1k",
    "asphalt_02": "2k", "forest_leaves_02": "2k", "black_walnut_veneer_01": "2k", "patterned_cobblestone": "1k",
    "marble_01": "2k", "marble_tiles": "2k", "marble_mosaic_tiles": "1k", "granite_tile": "1k", "granite_tile_03": "1k", 
}
MAPS = {"Diffuse": "color", "Rough": "rough", "nor_gl": "normal"}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "texture-fetch/1.0"}), timeout=50).read()


def job(name, res):
    files, saved = json.loads(get(f"https://api.polyhaven.com/files/{name}")), []
    for key, label in MAPS.items():
        if key == "Diffuse":  # some textures come in several colors
            key = next(k for k in ("Diffuse", "coll1", "col1") if k in files)
        entry = files[key][res]["jpg"]
        path = OUT / f"{name}_{label}.jpg"
        if not path.exists():
            data = get(entry["url"])
            if hashlib.md5(data).hexdigest() != entry["md5"]:
                raise RuntimeError(f"{path.name}: checksum mismatch")
            path.write_bytes(data)
        saved.append(path.stat().st_size)
    return name, res, sum(saved)


OUT.mkdir(parents=True, exist_ok=True)
with ThreadPoolExecutor(6) as pool:
    rows = list(pool.map(lambda kv: job(*kv), WANT.items()))
lines = ["# Texture sources", "", "All from Poly Haven, license CC0 (public domain).", ""]
lines += [f"- {n} ({r}): https://polyhaven.com/a/{n}" for n, r, _ in rows]
(OUT.parent / "SOURCES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(*(f"{n} {s / 1e6:.1f} MB" for n, _, s in rows), sep="\n")
print(f"total {sum(s for *_, s in rows) / 1e6:.0f} MB")
