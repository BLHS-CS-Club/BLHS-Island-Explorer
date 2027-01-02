"""Football: whether every year of it can be won, and by whom.

    python -m tests.test_football 2 20      lets a good, a normal and a slow player play year 2 twenty times each
"""
import math
import os
import random
import sys
import unittest

import minigame
from tests import pump
from tests.pump import press
from tools import manifest


class Fan:
    """Plays football the way somebody in front of the screen would, with the mouse or with the keys.

    think is how many seconds he needs before he draws. sees is how long it takes until he has seen that somebody
    is open or that somebody dives, off is how much too early or too late he presses then, and wrong is how often
    he presses at any time. knows is how often he remembers what makes a good line, and with 0 he draws any line.
    """

    def __init__(self, keys=False, think=0.5, sees=0.25, off=0.06, wrong=0.03, knows=1):
        self.keys, self.think, self.sees, self.off, self.wrong, self.knows = keys, think, sees, off, wrong, knows
        self.mouse = self.path = self.when = self.jumps = self.slip = self.aim = None

    def go(self, game, who, x, y):
        """Moves the mouse there, or holds the arrow keys that lead there."""
        if not self.keys:
            self.mouse = (x, y, False)
        elif isinstance(who, tuple) or abs(x - who.x) + abs(y - who.y) > 10:
            a, b = who if isinstance(who, tuple) else (who.x, who.y)
            game.arrows = (0 if abs(x - a) < 6 else 1 if x > a else -1, 0 if abs(y - b) < 6 else 1 if y > b else -1)

    def hit(self, x, y):
        return [press("space")] if self.keys else [["click", x, y, []]]

    def after(self, game, seconds, off=None):
        """True once that many seconds went by since it was asked first."""
        if self.when is None:
            self.when = game.time + seconds + random.uniform(-1, 1) * (seconds * 0.3 if off is None else off)
        return game.time >= self.when

    def __call__(self, game):
        self.mouse, game.arrows = None, (0, 0)
        if game.kicking:
            return self.kick(*game.kicking)
        if game.waiting:
            return [press("space")]
        self.aim = None
        if game.live:
            self.path = None
            return None if game.ball._trip else self.throw(game)
        self.slip = None
        who = next((w for w in game.receivers if w.line and w.lit), None)
        if who:
            return self.draw(game, who)
        self.path = None
        if game.level > 2 and game.defense:
            return self.defend(game)
        if game.level == 4:
            return self.run(game)
        self.when = None

    def shape(self, game, who):
        """The corners of the line he draws."""
        up, any_ = -1 if who.y > 232 else 1, random.randint
        x, y = who.x, who.y
        knows = random.random() < self.knows
        if knows and game.wet:
            a = random.choice((0, 50, 100))
            return [(x + a + 40, y), (x + a + 75, y + up * 15), (x + a + 98, y + up * 45), (x + a + 100, y + up * 110)]
        if knows:
            a = any_(70, 130)
            return random.choice(([(x + a, y), (x + a, y + up * 115)], [(x + a, y), (x + a + 60, y + up * 110)], [(x + a + 40, y), (x + a - 40, y + up * 80)]))
        if game.level > 1 and random.random() < 0.6:
            a = any_(40, 150)
            return [(x + a, y), (x + a + any_(-50, 40), y + up * any_(50, 100))]
        out = []
        for i in range(random.choice((1, 2, 2, 3))):
            x, y = x + any_(20, 130), min(292, max(172, y + any_(-90, 90)))
            out.append((x, y))
        return out

    def draw(self, game, who):
        if self.path is None:
            self.path, self.when = [(min(606, x), min(290, max(174, y))) for x, y in self.shape(game, who)], None
            self.pen = (who.x, who.y)
        if not self.after(game, self.think):
            return None
        chalk = who.line.points[-1]
        if not self.path or not who.line.chalk > 0:
            self.path, self.when = None, None
            return [press("space")] if self.keys else None
        x, y = self.path[0]
        if self.keys:
            if abs(x - chalk[0]) + abs(y - chalk[1]) < 14:
                self.path.pop(0)
            else:
                self.go(game, chalk, x, y)
            return None
        far = math.hypot(x - self.pen[0], y - self.pen[1])
        if far < 6:
            self.path.pop(0)
        else:
            self.pen = (self.pen[0] + (x - self.pen[0]) / far * 5, self.pen[1] + (y - self.pen[1]) / far * 5)
        self.mouse = (*self.pen, True)

    def throw(self, game):
        if self.slip is None:
            # sometimes he presses too early for no reason
            self.slip = game.time + random.uniform(0.4, 1.4) if random.random() < self.wrong else 1e9
        if game.time > self.slip:
            self.slip = 1e9
            return self.hit(320, 200)
        who = next((w for w in game.receivers if w.open), None)
        if who is None:
            self.when = None
            # nobody gets open any more, so he tries it anyway
            done = all(w.went > w.line.long + 60 for w in game.receivers)
            return self.hit(320, 200) if done and random.random() < 0.01 else None
        return self.hit(who.x, who.y - 30) if self.after(game, self.sees, self.off) else None

    def kick(self, gone, swing):
        """Presses when the line is between the goal posts, for the first time he has seen it coming."""
        if self.aim is None:
            self.aim = next(swing * (0.25 + 0.5 * n) for n in range(9) if swing * (0.25 + 0.5 * n) > self.sees) + random.uniform(-1, 1) * self.off + (0.3 if random.random() < self.wrong else 0)
        return [press("space")] if gone >= self.aim else None

    def defend(self, game):
        """Runs to where the ball comes down and jumps, or runs after whoever has it."""
        them, trip = game.receivers[0].guard, game.ball._trip
        if game.cross.alpha and trip:
            if self.after(game, self.sees, self.off):
                self.go(game, game.thor, game.cross.x, game.cross.y)
            if self.jumps is None:
                self.jumps = 0.25 + random.uniform(-1, 1) * self.off + (0.5 if random.random() < self.wrong else 0)
            if trip.total - trip.gone < self.jumps:
                self.jumps = -9
                return self.hit(game.cross.x, game.cross.y)
            return None
        self.when = self.jumps = None
        if game.holder and game.holder.shirt == "white_shirt":
            them = them if game.holder is game.rusher else game.holder
            self.go(game, game.thor, them.x - 25, them.y)

    def run(self, game):
        """Runs round everybody who comes close and jumps over whoever dives, or runs to the ball."""
        who, hunters = game.holder, game.hunters
        if who not in (game.thor, game.receivers[0]):
            self.when = None
            if not game.stopped or game.ball.z:
                self.go(game, game.thor, game.ball.x, game.ball.y)
            return None
        if game.stopped:
            return None
        near = [g for g in hunters if g.x > who.x - 10 and not g.lying and not g.dives > game.time and g.x - who.x < (150 if self.knows else 90)]
        g = min(near, key=lambda g: g.x) if near else None
        self.go(game, who, who.x, max(178, min(286, who.y if not g else g.y + (60 if g.y < 232 else -60))))
        if not any(g.dives > game.time and g.near(who, 90) for g in hunters):
            self.when = None
        elif self.when != 1e9 and self.after(game, self.sees, self.off):
            self.when = 1e9
            return self.hit(who.x + 40, who.y) if random.random() > self.wrong else None


