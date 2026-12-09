from ftm import scene


def test_a_target_outside_the_window_is_reported():
    spot = lambda x, y: [x, y, 100.0, 1.0]
    frames = [{"z": 1, "p": {"a": spot(500, 900), "b": spot(1300, 900)}, "trail": {}}] * 30
    made = {"fps": 30, "layout": {"top": 320, "height": 1200}, "frames": frames,
            "effects": [{"type": "ring", "start": 0.0, "end": 1.0, "keys": ["a"]},
                        {"type": "run_arrow", "start": 0.0, "end": 1.0, "keys": ["a", "b"]},
                        {"type": "slam", "start": 0.0, "end": 1.0, "keys": []}]}
    assert scene.offscreen(made) == ["0.0-1.0 s: run_arrow target 'b' is off screen for 1.0 s"]
