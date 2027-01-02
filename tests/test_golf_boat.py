"""Golf, year 3: rocking makes the ball go farther, the green is a turtle, and what comes down in the dark is counted at the end."""
import os
import random
import unittest

import minigame
from tests import pump


def begin(alone=True, lost=0):
    """The two boats. alone is a night where nothing happens by itself."""
    random.seed(5)
    pump.load("golf", next(r for r in pump.ROOTS if os.path.isdir(os.path.join(r, "golf"))))
    game = __import__("island").match(3)
    game._easier(lost)
    if alone:
        game.play = lambda: iter((999,))
    pump.begin(game)
    return game


def wait(game, seconds, *keys):
    """Lets some time go by with these keys held down."""
    for step in range(round(seconds * 60)):
        minigame._step(game, {"h": keys, "m": (0, 0), "p": None, "e": [], "n": 1})


def falls(game, off, ours=True):
    """Lets a ball come down that far beside the flag and says how many points that was worth."""
    before = game.score if ours else game.theirs
    game.sends("b3_mint" if ours else "b3_gold", ours, game.green, 120, game.green + off, 120, 40)
    ball = game.flying.pop()
    ball.x = ball.x0 + ball.vx * ball.takes
    game.lands(ball)
    return (game.score if ours else game.theirs) - before


def rocks(game, seconds):
    """Always leans to the side the boat is going to, and stops before it's too much."""
    most = 0
    for step in range(round(seconds * 60)):
        key = () if abs(game.boat.tilt) > 30 else ("right",) if game.tips < 0 else ("left",)
        minigame._step(game, {"h": key, "m": (0, 0), "p": None, "e": [], "n": 1})
        most = max(most, game.reach())
    return most


class TheBoat(unittest.TestCase):
    def test_leaning_with_the_boat_makes_the_ball_go_a_lot_farther(self):
        game = begin()
        game.part, game.trim = "rock", 0
        wait(game, 3)
        still = max(game.reach() for i in range(120) if not wait(game, 1 / 60))
        self.assertGreater(rocks(game, 9), still + 60)
        self.assertEqual(game.dunks, 0)

    def test_too_much_and_he_falls_in_and_comes_back(self):
        game = begin()
        game.part, game.boat.tilt = "rock", 50
        wait(game, 0.1)
        self.assertEqual((game.dunks, game.thor.alpha), (1, 0))
        hits = game.hits
        game.press("space")
        self.assertEqual(game.hits, hits)
        wait(game, 4)
        self.assertEqual(game.thor.alpha, 1)
        game.press("space")
        self.assertEqual(game.hits, hits + 1)

    def test_nobody_falls_in_right_before_the_big_wave_or_at_the_end(self):
        for part, secs in (("dark", 89), ("count", 104), ("calm", 5)):
            game = begin()
            game.begun, game.part, game.secs, game.boat.tilt = 11, part, secs, 60
            wait(game, 0.5)
            self.assertEqual((game.dunks, game.thor.alpha), (0, 1), part)

    def test_swinging_at_nothing_takes_a_moment(self):
        game = begin()
        wait(game, 1)
        game.press("space")
        wait(game, 0.7)
        game.press("space")
        self.assertEqual(game.hits, 1)
        self.assertGreater(game.ball_in, 0.5)

    def test_the_bright_key_is_the_one_that_rocks_the_boat(self):
        game = begin()
        game.part, game.trim, game.back_to = "rock", -1, 152
        for step in range(60 * 9):
            key = game.side if game.swings() < game.needs() + 3 else None
            minigame._step(game, {"h": (key,) if key else (), "m": (0, 0), "p": None, "e": [], "n": 1})
        self.assertGreater(game.swings(), game.needs() - 2)
        self.assertEqual(game.dunks, 0)
        self.assertEqual([plate.text for plate in game.keys], ["[left] Lean", "[right] Lean"])

    def test_her_boat_never_stands_at_the_edge_in_the_calm_part(self):
        game = begin()
        wait(game, 2)
        self.assertGreater(game.girl.x, 660)


