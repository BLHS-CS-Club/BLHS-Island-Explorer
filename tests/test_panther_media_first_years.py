"""Panther Media, the first two years: the chase on the pier, and What Would You Do?"""
import random
import unittest

from tests import pump
from tests.test_panther_media import begin, step, whole


class Chase(unittest.TestCase):
    def test_whoever_only_stands_there_loses_the_girl(self):
        game = whole(begin(1), lambda: {})
        self.assertLess(game.score, game.goals[0])
        self.assertEqual("film", game.phase)

    def test_there_is_always_a_way_through(self):
        """Big boxes never lie on all three lanes, because nobody can jump over those."""
        game, rows = begin(1), 0
        for i in range(60 * 90):
            step(game)
            for one in game.lies:
                if one.big and not one.kicked:
                    row = {o.y for o in game.lies if o.big and not o.kicked and abs(o.x - one.x) < 40}
                    rows += 1
                    self.assertLess(len(row), 3, round(game.time))
        self.assertTrue(rows)

    def test_the_goal_is_there_from_the_first_second(self):
        game, said = begin(1), []
        game.call = lambda text=None, *more, **how: said.append(text)
        for i in range(30):
            step(game)
        self.assertEqual(["Keep the girl inside the corners"], said)

    def test_he_only_looks_torn_while_he_is_torn(self):
        game, looks = begin(1), []
        while not game.over and len(looks) < 3:
            step(game)
            now = [part.picture for part in game.dragon[1:3]], game.arms.alpha, bool(game.loose)
            if not looks or looks[-1] != now:
                looks.append(now)
        whole_, torn = (["dragon_hump", "dragon_hump"], 0, False), (["hump-back", "hump-front"], 1, True)
        self.assertEqual(whole_, looks[0])
        self.assertIn(torn, looks)
        self.assertEqual(whole_, looks[-1])

    def test_the_closer_the_water_is_the_faster_it_goes_by(self):
        speeds = [much for top, much in __import__("take").SEA]
        self.assertEqual(sorted(speeds), speeds)
        self.assertEqual(18, len([row for row in begin(1).backs if row[0].startswith("sea") and row[2] in speeds]))

    def test_whoever_plays_behind_the_start_card_shows_it_right(self):
        """She's in the picture nearly all the time, he doesn't fall, and the card doesn't hide him."""
        random.seed(4)
        pump.load("panther-media")
        game = __import__("island").show(1)
        game._acting = True
        pump.begin(game)
        good = 0
        for i in range(60 * 14):
            step(game)
            good += game.good
            self.assertEqual(0, game.down, game.time)
            if game.time > 0.4:
                self.assertGreater(game.tx, 400)
        self.assertGreater(good, 60 * 14 * 0.7)


