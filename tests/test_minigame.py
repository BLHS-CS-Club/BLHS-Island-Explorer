"""Checks the words of minigame.py that games of more than one island use."""
import math
import random
import re
import unittest

import minigame
from minigame import STEP, Actor, Ball, Board, Box, Button, Game, Key, Line, KeyPlate, Words
from tests import pump
from tools import manifest

IDLE = {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}


class Empty(Game):
    """A game with nothing in it, to put things into."""


def play(game, seconds, **keys):
    """Goes on for that long, and gives back everything the screen gets to hear."""
    return [minigame._step(game, dict(IDLE, **keys)) for _ in range(round(seconds * 60))]


class ARoundHeLost(unittest.TestCase):
    """The next one is easier, also when he plays it again right on the sign with his points."""

    class Points(Game):
        goals = (100, 200, 300)

    def after(self, game, score, do="again"):
        game.score = score
        game.finish()
        return minigame._answer(game, {"do": do})[0]

    def begin(self, **settings):
        minigame._forget()
        return minigame._answer(self.Points(**settings), {"do": "begin", "names": []})[0]

    def test_the_first_star_gets_cheaper_and_the_others_do_not(self):
        game = self.begin()
        seen = [game.goals]
        for n in range(3):
            game = self.after(game, 10)
            seen.append(game.goals)
        self.assertEqual(seen, [(100, 200, 300), (80, 200, 300), (60, 200, 300), (60, 200, 300)])

    def test_every_lost_round_counts_and_a_better_one_before_it_does_not_hide_it(self):
        game = self.after(self.after(self.begin(), 50), 20)
        game.score = 10
        game.finish()
        best = minigame._best(game)
        self.assertEqual((best.score, best._lost), (50, 3))

    def test_a_round_he_walks_out_of_is_not_a_lost_one(self):
        game = self.after(self.begin(), 50)
        self.assertEqual(minigame._best(game)._lost, 1)

    def test_nothing_gets_easier_once_he_has_a_star(self):
        game = self.after(self.begin(), 150)
        self.assertEqual((game.lost_rounds, game.goals), (0, (100, 200, 300)))

    def test_small_goals_stay_whole_numbers_and_things_to_do_stay_as_they_are(self):
        game = self.after(self.begin(goals=(3, 5, 7)), 1)
        self.assertEqual(game.goals, (2, 5, 7))
        game = self.after(self.begin(goals=(1, 2, 3)), 0)
        self.assertEqual(game.goals, (1, 2, 3))


class HisName(unittest.TestCase):
    class Photo(Game):
        def start(self):
            self.says = "Photo by " + self.name

    def tearDown(self):
        Game.name = "Thor"

    def begin(self, **more):
        minigame._forget()
        return minigame._answer(self.Photo(), dict({"do": "begin", "names": []}, **more))[0].says

    def test_a_game_knows_what_he_is_called(self):
        self.assertEqual(self.begin(player="Maya"), "Photo by Maya")

    def test_somebody_without_a_name_is_thor(self):
        self.assertEqual(self.begin(), "Photo by Thor")
        self.assertEqual(self.begin(player=""), "Photo by Thor")


class ANameThatIsNotThere(unittest.TestCase):
    """It stops a game here just like in the browser."""

    def test_every_kind_of_name(self):
        class Song(Game):
            instruments = "trumpet"

            def start(self):
                self.apple = Actor("apple", 100, 100)

        for do, said in ((lambda game: game.sound("wind"), "there is no sound called 'wind'"),
                         (lambda game: game.note("H4"), "there is no note called 'H4'"),
                         (lambda game: game.drum("kick"), "there is no instrument called 'kick'"),
                         (lambda game: game.drum("snare"), 'instruments = "trumpet snare"'),
                         (lambda game: game.apple.say(None, 2, "aple"), "there is no picture called 'aple'"),
                         (lambda game: setattr(game.apple, "holds", "aple"), "there is no picture called 'aple'"),
                         (lambda game: setattr(game.apple, "picture", "aple"), "there is no picture called 'aple'")):
            with self.subTest(said=said):
                minigame._forget()
                game = pump.begin(Song())
                with self.assertRaisesRegex((NameError, ValueError), said):
                    do(game)
                    minigame._step(game, IDLE)
        for field, name, said in (("instruments", "kick", "instrument called 'kick'"), ("backs", [("hils", -42, 1)], "picture called 'hils'")):
            with self.subTest(said=said), self.assertRaisesRegex(NameError, said):
                pump.begin(type("Wrong", (Song,), {field: name})())


