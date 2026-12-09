import numpy as np

from ftm import tracks


def identity(n):
    return [np.eye(3) for _ in range(n)]


def box(x, y, h=100):
    return [x - 20, y - h, x + 20, y, 0.9]


def test_renumber_drops_short_tracks_and_orders_by_first_frame():
    raw = {"a": {5: box(10, 10), 6: box(11, 10)}, "b": {0: box(50, 10), 1: box(51, 10)}, "c": {0: box(1, 1)}}
    players = tracks.renumber(raw, min_length=2)
    assert list(players) == ["P1", "P2"] and min(players["P1"]["boxes"]) == 0


def test_merge_joins_ids():
    players = {"P1": {"boxes": {0: box(1, 1)}}, "P2": {"boxes": {1: box(2, 2)}}}
    out = tracks.merge(players, {"P1": ["P2"]})
    assert list(out) == ["P1"] and sorted(out["P1"]["boxes"]) == [0, 1]
    assert sorted(players) == ["P1", "P2"]


def test_foot_path_fills_short_gaps_and_keeps_linear_motion_exact():
    boxes = {f: box(100 + 5 * f, 400) for f in range(10) if f not in (4, 5)}
    path = tracks.foot_path(boxes, identity(10))
    for f in range(10):
        assert abs(path[f][0] - (100 + 5 * f)) < 1e-6 and abs(path[f][2] - 100) < 1e-6


def test_foot_path_leaves_long_gaps_empty():
    boxes = {0: box(100, 400), 30: box(200, 400)}
    assert sorted(tracks.foot_path(boxes, identity(31))) == [0, 30]


def test_foot_path_smooths_in_pitch_space_so_a_pan_adds_no_lag():
    # the player stands still while the camera pans 10 px per frame
    matrices = [np.array([[1, 0, 10 * f], [0, 1, 0], [0, 0, 1]], float) for f in range(8)]
    boxes = {f: box(500 - 10 * f, 400) for f in range(8)}
    path = tracks.foot_path(boxes, matrices)
    assert all(abs(path[f][0] - (500 - 10 * f)) < 1e-6 for f in range(8))


def test_two_overrides_correct_the_span_between_them():
    boxes = {f: box(100, 400) for f in range(11)}
    path = tracks.foot_path(boxes, identity(11), overrides={2: (200, 400), 6: (240, 400)})
    assert path[2][0] == 200 and path[4][0] == 220 and path[6][0] == 240 and path[8][0] == 100


def test_stabilise_boxes_moves_the_foot_and_keeps_size():
    matrix = np.array([[1, 0, 30], [0, 1, 5], [0, 0, 1]], float)
    out = tracks.stabilise_boxes(np.array([[0, 0, 10, 40]], float), matrix)
    assert np.allclose(out, [[30, 5, 40, 45]])


def test_save_and_load_round_trip(tmp_path):
    data = {"players": {"P1": {"boxes": {3: box(1, 1)}}}, "detections": {3: [[0, 0, 1, 1]]}, "ball": {}}
    tracks.save(tmp_path / "t.json", data)
    back = tracks.load(tmp_path / "t.json")
    assert 3 in back["players"]["P1"]["boxes"] and 3 in back["detections"]
