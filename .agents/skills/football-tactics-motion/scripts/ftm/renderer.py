"""The installed HyperFrames package. Standard library only."""
import shutil
import subprocess
from pathlib import Path

VERSION = "0.10.22"
# The renderer must not report usage, ask agents for ratings, or replace its pinned version.
ENV = {"HYPERFRAMES_NO_TELEMETRY": "1", "HYPERFRAMES_NO_UPDATE_CHECK": "1",
       "HYPERFRAMES_NO_AUTO_INSTALL": "1"}


def gsap():
    """The GSAP copy that comes inside HyperFrames, so a render needs no download."""
    npm = shutil.which("npm")
    if not npm:
        raise SystemExit("npm not found: install Node.js, then run setup_env.py")
    root = subprocess.run([npm, "root", "-g"], capture_output=True, text=True,
                          check=True).stdout.strip()
    found = Path(root, "hyperframes", "dist", "vendor", "npm", "gsap@3.15.0", "dist",
                 "gsap.min.js")
    if not found.is_file():
        raise SystemExit(f"GSAP not found: npm install -g hyperframes@{VERSION}")
    return found