GOOD = dict(think=0.5, sees=0.25, off=0.06, wrong=1 / 30, knows=1)
NORMAL = dict(think=1, sees=0.35, off=0.12, wrong=0.1, knows=0.6)
SLOW = dict(think=1.6, sees=0.5, off=0.2, wrong=0.2, knows=0)
ISLE = next(os.path.join(r, "football") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "football")))


def tonight(year):
    pump.load("football")
    return __import__("island").tonight(year)


def play(year, seed, **bot):
    random.seed(seed)
    return pump.play(tonight(year), Fan(**bot), most=600)


class Lazy:
    """Somebody who doesn't look at what's going on. None of them may get a star."""

    def __init__(self, kind, seed):
        self.kind, self.mouse, self.random = kind, None, random.Random(seed)
        self.beat, self.turn, self.wait = self.random.choice((0.1, 0.2, 0.3)), self.random.choice((0.25, 0.5, 0.9, 1.4)), self.random.choice((0.4, 0.8, 1.1, 1.4, 1.8))
        self.next, self.way, self.at, self.snap, self.path = 0, (0, 0), None, None, None

    def beats(self, game):
        """True every time he presses something again."""
        if game.time < self.next:
            return False
        self.next = game.time + self.beat
        return True

    def __call__(self, game):
        self.mouse, game.arrows = None, (0, 0)
        return getattr(self, self.kind)(game)

    def walks(self, game):
        """Left and right, and space all the time."""
        game.arrows = (1 if game.time / self.turn % 2 < 1 else -1, 0)
        return [press("space")] if self.beats(game) else None

    def mashes(self, game):
        """Every key and every spot on the screen."""
        any_, now = self.random, None
        if self.beats(game):
            self.way = any_.choice((-1, 0, 1)), any_.choice((-1, 0, 1))
            self.at = any_.randint(0, 640), any_.randint(150, 300), any_.random() < 0.6
            now = [press(any_.choice(("space", "enter", "a", "1", "e")))] if any_.random() < 0.6 else [["click", self.at[0], self.at[1], []]]
        game.arrows, self.mouse = self.way, self.at
        return now

    def same(self, game):
        """The same line every time, and he throws after the same time every time."""
        if game.live:
            self.path = None
            self.snap = self.snap or game.time
            return [press("space")] if game.time > self.snap + self.wait and not game.ball._trip else None
        self.snap = None
        who = next((w for w in game.receivers if w.line and w.lit), None)
        if not who:
            game.arrows = (0, -1)
            return [press("space")] if self.beats(game) else None
        if self.path is None:
            self.path, self.pen = [(who.x + 100, who.y), (who.x + 104, who.y + (90 if who.y < 232 else -90))], (who.x, who.y)
        if self.path:
            x, y = self.path[0]
            far = max(0.01, math.hypot(x - self.pen[0], y - self.pen[1]))
            if far < 6:
                self.path.pop(0)
            else:
                self.pen = (self.pen[0] + (x - self.pen[0]) / far * 5, self.pen[1] + (y - self.pen[1]) / far * 5)
            self.mouse = (*self.pen, True)

    def nothing(self, game):
        """He went to get something to eat."""


