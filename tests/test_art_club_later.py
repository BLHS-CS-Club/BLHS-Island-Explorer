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

    def test_a_click_that_goes_nowhere_is_no_crash(self):
        """a short click with the mouse left two dots in the same place, and that divided by zero"""
        import glass
        lines = [[(100, 100)] * 8, [(100, 100), (140, 100), (140, 140), (100, 140)], [(200, 120), (200, 120)]]
        for name in glass.KNOWN:
            for found in glass.looks_like(lines, name):
                pass
            self.assertGreaterEqual(found[0], 0)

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


class TestTheKeys(unittest.TestCase):
    def rail(self, name):
        begins(3)
        from winter import path, Rail
        return Rail([path(name, 320, 142)])

    def test_the_key_on_his_hand_always_goes_on(self):
        ways = {"right": (1, 0), "left": (-1, 0), "down": (0, 1), "up": (0, -1)}
        for name in ("crown", "snowman", "duck", "cactus"):
            with self.subTest(name=name):
                rail = self.rail(name)
                for i in range(2000):
                    if rail.whole:
                        break
                    self.assertTrue(rail.pushed(*ways[rail.best_key()], 3))
                self.assertTrue(rail.whole)

    def test_a_wrong_key_slides_back_a_bit(self):
        rail = self.rail("crown")
        while rail.at < 6:
            rail.pushed(1, 0, 3)
        was = rail.at
        self.assertFalse(rail.pushed(-1, 0, 3))
        self.assertTrue(rail.slip(-1, 0))
        self.assertLess(rail.at, was)
        self.assertEqual(rail.slips, 1)

    def test_the_plate_says_space_and_then_an_arrow(self):
        game = begins(3)
        lazy.play(game, lazy.PLAYERS["nothing"](1), 6)
        self.assertEqual(game.tip.text, "[space] Finger on the glass")
        game.press("space")
        self.assertTrue(game.finger.down and game.finger.keys)


class TestWhatTheySay(unittest.TestCase):
    def test_a_drawing_that_is_off_gets_a_word_for_it(self):
        game = begins(3)
        lazy.play(game, lazy.PLAYERS["nothing"](1), 6)
        kid = game.kids[0]

        class Pen:
            lines = [[(x + 30, y) for x, y in kid.outline]]
        self.assertEqual(game.whats_off(kid, Pen, 1), ("Too far right.", False))
        self.assertEqual(game.whats_off(kid, Pen, 0.4)[0], "Bigger, please.")
        # half of it is there and nothing is wrong with it, so it stays
        half = len(kid.outline) // 2
        Pen.lines, kid.covered = [kid.outline[:half]], set(range(half))
        self.assertTrue(game.whats_off(kid, Pen, 0.7)[1])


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
                    if one.flies and one.beat == other.beat:
                        continue                # two drops that fly with the same throw
                    self.assertLessEqual(one.beat + one.long, other.beat + 0.01)

    def test_every_stroke_right_is_three_stars(self):
        game = begins(4)
        points, stars = lazy.play(game, Exact(1), 600)
        self.assertGreaterEqual(game.count, 55)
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

    def test_a_beginner_gets_a_star(self):
        for n in (2, 3):
            game = begins(4, n)
            points, stars = lazy.play(game, people.Beginner(n, runpy.run_path(HOW)["plays"]), 600)
            self.assertGreaterEqual(stars, 1, points)

    def test_close_counts_and_says_what_was_off(self):
        """0.3 seconds too late is half the points and a word, and one press into nothing doesn't dry the brush."""
        game = begins(4)
        pump.begin(game)
        game.panel, game.grip = 0, None
        for off, text in ((0.3, "+5  Too late"), (-0.3, "+5  Too early"), (0, "+10")):
            tap = self.ring(game)
            game.track.at = tap.beat + off / game.second()
            before = game.score
            game.takes("space")
            self.assertEqual((game.verdict.text, game.score - before), (text, 5 if off else 10))

    def ring(self, game):
        import ceiling
        tap = [stroke for stroke in [ceiling.Stroke(0, k) for k in range(11)] if not stroke.long][0]
        game.strokes, game.track = [tap], ceiling.Track(game, 0)
        return tap

    def test_two_wrong_presses_in_a_row_dry_the_brush(self):
        game = begins(4)
        pump.begin(game)
        tap = self.ring(game)
        for n, dry in ((1, False), (2, True)):
            game.time += 1
            game.track.at = tap.beat - 5
            game.takes("space")
            self.assertEqual((game.empty, game.dry), (n, dry))

    def test_after_a_lost_round_its_slower(self):
        first, again = begins(4), begins(4)
        pump.begin(first)
        again._easier(2)
        pump.begin(again)
        self.assertLess(again.speeds[0], first.speeds[0])
        self.assertGreater(again.room, first.room)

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

    def test_no_word_lies_on_the_key(self):
        """When the drops come fast, +10 or what was off still hangs somewhere else than the bright key of the next ring."""
        plays = runpy.run_path(HOW)["plays"]
        for player in (people.PEOPLE["good"](1, plays), people.PEOPLE["normal"](0, plays), people.Beginner(0, plays)):
            game, hidden, do = begins(4), [], player.do

            def watch(game, now):
                word, key = game.verdict, game.hint
                if word.alpha > 0.5 and key.text and key.now:
                    wide = 4.3 * (len(word.text) + len(key.text.split("] ")[1])) + 24
                    if abs(word.x - key.x) < wide and abs(word.y - key.y) < 20:
                        hidden.append((round(now, 1), word.text, key.text))
                return do(game, now)
            player.do = watch
            lazy.play(game, player, 600)
            self.assertEqual(hidden[:5], [])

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
