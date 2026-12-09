---
name: football-tactics-motion
description: Use when someone wants animated tactical graphics (rings, lines, arrows on the real players) on football match or training footage - goal breakdowns, build-up, pressing, transitions, set pieces - either as footage to edit into a bigger video (16:9 or 9:16) or as a finished vertical explainer (Reels, Shorts, TikTok) with captions and an Indonesian voice-over.
---

# Football tactics videos from match footage

Turn the user's footage into graphics that prove one tactical point on the real players. The scripts track, draw and render. You supply the story and the edit map, and you check the result with your own eyes.

## Two outputs

The editor chooses. If their request does not already say which, ask in your first reply.

| | Footage for an editor | Finished video |
|---|---|---|
| In the picture | graphics, name labels, big words such as "GOL!" | the same, plus title, captions, end card |
| Sound | sound effects only | voice-over and sound effects |
| Ratio | 16:9, 9:16 or both (ask; upright footage: 9:16 only) | 9:16 |
| `edit-map.json` | `"output": "footage"` | no `output` key |
| Delivered | `render/footage-*.mp4`, `render/panduan-footage.md` | `render/final.mp4` |

Footage skips the script and voice steps and needs no key. Still write `narration` and captions in the edit map: captions are not drawn, and `narration` becomes the suggested lines in the guide. One project can make both outputs; `build --footage` or `build --final` overrides the edit map.

## Rules

- **Story before graphics.** Every graphic proves a sentence in `story.md`. `build` refuses a highlighting graphic that no caption explains.
- **Claim only what the footage shows or the user told you.** No guessed names, numbers or intentions. Say what is seen ("pemain hijau"), or a role only when the position shows it ("bek kiri"). Mark an unplayed pass or run as an option.
- **The user approves the story** before anything is rendered.
- Make the video with the commands below. Never hand-build a composition or an FFmpeg filter graph: if the commands cannot do something, say so. Cropping a frame only to look closer is fine.
- Ask whether the user may publish this footage and what credit it needs. If unknown, repeat that at delivery.
- While making a video, change only the project folder and `projects/channel.md`, never this skill.
- **The video is in Indonesian**: narration, captions, title, labels, end card. A request written in another language does not change this; only an explicit wish for another video language does (then set `"language"` in the edit map).
- **A generated voice** (finished video only) **sends the script off the machine**, to the team's OmniRoute gateway and on to Google. Before the first one in a workspace, say so (on a free Google tier the text may be used to improve products and read by people), get a yes and note it in `channel.md`. A request that already agrees to a generated voice still gets this notice before the first `voice` run.
- The key is `OMNIROUTE_API_KEY` with `OMNIROUTE_ENDPOINT_URL`, which the user puts in their environment, the workspace `.env`, or `~/.football-tactics-motion/.env` themselves. Never ask for it in chat, never open or print those files, never copy the key anywhere: `voice` reads it on its own.
- Talk to the user in their language, in plain chat. Use the notes they already gave; ask only for what is missing, at most five questions at a time, offer your guess and accept "skip".

## Commands

```bash
uv run --no-project --python 3.12 <skill>/scripts/run.py <command>
```

This works on macOS and Windows. Without `uv`, `python3` works on macOS and Linux. Run commands from the workspace folder, the one that holds `projects/`. Copy footage that lies outside it into `footage/` first, so the project keeps working when folders move.

| Command | Does |
|---|---|
| `status <project>` | says the current stage and the next step: **start and resume here** |
| `init <project> <footage>` | creates the project folder (put it under `projects/`) |
| `analyze <project>` | tracks players, ball and camera (about 1 minute per 20 s of footage) |
| `look <project> --every 1` | overview of the footage |
| `look <project> --at 11.2,12.4` | frames with player ids, feet and ball coordinates, and a grid (up to 6 per call) |
| `build <project> --check` | validates the edit map and prints the beat timing |
| `script <project>` | writes the voice-over script with timing |
| `voice <project> [--file audio.mp3]` | times the user's recording, or generates a voice when there is none |
| `build <project> --draft` / `build <project>` | draft / full quality render |
| `build <project> --ratio 9:16` | the other footage ratio; default is 16:9 for wide source |
| `verify <project>` | checks what was built last and makes the images to look at |
| `doctor` | checks this machine: tools, models, a test render |

The Python environment and model weights live once per machine in `~/.football-tactics-motion` (or `FTM_HOME`), outside the project; using it is expected. Run every script through `run.py`, not the system Python. If something fails for no clear reason, run `doctor`. If it says `environment missing`:

