"""Latino Club: what keeps a kite up, what pushes a top out, how the giant falls and how the line walks."""
import math
import os
import random
import unittest

import minigame
from tests import pump

if not any(os.path.isdir(os.path.join(r, "latino-club")) for r in pump.ROOTS):
    raise unittest.SkipTest("latino club isn't here")


def begin(year):
    random.seed(1)
    pump.load("latino-club")
    game = __import__("island").party(year)
    pump.begin(game)
    return game


def wait(game, seconds, **hands):
    for step in range(round(seconds * 60)):
        minigame._step(game, dict({"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}, **hands))


def does(game, *event):
    """One press or one click."""
    wait(game, 1 / 60, e=[list(event)])
    wait(game, 0.05)


def until(game, test, seconds=30):
    for step in range(seconds * 60):
        if test():
            return True
        wait(game, 1 / 60)
    return False


class LatinoClub(unittest.TestCase):
    def test_nothing_goes_wrong_before_somebody_does_something(self):
        for year in (1, 2, 3, 4):
            game = begin(year)
            wait(game, 9)
            self.assertFalse(game.over)
            self.assertLessEqual(game.score, 20)
            self.assertEqual(0, len(getattr(game, "cuts", ())))

    def test_every_kite_has_its_own_word_and_the_butterfly_is_always_the_papalote(self):
        for n in range(6):
            game = begin(1)
            words = {k.word: k.picture for k in game.nines}
            self.assertEqual(9, len(words))
            self.assertEqual(("k-butterfly", "k-parrot", "k-star"), (words["Papalote"], words["Papagayo"], words["Cometa"]))
            self.assertEqual(9, len(set(words.values())))

    def test_only_a_fast_kite_makes_wind(self):
        game = begin(1)
        game.went, k = 0, game.nines[1]
        game.comes(k)
        game.v, game.bent = 140, 0
        game.push(k)
        self.assertFalse(k.up)
        k.calm, game.v = 0, 260
        game.push(k)
        self.assertTrue(k.up)
        wait(game, 1)
        self.assertGreater(k.h, 0.8)

    def ride(self):
        """The first year from the moment the biggest kite is up."""
        game = begin(1)
        game.went, game.mode = 0, "pull"
        for k in game.nines:
            game.comes(k, 1.)
        game.big = minigame.Actor("big_kite", 320, 150, joint="middle", layer="floor", shadow=False)
        game.run(game.lift_off())
        wait(game, 1 / 60)
        return game, game.swing

    def test_the_big_one_comes_up_and_there_is_a_swing_on_it(self):
        game = begin(1)
        game.auto = True
        self.assertTrue(until(game, lambda: game.mode == "ride", 130))
        self.assertTrue(until(game, lambda: game.swing.play_, 15))
        self.assertTrue(until(game, lambda: game.over, 20))

    def test_they_all_sit_on_the_swing_and_no_rope_ends_at_somebody(self):
        game, swing = self.ride()
        self.assertTrue(until(game, lambda: swing.there, 15))
        for way in (1, -1, 1, -1, 1):
            wait(game, 1.2, m=(way, 0))
            y = swing.seat.y - swing.seat.z
            for n, one in enumerate(swing.riders):
                self.assertEqual(1, one.alpha)
                lean = math.radians(swing.seat.angle)
                self.assertLess(abs(one.y - one.z - y - (one.x - swing.seat.x) * math.tan(lean)), 8)
            ends = [p for p in swing.rope.points if p]
            self.assertEqual(4, len(ends))
            for (x0, y0), (x1, y1) in (ends[:2], ends[2:]):         # a rope behind a head looks like it ends there
                for one in swing.riders:
                    for up in range(20, 70, 6):
                        x, y = one.x - math.sin(lean) * -up, one.y - one.z - math.cos(lean) * up
                        off = abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / math.hypot(x1 - x0, y1 - y0)
                        self.assertGreater(off, 24)

    def test_nobody_flies_through_somebody_on_a_roof(self):
        game, swing = self.ride()
        roofs = [k.who for k in game.nines if k.who.y < 290]
        while not swing.there:
            wait(game, 1 / 60, m=(1 if swing.w > 0 else -1, 0))
            for one in swing.riders:
                for other in roofs:
                    if one.alpha and other.alpha and other.y - other.z < 330:
                        self.assertGreater(abs(one.x - other.x), 36)
        for a, b in zip(swing.riders, swing.riders[1:]):
            self.assertGreater(b.x - a.x, 32)

    def test_they_keep_a_place_free_until_he_gets_on(self):
        game, swing = self.ride()
        self.assertTrue(until(game, lambda: swing.waits_, 8))
        self.assertEqual([1, 1, 0, 1, 1, 1], [one.alpha for one in swing.riders])
        does(game, "press", "space")
        self.assertTrue(until(game, lambda: swing.riders[2].alpha, 1))
        game, swing = self.ride()                                    # and whoever doesn't press anything gets on a little later
        self.assertTrue(until(game, lambda: swing.waits_, 8))
        self.assertTrue(until(game, lambda: swing.riders[2].alpha, 5))

    def test_the_mouse_swings_too(self):
        game, swing = self.ride()
        self.assertTrue(until(game, lambda: swing.play_, 25))
        high = 0
        for n in range(500):
            wait(game, 1 / 60, p=(320 + (200 if swing.w > 0 else -200) + n % 2, 200, False))
            high = max(high, abs(swing.a))
        self.assertGreater(math.degrees(high), 18)

    def test_the_swing_goes_high_when_he_leans_along_with_it(self):
        highest = []
        for leans in (lambda s: 0, lambda s: 1, lambda s: 1 if s.w > 0 else -1):
            game, swing = self.ride()
            until(game, lambda: swing.there, 15)
            high = 0
            while swing.play_:
                wait(game, 1 / 60, m=(leans(swing), 0))
                high = max(high, abs(math.degrees(swing.a)))
            highest.append(high)
        self.assertLess(highest[0], 15)
        self.assertLess(highest[1], 19)
        self.assertGreater(highest[2], 22)

    def test_a_slam_only_pushes_one_out_when_he_stands_closer_to_the_middle(self):
        for mine, out in ((112, 1), (196, 0)):
            game = begin(2)
            tops = __import__("tops")
            game.mode, game.since = "last", 0
            t = tops.Top("blue", 150, 0)
            game.tops[:] = [game.me_, t]
            game.me_.u, game.me_.v, game.me_.air, game.up, game.power_ = mine, 0, True, 0.6, 1.
            game.slam()
            game.since = None
            wait(game, 1.2)
            self.assertEqual(out, game.outs)

    def test_the_first_one_is_easy(self):
        game = begin(2)
        wait(game, 0.7, h=("space",))
        self.assertEqual(0, game.hits)
        wait(game, 1.5)
        self.assertEqual((1, 1), (game.hits, game.outs))

    def test_the_biggest_one_falls_over_even_when_nobody_helps(self):
        game = begin(2)
        self.assertTrue(until(game, lambda: game.mode == "all", 130))
        self.assertTrue(until(game, lambda: game.over, 40))
        self.assertLess(game.outs, 8)

    def carry(self, seconds, up=False, runs=True):
        """Somebody who looks a moment ahead and runs under the head. It keeps whether each hand was high, and whether the paws were."""
        game, touched = begin(3), []
        smack = game.smack
        game.smack = lambda one, n=1: (touched.append((bool(one.high), bool(game.raised))), smack(one, n))
        game.run(game.play())
        before = game.leans()
        for step in range(round(60 * seconds)):
            lean = game.leans()
            soon, before = lean + (lean - before) * 24, lean
            way = runs * ((soon > 3) - (soon < -3))
            wait(game, 1 / 60, m=(way, 0), h=("space",) if up and step // 60 % 2 else ())
        return game, touched

    def test_the_giant_only_stays_up_when_somebody_runs_where_it_leans(self):
        self.assertEqual(0, self.carry(12)[0].falls)
        self.assertLess(0, self.carry(12, runs=False)[0].falls)

    def test_a_star_stays_when_the_giant_falls(self):
        for had, has in ((46, 45), (45, 45), (60, 58), (1, 0), (0, 0)):
            game = begin(3)
            game.hands = had
            game.goes_down()
            self.assertEqual(has, game.hands)

    def test_a_hand_only_counts_when_the_paw_is_as_high_as_the_hand(self):
        touched = self.carry(30, up=True)[1]
        self.assertEqual({(True, True), (False, False)}, set(touched))

    def test_nobody_on_a_balcony_stands_behind_bars(self):
        game = begin(3)
        game.people_until(6000)
        up = [one for one in game.todo if one.high]
        self.assertLess(20, len(up))
        for one in up:                                          # the railing starts at 96, and the shoulders are 33 or 40 over the feet
            self.assertLess(one.y - (40 if one.picture.startswith("judge") else 33), 90)
            self.assertLess(game.rails[0].y, one.arm.y)

    def test_nobody_waves_twice_in_the_same_picture(self):
        game = begin(3)
        game.people_until(6000)
        for camera in range(0, 5300, 40):
            seen = [one.picture for one in game.todo if camera - 20 < one.x < camera + 660]
            self.assertEqual(len(seen), len(set(seen)))

    def test_the_strings_of_paper_never_hang_in_front_of_somebody(self):
        for seed in range(6):
            game = begin(3)
            random.seed(seed)
            game.scroll, strings = 60, []
            for x in game.strings():
                strings.append(game.papers[-1].x)
                game.camera += 300
            self.assertEqual(4, len(strings))
            for x in strings:
                for one in game.todo:
                    self.assertTrue(not one.high or abs(one.x - x) > 90)

    def harbor(self):
        """The part where they dance, and everything it says when he doesn't hit a paw."""
        random.seed(1)
        pump.load("latino-club")
        game, why = __import__("island").party(3), []
        misses = game.misses
        game.misses = lambda what, side: (why.append(what), misses(what, side))

        def play():
            game.mode = "walk"
            yield from game.first_two()
            game.beat_it()
        game.play = play
        pump.begin(game)
        return game, why

    def test_the_first_two_paws_wait_until_he_has_smacked_them(self):
        game, why = self.harbor()
        wait(game, 3)
        self.assertEqual((0, None, 0), (game.first, game.song, game.hands))
        does(game, "press", "right")
        self.assertEqual((["Other side!"], 0), (why, game.hands))
        does(game, "press", "left")
        self.assertEqual(1, game.hands)
        wait(game, 1)
        does(game, "press", "right")
        self.assertEqual(2, game.hands)
        self.assertTrue(until(game, lambda: game.song, 2))

    def test_his_paw_really_goes_up_to_the_other_one(self):
        game, why = self.harbor()
        self.assertTrue(until(game, lambda: game.first == 0 and game.pals[0].arm[1] > 0.95, 5))
        wait(game, 0.1, e=[["press", "left"]])
        mine, theirs = game.giant.paw(0), game.pals[0].paw(1)
        self.assertLess(0.9, game.giant.arm[0])
        self.assertLess(abs(mine[0] - theirs[0]) + abs(mine[1] - theirs[1]), 45)

    def dance(self, off, seconds=30, other=False):
        """Somebody who presses that many seconds after the beat, or the other key."""
        game, why = self.harbor()
        self.assertTrue(until(game, lambda: game.song, 20))
        last = None
        for step in range(60 * seconds):
            it = game.beats[0] if game.beats else None
            if it and it[0] != last and (it[0] - game.now) * 60 / game.song.speed < -off:
                last = it[0]
                side = 1 - it[1] if other and it[1] < 2 else it[1]
                wait(game, 1 / 60, e=[["press", ("left", "right", "space")[side]]])
            else:
                wait(game, 1 / 60)
        return game, why

    def test_right_on_the_beat_counts_double_and_a_bit_off_still_counts(self):
        right, a_bit = self.dance(0.06)[0], self.dance(-0.17)[0]
        self.assertLess(1.8 * a_bit.hands, right.hands)
        self.assertLess(40, a_bit.hands)

    def test_whoever_is_early_or_on_the_wrong_side_sees_why(self):
        game, why = self.dance(-0.32)
        self.assertEqual(({"Early!"}, 0), (set(why), game.hands))
        game, why = self.dance(0.06, 20, other=True)
        self.assertEqual({"Other side!"}, set(why))

    def test_hitting_all_the_keys_gets_him_nowhere_in_the_harbor(self):
        game, why = self.harbor()
        for step in range(60 * 34):
            wait(game, 1 / 60, e=[["press", ("left", "right", "space")[step // 5 % 3]]] if step % 5 == 0 else [])
        self.assertLess(game.hands, 15)
        self.assertLess(20, len(why))

    def test_nobody_gets_in_line_until_he_walks(self):
        game = begin(4)
        game.run(game.play())
        wait(game, 12)
        self.assertEqual(0, len(game.mine.people))

    def test_everybody_in_line_walks_exactly_where_he_walked(self):
        game = begin(4)
        for one in list(game.waiting)[:4]:
            game.waiting.remove(one)
            game.join(one)
        wait(game, 3, m=(1, 0))
        for i, one in enumerate(game.mine.people):
            x, y, z = game.mine.path[len(game.mine.path) - 1 - (i + 1) * game.mine.gap]
            self.assertTrue(abs(one.x - x) < 7 and abs(one.y - y) < 7, (i, one.x, x, one.y, y))

    def test_right_behind_their_first_one_is_close_enough_and_further_back_costs_three(self):
        for spot, ends in ((1, "won"), (4, "bumped")):
            game = begin(4)
            for one in list(game.waiting):
                game.waiting.remove(one)
                game.join(one)
            game.awake, game.safe, game.others = 4, -1, []
            game.comes("seniors", 100)
            line = game.others[0]
            for i, one in enumerate(line.people):          # they stand in a row, and he steps right into it
                one.x, one.y = 1000 + 40 * i, 200
            line.first.x, line.first.y = 960, 200
            game.thor.x, game.thor.y = line.people[spot].x, 200
            for one in game.mine.people:
                one.x, one.y = 300, 280
            had = len(game.mine.people)
            game.wanders(line, 0)
            self.assertEqual(ends, "won" if len(game.mine.people) > had else "bumped")
            if ends == "bumped":
                self.assertEqual(had - 3, len(game.mine.people))

    def test_it_ends_early_when_nobody_is_left(self):
        game = begin(4)
        dance = __import__("dance")
        due, dance.LINES[:] = list(dance.LINES), []
        try:
            wait(game, 1.5)
            for one in list(game.waiting):
                game.waiting.remove(one)
                game.join(one)
            game.coming = 0
            wait(game, 0.5)
            self.assertLess(game.clock, 4.01)
            self.assertEqual(True, game.all_in)
            self.assertTrue(until(game, lambda: game.over, 40))
        finally:
            dance.LINES[:] = due

    def test_nobody_stands_on_the_bench_around_the_tree(self):
        game = begin(4)
        dance = __import__("dance")
        game.thor.x, game.thor.y = 688, 262
        for one in list(game.waiting):
            game.waiting.remove(one)
            game.join(one)
        for step in range(5 * 60):
            wait(game, 1 / 60, m=(0, -1) if step < 200 else (1, 0))
            self.assertTrue(dance.outside(game.thor.x, game.thor.y))
        game.clock = 0.01
        for step in range(8 * 60):
            wait(game, 1 / 60)
            self.assertTrue(all(dance.outside(one.x, one.y) for one in game.ring or ()))
        self.assertTrue(game.ring)

    def test_the_longer_you_run_the_shorter_the_line_gets_but_five_always_stay(self):
        game = begin(4)
        for one in list(game.waiting)[:7]:
            game.waiting.remove(one)
            game.join(one)
        game.waiting, had = [], len(game.mine.people)
        wait(game, 2.6, h=("space",))
        self.assertLess(len(game.mine.people), had)
        game.lose(99)
        self.assertEqual(5, len(game.mine.people))
        self.assertEqual(had, game.score)               # the longest line counts, so a star he has stays


if __name__ == "__main__":
    unittest.main()
