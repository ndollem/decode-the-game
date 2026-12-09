"""Beats of the edit map to source frame numbers, one per output frame."""
import math


def _frames(beat, fps, minimum):
    """(source frames, output offset where speech stretches the beat, frames added for it)."""
    first = round(beat["in"] * fps)
    span = max(0, round(beat.get("out", beat["in"]) * fps) - first)
    speed = beat.get("speed", 1.0)
    if span:
        count = max(1, round(span / speed))
        frames = [first + min(span - 1, int(i * speed + 1e-9)) for i in range(count)]
    else:
        frames = [first]
    authored = max(0, round(beat.get("duration", 0) * fps) - len(frames))
    voiced = max(0, math.ceil(minimum * fps - 1e-6) - len(frames) - authored)
    freeze = beat.get("freeze")
    cut = len(frames)
    if freeze is not None:
        held = round(freeze * fps)
        cut = next((i for i, f in enumerate(frames) if f >= held), len(frames) - 1) + 1
    frames[cut:cut] = [frames[cut - 1]] * (authored + voiced)
    return frames, cut + authored, voiced


def beat_frames(beat, fps, minimum=0.0):
    return _frames(beat, fps, minimum)[0]


def plan(edit, minimums=None):
    """`minimums` are the seconds each beat needs for its voice-over."""
    fps = edit["fps"]
    frames, starts, ends, authored, stretch, written = [], [], [], [], [], 0
    for number, beat in enumerate(edit["beats"]):
        starts.append(len(frames) / fps)
        authored.append(written / fps)
        made, hold, added = _frames(beat, fps, minimums[number] if minimums else 0.0)
        if added:
            stretch.append(((written + hold) / fps, added / fps))
        written += len(made) - added
        frames += [(number, f) for f in made]
        ends.append(len(frames) / fps)
    return {"frames": frames, "starts": starts, "ends": ends, "duration": len(frames) / fps,
            "authored": authored, "stretch": stretch}


def warp(made, seconds):
    """A time of the edit as written to the same moment in the video with the voice."""
    return seconds + sum(extra for at, extra in made.get("stretch", ()) if seconds >= at - 1e-6)


def jumps(beats):
    """Indices of the beats that do not continue the footage of the beat before them."""
    return [i for i in range(1, len(beats))
            if abs(beats[i]["in"] - beats[i - 1].get("out", beats[i - 1]["in"])) > 0.1]
