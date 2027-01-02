"""Business & Marketing: how long a year takes, that it always ends, and that everything in it gets painted.

Who gets how many stars is in tests/test_lazy.py, and python tools/lazy.py business prints it.
"""
import json
import os
import random
import runpy
import unittest

import minigame
from tests import pump
from tools import lazy, manifest, people

ISLE = next(os.path.join(r, "business") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "business")))
GAMES = {1: ("chips", "Chips"), 2: ("ladder", "Ladder"), 3: ("boats", "Boats"), 4: ("lot", "Lot")}


def player(who, n=0):
    """One of the three people who try, and how they play here."""
    pump.load("business")
    return people.PEOPLE[who](n, runpy.run_path(os.path.join(lazy.PLAYS, "business.py"))["plays"])


def street(year, seed=1):
    pump.load("business")
    random.seed(seed)
    name, game = GAMES[year]
    return getattr(__import__(name), game)(year)


def step(game, **keys):
    minigame._step(game, dict({"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}, **keys))


class Business(unittest.TestCase):
    def test_it_takes_as_long_as_it_should(self):
        """Never less than a minute and a half, and never much more than two."""
        for year, least, most in ((1, 90, 125), (2, 100, 145), (3, 98, 130), (4, 98, 125)):
            for n, who in enumerate(people.PEOPLE):
                with self.subTest(year=year, who=who):
                    me, game = player(who, n), street(year)
                    lazy.play(game, me)
                    self.assertTrue(game.over)
                    self.assertTrue(least <= game.time <= most, game.time)
                    self.assertEqual(2, len(game._end["lines"]))

    def test_nothing_happens_before_he_does_something(self):
        for year in GAMES:
            with self.subTest(year=year):
                game = street(year)
                pump.begin(game)
                score = game.score
                for i in range(40 * 60):
                    step(game)
                self.assertFalse(game.over)
                self.assertIsNone(game.clock)
                self.assertEqual(score, game.score)

    def test_space_as_fast_as_he_can_loses_none_of_the_first_five_bags(self):
        game = street(1)
        pump.begin(game)
        for i in range(25 * 60):
            step(game, e=[pump.press("space")] if i % 15 == 0 else [])
            if game.stock is None or not game.stock and not game.out:
                break
        self.assertFalse(game.stock)
        self.assertEqual(0, game.eaten)

    def test_two_bags_too_many_in_a_row_and_he_hears_how_to_do_it(self):
        game = street(1)
        pump.begin(game)
        game.clock, game.quiet, game.stock = 60, 0, None
        heard = []
        game.news = lambda title, *more: heard.append(title)
        for i in range(2):
            game.arm = [minigame.Actor("chips", 100, 200, row=1, to=None, flies=False, pays=1)]
            list(game.lets_go(game.arm))
        self.assertEqual(["One bag for each person"], heard)

    def test_it_ends_when_he_stops_playing(self):
        """Somebody who gets the first one right and then goes to eat lunch comes back to a closed store."""
        for year in GAMES:
            with self.subTest(year=year):
                me, game = player("good"), street(year)
                pump.begin(game)
                while game.clock is None:
                    now = game.time
                    events = me.do(game, now)
                    held = [key for key, till in me.down.items() if till > now and key != "mouse"]
                    step(game, h=held, m=(("right" in held) - ("left" in held), ("down" in held) - ("up" in held)), e=events, n=me.tick)
                    self.assertLess(game.time, 30)
                began = game.time
                while not game.over and game.time < began + 150:
                    step(game)
                self.assertTrue(game.over)
                self.assertEqual(0, game.stars)

    def test_the_line_on_top_sends_him_the_right_way(self):
        """In year 4 somebody who only does what the line and the arrow say always gets a star, and the hoodie never hangs over a roof that isn't there."""
        for n, who in enumerate(("slow", "slow", "normal", "normal", "good", "good")):
            with self.subTest(who=who, n=n):
                me, game = player(who, n), street(4, n + 7)
                me.obeys = True
                comes = game.hoodie_comes

                def looks():
                    self.assertTrue(game.upstairs_done())
                    yield from comes()

                game.hoodie_comes = looks
                lazy.play(game, me)
                self.assertGreaterEqual(game.stars, 1)

    def test_he_sees_the_key_for_everything_on_the_pier(self):
        """Year 1: hold, let go, pay, another counter and the money each have a key over his head while he's new."""
        for lost in (0, 2):
            seen = set()
            for n, who in enumerate(("slow", "normal")):
                me, game = player(who, 2 * n), street(1, n)
                game.lost_rounds = lost

                def look(dt, game=game, update=game.update):
                    update(dt)
                    if game.tip.alpha:
                        seen.add(game.tip.text)

                game.update = look
                lazy.play(game, me)
            for text in ("[space] Slide", "[space] Hold", "[space] Let go", "[space] Pay $5", "[down] New counter", "[up] New counter", "[up] Money"):
                self.assertIn(text, seen)

    def test_holding_a_moment_too_long_costs_no_bag(self):
        """Year 1: when everybody in the line has one he has most of a second to let go."""
        game = street(1)
        pump.begin(game)
        step(game)
        game.first, game.stock = None, None
        for i in range(2):
            game.comes(1, "chips", 300 + 36 * i)
        many = len(game.waiting(1))
        step(game, h=("space",), e=[("press", "space")])
        bags = []
        for i in range(100):
            step(game, h=("space",))
            bags.append(len(game.arm))
        self.assertEqual(many, bags[45])
        self.assertGreater(bags[-1], many)

    def test_the_store_shows_every_key(self):
        """Year 2: climb, roll, take, drop, and where a crate goes."""
        seen = set()
        for n, who in enumerate(("slow", "normal")):
            me, game = player(who, 2 * n), street(2, n)

            def look(dt, game=game, update=game.update):
                update(dt)
                if game.tip.alpha:
                    seen.add(game.tip.text)

            game.update = look
            lazy.play(game, me)
        for text in ("[up] Climb", "[left] Roll", "[right] Roll", "[space] Take it", "[space] Drop it", "[space] Put it here"):
            self.assertIn(text, seen)

    def test_the_boats_show_every_key(self):
        """Year 3: where to run, when to hold, when to let go, and who wants to be picked up."""
        for lost in (0, 2):
            seen = set()
            for n, who in enumerate(("slow", "normal")):
                me, game = player(who, 2 * n), street(3, n)
                game.lost_rounds = lost

                def look(dt, game=game, update=game.update):
                    update(dt)
                    if game.tip.alpha:
                        seen.add(game.tip.text)

                game.update = look
                lazy.play(game, me)
            for text in ("[space] Hold", "[space] Let go", "[right] Run here", "[left] Run here", "[right] Pick up"):
                self.assertIn(text, seen)

    def test_the_light_waits_on_the_boat_and_waits_longer_after_a_lost_round(self):
        """Year 3: a beginner needs a second to see it and let go."""
        lit = []
        for lost in (0, 1, 2):
            game = street(3)
            game.lost_rounds = lost
            pump.begin(game)
            step(game)
            game.thrown = 1                            # the very first time it stays there until he lets go
            game.served = 1
            for i in range(120):
                step(game)
            step(game, h=("space",), e=[("press", "space")])
            many = 0
            for i in range(200):
                step(game, h=("space",))
                many += game.boats[0].lit
            lit.append(many)
        self.assertGreater(lit[0], 70)
        self.assertGreater(lit[1], lit[0])
        self.assertGreater(lit[2], lit[1])

    def test_hitting_space_all_the_time_throws_nobody(self):
        """Year 3: a short press keeps him up there and says so. Held until the boat lights up, he flies."""
        game = street(3)
        pump.begin(game)
        step(game)
        game.thrown = game.served = 1
        for i in range(120):
            step(game)
        step(game, h=("space",), e=[("press", "space")])
        for i in range(12):
            step(game, h=("space",))
            self.assertFalse(game.boats[0].lit)
        step(game)
        self.assertEqual((1, 1), (len(game.tower), game.thrown))
        while not game.boats[0].lit:
            step(game, h=("space",))
        step(game)
        self.assertEqual((0, 2), (len(game.tower), game.thrown))
        self.assertEqual(0, game.fell)

    def test_the_arrow_for_deca_never_hangs_on_the_key(self):
        """Year 3: both belong to the same boat, so only one of them is there. And the line says who she is."""
        me, game = player("slow", 2), street(3, 2)
        both, lines, update, call = [], [], game.update, game.call
        game.call = lambda text=None, *more: lines.append(text) or call(text, *more)

        def look(dt):
            update(dt)
            if game.judge:
                both.append(game.shows is not None and game.tip.alpha > 0 and game.tip.who is game.shows)

        game.update = look
        lazy.play(game, me)
        self.assertTrue(both)
        self.assertFalse(any(both))
        self.assertIn("Throw somebody where the woman stops", lines)

    def test_deca_gives_a_certificate_when_somebody_is_on_every_boat(self):
        game = street(3)
        pump.begin(game)
        step(game)
        game.boats[0].crew = [pump.minigame.Actor("girl-curls", 90, 240, works=False, waits=False, boat=game.boats[0])]
        game.run(game.inspection())
        for i in range(60 * 22):
            step(game)
        self.assertEqual(3, game.checked)
        self.assertEqual("certificate", game.boats[0].paper.picture)
        self.assertGreaterEqual(game.score, 85)

    def test_he_gets_slower_below_the_boat_he_has_to_throw_to(self):
        """Year 3: whoever lets the arrow key go late still stands below it."""
        ways = []
        for lost in (0, 2):
            game = street(3)
            game.lost_rounds = lost
            pump.begin(game)
            step(game)
            for i in range(18):
                step(game, h=("right",), m=(1, 0))
            ways.append(game.thor.x - 112)
        self.assertLess(ways[0], 55)
        self.assertLess(ways[1], ways[0])

    def test_the_first_two_falls_cost_nothing(self):
        """Year 3: after that somebody has to pay for the cocoa, and it says so."""
        game = street(3)
        pump.begin(game)
        step(game)
        game.score, money = 50, []
        for i in range(3):
            warm = game.warms_up(game.crew[0], "Brrr", 1)
            next(warm)
            money.append(game.score)
        self.assertEqual([50, 50, 46], money)

    def test_a_wrong_key_in_the_store_costs_nothing_the_first_time(self):
        """Year 2: he keeps what he has and hears what was off. Only the second one in a row falls down."""
        game = street(2)
        pump.begin(game)
        step(game)
        game.takes(game.shelf[5, 2])
        game.ladder.x, game.score, game.clock = 348, 50, 50
        step(game, e=[("press", "space")])
        self.assertEqual((1, 50), (len(game.arm), game.score))
        step(game, e=[("press", "space")])
        self.assertEqual(0, len(game.arm))
        for i in range(3):
            game.takes(game.shelf[5, 2])
        game.wrong = -9
        game.takes(game.shelf[0, 0])
        self.assertEqual(3, len(game.arm))

    def test_a_click_on_the_arrow_is_enough_in_the_store(self):
        """Year 2: whoever plays with the mouse and only ever clicks the arrow sells something."""
        game = street(2)
        pump.begin(game)
        for i in range(60 * 40):
            if i % 50 == 20 and game.arrow:
                it, top, _ = game.arrow
                game.click(it.x, top - 20, None)
            elif i % 50 == 20 and not game.errand:
                step(game, e=[("press", "space")])
            step(game)
        self.assertGreater(game.count, 3)

    def test_the_lot_shows_the_arrow_key_to_the_plan(self):
        game = street(4)
        pump.begin(game)
        for i in range(60):
            step(game)
        self.assertEqual("[up] Steer", game.steer.text)
        self.assertEqual(0, game.parts["front"].paid)
        while game.ring.y > 240:
            step(game, h=("up",), m=(0, -1))
        for i in range(60):
            step(game)
        self.assertEqual("", game.steer.text)
        self.assertGreater(game.parts["front"].paid, 0)

    def test_nobody_gets_stuck_on_the_first_part_of_the_plan(self):
        """One press next to it and then nothing. The ring goes over to what's missing by itself, and the clock starts."""
        game = street(4)
        pump.begin(game)
        for i in range(20):
            step(game, h=("up",), m=(0, -1))
        for i in range(60 * 90):
            step(game)
        self.assertTrue(game.parts["front"].done)
        self.assertIsNotNone(game.clock)

    def test_the_pig_has_something_for_the_storm(self):
        game = street(4)
        pump.begin(game)
        game.inside = 0
        game.run(game.storm())
        step(game)
        self.assertGreater(game.inside, 20)

    def night(self, now):
        """The lot with its front, a clock, an empty pig and nobody in line."""
        game = street(4)
        game.play = lambda: iter(())                   # only this one moment of the night
        pump.begin(game)
        game.touched = True
        for bit in game.parts["front"].bits:
            game.pays(game.parts["front"], bit, bit.cost)
        game.clock, game.sold, game.inside = game.day - now, 1, 0
        return game

    def test_somebody_comes_through_the_storm_when_the_pig_is_empty(self):
        """So the line on top can say to sew a hoodie, and that really helps."""
        game = self.night(66)
        game.parts["beams"].shown, game.sheets, game.wet = True, [game.night], game.warm
        game.run(game.customers())
        game.ring.x, game.ring.y = 330, 288
        for i in range(60 * 3):
            game.inside = 0
            step(game)
        self.assertEqual(1, len(game.queue))
        self.assertEqual("machine", game.asked)
        game.ring.x, game.ring.y = 182, 214
        for i in range(60 * 6):
            step(game)
        self.assertGreater(game.sold, 1)

    def test_with_an_empty_pig_the_rent_can_wait_for_a_hoodie(self):
        game = self.night(26)
        game.run(game.rent(30))
        for i in range(60 * 4):
            game.inside = 0
            step(game)
        self.assertEqual("machine", game.asked)
        game.inside = 40
        for i in range(30):
            step(game)
        self.assertEqual("bag", game.asked)

    def test_tapping_space_gives_the_pig_hiccups_and_holding_it_does_not(self):
        for long, hiccups in ((6, True), (48, False)):
            game, had = self.night(20), False
            for i in range(60 * 5):
                game.inside = 40
                step(game, h=("space",) if i % (long + 12) < long else ())
                had = had or game.hiccups > 0
            self.assertEqual(hiccups, had)

    def test_the_first_part_alone_is_never_a_star(self):
        for lost in (1, 2, 3):
            game = street(4)
            game._easier(lost)
            pump.begin(game)
            self.assertGreater(game.goals[0], 1)

    def test_the_lights_go_when_the_second_floor_goes(self):
        """The wind takes the second floor, and no window that's lit already stays in the air."""
        game = street(4)
        pump.begin(game)
        for name in ("front", "awning", "sign", "upstairs"):
            for bit in game.parts[name].bits:
                game.pays(game.parts[name], bit, bit.cost - bit.paid)
        up, lamps = game.parts["upstairs"], game.parts["lamps"]
        self.assertTrue(up.done and not lamps.done)
        for bit in lamps.bits[:3]:
            game.pays(lamps, bit, bit.cost)
        self.assertEqual(3, len([bit for bit in lamps.bits if bit.actor]))
        was = up.cost
        game.loses(up, "The wind took your %s")
        self.assertEqual([], [bit for bit in lamps.bits if bit.actor or bit.paid])
        self.assertEqual((False, 0, was / 2), (up.done, up.paid, up.cost))

    def test_the_keys_are_as_good_as_the_mouse(self):
        parts = [0, 0]
        for n in range(6):
            me, game = player("good", n), street(4, n + 30)
            lazy.play(game, me)
            parts[n % 2] += game.score
        self.assertLessEqual(abs(parts[0] - parts[1]), 3)

    def test_nobody_is_there_twice_and_everybody_and_everything_has_a_picture(self):
        with open(os.path.join(ISLE, "paint.txt"), encoding="utf-8") as f:
            painted = set(manifest.things_in(f.read()))
        with open("pictures.json", encoding="utf-8") as f:
            have = json.load(f)
        shown = set()
        for year in GAMES:
            for n, who in enumerate(people.PEOPLE):
                me, game, wrong = player(who, n), street(year, n), set()

                def look(dt, update=game.update):
                    update(dt)
                    pictures = [a.picture for a in game._all if a.picture]
                    shown.update(pictures)
                    wrong.update(name for name in pictures if name in have["people"] and pictures.count(name) > 1)

                game.update = look
                lazy.play(game, me)
                with self.subTest(year=year, who=who):
                    self.assertEqual(set(), wrong)
        self.assertEqual(set(), shown - painted - set(pump.minigame._names) - set(have["things"]) - set(have["people"]) - {"thor"}, "these need a picture")
        # only somebody who gets to all three boats in time sees that one, and it has its own test
        self.assertEqual(set(), painted - shown - {"certificate"}, "nobody ever sees these")
        self.assertEqual(set(), painted & (set(have["things"]) | set(have["people"])), "there's a picture with that name already")


if __name__ == "__main__":
    unittest.main()
