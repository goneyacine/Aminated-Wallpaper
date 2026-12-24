"""Mushaf page n (1 to 604) as an unaltered image. Page 1 is a right-hand page."""
import io
from pathlib import Path

import pymupdf
from PIL import Image

PDF = Path(__file__).resolve().parents[1] / "downloads/mushaf-warsh/medine-warsh.pdf"
COUNT, FIRST_INDEX = 604, 3


def page_image(n, doc=None):
    if not 1 <= n <= COUNT:
        raise ValueError(f"the mushaf has pages 1 to {COUNT}, not {n}")
    doc = doc or pymupdf.open(PDF)
    xref = doc[FIRST_INDEX + n - 1].get_images()[0][0]
    return Image.open(io.BytesIO(doc.extract_image(xref)["image"])).convert("RGB")


def spread(day):
    """(right page, left page) for day 0, 1, 2... Starts again after the last pair."""
    right = (day % (COUNT // 2)) * 2 + 1
    return right, right + 1
