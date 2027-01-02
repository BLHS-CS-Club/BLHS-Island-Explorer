"""Swim & Dive, the last two years: a press in time is a stroke and a note, the wall waits for nobody, and the higher the bounce the more of them are wet."""
import random
import unittest

import minigame
from tests import pump


def begin(year):
    random.seed(1)
    pump.load("swim-dive")
    game = __import__("island").meet(year)
    pump.begin(game)
    return game


def wait(game, seconds, *keys):
    """Lets some time go by with these keys down."""
    for step in range(max(1, round(seconds * 60))):
        minigame._step(game, {"h": keys, "m": (0, 0), "p": None, "e": [], "n": 1})


def tap(game, *keys):
    minigame._step(game, {"h": keys or ("space",), "m": (0, 0), "p": None, "e": [["press", key] for key in keys or ("space",)], "n": 1})


def until(game, there, *keys, most=60):
    """Lets time go by until something is true."""
    for step in range(most * 60):
        if there():
            return
        wait(game, 1 / 60, *keys)
    raise AssertionError("that never happened")


class FourStrokes(unittest.TestCase):
    def swims(self, n, length=None):
        """One of the four in the middle of the pool, right before his first stroke."""
        game = begin(3)
        medley = __import__("medley")
        game.now.remove()
        game.now, game.leg, game.length, game.awake, game.going = medley.Swimmer(n, 900), n, 2 * n if length is None else length, True, True
        game.up(game.now, 200)
        game.taught = 9                                             # the first two strokes wait for him, and that's another test
        return game

    def stroke(self, game, *keys, late=0.0):
        """Presses when the next hand goes in, or that much later."""
        until(game, lambda: game.until_it() <= -late + 0.001)
        tap(game, *keys)

    def test_nothing_happens_before_he_holds_it(self):
        game = begin(3)
        wait(game, 8)
        self.assertEqual(("ready", 0, 0), (game.state, game.good_ones, game.missed))
        wait(game, 2)                                               # and after nine seconds he goes by himself, so nobody hangs at the wall for ever
        self.assertNotEqual("ready", game.state)

    def test_somebody_who_only_taps_gets_there_too_but_without_a_star(self):
        for often in (0.2, 0.5):
            game = begin(3)
            while not game.over and game.time < 200:
                tap(game)
                wait(game, often - 1 / 60)
            self.assertTrue(game.over)
            self.assertEqual(0, game.stars)

    def test_he_goes_when_you_let_go_after_the_whistle_and_not_before(self):
        game = begin(3)
        wait(game, 3)
        tap(game)
        wait(game, 0.5, "space")
        wait(game, 0.5)
        self.assertEqual("ready", game.state)
        until(game, lambda: game.beep, "space")
        wait(game, 0.1)
        self.assertEqual("under", game.state)

    def test_a_press_in_time_makes_him_faster_and_an_early_one_costs_that_stroke(self):
        game = self.swims(0)
        self.stroke(game, "left")
        self.assertEqual(1, game.good_ones)
        fast, n = game.speed, game.n
        self.stroke(game, "right", late=-0.25)
        self.assertEqual((1, n + 1), (game.good_ones, game.n))
        self.assertLess(game.speed, fast)

    def test_the_same_arm_twice_is_wrong_and_space_is_always_the_next_one(self):
        for keys, good in ((("left", "left"), 1), (("left", "right"), 2), (("space", "space"), 2)):
            game = self.swims(3)
            for key in keys:
                self.stroke(game, key)
                wait(game, 0.05)
            self.assertEqual(good, game.good_ones)

    def test_the_first_two_strokes_wait_for_him_and_cost_nothing(self):
        game = self.swims(0)
        game.taught = 0
        until(game, lambda: game.stands > 1)
        self.assertEqual((0, 0, "[left] Left"), (game.n, game.missed, game.tip.text))
        tap(game, "left")
        self.assertEqual(1, game.good_ones)
        until(game, lambda: game.stands > 1)
        tap(game, "left")                                           # the wrong arm, and he only reads that it's the other one
        self.assertEqual((1, 0, "[right] Right"), (game.n, game.wrongs, game.tip.text))
        tap(game, "right")
        wait(game, 2)
        self.assertEqual((2, 0), (game.good_ones, game.stands))

    def test_when_nobody_is_there_it_goes_on_anyway(self):
        game = self.swims(2)
        game.taught = 0
        wait(game, 9)
        self.assertGreater(game.n, 2)

    def test_every_new_stroke_shows_what_to_press(self):
        for n, words in ((1, ("[space] Hold", "[space] Let go")), (2, ("[space] Arms", "[space] Kick"))):
            game = self.swims(n)
            game.taught = 2
            until(game, lambda: game.until_it() < 0.05)
            self.assertEqual((words[0], 1), (game.tip.text, game.tip.alpha))
            tap(game, "space")
            wait(game, 0.1, "space")
            self.assertEqual(words[1], game.tip.text)

    def test_after_a_lost_round_the_arms_are_slower_and_the_star_is_closer(self):
        bars = []
        for lost in (0, 1, 2):
            game = begin(3)
            game._easier(lost)
            game.start()
            bars.append((-game.bar, -game.room, game.enough))
            self.assertEqual("%d good strokes" % game.enough, game.goals[0])
        self.assertEqual(sorted(bars, reverse=True), bars)

    def test_both_hands_at_once_are_better_than_one(self):
        one, both = self.swims(2), self.swims(2)
        self.stroke(one, "left")
        self.stroke(both, "left", "right")
        self.assertGreater(both.speed, one.speed + 10)

    def test_in_breaststroke_letting_go_is_the_kick(self):
        game = self.swims(1)
        self.stroke(game, "space")
        slow = game.speed
        until(game, lambda: game.until_it() <= 0.001, "space")
        wait(game, 0.04)
        self.assertEqual(2, game.good_ones)
        self.assertGreater(game.speed, slow)

    def test_he_flips_when_it_is_pressed_at_the_wall_and_hits_his_head_when_not(self):
        for presses, there in ((True, "roll"), (False, "ouch")):
            game = self.swims(0)
            until(game, lambda: game.wall is not None)
            until(game, lambda: game.until_it(game.wall) <= 0.001)
            if presses:
                game.n = game.wall
                tap(game)
            until(game, lambda: game.state != "swim", most=2)
            self.assertEqual(there, game.state)
            until(game, lambda: game.length == 1, most=3)
            self.assertEqual(-1, game.now.way)

    def test_the_next_one_waits_for_the_hand(self):
        fast = {}
        for early in (0.0, 0.6):
            game = self.swims(0, length=1)
            game.now.way = -1
            until(game, lambda: game.state == "home")
            until(game, lambda: game.for_that - game.turned <= early, "space")
            until(game, lambda: game.state == "under", most=4)
            self.assertEqual((1, 2), (game.leg, game.length))
            fast[early] = game.speed
        self.assertGreater(fast[0.0], fast[0.6] + 80)

    def test_the_first_star_comes_with_the_sixtieth_good_stroke(self):
        game = self.swims(3)
        game.good_ones = 58
        self.stroke(game, "left")
        self.assertEqual([], game._done)
        self.stroke(game, "right")
        self.assertEqual((60, [1]), (game.good_ones, game._done))

    def test_nobody_is_at_the_bench_and_in_the_water_at_the_same_time(self):
        game = begin(3)
        bench = lambda: [n for n, one in enumerate(game.team) if one.alpha]
        wait(game, 0.5)
        self.assertEqual([1, 2, 3], bench())
        game = self.swims(1, length=3)
        game.now.way = -1
        until(game, lambda: game.state == "home")
        wait(game, 1)
        self.assertEqual([0, 3], bench())
        until(game, lambda: game.leg == 2, most=5)
        wait(game, 1 / 60)
        self.assertEqual([0, 3], bench())
        until(game, lambda: game.state == "under")
        wait(game, 0.5)
        self.assertEqual([0, 1, 3], bench())

    def test_the_other_lanes_stay_a_body_length_away_and_swim_the_same_stroke(self):
        game = self.swims(2, length=4)
        game.rivals, game.beaten = [game.how_far() + 5, game.how_far() - 5], game.how_far()
        for step in range(40):
            wait(game, 0.05)
            for one in game.lanes:
                self.assertTrue(not one.alpha or abs(one.x - game.now.x) > 90)
                self.assertTrue(one.picture.startswith("fly"))
        self.assertIn(game.rank.text, ("1st", "2nd", "3rd"))

    def finish(self, light, *others):
        """The last meters. The light and the other lanes are that far ahead of him, and he presses every stroke."""
        game = self.swims(3)
        game.now.x, game.now.way, game.length = 700, -1, 7
        game.beaten, game.rivals = game.how_far() + light, [game.how_far() + one for one in others]
        while game.state != "done":
            tap(game) if game.state == "swim" and game.until_it() < 0.02 else wait(game, 1 / 60)
        return game

    def test_the_light_stays_at_the_wall_and_says_how_much_faster_it_was(self):
        game = self.finish(400, -300, -500)
        wall, there = __import__("medley").WALL, game.home_at - game.light_at
        self.assertGreater(there, 0.5)
        for step in range(5):
            wait(game, 0.5)
            self.assertEqual((wall, 1), (game.light.x, game.glow.alpha))
            self.assertEqual("%.1f seconds faster" % there, game.apart.text)
        self.assertNotIn(3, game._done)

    def test_when_he_was_faster_the_light_comes_in_after_him(self):
        game = self.finish(-280, -480, -680)
        self.assertIsNone(game.light_at)
        self.assertEqual("still swimming", game.apart.text)
        until(game, lambda: game.light_at is not None, most=3)
        wait(game, 0.1)
        self.assertEqual("%.1f seconds slower" % (game.light_at - game.home_at), game.apart.text)
        until(game, lambda: 3 in game._done, most=3)
        self.assertEqual(("1st", __import__("medley").WALL), (game.rank.text, game.light.x))

    def test_whoever_was_first_is_at_the_wall_and_everybody_sees_it(self):
        game = self.finish(300, 150, -250)
        wait(game, 1 / 60)
        self.assertEqual([0, "you"], game.first)
        self.assertEqual(("1st", "2nd"), (game.places[0].text, game.rank.text))
        until(game, lambda: len(game.first) == 3, most=5)
        wait(game, 0.8)
        self.assertEqual("3rd", game.places[1].text)
        for one, words in zip(game.lanes, game.places):
            self.assertEqual((1, 1), (one.alpha, words.alpha))
            self.assertLess(one.x, game.now.x - 40)
        self.assertNotIn(2, game._done)

    def test_on_the_last_length_there_is_only_one_light(self):
        game = self.swims(3)
        game.beaten, game.rivals = 99999, [99999, 99999]
        until(game, lambda: game.length == 7, most=40)
        self.assertGreater(game.darkness, 0.6)
        self.assertTrue(game.now.body.shines)
        until(game, lambda: game.over, most=60)
        self.assertEqual(0, game.stars)


