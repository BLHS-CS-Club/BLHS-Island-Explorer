"""Where is this? Every place is where it belongs, every year can be won, and nobody gets stuck."""
import random
import struct
import unittest

from tests import pump
from tests.pump import press

CITIES = [
    ("Seattle", 47.61, -122.33, "United States"), ("Mexico City", 19.43, -99.13, "Mexico"), ("Lima", -12.05, -77.04, "Peru"),
    ("Buenos Aires", -34.6, -58.38, "Argentina"), ("London", 51.51, -0.13, "United Kingdom"), ("Cairo", 30.04, 31.24, "Egypt"),
    ("Cape Town", -33.92, 18.42, "South Africa"), ("Mumbai", 19.08, 72.88, "India"), ("Beijing", 39.9, 116.4, "China"),
    ("Tokyo", 35.68, 139.69, "Japan"),
]


class Traveler:
    """Thinks for a bit, puts the pin a few pixels away from the right spot and goes on to the next one."""

    def __init__(self, off=(0, 0), think=2.0, keys=False, gulls=True):
        self.off = off
        self.think = think
        self.keys = keys
        self.gulls = gulls

    def guess(self, game):
        return game.aim[0] + self.off[0], game.aim[1] + self.off[1]

    def __call__(self, game):
        game.arrows = (0, 0)
        if game.next or (game.gulls and self.gulls):
            return [press("space")]
        if not game.pin and game.peel_key.text:
            return [press("e")]
        if not game.pin or game.dropped or game.robbed or game.held_for < self.think:
            return None
        x, y = self.guess(game)
        if not self.keys:
            return [["click", x, y, []]]
        across, down = x - game.pin.x, y - game.pin.y
        if abs(across) < 4 and abs(down) < 4:
            return [press("space")]
        if abs(across) > abs(down):
            game.arrows = (1 if across > 0 else -1, 0)
        else:
            game.arrows = (0, 1 if down > 0 else -1)


class Dreamer(Traveler):
    """Only knows which continent it is, and puts the pin anywhere on it."""

    def guess(self, game):
        import world
        continent = world.nearest(*game.aim)[1]
        while True:
            x, y = random.randint(0, 640), random.randint(10, 296)
            if world.country(x, y)[1] == continent and not (x < 210 and y > 165):
                return x, y


class Masher:
    """Hits everything all the time and never looks."""

    def __call__(self, game):
        if random.random() < 0.3:
            return [press(random.choice(["space", "space", "e", "left", "up", "r"]))]
        if random.random() < 0.3:
            return [["click", random.randint(-20, 660), random.randint(-20, 310), []] for i in range(2)]


