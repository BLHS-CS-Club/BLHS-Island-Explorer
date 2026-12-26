"""Picking an island nobody has built yet, out of the list that new shows."""
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from tests import pump
from tests import test_handing_in as handing
from tools import errors, github, manifest, places

STARTER = handing.STARTER
# a few places the way they are in places.json, so the tests don't change when somebody finishes an island
SOME = [dict(zip(("id", "name", "kind", "water", "x", "y", "about", "who"), row)) for row in (
    ("physics", "Physics", "class", "w", 1, 1, "You learn why things move.", "free"),
    ("calculus", "Calculus", "class", "w", 1, 1, "You learn the math of how things change.", "free"),
    ("yearbook", "Yearbook", "class", "w", 1, 1, "You make the school yearbook.", "free"),
    ("leo-club", "Leo Club", "club", "w", 1, 1, "You do community service.", "free"),
    ("culinary-club", "Culinary Club", "club", "w", 1, 1, "You cook together.", "free"),
    ("culinary-arts", "Culinary Arts", "class", "w", 1, 1, "You learn how to cook.", "ash"),
    ("football", "Football", "sport", "w", 1, 1, "You play on Friday nights.", "ash"),
    ("band", "Band", "class", "w", 1, 1, "You play in the band.", "done"))]


def isle(folder, **said):
    """What somebody has in islands/<folder>."""
    return {"islands/%s/island.py" % folder: handing.HI % "Hi.", "islands/%s/island.json" % folder: json.dumps(dict({"name": folder.title(), "about": "A test.", "map": "atc-1"}, **said))}


class WhatIsOnTheList(unittest.TestCase):
    def setUp(self):
        self.all = [dict(p, by=None) for p in manifest.places()]

    def test_it_fits_in_a_small_terminal(self):
        said = places.listed(self.all)
        self.assertLessEqual(max(map(len, said.split("\n"))), 84)
        for p in self.all:
            self.assertEqual("  %s  " % p["name"] in said, p["who"] == "free", p["name"])

    def test_every_place_can_be_picked(self):
        for p in self.all:
            with self.subTest(place=p["id"]):
                self.assertEqual(places.find(p["name"].upper(), self.all), [p])
                self.assertRegex(places.folder_of(p), manifest.SLUG)
                self.assertNotIn(places.folder_of(p), manifest.WORDS["taken"])

    def test_other_names_for_a_place(self):
        for said, name in (("ap physics", "Physics"), ("AP Calculus", "Calculus"), ("ap computer science", "Computer Science"), ("spanish 1", "Spanish"), ("history us", "U.S. History"), ("ap stats", "Statistics"), ("guitars", "Guitar")):
            self.assertEqual([p["name"] for p in places.find(said, self.all)], [name])
        self.assertIn("Volleyball", [p["name"] for p in places.find("ball", self.all)])
        # those letters are in the middle of AP Research, and nobody means that
        self.assertEqual(places.find("sea", self.all), [])

    def test_a_letter_that_is_wrong(self):
        for said, name in (("yearbok", "Yearbook"), ("cybersecuirty", "Cybersecurity"), ("calclus", "Calculus"), ("teching academy", "Teaching Academy")):
            self.assertEqual(places.nearly(said, self.all)["name"], name)
        # and these are clubs somebody could want, and not a CS Club or a Band with a mistake in it
        for said in ("chess club", "chess", "dance", "k-pop club", "gardening", "sewing"):
            self.assertIsNone(places.nearly(said, self.all), said)

    def test_every_free_one_gets_a_folder_with_nothing_wrong_in_it(self):
        repo = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, repo)
        with mock.patch.multiple(github, REPO=repo, with_git=lambda: False, say=lambda text: None):
            for p in places.free(self.all):
                with self.subTest(place=p["id"]):
                    folder = places.folder_of(p)
                    places.make(folder, p, "maya")
                    isle = manifest.read(os.path.join(repo, "islands", folder))
                    self.assertEqual(isle.faults, [])
                    wants = manifest.wants(folder, isle.said)
                    self.assertEqual((wants.spot, wants.kind, isle.said["owner"], isle.said["name"]), (p["id"], p["kind"], "maya", p["name"]))
                    self.assertEqual(manifest.still_gray(isle), ["first_thing", "second_thing", "third_thing"])
                    self.assertEqual(github.play_through(os.path.join(repo, "islands", folder)), [])

    def test_the_small_game_somebody_picked_in_mapvis_is_in_the_folder(self):
        repo, said = tempfile.mkdtemp(), []
        self.addCleanup(shutil.rmtree, repo)
        games = [n for n in os.listdir(places.GAMES) if n != "steps"] + ["net-1"]
        self.assertEqual(len(games), 10)
        with mock.patch.multiple(github, REPO=repo, with_git=lambda: False, say=said.append):
            for start in games:
                with self.subTest(start=start):
                    places.make(start, {"id": None, "name": "Surf Club", "map": "surf-club", "start": start}, "maya")
                    folder = os.path.join(repo, "islands", start)
                    isle, game = manifest.read(folder), errors.read(os.path.join(folder, "game.py"))
                    self.assertEqual((isle.faults, isle.said["map"]), ([], "surf-club"))
                    self.assertIn("class MyGame(", game)
                    self.assertNotIn("\nisland(", game)
                    self.assertEqual(github.play_through(folder), [])
            self.assertIn("  made islands/find-it with the small game find-it in it, and it's yours now", said)
            # a name that isn't one of them, or one that leads out of the folder, gets what everybody gets
            for start in ("something", "../tools", "steps", "", None):
                places.make("other", {"id": None, "name": "Surf Club", "map": "surf-club", "start": start}, "maya")
                self.assertIn("first_thing", errors.read(os.path.join(repo, "islands", "other", "game.py")))


