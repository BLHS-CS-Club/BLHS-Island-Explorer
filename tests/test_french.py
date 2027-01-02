"""French: nobody loses by standing there, a word always means what the game does with it, and every year gets to its ending."""
import random
import unittest

import minigame
from tests import pump


def begin(year, seed=1, quiet=False):
    """One year, right after the countdown. When it's quiet nobody counts, shouts or says anything until the test does."""
    random.seed(seed)
    pump.load("french")
    game = __import__("island").lesson(year)
    if quiet:
        game.play = lambda: None
    pump.begin(game)
    return game


def wait(game, seconds, *keys, press=None, until=None):
    """Lets some time go by with these keys down. Gives back whether until came true."""
    events = [pump.press(press)] if press else []
    for step in range(round(seconds * 60)):
        if until and until():
            return True
        minigame._step(game, {"h": keys, "m": (("right" in keys) - ("left" in keys), 0), "p": None, "e": events, "n": 1})
        events = []
    return bool(until and until())


def until(game, test, seconds=20, *keys):
    return wait(game, seconds, *keys, until=test)


def shouts(word, kind="street", seed=1):
    """The street with only one shout in it."""
    game = begin(1, seed, quiet=True)
    game.began, game.clock = True, 100
    game.known = [word]
    wait(game, 0.5, "right")
    game.run(game.shout(word, kind))
    wait(game, 2, until=lambda: game.scare)
    return game


def stands(game, at):
    """Puts Thor right in front of a door."""
    game.thor.floor = at[0]
    game.thor.x, game.thor.y, game.vx = game.doors[at].x, game.doors[at].y, 0


class French(unittest.TestCase):
    def test_nothing_goes_wrong_before_somebody_does_something(self):
        for year in (1, 2, 3, 4):
            game = begin(year)
            wait(game, 25)
            self.assertFalse(game.over, year)
            self.assertIsNone(game.clock, year)
            self.assertEqual((60 if year == 3 else 0, 0), (game.score, game.streak), year)       # the cake starts whole

    def test_every_year_gets_to_its_ending_when_he_stops_playing(self):
        """He does one thing and then nothing anymore. He gets no star, and no medal either."""
        for year, first in ((1, "right"), (2, "right"), (3, "right"), (4, "left")):
            game = begin(year)
            wait(game, 1)
            for _ in range(20):                      # puss in boots walks to the castle first, and nothing counts before he's in it
                if game.clock is None:
                    wait(game, 0.5, first, press=first)
            self.assertIsNotNone(game.clock, year)
            self.assertTrue(wait(game, 160, until=lambda: game.over), year)
            self.assertEqual(0, game.stars, year)


