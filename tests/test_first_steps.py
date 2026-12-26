"""Checks the twelve things in everybody's lighthouse: that the shortest one gets through all of them, one after the
other, that it doesn't matter how somebody writes it, and that the mistakes people make come out as a sentence that helps.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
import unittest.mock

from tests import pump
from tools import steps

FINISHED = os.path.join(pump.REPO, "template", "lighthouse")

# the shortest lighthouse that does everything, as what somebody adds for each of the twelve: (file, what gets replaced, with what)
SAILOR = '''from grape import on_talk, person
from vine import say

person("pete", "sailor", at=(360, 412), label="Pete")


@on_talk("pete")
def pete():
    yield say("My feet are still wet.", who="pete")
'''
PARTS = (
    (("island.py", "", SAILOR),),
    (("island.py", "import say", "import choose, get, say, set_flag"),
     ("island.py", "def pete():\n", '''def pete():
    flags = yield get("flags")
    if "fish" in flags:
        yield say("You're the one with the fish.", who="pete")
        return
    if "soup" in flags:
        yield say("The soup is all gone.", who="pete")
        return
'''),
     ("island.py", 'still wet.", who="pete")\n', '''still wet.", who="pete")
    pick = yield choose(["Eat some fish", "Eat some soup"])
    if pick == 0:
        yield set_flag("fish")
    else:
        yield set_flag("soup")
''')),
    (("island.py", "say, set_flag\n", "say, set_flag, sound\n"),
     ("island.py", 'set_flag("soup")\n', '''set_flag("soup")


@on_talk("bell")
def bell():
    yield sound("bell")
''')),
    (("island.py", "import on_talk", "import island, on_talk"),
     ("island.py", "set_flag, sound\n", "set_flag, sound\n\nfrom lighthouse import Boats\n"),
     ("island.py", 'sound("bell")\n', '''sound("bell")


person("olga", "grandmother", at=(292, 255), label="Olga")
island(host="olga", game=Boats, hello=["I can't find my glasses. Can you look after the boats?"])
'''),
     ("lighthouse.py", "", '''from minigame import Game


class Boats(Game):
    title = "Boats in the dark"
    how = "Help the boats."
''')),
    (("lighthouse.py", "import Game\n", "import Actor, Game\n"),
     ("lighthouse.py", "boats.\"\n", '''boats."
    scene = "stage"
    darkness = 0.9

    def start(self):
        self.lamp = Actor(None, 320, 120, shines=70)

    def update(self, dt):
        if self.mouse:
            self.lamp.toward(self.mouse[0], self.mouse[1], 8)
''')),
    (("lighthouse.py", "from minigame", "import random\n\nfrom minigame"),
     ("lighthouse.py", "shines=70)\n", '''shines=70)
        self.boats = []
        self.every(2, self.one_more)

    def one_more(self):
        self.boats.append(Actor("ship", random.choice([0, 640]), random.randint(40, 170), shines=6))
'''),
     ("lighthouse.py", "self.mouse[1], 8)\n", '''self.mouse[1], 8)
        for boat in list(self.boats):
            boat.toward(320, 200, 0.5)
''')),
    (("lighthouse.py", "Actor, Game", "Actor, Game, distance"),
     ("lighthouse.py", "            boat.toward(320, 200, 0.5)\n", '''            if distance(boat, self.lamp) < 70:
                if boat.toward(320, 262, 1.5):
                    self.good(boat, 10)
                    self.boats.remove(boat)
                    boat.remove()
''')),
    (("lighthouse.py", "shines=70)\n", '''shines=70)
        self.rock = Actor("rock", 100, 240)
        self.other = Actor("rock", 540, 240)
'''),
     ("lighthouse.py", "                    boat.remove()\n", '''                    boat.remove()
            else:
                near = self.rock
                if boat.x > 320:
                    near = self.other
                if boat.toward(near.x, near.y, 0.6):
                    self.bad(boat, "Oh no!")
                    self.boats.remove(boat)
                    boat.remove()
''')),
    (("lighthouse.py", "self.every(2, self.one_more)\n", '''self.every(2, self.one_more)
        self.far = 70
        self.after(30, self.mist)

    def mist(self):
        self.call("Here comes the fog")
        self.lamp.shines = 45
        self.far = 45
        Actor("fog", 200, 150, scale=3, alpha=0.5, layer="screen")
'''),
     ("lighthouse.py", "self.lamp) < 70", "self.lamp) < self.far")),
    (("lighthouse.py", 'scene = "stage"\n', 'scene = "stage"\n    clock = 90\n    goals = (60, 120, 200)\n'),
     ("island.py", 'after the boats?"])', 'after the boats?"], after=["I found my glasses!"], lost="They can all swim, right?")')),
    (("lighthouse.py", "shines=6))\n", '''shines=6))
        if self.level >= 2 and random.randint(1, 3) == 1:
            self.boats[-1].picture = "pirate"
'''),
     ("lighthouse.py", "                    self.good(boat, 10)\n", '''                    if boat.picture == "pirate":
                        self.bad(boat, "Who are you?")
                    else:
                        self.good(boat, 10)
'''),
     ("lighthouse.py", '                    self.bad(boat, "Oh no!")\n', '''                    if boat.picture == "ship":
                        self.bad(boat, "Oh no!")
''')),
    (("lighthouse.py", "boats.\"\n", 'boats."\n    my_rule = "The light goes out for a second when you hit the bell."\n'),),
)


# one from somebody who knows Python: another class for the ships, the arrow keys, a clock of its own, lives, and a light that's a picture on a bright night
ANOTHER = {"island.py": '''from grape import island, on_talk, person
from vine import choose, get, say, set_flag, sound
from lighthouse import Ships


@on_talk("captain")
def talk():
    known = yield get("flags")
    if "likes_boats" in known:
        yield say("There's the one who likes boats.", who="captain")
        return
    if "gets_sick" in known:
        yield say("Don't look at the waves, then you won't get sick.", who="captain")
        return
    yield say("Hey. Do you like boats?", who="captain")
    a = yield choose(["Yes", "They make me sick"])
    if a == 0:
        yield set_flag("likes_boats")
    else:
        yield set_flag("gets_sick")
    yield say("Thought so.", who="captain")


@on_talk("bell")
def bell():
    yield say("DING DONG")
    yield sound("bell")

person("captain", "sailor", at=(372, 416), label="Captain Ben")
person("old_lady", "grandmother", at=(300, 258), label="The keeper")
island(host="old_lady", game=Ships, hello=["I can't see that well anymore. Can you look for the ships?"],
       after=["You have good eyes."], lost="Maybe you need glasses too.")
''', "lighthouse.py": '''import math
import random
from minigame import Actor, Game, distance


class Ship(Actor):
    wind = 0.5

    def steer(self, game):
        if distance(self, game.beam) < game.wide:
            self.angle = 0
            return self.toward(320, 262, 1.2)
        nearest = min(game.stones, key=lambda s: distance(self, s))
        self.angle = 8 * math.sin(game.time * 3)
        if self.toward(nearest.x, nearest.y, self.wind):
            game.sink(self)
        return False


class Ships(Game):
    title = "Eyes on the water"
    how = "Use the arrow keys to turn the lighthouse to the ships."
    my_rule = "The wind gets stronger all the time and pushes the ships faster."
    controls = [("arrows", "turn the light")]
    scene = "stage"
    clock = 60
    goals = (50, 150, 250)
    wide = 60
    lives = 8

    def start(self):
        self.stones = [Actor("rock", x, y) for x, y in ((90, 240), (230, 235), (410, 235), (550, 240))]
        self.beam = Actor("light", 320, 150, z=-50, scale=2.8, layer="floor", speed=420)
        self.fleet = []
        self.next_one = 1
        self.foggy = False

    def update(self, dt):
        self.beam.x = max(20, min(620, self.beam.x + self.arrows[0] * 7))
        self.beam.y = max(20, min(290, self.beam.y + self.arrows[1] * 7))
        if self.time > self.next_one:
            self.next_one = self.time + 3
            self.fleet.append(self.launch())
            Ship.wind += 0.02
        if self.time > 30 and not self.foggy:
            self.foggy = True
            self.call("It's getting foggy")
            self.beam.scale = 1.9
            self.wide = 42
            for i in range(4):
                Actor("fog", 100 + i * 150, 150, layer="air", alpha=0.5)
        for ship in self.fleet:
            if ship.steer(self):
                self.docked(ship)
        self.fleet = [s for s in self.fleet if not s.gone]

    def launch(self):
        kind = "pirate" if self.level >= 2 and random.random() < 0.4 else "ship"
        return Ship(kind, random.choice([0, 640]), random.randrange(40, 180))

    def docked(self, ship):
        if ship.picture == "pirate":
            self.bad(ship, "Pirates!")
            self.lives -= 1
        else:
            self.good(ship)
        ship.remove()

    def sink(self, ship):
        if ship.picture == "ship":
            self.bad(ship)
            self.lives -= 1
            self.shake()
        ship.remove()
'''}


def shortest(n):
    """Its two files after the first n of the twelve."""
    files = {"island.py": "", "lighthouse.py": ""}
    for part in PARTS[:n]:
        for name, old, new in part:
            files[name] = files[name].replace(old, new, 1) if old else new
    return files


def folder_with(at, files):
    """A lighthouse with that code in it, the way play.py makes one."""
    shutil.copytree(FINISHED, at, ignore=shutil.ignore_patterns("*.py", "__pycache__"), dirs_exist_ok=True)
    for name, code in files.items():
        with open(os.path.join(at, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(code)
    return at


class ALighthouse(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.home, True)
        self.addCleanup(pump.load, "skeleton")

    def look(self, files, name="maya"):
        return steps.look(folder_with(os.path.join(self.home, name), files))


class OneAfterTheOther(ALighthouse):
    def test_every_part_makes_one_more_work(self):
        for n in range(len(steps.THINGS) + 1):
            got = self.look(shortest(n))
            works = got["works"]
            with self.subTest(n=n, said=got["say"]):
                self.assertEqual(len(steps.left(works)), 12 - n, works)
                self.assertTrue(all(works[:n]), works)
                self.assertEqual(got["say"] is None, n == 12)

    def test_the_finished_one_does_all_of_it(self):
        got = steps.look(FINISHED)
        self.assertEqual((steps.left(got["works"]), got["say"], got["copied"], steps.missing(got)), ([], None, None, ""))

    def test_it_does_not_matter_how_somebody_writes_it(self):
        got = self.look(ANOTHER)
        self.assertEqual((steps.left(got["works"]), got["say"], got["copied"]), ([], None, None))

    def test_every_line_at_the_end_of_the_page_works(self):
        around, _, leads = steps.MORE_ON_THE_ISLAND.partition("# Somebody walks ahead")
        files = shortest(12)
        for old, new in (("import island, on_talk, person", "import island, on_talk, person, thing"), ("set_flag, sound\n", "set_flag, sound, lead_to\n"),
                         ('person("olga"', around + '\nperson("olga"'), ('    yield sound("bell")\n', '    yield sound("bell")\n    %s\n' % leads.split("\n")[1].replace("ben", "pete"))):
            self.assertIn(old, files["island.py"])
            files["island.py"] = files["island.py"].replace(old, new)
        files["lighthouse.py"] = files["lighthouse.py"].replace("import Actor, Game", "import Actor, Ball, Game").replace(
            "    def start(self):\n", "    def start(self):\n" + textwrap.indent(steps.MORE_IN_THE_GAME, "        "))
        self.assertIn("lead_to", files["island.py"])
        got = self.look(files)
        self.assertEqual((steps.left(got["works"]), got["say"], got["starts"]), ([], None, "olga"))

    def test_everything_else_that_can_stand_around(self):
        files = shortest(12)
        files["island.py"] = files["island.py"].replace("import island, on_talk, person", "import island, on_talk, person, thing").replace("at=(292, 255)", 'at="host"').replace('person("olga"', '''person("ana", "girl-braids", walks="anywhere")
person("kim", "boy-hoodie", at="wreck", does="dances")
thing("crate", at="shed", size=2)
person("olga"''')
        files["lighthouse.py"] = files["lighthouse.py"].replace("import Actor, Game", "import Actor, Ball, Game, Line, crowd").replace("    def start(self):\n", '''    def start(self):
        self.ball = Ball("ball", 100, 262)
        self.ball.send(500, 262, 1.5)
        self.way = Line([(100, 200), (200, 150), (300, 220)], color="#f0bd5c")
        self.fans = crowd("far", rows=2, x=320, y=60, wide=300)
''')
        got = self.look(files)
        self.assertEqual((steps.left(got["works"]), got["say"], got["starts"]), ([], None, "olga"))

    def test_the_page_is_made_out_of_the_same_words(self):
        with open(steps.PAGE, encoding="utf-8") as f:
            self.assertEqual(f.read(), steps.page(), "run python tools/steps.py page")
        for to in re.findall(r"\]\(\.\./([^)]+)\)", steps.page()):
            self.assertTrue(os.path.isfile(os.path.join(pump.REPO, to)), to)
        pump.load("lighthouse", os.path.dirname(FINISHED))
        import lighthouse
        self.assertIn("you get the stars for %d, %d and %d" % lighthouse.Lighthouse.goals, steps.page())
        for n, thing in enumerate(steps.THINGS):
            self.assertNotRegex(steps.told(n), r"[`\]]|\.\.", thing.name)

    def test_the_map_has_every_spot_the_page_talks_about(self):
        self.assertLessEqual({"dock", "host", "bell", "shed", "wreck"}, set(steps.SPOTS), "the map lost a spot, so mend the map")

    def test_the_page_never_has_a_line_of_the_finished_one(self):
        with open(os.path.join(FINISHED, "lighthouse.py"), encoding="utf-8") as f:
            code = [line.strip() for line in f if len(line.strip()) > 25 and not line.strip().startswith(('"""', "scene"))]
        self.assertEqual([line for line in code if line in steps.page()], [])


