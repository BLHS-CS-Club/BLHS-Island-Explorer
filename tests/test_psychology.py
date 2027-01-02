"""Psychology: every test fools him the way it should, nothing happens before he does something, and hopping around is worth nothing."""
import math
import random
import sys
import unittest

import minigame
from tests import pump


def begin(year):
    random.seed(4)
    pump.load("psychology")
    game = __import__("island").study(year)
    pump.begin(game)
    return game


def wait(game, seconds):
    for step in range(round(seconds * 60)):
        minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1})


def wait_for(game, what, most=20):
    """Lets time go by until something has happened, and says if it did."""
    for step in range(most * 60):
        if what():
            return True
        wait(game, 1 / 60)
    return False


class BothYears(unittest.TestCase):
    def test_nothing_happens_before_he_does_something(self):
        for year in (1, 2):
            game = begin(year)
            wait(game, 25)
            self.assertFalse(game.over)
            self.assertIsNone(game.clock)
            self.assertEqual(0, game.score)


class Net(unittest.TestCase):
    """The first year. Friends throw things from three sides, and he has a net."""
    KEYS = {"l": "left", "r": "right", "u": "up", "d": "down"}

    def begun(self):
        """The first four wait for him, and after them comes the first test."""
        game = begin(1)
        for f in game.flies[:4]:
            self.assertTrue(wait_for(game, lambda: game.T > f.when - 0.2))
            game.press(self.KEYS[f.side])
            self.assertTrue(wait_for(game, lambda: f.got is not None))
            self.assertTrue(f.got)
        self.assertTrue(wait_for(game, lambda: game.part == "test"))
        return game

    def test_whoever_swings_the_net_around_catches_himself(self):
        game = self.begun()
        for key in ("left", "up", "right", "up", "left"):
            self.assertEqual(0, game.knots)
            game.press(key)
            wait(game, 0.12)
        self.assertEqual(1, game.knots)
        # his head is in it now, so he can't turn it, and a moment later he can
        was = len(game.turns)
        game.press("right")
        self.assertEqual(was, len(game.turns))
        wait(game, 1.4)
        game.press("right")
        self.assertEqual("r", game.turns[-1][2])

    def test_a_wrong_key_while_the_first_one_waits_never_gets_him_stuck(self):
        game = begin(1)
        first = game.flies[0]
        self.assertTrue(wait_for(game, lambda: game.T > first.when - 0.2))
        game.press("down")
        wait(game, 0.1)
        self.assertTrue(game.is_down(game.T))
        wait(game, 0.5)
        self.assertFalse(game.is_down(game.T))
        self.assertIsNone(first.got)
        game.press(self.KEYS[first.side])
        self.assertTrue(wait_for(game, lambda: first.got is not None, 1))
        self.assertTrue(first.got)

    def test_one_turn_for_every_thing_catches_all_of_them(self):
        game = self.begun()
        while game.part == "test":
            f = next((f for f in game.flies if f.got is None), None)
            if f and game.T > f.when - 0.1:
                game.press(self.KEYS[f.side])
            wait(game, 1 / 60)
        self.assertEqual(0, game.knots)
        self.assertEqual([], [f for f in game.flies if not f.got])

    def test_the_next_key_hangs_on_the_side_it_comes_from(self):
        game = begin(1)
        for f in game.flies[:4]:
            self.assertTrue(wait_for(game, lambda: game.T > f.when - 0.2))
            self.assertTrue(game.tips[0].text.startswith("[%s]" % self.KEYS[f.side]))
            self.assertEqual(1, game.tips[0].alpha)
            game.press(self.KEYS[f.side])
            self.assertTrue(wait_for(game, lambda: f.got is not None))

    def test_a_little_late_still_counts(self):
        game = self.begun()
        f = game.flies[4]
        self.assertTrue(wait_for(game, lambda: game.T > f.when + 0.15))
        game.press(self.KEYS[f.side])
        wait(game, 0.1)
        self.assertTrue(f.got)

    def test_after_a_lost_round_its_slower_and_the_first_star_is_cheaper(self):
        import seeing
        need, pace = [], []
        for lost in (0, 1, 2):
            game = seeing.Seeing(1)
            game._easier(lost)
            pump.begin(game)
            game.load(2)
            need.append(game.wanted[0])
            pace.append(game.step)
            self.assertEqual("Catch %d" % game.wanted[0], game._tasks[0])
        self.assertEqual(sorted(need, reverse=True), need)
        self.assertEqual(sorted(pace), pace)
        self.assertEqual((3, 3), (len(set(need)), len(set(pace))))


