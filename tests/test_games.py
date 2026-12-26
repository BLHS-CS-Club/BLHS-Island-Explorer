"""Checks the small games in games/ that members copy from, and the page in the README about them.

That nobody gets a star without looking and everybody who tries can win is in test_lazy.py.
"""
import ast
import json
import os
import re
import struct
import unittest

import play
from tests import pump
from tools import button, errors, manifest

STEPS = os.path.join(pump.GAMES, "steps")
WHOLE = [name for name in sorted(os.listdir(pump.GAMES)) if name != "steps"]
SMALL = [name for name in WHOLE if name != "deep-net"]
README = os.path.join(pump.REPO, "README.md")


def read(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return f.read()


def code_lines(source):
    """How many lines of code there are, without empty ones, comments and what's in three quotes."""
    said = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)) and ast.get_docstring(node) is not None:
            said |= set(range(node.body[0].lineno, node.body[0].end_lineno + 1))
    return len([n for n, line in enumerate(source.split("\n"), 1)
                if line.strip() and not line.strip().startswith("#") and n not in said])


def the_page():
    """The part of the README from an idea to a game."""
    text = read(README)
    return text[text.index("## From an idea to a game"):text.index("## What's in an island's folder")]


def the_game(name, root):
    pump.load(name, root)
    seen = pump.run("talk:host", pump.answering(year=1))
    return type(pump.only(seen, "minigame")[0]["game"])(1)


class TheGamesToCopyFrom(unittest.TestCase):
    def tearDown(self):
        pump.load("skeleton")

    def test_somebody_can_read_them_from_top_to_bottom(self):
        for name in WHOLE:
            with self.subTest(game=name):
                source = read(pump.GAMES, name, "island.py")
                self.assertLessEqual(code_lines(source), 80 if name == "deep-net" else 70)
                self.assertGreaterEqual(code_lines(source), 40)
                # it's all in one file. the small ones for the play button aren't part of it
                self.assertEqual([f for f in os.listdir(os.path.join(pump.GAMES, name)) if f.endswith(".py") and f not in button.NAMES], ["island.py"])

    def test_the_first_thing_in_each_one_is_what_to_change(self):
        for name in WHOLE:
            with self.subTest(game=name):
                rows = ast.get_docstring(ast.parse(read(pump.GAMES, name, "island.py"))).split("\n")
                self.assertIn("Three things to change first:", rows)
                self.assertEqual([row.split()[:2] for row in rows[-3:]], [["1.", "Easy:"], ["2.", "Medium:"], ["3.", "Hard:"]])

    def test_nothing_is_wrong_with_any_of_them(self):
        for root, names in (pump.GAMES, WHOLE), (STEPS, sorted(os.listdir(STEPS))):
            for name in names:
                with self.subTest(game=name):
                    self.assertEqual(play.check(os.path.join(root, name)), [])

    def test_the_eight_use_pictures_that_are_in_the_game_already(self):
        known = json.loads(read(pump.REPO, "pictures.json"))
        known = set(known["things"] + known["people"] + known["places"] + ["thor"])
        for name in SMALL:
            with self.subTest(game=name):
                game = the_game(name, pump.GAMES)
                self.assertEqual(grayed(name), [])
                pump.begin(game)
                self.assertEqual({a.picture for a in game._all if getattr(a, "picture", None)} - known, set())
                if game.scene:
                    self.assertIn(game.scene, known)

    def test_somebody_plays_every_one_of_them_here(self):
        for name in WHOLE:
            with self.subTest(game=name):
                self.assertTrue(os.path.isfile(os.path.join(pump.REPO, "tests", "plays", name + ".py")))

    def test_play_starts_them_by_their_name(self):
        found = play.find_islands()
        for name in WHOLE + os.listdir(STEPS):
            with self.subTest(game=name):
                self.assertIn(name, found)

    def test_nobody_shouts(self):
        for root, names in (pump.GAMES, WHOLE), (STEPS, os.listdir(STEPS)):
            for name in names:
                for node in ast.walk(ast.parse(read(root, name, "island.py"))):
                    if isinstance(node, ast.Constant) and isinstance(node.value, str):
                        with self.subTest(game=name, line=node.lineno):
                            self.assertNotRegex(node.value, r"!|\u2014|\u2013")


def grayed(name):
    """What's a gray box in this game, out of its paint.txt."""
    folder = os.path.join(pump.GAMES, name)
    return manifest.in_python(manifest.read(folder)).get("gray") or []


class TheDeepNetFromTheFirstLineToTheLast(unittest.TestCase):
    """The README shows how the deep net was made, and what it shows is the code in games/steps."""

    def tearDown(self):
        pump.load("skeleton")

    def files(self):
        return [os.path.join(STEPS, "net-%d" % n, "island.py") for n in range(1, 5)] + [os.path.join(pump.GAMES, "deep-net", "island.py")]

    def test_every_step_plays(self):
        for n in range(1, 5):
            with self.subTest(step=n):
                game = pump.begin(the_game("net-%d" % n, STEPS))
                deepest = 0
                for tick in range(1200):
                    down = ("space",) if tick % 180 < 90 else ()
                    pump.minigame._step(game, {"h": down, "m": (0, 0), "p": None, "e": [], "n": 1})
                    deepest = max(deepest, game.net.y)
                self.assertEqual(deepest, 290)
                if n > 2:
                    self.assertGreater(game.score, 0)

    def test_every_step_has_what_the_one_before_it_has(self):
        """Nobody who goes from one step to the next has to find out where a function went."""
        before = set()
        for path in self.files():
            tree = ast.parse(read(path))
            has = {node.name for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
            self.assertLessEqual(before, has, path)
            before = has

    def test_the_page_shows_the_code_that_is_in_there(self):
        shown = re.findall(r"\*\*Step (\d), (\d+) lines\.\*\*(.*?)```python\n(.*?)```", the_page(), re.S)
        self.assertEqual([step for step, *rest in shown], list("12345"))
        for (step, lines, says, code), path in zip(shown, self.files()):
            source = read(path)
            with self.subTest(step=step):
                # the number VS Code shows at the last line
                self.assertEqual(int(lines), len(source.splitlines()))
                self.assertIn("`%s`" % os.path.basename(os.path.dirname(path)), says)
                for row in filter(None, code.split("\n")):
                    if row.strip() != "...":         # that's where the page leaves something out
                        self.assertIn(row.strip(), [line.strip() for line in source.split("\n")])


class ThePageFromAnIdeaToAGame(unittest.TestCase):
    def test_every_game_is_on_it_with_a_picture(self):
        page = the_page()
        for name in WHOLE:
            with self.subTest(game=name):
                self.assertIn("`%s`:" % name, page)
                path = "docs/screenshots/games/%s.png" % name
                self.assertIn("](%s)" % path, page)
                with open(os.path.join(pump.REPO, path), "rb") as f:
                    head = f.read(24)
                self.assertEqual(struct.unpack(">I", head[16:20])[0], 480)
                self.assertLess(os.path.getsize(os.path.join(pump.REPO, path)), 160_000)

    def test_every_word_on_it_is_one_a_game_has(self):
        words = set(re.findall(r"(self|who|box|captain)\.([a-z_]+)\(", the_page()))
        self.assertTrue(words)
        for whose, word in words:
            with self.subTest(word=word):
                has = pump.minigame.Game if whose == "self" else pump.minigame.Actor
                self.assertTrue(callable(getattr(has, word, None)) or word in ("comes_up", "comes"))


if __name__ == "__main__":
    unittest.main()