class Picking:
    """What it's like for maya, with Git and with the download. Leo's Calculus is in an open pull request, and his Leo Club got merged."""

    def setUp(self):
        super().setUp()
        self.gone = {}
        self.patch(manifest, places=lambda: [dict(p) for p in SOME], finished=lambda: set())
        self.patch(github, first_comes_first=lambda: "maya")
        self.on_a_branch("leo-club", isle("leo-club", spot="leo-club", owner="leo"))
        self.merge("leo-club")
        self.on_a_branch("calculus", isle("calculus", spot="calculus", owner="leo"))

    def on_a_branch(self, branch, files):
        """Somebody hands in an island, and it's in an open pull request."""
        self.git(self.ash, "switch", "-q", "-c", branch)
        handing.write(self.ash, files)
        self.git(self.ash, "add", "-A")
        self.git(self.ash, "commit", "-q", "-m", "an island")
        self.git(self.ash, "push", "-q", "origin", branch)
        self.git(self.ash, "switch", "-q", "main")

    def new(self, *answers, name=None):
        self.answers[:] = answers
        made = github.new_island(name)
        self.assertEqual(self.answers, [])
        return made, self.told()

    def json_of(self, folder):
        return json.loads(handing.read(self.here, "islands/%s/island.json" % folder))

    def test_the_list_and_a_number(self):
        made, said = self.new("1")
        self.assertEqual(made, "physics")
        at = [said.index(part) for part in ("\n  CLASSES\n   1  Physics ", "\n   2  Yearbook ", "\n  CLUBS\n   3  Culinary Club ",
                                            "\n  SPORTS\n      Ash has a plan for all of these", "\n   4  Something else ",
                                            "Somebody is building these already: Calculus (leo) and Leo Club (leo).")]
        self.assertEqual(at, sorted(at))
        # the last ones are questions about what only he can write, and there are no later years when people take a class once
        asked = {k: v for k, v in manifest.questions("class", "Physics", 1, "maya").items() if k != "about"}
        self.assertEqual(list(asked), ["facts", "people_say", "extras"])
        self.assertEqual(self.json_of("physics"), dict({"name": "Physics", "about": "You learn why things move.", "spot": "physics", "kind": "class",
                                                        "classes": next(s["courses"] for s in manifest.SPOTS if s["id"] == "physics"), "owner": "maya", "map": "physics"}, **asked))
        self.assertIn("There are questions in island.json too", said)
        self.assertIn('hello=["Can you help me for a minute?', handing.read(self.here, "islands/physics/island.py"))
        self.assertIn('title = "Physics"', handing.read(self.here, "islands/physics/game.py"))
        self.assertIn("so type  hand in  today", said)
        self.assertEqual(github.mine(), "physics")
        # and it can go on GitHub the way it is
        self.answers[:] = ["my island"]
        done, said = github.hand_in(), self.told()
        self.assertTrue(done, said)
        self.assertRegex(said, r"islands/physics/island\.json:10\n  Your island\.json still needs: what it is, when you can take it, how to get into the class, "
                               r"what people at school say, what goes in the yearbook\.\n")

    def test_a_part_of_the_name(self):
        made, said = self.new("CULINARY", "culinary club")
        self.assertEqual(made, "culinary-club")
        self.assertIn("Which one do you mean, Culinary Club or Culinary Arts?", said)
        self.assertEqual(self.new("phys")[0], "physics")
        made, said = self.new("9", "yearbok", "y")
        self.assertEqual(made, "yearbook")
        self.assertIn("There's no number 9 on the list.", said)
        self.assertIn("Do you mean Yearbook?", said)
        # the schedule doesn't have a class for this one yet
        self.assertNotIn("classes", self.json_of("yearbook"))
        self.assertIn("Nobody can pick Yearbook in the game's schedule yet, so tell Ash", said)

    def test_one_that_somebody_has(self):
        for name, says in (("calculus", "Calculus is taken, because leo is building it.\n  Is that you?"), ("Leo Club", "Leo Club is taken, because leo is building it."),
                           ("band", "Band is finished already, so pick another one."), ("football", "Ash has a plan for Football already, so he has to agree first.\n  Did he say yes?")):
            with self.subTest(name=name), self.assertRaises(SystemExit):
                self.answers[:] = [] if name == "band" else ["n"]
                github.new_island(name)
            self.assertIn(says, self.told())

    def test_one_that_does_not_say_whose_it_is(self):
        self.on_a_branch("physics", isle("physics", spot="physics"))
        with self.assertRaises(SystemExit):
            self.new("physics", "n", "")
        said = self.told()
        self.assertIn("Somebody is building these already: Physics, Calculus (leo) and Leo Club (leo).", said)
        self.assertIn("Physics is taken, because somebody is building it.", said)

    def test_his_own_one_comes_back_on_another_computer(self):
        self.patch(github, first_comes_first=lambda: "leo")
        made, said = self.new(name="calculus")
        self.assertEqual((made, self.json_of("calculus")["name"]), ("calculus", "Calculus"))
        self.assertEqual(handing.read(self.here, "islands/calculus/island.py"), handing.HI % "Hi.")
        self.assertIn("Calculus is yours already.", said)
        # and one that got merged, and nobody needs its branch anymore
        self.gone["leo-club"] = self.git(self.hub, "rev-parse", "leo-club")
        self.git(self.hub, "branch", "-q", "-D", "leo-club")
        made, _ = self.new(name="leo club")
        self.assertEqual((made, self.json_of("leo-club")["owner"]), ("leo-club", "leo"))

    def test_something_else(self):
        # one of the plans, and one that nobody thought of
        made, said = self.new("4", "football", "y")
        self.assertEqual((made, self.json_of("football")["spot"], self.json_of("football")["kind"]), ("football", "football", "sport"))
        made, said = self.new("something else", 'the "chess" club', "y")
        self.assertEqual((made, self.json_of(made)["name"]), ("the-chess-club", "The Chess Club"))
        self.assertNotIn("spot", self.json_of(made))
        self.assertIn("The Chess Club isn't on the list, so Ash has to agree first. He knows if it fits in the game.\n  Did he say yes?", said)
        self.assertEqual(manifest.faults(os.path.join(self.here, "islands", made)), [])

    def test_nobody_picks_anything(self):
        for answers in ([""], ["football", "n", ""], ["4", "", ""], ["y", ""]):
            with self.subTest(answers=answers), self.assertRaises(SystemExit) as out:
                self.new(*answers)
            self.assertIn("You didn't pick one, so nothing changed.", str(out.exception))
        self.assertEqual(os.listdir(os.path.join(self.here, "islands")), ["band"])

    def test_one_that_got_finished_today(self):
        self.patch(manifest, finished=lambda: {"physics"})
        made, said = self.new("1")
        self.assertEqual(made, "yearbook")


