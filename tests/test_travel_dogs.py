"""The sled dogs in the third year of the Travel Club."""
import os
import random
import unittest

from tests import pump

ISLE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "practice")


class Dogs(unittest.TestCase):
    def begin(self, seed=3):
        pump.load("travel-club")
        import dogs
        random.seed(seed)
        return pump.begin(dogs.SledDogs(3))

    def goes(self, game, seconds, down=(), until=None, press=None):
        """so many seconds with these keys down, and it stops when until() is true"""
        for i in range(int(seconds * 60)):
            arrows = 0, ("down" in down) - ("up" in down)
            events = [["press", "space"]] if press and i % press == 0 else []
            pump.minigame._step(game, {"h": list(down), "m": arrows, "p": None, "e": events, "n": 1})
            if until and until() or game.over:
                break

    def first_one(self):
        """he has picked up the first friend, and the lesson with the tree is over"""
        game = self.begin()
        self.goes(game, 9, down=("up",), until=lambda: game.riders)
        self.goes(game, 9, until=lambda: game.trees)
        self.goes(game, 9, down=("down",), until=lambda: game.gap_trees)
        return game

    def test_the_dogs_wait_until_he_drives_up_to_the_first_friend(self):
        game = self.begin()
        self.goes(game, 5)
        self.assertEqual((game.tip.text, game.riders), ("[up] Pick up", []))
        self.assertLess(game.speed, 40)
        self.goes(game, 9, down=("up",), until=lambda: game.riders)
        self.assertEqual([who.who for who in game.riders], ["girl-curls"])
        self.assertEqual(game.crashes, 0)

    def test_nobody_gets_a_star_for_doing_nothing_or_for_pressing_everything(self):
        for press in (None, 7):
            game = self.begin()
            self.goes(game, 150, press=press)
            self.assertTrue(game.over)
            self.assertEqual(game.stars, 0)

    def test_the_key_says_which_way_around_a_tree_is_and_goes_away(self):
        game = self.first_one()
        game.gap_trees, game.next_tree, game.next_friend, game.trees = 0, 1e9, 1e9, []
        game.lane = dogs_middle = 246
        self.goes(game, 1)
        game.tree(game.base + 460, dogs_middle - 8)
        self.goes(game, 0.05)
        self.assertEqual(game.tip.text, "[down] Around")
        self.goes(game, 0.4, down=("down",))
        self.assertEqual(game.tip.text, "")

    def test_it_gets_slower_after_lost_rounds(self):
        pump.load("travel-club")
        import dogs
        speeds = []
        for lost in (0, 1, 2):
            game = dogs.SledDogs(3)
            game._easier(lost)
            pump.begin(game)
            game.part(200, 200, 1, 400, 0)
            speeds.append((game.fast, -game.gap_trees))
        self.assertEqual(speeds, sorted(speeds, reverse=True))

    def test_a_tree_costs_a_friend_and_he_waits_further_ahead(self):
        game = self.first_one()
        game.gap_trees, game.next_tree = 0, 1e9
        tree = game.tree(game.base + 260, game.row)
        self.goes(game, 2, until=lambda: tree.hit)
        self.assertEqual((game.riders, len(game.balls), game.crashes), ([], 1, 1))
        self.assertIn("A tree!", game.told[0])
        self.goes(game, 4, until=lambda: not game.balls)
        self.assertIn("girl-curls", [who.who for who in game.sitting])

    def test_space_pulls_him_back_onto_the_sled(self):
        game = self.begin()
        self.goes(game, 3)
        game.run(game.drags())
        self.goes(game, 0.3)
        self.assertIsNotNone(game.dragged)
        self.goes(game, 1, press=6, until=lambda: game.dragged is None)
        self.assertIsNone(game.dragged)

    def test_yelling_for_nothing_costs_a_friend_the_second_time(self):
        game = self.first_one()
        game.gap_trees, game.next_tree = 0, 1e9
        self.goes(game, 1)
        self.goes(game, 0.1, press=100)
        self.assertEqual((len(game.riders), len(game.balls)), (1, 0))
        self.goes(game, 0.8)
        self.goes(game, 0.1, press=100)
        self.assertEqual((len(game.riders), len(game.balls)), (0, 1))

    def on_the_hill(self, friends=5):
        """right to the foot of the hill, with so many friends on the sled"""
        pump.load("travel-club")
        import dogs

        class Hill(dogs.SledDogs):
            forest = root = hares = lake = lambda self: iter(())
        random.seed(3)
        game = pump.begin(Hill(3))
        for who in dogs.EIGHT[:friends]:
            game.seat(who, game.base)
        game.out = dogs.EIGHT[friends:]
        self.goes(game, 14, until=lambda: game.climbs)
        self.assertTrue(game.climbs)
        return game

    def test_a_snowball_rolls_somebody_up_and_pushes_them_back(self):
        game = self.on_the_hill()
        self.assertEqual(sorted(r.pushes for r in game.riders if r.pushes is not None), [0, 1, 2])
        game.ball_starts(game.row, False, True, 60)
        ball = game.snowballs[-1]
        ball.x, was = game.base + 230, len(game.riders)
        self.goes(game, 3, until=lambda: ball.met)
        self.assertEqual((len(game.riders), len(game.below), ball.kind), (was - 1, 1, "mid_in"))
        self.assertLess(game.speed, 0)

    def test_whoever_stops_yelling_slides_back_but_not_forever(self):
        game = self.on_the_hill(0)
        self.goes(game, 2.5)
        x = game.base
        self.goes(game, 1)
        self.assertLess(game.base, x)
        self.goes(game, 60, until=lambda: game.on_sled)
        self.assertTrue(game.on_sled)

    def test_the_snow_never_ends_before_the_edge_of_the_screen(self):
        game = self.begin()
        while not game.over and not game.over_there:
            self.goes(game, 0.1)
            if (game.climbs or game.on_sled) and not game.over_there:
                left = game.camera - 24
                for it in sorted(game.pieces, key=lambda p: p.x):
                    if it.x - 344 <= left + 0.01:
                        left = max(left, it.x + 344)
                self.assertGreaterEqual(left, game.camera + 661, "at second %.1f" % game.time)

    def test_only_one_of_them_talks_at_a_time(self):
        game = self.begin(5)
        while not game.over and not game.over_there:
            self.goes(game, 0.1, down=(("up",), ("down",))[int(game.time / 2) % 2])
            talking = [a.bubble[0] for a in game._all if a.bubble and a.bubble[0] not in ("!", None)]
            self.assertLessEqual(len(talking), 1, "at second %.1f: %s" % (game.time, talking))

    def test_on_by_keeps_the_dogs_on_the_trail(self):
        game = self.begin()
        self.goes(game, 4)
        game.run(game.hare_comes())
        self.goes(game, 8, until=lambda: game.hare and game.hare.fun)
        self.assertTrue(game.hare.fun)
        self.goes(game, 0.1, press=1)
        self.assertFalse(game.hare.fun)

    def test_the_sled_goes_where_the_dogs_went(self):
        game = self.begin()
        self.goes(game, 3)
        game.gap_trees, game.next_tree = 0, 1e9
        self.goes(game, 0.6, down=("up",))
        lane = game.lane
        self.goes(game, 2.4)
        self.assertLess(abs(game.row - lane), 14)


if __name__ == "__main__":
    unittest.main()
