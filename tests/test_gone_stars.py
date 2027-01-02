"""When a star can't be had any more the corner stops asking for it, and that has to be true."""
import os
import random
import runpy
import sys
import unittest

from tests import pump
from tools import lazy, people

GAMES = {"cross-country": (1, 2, 4), "swim-dive": (3,), "baseball": (2,), "ap-capstone": (1, 2), "aapi-club": (3,)}


class GoneStars(unittest.TestCase):
    def rounds(self, island, year, who, n):
        """Plays one round and says which stars he got and which ones were said to be gone."""
        folder = os.path.join(pump.ISLANDS, island)
        game = next(one for one in lazy.games(folder) if one[0] == year)
        _, _, module, name, level, settings = game
        pump.load(island, os.path.dirname(folder))
        random.seed(1000 * n + 7)
        game = getattr(sys.modules[module], name)(level, **settings)
        plays = runpy.run_path(lazy.knows_how(folder))["plays"]
        lazy.play(game, people.PEOPLE[who](n, plays) if who in people.PEOPLE else lazy.PLAYERS[who](n), 400)
        return set(game._done), set(game._missed)

    def test_a_star_that_is_gone_is_never_won(self):
        for island, years in GAMES.items():
            for year in years:
                for who, n in (("slow", 1), ("good", 3)):
                    with self.subTest(island=island, year=year, who=who):
                        got, gone = self.rounds(island, year, who, n)
                        self.assertEqual(got & gone, set())

    def test_somebody_who_loses_knows_it_before_the_end(self):
        for island, year, who in (("cross-country", 1, "nothing"), ("cross-country", 2, "nothing"), ("baseball", 2, "slow"),
                                  ("ap-capstone", 1, "nothing"), ("ap-capstone", 2, "nothing")):
            with self.subTest(island=island, year=year):
                got, gone = self.rounds(island, year, who, 0)
                self.assertIn(3, gone - got)


if __name__ == "__main__":
    unittest.main()