class FirstTwo(unittest.TestCase):
    def test_the_cheese_waits_until_he_runs(self):
        game = begin(1)
        wait(game, 20)
        self.assertFalse(game.began)
        self.assertEqual((game.score, game.clock), (0, None))

    def test_the_first_thing_he_does_counts(self):
        for word, wrong, right in (("Saute !", "down", "up"), ("Baisse-toi !", "up", "down")):
            game = shouts(word)
            game.score, game.clock = 5, 70
            wait(game, 0.1, press=wrong)
            wait(game, 3, press=right, until=lambda: game.scare is None)
            self.assertEqual(game.score, 4, word)

    def test_a_hit_costs_one_until_he_has_a_star_and_then_two_in_a_row_cost_more(self):
        for starred, left, says in (False, 7, "Too late! Saute means jump."), (True, 6, "Two in a row! Saute means jump."):
            game = shouts("Saute !")
            game.score, game.clock, game.starred = 9, 70, starred
            wait(game, 4, until=lambda: game.scare is None)
            self.assertEqual((8, "Too late! Saute means jump."), (game.score, game.told.text))
            game.run(game.shout("Saute !"))
            wait(game, 5, until=lambda: game.oops == 2)
            self.assertEqual((left, says), (game.score, game.told.text))

    def test_the_first_time_he_slips_is_free_until_he_has_a_star(self):
        for starred, left in (False, [5, 4]), (True, [4, 3]):
            game = begin(1, quiet=True)
            game.score, game.starred, got = 5, starred, []
            for _ in range(2):
                game.slips()
                game.slips()
                got.append(game.score)
                game.hang, game.time = 0, game.safe
            self.assertEqual(left, got)

    def test_his_first_star_is_his(self):
        game = begin(1, quiet=True)
        game.score = game.goals[0] - 2
        game.right("Saute !")
        self.assertFalse(game.starred)
        game.right("Saute !")
        game.loses(5)
        self.assertTrue(game.starred)

    def test_geese_want_him_to_stop_and_the_cheese_wants_him_to_go(self):
        game = shouts("Arrête-toi !", "geese")
        wait(game, 4, "left", until=lambda: game.score == 1)
        self.assertTrue(game.standing)
        wait(game, 2, "right", until=lambda: game.score == 2)
        self.assertEqual(game.score, 2)
        self.assertFalse(game.standing)

    def test_everybody_gets_up_there(self):
        """Even whoever doesn't jump, and even when the cheese has just caught him."""
        for caught in (False, True):
            game = begin(1, quiet=True)
            game.began, game.clock = True, 29
            game.run(game.on_top())
            wait(game, 0.3)
            if caught:
                game.sx = 100
            self.assertTrue(wait(game, 12, until=lambda: game.riding), caught)

    def test_nobody_stays_on_top_by_standing_there(self):
        game = begin(1, quiet=True)
        game.began, game.clock, game.riding, game.score = True, 100, True, 9
        self.assertTrue(wait(game, 25, until=lambda: game.hang))
        self.assertTrue(wait(game, 20, until=lambda: game.score < 9))

    def test_the_key_lights_a_lantern_and_a_raccoon_takes_it(self):
        game = begin(2, quiet=True)
        game.clock = 29
        game.run(game.the_key())
        wait(game, 1.2)
        self.assertTrue(game.has_key)
        lamp = game.lamps[game.thor.floor]
        for c in (game.coon, game.sister):
            c.x = -400
        game.thor.x, game.vx = lamp.x, 0
        wait(game, 1.2, until=lambda: lamp.full >= 1)
        self.assertGreaterEqual(lamp.full, 1)
        for safe in (True, False):                                      # nobody can take it in the first seconds
            game.safe = game.time + 1 if safe else 0
            game.coon.x, game.coon.y, game.coon.z = game.thor.x, game.thor.y, 0
            wait(game, 0.1)
            self.assertEqual(safe, game.has_key)
        self.assertNotEqual(game.lying[0], game.thor.floor)


