"""Pictures for the two drawn styles of the desk: empty framed pages for the mushaf, and lettering with real measures for the blueprint."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scene"))
import layout as L  # noqa: E402

# ---- empty pages with a frame of our own. The real mushaf pages are never altered.
w, h, k = 840, 1200, 3
big = Image.new("RGB", (w * k, h * k), (255, 253, 247))
b = ImageDraw.Draw(big)


def ring(m, wide, color):
    b.rectangle((m * k, (m + 40) * k, (w - m) * k, (h - m - 40) * k), outline=color, width=round(wide * k))


ring(48, 3, (150, 96, 60)), ring(56, 26, (214, 186, 170)), ring(56, 2, (128, 40, 44)), ring(80, 2, (128, 40, 44)), ring(92, 1.5, (150, 96, 60))
for q in range(0, 23):
    x = (69 + q * (w - 138) / 22) * k
    for y in (109 * k, (h - 109) * k):
        b.polygon([(x, y - 9 * k), (x + 9 * k, y), (x, y + 9 * k), (x - 9 * k, y)], fill=(46, 98, 112))
        b.ellipse((x - 3 * k, y - 3 * k, x + 3 * k, y + 3 * k), fill=(226, 184, 96))
for q in range(1, 32):
    y = (109 + q * (h - 218) / 32) * k
    for x in (69 * k, (w - 69) * k):
        b.polygon([(x, y - 9 * k), (x + 9 * k, y), (x, y + 9 * k), (x - 9 * k, y)], fill=(46, 98, 112))
        b.ellipse((x - 3 * k, y - 3 * k, x + 3 * k, y + 3 * k), fill=(226, 184, 96))
out = big.resize((w, h), Image.LANCZOS)
for side in ("right", "left"):
    out.save(HERE / f"data/pages/plain_{side}.jpg", quality=90)

# ---- the blueprint: red channel is ink, green says how amber it is
S = 2
W, H = 1920 * S, 1080 * S
ink, amber, clear = (Image.new("L", (W, H)) for _ in range(3))
d, da, dc = ImageDraw.Draw(ink), ImageDraw.Draw(amber), ImageDraw.Draw(clear)  # clear: where the drawing makes room for letters


def font(size, bold=False):
    return ImageFont.truetype("C:/Windows/Fonts/" + ("consolab.ttf" if bold else "consola.ttf"), size * S)


def line(a, b, power=150, wide=1.3):
    d.line([(a[0] * S, a[1] * S), (b[0] * S, b[1] * S)], fill=power, width=round(wide * S))


def text(at, s, size=17, power=215, gold=False, anchor="lm", bold=False):
    box = d.textbbox((at[0] * S, at[1] * S), s, font(size, bold), anchor=anchor)
    dc.rectangle((box[0] - 7 * S, box[1] - 4 * S, box[2] + 7 * S, box[3] + 4 * S), fill=255)
    d.text((at[0] * S, at[1] * S), s, power, font(size, bold), anchor=anchor)
    if gold:
        da.rectangle(box, fill=255)


def at(p):
    u, v = L.project(p)[:2]
    return u * 1920, v * 1080


def measure(a, b, off, s):
    """A dimension line with ticks, moved away from the thing by `off` pixels."""
    n = 1 if off > 0 else -1
    across = abs(a[0] - b[0]) > abs(a[1] - b[1])
    a2, b2 = ((a[0], a[1] + off), (b[0], b[1] + off)) if across else ((a[0] + off, a[1]), (b[0] + off, b[1]))
    line(a2, b2, 130, 1.1)
    for p, q in ((a, a2), (b, b2)):
        t = (0, 6 * n) if across else (6 * n, 0)
        line((p[0] + t[0], p[1] + t[1]), (q[0] + t[0], q[1] + t[1]), 90, 1)
        line((q[0] - 5, q[1] + 5), (q[0] + 5, q[1] - 5), 200, 1.6)
    mid = (a2[0] + (b2[0] - a2[0]) * 0.70, a2[1] + (b2[1] - a2[1]) * 0.70)
    text((mid[0], mid[1] + (13 * n if across else 0)), s, 16, 220, anchor="mm")


def label(p, to, s):
    a = at(p)
    d.ellipse([(a[0] - 3) * S, (a[1] - 3) * S, (a[0] + 3) * S, (a[1] + 3) * S], fill=230)
    end = (to[0] + (len(s) * 9.4 if to[0] > a[0] else -len(s) * 9.4), to[1])
    line(a, to, 170, 1.2), line(to, end, 170, 1.2)
    text(((to[0] + end[0]) / 2, to[1] - 11), s, 16, 225, anchor="mm")


for k in (22, 30):
    for a, b in (((k, k), (1920 - k, k)), ((1920 - k, k), (1920 - k, 1080 - k)), ((1920 - k, 1080 - k), (k, 1080 - k)), ((k, 1080 - k), (k, k))):
        line(a, b, 120 if k == 22 else 190, 1.2 if k == 22 else 1.8)
(wx0, wx1), (wz0, wz1), y = L.WINDOW["x"], L.WINDOW["z"], L.ROOM["wall_y"]
measure(at((wx0, y, wz0)), at((wx1, y, wz0)), 46, f"WINDOW {round((wx1 - wx0) * 1000)} mm")
i = L.ITEMS
label((i["laptop"].center[0] - 0.12, i["laptop"].center[1], 0.98), (430, 505), "LAPTOP")
label((i["plc"].center[0] + 0.06, i["plc"].center[1], 0.93), (1255, 520), "COMPACT PLC")
label((i["robot_arm"].center[0], i["robot_arm"].center[1], 0.97), (205, 560), "ROBOT ARM 4 AXES")
x, y0_ = 1560, 958
dc.rectangle((x * S, y0_ * S, 1890 * S, 1050 * S), fill=255)
for a, b in (((x, y0_), (1890, y0_)), ((x, y0_), (x, 1050)), ((x, y0_ + 36), (1890, y0_ + 36)), ((1722, y0_ + 36), (1722, 1050))):
    line(a, b, 190, 1.6)
text((x + 14, y0_ + 19), "RAINY DESK  3900 x 1400 mm", 17, 240, bold=True)
text((x + 14, y0_ + 54), "SCALE 1:10", 16), text((x + 14, y0_ + 76), "SHEET 06", 16), text((1734, y0_ + 54), "ALGER 2026", 16), text((1734, y0_ + 76), "UNITS mm", 16, gold=True)
Image.merge("RGB", (ink, amber, clear)).resize((1920, 1080), Image.LANCZOS).save(HERE / "data/blueprint.png")
print("done")
