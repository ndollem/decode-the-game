from types import SimpleNamespace

import pytest

import setup_env


def test_node_must_be_new_enough():
    assert setup_env.node_ok("v22.19.0\n") and setup_env.node_ok("v26.14.0")
    assert not setup_env.node_ok("v22.18.9") and not setup_env.node_ok("v20.11.1")


def test_setup_fetches_the_models_and_the_render_browser(monkeypatch, tmp_path):
    monkeypatch.setenv("FTM_HOME", str(tmp_path))
    monkeypatch.setattr(setup_env.shutil, "which", lambda name: f"/bin/{name}")
    calls = []

    def run(command, check=True, env=None):
        calls.append(" ".join(command))
        (tmp_path / "models").mkdir(exist_ok=True)
        if "RFDETRSmall" in command[-1]:
            assert env["RF_HOME"] == str(tmp_path / "models")
            (tmp_path / "models" / setup_env.WEIGHTS).write_bytes(b"x")
        assert env["HYPERFRAMES_NO_TELEMETRY"] == "1"

    setup_env.prefetch("py", run=run)
    assert any("RFDETRSmall" in c for c in calls) and any("download_model" in c for c in calls)
    assert calls[-1] == "/bin/hyperframes browser ensure"


def test_setup_says_so_when_the_weights_did_not_arrive(monkeypatch, tmp_path):
    monkeypatch.setenv("FTM_HOME", str(tmp_path))
    monkeypatch.setattr(setup_env.shutil, "which", lambda name: f"/bin/{name}")
    with pytest.raises(SystemExit, match="rf-detr-small"):
        setup_env.prefetch("py", run=lambda *a, **k: None)


def test_setup_refuses_an_old_node_before_doing_anything(monkeypatch, tmp_path):
    monkeypatch.setenv("FTM_HOME", str(tmp_path))
    monkeypatch.setattr(setup_env.shutil, "which", lambda name: f"/bin/{name}")

    def run(command, **kwargs):
        assert command == ["node", "--version"], f"went on to run {command}"
        return SimpleNamespace(stdout="v20.11.1\n")

    monkeypatch.setattr(setup_env.subprocess, "run", run)
    with pytest.raises(SystemExit, match="too old"):
        setup_env.main()