class Cheese(unittest.TestCase):
    def runs(self, seed=3):
        """He's running, and nobody has shouted anything yet."""
        game = begin(1, seed, quiet=True)
        wait(game, 0.2, "right", press="right")
        return game

    def test_bread_never_comes_down_where_he_stands(self):
        """So the key over him says which way, every time."""
        for seed in range(12):
            game = begin(1, seed, quiet=True)
            game.began, game.clock = True, 100
            game.sx = 190 + 20 * seed
            game.run(game.bakes(1))
            self.assertTrue(wait(game, 2, until=lambda: game.spot and "Catch" in game.tip.text), seed)

    def test_the_key_over_him_covers_none_of_her_letters(self):
        game = begin(1, quiet=True)
        game.began, game.clock = True, 100
        for word in ("Baisse-toi !", "Arrête-toi !", "Attrape !"):
            for sx in range(190, 431, 20):
                game.sx = sx
                game.cries(word)
                game.place()
                half = len(word) * 6.6
                self.assertGreaterEqual(game.shouted.x - half, game.thor.x + 40, (word, sx))
                self.assertLessEqual(game.shouted.x + half, game.camera + 640, (word, sx))

    def test_doing_the_word_is_a_loaf(self):
        for word, key in (("Saute !", "up"), ("Baisse-toi !", "down")):
            game = self.runs()
            game.known = ["Saute !", "Baisse-toi !"]
            game.run(game.shout(word))
            wait(game, 0.5)
            wait(game, 0.05, press=key)
            self.assertTrue(until(game, lambda: game.score == 1, 4), word)

    def test_the_wrong_one_costs_a_loaf(self):
        game = self.runs()
        game.known, game.score, game.clock = ["Saute !", "Baisse-toi !"], 5, 70
        game.run(game.shout("Saute !"))
        wait(game, 0.5)
        wait(game, 0.05, press="down")
        self.assertTrue(until(game, lambda: game.score < 5, 4))

    def test_whoever_waits_for_the_geese_isnt_caught(self):
        """They go over the street one behind the other, and the cheese stops right behind his neck until they're gone."""
        for seed in range(6):
            game = self.runs(seed)
            game.known = ["Arr\u00eate-toi !", "Cours !"]
            game.run(game.shout("Arr\u00eate-toi !", "geese"))
            wait(game, 0.4)
            wait(game, 0.3, "left", press="left")
            self.assertTrue(until(game, lambda: len(game.geese) == 5, 3), seed)
            seen = []
            while game.standing and not game.go_on and len(seen) < 900:
                wait(game, 1 / 60)
                seen.append(game.caught)
            self.assertFalse(any(seen), seed)
            self.assertEqual(1, game.score, seed)
            wait(game, 0.4, "right", press="right")
            self.assertFalse(game.standing, seed)
            self.assertEqual(2, game.score, seed)

    def test_the_key_comes_first_and_later_only_when_he_is_slow(self):
        game = shouts("Saute !")
        wait(game, 0.1)
        self.assertEqual("[up] Jump", game.tip.text)
        game = self.runs()
        game.known, game.help = ["Saute !"], {"Saute !": 0}
        game.run(game.shout("Saute !"))
        wait(game, 0.4)
        self.assertEqual("", game.tip.text)
        wait(game, 0.6)
        self.assertEqual("[up] Jump", game.tip.text)

    def test_a_mistake_says_what_the_word_means_and_costs_nothing_in_the_beginning(self):
        game = shouts("Saute !")
        game.score = 5
        wait(game, 0.1, press="down")
        wait(game, 3, until=lambda: game.scare is None)
        self.assertEqual(5, game.score)
        self.assertEqual("Saute means jump.", game.told.text)
        self.assertEqual(3, game.help["Saute !"])

    def test_the_cheese_lets_go_of_him_again(self):
        """It got him right where the geese were. When it throws him off it has to be further back, or it has him again and again."""
        game = self.runs()
        game.cx, game.sx = 300, 330
        self.assertTrue(until(game, lambda: game.caught, 1))
        self.assertTrue(until(game, lambda: not game.caught, 5))
        self.assertFalse(until(game, lambda: game.caught, 3))

    def test_nobody_looks_out_of_two_windows(self):
        game = self.runs()
        for _ in range(200):
            game.deals(["window_%d" % n for n in range(8)], 6)
        last = [one for one in game.dealt if one.startswith("window")]
        for i in range(len(last) - 6):
            self.assertEqual(7, len(set(last[i:i + 7])))

    def test_one_loaf_and_two_loaves(self):
        import cheese
        self.assertEqual(["0 loaves", "1 loaf", "2 loaves"], [cheese.loaves(n) for n in range(3)])


