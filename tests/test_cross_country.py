"""Cross Country: the four races can be won, nobody wins one by doing nothing, and everything that's special about them happens. The Shoe has its own tests."""
import os
import random
import runpy
import struct
import unittest

import minigame
from tests import pump
from tools import people

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = next(f for f in (os.path.join(r, "cross-country") for r in pump.ROOTS) if os.path.isdir(f))
PLAYS = runpy.run_path(os.path.join(HERE, "plays", "cross-country.py"))["plays"]


def begin(year, seed=1):
    random.seed(seed)
    pump.load("cross-country")
    game = __import__("cross_country").race(year)
    pump.begin(game)
    return game


def wait(game, seconds, at_once=1, **hands):
    """Lets some time go by, with the keys and the mouse the way hands says, and gives back everything that was seen and heard."""
    seen = []
    for step in range(round(seconds * 60 / at_once)):
        if game.over:
            break
        news = minigame._step(game, dict({"h": (), "m": (0, 0), "p": None, "e": [], "n": at_once}, **hands))
        seen += news.get("fx", [])
    return seen


def round_of(year, who="normal", number=1):
    """Plays a whole round with one of the test players."""
    game, me, ticks, seen = begin(year, number), people.PEOPLE[who](number, PLAYS), 0, []
    while not game.over and game.time < 200:
        now = ticks * me.tick / 60
        ticks += 1
        events = me.do(game, now)
        held = [key for key, till in me.down.items() if till > now and key != "mouse"]
        game.holding, game.arrows = held, (("right" in held) - ("left" in held), ("down" in held) - ("up" in held))
        news = minigame._step(game, {"h": held, "m": game.arrows, "p": me.mouse, "e": events, "n": 2})
        seen += news.get("fx", [])
    return game, seen


class Names(unittest.TestCase):
    def test_nothing_is_called_like_something_the_engine_has(self):
        """sign, over, theirs and stars would quietly do something else."""
        fine = {"arrows_by", "title", "how", "controls", "goals", "school", "scene", "backs", "bounds", "start", "play", "update", "press", "click", "demo", "sounds_like", "darkness", "moves", "__module__", "__doc__"}
        for year in (1, 2, 3, 4):
            game = begin(year)
            own = {n for n in type(game).__dict__ if hasattr(minigame.Game, n)} - fine
            self.assertEqual(set(), {n for n in own if not n.startswith("__")})
            for name in vars(game):
                self.assertFalse(callable(getattr(minigame.Game, name, None)), name)
            self.assertEqual(0, game.theirs)


