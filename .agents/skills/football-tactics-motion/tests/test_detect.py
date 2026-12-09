import numpy as np
import supervision as sv

import analyze
from ftm import detect, matte


def test_keep_classes_filters_by_name():
    found = sv.Detections(
        xyxy=np.array([[0, 0, 1, 1], [1, 1, 2, 2]], float),
        class_id=np.array([1, 3]),
        data={"class_name": np.array(["person", "car"])},
    )
    assert len(detect.keep_classes(found)) == 1


def test_tracking_keeps_one_id_through_a_fast_pan():
    # a still player, camera panning 60 px per frame: image boxes barely overlap
    count = 12
    matrices = [np.array([[1, 0, 60 * f], [0, 1, 0], [0, 0, 1]], float) for f in range(count)]
    per_frame = [[[900 - 60 * f, 300, 940 - 60 * f, 400, 0.9]] for f in range(count)]
    raw = analyze.track(per_frame, matrices, cuts=[], fps=30)
    assert len(raw) == 1 and len(next(iter(raw.values()))) >= count - 3


def test_a_track_never_passes_to_a_player_of_the_other_team():
    # orange stands still, then vanishes behind a navy player in the same spot
    per_frame = [[[500, 300, 540, 400, 0.9]] for _ in range(20)]
    matrices = [np.eye(3) for _ in range(20)]
    groups = [["B"]] * 10 + [["A"]] * 10
    assert len(analyze.track(per_frame, matrices, [], 30)) == 1          # geometry alone is fooled
    raw = analyze.track(per_frame, matrices, [], 30, groups)
    assert len(raw) == 2
    assert all(max(boxes) < 10 or min(boxes) >= 10 for boxes in raw.values())


def test_people_off_the_grass_are_ignored():
    image = np.full((300, 300, 3), (60, 60, 140), np.uint8)    # running track
    image[150:] = (110, 190, 150)                              # pitch
    hue = matte.estimate_hue(image)
    assert not detect.on_pitch(image, [50, 60, 70, 130], hue)  # photographer on the track
    assert detect.on_pitch(image, [50, 120, 70, 200], hue)     # player
    assert detect.on_pitch(image, [50, 250, 70, 300], hue)     # feet at the bottom edge


def test_hidden_or_cut_off_feet_do_not_drop_a_player():
    image = np.full((300, 300, 3), (110, 190, 150), np.uint8)
    hue = matte.estimate_hue(image)
    image[200:260, 95:135] = (60, 60, 60)                      # someone standing in front
    assert detect.on_pitch(image, [100, 120, 130, 202], hue)
    image[240:300, 200:230] = (60, 60, 60)                     # cut off by the frame edge
    assert detect.on_pitch(image, [200, 240, 230, 300], hue)
