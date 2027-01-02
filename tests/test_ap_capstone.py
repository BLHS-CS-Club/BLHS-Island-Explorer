"""AP Seminar and Research: only one room in every house leads on, his own lanterns are what they ask about, and nobody gets a star for nothing."""
import os
import random
import runpy
import sys
import unittest

import minigame
from tests import pump
from tools import lazy, people

FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "islands", "ap-capstone")


def course(year, seed=1):
    random.seed(seed)
    pump.load("ap-capstone")
    return __import__("island").course(year)


def somebody(kind, seed=1):
    """A slow, a normal or a good player, or one who doesn't do anything useful."""
    if kind in people.PEOPLE:
        return people.PEOPLE[kind](seed, runpy.run_path(lazy.knows_how(FOLDER))["plays"])
    return {"nothing": lazy.Nothing, "space": lazy.Space}[kind](seed)


class Seminar(unittest.TestCase):
    def test_a_claim_is_true_or_false_and_somebody_said_how_it_was_checked(self):
        course(1)
        claims = sys.modules["claims"]
        true, false = claims.true_ones(), claims.false_ones()
        self.assertGreaterEqual(len(true), 15)
        self.assertGreaterEqual(len(false), 12)
        self.assertTrue(all(one.true for one in true) and not any(one.true for one in false))
        self.assertFalse({one.text for one in true} & {one.text for one in false})
        for one in true + false:
            self.assertTrue(one.checked and one.heard, one.text)

    def test_only_one_room_in_every_house_leads_on(self):
        game, seen = course(1, 5), {}
        real = game.update

        def looks(dt):
            real(dt)
            stop = game.ahead
            if stop is not None and stop.kind == "house" and any(room.role for room in stop.rooms):
                seen[id(stop)] = [room.role for room in stop.rooms]
        game.update = looks
        lazy.play(game, somebody("good"))
        self.assertGreater(len(seen), 5)
        for roles in seen.values():
            self.assertLessEqual(roles.count("way"), 1, roles)       # when it ends here, both of them can be the one who checked it
            self.assertFalse("way" in roles and "end" in roles, roles)

    def test_what_the_last_one_says_fits_on_the_card(self):
        course(1)
        claims, game = sys.modules["claims"], sys.modules["says_who"]
        for one in [claims.FIRST, claims.in_a_circle()] + claims.true_ones() + claims.false_ones() + claims.our_ones() + claims.number_ones(True) + claims.number_ones(False):
            for _, line in (one.checked, one.heard):
                rows = game.wrapped('"%s"' % line)
                self.assertLessEqual(len(rows), game.ROWS, line)
                self.assertLessEqual(max(len(row) for row in rows), game.LETTERS, line)

    def test_whoever_checked_something_or_only_heard_it_holds_a_picture_that_is_there(self):
        course(1)
        claims, town = sys.modules["claims"], sys.modules["town"]
        for one in [claims.FIRST, claims.in_a_circle()] + claims.true_ones() + claims.false_ones() + claims.our_ones() + claims.number_ones(True):
            for has, _ in (one.checked, one.heard):
                if has:
                    name = town.picture_of(has)
                    self.assertTrue(town.place_of(has), has)
                    if name.startswith("has_"):
                        self.assertTrue(os.path.exists(os.path.join(FOLDER, "art", name + ".png")), name)

    def test_only_students_say_they_are_in_our_classes(self):
        game = course(1)
        pump.begin(game)
        claims, town, says_who = (sys.modules[name] for name in ("claims", "town", "says_who"))
        ours = claims.our_ones() + [one for one in claims.number_ones(True) + claims.number_ones(False) if "AP Research" in one.text]
        self.assertGreaterEqual(len(ours), 5)
        for one in ours:
            for kind in ("one", "split", "number"):
                for _ in range(40):
                    last = game.last_room(says_who.Case(one, kind, 2))
                    if any(part in last["line"] for part in ("in that class", "I wrote one", "catalog", "2005", "older than me")):
                        self.assertNotIn(last["who"], town.GROWN, last["line"])
        for one in claims.true_ones() + claims.false_ones():
            for has, line in (one.checked, one.heard):
                if "little brother" in line or "My sister" in line or "in that class" in line:
                    self.assertTrue(claims.from_a_student(has, line), line)

    def test_when_the_water_comes_nothing_is_left_of_the_claim_before_it(self):
        """In nine of twelve rounds two heads were in one window, because the next house was up already."""
        for seed in range(1, 13):
            game, wrong, was = course(1, seed), [], [None]
            real = game.update

            def looks(dt):
                real(dt)
                before, was[0] = was[0], game.part
                if game.part not in ("water", "dives") or before not in ("water", "dives"):
                    return
                there = [one for one in game._all if not one.gone and one.picture]
                faces = sorted((round(one.y - one.z) > 180, one.x) for one in there if one.picture.startswith("face_") and one.y == 252)
                wrong.extend((seed, a, b) for a, b in zip(faces, faces[1:]) if a[0] == b[0] and b[1] - a[1] < 200)
                wrong.extend((seed, one.picture) for one in there if one.picture in ("sheet", "card"))
                doors = sorted(stop.x for stop in game.street)
                wrong.extend((seed, a, b) for a, b in zip(doors, doors[1:]) if b - a < 200)
            game.update = looks
            lazy.play(game, somebody(("slow", "normal", "good")[seed % 3], seed))
            self.assertEqual(wrong[:3], [])
            self.assertEqual(was[0], "drains")

    def test_in_the_last_picture_nobody_sits_on_somebody_and_the_signs_are_free(self):
        course(1)
        flood = sys.modules["flood"]
        for seats in (flood.FLOATS, flood.SITS):
            self.assertEqual(len(seats), len(flood.FRIENDS) + 2)
            row = sorted(seats)
            self.assertGreaterEqual(min(b - a for a, b in zip(row, row[1:])), 70)
        self.assertGreater(min(flood.SITS) - 32, flood.SIGNS + 24)

    def test_a_number_changes_when_it_gets_passed_on_and_the_last_one_counted(self):
        course(1)
        for one in sys.modules["claims"].number_ones(False):
            self.assertEqual(one.says[0], one.text)
            self.assertEqual(len(one.says), len(one.numbers) - 1)
            self.assertIn(one.numbers[-1], one.checked[1])
            self.assertFalse(any(one.numbers[-1] in said for said in one.says), one.text)

    def test_time_nearly_stands_still_while_he_reads_and_it_doesnt_cost_him_any(self):
        game, slowest, lost = course(1, 3), [], []
        real = game.last_one

        def ends(room):
            real(room)
            if game.clock:
                before = game.clock
                game.after(0.9, lambda: (slowest.append(game.pace), lost.append(before - game.clock)))
        game.last_one = ends
        lazy.play(game, somebody("good", 3))
        self.assertGreater(len(slowest), 4)
        self.assertLess(max(slowest), 0.45)
        self.assertLess(max(lost), 0.5)

    def test_whoever_hits_all_the_keys_gets_a_knot_in_his_thread(self):
        game = course(1)
        pump.begin(game)
        game.part = "swings"
        for key in ("left", "a", "up"):
            game.press(key)
        self.assertLessEqual(game.knot, 0)
        game.press("down")
        self.assertGreater(game.knot, 0)
        self.assertFalse(game.pressing())

    def test_he_can_look_at_the_card_until_he_has_picked_a_paper(self):
        game, seen = course(1, 4), []
        real = game.rips

        def rips(sheets, up):
            seen.append(not game.said.gone and game.said.x + 60 > game.camera)
            real(sheets, up)
        game.rips = rips
        lazy.play(game, somebody("slow", 4))
        self.assertGreater(len(seen), 2)
        self.assertTrue(all(seen), seen)

    def test_the_key_over_him_says_which_paper_he_would_fly_through(self):
        game, said, wrong = course(1, 4), [None, 0], []
        update, rips = game.update, game.rips

        def looks(dt):
            if game.man.lamp is not None:
                said[0] = game.tip.text
            update(dt)

        def torn(sheets, up):
            if said[0] and ":" in said[0] and game.man.falls == said[1] and ("TRUE" in said[0]) != up:
                wrong.append(said[0])
            said[1] = game.man.falls
            rips(sheets, up)

        game.update, game.rips, game.lost_rounds = looks, torn, 1
        lazy.play(game, somebody("good", 4))
        self.assertEqual(wrong, [])

    def test_a_round_after_a_lost_one_always_shows_the_key(self):
        game = course(1)
        pump.begin(game)
        game.row = 99
        self.assertFalse(game.needs_help())
        game.lost_rounds = 1
        self.assertTrue(game.needs_help())

    def test_nobody_finds_out_anything_by_bouncing_from_umbrella_to_umbrella(self):
        for seed in range(6):
            game = course(1, seed)
            lazy.play(game, somebody("nothing", seed))
            self.assertEqual(game.found, 0)

    def test_in_the_water_the_corner_counts_the_windows_that_matter_there(self):
        """It still said 5 of 6 and Get 6 right, and nothing in the water counts for that."""
        game, said, dives = course(1, 2), set(), []
        real = game.update

        def looks(dt):
            real(dt)
            if game.part == "dives":
                said.add(game._next())
                dives.append((game._goal, game.right_ones, game.need))
            elif game.part == "swings":
                self.assertIn(game._next(), game.goals)
        game.update = looks
        lazy.play(game, somebody("good", 2))
        self.assertEqual(said, {"Get %d right in time" % game.need})
        game._done = [1, 3]
        self.assertEqual(game._next(), "You stopped the rumor")
        self.assertEqual([d for d in dives if d[0] != (min(d[1], d[2]), d[2])], [])

    def test_after_a_lost_round_the_water_wants_fewer_windows(self):
        flood, needs = sys.modules["flood"], []
        for lost in range(4):
            game = course(1)
            game.lost_rounds = lost
            pump.begin(game)
            needs.append(game.need)
        self.assertEqual(needs, [flood.NEED, flood.NEED - 2, flood.NEED - 4, flood.NEED - 4])

    def test_small_words_stay_off_his_face_and_off_what_somebody_says(self):
        game, near = course(1, 3), []
        real, far = game.float, []

        def floats(text, at, tone="plain"):
            if text == "Too far away":
                far.append(abs(at[0] - game.man.x) + abs(at[1] - game.man.y))
            elif text.startswith("+") and game.part == "dives":
                near.append(at[0] - game.ahead.x if isinstance(at, tuple) else 0)
            return real(text, at, tone)
        game.float = floats
        lazy.play(game, somebody("slow", 3))
        self.assertTrue(near and max(near) < 40, near)
        self.assertEqual([x for x in far if x < 150], [])

    def test_whoever_follows_the_arms_gets_all_three_stars_and_whoever_sleeps_gets_none(self):
        self.assertEqual(lazy.play(course(1, 2), somebody("good", 2))[1], 3)
        for kind in ("nothing", "space"):
            self.assertEqual(lazy.play(course(1, 2), somebody(kind))[1], 0, kind)


