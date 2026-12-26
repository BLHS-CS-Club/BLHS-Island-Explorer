"""Business & Marketing: how long a year takes, that it always ends, and that everything in it gets painted.

Who gets how many stars is in tests/test_lazy.py, and python tools/lazy.py business prints it.
"""
import json
import os
import random
import runpy
import unittest

import minigame
from tests import pump
from tools import lazy, manifest, people

ISLE = next(os.path.join(r, "business") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "business")))
GAMES = {1: ("chips", "Chips"), 2: ("ladder", "Ladder"), 3: ("boats", "Boats"), 4: ("lot", "Lot")}


def player(who, n=0):
    """One of the three people who try, and how they play here."""
    pump.load("business")
    return people.PEOPLE[who](n, runpy.run_path(os.path.join(lazy.PLAYS, "business.py"))["plays"])


def street(year, seed=1):
    pump.load("business")
    random.seed(seed)
    name, game = GAMES[year]
    return getattr(__import__(name), game)(year)


def step(game, **keys):
    minigame._step(game, dict({"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}, **keys))


class Business(unittest.TestCase):
    def test_it_takes_as_long_as_it_should(self):
        """Never less than a minute and a half, and never much more than two."""
        for year, least, most in ((1, 90, 125), (2, 90, 125), (3, 98, 130), (4, 98, 125)):
            for n, who in enumerate(people.PEOPLE):
                with self.subTest(year=year, who=who):
                    me, game = player(who, n), street(year)
                    lazy.play(game, me)
                    self.assertTrue(game.over)
                    self.assertTrue(least <= game.time <= most, game.time)
                    self.assertEqual(2, len(game._end["lines"]))

    def test_nothing_happens_before_he_does_something(self):
        for year in GAMES:
            with self.subTest(year=year):
                game = street(year)
                pump.begin(game)
                score = game.score
                for i in range(40 * 60):
                    step(game)
                self.assertFalse(game.over)
                self.assertIsNone(game.clock)
                self.assertEqual(score, game.score)

    def test_it_ends_when_he_stops_playing(self):
        """Somebody who gets the first one right and then goes to eat lunch comes back to a closed store."""
        for year in GAMES:
            with self.subTest(year=year):
                me, game = player("good"), street(year)
                pump.begin(game)
                while game.clock is None:
                    now = game.time
                    events = me.do(game, now)
                    held = [key for key, till in me.down.items() if till > now and key != "mouse"]
                    step(game, h=held, m=(("right" in held) - ("left" in held), ("down" in held) - ("up" in held)), e=events, n=me.tick)
                    self.assertLess(game.time, 30)
                began = game.time
                while not game.over and game.time < began + 150:
                    step(game)
                self.assertTrue(game.over)
                self.assertEqual(0, game.stars)

    def test_the_line_on_top_sends_him_the_right_way(self):
        """In year 4 somebody who only does what the line and the arrow say always gets a star, and the hoodie never hangs over a roof that isn't there."""
        for n, who in enumerate(("slow", "slow", "normal", "normal", "good", "good")):
            with self.subTest(who=who, n=n):
                me, game = player(who, n), street(4, n + 7)
                me.obeys = True
                comes = game.hoodie_comes

                def looks():
                    self.assertTrue(game.upstairs_done())
                    yield from comes()

                game.hoodie_comes = looks
                lazy.play(game, me)
                self.assertGreaterEqual(game.stars, 1)

    def test_the_lights_go_when_the_second_floor_goes(self):
        """The wind takes the second floor, and no window that's lit already stays in the air."""
        game = street(4)
        pump.begin(game)
        for name in ("front", "awning", "sign", "upstairs"):
            for bit in game.parts[name].bits:
                game.pays(game.parts[name], bit, bit.cost - bit.paid)
        up, lamps = game.parts["upstairs"], game.parts["lamps"]
        self.assertTrue(up.done and not lamps.done)
        for bit in lamps.bits[:3]:
            game.pays(lamps, bit, bit.cost)
        self.assertEqual(3, len([bit for bit in lamps.bits if bit.actor]))
        was = up.cost
        game.loses(up, "The wind took your %s")
        self.assertEqual([], [bit for bit in lamps.bits if bit.actor or bit.paid])
        self.assertEqual((False, 0, was / 2), (up.done, up.paid, up.cost))

    def test_the_keys_are_as_good_as_the_mouse(self):
        parts = [0, 0]
        for n in range(6):
            me, game = player("good", n), street(4, n + 30)
            lazy.play(game, me)
            parts[n % 2] += game.score
        self.assertLessEqual(abs(parts[0] - parts[1]), 3)

    def test_nobody_is_there_twice_and_everybody_and_everything_has_a_picture(self):
        with open(os.path.join(ISLE, "paint.txt"), encoding="utf-8") as f:
            painted = set(manifest.things_in(f.read()))
        with open("pictures.json", encoding="utf-8") as f:
            have = json.load(f)
        shown = set()
        for year in GAMES:
            for n, who in enumerate(people.PEOPLE):
                me, game, wrong = player(who, n), street(year, n), set()

                def look(dt, update=game.update):
                    update(dt)
                    pictures = [a.picture for a in game._all if a.picture]
                    shown.update(pictures)
                    wrong.update(name for name in pictures if name in have["people"] and pictures.count(name) > 1)

                game.update = look
                lazy.play(game, me)
                with self.subTest(year=year, who=who):
                    self.assertEqual(set(), wrong)
        self.assertEqual(set(), shown - painted - set(pump.minigame._names) - set(have["things"]) - set(have["people"]) - {"thor"}, "these need a picture")
        self.assertEqual(set(), painted - shown, "nobody ever sees these")
        self.assertEqual(set(), painted & (set(have["things"]) | set(have["people"])), "there's a picture with that name already")


if __name__ == "__main__":
    unittest.main()
