"""Game Design. tests/plays/game-design.py plays both years, and python tools/lazy.py game-design says who may win them."""
import math
import os
import random
import runpy
import unittest

import minigame
from tests import pump
from tools import manifest, people

ISLE = next(os.path.join(r, "game-design") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "game-design")))
HERE = os.path.dirname(os.path.abspath(__file__))


def unfair(name):
    pump.load("game-design")
    return getattr(__import__("unfair"), name)


BRIDGE, HEAD, REACH, UP, WATER = unfair("BRIDGE"), unfair("HEAD"), unfair("REACH"), unfair("UP"), unfair("WATER")


def begin(year):
    pump.load("game-design")
    random.seed(4)
    return pump.begin(__import__("island").tonight(year))


def step(game, seconds, *held):
    """Some time goes by, and these keys are down."""
    way = (("right" in held) - ("left" in held), ("down" in held) - ("up" in held))
    for n in range(int(seconds * 60)):
        minigame._step(game, {"h": list(held), "m": way, "p": None, "e": [], "n": 1})


def play(year, who, until, seconds=200):
    """One of the test people plays until something is true."""
    game = begin(year)
    me = people.PEOPLE[who](1, runpy.run_path(os.path.join(HERE, "plays", "game-design.py"))["plays"])
    ticks = 0
    while not game.over and ticks < seconds * 60 and not until(game):
        now = ticks / 60
        events = me.do(game, now)
        held = [k for k, t in me.down.items() if t > now and k != "mouse"]
        way = (("right" in held) - ("left" in held), ("down" in held) - ("up" in held))
        minigame._step(game, {"h": held, "m": way, "p": me.mouse, "e": events, "n": me.tick})
        ticks += me.tick
    return game