class WhatAGameSoundsLike(unittest.TestCase):
    class Hoops(Game):
        sounds_like = {1: "gym", 3: "stadium"}

        def start(self):
            self.ball = Actor("ball", 100.4, 200)
            self.friend = Actor("duck", 600, 200)

    def heard(self, do):
        minigame._forget()
        game = pump.begin(self.Hoops())
        game._shows = []
        do(game)
        return [row[1:] for row in game._shows if row[0] == "sound"]

    def test_a_sound_comes_from_where_it_happens(self):
        self.assertEqual(self.heard(lambda game: game.ball.sound("net")), [("net", 100)])
        self.assertEqual(self.heard(lambda game: game.sound("net", at=game.ball)), [("net", 100)])
        self.assertEqual(self.heard(lambda game: game.sound("net", at=(320, 40))), [("net", 320)])
        self.assertEqual(self.heard(lambda game: game.sound("net")), [("net",)])
        self.assertEqual(self.heard(lambda game: (game.good(game.friend), game.good())), [("right", 600), ("right",)])
        self.assertEqual(self.heard(lambda game: game.bad(game.friend, "Missed")), [("wrong", 600)])
        self.assertEqual(self.heard(lambda game: game.friend.thump()), [("drop", 600)])

    def test_a_wrong_name_stops_it_there_too(self):
        with self.assertRaisesRegex(NameError, "there is no sound called 'nett'. There is: net"):
            self.heard(lambda game: game.ball.sound("nett"))

    def test_the_place_goes_along_in_the_card_and_can_change_every_year(self):
        self.assertEqual([self.Hoops(year)._card()["sounds_like"] for year in (1, 2, 3, 4)], ["gym", "gym", "stadium", "stadium"])
        self.assertIsNone(Game()._card()["sounds_like"])


class InstrumentsAreForMusic(unittest.TestCase):
    """The engine says in its first message which ones a game may play, and most games may play none."""

    def begin(self, plays, instruments="", **more):
        minigame._forget()
        game = type("Song", (Game,), {"instruments": instruments})()
        told = {"do": "begin", "names": [], "instruments": manifest.LISTS["instrument"], "sounds": manifest.sounds({}), "plays": plays}
        return minigame._answer(game, dict(told, **more))[0]

    def tearDown(self):
        minigame._forget()

    def test_somebody_who_plays_one_reads_what_to_do_instead(self):
        with self.assertRaises(NameError) as no:
            self.begin([], "xylophone")
        said = str(no.exception)
        self.assertTrue(said.startswith("xylophone is an instrument, and a game only plays recordings of real things."), said)
        self.assertEqual(said.count("self.sound("), 3, said)
        for do in (lambda game: game.note("C4"), lambda game: game.drum("snare"), lambda game: game.voice("aah"), lambda game: game.music({"tuba": "C2"})):
            with self.assertRaisesRegex(NameError, "a game only plays recordings of real things"):
                do(self.begin([]))

    def test_it_only_names_sounds_that_are_there(self):
        for name in manifest.LISTS["instrument"]:
            with self.subTest(instrument=name), self.assertRaises(NameError) as no:
                self.begin([], name)
            said = str(no.exception)
            names = re.findall(r'self\.sound\("(\w+)"\)', said)
            self.assertEqual(len(set(names)), 0 if "self.cheer()" in said else 3, said)
            self.assertLessEqual(set(names), set(manifest.sounds({})), said)
            self.assertNotRegex(said, "[-\u2013\u2014](?!soft|drum|short|swell)")
        with self.assertRaisesRegex(NameError, r'Three that could fit: self\.sound\("bell"\)\.'):
            self.begin([], "tuba", sounds=["bell", "tap"])

    def test_people_clap_by_themselves(self):
        with self.assertRaisesRegex(NameError, r"applause is people who clap.*self\.cheer\(\)"):
            self.begin([]).drum("applause")

    def test_a_dance_keeps_its_drums(self):
        drums = ["snare", "bass-drum"]
        self.begin(drums, "snare bass-drum").drum("snare")
        with self.assertRaisesRegex(NameError, "trumpet is an instrument.*the drums you dance to: bass-drum, snare\\."):
            self.begin(drums, "snare trumpet")

    def test_music_has_all_of_them(self):
        self.begin(manifest.LISTS["instrument"], "trumpet").note("C4")

    def test_a_name_that_is_no_instrument_at_all(self):
        with self.assertRaisesRegex(NameError, "there is no instrument called 'kick'. There is: bass-drum, snare$"):
            self.begin(["snare", "bass-drum"], "kick")
        # and where there are none, nobody has to guess which ones there would be
        with self.assertRaisesRegex(NameError, r"""recordings of real things.*fit: self\.sound\("kick"\), self""") as no:
            self.begin([]).drum("kick")
        self.assertEqual(str(no.exception).count("self.sound("), 3)


class WhatChangesEveryYear(unittest.TestCase):
    class Throws(Game):
        controls = {1: [("space", "throw")], 3: [("space", "throw"), ("arrows", "aim")]}

    def test_the_keys_on_the_start_sign(self):
        for year, keys in ((1, ["space"]), (2, ["space"]), (3, ["space", "arrows"]), (4, ["space", "arrows"])):
            self.assertEqual([key for key, does in self.Throws(year)._card()["controls"]], keys)


