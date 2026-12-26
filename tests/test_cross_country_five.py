"""Year 3 of cross country: five of them count, the lower number wins, and nobody finds the trail in the dark."""
import random
import runpy
import sys
import unittest

from tests import pump
from tools import lazy, people


def begin(seed=1):
    pump.load("cross-country")
    random.seed(seed)
    game = sys.modules["five"].Five(3)
    pump.begin(game)
    return game


def wait(game, seconds, at_once=1, held=(), events=()):
    for i in range(int(seconds * 60 / at_once)):
        across, down = ("right" in held) - ("left" in held), ("down" in held) - ("up" in held)
        pump.minigame._step(game, {"h": list(held), "m": (across, down), "p": None, "e": list(events) if i == 0 else [], "n": at_once})


def place(game, x, ledge):
    """Puts Thor somewhere."""
    game.ledge, game.leap, game.vx = ledge, None, 0
    game.thor.x, game.thor.y, game.thor.z = x, sys.modules["five"].FEET[ledge] + 8, 0


class TheCount(unittest.TestCase):
    def test_seven_against_seven_and_nobody_twice(self):
        game = begin()
        self.assertEqual((len(game.ours), len(game.rivals)), (7, 7))
        self.assertEqual(len({one.who for one in game.ours + game.rivals}), 14)

    def test_only_the_first_five_count(self):
        game = begin()
        mine = game.ours
        game.came = [mine[0], mine[1], mine[2], mine[3], mine[4], mine[5]] + game.rivals[:2]
        self.assertEqual(game.places(0), [1, 2, 3, 4, 5])

    def test_the_lower_number_wins_and_a_tie_goes_to_the_sixth_runner(self):
        for order in ("ototottoototot", "oottottooottot", "ttoototoototot", "otototottootot"):
            game = begin()
            ours, theirs = list(game.ours), list(game.rivals)
            game.came = [ours.pop(0) if who == "o" else theirs.pop(0) for who in order]
            a, b = sum(game.places(0)), sum(game.places(1))
            game.going = False
            game.run(game.count())
            wait(game, 4)
            sixth = [who for i, who in enumerate(order) if order[:i + 1].count(who) == 6 and order[i] == who][0]
            self.assertEqual(bool(game.wins), a < b or a == b and sixth == "o", (order, a, b))

    def test_the_trail_goes_up_three_ledges(self):
        game = begin()
        five = sys.modules["five"]
        one, seen = game.rivals[0], []
        for far in range(0, five.GOAL, 10):
            one.far = far
            one.put()
            if 0 < one.x < 640:
                seen.append(one.ledge)
        self.assertEqual(seen, sorted(seen))
        self.assertEqual(set(seen), {0, 1, 2})


class HighFives(unittest.TestCase):
    def test_somebody_tired_gets_fast_and_only_while_he_moves(self):
        game = begin()
        wait(game, 0.2)
        one = game.ours[3]
        one.far, one.breath, one.fast, one.slapped = 400, 0, 0, -9
        one.put()
        place(game, one.x, 0)
        wait(game, 0.1)
        self.assertLessEqual(one.fast, 0)              # standing next to somebody isn't a high five
        place(game, one.x - 60, 0)
        wait(game, 0.4, held=("right",))
        self.assertGreater(one.fast, 1)
        self.assertEqual(one.breath > 0.8, True)
        before = one.far
        wait(game, 1)
        self.assertGreater(one.far - before, 130)

    def test_more_in_a_row_last_longer(self):
        game = begin()
        wait(game, 0.2)
        a, b = game.ours[1], game.ours[2]
        game.leap = None
        game.slap(a)
        game.slap(b)
        self.assertGreater(b.fast, a.fast)

    def test_without_him_they_get_slow_and_lose(self):
        game = begin()
        wait(game, 12, 2)
        self.assertGreater(len([one for one in game.ours if one.breath == 0]), 3)
        self.assertEqual(game.stars, 0)


class TheCow(unittest.TestCase):
    def cow(self):
        game = begin()
        game.heat, game.going = 1, True
        five = sys.modules["five"]
        game.bell = five.Actor("five_bell", 0, 0)
        game.cow = five.Actor("five_cow", 300, five.FEET[1] + 3, ledge=1, leap=None, walked=0, goes=0, stays=3, to=None, rings=False)
        return game, five

    def test_nobody_gets_past_her_without_a_high_five(self):
        game, five = self.cow()
        hers, mine = game.rivals[0], game.ours[0]
        hers.far = mine.far = five.ROUND + 30 + 200
        mine.fast = 3
        wait(game, 2)
        self.assertLess(hers.x, 260)
        self.assertGreater(mine.x, 340)                # and with one she jumps right over her

    def test_she_comes_to_where_it_rings(self):
        game, five = self.cow()
        game.cow.stays = 0
        place(game, 500, 2)
        game.press("space")
        wait(game, 3)
        self.assertEqual(game.cow.ledge, 2)
        self.assertLess(abs(game.cow.x - 500), 20)


class InTheDark(unittest.TestCase):
    def dark(self):
        game = begin()
        game.wins = 0
        game.heat, game.going = 2, False
        game.ours, game.rivals, game.things, game.flies = [], [], [], []
        game.run(game.last_race())
        wait(game, 6)
        self.assertTrue(game.going)
        return game, sys.modules["five"]

    def test_he_only_runs_when_the_next_lantern_is_on(self):
        game, five = self.dark()
        for lamp in game.lamps:
            game.switch(lamp, False)
        boy = game.boy
        boy.far, boy.breath, boy.fast = 100, 1, 0
        wait(game, 0.5)
        slow = boy.far - 100
        game.switch(next(lamp for lamp in game.lamps if lamp.far > boy.far + 40), True)
        boy.far, boy.breath = 100, 1
        wait(game, 0.5)
        self.assertGreater(boy.far - 100, slow * 2)

    def test_the_wind_puts_them_out_and_thor_lights_them(self):
        game, five = self.dark()
        for lamp in game.lamps:
            game.switch(lamp, True)
        game.run(game.blow())
        wait(game, 1)
        self.assertFalse(any(lamp.burns for lamp in game.lamps))
        place(game, 20, 1)
        wait(game, 0.5, held=("right",))
        self.assertTrue([lamp for lamp in game.lamps if lamp.ledge == 1][0].burns)


class Rounds(unittest.TestCase):
    def test_who_does_nothing_gets_nothing_and_who_plays_wins_something(self):
        how = runpy.run_path("tests/plays/cross-country.py")["plays"]
        for who, least, most in (("nothing", 0, 0), ("good", 2, 3)):
            pump.load("cross-country")
            random.seed(1007)
            game = sys.modules["five"].Five(3)
            player = people.PEOPLE[who](1, how) if who in people.PEOPLE else lazy.PLAYERS[who](1)
            lazy.play(game, player, 300)
            self.assertTrue(least <= game.stars <= most, (who, game.stars))
            self.assertLess(game.time, 135)


if __name__ == "__main__":
    unittest.main()
