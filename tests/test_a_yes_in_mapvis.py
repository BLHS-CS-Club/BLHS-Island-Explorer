"""Somebody types new, and MAPVIS knows which of their ideas has a yes."""
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

import play
from tests import test_handing_in as handing
from tests.test_picking import SOME, isle
from tools import errors, github, manifest, mapvis


def idea(title, says="yes", spot=None, slug=None):
    return {"slug": slug or github.slug(title), "title": title, "spot": spot, "idea": says}


class New:
    """The same with Git and with the download. Maya's first island doesn't matter in here, because MAPVIS is the one that says yes."""

    def setUp(self):
        super().setUp()
        self.patch(manifest, places=lambda: [dict(p, years={"calculus": 2, "physics": 1}.get(p["id"], 4)) for p in SOME], finished=lambda: {"band"})
        self.isles, self.there = [], "here"
        self.patch(mapvis, AT="https://mapvis.test", mine=lambda: (self.there, {"nick": "maya", "lighthouse": None, "islands": self.isles} if self.there == "here" else {}))

    def types(self, name=None, *answers):
        self.answers[:] = answers
        made = github.new_island(name)
        self.assertEqual(self.answers, [])
        return made, self.told()

    def gets(self, name=None, *answers):
        """What somebody reads who doesn't get a folder."""
        self.answers[:] = answers
        with self.assertRaises(SystemExit) as out:
            github.new_island(name)
        self.told()
        self.assertEqual(sorted(os.listdir(os.path.join(self.here, "islands"))), ["band"])
        return str(out.exception)

    def json_of(self, folder):
        return json.loads(handing.read(self.here, "islands/%s/island.json" % folder))

    def test_the_one_with_a_yes(self):
        self.isles = [idea("Physics", "waits", "physics"), idea("The Giant Wave", spot="calculus", slug="the-giant-wave")]
        made, said = self.types()
        self.assertEqual(made, "calculus")
        info = self.json_of("calculus")
        self.assertEqual({k: info[k] for k in ("name", "spot", "kind", "owner", "map")}, {"name": "Calculus", "spot": "calculus", "kind": "class", "owner": "maya", "map": "the-giant-wave"})
        self.assertIn("Your idea for The Giant Wave has a yes, so here comes your folder.", said)
        self.assertIn("People can take this class for two years, so your game needs two rounds.", said)
        # the others see in MAPVIS that it's taken
        self.assertNotIn("type  hand in  today", said)
        self.assertEqual(github.mine(), "calculus")
        self.assertEqual(manifest.faults(os.path.join(self.here, "islands", "calculus")), [])
        # and whoever types it twice hears that it's there
        made, said = self.types()
        self.assertEqual((made, said.strip().split("\n")[0]), ("calculus", "You have it already, it's islands/calculus."))

    def test_there_is_nothing_to_write_in_paint_txt(self):
        self.isles = [idea("Physics", spot="physics")]
        self.new("physics")
        self.assertEqual(handing.read(self.here, "islands/physics/paint.txt"),
                         "THINGS\nfirst_thing: first thing\nsecond_thing: second thing\nthird_thing: third thing\n\n%s\n" % manifest.FROM_MAPVIS)
        # and nothing in the folder sends him there
        for name in ("island.json", "island.py", "game.py"):
            self.assertNotIn("paint.txt", handing.read(self.here, "islands/physics/" + name))

    def test_what_comes_next_without_a_yes(self):
        self.assertIn("Pick a gray place on the ocean and answer the questions about it, and after the yes type  new  again.\n  https://mapvis.test", self.gets())
        for says, sentence in (("waits", "Nobody has answered your idea for Physics yet. Ask an owner of your group to look at it, and when it has a yes, type  new  again."),
                               ("not yet", "Read what they wrote about it, change it and ask again, and after the yes type  new  again."),
                               (None, "Answer the questions about it and press Ask for a yes, and after the yes type  new  again.")):
            with self.subTest(says=says):
                self.isles = [idea("Physics", says, "physics")]
                got = self.gets()
                self.assertIn(sentence, got)
                self.assertTrue(got.endswith("\n  https://mapvis.test/map/physics/idea"), got)
        # the one somebody can hear about next is the one that waits
        self.isles = [idea("Leo Club", None, "leo-club"), idea("Physics", "waits", "physics")]
        self.assertIn("Nobody has answered your idea for Physics yet.", self.gets())

    def test_more_than_one(self):
        self.isles = [idea("Physics", spot="physics"), idea("Leo Club", spot="leo-club"), idea("Yearbook", "waits", "yearbook")]
        self.assertIn("You didn't pick one, so nothing changed.", self.gets(None, ""))
        self.assertIn("Nobody has answered your idea for Yearbook yet.", self.gets("yearbook"))
        self.assertIn("You don't have an island called band in MAPVIS, only Physics, Leo Club and Yearbook.", self.gets("band"))
        made, said = self.types(None, "chess", "leo")
        self.assertEqual(made, "leo-club")
        self.assertIn("Which one, Physics or Leo Club?", said)
        self.assertEqual(self.types("PHYSICS")[0], "physics")

    def test_one_without_a_place_on_the_ocean(self):
        self.isles = [idea("chess club")]
        made, _ = self.types()
        self.assertEqual((made, self.json_of(made)["name"], self.json_of(made)["map"]), ("chess-club", "Chess Club", "chess-club"))
        self.assertNotIn("spot", self.json_of(made))

    def test_mapvis_does_not_know_this_computer(self):
        self.there = "no key"
        with self.assertRaises(mapvis.WhoIsIt) as out:
            github.new_island()
        self.assertIn("Type  python play.py connect , press the button on the page that opens, and then type  new  again.", str(out.exception))

    def test_mapvis_does_not_answer(self):
        self.there = "silent"
        self.assertIn("Check that you're online, and type  new  again in a minute.", self.gets())

    def test_a_class_people_take_again_every_year(self):
        self.patch(manifest, SPOTS=[dict(s, courses=["orchestra"]) if s["id"] == "yearbook" else s for s in manifest.SPOTS])
        self.isles = [idea("Yearbook", spot="yearbook")]
        self.types()
        self.assertIs(self.json_of("yearbook")["every_year"], True)
        folder = os.path.join(self.here, "islands", "yearbook")
        self.assertEqual(manifest.years("yearbook", manifest.read(folder).said), 4)

    def test_on_another_computer(self):
        """She handed it in from home, and now she sits at school."""
        self.git(self.ash, "switch", "-q", "-c", "calculus")
        handing.write(self.ash, isle("calculus", spot="calculus", owner="maya", map="calculus"))
        self.git(self.ash, "add", "-A")
        self.git(self.ash, "commit", "-q", "-m", "an island")
        self.git(self.ash, "push", "-q", "origin", "calculus")
        self.git(self.ash, "switch", "-q", "main")
        self.isles = [idea("Calculus", spot="calculus")]
        made, said = self.types()
        self.assertEqual((made, handing.read(self.here, "islands/calculus/island.py")), ("calculus", handing.HI % "Hi."))