class Raccoon(unittest.TestCase):
    def ready(self, seed=3):
        game = begin(2, seed, quiet=True)
        game.begins()
        game.after_him = None
        return game

    def goes(self, game, at):
        """Sends him to a place the way the mouse does."""
        import raccoon
        game.click(raccoon.BAYS[at[1]], raccoon.FLOORS[at[0]] - 30, None)
        return until(game, lambda: game.lands_on(at), 6)

    def test_every_word_goes_the_way_it_says(self):
        game = self.ready()
        self.assertEqual((2, 1), game.next((1, 1), "up"))
        self.assertEqual((0, 1), game.next((1, 1), "down"))
        self.assertEqual((1, 0), game.next((1, 1), "left"))
        self.assertEqual((1, 2), game.next((1, 1), "right"))
        for at, way in (((2, 1), "up"), ((0, 1), "down"), ((1, 0), "left"), ((1, 2), "right")):
            self.assertIsNone(game.next(at, way))

    def test_he_gets_everywhere_with_the_mouse(self):
        import raccoon
        game = self.ready()
        places = list(raccoon.PLACES) * 2
        random.Random(5).shuffle(places)
        for at in places:
            self.assertTrue(self.goes(game, at), at)

    def test_following_every_shout_gets_something_back(self):
        for seed in range(4):
            game = self.ready(seed)
            game.run(game.chases(3))
            for _ in range(40):
                if game.score:
                    break
                if game.after_him:
                    self.goes(game, game.after_him)
                wait(game, 0.1)
            self.assertEqual(1, game.score, seed)
            self.assertEqual({}, game.plates, seed)

    def test_standing_there_gets_nothing_and_costs_nothing(self):
        game = self.ready()
        game.score = 4
        game.run(game.chases(3))
        wait(game, 9)
        self.assertEqual(4, game.score)
        self.assertEqual("coon", game.coon.picture)

    def test_only_the_second_wrong_door_in_a_row_costs_one(self):
        game = self.ready()
        game.score = 4
        for at, left in (((1, 0), 4), ((0, 2), 3)):
            game.after_him, game.was_at = (2, 1), (0, 1)
            self.goes(game, at)
            wait(game, 1)
            self.assertEqual(left, game.score)

    def test_the_key_he_needs_next_hangs_over_him(self):
        game = self.ready()
        t = game.thor
        t.floor, t.x = 0, 344
        game.leads((1, 1), (0, 1), "up")
        self.assertEqual("[up] Up", game.tip.text)
        game.leads((1, 1), (2, 1), "down")                  # somebody up there says down, and from here that's up
        self.assertEqual("[up] Floor 2", game.tip.text)
        game.leads((0, 2), (1, 2), "down")
        self.assertEqual("[right] Right door", game.tip.text)
        game.learned()
        self.assertEqual("", game.tip.text)

    def test_a_stop_on_the_way_is_no_wrong_door(self):
        game = self.ready()
        game.score, game.missed = 4, 1
        game.after_him, game.was_at = (2, 2), (0, 1)
        self.goes(game, (1, 1))
        wait(game, 1.5)
        self.assertEqual((4, 1), (game.score, game.missed))

    def test_he_stops_at_the_right_door_when_he_holds_the_key_too_long(self):
        game = self.ready()
        game.comes_up((0, 1))
        game.thor.floor, game.thor.x = 0, 100
        game.rests, game.ready, game.vx = 0.6, True, 0
        game.thor.x = 300
        game.vx = 300
        wait(game, 1)
        self.assertEqual(1, game.bay(game.thor.x))
        self.assertLess(abs(game.thor.x - 344), 64)

    def test_the_words_that_are_over_are_pale_at_first(self):
        for often, pale in ((0, True), (2, False)):
            game = self.ready(1)
            game.told_apart = often
            game.run(game.was_or_will())
            wait(game, 0.5)
            for text, (plate, *_) in game.plates.values():
                self.assertEqual(pale and text.startswith("Il est"), plate.alpha < 1)

    def test_an_arrow_hangs_over_the_next_lantern_and_over_a_lost_key(self):
        game = self.ready()
        game.run(game.the_key())
        self.assertTrue(until(game, lambda: game.chase, 4))
        wait(game, 0.1)
        self.assertIn(game.pointed, game.lamps)
        game.loses_key()
        wait(game, 0.1)
        self.assertIs(game.key, game.pointed)

    def test_the_plate_says_the_lantern_or_the_key_and_no_door(self):
        game = self.ready()
        game.run(game.the_key())
        self.assertTrue(until(game, lambda: game.chase, 4))
        t, said = game.thor, []
        game.call = lambda text, *more: said.append(text)
        for c in (game.coon, game.sister):
            c.x = -400
        t.floor, t.x, game.vx = 0, 344, 0                   # the lantern down here is right of the middle door
        game.next_lamp = game.lamps[0]
        wait(game, 0.1)
        self.assertEqual("[right] To the lantern", game.tip.text)
        game.loses_key()
        self.assertEqual("They got the key! Go and get it back.", said[-1])
        wait(game, 1)
        t.floor, t.x = game.lying[0], 344 if game.lying[1] != 1 else 300
        wait(game, 0.1)
        self.assertIn("To the key", game.tip.text)
        t.x = game.key.x
        wait(game, 0.2)
        self.assertTrue(game.has_key)
        self.assertEqual(game.wanted, said[-1])             # he has it again, so the line on top knows that too

    def test_he_can_stop_at_three_wrong_doors_in_a_row(self):
        """Snow, a goose and a cat come out of them, and it goes on with every one of the three."""
        for first in range(3):
            game = self.ready(first)
            game.score, game.surprise = 9, first
            for at in ((1, 0), (1, 2), (0, 0)):
                game.after_him, game.was_at = (2, 1), (0, 1)
                self.assertTrue(self.goes(game, at), at)
                wait(game, 2)
            self.assertEqual(7, game.score)
            self.assertEqual("Raccoon", type(game).__name__)
            self.assertFalse(game.over)

    def test_nobodys_words_are_on_top_of_somebody_elses(self):
        import raccoon
        places = [(a, b) for a in raccoon.PLACES for b in raccoon.PLACES if a != b]
        game = self.ready()
        for a, b in places:
            game.quiet()
            for at in (a, b):
                game.shout(at, raccoon.WILL["left"])
            wait(game, 0.6)
            one, two = (game.plates[at][1][0] for at in (a, b))
            if (a[1] > 0) == (b[1] > 0):
                self.assertGreaterEqual(abs(one.y - two.y), 54, (a, b))
                if a[0] != b[0]:
                    self.assertEqual(a[0] > b[0], one.y < two.y, (a, b))       # whoever stands further up has theirs further up
            for plate in (one, two):
                self.assertLess(plate.y, 216, (a, b))                          # he runs through under the words, not behind them

    def test_the_two_raccoons_never_go_to_the_same_door(self):
        for seed in range(3):
            game = self.ready(seed)
            game.score = 5
            game.run(game.the_key())
            wait(game, 3)
            self.assertTrue(game.chase)
            for _ in range(90):
                self.assertNotEqual(game.coon.off_to, game.sister.off_to)
                wait(game, 0.1)
                if not game.chase:
                    break

    def test_whoever_is_there_first_catches_him(self):
        for seed in range(5):
            game = self.ready(seed)
            game.comes_up((1, 1))
            game.run(game.about_to())
            wait(game, 0.1)
            self.goes(game, game.after_him)
            self.assertTrue(until(game, lambda: game.score == 1, 4), seed)

    def test_only_the_one_who_says_va_knows_where_he_is_going(self):
        for seed in range(8):
            game = self.ready(seed)
            game.run(game.was_or_will())
            wait(game, 0.5)
            self.assertEqual(2, len(game.plates), seed)
            at, text = next((at, one[0]) for at, one in game.plates.items() if one[0].startswith("Il va"))
            way = {"monter": "up", "descendre": "down", "gauche": "left", "droite": "right"}[text.replace("|", " ").split()[-2]]
            self.assertEqual(game.after_him, game.next(at, way), seed)
            words = [tuple(sorted(p[0].split("|"))) for p in game.plates.values()]
            self.assertEqual(2, len(set(words)), seed)

    def test_the_key_lights_all_three_floors(self):
        game = self.ready()
        game.comes_up((0, 0))
        game.run(game.the_key())
        until(game, lambda: game.lamps and game.has_key, 5)
        game.chase = False
        for lamp in list(game.lamps):
            self.assertTrue(self.goes(game, (lamp.floor, game.bay(lamp.x))))
            game.aims_at = (lamp.x, lamp.floor)
            self.assertTrue(until(game, lambda: lamp.full >= 1, 5))
        self.assertTrue(until(game, lambda: game.over, 9))
        self.assertTrue(all(one.alpha > 0.9 for one in game.glow))

    def test_the_palace_lights_up_for_somebody_who_stands_there_too(self):
        game = self.ready()
        game.clock = 12
        game.comes_up((0, 0))
        game.run(game.the_key())
        self.assertTrue(until(game, lambda: game.over, 30))
        self.assertTrue(all(one.alpha > 0.9 for one in game.glow))


