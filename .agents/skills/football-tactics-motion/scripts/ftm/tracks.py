"""Player tracks: stable ids, camera-aware smoothing, manual corrections."""
import json
from pathlib import Path

import numpy as np

from . import camera


def foot(box):
    return (box[0] + box[2]) / 2.0, float(box[3])


def stabilise_boxes(xyxy, matrix):
    """Move each box so its foot sits at the camera-compensated position."""
    out = np.array(xyxy, float).reshape(-1, 4).copy()
    for row in out:
        x, y = foot(row)
        sx, sy = camera.apply(matrix, (x, y))
        row += [sx - x, sy - y, sx - x, sy - y]
    return out


def renumber(raw, min_length):
    kept = [boxes for boxes in raw.values() if len(boxes) >= min_length]
    kept.sort(key=lambda boxes: (min(boxes), boxes[min(boxes)][0]))
    return {f"P{i}": {"boxes": boxes} for i, boxes in enumerate(kept, 1)}


def merge(players, spec):
    out = {pid: {**p, "boxes": dict(p["boxes"])} for pid, p in players.items()}
    for keep, others in spec.items():
        for other in others:
            for frame, box in out.pop(other)["boxes"].items():
                out[keep]["boxes"].setdefault(frame, box)
    return out


def _fill_gaps(series, max_gap):
    out = dict(series)
    keys = sorted(series)
    for a, b in zip(keys, keys[1:]):
        if 1 < b - a <= max_gap + 1:
            for f in range(a + 1, b):
                t = (f - a) / (b - a)
                out[f] = series[a] * (1 - t) + series[b] * t
    return out


def _smooth(series, window):
    """Centred average; the window shrinks symmetrically at the ends so motion never lags."""
    out = {}
    for f in series:
        radius = 0
        while radius < window // 2 and f - radius - 1 in series and f + radius + 1 in series:
            radius += 1
        out[f] = np.mean([series[g] for g in range(f - radius, f + radius + 1)], axis=0)
    return out


def foot_path(boxes, matrices, overrides=None, max_gap=15, window=7, max_span=90):
    """{frame: (x, y, height)}. Work happens in pitch space, results are image pixels."""
    stable = {
        f: np.array([*camera.apply(matrices[f], foot(b)), b[3] - b[1]], float)
        for f, b in boxes.items()
    }
    result = _smooth(_fill_gaps(stable, max_gap), window)

    fixes = sorted((overrides or {}).items())
    height = float(np.median([v[2] for v in stable.values()])) if stable else 100.0
    pinned = {
        f: np.array([*camera.apply(matrices[f], xy), result[f][2] if f in result else height], float)
        for f, xy in fixes
    }
    # two corrections close together also correct everything between them
    for (a, _), (b, _) in zip(fixes, fixes[1:]):
        if b - a <= max_span:
            for f in range(a + 1, b):
                t = (f - a) / (b - a)
                result[f] = pinned[a] * (1 - t) + pinned[b] * t
    result.update(pinned)

    path = {}
    for f in sorted(result):
        x, y = camera.apply(np.linalg.inv(matrices[f]), result[f][:2])
        path[f] = (x, y, float(result[f][2]))
    return path


def save(path, data):
    Path(path).write_text(json.dumps(data))


def load(path):
    data = json.loads(Path(path).read_text())
    for player in data.get("players", {}).values():
        player["boxes"] = {int(f): b for f, b in player["boxes"].items()}
    for key in ("detections", "ball"):
        data[key] = {int(f): v for f, v in data.get(key, {}).items()}
    return data
