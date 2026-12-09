"""Check a finished render. python run.py verify <project>"""
import argparse
import json
import re
import subprocess
from pathlib import Path

import cv2
import numpy as np

import build
from ftm import editmap, scene as scenes, video, voice


def peak_db(path):
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-vn", "-af", "volumedetect",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    found = re.search(r"max_volume: (-?[\d.]+) dB", log)
    return float(found[1]) if found else None


def ring_closeups(final, scene, out):
    """One crop per ringed player every half second, to see that the feet are in the ring."""
    wanted = []
    for half in range(1, int(scene["duration"] * 2) + 1):
        t = half * 0.5
        number = min(len(scene["frames"]) - 1, round(t * scene["fps"]))
        spots = scene["frames"][number]["p"]
        for effect in scene["effects"]:
            if effect["type"] == "ring" and effect["start"] + 0.45 <= t <= effect["end"]:
                wanted += [(number, key, spots[key]) for key in effect["keys"] if key in spots]
    if not wanted:
        return 0
    cells = []
    frames = video.frames_by_index(final, [number for number, _, _ in wanted])
    for (number, key, spot), image in zip(wanted, frames):
        x = int(min(max(spot[0], 0), image.shape[1]))
        y = int(min(max(spot[1], 0), image.shape[0]))
        padded = cv2.copyMakeBorder(image, 200, 200, 200, 200, cv2.BORDER_CONSTANT)
        cell = padded[y + 30:y + 270, x + 80:x + 320].copy()
        for thickness, ink in ((4, (0, 0, 0)), (1, (0, 255, 255))):
            cv2.putText(cell, f"{number / scene['fps']:.1f} {key}", (4, 16),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, ink, thickness)
        cells.append(cell)
    columns = min(8, len(cells))
    cells += [np.zeros_like(cells[0])] * (-len(cells) % columns)
    cv2.imwrite(str(out), np.vstack([np.hstack(cells[i:i + columns])
                                     for i in range(0, len(cells), columns)]))
    return len(wanted)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check a finished render.")
    parser.add_argument("project")
    args = parser.parse_args(argv)
    folder = Path(args.project)
    described = folder / "build" / "scene.json"
    if not described.exists():
        raise SystemExit("nothing to verify: run build first")
    edit = editmap.load(folder / "edit-map.json")
    scene = json.loads(described.read_text(encoding="utf-8"))
    final = folder / "render" / scene.get("video", "final.mp4")   # what was built last
    if not final.exists():
        raise SystemExit(f"nothing to verify: render/{final.name} is missing, run build")
    footage = final.name != "final.mp4"
    size = (scene["layout"].get("width", 1080), scene["layout"].get("canvas", 1920))
    info = video.probe(final)
    checks = [
        (f"ukuran {size[0]}x{size[1]}", (info["width"], info["height"]) == size),
        (f"{edit['fps']} fps", round(info["fps"]) == edit["fps"]),
        ("durasi sesuai edit map", abs(info["frames"] / info["fps"] - scene["duration"]) < 0.1),
        ("render lebih baru dari edit-map",
         final.stat().st_mtime >= (folder / "edit-map.json").stat().st_mtime),
    ]
    if not footage and voice.wanted(edit):
        timing, spans = folder / "voice" / "timing.json", scene.get("voice", [])
        checks += [
            ("ada voice-over", bool(spans) and voice.load(folder, edit) is not None),
            ("narasi selesai sebelum video habis",
             all(end <= scene["duration"] + 0.05 for _, end in spans)),
            ("render lebih baru dari suara",
             timing.exists() and final.stat().st_mtime >= timing.stat().st_mtime),
        ]
    if edit.get("sfx", True) or scene.get("voice"):
        peak = peak_db(final)
        checks.append(("suara ada dan tidak pecah", peak is not None and -30 < peak < -0.5))

    build.sheet(final, folder / "render" / "sheet.jpg")
    rings = ring_closeups(final, scene, folder / "render" / "rings.jpg")
    lines = [f"# Laporan cek: {final.name}", ""]
    lines += [f"- {'OK' if ok else 'GAGAL'}: {name}" for name, ok in checks]
    lines += ["", "## Lihat dengan mata", "",
              "- `sheet.jpg`: teks utuh dan di area aman, grafis tidak menimpa badan, "
              "tidak ada efek nyasar di sekitar potongan."]
    if rings:
        lines.append(f"- `rings.jpg` ({rings} potongan): kaki ada di dalam ring dan "
                     "pemainnya benar.")
    lines += [f"- PERIKSA: {line}" for line in scenes.offscreen(scene)]
    (folder / "render" / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    if not all(ok for _, ok in checks):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
