"""The last two years of choir: the stairs in the hotel are a scale, and the window at the state contest is a chord."""
import unittest

import minigame
from tests import pump
from tests.test_choir import begin, press, wait


def sings(game, beat, watch=None):
    """Lands on every light until that beat, always the right way."""
    while game.beat < beat and not game.over:
        n = game.first()
        if n and game.seconds_to(n.beat) < 0.02:
            far = n.step - game.thor.stair
            press(game, "up" if far > 0 else "down" if far < 0 else "space")
        else:
            wait(game, 1 / 60)
        if watch and watch():
            return True
    return not watch


def fixes(game, seconds, watch=None):
    """Turns every ring back that's off for longer than a moment."""
    for step in range(round(seconds * 60)):
        if game.over:
            break
        for ring in game.rings:
            if not ring.sits and not ring.jump and step % 40 == 0:
                ring.fits()
        wait(game, 1 / 60)
        if watch and watch():
            return True
    return not watch


class Stairs(unittest.TestCase):
    def test_the_first_note_waits_for_him(self):
        game = begin(3)
        wait(game, 4)
        self.assertEqual((game.score, game.first().step), (0, 1))
        press(game, "up")
        self.assertEqual((game.score, game.thor.stair), (1, 1))

    def test_no_song_needs_a_ninth_step(self):
        import stairs
        for song in (stairs.SCALE, stairs.JOY, stairs.ROW, stairs.DOWN):
            game = begin(3)
            game.notes = []
            game.put(song, 0)
            beats = [n.beat for n in game.notes]
            self.assertTrue(all(1 <= n.step <= 8 for n in game.notes))
            self.assertEqual(beats, sorted(set(beats)))

    def test_he_gets_to_the_light_however_far_away_it_is(self):
        game = begin(3)
        sings(game, 1.5)
        game.notes = []
        game.put("0:8", game.beat + 0.1)
        had = game.score
        press(game, "up")
        self.assertEqual(game.thor.stair, 8)
        self.assertGreater(game.score, had)

    def test_the_wrong_way_does_not_count_any_more(self):
        game = begin(3)
        sings(game, 1.5)
        game.notes = []
        game.put("0:8", game.beat + 0.2)
        had = game.score
        press(game, "down")
        wait(game, 0.1)
        press(game, "up")
        self.assertEqual(game.score, had)

    def test_everything_at_once_only_makes_him_stumble(self):
        game = begin(3)
        while not game.over and game.time < 200:
            minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [pump.press(k) for k in ("up", "down", "space")], "n": 1})
            wait(game, 0.12)
        self.assertTrue(game.over)
        self.assertEqual(game.stars, 0)

    def test_a_suitcase_takes_him_down_to_the_floor(self):
        game = begin(3)
        sings(game, game_at(game, 44) - 0.5)
        self.assertTrue(wait(game, 4, lambda: game.falls))
        self.assertTrue(wait(game, 4, lambda: not game.falls and game.thor.stair == 0))

    def test_whoever_hops_on_the_beat_never_meets_a_suitcase(self):
        game = begin(3)
        self.assertFalse(sings(game, game_at(game, 57), lambda: game.falls))

    def test_the_springs_throw_him_up_to_the_top_step(self):
        game = begin(3)
        sings(game, game_at(game, 60) + 0.1)
        self.assertTrue(wait(game, 4, lambda: game.thor.stair == 8))

    def test_three_friends_sing_what_he_sang(self):
        game = begin(3)
        sings(game, game_at(game, 76) + 1)
        self.assertTrue(sings(game, game.beat + 16, lambda: game.left.on))
        sung = []
        sings(game, game.beat + 12, lambda: sung.append((game.beat, game.left.who[0].stair)) and False)
        for beat, step in game.past:
            then = [s for b, s in sung if abs(b - beat - 4.3) < 0.1]
            if then and beat > sung[0][0]:
                self.assertIn(step, then)

    def test_after_a_perfect_round_the_stairs_are_full(self):
        game, beside = begin(3), []

        def look():
            beside.extend(one.picture for one in game.hoppers if one.alpha and one.y < 225 and not 150 < one.x < 490)

        self.assertTrue(sings(game, 9999, lambda: len(game.hoppers) > 20))
        while not game.over:
            sings(game, game.beat + 1, look)
        self.assertEqual(beside, [])                    # all the guests come out on the stairs and not next to them, in the air
        self.assertEqual(game.stars, 3)
        self.assertIn("The whole hotel stopped!", str(game._end))

    def test_doing_nothing_gets_to_the_end_without_a_star(self):
        game = begin(3)
        self.assertTrue(wait(game, 170, lambda: game.over))
        self.assertEqual((game.stars, game.score), (0, 0))


def game_at(game, beat):
    """A beat of Joy to the World."""
    while not hasattr(game, "at_joy"):
        sings(game, game.beat + 0.5)
    return game.at_joy + beat


