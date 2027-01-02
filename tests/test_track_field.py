"""The track meet: every year can be won, it's always close, and a miss always costs something.

Whether a person can win it, and that nobody can without looking, is in test_lazy.py.
"""
import random
import unittest

from tests import pump
from tests.pump import press


class Runner:
    """Presses as everything reaches the box, late seconds late, and lets go of the long jump at the farthest. It leaves out the kinds in skips."""

    def __init__(self, meet, late=0.0, skips=()):
        self.meet = meet
        self.late = late
        self.skips = skips
        self.arch = None

    def __call__(self, game):
        if game.holding:
            if getattr(game, "angle", 0) >= 42:
                game.holding = ()
            return
        if game.doing == "set":
            return
        if game.stopped is not None:
            return self.press(game, game.notes[0][1]) if game.time - game.stopped > 0.3 + self.late else None
        if game.kicking:
            return [press("space")] if int(game.time * 60) % 12 == 0 else None
        if game.doing == "run":
            if game.v == 0:
                return [press("space")]
            if game.notes:
                x, kind = game.notes[0]
                if kind not in self.skips and (x - game.thor.x) / game.v + self.meet.LATE <= -self.late + 0.008:
                    return self.press(game, kind)
            return
        if "high" in game.thor.picture:
            self.arch = self.arch or game.time + 0.55
            if game.time >= self.arch > 0:
                self.arch = -1
                return [press("space")]
            return
        self.arch = None
        if int(game.time * 60) % 30 == 0:
            return [press("space")]

    def press(self, game, kind):
        if kind == "hold":
            game.holding = ("space",)
        return [press("space")]