class SomethingThatGoesAway(unittest.TestCase):
    """A story that waits for a thing goes on when somebody takes that thing off the screen."""
    TAKES_A_WHILE = {
        "glide": lambda a: a.glide(500, 200, 2), "go_to": lambda a: a.go_to(500, 200), "toss": lambda a: a.toss(500, 200, 2),
        "race": lambda a: a.race(500, 2), "fly_into": lambda a: a.fly_into(Actor("chest", 500, 200), 2), "turn": lambda a: a.turn(90, 2),
        "grow": lambda a: a.grow(3, 2), "play": lambda a: a.play("wave", 2), "waits": lambda a: a.waits(2),
    }

    def setUp(self):
        minigame._forget()
        self.game = pump.begin(Empty())
        minigame._moves["fish-wave"] = 6
        self.told = []

    def tearDown(self):
        del minigame._moves["fish-wave"]

    def tells(self, thing, way):
        def story():
            self.told.append((yield way(thing)))
        self.game.run(story())

    def test_whoever_waits_for_it_goes_on(self):
        for name, way in self.TAKES_A_WHILE.items():
            with self.subTest(name):
                self.told = []
                fish = Actor("fish", 100, 200)
                self.tells(fish, way)
                play(self.game, 0.5)
                self.assertEqual(len(self.told), 0)
                fish.remove()
                play(self.game, 0.1)
                self.assertEqual(len(self.told), 1)

    def test_something_that_is_gone_already_goes_nowhere(self):
        for name, way in self.TAKES_A_WHILE.items():
            with self.subTest(name):
                self.told = []
                fish = Actor("fish", 100, 200)
                fish.remove()
                self.tells(fish, way)
                play(self.game, 0.1)
                self.assertEqual(len(self.told), 1)

    def test_a_trip_that_somebody_looks_at_himself_is_over_too(self):
        fish = Actor("fish", 100, 200)
        trips = [fish.turn(90, 2), fish.glide(500, 200, 2)]
        fish.remove()
        self.assertTrue(all(trip.over for trip in trips))

    def test_somebody_who_was_served_and_leaves_right_away_was_served(self):
        for bar, served in ((None, True), (0.5, False)):
            self.told = []
            cat = Actor("cat", 100, 200)
            self.tells(cat, self.TAKES_A_WHILE["waits"])
            play(self.game, 0.1)
            cat.bar = bar
            cat.remove()
            play(self.game, 0.1)
            self.assertEqual(self.told, [served])

    def test_what_nobody_takes_away_still_takes_its_time(self):
        fish = Actor("fish", 100, 200)
        self.tells(fish, self.TAKES_A_WHILE["glide"])
        play(self.game, 1.9)
        self.assertEqual(len(self.told), 0)
        play(self.game, 0.2)
        self.assertEqual((len(self.told), fish.x), (1, 500))


class HisHand(unittest.TestCase):
    """Something that goes with the arrow keys or after the mouse."""

    def setUp(self):
        minigame._forget()
        self.game = pump.begin(Empty())
        self.net = Actor("fish", 300, 200)

    def moves(self, seconds, *area, **keys):
        def update(dt):
            self.net.steer(120, *area)
        self.game.update = update
        play(self.game, seconds, **keys)
        return round(self.net.x), round(self.net.y)

    def test_it_goes_with_whatever_he_used_last(self):
        there = {"p": (100, 200, False)}
        self.assertEqual(self.moves(0.5, **there), (300, 200))          # the mouse lay there already when it started
        self.assertEqual(self.moves(0.5, p=(101, 200, False)), (240, 200))
        self.assertEqual(self.moves(0.5, m=(1, 0), p=(101, 200, False)), (300, 200))
        self.assertEqual(self.moves(0.5, p=(101, 200, False)), (300, 200))
        self.assertEqual(self.moves(3, p=(420, 260, False)), (420, 260))

    def test_it_stays_where_it_may_go(self):
        line = (280, 200, 340, 200)
        self.assertEqual(self.moves(2, line, m=(1, 1)), (340, 200))
        self.moves(0.1, line)
        self.assertEqual(self.moves(2, line, p=(0, 0, False)), (280, 200))
        self.assertEqual(self.moves(9, m=(-1, -1)), (0, 0))

    def test_only_a_mouse_that_moves_counts_when_the_view_goes_on(self):
        self.moves(0.1, p=(320, 200, False))
        for step in range(30):
            self.game.camera += 5
            self.moves(1 / 60, p=(320 + self.game.camera, 200, False))
            self.assertFalse(self.game.mouse_moved)
        # the screen also says where it is on the glass, because there the view gets to its place a little later
        self.moves(1 / 60, p=(480, 200, False, 330, 200))
        self.assertTrue(self.game.mouse_moved)
        self.moves(1 / 60, p=(485, 200, False, 330, 200))
        self.assertFalse(self.game.mouse_moved)


class WaitingWithoutLambda(unittest.TestCase):
    def test_it_says_so_on_the_line_that_waits(self):
        minigame._forget()
        game = pump.begin(Empty())
        with self.assertRaisesRegex(TypeError, "put lambda: in front"):
            game.until(game.score > 3)


class AKeyThatDoesNothing(unittest.TestCase):
    def test_the_letters_that_are_arrow_keys_say_so(self):
        minigame._forget()
        pump.begin(Empty())
        for makes in (lambda: Button("Wave", 100, 200, "w"), lambda: Key("D", 100, 200)):
            with self.assertRaisesRegex(ValueError, "already counts as an arrow key"):
                makes()
        self.assertEqual((Button("Wave", 100, 200, "e").key, Button("Wave", 100, 200).key), ("e", None))


