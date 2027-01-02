"""Key Club: how long a year takes, that nothing happens before somebody does something, and that everything in it gets painted.

Who gets how many stars is in tests/test_lazy.py, and python tools/lazy.py key-club prints it.
"""
import os
import random
import re
import runpy
import unittest

import minigame
from tests import pump
from tools import lazy, manifest, people

ISLE = next(os.path.join(r, "key-club") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "key-club")))


def night(year):
    pump.load("key-club")
    random.seed(year)
    return __import__("island").tonight(year)


class KeyClub(unittest.TestCase):
    def test_it_takes_as_long_as_it_should(self):
        """About 90 to 130 seconds, every year has its own length, and never more than 2:20."""
        plays = runpy.run_path(os.path.join(lazy.PLAYS, "key-club.py"))["plays"]
        for year, least, most in ((1, 80, 130), (2, 105, 140), (3, 95, 125), (4, 95, 135)):
            for n, who in enumerate(people.PEOPLE):
                with self.subTest(year=year, who=who):
                    game = night(year)
                    lazy.play(game, people.PEOPLE[who](n, plays))
                    self.assertTrue(game.over)
                    self.assertTrue(least <= game.time <= most, game.time)

    def test_the_clock_waits_until_somebody_does_something(self):
        for year in (2, 3):
            game = pump.begin(night(year))
            for step in range(40 * 60):
                minigame._step(game, {"h": (), "m": (0, 0), "p": (300, 100, False), "e": [], "n": 1})
            with self.subTest(year=year):
                self.assertFalse(game.over)
                self.assertIsNone(game.clock)
                self.assertEqual(0, game.score)
                self.assertEqual(0, getattr(game, "stop", 0))

    def test_what_he_does_behind_the_start_sign_gets_somewhere(self):
        for year in (1, 2, 3, 4):
            show, news = minigame._show(pump.begin(night(year)), 3)
            for step in range(14 * 60):
                minigame._step(show, {"n": 1})
            with self.subTest(year=year):
                self.assertGreater(show.score, 0)

    def test_everything_it_shows_is_there_or_in_paint_txt(self):
        with open(os.path.join(os.path.dirname(minigame.__file__), "pictures.json"), encoding="utf-8") as f:
            shared = f.read()
        with open(os.path.join(ISLE, "paint.txt"), encoding="utf-8") as f:
            there = set(manifest.things_in(f.read()))
        there |= {file.split(".")[0] for file in os.listdir(os.path.join(ISLE, "art"))}
        for file in ("street.py", "doors.py"):
            with open(os.path.join(ISLE, file), encoding="utf-8") as f:
                for names in re.findall(r'pictures\("[a-z_]+.png", \d+, \d+, "([a-z_ ]+)"', f.read()):     # a few that lie next to each other
                    there |= set(names.split())
        for file in os.listdir(ISLE):
            if file.endswith(".py"):
                with open(os.path.join(ISLE, file), encoding="utf-8") as f:
                    for name in re.findall(r'Actor\("([a-z_-]+)"', f.read()):
                        with self.subTest(file=file, name=name):
                            self.assertTrue(name in there or name == "thor" or '"%s"' % name in shared)


