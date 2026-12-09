"""Build the zip for editors. python3 distribution/package.py"""
import os
import zipfile
from pathlib import Path

NAME = "football-tactics-motion"
SKIP = {"__pycache__", ".pytest_cache", ".DS_Store"}
NEVER = {".mp4", ".mov", ".webm", ".mkv", ".mp3", ".wav", ".m4a", ".pth", ".bin", ".onnx"}
KEY = "OMNIROUTE_API_KEY"


def entries(root):
    """(file, path inside the zip): only what is listed here can ever ship."""
    given = root / "distribution"
    listed = [(given / name, name) for name in ("install.py", "BACA-DULU.md")]
    for folder, inside in ((given / "workspace", "workspace"),
                           (root / ".agents" / "skills" / NAME, f"skill/{NAME}")):
        listed += [(file, f"{inside}/{file.relative_to(folder).as_posix()}")
                   for file in sorted(folder.rglob("*"))
                   if file.is_file() and not SKIP & set(file.relative_to(folder).parts)]
    return listed


def secrets(root, env=None):
    """The key values that must not be in the zip. Read to compare, never printed."""
    found = {(os.environ if env is None else env).get(KEY, "")}
    local = root / ".env"
    if local.is_file():
        for line in local.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.strip().removeprefix("export ").partition("=")
            if name.strip() == KEY:
                found.add(value.strip().strip("\"'"))
    return [value.encode() for value in found if len(value) >= 8]


def build(root, out, env=None):
    listed = entries(root)
    hidden = secrets(root, env)
    for file, inside in listed:
        if file.name.startswith(".env") or file.suffix.lower() in NEVER:
            raise SystemExit(f"this file must not ship: {inside}")
        content = file.read_bytes()
        if any(value in content for value in hidden):
            raise SystemExit(f"{inside} contains the OmniRoute key: remove it")
    version = (root / ".agents" / "skills" / NAME / "VERSION").read_text(encoding="utf-8").strip()
    top = f"decode-the-game-skill-{version}"
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{top}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as packed:
        for file, inside in listed:
            packed.write(file, f"{top}/{inside}")
    return target


if __name__ == "__main__":
    here = Path(__file__).resolve().parents[1]
    print(build(here, here / "dist"))