class TheMistakes(ALighthouse):
    """What somebody hears for the mistakes people make: (after how many of the twelve, the file, what's there, what they wrote, what they hear)."""
    SAYS = (
        (1, "island.py", "(360, 412)", "(120, 200)", "Nobody stands near the dock. You put pete at 120 and 200"),
        (1, "island.py", "at=(360, 412)", 'walks="anywhere"', "because pete walks around. Take walks out and write at=(360, 412) instead."),
        (1, "island.py", '@on_talk("pete")', '@on_talk("peter")', "You call them pete in one place and peter in the other."),
        (1, "island.py", "yield say", "say", "has say without yield in front"),
        (1, "island.py", ', who="pete")', ")", "Nobody can see who is talking."),
        (2, "island.py", 'set_flag("soup")', 'set_flag("fish")', 'looks for "soup", and nothing writes that down. Put yield set_flag("soup") under the button that goes with it.'),
        (2, "island.py", 'with the fish.", who="pete")\n        return\n', 'with the fish.", who="pete")\n', "and then he still asks you again"),
        (2, "island.py", 'yield get("flags")', 'yield get("flag")', "Did you mean flags?"),
        (2, "island.py", '        yield set_flag("soup")\n', '        yield say("Okay.", who="pete")\n', 'looks for "soup", and nothing writes that down. Put yield set_flag("soup") under the button that goes with it.'),
        (2, "island.py", '    else:\n        yield set_flag("soup")\n', '        yield set_flag("soup")\n', 'When you press "Eat some soup", nothing gets written down'),
        (3, "island.py", 'yield sound("bell")', 'yield say("Ding.")', "You can press E at the bell, but nobody hears anything."),
        (3, "island.py", '@on_talk("bell")', '@on_talk("bel")', "Did you mean bell?"),
        (4, "island.py", 'island(host="olga"', 'dict(host="olga"', "Nobody starts your game yet."),
        (4, "island.py", "(292, 255)", "(190, 332)", "Nobody in front of the lighthouse opens your game."),
        (4, "island.py", "(292, 255)", '"shed"', "Nobody in front of the lighthouse opens your game."),
        (4, "island.py", "(292, 255)", '"hots"', "puts olga at hots, and there's no spot called that on your map. Did you mean host?"),
        (4, "island.py", 'host="olga"', 'host="host"', 'Write host="olga" in the brackets of island'),
        (5, "lighthouse.py", "    darkness = 0.9\n", "", "it's day, so nobody can see the light"),
        (5, "lighthouse.py", ", shines=70", "", "It's dark now, and nothing in your game shines."),
        (5, "lighthouse.py", "shines=70", "shine=70", "writes shine in the brackets of Actor, and the game's word for that is shines."),
        (5, "lighthouse.py", "darkness = 0.9", "dark = 0.9", "the game's word for that is darkness"),
        (5, "lighthouse.py", "self.mouse[0], self.mouse[1], 8", "self.mouse[0], 120, 8", "The light only goes left and right."),
        (5, "lighthouse.py", "def update(", "def updaet(", "Did you mean update?"),
        (5, "lighthouse.py", "        if self.mouse:\n    ", "", "it's None until somebody moves it"),
        (5, "lighthouse.py", "self.lamp.toward(self.mouse[0], self.mouse[1], 8)", "self.lamp = self.mouse", "write self.lamp.x = self.mouse[0]"),
        (5, "lighthouse.py", "self.lamp = Actor", "lamp = Actor", "makes lamp without self in front"),
        (6, "lighthouse.py", "[0, 640]", "[200, 400]", "Your ships start in the middle of the water"),
        (6, "lighthouse.py", "[0, 640]", "[0, 0]", "All of your ships come from the same side."),
        (6, "lighthouse.py", "self.one_more)", "self.one_more())", "every() needs only the name"),
        (6, "lighthouse.py", "boat.toward(320, 200, 0.5)", "pass", "There are ships at the edge, but they stay there."),
        (6, "lighthouse.py", "self.boats.append(Actor(", "boat = (Actor(", "goes through self.boats, and nothing ever gets put in there. Write self.boats.append(boat) where you make one."),
        (6, "lighthouse.py", "self.every(2, self.one_more)", "pass", "makes one_more, and nothing ever runs it. Write self.one_more() where it should happen, or put self.one_more into self.every or self.after in start."),
        (7, "lighthouse.py", "self.good(boat, 10)", "pass", "there are no points for it"),
        (7, "lighthouse.py", "< 70", "> 70", "Ships get home in the dark too."),
        (7, "lighthouse.py", "                    self.boats.remove(boat)\n                    boat.remove()\n", "", "A ship gets to the harbor and stays there."),
        (8, "lighthouse.py", 'self.bad(boat, "Oh no!")', "pass", "A ship gets to the rocks, and nothing happens."),
        (8, "lighthouse.py", '"Oh no!")\n                    self.boats.remove(boat)\n                    boat.remove()\n', '"Oh no!")\n', "A ship on the rocks is a mistake again and again"),
        (8, "lighthouse.py", "boat.toward(near.x, near.y, 0.6)", "boat.toward(random.choice([120, 520]), random.choice([20, 285]), 0.6)", "none of them got to a rock in 35 seconds"),
        (8, "lighthouse.py", "near = self.rock\n", "near = self.rok\n", "Did you mean .rock?"),
        (9, "lighthouse.py", "self.lamp.shines = 45", "pass", "Make its shines smaller"),
        (9, "lighthouse.py", 'Actor("fog", 200, 150, scale=3, alpha=0.5, layer="screen")', "pass", "there's no fog on the water"),
        (9, "lighthouse.py", ', layer="screen"', "", "nobody can see it, because the dark is over it"),
        (9, "lighthouse.py", "self.far = 45", "self.far = 70", "ships still sail home from as far away as before"),
        (9, "lighthouse.py", "self.after(30, self.mist)", "pass", "makes mist, and nothing ever runs it"),
        (10, "lighthouse.py", "(60, 120, 200)", "(200, 120, 60)", "The numbers in goals have to get bigger"),
        (10, "island.py", ', lost="They can all swim, right?"', "", "The keeper says the usual thing when you didn't get a star."),
        (11, "lighthouse.py", 'self.bad(boat, "Who are you?")', "self.good(boat, 10)", "counts like every other ship"),
        (11, "lighthouse.py", "self.level >= 2 and ", "", "The pirates come in the first year already."),
        (11, "lighthouse.py", "self.level >= 2", "self.level == 2", "but none in the fourth"),
        (11, "lighthouse.py", 'if boat.picture == "ship":', "if near:", "A pirate ship on the rocks is a mistake too, so nobody can do it right."),
        (12, "lighthouse.py", "The light goes out for a second when you hit the bell.", "Faster ships", "Write my_rule as a whole sentence"),
        (12, "lighthouse.py", "The light goes out for a second when you hit the bell.", "After a minute a sea monster opens its eye. It eats ships, and it's scared of the light!", "The finished one has the same rule already"),
        (12, "lighthouse.py", "my_rule", "my_rul", "the check looks for my_rule"),
    )

    def test_every_one_of_them(self):
        for n, file, right, wrong, hears in self.SAYS:
            with self.subTest(n=n, wrong=wrong):
                files = shortest(n)
                self.assertIn(right, files[file])
                files[file] = files[file].replace(right, wrong)
                # only up to that one, because the ones after it aren't there yet
                with unittest.mock.patch.object(steps, "LOOKS", steps.LOOKS[:n]):
                    got = self.look(files)
                self.assertIn(hears, (got["say"] or {}).get("say", ""))
                self.assertNotIn(True, (got["works"] or [None] * n)[n - 1:], "that one doesn't work now")

    def test_a_light_that_is_a_picture(self):
        for right, wrong, hears in (
                ('Actor("light"', 'Actor("lite"', "Did you mean light?"),
                ("self.beam.scale = 1.9", "pass", "Make its scale smaller"),
                ("self.wide = 42", "self.wide = 60", "ships still sail home from as far away as before"),
                ('Actor("fog", 100 + i * 150, 150', 'Actor("cloud", 100 + i * 150, 150', "asks for a picture called cloud, and there isn't one"),
                ("alpha=0.5", "alpha=0", "there's no fog on the water")):
            with self.subTest(wrong=wrong):
                self.assertIn(right, ANOTHER["lighthouse.py"])
                got = self.look(dict(ANOTHER, **{"lighthouse.py": ANOTHER["lighthouse.py"].replace(right, wrong)}))
                self.assertIn(hears, (got["say"] or {}).get("say", ""))

    def test_a_moon_and_a_lamp_that_shine_too(self):
        for more in ("Actor(None, 560, 40, shines=120)", 'Actor("buoy", 320, 200, shines=90)'):
            files = shortest(9)
            files["lighthouse.py"] = files["lighthouse.py"].replace("    def start(self):\n", "    def start(self):\n        %s\n" % more)
            self.assertEqual(steps.left(self.look(files)["works"]), [9, 10, 11], more)

    def test_one_mistake_takes_nothing_away(self):
        files = shortest(9)
        files["lighthouse.py"] = files["lighthouse.py"].replace("near = self.rock\n", "near = self.rok\n")
        works = self.look(files)["works"]
        self.assertEqual(steps.left(steps.since(works, [True] * 9 + [False] * 3)), [9, 10, 11])

    def test_something_that_never_ends(self):
        files = shortest(8)
        files["lighthouse.py"] = files["lighthouse.py"].replace("near = self.rock\n", "near = self.rock\n                while True: pass\n")
        got = steps.check(folder_with(os.path.join(self.home, "maya"), files), 5)
        self.assertIn("has a loop that never ends", got["say"]["say"])

    def test_a_slow_computer_gets_the_time_it_needs(self):
        start = "import sys, time; from tools import steps; steps.give_up_after(0.6 + time.process_time())\n"
        waits, loops = [subprocess.Popen([sys.executable, "-B", "-c", start + does], cwd=steps.REPO, stdout=subprocess.PIPE, text=True)
                        for does in ("time.sleep(2.5); print('done')", "while True: pass")]
        self.assertEqual((waits.communicate()[0].strip(), waits.returncode), ("done", 0))
        loops.communicate()
        self.assertEqual(loops.returncode, steps.ENDLESS)


