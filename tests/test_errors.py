"""Checks that every mistake comes out as one plain sentence with its file, its line and the code on it.

The errors in here are copied from the python that runs in the game, which says things its own way.
"""
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

import grape
from tests import pump
from tools import errors, manifest

ISLAND = '''from grape import island, on_talk
from vine import say

apple = "an apple"


@on_talk("host")
def meet():
    %s
'''
GAME = '''from minigame import Actor, Game


class Fall(Game):
    def start(self):
        self.apple = Actor("apple", 200, 200)
        self.speed = 3
%s
'''

# the line somebody wrote, what the game's python says about it, and what they get to read
TALKING = (
    ('yield say(aple)', "NameError: name 'aple' isn't defined",
     "uses the name aple, which doesn't exist. Did you mean apple?"),
    ('yield objective("Go.")', "NameError: name 'objective' isn't defined",
     'uses objective, but this file never imports it. Put it on the line at the top that says "from vine import".'),
    ('yield say(random.choice("ab"))', "NameError: name 'random' isn't defined",
     'uses random, but this file never imports it. Put "import random" at the top.'),
    ('yield say()', "TypeError: say() takes 1 positional arguments but 0 were given",
     "calls say() without text, and it can't work without that."),
    ('yield say("Hi.", whoo="host")', "TypeError: unexpected keyword argument 'whoo'",
     "gives say() a whoo, and it doesn't take one. Did you mean who?"),
    ('yield say("Hi.", loudness=3)', "TypeError: unexpected keyword argument 'loudness'",
     "gives say() a loudness, and it doesn't take one. If MAPVIS wrote this line, your folder is older than MAPVIS. "
     "Type  get the newest  and it works."),
    # the folder knows it, so it's the game that's behind
    ('yield say("Hi.", who="host")', "TypeError: unexpected keyword argument 'who'",
     "gives say() a who, and that's right. The game on the website is older than your folder and doesn't know it yet, so tell somebody who runs the club."),
    ('yield say("hi".uper())', "AttributeError: 'str' object has no attribute 'uper'",
     "uses .uper on text, and that doesn't have one. Did you mean .upper?"),
    ('yield say("You have " + 3)', "TypeError: unsupported types for __add__: 'str', 'int'",
     "puts text and a number together with +. Put str() around the number, like str(score)."),
    ('yield say(["a", "b"][2])', "IndexError: list index out of range",
     "asks for a place in a list that isn't there. The first one is 0, so a list of 3 ends at 2."),
    ('yield say({"a": "b"}["c"])', "KeyError: c", "asks a dict for c, and there's nothing in it called that."),
    ('yield say(str(3 / 0))', "ZeroDivisionError: divide by zero", "divides by zero."),
    ('yield say("a")("b")', "TypeError: 'dict' object isn't callable",
     "puts brackets after something that isn't a function. It's a dict."),
    ('yield say(words); words = "a"', "NameError: local variable referenced before assignment",
     "uses words before it has a value. Give it one higher up in the same function."),
)
PLAYING = (
    ('    def update(self, dt):\n        self.aple.y += 3', 9, "AttributeError: 'Fall' object has no attribute 'aple'",
     "uses .aple, and your game has nothing called that. Did you mean .apple?"),
    ('    def update(self, dt):\n        self.apple = Actor(apple, 3, 3)', 9, "NameError: name 'apple' isn't defined",
     'uses apple without quotes around it. The name of a picture needs them, like "apple".'),
    ('    def update(self, dt):\n        self.look = "apple"\n        Actor(look, 3, 3)', 10, "NameError: name 'look' isn't defined",
     "uses look without self in front. Did you mean self.look?"),
    ('    def update(self, dt):\n        speed = speed + 1\n        self.apple.y += sped', 10, "NameError: name 'sped' isn't defined",
     "uses the name sped, which doesn't exist. Did you mean speed?"),
    ('    def update(self, dt):\n        self.pear = Actor("aple", 3, 3)', 9,
     "NameError: there is no picture called 'aple'. There is: apple. If it's a new one, write a line for it under THINGS in paint.txt.",
     "asks for a picture called aple, and there isn't one. Did you mean apple? If it's a new one, "
     "write a line for it under THINGS in paint.txt, like \"aple: what it looks like\"."),
    ('    def update(self, dt):\n        self.boss = Actor("counselor", 3, 3)', 9,
     "NameError: there is no picture called 'counselor'. There is: cook. If it's a new one, write a line for it under THINGS in paint.txt.",
     'shows counselor, and the game has to know about people beforehand. Write people("counselor") at the top, over your class.'),
    ('    def click(self, x, y, thing):\n        thing.remove()', 9, "AttributeError: 'NoneType' object has no attribute 'remove'",
     "uses .remove on something that is None, so there's nothing there yet. Check that it isn't None first."),
    ('    def update(self, dt):\n        self.apple.remove(3)', 9, "TypeError: remove() takes 1 positional arguments but 2 were given",
     "gives remove() 1 thing and it doesn't take any."),
    ('    def update(self, dt):\n        self.apple.x = randint(1, 9)', 9, "NameError: name 'randint' isn't defined",
     "uses randint without random. in front. Write random.randint."),
    ('    def update(self, dt):\n        [].add(self.apple)', 9, "AttributeError: 'list' object has no attribute 'add'",
     "uses .add on a list, and that doesn't have one. Did you mean .append?"),
    ('    def update(self, dt):\n        speed = speed + 1', 9, "NameError: local variable referenced before assignment",
     "uses speed without self in front. Did you mean self.speed?"),
    ('    def play(self):\n        self.pear = 3\n\n    def update(self, dt):\n        self.pear += 1', 12, "AttributeError: 'Fall' object has no attribute 'pear'",
     "uses self.pear, and there isn't one yet, because play makes it. Make it in start, then it's there from the beginning."),
    ('    def update(self, dt):\n        self.can = Actor("Trash Can", 3, 3)', 9,
     "NameError: there is no picture called 'Trash Can'. Check the spelling, or bring it in with pictures() or people() at the top of the file.",
     "asks for a picture called Trash Can, and there isn't one. The name of a picture only has small letters, and _ instead of a space, like trash_can."),
    ('    def update(self, dt):\n        self.can = Actor("rain-boot", 3, 3)', 9,
     "NameError: there is no picture called 'rain-boot'. Check the spelling, or bring it in with pictures() or people() at the top of the file.",
     "asks for a picture called rain-boot, and there isn't one. There's girl-blue-rain-jacket, girl-rain-jacket and paint. If it's a new one, "
     "write a line for it under THINGS in paint.txt, like \"rain_boot: what it looks like\", and call it that here too."),
    ('    def update(self, dt):\n        self.sound("wind")', 9, "NameError: there is no sound called 'wind'. There is: win, wings.",
     "plays a sound called wind, and there isn't one. There's whoosh, leaves and sail."),
    ('    def update(self, dt):\n        self.drum("kick")', 9, "NameError: there is no instrument called 'kick'. There is: bass, bass-drum, bells",
     "plays an instrument called kick, and there isn't one. There's bass-drum, snare and ride."),
    ('    def update(self, dt):\n        self.drum("snare")', 9, "NameError: snare is a drum, and a game only plays recordings of real things. When people should cheer, write self.cheer().",
     "plays snare, and that's a drum. A game only plays recordings of real things. When people should cheer, write self.cheer()."),
    ('    def update(self, dt):\n        self.note("H4")', 9, "ValueError: there is no note called 'H4'. A note is a letter from A to G and a number, like C4, F#4 or Bb3.",
     "plays a note called H4, and there isn't one. A note is a letter from A to G and a number, like C4, F#4 or Bb3."),
    ('    def update(self, dt):\n        self.pen.add(*self.mouse)', 9, "TypeError: 'NoneType' object isn't iterable",
     'asks where the mouse is, and it\'s None until somebody moves it. Write "if self.mouse:" over that line, and move the line four spaces to the right.'),
)

