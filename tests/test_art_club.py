"""Art Club, years 1 and 2: the sail and the ant. Somebody who plays gets stars, somebody who only hammers gets none, and a crooked line makes a crooked picture."""
import math
import os
import random
import runpy
import unittest

from tests import pump
from tools import lazy, people

HOW = os.path.join(lazy.PLAYS, "art-club.py")
YEARS = {1: ("brush", "Brush"), 2: ("ant", "NoPeeking")}


def game_of(year, n=4):
    pump.load("art-club")
    random.seed(1000 * n + 7)
    module, name = YEARS[year]
    return getattr(__import__(module), name)(year)


def played(year, who, n):
    """A whole round. n is even for somebody with the arrow keys and odd for somebody with the mouse."""
    game = game_of(year, n)
    player = people.PEOPLE[who](n, runpy.run_path(HOW)["plays"]) if who in people.PEOPLE else lazy.PLAYERS[who](n)
    points, stars = lazy.play(game, player, 600)
    return game, points, stars


class TestARound(unittest.TestCase):
    def test_somebody_who_plays_gets_stars(self):
        for year in YEARS:
            for n in (4, 5):
                with self.subTest(year=year, keys=n == 4):
                    game, points, stars = played(year, "normal", n)
                    self.assertTrue(game.over)
                    self.assertGreaterEqual(stars, 1, "%d points" % points)
                    self.assertLess(game.time, 140, "that's too long for one year")

    def test_somebody_who_only_hammers_gets_nothing(self):
        for year in YEARS:
            for who in lazy.PLAYERS:
                with self.subTest(year=year, who=who):
                    game, points, stars = played(year, who, 3)
                    self.assertTrue(game.over)
                    self.assertEqual(stars, 0, "%d points" % points)


def goes_on(game, seconds):
    """Nobody presses anything, and time goes by."""
    for n in range(int(seconds * 60)):
        pump.minigame._step(game, {"h": [], "m": (0, 0), "p": None, "e": [], "n": 1})


class TestPaint(unittest.TestCase):
    def toe(self):
        from brush import Part, oval
        return Part("mask", "yellow", 100, 100, 88, 62, lambda x, y: oval(x, y, 88, 62))

    def test_the_start_sign_hides_nothing_he_needs(self):
        game = game_of(1)
        pump.begin(game)
        self.assertLess(game.pots[0].x + 36, 454)
        self.assertLess(game.sail_at(game.toes[0].u + 45, 0)[0], 454)

    def test_every_color_comes_alive_once(self):
        """Next to the paw is never wrong: the first splat of a color is an animal, the second one only runs down."""
        game = game_of(1)
        pump.begin(game)
        game.part = "free"
        for color in ("yellow", "blue", "red", "green", "orange", "purple", "teal", "brown", "blue"):
            game.run(game.swims_off(game.put_up("thor_print", 60, 20), color))
            goes_on(game, 1.8)
        self.assertEqual(game.how_many(), 7)       # mud is only a boot
        self.assertEqual(len(game.alive), 8)
        self.assertEqual(game.score, 140)

    def test_only_an_aimed_splat_gives_points(self):
        """Whoever only hammers the space bar sees the animals too, he just gets nothing for them."""
        game = game_of(1)
        pump.begin(game)
        game.run(game.swims_off(game.put_up("thor_print", 60, 20), "blue", False))
        goes_on(game, 1.8)
        self.assertEqual((game.how_many(), game.score), (1, 0))

    def test_two_buckets_make_the_third_color(self):
        game = game_of(1)
        for first, second, both in (("yellow", "blue", "green"), ("yellow", "red", "orange"), ("red", "blue", "purple")):
            game.load, game.dips, game.paint = 0, [], "clean"
            game.mix(first)
            game.mix(second)
            self.assertEqual(game.paint, both)

    def test_the_arrow_goes_from_bucket_to_bucket_to_the_circle(self):
        """Green takes two buckets, and the line always names the one that comes next. A wrong one only starts it over."""
        game = game_of(1)
        pump.begin(game)
        game.part = "toes"
        for color, x, y in ("blue", 584, 112), ("red", 592, 220):
            game.comes(type(game.pots[0])(color, x, y))
        game.opens(game.toes[1])
        game.guided = True
        for dips, says, over in ((), "Jump into the yellow bucket", 0), (("blue",), "Now into the yellow bucket", 0), (("yellow",), "Now into the blue bucket", 1), \
                (("red", "yellow"), "Now into the blue bucket", 1), (("blue", "blue", "yellow"), "Splat on the green circle", None):
            with self.subTest(dips=dips):
                game.load, game.dips, game.paint = 0, [], "clean"
                for color in dips:
                    game.mix(color)
                game.guide()
                self.assertEqual(game.line[0], says)
                self.assertIs(game.pointed, game.toes[1].dot if over is None else game.pots[over].wood)

    def test_the_line_says_that_he_can_splat_anywhere_now(self):
        """Who runs out of time in the middle of a circle only read about the next bucket, and nobody told him what's new."""
        game = game_of(1)
        pump.begin(game)
        game.guided, game.part, game.had = True, "free", game.how_many()
        game.comes(type(game.pots[0])("blue", 584, 112))
        game.load, game.dips = 0, []
        game.mix("yellow")
        game.alive["yellow"] = 1
        game.had = game.how_many()
        game.guide()
        self.assertEqual(game.line, ("Now into the blue bucket", "Then splat anywhere, and the new color comes alive"))
        game.alive["green"] = 1                 # he has done it once
        game.load = 0
        game.guide()
        self.assertNotIn("splat anywhere", game.line[1])

    def test_hammering_on_space_in_the_air_is_worth_nothing(self):
        for presses, points in (1, True), (6, False):
            game = game_of(1)
            pump.begin(game)
            mask = game.toes[0]
            game.opens(mask)
            mask.gets(mask.u, mask.v, "yellow", 0, 1)
            mask.tries, game.presses = 1, presses
            game.pays(mask)
            self.assertEqual(game.score > 0, points)

    def test_only_the_right_color_counts(self):
        game_of(1)
        toe = self.toe()
        self.assertGreater(toe.gets(100, 100, "blue", 0, 1), 10)
        self.assertEqual(toe.ready(), 0)
        toe.gets(100, 100, "yellow", 0, 1)
        self.assertGreater(toe.ready(), 0.4)

    def test_next_to_it_is_worth_nothing(self):
        game_of(1)
        self.assertEqual(self.toe().gets(300, 100, "yellow", 0, 1), 0)

    def test_a_few_splats_on_the_bare_spots_fill_it(self):
        game_of(1)
        toe = self.toe()
        for n in range(6):
            u, v = toe.bare()
            toe.gets(u, v, "yellow", 0, 1)
        self.assertGreaterEqual(toe.ready(), 0.88)


