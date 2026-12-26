"""Basketball. tests/plays/basketball.py plays all four years, and tests/test_lazy.py says who may win them."""
import os
import unittest

import minigame
from tests import pump
from tools import manifest

ISLE = next(os.path.join(r, "basketball") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "basketball")))


class Basketball(unittest.TestCase):
    def test_the_clock_waits_until_somebody_does_something(self):
        for year in (1, 2, 3, 4):
            pump.load("basketball")
            game = pump.begin(__import__("island").tonight(year))
            for step in range(40 * 60):
                minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1})
            self.assertFalse(game.over)
            self.assertIsNone(game.clock)

    def test_a_perfect_shot_goes_in_from_everywhere(self):
        pump.load("basketball")
        court = __import__("court")
        pump.begin(__import__("shootout").Shootout(1))
        for x in range(90, 500, 20):
            ball = court.Ball(x, 108)
            ball.shoot(court.HOOPS[1])
            self.assertIn("in", [ball.fly(1 / 60) for step in range(150)])

    def test_he_gets_to_the_rim_from_every_cross(self):
        """In the dunk contest of year 3. Whoever jumps at the cross and holds on makes every one of them."""
        pump.load("basketball")
        dunks = __import__("dunks")

        class OnlyThat(__import__("four_seconds").FourSeconds):
            def play(self):
                yield from self.dunk_contest(40)

        game = pump.begin(OnlyThat(3))
        for step in range(60 * 60):
            thor, far = game.thor, (game.cross.x - game.thor.x) * game.side
            space = thor.ball and (thor.since < thor.rise + 0.05 if game.flight else far < 4)
            new = [["press", "space"]] if space and not game.down else []
            minigame._step(game, {"h": ["space"] if space else [], "m": (0 if space or far < 4 else game.side, 0), "p": None, "e": new, "n": 1})
        self.assertFalse(game.contest)
        self.assertEqual(dunks.SPOTS[-1][3], game.longest)

    def test_she_passes_it_back_when_nobody_is_on_him(self):
        """In year 4, after the timeout. He passes it to her and stands there, and that's enough."""
        pump.load("basketball")

        class OnlyThat(__import__("playoff").Playoff):
            def play(self):
                self.have_it()
                self.clock = 60
                yield from self.timeout()

        game, gaps, held = pump.begin(OnlyThat(4)), [], 0
        for step in range(40 * 60):
            ready = game.state == "ours" and game.friend and game.thor.ball and not game.thor.since
            held = 3 if ready and not held and step % 20 == 0 else max(0, held - 1)
            returns = game.returns
            minigame._step(game, {"h": ["space"] if held else [], "m": (0, 0), "p": None, "e": [["press", "space"]] if held == 3 else [], "n": 1})
            if game.returns > returns:
                gaps.append(round(game.them.x - game.thor.x))
        self.assertGreater(len(gaps), 6)
        self.assertFalse([gap for gap in gaps if -30 < gap < 100], gaps)

    def test_every_ending_fits_on_the_board(self):
        """Both teams' points come from the table, so a typo there would let somebody win a game that's lost."""
        pump.load("basketball")
        for game in __import__("endings").ENDINGS:
            behind = game["them"] - game["us"]
            self.assertTrue(-3 <= behind <= 2, game["team"])
            self.assertLess(len(game["what"]), 78, game["team"])

    def test_everything_it_shows_is_in_paint_txt_and_nothing_else(self):
        with open(os.path.join(ISLE, "paint.txt"), encoding="utf-8") as f:
            self.assertEqual({"net", "ball_rack", "chalk_cross"}, set(manifest.things_in(f.read())))


if __name__ == "__main__":
    unittest.main()
