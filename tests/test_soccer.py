"""Soccer: the ball bends, every kid on the tail counts, whoever's free gets the pass, and it stays 0 to 0 until the last kick."""
import os
import random
import unittest

import minigame
from tests import pump

ISLE = next(os.path.join(r, "soccer") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "soccer")))


def begin(year):
    random.seed(3)
    pump.load("soccer")
    game = __import__("island").soccer(year)
    pump.begin(game)
    return game


def wait(game, seconds, *events, **hands):
    """Lets some time go by, with the keys and the mouse the way hands says. The events only happen in the first step."""
    for step in range(round(seconds * 60)):
        if game.over:
            return
        minigame._step(game, dict({"h": (), "m": (0, 0), "p": None, "e": list(events) if not step else [], "n": 1}, **hands))


def until(game, test, seconds=20):
    for _ in range(round(seconds * 20)):
        if test():
            return True
        wait(game, 0.05)
    return test()


SPACE = ["press", "space"]


def tryouts_spot():
    """Where the last ball lies."""
    return __import__("tryouts").SPOT + 14


class Soccer(unittest.TestCase):
    def test_nothing_goes_wrong_before_somebody_does_something(self):
        for year in (1, 2, 3, 4):
            game = begin(year)
            wait(game, 12)
            self.assertFalse(game.over)
            self.assertIsNone(game.clock, year)
            self.assertEqual(0, game.score)

    def test_whoever_does_nothing_gets_no_star(self):
        for year in (1, 2, 3, 4):
            game = begin(year)
            wait(game, 45)
            self.assertEqual(0, game.stars, year)

    # ---- the first year

    def test_the_first_kick_always_goes_in(self):
        for x, y in ((180, 90), (320, 100), (500, 60), (320, 175)):
            game = begin(1)
            wait(game, 1)
            game.ring.x, game.ring.y = x, y
            wait(game, 2, SPACE)
            self.assertEqual(1, game.hits, (x, y))

    def test_an_arrow_bends_the_ball_and_it_stops_bending_after_that(self):
        ends = []
        for way in (-1, 0, 1):
            game = begin(1)
            wait(game, 0.5, SPACE)
            wait(game, 3)
            self.assertEqual("C team", game.team)
            until(game, lambda: game.state == "ready")
            wait(game, 0.8)
            wait(game, 0.1, SPACE)
            wait(game, 0.5, h=("left",) if way < 0 else ("right",) if way else (), m=(way, 0))
            ends.append(game.ball.later(game.lands - game.time)[0])
        self.assertLess(ends[0], ends[1] - 20)
        self.assertGreater(ends[2], ends[1] + 20)

    def test_what_goes_over_the_bar_stays_on_the_roof(self):
        game = begin(1)
        wait(game, 1)
        ball = game.ball
        game.miss(320, 140)
        wait(game, 3)
        self.assertEqual([ball], game.roof)
        self.assertGreater(ball.z, 60)

    def test_a_bell_counts_more_and_the_bar_counts_most(self):
        game = begin(1)
        wait(game, 0.5, SPACE)
        wait(game, 3)
        until(game, lambda: game.state == "ready")
        import tryouts
        x, z = tryouts.BELLS[0]
        game.score = game.streak = 0
        game.state = "flies"
        game.jumped = None
        game.ball.x, game.ball.z = x, z
        game.arrives()
        self.assertEqual(150, game.score)
        until(game, lambda: game.state == "ready")
        game.score, game.streak, game.windy, game.state, game.jumped = 0, 0, True, "flies", None
        game.ball.x, game.ball.z = 300, tryouts.TOP
        game.arrives()
        self.assertEqual(300, game.score)

    def varsity(self):
        """The third goalkeeper is there, and the ball rolls."""
        game = begin(1)
        wait(game, 0.5, SPACE)
        wait(game, 3)
        game.clock = 20.5
        self.assertTrue(until(game, lambda: game.runs, 30))
        return game

    def last_kick(self, keys=lambda game, k: {}):
        """Plays until the last ball lies there and kicks it into the middle. keys says what he holds while somebody has jumped."""
        game = self.varsity()
        game.clock = 0.01
        self.assertTrue(until(game, lambda: game.three and game.state == "ready"))
        game.score, game.streak = 1000, 5
        wait(game, 0.9)
        wait(game, 0.1, SPACE)
        while game.state == "flies":
            gone = [k for k in game.three if k.there]
            wait(game, 1 / 60, **(keys(game, gone[-1]) if gone else {}))
        return game

    def test_a_straight_last_kick_never_goes_in(self):
        game = self.last_kick()
        self.assertFalse(game.party)
        self.assertEqual(1000, game.score)
        self.assertTrue(until(game, lambda: game.over))

    def test_the_other_way_each_time_gets_it_past_all_three(self):
        """And that's worth more than the crossbar, the same for everybody and no matter how many went in before."""
        def other_way(game, k):
            way = -k.jumps or 1
            return {"h": ("left" if way < 0 else "right",), "m": (way, 0)}
        game = self.last_kick(other_way)
        self.assertTrue(game.party)
        self.assertEqual([True] * 3, [k.beaten for k in game.three])
        self.assertEqual(1500, game.score)
        self.assertTrue(until(game, lambda: game.over))

    def test_whoever_holds_one_key_the_whole_time_doesnt_get_it_past_all_three(self):
        for way in (-1, 1):
            game = self.last_kick(lambda game, k: {"h": ("left" if way < 0 else "right",), "m": (way, 0)})
            self.assertFalse(game.party)

    def test_space_all_the_time_doesnt_break_the_last_kick(self):
        """The time runs out while the next ball rolls in, and somebody goes on hitting Space."""
        for late in range(10):
            game = self.varsity()
            wait(game, 0.07 * late)
            wait(game, 0.05, SPACE)
            wait(game, 1.5 + 0.05 * late)
            game.clock = 0.01
            kicks = None
            for n in range(400):
                wait(game, 0.05, SPACE)
                if game.three and kicks is None:
                    kicks = game.kicks
                    self.assertEqual("over", game.state)
                if game.three and game.state == "flies":
                    break
            # the ball that flies is the one from the last kick, and nobody has jumped yet
            self.assertEqual(kicks + 1, game.kicks)
            self.assertLess(abs(game.ball.y - tryouts_spot()), 9)
            self.assertEqual([None] * 3, [k.there for k in game.three])
            self.assertTrue(until(game, lambda: game.over))

    def test_the_ring_gets_big_after_a_kick_and_its_line_stays_thin(self):
        game, wide = begin(1), []
        wait(game, 0.05, SPACE)
        for _ in range(60):
            wait(game, 0.05)
            self.assertLessEqual(game.ring.scale, 1)
            self.assertEqual(game.ring.points[0], game.under.points[0])
            wide.append(game.ring.points[0][0])
        self.assertGreater(max(wide), 30)
        self.assertEqual(15, wide[-1])

    def test_the_dark_ring_is_always_under_the_bright_one(self):
        game = begin(1)
        for n in range(4):
            self.assertLess(game.under.y, game.ring.y)
            self.assertEqual((game.ring.x, game.ring.y - game.ring.z), (game.under.x, game.under.y - game.under.z))
            wait(game, 0.4, ["click", 300 + 20 * n, 120, []])

    def test_he_flies_with_both_gloves_ahead_until_he_stands_up_again(self):
        game = begin(1)
        wait(game, 0.5, SPACE)
        self.assertTrue(until(game, lambda: game.team and game.state == "ready"))
        k = game.keeper
        self.assertIn(k.picture, ("keep_c_0", "keep_c_1", "keep_c_2"))
        game.ring.x = 230
        wait(game, 0.1, SPACE)
        self.assertTrue(until(game, lambda: game.jumped, 2))
        self.assertTrue(k.flip)
        seen = set()
        while game.time < k.until:
            seen.add(k.picture)
            self.assertEqual(0, k.angle)
            wait(game, 0.05)
        self.assertTrue({"keep_c_3", "keep_c_4", "keep_c_8"} <= seen, seen)
        wait(game, 0.2)
        self.assertFalse(k.flip)

    def test_one_goal_is_one_goal(self):
        for hits, says in ((1, "You scored one goal."), (3, "You scored 3 goals.")):
            game = begin(1)
            wait(game, 0.5, SPACE)
            wait(game, 3)
            game.clock = 0.01
            until(game, lambda: game.three)
            game.hits = hits
            self.assertTrue(until(game, lambda: game.over))
            self.assertEqual([says], game._end["lines"])

    # ---- halftime

    def test_the_first_goal_is_two_points(self):
        game = begin(2)
        wait(game, 4, h=("right",), m=(1, 0))
        self.assertTrue(game.there()[2])
        wait(game, 1, SPACE)
        self.assertEqual((1, 2), (game.made, game.score))
        self.assertIsNotNone(game.clock)

    def test_every_kid_makes_the_goal_worth_more(self):
        import halftime
        self.assertEqual([1, 2, 4, 7, 11, 16, 22, 29, 30], [halftime.worth(n) for n in range(9)])
        game = begin(2)
        n = len(game.tail)
        k = game.kid("yellow", game.dino.x, game.dino.y - 10)
        wait(game, 0.2)
        self.assertEqual(n + 1, len(game.tail))
        self.assertIn(k, game.tail)
        self.assertEqual("%d" % halftime.worth(n + 1), game.number.text)

    def test_the_preview_is_next_to_the_start_sign(self):
        random.seed(3)
        pump.load("soccer")
        game = __import__("island").soccer(2)
        game._acting = True
        pump.begin(game)
        self.assertTrue(until(game, lambda: game.made, 6))
        self.assertEqual(7, game.score)
        # the sign begins at 450
        self.assertLess(game.dino.x, 250)

    def test_a_kid_in_teal_takes_the_ball_and_everybody_lets_go(self):
        game = begin(2)
        ball = game.owns(game.dino)
        k = game.kid("teal", ball.x + 4, ball.y, "hunts")
        wait(game, 0.4)
        self.assertEqual([], game.tail)
        self.assertIsNot(game.dino, ball.who)
        # and he can get it back
        self.assertTrue(k.does in ("has", "flies", "sits"), k.does)

    def test_whoever_runs_into_the_tail_has_to_hang_on_too(self):
        game = begin(2)
        wait(game, 1.5, h=("right",), m=(1, 0))
        last = game.tail[-1]
        k = game.kid("teal", last.x - 4, last.y, "hunts")
        wait(game, 0.1)
        self.assertIn(k, game.tail)

    def test_from_far_away_the_little_goalkeeper_gets_it(self):
        game = begin(2)
        wait(game, 0.5, h=("right",), m=(1, 0))
        wait(game, 2.5, SPACE)
        self.assertEqual(0, game.made)
        self.assertEqual(1, len(game.balls))

    def test_the_chickens_kids_come_over(self):
        game = begin(2)
        n = len(game.tail)
        game.chicken = minigame.Actor("chicken", 400, 200)
        game.chicken.spots = [(400 + 3 * i, 200) for i in range(120)]
        game.line_of = [game.kid("yellow", 440 + 20 * i, 200, "follows") for i in range(5)]
        for d in (game.dino,):
            d.x, d.y = 455, 200
        wait(game, 0.3)
        self.assertGreater(len(game.tail), n + 2)

    def test_he_flies_away_and_lands(self):
        for inside in (True, False):
            game = begin(2)
            game.made, game.clock = 1, 0.01
            self.assertTrue(until(game, lambda: game.flying))
            game.flying = 3
            wait(game, 0.1)
            goal = game.goal_of[game.side]
            game.dino.x, game.heading = (goal.x - 60 * game.side if inside else 320), 0 if game.side > 0 else 3.14
            game.flying = 0.01
            prize, score = game.prize, game.score
            self.assertTrue(until(game, lambda: game.over))
            self.assertEqual(prize if inside else prize // 3, game.score - score, inside)

    # ---- pink out

    def runs(self, part=2):
        """The third year, right when she has the ball and nobody is close."""
        game = begin(3)
        until(game, lambda: game.state == "runs" and not game.them and game.clock is None, 20)
        self.assertEqual("runs", game.state)
        game.part, game.groups = part, []
        return game

    def test_up_and_down_pass_it_to_the_next_lane(self):
        game = self.runs()
        i = game.lane
        wait(game, 0.5, ["press", "up"])
        self.assertEqual(i - 1, game.lane)
        self.assertLess(abs(game.ball.y - game.ours[i - 1].y), 12)

    def test_whoever_waits_until_the_last_moment_gets_faster(self):
        for soon, faster in ((0.25, True), (0.8, False)):
            game = self.runs()
            r = game.comes(("stays", 0, 0))[0]
            until(game, lambda: r.lane == game.lane and game.when(r) < soon, 6)
            hot = game.heat
            wait(game, 0.7, ["press", "down"])
            self.assertEqual(faster, game.heat > hot, soon)

    def test_whoever_passes_all_the_time_loses_it(self):
        game = self.runs()
        game.score = 1
        for n in range(9):
            wait(game, 0.25, ["press", "up" if game.lane else "down"])
            if game.state == "lost":
                break
        self.assertEqual("lost", game.state)

    def test_everything_is_there_before_somebody_says_go(self):
        """The stand is full and both keys are at the ball while he still hears 3, 2, 1."""
        game = begin(3)
        self.assertGreater(len(set(round(f.x) for f in game.fans)), 15)
        self.assertGreater(max(f.x for f in game.fans), 600)
        self.assertEqual([344, 1032, 1720], sorted(f.x for f in game.fence))
        up, down = game.signs
        self.assertTrue(abs(up.x - game.ball.x) < 1 and up.y < game.ball.y < down.y)
        wait(game, 0.8)
        self.assertLess(abs(up.x - game.ball.x), 1)
        wait(game, 0.3, ["press", "up"])
        self.assertFalse(game.signs)

    def test_the_card_never_says_more_close_ones_than_passes(self):
        game = begin(3)
        wait(game, 1)
        many = game.many
        wait(game, 0.3, SPACE)
        self.assertEqual(many + 1, game.many)
        for many, closes, said in ((36, 40, "36 times, and 36 of them were"), (9, 1, "9 times, and one of them was"), (9, 0, "9 times, and none of them was")):
            game.many, game.closes = many, closes
            self.assertIn(said, game.in_words())

    def test_whoever_holds_on_to_it_loses_it(self):
        game = self.runs()
        r = game.comes(("stays", 0, 0))[0]
        self.assertTrue(until(game, lambda: game.state == "lost", 6), r.lane)

    def test_the_first_star_is_his_when_its_tied_and_stays(self):
        game = self.runs()
        self.assertEqual((0, 2, []), (game.score, game.theirs, game._done))
        game.score, game.state, game.since = 1, "box", game.time
        game.goalie.y = 0
        game.run(game.scored())
        wait(game, 0.2)
        self.assertEqual([1], game._done)
        game.theirs = 3
        game.result()
        self.assertEqual((1, "We lost 2 to 3."), (game._end["stars"], game._end["title"]))

    def test_winning_by_two_is_the_third_star(self):
        for score, theirs, stars in ((1, 2, 0), (3, 2, 2), (4, 2, 3)):
            game = self.runs()
            game.score, game.theirs = score, theirs
            game.result()
            self.assertEqual((stars, list(range(1, stars + 1))), (game._end["stars"], game._done))

    def loses_twice(self, score):
        game = self.runs()
        game.score, game.drag = score, 0
        for n in range(2):
            until(game, lambda: game.state == "runs")
            game.loses(None)
        until(game, lambda: game.state == "theirs" or game.state == "runs", 5)
        return game

    def test_after_two_lost_balls_they_run_to_our_goal(self):
        for stops in (True, False):
            game = self.loses_twice(2)
            self.assertEqual("theirs", game.state)
            while game.state == "theirs":
                # he goes along with the ball, or he goes away from it
                low = game.ball.y > 260
                game.post = 2 if low == stops else 0 if stops or low else 1
                if stops and 220 < game.ball.y <= 260:
                    game.post = 1
                wait(game, 0.03)
            self.assertEqual(2 if stops else 3, game.theirs)
            self.assertEqual(1 if stops else 0, game.stops)
            self.assertEqual("runs", game.state)

    def test_up_and_down_move_our_goalkeeper_then(self):
        game = self.loses_twice(2)
        self.assertEqual(1, game.post)
        lane = game.lane
        wait(game, 0.3, ["press", "up"])
        self.assertEqual((0, lane), (game.post, game.lane))
        self.assertLess(abs(game.keeper.y - 204), 6)

    def test_whoever_is_two_ahead_has_to_hold_on_to_it(self):
        for score, comes in ((4, True), (3, False)):
            game = self.runs()
            game.score, game.clock = score, 0.01
            was = game.visits
            self.assertTrue(until(game, lambda: game.last, 30))
            self.assertEqual(comes, game.visits > was)

    def test_the_last_attack_always_ends_in_front_of_their_goal(self):
        for ours, press in ((4, True), (4, False), (1, False)):
            game = self.loses_twice(2)
            until(game, lambda: game.state == "runs", 30)
            game.score, game.theirs, game.last, game.state, game.late = ours, 2, True, "runs", 9
            game.loses(None)
            self.assertTrue(until(game, lambda: game.state == "free", 3))
            self.assertTrue(until(game, lambda: game.state == "cross", 6))
            if press:
                until(game, lambda: game.time > game.meets - 0.05, 9)
                wait(game, 0.02, SPACE)
            self.assertTrue(until(game, lambda: game.over, 12))
            self.assertEqual(ours + press, game.score)
            self.assertEqual("We won 5 to 2!" if press else "We won 4 to 2!" if ours > 2 else "We lost 1 to 2.", game._end["title"])

    def test_thor_is_the_only_one_at_the_ring_when_it_closes(self):
        for soon in (0, 0.5, 1.1):
            game = self.loses_twice(2)
            until(game, lambda: game.state == "runs", 30)
            wait(game, soon)
            game.last, game.state, game.late = True, "runs", 9
            game.loses(None)
            self.assertTrue(until(game, lambda: game.meets, 9))
            until(game, lambda: game.time > game.meets - 0.05, 9)
            ring = game.there[0]
            self.assertLess(abs(game.thor.x - ring), 30)
            for one in game.ours + game.them:
                self.assertTrue(one is game.thor or abs(one.x - ring) > 70)

    def test_an_umbrella_never_carries_the_last_attack_into_their_goal(self):
        for far in (620, 900, 1300):
            game = self.runs()
            game.last = True
            game.goal_further(game.far + far - game.goal_at)
            game.blows()
            game.run(game.carried(game.flown.pop()))
            self.assertTrue(until(game, lambda: game.meets, 20))
            self.assertGreater(game.there[0] - game.ours[0].x, 90)

    def test_theyre_never_two_ahead_after_the_first_goal(self):
        game = self.loses_twice(1)
        self.assertEqual(("runs", 2), (game.state, game.theirs))

    def test_a_lost_ball_is_forgotten_after_a_while(self):
        game = self.runs()
        game.score = 2
        game.loses(None)
        until(game, lambda: game.state == "runs")
        self.assertEqual(1, game.row)
        game.part = 0
        game.goal_further(6000)
        for n in range(20):
            wait(game, 0.5)
        self.assertEqual(0, game.row)

    # ---- the final

    def test_it_stays_0_to_0_when_he_misses_all_of_them(self):
        game = begin(4)
        until(game, lambda: game.misses > 6, 60)
        self.assertGreater(game.misses, 6)
        self.assertEqual((0, 0, False), (game.stars, game.score, game.won))

    def test_he_only_stops_what_he_gets_in_the_way_of(self):
        for far, stops in ((0, 1), (20, 1), (90, 0)):
            game = begin(4)
            until(game, lambda: game.state == "flies", 5)
            game.help = 0
            game.thor.x = game.comes_to - far if game.comes_to - far > 170 else game.comes_to + far
            until(game, lambda: game.state != "flies", 5)
            self.assertEqual(stops, game.stops, far)

    def test_a_dive_gets_what_he_would_never_reach(self):
        game = begin(4)
        until(game, lambda: game.state == "flies", 5)
        game.help, t = 0, game.thor
        side = 1 if game.comes_to < 320 else -1
        t.x = game.comes_to + 110 * side
        until(game, lambda: game.lands - game.time < 0.35, 5)
        wait(game, 0.05, SPACE, m=(-side, 0))
        until(game, lambda: game.state != "flies", 5)
        self.assertEqual(1, game.stops)

    def penalty(self, soon):
        """Dives where the body is going, that many seconds before the kick."""
        game = begin(4)
        until(game, lambda: game.state == "waits", 5)
        game.state = "scene"
        game._scripts[:] = []
        game.run(game.penalty())
        until(game, lambda: game.state == "penalty", 10)
        game.help = 0
        until(game, lambda: game.kick_at - game.time < soon, 6)
        side = game.side
        wait(game, 0.05, SPACE, m=(side, 0))
        until(game, lambda: game.stops or game.misses, 5)
        return game.stops

    def test_whoever_dives_before_he_leans_dives_the_wrong_way(self):
        self.assertEqual(0, self.penalty(0.7))
        self.assertEqual(1, self.penalty(0.25))

    def far_out(self):
        game = begin(4)
        until(game, lambda: game.state == "waits", 5)
        game.state = "scene"
        game._scripts[:] = []
        game.run(game.the_run())
        until(game, lambda: game.state == "runs", 5)
        return game

    def test_after_five_stumbles_they_have_him(self):
        game = self.far_out()
        until(game, lambda: game.over, 60)
        self.assertTrue(game.over)
        self.assertEqual((5, 0), (game.hurt, game.stars))

    def test_the_goal_only_counts_when_it_goes_around_him(self):
        # one star for winning, and the first and the last one are for the balls he has stopped
        for way, stops, stars in ((0, 0, 0), (-1, 0, 1), (-1, 12, 2), (-1, 18, 3)):
            game = self.far_out()
            game.stops = stops
            if stops >= 10:
                game.earn(1)
            game._scripts[:] = []
            game.them[:], game.groups = [], []
            game.goal_at = game.far + 700
            game.goal_side = minigame.Actor("goal-side", game.goal_at, 300)
            game.run(game.empty_goal())
            until(game, lambda: game.state == "ready", 5)
            wait(game, 0.4, SPACE)
            until(game, lambda: not wait(game, 0.05, m=(0, way)) and game.state != "bends", 10)
            self.assertEqual(bool(way), game.won)
            until(game, lambda: game.over, 30)
            self.assertEqual((stars, stars), (game.stars, len(game._done)))


if __name__ == "__main__":
    unittest.main()
