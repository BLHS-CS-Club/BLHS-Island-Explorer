"""International Club: a tap is one seat, soup only flies off a fast table, and tofu breaks when you squeeze it."""
import random
import unittest

import minigame
from tests import pump


def begin(year, demo=False):
    random.seed(1)
    pump.load("international-club")
    game = __import__("island").club(year)
    game._acting = demo
    pump.begin(game)
    return game


def wait(game, seconds, **hands):
    """Lets some time go by, with the keys and the mouse the way hands says."""
    for step in range(round(seconds * 60)):
        minigame._step(game, dict({"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}, **hands))


def key(game, name, seconds=0.1):
    """Presses a key and lets go of it again."""
    way = {"left": (-1, 0), "right": (1, 0)}.get(name, (0, 0))
    minigame._step(game, {"h": [name], "m": way, "p": None, "e": [["press", name]], "n": 1})
    wait(game, seconds, h=[name], m=way)


class InternationalClub(unittest.TestCase):
    def test_nothing_goes_wrong_before_somebody_does_something(self):
        for year in (1, 2, 3, 4):
            game = begin(year)
            wait(game, 20)
            self.assertFalse(game.over, year)
            self.assertIsNone(game.clock, year)
            self.assertEqual(0, game.score, year)
            self.assertEqual(0, game.stars, year)

    def test_the_demo_of_every_year_runs(self):
        for year in (1, 2, 3, 4):
            game = begin(year, demo=True)
            while game.time < 10:
                game._hands()
                game._step(1 / 60)
            self.assertFalse(game.over, year)

    # ---- the table

    def table(self):
        """The two in the beginning have their dishes and the clock runs."""
        game = begin(1)
        wait(game, 0.5)
        game.turned = 40 * game.need(game.her)
        game.stopped()
        wait(game, 1.5)
        game.turned = 40 * game.need(next(f for f in game.friends if f.wants))
        game.stopped()
        wait(game, 0.1)
        self.assertEqual((2, 2, False), (game.fed, game.score, game.lesson))
        return game

    def test_the_table_stops_by_itself_for_the_first_two(self):
        game = begin(1)
        wait(game, 0.5)
        self.assertEqual("[right] Turn", game.tip.text)
        wait(game, 3, h=["right"], m=(1, 0))
        self.assertEqual((1, 0), (game.fed, game.spin))
        wait(game, 0.5)
        self.assertEqual("[left] Turn", game.tip.text)
        wait(game, 3, h=["left"], m=(-1, 0))
        self.assertEqual((2, False), (game.fed, game.lesson))

    def test_the_key_comes_back_for_somebody_who_stands_still(self):
        game = self.table()
        game.fed = 9
        for step in range(40):
            wait(game, 0.1)
            if any(f.wants for f in game.friends) and game.rests > 2.7 and not game.front_of(next(f for f in game.friends if f.wants)):
                break
        wait(game, 3)
        self.assertIn(game.tip.text, ("[left] Turn", "[right] Turn"))

    def soup(self):
        return __import__("table").SOUPS[0]

    def test_the_name_of_a_dish_never_covers_what_somebody_says(self):
        for first in (0, 1):
            game = begin(1)
            wait(game, 0.1)
            at = {f.seat: f for f in game.friends}
            talks, next_to = at[6], at[5]
            for who, kind in ((talks, "gimbap"), (next_to, "flatbread"))[::1 if first else -1]:
                game.part = "food"
                game.yum(who, kind)
                wait(game, 0.05)
            self.assertTrue(talks.mouth.bubble)
            self.assertFalse([w.text for w in game.named if w.alpha])

    def test_a_tap_turns_the_table_by_one_seat(self):
        for name, way in (("left", 1), ("right", -1)):
            game = begin(1)
            wait(game, 0.5)
            for n in (1, 2, 3):
                key(game, name)
                wait(game, 1.5)
                self.assertEqual((40 * n * way, 0), (round(game.turned), game.spin))

    def test_a_wrong_stop_costs_a_dish_but_not_on_the_way(self):
        for further, before, score in ((1, 1, 3), (2, 1, 3), (4, 1, 2), (4, 0, 3)):       # the first one is free
            game = self.table()
            game.score, game.wrongs = 3, before
            for f in game.friends:
                f.wants = None
            f = game.her
            f.wants = "melon"
            game.dishes = [None] * 9
            game.put("melon", 0)
            game.turned = 40 * (f.seat - further)
            game.way, game.went = 1, 80
            game.stopped()
            self.assertEqual(score, game.score, (further, before))

    def test_only_a_fast_table_throws_the_soup(self):
        for spin, stays in ((150, True), (330, False)):
            game = self.table()
            game.dishes = [None] * 9
            game.put(self.soup(), 0)
            for step in range(90):
                game.spin = spin
                game.slide(1 / 60)
            self.assertEqual(stays, bool(game.dishes[0]), spin)

    def test_only_thor_gets_noodles_on_his_head(self):
        for slot in range(9):
            game = self.table()
            game.dishes = [None] * 9
            game.fly(game.put(self.soup(), slot))
            for step in range(120):
                wait(game, 1 / 60)
                for a in game._all:
                    if a.picture == "noodles" and a.y > 255:
                        self.assertEqual(game.thor.x, a.x, slot)

    def test_whoever_is_next_holds_up_a_lantern_in_the_dark(self):
        game = self.table()
        game.run(game.cakes())
        wait(game, 5)
        self.assertEqual("cake", game.part)
        f = game.next_one
        self.assertEqual(1, game.lamp.alpha)
        self.assertGreater(game.lamp.shines, 30)
        self.assertLess(abs(game.lamp.x - f.x), 30)

    def test_a_name_in_a_cloud_always_has_its_picture(self):
        game = self.table()
        f = game.friends[0]
        game.many, game.reads = 0, True
        f.wants = None
        game.ask(f, next(d for d in game.dishes if d and d.kind == "gimbap"))
        self.assertEqual(("gimbap", 1), (f.word.text, f.dream.alpha))
        f.wants = None
        game.dream(f, False)
        self.assertEqual(("", 0), (f.word.text, f.dream.alpha))

    def test_the_wishes_at_the_back_stay_under_the_line_on_top(self):
        game = self.table()
        game.reads = True
        for seat in (4, 5):
            f = next(f for f in game.friends if f.seat == seat)
            for f.wants, name in (("red_soup", "borscht"), ("delight", "")):          # Turkish Delight is too wide for up there
                f.reads = True
                game.dream(f, True)
                self.assertEqual(name, f.word.text)
                self.assertGreater(min(f.cloud.y, f.dream.y, f.word.y), 110)

    def test_the_line_on_top_talks_about_what_his_hand_is_on(self):
        game, lines = begin(1), []
        fx, game._fx = game._fx, lambda *a: (lines.append(a[1:3]) if a[0] == "call" else None, fx(*a))
        wait(game, 1)
        game.click(300, 250, None)
        self.assertEqual("Drag the front of it to the right.", lines[-1][1])
        game.press("right")
        self.assertEqual("Hold the right arrow key.", lines[-1][1])

    def test_a_gull_that_never_slid_off_flies_away_at_the_end(self):
        game = begin(1)
        wait(game, 1)
        g = minigame.Actor("gull_stands", 300, 200)
        game.birds, game.piece = [g], minigame.Actor("slice", 300, 190)
        game.run(game.ends())
        wait(game, 2)
        self.assertEqual([], game.birds)
        self.assertLess(g.y, 60)

    def test_a_table_nobody_turns_still_gets_to_the_end(self):
        game = self.table()
        wait(game, 175)
        self.assertTrue(game.over)
        self.assertEqual(0, game.stars)

    # ---- the giant bowl

    def bowl(self, food, at=(300, 214)):
        """He holds something, far away from everybody."""
        game = begin(2)
        wait(game, 0.5)
        game.given, game.may_sail = 1, True
        for f in game.friends:
            f.wants = 0
        game.hungry = lambda dt: None                           # nobody opens their mouth by themselves
        for f in list(game.foods):
            game.foods.remove(f)
            f.remove()
        game.takes(game.float_in(food, *at))
        return game

    def test_too_loose_and_it_falls_back_and_too_tight_breaks_the_tofu(self):
        game = self.bowl("tofu")
        wait(game, 1)
        self.assertIsNone(game.carry)
        self.assertIn("tofu", [f.kind for f in game.foods])
        game = self.bowl("tofu")
        wait(game, 2.8, h=["space"])
        self.assertNotEqual("tofu", game.carry and game.carry.kind)

    def test_dumplings_can_be_held_as_tight_as_he_wants(self):
        game = self.bowl("dumpling")
        wait(game, 4, h=["space"])
        self.assertEqual("dumpling", game.carry.kind)

    def feeds(self, who, x, y, food="dumpling", way=1, seconds=1.5):
        """The spoon stands at (x, y) with something in the sticks, and one mouth is open."""
        game = self.bowl(food)
        friend = game.friends[who]
        friend.wants = 9
        game.boat.x, game.boat.y, game.way, game.grip = x, y, way, 0.6
        before = game.score
        wait(game, seconds, h=["space"])
        return game, friend, game.score - before

    def test_whoever_has_an_open_mouth_right_there_gets_the_food(self):
        """Also right in front of him, right over him and behind him. That was the worst thing about the first one."""
        for who, x in ((1, 236), (1, 200), (1, 270), (2, 404), (2, 380), (2, 440), (3, 480), (0, 160)):
            for way in (1, -1):
                game, friend, more = self.feeds(who, x, 186, way=way)
                self.assertEqual(1, more, (who, x, way))

    def test_he_keeps_looking_at_somebody_when_he_backs_up(self):
        game = self.bowl("dumpling")
        game.friends[2].wants = 9
        game.boat.x, game.boat.y, game.way, game.grip = 300, 250, 1, 0.6
        for step in range(20):
            wait(game, 1 / 60, h=["space", "left"], m=(-1, 0))
            self.assertEqual(1, game.way)

    def test_at_full_speed_nothing_comes_up(self):
        game = self.bowl("dumpling")
        game.carry = None
        food = game.float_in("dumpling", 400, 214)
        food.vx = food.vy = 0
        game.boat.x, game.boat.y, game.way, game.grip, game.vx = 270, 214, 1, 0, 185
        for step in range(30):
            game.vx = 185
            wait(game, 1 / 60, h=["space", "right"], m=(1, 0))
            if game.carry:
                break
        self.assertIsNone(game.carry)
        self.assertGreater(game.fast_ones, 0)

    def test_a_chili_costs_three_and_blows_him_away(self):
        game, friend, more = self.feeds(1, 236, 186, food="chili_one", seconds=0.1)
        game.score = 10
        game, friend, more = self.feeds(0, 200, 190, food="chili_one", seconds=0)
        game.score = 10
        wait(game, 0.8, h=["space"])
        self.assertEqual(7, game.score)
        self.assertGreater(game.boat.x, 200)

    def test_she_waits_as_long_as_it_takes(self):
        game = begin(2)
        wait(game, 40)
        self.assertGreater(game.her.wants, 0)
        self.assertIsNone(game.clock)

    def test_a_round_ends_even_when_nobody_touches_a_key(self):
        game = begin(2)
        for i in range(240):
            if not game.over:
                wait(game, 1)
        self.assertTrue(game.over)
        self.assertEqual(0, game.stars)

    def test_nobody_minds_when_he_drops_a_chili(self):
        game = self.bowl("chili_one")
        game.score = 10
        wait(game, 1.5)
        self.assertIsNone(game.carry)
        self.assertEqual(10, game.score)

    def test_a_chili_in_his_way_makes_him_fast(self):
        game = self.bowl("dumpling")
        game.float_in("chili_one", game.boat.x + 20, game.boat.y)
        wait(game, 0.2, h=["space"])
        self.assertGreater(game.hot, 2)

    def test_an_egg_flies_into_an_open_mouth(self):
        game = self.bowl("egg_one")
        game.friends[0].wants = 9
        game.boat.x, game.boat.y, game.way, game.grip = 112 + 230, 214, -1, 0.5
        game.score = 5
        wait(game, 3, h=["space"])
        self.assertEqual(8, game.score)

    def test_at_the_end_there_are_more_and_more_and_then_the_giant_one(self):
        game = begin(2)
        wait(game, 0.5)
        game.given, game.may_sail, game.clock = 9, True, 21
        game.run(game.their_turn())
        most, bites = {}, []
        start = game.time
        for step in range(60 * 26):
            wait(game, 1 / 60)
            if game.part == "mouth":
                self.assertFalse(any(s.lit for s in game.sticks))      # their light edge would stay on the soup
                k = int((game.time - start) / 5)
                most[k] = max(most.get(k, 0), len(game.offers))
            if game.part == "last" and game.big:
                game.boat.x = game.big.x
            if game.part == "over":
                break
        self.assertEqual(2, most[0])
        self.assertGreaterEqual(most[2], 4)                      # five when there's room for all of them
        self.assertTrue(game.caught)

    def test_the_fuller_he_is_the_slower_it_gets(self):
        def far(deep):
            game = self.bowl("dumpling")
            game.carry, game.part, game.deep = None, "mouth", deep
            game.boat.x = 120
            wait(game, 1, m=(1, 0))
            return game.boat.x
        self.assertGreater(far(0), far(24) + 25)

    def test_only_somebody_who_keeps_squashing_loses_a_bite(self):
        for slips, left in ((0, 5), (2, 4)):
            game = self.bowl("tofu")
            game.score, game.slips = 5, slips
            wait(game, 2.8, h=["space"])
            self.assertEqual(left, game.score)

    def test_the_key_says_let_go_before_the_tofu_breaks(self):
        game = self.bowl("tofu")
        wait(game, 1.1, h=["space"])
        self.assertEqual("tofu", game.carry.kind)
        self.assertEqual("[space] Let go", game.plate.text)
        game = self.bowl("tofu")
        wait(game, 0.3)
        self.assertEqual("[space] Hold on", game.plate.text)

    def test_shut_sticks_take_nothing(self):
        game = self.bowl("tofu")
        wait(game, 2.8, h=["space"])
        self.assertTrue(game.shut)
        wait(game, 0.1)
        self.assertFalse(game.shut)

    def test_too_fast_goes_away_when_the_key_says_let_go(self):
        game = self.bowl("tofu")
        game.knocks(game.carry)
        self.assertIn("Too fast", game.job)
        game.carry, game.had = None, game.carry
        wait(game, 0.1, h=["space"])
        self.assertTrue(game.shut)
        self.assertNotIn("Too fast", game.job)

    def test_whoever_has_an_open_mouth_gets_it(self):
        game = self.bowl("dumpling")
        wait(game, 0.5, h=["space"])
        score = game.score
        game.opens(game.her, 30)
        for step in range(600):
            f, x = game.her, game.boat.x
            way = "left" if f.x < x - 60 else "right" if f.x > x + 60 else "up"
            wait(game, 1 / 60, h=["space", way], m=({"left": -1, "right": 1}.get(way, 0), -(way == "up")))
        self.assertIsNone(game.carry)
        self.assertEqual(score + 1, game.score)

    def test_a_bowl_nobody_sails_in_still_gets_to_the_end(self):
        game = self.bowl("dumpling")
        game.clock = 100
        wait(game, 190)
        self.assertTrue(game.over)
        self.assertEqual(0, game.stars)

    # ---- the dance

    # ---- the plate

if __name__ == "__main__":
    unittest.main()
