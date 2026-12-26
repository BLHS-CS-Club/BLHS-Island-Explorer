"""The skeleton is a whole island, and this plays it in all four school years.

You can copy it to test an island of your own. It runs without the game and without
a browser, so play your island in the game as well.
"""
import os
import unittest

from tests import pump
from tools import manifest

ISLAND = "skeleton"
YEARS = (1, 2, 3, 4)


def visit(year, taken=None, **state):
    """Everything that happens when somebody talks to the cook in that school year."""
    rank = dict(pump.FRESH_RUN["rank"], taken=year - 1 if taken is None else taken, picked=state.pop("picked", True))
    return pump.run("talk:cook", pump.answering(year=year, rank=rank, **state))


def kitchen(level):
    """The game the way it starts in that year."""
    return pump.begin(type(pump.only(visit(level), "minigame")[0]["game"])(level))


def wait(game, seconds):
    for _ in range(int(seconds * 60)):
        pump.minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1})


def food(game, name):
    return next(f for f in game.counter if f.picture == name)


def cooks(game):
    """Somebody who knows every recipe and clicks about once a second."""
    if int(game.time * 60) % 60 == 30:
        return [pump.tap(food(game, game.recipe[0].picture))]


class TheIsland(unittest.TestCase):
    def setUp(self):
        self.manifest = pump.load(ISLAND)

    def test_it_has_every_part_an_island_can_have_and_nothing_wrong_with_it(self):
        isle = manifest.read(os.path.join(pump.EXAMPLES, ISLAND))
        self.assertEqual(isle.faults, [])
        self.assertEqual(sorted(isle.modules), ["island.py", "kitchen.py"])
        self.assertEqual(len(isle.said["later_years"]), 3)
        self.assertEqual(sorted(isle.said["facts"]), ["how_to_join", "what", "when"])

    def test_the_arrow_leads_to_the_cook_until_the_year_is_done(self):
        seen = pump.run("start", pump.answering())
        self.assertEqual([(i["kind"], i.get("text") or i.get("anchor")) for i in seen if i["kind"] in ("objective", "guide_to")],
                         [("objective", "Talk to the cook."), ("guide_to", "cook")])
        self.assertEqual(pump.only(pump.run("start", pump.answering(flags=["stars:y1:2"])), "objective"), [])

    def test_the_cook_says_something_else_every_year(self):
        before, after = [], []
        for year in YEARS:
            seen = visit(year)
            game = pump.kinds(seen).index("minigame")
            before.append(pump.only(seen[:game], "say")[0]["text"])
            after.append(pump.only(seen[game:], "say")[0]["text"])
        self.assertEqual((len(set(before)), len(set(after))), (4, 4))

    def test_every_year_has_its_own_badge(self):
        given = [pump.only(visit(year), "award")[0]["sticker"] for year in YEARS]
        self.assertEqual(sorted(given), sorted(self.manifest["content"]["stickers"]))

    def test_no_star_means_no_badge_and_a_tip_the_next_time(self):
        seen = visit(1, stars=0)
        self.assertEqual(pump.only(seen, "award"), [])
        self.assertIn("tried:y1", [i["flag"] for i in pump.only(seen, "set_flag")])
        self.assertIn("burger", pump.only(visit(1, flags=["tried:y1"]), "say")[0]["text"])

    def test_somebody_who_did_not_pick_it_does_not_get_to_cook(self):
        self.assertEqual(pump.kinds(visit(1, picked=False))[-1], "say")
        self.assertEqual(pump.only(visit(1, picked=False), "minigame"), [])


class TheGame(unittest.TestCase):
    def setUp(self):
        pump.load(ISLAND)

    def test_somebody_who_knows_the_recipes_gets_three_stars_every_year(self):
        for level in YEARS:
            with self.subTest(year=level):
                game = pump.play(type(kitchen(level))(level), cooks)
                self.assertEqual(game.stars, 3, game.score)

    def test_somebody_who_does_nothing_gets_none(self):
        self.assertEqual(pump.play(type(kitchen(1))(1), lambda game: None).stars, 0)

    def test_something_that_is_not_in_the_dish_is_no_point(self):
        game = kitchen(1)
        wrong = next(f for f in game.counter if f.picture not in [r.picture for r in game.recipe])
        game.click(wrong.x, wrong.y, wrong)
        self.assertEqual((game.score, len(game.recipe)), (0, 3))

    def test_the_recipe_goes_away_from_the_second_year_on(self):
        for level in YEARS:
            with self.subTest(year=level):
                game = kitchen(level)
                wait(game, 1)
                self.assertEqual([f.alpha for f in game.recipe], [1, 1, 1])
                wait(game, 1.5)
                self.assertEqual([f.alpha for f in game.recipe], [1, 1, 1] if level == 1 else [0, 0, 0])

    def test_the_food_moves_after_a_dish_from_the_third_year_on(self):
        for level in YEARS:
            with self.subTest(year=level):
                game = kitchen(level)
                was = [f.x for f in game.counter]
                for _ in range(3):
                    f = food(game, game.recipe[0].picture)
                    game.click(f.x, f.y, f)
                self.assertEqual(sorted(f.x for f in game.counter), sorted(was))
                self.assertEqual([f.x for f in game.counter] != was, level >= 3)

    def test_the_order_counts_in_the_fourth_year(self):
        for level in YEARS:
            with self.subTest(year=level):
                game = kitchen(level)
                last = food(game, game.recipe[2].picture)
                game.click(last.x, last.y, last)
                self.assertEqual(len(game.recipe), 3 if level == 4 else 2)


class TheShapeOfAnIsland(unittest.TestCase):
    """What grape.py says no to."""

    def tearDown(self):
        # these put made up handlers in, so the next file gets a clean one
        pump.load(ISLAND)

    def test_two_handlers_on_one_anchor_is_refused_at_import(self):
        import grape
        grape._forget()

        @grape.on_talk("post")
        def first():
            yield None

        with self.assertRaises(ValueError) as caught:
            @grape.on_talk("post")
            def second():
                yield None
        self.assertIn("post", str(caught.exception))
        self.assertIn("first", str(caught.exception))

    def test_an_anchor_that_is_not_a_name(self):
        import grape
        grape._forget()
        with self.assertRaises(ValueError):
            grape.on_talk("")

    def test_a_forgotten_yield_is_caught_and_named(self):
        import grape
        grape._forget()

        @grape.on_start
        def forgot():
            return 5

        with self.assertRaises(TypeError) as caught:
            pump.run("start")
        self.assertIn("yield", str(caught.exception))
        self.assertIn("forgot", str(caught.exception))

    def test_a_handler_behind_your_own_decorator_is_not_accused(self):
        # a wrapper gives back a generator without being one itself
        import grape
        grape._forget()

        def logged(fn):
            def wrapper():
                return fn()
            return wrapper

        @grape.on_start
        @logged
        def go():
            yield {"kind": "log", "event": "ran"}

        self.assertEqual(pump.kinds(pump.run("start")), ["log"])


if __name__ == "__main__":
    unittest.main()
