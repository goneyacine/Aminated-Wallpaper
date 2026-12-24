"""The brush pass must never touch anything with text on it."""
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

EXE = Path(__file__).resolve().parents[1] / "build/paint.exe"
W, H = 320, 180


def paint(light, keep, strength):
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp) / "in.f32", Path(tmp) / "out.rgb"
        np.concatenate([light, keep[..., None]], -1).astype("<f4").tofile(a)
        subprocess.run([EXE, a, b, str(W), str(H), str(strength), "1"], check=True)
        return np.fromfile(b, np.uint8).reshape(H, W, 3).astype(int)


class Paint(unittest.TestCase):
    def setUp(self):
        self.light = np.random.default_rng(1).random((H, W, 3), np.float32) * 0.5
        self.keep = np.zeros((H, W), np.float32)
        self.keep[60:120, 100:220] = 1

    def test_text_areas_get_no_brush_strokes(self):
        with_strokes, without = paint(self.light, self.keep, 0.85), paint(self.light, self.keep, 0)
        inside = self.keep > 0
        self.assertLessEqual(np.abs(with_strokes - without)[inside].max(), 1)
        self.assertGreater(np.abs(with_strokes - without)[~inside].mean(), 5)

    def test_bad_values_do_not_spread(self):
        self.light[10, 10] = 5000
        out = paint(self.light, self.keep, 0.85)
        self.assertLess(out[150:, 250:].mean(), 250)


if __name__ == "__main__":
    unittest.main()
