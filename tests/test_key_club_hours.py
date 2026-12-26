"""Year 4 of Key Club: twelve months, fifteen small jobs, and a cord that's as long as his hours."""
import os
import random
import runpy
import sys
import unittest

import minigame
from tests import pump
from tools import lazy, people


def new():
    pump.load("key-club")
    random.seed(4)
    return sys.modules["hours"].Hours(4) if "hours" in sys.modules else __import__("hours").Hours(4)


def steps(game, seconds, held=(), events=()):
    """Goes on for that long with these keys down."""
    for i in range(int(seconds * 60)):
        across, down = ("right" in held) - ("left" in held), ("down" in held) - ("up" in held)
        minigame._step(game, {"h": held, "m": (across, down), "p": None, "e": list(events) if i == 0 else [], "n": 1})


def until(game, name, most=60):
    """Goes on until he's at that job."""
    for i in range(most * 60):
        if type(game.job).__name__ == name:
            return game.job
        steps(game, 1 / 60)
    raise AssertionError("he never got to " + name)


class TheYear(unittest.TestCase):
    def test_the_first_job_waits_for_him(self):
        game = pump.begin(new())
        job = until(game, "Bus")
        steps(game, 3)
        self.assertEqual(0, job.time)
        steps(game, 1, ("left",))
        self.assertGreater(job.time, 0)

    def test_whoever_does_nothing_has_no_hours(self):
        game = new()
        score, stars = lazy.play(game, lazy.Nothing(0))
        self.assertLess(score, 3)
        self.assertEqual(0, stars)

    def test_a_good_player_does_every_job(self):
        """And at the end the cord around his neck is as long as his hours."""
        plays = runpy.run_path(os.path.join(lazy.PLAYS, "key-club.py"))["plays"]
        game = new()
        score, stars = lazy.play(game, people.PEOPLE["good"](1, plays))
        self.assertGreaterEqual(score, 30)
        self.assertGreaterEqual(stars, 2)
        self.assertTrue(85 < game.time < 125, game.time)
        self.assertAlmostEqual(4 + game.score * 2.1, game.live[-1].long, 3)

    def test_only_one_place_is_there_at_a_time(self):
        game = pump.begin(new())
        for name in ("Bus", "Dog", "Shine", "Fives"):
            until(game, name)
            steps(game, 1)
            self.assertEqual(1, len(game.live))
            self.assertLess(len(game._all), 75, name)
        self.assertEqual(0, game.darkness)

    def test_pushing_at_the_wrong_time_rolls_the_truck_back(self):
        game = pump.begin(new())
        job = until(game, "Push")
        while not (job.forward() and job.phase > 0):
            steps(game, 1 / 60)
        steps(game, 1 / 60, (), [["press", "space"]])
        self.assertEqual(1, job.good)
        while job.forward() or job.phase - job.pushed < 2.7:
            steps(game, 1 / 60)
        steps(game, 1 / 60, (), [["press", "space"]])
        self.assertEqual(0, job.good)

    def test_the_dog_only_stops_when_he_holds_on(self):
        game = pump.begin(new())
        job = until(game, "Dog")
        while job.phase != "pull":
            steps(game, 1 / 60)
        steps(game, .8, ("left",))
        steps(game, .1)
        self.assertEqual(1, job.got)
        while job.phase != "pull":
            steps(game, 1 / 60)
        steps(game, .9)
        self.assertEqual((2, 1), (job.nr, job.got))


if __name__ == "__main__":
    unittest.main()
