"""Somebody's lighthouse on its way to GitHub, and what new says until it's there."""
import json
import os
import re
import shutil
import threading
import unittest
from unittest import mock

import play
from tests import test_handing_in as handing
from tests import test_practice_and_examples as practice
from tests.test_first_steps import FINISHED, folder_with, shortest
from tools import github, manifest, steps

# the pretend GitHub in the other file leaves this one out
LOCK = github.first_comes_first
CHECK, seen = steps.check, {}


def check(folder):
    """The same code gets the same answer, so it only has to be played once."""
    code = tuple(handing.read(folder, name) for name in ("island.py", "lighthouse.py"))
    if code not in seen:
        seen[code] = CHECK(folder)
    return dict(seen[code])


class TheFirst:
    """The same with Git and with the download."""

    def setUp(self):
        super().setUp()
        self.patch(steps, check=check)

    def works_on_it(self, n):
        handing.write(self.here, {"first/maya/" + name: code for name, code in shortest(n).items()})

    def locked(self, *answers):
        self.answers[:] = answers
        with self.assertRaises(SystemExit) as out:
            LOCK()
        self.told()
        return str(out.exception)

    def begins(self):
        self.assertEqual(github.new_island("Maya", first=True), "maya")
        self.assertIn("Your island is in the folder first/maya. The map and the pictures are in it already, and you write the code.", self.told())
        self.assertEqual([handing.read(self.here, "first/maya/" + name) for name in ("island.py", "lighthouse.py")], ["", ""])
        folder = os.path.join(self.here, "first", "maya")
        self.assertEqual(sorted(manifest.walk(folder)), sorted(f for f in manifest.walk(FINISHED) if not f.startswith("__pycache__")))
        self.assertEqual((manifest.faults(folder), manifest.read(folder).said["name"], manifest.read(folder).said["owner"]), ([], "Maya's Lighthouse", "maya"))
        self.assertEqual((github.my_first(), github.mine()), ("maya", "maya"))

    def the_whole_way(self, upload=lambda: None):
        self.assertIn("Type  first  to start yours", self.locked(""))
        self.begins()
        self.assertIn('Next is number 1, "The sailor talks". island.py is still empty.', self.locked())
        self.works_on_it(6)
        self.assertIn('Next is number 7, "The dark takes them to the rocks".', self.locked())
        done, said = self.hand_in()
        self.assertFalse(done)
        self.assertIn("Your lighthouse isn't finished yet. Next is number 7", said)
        self.works_on_it(8)
        self.assertIn("now it only has to get on GitHub. Type  hand in", self.locked())
        done, said = self.hand_in("my lighthouse")
        self.assertTrue(done, said)
        self.assertIn("when your idea has a yes, type  new  here", said)
        upload()
        self.assertEqual(self.pull_request(), sorted("first/maya/" + f for f in manifest.walk(os.path.join(self.here, "first", "maya"))))
        LOCK()
        return said

    def test_a_copy_does_not_get_in(self):
        self.begins()
        for name in ("island.py", "lighthouse.py"):
            shutil.copy(os.path.join(FINISHED, name), os.path.join(self.here, "first", "maya"))
        done, said = self.hand_in()
        self.assertFalse(done)
        # her words are the finished one's too, and that comes first
        self.assertIn("now change what sailor says to something of your own", said)
        self.works_on_it(8)
        shutil.copy(os.path.join(FINISHED, "lighthouse.py"), os.path.join(self.here, "first", "maya"))
        handing.write(self.here, {"first/maya/island.py": shortest(8)["island.py"].replace("Boats", "Lighthouse"),
                                  "first/maya/lighthouse.py": handing.read(self.here, "first/maya/lighthouse.py").replace("After a minute a sea monster opens its eye.", "A whale swims by.")})
        done, said = self.hand_in()
        self.assertFalse(done)
        self.assertIn("Your lighthouse isn't finished yet. Most of your code is the same as the finished one's", said)


class WithGit(TheFirst, handing.PretendGitHub):
    def test_from_nothing_to_an_island_for_the_game(self):
        self.the_whole_way()
        self.patch(github, first_comes_first=LOCK)
        self.assertEqual(self.new("chess"), "chess")
        self.assertEqual((self.on(), github.at_of("chess"), github.my_first()), ("chess", "islands/chess", None))
        handing.write(self.here, {"islands/chess/island.py": handing.HI % "Chess."})
        self.assertTrue(self.hand_in("chess club")[0])
        self.assertEqual(self.pull_request("chess"), ["islands/chess/%s" % f for f in ("game.py", "island.json", "island.py", "paint.txt")])
        # the new one knows whose it is, and that's still known when the first one isn't in the folder anymore
        self.assertEqual(json.loads(handing.read(self.here, "islands/chess/island.json"))["owner"], "maya")
        self.assertEqual(self.new("origami"), "origami")
        self.assertNotIn("What's the nickname on your first island?", self.told())

    def test_ash_can_open_it_for_somebody(self):
        self.from_ash("leo was here last year", {"first/open.txt": "One nickname on each line.\nLeo\n"})
        self.assertIn("Type  first  to start yours", self.locked("noah"))
        self.answers[:] = ["leo"]
        LOCK()

    def test_a_nickname_somebody_else_has(self):
        self.from_ash("noah's first island", {"first/noah/island.json": handing.island("noah")["islands/noah/island.json"], "first/noah/island.py": shortest(8)["island.py"]})
        self.answers[:] = ["n"]
        with self.assertRaises(SystemExit):
            github.new_island("noah", first=True)
        with self.assertRaises(SystemExit):
            self.new("noah")


