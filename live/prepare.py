"""prepare.py WORKDIR: make the small files the live program reads (everything except the light layers)."""
import base64
import calendar
import datetime
import json
import math
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "text"))
import make_textures as T  # noqa: E402

OUT, WORK = Path(__file__).resolve().parent / "data", Path(sys.argv[1])
WORK.mkdir(parents=True, exist_ok=True)
FIRST, MONTHS = (2026, 12), 61


def noise():
    """Soft clouds of grey that repeat without a seam: wind, fog, smoke and flicker all read from this."""
    n, rng = 512, np.random.default_rng(5)

    def layer(cells):
        g = rng.random((cells, cells))
        t = np.arange(n) * cells / n
        i, f = t.astype(int), t % 1
        f = f * f * f * (f * (f * 6 - 15) + 10)
        a, b = g[np.ix_(i, i)], g[np.ix_(i, (i + 1) % cells)]
        c, d = g[np.ix_((i + 1) % cells, i)], g[np.ix_((i + 1) % cells, (i + 1) % cells)]
        return (a * (1 - f) + b * f) * (1 - f)[:, None] + (c * (1 - f) + d * f) * f[:, None]

    out = np.zeros((n, n, 4), np.uint8)
    for k in range(4):
        x = sum(layer(c) * w for c, w in ((4, 0.5), (8, 0.27), (16, 0.14), (32, 0.07), (64, 0.035)))
        x = (x - x.mean()) / x.std() * 0.19 + 0.5
        out[..., k] = np.clip(x * 255, 0, 255)
    (OUT / "noise.tex").write_bytes(b"RDT1" + struct.pack("<III", n, n, 28) + out.tobytes())


def leaf():
    n, s = 256, 4
    img = Image.new("L", (n * s, n * s), 0)
    shape = [(0, -0.55), (0.10, -0.16), (0.52, -0.28), (0.40, 0.02), (0.78, 0.34), (0.34, 0.34), (0.26, 0.52), (0, 1.0), (-0.26, 0.52), (-0.34, 0.34), (-0.78, 0.34), (-0.40, 0.02), (-0.52, -0.28), (-0.10, -0.16)]
    pts = [((0.5 + a * 0.60) * n * s, (0.5 - (b - 0.22) * 0.60) * n * s) for a, b in shape]
    d = ImageDraw.Draw(img)
    d.polygon(pts, fill=255), d.line([(0.5 * n * s, 0.9 * n * s), (0.5 * n * s, 0.5 * n * s)], fill=255, width=6 * s)
    g = img.resize((n, n), Image.LANCZOS)
    Image.merge("RGB", (g, g, g)).save(OUT / "leaf.png")
    h = Image.open(ROOT / "assets/textures/halo.png").convert("L")
    Image.merge("RGB", (h, h, h)).save(OUT / "halo.png")


# the notes' font is lighter and smaller than the numbers beside it, so its words are set larger
CALENDAR = T.STYLE.replace("font-size:104px;line-height:1.15", "font-size:150px;line-height:0.92").replace("font-weight:400;font-size:39px;padding:4px 0 10px", "font-weight:400;font-size:60px;line-height:1;padding:0 0 8px")


