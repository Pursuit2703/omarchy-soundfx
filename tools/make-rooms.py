#!/usr/bin/env python3
"""Generate the synthetic room impulse responses and the rear decorrelator in rooms/ (stereo, 48 kHz, 32-bit float).

Each room is a few early reflections plus a decaying noise tail that gets darker with
time (soft treble, no hiss). Left and right use different noise, so the room sounds wide.
Energy is normalised to 1, so the wet gain in the filter chain sets how much room you hear.

  python3 tools/make-rooms.py
"""
import math, os, random, struct

RATE = 48000
# name: (RT60 s, length s, pre-delay ms, tail start Hz, tail end Hz, early reflections)
# Every IR is 0.35 s on purpose: long convolvers made filter-chain blow its real-time CPU
# budget when a stream started (the kernel SIGKILLs it, the sink vanishes and browsers pause).
# Hall and Church get their long tail from cheap delay taps in the filter chain instead.
ROOMS = {
    "room":      (0.30, 0.35, 3,  6000, 2500, 8),
    "hall":      (1.00, 0.35, 18, 4000, 1200, 10),
    "cathedral": (1.80, 0.35, 35, 3000,  700, 14),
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
    # Fade the last 20% out so a tail cut shorter than its RT60 does not end in a click.
    fade = int(n * 0.2)
    for j in range(fade):
        out[n - fade + j] *= 0.5 * (1 + math.cos(math.pi * j / fade))
    norm = math.sqrt(sum(x * x for x in out)) or 1.0
    return [x / norm for x in out]


def decorrelator(seed, n=480):
    """Random-phase all-pass FIR (10 ms): flat magnitude, so it changes phase but not tone."""
    rng = random.Random(seed)
    ph = [0.0] + [rng.uniform(-math.pi, math.pi) for _ in range(n // 2 - 1)] + [0.0]
    out = []
    for t in range(n):
        v = 1.0 + (1.0 if t % 2 == 0 else -1.0)  # DC and Nyquist bins (phase 0, magnitude 1)
        for k in range(1, n // 2):
            v += 2 * math.cos(2 * math.pi * k * t / n + ph[k])
        out.append(v / n)
    return out


def write_wav(path, left, right):
    data = b"".join(struct.pack("<ff", l, r) for l, r in zip(left, right))
    hdr = b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVEfmt " + \
          struct.pack("<IHHIIHH", 16, 3, 2, RATE, RATE * 8, 8, 32) + b"data" + struct.pack("<I", len(data))
    with open(path, "wb") as f:
        f.write(hdr + data)


def main():
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rooms")
    os.makedirs(here, exist_ok=True)
    for idx, (name, (rt60, length, pre, f0, f1, nearly)) in enumerate(ROOMS.items()):
        left = make(rt60, length, pre, f0, f1, nearly, 100 + idx)
        right = make(rt60, length, pre, f0, f1, nearly, 200 + idx)
        write_wav(os.path.join(here, name + ".wav"), left, right)
        print(name, len(left))
    write_wav(os.path.join(here, "decor.wav"), decorrelator(11), decorrelator(22))
    print("decor 480")


main()
