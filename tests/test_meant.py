"""Checks what somebody hears when they mistype one line, which happens to everybody all the time.

Each one changes a line of an island that works, and the sentence has to name that line and say what to do.
"""
import os
import shutil
import tempfile
import unittest

from tests import pump
from tools import errors, meant

ISLAND = """from grape import island, on_talk, person
from boats import Boats
from vine import choose, get, say, set_flag

person("ben", "sailor", at=(360, 412), label="Ben")


@on_talk("ben")
def ben():
    flags = yield get("flags")
    if "swim" in flags:
        yield say("You're the one who can swim.", who="ben")
        return
    pick = yield choose(["Yes", "No"], prompt="Can you swim?")
    if pick == 0:
        yield set_flag("swim")
    else:
        yield say("Me neither.", who="ben")
        yield set_flag("noswim")


island(host="ana", game=Boats, hello=["Can you hold the light?"])
"""
BOATS = """import random

from minigame import Actor, Game


class Boats(Game):
    title = "Boats"
    clock = 90
    goals = 100, 200, 300
    darkness = 0.9

    def start(self):
        self.light = Actor(None, 320, 150, shines=60)
        self.ships = []
        self.every(2, self.new_ship)

    def new_ship(self):
        ship = Actor("ship", random.choice([0, 640]), 90, shines=6)
        ship.rock = 100
        self.ships.append(ship)

    def update(self, dt):
        if self.mouse:
            self.light.x = self.mouse[0]
        for ship in self.ships:
            if ship.near(self.light, 60):
                if ship.toward(320, 262, 2):
                    self.good(ship, 10)
                    ship.remove()
            else:
                ship.toward(ship.rock, 250, 1)
"""

# what the line was, what they wrote, and what they hear about it. None takes the line out
READING = (
    ("from vine import choose, get, say, set_flag", "From vine import choose, get, say, set_flag", "writes From with a big letter, and python only knows from with small ones."),
    ("from vine import choose, get, say, set_flag", "from vine ipmort choose, get, say, set_flag", "has ipmort in it. Did you mean import?"),
    ("from vine import choose, get, say, set_flag", "from vine import choose get, say, set_flag", "is missing a comma between choose and get."),
    ('person("ben", "sailor", at=(360, 412), label="Ben")', 'person("ben", "sailor", at=(360, 412) label="Ben")', "is missing a comma between ) and label."),
    ('person("ben", "sailor", at=(360, 412), label="Ben")', 'person("ben" "sailor", at=(360, 412), label="Ben")', 'is missing a comma between "ben" and "sailor".'),
    ('person("ben", "sailor", at=(360, 412), label="Ben")', 'person("ben", "sailor", at=("356", 424), label="Ben")', "has quotes around a number, so python reads it as text. Take the quotes away."),
    ('@on_talk("ben")', 'on_talk("ben")', "needs an @ in front of on_talk."),
    ('@on_talk("ben")', '    @on_talk("ben")', "has 4 spaces in front of it, and it needs none. Click on that line and press Shift and Tab."),
    ("def ben():", "def ben()", "needs a : at the end."),
    ("def ben():", "def ben();", "has a ; at the end, and it needs a : there."),
    ('    flags = yield get("flags")', '    flags == yield get("flags")', "has two = signs, and that only asks if two things are the same. One = is enough to change something."),
    ('    flags = yield get("flags")', '    flags: yield get("flags")', "has a : where an = goes."),
    ('    flags = yield get("flags")', '    flags yield get("flags")', "has something python can't read."),
    ('    flags = yield get("flags")', '   flags = yield get("flags")', "has 3 spaces in front of it, and it needs 4."),
    ('    if "swim" in flags:', 'if "swim" in flags:', "has no spaces in front of it, and it needs 4. Click in front of the first word there and press Tab."),
    ('    if "swim" in flags:', '    If "swim" in flags:', "writes If with a big letter, and python only knows if with small ones."),
    ("        return", "    return", "ends the function, so line 14 never runs. Move the return four spaces to the right, and then it belongs to the if."),
    ("        return", "        retrun", "has retrun in it. Did you mean return?"),
    ('    pick = yield choose(["Yes", "No"], prompt="Can you swim?")', '    pick = yield choose(["Yes" "No"], prompt="Can you swim?")', 'is missing a comma between "Yes" and "No".'),
    ('    pick = yield choose(["Yes", "No"], prompt="Can you swim?")', '    pick = yield choose("Yes", "No"], prompt="Can you swim?")', 'has a ] and no [ that goes with it. The [ goes in front of "Yes".'),
    ('    pick = yield choose(["Yes", "No"], prompt="Can you swim?")', '    pick = yield choose(["Yes", "No"]. prompt="Can you swim?")', "has a dot where a comma goes."),
    ("    if pick == 0:", "    if pick = 0:", "has one = where it needs two, because == is how you ask if two things are the same."),
    ("    else:", "    esle:", "has esle in it. Did you mean else?"),
    ("    else:", "        else:", "has 8 spaces in front of it, and it needs 4. Click on that line and press Shift and Tab."),
    ('        yield say("Me neither.", who="ben")', '        yield say"Me neither.", who="ben")', 'has a ) and no ( that goes with it. The ( goes in front of "Me neither.".'),
    ('        yield say("Me neither.", who="ben")', '        yield say(Me neither, who="ben")', "has Me and neither next to each other. If that's text it needs quotes around it, and if it's two things they need a comma between them."),
    ('        yield say("Me neither.", who="ben")', "        yield say('I can't.', who=\"ben\")", "has a ' in the middle of its text, and the text ends there. Put \" around the text instead."),
    ("class Boats(Game):", "class Boats(Game);", "has a ; at the end, and it needs a : there."),
    ('    title = "Boats"', "    title = Save the boats", 'needs quotes around its words, like title = "Save the boats".'),
    ('    title = "Boats"', '    title "Boats"', "is missing an = after title."),
    ('    title = "Boats"', '    title: "Boats"', "has a : where an = goes."),
    ('    title = "Boats"', '    title == "Boats"', "has two = signs, and that only asks if two things are the same."),
    ("    clock = 90", '    clock = "90"', "has quotes around a number, so python reads it as text."),
    ("    goals = 100, 200, 300", '    goals = "100", "200", "300"', "has quotes around a number, so python reads it as text."),
    ("    goals = 100, 200, 300", "    goals = 100 200, 300", "is missing a comma between 100 and 200."),
    ("    goals = 100, 200, 300", "    goal = 100, 200, 300", "makes goal, and every game calls that goals. Write it the same way."),
    ("    darkness = 0.9", "    drakness = 0.9", "has drakness = 0.9, and the game's word for that is darkness."),
    ("    def start(self):", "    def start(slef):", "has slef in its brackets, and it has to be self."),
    ("    def start(self):", "def start(self):", "has no spaces in front of it, and it needs 4."),
    ("        self.light = Actor(None, 320, 150, shines=60)", "    light = Actor(None, 320, 150, shines=60)", "has to start further to the right if it belongs to line 12. If it doesn't, line 12 has nothing in it yet."),
    ("        self.light = Actor(None, 320, 150, shines=60)", "        self.light = Actor(None 320, 150, shines=60)", "is missing a comma between None and 320."),
    ("        self.light = Actor(None, 320, 150, shines=60)", '        self.light = Actor(None, "320", 150, shines=60)', "has quotes around a number, so python reads it as text."),
    ("        self.ships = []", "        self.ships == []", "has two = signs"),
    ("        self.every(2, self.new_ship)", '        self.every("2", self.new_ship)', "has quotes around a number"),
    ("        self.every(2, self.new_ship)", "        self.every(2 self.new_ship)", "is missing a comma between 2 and self."),
    ('        ship = Actor("ship", random.choice([0, 640]), 90, shines=6)', '        ship = Actor("ship", random.choice(["0", 640]), 90, shines=6)', "has quotes around a number"),
    ("            self.light.x = self.mouse[0]", '            self.light.x = self.mouse["0"]', "has quotes around a number"),
    ("            if ship.near(self.light, 60):", "            if ship.near(self.light, 60) && ship.x > 3:", "has && in it, and python writes that and."),
    ("            else:", "        else:", "belongs to the for and not to an if. Move the else and what's under it four spaces to the right."),
)

