"""edit-map.json plus analysis/ to a finished vertical video, or to footage for an editor.

python build.py <project-dir> [--check] [--draft] [--no-render] [--footage | --final] [--ratio R]
"""
import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

import cv2
import numpy as np

from ftm import (anchors, ball, captions, editmap, effects, framing, guide, matte,
                 project as projects, renderer, scene, sound, timeline, tracks, video, voice)

COMPOSITION = Path(__file__).resolve().parents[1] / "assets" / "composition"
UNDER_VOICE = 0.45  # sound effects step back when someone is talking


def _stop(problems):
    if problems:
        raise SystemExit("edit-map.json:\n  " + "\n  ".join(problems))


def _spoken(beat, start, length, part):
    """(word, output seconds) of a beat: heard in the voice-over, else spread over the beat."""
    if part:
        return [(word, start + at) for word, at, _ in part["words"]]
    words = beat.get("narration", "").split()
    return [(word, start + length * i / len(words)) for i, word in enumerate(words)]


def _without_end_card(beats, parts):
    """Footage for an editor ends on the play: no card, and no beat that only held one."""
    kept = []
    for beat, part in zip(beats, parts):
        shown = beat.get("effects", [])
        left = [e for e in shown if e["type"] != "endcard"]
        if left or not shown:
            kept.append(({**beat, "effects": left}, part))
    return [beat for beat, _ in kept], [part for _, part in kept]


def prepare(project, footage=None):
    """Load, resolve and check everything before any slow work."""
    edit = editmap.load(project / "edit-map.json")
    _stop(editmap.check_shape(edit))
    data = tracks.load(project / "analysis" / "tracks.json")
    motion = json.loads((project / "analysis" / "camera.json").read_text())
    matrices = [np.array(m) for m in motion["matrices"]]
    fps = edit["fps"]
    if fps != data["fps"]:
        _stop([f"fps {fps} differs from the analysis fps {data['fps']}"])
    timing = voice.load(project, edit)
    parts = timing["beats"] if timing else [None] * len(edit["beats"])
    if footage if footage is not None else editmap.is_footage(edit):
        beats, parts = _without_end_card(edit["beats"], parts)
        edit = {**edit, "beats": beats}
    plan = timeline.plan(edit, voice.minimums(parts))
    plan["voice"] = [(plan["starts"][i], p["start"], p["end"]) for i, p in enumerate(parts) if p]
    furthest = max(f for _, f in plan["frames"])
    if furthest >= data["frames"]:
        _stop([f"frame {furthest} is past the end of the footage ({data['frames']} frames)"])
    lengths = [end - start for start, end in zip(plan["starts"], plan["ends"])]
    blocks = [captions.build(beat, plan["starts"][i], lengths[i],
                             parts[i]["words"] if parts[i] else None)
              for i, beat in enumerate(edit["beats"])]
    spoken = [_spoken(beat, plan["starts"][i], lengths[i], parts[i])
              for i, beat in enumerate(edit["beats"])]
    try:
        boxes = editmap.resolve_players(edit, data["players"])
        items = effects.schedule(edit, plan, blocks, spoken)
    except ValueError as error:
        _stop([str(error)])
    fixes = editmap.overrides_by_player(edit)
    paths = {name: tracks.foot_path(b, matrices, fixes.get(name)) for name, b in boxes.items()}
    flights = {
        index: ball.flight(data["ball"], matrices, round(item["kick"] * fps),
                           round(item["land"] * fps), item["from"],
                           item.get("add", ()), item.get("drop", ()))
        for index, item in enumerate(items) if item["type"] == "trail"
    }
    sightings = {frame: xy for path in flights.values() for frame, xy in path.items()}
    resolver = anchors.Resolver(paths, edit.get("anchors", {}), matrices, sightings, motion["cuts"])
    _stop(effects.unexplained(items, blocks)
          + editmap.untracked(items, plan["frames"], fps, resolver))
    return edit, data, plan, blocks, items, resolver, flights


def virtual_camera(edit, plan, resolver, size, view):
    centre = (size[0] / 2, size[1] / 2)
    wanted, last = [], centre
    for number, frame in plan["frames"]:
        shot = edit["beats"][number].get("camera", {})
        if view.width > view.canvas:                # 16:9 may need its own framing
            shot = {**shot, **shot.get("16:9", {})}
        spots = [p for p in (resolver.point(r, frame) for r in shot.get("target", [])) if p]
        if spots:
            dx, dy = shot.get("offset", (0, 0))
            last = (float(np.mean([p[0] for p in spots])) + dx,
                    float(np.mean([p[1] for p in spots])) + dy)
        elif not shot.get("target"):
            last = centre
        wanted.append((*last, shot.get("zoom", 1.0), shot.get("top", 0)))
    breaks = [round(plan["starts"][i] * edit["fps"]) for i in timeline.jumps(edit["beats"])]
    return framing.track(wanted, size, view, breaks=breaks)


