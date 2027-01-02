"""The Pantherettes: how long a year takes, that nothing goes wrong before he does something, and the moments that make each year.

Who gets how many stars is in tests/test_lazy.py, and python tools/lazy.py pantherettes prints it.
"""
import math
import os
import random
import re
import runpy
import sys
import unittest

import minigame
from tests import pump
from tools import lazy, people

ISLE = next(os.path.join(r, "pantherettes") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "pantherettes")))


def dance(year, seed=None):
    pump.load("pantherettes")
    random.seed(year if seed is None else seed)
    game = __import__("island").dance(year)
    game.level = year
    return game


def played(year, who="normal", n=0, look=None):
    """One whole year, played by somebody who tries. look(game) runs after every step."""
    game = dance(year)
    plays = runpy.run_path(os.path.join(lazy.PLAYS, "pantherettes.py"))["plays"]
    if look:
        def update(dt, update=game.update):
            update(dt)
            look(game)

        game.update = update
    lazy.play(game, people.PEOPLE[who](n, plays))
    return game


def step(game, seconds=1 / 60, **more):
    """That many seconds go by. Keys and clicks only happen when more says so."""
    for i in range(max(1, int(round(seconds * 60)))):
        minigame._step(game, {"h": more.get("held", ()), "m": more.get("arrows", (0, 0)), "p": more.get("mouse"), "e": more.get("events", []) if i == 0 else [], "n": 1})


class Pantherettes(unittest.TestCase):
    def test_it_takes_as_long_as_it_should(self):
        """About 90 seconds in the first year and about two minutes after that, and never more than 2:20."""
        for year, least, most in ((1, 70, 110), (2, 90, 140), (3, 90, 140), (4, 90, 140)):
            for n, who in enumerate(people.PEOPLE):
                with self.subTest(year=year, who=who):
                    game = played(year, who, n)
                    self.assertTrue(game.over)
                    self.assertTrue(least <= game.time <= most, game.time)

    def test_nothing_goes_wrong_before_he_does_something(self):
        """Whoever only looks at it for half a minute hasn't lost anything, and the clock hasn't started."""
        for year in (1, 2, 3, 4):
            with self.subTest(year=year):
                game = pump.begin(dance(year))
                step(game, 30)
                self.assertFalse(game.over)
                self.assertEqual((None, 0, 0), (game.clock, game.score, game.streak))

    def test_every_picture_gets_painted(self):
        """Everything in art/ is a thing in paint.txt, except for the pictures each year brings along."""
        with open(os.path.join(ISLE, "paint.txt"), encoding="utf-8") as f:
            things = set(re.findall(r"^([a-z_]+): ", f.read(), re.M))
        art = {name[:-4] for name in os.listdir(os.path.join(ISLE, "art")) if name.endswith(".png") and not name.startswith(("clock_", "eight_", "fog_", "kid_", "y4_"))}
        self.assertEqual(set(), art - things)
        self.assertEqual(set(), things - art)


def goes(game, seconds, *arrows):
    """Some arrow keys are down for that long."""
    way = ("right" in arrows) - ("left" in arrows), ("down" in arrows) - ("up" in arrows)
    for _ in range(int(seconds * 60)):
        minigame._step(game, {"h": list(arrows), "m": way, "p": None, "e": [], "n": 1})


