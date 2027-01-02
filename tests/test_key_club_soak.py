"""Key Club, year 2: what hits him and what doesn't, who pays how much, and what the rope is good for.

Who gets how many stars is in tests/test_lazy.py, and python tools/lazy.py key-club --year 2 prints it.
"""
import os
import random
import runpy
import sys
import unittest

import minigame
from tests import pump
from tools import lazy, people


def fair(part=None):
    """The game right after its first second. With part only that part of the evening gets played."""
    pump.load("key-club")
    random.seed(2)
    game = __import__("island").tonight(2)
    if part is not None:
        def only():
            yield from part(game)
        game.play = only
    return pump.begin(game)


def goes(game, seconds, keys=(), press=()):
    """Plays on for a while, with these keys held down, and press gets pressed once."""
    across, down = ("right" in keys) - ("left" in keys), ("down" in keys) - ("up" in keys)
    for step in range(int(seconds * 60)):
        events = [["press", k] for k in press] if step == 0 else []
        minigame._step(game, {"h": list(keys), "m": (across, down), "p": None, "e": events, "n": 1})


def quiet(game):
    yield 60


class Soak(unittest.TestCase):
    def setUp(self):
        self.game = fair(quiet)
        self.soak = sys.modules["soak"]

    def one(self, high, press_at=None, keys=(), x=0):
        """Throws one at him, and says if he got wet."""
        game = self.game
        shot = game.throw(game.thor.x + x, high, 1, 1.0)
        if press_at is not None:
            goes(game, press_at, keys)
            goes(game, 1.1 - press_at, keys, ("up",))
        else:
            goes(game, 1.1, keys)
        self.assertTrue(shot.gone)
        return game.hits > 0

    def test_he_jumps_over_the_low_ones(self):
        self.assertTrue(self.one(self.soak.LOW))
        self.game = fair(quiet)
        self.assertFalse(self.one(self.soak.LOW, press_at=0.7))

    def test_he_slides_under_the_high_ones(self):
        self.assertTrue(self.one(self.soak.HIGH))
        self.game = fair(quiet)
        self.assertFalse(self.one(self.soak.HIGH, keys=("down",)))

    def test_for_the_ones_in_the_middle_he_has_to_go_away(self):
        self.assertTrue(self.one(self.soak.MIDDLE, keys=("down",)))
        self.game = fair(quiet)
        self.assertFalse(self.one(self.soak.MIDDLE, x=40))
        self.assertEqual(2, self.game.score)                     # a dollar, and one more because it was close

    def test_nobody_pays_when_it_was_never_close(self):
        self.assertFalse(self.one(self.soak.MIDDLE, x=-130))
        self.assertEqual(0, self.game.score)

    def test_whoever_stays_dry_gets_more_until_he_is_wet(self):
        for k in range(8):
            self.one(self.soak.MIDDLE, x=40)
        self.assertEqual(2, self.game.price)
        self.assertEqual("A miss: 2 dollars", self.game.sign.text)
        before, lit = self.game.score, self.game.lit
        self.one(self.soak.MIDDLE)
        self.assertEqual((1, before - 2), (self.game.price, self.game.score))
        goes(self.game, 2)
        self.assertEqual("free", self.game.state)
        self.assertGreaterEqual(self.game.lit, lit)              # nobody has to move out again

    def test_a_row_only_pays_when_all_of_it_has_missed(self):
        for x, pays in ((40, 4), (0, 0)):
            self.game = game = fair(quiet)
            row = {"left": 0, "dry": True, "pays": 4}
            for k in (x, x + 60, x + 120):
                game.throw(game.thor.x + k, self.soak.MIDDLE, 1, 1.0, row=row)
            goes(game, 1.2)
            self.assertEqual(pays, game.score)

    def test_the_first_one_waits_until_he_has_moved(self):
        game = fair()
        goes(game, 5.0)
        self.assertEqual((1, 0), (game.score, game.hits))
        goes(game, 0.5, ("left",))
        goes(game, 2.0)
        self.assertEqual(0, game.hits)
        self.assertGreater(game.score, 1)

    def test_the_rope_doubles_it_and_without_it_nothing_does(self):
        for pulls in (True, False):
            game = fair(lambda g: g.tub())
            game.score = game.paid = 100
            for step in range(60 * 40):
                if game.over:
                    break
                goes(game, 1 / 60, press=(game.wants,) if pulls and game.wants and step % 20 == 0 else ())
            with self.subTest(pulls=pulls):
                self.assertTrue(game.over)
                self.assertEqual(200 if pulls else 100, game.score)
                self.assertEqual(1, len([a for a in game._all if a.picture == "soak_tub_empty"]))

    def test_whoever_only_jumps_around_slips(self):
        game = self.game
        for k in range(5):
            goes(game, 0.7, press=("up",))
            if game.state == "slips":
                break
        self.assertEqual("slips", game.state)
        goes(game, 1.2)
        self.assertEqual("free", game.state)

    def test_the_key_over_his_head_says_how_to_get_past_the_next_one(self):
        game, soak = self.game, self.soak
        for high, key, word in ((soak.LOW, "up", "Jump"), (soak.HIGH, "down", "Slide")):
            shot = game.throw(game.thor.x, high, 1, 1.6)
            goes(game, 1.3)
            self.assertEqual(("[%s] %s" % (key, word), True), (game.tip.text, game.tip.now))
            goes(game, 2.5)
            self.assertTrue(shot.gone)
            self.assertEqual("", game.tip.text)
        # away from where it comes from
        shot = game.throw(game.thor.x, soak.MIDDLE, 1, 1.6, start=(100, 200))
        goes(game, 0.3)
        self.assertEqual("[right] Run", game.tip.text)

    def test_the_key_goes_away_once_he_knows_it_and_comes_back_when_he_is_wet(self):
        game, soak = self.game, self.soak
        game.sure["up"] = 5
        game.throw(game.thor.x, soak.LOW, 1, 1.0)
        goes(game, 0.8)
        self.assertEqual("", game.tip.text)
        goes(game, 2.5)
        self.assertEqual(1, game.hits)
        game.throw(game.thor.x, soak.LOW, 1, 1.0)
        goes(game, 0.8)
        self.assertEqual("[up] Jump", game.tip.text)

    def test_the_first_low_one_waits_until_he_jumps(self):
        game, soak = self.game, self.soak
        shot = game.throw(game.thor.x, soak.LOW, 1, 1.5)
        shot.shows = game.time + 7
        goes(game, 4)
        self.assertFalse(shot.gone)
        goes(game, 1.2, press=("up",))
        self.assertTrue(shot.gone)
        self.assertEqual(0, game.hits)

    def test_a_light_shows_the_gap_and_it_is_dry_there(self):
        game, soak = self.game, self.soak
        row = {"left": 0, "dry": True, "pays": 5}
        game.run(game.shines(288))
        for x in (200, 240, 340, 400):
            game.throw(x, soak.MIDDLE, 1, 2.0, row=row)
        goes(game, 0.3)
        self.assertEqual("[left] To the light", game.tip.text)
        self.assertTrue(all(b.x == 288 and b.alpha > 0.2 for b in game.light))
        game.thor.x = 288
        goes(game, 2.2)
        self.assertEqual((0, 0, None), (game.hits, game.light[0].alpha, game.safe))

    def test_a_round_takes_about_two_minutes(self):
        plays = runpy.run_path(os.path.join(lazy.PLAYS, "key-club.py"))["plays"]
        for n, who in enumerate(people.PEOPLE):
            with self.subTest(who=who):
                pump.load("key-club")
                random.seed(2)
                game = __import__("island").tonight(2)
                lazy.play(game, people.PEOPLE[who](n, plays))
                self.assertTrue(game.over)
                self.assertTrue(105 <= game.time <= 135, game.time)
                self.assertLess(len(game._all), 95)


if __name__ == "__main__":
    unittest.main()
