"""Is this machine ready to make videos? python run.py doctor [--quick]"""
import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np

import build
import setup_env
from ftm import paths, renderer, tracks, tts, video


def _says(command):
    found = shutil.which(command[0])
    if not found:
        return ""
    return subprocess.run([found, *command[1:]], capture_output=True, text=True).stdout


def _has_gsap():
    try:
        return renderer.gsap().is_file()
    except (SystemExit, subprocess.CalledProcessError):
        return False


def sample(folder):
    """A one second project with hand-made analysis: it exercises matte, encoder and renderer."""
    folder = Path(folder)
    (folder / "analysis").mkdir(parents=True)
    frames = []
    for i in range(30):
        image = np.full((1080, 1920, 3), (110, 190, 150), np.uint8)
        image[500:640, 900 + i:950 + i] = (60, 110, 230)
        frames.append(image)
    video.write_video(frames, folder / "analysis" / "source.mp4", (1920, 1080), 30)
    boxes = {i: [900 + i, 500, 950 + i, 640, 0.9] for i in range(30)}
    tracks.save(folder / "analysis" / "tracks.json", {
        "fps": 30, "size": [1920, 1080], "frames": 30, "teams": {}, "ball": {},
        "players": {"P1": {"boxes": boxes, "team": "A"}},
        "detections": {i: [boxes[i][:4]] for i in boxes}})
    (folder / "analysis" / "camera.json").write_text(json.dumps(
        {"matrices": [np.eye(3).tolist()] * 30, "cuts": [], "inliers": [1] * 30}))
    (folder / "edit-map.json").write_text(json.dumps({
        "fps": 30, "output": "footage", "ratio": "9:16", "sfx": False,
        "players": {"satu": {"frame": 0, "at": [925, 640]}},
        "beats": [{"id": "uji", "point": "uji pasang", "in": 0.0, "out": 1.0,
                   "narration": "uji pasang",
                   "effects": [{"type": "ring", "targets": ["satu"]}]}]}), encoding="utf-8")
    (folder / "story.md").write_text("Status: DISETUJUI\n", encoding="utf-8")
    return folder


def _detector_runs():
    from ftm import detect
    detect.Detector("small")(np.zeros((360, 640, 3), np.uint8))
    return True


def _render_runs():
    with tempfile.TemporaryDirectory() as scratch:
        project = sample(Path(scratch) / "contoh")
        build.main([str(project), "--draft"])
        return (project / "render" / "draft-footage-9x16.mp4").is_file()


def _passes(test):
    try:
        return bool(test())
    except (Exception, SystemExit) as error:      # report every failure, never stop at one
        print(f"  {error}")
        return False


def checks(quick):
    """(name, test, what to do when it fails)"""
    setup = "jalankan setup_env.py lagi"
    listed = [
        ("Node 22.19 ke atas", lambda: setup_env.node_ok(_says(["node", "--version"]) or "v0.0"),
         "pasang Node LTS, lalu buka ulang aplikasi"),
        ("FFmpeg dan FFprobe dengan libvpx-vp9",
         lambda: shutil.which("ffprobe") and "libvpx-vp9" in _says(["ffmpeg", "-hide_banner", "-encoders"]),
         "pasang FFmpeg, lalu buka ulang aplikasi"),
        (f"HyperFrames {renderer.VERSION}",
         lambda: renderer.VERSION in _says(["hyperframes", "--version"]),
         f"npm install -g hyperframes@{renderer.VERSION}"),
        ("GSAP di dalam HyperFrames", _has_gsap, f"npm install -g hyperframes@{renderer.VERSION}"),
        ("bobot pelacak pemain",
         lambda: (paths.home() / "models" / setup_env.WEIGHTS).is_file(), setup),
        ("model suara", lambda: (paths.speech_model() / "model.bin").is_file(), setup),
    ]
    if not quick:
        listed += [("pelacak pemain jalan", _detector_runs, setup),
                   ("render uji 1 detik", _render_runs, "baca keluaran perender di atas")]
    return listed


def main(argv=None):
    parser = argparse.ArgumentParser(description="Is this machine ready to make videos?")
    parser.add_argument("--quick", action="store_true", help="skip the detector and the test render")
    args = parser.parse_args(argv)
    failed = 0
    for name, test, advice in checks(args.quick):
        if _passes(test):
            print(f"OK: {name}")
        else:
            failed += 1
            print(f"GAGAL: {name} -> {advice}")
    try:
        tts.settings(Path.cwd())
        print("kunci suara: ada")
    except SystemExit:
        print("kunci suara: belum ada (footage tidak membutuhkannya)")
    if failed:
        raise SystemExit(1)
    print("SIAP")


if __name__ == "__main__":
    main()