class Pencil(unittest.TestCase):
    """The second year. He's a signal in his own head, and the pencil is on its way to the floor."""

    def ride(self, press, most=200):
        """Plays a whole round. press says in every step if he presses now."""
        game = begin(2)
        for step in range(most * 60):
            if game.over:
                break
            events = [["press", "space"]] if press(game) else []
            minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": events, "n": 1})
        return game

    def to(self, name):
        """Goes right to one of the places in the head."""
        game = begin(2)
        import head
        place = getattr(head, name)
        press(game)
        wait_for(game, lambda: game.place, 6)
        game.place.leave()
        for thing in (game.frame, game.small, game.inches):
            thing.alpha = 1
        game.camera = 9 * head.APART
        game.place = place(game, game.camera)
        return game

    @staticmethod
    def right(game):
        """He presses when it looks right to him, and what he sees is a little old already."""
        ride = game.place.ride if game.place else None
        if not ride:
            return not game.pressed
        if hasattr(ride, "beads"):
            return not ride.done and ride.into() < 0.03 and not ride.right[ride.n + 1]
        if getattr(ride, "stuck", False) or ride.flies or ride.out > 0:
            return False
        if hasattr(ride, "cells") and ride.cell.kind == "big":
            return True
        return ride.into() == 0 or -0.12 < ride.into() < -0.03

    def test_whoever_hits_every_cell_gets_all_the_stars(self):
        game = self.ride(self.right)
        self.assertTrue(game.over)
        self.assertEqual(sorted(game._done), [1, 2, 3])
        self.assertLess(game.time, 95)

    def test_the_inches_never_say_more_than_he_has(self):
        """17 inches on the sign are enough for the star that costs 17."""
        game = self.to("Eye")
        for fall in range(0, 200):
            game.fall = fall / 200 * sys.modules[type(game).__module__].FALL
            game.still = 0
            game.falls(0)
            self.assertLessEqual(int(game.inches.text.split()[0]), max(1, game.up()))

    def test_nothing_and_everything_are_both_worth_nothing(self):
        import itertools
        for press_it in (lambda game: False, lambda game, n=itertools.count(): next(n) % 10 == 0):
            game = self.ride(press_it)
            self.assertTrue(game.over)
            self.assertTrue(game.landed)
            self.assertEqual(game._done, [])

    def test_the_light_in_front_of_his_paw_shows_where_he_flies(self):
        game = begin(2)
        press(game)
        self.assertTrue(wait_for(game, lambda: game.place, 6))
        ride = game.place.ride
        self.assertTrue(wait_for(game, lambda: game.light.sat > 0.2 and abs(ride.into()) < 0.01, 5))
        self.assertEqual(game.thor.picture, "light_sit")
        self.assertEqual(game.light.tail.alpha, 1)
        tip, c, to = ride.arm.tip, ride.cell, ride.next
        # his paw, the light and the middle of the next cell are on one line
        off = (tip.x - c.x) * (to.y - c.y) - (tip.y - c.y) * (to.x - c.x)
        self.assertLess(abs(off) / math.sqrt((to.x - c.x) ** 2 + (to.y - c.y) ** 2), 3)
        press(game)
        self.assertIn(game.thor.picture, ("light_leap", "light_laugh"))
        self.assertEqual([ride.arm.arm.alpha, ride.arm.tip.alpha, game.thor.flip], [0, 0, False])

    def test_he_never_flies_upside_down(self):
        game = begin(2)
        for dx, dy, flip in ((1, 1, False), (-1, -1, True), (-1, 1, True), (0.2, -1, False)):
            game.light.leaps(dx, dy)
            self.assertEqual(game.thor.flip, flip)
            self.assertLessEqual(abs(game.thor.angle), 90)
            # up is up, whichever way he looks
            self.assertEqual((game.thor.angle < 0) != flip, dy < 0)

    def test_after_a_miss_the_next_cell_reaches_further_and_the_arm_is_slower(self):
        game = self.to("Sight")
        ride = game.place.ride
        reach, easy = ride.reach, game.easy
        ride.age = ride.cell.lead + 0.5
        press(game)
        self.assertTrue(wait_for(game, lambda: ride.out > 0, 3))
        self.assertGreater(ride.reach, reach)
        self.assertLess(game.easy, easy)
        self.assertEqual(ride.on, 0)
        self.assertTrue(wait_for(game, lambda: game.thor.alpha == 1, 2))

    def test_after_two_tries_his_arm_waits_for_him(self):
        game = self.to("Sight")
        ride = game.place.ride
        for n in range(2):
            self.assertTrue(wait_for(game, lambda: ride.out <= 0 and not ride.flies and ride.into() > 0.4, 5))
            wait(game, 0.3)
            ride.age = ride.cell.lead - 0.6         # way too early, and the arm points far over it
            press(game)
            self.assertFalse(ride.late)
            self.assertTrue(wait_for(game, lambda: ride.out > 0, 3))
        self.assertTrue(wait_for(game, lambda: ride.out <= 0, 3))
        wait(game, 5)
        self.assertEqual(ride.age, ride.cell.lead)
        press(game)
        self.assertTrue(wait_for(game, lambda: ride.on == 1, 2))
        self.assertEqual(ride.fair, 0)

    def test_the_first_time_his_arm_waits_and_so_does_the_pencil(self):
        game = begin(2)
        press(game)
        self.assertTrue(wait_for(game, lambda: game.place, 6))
        ride = game.place.ride
        wait(game, 4)
        self.assertEqual((ride.age, game.fall), (ride.cell.lead, 0))
        self.assertEqual((game.tip.text, game.tip.now), ("[space] Jump", True))
        press(game)
        self.assertTrue(wait_for(game, lambda: ride.on == 1, 2))
        wait(game, 0.5)
        self.assertGreater(game.fall, 0)

    def test_whoever_hesitates_gets_an_arm_that_stops(self):
        game = self.to("Sight")
        ride = game.place.ride
        self.assertTrue(wait_for(game, lambda: ride.waits, 6))
        self.assertGreater(game.light.sat, 1.8)
        press(game)
        self.assertTrue(wait_for(game, lambda: ride.on == 1, 2))
        self.assertFalse(ride.waits)

    def test_it_is_easier_after_a_lost_round(self):
        import pencil
        ways = []
        for lost in (0, 1, 2):
            game = pencil.Pencil(2)
            game._easier(lost)
            pump.begin(game)
            ways.append((game.easy, game.lingers))
        self.assertEqual(sorted(ways, reverse=True), ways)
        self.assertEqual(3, len(set(ways)))

    def test_the_next_cell_comes_back_for_whoever_forgot_it(self):
        game = self.to("Memory")
        ride = game.place.ride
        self.assertTrue(wait_for(game, lambda: not ride.stuck, 6))
        self.assertEqual((ride.dark, ride.ring.alpha, game.tip.alpha), (True, 0, 0))
        self.assertTrue(wait_for(game, lambda: not ride.dark, 4))
        self.assertEqual(ride.ring.alpha, 1)
        self.assertGreater(ride.next.tree.alpha, 0.4)

    def test_whoever_only_taps_hears_that_he_should_wait(self):
        game = begin(2)
        wait(game, 1)
        game.press("space")
        self.assertTrue(wait_for(game, lambda: game.place))
        way = game.place.ride
        for step in range(60):
            wait(game, 0.2)
            if game.place.hasty:
                break
            game.press("space")
        self.assertTrue(game.place.hasty)
        self.assertEqual(0, way.on)
        # he stops, and his arm waits at the ring for as long as it takes
        self.assertTrue(wait_for(game, lambda: not game.place.hasty))
        wait(game, 5)
        self.assertAlmostEqual(way.cell.lead, way.age)
        game.press("space")
        self.assertTrue(wait_for(game, lambda: way.on == 1))

    def test_tapping_along_without_looking_is_worth_nothing(self):
        for pause in (12, 36, 54, 90):
            count = [0]

            def tap(game):
                count[0] += 1
                return count[0] % pause == 0
            self.assertEqual(self.ride(tap, 150)._done, [], pause)

    def test_the_picture_comes_back_in_four_parts(self):
        game = self.to("Sight")
        ride = game.place.ride
        for n in range(1, len(ride.cells)):
            ride.land(n, False)
        self.assertEqual(game.place.parts, 4)

    def test_in_the_cave_the_way_goes_out(self):
        game = self.to("Memory")
        ride = game.place.ride
        press(game)
        self.assertFalse(ride.flies)
        self.assertTrue(wait_for(game, lambda: not ride.stuck, 5))
        self.assertTrue(all(c.tree.alpha == 0 for c in ride.cells[1:]))

    def test_the_bear_gets_him_when_he_waits(self):
        game = self.to("Fear")
        fall = game.fall
        self.assertTrue(wait_for(game, lambda: game.place.ride.on == 2, 15))
        self.assertGreater(game.fall, fall + 2)

    def test_what_is_on_his_mind_is_never_in_the_way_of_a_good_jump(self):
        game = self.to("Deciding")
        ride = game.place.ride
        for step in range(40 * 60):
            if ride.done:
                break
            if self.right(game):
                press(game)
            wait(game, 1 / 60)
            self.assertEqual(ride.tries, 0)
        self.assertTrue(ride.done)

    def test_only_the_hippocampus_is_the_right_one(self):
        game = self.to("Deciding")
        ride = game.place.ride
        ride.land(len(ride.cells) - 1, False)
        import head
        game.place = head.Answer(game, game.place.start)
        lamps = game.place.ride
        lamps.lands(lamps.lamps[0])
        self.assertFalse(lamps.done)
        lamps.lands(lamps.lamps[2])
        self.assertTrue(lamps.done)
        self.assertEqual(lamps.lamps[2].word, "Hippocampus")

    def test_every_place_takes_away_what_it_brought(self):
        game = begin(2)
        many = len(game._all)
        import head
        for place in head.PLACES:
            if not place.stays:
                game.place = place(game, head.APART)
                game.place.leave()
        game.place = None
        self.assertLess(len(game._all), many + 3)


def press(game):
    minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [["press", "space"]], "n": 1})


if __name__ == "__main__":
    unittest.main()