class SeniorSplash(unittest.TestCase):
    def on_the_board(self):
        """The first one is on the board, and it swings."""
        game = begin(4)
        until(game, lambda: game.now and game.now.state == "bounces")
        return game, game.now

    def at(self, game, wait_for, *keys):
        """Taps so many seconds after the board is all the way down."""
        s = game.now
        n = s.bounces
        until(game, lambda: s.bounces > n)                              # a bounce nobody has tried yet
        until(game, lambda: game.time >= s.beat + wait_for)
        tap(game, "space")

    def in_the_air(self, x, level, rolled):
        """Right over the water, at this spot, with so many good bounces."""
        game, s = self.on_the_board()
        s.level = level
        if not rolled:
            s.kind = "sail"                                             # the first one always comes down rolled up
        game.leaves(s)
        s.x, s.up, s.v, s.vx, s.rolled, s.since = x, -20, -400, 0, rolled, game.time - 1
        until(game, lambda: s.state == "in", *(("space",) if rolled else ()))
        wait(game, 1.2)
        return game

    def test_a_tap_when_the_board_is_down_makes_him_go_higher(self):
        game, s = self.on_the_board()
        seniors = __import__("seniors")
        self.at(game, 0.1)
        self.assertEqual(1, s.level)
        until(game, lambda: s.up > 5)
        while s.v > 0:
            wait(game, 1 / 60)
        self.assertAlmostEqual(seniors.HIGH[1], s.up, delta=5)

    def test_a_tap_exactly_then_is_worth_two(self):
        game, s = self.on_the_board()
        self.at(game, 0)
        self.assertEqual(2, s.level)

    def test_there_is_one_try_for_every_bounce(self):
        game, s = self.on_the_board()
        self.at(game, -0.3)
        self.assertEqual(1, s.level)                                    # down here close is good enough
        until(game, lambda: game.time >= s.beat)
        tap(game, "space")
        self.assertEqual(1, s.level)                                    # and a second tap adds nothing

    def test_whoever_keeps_it_down_is_off_the_board(self):
        game, s = self.on_the_board()
        s.kind = "sail"                                                 # the first one only has to jump
        self.at(game, 0)
        until(game, lambda: s.state == "flies", "space", most=2)
        self.assertTrue(s.rolled)
        wait(game, 0.05)
        self.assertFalse(s.rolled)                                      # and with his arms out he sails

    def test_the_braver_the_more_rows_get_wet(self):
        for level in (1, 2, 3, 5):
            game = self.in_the_air(400, level, True)
            self.assertEqual(min(level, 3), len({fan.row for fan in game.fans if fan.wet}), level)

    def test_with_his_arms_out_only_a_few_get_wet(self):
        flat, rolled = self.in_the_air(400, 5, False), self.in_the_air(400, 5, True)
        self.assertEqual({0, 1}, {fan.row for fan in flat.fans if fan.wet})
        self.assertLess(flat.score, rolled.score * 0.7)

    def test_after_two_of_them_there_is_one_more_row_and_everybody_is_dry(self):
        game = self.in_the_air(400, 5, True)
        self.assertEqual(21, len(game.fans))
        until(game, lambda: game.now and game.now.state == "bounces")
        game.now.level = 5
        game.leaves(game.now)
        until(game, lambda: len(game.fans) == 28, "space")
        self.assertFalse(any(fan.wet for fan in game.fans))

    def test_an_umbrella_only_gives_up_when_somebody_comes_down_right_in_front(self):
        game, s = self.on_the_board()
        fan = min(game.fans, key=lambda f: (f.row, abs(f.by - 400)))
        game.opens(fan)
        game.boom(fan.by + 70, 3)
        wait(game, 1)
        self.assertFalse(fan.wet)
        game.boom(fan.by + 10, 3)
        wait(game, 1)
        self.assertTrue(fan.wet)
        self.assertIsNone(fan.umbrella)

    def test_the_duck_jumps_off_the_water_again(self):
        game, s = self.on_the_board()
        s.kind, s.level = "duck", 2
        game.leaves(s)
        until(game, lambda: s.state == "skips", "space")
        tap(game, "space")
        self.assertEqual("flies", s.state)
        self.assertGreater(s.v, 300)

    def test_whoever_never_presses_anything_gets_no_star(self):
        game = begin(4)
        until(game, lambda: game.over, most=200)
        self.assertEqual(0, game.stars)
        self.assertTrue(all(fan.wet for fan in game.fans))              # but the last one gets them all


if __name__ == "__main__":
    unittest.main()
