"""Voice-over made by Gemini TTS through an OmniRoute (OpenAI-compatible) gateway."""
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

from . import paths

MODEL = "google/gemini-3.8-flash-tts"   # the gateway's speech route knows it as google/, not gemini/
VOICE = "Charon"
STYLE = "energetic but clear football analyst, medium pace"
PAUSE = " <short pause> "
KEY = "OMNIROUTE_API_KEY"
URLS = ("OMNIROUTE_ENDPOINT_URL", "OMNIROUTE_ENDPOIN_URL")
NO_KEY = ("no voice yet. Either put the user's recording (mp3, wav, m4a) in the project's voice/ "
          f"folder, or let the user set {KEY} and {URLS[0]} in the environment, in a .env file "
          "of the workspace, or in ~/.football-tactics-motion/.env, and run this again")
HINTS = {400: "Check the model and voice name.", 401: "The key was refused.",
         403: "The key was refused.", 429: "The quota is used up: try again later, or use a recording.",
         502: "The gateway got no audio from Google: try again."}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect would carry the key to another address."""

    def redirect_request(self, *args, **kwargs):
        return None


def _read(file):
    found = {}
    for line in file.read_text(encoding="utf-8-sig").splitlines():   # Notepad may add a BOM
        name, equals, value = line.strip().removeprefix("export ").partition("=")
        if equals and not name.startswith("#"):
            found[name.strip()] = value.strip().strip("\"'")
    return found


def _sources(start):
    yield os.environ
    start = Path(start).resolve()
    near = [folder / ".env" for folder in (start, *start.parents)]
    for file in [*near, paths.home() / ".env"]:
        if file.is_file():
            yield _read(file)


def settings(start="."):
    """(address, key) from the environment, else the nearest .env above `start`, else the one in
    the tool folder.

    Both come from the same place, so a stray file cannot redirect somebody else's key.
    """
    for found in _sources(start):
        if not found.get(KEY):
            continue
        url = next((found[name] for name in URLS if found.get(name)), "").rstrip("/")
        if not url:
            raise SystemExit(f"{KEY} is set but {URLS[0]} is not beside it")
        parts = urlparse(url)
        if parts.scheme != "https" and parts.hostname not in ("localhost", "127.0.0.1", "::1"):
            raise SystemExit(f"{URLS[0]} must start with https://")
        return url, found[KEY]
    raise SystemExit(NO_KEY)


def synthesize(texts, voice=VOICE, style=STYLE, model=MODEL, where=".", send=None):
    """One WAV file saying the sentences in order: one request per video."""
    url, key = settings(where)
    body = {"model": model, "voice": voice, "instructions": style,
            "input": PAUSE.join(t for t in texts if t), "response_format": "wav"}
    request = urllib.request.Request(
        url + "/audio/speech", data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    send = send or urllib.request.build_opener(NoRedirect).open
    try:
        with send(request, timeout=180) as reply:
            data = reply.read()
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace").replace(key, "<key>")[:400]
        raise SystemExit(f"speech failed ({error.code}). {HINTS.get(error.code, '')}\n{detail}")
    except urllib.error.URLError as error:
        raise SystemExit(f"cannot reach {url}: {error.reason}")
    if not data.startswith(b"RIFF"):
        raise SystemExit(f"the gateway returned no audio: {data[:200]!r}")
    return data
