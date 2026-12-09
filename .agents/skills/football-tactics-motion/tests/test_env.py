from pathlib import Path

import run
from ftm import paths


def test_dependencies_import():
    import cv2
    import faster_whisper
    import rfdetr
    import supervision
    import torch
    from trackers import ByteTrackTracker


def test_home_follows_the_environment_variable(monkeypatch, tmp_path):
    monkeypatch.setenv("FTM_HOME", str(tmp_path))
    assert paths.home() == tmp_path and str(paths.venv_python()).startswith(str(tmp_path))
    monkeypatch.delenv("FTM_HOME")
    assert paths.home() == Path.home() / ".football-tactics-motion"


def test_scripts_run_in_utf8_with_models_in_the_tool_folder(monkeypatch, tmp_path):
    monkeypatch.setenv("FTM_HOME", str(tmp_path))
    for name in ("PYTHONUTF8", "RF_HOME"):
        monkeypatch.delenv(name, raising=False)
    env = run.environment()
    assert env["PYTHONUTF8"] == "1" and env["RF_HOME"] == str(tmp_path / "models")
