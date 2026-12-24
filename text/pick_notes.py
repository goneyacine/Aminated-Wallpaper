"""Collect the wall notes. Each one is cut, character for character, out of its source book.
We only say which letters to look for; vowels and spelling always come from the book itself."""
import json
import re
import sys
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOKS = {"bukhari": "Sahih al-Bukhari", "muslim": "Sahih Muslim", "tirmidhi": "Jami at-Tirmidhi", "abudawud": "Sunan Abi Dawud", "ibnmajah": "Sunan Ibn Majah"}
FILES = {**{b: f"{b}_all.json" for b in BOOKS}, "ibnmajah": "h_ibnmajah_925.json"}

# kind, book, number, letters to look for (without vowels), who said it when it is not a hadith of the Prophet
WANTED = [
    ("dhikr", "bukhari", 6406, "سبحان الله العظيم، سبحان الله وبحمده"),
    ("dhikr", "muslim", 2695, "سبحان الله والحمد لله ولا إله إلا الله والله أكبر"),
    ("dhikr", "bukhari", 6384, "لا حول ولا قوة إلا بالله"),
    ("dhikr", "bukhari", 3293, "لا إله إلا الله وحده لا شريك له له الملك وله الحمد وهو على كل شيء قدير"),
    ("dua", "ibnmajah", 925, "اللهم إني أسألك علما نافعا ورزقا طيبا وعملا متقبلا"),
    ("dua", "muslim", 2721, "اللهم إني أسألك الهدى والتقى والعفاف والغنى"),
    ("dua", "abudawud", 1522, "اللهم أعني على ذكرك وشكرك وحسن عبادتك"),
    ("dua", "muslim", 2722, "اللهم آت نفسي تقواها وزكها أنت خير من زكاها"),
    ("dua", "muslim", 2722, "اللهم إني أعوذ بك من علم لا ينفع ومن قلب لا يخشع"),
    ("dua", "bukhari", 6369, "اللهم إني أعوذ بك من الهم والحزن والعجز والكسل"),
    ("dua", "muslim", 2725, "اللهم اهدني وسددني"),
    ("dua", "tirmidhi", 2140, "يا مقلب القلوب ثبت قلبي على دينك"),
    ("dua", "tirmidhi", 3524, "يا حي يا قيوم برحمتك أستغيث"),
    ("dua", "abudawud", 1516, "رب اغفر لي وتب على إنك أنت التواب الرحيم"),
    ("dua", "muslim", 2720, "اللهم أصلح لي ديني الذي هو عصمة أمري"),
    ("dua", "bukhari", 6389, "اللهم ربنا آتنا في الدنيا حسنة وفي الآخرة حسنة وقنا عذاب النار"),
    ("hadith", "muslim", 783, "أحب الأعمال إلى الله تعالى أدومها وإن قل"),
    ("hadith", "bukhari", 6412, "نعمتان مغبون فيهما كثير من الناس الصحة والفراغ"),
    ("hadith", "bukhari", 1, "إنما الأعمال بالنيات"),
    ("hadith", "bukhari", 5027, "خيركم من تعلم القرآن وعلمه"),
    ("hadith", "muslim", 55, "الدين النصيحة"),
    ("hadith", "muslim", 223, "والصلاة نور والصدقة برهان والصبر ضياء"),
    ("hadith", "bukhari", 13, "لا يؤمن أحدكم حتى يحب لأخيه ما يحب لنفسه"),
    ("hadith", "bukhari", 6018, "ومن كان يؤمن بالله واليوم الآخر فليقل خيرا أو ليصمت"),
    ("hadith", "tirmidhi", 2516, "احفظ الله يحفظك احفظ الله تجده تجاهك"),
    ("hadith", "bukhari", 2989, "والكلمة الطيبة صدقة"),
    ("hadith", "muslim", 91, "إن الله جميل يحب الجمال"),
    ("hadith", "muslim", 2593, "إن الله رفيق يحب الرفق"),
    ("hadith", "muslim", 2664, "احرص على ما ينفعك واستعن بالله ولا تعجز"),
    ("hadith", "bukhari", 69, "يسروا ولا تعسروا وبشروا ولا تنفروا"),
    ("hadith", "tirmidhi", 1987, "اتق الله حيثما كنت"),
    ("hadith", "muslim", 1955, "إن الله كتب الإحسان على كل شيء"),
    ("hadith", "bukhari", 6416, "كن في الدنيا كأنك غريب أو عابر سبيل"),
    ("hadith", "bukhari", 71, "من يرد الله به خيرا يفقهه في الدين"),
    ("hadith", "muslim", 2588, "ما نقصت صدقة من مال"),
    ("hadith", "muslim", 2999, "عجبا لأمر المؤمن إن أمره كله خير"),
    ("hadith", "muslim", 482, "أقرب ما يكون العبد من ربه وهو ساجد فأكثروا الدعاء"),
    ("hadith", "muslim", 2626, "لا تحقرن من المعروف شيئا"),
    ("saying", "muslim", 612, "لا يستطاع العلم براحة الجسم", "Yahya ibn Abi Kathir"),
    ("saying", "tirmidhi", 2459, "حاسبوا أنفسكم قبل أن تحاسبوا", "Umar ibn al-Khattab"),
    ("saying", "bukhari", 6416, "وخذ من صحتك لمرضك ومن حياتك لموتك", "Abdullah ibn Umar"),
]
# known by everyone or from a printed book, kept from the first approved list
KEPT = {"hamd": "dhikr", "knowledge": "hadith", "days": "saying"}