class Answers(unittest.TestCase):
    def test_somebody_makes_every_noise(self):
        """Whoever is loud is on the screen, and the ring hangs right around them."""
        game, loud = begin(2), []
        while not game.over:
            step(game)
            for ring in game.rings:
                if ring not in loud:
                    loud.append(ring)
                self.assertFalse(ring.who.gone, ring.word)
                self.assertTrue(-60 < ring.who.x < 700, (ring.word, ring.who.x))
                self.assertLess(abs(ring.x - ring.who.x), 40)
                self.assertLess(abs(ring.mid - ring.who.y + ring.who.z), 70)
        self.assertEqual({"ACHOO", "CLANG", "HONK", "LA LA LA", "WOOF", "RIIING"}, {ring.word for ring in loud})
        self.assertGreater(len(loud), 11)

    def test_the_line_at_home_never_gets_too_long(self):
        words = __import__("words")
        begin(2)
        line = words.Caption(299)
        line.show(["ASK", "HIM", "WOOF", "...", "OVER"] * 9)
        self.assertLess(line.long, 480)
        self.assertTrue(line.loud)
        self.assertTrue(line.line.text.endswith("ASK HIM WOOF ... OVER"))
        line.show([])
        self.assertEqual(("", 0, []), (line.line.text, line.live.alpha, line.loud))

    def test_every_word_can_be_caught(self):
        """All of them leave the golden corners, and the microphone gets there."""
        game, seen, free = begin(2), {}, set()
        while not game.over:
            step(game)
            for word in game.air:
                if word.t > 0:
                    seen[id(word)] = word
                    if not game.sees(word.x, word.y - 8) and 20 < word.x < 620 and 45 < word.y < 288:
                        free.add(id(word))
        self.assertEqual(__import__("words").TOTAL, game.all)
        self.assertEqual([], [word.text for n, word in seen.items() if n not in free])
        self.assertLess(game.score, game.goals[0])

    def ready(self):
        game = begin(2)
        while not game.frames:
            step(game)
        return game

    def test_whoever_holds_it_into_the_picture_loses_a_word(self):
        """The first answer is free, and after that it costs."""
        for tapes, less in (([], False), ([0], True)):
            game = self.ready()
            game.score, game.tapes = 5, tapes
            game.air.clear()
            frame = game.frames[0]
            for i in range(90):
                game.tx, game.ty = frame.x, frame.y
                step(game)
                if not game.frames or game.frames[0] is not frame:
                    break
            self.assertEqual(less, game.score < 5)

    def test_the_teal_circle_hangs_where_the_next_word_flies_by(self):
        """Whoever only follows it gets the first two stars, and it gets pale when he has it."""
        game, pale = begin(2), False
        while not game.over:
            if game.spot.alpha > 0:
                game.tx, game.ty = game.goal_x, game.goal_y
                self.assertFalse(game.sees(game.goal_x, game.goal_y) and game.air and game.time < 3)
            pale = pale or 0 < game.spot.alpha < 1
            step(game)
        self.assertTrue(pale)
        self.assertGreater(game.score, game.goals[0])

    def test_the_first_word_waits_for_him(self):
        game = self.ready()
        for i in range(240):
            game.tx, game.ty = 560, 100
            step(game)
        self.assertEqual("I LIVE", game.air[0].text)
        self.assertTrue(game.air[0].waits)

    def test_the_sign_and_the_key_never_lie_on_a_word_or_on_each_other(self):
        """He stands left of the circle and then under it, and nothing hides the word he has to get."""
        for away in ((-58, 8), (58, 0), (0, 60), (0, -50)):
            game, signs = self.ready(), 0
            game.used = "keys"
            for i in range(240):
                if game.spot.alpha:
                    game.tx, game.ty = game.goal_x + away[0], game.goal_y + away[1]
                step(game)
                key = (game.mic.x + game.tip.aside[0], game.mic.y + game.tip.aside[1] - 45)
                sign, word = (game.here.x, game.here.y - 9), [(w.x, w.y - 9) for w in game.air if w.waits and w.t > 0]
                if game.here.alpha:
                    signs += 1
                    for x, y in word + ([key] if game.tip.alpha else []):
                        self.assertTrue(abs(x - sign[0]) > 68 or abs(y - sign[1]) > 20, away)
                if game.tip.alpha:
                    for x, y in word:
                        self.assertTrue(abs(x - key[0]) > 20 or abs(y - key[1]) > 20, away)
            self.assertGreater(signs, 10)

    def test_there_is_no_sign_at_the_bell(self):
        game = begin(2)
        game.evening, game.missed, game.tapes = 1, 9, []
        game.talks(game.thor, "HI MOM", lambda i, t: (200 + 60 * i, 150), 3, 0.2)
        for i in range(60):
            game.guides(1 / 60)
            self.assertEqual(0, game.here.alpha)

    def test_a_noise_right_at_the_microphone_hurts(self):
        game = self.ready()
        game.score, game.hits, spot = 9, 1, (560, 120)      # the first time is free
        for i in range(60):
            game.tx, game.ty = spot
            step(game)
        game.noise("HONK", __import__("minigame").Actor("tuba-boy", *spot), 0)
        for i in range(70):
            step(game)
        self.assertGreater(game.deaf, 0)
        self.assertEqual(7, game.score)


if __name__ == "__main__":
    unittest.main()
