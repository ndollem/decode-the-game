"""Separate players from the pitch so ground graphics can pass underneath them."""
import cv2
import numpy as np


def estimate_hue(bgr, spread=14):
    """Pitch hue, from the green-ish pixels of the lower two thirds."""
    hsv = cv2.cvtColor(bgr[bgr.shape[0] // 3:], cv2.COLOR_BGR2HSV)
    hue, sat, _ = cv2.split(hsv)
    green = hue[(hue >= 25) & (hue <= 100) & (sat >= 35)]
    middle = float(np.median(green)) if green.size else 50.0
    return middle - spread, middle + spread


def is_grass(bgr, hue):
    h, s, v = cv2.split(cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV))
    return (h >= hue[0]) & (h <= hue[1]) & (s >= 35) & (v >= 40)


def _keep_boots(mask, distance, start, faint, high):
    """From row `start` down, fill faint pixels that touch a clearly non-pitch pixel."""
    zone = distance[start:]
    if not zone.size:
        return
    soft = zone > faint
    labels = cv2.connectedComponents(soft.astype(np.uint8))[1]
    mask[start:][soft & np.isin(labels, np.unique(labels[zone > high]))] = 255


def player_alpha(bgr, boxes, hue, low=8.0, high=16.0, faint=6.0):
    """Alpha 255 where a pixel inside a player box differs from the pitch around that box.

    Hue alone is not enough: on green-tinted broadcasts hair, legs and boots fall in
    the pitch hue range. Near the feet, soft white boots can be barely brighter than
    the pitch, so a lower threshold applies there to pixels joined to the player.
    """
    height, width = bgr.shape[:2]
    alpha = np.zeros((height, width), np.uint8)
    weight = np.array([0.6, 1.4, 1.4], np.float32)  # lightness counts less: pitch shading
    margin = 14
    for box in boxes:
        x1, y1, x2, y2 = box[:4]
        pad = 0.12 * (x2 - x1)
        left, right = max(0, int(x1 - pad)), min(width, int(x2 + pad) + 1)
        top, bottom = max(0, int(y1 - 4)), min(height, int(y2 + 4) + 1)
        if right <= left or bottom <= top:
            continue
        around = bgr[max(0, top - margin):bottom + margin, max(0, left - margin):right + margin]
        grass = is_grass(around, hue)
        if grass.sum() >= 20:
            pitch = np.median(cv2.cvtColor(around, cv2.COLOR_BGR2LAB)[grass], axis=0)
            lab = cv2.cvtColor(bgr[top:bottom, left:right], cv2.COLOR_BGR2LAB).astype(np.float32)
            distance = np.linalg.norm((lab - pitch) * weight, axis=2)
            mask = (np.clip((distance - low) / (high - low), 0, 1) * 255).astype(np.uint8)
            _keep_boots(mask, distance, max(0, int(y2 - 0.3 * (y2 - y1)) - top), faint, high)
        else:
            mask = (~is_grass(bgr[top:bottom, left:right], hue)).astype(np.uint8) * 255
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
        region = alpha[top:bottom, left:right]
        np.maximum(region, mask, out=region)
    return cv2.GaussianBlur(alpha, (3, 3), 0)


def silhouettes(bgr, boxes, hue):
    """Tight alpha per player box (GrabCut), for graphics with filled, saturated shapes.

    `player_alpha` keeps a rim of grass that shows as green blocks on a coloured disc.
    """
    cv2.setRNGSeed(1)
    height, width = bgr.shape[:2]
    alpha = np.zeros((height, width), np.uint8)
    weight = np.array([0.6, 1.4, 1.4], np.float32)
    for box in boxes:
        x1, y1, x2, y2 = (int(v) for v in box[:4])
        left, right = max(0, x1 - 14), min(width, x2 + 15)
        top, bottom = max(0, y1 - 14), min(height, y2 + 15)
        if right <= left or bottom <= top:
            continue
        crop = bgr[top:bottom, left:right]
        grass = is_grass(crop, hue)
        if grass.sum() < 20:                      # not standing on grass: simple key
            part = player_alpha(bgr, [box], hue)[top:bottom, left:right]
        else:
            big = cv2.resize(crop, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
            lab = cv2.cvtColor(big, cv2.COLOR_BGR2LAB).astype(np.float32)
            pitch = np.median(cv2.cvtColor(crop, cv2.COLOR_BGR2LAB)[grass], axis=0)
            distance = np.linalg.norm((lab - pitch) * weight, axis=2)
            inner = np.zeros(distance.shape, bool)
            inner[max(0, y1 - top) * 3:(y2 - top + 3) * 3,
                  max(0, x1 - left) * 3:(x2 - left) * 3] = True
            mask = np.full(distance.shape, cv2.GC_BGD, np.uint8)
            mask[inner] = cv2.GC_PR_BGD
            mask[inner & (distance > 12)] = cv2.GC_PR_FGD
            mask[inner & (distance > 30)] = cv2.GC_FGD
            if (mask == cv2.GC_FGD).sum() > 20 and (~inner).any():
                cv2.grabCut(big, mask, None, np.zeros((1, 65)), np.zeros((1, 65)), 4,
                            cv2.GC_INIT_WITH_MASK)
            part = np.isin(mask, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8) * 255
            part = cv2.resize(cv2.GaussianBlur(part, (0, 0), 1.5), (right - left, bottom - top),
                              interpolation=cv2.INTER_AREA)
        np.maximum(alpha[top:bottom, left:right], part, out=alpha[top:bottom, left:right])
    return alpha