class ABall(unittest.TestCase):
    def setUp(self):
        minigame._forget()
        self.game = pump.begin(Empty())
        self.landed = []

    def ball(self, *at, **settings):
        return Ball("ball", *at, lands=lambda ball: self.landed.append((round(self.game.time, 2), round(ball.x), round(ball.y))), **settings)

    def test_it_comes_down_where_and_when_it_was_sent(self):
        ball = self.ball(100, 262, 40)
        ball.send(500, 250, 1.5)
        seconds, x, y = ball.comes_down()
        self.assertAlmostEqual(seconds, 1.5, 5)
        self.assertEqual((round(x), round(y)), (500, 250))
        play(self.game, 1.6)
        (when, x, y), = self.landed
        self.assertAlmostEqual(when, 1.5, delta=0.03)
        self.assertAlmostEqual(x, 500, delta=6)
        self.assertEqual(y, 250)

    def test_it_says_beforehand_where_it_will_be(self):
        for curl in (0, 60, -90):
            ball = self.ball(100, 262, curl=curl)
            ball.send(400, 262, 1.2)
            at, high, (soon, x, y) = ball.later(0.5), ball.high_at(x=300), ball.comes_down(50)
            over = None
            for n in range(72):
                play(self.game, STEP)
                if n == 29:
                    self.assertAlmostEqual(ball.x, at[0], delta=1.5)
                    self.assertAlmostEqual(ball.z, at[2], delta=3)
                if over is None and ball.x >= 300:
                    over = ball.z
                if n == round(soon * 60) - 1:
                    self.assertAlmostEqual(ball.z, 50, delta=5)
                    self.assertAlmostEqual(ball.x, x, delta=5)
            self.assertAlmostEqual(over, high, delta=8)

    def test_it_bounces_lower_every_time_and_rolls_until_it_lies_still(self):
        ball, tops, top = self.ball(100, 262), [], 0
        ball.send(300, 262, 1)
        for _ in range(60 * 8):
            play(self.game, STEP)
            top = max(top, ball.z)
            if not ball.z and top:
                tops.append(top)
                top = 0
        self.assertGreater(len(tops), 2)
        self.assertEqual(tops, sorted(tops, reverse=True))
        self.assertEqual(len(self.landed), len(tops))
        self.assertGreater(ball.x, self.landed[-1][1])
        self.assertEqual((ball.flies, ball.vx, ball.vy, ball.vz, ball.z), (False, 0, 0, 0, 0))

    def test_it_starts_from_wherever_it_was_put(self):
        ball = self.ball(100, 262)
        ball.toss(200, 262, 0.2)
        play(self.game, 0.3)
        ball.x += 20
        ball.send(400, 262, 1)
        play(self.game, STEP)
        self.assertAlmostEqual(ball.x, 220 + 180 / 60, delta=0.1)
        ball.put(50, 200, 30)
        play(self.game, 0.5)
        self.assertEqual((ball.x, ball.y, ball.z), (50, 200, 30))

    def test_catching_it_or_moving_it_ends_the_flight(self):
        for ends in (lambda ball: Actor("thor", 200, 262).lift(ball), lambda ball: ball.glide(150, 262, 0.3), lambda ball: ball.stop()):
            ball = self.ball(100, 262)
            ball.send(500, 262, 1.5)
            play(self.game, 0.4)
            ends(ball)
            high = ball.z
            play(self.game, 0.5)
            self.assertEqual((ball.flies, ball.vx, ball.vz, ball.z), (False, 0, 0, high))
        self.assertEqual(self.landed, [])

    def test_a_field_you_look_into(self):
        # half as big at the far end of the court
        ball = self.ball(0, 0, 20, view=lambda x, y: (320 + x * (1 - y / 200), 260 - y, 1 - y / 200), scale=2)
        self.assertEqual((ball.x, ball.y, ball.z, ball.scale), (320, 260, 20, 2))
        ball.send(80, 100, 1)
        play(self.game, 1.05)
        self.assertAlmostEqual(ball.px, 80, delta=8)
        self.assertAlmostEqual(ball.x, 360, delta=5)
        self.assertAlmostEqual(ball.y, 160, delta=6)
        self.assertAlmostEqual(ball.scale, 1, delta=0.1)
        self.assertEqual(len(self.landed), 1)


