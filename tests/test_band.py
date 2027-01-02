"""The concert: every song can be played, playing it well fills the stage with light, and noise doesn't."""
import random
import unittest

from tests import pump
from tests.pump import press


class Horn:
    """Goes to every note with the mouse and blows while it lasts, off by this many steps of the paper."""

    def __init__(self, off=0.0, silent=False):
        self.off = off
        self.silent = silent
        self.mouse = (150, 260, True)

    def __call__(self, game):
        from concert import staff
        if not game.song:
            self.mouse = (150, staff(game.notes[0].step if game.notes else 6), True)
            return
        beat = game.song.beat
        coming = [n for n in sorted(game.notes + game.gold, key=lambda n: n.start) if n.end - 0.12 > beat]
        if coming:
            note = coming[0]
            self.mouse = (150, staff(note.step + self.off), beat > note.start - 0.02 and not self.silent)


class Hands:
    """Presses the key of everything that gets to the line, late seconds late, and holds down the long ones."""

    def __init__(self, late=0.0):
        self.late = late
        self.let_go = 0

    def __call__(self, game):
        if game.time < self.let_go:
            return
        game.holding = ()
        if not game.song:
            return self.before(game)
        out = []
        for note in game.notes[:3]:
            if not game.song.over and game.behind(note) >= self.late - 0.008:
                out.append(press(note.key))
                if note.long:
                    game.holding = (note.key,)
                    self.let_go = game.time + 1.5
        return out

    def before(self, game):
        n = int(game.time * 60)
        if hasattr(game, "tried"):
            return [press(("left", "down", "right")[n // 20 % 3])] if n % 20 == 0 else None
        if n % 30 == 0:
            game.holding = ("down",)
            self.let_go = game.time + 1.2
            return [press("down")]


class Clicks:
    """Has no keys. Clicks when a drum gets to the line, and waves the way an arrow points."""
    WAYS = {"left": (-9, 0), "right": (9, 0), "up": (0, -9), "down": (0, 9)}

    def __init__(self):
        self.at = [300, 150]
        self.going = (0, 0)
        self.left = 0
        self.mouse = None

    def __call__(self, game):
        out = []
        n = int(game.time * 60)
        if hasattr(game, "tried"):
            pads = list(game.keys.values())
            due = [note for note in game.notes[:2] if game.song and not game.song.over and game.behind(note) >= -0.008]
            if due:
                out = [["click", game.camera + 400, 100, []]]
            elif not game.song and n % 20 == 0:
                pad = pads[n // 20 % 3]
                out = [["click", pad.x, pad.y - 8, [pad._id]]]
        elif game.song and game.notes and not game.holds and self.left == 0 and game.behind(game.notes[0]) >= -0.04:
            self.going = self.WAYS[game.notes[0].key]
            self.left = 6
        if self.left:
            self.left -= 1
            self.at = [self.at[0] + self.going[0], self.at[1] + self.going[1]]
        self.mouse = (self.at[0] + game.camera, self.at[1], not game.song and n % 120 < 70)
        return out


class TheConcert(unittest.TestCase):
    def setUp(self):
        pump.load("band")
        import island
        self.concerts = island.CONCERTS
        random.seed(4)

    def play(self, year, bot=None):
        return pump.play(self.concerts[year](year), bot or (Horn() if year in (1, 3) else Hands()))

    def test_a_good_concert_gets_at_least_two_stars_every_year(self):
        for year in (1, 2, 3, 4):
            with self.subTest(year=year):
                game = self.play(year)
                self.assertGreaterEqual(game.stars, 2)
                self.assertGreater(game.time, 80)
                self.assertLess(game.time, 150)

    def test_a_perfect_one_lights_every_lamp(self):
        for year in (1, 2, 4):
            with self.subTest(year=year):
                self.assertEqual(self.play(year).stars, 3)

    def test_a_mouse_is_enough_for_all_three_stars(self):
        for year in (2, 4):
            with self.subTest(year=year):
                self.assertEqual(self.play(year, Clicks()).stars, 3)

    def test_a_mouse_that_lies_still_leaves_the_slide_to_the_arrows(self):
        game = pump.begin(self.concerts[1](1))
        for n in range(90):
            # the paper starts to move, so the same spot of the screen is further along it
            pump.minigame._step(game, {"h": (), "m": (0, 0), "p": (300 + n, 120, False), "e": [press("up")] if n == 60 else [], "n": 1})
        self.assertEqual(game.goal, game.notes[0].step)

    def test_a_drum_hit_early_sounds_on_the_beat(self):
        game = pump.begin(self.concerts[2](2))
        hands = Hands(late=-0.05)
        heard = []
        while not game.song or game.song.beat < 12:
            before = len(game.notes)
            events = hands(game)
            pump.minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1}) if not events else None
            if events and game.song:
                note = game.notes[0]
                game._notes = []
                game._press(events[0][1])
                if len(game.notes) < before:
                    until = (note.start - game.song.beat) * 60 / game.song.speed
                    heard.append(game._notes[0][4] - game.time - max(0, until))
            elif events:
                pump.minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": events, "n": 1})
        self.assertGreater(len(heard), 4)
        self.assertLess(max(abs(off) for off in heard), 0.005)

    def test_playing_nothing_gets_no_star_and_the_front_row_says_so(self):
        class Quiet(Horn):
            def __call__(self, game):
                Horn.__call__(self, game)
                self.mouse = self.mouse[:2] + (not game.song,)

        class Still(Hands):
            def __call__(self, game):
                return Hands.__call__(self, game) if not game.song else None
        for year in (1, 2, 3, 4):
            said = set()

            def bot(game, quiet=Quiet() if year in (1, 3) else Still()):
                said.update(one.bubble[0] for one in game.crowd + game.players.get("tuba", []) if one.bubble)
                bot.mouse = getattr(quiet, "mouse", None)
                events = quiet(game)
                return events
            with self.subTest(year=year):
                game = self.play(year, bot)
                self.assertEqual(game.stars, 0)
                self.assertGreater(len(said & set(game.silent)), 1, said)
                self.assertFalse(said & set(game.unhappy), said)

    def test_hammering_the_keys_does_not_count_as_music(self):
        def hammering(game):
            n = int(game.time * 60)
            return [press(("left", "down", "right", "up")[n // 6 % 4])] if n % 6 == 0 else None
        for year in (2, 3, 4):
            with self.subTest(year=year):
                self.assertEqual(self.play(year, hammering).stars, 0)

    def test_one_step_too_high_is_a_wrong_note(self):
        game = self.play(1, Horn(off=1.2))
        self.assertEqual((game.stars, game.lit), (0, 0))

    def test_the_first_drums_wait_on_the_line(self):
        game = pump.begin(self.concerts[2](2))
        for _ in range(240):
            self.step(game)
        self.assertEqual((game.tip.text, game.tip.now), ("[left] Snare", True))
        self.step(game, [press("right")])
        self.assertEqual((game.word.text, len(game.notes)), ("Wrong drum", 1))
        self.step(game, [press("left")])
        self.assertEqual((game.word.text, game.tried), ("On time", ["left"]))

    def test_a_drum_hit_late_counts_half_and_says_so(self):
        said = set()

        def late(game, hands=Hands(late=0.2)):
            said.add(game.word.text)
            return hands(game)
        late_one, good = self.play(2, late), self.play(2)
        self.assertIn("Too late", said)
        self.assertLess(late_one.stars, good.stars)
        self.assertGreaterEqual(late_one.stars, 1)

    def test_after_a_lost_round_the_drums_are_slower_and_never_two_at_once(self):
        first, again = (self.concerts[2](2) for _ in range(2))
        again._easier(2)
        for game in (first, again):
            pump.begin(game)
            game.begun = 0
        import songs
        both = [note.start for note in again.drum_part(songs.TELL)]
        self.assertEqual(len(both), len(set(both)))
        self.assertLess(len(both), len(first.drum_part(songs.TELL)))
        self.assertLess(again.tempo, first.tempo)
        self.assertEqual((first.need, again.need), (3, 2))

    def test_nobody_gets_stuck_tuning_up(self):
        game = self.play(1, lambda game: None)
        self.assertEqual(game.stars, 0)
        self.assertLess(game.time, 170)

    def test_one_press_takes_the_trombone_all_the_way_to_the_next_note(self):
        game = pump.begin(self.concerts[1](1))
        self.step(game)
        self.assertEqual((game.goal, game.notes[0].step), (2, 4))
        self.step(game, [press("up")])
        self.assertEqual(game.goal, 4)

    def test_the_sign_over_the_slide_says_the_next_key(self):
        game = pump.begin(self.concerts[1](1))
        self.step(game)
        self.assertEqual(game.tip.text, "[up] Up")
        self.step(game, [press("up")])
        self.step(game)
        self.assertEqual(game.tip.text, "[space] Hold")

    def test_a_lost_concert_makes_the_first_star_cheaper(self):
        game = self.concerts[1](1)
        game._easier(1)
        pump.begin(game)
        self.assertEqual((game.need, game.goals[0]), (2, "Light 2 lamps"))

    def test_while_the_clarinet_plays_the_sign_says_listen_and_no_key(self):
        game = pump.begin(self.concerts[3](3))
        horn, seen = Horn(), {"gray": 0, "his": 0}
        for _ in range(60 * 70):
            horn(game)
            pump.minigame._step(game, {"h": (), "m": (0, 0), "p": horn.mouse, "e": [], "n": 1})
            if not game.song:
                continue
            beat = game.song.beat
            hers = 48 <= beat < 144 and 0.2 < (beat - 48) % 16 < 4
            self.assertFalse(game.listen.text and game.tip.text)
            if hers:
                seen["gray"] += 1
                self.assertEqual(game.listen.text, "Listen")
            elif 48 <= beat < 144 and 8 < (beat - 48) % 16 < 13:
                seen["his"] += 1
                self.assertEqual(game.listen.text, "")
        self.assertGreater(min(seen.values()), 300)

    def test_the_trumpet_gets_slower_and_cheaper_after_a_lost_round(self):
        first, again = self.concerts[3](3), self.concerts[3](3)
        again._easier(1)
        speeds = []
        for game in (first, again):
            pump.begin(game)
            while not game.song:
                pump.minigame._step(game, {"h": (), "m": (0, 0), "p": None, "e": [], "n": 1})
            speeds.append(game.song.speed)
        self.assertGreater(speeds[0], speeds[1])
        self.assertEqual((first.need, again.need), (3, 2))
        self.assertEqual([min(note.end - note.start for note in game.my_notes()) > 0.5 for game in (first, again)], [False, True])

    def test_the_band_waits_for_the_conductor(self):
        game = pump.begin(self.concerts[4](4))
        bot = Hands()
        while not game.song or game.song.beat < 8:
            self.step(game, bot(game))
        game.holding = ()
        for _ in range(120):
            self.step(game)
        self.assertLess(game.song.beat, 9)
        # and after a few seconds they give up on him
        for _ in range(240):
            self.step(game)
        self.assertGreater(game.song.beat, 9)

    def test_the_band_speeds_up_with_the_conductor(self):
        slow, fast = self.play(4), self.play(4, Hands(late=-0.06))
        self.assertGreater(slow.time, fast.time + 3)

    def test_the_first_arrows_wait_longer_and_cost_nothing(self):
        game = pump.begin(self.concerts[4](4))
        bot = Hands()
        while not game.song or game.behind(game.notes[0]) < -0.1:
            self.step(game, bot(game) if not game.song else None)
        game.holding = ()
        many = len(game.notes)
        for _ in range(60 * 8):
            self.step(game)
        self.assertEqual((len(game.notes), game.tip.text, game.tip.now), (many, "[down] Press", True))
        self.step(game, [press("left")])
        self.assertEqual((game.word.text, game.mood), ("Wrong arrow", 0))
        self.step(game, [press("down")])
        self.assertEqual((game.word.text, len(game.notes)), ("Too late", many - 1))
        self.assertGreater(game.mood, 0)
        self.step(game, [press("left")])
        self.assertEqual((game.word.text, len(game.notes)), ("Too early", many - 1))

    def test_the_conductor_has_it_easier_after_a_lost_round(self):
        first, again = self.concerts[4](4), self.concerts[4](4)
        again._easier(2)
        speeds = []
        for game in (first, again):
            pump.begin(game)
            bot = Hands()
            while not game.song:
                self.step(game, bot(game))
            speeds.append(game.speed)
        self.assertGreater(speeds[0], speeds[1] + 10)
        self.assertEqual((first.need, again.need, again.goals[0]), (3, 2, "Light 2 lamps"))

    def test_the_mountain_king_gets_twice_as_fast(self):
        speeds = []
        hands = Hands()

        def bot(game):
            if game.song and not game.song.over:
                speeds.append(game.song.speed)
            return hands(game)
        game = self.play(2, bot)
        self.assertGreater(max(speeds), 1.9 * 104 * game.tempo)

    def test_a_sign_at_the_top_comes_down_again(self):
        for year in (1, 2, 3, 4):
            game = self.concerts[year](year)
            signs = []
            game.call = lambda text=None, *more: signs.append((game.time, text))
            pump.play(game, Horn() if year in (1, 3) else Hands())
            for (up, text), (down, _) in zip(signs, signs[1:]):
                with self.subTest(year=year, text=text):
                    self.assertTrue(not text or down - up < 10)
            self.assertIsNone(signs[-1][1])

    def step(self, game, events=None):
        pump.minigame._step(game, {"h": game.holding, "m": (0, 0), "p": None, "e": events or [], "n": 1})


class TheMusic(unittest.TestCase):
    # the lowest and the highest note that sounds right on the recordings of each instrument
    REACH = {
        "tuba": (27, 50), "bass": (26, 52), "horn": (46, 66), "trombone": (42, 65), "clarinet": (55, 79),
        "trumpet": (55, 80), "flute": (69, 93), "bells": (80, 103), "timpani": (39, 56),
    }

    def setUp(self):
        pump.load("band")
        import concert
        import songs
        self.concert = concert
        self.pieces = [p for p in vars(songs).values() if isinstance(p, songs.Piece)]

    def test_everybody_gets_to_the_end_together(self):
        from minigame import tune
        for piece in self.pieces:
            parts = dict(piece.band)
            if isinstance(piece.mine, str):
                parts["his"] = piece.mine
            longest = max(tune(line)[1] for line in parts.values())
            for who, line in parts.items():
                with self.subTest(song=piece.name, who=who):
                    beats = tune(line)[1]
                    self.assertLessEqual(longest - beats, 4.01)
                    self.assertAlmostEqual(beats, round(beats))

    def test_no_note_is_too_high_or_too_low_for_who_plays_it(self):
        for piece in self.pieces:
            for who, line in piece.band.items():
                low, high = self.REACH.get(who.split()[0], (0, 0))
                for beat, _, note in self.concert.read(line):
                    if note is not None:
                        with self.subTest(song=piece.name, who=who, beat=beat):
                            self.assertTrue(low <= note <= high)

    def test_he_has_every_note_of_his_songs(self):
        import songs
        from minigame import pitch
        from trombone import Trombone
        from trumpet import Trumpet
        for player, lines in ((Trombone, (songs.BUNS.mine, songs.ODE.mine, songs.SAINTS.mine, songs.SOLO_TUNE)),
                              (Trumpet, (songs.BLUES.mine, songs.HERS, songs.BLUES_SOLO))):
            can = {pitch(name) for name, _, _ in player.steps.values()}
            for line in lines:
                self.assertLessEqual({note for _, _, note in self.concert.read(line)}, can)


class TheIsland(unittest.TestCase):
    def setUp(self):
        pump.load("band")

    def test_every_year_he_plays_something_else(self):
        played = []
        for taken in range(4):
            seen = pump.run("talk:host", pump.answering(year=taken + 1, rank={"taken": taken, "picked": True}))
            played.append(type(pump.only(seen, "minigame")[0]["game"]).__name__)
        self.assertEqual(played, ["Trombone", "Drums", "Trumpet", "Conductor"])

    def test_the_board_says_there_is_no_audition_for_the_first_band(self):
        seen = pump.run("talk:the_board", pump.answering())
        self.assertIn("no audition", " ".join(s["text"] for s in pump.only(seen, "say")))


if __name__ == "__main__":
    unittest.main()
