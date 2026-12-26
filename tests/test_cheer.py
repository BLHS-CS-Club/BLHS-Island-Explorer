"""Cheer: he makes it up, his team does it, everybody who watches copies it, and whoever isn't careful sees everybody sit down."""
import os
import math
import random
import unittest

import minigame
from tests import pump

ISLE = next(os.path.join(r, "cheer") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "cheer")))


def begin(year):
    random.seed(1)
    pump.load("cheer")
    game = __import__("island").day(year)
    pump.begin(game)
    return game


def wait(game, seconds, **hands):
    """Lets some time go by, with the keys and the mouse the way hands says."""
    for step in range(round(seconds * 60)):
        minigame._step(game, dict({"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}, **hands))


def press(game, key):
    wait(game, 1 / 60, e=[["press", key]])


def until(game, what, most=60, **hands):
    """Waits for something, and says if it came."""
    for step in range(most * 60):
        if what():
            return True
        minigame._step(game, dict({"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}, **hands))
    return False


class Cheer(unittest.TestCase):
    def test_nothing_goes_wrong_before_somebody_does_something(self):
        for year in (1, 2, 4):
            game = begin(year)
            wait(game, 60)
            self.assertFalse(game.over, year)
            self.assertIsNone(game.clock, year)
            self.assertEqual(0, game.score, year)

    def test_nobody_says_what_isnt_sure(self):
        """The paper says a few things that nobody has checked, and they stay out of the game."""
        for name in os.listdir(ISLE):
            if name.endswith((".py", ".json")):
                with open(os.path.join(ISLE, name), encoding="utf-8") as file:
                    text = file.read()
                for word in ("Harbor", "second time ever", "tryouts are", "costs $", "Stephanie", ".shuffle(", "gauss(", ".sample(", "zfill("):
                    self.assertFalse(word in text, (word, name))


class BackToTheGame(unittest.TestCase):
    """Year 1, the stand yells a word down and he shouts back."""

    def to(self, game, beat):
        """Jumps to a beat, and everything that would have come down before it doesn't."""
        until(game, lambda: game.song)
        for word in game.words:
            word.goes()
        game.words, game.full, game.beat = [], [], beat
        game.turn = len([p for p in game.plan if p[0] - 2 < beat])

    def on_the_beat(self, game):
        until(game, lambda: game.beat % 1 < 0.03)

    def test_the_first_word_comes_down_right_on_him_and_gets_somebody_up(self):
        game = begin(1)
        self.assertTrue(until(game, lambda: game.full, 4))
        self.on_the_beat(game)
        press(game, "space")
        wait(game, 0.4)
        self.assertEqual(1, game.score)
        self.assertEqual([], game.full)

    def test_next_to_the_beat_it_takes_two_of_them(self):
        game = begin(1)
        until(game, lambda: game.full)
        until(game, lambda: 0.45 < game.beat % 1 < 0.55)
        press(game, "space")
        wait(game, 0.4)
        self.assertEqual(0, game.score)

    def test_with_nothing_in_it_he_only_coughs_and_misses_the_next_one(self):
        game = begin(1)
        until(game, lambda: game.words and game.beat > game.words[0].beat - 0.4)
        press(game, "space")
        self.assertGreater(game.cough, game.time)
        wait(game, 0.6)
        self.assertEqual([], game.full)

    def test_a_shout_while_its_quiet_costs_everything_he_has(self):
        game = begin(1)
        for fan in game.fans[30:40]:
            game.lifts(fan, 2)
        self.to(game, 53)
        self.assertTrue(until(game, lambda: len(game.full) > 0, 6))
        self.assertTrue(game.quiet)
        before = game.score
        press(game, "space")
        self.assertEqual([], game.full)
        self.assertEqual(before - 4, game.score)

    def test_after_it_one_shout_lets_all_of_them_out(self):
        game = begin(1)
        self.to(game, 72)
        until(game, lambda: game.now)
        game.full = ["DE!"] * 9
        before = sum(f.mood for f in game.fans)
        press(game, "space")
        wait(game, 0.5 + 0.1 * 8)                # one word after the other
        self.assertEqual([], game.full)
        self.assertGreaterEqual(sum(f.mood for f in game.fans), before + 16)

    def test_a_word_nobody_catches_never_takes_anybody_away_who_is_up(self):
        game = begin(1)
        for fan in game.fans[1:]:
            game.lifts(fan, 2)
        wait(game, 20)
        self.assertEqual(55, game.score)

    def test_the_superfan_throws_it_up_through_everybody_behind_him(self):
        game = begin(1)
        self.to(game, 79)
        self.assertTrue(until(game, lambda: game.super and game.super.x > 150, 6))
        game.thor.x, game.full = game.super.x, ["B!"]
        behind = [f for f in game.fans if abs(f.home - game.super.x) < 20]
        self.on_the_beat(game)
        game.thor.x, game.full, game.cough = game.super.x, ["B!"], 0
        before = game.score
        press(game, "space")
        wait(game, 0.8)
        self.assertGreaterEqual(game.score, before + 2, len(behind))

    def test_five_on_the_beat_start_the_wave(self):
        game = begin(1)
        until(game, lambda: game.song)
        before = sum(f.mood for f in game.fans)
        game.run(game.wave())
        wait(game, 1.2)
        self.assertGreaterEqual(sum(f.mood for f in game.fans), before + 5)

    def test_build_the_hill_is_on_three_boxes_next_to_each_other(self):
        for seed in range(12):
            game = begin(1)
            random.seed(seed)
            self.to(game, 153)
            three = []
            while len(three) < 6 and game.beat < 164:
                for word in game.words:
                    if word not in three:
                        three.append(word)
                wait(game, 0.05)
            for a, b, c in (three[:3], three[3:6]):
                self.assertEqual(b.box - a.box, c.box - b.box)
                self.assertEqual(1, abs(b.box - a.box))

    def test_in_the_dark_no_word_flies_over_another_one(self):
        # there the words are all he can go by
        for seed in range(6):
            game = begin(1)
            random.seed(seed)
            self.to(game, 154)
            while game.beat < 186:
                rooms = [w.room(game.beat) for w in game.words if game.beat < w.beat]
                for n, (a, b, c, d) in enumerate(rooms):
                    for e, f, g, h in rooms[n + 1:]:
                        both = max(0, min(c, g) - max(a, e)) * max(0, min(d, h) - max(b, f))
                        self.assertLess(both, 0.3 * min((c - a) * (d - b), (g - e) * (h - f)), (seed, game.beat))
                wait(game, 0.1)

    def test_when_the_lights_go_out_only_the_front_row_stays_up_and_a_shout_gets_a_whole_block_up(self):
        game = begin(1)
        self.to(game, 146)
        for fan in game.fans:
            fan.mood = 0 if fan is game.sleeper else 2
        self.assertTrue(until(game, lambda: game.thor.shines, 20))
        self.assertEqual({3}, {fan.row for fan in game.fans if fan.mood == 2})
        self.on_the_beat(game)
        game.full, had = ["HILL!"], game.score
        press(game, "space")
        wait(game, 0.7)
        self.assertGreaterEqual(game.score, had + 3)

    def test_one_sleeps_through_all_of_it_until_the_end(self):
        game = begin(1)
        self.to(game, 181.9)
        self.assertTrue(until(game, lambda: game.thor.shines, 20))
        for fan in game.fans:
            game.lifts(fan, 2)
        self.assertEqual(55, game.score)
        self.assertTrue(until(game, lambda: game.over, 20))
        self.assertEqual(56, game.score)
        self.assertEqual(3, game.stars)

    def test_everybody_holds_a_card_of_their_own(self):
        game = begin(1)
        self.assertEqual(list(range(56)), sorted(f.card for f in game.fans))

    def test_who_never_presses_sees_all_of_it_and_gets_nothing(self):
        game = begin(1)
        self.assertTrue(until(game, lambda: game.over, 130))
        self.assertEqual(0, game.stars)


class UpTheHill(unittest.TestCase):
    """Five they go down, six they throw him, seven he does his trick at the very top, eight somebody has him."""

    def setUp(self):
        self.game = begin(2)

    def throw(self, seconds=0.7):
        """They go down for that long, and then they throw him."""
        game = self.game
        self.assertTrue(until(game, lambda: game.state == "hands" and game.idle > 0.15 and not game.quick()))
        wait(game, seconds, h=("space",), e=[])
        wait(game, 2 / 60)

    def top(self):
        """Waits until he's at the very top and presses it there."""
        game = self.game
        self.assertTrue(until(game, lambda: game.still > 0 or game.v < 40, 3))
        press(game, "space")

    def climbs(self, docks):
        for _ in range(docks):
            self.throw()
            self.top()
            until(self.game, lambda: self.game.state == "hands", 4)

    def test_nothing_happens_before_he_does_something(self):
        wait(self.game, 4)
        self.assertEqual((self.game.state, self.game.throws, self.game.t), ("hands", 0, 0))

    def test_the_first_two_times_the_world_waits_for_him_at_the_top(self):
        self.throw(0.2)
        self.assertTrue(until(self.game, lambda: self.game.still > 0, 3))
        high = self.game.h
        wait(self.game, 0.5)
        self.assertEqual(self.game.h, high)
        press(self.game, "space")
        self.assertTrue(self.game.clean)
        until(self.game, lambda: self.game.state == "hands", 4)
        self.assertEqual((self.game.hits, self.game.on.n), (1, 1))

    def test_a_hit_is_only_at_the_very_top(self):
        self.climbs(2)
        self.throw()
        press(self.game, "space")
        self.assertTrue(self.game.tricked)
        self.assertFalse(self.game.clean)
        self.top()
        self.assertFalse(self.game.clean)
        until(self.game, lambda: self.game.state == "hands", 4)
        self.assertEqual((self.game.hits, self.game.on.n), (2, 3))

    def test_who_doesnt_wait_until_theyre_down_doesnt_get_up_there(self):
        self.climbs(2)
        self.throw(0.05)
        until(self.game, lambda: self.game.state == "hands", 4)
        self.assertEqual((self.game.on.n, self.game.hits), (2, 2))

    def test_whoever_never_steers_gets_told_and_then_the_wind_helps(self):
        game, said = self.game, []
        game.call = lambda text=None, *more: said.append(text)
        for _ in range(12):
            if game.beside:
                break
            self.climbs(1)
        self.assertEqual("Steer to the next dock", said[-1])
        here, tries = game.on, 0
        while game.on is here and tries < 9:
            tries += 1
            self.throw()
            until(game, lambda: game.state == "hands", 4)
        self.assertTrue(3 < tries < 9, tries)

    def test_it_only_counts_when_somebody_catches_him(self):
        game = self.game
        self.climbs(2)
        self.throw()
        self.top()
        game.next.x = game.x + 200
        until(game, lambda: game.state == "hands", 4)
        self.assertEqual((game.on.n, game.hits, game.row), (2, 2, 0))

    def test_nobody_is_on_a_dock_twice_and_every_dock_stands_on_something(self):
        game = self.game
        for _ in range(8):
            for dock in game.docks:
                self.assertEqual(len({mate.look for mate in dock.team}), 4)
                if dock.kind != "ledge":
                    foot = dock.foot or dock.tower
                    self.assertGreater(foot.y - foot.z, 300)
            self.climbs(1)

    def test_who_does_nothing_sees_the_sun_and_the_little_ones_too(self):
        game = self.game
        seen = set()

        def over():
            seen.add("goats" if game.on.goats else game.on.part)
            return game.over
        self.assertTrue(until(game, over, 150))
        self.assertTrue({"night", "last", "kids"} <= seen, seen)
        self.assertEqual((game.hits, game.stars), (0, 0))

    def test_somebody_good_sees_all_of_it(self):
        from tools import lazy, people
        import runpy
        plays = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "plays", "cheer.py"))["plays"]
        seen, was = [], type(self.game).caught

        def caught(game, dock):
            seen.append("goats" if dock.goats else dock.part)
            was(game, dock)
        type(self.game).caught = caught
        try:
            random.seed(3)
            lazy.play(self.game, people.Good(0, plays), 160)
        finally:
            type(self.game).caught = was
        self.assertTrue(self.game.over)
        order = [p for k, p in enumerate(seen) if p not in seen[:k]]
        self.assertEqual(order, ["night", "gorge", "signs", "crack", "clouds", "goats", "wind", "gold", "last"])
        self.assertGreaterEqual(self.game.hits, 25)


class OneDotIsMissing(unittest.TestCase):
    """Year 3, the whole team is a picture on TV, and he's the dot that's missing."""

    def setUp(self):
        self.game = begin(3)

    def plays(self, what, most=130, jumps=True):
        """He points at the hole all the time, and jumps when there's a puddle."""
        game = self.game
        for step in range(most * 60):
            if what():
                return True
            at, keys = (game.hole[0], game.hole[1] - 65, False), []
            if game.part == "runs":
                at = (game.px + 60, game.hook[1] if hasattr(game, "hook") else game.py - 65, False)
                if jumps and any(not p.done and 0.375 < (p.x - game.px + 18) / 330 < 0.42 for p in game.puddles):
                    keys = [["press", "space"]]
            if (game.part == "end" or game.part == "runs" and game.last_call) and step % 30 == 0:
                keys = [["press", "space"]]
            minigame._step(game, {"h": (), "m": (0, 0), "p": at, "e": keys, "n": 1})
        return False

    def test_nobody_can_tell_what_it_is_without_him(self):
        wait(self.game, 40)
        self.assertEqual(self.game.part, "team")
        self.assertEqual(self.game.filled, 0)
        self.assertIn("heart", self.game.gone_by)

    def test_the_first_line_is_only_for_trying_it(self):
        self.assertTrue(self.plays(lambda: self.game.part == "team", 20))
        self.assertEqual(self.game.filled, 0)

    def test_a_picture_only_counts_once(self):
        self.assertTrue(self.plays(lambda: self.game.filled == 1, 30))
        name = self.game.row[0]
        self.assertTrue(self.plays(lambda: self.game.row[0] != name, 20))
        self.assertEqual(self.game.filled, 1)

    def test_running_through_the_hole_isnt_enough(self):
        self.plays(lambda: self.game.part == "team", 20)
        self.plays(lambda: self.game.fits, 20)
        self.assertEqual(self.game.filled, 0)
        name = self.game.row[0]
        while self.game.row[0] == name:
            wait(self.game, 0.1, h=("left", "up"), m=(-1, -1))
        self.assertEqual(self.game.filled, 0)

    def test_it_never_says_more_pictures_than_there_are(self):
        said = []
        was = self.game.call
        self.game.call = lambda *what, **more: (said.append(" ".join(str(w) for w in what)), was(*what, **more))
        self.assertTrue(self.plays(lambda: self.game.over, 150))
        self.assertEqual(self.game.filled, 16)
        for line in said:
            if " of " in line:
                self.assertIn("of 16 pictures", line)

    def test_who_never_jumps_gets_everybody_wet(self):
        self.assertTrue(self.plays(lambda: self.game.part == "runs", 110))
        had = self.game.filled
        self.assertTrue(self.plays(lambda: self.game.part == "end", 40, jumps=False))
        self.assertEqual(self.game.filled, had)

    def test_the_people_stay_behind_the_barrier_while_the_street_goes_by(self):
        game = self.game
        self.assertTrue(self.plays(lambda: game.part == "runs" and game.pace > 200, 110))
        crowd = game.fans + game.fences
        self.assertEqual(len(crowd), 8)
        seen = lambda: {k: one.x - game.ground[0].x for k, one in enumerate(crowd) if -150 < one.x < 790}
        was, both = seen(), 0
        self.assertTrue(self.plays(lambda: game.part == "end" and game.rest < 1, 60))
        for k, far in seen().items():
            if k in was:
                both += 1
                moved = (far - was[k]) % 1376
                self.assertLess(min(moved, 1376 - moved), 0.01)
        self.assertGreater(both, 1)
        # the trees are in the barrier, so they're in front of the people, and the balloon is in front of all of it
        self.assertGreater(game.fences[0].y, max(one.y for one in game.fans))
        self.assertEqual({one.layer for one in crowd}, {"floor"})
        self.assertNotEqual(game.big.layer, "floor")

    def test_grandma_cheers_when_the_phone_has_asked_her(self):
        game, seen = self.game, []
        self.assertTrue(self.plays(lambda: game.part == "home", 150))
        self.plays(lambda: seen.append((game.granny.picture, game.tv.picture)) or game.over, 20)
        self.assertTrue(game.over)
        self.assertEqual([k for k in range(7) if "parade_granny%d" % k in [her for her, _ in seen]], list(range(7)))
        first = [her for her, _ in seen].index("parade_granny3")
        self.assertTrue(all(her in ("parade_granny0", "parade_granny1", "parade_granny2") for her, _ in seen[:first]))
        self.assertEqual({tv for _, tv in seen[-30:]}, {"parade_tv%d" % k for k in range(8, 12)})
        # and she goes on while the card is on its way
        still = set()
        for _ in range(60):
            wait(game, 1 / 60)
            still.add(game.granny.picture)
        self.assertGreater(len(still), 2)

    def test_somebody_good_sees_all_of_it_and_somebody_lazy_gets_nothing(self):
        import runpy
        from tools import lazy, people
        plays = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "plays", "cheer.py"))["plays"]
        for who, stars in ((people.PEOPLE["good"](0, plays), 3), (lazy.PLAYERS["space"](0), 0)):
            random.seed(3)
            pump.load("cheer")
            game = __import__("island").day(3)
            seen = []
            was = game.places
            game.places = lambda: (seen.append(game.part) if game.part not in seen[-1:] else None, was())
            points, got = lazy.play(game, who, 170)
            self.assertTrue(game.over)
            self.assertEqual(seen, ["line", "team", "runs", "end"])
            self.assertEqual(game.part, "home")
            self.assertEqual(got, stars)


class OnYourPaws(unittest.TestCase):
    """Year 4: she tips and he pushes, she hops and he pushes, and on EIGHT he lets go."""

    def setUp(self):
        self.game = begin(4)

    def starts(self):
        wait(self.game, 0.5, h=("space",))
        self.assertTrue(until(self.game, lambda: self.game.part == "stand", 5))

    def played(self, who, seen, seed=3):
        from tools import lazy, people
        import runpy
        plays = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "plays", "cheer.py"))["plays"]
        random.seed(seed)
        pump.load("cheer")
        self.game = __import__("island").day(4)                      # play() starts it
        was = self.game.says_top
        self.game.says_top = lambda text: (seen.append(text), was(text))
        lazy.play(self.game, getattr(people, who)(0, plays), 160)
        self.assertTrue(self.game.over)
        return self.game

    def test_its_dark_until_he_lets_go(self):
        wait(self.game, 9)
        self.assertEqual((self.game.part, self.game.falls), ("dark", 0))
        self.assertGreater(self.game.darkness, 0.9)
        self.starts()
        self.assertEqual(self.game.darkness, 0)

    def test_the_first_two_times_she_waits_for_the_right_paw(self):
        self.starts()
        for side, key, other in ((-1, "left", "right"), (1, "right", "left")):
            self.assertTrue(until(self.game, lambda: self.game.lesson == side, 5))
            wait(self.game, 1.2, h=(other,))
            self.assertEqual(self.game.lesson, side)
            self.assertGreater(self.game.tilt * side, 8)
            wait(self.game, 0.2, h=(key,))
            self.assertEqual(self.game.lesson, 0)

    def test_the_paw_on_the_side_she_tips_to_brings_her_back(self):
        self.starts()
        self.game.lesson, self.game.rock = 0, 0
        for side, key in ((1, "right"), (-1, "left")):
            self.game.tilt, self.game.turning, self.game.gust = 12 * side, 0, 0
            wait(self.game, 0.5, h=(key,))
            self.assertLess(self.game.tilt * side, 8)

    def test_somebody_always_has_her(self):
        self.starts()
        self.game.lesson, self.game.tilt = 0, 28
        wait(self.game, 0.5)
        self.assertTrue(self.game.falling)
        self.assertTrue(until(self.game, lambda: not self.game.falling, 3))
        self.assertEqual((self.game.falls, self.game.high, self.game.pose), (1, 0, "hips"))

    def throws(self, early):
        """Holds both paws down and lets go that many seconds before EIGHT."""
        game = self.game
        self.starts()
        script = game.run(game.dips(1))
        self.assertTrue(until(game, lambda: game.part == "dip", 5))
        until(game, lambda: game.beat >= game.eight - early * 132 / 60, 5, h=("space",))
        wait(game, 1)
        game.cancel(script)
        return game.log[-1]

    def test_he_lets_go_on_eight(self):
        self.assertEqual(self.throws(0), 1)
        self.setUp()
        self.assertEqual(self.throws(0.14), 0.75)
        self.setUp()
        self.assertEqual(self.throws(0.5), 0)

    def test_only_a_push_at_the_right_moment_counts(self):
        game = self.game
        self.starts()
        game.time, game.beat = 50, 100
        game.pressed = {-1: (50, 40), 1: (40, 30)}
        self.assertTrue(game.on_time(-1, 100, 0.15))
        self.assertFalse(game.on_time(1, 100, 0.15))
        self.assertFalse(game.on_time(-1, 101, 0.15))
        game.pressed = {-1: (50, 49.8), 1: (40, 30)}                # he only mashes
        self.assertFalse(game.on_time(-1, 100, 0.15))
        game.pressed = {-1: (50, 40), 1: (50, 40)}                  # both at once
        self.assertFalse(game.on_time(-1, 100, 0.15))

    def test_somebody_good_sees_all_of_it_and_nothing_stays_behind(self):
        parts = []
        game = self.played("Good", parts)
        for text in ("One paw", "Push the paw", "Catch her", "Hold her still", "One throw left", "Keep your paws in the light"):
            self.assertTrue(any(p.startswith(text) for p in parts), text)
        self.assertEqual((game.near, len(game.party), len(game.log)), ([], 8, 9))
        self.assertGreaterEqual(game.score, 65)
        self.assertLessEqual(game.score, 100)

    def in_the_hill(self):
        self.starts()
        self.game.lesson, self.game.look, self.game.looking = 0, 104, 104          # that's how the second throw leaves the view
        self.game.run(self.game.the_hill())
        self.assertTrue(until(self.game, lambda: self.game.near, 5))

    def test_every_shoe_in_the_hill_has_a_hand_and_no_judge_has_a_shoe(self):
        game = self.game
        self.in_the_hill()
        seen = 0
        for i in range(60):
            wait(game, 0.5)
            for one in game.near:
                under = one.under
                self.assertEqual(one.x, under.x)
                self.assertLessEqual(abs((one.y - one.z) - (under.y - under.z - 126)), 1.01)
                right = 20 * math.sin(math.radians(one.angle))
                self.assertLessEqual(abs(right - 2 * (int(under.picture[-1]) - 3)), 2.5)
                seen += 1
            for judge in game.judges:
                self.assertGreater(judge.y - judge.z - 60, 305)
        self.assertEqual(len(game.near), 6)
        self.assertGreater(seen, 200)

    def test_in_the_hill_she_drops_into_his_own_paws(self):
        game = self.game
        self.in_the_hill()
        wait(game, 1)
        self.assertTrue(until(game, lambda: game.part == "stand" and not game.falling, 6))
        falls, game.tilt, game.lesson = game.falls, 28, 0
        self.assertTrue(until(game, lambda: game.pose == "caught", 2))
        self.assertEqual((game.foot, game.falls), (0, falls + 1))
        self.assertEqual([game.catchers[s].alpha for s in (-1, 1)], [0, 0])
        self.assertTrue(until(game, lambda: not game.falling, 3))

    def test_the_light_is_where_his_paws_have_to_be(self):
        game = self.game
        self.starts()
        game.lesson = 0
        game.run(game.last_throw())
        self.assertTrue(until(game, lambda: game.part == "under", 20))
        beam, seen = game.beams[0], set()
        while game.part == "under" and game.beat < game.land - 0.5:
            wait(game, 0.1)
            top = beam.y - beam.z
            self.assertLess(abs(beam.x - math.tan(math.radians(beam.angle)) * (214 - top) - game.light_x), 4)
            seen.add(round(game.light_x / 20))
        self.assertGreater(len(seen), 3)

    def test_whoever_catches_her_is_under_her(self):
        """Also when his paws are far to the side at the end."""
        game = self.game
        self.starts()
        for hands in (320, 262, 380):
            for tilt in (28, -28):
                self.assertTrue(until(game, lambda: game.part == "stand" and not game.falling, 6))
                game.lesson, game.hands, game.tilt = 0, hands, tilt
                self.assertTrue(until(game, lambda: game.pose == "caught", 2))
                wait(game, 0.2)
                friend = game.catchers[1 if tilt > 0 else -1]
                self.assertLess(abs(friend.x - game.girl.x), 5)
                self.assertLess(abs((friend.y - friend.z - 126) - (game.girl.y - game.girl.z)), 5)
                self.assertTrue(until(game, lambda: not game.falling, 3))

    def test_the_place_goes_with_the_stars(self):
        for score, place, lamps in ((95, "First place!", 5), (90, "First place!", 5), (89, "Second place!", 4), (70, "Second place!", 4), (50, "Fourth place", 3), (10, "Sixth place", 2)):
            self.setUp()
            game = self.game
            game.got, game.part = score, "caught"
            game.score = score
            game.run(game.the_end())
            self.assertTrue(until(game, lambda: game.over, 20))
            self.assertEqual((game._end["title"], sum(lamp.alpha for lamp in game.lamps)), (place, lamps))

if __name__ == "__main__":
    unittest.main()
