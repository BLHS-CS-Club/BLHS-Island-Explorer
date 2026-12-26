"""The places of year 1 of the AAPI Club: every monday brings its own sea and takes it away again, and every light is one of 650 people."""
import random
import unittest

from tests.test_aapi_club import begin, key, step, until

ARROWS = ("up", "down", "left", "right")


def to_the_evening(game):
    """Does every move right until the sails have come down."""
    until(game, lambda: game.first_key, 30)
    step(game, key("up"))
    for _ in range(9000):
        due = [m for m in game.waves if m.done is None and m.due <= game.time]
        step(game, *[key(m.kind) for m in due[:1]])
        if game.evening_on:
            return True
    return False


class TheBay(unittest.TestCase):
    def setUp(self):
        random.seed(3)

    def test_every_light_is_a_person(self):
        import importlib
        row = importlib.import_module(type(begin(1)).__module__)
        self.assertEqual(650, sum(row.SEATS))
        self.assertEqual(sorted(row.COME), list(range(row.PIECES)))

    def test_nobody_is_there_for_nothing_and_all_of_them_for_650(self):
        game = begin(1)
        before = 0
        for people in range(0, 651, 10):
            game.people = people
            now = sum(game.who_came())
            self.assertGreaterEqual(now, before)
            before = now
        game.people = 0
        self.assertEqual(0, sum(game.who_came()))
        game.people = 650
        self.assertEqual({5}, set(game.who_came()))


class TheMornings(unittest.TestCase):
    def test_the_evening_takes_the_mornings_away(self):
        random.seed(5)
        game = begin(1)
        self.assertEqual("rain", game.hour)
        self.assertTrue(to_the_evening(game))
        self.assertEqual("night", game.hour)
        self.assertEqual([], game.air + game.drops + game.flakes + game.sails)
        self.assertTrue(game.lamp.gone)
        self.assertEqual(27, game.awake())
        self.assertEqual(81, game.people)

    def test_somebody_who_hits_every_key_all_the_time_gets_to_the_end(self):
        for seed in range(3):
            random.seed(seed)
            game = begin(1)
            for n in range(60 * 150):
                step(game, *([key(random.choice(ARROWS))] if n % 12 == 0 else []))
                if game.over:
                    break
            self.assertTrue(game.over)
            self.assertLess(game.score, 100)


if __name__ == "__main__":
    unittest.main()