class TheKeyNextToHim(unittest.TestCase):
    """show_key() shows a key until he knows it, and somebody with a mouse never presses one."""

    class Dig(Game):
        controls = [("space", "dig"), ("click", "digs too")]
        dug = 0

        def start(self):
            self.thor = Actor("thor", 100, 200)
            self.show_key("space")

        def click(self, x, y, thing):
            if x < 300:
                self.dug += 1

    def begin(self, game):
        minigame._forget()
        game = pump.begin(game)
        play(game, 0.1)
        self.assertTrue(self.shown(game))
        return game

    def shown(self, game):
        return [a.key for a in game._all if isinstance(a, Key)]

    def click(self, game, x, y, *things):
        play(game, 1 / 60, e=[("click", x, y, [t._id for t in things])])
        play(game, 0.1)

    def test_the_key_itself(self):
        game = self.begin(self.Dig())
        play(game, 1 / 60, e=[("press", "left")])
        self.assertTrue(self.shown(game))
        play(game, 1 / 60, e=[("press", "space")])
        play(game, 0.1)
        self.assertFalse(self.shown(game))

    def test_a_click_that_does_something(self):
        game = self.begin(self.Dig())
        self.click(game, 500, 200)
        self.assertTrue(self.shown(game), "that click didn't do anything")
        self.click(game, 200, 200)
        self.assertFalse(self.shown(game))

    def test_a_click_that_only_does_something_to_him(self):
        class Hop(self.Dig):
            def click(self, x, y, thing):
                self.thor.jump()

        game = self.begin(Hop())
        self.click(game, 200, 200)
        self.assertFalse(self.shown(game))

    def test_a_click_on_its_sign(self):
        class Signs(Game):
            def start(self):
                Actor("thor", 100, 200)
                self.signs = [Button("Wave", 200, 200, "q"), Button("Bow", 300, 200, "b")]
                for sign in self.signs:
                    sign.clicks = True
                self.show_key("q")

        game = self.begin(Signs())
        self.click(game, 300, 200, game.signs[1])
        self.assertTrue(self.shown(game))
        self.click(game, 200, 200, game.signs[0])
        self.assertFalse(self.shown(game))

    def test_something_he_uses_with_the_mouse(self):
        class Shop(Game):
            def start(self):
                self.player(100, 200)
                self.apple = Actor("apple", 200, 200)
                self.spot(self.apple, lambda apple: None)
                self.show_key("space")

        game = self.begin(Shop())
        self.click(game, 100, 260)
        play(game, 1)
        self.assertTrue(self.shown(game), "he only walked")
        self.click(game, 200, 200, game.apple)
        play(game, 2)
        self.assertFalse(self.shown(game))

    def test_he_walks_there_with_the_mouse(self):
        class Walk(Game):
            def start(self):
                self.player(300, 200)
                self.show_key("right")

        game = self.begin(Walk())
        self.click(game, 200, 200)
        play(game, 1)
        self.assertTrue(self.shown(game), "that was the other way")
        self.click(game, 300, 200)
        play(game, 1)
        self.assertFalse(self.shown(game))

    def test_something_that_goes_after_the_mouse(self):
        class Basket(Game):
            def start(self):
                self.basket = Actor("apple", 300, 200)
                self.show_key("left", self.basket)

            def update(self, dt):
                self.basket.steer(300)

        game = self.begin(Basket())
        play(game, 0.1, p=(300, 200, 0))
        for x in range(290, 200, -10):
            play(game, 0.05, p=(x, 200, 0))
        self.assertFalse(self.shown(game))

    def test_somebody_who_runs_by_himself_shows_nothing(self):
        class Run(Game):
            def start(self):
                self.thor = Actor("thor", 100, 200)
                self.show_key("right")

            def update(self, dt):
                self.thor.x += 100 * dt

        game = self.begin(Run())
        play(game, 2)
        self.assertTrue(self.shown(game))

    def test_holding_the_mouse(self):
        class Throw(Game):
            def start(self):
                self.thor = Actor("thor", 100, 200)
                self.show_key("space")

            def play(self):
                yield self.power(self.thor)

        class Net(Game):
            controls = [("hold space", "let the net down"), ("hold click", "does the same")]

            def start(self):
                self.net = Actor("apple", 100, 200)
                self.show_key("space", self.net)

        class Jump(Net):
            controls = [("space", "jump")]

        for kind, gone in ((Throw, True), (Net, True), (Jump, False)):
            with self.subTest(kind=kind.__name__):
                game = self.begin(kind())
                play(game, 0.5, p=(200, 200, 1))
                play(game, 0.1, p=(200, 200, 0))
                self.assertEqual(not self.shown(game), gone)

    def test_three_things_that_went_right(self):
        class Lazy(self.Dig):
            controls = [("space", "dig")]

            def click(self, x, y, thing):
                pass

        for clicks, needs in ((False, 3), (True, 1)):
            with self.subTest(clicks=clicks):
                game = self.begin(Lazy())
                if clicks:
                    self.click(game, 200, 200)
                for i in range(1, 4):
                    game.good()
                    game.good()                  # two at once are one
                    game.goal(i, 5)
                    play(game, 0.1)
                    self.assertEqual(bool(self.shown(game)), i < needs)

    def test_a_game_that_counts_by_itself(self):
        class ByHand(self.Dig):
            def dig(self):
                self.score += 25

        class Far(self.Dig):
            def update(self, dt):
                self.score = int(self.time * 40)

        game = self.begin(ByHand())
        for i in range(1, 4):
            game.dig()
            play(game, 0.2)
            self.assertEqual(bool(self.shown(game)), i < 3)
        game = self.begin(Far())
        play(game, 2)
        self.assertTrue(self.shown(game), "he only ran a bit")

    def test_a_game_that_asks_for_it_in_every_step(self):
        class Often(self.Dig):
            def update(self, dt):
                self.show_key("space")

        game = self.begin(Often())
        self.assertEqual(self.shown(game), ["space"])

    def test_an_island_that_takes_it_away_by_itself(self):
        game = self.begin(self.Dig())
        game._hits.add("space")
        play(game, 0.1)
        self.assertFalse(self.shown(game))


