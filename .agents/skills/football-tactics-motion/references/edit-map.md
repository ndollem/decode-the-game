# edit-map.json

Times named `in`, `out`, `kick`, `land` are **footage seconds**; `at`, `until` are **video seconds from the start of the beat**. Coordinates are source pixels and frame numbers exactly as `look --at` prints them.

## Top level

| Key | Value |
|---|---|
| `fps` | the fps of the analysis (30) |
| `output` | `"footage"`: graphics only, for an editor. Leave it out for the finished video |
| `ratio` | footage only: `"16:9"` or `"9:16"`; default 16:9 for wide source. `build --ratio` overrides |
| `brand`, `match` | title and subtitle (finished video only). Unknown channel or match: ask; if you cannot, use neutral words ("BEDAH TAKTIK", "ANALISIS GOL") and say so |
| `sfx` | `false` turns the sound effects off |
| `voice` | `{"name": "Charon", "style": "energetic but clear football analyst, medium pace"}` for the generated voice (both optional; other Gemini voices: `Puck` upbeat, `Kore` firm, `Sulafat` warm); `false` for a video without voice-over |
| `language` | language of the voice-over, default `"id"` |
| `teams` | `{"name": "#rrggbb"}`, colours taken from the shirts |
| `players` | `{"alias": {"frame": 372, "at": [x, y of the feet], "team": "name", "merge": [{"id": "P30"}]}}` |
| `anchors` | `{"name": {"frame": 465, "at": [x, y]}}`: a fixed spot on the pitch, such as the goal mouth |
| goalkeepers | their shirt matches neither team, so they are often filed with the wrong one: set `team` on a goalkeeper's alias |
| `overrides` | `[{"player": "alias", "frame": 400, "foot": [x, y]}]` to correct a drifting track |
| `beats` | the video, in order |

## Beat

| Key | Value |
|---|---|
| `id`, `point` | required: a short name, and the sentence of the story this beat proves |
| `in`, `out` | footage seconds; leave `out` away for a freeze |
| `speed` | 0.5 = half speed |
| `duration` | minimum length in the video; the extra time holds one frame |
| `freeze` | footage second of the held frame when it is not the last one |
| `camera` | `{"target": [refs], "zoom": 1.0-1.5, "offset": [dx, dy], "top": row}`; zoom 1.0 is the widest view that fills the window (the whole frame for upright footage and for 16:9). `"16:9": {...}` inside replaces any of these keys for the horizontal footage |
| `captions` | `[{"text": "BARIS SATU|*KATA* KUNCI", "at": 0.1, "until": 1.7}]` |
| `narration`, `keywords` | the sentence the voice says; it becomes the captions when `captions` is absent |
| `effects` | see below |

A `{"frame", "at"}` spot stays on its place on the pitch while the camera pans, so a spot seen later can be outside the picture during an earlier beat: take it from a frame close to the beat. `build --check` reports targets that are off screen.

A **ref** is a player alias, an anchor name, `"ball"` (needs a `trail` somewhere), or `{"frame": n, "at": [x, y]}`.

## Footage output

No title, captions, end card or voice-over is drawn; an `endcard` effect, and a beat that only held one, are left out. Give the editor room to talk: a `duration` of about one second per 2.5 words of `narration`. If the project has a voice timing (their presenter's audio, given with `voice --file`), the footage follows it without playing it.

In 16:9, camera zoom 1.0 is the whole frame, so a `target` only matters when zoomed in. The two ratios share `camera`: when a fix for 9:16 (a cut-off scoreboard, a `top`) spoils 16:9, put the 16:9 values in `camera["16:9"]`.

## Voice-over

- Give every beat that speaks a `narration`: a natural Indonesian sentence, with numbers and scores written as they are said ("tiga kosong"). `captions` stay the short on-screen version; a caption word appears when the voice says it.
- A beat lasts at least as long as its sentence: the picture holds the `freeze` frame, or the last one. About 2.5 words fit in a second of footage; long sentences turn the video into frozen pictures.
- With a voice, each caption stays until the next one starts or the beat ends: the `at` and `until` of captions only apply to a video without voice.
- Tie an effect to what is said with `cue`. `at` and `until` are written for the video without voice; they keep their place in the footage but do not follow words.

## Effects

Every effect takes `at` or `cue` (a word of the narration or caption), `until` (may run into later beats), and `color` (a team name or `#rrggbb`). Without `color`, each ring takes its player's team colour.

| `type` | Required | Optional |
|---|---|---|
| `ring` | `targets` | |
| `formation` | `targets` (2+) | `closed` |
| `zone` | `target` | `radius` (half width in source pixels, default 1.5 × the player's height) |
| `run_arrow`, `pass_arrow` | `from`, `to` | `bend` |
| `distance` | `from`, `to` | a dashed line; it writes no number |
| `beam`, `magnifier` | `target` | |
| `trail` | `kick`, `land`, `from` (ball pixel at the kick) | `add`, `drop` |
| `label` | `target`, `text` | |
| `burst` | `target` | |
| `slam`, `endcard` | `text` | `sub` |

All except `label`, `burst`, `slam` and `endcard` draw attention, so a caption must be on screen with them.

### Ball trail

Step through the pass with `look --at` (it prints the detected ball). `kick` is the last moment the ball is at the foot, `land` the moment it reaches the receiver or the net, `from` the ball's pixel at `kick`. Check the flight in the draft; remove wrong detections with `drop` (frame numbers) and add true points with `add` (`[{"frame": n, "at": [x, y]}]`). Every detection with its frame number is under `ball` in `analysis/tracks.json`.

## Example

```json
{
  "fps": 30, "brand": "NAMA CHANNEL", "match": "TIM A vs TIM B",
  "teams": { "a": "#7c4dff", "b": "#ff6a1a" },
  "players": { "penyerang": { "frame": 372, "at": [1201, 592], "team": "a" } },
  "beats": [
    { "id": "ruang", "point": "Penyerang punya ruang tembak", "in": 12.4, "duration": 2.8,
      "camera": { "target": ["penyerang"], "zoom": 1.4 },
      "narration": "Penyerang ini masih punya ruang tembak.",
      "captions": [ { "text": "MASIH ADA|*RUANG TEMBAK*", "at": 0.1 } ],
      "effects": [ { "type": "ring", "targets": ["penyerang"] },
                   { "type": "zone", "target": "penyerang", "cue": "ruang" } ] },
    { "id": "penutup", "point": "Ajakan", "in": 12.4, "duration": 2.0,
      "effects": [ { "type": "endcard", "text": "NAMA CHANNEL", "sub": "IKUTI UNTUK ULASAN LAINNYA" } ] }
  ]
}
```
