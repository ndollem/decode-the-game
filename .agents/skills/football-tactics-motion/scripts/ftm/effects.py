"""What each effect needs, when it runs, and where it touches the pitch."""
import numpy as np

from . import captions, timeline

# type: (required keys, draws attention to something -> a caption must explain it)
TYPES = {
    "ring": (("targets",), True),
    "formation": (("targets",), True),
    "zone": (("target",), True),
    "run_arrow": (("from", "to"), True),
    "pass_arrow": (("from", "to"), True),
    "distance": (("from", "to"), True),
    "beam": (("target",), True),
    "magnifier": (("target",), True),
    "trail": (("kick", "land", "from"), True),
    "label": (("target", "text"), False),
    "burst": (("target",), False),
    "slam": (("text",), False),
    "endcard": (("text",), False),
}
DEFAULT_COLOURS = {"zone": "#00e5ff", "distance": "#00e5ff", "run_arrow": "#ffffff",
                   "pass_arrow": "#ffd400", "trail": "#ffd400", "burst": "#ffd400",
                   "beam": "#fff3c4", "magnifier": "#ffffff"}
FALLBACK = "#00e5ff"
FADE = 0.25  # the renderer fades an effect out for this long after its end


def refs(effect):
    """Every anchor an effect points at."""
    if effect["type"] == "trail":           # its "from" is the kick pixel, not an anchor
        return []
    if "targets" in effect:
        return list(effect["targets"])
    return [effect[key] for key in ("target", "from", "to") if key in effect]


def colour(edit, effect):
    teams = edit.get("teams", {})
    if effect.get("color"):
        return teams.get(effect["color"], effect["color"])
    if effect["type"] in DEFAULT_COLOURS:
        return DEFAULT_COLOURS[effect["type"]]
    for ref in refs(effect):
        if isinstance(ref, str):
            team = edit.get("players", {}).get(ref, {}).get("team")
            if team in teams:
                return teams[team]
    return FALLBACK


def _limits(beats, plan):
    """For every beat, the latest end of its effects: none may linger past a jump in the footage."""
    limit, out = plan["duration"], []
    jumps = set(timeline.jumps(beats))
    for number in reversed(range(len(beats))):
        if number + 1 in jumps:
            limit = plan["ends"][number] - FADE
        out.append(limit)
    return out[::-1]


def _cue(word, spoken, blocks):
    """When the voice says the word; without a voice, when the caption shows it."""
    heard = next((at for said, at in spoken if captions.plain(said) == captions.plain(word)), None)
    return captions.cue_time(blocks, word) if heard is None else round(heard, 3)


def schedule(edit, plan, blocks, spoken=None):
    """Every effect with output times.

    `blocks[i]` are the captions of beat i, `spoken[i]` its words as (word, output seconds).
    `at` and `until` are written for the video without a voice and stretch with it.
    """
    items = []
    limits = _limits(edit["beats"], plan)
    for number, beat in enumerate(edit["beats"]):
        finish = plan["ends"][number]
        begin = plan.get("authored", plan["starts"])[number]
        for effect in beat.get("effects", []):
            if "cue" in effect:
                start = _cue(effect["cue"], spoken[number] if spoken else [], blocks[number])
                if start is None:
                    raise ValueError(f"{beat['id']}: cue '{effect['cue']}' is in neither the "
                                     "captions nor the narration")
            else:
                start = timeline.warp(plan, begin + effect.get("at", 0.0))
            end = timeline.warp(plan, begin + effect["until"]) if "until" in effect else finish
            item = {**effect, "beat": beat["id"], "start": round(start, 3),
                    "end": round(max(start, min(end, limits[number])), 3),
                    "colour": colour(edit, effect)}
            if effect["type"] == "ring":  # one effect may circle both sides
                item["colours"] = [colour(edit, {**effect, "targets": [t]}) for t in effect["targets"]]
            items.append(item)
    return items


def unexplained(items, blocks, minimum=0.5):
    """Highlighting effects that no caption talks about for at least `minimum` seconds."""
    spans = [(b["start"], b["end"]) for group in blocks for b in group]
    problems = []
    for item in items:
        if not TYPES[item["type"]][1]:
            continue
        shown = item["end"] - item["start"]
        covered = max((min(item["end"], e) - max(item["start"], s) for s, e in spans), default=0)
        if covered < min(minimum, shown):
            problems.append(f"{item['beat']}: {item['type']} has no caption explaining it")
    return problems


def early(items, blocks, lead=1.0):
    """Highlighting effects that appear well before any caption: a warning, not an error."""
    spans = [(b["start"], b["end"]) for group in blocks for b in group]
    out = []
    for item in items:
        if not TYPES[item["type"]][1]:
            continue
        seen = [max(s, item["start"]) for s, e in spans if e > item["start"] and s < item["end"]]
        if seen and min(seen) - item["start"] > lead:
            out.append(f"{item['beat']}: {item['type']} is on screen {min(seen) - item['start']:.1f} s "
                       "before a caption explains it: time it with 'cue'")
    return out


def curve(a, b, bend, steps=8):
    """Points of the arrow from a to b; `effects.js` uses the same formula."""
    control = ((a[0] + b[0]) / 2 - (b[1] - a[1]) * bend * 0.5,
               (a[1] + b[1]) / 2 + (b[0] - a[0]) * bend * 0.5)
    out = []
    for i in range(steps + 1):
        u = i / steps
        out.append(tuple((1 - u) ** 2 * a[k] + 2 * (1 - u) * u * control[k] + u * u * b[k]
                         for k in (0, 1)))
    return out


def footprints(item, point):
    """Ground shapes of an item in source pixels. `point(ref)` -> (x, y, h, alpha) or None."""
    kind = item["type"]
    found = [p for p in (point(ref) for ref in refs(item)) if p]
    if kind in ("ring", "formation"):
        shapes = []
        for x, y, h, _ in found:
            rx = 0.46 * h * 1.8
            shapes.append(("rect", x - rx, y - 0.4 * rx, x + rx, y + 0.4 * rx))
        if kind == "formation" and len(found) > 1:
            chain = found + found[:1] if item.get("closed") else found
            shapes += [("segment", a[:2], b[:2], 24) for a, b in zip(chain, chain[1:])]
        return shapes
    if kind == "zone" and found:
        x, y, h, _ = found[0]
        rx = (item.get("radius") or (1.5 * h if h else 150)) * 1.15
        return [("rect", x - rx, y - 0.42 * rx, x + rx, y + 0.42 * rx)]
    if kind in ("run_arrow", "pass_arrow", "distance") and len(found) == 2:
        path = curve(found[0][:2], found[1][:2], item.get("bend", 0.0))
        return [("segment", a, b, 40) for a, b in zip(path, path[1:])]
    if kind == "beam" and found:
        x, y, h, _ = found[0]
        return [("rect", x - h, y - 1.2 * h, x + h, y + 0.35 * h)]
    return []


def touches(box, shapes):
    x1, y1, x2, y2 = box[:4]
    for shape in shapes:
        if shape[0] == "rect":
            _, left, top, right, bottom = shape
            if x1 < right and x2 > left and y1 < bottom and y2 > top:
                return True
            continue
        _, start, end, width = shape
        steps = max(2, int(np.hypot(end[0] - start[0], end[1] - start[1]) / 8) + 1)
        pad = width / 2
        for t in np.linspace(0, 1, steps):
            x = start[0] + (end[0] - start[0]) * t
            y = start[1] + (end[1] - start[1]) * t
            if x1 - pad <= x <= x2 + pad and y1 - pad <= y <= y2 + pad:
                return True
    return False
