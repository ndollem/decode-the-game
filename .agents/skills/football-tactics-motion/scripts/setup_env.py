"""Check system tools and build the Python environment. Run with any python3."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

from ftm import paths, renderer

HERE = Path(__file__).resolve().parent
TOOLS = ("ffmpeg", "ffprobe", "node", "hyperframes")


MIN_NODE = (22, 19)
WEIGHTS = "rf-detr-small.pth"      # what analyze uses unless asked otherwise


def node_ok(text):
    return tuple(int(part) for part in text.strip().lstrip("v").split(".")[:2]) >= MIN_NODE


def prefetch(python, run=subprocess.run):
    """Models and the render browser now, not in the middle of someone's first video."""
    models = paths.home() / "models"
    env = {**os.environ, **renderer.ENV, "RF_HOME": str(models), "PYTHONUTF8": "1"}
    if not (models / WEIGHTS).exists():
        run([python, "-c", "from rfdetr import RFDETRSmall; RFDETRSmall(device='cpu')"],
            check=True, env=env)
        if not (models / WEIGHTS).exists():
            raise SystemExit(f"{WEIGHTS} did not arrive in {models}: run setup again")
    if not (paths.speech_model() / "model.bin").exists():
        run([python, "-c", "import sys; from faster_whisper import download_model; "
             "download_model('small', output_dir=sys.argv[1])", str(paths.speech_model())],
            check=True, env=env)
    run([shutil.which("hyperframes"), "browser", "ensure"], check=True, env=env)


def main():
    missing = [tool for tool in TOOLS if not shutil.which(tool)]
    if missing:
        hint = f"npm install -g hyperframes@{renderer.VERSION}" if "hyperframes" in missing else ""
        raise SystemExit(f"missing system tools: {', '.join(missing)}. {hint}")
    node = subprocess.run(["node", "--version"], capture_output=True, text=True).stdout
    if not node_ok(node):
        raise SystemExit(f"Node {node.strip()} is too old: install 22.19 or newer")
    encoders = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"],
                              capture_output=True, text=True).stdout
    if "libvpx-vp9" not in encoders:
        raise SystemExit("this ffmpeg cannot write transparent video (libvpx-vp9 missing)")

    venv = paths.home() / "venv"
    requirements = str(HERE / "requirements.txt")
    python = str(paths.venv_python())
    if shutil.which("uv"):
        if not paths.venv_python().exists():
            subprocess.run(["uv", "venv", "--python", "3.12", str(venv)], check=True)
        subprocess.run(["uv", "pip", "install", "--python", python, "-r", requirements], check=True)
    else:
        if not (3, 10) <= sys.version_info[:2] <= (3, 12):
            raise SystemExit("install uv, or run this with Python 3.10 to 3.12")
        if not paths.venv_python().exists():
            subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
        subprocess.run([python, "-m", "pip", "install", "-r", requirements], check=True)
    prefetch(python)
    print(f"ready: {venv}")


if __name__ == "__main__":
    main()
