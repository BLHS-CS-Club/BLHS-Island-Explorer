"""Year 3 of cross country: five of them count, the lower number wins, and nobody finds the trail in the dark."""
import random
import runpy
import sys
import unittest

from tests import pump
from tools import lazy, people


def begin(seed=1):
    pump.load("cross-country")
    random.seed(seed)
    game = sys.modules["five"].Five(3)
    pump.begin(game)
    return game


def wait(game, seconds, at_once=1, held=(), events=()):
    for i in range(int(seconds * 60 / at_once)):
        across, down = ("right" in held) - ("left" in held), ("down" in held) - ("up" in held)
        pump.minigame._step(game, {"h": list(held), "m": (across, down), "p": None, "e": list(events) if i == 0 else [], "n": at_once})


def started(seed=1):
    """The first high five is already done, so everybody runs."""
    game = begin(seed)
    game.claps = 1
    wait(game, 0.1)
    return game


def place(game, x, ledge):
    """Puts Thor somewhere."""
    game.ledge, game.leap, game.vx = ledge, None, 0
    game.thor.x, game.thor.y, game.thor.z = x, sys.modules["five"].FEET[ledge] + 8, 0


class TheCount(unittest.TestCase):
    def test_seven_against_seven_and_nobody_twice(self):
        game = begin()
        self.assertEqual((len(game.ours), len(game.rivals)), (7, 7))
        self.assertEqual(len({one.who for one in game.ours + game.rivals}), 14)

    def test_only_the_first_five_count(self):
        game = begin()
        mine = game.ours
        game.came = [mine[0], mine[1], mine[2], mine[3], mine[4], mine[5]] + game.rivals[:2]
        self.assertEqual(game.places(0), [1, 2, 3, 4, 5])

    def test_the_lower_number_wins_and_a_tie_goes_to_the_sixth_runner(self):
        for order in ("ototottoototot", "oottottooottot", "ttoototoototot", "otototottootot"):
            game = begin()
            ours, theirs = list(game.ours), list(game.rivals)
            game.came = [ours.pop(0) if who == "o" else theirs.pop(0) for who in order]
            a, b = sum(game.places(0)), sum(game.places(1))
            game.going = False
            game.run(game.count())
            wait(game, 4)
            sixth = [who for i, who in enumerate(order) if order[:i + 1].count(who) == 6 and order[i] == who][0]
            self.assertEqual(bool(game.wins), a < b or a == b and sixth == "o", (order, a, b))

    def test_the_trail_goes_up_three_ledges(self):
        game = begin()
        five = sys.modules["five"]
        one, seen = game.rivals[0], []
        for far in range(0, five.GOAL, 10):
            one.far = far
            one.put()
            if 0 < one.x < 640:
                seen.append(one.ledge)
        self.assertEqual(seen, sorted(seen))
        self.assertEqual(set(seen), {0, 1, 2})


