"""Culinary Arts: how long a year takes, that nothing goes wrong by itself, and that everything in it gets painted.

Who gets how many stars is in tests/test_lazy.py, and python tools/lazy.py culinary-arts prints it.
"""
import os
import random
import re
import runpy
import unittest

import minigame
from tests import pump
from tools import lazy, manifest, people

ISLE = next(os.path.join(r, "culinary-arts") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "culinary-arts")))


def kitchen(year):
    pump.load("culinary-arts")
    random.seed(year)
    return __import__("kitchen").Kitchen(year)


def nobody(game, seconds):
    """That many seconds go by, and nobody presses anything."""
    for step in range(int(seconds * 60)):
        minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1})


class CulinaryArts(unittest.TestCase):
    def test_it_takes_as_long_as_it_should(self):
        """About 90 seconds in the first year and about two minutes after that, and never more than 2:20."""
        plays = runpy.run_path(os.path.join(lazy.PLAYS, "culinary-arts.py"))["plays"]
        for year, least, most in ((1, 75, 110), (2, 98, 140), (3, 98, 140), (4, 98, 140)):
            for n, who in enumerate(people.PEOPLE):
                with self.subTest(year=year, who=who):
                    game = kitchen(year)
                    lazy.play(game, people.PEOPLE[who](n, plays))
                    self.assertTrue(game.over)
                    self.assertTrue(least <= game.time <= most, game.time)

    def test_nobody_is_there_twice_and_nobody_wants_what_they_already_have(self):
        plays = runpy.run_path(os.path.join(lazy.PLAYS, "culinary-arts.py"))["plays"]
        for year in (1, 2, 3, 4):
            game, wrong = kitchen(year), set()

            def look(dt, update=game.update):
                update(dt)
                names = [who.picture for who in game.here]
                wrong.update("%s is there twice" % name for name in names if names.count(name) > 1)
                wrong.update("%s still wants something" % who.picture for who in game.here if who not in game.guests and who.bubble and who.bubble[1])

            game.update = look
            lazy.play(game, people.PEOPLE["good"](1, plays))
            with self.subTest(year=year):
                self.assertTrue(game.over and len(game.fed) > 9)
                self.assertEqual(set(), wrong)

    def test_no_sentence_ever_covers_what_somebody_wants(self):
        """What people want is a picture over their head and small ones on the counter, and nothing with words on it comes near those."""
        plays = runpy.run_path(os.path.join(lazy.PLAYS, "culinary-arts.py"))["plays"]
        for year in (1, 2, 3, 4):
            for n, who in enumerate(people.PEOPLE):
                game, wrong, said = kitchen(year), set(), set()

                def look(dt, update=game.update):
                    update(dt)
                    wants = [(g.x - 34, g.x + 34) for g in game.guests if g.bubble and g.bubble[1]]
                    for a in game._all:
                        if a.bubble and a.bubble[0]:
                            # a bubble is never wider than 126, and it stays on the stage
                            half = min(126, 6 * len(a.bubble[0]) + 24) / 2
                            x = min(max(a.x, 4 + half), 636 - half)
                            said.add(a.bubble[0])
                            wrong.update("%s covers an order" % a.bubble[0] for left, right in wants if x + half > left and x - half < right)

                def shows(what, *more, fx=game._fx):
                    fx(what, *more)
                    if any(g.bubble for g in game.guests) and (what == "banner" or what == "float" and " " in more[0] and more[3] < 232):
                        wrong.add("%s is in the middle" % more[0])

                game.update, game._fx = look, shows
                lazy.play(game, people.PEOPLE[who](n, plays))
                with self.subTest(year=year, who=who):
                    self.assertTrue(game.over and len(said) > 3, said)
                    self.assertEqual(set(), wrong)

    def test_nothing_goes_wrong_before_somebody_does_something(self):
        for year in (1, 2, 3, 4):
            game = kitchen(year)
            pump.begin(game)
            nobody(game, 60)
            self.assertFalse(game.over)
            self.assertIsNone(game.clock)
            self.assertEqual([1], [g.bar for g in game.guests])

    def test_space_does_nothing_before_somebody_wants_something(self):
        for year in (1, 2, 3, 4):
            game = kitchen(year)
            pump.begin(game)
            nobody(game, 0.2)
            self.assertEqual([], [s.dish for s in game.stoves if s.space])
            nobody(game, 3)
            self.assertEqual([], [s.dish for s in game.stoves if not s.space])

    def test_the_judges_in_baltimore_are_other_people(self):
        plays = runpy.run_path(os.path.join(lazy.PLAYS, "culinary-arts.py"))["plays"]
        game = kitchen(3)
        lazy.play(game, people.PEOPLE["good"](1, plays))
        there = __import__("guests").BALTIMORE
        self.assertEqual(sorted(there), sorted(who.picture for who in game.here))
        self.assertTrue([who for who in game.fed if who.picture in there])
        self.assertIn("harbor", [a.picture for a in game._all])

    def test_nothing_burns_once_the_kitchen_is_closed(self):
        game = kitchen(1)
        pump.begin(game)
        nobody(game, 2)
        pan, game.served = next(s for s in game.stoves if not s.by_hand), 1
        nobody(game, 0.1)
        game.fill(pan, pan.dish)
        pan.cooked, game.clock = pan.good - 0.5, 0.2
        nobody(game, 6)
        self.assertTrue(game.over)
        self.assertEqual([], game.mistakes)

    def test_nobody_wants_toast_while_the_power_is_out(self):
        game = kitchen(2)
        pump.begin(game)
        nobody(game, 3)
        game.served = 1
        nobody(game, 0.1)
        game.clock = 50
        nobody(game, 9)
        wants = [who.wants for who in game.guests]
        self.assertTrue([one for one in wants if "toast" in one])
        nobody(game, 1.2)
        self.assertEqual([], [one for one in [who.wants for who in game.guests] if "toast" in one])

    def test_the_key_hangs_at_the_pan_with_what_it_does(self):
        for year, words in ((1, ["Chop", "Chop", "Take it"]), (2, ["Cook", "Take it", "Take it"]), (4, ["Send a cook", "Take it", "Take it"])):
            game = kitchen(year)
            pump.begin(game)
            nobody(game, 3)
            pan = game.arrow
            self.assertIn(pan, game.stoves)
            game.thor.x = pan.x
            nobody(game, 0.3)
            self.assertIsNone(game.arrow)
            seen = [(game.tip.text.split("] ")[-1], game.tip.now)]
            game.use(pan)
            nobody(game, 0.1 if pan.by_hand else 0.8)
            seen.append((game.tip.text.split("] ")[-1], game.tip.now))
            if pan.by_hand:
                game.use(pan)
                game.use(pan)
            nobody(game, 8)
            seen.append((game.tip.text.split("] ")[-1], game.tip.now))
            with self.subTest(year=year):
                self.assertEqual(words, [word for word, now in seen])
                self.assertEqual([True, year == 1, True], [now for word, now in seen])

    def test_the_first_hints_all_say_the_same(self):
        """The judge wants fish, and Thor starts next to the ribs."""
        game = kitchen(3)
        pump.begin(game)
        nobody(game, 3)
        fish, ribs = game.stoves[:2]
        self.assertEqual(["sablefish"], game.guests[0].wants[:1])
        game.thor.x = ribs.x
        nobody(game, 0.3)
        self.assertEqual(("", fish), (game.tip.text, game.arrow))
        game.fill(ribs, ribs.dish)                     # he makes the ribs anyway
        nobody(game, 0.3)
        self.assertEqual("Make what's in the bubble", game.job[0])
        game.take(ribs)
        nobody(game, 0.3)
        self.assertEqual(("Make what's in the bubble", fish), (game.job[0], game.arrow))
        game.fill(fish, fish.dish)
        game.thor.x = fish.x
        nobody(game, 0.3)
        self.assertEqual("Take it now", game.job[0])
        self.assertIn("Take it", game.tip.text)
        game.take(fish)
        nobody(game, 0.3)
        self.assertEqual(("Now bring it to the window", "", game.guests[0]), (game.job[0], game.tip.text, game.arrow))

    def test_the_card_says_how_much_the_chef_got(self):
        for year in (1, 2, 3, 4):
            for plates in (0, 1, 9):
                game = kitchen(year)
                pump.begin(game)
                nobody(game, 2)
                game.served = 1
                nobody(game, 0.1)
                game.clock = {1: 24, 2: 24, 3: 28, 4: 28}[year] - 0.01
                while not (game.last_guest and game.last_guest.bubble):
                    nobody(game, 0.1)
                chef, ends = game.last_guest, []
                dishes = list(chef.wants)
                game.finish = lambda title, text, tip: ends.append(text)
                for dish in dishes[:plates]:
                    game.carry([minigame.Actor(dish, 320, 302, since=game.time, says=None)])
                    game.thor.x = 320
                    nobody(game, 0.3)
                if game.clock:
                    game.clock = 0.2
                nobody(game, 1)
                self.assertFalse(chef.wants and chef.bubble, "the big words are there now")
                nobody(game, 5)
                want = ("and {host}." if plates == 9 else "{host} got %d of %d dishes." % (plates, len(dishes)) if plates else
                        "{host} didn't get anything.")
                with self.subTest(year=year, plates=plates):
                    self.assertIn(want, ends[0])

    def test_every_plate_pays_right_away_and_nothing_burns_that_nobody_wants_yet(self):
        game = kitchen(3)
        pump.begin(game)
        nobody(game, 3)
        fish, ribs = game.stoves[:2]
        game.fill(ribs, ribs.dish)
        game.fill(fish, fish.dish)
        nobody(game, 5)
        self.assertEqual(0, ribs.cooked)
        self.assertGreater(fish.cooked, 0)
        game.take(fish)
        game.thor.x = game.guests[0].x
        nobody(game, 0.2)
        self.assertGreater(game.score, 0)

    def test_he_never_carries_more_of_something_than_anybody_wants(self):
        game = kitchen(3)
        pump.begin(game)
        nobody(game, 3)
        for i in range(4):
            game.fill(game.stoves[1], "ribs")
            game.take(game.stoves[1])
        self.assertEqual(["ribs"] * 3, [plate.picture for plate in game.thor.carrying])

    def test_everything_it_shows_is_in_paint_txt_and_nothing_else(self):
        pump.load("culinary-arts")
        used = {"mess"}
        with open(os.path.join(ISLE, "days.py"), encoding="utf-8") as f:
            later = re.findall(r'k\.put\("(.+?)"\)', f.read())
        for rows in list(__import__("menu").WORKTOP.values()) + [later]:
            for row in rows:
                x, picture, dish = row.split()
                used |= {picture, dish, "raw_" + dish}
        with open(os.path.join(ISLE, "paint.txt"), encoding="utf-8") as f:
            self.assertEqual(used, set(manifest.things_in(f.read())))


if __name__ == "__main__":
    unittest.main()