class WhatTheScreenHears(unittest.TestCase):
    """Only what changed gets sent, and everything that changed does."""

    class Kite(Actor):
        """Works out by itself how high it is."""
        rope = 0

        @property
        def z(self):
            return self.rope * 2

        @z.setter
        def z(self, high):
            self.rope = high / 2

    def test_it_knows_what_everything_looks_like(self):
        minigame._forget()
        game = pump.begin(Empty())
        game.sheet = Board([["1st", "Thor"]], 300, 150)
        things = [Actor("thor", 10 * i, 200) for i in range(4)] + [self.Kite("thor", 90, 90), Words("Hi", 50, 50), Box(300, 200, 40, 40, "#ffffff"), game.sheet]
        dice, seen, drawn = random.Random(4), {}, {}
        changes = {"x": lambda: dice.random() * 640, "z": lambda: dice.randrange(60), "flip": lambda: dice.random() < 0.5, "tint": lambda: dice.choice([None, "#ff0000"]),
                   "still": lambda: dice.random() < 0.5, "clicks": lambda: dice.choice([True, False, (4, 5, 6)]), "holds": lambda: dice.choice([None, "flag-blue"])}
        for step in range(300):
            for _ in range(dice.randrange(3)):
                name = dice.choice(sorted(changes))
                setattr(dice.choice(things), name, changes[name]())
            if step == 100:
                things[5].text = "Bye"
                game.sheet.lit_row = 0
            for one, *row in minigame._step(game, dict(IDLE)).get("a", ()):
                look = seen.setdefault(one, dict(zip(minigame._FIELDS, minigame._PLAIN)))
                for name, value in zip(row[::2], row[1::2]):
                    if name == "drawn":
                        drawn[one] = value
                    else:
                        look[minigame._FIELDS[name]] = value
            for thing in things:
                really = {name: getattr(thing, name) for name in minigame._FIELDS}
                self.assertEqual(seen[thing._id], {name: round(v, 2) if type(v) is float else v for name, v in really.items()})
                self.assertEqual(drawn.get(thing._id), thing._drawn())

    def test_a_line_that_gets_longer(self):
        minigame._forget()
        game = pump.begin(Empty())
        line = Line([(10, 10)], "#000000", 3)
        play(game, 0.1)
        self.assertFalse([news for news in play(game, 0.2) if "a" in news])
        line.points.append((40, 40))
        self.assertTrue(any("drawn" in row for news in play(game, 0.1) for row in news.get("a", ())))

    def test_it_doesnt_look_at_what_nobody_touched(self):
        looks = []

        class Counts(Actor):
            def _drawn(self):
                looks.append(self)

        minigame._forget()
        game = pump.begin(Empty())
        thing = Counts("thor", 100, 200)
        play(game, 1)
        first = len(looks)
        play(game, 1)
        self.assertEqual(len(looks), first)
        thing.x += 5
        news = play(game, 1 / 60)
        self.assertEqual(news[0]["a"], [[thing._id, 1, 105]])


class WhatMovesByItself(unittest.TestCase):
    """The clouds stay outside when a game goes into the hall."""

    def test_it_can_change_in_the_middle_of_a_game(self):
        class Trip(Game):
            moves = ["clouds", ("birds", 100, 40)]

            def start(self):
                Actor("thor", 100, 200)

            def play(self):
                yield 0.5
                self.moves = []
                yield 0.5
                self.moves = ("birds",)

        minigame._forget()
        told = [news["moves"] for news in play(pump.begin(Trip()), 2) if "moves" in news]
        self.assertEqual(told, [[], [["birds"]]])

    def test_a_game_that_leaves_them_alone_says_nothing(self):
        minigame._forget()
        self.assertFalse([news for news in play(pump.begin(Empty()), 0.5) if "moves" in news])


