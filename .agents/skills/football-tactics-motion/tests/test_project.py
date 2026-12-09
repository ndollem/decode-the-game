import json
import re
from pathlib import Path

import pytest

import init
from ftm import project


def new_project(tmp_path):
    footage = tmp_path / "klip.mp4"
    footage.write_bytes(b"x")
    folder = tmp_path / "projects" / "laga"
    init.main([str(folder), str(footage)])
    return folder, footage


def test_a_new_project_gets_templates_and_a_next_step(tmp_path):
    folder, footage = new_project(tmp_path)
    for name in ("project.json", "brief.md", "story.md", "edit-map.json", "../channel.md"):
        assert (folder / name).exists(), name
    assert project.footage(folder) == footage.resolve()
    assert project.stage(folder)[0] == "analisis"
    with pytest.raises(SystemExit):
        init.main([str(folder), str(footage)])


def test_the_stage_follows_the_files(tmp_path):
    folder, _ = new_project(tmp_path)
    (folder / "analysis").mkdir()
    (folder / "analysis" / "tracks.json").write_text("{}")
    assert project.stage(folder)[0] == "cerita" and not project.story_approved(folder)
    story = folder / "story.md"
    story.write_text(story.read_text().replace("Status: DRAF", "Status: DISETUJUI"))
    assert project.stage(folder)[0] == "edit-map"
    (folder / "edit-map.json").write_text(json.dumps(
        {"fps": 30, "beats": [{"id": "a", "point": "p", "in": 0, "out": 1}]}))
    assert project.stage(folder)[0] == "naskah"
    (folder / "script.md").write_text("x")
    assert project.stage(folder)[0] == "render"   # a beat with nothing to say needs no voice
    spoken = {"fps": 30, "beats": [{"id": "a", "point": "p", "in": 0, "out": 1,
                                    "narration": "halo"}]}
    (folder / "edit-map.json").write_text(json.dumps(spoken))
    (folder / "script.md").write_text("x")
    assert project.stage(folder)[0] == "suara"
    (folder / "edit-map.json").write_text(json.dumps({**spoken, "voice": False}))
    (folder / "script.md").write_text("x")
    assert project.stage(folder)[0] == "render"
    (folder / "render").mkdir()
    (folder / "render" / "final.mp4").write_bytes(b"x")
    assert project.stage(folder)[0] == "periksa"
    (folder / "render" / "report.md").write_text("x")
    assert project.stage(folder)[0] == "selesai"


def test_once_the_voice_fits_an_edit_does_not_send_the_script_back(tmp_path, monkeypatch):
    folder, _ = new_project(tmp_path)
    (folder / "analysis").mkdir()
    (folder / "analysis" / "tracks.json").write_text("{}")
    (folder / "story.md").write_text("Status: DISETUJUI\n")
    (folder / "edit-map.json").write_text(json.dumps(
        {"fps": 30, "beats": [{"id": "a", "point": "p", "in": 0, "out": 1, "narration": "halo"}]}))
    assert project.stage(folder)[0] == "naskah"
    monkeypatch.setattr(project.voice, "load", lambda *_: {"beats": [None]})
    assert project.stage(folder)[0] == "render"


def test_footage_needs_neither_script_nor_voice(tmp_path):
    folder, _ = new_project(tmp_path)
    (folder / "analysis").mkdir()
    (folder / "analysis" / "tracks.json").write_text("{}")
    (folder / "story.md").write_text("Status: DISETUJUI\n")
    (folder / "edit-map.json").write_text(json.dumps(
        {"fps": 30, "output": "footage",
         "beats": [{"id": "a", "point": "p", "in": 0, "out": 1, "narration": "halo"}]}))
    assert project.stage(folder)[0] == "render"
    (folder / "render").mkdir()
    (folder / "render" / "draft-footage-16x9.mp4").write_bytes(b"x")
    assert project.stage(folder)[0] == "render"
    (folder / "render" / "footage-16x9.mp4").write_bytes(b"x")
    assert project.stage(folder)[0] == "periksa"
    (folder / "render" / "report.md").write_text("x")
    name, todo = project.stage(folder)
    assert name == "selesai" and "panduan-footage.md" in todo


SKILL = Path(__file__).resolve().parents[1]


def test_the_brief_asks_for_what_narration_needs():
    form = (SKILL / "assets" / "templates" / "brief.md").read_text(encoding="utf-8")
    for field in ("Hasil yang diminta", "Pertandingan, skor, menit", "Satu pesan utama",
                  "Pemain yang disorot", "Konteks taktik", "Momen penting",
                  "Jangan disebut", "Sumber dan kredit footage"):
        assert field in form, field


def test_the_version_is_in_the_changelog():
    version = (SKILL / "VERSION").read_text(encoding="utf-8").strip()
    assert re.fullmatch(r"\d+\.\d+\.\d+", version)
    assert version in (SKILL / "CHANGELOG.md").read_text(encoding="utf-8")
