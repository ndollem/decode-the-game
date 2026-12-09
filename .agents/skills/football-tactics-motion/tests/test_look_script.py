import look
import script
from test_build import make_project


def test_look_shows_ids_and_feet_positions(tmp_path, capsys):
    project = make_project(tmp_path)
    look.main([str(project), "--at", "0.1,1.0"])
    out = capsys.readouterr().out
    assert "P1" in out and "feet [" in out and (project / "analysis" / "look.jpg").exists()
    look.main([str(project), "--every", "0.5"])
    assert (project / "analysis" / "overview.jpg").exists()


def test_script_lists_each_beat_with_its_time(tmp_path):
    project = make_project(tmp_path)
    script.main([str(project)])
    text = (project / "script.md").read_text(encoding="utf-8")
    assert "| a | 0.0–2.0 | 5 | lihat ini |" in text and "mp3" in text


def test_look_says_when_it_leaves_moments_out(tmp_path, capsys):
    project = make_project(tmp_path)
    look.main([str(project), "--at", "0.1,0.2,0.3,0.4,0.5,0.6,0.7"])
    assert "only the first 6" in capsys.readouterr().out
