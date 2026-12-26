"""Panther Media: people at home get everything he gives them, and everything they could get can really happen."""
import math
import random
import unittest

import minigame
from tests import pump


def begin(year, name="Thor", play=None):
    random.seed(4)
    pump.load("panther-media")
    minigame.Game.name = name
    game = __import__("island").show(year)
    if play:
        game.play = lambda: play(game)
    pump.begin(game)
    return game


def step(game, keys=(), press=None, at=None):
    """One frame with these keys down, the mouse there, and maybe one key that was just pressed."""
    way = (("right" in keys) - ("left" in keys), ("down" in keys) - ("up" in keys))
    minigame._step(game, {"h": list(keys), "m": way, "p": [at[0], at[1], False] if at else None, "e": [["press", press]] if press else [], "n": 1})


def whole(game, hands, most=170):
    """Plays until it's over. hands says what he does in every frame."""
    for i in range(most * 60):
        if game.over:
            return game
        step(game, **(hands() or {}))
    raise AssertionError("%s is still going on after %d seconds" % (game.title, most))


class PantherMedia(unittest.TestCase):
    def tearDown(self):
        minigame.Game.name = "Thor"

    def test_nothing_goes_wrong_before_somebody_does_something(self):
        for year in (3, 4):
            game = begin(year)
            for i in range(60 * 60):
                step(game)
            self.assertFalse(game.over, year)
            self.assertLess(game.score, game.goals[0], year)

    # ---- year 3

    def test_whoever_stays_in_the_gold_corners_tells_the_whole_story(self):
        """The picture at home never goes where the cable can't reach, and at the end he flies without it."""
        game, free = begin(3), set()

        def hands():
            if not game.up or not game.text:
                return {}
            free.add(bool(game.free))
            self.assertTrue(0 < game.px < 640 and 0 < game.py < 360, (game.text, game.px, game.py))
            x, y = game.fx - game.px - game.vx * 0.25, game.fy - game.py - game.vy * 0.25
            return {"keys": [key for key, on in (("right", x > 22), ("left", x < -22), ("down", y > 16), ("up", y < -16)) if on]}
        whole(game, hands)
        self.assertEqual({True, False}, free)
        self.assertGreaterEqual(game.told, game.goals[1])
        self.assertGreaterEqual(game.stars, 2)

    def test_nobody_else_hangs_over_the_sea_in_the_last_jump(self):
        """The two with the glass, the pane and the goose stay behind on the pier, no matter when he jumps."""
        for late in (0, 1.5, 3, 4.5):
            game = begin(1, play=lambda g: g.glass())
            game.rolling, game.stage, game.fast = True, 10, 280
            for i in range(int((1 + late) * 60)):
                step(game)
            game.ends = game.far
            game.run(game.flight())
            step(game)
            there = {one.picture for one in minigame._game._all if not one.gone and one.alpha and -40 < one.x - game.far < 680}
            self.assertEqual(there & {"pane", "goose", "goose_small", "girl-goggles", "boy-blond-letterman"}, set())
            for i in range(90):
                step(game)
            self.assertTrue(all(one.z < -39 for one in game.rope), "there's no rope out on the water")

    def test_the_glass_waits_when_he_falls(self):
        """He falls right when they come. They still carry it past him, and the goose still gets her seat."""
        game = begin(1, play=lambda g: g.glass())
        game.rolling, game.stage, game.fast = True, 10, 280
        seen, goose = [], False
        for i in range(12 * 60):
            step(game)
            if i in (40, 130):
                game.falls()
            panes = [one for one in game.lies if one.picture == "pane"]
            seen.append(bool(panes))
            goose = goose or any(one.picture == "goose" for one in game.guests)
        gone = seen.index(False, seen.index(True))
        self.assertGreater(gone, 130)
        self.assertTrue(goose)

    def test_there_is_air_after_a_fall(self):
        """Nothing knocks him over again for more than three seconds, and only one thing at a time lies on the pier before the boats."""
        game, falls = begin(1), []
        old = game.falls

        def falls_now():
            falls.append(game.time)
            old()

        game.falls = falls_now
        most = 0
        while game.stage < 4 and not game.over:
            step(game)
            if game.stage in (1, 2):
                most = max(most, len({round(one.x / 40) for one in game.lies if not one.kicked and 0 < one.x - game.far - game.tx < 230}))
        self.assertGreater(len(falls), 1)
        self.assertGreater(min(b - a for a, b in zip(falls, falls[1:])), 3)
        self.assertLessEqual(most, 1)

    def test_only_a_few_people_you_can_see_say_something_about_the_lamps(self):
        game = begin(1, play=lambda g: g.lights())
        game.rolling, game.stage, game.fast = True, 10, 280
        most = 0
        for i in range(8 * 60):
            step(game)
            says = [one for one in game.fans if one.bubble and one.bubble[0] == "Ohhh!"]
            most = max(most, len(says))
            for one in says:
                self.assertNotIn(one.picture, ("gull-standing", "gull", "dog_white"))
        self.assertIn(most, (1, 2, 3))

    def test_the_last_picture_has_everybody_in_it(self):
        """Thor jumps out of the control room into the sunrise, and nothing is left dark or in the air at the end."""
        for got, word in ((100, "say_good"), (3, "say_woof")):
            game = begin(4, play=lambda g: (yield from self.finale(g)))
            game.got = got
            for i in range(14 * 60):
                step(game)
            there = {one.picture: one for one in minigame._game._all if not one.gone}
            for name in (word, "say_lake", "news_desk", "bigsit", "goose", "tuba-boy", "cook", "girl-rain-jacket"):
                self.assertIn(name, there)
            self.assertEqual({one.tint for one in game.cast + [game.sky, game.table]}, {None})

    def finale(self, game):
        game.lay(6, 5, "tiny")
        game.dog = minigame.Actor("tinysit", 320, 200)
        yield from game.sunrise()

    def test_every_sentence_of_the_news_is_short_and_has_its_time(self):
        begin(3)
        from storm import LAST, STORIES
        for text, seconds, share, wide, tall in STORIES:
            self.assertLessEqual(len(text), 46, text)            # one line on the band under the picture
            self.assertFalse("-" in text or not text.endswith((".", "?")), text)
            self.assertTrue(0.3 <= share <= 0.9 and 2 <= seconds <= 15, text)
            self.assertTrue(80 <= wide <= 400 and 60 <= tall <= 300, text)
        self.assertLessEqual(len(LAST), 46)

    def test_the_town_never_ends_inside_the_picture(self):
        """The page draws a bit further than the last step of the game, so there has to be more town than you see."""
        game = begin(3)
        from storm import LONG

        def hands():
            if game.street:
                edges = sorted(road.x - LONG / 2 for road in game.street)
                self.assertTrue(edges[0] <= -24 and edges[-1] + LONG >= 700, edges)          # a full window shows 24 more on both sides
                for a, b in zip(edges, edges[1:]):                      # the next one starts right where this one ends, or it waits outside where nobody sees it
                    self.assertTrue(round(b - a) == LONG or 700 <= b <= a + LONG, edges)
            return {}
        whole(game, hands)

    def test_a_mouse_left_in_one_place_gets_no_star_in_the_storm(self):
        """Whoever parks it in the middle is in the picture by luck sometimes, and that isn't a star."""
        for x, y in ((260, 128), (260, 104), (300, 104)):
            game, n = begin(3), [0]

            def hands():
                n[0] += 1
                return {"at": (x + (n[0] % 7 if n[0] < 300 else 0), y)}
            whole(game, hands)
            self.assertLess(game.told, game.goals[0], (x, y))

    # ---- year 4

    def test_somebody_far_behind_still_sees_the_dog(self):
        """He sits down on a screen and waits, he never drops out of the wall and he doesn't slide while he sits."""
        game, was, old = begin(4), [], [None]
        from screens import TALL, TOP

        def hands():
            if game.cols == 1:
                return {"press": game.go} if game.go and not game.cut else {}
            if not game.jumps or not game.cell:
                was.clear()
                old[0] = None
                return {}
            dog = game.dog
            foot = dog.y - dog.z
            self.assertTrue(TOP <= foot <= TOP + TALL + 4, (round(game.beat, 2), dog.picture, foot))
            now = (dog.x, foot) if dog.picture.endswith("sit") else None
            if now and old[0]:
                self.assertLess(abs(now[0] - old[0][0]) + abs(now[1] - old[0][1]), 0.5, (round(game.beat, 2), dog.picture))
            old[0] = now
            was.append(tuple(game.cell))
            if len(was) < 90 or len(was) % 8:
                return {}
            x, y = was[-90][0] - game.on[0], was[-90][1] - game.on[1]
            return {"press": "right" if x > 0 else "left" if x < 0 else "down" if y > 0 else "up"} if x or y else {}
        whole(game, hands)

    def test_the_dog_stays_on_the_wall_and_runs_through_all_thirty_at_the_end(self):
        """Whoever goes the same way as the dog never loses him."""
        game, cells = begin(4), {}

        def hands():
            if game.cols == 1:
                return {"press": game.go} if game.go and not game.cut else {}
            if not game.jumps or not game.cell:
                return {}
            self.assertTrue(0 <= game.cell[0] < game.cols and 0 <= game.cell[1] < game.rows, game.cell)
            cells.setdefault((game.cols, bool(game.last)), set()).add(tuple(game.cell))
            x, y = game.cell[0] - game.on[0], game.cell[1] - game.on[1]
            return {"press": "right" if x > 0 else "left" if x < 0 else "down" if y > 0 else "up"} if x or y else {}
        whole(game, hands)
        self.assertEqual([30], [len(c) for (cols, last), c in cells.items() if last])
        self.assertGreaterEqual(game.score, game.goals[2])
        self.assertEqual(3, game.stars)

    # ---- both

    def test_whoever_only_watches_gets_no_star_in_the_last_two_years(self):
        for year in (3, 4):
            self.assertEqual(0, whole(begin(year), lambda: {}).stars, year)


if __name__ == "__main__":
    unittest.main()
