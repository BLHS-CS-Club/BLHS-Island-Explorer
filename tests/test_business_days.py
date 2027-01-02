"""Business, years 1 and 2: chips that go off like a train, and lunch on a ladder."""
import random
import unittest

import minigame
from tests import pump

GAMES = {1: ("chips", "Chips"), 2: ("ladder", "Ladder")}


def day(year, seed=2):
    pump.load("business")
    random.seed(seed)
    name, game = GAMES[year]
    return pump.begin(getattr(__import__(name), game)(year))


def step(game, seconds=1 / 60, *held):
    for i in range(max(1, round(seconds * 60))):
        minigame._step(game, {"h": held, "m": (0, 0), "p": None, "e": [], "n": 1})


def until(game, test, most=30):
    """Lets the game go on until that's true, and says if it ever was."""
    for i in range(int(most * 60)):
        if test():
            return True
        step(game)
    return test()


def slides(game, bags):
    """Space goes down, and up again when he has that many bags on his arm."""
    game.press("space")
    for i in range(240):
        if len(game.arm) >= bags:
            break
        step(game, 1 / 60, "space")
    step(game)


class Chips(unittest.TestCase):
    def sold(self):
        """The first one has his bag, and the day begins."""
        game = day(1)
        self.assertTrue(until(game, lambda: game.waiting(1)))
        slides(game, 1)
        self.assertTrue(until(game, lambda: game.clock is not None, 8))
        return game

    def test_one_long_press_is_a_bag_for_everybody(self):
        game = self.sold()
        self.assertTrue(until(game, lambda: len(game.waiting(1)) >= 3))
        step(game, 1.5)
        them = [who for who in game.waiting(1) if who.x < 560]
        slides(game, len(them))
        self.assertEqual([], game.arm)
        self.assertTrue(until(game, lambda: not [who for who in them if who in game.lines[1]], 6))
        self.assertEqual(0, game.eaten)

    def test_the_first_press_is_one_bag_no_matter_how_long(self):
        game = day(1)
        until(game, lambda: game.waiting(1))
        game.press("space")
        step(game, 1.5, "space")
        self.assertEqual(1, len(game.arm))
        self.assertEqual(4, len(game.stock))

    def test_the_first_five_get_his_five_bags_and_their_money_buys_a_box(self):
        game = self.sold()
        until(game, lambda: len(game.waiting(1)) == 4)
        step(game, 1.5)
        slides(game, 4)
        self.assertEqual([], game.stock)
        self.assertTrue(until(game, lambda: game.count == 5, 6))
        self.assertEqual(0, game.eaten)
        self.assertTrue(until(game, lambda: [who for who in game.lines[1] if who.sells == "crate_chips"], 6))
        self.assertTrue(until(game, lambda: game.score == 7, 6), game.score)
        # he has nothing left, so all he can send is the money
        slides(game, 1)
        self.assertTrue(until(game, lambda: game.stock is None, 6))
        self.assertLess(game.score, 7)
        self.assertTrue(until(game, lambda: len(game.waiting(1)) > 1, 12))
        slides(game, 6)
        self.assertTrue(until(game, lambda: game.count > 5, 8))

    def test_a_tap_too_many_says_why_nothing_slides(self):
        """Somebody who walks up and gets a bag already isn't nobody."""
        game = day(1)
        until(game, lambda: game.waiting(1))
        slides(game, 1)
        step(game, 0.1)
        for says in "One bag for each person", "More people are coming":
            self.assertEqual(says, game.why_not())
            game.press("space")
            self.assertEqual((4, []), (len(game.stock), game.arm))
            self.assertTrue(until(game, lambda: game.clock and not game.lines[1], 10))

    def test_without_bags_space_only_says_so(self):
        game = self.sold()
        for bag in game.stock:
            bag.remove()
        game.stock = []
        game.press("space")
        self.assertEqual([], game.arm)
        step(game, 1)
        self.assertEqual([], game.out)

    def test_nobody_has_to_buy_the_box(self):
        game = self.sold()
        self.assertTrue(until(game, lambda: game.stock is None, 60))
        self.assertGreaterEqual(game.score, 0)

    def test_the_gull_eats_what_nobody_wanted(self):
        game = self.sold()
        game.builds("crate_chips")
        game.builds("counter")
        game.press("down")
        slides(game, 3)
        self.assertTrue(until(game, lambda: game.eaten == 3, 8), game.eaten)

    def test_money_rolls_off_when_he_is_at_another_counter(self):
        game, fell = self.sold(), []
        away = game.rolls_away

        def rolls_away(coin):
            fell.append(coin)
            return away(coin)

        game.rolls_away = rolls_away
        game.builds("counter")
        self.assertTrue(until(game, lambda: game.waiting(1)))
        slides(game, 1)
        game.press("down")
        step(game, 8)
        self.assertTrue(fell)

    def test_whoever_lost_his_bag_to_the_gull_still_gets_one(self):
        game = self.sold()
        who = game.comes(1, "chips", 900, fast=0)      # so far away that no bag gets to him
        slides(game, 1)
        self.assertTrue(until(game, lambda: game.eaten == 1, 4))
        self.assertIn(who, game.waiting(1))

    def test_a_bag_gets_to_everybody_who_stands_in_line(self):
        game, far, most = self.sold(), 0, 0
        from chips import END
        for i in range(70):
            step(game, 1)
            was = {id(who): who.x for line in game.lines for who in line}
            step(game)
            stands = [who for line in game.lines for who in line if was.get(id(who)) == who.x]
            far, most = max([far] + [who.x for who in stands]), max(most, len(stands))
        self.assertGreater(most, 10)
        self.assertLess(far, END + 14)

    def test_he_can_read_what_both_of_them_sell(self):
        game = self.sold()
        game.builds("counter")
        game.run(game.offer(("poster", 10), ("cocoa_machine", 10)))
        step(game, 4)
        them = [who for line in game.lines for who in line if who.sells]
        self.assertEqual([1, 2], sorted(who.row for who in them))      # the line on top is in front of the counter in the back
        self.assertGreater(abs(them[0].x - them[1].x), 100)