# how the line starts, what stands there instead, the line where the game stops, what its python says, and what they hear about that line
PLAYING = (
    ("        self.ships = []", None, "        for ship in", "AttributeError: 'Boats' object has no attribute 'ships'",
     "uses self.ships, and nothing in your game makes it. Write self.ships = [] in start."),
    ("        self.ships = []", "        self.ships = ()", "        self.ships.append", "AttributeError: 'tuple' object has no attribute 'append'",
     "uses .append on something with round brackets, and that only works with square ones. Make it like self.things = []."),
    ("        for ship in", "        for ship in self.ship:", "        for ship in", "AttributeError: 'Boats' object has no attribute 'ship'",
     "uses .ship, and your game has nothing called that. Did you mean .ships?"),
    ("    def new_ship(self):", "    def newship(self):", "        self.every(2", "AttributeError: 'Boats' object has no attribute 'new_ship'",
     "uses .new_ship, and your game has nothing called that. Did you mean .newship?"),
    ("    def new_ship(self):", "    def hello(self):", "        self.every(2", "AttributeError: 'Boats' object has no attribute 'new_ship'",
     "uses self.new_ship, and there's no function called that in your game. Write def new_ship(self): and what it does."),
    ('        ship = Actor("ship"', '        shi = Actor("ship", 0, 90)', "        ship.rock = 100", "NameError: name 'ship' isn't defined",
     "uses ship, and line 18 calls it shi. Write it the same way in both places."),
    ('        ship = Actor("ship"', None, "        ship.rock = 100", "NameError: name 'ship' isn't defined",
     "uses ship, and nothing over it makes one. Write ship = in front of what it is, like ship = Actor(...)."),
    ("        for ship in", "        for sihp in self.ships:", "            if ship.near(", "NameError: name 'ship' isn't defined",
     "uses ship, and line 25 calls it sihp. Write it the same way in both places."),
    ("        for ship in", "        if self.ships:", "            if ship.near(", "NameError: name 'ship' isn't defined",
     'uses ship, and this function doesn\'t know which one. Write "for ship in self.ships:" over it, and move what you do with each ship under that line.'),
    ("        ship.rock = 100", "        ship.rcok = 100", "                ship.toward(ship.rock", "AttributeError: 'Actor' object has no attribute 'rock'",
     "uses .rock, and it has nothing called that. Did you mean .rcok?"),
    ("        ship.rock = 100", None, "                ship.toward(ship.rock", "AttributeError: 'Actor' object has no attribute 'rock'",
     "uses .rock, and it has nothing called that. Give it one where you make it, like ship.rock = 1."),
    ("            self.light.x = ", "            self.light.x = self.mouse(0)", "            self.light.x = ", "TypeError: 'tuple' object isn't callable",
     "needs square brackets here. Write self.mouse[0]."),
    ("            if ship.near(", "            if ship.near(self.light. self.light.shines):", "            if ship.near(", "AttributeError: 'Actor' object has no attribute 'self'",
     "has a dot where a comma goes, right in front of self."),
    ("    flags = yield get(", None, '    if "swim" in flags:', "NameError: name 'flags' isn't defined",
     'looks into flags, and nothing over it says what that is. Write flags = yield get("flags") first.'),
    ("    pick = yield choose(", '    pcik = yield choose(["Yes", "No"])', "    if pick == 0:", "NameError: name 'pick' isn't defined",
     "uses pick, and line 14 calls it pcik. Write it the same way in both places."),
    ("    pick = yield choose(", '    yield choose(["Yes", "No"])', "    if pick == 0:", "NameError: name 'pick' isn't defined", None),
    ("    pick = yield choose(", None, "    if pick == 0:", "NameError: name 'pick' isn't defined",
     "asks about pick, and nothing over it gives it a value. Write a line with pick = first."),
    ("from vine import", None, "    flags = yield get(", "NameError: name 'get' isn't defined",
     'uses get, but this file never imports it. Put "from vine import choose, get, say, set_flag" at the top.'),
)


