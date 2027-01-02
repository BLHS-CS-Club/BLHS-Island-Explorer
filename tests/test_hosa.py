"""HOSA: the needle, the stethoscope and the beat do what the start card says, and every special moment comes."""
import math
import os
import random
import runpy
import unittest
import unittest.mock

import minigame
from tests import pump
from tools import lazy, people

ISLE = next(os.path.join(r, "hosa") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "hosa")))


def begin(year):
    random.seed(1)
    pump.load("hosa")
    game = __import__("island").hospital(year)
    pump.begin(game)
    return game


def wait(game, seconds, until=None):
    """Lets some time go by, or goes on until something is true."""
    for step in range(round(seconds * 60)):
        if until and until():
            return True
        minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1})
    return bool(until and until())


def tap(game, key="space"):
    minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [["press", key]], "n": 1})


def whole_round(year, who="good", n=0):
    """One of the test players plays a whole year."""
    random.seed(5 + n)
    pump.load("hosa")
    game = __import__("island").hospital(year)
    plays = runpy.run_path(os.path.join(os.path.dirname(__file__), "plays", "hosa.py"))["plays"]
    seen = []
    call, say = game.call, minigame.Actor.say
    game.call = lambda text=None, *rest, **more: (seen.append(text), call(text, *rest, **more))[1]
    minigame.Actor.say = lambda self, text, *rest, **more: (seen.append(text), say(self, text, *rest, **more))[1]
    try:
        lazy.play(game, people.PEOPLE[who](n, plays), 200)
    finally:
        minigame.Actor.say = say
    return game, seen


class Everything(unittest.TestCase):
    def test_nothing_goes_wrong_before_somebody_does_something(self):
        for year in (1, 2, 3, 4):
            game = begin(year)
            wait(game, 25)
            self.assertFalse(game.over)
            self.assertIsNone(game.clock)
            self.assertEqual(0, game.score)
            self.assertEqual(0, getattr(game, "lost", 0))

    def test_every_year_ends_with_all_of_its_moments(self):
        """A good player gets three stars in less than two minutes, in one year with the keys and in the next with the mouse."""
        moments = {1: ["Push him over so he lies down", "The hut! His foot can rest there"],
                   2: ["Fly into his mouth", "Bless you!", "Ophthalmologist."],
                   3: ["Point at one person to call 911", "They're too fast. Stay with your ring", "Hold Space, let go at green",
                       "Stand clear. Don't touch anything", "They're all counting with you"],
                   4: ["Somebody left prints. Follow them", "That's her! Jump where she jumps", "Stand still when she looks",
                       "Drive to her kittens and pick them up", "Press when the needle is on a dot"]}
        for year in moments:
            game, seen = whole_round(year, "good", {1: 1, 2: 2, 3: 1, 4: 0}[year])
            self.assertTrue(game.over, year)
            self.assertEqual(3, game.stars, (year, game.score))
            self.assertTrue(60 < game.time < 120, (year, game.time))
            for text in moments[year]:
                self.assertIn(text, seen, year)


