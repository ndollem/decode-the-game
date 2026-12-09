import wave

import numpy as np

from ftm import sound


def test_sounds_follow_effects_without_piling_up(tmp_path):
    items = [{"type": "ring", "start": 1.0}, {"type": "ring", "start": 1.05},
             {"type": "slam", "start": 1.5}]
    assert sound.events(items) == [(1.0, "pop"), (1.5, "impact")]
    path = tmp_path / "s.wav"
    sound.write(items, 2.0, path)
    with wave.open(str(path)) as clip:
        assert clip.getframerate() == 48000 and clip.getnframes() == 96001
        data = np.frombuffer(clip.readframes(clip.getnframes()), "<i2")
    assert not data[:47000].any() and np.abs(data[48000:52000]).max() > 1000


def test_the_mix_never_clips(tmp_path):
    items = [{"type": kind, "start": 0.1} for kind in ("slam", "ring", "zone")]
    path = tmp_path / "s.wav"
    sound.write(items, 1.0, path)
    with wave.open(str(path)) as clip:
        data = np.frombuffer(clip.readframes(clip.getnframes()), "<i2").astype(int)
    assert 18000 < np.abs(data).max() <= 30000


def test_the_voice_is_placed_and_the_effects_make_room(tmp_path):
    path = tmp_path / "s.wav"
    sound.write([{"type": "slam", "start": 0.0}], 2.0, path,
                clips=[(1.0, np.full(4800, 0.5))], level=0.0)
    with wave.open(str(path)) as clip:
        data = np.frombuffer(clip.readframes(clip.getnframes()), "<i2")
    assert not data[:47900].any() and data[48100] == int(0.5 * 32767)
