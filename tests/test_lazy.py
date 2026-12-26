"""Nobody gets a star without looking, and everybody who tries can win.

    python tools/lazy.py spanish    what they get in the games of one island

The four lazy players are in tools/lazy.py. The three who try are in tools/people.py, and tests/plays/ has a file
for each island that says how somebody plays it.
"""
import itertools
import os
import random
import shutil
import tempfile
import unittest
from unittest import mock

from tests import pump
from tools import github, lazy, parts, people

# the games somebody can still win without looking, and who does it. When you've fixed one, take it out of here.
# Nothing ever gets added, because a new game that somebody wins like that isn't done yet
STILL_OPEN = {
    "ap-human-geo": {1: "same", 2: "space", 3: "space everything same", 4: "space everything same"},

    "atc": {1: "everything"},

    "band": {1: "space everything same", 2: "everything", 3: "space everything same", 4: "space everything same"},

    "robotics": {1: "space everything", 2: "space everything", 3: "space everything", 4: "space everything"},
}

# where somebody who tries gets too few stars: the slow one a star, the normal one two and the good one three. It only gets shorter too
STILL_HARD = {}

# the islands without a file in tests/plays/. A new island always has one
NOT_PLAYED = """

ap-human-geo

atc

band

robotics

""".split()

# a game where every press is a point, one that crashes when somebody presses up, and one where a wrong key costs a heart
EASY = """from grape import island
from minigame import Actor, Game


class Easy(Game):
    clock = 20
    goals = (100, 200, 300)

    def press(self, key):
        self.score += 10


island(host="host", game=Easy, hello=["Hi."])
"""
CRASHES = EASY.replace("self.score += 10", 'if key == "up":\n            self.score = self.points')
FAIR = """import random

from grape import island
from minigame import Game, Words


class Fair(Game):
    clock = 30
    goals = (50, 100, 150)
    lives = 3

    def start(self):
        self.key = Words("left", 320, 100)

    def press(self, key):
        if key == self.key.text:
            self.good(self.key, 10)
            self.key.text = random.choice(["left", "right", "up", "down"])
        else:
            self.lives -= 1


island(host="host", game=Fair, hello=["Hi."])
"""


class EveryGame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folders = parts.mine(lazy.islands())
        cls.names = {os.path.basename(folder) for folder in folders}
        cls.rows = lazy.everybody(folders)

    def known(self, a_list, island):
        return {(year, who) for year, players in a_list.get(island, {}).items() for who in players.split()}

    def each(self, *lists):
        # on GitHub this is only a part of the islands, and the lists have all of them
        for island in sorted(self.names.intersection({row["island"] for row in self.rows}.union(*lists))):
            with self.subTest(island=island):
                yield island, [row for row in self.rows if row["island"] == island]

    def test_no_stars_for_somebody_who_never_looks(self):
        for island, rows in self.each():
            new = [row for row in rows if row["player"] in lazy.PLAYERS and
                   (row["crash"] or lazy.stars(row) and (row["year"], row["player"]) not in self.known(STILL_OPEN, island))]
            self.assertEqual([one["say"] for one in lazy.said(new)], [], "python tools/lazy.py %s --rounds shows how they did it" % island)

    def test_everybody_who_tries_can_win(self):
        for island, rows in self.each():
            new = [row for row in rows if row["player"] in people.PEOPLE and
                   (row["crash"] or lazy.too_hard(row) and (row["year"], row["player"]) not in self.known(STILL_HARD, island))]
            self.assertEqual([one["say"] for one in lazy.said(new)], [], "python tools/lazy.py %s --rounds shows every round" % island)

    def test_the_lists_only_get_shorter(self):
        for island, rows in self.each(STILL_OPEN, STILL_HARD):
            won = {(row["year"], row["player"]) for row in rows if row["player"] in lazy.PLAYERS and lazy.stars(row)}
            hard = {(row["year"], row["player"]) for row in rows if lazy.too_hard(row)}
            fixed = ["year %d: %s" % one for one in sorted(self.known(STILL_OPEN, island) - won) + sorted(self.known(STILL_HARD, island) - hard)]
            self.assertEqual(fixed, [], "That's fixed, so take it out of the list at the top of tests/test_lazy.py")

    def test_somebody_can_play_every_island(self):
        folders = [folder for folder in lazy.islands(["islands"]) if any(row["island"] == os.path.basename(folder) for row in self.rows)]
        without = [os.path.basename(folder) for folder in folders if not lazy.knows_how(folder)]
        self.assertEqual(sorted(without), sorted(self.names.intersection(NOT_PLAYED)), "tools/people.py says what goes into tests/plays/")


