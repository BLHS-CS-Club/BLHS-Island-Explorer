"""Choir: nothing is lost before somebody does something, every year can be won and lost, and every special moment does what it says."""
import json
import os
import random
import re
import unittest

import minigame
from tests import pump

ISLE = next(os.path.join(r, "choir") for r in pump.ROOTS if os.path.isdir(os.path.join(r, "choir")))


def begin(year, seed=1):
    random.seed(seed)
    pump.load("choir")
    game = __import__("island").concert(year)
    pump.begin(game)
    return game


def wait(game, seconds, watch=None, **hands):
    """Lets some time go by, with the keys and the mouse the way hands says. It stops as soon as watch is true."""
    for step in range(round(seconds * 60)):
        minigame._step(game, dict({"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}, **hands))
        if watch and watch():
            return True
    return not watch


def press(game, key):
    minigame._step(game, {"h": (key,), "m": (0, 0), "p": None, "e": [pump.press(key)], "n": 1})


class Choir(unittest.TestCase):
    def test_nothing_goes_wrong_before_somebody_does_something(self):
        for year in (1, 2, 3, 4):
            game = begin(year)
            wait(game, 45)
            self.assertFalse(game.over, year)
            self.assertIsNone(game.clock, year)
            self.assertEqual(0, game.score, year)

    def test_everybody_in_the_games_is_on_the_list(self):
        """In the browser a picture that nobody asked for isn't there."""
        for name in ("street", "flight", "stairs", "window", "voices"):
            with open(os.path.join(ISLE, name + ".py"), encoding="utf-8") as f:
                text = f.read()
            for word in ("shuffle(", ".gauss(", ".sample(", "zfill(", "super().start"):
                self.assertNotIn(word, text, name)

    # ---- the street

    def test_the_song_starts_when_his_voice_is_in_the_first_window(self):
        game = begin(1)
        wait(game, 6)
        still = game.camera
        wait(game, 3)
        self.assertEqual(still, game.camera)
        first = game.ahead[0]
        while abs(game.tip.y - first.y) > 8:
            press(game, "up" if game.tip.y > first.y else "down")
            wait(game, 0.3)
        self.assertTrue(first.lit)
        wait(game, 1)
        self.assertGreater(game.camera, still + 50)

    def test_the_windows_are_jingle_bells(self):
        game = begin(1)
        notes = [w.note for one in game.standing + game.todo for w in getattr(one, "windows", ()) if w.kind == "window" and w.note != "howl"]
        song = [minigame.pitch(n) for n in "B4 B4 B4 B4 B4 B4 B4 D5 G4 A4 B4".split()]
        heard = [minigame.pitch(n) for n in notes]
        self.assertEqual(song, heard[:11])

    def test_he_can_always_get_around_a_sleeping_baby(self):
        """The window he wants is never the one right next to them."""
        game, babies = begin(1), 0
        for house in [h for h in game.todo if hasattr(h, "windows")]:
            for baby in [w for w in house.windows if w.kind == "baby"]:
                babies += 1
                self.assertTrue(all(abs(w.y - baby.y) > 40 for w in house.windows if w is not baby))
        self.assertGreater(babies, 3)

    def test_there_is_no_gap_between_the_houses(self):
        """Where houses stand next to each other, nobody can look through between two of them."""
        houses = sorted([h for h in begin(1).todo if hasattr(h, "windows")], key=lambda h: h.left)
        for a, b in zip(houses, houses[1:]):
            self.assertFalse(0.5 < b.left - a.right < 30, "a slit at %d" % a.right)

    def test_the_choir_answers_when_all_nine_lamps_are_on(self):
        game = begin(1)
        wires = next(s for s in game.todo if hasattr(s, "lamps"))
        wires.build(game)
        game.standing.append(wires)
        seen = []
        game.float = lambda text, at, tone="plain": seen.append(text)
        for lamp in wires.lamps:
            self.assertEqual(seen, [])
            game.lamp_lit(lamp)
        self.assertEqual((["All nine!"], 9), (seen, game.lamps))

    def test_a_baby_that_wakes_up_sings_too(self):
        game = begin(1)
        game.score = game.lights = 20
        baby = next(w for h in game.todo if hasattr(h, "windows") for w in h.windows if w.kind == "baby")
        baby.build()
        game.chain = 9
        game.baby_lit(baby)
        self.assertEqual((20, 1, 0), (game.score, game.babies, game.chain))
        self.assertGreater(game.crying, game.time + 2)

    def test_both_voices_go_through_their_own_windows(self):
        game = begin(1)
        for x, his, hers in list(game.pairs):
            self.assertEqual((his, hers), tuple(round(y, 3) for y in game.courses(x)))

    def test_his_windows_have_the_color_of_his_voice(self):
        """In the duet he can see which window is his, and before that they're all his."""
        windows = [w for h in begin(1).todo if hasattr(h, "windows") for w in h.windows]
        duet = [w for w in windows if w.color]
        self.assertEqual(62, len(duet))
        self.assertTrue(all((w.color == "#ffd36b") == w.mine for w in duet))
        self.assertTrue(all(w.mine for w in windows if not w.color))

    def test_the_key_at_his_voice_says_which_way(self):
        game = begin(1)
        wait(game, 3)
        self.assertEqual("[up] Higher", game.hint.text)
        game.wanted = 62
        wait(game, 0.1)
        self.assertEqual("[down] Lower", game.hint.text)

    def test_hitting_every_key_makes_his_voice_crack(self):
        game = begin(1)
        for key in ("up", "down", "up"):
            press(game, key)
        self.assertFalse(game.cracks)
        said = []
        game.call = lambda text=None, *more: said.append(text)
        for key in ("space", "down", "left", "up"):
            press(game, key)
        self.assertTrue(game.cracks)
        self.assertIn("One key at a time, up or down", said)
        wait(game, 4)
        self.assertFalse(game.cracks)

    def test_the_star_at_the_end_can_be_reached(self):
        game = begin(1)
        game.lights = 30
        game.camera = game.square_at
        game.square_time = True
        game.run(game.square())
        self.assertTrue(wait(game, 40, lambda: game.over))
        self.assertEqual(game.star.picture, "tree_star")

    def test_the_yellow_line_never_leaves_the_tree(self):
        game = begin(1)
        game.lights = 30
        game.camera = game.square_at
        game.square_time = True
        game.run(game.square())
        wait(game, 2)
        for side in ("left", "up", "right", "down", "left"):
            wait(game, 1.2, h=(side,))
        self.assertTrue(wait(game, 40, lambda: game.the_end))
        branch, BASE = __import__("street").branch, __import__("street").BASE
        points = [p for p in game.pen.points if p]
        self.assertGreater(len(points), 20)
        for x, y in points:
            self.assertLessEqual(abs(x - game.square_at - 470), branch(BASE + 10 - y) + 2)
            self.assertLessEqual(y, BASE + 10 - 43)        # the lowest branches, and not the pot under them
            self.assertGreaterEqual(y, BASE - 199)         # the middle of the star

    # ---- the flight

    def test_they_stay_in_the_theater_until_both_sides_have_sung(self):
        game = begin(2)
        wait(game, 25)
        self.assertFalse(game.flies)
        for side in ("left", "right", "left", "right"):
            wait(game, 1.5, h=(side,))
        self.assertTrue(wait(game, 14, lambda: game.flies, h=("left",)))

    def test_a_side_runs_out_of_air_and_fills_up_again(self):
        game = begin(2)
        left = game.halves[0]
        self.assertTrue(wait(game, 4, lambda: left.out > 0, h=("left",)))
        wait(game, 0.2, h=("left",))
        self.assertFalse(left.sings)
        wait(game, 4)
        self.assertGreater(left.air, 2.9)

    def test_two_sides_climb_and_silence_sinks(self):
        game = begin(2)
        game.flies, game.way, game.high = True, 15, 60
        wait(game, 1, h=("left", "right"))
        up = game.high
        self.assertGreater(up, 60)
        wait(game, 1.5)
        self.assertLess(game.high, up - 30)

    def test_whoever_waits_on_a_dock_hops_when_the_height_is_right(self):
        for high, hops in ((46, True), (110, False)):
            game = begin(2)
            game.flies, game.way = True, 13
            said = []
            while game.way < 14.4:
                game.high, game.fast = high, 0
                wait(game, 0.05, h=("left",))
                said += [who.bubble for d in game.open for who in d.people if who.bubble]
            self.assertEqual("Here!" in [s[0] for s in said], hops)

    def test_the_hint_knows_if_he_was_too_low_or_too_high(self):
        for low, word in ((True, "both keys"), (False, "too high")):
            game = begin(2)
            game.say_now("Watch the wind")
            game.run(game.reminds(low))
            wait(game, 1)
            self.assertIn(word, game.now)
            wait(game, 5)
            self.assertEqual("Watch the wind", game.now)

    def test_hiccups_only_go_away_when_that_side_is_quiet(self):
        game = begin(2)
        right = game.halves[1]
        right.hiccups = True
        wait(game, 2.6, h=("right",))
        self.assertTrue(right.hiccups)
        wait(game, 3)
        self.assertFalse(right.hiccups)

    def test_the_keys_hang_there_until_he_can_do_it(self):
        game = begin(2)
        wait(game, 0.1)
        self.assertEqual(["[left] Hold", ""], [k.text for k in game.keys])
        for side in ("left", "right"):
            wait(game, 1.5, h=(side,))
        self.assertTrue(wait(game, 14, lambda: game.flies, h=("left",)))
        for side in ("right", "left", "right"):
            wait(game, 1.4, h=(side,))
        # they wait over the clouds for him, and both keys are up there
        self.assertLess(game.way, 13.1)
        self.assertEqual(["[left] Hold", "[right] Hold"], [k.text for k in game.keys])
        self.assertTrue(wait(game, 4, lambda: game.asks is None, h=("left", "right")))
        # somebody who gets one dock after the other only sees a pale key, and after a miss the word is back
        game.unsure = 0
        wait(game, 0.3, h=("left",))
        self.assertEqual(["", "[left]"], sorted(k.text for k in game.keys))
        game.unsure = 1
        wait(game, 0.1, h=("left",))
        self.assertIn("[left] Hold", [k.text for k in game.keys])

    def test_whoever_only_taps_reads_that_he_has_to_hold_it(self):
        game = begin(2)
        said, call = [], game.call
        game.call = lambda text=None, *more: (said.append(text), call(text, *more))
        press(game, "left")
        wait(game, 2)
        self.assertIn("Keep holding", said[-1])
        self.assertEqual((True, False), game.asks)

    def test_the_roof_never_gets_behind_the_line_on_top(self):
        game = begin(2)
        game.flies, game.way = True, 100
        for high in (60, 120, 170):
            game.high, game.fast = high, 0
            wait(game, 0.02, h=("left",))
            self.assertGreater(game.sy - 138, 44)

    def test_people_on_a_dock_say_where_they_are(self):
        for high, word in ((0, "Higher!"), (120, "Lower!")):
            game = begin(2)
            game.flies, game.way, said = True, 13, set()
            while game.way < 15:
                game.high, game.fast = high, 0
                wait(game, 0.05, h=("left",))
                said |= {who.bubble[0] for d in game.open for who in d.people if who.bubble}
            self.assertEqual({word}, said)

    def test_after_a_lost_round_they_have_more_air_and_the_docks_are_easier(self):
        game = begin(2)
        first = game.breath, game.close
        game.lost_rounds = 2
        game.start()
        self.assertGreater(game.breath, first[0])
        self.assertGreater(game.close, first[1])

    def test_the_start_sign_shows_them_in_the_air(self):
        """Nobody gasps in there, and somebody comes on board."""
        random.seed(1)
        pump.load("choir")
        game = __import__("island").concert(2)
        game._acting = True
        pump.begin(game)
        self.assertFalse(wait(game, 9, lambda: any(h.out > 0 for h in game.halves) or not game.flies))
        self.assertGreater(game.score, 1)

    def test_they_land_in_new_york_and_the_goose_is_there(self):
        game, side = begin(2), 0
        while not game.over and game.time < 150:
            if game.halves[side].air < 0.8:
                side = 1 - side
            wait(game, 0.1, h=(("left", "right")[side],))
        self.assertTrue(game.over)
        self.assertIn("goose", [t.picture for t in game.things])
        self.assertEqual(game.score, len(game.riders))

    def test_gulls_cross_the_sky_where_everybody_can_see_them(self):
        # the view is far along by then, and birds that stay at the start of the world are never on the screen
        game, side, seen = begin(2), 0, 0
        while game.lands < 2 and game.time < 60:
            if game.halves[side].air < 0.8:
                side = 1 - side
            wait(game, 0.1, h=(("left", "right")[side],))
            seen += any((t.picture or "").startswith("gull") and 60 < t.x - game.camera < 580 for t in game._all)
        self.assertGreater(seen, 20)

    # ---- the lobby

    # ---- the third year: the stairs of the hotel

    def on_the_beat(self, game, off=0.0):
        """Presses the key that hangs over him, so many seconds before the lights meet."""
        wait(game, 30, lambda: game.notes and not game.falls and game.seconds_to(game.notes[0].beat) <= off + 0.02)
        n, was = game.notes[0], game.score
        press(game, game.tip.text[1:].split("]")[0])
        self.assertNotIn(n, game.notes)
        return game.score - was

    def test_the_first_three_lights_wait_and_a_wrong_key_does_nothing(self):
        game = begin(3)
        wait(game, 4)
        self.assertEqual((game.tip.text, game.tip.now), ("[up] Higher", True))
        press(game, "down")
        self.assertEqual((game.thor.stair, len(game.notes)), (0, 8))
        for _ in range(3):
            self.assertEqual(2, self.on_the_beat(game))
        wait(game, 3)
        self.assertLess(len(game.notes), 5)

    def test_a_bit_off_is_one_point_and_he_reads_which_one(self):
        game = begin(3)
        words = []
        game.float = lambda text, at, tone="plain": words.append(text)
        for _ in range(3):
            self.on_the_beat(game)
        self.assertEqual(1, self.on_the_beat(game, 0.3))
        self.assertEqual(2, self.on_the_beat(game))
        self.assertEqual(1, self.on_the_beat(game, -0.25))
        self.assertEqual(["A bit early", "A bit late"], words)

    def test_the_key_says_how_to_get_over_a_suitcase_and_onto_his_belly(self):
        game = begin(3)
        seen = set()
        while not game.over and game.time < 200 and not seen >= {"[space] Hop over", "[up] Bounce", "[down] Bounce", "[up] Any step"}:
            if game.notes and not game.falls and game.seconds_to(game.notes[0].beat) < 0.02 and game.tip.text:
                press(game, game.tip.text[1:].split("]")[0])
            wait(game, 1 / 60)
            seen.add(game.tip.text)
        self.assertLess(game.time, 110)

    def test_too_high_never_stands_next_to_a_key_that_says_higher(self):
        game = begin(1)
        wait(game, 1)
        words = []
        game.float = lambda text, at, tone="plain": words.append(text)
        missed, then = [w for w in game.ahead if w.mine][:2]
        missed.y, missed.off = 200, -40
        for y, said in ((90, []), (230, ["Too high"])):
            then.y = y
            game.window_missed(missed)
            self.assertEqual(said, words)

    def test_a_click_has_to_be_on_the_step_that_glows(self):
        for y, points, word in ((204, 2, None), (150, 0, "Too high"), (262, 0, "Too low")):
            game = begin(3)
            words = []
            game.float = lambda text, at, tone="plain": words.append(text)
            for _ in range(2):
                self.on_the_beat(game)
            # the third light is on the third step
            wait(game, 30, lambda: game.seconds_to(game.notes[0].beat) <= 0.02)
            game.patient = 0
            was = game.score
            wait(game, 1 / 60, e=[["click", 420, y, []]])
            self.assertEqual((points, [word] if word else []), (game.score - was, words))

    def test_whoever_clicks_anywhere_gets_no_star(self):
        game = begin(3)
        while not game.over and game.time < 250:
            wait(game, random.uniform(0.15, 0.7))
            wait(game, 1 / 60, e=[["click", random.uniform(0, 640), random.uniform(0, 360), []]])
        self.assertTrue(game.over)
        self.assertLess(game.score, game.goals[0])

    def test_the_key_over_him_is_never_behind_the_line_on_top(self):
        game = begin(3)
        while not game.over and game.time < 200:
            if game.notes and not game.falls and game.seconds_to(game.notes[0].beat) < 0.02 and game.tip.text:
                press(game, game.tip.text[1:].split("]")[0])
            wait(game, 1 / 60)
            if game.tip.text:
                self.assertGreater(game.tip.y, 50, game.time)

    def test_three_wrong_keys_in_a_row_cost_the_next_right_one(self):
        game = begin(3)
        for _ in range(3):
            self.on_the_beat(game)
        game.wrongs = 3
        was = game.score
        wait(game, 9, lambda: game.seconds_to(game.notes[0].beat) <= 0.02)
        press(game, game.tip.text[1:].split("]")[0])
        self.assertEqual((game.score, game.wrongs), (was, 2))

    def test_the_songs_are_slower_after_a_lost_round(self):
        game = begin(3)
        fast = game.tempo
        game._easier(2)
        game.start()
        self.assertLess(game.tempo, fast * 0.9)

    def test_the_gold_note_shows_how_far_the_ring_is_off(self):
        """It goes around with the ring, and at the top the picture fits. The first ring can't roll past it."""
        game = begin(4)
        wait(game, 1)
        ring = game.rings[0]
        self.assertEqual("[right] Hold", game.keys["right"].text)
        self.assertLess(game.mark.x, 250)
        wait(game, 3, lambda: ring.sits, h=("right",))
        self.assertTrue(ring.sits)
        self.assertEqual(1, game.score)

    def test_every_ring_counts_but_not_when_he_only_turns_it_around(self):
        game = begin(4)
        wait(game, 1)
        for fair, way in ((True, "left"), (False, "right")):
            ring, other, was, game.pick = game.rings[1], game.rings[2], game.score, 1
            other.goes_off(20, 0.01)                    # the whole picture doesn't have to fit
            ring.goes_off(50, 0.01)
            wait(game, 0.2)
            wait(game, 5, lambda: ring.sits or abs(ring.angle) < 8, h=(way,))
            wait(game, 2, lambda: ring.sits)
            self.assertTrue(ring.sits)
            self.assertEqual(was + fair, game.score)
            self.assertEqual("+1" if fair else "Wrong way first", game.worth.text)
            self.assertEqual(1, game.worth.alpha)
            wait(game, 1.5)
            self.assertEqual(0, game.worth.alpha)

    def test_a_tap_before_anything_jumps_out_costs_the_next_ring(self):
        game = begin(4)
        wait(game, 1)
        game.all_fit()
        game.bar, was, ring = 0, game.score, game.rings[0]
        for points, early in ((0, True), (1, False)):
            wait(game, 0.5)
            if early:
                press(game, "left")
                self.assertEqual("Too early", game.worth.text)
            ring.goes_off(24, 0.01)
            wait(game, 0.2)
            press(game, "left")
            self.assertTrue(ring.sits)
            self.assertEqual(was + points, game.score)

    def test_one_wrong_tap_only_rattles_and_the_second_one_pushes(self):
        game = begin(4)
        wait(game, 1)
        game.bar, ring = 0, game.rings[0]
        ring.goes_off(24, 0.01)
        wait(game, 0.2)
        press(game, "right")
        self.assertEqual(24, ring.off())
        wait(game, 0.2)
        press(game, "right")
        self.assertEqual(44, ring.off())
        wait(game, 0.2)
        press(game, "left")
        self.assertTrue(ring.sits)

    def test_the_key_at_the_ship_leads_to_every_note(self):
        """Nobody has to know where the dark seats are."""
        game = begin(4)
        game.run(game.sails())
        wait(game, 1.5, lambda: game.flies)
        while game.flies and len(game.awake) < 9:
            wait(game, 0.1, h=(game.tip.text[1:].split("]")[0],))
        self.assertEqual(9, len(game.awake))
        self.assertTrue(all(note.gone for note in game.notes))

    def test_fewer_rings_slip_after_a_lost_round(self):
        game = begin(4)
        pull = game.pull
        game._easier(2)
        game.start()
        self.assertGreater(game.pull, pull)
        game.next_chord(3)
        self.assertEqual(1, sum(not ring.sits for ring in game.rings))

    def test_somebody_can_take_choir_all_four_years(self):
        # without this line in island.json everybody only ever gets the first year's game
        with open(os.path.join(ISLE, "island.json"), encoding="utf-8") as f:
            isle = json.load(f)
        self.assertTrue(isle["every_year"])
        self.assertEqual(3, len(isle["later_years"]))

    def test_what_is_on_the_board_is_in_the_facts(self):
        with open(os.path.join(ISLE, "island.json"), encoding="utf-8") as f:
            text = json.dumps(json.load(f)["facts"])
        for word in ("April 23 and 24, 2027", "Ellensburg", "Vocal Persuasion", "PAC"):
            self.assertIn(word, text)
        self.assertIsNone(re.search("[Rr]oom [0-9]", text))


if __name__ == "__main__":
    unittest.main()
