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
