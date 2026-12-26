"""What GitHub plays after a change, and that nothing gets left out."""
import collections
import os
import unittest
from unittest import mock

from tools import lazy, parts

ALL = list(range(1, parts.MANY + 1))


class WhatAChangeNeeds(unittest.TestCase):
    def test_only_the_island_that_changed(self):
        self.assertEqual(parts.plan(["practice/chess/island.py", "practice/chess/art/net.png"]), ["practice/chess"])
        self.assertEqual(parts.plan(["islands/band/island.py", "first/maya/island.py"]), ["first/maya", "islands/band"])

    def test_everything_when_something_else_changed_too(self):
        for changed in (["minigame.py"], ["practice/chess/island.py", "tools/lazy.py"], ["practice/README.md"], ["practice/Chess & co/island.py"], []):
            with self.subTest(changed=changed):
                self.assertEqual(parts.plan(changed), ALL)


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
