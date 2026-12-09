"""Voice-over: split one recording into the beats of the edit map and time every word."""
import difflib
import hashlib
import json
import subprocess
import wave
from pathlib import Path

import numpy as np

from . import captions, paths

RATE = 48000
LEAD, TAIL = 0.1, 0.25      # silence kept around the speech of a beat
GAP = 0.15                  # picture left after a beat's speech before the next beat
HEARD = 0.5                 # share of a sentence that must be recognised to accept it
ALIKE = 0.6                 # spelling similarity that still counts as the same word
AUDIO = (".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac")
OURS = ("voice.wav", "auto.wav", "checking.wav")


def spoken(beat):
    text = beat.get("narration")
    if not text:  # captions are written in capitals, which a synthetic voice may spell out
        text = " ".join(c["text"] for c in beat.get("captions", [])).lower()
    return " ".join(text.replace("|", " ").replace("*", "").split())


def wanted(edit):
    return edit.get("voice") is not False and any(spoken(b) for b in edit["beats"])


def _alike(a, b):
    return difflib.SequenceMatcher(None, a, b, False).ratio() >= ALIKE


def align(texts, heard):
    """Times in the recording for the words of every beat's sentence.

    The words stay the script's; only the times come from what was heard.
    `heard` is [(word, start, end)]. Returns (words per beat as (word, start, end),
    share of each sentence that was recognised).
    """
    script = [(number, word) for number, text in enumerate(texts) for word in text.split()]
    ours = [captions.plain(word) for _, word in script]
    theirs = [captions.plain(word) for word, _, _ in heard]
    times, found = [(0.0, 0.0)] * len(script), [False] * len(script)
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ours, theirs, False).get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                times[i1 + k], found[i1 + k] = tuple(heard[j1 + k][1:]), True
        elif i2 > i1:  # heard differently, or not at all
            left = heard[j1][1] if j2 > j1 else (heard[j1 - 1][2] if j1 else 0.0)
            step = (heard[j2 - 1][2] - left) / (i2 - i1) if j2 > j1 else 0.0
            paired = i2 - i1 == j2 - j1     # word for word: each keeps its own time
            for k in range(i2 - i1):
                times[i1 + k] = (tuple(heard[j1 + k][1:]) if paired
                                 else (left + k * step, left + (k + 1) * step))
                found[i1 + k] = any(_alike(ours[i1 + k], word) for word in theirs[j1:j2])
    words, hits = [[] for _ in texts], [0] * len(texts)
    for (number, word), (start, end), hit in zip(script, times, found):
        words[number].append((word, round(start, 3), round(end, 3)))
        hits[number] += hit
    return words, [hits[i] / len(w) if w else 1.0 for i, w in enumerate(words)]


def segments(words):
    """The piece of the recording each beat plays; word times become relative to it."""
    talking = [i for i, w in enumerate(words) if w]
    out = [None] * len(words)
    for position, number in enumerate(talking):
        first, last = words[number][0][1], words[number][-1][2]
        start, end = max(0.0, first - LEAD), last + TAIL
        if position:
            start = max(start, (words[talking[position - 1]][-1][2] + first) / 2)
        if position + 1 < len(talking):
            end = min(end, (last + words[talking[position + 1]][0][1]) / 2)
        start, end = round(start, 3), round(max(end, start), 3)
        out[number] = {"start": start, "end": end, "words": [
            [word, round(a - start, 3), round(b - start, 3)] for word, a, b in words[number]]}
    return out


def minimums(parts):
    """Seconds each beat must last to hold its speech."""
    return [round(p["end"] - p["start"] + GAP, 3) if p else 0.0 for p in parts]


def to_wav(source, target):
    """Any audio file to the 48 kHz mono track the video uses, at a steady loudness."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(source), "-af",
                    "loudnorm=I=-16:TP=-3:LRA=11", "-ar", str(RATE), "-ac", "1",
                    "-c:a", "pcm_s16le", str(target)], check=True)


def read(path):
    with wave.open(str(path), "rb") as clip:
        return np.frombuffer(clip.readframes(clip.getnframes()), "<i2").astype(float) / 32767


def _samples(path):
    """16 kHz mono for the recogniser, decoded by FFmpeg: faster-whisper's own decoder
    breaks with newer versions of the `av` package."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1",
                          "-ar", "16000", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.float32)


def transcribe(path, language):
    """[(word, start, end)] heard in the recording."""
    model_dir = paths.speech_model()
    if not (model_dir / "model.bin").exists():
        raise SystemExit("speech model missing: run setup_env.py (it downloads about 0.5 GB; "
                         "ask the user first)")
    from faster_whisper import WhisperModel
    model = WhisperModel(str(model_dir), device="cpu", compute_type="int8")
    segments_found, _ = model.transcribe(_samples(path), language=language, word_timestamps=True,
                                         vad_filter=True)
    return [(w.word.strip(), w.start, w.end) for s in segments_found for w in s.words]


def recording(folder):
    """The user's own recording in voice/, or None."""
    found = sorted(p for p in (Path(folder) / "voice").glob("*")
                   if p.suffix.lower() in AUDIO and p.name not in OURS)
    if len(found) > 1:
        raise SystemExit("keep one recording in voice/, move the others away: "
                         + ", ".join(p.name for p in found))
    return found[0] if found else None


def fingerprint(data):
    return hashlib.sha1(json.dumps(data, ensure_ascii=False).encode("utf-8")).hexdigest()


def _stamp(source):
    return [source.name, hashlib.sha1(source.read_bytes()).hexdigest()]


def save(folder, source, texts, parts):
    (Path(folder) / "voice" / "timing.json").write_text(json.dumps(
        {"source": _stamp(source), "script": fingerprint(texts), "beats": parts},
        ensure_ascii=False, indent=1), encoding="utf-8")


def load(folder, edit):
    """The timing of the voice-over, or None when there is none for this script and recording."""
    path = Path(folder) / "voice" / "timing.json"
    if edit.get("voice") is False or not path.exists():
        return None
    made = json.loads(path.read_text(encoding="utf-8"))
    source = recording(folder) or Path(folder) / "voice" / "auto.wav"
    current = (source.exists() and made["source"] == _stamp(source)
               and made["script"] == fingerprint([spoken(b) for b in edit["beats"]]))
    return made if current else None
