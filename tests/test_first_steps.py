"""Checks the eight tasks of everybody's lighthouse: that the answers get through all of them, one after the other,
that it doesn't matter how somebody writes it, and that the mistakes people make come out as a sentence that helps.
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
from tools import button, finished, make_first, steps

START = finished.TEMPLATE
FINISHED = finished.folder()

# the code after every task, and two other ways to write all of it. They're answers, so they're locked
OTHER_WAYS = {}
exec(finished.files()["others/lighthouses.py"], OTHER_WAYS)
PARTS, ANOTHER = OTHER_WAYS["PARTS"], OTHER_WAYS["ANOTHER"]


def shortest(n):
    """Its two files after the first n of the eight."""
    files = {"island.py": "", "lighthouse.py": ""}
    for part in PARTS[:n]:
        for name, old, new in part:
            files[name] = files[name].replace(old, new, 1) if old else new
    return files


def folder_with(at, files):
    """A lighthouse with that code in it, the way play.py makes one."""
    shutil.copytree(START, at, ignore=shutil.ignore_patterns("*.bin", "__pycache__", *button.NAMES), dirs_exist_ok=True)
    for name, code in files.items():
        with open(os.path.join(at, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(code)
    return at


def page(n):
    with open(os.path.join(pump.REPO, "first", "tasks", "%s.md" % n), encoding="utf-8") as f:
        return f.read()


class ALighthouse(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.home, True)
        self.addCleanup(pump.load, "skeleton")

    def look(self, files, name="maya"):
        return steps.look(folder_with(os.path.join(self.home, name), files))


class OneAfterTheOther(ALighthouse):
    def test_the_answer_of_every_task(self):
        for n in range(len(steps.THINGS) + 1):
            got = self.look({name: finished.files()["task-%d/%s" % (n, name)] for name in ("island.py", "lighthouse.py")} if n else {})
            with self.subTest(task=n, said=got["say"]):
                self.assertEqual(got["works"], [True] * n + [False] * (8 - n))
                self.assertEqual(steps.missing(got).startswith("Task %d (" % (n + 1)), n < 8)

    def test_every_part_makes_one_more_work(self):
        for n in range(len(steps.THINGS) + 1):
            got = self.look(shortest(n))
            works = got["works"]
            with self.subTest(n=n, said=got["say"]):
                self.assertEqual(len(steps.left(works)), 8 - n, works)
                self.assertTrue(all(works[:n]), works)
                self.assertEqual(got["say"] is None, n == 8)

    def test_the_finished_one_does_all_of_it(self):
        got = steps.look(FINISHED)
        self.assertEqual((steps.left(got["works"]), got["say"], steps.missing(got)), ([], None, ""))

    def test_the_repo_for_new_members_can_count_them_too(self):
        # only a part of the files goes into First-Island, and everything steps.py needs has to be one of them
        if not os.path.exists(os.path.join(make_first.REPO, ".git")):
            self.skipTest("Git knows which files belong in there, and this copy came without it")
        to = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, to, True)
        make_first.make(to)
        got = subprocess.run([sys.executable, "tools/steps.py", "finished"], cwd=to, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(got.returncode, 0, got.stdout + got.stderr)

    def test_it_does_not_matter_how_somebody_writes_it(self):
        got = self.look(ANOTHER)
        self.assertEqual((steps.left(got["works"]), got["say"]), ([], None))

    def test_every_line_on_the_last_two_pages_works(self):
        files = shortest(8)
        said = re.findall(r"^\| `([^`]+)` \|", page(8), re.M)
        self.assertEqual(len(said), 8)
        people = re.findall(r"`(person\([^`]+\))`", page("extra"))
        self.assertEqual(len(people), 2)
        files["island.py"] = files["island.py"].replace('person("olga"', "\n".join(people) + '\nperson("olga"')
        files["lighthouse.py"] = files["lighthouse.py"].replace("    def start(self):\n", """    def fog(self):
        pass

    def start(self):
        self.whale = Actor("whale", 100, 250, shines=50)
        ship = Actor("barrel", 300, 40)
        %s
