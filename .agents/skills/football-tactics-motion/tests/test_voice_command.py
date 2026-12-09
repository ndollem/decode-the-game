import json

import pytest

import build
import script
import voice as command
from ftm import voice
from test_build import make_project
from test_voice import tone

HEARD = [("lihat", 0.3, 0.6), ("pemain", 0.6, 1.0), ("ini", 1.0, 2.6)]


def project_with_narration(tmp_path, **top):
    project = make_project(tmp_path)
    edit = json.loads((project / "edit-map.json").read_text(encoding="utf-8"))
    edit["beats"][0]["narration"] = "lihat pemain ini"
    (project / "edit-map.json").write_text(json.dumps({**edit, **top}), encoding="utf-8")
    return project


def test_a_given_recording_is_copied_split_and_timed(tmp_path, monkeypatch, capsys):
    project = project_with_narration(tmp_path / "p")
    tone(tmp_path / "suaraku.wav", 3.0)
    monkeypatch.setattr(voice, "transcribe", lambda path, language: HEARD)
    monkeypatch.setattr(command.tts, "synthesize", lambda *a, **k: pytest.fail("not needed"))
    command.main([str(project), "--file", str(tmp_path / "suaraku.wav")])
    timing = json.loads((project / "voice" / "timing.json").read_text(encoding="utf-8"))
    assert timing["source"][0] == "suaraku.wav" and (project / "voice" / "voice.wav").exists()
    assert "2.8 s" in capsys.readouterr().out   # 2.65 s of speech and the gap after it


def test_without_a_recording_the_voice_is_made_once(tmp_path, monkeypatch):
    project = project_with_narration(tmp_path / "p", voice={"name": "Puck"})
    calls = []

    def synthesize(texts, name, style, model, where):
        assert where == project / "voice"       # where the search for .env starts
        calls.append((texts, name))
        tone(tmp_path / "made.wav", 3.0)
        return (tmp_path / "made.wav").read_bytes()

    monkeypatch.setattr(command.tts, "synthesize", synthesize)
    monkeypatch.setattr(voice, "transcribe", lambda path, language: HEARD)
    command.main([str(project)])
    command.main([str(project)])
    assert calls == [(["lihat pemain ini"], "Puck")]
    assert (project / "voice" / "auto.wav").exists()


def test_a_sentence_not_found_stops_and_says_what_was_heard(tmp_path, monkeypatch):
    project = project_with_narration(tmp_path / "p")
    tone(tmp_path / "salah.wav")
    monkeypatch.setattr(voice, "transcribe", lambda path, language: [("halo", 0.1, 0.4)])
    with pytest.raises(SystemExit) as refused:
        command.main([str(project), "--file", str(tmp_path / "salah.wav")])
    assert "lihat pemain ini" in str(refused.value) and "halo" in str(refused.value)
    assert not (project / "voice" / "timing.json").exists()


def voiced(project):
    tone(project / "rekaman.wav", 3.0)
    (project / "voice").mkdir()
    (project / "rekaman.wav").rename(project / "voice" / "rekaman.wav")
    voice.to_wav(project / "voice" / "rekaman.wav", project / "voice" / "voice.wav")
    voice.save(project, project / "voice" / "rekaman.wav", ["lihat pemain ini"], [{
        "start": 0.2, "end": 2.85,
        "words": [["lihat", 0.1, 0.4], ["pemain", 0.4, 0.8], ["ini", 0.8, 2.4]]}])


def test_the_build_stretches_the_beat_and_times_captions_to_the_voice(tmp_path):
    project = project_with_narration(tmp_path / "p")
    voiced(project)
    build.main([str(project), "--no-render"])
    made = json.loads((project / "build" / "scene.json").read_text(encoding="utf-8"))
    assert made["duration"] == 2.8 and made["voice"] == [[0.0, 2.65]]
    words = [w for line in made["captions"][0]["lines"] for w in line]
    assert [(w["text"], w["at"]) for w in words] == [("LIHAT", 0.1), ("INI", 0.8)]


def test_a_final_render_needs_the_voice_but_a_draft_does_not(tmp_path, monkeypatch):
    project = project_with_narration(tmp_path / "p")
    monkeypatch.setattr(build, "render", lambda *a, **k: project / "draft.mp4")
    monkeypatch.setattr(build, "sheet", lambda *a, **k: None)
    build.main([str(project), "--draft"])
    with pytest.raises(SystemExit, match="voice"):
        build.main([str(project)])
    edit = json.loads((project / "edit-map.json").read_text(encoding="utf-8"))
    (project / "edit-map.json").write_text(json.dumps({**edit, "voice": False}), encoding="utf-8")
    build.main([str(project)])


def test_a_new_silent_beat_does_not_buy_the_same_voice_again(tmp_path, monkeypatch):
    project = project_with_narration(tmp_path / "p")
    calls = []

    def synthesize(texts, name, style, model, where):
        calls.append(texts)
        tone(tmp_path / "made.wav", 3.0)
        return (tmp_path / "made.wav").read_bytes()

    monkeypatch.setattr(command.tts, "synthesize", synthesize)
    monkeypatch.setattr(voice, "transcribe", lambda path, language: HEARD)
    command.main([str(project)])
    edit = json.loads((project / "edit-map.json").read_text(encoding="utf-8"))
    edit["beats"].append({"id": "diam", "point": "p", "in": 0.0, "duration": 1.0})
    (project / "edit-map.json").write_text(json.dumps(edit), encoding="utf-8")
    command.main([str(project)])
    assert len(calls) == 1 and voice.load(project, edit)["beats"][1] is None


def test_the_script_shows_the_timing_of_the_voice(tmp_path):
    project = project_with_narration(tmp_path / "p")
    voiced(project)
    script.main([str(project)])
    text = (project / "script.md").read_text(encoding="utf-8")
    assert "Total 2.8 detik dengan suara" in text and "| a | 0.0–2.8 |" in text
    assert "(panjang:" not in text


def test_a_footage_project_never_sends_its_lines_to_be_spoken(tmp_path, monkeypatch):
    project = project_with_narration(tmp_path / "p", output="footage")
    monkeypatch.setattr(command.tts, "synthesize", lambda *a, **k: pytest.fail("sent"))
    with pytest.raises(SystemExit) as refused:
        command.main([str(project)])
    assert "footage" in str(refused.value) and "--file" in str(refused.value)
