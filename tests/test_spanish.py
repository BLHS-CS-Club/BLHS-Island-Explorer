"""The market: that he has to read, and what happens when he gets it wrong. tests/test_lazy.py looks at who can win it."""
import os
import random
import runpy
import unittest

from tests import pump
from tests.pump import press, tap
from tools import lazy, people


class TheMarket(unittest.TestCase):
    def setUp(self):
        pump.load("spanish")
        import market
        self.market = market
        random.seed(4)

    def begin(self, level, served=True):
        """A market with the first person served, unless a test wants to do that by itself."""
        game = pump.begin(self.market.Market(level))
        self.wait(game, lambda: self.waiting(game))
        self.steps(game, 2)
        if served:
            who = self.waiting(game)[0]
            self.steps(game, 1, tap(game.crates[list(who.wants)[0]]), tap(who))
            self.wait(game, lambda: game.total and self.waiting(game))
        return game

    def steps(self, game, n, *events):
        for i in range(n):
            pump.minigame._step(game, {"h": [], "m": (0, 0), "p": None, "e": list(events) if i == 0 else [], "n": 1})

    def wait(self, game, test, seconds=20):
        for _ in range(seconds * 60):
            if test():
                return
            self.steps(game, 1)
        self.fail("that never happened")

    def waiting(self, game):
        return [p for p in game.places if p and p.bar is not None and p.wants]

    def wrong_crate(self, game, who):
        return next(crate for good, crate in game.crates.items() if good not in who.wants)

    def test_a_round_takes_about_two_minutes_and_everybody_gets_to_the_end(self):
        plays = runpy.run_path(os.path.join(lazy.PLAYS, "spanish.py"))["plays"]
        for level in (1, 2, 3, 4):
            game = self.market.Market(level)
            lazy.play(game, people.Normal(level, plays), 600)
            self.assertTrue(80 < game.time < 140, "year %d takes %d seconds" % (level, game.time))
            self.assertTrue(game.fans)

    def test_somebody_who_does_nothing_gets_no_stars_and_it_still_ends(self):
        for level in (1, 2, 4):
            hungry = set()
            game = pump.play(self.market.Market(level), lambda game: hungry.update(a.bubble[0] for a in game._all if a.bubble))
            self.assertEqual((game.stars, game.happy), (0, 0))
            self.assertIn("¡Tengo hambre!", hungry)

    def test_the_first_one_can_only_go_right(self):
        game = self.begin(1, served=False)
        who = self.waiting(game)[0]
        self.steps(game, 200, tap(self.wrong_crate(game, who)), tap(who))
        self.assertEqual((game.thor.carrying, game.mistakes), ([], 0))
        self.steps(game, 200, tap(game.crates[list(who.wants)[0]]), tap(who))
        self.assertEqual(game.happy, 1)

    def test_running_past_somebody_gives_them_nothing(self):
        game = self.begin(1, served=False)
        who = self.waiting(game)[0]
        crate = game.crates[list(who.wants)[0]]
        self.steps(game, 150, tap(crate))
        self.steps(game, 200, ["click", who.x + 40, 262, []])
        self.assertTrue(who.wants)
        self.steps(game, 60, press("up"))
        self.assertEqual(game.happy, 1)

    def test_the_wrong_thing_sends_them_away_but_not_the_first_time_in_the_first_year(self):
        for level in (1, 2, 3, 4):
            with self.subTest(level=level):
                game = self.begin(level)
                who = self.waiting(game)[0]
                self.steps(game, 1, tap(self.wrong_crate(game, who)), tap(who))
                self.wait(game, lambda: game.mistakes)
                self.steps(game, 90)
                self.assertEqual(who.bubble[1], list(who.wants)[0], "they show him what it was")
                self.assertEqual(who.bar is None, level > 1)
                self.assertEqual(game.happy, 1 if level == 1 else 0)
                self.assertEqual(game.thor.carrying, [])

    def test_he_carries_things_for_one_person_at_a_time(self):
        game = self.begin(1)
        who = self.waiting(game)[0]
        wrong, right = self.wrong_crate(game, who), game.crates[list(who.wants)[0]]
        self.steps(game, 250, tap(wrong), tap(right))
        self.assertEqual([t.good for t in game.thor.carrying], [right.good])

    def test_a_picture_only_comes_with_a_word_thats_new_that_year(self):
        for level in (2, 3, 4):
            game = self.begin(level)
            for _ in range(1500):
                self.steps(game, 1)
                for who in self.waiting(game):
                    if who.shown and not game.mistakes:
                        self.assertTrue(level == 2 and set(who.wants) & set(self.market.NEW[2]), who.words)

    def test_the_start_card_never_covers_him(self):
        for level in (1, 2, 3, 4):
            for seed in range(4):
                random.seed(seed)
                game = self.market.Market(level)
                game._acting = True
                pump.begin(game)
                left = game.me.x
                while game.time < 12:
                    game._hands()
                    game._step(1 / 60)
                    left = min(left, game.me.x)
                self.assertGreater(left, 180)
                self.assertTrue(game.fans)

    def test_somebody_still_pressing_space_when_it_closes_gets_to_the_end(self):
        for level in (1, 2, 3, 4):
            with self.subTest(level=level):
                pump.play(self.market.Market(level), lambda game: [press("space")])

    def test_apples_and_tomatoes_are_never_out_together(self):
        for level in (1, 2, 3, 4) * 10:
            game = pump.begin(self.market.Market(level))
            self.assertFalse({"apple", "tomato"} <= set(game.goods))
            self.assertEqual(len(set(game.goods)), 8)


if __name__ == "__main__":
    unittest.main()
