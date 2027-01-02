"""The computer science club's game: every bug can be fixed, hitting all the keys fixes nothing, and the screen says which key comes next."""
import os
import random
import unittest

import minigame
from tests import pump

# one thing that fixes each bug
RIGHT = {
    1: [[3], [8], [6], [3], ["duck"]],
    2: [[32], [32], [2, 3], [300], ["b"]],
    3: [[">="], [300], ['"green"'], [2], ["-="]],
    4: [[3, 8, 3, "duck"], [3, 7, 3, 10], [3, 8, 3, "duck", ">="]],
}


def begin(year, lost=0, alone=False):
    random.seed(3)
    pump.load("atc", next(r for r in pump.ROOTS if os.path.isdir(os.path.join(r, "atc"))))
    from fix import FixTheGame
    game = FixTheGame(year)
    game._easier(lost)
    if alone:
        game.play = lambda: iter((999,))
    pump.begin(game)
    return game


def wait(game, seconds):
    for step in range(round(seconds * 60)):
        minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1})


def until(game, test, seconds=12):
    for step in range(round(seconds * 60)):
        if test():
            return True
        wait(game, 1 / 60)
    return bool(test())


def at_bug(year, n):
    """The game with this year's bug n on the screen."""
    game = begin(year, alone=True)
    wait(game, 0.1)
    from bugs import BUGS
    game.fixed = n
    game.run(game.fix(BUGS[year][n]))
    wait(game, 0.1)
    return game


class FixTheGame(unittest.TestCase):
    def test_every_bug_can_be_fixed_and_none_of_them_fixes_itself(self):
        for year, bugs in RIGHT.items():
            for n, right in enumerate(bugs):
                with self.subTest(year=year, bug=n):
                    self.assertFalse(until(at_bug(year, n), lambda: False, 9))
                    game = at_bug(year, n)
                    self.assertFalse(game.screen.won)
                    for i, value in enumerate(right):
                        game.hole = i
                        game.put(value)
                    self.assertTrue(until(game, lambda: game.fixed == n + 1))

    def test_the_blocks_go_over_all_of_the_water(self):
        game = at_bug(2, 1)
        game.put(24)
        self.assertFalse(until(game, lambda: game.fixed == 2, 6))
        game.put(32)
        self.assertTrue(until(game, lambda: game.fixed == 2))

    def test_hitting_all_the_keys_fixes_nothing(self):
        game = at_bug(1, 0)
        for i in range(300):
            game.press(random.choice(("up", "down", "left", "right", "space")))
            wait(game, 0.12)
        self.assertTrue(game.jammed)
        self.assertEqual(game.fixed, 0)
        wait(game, 1.5)
        self.assertFalse(game.jammed)
        have = game.values[0]
        game.press("up")
        self.assertEqual(game.values[0], have + 1)

    def test_one_key_very_fast_is_fine(self):
        game = at_bug(1, 1)
        for i in range(8):
            game.press("up")
            wait(game, 0.1)
        self.assertFalse(game.jammed)
        self.assertEqual(game.values[0], 12)

    def test_it_says_which_line_is_still_wrong(self):
        game = at_bug(4, 0)
        said = []
        game.tell = lambda text, seconds=0: said.append(text)
        wait(game, 30)
        self.assertIn("Look at thor.jump_power.", said)

    def test_somebody_who_lost_gets_help_sooner(self):
        firsts = []
        for lost in (0, 2):
            game = begin(1, lost)
            hint = game.bug.hint if game.bug else "Try a number like 3."
            firsts.append(0)
            while not any(hint in str(one.bubble) for one in game.club) and firsts[-1] < 30:
                wait(game, 0.5)
                firsts[-1] += 0.5
        self.assertLess(firsts[1], firsts[0])

    def test_the_fourth_head_is_quiet_when_it_sits_under_a_key(self):
        game = at_bug(4, 2)
        game.screen.thor.x = 290
        game.tell("There are 4 bugs in this one.")
        self.assertIsNone(game.club[3].bubble)
        self.assertTrue(any(one.bubble for one in game.club[:3]))

    def test_nobody_talks_over_the_water(self):
        for year, n in ((1, 2), (2, 0), (2, 1), (4, 1)):
            game = at_bug(year, n)
            game.tell("He fell in the water.")
            self.assertEqual(game.note.text, "He fell in the water.")
            self.assertFalse(any(one.bubble for one in game.club))

    def test_the_old_report_goes_away_but_a_hint_stays(self):
        game = at_bug(1, 1)
        self.assertTrue(any(one.bubble for one in game.club))
        game.press("up")
        self.assertFalse(any(one.bubble for one in game.club))
        game = at_bug(1, 1)
        game.tell(game.bug.hint)
        game.press("up")
        self.assertTrue(any(one.bubble for one in game.club))

    def test_only_years_with_two_lines_say_how_to_pick_one(self):
        from bugs import BUGS
        for year in (1, 2, 3, 4):
            many = any(len(bug.holes) > 1 for bug in BUGS[year])
            self.assertEqual(any("pick another line" in does for key, does in begin(year).controls), many)

    def test_the_arrow_lets_him_read_the_count(self):
        game = begin(1, alone=True)
        game.kept["speed"] = 4
        game.run(game.chase())
        self.assertTrue(until(game, lambda: game.screen and game.screen.beetle))
        beetle = game.screen.beetle
        self.assertIs(game._aimed, beetle)
        game.screen.touched = 1
        game.touched_bug(beetle, 1)
        self.assertIsNone(game._aimed)
        wait(game, 1.5)
        self.assertIs(game._aimed, beetle)

    def test_no_duck_stands_in_a_narrow_hole(self):
        game = begin(2, alone=True)
        game.run(game.play_it())
        wait(game, 0.1)
        screen = game.screen
        self.assertTrue(screen.narrow(292))
        self.assertFalse(screen.narrow(68))
        for i in range(40):
            screen.loose = []
            game.new_duck()
            self.assertFalse(screen.narrow(screen.loose[0].x))

    def test_the_mouse_reaches_a_duck_from_further_away(self):
        game = begin(1, alone=True)
        game.run(game.play_it())
        wait(game, 0.1)
        self.assertEqual(game.screen.reach, 18)
        game.click(300, 150, None)
        wait(game, 0.1)
        self.assertEqual(game.screen.reach, 30)


if __name__ == "__main__":
    unittest.main()
