"""The card every game starts with, the way the game builds it. A method called says or how breaks it in the browser, and nothing else here notices."""
import json
import os
import sys
import unittest

from tests import pump
from tests.test_islands import there
from tools import lazy


class Three(pump.minigame.Game):
    goals = (10, 20, 30)
    new = None

    def start(self):
        if self.new:
            self.goals = self.new


class TheCard(unittest.TestCase):
    def test_every_game_has_one_and_a_lost_round_makes_it_easier(self):
        cards = 0
        for root in pump.ROOTS:
            for folder in there(root):
                for year, key, module, name, level, settings in lazy.games(folder):
                    with self.subTest(island=os.path.basename(folder), game=name, level=level):
                        costs, cards = [], cards + 1
                        for lost in range(3):
                            game = getattr(sys.modules[module], name)(level, **settings)
                            game._easier(lost)
                            card = json.loads(json.dumps(game._card()))
                            self.assertTrue(card["title"])
                            self.assertEqual([one for one in card["says"] if not isinstance(one, str)], [])
                            pump.begin(game)
                            game.quit = True                 # or the next one can't ask for its people
                            costs.append(None if game._tasks or not game.goals else game.goals[0])
                        if costs[0] is not None:
                            self.assertEqual(costs, sorted(costs, reverse=True))
                            self.assertLess(costs[2], costs[0])
        self.assertGreater(cards, 150)

    def test_a_method_called_says_gets_noticed(self):
        class Wrong(Three):
            def says(self):
                return "Hi"
        with self.assertRaises(TypeError):
            Wrong(1)._card()


class GoalsFromStart(unittest.TestCase):
    def after(self, new, lost=1, given=Three.goals):
        game = Three(1)
        game.new, game.goals = new, given
        game._easier(lost)
        game._begin()
        return tuple(game.goals)

    def test_goals_a_game_gives_itself_in_start_get_cheaper_too(self):
        self.assertEqual(self.after((100, 300, 500)), (80, 300, 500))
        self.assertEqual(self.after((100, 300, 500), 2), (60, 300, 500))
        self.assertEqual(self.after((100, 300, 500), 0), (100, 300, 500))
        self.assertEqual(self.after((10, 20, 30)), (8, 20, 30))
        self.assertEqual(self.after((100, 300, 500), given={1: (100, 300, 500)}), (80, 300, 500))

    def test_a_game_that_only_hears_about_the_lost_rounds_starts_too(self):
        game = Three(1)
        game.new, game.lost_rounds = (9, 20, 30), 2
        game._begin()
        self.assertEqual(tuple(game.goals), (9, 20, 30))

    def test_nothing_gets_cheaper_twice(self):
        self.assertEqual(self.after(None), (8, 20, 30))
        self.assertEqual(self.after((9, 20, 30)), (9, 20, 30))
        self.assertEqual(self.after((7, 15, 25)), (7, 15, 25))


class GoalsInWords(unittest.TestCase):
    """When the first star is something to do, it's easier after a lost round too, and the start sign, the corner and the card all say the same."""
    def built(self, kind, level, settings, lost):
        game = kind(level, **settings)
        game._easier(lost)
        sign = json.loads(json.dumps(game._card()))["cheaper"]
        pump.begin(game)
        first, game.quit = game._tasks and game._tasks[0], True
        if game._tasks:
            game.over, game._top, game._done = False, 0, []
            game.finish("The end", stars=0)
        return sign, first, game._tasks and game._end.get("cheaper")

    def test_every_sign_says_when_the_first_star_got_easier(self):
        told = 0
        for root in pump.ROOTS:
            for folder in there(root):
                for year, key, module, name, level, settings in lazy.games(folder):
                    kind = getattr(sys.modules[module], name)
                    rounds = [self.built(kind, level, settings, 0)]
                    if not rounds[0][1]:
                        continue
                    rounds += [self.built(kind, level, settings, lost) for lost in (1, 2, 3)]
                    with self.subTest(game=name, year=level):
                        self.assertIsNone(rounds[0][0])
                        for (sign, first, _), before in zip(rounds[1:], rounds):
                            self.assertEqual(sign or rounds[0][1], first)
                            self.assertEqual(before[2] or before[1], first)
                            told += bool(sign)
        self.assertGreater(told, 80)

    def test_one_thing_to_do_is_not_taken_apart(self):
        game = Three(1)
        game.goals = game._tasks = ("Pull 6 flags", "Pull 9 flags", "Win")
        game.first_star = ("Pull 5 flags",)
        game._easier(2)
        self.assertEqual(game.goals, ("Pull 5 flags", "Pull 9 flags", "Win"))
        self.assertIsNone(game._cheaper_next())


if __name__ == "__main__":
    unittest.main()
