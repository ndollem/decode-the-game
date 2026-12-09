import numpy as np
import pytest

from ftm import anchors, editmap

PLAYERS = {"P1": {"boxes": {10: [0, 0, 20, 100]}},
           "P2": {"boxes": {10: [200, 0, 220, 100], 11: [200, 0, 220, 100]}},
           "P3": {"boxes": {30: [300, 0, 320, 100]}}}


def test_alias_finds_the_nearest_player_and_merges_fragments():
    edit = {"players": {"kiper": {"frame": 10, "at": [212, 103], "merge": [{"id": "P3"}]}}}
    assert sorted(editmap.resolve_players(edit, PLAYERS)["kiper"]) == [10, 11, 30]


def test_alias_pointing_at_empty_grass_is_an_error():
    with pytest.raises(ValueError):
        editmap.resolve_players({"players": {"x": {"frame": 10, "at": [900, 900]}}}, PLAYERS)


def test_shape_problems_are_listed():
    edit = {"fps": 30, "players": {"a": {}}, "teams": {"merah": "red"},
            "beats": [{"id": "b1", "in": 1.0, "effects": [
                {"type": "zone", "target": "ghost"}, {"type": "warp"},
                {"type": "ring", "targets": ["ball"], "color": "pink"}]}]}
    text = "\n".join(editmap.check_shape(edit))
    for part in ("'point' is missing", "needs a duration", "unknown name 'ghost'",
                 "unknown effect warp", "'ball' needs a trail", "team merah", "colour 'pink'"):
        assert part in text


def test_a_good_map_has_no_shape_problems():
    edit = {"fps": 30, "players": {"a": {}}, "beats": [
        {"id": "b", "point": "p", "in": 0.0, "out": 1.0,
         "effects": [{"type": "ring", "targets": ["a"]}]}]}
    assert editmap.check_shape(edit) == []


def test_target_that_is_never_visible_is_reported():
    resolver = anchors.Resolver({"a": {500: (1, 1, 1)}}, {}, [np.eye(3)] * 600, {})
    items = [{"type": "ring", "targets": ["a"], "beat": "b", "start": 0.0, "end": 1.0}]
    frames = [(0, f) for f in range(30)]
    assert editmap.untracked(items, frames, 30, resolver) == [
        "b: a is not visible while the ring runs"]


def test_voice_is_either_off_or_a_set_of_choices():
    beats = [{"id": "a", "point": "p", "in": 0, "out": 1}]
    assert not editmap.check_shape({"fps": 30, "beats": beats, "voice": {"name": "Puck"}})
    assert "voice" in editmap.check_shape({"fps": 30, "beats": beats, "voice": "Puck"})[0]


def test_names_in_the_horizontal_framing_are_checked_too():
    beat = {"id": "a", "point": "p", "in": 0, "out": 1,
            "camera": {"zoom": 1.2, "16:9": {"target": ["siapa"]}}}
    assert editmap.check_shape({"fps": 30, "beats": [beat]}) == ["a: unknown name 'siapa'"]
