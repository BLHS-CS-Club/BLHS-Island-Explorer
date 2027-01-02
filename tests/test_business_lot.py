"""Business & Marketing, year 4: the store on the empty lot. What takes money, what the storm can take, and how it ends."""
import os
import random
import runpy
import unittest

import minigame
from tests import pump
from tools import lazy, people

ISLE = next(os.path.join(r, "business") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "business")))


def lot(seed=1, begin=True):
    pump.load("business")
    random.seed(seed)
    import lot as module
    game = module.Lot(4)
    if begin:
        pump.begin(game)
    return game, module


def step(game, seconds, x=None, y=None, **keys):
    """Goes on for that long, with the ring at one place if there is one."""
    till = game.time + seconds
    while game.time < till and not game.over:
        if x is not None:
            game.ring.x, game.ring.y, game.touched = x, y, True
        minigame._step(game, dict({"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}, **keys))


def build(game, name):
    """This part is paid for at once."""
    part = game.parts[name]
    for bit in part.bits:
        if not part.done:
            game.pays(part, bit, bit.cost - bit.paid)


def opened(seed=1):
    """The front stands and somebody has bought the first hoodie, so the clock runs."""
    game, module = lot(seed)
    build(game, "front")
    step(game, 12, module.SEWS[0], module.SEWS[1] - 14)
    assert game.clock
    return game, module


class Lot(unittest.TestCase):
    def test_the_front_comes_first(self):
        game, module = lot()
        bit = game.parts["awning"].bits[3]
        self.assertEqual((None, None), game.what_is_at(bit.x, bit.y))
        build(game, "front")
        self.assertEqual((None, None), game.what_is_at(bit.x, bit.y), "nobody builds the rest before the clock runs")
        game, module = opened()
        self.assertIs(game.parts["awning"], game.what_is_at(bit.x, bit.y)[0])

    def test_whoever_stays_in_one_place_builds_nothing(self):
        game, module = opened()
        bit = game.parts["awning"].bits[3]
        step(game, 14, bit.x, bit.y)
        self.assertFalse(game.parts["awning"].done)

    def test_an_empty_pig_only_drips(self):
        """A bit more comes out while somebody waits for the rent, so he can always pay it."""
        for rent in (False, True):
            with self.subTest(rent=rent):
                game, module = opened()
                if not rent:
                    game.rent = lambda much: iter(())  # she isn't here today
                step(game, 30, 330, 292)
                self.assertLess(game.inside, 1)
                self.assertEqual(rent, bool(game.bag))
                self.assertEqual(module.SAVES if rent else module.LEAST, game.flow())

    def test_the_lights_can_go_while_they_flicker(self):
        for wait in (0, 0.05, 0.2, 0.4, 0.6, 1):
            with self.subTest(wait=wait):
                game, module = opened()
                for name in ("awning", "sign", "upstairs", "lamps"):
                    build(game, name)
                step(game, wait)
                game.loses(game.parts["lamps"], "The wind took your %s")
                step(game, 2)
                self.assertFalse(game.parts["lamps"].done)
                self.assertFalse(game.shine and game.shine.alpha)

    def test_what_is_gone_costs_as_much_as_the_first_time(self):
        game, module = opened()
        build(game, "awning")
        self.assertEqual(2, game.score)
        game.loses(game.newest(), "She took your %s")
        part = game.parts["awning"]
        self.assertEqual((1, 0, 0), (game.score, part.paid, sum(bit.paid for bit in part.bits)))

    def test_the_storm_takes_a_part_without_the_beams(self):
        for beams in (True, False):
            with self.subTest(beams=beams):
                game, module = opened()
                for name in ("sign", "awning", "upstairs"):
                    build(game, name)
                game.rent = lambda much: iter(())      # she isn't here today
                game.clock = game.day - module.WARNING
                step(game, 1, 330, 292)
                if beams:
                    build(game, "beams")
                game.rattles = lambda *a: iter(())     # nothing else comes off in this one
                step(game, module.CALM - module.WARNING + 2, 330, 292)
                self.assertEqual(3 if beams else 2, len([1 for name in ("sign", "awning", "upstairs") if game.parts[name].done]))

    def test_the_last_picture_stays_for_three_seconds(self):
        """The hoodie stands, no line is in front of it, and only then the card comes. And nothing ever says x2."""
        game, module = lot(8, begin=False)
        me = people.PEOPLE["good"](1, runpy.run_path(os.path.join(lazy.PLAYS, "business.py"))["plays"])
        lines, stood, times = [], None, set()
        call = game.call
        game.call = lambda text=None, *a, **k: (lines.append((game.now, text)), call(text, *a, **k))[1]
        update = game.update

        def look(dt):
            nonlocal stood
            update(dt)
            times.add(game.times)
            if stood is None and game.ending:
                stood = game.time

        game.update = look
        lazy.play(game, me)
        self.assertEqual({1}, times)
        self.assertGreater(game.time - stood, 3)
        self.assertIsNone(lines[-1][1])
        row = [any(part[0].picture == "hoodie_on" for part in who._parts) for who in game.queue]
        self.assertEqual([True] * 8, row)              # nobody gets forgotten, even if one was just being sold
        self.assertEqual([], [text for now, text in lines if text and now > module.CALM + 8 and "built" in text])

    def test_the_store_has_no_hole(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("only where somebody can open pictures")
        pump.load("business")
        import lot as module
        for whose in ("store", "his"):
            for name, cost, top, bottom in module.PLAN:
                if name in ("beams", "lamps"):
                    continue
                at = os.path.join(ISLE, "art", "%s_%s.png" % (whose, name))
                if pump.locked(at):
                    self.skipTest("the paintings only open in the game now")
                im = Image.open(at).convert("RGBA")
                x, y = (module.WIDE, 0) if whose == "store" else (4 * module.WIDE, bottom - top)
                wall = im.crop((x + 28, y + (4 if top == 0 else 0), x + 212, y + bottom - top)).getchannel("A")
                self.assertEqual(255, wall.getextrema()[0], "%s_%s" % (whose, name))


if __name__ == "__main__":
    unittest.main()