class WithAnIsland(unittest.TestCase):
    def made(self, code, plays=None):
        """An island of its own with this game in it, and how somebody plays it."""
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        folder = os.path.join(root, "practice", "maya")
        os.makedirs(folder)
        files = {"practice/maya/island.py": code, "practice/maya/island.json": '{"name": "Maya", "about": "A test."}'}
        if plays:
            files["maya.py"] = plays
            patch = mock.patch.object(lazy, "PLAYS", root)
            patch.start()
            self.addCleanup(patch.stop)
        for name, text in files.items():
            with open(os.path.join(root, *name.split("/")), "w", encoding="utf-8") as f:
                f.write(text)
        self.addCleanup(pump.load, "skeleton")
        return folder


class TheLazyPlayers(WithAnIsland):
    """They find every game, and what they say helps."""

    def test_every_year_of_every_island_gets_played(self):
        for island in ("spanish", "band", "track-field"):
            found = lazy.games(os.path.join(pump.ISLANDS, island))
            self.assertEqual([level for year, key, module, name, level, settings in found], [1, 2, 3, 4], island)
        self.assertEqual(len({name for year, key, module, name, level, settings in lazy.games(os.path.join(pump.ISLANDS, "band"))}), 4)

    def test_a_game_where_every_press_is_a_point(self):
        rows = lazy.look(self.made(EASY), 1)
        said = [one["say"] for one in lazy.said(rows)]
        self.assertEqual(said[0], "Somebody who only goes left and right and presses space gets three stars in year 1. "
                                  "Make a wrong try cost something, like points or a heart.")
        self.assertEqual([lazy.stars(row) for row in rows if row["player"] == "nothing"], [0])
        self.assertTrue(lazy.said(rows)[0]["link"].endswith("practice/maya/island.py:5"))

    def test_a_game_where_a_wrong_key_costs_a_heart(self):
        rows = lazy.look(self.made(FAIR), 1)
        self.assertEqual(lazy.said(rows), [])

    def test_everybody_gets_a_round_before_the_time_is_over(self):
        with mock.patch.object(lazy.time, "monotonic", side_effect=itertools.count()):
            rows = lazy.look(self.made(FAIR), 1, within=5.5)
        self.assertEqual({row["player"]: (len(row["rounds"]), row["left"]) for row in rows},
                         {"space": (2, 6), "everything": (1, 3), "same": (1, 8), "nothing": (1, 0)})

    def test_a_game_that_crashes_when_somebody_presses_everything(self):
        said = [one["say"] for one in lazy.said(lazy.look(self.made(CRASHES), 1))]
        self.assertIn("points", said[0])

    def test_hand_in_says_it(self):
        heard = []
        with mock.patch.object(github, "say", heard.append):
            self.assertEqual(github.without_looking(self.made(FAIR)), [])
        self.assertEqual((len(heard), sorted(line.split(" is over")[0] for line in heard), [line.split(", ")[1:] for line in heard]),
                         (4, ["  year 1", "  year 2", "  year 3", "  year 4"], [["3 to go"], ["2 to go"], ["1 to go"], []]))
        # a computer with no time for it says so, because nobody knows then if the game is good
        del heard[:]
        with mock.patch.object(github, "say", heard.append):
            self.assertEqual(github.without_looking(self.made(FAIR + "\n"), within=0), [])
        self.assertEqual(heard[-1], "  Your computer is busy right now, so nobody got through a round. GitHub plays all of them when you hand it in.")
        said = github.without_looking(self.made(EASY))
        self.assertEqual(said[0]["say"], "Somebody who only goes left and right and presses space gets three stars every year. "
                                         "Make a wrong try cost something, like points or a heart.")