def render_layers(project, edit, data, plan, items, resolver, cams, view, out):
    """The cropped footage and the transparent players, frame for frame."""
    fps = edit["fps"]
    source = project / "analysis" / "source.mp4"
    indices = [f for _, f in plan["frames"]]
    hue = matte.estimate_hue(next(video.read_frames(source)))

    def lens(number, cam):
        """((x, y) in window pixels, strength) of an active magnifier, or None."""
        t = number / fps
        for item in items:
            if item["type"] != "magnifier":
                continue
            strength = (min(1.0, max(0.0, (t - item["start"]) / 0.25))
                        * (1 - min(1.0, max(0.0, (t - item["end"]) / 0.25))))
            spot = resolver.point(item["target"], indices[number])
            if strength > 0 and spot:
                x, y = framing.screen((spot[0], spot[1] - spot[2] * 0.5), cam, view)
                return (x, y - view.top), strength
        return None

    def footage():
        for number, (image, cam) in enumerate(zip(video.frames_by_index(source, indices), cams)):
            frame = framing.grade(framing.warp(image, cam, view))
            glass = lens(number, cam)
            yield framing.magnify(frame, *glass)[0] if glass else frame

    def players():
        previous, alpha = None, None
        for number, (image, cam) in enumerate(zip(video.frames_by_index(source, indices), cams)):
            f, t = indices[number], number / fps
            shapes = []
            for item in items:
                if item["start"] <= t <= item["end"] + 0.3:
                    shapes += effects.footprints(item, lambda ref: resolver.point(ref, f))
            boxes = [b for b in data["detections"].get(f, []) if effects.touches(b, shapes)]
            if (f, str(boxes)) != previous:
                alpha, previous = matte.silhouettes(image, boxes, hue), (f, str(boxes))
            layer = framing.grade(framing.warp(image, cam, view))
            mask = framing.warp(alpha, cam, view, cv2.INTER_LINEAR)
            glass = lens(number, cam)
            if glass:
                layer, circle = framing.magnify(layer, *glass)
                mask = np.where(circle > 0, 0, mask).astype(np.uint8)
            yield np.dstack([layer, mask])

    video.write_video(footage(), out / "footage.mp4", (view.width, view.height), fps)
    video.write_video(players(), out / "cutout.webm", (view.width, view.height), fps, alpha=True)


def write_composition(described, out):
    shutil.copy(COMPOSITION / "effects.js", out / "effects.js")
    shutil.copy(renderer.gsap(), out / "gsap.min.js")
    shutil.copytree(COMPOSITION / "fonts", out / "fonts", dirs_exist_ok=True)
    text = json.dumps(described).replace("<", "\\u003c")
    html = ((COMPOSITION / "index.html").read_text(encoding="utf-8")
            .replace("__DURATION__", str(round(described["duration"], 4)))
            .replace("__TOP__", str(described["layout"]["top"]))
            .replace("__HEIGHT__", str(described["layout"]["height"]))
            .replace("__WIDTH__", str(described["layout"]["width"]))
            .replace("__CANVAS__", str(described["layout"]["canvas"]))
            .replace("__SCENE__", text))
    (out / "index.html").write_text(html, encoding="utf-8")
    (out / "scene.json").write_text(json.dumps(described))


def voice_clips(project, plan):
    """(seconds in the video, samples) for every beat that speaks."""
    if not plan["voice"]:
        return []
    samples = voice.read(project / "voice" / "voice.wav")
    return [(at, samples[int(start * voice.RATE):int(end * voice.RATE)])
            for at, start, end in plan["voice"]]


def render(project, fps, duration, items, with_sound, draft, clips=(), name="final.mp4"):
    out = project / "render"
    out.mkdir(exist_ok=True)
    silent = out / "silent.mp4"
    if draft:
        name = "draft.mp4" if name == "final.mp4" else f"draft-{name}"
    final = out / name
    subprocess.run([shutil.which("hyperframes"), "render", str(project / "build"),
                    "--fps", str(fps), "--quality", "draft" if draft else "delivery",
                    "--output", str(silent)], check=True, env={**os.environ, **renderer.ENV})
    if not with_sound and not clips:
        silent.replace(final)
        return final
    sound.write(items if with_sound else [], duration, out / "audio.wav", clips,
                UNDER_VOICE if clips else 1.0)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(silent), "-i", str(out / "audio.wav"),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", str(final)],
                   check=True)
    silent.unlink()
    return final


