"""The later years of the AAPI Club: the canoe at night, and the big boat in the snow."""
import random
import sys
import unittest

from tests import pump


class Nights(unittest.TestCase):
    def begin(self, seed=1):
        pump.load("aapi-club")
        random.seed(seed)
        self.game = sys.modules["waves"].Waves(3)
        pump.begin(self.game)
        return self.game

    def go(self, seconds, down=lambda game: False, every=1):
        game, until = self.game, self.game.time + seconds
        while game.time < until and not game.over:
            held = ["space"] if down(game) else []
            pump.minigame._step(game, {"h": held, "m": (0, 0), "p": None, "e": [], "n": every})

    def test_nothing_goes_wrong_before_he_presses(self):
        game = self.begin()
        self.go(5)
        self.assertEqual((game.x, game.flying, game.part), (game.first_x, False, "sea"))
        self.assertEqual(game.paws(), 10)

    def test_leaning_down_a_wave_and_letting_go_makes_them_fly(self):
        game = self.begin()
        self.go(12, lambda g: g.slope(g.x) > 0.05 and not g.flying)
        self.assertGreater(game.flights, 3)

    def test_somebody_who_does_nothing_gets_there_without_a_paw(self):
        game = self.begin()
        self.go(170, every=2)
        self.assertTrue(game.over)
        self.assertEqual((game.part, game.paws(), game.stars), ("beach", 0, 0))

    def test_the_view_never_loses_the_canoe(self):
        game = self.begin(4)
        until = 0
        while not game.over and game.time < 170:
            self.go(0.05, lambda g: g.part != "calm" and g.slope(g.x + 0.2 * g.fast) > 0.05)
            if game.part != "beach":
                on = game.x - game.camera
                self.assertTrue(90 < on < 500, (game.part, game.time, on))
                self.assertTrue(90 < game.y + game.lift < 290, (game.part, game.time, game.y + game.lift))
                until = game.time
        self.assertGreater(until, 60)

    def test_the_star_waits_while_nobody_plays_and_then_it_goes_down(self):
        game = self.begin()
        self.go(3)
        self.assertEqual(game.high, 109)
        game.begins()
        self.go(12)
        self.assertAlmostEqual(game.high, 109 - 12 * 0.72, delta=1)

    def test_the_star_waits_for_the_first_two_waves_he_tries(self):
        game = self.begin()
        self.go(1, lambda g: True)
        self.assertEqual(game.high, 109)
        self.go(14)
        self.assertLess(game.high, 109)

    def test_the_key_says_hold_and_then_let_go(self):
        game = self.begin()
        self.go(0.1)
        self.assertTrue(game.tip.text.endswith("Hold"))
        seen = set()
        while game.time < 20:
            self.go(0.05, lambda g: g.tip.text.endswith("Hold") and g.tip.now)
            seen.add(game.tip.text.split("] ")[-1])
        self.assertIn("Let go", seen)
        self.assertGreater(game.flights, 3)

    def test_holding_all_the_way_up_says_it_was_too_late(self):
        game, said = self.begin(), set()
        while game.time < 6:
            self.go(0.1, lambda g: True)
            said.add(game.word.text)
        self.assertIn("Too late", said)

    def test_a_lost_round_makes_the_waves_slower(self):
        game = self.begin()
        first = game.pace
        game._easier(2)
        pump.begin(game)
        self.assertLess(game.pace, first)

    def test_the_key_says_it_as_early_after_a_lost_round(self):
        said = []
        for lost in (0, 2):
            game = self.begin()
            game._easier(lost)
            pump.begin(game)
            game.begins()
            # right over the bottom of a wave, and the next one comes closer
            game.fast = 300
            far = 0
            while far < 400:
                game.x = game.first_x + 200 + far
                game.which_key()
                if game.slope(game.x) < 0 and game.tip.text.endswith("Hold") and game.tip.now:
                    break
                far += 1
            said.append(next(d for d in range(400) if game.slope(game.x + d) > 0.06) / (300 * game.pace))
        self.assertAlmostEqual(said[0], said[1], delta=0.03)
        self.assertAlmostEqual(said[0], 0.5, delta=0.05)

    def test_only_rocking_the_canoe_costs_time_and_says_so(self):
        game, said = self.begin(), set()
        pressed = [0]

        def taps(g):
            pressed[0] += 1
            return pressed[0] % 8 < 4
        while game.time < 12:
            self.go(0.05, taps)
            said.add(game.word.text)
        self.assertIn("One long hold", said)
        self.assertLess(game.high, 109 - 9 * 0.72)

    def test_everybody_gets_thrown_up_to_the_fishhook(self):
        for in_time in (True, False):
            game = self.begin()
            game.begins()
            game.calm = game.x - 900
            game.part = "calm"
            for i in range(6):
                game.stroke_at = -9
                game.paddles_in()
            game.run(game.the_whale())
            seen = set()
            while game.part != "hook" and game.time < 60:
                self.go(0.1, lambda g: g.part == "slide" and (g.tail_up < 0.4 if in_time else True))
                seen.add(game.part)
            self.assertEqual(game.part, "hook")
            self.assertEqual(game.thrown, 1 if in_time else 0.55)