class WeddingCake(unittest.TestCase):
    def driving(self, speed=0, lean=0):
        """Already on the road, with nobody shouting anything."""
        game = begin(3, quiet=True)
        wait(game, 0.1)
        game.mode, game.clock, game.v, game.lean, game.swing = "road", 90, speed, lean, 0
        return game

    def test_the_cake_waits_until_he_drives(self):
        game = begin(3)
        wait(game, 25)
        self.assertEqual((60, None), (game.left, game.clock))

    def test_a_bump_only_costs_something_when_he_is_too_fast(self):
        for speed, left in ((130, 60), (175, 55), (240, 52)):
            game = self.driving(speed)
            game.holds_it["bump"] = 0                                       # she only helps with the first one
            bump = next(p for p in game.road if p.kind == "bump")
            game.wx = bump.x + 40 - __import__("cake").FRONT
            wait(game, 0.2)
            self.assertEqual(left, game.left, speed)

    def test_the_tower_calms_down_when_the_truck_stands(self):
        game = self.driving(lean=0.8)
        wait(game, 2)
        self.assertLess(abs(game.lean), 0.4)
        self.assertEqual(60, game.left)

    def test_whoever_stands_too_long_gets_goats_and_the_horn_sends_them_away(self):
        game = self.driving()
        self.assertTrue(wait(game, 12, until=lambda: game.left < 60))
        wait(game, 0.1, press="space")
        left = game.left
        wait(game, 2)
        self.assertIsNone(game.rider)
        self.assertEqual(left, game.left)

    def test_what_is_left_on_the_truck_is_the_score(self):
        game = self.driving()
        game.slide(5, 1)
        wait(game, 0.1)
        self.assertEqual((55, 55), (game.left, game.score))

    def test_nobody_ever_stands_on_the_road(self):
        """Everybody he meets is behind the wall or up on the other road, so the truck never drives through anybody."""
        for seed in range(6):
            __import__("random").seed(seed)
            game = self.driving(200)
            people = "bear_awake", "bear_asleep", "boy-teal-hat", "stone_hut", "sign_post", "baker"
            for _ in range(60):
                game.mode, game.lean, game.swing, game.left, game.v = "road", 0, 0, 60, 200
                wait(game, 1)
                if game.mode != "road":
                    break
                for t in game.things:
                    if t.picture in people and abs(t.wx - game.wx) < 90:
                        self.assertGreater(abs(t.high - game.high(t.wx, game.lane)), 8, t.picture)

    def test_somebody_at_the_road_helps_whoever_has_hardly_any_left(self):
        """After the last fork a boy throws him a few, it's never enough for a star, and the line on top only promises what's coming."""
        for seed in range(2):
            __import__("random").seed(seed)
            game = self.driving(200)
            promised, got, best = False, 0, 0
            for _ in range(260):
                if game.mode != "road":
                    break
                game.lean, game.swing, game.v = 0, 0, 200
                if game.zone < 2:
                    game.left = min(game.left, 2)
                elif game.kid:
                    game.left = min(game.left, 7)
                before = game.left
                wait(game, 0.5)
                got += max(0, game.left - before) if game.zone == 2 else 0
                best = max(best, game.left if game.zone == 2 else 0)
                promised = promised or game.top[0] == "Somebody up ahead has more for you!"
                if game.zone == 2:
                    self.assertNotEqual("On the right road you get some back!", game.top[0])
            self.assertEqual("air", game.mode, seed)
            self.assertTrue(promised, seed)
            self.assertGreater(got, 2, seed)
            self.assertLess(best, 8, seed)                          # eight is the first star
            self.assertGreaterEqual(len(game.falling), 3, seed)     # and there's something to catch in the air

    def test_the_first_tip_costs_nothing_and_the_second_one_does(self):
        game = self.driving()
        for left in (60, 56):
            game.v, game.lean, game.swing, game.free = 200, 1.1, 0, 0
            wait(game, 0.1)
            self.assertEqual(left, game.left)

    def test_the_keys_show_when_he_needs_them(self):
        game = self.driving(200, lean=0.5)
        wait(game, 0.1)
        self.assertEqual("[right] Gas", game.tip.text)
        game.lean, game.swing = -0.5, 0
        wait(game, 0.1)
        self.assertEqual("[left] Brake", game.tip.text)
        self.assertEqual("", game.horn.text)
        game.wants_honk = game.time
        wait(game, 0.1)
        self.assertEqual("[space] Honk", game.horn.text)

    def at_a_split(self):
        game = self.driving(150)
        game.fork, game.fork_says = game.wx + 300, {"n": 1, "right": 1, "means": None}
        wait(game, 0.1)
        return game

    def mouse(self, game, x, y, events=()):
        """The button is down there for one picture."""
        minigame._step(game, {"h": [], "m": (0, 0), "p": (x, y, True), "e": list(events), "n": 1})

    def click(self, game, x, y):
        self.mouse(game, x, y, [["click", x, y, []]])

    def test_holding_the_mouse_for_gas_or_brake_never_picks_a_road(self):
        for x in (60, 420):
            for y in (90, 200, 280):
                game = self.at_a_split()
                self.click(game, x, y)
                for _ in range(30):
                    self.mouse(game, x, y)
                self.assertEqual((0, 1 if x > 214 else -1), (game.turn, game.gas), (x, y))

    def test_a_click_on_up_or_down_picks_that_road(self):
        for way in (1, -1):
            game = self.at_a_split()
            self.click(game, game.ways[way].x, game.ways[way].y)
            self.assertEqual(way, game.turn)
            self.click(game, game.ways[-way].x, game.ways[-way].y)
            self.assertEqual(-way, game.turn)                                   # and he can still change his mind

    def test_the_plates_do_what_they_say_with_the_mouse_too(self):
        game = self.driving(200, lean=-0.5)
        wait(game, 0.1)
        self.assertGreater(game.tip.x, game.truck.x)
        self.click(game, game.tip.x, game.tip.y)
        self.assertEqual(-1, game.gas)
        game.wants_honk = game.time
        wait(game, 0.1)
        self.click(game, game.horn.x, game.horn.y)
        self.assertLess(game.time - game.honked, 0.1)

    def test_the_first_goat_waits_for_the_horn_and_eats_nothing(self):
        game = begin(3)
        wait(game, 4)
        wait(game, 12, "right", until=lambda: game.pull == -1)
        wait(game, 12, "left", until=lambda: game.rider)
        self.assertTrue(game.rider)
        wait(game, 5)
        self.assertEqual(("learns", 60), (game.mode, game.left))
        wait(game, 1, press="space")
        self.assertIsNone(game.rider)
        self.assertEqual("road", game.mode)

    def test_the_wedding_waits_for_him(self):
        game = self.driving()
        game.clock = 4
        wait(game, 6)
        self.assertFalse(game.over)

    def test_the_road_never_lets_him_roll_all_the_way_down(self):
        game = self.driving()
        far = game.wx
        wait(game, 5, "left")
        self.assertGreater(game.wx, far - 110)


