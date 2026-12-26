"""Math Club: how long a year takes, what counts in every game, and that the things he cuts weigh what areas.py says.

Who gets how many stars is in tests/test_lazy.py, and python tools/lazy.py math-club prints it.
"""
import math
import os
import random
import re
import runpy
import struct
import unittest
import zlib

import minigame
from tests import pump
from tools import lazy, people

ISLE = next(os.path.join(r, "math-club") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "math-club")))
GAMES = ("hill", "BuildTheHill"), ("break_down", "BreakItDown"), ("ship", "SolveForX"), ("knowdown", "Knowdown")


def game_of(year, begins=True):
    pump.load("math-club")
    random.seed(year)
    file, name = GAMES[year - 1]
    game = getattr(__import__(file), name)(year)
    if begins:
        pump.begin(game)
    return game


def solid(name):
    """How many pixels of every column of a picture aren't empty. A PNG is rows of numbers, each one kept as the step from its neighbor."""
    with open(os.path.join(ISLE, "art", name + ".png"), "rb") as f:
        data = f.read()
    wide, tall, bits, kind = struct.unpack(">IIBB", data[16:26])
    assert (bits, kind) == (8, 6), "save %s.png with 8 bits and see-through" % name
    packed, at = b"", 8
    while at < len(data):
        long, what = struct.unpack(">I4s", data[at:at + 8])
        packed += data[at + 8:at + 8 + long] if what == b"IDAT" else b""
        at += long + 12
    raw, before, columns = zlib.decompress(packed), bytearray(wide * 4), [0] * wide
    for y in range(tall):
        way, row = raw[y * (wide * 4 + 1)], bytearray(raw[y * (wide * 4 + 1) + 1:(y + 1) * (wide * 4 + 1)])
        for i in range(wide * 4):
            a, b, c = row[i - 4] if i > 3 else 0, before[i], before[i - 4] if i > 3 else 0
            near = min((abs(b - c), 0, a), (abs(a - c), 1, b), (abs(a + b - 2 * c), 2, c))[2]
            row[i] = (row[i] + (0, a, b, (a + b) // 2, near)[way]) % 256
        for x in range(wide):
            columns[x] += row[x * 4 + 3] > 100
        before = row
    return columns


class MathClub(unittest.TestCase):
    def test_it_takes_as_long_as_it_should(self):
        """About 90 seconds in the first year and up to two minutes after that, and never more than 2:20."""
        plays = runpy.run_path(os.path.join(lazy.PLAYS, "math-club.py"))["plays"]
        for year, least, most in ((1, 90, 115), (2, 95, 140), (3, 90, 140), (4, 60, 140)):
            for n, who in enumerate(("slow", "good")):
                with self.subTest(year=year, who=who):
                    game = game_of(year, begins=False)
                    lazy.play(game, people.PEOPLE[who](n, plays))
                    self.assertTrue(game.over)
                    self.assertTrue(least <= game.time <= most, game.time)

    def test_a_crate_counts_its_number_times_the_mark(self):
        game = game_of(3)
        for n, mark in (3, 4), (6, -2), (9, 5):
            self.on_the_ship(game, n, mark)
        self.assertEqual((12, 57), (game.side(-1), game.side(1)))
        self.assertEqual(45, game.more)

    def on_the_ship(self, game, n, mark, name=None):
        crate = __import__("ship").Crate(n, name)
        crate.mark = mark
        game.crates.append(crate)

    def test_the_arrow_hangs_where_the_crate_fits(self):
        game = game_of(3)
        for n in range(1, 10):
            for mark in (-5, -2, 1, 4):
                game.crates = []
                self.on_the_ship(game, n, mark)
                with self.subTest(n=n, mark=mark):
                    self.assertEqual(-mark, game.answer(n))

    def test_there_is_a_crate_for_every_x(self):
        game = game_of(3)
        for name, _, n, mark in __import__("ship").BOXES:
            game.crates = []
            self.on_the_ship(game, n, mark, name)
            with self.subTest(box=name):
                self.assertIsNotNone(game.answer(game.fits()))

    def steps(self, game, seconds, until=None):
        """Lets it run, and says whether what we wait for happened."""
        for _ in range(int(60 * seconds)):
            pump.minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1})
            if until and until():
                return True
        return False

    def with_an_x(self, box):
        """The ship is empty, and this box is what the whale brings next."""
        game = game_of(3, begins=False)
        game.play = lambda: game.one_load(__import__("ship").Crate(box[2], box[0]))
        pump.begin(game)
        game.load.look.remove()
        game.load = None
        self.assertTrue(self.steps(game, 3, lambda: game.load and game.load.does == "hangs"))
        return game

    def test_he_hangs_on_the_crane_when_it_says_3_2_1(self):
        """Nothing moves before that's over, so start() has to put him there."""
        game = game_of(3)
        self.assertEqual(game.crane, game.thor.x)
        self.assertGreater(game.thor.y - game.thor.z, 20)
        self.assertEqual(game.under[0], game.load.look.x)

    def test_an_x_never_slides_away_from_its_own_mark(self):
        pump.load("math-club")
        for box in __import__("ship").BOXES:
            for n in range(8):
                game = self.with_an_x(box)
                game.rolls, game.sways, game.turns = 1.8, n * 0.8, random.uniform(-6, 6)
                crate, game.load = game.load, None
                game.lands(crate, game.shows_mark, game.shows_mark * 40 + random.uniform(-15, 15), 0)
                self.steps(game, 3)
                with self.subTest(box=box[0], n=n):
                    self.assertEqual(box[3], abs(crate.mark))

    def test_the_ship_never_says_how_much_x_is(self):
        """Not when something else stands on the same mark, and not on the round shield of that side."""
        game = game_of(3)
        self.on_the_ship(game, 5, 4, "y3_goat")
        self.on_the_ship(game, 1, 4)
        self.on_the_ship(game, 3, -2)
        self.on_the_ship(game, 2, -2)
        game.equation()
        self.assertEqual(("4X+4", "5x2", "?", "10"), (game.terms[4].text, game.terms[-2].text, game.sums[1].text, game.sums[-1].text))
        self.assertEqual("4X + 1 x 4", game.adds_up([c for c in game.crates if c.mark > 0]))
        for n in 2, 3:
            self.on_the_ship(game, n, 1)
        self.assertEqual("4X + 9", game.adds_up([c for c in game.crates if c.mark > 0]))

    def test_the_whale_brings_the_x_back(self):
        """Without it there's nothing to find out, so it comes back even when something else hangs on the hook already."""
        pump.load("math-club")
        for box in __import__("ship").BOXES:
            game = self.with_an_x(box)
            crate, game.load = game.load, None
            game.lands(crate, 3, 120, 0)
            self.steps(game, 3, lambda: game.load and game.load.does == "hangs")
            other = game.load
            game.overboard(crate, 1)
            with self.subTest(box=box[0]):
                self.assertTrue(self.steps(game, 3, lambda: game.load and game.load.name and game.load.does == "hangs"))
                self.assertEqual((box[0], box[2], box[3]), (game.load.name, game.load.n, abs(game.shows_mark)))
                self.assertIn("Drop the X", game.task[0])
                self.steps(game, 2)
                self.assertEqual("sinks", other.does)
                self.assertEqual([], game.crates + game.loose)

    def test_the_arrow_never_hangs_where_the_crane_cant_go(self):
        """He holds the key until it stops, and lets go. Then it lands on the last mark, also when she leans."""
        for side, key in ((1, "right"), (-1, "left")):
            for more in (0, 30, -30):
                game = game_of(3)
                game.play = lambda: None
                self.on_the_ship(game, abs(more) // 10 or 1, (3 if more > 0 else -3) if more else -1)
                for _ in range(150):
                    pump.minigame._step(game, {"h": (key,), "m": (side, 0), "p": None, "e": [], "n": 1})
                self.steps(game, 1.5)
                crate = game.load
                game.lets_go()
                self.steps(game, 1, lambda: crate.does == "stands")
                with self.subTest(side=side, more=more):
                    self.assertEqual(5 * side, crate.mark)

    def test_waiting_on_the_right_mark_loses_nothing(self):
        """Whoever sees the number and runs there right away keeps all eight crates."""
        game = game_of(3)
        self.steps(game, 0.1)
        game.clock_on()
        game.clock = 0.01
        while not game.over and game.time < 60:
            far = -game.wave * game.counts // 8 * 40 - game.walks if game.wave and game.part == "storm" else 0
            way = 0 if abs(far) < 10 else 1 if far > 0 else -1
            pump.minigame._step(game, {"h": (["left", "right"][way > 0],) if way else (), "m": (way, 0), "p": None, "e": [], "n": 1})
        self.assertEqual(8, len(game.crates))

    def test_nothing_from_before_gets_into_the_storm(self):
        """He lets go in the last moment, and then there are still only the eight crates for the trip."""
        for before in (0.02, 0.1, 0.2, 0.3, 0.45, 0.6, 0.8):
            game = game_of(3)
            self.steps(game, 1)
            game.clock_on()
            game.clock = before + 0.5
            self.steps(game, 1, lambda: game.clock <= before)
            game.lets_go()
            with self.subTest(before=before):
                self.assertTrue(self.steps(game, 3, lambda: game.part == "storm"))
                self.steps(game, 1.6)
                self.assertEqual((8, None, []), (len(game.crates), game.load, game.loose))
                game.lets_go()
                self.assertEqual([], game.loose)

    def test_the_last_crate_still_counts(self):
        """It lands after the clock ran out and makes her level, so the bell rings before the storm comes."""
        game = game_of(3)
        self.steps(game, 0.5)
        self.on_the_ship(game, 4, 3)
        game.clock_on()
        crate, game.load, game.clock = game.load, None, 0.01
        game.lands(crate, -3, -120, 0)
        self.assertTrue(self.steps(game, 3, lambda: game.levels))
        self.assertTrue(self.steps(game, 3, lambda: game.part == "storm"))

    def test_nobody_reads_the_ship_through_a_wave(self):
        """Where the wave stands there's nothing but its own number, and the other side says the marks."""
        game = game_of(3)
        game.clock_on()
        game.time_up()
        for _ in range(60 * 12):
            pump.minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1})
            if game.wave and game.waves[game.wave].up > 0.5:
                break
        self.assertEqual([""] * 5, [game.terms[mark * game.wave].text for mark in range(1, 6)])
        self.assertEqual(["1", "2", "3", "4", "5"], [game.terms[-mark * game.wave].text for mark in range(1, 6)])
        self.assertEqual({""}, {word.text for word in game.sums.values()})
        self.assertEqual(str(game.counts), game.number.text)

    def test_the_middle_is_a_hundred_percent(self):
        """He plucks right under the middle, and both halves together have every strip."""
        game = game_of(4)
        for name, row in __import__("areas").AREAS.items():
            thing = __import__("knowdown").Thing(name, 320, 200)
            x = 320 - thing.wide / 2
            while thing.share(x) < 50:
                x += 0.5
            game.things, game.pieces, game.ready, game.string_x = [thing], [], 0, x
            game.plucks()
            with self.subTest(thing=name):
                self.assertLess(game.last[1], 2)
                self.assertEqual(len(row), sum(len(half.parts) for half in game.pieces))
            for half in game.pieces:
                half.remove()

    def test_the_things_weigh_what_the_pictures_say(self):
        if pump.locked(os.path.join(ISLE, "art", "paw_whole.png")):
            self.skipTest("the paintings only open in the game now")
        """After a new painting the numbers it prints here go into areas.py."""
        pump.load("math-club")
        for name, row in __import__("areas").AREAS.items():
            columns = solid(name + "_whole")
            step = len(columns) // len(row)
            with self.subTest(thing=name):
                self.assertEqual(row, tuple(sum(columns[n:n + step]) for n in range(0, len(columns), step)))
                self.assertEqual(columns, solid(name + "_cut"))

    def test_the_host_asks_for_what_gets_two_stars(self):
        with open(os.path.join(ISLE, "island.py"), encoding="utf-8") as f:
            self.assertEqual([str(game_of(2, begins=False).goals[1])], re.findall(r"Can you get (\d+) points", f.read()))

    # ---- year 1

    def test_the_line_starts_under_him(self):
        game = game_of(1)
        self.assertLess(game.line.parts[0].points[0][0], game.ride.x - 40)
        self.assertGreater(game.line.parts[0].points[-1][0], game.ride.x + 40)

    def test_every_graph_fits_in_the_picture(self):
        game_of(1)
        board = __import__("board")
        for name in board.GRAPHS:
            for y in (board.TOP, 170, board.LOW):
                with self.subTest(graph=name, y=y):
                    self.assertTrue(all(board.TOP <= spot[1] <= board.LOW for spot in board.graph(name, 0, y)))

    def test_he_comes_down_behind_the_rain(self):
        """Whoever goes up before a shower lands on the new line, whatever he rolls like."""
        game_of(1)
        board = __import__("board")
        for speed in (130, 200, 300):
            for push in (0, 90):
                with self.subTest(speed=speed, push=push):
                    line = board.Chalkline(0, 230)
                    line.draw_to(200, 230)
                    line.draw_to(390, 130)
                    ride = board.Ride(line, 10, 230, speed, push)
                    ride.leap, spots = board.jump(ride, 390)
                    line.draw_to(520, None)
                    line.draw_to(1200, 200)
                    while ride.x < 900 and ride.y < board.TRAY:
                        ride.step(1 / 60)
                    self.assertGreater(ride.x, 520)
                    self.assertGreater(spots[-1][0], 520)

    def test_the_circle_leaves_him_where_the_line_goes_on(self):
        game_of(1)
        board = __import__("board")
        line = board.Chalkline(0, board.LOW)
        line.draw_to(900, board.LOW)
        ride = board.Ride(line, 100, board.LOW)
        ride.ring, highest = (300, board.LOW - board.ROUND), board.LOW
        while ride.x < 600:
            ride.step(1 / 60)
            highest = min(highest, ride.y)
        self.assertLess(highest, board.LOW - 2 * board.ROUND + 2)
        self.assertEqual(("line", None), (ride.where, ride.ring))

    def watched(self, year, look, who="good"):
        """A round where somebody looks at the game after every step."""
        game = game_of(year, begins=False)
        was = game.update

        def update(dt):
            was(dt)
            look(game)
        game.update = update
        lazy.play(game, people.PEOPLE[who](0, runpy.run_path(os.path.join(lazy.PLAYS, "math-club.py"))["plays"]))
        self.assertTrue(game.over)
        return game

    def test_nothing_hangs_in_front_of_anything_in_the_sky(self):
        """His ears stay under the signs, the drawings are far apart, and at the moon the small graphs are gone."""
        highest, closest, most = [999], [999], [0]

        def look(game):
            if not game.flying:
                highest[0] = min(highest[0], game.ride.y)
                most[0] = max(most[0], len(game.sky))
                spots = sorted([one.x for one in game.town])
                closest[0] = min([b - a for a, b in zip(spots, spots[1:])] + closest)
            else:
                self.assertEqual([], game.sky)
        self.watched(1, look)
        self.assertGreater(highest[0], 90)
        self.assertGreater(closest[0], 600)
        self.assertTrue(4 < most[0] <= 9, most[0])

    # ---- year 2

    def test_every_number_can_be_read(self):
        """The stones push each other away, so hardly ever does one lie in front of the number of another one."""
        seen, hidden = [0], [0]

        def look(game):
            if game.clock:
                seen[0] += len(game.stones)
                hidden[0] += len([s for s in game.stones if not s.words.alpha])
        game = self.watched(2, look)
        self.assertLess(hidden[0], seen[0] * 0.05)
        self.assertGreater(game.jaw.y, 262)            # in front of the head, or nobody sees it move
    def test_a_number_breaks_until_only_primes_are_left(self):
        pump.load("math-club")
        stones = __import__("stones")
        for n in (4, 6, 12, 51, 53, 64, 91, 100, 144, 30030):
            left, primes = [n], []
            while left:
                one = left.pop()
                if stones.prime(one):
                    primes.append(one)
                else:
                    left += stones.halves(one)
            with self.subTest(n=n):
                self.assertEqual(stones.primes_of(n), sorted(primes))

    def test_knowing_the_primes_pays(self):
        """Whoever jumps on every number, or runs into every number, gets a lot less than somebody who knows which ones break."""
        def points(thinks):
            total = 0
            for n in range(3):
                plays = runpy.run_path(os.path.join(lazy.PLAYS, "math-club.py"))["plays"]
                if thinks is not None:
                    plays.__globals__["is_prime"] = lambda me, game, stone: thinks
                game = game_of(2, begins=False)
                random.seed(n)
                lazy.play(game, people.PEOPLE["good"](n, plays))
                total += game.score
            return total
        knows, jumps, runs = points(None), points(False), points(True)
        self.assertGreater(knows, jumps * 1.25)
        self.assertGreater(knows, runs * 2)

    def test_the_head_falls_apart_for_everybody(self):
        """Also when nobody presses anything, because his team does it then."""
        game = game_of(2, begins=False)
        lazy.play(game, people.PEOPLE["normal"](0, lambda me, game: None))
        self.assertTrue(game.over)
        self.assertEqual([2, 3, 5, 7, 11, 13], game.whole.mine)
        self.assertEqual(0, game.stars)


if __name__ == "__main__":
    unittest.main()