class TestTheMouse(unittest.TestCase):
    def test_one_click_on_the_bucket_on_the_far_side_is_enough(self):
        for x in (200, 330, 470):
            for n, name in enumerate(("yellow", "red")):
                game = game_of(1)
                game.first = lambda: iter([99])
                pump.begin(game)
                game.toes[0].done, game.state = True, "hang"
                goes_on(game, 0.2)
                if name == "red":
                    game.comes(__import__("brush").Bucket("red", 592, 220))
                goes_on(game, 1.5)
                pot = [pot for pot in game.pots if pot.color == name][0]
                game.x, game.y, game.vx, game.vy, game.load = x, 190, 0, 0, 0
                game.presses = 0
                spot = pot.x, pot.low
                pump.minigame._step(game, {"h": [], "m": (0, 0), "p": spot + (0,), "e": [], "n": 1})
                game.click(spot[0], spot[1], None)
                for _ in range(5 * 60):
                    # the finger goes somewhere else while he's in the air
                    pump.minigame._step(game, {"h": [], "m": (0, 0), "p": (320, 60, 0), "e": [], "n": 1})
                    if game.load:
                        break
                self.assertIn(name, game.dips, (x, name, game.x, game.y))


class TestTheHole(unittest.TestCase):
    def test_he_never_hides_the_spot_that_is_missing(self):
        game = game_of(1)
        game.first = lambda: iter([99])
        pump.begin(game)
        mask = game.toes[0]
        game.opens(mask)
        mask.tries, game.state = 1, "hang"
        spot = game.sail_at(*mask.bare())
        for x, y, clear in ((spot[0], spot[1], True), (spot[0] - 130, spot[1], False)):
            for _ in range(40):
                game.x, game.y, game.vx, game.vy = x, y, 0, 0
                goes_on(game, 1 / 60)
            self.assertEqual(clear, game.body.alpha < 0.6)


class TestTogether(unittest.TestCase):
    def test_the_first_jump_waits_for_him(self):
        game = game_of(1)
        game.first = game.four = game.comes_alive = game.heave = game.away = lambda: iter(())
        pump.begin(game)
        for _ in range(20 * 60):
            goes_on(game, 1 / 60)
            if game.three:
                break
        game.press("space")                    # he didn't read it, and that's no mistake yet
        goes_on(game, 1)
        self.assertIsNone(game.off)
        goes_on(game, 7)
        self.assertIsNone(game.off)
        game.press("space")
        goes_on(game, 3)
        self.assertGreater(game.score, 10)


