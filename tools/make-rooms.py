#!/usr/bin/env python3
"""Generate the synthetic room impulse responses in rooms/ (stereo, 48 kHz, 32-bit float).

Each room is a few early reflections plus a decaying noise tail that gets darker with
time (soft treble, no hiss). Left and right use different noise, so the room sounds wide.
Energy is normalised to 1, so the wet gain in the filter chain sets how much room you hear.

  python3 tools/make-rooms.py
"""
import math, os, random, struct

RATE = 48000
# name: (RT60 s, length s, pre-delay ms, tail start Hz, tail end Hz, early reflections)
ROOMS = {
    "room":      (0.30, 0.45, 3,  6000, 2500, 8),
    "hall":      (1.40, 1.90, 18, 4000, 1200, 10),
    "cathedral": (3.20, 3.80, 35, 3000,  700, 14),
}


def make(rt60, length, pre_ms, f0, f1, nearly, seed):
    rng = random.Random(seed)
    n = int(length * RATE)
    pre = int(pre_ms * RATE / 1000)
    out = [0.0] * n
    lp = 0.0
    for i in range(pre, n):
        t = (i - pre) / RATE
        env = math.exp(-6.9078 * t / rt60)
        fc = f0 + (f1 - f0) * min(1.0, t / rt60)
        a = 1 - math.exp(-2 * math.pi * fc / RATE)
        lp += a * (rng.uniform(-1, 1) - lp)
        # Tail ramps in over 20 ms so the early reflections stay distinct.
        out[i] = lp * env * min(1.0, t / 0.02)
    for k in range(nearly):
        i = pre + int(rng.uniform(0.002, 0.045) * RATE)
        if i < n:
            out[i] += rng.choice((-1, 1)) * 0.6 * math.exp(-k / (nearly / 2))
    norm = math.sqrt(sum(x * x for x in out)) or 1.0
    return [x / norm for x in out]


def main():
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rooms")
    os.makedirs(here, exist_ok=True)
    for idx, (name, (rt60, length, pre, f0, f1, nearly)) in enumerate(ROOMS.items()):
        left = make(rt60, length, pre, f0, f1, nearly, 100 + idx)
        right = make(rt60, length, pre, f0, f1, nearly, 200 + idx)
        data = b"".join(struct.pack("<ff", l, r) for l, r in zip(left, right))
        hdr = b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVEfmt " + \
              struct.pack("<IHHIIHH", 16, 3, 2, RATE, RATE * 8, 8, 32) + b"data" + struct.pack("<I", len(data))
        with open(os.path.join(here, name + ".wav"), "wb") as f:
            f.write(hdr + data)
        print(name, len(left))


main()
