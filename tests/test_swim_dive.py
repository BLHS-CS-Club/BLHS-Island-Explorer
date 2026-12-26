"""Swim & Dive: who he swims past comes along, straight means no splash, three pairs of goggles at a time, and the wave does what a wave does."""
import math
import os
import random
import re
import unittest

import minigame
from tests import pump

ISLE = next(os.path.join(r, "swim-dive") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "swim-dive")))


def begin(year):
    random.seed(1)
    pump.load("swim-dive")
    game = __import__("island").meet(year)
    pump.begin(game)
    return game


def wait(game, seconds, **hands):
    """Lets some time go by, with the keys and the mouse the way hands says."""
    for step in range(round(seconds * 60)):
        minigame._step(game, dict({"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}, **hands))


def tap(game):
    minigame._step(game, {"h": ("space",), "m": (0, 0), "p": None, "e": [["press", "space"]], "n": 1})


def until(game, there, most=60):
    """Lets time go by until something is true."""
    for step in range(most * 60):
        if there():
            return
        wait(game, 1 / 60)
    raise AssertionError("that never happened")


class SwimAndDive(unittest.TestCase):
    def test_nothing_goes_wrong_before_he_does_something(self):
        for year in (1, 2):
            game = begin(year)
            wait(game, 40)
            self.assertFalse(game.over)
            self.assertEqual(0, game.score)

    # ---- the first practice

    def in_the_pool(self, *others):
        """He swims, and nobody else is in the pool than these: how far in front of him they are, and how they swim."""
        game = begin(1)
        tap(game)
        until(game, lambda: game.mode == "laps", 3)
        for f in game.free + game.jumpers:
            f.remove()
        game.jumpers = []
        game.free = [__import__("practice").Swimmer("a", game.s + far, stroke, 40) for far, stroke in others]
        wait(game, 0.1)
        return game

    def test_behind_somebody_he_is_only_as_fast_as_they_are(self):
        game = self.in_the_pool((90, "crawl"))
        wait(game, 3)
        self.assertEqual([], game.line)
        self.assertLess(game.v, 60)

    def test_whoever_he_swims_past_comes_along(self):
        game = self.in_the_pool((90, "crawl"))
        for step in range(300):
            if not game.line:
                wait(game, 1 / 60, h=("up",), m=(0, -1))
        self.assertEqual(1, len(game.line))
        self.assertEqual([], [f for f in game.free if f in game.line])
        wait(game, 2)
        self.assertLess(game.out, 0.2)                             # and then he's back on his own side

    def test_whoever_stays_in_the_middle_loses_somebody(self):
        for stays, left in ((False, 3), (True, 2)):
            game = self.in_the_pool()
            Swimmer = __import__("practice").Swimmer
            for i in range(3):
                game.joins(Swimmer("b", game.s - 50 * i - 50), False)
            other = Swimmer("c", 1040 - game.s - 260, "back", 60)
            other.out = other.row = 1                              # he's passing somebody too, right where Thor wants to go
            other.pal = other
            game.free.append(other)
            for step in range(130):
                wait(game, 1 / 60, **({"h": ("up",), "m": (0, -1)} if stays else {}))
            self.assertEqual(left, len(game.line))

    def test_whoever_forgets_the_flip_hits_the_wall(self):
        for flips in (False, True):
            game = self.in_the_pool()
            until(game, lambda: game.to_wall() / max(game.v, 60) < 0.2, 10)
            if flips:
                tap(game)
            until(game, lambda: game.turns, 5)
            self.assertEqual(flips, game.v > 200)

    def test_only_one_of_them_swims_past_somebody_at_a_time(self):
        for seed in range(4):
            game = begin(1)
            random.seed(seed)
            tap(game)
            for step in range(60 * 70):
                wait(game, 1 / 60)
                self.assertLess(len([f for f in game.free if (f.slow or f.row == 1) and not f.pal]), 2)

    def test_whoever_takes_long_gets_fins(self):
        game = self.in_the_pool((400, "crawl"), (460, "crawl"), (700, "crawl"))
        game.throws_fins()
        until(game, lambda: game.fins > 0, 12)
        before, fast = game.v, 0
        for step in range(60):
            wait(game, 1 / 60)
            fast = max(fast, game.v)
        self.assertGreater(fast, before + 60)
        for i in range(3):
            game.joins(__import__("practice").Swimmer("b", game.s - 50 * i - 50), False)
        many = len(game.line)
        game.fins = 0
        game.circle = 1
        game.bump(game.line[-1])
        self.assertEqual(many - 1, len(game.line))                  # and a bump costs only one from then on

    def test_when_everybody_is_in_the_circle_the_water_turns(self):
        game = begin(1)
        tap(game)
        until(game, lambda: game.mode == "laps", 3)
        for many in (1, 8):
            until(game, lambda: len(game.free) + len(game.jumpers) + len(game.line) >= many, 5)
            for f in game.free + game.jumpers:
                game.joins(f, False)
            game.free, game.jumpers = [], []
            wait(game, 0.1)
        until(game, lambda: game.mode == "whirl", 3)
        wait(game, 0.5)
        self.assertEqual((1, [1]), (game.closed, game._done))
        until(game, lambda: game.mode == "laps", 12)
        self.assertEqual(3, len([f for f in game.line if f.teal]))   # they want to do it once more, and the others are dizzy

    # ---- the tower

    def dive(self, turned, n=0, twists=0, hands=0):
        """He comes to the water in that dive, with that many degrees behind him."""
        game = begin(2)
        until(game, lambda: game.ready, 5)
        random.seed(2)
        game.n, game.turned, game.twists, game.tucked, game.ready, game.hands = n, turned, twists, False, False, hands
        game.splashes()
        wait(game, 1)
        return game

    def test_eleven_dives_and_the_last_one_from_the_very_top(self):
        tower = __import__("tower")
        self.assertEqual(11, len(tower.DIVES))
        self.assertEqual(len(tower.FLOORS) - 1, 10 // 2)           # after two dives it's one platform higher
        self.assertEqual(tower.DIVES[-1][2], max(halves or 0 for name, way, halves, twists in tower.DIVES))

    def test_whoever_always_holds_it_equally_long_gets_no_star(self):
        game, held, rest = begin(2), 0, 1.1
        while not game.over and game.time < 150:
            held, rest = held - 0.05, rest - 0.05
            press = [["press", "space"]] if rest <= 0 else []
            if press:
                held, rest = 1.6, 3.4
            minigame._step(game, {"h": ("space",) if held > 0 else (), "m": (0, 0), "p": None, "e": press, "n": 3})
        self.assertTrue(game.over)
        self.assertLess(game.score, game.goals[0])

    def test_the_straighter_the_better(self):
        points = [self.dive(540 + off).score for off in (0, 8, 20, 45, 80)]
        self.assertEqual(sorted(points, reverse=True), points)
        self.assertGreater(points[0], 4 * points[-1])

    def test_when_they_want_two_and_a_half_three_and_a_half_are_not_better(self):
        right = self.dive(900, 5).score
        for turned in (540, 1260):
            self.assertGreater(right, 2 * self.dive(turned, 5).score)
        self.assertGreater(self.dive(900, 6, 1).score, 2 * self.dive(900, 6).score)     # and there it needs a twist

    def test_another_dive_than_the_one_on_the_sign_is_a_failed_dive_even_without_a_splash(self):
        for turned, n, twists in ((540, 5, 0), (900, 6, 0), (1260, 7, 1), (0, 0, 0), (180, 4, 0)):
            game = self.dive(turned, n, twists)
            self.assertEqual((10, 0, 0, False), (game.entry[0], game.clean, game.rights, game.right))
            self.assertLessEqual(max(game.notes), 2)
            self.assertLess(game.score, 20)
        game = self.dive(900, 5)
        self.assertEqual((1, 1, [10] * 5), (game.clean, game.rights, game.notes))

    def test_his_hands_decide_how_much_it_splashes(self):
        points = [self.dive(900, 5, 0, early).score for early in (0, 0.1, 0.15, 0.25, 0.5)]
        self.assertEqual(sorted(points, reverse=True), points)
        self.assertGreater(points[0], self.dive(900, 5, 0, None).score * 1.8)       # and whoever doesn't press gets a five

    def test_the_first_time_the_water_waits_for_him(self):
        for presses in (True, False):
            game = begin(2)
            until(game, lambda: game.ready, 5)
            tap(game)
            for step in range(200):
                if game.turned < 150:
                    wait(game, 1 / 60, h=("space",))
            until(game, lambda: game.falling and game.t >= game.touch - 0.011, 9)
            wait(game, 1.2)
            self.assertTrue(game.falling)
            if presses:
                tap(game)
            until(game, lambda: not game.falling, 5)
            self.assertEqual(10 if presses else 5, game.entry[0])        # and whoever does what it says gets all tens

    def test_the_best_and_the_worst_card_do_not_count(self):
        game = self.dive(900, 5, 0, 0.15)
        self.assertEqual([7, 8, 8, 8, 9], sorted(game.notes))
        self.assertEqual(int(24 * 5 / 2), game.score)

    def test_nobody_cheers_when_he_just_falls_down_at_the_end(self):
        for turned, twists, cheers in ((0, 0, False), (1620, 3, True)):
            game, heard = begin(2), []
            until(game, lambda: game.ready, 5)
            game.sound, game.cheer = heard.append, lambda *who: heard.append("cheer")
            game.n, game.turned, game.twists, game.tucked, game.ready, game.hands = 10, turned, twists, False, False, 0
            game.splashes()
            end = game.the_end()
            game.run(end)
            wait(game, 6)
            self.assertEqual(cheers, "cheer" in heard)

    def test_whoever_lets_go_when_the_number_turns_gold_goes_in_straight(self):
        for n in (5, 7, 10):
            game = begin(2)
            until(game, lambda: game.ready, 5)
            game.n, game.floor = n, n // 2
            game.stand(n // 2)
            tap(game)
            for step in range(300):
                if game.count.color != "#ffd257":
                    wait(game, 1 / 60, h=("space",))
            wait(game, 0.2, h=("space",))
            until(game, lambda: game.near() and game.until_water() < 0.03, 9)
            tap(game)
            until(game, lambda: not game.falling, 9)
            self.assertEqual(__import__("tower").DIVES[n][2], round(game.turned / 180))
            self.assertGreater(game.entry[0], 5)

    def test_only_a_short_tap_is_a_twist(self):
        for long, twists in ((0.05, 1), (0.4, 0)):
            game = begin(2)
            until(game, lambda: game.ready, 5)
            tap(game)
            wait(game, 0.5, h=("space",))
            wait(game, 0.3)
            tap(game)
            wait(game, long, h=("space",))
            wait(game, 0.1)
            self.assertEqual(twists, game.twists)

    # ---- the pictures

    def test_everything_it_shows_is_in_paint_txt(self):
        with open(os.path.join(ISLE, "paint.txt"), encoding="utf-8") as f:
            things = f.read().split("\nTHINGS\n")[1].split("\nHOST\n")[0]
        told = {line.split(":")[0] for line in things.split("\n") if ":" in line}
        there = {name[:-4] for name in os.listdir(os.path.join(ISLE, "art")) if name.endswith(".png")} - {"stage"}
        self.assertEqual(there, told)


if __name__ == "__main__":
    unittest.main()
