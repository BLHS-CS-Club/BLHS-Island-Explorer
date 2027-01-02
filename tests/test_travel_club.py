"""Travel Club: the heap in the suitcase holds together, friends bounce off the pillow, and the train ends with nine heads."""
import os
import random
import unittest

import minigame
from tests import pump


def begin(year):
    random.seed(1)
    pump.load("travel-club")
    game = __import__("island").trip(year)
    pump.begin(game)
    return game


def wait(game, seconds, **hands):
    """Lets some time go by, with the keys and the mouse the way hands says."""
    for step in range(round(seconds * 60)):
        if game.over:
            return
        minigame._step(game, dict({"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}, **hands))


def until(game, test, seconds=60, each=None):
    for step in range(round(seconds * 60)):
        if test():
            return True
        if each:
            each()
        minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1})
    return test()


WAYS = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}


class TravelClub(unittest.TestCase):
    def test_nothing_goes_wrong_before_somebody_does_something(self):
        for year in (1, 2):                            # the other two have tests of their own
            game = begin(year)
            wait(game, 50)
            self.assertFalse(game.over, year)
            self.assertIsNone(game.clock, year)
            self.assertEqual(0, game.score, year)

    # ---- the suitcase

    def in_the_suitcase(self):
        game = begin(1)
        self.assertTrue(until(game, lambda: game.passes and getattr(game, "doing", "") and game.cells[game.r][game.c] is None and len(game.stuff) > 20))
        return game

    def test_two_things_never_lie_in_the_same_spot(self):
        """He digs and kicks wherever he likes, and every cell still belongs to the thing that says it's there."""
        game = self.in_the_suitcase()
        for n in range(500):
            if game.over or len(game.held_now) > 2:
                break
            if n % 5 == 4:
                game.press("space")
            wait(game, 0.15, h=(random.choice(("left", "right", "up", "down")),))
            for thing in game.stuff:
                if thing.gone or thing.shot:
                    continue
                for a in range(thing.w):
                    for b in range(thing.h):
                        self.assertIs(thing, game.cells[thing.r + b][thing.c + a], thing.picture)

    def test_everybodys_passport_is_in_there_and_nobody_can_reach_it_from_the_start(self):
        game = self.in_the_suitcase()
        for p in game.passes:
            self.assertGreater(abs(p.c - game.c) + abs(p.r - game.r), 2)
        self.assertEqual(0, len(game.held_now))

    def test_the_first_one_is_close(self):
        for seed in range(12):
            random.seed(seed)
            pump.load("travel-club")
            game = pump.begin(__import__("island").trip(1))
            until(game, lambda: game.passes)
            self.assertLessEqual(min(abs(p.c - game.c) + abs(p.r - game.r) for p in game.passes), 6)

    def test_he_reaches_one_cell_to_every_side(self):
        game = self.in_the_suitcase()
        p = game.passes[0]
        game.c, game.r = p.c, p.r - 1
        game.picks_up()
        self.assertNotIn(p, game.passes)
        self.assertEqual([p.whose], game.held_now)

    def test_the_line_on_top_says_what_to_do_again(self):
        """It falls over, and two seconds later there's the job and the count again."""
        game = self.in_the_suitcase()
        lines = []
        call = game.call
        game.call = lambda text=None, *more, **others: (lines.append(text), call(text, *more, **others))
        self.assertTrue(until(game, lambda: "It's falling over! Keep digging!" in lines, 20))
        wait(game, 2.3)
        self.assertEqual("Get everybody's passport out!", lines[-1])

    def test_the_key_over_him_leads_to_the_first_passport(self):
        """Somebody who only does what the key says gets the first one."""
        for seed in range(8):
            random.seed(seed)
            pump.load("travel-club")
            game = pump.begin(__import__("island").trip(1))
            until(game, lambda: game.passes and game.tip.text)
            for _ in range(60):
                if game.held_now:
                    break
                key = game.tip.text[1:].split("]")[0]
                if key == "space":
                    game.press("space")
                    wait(game, 0.3)
                else:
                    wait(game, 0.2, m=WAYS.get(key, (0, 0)))
            self.assertEqual(1, len(game.held_now), seed)

    def test_in_the_sky_the_arrows_hang_there_until_he_flies(self):
        game = self.in_the_sky()
        self.assertIn("Fly", game.tip.text)
        self.assertEqual("0 of 8 back", game.told[1])
        for key in ("left", "right", "left", "right"):
            wait(game, 0.3, m=WAYS[key])
        self.assertEqual("", game.tip.text)

    def test_nobody_thinks_he_is_done_before_the_passports_fly_away(self):
        game = self.in_the_suitcase()
        for dug, more in ((4, False), (5, True), (7, True), (8, False)):
            game.held_now = list(range(dug))
            self.assertEqual(more, "fly away" in game.so_far(), dug)
        self.assertTrue(all("at the end" in goal for goal in game.goals))

    def test_after_two_lost_rounds_four_are_enough(self):
        game = begin(1)
        self.assertEqual(5, game.need)
        game = __import__("island").trip(1)
        game._easier(2)
        pump.begin(game)
        self.assertEqual(4, game.need)
        self.assertIn("4", game.goals[0])

    def test_the_alarm_clock_is_quiet_when_somebody_kicks_it_out(self):
        game = self.in_the_suitcase()
        game.run(game.wakes_up())
        wait(game, 0.5)
        clock = game.ringer
        self.assertEqual("hard_clock", clock.picture)
        game.run(game.out_it_goes(clock, (1, 0)))
        wait(game, 3)
        self.assertTrue(clock.gone)
        self.assertIsNone(game.ringer)
        self.assertFalse([thing for row in game.cells for thing in row if thing is clock])

    def test_next_to_the_alarm_clock_space_always_hits_it(self):
        """He looks the other way, and it still flies out."""
        game = self.in_the_suitcase()
        game.run(game.wakes_up())
        wait(game, 0.5)
        clock = game.ringer
        game.c, game.r = game.c2, game.r2 = (clock.c - 1 if clock.c else 1), clock.r
        game.faces, game.busy = (0, -1), 0
        wait(game, 0.05)
        self.assertIn("Kick", game.tip.text)
        game.press("space")
        wait(game, 3)
        self.assertTrue(clock.gone)

    def test_the_alarm_clock_gives_up_when_nobody_comes(self):
        game = self.in_the_suitcase()
        game.run(game.wakes_up())
        wait(game, 0.5)
        clock = game.ringer
        wait(game, 13.5)
        self.assertIsNone(game.ringer)
        self.assertFalse(clock.lit)

    def in_the_sky(self, many=8):
        game = self.in_the_suitcase()
        game.held_now = list(range(many))
        game.passes, game.missed, game.look_for, game.nothing_weighs = [], [], lambda *a, **b: iter(()), lambda: iter(())
        self.assertTrue(until(game, lambda: game.place == "sky" and game.told, 30))
        return game

    def test_in_the_sky_there_is_always_something_to_do(self):
        game = self.in_the_sky()
        waits = 0
        while game.place == "sky":
            waits = 0 if [p for p in game.passes if -45 < p.x < 685 and p.y < 330] or game.hails else waits + 0.25
            self.assertLess(waits, 3)
            wait(game, 0.25)
        self.assertLess(len(game.held_now), 4)         # he did nothing, so that isn't worth a star
        self.assertEqual(8, len(game.missed) + len(game.held_now))

    def test_a_wet_passport_slips_away_once(self):
        game = self.in_the_sky()
        self.assertTrue(until(game, lambda: [p for p in game.passes if p.arc], 40))
        p = [p for p in game.passes if p.arc][0]
        had = len(game.held_now)
        game.caught(p)
        self.assertIn(p, game.passes)
        self.assertEqual(had, len(game.held_now))
        game.caught(p)
        self.assertNotIn(p, game.passes)
        self.assertEqual(had + 1, len(game.held_now))

    def test_the_hail_takes_one_and_never_two(self):
        game = self.in_the_sky()
        game.held_now = [0, 1, 2]
        game.drops_one()
        game.drops_one()
        self.assertEqual(2, len(game.held_now))
        self.assertEqual(1, len([p for p in game.passes if p.off]))

    def test_everything_from_the_sky_is_gone_at_the_lake(self):
        game = self.in_the_sky(3)
        self.assertTrue(until(game, lambda: game.place == "lake", 55))
        for name in ("lid", "wall", "heaven"):
            self.assertTrue(getattr(game, name).gone, name)
        self.assertEqual(8, len(game.crew))

    # ---- the night train

    def on_the_water(self, near, falls=0):
        """He hangs behind the train, this far from the left edge, and the ramp comes."""
        game = begin(4)
        self.assertTrue(until(game, lambda: game.steers, 150))
        game.falls = falls
        while not game.on_ramp and not game.over:
            game.near, game.back, game.heaves = near - game.pan, 0, 0
            for it in game.floating:
                it.done = True
            wait(game, 1 / 60)
        return game

    def test_whoever_is_close_lands_on_the_train(self):
        for near, where in ((392, "car"), (300, "car"), (220, "rail"), (120, "sea")):
            game = self.on_the_water(near)
            self.assertTrue(until(game, lambda: hasattr(game, "lands"), 5))
            self.assertEqual(where, game.lands, near)

    def test_nothing_is_in_front_of_him_when_he_flies(self):
        game = self.on_the_water(392)
        said = []
        game.call = lambda text=None, *more, **others: said.append(text)
        highest = [999]
        until(game, lambda: game.on_board, 9, lambda: highest.append(274 - game.air - 67 if game.speed else 999))
        self.assertEqual([None], said)
        self.assertGreater(min(highest), 4)            # his ears are still in the picture

    def test_nobody_ever_counts_more_than_ten(self):
        game = begin(4)
        numbers = []
        call = game.call
        game.call = lambda text=None, sub=None, *more, **others: (numbers.extend(int(n) for n in (sub or "").replace("(", " ").split() if n.isdigit() and "feet" not in sub), call(text, sub, *more, **others))
        until(game, lambda: game.over, 200)
        self.assertLessEqual(max(numbers), 10)
        self.assertEqual(0, game._reached())

    def test_whoever_pulls_and_pulls_gets_a_knot(self):
        game = begin(4)
        self.assertTrue(until(game, lambda: game.fishing, 5))
        game.press("space")
        wait(game, 0.7)
        for n in range(8):
            game.press("space")
            wait(game, 0.2)
        self.assertGreater(game.locked, game.time)

    # ---- the group picture

    def in_the_air(self, *where):
        """Everybody else is out of the way, and these ones come down from x next to him and how high."""
        game = begin(2)
        self.assertTrue(until(game, lambda: game.stage == "jump"))
        wait(game, 4)
        del game.rows[len(where):]
        for row, (x, h) in zip(game.rows, where):
            row.up, row.bounced, row.x, row.h, row.vh, row.vx, row.sits = True, True, game.thor.x + x, h, -160.0, 0.0, 0
        return game

    def test_a_friend_who_lands_on_the_pillow_goes_up_again(self):
        game = self.in_the_air((6, 80))
        row = game.rows[0]
        self.assertTrue(until(game, lambda: row.vh > 0, 1))
        self.assertGreater(row.h, 50)

    def test_whoever_he_misses_sits_there_for_a_moment_and_gets_up(self):
        game = self.in_the_air((150, 60))
        self.assertTrue(until(game, lambda: not game.rows[0].up, 2))
        self.assertGreater(game.rows[0].sits, 0)
        wait(game, 1.5)
        self.assertEqual(0, game.rows[0].sits)

    def test_two_who_meet_up_there_hold_hands(self):
        game = self.in_the_air((-20, 150), (20, 150))
        self.assertTrue(until(game, lambda: len(game.rows) == 1, 1))
        self.assertEqual(2, len(game.rows[0].who))

    def test_nobody_gets_tossed_all_day_from_the_same_spot(self):
        game = self.in_the_air((20, 0))
        row = game.rows[0]
        row.up, row.h, row.vh, game.stood = False, 0, 0.0, 2
        game.press("space")
        wait(game, 0.5)
        self.assertFalse(row.up)
        wait(game, 2)
        game.stood = 0
        game.press("space")
        self.assertTrue(until(game, lambda: row.up, 1))

    def test_the_sloth_waits_until_he_has_caught_one(self):
        game = begin(2)
        self.assertTrue(until(game, lambda: game.stage == "jump"))
        wait(game, 6)
        self.assertTrue(game.learning)
        self.assertEqual([], [r for r in game.rows if r.up])
        game.thor.x = game.rows[0].x
        game.press("space")
        self.assertTrue(until(game, lambda: game.rows[0].up, 1))
        def under():
            game.thor.x = next((r.x for r in game.rows if r.up), game.thor.x)
        self.assertTrue(until(game, lambda: not game.learning, 6, under))
        self.assertEqual(1, game.good)

    def test_the_toss_key_hangs_over_somebody_he_can_really_toss(self):
        game = self.in_the_air((56, 0))
        row = game.rows[0]
        row.up, row.h, row.vh = False, 0, 0.0
        wait(game, 0.1)
        self.assertIn("Toss", game.tip.text)
        self.assertIs(row.who[0], game.tip.who)
        game.press("space")
        self.assertTrue(until(game, lambda: row.up, 1))

    def test_after_a_lost_round_they_stay_up_longer(self):
        times = []
        for lost in (0, 2):
            game = begin(2)
            game.lost_rounds = lost
            game.start()
            game.friends[0].i = 0
            row = __import__("jump").Row(game.friends[0], 400)
            game.throws(row, game.here.high)
            times.append(game.comes_down(row)[0])
        self.assertGreater(times[1], times[0] + 0.1)

    def test_in_the_last_picture_everybody_waits_for_his_space(self):
        game = begin(2)
        game.place, game.here = 4, __import__("jump").PLACES[4]
        before = game.score
        job = game.one_more()
        game.run(job)
        self.assertTrue(until(game, lambda: game.stage == "together" and "Jump" in game.tip.text and game.tip.now, 5))
        wait(game, 1.0)
        game.press("space")
        wait(game, 0.3)
        self.assertEqual(before + 10, game.score)


if __name__ == "__main__":
    unittest.main()