def sheet(clip, out, every=0.5):
    """A frame every half second, for the visual check."""
    info = video.probe(clip)
    columns, width = (4, 480) if info["width"] > info["height"] else (8, 270)
    picks = list(range(0, info["frames"], max(1, round(info["fps"] * every))))
    cells = []
    for number, image in zip(picks, video.frames_by_index(clip, picks)):
        cell = cv2.resize(image, (width, width * image.shape[0] // image.shape[1]))
        for thickness, ink in ((4, (0, 0, 0)), (1, (0, 255, 255))):
            cv2.putText(cell, f"{number / info['fps']:.1f}", (6, cell.shape[0] - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, ink, thickness)
        cells.append(cell)
    cells += [np.zeros_like(cells[0])] * (-len(cells) % columns)
    cv2.imwrite(str(out), np.vstack([np.hstack(cells[i:i + columns])
                                     for i in range(0, len(cells), columns)]))


def describe(edit, plan, items):
    print(f"edit map OK: {plan['duration']:.1f} s, {len(items)} effects")
    for i, beat in enumerate(edit["beats"]):
        names = ", ".join(e["type"] for e in beat.get("effects", [])) or "-"
        print(f"  {plan['starts'][i]:5.1f}-{plan['ends'][i]:5.1f}  {beat['id']:12} {names:34} "
              f"{beat['point']}")


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    parser.add_argument("--check", action="store_true", help="validate only")
    parser.add_argument("--draft", action="store_true", help="faster, lower quality render")
    parser.add_argument("--no-render", action="store_true", help="stop after writing build/")
    kind = parser.add_mutually_exclusive_group()
    kind.add_argument("--footage", dest="footage", action="store_true", default=None,
                      help="graphics only, for an editor: no title, captions, end card or voice")
    kind.add_argument("--final", dest="footage", action="store_false",
                      help="the finished video, whatever the edit map says")
    parser.add_argument("--ratio", choices=["16:9", "9:16"],
                        help="of footage; default 16:9 for wide source, else 9:16")
    args = parser.parse_args(argv)
    project = Path(args.project)

    edit, data, plan, blocks, items, resolver, flights = prepare(project, args.footage)
    footage = args.footage if args.footage is not None else editmap.is_footage(edit)
    if args.ratio and not footage and args.ratio != "9:16":
        raise SystemExit("the final video is always 9:16; --ratio is for --footage")
    width, height = data["size"]
    ratio = (args.ratio or edit.get("ratio") or ("16:9" if width > height else "9:16")
             ) if footage else "9:16"
    try:
        view = framing.view_for(data["size"], ratio)
    except ValueError as error:
        raise SystemExit(str(error))
    name = f"footage-{ratio.replace(':', 'x')}.mp4" if footage else "final.mp4"
    cams = virtual_camera(edit, plan, resolver, data["size"], view)
    made = scene.build(edit, plan, items, blocks, resolver, cams, flights, view)
    warnings = [f"warning: {line}" for line in scene.offscreen(made)
                + ([] if footage else effects.early(items, blocks))]
    made.update(video=name, header=not footage, voice=[
        [round(at, 3), round(at + end - start, 3)] for at, start, end in plan["voice"]])
    if footage:
        made.update(captions=[], voice=[])
    silent = not footage and voice.wanted(edit) and not plan["voice"]
    if silent:
        warnings.append("warning: no voice-over yet (run voice <project>); "
                        "the timing will change with it")
    scale = framing.base_zoom(data["size"], view)
    if scale > 1.2:
        warnings.append(f"warning: the footage is enlarged {scale:.1f}x; the picture will look soft")
    if args.check:
        print(f"output: {name}")
        describe(edit, plan, items)
        print(*warnings, sep="\n")
        return
    if not projects.story_approved(project):
        raise SystemExit("story.md is not approved: show it to the user, "
                         "then set 'Status: DISETUJUI'")
    if silent and not args.draft and not args.no_render:
        raise SystemExit("the final video needs its voice-over: run voice <project>, "
                         'or set "voice": false in edit-map.json')
    print(*warnings, sep="\n")
    out = project / "build"
    out.mkdir(exist_ok=True)
    render_layers(project, edit, data, plan, items, resolver, cams, view, out)
    write_composition(made, out)
    if footage:
        guide.write(project / "render" / "panduan-footage.md", edit["beats"], plan)
    print(f"built {out}: {plan['duration']:.1f} s, {len(items)} effects")
    if args.no_render:
        return
    final = render(project, edit["fps"], plan["duration"], items, edit.get("sfx", True), args.draft,
                   () if footage else voice_clips(project, plan), name=name)
    sheet(final, project / "render" / "sheet.jpg")
    print(f"video: {final}")


if __name__ == "__main__":
    main()