class Hill(unittest.TestCase):
    """Year 1: the doors, the purple doors, the bag that rips, the truck, and that everybody comes down again."""

    def begin(self):
        game = night(1)
        pump.begin(game)
        return game

    def wait(self, game, seconds, held=(), keys=()):
        for step in range(int(seconds * 60)):
            minigame._step(game, {"h": held, "m": (("right" in held) - ("left" in held), 0), "p": None, "e": [["press", k] for k in keys] if step == 0 else [], "n": 1})

    def stand(self, game, n, x):
        """Puts him on a porch."""
        row = game.rows[n]
        porch = [p for p in row.porches if p.a <= x <= p.b][0]
        game.px, game.ph, game.vx, game.vh, game.ground, game.flown = x, row.h, 0, 0, porch, False
        game.view, game.begun, game.dusk = row.h, game.time, row.h - 400

    def test_the_first_door_gives_him_cans_while_he_only_stands_there(self):
        game = self.begin()
        self.wait(game, 6)
        self.assertGreater(game.bag_has, 0)
        self.assertIsNone(game.begun)

    def test_a_door_with_a_light_on_opens_when_he_comes_by(self):
        game = self.begin()
        self.stand(game, 1, 200 - 10)
        door = game.rows[1].doors[0]
        self.assertEqual("lit", door.state)
        self.wait(game, 1.2, ["left"])
        self.assertEqual("open", door.state)
        self.assertTrue(door.somebody)

    def test_a_purple_door_has_a_kid_and_no_cans(self):
        game = self.begin()
        self.stand(game, 2, 300)
        had = game.bag_has
        self.wait(game, 1.5, ["right"])
        self.assertEqual(1, game.hugs)
        self.assertEqual(had, game.bag_has)

    def test_whoever_jumps_past_a_purple_door_has_no_kid_on_his_leg(self):
        game = self.begin()
        self.stand(game, 2, 280)
        self.wait(game, 0.02, ["right", "up"], ["up"])
        self.wait(game, 0.5, ["right", "up"])
        self.assertEqual("candy", game.rows[2].doors[1].state)
        self.assertEqual(0, game.hugs)

    def test_a_bag_with_too_much_in_it_rips(self):
        game = self.begin()
        self.stand(game, 5, 480)
        game.bag_has = game.full + 5
        for jump in range(4):
            self.assertEqual(0, game.ripped)
            self.wait(game, 1, (), ["up"])
        self.assertEqual(1, game.ripped)
        self.assertLess(game.bag_has, game.full + 5)

    def test_the_truck_takes_the_cans_and_throws_him_to_the_next_neighborhood(self):
        game = self.begin()
        self.stand(game, 4, 250)
        self.wait(game, 2)
        game.bag_has = 17
        game.px = game.truck.x + 52
        self.wait(game, 1.5, (), ["up"])
        self.assertEqual(17, game.loaded)
        self.assertEqual(0, game.bag_has)
        self.wait(game, 2.5)
        self.assertGreaterEqual(game.ground.row.n, 5)

    def test_every_can_is_a_point_as_soon_as_he_has_it(self):
        game = self.begin()
        self.wait(game, 6)
        self.assertEqual(game.bag_has, game.score)
        self.stand(game, 5, 480)
        game.bag_has = game.full + 5
        self.wait(game, 2)
        self.assertEqual(game.bag_has, game.score)
        for jump in range(4):
            self.wait(game, 1, (), ["up"])
        self.assertEqual(1, game.ripped)
        self.assertEqual(game.bag_has, game.score)

    def test_the_key_over_his_head_shows_the_way(self):
        game = self.begin()
        self.wait(game, 0.2)
        self.assertEqual("[right] Door", game.tip.text)
        self.stand(game, 1, 300)
        for door in game.rows[1].doors:
            door.state = "open"
        self.wait(game, 0.1)
        self.assertEqual("[up] Jump", game.tip.text)
        self.stand(game, 4, 250)
        for door in game.rows[4].doors:
            door.state = "open"
        self.wait(game, 2)
        game.px = game.truck.x + 52
        self.wait(game, 0.1)
        self.assertEqual("[up] Jump in", game.tip.text)

    def test_the_key_goes_away_after_the_first_truck_until_he_stands_around(self):
        game = self.begin()
        self.stand(game, 6, 100)
        game.loaded = game.score = 20
        self.wait(game, 2)
        self.stand(game, 6, 150)
        game.calm = 0
        self.wait(game, 0.5)
        self.assertEqual("", game.tip.text)
        self.wait(game, 4.5)
        self.assertNotEqual("", game.tip.text)

    def lines(self, game):
        """Writes down everything the line on top says from now on."""
        said, call = [], game.call
        game.call = lambda text=None, sub=None, *more, **others: (said.append((text, sub)), call(text, sub, *more, **others))
        return said

    def test_he_never_jumps_out_of_the_picture_on_sky_island(self):
        for n, x in ((13, 110), (14, 320), (15, 530)):
            game = self.begin()
            self.stand(game, n, x)
            self.wait(game, 0.5)
            highest = 300
            self.wait(game, 0.02, ["up"], ["up"])
            for step in range(150):
                self.wait(game, 0.02, ["up"])
                highest = min(highest, game.high(game.ph) - 64)
            with self.subTest(row=n):
                self.assertGreater(highest, 40)             # the line on top is over that

    def test_the_line_says_go_up_as_long_as_he_is_in_the_dark(self):
        for n, x in ((2, 150), (6, 100), (10, 480), (13, 110)):
            game = self.begin()
            self.stand(game, n, x)
            game.nine = game.time - 30
            game.dusk = game.rows[n].h + 120
            said = self.lines(game)
            self.wait(game, 1)
            with self.subTest(row=n):
                self.assertEqual("Go up, the lights are going out", said[-1][0])

    def test_it_is_dark_all_the_way_down_when_he_falls_out_of_the_sky(self):
        game = self.begin()
        self.stand(game, 12, 330)
        game.dusk = game.rows[12].h + 900
        self.wait(game, 0.1)
        self.assertLess(game.shade.h, game.view - 95)

    def test_every_can_counts_right_away_on_the_way_down(self):
        game = self.begin()
        self.stand(game, 16, 320)
        game.loaded = game.score = 60
        game.phase = "top"
        game.run(game.pantry())
        self.wait(game, 7)
        self.assertEqual("down", game.phase)
        self.assertEqual(game.loaded + game.bag_has, game.score)
        self.assertGreater(game.score, 60)
        had = game.score
        while game.phase == "down":
            self.wait(game, 0.25)
        self.assertGreater(game.score, had)
        self.assertEqual(game.score, game.loaded)

    def test_everybody_is_at_the_truck_when_he_lands_and_nobody_twice(self):
        for seed in range(4):
            random.seed(seed)
            game = self.begin()
            self.stand(game, 16, 320)
            game.phase = "top"
            game.run(game.pantry())
            while game.phase != "end":
                self.wait(game, 0.1)
            self.wait(game, 2.6)
            with self.subTest(seed=seed):
                self.assertEqual(16, len(game.crew))
                self.assertEqual([one.to for one in game.crew[:-1]], [one.x for one in game.crew[:-1]])
                self.assertEqual((192, -12), (round(game.crew[-1].x), round(game.crew[-1].h)))      # the ghost with the balloons is the last one
                there = [one.picture for one in game.crew] + [door.who for row in game.rows[:2] for door in row.doors] + [row.mate.picture for row in game.rows[:5] if row.mate]
                self.assertEqual(len(there), len(set(there)), there)

    def test_everybody_gets_down_again_even_without_a_finger(self):
        for keys in ((), ("space",), ("down",)):
            game = self.begin()
            while not game.over and game.time < 200:
                self.wait(game, 0.25, (), keys)
            with self.subTest(keys=keys):
                self.assertTrue(game.over)
                self.assertLess(game.score, game.goals[0])
                self.assertEqual(game.score, game.loaded)
                self.assertLess(game.time, 145)

    def test_nobody_stands_there_twice(self):
        for round in range(5):
            random.seed(round)
            game = self.begin()
            for a, b in zip(game.rows, game.rows[1:]):
                there = [door.who for door in a.doors + b.doors]
                self.assertEqual(len(there), len(set(there)))

if __name__ == "__main__":
    unittest.main()
