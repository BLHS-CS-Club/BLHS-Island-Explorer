"""Plays the small games in examples/ from 08 on, once with somebody who tries and once with somebody who doesn't."""
import ast
import json
import os
import random
import struct
import textwrap
import unittest

from tests import pump
from tools import errors

GAMES = [name for name in sorted(os.listdir(pump.EXAMPLES)) if name[:2].isdigit() and int(name[:2]) >= 8]


def the_game(example, level=1):
    """The game the host starts in that school year."""
    pump.load(example)
    rank = dict(pump.FRESH_RUN["rank"], taken=level - 1)
    seen = pump.run("talk:host", pump.answering(year=level, rank=rank))
    return type(pump.only(seen, "minigame")[0]["game"])(level)


def toward(thor, x):
    return 0 if abs(x - thor.x) < 12 else 1 if x > thor.x else -1


def catches_the_bug(game):
    if int(game.time * 60) % 48 == 0:
        return [pump.tap(game.bug)]


def catches_apples(game):
    game.arrows = (toward(game.thor, game.apple.x), 0)


def jumps_in_time(game):
    if 0 < game.barrel.x - game.thor.x < game.speed * 20:
        return [pump.press("space")]


def waits(game):
    return any(isinstance(s[1], pump.minigame._Clicked) for s in game._scripts)


def hears(game):
    """The things that made their noise on their own since the last click, in order."""
    heard, sound = [], game.sound

    def listen(name, at=None):
        if at and not waits(game):
            heard.append(at)
        sound(name, at)
    game.sound = listen
    return heard


def clicks_what_rang(game):
    if not hasattr(game, "heard"):
        game.heard = hears(game)
    if waits(game) and game.heard:
        return [pump.tap(game.heard.pop(0))]


def sorts_the_pom_poms(game):
    thor, mine = game.thor, game.thor.carrying
    if game.at and (not mine or game.at.color == mine[0].color) and (game.at.picture.startswith("pom") or mine):
        return [pump.press("space")]
    poms = [a for a in game._spots if a.picture.startswith("pom")]
    to = min(poms, key=lambda a: abs(a.x - thor.x) + abs(a.y - thor.y)) if not mine else next(
        a for a in game._spots if a.picture == "flag-" + mine[0].color)
    down = to.y + 16 - thor.y
    game.arrows = (toward(thor, to.x), 0 if abs(down) < 6 else 1 if down > 0 else -1)


def catches_for_years(game):
    apples = [t for t in game.things if t.picture == "apple"]
    game.arrows = (toward(game.thor, min(apples, key=lambda t: t.z).x), 0)


def calls_the_dog(game):
    # around the cat when it's in the way
    under = game.cat.y < 268 and abs(game.cat.x - game.dog.x) < 70
    calls_the_dog.mouse = (game.ball.x, 299 if under and abs(game.ball.x - game.dog.x) > 40 else game.ball.y, False)


def clicks_the_bugs(game):
    if int(game.time * 60) % 30 == 0 and game.bugs:
        return [pump.tap(min(game.bugs, key=lambda bug: abs(bug.x - game.pizza.x)))]


def looks_for_batteries(game):
    # a hand is slower than the flashlight, so it goes there step by step
    at, to = game.flashlight, game.battery
    far = max(1, pump.minigame.distance(at, to))
    looks_for_batteries.mouse = (at.x + (to.x - at.x) * min(1, 5 / far), at.y + (to.y - at.y) * min(1, 5 / far), False)


def throws_when_it_comes_down(game):
    # the ball needs a second to get there
    if 1 < game.time % 3 < 1.1:
        return [pump.press("space")]


PLAYS = {"08-click": catches_the_bug, "09-falling": catches_apples, "10-jump": jumps_in_time,
         "11-order": clicks_what_rang, "12-carry": sorts_the_pom_poms, "13-four-years": catches_for_years,
         "14-follow": calls_the_dog, "15-more-and-more": clicks_the_bugs, "16-flashlight": looks_for_batteries,
         "17-moves": throws_when_it_comes_down}