class ALine(unittest.TestCase):
    class Draws(Game):
        def start(self):
            self.pen = Line([], "#2b3049", 3)

        def update(self, dt):
            if self.mouse_down:
                self.pen.add(*self.mouse)
            else:
                self.pen.up()

    def setUp(self):
        minigame._forget()
        self.game = pump.begin(self.Draws())

    def drawn(self, news):
        return [row[row.index("drawn") + 1] for one in news for row in one.get("a", ()) if "drawn" in row]

    def test_he_draws_it_with_the_mouse_and_can_lift_it(self):
        game = self.game
        for x in (100, 101, 110, 120):
            play(game, STEP, p=(x, 80, True))
        play(game, STEP, p=(300, 80, False))
        play(game, STEP, p=(300, 90, True))
        self.assertEqual(game.pen.points, [(100, 80), (110, 80), (120, 80), None, (300, 90)])

    def test_the_screen_only_hears_what_is_new(self):
        game, ink = self.game, ("#2b3049", 3)
        self.assertEqual(self.drawn(play(game, 1)), [])
        self.assertEqual(self.drawn(play(game, 1, p=(100, 80, True))), [["line", [(100, 80)], *ink]])
        self.assertEqual(self.drawn(play(game, 1, p=(110, 80, True))), [["line", [(100, 80), (110, 80)], *ink, True]])
        self.assertEqual(self.drawn(play(game, 1, p=(300, 80, False))), [["line", [(110, 80), None], *ink, True]])
        self.assertEqual(self.drawn(play(game, 1, p=(300, 80, True))), [["line", [None, (300, 80)], *ink, True]])
        # somebody changes what's there already, so all of it goes again
        game.pen.points[0] = (90, 80)
        self.assertEqual(self.drawn(play(game, 1, p=(300, 80, True))), [["line", [(90, 80), (110, 80), None, (300, 80)], *ink]])
        game.pen.wide = 5
        self.assertEqual(self.drawn(play(game, 1, p=(300, 80, True))), [["line", [(90, 80), (110, 80), None, (300, 80)], "#2b3049", 5]])
        game.pen.points = []
        self.assertEqual(self.drawn(play(game, 1)), [["line", [], "#2b3049", 5]])

    def test_points_that_are_lists_can_be_moved(self):
        graph = Line([[0, 0], [10, 10]])
        play(self.game, STEP)
        graph.points[1][1] = 30
        self.assertEqual(self.drawn(play(self.game, 1)), [["line", [[0, 0], [10, 30]], "#ffffff", 3]])

    def test_it_is_over_everybody_unless_somebody_says_so(self):
        self.assertEqual((self.game.pen.layer, self.game.pen.shadow), ("air", False))
        self.assertEqual(Line([(0, 0), (math.pi, 1)], layer="floor").layer, "floor")


