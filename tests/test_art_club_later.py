"""The winter night and the ceiling of Art Club. tests/plays/art-club.py plays them like somebody at school would."""
import json
import os
import random
import runpy
import unittest

from tests import pump
from tools import lazy, people

HOW = os.path.join(os.path.dirname(__file__), "plays", "art-club.py")
YEARS = {3: ("winter", "WinterNight"), 4: ("ceiling", "YourTile")}


def begins(year, n=1):
    pump.load("art-club")
    random.seed(1000 * n + 7)
    module, name = YEARS[year]
    return getattr(__import__(module), name)(year)


def played(year, who, n):
    """A whole round. n is even for somebody with the arrow keys and odd for somebody with the mouse."""
    game = begins(year, n)
    player = people.PEOPLE[who](n, runpy.run_path(HOW)["plays"]) if who in people.PEOPLE else lazy.PLAYERS[who](n)
    points, stars = lazy.play(game, player, 600)
    return game, points, stars


class Exact(lazy.Lazy):
    """Starts every stroke right when the ring closes, and pushes the brush for as much of it as he's told to."""
    much = 1

    def key(self, game, stroke):
        """Space is enough on the first panel, and after that it's the arrow that points along the line."""
        return "space" if game.panel == 0 or not stroke.long else stroke.arrow(min(1, stroke.done + 0.3 / stroke.long))

    def do(self, game, now):
        if game.press_:
            return [self.press("space", now)]
        if not game.track:
            return []
        beat, stroke = game.track.beat, game.now
        if stroke and stroke.long and beat < stroke.beat + stroke.long * self.much:
            key = self.key(game, stroke)
            if self.down.get(key, 0) < now:
                self.down[key] = now + 0.05
                return [self.press(key, now)]
            self.down[key] = now + 0.05
        for stroke in game.strokes:
            if stroke.state == "waits" and not stroke.his:
                if beat >= stroke.beat - 0.03 and self.seen is not stroke:
                    self.seen = stroke
                    self.down[self.key(game, stroke)] = now + 0.05
                    return [self.press(self.key(game, stroke), now)]
                break
        return []


class TestEveryYear(unittest.TestCase):
    def test_somebody_who_plays_gets_two_stars(self):
        for year in YEARS:
            for n in (3, 4):
                with self.subTest(year=year, keys=n == 4):
                    game, points, stars = played(year, "normal", n)
                    self.assertTrue(game.over)
                    self.assertGreaterEqual(stars, 2, "%d points" % points)
                    self.assertLess(game.time, 140, "that's too long for one year")

    def test_somebody_who_doesnt_look_gets_nothing(self):
        for year in YEARS:
            for who in lazy.PLAYERS:
                with self.subTest(year=year, who=who):
                    game, points, stars = played(year, who, 1)
                    self.assertTrue(game.over)
                    self.assertEqual(stars, 0, "%d points" % points)


class TestTheStart(unittest.TestCase):
    def test_the_start_card_works(self):
        # a method called says or sign would break it, and only in the browser
        for year in YEARS:
            with self.subTest(year=year):
                self.assertEqual(json.loads(json.dumps(begins(year)._card()))["kind"], "minigame")


class TestTheWindow(unittest.TestCase):
    def test_nothing_goes_wrong_before_he_draws(self):
        game = begins(3)
        lazy.play(game, lazy.PLAYERS["nothing"](1), 14)
        self.assertFalse(game.over)
        kid = game.kids[0]
        self.assertTrue(kid.here)
        self.assertFalse(kid.happy)
        self.assertEqual((game.score, kid.tries), (0, 0))

    def test_every_neat_drawing_is_what_it_is(self):
        begins(3)
        import glass
        import known
        for name in known.KNOWN:
            with self.subTest(name=name):
                lines = [[(x, y) for x, y, *_ in self.parts(name, glass)]]
                for found in glass.reads(lines, name, (0, 0)):
                    pass
                self.assertGreaterEqual(found[0], 60)

    def parts(self, name, glass):
        return glass.path(name, 0, 0)


class Draws:
    """Somebody with the mouse who draws one thing in one place, as soon as he can."""

    def __init__(self, name, x, y):
        self.name, self.at, self.drawn, self.hands = name, (x, y), False, runpy.run_path(HOW)

    def __call__(self, me, game):
        import glass
        me.clicks = True
        if not self.drawn:
            self.hands["draws"](me, game.finger, self.hands["simple"](glass.path(self.name, *self.at), 3), "it", self.done)

    def done(self):
        self.drawn = True