class WithGit(New, handing.PretendGitHub):
    pass


class WithoutGit(New, handing.TheDownload):
    pass


class HowManyYears(unittest.TestCase):
    """People play a class as often as the schedule has a next one, and somebody who makes four rounds for it wants to know that."""

    def setUp(self):
        # not in islands, because other tests look at everything in there at the same time
        top = tempfile.mkdtemp()
        self.dir = os.path.join(top, "for-a-test")
        self.addCleanup(shutil.rmtree, top, ignore_errors=True)

    def says(self, code="", **said):
        handing.write(self.dir, {"island.py": code, "island.json": json.dumps(dict({"name": "Test", "about": "A test.", "map": "atc-1", "kind": "class", "classes": ["ap-calc-ab", "ap-calc-bc"]}, **said))})
        return errors.too_many_years(self.dir, manifest.read(self.dir))

    def test_the_line(self):
        four = 'You made 4 years, but people only play 2 of them, because it\'s a class. If you can really take it every year, write "every_year": true in island.json.'
        badges = {name: name.title() for name in ("one", "two", "three", "four")}
        self.assertEqual(self.says(badges=badges), four)
        self.assertEqual(self.says(later_years=["Two.", "Three.", "Four."]), four)
        self.assertEqual(self.says(people_say={"great": ["a", "b", "c", "d"], "rough": "e"}), four)
        self.assertEqual(self.says(badges=badges, every_year=True), "")
        self.assertEqual(self.says(badges=badges, kind="club", classes=None), "")
        self.assertIn("people only play the first one", self.says(badges=badges, classes=["ap-statistics"]))
        self.assertEqual(self.says(badges={"one": "One", "two": "Two"}), "")

    def test_what_the_game_does_in_a_later_year(self):
        for code, years in (("if self.level >= 3:\n    pass", 3), ("if self.level > 3:\n    pass", 4), ("x = [level == 3]", 3), ("ROWS = {1: 2, 2: 3, 3: 4}\nx = ROWS[self.level]", 3),
                            ("ROWS = (0, 2, 3, 4, 5)\nx = ROWS[self.level]", 4), ("ROWS = [1, 2, 3]\nx = ROWS[self.level - 1]", 3), ('island(hello={1: "a", 3: "b"}, tips=["a", "b", "c", "d"])', 3),
                            ('island(badges=["a", "b", "c"])', 3), ("if self.level > 1:\n    pass", None), ("STARS = {1: 1, 2: 2, 3: 3}\nx = STARS[self.stars]", None), ("if self.fish >= 4:\n    pass", None)):
            with self.subTest(code=code):
                got = self.says(code)
                self.assertEqual(got[:16], "You made %d years" % years if years else "", got)