class PussInBoots(unittest.TestCase):
    PLACES = (100, 320, 560)

    def inside(self, part=2, score=0, x=320):
        """He's in the hall, the ogre stands at x, and nothing happens by itself."""
        game = begin(4, quiet=True)
        wait(game, 0.1)
        game.goes_in()
        game.part, game.mood, game.score, game.ogre.x, game.timer, game.next_page = part, "walks", score, x, 99, 999
        return game

    def throws(self, word, x, part=2, score=0):
        """The ogre stands there and gets this word."""
        game = self.inside(part, score, x)
        game.turns_into(word)
        wait(game, 7)
        return game

    def test_a_word_gets_rid_of_him_in_one_place_only(self):
        game = self.inside()
        boots = __import__("boots")
        for text, _, place in boots.NOUNS + boots.LINES:
            if place is not None:
                self.assertEqual(1, [game.where(x) for x in self.PLACES].count(place), text)

    def test_the_right_word_in_the_right_place_wins_a_room(self):
        for word, x in (("un éléphant", 320), ("un fromage", 100), ("une plume", 560), ("Il fond au soleil.", 100), ("Le vent l'emporte.", 560)):
            self.assertEqual(1, self.throws(word, x).score, word)

    def test_the_wrong_place_is_worth_nothing(self):
        self.assertEqual(3, self.throws("une plume", 100, score=3).score)

    def test_only_the_tiny_lion_is_nice(self):
        boots = __import__("boots")
        self.assertGreater(self.throws(boots.SMALL, 480, part=3, score=3).score, 3)
        for bad in boots.BAD:
            self.assertLessEqual(self.throws(bad, 480, part=3, score=3).score, 3, bad)

    def test_the_line_on_top_never_covers_a_page(self):
        # the line ends at 49, a page is 58 high, and nothing about the ogre may lift it
        game = self.inside()
        game.page("un éléphant", 330)
        for _ in range(60):
            wait(game, 0.05)
            for p in game.pages:
                self.assertGreaterEqual(p.y - 58, 49)
                self.assertLessEqual(p.y, 112)

    def test_he_gets_every_page_with_one_jump(self):
        for x in (150, 320, 500):
            game = self.inside(x=430 if x < 400 else 150)
            game.page("un piano", x, still=True)
            game.cat.x = x
            game.press("up")
            wait(game, 0.6)
            self.assertEqual("un piano", game.has)

    def test_he_can_catch_a_page_again_that_got_knocked_out_of_his_paws(self):
        game = self.inside()
        game.has = "un piano"
        game.hit(1)
        self.assertIsNone(game.has)
        self.assertEqual(["un piano"], [p.word for p in game.pages])

    def test_dust_goes_under_him_and_a_sneeze_goes_over_him(self):
        for high, key, z in ((False, "up", 40), (True, "down", 0)):
            for right in (True, False):
                game = self.inside()
                game.cat.x = 480
                game.wave(440, 1)
                w = game.waves[0]
                w.high = high
                if high:
                    for q in w.puffs:
                        q.up = 50
                if right and z:
                    game.press(key)
                wait(game, 0.4, *(("down",) if right and high else ()))
                self.assertEqual(not right, game.stun > 0 or game.time < getattr(game, "safe", 0), (high, right))

    def test_there_are_never_more_rooms_than_the_castle_has(self):
        game = self.inside(score=23)
        for _ in range(4):
            game.wins()
        self.assertEqual(24, game.score)
        game.loses(50, (300, 100))
        self.assertEqual(0, game.score)

    def test_the_first_words_come_to_him_and_he_cannot_waste_them(self):
        game = self.inside(part=1)
        game.lesson, game.cat.x = "une plume", 200
        page = game.page("une plume", 420, still=True)
        wait(game, 2)
        self.assertLess(abs(page.x - 200), 60)
        self.assertEqual("[up] Jump", game.tip.text)
        game.press("up")
        wait(game, 1)
        self.assertEqual("[right] To the window", game.tip.text)
        game.press("space")
        self.assertEqual("une plume", game.has)            # the ogre isn't at the window yet
        game.cat.x, game.ogre.x = 540, 430
        wait(game, 0.1)
        self.assertEqual("[space] Throw it", game.tip.text)
        game.press("space")
        wait(game, 3)
        self.assertEqual(1, game.score)

    def test_a_key_shows_where_a_word_goes_until_he_has_done_it_once(self):
        for knows in (False, True):
            game = self.inside(x=480)
            game.cat.x = 340
            if knows:
                game.sure["fire"] = 1
            game.has, game.hold_at = "une glace", game.time
            wait(game, 0.1)
            self.assertEqual("" if knows else "[left] To the fire", game.tip.text)
        wait(game, 4)
        self.assertEqual("[left] To the fire", game.tip.text)          # he takes long, so it's back

    def test_a_click_on_him_or_his_plate_does_what_it_says(self):
        for up in (0, 30):
            game = self.inside(x=480)
            game.cat.x, game.speed = 250, 0
            game.page("un piano", 250, still=True)
            wait(game, 0.1)
            self.assertEqual("[up] Jump", game.tip.text)
            game.click(game.tip.x if up else 250, game.tip.y if up else 240, None)
            wait(game, 1)
            self.assertEqual("un piano", game.has)
            self.assertEqual("[right] To the trapdoor", game.tip.text.replace("left", "right"))
            x = game.cat.x
            game.click(game.tip.x, game.tip.y, None)
            wait(game, 0.5)
            self.assertNotEqual(x, game.cat.x)
            game.cat.x, game.ogre.x, game.leads = 448, 320, None
            wait(game, 0.1)
            game.click(game.cat.x, 240, None)
            self.assertIsNone(game.has)

    def test_the_letter_next_to_the_right_one_costs_nothing(self):
        game = self.inside()
        game.run(game.impossible())
        game.part = 9
        while not game.letters or len(game.letters) < 6:
            wait(game, 0.1)
        bright = [w for w in game.letters if w.says_ == "S"][0]
        game.cat.x = bright.x + 50
        game.press("up")
        wait(game, 0.5)
        self.assertEqual((1, 0), (game.spelled, game.slips))

    def test_he_stays_calm_until_two_rooms_went_well(self):
        for alone in (0, 2):
            game = self.inside(x=480)
            game.has, game.alone, game.timer = "un piano", alone, 0.1
            wait(game, 0.5)
            self.assertEqual(alone > 0, game.mood != "walks")

    def test_one_step_too_early_still_counts(self):
        for x, wins in ((225, True), (270, False)):
            game = self.inside(x=x)
            game.has = "une glace"
            game.cat.x = x - 120
            game.throw()
            wait(game, 3)
            self.assertEqual(wins, game.score > 0)

    def test_on_the_table_the_key_comes_back_after_a_mistake(self):
        game = self.inside()
        game.run(game.sets_table())
        wait(game, 1)
        game.said, game.said_at, game.helped = (0, "down"), game.time, True
        wait(game, 0.1)
        self.assertEqual("[down] Duck", game.tip.text)
        game.judge("down", False)
        self.assertIn("down", game.trouble)
        game.helped = False
        wait(game, 0.1)
        self.assertEqual("", game.tip.text)

    def test_every_letter_makes_him_smaller(self):
        game = self.inside(part=9)
        actor = __import__("minigame").Actor
        game.slots = [actor("letter_S", 0, 0) for _ in range(6)]
        big = game.ogre.scale
        for letter in "SOU":
            w = actor("letter_" + letter, 300, 170, says_=letter)
            game.letters.append(w)
            game.takes(w)
            wait(game, 0.5)
            self.assertLess(game.ogre.scale, big)
            big = game.ogre.scale
        self.assertEqual(3, game.spelled)


if __name__ == "__main__":
    unittest.main()
