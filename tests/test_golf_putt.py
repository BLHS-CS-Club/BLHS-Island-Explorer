"""Golf, year 4: the last three holes at state, seen from the ball."""
import random
import unittest

import minigame
from tests import pump


class ThePutt(unittest.TestCase):
    def setUp(self):
        random.seed(4)
        pump.load("golf")
        import putt
        self.putt, self.holes = putt, list(putt.HOLES)
        self.game = pump.begin(putt.Putt(4))

    def tearDown(self):
        self.putt.HOLES[:] = self.holes

    def go(self, seconds, arrows=(0, 0)):
        for _ in range(int(seconds * 60)):
            if self.game.over:
                return
            held = ["left"] if arrows[0] < 0 else ["right"] if arrows[0] > 0 else []
            minigame._step(self.game, {"h": held, "m": arrows, "p": None, "e": [], "n": 1})

    def rolls(self, hole, z, x=0.0):
        """Only this one hole, and the ball is on its way there already."""
        self.putt.HOLES[:] = [self.holes[hole]]
        game = self.game = pump.begin(self.putt.Putt(4))
        self.go(1.2)
        game.z, game.x, game.v, game.mine, game.rolling = z, x, 4.0, 1, True

    def test_a_putt_is_one_hit_and_then_it_rolls(self):
        self.go(1.5)
        self.assertEqual(self.game.hits, 1)
        self.assertGreater(self.game.z, 0.5)

    def test_leaning_right_goes_right_and_tips_the_green(self):
        self.go(1.5)
        self.go(0.6, (1, 0))
        self.assertGreater(self.game.x, 20)
        self.assertGreater(self.game.tilt, 3)

    def test_light_grass_is_fast_and_dark_grass_is_slow(self):
        self.rolls(0, 3)
        self.go(1)
        fast = self.game.v
        self.rolls(0, 3, 200)
        self.go(1)
        self.assertGreater(fast, self.game.v + 0.8)

    def test_a_dent_holds_it_and_costs_a_hit(self):
        z, side = self.holes[1]["dents"][0]
        self.rolls(1, z - 0.6, side)
        before = self.game.hits
        self.go(1.6)
        self.assertEqual(self.game.hits, before + 1)

    def test_a_leaf_is_a_ramp(self):
        z = self.holes[1]["leaves"][0]
        self.rolls(1, z - 0.4, self.putt.way(self.holes[1], z))
        self.go(0.35)
        self.assertGreater(self.game.high, 20)
        self.go(1.2)
        self.assertEqual(self.game.high, 0)

    def test_the_frog_eats_it_and_spits_it_out_close_to_the_hole(self):
        hole = self.holes[1]
        self.rolls(1, hole["frog"] - 1.4, self.putt.way(hole, hole["frog"]))
        before = self.game.hits
        self.go(2)
        self.assertGreater(self.game.z, hole["frog"] + 4)
        self.assertEqual(self.game.hits, before)

    def test_a_shoe_is_a_bumper(self):
        self.rolls(0, 5, 255)
        self.game.sideways = 200
        self.go(0.2)
        self.assertLess(self.game.sideways, 0)
        self.assertLess(self.game.x, 265)

    def test_nobody_stands_next_to_somebody_in_the_same_coat(self):
        for row in (self.putt.LEFT, self.putt.RIGHT):
            self.assertEqual(len(row), self.putt.GIANTS)
            for i, who in enumerate(row):
                self.assertNotEqual(who, row[i - 1])

    def test_there_is_a_picture_of_everybody_in_every_size(self):
        for who in range(6):
            first, last = self.putt.KINDS["g%d" % who]
            self.assertEqual((first, last), self.putt.KINDS["g0"])
            for name in self.putt.NAMED["g%d" % who][first:last + 1]:
                self.assertIn(name, minigame._SHEETS if hasattr(minigame, "_SHEETS") else [name])

    def test_everybody_around_the_hole_is_gone_when_the_next_one_starts(self):
        """You see the ground cut open while it falls in, with people on top and a worm and a mole in it, and none of that stays."""
        self.rolls(0, 51.4)
        around = lambda: [one for one in self.game._all if str(getattr(one, "picture", "")) in ("day2_under", "day2_cupfront", "day2_mole", "day2_worm", "day2_small") or str(getattr(one, "picture", "")).endswith("_10") and one.layer == "screen"]
        seen = 0
        for _ in range(60 * 5):
            self.go(1 / 60)
            if self.game.part == "under":
                seen = max(seen, len(around()))
            elif seen:
                break
        self.assertGreaterEqual(seen, 9)
        self.assertEqual(around(), [])

    def test_nobody_gets_stuck(self):
        self.rolls(0, 20, 220)
        self.game.mine = 5
        self.go(3)
        self.assertGreater(self.game.z, 28)

    def on_the_edge(self):
        self.rolls(2, 125.2)
        self.go(2)
        self.assertEqual(self.game.part, "edge")

    def test_after_a_number_is_a_whole_step_and_right_before_the_next_half_of_one(self):
        self.on_the_edge()
        game = self.game
        while game.time < game.first + self.putt.BEAT:
            self.go(0.02)
        self.go(0.1, (1, 0))
        self.assertEqual(game.steps, 1)
        while game.time < game.first + 2 * self.putt.BEAT + 0.72:
            self.go(0.02)
        self.go(0.1, (-1, 0))
        self.assertEqual(game.steps, 1.5)

    def test_only_one_step_for_every_number(self):
        self.on_the_edge()
        game = self.game
        while game.time < game.first + self.putt.BEAT:
            self.go(0.02)
        for i in range(6):
            self.go(0.05, (1 if i % 2 else -1, 0))
            if i < 2:
                self.assertEqual(game.steps, 1)
            self.assertLessEqual(game.steps, 1)
        self.assertEqual(game.steps, 0)                         # whoever goes on and on loses it again

    def test_when_nobody_leans_the_ten_seconds_are_over_and_it_costs_a_hit(self):
        self.on_the_edge()
        before = self.game.hits
        self.go(12)
        self.assertEqual(self.game.hits, before + 1)
        self.go(12)
        self.assertTrue(self.game.over)

    def test_the_top_line_is_short(self):
        for hole in self.holes:
            self.game.sets(hole)
            for z in range(hole["long"]):
                self.game.z = z
                self.assertLess(len(self.game.now()), 36)

    def test_the_screen_hears_about_everything_that_moves(self):
        """Things on the green go to the screen a shorter way, so here somebody checks that nothing gets lost on it."""
        heard, real, fields, asked = {}, self.putt.Putt._news, minigame._FIELDS, []

        def listens(game):
            out = real(game)
            for who, *rest in out.get("a", []):
                told = heard.setdefault(who, dict(enumerate(minigame._PLAIN)))
                for i in range(0, len(rest), 2):
                    told[rest[i]] = rest[i + 1]
            for one in game._all:
                if isinstance(one, self.putt.Flat):
                    for i in self.putt.PLACES:
                        now = getattr(one, fields[i])
                        asked.append(i)
                        self.assertEqual(heard[one._id][i], round(now, 2) if type(now) is float else now, fields[i])
            return out

        self.putt.Putt._news = listens
        try:
            self.game = pump.begin(self.putt.Putt(4))
            self.go(12)
        finally:
            self.putt.Putt._news = real
        self.assertGreater(len(asked), 60000)


if __name__ == "__main__":
    unittest.main()
