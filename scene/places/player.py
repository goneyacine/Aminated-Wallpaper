"""Where the radio or the television of each world stands, and where its buttons are. No Blender here: the packer uses it too."""
import math
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1])]
import layout as L  # noqa: E402

TOP = L.DESK["top"]
BUTTONS = ("back", "play", "next", "quieter", "louder")
RADIO = {"w": 0.300, "h": 0.176, "d": 0.082, "buttons": 0.0265, "tall": 0.024, "screen": (-0.034, 0.140, 0.061)}  # screen: left, right, bottom. 16:9
TV = {"w": 0.470, "bar": 0.066, "tall": 0.030, "bottom": 0.108}  # heights above the table: the row of buttons, then the picture
# kind, x, y, turn, height of the ground, colours of body, front and buttons
PLAYERS = {
    "aqsa": ("radio", 1.245, 0.450, -0.36, TOP, ("tt_radio_olive", "matte_cream", "matte_cream")),
    "makkah": ("tv", 1.235, 0.480, -0.36, TOP, None), "madinah": ("tv", 1.235, 0.480, -0.36, TOP, None),
    "algiers": ("radio", 1.300, 0.430, -0.38, TOP, ("tt_radio_teal", "matte_cream", "matte_cream")),
    "tower": ("radio", 1.270, 0.410, -0.36, TOP, ("tt_radio_orange", "matte_dark", "matte_cream")),
    "cabin": ("radio", -1.010, 0.400, 0.36, TOP, ("walnut", "matte_dark", "matte_cream")),
    "desert": ("radio", 1.225, 0.390, -0.36, TOP, ("tt_radio_sand", "matte_dark", "matte_cream")),
    "lab": ("radio", -0.640, 0.725, 0.20, 0.972, ("matte_dark", "case_grey", "tt_radio_orange")),
    "ramadan": ("radio", 1.140, 0.440, -0.34, TOP, ("tt_radio_green", "matte_cream", "matte_cream")),
}

FLAGS = {"aqsa": (0.385, 0.500, 1.080, 0.270, 0.135)}  # the pole, height of the lower edge, length and height of the cloth


def frame(place):
    """Turns (right, up, toward us), measured from the middle of the foot, into a point of the room."""
    _, x, y, turn, z, _ = PLAYERS[place]
    c, s = math.cos(turn), math.sin(turn)
    return lambda u, h, o=0.0: (x + u * c + o * s, y + u * s - o * c, z + h)


def spots(place):
    """The buttons on the screen: name -> (left, top, right, bottom) from 0 to 1. The screen itself counts as `play`."""
    kind, p, out = PLAYERS[place][0], frame(place), []
    if kind == "radio":
        r, front = RADIO, RADIO["d"] / 2 + 0.006
        half, row, tall = r["w"] / 2 - 0.012, r["buttons"], r["tall"]
        a, b, low = r["screen"]
        shown = (a, low, b, low + (b - a) * 9 / 16)
    else:
        r, front = TV, 0.020
        half, row, tall = 0.150, r["bar"], r["tall"]
        shown = (-r["w"] / 2, r["bottom"], r["w"] / 2, r["bottom"] + r["w"] * 9 / 16)
    step = 2 * half / 5
    for i, name in enumerate(BUTTONS):
        u = -half + (i + 0.5) * step
        out.append((name, u - step / 2, row - tall * 0.72, u + step / 2, row + tall * 0.72))
    out.append(("play", *shown))
    boxes = []
    for name, u0, h0, u1, h1 in out:
        pts = [L.project(p(u, h, front))[:2] for u in (u0, u1) for h in (h0, h1)]
        boxes.append((name, min(q[0] for q in pts), min(q[1] for q in pts), max(q[0] for q in pts), max(q[1] for q in pts)))
    return boxes


def wave(place):
    """For world.ini: flag=left top right bottom, the cloth on the screen. The live program lets it wave."""
    if place not in FLAGS:
        return []
    x, y, z, w, h = FLAGS[place]
    a, b = L.project((x, y, z + h))[:2], L.project((x + w, y, z))[:2]
    return ["flag=" + " ".join(f"{v:.4f}" for v in (*a, *b))]


def lines(place):
    """For world.ini: button=NUMBER left top right bottom."""
    return [f"button={BUTTONS.index(n) + 1} " + " ".join(f"{v:.4f}" for v in box) for n, *box in spots(place)] + wave(place) if place in PLAYERS else []


if __name__ == "__main__":
    for q in PLAYERS:
        print(q, *(f"{n} {round((c - a) * 1920)}x{round((d - b) * 1080)} at {round(a * 1920)},{round(b * 1080)}" for n, a, b, c, d in spots(q)), sep="\n  ")
