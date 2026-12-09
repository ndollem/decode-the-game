"""Install the football tactics skill on an editor's computer.

uv run --no-project --python 3.12 install.py
Standard library only. Safe to run again: finished steps are skipped or refreshed.
"""
import argparse
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

NAME = "football-tactics-motion"
HYPERFRAMES = "0.10.22"
NEED_GB = 6
SKILL_FOLDERS = (".claude/skills", ".agents/skills")      # Claude Code, Codex
KEY_TEMPLATE = ("# Hanya untuk suara otomatis. Isi sendiri, jangan kirim lewat chat.\n"
                "OMNIROUTE_ENDPOINT_URL=\nOMNIROUTE_API_KEY=\n")
INSTALL = {
    "Darwin": {"node": "brew install node", "ffmpeg": "brew install ffmpeg"},
    "Windows": {"node": "winget install --id=OpenJS.NodeJS.LTS -e",
                "ffmpeg": "winget install ffmpeg"},
}


def unsupported(system, machine, mac_version):
    """Why this computer cannot run the skill, or None."""
    if system == "Darwin":
        if machine != "arm64":
            return "Mac Intel tidak didukung: pelacak pemain butuh Apple Silicon (M1 atau lebih baru)."
        if int(mac_version.split(".")[0] or 0) < 15:
            return f"macOS {mac_version} terlalu lama: butuh macOS 15 atau lebih baru."
        return None
    if system == "Windows":
        return None if machine.upper() == "AMD64" else "Windows ARM tidak didukung."
    return f"{system} tidak didukung: hanya macOS dan Windows."


def says(command):
    return subprocess.run(command, capture_output=True, text=True).stdout


def missing(system, which, says):
    """One line per system tool that must be installed first, with the command for it."""
    node, ffmpeg = which("node"), which("ffmpeg")
    lines = []
    version = says([node, "--version"]).strip().lstrip("v") if node else ""
    if tuple(int(p) for p in (version or "0.0").split(".")[:2]) < (22, 19):
        lines.append(f"Node 22.19 ke atas: {INSTALL[system]['node']}")
    if (not ffmpeg or not which("ffprobe")
            or "libvpx-vp9" not in says([ffmpeg, "-hide_banner", "-encoders"])):
        lines.append(f"FFmpeg dengan libvpx-vp9: {INSTALL[system]['ffmpeg']}")
    return lines


def place(source, skills, backup):
    """Copy the skill into one app's skill folder, keeping what was there."""
    target = skills / NAME
    if target.exists():
        version = target / "VERSION"
        old = version.read_text(encoding="utf-8").strip() if version.exists() else "lama"
        backup.mkdir(parents=True, exist_ok=True)
        shutil.move(target, backup / f"{old}-{time.time_ns()}")
    shutil.copytree(source, target,
                    ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", ".DS_Store"))
    return target


def workspace(given, target):
    for source in given.rglob("*"):
        copy = target / source.relative_to(given)
        if source.is_dir():
            copy.mkdir(parents=True, exist_ok=True)
        elif not copy.exists():
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, copy)
    for folder in ("footage", "projects"):
        (target / folder).mkdir(parents=True, exist_ok=True)


def key_file(path):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(KEY_TEMPLATE, encoding="utf-8")


def main(argv=None, root=None, run=subprocess.run, computer=None, which=shutil.which,
         says=says, free_gb=None):
    parser = argparse.ArgumentParser(description="Install the football tactics skill.")
    parser.add_argument("--home", help="for testing: put everything under this folder")
    args = parser.parse_args(argv)
    root = Path(root or Path(__file__).resolve().parent)
    home = Path(args.home).resolve() if args.home else Path.home()
    system, machine, mac = computer or (platform.system(), platform.machine(),
                                        platform.mac_ver()[0])

    problem = unsupported(system, machine, mac)
    if problem:
        raise SystemExit(problem)
    free = free_gb if free_gb is not None else shutil.disk_usage(Path.home()).free / 1e9
    if free < NEED_GB:
        raise SystemExit(f"Ruang kosong {free:.0f} GB, butuh minimal {NEED_GB} GB.")
    lacking = missing(system, which, says)
    if lacking:
        raise SystemExit("Pasang dulu yang berikut, tutup dan buka lagi aplikasinya, lalu "
                         "jalankan installer lagi:\n  " + "\n  ".join(lacking))

    ftm = home / ".football-tactics-motion" if args.home else Path(
        os.environ.get("FTM_HOME") or home / ".football-tactics-motion")
    env = {**os.environ, "FTM_HOME": str(ftm), "PYTHONUTF8": "1",
           "HYPERFRAMES_NO_TELEMETRY": "1", "HYPERFRAMES_NO_UPDATE_CHECK": "1"}

    def step(title, command):
        print(f"== {title}", flush=True)
        try:
            run(command, check=True, env=env)
        except subprocess.CalledProcessError:
            raise SystemExit(f"Berhenti di langkah '{title}'. Perbaiki pesan di atas, lalu "
                             "jalankan installer lagi.")

    hyperframes = which("hyperframes")
    if not hyperframes or HYPERFRAMES not in says([hyperframes, "--version"]):
        step("memasang perender", [which("npm"), "install", "-g", f"hyperframes@{HYPERFRAMES}"])
    placed = [place(root / "skill" / NAME, home / folder, ftm / "backup")
              for folder in SKILL_FOLDERS]
    scripts = placed[0] / "scripts"
    step("mengunduh paket dan model (sekitar 2 GB)", [sys.executable, str(scripts / "setup_env.py")])
    target = home / "DecodeTheGame"
    workspace(root / "workspace", target)
    key_file(ftm / ".env")
    step("uji pasang", [sys.executable, str(scripts / "run.py"), "doctor"])
    print(f"\nSIAP\nSkill: {', '.join(str(p) for p in placed)}\nFolder kerja: {target}\n"
          f"Kunci suara otomatis (opsional): {ftm / '.env'}")


if __name__ == "__main__":
    main()
