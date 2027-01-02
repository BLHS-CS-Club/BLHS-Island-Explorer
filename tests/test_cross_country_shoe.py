"""The race for The Shoe: how his breath works, every special place on the way, the giant pumpkin and who gets The Shoe."""
import os
import random
import runpy
import struct
import unittest

import minigame
from tests import pump
from tools import people

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = next(f for f in (os.path.join(r, "cross-country") for r in pump.ROOTS) if os.path.isdir(f))
PLAYS = runpy.run_path(os.path.join(HERE, "plays", "cross-country.py"))["plays"]
RIGHT = {"h": ["right"], "m": (1, 0)}


def begin(seed=1):
    random.seed(seed)
    pump.load("cross-country")
    game = __import__("cross_country").race(1)
    pump.begin(game)
    return game, __import__("shoe")


def wait(game, seconds, **hands):
    """Lets some time go by, with the keys the way hands says."""
    for step in range(round(seconds * 60)):
        if game.over:
            return
        minigame._step(game, dict({"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}, **hands))


def until(game, true, seconds=20, **hands):
    for step in range(round(seconds * 60)):
        if true():
            return True
        wait(game, 1 / 60, **hands)
    return False


def carry(game, far):
    """Puts him somewhere else on the way, and everybody else with him."""
    wait(game, 7)
    much = far - game.thor.far
    game.scenery = [it for it in game.scenery if it[0] > far - 700]
    for one in [game.thor] + game.others:
        one.far += much
    game.camera += much


class Shoe(unittest.TestCase):
    def test_he_starts_last_and_nothing_bad_happens_while_he_does_nothing(self):
        game, shoe = begin()
        self.assertEqual(60, game.place)
        wait(game, 10)
        self.assertGreater(game.place, 50)
        self.assertEqual(0, game.tired)
        self.assertFalse(game.over)

    def test_everybody_stands_at_the_line_before_the_horn(self):
        game, shoe = begin()
        self.assertTrue(all(320 < one.far < 1200 for one in game.others))
        self.assertGreater(sum(1 for one in game.others if one.look), 15)

    def test_lots_of_short_sprints_dont_get_him_anywhere(self):
        game, shoe = begin()
        for i in range(140):
            wait(game, 0.1, **RIGHT)
            wait(game, 0.12)
        self.assertGreater(game.place, 40)

    def test_whoever_never_lets_go_gets_tired(self):
        game, shoe = begin()
        wait(game, 5, **RIGHT)
        self.assertEqual(0, game.tired)                # he's still learning it
        self.assertIn("Let go", game.tip.text)
        self.assertTrue(until(game, lambda: game.tired, 20, **RIGHT))

    def test_the_key_over_him_says_what_comes_next(self):
        game, shoe = begin()
        wait(game, 2)
        self.assertEqual("[right] Hold", game.tip.text)
        game.pumpkin(game.thor.far + 150, game.thor.lane, soft=True)
        wait(game, 0.1)
        self.assertIn(game.tip.text, ("[up] Go around", "[down] Go around"))
        carry(game, shoe.POND + 100)
        game.thor.lane = shoe.TOP + 4
        wait(game, 0.1)
        self.assertEqual("[down] Stay dry", game.tip.text)

    def test_behind_somebody_the_breath_comes_back_and_then_he_shoots_past_for_free(self):
        game, shoe = begin()
        wait(game, 3)
        wait(game, 1.2, **RIGHT)
        ahead = next(o for o in game.others if o.far > game.thor.far + 30 and o.look)
        ahead.far, ahead.lane, was = game.thor.far + 44, game.thor.lane, game.breath
        wait(game, shoe.LOAD + 0.3)
        self.assertTrue(game.tucked)
        self.assertGreater(game.breath, was + 0.15)
        was = game.breath
        self.assertTrue(until(game, lambda: game.pace > shoe.PACE + shoe.PUSH, 0.3, **RIGHT))
        self.assertGreater(game.fast, 0)
        self.assertGreaterEqual(game.breath, was)

    def test_a_hollow_pumpkin_sticks_to_his_foot_and_comes_off_again(self):
        game, shoe = begin()
        wait(game, 3)
        game.pumpkin(game.thor.far + 10, game.thor.lane, soft=True)
        wait(game, 0.2)
        self.assertTrue(game.foot)
        wait(game, 2.2)
        self.assertIsNone(game.foot)

    def test_a_small_one_rolls_into_whoever_is_in_front_and_she_hops_and_gets_slow(self):
        game, shoe = begin()
        wait(game, 4)
        ahead = next(o for o in game.others if o.far > game.thor.far + 30 and o.look)
        ahead.far, ahead.lane = game.thor.far + 80, game.thor.lane
        game.pumpkin(game.thor.far + 12, game.thor.lane)
        self.assertTrue(until(game, lambda: ahead.late > 0, 2))
        self.assertIsNone(game.foot)

    def test_in_the_corn_he_only_gets_past_somebody_where_its_wide(self):
        game, shoe = begin()
        carry(game, shoe.CORN + shoe.OPEN + 40)
        ahead = min((o for o in game.others if o.far > game.thor.far), key=lambda o: o.far)
        ahead.far, ahead.lane, game.thor.lane, game.breath = game.thor.far + 50, 242, 242, 1
        wait(game, 0.8, **RIGHT)
        self.assertFalse(shoe.roomy(game.thor.far))
        self.assertLess(game.thor.far, ahead.far)
        self.assertTrue(until(game, lambda: shoe.roomy(game.thor.far), 6))
        game.breath = 1
        self.assertTrue(until(game, lambda: game.thor.far > ahead.far, 1.5, **RIGHT))

    def test_the_wet_side_of_the_pond_is_really_wet_and_he_brings_a_duck(self):
        game, shoe = begin()
        carry(game, shoe.POND + 200)
        game.thor.lane = shoe.TOP
        wait(game, 0.6, **RIGHT)
        self.assertGreater(game.swims, 0)
        wait(game, 3)
        self.assertEqual(0, game.swims)
        self.assertEqual(1, len(game.thor.carrying))
        self.assertEqual(1, game.thor.alpha)

    def test_the_ground_has_no_steps_and_fits_its_pictures(self):
        game, shoe = begin()
        was = game.hills.at(-300)
        for far in range(-300, shoe.FINISH + 900, 4):
            now = game.hills.at(far)
            self.assertLess(abs(now - was), 1.2, far)
            was = now
        slope = __import__("slope")
        for name, (long, up) in slope.PIECES.items():
            at = os.path.join(FOLDER, "art", name + ".png")
            if pump.locked(at):
                self.skipTest("the paintings only open in the game now")
            # a png says how big it is in its first 24 bytes
            with open(at, "rb") as picture:
                size = struct.unpack(">II", picture.read(24)[16:])
            self.assertEqual((long, slope.TALL + round(abs(up(long)))), size, name)

    def test_the_giant_one_comes_loose_and_gets_whoever_stands_there(self):
        game, shoe = begin()
        carry(game, shoe.PEAK - 60)
        self.assertTrue(until(game, lambda: game.chasing, 12))
        game.tired = 6
        self.assertTrue(until(game, lambda: game.stuck_on, 8))
        self.assertTrue(until(game, lambda: not game.stuck_on, 3))
        self.assertEqual(1, game.thor.alpha)
        self.assertGreater(game.thor.far, game.giant.far)

    def test_the_five_fastest_are_in_front_of_him_until_the_last_straight(self):
        game, shoe = begin()
        self.assertEqual(shoe.FAST, [one.who for one in game.front])
        self.assertFalse([one for one in game.others if one not in game.front and one.who in shoe.FAST])
        carry(game, shoe.PEAK - 60)
        for one in game.others:
            one.far = game.thor.far - 400 if one not in game.front else game.thor.far + 300 + 40 * game.front.index(one)
        self.assertTrue(until(game, lambda: game.chasing, 12, **RIGHT))
        while game.chasing:
            game.breath = 1
            wait(game, 0.25, **RIGHT)
            self.assertEqual(6, game.place)
            if game.thor.far > shoe.BRINK:
                self.assertGreater(sum(1 for one in game.front if one.far < game.camera + 640), 2)

    def test_on_the_last_straight_he_gets_past_one_after_he_rested_behind_her_and_not_right_away_without(self):
        for rests in (True, False):
            game, shoe = begin()
            carry(game, shoe.FOOT + 400)
            for one in game.others:
                one.far = game.thor.far - 300 - 20 * game.others.index(one) if one not in game.front else game.thor.far + 50 + 60 * game.front.index(one)
            game.wagon, first = None, game.front[0]
            first.lane = game.thor.lane
            if rests:
                self.assertTrue(until(game, lambda: game.hid > shoe.LOAD, 4))
            game.breath = 1
            wait(game, 0.9, **RIGHT)
            self.assertEqual(rests, first.far < game.thor.far)

    def test_nobody_runs_between_him_and_us(self):
        game, shoe = begin()
        wait(game, 8)
        her = next(o for o in game.others if o.look and o not in game.front)
        her.far, her.lane, game.thor.lane = game.thor.far + 6, 246, 226
        wait(game, 0.7)
        self.assertTrue(abs(her.far - game.thor.far) > 25 or her.lane - game.thor.lane < shoe.FRONT, (her.far - game.thor.far, her.lane, game.thor.lane))
        self.assertGreater(game.thor.y, game.ground(game.thor) + 14)
        self.assertEqual(game.ground(game.thor) + 1, game.thor.y - game.thor.z)

    def test_the_row_in_front_never_covers_him(self):
        game, shoe = begin()
        wait(game, 3)
        for step in range(80):
            game.thor.lane = shoe.BOTTOM
            wait(game, 1 / 60)
        self.assertGreater(game.sunk, 36)
        carry(game, shoe.FOOT + 200)
        for step in range(80):
            game.thor.lane = shoe.TOP
            wait(game, 1 / 60)
        self.assertGreater(game.sunk, 70)

    def test_it_breaks_at_the_wagon_and_he_gets_a_hat(self):
        game, shoe = begin()
        carry(game, shoe.PEAK - 60)
        self.assertTrue(until(game, lambda: game.thor.far > shoe.FOOT + 400, 40))
        wait(game, 4)
        self.assertFalse(game.chasing)
        self.assertTrue(any(one.picture == "farm_lid" for one in game.thor.carrying))
        self.assertFalse([o for o in game.others if o.off and o is not game.she])

    def test_who_stands_at_the_finish_and_who_gets_the_shoe(self):
        for place in (2, 9, 25, 60):
            game, shoe = begin(place)
            wait(game, 14)
            carry(game, shoe.FINISH - 500)
            for i, one in enumerate(sorted(game.others, key=lambda o: -o.far)):
                one.far = shoe.FINISH - 440 + 26 * (place - 1 - i) if i < place - 1 else shoe.FINISH - 560 - 40 * (i - place)
                one.mood = 0
            self.assertTrue(until(game, lambda: not game.racing, 12))
            place = game.place
            self.assertTrue(until(game, lambda: game.over, 20))
            self.assertEqual(3 if place < 4 else 2 if place < 11 else 1 if place < 31 else 0, game.stars)
            self.assertEqual(place <= 10, any(one.picture == "shoe" for one in game.thor.carrying))
            there = [(o.far, o.lane) for o in game.others if o.look and o.spot and o.far >= o.spot[0]]
            self.assertEqual(len(there), len(set(there)))
            self.assertGreater(len(there), 5)

    def test_real_players_get_something_and_the_giant_one_doesnt_ruin_it(self):
        for who, least in (("slow", 1), ("good", 2)):
            random.seed(2)
            pump.load("cross-country")
            game, me, ticks = __import__("cross_country").race(1), people.PEOPLE[who](2, PLAYS), 0
            pump.begin(game)
            while not game.over and game.time < 200:
                now = ticks * me.tick / 60
                ticks += 1
                events = me.do(game, now)
                held = [key for key, till in me.down.items() if till > now and key != "mouse"]
                game.holding, game.arrows = held, (("right" in held) - ("left" in held), ("down" in held) - ("up" in held))
                minigame._step(game, {"h": held, "m": game.arrows, "p": me.mouse, "e": events, "n": 2})
            self.assertGreaterEqual(game.stars, least, who)
            self.assertTrue(85 < game.time < 135)
