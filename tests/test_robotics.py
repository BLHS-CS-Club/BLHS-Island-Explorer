"""The robotics match: whether every year of it can be won, and what each year adds."""
import random
import unittest

from tests import pump
from tests.pump import press, tap


class Driver:
    """Drives like a person: looks, picks one of eight ways, and looks again a moment later.

    look is how long that takes, mash how often it presses Space on the tower, and full how many
    ducks it picks up before it goes home. With clicks=True it only uses the mouse.
    """

    def __init__(self, look=0.3, mash=5, full=4, clicks=False):
        self.look = look
        self.mash = mash
        self.full = full
        self.clicks = clicks
        self.next = 0
        self.cones = [(290, 176), (320, 210), (290, 240)]

    def __call__(self, game):
        me = game.robot
        if game.time < self.next:
            return None
        self.next = game.time + (1 / self.mash if game.climbing else self.look)
        if game.climbing:
            game.arrows = (0, 0)
            return [["click", 300, 200, []]] if self.clicks else [press("space")]
        row = [a for a in game._all if a.clicks and a in getattr(game, "row", ())]
        if row:
            return [tap(row[0])]
        if game.me is not me:
            game.arrows = (0, 0)
            return [["click"] + list(self.cones.pop(0)) + [[]]] if game.me and self.cones else None
        said = None
        if game.endgame:
            x, y = 190, 162
            thing = game.towers["blue"]
        elif len(me.carrying) >= self.full or me.busy:
            x, y = 180, max(me.y, 214)
            thing = game.nets["blue"]
            if game.home(me) and game.dark != "blue":
                said = [press("space")]
        else:
            duck = game.closest(me)
            x, y = (duck.x, duck.y) if duck else (320, 210)
            thing = None
        if self.clicks:
            if thing and game.going_home:
                return None
            return [tap(thing) if thing else ["click", x, y, []]]
        game.arrows = tuple(0 if abs(far) < 9 else 1 if far > 0 else -1 for far in (x - me.x, y - me.y))
        return said


