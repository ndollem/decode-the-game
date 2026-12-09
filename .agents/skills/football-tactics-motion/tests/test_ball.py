import numpy as np

from ftm import ball

STILL = [np.eye(3)] * 40


def arc(f):
    return [100 + 20.0 * f, 500 - 15.0 * f + 0.4 * f * f]


def test_false_sightings_off_the_curve_are_dropped():
    seen = {f: arc(f) for f in range(1, 30, 2)}
    seen[14], seen[16] = [1800.0, 200.0], [1850.0, 205.0]
    path = ball.flight(seen, STILL, 0, 39, seed=arc(0))
    assert sorted(path) == list(range(0, 30))
    assert abs(path[14][0] - arc(14)[0]) < 5 and abs(path[15][1] - arc(15)[1]) < 5


def test_hand_placed_points_win():
    seen = {f: arc(f) for f in range(1, 20)}
    path = ball.flight(seen, STILL, 0, 39, seed=arc(0), drop=[5],
                       add=[{"frame": 30, "at": [900.0, 300.0]}])
    assert max(path) == 30 and abs(path[30][0] - 900) < 1e-6
