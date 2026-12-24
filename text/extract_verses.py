"""Copy the framed verses, character for character, out of the certified Warsh document."""
import hashlib
import json
import re
import sys
from functools import lru_cache
from pathlib import Path

import docx

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "downloads/warsh-font/files/warsh-3.0/KFGQPC Warsh V30.docx"
MARK = re.compile("\u06dd([\u0660-\u0669]+)")
DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


@lru_cache
def surahs():
    """Surah name -> {verse number: exact text}, using the document's own verse marks."""
    found, name = {}, None
    for p in docx.Document(DOC).paragraphs:
        text = p.text.replace("\n", "")
        if text.startswith("سُورَةُ") and not MARK.search(text):
            name = text.strip()
            found[name] = {}
        elif name and MARK.search(text):
            start = 0
            for m in MARK.finditer(text):
                found[name][int(m.group(1).translate(DIGITS))] = text[start:m.start()].strip(" \xa0")
                start = m.end()
    return found


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    s = surahs()
    names = list(s)
    print(len(s), "surahs,", sum(len(v) for v in s.values()), "verses")
    sharh, taha = names[93], names[19]
    n = next(k for k, v in s[taha].items() if "زِدْنِ" in v)
    whole = s[taha][n]
    part = whole[whole.rindex("وَقُل"):]
    out = {
        "document_sha256": hashlib.sha256(DOC.read_bytes()).hexdigest(),
        "verse_large": {"surah": sharh, "verses": [5, 6], "text": [s[sharh][5], s[sharh][6]]},
        "verse_small": {"surah": taha, "verses": [n], "text": [part], "part_of_verse": True},
    }
    (ROOT / "text/verses.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print("whole verse:", whole)
