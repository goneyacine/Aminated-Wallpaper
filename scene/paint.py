"""paint.py IN.npz OUT.png [strength] [exposure]: run the paint pass on a render."""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
data = np.load(sys.argv[1])
light, keep = data["light"], data["keep"]
h, w = keep.shape
with tempfile.TemporaryDirectory() as tmp:
    a, b = Path(tmp) / "in.f32", Path(tmp) / "out.rgb"
    np.concatenate([light, keep[..., None]], -1).astype("<f4").tofile(a)
    subprocess.run([ROOT / "build/paint.exe", a, b, str(w), str(h), *sys.argv[3:5]], check=True)
    Image.fromarray(np.fromfile(b, np.uint8).reshape(h, w, 3)).save(sys.argv[2])