class BigAnkle(unittest.TestCase):
    """Year 1, the giant ankle."""

    def test_all_four_letters_come(self):
        game, seen = whole_round(1)
        self.assertTrue(game.over)
        for word in ("REST", "ICE", "COMPRESSION", "ELEVATION"):
            self.assertTrue(any(text and text.startswith(word) for text in seen), word)
        self.assertGreaterEqual(game.score, game.goals[1])

    def test_whoever_does_nothing_gets_nothing(self):
        game = begin(1)
        self.assertTrue(wait(game, 200, lambda: game.over))
        self.assertLess(game.score, game.goals[0] / 2)

    def test_the_letters_are_really_gone_on_the_way_down(self):
        # a letter you can't see still had a bright rim and a light, and they hung in the sky as empty squares
        game = begin(1)
        self.assertTrue(wait(game, 90, lambda: game.part == "ice"))
        game.pops("r")
        self.assertTrue(wait(game, 90, lambda: game.ride))
        for block in game.ices.values():
            self.assertEqual((block.alpha, bool(block.lit), block.shines), (0, False, 0))
        self.assertTrue(wait(game, 60, lambda: game.over))
        self.assertTrue(game.ices["r"].lit and game.ices["r"].alpha == 1)
        self.assertFalse(game.ices["i"].lit)

    def test_the_snowman_goes_when_the_ice_is_over(self):
        game = begin(1)
        self.assertTrue(wait(game, 90, lambda: game.part == "ice"))
        game.run(game.blows())
        self.assertTrue(wait(game, 5, lambda: game.snowman))
        man, game.minutes = game.snowman, 20
        self.assertTrue(wait(game, 5, lambda: game.part == "wrap"))
        self.assertTrue(man.gone)
        self.assertEqual((game.thor.alpha, game.cold), (1, 0))

    def test_whoever_shakes_himself_out_of_the_snowman_is_really_out(self):
        game = begin(1)
        self.assertTrue(wait(game, 60, lambda: game.part == "ice"))
        men, blows = [], game.blows
        for i in range(2):
            # two in the face at once, and there's still only one snowman
            game.run(blows())
            game.run(blows())
            self.assertTrue(wait(game, 3, lambda: game.snowman))
            self.assertEqual(game.thor.alpha, 0)
            men.append(game.snowman)
            for n in range(8):
                tap(game)
                wait(game, 0.12)
            self.assertIsNone(game.snowman)
            self.assertEqual(game.thor.alpha, 1)
            wait(game, 2)
        self.assertTrue(all(man.gone for man in men))
        self.assertIsNone(game.snowman)

    def test_doing_what_the_plate_says_gets_the_icicle_down(self):
        # he reads the plate, needs a moment, and then does only that. it has to work in all three places
        for place in (312, 350, 388):
            for hold in (0.15, 0.7):
                game = begin(1)
                self.assertTrue(wait(game, 90, lambda: game.part == "ice"))
                there = []
                with unittest.mock.patch.object(random, "choice", lambda options: place if 312 in options else options[0]):
                    for turn in range(60):
                        key = game.tip.text.partition("]")[0][1:]
                        arrow = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}.get(key)
                        wait(game, 0.5)
                        if key == "space":
                            tap(game)
                        elif key:
                            for step in range(round(hold * 60)):
                                minigame._step(game, {"h": (key,), "m": arrow, "p": None, "e": [], "n": 1})
                        if game.icicle and game.icicle.lit:
                            there.append(turn)
                        elif there:
                            break
                self.assertTrue(there, (place, hold))
                self.assertIsNone(game.icicle, (place, hold))
                self.assertLess(len(there), 8, (place, hold))

    def test_theres_no_hole_in_the_bandage_when_a_strip_comes_loose(self):
        game = begin(1)
        self.assertTrue(wait(game, 90, lambda: game.part == "wrap"))
        for n in range(3):
            game.winds(1)
            game.winds(8)
        game.winds(4)
        loose = game.wraps.pop()
        game.run(game.falls_off(loose))
        game.winds(8)
        self.assertEqual([strip.up for strip in game.wraps], [92, 105, 118])

    def test_the_sign_leaves_his_foot_free(self):
        # more than one line on top covers his toes, and those are what you have to keep up
        game, seen = whole_round(1)
        for text in seen:
            if text and text.startswith("ELEVATION"):
                self.assertLess(len(text), 32)


    def test_a_key_hangs_there_in_every_part(self):
        game, keys = begin(1), {}
        show = game.tip.show

        def shown(key=None, word="", now=True):
            keys.setdefault("ride" if game.ride else game.part, set()).add(key)
            show(key, word, now)
        game.tip.show = shown
        self.assertTrue(wait(game, 200, lambda: game.over))
        self.assertIn("right", keys["rest"])
        for part, key in (("ice", "space"), ("wrap", "right"), ("push", "right"), ("ride", "space")):
            self.assertIn(key, keys[part], part)

    def test_a_jump_that_misses_says_why(self):
        game, said = begin(1), []
        game.float = lambda text, *rest: said.append(text)
        wait(game, 1)
        tap(game)
        wait(game, 1)
        self.assertIn("Too far left", said)

    def test_the_first_snowball_in_his_face_is_for_free(self):
        game = begin(1)
        self.assertTrue(wait(game, 60, lambda: game.part == "ice"))
        game.score = 50
        game.run(game.blows())
        wait(game, 4)
        self.assertEqual(50, game.score)
        game.run(game.blows())
        wait(game, 1)
        self.assertEqual(35, game.score)


