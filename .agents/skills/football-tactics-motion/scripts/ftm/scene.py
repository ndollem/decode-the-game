"""Everything the renderer needs, already in canvas pixels."""
import numpy as np

from . import camera, effects, framing

COPIED = ("type", "start", "end", "colour", "colours", "text", "sub", "closed", "bend", "radius")


def _key(ref, points):
    if isinstance(ref, str):
        return ref
    return points.setdefault((int(ref["frame"]), tuple(ref["at"])), f"point{len(points)}")


def build(edit, plan, items, blocks, resolver, cams, flights, view):
    """`flights` maps the index of a trail item to {frame: stabilised (x, y)}."""
    wanted, points, listed = {}, {}, []
    for item in items:
        keys = []
        for ref in effects.refs(item):
            key = _key(ref, points)
            wanted[key] = ref
            keys.append(key)
        listed.append({**{k: item[k] for k in COPIED if k in item}, "keys": keys})

    frames = []
    for (_, f), cam in zip(plan["frames"], cams):
        spots = {}
        for key, ref in wanted.items():
            found = resolver.point(ref, f)
            if found:
                x, y = framing.screen(found[:2], cam, view)
                spots[key] = [round(x, 1), round(y, 1), round(float(found[2] * cam[2]), 1),
                              round(float(found[3]), 2)]
        trails = {}
        for index, path in flights.items():
            reached = [b for b in sorted(path) if b <= f]
            if reached:
                back = np.linalg.inv(resolver.matrices[f])
                trails[index] = [[round(v, 1) for v in framing.screen(camera.apply(back, path[b]), cam, view)]
                                 for b in reached]
        frames.append({"z": round(float(cam[2]), 4), "p": spots, "trail": trails})
    return {"fps": edit["fps"], "duration": plan["duration"], "brand": edit.get("brand", ""),
            "match": edit.get("match", ""), "layout": view._asdict(), "effects": listed,
            "captions": [block for group in blocks for block in group], "frames": frames}


def offscreen(made, seconds=0.3, margin=20):
    """Effects whose target sits outside the video window: nothing else would notice."""
    fps, top = made["fps"], made["layout"]["top"]
    bottom = top + made["layout"]["height"]
    width = made["layout"].get("width", 1080)
    found = []
    for effect in made["effects"]:
        shown = made["frames"][round(effect["start"] * fps):round(effect["end"] * fps)]
        for key in effect["keys"]:
            spots = (frame["p"].get(key) for frame in shown)
            out = sum(1 for s in spots if s and not (
                -margin <= s[0] <= width + margin and top - margin <= s[1] <= bottom + margin))
            if out / fps >= seconds:
                found.append(f"{effect['start']:.1f}-{effect['end']:.1f} s: {effect['type']} target "
                             f"'{key}' is off screen for {out / fps:.1f} s")
    return found
