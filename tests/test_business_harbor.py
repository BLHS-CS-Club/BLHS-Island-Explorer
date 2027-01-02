"""Business, year 3: what the harbor looks like while the game goes on, and how it ends."""
import os
import random
import runpy
import unittest

from tests import pump
from tests.test_business_nights import night, step, until
from tools import lazy, people


class Harbor(unittest.TestCase):
    def ending(self):
        """A whole round up to the moment the boats go home."""
        pump.load("business")
        random.seed(3)
        game = __import__("boats").Boats(3)
        plays = runpy.run_path(os.path.join(lazy.PLAYS, "business.py"))["plays"]
        lazy.play(game, people.PEOPLE["normal"](1, plays), 95)
        self.assertFalse(game.last)
        self.assertTrue(until(game, lambda: game.last, 40))
        return game

    def test_the_water_shows_a_boat_only_while_its_there(self):
        game = self.ending()
        self.assertEqual(2, len([boat for boat in game.boats if boat.mirror]))
        self.assertTrue(until(game, lambda: game.final == 1, 14))
        for boat in game.boats:
            if boat.mirror:
                self.assertEqual(boat.x, boat.mirror.x)
                self.assertFalse(-60 < boat.mirror.x < 700, boat.mirror.x)

    def test_every_rocket_goes_off_in_the_sky(self):
        game, seen = self.ending(), []
        rocket = game.rocket

        def looks(x, y, color):
            seen.append((x, y))
            return rocket(x, y, color)

        game.rocket = looks
        self.assertTrue(until(game, lambda: game.over, 40))
        self.assertGreater(len(seen), 9)
        for x, y in seen:
            # right of the houses there's only sky down to 76, and over the town they're behind the roofs
            self.assertLessEqual(y, 30 if x > 420 else 10, (x, y))
        town = next(a for a in game._all if a.picture == "harbor_town")
        self.assertGreater(town.y, 3)

    def test_everybody_stands_on_the_ferry_and_not_on_the_water(self):
        game = self.ending()
        self.assertTrue(until(game, lambda: game.over, 40))
        for who in game.crew + [game.thor]:
            self.assertLess(abs(who.x - game.ship.x), 200)
            self.assertGreater(who.z, 28)

    def test_whoever_falls_in_drinks_a_cocoa(self):
        """The first two are free, and after that somebody has to pay for it."""
        for free, costs in ((2, 0), (0, 4)):
            with self.subTest(free=free):
                game = night(3)
                self.assertEqual(2, game.free)
                until(game, lambda: game.boats[0].guests and game.boats[0].guests.there)
                step(game, 0.3, h=("space",))
                self.assertTrue(until(game, lambda: game.score > 5 and (game.crew[0].waits or game.tower), 12))
                if not game.tower:
                    game.thor.x = game.crew[0].x
                self.assertTrue(until(game, lambda: game.tower, 5))
                had, game.free, game.thor.x = game.score, free, 250      # there's only water behind him
                step(game, 0.6, h=("space",))
                self.assertTrue(until(game, lambda: game.crew[0].holds == "cocoa", 8))
                self.assertEqual(had - costs, game.score)
                self.assertTrue(until(game, lambda: game.crew[0].waits, 5))
                self.assertIsNone(game.crew[0].holds)

    def test_there_is_a_line_at_two_boats_or_at_three(self):
        """Otherwise nobody has to look where they are."""
        game, most, seen = night(3), 0, set()
        game.served = 1
        for i in (1, 2, 3):
            game.opens(i)
        for i in range(240):
            step(game, 0.25)
            lines = [n for n, boat in enumerate(game.boats) if boat.guests]
            most = max(most, len(lines))
            seen |= set(lines)
        self.assertLessEqual(most, 3)
        self.assertEqual({0, 1, 2, 3}, seen)

    def test_whoever_lands_where_nobody_waits_drinks_a_cocoa_too(self):
        for deca, free, left in ((False, 0, 16), (False, 2, 20), (True, 0, 20)):
            game = night(3)
            game.guests, game.lesson, game.served, game.free = [], False, 1, free      # the first two throws are long over
            for i in (1, 2, 3):
                game.opens(i)
            who, boat = game.hires(1), game.boats[3]
            step(game, 2)
            who.waits, game.score = False, 20
            if deca:
                game.judge = type("Judge", (), {"visits": boat, "looks": False})()
            game.run(game.flies(who, boat, boat.x, boat.y))
            step(game, 0.1)
            self.assertTrue(until(game, lambda: who.waits, 9))
            self.assertEqual(left, game.score)

    def test_there_are_always_people_in_a_boat(self):
        game = night(3)
        game.guests = game.guests[:1]
        step(game, 4)
        self.assertIsNone(game.boats[0].guests)


if __name__ == "__main__":
    unittest.main()

    def test_the_night_starts_when_he_throws_once_and_stands_still(self):
        game = night(3)
        until(game, lambda: game.boats[0].guests and game.boats[0].guests.there)
        self.assertIsNone(game.clock)
        step(game, 0.3, h=("space",))
        self.assertTrue(until(game, lambda: game.clock is not None, 15))
        self.assertTrue(until(game, lambda: game.over, 200))

    def test_a_tip_only_for_somebody_who_sold_something(self):
        game = night(3)
        who = game.crew[0]
        for sold, tip in ((False, 0), (True, 2)):
            game.tower.remove(who)
            who.x, who.y, who.z, who.sold = game.thor.x + 20, 268, 0, sold
            game.is_ready(who)
            had = game.score
            self.assertTrue(until(game, lambda: game.tower, 3))
            self.assertEqual(had + tip, game.score)
