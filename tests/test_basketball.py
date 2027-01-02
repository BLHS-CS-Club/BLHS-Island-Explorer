"""Basketball. tests/plays/basketball.py plays all four years, and tests/test_lazy.py says who may win them."""
import os
import random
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

    def test_the_key_says_hold_and_then_let_go(self):
        """In year 1. The key is there until he has made three in a row, and whoever does what it says makes every one."""
        pump.load("basketball")
        game = pump.begin(__import__("shootout").Shootout(1))
        reads, down = [], False
        for step in range(40 * 60):
            text = game.key.text if game.key.alpha == 1 else ""
            if text != (reads[-1:] or [""])[0]:
                reads.append(text)
            new = text == "[space] Hold" and not down
            down = new or down and text != "[space] Let go"
            minigame._step(game, {"h": ["space"] if down else [], "m": (0, 0), "p": None, "e": [["press", "space"]] if new else [], "n": 1})
            if game.learned > 2:
                break
        self.assertEqual(3, game.learned)
        self.assertEqual(4, game.shots)
        self.assertGreaterEqual(game.made, 3)
        self.assertEqual(4, reads.count("[space] Let go"))

    def test_after_a_lost_round_he_hangs_up_there_longer(self):
        pump.load("basketball")
        hangs = []
        for lost in (0, 2):
            game = pump.begin(__import__("shootout").Shootout(1))
            game.lost_rounds = lost
            for i in range(9):
                game.ease(True)
            hangs.append(game.thor.hang)
        self.assertGreater(hangs[1], hangs[0] + 0.1)

    def one_on_one(self, seconds, lost=0, until=None):
        """Year 2, played by somebody who does nothing but what the key over his head says."""
        pump.load("basketball")
        game = pump.begin(__import__("one_on_one").OneOnOne(2))
        game.lost_rounds = lost
        down, was, reads = False, "", []
        for step in range(seconds * 60):
            text = game.plate.text if game.plate.alpha == 1 else was if down and was == "[space] Hold" else ""
            if text and text != was:
                reads.append(text)
            new = text != was and text in ("[space] Hold", "[space] Tap", "[space] Jump")
            down = new or down and was != "[space] Tap" and "Let go" not in text
            was = text
            keys = (["space"] if down else []) + (["right"] if text == "[right] Run" else [])
            minigame._step(game, {"h": keys, "m": (0, 0), "p": None, "e": [["press", "space"]] if new else [], "n": 1})
            if until and until(game):
                break
        return game, reads

    def test_one_on_one_teaches_both_moves_before_the_clock_runs(self):
        game, reads = self.one_on_one(40, until=lambda g: g.score > 4)
        self.assertEqual(["[space] Hold", "[space] Let go", "[space] Tap", "[space] Hold", "[space] Let go"], reads[:5])
        self.assertIn(game.score, (5, 6))
        self.assertEqual(0, game.theirs)
        self.assertGreater(game.clock, 110)

    def test_a_first_throw_that_slips_doesnt_stop_the_game(self):
        """Two buttons at once and the ball slips. He gets it back, and it goes on."""
        pump.load("basketball")
        game = pump.begin(__import__("one_on_one").OneOnOne(2))
        for step in range(60 * 60):
            on = step % 7 < 4
            minigame._step(game, {"h": ["space"] if on else [], "m": (0, 0), "p": None, "e": [["press", "space"]] * 2 if step % 7 < 2 else [], "n": 1})
        self.assertGreater(game.turns, 1)

    def test_whoever_does_what_the_key_says_blocks_him_too(self):
        game, reads = self.one_on_one(110, until=lambda g: g.his_plan == 1 and g.thor.ball)
        self.assertIn("[space] Jump", reads)
        self.assertGreater(game.score, game.theirs)

    def test_he_misses_when_hes_far_ahead(self):
        pump.load("basketball")
        game = pump.begin(__import__("one_on_one").OneOnOne(2))
        self.assertFalse(game.he_scores())
        game.can_fake = True
        self.assertTrue(game.he_scores())
        game.theirs = 6
        self.assertFalse(game.he_scores())
        game.theirs, game.lost_rounds = 2, 2
        self.assertFalse(game.he_scores())

    def last_seconds(self, lost=0):
        """Year 3, played by somebody who does nothing but what the key over his head says, and who never reads anything."""
        pump.load("basketball")
        game = pump.begin(__import__("four_seconds").FourSeconds(3))
        game.lost_rounds = lost
        down, was, signs = False, "", []
        for step in range(170 * 60):
            text = game.plate.text if game.plate.alpha == 1 else ""
            new = text != was and "[space]" in text and "Let go" not in text
            if text and text != was:
                signs.append((game.game["team"], text))
            down = (new or down) and "Let go" not in text and was not in ("[space] Tap", "[space] Jump", "[space] Take it", "[space] Pass")
            was = text
            keys = (["space"] if down else []) + (["right"] if "[right]" in text else ["left"] if "[left]" in text else [])
            minigame._step(game, {"h": keys, "m": (("[right]" in text) - ("[left]" in text), 0), "p": None, "e": [["press", "space"]] if new else [], "n": 1})
            if game.contest or game.over:
                break
        return game, signs

    def test_the_key_over_his_head_wins_nearly_all_of_the_ten_games(self):
        game, signs = self.last_seconds()
        self.assertEqual(["[right] Run", "[space] Hold", "[space] Let go"], [text for team, text in signs if team == "Curtis"][:3])
        self.assertGreaterEqual(len(game.won), 9, [one["team"] for one in game.won])

    def test_the_first_of_the_ten_games_waits_for_him_under_the_hoop(self):
        pump.load("basketball")
        game = pump.begin(__import__("four_seconds").FourSeconds(3))
        for step in range(25 * 60):
            minigame._step(game, {"h": ["right"], "m": (1, 0), "p": None, "e": [], "n": 1})
        self.assertEqual("Curtis", game.game["team"])
        self.assertEqual("[space] Hold", game.plate.text)
        self.assertEqual(1, game.left)

    def test_all_ten_is_gone_with_the_first_lost_game(self):
        """In year 3. Only one or two games come again, so after that the next star is never the one for all ten."""
        pump.load("basketball")

        class LosesTheSecond(__import__("four_seconds").FourSeconds):
            def ending(self, game, first=False):
                self.n = getattr(self, "n", 0) + 1
                self.saw = getattr(self, "saw", []) + [(len(self.won), self._next())]
                if self.n == 2:
                    return False
                self.won.append(game)
                for star, needs in enumerate((4, 8, 10)):
                    if len(self.won) >= needs:
                        self.earn(star + 1)
                yield 0.1
                return True

        game = pump.begin(LosesTheSecond(3))
        game.dunk_contest = lambda left: iter(())
        for step in range(600):
            minigame._step(game, {"h": [], "m": (0, 0), "p": None, "e": [], "n": 1})
        self.assertIn((7, "Win eight games"), game.saw)
        self.assertIn((8, None), game.saw)

    def test_sumner_doesnt_get_told_what_he_needed(self):
        """When they tie it, the tip is about the fakes and not about a three, because they needed it and we didn't."""
        pump.load("basketball")
        game = pump.begin(__import__("four_seconds").FourSeconds(3))
        game.get_ready(__import__("endings").ENDINGS[-1])
        game.points = 3
        next(game.sorry(__import__("endings").ENDINGS[-1]))
        self.assertIn("fakes", game.reads)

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

    def does_what_the_key_says(self, game, seconds, until):
        """Somebody who only looks at the key over his head in year 4."""
        up = False
        for _ in range(int(seconds * 60)):
            says, now, thor = game.plate.text, game.plate.now, game.thor
            hold = thor.ball and ("Hold" in says and not thor.since or thor.since and not ("Let go" in says and now))
            tap = now and ("Jump" in says or "Pass" in says or "Tap" in says) and not up
            way = 1 if "right" in says else -1 if "left" in says else 0
            space = bool(hold or tap)
            minigame._step(game, {"h": ["space"] if space else [], "m": (way, 0), "p": None, "e": [["press", "space"]] if space and not up else [], "n": 1})
            up = space
            if until(game):
                return True
        return False

    def test_the_first_throw_of_the_playoff_goes_in_and_the_clock_waits_for_it(self):
        pump.load("basketball")
        game = pump.begin(__import__("playoff").Playoff(4))
        for _ in range(8 * 60):
            minigame._step(game, {"h": [], "m": (0, 0), "p": None, "e": [], "n": 1})
        self.assertIsNone(game.clock)
        self.assertIn("Run", game.plate.text)
        self.assertTrue(self.does_what_the_key_says(game, 10, lambda g: g.score > 44))
        self.assertEqual(game.theirs, 50)

    def test_whoever_does_what_the_key_says_wins_the_playoff(self):
        for lost in 0, 2:
            pump.load("basketball")
            random.seed(5 + lost)
            game = __import__("playoff").Playoff(4)
            game._easier(lost)
            pump.begin(game)
            self.assertTrue(self.does_what_the_key_says(game, 200, lambda g: g.over), game.state)
            self.assertGreater(game.score, game.theirs)

    def test_the_third_star_of_the_playoff_is_a_win_by_21(self):
        pump.load("basketball")

        class OnlyTheEnd(__import__("playoff").Playoff):
            def play(self):
                self.have_it()
                self.score, self.state = self.theirs + ahead, "stop"
                yield from self.the_end()

        self.assertIn("21", OnlyTheEnd.goals[2])
        for ahead, stars in (20, 2), (21, 3):
            game = pump.begin(OnlyTheEnd(4))
            for _ in range(20 * 60):
                minigame._step(game, {"h": [], "m": (0, 0), "p": None, "e": [], "n": 1})
            self.assertTrue(game.over)
            self.assertEqual(stars, max(game._done), ahead)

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
