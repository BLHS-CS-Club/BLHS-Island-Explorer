"""Sign Language: whether both days can be won with the mouse and with the keys, and whether every sign moves the way the dictionaries say."""
import os
import random
import runpy
import sys
import unittest

from tests import pump
from tools import lazy, people

HOW = os.path.join(lazy.PLAYS, "asl.py")
YEARS = {1: ("monday", "Monday"), 2: ("contest", "Contest")}


def played(year, who, n):
    """A whole round of one year. n is even for somebody with the keys and odd for somebody with the mouse."""
    pump.load("asl")
    random.seed(1000 * n + 7)
    module, name = YEARS[year]
    game = getattr(__import__(module), name)(year)
    player = people.PEOPLE[who](n, runpy.run_path(HOW)["plays"]) if who in people.PEOPLE else lazy.PLAYERS[who](n)
    points, stars = lazy.play(game, player, 600)
    return game, points, stars


class TestBothDays(unittest.TestCase):
    def test_somebody_who_tries_gets_two_stars(self):
        for year in YEARS:
            for n in (0, 1):
                with self.subTest(year=year, keys=n == 0):
                    game, points, stars = played(year, "normal", n)
                    self.assertTrue(game.over)
                    self.assertGreaterEqual(stars, 2, "%d points" % points)
                    self.assertLess(game.time, 150 if year > 1 else 140, "that's too long for one year")

    def test_somebody_who_does_nothing_gets_nothing(self):
        for year in YEARS:
            with self.subTest(year=year):
                game, points, stars = played(year, "nothing", 0)
                self.assertTrue(game.over)
                self.assertEqual(stars, 0)

    def test_the_third_star_at_the_contest_is_only_for_a_very_good_round(self):
        for who, most in (("normal", 2), ("good", 3)):
            with self.subTest(who=who):
                rounds = [played(2, who, n)[2] for n in range(4)]
                self.assertEqual(max(rounds), most, rounds)

    def test_the_people_sit_between_the_two_hands(self):
        pump.load("asl")
        monday, seen = __import__("monday"), []
        begin = monday.Boat.begin
        monday.Boat.begin = lambda part: (begin(part), seen.append(part.hands.far))
        lazy.play(monday.Monday(1), lazy.PLAYERS["nothing"](0), 600)
        self.assertEqual(seen, [0], "BOAT has moved forward while it was signed")


