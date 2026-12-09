import numpy as np
import pytest

from ftm import framing

HD = (1920, 1080)
WIDE = framing.LANDSCAPE


def test_layout_follows_the_shape_of_the_footage():
    assert framing.view_for(HD) == framing.LANDSCAPE
    assert framing.view_for((720, 1280)) == framing.PORTRAIT
    assert framing.view_for((1080, 1350)) == framing.LANDSCAPE


def test_zoom_is_relative_to_the_widest_view():
    for size in (HD, (1280, 720), (720, 1280)):
        view = framing.view_for(size)
        cam = framing.track([(size[0] / 2, size[1] / 2, 1.2, 0)] * 5, size, view)[0]
        assert abs(cam[2] - 1.2 * framing.base_zoom(size, view)) < 1e-6


def test_camera_stays_inside_the_source_and_zoom_range():
    cx, cy, zoom = framing.track([(0, 0, 0.5, 0)] * 30, HD, WIDE)[0]
    assert abs(zoom - 1200 / 1080) < 1e-6
    assert abs(cx - 1080 / zoom / 2) < 1e-6 and abs(cy - 540) < 1e-6
    assert abs(framing.track([(900, 500, 9.0, 0)] * 3, HD, WIDE)[0][2] - 1.5 * 1200 / 1080) < 1e-6


def test_camera_moves_smoothly_but_not_across_a_cut():
    wanted = [(600, 540, 1.26, 0)] * 30 + [(1300, 540, 1.26, 0)] * 30
    xs = framing.track(wanted, HD, WIDE)[:, 0]
    assert np.abs(np.diff(xs)).max() < 40
    assert abs(xs[0] - 600) < 1e-6 and abs(xs[-1] - 1300) < 1e-6
    cut = framing.track(wanted, HD, WIDE, breaks=[30])[:, 0]
    assert np.allclose(cut[:30], 600) and np.allclose(cut[30:], 1300)


def test_top_limit_keeps_the_scoreboard_out():
    cam = framing.track([(900, 300, 1.26, 170)] * 5, HD, WIDE)[0]
    assert cam[1] - 1200 / cam[2] / 2 >= 170 - 1e-6


def test_screen_coordinates_match_the_warped_picture():
    for size, view, cam in ((HD, WIDE, (900.0, 600.0, 1.4)),
                            ((720, 1280), framing.PORTRAIT, (360.0, 640.0, 1.8))):
        image = np.zeros((size[1], size[0], 3), np.uint8)
        image[598:603, 398:403] = 255
        x, y = framing.screen((400, 600), cam, view)
        picture = framing.warp(image, cam, view)
        assert picture.shape == (view.height, 1080, 3)
        if 0 <= x < 1080:
            assert picture[int(y - view.top), int(x), 0] > 200


def test_magnifier_greys_outside_the_lens_only():
    image = np.full((1200, 1080, 3), (0, 200, 0), np.uint8)
    out, lens = framing.magnify(image, (540, 600), 1.0)
    assert lens[600, 540] == 255 and lens[100, 100] == 0
    assert out[600, 540, 1] > 180 and abs(int(out[100, 100, 0]) - int(out[100, 100, 1])) < 3


def test_horizontal_footage_keeps_the_whole_picture():
    view = framing.view_for(HD, "16:9")
    assert view == framing.HORIZONTAL and framing.view_for(HD, "9:16") == framing.LANDSCAPE
    cam = framing.track([(0, 0, 1.0, 0)] * 3, HD, view)[0]
    assert np.allclose(cam, (960, 540, 1.0))
    image = np.zeros((1080, 1920, 3), np.uint8)
    image[598:603, 1698:1703] = 255
    assert np.allclose(framing.screen((1700, 600), tuple(cam), view), (1700, 600))
    assert framing.warp(image, tuple(cam), view)[600, 1700, 0] > 200


def test_upright_footage_is_refused_for_horizontal():
    for size in ((720, 1280), (1080, 1080)):
        with pytest.raises(ValueError):
            framing.view_for(size, "16:9")