class ThePostcards(unittest.TestCase):
    def setUp(self):
        pump.load("ap-human-geo")
        import places
        import postcards
        import world
        self.places = places
        self.postcards = postcards
        self.world = world
        random.seed(3)

    def begin(self, year):
        game = self.postcards.Postcards(1)
        game.records = {"postcards": year}
        # everything it says, so a test can read it
        game.told = []
        call = game.call
        game.call = lambda text=None, sub=None, seconds=None: (game.told.append(text), call(text, sub, seconds))
        return game

    def play(self, year, bot, most=400):
        return pump.play(self.begin(year), bot, most)

    def test_the_start_sign_is_about_the_postcards_he_gets(self):
        for year in (1, 2, 3, 4):
            with self.subTest(year=year):
                his = self.begin(year)
                pump.begin(his)
                self.postcards.last.clear()
                card = self.begin(year)._card()
                self.assertEqual(card["how"], self.postcards.HOWS.get(year, self.postcards.Postcards.how))
                self.assertEqual(["e", "take a stamp off"] in card["controls"], year == 4)
                show, sign = pump.minigame._show(his, 5)
                self.assertEqual(show.year, year)
                self.assertEqual(show.how, self.postcards.HOWS.get(year, self.postcards.Postcards.how))
                self.assertEqual("e" in [key for key, what in show.controls], year == 4)
                # it plays itself for a while, and doesn't decide which postcards he gets
                for i in range(40):
                    pump.minigame._step(show, {"n": 30})
                self.assertEqual(self.postcards.last, {})

    def test_every_postcard_is_from_the_country_it_says(self):
        for name, (title, lat, lon, land, why) in self.places.PLACES.items():
            with self.subTest(place=title):
                self.assertEqual(self.world.nearest(*self.world.spot(lat, lon))[0], land)

    def test_ten_cities_land_in_their_countries(self):
        for city, lat, lon, land in CITIES:
            with self.subTest(city=city):
                self.assertEqual(self.world.nearest(*self.world.spot(lat, lon))[0], land)

    def test_the_miles_are_right(self):
        for a, b, far in ((0, 4, 4790), (4, 9, 5940), (6, 7, 5130)):
            spots = [self.world.spot(CITIES[i][1], CITIES[i][2]) for i in (a, b)]
            self.assertAlmostEqual(self.world.miles(*spots), far, delta=60)

    def test_every_place_has_a_picture_and_gets_used(self):
        places = self.places
        self.assertEqual(set(places.CARDS), set(places.PLACES))
        pairs = [name for one, two, why in places.PAIRS + [places.LAST_PAIR] for name in (one, two)]
        self.assertEqual(sorted(pairs), sorted(places.HALVES))
        self.assertEqual(set(places.EASY + places.HARD + pairs + ["rainier", "antarctica"]), set(places.PLACES))
        for file, wide, tall, names in (("cards", 195, 131, places.CARDS), ("halves", 97, 131, places.HALVES)):
            path = "%s/ap-human-geo/art/%s.png" % (pump.ISLANDS, file)
            if pump.locked(path):
                continue
            with open(path, "rb") as f:
                across, down = struct.unpack(">II", f.read(24)[16:])
            self.assertGreaterEqual(across // wide * (down // tall), len(names))

    def test_somebody_who_knows_them_gets_three_stars_every_year(self):
        for year in (1, 2, 3, 4):
            with self.subTest(year=year):
                game = self.play(year, Traveler((3, 2), think=7))
                self.assertEqual(game.stars, 3, "%d points" % game.score)
                self.assertGreater(game.time, 45)
                self.assertLess(game.time, 120)

    def test_knowing_the_continent_is_worth_a_star(self):
        for year in (1, 2, 3, 4):
            stars = [self.play(year, Dreamer(think=9)).stars for i in range(3)]
            self.assertGreaterEqual(min(stars), 1, "year %d" % year)

    def test_slow_people_get_as_far_as_fast_ones(self):
        game = self.play(1, Traveler((3, 2), think=40))
        self.assertGreaterEqual(game.stars, 2)

    def test_the_keyboard_alone_is_enough(self):
        for year in (1, 2, 3, 4):
            with self.subTest(year=year):
                self.assertEqual(self.play(year, Traveler(keys=True)).stars, 3)

    def test_hitting_everything_breaks_nothing(self):
        for year in (1, 2, 3, 4):
            for i in range(2):
                self.assertTrue(self.play(year, Masher()).over)

    def test_doing_nothing_at_all_still_leaves_him_a_way_on(self):
        game = pump.begin(self.begin(1))
        for i in range(60 * 60):
            pump.minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1})
        self.assertFalse(game.over)
        self.assertTrue(game.pin)
        self.assertIn("I think it's in", game.penguin.bubble[0])

    def test_two_stars_make_the_next_ones_harder(self):
        game = self.play(1, Traveler())
        self.assertEqual(game.records["postcards"], 2)
        self.assertEqual(self.play(4, Traveler()).records["postcards"], 4)

    def test_he_gets_new_postcards_when_he_plays_again(self):
        first = {title for title, there, gold in self.play(1, Traveler()).found}
        second = {title for title, there, gold in self.play(1, Traveler()).found}
        self.assertEqual(first & second, {"Mount Rainier, Washington"})

    def test_a_click_on_the_postcard_never_drops_the_pin(self):
        game = pump.begin(self.begin(1))
        while not game.pin or game.held_for < 1:
            self.step(game)
        self.step(game, [["click", 100, 240, []]])
        self.assertIsNone(game.dropped)
        self.step(game, [["click", 400, 140, []]])
        self.assertEqual(game.dropped, (400, 140))

    def test_the_gull_brings_it_back_even_if_nobody_catches_him(self):
        # so slow that a quick guess isn't worth anything
        bored = self.play(1, Traveler(gulls=False, think=25))
        caught = self.play(1, Traveler(think=25))
        self.assertIn("Hey! That's our postcard!", bored.told)
        self.assertEqual(caught.score - bored.score, 10)
        self.assertEqual((caught.caught, bored.caught), (10, 0))

    def test_the_points_for_the_gull_stand_over_the_postcard(self):
        for year, words in ((1, "You got it back! +10"), (3, "You got both back! +20")):
            game = pump.begin(self.begin(year))
            for i in range(year // 3 + 1):
                game.got_back()
            game.show_extra()
            self.assertEqual(game.extra.text, words)

    def test_the_penguin_is_quiet_when_the_pin_is_where_his_words_would_be(self):
        game = pump.begin(self.begin(1))
        self.assertGreater(game.penguin.x - game.thor.x, 80)
        for i in range(60 * 25):
            pump.minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1})
        self.assertTrue(game.penguin.bubble)
        game.move_pin(571, 220)
        pump.minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1})
        self.assertFalse(game.penguin.bubble)

    def test_a_guess_before_the_gull_gets_there_counts(self):
        # the gull sets off 1.2 seconds after he gets the pin, and needs 0.8 to reach the postcard
        for think in (1.1, 1.3, 1.9, 2.0):
            with self.subTest(think=think):
                game = self.play(1, Traveler(think=think))
                self.assertEqual(game.stars, 3)
                self.assertEqual(game.robbed, 0)
                self.assertFalse(game.gulls)
                self.assertLess(game.time, 60)

    def test_in_the_third_year_he_brings_a_friend(self):
        game = self.play(3, Traveler(think=3))
        self.assertIn("Oh no, he brought a friend!", game.told)
        self.assertEqual(game.robbed, 0)

    def test_mixing_up_two_of_them_is_noticed(self):
        spots = {}
        for one, two, why in self.places.PAIRS + [self.places.LAST_PAIR]:
            a, b = [self.world.spot(*self.places.PLACES[name][1:3]) for name in (one, two)]
            spots[a] = b
            spots[b] = a

        class Mixer(Traveler):
            """Puts both pins on the other one's place."""

            def guess(self, game):
                return spots[game.aim]

        game = self.play(3, Mixer())
        self.assertIn("You mixed them up! +50 for both", game.told)
        # he knew where both of them are, so it's still a star
        self.assertEqual(game.stars, 1)

    def test_two_pins_that_are_far_off_are_not_mixed_up(self):
        for i in range(4):
            game = self.play(3, Traveler(off=(0, -65)))
            self.assertFalse([text for text in game.told if text and "mixed" in text])

    def waiting(self, year=1, lost=0):
        """A game where the first pin is in his hand."""
        game = self.begin(year)
        game._easier(lost)
        pump.begin(game)
        while not game.pin or game.out_of:
            self.step(game)
        return game

    def test_the_pin_slides_round_the_postcard(self):
        game = self.waiting()
        game.move_pin(198, 150)
        for i in range(60):
            game.move_pin(game.pin.x, game.pin.y + 1)
        self.assertEqual((game.pin.x, game.pin.y), (206, 210))

    def test_space_shows_the_arrows_before_he_has_moved_the_pin(self):
        game = self.waiting()
        self.step(game, [press("space")])
        self.assertIsNone(game.dropped)
        self.assertEqual(len(game.keys), 4)

    def test_luck_is_not_worth_the_continent(self):
        def drop(seconds):
            game = self.waiting()
            game.held_for = seconds
            pin = pump.minigame.Actor("pin-red", 394, 190)
            for _ in game.show_where("giza", pin):
                self.step(game)
            return game.score
        self.assertLess(drop(0.5), 50)
        self.assertGreaterEqual(drop(3), 50)

    def test_after_lost_rounds_the_penguin_helps_sooner_and_the_same_cards_come_back(self):
        self.waiting(1)
        names = list(self.postcards.last[1])
        game = self.waiting(1, lost=2)
        self.assertEqual(game.goals[0], 60)
        self.assertEqual(self.postcards.last[1], names)
        for i in range(120):
            self.step(game)
        self.assertIn("I think it's in", game.penguin.bubble[0])

    def test_nothing_gets_dropped_before_some_stamps_are_off(self):
        game = pump.begin(self.begin(4))
        for i in range(60 * 6):
            self.step(game)
        self.assertIsNone(game.pin)
        self.assertIn("Take a stamp off", game.peel_key.text)
        for i in range(3):
            self.step(game, [press("e")])
        for i in range(60):
            self.step(game)
        self.assertTrue(game.pin)

    def test_leaving_the_stamps_on_is_worth_more(self):
        class Peeler(Traveler):
            def __call__(self, game):
                if game.pin and game.stamps and not game.dropped:
                    return [press("e")]
                return super().__call__(game)

        self.assertGreater(self.play(4, Traveler()).score, self.play(4, Peeler()).score + 100)

    def step(self, game, events=()):
        pump.minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": events, "n": 1})


class TheIsland(unittest.TestCase):
    def setUp(self):
        pump.load("ap-human-geo")

    def test_he_gives_the_stars_and_the_badge(self):
        seen = pump.run("talk:host", pump.answering(stars=3))
        self.assertEqual([(a["stars"], a["sticker"]) for a in pump.only(seen, "award")], [(3, "aphg-districts")])

    def test_the_notice_board_says_what_the_class_is(self):
        board = [s["text"] for s in pump.only(pump.run("talk:the_board"), "say")]
        self.assertEqual(len(board), 4)
        # it counts for the civics everybody needs, and he doesn't say it himself anymore
        self.assertIn("civics", " ".join(board))


if __name__ == "__main__":
    unittest.main()