class Letters(unittest.TestCase):
    """Year 2, the words inside the bear."""

    def inside(self, word="COUGH"):
        """He's got to this word, and the ones before it are done."""
        game = begin(2)
        self.assertTrue(wait(game, 20, lambda: game.part == "word"))
        for step in range(900):
            if game.word == word and game.part == "word" and game.free:
                return game
            right = next((b for b in game.free if b.letter == game.wants), None) if game.part == "word" else None
            if right:
                game.picks(right)
            wait(game, 0.1)
        self.fail("he never got to " + word)

    def test_the_right_letter_cools_him_down(self):
        game = self.inside()
        was, right = game.temp, next(b for b in game.free if b.letter == "C")
        game.x, game.y, game.vx, game.vy = right.x, 200 - right.z, 0, 0
        wait(game, 0.1)
        self.assertEqual("".join(b.letter for b in game.string), "C")
        self.assertLess(game.temp, was)

    def test_a_letter_he_cant_find_turns_gold_and_stands_on_the_board(self):
        game = self.inside()
        self.assertEqual(game.rack.next.alpha, 0)
        self.assertNotIn("gold-c", [b.picture for b in game.free])
        wait(game, 3.6)
        self.assertEqual([b.letter for b in game.free if b.picture.startswith("gold")], ["C"])
        self.assertEqual(game.rack.next.picture, "gold-c")
        self.assertGreater(game.rack.next.alpha, 0.4)
        game.picks(next(b for b in game.free if b.letter == "C"))
        wait(game, 0.1)
        self.assertEqual(game.string[0].picture, "bead-c")
        self.assertFalse([b for b in game.free if b.picture.startswith("gold")])

    def test_after_a_lost_round_a_letter_cools_him_down_more(self):
        cooler = []
        for lost in (0, 2):
            game = self.inside()
            game.lost_rounds, game.temp = lost, 103
            game.picks(next(b for b in game.free if b.letter == "C"))
            cooler.append(103 - game.temp)
        self.assertGreater(cooler[1], cooler[0])

    def test_the_fever_is_in_front_of_the_letters(self):
        game = self.inside()
        self.assertGreater(game.says.y, max(b.y for b in game.free))

    def test_a_germ_that_comes_close_shows_the_key(self):
        game = self.inside()
        game.germ_comes(0)
        germ = game.germs[0]
        germ.x, germ.z = game.x + 60, germ.y - game.y
        wait(game, 0.1)
        self.assertIn("space", game.space.text)
        game.puffs(germ, True)
        wait(game, 0.3)
        self.assertEqual(game.space.text, "")

    def test_the_board_never_spells_it_wrong(self):
        """Whatever the germs and the white cells do, it's always the start of the real word, on the board and on his string."""
        for seed in range(3):
            game = self.inside("PNEUMONIA")
            random.seed(seed)
            while game.word == "PNEUMONIA" and game.part == "word":
                right = next((b for b in game.free if b.letter == game.wants), None)
                if right and random.random() < 0.02:
                    game.picks(right)
                for germ in game.germs:
                    if not germ.loot and game.string and random.random() < 0.02 and not game.cells.has:
                        game.steals(germ, game.string[-1])
                        break
                self.assertEqual("".join(t.picture[-1] for t in game.rack.tiles).upper(), "PNEUMONIA"[:game.n])
                self.assertEqual("".join(b.letter for b in game.string), "PNEUMONIA"[:game.n])
                wait(game, 1 / 60)

    def test_a_white_cell_brings_only_one_letter(self):
        game = self.inside()
        was = game.temp
        self.assertFalse(wait(game, 7, lambda: game.n > 0))
        self.assertTrue(wait(game, 1.4, lambda: len([c for c in game.cells.all if c.x < 640]) == 5 or game.cells.runs))
        self.assertTrue(wait(game, 5, lambda: game.n == 1))
        self.assertEqual((game.string[0].letter, game.rack.tiles[0].mine, game.wants, game.temp), ("C", False, "O", was))
        wait(game, 2)
        self.assertEqual(game.n, 1)

    def test_whoever_gets_there_first_has_it_himself(self):
        game = self.inside()
        self.assertTrue(wait(game, 12, lambda: game.cells.runs))
        game.picks(next(b for b in game.free if b.letter == "C"))
        wait(game, 2.5)
        self.assertEqual((game.rack.tiles[0].mine, game.helped, game.cells.runs), (True, 0, None))

    def test_it_keeps_the_letter_when_he_finds_another_one(self):
        game = self.inside("PNEUMONIA")
        game.stolen = 2                         # so no germ takes one in between
        while game.wants != "N":
            game.picks(next(b for b in game.free if b.letter == game.wants))
        self.assertTrue(wait(game, 14, lambda: game.cells.has))
        self.assertEqual(game.cells.has.letter, "N")
        game.adds("N")
        game.picks(game.free[-1])
        wait(game, 1)
        self.assertEqual("".join(b.letter for b in game.string), "PNEUMONIA"[:game.n])

    def test_a_word_loses_two_letters_and_no_more(self):
        game = self.inside("PNEUMONIA")
        for i in range(3):
            game.picks(next(b for b in game.free if b.letter == game.wants))
        self.assertTrue(wait(game, 30, lambda: game.stolen or game.helped))
        self.assertLessEqual(game.stolen, 2)

    def test_whoever_is_late_only_flies_through_the_heart(self):
        game = self.inside("PNEUMONIA")
        # it's already the 72nd second, and he needed four for every letter
        game.time, game.spent, game.got = 72, 40, 10
        game.since = game.begun = game.time
        self.assertTrue(wait(game, 40, lambda: game.word == "OPHTHALMOLOGIST" and game.part == "word" and game.rack))
        self.assertNotIn("RHYTHM", game.done)
        self.assertEqual((game.many, [t.picture for t in game.rack.given]), (9, ["gold-l", "gold-o", "gold-g", "gold-i", "gold-s", "gold-t"]))

    def test_what_a_word_means_stands_where_nobody_flies(self):
        game = self.inside()
        game.y = 272
        for bead in game.free:
            bead.z = 200 - 266
        wait(game, 1.2)
        self.assertLessEqual(max([game.y] + [200 - bead.z for bead in game.free]), 247)

    def test_a_wrong_one_makes_him_hotter(self):
        game = self.inside()
        game.temp = 102
        wrong = next(b for b in game.free if b.letter == "K")
        wrong.new = 0
        game.bonks(wrong)
        self.assertAlmostEqual(game.temp, 102.1)
        game.bonks(wrong)
        game.bonks(wrong)
        self.assertAlmostEqual(game.temp, 102.4)        # the third one in a row costs double
        self.assertEqual(game.wants, "C")

    def test_a_germ_takes_the_last_letter_and_he_gets_it_back(self):
        game = self.inside()
        game.picks(next(b for b in game.free if b.letter == "C"))
        game.germ_comes(0)
        game.steals(game.germs[0], game.string[-1])
        self.assertEqual(game.wants, "C")
        game.puffs(game.germs[0], True)
        self.assertTrue(any(b.letter == "C" for b in game.free))

    def test_the_board_shows_every_letter_he_has(self):
        game = self.inside()
        self.assertEqual((game.rack.many, len(game.rack.tiles)), (5, 0))
        for c in "CO":
            game.picks(next(b for b in game.free if b.letter == c))
        self.assertEqual([t.picture for t in game.rack.tiles], ["bead-c", "bead-o"])
        game.bonks(next(b for b in game.free if b.letter == "K"))
        self.assertEqual((len(game.rack.tiles), len(game.rack.falls)), (2, 1))
        game.germ_comes(0)
        game.steals(game.germs[0], game.string[-1])
        self.assertEqual(len(game.rack.tiles), 1)
        wait(game, 2)
        self.assertEqual(game.rack.falls, [])

    def test_the_whole_word_stays_in_the_picture_and_lights_up(self):
        for word in ("COUGH", "OPHTHALMOLOGIST"):
            game = self.inside()
            game.rack.go()
            game.rack = type(game.rack)(game, word)
            wait(game, 1.5)
            for i in range(len(word)):
                x, y = game.rack.slot(i)
                self.assertTrue(30 < x < 610 and 30 < y < 60, (word, i, x, y))
        game = self.inside()
        for c in "COUGH":
            game.picks(next(b for b in game.free if b.letter == c))
        self.assertTrue(wait(game, 3, lambda: all(t.up or t.picture != "bead-" + c for t, c in zip(game.rack.tiles, "cough"))))
        self.assertEqual([t.picture for t in game.rack.tiles][:3], ["gold-c", "gold-o", "gold-u"])

    def test_he_flies_in_front_of_the_face_till_hes_in_the_mouth(self):
        game = begin(2)
        self.assertTrue(wait(game, 6, lambda: game.free_to_go and game.part == "bed"))
        self.assertGreater(min(game.thor.y, game.glass.y), max(game.face.y, game.mouth.y, game.cover.y))
        self.assertTrue(wait(game, 12, lambda: game.part == "word"))
        self.assertEqual((game.thor.alpha, game.glass.alpha), (1, 1))

    def test_the_bulbs_go_down_while_he_looks_for_letters(self):
        game = self.inside()
        wait(game, 2.5)
        self.assertLess(game.place.bulbs[0].alpha, 0.35)

    def test_every_word_gets_spelled(self):
        game, seen = whole_round(2)
        self.assertTrue(game.over)
        for word in ("FEVER", "COUGH", "PNEUMONIA", "RHYTHM", "OPHTHALMOLOGIST"):
            self.assertIn(word, game.done)
        self.assertLess(game.temp, 100.4)

    def test_whoever_does_nothing_stays_at_104(self):
        game = begin(2)
        self.assertTrue(wait(game, 200, lambda: game.over))
        self.assertGreater(game.temp, 102)