class WithGit(Picking, handing.PretendGitHub):
    def test_a_nickname_that_is_a_place(self):
        # somebody's first island is on a branch called physics
        self.on_a_branch("physics", {"first/physics/island.json": "{}\n", "first/physics/island.py": ""})
        self.assertEqual(self.new("physics")[0], "physics-island")

    def test_no_internet(self):
        os.rename(self.hub, self.hub + "-gone")
        made, said = self.new("1")
        self.assertIn("GitHub doesn't answer, so this can't see if somebody has one of them already. You can still pick one", said)
        self.assertEqual(made, "calculus")


class WithoutGit(Picking, handing.TheDownload):
    def test_no_internet(self):
        self.patch(github, HOME="http://127.0.0.1:9/x", DOWNLOADS="http://127.0.0.1:9/x")
        made, said = self.new("1")
        self.assertIn("GitHub doesn't answer, so this can't see if somebody has one of them already. You can still pick one", said)
        self.assertEqual(made, "calculus")

    def test_it_does_not_ask_for_much(self):
        # a school shares the number of times it can ask, and nobody has to look at the first islands
        self.on_a_branch("noah", {"first/noah/island.json": "{}\n", "first/noah/island.py": ""})
        self.on_a_branch("physics-2", isle("physics", spot="physics", owner="noah"))
        made, said = self.new("1")
        self.assertEqual(made, "yearbook")
        self.assertIn("Physics (noah)", said)
        self.assertEqual([a for a in self.asked if "/pulls" in a], ["GET /x/pulls?state=all&per_page=100"])
        self.assertEqual(len([a for a in self.asked if "/raw/" in a and "/islands/" in a]), 3)


if __name__ == "__main__":
    unittest.main()