class HighFives(unittest.TestCase):
    def test_somebody_tired_gets_fast_and_only_while_he_moves(self):
        game = started()
        wait(game, 0.2)
        one = game.ours[3]
        one.far, one.breath, one.fast, one.slapped = 400, 0, 0, -9
        one.put()
        place(game, one.x, 0)
        wait(game, 0.1)
        self.assertLessEqual(one.fast, 0)              # standing next to somebody isn't a high five
        place(game, one.x - 60, 0)
        wait(game, 0.4, held=("right",))
        self.assertGreater(one.fast, 1)
        self.assertEqual(one.breath > 0.8, True)
        before = one.far
        wait(game, 1)
        self.assertGreater(one.far - before, 130)

    def test_nobody_else_runs_before_his_first_high_five(self):
        game = begin()
        wait(game, 2)
        before = [one.far for one in game.ours[1:] + game.rivals]
        wait(game, 2)
        self.assertEqual(before, [one.far for one in game.ours[1:] + game.rivals])
        self.assertIs(game.aims, game.first)           # and the arrow shows who needs it
        place(game, game.first.x - 60, 0)
        wait(game, 0.6, held=("right",))
        self.assertTrue(game.going)

    def test_the_key_shows_him_the_way_to_another_ledge(self):
        game = started()
        place(game, 300, 0)
        for one in game.ours:
            one.far, one.breath, one.fast = sys.modules["five"].ROUND + 200, 0, 0
        wait(game, 0.1)
        self.assertIn("up", game.key.text)
        place(game, 300, 1)
        wait(game, 0.1)
        self.assertEqual(game.key.text, "")

    def test_the_team_with_the_lower_number_is_first(self):
        game = started()
        for one in game.ours:
            one.far += 600
        game.rank()
        self.assertTrue(game.sums[0].text.startswith("1st Ours"), game.sums[0].text)
        self.assertTrue(game.sums[1].text.startswith("2nd Theirs"), game.sums[1].text)

    def test_theirs_are_slower_after_a_lost_round(self):
        went = []
        for lost in (0, 2):
            game = started()
            game.lost_rounds = lost
            before = sum(one.far for one in game.rivals)
            wait(game, 2)
            went.append(sum(one.far for one in game.rivals) - before)
        self.assertLess(went[1], went[0] - 50)

    def test_more_in_a_row_last_longer(self):
        game = started()
        wait(game, 0.2)
        a, b = game.ours[1], game.ours[2]
        game.leap = None
        a.breath = b.breath = 0
        game.slap(a)
        game.slap(b)
        self.assertGreater(b.fast, a.fast)
        c = game.ours[3]
        c.breath, c.fast = 0.9, 0
        game.slap(c)
        self.assertEqual(c.fast, 0)                    # she wasn't tired, so that was only a clap

    def test_without_him_they_get_slow_and_lose(self):
        game = started()
        wait(game, 12, 2)
        self.assertGreater(len([one for one in game.ours if one.breath == 0]), 3)
        self.assertEqual(game.stars, 0)


class TheCow(unittest.TestCase):
    def cow(self):
        game = begin()
        game.heat, game.going = 1, True
        five = sys.modules["five"]
        game.bell = five.Actor("five_bell", 0, 0)
        game.cow = five.Actor("five_cow", 300, five.FEET[1] + 3, ledge=1, leap=None, walked=0, goes=0, stays=3, to=None, rings=False, full=0, held=[])
        return game, five

    def test_theirs_dont_get_past_her_and_ours_jump(self):
        game, five = self.cow()
        hers, mine = game.rivals[0], game.ours[0]
        hers.far = mine.far = five.ROUND + 30 + 200
        mine.breath = mine.fast = 0
        wait(game, 2)
        self.assertLess(hers.x, 260)
        self.assertGreater(mine.x, 340)                # ours don't even need a high five for it

    def test_the_key_is_bright_in_front_of_theirs(self):
        game, five = self.cow()
        game.cow.stays, game.rung = 0, 1
        place(game, 450, 1)
        for i, one in enumerate(game.rivals):
            one.far = five.ROUND + 30 + 380 - 40 * i
            one.put()
        game.keys()
        self.assertTrue(game.key.text and game.key.now)
        place(game, 450, 2)
        game.keys()
        self.assertFalse(game.key.now)

    def test_she_eats_before_she_comes_again(self):
        game, five = self.cow()
        game.cow.stays = 0.1
        wait(game, 0.3)
        game.ring()
        self.assertIsNone(game.cow.to)                 # so nobody wins by ringing all the time
        wait(game, five.EATS)
        game.ring()
        self.assertIsNotNone(game.cow.to)

    def test_he_sees_enough_right_behind_thor(self):
        game = InTheDark().dark()[0]
        for lamp in game.lamps:
            game.switch(lamp, False)
        place(game, game.boy.x + 60, game.boy.ledge)
        self.assertTrue(game.sees(game.boy))
        place(game, game.boy.x - 60, game.boy.ledge)
        self.assertFalse(game.sees(game.boy))

    def test_she_comes_to_where_it_rings(self):
        game, five = self.cow()
        game.cow.stays = 0
        place(game, 500, 2)
        game.press("space")
        wait(game, 3)
        self.assertEqual(game.cow.ledge, 2)
        self.assertLess(abs(game.cow.x - 500), 20)


