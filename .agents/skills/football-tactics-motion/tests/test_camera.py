import cv2
import numpy as np

from ftm import camera


def textured(seed=1):
    rng = np.random.default_rng(seed)
    noise = rng.integers(0, 255, (480, 800), np.uint8)
    return cv2.cvtColor(cv2.GaussianBlur(noise, (5, 5), 0), cv2.COLOR_GRAY2BGR)


def panning_frames(count=3, step=10):
    base = textured()
    return [base[50:410, 50 + step * i:690 + step * i].copy() for i in range(count)]


def test_estimate_accumulates_a_pan():
    matrices, cuts, _ = camera.estimate(panning_frames(), [[], [], []], ignore=[])
    x, y = camera.apply(matrices[2], (100, 100))
    assert cuts == []
    assert abs(x - 120) < 1 and abs(y - 100) < 1


def test_transfer_moves_a_pitch_point_with_the_camera():
    matrices, _, _ = camera.estimate(panning_frames(), [[], [], []], ignore=[])
    x, y = camera.transfer(matrices, (120, 100), 0, 2)
    assert abs(x - 100) < 1 and abs(y - 100) < 1


def test_cut_resets_the_reference():
    green = np.full((360, 640, 3), (60, 170, 80), np.uint8)
    red = np.full((360, 640, 3), (40, 40, 200), np.uint8)
    matrices, cuts, _ = camera.estimate([green, red], [[], []], ignore=[])
    assert cuts == [1] and np.allclose(matrices[1], np.eye(3))


def test_feature_mask_excludes_players_and_overlays():
    mask = camera.feature_mask((100, 200), [(50, 50, 60, 80)], ignore=[(0, 0, 0.5, 0.2)])
    assert mask[10, 10] == 0 and mask[60, 55] == 0 and mask[90, 150] == 255