# calls get written over many lines, and the game's python only says which line it got to in them
SPREAD = '''from grape import island
from minigame import (
    Actor,
    Gme,
    Words,
)

island(
    host="host",
    game=Aples,
    hello=[
        "Hi.",
    ],
    lost=[Actor.nme],
)
one = Actor(
    [30][0], 40,
    picture="aple",
)
two = Words(
    x=[30][0],
)
'''
SPREAD_OUT = (
    (8, "NameError: name 'Aples' isn't defined", 10, "starts a game called Aples, and there isn't one yet."),
    (11, "AttributeError: type object 'Actor' has no attribute 'nme'", 14, "stopped."),
    (2, "ImportError: can't import name Gme", 4, "asks for Gme, and there's nothing called that in minigame. Did you mean Game?"),
    (14, "TypeError: island() needs hello, which is what your host says before the game", 8, "calls island() without hello"),
    (14, "TypeError: island() needs game to be your class, so write its name without the () after it", 10, "has () after your game's name."),
    (14, "TypeError: unexpected keyword argument 'lost'", 14, "gives island() a lost"),
    (17, "NameError: there is no picture called 'aple'. There is: apple", 18, "asks for a picture called aple"),
    (21, "TypeError: function missing required positional argument #2", 20, "calls Words() without text"),
    (21, "TypeError: __init__() takes 2 positional arguments but 1 were given", 20, "calls Words() without text"),
)


