"""Draw item names on a layout render: python scene/label.py IN OUT"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout as L  # noqa: E402

LABELS = {
    "quran": "Quran on carved stand", "lamp_head": "Desk lamp", "lantern": "Brass lantern", "calendar": "Calendar",
    "verse_large": "Large framed verse", "verse_small": "Small framed verse", "card_1": "Hadith and dua cards",
    "clock": "Clock", "mosque": "Mosque", "minaret": "Minaret", "book_pile": "Book pile", "mug": "Mug",
    "plant_right": "Plant", "misbaha": "Misbaha", "notebook_open": "Notebooks", "shelf_middle": "Islamic books",
    "shelf_low": "Other books",
}
img = Image.open(sys.argv[1]).convert("RGB")
draw, (w, h) = ImageDraw.Draw(img), img.size
font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", round(h / 45))
for name, text in LABELS.items():
    u0, v0, u1, v1 = L.screen_box(name)
    u0, u1 = max(u0, 0.004), min(u1, 0.996)
    tw = draw.textlength(text, font=font)
    x = min(max((u0 + u1) / 2 * w - tw / 2, 6), w - tw - 6)
    y = min(max(v0 * h - h / 28, 4), h - h / 24) if name != "minaret" else v0 * h - h / 22
    draw.rounded_rectangle((x - 5, y - 1, x + tw + 5, y + h / 32), 4, fill=(20, 14, 8), outline=(214, 150, 80))
    draw.text((x, y), text, font=font, fill=(255, 226, 190))
img.save(sys.argv[2])
