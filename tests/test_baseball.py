"""Baseball: every ball is counted, the umpire only sees where the glove stops, ten runs more end it, and after 105 he has to go."""
import os
import random
import unittest

import minigame
from tests import pump


def begin(year, story=None, mouse=()):
    """Starts a year, or only the piece of it that story(game) plays."""
    random.seed(3)
    pump.load("baseball")
    game = __import__("island").today(year)
    if story:
        game.play = lambda: story(game)
    pump.begin(game)
    # a mouse only counts once somebody has moved it
    for x in mouse:
        step(game, p=(x, 100, False))
    return game


def step(game, **hands):
    minigame._step(game, dict({"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}, **hands))


def wait(game, seconds, **hands):
    """Lets some time go by, with the keys and the mouse the way hands says."""
    for _ in range(round(seconds * 60)):
        step(game, **hands)


def until(game, what, most=30, **hands):
    """Lets time go by until something's true."""
    for _ in range(most * 60):
        if what():
            return
        step(game, **hands)
    raise AssertionError("That didn't happen in %d seconds." % most)


def tap(game, key):
    step(game, e=[pump.press(key)])


class Baseball(unittest.TestCase):
    def test_nothing_goes_wrong_before_somebody_does_something(self):
        for year in (1, 2, 3, 4):
            game = begin(year)
            wait(game, 30)
            self.assertFalse(game.over, year)
            self.assertEqual(0, game.score, year)

    # ---- tryouts

    def test_he_throws_until_75(self):
        begin(1)
        tryout = __import__("tryout")
        self.assertEqual(75, tryout.FIRST + len(tryout.PLAN) + sum(len(words) for speed, words in tryout.SONG))
        good = [kind for kind, x, y in tryout.PLAN if tryout.KINDS[kind][2]]
        self.assertEqual(26, len(good) + 13)

    def test_the_first_ball_is_a_hit_whenever_he_swings(self):
        for seconds in (4, 9, 40):
            game = begin(1)
            wait(game, seconds)
            tap(game, "space")
            self.assertEqual(1, len(game.hits), seconds)
            until(game, lambda: game.got == 1)

    def pitched(self, kind, x=0, y=0, song=False):
        """A game with only one ball in it, thrown to that spot."""
        game = begin(1, lambda game: iter(()))
        tryout = __import__("tryout")
        game.more = [game.boat(k, tryout.HOMES[k], tryout.HOMES[k]) for k in (1, 2)]
        game.boats[0].x = game.boats[0].wants = tryout.HOMES[0]
        good = tryout.KINDS[kind][2]
        return game, game.ball(50, kind, good, (335, 149), (324 + x, 226 + y), 1.1)

    def test_a_bad_ball_should_go_by(self):
        """Whoever swings at it turns round, and whoever lets it go doesn't."""
        for swings in (False, True):
            game, p = self.pitched("wide", 128)
            until(game, lambda: p.left < 0)
            if swings:
                tap(game, "space")
            self.assertEqual(swings, game.busy > 0)
            until(game, lambda: p.over)
            self.assertEqual((0, 0), (game.got, game.misses))

    def test_early_goes_left_and_late_goes_right(self):
        for late, side in ((-0.03, -1), (0.07, 0), (0.17, 1)):
            game, p = self.pitched("straight")
            until(game, lambda: p.time - p.seconds >= late)
            tap(game, "space")
            x = game.hits[0]["x"] - 320
            self.assertEqual(side, (x > 60) - (x < -60), late)

    def test_the_ring_has_to_be_on_the_ball(self):
        for under, what in ((0, "flies"), (42, "comes down on his head"), (-18, "rolls"), (-40, "nothing")):
            game, p = self.pitched("straight")
            game.pull = 0
            game.hand.y = 226 + under
            until(game, lambda: p.time - p.seconds >= 0.07)
            tap(game, "space")
            self.assertEqual(what == "flies", bool(game.hits), what)
            self.assertEqual(what == "nothing", game.misses > 0, what)
            wait(game, 4)
            self.assertEqual(what == "flies", game.got > 0, what)

    def test_he_sees_the_key_and_what_was_off(self):
        game = begin(1)
        until(game, lambda: game.balls and game.balls[0].speed < 1)
        step(game)
        self.assertEqual(("[space] Swing", 1), (game.tip.text, game.tip.alpha))
        for late, text in ((-0.4, "Too early"), (0.25, "Too late")):
            game, p = self.pitched("straight")
            until(game, lambda: p.time - p.seconds >= late)
            tap(game, "space")
            self.assertEqual((text, 1, 0), (game.reason.text, game.reason.alpha, game.tip.alpha))
        wait(game, 2)
        self.assertEqual(0, game.reason.alpha)

    def test_it_gets_easier_after_a_miss_and_after_a_lost_round(self):
        """The same swing is too late for somebody who hits them all, and a hit for somebody who just missed."""
        for aid in (0, 2):
            game, p = self.pitched("straight")
            game.aid = aid
            until(game, lambda: p.time - p.seconds >= 0.25)
            tap(game, "space")
            self.assertEqual(aid > 0, bool(game.hits))
        for lost, needs in ((0, 8), (1, 6), (3, 5)):
            game = __import__("island").today(1)
            game._easier(lost)
            game.play = lambda: iter(())
            pump.begin(game)
            self.assertEqual((needs, "%d balls in the boats" % needs), (game.need[0], game.goals[0]))
            for _ in range(needs):
                self.assertEqual([], game._done)
                game.one_more((320, 100))
            self.assertEqual([1], game._done)

    def test_a_full_boat_takes_no_more(self):
        game, p = self.pitched("straight")
        for b in game.boats:
            b.has = 5
        until(game, lambda: p.time - p.seconds >= 0.07)
        tap(game, "space")
        wait(game, 4)
        self.assertEqual(0, game.got)

    def test_the_boats_never_sink_so_deep_that_you_see_under_the_fence(self):
        game, p = self.pitched("straight")
        for _ in range(12):
            game.into_boat(game.boats[0], 3.2)
        wait(game, 5)
        self.assertLess(game.boats[0].low, 15)

    def test_every_ball_of_the_song_comes_on_its_beat(self):
        """The next one never comes before the last one has been there for half a second."""
        game = begin(1, lambda game: game.song())
        there = {}
        for _ in range(60 * 30):
            step(game)
            for p in game.balls:
                there[p.n] = game.time + p.left
        times = [there[n] for n in sorted(there)]
        self.assertEqual(13, len(times))
        gaps = [b - a for a, b in zip(times, times[1:])]
        self.assertAlmostEqual(gaps[0], 2 * 60 / (84 * 0.74), 1)          # the slow one, because he has none yet
        self.assertGreater(min(gaps), 0.55)

    def test_the_last_one_gets_there_even_when_he_misses_it(self):
        for misses in (False, True):
            game = begin(1, lambda game: game.last())
            until(game, lambda: game.balls and game.balls[0].kind == "last" and (game.balls[0].left < (0.6 if misses else 0.0)))
            tap(game, "space")
            if misses:
                self.assertFalse(game.hits)
                until(game, lambda: game.balls and game.balls[0].kind == "golf")
                wait(game, 0.5)
                tap(game, "space")
            self.assertTrue(game.hits)
            until(game, lambda: game.over)
            self.assertIn("Mount Rainier", " ".join(game._end["lines"]))

    # ---- behind the plate

    def test_the_umpire_waits_until_he_has_pulled_the_first_one_in(self):
        game = begin(2)
        until(game, lambda: game.held)
        tap(game, "space")                             # he can't throw this one away
        wait(game, 30)
        self.assertEqual((0, 0), (game.balls, game.strikes))
        tap(game, "up")
        until(game, lambda: game.strikes == 1)

    def test_the_first_ball_finds_his_glove(self):
        for spot in ((150, 60), (500, 250), (320, 156)):
            game = begin(2, mouse=(320, 150))
            until(game, lambda: game.held, 12, p=(spot[0], spot[1], False))

    def test_he_only_sees_where_the_glove_stops(self):
        """Pulled in is a strike, where it was is a ball, and nobody believes a glove that's still moving."""
        for how, says in (("in", (0, 1)), ("stays", (1, 0)), ("shakes", (1, 0))):
            def story(game):
                game.learned = True
                yield from game.pitch((414, 166), 1)
                yield from game.looks(1)
                yield 5
            game = begin(2, story, mouse=(320, 330))
            until(game, lambda: game.held, p=(412, 166, False))
            for k in range(200):
                if game.balls or game.strikes:
                    break
                x = {"in": 330, "stays": 412, "shakes": 276 if k // 8 % 2 else 364}[how]
                step(game, p=(x, 160, False))
            self.assertEqual(says, (game.balls, game.strikes), how)

    def test_who_swings_high_gets_a_low_one(self):
        """In the other half he misses three times. In his own half he hits it, and nobody's out."""
        for smart in (True, False):
            game = begin(2, lambda game: game.swinger(), mouse=(320, 330))
            game.learned = True
            for _ in range(60 * 60):
                if game.over or game.outs or game.result == "hit":
                    break
                if game.part == "touch":               # he only touched it, so it goes somewhere else
                    step(game, p=(round(game.ball.to[0]), round(game.ball.to[1]), False))
                else:
                    step(game, p=(322, 214 if (game.zone == "high") == smart else 98, False))
            self.assertEqual(1 if smart else 0, game.outs)

    def test_the_throw_has_to_be_there_before_the_runner(self):
        """Also for somebody who throws it the moment he has it. After that nobody's there any more."""
        for late, out in ((0, True), (0.1, True), (9, False)):
            def story(game):
                game.learned = True
                game.run(game.leads_off())
                yield 1
                game.part = "throw"
                yield from game.pitch((338, 90), 1.24, runs=True)
                yield from game.catch_him()
            game = begin(2, story, mouse=(320, 330))
            until(game, lambda: game.held, p=(338, 90, False))
            wait(game, late, p=(338, 90, False))
            step(game, p=(338, 90, True), e=[pump.press("space")])
            wait(game, 3)
            self.assertEqual(1 if out else 0, game.outs, late)
            self.assertIsNone(game.runner, late)

    def test_whoever_steals_home_has_to_be_touched_with_the_ball(self):
        """Holding on to the ball isn't enough, he has to go down there with it."""
        for goes, outs in ((True, 1), (False, 0)):
            def story(game):
                game.learned = True
                game.run(game.leads_off())
                yield 1
                yield from game.steals_home()
                game.over = True
            game = begin(2, story, mouse=(320, 330))
            for _ in range(20 * 60):
                if game.over:
                    break
                to = game.x, game.y
                if game.held and game.slider and goes:
                    to = game.slider.x + 30, game.slider.y - game.slider.z - 60
                elif game.ball and not game.held:
                    to = game.ball.to
                step(game, p=(round(to[0]), round(to[1]), False))
            self.assertEqual(outs, game.outs)

    def test_the_ring_and_the_key_show_where_the_glove_goes(self):
        """Somebody new sees them, they go away once he can do it, and a miss brings them back."""
        def story(game):
            game.learned = True
            game.part = "frame"
            for _ in range(2):
                yield from game.pitch((414, 166), 1.2)
        game = begin(2, story)
        until(game, lambda: game.ball)
        self.assertEqual((414, 166), tuple(game.shown))
        self.assertIn("[right]", game.tip.text)
        tap(game, "right")
        tap(game, "up")
        step(game)
        self.assertEqual("", game.tip.text)
        until(game, lambda: game.held)
        self.assertIn("[left]", game.tip.text)
        for _ in range(2):
            game.did("catch", True)
        self.assertFalse(game.helps("catch"))
        game.did("catch", False)
        self.assertTrue(game.helps("catch"))

    def test_he_reads_which_key_throws_it_and_what_was_off(self):
        def story(game):
            game.learned = True
            game.run(game.leads_off())
            yield 1
            game.part = "throw"
            yield from game.pitch((338, 90), 1.24, runs=True)
            yield from game.catch_him()
        game = begin(2, story, mouse=(320, 330))
        until(game, lambda: game.held, p=(338, 90, False))
        step(game, p=(338, 90, False))
        self.assertEqual("[space] Throw", game.tip.text)
        until(game, lambda: game.runner is None, p=(338, 90, False))
        self.assertEqual("Throw it sooner", game.reason.text)

    def test_a_lost_round_makes_it_slower(self):
        slow = []
        for lost in (0, 1, 2):
            game = begin(2)
            game._easier(lost)
            game.start()
            slow.append(game.slower())
        self.assertTrue(slow[0] < slow[1] < slow[2])

    def test_whoever_hits_every_key_catches_nothing(self):
        def story(game):
            game.learned = True
            game.part = "frame"
            yield from game.pitch((414, 166), 1.2)
        for every, got in ((6, "missed"), (40, "caught")):
            game = begin(2, story)
            until(game, lambda: game.ball)
            tap(game, "right")
            tap(game, "up")
            n = 0
            while not game.result:
                n += 1
                step(game, e=[pump.press("space")] if n % every == 0 else [])
            self.assertEqual(got, game.result)

    def test_the_last_one_ends_it_caught_or_not(self):
        for catches in (True, False):
            def story(game):
                game.learned = True
                got = yield from game.straight_up()
                yield from game.the_end(got)
            game = begin(2, story, mouse=(320, 330))
            for _ in range(60 * 60):
                if game.over:
                    break
                to = game.spot if catches and game.part == "sky" else (130, 50)
                step(game, p=(round(to[0]), round(to[1]), False))
            self.assertTrue(game.over)
            self.assertEqual(1 if catches else 0, game.outs)

    def test_the_card_ticks_every_star_he_has(self):
        """The list under the stars says the same as the stars, whichever out was the last one."""
        for outs, last, stars in ((1, False, 0), (1, True, 1), (4, True, 2), (5, False, 2), (5, True, 3)):
            def story(game):
                game.learned, game.outs = True, outs
                yield game.new_star()
                yield from game.the_end(last)
            game = begin(2, story, mouse=(320, 330))
            until(game, lambda: game.over, 60)
            self.assertEqual(stars, game._end["stars"], (outs, last))
            self.assertEqual([n < stars for n in range(3)], [done for _, done in game._end["tasks"]], (outs, last))

    # ---- center field

    def fence(self, *balls):
        """Year 3 with only these balls: where each one comes down and how high it is there."""
        def story(game):
            for to, high in balls:
                yield from game.hit(to, high, 2)
                yield game.until(lambda: game.ball.state == "done", 5)
        return begin(3, story)

    def test_under_the_first_ones_he_only_has_to_stand(self):
        game = self.fence((450, 72))
        until(game, lambda: game.thor.x > 440, 3, h=("right",), m=(1, 0))
        until(game, lambda: game.score == 1, 3)
        self.assertEqual(2, game.visitors)

    def test_for_a_low_one_he_slides_by_himself(self):
        game = self.fence((420, 12))
        until(game, lambda: game.thor.x > 340, 3, h=("right",), m=(1, 0))
        until(game, lambda: game.sliding, 3)
        until(game, lambda: game.score == 1, 3)
        self.assertEqual(1, game.mud)

    def test_what_goes_over_the_fence_is_a_run_for_them(self):
        game = self.fence((330, 132))
        until(game, lambda: game.visitors == 3, 6)
        self.assertEqual(0, game.score)

    def jumps(self, high, times):
        """He stands right under it, and jumps so often."""
        game = self.fence((330, high))
        until(game, lambda: game.ball and game.ball.left < (.62 if times > 1 else .36), 4)
        for _ in range(times):
            tap(game, "space")
            until(game, lambda: game.ball.left < .3 or game.ball.state != "flies", 2)
        until(game, lambda: game.score or game.visitors > 2, 4)
        return game.score

    def test_one_jump_for_the_rail_and_two_for_a_high_one(self):
        self.assertEqual([1, 0, 1], [self.jumps(132, 1), self.jumps(182, 1), self.jumps(182, 2)])

    def test_the_key_hangs_over_him_when_it_is_time_to_jump(self):
        game = self.fence((330, 132))
        until(game, lambda: game.ball and game.ball.left < .5, 4)
        self.assertEqual(("[space] Jump", 1), (game.tip.text, game.tip.alpha))
        until(game, lambda: game.visitors == 3, 6)
        self.assertEqual("You have to jump for that one", game.reason.text)

    def test_in_the_boat_the_key_hangs_under_him(self):
        game = begin(3, lambda game: game.our_turn())
        until(game, lambda: game.part == "boat" and game.ball and game.ball.high > 160, 20)
        for _ in range(200):
            far = game.ball.to - game.raft.middle()[0]
            step(game, h=("right",) if far > 30 else ("left",) if far < -30 else (), m=((far > 30) - (far < -30), 0))
            if game.tip.alpha:
                break
        self.assertEqual("[space] Jump", game.tip.text)
        self.assertTrue(155 < game.tip.y < 185, game.tip.y)

    def test_hitting_the_key_all_the_time_gets_him_nothing(self):
        game = self.fence((330, 182))
        until(game, lambda: game.ball and game.ball.left < 1.9, 4)
        for _ in range(40):
            tap(game, "space")
            step(game)
            if game.leaps > 4:
                break
        until(game, lambda: game.visitors == 3 or game.score, 5)
        self.assertEqual(0, game.score)

    def test_after_a_lost_round_the_rings_stay(self):
        for lost, shown in ((0, False), (1, True)):
            game = self.fence((330, 132))
            until(game, lambda: game.ball, 2)
            game.lost, game.rings = lost, False
            until(game, lambda: game.ball.left < .8, 3)
            self.assertEqual(shown, game.mark.alpha > .5)

    def test_he_can_hold_on_to_the_rail_and_wait(self):
        game = self.fence((330, 132))
        until(game, lambda: game.ball and game.ball.left < 1.3, 3)
        tap(game, "space")
        until(game, lambda: game.score == 1, 3, h=("space",))
        self.assertEqual("hang", game.pose)

    def test_a_net_gets_what_he_misses(self):
        def story(game):
            yield from game.hit(330, 132, 2)
            game.nets = game.boats[1]
            yield game.until(lambda: game.ball.state == "done", 4)
        game = begin(3, story)
        until(game, lambda: game.visitors == 3, 5)
        self.assertTrue(game.boats[1].ball)

    def test_the_yellow_one_is_softballs(self):
        """He can catch it, but that's nobody's out."""
        def story(game):
            game.yellow = __import__("outfield").Fly(330, 72, 1.5, 700, "softball")
            yield 3
        game = begin(3, story)
        until(game, lambda: game.yellow)
        until(game, lambda: game.yellow is None, 4)
        self.assertEqual((0, 2), (game.score, game.visitors))

    def test_he_goes_through_the_fence_and_we_win_by_ten(self):
        """Also when he misses everything. A run is a run, no matter who gets the ball."""
        def story(game):
            yield from game.last_out()
            yield from game.our_turn()
            yield from game.the_end()
        game = begin(3, story)
        until(game, lambda: game.part == "boat", 20)
        self.assertTrue([a for a in game._all if a.picture == "cf_cat"])
        until(game, lambda: game.over, 60)
        self.assertEqual(10, game.home - game.visitors)
        self.assertEqual(0, game.stars)

    def test_too_many_misses_and_it_goes_on(self):
        """We hit one more for each of the first seven they get. After that it isn't ten runs any more, and nobody goes home."""
        def story(game):
            game.visitors = 14
            yield from game.our_turn()
            yield from game.the_end()
        game = begin(3, story)
        until(game, lambda: game.over, 60)
        self.assertEqual((19, 14), (game.home, game.visitors))
        self.assertLess(abs(game.raft.x - 480), 9)     # he waited far away, and she still got their center fielder out

    def test_no_ball_stays_in_the_air(self):
        """Whatever flew over the fence is gone, and in every net there's only one."""
        def story(game):
            yield from game.our_turn()
        game = begin(3, story)
        until(game, lambda: game.home > 11, 60)
        wait(game, .3)
        nets = [one.ball for one in game.boats]
        self.assertEqual([], [a.picture for a in game._all if a.picture == "baseball" and a.alpha > .1 and a not in nets])

    def test_nothing_jumps_when_it_starts(self):
        """While it counts to three everybody is where they belong already."""
        game = begin(3)
        before = {a._id: (a.x, a.y - a.z) for a in game._all if a.alpha}
        step(game)
        for a in game._all:
            if a._id in before:
                x, y = before[a._id]
                self.assertLess(abs(a.x - x) + abs(a.y - a.z - y), 4, a.picture)

    def test_every_year_has_a_picture_behind_it(self):
        """Without one the game is plain green in the browser."""
        begin(1)
        art = os.path.join(os.path.dirname(os.path.abspath(__import__("tryout").__file__)), "art")      # wherever the island is right now
        for year in (1, 2, 3, 4):
            game = begin(year)
            self.assertTrue(game.scene and os.path.exists(os.path.join(art, game.scene + ".png")), year)

    # ---- the state final

    def swings(self, game, seconds, how):
        """how(p) says which key he presses for this ball, or None. He's always right on time, unless how gives him an offset."""
        for _ in range(int(seconds * 60)):
            if game.over or getattr(game, "done", False):
                return
            p = game.pitch if game.part == "bat" else None
            key, off = (how(p) or (None, 0)) if p and not p.over and not p.swung else (None, 0)
            step(game, e=[pump.press(key)] if key and p.left <= -0.05 - off else [])

    def test_he_throws_from_80_to_105(self):
        begin(4)
        final = __import__("final")
        self.assertEqual(105, final.FIRST + len(final.PLAN))
        self.assertEqual("slow+", final.PLAN[0])
        self.assertNotIn("curve+", final.PLAN)         # whoever looks at the hand can rely on it
        ends = "".join(what[-1] for what in final.PLAN) + "+"
        self.assertEqual((12, 11, 3), (ends.count("+"), ends.count("-"), ends.count("!")))
        self.assertLess(2 * ends.count("+"), final.Final.goals[1])    # always up is never enough for two stars
        for name in final.EARLY + final.TOO_LATE + final.ON_TIME + final.LUCKY + ["caught", "tv"]:
            self.assertTrue(callable(getattr(final.Final, name, None)), name)

    def test_the_first_ball_waits_and_a_wrong_swing_doesnt_count(self):
        game = begin(4)
        wait(game, 20)
        tap(game, "down")
        wait(game, 5)
        self.assertEqual((0, 0), (game.hits, game.misses))
        tap(game, "up")
        until(game, lambda: game.hits == 1, 2)
        wait(game, 1)
        self.assertTrue(game.flying)                   # that one doesn't come down any more

    def test_the_first_two_wait_and_say_the_key(self):
        game = begin(4)
        for key, other, text in (("up", "down", "That one's high. Press up"), ("down", "up", "That one's low. Press down")):
            hits = game.hits
            until(game, lambda: game.pitch and not game.pitch.over and game.pitch.left < -0.04, 12)
            self.assertIn("[%s]" % key, game.tip.text)
            tap(game, other)
            self.assertEqual(text, game.reason.text)
            wait(game, 1)
            tap(game, key)
            until(game, lambda: game.hits == hits + 1, 1)
        self.assertEqual((False, 0, 4), (game.first, game.misses, game.score))

    def test_close_is_half_and_a_miss_brings_the_key_back(self):
        for off, points in ((0, 2), (-0.25, 1), (0.22, 1), (-0.5, 0)):
            def story(game):
                game.first, game.hits = False, 5
                yield from game.throw(82, "slow", "+")
                game.done = True
            game = begin(4, story)
            self.assertEqual("", game.tip.text)        # he knows it by now
            self.swings(game, 12, lambda p: ("up", off))
            self.assertEqual((points, 0 if points else 1), (game.score, game.aid), off)

    def test_without_a_star_nobody_wins_state(self):
        for points, says in ((3, "Second in the state"), (18, "4 to 3, you win state!")):
            def story(game):
                game.first, game.score = False, points
                final = __import__("final")
                keep, final.PLAN = final.PLAN, []
                try:
                    yield from final.Final.play(game)
                finally:
                    final.PLAN = keep
            game = begin(4, story)
            for _ in range(60 * 90):
                if game.over:
                    break
                p = game.pitch
                up = game.part == "bat" and p and not p.over and p.left < 0 and p.n > 105
                step(game, e=[pump.press("up")] if up else [])
            self.assertTrue(game.over)
            self.assertIn(says, str(game._end))

    def test_when_he_swings_decides_where_it_goes(self):
        for off, name in ((-0.12, "early"), (0.0, "dead_on"), (0.12, "late")):
            def story(game):
                game.first, game.hits = False, 5
                yield from game.throw(82, "slow", "+")
                yield 2
                game.done = True
            game = begin(4, story)
            before = {n: len(getattr(game, n)) for n in ("early", "dead_on", "late")}
            self.swings(game, 12, lambda p: ("up", off))
            gone = [n for n in before if len(getattr(game, n)) < before[n]]
            self.assertEqual(([name], 6), (gone, game.hits))

    def test_the_ones_too_far_away(self):
        """Letting one go costs nothing, and a swing at it is a miss."""
        for key, misses, bad in ((None, 0, 1), ("up", 1, 0)):
            def story(game):
                game.first = False
                yield from game.throw(88, "slow", "!")
                game.done = True
            game = begin(4, story)
            self.swings(game, 15, lambda p: (key, 0) if key else None)
            self.assertEqual((0, misses, bad), (game.hits, game.misses, game.bad_ones))

    def test_whoever_misses_a_lot_still_gets_to_105(self):
        def story(game):
            game.first = False
            for n in range(7):
                yield from game.throw(81 + n, "fast", "+-"[n % 2])
            game.done = True
        game = begin(4, story)
        until(game, lambda: getattr(game, "done", False), 60)
        self.assertEqual((5, 0), (game.lucky, game.score))
        self.assertFalse(game.over)

    def test_what_he_breaks_stays_broken(self):
        def story(game):
            ball = minigame.Actor
            yield from game.cap(ball("baseball", 402, 150))
            game.pose("ace_up")
            for _ in range(3):
                yield from game.letters(ball("baseball", 402, 150))
            lamps = len(game.lamps)
            for _ in range(6):                         # four lamps on a side, and after that it's popcorn
                yield from game.lamp(ball("baseball", 402, 150))
            game.fewer = lamps - len(game.lamps)
            game.done = True
        game = begin(4, story)
        until(game, lambda: getattr(game, "done", False), 30)
        self.assertIsNone(game.his)
        self.assertEqual(["card_2", "card_3"], [card.picture for card in game.cards if not card.gone])
        self.assertEqual(4, game.fewer)

    def test_every_joke_ends(self):
        begin(4)
        final = __import__("final")
        for name in final.EARLY[:4] + final.TOO_LATE[:2] + final.ON_TIME + final.LUCKY + ["caught", "tv", "popcorn"]:
            def story(game):
                b = minigame.Actor("baseball", 402, 150)
                yield from (getattr(game, name)() if name in final.LUCKY else getattr(game, name)(b))
                yield 0.3
                game.balls = b.gone
                game.done = True
            game = begin(4, story)
            until(game, lambda: getattr(game, "done", False), 8)
            self.assertTrue(game.balls or name in final.LUCKY, name)

    def test_the_pole(self):
        """Three waves a second keep it in. Without any it goes over twice, and then it stays by itself, so nobody's stuck there."""
        for every, over in ((20, 0), (0, 2)):
            seen = []

            def story(game):
                again = game.once_more

                def count():
                    seen.append(1)
                    yield from again()
                game.once_more = count
                yield from game.at_the_pole()
                game.done = True
            game = begin(4, story)
            for k in range(60 * 60):
                if getattr(game, "done", False):
                    break
                step(game, e=[pump.press("right")] if every and k % every == 0 else [])
            self.assertTrue(game.done)
            self.assertEqual(over, len(seen))

    def test_after_105_somebody_else_has_to_throw(self):
        """One good swing wins it, and three misses are second in the whole state."""
        for swings, says in ((True, "4 to 3, you win state!"), (False, "Second in the state")):
            def story(game):
                game.first = False
                yield from game.rally()
                yield from game.he_goes()
                yield from game.somebody_else()
            game = begin(4, story)
            for _ in range(60 * 90):
                if game.over:
                    break
                p = game.pitch
                now = swings and game.part == "bat" and p and not p.over and p.left < 0
                step(game, e=[pump.press("up")] if now else [pump.press("space")] if game.part == "plate" else [])
            self.assertTrue(game.over)
            self.assertIn(says, str(game.__dict__))

    def test_whoever_never_jumps_gets_home_too(self):
        def story(game):
            yield from game.home_plate()
        game = begin(4, story)
        until(game, lambda: game.over, 30)


if __name__ == "__main__":
    unittest.main()