class Research(unittest.TestCase):
    def meets(self, look, x, y=254):
        """Somebody from 10th grade stands at 300, and he's at x and asks."""
        game = course(2)
        pump.begin(game)
        library = sys.modules["library"]
        who = library.Somebody("boy-hoodie", 1, 300, 254, look, 40)
        who.state, who.look = "walks", look
        game.part, game.question, game.crowd = "asks", 0, [who]
        game.thor.x, game.thor.y, game.up = x, y, 0
        game.press("space")
        return who.state

    def test_from_behind_he_answers_and_whoever_sees_the_clipboard_is_gone(self):
        self.assertEqual(self.meets(1, 268), "asked")
        self.assertEqual(self.meets(-1, 332), "asked")
        self.assertEqual(self.meets(1, 345), "runs")

    def test_16_pages_are_the_4000_words_it_needs(self):
        game = course(2)
        pump.begin(game)
        game.saved = 16
        self.assertEqual(game.words(), "4,000")
        game.saved = 3
        self.assertEqual(game.words(), "750")

    def test_they_ask_about_the_lanterns_he_really_got(self):
        game, asked = course(2, 3), []
        real = game.one_asks

        def asks(i, text, right, praise, hands):
            asked.append((text, right, list(game.lamps)))
            return real(i, text, right, praise, hands)
        game.one_asks = asks
        stars = lazy.play(game, somebody("good", 3))[1]
        self.assertGreaterEqual(stars, 2)
        self.assertEqual(len(asked), 3)
        grades = sys.modules["library"].GRADES
        text, right, lamps = asked[0]
        self.assertEqual({id(q) for q in right}, {id(q) for q in lamps if grades[q.grade] in text})
        self.assertEqual({id(q) for q in asked[1][1]}, {id(q) for q in lamps if not q.said})

    def test_every_question_has_exactly_one_right_answer(self):
        """Which grade did you ask the most has none when two grades are the same."""
        course(2)
        defend, grades = sys.modules["defend"], sys.modules["library"].GRADES
        kinds = set()
        for seed in range(80):
            random.seed(seed)
            game = course(2, seed)
            pump.begin(game)
            game.wall = [minigame.Actor("wall_9", 0, 0, grade=random.randrange(4), said=random.random() < 0.6) for _ in range(random.randint(6, 16))]
            game.no = 1
            game.hang_up()
            have = [sum(q.grade == n for q in game.lamps) for n in range(4)]
            most = [n for n in range(4) if have[n] == max(have)]
            text, job, right = game.biggest(most, most[0])
            self.assertTrue(right, text)
            self.assertTrue(job.startswith("Fly to"), job)
            kinds.add(text.split()[0] + text.split()[1])
            if "the most" in text:
                self.assertEqual(have.count(max(have)), 1)
                self.assertEqual(len(right), max(have))
            else:
                grade = next(n for n in range(4) if grades[n] in text)
                self.assertGreater(have.count(max(have)), 1)
                self.assertEqual({id(q) for q in right}, {id(q) for q in game.lamps if q.grade == grade and (q.said or "yes" not in text)})
        self.assertEqual(kinds, {"Whichgrade", "Whosaid"})
        self.assertTrue(defend.ENOUGH <= 6)

    def test_no_lantern_hangs_behind_the_three_or_on_top_of_another_one(self):
        for many in (0, 5, 9, 14, 24):
            game = course(2, many + 1)
            pump.begin(game)
            lamp = minigame.Actor("wall_9", 0, 0)
            for n in range(many):
                lamp = minigame.Actor("wall_9", 0, 0, grade=n % 4, said=n % 3 > 0)
                game.wall.append(lamp)
            game.hang_up()
            homes = [q.home for q in game.lamps]
            self.assertEqual(len(homes), many)
            for i, (x, y) in enumerate(homes):
                self.assertFalse(186 <= x <= 451, (x, y))
                for a, b in homes[:i]:
                    self.assertGreater((x - a) ** 2 + (y - b) ** 2, 30 ** 2)

    def test_every_lantern_is_an_answer_that_somebody_really_gave(self):
        """With fewer than six the front row puts its hands up, and those people count, too."""
        few = 0
        for seed, kind in [(n, "slow") for n in range(1, 21)] + [(n, "nothing") for n in range(1, 5)]:
            game, before, seen = course(2, seed), [], []
            real, real_asks = game.hands_up, game.one_asks

            def up():
                before.append(len(game.wall))
                yield from real()

            def asks(i, text, right, praise, hands):
                seen.append((len(game.lamps), sum(game.asked), game.yes, game.no, sum(not q.said for q in game.lamps), [q.grade for q in game.lamps], list(game.asked), len(right)))
                return real_asks(i, text, right, praise, hands)
            game.hands_up, game.one_asks = up, asks
            lazy.play(game, somebody(kind, seed))
            few += before[0] < 6
            self.assertEqual(len(seen), 3)
            for hang, asked, yes, no, dark, grades, each, right in seen:
                self.assertEqual((hang, yes + no, dark), (asked, asked, no), (kind, seed))
                self.assertEqual([grades.count(g) for g in range(4)], each)
                self.assertTrue(hang == max(6, before[0]) and no and right, (kind, seed, hang, before, no))
        self.assertGreaterEqual(few, 3)

    def test_two_numbers_never_lie_on_top_of_each_other(self):
        game = course(2)
        pump.begin(game)
        library = sys.modules["library"]
        for seed in range(60):
            random.seed(seed)
            game.everybody_goes()
            game.crowd = [library.Somebody("boy-hoodie", random.randrange(4), 300 + random.randint(-40, 40), random.choice(library.LANES), random.choice((-1, 1)), 40) for _ in range(3)]
            for who in game.crowd:
                game.one_moves(who, 0)
            game.spreads()
            spots = [(w.number.x, w.number.y - w.number.z) for w in game.crowd]
            for i, (x, y) in enumerate(spots):
                for a, b in spots[:i]:
                    self.assertTrue(abs(x - a) >= 34 or abs(y - b) >= 14, (seed, spots))

    def test_the_first_one_says_when_he_can_see_the_clipboard(self):
        for x, asked in ((432, True), (508, False)):
            game, said = course(2), []
            pump.begin(game)
            game.play = lambda: iter(())
            game.question = 0
            game.run(game.first_one())

            def goes_on(seconds):
                for _ in range(int(seconds * 60)):
                    game.thor.x, game.thor.y = x, 260
                    minigame._step(game, {"h": game.holding, "m": (0, 0), "p": None, "e": [], "n": 1})
            goes_on(0.2)
            who = game.crowd[0]
            real = who.body.say
            who.body.say = lambda text, *more, **even_more: (said.append(text), real(text, *more, **even_more))
            game.press("space")
            goes_on(0.8)
            self.assertEqual(who.state == "asked", asked)
            self.assertEqual("I can see you!" in said, not asked)

    def steps(self, game, seconds, keys=()):
        for _ in range(int(seconds * 60)):
            minigame._step(game, {"h": set(keys), "m": (0, 0), "p": None, "e": [], "n": 1})

    def test_nobody_says_anything_over_the_key(self):
        """One looks away and can be asked, and the other one next to her sees him."""
        for apart, says in ((30, False), (180, True)):
            game = course(2)
            pump.begin(game)
            library = sys.modules["library"]
            game.play = lambda: iter(())
            away, sees = library.Somebody("boy-hoodie", 1, 300, 254, 1, 0), library.Somebody("girl-curls", 2, 300 + apart, 262, -1, 0)
            game.part, game.question, game.crowd, game.hush = "asks", 0, [away, sees], 9
            game.thor.x, game.thor.y = 268, 254
            game.shows_the_key()
            sees.body.say("Hm?", 0.7)
            self.steps(game, 0.1)
            self.assertIn("[space]", game.tip.text)
            self.assertEqual(sees.body.bubble is not None, says, apart)

    def test_nobody_gets_asked_behind_the_dark_bookcase(self):
        game = course(2)
        pump.begin(game)
        library = sys.modules["library"]
        for x, fine in ((618, False), (580, True), (22, False)):
            game.thor.x, game.thor.y = x - 20, 254
            self.assertEqual(game.near(library.Somebody("boy-hoodie", 1, x, 254, 1, 0)), fine, x)

    def test_the_arrow_shows_the_first_dark_lantern_right_away(self):
        game, seen = course(2), []
        real = game.asked_now

        def asked_now(dt):
            real(dt)
            if game.goal_now == "Who said no?" and not game.ring and 0.1 < game.t0 < 1:
                seen.append(game.shown is not None and not game.shown.said and game.shown.alpha == 1)
                seen.append(all(q.alpha < 0.5 for q in game.lamps if q.said))
            elif game.goal_now and game.goal_now != "Who said no?":
                seen.append(all(q.alpha == 1 for q in game.lamps))
        game.asked_now = asked_now
        lazy.play(game, somebody("normal", 2))
        self.assertTrue(seen and all(seen))

    def test_space_hangs_over_him_only_when_asking_works(self):
        for look, x, shows in ((1, 268, True), (1, 330, False), (1, 120, False)):
            game = course(2)
            pump.begin(game)
            library = sys.modules["library"]
            who = library.Somebody("boy-hoodie", 1, 300, 254, look, 0)
            game.part, game.question, game.crowd, game.hush = "asks", 0, [who], 9
            game.thor.x, game.thor.y, game.up = x, 254, 0
            game.shows_the_key()
            self.assertEqual("[space]" in game.tip.text, shows, x)

    def test_the_first_three_jumps_wait_for_him_and_cost_nothing(self):
        game = course(2, 5)
        pump.begin(game)
        game._scripts = []
        for one in game.stuff:
            one.remove()
        game.builds()
        game.tip.who, game.tip_2 = None, minigame.KeyPlate()
        game.part = "runs"
        words, was = [], 0
        for _ in range(60 * 9):
            down = game.lesson_t > 1
            self.steps(game, 1 / 60 + 0.001, ["space"] if down or game.big and game.air else [])
            if game.lesson_t and game.tip.text not in words:
                words.append(game.tip.text)
            self.assertGreaterEqual(game.saved, was)
            was = game.saved
            if game.lesson == 3 and not game.air:
                break
        self.assertEqual(words, ["[space] Tap", "[space] Hold"])
        self.assertEqual(game.lesson, 3)
        self.assertGreaterEqual(game.saved, 3)

    def test_whoever_hits_every_key_on_the_shelves_loses_pages(self):
        game = course(2)
        pump.begin(game)
        game.part, game.saved = "runs", 10
        for _ in range(4):
            game.hits_everything(0.7)
        self.assertEqual(game.saved, 10)
        for _ in range(12):
            game.hits_everything(0.7)
        self.assertLess(game.saved, 9)

    def test_the_sign_by_the_stars_says_what_this_part_is_about(self):
        game = course(2)
        pump.begin(game)
        self.assertEqual(game._next(), game.goals[0])
        game.glider = game.thor
        self.assertEqual(game._next(), game.goals[2])
        game._done = [3]
        self.assertEqual(game._next(), game.goals[0])

    def test_the_points_for_an_answer_hang_where_the_face_is(self):
        """An actor who was only just made has no place in the browser yet, and then the points are in the corner."""
        game, wrong = course(2, 3), []
        real = game.good

        def good(at=None, points=10, text=None):
            if hasattr(at, "_id") and getattr(at, "picture", None) and at.picture.startswith("face_"):
                wrong.append(at.picture)
            return real(at, points, text)
        game.good = good
        lazy.play(game, somebody("good", 3))
        self.assertEqual(wrong, [])

    def test_everybody_carries_their_grade_in_their_light(self):
        game = course(2)
        pump.begin(game)
        library = sys.modules["library"]
        for grade, number in enumerate(library.NUMBERS):
            who = library.Somebody("boy-hoodie", grade, 300, 254, 1, 40)
            self.assertEqual((who.lamp.picture, who.light.picture), ("hand_" + number, "light_" + number))

    def test_he_gets_to_the_end_without_doing_anything_but_theres_no_star_for_it(self):
        for kind in ("nothing", "space"):
            game = course(2, 4)
            self.assertEqual(lazy.play(game, somebody(kind))[1], 0, kind)
            self.assertTrue(game.over)


if __name__ == "__main__":
    unittest.main()