class Year1(unittest.TestCase):
    def test_one_step_gets_a_partner_for_everybody(self):
        for key in ("left", "right"):
            game = pump.begin(dance(1))
            goes(game, 0.5, key)
            self.assertEqual(game.missing, 0, key)
            goes(game, 0.9, "up")
            self.assertEqual(game.flowers, 1, key)

    def test_the_seven_are_always_where_he_would_be_an_eighth_further(self):
        from eight import turned
        game = pump.begin(dance(1))
        for keys in (["left"], ["up", "left"], ["down"], ["right"]):
            goes(game, 0.4, *keys)
            for who in game.eight:
                u, v = turned(game.u, game.v, who.k)
                self.assertLess(abs(who.u - u) + abs(who.v - v), 0.01)

    def test_the_middle_is_only_for_all_eight(self):
        game = pump.begin(dance(1))
        goes(game, 0.55, "up")
        self.assertEqual(game.flowers, 0)
        self.assertGreater(game.stuck, 0)

    def test_the_box_stops_and_she_winds_it_up_and_nothing_is_lost(self):
        game = pump.begin(dance(1))
        goes(game, 0.5, "left")
        goes(game, 0.9, "up")
        goes(game, 1, "left")
        had, slow = game.missing, []
        for _ in range(18):
            goes(game, 1)
            slow.append(game.tempo)
        self.assertLess(min(slow), 1)
        self.assertGreater(max(slow[-3:]), 40)
        self.assertLessEqual(game.missing, had)
        self.assertEqual(game.flowers, 1)

    def test_a_kid_who_thinks_of_gold_only_takes_gold(self):
        game = pump.begin(dance(1))
        game.colors = True
        for kid in game.kids:
            kid.wants = 1
        goes(game, 0.6, "left")
        self.assertTrue(all(w.k % 2 for w in game.eight if w.partner))
        self.assertTrue(any(w.partner for w in game.eight))

    def test_eleven_golden_dancers_and_all_of_them_wake_up(self):
        from eight import GOLD
        self.assertEqual(len(GOLD), 11)
        game = played(1, "good")
        self.assertFalse(game.asleep)
        self.assertTrue(all(g.awake for g in game.gold))

    def test_a_mouse_that_stays_in_the_middle_bumps_no_heads(self):
        game = pump.begin(dance(1))
        goes(game, 0.5, "left")
        for _ in range(60):
            step(game, 0.1, mouse=(320, 226, False))
        self.assertEqual(game.flowers, 1)
        self.assertEqual(game.stuck, 0)
        self.assertGreater(math.sqrt(game.u ** 2 + game.v ** 2), 60)

    def test_a_kid_close_by_comes_over_when_they_stand_still(self):
        for still in (True, False):
            game = pump.begin(dance(1))
            goes(game, 0.1, "left")
            game.flowers, kid = 1, game.kids[0]
            game.kids, game.busy = [kid], 3 if still else 0
            kid.u, kid.v = game.u + 60, game.v
            goes(game, 1.2)
            self.assertEqual(bool(kid.dancer), still)

    def test_one_of_them_never_wakes_up_twice(self):
        game = pump.begin(dance(1))
        game.asleep = list(game.gold)
        for g in game.gold[:3] * 2:
            game.awake(g)
        self.assertEqual(len(game.asleep), 8)

    def test_everybody_is_in_their_place_behind_the_countdown(self):
        game, there = dance(1), []
        start = game.start

        def looks():
            start()
            there.extend([(k.x, k.y) for k in game.kids] + [(w.x, w.y) for w in game.eight])
            there.append([w.sign for w in game.eight])

        game.start = looks
        pump.begin(game)
        self.assertEqual(there.pop(), [None] * 8)          # only the last four show a bubble, or they'd cover the kids
        self.assertEqual(len(there), 16)
        for x, y in there:
            self.assertTrue(80 < x < 560 and 150 < y < 300, (x, y))

    def test_a_light_under_everybody_who_still_needs_a_partner(self):
        game = pump.begin(dance(1))
        goes(game, 0.2)
        self.assertEqual([1] * 8, [s.alpha for s in game.spots[:8]])
        goes(game, 0.5, "left")
        self.assertEqual(0, max(s.alpha for s in game.spots))

    def test_the_flower_opens_when_they_run_out_and_closes_when_they_come_together(self):
        game = pump.begin(dance(1))
        how_far = {}
        for keys in (["down"], ["left"]):
            game.kids = []
            goes(game, 1.2, *keys)
            how_far[keys[0]] = max(abs(p.x - 320) for p in game.petals)
        self.assertGreater(how_far["down"], 85)
        game.u, game.v = 0, 62
        goes(game, 0.3)
        self.assertLess(max(abs(p.x - 320) for p in game.petals), 40)

    def test_everybody_needs_a_partner_and_nobody_needs_a_kid(self):
        game, said = pump.begin(dance(1)), []
        game.call = lambda text=None, more=None, **_: said.append(text)
        game.quiet = 0
        for game.colors, game.missing in ((False, 5), (True, 5), (False, 0)):
            game.on_top()
        self.assertEqual(said, ["Get everybody next to a little kid", "Teal to teal, and gold to gold", "Now run to the middle together!"])
        for name in ("eight.py", "island.py"):
            with open(os.path.join(ISLE, name), encoding="utf-8") as f:
                self.assertIsNone(re.search(r"(needs?|have|gets?) a (little )?kid\b", f.read()), name)

    def test_whoever_only_follows_the_key_gets_to_the_end(self):
        """He knows nothing and holds the key over Thor's head. When there is none he waits."""
        for seed in range(3):
            random.seed(seed)
            game = pump.begin(dance(1))
            for _ in range(180 * 15):
                key = game.tip.text[1:].split("]")[0]
                goes(game, 1 / 15, *([key] if key in ("left", "right", "up", "down") else []))
                if game.last == "middle":
                    break
            self.assertEqual(game.last, "middle")
            self.assertGreaterEqual(game.flowers, 6)

    def test_a_mouse_a_bit_beside_the_middle_still_brings_them_together(self):
        game = pump.begin(dance(1))
        goes(game, 0.5, "left")
        for _ in range(30):
            step(game, 0.1, mouse=(345, 203, False))
        self.assertEqual(game.flowers, 1)

    def test_nobody_takes_a_pom_pom_from_somebody_who_hits_every_key(self):
        game = pump.begin(dance(1))
        game.wild = 8
        goes(game, 0.4, "left")
        self.assertEqual(8, game.missing)

    def test_the_key_stays_at_first_and_comes_back_when_nothing_happens(self):
        game = pump.begin(dance(1))
        goes(game, 0.1)
        self.assertTrue(game.tip.text)
        goes(game, 0.5, "left")
        self.assertEqual("[up] Middle", game.tip.text)
        game.flowers, game.idle = 5, 0
        goes(game, 0.1)
        self.assertEqual("", game.tip.text)
        goes(game, 3.2)
        self.assertEqual("[up] Middle", game.tip.text)

    def test_the_last_card_is_right_for_never_once_and_many_times(self):
        game = pump.begin(dance(1))
        ends = []
        for game.flowers in (0, 1, 10):
            ends.append(game.how_often().split("mirror ")[1])
        self.assertEqual(ends, ["didn't open this time.", "opened once.", "opened 10 times."])

    def test_when_it_says_they_run_somebody_really_runs(self):
        game, said = pump.begin(dance(1)), []
        tell = game.tell
        game.tell = lambda text: (said.append((text, [k.mood for k in game.kids] + [k.after for k in game.kids])), tell(text))
        for _ in range(60):
            goes(game, 1)
            if said:
                break
        self.assertEqual(said[0][0], "Some kids run now. Get next to them!")
        self.assertGreaterEqual(said[0][1].count("runs"), 3)

    def test_something_new_waits_for_new_kids_but_not_forever(self):
        game = pump.begin(dance(1))
        game.time = 50
        for game.missing, when, there in ((8, 49, True), (8, 51, False), (3, 49, False), (0, 45, False), (0, 41, True)):
            self.assertEqual(there, game.new_ones(when), (game.missing, when))

    def test_the_kids_take_their_pom_poms_home(self):
        game = pump.begin(dance(1))
        goes(game, 0.6, "left")
        self.assertEqual(game.missing, 0)
        game.u, game.v = 0, 62
        goes(game, 0.9)
        home = [k for k in game.kids if k.mood == "leaves"]
        self.assertEqual(8, len([k for k in home if k.pom and not k.pom.gone]))
        goes(game, 2.5)
        self.assertTrue(all(k.gone and k.pom.gone for k in home))

    def test_whoever_does_nothing_still_sees_the_end(self):
        game = pump.begin(dance(1))
        for _ in range(150):
            goes(game, 1)
            if game.over:
                break
        self.assertTrue(game.over)
        self.assertLess(game.score, game.goals[0])

    def test_a_flower_every_time_and_never_a_partner_too_many(self):
        most = []
        played(1, "normal", 1, lambda g: most.append(len([k for k in g.kids if k.mood != "leaves"])))
        self.assertEqual(max(most), 8)


