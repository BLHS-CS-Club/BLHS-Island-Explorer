"""Chemistry: the molecules are real ones, every stick can be hit, and the three theme nights do what they say."""
import math
import os
import random
import re
import unittest

import minigame
from tests import pump
from tools import manifest

ISLE = next(os.path.join(r, "chemistry") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "chemistry")))


def begin(year):
    random.seed(1)
    pump.load("chemistry")
    game = __import__("island").lesson(year)
    pump.begin(game)
    return game


def wait(game, seconds, **hands):
    """Lets some time go by, with the keys and the mouse the way hands says."""
    for step in range(round(seconds * 60)):
        minigame._step(game, dict({"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}, **hands))


class Chemistry(unittest.TestCase):
    def test_nothing_goes_wrong_before_somebody_does_something(self):
        for year in (1, 2):
            game = begin(year)
            wait(game, 60)
            self.assertFalse(game.over)
            self.assertIsNone(game.clock)
            self.assertEqual(0, game.score)

    def test_every_model_is_the_molecule_that_its_formula_says(self):
        """Counts the atoms of every model, and the bonds of every atom: one for hydrogen, two for oxygen, three for nitrogen, four for carbon."""
        begin(1)
        molecules = __import__("molecules")
        for n, row in enumerate(molecules.MODELS):
            formula = re.sub("[₀-₉]", lambda d: str("₀₁₂₃₄₅₆₇₈₉".index(d.group())), row[0])
            want = {}
            for kind, many in re.findall("(Cl|[A-Z])([0-9]*)", formula):
                want[kind] = want.get(kind, 0) + int(many or 1)
            model, got, bonds = molecules.Model(n, 320, 0), {}, {}
            for p in model.parts:
                got[p.kind] = got.get(p.kind, 0) + 1
            got.pop("", None), got.pop(".", None)
            self.assertEqual(want, got, row[1])
            if any(p.kind in ("", ".") for p in model.parts):
                continue
            for p in model.parts:
                for q in [p, p.stem] if p.stem else []:
                    bonds[q] = bonds.get(q, 0) + len(p.sticks)
            for p, many in bonds.items():
                self.assertEqual({"H": 1, "Cl": 1, "O": 2, "N": 3, "C": 4}[p.kind], many, row[1])

    def test_every_stick_can_be_hit_from_below(self):
        """Also the last one, when all the other atoms are there already."""
        game = begin(1)
        molecules = __import__("molecules")
        for n in range(len(molecules.MODELS)):
            model = molecules.Model(n, 320, 0)
            for want in [p for p in model.parts if not p.here]:
                for p in model.parts:
                    p.here = p is not want
                turns = 0
                for model.turn in range(0, 360, 10):
                    model.place()
                    turns += any(self.lands(model, x, want.r) is want for x in range(230, 411, 6))
                self.assertGreater(turns, 5, model.name)
                for p in model.parts:
                    p.here = True

    def lands(self, model, x, r):
        """What an atom that goes straight up gets to first."""
        for y in range(226, 0, -10):
            for far, i in sorted((math.hypot(p.u - x, p.v - y + r), i) for i, p in enumerate(model.parts) if p.r):
                p = model.parts[i]
                if far < 20 and not p.here and p.stem.here:
                    return p
                if p.here and far < p.r + r - 10:
                    return None

    def test_whoever_walks_by_takes_the_atom_along(self):
        game = begin(1)
        wait(game, 1)
        game.models[0].parts[0].stem = None
        one = game.walk("boy-sweater", 1, 700)
        wait(game, 0.5)
        game.thor.x = game.thor.go = one.x + 40
        game.throw()
        wait(game, 0.1)
        self.assertEqual(1, len(one.carrying))
        self.assertIsNone(game.thor.carrying[0] if game.thor.carrying else None)
        wait(game, 1)
        self.assertEqual([], game.walkers)

    def test_pink_goes_away_when_it_is_not_enough_and_stays_when_it_is(self):
        game = begin(2)
        wait(game, 2)
        glass = game.places[1]
        game.thor.x = game.thor.go = glass.x
        wait(game, 0.8 * glass.slow, h=("space",))
        self.assertGreater(glass.blush, 0.3)
        wait(game, 1.5)
        self.assertEqual(0, glass.blush)
        self.assertEqual(0, game.shirts)
        wait(game, 0.25 * glass.slow, h=("space",))
        wait(game, 0.8)
        self.assertEqual(1, game.shirts)

    def test_who_holds_it_too_long_gets_nothing(self):
        game = begin(2)
        wait(game, 2)
        game.thor.x = game.thor.go = game.places[1].x
        wait(game, 6, h=("space",))
        self.assertEqual((0, 0), (game.shirts, game.score))

    def test_a_glass_turns_black_after_as_many_counts_as_its_number(self):
        game = begin(2)
        game.clock = 90
        script = game.blackout()
        game.act = "wait"
        game.run(script)
        while game.act != "black":
            wait(game, 0.05)
        first = max(game.places, key=lambda p: p.n)
        while game.now > first.n:
            wait(game, 0.05)
        game.thor.x = game.thor.go = first.x
        wait(game, 0.1, h=("space",))
        while game.now:
            self.assertNotEqual("#1d1b28", first.liquid.color)
            wait(game, 0.05)
        wait(game, 0.2)
        self.assertEqual("#1d1b28", first.liquid.color)
        self.assertEqual(1, game.shirts)
        # the photo on the window has one black shirt in it, and two that are still white
        wait(game, 0.6)
        photo = [a.tint for a in game._all if a.picture == "white_shirt" and a.scale < 1]
        self.assertEqual(["#1d1b28", None, None], sorted(photo, key=str))

    def test_the_student_section_only_gets_color_from_a_glass_that_glows(self):
        game = begin(2)
        game.shirts = 1
        wait(game, 2)
        game.act = "neon"
        for glows, shirts, less in ((0, 1, 0), (0.9, 2, 1)):
            for p in game.places:
                p.color, p.got, p.fades = "#6dff4a", glows, 0
            game.run(game.takes("boy-red-hair"))
            wait(game, 5)
            self.assertEqual(shirts, game.shirts)
            self.assertEqual(less, len([p for p in game.places if p.got < glows]))

    def test_nobody_is_there_twice(self):
        for year in (1, 2):
            game = begin(year)
            game.clock = 80
            game.made = game.shirts = 1
            for i in range(80 * 4):
                wait(game, 0.25)
                # the photos on the window are small, and who's in one of them can walk through too
                here = [a.picture for a in game._all if a.picture and a.picture.startswith(("girl", "boy")) and a.scale == 1]
                self.assertEqual(len(here), len(set(here)), here)

    def test_everything_it_shows_is_in_paint_txt_and_nothing_else(self):
        used = set()
        for file in ("flex", "models", "theme", "molecules"):
            with open(os.path.join(ISLE, file + ".py"), encoding="utf-8") as f:
                used |= set(re.findall('"([a-z_]+)"', f.read()))
        with open(os.path.join(ISLE, "paint.txt"), encoding="utf-8") as f:
            things = set(manifest.things_in(f.read()))
        # the beaker is the painted glass with its inside cut out, so the color in it can be seen
        self.assertEqual({"glass"}, things - used)


if __name__ == "__main__":
    unittest.main()
