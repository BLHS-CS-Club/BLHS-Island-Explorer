"""Low tide of Earth Savers. tests/plays/earth-savers.py plays it like somebody at school would."""
import random
import unittest

from tests import pump


def begins(year, lost=0):
    pump.load("earth-savers")
    random.seed(7)
    import game
    it = game.MyGame(year)
    it.lost_rounds = lost
    return pump.begin(it)


def steps(game, seconds, keys=(), arrows=(0, 0)):
    for _ in range(int(seconds * 60)):
        pump.minigame._step(game, {"h": list(keys), "m": list(arrows), "p": None, "e": [], "n": 1})


class LowTide(unittest.TestCase):
    def test_the_first_wave_waits_until_he_has_carried_something_up(self):
        game = begins(1)
        steps(game, 12)
        self.assertEqual(game.came, 0)
        self.assertFalse(game.foam.lit)
        self.assertIs(game.pointed, game.first)

    def test_the_mouse_can_free_a_turtle_too(self):
        game = begins(4)
        game.click(300, 200, None)
        game.stuck("A turtle is stuck")
        turtle = game.turtle
        game.thor.x, game.thor.y = turtle.x, turtle.y
        for _ in range(200):
            pump.minigame._step(game, {"h": [], "m": [0, 0], "p": [turtle.x, turtle.y, True], "e": [], "n": 1})
        self.assertIsNone(game.turtle)

    def test_the_arrow_shows_him_where_the_trash_goes(self):
        game = begins(1)
        game.thor.x, game.thor.y = game.first.x, game.first.y
        steps(game, 0.1)
        self.assertEqual(len(game.thor.carrying), 1)
        self.assertIs(game.pointed, game.drop_here)
        game.thor.y = 170
        steps(game, 1)
        self.assertFalse(game.thor.carrying)
        self.assertGreater(game.score, 0)

    def test_the_key_over_him_says_run_when_the_wave_comes(self):
        game = begins(3)
        game.thor.y = 240
        while not game.foam.lit:
            steps(game, 0.1)
        steps(game, 0.1)
        self.assertEqual(game.run_key.text, "[up] Run")
        game.thor.y = 140
        steps(game, 0.1)
        self.assertEqual(game.run_key.text, "")
        self.assertIn("Wait", game.line)

    def test_he_never_stands_in_rio_or_ivy(self):
        for side in (-1, 1):
            game = begins(1)
            steps(game, 4, arrows=(side, 0))
            friend = game.friends[0 if side < 0 else 1]
            self.assertGreater(abs(game.thor.x - friend.x), 40)

    def test_the_turtle_has_its_key_and_always_counts_the_same(self):
        for lost, seconds in ((0, 3.1), (2, 2.1)):
            game = begins(4, lost)
            game.stuck("A turtle is stuck")
            turtle = game.turtle
            self.assertFalse([t for t in game.trash if abs(t.x - turtle.x) < 80])
            game.thor.x, game.thor.y = turtle.x - 30, turtle.y
            game.streak = 5
            steps(game, 0.1)
            self.assertEqual(game.cut_key.text, "[space] Hold")
            before = game.score
            steps(game, seconds, keys=["space"])
            self.assertIsNone(game.turtle)
            self.assertEqual(game.score - before, 400)


if __name__ == "__main__":
    unittest.main()