class Hearts(unittest.TestCase):
    """Year 3: the numbers are the ones people learn, and the hall comes over to whoever keeps his own beat."""

    def until(self, game, mode, seconds=60):
        """Plays right until that part of the round has come."""
        for step in range(seconds * 60):
            if game.mode == mode:
                return
            keys = []
            if game.mode == "push" and (game.beat.last < 0 or round(game.beat.count) > game.beat.last and abs(game.beat.count % 1 - 0.09) < 0.02):
                keys = [["press", "space"]]
            elif game.mode in ("tap", "point", "button") and step % 30 == 0:
                keys = [["press", "space"]]
            hold = ("space",) if game.breath and game.let_go is None and game.blow < 1 else ()
            minigame._step(game, {"h": hold, "m": (0, 0), "p": None, "e": keys, "n": 1})
        self.fail("%s never came" % mode)

    def test_the_beat_is_right_for_a_real_person_too(self):
        """100 to 120 a minute, that's what people learn."""
        begin(3)
        module = __import__("beat")
        self.assertTrue(100 <= module.SPEED <= 120)
        beat = module.Beat(0, 0)
        beat.begin()
        self.assertIn(beat.press(), ("neat", "good"))
        self.assertEqual("too fast", beat.press())
        hits = 0
        for step in range(60 * 60):
            beat.step(1 / 60)
            if abs((beat.count - round(beat.count)) * 60 / module.SPEED - beat.LATE) < 0.01 and round(beat.count) > beat.last:
                hits += beat.press() == "neat"
        self.assertTrue(108 <= hits <= 111, hits)

    def test_three_right_ones_bring_five_people_over_and_a_wrong_one_loses_them(self):
        game = begin(3)
        self.until(game, "push")
        for b in game.blocks:
            b.goes("theirs")
        game.fast = 150
        for i in range(3):
            self.assertEqual(0, game.mine())
            game.pushes(True)
        self.assertEqual(1, game.mine())
        game.off("Too early")
        self.assertEqual(0, game.mine())
        for i in range(15):
            game.pushes(True)
        self.assertEqual(5, game.mine())
        self.assertEqual(0, game.fast)

    def test_a_pad_only_sticks_while_the_hands_are_up(self):
        game = begin(3)
        self.until(game, "pads", 90)
        self.assertTrue(wait(game, 4, lambda: game.pad is not None and not game.flying))
        game.pad.x = game.goal_at.x
        game.beat.count = 40.1
        points = game.score
        game.sticks()
        self.assertFalse(game.stuck)
        # he holds it there, and it sticks by itself once they're up
        self.assertTrue(wait(game, 0.3, lambda: game.stuck))
        wait(game, 0.1)
        self.assertTrue(0 < game.score - points < 70 * game.times)

    def test_nobody_touches_the_bear_when_the_machine_talks(self):
        game = begin(3)
        self.until(game, "clear", 110)
        points = game.score
        wait(game, 1)
        tap(game)
        self.assertLess(game.score, points)
        self.assertFalse(wait(game, 1.8, lambda: game.mode == "button"))
        self.assertTrue(wait(game, 0.5, lambda: game.mode == "button"))
        self.assertGreater(game.score, points)

    def test_somebody_who_never_stops_pushing_gets_pulled_away(self):
        """After the third touch it goes on, only without the points."""
        game = begin(3)
        self.until(game, "clear", 110)
        points, since = game.score, game.time
        while game.mode != "button":
            tap(game)
            wait(game, 0.1)
            self.assertLess(game.time - since, 6)
        self.assertLess(game.score, points)

    def test_it_starts_slowly_and_gets_faster_once_he_can_do_it(self):
        game = begin(3)
        self.until(game, "push")
        tap(game)
        wait(game, 1)
        self.assertEqual(game.tempo / 2, game.beat.speed)
        game.learned = 3
        self.assertTrue(wait(game, 2, lambda: game.beat.speed == game.tempo))

    def test_close_to_the_beat_counts_half_and_says_what_was_off(self):
        game = begin(3)
        self.until(game, "push")
        game.beat.speed, game.beat.help = game.tempo, 1
        for count, word in ((3.7, "A bit early"), (4.45, "A bit late")):
            game.beat.last, game.beat.count, points, good = int(count + 0.5) - 1, count, game.score, game.count
            game.hit()
            self.assertEqual(word, game.verdict.text)
            self.assertGreater(game.score, points)
            self.assertEqual(good, game.count)

    def test_the_ring_never_goes_away_before_he_is_alone(self):
        game = begin(3)
        self.until(game, "push")
        for i in range(40):
            game.beat.last, game.beat.count = i, i + 1.09
            game.hit()
        self.assertTrue(game.beat.shown())

    def test_a_lost_round_makes_it_slower_but_still_right_for_a_person(self):
        game = begin(3)
        module = __import__("beat")
        self.assertEqual(module.SPEED, game.tempo)
        game.lost_rounds = 2
        game.start()
        self.assertEqual(100, game.tempo)
        self.assertGreater(game.beat.wider, 0)

    def test_whoever_loses_the_beat_hears_it_again(self):
        game = begin(3)
        self.until(game, "alone", 130)
        for i in range(8):
            tap(game)
            wait(game, 0.3)
        self.assertGreater(game.claps, 0)
        self.assertTrue(game.beat.shown())


