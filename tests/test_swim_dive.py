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

    def test_the_card_of_a_lost_practice_says_how_many_followed_him(self):
        game = begin(1)
        tap(game)
        until(game, lambda: game.mode == "laps", 3)
        until(game, lambda: game.over, 200)
        self.assertEqual(0, game.stars)
        self.assertEqual("When the time was up, %d of 8 followed you." % game.followed, game._end["lines"][1])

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

    def test_when_somebody_swims_away_it_says_why(self):
        game = self.in_the_pool()
        Swimmer = __import__("practice").Swimmer
        for i in range(3):
            game.joins(Swimmer("b", game.s - 50 * i - 50), False)
        told = []
        game.call = lambda text=None, *more: told.append(text)
        game.circle = 1
        game.bump(game.line[-1])
        self.assertEqual((1, "You bumped somebody! 2 swam away."), (len(game.line), told[-1]))
        game.lose(5, "Too late at the wall!")                       # never more than there are
        self.assertEqual(([], "Too late at the wall! 1 swam away."), (game.line, told[-1]))

    def test_the_first_two_walls_cost_nothing(self):
        game = self.in_the_pool()
        game.joins(__import__("practice").Swimmer("b", game.s - 50), False)
        until(game, lambda: game.turns == 2, 20)
        wait(game, 1)
        self.assertEqual(1, len(game.line))
        until(game, lambda: game.turns == 3, 20)
        wait(game, 1)
        self.assertEqual(0, len(game.line))

    def test_the_key_he_needs_hangs_over_him(self):
        game = begin(1)
        wait(game, 0.2)
        self.assertEqual("[space] Jump in", game.tip.text)
        game = self.in_the_pool((100, "crawl"))
        self.assertEqual("[up] Swim past", game.tip.text)
        game.passes_done = 4                                        # he knows that one now
        wait(game, 0.6)
        self.assertEqual("", game.tip.text)
        wait(game, 2.5)                                             # but he's stuck behind somebody
        self.assertEqual("[up] Swim past", game.tip.text)
        game = self.in_the_pool()
        until(game, lambda: game.to_wall() < 60, 10)
        self.assertEqual("[space] Turn", game.tip.text)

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
        for turned, n, twists in ((540, 5, 0), (540, 6, 0), (900, 7, 1), (0, 0, 0), (900, 10, 0)):
            game = self.dive(turned, n, twists)
            self.assertEqual((10, 0, 0, False), (game.entry[0], game.clean, game.rights, game.right))
            self.assertLessEqual(max(game.notes), 2)
            self.assertLess(game.score, 20)
        game = self.dive(900, 5)
        self.assertEqual((1, 1, [10] * 5), (game.clean, game.rights, game.notes))

    def test_almost_the_dive_on_the_sign_gets_a_few_points(self):
        for turned, n, twists in ((720, 5, 0), (1080, 5, 0), (900, 6, 0), (180, 4, 0)):
            game, whole = self.dive(turned, n, twists), __import__("tower").DIVES[n]
            self.assertEqual((0, False, True), (game.rights, game.right, game.almost))
            best = self.dive(180 * (whole[2] or 1), n, whole[3]).score
            self.assertTrue(0 < game.score < best / 2, (game.score, best))

    def test_the_first_flip_waits_until_he_has_done_it(self):
        game = begin(2)
        until(game, lambda: game.ready, 5)
        self.assertEqual("[space] Hold", game.tip.text)
        tap(game)
        wait(game, 2)
        self.assertEqual((True, 0, "[space] Hold"), (game.falling, game.halves, game.tip.text))
        for step in range(300):
            if not (game.tip.text == "[space] Let go" and game.tip.now):
                minigame._step(game, {"h": ("space",), "m": (0, 0), "p": None, "e": [["press", "space"]] if step == 0 else [], "n": 3})
        wait(game, 0.6, h=("space",))                                # he's slow, and it's still right
        wait(game, 0.3)
        self.assertEqual((1, False), (game.halves, game.tucked))

    def test_the_key_hangs_under_the_small_sign_and_not_on_it(self):
        for n in range(5, 11):
            game = begin(2)
            until(game, lambda: game.ready, 5)
            game.n, game.falling, game.ready, game.halves = n, True, False, __import__("tower").DIVES[n][2]
            game.t, game.touch = 0, 2
            for up in range(200, 1700, 50):
                game.up = up
                game.tells()
                game.helps()
                self.assertTrue(game.asked.text)
                self.assertGreaterEqual(game.tip.y - 30, game.asked.y)
                self.assertGreater(game.asked.x - 22, game.thor.x + 40)

    def test_after_a_lost_round_the_hands_have_more_time(self):
        game = begin(2)
        game.hands, game.lag = 0.14, 0
        before, game.lost_rounds = game.neat(), 2
        self.assertGreater(game.neat(), before)

    def test_his_hands_decide_how_much_it_splashes(self):
        points = [self.dive(900, 5, 0, early).score for early in (0, 0.1, 0.15, 0.25, 0.5)]
        self.assertEqual(sorted(points, reverse=True), points)
        self.assertGreater(points[0], self.dive(900, 5, 0, None).score * 1.8)       # and whoever doesn't press gets a four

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
            self.assertEqual(10 if presses else 4, game.entry[0])        # and whoever does what it says gets all tens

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

    def test_after_the_flips_every_press_is_a_twist_and_never_one_too_many(self):
        for n, presses, twists in ((4, 1, 1), (6, 3, 1), (8, 3, 2), (1, 2, 0)):
            game = begin(2)
            until(game, lambda: game.ready, 5)
            game.n, game.floor = n, n // 2
            game.stand(n // 2)
            tap(game)
            for step in range(300):
                if game.halves < (__import__("tower").DIVES[n][2] or 1):
                    wait(game, 1 / 60, h=("space",))
            wait(game, 0.3)
            halves = game.halves
            for press in range(presses):
                tap(game)
                wait(game, 0.25, h=("space",) if n > 1 else ())      # he holds it too long, and it's a twist anyway
                wait(game, 0.1)
            self.assertEqual(twists, game.twists)
            if n > 1:
                self.assertEqual((halves, presses - twists), (game.halves, game.hasty))

    def test_whoever_keeps_pressing_before_the_ring_gets_low_cards(self):
        game = begin(2)
        game.hands = 0
        game.hasty = 2
        self.assertEqual(10, game.neat())
        game.hasty = 3
        self.assertEqual(4, game.neat())

    # ---- senior night

    def test_the_board_waits_for_the_first_tap_and_says_which_key(self):
        game = begin(4)
        until(game, lambda: game.now and game.now.stops, 20)
        wait(game, 2)
        self.assertTrue(game.now.stops)
        self.assertEqual("[space] Tap", game.tip.text)
        tap(game)
        self.assertEqual(1, game.now.level)
        until(game, lambda: game.now.stops, 5)
        tap(game)
        until(game, lambda: game.now.stops, 5)
        self.assertEqual("[space] Hold", game.tip.text)
        self.assertEqual("Now hold Space to jump", game.what_now())
        minigame._step(game, {"h": ("space",), "m": (0, 0), "p": None, "e": [["press", "space"]], "n": 1})
        wait(game, 3, h=("space",))
        self.assertEqual(1, game.turn)
        self.assertGreater(game.score, 4)

    def test_too_early_costs_the_first_one_nothing(self):
        game = begin(4)
        until(game, lambda: game.now and game.now.state == "bounces", 20)
        game.now.beat = game.time + 0.5
        tap(game)
        self.assertEqual("Too early", game.word.text)
        self.assertFalse(game.now.used)

    def test_in_the_air_it_shows_where_they_are_still_dry(self):
        seniors = __import__("seniors")
        game = begin(4)
        until(game, lambda: game.now and game.now.state == "bounces", 20)
        game.now.out_of_time = True
        s = game.now = seniors.Senior(1, seniors.SENIORS[1])
        s.state, s.level, s.x, s.up, s.began, s.beat = "bounces", 4, 230, 30, game.time, game.time + 1
        game.leaves(s)
        wait(game, 0.1, h=("space",))
        self.assertEqual("[space] Let go", game.tip.text)
        wait(game, 0.1)
        self.assertEqual("[right] Fly", game.tip.text)
        until(game, lambda: s.up < 0, 5)
        self.assertEqual("[space] Hold", game.tip.text)

    def test_the_big_splash_counts_for_everybody(self):
        seniors = __import__("seniors")
        game = begin(4)
        game.last, s = True, seniors.Senior(7, seniors.SENIORS[7])
        s.with_him = []
        game.the_big_one(s)
        wait(game, 1.5)
        self.assertEqual(len(game.fans), game.score)

    # ---- the pictures

    def test_everything_it_shows_is_in_paint_txt(self):
        with open(os.path.join(ISLE, "paint.txt"), encoding="utf-8") as f:
            things = f.read().split("\nTHINGS\n")[1].split("\nHOST\n")[0]
        told = {line.split(":")[0] for line in things.split("\n") if ":" in line}
        there = {name[:-4] for name in os.listdir(os.path.join(ISLE, "art")) if name.endswith(".png")} - {"stage"}
        self.assertEqual(there, told)


if __name__ == "__main__":
    unittest.main()
