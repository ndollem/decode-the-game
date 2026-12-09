"""Short interface sounds, synthesised so no audio files have to be shipped."""
import wave

import numpy as np

RATE = 48000
EFFECT_SOUNDS = {"ring": "pop", "label": "pop", "formation": "whoosh", "zone": "whoosh",
                 "run_arrow": "whoosh", "pass_arrow": "whoosh", "distance": "whoosh",
                 "beam": "whoosh", "magnifier": "whoosh", "trail": "whoosh", "burst": "impact",
                 "slam": "impact", "endcard": "whoosh"}


def sound(name):
    seconds = {"pop": 0.09, "whoosh": 0.36, "impact": 0.7}[name]
    t = np.arange(int(RATE * seconds)) / RATE
    if name == "pop":
        return 0.28 * np.sin(2 * np.pi * (600 * t + 1700 * t * t)) * np.exp(-t * 34)
    if name == "whoosh":
        noise = np.random.default_rng(1).standard_normal(len(t))
        return 0.55 * np.convolve(noise, np.ones(24) / 24, "same") * np.sin(np.pi * t / t[-1]) ** 2
    low = np.sin(2 * np.pi * (95 * t - 35 * t * t)) * np.exp(-t * 7)
    crack = np.random.default_rng(2).standard_normal(len(t)) * np.exp(-t * 60)
    return 0.6 * low + 0.08 * crack


def events(items, gap=0.12):
    out = []
    for item in sorted(items, key=lambda i: i["start"]):
        name = EFFECT_SOUNDS[item["type"]]
        if not any(n == name and item["start"] - at < gap for at, n in out):
            out.append((item["start"], name))
    return out


def write(items, duration, path, clips=(), level=1.0):
    """`clips` are (seconds, samples) of the voice-over; `level` turns the effects down."""
    mix = np.zeros(int(RATE * duration) + 1)
    placed = [(at, level * sound(name)) for at, name in events(items)] + list(clips)
    for at, clip in placed:
        start = int(at * RATE)
        end = min(len(mix), start + len(clip))
        if end > start:
            mix[start:end] += clip[:end - start]
    mix /= max(1.0, np.abs(mix).max() / 0.9)  # overlapping sounds must not clip
    samples = (mix * 32767).astype("<i2")
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(samples.tobytes())