# something lights up at any time, a note comes to a line every second and a half, and it writes down when he presses
BEATS = """import random

from grape import island
from minigame import Game, Words


class Beats(Game):
    clock = 60
    goals = (5, 25, 38)
    controls = [("space", "press"), ("left", "press")]
    seen = []
    timed = []

    def start(self):
        self.beat = 3
        self.lamp = None
        self.lit = 1.5

    def update(self, dt):
        if not self.lamp and self.time > self.lit:
            self.lamp = Words("on", 100, 100)
        if self.time > self.beat + 0.4:
            self.beat += 1.5

    def press(self, key):
        if self.lamp and key == "left":
            self.seen.append(self.time - self.lit)
            self.lamp.remove()
            self.lamp = None
            self.lit = self.time + random.uniform(0.5, 2)
        if key == "space":
            self.timed.append(self.time - self.beat)
            if abs(self.time - self.beat) < 0.25:
                self.beat += 1.5
                self.score += 1


island(host="host", game=Beats, hello=["Hi."])
"""
PLAYS_BEATS = """def plays(me, game):
    if game.lamp:
        me.press("left", game.lit)
    me.press("space", game.beat, into=game.beat - game.time)
"""


class TheThreeWhoTry(WithAnIsland):
    """They're as fast and as exact as a person, and never faster."""

    def play(self, who, rounds=6):
        folder = self.made(BEATS, PLAYS_BEATS)
        seen, timed, stars = [], [], []
        for n in range(rounds):
            pump.load("maya", os.path.dirname(folder))
            import island
            random.seed(n)
            game = island.Beats(1)
            scope = {}
            exec(PLAYS_BEATS, scope)
            stars.append(lazy.play(game, people.PEOPLE[who](n, scope["plays"]))[1])
            seen += island.Beats.seen
            timed += island.Beats.timed
        return sorted(seen), sorted(timed), stars

    def test_how_fast_and_how_exact_they_are(self):
        for who, (sees, off, wrong, *more) in people.KINDS.items():
            with self.subTest(who=who):
                seen, timed, stars = self.play(who)
                # a wrong press can be this key too, and that's early
                early = [t for t in seen if t < sees - off - 0.04]
                self.assertLess(len(early) / len(seen), 1 / wrong)
                self.assertAlmostEqual(seen[len(seen) // 2], sees, delta=0.15)
                exact = [t for t in timed if abs(t - people.LATE) <= off + 0.04]
                self.assertGreater(len(exact) / len(timed), 1 - 2 / wrong)
                self.assertGreater(max(exact) - min(exact), off)

    def test_a_normal_one_is_better_than_a_slow_one(self):
        got = [sum(self.play(who)[2]) for who in ("slow", "normal", "good")]
        self.assertEqual(got, sorted(got))
        self.assertLess(got[0], got[2])

    def test_it_says_when_a_game_is_too_hard(self):
        with mock.patch.object(lazy, "PLAYERS", {}):
            rows = lazy.look(self.made(BEATS.replace("(5, 25, 38)", "(5, 60, 70)"), PLAYS_BEATS), 1)
        said = [one["say"] for one in lazy.said(rows)]
        self.assertEqual(said[0], "In year 1 the normal one gets two stars in 0 of 10 rounds, and it should be 8. "
                                  "Let the game get easier for somebody who's losing, or make the stars easier to get.")


if __name__ == "__main__":
    unittest.main()