class UnderHisBed(unittest.TestCase):
    """Year 4: her prints, the robot vacuum behind him, and the cat."""

    def setUp(self):
        self.game = begin(4)
        self.goes_on(lambda: self.game.mode == "photo")
        tap(self.game)
        self.goes_on(lambda: self.game.mode == "run")

    def goes_on(self, until, seconds=20, held=("right",)):
        for step in range(seconds * 60):
            if until():
                return
            minigame._step(self.game, {"h": held, "m": (1 if held else 0, 0), "p": None, "e": [], "n": 1})
        self.fail("that never came")

    def test_only_one_trail_is_hers(self):
        self.assertTrue(self.game.old[0].helps)
        for f in self.game.old:
            for p in f.trail:
                self.assertEqual((p.z > 0) == f.up, p.picture == "print_cat")

    def jumps(self):
        toy = self.game.toys[0]
        self.goes_on(lambda: toy.x - self.game.thor.x < 62)
        tap(self.game)
        self.goes_on(lambda: toy.passed)

    def test_a_tap_gets_him_over_a_toy(self):
        score = self.game.score
        self.jumps()
        self.assertGreaterEqual(self.game.score, score + 5)

    def test_holding_it_gets_him_up_on_the_books(self):
        game, f = self.game, self.game.old[0]
        self.assertTrue(f.up)
        self.jumps()
        self.goes_on(lambda: f.left - game.thor.x < 92)
        minigame._step(game, {"h": ("space",), "m": (0, 0), "p": None, "e": [["press", "space"]], "n": 1})
        self.goes_on(lambda: game.thor.x > f.left + 40, held=("space",))
        self.goes_on(lambda: game.thor.x > f.middle)
        self.assertEqual(84, game.high)
        self.assertEqual(1, game.right)

    def test_the_wrong_way_costs_something_and_then_hers_shine(self):
        game, f = self.game, self.game.old[0]
        game.score, gap = 100, game.gap
        game.decides(f, f.up)
        self.assertEqual(130, game.score)
        self.assertGreater(game.gap, gap)
        self.goes_on(lambda: len(game.old) > 1)
        game.score, gap = 100, game.gap
        # the first one is free
        game.decides(f, not f.up)
        self.assertEqual(100, game.score)
        f = game.old[1]
        game.score, gap = 100, game.gap
        game.decides(f, not f.up)
        self.assertEqual(70, game.score)
        self.assertLess(game.gap, gap)
        self.assertTrue(game.old[1].helps)

    def test_the_key_hangs_over_him_until_he_can_do_it(self):
        game, toy = self.game, self.game.toys[0]
        self.goes_on(lambda: toy.x - game.thor.x < 300, held=())
        self.assertEqual("[space] Jump", game.tip.text)
        self.assertFalse(game.tip.now)
        self.goes_on(lambda: toy.x - game.thor.x < 80, held=())
        self.assertTrue(game.tip.now)
        game.jumped = 3
        wait(game, 0.05)
        self.assertNotIn("] Jump", game.tip.text)
        # he runs into it, so the key comes back, and the first one is free
        game.score = 50
        self.goes_on(lambda: toy.passed, held=())
        self.assertGreaterEqual(game.score, 50)
        self.assertEqual(0, game.jumped)

    def test_the_photo_gets_one_that_is_not_hers_next_to_it(self):
        game = self.game
        self.assertIsNone(game.other)
        game.shows("print_dog")
        self.assertNotEqual(game.photo.x, game.other.x)

    def test_it_runs_slower_after_a_lost_round(self):
        game = self.game
        fast = game.speed
        game.easy = 0.86
        wait(game, 0.05)
        self.assertLess(game.speed, fast * 0.9)

    def test_the_light_waits_until_the_vacuum_lets_him_go(self):
        """It had him by the tail when the light went out, and then there was no vacuum any more."""
        game = self.game
        game.made = __import__("under").FORKS
        game.run(game.caught())
        for f in game.forks[:]:
            game.forks.remove(f)
        self.goes_on(lambda: game.mode == "dark", 10, ())
        self.assertIsNone(game.vac)

    def test_nobody_gets_caught_behind_the_last_trail(self):
        game = self.game
        game.made = __import__("under").FORKS
        for f in game.forks:
            f.done = True
        game.gap = game.near = 10
        wait(game, 0.2)
        self.assertEqual("run", game.mode)
        self.assertGreaterEqual(game.near, 44)

    def test_hopping_over_nothing_only_stirs_up_the_dust(self):
        """Once is fine. The second one in a row costs 10, and a hop over something starts it all over."""
        game = self.game
        for one in game.toys + game.tufts:
            one.remove()
        game.toys, game.tufts, game.forks, game.next, game.score = [], [], [], 1e9, 200
        for good, left in ((False, 200), (False, 190), (False, 150), (False, 80), (True, 80), (False, 80), (False, 70)):
            tap(game)
            self.goes_on(lambda: game.airborne)
            game.useful = good
            self.goes_on(lambda: not game.airborne)
            self.assertEqual(left, game.score)

    def test_she_hisses_when_he_moves_while_she_looks(self):
        game = self.game
        self.goes_on(lambda: game.mode == "sneak", 150)
        self.goes_on(lambda: game.open_ and game.hissed <= 0, 8, ())
        game.score = 50
        self.goes_on(lambda: game.hissed > 0, 2)
        self.assertEqual(40, game.score)

    def test_his_pupils_stay_in_his_eyes_in_the_morning(self):
        """They were over the white once, so he rolled his eyes at the kitten on his nose."""
        far, step = [], minigame._step

        def looks(game, *rest):
            got = step(game, *rest)
            face = [a for a in game._all if a.picture == "giant_face"]
            for one in [a for a in game._all if a.picture == "giant_pupil"] if face else ():
                side = 51 if one.x > face[0].x else -49
                far.append(math.sqrt((one.x - face[0].x - side) ** 2 + (one.y - one.z - 9 - face[0].y + 103) ** 2))
            return got

        minigame._step = looks
        try:
            whole_round(4)
        finally:
            minigame._step = step
        self.assertGreater(len(far), 100)
        self.assertLess(max(far), 9)


if __name__ == "__main__":
    unittest.main()
