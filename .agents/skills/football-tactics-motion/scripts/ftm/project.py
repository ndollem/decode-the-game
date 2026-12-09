"""A project folder: where its footage is and which stage it has reached."""
import json
import re
from pathlib import Path

from . import editmap, voice


def footage(folder):
    folder = Path(folder)
    info = folder / "project.json"
    if not info.exists():
        raise SystemExit(f"{folder} is not a project yet: run init first")
    return (folder / json.loads(info.read_text(encoding="utf-8"))["footage"]).resolve()


def story_approved(folder):
    story = Path(folder) / "story.md"
    return story.exists() and bool(
        re.search(r"^Status:\s*DISETUJUI\b", story.read_text(encoding="utf-8"), re.M))


def _outdated(target, source):
    return not target.exists() or source.stat().st_mtime > target.stat().st_mtime


def stage(folder):
    """(stage name, what to do next)."""
    folder = Path(folder)
    edit_file, final = folder / "edit-map.json", folder / "render" / "final.mp4"
    if not (folder / "project.json").exists():
        return "baru", "init <project> <footage>"
    if not (folder / "analysis" / "tracks.json").exists():
        return "analisis", "analyze <project>"
    if not story_approved(folder):
        return "cerita", ("write story.md from what the footage shows and show it to the user; "
                          "set Status to DISETUJUI only after they approve")
    try:
        edit = editmap.load(edit_file)
        problems = editmap.check_shape(edit)
    except json.JSONDecodeError as error:
        return "edit-map", f"edit-map.json is not valid JSON: {error}"
    if problems:
        return "edit-map", ("write the beats (references/edit-map.md, positions from look), then "
                            "build <project> --check. Now: " + "; ".join(problems[:3]))
    timing = folder / "voice" / "timing.json"
    if editmap.is_footage(edit):
        return _footage_stage(folder, edit_file, timing)
    # a voice that fits the words means the user has already had the script
    if _outdated(folder / "script.md", edit_file) and not (
            voice.wanted(edit) and voice.load(folder, edit)):
        return "naskah", "script <project>, then give script.md to the user"
    if voice.wanted(edit) and voice.load(folder, edit) is None:
        return "suara", ("ask the user: their own recording (mp3, wav or m4a, one file in voice/) "
                         "or a generated voice; then voice <project>")
    if _outdated(final, edit_file) or (voice.wanted(edit) and _outdated(final, timing)):
        return "render", "build <project> --draft, look at it, then build <project>"
    if _outdated(folder / "render" / "report.md", final):
        return "periksa", "verify <project>"
    return "selesai", "show render/final.mp4 to the user"


def _footage_stage(folder, edit_file, timing):
    """Footage for an editor needs no script and no voice."""
    made = sorted((folder / "render").glob("footage-*.mp4"), key=lambda f: f.stat().st_mtime)
    if not made or _outdated(made[-1], edit_file) or (
            timing.exists() and _outdated(made[-1], timing)):
        return "render", "build <project> --draft, look at it, then build <project>"
    if _outdated(folder / "render" / "report.md", made[-1]):
        return "periksa", "verify <project>"
    return "selesai", "give the user render/footage-*.mp4 and render/panduan-footage.md"