class TheSmallGames(unittest.TestCase):
    def setUp(self):
        random.seed(7)

    def tearDown(self):
        pump.load("skeleton")

    def test_somebody_plays_every_one_of_them_here(self):
        self.assertEqual(GAMES, sorted(PLAYS))

    def test_somebody_who_tries_gets_stars(self):
        for name in GAMES:
            with self.subTest(example=name):
                game = pump.play(the_game(name), PLAYS[name])
                self.assertGreaterEqual(game.stars, 2, game.score)

    def test_somebody_who_does_nothing_gets_none(self):
        for name in GAMES:
            if name == "11-order":
                continue
            with self.subTest(example=name):
                game = the_game(name)
                # he stands where nothing falls
                pump.play(game, lambda g: setattr(g, "arrows", (-1, 0)) if g.me else None)
                self.assertEqual(game.stars, 0, game.score)

    def test_one_wrong_click_ends_it(self):
        game = the_game("11-order")
        heard = hears(game)
        game = pump.play(game, lambda g: [pump.tap(next(b for b in g._all if b.clicks and b is not heard[0]))] if waits(g) else None)
        self.assertEqual((game.stars, game.score, game._end["title"]), (0, 0, "That was the wrong one"))

    def test_the_wrong_flag_is_no_point(self):
        game = pump.begin(the_game("12-carry"))
        blue = next(a for a in game._spots if a.picture == "pom-blue")
        game.pick_up(blue)
        self.assertNotIn(blue, game._spots)
        game.put_down(next(a for a in game._spots if a.picture == "flag-red"))
        self.assertEqual((game.score, len([a for a in game._spots if a.picture == "pom-blue"])), (0, 2))

    def test_the_dog_goes_where_the_mouse_is(self):
        game = pump.begin(the_game("14-follow"))
        for at in ((600, 280), (60, 290)):
            for _ in range(200):
                pump.minigame._step(game, {"h": (), "m": (0, 0), "p": at + (False,), "e": [], "n": 1})
            self.assertEqual((game.dog.x, game.dog.y), at)

    def test_new_bugs_come_from_both_sides_and_get_faster(self):
        game = pump.begin(the_game("15-more-and-more"))
        steps, sides = [], set()
        for n in range(20 * 60):
            pump.minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1})
            sides |= {bug.x < 210 for bug in game.bugs}
            steps.append(game.step)
        self.assertEqual((sides, steps[0], steps[-1]), ({True, False}, 1, 2))
        self.assertLess(game.pizza.scale, 1)

    def test_throwing_all_the_time_is_not_enough(self):
        game = pump.play(the_game("17-moves"), lambda g: [pump.press("space")])
        self.assertLess(game.stars, 2, game.score)

    def test_it_is_dark_until_the_power_is_back(self):
        game = pump.begin(the_game("16-flashlight"))
        news = pump.minigame._step(game, {"h": (), "m": (0, 0), "p": (90, 200, False), "e": [], "n": 1})
        self.assertEqual((game.flashlight.x, game.flashlight.y, game.darkness), (90, 200, 0.95))
        self.assertNotIn("dark", news)
        game.time_up()
        self.assertEqual(pump.minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1})["dark"], 0)

    def test_every_school_year_has_one_more_rule(self):
        seen = []
        for level in (1, 2, 3, 4):
            game = pump.begin(the_game("13-four-years", level))
            x = game.things[0].x
            pump.minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1})
            seen.append((game.scene, [t.picture for t in game.things], game.things[0].x > x))
        self.assertEqual(seen, [("market", ["apple"], False), ("market-2", ["apple", "apple"], False),
                                ("market-3", ["apple", "apple", "chili"], False), ("market-4", ["apple", "apple", "chili"], True)])

    def test_the_host_says_something_else_every_year(self):
        said = []
        for level in (1, 2, 3, 4):
            pump.load("13-four-years")
            rank = dict(pump.FRESH_RUN["rank"], taken=level - 1)
            said.append(pump.only(pump.run("talk:host", pump.answering(year=level, rank=rank)), "say")[0]["text"])
        self.assertEqual(len(set(said)), 4)

    def test_none_of_them_is_long(self):
        for name in GAMES:
            with self.subTest(example=name), open(os.path.join(pump.EXAMPLES, name, "island.py"), encoding="utf-8") as f:
                lines = [line for line in f.read().split("\n")[1:] if line.strip() and not line.strip().startswith("#")]
                self.assertLessEqual(len(lines), 37)
                self.assertGreaterEqual(len(lines), 15)

    def test_the_one_at_the_top_of_minigame_is_the_first_of_them(self):
        def code(text):
            return [line for line in text.split("\n") if line.strip() and not line.strip().startswith("#")]
        with open(os.path.join(pump.REPO, "minigame.py"), encoding="utf-8") as f:
            top = ast.get_docstring(ast.parse(f.read())).split("\n\n", 1)[1]
        with open(os.path.join(pump.EXAMPLES, "08-click", "island.py"), encoding="utf-8") as f:
            first = code(f.read().split("\n", 1)[1])
        self.assertEqual(code(textwrap.dedent(top[:top.index("That's a whole island")])), first)


class ThePlaces(unittest.TestCase):
    """The paintings of the finished islands, which any game can use by name."""

    def test_every_place_is_a_painting_on_one_of_the_islands(self):
        with open(os.path.join(pump.REPO, "pictures.json"), encoding="utf-8") as f:
            places = json.load(f)["places"]
        for name in places:
            with self.subTest(place=name):
                files = [os.path.join(pump.ISLANDS, i, "art", name + ".png") for i in os.listdir(pump.ISLANDS)]
                there = [f for f in files if os.path.isfile(f)]
                self.assertEqual(len(there), 1)
                if pump.locked(there[0]):
                    continue
                with open(there[0], "rb") as f:
                    wide, tall = struct.unpack(">II", f.read(24)[16:])
                self.assertEqual((wide, tall in (352, 384)), (688, True))

    def test_a_place_that_is_not_there_is_said_before_anybody_plays(self):
        folder = os.path.join(pump.EXAMPLES, "13-four-years")
        self.assertEqual(list(errors.lost_places(folder)), [])
        found = {}
        for word in ("markt", "beach", "stage-2", "stage-5"):
            tree = ast.parse('class A(Game):\n    scene = {1: "market", 2: "%s"}' % word)
            errors_trees, errors.trees = errors.trees, lambda f: {"island.py": tree}
            try:
                found[word] = [e["say"] for e in errors.lost_places(folder)]
            finally:
                errors.trees = errors_trees
        self.assertEqual(found["markt"], ["island.py line 2 plays in a place called markt, and there isn't one. Did you mean market? "
                                           "If it's a place of your own, call it stage and write what it looks like under GAME in paint.txt."])
        self.assertIn("It can be market, market-2,", found["beach"][0])
        # year 2 to 4 can have a place of their own, and it is a gray room until it is painted
        self.assertEqual(found["stage-2"], [])
        self.assertEqual(len(found["stage-5"]), 1)


if __name__ == "__main__":
    unittest.main()
