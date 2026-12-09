"""Where the environment and model weights live, on any machine. Standard library only."""
import os
from pathlib import Path


def home():
    return Path(os.environ.get("FTM_HOME") or Path.home() / ".football-tactics-motion")


def venv_python():
    sub = ("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")
    return home().joinpath("venv", *sub)


def speech_model():
    return home() / "models" / "whisper-small"
