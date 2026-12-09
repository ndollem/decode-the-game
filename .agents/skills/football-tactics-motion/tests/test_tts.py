import io
import json
import urllib.error

import pytest

from ftm import tts

NAMES = ("OMNIROUTE_API_KEY", "OMNIROUTE_ENDPOINT_URL", "OMNIROUTE_ENDPOIN_URL")


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch, tmp_path):
    for name in NAMES:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("FTM_HOME", str(tmp_path / "ftm"))


def configured(monkeypatch, url="https://gateway.test/v1/"):
    monkeypatch.setenv("OMNIROUTE_API_KEY", "kunci-uji")
    monkeypatch.setenv("OMNIROUTE_ENDPOINT_URL", url)


class Reply(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def test_one_request_carries_the_whole_script(monkeypatch, tmp_path):
    configured(monkeypatch)
    seen = []

    def send(request, timeout):
        seen.append(request)
        return Reply(b"RIFFxxxx")

    made = tts.synthesize(["Satu.", "", "Dua."], "Puck", "calm", where=tmp_path, send=send)
    assert made == b"RIFFxxxx"
    request, = seen
    assert request.full_url == "https://gateway.test/v1/audio/speech"
    assert json.loads(request.data) == {
        "model": "google/gemini-3.8-flash-tts", "voice": "Puck", "instructions": "calm",
        "input": "Satu. <short pause> Dua.", "response_format": "wav"}
    assert request.headers["Authorization"] == "Bearer kunci-uji"


def test_the_key_and_address_come_from_the_nearest_env_file(tmp_path):
    (tmp_path / ".env").write_text(
        'export OMNIROUTE_ENDPOIN_URL="https://jauh.test/v1"\nOMNIROUTE_API_KEY=dari-file\n')
    project = tmp_path / "projects" / "laga"
    project.mkdir(parents=True)
    assert tts.settings(project) == ("https://jauh.test/v1", "dari-file")


def test_the_environment_wins_and_never_borrows_the_address_of_a_file(monkeypatch, tmp_path):
    (tmp_path / ".env").write_text(
        "OMNIROUTE_ENDPOINT_URL=https://orang-lain.test/v1\nOMNIROUTE_API_KEY=file\n")
    configured(monkeypatch)
    assert tts.settings(tmp_path) == ("https://gateway.test/v1", "kunci-uji")
    monkeypatch.delenv("OMNIROUTE_ENDPOINT_URL")
    with pytest.raises(SystemExit, match="OMNIROUTE_ENDPOINT_URL"):
        tts.settings(tmp_path)


def test_the_key_is_only_sent_over_a_safe_address(monkeypatch, tmp_path):
    configured(monkeypatch, "http://gateway.test/v1")
    with pytest.raises(SystemExit, match="https"):
        tts.settings(tmp_path)
    configured(monkeypatch, "http://localhost:20128/v1")
    assert tts.settings(tmp_path)[0] == "http://localhost:20128/v1"
    assert tts.NoRedirect().redirect_request(None, None, 302, "", {}, "https://x.test") is None


def test_without_a_key_it_says_what_the_user_can_do(tmp_path):
    with pytest.raises(SystemExit) as refused:
        tts.synthesize(["Satu."], where=tmp_path, send=None)
    assert "OMNIROUTE_API_KEY" in str(refused.value) and "voice/" in str(refused.value)


def test_a_used_up_quota_is_explained_without_showing_the_key(monkeypatch, tmp_path):
    configured(monkeypatch)

    def send(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 429, "Too Many", {},
                                     io.BytesIO(b'{"error": "quota for kunci-uji"}'))

    with pytest.raises(SystemExit) as refused:
        tts.synthesize(["Satu."], where=tmp_path, send=send)
    assert "429" in str(refused.value) and "kunci-uji" not in str(refused.value)


def test_a_reply_without_audio_is_an_error(monkeypatch, tmp_path):
    configured(monkeypatch)
    with pytest.raises(SystemExit, match="no audio"):
        tts.synthesize(["Satu."], where=tmp_path, send=lambda r, timeout: Reply(b'{"ok": true}'))


def test_the_team_key_file_in_the_tool_folder_comes_last(tmp_path):
    (tmp_path / "ftm").mkdir()
    (tmp_path / "ftm" / ".env").write_text(
        "OMNIROUTE_ENDPOINT_URL=https://tim.test/v1\nOMNIROUTE_API_KEY=tim\n")
    work = tmp_path / "kerja" / "laga"
    work.mkdir(parents=True)
    assert tts.settings(work) == ("https://tim.test/v1", "tim")
    (tmp_path / "kerja" / ".env").write_text(
        "OMNIROUTE_ENDPOINT_URL=https://sendiri.test/v1\nOMNIROUTE_API_KEY=sendiri\n")
    assert tts.settings(work) == ("https://sendiri.test/v1", "sendiri")


def test_an_empty_key_file_counts_as_no_key(tmp_path):
    (tmp_path / "ftm").mkdir()
    (tmp_path / "ftm" / ".env").write_text("OMNIROUTE_ENDPOINT_URL=\nOMNIROUTE_API_KEY=\n")
    with pytest.raises(SystemExit, match="no voice yet"):
        tts.settings(tmp_path)
