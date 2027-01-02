"""AAPI Club, years 1 and 2: a move goes through the row and he passes it on, and between the poles only what he takes out counts."""
import random
import unittest

import minigame
from tests import pump

NONE = (0, 0)


def begin(year):
    random.seed(1)
    pump.load("aapi-club")
    game = __import__("island").race(year)
    pump.begin(game)
    return game


def step(game, *events, n=1):
    for i in range(n):
        minigame._step(game, {"h": (), "m": NONE, "p": None, "e": list(events) if i == 0 else [], "n": 1})


def until(game, what, most=60):
    end = game.time + most
    while not what() and game.time < end:
        step(game)
    return bool(what())


def key(name):
    return ["press", name]


class Everybody(unittest.TestCase):
    def test_there_is_no_star_for_somebody_who_only_looks(self):
        for year in (1, 2):
            game = begin(year)
            for _ in range(75 * 60):
                minigame._step(game, {"h": (), "m": NONE, "p": None, "e": [], "n": 2})
            self.assertEqual(0, game.stars or 0, year)


class TheRow(unittest.TestCase):
    def first_clap(self):
        game = begin(1)
        for kind in ("up", "down"):
            self.assertTrue(until(game, lambda: game.teaches == kind and game.first_key, 30))
            step(game, n=30)
            step(game, key(kind))
        until(game, lambda: not game.alone, 5)
        return game

    def the_next(self, game):
        """Waits for the next move that gets to him."""
        self.assertTrue(until(game, lambda: any(m.done is None for m in game.waves), 30))
        return [m for m in game.waves if m.done is None][0]

    def test_whoever_comes_after_him_does_what_he_did_even_when_it_was_wrong(self):
        game = self.first_clap()
        move = self.the_next(game)
        until(game, lambda: game.time >= move.due)
        other = "down" if move.kind == "up" else "up"
        step(game, key(other))
        self.assertEqual(1, game.wrongs)
        after = [k for k in game.kids if k.k > 5 and not k.asleep]
        self.assertTrue(after)
        # the ones right next to him stop to look at him
        self.assertTrue(any(any(kind == other for _, kind in k.todo) for k in after))

    def test_the_right_move_wakes_somebody_every_second_time(self):
        game = self.first_clap()
        awake = game.awake()
        for _ in range(4):
            move = self.the_next(game)
            until(game, lambda: game.time >= move.due)
            step(game, key(move.kind))
            self.assertEqual("right", move.done)
        self.assertGreater(game.awake(), awake)

    def test_a_mouse_may_be_later_than_a_key(self):
        for mouse in (False, True):
            game = self.first_clap()
            move = self.the_next(game)
            if mouse:
                step(game, ["click", 384, 150, []])
                move = self.the_next(game)
            until(game, lambda: game.time >= move.due + 0.42)
            x, y = {"up": (384, 180), "down": (384, 280)}.get(move.kind, (384, 220))
            step(game, ["click", x, y, []] if mouse else key(move.kind))
            self.assertEqual("right" if mouse else "missed", move.done)


class ThePoles(unittest.TestCase):
    def knows_it(self):
        """In, around and out once, that's how it starts."""
        game = begin(2)
        step(game, n=90)
        for name in ("right", "space", "right"):
            step(game, key(name))
            step(game, n=30)
        self.assertTrue(until(game, lambda: game.moves_on, 10))
        return game

    def goes_in(self):
        """He's between the poles and there's still time for a turn."""
        game = self.knows_it()
        to = game.spot + (1 if game.spot % 2 == 0 else 2)
        pair = game.inside(to)
        self.assertTrue(until(game, lambda: game.does_ == "stands" and pair.open() and pair.left() > 1.1, 30))
        step(game, key("right"))
        step(game, n=12)
        self.assertIs(pair, game.inside())
        return game, pair

    def test_only_what_he_takes_out_counts(self):
        game, pair = self.goes_in()
        steps = game.steps
        step(game, key("space"))
        step(game, n=20)
        self.assertGreater(game.bank, 0)
        self.assertEqual(steps, game.steps)
        step(game, key("right"))
        step(game, n=12)
        self.assertGreater(game.steps, steps)
        self.assertEqual(0, game.bank)

    def test_whoever_stays_too_long_gets_his_foot_caught_and_keeps_half_of_it(self):
        game, pair = self.goes_in()
        steps = game.steps
        step(game, key("space"))
        bank = game.bank
        until(game, lambda: game.caught_n, 4)
        self.assertEqual((1, 0), (game.caught_n, game.bank))
        self.assertEqual(steps + bank // 2, game.steps)
        self.assertEqual("ouch", game.does_)

    def test_the_key_in_front_of_him_says_turn_and_then_hop_out(self):
        game, pair = self.goes_in()
        self.assertIn("Turn", game.tip.text)
        until(game, lambda: pair.left() < game.beat * 0.5, 4)
        self.assertIn("Hop out", game.tip.text)
        self.assertEqual(1, pair.light)
        until(game, lambda: not pair.open(), 4)
        step(game)
        self.assertEqual(2, pair.light)

    def test_it_starts_slower_after_a_lost_round(self):
        game = begin(2)
        again = begin(2)
        again.lost_rounds = 2
        again.start()
        self.assertGreater(again.easy, game.easy)

    def test_a_jump_over_the_shut_poles_pays(self):
        game, pair = self.goes_in()
        until(game, lambda: pair.left() < 0.2, 3)
        step(game, key("up"))
        until(game, lambda: game.does_ == "apart", 1)
        self.assertEqual((1, 0), (pair.jumps, game.caught_n))
        self.assertGreaterEqual(game.bank, 3)

    def test_a_bump_is_for_free_and_ten_of_them_are_not(self):
        game = self.knows_it()
        game.steps = 30
        game.bump()
        self.assertEqual(30, game.steps)
        for _ in range(9):
            game.bump()
        self.assertEqual(0, game.steps)

    def test_the_first_star_stays_his_but_not_when_he_presses_everything(self):
        game = self.knows_it()
        game.steps = 44
        game.told()
        for _ in range(3):
            game.bump()
        self.assertEqual(40, game.steps)
        for _ in range(6):
            game.bump()
        self.assertEqual(0, game.steps)

    def test_shut_poles_dont_let_anybody_in(self):
        game = self.knows_it()
        spot = game.spot
        pair = game.inside(spot + 1)
        self.assertTrue(until(game, lambda: game.does_ == "stands" and not pair.open(), 30))
        step(game, key("right"))
        self.assertEqual((spot, "sits"), (game.spot, game.does_))


if __name__ == "__main__":
    unittest.main()