class InTheDark(unittest.TestCase):
    def dark(self):
        game = begin()
        game.wins = 0
        game.heat, game.going = 2, False
        game.ours, game.rivals, game.things, game.flies = [], [], [], []
        game.run(game.last_race())
        wait(game, 6)
        self.assertTrue(game.going)
        return game, sys.modules["five"]

    def test_he_can_trip_while_it_gets_dark(self):
        """The things of the second race still lie there while the light changes, and nobody has a lantern yet."""
        game, tripped = begin(), 0
        game.heat = 1
        for it in game.things:
            it.remove()
        game.furnish()
        game.run(game.turns(2))
        wait(game, 0.05)
        self.assertEqual((game.heat, game.boy), (2, None))
        self.assertTrue(game.things)
        for it in list(game.things):
            place(game, it.x, it.ledge)
            game.fell, game.vx = 0, 200
            game.stumbles()
            tripped += game.fell > 0
        self.assertEqual(tripped, len(game.things))
        wait(game, 2)
        self.assertEqual(game.things, [])

    def test_who_hits_everything_runs_out_of_air(self):
        game = started()
        for i in range(8):
            game.press("space" if i % 2 else "up")
        self.assertGreater(game.fell, 1)
        self.assertIn("air", game.row.text)
        ledge = game.ledge
        game.press("up")
        self.assertEqual(game.ledge, ledge)
        game = started()
        for i in range(5):
            game.press("space")
        self.assertEqual(game.fell, 0)

    def test_the_names_hang_beside_the_arrow(self):
        game, five = self.dark()
        lamp = game.lamps[1]
        game.aims = lamp
        for x in range(60, 620, 7):
            self.assertGreaterEqual(abs(game.beside(x, lamp.ledge) - lamp.x), 46)
        self.assertEqual(game.beside(lamp.x, lamp.ledge + 1), lamp.x)

    def test_he_only_runs_when_the_next_lantern_is_on(self):
        game, five = self.dark()
        for lamp in game.lamps:
            game.switch(lamp, False)
        boy = game.boy
        boy.far, boy.breath, boy.fast = 100, 1, 0
        wait(game, 0.5)
        slow = boy.far - 100
        game.switch(next(lamp for lamp in game.lamps if lamp.far > boy.far + 40), True)
        boy.far, boy.breath = 100, 1
        wait(game, 0.5)
        self.assertGreater(boy.far - 100, slow * 2)

    def test_the_wind_puts_them_out_and_thor_lights_them(self):
        game, five = self.dark()
        for lamp in game.lamps:
            game.switch(lamp, True)
        game.lost_rounds = 2
        game.run(game.blow())
        wait(game, 1)
        self.assertEqual(len([lamp for lamp in game.lamps if lamp.burns]), 7)        # he has lost twice, so every other one stays on
        game.wins = 1
        game.run(game.blow())
        wait(game, 1)
        self.assertFalse(any(lamp.burns for lamp in game.lamps))
        place(game, 20, 1)
        wait(game, 0.5, held=("right",))
        self.assertTrue([lamp for lamp in game.lamps if lamp.ledge == 1][0].burns)


class Rounds(unittest.TestCase):
    def test_who_does_nothing_gets_nothing_and_who_plays_wins_something(self):
        how = runpy.run_path("tests/plays/cross-country.py")["plays"]
        for who, least, most in (("nothing", 0, 0), ("good", 2, 3)):
            pump.load("cross-country")
            random.seed(1007)
            game = sys.modules["five"].Five(3)
            player = people.PEOPLE[who](1, how) if who in people.PEOPLE else lazy.PLAYERS[who](1)
            lazy.play(game, player, 300)
            self.assertTrue(least <= game.stars <= most, (who, game.stars))
            self.assertLess(game.time, 160)


if __name__ == "__main__":
    unittest.main()
