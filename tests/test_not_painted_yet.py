"""A game can be played before anything in it is painted, with a gray box for every name under THINGS in its paint.txt."""
import json
import os
import shutil
import tempfile
import unittest

from tests import pump
from tools import errors, manifest

GAME = """from minigame import Actor, Game
from grape import on_start


class Cook(Game):
    scene = "stage"
    painted = [("counter", 60, 200, 520, 30)]
    bounds = (20, 210, 620, 260)
    clock = 5

    def start(self):
        self.pan = Actor("%s", 100, 200, clicks=True)
        self.thor = self.player(300, 240)

    def click(self, x, y, thing):
        if thing:
            self.score += 1


@on_start
def go():
    yield Cook()
"""
WORDS = """ISLAND
A stone kitchen on a cliff.

THINGS
My Pan: a heavy copper frying pan
soup-pot: a big steel pot with a lid
onion: a yellow onion

GAME
A big kitchen with a counter.
"""


class AnIsland(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        self.at = os.path.join(self.root, "cooks")
        os.makedirs(os.path.join(self.at, "art"))
        self.write("island.json", json.dumps({"name": "Cooks", "about": "You cook."}))
        self.write("island.py", GAME % "my_pan")
        self.write("paint.txt", WORDS)

    def write(self, name, text):
        with open(os.path.join(self.at, name), "w", encoding="utf-8") as f:
            f.write(text)


class NotPaintedYet(AnIsland):
    def play(self, picture="my_pan"):
        self.write("island.py", GAME % picture)
        pump.load("cooks", self.root)
        game = next(s["game"] for s in pump.run("start") if s["kind"] == "minigame")
        return pump.play(game, lambda g: [pump.tap(g.pan)] if g.score == 0 else None)

    def test_the_names_are_read_like_the_painter_reads_them(self):
        isle = manifest.read(self.at)
        self.assertEqual(isle.gray, ["my_pan", "soup_pot", "onion"])
        self.assertEqual(manifest.for_the_game(isle)["gray"], ["my_pan", "soup_pot", "onion"])
        self.assertNotIn("gray", manifest.row(isle, {})["island"])
        # the game has an onion already
        self.assertEqual(manifest.still_gray(isle), ["my_pan", "soup_pot"])

    def test_a_gray_thing_gets_clicked_like_a_picture(self):
        game = self.play()
        self.assertEqual((game.over, game.score), (True, 1))
        self.assertEqual(game._card()["painted"], [["counter", 60, 200, 520, 30]])

    def test_a_painted_one_is_not_gray_anymore(self):
        open(os.path.join(self.at, "art", "my_pan.png"), "wb").close()
        self.assertEqual(manifest.read(self.at).gray, ["soup_pot", "onion"])
        self.play()

    def test_a_name_that_is_not_in_paint_txt_says_both_ways_out(self):
        with self.assertRaises(NameError) as no:
            self.play("my_pann")
        self.assertIn("there is no picture called 'my_pann'. There is: my_pan, pan. If it's a new one", str(no.exception))
        self.assertEqual(errors.crash(self.at, "game", "NameError: %s" % no.exception, 'File "island.py", line 12')["say"],
                         "island.py line 12 asks for a picture called my_pann, and there isn't one. Did you mean my_pan? If it's a new one, "
                         "write a line for it under THINGS in paint.txt, like \"my_pann: what it looks like\".")

    def test_the_terminal_says_how_many_are_left(self):
        self.assertEqual(errors.still_gray(self.at, manifest.read(self.at)),
                         "The place of the game is a gray room until it's painted. 2 things are still gray and have to be painted: my_pan and soup_pot.")
        for name in ("stage", "my_pan"):
            open(os.path.join(self.at, "art", name + ".png"), "wb").close()
        self.assertEqual(errors.still_gray(self.at, manifest.read(self.at)), "1 thing is still gray and has to be painted: soup_pot.")
        open(os.path.join(self.at, "art", "soup_pot.png"), "wb").close()
        self.assertEqual(errors.still_gray(self.at, manifest.read(self.at)), "")

    def test_a_later_year_can_have_a_gray_room_of_its_own(self):
        at = os.path.join(self.at, "island.py")
        with open(at, encoding="utf-8") as f:
            code = f.read()
        with open(at, "w", encoding="utf-8") as f:
            f.write(code.replace('scene = "stage"', 'scene = {1: "stage", 2: "stage-2"}'))
        for name in ("my_pan", "soup_pot", "stage"):
            open(os.path.join(self.at, "art", name + ".png"), "wb").close()
        self.assertEqual(errors.still_gray(self.at, manifest.read(self.at)), "The place of the game is a gray room until it's painted.")
        open(os.path.join(self.at, "art", "stage-2.png"), "wb").close()
        self.assertEqual(errors.still_gray(self.at, manifest.read(self.at)), "")

    def test_the_finished_islands_have_nothing_gray(self):
        for folder in manifest.in_the_game():
            with self.subTest(island=os.path.basename(folder)):
                self.assertNotIn("gray", manifest.for_the_game(manifest.read(folder)))


MOVING = """from minigame import Actor, Game
from grape import on_start


class Court(Game):
    scene = "arena"
    clock = 5

    def start(self):
        self.girl = Actor("girl", 100, 200)
        self.hoop = Actor("hoop", 300, 200)
        self.run(self.shoots())

    def shoots(self):
        yield self.girl.play("%s", at=5, do=self.let_go)
        self.score += 10
        self.hoop.play("shake", again=True)

    def let_go(self):
        self.score += 1


@on_start
def go():
    yield Court()
"""
DOES = """THINGS
girl: a girl with a ball
hoop: a hoop

MOVES
girl, shoot: jumps and throws the ball up with both hands
Girl, Dribble low: runs and bounces the ball, again and again
hoop, shake: shakes a little
thor, throw: throws a ball to the right
this one has no name: so it isn't one
"""


class Moves(AnIsland):
    def setUp(self):
        super().setUp()
        self.write("paint.txt", DOES)
        self.write("island.py", MOVING % "shoot")

    def test_a_move_can_be_played_before_it_is_painted(self):
        self.assertEqual(manifest.read(self.at).moves, {"girl-shoot": -13, "girl-dribble_low": -8, "hoop-shake": -8, "thor-throw": -8})
        self.assertEqual(manifest.for_the_game(manifest.read(self.at))["moves"]["girl-shoot"], -13)
        self.assertNotIn("moves", manifest.row(manifest.read(self.at), {})["island"])
        self.assertEqual(self.score(), 11)

    def test_the_painted_one_has_as_many_pictures_as_its_file_says(self):
        open(os.path.join(self.at, "art", "girl-shoot-4.png"), "wb").close()
        self.assertEqual(manifest.read(self.at).moves["girl-shoot"], 4)
        self.assertEqual(self.score(), 11)
        self.assertNotIn("girl-shoot-4", pump.minigame._names)

    def test_what_happens_in_the_middle_of_a_move_can_wait_too(self):
        self.write("island.py", (MOVING % "shoot").replace("        self.score += 1\n", "        yield 0.5\n        self.score += 2\n"))
        self.assertEqual(self.score(), 12)

    def score(self):
        pump.load("cooks", self.root)
        game = next(s["game"] for s in pump.run("start") if s["kind"] == "minigame")
        return pump.play(game, lambda g: None).score

    def test_the_terminal_says_which_ones_only_hop(self):
        for name in ("girl", "hoop"):
            open(os.path.join(self.at, "art", name + ".png"), "wb").close()
        self.assertEqual(errors.still_gray(self.at, manifest.read(self.at)),
                         "4 moves aren't painted yet and only hop: girl shoot, girl dribble_low, hoop shake and thor throw.")

    def test_a_wrong_name_is_found_before_anybody_plays(self):
        for code, say in (
                (MOVING % "shot", 'island.py line 15 asks for a move called shot, and girl has none with that name. Did you mean shoot? If it\'s a new one, '
                                  'write a line for it under MOVES in paint.txt, like "girl, shot: what it looks like".'),
                (MOVING.replace("self.girl.play", "self.play") % "shoot", 'island.py line 15 has self.play("shoot"), and self is the whole game. '
                                                                          'Say who does it, like self.girl.play("shoot").'),
                (MOVING.replace("self.let_go)", "self.let_go())") % "shoot", "island.py line 15 has () after self.let_go, but do needs only the name. Take the () away."),
                (MOVING.replace("300, 200", '300, 200, joint="elbow"') % "shoot",
                 'island.py line 11 has joint="elbow", and it can only be "left", "right", "top", "bottom" or "middle". You can also count the pixels '
                 "from the top left corner of the picture, like joint=(4, 12).")):
            self.write("island.py", code)
            self.assertEqual([e["say"] for e in errors.in_the_code(self.at)], [say])
        self.write("island.py", MOVING % "shoot")
        self.assertEqual(errors.in_the_code(self.at), [])

    def test_one_that_only_the_game_finds_is_said_the_same_way(self):
        self.write("island.py", (MOVING % "shoot").replace('play("shoot"', 'play("sho" + "t"'))
        with self.assertRaises(NameError) as no:
            self.score()
        self.assertEqual(errors.crash(self.at, "game", "NameError: %s" % no.exception, 'File "island.py", line 15')["say"],
                         'island.py line 15 asks for a move called shot, and girl has none with that name. Did you mean shoot? If it\'s a new one, '
                         'write a line for it under MOVES in paint.txt, like "girl, shot: what it looks like".')


if __name__ == "__main__":
    unittest.main()
