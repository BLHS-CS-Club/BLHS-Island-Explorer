"""Handing in, getting the newest and a new island, with a pretend GitHub in a temp folder.

Nothing in here ever asks the real one, and the pages that would open only get written down.
"""
import io
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
import time
import threading
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

import play
from tests import pump
from tools import errors, finished, github, make_download, manifest, mapvis

STARTER = os.path.join(pump.TEMPLATE, "starter")
HI = 'from grape import on_talk\nfrom vine import say\n\n\n@on_talk("host")\ndef talk():\n    yield say("%s", who="host")\n    yield say("Bye.")\n'


def write(folder, files):
    for name, text in files.items():
        path = os.path.join(folder, *name.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(text.encode("utf-8"))


def read(folder, name):
    try:
        with open(os.path.join(folder, *name.split("/")), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def island(name, hello="Hi."):
    return {"islands/%s/island.py" % name: HI % hello,
            "islands/%s/island.json" % name: json.dumps({"name": name.title(), "about": "A test.", "owner": name, "map": "atc-1"}, indent=2) + "\n"}


class PretendGitHub(unittest.TestCase):
    """GitHub is a bare repository, Ash has a copy of it and so does a member who's called maya."""

    first = None

    def setUp(self):
        self.dir = os.path.realpath(tempfile.mkdtemp()).replace("\\", "/")
        self.addCleanup(shutil.rmtree, self.dir, onerror=self.still)
        # the settings of the computer this runs on stay out of it
        write(self.dir, {"nobody": "[maintenance]\n\tauto = false\n[gc]\n\tauto = 0\n[core]\n\tfsync = none\n"})
        self.patch(os.environ, None, GIT_CONFIG_GLOBAL=self.dir + "/nobody", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_SYSTEM=self.dir + "/nobody")
        self.hub, self.ash, self.here = ("%s/%s" % (self.dir, n) for n in ("hub.git", "ash", "maya"))
        if not PretendGitHub.first:
            self.make()
            # every other test starts with a copy of these three, because Git takes a while to make them
            PretendGitHub.first = os.path.realpath(tempfile.mkdtemp()).replace("\\", "/"), self.dir
            unittest.addModuleCleanup(self.forget)
            for name in ("hub.git", "ash", "maya"):
                shutil.copytree("%s/%s" % (self.dir, name), "%s/%s" % (PretendGitHub.first[0], name))
        else:
            for name in ("hub.git", "ash", "maya"):
                shutil.copytree("%s/%s" % (PretendGitHub.first[0], name), "%s/%s" % (self.dir, name))
            for name in ("ash", "maya"):
                config = "%s/%s/.git" % (self.dir, name)
                write(config, {"config": read(config, "config").replace(PretendGitHub.first[1], self.dir)})
        self.said, self.answers = [], []
        # everybody in here is through with their lighthouse, and test_the_first_island.py looks at what happens when they aren't
        self.patch(github, REPO=self.here, opens=False, say=self.said.append, play_through=lambda folder: [], without_looking=lambda folder: [], how_it_sounds=lambda folder: [],
                   first_comes_first=lambda: None,
                   ask=lambda question: self.said.append(question) or (self.answers.pop(0) if self.answers else ""))
        # the first MAPVIS, which has no accounts. test_a_yes_in_mapvis.py has the one that knows who has a yes
        self.patch(mapvis, mine=lambda: ("old", {}), paint=lambda folder: "")

    @classmethod
    def forget(cls):
        shutil.rmtree(PretendGitHub.first[0], onerror=cls.still)
        PretendGitHub.first = None

    def make(self):
        self.git(self.dir, "init", "-q", "--bare", "-b", "main", self.hub)
        self.git(self.dir, "init", "-q", "-b", "main", self.ash)
        self.git(self.ash, "remote", "add", "origin", self.hub)
        starter = {"template/starter/" + n: read(STARTER, n) for n in ("island.py", "island.json")}
        write(self.ash, dict(starter, **{"minigame.py": "# one\n", "examples/01-talk/island.py": HI % "One.", "examples/01-talk/island.json": "{}\n",
                                         "islands/band/island.py": HI % "Band.", "islands/band/island.json": "{}\n", ".gitignore": read(pump.REPO, ".gitignore")}))
        shutil.copytree(os.path.join(pump.REPO, "template"), os.path.join(self.ash, "template"), ignore=shutil.ignore_patterns("__pycache__"), dirs_exist_ok=True)
        self.from_ash("the first one")
        self.git(self.dir, "clone", "-q", self.hub, self.here)

    def patch(self, on, _=None, **new):
        fakes = [mock.patch.dict(on, new)] if on is os.environ else [mock.patch.object(on, k, v) for k, v in new.items()]
        for fake in fakes:
            fake.start()
            self.addCleanup(fake.stop)

    @staticmethod
    def still(function, path, _):
        # windows doesn't delete a file nobody may write to, and Git makes those. it also tidies up by itself, so one can be gone already,
        # and on a busy computer a folder is still in use for a moment
        for wait in (0, 0.2, 1, 3):
            time.sleep(wait)
            try:
                os.chmod(path, stat.S_IWRITE)
                return function(path)
            except FileNotFoundError:
                return None
            except OSError:
                pass

    def git(self, at, *words):
        who = ("-c", "gc.auto=0", "-c", "user.name=ash", "-c", "user.email=ash@island.invalid")
        got = subprocess.run(("git",) + who + words, cwd=at, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(got.returncode, 0, (words, got.stderr))
        return got.stdout.strip()

    def from_ash(self, sentence, files=()):
        """Ash changes something and it's on main."""
        write(self.ash, dict(files))
        self.git(self.ash, "add", "-A")
        self.git(self.ash, "commit", "-q", "-m", sentence)
        self.git(self.ash, "push", "-q", "origin", "HEAD:main")

    def merge(self, branch="maya", squash=False):
        """Ash merges the pull request, with one button or the other."""
        self.git(self.ash, "fetch", "-q", "origin")
        self.git(self.ash, "merge", "-q", *(["--squash"] if squash else ["--no-ff", "--no-edit"]), "origin/" + branch)
        if squash:
            self.git(self.ash, "commit", "-q", "-m", "maya's island (#1)")
        self.git(self.ash, "push", "-q", "origin", "HEAD:main")

    def pull_request(self, branch="maya"):
        """The files GitHub shows in the pull request."""
        return sorted(self.git(self.hub, "diff", "--name-only", "main...%s" % branch).split())

    def it_fits(self, branch="maya"):
        """If GitHub could merge it with the button."""
        return subprocess.run(["git", "merge-tree", "--write-tree", "main", branch], cwd=self.hub, capture_output=True).returncode == 0

    def on(self):
        return self.git(self.here, "branch", "--show-current")

    def told(self):
        out = "\n".join(self.said)
        del self.said[:]
        return out

    def hand_in(self, *answers, name=None):
        self.answers[:] = answers
        return github.hand_in(name), self.told()

    def new(self, name):
        """An island that isn't on the list of places, and Ash said yes to it. test_picking.py has the list."""
        self.answers[:] = ["y"]
        return github.new_island(name)

    def looks_at_leos(self):
        """Maya has an island of her own and looks at the one leo made."""
        self.from_ash("leo's island", island("leo"))
        self.assertTrue(github.newest())
        github.remember("leo")
        self.assertIsNone(github.mine())
        self.new("maya")
        self.told()
        github.remember("leo")
        self.assertEqual([github.mine()] + [github.meant(playing) for playing in ("leo", "maya", "starter", "band", None)], ["maya"] * 6)
        self.assertEqual(self.hand_in(name="leo"), (False, "  You haven't changed anything in islands/leo yet, so there's nothing to hand in."))
        self.assertTrue(self.hand_in(name=github.meant("leo"))[0])
        # one she helps with is another thing
        write(self.here, {"islands/leo/island.py": HI % "Maya wrote this line."})
        self.assertEqual(github.meant("leo"), "leo")


class WithGit(PretendGitHub):
    def test_the_first_time(self):
        write(self.here, dict(island("maya"), **{"minigame.py": "# mine\n", "notes.txt": "not in my folder"}))
        main = self.git(self.hub, "rev-parse", "main")
        done, said = self.hand_in("my first island", name="maya")
        self.assertTrue(done, said)
        self.assertEqual((self.on(), self.pull_request()), ("maya", ["islands/maya/island.json", "islands/maya/island.py"]))
        self.assertEqual(self.git(self.hub, "log", "-1", "--format=%s by %an %ae", "maya"), "my first island by maya maya@island.invalid")
        self.assertEqual((self.git(self.hub, "rev-parse", "main"), self.git(self.here, "rev-parse", "main")), (main, main))
        # what isn't in the folder stays on the computer, the way it was
        self.assertEqual((read(self.here, "minigame.py"), read(self.here, "notes.txt")), ("# mine\n", "not in my folder"))
        self.assertIn("You also changed minigame.py. That stays on this computer", said)
        self.assertIn("  https://github.com/BLHS-CS-Club/BLHS-Island-Explorer/compare/main...maya?expand=1", said)
        self.assertIn("Create pull request", said)

    def test_looking_at_somebody_elses_does_not_make_it_yours(self):
        self.looks_at_leos()
        write(self.here, island("leo"))
        self.from_ash("leo again", island("leo", "This is new."))
        self.git(self.here, "fetch", "-q")
        self.assertEqual(github.meant("leo"), "maya")

    def test_after_it_got_merged_there_is_nothing_to_hand_in(self):
        for squash in (False, True):
            with self.subTest(squash=squash):
                write(self.here, island("maya", "Merged with squash %s." % squash))
                self.assertTrue(self.hand_in("one", name="maya")[0])
                self.merge(squash=squash)
                self.git(self.here, "fetch", "-q")
                self.assertEqual(self.hand_in(name="maya"), (False, "  You haven't changed anything in islands/maya yet, so there's nothing to hand in."))

    def test_the_second_time_it_is_the_same_pull_request(self):
        write(self.here, island("maya"))
        self.hand_in("one", name="maya")
        write(self.here, {"islands/maya/island.py": HI % "Hello.", "islands/maya/lines.py": "x = 1\n"})
        os.remove(os.path.join(self.here, "islands", "maya", "island.json"))
        write(self.here, {"islands/maya/island.json": island("maya")["islands/maya/island.json"]})
        done, said = self.hand_in("two")
        self.assertTrue(done, said)
        self.assertIn("it's in the pull request you already have", said)
        self.assertEqual(self.git(self.hub, "log", "--format=%s", "main..maya").split("\n"), ["two", "one"])
        self.assertEqual(self.git(self.hub, "show", "maya:islands/maya/island.py"), (HI % "Hello.").strip())
        os.remove(os.path.join(self.here, "islands", "maya", "lines.py"))
        self.hand_in("three")
        self.assertEqual(self.pull_request(), ["islands/maya/island.json", "islands/maya/island.py"])
        # and when nothing is new, nobody has to write a sentence
        done, said = self.hand_in()
        self.assertTrue(done)
        self.assertIn("Everything in islands/maya is on GitHub already", said)
        self.assertNotIn("sentence", said)

    def test_a_file_that_got_into_a_commit_by_accident_stays_out_of_the_pull_request(self):
        write(self.here, dict(island("maya"), **{"template/starter/island.py": HI % "I wrote in the starter."}))
        self.git(self.here, "add", "-A")
        self.git(self.here, "commit", "-q", "-m", "on main by accident")
        self.assertTrue(self.hand_in("x", name="maya")[0])
        self.assertEqual(self.pull_request(), ["islands/maya/island.json", "islands/maya/island.py"])
        self.assertEqual(read(self.here, "template/starter/island.py"), HI % "I wrote in the starter.")

    def test_it_goes_on_after_a_merge(self):
        for squash, newest in ((False, True), (True, True), (True, False)):
            with self.subTest(squash=squash, newest=newest):
                name = "maya-%d%d" % (squash, newest)
                at = "islands/%s/" % name
                self.git(self.here, "switch", "-q", "main")
                write(self.here, island(name))
                self.hand_in("one", name=name)
                write(self.here, {at + "island.py": HI % "Second."})
                self.hand_in("two", name=name)
                self.merge(name, squash)
                self.from_ash("noah's island", island("noah-%d%d" % (squash, newest)))
                write(self.here, {at + "island.py": HI % "Third."})
                if newest:
                    self.assertTrue(github.newest())
                    self.assertIn("islands/noah-%d%d" % (squash, newest), self.told())
                done, said = self.hand_in("three", name=name)
                self.assertTrue(done, said)
                self.assertEqual(self.pull_request(name), [at + "island.py"])
                self.assertTrue(self.it_fits(name))
                self.assertEqual((read(self.here, at + "island.py"), self.on()), (HI % "Third.", name))

    def test_two_people_changed_different_lines(self):
        write(self.here, island("maya"))
        self.hand_in("one", name="maya")
        self.merge()
        better = island("maya")["islands/maya/island.json"].replace("A test.", "Maya's test.")
        self.from_ash("a better sentence", {"islands/maya/island.json": better})
        write(self.here, {"islands/maya/island.py": HI % "Hello."})
        self.assertTrue(self.hand_in("two")[0])
        self.assertEqual((read(self.here, "islands/maya/island.json"), read(self.here, "islands/maya/island.py")), (better, HI % "Hello."))
        self.assertEqual(self.pull_request(), ["islands/maya/island.py"])
        self.assertTrue(self.it_fits())

    def test_two_people_changed_the_same_line(self):
        write(self.here, island("maya"))
        self.hand_in("one", name="maya")
        self.merge()
        self.from_ash("a typo", {"islands/maya/island.py": HI % "Hi there."})
        write(self.here, {"islands/maya/island.py": HI % "Hello."})
        for go in (lambda: github.hand_in(), github.newest):
            self.assertFalse(go())
            self.assertIn("changed the same lines in islands/maya", self.told())
            self.assertEqual(read(self.here, "islands/maya/island.py"), HI % "Hello.")
            self.assertEqual(self.git(self.here, "status", "--porcelain"), "")

    def test_what_got_done_on_another_computer_comes_along(self):
        write(self.here, island("maya"))
        self.hand_in("one", name="maya")
        other = os.path.join(self.dir, "school")
        self.git(self.dir, "clone", "-q", "-b", "maya", self.hub, other)
        write(other, {"islands/maya/lines.py": "x = 1\n"})
        self.git(other, "add", "-A")
        self.git(other, "commit", "-q", "-m", "at school")
        self.git(other, "push", "-q")
        write(self.here, {"islands/maya/island.py": HI % "Hello."})
        self.assertTrue(self.hand_in("at home")[0])
        self.assertEqual(self.pull_request(), ["islands/maya/island.json", "islands/maya/island.py", "islands/maya/lines.py"])
        self.assertEqual(read(self.here, "islands/maya/lines.py"), "x = 1\n")

    def test_no_internet(self):
        write(self.here, island("maya"))
        self.git(self.here, "remote", "set-url", "origin", os.path.join(self.dir, "gone.git"))
        done, said = self.hand_in("one", name="maya")
        self.assertFalse(done)
        self.assertIn("GitHub doesn't answer. Check that you're online, and then hand in again. Your work is saved on this computer until then.", said)
        self.assertFalse(github.newest())
        self.assertIn("GitHub doesn't answer. Check that you're online, and then try again.", self.told())
        self.git(self.here, "remote", "set-url", "origin", self.hub)
        self.assertTrue(self.hand_in()[0])
        self.assertEqual(self.git(self.hub, "log", "--format=%s", "main..maya"), "one")

    def test_what_git_says_when_it_does_not_work(self):
        for said, start in (
                ("fatal: could not read Username for 'https://github.com': terminal prompts disabled", "GitHub doesn't know who you are yet."),
                ("remote: Invalid username or token.\nfatal: Authentication failed for 'https://github.com/x/y.git/'", "GitHub doesn't know who you are yet."),
                ("remote: Permission to x/y.git denied to maya.\nfatal: unable to access 'https://github.com/x/y.git/': The requested URL returned error: 403",
                 "Your GitHub account isn't on our list yet."),
                ("fatal: unable to access 'https://github.com/x/y.git/': Could not resolve host: github.com", "GitHub doesn't answer."),
                ("fatal: unable to access 'https://github.com/x/y.git/': Failed to connect to github.com port 443 after 21 ms: Couldn't connect to server",
                 "GitHub doesn't answer."),
                (" ! [rejected]        HEAD -> maya (fetch first)\nerror: failed to push some refs", "Something newer got to GitHub just before yours"),
                ("remote: error: something odd\nerror: the moon is wrong.", "GitHub didn't take it, and all it said was: error: the moon is wrong. Show")):
            with self.subTest(said=said):
                self.assertTrue(github.why(said, "hand in again").startswith(start), github.why(said, "hand in again"))
                self.assertNotIn("%s", github.why(said, "hand in again"))

    def test_a_mistake_is_said_before_anything_goes_up(self):
        write(self.here, dict(island("maya"), **{"islands/maya/island.py": HI.replace("yield say(\"%s\"", "say(\"%s\"") % "Hi."}))
        done, said = self.hand_in("one", name="maya")
        self.assertFalse(done)
        self.assertIn("island.py line 7 has say without yield in front, so it does nothing.", said)
        self.assertIn("Fix that and hand it in again.", said)
        self.assertEqual((self.on(), self.git(self.hub, "branch", "--list", "maya")), ("main", ""))
        # somebody who's stuck can still send it, so we can look at it together
        self.assertTrue(github.hand_in("maya", anyway=True))

    def test_a_line_nobody_would_say_stops_nobody(self):
        line = {"say": "island.py line 7 has an exclamation mark.", "code": "", "link": "islands/maya/island.py:7", "line": "Welcome to my island!"}
        self.patch(github, how_it_sounds=lambda folder: [line] * 5)
        write(self.here, island("maya"))
        done, said = self.hand_in("one", name="maya")
        self.assertTrue(done, said)
        self.assertEqual(self.pull_request(), ["islands/maya/island.json", "islands/maya/island.py"])
        self.assertLess(said.index("compare/main...maya"), said.index("Read these out loud when you have time"))
        self.assertEqual((said.count("Welcome to my island!"), "There are 2 more" in said), (3, True))
        # whoever is stuck has something else to do
        write(self.here, island("maya", "Hi again."))
        self.answers[:] = ["two"]
        self.assertTrue(github.hand_in("maya", anyway=True))
        self.assertNotIn("out loud", self.told())

    def test_what_cannot_be_in_an_island(self):
        write(self.here, dict(island("maya"), **{"islands/maya/notes.txt": "hm", "islands/maya/paint.txt": "a red barn"}))
        done, said = self.hand_in("one", name="maya")
        self.assertFalse(done)
        self.assertIn("maya/notes.txt can't be in an island.", said)
        self.assertNotIn("paint.txt can't", said)

    def test_only_his_own_island_gets_handed_in(self):
        with self.assertRaises(SystemExit):
            github.hand_in("band")

    def test_the_starter_gets_a_name_first(self):
        write(self.here, {"template/starter/island.py": HI % "I started here."})
        done, said = self.hand_in("Maya", "y", "my first island")
        self.assertTrue(done, said)
        self.assertIn("An island needs a name before you can hand it in.", said)
        self.assertEqual((self.on(), self.pull_request()), ("maya", ["islands/maya/island.json", "islands/maya/island.py"]))
        self.assertEqual(self.git(self.hub, "show", "maya:islands/maya/island.py"), (HI % "I started here.").strip())
        self.assertEqual(read(self.here, "template/starter/island.py"), read(STARTER, "island.py"))


class TheNewestWithGit(PretendGitHub):
    def test_a_copy_that_is_old(self):
        self.from_ash("a second one", {"minigame.py": "# two\n", "examples/02-choice/island.py": HI % "Two.", "examples/02-choice/island.json": "{}\n"})
        self.assertIsNone(github.news())
        self.assertTrue(github.newest())
        self.assertEqual(self.told(), "  You have the newest now. There's a new island in it, examples/02-choice.")
        self.assertEqual((read(self.here, "minigame.py"), self.on()), ("# two\n", "main"))
        self.from_ash("a third one", {"minigame.py": "# three\n"})
        self.git(self.here, "fetch", "-q")
        self.assertIn("something new on GitHub", github.news())

    def test_what_somebody_tried_out_in_an_example_is_kept(self):
        write(self.here, {"examples/01-talk/island.py": HI % "Mine.", "islands/noah/island.py": HI % "Not yet.", "minigame.py": "# mine\n"})
        self.from_ash("new words", dict(island("noah"), **{"examples/01-talk/island.py": HI % "New."}))
        self.assertTrue(github.newest())
        said = self.told()
        self.assertIn("there's a copy of yours in the folder called old", said)
        self.assertEqual((read(self.here, "examples/01-talk/island.py"), read(self.here, "old/examples/01-talk/island.py")), (HI % "New.", HI % "Mine."))
        self.assertEqual((read(self.here, "islands/noah/island.py"), read(self.here, "old/islands/noah/island.py")), (HI % "Hi.", HI % "Not yet."))
        # nothing newer wanted to go where this one is
        self.assertEqual(read(self.here, "minigame.py"), "# mine\n")

    def test_their_own_island_goes_on_its_branch_with_everything_in_it(self):
        write(self.here, island("maya"))
        github.remember("maya")
        self.from_ash("new words", {"minigame.py": "# two\n"})
        self.assertTrue(github.newest())
        self.assertEqual((self.on(), read(self.here, "minigame.py"), read(self.here, "islands/maya/island.py")), ("maya", "# two\n", HI % "Hi."))
        self.assertEqual(self.git(self.here, "rev-parse", "main"), self.git(self.here, "rev-parse", "main@{0}"))


class ANewIslandWithGit(PretendGitHub):
    def test_it_starts_from_the_newest(self):
        write(self.here, {"template/starter/island.py": HI % "I wrote this in the starter."})
        self.from_ash("new words", {"minigame.py": "# two\n"})
        self.assertEqual(self.new("Maya R."), "maya-r")
        self.assertEqual((self.on(), read(self.here, "minigame.py")), ("maya-r", "# two\n"))
        self.assertEqual(read(self.here, "islands/maya-r/island.py"), HI % "I wrote this in the starter.")
        self.assertEqual(read(self.here, "template/starter/island.py"), read(STARTER, "island.py"))
        self.assertEqual(github.mine(), "maya-r")

    def test_a_second_island_gets_a_branch_of_its_own(self):
        write(self.here, island("maya"))
        self.hand_in("one", name="maya")
        write(self.here, {"islands/maya/island.py": HI % "Not handed in yet."})
        self.new("chess")
        self.assertEqual((self.on(), read(self.here, "islands/maya/island.py")), ("chess", None))
        self.assertTrue(self.hand_in("chess", name="chess")[0])
        self.assertEqual(self.pull_request("chess"), ["islands/chess/%s" % f for f in ("game.py", "island.json", "island.py", "paint.txt")])
        # and the first one is still there with everything in it
        self.new("maya")
        self.assertEqual((self.on(), read(self.here, "islands/maya/island.py"), read(self.here, "islands/chess/island.py")), ("maya", HI % "Not handed in yet.", None))

    def test_one_that_was_made_on_another_computer_comes_back(self):
        write(self.ash, island("maya", "From school."))
        self.git(self.ash, "switch", "-q", "-c", "maya")
        self.git(self.ash, "add", "-A")
        self.git(self.ash, "commit", "-q", "-m", "at school")
        self.git(self.ash, "push", "-q", "origin", "maya")
        self.answers[:] = ["no"]
        with self.assertRaises(SystemExit):
            github.new_island("maya")
        self.assertEqual(self.on(), "main")
        self.new("maya")
        self.assertEqual((self.on(), read(self.here, "islands/maya/island.py")), ("maya", HI % "From school."))

    def test_names_that_are_taken(self):
        self.git(self.ash, "push", "-q", "origin", "HEAD:departments")
        for name in ("band", "01-talk", "starter", "sea", "!", "departments"):
            with self.subTest(name=name), self.assertRaises(SystemExit):
                self.new(name)
            self.assertEqual(self.on(), "main")


class TheDownload(PretendGitHub):
    """The same with the download, on a computer that has no Git, and a website that hands out pages and zips."""

    def setUp(self):
        super().setUp()
        self.asked, hub = [], self

        class Pages(BaseHTTPRequestHandler):
            def do_GET(self):
                hub.asked.append("%s %s" % (self.command, self.path))
                branch = re.match(r"/x/tree/([^/]+)/(.+)", self.path)
                archive = re.match(r"/x/archive/refs/heads/(.+)\.zip", self.path)
                raw = re.match(r"/x/raw/([^/]+)/(.+)", self.path)
                got = hub.pulls() if self.path.startswith("/x/pulls?") else None
                if branch and subprocess.run(["git", "cat-file", "-e", "%s:%s" % branch.groups()], cwd=hub.hub, capture_output=True).returncode == 0:
                    got = b"a page"
                elif raw:
                    got = subprocess.run(["git", "show", "%s:%s" % raw.groups()], cwd=hub.hub, capture_output=True).stdout or None
                elif archive:
                    got = subprocess.run(["git", "archive", "--format=zip", "--prefix=islands-%s/" % archive.group(1), archive.group(1)], cwd=hub.hub,
                                         capture_output=True).stdout
                elif self.path.endswith("/cs-club-islands.zip"):
                    got = hub.download()
                self.send_response(200 if got else 404)
                self.send_header("Content-Length", str(len(got or b"")))
                self.end_headers()
                if self.command == "GET":
                    self.wfile.write(got or b"")
            do_HEAD = do_GET

            def log_message(self, *_):
                pass
        site = ThreadingHTTPServer(("127.0.0.1", 0), Pages)
        self.addCleanup(site.server_close)
        self.addCleanup(site.shutdown)
        threading.Thread(target=site.serve_forever, daemon=True).start()
        self.here = os.path.join(self.dir, "my downloads", "cs-club-islands")
        self.unzip()
        self.patch(github, REPO=self.here, HOME="http://127.0.0.1:%d/x" % site.server_port, DOWNLOADS="http://127.0.0.1:%d/x" % site.server_port)
        run = subprocess.run

        def no_git(words, **more):
            if words[0] == "git" and more.get("cwd") == self.here:
                raise FileNotFoundError("git")
            return run(words, **more)
        self.patch(github.subprocess, run=no_git)

    def pulls(self):
        """The list of pull requests, and here that's every branch there is or was. One that's in main got merged."""
        out, lines = [], self.git(self.hub, "for-each-ref", "--format=%(refname:short) %(objectname)", "refs/heads").split("\n")
        for branch, sha in [line.split() for line in lines] + list(getattr(self, "gone", {}).items()):
            merged = subprocess.run(["git", "merge-base", "--is-ancestor", sha, "main"], cwd=self.hub, capture_output=True).returncode == 0
            if branch != "main":
                out.append({"state": "closed" if merged else "open", "merged_at": "2026-12-23T20:00:00Z" if merged else None, "head": {"ref": branch, "sha": sha}})
        return json.dumps(out).encode("utf-8")

    def download(self):
        """The zip GitHub would make out of main right now."""
        self.git(self.ash, "fetch", "-q", "origin")
        out, python = os.path.join(self.dir, "out.zip"), os.path.join(self.dir, "python.zip")
        with zipfile.ZipFile(python, "w") as z:
            z.writestr("python.exe", "a python")
        make_download.make(python, out, self.ash, [name for name in ("first", "template", "islands", "islands", "examples", "minigame.py") if os.path.exists(os.path.join(self.ash, name))])
        with open(out, "rb") as f:
            return f.read()

    def unzip(self):
        with zipfile.ZipFile(io.BytesIO(self.download())) as z:
            z.extractall(self.here)


class WithoutGit(TheDownload):
    def test_the_first_time_and_the_second_time(self):
        self.new("maya")
        write(self.here, {"islands/maya/__pycache__/island.pyc": "x"})
        self.told()
        done, said = self.hand_in()
        self.assertTrue(done, said)
        self.assertIn("/x/upload/main/islands", said)
        self.assertIn("1. Drag the folder maya onto the page.", said)
        self.assertIn("2. At the bottom pick Create a new branch, type maya as its name", said)
        self.assertFalse(os.path.exists(os.path.join(self.here, "islands", "maya", "__pycache__")))
        # she drags it there
        shutil.copytree(os.path.join(self.here, "islands", "maya"), os.path.join(self.ash, "islands", "maya"))
        self.git(self.ash, "switch", "-q", "-c", "maya")
        self.git(self.ash, "add", "-A")
        self.git(self.ash, "commit", "-q", "-m", "Add files via upload")
        self.git(self.ash, "push", "-q", "origin", "maya")
        done, said = self.hand_in()
        self.assertTrue(done, said)
        self.assertIn("/x/upload/maya/islands", said)
        self.assertNotIn("Create a new branch", said)
        self.assertIn("it's in the pull request you already have", said)

    def test_looking_at_somebody_elses_does_not_make_it_yours(self):
        self.looks_at_leos()

    def test_no_internet(self):
        self.new("maya")
        self.patch(github, HOME="http://127.0.0.1:9/x", DOWNLOADS="http://127.0.0.1:9/x")
        done, said = self.hand_in()
        self.assertFalse(done)
        self.assertIn("GitHub doesn't answer. Check that you're online, and then hand in again. Your work is safe in islands/maya.", said)
        self.assertFalse(github.newest())
        self.assertIn("Check that you're online and try again.", self.told())

    def test_the_newest_leaves_everything_somebody_made(self):
        self.new("maya")
        write(self.here, {"islands/maya/island.py": HI % "Mine.", "examples/01-talk/island.py": HI % "I tried this.", "python/python.exe": "running"})
        os.remove(os.path.join(self.ash, "islands", "band", "island.py"))
        self.from_ash("a lot", dict(island("noah"), **island("maya", "Somebody else."), **{
            "minigame.py": "# two\n", "examples/01-talk/island.py": HI % "New.", "islands/band/tune.py": "x = 1\n"}))
        self.told()
        self.assertTrue(github.newest())
        said = self.told()
        for file, text in (("islands/maya/island.py", HI % "Mine."), ("minigame.py", "# two\n"), ("examples/01-talk/island.py", HI % "New."),
                           ("old/examples/01-talk/island.py", HI % "I tried this."), ("islands/band/tune.py", "x = 1\n"), ("islands/band/island.py", None),
                           ("islands/noah/island.py", HI % "Hi."), ("python/python.exe", "running")):
            with self.subTest(file=file):
                self.assertEqual(read(self.here, file), text)
        self.assertIn("You had changed examples/01-talk/island.py, so there's a copy of yours in the folder called old.", said)
        self.assertIn("islands/maya is different on GitHub, and yours is still the way it was", said)
        self.assertIn("There's a new island in it, islands/noah.", said)
        self.assertEqual(github.mine(), "maya")
        # the second time there's nothing left to do
        self.assertTrue(github.newest())
        self.assertNotIn("old", self.told())

    def test_it_says_what_is_new_in_python(self):
        before = {"person": ["name", "at"], "say": ["text"], "self.good": ["who"]}
        now = {"person": ["name", "at", "does", "pace"], "say": ["text"], "self.good": ["who"], "self.until": ["check"]}
        self.assertEqual(github.new_words(before, now), ["self.until()", "person() with does and pace"])
        self.assertEqual(github.new_words(now, now), [])
        self.assertEqual(github.a_few([str(n) for n in range(50)]), "0, 1, 2, 3 and 46 more")
        self.assertEqual(github.a_few(["one", "two"]), "one and two")
        with mock.patch.object(errors, "our_words", side_effect=[before, now]):
            self.assertTrue(github.newest())
        self.assertIn("  New in Python: self.until() and person() with does and pace. docs/VOCABULARY.md has all of it.", self.told())
        self.assertTrue(github.newest())
        self.assertIn("  Nothing is new since the last time, so you had the newest already.", self.told())

    def test_the_lines_that_sound_wrong_go_from_the_top_to_the_bottom(self):
        at = ["islands/maya/island.py:%d" % n for n in (39, 9, 100)] + ["islands/maya/game.py:4", "islands/maya"]
        self.assertEqual(sorted(({"link": a} for a in at), key=github.from_the_top)[1:],
                         [{"link": a} for a in ("islands/maya/game.py:4", "islands/maya/island.py:9", "islands/maya/island.py:39", "islands/maya/island.py:100")])

    def test_a_download_from_before_there_was_a_list(self):
        os.remove(os.path.join(self.here, github.CAME))
        write(self.here, dict(island("maya", "Mine."), **{"minigame.py": "# mine\n"}))
        self.assertTrue(github.newest())
        self.assertEqual((read(self.here, "islands/maya/island.py"), read(self.here, "minigame.py"), read(self.here, "old/minigame.py")),
                         (HI % "Mine.", "# one\n", "# mine\n"))

    def test_it_comes_back_on_another_computer(self):
        self.git(self.ash, "switch", "-q", "-c", "maya")
        write(self.ash, island("maya", "From last week."))
        self.git(self.ash, "add", "-A")
        self.git(self.ash, "commit", "-q", "-m", "Add files via upload")
        self.git(self.ash, "push", "-q", "origin", "maya")
        self.answers[:] = ["y", "y"]
        self.assertEqual(github.new_island("maya"), "maya")
        self.assertEqual(read(self.here, "islands/maya/island.py"), HI % "From last week.")
        # what's in the folder now is newer than that, so it stays
        write(self.here, {"islands/maya/island.py": HI % "Today."})
        self.new("maya")
        self.assertEqual(read(self.here, "islands/maya/island.py"), HI % "Today.")

    def test_a_folder_that_is_only_old_says_so(self):
        self.assertIsNone(github.news())
        with open(os.path.join(self.here, github.CAME), encoding="utf-8") as f:
            came = json.load(f)
        write(self.here, {github.CAME: json.dumps(dict(came, made="2026-10-07"))})
        self.assertEqual(github.news(), "this folder is from October 7, so type  get the newest  to see what's new")


class ANewIsland(unittest.TestCase):
    def test_a_name_becomes_a_folder_name(self):
        self.assertEqual((github.slug("Alex-xel"), github.slug("  Maya R. ")), ("alex-xel", "maya-r"))

    def test_it_starts_with_a_folder_that_has_nothing_wrong_in_it(self):
        repo = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, repo)
        shutil.copytree(STARTER, os.path.join(repo, "template", "starter"))
        with mock.patch.object(mapvis, "mine", lambda: ("old", {})), \
                mock.patch.multiple(github, REPO=repo, with_git=lambda: False, web=lambda *_: None, say=lambda text: None, first_comes_first=lambda: None, ask=lambda question: "y" if "(y/n)" in question else ""):
            for word, name in (("chess", "Chess"), ("the-very-best-team-of-them-all", "The Very Best Team Of Them All")):
                folder = os.path.join(repo, "islands", github.new_island(word))
                self.assertEqual(manifest.faults(folder), [])
                self.assertEqual(manifest.read(folder).said["name"], name)
                self.assertEqual(github.mine(), github.slug(word))
            for word in ("starter", "sea", "!"):
                with self.assertRaises(SystemExit):
                    github.new_island(word)


class ThePlainWords(unittest.TestCase):
    def test_stop_gets_out_of_every_question(self):
        for said in ("stop", " Stop", "quit"):
            with self.subTest(said=said), mock.patch("builtins.input", return_value=said), self.assertRaises(SystemExit) as out:
                github.ask("  Press enter to open them. ")
            self.assertIn("nothing went to GitHub", str(out.exception))
        for said, got in (("", ""), (" the apples stop now ", "the apples stop now")):
            with mock.patch("builtins.input", return_value=said):
                self.assertEqual(github.ask("  What's new in it? Write one sentence: "), got)

    def test_what_people_type(self):
        for said, what in (("hand in", "hand in"), ("handin", "hand in"), ("hand-in", "hand in"), ("--hand-in", "hand in"), ("Hand it in", "hand in"),
                           ("maya hand in", "hand in"), ("hand in anyway", "hand in"), ("get the newest", "newest"), ("first", "first"), ("first maya", "first"), ("list", "list"), ("list 7", "list"), ("check", "check"), ("check maya", "check"), ("show me", "show me"), ("first-robotics", None), ("--newest", "newest"),
                           ("update", "newest"), ("new", "new"), ("--new maya", "new"), ("maya", None), ("handball", None), ("new-york", None)):
            with self.subTest(said=said):
                self.assertEqual(play.wants(said.split()), what)

    def test_it_only_says_hand_in_next_to_your_own_island(self):
        here = {name: os.path.join(pump.REPO, root, name) for name, root in (("starter", "islands"), ("maya", "islands"), ("new-one", "islands"), ("leo", "islands"), ("band", "islands"))}
        with mock.patch.object(play, "find_islands", lambda: here), mock.patch.multiple(github, mine=lambda: "maya", untouched=lambda name: name != "new-one", is_own=lambda name: name not in ("starter", "band")):
            self.assertEqual([name for name in here if "hand in" in play.next_up(name)], ["maya", "new-one"])
            self.assertIn("type  first  here", play.next_up("starter"))

    def test_the_name_can_be_anywhere(self):
        asked = []
        with mock.patch.multiple(github, hand_in=lambda *a: asked.append(a), new_island=lambda *a: asked.append(a), look_over=lambda *a: asked.append(a), mine=lambda: "maya"):
            for said, now in (("maya hand in", None), ("hand in", "maya"), ("hand in maya anyway", None), ("--new team two", None), ("hand in", None), ("check", "maya"), ("check leo", "maya")):
                play.do(play.wants(said.split()), said.split(), now)
        self.assertEqual(asked, [("maya", False), ("maya", False), ("maya", True), ("team-two",), ("maya", False), ("maya",), ("leo",)])


class ThePretendPlayer(unittest.TestCase):
    """What hand in finds out by sending somebody through all four years."""

    def through(self, example, old, new):
        folder = os.path.join(tempfile.mkdtemp(dir=pump.REPO), "maya")
        self.addCleanup(shutil.rmtree, os.path.dirname(folder))
        shutil.copytree(os.path.join(pump.EXAMPLES, example), folder)
        text = read(folder, "island.py")
        self.assertIn(old, text)
        write(folder, {"island.py": text.replace(old, new, 1)})
        return [e["say"] for e in github.play_through(folder)]

    def test_nothing_is_wrong_with_anything_that_is_finished(self):
        for root in (pump.ISLANDS, pump.EXAMPLES, pump.TEMPLATE):
            for name in sorted(os.listdir(root)):
                if name not in manifest.OWN and os.path.isfile(os.path.join(root, name, "island.json")):
                    # the lighthouse in template is the empty one the club starts with
                    folder = finished.folder() if name == "lighthouse" else os.path.join(root, name)
                    with self.subTest(island=name):
                        self.assertEqual(github.play_through(folder), [])

    def test_a_mistake_nobody_sees_in_the_first_year(self):
        self.assertEqual(self.through("13-four-years", "if self.level >= 3:", "if self.level >= 3 and self.orchard:"),
                         ["island.py line 21 uses self.orchard, and nothing in your game makes it. Write self.orchard = 0 in start, or whatever it is at the beginning. That's in year 3."])

    def test_a_mistake_that_only_somebody_sees_who_lost(self):
        self.assertEqual(self.through("13-four-years", "        self.things = [", "        if self.lost_rounds:\n            self.orchard.x = 3\n        self.things = ["),
                         ["island.py line 19 uses self.orchard, and nothing in your game makes it. Write self.orchard = 0 in start, or whatever it is at the beginning."])

    def test_a_mistake_that_only_comes_after_the_second_lost_round(self):
        self.assertEqual(self.through("13-four-years", "        self.things = [", "        if self.lost_rounds == 2:\n            self.orchard.x = 3\n        self.things = ["),
                         ["island.py line 19 uses self.orchard, and nothing in your game makes it. Write self.orchard = 0 in start, or whatever it is at the beginning."])

    def test_a_mistake_in_a_key_and_one_in_a_click(self):
        self.assertEqual(self.through("10-jump", "self.thor.jump(", "self.thor.jmup("),
                         ["island.py line 23 uses .jmup, and it has nothing called that. Did you mean .jump?"])
        self.assertEqual(self.through("08-click", "random.randint(50, 370)", "random.randnt(50, 370)"),
                         ["island.py line 25 asks for random.randnt, and there's nothing called that in random. Did you mean randint?"])

    def test_a_file_that_never_starts_anything(self):
        self.assertEqual(self.through("01-talk", '@on_talk("host")', ""), ["Nothing in island.py ever starts. Put @on_start or @on_talk over a function, or use island()."])


class WhatGitHubLetsIn(unittest.TestCase):
    def test_it_is_the_same_as_here(self):
        guard = os.path.join(pump.REPO, ".github", "workflows", "pr-guard.yml")
        if not os.path.isfile(guard):
            self.skipTest("no .github folder here, so this is the download and not the repository")
        name = re.compile(re.search(r'NAME = re\.compile\(r"(.*)"\)', read(os.path.dirname(guard), "pr-guard.yml")).group(1))
        for file in ("island.json", "island.py", "my_game.py", "My.py", "art/apple.png", "art/apple.jpg", "art/more/apple.png", "map/map.json", "map/cut/tree.png",
                     "map/alive.webp", "pictures/sea.webp", "pictures/more/sea.webp", "notes.txt", "lines.txt", "sounds/bell.mp3", "__pycache__/island.pyc"):
            with self.subTest(file=file):
                self.assertEqual(bool(github.FITS.fullmatch(file)), bool(name.fullmatch(file)))


if __name__ == "__main__":
    unittest.main()
