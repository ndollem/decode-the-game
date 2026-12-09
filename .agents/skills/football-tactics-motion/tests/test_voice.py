import json
import wave

import numpy as np
import pytest

from ftm import paths, voice

TEXTS = ["nomor sembilan dikepung", "", "tapi masih ada ruang"]
HEARD = [("Nomor", 0.5, 0.8), ("sembilan", 0.8, 1.3), ("dikepung,", 1.3, 1.9),
         ("tapi", 3.0, 3.2), ("masih", 3.2, 3.5), ("ada", 3.5, 3.7), ("ruang.", 3.7, 4.2)]


def test_the_script_keeps_its_words_and_takes_the_times_heard():
    words, shares = voice.align(TEXTS, HEARD)
    assert words[1] == [] and shares == [1.0, 1.0, 1.0]
    assert words[0][2] == ("dikepung", 1.3, 1.9) and words[2][0] == ("tapi", 3.0, 3.2)


def test_words_heard_differently_share_the_time_of_what_was_heard():
    words, shares = voice.align(["skor tiga kosong sekarang"],
                                [("skor", 0.0, 0.4), ("3-0", 0.4, 1.4), ("sekarang", 1.4, 2.0)])
    assert [(w, round(a, 2), round(b, 2)) for w, a, b in words[0]][1:3] == [
        ("tiga", 0.4, 0.9), ("kosong", 0.9, 1.4)]
    assert shares == [0.5]


def test_a_sentence_that_was_never_said_is_noticed():
    _, shares = voice.align(["nomor sembilan dikepung", "kiper maju jauh"], HEARD[:3])
    assert shares == [1.0, 0.0]


def test_each_beat_gets_its_own_piece_of_the_recording():
    first, silent, last = voice.segments(voice.align(TEXTS, HEARD)[0])
    assert silent is None
    assert (first["start"], first["end"]) == (0.4, 2.15)
    assert (last["start"], last["end"]) == (2.9, 4.45)
    assert first["words"][0] == ["nomor", 0.1, 0.4]
    assert voice.minimums([first, silent, last]) == [1.9, 0.0, 1.7]


def test_pieces_never_overlap_when_there_is_no_pause():
    words = [[("satu", 0.5, 1.0)], [("dua", 1.1, 1.6)]]
    first, second = voice.segments(words)
    assert first["end"] == second["start"] == 1.05


def test_spoken_text_prefers_narration_and_lowers_headline_captions():
    assert voice.spoken({"narration": "Kiper *maju*"}) == "Kiper maju"
    assert voice.spoken({"captions": [{"text": "GOL DARI|*JAUH*"}]}) == "gol dari jauh"
    assert voice.spoken({}) == ""


def tone(path, seconds=1.0):
    t = np.arange(int(48000 * seconds)) / 48000
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(48000)
        out.writeframes((np.sin(2 * np.pi * 220 * t) * 3000).astype("<i2").tobytes())


EDIT = {"beats": [{"id": "a", "narration": "satu dua"}]}


def made(folder):
    room = folder / "voice"
    room.mkdir(exist_ok=True)
    tone(room / "rekaman.wav")
    voice.save(folder, room / "rekaman.wav", ["satu dua"],
               [{"start": 0.0, "end": 0.5, "words": [["satu", 0.1, 0.2], ["dua", 0.2, 0.3]]}])
    return room


def test_timing_is_dropped_when_the_script_or_the_recording_changes(tmp_path):
    room = made(tmp_path)
    assert voice.load(tmp_path, EDIT)["beats"][0]["end"] == 0.5
    assert voice.load(tmp_path, {**EDIT, "voice": False}) is None
    assert voice.load(tmp_path, {"beats": [{"id": "a", "narration": "lain"}]}) is None
    tone(room / "rekaman.wav", 2.0)
    assert voice.load(tmp_path, EDIT) is None


def test_only_one_recording_may_lie_in_the_voice_folder(tmp_path):
    room = made(tmp_path)
    tone(room / "voice.wav")
    tone(room / "auto.wav")
    assert voice.recording(tmp_path).name == "rekaman.wav"
    tone(room / "take2.mp3")
    with pytest.raises(SystemExit, match="take2.mp3"):
        voice.recording(tmp_path)


def test_the_recording_becomes_a_48k_mono_track(tmp_path):
    tone(tmp_path / "in.wav", 1.5)
    voice.to_wav(tmp_path / "in.wav", tmp_path / "out.wav")
    samples = voice.read(tmp_path / "out.wav")
    assert abs(len(samples) / 48000 - 1.5) < 0.05 and 0.05 < np.abs(samples).max() <= 1.0


@pytest.mark.skipif(not (paths.speech_model() / "model.bin").exists(), reason="speech model not installed")
def test_the_installed_recogniser_can_read_our_audio(tmp_path):
    tone(tmp_path / "in.wav", 1.0)
    assert isinstance(voice.transcribe(tmp_path / "in.wav", "id"), list)


def test_small_spelling_slips_of_the_recogniser_still_count():
    heard = [("Injuri", 0.0, 0.5), ("Time,", 0.5, 0.84), ("30,", 0.84, 1.4), ("dia", 3.04, 3.24),
             ("menemak!", 3.54, 3.98)]
    words, shares = voice.align(["Injury time tiga kosong", "Dia menembak!"], heard)
    assert shares == [0.5, 1.0]
    assert words[0][0] == ("Injury", 0.0, 0.5) and words[1][1] == ("menembak!", 3.54, 3.98)


def test_other_words_in_the_same_number_are_not_a_match():
    _, shares = voice.align(["kiper maju jauh"], [("halo", 0, 1), ("apa", 1, 2), ("kabar", 2, 3)])
    assert shares == [0.0]
