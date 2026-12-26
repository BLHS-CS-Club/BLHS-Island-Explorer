"""Girls Flag Football. tests/plays/flag-football.py plays all four years, and tests/test_lazy.py says who may win them."""
import itertools
import random
import unittest

import minigame
from tests import pump


def starts(year):
    pump.load("flag-football")
    return pump.begin(__import__("island").tonight(year))


def waits(game, seconds, keys=(), across=0):
    """This long, with these keys pressed at the start and the arrow keys held to one side."""
    for step in range(int(seconds * 60)):
        minigame._step(game, {"h": (), "m": (across, 0), "p": None, "e": [["press", key] for key in keys] if step == 0 else [], "n": 1})


class FlagFootball(unittest.TestCase):
    def test_the_first_time_everything_waits_until_he_has_done_it(self):
        for year, key in ((1, ("left", "right")), (2, ("left", "right", "space")), (3, ("left", "right", "space")), (4, ("left", "right"))):
            random.seed(3)
            game = starts(year)
            for tenth in range(150):
                waits(game, 0.1)
                if game.hint:
                    break
            self.assertIn(game.hint.key, key, "year %d" % year)

    def test_a_spin_keeps_his_flags_and_the_next_one_has_to_wait(self):
        players = None
        game = starts(1)
        players = __import__("players")
        thor = game.thor
        self.assertTrue(thor.spin())
        self.assertFalse(thor.spin())
        for step in range(int(players.SPIN * 60) + 2):
            thor.step(1 / 60, 0)
        self.assertFalse(thor.spins)
        self.assertGreater(thor.dizzy, players.REST)

    def test_after_a_touchdown_somebody_pulls_a_flag_off_him(self):
        game = starts(1)
        game.lesson = []
        game.live, game.scored = True, True
        waits(game, 0.6)
        for girl in list(game.girls):
            girl.remove()
        game.girls = []
        waits(game, 8)
        self.assertGreater(game.score, 5)
        self.assertGreater(game.touchdowns, 0)

    def test_a_line_on_the_field_is_wider_the_closer_it_is(self):
        field = starts(1).field
        close, far = (field.spot(15, field.up + up)[0] - field.spot(-15, field.up + up)[0] for up in (0, 30))
        self.assertGreater(close, 3 * far)

    def test_she_shows_a_play_with_a_sign_for_every_row(self):
        random.seed(4)
        game = starts(4)
        signals = __import__("signals")
        waits(game, 1)
        self.assertEqual(len(game.rows_left), 4)
        self.assertTrue(all(len(girls) == 2 for up, girls, sign in game.rows_left))
        self.assertTrue(all(sign in signals.SIGNS for up, girls, sign in game.rows_left))

    def drive(self, seed, part, does):
        """One play of the fourth year. does says what he does while the line dances, and which sign he goes for when he runs."""
        random.seed(seed)
        game = starts(4)
        game.lesson, game.part, game.many = [], part, 3
        game.play, game._scripts = lambda: iter(()), []
        game.run(game.drive())
        for step in range(60 * 22):
            if game.dancing and game.shown in ("left", "right", "spin"):
                sign, soon = does(game.shown), True
            elif game.live and game.rows_left:
                up, girls, sign = game.rows_left[0]
                sign, soon = does(sign), up - game.field.up < 1.5
                game.thor.side = {"left": -4, "right": 4}.get(sign, game.thor.side) if up - game.field.up < 5 else game.thor.side
            else:
                sign, soon = None, False
            if sign == "spin" and soon and not game.thor.spins:
                game.does()
            waits(game, 1 / 60, across={"left": -1, "right": 1}.get(sign, 0) if game.dancing else 0)
            yield game

    def test_whoever_does_every_sign_scores_and_one_wrong_one_ends_the_run(self):
        for part in ("tent", "clap", "dark"):
            for does, many in ((lambda sign: sign, 1), (lambda sign: "left" if sign == "right" else "right", 0)):
                game = [game for game in self.drive(5, part, does)][-1]
                self.assertEqual((game.touchdowns, game.score), (many, 6 * many), part)

    def test_what_he_does_with_her_lights_up_and_falls_down_when_she_claps(self):
        most, before, after = 0, 0, 0
        for game in self.drive(5, "clap", lambda sign: sign):
            if game.dancing:
                most = max(most, len(game.bulbs))
            if game.shown == "clap":
                before, after = most, len(game.bulbs)
        self.assertEqual((before, after, most), (2, 0, 3))
        self.assertEqual(game.in_step, game.shown_all)

    def test_nothing_lights_up_for_somebody_who_only_watches(self):
        for game in self.drive(5, "clap", lambda sign: None):
            self.assertEqual((len(game.bulbs), game.in_step), (0, 0))
        self.assertEqual((game.touchdowns, game.shown_all), (0, 5))

    def test_he_never_has_to_go_to_the_same_side_twice(self):
        game = starts(4)
        for many in (1, 2, 3, 4, 5) * 30:
            signs = game.play_of(many)
            sides = [sign for sign in signs if sign != "spin"]
            self.assertEqual(len(signs), many)
            self.assertTrue(all(a != b for a, b in zip(signs, signs[1:])))
            self.assertTrue(all(a != b for a, b in zip(sides, sides[1:])))

    def test_after_the_last_play_everybody_comes_and_only_winners_get_the_cup(self):
        for score, theirs in ((30, 28), (24, 28)):
            game = starts(4)
            game._scripts, game.lesson, game.clock, game.part = [], [], None, "last"
            game.score, game.theirs, game.field.up = score, theirs, 50
            game.run(game.team_comes())
            waits(game, 9)
            self.assertEqual(3 in game._done, score > theirs)
            self.assertEqual(game.pours == 0, score > theirs)
            self.assertAlmostEqual(game.thor.side, 0, 1)

    def test_skyline_is_a_little_ahead_before_the_last_play(self):
        for score, theirs in ((6, 0), (12, 7), (18, 14), (24, 21), (36, 35), (42, 35), (54, 49)):
            game = starts(4)
            game._scripts, game.score, game.theirs = [], score, theirs
            list(game.power_comes())
            self.assertTrue(0 < game.theirs - score < 6, (score, theirs, game.theirs))