class Window(unittest.TestCase):
    def test_his_ring_falls_into_place_when_he_turns_it_right(self):
        game = begin(4)
        ring = game.rings[0]
        self.assertTrue(wait(game, 4, lambda: ring.off() == -88))
        self.assertTrue(all(r.sits for r in game.rings[1:]))
        self.assertTrue(wait(game, 4, lambda: ring.off() > -26, h=("right",)))
        self.assertTrue(wait(game, 2, lambda: ring.sits))

    def test_after_forty_chords_all_the_glass_is_lit(self):
        game = begin(4)
        self.assertEqual([ring.panes.alpha for ring in game.rings], [0, 0, 0, 0])
        game.lights(45)
        self.assertEqual(game.score, 40)
        self.assertEqual([ring.panes.picture for ring in game.rings], ["panes%d_10" % n for n in range(4)])

    def test_a_chord_that_fits_lights_a_pane(self):
        game = begin(4)
        self.assertTrue(fixes(game, 40, lambda: game.score == 3))
        self.assertEqual([ring.panes.alpha for ring in game.rings], [0, 1, 1, 1])

    def test_one_tap_the_right_way_and_not_the_wrong_way(self):
        game = begin(4)
        ring = game.rings[2]
        game.pick = 2
        ring.goes_off(24, 0.01)
        game.taps(1)
        self.assertGreater(ring.off(), 24)
        ring.goes_off(24, 0.01)
        game.taps(-1)
        self.assertTrue(ring.sits)

    def test_the_first_bars_of_the_chorus_show_which_key(self):
        game = begin(4)
        self.assertTrue(fixes(game, 110, lambda: game.bar == 0))
        wait(game, 0.2)
        ring = game.rings[game.pick]
        self.assertFalse(ring.sits)
        self.assertEqual([game.keys[way].alpha for way in ("left", "right")], [1, 0] if ring.off() > 0 else [0, 1])

    def test_what_is_lit_stays_lit(self):
        game = begin(4)
        self.assertTrue(fixes(game, 40, lambda: game.score == 3))
        wait(game, 40, lambda: game.time > 60)
        self.assertGreaterEqual(game.score, 3)
        self.assertEqual([ring.panes.alpha for ring in game.rings][1:], [1, 1, 1])

    def test_a_key_shows_the_way_when_it_takes_him_long(self):
        game = begin(4)
        wait(game, 1.5, lambda: game.keys["right"].alpha)
        self.assertEqual([game.keys[way].alpha for way in ("left", "right")], [0, 1])
        self.assertTrue(fixes(game, 40, lambda: game.score == 5))
        self.assertTrue(wait(game, 12, lambda: any(key.alpha for key in game.keys.values())))
        ring = game.rings[game.pick]
        self.assertEqual(game.keys["left"].alpha, 1 if ring.off() > 0 else 0)

    def test_the_moth_flaps_its_wings_and_sits_still_in_the_silence(self):
        game = begin(4)
        self.assertTrue(fixes(game, 60, lambda: game.moth))
        seen = set()
        fixes(game, 1, lambda: seen.add(game.moth.picture))
        self.assertEqual(seen, {"moth", "moth_open"})
        self.assertTrue(fixes(game, 140, lambda: game.hush_now))
        wait(game, 2, lambda: False)
        here = game.moth.x, game.moth.y, game.moth.z
        wait(game, 1, lambda: False)
        self.assertEqual((game.moth.x, game.moth.y, game.moth.z), here)

    def test_nobody_sees_who_sits_in_the_boxes_before_the_ship_sails(self):
        game = begin(4)
        self.assertEqual({box.alpha for box in game.boxes}, {0})
        self.assertTrue(fixes(game, 140, lambda: game.hush_now))
        self.assertGreater(min(box.alpha for box in game.boxes), 0.9)

    def test_he_steers_the_ship_to_the_dark_seats(self):
        for ways, x in ((("left", "up"), 77), (("right", "up"), 558)):
            game = begin(4)
            self.assertTrue(fixes(game, 140, lambda: game.flies))
            self.assertEqual(game.awake, [])
            self.assertTrue(wait(game, 3, lambda: game.awake, h=ways))
            self.assertEqual(game.spots[game.awake[0]][0], x)

    def test_the_ship_finds_the_way_by_itself_when_nobody_steers(self):
        game = begin(4)
        self.assertTrue(fixes(game, 140, lambda: game.flies))
        self.assertTrue(wait(game, 9, lambda: len(game.awake) > 3))

    def test_every_key_in_the_silence_squeaks(self):
        game = begin(4)
        self.assertTrue(fixes(game, 140, lambda: game.hush_now))
        press(game, "left")
        self.assertEqual(game.noise, 1)

    def test_whoever_gets_every_chord_right_gets_three_stars(self):
        game = begin(4)
        self.assertTrue(fixes(game, 160, lambda: game.over))
        self.assertEqual(game.stars, 3)
        self.assertIn("Second in the state!", str(game._end))

    def test_doing_nothing_gets_to_the_end_without_a_star(self):
        game = begin(4)
        self.assertTrue(wait(game, 200, lambda: game.over))
        self.assertEqual(game.stars, 0)


if __name__ == "__main__":
    unittest.main()
