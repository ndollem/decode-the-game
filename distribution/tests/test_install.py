from pathlib import Path

import pytest

import install


@pytest.mark.parametrize("system,machine,mac,fine", [
    ("Darwin", "arm64", "15.0", True), ("Darwin", "arm64", "26.6.2", True),
    ("Darwin", "arm64", "14.7", False), ("Darwin", "x86_64", "15.0", False),
    ("Windows", "AMD64", "", True), ("Windows", "ARM64", "", False),
    ("Linux", "x86_64", "", False)])
def test_only_supported_computers(system, machine, mac, fine):
    assert (install.unsupported(system, machine, mac) is None) == fine


def test_missing_tools_come_with_the_command_for_that_system():
    nothing = lambda name: None
    mac = install.missing("Darwin", nothing, lambda c: "")
    windows = install.missing("Windows", nothing, lambda c: "")
    assert "brew install node" in "\n".join(mac) and "brew install ffmpeg" in "\n".join(mac)
    assert "winget install --id=OpenJS.NodeJS.LTS -e" in "\n".join(windows)
    assert "winget install ffmpeg" in "\n".join(windows)


def test_old_node_and_a_poor_ffmpeg_are_missing_too():
    there = lambda name: f"/bin/{name}"
    said = {"node": "v20.0.0", "ffmpeg": "encoders: libx264"}
    found = install.missing("Darwin", there, lambda c: said[Path(c[0]).name])
    assert len(found) == 2
    said = {"node": "v26.14.0", "ffmpeg": "libvpx-vp9"}
    assert install.missing("Darwin", there, lambda c: said[Path(c[0]).name]) == []
    no_probe = lambda name: None if name == "ffprobe" else f"/bin/{name}"
    assert len(install.missing("Darwin", no_probe, lambda c: said[Path(c[0]).name])) == 1


def make_skill(folder, version, extra="a"):
    (folder / "scripts" / "__pycache__").mkdir(parents=True)
    (folder / "scripts" / "__pycache__" / "x.pyc").write_bytes(b"x")
    (folder / "VERSION").write_text(version)
    (folder / "SKILL.md").write_text(extra)
    return folder


def test_an_older_skill_is_moved_aside_not_deleted(tmp_path):
    new = make_skill(tmp_path / "zip", "1.1.0", "baru")
    skills, backup = tmp_path / "skills", tmp_path / "backup"
    old = make_skill(skills / install.NAME, "1.0.0", "lama")
    placed = install.place(new, skills, backup)
    assert placed == old and (placed / "SKILL.md").read_text() == "baru"
    assert not (placed / "scripts" / "__pycache__").exists()
    saved, = backup.iterdir()
    assert saved.name.startswith("1.0.0-") and (saved / "SKILL.md").read_text() == "lama"


def test_the_workspace_and_key_file_are_never_overwritten(tmp_path):
    given = tmp_path / "zip" / "workspace"
    (given / "projects").mkdir(parents=True)
    (given / "projects" / "channel.md").write_text("bawaan")
    (given / "brief-template.md").write_text("form")
    target = tmp_path / "DecodeTheGame"
    (target / "projects").mkdir(parents=True)
    (target / "projects" / "channel.md").write_text("punya editor")
    install.workspace(given, target)
    assert (target / "projects" / "channel.md").read_text() == "punya editor"
    assert (target / "brief-template.md").read_text() == "form" and (target / "footage").is_dir()

    key = tmp_path / "ftm" / ".env"
    install.key_file(key)
    assert "OMNIROUTE_API_KEY=\n" in key.read_text()
    key.write_text("OMNIROUTE_API_KEY=isi")
    install.key_file(key)
    assert key.read_text() == "OMNIROUTE_API_KEY=isi"


def package(tmp_path):
    root = tmp_path / "zip"
    make_skill(root / "skill" / install.NAME, "1.0.0")
    (root / "workspace" / "projects").mkdir(parents=True)
    (root / "workspace" / "projects" / "channel.md").write_text("c")
    return root


def test_a_whole_install_into_a_test_home(tmp_path, capsys):
    calls = []

    def run(command, check=True, env=None):
        calls.append(([Path(command[0]).name, *map(str, command[1:])], env.get("FTM_HOME")))

    home = tmp_path / "rumah"
    install.main(["--home", str(home)], root=package(tmp_path), run=run,
                 computer=("Darwin", "arm64", "26.0"), which=lambda n: f"/bin/{n}",
                 says=lambda c: {"node": "v26.0.0", "ffmpeg": "libvpx-vp9",
                                 "hyperframes": "0.10.21"}[Path(c[0]).name], free_gb=50)
    for skills in (".claude/skills", ".agents/skills"):
        assert (home / skills / install.NAME / "SKILL.md").exists()
    assert (home / "DecodeTheGame" / "projects" / "channel.md").exists()
    assert (home / ".football-tactics-motion" / ".env").exists()
    assert calls[0][0] == ["npm", "install", "-g", "hyperframes@0.10.22"]
    assert calls[1][0][-1].endswith("setup_env.py")
    assert calls[2][0][-1] == "doctor"
    assert all(ftm == str(home / ".football-tactics-motion") for _, ftm in calls)
    assert "SIAP" in capsys.readouterr().out


@pytest.mark.parametrize("computer,free", [(("Darwin", "x86_64", "15.0"), 50),
                                           (("Darwin", "arm64", "26.0"), 3)])
def test_nothing_changes_on_a_computer_that_cannot_run_it(tmp_path, computer, free):
    home = tmp_path / "rumah"
    with pytest.raises(SystemExit):
        install.main(["--home", str(home)], root=package(tmp_path), computer=computer,
                     run=lambda *a, **k: pytest.fail("ran"), free_gb=free)
    assert not home.exists()
