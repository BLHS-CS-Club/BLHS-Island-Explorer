"""Key Club, year 3: Hunger behind the old wall. What counts, what doesn't, and that everything happens that's in the round."""
import os
import random
import runpy
import unittest

import minigame
from tests import pump
from tools import lazy, people


def night():
    pump.load("key-club")
    random.seed(3)
    return pump.begin(__import__("hunger").Hunger(3))


def go(game, seconds, held=(), press=None, pointer=(300, 100, False)):
    """Some time goes by, with these keys down."""
    way = ("right" in held) - ("left" in held), ("down" in held) - ("up" in held)
    for step in range(int(seconds * 60)):
        minigame._step(game, {"h": tuple(held), "m": way, "p": pointer, "e": [["press", press]] if press and not step else [], "n": 1})


def fed(game, n=3):
    """A game where he has n cans on his head and the lowest mouth is wide open."""
    go(game, 3)
    game.feeding = False
    for can in game.cans:
        can.remove()
    while len(game.stack) < n:
        can = game.throw_can(300, .5)
        game.catches(can)
    face = game.faces[2]
    face.mood, face.open = "open", True
    return face


class Hunger(unittest.TestCase):
    def test_a_can_in_an_open_mouth_counts(self):
        game = night()
        fed(game)
        was = game.eaten
        go(game, .05, ("space",), "space")
        go(game, 1.2)
        self.assertEqual(game.eaten, was + 3, [(c.state, c.gone) for c in game.cans])
        self.assertEqual(game.score, game.eaten)
        self.assertEqual(game.stack, [])

    def test_a_shut_mouth_throws_one_on_his_head(self):
        game = night()
        fed(game).open = False
        game.stage, was = "eats", game.eaten
        go(game, .05, ("space",), "space")
        go(game, .75)
        self.assertEqual(game.eaten, was)
        self.assertEqual(game.busy, "bonked")
        go(game, 1.5)
        self.assertIsNone(game.busy)
        left = [c for c in game.cans if not c.gone and c.state != "rains"]
        self.assertLess(len(left), 3)

    def test_a_click_on_the_mouth_does_the_same(self):
        game = night()
        face = fed(game)
        was = game.eaten
        minigame._step(game, {"h": (), "m": (0, 0), "p": (face.x, face.deep + 20, False), "e": [["click", face.x, face.deep + 20, []]], "n": 1})
        go(game, 1.2)
        self.assertEqual(game.eaten, was + 3)

    def test_nobody_carries_more_than_eight(self):
        game = night()
        fed(game, 8)
        game.throw_can(game.thor.x, .5)
        go(game, 1.5)
        self.assertEqual(len(game.stack), 8)

    def test_under_the_hand_he_loses_them(self):
        game = night()
        fed(game, 4)
        game.stage = "eats"
        game.run(game.slap())
        go(game, .6)
        self.assertEqual(game.tip.text, "[%s] Run" % ("right" if game.thor.x >= game.hands[0].x else "left"))
        go(game, 1.5)
        self.assertEqual(game.stack, [])
        self.assertEqual(game.busy, "flat")
        go(game, 1.6)
        self.assertIsNone(game.busy)

    def test_who_runs_away_from_the_shadow_keeps_them(self):
        game = night()
        fed(game, 4)
        game.stage = "eats"
        game.run(game.slap())
        go(game, 2.2, ("right",))
        self.assertGreaterEqual(len(game.stack), 4)
        self.assertIsNone(game.busy)

    def test_the_first_can_and_the_first_mouth_wait_for_him(self):
        game = night()
        go(game, 9)
        self.assertEqual(game.stage, "wakes")
        self.assertEqual(game.tip.text, "[right] Catch")
        go(game, .4, ("right",))
        go(game, .3)
        self.assertEqual(len(game.stack), 1)
        self.assertEqual(game.tip.text, "[space] Hold")
        go(game, 1.5, ("space",), "space")
        self.assertEqual(game.letting.text, "[space] Let go")
        go(game, 1)
        self.assertEqual(game.eaten, 1)
        self.assertEqual(game.letting.text, "")

    def test_no_mouth_opens_while_the_first_hands_come_down(self):
        game = night()
        for step in range(28 * 60):
            go(game, 1 / 60, ("right",) if step < 20 or step // 50 % 2 else ("left",))
            if game.town < 3 and not game.sucks and any(h.falls for h in game.hands):
                self.assertFalse([f for f in game.faces if f.open and not f.coming])

    def test_he_gets_chewed_when_he_stands_too_close(self):
        game = night()
        fed(game, 2)
        game.stage = "eats"
        game.thor.x = 470
        game.run(game.breathes_in())
        go(game, .6)
        self.assertEqual(game.busy, "eaten")
        go(game, 3, ("left",))
        self.assertIsNone(game.busy)
        self.assertEqual(game.thor.alpha, 1)
        self.assertLess(game.thor.x, 460)

    def test_everything_happens_and_it_takes_two_minutes(self):
        """All the parts come, one after the other, and a slow browser never gets more than 75 things at once."""
        plays = runpy.run_path(os.path.join(lazy.PLAYS, "key-club.py"))["plays"]
        for n, who in enumerate(people.PEOPLE):
            with self.subTest(who=who):
                pump.load("key-club")
                random.seed(n + 1)
                game = __import__("hunger").Hunger(3)
                stages, most, plain = [], [0], game.update

                def update(dt):
                    plain(dt)
                    if game.stage not in stages:
                        stages.append(game.stage)
                    most[0] = max(most[0], len(game._all))
                game.update = update
                lazy.play(game, people.PEOPLE[who](n, plays))
                self.assertTrue(game.over)
                self.assertEqual(stages, ["wakes", "eats", "bag", "climbs", "flies", "bites", "full", "home", "morning"])
                self.assertTrue(90 <= game.time <= 130, game.time)
                self.assertLessEqual(most[0], 80)
                self.assertEqual(game.score, game.eaten)

    def test_the_bag_comes_back_when_his_mouth_is_shut(self):
        game = night()
        go(game, 1)
        game.stage, game.lets_go, game.lost = "flies", False, 0
        game.says, game.bag = "no", game.thor
        game.update = lambda dt: None
        game.drops_bag()
        self.assertIs(game.lets_go, False)
        self.assertGreater(game.lost, 0)
        game.lost, game.stage = 0, "bites"
        game.drops_bag()
        self.assertIs(game.lets_go, True)

    def test_up_there_a_key_points_to_the_next_can(self):
        game = night()
        go(game, 1)
        game.stage, game.flying, game.fly_x, game.fly_y = "flies", [], 200, 150
        game.can_flies_up()
        can = game.flying[0]
        for x, key in ((320, "[right] Steer"), (80, "[left] Steer"), (205, "")):
            can.x = x
            game.hints(.03)
            self.assertEqual(game.tip.text, key)
        can.x, can.speed_, can.z = 320, -100, can.y - 260       # this one has fallen past him
        game.hints(.03)
        self.assertEqual(game.tip.text, "")

    def test_whoever_does_nothing_gets_no_star(self):
        game = night()
        for i in range(140):
            if game.over:
                break
            go(game, 1)
        self.assertTrue(game.over)
        self.assertLess(game.score, game.goals[0])


if __name__ == "__main__":
    unittest.main()
