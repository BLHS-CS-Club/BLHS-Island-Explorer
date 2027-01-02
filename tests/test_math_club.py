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


def break_down():
    return __import__("break_down")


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

    def test_the_line_and_the_arrow_say_where_it_helps(self):
        """Every crate he can get has a side, a number and an arrow, also when it can't make her level yet."""
        game = game_of(3)
        for n in range(1, 10):
            for mark in (-5, -3, 1, 4):
                game.crates = []
                self.on_the_ship(game, n, mark)
                crate = __import__("ship").Crate(game.fits())
                with self.subTest(n=n, mark=mark, crate=crate.n):
                    self.assertEqual("Put %d more on the %s side" % (n * abs(mark), "left" if mark > 0 else "right"), game.asks(crate))
                    self.assertTrue(game.helps(crate.n) * mark < 0)

    def test_the_key_beside_him_is_the_one_he_needs(self):
        """First the way to the arrow, and over it the one that lets go."""
        game = game_of(3)
        self.steps(game, 0.3)
        self.assertEqual("[left] Move", game.tip.text)
        game.crane, game.rests, game.speed, game.swing = game.on_ship(-120)[0], -3, 0, 0
        self.steps(game, 0.1)
        self.assertEqual("[space] Let go", game.tip.text)

    def test_the_first_wave_says_where_to_run(self):
        """There's an arrow over the mark, and the line and the key say the same."""
        game = game_of(3)
        game.clock_on()
        game.time_up()
        self.assertTrue(self.steps(game, 6, lambda: game.wave and game.shows_mark))
        self.steps(game, 0.1)
        side = "left" if game.wave > 0 else "right"
        self.assertEqual(-game.wave * game.counts // 8, game.shows_mark)
        # the line names the place, so it's true wherever he stands, and the key is the way from there
        for walks, key in ((-199, "right"), (199, "left")):
            game.walks, game.speed = walks, 0
            self.steps(game, 0.05)
            with self.subTest(walks=walks):
                self.assertEqual("Run to the %d on the %s side" % (abs(game.shows_mark), side), game.task[0])
                self.assertEqual("[%s] Run" % key, game.tip.text)
                # and it hangs in front of him, never over his face
                self.assertGreater(abs(game.tip.x - game.runner.x), 50)
        game.walks, game.speed = game.shows_mark * 40, 0
        self.steps(game, 0.35)
        self.assertEqual("Stay on the %d" % abs(game.shows_mark), game.task[0])
        self.assertEqual("", game.tip.text)

    def test_what_a_crate_counts_stays_long_enough_to_read(self):
        """The sum stands still over the crate for a second and a half, and then it's gone."""
        game = game_of(3)
        self.on_the_ship(game, 6, 2)
        crate = game.crates[-1]
        game.part, crate.does = "load", "stands"
        game.run(game.counts_out(crate, "6 x 2 = 12"))
        sums = lambda: [a for a in game._all if getattr(a, "text", "") == "6 x 2 = 12"]
        self.steps(game, 1.2)
        self.assertEqual(1, len(sums()))
        self.steps(game, 0.6)
        self.assertEqual([], sums())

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

    def test_the_paw_says_what_to_press(self):
        """First the way to the chalk line, and the key only once he stands there."""
        game = game_of(4)
        self.assertTrue(self.steps(game, 2, lambda: game.things and game.tip.text))
        self.assertEqual("[right] Run", game.tip.text)
        game.thor.x = game.things[0].x + game.things[0].spot_x
        self.steps(game, 0.1)
        self.assertEqual("[space] Cut", game.tip.text)
        game.plucks()
        self.assertLess(game.last[1], 4)

    def test_whoever_is_last_gets_one_more_cut(self):
        """Close enough and he stays in with a star. Too far off, and it says why there's none."""
        for off, done in (2, [1]), (40, []):
            game, heard = game_of(4), []
            game.news = lambda text, sub=None, seconds=4: heard.append(text)

            def one(*more, **others):
                yield 0.1
                return off
            game.one = one
            game.off, game.cuts = 90, 4
            game.run(game.sits_down())
            self.steps(game, 4)
            with self.subTest(off=off):
                self.assertEqual(done, game._done)
                self.assertEqual(0, game.spare)
                self.assertEqual(3, len(game.rivals))
                self.assertEqual(not done, "You were off the most" in heard)

    def test_the_words_say_which_side_was_wrong(self):
        game = game_of(4)
        self.assertEqual(["Too far right", "A bit too far left"], [game.beside(70, 50), game.beside(20, 25)])

    def test_everything_can_be_cut_between_the_fires(self):
        """Whatever comes in, he can get under the right spot while the string holds it."""
        game_of(4)
        knowdown = __import__("knowdown")
        for name in knowdown.EASY + knowdown.MORE:
            for want in (25, 33.33, 50, 66.67, 75):
                thing = knowdown.Thing(name, 320, 200, want)
                with self.subTest(thing=name, want=want):
                    self.assertLess(abs(thing.share(320 + thing.spot()) - want), 4)
                    for x in 40 + thing.wide / 2, 600 - thing.wide / 2:
                        self.assertTrue(knowdown.WALK[0] - 12 < x + thing.spot() < knowdown.WALK[2] + 12)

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

    def test_the_first_way_up_waits_for_him(self):
        """The key hangs there and nothing moves until he presses it, but nobody waits forever."""
        game = game_of(1)
        self.assertTrue(self.steps(game, 5, lambda: game.waited > 1))
        where = game.chalk.x, game.ride.x
        self.steps(game, 2)
        self.assertEqual(where, (game.chalk.x, game.ride.x))
        self.assertEqual("[up] Up", game.tip.text)
        for _ in range(30):
            pump.minigame._step(game, {"h": ("up",), "m": (0, -1), "p": None, "e": [], "n": 1})
        self.assertGreater(game.chalk.x, where[0] + 20)
        self.assertEqual(1, len(game.lessons))
        self.assertTrue(self.steps(game, 20, lambda: not game.lessons))

    def test_hitting_every_key_draws_no_line(self):
        """Then only a dot right on the line counts. Somebody who goes up and down, or tries one wrong key, never notices."""
        game = game_of(1)
        for t in range(20):
            game.time = 10 + t * 0.5
            game.arrows = (0, -1 if t % 2 else 1)
            self.assertFalse(game.too_wild())
        game.press("space")
        self.assertFalse(game.too_wild())
        for key in ("space", "left", "a", "right", "1", "space"):
            game.press(key)
        self.assertTrue(game.too_wild())
        game.time += 2.1
        self.assertFalse(game.too_wild())

    def test_the_line_on_top_says_the_same_way_as_the_key(self):
        """After the rain it says down until he's at the dots, and it never says down when the key says up."""
        plays = runpy.run_path(os.path.join(lazy.PLAYS, "math-club.py"))["plays"]
        seen = set()

        def watched(me, game):
            plays(me, game)
            if "rain" in game.starts and game.chalk.x > game.starts["rain"] and game.top > 1e8:
                coming = next((one for one in game.graphs if one.ends > game.chalk.x), None)
                between = coming and game.chalk.x < coming.x - 10 and abs(game.chalk.y - coming.dots[0].y) > 30
                key = game.tip.text.split()[-1] if game.tip.text and game.tip.alpha else ""
                if between and key:
                    seen.add((key, game.task))
        for n, who in enumerate(("slow", "good")):
            lazy.play(game_of(1, begins=False), people.PEOPLE[who](n, watched))
        self.assertIn(("Down", "Now down again, he lands there"), seen)
        self.assertEqual([], [one for one in seen if one[0] == "Down" and "up" in one[1].split() or one[0] == "Up" and "down" in one[1]])

    def test_a_nearly_flat_line_still_gets_him_over_the_rain(self):
        game_of(1)
        board = __import__("board")
        line = board.Chalkline(0, 185)
        line.draw_to(390, 185)
        ride = board.Ride(line, 10, 185, cruise=136)
        self.assertGreater(board.jump(ride, 390)[1][-1][0], 520)

    def test_a_graph_he_drew_flat_goes_into_the_sky_too(self):
        """The first numbers of the last hill are all within reach of a flat line."""
        game = game_of(1)
        game.keep([(0, 240), (50, 240), (100, 240)])
        self.steps(game, 0.2)
        self.assertEqual(1, len(game.sky))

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
        self.assertGreater(knows, runs * 1.5)          # the gold ones are for everybody

    def test_a_prime_turns_gold_by_itself(self):
        """Nobody has to know all of them. After a lost round the gold comes sooner, and everything rolls slower."""
        game = game_of(2)
        game.gilded, game.asleep = False, False
        stone = game.add(break_down().Stone(17, 500, 200, 0, 0), break_down().Whole(17))
        self.assertNotIn("gold", stone.ball.picture)
        for _ in range(int(game.glows * 60) + 5):
            game.update(1 / 60)
        self.assertIn("gold", stone.ball.picture)
        self.assertEqual(sorted(break_down().GLOWS, reverse=True), list(break_down().GLOWS))
        self.assertEqual(sorted(break_down().CALM, reverse=True), list(break_down().CALM))

    def test_the_first_wrong_jump_costs_nothing(self):
        game = game_of(2)
        game.gilded, game.asleep = False, False
        game.mine, game.paid, game.score = [2, 3, 5, 7, 11], [1] * 5, 5
        game.clonk(game.add(break_down().Stone(17, 300, 200, 0, 0), break_down().Whole(17)))
        self.assertEqual(5, game.score)
        game.clonk(game.add(break_down().Stone(13, 300, 200, 0, 0), break_down().Whole(13)))
        self.assertEqual(4, game.score)

    def test_how_many_in_a_row_comes_when_the_sum_is_gone(self):
        """Both hang over him, so they can't be there at the same time."""
        game = game_of(2)
        said = []
        game.float = lambda text, at, tone="plain": said.append((text, bool(game.sign)))
        game.clock, game.chain, game.runner.y = 60, 3, 150
        game.tell("20 = 4 x 5", 300, 200)
        for _ in range(180):
            pump.minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1})
        self.assertEqual([("3 in a row!", False)], [one for one in said if "row" in one[0]])

    def test_the_key_under_him_goes_away_when_he_knows_it(self):
        """He sees arrows when the gold one is far away, and nothing any more after he has done it a few times."""
        game = game_of(2)
        game.add(break_down().Stone(3, 560, 227, 0, 0), break_down().Whole(3)).seen = 1
        game.runner.x = 100
        game.hints()
        self.assertEqual("[right] Grab it", game.tip.text)
        game.right, game.quiet_for = 5, 0
        game.hints()
        self.assertEqual("", game.tip.text)
        game.quiet_for = 3
        game.hints()
        self.assertEqual("[right] Grab it", game.tip.text)

    def test_the_head_falls_apart_for_everybody(self):
        """Also when nobody presses anything, because his team does it then."""
        game = game_of(2, begins=False)
        lazy.play(game, people.PEOPLE["normal"](0, lambda me, game: None))
        self.assertTrue(game.over)
        self.assertEqual([2, 3, 5, 7, 11, 13], game.whole.mine)
        self.assertEqual(0, game.stars)


if __name__ == "__main__":
    unittest.main()
