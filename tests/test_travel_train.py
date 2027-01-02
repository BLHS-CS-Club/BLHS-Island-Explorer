"""The night train in the fourth year of the Travel Club."""
import os
import random
import unittest

from tests import pump

ISLE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "practice")


class Train(unittest.TestCase):
    def begin(self, seed=3, near=None, heads=16):
        """The whole game, or with near only the way back to the train, from that far away"""
        pump.load("travel-club")
        import train
        from minigame import Actor

        class Water(train.NightTrain):
            def play(self):
                self.all = heads
                self.counts = [8]
                self.heads = [Actor("head-1", 120, 245, z=60)]
                self.heads[0].home = 120
                yield from self.nobody_left()
                yield from self.ski()
                yield from self.ten()

        random.seed(seed)
        self.train = train
        return pump.begin((train.NightTrain if near is None else Water)(4))

    def goes(self, game, seconds, down=(), until=None, press=None):
        """so many seconds with these keys down, and it stops when until() is true"""
        for i in range(int(seconds * 60)):
            arrows = ("right" in down) - ("left" in down), 0
            events = [["press", "space"]] if press and i % press == 0 else []
            pump.minigame._step(game, {"h": list(down), "m": arrows, "p": None, "e": events, "n": 1})
            if until and until() or game.over:
                break

    def test_a_friend_runs_after_the_pretzel_right_into_the_train(self):
        game = self.begin()
        self.goes(game, 0.8)
        self.goes(game, 3, ["right"], until=lambda: game.hangs > game.door() - 20)
        self.goes(game, 0.3)
        self.goes(game, 0.1, press=60)
        self.goes(game, 1)
        self.assertGreaterEqual(game.count, 1)
        self.assertEqual(len(game.heads), game.count)

    def test_whoever_catches_the_pretzel_eats_it_but_not_before_he_knows_how_it_works(self):
        game = self.begin()
        self.goes(game, 7)
        self.assertEqual(game.count, 0)
        self.assertEqual(game.left_over, 3)
        game.friends[0].state = "in"
        game.count = 1
        game.bites(game.friends[1])
        self.assertEqual(game.left_over, 2)
        self.assertIn("bite", game.told[0])

    def test_the_key_at_the_pretzel_is_the_one_he_needs(self):
        game = self.begin()
        self.goes(game, 0.8)
        self.assertEqual(game.plate.text, "[right] To the light")
        self.goes(game, 3, ["right"], until=lambda: game.hangs > game.door() - 20)
        self.goes(game, 0.3)
        self.assertEqual(game.plate.text, "[space] Pull up!")

    def test_a_bit_beside_the_light_costs_nothing(self):
        game = self.begin()
        self.goes(game, 3, ["right"], until=lambda: game.hangs > game.door() - 60)
        game.tip, game.swings_by = game.hangs, 0
        game.press("space")
        self.assertEqual((game.up > 0, game.left_over), (True, 3))
        self.assertTrue(any(who.state == "runs" for who in game.friends))

    def test_the_light_says_where_it_goes_next(self):
        game = self.begin()
        game.set_up(1)
        saw = []
        self.goes(game, 16, until=lambda: saw.append((game.moves_soon > 0, game.lit_now)) or game.lit_now == 1)
        self.assertEqual(game.lit_now, 1)
        self.assertGreater(saw.count((True, 0)), 60)

    def test_after_lost_rounds_the_first_star_costs_fewer_friends(self):
        for lost, need in ((0, 4), (1, 3), (2, 2)):
            pump.load("travel-club")
            import train
            game = train.NightTrain(4)
            game._easier(lost)
            pump.begin(game)
            self.assertEqual(game.need, need)
            self.assertTrue(game.goals[0].startswith("%d friends" % need))

    def test_a_stranger_gets_off_again(self):
        game = self.begin()
        game.set_up(1)
        odd = [who for who in game.friends if who.odd][0]
        game.run(game.gets_in(odd, True))
        self.goes(game, 3)
        self.assertEqual(game.heads, [])
        self.assertIn(odd, game.friends)

    def test_nobody_gets_a_star_for_doing_nothing_or_for_pressing_everything(self):
        for press in (None, 7):
            game = self.begin()
            self.goes(game, 170, press=press)
            self.assertTrue(game.over)
            self.assertEqual(game.stars, 0)

    def test_a_log_wants_a_jump_and_a_pier_doesnt(self):
        for kind, jumps, falls in (("log", False, 1), ("log", True, 0), ("pier", False, 0), ("pier", True, 1)):
            game = self.begin(near=150)
            self.goes(game, 40, until=lambda: game.steers)
            game.near = 150
            it = game.floats_by(kind)
            self.goes(game, 5, until=lambda: it.x - game.camera - game.near < 62)
            self.goes(game, 0.8, press=600 if jumps else None)
            self.assertEqual(game.falls, falls, (kind, jumps))

    def test_he_always_gets_back_on_and_the_third_star_is_for_staying_dry(self):
        for near, way, stars in ((390, "car", 3), (260, "rail", 3), (120, "sea", 2)):
            game = self.begin(near=near)
            game.earn(1), game.earn(2)
            self.goes(game, 40, until=lambda: game.steers)
            game.floats_by = lambda *what: None
            self.goes(game, 40, until=lambda: game.near == -1 or not game.steers or setattr(game, "near", near - game.pan))
            self.goes(game, 30)
            self.assertTrue(game.over)
            self.assertEqual((game.lands, game.stars), (way, stars))


if __name__ == "__main__":
    unittest.main()
