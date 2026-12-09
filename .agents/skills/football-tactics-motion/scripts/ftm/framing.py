"""The virtual camera: which part of the source frame fills the video window."""
from typing import NamedTuple

import cv2
import numpy as np

MAX_ZOOM = 1.5  # times the widest view that still fills the window


class View(NamedTuple):
    top: int              # canvas row where the video window starts
    height: int           # of that window
    width: int = 1080     # of the window and the canvas
    canvas: int = 1920    # canvas height


LANDSCAPE = View(320, 1200)
PORTRAIT = View(0, 1920)
HORIZONTAL = View(0, 1080, 1920, 1080)  # 16:9 footage for an editor


def view_for(size, ratio=None):
    """Upright footage fills a 9:16 canvas; anything wider sits in a window under the title."""
    if ratio == "16:9":
        if size[1] >= size[0]:
            raise ValueError("this footage is upright or square: 16:9 would cut away "
                             "most of it, use 9:16")
        return HORIZONTAL
    return PORTRAIT if size[1] >= 1.4 * size[0] else LANDSCAPE


def base_zoom(size, view):
    """Canvas pixels per source pixel at the widest view (edit map zoom 1.0)."""
    return max(view.width / size[0], view.height / size[1])


def _smooth(rows, radius):
    padded = np.pad(rows, ((radius, radius), (0, 0)), mode="edge")
    kernel = np.ones(2 * radius + 1) / (2 * radius + 1)
    return np.stack([np.convolve(padded[:, i], kernel, "valid") for i in range(3)], 1)


def track(wanted, size, view, radius=9, breaks=()):
    """(cx, cy, zoom, top) per output frame -> smoothed (n, 3) array with absolute zoom.

    `zoom` in is relative (1.0 = widest). `top` is the highest source row allowed in the
    window (0 = no limit). `breaks` are output frames where the footage jumps.
    """
    width, height = size
    base = base_zoom(size, view)
    rows = []
    for cx, cy, zoom, top in wanted:
        zoom = base * min(max(zoom, 1.0), MAX_ZOOM)
        rows.append((cx, max(cy, top + view.height / zoom / 2), zoom))
    parts = np.split(np.array(rows, float), list(breaks))
    smooth = np.concatenate([_smooth(part, radius) for part in parts if len(part)])
    half_w = view.width / smooth[:, 2] / 2
    half_h = view.height / smooth[:, 2] / 2
    smooth[:, 0] = np.clip(smooth[:, 0], half_w, width - half_w)
    smooth[:, 1] = np.clip(smooth[:, 1], half_h, height - half_h)
    return smooth


def screen(point, cam, view):
    """Source pixel to canvas pixel."""
    cx, cy, zoom = cam
    return (float((point[0] - cx) * zoom + view.width / 2),
            float((point[1] - cy) * zoom + view.height / 2 + view.top))


def warp(image, cam, view, flags=cv2.INTER_CUBIC):
    cx, cy, zoom = cam
    matrix = np.float32([[zoom, 0, view.width / 2 - zoom * cx],
                         [0, zoom, view.height / 2 - zoom * cy]])
    return cv2.warpAffine(image, matrix, (view.width, view.height), flags=flags,
                          borderMode=cv2.BORDER_REPLICATE)


def grade(image):
    """A little more contrast and edge: broadcast clips are usually soft and flat."""
    soft = cv2.GaussianBlur(image, (0, 0), 1.6)
    return cv2.convertScaleAbs(cv2.addWeighted(image, 1.45, soft, -0.45, 0), alpha=1.08, beta=-12)


def magnify(image, centre, strength, radius=190, power=1.9):
    """Grey everything except a circle around `centre` (window pixels), enlarged inside it."""
    cx, cy = centre
    grey = cv2.cvtColor(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    outside = cv2.addWeighted(image, 1 - strength, grey, strength * 0.85, 0)
    matrix = np.float32([[power, 0, cx * (1 - power)], [0, power, cy * (1 - power)]])
    big = cv2.warpAffine(image, matrix, (image.shape[1], image.shape[0]),
                         flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    lens = np.zeros(image.shape[:2], np.uint8)
    cv2.circle(lens, (int(cx), int(cy)), int(radius * strength), 255, -1, cv2.LINE_AA)
    inside = lens[..., None] / 255.0
    return (big * inside + outside * (1 - inside)).astype(np.uint8), lens
