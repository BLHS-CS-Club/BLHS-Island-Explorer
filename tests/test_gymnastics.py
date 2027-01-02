"""Gymnastics: every row of bars can be crossed, the judge only counts what she sees, too many flips end on his pants, and the lowest of six doesn't count."""
import math
import os
import random
import unittest

import minigame
from tests import pump


def begin(year, lost=0):
    random.seed(4)
    pump.load("gymnastics")
    game = __import__("island").event(year)
    game._easier(lost)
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
                self.assertEqual((0, 0), (degrees[5], b.flight(160)[3]), "%d to %d" % (i, j))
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

    def on_a_bar(self, turn):
        """Two bars in front of him, nothing is given to him any more, and he's that far around when he lets go."""
        game = begin(1)
        b = game.bars
        b.easy = 0
        b.ahead = [__import__("swings").Post(game, 330), __import__("swings").Post(game, 520)]
        self.assertTrue(wait(game, 6, hold=True, until=lambda: b.state == "swings" and b.turn > turn))
        wait(game, 1 / 60)
        return game, b

    def test_too_early_and_a_bit_too_late_still_get_him_over_with_one_flip(self):
        for turn, word in ((-40, "early"), (110, "late")):
            game, b = self.on_a_bar(turn)
            self.assertTrue(wait(game, 4, until=lambda: b.state == "flies"), word)
            self.assertEqual((1, True), (b.flips, word in b.why.text))
        game, b = self.on_a_bar(170)
        self.assertEqual(("drops", "You let go too late"), (b.state, b.why.text))

    def test_hitting_the_key_all_the_time_does_not_get_him_across(self):
        game, b = self.on_a_bar(-40)
        b.wrong = 2
        self.assertTrue(wait(game, 4, until=lambda: b.state == "sticks"))
        self.assertEqual((0, 1), (game.made, b.fallen))

    def test_too_early_twice_in_a_row_gets_him_over_without_a_flip_and_a_right_one_counts_again(self):
        game, b = self.on_a_bar(-40)
        b.hasty = 1
        self.assertTrue(wait(game, 4, until=lambda: b.state == "flies"))
        self.assertEqual((0, "Too early again, no flip"), (b.flips, b.why.text))
        self.assertTrue(wait(game, 4, hold=True, until=lambda: b.state == "swings"))
        self.assertEqual((0, 0), (game.made, b.fallen))
        self.assertTrue(wait(game, 4, hold=True, until=lambda: b.state == "swings" and not b.sure and b.turn > 40))
        wait(game, 1 / 60)
        self.assertEqual(("flies", 0), (b.state, b.hasty))
        self.assertGreater(b.flips, 0)

    def test_nobody_gets_the_first_star_without_looking_even_after_lost_rounds(self):
        from tools import lazy
        for lost in (0, 2):
            for who in ("everything", "space"):
                random.seed(7)
                pump.load("gymnastics")
                game = __import__("island").event(1)
                game._easier(lost)
                self.assertEqual(0, lazy.play(game, lazy.PLAYERS[who](0), 400)[1], (who, lost))

    def test_a_late_catch_is_half_the_flips(self):
        game, b = self.on_a_bar(68)
        flips = b.flips
        self.assertTrue(wait(game, 3, until=lambda: b.grabs))
        self.assertEqual(("[space] Hold", True), (b.tip.text, b.tip.now))
        wait(game, 1, hold=True, until=lambda: b.state == "swings")
        self.assertEqual((3, 1, 0), (flips, game.made, b.fallen))

    def test_the_key_says_let_go_exactly_when_it_is_right(self):
        game = begin(1)
        b = game.bars
        wait(game, 0.1)
        self.assertEqual("[space] Hold", b.tip.text)
        self.assertTrue(wait(game, 4, hold=True, until=lambda: b.state == "swings" and b.turn > -20))
        self.assertEqual(("[space] Let go", False), (b.tip.text, b.tip.now))
        self.assertTrue(wait(game, 4, hold=True, until=lambda: b.turn > 30))
        self.assertEqual(("[space] Let go", True), (b.tip.text, b.tip.now))
        self.assertTrue(wait(game, 4, hold=True, until=lambda: b.turn > 120))
        self.assertEqual("[space] Hold", b.tip.text)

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

    def test_nobody_jumps_back_on_the_clock_while_everybody_is_happy(self):
        game, b = self.on_the_clock()
        self.assertTrue(wait(game, 9, hold=True, until=lambda: b.rounds == 3 and b.turn > 360 * 3 + 20))
        self.assertTrue(wait(game, 4, until=lambda: b.on is game.there))
        game.left = 0
        wait(game, 0.1)
        self.assertTrue(wait(game, 9, hold=True, until=lambda: game.over))
        self.assertIs(game.there, b.on)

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

    def test_the_key_over_his_head_says_what_to_do_right_now(self):
        game = self.stormy()
        game.hints = game.storm = True
        wait(game, 0.6)
        self.assertEqual(("[space] Hold", "It's calm! Hold Space for a pose!"), (game.tip.text, game.line))
        for side, key in ((-1, "left"), (1, "right")):
            game.him.tilt = game.him.fast = 0
            game.wave(side, 10, 2.4)
            wait(game, 0.6)
            self.assertEqual(("[%s] Lean" % key, "A wave! Lean %s!" % key), (game.tip.text, game.line))
            while game.waves:
                game.waves.pop().remove()
        game.him.tilt, game.him.fast = 50, 0
        wait(game, 0.1)
        self.assertEqual("", game.tip.text)
        self.assertIn("You fell!", game.line)

    def test_the_line_names_the_same_key_as_the_plate_from_the_first_wave_to_the_last(self):
        game = begin(2)
        said = set()

        def same():
            for side in ("left", "right"):
                if game.tip.text == "[%s] Lean" % side and game.line:
                    said.add(game.line)
                    self.assertIn("Lean " + side, game.line)
            return game.time > 9
        game.him.leans_to = lambda: game.need or 0
        wait(game, 10, until=same)
        self.assertIn("A wave! Lean left, toward it!", said)
        game = self.stormy()
        game.hints = game.storm = True
        game.run(game.goes_over())
        wait(game, 0.5)
        self.assertEqual(("[space] Hold", "A giant wave! One more pose, quick!"), (game.tip.text, game.line))
        game.him.tilt, game.him.fast = 20, 0
        said.clear()
        wait(game, 12, until=lambda: same() and game.wants_a_pose)
        self.assertIn("You're tipping! Lean left!", said)
        self.assertIn("She's going over! Lean right!", said)

    def test_a_key_that_stays_down_too_long_never_throws_him_off(self):
        for side in (-1, 1):
            game = self.stormy()
            game.him.leans_to = lambda: side
            wait(game, 8)
            self.assertEqual(0, game.him.falls)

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
        self.assertEqual(3, game.springs.long)         # never less, or nobody has the time to steer and flip
        flips = game.flips
        self.assertEqual(("sits", 0), self.jumps(game, 9))
        self.assertEqual((1, 2, 2, flips + 1), (game.sits, game.size, game.springs.long, game.flips))      # half of the two flips count
        self.assertIn("Let go earlier!", game.verdict.text)
        self.jumps(game)                               # he gets up, and the next time he only holds on it's worth nothing
        game.sat = True
        self.assertEqual(("sits", 0), self.jumps(game, 9))
        self.assertEqual(flips + 1, game.flips)

    def test_every_landing_says_what_was_off(self):
        game = begin(3)
        self.jumps(game)
        self.assertEqual("Too far left", game.verdict.text)
        game.part = "small"
        for off, till, text in ((0, 1.12, "1 flip"), (150, 1.12, "Too far left"), (-150, 1.12, "Too far right"), (0, None, "No flip")):
            game.springs.x = 320
            game.light.to = 320 + off
            self.jumps(game, till)
            self.assertIn(text, game.verdict.text)

    def test_hitting_space_over_and_over_is_worth_half(self):
        game = begin(3)
        game.part = "small"
        self.jumps(game, 2.12)
        self.assertEqual(2, game.flips)
        game.taps = 2
        self.jumps(game, 2.12)
        self.assertEqual((3, True), (game.flips, "don't tap" in game.verdict.text))

    def test_the_first_star_costs_less_after_a_lost_round(self):
        for lost, needs in ((0, 6.0), (1, 5.0), (2, 4.0), (3, 4.0)):
            game = begin(3, lost)
            self.assertEqual("Get a %.1f" % needs, game.goals[0])
            self.assertEqual(needs, game.needs[0])

    def test_in_the_light_he_goes_higher_and_next_to_it_lower(self):
        game = begin(3)
        game.part, game.size, game.time = "small", 2, 20
        game.light.to = game.springs.x
        self.jumps(game, 1.12)
        self.assertEqual(4, game.springs.long)
        game.light.to = game.springs.x + (150 if game.springs.x < 320 else -150)
        self.jumps(game, 1.12)
        self.assertEqual(3, game.springs.long)

    def test_the_first_flips_open_by_themselves(self):
        game = begin(3)
        game.part = "flip"
        self.assertEqual(("good", 1), self.jumps(game, 9))

    def test_the_third_star_is_the_nine_point_six(self):
        nine = __import__("nine")
        self.assertEqual(9.6, nine.STARS[2])
        game = begin(3)
        game.count(112)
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

    def test_who_holds_from_the_board_on_flips_and_reads_why_it_was_worth_that_much(self):
        game = begin(4)
        v = game.now
        self.assertTrue(wait(game, 4, until=lambda: v.state == "runs"))
        for i in range(len(v.spots)):
            wait(game, 9, until=lambda: v.i == i and v.until() < 0.03)
            wait(game, 0.05, hold=True)
        wait(game, 9, until=lambda: v.until() < 0.03)
        self.assertIn("Hold", v.tip.text)
        self.assertTrue(wait(game, 6, hold=True, until=lambda: "Let go" in v.tip.text))
        self.assertTrue(wait(game, 5, until=lambda: v.how))
        self.assertEqual("stuck", v.how)
        self.assertGreater(v.flips, 1)
        self.assertIn("%d flips" % v.flips, game.why.text)
        self.assertEqual(1, game.why.alpha)

    def test_too_early_for_the_board_still_gets_her_up(self):
        game = begin(4)
        v = game.now
        wait(game, 4, until=lambda: v.state == "runs")
        v.i, v.x, v.v, v.teaches = len(v.spots), v.board - 95, 300, False
        v.press()
        self.assertEqual("runs", v.state)
        self.assertTrue(wait(game, 2, until=lambda: v.state == "hops"))
        self.assertLess(v.hits[-2], 0.5)

    def test_who_holds_space_before_the_board_jumps_too(self):
        game = begin(4)
        v = game.now
        wait(game, 4, until=lambda: v.state == "runs")
        v.i, v.x, v.v = len(v.spots), v.board - 110, 200
        self.assertTrue(wait(game, 3, hold=True, until=lambda: v.state == "flies"))

    def test_the_first_star_costs_less_after_a_lost_round_at_state_too(self):
        game = begin(4, 2)
        self.assertLess(game.needs[0], __import__("state").POINTS[0])
        self.assertIn(str(game.needs[0]), game.goals[0])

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

    def test_whoever_only_does_what_the_arrow_says_gets_through_and_the_line_says_the_same(self):
        game, sat = self.saturday()
        sat.i, sat.x, sat.light = 4, sat.floor - 118, sat.floor - 118
        sat.touches()
        words = set()
        for _ in range(3600):
            want = 0
            for side, way in ((-1, "left"), (1, "right")):
                if sat.tip.text.startswith("[%s]" % way):
                    want = side
                    words.add(sat.tip.text)
                    self.assertIn(way if sat.part == "tips" else "into the light!", sat.says())
                    self.assertEqual(side, 1 if sat.tip.x > sat.x else -1)
            if sat.part == "over" or sat.free:
                break
            game.holding, game.arrows = ["left"] if want < 0 else ["right"] if want > 0 else [], [want, 0]
            minigame._step(game, {"h": game.holding, "m": game.arrows, "p": None, "e": [], "n": 1})
        self.assertTrue(sat.free)
        self.assertEqual([True, True], sat.good[2:])
        self.assertTrue({"[left] Lean left", "[right] Lean right"} <= words)

    def test_the_light_on_the_floor_is_wider_after_a_lost_round(self):
        wide = [__import__("saturday").Saturday(begin(4, lost), __import__("vault").Body("thor", 900), 900).wide for lost in (0, 1)]
        self.assertGreater(wide[1][3], wide[0][3] * 1.5)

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
