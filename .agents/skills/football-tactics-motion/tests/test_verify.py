import json

import numpy as np
import pytest

import build
import verify
from ftm import video
from test_build import make_project


def render_stand_in(tmp_path, size):
    project = make_project(tmp_path)
    edit = json.loads((project / "edit-map.json").read_text(encoding="utf-8"))
    (project / "edit-map.json").write_text(json.dumps({**edit, "sfx": False, "voice": False}), encoding="utf-8")
    build.main([str(project), "--no-render"])
    (project / "render").mkdir()
    video.write_video((np.zeros((size[1], size[0], 3), np.uint8) for _ in range(60)),
                      project / "render" / "final.mp4", size, 30)
    return project


def test_a_good_render_passes_and_gets_closeups(tmp_path):
    project = render_stand_in(tmp_path, (1080, 1920))
    verify.main([str(project)])
    report = (project / "render" / "report.md").read_text(encoding="utf-8")
    assert "GAGAL" not in report and (project / "render" / "rings.jpg").exists()


def test_a_wrong_size_is_reported(tmp_path):
    project = render_stand_in(tmp_path, (540, 960))
    with pytest.raises(SystemExit):
        verify.main([str(project)])
    assert "GAGAL: ukuran" in (project / "render" / "report.md").read_text(encoding="utf-8")


def test_a_render_without_the_wanted_voice_is_reported(tmp_path):
    project = render_stand_in(tmp_path, (1080, 1920))
    edit = json.loads((project / "edit-map.json").read_text(encoding="utf-8"))
    del edit["voice"]
    (project / "edit-map.json").write_text(json.dumps(edit), encoding="utf-8")
    with pytest.raises(SystemExit):
        verify.main([str(project)])
    assert "GAGAL: ada voice-over" in (project / "render" / "report.md").read_text(encoding="utf-8")


def test_horizontal_footage_is_checked_by_its_own_measures(tmp_path):
    project = make_project(tmp_path)
    edit = json.loads((project / "edit-map.json").read_text(encoding="utf-8"))
    edit["beats"][0]["narration"] = "Lihat pemain ini."   # no voice is expected in footage
    (project / "edit-map.json").write_text(json.dumps({**edit, "sfx": False}), encoding="utf-8")
    build.main([str(project), "--footage", "--no-render"])
    video.write_video((np.zeros((1080, 1920, 3), np.uint8) for _ in range(60)),
                      project / "render" / "footage-16x9.mp4", (1920, 1080), 30)
    verify.main([str(project)])
    report = (project / "render" / "report.md").read_text(encoding="utf-8")
    assert "GAGAL" not in report and "ukuran 1920x1080" in report
    assert "voice-over" not in report and (project / "render" / "rings.jpg").exists()
