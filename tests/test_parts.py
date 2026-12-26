"""What GitHub plays after a change, and that nothing gets left out."""
import collections
import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from tools import github, lazy, manifest, parts

ALL = list(range(1, parts.MANY + 1))


class WhatAChangeNeeds(unittest.TestCase):
    def test_only_the_island_that_changed(self):
        self.assertEqual(parts.plan(["practice/chess/island.py", "practice/chess/art/net.png"]), ["practice/chess"])
        self.assertEqual(parts.plan(["islands/band/island.py", "first/maya/island.py"]), ["first/maya", "islands/band"])

    def test_everything_when_something_else_changed_too(self):
        for changed in (["minigame.py"], ["practice/chess/island.py", "tools/lazy.py"], ["practice/README.md"], ["practice/Chess & co/island.py"], []):
            with self.subTest(changed=changed):
                self.assertEqual(parts.plan(changed), ALL)


class AnIslandThatComesIn(unittest.TestCase):
    """What a pull request with one island in it hears, when nothing else is wrong with it."""

    def comes_in(self, **said):
        repo = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, repo)
        github.write(os.path.join(repo, "practice", "chess", "island.py"), b"")
        github.write(os.path.join(repo, "practice", "chess", "island.json"), manifest.typed(dict({"name": "Chess Club", "map": "chess"}, **said)).encode("utf-8"))
        with mock.patch.object(parts, "REPO", repo), mock.patch.object(manifest, "REPO", repo), mock.patch.object(parts.errors, "REPO", repo), \
                mock.patch.multiple(github, check=lambda folder: [], without_looking=None), mock.patch.multiple(parts, runs=lambda names: True, of_island=lambda at: []), \
                mock.patch.dict(os.environ), contextlib.redirect_stdout(io.StringIO()) as out:
            return parts.one_island("practice/chess"), out.getvalue()

    def test_it_needs_all_the_sentences(self):
        asked, fact = manifest.questions("club", "Chess Club", 4, "maya"), {"text": "Mondays after school.", "source": "maya"}
        fine, said = self.comes_in(**asked)
        self.assertFalse(fine)
        self.assertEqual(said, "\npractice/chess/island.json:4\n  Your island.json still needs: what people do there, what it is, when it meets, how to join, "
                               "what you do in later years, what people at school say, what goes in the yearbook.\n")
        written = {"about": "You play chess.", "facts": dict.fromkeys(asked["facts"], fact), "later_years": ["You win."] * 3,
                   "people_say": {"great": ["You won?"], "good": ["You played?"], "rough": "I never win."}, "extras": {"yearbook": ["I won."]}}
        self.assertEqual(self.comes_in(**written), (True, ""))
        # one that isn't in the file at all is missing too, and then there's no line to go to
        del written["people_say"]
        self.assertEqual(self.comes_in(**written), (False, "\npractice/chess/island.json\n  Your island.json still needs: what people at school say.\n"))


class NothingGetsLeftOut(unittest.TestCase):
    def test_every_file_is_in_one_part(self):
        there = {name[:-3] for name in os.listdir(os.path.join(parts.REPO, "tests")) if name.startswith("test_") and name.endswith(".py")}
        got = collections.Counter(name for n in ALL for name in parts.files(n))
        self.assertEqual(set(got), there)
        self.assertEqual({name for name, many in got.items() if many > 1}, {"test_lazy"})

    def test_every_island_is_in_one_part(self):
        folders, got = lazy.islands(), []
        for n in ALL:
            with mock.patch.dict(os.environ, BLHS_PART=str(n)):
                got += parts.mine(folders)
        self.assertEqual(sorted(got), sorted(folders))

    def test_one_island_is_only_that_one(self):
        with mock.patch.dict(os.environ, BLHS_ONLY="islands/band"):
            self.assertEqual(parts.mine(lazy.islands()), [os.path.join(parts.REPO, "islands", "band")])
        self.assertEqual(parts.of_island("islands/key-club"), ["test_key_club", "test_key_club_hours", "test_key_club_hunger", "test_key_club_soak"])