class TestTheAnchor(unittest.TestCase):
    def pulls(self, after):
        """Everything before the anchor is left out. He presses that many seconds after the word, and None never presses."""
        game = game_of(1)
        game.first = game.four = game.comes_alive = game.big_one = lambda: iter(())
        game.lines = []
        game.away = lambda: iter([9])
        pump.begin(game)
        pressed = None
        for n in range(26 * 60):
            if after is not None and game.ho and game.ho != pressed and game.time >= game.ho + after:
                pressed = game.ho
                game.press("space")
            goes_on(game, 1 / 60)
        self.assertIsNone(game.ho)             # the anchor is up
        return game.score

    def test_who_waits_for_the_word_gets_everything(self):
        self.assertEqual(self.pulls(0.8), 20)
        self.assertEqual(self.pulls(0), 20)

    def test_far_too_early_or_never_gets_nothing(self):
        self.assertEqual(self.pulls(-0.6), 0)
        # only the first time all of them wait for him
        self.assertEqual(self.pulls(5), 5)
        self.assertEqual(self.pulls(None), 0)


class TestACrookedLine(unittest.TestCase):
    def picture(self, off, until=1, seed=4):
        """What gets painted when the ant is off(n) next to the edge, and stops after a part of the way."""
        game_of(2, seed)
        from ant import Bent, Way
        way = Way("cactus", 0, 0)
        end = int(len(way.dots) * until)
        for n in range(end):
            way.off[n] = off(n)
        way.at = end - 1
        bent = Bent(way)
        for part in bent.think():
            pass
        return way, bent

    def test_a_clean_line_is_all_gold(self):
        way, bent = self.picture(lambda n: 0)
        self.assertEqual(way.gold(), 1)

    def test_a_wild_line_makes_a_wild_picture(self):
        clean, wild = 0, 0
        for seed in range(5):
            clean += self.picture(lambda n: 0, seed=seed)[1].crooked()
            wild += self.picture(lambda n: 13 * math.sin(n / 9), seed=seed)[1].crooked()
        self.assertGreater(wild, clean * 1.3)

    def test_far_away_from_the_edge_is_worth_nothing(self):
        way, bent = self.picture(lambda n: 12)
        self.assertLess(way.gold(), 0.05)

    def test_half_the_way_is_half_the_gold(self):
        way, bent = self.picture(lambda n: 0, 0.5)
        self.assertAlmostEqual(way.gold(), 0.5, delta=0.03)

    def test_nothing_hangs_out_of_its_frame(self):
        game_of(2)
        from ant import Bent, Way
        from edges import RAIL, SIZES, SPANS, EDGES
        for name in EDGES:
            for seed in range(4):
                random.seed(seed)
                way = Way(name, 0, 0)
                for n in range(len(way.dots)):
                    way.off[n] = 15 * math.sin(n / (5 + seed * 4)) + 6
                way.at = len(way.dots) - 1
                bent = Bent(way)
                for part in bent.think():
                    pass
                for (across, size, drop), (left, right) in zip(bent.rows, SPANS[name]):
                    self.assertLess(abs(across + left * size), SIZES[name][3] / 2 + RAIL, name)
                    self.assertLess(abs(across + right * size), SIZES[name][3] / 2 + RAIL, name)

    def test_no_strip_gets_lost(self):
        way, bent = self.picture(lambda n: 15 * math.sin(n / 5), 0.7)
        self.assertEqual(len(bent.rows), bent.count)
        for across, size, drop in bent.rows:
            self.assertTrue(0.45 <= size <= 1.7)

class TestTheCues(unittest.TestCase):
    def test_what_they_say_is_never_under_the_sign(self):
        """The sign on top goes down to 52 in the browser, from 175 to 465, and what tells him to let go was behind it."""
        game_of(2)
        from edges import LOW
        for who, x, y, side, up in (("walrus", 327, 243, 106, 118), ("artist_down", 327, 232, 96, 106),
                                    ("walrus_low", 327 + LOW["walrus_low"][0], 232, -112, 64), ("artist_low", 327 + LOW["artist_low"][0], 232, 92, 72),
                                    ("dragon_awake", 327 + LOW["dragon_awake"][0], 232 - LOW["dragon_awake"][1], -104, 50)):
            # a bubble with one big line is 27 high and stands right over its spot
            self.assertGreaterEqual(y - up - 27, 52, who)
            self.assertTrue(0 < x + side < 640, who)

    def test_a_still_hand_is_letting_go(self):
        """With the mouse there's nothing to let go of, so a hand that doesn't move is enough."""
        game = game_of(2)
        pump.begin(game)
        game.state, game.mouse_leads, game.mouse = "walk", True, (game.x + 90, game.y - 60)
        game.arrows, game.mouse_moved, game.mouse_down, game.rested = (0, 0), False, False, 1
        self.assertNotEqual(game.wants(), (0, 0))
        game.careful = 1
        self.assertEqual(game.wants(), (0, 0))
        game.rested = 0
        self.assertNotEqual(game.wants(), (0, 0))