class GameDesign(unittest.TestCase):
    def test_everything_stands_still_while_he_holds_e(self):
        game = play(1, "good", lambda g: g.halt.on, 30)
        step(game, 0.5, "e")
        legs = game.legs
        was = (legs.x, legs.y)
        step(game, 2, "e")
        self.assertEqual(was, (legs.x, legs.y))
        self.assertEqual(0, game.halt.flow)

    def test_the_dots_end_where_he_lands(self):
        from legs import Ledge, Legs
        legs = Legs(60, 100, 205, 460)
        legs.way = 1
        legs.vx = 205
        rock = Ledge(180, 130, 90)
        legs.leap()
        points, there, seconds = legs.path([rock])
        self.assertIs(rock, there)
        for n in range(200):
            legs.step(1 / 60, 1, True, [rock])
            if legs.on:
                break
        self.assertIs(rock, legs.on)
        self.assertLess(abs(points[-1][0] - legs.x), 8)

    def test_it_is_never_too_late_once_everything_stands_still(self):
        stopped = 0
        for late in range(200, 640, 4):
            game = begin(1)
            game.misses = 0
            while not game.free or game.legs.x < 138:
                step(game, 1 / 60, *(["right"] if game.free else []))
            game.press("space")
            step(game, 0.36, "right", "space")
            # his five seconds are over, and then he falls and holds E at the very last moment
            game.slow_for = 0
            step(game, late / 1000, "right")
            step(game, 0.5, "right", "e")
            if game.halt.on:
                stopped += 1
                self.assertTrue(game.halt.handle.can(), "he stopped it %d ms after the top, and nothing helps him any more" % late)
                game.pull_second(game.halt.handle.right())
                step(game, 0.1, "e")
                self.assertIs(game.lands, game.second)
        self.assertGreater(stopped, 40)

    def test_the_dots_never_promise_too_much(self):
        from legs import Ledge, Legs
        chance = random.Random(1)
        for n in range(1500):
            rock = Ledge(chance.uniform(150, 460), chance.choice((120, 176, 190, 206, 212)), chance.choice((112, 132, 170)))
            legs = Legs(140 + n % 20, 206, 205, 460)
            legs.vx = chance.choice((205, 150, 90))
            legs.leap()
            legs.keeps = legs.thrown = True
            there = legs.path([rock])[1]
            while not legs.on and legs.y < 400:
                legs.step(1 / 60, 0, True, [rock])
            self.assertFalse(there and not legs.on, "the dots end on the rock, and he falls past it: %d %d %d" % (n, rock.x, rock.y))

    def test_nobody_is_stuck_who_only_runs(self):
        game = begin(1)
        step(game, 75, "right")
        self.assertGreater(game.wall, 0, "he runs into the first gap again and again")

    def test_the_dots_are_right_when_he_lets_go_of_jump(self):
        for hand in ((), ("right",), ("right", "space")):
            game = play(1, "good", lambda g: g.halt.on and g.halt.moved and g.lands, 40)
            legs = game.legs
            self.assertLess(legs.vy, 0)
            points, there, seconds = legs.path(game.ledges)
            step(game, 0.05, "e")
            n = 0
            while not legs.on and n < 200:
                step(game, 1 / 60, *hand)
                n += 1
            self.assertIs(legs.on, there, "with %s he lands somewhere else than the dots said" % (hand,))
            self.assertLess(abs(points[-1][0] - legs.x), 16, hand)

    def test_somebody_who_tries_gets_to_the_ship_and_beats_him(self):
        for year in (1, 2):
            game = play(year, "good", lambda g: False)
            self.assertTrue(game.over, year)
            self.assertGreaterEqual(game.stars, 1, year)

    def test_nobody_gets_away_without_a_warning(self):
        game = begin(2)
        step(game, 2.5, "left")
        self.assertTrue(game.hero.flat)
        self.assertEqual(0, game.warning)

    def test_the_less_he_warns_the_more_it_counts(self):
        game = begin(2)
        for tenths, hearts in ((3, 4), (6, 4), (7, 3), (10, 3), (11, 2), (20, 2)):
            game.warn(tenths)
            self.assertEqual(hearts, game.worth())

    def test_the_mouse_can_do_it_too(self):
        # he takes the arm with the mouse and pulls it to the right
        game = play(2, "good", lambda g: g.waits(), 30)
        x, y = game.halt.handle.spot()
        for n in range(150):
            at = (x + min(n, 100), y + 10, True)
            events = [["click", x, y + 10, []]] if n == 0 else []
            minigame._step(game, {"h": [], "m": (0, 0), "p": at, "e": events, "n": 1})
        self.assertGreater(game.warning, 0.4)
        # and holds it down where he wants to run
        for n in range(60):
            minigame._step(game, {"h": [], "m": (0, 0), "p": (x, y, False), "e": [], "n": 1})
        was = game.hero.x
        for n in range(20):
            minigame._step(game, {"h": [], "m": (0, 0), "p": (600, 270, True), "e": [], "n": 1})
        self.assertGreater(game.hero.x, was)

    def test_a_whale_that_is_too_strong_never_gets_a_green_line(self):
        # above 7 he only gets as far as the leaves
        game = play(1, "slow", lambda g: g.tried and g.back and g.legs.on is g.back)
        for n in range(1, 11):
            game.strength = n
            self.assertEqual(5 <= n <= 7, game.throw()[1] is game.ledges[-1], n)
            self.assertEqual(not 5 <= n <= 7, game.halt.handle.needed(), n)

    def test_it_says_when_the_gate_is_shut_again(self):
        game = play(1, "good", lambda g: g.gate_open)
        said = []
        game.call = lambda text=None, *more, **also: said.append(text)
        step(game, 5)
        self.assertEqual(["It's shut again. Jump on the button."], said)

    def test_one_jump_next_to_his_dizzy_head_is_enough(self):
        game = play(2, "slow", lambda g: g.fight and 1 < g.dizzy < 3 and g.hearts > 5 and not g.hero.arc and not g.hero.flat)
        had = game.hearts
        game.hero.x = HEAD[0] + 70
        minigame._step(game, {"h": ["space"], "m": (0, 0), "p": None, "e": [["press", "space"]], "n": 1})
        step(game, 0.6)
        self.assertLess(game.hearts, had)

    def test_nobody_beats_him_by_only_hammering_space(self):
        # he gives him 20 hearts, never takes a step and presses space five times a second
        game, before, last = begin(2), [], 0
        while not game.over and game.time < 200:
            h, keys = game.halt.handle, []
            if h and (game.halt.on or h.needed()):
                far = {20: 6, 40: 10}.get(h.high, 20) - h.value
                keys = ["e", "right" if far > 0 else "left"] if abs(far) >= 0.6 else []
            elif game.time - last > 0.2:
                last, keys = game.time, ["space"]
            way = (("right" in keys) - ("left" in keys), 0)
            minigame._step(game, {"h": keys, "m": way, "p": None, "e": [["press", k] for k in keys if k not in before and k != "e"], "n": 1})
            before = keys
        self.assertLess(game.stars, 2)

    def test_the_bridge_to_the_bell_stays_until_he_was_up_there(self):
        # he reads the line for ten seconds first, and it's still there
        game = play(2, "good", lambda g: g.bridge)
        self.assertTrue(game.bridge)
        game.hero.x, game.hero.y, game.hero.z, game.hero.arc = 200, 285, 0, None
        step(game, 10)
        self.assertEqual("stuck", game.does[1][0])
        self.assertFalse(game.rang)
        for n in range(40):
            dx, dy = BRIDGE[0] - game.hero.x, BRIDGE[1] - game.hero.y
            step(game, 0.1, *(["right"] if dx > 8 else ["left"] if dx < -8 else []), *(["down"] if dy > 8 else ["up"] if dy < -8 else []))
            if game.climb or game.hero.arc:
                break
        step(game, 1)
        self.assertTrue(game.climb or game.rang)
        step(game, 4)
        self.assertTrue(game.rang)

    def test_whoever_already_stands_at_the_bridge_gets_on_it(self):
        game = play(2, "good", lambda g: g.bridge)
        game.hero.x, game.hero.y, game.hero.z, game.hero.arc = 200, 285, 0, None
        step(game, 3)
        self.assertFalse(game.climb or game.hero.arc)
        game.hero.x, game.hero.y = BRIDGE[0] + 7, BRIDGE[1] + 13
        step(game, 4)
        self.assertTrue(game.rang)

    def test_he_always_sees_the_bump_in_the_arm_come(self):
        # the bump that throws him off needs more than half a second to get to him, every time
        waits, was = [], [None]

        def watch(game):
            if game.climb and not was[0] and game.hump is not None:
                waits.append((game.climb[1] - game.hump) / (UP + 4.5))
            was[0] = game.climb
        play(2, "normal", watch)
        self.assertGreater(len(waits), 1)
        self.assertGreater(min(waits), 0.5)

    def test_his_arms_are_never_stumps(self):
        # wherever he hits, the arm is long, and it begins behind the splash
        game = begin(2)
        step(game, 1)
        for i, (low, high) in enumerate(REACH):
            for x in range(low, high + 1, 10):
                for y in (244, 266, 288):
                    game.does[i] = ["stuck", 0, (x, y)]
                    game.swing(i, 1 / 60)
                    spots = game.arms[i].spots
                    self.assertGreater(sum(math.dist(a[:2], b[:2]) for a, b in zip(spots, spots[1:])), 130, (i, x, y))
                    self.assertEqual(0, game.arms[i].parts[0].alpha)
                    self.assertLess(game.arms[i].parts[2].y, WATER)

    def test_a_star_hangs_over_every_heart_that_brings_one(self):
        game = play(2, "normal", lambda g: g.marks)
        self.assertEqual([round(game.row[n - 1].x) for n in (8, 14, 20)], [round(m.x) for m in game.marks])
        for hearts, words in ((20, "20 hearts, 3 stars"), (14, "14 hearts, 2 stars"), (13, "13 hearts, 1 star"), (7, "7 hearts, no star"), (1, "1 heart, no star")):
            self.assertEqual(words, game.priced(hearts))

    def test_nobody_reads_minus_nothing(self):
        game = play(2, "normal", lambda g: g.fight)
        game.minus.text, game.minus_at = "", -9
        game.hearts = 1
        game.loses(3, 268, 100)
        self.assertEqual("", game.minus.text)
        game.hearts = 6
        game.loses(3, 268, 100)
        self.assertEqual("-3 hearts", game.minus.text)
        # a friend lands on him right after that
        game.loses(1, 268, 100)
        self.assertEqual("-4 hearts", game.minus.text)

    def test_nothing_hangs_in_front_of_him_on_the_head(self):
        for who in ("normal", "good"):
            game = play(2, who, lambda g: g.fight and g.hero.arc and g.hero.arc[1][0] == HEAD[0])
            self.assertTrue(game.fight)
            self.assertIsNone(game.line)
            for heart in game.row:
                self.assertLess(heart.x + 10, HEAD[0] - 18)
            self.assertLess(min(one.y for one in game.marks), 60)

    def test_thirty_hearts_fit_on_the_left_too(self):
        game = play(2, "normal", lambda g: g.fight)
        spots = [game.place(i) for i in range(30)]
        self.assertEqual(30, len(set(spots)))
        self.assertLess(max(x for x, _ in spots), HEAD[0] - 28)
        self.assertLess(max(y for _, y in spots), 100)

    def test_the_boss_shows_the_key_for_everything(self):
        seen = {}
        game = play(2, "normal", lambda g: seen.setdefault(g.tip.text, g.tip.alpha) and False or g.dawn)
        self.assertTrue(game.dawn)
        for word in ("Run", "Up his arm", "Jump", "Hit it", "Under it"):
            self.assertTrue([text for text in seen if text.endswith("] " + word)], word)

    def test_the_first_light_waits_until_he_is_out(self):
        game = play(2, "normal", lambda g: g.patient)
        game.warning = 0.5
        game.halt.on = False
        x = game.does[1][2][0]
        game.does[1] = ["warn", 1, (x, game.hero.y)]
        game.hero.x = x
        game.swing(1, 0.01)
        self.assertEqual("warn", game.does[1][0])
        game.hero.x = x + 70
        game.swing(1, 0.01)
        self.assertEqual("slam", game.does[1][0])

    def test_whoever_does_nothing_still_gets_to_the_end_of_the_boss(self):
        game = begin(2)
        step(game, 300)
        self.assertTrue(game.over)
        self.assertEqual(0, len(game._done))
        self.assertEqual(7, game.full)

    def test_whoever_only_hits_space_gets_out_of_breath(self):
        game = play(2, "normal", lambda g: g.fight)
        game.bridge = False
        for n in range(60):
            game.leaps()
        self.assertGreaterEqual(game.wild, 4)
        self.assertTrue(game.puffs())
        # and a few seconds later he can jump again
        game.wild = max(0, game.wild - 0.4 * 6)
        self.assertFalse(game.puffs())

    def test_the_signs_of_the_boss_say_what_is_enough(self):
        game = begin(2)
        self.assertEqual(["0.4 s, too short", "0.6 s, hard for you", "0.9 s, good", "1.5 s, easy for you"], [game.how_long(n) for n in (4, 6, 9, 15)])
        self.assertEqual(["40 balls, too many", "6 balls, good", "1 ball, too few"], [game.how_much(n) for n in (40, 6, 1)])

    def test_nobody_stands_in_front_of_him_in_the_last_picture(self):
        game = play(2, "good", lambda g: g.dawn)
        for x in (100, 330, 480, 600):
            for one in game.mates:
                one.x = x
            game.hero.x, game.hero.arc = x, None
            step(game, 1.5)
            self.assertGreater(abs(game.mates[1].x - game.hero.x), 50, x)

    def test_nobody_skips_the_whale(self):
        # he just runs on over her back, with and without two misses before. after two his legs jump
        # by themselves at an edge, and if that got him over he'd never find out what the sign is for
        for misses in (0, 2):
            game = play(1, "normal", lambda g: g.back and g.legs.on is g.back)
            game.misses = misses
            far = game.ledges[-1]
            for n in range(40):
                step(game, 0.05, "right", *(["space"] if n % 4 > 1 else []))
                self.assertLess(game.legs.x, far.x, misses)

    def test_she_blows_again_when_he_makes_her_stronger_in_the_air(self):
        # the dots say he gets over, so he has to, wherever he stopped and with the arrow still down
        for wait in (0, 3, 6, 9, 12, 15, 18):
            game = play(1, "normal", lambda g: g.back and g.tried > 0 and not g.legs.on)
            far, lost = game.ledges[-1], game.misses
            step(game, wait / 60, "right")
            for n in range(90):
                if game.strength < 6:
                    step(game, 1 / 30, "e", "up")
            step(game, 0.1, "e")
            self.assertTrue(game.over_her(), wait)
            self.assertIs(game.throw()[1], far, wait)
            step(game, 1.2, "right")
            self.assertLessEqual(game.misses, lost, wait)
            self.assertGreater(game.legs.x, far.x - 12, wait)

    def test_holding_the_key_works_no_matter_when_he_lands(self):
        # she blows him up, and he presses the key at some point on the way down and never lets go
        for wait in range(2, 24, 2):
            game = play(1, "normal", lambda g: g.back and g.tried > 0 and not g.legs.on)
            step(game, wait / 60)
            stopped = 0
            for n in range(30):
                step(game, 0.1, "e")
                stopped += game.halt.on
            self.assertGreater(stopped, 10, wait)

    def test_he_stays_in_the_picture_on_the_moon(self):
        game = play(1, "normal", lambda g: g.wall == 2560 and g.legs.on)
        most = 0
        for n in range(80):
            step(game, 0.1, "right")
            if game.wall != 2560 or game.flight:
                break
            most = max(most, game.legs.x - game.eye)
        self.assertGreater(most, 560)
        self.assertLess(most, 615)

    def test_no_rock_is_cut_in_two(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("no pillow here")
        for name in "abcdefg":
            file = os.path.join(ISLE, "art", "rock-%s.png" % name)
            with open(file, "rb") as f:
                if f.read(4) == b"BLHS":
                    self.skipTest("the pictures are locked")
            im = Image.open(file).convert("RGBA")
            im = im.crop((0, 0, im.width // 2, im.height)).getchannel("A")
            rows = [im.crop((0, y, im.width, y + 1)).getbbox() is not None for y in range(im.height)]
            self.assertNotIn(True, rows[rows.index(False):] if False in rows else [], name)

    def test_the_sun_comes_up_by_itself(self):
        game = play(2, "good", lambda g: g.fight)
        step(game, 70)
        self.assertTrue(game.over)
        self.assertEqual(0, game.stars)

    def test_he_has_five_seconds_no_matter_which_key_he_lets_go_of(self):
        for let in (0, 0.3, 1, 9):
            game = begin(1)
            halt, ticks, slow = game.halt, 0, None
            while slow is None:
                run = ["right"] if game.free else []
                step(game, 1 / 60, *(run + (["space"] if not game.legs.on else [])))
                if game.free and game.legs.on and game.legs.x > 138:
                    game.press("space")
                ticks += 1
                self.assertLess(ticks, 900, "time never got slow")
                slow = 0 if halt.lazy < 1 else None
            while slow < 4.8:
                step(game, 0.1, *(["right"] if slow < let else []))
                slow += 0.1
                self.assertLess(halt.lazy, 1, "he let go after %s s, and the sign was gone after %.1f s" % (let, slow))
                self.assertTrue(halt.handle.needed() and halt.handle.can())

    def test_while_it_counts_nobody_is_there_yet(self):
        thor = begin(1).thor
        self.assertLess(thor.y - thor.z, -10, "his head sticks out while it counts 3, 2, 1")
        boss = begin(2)
        for one in [boss.head.head] + boss.head.eyes + [part for arm in boss.arms for part in arm.parts] + [foam for foam, _, _ in boss.foam]:
            self.assertEqual(one.alpha, 0, one.picture)

    def test_he_comes_up_behind_the_white_water(self):
        ROOTS = unfair("ROOTS")
        game = begin(2)
        seen = set()
        while not game.here:
            step(game, 1 / 60)
            head = game.head.head
            if head.alpha and game.down:
                seen.add(head.picture)
                self.assertLess(head.y - head.z, 236, "his chin shows under the white water")
            for i, arm in enumerate(game.arms):
                for one, (x, y, _) in zip(arm.parts, arm.spots):
                    self.assertFalse(one.alpha and y > ROOTS[i][1] + 10, "a piece of his arm shows under the water")
        self.assertEqual(len(seen), 8, "he comes up in %d steps" % len(seen))
        step(game, 0.1)
        self.assertEqual(game.head.head.picture, "whole-face-line")
        self.assertEqual([part.alpha for part in game.arms[0].parts], [0] + [1] * 13)

    def test_lightning_is_never_gray(self):
        game = begin(2)
        lit = 0
        for n in range(600):
            step(game, 1 / 60)
            if game.flashed:
                lit += 1
                self.assertEqual(game.darkness, 0, "a dark sheet lies over the lightning")
        self.assertGreater(lit, 8)
        self.assertEqual(game.darkness, 0.34)

    def test_nobody_who_plays_gets_cut_off(self):
        game = begin(1)
        for n in range(24):
            step(game, 5, "right")
            step(game, 5)
        self.assertFalse(game.over)
        step(game, 46)
        self.assertTrue(game.over, "nobody is there any more, and it never ends")
        self.assertEqual(game.stars, 0)

    def test_the_hearts_fall_behind_the_sign(self):
        game = play(2, "normal", lambda game: game.hearts < 500 and game.fallen)
        self.assertTrue(game.fallen)
        for one, _, _, _ in game.fallen:
            self.assertIsNone(one.layer, "a heart over the sign he has to read")

    def test_there_is_always_a_spot_that_catches_everybody(self):
        # one of them is often still on his way to the rock before, and then it's his next jump that counts
        for name, wide in (("the second rock", 112), ("the ship", 126)):
            game = play(1, "good", lambda g: g.goal_ledge and g.goal_ledge.wide == wide and g.halt.on)
            handle = game.halt.handle
            catches = []
            for value in range(int(handle.low), int(handle.high), 2):
                handle.put(value)
                if game.everybody():
                    catches.append(value)
            self.assertGreater(len(catches), 12, name)

    def test_whoever_gets_the_ship_stays_on_it(self):
        # also when he only just gets the end of the deck
        game = play(1, "good", lambda g: g.goal_ledge and g.goal_ledge.wide == 126 and g.halt.on)
        handle = game.halt.handle
        far = [v for v in range(0, 220) if handle.put(v) or game.legs.path(game.ledges)[1] is game.goal_ledge]
        for value in (far[0], far[-1]):
            game = play(1, "good", lambda g: g.goal_ledge and g.goal_ledge.wide == 126 and g.halt.on)
            game.halt.handle.value = value
            game.halt.handle.put(value)
            # everything is slow for a while, because he could still stop it
            step(game, 8)
            self.assertIs(game.goal_ledge, game.legs.on, value)

    def test_the_wave_goes_along_when_the_view_slides_on(self):
        game = play(1, "good", lambda g: g.wall == 640 and g.wave and g.wave[0] > 0.1)
        paper = [p for p in game.papers if p.bits][0]
        game.eye += 90
        game.moved = True
        step(game, 0.02)
        self.assertLess(paper.under.x, 320)
        self.assertEqual({round(paper.under.x - 320)}, {round(bit[0].x - bit[3]) for bit in paper.bits})

    def test_the_gate_waits_longer_for_whoever_missed_it_twice(self):
        game = play(1, "good", lambda g: g.wall == 1280 and g.then == 3 and g.gate_open)
        times = []
        for n in range(4):
            times.append(round(game.gate_open, 1))
            game.gate_open = 0
            game.push()
        self.assertEqual(sorted(times), times)
        self.assertGreater(times[-1], times[0] + 0.8)

    def test_the_front_of_the_wave_is_gold(self):
        # flash() is always white in the browser, and a white cloud in the middle of the picture looks like a mistake
        game = play(1, "good", lambda g: g.wave and g.wave[0] > 0.3)
        self.assertTrue([bit for paper in game.papers for bit in paper.bits if "-g" in bit[0].picture])

    def test_a_friend_in_the_air_never_covers_the_coins(self):
        """He flies right through the corner where the number is, so it goes out of his way and comes back."""
        game = begin(1)
        body = type(game.many.coin)("coin-0", 34, 236)
        body.z = 236 - 120
        for _ in range(30):
            game.many.make_room([body], 1 / 60)
        self.assertGreater(game.many.coin.x - 9, body.x + 22)
        self.assertEqual(game.many.coin.x + 13, game.many.text.x)
        body.z = 0
        for _ in range(30):
            game.many.make_room([body], 1 / 60)
        self.assertEqual(20, game.many.coin.x)

    def test_nobody_runs_past_the_button(self):
        game = play(1, "good", lambda g: g.wall == 1280 and g.legs.on is g.floor or g.pushed)
        game = begin(1) if game.floor is None else game
        game.legs.x, game.legs.on, game.pushed = 1310, game.floor, 0
        step(game, 2, "right")
        self.assertLess(game.legs.x, game.top.x)
        self.assertIn("space", game.tip.text)
        game.press("space")
        step(game, 1.2, "right")
        self.assertIs(game.top, game.legs.on)
        self.assertEqual(1, game.pushed)

    def test_the_first_rock_stops_where_it_is_right(self):
        game = play(1, "good", lambda g: g.halt.on, 30)
        step(game, 2.5, "e", "left")
        self.assertIn("Let go", game.halt.sign.text)
        step(game, 4)
        self.assertIs(game.second, game.legs.on)

    def test_the_number_on_the_moon_is_never_behind_the_others(self):
        game = play(1, "normal", lambda g: g.wall == 2560 and g.halt.handle and g.legs.on)
        game.legs.x = game.eye + 50
        step(game, 0.5, "e")
        self.assertIn("gravity", game.halt.sign.text)
        self.assertLess(game.halt.sign.y, 230)

    def test_the_key_over_his_head_leaves_the_coins_alone(self):
        game, seen = None, []

        def look(game):
            tip, coins = game.tip, game.many.text
            if tip.text and tip.alpha and tip.y > coins.y - 8 and tip.y - 30 < coins.y + 8:
                seen.append(tip.x - 26)
            return False
        play(1, "normal", look)
        self.assertTrue(seen)
        self.assertGreater(min(seen), 70)

    def test_when_the_yellow_bar_is_empty_his_arrow_does_not_make_him_run(self):
        game = play(1, "normal", lambda g: g.halt.limit and g.halt.on)
        self.assertEqual("time left", game.halt.rest_says.text)
        self.assertEqual(1, game.halt.rest_says.alpha)
        while not game.halt.tired:
            step(game, 1 / 60, "e", "left")
        for n in range(20):
            step(game, 1 / 60, "left")
            self.assertEqual(0, 0 if game.legs.on else game.where())
        # and whoever just keeps holding it doesn't stand there forever
        gone = 0
        while not game.where() and gone < 4:
            step(game, 1 / 60, "left")
            gone += 1 / 60
        self.assertEqual(-1, game.where())

    def test_when_he_lets_go_the_line_says_again_that_he_has_to_jump_first(self):
        said = []

        def listen(game):
            if not said:
                call = game.call
                game.call = lambda text=None, *rest, **more: said.append(text) or call(text, *rest, **more)
                said.append("")
            return game.halt.limit and game.halt.on
        game = play(1, "normal", listen)
        self.assertEqual("Pull it before the yellow bar is empty.", said[-1])
        step(game, 0.3)
        self.assertEqual("Jump! Then pull the rock to them.", said[-1])

    def test_whoever_fell_with_him_gets_another_try(self):
        game = play(1, "good", lambda g: g.goal_ledge and g.goal_ledge.wide == 132 and not g.legs.on)
        # nobody pulls on the rock, so all of them fall
        ticks = 0
        while "whale" not in [m.does for m in game.mates] and ticks < 900:
            step(game, 0.02)
            ticks += 1
        step(game, 4)
        self.assertEqual(["own"] * 3, [m.does for m in game.mates])
        # all of them can still get onto the ship, only the third star is gone
        self.assertTrue(game.fell)
        self.assertIsNotNone(game.legs.on)

    def test_the_island_is_fine(self):
        self.assertEqual([], manifest.faults(os.path.abspath(ISLE)))


if __name__ == "__main__":
    unittest.main()