class Drums(unittest.TestCase):
    def begin(self, seed=1):
        pump.load("aapi-club")
        random.seed(seed)
        self.game = sys.modules["drummer"].Drummer(4)
        pump.begin(self.game)
        return self.game

    def go(self, until, does=lambda game: 0, drums=lambda game: False):
        """Plays until so many seconds are over. does says if he's down (-1) or if the paddles are up (1)."""
        game = self.game
        while game.time < until and not game.over:
            way = does(game)
            hits = [["press", "space"]] if not way and drums(game) else []
            pump.minigame._step(game, {"h": {-1: ["down"], 1: ["up"]}.get(way, []), "m": (0, -way), "p": None, "e": hits, "n": 2})

    @staticmethod
    def in_time(game, room=100):
        if game.asks in (-1, 1):
            return game.asks
        thor = game.way + sys.modules["drummer"].DRUM
        return next((g.need for g in game.gates if abs(g.x - thor) < room), 0)

    @staticmethod
    def on_the_beat(game):
        return game.time - game.last > game.ready

    def first_bridge(self, room):
        """How many rows get under the first bridge when he's down this far before and behind it."""
        game = self.begin()
        while not game.gates:
            self.go(game.time + 0.1, self.in_time, self.on_the_beat)
        bridge = game.gates[0]
        while bridge.row >= 0:
            self.go(game.time + 0.1, lambda g: self.in_time(g, room), self.on_the_beat)
        return bridge.through

    def test_ducking_in_time_brings_all_twenty_through(self):
        self.assertEqual(self.first_bridge(100), 10)

    def test_a_short_duck_is_only_enough_for_the_rows_in_the_front(self):
        self.assertIn(self.first_bridge(48), range(3, 9))

    def test_the_boat_waits_at_the_first_bridge_until_he_ducks(self):
        game = self.begin()
        while not game.gates:
            self.go(game.time + 0.1, self.in_time, self.on_the_beat)
        bridge, thor = game.gates[0], sys.modules["drummer"].DRUM
        self.go(game.time + 5, lambda g: 0, self.on_the_beat)
        self.assertLess(game.way + thor, bridge.x - game.far())
        self.assertIn("Duck", game.tip.text)
        while bridge.row >= 0:
            self.go(game.time + 0.1, lambda g: -1 if g.way + thor < bridge.x + g.far() + 5 else 0, self.on_the_beat)
        self.assertEqual(bridge.through, 10)
        self.assertTrue(game.knows[-1])

    def test_a_word_says_if_he_was_too_late_or_up_too_early(self):
        for track, word in (([(-999, 0), (990, -1), (1200, 0)], "Too late"), ([(-999, 0), (800, -1), (1010, 0)], "Up too early"), ([(-999, 0)], "Nobody ducked")):
            game, said = self.begin(), []
            game.float = lambda text, *more: said.append(text)
            game.track = track
            game.tells(sys.modules["drummer"].Gate(1000, -1, []))
            self.assertEqual(said, [word])

    def test_after_a_lost_round_the_rows_in_the_back_are_closer_to_what_he_does(self):
        drummer, far = None, []
        for lost in (0, 1, 2):
            pump.load("aapi-club")
            drummer = sys.modules["drummer"].Drummer(4)
            drummer._easier(lost)
            pump.begin(drummer)
            far.append(drummer.far())
        self.assertEqual(far, sorted(far, reverse=True))
        self.assertLess(far[2], far[0] - 15)

    def test_nobody_ducks_when_he_does_not(self):
        game = self.begin()
        self.go(35, lambda g: g.asks if g.asks in (-1, 1) else 0, self.on_the_beat)
        self.assertGreater(game.made, 3)
        self.assertEqual(game.score, 0)

    def test_whoever_drums_too_fast_is_slower(self):
        ways = []
        for wait in (0.72, 0.25):
            game = self.begin()
            self.go(20, self.in_time, lambda g: g.time - g.last > wait)
            ways.append(game.way)
        self.assertGreater(ways[0], ways[1] * 1.3)

    def test_no_snow_falls_on_a_scarf_or_a_hood(self):
        boat = self.begin().boat
        for n in range(10):
            boat.snow_on(n)
        self.assertGreater(len([one for one in boat.all if one.cap]), 8)
        self.assertEqual([one for one in boat.all if one.dry and one.cap], [])

    def test_the_head_of_the_red_boat_never_gets_close_to_ours(self):
        game = self.begin()
        while not game.rival:
            self.go(game.time + 0.5, self.in_time, self.on_the_beat)
        apart = []
        while game.rival:
            apart.append(game.boat.x - game.rival.x)
            self.go(game.time + 0.1, self.in_time, self.on_the_beat)
        self.assertGreater(min(apart), 120)

    def test_every_new_move_brings_more_people_and_at_the_end_all_of_them_have_their_light_up(self):
        game, lit = self.begin(), []
        while not game.over and game.time < 170:
            what = "space" if game.last_hit else ("left", "right", "up", "down")[game.done % 4]
            ready = game.last_hit or game.moves_on and game.time - game.last > 0.6
            pump.minigame._step(game, {"h": [], "m": (0, 0), "p": None, "e": [["press", what]] if ready else [], "n": 2})
            if ready:
                lit.append(len([row for row in game.rows if row.look != "wait"]))
        self.assertEqual(game.with_us, 650)
        self.assertEqual(lit[:12], sorted(lit[:12]))
        self.assertGreater(lit[10], lit[2] + 8)
        self.assertEqual({row.look for row in game.rows}, {"gold"})

    def test_somebody_who_does_nothing_sees_the_lights_and_gets_no_star(self):
        game = self.begin()
        self.go(170)
        self.assertTrue(game.over)
        self.assertEqual((game.part, game.score, game.stars), ("bay", 0, 0))


if __name__ == "__main__":
    unittest.main()
