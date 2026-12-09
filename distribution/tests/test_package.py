import zipfile
from pathlib import Path

import pytest

import package

WORKSPACE = Path(__file__).resolve().parents[2]


def fake_root(tmp_path):
    skill = tmp_path / ".agents" / "skills" / "football-tactics-motion"
    (skill / "scripts" / "__pycache__").mkdir(parents=True)
    (skill / "scripts" / "__pycache__" / "a.pyc").write_bytes(b"x")
    (skill / "scripts" / "run.py").write_text("print()")
    (skill / "VERSION").write_text("9.9.9\n")
    given = tmp_path / "distribution"
    (given / "workspace" / "projects").mkdir(parents=True)
    (given / "workspace" / "projects" / "channel.md").write_text("c")
    for name in ("install.py", "BACA-DULU.md"):
        (given / name).write_text("x")
    (tmp_path / ".env").write_text("OMNIROUTE_API_KEY=sk-rahasia-999\n")
    return tmp_path, skill


def test_only_the_listed_things_are_packed(tmp_path):
    root, _ = fake_root(tmp_path)
    made = package.build(root, tmp_path / "dist", env={})
    assert made.name == "decode-the-game-skill-9.9.9.zip"
    names = zipfile.ZipFile(made).namelist()
    top = "decode-the-game-skill-9.9.9/"
    assert sorted(names) == sorted(top + n for n in (
        "install.py", "BACA-DULU.md", "workspace/projects/channel.md",
        "skill/football-tactics-motion/VERSION", "skill/football-tactics-motion/scripts/run.py"))


@pytest.mark.parametrize("name", [".env", ".env.local", "klip.mp4", "suara.mp3", "bobot.pth",
                                  "model.bin"])
def test_files_that_must_never_ship(tmp_path, name):
    root, skill = fake_root(tmp_path)
    (skill / name).write_text("x")
    with pytest.raises(SystemExit, match=name.replace(".", r"\.")):
        package.build(root, tmp_path / "dist", env={})
    assert not list((tmp_path / "dist").glob("*.zip"))


@pytest.mark.parametrize("env", [{}, {"OMNIROUTE_API_KEY": "sk-dari-lingkungan"}])
def test_a_key_inside_any_file_stops_the_build_without_showing_it(tmp_path, env):
    root, skill = fake_root(tmp_path)
    key = env.get("OMNIROUTE_API_KEY", "sk-rahasia-999")
    (skill / "catatan.md").write_text(f"kunci: {key}")
    with pytest.raises(SystemExit) as refused:
        package.build(root, tmp_path / "dist", env=env)
    assert "catatan.md" in str(refused.value) and key not in str(refused.value)


def test_the_real_workspace_packs(tmp_path):
    made = package.build(WORKSPACE, tmp_path, env={})
    names = [n.split("/", 1)[1] for n in zipfile.ZipFile(made).namelist()]
    for wanted in ("BACA-DULU.md", "install.py", "workspace/form-brief.md",
                   "workspace/projects/channel.md", "skill/football-tactics-motion/SKILL.md",
                   "skill/football-tactics-motion/scripts/doctor.py"):
        assert wanted in names, wanted
    assert made.stat().st_size < 5_000_000


def test_the_editor_form_is_the_skill_form():
    skill = WORKSPACE / ".agents" / "skills" / "football-tactics-motion"
    assert (WORKSPACE / "distribution" / "workspace" / "form-brief.md").read_text(
        encoding="utf-8") == (skill / "assets" / "templates" / "brief.md").read_text(
        encoding="utf-8")
