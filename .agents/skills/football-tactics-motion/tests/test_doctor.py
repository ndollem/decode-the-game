import json

import pytest

import build
import doctor
import setup_env


@pytest.fixture
def ready(monkeypatch, tmp_path):
    monkeypatch.setenv("FTM_HOME", str(tmp_path / "ftm"))
    (tmp_path / "ftm" / "models" / "whisper-small").mkdir(parents=True)
    (tmp_path / "ftm" / "models" / setup_env.WEIGHTS).write_bytes(b"x")
    (tmp_path / "ftm" / "models" / "whisper-small" / "model.bin").write_bytes(b"x")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_ready_machine_and_the_key_is_never_shown(ready, monkeypatch, capsys):
    monkeypatch.setenv("OMNIROUTE_API_KEY", "rahasia-123")
    monkeypatch.setenv("OMNIROUTE_ENDPOINT_URL", "https://gerbang.test/v1")
    doctor.main(["--quick"])
    out = capsys.readouterr().out
    assert "SIAP" in out and "kunci suara: ada" in out and "rahasia-123" not in out


def test_a_missing_key_is_not_a_failure(ready, monkeypatch, capsys):
    for name in ("OMNIROUTE_API_KEY", "OMNIROUTE_ENDPOINT_URL", "OMNIROUTE_ENDPOIN_URL"):
        monkeypatch.delenv(name, raising=False)
    doctor.main(["--quick"])
    out = capsys.readouterr().out
    assert "SIAP" in out and "kunci suara: belum ada" in out


def test_a_missing_model_is_named(ready, capsys):
    (ready / "ftm" / "models" / setup_env.WEIGHTS).unlink()
    with pytest.raises(SystemExit):
        doctor.main(["--quick"])
    out = capsys.readouterr().out
    assert "GAGAL: bobot pelacak pemain" in out and "setup_env" in out and "SIAP" not in out


def test_the_sample_project_can_be_built(tmp_path):
    project = doctor.sample(tmp_path / "contoh")
    build.main([str(project), "--no-render"])
    made = json.loads((project / "build" / "scene.json").read_text(encoding="utf-8"))
    assert made["video"] == "footage-9x16.mp4" and made["effects"]