""" % "\n        ".join(said))
        got = self.look(files)
        self.assertEqual((steps.left(got["works"]), got["say"], got["starts"]), ([], None, "olga"))

    def test_everything_else_that_can_stand_around(self):
        files = shortest(8)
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

    def test_the_pages(self):
        front = os.path.join(pump.REPO, "tools", "first_island", "README.md")
        with open(front, encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(re.findall(r"^\| (\d)\. \[([^]]+)\]\(tasks/(\d)\.md\)", text, re.M), [(str(n), name, str(n)) for n, name in enumerate(steps.THINGS, 1)])
        for n, name in enumerate(steps.THINGS, 1):
            with self.subTest(task=n):
                self.assertTrue(page(n).startswith("# Task %d: %s\n" % (n, name)))
                self.assertNotRegex(steps.told(n - 1), r"`|\]\(|\*\*|</?(details|summary)|!\[", name)
        for n in list(range(1, 9)) + ["extra"]:
            for to in re.findall(r"\]\(((?!https:)[^)#]+)", page(n)):
                self.assertTrue(os.path.isfile(os.path.join(pump.REPO, "first", "tasks", to)), (n, to))

    def test_what_everybody_starts_with_says_where_every_task_goes(self):
        code = ""
        for name in ("island.py", "lighthouse.py"):
            with open(os.path.join(START, name), encoding="utf-8") as f:
                code += f.read()
        self.assertEqual(set(re.findall(r"# Task (\d)", code)), set("1234567"))

    def test_the_map_has_every_spot_the_pages_talk_about(self):
        self.assertLessEqual({"dock", "host", "bell", "shed", "wreck"}, set(steps.SPOTS), "the map lost a spot, so mend the map")


class TheMistakes(ALighthouse):
    """What somebody hears for the mistakes people make: (after how many of the eight, the file, what's there, what they wrote, what they hear)."""
    SAYS = (
        (1, "island.py", "(360, 412)", "(120, 200)", "Nobody stands near the dock. You put pete at 120 and 200"),
        (1, "island.py", "at=(360, 412)", 'walks="anywhere"', "because pete walks around. Take walks out and write at=(360, 412) instead."),
        (1, "island.py", '@on_talk("pete")', '@on_talk("peter")', "You call them pete in one place and peter in the other."),
        (1, "island.py", "yield say", "say", "has say without yield in front"),
        (1, "island.py", ', who="pete")', ")", "Nobody can see who is talking."),
        (2, "island.py", 'choose(["Eat some fish", "Eat some soup"])', 'choose("Eat some fish")', "choose needs its buttons in square brackets."),
        (2, "island.py", ', "Eat some soup"]', "]", "There's only one button."),
        (2, "island.py", "if pick == 0:", "if pick < 5:", "He says the same thing no matter which button you press."),
        (2, "island.py", "if pick == 0:", 'if pick == "Eat some fish":', "looks for the words on a button, but pick is a number. Write pick == 0 for the first button."),
        (2, "island.py", "yield choose", "choose", "has choose without yield in front, so it does nothing."),
        (3, "island.py", 'island(host="olga"', 'dict(host="olga"', "Nobody starts your game yet."),
        (3, "island.py", "(292, 255)", "(190, 332)", "Nobody in front of the lighthouse opens your game."),
        (3, "island.py", "(292, 255)", '"shed"', "Nobody in front of the lighthouse opens your game."),
        (3, "island.py", "(292, 255)", '"hots"', "puts olga at hots, and there's no spot called that on your map. Did you mean host?"),
        (3, "island.py", 'host="olga"', 'host="host"', 'Write host="olga" in the brackets of island'),
        (3, "lighthouse.py", "    clock = 90\n", "", "Your game never ends. Write clock = 90"),
        (3, "lighthouse.py", "    goals = (60, 120, 200)\n", "", "You didn't say yet how many points a star is."),
        (3, "lighthouse.py", "(60, 120, 200)", "(200, 120, 60)", "The numbers in goals have to get bigger"),
        (4, "lighthouse.py", "    darkness = 0.9\n", "", "it's day, so nobody can see the light"),
        (4, "lighthouse.py", ", shines=70", "", "It's dark now, and nothing in your game shines."),
        (4, "lighthouse.py", "shines=70", "shine=70", "writes shine in the brackets of Actor, and the game's word for that is shines."),
        (4, "lighthouse.py", "darkness = 0.9", "dark = 0.9", "the game's word for that is darkness"),
        (4, "lighthouse.py", "self.mouse[0], self.mouse[1], 8", "self.mouse[0], 120, 8", "The light only goes left and right."),
        (4, "lighthouse.py", "def update(", "def updaet(", "Did you mean update?"),
        (4, "lighthouse.py", "        if self.mouse:\n    ", "", "it's None until somebody moves it"),
        (4, "lighthouse.py", "self.lamp.toward(self.mouse[0], self.mouse[1], 8)", "self.lamp = self.mouse", "write self.lamp.x = self.mouse[0]"),
        (4, "lighthouse.py", "self.lamp = Actor", "lamp = Actor", "makes lamp without self in front"),
        (5, "lighthouse.py", "[0, 640]", "[200, 400]", "Your ships start in the middle of the water"),
        (5, "lighthouse.py", "[0, 640]", "[0, 0]", "All of your ships come from the same side."),
        (5, "lighthouse.py", "self.one_more)", "self.one_more())", "every() needs only the name"),
        (5, "lighthouse.py", "boat.toward(320, 200, 0.5)", "pass", "There are ships at the edge, but they stay there."),
        (5, "lighthouse.py", "self.boats.append(Actor(", "boat = (Actor(", "goes through self.boats, and nothing ever gets put in there. Write self.boats.append(boat) where you make one."),
        (5, "lighthouse.py", "self.every(2, self.one_more)", "pass", "makes one_more, and nothing ever runs it. Write self.one_more() where it should happen, or put self.one_more into self.every or self.after in start."),
        (6, "lighthouse.py", "self.good(boat, 10)", "pass", "there are no points for it"),
        (6, "lighthouse.py", "< 70", "> 70", "Ships get home in the dark too."),
        (6, "lighthouse.py", "                    self.boats.remove(boat)\n                    boat.remove()\n", "", "A ship gets to the harbor and stays there."),
        (7, "lighthouse.py", 'self.bad(boat, "Oh no!")', "pass", "A ship gets to the rocks, and nothing happens."),
        (7, "lighthouse.py", '"Oh no!")\n                    self.boats.remove(boat)\n                    boat.remove()\n', '"Oh no!")\n', "A ship on the rocks is a mistake again and again"),
        (7, "lighthouse.py", "boat.toward(near.x, near.y, 0.6)", "boat.toward(random.choice([120, 520]), random.choice([20, 285]), 0.6)", "none of them got to a rock in 35 seconds"),
        (7, "lighthouse.py", "near = self.rock\n", "near = self.rok\n", "Did you mean .rock?"),
        (8, "lighthouse.py", "The light goes out for a second when you hit the bell.", "Faster ships", "Write my_rule as a whole sentence"),
        (8, "lighthouse.py", "The light goes out for a second when you hit the bell.", "After a minute a sea monster opens its eye. It eats ships, and it's scared of the light!", "The finished one has the same rule already"),
        (8, "lighthouse.py", "my_rule", "my_rul", "the check looks for my_rule"),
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
                ('Actor("fog", 100 + i * 150, 150', 'Actor("cloud", 100 + i * 150, 150', "asks for a picture called cloud, and there isn't one"),
                ("ship.steer(self)", "False", "makes steer, and nothing ever runs it.")):
            with self.subTest(wrong=wrong):
                self.assertIn(right, ANOTHER["lighthouse.py"])
                got = self.look(dict(ANOTHER, **{"lighthouse.py": ANOTHER["lighthouse.py"].replace(right, wrong)}))
                self.assertIn(hears, (got["say"] or {}).get("say", ""))

    def test_a_moon_and_a_lamp_that_shine_too(self):
        for more in ("Actor(None, 560, 40, shines=120)", 'Actor("buoy", 320, 200, shines=90)'):
            files = shortest(7)
            files["lighthouse.py"] = files["lighthouse.py"].replace("    def start(self):\n", "    def start(self):\n        %s\n" % more)
            self.assertEqual(steps.left(self.look(files)["works"]), [7], more)

    def test_one_mistake_takes_nothing_away(self):
        files = shortest(7)
        files["lighthouse.py"] = files["lighthouse.py"].replace("near = self.rock\n", "near = self.rok\n")
        works = self.look(files)["works"]
        self.assertEqual(steps.left(steps.since(works, [True] * 7 + [False])), [7])

    def test_something_that_never_ends(self):
        files = shortest(7)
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


if __name__ == "__main__":
    unittest.main()