class Looking(handing.PretendGitHub):
    def test_check_says_it_and_nothing_goes_to_github(self):
        self.new("chess")
        self.told()
        before = self.git(self.hub, "branch", "--list")
        self.assertTrue(github.look_over("chess"))
        self.assertIn("Nothing is wrong with it. When you like it, type  hand in .", self.told())
        handing.write(self.here, {"islands/chess/island.json": json.dumps({"name": "Chess", "about": "A test.", "kind": "class", "classes": ["ap-statistics"], "badges": {"a": "A", "b": "B"}})})
        github.look_over("chess")
        self.assertIn("You made 2 years, but people only play the first one, because it's a class.", self.told())
        handing.write(self.here, {"islands/chess/island.py": "from vine import sya\n"})
        self.assertFalse(github.look_over("chess"))
        self.assertIn("and type  check  again.", self.told())
        self.assertEqual(self.git(self.hub, "branch", "--list"), before)

    def test_nothing_of_your_own(self):
        with self.assertRaises(SystemExit) as out:
            github.look_over("starter")
        self.assertIn("Type  first  to start one.", str(out.exception))


class InTheTerminal(unittest.TestCase):
    def test_new_on_a_computer_mapvis_does_not_know(self):
        """The page in MAPVIS sends somebody back to the game, so that one has to run."""
        opened, ran = [], []

        class Pretend:
            def __init__(self, *_):
                pass

            def serve_forever(self):
                ran.append(play.Handler.show.island)
        with mock.patch.multiple(play, Server=Pretend, say=lambda text: opened.append(text), threading=mock.Mock()), mock.patch.object(play.Handler, "show", None), mock.patch.object(play.Handler, "waits", None), \
                mock.patch.multiple(play.review, is_open=lambda port: False, tell_mine=lambda: None), mock.patch.object(play.Show, "state", lambda self: None), \
                mock.patch.multiple(github, mine=lambda: None, my_first=lambda: None, news=lambda: None, remember=lambda name: None, new_island=mock.Mock(side_effect=mapvis.WhoIsIt("  who")), show=opened.append, say=opened.append):
            play.main(["--new"])
            self.assertEqual(play.Handler.waits, ["--new"])
        self.assertEqual(ran, ["starter"])
        self.assertIn(mapvis.door(play.PORT), opened)
        self.assertIn("then your island comes by itself", opened[-1])
