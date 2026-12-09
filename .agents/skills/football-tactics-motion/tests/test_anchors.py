import numpy as np

from ftm import anchors


def shift(dx):
    return np.array([[1, 0, dx], [0, 1, 0], [0, 0, 1]], float)


def test_pitch_point_follows_the_camera():
    panning = [shift(10 * i) for i in range(40)]        # camera moves right 10 px a frame
    resolver = anchors.Resolver({}, {"gawang": {"frame": 0, "at": [500, 400]}}, panning, {})
    assert resolver.point("gawang", 5)[:2] == (450.0, 400.0)


def test_player_fades_after_the_track_ends():
    path = {"a": {0: (100, 200, 80), 1: (100, 200, 80)}}
    resolver = anchors.Resolver(path, {}, [np.eye(3)] * 40, {})
    assert resolver.point("a", 1)[3] == 1.0
    assert 0 < resolver.point("a", 6)[3] < 1
    assert resolver.point("a", 30) is None


def test_nothing_crosses_a_camera_cut():
    resolver = anchors.Resolver({}, {}, [np.eye(3)] * 20, {}, cuts=[10])
    assert resolver.point({"frame": 2, "at": [1, 1]}, 12) is None


def test_ball_is_clamped_to_its_flight():
    resolver = anchors.Resolver({}, {}, [np.eye(3)] * 20, {3: (1, 2), 4: (3, 4)})
    assert resolver.point("ball", 0)[:2] == (1.0, 2.0)
    assert resolver.point("ball", 19)[:2] == (3.0, 4.0)


def test_the_ball_between_two_flights_takes_the_nearest_sighting():
    still = [np.eye(3)] * 300
    resolver = anchors.Resolver({}, {}, still, {10: (100.0, 50.0), 200: (900.0, 60.0)})
    assert resolver.point("ball", 199)[:2] == (900.0, 60.0)
    assert resolver.point("ball", 30)[:2] == (100.0, 50.0)