class TestTheStory(unittest.TestCase):
    """Year 2. A door for the wind, a boat for the sea and a butterfly for a castle, and he runs from A to Z."""

    def tell(self, hands, watch=None, fresh=True):
        """Plays only the story. hands(night) says where they should be right now: over, under, front or None."""
        if fresh:
            pump.load("asl")
        contest, night = __import__("contest"), __import__("night")
        test = self

        class Story(contest.Contest):
            parts = night.Night, contest.Applause

        class Somebody:
            tick, down, mouse, was = 1, {}, None, None

            def do(self, game, now):
                part, events = game.part, []
                if getattr(part, "phase", None) in ("opening", "flashing", "closing") and int(now * 60) % 30 == 0:
                    events = [["press", "space"]]
                elif hasattr(part, "phase"):
                    want = {"over": "up", "under": "down", "front": "right", None: None}[hands(part)]
                    again = want == "up" and int(now * 60) % 15 == 0
                    if want and (want != self.was or again):
                        events = [["press", want]]
                    self.was, self.down = want, {want: now + 1} if want else {}
                    if watch:
                        watch(game, part)
                return events

        game = Story(2)
        lazy.play(game, Somebody(), 400)
        test.assertTrue(game.over)
        return game

    def test_the_right_hands_get_every_letter(self):
        def knows(night):
            if night.phase == "breathing":
                return "over" if night.breath == "in" else "front"
            for piece in night.pieces:
                if piece.done:
                    continue
                if piece.needs == "front":
                    return "front" if piece.state == "push" or piece.state == "out" and piece.curl.x - night.thor.x < 300 else None
                return piece.needs if piece.ahead < (165 if piece.needs == "over" else 60) else None
        self.assertGreaterEqual(self.tell(knows).letters, 25)

    def test_one_sign_for_everything_is_not_enough(self):
        for where in ("over", "under", "front", None):
            with self.subTest(where=where):
                self.assertLess(self.tell(lambda night: where).letters, 12)

    def test_hands_that_do_everything_at_once_end_up_in_a_knot(self):
        beat = [0]

        def wild(night):
            beat[0] += 1
            return ("over", "under", "front")[beat[0] // 8 % 3]
        self.assertLess(self.tell(wild).letters, 4)

    def test_the_story_never_stands_still(self):
        """Even when nobody presses anything the moon wakes up in the end, and there are never too many things on the stage."""
        most = []
        game = self.tell(lambda night: None, lambda game, night: most.append(len(game._all)))
        self.assertLess(game.time, 150)
        self.assertLess(max(most), 125)

    def test_he_takes_a_letter_where_he_is_and_not_behind_him(self):
        """A castle and the sea count when Thor is there, so the lamp is never more than a step away from him."""
        pump.load("asl")
        night = __import__("night")
        far, take = [], night.Night.take

        def taken(part, letter, lamp):
            if part.phase == "running" and dict(zip(night.LETTERS, [kind for kind, wait, much in night.WAY]))[letter] != "wind":
                far.append(abs(lamp.x - part.thor.x))
            take(part, letter, lamp)
        night.Night.take = taken

        def knows(part):
            piece = part.phase == "running" and part.next_one()
            return piece.needs if piece else None
        try:
            letters = self.tell(knows, fresh=False).letters
        finally:
            night.Night.take = take
        self.assertGreater(letters, 15)
        self.assertLess(max(far), 75)

    def test_the_key_hangs_there_for_everything_that_comes(self):
        seen, last = {}, [None]

        def watch(game, night):
            piece = night.phase == "running" and night.next_one()
            # the key is there one picture after the thing
            new, last[0] = piece is not last[0], piece
            if piece and not new:
                seen.setdefault(piece.needs, set()).add(night.plate.text[1:].partition("]")[0])
        self.tell(lambda night: None, watch)
        self.assertEqual({needs: keys - {""} for needs, keys in seen.items()}, {"front": {"right"}, "under": {"down"}, "over": {"up"}})

    def test_there_is_something_in_the_way_for_every_letter(self):
        pump.load("asl")
        night = __import__("night")
        self.assertEqual(len(night.WAY), 22)
        self.assertEqual({kind for kind, wait, much in night.WAY}, set(night.KINDS))


class TestTheSigns(unittest.TestCase):
    """Where each one comes from is written over it in hands.py. A sign that moves another way is another word."""

    def setUp(self):
        pump.load("asl")
        self.signs = __import__("hands").SIGNS

    def test_every_hand_has_a_picture(self):
        for name, (ways, order) in self.signs.items():
            for picture in {hand[0] for way in ways for hand in way}:
                self.assertTrue(os.path.isfile(os.path.join(sys.path[0], "art", picture + ".png")), "%s needs %s" % (name, picture))
            self.assertLess(max(order), len(ways), name)

    def test_the_left_hand_stays_where_it_is_in_door_and_school(self):
        for name in ("door", "school"):
            self.assertEqual(len({way[1] for way in self.signs[name][0]}), 1, name)

    def test_the_right_one_goes_twice_in_door_school_butterfly_and_applause(self):
        for name in ("door", "school", "butterfly", "applause"):
            self.assertEqual(self.signs[name][1].count(1), 2, name)

    def test_snow_never_goes_up_again(self):
        ways, order = self.signs["snow"]
        for hand in (0, 1):
            high = [ways[i][hand][2] for i in order]
            self.assertEqual(high, sorted(high, reverse=True))
            self.assertGreater(high[0], high[-1])

    def test_we_see_both_hands_from_the_front(self):
        # so the right one is on our left, also when the palms look up in BOOK. only BUTTERFLY is crossed
        for name in ("door", "snow", "book", "applause"):
            for right, left in self.signs[name][0]:
                self.assertLess(right[1], left[1], name)
        for right, left in self.signs["butterfly"][0]:
            self.assertGreater(right[1], left[1])

    def test_a_book_opens_twice(self):
        ways, order = self.signs["book"]
        self.assertEqual([order[i:i + 2] for i in range(len(order) - 1)].count((1, 0)), 2)
        self.assertEqual({hand[0] for hand in ways[1]}, {"hand_book_shut"})


if __name__ == "__main__":
    unittest.main()