class TheGreen(unittest.TestCase):
    def test_what_a_ball_is_worth(self):
        game = begin()
        self.assertEqual([falls(game, off) for off in (0, 10, 30)], [5, 3, 3])
        game.near = 1
        self.assertEqual([falls(game, off) for off in (-3, 10, 30)], [5, 4, 3])

    def test_the_water_costs_both_of_them_a_point_but_never_more_than_they_have(self):
        game = begin()
        game.new_to_it = False
        self.assertEqual((falls(game, 70), falls(game, -60, ours=False)), (0, 0))
        game.score = game.theirs = 9
        self.assertEqual((falls(game, 70), falls(game, -60, ours=False)), (-1, -1))

    def test_the_first_star_comes_as_soon_as_there_are_70_points(self):
        game = begin()
        game.score = 66
        falls(game, 30)
        self.assertEqual((game.score, game._done), (69, []))
        falls(game, 30)
        self.assertEqual((game.score, game._done), (72, [1]))

    def test_the_first_part_costs_nothing(self):
        game = begin()
        game.score = 9
        self.assertEqual(falls(game, 70), 0)

    def test_after_lost_rounds_it_is_slower_and_the_first_star_costs_less(self):
        first, third = begin(), begin(lost=2)
        self.assertGreater(third.turn, first.turn)
        self.assertEqual((first.goals[0], third.goals[0]), ("Get 70 points", "Get 50 points"))
        third.score = 48
        falls(third, 20)
        self.assertEqual(third._done, [1])

    def test_when_the_ring_is_lit_the_ball_lands_on_the_green_also_when_she_swims(self):
        game, lit = begin(), 0
        game.awake, game.back_to, game.begun = True, 120, -33
        wait(game, 6)
        for n in range(200):
            wait(game, 1 / 60)
            if game.lit and game.ball_in <= 0:
                lit, before = lit + 1, game.on_green
                game.press("space")
                wait(game, 1.6)
                self.assertEqual(game.on_green, before + 1)
        self.assertGreater(lit, 2)

    def test_a_moment_too_late_still_counts(self):
        game = begin()
        game.hit_at, game.ball_in, game.lit, game.lit_at, game.lit_reach = 0, 0, False, game.secs - 0.1, 128
        game.boat.tilt = -20
        game.press("space")
        wait(game, 1.6)
        self.assertEqual(game.on_green, 1)

    def test_the_turtle_eats_one_and_spits_it_onto_the_green(self):
        game = begin()
        game.part, game.awake = "turtle", True
        wait(game, 3)
        game.open_for = 2
        game.sends("b3_mint", True, game.green, 120, game.green + __import__("boat").MOUTH, 120, 40)
        ball = game.flying.pop()
        self.assertTrue(game.mouth(ball.x0 + ball.vx * ball.takes))
        ball.x = ball.x0 + ball.vx * ball.takes
        game.lands(ball)
        self.assertEqual((game.gulps, game.score), (1, 0))
        wait(game, 3)
        self.assertGreaterEqual(game.score, 3)


class TheBigWave(unittest.TestCase):
    def test_ten_balls_and_then_the_bucket_is_empty(self):
        game = begin()
        game.part, game.left_in, game.wave_at = "wave", 10, 0
        for n in range(14):
            game.ball_in = 0
            game.press("space")
            wait(game, 0.4)
        self.assertEqual((game.hits, game.left_in), (10, 0))

    def test_the_end_counts_what_came_down_on_the_wave(self):
        game = begin()
        game.score, game.theirs, game.part = 68, 60, "wave"
        falls(game, 20), falls(game, 5), falls(game, 90), falls(game, 20, ours=False)
        self.assertEqual((game.score, game.theirs, len(game.later)), (68, 60, 3))
        game.run(game.counts())
        wait(game, 6)
        self.assertEqual((game.score - 68 >= 6, game.theirs, game.stars), (True, 63, 2))


class TheWholeNight(unittest.TestCase):
    def test_nobody_presses_anything_and_it_still_ends_without_a_star(self):
        game = begin(alone=False)
        wait(game, 125)
        self.assertTrue(game.over)
        self.assertEqual((game.hits, game.score, game.stars, game.dunks), (0, 0, 0, 0))

    def test_the_top_line_fits(self):
        game, said = begin(alone=False), []
        call = game.call
        game.call = lambda text="", more="", **rest: (said.append(text), call(text, more, **rest))
        wait(game, 118)
        self.assertGreaterEqual(len(said), 6)
        self.assertLess(max(len(one) for one in said), 36)

    def test_nothing_of_mine_has_a_name_the_game_uses_for_something_else(self):
        game = begin()
        mine = {name for name in vars(type(game)) if not name.startswith("__")}
        theirs = {name for name in dir(minigame.Game) if not name.startswith("_")}
        allowed = {"start", "play", "update", "demo", "arrows_by", "press", "click", "title", "how", "controls", "scene", "instruments", "goals", "first_star", "moves", "sign", "bounds", "sides", "sounds_like"}
        self.assertEqual(mine & theirs - allowed, set())


if __name__ == "__main__":
    unittest.main()
