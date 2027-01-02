"""Drama Club: how long the shows are, what stands on the stage in them, and the rock.

Who wins how often is what python tools/lazy.py drama-club says.
"""
import os
import random
import runpy
import unittest

import minigame
from tests import pump
from tools import lazy, manifest, people

ISLE = next(os.path.join(r, "drama-club") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "drama-club")))


def the_shows(done={}):
    """Every year once with a good player and once with a slow one, and every picture they saw. That takes a while, so it's kept."""
    if not done:
        done["seen"] = set()
        for year in (1, 2, 3, 4):
            for n, who in enumerate(("good", "slow")):
                random.seed(1)
                pump.load("drama-club")
                me = people.PEOPLE[who](n, runpy.run_path(lazy.knows_how(ISLE))["plays"])
                do, done[year, who] = me.do, __import__("show").Show(year)

                def looks(game, now):
                    done["seen"].update(a.picture for a in game._all if a.picture)
                    return do(game, now)
                me.do = looks
                lazy.play(done[year, who], me, 600)
    return done


class DramaClub(unittest.TestCase):
    def test_the_dragon_is_happy_when_the_rock_has_a_dragon_on_it(self):
        pump.load("drama-club")
        said = [pump.only(pump.run("talk:dragon", pump.answering(flags=flags)), "say")[0]["text"] for flags in ([], ["rock:1:2"], ["rock:1:2", "rock:2:0"])]
        self.assertEqual(["I'm the ", "Did you ", "I'm the "], [text[:8] for text in said])

    def test_a_show_is_long_enough_and_never_too_long(self):
        for year in (1, 2, 3, 4):
            for who in ("good", "slow"):
                with self.subTest(year=year, who=who):
                    self.assertTrue((85 if year == 1 else 100) <= the_shows()[year, who].time <= 140, the_shows()[year, who].time)

    def test_the_first_four_cues_wait_for_him(self):
        pump.load("drama-club")
        game = __import__("show").Show(1)
        pump.begin(game)
        for step in range(60 * 14):
            minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1})
        self.assertEqual(["curtain"], [c.kind for c in game.cards])
        self.assertFalse(game.over)

    def steps(self, game, seconds, press=None):
        for step in range(int(60 * seconds)):
            minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [["k", press]] if press and not step else [], "n": 1})

    def test_the_first_card_of_every_kind_waits_in_the_gold_box(self):
        for year, key in ((2, "right"), (3, "up")):
            pump.load("drama-club")
            game = __import__("show").Show(year)
            pump.begin(game)
            self.steps(game, 6)
            self.assertEqual(("curtain", 0, {}), (game.cards[0].kind, game.score, game.lost))
            # the key hangs over it and it's bright
            self.assertEqual(("[%s] Curtain" % key, True), (game.tips[0].text, game.tips[0].now))
            game.pull(game.switch["curtain"])
            self.assertEqual(1, game.score)
            self.steps(game, 0.5)
            self.assertFalse(game.tips[0].now)

    def test_a_wrong_switch_says_so_and_takes_a_point(self):
        for year in (1, 4):
            pump.load("drama-club")
            game = __import__("show").Show(year)
            pump.begin(game)
            self.steps(game, 1)
            game.waiting, game.frozen, game.score = False, False, 5
            for card in list(game.cards):
                game.drop_card(card)
            # the first one is free, and it says what the next one costs
            game.pull(game.switch["thunder"])
            self.assertEqual((5, "Nobody asked for that"), (game.score, game.said.text))
            self.steps(game, 1.5)
            self.assertIn("cost a point", game.why)
            game.waiting, game.frozen = False, False
            for card in list(game.cards):
                game.drop_card(card)
            game.pull(game.switch["thunder"])
            self.assertEqual((4, "Nobody asked for that -1"), (game.score, game.said.text))

    def test_a_second_press_costs_nothing_and_the_sign_is_down_by_then(self):
        pump.load("drama-club")
        game = __import__("show").Show(4)
        pump.begin(game)
        self.steps(game, 1)
        for card in list(game.cards):
            game.drop_card(card)
        for kind, sign in (("thunder", game.sword), ("lights", game.sun)):
            # nothing else may ask for something in between
            game.cues, game.book, game.waiting, game.frozen, game.score = [], [], True, False, 5
            game.add_card(kind, "day", game.now).signed = True
            game.give_sign(kind)
            self.steps(game, 0.3)
            self.assertGreater(sign.up, 0.9)
            game.pull(game.switch[kind])
            self.steps(game, 0.3)
            self.assertEqual(0, sign.up)
            game.waiting = False
            game.pull(game.switch[kind])
            self.assertEqual(6, game.score)

    def test_a_sign_is_never_in_the_way_of_the_card_from_the_left(self):
        pump.load("drama-club")
        game = __import__("show").Show(2)
        pump.begin(game)
        both = []

        def look(game):
            if game.said and not game.said.gone and any(c.side < 0 and 130 < c.x < 230 for c in game.cards):
                both.append(game.said.y)
        pump.play(game, look)
        self.assertTrue(both)
        self.assertLess(max(both), 169)

    def test_a_click_anywhere_on_a_plate_pulls_its_switch(self):
        for year in (1, 3, 4):
            pump.load("drama-club")
            game, pulled = __import__("show").Show(year), []

            def click_around(game):
                if game.time > 1 and not pulled:
                    game.pull = lambda s: pulled.append(s.kind)
                    for s in game.switch.values():
                        for across in (-60, 0, 60):
                            game.click(s.plate + across, s.y - 11, None)
                    # between two plates and up on the stage there's nothing to pull, and while he holds the spotlight neither
                    game.click(320, game.switch["lights"].y - 11, None)
                    game.click(320, 100, None)
                    game.aiming = True
                    game.click(game.switch["lights"].plate, game.switch["lights"].y - 11, None)
                    game.aiming = False
            pump.play(game, click_around)
            self.assertEqual([kind for kind in game.switch for _ in range(3)], pulled[:12])
            self.assertEqual(12, len(pulled))

    def test_the_show_ends_by_itself(self):
        for year in (2, 3, 4):
            pump.load("drama-club")
            self.assertEqual(0, pump.play(__import__("show").Show(year), lambda game: None).stars)

    def test_he_paints_the_rock_once_a_year_and_only_after_two_stars(self):
        pump.load("drama-club")
        for flags, asked in ((["stars:y1:1"], 0), (["stars:y1:2"], 1)):
            engine = pump.answering(flags=flags, choices=[2])
            first, again = pump.run("talk:the_rock", engine), pump.run("talk:the_rock", engine)
            self.assertEqual((asked, 0), (len(pump.only(first, "choose")), len(pump.only(again, "choose"))))
            painted = [s["anchor"] for s in pump.only(first, "show") if s["visible"]]
            self.assertEqual(["rock_dragon"] * asked, painted)
        self.assertEqual("A green dragon. You painted that one.", pump.only(again, "say")[0]["text"])

    def test_the_rock_still_looks_the_way_he_painted_it_when_he_comes_back(self):
        pump.load("drama-club")
        for flags, there in (([], []), (["rock:1:2"], ["rock_dragon"]), (["rock:2:0", "rock:1:2"], ["rock_panther"])):
            seen = pump.only(pump.run("start", pump.answering(flags=flags)), "show")
            self.assertEqual((3, there), (len(seen), [s["anchor"] for s in seen if s["visible"]]))

    def test_everything_it_shows_is_in_paint_txt_and_nothing_else(self):
        used = the_shows()["seen"]
        with open(os.path.join(ISLE, "paint.txt"), encoding="utf-8") as f:
            things = set(manifest.things_in(f.read()))
        # the curtain and the seats are cut out of the painting of the stage, and the string of lights out of the one of the island
        cut = {"curtain", "curtain_purple", "card_curtain_purple", "seat_row", "seat_row_seattle", "floor_row", "string_lights"}
        self.assertEqual(set(), things - used)
        self.assertEqual(cut, {p for p in used if "_" in p or p == "curtain"} - things)
        self.assertEqual([], [p for p in cut if not os.path.exists(os.path.join(ISLE, "art", p + ".png"))])


if __name__ == "__main__":
    unittest.main()
