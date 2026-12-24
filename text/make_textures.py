"""Turn the approved texts into pictures for the frames, cards, calendar and book spines.
make_textures.py WORKDIR [YYYY-MM-DD]"""
import base64
import calendar
import datetime
import html
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scene"))
sys.path.insert(0, str(ROOT / "text"))
import layout as L  # noqa: E402
import mushaf_pages  # noqa: E402

EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
OUT = ROOT / "assets/textures/text"
MONTHS = "جانفي فيفري مارس أفريل ماي جوان جويلية أوت سبتمبر أكتوبر نوفمبر ديسمبر".split()  # as said in Algeria
DAYS = "أحد إثنين ثلاثاء أربعاء خميس جمعة سبت".split()
ISLAMIC = ["صحيح البخاري", "صحيح مسلم", "الموطأ", "رياض الصالحين", "تفسير ابن كثير", "الرحيق المختوم", "زاد المعاد", "الأربعون النووية", "حصن المسلم"]
OTHER = ["Sapiens", "Homo Deus", "Atomic Habits", "The Innovator's Dilemma", "Embedded Systems", "Digital Electronics", "Control Engineering", "Robotics"]
AR = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def face(name, file):
    data = base64.b64encode((ROOT / "assets/fonts" / file).read_bytes()).decode()
    return f"@font-face{{font-family:{name};src:url(data:font/ttf;base64,{data})}}"


def month_html(day):
    weeks = calendar.Calendar(firstweekday=6).monthdayscalendar(day.year, day.month)
    head = "".join(f"<th>{d}</th>" for d in DAYS)
    rows = "".join("<tr>" + "".join(f"<td class='{'now' if n == day.day else ''}'>{'<b>' + str(n) + '</b>' if n else ''}</td>" for n in w) + "</tr>" for w in weeks)
    return f"<div class=month><h2>{MONTHS[day.month - 1]} <span>{day.year}</span></h2><table dir=rtl><tr>{head}</tr>{rows}</table></div>"


def pieces(day):
    """name -> (width, height, html, css class)"""
    verses, texts = json.loads((ROOT / "text/verses.json").read_text("utf-8")), json.loads((ROOT / "text/texts.json").read_text("utf-8"))
    big, small, out = verses["verse_large"], verses["verse_small"], {}
    mark = lambda n: "\u00a0\u06dd" + str(n).translate(AR)  # noqa: E731
    lines = "<br>".join(html.escape(t + mark(n)) for t, n in zip(big["text"], big["verses"]))
    out["verse_large"] = (1600, 639, f"<div class='inner'><p style='font-size:160px'>{lines}</p></div>", "verse")
    out["verse_small"] = (560, 880, f"<div class='inner'><p style='font-size:118px'>{html.escape(small['text'][0])}</p></div>", "verse")
    sizes = {"dhikr": 100, "hamd": 168, "dua": 78, "knowledge": 92, "steady": 88, "time": 98, "days": 108}
    for t in texts:
        _, (sx, _, sz) = L.ITEMS["card_" + t["id"]].center, L.ITEMS["card_" + t["id"]].size
        inner = 0.0165 * 2
        out["card_" + t["id"]] = (640, round(640 * (sz - inner) / (sx - inner)), f"<p style='font-size:{sizes[t['id']]}px'>{html.escape(t['text'])}</p>", "card")
    out["calendar"] = (900, 1130, month_html(day), "cal")
    for i, t in enumerate(ISLAMIC):
        out[f"spine_ar_{i}"] = (512, 176, f"<p>{t}</p>", "spine ar")
    for i, t in enumerate(OTHER):
        out[f"spine_en_{i}"] = (768, 128, f"<p style='font-size:{min(92, 1220 // len(t))}px'>{t}</p>", "spine en")
    return out


