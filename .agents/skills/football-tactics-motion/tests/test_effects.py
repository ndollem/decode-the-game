from ftm import captions, effects, timeline

EDIT = {"teams": {"persita": "#7c4dff"}, "players": {"sembilan": {"team": "persita"}},
        "beats": [{"id": "a", "effects": [
            {"type": "ring", "targets": ["sembilan"], "at": 0.5},
            {"type": "zone", "target": "sembilan", "cue": "ruang", "until": 5.0}]}]}
PLAN = {"starts": [2.0], "ends": [5.0], "duration": 6.0}
BLOCKS = [captions.build({"captions": [{"text": "MASIH ADA *RUANG*", "at": 1.0}]}, 2.0, 3.0)]


def test_schedule_resolves_times_cues_and_team_colour():
    ring, zone = effects.schedule(EDIT, PLAN, BLOCKS)
    assert (ring["start"], ring["end"], ring["colour"]) == (2.5, 5.0, "#7c4dff")
    assert (zone["start"], zone["end"], zone["colour"]) == (3.2, 6.0, "#00e5ff")


def test_highlight_without_a_caption_is_reported():
    items = [{"type": "formation", "beat": "a", "start": 0.0, "end": 2.0},
             {"type": "label", "beat": "a", "start": 0.0, "end": 2.0}]
    assert effects.unexplained(items, [[]]) == ["a: formation has no caption explaining it"]
    assert effects.unexplained(items, [[{"start": 1.0, "end": 3.0}]]) == []


def test_only_players_touching_graphics_need_a_cutout():
    spots = {"a": (100, 500, 100, 1), "b": (900, 500, 100, 1)}
    shapes = effects.footprints({"type": "formation", "targets": ["a", "b"]}, spots.get)
    assert effects.touches([480, 420, 520, 520], shapes)       # standing on the line
    assert not effects.touches([480, 100, 520, 200], shapes)   # far above it


def test_bent_arrow_leaves_the_straight_line():
    middle = effects.curve((0, 0), (100, 0), 0.5, steps=2)[1]
    assert middle[0] == 50 and middle[1] > 5


def test_effects_end_before_the_footage_jumps():
    edit = {"beats": [
        {"id": "a", "in": 15.0, "out": 15.5, "effects": [
            {"type": "burst", "target": "x"}, {"type": "ring", "targets": ["x"], "until": 9.0}]},
        {"id": "b", "in": 11.0, "out": 12.0, "effects": [
            {"type": "ring", "targets": ["x"], "until": 1.5}]},
        {"id": "c", "in": 12.0, "out": 13.0}]}
    plan = {"starts": [0.0, 2.0, 3.0], "ends": [2.0, 3.0, 4.0], "duration": 4.0}
    burst, spilled, carried = effects.schedule(edit, plan, [[], [], []])
    assert burst["end"] == spilled["end"] == 1.75      # faded out by the time of the cut
    assert carried["end"] == 3.5                       # footage continues: may run on


def test_each_ring_takes_its_own_team_colour():
    edit = {"fps": 30, "teams": {"kita": "#111111", "lawan": "#222222"},
            "players": {"a": {"team": "kita"}, "b": {"team": "lawan"}},
            "beats": [{"id": "x", "point": "p", "in": 0, "duration": 2,
                       "effects": [{"type": "ring", "targets": ["a", "b", {"frame": 0, "at": [1, 1]}]},
                                   {"type": "ring", "targets": ["a", "b"], "color": "lawan"}]}]}
    own, forced = effects.schedule(edit, timeline.plan(edit), [[]])
    assert own["colours"] == ["#111111", "#222222", effects.FALLBACK]
    assert forced["colours"] == ["#222222", "#222222"]


def test_a_cue_follows_the_spoken_word_and_times_stretch_with_the_voice():
    edit = {"fps": 10, "beats": [
        {"id": "a", "in": 0.0, "out": 1.0, "effects": [
            {"type": "ring", "targets": ["x"], "cue": "ruang"},
            {"type": "ring", "targets": ["x"], "at": 0.2, "until": 1.5}]},
        {"id": "b", "in": 1.0, "out": 2.0}]}
    made = timeline.plan(edit, [2.0, 0.0])
    items = effects.schedule(edit, made, [[], []], [[("ruang", 1.4)], []])
    assert (items[0]["start"], items[0]["end"]) == (1.4, 2.0)
    assert (items[1]["start"], items[1]["end"]) == (0.2, 2.5)


def test_a_graphic_long_before_its_caption_is_pointed_out():
    items = [{"type": "ring", "beat": "a", "start": 1.0, "end": 5.0},
             {"type": "zone", "beat": "a", "start": 2.4, "end": 5.0},
             {"type": "label", "beat": "a", "start": 0.0, "end": 5.0}]
    blocks = [[{"start": 2.6, "end": 5.0}]]
    warned, = effects.early(items, blocks)
    assert "a: ring is on screen 1.6 s before a caption" in warned
