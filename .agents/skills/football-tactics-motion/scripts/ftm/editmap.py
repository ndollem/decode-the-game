"""Load edit-map.json, resolve player aliases, and refuse maps that cannot be built."""
import json
import re
from pathlib import Path

import numpy as np

from . import effects, tracks

HEX = re.compile(r"#[0-9a-fA-F]{6}")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def is_footage(edit):
    """The project makes graphics-only footage for an editor, not the finished video."""
    return edit.get("output") == "footage"


def overrides_by_player(edit):
    out = {}
    for fix in edit.get("overrides", []):
        out.setdefault(fix["player"], {})[int(fix["frame"])] = tuple(fix["foot"])
    return out


def find_player(players, frame, at, reach=80.0):
    """Id of the track whose feet are nearest to the pixel `at` in `frame`."""
    best = None
    for pid, player in players.items():
        box = player["boxes"].get(frame)
        if box is None:
            continue
        x, y = tracks.foot(box)
        gap = float(np.hypot(x - at[0], y - at[1]))
        if best is None or gap < best[0]:
            best = (gap, pid)
    if best is None or best[0] > reach:
        raise ValueError(f"no player within {reach:.0f} px of {list(at)} in frame {frame}")
    return best[1]


def resolve_players(edit, players):
    """{alias: boxes}, merging every track fragment the alias points at."""
    out = {}
    for alias, spec in edit.get("players", {}).items():
        boxes = {}
        for pick in [spec, *spec.get("merge", [])]:
            pid = pick["id"] if "id" in pick else find_player(players, pick["frame"], pick["at"])
            if pid not in players:
                raise ValueError(f"player {alias}: unknown track {pid}")
            for frame, box in players[pid]["boxes"].items():
                boxes.setdefault(frame, box)
        out[alias] = boxes
    return out


def _check_ref(beat, ref, names, has_trail):
    if isinstance(ref, dict):
        return [] if {"at", "frame"} <= set(ref) else [f"{beat}: a point needs 'at' and 'frame'"]
    if ref == "ball":
        return [] if has_trail else [f"{beat}: 'ball' needs a trail effect somewhere"]
    return [] if ref in names else [f"{beat}: unknown name '{ref}'"]


def check_shape(edit):
    """Problems visible without looking at the analysis."""
    if not edit.get("fps"):
        return ["fps is missing"]
    if not edit.get("beats"):
        return ["there are no beats"]
    teams = edit.get("teams", {})
    problems = [f"team {name}: colour must look like #rrggbb"
                for name, value in teams.items() if not HEX.fullmatch(value)]
    names = set(edit.get("players", {})) | set(edit.get("anchors", {}))
    has_trail = any(e.get("type") == "trail" for b in edit["beats"] for e in b.get("effects", []))
    if edit.get("voice") not in (None, False) and not isinstance(edit["voice"], dict):
        problems.append('voice must be false or {"name": ..., "style": ...}')

    if edit.get("output") not in (None, "final", "footage"):
        problems.append('output must be "final" or "footage"')
    if edit.get("ratio") not in (None, "16:9", "9:16"):
        problems.append('ratio must be "16:9" or "9:16"')

    for number, beat in enumerate(edit["beats"], 1):
        name = beat.get("id") or f"beat {number}"
        problems += [f"{name}: '{key}' is missing" for key in ("id", "point") if not beat.get(key)]
        if "in" not in beat:
            problems.append(f"{name}: 'in' is missing")
            continue
        out = beat.get("out", beat["in"])
        if out < beat["in"]:
            problems.append(f"{name}: out is before in")
        if beat.get("speed", 1.0) <= 0:
            problems.append(f"{name}: speed must be positive")
        if out == beat["in"] and not beat.get("duration"):
            problems.append(f"{name}: a still beat needs a duration")
        freeze = beat.get("freeze")
        if freeze is not None and not beat["in"] <= freeze <= out:
            problems.append(f"{name}: freeze is outside the beat")
        shot = beat.get("camera", {})
        for ref in [*shot.get("target", []), *shot.get("16:9", {}).get("target", [])]:
            problems += _check_ref(name, ref, names, has_trail)
        for effect in beat.get("effects", []):
            kind = effect.get("type")
            if kind not in effects.TYPES:
                problems.append(f"{name}: unknown effect {kind}")
                continue
            missing = [key for key in effects.TYPES[kind][0] if key not in effect]
            if missing:
                problems.append(f"{name}: {kind} needs {', '.join(missing)}")
                continue
            if kind == "formation" and len(effect["targets"]) < 2:
                problems.append(f"{name}: formation needs at least two targets")
            shade = effect.get("color")
            if shade and not HEX.fullmatch(teams.get(shade, shade)):
                problems.append(f"{name}: colour '{shade}' is not a team or #rrggbb")
            for ref in effects.refs(effect):
                problems += _check_ref(name, ref, names, has_trail)
    return problems


def untracked(items, frames, fps, resolver):
    """Effects whose target is never visible while they are on screen."""
    problems = []
    for item in items:
        first, last = int(round(item["start"] * fps)), int(round(item["end"] * fps))
        for ref in effects.refs(item):
            if not any(resolver.point(ref, f) for _, f in frames[first:max(last, first + 1)]):
                problems.append(f"{item['beat']}: {ref} is not visible while the {item['type']} runs")
    return problems
