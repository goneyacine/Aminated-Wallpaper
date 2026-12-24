"""make_sounds.py: prepare rain, wind, thunder and the adhan as plain WAV files."""
import subprocess
import sys
import urllib.request
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT, RATE = ROOT / "live/data/sound", 32000
OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(9)


def decode(file, channels, filters):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(file), "-af", filters, "-ac", str(channels), "-ar", str(RATE), "-f", "s16le", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, "<i2").reshape(-1, channels).astype(np.float32) / 32768


def save(name, x, peak):
    x = x / max(1e-6, np.abs(x).max()) * peak
    with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
        w.setnchannels(x.shape[1]), w.setsampwidth(2), w.setframerate(RATE)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    print(f"{name}: {len(x) / RATE:.0f} s, {x.shape[1]} channel(s)")


def level_to(x, rms):
    """Bring a steady sound to an average loudness; the few sharpest peaks are rounded off."""
    x = x * (rms / max(1e-6, np.sqrt((x ** 2).mean())))
    return np.where(np.abs(x) > 0.5, np.sign(x) * (0.5 + 0.4 * np.tanh((np.abs(x) - 0.5) / 0.4)), x)


def endless(x, seconds=4):
    """Blend the end into the beginning, so the loop has no seam."""
    n = seconds * RATE
    t = np.linspace(0, 1, n, dtype=np.float32)[:, None]
    head = x[:n] * np.sqrt(t) + x[-n:] * np.sqrt(1 - t)
    return np.concatenate([head, x[n:-n]])


def band(n, low, high, tilt):
    """Noise between two frequencies, darker with higher tilt."""
    f = np.fft.rfftfreq(n, 1 / RATE)
    spectrum = rng.normal(size=len(f)) + 1j * rng.normal(size=len(f))
    shape = np.where((f > low) & (f < high), 1 / np.maximum(f, low) ** tilt, 0)
    x = np.fft.irfft(spectrum * shape, n)
    return (x / np.abs(x).max()).astype(np.float32)


rain = ROOT / "downloads/rain/rain-ikayuka-273333.mp3"
if not rain.exists():
    rain.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request("https://cdn.freesound.org/previews/273/273333_1158384-hq.mp3", headers={"User-Agent": "sound-fetch/1.0"})
    rain.write_bytes(urllib.request.urlopen(request, timeout=60).read())
x = decode(rain, 2, "highpass=f=70,lowpass=f=9000")
block = RATE // 2  # even out loud moments: this recording has its own thunder, and ours must match the lightning
level = np.array([np.sqrt((x[i:i + block] ** 2).mean()) for i in range(0, len(x) - block, block)])
gain = np.interp(np.arange(len(x)), (np.arange(len(level)) + 0.5) * block, np.clip(np.median(level) / np.maximum(level, 1e-5), 0, 2.2))
x = level_to(endless((x * gain[:, None])[: 130 * RATE]), 0.10)
save("rain", x, float(np.abs(x).max()))

n = 48 * RATE  # wind: two moving bands that swell slowly
swell = 0.45 + 0.55 * np.clip(np.interp(np.arange(n), np.linspace(0, n, 25), rng.random(25)), 0, 1)
w = np.stack([band(n, 60, 520, 0.9) * swell + 0.22 * band(n, 420, 900, 0.4) * swell ** 3, band(n, 60, 520, 0.9) * np.roll(swell, RATE) + 0.22 * band(n, 420, 900, 0.4) * np.roll(swell, RATE) ** 3], -1)
save("wind", endless(w.astype(np.float32)), 0.42)

for k, (length, crack) in enumerate(((7.5, 0.30), (9.0, 0.10), (6.5, 0.55))):  # near and far thunder
    n = int(length * RATE)
    t = np.arange(n) / RATE
    body = np.zeros(n, np.float32)
    for _ in range(9):
        at, long = rng.uniform(0, length * 0.42), rng.uniform(0.7, 2.6)
        body += np.where(t > at, np.exp(-(t - at) / long) * np.minimum(1, (t - at) / 0.07), 0).astype(np.float32) * rng.uniform(0.3, 1)
    x = band(n, 26, 240, 1.15) * body + crack * band(n, 200, 2600, 0.7) * np.exp(-t / 0.35).astype(np.float32) * np.minimum(1, t / 0.012)
    side = np.roll(x, int(0.011 * RATE))
    save(f"thunder{k}", (np.stack([x, 0.8 * side + 0.2 * x], -1) * np.minimum(1, (length - t) / 1.5)[:, None]).astype(np.float32), 0.9)

# The adhan keeps every word and note. It is only made to sound far away: less treble and a little echo from the valley.
adhan = decode(ROOT / "downloads/adhan/adhan-ejaz215-33937.ogg", 1, "highpass=f=130,lowpass=f=3400,aecho=0.82:0.72:190|420|760:0.24|0.16|0.09,apad=pad_dur=2")
save("adhan", adhan, 0.8)