class TestTheAnt(unittest.TestCase):
    def test_the_edge_ends_at_the_right_foot(self):
        """Nobody would think of going back to the left under the walrus."""
        game_of(2)
        from edges import EDGES
        for name, edge in EDGES.items():
            self.assertGreater(edge[-1][0], 15, name)

    def test_dashes_show_a_lost_ant_where_to_go(self):
        game = game_of(2)
        pump.begin(game)
        way = game.way
        game.guides(0)
        self.assertTrue(game.hints.points, "at the start of everything")
        way.at, (game.x, game.y) = 40, way.dots[40]
        game.guides(0.1)
        self.assertFalse(game.hints.points, "he knows the way now")
        game.guides(0.6)
        game.guides(0.6)
        self.assertLess(math.dist(game.hints.points[0], way.dots[43]), 5)
        game.x, game.y = way.dots[41]
        way.at = 41
        game.guides(0.1)
        self.assertFalse(game.hints.points, "he's back on the edge")

    def test_after_a_lost_round_it_is_slower(self):
        game = game_of(2)
        pump.begin(game)
        game.sits("hat", 84, 130)
        fast, game.lost_rounds = game.most, 2
        game.sits("hat", 84, 130)
        self.assertLess(game.most, fast)

    def test_no_sign_hangs_over_the_ant(self):
        """The captain, the artist and the three of them reach up to where the line on top is, so it stands at the table."""
        game = game_of(2)
        signs, call = [], game.call
        game.call = lambda text=None, sub=None, seconds=None, over=None: (signs.append((text, over)), call(text, sub, seconds, over))
        pump.begin(game)
        game.asks("Walk around it", "the ant has a little light")
        game.hold_still("Let go!", "until it's over")
        game.state = "walk"
        game.goes_on()
        self.assertEqual([text for text, over in signs[-3:]], ["Walk around it", "Let go!", "Walk around it"])
        for text, over in signs:
            self.assertGreater(over, 300, text)


class TestTheEnd(unittest.TestCase):
    def test_nobody_talks_behind_the_start_sign(self):
        game = game_of(2)
        game._acting = True
        pump.begin(game)
        for n in range(60 * 9):
            goes_on(game, 1 / 60 + 0.001)
            self.assertFalse([who.bubble for who in game.friends if who.bubble])

    def test_everybody_who_plays_pulls_and_pins(self):
        for who, n in (("normal", 0), ("slow", 1)):
            game, points, stars = played(2, who, n)
            self.assertGreaterEqual(game.pulls, 6)
            self.assertEqual(len(game.pictures), 9)
            best = max([bent for bent in game.pictures if bent.name in ("cactus", "walrus", "dragon", "artist_up", "together")], key=lambda bent: bent.crooked())
            self.assertTrue(best.hook, "the winner still hangs there with its ribbon")
            self.assertTrue(80 < game.time < 140, game.time)

    def test_hammering_pulls_nothing_past_its_place(self):
        """Somebody who presses in every single step still sees every picture stop in the middle."""
        game = game_of(2)
        pump.begin(game)
        for name in ("cactus", "walrus", "dragon", "hat", "artist_up", "together"):
            from ant import Bent, Way
            way = Way(name, 0, 0)
            way.off, way.at = [random.uniform(-4, 4) for dot in way.dots], len(way.dots) - 1
            game.pictures.append(Bent(way))
            for part in game.pictures[-1].think():
                pass
        story, stops = game.the_wall(), []
        old = game.hangs_there

        def counted(rope, home, seconds):
            stops.append(home - game.line)
            yield from old(rope, home, seconds)
        game.hangs_there = counted
        game.run(story)
        for n in range(60 * 30):
            game.pulled = True
            goes_on(game, 1 / 60 + 0.001)
            if game.over:
                break
        self.assertTrue(game.over)
        self.assertGreaterEqual(len(stops), 5)
        self.assertLess(max(abs(left) for left in stops), 15)

    def test_somebody_who_does_nothing_still_gets_to_the_end(self):
        game, points, stars = played(2, "nothing", 0)
        self.assertEqual(stars, 0)
        self.assertLess(game.time, 165)


if __name__ == "__main__":
    unittest.main()
