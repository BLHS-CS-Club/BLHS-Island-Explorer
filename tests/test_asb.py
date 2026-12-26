"""ASB. tests/plays/asb.py plays all four years, and tests/test_lazy.py says who may win them."""
import os
import unittest

import minigame
from tests import pump
from tools import manifest

ISLE = next(os.path.join(r, "asb") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "asb")))


def new(year):
    pump.load("asb")
    return pump.begin(__import__("island").tonight(year))


def step(game, seconds, keys=(), mouse=None, press=()):
    """Lets that much time go by. press is what gets pressed right at the start."""
    for i in range(int(seconds * 60)):
        minigame._step(game, {"h": keys, "m": (("right" in keys) - ("left" in keys), ("down" in keys) - ("up" in keys)),
                              "p": mouse, "e": [["press", key] for key in press] if i == 0 else [], "n": 1})


class Asb(unittest.TestCase):
    def test_the_clock_waits_until_somebody_does_something(self):
        for year in (1, 2, 3, 4):
            game = new(year)
            step(game, 40)
            self.assertFalse(game.over)
            self.assertIsNone(game.clock)
            self.assertEqual(0, game.camera)

    def test_a_short_press_is_one_shirt_and_a_long_one_is_nine(self):
        for seconds, many in ((0.05, 1), (0.4, 5), (0.75, 9)):
            game = new(1)
            game.row, game.seat = 2, 5
            step(game, seconds, ("space",), press=("space",))
            step(game, 0.4)
            self.assertEqual(many, len([who for who in game.crowd if who.loud]))

    def test_the_clap_gets_somebody_up_who_sits_next_to_three_loud_ones(self):
        game = new(1)
        three = [game.sits[at] for at in ((0, 4), (0, 5), (1, 4))]
        for who in three:
            game.stand(who)
        game.clap()
        self.assertTrue(game.sits[1, 5].loud)
        # and somebody who's alone sits down again, but not in the section he begins with
        game = new(1)
        game.stand(game.sits[4, 5])
        game.clap()
        self.assertTrue(game.sits[4, 5].loud)
        game.stand(game.sits[4, 14])
        game.clap()
        self.assertFalse(game.sits[4, 14].loud)

    def test_every_word_has_four_letters_and_they_can_all_be_shown(self):
        pump.load("asb")
        year = __import__("assembly")
        for word in year.WORDS:
            self.assertEqual(4, len(word))
            for letter in word:
                rows = year.LETTERS[letter].split()
                self.assertEqual([3] * 5, [len(row) for row in rows], letter)

    def test_nobody_gets_lost_in_the_parade(self):
        """Whoever joins walks along or is counted, and whoever stays behind isn't in it anymore."""
        game = new(2)
        many = game.many
        one = [group for group in game.groups if group.waves][0]
        game.come_along(one)
        self.assertEqual(many + len(one.who), game.many)
        self.assertEqual(game.many, len(game.crowd))
        game.lose(game.crowd[-1], "Aww!")
        self.assertEqual(game.many, len(game.crowd))

    def test_the_street_is_never_blocked(self):
        """The first rows have small groups who come along with anybody, and after that there's a way through every row."""
        parade = __import__("parade")
        for n in range(6):
            game = new(2)
            early = [one for one in game.groups if one.waves and len(one.who) < 4]
            self.assertGreaterEqual(len(early), 2)
            while game.row < 44:
                n, was = game.row, game.groups[:]
                game.next_row()
                new_ones = [one for one in game.groups if one not in was]
                self.assertLess(len([one for one in new_ones if not one.waves]), 3)
                self.assertTrue(n in (parade.DONUTS + 1, parade.DONUTS + 2) or not new_ones or [one for one in new_ones if one.waves])
                self.assertFalse([one for one in new_ones if len(one.who) * 5 > game.goals[2]])

    def test_everybody_goes_the_way_thor_went(self):
        """Whoever walks behind him goes around a dog in the same place he did."""
        game = new(2)
        game.me.x, game.me.y = 600, 180
        for i in range(60):
            game.walk(game.me, 0.05)
            game.me.x += 4
        game.me.y = 280
        game.walk(game.me, 0.05)
        self.assertEqual(180, game.path[int(game.me.x - 80) // 8])
        self.assertEqual(280, game.path[int(game.me.x) // 8])

    def test_whoever_gets_through_the_gate_ends_up_on_the_field(self):
        game = new(2)
        step(game, 0.1)
        game.run(game.stadium())
        step(game, 0.1)
        gate = __import__("parade").GATE
        for who in game.crowd[:]:
            who.x = gate + 4
            game.go_in(who)
        step(game, 0.9)
        self.assertTrue(game.home)
        step(game, 4)
        self.assertTrue(game.over)
        self.assertEqual(3, game.score)
        self.assertTrue(all(who.x > gate and who.face == "south" for who in game.there))

    def test_one_shirt_stays_on_the_scoreboard(self):
        """The host talks about it after the game."""
        game = new(1)
        step(game, 0.5, press=("space",))
        for who in game.crowd:
            game.stand(who)
        game.count()
        self.assertEqual(4, game.done)
        step(game, 5)
        self.assertEqual(1, game.word)
        shirts = [one for one in game._all if one.picture == "shirt" and one.y < 60]
        self.assertEqual(1, len(shirts))

    def test_everybody_scoots_over_and_nobody_sits_on_somebody(self):
        game = new(3)
        for shot in range(40):
            if not game.room():
                game.row = min(range(5), key=game.taken)
            step(game, 0.1)
            step(game, 0.6, press=("space",))
            for row in game.rows:
                seats = [who.seat for who in row]
                self.assertEqual(sorted(set(seats)), seats)
                self.assertTrue(all(0 <= seat < 15 for seat in seats))

    def test_friends_who_fit_in_nowhere_anymore_get_fewer_and_that_costs_nothing(self):
        """A tuba in the middle cuts a row in two, and then two free seats aren't next to each other."""
        game = new(3)
        step(game, 0.1)
        extra = [who for row in game.rows for who in row]
        for row in range(5):
            game.rows[row] = [game.sit(extra[0], seat) for seat in range(6)] + [game.sit(minigame.Actor("boy-knit-hat", 0, 0), 7, 2)] + [game.sit(extra[0], seat) for seat in range(9, 14)]
        self.assertEqual(1, game.widest())
        game.score = 60
        many = sum(len(group.who) for group in game.line[1:])
        game.next_one()
        self.assertEqual(1, game.line[0].seats)
        self.assertEqual(60, game.score)
        self.assertGreater(many, 0)

    def test_no_key_of_its_own_is_one_he_walks_with(self):
        """W, A, S and D are the arrow keys in the browser, so a game never hears about them."""
        for year in (1, 2, 3, 4):
            game = new(year)
            self.assertFalse({"w", "a", "s", "d"} & {key for key, what in game.controls})

    def test_everybody_runs_onto_the_court_even_after_a_bad_last_round(self):
        game = new(4)
        step(game, 0.1)
        for who in game.crowd:
            game.turn(who, -1)
        game.won = 2
        game.run(game.end())
        step(game, 4)
        self.assertTrue(game.over)
        self.assertGreater(len([who for who in game.crowd if who.y > 255]), 40)

    def test_a_tie_is_nobodys(self):
        game = new(4)
        step(game, 0.1)
        for i, who in enumerate(game.crowd):
            who.side = 0
            if i < 60:
                game.turn(who, 1 if i % 2 else -1)
        game.tally()
        game.run(game.result())
        step(game, 3)
        self.assertEqual((30, 30, 0), (game.score, game.theirs, game.won))

    def test_a_shirt_changes_the_side(self):
        game = new(4)
        who = game.sits[2, 7]
        self.assertEqual(0, who.side)
        game.hit(who)
        self.assertEqual((1, "shirt"), (who.side, who.holds))
        game.hit(who, -1)
        self.assertEqual((-1, "purple_shirt"), (who.side, who.holds))

    def test_everything_it_shows_is_in_paint_txt_and_nothing_else(self):
        with open(os.path.join(ISLE, "paint.txt"), encoding="utf-8") as f:
            things = set(manifest.things_in(f.read()))
        self.assertEqual({"street", "road", "gate", "cannon", "purple_cannon", "phone", "donut", "food_truck", "tuba", "paw_box"}, things)
        said = ""
        for name in os.listdir(ISLE):
            if name.endswith(".py"):
                with open(os.path.join(ISLE, name), encoding="utf-8") as f:
                    said += f.read()
        for name in things:
            self.assertIn('"%s"' % name, said)


if __name__ == "__main__":
    unittest.main()