def bare(c):
    """The plain letter, or nothing for vowels, marks and punctuation."""
    if unicodedata.category(c) in ("Mn", "Cf", "Po", "Pi", "Pf", "Ps", "Pe", "Pd") or c in "ـ\"":
        return ""
    return {"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ئ": "ي", "ة": "ه", "ؤ": "و"}.get(c, " " if c.isspace() else c)


def letters(text):
    """Bare letters with the place each came from. The hamza alone is ignored too: books write شيء in several ways."""
    out, at = [], []
    for i, c in enumerate(text):
        b = bare(c)
        if b and b != "ء" and not (b == " " and (not out or out[-1] == " ")):
            out.append(b), at.append(i)
    return "".join(out), at


@lru_cache
def book(name):
    return json.loads((ROOT / "text/sources" / FILES[name]).read_text("utf-8"))["hadiths"]


def clean(text):
    """Books put stray direction marks and double spaces between words. Letters and vowels stay untouched."""
    text = re.sub(r"\s+", " ", re.sub("[\u200e\u200f\"]", "", text)).strip()
    text = re.sub(r"\s+([،.])", r"\1", text)
    return text.strip(" ،.")


@lru_cache
def quick(name):
    """Every hadith of a book as bare letters, prepared once and quickly."""
    chars = {c for h in book(name) for c in h["text"]}
    table = {ord(c): ("" if bare(c) == "ء" else bare(c)) for c in chars}
    return [re.sub(" +", " ", h["text"].translate(table)) for h in book(name)]


def cut(name, number, want):
    key = letters(want)[0].strip()
    hits = []
    for h, fast in zip(book(name), quick(name)):
        if key not in fast:
            continue
        t, at = letters(h["text"])
        k = t.find(key)
        if k >= 0 and (k == 0 or t[k - 1] == " ") and (k + len(key) == len(t) or t[k + len(key)] == " "):
            end = at[k + len(key) - 1] + 1
            while end < len(h["text"]) and (unicodedata.category(h["text"][end]) == "Mn" or h["text"][end] == "ء"):
                end += 1
            hits.append((h.get("arabicnumber", h["hadithnumber"]), clean(h["text"][at[k]:end])))
    exact = [t for n, t in hits if int(float(n)) == number]
    return exact[0] if exact else None, hits


def whole_book(name):
    return [(i, cut(name, w[2], w[3])) for i, w in enumerate(WANTED) if w[1] == name]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    old = {t["id"]: t for t in json.loads((ROOT / "text/texts.json").read_text("utf-8"))}
    out, bad = [], 0
    with ProcessPoolExecutor(4) as pool:  # one book each, side by side
        names = sorted({w[1] for w in WANTED})
        found = dict(sum(pool.map(whole_book, names), []))
    for i, (kind, name, number, want, *who) in enumerate(WANTED):
        text, hits = found[i]
        if not text:
            bad += 1
            print("NOT FOUND", name, number, want, "| other numbers:", [n for n, _ in hits][:6])
            continue
        out.append({"id": f"n{i:02d}", "kind": kind, "text": text, "source": f"{BOOKS[name]} {number or 'introduction'}", "file": FILES[name], **({"by": who[0]} if who else {})})
    for k, kind in KEPT.items():
        out.append({"id": k, "kind": kind, "text": old[k]["text"], "source": old[k]["source"].split("a,")[0], "file": old[k]["file"]})
    for t in out:
        print(t["id"], t["source"], "|", t["text"])
    if bad:
        raise SystemExit(f"{bad} not found")
    (ROOT / "text/notes.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(out), "notes")
