import json
import re

import numpy as np
import pytest

import build
from ftm import tracks, video


def make_project(root, captions=True, size=(1920, 1080), approved=True):
    (root / "analysis").mkdir(parents=True)
    width, height = size
    left = width // 2 - 60
    frames = []
    for i in range(40):
        image = np.full((height, width, 3), (110, 190, 150), np.uint8)
        image[500:640, left + i:left + 50 + i] = (60, 110, 230)
        frames.append(image)
    video.write_video(frames, root / "analysis" / "source.mp4", size, 30)
    boxes = {i: [left + i, 500, left + 50 + i, 640, 0.9] for i in range(40)}
    tracks.save(root / "analysis" / "tracks.json", {
        "fps": 30, "size": list(size), "frames": 40, "teams": {}, "ball": {},
        "players": {"P1": {"boxes": boxes, "team": "A"}},
        "detections": {i: [boxes[i][:4]] for i in boxes}})
    (root / "analysis" / "camera.json").write_text(json.dumps(
        {"matrices": [np.eye(3).tolist()] * 40, "cuts": [], "inliers": [1] * 40}))
    beat = {"id": "a", "point": "uji", "in": 0.0, "out": 1.0, "duration": 2.0,
            "camera": {"target": ["satu"], "zoom": 1.3},
            "effects": [{"type": "ring", "targets": ["satu"]},
                        {"type": "magnifier", "target": "satu", "at": 1.0}]}
    if captions:
        beat["captions"] = [{"text": "LIHAT *INI*"}]
    (root / "edit-map.json").write_text(json.dumps(
        {"fps": 30, "brand": "B", "match": "M · X",
         "players": {"satu": {"frame": 0, "at": [left + 25, 640]}}, "beats": [beat]}),
        encoding="utf-8")
    (root / "story.md").write_text(f"Status: {'DISETUJUI' if approved else 'DRAF'}\n")
    return root


@pytest.mark.parametrize("size,layout", [((1920, 1080), (320, 1200)), ((720, 1280), (0, 1920))])
def test_build_writes_a_complete_composition(tmp_path, size, layout):
    project = make_project(tmp_path, size=size)
    build.main([str(project), "--no-render"])
    out = project / "build"
    made = json.loads((out / "scene.json").read_text(encoding="utf-8"))
    assert (made["layout"]["top"], made["layout"]["height"]) == layout
    assert len(made["frames"]) == 60 and made["effects"][0]["keys"] == ["satu"]
    probe = video.probe(out / "footage.mp4")
    assert (probe["frames"], probe["width"], probe["height"]) == (60, 1080, layout[1])
    for name in ("index.html", "effects.js", "cutout.webm", "fonts/BarlowCondensed-Bold.ttf"):
        assert (out / name).exists(), name
    page = (out / "index.html").read_text(encoding="utf-8")
    assert "__" not in page.split("const SCENE")[0] and f"height: {layout[1]}px" in page


def test_build_refuses_graphics_without_explanation(tmp_path):
    with pytest.raises(SystemExit) as refused:
        build.main([str(make_project(tmp_path, captions=False)), "--no-render"])
    assert "no caption explaining it" in str(refused.value)


def test_nothing_is_rendered_before_the_story_is_approved(tmp_path, capsys):
    project = make_project(tmp_path, approved=False)
    build.main([str(project), "--check"])
    assert "edit map OK" in capsys.readouterr().out and not (project / "build").exists()
    with pytest.raises(SystemExit) as refused:
        build.main([str(project), "--no-render"])
    assert "story.md" in str(refused.value)


def test_check_warns_about_a_target_outside_the_window(tmp_path, capsys):
    project = make_project(tmp_path)
    edit = json.loads((project / "edit-map.json").read_text(encoding="utf-8"))
    edit["beats"][0]["camera"] = {"target": ["satu"], "zoom": 1.5}
    edit["beats"][0]["effects"] = [{"type": "ring", "targets": [{"frame": 0, "at": [40, 600]}]}]
    (project / "edit-map.json").write_text(json.dumps(edit), encoding="utf-8")
    build.main([str(project), "--check"])
    assert "off screen" in capsys.readouterr().out


def test_the_renderer_neither_reports_nor_updates_itself(tmp_path, monkeypatch):
    seen = {}

    def fake(command, **options):
        seen.update(options.get("env") or {})
        (tmp_path / "render" / "silent.mp4").write_bytes(b"x")

    monkeypatch.setattr(build.subprocess, "run", fake)
    build.render(tmp_path, 30, 1.0, [], False, True)
    for name in ("HYPERFRAMES_NO_TELEMETRY", "HYPERFRAMES_NO_UPDATE_CHECK",
                 "HYPERFRAMES_NO_AUTO_INSTALL"):
        assert seen.get(name) == "1", name


def edit_of(project, **changes):
    path = project / "edit-map.json"
    edit = {**json.loads(path.read_text(encoding="utf-8")), **changes}
    path.write_text(json.dumps(edit), encoding="utf-8")
    return edit


