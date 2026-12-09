"""Time the voice-over: the user's recording, or one made by Gemini TTS through OmniRoute.

python run.py voice <project> [--file recording.mp3]
"""
import argparse
import json
import shutil
from pathlib import Path

from ftm import editmap, timeline, tts, voice as speech


def generate(room, texts, choices):
    """voice/auto.wav, made again only when the words or the voice change."""
    settings = (choices.get("name", tts.VOICE), choices.get("style", tts.STYLE),
                choices.get("model", tts.MODEL))
    target, note = room / "auto.wav", room / "auto.json"
    wanted = speech.fingerprint([[t for t in texts if t], *settings])  # what is actually sent
    if target.exists() and note.exists() and json.loads(note.read_text())["of"] == wanted:
        print("reusing the generated voice")
        return target
    target.write_bytes(tts.synthesize(texts, *settings, where=room))
    note.write_text(json.dumps({"of": wanted}))
    print(f"generated with {settings[2]}, voice {settings[0]}")
    return target


def main(argv=None):
    parser = argparse.ArgumentParser(description="Time the voice-over of a project.")
    parser.add_argument("project")
    parser.add_argument("--file", help="the user's recording; it is copied into voice/")
    args = parser.parse_args(argv)
    folder = Path(args.project)
    edit = editmap.load(folder / "edit-map.json")
    problems = editmap.check_shape(edit)
    if problems:
        raise SystemExit("edit-map.json:\n  " + "\n  ".join(problems))
    if not speech.wanted(edit):
        raise SystemExit('nothing to voice: "voice" is false, or no beat has words')
    texts = [speech.spoken(beat) for beat in edit["beats"]]

    room = folder / "voice"
    room.mkdir(exist_ok=True)
    if args.file:
        given = Path(args.file)
        if not given.is_file() or given.suffix.lower() not in speech.AUDIO:
            raise SystemExit(f"{given} is not an audio file ({', '.join(speech.AUDIO)})")
        if given.resolve() != (room / given.name).resolve():
            shutil.copyfile(given, room / given.name)
    source = speech.recording(folder)
    if source is None:
        if editmap.is_footage(edit):
            raise SystemExit("footage has no voice-over, so none is generated; to time it to a "
                             "presenter's recording, give that with --file")
        source = generate(room, texts, edit.get("voice") or {})
    speech.to_wav(source, room / "checking.wav")
    heard = speech.transcribe(room / "checking.wav", edit.get("language", "id"))
    words, shares = speech.align(texts, heard)
    lost = [f"  {beat['id']}: \"{texts[i]}\" ({shares[i]:.0%} recognised)"
            for i, beat in enumerate(edit["beats"]) if shares[i] < speech.HEARD]
    if lost:
        raise SystemExit("these sentences were not found in " + source.name + ":\n"
                         + "\n".join(lost) + "\nheard: " + " ".join(w for w, _, _ in heard)
                         + "\nAsk the user: record them again, or change the narration to match.")
    (room / "checking.wav").replace(room / "voice.wav")   # only a voice that fits is kept
    parts = speech.segments(words)
    speech.save(folder, source, texts, parts)

    plan = timeline.plan(edit, speech.minimums(parts))
    for i, beat in enumerate(edit["beats"]):
        said = f"{parts[i]['end'] - parts[i]['start']:4.1f} s spoken" if parts[i] else "silent"
        print(f"  {beat['id']:12} {plan['ends'][i] - plan['starts'][i]:4.1f} s  {said}")
    print(f"voice: {source.name}, video is now {plan['duration']:.1f} s")


if __name__ == "__main__":
    main()
