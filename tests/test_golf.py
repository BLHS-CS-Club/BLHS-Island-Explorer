"""Golf: every hole can be played, the cart plays fair, the green tips to where he stands, and there's always one club that gets past the tree."""
import math
import os
import random
import unittest

import minigame
from tests import pump


def begin(year, alone=False):
    """The game of a year. alone is one where nothing happens by itself."""
    random.seed(3)
    pump.load("golf", next(r for r in pump.ROOTS if os.path.isdir(os.path.join(r, "golf"))))
    game = __import__("island").match(year)
    if alone:
        game.play = lambda: iter((999,))
    pump.begin(game)
    return game


def wait(game, seconds, **hands):
    """Lets some time go by, with the keys and the mouse the way hands says."""
    for step in range(round(seconds * 60)):
        minigame._step(game, dict({"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}, **hands))


def until(game, test, seconds=6, **hands):
    for step in range(round(seconds * 60)):
        if test():
            return True
        wait(game, 1 / 60, **hands)
    return bool(test())


class Golf(unittest.TestCase):
    def test_nothing_goes_wrong_before_somebody_does_something(self):
        for year in (1, 2, 3, 4):
            game = begin(year)
            wait(game, 40)
            self.assertFalse(game.over, year)
            self.assertIsNone(game.clock, year)
            self.assertEqual(0, game.score, year)


class TheNineHoles(unittest.TestCase):
    """Year 1. How a ball flies is in flight.py, and nine.py is the match around it."""

    def at(self, n):
        """The game with hole n in front of him."""
        game = begin(1, alone=True)
        if n > 2:
            game.build((n - 1) // 2)
        game.tee_up(n)
        until(game, lambda: game.state == "aim")
        return game

    def hits(self, game, *how):
        """He hits it like that, or the way that would work, and it lies still again."""
        game.early = how or game.good_hit()
        until(game, lambda: game.state == "fly")
        return until(game, lambda: game.state == "aim" or game.finished, 14)

    def test_there_are_nine_and_all_of_them_start_and_end_on_something(self):
        nine = __import__("nine")
        self.assertEqual(list(range(1, 10)), sorted(nine.HOLES))
        for n, hole in nine.HOLES.items():
            for x in (hole["tee"], hole["cup"]):
                on = any(a <= x <= b for a, b, high in nine.GROUND[hole["place"]])
                self.assertTrue(on or "mouth" in hole or "falls" in hole, (n, x))

    def test_every_hole_can_be_done(self):
        for n in range(1, 9):
            game = self.at(n)
            while not game.finished:
                self.assertTrue(self.hits(game), n)
            self.assertLess(game.count, 5, n)

    def test_a_press_in_the_air_drops_the_ball_right_there(self):
        flight, nine = __import__("flight"), __import__("nine")
        hole = dict(nine.HOLES[1], cup=446, ground=nine.GROUND["bay"])
        for press in (False, True):
            ball, happened = flight.Flight(hole, 90, 214, 450, -380, 0), []
            for step in range(400):
                if press and ball.x > 435:
                    ball.drop()
                    press = None
                happened.append(ball.step(1 / 60))
                if "in" in happened or "wet" in happened or "rest" in happened:
                    break
            self.assertEqual(press is None, "in" in happened, happened)

    def test_they_move_the_start_of_hole_2_back(self):
        nine = __import__("nine")
        self.assertGreater(self.at(2).hole["tee"], nine.HOLES[2]["tee"] + 50)

    def test_a_ball_wakes_the_sheep_and_it_gets_off_the_hole(self):
        game = self.at(3)
        lies = game.sheep.x
        self.hits(game)
        wait(game, 2)
        self.assertGreater(abs(game.sheep.x - lies), 30)

    def test_water_costs_one_more(self):
        game = self.at(1)
        self.hits(game, 45, 0.2)
        self.assertEqual(2, game.hits())
        self.assertEqual("aim", game.state)

    def drop_at(self, off, lost=0):
        """A ball over hole 2, and he presses when it's that far away from the hole."""
        game = self.at(2)
        game._easier(lost)
        game.tee_up(2)
        until(game, lambda: game.state == "aim")
        game.early = 45, 0.95
        until(game, lambda: game.state == "fly" and game.flight.x < game.flight.cup() + off, 10)
        game.press("space")
        until(game, lambda: game.state != "fly", 10)
        return game.finished or game.ball.alpha == 0 and game.count == 1

    def test_a_press_close_to_the_hole_gets_it_in_and_one_far_away_doesnt(self):
        self.assertTrue(self.drop_at(35))
        self.assertFalse(self.drop_at(150))
        self.assertTrue(self.drop_at(60, lost=2))

    def test_the_key_hangs_there_when_he_needs_it(self):
        game = self.at(2)
        self.assertEqual(("[space] Hold", True), (game.tip.text, game.tip.now))
        game.early = 45, 0.95
        until(game, lambda: game.state == "fly" and game.flight.calm)
        self.assertEqual(("Drop it", False), (game.tip.text[8:], game.tip.now))
        until(game, lambda: game.flight.over_it())
        self.assertTrue(game.tip.now)

    def test_the_line_says_hit_it_first_and_drop_it_only_in_the_air(self):
        for keys, first, then in ((True, "Hit it back: hold Space, then let go", "Press Space when it's over the hole"),
                                  (False, "Hit it back: pull the mouse, then let go", "Click when it's over the hole")):
            game, lines = self.at(2), []
            game.tell = lambda line, *more: lines.append(line)
            game.card, game.keys = [1], keys
            game.top_line()
            self.hits(game, 45, 0.3)
            self.assertEqual([first, then], lines[:2])

    def test_with_the_mouse_a_sign_and_a_hand_show_how_to_pull(self):
        game = self.at(2)
        game.card, game.keys, game.idle = [1], False, 0
        wait(game, 1.2)
        self.assertEqual("[mouse] Pull back", game.tip.text)
        self.assertTrue(game.paw)
        wait(game, 14)                                  # he can take his time in the first two holes
        self.assertEqual("aim", game.state)

    def test_after_a_lost_round_the_first_star_is_cheaper(self):
        game = begin(1, alone=True)
        first = game.stars_cost()
        game._easier(2)
        self.assertGreater(game.stars_cost()[0], first[0])
        self.assertEqual(first[1:], game.stars_cost()[1:])
        game.card = [4] * 9
        game.ends()
        self.assertIn("You needed %d or less. Next time %d is enough." % (first[0] + 6, first[0] + 9), game._end["lines"])

    def test_after_four_hits_he_picks_it_up_and_that_counts_as_five(self):
        game = self.at(1)
        for n in range(4):
            self.assertFalse(game.finished)
            self.hits(game, 80, 0.05)
        self.assertTrue(until(game, lambda: game.finished, 5))
        self.assertEqual(5, game.count)

    def test_he_sees_the_evening_coming(self):
        game, said = begin(1), []
        host = game.watch[0].__class__
        say = host.say
        host.say = lambda one, text, *more, **others: (said.append(text), say(one, text, *more, **others))[1]
        try:
            until(game, lambda: game.state == "aim")
            self.assertIsNone(game.clock)                      # the first two holes have no clock
            self.hits(game)
            self.assertTrue(until(game, lambda: game.clock, 60))
            self.assertTrue(until(game, lambda: game.night, 90))
            self.assertTrue(until(game, lambda: len(game.card) == 8, 60))
        finally:
            host.say = say
        self.assertEqual(1, len([text for text in said if str(text).startswith("It gets dark in")]))
        self.assertTrue([text for text in said if "at zero" in str(text)])

    def test_who_is_slow_on_the_first_two_holes_still_has_a_whole_evening(self):
        game = begin(1)
        for n in (1, 2):
            self.assertTrue(until(game, lambda: game.n == n and game.state == "aim", 9))
            for look in range(3):                              # he looks around for a long time, but he's still there
                wait(game, 15)
                game.idle = 0
            self.hits(game)
        self.assertTrue(until(game, lambda: game.clock, 9))
        self.assertGreater(game.time, 90)
        self.assertGreater(game.clock, 58)
        # now seven seconds of looking before every hit, and there is still a star in it
        while not game.night:
            wait(game, 7)
            if game.state == "aim" and not game.night:
                self.hits(game)
        self.assertTrue(until(game, lambda: len(game.card) == 8, 30))
        self.assertLess(sum(game.card), game.stars_cost()[0] - 4)

    def test_whoever_does_nothing_gets_to_the_end_and_wins_nothing(self):
        game = begin(1)
        self.assertTrue(until(game, lambda: game.over, 260))
        self.assertGreater(sum(game.card), 25)
        self.assertEqual(9, len(game.card))


class TheDrivingRange(unittest.TestCase):
    """Year 2. The ring shows where the ball comes down, and it waits on every lawn."""

    def hit(self, game, seconds):
        """Holds Space for so long, and lets the ball come down."""
        minigame._step(game, {"h": ("space",), "m": (0, 0), "p": None, "e": [pump.press("space")], "n": 1})
        wait(game, seconds, h=("space",))
        wait(game, 1.5)

    def test_holding_longer_goes_farther_and_the_ring_waits_on_the_lawns(self):
        import range as golf
        for lawn in (golf.FIRST, golf.MIDDLE, golf.LAST):
            middle = golf.held_for(lawn)
            for off in (-0.15, 0, 0.15):
                self.assertEqual(lawn, round(golf.ring_at(middle + off), 3))
        self.assertLess(golf.ring_at(0.02), golf.FIRST)
        self.assertEqual(golf.LONG, golf.ring_at(golf.held_for(golf.LONG) + 0.1))

    def test_the_first_sign_falls_when_he_lets_go_on_the_gold_ring(self):
        import range as golf
        game = begin(2, alone=True)
        self.assertIn("Hold", game.tip.text)
        minigame._step(game, {"h": ("space",), "m": (0, 0), "p": None, "e": [pump.press("space")], "n": 1})
        wait(game, golf.held_for(golf.FIRST), h=("space",))
        self.assertIn("Let go", game.tip.text)
        wait(game, 1.5)
        self.assertEqual(1, game.score)

    def test_a_ball_that_misses_says_what_was_off(self):
        game = begin(2, alone=True)
        game.part = "signs"
        self.assertEqual("Too far", game.what_was_off(312, 98))
        self.assertEqual("Too far left", game.what_was_off(200, 50))
        game.boards[1].down, game.boards[4].down = 9, 0
        self.assertEqual("Too short", game.what_was_off(300, 98))

    def test_the_light_is_where_a_ball_meets_the_cart(self):
        import range as golf
        game = begin(2, alone=True)
        game.chapter("far")
        game.bring("s")
        game.drive(540, golf.LAST, (200, 64), (430, 64))
        wait(game, 1)
        game.rx = game.light.x
        self.assertTrue(game.meets(game.rx, golf.LAST))
        x = game.light.x
        wait(game, golf.air(golf.LAST))
        self.assertLess(abs(game.cart.x - x), 4)


class TheSecondDay(unittest.TestCase):
    def rolls(self):
        game = begin(4, alone=True)
        game.part, game.rolling, game.v = "ride", True, 3
        return game

    def test_the_bright_key_shows_the_way_back_to_the_light_grass(self):
        game = self.rolls()
        game.x = 150
        wait(game, 0.4)
        left, right = game.keys
        self.assertEqual("[left] Lean", left.text)
        self.assertTrue(left.now)
        self.assertFalse(right.now)

    def test_nobody_lies_still_while_he_learns_it(self):
        game = self.rolls()
        while game.z < 19:
            wait(game, 0.1)
            game.x = 240
            self.assertTrue(game.rolling)

    def test_a_bit_beside_the_light_grass_still_counts(self):
        game = self.rolls()
        game.x = game.wide + 10
        wait(game, 1 / 60)
        self.assertTrue(game.on)

    def test_a_bit_late_still_counts_and_the_same_number_only_counts_once(self):
        import putt
        game = self.rolls()
        game.part, game.first, game.steps, game.used, game.went = "edge", game.time - 0.5, 0.0, [], 0
        game.changes(1)
        game.changes(-1)
        self.assertEqual((1, 1), (game.steps, game.went))
        game.first -= putt.BEAT
        game.changes(-1)
        self.assertEqual(2, game.steps)

    def test_the_light_way_of_hole_17_bends_more_until_somebody_loses(self):
        import island
        import putt
        most = []
        for lost in (0, 1, 2):
            game = island.match(4)
            game._easier(lost)
            pump.begin(game)
            game.sets(putt.HOLES[1])
            most.append(max(abs(x) for x in game.curve))
        self.assertGreater(most[0], most[1] + 45)
        self.assertGreater(most[1], most[2] + 10)
        self.assertLess(most[0], 300)

    def test_leaning_all_the_time_at_one_number_costs_something(self):
        game = self.rolls()
        game.part, game.first, game.steps = "edge", game.time - 0.5, 2.0
        game.leant_at, game.leans = -1, 0
        game.leans_again()
        game.leans_again()
        self.assertEqual(2, game.steps)
        game.leans_again()
        self.assertEqual(1, game.steps)

    def test_after_a_lost_round_the_ball_is_slower_and_nine_hits_are_still_enough(self):
        import island
        game = island.match(4)
        game._easier(2)
        pump.begin(game)
        self.assertEqual("Do it in 9 hits", game.goals[0])
        self.assertLess(game.pace, putt_pace())


def putt_pace():
    import putt
    return putt.PACE[16]


class TheNames(unittest.TestCase):
    def test_nothing_of_mine_has_a_name_the_game_uses_for_something_else(self):
        # moves, sign and on mean something in the browser, and there it breaks without a word
        for year in (1, 2, 3, 4):
            game = begin(year)
            for name in ("moves", "gone", "waits", "colors", "says"):
                self.assertFalse(callable(getattr(game, name, None)) and name in vars(type(game)), (year, name))
            for one in list(getattr(game, "lamps", [])):
                self.assertIsNone(one.on)


if __name__ == "__main__":
    unittest.main()
