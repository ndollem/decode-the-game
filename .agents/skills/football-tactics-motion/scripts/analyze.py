"""Footage to analysis/: tracks, camera motion and a numbered contact sheet.

python analyze.py <project-dir> [--footage file] [--size medium] [--tile 960] [--probe]
"""
import argparse
import json
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
import supervision as sv
from trackers import ByteTrackTracker

from ftm import camera, detect, matte, project as projects, teams, tracks, video

COLOURS = {"A": (40, 130, 255), "B": (255, 200, 0), "other": (200, 200, 200)}


def track(per_frame, matrices, cuts, fps, groups=None):
    """ByteTrack in camera-compensated coordinates; returns the original boxes per id.

    `groups[frame][i]` is the shirt group of box i. Each group is tracked on its own, so
    an id never passes to a player in another colour.
    """
    def new_tracker():
        # library defaults are tuned for large, confident pedestrians; broadcast players are small
        return ByteTrackTracker(frame_rate=fps, lost_track_buffer=30, minimum_consecutive_frames=3,
                                track_activation_threshold=0.4, high_conf_det_threshold=0.5,
                                minimum_iou_threshold=0.15)

    active, shot, raw = {}, 0, {}
    for frame, boxes in enumerate(per_frame):
        if frame in cuts:
            active, shot = {}, shot + 1
        labels = groups[frame] if groups else ["all"] * len(boxes)
        # trackers with nothing to see still update, so their lost-track clocks advance
        for group in sorted(set(labels) | set(active)):
            picks = [i for i, label in enumerate(labels) if label == group]
            array = np.array([boxes[i] for i in picks], float).reshape(-1, 5)
            found = sv.Detections(
                xyxy=tracks.stabilise_boxes(array[:, :4], matrices[frame]),
                confidence=array[:, 4],
                class_id=np.zeros(len(array), int),
                data={"input_index": np.arange(len(array))},
            )
            tracked = active.setdefault(group, new_tracker()).update(found)
            if tracked.tracker_id is None:
                continue
            for track_id, index in zip(tracked.tracker_id, tracked.data.get("input_index", [])):
                if track_id >= 0:
                    raw.setdefault((shot, group, int(track_id)), {})[frame] = boxes[picks[int(index)]]
    return raw


def contact_sheet(source, players, frame_count, out):
    picks = [int(frame_count * f) for f in (0.05, 0.3, 0.55, 0.8)]
    cells = []
    for number, image in zip(picks, video.frames_by_index(source, picks)):
        image = image.copy()
        for pid, player in players.items():
            if number not in player["boxes"]:
                continue
            x1, y1, x2, y2 = (int(v) for v in player["boxes"][number][:4])
            colour = COLOURS[player["team"]]
            cv2.rectangle(image, (x1, y1), (x2, y2), colour, 2)
            for thickness, ink in ((6, (0, 0, 0)), (2, colour)):
                cv2.putText(image, pid, (x1 - 4, y1 - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.9, ink, thickness)
        cv2.putText(image, f"frame {number}", (30, image.shape[0] - 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.4, (0, 255, 255), 3)
        cells.append(image)
    cv2.imwrite(str(out), np.vstack([np.hstack(cells[:2]), np.hstack(cells[2:])]))


def probe_detector(source, detector, out):
    middle = video.probe(source)["frames"] // 2
    image = next(video.frames_by_index(source, [middle])).copy()
    found = detector(image)
    for box, name in zip(found.xyxy.astype(int), found.data.get("class_name", [])):
        colour = (0, 255, 255) if name == "person" else (0, 0, 255)
        cv2.rectangle(image, tuple(box[:2]), tuple(box[2:]), colour, 2)
    cv2.imwrite(str(out), image)
    print(Counter(found.data.get("class_name", [])), "->", out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    parser.add_argument("--footage", help="defaults to the footage given to init")
    parser.add_argument("--size", default="small", choices=detect.SIZES)
    parser.add_argument("--tile", type=int, default=0, help="e.g. 960 for very small players; 0 = whole frame")
    parser.add_argument("--threshold", type=float, default=0.35)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--green-kit", default="auto", choices=("auto", "yes", "no"),
                        help="if the contact sheet mixes the teams, force it")
    parser.add_argument("--probe", action="store_true", help="detect one frame and stop")
    args = parser.parse_args()

    out = Path(args.project) / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    source = out / "source.mp4"
    video.normalize(args.footage or projects.footage(args.project), source, args.fps)
    info = video.probe(source)
    detector = detect.Detector(args.size, args.threshold, args.tile)
    if args.probe:
        probe_detector(source, detector, out / f"probe-{args.size}-{args.tile}.jpg")
        return

    hue = matte.estimate_hue(next(video.read_frames(source)))
    per_frame, shades, ball = [], [], {}
    for number, image in enumerate(video.read_frames(source)):
        found = detector(image)
        names = np.asarray(found.data.get("class_name", []))
        people = [[*map(float, box), float(conf)]
                  for box, conf, name in zip(found.xyxy, found.confidence, names)
                  if name == "person" and detect.on_pitch(image, box, hue)]
        per_frame.append(people)
        shades.append([(teams.torso_colour(image, box, hue),
                        teams.torso_colour(image, box, hue, green_kit=True),
                        teams.grass_share(image, box, hue)) for box in people])
        balls = [(conf, box) for box, conf, name in zip(found.xyxy, found.confidence, names)
                 if name == "sports ball"]
        if balls:
            x1, y1, x2, y2 = max(balls, key=lambda b: b[0])[1]
            ball[number] = [float((x1 + x2) / 2), float((y1 + y2) / 2)]
        if number % 60 == 0:
            print(f"frame {number}/{info['frames']}: {len(people)} people")

    matrices, cuts, inliers = camera.estimate(video.read_frames(source), per_frame)
    green = (teams.has_green_kit([share for row in shades for *_, share in row])
             if args.green_kit == "auto" else args.green_kit == "yes")
    print(f"green kit: {'yes' if green else 'no'} (override with --green-kit)")
    flat = {(i, j): shade[green] for i, row in enumerate(shades) for j, shade in enumerate(row)}
    labels, team_colours = teams.cluster(flat)
    groups = [[labels[(i, j)] for j in range(len(row))] for i, row in enumerate(shades)]
    if green:  # the green rule flickers on dark shirts; smoothing the plain rule only hurts
        groups = teams.steady(per_frame, groups, matrices, cuts)
    raw = track(per_frame, matrices, cuts, args.fps, groups)
    players = tracks.renumber(raw, min_length=args.fps // 2)
    for player in players.values():
        votes = Counter(groups[f][per_frame[f].index(box)] for f, box in player["boxes"].items())
        player["team"] = votes.most_common(1)[0][0]

    tracks.save(out / "tracks.json", {
        "fps": args.fps,
        "size": [info["width"], info["height"]],
        "frames": len(per_frame),
        "players": players,
        "teams": team_colours,
        "detections": {i: [box[:4] for box in boxes] for i, boxes in enumerate(per_frame)},
        "ball": ball,
    })
    (out / "camera.json").write_text(json.dumps({
        "matrices": [m.tolist() for m in matrices], "cuts": cuts, "inliers": inliers,
    }))
    contact_sheet(source, players, len(per_frame), out / "contact-sheet.jpg")
    weak = sum(1 for i, n in enumerate(inliers) if n == 0 and i not in cuts and i > 0)
    print(f"players: {len(players)}, cuts: {cuts}, ball seen in {len(ball)} frames, "
          f"frames without camera motion estimate: {weak}")


if __name__ == "__main__":
    main()
