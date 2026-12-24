"""Religious text must match its source exactly."""
import json
import re
import sys
import unicodedata
import unittest
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "text"))
import extract_verses  # noqa: E402
import mushaf_pages as M  # noqa: E402


def plain(t):
    """Ignore punctuation, spacing and mark storage order. Letters and vowel marks must match."""
    t = unicodedata.normalize("NFC", t)
    return re.sub(r"\s+", " ", re.sub("[\u200e\u200f،.\"ـ]", " ", t)).strip()


@lru_cache
def source(name):
    return [plain(h["text"]) for h in json.loads((ROOT / "text/sources" / name).read_text("utf-8"))["hadiths"]]


@lru_cache
def numbered(name):
    return [(int(float(h.get("arabicnumber", h["hadithnumber"]))), plain(h["text"])) for h in json.loads((ROOT / "text/sources" / name).read_text("utf-8"))["hadiths"]]


class Text(unittest.TestCase):
    def test_framed_verses_match_the_certified_document(self):
        surahs, saved = extract_verses.surahs(), json.loads((ROOT / "text/verses.json").read_text("utf-8"))
        self.assertEqual((len(surahs), sum(map(len, surahs.values()))), (114, 6214))
        large, small = saved["verse_large"], saved["verse_small"]
        self.assertEqual(large["text"], [surahs[large["surah"]][n] for n in large["verses"]])
        self.assertTrue(surahs[small["surah"]][small["verses"][0]].endswith(small["text"][0]))

    def test_other_texts_match_their_sources(self):
        for t in json.loads((ROOT / "text/texts.json").read_text("utf-8")):
            if t["file"]:
                self.assertTrue(any(plain(t["text"]) in h for h in source(t["file"])), t["id"])

    def test_frame_verses_are_whole_phrases(self):
        """Taken from the certified document, beginning and ending where the meaning does."""
        import pick_verses
        saved = json.loads((ROOT / "text/frames.json").read_text("utf-8"))
        self.assertEqual(saved, {"large": [pick_verses.take(e) for e in pick_verses.LARGE], "small": [pick_verses.take(e) for e in pick_verses.SMALL]})
        self.assertEqual(saved["large"][0]["text"], json.loads((ROOT / "text/verses.json").read_text("utf-8"))["verse_large"]["text"])
        self.assertEqual(saved["small"][0]["text"], json.loads((ROOT / "text/verses.json").read_text("utf-8"))["verse_small"]["text"])
        letters = lambda t: re.sub("[^\u0621-\u064a\u06d2]", "", t)  # noqa: E731
        ends = {"large": ("فإن يسرا", "ألا قلوب", "لا وسعها", "ومن حسبه", "فاذكرون تكفرون", "رب أمر", "لا لله", "ولسوف فترض", "ومن يحتسب"),
                "small": ("وقل علما", "وما بالله", "لئن لأزيدنكم", "إن صبرين", "حسبنا وكيل", "وهو كنتم", "واصبر بالله", "قرأ خلق", "وأما فحدث")}
        for k, want in ends.items():
            for t, pair in zip(saved[k], want):
                first, last = pair.split()
                words = " ".join(t["text"]).split()
                self.assertTrue(letters(words[0]).startswith(first), (k, t["text"], letters(words[0])))
                self.assertIn(last, letters(words[-1]), (k, t["text"]))

    def test_wall_notes_match_their_books(self):
        """Letters and vowels as printed, and never half a word at either end."""
        notes = json.loads((ROOT / "text/notes.json").read_text("utf-8"))
        self.assertGreaterEqual(len(notes), 40)
        self.assertEqual(len({t["text"] for t in notes}), len(notes))
        for t in notes:
            if not t["file"]:
                self.assertIn(t["id"], ("hamd", "days"))
                continue
            number = int(re.search(r"\d+$", t["source"]).group())
            at = [(h, h.find(plain(t["text"]))) for n, h in numbered(t["file"]) if n == number]
            at = [(h, k) for h, k in at if k >= 0]
            self.assertTrue(at, t["id"])
            if t["id"] != "knowledge":  # approved earlier without the "and" that joins it to the sentence before
                self.assertTrue(any((k == 0 or h[k - 1] == " ") and h[k + len(plain(t["text"])):][:1] in ("", " ") for h, k in at), t["id"])

    def test_spreads_cover_the_mushaf_once(self):
        pages = [p for d in range(302) for p in M.spread(d)]
        self.assertEqual(pages, list(range(1, 605)))
        self.assertEqual(M.spread(302), (1, 2))

    def test_page_images(self):
        import pymupdf
        doc = pymupdf.open(M.PDF)
        for n in (1, 2, 303, 604):
            self.assertEqual(M.page_image(n, doc).size, (1531, 2188))
        for bad in (0, 605):
            with self.assertRaises(ValueError):
                M.page_image(bad, doc)


if __name__ == "__main__":
    unittest.main()