class ACopy(ALighthouse):
    def finished(self):
        out = {}
        for name in ("island.py", "lighthouse.py"):
            with open(os.path.join(FINISHED, name), encoding="utf-8") as f:
                out[name] = f.read()
        return out

    def test_the_finished_one_with_other_names_and_numbers(self):
        files = {}
        for name, code in self.finished().items():
            for old, new in (("ships", "boats"), ("ship", "boat"), ("new_ship", "one_more"), ("make_light", "lamp"), ("rocks", "stones"), ("saved", "home_now"), ("keeper", "grandma"), ("sailor", "pete")):
                code = re.sub(r"\b%s\b(?!\")" % old, new, code)
            files[name] = re.sub(r"\b(\d\d)\b", lambda m: str(int(m[1]) + 3), code)
        self.assertEqual(steps.copied(folder_with(os.path.join(self.home, "maya"), files)),
                         "Most of your code is the same as the finished one's, so it doesn't count yet. Write those parts again by yourself, without looking.")

    def test_only_the_game(self):
        self.assertIn("the finished one's", steps.copied(folder_with(os.path.join(self.home, "maya"), dict(shortest(4), **{"lighthouse.py": self.finished()["lighthouse.py"]}))))

    def test_somebody_elses(self):
        zoe, maya = folder_with(os.path.join(self.home, "zoe"), shortest(12)), folder_with(os.path.join(self.home, "maya"), dict(shortest(12), **{"island.py": ANOTHER["island.py"]}))
        with unittest.mock.patch.object(steps, "others", lambda folder: [FINISHED, zoe]):
            self.assertIn("the same as the one from zoe", steps.copied(maya))

    def test_everybody_who_wrote_it_alone_is_fine(self):
        mine = [folder_with(os.path.join(self.home, "n%d" % n), shortest(n)) for n in range(1, 13)] + [folder_with(os.path.join(self.home, "ben"), ANOTHER)]
        self.assertEqual([steps.copied(folder) for folder in mine], [None] * 13)
        self.assertLess(max(steps.like(mine[-1], mine[-2]), steps.like(mine[-2], mine[-1]), steps.like(mine[-2], FINISHED)), 0.3)

    def test_it_is_said_when_everything_else_works(self):
        now = {"works": [True] * 12, "say": None, "copied": "Most of it is the same."}
        self.assertEqual(steps.missing(now), "Most of it is the same.")
        self.assertIn("Most of it is the same.", steps.news(None, now, "first/maya"))


if __name__ == "__main__":
    unittest.main()
