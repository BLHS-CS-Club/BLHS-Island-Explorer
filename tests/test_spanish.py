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

    def test_they_only_leave_when_he_brings_the_wrong_thing_twice(self):
        for level in (1, 2, 3, 4):
            with self.subTest(level=level):
                game = self.begin(level)
                who = self.waiting(game)[0]
                for wrong in (1, 2):
                    self.steps(game, 1, tap(self.wrong_crate(game, who)), tap(who))
                    self.wait(game, lambda: game.mistakes == wrong)
                    self.steps(game, 90)
                    self.assertEqual(who.bubble[1], list(who.wants)[0], "they show him what it was")
                    self.assertEqual(who.bar is None, wrong == 2)
                    self.assertEqual(game.happy, 1 if wrong == 1 else 0)
                    self.assertEqual(game.thor.carrying, [])

    def test_the_cat_can_be_the_one_who_gets_him_the_star(self):
        game = self.begin(1)
        game.happy = game.need[0] + 1
        game.show_goal()
        self.assertEqual(game._done, [1])

    def test_the_first_star_takes_fewer_people_after_a_lost_round(self):
        for level in (1, 2, 3, 4):
            needs = []
            for lost in (0, 1, 2, 3):
                game = self.market.Market(level)
                game._easier(lost)
                self.assertIn(str(game.need[0]), game.goals[0])
                needs.append(game.need[0])
            self.assertTrue(needs[0] > needs[1] >= needs[2] == needs[3], needs)

    def test_the_key_he_needs_is_always_next_to_him_at_the_start(self):
        game = self.begin(1, served=False)
        who = self.waiting(game)[0]
        self.assertIn("Get it", game.tip.text)
        self.steps(game, 200, ["click", game.crates[list(who.wants)[0]].x, 262, []])
        # somebody who clicks gets told to click, and somebody who uses the keys gets the key
        self.assertEqual(game.tip.text, "[click] Pick up")
        self.steps(game, 2, press("space"))
        self.assertIn("Bring it", game.tip.text)
        self.steps(game, 200, ["click", who.x, 262, []])
        self.assertEqual(game.tip.text, "[click] Hand over")
        self.steps(game, 2, press("right"))
        self.assertEqual(game.tip.text, "[up] Hand over")
        self.steps(game, 2, tap(who))
        self.assertEqual(game.tip.text, "")

    def test_a_line_at_the_top_leaves_but_never_takes_a_newer_one_along(self):
        game = self.begin(1, served=False)
        lines = []
        real = game._fx
        game._fx = lambda *what: (lines.append(what[1]) if what[0] == "call" else None, real(*what))[1]
        game.tell("one", seconds=1)
        self.steps(game, 120)
        game.tell("two", seconds=3)
        self.steps(game, 90)
        self.assertEqual(lines, ["one", "two"])
        self.steps(game, 240)
        self.assertEqual(lines, ["one", "two", None])

    def test_the_gull_makes_him_run_but_never_away_from_who_wants_it(self):
        game = self.begin(3)
        who = self.waiting(game)[0]
        good = list(who.wants)[0]
        game.thor.lift(self.market.Actor(good, 0, 0, good=good))
        game.bird = self.market.Actor("gull", -30, 230)
        game.thor.x = who.x
        self.assertNotIn("Run", " ".join(game.next_key()))
        game.bird.x = 200
        self.assertEqual(game.next_key(), ("up", "Hand over"))
        who.shown = False
        game.places = [who if p is who else None for p in game.places]
        game.thor.x = 400 if who.x < 320 else 240
        way = game.next_key()[0]
        for x in (340, 320, 300):
            if abs(x - who.x) > self.market.REACH:
                game.thor.x = x
                self.assertEqual(game.next_key(), (way, "Run away"))

    def test_with_food_nobody_wants_he_reads_where_the_right_crate_is(self):
        game = self.begin(3)
        game.learning, game.picked, game.handed = False, 9, 9
        who = next(p for p in self.waiting(game) if p.shown)
        game.places = [who if p is who else None for p in game.places]
        wrong, right = self.wrong_crate(game, who), game.crates[list(who.wants)[0]]
        game.thor.lift(self.market.Actor(wrong.good, 0, 0, good=wrong.good))
        game.at, game.still = None, 0
        game.thor.x = 320 if abs(right.x - 320) > 20 else 400
        self.assertEqual(game.next_key(), ("right" if right.x > game.thor.x else "left", "Get it"))

    def test_asking_with_empty_hands_gets_a_picture(self):
        for level in (3, 4):
            game = self.begin(level)
            self.wait(game, lambda: [p for p in self.waiting(game) if not p.shown], 90)
            who = [p for p in self.waiting(game) if not p.shown][0]
            game.offer(who)
            self.assertTrue(who.shown)
            self.assertEqual(who.bubble[1], list(who.wants)[0])

    def test_he_carries_things_for_one_person_at_a_time(self):
        game = self.begin(1)
        who = self.waiting(game)[0]
        wrong, right = self.wrong_crate(game, who), game.crates[list(who.wants)[0]]
        self.steps(game, 250, tap(wrong), tap(right))
        self.assertEqual([t.good for t in game.thor.carrying], [right.good])

    def test_the_first_ones_show_a_picture_and_later_they_wait_with_it(self):
        for level in (3, 4):
            game = self.begin(level)
            self.assertTrue(self.waiting(game)[0].shown)
            self.wait(game, lambda: [p for p in self.waiting(game) if not p.shown], 90)
            who = [p for p in self.waiting(game) if not p.shown][0]
            self.wait(game, lambda: who.shown, self.market.EASIER[level] + 1)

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
