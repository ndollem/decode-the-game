import numpy as np

from ftm import matte, teams

GRASS = (110, 190, 150)   # BGR, matches raw-1.mp4
ORANGE = (60, 110, 230)
NAVY = (80, 40, 30)


def scene():
    image = np.full((200, 300, 3), GRASS, np.uint8)
    image[60:140, 100:130] = ORANGE
    image[60:140, 200:230] = NAVY
    return image


def test_estimate_hue_covers_the_pitch():
    lo, hi = matte.estimate_hue(scene())
    assert matte.is_grass(scene(), (lo, hi))[10, 10]


def test_alpha_keeps_players_inside_boxes_only():
    hue = matte.estimate_hue(scene())
    alpha = matte.player_alpha(scene(), [[90, 50, 140, 150]], hue)
    assert alpha[100, 115] == 255          # player
    assert alpha[100, 95] == 0             # grass inside the box
    assert alpha[100, 215] == 0            # another player, no box given


def test_cluster_separates_two_kits():
    hue = matte.estimate_hue(scene())
    boxes = {"P1": [100, 50, 130, 150], "P2": [200, 50, 230, 150]}
    colours = {k: teams.torso_colour(scene(), b, hue) for k, b in boxes.items()}
    colours["P3"] = colours["P1"] + 1
    labels, hexes = teams.cluster(colours, k=2)
    assert labels["P1"] == labels["P3"] == "A" and labels["P2"] == "B"
    assert hexes["A"].startswith("#")


def test_alpha_keeps_greenish_boots_and_dark_head():
    # on green-tinted broadcast footage, boots and hair share the pitch hue
    image = np.full((200, 300, 3), GRASS, np.uint8)
    image[40:52, 108:122] = (30, 60, 45)      # head: dark, same hue as grass
    image[52:110, 100:130] = ORANGE
    image[130:142, 100:130] = (170, 235, 200)  # boots: pale, same hue as grass
    image[160:180, 100:130] = (104, 182, 144)  # shaded grass stays grass
    hue = matte.estimate_hue(image)
    alpha = matte.player_alpha(image, [[96, 38, 134, 184]], hue)
    assert alpha[46, 115] > 200 and alpha[136, 115] > 200
    assert alpha[170, 115] < 40 and alpha[120, 115] < 40


def test_alpha_keeps_faint_boots_joined_to_the_legs():
    # soft footage: white boots end up barely brighter than the pitch
    faint = (122, 197, 162)
    image = np.full((200, 300, 3), GRASS, np.uint8)
    image[52:120, 100:130] = ORANGE
    image[120:132, 100:130] = faint            # boots, touching the legs
    image[120:132, 144:156] = faint            # same shade, on its own
    image[60:72, 130:142] = faint              # same shade, far above the feet
    hue = matte.estimate_hue(image)
    alpha = matte.player_alpha(image, [[80, 40, 162, 136]], hue)
    assert alpha[126, 115] > 200
    assert alpha[126, 150] < 40 and alpha[66, 136] < 40


def test_silhouettes_cut_the_player_without_surrounding_grass():
    noise = np.random.default_rng(0).integers(-3, 4, (200, 300, 3))
    image = np.full((200, 300, 3), GRASS, np.int16)
    image[60:140, 110:130] = ORANGE
    image = (image + noise).clip(0, 255).astype(np.uint8)
    hue = matte.estimate_hue(image)
    alpha = matte.silhouettes(image, [[100, 50, 140, 150]], hue)
    assert alpha[100, 120] > 240 and alpha[100, 105] < 15 and alpha[145, 120] < 15
    assert not matte.silhouettes(image, [], hue).any()


def test_green_shirt_on_green_grass_is_still_seen():
    image = np.full((200, 300, 3), GRASS, np.uint8)
    hue = matte.estimate_hue(image)
    image[60:140, 100:130] = (60, 110, 70)                       # dark green kit
    box = [100, 60, 130, 140]
    assert teams.grass_share(image, box, hue) > 0.6
    assert teams.torso_colour(image, box, hue) is None           # hue alone cannot see it
    colour = teams.torso_colour(image, box, hue, green_kit=True)
    assert colour is not None and colour[0] < 130                # the shirt, not the pitch


def test_green_kit_is_decided_for_the_whole_footage():
    assert not teams.has_green_kit([0.1] * 95 + [0.9] * 3)       # a few shadowed or hidden torsos
    assert teams.has_green_kit([0.1] * 70 + [0.9] * 30)          # one side wears green
    assert not teams.has_green_kit([])


def test_one_misread_frame_does_not_change_a_players_shirt():
    still = [np.eye(3)] * 40
    boxes = [[[100.0, 100, 130, 180, 0.9], [400.0, 100, 430, 180, 0.9]] for _ in range(40)]
    labels = [["B", "other"] for _ in range(40)]
    labels[10][0] = labels[11][0] = labels[25][0] = "other"      # shadowed frames
    steady = teams.steady(boxes, labels, still)
    assert {row[0] for row in steady} == {"B"}
    assert {row[1] for row in steady} == {"other"}               # the referee stays out


def test_a_box_that_passes_to_another_player_keeps_both_shirts():
    still = [np.eye(3)] * 80
    boxes = [[[100.0, 100, 130, 180, 0.9]] for _ in range(80)]
    labels = [["A"]] * 40 + [["B"]] * 40
    assert teams.steady(boxes, labels, still) == labels
    assert teams.steady(boxes, labels, still, cuts=[40]) == labels