```bash
uv run --no-project --python 3.12 <skill>/scripts/setup_env.py
```

It needs FFmpeg, Node and HyperFrames 0.10.22 and downloads 1.5-2.5 GB of packages and model weights: **ask the user before running it.** Run it again after the skill is updated. Setup and a generated voice need a network connection.

## Workflow

1. **Ask** which output (see above), which match, what angle (goal, build-up, pressing, ...) and any notes. Without a video file, ask for its path.
2. `init`, fill `brief.md` (copy the editor's filled form into it; use its names and context, never guess a blank) and (once) `projects/channel.md`, `analyze`, then read `analysis/contact-sheet.jpg` and `look --every 1`.
3. **Write `story.md`** following [references/story.md](references/story.md). Show it with the images, ask what you could not see, and wait. Set `Status: DISETUJUI` only after the user agrees.
4. **Write `edit-map.json`** following [references/edit-map.md](references/edit-map.md). Take every coordinate and frame number from `look --at`; never estimate them from the overview.
5. `build --check` until it passes.
6. Finished video only: `script`, give the user `script.md`, and ask: will they record it (one file with the whole script, mp3, wav or m4a), or should the voice be generated? A recording they already gave answers this.
7. Finished video only: `voice <project>`, with `--file <path>` for their recording. Read what it prints: the video grows to fit the speech, so shorten the narration if it passes the target length in `channel.md`. Then run `build --check` again: the timing has changed.
8. `build --draft`, look at `render/sheet.jpg` yourself, and fix the edit map. With a voice, changing any `narration`, or adding, removing or reordering beats, means running `voice` again (a new voice is only generated when the words change).
9. `build`, `verify`, look at `sheet.jpg` and `rings.jpg`. Judge them at phone size and as a muted viewer: can the cause and the result of the play still be followed?
10. **Deliver** and say plainly what still looks weak and what you did not check.
    - Footage: build and `verify` each ratio they asked for, one after the other (`sheet.jpg` is overwritten each time). Give the videos and the guide. Tell them the match audio is not included, and that 9:16 from wide footage has dark bands above and below the picture.
    - Finished video: `render/final.mp4`. Say whether the voice is theirs or generated, and ask them to listen once: you cannot hear pronunciation or tone.

## When something goes wrong

| Message or symptom | Fix |
|---|---|
| `no player within 80 px` | re-read the feet coordinates with `look --at` on that frame, or use `"id": "P7"` |
| `is not visible while the ... runs` | the track ends there: add its other ids to `merge`, or shorten the effect |
| `no caption explaining it` | add a caption that says what the graphic shows, or remove the graphic |
| a player has no box in `look` | try a frame a little earlier or later; if the player is never boxed, use `{"frame": n, "at": [x, y]}` as the target: it marks that spot of the pitch, so use it on a freeze |
| `contact-sheet.jpg` mixes the two teams | `analyze` again with `--green-kit yes` or `no` (the opposite of what it printed) |
| distant players have no box | `analyze` again with `--tile 960` |
| ring jumps to another player | choose a clearer frame for the alias, or fix points in `overrides` |
| ball trail goes wrong | set `from` to the ball at the kick; list bad frames in `drop`, add true points in `add` |
| half a scoreboard at the edge | set `camera.top` to a row below it, or zoom in |
| `target ... is off screen` | aim `camera.target` at it too, zoom out, or end the effect earlier; a line to a spot outside the picture may be intended |
| footage under 1080 wide | warn the user that it will look soft |
| render fails with `Chrome exited ... SIGTRAP` | the app's sandbox stops the render browser: ask the user to approve running that command outside the sandbox; never change sandbox settings |
| a tool is "not found" right after installing it | close and reopen the app so PATH is read again |
| `objc[...] Class AVF... is implemented in both` on macOS | harmless noise from two libraries; ignore it |
| `these sentences were not found` | the recording and the script differ: ask the user to record again, or change `narration` to what they said |
| `no voice yet` | no recording and no key: ask for one of the two. Only set `"voice": false` if the user wants no voice |
| `speech failed (...)` | read the message: a wrong voice name, a refused key, a used-up quota or a gateway error. A gateway error is worth one retry |
| `speech model missing` | `setup_env.py`, after the user agrees to the download |
| a name or score is pronounced wrong | write it in `narration` the way it sounds ("tiga kosong"); captions keep the real spelling |
