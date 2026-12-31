"""Theatre: a reflection, a broom, a speech where only the words count that he knows, and a forest that nobody may see walking."""
import os
import random
import re
import unittest

import minigame
from tests import pump
from tools import manifest

ISLE = next(os.path.join(r, "theatre") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "theatre")))
HANDS = {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}


def begin(year, lost=0, part=None):
    """A game of that year. lost is how many rounds he lost before, and part is the only thing that happens in it."""
    random.seed(1)
    pump.load("theatre")
    game = __import__("island").lesson(year)
    game.lost_rounds = lost
    if part:
        game.play = lambda: part(game)
    pump.begin(game)
    return game


def keys(game):
    """The keys on the screen that he can see."""
    return [key for a in game._all if isinstance(a, minigame.Words) and a.alpha > 0.4 for key in re.findall(r"\[(\w+)\]", a.text)]


def moves(what, x=0):
    """The count only does this one thing."""
    def play(game):
        game.mode = "waltz"
        yield from game.does(what, x, 0.35)
    return play


def wait(game, seconds, *keys):
    """Lets some time go by, and holds down these keys."""
    for step in range(round(seconds * 60)):
        minigame._step(game, dict(HANDS, h=keys))


def tap(game, key):
    minigame._step(game, dict(HANDS, h=(key,), e=[["press", key]]))


def walk(game, key):
    """One step with this arrow held down."""
    minigame._step(game, dict(HANDS, h=(key,), m=(-1 if key == "left" else 1, 0), e=[] if game.held(key) else [["press", key]]))


def wait_for(game, what, most=60):
    for step in range(most * 60):
        if what():
            return True
        minigame._step(game, HANDS)
    return False