def made_by(project, *flags):
    build.main([str(project), "--no-render", *flags])
    return json.loads((project / "build" / "scene.json").read_text(encoding="utf-8"))


def test_footage_is_horizontal_and_carries_no_words(tmp_path):
    project = make_project(tmp_path)
    made = made_by(project, "--footage")
    assert made["layout"] == {"top": 0, "height": 1080, "width": 1920, "canvas": 1080}
    assert made["captions"] == [] and made["header"] is False
    assert made["video"] == "footage-16x9.mp4" and made["effects"][0]["type"] == "ring"
    probe = video.probe(project / "build" / "footage.mp4")
    assert (probe["width"], probe["height"]) == (1920, 1080)
    page = (project / "build" / "index.html").read_text(encoding="utf-8")
    assert 'data-width="1920" data-height="1080"' in page


def test_upright_footage_frames_like_the_final_video(tmp_path):
    made = made_by(make_project(tmp_path), "--footage", "--ratio", "9:16")
    assert made["layout"] == {"top": 320, "height": 1200, "width": 1080, "canvas": 1920}
    assert made["captions"] == [] and made["video"] == "footage-9x16.mp4"


def test_the_edit_map_chooses_the_output_and_a_flag_overrides_it(tmp_path):
    project = make_project(tmp_path)
    edit_of(project, output="footage")
    assert made_by(project)["video"] == "footage-16x9.mp4"
    final = made_by(project, "--final")
    assert final["video"] == "final.mp4" and final["captions"] and final["header"] is True


def test_footage_leaves_out_the_end_card(tmp_path):
    project = make_project(tmp_path)
    beats = edit_of(project)["beats"]
    card = {"id": "penutup", "point": "ajakan", "in": 1.0, "duration": 2.0,
            "effects": [{"type": "endcard", "text": "KANAL"}]}
    edit_of(project, beats=[*beats, card])
    assert made_by(project)["duration"] == 4.0
    footage = made_by(project, "--footage")
    assert footage["duration"] == 2.0
    assert "endcard" not in [e["type"] for e in footage["effects"]]


def test_footage_comes_with_a_guide_for_the_editor(tmp_path):
    project = make_project(tmp_path)
    beats = edit_of(project)["beats"]
    edit_of(project, beats=[{**beats[0], "narration": "Lihat pemain ini."}])
    made_by(project, "--footage")
    guide = (project / "render" / "panduan-footage.md").read_text(encoding="utf-8")
    assert "| 0.0-2.0 | uji | Lihat pemain ini. |" in guide
    assert "rasio" not in guide and "9:16" not in guide   # one guide serves both ratios
    assert "Suara asli pertandingan tidak ikut" in guide and "kredit" in guide


def test_footage_renders_without_a_voice(tmp_path, monkeypatch):
    project = make_project(tmp_path)
    beats = edit_of(project)["beats"]
    edit_of(project, beats=[{**beats[0], "narration": "Lihat pemain ini."}])
    seen = {}

    def fake(folder, fps, duration, items, with_sound, draft, clips=(), name="final.mp4"):
        seen.update(name=name, clips=list(clips), sound=with_sound)
        return folder / "render" / name

    monkeypatch.setattr(build, "render", fake)
    monkeypatch.setattr(build, "sheet", lambda *_: None)
    build.main([str(project), "--footage"])
    assert seen == {"name": "footage-16x9.mp4", "clips": [], "sound": True}
    with pytest.raises(SystemExit) as refused:
        build.main([str(project)])
    assert "voice-over" in str(refused.value)


def test_upright_source_cannot_become_horizontal(tmp_path):
    project = make_project(tmp_path, size=(720, 1280))
    assert made_by(project, "--footage")["video"] == "footage-9x16.mp4"
    with pytest.raises(SystemExit) as refused:
        made_by(project, "--footage", "--ratio", "16:9")
    assert "upright" in str(refused.value)


def test_the_final_video_has_only_one_ratio(tmp_path):
    with pytest.raises(SystemExit) as refused:
        made_by(make_project(tmp_path), "--ratio", "16:9")
    assert "9:16" in str(refused.value)


def test_the_horizontal_footage_can_be_framed_on_its_own(tmp_path):
    project = make_project(tmp_path)
    beats = edit_of(project)["beats"]
    beats[0]["camera"]["16:9"] = {"zoom": 1.0}
    edit_of(project, beats=beats)
    assert made_by(project, "--footage")["frames"][0]["z"] == 1.0
    upright = made_by(project, "--footage", "--ratio", "9:16")["frames"][0]["z"]
    assert abs(upright - 1.3 * 1200 / 1080) < 1e-3


def test_the_page_loads_nothing_from_the_internet(tmp_path):
    project = make_project(tmp_path)
    build.main([str(project), "--no-render"])
    out = project / "build"
    assert (out / "gsap.min.js").stat().st_size > 10_000
    for name in ("index.html", "effects.js"):
        assert not re.search(r"https?://", (out / name).read_text(encoding="utf-8")), name
