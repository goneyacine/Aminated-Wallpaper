"""Pictures of every wall text. make_notes.py WORKDIR sheet OUT.png | make_notes.py WORKDIR live
Long texts go to the four wide frames, short ones to the small frames. Each text is made as large as its paper allows."""
import base64
import html
import json
import re
import struct
import subprocess
import sys
import unicodedata
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
NOTE_FONT, WARSH = Path("C:/Windows/Fonts/arabtype.ttf"), ROOT / "assets/fonts/warsh.ttf"
SIZES = {"wide": (768, 320), "small": (624, 400), "verse_large": (1024, 409), "verse_small": (448, 704)}  # the shape of the paper in each kind of frame
AR = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
FIT = """<script>document.fonts.ready.then(()=>{let bad=[];for(const p of document.querySelectorAll('.fit')){const c=p.parentElement;let z=+p.dataset.max;const h=c.clientHeight*(+p.dataset.h);
p.style.fontSize=z+'px';while(z>12&&(p.offsetHeight>h||p.scrollWidth>p.clientWidth+1)){z-=1;p.style.fontSize=z+'px'}if(z<=12)bad.push(p.textContent)}document.body.dataset.done=bad.length?'BAD '+bad.join('|'):'fits'})</script>"""


def letters(t):
    return sum(1 for c in t if unicodedata.category(c) == "Lo")


def approved():
    """Exactly the texts the user has said yes to. Nothing else may reach the wall."""
    return set(json.loads((ROOT / "text/approved.json").read_text("utf-8")))


def notes(only=None):
    all_notes = [t for t in json.loads((ROOT / "text/notes.json").read_text("utf-8")) if only is None or t["text"] in only]
    return {"wide": [t for t in all_notes if letters(t["text"]) > 25], "small": [t for t in all_notes if letters(t["text"]) <= 25]}


def frames(only=None):
    return {k: [t for t in v if only is None or " / ".join(t["text"]) in only] for k, v in json.loads((ROOT / "text/frames.json").read_text("utf-8")).items()}


def verse_html(v, mark=True):
    """Verse numbers are shown only where the whole verse is shown."""
    numbered = mark and not v["part_of_verse"]
    return "<br>".join(html.escape(t) + (f"\u00a0\u06dd{str(n).translate(AR)}" if numbered else "") for t, n in zip(v["text"], v["verses"]))


def face(name, path):
    return f"@font-face{{font-family:{name};src:url(data:font/ttf;base64,{base64.b64encode(path.read_bytes()).decode()})}}"


def paper(kind, body, big):
    font, line, top, fill = ("Warsh", 1.55, 300, 0.92) if kind.startswith("verse") else ("Note", 1.06, 300, 0.84)
    return f"<p class=fit data-max={top} data-h={fill} style='font-family:{font};line-height:{line};{'white-space:nowrap' if '<br>' in body else ''}'>{body}</p>"