class Theatre(unittest.TestCase):
    def test_nothing_goes_wrong_before_somebody_does_something(self):
        for year in (3, 4):
            game = begin(year)
            wait(game, 60)
            self.assertFalse(game.over, year)
            self.assertIsNone(game.clock, year)
            self.assertEqual(0, game.score, year)

    # ---- the mirror

    def test_a_reflection_that_only_stands_there_gets_no_star(self):
        """also not after two lost rounds, when the first star only costs 60 percent"""
        for lost in (0, 2):
            game = begin(1, lost)
            wait(game, 190)
            self.assertLess(game.score, game.goals[0] * 0.6)

    def test_pressing_everything_gets_no_star(self):
        for lost in (0, 2):
            game = begin(1, lost)
            for step in range(170 * 15):
                key = random.choice(("up", "down", "left", "right", "space"))
                tap(game, key)
                wait(game, 0.05, key)
            self.assertLess(game.score, game.goals[0] * 0.6)

    def test_the_key_he_needs_hangs_there_before_the_count_does_it(self):
        """a teacher got stuck, because he only had a third of a second and nobody told him the key"""
        for what, key in (("jump", "up"), ("duck", "down"), ("cape", "space")):
            game = begin(1, part=moves(what))
            self.assertTrue(wait_for(game, lambda: key in keys(game), 3), what)
            seen, pale = game.time, not game.lit
            self.assertTrue(wait_for(game, lambda: game.due[0][2], 3))
            self.assertGreater(game.time - seen, 0.5)
            self.assertTrue(pale and game.lit)         # and it lights up just before it's time
            tap(game, key)
            wait(game, 0.1)
            self.assertNotIn(key, keys(game))

    def test_the_arrow_goes_to_where_the_count_goes(self):
        for x, key in ((220, "left"), (420, "right")):
            game = begin(1, part=moves("go", x))
            self.assertTrue(wait_for(game, lambda: keys(game) == [key], 3))
            wait_for(game, lambda: game.lit, 3)
            for step in range(90):                     # he holds the arrow way too long and still doesn't run past it
                walk(game, key)
            self.assertEqual(x, game.thor.x)
            self.assertEqual([], keys(game))
            self.assertGreater(game.score, 0)
            wait(game, 0.1)
            for step in range(30):                     # and when he presses it again he goes on
                walk(game, key)
            self.assertNotEqual(x, game.thor.x)

    def test_a_little_late_counts_half_and_way_too_late_does_not_count(self):
        for late, points in ((0, 10), (0.35, 5), (1.2, 0)):
            game = begin(1, part=moves("duck"))
            wait_for(game, lambda: game.due and game.due[0][2])
            wait(game, late)
            before = game.score
            tap(game, "down")
            wait(game, 0.1, "down")
            self.assertEqual(points, game.score - before, late)

    def test_after_a_lost_round_it_is_slower_and_he_can_be_further_off(self):
        games = [begin(1, lost) for lost in (0, 1, 2, 5)]
        for easy, hard in zip(games[1:3], games):
            self.assertLess(easy.tempo, hard.tempo)
            self.assertGreater(easy.reach, hard.reach)
            self.assertGreater(easy.patience, hard.patience)
        self.assertEqual(games[2].tempo, games[3].tempo)

    def test_the_dance_gets_faster_when_he_is_good_and_slower_when_he_is_not(self):
        game = begin(1)
        was = game.tempo
        game.judge(True, True)
        self.assertGreater(game.tempo, was)
        for i in range(9):
            game.judge(False, False, "Too late")
        self.assertEqual(game.slowest, game.tempo)

    def test_a_phrase_he_got_wrong_comes_once_more(self):
        for right, times in ((True, 2), (False, 3)):
            game = begin(1, part=lambda game: game.phrase(4, 3))
            shown = []

            def does(what, x, lead, game=game):
                shown.append(what)
                game.got += right
                yield 0.1
            game.does = does
            wait(game, 20)
            self.assertEqual(4 * times, len(shown))

    def test_the_arrows_bring_him_home_when_the_count_turns_round(self):
        """every arrow was something silly there too, so whoever walked home got caught for it"""
        game = begin(1, part=lambda game: game.brags(0))
        wait_for(game, lambda: game.free)
        tap(game, "up")
        self.assertTrue(game.thor.silly)
        wait_for(game, lambda: not game.free)
        game.thor.x = game.count.x - 70
        wait(game, 0.4)
        self.assertEqual(["right"], keys(game))
        for step in range(40):
            walk(game, "right")
        self.assertEqual([], keys(game))
        self.assertFalse(game.thor.silly)
        wait(game, 1.5)
        self.assertEqual(0, game.cracks)
        self.assertGreater(game.score, 0)

    def test_one_press_keeps_him_down_until_the_hug_is_over(self):
        game = begin(1, part=lambda game: game.hugs())
        self.assertTrue(wait_for(game, lambda: "down" in keys(game), 3))
        before = game.score
        tap(game, "down")
        wait(game, 2.2)
        self.assertGreaterEqual(game.score, before + 30)

    def test_wrong_keys_cost_more_and_more_when_somebody_only_tries_them_all(self):
        game = begin(1)
        game.mode, game.things = "lead", []
        costs = []
        for i in range(4):
            game.score = 100
            game.brings("cake", True)
            game.misses(game.things[0])
            costs.append(100 - game.score)
        self.assertEqual([10, 20, 40, 40], costs)

    def test_everything_he_walks_into_shows_its_key(self):
        game = begin(1)
        game.mode, game.things = "lead", []
        for kind, key in (("cake", "down"), ("lamp", "up"), ("tower", "space"), ("cat", "space")):
            game.brings(kind, False)
            self.assertIn(key, game.things[-1].sign.text)

    def test_a_mouse_that_gets_bumped_does_nothing_to_him(self):
        """the pointer was still down there from the start button, so he lay on the floor and Space did nothing"""
        game = begin(1)
        tap(game, "space")
        for x in (300, 306, 310):
            minigame._step(game, dict(HANDS, p=(x, 280, False)))
        self.assertFalse(game.mouse_drives or game.thor.low)
        for x in range(200, 300, 10):
            minigame._step(game, dict(HANDS, p=(x, 280, False)))
        self.assertTrue(game.mouse_drives)

    def test_his_cake_is_not_in_front_of_thors_face(self):
        game = begin(1, part=lambda game: game.birthday())
        wait(game, 1.2)
        self.assertGreaterEqual(game.count.y, game.thor.y + 94)
        self.assertTrue(wait_for(game, lambda: game.mode == "dark", 20))
        wait(game, 0.1)
        self.assertEqual(288, game.count.y)            # and nobody sees him come back

    def test_the_line_on_top_is_short(self):
        with open(os.path.join(ISLE, "mirror.py"), encoding="utf-8") as f:
            lines = re.findall(r'self\.job\("([^"]+)"', f.read())
        self.assertGreater(len(lines), 12)
        for line in lines:
            self.assertLessEqual(len(line.split()), 8, line)

    def test_the_cape_is_open_as_long_as_he_holds_it(self):
        game = begin(1)
        self.assertTrue(wait_for(game, lambda: game.mode == "waltz"))
        wait(game, 0.4, "space")
        self.assertTrue(game.thor.open)
        wait(game, 0.4)
        self.assertFalse(game.thor.open)

    def test_the_count_does_what_he_did_a_moment_ago(self):
        game = begin(1)
        game.tape, game.things = [], []
        for x in range(200, 260):
            game.thor.x = x
            game.copies(1 / 60)
        self.assertEqual(244, game.count.x)

    def test_the_hat_and_the_cape_stay_where_they_belong(self):
        """every time attach() puts them on again his lean and his size went into them, and after a minute the hat hung half off his head"""
        for doll in (begin(1).count, begin(1).thor):
            for i in range(300):
                doll.lean, doll.low, doll.puff = 8, i % 6 < 3, 0.1
                doll.step(1 / 60)
            doll.lean = doll.low = doll.puff = 0
            for i in range(60):
                doll.step(1 / 60)
            for part in (doll.hat, doll.cape):
                self.assertAlmostEqual(0, part.angle, 1)
                self.assertAlmostEqual(1, part.scale, 1)

    def test_the_line_on_top_says_what_he_does_now(self):
        """it told him to stand still while the count was dancing again already"""
        game = begin(1)
        for i in range(3000):
            minigame._step(game, HANDS)
            if game.mode == "waltz" and not game.free and game.time > game.busy:
                self.assertNotIn("Stand where he is", game.now)
                self.assertNotIn("Don't move", game.now)

    def test_both_of_them_bow_at_the_end(self):
        """Thor lay on the floor before it and after it, when the last thing he did was a duck"""
        game = begin(1)
        game.mode = "lead"
        game.things, game.hits = [], 0
        for doll in (game.thor, game.count):
            doll.low, doll.x = True, 300
        game.run(game.sunrise())
        wait(game, 0.5)
        self.assertFalse(game.thor.low or game.count.low)
        wait(game, 1.8)
        tap(game, "down")
        wait(game, 0.2)
        self.assertTrue(game.thor.low and game.count.low)
        wait(game, 1)
        self.assertFalse(game.thor.low)

    def test_a_cake_stays_up_when_he_walks_and_falls_when_he_runs_back_and_forth(self):
        for goes, stays in (((1,) * 25 + (0,) * 60, True), (((1,) * 30 + (-1,) * 30) * 5, False)):
            pump.load("theatre")
            game = __import__("island").lesson(1)
            game.play = game.birthday
            pump.begin(game)
            wait(game, 0.5)
            for way in goes:
                minigame._step(game, dict(HANDS, m=(way, 0)))
            self.assertEqual(stays, bool(game.thor.cake))
            if stays:                                  # and it's as big as it was painted
                self.assertGreater(game.thor.cake.scale, 0.95)

    def test_a_pose_where_nothing_stands_ends_the_row(self):
        game = begin(1)
        game.tape, game.things, game.row, game.mode = [], [], 4, "lead"
        for step in range(40):
            game.thor.open = True
            game.copies(1 / 60)
        self.assertEqual(0, game.row)

    def test_he_meows_back_while_only_his_tail_is_up(self):
        """down there the key didn't count, so nobody ever got to say it"""
        game = begin(1)
        self.assertTrue(wait_for(game, lambda: game.mode == "cat", 120))
        while game.mode == "cat" and not game.asks:
            wait(game, 0.1, "down")
        self.assertIn("space", keys(game))
        before = game.score
        wait(game, 0.3, "down", "space")
        self.assertGreaterEqual(game.score, before + 10)
        self.assertNotIn("space", keys(game))

    def test_his_eyes_follow_the_keys_in_the_dark(self):
        pump.load("theatre")
        game = __import__("island").lesson(1)
        game.play = game.lights_out
        pump.begin(game)
        for doll in (game.count, game.thor):
            doll.cake = None
        wait(game, 0.3)
        self.assertEqual("eyes_shut", game.eyes.picture)
        wait(game, 0.5)
        seen = set()
        for way in ((1, 0), (-1, 0), (0, -1)):
            for step in range(24):
                minigame._step(game, dict(HANDS, m=way))
                seen.add(game.eyes.picture)
        self.assertTrue({"eyes_left", "eyes_right", "eyes_up"} <= seen)
        self.assertEqual(3, len(game.looks))

    # ---- the broom

    def test_the_first_drum_waits_and_then_somebody_gets_on(self):
        game = begin(2)
        self.assertTrue(wait_for(game, lambda: game.halts))
        wait(game, 3)
        self.assertEqual([], game.riders)
        for step in range(18):
            wait(game, 1 / 60, "space") if step else tap(game, "space")
        wait(game, 1.2)
        self.assertEqual(1, len(game.riders))

    def test_a_black_cloud_takes_two_of_them(self):
        game = begin(2)
        game.mode = "air"
        for i in range(5):
            game.gets_on()
        yesand = __import__("yesand")
        yesand.Flier(game, "thunder_1", 300, 100, 0).zaps(1)
        self.assertEqual(3, len(game.riders))

    def test_the_stage_is_there_again_after_the_start_sign(self):
        game = begin(2)
        fades = [f for f in minigame._step(game, HANDS).get("fx", ()) if f[0] == "fade"]
        now = {}
        for f in fades or [("fade", "bare", 1, 0)]:
            now[f[1]] = f[2]
        self.assertEqual(1, now["bare"])
        news = []
        game._fx = lambda *what: news.append(what)
        game.only("bare")
        self.assertEqual([("fade", "bare", 1, 0), ("fade", "street", 0, 0), ("fade", "storm", 0, 0), ("fade", "sky", 0, 0)], news)

    def test_nobody_jumps_on_when_he_shoots_past(self):
        game = begin(2)
        game.mode = "air"
        for fast, many in ((230, 0), (0, 1)):
            game.guests, game.vy = [], fast
            game.cloud(up=game.up)
            guest = game.guests[0]
            guest[2] = game.x
            game.vy = fast
            game.meets()
            self.assertEqual(many, len(game.riders))

    def test_nearly_there_is_good_enough(self):
        for off, there in ((50, True), (90, False)):
            game = begin(2)
            game.mode, game.guests = "air", []
            game.up, game.vy = 100, 0
            game.cloud(up=100 + off)
            guest = game.guests[0]
            guest[2] = game.x + 270
            for _ in range(55):
                game.soars(1 / 60)
            self.assertEqual(there, abs(guest[3] - game.up) < 6)

    def test_the_third_star_is_for_all_nine_at_the_end(self):
        for many in (8, 9):
            game = begin(2)
            game.mode = "big"
            for i in range(many):
                game.gets_on()
            for kid in game.riders:
                kid.k = 1
            game.line()
            story = game.everybody()
            next(story)
            self.assertEqual(many == 9, game._reached() == 3)

    def test_a_hop_over_nothing_does_not_count(self):
        game = begin(2)
        self.assertTrue(wait_for(game, lambda: game.mode == "horse" and game.speed))
        game.things, game.clean = [], 1
        tap(game, "space")
        for step in range(50):
            game.things = []
            minigame._step(game, HANDS)
        self.assertEqual(0, game.clean)

    def test_whoever_jumps_on_at_the_end_does_not_count(self):
        game = begin(2)
        game.mode, game.all = "air", True
        for i in range(9):
            game.gets_on()
        wait(game, 1.5)
        self.assertEqual(0, game.most)
        self.assertEqual(0, game.stars)

    # ---- the speech

    def test_the_speech_waits_for_the_first_letter(self):
        game = begin(3)
        wait(game, 12)
        self.assertEqual((0, "o"), (game.spoken, game.wanted))
        tap(game, "o")
        self.assertEqual(1, game.spoken)

    def test_no_letter_opens_something_else(self):
        heart = __import__("heart")
        for text, picture, mood, last in heart.SPEECH:
            self.assertEqual("".join(last).lower(), text.split()[-1].lower())
        self.assertEqual(26, len(heart.WRONG))

    def says(self, game, most, feels=True):
        """Somebody who knows it all. With feels he also holds the sad words and says the mad ones three times."""
        for i in range(round(most * 10)):
            if game.over:
                return
            if game.wanted and game.at_word == len(game.line) - 1 and feels and (game.mood == "sad" or game.show and game.at_line == 7):
                tap(game, game.wanted)
                wait(game, 1 if game.at_line < 7 else 4.2, game.wanted)
            elif game.wanted and (feels or game.mode != "hit"):
                tap(game, game.wanted)
            wait(game, 0.1)

    def test_what_he_reads_does_not_count_and_what_he_knows_does(self):
        game = begin(3)
        wait(game, 1)
        for key in ("o", "p", "down", "y", "up", "down", "c"):
            tap(game, key)
            wait(game, 0.4)
        self.assertEqual((7, 0), (game.spoken, game.score))
        self.assertTrue(wait_for(game, lambda: game.mood == "sad" and game.wanted == "o"))
        tap(game, "o")
        self.assertEqual(1, game.score)

    def test_a_wrong_letter_is_a_wrong_word(self):
        game = begin(3)
        wait(game, 1)
        tap(game, "b")
        wait(game, 0.1)
        self.assertEqual((0, "o"), (game.spoken, game.wanted))
        self.assertIn("BANANA", [getattr(a, "text", None) for a in game._all])

    def test_whoever_knows_all_of_it_and_feels_it_gets_three_stars_and_a_bus(self):
        game = begin(3)
        low = []
        sits = game.sits
        game.sits = lambda judge: (low.append(judge.z), sits(judge))
        self.says(game, 200)
        self.assertTrue(game.over)
        self.assertEqual((3, 3), (game.stars, len(game.weeping)))
        self.assertLess(game.time, 125)
        # any lower and their legs come out under the tablecloth
        self.assertEqual(-14, min(low))

    def test_whoever_only_knows_the_words_gets_no_third_star(self):
        game = begin(3)
        self.says(game, 200, feels=False)
        self.assertTrue(game.over)
        self.assertEqual((2, 0), (game.stars, game.felt))

    def test_a_sad_word_that_was_too_short_gets_asked_for_once_more(self):
        game = begin(3)
        for i in range(400):
            if game.poster.picture == "s_longer":
                break
            if game.wanted:
                tap(game, game.wanted)
            wait(game, 0.1)
        self.assertEqual("s_longer", game.poster.picture)
        tap(game, game.wanted)
        wait(game, 1.5, game.wanted)
        wait(game, 0.5)
        self.assertEqual(["sad"], game.can)

    def test_every_word_he_helps_with_is_on_a_sign(self):
        heart = __import__("heart")
        for text in [line[0] for line in heart.SPEECH]:
            for word in text.replace(",", "").lower().split():
                minigame.Actor("w_" + word)

    # ---- the forest

    def lesson(self, game):
        self.assertTrue(wait_for(game, lambda: game.lit(game.thor)))
        wait(game, 1.2, "space")
        self.assertTrue(game.clock)

    def in_the_light(self, *keys):
        """Two trees walk behind him, and the light comes. Says how many are left."""
        game = begin(4)
        self.lesson(game)
        wait(game, 0.5)
        for it in game.waiting[:2]:
            game.waiting.remove(it)
            game.line.append(it)
        game.lx, game.ly = game.thor.x + 20, game.thor.y
        for step in range(15):
            minigame._step(game, dict(HANDS, h=keys, m=(int("right" in keys), 0)))
        return len(game.line), game.beaten

    def test_nobody_in_a_tree_gets_carried(self):
        """on is the game's own word for that, and with anything else in it nobody can see the tree on the screen."""
        game = begin(4)
        self.lesson(game)
        for tree in [game.thor] + game.waiting:
            self.assertIsNone(tree.on)

    def test_whoever_walks_in_the_light_gets_seen_and_whoever_stands_does_not(self):
        self.assertEqual(0, self.in_the_light("space")[1])
        self.assertEqual(1, self.in_the_light("right")[1])

    def test_a_tree_that_follows_does_not_stop_with_every_step(self):
        """he stood still in every second picture, so it knocked and dusted twenty times a second"""
        game = begin(4)
        self.lesson(game)
        for it in game.waiting[:2]:
            game.waiting.remove(it)
            game.line.append(it)
        knocks = []
        game.sound, game.looks = lambda name, *more: knocks.append(name), lambda dt: None
        for step in range(90):
            minigame._step(game, dict(HANDS, h=("right",), m=(1, 0)))
        self.assertTrue(all(it.feet for it in game.line))
        self.assertLess(knocks.count("tap"), 3)
        wait(game, 0.5, "space")
        self.assertFalse(any(it.feet for it in game.line))

    def test_a_tree_in_the_air_falls_down_when_he_looks(self):
        game = begin(4)
        self.lesson(game)
        game.clock = 0.1
        self.assertTrue(wait_for(game, lambda: game.out))
        self.assertEqual(9, len(game.placed))
        tap(game, "up")
        self.assertTrue(wait_for(game, lambda: game.fallen == 2, 3))
        self.assertTrue(wait_for(game, lambda: game.over, 60))
        self.assertEqual(15, len(game.everybody))

    def test_nobody_walks_on_the_sea(self):
        """behind the grass there's water, and the hill is lower in the middle"""
        ground = __import__("forest").ground
        game = begin(4)
        self.lesson(game)
        game.graze()
        dust = []
        game.burst = lambda kind, at, count=8: dust.append((kind, at))
        for step in range(400):
            minigame._step(game, dict(HANDS, h=("up", "right") if step % 40 < 34 else (), m=(1, -1) if step % 40 < 34 else (0, 0)))
            for it in [game.thor] + game.line + game.sheep:
                self.assertGreaterEqual(it.y + 0.01, ground(it.x), it.picture)
        # and the dust comes up at their feet. with the tree itself it came out of the kid's face
        self.assertTrue(dust)
        self.assertEqual([], [at for kind, at in dust if kind == "dust" and not isinstance(at, tuple)])
        game.clock = 0.1
        self.assertTrue(wait_for(game, lambda: game.out, 30))
        for one in game.sheep:
            self.assertGreaterEqual(one.y, ground(one.x))

    def test_a_sheep_lies_down_when_the_light_comes_and_only_one_of_them_yells(self):
        game = begin(4)
        self.lesson(game)
        game.graze()
        one = game.sheep[0]
        game.lx, game.ly = one.x, one.y
        minigame._step(game, HANDS)
        self.assertEqual("sheep_down", one.picture)
        game.run(game.flock())
        for sheep in game.sheep:
            sheep.x, sheep.y, sheep.wait = game.thor.x + 10, game.thor.y, 99
        for step in range(40):
            minigame._step(game, dict(HANDS, h=("left",), m=(-1, 0)))
        self.assertEqual(1, len([1 for sheep in game.sheep if sheep.voice.bubble]))

    def test_what_the_king_yells_fits_on_one_line(self):
        """there's room for one over his crown, and the second one is behind the Leave button"""
        forest = __import__("forest")
        with open(forest.__file__, encoding="utf-8") as f:
            big = re.findall('king.say[(]"([^"]+)", [^)]*big=True', f.read())
        self.assertGreater(len(big), 3)
        for text in big + list(forest.ALARM):
            self.assertLessEqual(len(text), 13, text)

    # ---- all of them

    def test_nobody_is_there_twice(self):
        for year in (1, 2, 4):
            game = begin(year)
            for i in range(100 * 5):
                tap(game, random.choice(("space", "left", "right", "up", "down")))
                wait(game, 0.2, *(("space",) if i % 9 < 4 else ()))
                if game.over:
                    break
                here = [a.picture for a in game._all if a.picture and a.alpha > 0 and a.picture.startswith(("girl", "boy", "sister", "brother", "cousin", "friend"))]
                self.assertEqual(len(here), len(set(here)), (year, sorted(here)))

    def test_everything_it_shows_is_in_paint_txt_and_nothing_else(self):
        used = set()
        for file in os.listdir(ISLE):
            if file.endswith(".py"):
                with open(os.path.join(ISLE, file), encoding="utf-8") as f:
                    used |= set(re.findall('"([a-z_%][a-z0-9_%-]*)(?:[.]png)?"', f.read()))
        used = re.compile("|".join(re.escape(u).replace("%s", ".+").replace("%d", "[0-9]+") for u in used))
        with open(os.path.join(ISLE, "paint.txt"), encoding="utf-8") as f:
            things = set(manifest.things_in(f.read()))
        self.assertEqual([], [t for t in things if not used.fullmatch(t)])
        for name in os.listdir(os.path.join(ISLE, "art")):
            if not name.startswith("thor-"):
                self.assertIn(name[:-4], things | {"stage"})


if __name__ == "__main__":
    unittest.main()
