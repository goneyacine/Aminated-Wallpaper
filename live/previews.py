"""previews.py PROGRAM ID [START] [program options] : records the small moving preview of one world for the menu.
24 frames in a sheet of 6 x 4, about three seconds, with the end melted into the beginning."""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
exe, world, start, more = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
W, H, N, STEP, w, h = 1920, 1080, 30, 4, 240, 135
run = subprocess.Popen([exe, "--world", world, "--film", start, str(N * STEP / 30), *more], stdout=subprocess.PIPE)
frames = []
for i in range(N * STEP):
    raw = run.stdout.read(W * H * 4)
    if len(raw) < W * H * 4:
        break
    if i % STEP == 0:
        frames.append(np.asarray(Image.frombuffer("RGBA", (W, H), raw, "raw", "RGBA", 0, 1).convert("RGB").resize((w, h), Image.LANCZOS), np.float32))
run.kill()
assert len(frames) >= N - 1, f"only {len(frames)} frames"
frames += frames[-1:] * (N - len(frames))
for i in range(6):  # melt
    k = (i + 1) / 7
    frames[i] = frames[i] * k + frames[24 + i] * (1 - k)
sheet = Image.new("RGB", (w * 6, h * 4))
for i in range(24):
    sheet.paste(Image.fromarray(np.clip(frames[i], 0, 255).astype(np.uint8)), (i % 6 * w, i // 6 * h))
out = HERE / f"data/previews/{world}.jpg" if world in ("desk", "pixel", "blueprint") else HERE / f"data/worlds/{world}/preview.jpg"
out.parent.mkdir(parents=True, exist_ok=True)
sheet.save(out, quality=88)
print(out.name, out.stat().st_size // 1024, "KB")
