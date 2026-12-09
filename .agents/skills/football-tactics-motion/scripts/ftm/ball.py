"""The flight of the ball, in camera-stabilised coordinates."""
import itertools

import numpy as np

from . import camera


def _on_curve(times, points, seed_time, seed, tolerance):
    """Mask of sightings lying on the best curve that starts at the kick."""
    best_score, best = None, np.ones(len(times), bool)
    for i, j in itertools.combinations(range(len(times)), 2):
        at = [seed_time, times[i], times[j]]
        fit = [np.polyfit(at, [seed[k], points[i][k], points[j][k]], 2) for k in (0, 1)]
        error = np.hypot(np.polyval(fit[0], times) - points[:, 0],
                         np.polyval(fit[1], times) - points[:, 1])
        keep = error <= tolerance
        score = (int(keep.sum()), -float(error[keep].sum()))
        if best_score is None or score > best_score:
            best_score, best = score, keep
    return best


def flight(detections, matrices, first, last, seed, add=(), drop=(), tolerance=250.0):
    """{frame: (x, y)} for every frame from `first` to the last trusted sighting.

    `seed` is the pixel where the ball is struck, as seen in frame `first`.
    `add` are hand-placed sightings, `drop` frame numbers to ignore.
    """
    start = np.array(camera.apply(matrices[first], seed))
    fixed = {int(a["frame"]): np.array(camera.apply(matrices[int(a["frame"])], a["at"]))
             for a in add}
    frames = sorted(f for f in detections
                    if first < f <= last and f not in set(drop) and f not in fixed)
    points = np.array([camera.apply(matrices[f], detections[f][:2]) for f in frames]).reshape(-1, 2)
    keep = np.ones(len(frames), bool)
    if len(frames) > 2:
        keep = _on_curve(np.array(frames, float), points, float(first), start, tolerance)
    known = {first: start, **{f: p for f, p, k in zip(frames, points, keep) if k}, **fixed}

    at = sorted(known)
    every = np.arange(at[0], at[-1] + 1)
    line = np.stack([np.interp(every, at, [known[f][k] for f in at]) for k in (0, 1)], 1)
    smooth = {}
    for i, f in enumerate(every):
        r = min(3, i, len(every) - 1 - i)
        smooth[int(f)] = tuple(float(v) for v in line[i - r:i + r + 1].mean(0))
    return smooth
