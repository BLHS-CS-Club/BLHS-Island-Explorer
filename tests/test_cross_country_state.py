"""Year 4 of Cross Country, the state race: the flags, the three younger ones, and everything that's in the way."""
import sys
import unittest

import minigame
from tests.test_cross_country import begin, round_of, wait

golf = None                                             # where every part of the race begins


def setUpModule():
    global golf
    begin(4)
    golf = sys.modules["golf"]


def put(game, x, y):
    """Sets him down somewhere on the trail, with the next flag in front of him."""
    game.thor.stop()
    game.thor.x, game.thor.y, game.speed, game.stands = x, y, 281, 0
    game.next_flag = len([flag for flag in game.trail.flags if flag.x < x])


class State(unittest.TestCase):
    def test_the_trail_has_no_steps_and_every_flag_stands_on_the_inside(self):
        trail = begin(4).trail
        middles = [trail.middle(x) for x in range(0, 31500, 5)]
        self.assertLess(max(abs(a - b) for a, b in zip(middles, middles[1:])), 5)
        for flag in trail.flags:
            if flag.color != "blue":
                self.assertAlmostEqual(30, (flag.y - trail.middle(flag.x)) * flag.way, delta=1)
                self.assertEqual("yellow" if flag.way > 0 else "red", flag.color)
        self.assertTrue(all((flag.x > golf.LAST) == (flag.color == "blue") for flag in trail.flags))
        self.assertEqual(10, len([flag for flag in trail.flags if golf.SLALOM < flag.x < golf.LAST]))

    def test_close_to_a_flag_is_fast_and_the_wrong_side_costs_time(self):
        for room, boost, wrong in ((8, 140, 0), (22, 80, 0), (45, 0, 0), (-20, 0, 1)):
            game = begin(4)
            wait(game, 0.1)
            flag = game.trail.flags[3]
            put(game, flag.x - 3, flag.y - flag.way * room)
            game.boost = 0
            wait(game, 0.05)
            self.assertGreaterEqual(game.boost, boost, room)
            self.assertEqual(wrong, game.wrong, room)
            self.assertEqual(wrong > 0, game.stands > 0, room)
            wait(game, 1.2)
            self.assertLessEqual(game.stands, 0)
            self.assertGreater(game.thor.x, flag.x)

    def test_the_younger_ones_are_exactly_as_fast_as_back_then(self):
        game = begin(4)
        wait(game, 100)
        self.assertLess(game.old[2].far, 30840)
        wait(game, 3.2)
        self.assertGreaterEqual(game.old[2].far, 30840)
        self.assertLess(game.old[1].far, 30840)
        wait(game, 11)
        self.assertGreaterEqual(game.old[1].far, 30840)
        self.assertLess(game.old[0].far, 30840)

    def test_there_is_room_next_to_the_golf_cart(self):
        for beside, slower in ((25, False), (0, True)):
            game = begin(4)
            put(game, golf.SUN + 7270, 200)
            for one in game.pack.all:
                one.remove()
            game.pack.all, game.pack.next = [], 99999           # only the two of them
            game.run(game.golf_cart())
            wait(game, 0.1)
            slowest = 999
            for i in range(60 * 10):
                if game.cart and game.cart.x > game.thor.x - 60:
                    game.thor.y = game.cart.lane + beside
                else:
                    game.thor.y = game.line_at(game.thor.x + 10, 9)
                wait(game, 1 / 60)
                if game.cart and abs(game.cart.x - game.thor.x) < 60:
                    slowest = min(slowest, game.speed)
            self.assertEqual(slowest < 150, slower)
            if beside:
                self.assertIsNone(game.cart)                    # he got past it, and it's gone

    def test_six_people_run_to_the_golf_flag_and_come_back(self):
        game = begin(4)
        wait(game, 0.1)
        put(game, golf.FOG + 990, 200)
        wait(game, 2.4, m=(0, 0))
        lost = [one for one in game.pack.all if one.own]
        self.assertTrue(lost)
        for i in range(60):
            game.thor.x, game.stands = game.thor.x + 14, 0
            game.next_flag = len([flag for flag in game.trail.flags if flag.x < game.thor.x])
            wait(game, 0.1)
        self.assertFalse([one for one in game.pack.all if one.own])

    def test_a_goose_that_gets_too_close_makes_him_faster(self):
        game = begin(4)
        wait(game, 0.1)
        put(game, golf.SUN + 2190, 200)
        game.run(game.geese(game.thor.x + 400))
        for i in range(60 * 3):
            wait(game, 1 / 60)
            big = [a for a in game._all if getattr(a, "big", False) and a.picture == "state_goose_big"]
            if game.goose or not big:
                break
            game.thor.y = big[0].y + 28                                 # right behind it
        self.assertTrue(game.goose)
        wait(game, 0.5)
        self.assertGreater(game.speed, 300)

    def test_every_flag_moves_the_race_against_the_junior(self):
        for room, closer in ((8, True), (48, False)):
            game = begin(4)
            wait(game, 6)
            flag = [flag for flag in game.trail.flags if flag.x > game.old[2].far][0]
            put(game, flag.x - 6, flag.y - flag.way * room)
            before = game.old[2].far - game.thor.x
            wait(game, 0.6)
            self.assertEqual(closer, game.old[2].far - game.thor.x < before - 12, room)
            self.assertEqual("good" if closer else "bad", game.mood)

    def test_nobody_hides_him_and_the_top_line_stays_short(self):
        game, lines, hidden, steps = begin(4), set(), 0, 0
        was = game.call
        game.call = lambda text=None, *more, **others: (lines.add((text, more)), was(text, *more, **others))
        while not game.in_goal and steps < 60 * 130:
            steps += 1
            off = game.line_at(game.thor.x + 40, 9) - game.thor.y
            wait(game, 1 / 60, m=(0, 0 if abs(off) < 4 else 1 if off > 0 else -1))
            if game.ran > 4 and game.thor.x < golf.LAST:
                hidden += any(abs(one.far - game.thor.x) < 26 and one.y > game.thor.y + 2 for one in game.old)
        self.assertTrue(game.in_goal)
        self.assertLess(hidden, 25)
        self.assertGreater(len(lines), 7)
        for text, more in lines:
            self.assertLessEqual(len(text or ""), 35)
            self.assertFalse(more)

    def test_the_big_deer_jumps_over_him_and_next_to_the_others_he_is_faster(self):
        game = begin(4)
        wait(game, 0.1)
        put(game, golf.FOG + 3160, 200)
        over, fast = 0, 0
        for i in range(60 * 9):
            game.stands = 0
            wait(game, 1 / 60)
            for one in game.herd:
                if one.big and abs(one.x - game.thor.x) < 30:
                    over = max(over, one.z)
            fast += game.boost > 50
        self.assertGreater(over, 100)
        self.assertGreater(fast, 60)
        self.assertFalse(game.herd)

    def test_leaning_right_at_the_line_is_faster_and_too_early_he_slides(self):
        times = []
        for left in (None, 40, 300):
            game = begin(4)
            wait(game, 0.1)
            put(game, 30400, 200)
            game.ran = 90
            while not game.in_goal:
                wait(game, 1 / 60, e=[["press", "space"]] if left and 30840 - game.thor.x < left and not game.leans else [])
            times.append(game.ran)
            self.assertEqual("slide" if left == 300 else None, game.thor.playing)
        self.assertLess(times[1], times[0])
        self.assertGreater(times[2], times[1])

    def test_at_the_end_all_four_of_him_stand_next_to_each_other(self):
        game, seen = round_of(4, "good", 2)
        self.assertTrue(game.over)
        self.assertIn("state", game.records)
        here = sorted([game.thor.x] + [one.body.x for one in game.old])
        self.assertTrue(all(60 < b - a < 100 for a, b in zip(here, here[1:])), here)
        self.assertEqual([266] * 4, [round(one.y) for one in [game.thor] + [one.body for one in game.old]])
        fans = [one.x - game.camera for one in game.scenery.out if getattr(one, "fan", False)]
        self.assertGreater(len([x for x in fans if 0 < x < 200]), 7)      # the last picture is full on both sides of the gate
        self.assertGreater(len([x for x in fans if 440 < x < 640]), 7)

    def test_the_wrong_side_says_which_side_is_right_and_lies_on_nothing(self):
        for color, text in (("yellow", "above yellow"), ("red", "below red")):
            game = begin(4)
            self.assertIn(text, game.told.lower())                      # it's on top from the start
            wait(game, 0.1)
            flag = [one for one in game.trail.flags if one.color == color][5]
            put(game, flag.x - 3, flag.y + flag.way * 20)
            wait(game, 0.1)
            self.assertIn(text, game.verdict.text)
            for n in range(5):
                self.assertGreater(game.verdict.y, max(game.thor.y, flag.y) + 20)      # his feet and the foot of the flag stay free
                self.assertGreater(game.verdict.x - 4.3 * len(game.verdict.text), game.camera)
                wait(game, 0.1)
            wait(game, 0.3)
            self.assertGreater(game.way.alpha, 0)                       # and the dashes go to the next one

    def test_a_flag_he_misses_says_why_and_brings_the_key_and_the_dashes_back(self):
        game = begin(4)
        wait(game, 0.1)
        for n in (12, 13):
            flag = game.trail.flags[n]
            put(game, flag.x - 3, flag.y - flag.way * 48)
            wait(game, 0.1)
            self.assertEqual("Too far from the flag", game.verdict.text)
            self.assertEqual(1, game.verdict.alpha)
        wait(game, 0.5)
        self.assertTrue(game.tip.text)                                  # which way the next flag is
        self.assertGreater(game.way.alpha, 0.5)
        flag = game.trail.flags[14]
        put(game, flag.x - 3, flag.y - flag.way * 8)
        wait(game, 1)
        self.assertEqual(("", 0), (game.tip.text, game.missed))

    def test_the_plate_says_who_is_next_and_if_he_is_ahead_or_behind(self):
        game = begin(4)
        wait(game, 3)
        self.assertRegex(game.gap.text, r"^Freshman \d+ m ahead$")
        put(game, 9000, 200)                                            # further than any of them
        wait(game, 2.5)
        self.assertRegex(game.gap.text, r"^\w+ \d+ m behind you$")

    def test_after_a_lost_round_a_flag_is_easier_to_get(self):
        for lost, got in ((0, 0), (2, 1)):
            game = begin(4)
            game._easier(lost)
            game.start()
            wait(game, 0.1)
            flag = game.trail.flags[5]
            put(game, flag.x - 3, flag.y - flag.way * 38)
            wait(game, 0.1)
            self.assertEqual(got, game.close)

    def test_nothing_gets_a_star_by_pressing_everything(self):
        for keys in ([["press", "space"]], [["press", "up"]], [["press", "down"]]):
            game, n = begin(4), 0
            way = {"up": -1, "down": 1}.get(keys[0][1], 0)
            while not game.over and n < 900:
                n += 1
                wait(game, 0.2, at_once=3, e=keys, m=(0, way))
            self.assertTrue(game.over)
            self.assertEqual(0, game.stars)


if __name__ == "__main__":
    unittest.main()