class TheMatch(unittest.TestCase):
    def setUp(self):
        pump.load("robotics")
        import match
        self.match = match
        random.seed(3)

    def play(self, level, times=4, **how):
        games = [pump.play(self.match.Match(level), Driver(**how)) for _ in range(times)]
        self.assertTrue(all(55 < g.time < 130 for g in games), "it takes %s seconds" % [round(g.time) for g in games])
        return [g.stars for g in games], [(g.score, g.theirs, g.scored) for g in games]

    def test_somebody_slow_gets_a_star_every_year_but_not_all_three(self):
        got = []
        for level in (1, 2, 3, 4):
            for clicks in (False, True):
                with self.subTest(level=level, clicks=clicks):
                    stars, how = self.play(level, times=2, look=0.9, mash=2.5, full=2, clicks=clicks)
                    self.assertGreaterEqual(min(stars), 1, how)
                    got += stars
        self.assertLess(got.count(3), len(got) / 2, got)

    def test_somebody_who_can_drive_wins_most_matches(self):
        for level in (1, 2, 3):
            with self.subTest(level=level):
                stars, how = self.play(level)
                self.assertGreaterEqual(sum(stars), 9, how)

    def test_the_last_year_is_hard(self):
        stars, how = self.play(4, times=6)
        self.assertLess(sum(stars), 18, how)

    def test_his_own_team_never_keeps_him_from_the_tower(self):
        for level in (1, 3, 4):
            for seed in range(2):
                with self.subTest(level=level, seed=seed):
                    random.seed(seed)
                    game, driver = pump.begin(self.match.Match(level)), Driver(clicks=True)
                    while not game.endgame:
                        self.step(game, driver(game) or [])
                    began = game.time
                    while not game.climbing:
                        self.step(game, driver(game) or [])
                        self.assertLess(game.time - began, 6)

    def test_a_really_bad_driver_gets_the_first_star_every_year(self):
        for level in (1, 2, 3, 4):
            with self.subTest(level=level):
                stars, how = self.play(level, times=4, look=5, mash=1.6, full=1)
                self.assertGreaterEqual(min(stars), 1, how)

    def test_the_last_star_is_for_a_really_good_match(self):
        for level in (1, 2, 3, 4):
            with self.subTest(level=level):
                stars, how = self.play(level, times=3, look=2.4, mash=2, full=1)
                self.assertLess(max(stars), 3, how)

    def test_somebody_who_does_nothing_gets_nothing_and_it_still_ends(self):
        for level in (1, 3):
            for seed in range(3):
                random.seed(seed)
                game = pump.play(self.match.Match(level), lambda game: None)
                self.assertEqual(game.stars, 0)
                self.assertEqual(game._end["lines"], ["Your robot never moved."])

    def test_the_others_wait_until_he_has_scored_once(self):
        game = pump.begin(self.match.Match(1))
        self.step(game, seconds=6)
        self.assertEqual((game.score, game.theirs, game.clock), (0, 0, None))
        me = game.robot
        me.x, me.y = 180, 211
        me.lift(game.ducks.pop())
        self.step(game, [press("space")])
        self.step(game, seconds=1)
        self.assertEqual(game.scored, 1)
        self.assertIsNotNone(game.clock)

    def test_a_shot_from_too_far_away_lands_on_the_floor_and_can_be_picked_up_again(self):
        game = pump.begin(self.match.Match(1))
        self.step(game, seconds=0.5)
        me = game.robot
        me.lift(game.ducks.pop())
        me.x, me.y = 400, 210
        self.step(game, [press("space")])
        self.until(game, lambda: not me.carrying)
        self.step(game, seconds=1)
        self.assertEqual(game.scored, 0)
        self.assertTrue(any(duck.x < 330 for duck in game.ducks))

    def test_ramming_a_red_robot_knocks_ducks_off_it(self):
        game = pump.begin(self.match.Match(2))
        self.until(game, lambda: game.clock is not None or (game.me and self.put(game)))
        self.step(game, seconds=1.5)
        them = next(r for r in game.robots if r.side == "red")
        self.until(game, lambda: len(them.carrying) == 2)
        game.ducks.clear()
        me = game.robot
        me.x, me.y, me.vx, me.vy = them.x + 50, them.y, -165, 0
        game.arrows = (-1, 0)
        self.step(game, seconds=0.3)
        self.assertLess(len(them.carrying), 2)

    def test_in_year_three_ducks_bounce_out_of_a_dark_net(self):
        game = pump.begin(self.match.Match(3))
        self.until(game, lambda: game.dark == "blue")
        for robot in game.robots[1:]:
            robot.load = 0
            robot.drop()
        self.step(game, seconds=4)
        before, there = game.score, len(game.ducks)
        me = game.robot
        me.x, me.y = 180, 210
        me.lift(game.ducks.pop())
        self.step(game, [press("space")])
        self.step(game, seconds=1.4)
        self.assertEqual(game.score, before)
        self.assertEqual(len(game.ducks) + len(me.carrying), there)

    def test_the_mouse_alone_can_shoot_and_climb(self):
        game = pump.begin(self.match.Match(1))
        self.step(game, seconds=0.5)
        me = game.robot
        me.lift(game.ducks.pop())
        me.x = 300
        self.step(game, [tap(game.nets["blue"])])
        self.until(game, lambda: game.scored)
        self.until(game, lambda: game.endgame, 90)
        self.step(game, [tap(game.towers["blue"])])
        self.until(game, lambda: game.climbing, 90)

    def test_in_year_four_he_picks_two_and_red_gets_the_rest(self):
        game = pump.begin(self.match.Match(4))
        self.step(game)
        self.step(game, [press("left"), press("space")])
        self.step(game, [press("space")])
        self.step(game, seconds=2)
        self.assertEqual([r.side for r in game.robots], ["blue"] * 3 + ["red"] * 3)
        self.assertEqual(len({r.picture.split("-")[0] for r in game.robots}), 6)
        self.assertTrue(all(r.picture.endswith(r.side) for r in game.robots[1:]))

    # ---- moving the game on by hand

    def put(self, game):
        """Puts the three cones of year two down."""
        if len(game.cones) < 3 and game.me is not game.robot:
            self.step(game, [["click", 300, 180 + 30 * len(game.cones), []]])

    def step(self, game, events=(), seconds=1 / 60):
        for _ in range(max(1, int(seconds * 60))):
            pump.minigame._step(game, {"h": (), "m": game.arrows, "p": None, "e": events, "n": 1})
            events = ()

    def until(self, game, test, most=60):
        while not test():
            self.step(game)
            self.assertLess(game.time, most)


if __name__ == "__main__":
    unittest.main()
