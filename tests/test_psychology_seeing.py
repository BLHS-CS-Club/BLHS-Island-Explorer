"""Psychology, year 1: his eyes really get fooled, the time really runs backwards, and hammering on the keys is worth nothing."""
import random
import unittest

import minigame
from tests import pump

SIDES = {"l": "left", "r": "right", "u": "up", "d": "down"}


def begin():
    random.seed(4)
    pump.load("psychology")
    game = __import__("seeing").Seeing(1)
    pump.begin(game)
    return game


def wait(game, seconds, held=()):
    for step in range(round(seconds * 60)):
        minigame._step(game, {"h": held, "m": (0, 0), "p": None, "e": [], "n": 1})


def on_to(game, what, most=60, held=(), keys=None):
    """Lets time go by until something has happened. keys says what he presses, step by step."""
    for step in range(most * 60):
        if what():
            return True
        minigame._step(game, {"h": held, "m": (0, 0), "p": None, "e": keys(game) if keys else [], "n": 1})
    return False


def catches(game):
    """Somebody who always turns the right way, a tenth of a second before."""
    if game.part == "storm":
        return [["press", "left"]] if int(game.time * 60) % 12 == 0 else []
    for f in game.flies:
        if f.got is None:
            if game.part in ("first", "test") and game.T > f.when - 0.17 and (f.side == "d" or game.turns[-1][2] != f.side):
                return [["press", SIDES[f.side]]]
            return []
    return []


class Catching(unittest.TestCase):
    def test_the_first_one_waits_for_him(self):
        game = begin()
        wait(game, 5)
        self.assertIsNone(game.flies[0].got)
        self.assertEqual(0, game.count)
        minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [["press", "left"]], "n": 1})
        wait(game, 0.4)
        self.assertTrue(game.flies[0].got)
        self.assertEqual(1, game.count)

    def test_the_wrong_side_lands_on_his_head_and_costs_a_lamp(self):
        game = begin()
        on_to(game, lambda: game.part == "test" and game.lit > 1, keys=catches)
        lit, count = game.lit, game.count
        f = next(f for f in game.flies if f.got is None and f.side == "l")
        on_to(game, lambda: game.T > f.when - 0.5, keys=catches)
        lit = game.lit
        game.turn("r")
        on_to(game, lambda: f.got is not None)
        self.assertFalse(f.got)
        self.assertEqual(max(1, lit - 1), game.lit)
        self.assertGreater(game.count, count - 1)

    def test_every_step_says_who_throws(self):
        begin()
        seeing = __import__("seeing")
        for speed, air, rows in seeing.TESTS.values():
            for sides in rows:
                # a moment to get ready first, and never so long that nobody can keep up
                self.assertEqual(".", sides.split()[0], sides)
                self.assertIn(len(sides.split()), range(8, 17), sides)
                self.assertLessEqual(set(sides), set(" .lrudLR"), sides)

    def test_whoever_gets_everything_has_three_stars_and_the_most(self):
        game = begin()
        self.assertTrue(on_to(game, lambda: game.part == "back", keys=catches))
        thrown = sum(len([c for c in row if c not in ". "]) for row in __import__("seeing").TESTS[1][2])
        self.assertEqual(4 + thrown, game.count)
        self.assertFalse([f.side for f in game.flies if f.got is False])


class Fooled(unittest.TestCase):
    def test_the_bear_takes_the_newest_thing_and_the_time_runs_back_to_him(self):
        game = begin()
        seen = {}

        def remember(game):
            if game.part == "test":
                seen[round(game.T, 1)] = (round(game.bear.x), round(game.thor.x), game.thor.picture)
            return catches(game)
        on_to(game, lambda: game.part == "back", keys=remember)
        self.assertIsNotNone(game.loot)
        end = game.T
        on_to(game, lambda: game.asks, held=("left",))
        self.assertLess(game.T, end - 5)
        was = min(seen, key=lambda t: abs(t - game.T))
        self.assertLess(abs(seen[was][0] - game.bear.x), 13)
        self.assertEqual("test", "test" if seen else "")
        minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [["press", "right"]], "n": 1})
        on_to(game, lambda: game.part == "test")
        self.assertFalse(game.seen)
        self.assertGreaterEqual(game.T, end)

    def test_the_wheel_turns_evenly_and_then_not_at_all(self):
        """Without that nobody's eyes keep turning."""
        game = begin()
        on_to(game, lambda: game.part == "test" and game.nth == 2, keys=lambda g: [["press", "right"]] if g.asks else catches(g), held=("left",))
        wait(game, 1.5)
        steps = []
        while game.part == "test":
            was = game.disc.angle
            wait(game, 1 / 60)
            if game.part == "test":
                steps.append(game.disc.angle - was)
        self.assertGreater(len(steps), 20 * 60)
        self.assertLess(max(steps) - min(steps), 0.01)
        still = [(a, a.x, a.y, a.z, a.angle) for a in game._all if a.picture in ("disc", "rim", "rim_2", "paper_lantern", "moth", "moth_open", "bear")]
        wait(game, 4)
        self.assertEqual([one[1:] for one in still], [(a.x, a.y, a.z, a.angle) for a, *rest in still])

    def test_nobody_painted_a_bear_on_the_sheet(self):
        game = begin()
        self.assertTrue(on_to(game, lambda: game.part == "sheet" and game.asks, 200, held=("left",), keys=lambda g: [["press", "right" if g.part != "still" else "space"]] if g.asks else []))
        for a in game._all:
            if a.alpha and a.layer == "screen":
                self.assertIn(a.picture, ("sheet", "sheet_paw", None))

    def test_the_banner_hangs_there_and_nobody_says_so_before_the_end(self):
        game = begin()
        said = []
        call = game.call
        game.call = lambda *all: (said.append((game.part, all)), call(*all))
        keys = lambda g: [["press", "right" if g.part == "back" else "space"]] if g.asks else [["press", "up"]] if g.part == "jump" else catches(g)
        self.assertTrue(on_to(game, lambda: game.over, 200, held=("left",), keys=keys))
        self.assertGreater(game.banner_.alpha, 0)
        self.assertEqual({"over"}, {part for part, all in said if "banner" in str(all)})
        self.assertFalse([all for part, all in said if part in ("first", "test") and "bear" in str(all).lower()])
        self.assertTrue(game.caught_bear)
        self.assertEqual(3, game.stars)


if __name__ == "__main__":
    unittest.main()
