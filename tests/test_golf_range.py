"""Golf, year 2: the ring goes as far as he holds, a short one rolls the rest, and the cart gets away from nobody who looks at her lamps."""
import os
import random
import unittest

import minigame
from tests import pump


def begin(alone=True):
    """The range. alone is one where nothing happens by itself."""
    random.seed(3)
    pump.load("golf", next(r for r in pump.ROOTS if os.path.isdir(os.path.join(r, "golf"))))
    game = __import__("island").match(2)
    if alone:
        game.play = lambda: iter((999,))
    pump.begin(game)
    if alone:
        game.somebody_else = lambda: None
    return game


def wait(game, seconds, *keys):
    """Lets some time go by with these keys held down."""
    for step in range(round(seconds * 60)):
        minigame._step(game, {"h": keys, "m": (0, 0), "p": None, "e": [], "n": 1})


def points(game, x, seconds):
    """Moves the mouse there and waits."""
    for step in range(round(seconds * 60)):
        minigame._step(game, {"h": (), "m": (0, 0), "p": (x + (1 if step == 1 else 0), 200, False), "e": [], "n": 1})


def hits(game, x, seconds):
    """Puts the ring there, holds Space that long and waits until the ball lies still."""
    game.rx = x
    wait(game, seconds, "space")
    wait(game, 1.9)


def stand(game):
    for one in game.boards:
        game.run(game.stands_up(one))
    wait(game, 0.3)


class HowFar(unittest.TestCase):
    def test_pointing_a_bit_beside_it_is_good_enough(self):
        game = begin()
        game.marks = lambda: [300]
        points(game, 322, 1)
        self.assertLess(abs(game.rx - 300), 3)
        points(game, 380, 1)
        self.assertLess(abs(game.rx - 380), 3)

    def test_the_longer_he_holds_the_farther_it_goes(self):
        begin()
        import range as r
        top = r.held_for(r.LONG) + 0.3                          # a bit later it starts again
        far = [r.ring_at(top * n / 40) for n in range(41)]
        self.assertEqual(far, sorted(far))
        self.assertEqual((far[0], far[-1]), (r.SHORT, r.LONG))
        for yards in (r.FIRST, r.MIDDLE, r.LAST):
            self.assertAlmostEqual(r.ring_at(r.held_for(yards)), yards, delta=0.1)

    def test_a_short_one_a_middle_one_and_a_far_one_need_three_clubs(self):
        game = begin()
        import range as r
        self.assertEqual([game.club_for(y) for y in (r.FIRST, r.MIDDLE, r.LAST)], ["wedge", "iron", "DRIVER"])


class TheSigns(unittest.TestCase):
    def test_the_shortest_tap_says_too_short_and_a_short_hold_hits_the_first_sign(self):
        game = begin()
        hits(game, game.boards[1].x, 0.03)
        self.assertEqual((game.hits, game.says.text), (0, "Too short"))
        for seconds in (0.15, 0.3, 0.45):                       # he has that much time to let go
            game = begin()
            hits(game, game.boards[1].x, seconds)
            self.assertEqual(game.hits, 1, seconds)

    def test_every_sign_can_be_hit_and_gets_up_again(self):
        import range as r
        for n in range(6):
            game = begin()
            game.chapter("signs")                               # before that there's only one sign at a time
            stand(game)
            hits(game, game.boards[n].x, r.held_for(game.boards[n].yards) + r.LATE)
            self.assertEqual(game.hits, 1, "sign %d" % n)
            self.assertGreater(game.boards[n].down, 0)
            wait(game, 3)
            self.assertEqual(game.boards[n].down, 0)

    def test_every_sign_that_counts_also_looks_like_it_stands(self):
        """He hits the last one of the lesson, and right then all six get up."""
        game = begin(alone=False)
        import range as r
        game.somebody_else = lambda: None
        for n in (1, 0, 2):
            while game.boards[n].down:
                wait(game, 0.05)
            hits(game, game.boards[n].x, r.held_for(game.boards[n].yards) + r.LATE)
        self.assertEqual((game.hits, game.part), (3, "signs"))
        self.assertEqual([(one.picture, one.down) for one in game.boards], [(one.look % 0, 0) for one in game.boards])

    def test_a_ball_that_hits_nothing_counts_nothing_and_stays_there(self):
        game = begin()
        hits(game, 480, 0.3)
        self.assertEqual((game.hits, len(game.lying)), (0, 1))

    def test_three_in_a_row_make_the_next_one_gold_and_that_one_counts_three(self):
        game = begin()
        import range as r
        for n in range(3):
            stand(game)
            hits(game, game.boards[1].x, r.held_for(r.FIRST) + r.LATE)
        self.assertEqual(game.hits, 3)
        self.assertTrue(game.gold)
        stand(game)
        hits(game, game.boards[1].x, r.held_for(r.FIRST) + r.LATE)
        self.assertEqual(game.hits, 6)
        self.assertFalse(game.gold)

    def test_there_are_only_five_balls(self):
        game = begin()
        for n in range(24):
            wait(game, 0.05, "space")
            wait(game, 0.2)
        self.assertLessEqual(game.swings, 10)