class Football(unittest.TestCase):
    def test_everybody_who_tries_gets_stars(self):
        """Two of them for somebody who plays it the first time, in four of five games, and one for somebody slow."""
        for year in (1, 2, 3, 4):
            for bot, stars in ((NORMAL, 2), (SLOW, 1)):
                with self.subTest(year=year, stars=stars):
                    got = [play(year, seed, keys=seed % 2 == 1, **bot).stars for seed in range(5)]
                    self.assertGreaterEqual(sum(n >= stars for n in got), 4, got)

    def test_nobody_gets_a_star_without_looking(self):
        for year in (1, 2, 3, 4):
            for kind in ("walks", "mashes", "same", "nothing"):
                with self.subTest(year=year, kind=kind):
                    random.seed(3)
                    self.assertEqual(0, pump.play(tonight(year), Lazy(kind, 3), most=600).stars)

    def test_the_game_waits_for_the_first_line(self):
        for year in (1, 2):
            game = tonight(year)
            pump.begin(game)
            clock = game.clock
            for step in range(20 * 60):
                minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1})
            self.assertFalse(game.over)
            self.assertAlmostEqual(clock, game.clock, 1)

    def test_whoever_says_he_is_open_catches_it(self):
        for year in (1, 2):
            random.seed(year)
            game, bot, tries = tonight(year), Fan(sees=0, off=0, wrong=0), []
            caught, throw = game.caught, game.throw
            game.caught = lambda who: tries.append("caught") or caught(who)
            game.throw = lambda who: tries.append("open" if who.open else "not open") or throw(who)
            pump.play(game, bot, most=600)
            self.assertGreater(tries.count("open"), 5)
            self.assertNotIn(("open", "open"), list(zip(tries, tries[1:])))

    def test_the_key_to_throw_hangs_at_whoever_gets_the_ball(self):
        """Only while somebody is open or has run all of his line, and the box says to wait before that."""
        for year in (1, 2):
            random.seed(year)
            game, seen = tonight(year), []
            throw = game.throw
            game.throw = lambda who: seen.append((game.hint.text, game.hint.who is who, who.open or who.went >= who.line.long or game.coming)) or throw(who)
            pump.play(game, Fan(keys=True, **dict(NORMAL, wrong=0)), most=600)
            self.assertGreater(len(seen), 5)
            self.assertLessEqual(set(seen), {("[space] Throw", True, True), ("[space] Catch", True, True)})

    def test_only_the_one_who_gets_the_ball_says_he_is_open(self):
        """And nobody says it while he still draws the lines, or after the play."""
        both, says = [], []
        for seed in range(3):
            random.seed(seed)
            bot = Fan(keys=True, **dict(GOOD, sees=1))

            def look(game):
                loud = [who for who in game.receivers if who.bubble]
                both.append(sum(who.open for who in game.receivers) > 1)
                says.append(len(loud) if game.live else 9 * len(loud))
                return bot(game)
            pump.play(tonight(2), look, most=600)
        self.assertTrue(any(both))
        self.assertEqual({0, 1}, set(says))

    def test_the_box_says_so_when_somebody_runs_at_him(self):
        random.seed(5)
        game, came = tonight(2), []
        sack = game.sack
        game.sack = lambda: came.append((game.coming, game.hint.text)) or sack()
        pump.play(game, Fan(**dict(NORMAL, sees=3)), most=600)
        self.assertTrue(came)
        self.assertEqual({True}, {coming and text.startswith("[space]") for coming, text in came})

    def test_the_first_year_is_easy_until_the_first_touchdown(self):
        """The guard falls down again after a throw that came too early, and never once he has scored."""
        random.seed(2)
        game, bot, throws = tonight(1), Fan(**GOOD), []
        right, throw = bot.throw, game.throw
        game.throw = lambda who: throws.append((game.touchdowns, game.easy)) or throw(who)
        bot.throw = lambda g: [press("space")] if not throws else right(g)
        pump.play(game, bot, most=600)
        self.assertEqual([(0, True), (0, True)], throws[:2])
        self.assertEqual([], [n for n, (done, easy) in enumerate(throws) if easy != (done == 0)])
        self.assertGreater(throws[-1][0], 0)

    def test_in_the_rain_nobody_tells_him_to_draw_a_sharp_turn(self):
        said, wet = [], 0
        for seed in range(4):
            random.seed(seed)
            game, bot = tonight(1), Fan(**dict(NORMAL, knows=0))
            call = game.call
            game.call = lambda text=None, *rest: said.append((game.wet, text or "")) or call(text, *rest)
            pump.play(game, bot, most=600)
            wet += game.wet
        self.assertTrue(wet)
        self.assertTrue(any("sharp turn in" in text for rain, text in said if not rain))
        self.assertEqual([], [text for rain, text in said if rain and "sharp turn in" in text])

    def test_the_line_he_is_shown_in_the_rain_is_round(self):
        for wet in (False, True):
            game = tonight(1)
            pump.begin(game)
            who, Line = game.receivers[0], __import__("players").Line
            who.lit, who.line = True, Line(who.x, who.y)
            made, shown, game.wet = Line.draw_to, [], wet
            try:
                Line.draw_to = lambda line, x, y: shown.append(line) or made(line, x, y)
                for step in game.show_him(who):
                    game.dt = 1 / 60
                    if len(shown) > 200:
                        break
            finally:
                Line.draw_to = made
            self.assertGreater(shown[0].long, 130)
            self.assertEqual(wet, not shown[0].corners)

    def test_when_the_time_runs_out_while_he_draws_he_hears_that_it_is_the_last_play(self):
        said = []
        game, bot = tonight(1), Fan(**GOOD)
        call = game.call
        game.call = lambda text=None, *rest: said.append((game.clock > 0, text)) or call(text, *rest)

        def slow(game):
            if 10 < game.clock < 20 and any(who.lit for who in game.receivers):
                game.clock = 0.5                       # as if he had thought about it for that long
                bot.when = game.time + 2
            return bot(game)
        random.seed(1)
        pump.play(game, slow, most=600)
        self.assertEqual(1, said.count((False, "This is the last play")))

    def test_who_only_watches_still_gets_a_few_seconds_for_the_last_play(self):
        """It said this is the last play, and a moment later the game was over."""
        game, bot, heard, ended = tonight(1), Fan(**GOOD), [], []
        call, end = game.call, game.the_end
        game.call = lambda text=None, *rest: (text == "This is the last play" and heard.append(game.time)) or call(text, *rest)
        game.the_end = lambda: ended.append(game.time) or end()
        random.seed(1)
        pump.play(game, lambda game: None if game.plays else bot(game), most=600)
        self.assertEqual(1, len(heard))
        self.assertGreater(ended[0] - heard[0], 6)
        self.assertLess(ended[0] - heard[0], 12)

    def test_a_kick_between_the_posts_is_one_more_point(self):
        """Next to them it isn't, and when he doesn't press anything the game goes on without him."""
        for when, more in ((0.75, 1), (0.5, 0), (9, 0)):
            with self.subTest(when=when):
                random.seed(1)
                bot = Fan(**GOOD)
                bot.kick = lambda gone, swing: [press("space")] if gone >= swing * when else None
                game = pump.play(tonight(1), bot, most=600)
                self.assertGreater(game.kicks, 0)
                self.assertEqual(6 * game.touchdowns + more * game.kicks, game.score)

    def test_nobody_dives_at_him_before_he_has_jumped_once(self):
        game, quiet = tonight(4), {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}
        pump.begin(game)
        while not game.waiting and game.time < 20:
            minigame._step(game, quiet)
        x = game.thor.x
        for step in range(5 * 60):
            minigame._step(game, quiet)
        self.assertEqual((True, x, 0), (game.waiting, game.thor.x, game.thor.lying))
        self.assertIn("Jump", game.hint.text)
        minigame._step(game, dict(quiet, e=[press("space")]))
        high = 0
        while game.thor.x < x + 40 and not game.thor.lying:
            minigame._step(game, quiet)
            high = max(high, game.thor.z)
        self.assertEqual((True, 0), (high > 20, game.thor.lying))
        self.assertEqual(1, game.leapt)

    def test_the_sixth_dive_he_jumps_over_is_a_star(self):
        game = tonight(4)
        pump.begin(game)
        for n in range(6):
            self.assertEqual([], game._done)
            game.over_him(game.rusher)
        self.assertEqual([2], game._done)

    def test_a_key_shows_him_the_way_around_them(self):
        """In the state final the key hangs at whoever has the ball, and it's away when he lies on the ground."""
        game, seen = tonight(4), set()
        pump.begin(game)
        while game.time < 12 and not game.receivers[0].line:
            minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [press("space")] if game.waiting else [], "n": 1})
            if game.holder is game.thor and not game.stopped and game.hint.text:
                seen.add(game.hint.text)
                self.assertIs(game.thor, game.hint.who)
        self.assertTrue(any("Jump" in text for text in seen) and any("Run" in text for text in seen), seen)

    def test_the_last_stand_is_short_after_a_lost_round(self):
        """Only one of them runs then, so the arrow always shows who gets the ball."""
        for lost in (0, 1):
            game = tonight(4)
            game._easier(lost)
            pump.begin(game)
            self.assertEqual(88 + 8 * lost, game.clock)
            game.score = game.theirs + 1
            self.assertEqual(not lost, bool(game.one_more_of_them()))

    def test_their_first_throw_waits_for_him_and_does_not_count(self):
        random.seed(2)
        game, seen = tonight(3), {}

        def slowly(game):
            """He takes five seconds to get going, and jumps when the key says so."""
            if not game.trying:
                seen.setdefault("after", (game.took, game.theirs, game.clock))
                return None
            if game.cross.alpha:
                seen.setdefault("thrown", game.time)
                if game.time - seen["thrown"] > 5:
                    game.thor.x, game.thor.y = game.cross.x, game.cross.y
                if game.hint.now and "Jump" in game.hint.text:
                    seen["jumped"] = True
                    return [press("space")]
            return None
        step = game.tried
        game.tried = lambda good: (seen.setdefault("good", good), step(good))[1]
        pump.play(game, slowly, most=400)
        self.assertEqual((True, True), (seen.get("jumped"), bool(seen.get("good"))))
        self.assertEqual((0, 36, 80), (seen["after"][0], seen["after"][1], round(seen["after"][2])))

    def test_a_tie_goes_into_overtime(self):
        random.seed(1)
        game = tonight(3)

        def tie():
            game.score, game.clock = game.theirs, 0
            yield from game.overtime()
            yield from game.the_end()
        game.play = tie
        pump.play(game, Fan(**GOOD), most=100)
        self.assertTrue(game.over)
        self.assertEqual((game.theirs + 6, 0), (game.score, game.kicks))

    def test_everything_it_shows_has_a_picture(self):
        """Every actor in all four years, and nothing in paint.txt that nobody uses."""
        used = {"football", "cheerleader", "cheerleader_up", "paw_box", "round_sign", "chalk_cross"}
        used |= {shirt + pose for shirt in ("black_shirt", "white_shirt") for pose in ("", "_runs", "_jumps", "_lies")}
        with open(os.path.join(ISLE, "paint.txt"), encoding="utf-8") as f:
            self.assertEqual(used, set(manifest.things_in(f.read())))
        for year in (1, 2, 3, 4):
            game = play(year, 2, **NORMAL)
            self.assertEqual(set(), {a.picture for a in game._all if a.picture} - used - set(minigame._names))


if __name__ == "__main__":
    year, games = int(sys.argv[1]), int(sys.argv[2])
    for name, bot in (("good", GOOD), ("normal", NORMAL), ("slow", SLOW)):
        for keys in (False, True):
            got = [play(year, seed, keys=keys, **bot) for seed in range(games)]
            long = sorted(g.time for g in got)
            print("year %d  %-6s %-5s" % (year, name, "keys" if keys else "mouse"), "stars", [sum(g.stars == n for g in got) for n in range(4)],
                  " seconds %d to %d, mostly %d" % (long[0], long[-1], long[len(long) // 2]), " plays", round(sum(g.plays for g in got) / games),
                  " points", " ".join("%d" % g.score for g in sorted(got, key=lambda g: g.score)), flush=True)
