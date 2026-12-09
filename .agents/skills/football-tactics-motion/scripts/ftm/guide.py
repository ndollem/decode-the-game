"""What an editor needs next to the footage: when each point is on screen."""


def write(path, beats, plan):
    rows = ["# Panduan footage", "",
            f"Durasi {plan['duration']:.1f} detik. Tanpa judul, caption, kartu penutup, "
            "dan voice-over.", "",
            "| Detik | Yang diperlihatkan | Usulan narasi |", "|---|---|---|"]
    rows += [f"| {plan['starts'][i]:.1f}-{plan['ends'][i]:.1f} | {_cell(beat['point'])} "
             f"| {_cell(beat.get('narration', '-'))} |" for i, beat in enumerate(beats)]
    rows += ["", "Suara asli pertandingan tidak ikut. Sebelum tayang, pastikan footage boleh "
             "dipublikasikan dan cantumkan kreditnya."]
    path.parent.mkdir(exist_ok=True)
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def _cell(text):
    return " ".join(text.replace("|", "/").split()) or "-"
