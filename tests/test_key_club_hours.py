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
        self.assertTrue(100 < game.time < 150, game.time)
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
        while minigame.math.cos(job.phase) > -.6 or job.phase - job.pushed < 2.7:
            steps(game, 1 / 60)
        steps(game, 1 / 60, (), [["press", "space"]])
        self.assertEqual(0, job.good)

    def test_the_dog_only_stops_when_he_holds_on(self):
        game = pump.begin(new())
        job = until(game, "Dog")
        while job.phase != "pull":
            steps(game, 1 / 60)
        steps(game, .78, ("left",))
        steps(game, .1)
        self.assertEqual(1, job.got)
        while job.phase != "pull":
            steps(game, 1 / 60)
        steps(game, .9)
        self.assertEqual((2, 1), (job.nr, job.got))

    def test_pushing_a_bit_late_is_half_a_push_and_says_so(self):
        game = pump.begin(new())
        job = until(game, "Push")
        while not (not job.forward() and minigame.math.sin(job.phase) > 0):
            steps(game, 1 / 60)
        steps(game, 1 / 60, (), [["press", "space"]])
        self.assertEqual(.5, job.good)

    def test_every_job_shows_its_key_where_he_is(self):
        """And not at the edge of the picture. In December the three keys hang over the kids."""
        game = pump.begin(new())
        seen = {}
        while not game.over and game.time < 200:
            steps(game, 1 / 30)
            name = type(game.job).__name__
            if game.key.alpha == 1 and game.job:
                seen.setdefault(name, game.key.text)
                self.assertTrue(20 < game.key.x < 620 and 70 < game.key.y < 295, name)
        for name, key in (("Bus", "[left] Scrub"), ("Dog", "[left] Pull"), ("Push", "[space] Push"), ("Jump", "[space] Jump"), ("Mud", "[space] Push"), ("Bunch", "[space] Jump"), ("Fly", "[space] Hold"), ("Pickup", "[space] Jump"), ("Stage", "[space] High five")):
            self.assertEqual(key, seen.get(name), name)
        for name in ("Shine", "Chase", "Whale", "Sled", "Spout"):
            self.assertIn(name, seen)

    def test_the_flashlight_points_to_where_the_light_is(self):
        game = pump.begin(new())
        for name in ("Shine", "Waltz"):
            job = until(game, name, 120)
            for key, way in (("right", 1), ("left", -1)):
                steps(game, .9, (key,))
                self.assertAlmostEqual(job.hand.x, job.spot.x, delta=12)
                self.assertEqual(way > 0, job.spot.x > job.thor.x)
                self.assertEqual(way < 0, job.thor.flip)
                self.assertTrue(0 < job.beam.x < 640)

    def test_too_early_never_lies_under_the_key(self):
        game = pump.begin(new())
        job, signs = until(game, "Jump", 90), 0
        while game.job is job:
            steps(game, 1 / 60, (), [["press", "space"]] if .25 < job.t < .5 and job.pressed is None else [])
            for one in [one for one in game._all if isinstance(one, minigame.Words) and one.text == "Too early"]:
                signs += 1
                self.assertTrue(one.x - job.x0 - 50 > game.key.x + 50 or one.y - 30 > game.key.y, (one.x - job.x0, game.key.x))
        self.assertGreater(signs, 10)

    def test_two_hours_in_december_are_all_the_kids(self):
        """After a lost round he can miss one."""
        for lost, hours in ((0, 1), (1, 2)):
            game = new()
            game.lost_rounds = lost
            pump.begin(game)
            game.lost_rounds = lost
            job = until(game, "Fives", 90)
            job.got = 7
            self.assertEqual(hours, job.hours())
            job.got = 8
            self.assertEqual(2, job.hours())

    def test_the_last_clock_of_a_ride_is_in_a_hurry(self):
        """But not when he lost a round."""
        for lost, faster in ((0, 1.6), (1, 1)):
            first = 0
            game = new()
            game.lost_rounds = lost
            pump.begin(game)
            game.lost_rounds = lost
            job = until(game, "Sled", 200)
            while job.sent < len(job.places):
                steps(game, 1 / 60)
                first = job.clocks[0].vx1 if job.sent == 1 and job.clocks else first
            self.assertAlmostEqual(faster, job.clocks[-1].vx1 / first)

    def test_he_reads_why_a_month_gave_him_nothing(self):
        game = pump.begin(new())
        until(game, "Dog")
        said = set()
        while type(game.job).__name__ != "Shine":
            steps(game, 1 / 30)
            said |= {one.text for one in game._all if isinstance(one, minigame.Words)}
        self.assertIn("0 hours", said)
        self.assertIn("You held him 0 of 3 times", said)

    def test_it_is_slower_after_a_lost_round(self):
        first, second = new(), new()
        second.lost_rounds = 2
        pump.begin(first)
        a = until(first, "Push")
        a = a.beat, a.seconds
        pump.begin(second)
        second.lost_rounds = 2
        b = until(second, "Push", 90)
        self.assertGreater(b.beat, a[0])
        self.assertGreater(b.seconds, a[1])


if __name__ == "__main__":
    unittest.main()
