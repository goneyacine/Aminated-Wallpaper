"""view_hdr.py IN.hdr OUT.png [exposure]"""
import sys
import numpy as np
from PIL import Image
raw = open(sys.argv[1], "rb").read()
head = raw.index(b"\n\n") + 2
line = raw.index(b"\n", head)
_, h, _, w = raw[head:line].split()
px = np.frombuffer(raw, np.uint8, offset=line + 1).reshape(int(h), int(w), 4).astype(np.float32)
c = px[..., :3] * np.exp2(px[..., 3:] - 136) * float(sys.argv[3] if len(sys.argv) > 3 else 1)
Image.fromarray((np.clip(1 - np.exp(-c), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(sys.argv[2])
