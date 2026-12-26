"""International Club, the last two years: space trades the streets, and five dishes stand by themselves but six don't."""
import os
import struct
import unittest

import minigame
from tests.test_international_club import begin, key, wait


def dishes(game, many):
    """Puts so many dishes on his plate."""
    for n in range(many):
        game.pile.append(minigame.Actor("p_melon", game.x, 258, o=0.0, h=10, up=0.0, jumps=None))


class TwoStreets(unittest.TestCase):
    def test_space_trades_the_streets_also_in_the_middle_of_a_jump(self):
        game = begin(3)
        wait(game, 1.2)
        was = game.there
        key(game, "space")
        self.assertNotEqual(was, game.there)
        key(game, "up", 0.15)
        self.assertGreater(game.z, 0)
        key(game, "space", 0.05)
        self.assertEqual(was, game.there)

    def test_whoever_falls_in_gets_pulled_out_further_on(self):
        game = begin(3)
        for n in range(30):
            key(game, "space")
            wait(game, 1.2, h=["right"], m=(1, 0))
        self.assertGreater(game.fell, 0)
        self.assertGreater(game.x, 1500)

    def test_the_houses_go_down_with_the_road_when_the_view_goes_up(self):
        game = begin(3)
        for z in (0, 60, 130, 272):                    # the highest he ever gets is 272
            game.z = z
            game.busy = True
            for n in range(90):
                game.looks(1 / 60)
            game.busy = False
            road = min(it.y - it.z - 96 for it in game.near if it.kind == "road")
            for name, (tiles, wide, foot, *rest) in game.town.items():
                self.assertGreater(foot + game.lift * 0.74, road + 10, name)

    def test_the_road_has_a_corner_at_both_sides_of_every_hole(self):
        game = begin(3)
        pieces = {}
        while game.built < game.shared:
            game.camera += 300
            game.builds()
            for it in game.near:
                if it.kind == "road":
                    pieces.setdefault((it.cell, it.street), set()).add(it.picture)
        for n in range(1, game.shared - 1):
            for street in (0, 1):
                if game.rows[n][street] == ".":
                    for k, side in ((n - 1, "right"), (n + 1, "left")):
                        if game.rows[k][street] != ".":
                            self.assertTrue(any(side in p for p in pieces[(k, street)]), (n, street, side))


class OnePlate(unittest.TestCase):
    def test_you_only_get_something_when_you_stop_in_the_light(self):
        game = begin(4)
        wait(game, 1.9, h=["right"], m=(1, 0))
        self.assertGreater(game.x, 300)
        self.assertEqual(0, len(game.pile))
        game.x, game.v = 250, 0
        wait(game, 1.6)
        self.assertEqual(1, len(game.pile))

    def test_five_stand_by_themselves_and_eight_do_not(self):
        for many, falls in ((5, False), (8, True)):
            game = begin(4)
            dishes(game, many)
            game.lean = 10
            wait(game, 9)
            self.assertEqual(falls, game.lost > 0)
            self.assertGreaterEqual(len(game.pile), 5)

    def test_walking_to_where_it_leans_brings_it_back_up(self):
        game = begin(4)
        game.x = 2700
        dishes(game, 9)
        game.lean = 24
        wait(game, 1.4, h=["right"], m=(1, 0))
        self.assertLess(abs(game.lean), 14)

    def test_the_ferry_takes_him_across_and_nobody_walks_into_the_water(self):
        game = begin(4)
        game.x = 420
        wait(game, 9)
        self.assertGreater(game.x, 600)
        self.assertIsNotNone(game.here(game.x))

    def test_the_line_never_lies_on_his_feet_or_over_the_pile(self):
        said = []
        for many, over in ((3, None), (14, 331)):
            game = begin(4)
            game.x = 2700
            dishes(game, many)
            wait(game, 0.2)
            game._fx = lambda kind, *what: said.append((kind,) + what)
            game.tells("Hop!")
            self.assertEqual(("call", "Hop!", None, 3) + ((over,) if over else ()), said[-1])

    def test_the_wind_puts_out_the_lanterns_and_the_cake_is_the_light(self):
        game = begin(4)
        game.x = game.camera = 3900
        game.givers[-1].food = 0
        dishes(game, 4)
        game.pile.append(minigame.Actor("cake_9", game.x, 258, o=0.0, h=28, up=0.0, jumps=None))
        game.cake = game.pile[-1]
        wait(game, 9, h=["right"], m=(1, 0))
        self.assertTrue(game.out)
        self.assertGreater(game.darkness, 0.8)
        self.assertGreater(game.flame.shines, 80)
        self.assertFalse([t for t in game.lamps if t.actor and t.actor.shines])
        self.assertEqual(5, len(game.pile))
        wait(game, 12, h=["right"], m=(1, 0))
        self.assertTrue(game.over)
        self.assertLess(game.darkness, 0.6)

    def test_nobody_is_done_too_soon_and_everybody_gets_there(self):
        import os, runpy
        from tools import lazy, people
        late = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "plays", "international-club.py"))
        for who, least in (("slow", 1), ("normal", 1), ("good", 3)):
            game = begin(4)
            score, stars = lazy.play(game, people.PEOPLE[who](1, late["plate"]), 200)
            self.assertGreaterEqual(stars, least)
            self.assertGreater(game.time, 75)
            self.assertLess(game.time, 140)

    def test_there_is_something_to_see_in_every_picture(self):
        """The browser throws a picture away when nothing in it is painted, and then the game stops."""
        art = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "islands/international-club/art")
        with open(os.path.join(os.path.dirname(art), "plate.py"), encoding="utf-8") as f:
            text = f.read()
        used = [n[:-4] for n in os.listdir(art) if '"%s"' % n[:-4] in text or n[:-4].rsplit("_", 1)[0] in text and n[:-4].rsplit("_", 1)[-1] in ("back", "front")]
        self.assertGreater(len(used), 25)
        for name in used:
            with open(os.path.join(art, name + ".png"), "rb") as f:
                wide, tall = struct.unpack(">II", f.read(24)[16:])
            self.assertGreater(wide * tall, 60, name)


if __name__ == "__main__":
    unittest.main()
