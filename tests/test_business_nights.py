"""Business, years 3 and 4: the boats in the harbor and the store out of gold lines."""
import os
import random
import runpy
import unittest

import minigame
from tests import pump
from tools import lazy, people

GAMES = {3: ("boats", "Boats"), 4: ("lot", "Lot")}


def night(year, seed=1):
    pump.load("business")
    random.seed(seed)
    name, game = GAMES[year]
    return pump.begin(getattr(__import__(name), game)(year))


def step(game, seconds=1 / 60, **keys):
    for i in range(max(1, round(seconds * 60))):
        minigame._step(game, dict({"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}, **keys))


def until(game, test, most=30):
    """Lets the game go on until that's true, and says if it ever was."""
    for i in range(int(most * 60)):
        if test():
            return True
        step(game)
    return test()


def plays(year, who, n):
    pump.load("business")
    random.seed(n)
    name, game = GAMES[year]
    game = getattr(__import__(name), game)(year)
    lazy.play(game, people.PEOPLE[who](n, runpy.run_path(os.path.join(lazy.PLAYS, "business.py"))["plays"]))
    return game


class Boats(unittest.TestCase):
    def test_the_first_throw_always_lands(self):
        """However short or long somebody holds Space the first time, he comes down on the boat."""
        for seconds in (0.1, 0.4, 3):
            game = night(3)
            until(game, lambda: game.boats[0].guests and game.boats[0].guests.there)
            step(game, seconds, h=("space",))
            self.assertTrue(until(game, lambda: game.score > 0, 5), seconds)
            self.assertEqual(game.fell, 0)

    def test_no_clock_before_he_has_sold_something(self):
        game = night(3)
        step(game, 8)
        self.assertIsNone(game.clock)
        self.assertEqual(game.score, 0)

    def test_too_short_is_a_splash_and_he_comes_back(self):
        game = night(3)
        until(game, lambda: game.boats[0].guests and game.boats[0].guests.there)
        step(game, 0.4, h=("space",))
        self.assertTrue(until(game, lambda: game.crew[0].waits, 12))
        game.thor.x = game.crew[0].x                   # he came down next to the boat and wants to be picked up
        self.assertTrue(until(game, lambda: game.tower and game.clock, 5))
        step(game, 0.05, h=("space",))                 # a tap throws nobody
        step(game, 0.5)
        self.assertEqual((1, 1, 0), (len(game.tower), game.thrown, game.fell))
        game.thor.x = 250                              # and here's only water
        step(game, 0.6, h=("space",))
        step(game, 0.1)
        self.assertEqual(game.fell, 1)
        self.assertTrue(until(game, lambda: game.crew[0].waits, 8))

    def test_somebody_who_waits_jumps_on_when_he_runs_by(self):
        game = night(3)
        until(game, lambda: game.boats[0].guests and game.boats[0].guests.there)
        step(game, 0.4, h=("space",))
        step(game, 0.1)
        game.thor.x = 500
        self.assertTrue(until(game, lambda: game.crew[0].waits, 9))
        step(game, 1)
        self.assertFalse(game.tower)
        game.thor.x = game.crew[0].x
        self.assertTrue(until(game, lambda: game.tower, 2))

    def test_the_certificate_needs_somebody_on_every_boat(self):
        for busy, most in ((True, 3), (False, 0)):
            game = night(3)
            game.opens(1)
            game.run(game.inspection())
            for i in range(20 * 60):
                step(game)
                if game.judge and game.judge.visits and game.judge.visits.checks:
                    game.judge.visits.crew[:] = [game.crew[0]] if busy else []
            self.assertEqual(game.checked, most)

    def test_all_of_them_are_on_the_ferry_in_the_end(self):
        game = plays(3, "normal", 1)
        self.assertTrue(game.over)
        self.assertEqual(len(game.crew), 4)
        for who in game.crew:
            self.assertLess(abs(who.x - game.ship.x), 190)


class Lot(unittest.TestCase):
    def test_ten_coins_are_a_hoodie(self):
        game = night(4)
        game.stands(game.parts["front"])
        for i in range(25):
            game.sews(None, 1)
        self.assertEqual(game.stock, 2)

    def test_the_money_goes_on_the_street_until_he_steers(self):
        game = night(4)
        step(game, 30)
        self.assertEqual((game.score, game.clock), (0, None))
        self.assertEqual(game.parts["front"].paid, 0)

    def test_no_rent_costs_a_part(self):
        game = night(4)
        for name in ("front", "awning", "sign"):
            game.stands(game.parts[name])
        self.assertEqual(game.score, 3)
        game.run(game.rent(40))
        game.ring.x = 600
        until(game, lambda: not game.renter and game.time > 3, 20)
        self.assertFalse(game.parts["sign"].done)
        self.assertTrue(game.parts["front"].done)

    def test_he_only_copies_what_he_can_see(self):
        game = night(4)
        self.assertNotIn("beams", [name for name in game.his])
        game.run(game.next_door())
        step(game, 3)
        self.assertNotIn("beams", [name for name in game.his])
        self.assertIn("awning", [name for name in game.his])


class Both(unittest.TestCase):
    def test_every_round_ends_in_about_two_minutes(self):
        for year in (3, 4):
            for n, who in enumerate(people.PEOPLE):
                game = plays(year, who, n + 1)
                self.assertTrue(game.over, (year, who))
                self.assertLess(game.time, 135, (year, who))
                self.assertGreater(game.time, 90, (year, who))


if __name__ == "__main__":
    unittest.main()
