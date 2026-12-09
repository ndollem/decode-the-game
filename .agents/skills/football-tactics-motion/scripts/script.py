"""Write script.md, the voice-over text with its timing. python run.py script <project>"""
import argparse
from pathlib import Path

from ftm import editmap, timeline, voice

WORDS_PER_SECOND = 2.5  # a calm narrator; the real recording decides the final timing


def main(argv=None):
    parser = argparse.ArgumentParser(description="Write script.md, the voice-over text with its timing.")
    parser.add_argument("project")
    args = parser.parse_args(argv)
    folder = Path(args.project)
    edit = editmap.load(folder / "edit-map.json")
    problems = editmap.check_shape(edit)
    if problems:
        raise SystemExit("edit-map.json:\n  " + "\n  ".join(problems))
    timing = voice.load(folder, edit)
    plan = timeline.plan(edit, voice.minimums(timing["beats"]) if timing else None)
    lines = ["# Naskah voice-over", "",
             f"Total {plan['duration']:.1f} detik {'dengan' if timing else 'tanpa'} suara.",
             "Rekam seluruh naskah berurutan dalam satu file (mp3, wav, atau m4a), beri jeda "
             "singkat antar bagian, lalu taruh di `voice/`. Tanpa rekaman, suara bisa dibuat "
             "otomatis.",
             "Jatah kata adalah perkiraan (2,5 kata per detik). Kalimat yang lebih panjang "
             "membuat gambar ditahan lebih lama.", "",
             "| Bagian | Detik | Jatah kata | Naskah |", "|---|---|---|---|"]
    for i, beat in enumerate(edit["beats"]):
        start, end = plan["starts"][i], plan["ends"][i]
        budget, text = int((end - start) * WORDS_PER_SECOND), voice.spoken(beat)
        long = (f" **(panjang: {len(text.split())} kata)**"
                if not timing and len(text.split()) > budget else "")
        lines.append(f"| {beat['id']} | {start:.1f}–{end:.1f} | {budget} | "
                     f"{text or '(tanpa suara)'}{long} |")
    (folder / "script.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"script: {folder / 'script.md'}")


if __name__ == "__main__":
    main()