class InAnIsland(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(dir=pump.REPO)
        self.addCleanup(shutil.rmtree, self.dir)
        self.folder = os.path.join(self.dir, "mine")
        shutil.copytree(os.path.join(pump.TEMPLATE, "starter"), self.folder)

    def write(self, name, text):
        with open(os.path.join(self.folder, name), "w", encoding="utf-8") as f:
            f.write(text)

    def json(self, old=None, new=None):
        """Change one thing in island.json, and give back what is said about it."""
        path = os.path.join(self.folder, "island.json")
        with open(path, encoding="utf-8") as f:
            text = f.read()
        self.assertIn(old, text)
        self.write("island.json", text.replace(old, new, 1))
        return errors.in_the_json(self.folder, manifest.faults(self.folder))


class WhatACrashSays(InAnIsland):
    def test_while_talking(self):
        for code, error, said in TALKING:
            with self.subTest(code=code):
                self.write("island.py", ISLAND % code)
                got = errors.crash(self.folder, "talk:host", error,
                                   'Traceback (most recent call last):\n  File "<stdin>", line 90, in _step\n'
                                   '  File "islands/mine/island.py", line 9, in meet\n' + error)
                self.assertEqual(got["say"], "island.py line 9 " + said)
                self.assertEqual(got["code"], code)
                self.assertTrue(got["link"].endswith("/mine/island.py:9"), got["link"])

    def test_in_a_game(self):
        for code, line, error, said in PLAYING:
            with self.subTest(code=code):
                self.write("fall.py", GAME % code)
                got = errors.crash(self.folder, "talk:host", error,
                                   'Traceback (most recent call last):\n  File "minigame.py", line 700, in _step\n'
                                   '  File "islands/mine/fall.py", line %d, in update\n' % line + error)
                self.assertEqual(got["say"], "fall.py line %d %s" % (line, said))
                self.assertEqual(got["code"], code.split("\n")[-1].strip())

    def test_a_game_whose_name_is_typed_a_bit_differently(self):
        self.write("fall.py", GAME % "    speed = 100")
        self.write("island.py", 'from grape import island\n\nisland(host="host", game=Fal, hello=["Hi."])\n')
        got = errors.crash(self.folder, "load", "NameError: name 'Fal' isn't defined", 'File "islands/mine/island.py", line 3, in <module>')
        self.assertEqual(got["say"], "island.py line 3 starts a game called Fal, but the one in fall.py is called Fall.")

    def test_something_made_without_self(self):
        self.write("fall.py", GAME % "        thor = self.player(320, 250)\n\n    def update(self, dt):\n        self.thor.x += 1")
        got = errors.crash(self.folder, "talk:host", "AttributeError: 'Fall' object has no attribute 'thor'", 'File "islands/mine/fall.py", line 11, in update')
        self.assertEqual(got["say"], "fall.py line 8 makes thor without self in front, so only that function knows it. Write self.thor.")
        self.assertEqual(got["code"], "thor = self.player(320, 250)")

    def test_a_function_in_a_class_without_self(self):
        self.write("fall.py", GAME % "    def update(dt):\n        pass")
        said = "fall.py line 8 has update inside your class without self. Write it like def update(self, dt):"
        got = errors.crash(self.folder, "talk:host", "TypeError: update() takes 1 positional arguments but 2 were given",
                           'Traceback (most recent call last):\n  File "minigame.py", line 700, in _step\nTypeError: update() takes')
        self.assertEqual(got["say"], said)
        self.write("fall.py", GAME % "    def update():\n        pass")
        self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)], [said.replace("(self, dt)", "(self)")])

    def test_an_import(self):
        self.write("island.py", "from vine import syy\n")
        got = errors.crash(self.folder, "load", "ImportError: can't import name syy", 'File "islands/mine/island.py", line 1, in <module>')
        self.assertEqual(got["say"], "island.py line 1 asks for syy, and there's nothing called that in vine. Did you mean say?")
        for word, said in (("say", "asks vine for say, and that's right. The game on the website is older than your folder and doesn't know it yet, so tell somebody who runs the club."),
                           ("telescope", "asks for telescope, and there's nothing called that in vine.%s" % errors.OLDER)):
            self.write("island.py", "from vine import %s\n" % word)
            got = errors.crash(self.folder, "load", "ImportError: can't import name %s" % word, 'File "islands/mine/island.py", line 1, in <module>')
            self.assertEqual(got["say"], "island.py line 1 " + said)
        self.write("fall.py", "")
        self.write("island.py", "from fal import Fall\n")
        got = errors.crash(self.folder, "load", "ImportError: no module named 'fal'", 'File "islands/mine/island.py", line 1, in <module>')
        self.assertEqual(got["say"], "island.py line 1 imports fal, and there's no file called fal.py in this folder. Did you mean fall?")

    def test_island_says_which_word_is_missing(self):
        import grape
        from minigame import Game
        for words, said in (({"game": Game, "hello": ["Hi."]}, "without host, which is the spot your host stands on."),
                            ({"host": "host", "hello": ["Hi."]}, "without game, which is the class of your game."),
                            ({"host": "host", "game": Game}, "without hello, which is what your host says before the game.")):
            with self.assertRaises(TypeError) as no:
                grape.island(**words)
            got = errors.crash(self.folder, "load", "TypeError: %s" % no.exception, 'File "islands/mine/island.py", line 3, in <module>')
            self.assertEqual(got["say"], "island.py line 3 calls island() " + said)

    def test_a_call_over_many_lines_points_at_the_right_one(self):
        self.write("island.py", SPREAD)
        for told, error, line, said in SPREAD_OUT:
            with self.subTest(error=error):
                got = errors.crash(self.folder, "load", error, 'File "islands/mine/island.py", line %d, in <module>' % told)
                self.assertTrue(got["say"].startswith("island.py line %d %s" % (line, said)), got["say"])
                self.assertEqual(got["code"], SPREAD.split("\n")[line - 1].strip())

    def test_a_loop_that_never_ends(self):
        self.write("fall.py", GAME % "    def update(self, dt):\n        while True:\n            self.speed += 1")
        said = "fall.py line 9 has a loop that never ends, so the game couldn't go on. Put a yield in it."
        self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)], [said])
        self.assertEqual(errors.crash(self.folder, "talk:host", "the island stopped answering")["say"], said)

    def test_a_loop_that_shows_the_order_of_curly_brackets(self):
        for loop, line in (("for i, dish in enumerate(DISHES):\n            self.text(dish, (100 * i, 50))", 11),
                           ("for dish, price in self.menu.items():\n            yield self.wait(price)", 11),
                           ("for dish in self.years[self.level]:\n            yield 1", 11),
                           ("x = 40\n        for dish in DISHES:\n            self.text(dish, (x, 50))\n            x += 80", 12)):
            with self.subTest(loop=loop):
                self.write("fall.py", GAME % ("    menu = {'soup': 3, 'bread': 2}\n    years = {1: {'soup': 3, 'bread': 2}}\n    def play(self):\n        " + loop)
                           + '\nDISHES = {"soup": 3, "bread": 2}\n')
                self.assertEqual([e["say"] for e in errors.out_of_order(self.folder)],
                                 ["fall.py line %d goes through a {} one after another, but the game mixes up the order of what's in a {}. "
                                  'Make it a list, like [("soup", 3), ("bread", 2)].' % line])
        for fine in ("for dish in sorted(DISHES):\n            yield 1", "self.cost = sum(DISHES[dish] for dish in DISHES)",
                     "for dish, price in DISHES.items():\n            self.cost = price", "for i, dish in enumerate(['soup', 'bread']):\n            yield i",
                     "self.menu = {'soup': 3, 'bread': 2}\n    def show(self, menu):\n        for i, dish in enumerate(menu):\n            self.text(dish, (i, 50))"):
            with self.subTest(fine=fine):
                self.write("fall.py", GAME % ("    def play(self):\n        " + fine) + '\nDISHES = {"soup": 3, "bread": 2}\n')
                self.assertEqual(list(errors.out_of_order(self.folder)), [])

    def test_a_spot_that_is_not_on_the_map(self):
        self.write("island.py", ISLAND.replace('"host"', '"hots"') % 'yield say("Hi.")')
        got = errors.no_spot(self.folder, "hots", ["host", "the_desk"])
        self.assertEqual(got["say"], "island.py line 7 says hots, and there's no spot called that on this map. Did you mean host?")
        self.assertEqual(got["code"], '@on_talk("hots")')

    def test_a_notice_board_that_is_not_on_the_map(self):
        self.write("game.py", GAME % "    pass")
        self.write("island.py", ISLAND % 'yield say("Hi.")' + '\nisland(\n    host="host",\n    board=["Thursdays in room 405."],\n)\n')
        got = errors.no_spot(self.folder, "the_board", ["host"])
        self.assertRegex(got["say"], r"^island\.py line \d+ has board=")
        self.assertEqual(got["code"], 'board=["Thursdays in room 405."],')
        self.assertIn('has board= in it, and there\'s no spot called the_board on this map. Make one in MAPVIS and call it "the board".', got["say"])

    def test_what_the_game_turns_down(self):
        for code, error, said in (
                ('yield guide_to("trophy")', 'no anchor named "trophy" on atc-1',
                 "says trophy, and there's no spot called that on this map. Did you mean trophies?"),
                ('yield "Hi."', 'yielded "Hi.", which is not an intent',
                 "puts yield in front of something that isn't a game word. It only goes in front of say, choose and the others from vine."),
                ('yield wait("2")', 'wait wants a number of milliseconds and got "2"',
                 'stopped. Wait wants a number of milliseconds and got "2"')):
            with self.subTest(code=code):
                self.write("island.py", ISLAND % code)
                got = errors.crash(self.folder, "talk:host", "RuntimeError: " + error,
                                   'File "islands/mine/island.py", line 9, in meet', ["host", "trophies"])
                self.assertEqual(got["say"], "island.py line 9 " + said)

    def test_something_nobody_thought_of_still_has_its_line(self):
        self.write("island.py", ISLAND % 'yield say("Hi.")')
        got = errors.crash(self.folder, "talk:host", "OddError: the moon is wrong", 'File "islands/mine/island.py", line 9, in meet')
        self.assertEqual(got["say"], "island.py line 9 stopped. The moon is wrong")


