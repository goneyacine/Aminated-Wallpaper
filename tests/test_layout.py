"""Composition checks for the room, run without Blender."""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scene"))
import layout as L  # noqa: E402


def overlap(a, b):
    """Shared screen area of two boxes, as a share of the first box."""
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0.0
    return (w * h) / ((a[2] - a[0]) * (a[3] - a[1]))


LIGHTS = ("lamp_head", "lamp_base", "candle")
TEXTS = ("verse_large", "verse_small", "calendar", "card_dua", "card_steady", "card_knowledge", "card_time", "card_days", "card_dhikr", "card_hamd")


class Composition(unittest.TestCase):
    def cameras(self):
        return [L.CAMERA["pos"], *L.drift_positions()]

    def assertOnScreen(self, name, cam, margin=0.0):
        u0, v0, u1, v1 = L.screen_box(name, cam)
        self.assertTrue(
            u0 >= margin and v0 >= margin and u1 <= 1 - margin and v1 <= 1 - margin,
            f"{name} leaves the screen from {cam}: {(u0, v0, u1, v1)}",
        )

    def test_eight_drift_extremes(self):
        self.assertEqual(len(L.drift_positions()), 8)

    def test_quran_is_clear_of_icons_and_on_screen(self):
        for cam in self.cameras():
            self.assertOnScreen("quran", cam, 0.005)
            self.assertGreater(L.screen_box("quran", cam)[0], 0.45)

    def test_important_items_are_on_screen(self):
        for cam in self.cameras():
            for name in ("mosque", "minaret", "clock", "lamp_head", "laptop", "tablet", "mug", "dates", "pcb", "robot_arm", *TEXTS):
                self.assertOnScreen(name, cam)

    def test_quran_lies_on_the_desk_with_clear_space_around_it(self):
        (x0, y0, z0), (x1, y1, _) = L.bounds("quran")
        self.assertAlmostEqual(z0, L.DESK["top"])
        for name, item in L.ITEMS.items():
            if name == "quran" or item.kind in ("outside", "window", "frame", "shelf_islamic", "shelf_other") or L.bounds(name)[0][2] > 1.0:
                continue
            (a0, b0, _), (a1, b1, _) = L.bounds(name)
            gap = math.hypot(max(a0 - x1, x0 - a1, 0), max(b0 - y1, y0 - b1, 0))
            self.assertGreater(gap, 0.015, f"{name} touches the Quran")

    def test_loose_papers_stay_clear_of_the_quran(self):
        (x0, y0, _), (x1, y1, _) = L.bounds("quran")
        for paper in L.PAPERS:
            pts = L.paper_corners(*paper)
            for i in range(4):
                (a, b), (c, d) = pts[i], pts[(i + 1) % 4]
                for k in range(41):
                    x, y = a + (c - a) * k / 40, b + (d - b) * k / 40
                    self.assertGreater(math.hypot(max(x - x1, x0 - x, 0), max(y - y1, y0 - y, 0)), 0.015, f"paper {paper}")

    def test_nothing_above_the_quran(self):
        (x0, y0, _), (x1, y1, top) = L.bounds("quran")
        for name, item in L.ITEMS.items():
            if name == "quran" or item.kind == "outside":
                continue
            (a0, b0, _), (a1, b1, c1) = L.bounds(name)
            crosses = a0 < x1 and a1 > x0 and b0 < y1 and b1 > y0
            self.assertFalse(crosses and c1 > top, f"{name} is above the Quran")

    def test_mug_is_away_with_the_books_between(self):
        quran, mug = L.ITEMS["quran"].center, L.ITEMS["mug"].center
        self.assertGreater(math.dist(quran, mug), 0.35)
        self.assertLess(quran[0], L.ITEMS["book_pile"].center[0])
        self.assertLess(L.ITEMS["book_pile"].center[0], mug[0])

    def test_religious_books_are_higher(self):
        shelf = {k: v for k, v in L.ITEMS.items() if v.kind in ("shelf_islamic", "shelf_other")}
        lowest_islamic = min(L.bounds(k)[0][2] for k, v in shelf.items() if v.kind == "shelf_islamic")
        highest_other = max(L.bounds(k)[1][2] for k, v in shelf.items() if v.kind == "shelf_other")
        self.assertGreater(lowest_islamic, highest_other)

    def test_mosque_and_clock_are_not_hidden(self):
        for cam in self.cameras():
            for name in ("mosque", "minaret", "clock"):
                box = L.screen_box(name, cam)
                for blocker in ("quran", "book_pile", "window_post", "plant_right", "vase", "laptop", *LIGHTS, "incense"):
                    self.assertLess(overlap(box, L.screen_box(blocker, cam)), 0.10, f"{blocker} hides {name}")

    def test_lights_do_not_hide_each_other_or_the_quran(self):
        for cam in self.cameras():
            for blocker in LIGHTS:
                for name in {"quran", *LIGHTS} - {blocker}:
                    self.assertLess(overlap(L.screen_box(name, cam), L.screen_box(blocker, cam)), 0.12, (name, blocker))

    def test_nothing_covers_the_verses_or_prints(self):
        for cam in self.cameras():
            for text in TEXTS[:-1]:
                for blocker in (*LIGHTS, "plant_left", "organizer", "robot_arm", "laptop", "vase", "window_post"):
                    self.assertEqual(overlap(L.screen_box(text, cam), L.screen_box(blocker, cam)), 0, (text, blocker))

    def test_lamp_arm_never_crosses_a_text_or_the_quran(self):
        for cam in self.cameras():
            for name in (*TEXTS, "quran", "mosque", "minaret"):
                u0, v0, u1, v1 = L.screen_box(name, cam)
                for p in L.lamp_arm(200):
                    u, v, _ = L.project(p, cam)
                    self.assertFalse(u0 - 0.006 < u < u1 + 0.006 and v0 - 0.006 < v < v1 + 0.006, f"the lamp arm crosses {name}")

    def test_wall_cards_do_not_overlap_each_other(self):
        cards = [n for n, i in L.ITEMS.items() if i.kind in ("note", "frame")]
        for a in cards:
            for b in cards:
                if a != b:
                    self.assertEqual(overlap(L.screen_box(a), L.screen_box(b)), 0, (a, b))

    def test_food_and_drink_stay_away_from_the_quran(self):
        (x0, y0, _), (x1, y1, _) = L.bounds("quran")
        for name, i in L.ITEMS.items():
            if i.kind in ("food", "mug"):
                (a0, b0, _), (a1, b1, _) = L.bounds(name)
                gap = math.hypot(max(a0 - x1, x0 - a1, 0), max(b0 - y1, y0 - b1, 0))
                self.assertGreater(gap, 0.35, name)

    def test_desk_objects_do_not_collide(self):
        flat = {"glasses"}  # things may lie on or over these
        desk = [n for n, i in L.ITEMS.items() if L.DESK["top"] <= L.bounds(n)[0][2] + 1e-6 < 0.95 and i.kind not in ("note", "outside", "window")
                and n not in flat]
        for a in desk:
            for b in desk:
                if a < b:
                    (p, q), (r, t) = L.bounds(a), L.bounds(b)
                    clash = all(min(q[k], t[k]) - max(p[k], r[k]) > 0.004 for k in range(3))
                    self.assertFalse(clash, f"{a} and {b} overlap")

    def test_mosque_is_seen_through_the_glass(self):
        for cam in self.cameras():
            glass = L.screen_box("glass_right", cam)
            for name in ("mosque", "minaret"):
                self.assertGreater(overlap(L.screen_box(name, cam), glass), 0.98, name)

    def test_room_fills_the_picture(self):
        for cam in self.cameras():
            for corner in ((0, 0), (1, 0), (0, 1), (1, 1)):
                self.assertTrue(L.ray_hits_room(corner, cam), f"corner {corner} shows outside the room")


if __name__ == "__main__":
    unittest.main()
