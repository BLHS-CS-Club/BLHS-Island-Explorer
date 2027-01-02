"""Panther Media: people at home get everything he gives them, and everything they could get can really happen."""
import math
import random
import unittest

import minigame
from tests import pump


def begin(year, name="Thor", play=None, lost=0):
    random.seed(4)
    pump.load("panther-media")
    minigame.Game.name = name
    game = __import__("island").show(year)
    if play:
        game.play = lambda: play(game)
    game.lost_rounds = lost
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
        self.assertGreaterEqual(game.told, 9)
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

    def test_the_first_crate_waits_until_he_has_gone_around_it(self):
        """He sees the key for it over his head, nothing happens to him while he looks for it, and then it goes on."""
        game = begin(1)
        while not (game.lies and game.lies[0].x - game.far - game.tx < 90):
            step(game)
            self.assertLess(game.time, 20)
        for i in range(4 * 60):
            step(game)
        self.assertEqual(game.down, 0)
        self.assertIn("Go around", game.tip.text)
        step(game, press="up")
        for i in range(150):
            step(game)
        self.assertEqual(game.down, 0)

    def test_a_jump_that_is_too_early_still_gets_him_over(self):
        for early in (0.3, 0.6, 0.85):
            game = begin(1, play=lambda g: iter(()))
            game.fast = game.v = 180
            game.lay("nets", game.lane, game.far + game.tx + 180 * early)
            step(game, press="space")
            for i in range(90):
                step(game)
            self.assertEqual(game.down, 0, early)

    def test_a_full_bar_is_a_moment_on_film_right_away(self):
        game = begin(1, play=lambda g: iter(()))
        game.rolling = True
        for i in range(int(60 * game.need()) + 5):
            step(game)
        self.assertTrue(game.got)
        self.assertEqual(game.score, 1)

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
                there = [one.x for one in game.lies if not one.kicked and 0 < one.x - game.far - game.tx < 230]
                most = max(most, max(there) - min(there) if there else 0)
        self.assertGreater(len(falls), 1)
        self.assertGreater(min(b - a for a, b in zip(falls, falls[1:])), 3)
        self.assertLessEqual(most, 12)                  # the three nets lie a little beside each other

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
            self.assertTrue(0.3 <= share <= 0.9 and 2 <= seconds <= 15 or text == STORIES[0][0], text)     # the first one waits for him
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
            self.assertLess(game.score, game.goals[0], (x, y))

    def test_the_first_story_waits_and_shows_the_key(self):
        """The picture stays to his right until he's in it, and the key over there says how he gets there."""
        game, said = begin(3), set()
        for i in range(60 * 9):
            step(game)
            if game.up and game.text and game.tip.text:
                said.add(game.tip.text)
        self.assertIn("[right] Right", said)
        self.assertEqual((0, 0), (game.k, game.said))
        self.assertGreater(game.fx, 320)

    def test_the_line_on_top_changes_as_soon_as_the_corners_turn_red(self):
        game = begin(3)
        game.text, game.k, game.t, game.done, game.near = "HELLO.", 1, 5, False, True
        game.line_, game.out_, game.line_at = None, 0, -1
        game.says_line(1 / 60)
        self.assertIn("tay in", game.line_[0])
        game.near = False
        for i in range(8):
            game.says_line(1 / 60)
        self.assertIn("into the corners", game.line_[0])

    def test_a_story_that_is_half_told_gets_more_time(self):
        game = begin(3)
        game.k, game.done, game.need, game.said = 4, False, 5, 2
        short = game.ends()
        game.said = 3
        self.assertGreater(game.ends(), short)

    def test_the_picture_gets_bigger_after_a_lost_round(self):
        wide = []
        for lost in (0, 2):
            random.seed(4)
            pump.load("panther-media")
            game = __import__("island").show(3)
            game._easier(lost)
            pump.begin(game)
            for i in range(60 * 5):
                step(game)
            wide.append(game.wide_)
        self.assertGreater(wide[1], wide[0] * 1.15)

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

    def until(self, game, there, most=40):
        for i in range(most * 60):
            if there():
                return
            step(game)
        raise AssertionError("that never happened, it's still %r at %d seconds" % (game.title, game.time))

    def on_four(self, lost=0):
        """everybody goes with him through the six places, and now there are four screens"""
        game = begin(4, lost=lost)
        for i in range(60 * 60):
            if game.cols == 2 and game.jumps:
                return game
            step(game, press=game.go if game.go and not game.cut else None)
        raise AssertionError("the four screens never came")

    def test_the_dog_waits_at_the_start_and_the_key_hangs_over_him(self):
        game = begin(4)
        self.until(game, lambda: game.go)
        for i in range(5 * 60):
            step(game)
        self.assertEqual("[right] Follow", game.tip.text)
        self.assertTrue(0 < game.dog.x < 640)
        self.assertEqual(0, game.cell[0])
        step(game, press="right")
        self.until(game, lambda: game.got == 1, 1)

    def test_he_sits_down_until_somebody_who_lost_him_is_there(self):
        game = self.on_four()
        self.until(game, lambda: game.k == 1)
        for i in range(3 * 60):
            step(game)
        self.assertEqual(1, game.k)
        self.assertEqual("[right] Follow", game.tip.text)
        step(game, press="right")
        self.until(game, lambda: game.k == 2, 3)

    def test_the_first_wrong_screen_is_free_and_a_row_of_them_is_not(self):
        game = self.on_four()
        had = game.got
        step(game, press="up")
        self.assertEqual(had, game.got)
        game.move((0, 1))
        game.wrongs = 1
        step(game, press="up")
        self.assertEqual(had - 1, game.got)

    def test_the_dog_is_slower_after_a_lost_round(self):
        self.assertGreater(self.on_four().calm, self.on_four(2).calm)

    # ---- both

    def test_whoever_only_watches_gets_no_star_in_the_last_two_years(self):
        for year in (3, 4):
            self.assertEqual(0, whole(begin(year), lambda: {}).stars, year)


if __name__ == "__main__":
    unittest.main()
