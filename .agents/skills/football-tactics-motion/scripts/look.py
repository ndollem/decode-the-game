"""See frames with player ids and coordinates, to fill in edit-map.json.

python run.py look <project> --at 11.2,12.4     up to 6 moments, in footage seconds (look.jpg is replaced)
python run.py look <project> --every 1.0        overview of the whole footage
"""
import argparse
from pathlib import Path

import cv2
import numpy as np

from ftm import tracks, video

COLOURS = {"A": (40, 130, 255), "B": (255, 200, 0), "other": (220, 220, 220)}
WHITE, YELLOW = (255, 255, 255), (0, 255, 255)


def _text(image, text, at, scale, colour=YELLOW):
    for thickness, ink in ((max(2, int(scale * 6)), (0, 0, 0)), (max(1, int(scale * 2)), colour)):
        cv2.putText(image, text, at, cv2.FONT_HERSHEY_SIMPLEX, scale, ink, thickness, cv2.LINE_AA)


def _grid(image):
    height, width = image.shape[:2]
    step = 200 if max(width, height) > 1300 else 100
    scale = max(width, height) / 2400
    for x in range(step, width, step):
        cv2.line(image, (x, 0), (x, height), WHITE, 1)
        _text(image, str(x), (x + 3, int(30 * scale) + 6), scale, WHITE)
    for y in range(step, height, step):
        cv2.line(image, (0, y), (width, y), WHITE, 1)
        _text(image, str(y), (3, y - 4), scale, WHITE)


def annotate(image, data, number):
    """The frame with grid, boxes and ids, and the same facts as text rows."""
    image = image.copy()
    _grid(image)
    scale = max(image.shape[:2]) / 2000
    rows = []
    for pid, player in data["players"].items():
        box = player["boxes"].get(number)
        if box is None:
            continue
        x1, y1, x2, y2 = (int(v) for v in box[:4])
        cv2.rectangle(image, (x1, y1), (x2, y2), COLOURS[player["team"]], 2)
        _text(image, pid, (x1 - 4, y1 - 8), scale, COLOURS[player["team"]])
        rows.append(f"  {pid:5} team {player['team']:5} feet [{(x1 + x2) // 2}, {y2}]")
    ball = data["ball"].get(number)
    if ball:
        at = (int(ball[0]), int(ball[1]))
        cv2.circle(image, at, 14, YELLOW, 2)
        rows.append(f"  ball (detected, may be wrong) [{at[0]}, {at[1]}]")
    return image, rows


def _mosaic(cells, columns):
    cells = cells + [np.zeros_like(cells[0])] * (-len(cells) % columns)
    return np.vstack([np.hstack(cells[i:i + columns]) for i in range(0, len(cells), columns)])


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--at", help="footage seconds, comma separated")
    group.add_argument("--every", type=float, help="seconds between overview frames")
    args = parser.parse_args(argv)
    analysis = Path(args.project) / "analysis"
    data = tracks.load(analysis / "tracks.json")
    fps, count = data["fps"], data["frames"]
    if args.every:
        numbers = list(range(0, count, max(1, round(args.every * fps))))
    else:
        numbers = [min(count - 1, max(0, round(float(t) * fps))) for t in args.at.split(",")]
        if len(numbers) > 6:
            print(f"showing only the first 6 of {len(numbers)} moments: ask for the rest next")
            numbers = numbers[:6]

    cells = []
    for number, image in zip(numbers, video.frames_by_index(analysis / "source.mp4", numbers)):
        label = f"{number / fps:.2f}s frame {number}"
        if args.every:
            cell = cv2.resize(image, (360, 360 * image.shape[0] // image.shape[1]))
            _text(cell, label, (6, cell.shape[0] - 8), 0.55)
        else:
            cell, rows = annotate(image, data, number)
            _text(cell, label, (20, cell.shape[0] - 24), max(image.shape[:2]) / 1600)
            print(label, *rows, sep="\n")
        cells.append(cell)
    out = analysis / ("overview.jpg" if args.every else "look.jpg")
    cv2.imwrite(str(out), _mosaic(cells, min(5 if args.every else 2, len(cells))))
    print(f"image: {out}")


if __name__ == "__main__":
    main()