class TheCart(unittest.TestCase):
    def comes(self, size, x, yards, part):
        game = begin()
        for one in game.boards:                                 # they lie flat when she comes
            one.down = 99999
        game.chapter(part, "Hit the cart")
        game.bring(size)
        game.way.leg(game.now, 60, x, x + 1, yards)
        return game

    def test_a_ball_goes_where_she_is(self):
        import range as r
        for size, yards in (("l", r.FIRST), ("m", r.MIDDLE), ("s", r.LAST)):
            game = self.comes(size, 300, yards, "far")
            hits(game, 300, r.held_for(yards) + r.LATE)
            self.assertEqual(game.hits, 1, size)

    def test_the_umbrella_only_lets_a_short_one_through(self):
        import range as r
        # under there the ring waits 0.35 longer before it goes up, so a slow tap is fine too
        for seconds, got in ((r.held_for(r.FIRST) + r.LATE + 0.35, 0), (0.03, 1), (0.3, 1)):
            game = self.comes("l", 300, r.FIRST, "umbrella")
            game.shade = minigame.Actor("y2_umbrella")
            game.cart.attach(game.shade, 0, -120)
            game.covered = [(0, 99)]
            hits(game, 300, seconds)
            self.assertEqual(game.hits, got)

    def test_she_eats_the_balls_that_lie_there(self):
        import range as r
        game = begin()
        many = len(game.heaps)
        game.bring("l")
        game.way.leg(game.now, 4, 560, 60, r.FIRST)
        wait(game, 4)
        self.assertLess(len(game.heaps), many)


class TheWholeMorning(unittest.TestCase):
    def test_nobody_presses_anything_and_it_still_ends_without_a_star(self):
        game = begin(alone=False)
        wait(game, 135)                                         # the lesson waits for him longer than for somebody who plays
        self.assertTrue(game.over)
        self.assertEqual((game.hits, game.stars), (0, 0))

    def test_only_what_shines_counts_and_it_falls_off_after_two(self):
        game = begin(alone=False)
        while game.part != "smash":
            wait(game, 0.5)
        parts = len(game.spots)
        for n in range(3):
            game.rx = game.front.x + game.shines.off[0] + 90 * (-1 if game.shines.off[0] > 0 else 1)
            wait(game, 0.05, "space")
            wait(game, 0.3)
        self.assertEqual(game.hits, 0)
        for n in range(2):
            game.rx = game.front.x + game.shines.off[0]
            wait(game, 0.05, "space")
            wait(game, 0.3)
        self.assertEqual((game.hits, len(game.spots)), (2, parts - 1))

    def test_nothing_of_mine_has_a_name_the_game_uses_for_something_else(self):
        game = begin()
        mine = {name for name in vars(type(game)) if not name.startswith("__")}
        theirs = {name for name in dir(minigame.Game) if not name.startswith("_")}
        allowed = {"start", "play", "update", "demo", "arrows_by", "title", "how", "controls", "scene", "instruments", "goals", "first_star", "moves", "sign", "sounds_like"}
        self.assertEqual(mine & theirs - allowed, set())


if __name__ == "__main__":
    unittest.main()
