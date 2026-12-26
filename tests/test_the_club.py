"""Fix the game: every bug starts out broken, every one can be fixed, and a year of it can be finished."""
import random
import unittest

from tests import pump
from tests.pump import press


class Fixer:
    """Breaks each bug first with everything in `wrong`, then puts in the right values, then plays.

    look is how often he looks where the ducks are, in seconds, and clicks makes him play with the mouse.
    """

    def __init__(self, wrong=(), right=None, look=0, clicks=False):
        self.wrong = wrong
        self.right = right
        self.look = look
        self.clicks = clicks
        self.next = 0
        self.at = None
        self.list = []
        self.looked = 0
        self.up = False

    def __call__(self, game):
        screen = game.screen
        if screen and screen.drives:
            return self.play(game, screen)
        if not game.bug:
            return [press("space")]
        if game.time < self.next:
            return
        if self.at is not game.bug:
            self.at = game.bug
            first = [v for name, start, values in game.bug.holes for v in values] if self.wrong == "all" else self.wrong
            self.list = [[v] for v in first if len(game.bug.holes) == 1 and v in game.bug.holes[0][2]] + [self.right[game.bug.report]]
        if self.list:
            for i, value in enumerate(self.list.pop(0)):
                game.hole = i
                game.put(value)
            self.next = game.time + 2.2

    def play(self, game, screen):
        me = screen.thor
        if game.time < self.looked:
            return [press("up")] if self.up and not self.look else None
        self.looked = game.time + self.look
        there = [screen.beetle] if screen.beetle else sorted(screen.loose, key=lambda d: abs(d.x - me.x) + 2 * abs(d.z - me.z))
        if not there:
            return
        it = there[0]
        if self.clicks:
            return [["click", it.x, self.floor - it.z - 10, []]]
        far = it.x - me.x
        game.arrows = (0 if abs(far) < 6 else 1 if far > 0 else -1, 0)
        self.up = not screen.beetle and (it.z > me.z + 12 or screen.wall(me.x + far / max(1, abs(far)) * 6, far))
        if self.up:
            return [press("up")]

    floor = 226


RIGHT = {
    1: [[3], [8], [6], [3], ["duck"]],
    2: [[32], [32], [2, 3], [300], ["b"]],
    3: [[">="], [300], ['"green"'], [2], ["-="]],
    4: [[3, 8, 3, "duck"], [3, 7, 3, 10], [3, 8, 3, "duck", ">="]],
}