class WithoutGit(TheFirst, handing.TheDownload):
    def upload(self):
        """She drags her folder onto the page."""
        shutil.copytree(os.path.join(self.here, "first", "maya"), os.path.join(self.ash, "first", "maya"), dirs_exist_ok=True)
        self.git(self.ash, "switch", "-q", "-C", "maya")
        self.git(self.ash, "add", "-A")
        self.git(self.ash, "commit", "-q", "-m", "Add files via upload")
        self.git(self.ash, "push", "-q", "origin", "maya")

    def test_from_nothing_to_an_island_for_the_game(self):
        said = self.the_whole_way(self.upload)
        self.assertIn("/x/upload/main/first", said)
        self.assertEqual(self.new("chess"), "chess")
        self.assertEqual((github.my_first(), github.mine()), ("maya", "chess"))

    def test_on_another_computer(self):
        self.begins()
        self.works_on_it(8)
        self.upload()
        shutil.rmtree(self.here)
        self.unzip()
        # it's only on a branch, so it has to come here before anybody can say that it's finished
        self.answers[:] = ["y"]
        self.assertEqual(github.new_island("maya", first=True), "maya")
        self.assertEqual(handing.read(self.here, "first/maya/lighthouse.py"), shortest(8)["lighthouse.py"])
        LOCK()

    def test_ash_can_open_it_for_somebody(self):
        self.from_ash("leo was here last year", {"first/open.txt": "One nickname on each line.\nleo\n"})
        self.answers[:] = ["leo"]
        LOCK()

    def test_the_newest_leaves_it_alone(self):
        self.begins()
        self.works_on_it(3)
        self.from_ash("a lot", {"first/leo/island.json": handing.island("leo")["islands/leo/island.json"], "first/leo/island.py": shortest(8)["island.py"], "minigame.py": "# two\n"})
        self.assertTrue(github.newest())
        self.assertEqual((handing.read(self.here, "first/maya/island.py"), handing.read(self.here, "first/leo/island.py")), (shortest(3)["island.py"], shortest(8)["island.py"]))

    def test_without_internet_it_goes_by_what_works(self):
        self.begins()
        self.works_on_it(8)
        self.patch(github, HOME="http://127.0.0.1:9/x", DOWNLOADS="http://127.0.0.1:9/x")
        LOCK()


class NextToTheGame(practice.APageThatIsOpen):
    def setUp(self):
        super().setUp()
        self.show, self.news = play.Show("mine"), []
        # play.py looks in a thread of its own, and here it has to be done before the test goes on
        self.show.first, self.show.lock = True, threading.RLock()
        self.show.count = lambda: self.show.look(self.show.stamp(), "mine", self.folder)
        for on, name, what in ((github, "say", self.news.append), (steps, "check", check)):
            fake = mock.patch.object(on, name, what)
            fake.start()
            self.addCleanup(fake.stop)

    def saved(self, n):
        folder_with(self.folder, shortest(n))
        return self.show.state()

    def test_the_corner_says_how_much_works(self):
        self.assertEqual([self.saved(n)["works"] for n in (0, 3, 5, 8)], ["0 of 8 work", "3 of 8 work", "5 of 8 work", "8 of 8 work"])
        self.assertIn("New: The keeper opens your game.", self.news[1])
        self.assertIn("All of it works, so type  hand in  now.", self.news[3])

    def test_they_start_next_to_the_keeper_when_everything_new_is_in_the_game(self):
        began = []
        for n in (0, 2, 3, 6):
            self.saved(n)
            began.append((re.findall(r"at=(\w+)", self.show.url()) or [None])[0])
        self.assertEqual(began, [None, None, "olga", "olga"])

    def test_nobody_counts_somebody_elses(self):
        with mock.patch.object(play, "find_islands", lambda: {n: os.path.join(play.REPO, "first", n) for n in ("leo", "maya")}), \
                mock.patch.object(github, "my_first", lambda: "maya"):
            self.assertEqual([play.Show(n).first for n in ("leo", "maya")], [False, True])


class TheFinishedOne(unittest.TestCase):
    def test_it_is_there_and_nobody_hands_it_in(self):
        self.assertEqual(os.path.realpath(play.find_islands()[play.FINISHED]), os.path.realpath(FINISHED))
        self.assertFalse(github.is_here(play.FINISHED))
        with mock.patch.object(github, "first_comes_first"), self.assertRaises(SystemExit):
            github.new_island(play.FINISHED, first=True)
        self.assertIn("this is the finished one, so type  first", play.next_up(play.FINISHED))


class ThePlainWords(unittest.TestCase):
    def test_first_plays_the_one_somebody_has(self):
        made = []
        with mock.patch.multiple(github, my_first=lambda: "maya", new_island=lambda *a, **k: made.append((a, k))):
            self.assertEqual(play.do("first", ["first"]), "maya")
            self.assertEqual(play.do("first", ["first", "maya"]), "maya")
            play.do("first", ["first", "team", "two"])
        self.assertEqual(made, [(("team-two",), {"first": True})])


if __name__ == "__main__":
    unittest.main()