class WhatCanBeSeenBeforeItRuns(InAnIsland):
    def first(self, code):
        self.write("island.py", ISLAND % code)
        got = errors.in_the_code(self.folder)
        self.assertEqual(len(got), 1, got)
        return got[0]["say"]

    def test_a_line_python_cannot_read(self):
        self.assertEqual(self.first('yield say("Hi.)'), "island.py line 9 has a quote on only one side of some text. It needs one at the start and one at the end.")
        self.assertEqual(self.first('yield say("Hi."'), "island.py line 9 opens a ( and never closes it.")
        self.assertEqual(self.first('if apple\n        yield say("Hi.")'), "island.py line 9 needs a : at the end.")

    def test_a_line_with_a_date_in_it(self):
        self.assertEqual(self.first('yield say("The play is on April 16, 2040.")'),
                         'island.py line 9 has April 16, 2040 in it, so write until("2040-04-16", "The play is on April 16, 2040.", "..."), '
                         "with what comes after that day where the dots are.")

    def test_a_last_day_that_nobody_says(self):
        self.write("island.py", ISLAND.replace("import say", "import say, until") % 'yield say("Hi.")\n    until("2027-04-18", "a", "b")')
        self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)],
                         ["island.py line 10 has until on its own, so nobody says that line. Put it in the brackets of say, like yield say(until(...))."])

    def test_a_game_word_without_yield(self):
        self.assertEqual(self.first('say("Hi.")'), "island.py line 9 has say without yield in front, so it does nothing.")

    def test_brackets_that_are_easy_to_mix_up_in_a_game(self):
        # the game only breaks a bit later on these, in its own files, so it can't say where it came from
        fall = "    def drop(self, apple):\n        yield 1\n\n    def update(self, dt):\n        "
        for code, line, said in (
                (fall + "self.every(2, self.start())", 12, "has () after self.start, but every() needs only the name. Take the () away."),
                (fall + "self.after(2, self.start())", 12, "has () after self.start, but after() needs only the name. Take the () away."),
                ("    def update(self, dt):\n        yield 1", 8,
                 "has a yield in update, so update never does anything. It runs 60 times a second and can't wait, so put whatever waits into play."),
                ("    def show(self):\n        pass\n\n    pear = Actor(\"pear\", 3, 3)", 11,
                 "makes an Actor outside of a function, and there's no game yet that it could be in. Make it in start, like self.pear = Actor(...)."),
                (fall + "self.run(self.drop)", 12, "has no () after self.drop, and run() needs them. Write self.run(self.drop(apple))."),
                (fall + "self.drop(self.apple)", 12,
                 "calls self.drop() on its own, so it never starts. It has a yield in it, so write self.run(self.drop(apple))."),
                ('    clock = "30"', 8, "has quotes around a number, so python reads it as text. Take the quotes away."),
                ('    controls = "arrows"', 8, 'needs a list for controls, like controls = [("arrows", "run")].')):
            with self.subTest(code=code):
                self.write("fall.py", GAME % code)
                self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)], ["fall.py line %d %s" % (line, said)])
                # and it's what the crash says too, so nobody reads two different things about it
                got = errors.crash(self.folder, "talk:host", "TypeError: 'NoneType' object isn't callable", 'File "minigame.py", line 1281, in _run_scripts')
                self.assertEqual(got["say"], "fall.py line %d %s" % (line, said))
        for code in ("self.every(2, self.start)", "self.after(2, self.apple.remove)", "self.run(self.drop(self.apple))", "got = self.drop(self.apple)"):
            with self.subTest(code=code):
                self.write("fall.py", GAME % (fall + code))
                self.assertEqual(errors.in_the_code(self.folder), [])

    def test_a_name_that_is_not_there(self):
        update, new = "    def update(self, dt):\n        ", " If it's a new one, write a line for it under THINGS in paint.txt, like \"%s: what it looks like\"."
        for code, line, said in (
                (update + 'self.sound("wind")', 9, "plays a sound called wind, and there isn't one. There's whoosh, leaves and sail."),
                (update + 'self.sound("ball" if self.speed else "splahs")', 9, "plays a sound called splahs, and there isn't one. There's splash, splash_big and slap."),
                (update + 'self.sound("cheer")', 9, "plays cheer, and people do that by themselves when you write self.cheer()."),
                (update + 'self.sound("flute")', 9, "plays flute, and that's an instrument. A game only plays recordings of real things, like whistle, bell and banner."),
                ('    instruments = "trumpet guitar"', 8, "plays trumpet, and that's an instrument. A game only plays recordings of real things, like whistle, bell and banner."),
                (update + 'self.note("C4", 1, "guitar")', 9, "plays guitar, and that's an instrument. A game only plays recordings of real things, like whistle, bell and banner."),
                (update + 'self.drum("applause")', 9, "plays applause, and people do that by themselves when you write self.cheer()."),
                (update + 'self.voice("horn")', 9, "plays horn, and that's an instrument. A game only plays recordings of real things, like bell, whistle and banner."),
                (update + 'self.notes = tune("C4 D4/2 E")[0]', 9, "plays a note called E, and there isn't one. A note is a letter from A to G and a number, like C4, F#4 or Bb3."),
                (update + 'self.apple.say(None, 2, "aple")', 9, "asks for a picture called aple, and there isn't one. Did you mean apple?" + new % "aple"),
                (update + 'self.apple.holds = "aple"', 9, "asks for a picture called aple, and there isn't one. Did you mean apple?" + new % "aple"),
                ('    backs = [("market", -42, 0.4), ("aple", -42, 1)]', 8, "asks for a picture called aple, and there isn't one. Did you mean apple?" + new % "aple")):
            with self.subTest(code=code):
                self.write("fall.py", GAME % code)
                self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)], ["fall.py line %d %s" % (line, said)])
        # on an island about music there are some, and so there are wrong ones
        here = os.path.basename(self.folder)
        for lists, code, said in (
                ({"music": [here]}, 'self.music({"tuba": "C2*2 | H2/2 -", "tuba 2": "x"})', ["plays a note called H2, and there isn't one. A note is a letter from A to G and a number, like C4, F#4 or Bb3."]),
                ({"music": [here]}, 'self.drum("guitar")', ["plays an instrument called guitar, and there isn't one. There's bass, xylophone and bells."]),
                ({"music": [here]}, 'self.drum("snare"); self.note("C4", 1, "flute")', []),
                ({"dance": [here]}, 'self.drum("snare")', []),
                ({"dance": [here]}, 'self.note("C4", 1, "flute")', ["plays flute, and that's an instrument. A game only plays recordings of real things, like whistle, bell and banner."]),
                ({"dance": [here]}, 'self.drum("kick")', ["plays an instrument called kick, and there isn't one. There's bass-drum, snare and sticks."])):
            with self.subTest(code=code, lists=lists), mock.patch.dict(manifest.LISTS, lists):
                self.write("fall.py", GAME % (update + code))
                self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)], ["fall.py line 9 " + one for one in said])
        self.json('"about"', '"extras": {"game_sounds": {"serve": ["crate"]}},\n  "about"')
        for code in ('self.sound("door-open")', 'self.sound("right")', 'self.sound("serve")', "self.sound(self.apple.wants)", 'self.apple.say("wind", 2)', 'self.apple.holds = "flag-blue"'):
            with self.subTest(code=code):
                self.write("fall.py", GAME % (update + code))
                self.assertEqual(errors.in_the_code(self.folder), [])

    def test_a_sound_on_the_way_to_the_game(self):
        # a game has a few words for sounds that nobody else has
        said = "plays a sound called whoosh, and there isn't one. There's leaves, sail and cloth."
        self.write("island.py", ISLAND.replace("import say", "import say, sound") % 'yield sound("whoosh")')
        self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)], ["island.py line 9 " + said])
        pump.load("mine", self.dir)
        with self.assertRaises(RuntimeError) as no:
            pump.run("talk:host")
        self.assertEqual(errors.crash(self.folder, "talk:host", "RuntimeError: %s" % no.exception, 'File "island.py", line 9, in meet')["say"], "island.py line 9 " + said)

    def test_what_nobody_would_notice(self):
        at = manifest.called(self.folder)
        self.write("fall.py", GAME % '        self.sound("wind")')
        self.json('"about"', '"classes": ["band"],\n  "later_years": ["You play the drums.", "You lead the band."],\n  "game_ground": "grass",\n  "extras": {"badges": {"one": "Drummer"}},\n  "lenght": 3,\n  "about"')
        self.assertEqual([(e["say"], e["link"].split("/")[-1]) for e in errors.unheard(self.folder)], [
            ("fall.py line 8 plays a sound called wind, and there isn't one. There's whoosh, leaves and sail.", "fall.py:8"),
            ('"game_ground" goes inside of "extras" in %s/island.json.' % at, "island.json:5"),
            ('%s/island.json has "lenght" in it, and there\'s no field called that.' % at, "island.json:7"),
            ('"badges" doesn\'t go inside of "extras" in %s/island.json. Put it next to "name".' % at, "island.json:6"),
            ('You made 3 years, but people only play the first one, because it\'s a class. If you can really take it every year, write "every_year": true in island.json.', "island.json")])

    def test_a_place_nobody_has_recorded(self):
        for code, wrong in (('sounds_like = "feild"', True), ('sounds_like = {1: "beach", 3: "feild"}', True), ('sounds_like = "field"', False), ("sounds_like = None", False)):
            with self.subTest(code=code), mock.patch.dict(manifest.LISTS, air=["beach", "field"]):
                self.write("fall.py", GAME % ("    " + code))
                self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)],
                                 ["fall.py line 8 wants to sound like feild, and nobody has recorded a place called that. There's field and beach."] * wrong)

    def test_what_comes_closest_is_there(self):
        there = manifest.sounds({}) + manifest.LISTS["instrument"]
        self.assertEqual([name for names in errors.LIKE_IT for name in names.split() if name not in there], [])

    def test_a_start_that_waits(self):
        self.write("fall.py", (GAME % "").rstrip() + "\n        yield 1\n")
        self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)],
                         ["fall.py line 5 has a yield in start, so start never does anything. It can't wait, so put whatever waits into play."])

    def test_the_last_line_of_a_small_game_that_came_along(self):
        self.write("fall.py", "from grape import island\n" + GAME % "" + '\nisland(host="host", game=Fall, hello=["Hi."])\n')
        self.assertEqual(errors.in_the_code(self.folder), [])
        self.write("island.py", 'from grape import island\n\nfrom fall import Fall\n\nisland(host="host", game=Fall, hello=["Hi."])\n')
        self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)],
                         ["fall.py line 11 calls island() a second time, and there can only be one. Take this one out, because the one in island.py stays."])
        got = errors.crash(self.folder, "load", "ValueError: the island's start is already handled by arriving(), so arriving() would never run.", 'File "islands/mine/island.py", line 5, in <module>')
        self.assertTrue(got["say"].startswith("fall.py line 11 calls island() a second time"), got["say"])

    def test_something_made_before_there_is_a_game(self):
        self.write("fall.py", GAME % '    pear = Actor("pear", 3, 3)')
        got = errors.crash(self.folder, "load", "AttributeError: 'NoneType' object has no attribute '_add'", 'File "islands/mine/fall.py", line 8, in Fall')
        self.assertTrue(got["say"].startswith("fall.py line 8 makes an Actor outside of a function"), got["say"])

    def test_what_only_the_python_on_a_laptop_has(self):
        for code, said in (
                ("random.shuffle(self.all)", "random.shuffle, and the small python in the game doesn't have that. Write things = shuffled(things), and import shuffled from minigame."),
                ('self.call("ann".capitalize())', ".capitalize, and the small python in the game doesn't have that. Write word[0].upper() + word[1:]."),
                ("self.ways = math.comb(4, 2)", "math.comb, and the small python in the game doesn't have that. Write it another way.")):
            with self.subTest(code=code):
                self.write("fall.py", GAME % ("    def update(self, dt):\n        " + code))
                self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)], ["fall.py line 9 uses " + said])
        self.write("fall.py", "from random import choice, sample\n")
        self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)],
                         ["fall.py line 1 uses random.sample, and the small python in the game doesn't have that. Write pick(things, 3), and import pick from minigame."])
        for code in ("random.choice(self.all)", 'self.call("ann".upper())', "self.title()\n\n    def title(self):\n        self.score += 1"):
            with self.subTest(code=code):
                self.write("fall.py", GAME % ("    def update(self, dt):\n        " + code))
                self.assertEqual(errors.in_the_code(self.folder), [])

    def test_what_goes_in_the_brackets_of_a_function_the_game_calls(self):
        for code, said in (("update(self)", "needs dt in its brackets. Write it like def update(self, dt):"),
                           ("click(self, thing)", "needs x and y in its brackets. Write it like def click(self, x, y, thing):"),
                           ("press(self)", "needs key in its brackets. Write it like def press(self, key):"),
                           ("play(self, dt)", "has too much in its brackets. Write it like def play(self):")):
            with self.subTest(code=code):
                self.write("fall.py", GAME % ("    def %s:\n        pass" % code))
                self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)], ["fall.py line 8 " + said])
                got = errors.crash(self.folder, "talk:host", "TypeError: function takes 1 positional arguments", 'File "minigame.py", line 700, in _step')
                self.assertEqual(got["say"], "fall.py line 8 " + said)
        for code in ("update(self, seconds)", "click(self, x, y, what)", "drop(self, a, b, c)", "play(self, times=3)"):
            with self.subTest(code=code):
                self.write("fall.py", GAME % ("    def %s:\n        pass" % code))
                self.assertEqual(errors.in_the_code(self.folder), [])

    def test_a_click_that_never_gets_there(self):
        click = "    def click(self, x, y, thing):\n        if thing == self.apple:\n            self.good(self.apple)"
        self.write("fall.py", GAME % click)
        self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)],
                         ["fall.py line 6 makes self.apple, and nobody can click on it yet. Put clicks=True in its brackets."])
        for text in ((GAME % click).replace("200, 200)", "200, 200, clicks=True)"), GAME % click + "        self.apple.clicks = True\n"):
            self.write("fall.py", text)
            self.assertEqual(errors.in_the_code(self.folder), [])
        self.write("fall.py", GAME % "    def play(self):\n        thing = self.clicked()\n        yield 1")
        self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)],
                         ["fall.py line 9 has self.clicked() without yield in front, so it never waits. Write yield self.clicked()."])

    def test_a_light_nobody_can_see(self):
        lamp = '        self.lamp = Actor("lantern-teal", 9, 9, %s)'
        far, dark = "and it's how far the light goes in pixels. Try shines=60.", "and it only goes from 0, which is day, to 1, which is black. Try darkness = 0.9."
        for code, line, said in (
                (lamp % "shines=60", 8, "makes something that shines, but it's day, so nobody can see the light. Write darkness = 0.9 under the title of your game."),
                ("    dark = 0.9\n\n    def update(self, dt):\n" + lamp % "shines=60", 8, "has dark = 0.9, and the game's word for that is darkness."),
                ("    darkness = 90", 8, "gives darkness 90, " + dark), ('    darkness = {1: 0, 2: "black"}', 8, "gives darkness 'black', " + dark),
                ("        self.darkness = True", 8, "gives darkness True, " + dark),
                ("        self.darkness = 1\n" + lamp % "shines=True", 9, "gives shines True, " + far),
                ("        self.darkness = 1\n        self.apple.shines = -5\n", None, None)):
            with self.subTest(code=code):
                self.write("fall.py", GAME % code)
                self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)], ["fall.py line %d %s" % (line, said)] if line else [])
        self.write("fall.py", GAME % ("        self.darkness = 0.5\n" + lamp % "shines=20 + 5"))
        self.assertEqual(errors.in_the_code(self.folder), [])

    def test_a_word_in_an_actor_that_is_nearly_ours(self):
        for wrote, word in (("shine=20", "shines"), ("click=True", "clicks"), ("scal=2", "scale"), ("layers=\"air\"", "layer")):
            with self.subTest(wrote=wrote):
                self.write("fall.py", GAME % ('        self.plum = Actor("pear", 9, 9, %s)' % wrote))
                self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)],
                                 ["fall.py line 8 writes %s in the brackets of Actor, and the game's word for that is %s." % (wrote.split("=")[0], word)])
        # the key over somebody has a word of its own for where it hangs
        self.write("fall.py", GAME % '        self.tip.aside = 9, 9')
        self.assertEqual(errors.in_the_code(self.folder), [])
        # a word of their own is fine, because they look at it later
        self.write("fall.py", GAME % ('        self.plum = Actor("pear", 9, 9, lift=2, points=5)\n        self.plum.y -= self.plum.lift'))
        self.assertEqual(errors.in_the_code(self.folder), [])

    def test_a_class_that_never_says_it_is_a_game(self):
        self.write("fall.py", (GAME % "").replace("Fall(Game)", "Fall"))
        self.write("island.py", 'from grape import island\nfrom fall import Fall\n\nisland(host="host", game=Fall, hello=["Hi."])\n')
        self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)],
                         ["fall.py line 4 makes Fall, but never says it's a game. Write class Fall(Game):"])

    def test_a_person_the_game_has_no_picture_of(self):
        self.write("island.py", 'from grape import person\n\nperson("ana", "boy-hoody", at=(300, 262))\n')
        self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)],
                         ["island.py line 3 asks for a person who looks like boy-hoody, and there isn't one. Did you mean boy-hoodie?"])
        self.write("island.py", 'from grape import person\n\nperson("girl-curl", walks="anywhere")\n')
        self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)],
                         ["island.py line 3 asks for a person who looks like girl-curl, and there isn't one. Did you mean girl-curls?"])

    def test_a_line_that_is_not_on_the_map(self):
        os.makedirs(os.path.join(self.folder, "map"))
        line = {"name": "the_round", "kind": "walk", "points": [[9, 9], [40, 9]], "closed": True}
        for paths, walks, said in (
                ([line], '"the round"', []),
                ([line], '"anywhere"', []),
                ([line], '"the_rond"', ["island.py line 3 lets girl-curls walk along the_rond, and there's no line called that on your map. Did you mean the_round?"]),
                ([line], '"by the sea"', ["island.py line 3 lets girl-curls walk along by the sea, and there's no line called that on your map. It has the_round."]),
                ([], '"the_round"', ["island.py line 3 lets girl-curls walk along the_round, and there's no line called that on your map. Draw one in MAPVIS, or write walks=\"anywhere\"."]),
                ([{**line, "meta": {"who": "girl-curls", "all_day": True}}], '"anywhere"', []),
                ([{**line, "meta": {"who": "boy-hoody", "all_day": True}}], '"anywhere"',
                 ["map/map.json has a line called the_round that boy-hoody walks along, and there's nobody called that. Did you mean boy-hoodie?"])):
            with self.subTest(paths=paths, walks=walks):
                self.write("map/map.json", json.dumps({"paths": paths}))
                self.write("island.py", 'from grape import person\n\nperson("girl-curls", walks=%s)\n' % walks)
                self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)], said)

    def test_a_spot_that_is_not_on_the_map(self):
        os.makedirs(os.path.join(self.folder, "map"))
        self.write("map/map.json", json.dumps({"anchors": [{"name": "the_corner", "kind": "post", "x": 9, "y": 9}]}))
        for written, said in (
                ('person("ana", "girl-curls", at="the_corner", does="cheers")', []),
                ('person("ana", "girl-curls", at="The corner")', []),
                ('person("ana", "girl-curls", at=(30, 40))', []),
                ('person("ana", "girl-curls", at="the_corer")', ["island.py line 3 puts ana at the_corer, and there's no spot called that on your map. Did you mean the_corner?"]),
                ('thing("chest", at="by the sea", hidden=True)', ["island.py line 3 puts chest at by the sea, and there's no spot called that on your map. It has the_corner."]),
                ('def thing(what, at):\n    pass\n\n\nthing("chest", at="up")', [])):
            with self.subTest(written=written):
                self.write("island.py", 'from grape import person, thing\n\n%s\n' % written)
                self.assertEqual([e["say"] for e in errors.in_the_code(self.folder)], said)

    def test_what_person_says_when_something_is_missing(self):
        for written, said in (
                ('person("ana", "girl-curls")',
                 "stopped. It doesn't say where ana is. Write at=\"the_corner\" with the name of a spot from your map for somebody who stands there, or walks=\"anywhere\" for somebody who walks around."),
                ('person("ana", "girl-curls", at="the_corner", does="flies")',
                 "stopped. Nobody can do \"flies\" yet. It's one of these: \"cheers\", \"dances\", \"jogs\", \"chats\"."),
                ('person("ana", "girl-curls", walks="the_round", does="dances")', "stopped. Ana can't walk around and do \"dances\" at the same time, so take one of the two out."),
                ('person("ana", "girl-curls", at="the_corner", pace="run")', "stopped. It doesn't say where ana runs. Write walks=\"the_track\" with the name of a line from your map."),
                ('person("ana", "girl-curls", walks="the_round", pace="fast")', "stopped. Pace is \"run\" for somebody who runs, and you leave it out for everybody else."),
                ('person("ana", "girl-curls", at=300)', "stopped. At is the name of a spot from your map in quotes, like at=\"the_corner\"."),
                ('thing("rock")', "stopped. It doesn't say where rock is. Write at=\"by_the_tree\" with the name of a spot from your map."),
                ('thing("rock", at="by_the_tree", size=0)', "stopped. Size is a number between 0.1 and 10, and 1 is as big as the picture is in a game."),
                ('person("ana", "girl-curls", at="the_corner"); thing("ana", "rock", at="by_the_tree")',
                 "stopped. There's a person called ana already, so give this one another name, like thing(\"ana-2\", \"rock\")."),
                ('person("ana", "girl-curls", walks=True)', "stopped. Walks is the name of a line in quotes, or \"anywhere\"."),
                ('person("girl-curls", walks="anywhere"); person("girl-curls", walks="anywhere")',
                 "stopped. There's a person called girl-curls already, so give this one another name, like person(\"girl-curls-2\", \"girl-curls\").")):
            with self.subTest(written=written):
                self.write("island.py", "from grape import person\n\n%s\n" % written)
                grape._forget()
                with self.assertRaises((TypeError, ValueError)) as stopped:
                    exec(written, {"person": grape.person, "thing": grape.thing})
                error = "%s: %s" % (type(stopped.exception).__name__, stopped.exception)
                self.assertEqual(errors.crash(self.folder, "load", error, 'File "island.py", line 3')["say"], "island.py line 3 " + said)
        grape._forget()

    def test_island_json(self):
        at = manifest.called(self.folder) + "/island.json"
        for old, new, line, said in (
                ('"owner": "you",', '"owner": "you"', 4, "island.json line 4 needs a comma at the end."),
                ('"map": "atc-1"', '"map": "atc-1",', 5, "island.json line 5 has a comma at the end, and the last one never gets a comma."),
                ('"name"', '"nmae"', 2, '%s has "nmae" in it, and there\'s no field called that. Did you mean "name"?' % at),
                ('"owner": "you"', '"spot": "spanich"', 4, '"spot" in %s says "spanich", and there\'s no spot called that. Did you mean "spanish"?' % at),
                ('"owner": "you"', '"people_say": {"rough": "The next one is on April 16, 2040."}', 4,
                 '"rough" of "people_say" in %s has April 16, 2040 in it, so write it like this, and it\'s gone by itself after that day: '
                 '{"text": "The next one is on April 16, 2040.", "until": "2040-04-16"}' % at),
                ('"name": "My First Island",', "", None, '%s needs a "name", like this: "name": "Chess Club"' % at),
        ):
            with self.subTest(new=new):
                got, = self.json(old, new)
                self.assertEqual((got["say"], got["link"]), (said, at + (":%d" % line if line else "")))
                with open(os.path.join(self.folder, "island.json"), encoding="utf-8") as f:
                    self.assertEqual(got["code"], f.read().split("\n")[line - 1].strip() if line else "")
                shutil.copyfile(os.path.join(pump.TEMPLATE, "starter", "island.json"), os.path.join(self.folder, "island.json"))

    def test_a_map_with_a_typo_in_it(self):
        self.assertEqual(errors.no_map(self.folder, "atc1", errors.closest("atc1", ["atc-1", "plaza-1"]))["say"],
                         "island.json line 5 names the map atc1, and there's no map called that. Did you mean atc-1?")

    def test_a_file_with_a_name_python_already_uses(self):
        self.write("random.py", "x = 1\n")
        got = errors.in_the_json(self.folder, manifest.faults(self.folder))
        at = manifest.called(self.folder)
        self.assertEqual([(e["say"], e["link"]) for e in got],
                         [("Python already has something called random, so give %s/random.py another name." % at, at + "/random.py")])


if __name__ == "__main__":
    unittest.main()