STYLE = """body{margin:0;background:transparent}.box{position:absolute;overflow:hidden;box-sizing:border-box;display:flex;align-items:center;justify-content:center;text-align:center}
p{margin:0}.verse{direction:rtl;font-family:Warsh;color:#1d130b;background:#efe3c8}.verse p{line-height:1.62;white-space:normal}
.inner{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;padding:0 26px}
.card{direction:rtl;font-family:Hand;color:#24180e;padding:14px 30px;background:#efe3c8}.card p{line-height:1.42}
.cal{font-family:Hand;color:#2b2018;background:#efe3c8;align-items:flex-start}.month{width:93%;padding-top:58px}.month h2{direction:rtl;margin:0 0 14px;font-size:104px;line-height:1.15;color:#7a2414;font-weight:400}
.month h2 span{font-family:Georgia,serif;font-size:62px;color:#2b2018}table{width:100%;border-collapse:collapse;table-layout:fixed}th{font-weight:400;font-size:39px;padding:4px 0 10px;color:#7a2414;border-bottom:4px solid #7a2414}
td{height:132px;font-family:Georgia,serif;font-size:58px;border-bottom:2px solid #c3b18c}.now b{display:inline-block;width:88px;line-height:88px;border-radius:50%;background:#7a2414;color:#f3e6c8}td b{font-weight:400}
.spine{color:#fff}.ar p{font-family:Hand;font-size:80px;line-height:1.5;padding-top:14px}.en p{font-family:Georgia,serif;letter-spacing:3px;white-space:nowrap}"""


def main(work, day):
    OUT.mkdir(parents=True, exist_ok=True)
    items, x, y, row, place, wide = pieces(day), 0, 0, 0, {}, 2700
    for name, (w, h, _, _) in items.items():
        if x + w > wide:
            x, y, row = 0, y + row + 10, 0
        place[name] = (x, y, w, h)
        x, row = x + w + 10, max(row, h)
    tall = y + row + 10
    boxes = "".join(f"<div class='box {c}' style='left:{place[n][0]}px;top:{place[n][1]}px;width:{w}px;height:{h}px'>{t}</div>" for n, (w, h, t, c) in items.items())
    # anything too big for its box turns the page title red, and we stop
    check = "<script>document.fonts.ready.then(()=>{for(const b of document.querySelectorAll('.box')){const p=b.querySelector('p,.month'),r=p.getBoundingClientRect(),q=(b.querySelector('.inner')||b).getBoundingClientRect();if(r.height>q.height+1||r.width>q.width+1||p.scrollWidth>p.clientWidth+1)document.body.dataset.bad=(document.body.dataset.bad||'')+' '+p.textContent.slice(0,24)}})</script>"
    page = work / "texts.html"
    page.write_text(f"<!doctype html><meta charset=utf-8><style>{face('Warsh', 'warsh.ttf')}{face('Hand', 'ArefRuqaa-Regular.ttf')}{STYLE}</style><body>{boxes}{check}", encoding="utf-8")
    base = [EDGE, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={work / 'edge'}", "--hide-scrollbars", f"--window-size={wide},{tall}", "--virtual-time-budget=4000"]
    dom = subprocess.run([*base, "--dump-dom", page.as_uri()], capture_output=True, timeout=50, check=True).stdout.decode("utf-8", "replace")
    if "data-bad=" in dom:
        raise SystemExit("text does not fit: " + dom.split('data-bad="')[1].split('"')[0])
    shot = work / "texts.png"
    subprocess.run([*base, "--default-background-color=00000000", f"--screenshot={shot}", page.as_uri()], capture_output=True, timeout=50, check=True)
    img = Image.open(shot).convert("RGBA")
    for name, (x, y, w, h) in place.items():
        part = img.crop((x, y, x + w, y + h))
        if name.startswith(("card_", "spine_", "verse_")):  # no letter may touch the edge
            box = part.getchannel("A").getbbox() if name.startswith("spine_") else part.convert("L").point(lambda v: 255 if v < 150 else 0).getbbox()
            if not box or min(box[0], box[1], w - box[2], h - box[3]) < 3:
                raise SystemExit(f"letters are cut off in {name}: {box} in {(w, h)}")
        part.save(OUT / f"{name}.png")
    right, left = mushaf_pages.spread(0)
    mushaf_pages.page_image(right).save(OUT / "mushaf_right.png")
    mushaf_pages.page_image(left).save(OUT / "mushaf_left.png")
    sheet = Image.new("RGB", (img.width // 2, img.height // 2), (120, 78, 40))
    small = img.resize(sheet.size, Image.LANCZOS)
    sheet.paste(small, (0, 0), small)
    sheet.save(ROOT / "out/text-textures.png")
    print(len(place), "pictures, mushaf pages", right, "and", left)


if __name__ == "__main__":
    work = Path(sys.argv[1])
    work.mkdir(parents=True, exist_ok=True)
    main(work, datetime.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else datetime.date.today())
