from ftm import captions


def test_markers_colour_words_across_a_phrase():
    assert captions.parse("*NOMOR 9* DIKEPUNG|TIGA BEK") == [
        [("NOMOR", True), ("9", True), ("DIKEPUNG", False)], [("TIGA", False), ("BEK", False)]]


def test_beat_captions_are_in_output_time():
    block, = captions.build({"captions": [{"text": "A *B*", "at": 0.5}]}, start=2.0, length=3.0)
    assert (block["start"], block["end"]) == (2.5, 5.0)
    assert [w["at"] for w in block["lines"][0]] == [2.5, 2.6]


def test_narration_becomes_captions_and_cues():
    beat = {"narration": "kiper sudah maju jauh dari gawangnya sekarang", "keywords": ["maju"]}
    blocks = captions.build(beat, 0.0, 4.0)
    assert len(blocks) == 2 and blocks[-1]["end"] == 4.0
    assert blocks[0]["lines"][1][0] == {"text": "maju", "key": True, "at": 0.2}
    assert captions.cue_time(blocks, "Gawangnya") > blocks[0]["end"] - 0.01


WORDS = [["nomor", 0.1, 0.4], ["sembilan", 0.4, 0.9], ["masih", 1.4, 1.7],
         ["punya", 1.7, 2.0], ["ruang", 2.0, 2.5]]


def test_headline_words_appear_when_they_are_said():
    beat = {"captions": [{"text": "*NOMOR 9*", "at": 0.9}, {"text": "ADA *RUANG*"}]}
    first, second = captions.build(beat, 10.0, 3.0, WORDS)
    assert [w["at"] for w in first["lines"][0]] == [10.1, 10.4]   # "9" with "sembilan"
    assert (first["start"], first["end"]) == (10.1, 11.4)
    assert [w["at"] for w in second["lines"][0]] == [11.4, 12.0]  # "ADA" with "masih"
    assert second["end"] == 13.0


def test_narration_captions_use_the_spoken_times():
    beat = {"narration": "nomor sembilan masih punya ruang", "keywords": ["ruang"]}
    blocks = captions.build(beat, 0.0, 3.0, WORDS)
    assert [w["at"] for line in blocks[0]["lines"] for w in line] == [0.1, 0.4, 1.4, 1.7]
    assert (blocks[0]["end"], blocks[1]["start"], blocks[1]["end"]) == (2.0, 2.0, 3.0)
    assert blocks[1]["lines"][0][0] == {"text": "ruang", "key": True, "at": 2.0}


def test_a_caption_nobody_says_keeps_its_own_time():
    beat = {"captions": [{"text": "INJURY TIME", "at": 0.3}]}
    block, = captions.build(beat, 1.0, 3.0, WORDS)
    assert (block["start"], block["end"]) == (1.3, 4.0)


def test_a_figure_standing_for_several_spoken_words_comes_with_the_first_of_them():
    said = [["unggul", 0.2, 0.6], ["tiga", 0.9, 1.1], ["kosong", 1.1, 1.5]]
    block, = captions.build({"captions": [{"text": "UNGGUL *3-0*"}]}, 0.0, 2.0, said)
    assert [w["at"] for w in block["lines"][0]] == [0.2, 0.9]
