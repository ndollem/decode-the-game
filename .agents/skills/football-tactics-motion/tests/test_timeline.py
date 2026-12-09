from ftm import timeline


def test_plain_clip_and_slow_motion():
    assert timeline.beat_frames({"in": 0.0, "out": 0.5}, 10) == [0, 1, 2, 3, 4]
    assert timeline.beat_frames({"in": 0.0, "out": 0.3, "speed": 0.5}, 10) == [0, 0, 1, 1, 2, 2]


def test_still_beat_holds_one_frame_for_its_duration():
    assert timeline.beat_frames({"in": 1.0, "duration": 0.4}, 10) == [10] * 4


def test_longer_narration_extends_the_freeze_then_resumes():
    beat = {"in": 0.0, "out": 0.5, "freeze": 0.2, "duration": 0.8}
    assert timeline.beat_frames(beat, 10) == [0, 1, 2, 2, 2, 2, 3, 4]
    del beat["freeze"]
    assert timeline.beat_frames(beat, 10) == [0, 1, 2, 3, 4, 4, 4, 4]


def test_plan_lays_beats_end_to_end_even_out_of_source_order():
    plan = timeline.plan({"fps": 10, "beats": [{"in": 2.0, "duration": 0.2}, {"in": 0.0, "out": 0.3}]})
    assert plan["frames"] == [(0, 20), (0, 20), (1, 0), (1, 1), (1, 2)]
    assert plan["starts"] == [0.0, 0.2] and plan["ends"] == [0.2, 0.5] and plan["duration"] == 0.5


def test_jumps_are_beats_that_do_not_continue_the_footage():
    beats = [{"in": 15.0, "out": 15.5}, {"in": 11.0, "out": 12.0},
             {"in": 12.0, "duration": 1.0}, {"in": 12.0, "out": 13.0}]
    assert timeline.jumps(beats) == [1]


def test_speech_longer_than_the_footage_holds_the_picture_and_shifts_what_follows():
    edit = {"fps": 10, "beats": [{"in": 0.0, "out": 1.0}, {"in": 1.0, "out": 2.0}]}
    made = timeline.plan(edit, [1.5, 0.0])
    assert made["ends"] == [1.5, 2.5] and made["authored"] == [0.0, 1.0]
    assert [f for _, f in made["frames"]][9:16] == [9, 9, 9, 9, 9, 9, 10]
    assert timeline.warp(made, 0.5) == 0.5 and timeline.warp(made, 1.4) == 1.9


def test_speech_extends_the_freeze_where_the_footage_is_held():
    edit = {"fps": 10, "beats": [{"in": 0.0, "out": 1.0, "freeze": 0.4, "duration": 1.5}]}
    made = timeline.plan(edit, [2.0])
    assert [f for _, f in made["frames"]][3:16] == [3] + [4] * 11 + [5]
    assert timeline.warp(made, 0.6) == 0.6 and timeline.warp(made, 1.2) == 1.7
