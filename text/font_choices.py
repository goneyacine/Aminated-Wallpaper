"""The approved notes in several Arabic fonts, side by side, so one can be chosen. font_choices.py WORKDIR OUT.png"""
import html
import json
import subprocess
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
FONTS = Path("C:/Windows/Fonts")
CHOICES = [("Now", ROOT / "assets/fonts/ArefRuqaa-Regular.ttf", 1.0, 1.45), ("A  Aldhabi", FONTS / "aldhabi.ttf", 1.75, 1.12), ("B  Arabic Typesetting", FONTS / "arabtype.ttf", 1.42, 1.05), ("C  Sakkal Majalla", FONTS / "majalla.ttf", 1.28, 1.12),
           ("D  Traditional Arabic", FONTS / "trado.ttf", 1.18, 1.2), ("E  Dubai", FONTS / "DUBAI-REGULAR.TTF", 0.90, 1.55), ("F  Andalus", FONTS / "andlso.ttf", 1.0, 1.35)]
# every text is made as large as its frame allows, so the comparison is fair
FIT = """<script>document.fonts.ready.then(()=>{for(const p of document.querySelectorAll('p')){const c=p.parentElement;let z=90;p.style.fontSize=z+'px';const r=document.createRange();r.selectNodeContents(p);while(z>14&&(p.offsetHeight>c.clientHeight*(+p.dataset.h)||p.scrollWidth>c.clientWidth-20)){z-=1;p.style.fontSize=z+'px'}}})</script>"""
texts = {t["id"]: t["text"] for t in json.loads((ROOT / "text/texts.json").read_text("utf-8"))}
show = [texts["days"], texts["dhikr"], texts["knowledge"]]
rows, faces = "", ""
for i, (name, file, size, line) in enumerate(CHOICES):
    have = TTFont(file).getBestCmap()
    missing = {f"U+{ord(c):04X}" for t in texts.values() for c in t if ord(c) not in have and not c.isspace()}
    print(name, "lacks", missing or "nothing")
    faces += f"@font-face{{font-family:F{i};src:url('{file.as_uri()}')}}"
    cards = "".join(f"<div class=card><p data-h={0.66 if name[0] == 'A' else 0.86} style='font:{34 * size:.0f}px/{line} F{i}'>{html.escape(t)}</p></div>" for t in show)
    rows += f"<section><b>{name}</b>{cards}<div class='card month'><p data-h=0.62 style='font:{52 * size:.0f}px/{line} F{i}'>ديسمبر</p></div></section>"
page = f"""<!doctype html><meta charset=utf-8><style>{faces}body{{margin:0;padding:18px 26px;background:#4b2417}}section{{display:flex;gap:18px;align-items:center;margin:0 0 16px}}
b{{width:180px;font:600 21px 'Segoe UI';color:#f6dfb8}}.card{{direction:rtl;width:330px;height:158px;background:#efe3c8;border:9px solid #17120e;display:flex;align-items:center;justify-content:center;text-align:center;color:#24180e;overflow:hidden;padding:0 12px;box-sizing:border-box}}
.month{{width:210px;color:#7a2414}}p{{margin:0}}</style>{rows}{FIT}"""
work, out = Path(sys.argv[1]), Path(sys.argv[2])
work.mkdir(parents=True, exist_ok=True)
(work / "fonts.html").write_text(page, encoding="utf-8")
subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-first-run", "--allow-file-access-from-files", f"--user-data-dir={work / 'edge'}", "--hide-scrollbars", f"--window-size=1520,{36 + 174 * len(CHOICES)}", "--virtual-time-budget=3000", f"--screenshot={out}", (work / "fonts.html").as_uri()], check=True, timeout=50, capture_output=True)