class TheMeet(unittest.TestCase):
    def setUp(self):
        pump.load("track-field")
        import marks
        import meet
        self.meet = meet
        self.marks = marks
        random.seed(3)

    def play(self, level=1, bot=None):
        return pump.play(self.meet.Meet(level), bot or Runner(self.meet))

    def test_somebody_who_stays_in_step_wins_every_year(self):
        for level in (1, 2, 3, 4):
            with self.subTest(year=level):
                game = self.play(level)
                self.assertEqual(game.stars, 3)
                self.assertGreater(game.time, 70)
                self.assertLess(game.time, 140)

    def test_doing_nothing_still_gets_him_to_the_end_but_not_a_star(self):
        for level in (1, 2, 3, 4):
            game = self.play(level, lambda g: None)
            self.assertEqual(game.stars, 0)
            self.assertGreater(game.theirs, game.score)
            self.assertEqual(game._end["lines"][-1], "You didn't press anything the whole meet.")

    def test_the_warm_up_is_short_for_somebody_who_gets_it(self):
        game = pump.begin(self.meet.Meet(1))
        self.assertEqual(self.warm_up(game, Runner(self.meet)), "race")
        self.assertLess(game.time, 8)

    def test_somebody_who_has_done_it_before_can_skip_it_or_never_sees_it(self):
        game = pump.begin(self.meet.Meet(1))
        self.assertEqual(self.warm_up(game, lambda g: [press("enter")] if g.time > 1 else None), "race")
        self.assertLess(game.time, 1.2)
        for level, records in ((1, {"100 meters": 12.5}), (2, {})):
            again = self.meet.Meet(level)
            again.records = records
            pump.begin(again)
            for n in range(60):
                self.step(again)
            self.assertFalse(again.warming)

    def test_only_the_first_hurdle_waits_for_him(self):
        self.only("hurdle_race")
        game = self.meet.Meet(1)
        stops = []
        stop_for = game.stop_for
        game.stop_for = lambda note: (stops.append(note[1]), stop_for(note))
        pump.play(game, lambda g: None)
        self.assertEqual(stops, ["paw", "paw", "jump"])

    def test_whatever_waits_for_him_says_what_to_press_the_whole_time(self):
        for level, event, words in ((1, "hurdle_race", "to jump"), (2, "relay_heat", "to pass the baton"), (2, "triple_jump", "to jump"), (3, "high_jump", "to jump")):
            with self.subTest(event=event):
                self.setUp()
                self.only(event, level)
                game = self.meet.Meet(level)
                said = set()
                def nobody(game):
                    if game.stopped is not None:
                        said.add(game.told[0])
                pump.play(game, nobody)
                self.assertEqual(said - {("Press", "key")}, {("Press", "key", words)})

    def test_the_first_long_jump_goes_by_itself_if_he_never_presses(self):
        self.only("long_jump")
        self.assertGreater(self.play(1, lambda g: None).records["long jump"], 60)

    def test_the_wrong_keys_hammering_and_pressing_late_all_get_him_through_every_year(self):
        def lost(game):
            # any old key, about twice a second
            return [press(random.choice("qpla"))] if random.random() < 1 / 30 else None
        def masher(game):
            return [press("space")] if int(game.time * 60) % 8 == 0 else None
        slow = Runner(self.meet, late=0.25)
        def late(game):
            # everything has just gone by when he presses
            return [press("space")] if 0 < game.time - game.passed < 0.02 else slow(game)
        for level, bot in ((1, lost), (2, masher), (2, late), (3, lost), (4, late)):
            with self.subTest(year=level, bot=bot.__name__):
                self.assertLess(self.play(level, bot).time, 240)

    def test_hammering_the_key_is_slower_than_keeping_time(self):
        def masher(game):
            n = int(game.time * 60)
            if n % 4 == 0 and game.doing != "set":
                return [press("space")]
        self.assertGreater(self.dash(masher), self.dash(Runner(self.meet)) + 1.5)

    def test_hammering_the_key_never_gets_a_star(self):
        def masher(game):
            if int(game.time * 60) % 7 == 0 and game.doing != "set":
                return [press("space")]
        for level in (1, 2, 3, 4):
            for lost in (0, 2):
                with self.subTest(year=level, lost=lost):
                    self.setUp()
                    game = self.meet.Meet(level)
                    game._easier(lost)
                    pump.play(game, masher)
                    self.assertEqual(game.stars, 0)

    def test_a_press_now_and_then_never_gets_a_star(self):
        for level in (1, 2, 3, 4):
            with self.subTest(year=level):
                self.setUp()
                game = self.play(level, lambda g: [press("space")] if int(g.time * 60) % 180 == 0 and g.doing != "set" else None)
                self.assertEqual(game.stars, 0)

    def test_close_counts_but_a_step_on_time_is_faster(self):
        game = pump.begin(self.meet.Meet(3))
        got = []
        for off in (0, 0.27):
            game.set_off([(1000, "paw"), (1200, "paw")])
            game.lesson.clear()
            game.go()
            game.v = 220
            game.thor.x = 1000 - (off - self.meet.LATE) * 220
            game.step_on()
            got.append(game.v)
            self.assertEqual(len(game.notes), 1)
        self.assertGreater(got[0], got[1])
        self.assertGreater(got[1], 220)

    def test_after_a_lost_round_everything_waits_for_him_once_more(self):
        game = self.meet.Meet(3)
        game.records.update({"100 meters": 12, "high jump": 60, "110 meter hurdles": 15})
        game._easier(1)
        pump.begin(game)
        self.assertTrue(game.lesson["paw"] and game.lesson["jump"])

    def test_a_key_shows_him_when_to_jump(self):
        self.only("hurdle_race")
        runner = Runner(self.meet)
        said = set()
        def watch(game):
            if game.doing == "run" and game.tip.text:
                said.add((game.tip.text, game.tip.now))
            return runner(game)
        self.play(1, watch)
        self.assertTrue({("[space] Jump", True), ("[space] Jump", False)} <= said)

    def test_being_a_little_late_costs_a_little(self):
        on_time = self.dash(Runner(self.meet))
        a_bit = self.dash(Runner(self.meet, late=0.1))
        self.assertGreater(a_bit, on_time + 0.3)
        self.assertLess(a_bit, on_time + 4)

    def test_leaving_early_is_a_false_start(self):
        game = pump.begin(self.meet.Meet(2))
        self.until(game, lambda: game.doing == "set")
        self.step(game, [press("space")])
        self.step(game)
        self.assertIsNone(game.doing)
        self.until(game, lambda: game.doing == "run")

    def test_the_second_false_start_puts_him_out_of_the_race_but_never_out_of_the_heat(self):
        def early(game):
            return [press("space")] if game.doing == "set" else None
        self.only("dash", 2)
        game = self.play(2, early)
        self.assertEqual((game.score, game.records), (3, {}))
        self.setUp()
        self.only("relay_heat", 2)
        self.assertLess(self.play(2, early).time, 90)

    def test_a_press_that_counted_always_gets_him_over_the_hurdle(self):
        for late in (-0.12, 0, 0.1, 0.13):
            with self.subTest(late=late):
                self.setUp()
                self.only("hurdle_race")
                game = self.meet.Meet(1)
                pump.play(game, Runner(self.meet, late=late))
                self.assertEqual(game.knocked, game.missed)

    def test_somebody_who_is_slower_still_has_a_race(self):
        """They look at him, so he never loses by more than a second when he tries."""
        for level, event in ((1, "dash"), (2, "relay_final"), (3, "sprint_final"), (4, "hurdle_race")):
            for late in (0, 0.12):
                with self.subTest(year=level, event=event, late=late):
                    self.setUp()
                    self.only(event, level)
                    game = self.meet.Meet(level)
                    seen = []
                    places = game.places
                    game.places = lambda name, mark, others, *more: (seen.append(mark - min(others)), places(name, mark, others, *more))[1]
                    pump.play(game, Runner(self.meet, late=late))
                    self.assertLess(seen[0], 1)
                    self.assertGreater(seen[0], -3.7)

    def test_they_let_up_when_he_loses_and_try_harder_when_he_wins_easily(self):
        game = pump.begin(self.meet.Meet(1))
        slow = game.pack(0)()[1]
        game.learn(3, 2)
        self.assertLess(game.pack(0)()[1], slow)
        for n in range(9):
            game.learn(0, 2)
        self.assertGreater(game.pack(0)()[2], self.marks.FASTEST[1])

    def test_it_is_never_dark_while_he_runs(self):
        for level in (2, 3):
            runner = Runner(self.meet)
            def watch(game):
                if game.doing == "run" and game.v:
                    self.assertEqual([a for a in game._all if isinstance(a, self.meet.Box) and a.layer == "screen" and a.alpha > 0.1], [])
                return runner(game)
            self.play(level, watch)

    def test_the_cat_gives_the_baton_back_whatever_he_does(self):
        for bot in (Runner(self.meet), lambda g: None):
            self.setUp()
            self.only("cat_chase", 2)
            game = self.play(2, bot)
            self.assertIsNone(game.cat.baton)
            self.assertLess(game.time, 60)

    def test_a_hurdle_nobody_jumps_falls_over_and_slows_him_down(self):
        self.only("hurdle_race")
        clean = self.play(1).records["110 meter hurdles"]
        self.setUp()
        self.only("hurdle_race")
        game = self.meet.Meet(1)
        hits = []
        knock = game.knock
        game.knock = lambda stand: (hits.append(stand), knock(stand))
        game.records["110 meter hurdles"] = 99
        pump.play(game, Runner(self.meet, skips=("jump",)))
        self.assertEqual(len(hits), 10)
        self.assertGreater(game.records["110 meter hurdles"], clean + 2)

    def test_running_past_the_board_is_a_foul(self):
        self.only("long_jump")
        game = self.meet.Meet(1)
        game.records["long jump"] = 1
        pump.play(game, Runner(self.meet, skips=("hold",)))
        self.assertEqual(game.records["long jump"], 1)
        self.assertEqual((game.score, game.theirs), (3, 6))

    def test_somebody_who_only_clicks_can_do_the_long_jump(self):
        self.only("long_jump")

        def clicker(game):
            # he holds the button down for the jump and only clicks for the rest of it
            hold = game.took_off is not None and getattr(game, "angle", 0) < 42
            clicker.mouse = (300, 200, hold)
            return [["click", 300, 200, []]] if (runner(game) or game.holding and not hold) else None
        runner = Runner(self.meet)
        self.assertGreater(self.play(1, clicker).records["long jump"], 150)

    def test_the_bar_goes_up_until_he_misses_three_times(self):
        self.only("high_jump", 3)
        game = self.meet.Meet(4)
        self.marks.EVENTS[4] = ("high_jump",)
        pump.play(game, Runner(self.meet, skips=("jump",)))
        self.assertLess(game.records["high jump"], self.marks.HIGH_JUMP[4][1] + 2)
        self.setUp()
        self.only("high_jump", 3)
        self.assertGreater(self.play(3).records["high jump"], max(self.marks.HIGH_JUMP[3]))

    def after(self, mark, others, tries=20):
        """The high jump is over and everybody has these heights."""
        game = pump.begin(self.meet.Meet(3))
        game.tries, game.seconds = tries, 10
        game.said, call = [], game.call
        game.call = lambda *words: (game.said.append(words), call(*words))
        list(zip(range(40), game.places("High jump", mark, others, False)))
        return game

    def test_as_high_as_the_teammate_is_still_his_own_place(self):
        # the order is a visitor, the teammate and the other visitor
        for mark, others, stars, points in ((67, (64, 67, 54), [1, 2], 5), (58, (66, 58, 54), [1], 3), (55, (66, 55, 60), [1], 1)):
            game = self.after(mark, others)
            self.assertEqual((game._done, game.mine), (stars, points))

    def test_a_place_he_hardly_pressed_for_says_why_there_is_no_star(self):
        game = self.after(58, (66, 58, 54), tries=0)
        self.assertEqual((game._done, game.mine, game.owed), ([], 0, 3))
        self.assertIn("every paw", str(game.said))

    def test_the_third_star_is_for_first_place_in_every_event(self):
        self.assertTrue(self.after(69, (66, 58, 54)).won_all)
        lost = self.after(64, (66, 58, 54))
        self.assertFalse(lost.won_all)
        self.assertIn(3, lost._missed)

    def test_dropping_the_baton_costs_the_relay(self):
        self.only("relay_final", 2)
        clean = self.play(2)
        self.assertEqual((clean.score, clean.theirs), (5, 0))
        self.setUp()
        self.only("relay_final", 2)
        dropped = self.meet.Meet(2)
        dropped.records["4 by 100 relay"] = 99
        pump.play(dropped, Runner(self.meet, skips=("baton",)))
        self.assertGreater(dropped.records["4 by 100 relay"], clean.records["4 by 100 relay"] + 1.5)

    def test_his_bests_are_carried_over_and_only_get_better(self):
        game = self.meet.Meet(1)
        game.records = {"100 meters": 10.1, "long jump": 120}
        pump.play(game, Runner(self.meet))
        self.assertEqual(game.records["100 meters"], 10.1)
        self.assertGreater(game.records["long jump"], 120)

    def test_nothing_is_left_lying_around_after_an_event(self):
        game = self.play(2)
        # the ones on the podium, the cat, and what's always there
        self.assertLess(len(game._all), 20)

    # ---- moving the game on by hand

    def only(self, event, level=1):
        self.marks.EVENTS[level] = (event,)

    def dash(self, bot):
        self.setUp()
        self.only("dash")
        return self.play(1, bot).records["100 meters"]

    def warm_up(self, game, bot):
        self.step(game)
        self.assertTrue(game.warming)
        while game.warming:
            self.step(game, bot(game) or ())
            self.assertLess(game.time, 60)
        return "race"

    def step(self, game, events=()):
        pump.minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": events, "n": 1})

    def until(self, game, test, most=30):
        while not test():
            self.step(game)
            self.assertLess(game.time, most)


class TheIsland(unittest.TestCase):
    def setUp(self):
        pump.load("track-field")

    def test_coach_wilson_gives_the_stars_every_year(self):
        for taken in range(4):
            seen = pump.run("talk:host", pump.answering(rank={"taken": taken, "picked": True}))
            self.assertEqual(pump.only(seen, "award")[0]["stars"], 3)

    def test_nobody_here_says_what_the_report_card_says(self):
        said = lambda seen: " ".join(s["text"] for s in pump.only(seen, "say"))
        board = said(pump.run("talk:the_board", pump.answering()))
        coach = said(pump.run("talk:host", pump.answering(rank={"taken": 0, "picked": True})))
        self.assertIn("varsity and JV", board)
        self.assertNotIn("cut", board + coach)


if __name__ == "__main__":
    unittest.main()
