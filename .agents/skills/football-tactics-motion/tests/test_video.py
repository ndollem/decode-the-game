import numpy as np

from ftm import video


def test_write_then_read_by_index(tmp_path):
    frames = [np.full((64, 64, 3), v, np.uint8) for v in (20, 120, 220)]
    path = tmp_path / "v.mp4"
    video.write_video(frames, path, (64, 64), 10)
    got = [int(f.mean()) for f in video.frames_by_index(path, [0, 2, 2])]
    assert abs(got[0] - 20) < 8 and abs(got[1] - 220) < 8 and got[1] == got[2]
    assert video.probe(path)["frames"] == 3


def test_frames_can_be_asked_for_out_of_order(tmp_path):
    frames = [np.full((64, 64, 3), v, np.uint8) for v in (20, 120, 220)]
    path = tmp_path / "v.mp4"
    video.write_video(frames, path, (64, 64), 10)
    got = [int(f.mean()) for f in video.frames_by_index(path, [2, 0, 0, 1])]
    assert all(abs(a - b) < 8 for a, b in zip(got, [220, 20, 20, 120]))
