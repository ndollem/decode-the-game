"""Create a project folder. python run.py init <project-dir> <footage>"""
import argparse
import json
import os
import shutil
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parents[1] / "assets" / "templates"


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    parser.add_argument("footage")
    args = parser.parse_args(argv)
    folder, source = Path(args.project), Path(args.footage).resolve()
    if not source.is_file():
        raise SystemExit(f"footage not found: {source}")
    if (folder / "project.json").exists():
        raise SystemExit(f"{folder} already exists: use status")
    folder.mkdir(parents=True, exist_ok=True)
    try:
        reference = os.path.relpath(source, folder.resolve())
    except ValueError:  # another drive on Windows
        reference = str(source)
    (folder / "project.json").write_text(json.dumps({"footage": reference}), encoding="utf-8")
    for name in ("brief.md", "story.md", "edit-map.json"):
        if not (folder / name).exists():
            shutil.copy(TEMPLATES / name, folder / name)
    channel = folder.parent / "channel.md"
    if not channel.exists():
        shutil.copy(TEMPLATES / "channel.md", channel)
    print(f"created {folder}\nchannel settings: {channel}\nnext: analyze {folder}")


if __name__ == "__main__":
    main()
