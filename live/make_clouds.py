"""make_clouds.py FRAMES WIDTH STEP: render the drifting storm sky, frame by frame, into one file."""
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
frames, width, step = int(sys.argv[1]), sys.argv[2], float(sys.argv[3])
out = b""
with tempfile.TemporaryDirectory() as tmp:
    for i in range(frames):
        f = Path(tmp) / "sky.hdr"
        subprocess.run([ROOT / "build/clouds.exe", f, width, str(i * step), "0.53"], check=True, capture_output=True)
        raw = f.read_bytes()
        head = raw.index(b"\n\n") + 2
        line = raw.index(b"\n", head)
        _, h, _, w = raw[head:line].split()
        px = np.frombuffer(raw, np.uint8, offset=line + 1).reshape(int(h), int(w), 4).astype(np.float32)
        b = (px[..., :3] * np.exp2(px[..., 3:] - 136)).astype(np.float16).view(np.uint16).astype(np.uint32)
        out += (((b[..., 0] >> 4) & 0x7FF) | (((b[..., 1] >> 4) & 0x7FF) << 11) | (((b[..., 2] >> 5) & 0x3FF) << 22)).tobytes()
(ROOT / "live/data/clouds.tex").write_bytes(b"RDT1" + struct.pack("<III", int(w), int(h), 26) + out)
print(frames, "frames of", int(w), "x", int(h), len(out) // 2**20, "MB")