class WhatSomebodyMistypes(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(dir=pump.REPO)
        self.addCleanup(shutil.rmtree, self.folder, True)

    def write(self, right, wrong):
        """The island with that one line changed, as (the file, the line's number)."""
        at = None
        # whoever writes about a ship has drawn one
        os.makedirs(os.path.join(self.folder, "art"), exist_ok=True)
        open(os.path.join(self.folder, "art", "ship.png"), "wb").close()
        for name, code in (("island.py", ISLAND), ("boats.py", BOATS)):
            rows = code.split("\n")
            here = next((n for n, row in enumerate(rows, 1) if row.startswith(right)), 0)
            if here:
                at = name, here
                rows[at[1] - 1:at[1]] = [] if wrong is None else [wrong]
            with open(os.path.join(self.folder, name), "w", encoding="utf-8") as f:
                f.write("\n".join(rows))
        self.assertTrue(at, right)
        return at

    def test_the_island_itself_is_fine(self):
        self.write("def ben():", "def ben():")
        self.assertEqual(errors.in_the_code(self.folder), [])

    def test_every_one_names_the_line_and_says_what_to_do(self):
        for right, wrong, hears in READING:
            with self.subTest(wrong=wrong):
                name, line = self.write(right, wrong)
                got = errors.in_the_code(self.folder)
                self.assertTrue(got)
                self.assertTrue(got[0]["say"].startswith("%s line %d %s" % (name, line, hears)), got[0]["say"])

    def test_what_only_breaks_while_the_game_runs(self):
        for right, wrong, stops, error, hears in PLAYING:
            with self.subTest(right=right, wrong=wrong):
                name, _ = self.write(right, wrong)
                with open(os.path.join(self.folder, name), encoding="utf-8") as f:
                    line = next(n for n, row in enumerate(f, 1) if row.startswith(stops))
                got = errors.crash(self.folder, "talk:ben", error, 'File "islands/mine/%s", line %d, in it' % (name, line))
                if hears is None:
                    # the line that asks is the one to change, and not the one that breaks
                    self.assertEqual(got["say"], "%s line %d asks something and doesn't keep the answer. Write pick = in front of yield, because that's what line %d looks at." % (name, line - 1, line))
                else:
                    self.assertEqual(got["say"], "%s line %d %s" % (name, line, hears))

    def test_a_file_with_two_mistakes_says_the_first_one(self):
        self.write("def ben():", "def ben()")
        path = os.path.join(self.folder, "island.py")
        with open(path, encoding="utf-8") as f:
            code = f.read()
        with open(path, "w", encoding="utf-8") as f:
            f.write(code.replace("    else:", "    else"))
        self.assertEqual(errors.in_the_code(self.folder)[0]["say"], "island.py line 9 needs a : at the end.")

    def test_a_loop_that_looks_like_a_tree_does_not_take_long(self):
        rows = ["def a():"] + ["    x%d = %d" % (n, n) for n in range(300)] + ["  y = 1"]
        self.assertEqual(meant.spaces(rows, 302), (302, 4, None))
