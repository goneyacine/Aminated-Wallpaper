"""One large picture of every Arabic text, for approval before any of it enters the scene."""
import base64
import html
import json
import subprocess
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
WARSH, HAND = ROOT / "assets/fonts/warsh.ttf", ROOT / "assets/fonts/ArefRuqaa-Regular.ttf"
verses = json.loads((ROOT / "text/verses.json").read_text("utf-8"))
texts = json.loads((ROOT / "text/texts.json").read_text("utf-8"))


def check(font, text):
    have = TTFont(font).getBestCmap()
    missing = {f"U+{ord(c):04X}" for c in text if ord(c) not in have and not c.isspace()}
    assert not missing, f"{font.name} lacks {missing}"


def face(name, path):
    data = base64.b64encode(path.read_bytes()).decode()
    return f"@font-face{{font-family:{name};src:url(data:font/ttf;base64,{data})}}"


arabic = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
large, small = verses["verse_large"], verses["verse_small"]
large_text = " ".join(f"{t}\u00a0\u06dd{str(n).translate(arabic)}" for t, n in zip(large["text"], large["verses"]))
for t in (large_text, small["text"][0], large["surah"], small["surah"]):
    check(WARSH, t)
for t in texts:
    check(HAND, t["text"])


def row(where, cls, text, source):
    return (f'<section><div class="{cls}" dir="rtl" lang="ar">{html.escape(text)}</div>'
            f"<p><b>{where}</b> {html.escape(source)}</p></section>")


rows = [row("Large frame", "warsh big", large_text, "Surah Ash-Sharh, verses 5 and 6, Warsh"),
        row("Small frame", "warsh", small["text"][0], f"Surah Ta-Ha, end of verse {small['verses'][0]}, Warsh")]
rows += [row("Card", "hand", t["text"], t["source"]) for t in texts]
page = f"""<!doctype html><meta charset=utf-8><style>{face("Warsh", WARSH)}{face("Hand", HAND)}
body{{margin:0;padding:44px 70px;background:#f6efe2;color:#2a1c10;font-family:'Segoe UI'}}
h1{{font-size:26px;font-weight:600;margin:0 0 14px}} section{{border-top:1px solid #cdbb9d;padding:12px 0 10px}}
.warsh{{font:52px/1.75 Warsh}} .big{{font-size:60px}} .hand{{font:46px/1.7 Hand}}
div{{text-align:center}} p{{margin:4px 0 0;font-size:17px;color:#6a5238;text-align:center}}</style>
<h1>Rainy Desk: every Arabic text, for your approval</h1>{"".join(rows)}"""
work, out = Path(sys.argv[1]), Path(sys.argv[2])
work.mkdir(parents=True, exist_ok=True)
(work / "sheet.html").write_text(page, encoding="utf-8")
subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={work / 'edge'}",
                "--hide-scrollbars", "--window-size=1400,1560", "--virtual-time-budget=3000",
                f"--screenshot={out}", (work / "sheet.html").as_uri()], check=True, timeout=50, capture_output=True)
print(out, out.stat().st_size)
