"""Choir: nothing is lost before somebody does something, every year can be won and lost, and every special moment does what it says."""
import json
import os
import random
import re
import unittest

import minigame
from tests import pump

ISLE = next(os.path.join(r, "choir") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "choir")))


def begin(year, seed=1):
    random.seed(seed)
    pump.load("choir")
    game = __import__("island").concert(year)
    pump.begin(game)
    return game


def wait(game, seconds, watch=None, **hands):
    """Lets some time go by, with the keys and the mouse the way hands says. It stops as soon as watch is true."""
    for step in range(round(seconds * 60)):
        minigame._step(game, dict({"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}, **hands))
        if watch and watch():
            return True
    return not watch


def press(game, key):
    minigame._step(game, {"h": (key,), "m": (0, 0), "p": None, "e": [pump.press(key)], "n": 1})


class Choir(unittest.TestCase):
    def test_nothing_goes_wrong_before_somebody_does_something(self):
        for year in (1, 2, 3, 4):
            game = begin(year)
            wait(game, 45)
            self.assertFalse(game.over, year)
            self.assertIsNone(game.clock, year)
            self.assertEqual(0, game.score, year)

    def test_everybody_in_the_games_is_on_the_list(self):
        """In the browser a picture that nobody asked for isn't there."""
        for name in ("street", "flight", "stairs", "window", "voices"):
            with open(os.path.join(ISLE, name + ".py"), encoding="utf-8") as f:
                text = f.read()
            for word in ("shuffle(", ".gauss(", ".sample(", "zfill(", "super().start"):
                self.assertNotIn(word, text, name)

    # ---- the street

    def test_the_song_starts_when_his_voice_is_in_the_first_window(self):
        game = begin(1)
        wait(game, 6)
        still = game.camera
        wait(game, 3)
        self.assertEqual(still, game.camera)
        first = game.ahead[0]
        while abs(game.tip.y - first.y) > 8:
            press(game, "up" if game.tip.y > first.y else "down")
            wait(game, 0.3)
        self.assertTrue(first.lit)
        wait(game, 1)
        self.assertGreater(game.camera, still + 50)

    def test_the_windows_are_jingle_bells(self):
        game = begin(1)
        notes = [w.note for one in game.standing + game.todo for w in getattr(one, "windows", ()) if w.kind == "window" and w.note != "howl"]
        song = [minigame.pitch(n) for n in "B4 B4 B4 B4 B4 B4 B4 D5 G4 A4 B4".split()]
        heard = [minigame.pitch(n) for n in notes]
        self.assertEqual(song, heard[:11])

    def test_he_can_always_get_around_a_sleeping_baby(self):
        """The window he wants is never the one right next to them."""
        game, babies = begin(1), 0
        for house in [h for h in game.todo if hasattr(h, "windows")]:
            for baby in [w for w in house.windows if w.kind == "baby"]:
                babies += 1
                self.assertTrue(all(abs(w.y - baby.y) > 40 for w in house.windows if w is not baby))
        self.assertGreater(babies, 3)

    def test_there_is_no_gap_between_the_houses(self):
        """Where houses stand next to each other, nobody can look through between two of them."""
        houses = sorted([h for h in begin(1).todo if hasattr(h, "windows")], key=lambda h: h.left)
        for a, b in zip(houses, houses[1:]):
            self.assertFalse(0.5 < b.left - a.right < 30, "a slit at %d" % a.right)

    def test_the_choir_answers_when_all_nine_lamps_are_on(self):
        game = begin(1)
        wires = next(s for s in game.todo if hasattr(s, "lamps"))
        wires.build(game)
        game.standing.append(wires)
        seen = []
        game.float = lambda text, at, tone="plain": seen.append(text)
        for lamp in wires.lamps:
            self.assertEqual(seen, [])
            game.lamp_lit(lamp)
        self.assertEqual((["All nine!"], 9), (seen, game.lamps))

    def test_a_baby_that_wakes_up_sings_too(self):
        game = begin(1)
        game.score = game.lights = 20
        baby = next(w for h in game.todo if hasattr(h, "windows") for w in h.windows if w.kind == "baby")
        baby.build()
        game.chain = 9
        game.baby_lit(baby)
        self.assertEqual((20, 1, 0), (game.score, game.babies, game.chain))
        self.assertGreater(game.crying, game.time + 2)

    def test_both_voices_go_through_their_own_windows(self):
        game = begin(1)
        for x, his, hers in list(game.pairs):
            self.assertEqual((his, hers), tuple(round(y, 3) for y in game.courses(x)))

    def test_the_star_at_the_end_can_be_reached(self):
        game = begin(1)
        game.lights = 30
        game.camera = game.square_at
        game.square_time = True
        game.run(game.square())
        self.assertTrue(wait(game, 40, lambda: game.over))
        self.assertEqual(game.star.picture, "tree_star")

    # ---- the flight

    def test_they_stay_in_the_theater_until_both_sides_have_sung(self):
        game = begin(2)
        wait(game, 25)
        self.assertFalse(game.flies)
        for side in ("left", "right", "left", "right"):
            wait(game, 1.5, h=(side,))
        self.assertTrue(wait(game, 14, lambda: game.flies, h=("left",)))

    def test_a_side_runs_out_of_air_and_fills_up_again(self):
        game = begin(2)
        left = game.halves[0]
        self.assertTrue(wait(game, 4, lambda: left.out > 0, h=("left",)))
        wait(game, 0.2, h=("left",))
        self.assertFalse(left.sings)
        wait(game, 4)
        self.assertGreater(left.air, 2.9)

    def test_two_sides_climb_and_silence_sinks(self):
        game = begin(2)
        game.flies, game.way, game.high = True, 15, 60
        wait(game, 1, h=("left", "right"))
        up = game.high
        self.assertGreater(up, 60)
        wait(game, 1.5)
        self.assertLess(game.high, up - 30)

    def test_whoever_waits_on_a_dock_hops_when_the_height_is_right(self):
        for high, hops in ((46, True), (110, False)):
            game = begin(2)
            game.flies, game.way = True, 13
            said = []
            while game.way < 14.4:
                game.high, game.fast = high, 0
                wait(game, 0.05, h=("left",))
                said += [who.bubble for d in game.open for who in d.people if who.bubble]
            self.assertEqual(bool(said), hops)

    def test_the_hint_knows_if_he_was_too_low_or_too_high(self):
        for low, word in ((True, "both sides"), (False, "too high")):
            game = begin(2)
            game.say_now("Watch the wind")
            game.run(game.reminds(low))
            wait(game, 1)
            self.assertIn(word, game.now)
            wait(game, 5)
            self.assertEqual("Watch the wind", game.now)

    def test_hiccups_only_go_away_when_that_side_is_quiet(self):
        game = begin(2)
        right = game.halves[1]
        right.hiccups = True
        wait(game, 2.6, h=("right",))
        self.assertTrue(right.hiccups)
        wait(game, 3)
        self.assertFalse(right.hiccups)

    def test_the_keys_stay_until_he_has_climbed(self):
        game = begin(2)
        for side in ("left", "right", "left"):
            wait(game, 1.5, h=(side,))
        self.assertTrue(wait(game, 14, lambda: game.flies, h=("left",)))
        for side in ("right", "left", "right"):
            wait(game, 1.4, h=(side,))
        self.assertEqual(len(game.keys), 2)
        self.assertTrue(wait(game, 4, lambda: not game.keys, h=("left", "right")))

    def test_the_start_sign_shows_them_in_the_air(self):
        """Nobody gasps in there, and somebody comes on board."""
        random.seed(1)
        pump.load("choir")
        game = __import__("island").concert(2)
        game._acting = True
        pump.begin(game)
        self.assertFalse(wait(game, 9, lambda: any(h.out > 0 for h in game.halves) or not game.flies))
        self.assertGreater(game.score, 1)

    def test_they_land_in_new_york_and_the_goose_is_there(self):
        game, side = begin(2), 0
        while not game.over and game.time < 150:
            if game.halves[side].air < 0.8:
                side = 1 - side
            wait(game, 0.1, h=(("left", "right")[side],))
        self.assertTrue(game.over)
        self.assertIn("goose", [t.picture for t in game.things])
        self.assertEqual(game.score, len(game.riders))

    def test_gulls_cross_the_sky_where_everybody_can_see_them(self):
        # the view is far along by then, and birds that stay at the start of the world are never on the screen
        game, side, seen = begin(2), 0, 0
        while game.lands < 2 and game.time < 60:
            if game.halves[side].air < 0.8:
                side = 1 - side
            wait(game, 0.1, h=(("left", "right")[side],))
            seen += any((t.picture or "").startswith("gull") and 60 < t.x - game.camera < 580 for t in game._all)
        self.assertGreater(seen, 20)

    # ---- the lobby

    def test_somebody_can_take_choir_all_four_years(self):
        # without this line in island.json everybody only ever gets the first year's game
        with open(os.path.join(ISLE, "island.json"), encoding="utf-8") as f:
            isle = json.load(f)
        self.assertTrue(isle["every_year"])
        self.assertEqual(3, len(isle["later_years"]))

    def test_what_is_on_the_board_is_in_the_facts(self):
        with open(os.path.join(ISLE, "island.json"), encoding="utf-8") as f:
            text = json.dumps(json.load(f)["facts"])
        for word in ("April 23 and 24, 2027", "Ellensburg", "Vocal Persuasion", "PAC"):
            self.assertIn(word, text)
        self.assertIsNone(re.search("[Rr]oom [0-9]", text))


if __name__ == "__main__":
    unittest.main()
