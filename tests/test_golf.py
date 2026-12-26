"""Golf: every hole can be played, the cart plays fair, the green tips to where he stands, and there's always one club that gets past the tree."""
import math
import os
import random
import unittest

import minigame
from tests import pump


def begin(year, alone=False):
    """The game of a year. alone is one where nothing happens by itself."""
    random.seed(3)
    pump.load("golf", next(r for r in pump.ROOTS if os.path.isdir(os.path.join(r, "golf"))))
    game = __import__("island").match(year)
    if alone:
        game.play = lambda: iter((999,))
    pump.begin(game)
    return game


def wait(game, seconds, **hands):
    """Lets some time go by, with the keys and the mouse the way hands says."""
    for step in range(round(seconds * 60)):
        minigame._step(game, dict({"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}, **hands))


def until(game, test, seconds=6, **hands):
    for step in range(round(seconds * 60)):
        if test():
            return True
        wait(game, 1 / 60, **hands)
    return bool(test())


class Golf(unittest.TestCase):
    def test_nothing_goes_wrong_before_somebody_does_something(self):
        for year in (1, 2, 3, 4):
            game = begin(year)
            wait(game, 40)
            self.assertFalse(game.over, year)
            self.assertIsNone(game.clock, year)
            self.assertEqual(0, game.score, year)


class TheNineHoles(unittest.TestCase):
    """Year 1. How a ball flies is in flight.py, and nine.py is the match around it."""

    def at(self, n):
        """The game with hole n in front of him."""
        game = begin(1, alone=True)
        if n > 2:
            game.build((n - 1) // 2)
        game.tee_up(n)
        until(game, lambda: game.state == "aim")
        return game

    def hits(self, game, *how):
        """He hits it like that, or the way that would work, and it lies still again."""
        game.early = how or game.good_hit()
        until(game, lambda: game.state == "fly")
        return until(game, lambda: game.state == "aim" or game.finished, 14)

    def test_there_are_nine_and_all_of_them_start_and_end_on_something(self):
        nine = __import__("nine")
        self.assertEqual(list(range(1, 10)), sorted(nine.HOLES))
        for n, hole in nine.HOLES.items():
            for x in (hole["tee"], hole["cup"]):
                on = any(a <= x <= b for a, b, high in nine.GROUND[hole["place"]])
                self.assertTrue(on or "mouth" in hole or "falls" in hole, (n, x))

    def test_every_hole_can_be_done(self):
        for n in range(1, 9):
            game = self.at(n)
            while not game.finished:
                self.assertTrue(self.hits(game), n)
            self.assertLess(game.count, 5, n)

    def test_a_press_in_the_air_drops_the_ball_right_there(self):
        flight, nine = __import__("flight"), __import__("nine")
        hole = dict(nine.HOLES[1], cup=446, ground=nine.GROUND["bay"])
        for press in (False, True):
            ball, happened = flight.Flight(hole, 90, 214, 450, -380, 0), []
            for step in range(400):
                if press and ball.x > 435:
                    ball.drop()
                    press = None
                happened.append(ball.step(1 / 60))
                if "in" in happened or "wet" in happened or "rest" in happened:
                    break
            self.assertEqual(press is None, "in" in happened, happened)

    def test_they_move_the_start_of_hole_2_back(self):
        nine = __import__("nine")
        self.assertGreater(self.at(2).hole["tee"], nine.HOLES[2]["tee"] + 50)

    def test_a_ball_wakes_the_sheep_and_it_gets_off_the_hole(self):
        game = self.at(3)
        lies = game.sheep.x
        self.hits(game)
        wait(game, 2)
        self.assertGreater(abs(game.sheep.x - lies), 30)

    def test_water_costs_one_more(self):
        game = self.at(1)
        self.hits(game, 45, 0.2)
        self.assertEqual(2, game.hits())
        self.assertEqual("aim", game.state)

    def test_after_four_hits_he_picks_it_up_and_that_counts_as_five(self):
        game = self.at(1)
        for n in range(4):
            self.assertFalse(game.finished)
            self.hits(game, 80, 0.05)
        self.assertTrue(until(game, lambda: game.finished, 5))
        self.assertEqual(5, game.count)

    def test_whoever_does_nothing_gets_to_the_end_and_wins_nothing(self):
        game = begin(1)
        self.assertTrue(until(game, lambda: game.over, 260))
        self.assertGreater(sum(game.card), 25)
        self.assertEqual(9, len(game.card))


class TheNames(unittest.TestCase):
    def test_nothing_of_mine_has_a_name_the_game_uses_for_something_else(self):
        # moves, sign and on mean something in the browser, and there it breaks without a word
        for year in (1, 2, 3, 4):
            game = begin(year)
            for name in ("moves", "gone", "waits", "colors"):
                self.assertFalse(callable(getattr(game, name, None)) and name in vars(type(game)), (year, name))
            for one in list(getattr(game, "lamps", [])):
                self.assertIsNone(one.on)


if __name__ == "__main__":
    unittest.main()
