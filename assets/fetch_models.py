"""Fetch free CC0 models from Poly Haven (1k textures) and record where they came from."""
import hashlib
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path(__file__).resolve().parent / "models"
WANT = ("fire_hydrant", "street_lamp_01", "metal_trash_can", "power_box_01", "potted_plant_01", "potted_plant_02", "potted_plant_04", "shrub_04", "shrub_sorrel_01", "concrete_cat_statue")


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "texture-fetch/1.0"}), timeout=60).read()


def job(name):
    entry = json.loads(get(f"https://api.polyhaven.com/files/{name}"))["gltf"]["1k"]["gltf"]
    folder, total = OUT / name, 0
    for rel, f in {f"{name}.gltf": entry, **entry["include"]}.items():
        path = (folder / rel).resolve()
        if folder.resolve() not in path.parents:
            raise RuntimeError(f"unexpected file path {rel}")
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            data = get(f["url"])
            if hashlib.md5(data).hexdigest() != f["md5"]:
                raise RuntimeError(f"{rel}: checksum mismatch")
            path.write_bytes(data)
        total += path.stat().st_size
    return name, total


with ThreadPoolExecutor(5) as pool:
    done = list(pool.map(job, WANT))
src = OUT.parent / "SOURCES.md"
text = src.read_text("utf-8").split("\n# Model sources")[0].rstrip()
src.write_text(text + "\n\n# Model sources\n\nFrom Poly Haven, license CC0 (public domain).\n\n" + "\n".join(f"- {n}: https://polyhaven.com/a/{n}" for n in WANT) + "\n", encoding="utf-8")
print(*(f"{n} {t / 1e6:.1f} MB" for n, t in done), sep="\n")