def months():
    """One white page per month, and where each day sits on it, measured in the browser. Three at a time."""
    (OUT / "calendar").mkdir(exist_ok=True)
    w, h, per = 900, 1130, 4
    days = np.zeros((MONTHS * 31, 4), np.float32)
    note = base64.b64encode(Path("C:/Windows/Fonts/arabtype.ttf").read_bytes()).decode()

    def block(start):
        months_here, boxes = range(start, min(MONTHS, start + per)), ""
        for k, m in enumerate(months_here):
            y, mo = (FIRST[0] * 12 + FIRST[1] - 1 + m) // 12, (FIRST[0] * 12 + FIRST[1] - 1 + m) % 12 + 1
            page = T.month_html(datetime.date(y, mo, 1)).replace("class='now'", "class=''")
            boxes += f"<div class='box cal' data-m='{m}' style='left:{k * w}px;top:0;width:{w}px;height:{h}px;background:#fff'>{page}</div>"
        js = "<script>document.fonts.ready.then(()=>{let o=[];for(const b of document.querySelectorAll('.box')){const q=b.getBoundingClientRect(),t=b.querySelector('.month').getBoundingClientRect();if(t.bottom>q.bottom||b.querySelector('table').scrollWidth>q.width)document.body.dataset.bad=b.dataset.m;for(const c of b.querySelectorAll('td b')){const r=c.getBoundingClientRect();o.push([b.dataset.m,c.textContent,((r.left+r.right)/2-q.left)/q.width,((r.top+r.bottom)/2-q.top)/q.height].join(','))}}document.body.dataset.days=o.join(';')})</script>"
        f = WORK / f"months{start}.html"
        f.write_text(f"<!doctype html><meta charset=utf-8><style>@font-face{{font-family:Hand;src:url(data:font/ttf;base64,{note})}}{CALENDAR}</style><body>{boxes}{js}", encoding="utf-8")
        base = [T.EDGE, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={WORK / f'edge{start}'}", "--hide-scrollbars", f"--window-size={w * per},{h}", "--force-device-scale-factor=0.5", "--virtual-time-budget=2000"]
        dom = subprocess.run([*base, "--dump-dom", f.as_uri()], capture_output=True, timeout=100, check=True).stdout.decode("utf-8", "replace")
        if "data-bad=" in dom:
            raise SystemExit("a month does not fit its page")
        for row in dom.split('data-days="')[1].split('"')[0].split(";"):
            m, d, x, y = row.split(",")
            days[int(m) * 31 + int(d) - 1] = (float(x), float(y), 0.052, 0)
        shot = WORK / f"months{start}.png"
        subprocess.run([*base, f"--screenshot={shot}", f.as_uri()], capture_output=True, timeout=100, check=True)
        img = Image.open(shot).convert("RGB")
        for k, m in enumerate(months_here):
            x = k * w // 2
            img.crop((x, 0, x + w // 2, h // 2)).save(OUT / f"calendar/{m:02d}.png")

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(block, range(0, MONTHS, per)))
    for m in range(MONTHS):  # every real day must have been found, and no other
        y, mo = (FIRST[0] * 12 + FIRST[1] - 1 + m) // 12, (FIRST[0] * 12 + FIRST[1] - 1 + m) % 12 + 1
        found = int((days[m * 31:m * 31 + 31, 2] > 0).sum())
        assert found == calendar.monthrange(y, mo)[1], (y, mo, found)
    return days


def thin_leaves():
    """Trees far behind the roofs need fewer, slightly larger leaves."""
    a = np.fromfile(OUT / "leaves.bin", np.float32).reshape(-1, 20)
    if (OUT / "leaves.thin").exists() and (OUT / "leaves.thin").read_text() == str(len(a)):
        return len(a)
    far = a[:, 1] > 45
    some = a[far][::2].copy()
    some[:, 3] *= 1.36
    a = np.concatenate([a[~far], some])
    a.tofile(OUT / "leaves.bin")
    (OUT / "leaves.thin").write_text(str(len(a)))
    return len(a)


def world(days):
    """Camera, lights, halos, road and wires as one plain file."""
    j = json.loads((OUT / "live.json").read_text("utf-8"))
    c, w = j["camera"], j["window"]
    box = (w["x"][0] + w["frame"], w["z"][0] + w["frame"], w["x"][1] - w["x"][0] - 2 * w["frame"], 1.98 - w["z"][0] - w["frame"])
    b = struct.pack("<3f3f3f2f2f4f", *c["pos"], *c["target"], *c["drift"], c["lens"], c["sensor"], j["wall_y"], j["street"], *box)
    for name in ("clock", "candle", "mug", "incense", "pcb"):
        b += struct.pack("<6f", *j["items"][name]["center"], *j["items"][name]["size"])

    def rows(a, width):
        a = np.array(a, np.float32).reshape(-1, width)
        return struct.pack("<I", len(a)) + a.tobytes()

    b += rows(j["lights"], 8) + rows([(*h, 0, 0, 0) for h in j["halos"]], 8) + rows([(*s, 1, 1, 0, 0, 0) for s in j["smoke"]], 8) + rows(j["road"], 3)
    pairs = []
    for line in j["wires"]:  # each point also stores how far it can swing: most in the middle
        n = len(line) - 1
        for i in range(n):
            pairs += [(*line[i], math.sin(math.pi * i / n)), (*line[i + 1], math.sin(math.pi * (i + 1) / n))]
    b += rows(pairs, 4) + rows(days, 4) + struct.pack("<3i", *FIRST, MONTHS)
    (OUT / "live.bin").write_bytes(b)


def pages():
    """All 604 mushaf pages, only made smaller."""
    import pymupdf
    import mushaf_pages as M

    folder = OUT / "pages"
    folder.mkdir(exist_ok=True)
    doc = pymupdf.open(M.PDF)
    for n in range(1, M.COUNT + 1):
        f = folder / f"{n:03d}.jpg"
        if not f.exists():
            M.page_image(n, doc).resize((840, 1200), Image.LANCZOS).save(f, quality=88, subsampling=0)


if __name__ == "__main__":
    if "pages" in sys.argv[2:]:
        pages()
        print(len(list((OUT / "pages").glob("*.jpg"))), "pages")
    else:
        world(months())
        print("live files ready,", thin_leaves(), "leaves")