class FixTheGame(unittest.TestCase):
    def setUp(self):
        pump.load("atc")
        import bugs
        import fix
        import screen
        self.bugs = bugs
        self.fix = fix
        self.screen = screen
        random.seed(5)

    def right(self, year):
        return {bug.report: values for bug, values in zip(self.bugs.BUGS[year], RIGHT[year])}

    def test_every_year_can_be_fixed_and_played(self):
        for year in RIGHT:
            with self.subTest(year=year):
                random.seed(5)
                game = pump.play(self.fix.FixTheGame(year), Fixer(right=self.right(year)))
                self.assertGreaterEqual(game.stars, 2)
                self.assertEqual(game.fixed, len(self.bugs.BUGS[year]))
                self.assertLess(game.time, 150)

    def test_the_mouse_is_enough_for_the_whole_game(self):
        for year in RIGHT:
            with self.subTest(year=year):
                random.seed(5)
                game = pump.play(self.fix.FixTheGame(year), Fixer(right=self.right(year), look=0.5, clicks=True))
                self.assertGreaterEqual(game.stars, 2)

    def test_somebody_who_tries_everything_hears_a_new_thing_every_time(self):
        for year in (1, 2, 3):
            with self.subTest(year=year):
                game = pump.play(self.fix.FixTheGame(year), Fixer(wrong="all", right=self.right(year)), most=900)
                self.assertGreaterEqual(len(game.found), 5, game.found)
                self.assertEqual(len(game.found), len(set(game.found)))

    def test_nothing_is_fixed_before_he_touches_it(self):
        for year in RIGHT:
            for bug in self.bugs.BUGS[year]:
                with self.subTest(bug=bug.report):
                    won, found = self.run_bug(year, bug, [start for name, start, values in bug.holes])
                    self.assertFalse(won)
                    self.assertTrue(found)

    def test_somebody_explains_whatever_he_fixed_it_with(self):
        for year in RIGHT:
            for bug in self.bugs.BUGS[year]:
                for value in bug.holes[0][2]:
                    with self.subTest(bug=bug.report, value=value):
                        said = bug.lesson([value] + [start for name, start, values in bug.holes[1:]])
                        self.assertNotIn("%s", said)
                        if isinstance(bug.learned, dict):
                            self.assertTrue(said.startswith(value + " "))

    def test_a_wrong_value_always_says_what_went_wrong(self):
        for year in (1, 2, 3):
            for bug in self.bugs.BUGS[year]:
                if len(bug.holes) > 1:
                    continue
                for value in bug.holes[0][2]:
                    with self.subTest(bug=bug.report, value=value):
                        won, found = self.run_bug(year, bug, [value])
                        self.assertTrue(won or found)

    def test_the_year_four_programs_need_every_line_fixed(self):
        for bug, right in zip(self.bugs.BUGS[4], RIGHT[4]):
            for i, (name, start, values) in enumerate(bug.holes):
                if start == right[i]:
                    continue
                with self.subTest(bug=bug.report, left=name):
                    won, found = self.run_bug(4, bug, right[:i] + [start] + right[i + 1:])
                    self.assertFalse(won)

    def test_somebody_who_runs_after_the_bug_catches_it(self):
        for year in RIGHT:
            with self.subTest(year=year):
                caught = []

                class Watched(self.fix.FixTheGame):
                    def touched_bug(self, beetle, times):
                        caught.append(times)

                pump.play(Watched(year), Fixer(right=self.right(year), look=0.6))
                self.assertEqual(caught[-1:], [self.fix.TOUCHES[year]])

    def test_typing_a_number_works_too(self):
        game = pump.begin(self.fix.FixTheGame(1))
        self.until(game, lambda: game.bug)
        self.step(game, [press("7")])
        self.assertEqual(game.values, [7])
        self.until(game, lambda: game.fixed)

    def test_everything_he_would_try_first_changes_the_number(self):
        for how in (press("up"), press("right"), press("space"), "the key on the desk", "the number"):
            with self.subTest(how=how):
                game = pump.begin(self.fix.FixTheGame(1))
                self.until(game, lambda: game.bug)
                event = pump.tap(game.more) if how == "the key on the desk" else ["click", 530, 80, []] if how == "the number" else how
                self.step(game, [event])
                self.assertEqual(game.values, [-1])
        self.step(game, [press("left")])
        self.assertEqual(game.values, [-2])

    def test_a_click_on_a_line_picks_that_line(self):
        game = pump.begin(self.fix.FixTheGame(4))
        self.until(game, lambda: game.bug)
        # thor.speed, thor.jump_power, gravity, and the last line
        for y, hole in ((79, 0), (90, 1), (101, 2), (139, 3)):
            game.pick(0 if hole else 1)
            self.step(game, [["click", 520, y, []]])
            self.assertEqual(game.hole, hole)
        self.step(game, [press("right")])
        self.assertEqual(game.hole, 0)

    def test_a_bigger_jump_shows_right_away(self):
        game = pump.begin(self.fix.FixTheGame(1))
        self.until(game, lambda: game.bug)
        game.put(3)
        self.until(game, lambda: game.fixed)
        self.step(game, [press("space")])
        self.until(game, lambda: game.bug)
        high = {}
        for jump in (3, 5):
            game.put(jump)
            thor = game.screen.thor
            high[jump] = 0
            for _ in range(20):
                self.step(game)
                high[jump] = max(high[jump], thor.z)
            self.until(game, lambda: game.screen.stands)
        self.assertGreater(high[5], high[3] + 8)

    def test_nobody_talks_about_a_mistake_he_didnt_make(self):
        game = pump.begin(self.fix.FixTheGame(1))
        while game.time < 8:
            self.step(game)
        self.assertEqual(game.found, [])

    # ---- moving the game on by hand

    def run_bug(self, year, bug, values, seconds=9):
        found = []

        class Watched(self.fix.FixTheGame):
            def broke(self, text):
                found.append(text)

            def say_bug(self):
                pass

        copy = self.bugs.Bug(bug.report, bug.room, bug.code,
                             [(name, value, all_of_them) for (name, start, all_of_them), value in zip(bug.holes, values)],
                             "", "", bug.keeps, **bug.more)
        self.bugs.BUGS[9] = [copy]
        self.fix.DUCKS[9] = (99, 100)
        self.fix.TOUCHES[9] = 3
        self.fix.HINT[9] = 99
        game = pump.begin(Watched(9))
        for _ in range(int(seconds * 60)):
            self.step(game)
            if game.fixed or (game.screen and game.screen.won):
                return True, found
            if found and game.time > 4 and len(bug.holes) == 1:
                break
        return False, found

    def step(self, game, events=()):
        pump.minigame._step(game, {"h": (), "m": game.arrows, "p": None, "e": events, "n": 1})

    def until(self, game, test, most=30):
        while not test():
            self.step(game)
            self.assertLess(game.time, most)


class TheIsland(unittest.TestCase):
    def setUp(self):
        pump.load("atc")

    def test_the_president_is_the_only_person_there_and_the_medals_can_be_read(self):
        self.assertEqual({h for h in pump.handlers() if h.startswith("talk:")}, {"talk:host", "talk:trophies"})
        self.assertTrue(pump.only(pump.run("talk:trophies"), "say"))

    def test_finishing_it_gives_the_badge_and_says_how_to_join(self):
        seen = pump.run("talk:host", pump.answering(stars=2))
        self.assertEqual([(a["stars"], a["sticker"]) for a in pump.only(seen, "award")], [(2, "atc-bugs")])
        self.assertIn("305", " ".join(s["text"] for s in pump.only(seen, "say")))


if __name__ == "__main__":
    unittest.main()