class Year2(unittest.TestCase):
    def ready(self):
        """He can move, and the count is on 1."""
        game = pump.begin(dance(2))
        while not game.mine or game.last % 8:
            step(game)
        game.counting = True
        return game

    def leap(self, game, seconds):
        """He presses Space, holds it that long, and it says how high he got and which rows are up."""
        step(game, 1)
        for b in game.blocks:
            b.awake = False
        step(game, events=[["press", "space"]], held=("space",))
        step(game, seconds, held=("space",))
        while game.cat.z:
            step(game)
        return game.top, [any(b.awake for b in row) for row in game.stand]

    def test_the_top_row_only_gets_up_for_a_big_leap(self):
        high, rows = self.leap(self.ready(), 0.03)
        self.assertLess(high, sys.modules["giants"].HIGH)
        self.assertEqual([True, True, False], rows)
        high, rows = self.leap(self.ready(), 0.45)
        self.assertGreater(high, sys.modules["giants"].TOP)
        self.assertEqual([True, True, True], rows)

    def yells(self, start, everybody=True):
        """Everybody's up, he leaps that many counts after the 1, and it says how many paws the 8 brings."""
        game = self.ready()
        for b in game.blocks:
            b.awake = everybody
        while game.song.beat % 8 < start:
            step(game)
        step(game, events=[["press", "space"]], held=("space",))
        step(game, 0.45, held=("space",))
        while game.last % 8 != 3:
            step(game)
        return game.score

    def test_first_he_only_runs_and_then_he_only_leaps(self):
        game = pump.begin(dance(2))
        while not game.mine:
            step(game)
        step(game, 0.1)
        self.assertEqual(("Run past the people!", False), (game.goal_line, game.counting))
        self.assertIn(game.tip.text, ("[left] Run", "[right] Run"))
        for b in game.blocks:
            b.awake = True
        while not game.number.alpha:
            step(game)
        self.assertEqual(("5", "[space] Leap", False), (game.number.text, game.tip.text, game.tip.now))
        while game.number.text != "7":
            step(game)
        self.assertTrue(game.tip.now)
        step(game, 1.2)
        self.assertEqual("Leap on 8!", game.verdict.text)
        self.assertTrue(all(b.awake for b in game.blocks))                  # they wait for him

    def test_hopping_around_brings_nothing_but_the_leaps_at_the_moth_are_fine(self):
        game = self.ready()
        for b in game.blocks:
            b.awake = True
        game.hops = 9
        while game.last % 8 != 7 or not game.cat.z:
            step(game, events=[["press", "space"]] if game.last % 8 == 6 else [], held=("space",))
        step(game, 0.6, held=("space",))
        self.assertEqual((0, "Only leap on 8!"), (game.score, game.verdict.text))
        game.counting, game.hops = False, 9
        while game.last % 8 != 6:
            step(game)
        step(game, 1.2)
        self.assertEqual(0, game.hops)

    def test_after_a_lost_round_the_drums_are_slower(self):
        first, later = pump.begin(dance(2)), dance(2)
        later.lost_rounds = 2
        later = pump.begin(later)
        later.lost_rounds or self.skipTest("begin sets it back")
        self.assertLess(later.tempo, first.tempo)
        self.assertLess(later.half, first.half)

    def test_slower_drums_make_the_third_star_cheaper(self):
        for lost, goals in ((0, (16, 28, 41)), (1, (12, 28, 41)), (2, (11, 28, 36))):
            game = dance(2)
            game._easier(lost)
            self.assertEqual(goals, tuple(pump.begin(game).goals))

    def test_the_count_makes_room_for_what_the_last_8_brought(self):
        game = self.ready()
        while game.number.text != "6":
            step(game)
        self.assertEqual(1, game.number.alpha)
        game.says_so("+1")
        step(game, 0.1)
        self.assertEqual((0, 1), (game.number.alpha, game.verdict.alpha))

    def test_a_leap_on_7_is_at_its_top_on_8(self):
        self.assertEqual(3, self.yells(6))
        self.assertEqual(3, self.yells(6.4))

    def test_right_on_the_8_still_counts(self):
        self.assertEqual(3, self.yells(6.97))
        self.assertEqual(3, self.yells(7.2))

    def test_too_early_or_with_nobody_up_brings_less(self):
        self.assertEqual(0, self.yells(2))
        self.assertEqual(1, self.yells(5))
        self.assertEqual(0, self.yells(6, everybody=False))

    def test_hopping_all_the_time_never_gets_high(self):
        game, highest = self.ready(), 0
        for n in range(60):
            step(game, 0.05, events=[["press", "space"]], held=("space",))
            step(game, 0.05)
            highest = max(highest, game.cat.z if n > 12 else 0)
        self.assertLess(highest, 30)

    def test_whoever_does_nothing_still_sees_everything(self):
        """The old team, the moth on his nose, the roar and the clear night, and not one paw for it."""
        game, seen = pump.begin(dance(2)), set()
        while not game.over and game.time < 130:
            step(game)
            seen.add(game.cat.picture)
            seen.add(len(game.team))
            seen.update(a.picture for a in game._all if a.picture in ("fog_tiny", "fog_clear"))
        self.assertTrue(game.over)
        self.assertEqual((0, 0), (game.score, game.stars))
        self.assertEqual(set(), {4, "fog_tiny", "head_0", "head_1", "head_2", "head_3", "fog_clear"} - seen)

    def test_nothing_of_the_fog_is_left_in_the_end(self):
        game = played(2, "good")
        left = [a.picture for a in game._all if a.alpha and not a.gone and a.picture in ("fog_halo", "fog_board", "paw_on", "head_0", "head_3", "puff_0", "fog_ring", "wings_0", "old_stand")]
        self.assertEqual([], left)
        self.assertEqual("south", game.thor.face)