def browse(work, page, size, shot):
    work.mkdir(parents=True, exist_ok=True)
    f = work / "notes.html"
    f.write_text(page, encoding="utf-8")
    base = [EDGE, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={work / 'edge'}", "--hide-scrollbars", f"--window-size={size[0]},{size[1]}", "--virtual-time-budget=6000"]
    dom = subprocess.run([*base, "--dump-dom", f.as_uri()], capture_output=True, timeout=100, check=True).stdout.decode("utf-8", "replace")
    state = re.search(r'data-done="([^"]*)"', dom)
    if not state or state.group(1) != "fits":
        raise SystemExit(f"text does not fit: {state and state.group(1)}")
    subprocess.run([*base, f"--screenshot={shot}", f.as_uri()], capture_output=True, timeout=100, check=True)


STYLE = "*{box-sizing:border-box}body{margin:0}p{margin:0;width:90%;direction:rtl;text-align:center;text-wrap:balance}.box{display:flex;align-items:center;justify-content:center;overflow:hidden}"


def sheet(work, out, part):
    """Everything to read through, for the user's approval: the verses, then the notes."""
    cream, dark, scale = "#efe3c8", "#24180e", {"wide": 0.55, "small": 0.55, "verse_large": 0.56, "verse_small": 0.42}
    body, n = "", 1

    def group(title, kind, items):
        nonlocal body, n
        w, h = (round(v * scale[kind]) for v in SIZES[kind])
        body += f"<h2>{title}</h2><div class=row>"
        for text, source in items:
            body += f"<figure><div class=box style='width:{w}px;height:{h}px;background:{cream};color:{dark};outline:8px solid #17120e'>{text}</div><figcaption><b>{n}</b> {html.escape(source)}</figcaption></figure>"
            n += 1
        body += "</div>"

    f, t = frames(), notes()
    where = lambda v: f"{v['english']} {'-'.join(map(str, v['verses']))}{' (part)' if v['part_of_verse'] else ''}"  # noqa: E731
    n = 1 if part == "verses" else len(f["large"]) + len(f["small"]) + 1
    if part == "verses":
        group("Large verse frame, one each day (Warsh numbers)", "verse_large", [(paper("verse_large", verse_html(v), True), where(v)) for v in f["large"]])
        group("Small verse frame, one each day", "verse_small", [(paper("verse_small", verse_html(v), True), where(v)) for v in f["small"]])
    for kind, title in () if part == "verses" else (("wide", "Four wide frames, longer notes"), ("small", "Three small frames, short notes")):
        group(title, kind, [(paper(kind, html.escape(v["text"]), True), v["source"] + (f", {v['by']}" if "by" in v else "")) for v in t[kind]])
    page = f"""<!doctype html><meta charset=utf-8><style>{STYLE}{face('Warsh', WARSH)}{face('Note', NOTE_FONT)}body{{background:#4b2417;padding:14px 26px;font-family:'Segoe UI';color:#f6dfb8}}
h2{{font-size:23px;margin:22px 0 12px;font-weight:600}}.row{{display:flex;flex-wrap:wrap;gap:20px 26px}}figure{{margin:8px}}figcaption{{font-size:15px;margin-top:14px;max-width:560px}}</style><body>{body}{FIT}"""
    browse(work, page, (1920, 4200), out)
    img = np.asarray(Image.open(out).convert("RGB")).astype(int)
    used = np.nonzero(np.abs(img - img[-1, 0]).max(2).max(1) > 8)[0].max()
    Image.open(out).crop((0, 0, 1920, min(img.shape[0], used + 24))).save(out)
    if used > img.shape[0] - 4:
        raise SystemExit("the page is too short")
    print(part, "up to number", n - 1, Image.open(out).size)


def live(work):
    """One file per kind of frame for the live program: ink coverage, one slice per text, with smaller copies for a clean view from afar."""
    yes = approved()
    f, t = frames(yes), notes(yes)
    if len(t["wide"]) < 4 or len(t["small"]) < 3 or not f["large"] or not f["small"]:
        raise SystemExit("too few approved texts to fill the frames")
    kinds = {"verse_large": [verse_html(v) for v in f["large"]], "verse_small": [verse_html(v) for v in f["small"]], **{k: [html.escape(v["text"]) for v in t[k]] for k in ("wide", "small")}}
    for kind, items in kinds.items():
        w, h = SIZES[kind]
        across = 4
        boxes = "".join(f"<div class=box style='position:absolute;left:{i % across * w}px;top:{i // across * h}px;width:{w}px;height:{h}px'>{paper(kind, b, True)}</div>" for i, b in enumerate(items))
        rows = (len(items) + across - 1) // across
        shot = work / f"{kind}.png"
        browse(work, f"<!doctype html><meta charset=utf-8><style>{STYLE}{face('Warsh', WARSH)}{face('Note', NOTE_FONT)}body{{background:#fff;color:#000}}</style><body>{boxes}{FIT}", (w * across, h * rows), shot)
        img = np.asarray(Image.open(shot).convert("L"))
        slices = [255 - img[i // across * h:i // across * h + h, i % across * w:i % across * w + w] for i in range(len(items))]
        for i, s in enumerate(slices):
            edge = max(s[:3].max(), s[-3:].max(), s[:, :3].max(), s[:, -3:].max())
            if edge > 40 or s.max() < 200:
                raise SystemExit(f"{kind} {i}: letters touch the edge or the paper is empty")
        with open(ROOT / f"{sys.argv[3]}/data/notes_{kind}.bin", "wb") as o:
            o.write(b"RDN1" + struct.pack("<III", w, h, len(slices)))
            for s in slices:
                o.write(s.tobytes())
        print(kind, len(slices))


if __name__ == "__main__":
    work = Path(sys.argv[1])
    if sys.argv[2] == "sheet":
        for part in ("verses", "notes"):
            sheet(work, Path(sys.argv[3]).with_name(f"wall-{part}-to-approve.png"), part)
    else:
        live(work)