class Mud(unittest.TestCase):
    def test_he_waits_until_somebody_presses(self):
        game = begin(2)
        where = game.thor.x
        wait(game, 5)
        self.assertEqual(where, game.thor.x)

    def test_sliding_down_and_letting_go_makes_him_fly_and_tapping_does_not(self):
        def fly(down):
            game, flew = begin(2), 0
            for step in range(60 * 14):
                wait(game, 1 / 60, h=["space"] if down(game, step) else [])
                flew += game.flies
            return flew
        self.assertGreater(fly(lambda game, step: game.waits or not game.flies and game.slope(game.thor.x) > -0.3), 200)
        self.assertLess(fly(lambda game, step: step // 6 % 2 == 0), 30)
        self.assertLess(fly(lambda game, step: True), 60)

    def test_the_ground_has_no_steps_and_fits_its_picture(self):
        """mudday.py draws the hills out of the same numbers."""
        game = begin(2)
        mud = __import__("mud")
        for i in range(1, 300):
            self.assertLess(abs(game.ground(i * 7) - game.ground(i * 7 - 1)), 1.2)
        for name, (wide, high) in mud.MOUNDS.items():
            at = os.path.join(FOLDER, "art", "wet_%s.png" % name)
            if pump.locked(at):
                self.skipTest("the paintings only open in the game now")
            # a png says how big it is in its first 24 bytes
            with open(at, "rb") as picture:
                self.assertEqual(wide, struct.unpack(">II", picture.read(24)[16:])[0])

    def test_a_tent_throws_him_up(self):
        game = begin(2)
        wait(game, 0.3, h=["space"])
        mud = __import__("mud")
        game.thor.x = game.hills[1][0]                 # down in a valley
        game.tent(game.thor.x + 10)
        game.y, game.vy, game.steps, game.flies = mud.BASE - 100, 300, 20, True
        wait(game, 0.1)
        self.assertLess(game.vy, -200)

    def test_the_key_over_his_number(self):
        """It says hold down the hill and let go up the hill, and what was wrong costs nothing at first."""
        game = begin(2)
        self.assertEqual("[space] Hold", game.tip.text)
        wait(game, 0.3, h=["space"])
        x0, w, h, long = game.hills[1]
        game.thor.x, game.flies = x0 + w * 0.2, False  # halfway up
        self.assertEqual("Let go", game.advice())
        game.thor.x = x0 + w * 0.7                     # and down again
        self.assertEqual("Hold", game.advice())
        game.time, game.passed, game.pressed = 5, 50, 1
        game.flop()
        self.assertEqual((50, "Wait for the top!"), (game.passed, game.news.text))
        game.time = 20
        game.flop()
        self.assertEqual((47, "Wait for the top! 3 run past you"), (game.passed, game.news.text))

    def test_a_whole_round(self):
        """Tents fly behind him, thirty people do what he does, and at the end everybody stands there on their own feet."""
        game, me, ticks, tents, wave, near = begin(2, 3), people.PEOPLE["normal"](3, PLAYS), 0, 0, 0, 0
        while not game.over and game.time < 200:
            now = ticks * me.tick / 60
            ticks += 1
            events = me.do(game, now)
            held = [key for key, till in me.down.items() if till > now and key != "mouse"]
            game.holding = held
            minigame._step(game, {"h": held, "m": (0, 0), "p": me.mouse, "e": events, "n": 2})
            tents = max(tents, len(game.chain))
            behind = [one for one in game.people if one.does == "wave"]
            wave = max(wave, len(behind))
            if game.part == "wave":
                for one in behind:
                    near = max(near, one.x - game.thor.x)
        self.assertGreater(tents, 4)
        self.assertGreater(wave, 8)
        self.assertLess(near, 20)                      # nobody in the row is in front of him
        self.assertGreater(len(game.sits), 11)
        for one, x, y in game.sits:
            self.assertEqual(0, one.angle)
            self.assertTrue(one.picture.startswith("mud_front"))
            self.assertGreater(abs(one.x - game.thor.x), 40)

    def test_coming_down_flat_lets_the_others_get_by(self):
        game = begin(2)
        wait(game, 0.3, h=["space"])
        game.part, game.passed = "wave", 100
        game.way = [(game.thor.x - 400, 200, 0), (game.thor.x, 200, 0)]
        for i in range(5):
            game.join(game.somebody(game.thor.x - 40 * i, 0))
        game.they_fly_by()
        self.assertEqual(95, game.passed)
        wait(game, 1.5, h=["space"])
        self.assertGreater(sum(one.far > game.thor.x for one in game.people), 0)

    def test_nobody_wins_by_only_holding_it_or_doing_nothing(self):
        for held in ([], ["space"]):
            game = begin(2, 5)
            wait(game, 200, 2, h=held)
            self.assertTrue(game.over)
            self.assertEqual(0, game.stars)


class Everybody(unittest.TestCase):
    def test_nobody_wins_by_doing_nothing_and_a_normal_player_wins_something(self):
        for year in (1, 2, 3, 4):
            game = begin(year)
            wait(game, 200, at_once=3)
            self.assertTrue(game.over, year)
            self.assertEqual(0, game.stars, year)
            game, seen = round_of(year)
            self.assertTrue(game.over, year)
            self.assertGreater(game.stars, 0, year)
            self.assertLess(game.time, 140, year)


if __name__ == "__main__":
    unittest.main()
