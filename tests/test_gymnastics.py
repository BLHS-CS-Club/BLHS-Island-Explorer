"""Gymnastics: every row of bars can be crossed, the judge only counts what she sees, too many flips end on his pants, and the lowest of six doesn't count."""
import math
import os
import random
import unittest

import minigame
from tests import pump


def begin(year):
    random.seed(4)
    pump.load("gymnastics")
    game = __import__("island").event(year)
    pump.begin(game)
    return game


def wait(game, seconds, hold=False, until=None, n=1):
    """Lets some time go by with Space down or up, and stops when until is true."""
    for step in range(round(seconds * 60 / n)):
        events = [["press", "space"]] if hold and "space" not in game.holding else []
        game.holding = ["space"] if hold else []
        minigame._step(game, {"h": game.holding, "m": (0, 0), "p": None, "e": events, "n": n})
        if until and until():
            return True
    return False


class Gymnastics(unittest.TestCase):
    def test_nothing_goes_wrong_before_somebody_does_something(self):
        for year, falls in ((1, lambda g: g.bars.fallen), (3, lambda g: g.sits), (4, lambda g: len(g.saw))):
            game = begin(year)
            wait(game, 12)
            self.assertFalse(game.over)
            self.assertEqual((0, 0), (game.stars, falls(game)), "year %d" % year)

    def test_somebody_who_does_nothing_gets_no_star_and_every_year_ends(self):
        for year in (1, 2, 3, 4):
            game = begin(year)
            wait(game, 150, until=lambda: game.over, n=4)
            self.assertTrue(game.over, "year %d" % year)
            self.assertEqual(0, game.stars, "year %d" % year)

    # ---- year one

    def test_from_every_bar_there_is_time_for_one_flip_and_for_two_and_for_three(self):
        """A low one, a high one, the one two of them hold, the pendulum and the wheel, to each other and to the mat."""
        game = begin(1)
        swings, b = __import__("swings"), game.bars
        kinds = [lambda x: swings.Post(game, x), lambda x: swings.Post(game, x, swings.HIGH), lambda x: swings.Held(game, x), lambda x: swings.Pendulum(game, x), lambda x: swings.Wheel(game, x)]
        for i, first in enumerate(kinds):
            for j, then in enumerate(kinds + [lambda x: swings.Mat(game, x)]):
                b.on, b.ahead, b.rounds = first(300), [then(490)], 0
                b.on.taken()
                degrees = [b.flight(turn)[3] for turn in range(0, 100)]
                for flips in (1, 2, 3):
                    self.assertGreater(sum(n >= flips for n in degrees), 9, "%d flips from %d to %d" % (flips, i, j))
                self.assertEqual((0, 0), (degrees[5], degrees[95]), "%d to %d" % (i, j))
                self.assertEqual(degrees[16:85], sorted(degrees[16:85]), "later is never less, %d to %d" % (i, j))

    def test_the_number_on_top_of_the_dots_is_what_he_gets(self):
        game = begin(1)
        b = game.bars
        self.assertTrue(wait(game, 9, hold=True, until=lambda: b.state == "swings" and b.turn > 30 and b.rounds == 1))
        promised = int(b.number.text)
        wait(game, 1 / 60)
        wait(game, 2, hold=True, until=lambda: b.state == "stands")
        self.assertEqual((promised, 0), (game.made, b.fallen))
        self.assertGreater(game.gone, 0)

    def test_whoever_forgets_to_hold_on_bumps_into_the_bar_and_the_next_one_goes_right(self):
        game = begin(1)
        b = game.bars
        b.easy = 0
        b.ahead = [__import__("swings").Post(game, 330), __import__("swings").Post(game, 520)]
        wait(game, 6, hold=True, until=lambda: b.state == "swings" and 30 < b.turn < 60)
        made = game.made
        self.assertTrue(wait(game, 4, until=lambda: b.state == "sticks"))
        self.assertEqual((made, 1, 1), (game.made, b.fallen, b.easy))
        self.assertTrue(wait(game, 6, hold=True, until=lambda: b.state == "swings" and b.turn > 90))
        wait(game, 1 / 60)
        self.assertEqual("flies", b.state)

    def on_the_clock(self):
        """The last day of year one, and he just got hold of the axle of the clock."""
        game = begin(1)
        game.gone, game.bars.lets = 13.99, 1
        self.assertTrue(wait(game, 30, hold=True, until=lambda: game.bars.state == "turns"))
        return game, game.bars

    def test_every_time_around_on_the_clock_counts_right_away(self):
        game, b = self.on_the_clock()
        made = game.made
        self.assertTrue(wait(game, 9, hold=True, until=lambda: b.rounds == 4 and b.turn > 360 * 4 + 20))
        self.assertEqual(made + 12, game.made)
        wait(game, 1 / 60)
        self.assertTrue(wait(game, 4, until=lambda: b.on is game.there))
        self.assertEqual((made + 16, 0), (game.made, game.axle.falls), "and as many flips on the way over to the mat")
        self.assertTrue(wait(game, 2, hold=True, until=lambda: b.state == "turns"), "he goes right back up")

    def test_whoever_falls_off_the_clock_keeps_his_flips_and_the_next_time_is_easier(self):
        game, b = self.on_the_clock()
        made = game.made
        self.assertTrue(wait(game, 9, hold=True, until=lambda: b.rounds == 3 and b.turn > 360 * 3 + 170))
        wait(game, 1 / 60)
        self.assertEqual(("drops", made + 9), (b.state, game.made))
        self.assertTrue(wait(game, 6, hold=True, until=lambda: b.state == "turns"))
        right = [sum(game.axle.right(turn, 4) for turn in range(-180, 180)) for game.axle.falls in (0, 1, 2, 3)]
        self.assertEqual((sorted(right), 360), (right, right[3]))
        self.assertLess(right[0] * 1.5, right[1])

    def test_the_last_time_he_always_lands(self):
        for turn in (60, 170, 260, 340):
            game, b = self.on_the_clock()
            game.left = 0
            self.assertTrue(wait(game, 9, hold=True, until=lambda: b.rounds == 1 and b.turn > 360 + turn))
            wait(game, 1 / 60)
            self.assertTrue(wait(game, 5, until=lambda: b.on is game.there), turn)
            self.assertTrue(wait(game, 9, until=lambda: game.over))
            self.assertEqual((15, 0), (len(game.tower.lamps), game.axle.falls))

    def test_whoever_stays_on_the_mat_is_done_in_the_morning(self):
        game, b = self.on_the_clock()
        self.assertTrue(wait(game, 9, hold=True, until=lambda: b.rounds == 2 and b.turn > 360 * 2 + 20))
        self.assertTrue(wait(game, 5, until=lambda: b.on is game.there))
        made = game.made
        self.assertTrue(wait(game, 20, until=lambda: game.over))
        self.assertEqual(made, game.made)

    def test_nobody_can_hold_on_to_the_clock_forever(self):
        game, b = self.on_the_clock()
        made = game.made
        self.assertTrue(wait(game, 12, hold=True, until=lambda: b.state == "sticks"))
        self.assertEqual(made + 27, game.made)
        self.assertTrue(wait(game, 40, hold=True, until=lambda: game.over), "and it ends anyway")
        self.assertEqual(0, game.stars)

    # ---- year two

    def stormy(self):
        """Year two with everything that's happening taken out: he stands there, and nothing rolls."""
        game = begin(2)
        wait(game, 0.2)
        game._scripts = []
        for wave in game.waves:
            wave.remove()
        game.waves, game.him.safe, game.him.tilt, game.him.fast = [], False, 0, 0
        return game

    def test_a_pose_only_counts_when_you_hold_it(self):
        for seconds, more in ((0.3, False), (2.6, True)):
            game = self.stormy()
            game.him.safe = True
            wait(game, seconds, hold=True)
            self.assertEqual(3 if more else 1, game.him.pose)
            wait(game, 0.2)
            self.assertEqual(more, game.raw > 0)
            self.assertEqual(0, game.him.pose)

    def test_whoever_falls_loses_the_pose_and_gets_back_up(self):
        game = self.stormy()
        game.him.safe = True
        wait(game, 2, hold=True)
        self.assertGreater(game.open, 0)
        game.him.safe, game.him.tilt = False, 50
        wait(game, 0.1, hold=True)
        self.assertEqual(("down", 0, 0), (game.him.state, game.open, game.raw))
        self.assertTrue(wait(game, 3, until=lambda: game.him.state == "on"))

    def test_the_ground_is_the_floor_and_then_a_wall_and_then_the_ceiling(self):
        ship = self.stormy().ship
        for roll, down in ((0, 90), (90, 146), (180, 86), (-90, 146), (-360, 90)):
            ship.roll = roll
            ship.turns()
            self.assertAlmostEqual(down, ship.under(0)[0], delta=1)
            self.assertAlmostEqual(0, ship.under(0)[1], delta=1)
        # whatever she does, there's always something to stand on, and it's under the beam
        for roll in range(-360, 1, 7):
            ship.roll = roll
            ship.turns()
            self.assertGreater(max([ship.under(dx)[0] for dx in range(int(ship.left) + 20, int(ship.right) - 20, 10)]), 75, roll)

    def test_a_handstand_gets_rid_of_the_gull(self):
        game = self.stormy()
        game.gull, game.him.safe = __import__("inches").Gull(game), True
        wait(game, 3.2)
        self.assertEqual("sits", game.gull.state)
        wait(game, 1.2, hold=True)
        self.assertEqual("goes", game.gull.state)
        self.assertTrue(wait(game, 3, until=lambda: game.gull is None))

    def test_the_ship_goes_all_the_way_around_and_he_can_stand_on_his_hands_down_there(self):
        for tries in (False, True):
            game = self.stormy()
            game.run(game.goes_over())
            self.assertTrue(wait(game, 14, until=lambda: game.wants_a_pose))
            self.assertAlmostEqual(-180, game.ship.roll, delta=2)
            game.him.state, game.him.tilt = "on", 0
            wait(game, 1.2, hold=tries)
            self.assertEqual(4 if tries else 0, game.raw)
            self.assertTrue(wait(game, 9, until=lambda: not game.ship.over))
            self.assertLess(abs(game.ship.roll), 12)

    # ---- year three

    def jumps(self, game, till=None):
        """Waits for the next landing with Space held from the start until till beats after it. Gives back how it went."""
        s, seen = game.springs, []
        was, landed = s.jumps, s.landed
        s.landed = lambda how, flips: seen.append((how, flips)) or landed(how, flips)
        for _ in range(900):
            hold = till is not None and 0.3 < s.since < till
            events = [["press", "space"]] if hold and "space" not in game.holding else []
            game.holding = ["space"] if hold else []
            minigame._step(game, {"h": game.holding, "m": (0, 0), "p": None, "e": events, "n": 1})
            if s.jumps > was:
                break
        s.landed = landed
        return seen[0]

    def test_the_floor_goes_on_by_itself_and_nobody_falls_who_only_watches(self):
        game = begin(3)
        for _ in range(12):
            self.assertEqual(("good", 0), self.jumps(game))
        self.assertEqual((0, 0, "small"), (game.sits, game.flips, game.part))

    def test_letting_go_on_the_beat_is_a_flip_and_holding_on_puts_him_down(self):
        game = begin(3)
        game.part = "small"
        self.assertEqual(("good", 1), self.jumps(game, 1.12))
        self.assertEqual(2 if game.in_light else 1, game.springs.long - 1)
        self.assertEqual(("sits", 0), self.jumps(game, 9))
        self.assertEqual((1, 1, 2), (game.sits, game.size, game.springs.long))

    def test_in_the_light_he_goes_higher_and_next_to_it_lower(self):
        game = begin(3)
        game.part, game.size = "small", 1
        game.light.to = game.springs.x
        self.jumps(game, 1.12)
        self.assertEqual(3, game.springs.long)
        game.light.to = game.springs.x + 150
        self.jumps(game, 1.12)
        self.assertEqual(2, game.springs.long)

    def test_the_first_flips_open_by_themselves(self):
        game = begin(3)
        game.part = "flip"
        self.assertEqual(("good", 1), self.jumps(game, 9))

    def test_the_third_star_is_the_nine_point_six(self):
        nine = __import__("nine")
        self.assertEqual(9.6, nine.STARS[2])
        game = begin(3)
        game.count(108)
        self.assertEqual(2, game._reached())
        game.count(2)
        self.assertEqual((3, 9.6), (game._reached(), game.number))

    def test_the_last_jump_takes_nine_beats_and_then_it_is_over(self):
        game = begin(3)
        game.part, game.time = "two", 90
        self.jumps(game)
        self.assertEqual(("gather", "stands"), (game.part, game.springs.state))
        self.jumps(game)
        self.assertEqual(("last", 9), (game.part, game.springs.long))
        self.assertEqual(("good", 8), self.jumps(game, 8.12))
        self.assertTrue(wait(game, 8, until=lambda: game.over))

    def test_whoever_only_sits_down_gets_to_the_end_too(self):
        game = begin(3)
        while game.part != "end" and game.time < 120:
            self.jumps(game, 9)
        self.assertEqual(("end", 0), (game.part, game._reached()))
        self.assertGreater(game.sits, 12)
        self.assertLess(game.time, 95)

    # ---- year four

    def vault(self, game, holds, skip=()):
        """The one that's running now: Space on everything that isn't in skip, and then he holds on for so long."""
        v = game.now
        self.assertTrue(wait(game, 4, until=lambda: v.state == "runs"))
        for i in range(len(v.goals)):
            wait(game, 9, until=lambda: v.how or v.i > i or v.i == i and v.until() < 0.03)
            if i in skip:
                wait(game, 9, until=lambda: v.how or v.i > i)
            elif i < len(v.goals) - 1:
                wait(game, 0.05, hold=True)
        wait(game, holds, hold=True, until=lambda: v.how)
        self.assertTrue(wait(game, 5, until=lambda: v.how))
        return v

    def test_a_good_run_makes_her_fly_high_and_letting_go_in_time_puts_her_on_her_feet(self):
        v = self.vault(begin(4), 1.2)
        self.assertEqual("stuck", v.how)
        self.assertGreater(v.good(), 0.9)
        self.assertGreater(v.flips, 1)
        self.assertGreater(v.number, 7)

    def test_who_never_lets_go_ends_on_her_bottom(self):
        v = self.vault(begin(4), 9)
        self.assertIn(v.how, ("sits", "steps"))
        self.assertLess(v.number, 7)

    def test_without_the_board_she_hangs_over_the_table_and_the_next_one_runs_anyway(self):
        game = begin(4)
        v = self.vault(game, 0, skip=(4, 5))
        self.assertEqual(("towel", 4.0), (v.how, v.number))
        self.assertTrue(wait(game, 4, until=lambda: game.now is not v))
        self.assertTrue(game.now.eases)

    def test_the_lowest_of_the_six_does_not_count(self):
        for numbers, stars in (([4.0, 4.1, 4.2, 4.1, 4.3, 4.0], 0), ([9.0, 9.1, 4.0, 8.9, 9.2, 8.8], 2), ([7.0, 7.1, 4.0, 6.9, 7.2, 6.8], 1)):
            game = begin(4)
            for number in numbers:
                game.cards.shows(number)
            game.earn_points()
            self.assertAlmostEqual(sum(numbers) - 4, game.sum)
            self.assertEqual((numbers.index(4.0), stars), (game.cards.lowest(), game._reached()))

    def saturday(self):
        game = begin(4)
        game.sat = __import__("saturday").Saturday(game, __import__("vault").Body("thor", 900), 900)
        game.now, game.sat.on, game.friday = None, True, lambda: iter([999])
        return game, game.sat

    def swings(self, game, sat, until):
        """Holds on until it's right, and lets go."""
        self.assertTrue(wait(game, 9, hold=True, until=lambda: sat.part == "hangs" and until()))
        wait(game, 0.1)

    def test_he_flies_from_bar_to_bar_when_he_lets_go_on_the_way_up(self):
        game, sat = self.saturday()
        sat.grabs(0, False)
        up = lambda: -50 < sat.angle < -20 and math.cos(sat.phase + 2.86 * sat.t) > 0
        for i in (0, 1):
            self.swings(game, sat, up)
            self.assertEqual("flies", sat.part)
            self.assertTrue(wait(game, 2, hold=True, until=lambda: sat.part == "hangs"))
            self.assertEqual(i + 1, sat.i)
        self.swings(game, sat, lambda: up() and not sat.swing.comes_near(0.95))             # the next one is far away, so he gets this one again
        self.assertEqual(("flies", 2), (sat.part, sat.todo))
        self.assertTrue(wait(game, 2, hold=True, until=lambda: sat.part == "hangs"))
        self.swings(game, sat, lambda: up() and sat.swing.comes_near(0.95))
        self.assertEqual(("flies", 3), (sat.part, sat.todo))
        self.assertTrue(wait(game, 2, hold=True, until=lambda: sat.part == "hangs"))
        x, y = sat.swing.where()
        self.assertLess(abs(sat.x - x) + abs(sat.y - y), 90)
        self.swings(game, sat, lambda: math.sin(sat.swing.way) > 0.8)
        self.assertTrue(wait(game, 2, hold=True, until=lambda: sat.part == "hangs"))
        self.swings(game, sat, lambda: sat.lean > 390)                                       # and once all the way around
        self.assertEqual(("flies", "floor", 3), (sat.part, sat.then, sat.turns))
        self.assertTrue(sat.good[1])

    def test_letting_go_on_the_way_down_costs_the_bars_but_he_gets_to_the_next_one(self):
        game, sat = self.saturday()
        sat.grabs(0, False)
        wait(game, 3, hold=True, until=lambda: sat.t > 0.4 and math.cos(sat.phase + 2.86 * sat.t) < -0.4)
        wait(game, 0.25)
        self.assertFalse(sat.good[1])
        self.assertTrue(wait(game, 9, until=lambda: sat.part == "hangs"))
        self.assertEqual(1, sat.i)
        self.assertTrue(wait(game, 60, until=lambda: sat.part == "bounces"))                 # and somebody who does nothing gets to the floor too

    def lands(self, steers):
        """Three landings and the beam. steers is False for somebody who keeps his hands off."""
        game, sat = self.saturday()
        sat.i, sat.x, sat.light = 4, sat.floor - 118, sat.floor - 118
        sat.touches()
        highest = []
        for _ in range(3600):
            want = 0
            if sat.part == "bounces":
                want = 0 if abs(sat.light - sat.x) < 6 else 1 if sat.light > sat.x else -1
                highest += [999] * (sat.jumps - len(highest))
                highest[-1] = min(highest[-1], sat.y)
            elif sat.part == "tips" and not sat.free:
                aim = sat.w + sat.v * 0.3 + 9 * sat.pulls
                want = 0 if abs(aim) < 3 else -1 if aim > 0 else 1
            if sat.part == "over":
                break
            keys = ["left"] if want < 0 else ["right"] if want > 0 else []
            game.holding = keys if steers else []
            game.arrows = [want if steers else 0, 0]
            if steers and sat.free:
                game._press("space")
            minigame._step(game, {"h": game.holding, "m": game.arrows, "p": None, "e": [], "n": 1})
        self.assertEqual("over", sat.part)
        return sat, highest

    def test_every_jump_is_higher_and_the_last_one_goes_out_at_the_top(self):
        sat, highest = self.lands(True)
        self.assertEqual(3, len(highest))
        self.assertTrue(highest[0] > highest[1] + 40 > highest[2] + 80)
        self.assertLess(highest[2], -60)

    def test_the_light_and_the_parrots_want_his_hands_and_he_flips_off_the_beam(self):
        sat, _ = self.lands(True)
        self.assertEqual([True, True], sat.good[2:])
        self.assertGreater(sat.flips, 0)
        self.assertLess(sat.x, sat.beam - 100)
        sat, _ = self.lands(False)
        self.assertEqual([False, False], sat.good[2:])

    def test_a_parrot_pulls_him_over_when_he_does_nothing(self):
        game, sat = self.saturday()
        sat.x, sat.jumps = sat.beam, 3
        sat.on_beam()
        self.assertTrue(wait(game, 3, until=lambda: sat.pulls))
        side = sat.pulls
        self.assertTrue(wait(game, 4, until=lambda: sat.part == "tumbles"))
        self.assertEqual(side, 1 if sat.w > 0 else -1)

    def test_the_team_throws_him_up_and_in_the_end_everybody_stands_on_the_ground(self):
        vault = __import__("vault")
        for good in (4, 2, 0):
            game, sat = self.saturday()
            game.team, game.sum = [vault.Body(who, 900 + 50 * i) for i, who in enumerate(vault.GIRLS)] + [sat.body], 40
            for i in range(4):
                sat.good[i] = i < good
                sat.done(i)
            sat.x = sat.beam - 176
            sat.goes("over")
            game.friday = lambda: iter([999])
            game.run(game.ending())
            times, was = 0, False
            for _ in range(900):
                minigame._step(game, {"h": [], "m": [0, 0], "p": None, "e": [], "n": 1})
                times += (sat.part == "lies") and not was
                was = sat.part == "lies"
                if game.over:
                    break
            self.assertTrue(game.over)
            self.assertEqual((max(1, good), good == 4), (times, 3 in game._done))
            self.assertEqual("thor4_cheers", sat.body.picture)
            for girl in game.team[:5]:
                self.assertEqual(0, girl.z)
                self.assertIn(girl.picture.split("4_")[1], ("up", "wave"))
                self.assertGreater(abs(girl.x - sat.body.x), 40)


if __name__ == "__main__":
    unittest.main()