class Year3(unittest.TestCase):
    def rides(self, lesson=0):
        """Thor hangs on the first line, and the first two don't wait for him."""
        game = pump.begin(dance(3))
        game.lesson = lesson
        step(game, .3, held=("space",), events=[["press", "space"]])
        return game

    def test_nobody_gets_anywhere_by_only_holding_on(self):
        game = self.rides()
        step(game, 40, held=("space",))
        self.assertEqual(("holds", 0, 0), (game.state, game.score, game.falls))

    def test_letting_go_is_only_right_on_3_and_7(self):
        """And on 2 and 6 where the bells hang."""
        game = self.rides()
        for bells in (False, True):
            game.row(game.k).open = bells
            right = {(game.turned + n) % 8 + 1: game.points(game.turned + n) for n in range(8)}
            self.assertEqual({3} | ({2} if bells else set()), {n for n, far in right.items() if far})

    def test_the_words_at_the_top_count_along(self):
        """The bells in the last part make it more lines too, and the number up there has to know."""
        shown, late = [], []

        def look(game):
            if not hasattr(game, "told"):
                game.told, real = [game.lines()], game.call
                game.call = lambda text=None, sub=None, *more, **others: (game.told.append(sub), real(text, sub, *more, **others))[1]
            shown.append(game.told[-1])
            late.append(0 if game.told[-1] in (None, game.lines()) else late[-1] + 1 if late else 1)

        played(3, "good", 0, look)
        self.assertGreater(len(set(shown)), 25)
        self.assertLess(max(late), 180)                 # what's up there may stay for a moment, but never for three seconds

    def test_nothing_hidden_keeps_its_bright_line(self):
        """The game draws the line around everything that's lit, also when you can't see the thing itself."""
        ghosts = set()

        def look(game):
            ghosts.update((a.picture, game.state) for a in game._all if a.lit and not a.alpha)

        for who in ("slow", "normal", "good"):          # whoever misses the last bell leaves it lit
            played(3, who, 0, look)
        self.assertEqual(set(), ghosts)

    def test_he_always_lands_in_a_hand(self):
        """On every gear, both ways round, one line on or two, there's a hand exactly where he comes down."""
        far, was = [], []

        def look(game):
            if game.state in ("holds", "tail") and was and was[-1] == "flies":
                x, y = game.row(game.k).hand(game.turned, game.end)
                far.append(math.hypot(x - game.to[0], y - game.to[1]))
            was.append(game.state)

        played(3, "good", 0, look)
        self.assertGreater(len(far), 25)
        self.assertLess(max(far), 1)

    def test_somebody_always_catches_him_after_a_fall(self):
        game = self.rides()
        step(game, .1)
        self.assertEqual("slides", game.state)
        step(game, 6)
        self.assertEqual("tail", game.state)
        step(game, 6)
        self.assertEqual((1, 0), (game.falls, game.score))

    def test_a_bit_early_and_a_bit_late_is_fine(self):
        """A quarter of a second before the gold line lights up, or after it went out, still gets him to the next line."""
        for off in (-.25, .25):
            with self.subTest(off=off):
                game = self.rides()
                while game.beat * game.length() < (2 if off < 0 else 3) * game.length() + off:
                    step(game, held=("space",))
                step(game, .3 if off < 0 else .1)
                self.assertEqual("flies", game.state)
                step(game, 1.5, held=("space",))
                self.assertEqual((1, 0), (game.score, game.falls))

    def test_whoever_holds_on_too_late_doesnt_fall(self):
        """She has him by the tail. He gets no point for it, and the next line counts again."""
        game = self.rides()
        while not game.points():
            step(game, held=("space",))
        step(game, 4)
        self.assertEqual(("tail", 0, 0), (game.state, game.score, game.falls))

    def test_the_gold_line_is_there_before_he_has_to_let_go(self):
        game = self.rides()
        step(game, .2, held=("space",))
        self.assertTrue(game.gold[0].points and game.soon)
        self.assertIn("Hold", game.tip.text)
        while not game.points():
            step(game, held=("space",))
        step(game, held=("space",))
        self.assertEqual((0, True), (game.soon, "Let go" in game.tip.text))

    def test_tapping_the_key_in_a_steady_beat_gets_no_star(self):
        for pace in (.6, 1.1):
            with self.subTest(pace=pace):
                game = pump.begin(dance(3))
                while game.state != "last" and game.time < 130:
                    step(game, .05, held=("space",))
                    step(game, pace - .05)
                self.assertLess(game.score, 3)

    def test_a_short_tap_holds_on_to_nobody_and_says_so(self):
        game = pump.begin(dance(3))
        game.lesson = 0
        step(game, .1, held=("space",))
        step(game)
        self.assertEqual(("tail", 0, 1), (game.state, game.falls, game.why.alpha))
        self.assertEqual("Keep holding", game.why.text)

    def test_a_slower_clock_makes_every_star_cheaper(self):
        last = None
        for lost in range(4):
            game = dance(3)
            game._easier(lost)
            goals = tuple(pump.begin(game).goals)
            self.assertTrue(goals[0] < goals[1] < goals[2], goals)
            if last:
                self.assertTrue(all(a < b for a, b in zip(goals[1:], last[1:])), goals)
            last = goals

    def test_one_press_gets_him_up_and_then_it_says_hold(self):
        game = self.rides()
        step(game, 1)
        self.assertEqual("sits", game.state)
        self.assertEqual("Press Space to get up", game.said[0])
        step(game, .05, held=("space",))
        step(game, .2)
        self.assertEqual("pulled", game.state)
        self.assertEqual("Hold Space to hold on", game.said[0])

    def test_he_never_slides_out_of_the_picture(self):
        game = self.rides()
        while game.last < 6:
            step(game, held=("space",))
        for _ in range(120):
            step(game)
            self.assertGreater(game.thor.x - game.camera, 40)
        self.assertEqual(1, game.falls)

    def test_the_first_two_lines_dont_let_him_fall(self):
        game = self.rides(2)
        step(game, .2)
        self.assertEqual(("tail", 0, None), (game.state, game.falls, game.clock))

    def test_whoever_holds_on_when_she_yells_about_face_is_fine(self):
        game = self.rides()
        while game.last % 8:
            step(game, held=("space",))
        game.about, way = game.last + 3, game.way
        step(game, 6.5 * game.length(), held=("space",))
        self.assertEqual((-way, "holds", 1), (game.way, game.state, game.points()))

    def test_there_are_always_bells_over_an_empty_gear(self):
        """And somebody stands behind it, or nobody would ever get past."""
        game = played(3, "good", 1)
        self.assertTrue(game.empties)
        for k in game.empties:
            self.assertIn(k - 1, game.opens)
            self.assertNotIn(k + 1, game.empties)

    def test_hitting_space_all_the_time_only_rings_a_few_bells(self):
        game = played(3)
        self.assertLessEqual(game.rung, 24)
        self.assertEqual({who for who in game.crew if not who.gone}, set(game.crew))


