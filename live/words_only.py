"""words_only.py [PLACE...] : writes world.ini again from worlds.json for places whose pictures are already packed.
What Blender measured (heading, pitch...) is kept from the old file."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "scene"), str(HERE.parent / "scene/places")]
import layout as L  # noqa: E402
import player  # noqa: E402

W = json.loads((HERE / "worlds.json").read_text(encoding="utf8"))
MEASURED = ("heading", "pitch", "half", "shift", "height", "firefar")
for place in sys.argv[1:] or W:
    file = HERE / f"data/worlds/{place}/world.ini"
    if not file.exists():
        continue
    about, old = W[place], dict(k.split("=", 1) for k in file.read_text(encoding="utf8").splitlines() if "=" in k)
    view = dict(about["view"])
    for k in MEASURED + (("firex", "firey", "firez") if old.get("firefar") == "1" else ()):
        if k in old:
            view[k] = old[k]
    if "lamp_at" in about:
        x, y, z, r = about["lamp_at"]
        u, v = L.project((x, y, z))[:2]
        view.update(lampx=round(u, 4), lampy=round(v, 4), lampr=r)
    view.update(zip(("mothx", "mothy", "mothz", "mothreach"), about.get("moth") or (about["lamp_at"][:3] + [0.3] if "lamp_at" in about else [0.3, -0.75, 2.2, 1.2])))
    lines = [f"name={about['name']}"] + [f"{k}={v}" for k, v in view.items()] + [f"place={about['place']}", f"order={about['order']}"]
    lines += [f"kind={k} {n}" for k, n in about["kinds"]] + [f"swarm={s}" for s in about.get("swarms", ())] + player.lines(place)
    file.write_text("\n".join(lines) + "\n", encoding="utf8")
    print(place, "ok")
