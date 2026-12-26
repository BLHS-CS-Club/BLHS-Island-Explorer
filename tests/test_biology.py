"""Biology: how long a year takes, and that all four games stick to their own rules.

Who gets how many stars is in tests/test_lazy.py, and python tools/lazy.py biology prints it.
"""
import os
import random
import runpy
import unittest

from tests import pump
from tools import lazy, people

GAMES = ("drop", "Drop"), ("escape", "Escape"), ("run", "Run"), ("flight", "Flight")
PLAYS = runpy.run_path(os.path.join(lazy.PLAYS, "biology.py"))["plays"]


def game_of(year, seed=1):
    pump.load("biology")
    random.seed(seed)
    file, name = GAMES[year - 1]
    return getattr(__import__(file), name)(year)


def played(year, who="normal", n=0, look=None):
    """A whole round. look(game) gets called all the time while it runs."""
    game = game_of(year, n + 1)
    if look:
        def update(dt, was=game.update):
            was(dt)
            look(game)
        game.update = update
    lazy.play(game, people.PEOPLE[who](n, PLAYS))
    return game


class Biology(unittest.TestCase):
    def test_it_takes_as_long_as_it_should(self):
        """About 90 seconds in the first year and about two minutes after that, and never more than 2:20."""
        for year, least, most in ((1, 80, 110), (2, 95, 140), (3, 95, 140), (4, 90, 140)):
            for n, who in enumerate(people.PEOPLE):
                with self.subTest(year=year, who=who):
                    game = played(year, who, n)
                    self.assertTrue(game.over)
                    self.assertTrue(least <= game.time <= most, game.time)

    def test_a_cell_has_to_eat_four_before_it_splits(self):
        game = game_of(1)
        pump.begin(game)
        game.awake = True
        cell = game.cells[0]
        for i in range(3):
            game.feeds(cell)
        game.splits()
        self.assertEqual(1, game.many)
        game.feeds(cell)
        game.splits()
        self.assertEqual(2, game.many)
        self.assertEqual([0, 0], [c.food for c in game.cells])

    def test_everybody_is_counted_once_in_the_drop(self):
        """The ones on the screen, the ones in a shell and the ones that are only a number."""
        wrong = []

        def look(game):
            if len(set(id(c) for c in game.cells + game.browns)) != len(game.cells) + len(game.browns) or game.many < 1:
                wrong.append(game.time)
        for who in "slow", "good":
            game = played(1, who, 0, look)
            self.assertEqual([], wrong)
            self.assertEqual(game.score, game.many)

    def test_four_together_can_eat_a_paramecium_and_one_alone_cannot(self):
        game = game_of(1)
        pump.begin(game)
        from drop import Cell, Slipper
        game.awake, game.aimer.x, game.aimer.y = True, 300, 150
        for many, eaten in (1, False), (6, True):
            game.cells[:] = [Cell(300 + 6 * i, 150) for i in range(many)]
            one = Slipper(300, 150)
            game.slippers[:] = [one]
            game.shoots_around(one, 1 / 60)
            self.assertEqual(eaten, one not in game.slippers)

    def test_nobody_sees_him_when_he_is_flat(self):
        """He gets caught in the light, and never while he holds still long enough."""
        game = game_of(2)
        pump.begin(game)
        import escape
        game.guard = game.tank
        game.lights[:] = [escape.Light(300, 150, 60)]
        game.him.x, game.him.y, game.free = 300, 150, True
        caught = []
        game.gets_caught = lambda: caught.append(1)
        game.flat, game.breath = True, 1
        for i in range(120):
            game.is_seen(1 / 60)
        self.assertEqual([], caught)
        game.flat, game.breath = None, 0
        for i in range(60):
            game.is_seen(1 / 60)
        self.assertTrue(caught)

    def test_he_sees_every_place_on_the_way_home(self):
        for who in "slow", "normal":
            places = []
            played(2, who, 1, lambda game: places.append(game.place) if game.place not in places else None)
            self.assertEqual(["hall", "drain", "gone", "pipe", "sea", "ride", "leap"], places)

    def test_the_drain_is_shut_until_the_guard_opens_it(self):
        """What the line on top says works at that moment, and before that nobody sends him to the drain."""
        said = {}
        played(2, "normal", 2, lambda game: said.setdefault(game.line, (game.place, game.lid.picture)))
        self.assertEqual(("hall", "drain_shut"), said["Eat the crackers, hide from the light"])
        self.assertEqual(("drain", "drain"), said["The drain is open, get in!"])

    def test_you_see_him_on_the_head_of_the_whale(self):
        """In the best moment of all he's in front of the whale, on the screen and under the line on top."""
        there = []

        def looks(game):
            if game.place == "leap" and game.line in ("Hold Space!", "Let go!") and game.him.alpha == 1:
                there.append((game.him.layer, game.whale.layer, 40 < game.him.x < 600, game.him.y > 60))
        played(2, "good", 3, looks)
        self.assertTrue(len(there) > 60)
        self.assertEqual({("front", "floor", True, True)}, set(there))

    def test_a_hook_right_before_the_whale_comes_does_not_hold_him_back(self):
        """Somebody pulls him up in the last moment, and he still rides along and can duck."""
        late, there = [], []

        def looks(game):
            if game.place == "sea" and game.time > game.sea_till - 2 and not late:
                late.append(game.time)
                game.hooked({"x": 300})
            if game.place == "ride" and game.time > late[0] + 5 and game.clock > 13:
                there.append((game.free, abs(game.him.x - game.camera - 290) < 20))
        played(2, "good", 3, looks)
        self.assertTrue(late and len(there) > 100)
        self.assertEqual({(True, True)}, set(there))

    def test_whoever_waits_for_the_fish_gets_more(self):
        """In the sea hiding in the light and leaping has to be worth a lot more than swimming around."""
        got = {}
        for who in "slow", "good":
            first, last = [], []
            played(2, who, 4, lambda game: (last if game.place == "sea" else first).append(game.score) if game.place in ("pipe", "sea") else None)
            got[who] = last[-1] - first[-1]
        self.assertGreater(got["good"], got["slow"] + 15)

    # ---- year 3, the run on the DNA

    def test_a_goes_with_t_and_c_goes_with_g(self):
        """The letters on the blocks are the real ones, and in the first four holes he has all of them."""
        import run
        self.assertEqual({"AT", "TA", "CG", "GC"}, {run.LETTERS[way] + run.LETTERS[other] for way, other in run.OPPOSITE.items()})
        game = game_of(3)
        pump.begin(game)
        self.assertEqual({"A", "C", "G", "T"}, {run.LETTERS[game.way_of(i)] for i in run.LESSON})

    def test_every_letter_has_a_key(self):
        game = game_of(3)
        pump.begin(game)
        self.assertEqual(48, len(game.strand))
        self.assertEqual({"left", "right", "up", "down"}, {game.way_of(i) for i in range(48) if game.strand[i]})

    def test_only_the_first_key_on_a_hole_counts(self):
        """So nobody gets anywhere by hammering on all four."""
        import run
        game = game_of(3)
        pump.begin(game)
        game.lay(-4, 48, [8])
        game.long, game.began, game.late, game.mode = 1 / 3, game.time - 4, 0.18, "copy"
        game.col = 8
        right = game.way_of(8)
        game.fills(run.OPPOSITE[right])
        game.fills(right)
        self.assertEqual("wrong", game.done[8])
        self.assertEqual(0, game.score)

    def test_a_block_at_the_wrong_time_does_nothing(self):
        game = game_of(3)
        pump.begin(game)
        game.lay(-4, 48, [8])
        game.long, game.began, game.late, game.mode = 1 / 3, game.time - 3, 0.18, "copy"
        game.col = 5
        game.fills(game.way_of(8))
        self.assertEqual({}, game.done)

    def test_only_his_own_lines_are_the_ones_of_the_hair(self):
        """The cat has one of them, the cook two, the robot has no DNA, and he has all five."""
        for n in range(4):
            seen = []

            def look(game):
                if getattr(game, "rows", None) and not seen:
                    seen.extend(game.rows)
            played(3, "normal", n, look)
            self.assertEqual([5, 1, 0, 2, 0, 5], [len([line for line in row if line in seen[0]]) for row in seen])

    def test_short_pieces_run_farther(self):
        game = game_of(3)
        pump.begin(game)
        game.ran = 0.9
        far = [game.how_far(n) for n in range(1, 11)]
        self.assertEqual(sorted(far, reverse=True), far)

    def test_there_are_always_as_many_spirals_as_copies(self):
        """Two after the first heat, then four, eight and sixteen, and every one of them has a place of its own inside of the tank."""
        import run
        game = game_of(3)
        pump.begin(game)
        for many in (1, 2, 4, 8, 16):
            places = game.places(many)
            self.assertEqual(many, len(set(places)))
            self.assertTrue(all(run.TANK - 118 < x < run.TANK + 118 and 60 < y < 162 for x, y in places))

    def test_everybody_sees_all_of_his_spots_and_then_the_fish_is_gone(self):
        """Also somebody who never touches the lamp. But only the spots he finds himself give points."""
        import run
        for who in ("nothing", "slow", "good"):
            with self.subTest(who=who):
                game = played(3, who) if who in people.PEOPLE else self.left_alone(3)
                self.assertEqual(len(run.SPOTS), game.found)
                self.assertTrue(all(it.alpha == 0 for it in game.gold.values()))
                self.assertTrue(game.tail.gone)
                self.assertEqual("eyes-aside", game.looks.picture)

    def left_alone(self, year):
        game = game_of(year)
        pump.play(game, lambda game: None)
        return game

    # ---- year 4, the bat

    def test_the_ones_he_missed_have_the_babies(self):
        game = game_of(4)
        pump.begin(game)
        game.had, game.missed = dict(smooth=19, furry=4, ears=5, tiger=2), dict(smooth=2, furry=4, ears=0, tiger=2)
        now = game.babies()
        self.assertEqual(30, sum(now.values()))
        self.assertLessEqual(now["ears"], 1)
        self.assertGreater(now["furry"], 15)
        self.assertLessEqual(now["tiger"], 6)

    def test_there_are_always_thirty_in_the_forest(self):
        for who in people.PEOPLE:
            with self.subTest(who=who):
                self.assertEqual([30] * 4, [sum(night.values()) for night in played(4, who).nights])

    def test_no_big_tree_stands_where_the_moths_fly(self):
        game_of(4)
        import flight
        close = []

        def look(game):
            if game.flying and not close:
                for tree in game.trees:
                    if tree.what in flight.TRUNKS and not getattr(tree, "low", False) and 1 < tree.way - game.way < 1.2 and game.wanted > 3:
                        if abs(tree.x - game.path(tree.way)[0]) < 70:
                            close.append((game.time, tree.x, game.path(tree.way)[0]))
        played(4, "good", 1, look)
        self.assertEqual([], close)

    def test_nobody_hears_a_furry_one_that_is_far_away(self):
        game = game_of(4)
        import flight
        pump.begin(game)
        near, far = flight.Thing("furry", 3, 0, 100), flight.Thing("furry", 8, 0, 100)
        smooth = flight.Thing("smooth", 8, 0, 100)
        self.assertEqual([True, False, True], [thing.way < game.hears(thing) for thing in (near, far, smooth)])

    def test_he_only_stretches_for_a_moth_he_was_flying_to(self):
        game = game_of(4)
        import flight
        pump.begin(game)
        for way, wants in ((-1, 0), (1, 1)):                       # the moth is on his right, and he flies away from it or to it
            game.x, game.high, game.push, game.way = 0, 120, 0, 0
            game.moths = [flight.Thing("smooth", 1.6, 60, 120)]
            game.moths[0].lit, game.tries, game.going = 2, [flight.NECK, 0], [way, 0]
            for _ in range(10):
                game.snaps(1 / 60)
            self.assertEqual(wants, int(game.x > 10), way)

    def test_it_is_only_good_between_the_two_poles(self):
        game_of(4)
        import flight
        for x, high, good in ((0, 190, True), (100, 190, False), (0, 90, False)):
            game = game_of(4)
            pump.begin(game)
            game.x, game.high, game.free, game.way = x, high, True, 5
            game.post = flight.Thing("goal", 5.9, 0)
            game.moves_post(game.post)
            self.assertEqual((True, good), (game.post.passed, game.good_kick), (x, high))

    def test_the_end_shows_the_same_nights_he_played(self):
        seen = []

        def look(game):
            many = [moth for moth in game.swarm if moth]
            if game.time > 80 and len(many) == 30 and not game.flying:
                now = {kind: len([moth for moth in many if moth.kind == kind]) for kind in game.nights[0]}
                if not seen or seen[-1] != now:
                    seen.append(now)
        game = played(4, "normal", 1, look)
        for night in game.nights:
            self.assertIn({kind: night[kind] for kind in game.nights[0]}, seen)

    def test_the_owl_gets_three_at_the_most(self):
        game = game_of(4)
        pump.begin(game)
        game.caught, game.score = 2, 1
        game.owl_has_him()
        self.assertEqual((0, 0), (game.caught, game.score))
