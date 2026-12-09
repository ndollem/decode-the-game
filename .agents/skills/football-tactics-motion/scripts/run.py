"""Single entry point: run.py <script|test> [args], with any Python 3."""
import os
import subprocess
import sys
from pathlib import Path

from ftm import paths

HERE = Path(__file__).resolve().parent


def command(name, args):
    if name == "test":
        return [str(paths.venv_python()), "-m", "pytest", str(HERE.parent / "tests"), *args]
    script = HERE / f"{name}.py"
    if not script.exists():
        raise SystemExit(f"unknown command: {name}")
    return [str(paths.venv_python()), str(script), *args]


def environment():
    env = dict(os.environ)
    env.setdefault("RF_HOME", str(paths.home() / "models"))
    env.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    env.setdefault("PYTHONUTF8", "1")      # Windows would otherwise write cp1252
    return env


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    if not paths.venv_python().exists():
        raise SystemExit("environment missing: run setup_env.py first")
    raise SystemExit(subprocess.run(command(sys.argv[1], sys.argv[2:]), env=environment()).returncode)


if __name__ == "__main__":
    main()
