"""SkillsUSA: wires can't cross, every switch does its own thing, the program really runs, and the panther only gets over what's in her program."""
import json
import os
import random
import re
import unittest

import minigame
from tests import pump

ISLE = next(os.path.join(r, "skillsusa") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "skillsusa")))


def begin(year, seed=1, lost=0):
    random.seed(seed)
    pump.load("skillsusa")
    game = __import__("island").job(year)
    game._easier(lost)
    pump.begin(game)
    return game


def wait(game, seconds, **hands):
    """Lets some time go by, with the keys and the mouse the way hands says."""
    for step in range(round(seconds * 60)):
        minigame._step(game, dict({"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}, **hands))


def tap(game, key):
    wait(game, 1 / 60, e=[["press", key]])
    wait(game, 0.1)


# ---- year one, the ads in the sky

def draws(game, but=(), most=60):
    """Lights every lantern of the ad that's up there, in the order he'd fly them."""
    name = game.ad
    for it in list(game.lanterns):
        if (it.row, it.n) not in but and game.ad == name:
            game.light(it)
    wait(game, 0.1)


def starts(seed=1):
    """A game where the first three lanterns are lit and the clock runs."""
    game = begin(1, seed)
    for i in range(20):
        if game.clock is None:
            wait(game, 1, h=["space"])
    return game


class LookUp(unittest.TestCase):
    def test_he_only_has_to_hold_space_for_the_first_three(self):
        game = begin(1)
        wait(game, 6)
        self.assertEqual(game.score, 0)
        wait(game, 4, h=["space"])
        self.assertGreaterEqual(game.score, 3)
        self.assertIsNotNone(game.clock)

    def test_only_what_is_next_to_a_lit_one_burns(self):
        game = starts()
        lit = [o.n for o in game.lanterns if o.row == 0 and o.done]
        for it in game.lanterns:
            if it.row == 0 and not it.done:
                n = len(game.strokes[0].spots)
                self.assertEqual(it.hot, any(min(abs(it.n - k), n - abs(it.n - k)) <= (2 if abs(it.n - k) <= 2 else 1) for k in lit), it.n)
            elif it.row:
                self.assertEqual(it.hot, it.n == 0)

    def test_smoke_only_stays_between_two_lit_ones(self):
        game = starts()
        lit = {(o.row, o.n) for o in game.lanterns if o.done}
        for row, k in game.pieces:
            a, b, _ = game.strokes[row].parts[k]
            self.assertTrue((row, a) in lit and (row, b) in lit)

    def test_every_ad_can_be_flown(self):
        import sky_ads
        self.assertEqual(sorted(sky_ads.ORDER), sorted(sky_ads.ADS))
        for name in sky_ads.ADS:
            for s in sky_ads.strokes(name):
                self.assertGreater(len(s.spots), 1, name)
                for x, y in s.spots:
                    self.assertTrue(165 < x < 450 and 44 < y < 246, (name, x, y))

    def test_a_whole_one_brings_a_bunch_and_a_bad_one_is_a_potato(self):
        game = starts()
        draws(game)
        had, name = game.score, game.ad
        wait(game, 2)
        self.assertEqual(game.score, had + 8)
        self.assertEqual(game.done[0], (1, name))
        self.assertNotEqual(game.ad, name)
        game.left = 0.01
        wait(game, 0.8)
        self.assertTrue(any(a.bubble and "potato" in a.bubble[0] for a in game.harbor.people if a.bubble), [a.bubble for a in game.harbor.people])

    def test_red_smoke_stops_him_until_he_blows_it_away(self):
        game = starts()
        while game.clock > 45:
            game.clock -= 1
            wait(game, 1 / 60)
        for i in range(80):
            if not any(o.stuck for o in game.lanterns):
                wait(game, 0.1)
        it = [o for o in game.lanterns if o.stuck][0]
        self.assertFalse(it.hot)
        for r in list(game.reds):
            game.plane.x, game.plane.y = r.x, r.y
            game.blow()
        self.assertFalse(any(o.stuck for o in game.lanterns))

    def test_the_last_one_makes_it_night_and_she_is_whole_whoever_flew(self):
        for good in (True, False):
            game = starts()
            game.clock = 20.5
            wait(game, 3)
            self.assertEqual(game.ad, "panther")
            if good:
                draws(game)
            else:
                game.clock = 0.1
            wait(game, 0.3)
            self.assertTrue(game.ended)
            self.assertEqual(game.sky, "sky_night")
            wait(game, 9)
            self.assertEqual(len(game.pieces), sum(len(s.parts) for s in game.strokes))
            self.assertEqual(len(game.eyes), 4)
            wait(game, 5)
            self.assertTrue(game.over)

    def test_he_can_make_fireworks_at_the_end(self):
        game = starts()
        game.clock = 20.5
        wait(game, 2)
        draws(game)
        for i in range(120):
            if game.shots is None:
                wait(game, 0.1)
        for i in range(3):
            tap(game, "space")
            wait(game, 0.1)
        self.assertEqual(game.shots, 3)
        self.assertFalse(game.over)

    def test_he_steers_to_three_more_before_the_clock_runs(self):
        game = begin(1)
        while game.guided:
            wait(game, 0.1, h=["space"])
        self.assertTrue(game.learning)
        self.assertIsNone(game.clock)
        wait(game, 0.1)
        self.assertEqual(game.tip.text, "[space] Hold for smoke")
        game.plane.x, game.plane.y = 500, 100
        wait(game, 0.1, h=["space"])
        self.assertEqual((game.tip.text, game.here.text[-8:]), ("", "Fly here"))
        for i in range(3):
            game.light(game.next_one())
        wait(game, 0.2)
        self.assertFalse(game.learning)
        self.assertIsNotNone(game.clock)

    def test_a_lantern_without_smoke_says_why_it_stays_dark(self):
        game = starts()
        game.since, game.told = 0, -9
        it = game.next_one()
        game.plane.x, game.plane.y = it.x, it.y
        had = game.score
        wait(game, 0.1)
        self.assertEqual(game.score, had)
        self.assertEqual(game.tip.text, "[space] Hold for smoke")

    def test_no_ad_begins_right_before_the_last_one(self):
        game = starts()
        game.clock = 28
        self.assertEqual(game.what_next(), "panther")
        game.clock = 30
        self.assertNotEqual(game.what_next(), "panther")

    def test_a_lost_round_makes_it_slower_and_wider(self):
        first, later = begin(1), __import__("island").job(1)
        later._easier(2)
        pump.begin(later)
        self.assertLess(later.calm, first.calm)
        self.assertGreater(later.near, first.near)

    def test_nobody_comes_when_he_does_nothing(self):
        game = begin(1)
        for i in range(140):
            if not game.over:
                wait(game, 1)
        self.assertTrue(game.over)
        self.assertEqual(game.stars, 0)


# ---- year two, the cartoon he plays everybody in

def film(game, seconds=1, **hands):
    """Plays the film that's on to its end, with the same keys down all the time."""
    game.length = seconds
    many = len(game.films)
    wait(game, 1 / 60, e=[["press", "up"]])
    for i in range(1200):
        if len(game.films) > many:
            break
        wait(game, 1 / 60, **hands)


def put(it, x, y):
    it.x, it.y, it.floor, it.vx, it.vy, it.still = x, y, y, 0, 0, 0


def next_film(game):
    """Until the one after it can start."""
    for i in range(1200):
        if game.mode == "wait":
            return
        wait(game, 1 / 60)


class CatchYourself(unittest.TestCase):
    def test_the_film_waits_for_his_first_step(self):
        game = begin(2)
        wait(game, 4)
        self.assertEqual((game.mode, game.t, game.pieces), ("wait", 0, 0))
        wait(game, 0.5, h=("right",), m=(1, 0))
        self.assertEqual(game.mode, "run")
        self.assertGreater(game.pieces, 0)

    def test_cheese_comes_back_after_six_seconds(self):
        game = begin(2)
        wait(game, 0.5, h=("right",), m=(1, 0))
        had = game.pieces
        put(game.you, 196, 292)
        wait(game, 3)
        self.assertEqual(game.pieces, had)
        wait(game, 4)
        self.assertEqual(game.pieces, had + 1)

    def test_whoever_he_was_does_it_all_again(self):
        game = begin(2)
        film(game, 2, h=("right",), m=(1, 0))
        did = game.films[0]
        next_film(game)
        self.assertTrue(game.toons[0].rough)
        wait(game, 1 / 60, e=[["press", "down"]])
        wait(game, 1)
        self.assertAlmostEqual(game.toons[0].who.x, did.at(game.t)[0], delta=2)
        self.assertGreater(game.toons[0].who.x, 250)

    def test_a_catch_takes_what_it_has_and_throws_him_back(self):
        game = begin(2)
        film(game, 3, h=("right",), m=(1, 0))
        next_film(game)
        wait(game, 1 / 60, e=[["press", "down"]])
        wait(game, 1.6)
        has, had = game.films[0].has(game.t), game.pieces
        self.assertGreater(has, 1)
        x, y, how = game.films[0].at(game.t)
        put(game.you, x + 10, y)
        wait(game, 0.2)
        self.assertEqual(game.catches, 1)
        self.assertGreater(game.you.still, 0)
        wait(game, 1)
        self.assertGreaterEqual(game.pieces, had + has)

    def test_there_is_nothing_to_get_from_a_mouse_that_sat_there(self):
        game = begin(2)
        film(game, 4)
        next_film(game)
        had = game.pieces
        put(game.you, 160, 292)
        film(game, 4)
        self.assertLessEqual(game.pieces, had + 1)

    def test_grandma_has_to_use_her_broom(self):
        game = begin(2)
        for i in range(3):
            film(game, 2, h=("right",), m=(1, 0))
            next_film(game)
        self.assertEqual(game.you.kind, "gran")
        wait(game, 1 / 60, e=[["press", "down"]])
        had = game.catches
        x, y, how = game.films[-1].at(game.t + 0.2)
        put(game.you, x, y)
        wait(game, 0.3)
        self.assertEqual(game.catches, had)
        x, y, how = game.films[-1].at(game.t + 0.1)
        put(game.you, x, y)
        wait(game, 0.2, e=[["press", "space"]])
        self.assertEqual(game.catches, had + 1)

    def test_the_dog_cannot_stop(self):
        game = begin(2)
        for i in range(2):
            film(game, 1)
            next_film(game)
        game.length = 9
        wait(game, 2.2, h=("right",), m=(1, 0))
        fast = game.you.x
        self.assertEqual(game.you.kind, "dog")
        put(game.you, 200, 204)
        wait(game, 0.8, h=("right",), m=(1, 0))
        x = game.you.x
        wait(game, 0.8)
        self.assertGreater(game.you.x, x + 40)
        self.assertGreater(fast, 300)

    def test_slices_get_home_and_a_bump_costs_one(self):
        game = begin(2)
        for i in range(4):
            film(game, 3)
            next_film(game)
        game.length = 12
        wait(game, 1 / 60, e=[["press", "down"]])
        put(game.you, *game.wheel_at())
        wait(game, 0.1)
        self.assertEqual(game.load, 6)
        x, y, how = game.films[0].at(game.t)
        put(game.you, x, y)
        wait(game, 0.1)
        self.assertEqual(game.load, 5)
        had = game.pieces
        put(game.you, *game.home())
        wait(game, 0.1)
        self.assertEqual((game.load, game.pieces), (0, had + 5))

    def test_the_last_slice_stays_on_his_back(self):
        game = begin(2)
        for i in range(4):
            film(game, 3)
            next_film(game)
        game.length = 12
        wait(game, 1 / 60, e=[["press", "down"]])
        put(game.you, *game.wheel_at())
        wait(game, 0.1)
        game.loads(1)
        x, y, how = game.films[0].at(game.t)
        put(game.you, x, y)
        wait(game, 0.1)
        self.assertEqual(game.load, 1)

    def test_the_key_over_him_says_what_it_does(self):
        game = begin(2)
        wait(game, 0.3)
        self.assertEqual(game.tip.text, "[right] Run")
        wait(game, 3.5, h=("right",), m=(1, 0))
        self.assertEqual(game.tip.text, "[up] Jump up")
        game = begin(2)
        for i in range(3):
            film(game, 3)
            next_film(game)
        self.assertEqual(game.you.kind, "gran")
        wait(game, 1 / 60, e=[["press", "space"]])
        put(game.you, 400, 292)
        wait(game, 0.5)
        x, y, how = game.films[-1].at(game.t + 0.2)
        put(game.you, x + 20, y)
        wait(game, 0.2)
        self.assertEqual((game.tip.text, game.tip.now), ("[space] Sweep", True))

    def test_the_mouse_gets_told_where_to_point(self):
        game = begin(2)
        wait(game, 0.1, p=(200, 285, False))
        wait(game, 0.5, p=(330, 285, False))
        self.assertEqual(game.mode, "run")
        wait(game, 3.5, p=(330, 285, False))           # he's there and stands still
        self.assertEqual((game.tip.text, game.there.text), ("", "[mouse] Point up here"))
        self.assertLess(game.there.y, 204)
        wait(game, 2, p=(game.there.x, 200, False))
        self.assertGreater(game.jumps, 0)

    def test_pointing_a_bit_beside_the_cheese_still_gets_it(self):
        game = begin(2)
        game.by_mouse, game.mouse = True, (236 - 20, 280)
        game.back[0] = 99
        self.assertEqual(game.points_at(), (236, 292))
        game.mouse = 236 - 70, 280
        self.assertEqual(game.points_at(), (166, 280))

    def test_after_lost_rounds_the_blue_ones_leave_him_more_slices(self):
        self.assertEqual([begin(2, lost=lost).keeps for lost in (0, 1, 2, 3)], [1, 2, 3, 3])

    def test_a_lost_round_makes_the_first_star_cheaper(self):
        prices = []
        for lost in (0, 1, 2):
            game = begin(2, lost=lost)
            prices.append(game.need[0])
            self.assertTrue(game.goals[0].startswith("%d pieces" % game.need[0]))
            self.assertEqual(game.need[1:], [100, 125])
        self.assertEqual(prices, sorted(prices, reverse=True))
        self.assertLess(prices[2], prices[0])

    def test_everybody_is_in_it_at_the_end_and_a_round_without_a_key_gets_no_star(self):
        game = begin(2)
        for i in range(9000):
            wait(game, 1 / 60)
            if game.mode == "show":
                self.assertEqual([k.kind for k in game.toons], ["mouse", "cat", "dog", "gran", "mouse"])
                self.assertFalse(any(k.rough for k in game.toons))
            if game.over:
                break
        self.assertTrue(game.over)
        self.assertEqual((game.stars, len(game.films)), (0, 5))


class SkillsUSA(unittest.TestCase):
    def test_nothing_goes_wrong_before_somebody_does_something(self):
        for year in (1, 2, 3, 4):
            game = begin(year)
            wait(game, 5)
            self.assertFalse(game.over)
            self.assertEqual(game.score, 0)

    def test_the_line_on_top_is_there_from_the_first_second_and_short(self):
        for year in (1, 2, 3, 4):
            said = []
            call = minigame.Game.call
            minigame.Game.call = lambda game, text=None, *more, **others: (said.append(text), call(game, text, *more, **others))[1]
            try:
                game = begin(year)
                wait(game, 0.3)
                self.assertTrue(said and said[-1], year)
                wait(game, 20, h=["space"])
            finally:
                minigame.Game.call = call
            for text in said:
                self.assertLessEqual(len(text or ""), 35, (year, text))

    def test_what_it_says_is_short_enough(self):
        info = json.load(open(os.path.join(ISLE, "island.json"), encoding="utf-8"))
        self.assertEqual(len(info["later_years"]), 3)
        text = open(os.path.join(ISLE, "island.py"), encoding="utf-8").read()
        for line in re.findall(r'"([^"\n]{20,})"', text):
            self.assertLessEqual(len(line), 110, line)


def fixes(game, seconds, but=()):
    """Somebody who always presses the right key: the first red one, Space at a hole, and Space for the if."""
    for step in range(round(seconds * 10)):
        bad = [p for p in game.ahead() if game.wrong(p)]
        if game.hole_ahead() and "break" not in but:
            tap(game, "space")
        elif game.in_trouble() and "if" not in but:
            tap(game, "space")
        elif bad and not game.smart:
            tap(game, "down" if bad[0].kind == "D" else "up")
        else:
            wait(game, 0.1)
        if game.over:
            return


# ---- year three, the panther out of scrap metal

def welds(game, dot, seconds, **hands):
    """Holds the flame on a dot for so long, and lets go."""
    for i in range(round(seconds * 60)):
        game.fx, game.fy = dot.x, dot.y
        wait(game, 1 / 60, h=("space",), **hands)
    wait(game, 2 / 60)


def leg_on(seed=1):
    """A game where the first leg holds and the clock runs."""
    game = begin(3, seed)
    wait(game, 1.6)
    for i in range(3):
        welds(game, game.seen_dots()[0], 0.8)
    wait(game, 0.5)
    return game


def wide_awake(seed=1):
    """The crane drops everything on her, and she's looking at him."""
    game = leg_on(seed)
    for i in range(60):
        if game.awake and game.hands:
            return game
        wait(game, 1)
    return game


class HoldStill(unittest.TestCase):
    def test_the_first_dots_wait_for_him(self):
        game = begin(3)
        wait(game, 1.6)
        self.assertEqual(len(game.seen_dots()), 1)
        welds(game, game.seen_dots()[0], 3)
        self.assertEqual((game.score, game.clock), (1, None))
        game = leg_on()
        self.assertEqual(game.score, 3)
        self.assertIsNotNone(game.clock)

    def test_only_letting_go_while_its_white_holds(self):
        game = leg_on()
        wait(game, 3)
        dot = game.seen_dots()[0]
        welds(game, dot, 0.4)
        self.assertFalse(dot.fast)
        self.assertGreater(dot.hot, 0.2)
        wait(game, 1.5)
        self.assertEqual(dot.hot, 0)
        welds(game, dot, 1.6)
        self.assertEqual((dot.fast, dot.holes), (False, 1))
        wait(game, 0.6)
        welds(game, dot, 0.75)
        self.assertTrue(dot.fast)

    def test_she_gets_whole_and_wakes_up_whoever_welds(self):
        game = wide_awake()
        self.assertTrue(game.awake)
        self.assertLess(game.gone_by(), 40)
        on = [piece.name for piece in game.on_her]
        self.assertTrue(all(name in on for name in ("leg_l", "leg_r", "chest", "neck", "shoulder", "tail", "head")))
        self.assertEqual(game.score, 3)

    def test_her_paw_only_gets_him_while_it_burns(self):
        game = wide_awake()
        game.fx, game.fy = 100, 100
        for i in range(240):
            wait(game, 1 / 60, h=("space",))
            if game.caught:
                break
        self.assertEqual(game.caught, 1)
        wait(game, 2.5)
        for i in range(240):
            wait(game, 1 / 60, h=("space",) if game.paw_at is None else ())
            if game.missed or game.caught > 1:
                break
        self.assertEqual((game.caught, game.missed), (1, 1))

    def test_the_key_says_hold_and_let_go_and_the_arrow_shows_the_next_dot(self):
        game = leg_on()
        wait(game, 3)
        game.fx, game.fy = 560, 80
        wait(game, 0.1)
        self.assertIn(game.aims_at, game.seen_dots())
        dot = game.aims_at
        game.fx, game.fy = dot.x, dot.y
        wait(game, 0.1)
        self.assertIn("Hold", game.word.text)
        self.assertIsNone(game.aims_at)
        for i in range(45):
            game.fx, game.fy = dot.x, dot.y
            wait(game, 1 / 60, h=("space",))
        self.assertIn("Let go", game.word.text)

    def test_the_pointer_never_lies_on_the_word_at_the_dot(self):
        game = leg_on()
        wait(game, 3)
        for low in (100, 180, 262):
            for beside, under in ((0, 0), (18, 12), (-18, 12), (12, -18)):
                dot = game.seen_dots()[0]
                dot.x, dot.y = 330, low
                game.by_mouse, game.mouse, game.tip, game.burning = True, (330 + beside, low + under), dot, False
                game.shows_how(1 / 60)
                self.assertIn("[click] Hold", game.word.text)
                # the pointer goes down and to the right from the spot it's on
                aside, down = game.word.x - game.mouse[0], game.word.y - game.mouse[1]
                self.assertTrue(aside <= -48 or down >= 40, (low, beside, under))

    def test_a_picture_has_only_so_much_that_moves(self):
        game = leg_on()
        wait(game, 3)
        many = []
        for i in range(60):
            many.append(len(minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}).get("a", ())))
        self.assertLess(sum(many) / 60, 36)

    def test_her_paw_only_costs_a_dot_from_the_third_time_on(self):
        game = wide_awake()
        ear = [p for p in game.hangs if p.name == "ear_l"][0]
        wait(game, 2)
        welds(game, ear.dots[0], 0.7)
        self.assertEqual(game.score, 4)
        for left in (4, 4, 3):
            game.catch()
            self.assertEqual(game.score, left)

    def test_the_belly_and_the_collar_come_by_the_clock(self):
        game = leg_on()
        did = []
        while game.clock is not None:
            wait(game, 0.5)
            if game.lies and "lies" not in did:
                did.append("lies")
            if game.stage_now == "collar" and "collar" not in did:
                did.append("collar")
        self.assertEqual(did, ["lies", "collar"])
        wait(game, 20)
        self.assertTrue(game.over)
        self.assertEqual(game.stars, 0)
        self.assertLess(game.time, 140)

    def test_what_holds_stays_on_her_and_what_is_loose_flies(self):
        game = wide_awake()
        wait(game, 2)
        ear = [p for p in game.hangs if p.name in ("ear_l", "ear_r")][0]
        for dot in list(ear.dots):
            welds(game, dot, 0.7)
            wait(game, 1.5)
        wait(game, 1.5)
        self.assertIn(ear, game.on_her)
        while not game.over:
            wait(game, 0.5)
        self.assertIn(ear, game.on_her)
        self.assertNotIn("tail", [p.name for p in game.on_her])

    def test_the_arrows_go_from_dot_to_dot(self):
        game = leg_on()
        wait(game, 3)
        here = game.seen_dots()[0]
        game.fx, game.fy = here.x - 60, here.y - 10
        to = game.dot_that_way(1, 0)
        wait(game, 0.8, h=("right",), m=(1, 0))
        self.assertLess(abs(game.fx - to.x) + abs(game.fy - to.y), 12)


class LetItRun(unittest.TestCase):
    """Year four, the iron panther on the bridge."""

    def test_whoever_plays_with_a_mouse_gets_a_road_that_fits_a_mouse(self):
        game = begin(4)
        fast = game.top()
        game.click(330, 110, None)
        self.assertTrue(game.road.mouse)
        self.assertLess(game.top(), fast)
        game.press("up")
        self.assertFalse(game.road.mouse)

    def test_the_line_on_top_says_click_to_somebody_with_the_mouse(self):
        game = begin(4)
        self.assertEqual("Press down to duck under the plank", game.how_to("D"))
        game._mousy = True
        self.assertEqual("Click high to jump over the block", game.how_to("J"))

    def test_with_the_mouse_she_gets_slower_before_a_wrong_line_is_right_in_front_of_her(self):
        for mouse, slower in ((True, True), (False, False)):
            game = begin(4)
            red = type("Red", (), {"x": game.far + 320})()
            game.ahead, game.wrong, game.lesson, game.want_pace = lambda: [red], lambda p: p is red, 2, 1
            game.road.mouse, game.row = mouse, []
            game.runs()
            self.assertEqual(slower, game.want_pace < 0.5)

    def test_a_click_a_bit_too_low_still_counts(self):
        game, got = begin(4), []
        game.press = lambda key, mouse=False: got.append(key)
        red = type("Red", (), {"kind": "J"})()
        game.hole_ahead = game.in_trouble = lambda: None
        game.ahead, game.wrong = lambda: [red], lambda p: True
        for kind, y in (("J", 182), ("D", 158), ("J", 240), ("D", 90)):
            red.kind = kind
            game.click(330, y, None)
        self.assertEqual(["up", "down", "down", "up"], got)

    def test_a_wrong_key_jams_for_a_moment(self):
        game = begin(4)
        game.lesson = 2
        wait(game, 1)
        first = next(p for p in game.ahead() if game.wrong(p))
        bad, good = ("down", "up") if first.kind != "D" else ("up", "down")
        tap(game, bad)
        tap(game, good)
        self.assertTrue(game.wrong(first))

    def test_the_first_two_wait_for_him_and_then_she_knows_them(self):
        game = begin(4)
        wait(game, 5)
        self.assertEqual((game.crashes, game.lit, game.lines), (0, 0, [".", ".", ".", "."]))
        tap(game, "down")
        self.assertTrue(game.wrong(game.ahead()[0]))
        tap(game, "up")
        wait(game, 3)
        tap(game, "down")
        self.assertEqual(game.lines, [".", "J", ".", "D"])
        while game.lit < 2:
            wait(game, 0.1)
        self.assertEqual(game.crashes, 0)
        self.assertIsNotNone(game.clock)

    def test_the_key_hangs_at_the_red_one_until_he_can_do_it_and_comes_back(self):
        game = begin(4)
        wait(game, 3)
        self.assertEqual(game.tip.text, "[up] Jump")
        self.assertLess(abs(game.tip.x - game.ahead()[0].x), 40)
        tap(game, "up")
        wait(game, 3)
        self.assertEqual(game.tip.text, "[down] Duck")
        fixes(game, 6)
        game.sure = 5
        while not any(game.wrong(p) for p in game.ahead()):
            wait(game, 0.05)
        red = next(p for p in game.ahead() if game.wrong(p))
        game.far, game.speed = red.x - 500, 300
        wait(game, 0.02)
        self.assertEqual(game.tip.text, "")
        tap(game, "down" if red.kind != "D" else "up")
        self.assertIn("Jump" if red.kind != "D" else "Duck", game.tip.text)

    def test_she_gets_slower_in_front_of_a_red_one_and_slower_still_after_a_lost_round(self):
        slow = []
        for lost in (0, 2):
            game = begin(4, lost=lost)
            fixes(game, 8)
            while game.want_pace == 1:
                wait(game, 0.02)
            slow.append(game.want_pace)
        self.assertLess(slow[0], 1)
        self.assertLess(slow[1], slow[0])

    def test_hitting_everything_locks_the_keys_until_he_waits(self):
        game = begin(4)
        wait(game, 1)
        game.lesson, game.hurry = 2, 4
        game.jam = game.time + 0.1
        for i in range(10):
            game.press("up")
            game.time += 0.3
        self.assertEqual(game.lines, ["."] * 4)
        game.time += 0.7
        game.press("up")
        self.assertIn("J", game.lines)

    def test_space_hangs_at_the_hole(self):
        game = begin(4)
        fixes(game, 8)
        game.clock = 98 - 22
        while not game.hole_ahead():
            fixes(game, 0.1, ("break",))
        wait(game, 0.1)
        self.assertEqual(game.tip.text, "[space] Leap")
        tap(game, "space")
        self.assertNotIn("space", game.tip.text)

    def test_a_wrong_line_stays_wrong_until_somebody_fixes_it(self):
        game = begin(4)
        fixes(game, 8)
        while not any(game.wrong(p) for p in game.ahead()):
            wait(game, 0.05)
        lines, speed = list(game.lines), game.speed
        while not game.crashes:
            wait(game, 0.05)
        self.assertEqual(game.lines, lines)
        self.assertLess(game.speed, speed + 40)
        self.assertGreater(game.sits, 0)
        wait(game, 1.2)
        self.assertLessEqual(game.sits, 0)

    def test_break_gets_her_over_a_hole_and_her_program_is_empty_there(self):
        game = begin(4)
        fixes(game, 8)
        game.clock = 98 - 22
        while not game.hole_ahead():
            fixes(game, 0.1, ("break",))
        tap(game, "space")
        self.assertTrue(game.broke)
        while game.part == 0:
            wait(game, 0.1)
        self.assertEqual((game.lines, game.broke, game.crashes), ([".", ".", ".", "."], False, 0))

    def test_without_break_she_hangs_on_the_edge_and_climbs_up(self):
        game = begin(4)
        fixes(game, 8)
        game.clock = 98 - 22
        while not game.hanging:
            fixes(game, 0.1, ("break",))
        wait(game, 2)
        self.assertEqual((game.part, game.hanging), (1, None))

    def test_the_tower_grows_and_after_three_times_it_counts_by_itself(self):
        game = begin(4)
        fixes(game, 8)
        game.part, game.clock = 1, 98 - 42
        seen = []
        while game.part < 3 and game.clock > 98 - 63:
            fixes(game, 0.1)
            seen += [p.kind for p in game.row if isinstance(p.kind, int) and p.kind not in seen]
            if game.counts:
                self.assertIn("i += 1", game.text[5].text + "i += 1 " * game.broke)
        self.assertEqual(seen, [1, 2, 3, 4, 5])
        self.assertEqual(game.crashes, 0)

    def test_the_bridge_comes_down_and_an_if_does_the_rest(self):
        game = begin(4)
        fixes(game, 8)
        game.part, game.clock = 2, 98 - 64
        fixes(game, 21, ("if",))
        self.assertEqual(game.part, 3)
        self.assertTrue(game.spans[0].x > game.far - 420)
        while not game.in_trouble():
            fixes(game, 0.1, ("if",))
        tap(game, "space")
        self.assertTrue(game.smart)
        crashes, lit = game.crashes, game.lit
        wait(game, 5, h=("space",))
        self.assertEqual(game.crashes, crashes)
        self.assertGreater(game.lit, lit + 4)
        self.assertGreater(game.speed, 780)

    def test_whoever_sits_there_too_often_loses_three_lamps(self):
        game = begin(4)
        fixes(game, 8)
        game.part, game.lead, game.lit = 3, 20, 10
        while game.lead < 100:
            wait(game, 0.05)
        self.assertLessEqual(game.lit, 8)
        self.assertEqual(game.does[0].kind, "L")

    def test_the_bridge_never_throws_her_past_the_last_hole(self):
        game = begin(4)
        fixes(game, 8)
        game.part, game.lead, game.clock = 3, 140, 0.05
        while not any(p.kind == "E" and p.x < game.far + 350 for p in game.row):
            fixes(game, 0.1)
        game.lead = 20
        for step in range(60):
            fixes(game, 1)
            if game.over:
                break
        self.assertTrue(game.over)

    def test_a_round_without_a_key_ends_and_gets_no_star(self):
        game = begin(4)
        for step in range(150):
            wait(game, 1)
            if game.over:
                break
        self.assertTrue(game.over)
        self.assertEqual(game.stars, 0)
        self.assertLess(game.lit, 6)


if __name__ == "__main__":
    unittest.main()