class AKeyOverHisHead(unittest.TestCase):
    """KeyPlate() is a key with a word on it that goes where somebody goes."""

    class Jumps(Game):
        def start(self):
            self.thor = Actor("thor", 300, 200)
            self.tip = KeyPlate("up", "Jump", self.thor)

    def begin(self):
        minigame._forget()
        game = pump.begin(self.Jumps())
        play(game, 0.1)
        return game, game.thor, game.tip

    def test_it_says_which_key_and_what_it_does(self):
        game, thor, tip = self.begin()
        self.assertEqual(tip._drawn(), ["tip", "[up] Jump", True, thor._id, 0, 0, None])
        tip.show("space")
        self.assertEqual(tip.text, "[space]")
        with self.assertRaises(ValueError):
            tip.show("a", "Jump")

    def test_it_says_what_the_mouse_does_to_somebody_with_a_mouse(self):
        game, thor, tip = self.begin()
        hands = {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}
        def moves(*along):
            for x in along:
                minigame._step(game, dict(hands, p=(x, 200, False)))
        game.arrows_by = {"up": "[mouse] Far [up]", "left": "mouse"}
        moves(300, 310, 320)                               # only a bump
        self.assertEqual("[up] Jump", tip._drawn()[1])
        moves(360, 400, 440)
        self.assertEqual("[mouse] Far [up] Jump", tip._drawn()[1])
        tip.show("left", "Run")
        self.assertEqual("[mouse] [left] Run", tip._drawn()[1])
        tip.show("right", "Run")                           # nobody said that the mouse does this one
        self.assertEqual("[right] Run", tip._drawn()[1])
        self.assertEqual("[right] Run", tip.text)
        tip.show("left", "Run")
        minigame._step(game, dict(hands, e=[("press", "left")]))
        self.assertEqual("[left] Run", tip._drawn()[1])

    def test_it_goes_where_he_goes(self):
        game, thor, tip = self.begin()
        self.assertEqual(tip.x, 300)
        self.assertLess(tip.y, 200 - 67)                    # over his ears
        thor.x, thor.z = 400, 30
        high = tip.y
        play(game, 1 / 60)
        self.assertEqual((tip.x, tip.y), (400, high - 30))

    def test_it_stays_in_the_picture_and_off_his_face(self):
        game, thor, tip = self.begin()
        for thor.x in (4, 40, 320, 600, 636):
            for thor.y in range(50, 300, 25):
                for tip.aside in ((0, 0), (0, 30), (20, -40), (-90, 40)):
                    play(game, 1 / 60)
                    at = thor.x, thor.y, tip.aside, tip.x, tip.y
                    self.assertTrue(39 <= tip.x <= 601 and 34 <= tip.y <= 296, at)
                    over_or_under = tip.y <= thor.y - 67 or tip.y - 29 >= thor.y - 18
                    self.assertTrue(over_or_under or abs(tip.x - thor.x) > 40, at)

    def test_it_is_pale_until_it_is_time(self):
        game, thor, tip = self.begin()
        self.assertEqual((tip.alpha, tip.scale), (1, 1))
        tip.show("down", "Duck", now=False)
        self.assertLess(tip.alpha, 1)
        tip.show("down", "Duck")
        self.assertEqual(tip.alpha, 1)
        self.assertGreater(tip.scale, 1.2)
        for _ in range(90):                                 # a game can say it in every step
            tip.show("down", "Duck")
            play(game, 1 / 60)
        self.assertEqual(tip.scale, 1)

    def test_it_goes_away_and_comes_back(self):
        game, thor, tip = self.begin()
        tip.show()
        play(game, 0.1)
        self.assertEqual(tip.alpha, 0)
        tip.show("space", "Cape")
        play(game, 0.1)
        self.assertEqual((tip.alpha, tip.scale), (1, 1))
        thor.remove()
        play(game, 0.1)
        self.assertEqual(tip.alpha, 0)

    def test_it_can_hang_under_or_beside_him(self):
        game, thor, tip = self.begin()
        tip.side = "under"
        play(game, 1 / 60)
        self.assertGreater(tip.y - 24, thor.y)
        tip.side = "left"
        play(game, 1 / 60)
        self.assertLess(tip.x, thor.x - 40)
        self.assertEqual(tip._drawn()[-1], "left")

    def test_it_says_click_to_somebody_who_plays_with_the_mouse(self):
        for controls, says in (([("space", "jump"), ("click", "does it too")], "[click] Jump"), ([("space", "jump"), ("mouse", "points the net")], "[space] Jump")):
            game, thor, tip = self.begin()
            game.controls = controls
            tip.show("space", "Jump")
            self.assertEqual(tip._drawn()[1], "[space] Jump")
            play(game, 1 / 60, e=[["click", 300, 180, []]])
            self.assertEqual((tip._drawn()[1], tip.text), (says, "[space] Jump"))      # the game itself still finds its own words in there
            play(game, 1 / 60, e=[["press", "space"]])
            self.assertEqual(tip._drawn()[1], "[space] Jump")

    def test_it_says_click_right_away_when_he_played_the_round_before_with_the_mouse(self):
        for do in ("start", "again"):
            for mouse in (True, False):
                game = self.begin()[0]
                message = {"do": do, "seed": 1, "mouse": mouse}
                new = minigame._answer(game, message)[0]
                new.controls = [("space", "jump"), ("click", "does it too")]
                tip = minigame.KeyPlate("space", "Jump", x=300, y=200)
                self.assertEqual(tip._drawn()[1], "[click] Jump" if mouse else "[space] Jump")
                self.assertIsNone(new._moused)                                              # he hasn't clicked in this round yet

    def test_the_game_that_shows_itself_talks_to_the_mouse_too(self):
        for mouse in (True, False):
            old = self.begin()[0]
            old._game = old
            show = minigame._answer(old, {"do": "show", "seed": 1, "mouse": mouse})[0]
            show.controls, show.arrows_by = [("arrows", "walk"), ("space", "jump"), ("mouse", "he walks to it, click to jump")], "mouse"
            jump, walk = minigame.KeyPlate("space", "Jump", x=300, y=200), minigame.KeyPlate("right", "Walk", x=100, y=200)
            show.tap("space")
            news = minigame._step(show, {"do": "step", "n": 1})
            self.assertEqual((jump._drawn()[1], walk._drawn()[1]), ("[click] Jump", "[mouse] [right] Walk") if mouse else ("[space] Jump", "[right] Walk"))
            self.assertEqual(news["keys"], ["mouse", "click", "drag"] if mouse else ["space"])

    def test_small_words_go_without_their_plate_where_a_game_wants_that(self):
        game, thor, tip = self.begin()
        for bare, at, rest in ((False, thor, [thor._id]), (True, thor, [thor._id, True]), (False, (30, 40), []), (True, (30, 40), [None, True])):
            game.bare_words = bare
            game.float("+10", at, "good")
            self.assertEqual(list(game._news()["fx"][-1][5:]), rest)

    def test_without_somebody_it_hangs_where_you_put_it(self):
        self.begin()
        tip = KeyPlate("e", "Open", x=120, y=90, now=False)
        self.assertEqual((tip.x, tip.y, tip.alpha), (120, 90, 0.9))

    def test_no_words_are_no_sign(self):
        game, thor, _ = self.begin()
        game._shows = []
        game.float("", thor)
        game.float(" ", thor)
        self.assertEqual(game._shows, [])

    def test_the_game_that_shows_itself_walks_without_a_mouse(self):
        game, thor, tip = self.begin()
        game.controls = [("space", "jump"), ("click", "does both")]
        game.me = thor
        game.tap(thor)
        self.assertFalse(game._mousy)


class AStarHeHas(unittest.TestCase):
    def test_it_stays_when_he_loses_points(self):
        game = Game()
        minigame._open(game)
        game.goals = (50, 100, 150)
        game.score = 160
        self.assertEqual(game._reached(), 3)
        game.bad(minus=20)
        self.assertEqual((game.score, game._reached(), game._next()), (140, 3, None))

    def test_a_new_round_starts_without_one(self):
        game = Game()
        game.goals = (50, 100, 150)
        self.assertEqual((game._reached(), game._next()), (0, 50))


if __name__ == "__main__":
    unittest.main()
