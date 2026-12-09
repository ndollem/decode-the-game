"""Group players by shirt colour."""
from collections import Counter

import cv2
import numpy as np
import supervision as sv

from . import matte, tracks

WEIGHT = np.array([0.6, 1.4, 1.4], np.float32)  # lightness counts less: pitch shading


def _torso(bgr, box):
    x1, y1, x2, y2 = (int(v) for v in box[:4])
    width, height = x2 - x1, y2 - y1
    return bgr[max(0, y1 + int(0.18 * height)):y1 + int(0.5 * height),
               max(0, x1 + int(0.25 * width)):x2 - int(0.25 * width)]


def grass_share(bgr, box, hue):
    """How much of the torso has the hue of grass."""
    crop = _torso(bgr, box)
    return float(matte.is_grass(crop, hue).mean()) if crop.size else 0.0


def has_green_kit(shares):
    """Many torsos that look like grass mean that one side wears green."""
    return bool(len(shares)) and bool(np.mean(np.asarray(shares) > 0.6) > 0.08)


def torso_colour(bgr, box, hue, green_kit=False):
    """Median Lab colour of the shirt, or None. Grass-hued pixels are background.

    With `green_kit` they also count when they differ from the grass beside the player. That
    sees a green shirt but blurs dark ones, so it is chosen once for the whole footage.
    """
    crop = _torso(bgr, box)
    if crop.size == 0:
        return None
    lab = cv2.cvtColor(crop, cv2.COLOR_BGR2LAB).reshape(-1, 3)
    keep = ~matte.is_grass(crop, hue).reshape(-1)
    if green_kit:
        x1, y1, x2, y2 = (int(v) for v in box[:4])
        width = x2 - x1
        around = bgr[max(0, y1):y2 + 10, max(0, x1 - width):x2 + width]
        grass = matte.is_grass(around, hue)
        if grass.sum() >= 20:
            pitch = np.median(cv2.cvtColor(around, cv2.COLOR_BGR2LAB)[grass], axis=0)
            keep |= np.linalg.norm((lab - pitch) * WEIGHT, axis=1) > 14
    if keep.sum() < 8:
        return None
    return np.median(lab[keep], axis=0)


def _hex(lab):
    pixel = np.clip(lab, 0, 255).astype(np.uint8).reshape(1, 1, 3)
    b, g, r = cv2.cvtColor(pixel, cv2.COLOR_LAB2BGR)[0, 0]
    return f"#{r:02x}{g:02x}{b:02x}"


def cluster(colours, k=3):
    """The two biggest colour groups are teams A and B; the rest is referee and keepers."""
    keys = [key for key, value in colours.items() if value is not None]
    if len(keys) < k:
        return {key: "other" for key in colours}, {}
    data = np.array([colours[key] for key in keys], np.float32)
    cv2.setRNGSeed(0)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.5)
    _, assigned, centres = cv2.kmeans(data, k, None, criteria, 5, cv2.KMEANS_PP_CENTERS)
    assigned = assigned.ravel()
    order = sorted(range(k), key=lambda c: -int((assigned == c).sum()))
    names = {c: ("A" if i == 0 else "B" if i == 1 else "other") for i, c in enumerate(order)}
    labels = {key: "other" for key in colours}
    labels.update({key: names[c] for key, c in zip(keys, assigned)})
    return labels, {names[c]: _hex(centres[c]) for c in order[:2]}


def steady(per_frame, labels, matrices, cuts=(), radius=15, overlap=0.3):
    """labels[frame][i] -> the same, each box taking the majority along the boxes it overlaps.

    Tracking runs per shirt group, so one misread frame would cut a player's track in two.
    A real change of player is a long stretch on both sides and stays as it is.
    """
    chains, previous = [], []  # previous: (chain number, camera-compensated box) of the last frame
    for frame, boxes in enumerate(per_frame):
        if frame in cuts:
            previous = []
        stable = tracks.stabilise_boxes([box[:4] for box in boxes], matrices[frame])
        owner = {}
        if len(stable) and previous:
            iou = sv.box_iou_batch(np.array([box for _, box in previous]), stable)
            for a, b in sorted(np.argwhere(iou > overlap).tolist(), key=lambda p: -iou[p[0], p[1]]):
                if b not in owner and previous[a][0] not in owner.values():
                    owner[b] = previous[a][0]
        previous = []
        for i, box in enumerate(stable):
            if i not in owner:
                owner[i] = len(chains)
                chains.append([])
            chains[owner[i]].append((frame, i))
            previous.append((owner[i], box))
    out = [list(row) for row in labels]
    for chain in chains:
        for at, (frame, i) in enumerate(chain):
            near = chain[max(0, at - radius):at + radius + 1]
            out[frame][i] = Counter(labels[f][j] for f, j in near).most_common(1)[0][0]
    return out