class TestWhateverHeDraws(unittest.TestCase):
    def draws(self, name, x, y, seconds):
        game = begins(3)
        lazy.play(game, people.PEOPLE["good"](1, Draws(name, x, y)), seconds)
        return game

    def test_a_crown_from_before_he_stands_there_is_his(self):
        from winter import FLOOR
        game = self.draws("crown", 320, FLOOR - 114, 7)
        self.assertEqual((game.done, game.others), (1, []))

    def test_a_crown_next_to_him_flies_over(self):
        game = self.draws("crown", 110, 130, 9)
        self.assertEqual((game.done, game.others), (1, []))
        self.assertLess(abs(game.kids[0].thing.x - game.kids[0].x), 3)

    def test_a_balloon_nobody_wants_flies_away(self):
        game = self.draws("balloon", 110, 160, 5)
        self.assertEqual((game.done, [thing.picture for thing in game.others]), (0, ["balloon"]))
        game = self.draws("balloon", 110, 160, 11)
        self.assertEqual((game.done, game.others), (0, []))


class TestTheParade(unittest.TestCase):
    def test_what_they_wear_can_be_seen(self):
        # what sits on a kid is as see through as the kid
        game, _, _ = self.stops_when_ten()
        self.assertGreaterEqual(game.made, 9)

    def stops_when_ten(self):
        game = begins(3, 1)
        seen, wears = [], game.wears

        def looks(kid, thing):
            for _ in wears(kid, thing):
                seen.append(kid.alpha)
                yield _
        game.wears = looks
        out = lazy.play(game, people.PEOPLE["normal"](1, runpy.run_path(HOW)["plays"]), 600)
        self.assertEqual([alpha for alpha in seen if alpha < 0.5], [])
        return (game,) + tuple(out)


class TestTheCeiling(unittest.TestCase):
    def test_no_stroke_starts_before_the_last_one_is_over(self):
        game = begins(4)
        import ceiling
        for n in range(4):
            strokes = [ceiling.Stroke(n, k) for k in range(len(ceiling.PANELS[n]))]
            # each of the two has only one brush
            for painter in (0, 1):
                his = [stroke for stroke in strokes if stroke.his == painter]
                self.assertEqual(len(his) > 0, painter == 0 or n == 2)
                for one, other in zip(his, his[1:]):
                    self.assertLessEqual(one.beat + one.long, other.beat + 0.01)
                    self.assertLessEqual(his[-1].beat + his[-1].long, ceiling.LEAD + 32.3)

    def test_every_stroke_right_is_three_stars(self):
        game = begins(4)
        points, stars = lazy.play(game, Exact(1), 600)
        self.assertGreaterEqual(game.count, 59)
        self.assertEqual(stars, 3)

    def test_space_alone_doesnt_push_the_brush(self):
        game, stiff = begins(4), Exact(1)
        stiff.key = lambda game, stroke: "space"
        lazy.play(game, stiff, 600)
        self.assertLess(game.count, 48)

    def test_the_teal_rings_are_the_artists(self):
        """Whoever presses for them bumps into him, and the next stroke is dry."""
        game, greedy = begins(4), Exact(1)
        lazy.play(game, greedy, 600)
        self.assertEqual(game.bumped, 0)

        class Greedy(Exact):
            bumped = []

            def do(self, game, now):
                if game.track and game.panel == 2:
                    for stroke in game.strokes:
                        if stroke.his and not stroke.long and stroke.state == "waits" and game.track.beat >= stroke.beat - 0.12 and stroke.beat not in self.bumped:
                            self.bumped.append(stroke.beat)
                            return [self.press("space", now)]
                return Exact.do(self, game, now)

        other = begins(4)
        lazy.play(other, Greedy(1), 600)
        self.assertGreater(other.bumped, 3)
        self.assertLess(other.score, game.score - 30)

    def test_his_name_is_on_the_ceiling(self):
        """What he signed is on his last tile in the hallway, and not far below the screen."""
        from ceiling import QUAD
        game = played(4, "good", 0)[0]
        self.assertEqual((game.signed.x, game.signed.y), (0, 0))
        dots = [dot for dot in game.signed.points if dot]
        self.assertGreater(len(dots), 10)
        for x, y in dots:
            self.assertTrue(min(q[0] for q in QUAD) <= x <= max(q[0] for q in QUAD) and min(q[1] for q in QUAD) <= y <= max(q[1] for q in QUAD), (x, y))

    def test_letting_go_too_soon_costs_something(self):
        game, short = begins(4), Exact(1)
        short.much = 0.3
        lazy.play(game, short, 600)
        self.assertLess(game.count, 50)

    def test_the_umbrella_covers_no_ring(self):
        """After three wrong presses the artist has enough of the drops, and his umbrella stays under the tile."""
        class Drips(lazy.Lazy):
            def do(self, game, now):
                late = now - (self.seen or 0) > 0.7
                self.seen = now if late else self.seen
                if game.shade:
                    top.append(game.shade.y - game.shade.z - 136)
                return [self.press("space", now)] if late else []
        top, game = [], begins(4)
        lazy.play(game, Drips(1), 24)
        self.assertGreater(len(top), 10)
        self.assertGreater(min(top), 204)
        self.assertLess(min(top), 215)


if __name__ == "__main__":
    unittest.main()