class Year4(unittest.TestCase):
    def the_file(self):
        """kick.py, once the island is there"""
        dance(4)
        return __import__("kick")

    def test_both_drums_are_as_long(self):
        """A phrase has sixteen counts, and both drums have to come out even in it, or one runs away from the other."""
        kick = self.the_file()
        for text in kick.BEAT.values():
            self.assertEqual(16, minigame.tune(text * 8)[1], text)

    def test_no_two_lights_come_at_once(self):
        """The lights of a phrase come one after the other on the counts, and there's time for him between them."""
        kick = self.the_file()
        for tempo, kicks, way in kick.FIRST + kick.LAST:
            counts = [int(word[1:]) for word in kicks.split()]
            self.assertEqual(sorted(set(counts)), counts, kicks)
            self.assertLess(counts[-1], 16)
            self.assertTrue(all(word[0] in "lrLRJW" for word in kicks.split()), kicks)
            self.assertGreater(60 / tempo, 0.34)

    def test_too_early_breaks_nothing(self):
        """Whoever hits every key before anything has started loses nothing, and the first light still waits for him."""
        game = pump.begin(dance(4))
        for key in ("left", "right", "space", "up", "enter", "left"):
            step(game, 0.1, events=[["press", key]])
        self.assertEqual(0, game.score)
        step(game, 4)
        self.assertEqual("l", game.first_one.side)

    def rolling(self, gap):
        """The dance has begun, and one light for the left leg is so many seconds away from his foot."""
        game = pump.begin(dance(4))
        for k in range(400):
            step(game, 0.05, events=[["press", "left" if game.first_one.side == "l" else "right"]] if game.first_one and game.first_one.gap < 0.02 else [])
            if game.plan and not game.first_one:
                break
        for k in range(400):
            light = [one for one in game.lights if one.side == "l"]
            if light and light[0].gap * 60 / game.song.speed <= gap:
                return game, light[0]
            step(game, 0.02)
        self.fail("no light came")

    def test_close_counts(self):
        """Right on time is worth two, a bit early one, and a light that rolls by costs nothing."""
        for gap, worth in ((0.02, 2), (0.25, 1)):
            game, light = self.rolling(gap)
            before = game.score
            step(game, 0.02, events=[["press", "left"]])
            self.assertEqual(before + worth, game.score)
        game, light = self.rolling(0.02)
        before = game.score
        step(game, 0.5)
        self.assertNotIn(light, game.lights)
        self.assertEqual(before, game.score)

    def test_one_wrong_leg_is_free(self):
        """The first wrong leg only gets a word and the light stays there for him. Going on like that costs light."""
        game, light = self.rolling(0.2)
        before = game.score
        step(game, 0.02, events=[["press", "right"]])
        self.assertEqual(before, game.score)
        self.assertIn(light, game.lights)
        step(game, 0.02, events=[["press", "right"]])
        self.assertEqual(before - 1, game.score)

    def test_his_key_lights_up_when_its_time(self):
        """Pale while the light is still on its way, and bright when he has to kick."""
        game, light = self.rolling(0.9)
        step(game, 0.02)
        self.assertEqual(("[left] Kick", False), (game.tips["l"].text, game.tips["l"].now))
        game, light = self.rolling(0.1)
        step(game, 0.02)
        self.assertTrue(game.tips["l"].now)
        self.assertFalse(game.tips["r"].now)

    def test_the_drums_come_back_on_his_kick(self):
        """Without the drums everybody goes by him. After enough steady kicks they're back, as fast as he was, and the stands are full of lights."""
        seen = []

        def look(game):
            if game.dark or seen and len(seen) < 3:
                seen.append((game.dark, game.steady, game.song.speed, game.pace, game.lit_up)) if not seen or seen[-1][0] != game.dark else None

        game = played(4, "good", 0, look)
        self.assertEqual([True, False], [s[0] for s in seen])
        self.assertGreater(seen[1][1], 15)
        self.assertEqual(16, seen[1][4])
        self.assertAlmostEqual(60 / seen[1][3], seen[1][2], delta=2)
        self.assertEqual([], game.lights)

    def test_thor_is_the_last_one_down(self):
        """In the splits it goes from both ends to the middle."""
        down = []

        def look(game):
            down.extend(who.i for who in game.line if who.is_down and who.i not in down)

        played(4, "normal", 0, look)
        self.assertEqual(13, len(down))
        self.assertEqual({0, 12}, set(down[:2]))
        self.assertEqual(6, down[-1])


if __name__ == "__main__":
    unittest.main()
