"""The verses for the two verse frames, copied word for word out of the certified Warsh document. Verse numbers are those of Warsh."""
import json
import sys
from pathlib import Path

from extract_verses import surahs

ROOT = Path(__file__).resolve().parents[1]
# English name, surah number, then for each verse: number, first word, last word (None: to the end)
LARGE = [("Ash-Sharh", 94, (5, 0, None), (6, 0, None)), ("Ar-Ra'd", 13, (29, 6, None)), ("Al-Baqarah", 2, (285, 0, 6)), ("At-Talaq", 65, (3, 5, 11)), ("Al-Baqarah", 2, (151, 0, None)),
         ("Ta-Ha", 20, (24, 1, None), (25, 0, None)), ("Az-Zumar", 39, (50, 6, 11)), ("Ad-Duha", 93, (5, 0, None)), ("At-Talaq", 65, (2, -6, None), (3, 0, 5))]
SMALL = [("Ta-Ha", 20, (111, -4, None)), ("Hud", 11, (88, 27, 31)), ("Ibrahim", 14, (9, 3, 6)), ("Al-Baqarah", 2, (152, -4, None)), ("Aal Imran", 3, (173, -4, None)),
         ("Al-Hadid", 57, (4, -9, -4)), ("An-Nahl", 16, (127, 0, 5)), ("Al-Alaq", 96, (1, 0, None)), ("Ad-Duha", 93, (11, 0, None))]


def take(entry):
    english, number, *parts = entry
    name = list(surahs())[number - 1]
    text = [" ".join(surahs()[name][v].split()[a:b]) for v, a, b in parts]
    whole = all(t == " ".join(surahs()[name][v].split()) for t, (v, _, _) in zip(text, parts))
    return {"surah": name, "english": english, "number": number, "verses": [v for v, _, _ in parts], "text": text, "part_of_verse": not whole}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    out = {"large": [take(e) for e in LARGE], "small": [take(e) for e in SMALL]}
    for k, v in out.items():
        for i, t in enumerate(v):
            print(k, i, t["english"], t["verses"], "part" if t["part_of_verse"] else "whole", "|", " / ".join(t["text"]))
    (ROOT / "text/frames.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
