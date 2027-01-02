"""The line on top of a game fits in one row, every letter of it is in the game's fonts, and the next star is one he can still get."""
import ast
import glob
import json
import os
import unittest

import minigame
from tests import pump
from tests.pump import ROOM, wide

# besides the ones on every keyboard
LETTERS = "àâçèéêëîïôùûÀÂÇÈÉÊËÎÔáíóúñüÁÍÓÚÑ¿¡–—‘’“”−…·°×₀₁₂₃₄₅₆₇₈₉↑↓←→"
MARKS = "«»‹›"                                         # only tell the game which part of a program is lit, and never show up
# the line is part of what's perfect in this one, so it stays like it is
STAYS = ("asl/monday.py",)
# what stands in for a word or a number that only comes while somebody plays
GAPS = {"d": "20", "s": "Space", "f": "20"}


def trees():
    for path in sorted(glob.glob("islands/*/*.py") + glob.glob("games/*/*.py") + glob.glob("examples/*/island.py")):
        with open(path, encoding="utf-8") as file:
            yield path.replace("\\", "/").replace("islands/", ""), ast.parse(file.read())


def lines_of(node):
    """Everything a line written like this can say. Nothing when it comes from somewhere else."""
    if isinstance(node, ast.Constant):
        return [node.value] if isinstance(node.value, str) else []
    if isinstance(node, ast.IfExp):
        return lines_of(node.body) + lines_of(node.orelse)
    if isinstance(node, ast.BoolOp):
        return [line for value in node.values for line in lines_of(value)]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod):
        return [filled(line) for line in lines_of(node.left)]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return [a + b for a in lines_of(node.left) or [""] for b in lines_of(node.right) or [""]]
    return []


def filled(line):
    said, rest = "", line
    while "%" in rest:
        before, _, rest = rest.partition("%")
        rest = rest.lstrip("0123456789.+-")
        said, rest = said + before + GAPS.get(rest[:1], "%"), rest[1:]
    return said + rest


def texts(thing):
    if isinstance(thing, dict):
        thing = list(thing.values())
    return [thing] if isinstance(thing, str) else [t for one in thing for t in texts(one)] if isinstance(thing, list) else []


def says_it(tree):
    """The methods that only hand their text on to the line on top, like job("Run!"), and which of their words it is."""
    names, before = {"call": 0}, 0
    while len(names) > before:
        before = len(names)
        for made in [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name not in names]:
            words = [one.arg for one in made.args.args if one.arg != "self"]
            for node in ast.walk(made):
                text = handed_on(node, names)
                if isinstance(text, ast.Name) and text.id in words:
                    names[made.name] = words.index(text.id)
    return names


def handed_on(node, names):
    """What goes to the line on top here, or nothing."""
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and len(node.args) > names.get(node.func.attr, 99):
        return node.args[names[node.func.attr]]


class TheLineOnTop(unittest.TestCase):
    def test_it_fits_in_one_row(self):
        long, islands = [], {}
        for path, tree in trees():
            islands.setdefault(path.rpartition("/")[0], []).append((path, tree))
        for files in islands.values():
            names = says_it(ast.Module([part for path, tree in files for part in tree.body], []))
            long += ["%s:%d  %s" % (path, node.lineno, line) for path, tree in files if path not in STAYS for node in ast.walk(tree)
                     for line in lines_of(handed_on(node, names)) if wide(line) > ROOM]
        self.assertEqual(long, [], "two rows would cover the game. Say it in about 38 letters")

    def test_the_fonts_have_every_letter(self):
        known = set(map(chr, range(32, 127))) | set("\n\t" + LETTERS + MARKS)
        odd = []
        for path, tree in trees():
            odd += ["%s:%d %s" % (path, node.lineno, "".join(sorted(set(node.value) - known))) for node in ast.walk(tree)
                    if isinstance(node, ast.Constant) and isinstance(node.value, str) and set(node.value) - known]
        for path in glob.glob("islands/*/island.json"):
            with open(path, encoding="utf-8") as file:
                odd += [os.path.basename(os.path.dirname(path)) + " " + text[:40] for text in texts(json.load(file)) if set(text) - known]
        self.assertEqual(odd, [])


class Flags(minigame.Game):
    goals = ("Pull six flags", "Pull 9 flags", "Never fall")


class Points(minigame.Game):
    goals = (10, 20, 30)


class TheStars(unittest.TestCase):
    def shown(self, game):
        """What's in the corner now."""
        game._news()
        return game._shown

    def test_a_star_that_is_gone_is_never_the_next_one(self):
        game = Flags()
        pump.begin(game)
        game.out_of_reach(2)
        self.assertEqual(self.shown(game)["next"], "Pull six flags")
        game.earn(1)
        self.assertEqual(self.shown(game)["next"], "Never fall")
        game.out_of_reach(3)
        self.assertIsNone(self.shown(game)["next"])

    def test_it_counts_up_to_the_next_star(self):
        game = Flags()
        pump.begin(game)
        self.assertIsNone(self.shown(game)["goal"])
        game.goal(4)
        self.assertEqual(self.shown(game)["goal"], (4, 6))
        game.earn(1)
        game.goal(7)
        self.assertEqual(self.shown(game)["goal"], (7, 9))
        game.earn(2)
        self.assertIsNone(self.shown(game)["goal"])
        game.goal(3, 5)
        self.assertEqual(self.shown(game)["goal"], (3, 5))

    def test_double_points_only_show_up_where_points_count(self):
        for kind, times in ((Flags, 1), (Points, 2)):
            game = kind()
            pump.begin(game)
            for _ in range(3):
                game.good()
            self.assertEqual(self.shown(game)["times"], times)