class OpeningNight(unittest.TestCase):
    """The first year, with something new in every drive and one last run."""

    def runs(self, nth, wet=False):
        """The first game, in the middle of a run of this drive."""
        random.seed(5)
        game = starts(1)
        game._scripts, game.lesson, game.nth, game.girls = [], [], nth, []
        game.rains(wet)
        game.sets(0, ())
        game.live = game.thor.runs = True
        return game

    def test_a_spin_only_ends_the_run_on_the_wet_grass(self):
        for nth, wet in ((1, False), (2, True)):
            game = self.runs(nth, wet)
            waits(game, 0.3, ("space",))
            self.assertEqual(game.live, not wet)
            self.assertEqual(game.down_there is not None, wet)

    def test_two_spins_for_nothing_and_he_sits_on_the_grass(self):
        game = self.runs(0)
        for time in range(2):
            self.assertTrue(game.live)
            waits(game, 2, ("space",))
        self.assertFalse(game.live)
        self.assertEqual(game.down_there.picture, "thor_sits")

    def test_whoever_waits_for_his_turn_gets_him_and_a_late_turn_works(self):
        opening_night = __import__("opening_night")
        for turns, met in ((False, "has it"), (True, "lies")):
            game = self.runs(0)
            girl = opening_night.Rival("lake-0", 0, game.waits_at(12, 26, 2.2), None, 2.2)
            game.girls = [girl]
            while girl.does in ("waits", "runs", "jumps"):
                waits(game, 1 / 60, (), 1 if turns and girl.does == "jumps" else 0)
            self.assertEqual(girl.does, met)

    def test_there_is_a_gap_between_two_who_guard_a_spot(self):
        for side, live in ((4.5, True), (0, False)):
            game = self.runs(3)
            game.thor.side = side
            game.add_row(6, "three")
            waits(game, 1.4)
            self.assertEqual(game.live, live)

    def test_one_touchdown_is_always_enough_in_the_last_run(self):
        """However it goes, Spanaway Lake is never behind before the last run, and never more than five ahead."""
        game = starts(1)
        for how in range(3 ** 5):
            game.score = game.theirs = 0
            game.half = False
            for nth in range(5):
                if nth == 2:
                    game.half = True
                    game.theirs += game.answer()
                game.score += (0, 6, 8)[how // 3 ** nth % 3]
                game.theirs += game.answer()
            self.assertTrue(0 <= game.theirs - game.score <= 5, (game.score, game.theirs))

    def test_the_third_star_is_only_there_in_the_last_run(self):
        for scored, theirs in ((True, 42), (False, 42)):
            game = self.runs(4)
            game.score, game.theirs, game.touchdowns, game.last = 40, theirs, 5, True
            game.counts()
            self.assertNotIn(3, game._done)
            game.live, game.scored = False, scored
            if not scored:
                game.add_row(3, 1)
                game.pulled(game.girls[0])
            game.run(game.wins() if scored else game.loses())
            waits(game, 7)
            self.assertTrue(game.over)
            self.assertEqual(3 in game._done, scored)

    def test_nobody_with_a_headscarf_lands_in_a_puddle(self):
        game = self.runs(2, True)
        for time in range(60):
            game.add_row(20, 1)
        self.assertNotIn("lake-3", [girl.name for girl in game.girls])


class Practice(unittest.TestCase):
    """Year two, where he has to find out who has the ball."""

    def comes(self, seed=4):
        """The first girls after the one that explains it, on their way to him."""
        random.seed(seed)
        game = starts(2)
        game.team = 1
        game.line_up(game.teams[1], 20)
        game.comes = True
        for girl in game.wave:
            girl.does, girl.fast = "comes", 5
        return game

    def test_only_the_flag_of_whoever_has_the_ball_counts(self):
        for right in (True, False):
            game = self.comes()
            game.got = game.has if right else next(g for g in game.wave if g is not game.has)
            for step in game.decides(1):
                pass
            self.assertEqual(game.flags, 1 if right else 0)

    def test_after_the_ball_changed_hands_somebody_who_is_still_coming_has_it(self):
        for seed in range(12):
            game = self.comes(seed)
            for what in ("hand", "fake", "toss"):
                had = game.has
                game.dt = 1 / 60
                for step in game.trade(what, 0.8, 0):
                    pass
                self.assertIn(game.has, game.wave)
                self.assertEqual(game.has is had, what == "fake", what)

    def test_in_the_end_all_seven_stand_around_him_and_everybody_can_see_them(self):
        for won in (True, False):
            game = self.comes()
            game.team, game.got = 3, game.has if won else None
            game.play = lambda: iter(())
            for girl in game.wave[2:]:
                game.is_gone(girl)
            for step, _ in enumerate(game.everybody()):
                game.dt = 1 / 60
                game.update(1 / 60)
                if step > 200 or game.over:
                    break
            there = [g for g in game.girls if g.does == "party"]
            self.assertEqual(len({g.name for g in there}), 7)
            self.assertTrue(all(g.alpha == 1 and 20 < g.x < 620 and g.y < 296 for g in there))

    def test_she_gets_faster_when_nobody_is_in_front_of_her(self):
        game = self.comes()
        game.play = lambda: iter(())
        her, game.pace = game.has, 5
        her.side = her.lane = game.thor.side + 9
        for step in range(50):
            game.update(1 / 60)
        self.assertGreater(her.fast, 6)

    def test_whoever_jumps_all_the_time_lies_on_the_ground_longer_and_longer(self):
        thor, took = starts(2).thor, []
        for jump in range(3):
            thor.jumps(1)
            took.append(0)
            while not thor.free:
                thor.moves(1 / 60, 0)
                took[-1] += 1
        self.assertTrue(took[0] < took[1] < took[2], took)


class DownTheHill(unittest.TestCase):
    """The long balls at Sumner in year three."""

    def ball(self, wants=0, last=False, far=0):
        """A ball that comes down so many yards next to him, and so many of them want it too."""
        game = starts(3)
        game._scripts, game.lesson, game.nth, game.last = [], [], 1, last
        game.lines_up(20)
        game.thor.runs = True
        game.throw((200, 60), 2, (4, 4), wants)
        game.thor.side = game.air["side"] - far
        return game

    def presses(self, game, left, across=0):
        """Space, that long before it comes down, and then it does."""
        this = game.air
        while game.left > left:
            waits(game, 1 / 60, (), across if game.left < left + 0.1 else 0)
        waits(game, 1 / 60, ("space",), across)
        while game.air is this:
            waits(game, 1 / 60)

    def test_he_has_it_when_he_jumps_as_the_rings_meet(self):
        for left, taken in ((0.8, False), (0.34, True), (0.06, False)):
            game = self.ball()
            self.presses(game, left)
            self.assertEqual((game.taken, game.live), (taken, taken), left)

    def test_whoever_jumps_first_has_the_ball_and_the_next_one_is_a_new_one(self):
        for left, taken in ((0.34, True), (0.15, False)):
            game = self.ball(1)
            self.presses(game, left)
            self.assertEqual((game.taken, game.has_it is None), (taken, taken))
            game.lines_up(20)
            self.assertIsNone(game.has_it)

    def test_he_only_dives_when_he_runs_there_and_then_the_play_is_over(self):
        for across, taken in ((0, False), (1, True)):
            game = self.ball(far=5)
            self.presses(game, 0.34, across)
            self.assertEqual(game.taken, taken)
            self.assertFalse(game.live)

    def test_the_last_ball_gets_tipped_first_and_only_a_catch_is_worth_a_star(self):
        for catches in (True, False):
            game = self.ball(3, True)
            game.field.up = 52
            self.presses(game, 0.34)
            self.assertTrue(game.air and not game.taken)
            game.thor.side = game.air["side"]
            waits(game, 0.7)
            self.presses(game, 0.34 if catches else 0.03)
            waits(game, 0.5)
            self.assertEqual(game.scored, catches)
            self.assertNotIn(3, game._done)
            game.run(game.wins() if game.scored else game.loses())
            waits(game, 1)
            self.assertEqual(3 in game._done, catches)

    def test_whoever_taps_space_all_the_time_never_has_it(self):
        for every in (4, 6, 9, 13, 20):
            game, step = self.ball(), 0
            while game.air:
                step += 1
                waits(game, 1 / 60, ("space",) if step % every == 1 else ())
            self.assertFalse(game.taken, every)

    def test_the_first_ball_waits_until_he_can_jump_again(self):
        game = self.ball(far=4)
        game.lesson = ["jump"]
        while game.left > 0.5:
            waits(game, 1 / 60)
        waits(game, 1 / 60, ("space",))
        self.assertTrue(game.tired)
        game.thor.side = game.air["side"]
        waits(game, 1.5)
        self.assertTrue(game.air and not game.tired)
        self.presses(game, 0.34)
        self.assertTrue(game.taken)

    def test_a_dive_for_the_last_ball_wins_too(self):
        game = self.ball(3, True)
        game.field.up = 45
        self.presses(game, 0.34)
        game.thor.side = game.air["side"] - 5
        self.presses(game, 0.34, 1)
        self.assertTrue(game.down_there and game.taken and game.scored)

    def test_sumner_is_a_little_ahead_before_the_last_ball(self):
        for score, theirs in ((0, 0), (14, 8), (42, 24), (49, 50)):
            game = starts(3)
            game._scripts, game.score, game.theirs = [], score, theirs
            game.run(game.last_ball())
            waits(game, 5)
            self.assertTrue(0 < game.theirs - score < 6)

    def test_one_touchdown_is_always_enough(self):
        game = starts(3)
        for ours in itertools.product((0, 7, 14), repeat=5):
            game.score = game.theirs = 0
            for points in ours:
                game.score += points
                while game.answers():
                    game.theirs += game.answers()
                self.assertTrue(game.theirs == game.score == 0 or 0 < game.theirs - game.score < 6)