class Ladder(unittest.TestCase):
    def setUp(self):
        pump.load("business")

    def stands(self, game, x, board=2):
        game.board, game.ladder.x, game.speed = board, x, 0

    def sold(self, seed=2):
        """The first two have their chips and their shirt, and lunch begins."""
        from ladder import PLACES
        game = day(2, seed)
        for what in ("chips", "white_shirt"):
            self.assertTrue(until(game, lambda: game.first and not game.first.served and game.first in game.line))
            self.assertIsNone(game.clock)
            step(game, 1)
            who = game.first
            place, board = next(at for at, row in game.shelf.items() if row and row.what == what)
            self.stands(game, PLACES[place], board)
            game.press("space")
            self.assertEqual([what], [thing.what for thing in game.arm])
            step(game, 0.2)
            self.stands(game, who.x)
            game.press("space")
            self.assertTrue(until(game, lambda: who.served, 8))
        self.assertTrue(until(game, lambda: game.clock is not None, 8))
        step(game, 1)
        game.line, game.arm, game.score = [None] * 5, [], 50
        return game

    def row(self, game, what):
        return next(row for row in game.shelf.values() if row and row.what == what)

    def test_a_drop_that_nobody_wanted_costs_money(self):
        from ladder import LAMPS, PLACES
        game = self.sold()
        game.takes(self.row(game, "hoodie"))
        lamp = next(iter(LAMPS))
        self.stands(game, PLACES[lamp[0]], lamp[1])
        game.press("space")                            # the first time he keeps it and hears why
        step(game, 1)
        self.assertEqual((1, 50), (len(game.arm), game.score))
        game.press("space")
        self.assertEqual([], game.arm)
        self.assertTrue(until(game, lambda: game.score == 44, 3), game.score)

    def test_three_is_all_he_can_carry(self):
        game = self.sold()
        chips, hoodie, shirt = (self.row(game, what) for what in ("chips", "hoodie", "white_shirt"))
        for row in (chips, chips, hoodie):
            game.takes(row)
        game.takes(chips)                              # this is where one of them belongs, so it goes back
        self.assertEqual(["chips", "hoodie"], sorted(thing.what for thing in game.arm))
        self.assertEqual(50, game.score)
        game.takes(chips)
        game.takes(shirt)                              # no room for a fourth one, and the first time that's free
        step(game, 1)
        self.assertEqual((["chips", "chips", "hoodie"], 50), (sorted(thing.what for thing in game.arm), game.score))
        game.takes(shirt)
        self.assertEqual(2, len(game.arm))
        self.assertNotIn("white_shirt", [thing.what for thing in game.arm])
        self.assertTrue(until(game, lambda: game.score == 44, 3), game.score)

    def test_with_full_arms_he_lets_go_when_he_rolls(self):
        from ladder import PLACES
        game = self.sold()
        for what in ("chips", "chips", "hoodie"):
            game.takes(self.row(game, what))
        self.stands(game, PLACES[0])
        game.speed = 200
        game.press("space")                            # the first time he only hears about it
        self.assertEqual((3, 50), (len(game.arm), game.score))
        game.press("space")
        self.assertEqual(2, len(game.arm))
        self.assertTrue(until(game, lambda: game.score == 44, 3), game.score)

    def test_one_click_does_all_of_it(self):
        from ladder import BOARDS, PLACES
        game = self.sold()
        game.click(PLACES[0], BOARDS[0] - 14, None)
        self.assertTrue(until(game, lambda: game.arm, 3))
        who = game.comes(3, game.arm[0].what)
        step(game, 0.5)
        game.click(who.x, 275, None)
        self.assertTrue(until(game, lambda: who.served, 3))

    def test_what_lies_next_to_the_chips_sells_too(self):
        more = 0
        for seed in range(8):
            game = self.sold(seed)
            game.puts((1, 2), "hoodie")
            game.run(game.goes_along(game.comes(3, "chips"), (0, 2)))
            more += bool(until(game, lambda: game.score == 80, 2))
        self.assertTrue(3 <= more, more)

    def test_a_crate_only_goes_where_nothing_is(self):
        from ladder import LAMPS
        game = self.sold()
        for place in list(game.shelf) + list(LAMPS) + [game.cat.place]:
            self.assertFalse(game.is_free(place), place)
        self.assertTrue([1 for c in range(6) for b in range(3) if game.is_free((c, b))])

    def test_every_crate_he_leaves_gets_a_place_of_its_own(self):
        """One is in his hands and two are on the floor when the time runs out."""
        for seed in range(5):
            game = self.sold(seed)
            game.run(game.truck())
            step(game, 2)
            self.stands(game, game.crates[0].x)
            game.press("space")
            self.assertEqual([2, 1], [len(game.crates), len(game.arm)])
            self.assertTrue(until(game, lambda: not game.crates, 18))
            step(game, 1)
            self.assertEqual(9, len([row for row in game.shelf.values() if row]))
            for what in ("hoodie", "beanie", "black_shirt"):
                self.assertTrue(self.row(game, what))


if __name__ == "__main__":
    unittest.main()
