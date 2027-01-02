"""Swim & Dive, Senior Night: whoever keeps tapping gets to the moon too, nobody is in the stand twice, and all of them jump once more."""
import random
import unittest

from tests.test_swim_dive_late import begin, tap, until, wait


class SeniorNight(unittest.TestCase):
    def taps_on(self, seed, most=200):
        """Somebody who taps every quarter to three quarters of a second and never looks."""
        game = begin(4)
        rng, soon = random.Random(seed), 0
        while not game.over and game.time < most:
            if game.time >= soon:
                soon = game.time + rng.uniform(0.25, 0.75)
                tap(game, "space")
            else:
                wait(game, 1 / 60)
        return game

    def test_whoever_keeps_tapping_gets_to_the_end_too(self):
        for seed in (1, 2, 3):
            game = self.taps_on(seed)
            self.assertTrue(game.over, seed)
            self.assertLess(game.time, 150)
            self.assertEqual(0, game.stars)
            for i, one in enumerate(game.swims):                        # and everybody who jumped in has a place of his own
                for other in game.swims[:i]:
                    self.assertFalse(abs(one.x - other.x) < 6 and abs(one.y - other.y) < 15, (seed, len(game.swims), one.x, one.y))

    def test_a_tap_far_too_early_never_costs_thor_his_try(self):
        game = begin(4)
        until(game, lambda: game.now and game.now.state == "bounces")
        s = game.now
        s.kind, s.level = "thor", 4                                     # a long way up, so there's a lot of time to be too early
        n = s.bounces
        until(game, lambda: s.bounces > n and s.beat - game.time > 1)
        tap(game, "space")
        self.assertFalse(s.used)
        until(game, lambda: game.time >= s.beat)
        tap(game, "space")
        self.assertEqual(5, s.level)

    def test_a_finger_that_slips_costs_nothing(self):
        game = begin(4)
        until(game, lambda: game.now and game.now.state == "bounces")
        s = game.now
        s.level = 3
        n = s.bounces
        until(game, lambda: s.bounces > n and game.time >= s.beat)
        tap(game, "space")
        wait(game, 0.22)
        tap(game, "space")
        self.assertFalse(s.used and not s.good)

    def test_nobody_is_in_the_stand_twice(self):
        for seed in range(6):
            random.seed(seed)
            game = begin(4)
            for row in (3, 4):
                game.sit(row, False)
            looks = [fan.look for fan in game.fans]
            self.assertEqual(35, len(set(looks)))
            self.assertEqual(1, looks.count("host"))
            kinds = lambda fan: fan.look.rstrip("0123456789")
            close = [(a.look, b.look) for a in game.fans for b in game.fans
                     if a is not b and a.row == b.row and abs(a.by - b.by) < 60 and kinds(a) == kinds(b)]
            self.assertLess(len(close), 3)

    def test_the_tens_are_gone_after_a_moment(self):
        game, seniors, seen = begin(4), __import__("seniors"), []
        words = seniors.Words
        seniors.Words = lambda *a, **more: seen.append(words(*a, **more)) or seen[-1]
        try:
            game.run(game.tens(400))
            wait(game, 0.4)
            self.assertFalse(seen[0].gone)
            wait(game, 1.2)
            self.assertTrue(seen[0].gone)
        finally:
            seniors.Words = words

    def row(self):
        """All of them are out of the water, and the first one is about to land on the board."""
        game = begin(4)
        until(game, lambda: game.now and game.now.state == "bounces")
        for row in (3, 4):
            game.sit(row, False)
        for n, look in enumerate(("curls", "blond", "left", "right", "duck", "glasses", "gown", "dark")):
            game.run(game.comes_up(look, 200 + 40 * n))
        game.now, game.next, game.turn = None, None, 7                  # now the evening goes on with the long row by itself
        until(game, lambda: len(game.row) == 8 and all(c.out for c in game.row), most=8)
        return game, list(game.row)

    def test_one_tap_for_everybody_in_the_row_and_the_splash_grows(self):
        game, row = self.row()
        for c in row:
            until(game, lambda: game.time >= c.beat - 0.02, most=4)
            tap(game, "space")
        self.assertEqual([2, 3, 4, 5, 5, 5, 5, 5], [c.level for c in row])
        until(game, lambda: all(c.thrown for c in row), most=3)
        wait(game, 0.5)
        self.assertGreater(sum(fan.wet for fan in game.fans), 24)
        until(game, lambda: len(game.mates) == 8, most=4)               # and they're back in the pool

    def test_without_a_tap_they_only_fall_in(self):
        game, row = self.row()
        until(game, lambda: all(c.thrown for c in row), most=12)
        self.assertEqual(0, sum(fan.wet for fan in game.fans))
        until(game, lambda: len(game.mates) == 8, most=4)

    def test_nobody_talks_under_the_leave_button(self):
        game = begin(4)
        for row in (3, 4):
            game.sit(row, False)
            for n in range(20):
                game.shout("EVERYBODY AGAIN!")
                for fan in game.fans:
                    if fan.bubble:
                        self.assertEqual(row, fan.row)
                        self.assertTrue(480 < fan.by < 530, fan.by)     # the line on top ends left of it, the button starts right of it
                        fan.hush()

    def test_whoever_is_wet_has_his_arms_up_and_is_brighter_than_before(self):
        game = begin(4)
        fan = game.fans[0]
        dark = sum(int(fan.tint[i:i + 2], 16) for i in (1, 3, 5))
        game.wet(fan)
        self.assertTrue(fan.picture.endswith("_wet"))
        self.assertGreater(sum(int(fan.tint[i:i + 2], 16) for i in (1, 3, 5)), dark + 80)
        self.assertGreater(int(fan.tint[1:3], 16), 220)


if __name__ == "__main__":
    unittest.main()
