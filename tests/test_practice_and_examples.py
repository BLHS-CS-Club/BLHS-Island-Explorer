"""Checks the starter, everyone's practice islands, the examples, and what play.py says about mistakes."""
import builtins
import inspect
import json
import os
import shutil
import tempfile
import threading
import unittest
import urllib.request
from types import SimpleNamespace
from unittest import mock

import play
from tests import pump
from tools import github, manifest, mapvis, names

# the starter and the examples run in the CS Club room, and these are the spots that exist there
ROOM_SPOTS = ["host", "the_desk", "trophies", "the_lab"]


def folders(root):
    if not os.path.isdir(root):
        return []
    return [name for name in sorted(os.listdir(root))
            if os.path.isfile(os.path.join(root, name, "island.json"))]


class PracticeIslandsAndExamples(unittest.TestCase):
    ROOTS = (pump.TEMPLATE, pump.EXAMPLES)

    def each(self):
        for root in self.ROOTS:
            for name in folders(root):
                yield root, name

    def tearDown(self):
        pump.load("skeleton")

    def test_the_starter_and_the_examples_are_there(self):
        self.assertIn("starter", folders(pump.TEMPLATE))
        self.assertTrue(folders(pump.EXAMPLES))

    def test_play_finds_nothing_wrong_with_any_of_them(self):
        for root, name in self.each():
            with self.subTest(island=name):
                self.assertEqual(play.check(os.path.join(root, name)), [])

    def test_nobody_talks_about_a_spot_the_club_room_does_not_have(self):
        # a member's own map lives in MAPVIS, which these tests never call, so the game checks that one
        import grape
        for root, name in self.each():
            if pump.load(name, root)["map"] != play.ROOM:
                continue
            for key in pump.handlers():
                if key.startswith("talk:"):
                    with self.subTest(island=name, handler=key):
                        self.assertIn(key[5:], ROOM_SPOTS + [p["name"] for p in grape._people])

    def test_each_one_imports_and_every_handler_has_a_yield(self):
        import grape
        for root, name in self.each():
            pump.load(name, root)
            if name != "lighthouse":    # that one starts empty, and the club writes it
                self.assertTrue(pump.handlers(), "%s gives the game nothing to call" % name)
            for key, fn in sorted(grape._handlers.items()):
                with self.subTest(island=name, handler=key):
                    self.assertTrue(inspect.isgeneratorfunction(fn))

    def test_every_example_runs_to_the_end(self):
        # plays each handler with a pretend game that answers everything
        for name in folders(pump.EXAMPLES):
            pump.load(name, pump.EXAMPLES)
            for key in pump.handlers():
                with self.subTest(example=name, handler=key):
                    self.assertTrue(pump.run(key, pump.answering(score=4)))

    def test_no_two_folders_share_a_name(self):
        # play.py finds an island by its folder name, wherever it lives
        seen = set()
        for root in (pump.ISLANDS,) + self.ROOTS:
            for name in folders(root):
                self.assertNotIn(name, seen, "%s is in two places" % name)
                seen.add(name)


def the_website():
    """The list the game has of the islands in islands/."""
    isles = [manifest.read(f) for f in manifest.islands()]
    return [manifest.row(i, i.shape) for i in isles if i.folder not in manifest.OWN]


class APageThatIsOpen(unittest.TestCase):
    """play.py with a page open on somebody's own island, without the website or a browser."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(dir=pump.REPO)
        self.addCleanup(shutil.rmtree, self.dir)
        self.folder = os.path.join(self.dir, "mine")
        shutil.copytree(os.path.join(pump.TEMPLATE, "starter"), self.folder)
        self.said = []
        # what MAPVIS says about the map, and what happened there. test_mapvis.py has one that answers over the internet
        self.published = None, "missing"
        self.website = the_website()
        kept = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, kept)
        for on, name, new in ((play, "find_islands", lambda: {"mine": self.folder, "band": os.path.join(pump.ISLANDS, "band")}),
                              (play, "in_the_game", lambda: self.website), (play, "say", self.said.append),
                              (mapvis, "newest", lambda slug: self.published), (mapvis, "KEPT", kept), (names, "AT", os.path.join(kept, "typings")),
                              (mapvis, "_was", SimpleNamespace(silent=0.0, sent=False, asked=None, boxes={}, words=""))):
            fake = mock.patch.object(on, name, new)
            fake.start()
            self.addCleanup(fake.stop)

    def write(self, name, old, new):
        """Save a file the way somebody does in the middle of playing."""
        path = os.path.join(self.folder, name)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        self.assertIn(old, text)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text.replace(old, new))
        later = os.path.getmtime(path) + 5
        os.utime(path, (later, later))

    def put(self, name, what):
        path = os.path.join(self.folder, *name.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(what if isinstance(what, bytes) else json.dumps(what).encode("utf-8"))

    def crash(self, error="NameError: name 'sya' isn't defined"):
        return {"crash": error, "when": "talk:host",
                "traceback": 'Traceback (most recent call last):\n  File "islands/mine/island.py", line 17, in meet\n' + error}


class WhatPlayHears(APageThatIsOpen):
    def test_what_is_printed_comes_out_in_the_terminal(self):
        self.assertEqual(play.Show("mine").heard([{"print": "3 apples"}, {"print": "4 apples"}]), [])
        self.assertEqual(self.said, ["3 apples", "4 apples"])

    def test_a_crash_is_in_the_terminal_and_in_the_box_with_its_line(self):
        self.write("island.py", 'yield say("Hey, you made it.", who="host")', 'yield sya("Hey.")')
        show = play.Show("mine")
        got = show.heard([self.crash()])
        self.assertEqual([(e["say"], e["code"]) for e in got],
                         [("island.py line 17 uses the name sya, which doesn't exist. Did you mean say?", 'yield sya("Hey.")')])
        self.assertTrue(self.said[1].endswith("mine/island.py:17"), self.said)
        self.assertEqual([line.strip() for line in self.said[2:]], [got[0]["say"], got[0]["code"]])
        # the same one again is still one mistake
        self.assertEqual(show.heard([self.crash()]), got)
        self.assertEqual(len(self.said), 4)

    def test_saving_the_file_takes_it_away_and_the_old_page_cannot_bring_it_back(self):
        show = play.Show("mine")
        before = show.state()["stamp"]
        self.assertEqual(len(show.heard([self.crash()], before)), 1)
        self.write("island.py", "you made it", "you did it")
        self.assertEqual(show.state()["errors"], [])
        self.assertEqual(show.heard([self.crash()], before), [])

    def test_the_terminal_says_when_nothing_is_wrong_with_it_anymore(self):
        show = play.Show("mine")
        show.state()
        self.write("island.py", 'yield say("Hey, you made it.", who="host")', 'yield say("Hey, you made it., who="host")')
        show.state()
        self.assertNotIn("saved", self.said[-1])
        self.write("island.py", 'yield say("Hey, you made it., who="host")', 'yield say("Hi.", who="host")')
        show.state()
        self.assertEqual(self.said[-1].strip(), "saved, so try it again in the game")
        self.write("island.py", '"Hi."', '"Hello."')
        show.state()
        self.assertEqual(len([line for line in self.said if "saved" in line]), 1)

    def test_git_takes_the_folder_away_for_a_moment(self):
        show = play.Show("mine")
        show.state()
        shutil.rmtree(self.folder)
        # new goes to another branch first, and then the game goes to the new island
        show.moving = True
        self.assertEqual(show.state()["errors"], [])
        show.moving = False
        self.assertIn("There's no folder called", show.state()["errors"][0]["say"])

    def test_a_missing_quote_is_only_told_once(self):
        self.write("island.py", 'yield say("Hey, you made it.", who="host")', 'yield say("Hey, you made it., who="host")')
        show = play.Show("mine")
        self.assertEqual([e["say"][:18] for e in show.state()["errors"]], ["island.py line 17 "])
        crash = dict(self.crash("SyntaxError: invalid syntax"), when="load")
        self.assertEqual(len(show.heard([crash])), 1)

    def test_a_spot_the_map_does_not_have(self):
        self.write("island.py", '@on_talk("host")', '@on_talk("hots")')
        got = play.Show("mine").heard([{"lost": ["hots"], "has": ROOM_SPOTS}])
        self.assertTrue(got[0]["say"].endswith("says hots, and there's no spot called that on this map. Did you mean host?"), got)

    def test_an_island_that_is_not_painted_yet_misses_no_map_and_no_spot(self):
        self.write("island.json", ',\n  "map": "atc-1"', "")
        show = play.Show("mine")
        self.assertEqual(show.state()["errors"], [])
        self.assertEqual(show.heard([{"lost": ["the_pot"], "has": ROOM_SPOTS}]), [])
        self.assertIn("the island isn't painted yet, so mine runs in the CS Club room for now", "".join(self.said))

    def test_the_game_gets_the_python_of_this_folder_too(self):
        server = play.Server(("127.0.0.1", 0), play.Handler)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with mock.patch.object(play.Handler, "show", play.Show("mine")):
            threading.Thread(target=server.serve_forever, daemon=True).start()
            with urllib.request.urlopen("http://127.0.0.1:%d/_play/hook.js" % server.server_port) as got:
                first, rest = got.read().decode("utf-8").split("\n", 1)
        # the next thing in the file is a bracket, so without the semicolon it would be one long line
        self.assertEqual((first[:19], first[-1:]), ("window.__blhsKit = ", ";"))
        sent = json.loads(first[19:-1])
        self.assertEqual((sent["island"], sorted(sent["files"])), ("mine", ["grape.py", "minigame.py", "vine.py"]))
        self.assertIn("def person(name", sent["files"]["grape.py"])
        self.assertIn("window.__blhsPlay = true", rest)

    def test_the_page_gets_all_of_this_over_http(self):
        with open(os.path.join(self.folder, "apples.py"), "w", encoding="utf-8") as f:
            f.write("PIES = 3\n")
        server = play.Server(("127.0.0.1", 0), play.Handler)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with mock.patch.object(play.Handler, "show", play.Show("mine")):
            threading.Thread(target=server.serve_forever, daemon=True).start()
            at = "http://127.0.0.1:%d" % server.server_port
            with urllib.request.urlopen(at + "/grapes/mine/island.json") as got:
                # nobody wrote apples.py down anywhere, and the game still hears about it
                self.assertEqual(sorted(json.load(got)["modules"]), ["apples.py", "island.py"])
            sent = json.dumps({"news": [self.crash()]}).encode("utf-8")
            with urllib.request.urlopen(at + "/_play/log", data=sent) as got:
                self.assertIn("island.py line 17", json.load(got)["errors"][0]["say"])


class APictureOfTheirOwn(APageThatIsOpen):
    PNG = b"\x89PNG\r\n\x1a\n and the rest of it"

    def setUp(self):
        super().setUp()
        server = play.Server(("127.0.0.1", 0), play.Handler)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.show = play.Show("mine")
        fake = mock.patch.object(play.Handler, "show", self.show)
        fake.start()
        self.addCleanup(fake.stop)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.at = "http://127.0.0.1:%d/_play/draw" % server.server_port

    def save(self, name, picture=PNG, origin="http://localhost:%d" % play.PORT):
        with urllib.request.urlopen(urllib.request.Request(self.at + "?name=" + name, data=picture, headers={"Origin": origin})) as got:
            return json.loads(got.read() or b"null")

    def test_it_goes_from_the_page_to_the_island(self):
        with urllib.request.urlopen(self.at + "?name=kitty") as got:
            self.assertIn("<title>Draw a picture</title>", got.read().decode("utf-8"))
        before = play.stamp(self.folder)
        self.assertTrue(self.save("kitty")["at"].endswith("/mine/art/kitty.png"))
        self.assertNotEqual(play.stamp(self.folder), before, "the game has to start over with it")
        with urllib.request.urlopen(self.at + ".png?name=kitty") as got:
            self.assertEqual(got.read(), self.PNG)

    def test_nothing_else_gets_in(self):
        self.assertIsNone(self.save("kitty", origin="https://somewhere.else"))
        self.assertIn("press Save again", self.save("kitty", b"GIF89a")["say"])
        self.assertTrue(self.save("..%2F..%2Fkitty")["at"].endswith("/mine/art/kitty.png"))
        self.show.folder = os.path.join(pump.EXAMPLES, "08-click")
        self.assertIn("The island in the game right now isn't yours.", self.save("kitty")["say"])
        self.assertFalse(os.path.exists(os.path.join(self.show.folder, "art")))

    def test_the_word_for_it(self):
        self.assertEqual([play.wants(words.split()) for words in ("draw boat", "Draw my new island.png", "hand in")], ["draw", "draw", "hand in"])
        with mock.patch.object(play, "draw") as opens:
            play.do("draw", ["draw", "My", "Boat.png"])
        opens.assert_called_once_with("my-boat")


class ANewerPlay(APageThatIsOpen):
    """After  get the newest  the new play.py goes on in the same terminal."""

    def types(self, *lines):
        server = mock.Mock()
        with mock.patch.object(builtins, "input", mock.Mock(side_effect=list(lines) + [EOFError])), \
                mock.patch.object(github, "newest", lambda: self.after() or True), mock.patch.object(play.Handler, "again", False), \
                mock.patch.object(play.Server, "open", [server]), mock.patch.object(play, "made_of", lambda: self.now), mock.patch.object(github, "say", self.said.append):
            play.typed(play.Show("mine"))
            return play.Handler.again, server.shutdown.called

    def test_it_only_starts_again_when_play_is_newer(self):
        self.now, self.after = 1, lambda: None
        self.assertEqual(self.types("get the newest"), (False, False))
        self.after = lambda: setattr(self, "now", 2)
        self.assertEqual(self.types("get the newest"), (True, True))
        self.assertIn("starts again by itself", self.said[-1])

    def test_it_waits_for_the_new_one_and_ends_with_it(self):
        ran, left, server = [], [], mock.Mock()
        with mock.patch.object(play.subprocess, "call", lambda words, env: ran.append((words[2:], "BLHS_PLAY_F5" in env)) or 3), mock.patch.object(play.os, "_exit", left.append), \
                mock.patch.object(play.Server, "open", [server]), mock.patch.dict(play.os.environ, BLHS_PLAY_F5="1"):
            play.start_again("mine", "2")
        self.assertEqual((ran, left, server.server_close.called), ([(["mine", "--no-open", "--year", "2"], False)], [3], True))


class WhereAPageOpens(APageThatIsOpen):
    def test_the_school_year_is_in_the_address(self):
        self.assertNotIn("year=", play.Show("mine").url())
        self.assertIn("&year=2", play.Show("mine", year="2").url())
        # the one somebody pressed on the page wins over the one play.py was started with
        self.assertIn("&year=4", play.Show("mine", year="2").url("4"))
        self.assertEqual([play.school_year({"year": [y]}) for y in ("1", "4", "5", "x")], ["1", "4", None, None])

    def test_there_are_only_four_years(self):
        for words in (["starter", "--year", "5"], ["starter", "--year"]):
            with self.assertRaises(SystemExit) as no:
                play.main(words)
            self.assertIn("four school years", str(no.exception))

    def test_the_game_picks_who_to_start_beside_unless_a_spot_is_asked_for(self):
        self.assertNotIn("&at=", play.Show("mine").url())
        self.assertIn("&at=trophies", play.Show("mine", at="trophies").url())

    def test_another_island_is_a_new_turn_and_a_save_is_not(self):
        show = play.Show("mine")
        first = show.state()
        self.write("island.py", "you made it", "you did it")
        saved = show.state()
        self.assertEqual(saved["turn"], first["turn"])
        self.assertNotEqual(saved["stamp"], first["stamp"])
        show.switch("mine", year="3")
        self.assertNotEqual(show.state()["turn"], first["turn"])


class AnIslandOnItsOwnMap(APageThatIsOpen):
    """A member makes a map in MAPVIS, names it in island.json or puts it in the folder, and plays their island on it."""

    def show(self, map_name):
        self.write("island.json", '"atc-1"', '"%s"' % map_name)
        show = play.Show("mine")
        return show, show.state(), show.url()

    MAP = {"version": "now-3", "map": {"w": 300, "h": 200, "spawn": [10, 20]}, "files": {}}, "now"

    def test_it_plays_on_the_map_from_mapvis(self):
        self.published = self.MAP
        show, state, url = self.show("maya-map")
        self.assertEqual((state["errors"], show.map, show.map_from), ([], "maya-map", None))
        self.assertIn("map=maya-map", url)
        self.assertEqual(show.row["map"], {"w": 300, "h": 200, "spawn": [10, 20]})
        self.assertEqual(self.said, ["  map       maya-map, the way it is in MAPVIS right now"])

    def test_a_map_that_is_not_published_falls_back_to_the_club_room(self):
        show, state, url = self.show("maya-map")
        self.assertEqual((state["errors"], show.map, show.map_from), ([], "mine-map", "/grapes/atc/map/"))
        self.assertIn("no map called maya-map in MAPVIS", self.said[0])
        self.published = None, "silent"
        mapvis._was.asked = None
        show = play.Show("mine")
        show.state()
        self.assertIn("MAPVIS doesn't answer", self.said[1])

    def test_another_name_for_the_map_is_told_about_again(self):
        self.published = self.MAP
        show, state, url = self.show("maya-map")
        self.write("island.py", "you made it", "you did it")
        show.state()
        self.assertEqual(len(self.said), 1)
        self.published = None, "missing"
        self.write("island.json", '"maya-map"', '"kelp-forest"')
        show.state()
        self.assertIn("no map called kelp-forest in MAPVIS", self.said[1])

    def test_a_map_the_game_has_is_never_called_a_typo_when_the_internet_is_out(self):
        self.website, self.published = None, (None, "silent")
        show, state, url = self.show("plaza-1")
        self.assertEqual(state["errors"], [])

    def test_a_map_with_a_typo_in_it_is_a_mistake(self):
        show, state, url = self.show("atc1")
        self.assertEqual([e["say"] for e in state["errors"]],
                         ["island.json line 5 names the map atc1, and there's no map called that. Did you mean atc-1?"])

    def test_the_map_of_another_island_brings_how_it_sounds_there(self):
        show = play.Show("mine")
        show.state()
        club = next(i for i in self.website if i["folder"] == "atc")
        self.assertEqual((show.map, show.map_from, show.row["map"]), ("mine-map", "/grapes/atc/map/", club["map"]))
        for field in manifest.OF_THE_MAP:
            self.assertEqual(show.row["island"]["extras"].get(field), club["island"]["extras"].get(field))
        self.assertNotIn("trophy", show.row["island"]["extras"])

    def test_a_map_in_the_folder_is_used_before_anything_else(self):
        for name, what in (("map.json", {"w": 40, "h": 30}), ("scene.png", b"a"), ("levels.png", b"b")):
            self.put("map/" + name, what)
        # the starter's line about the club's map is still in there
        got, = play.Show("mine").state()["errors"]
        self.assertEqual(got["say"], 'islands/atc and %s both have a map called "atc-1". Write another name as "map" in the island.json of one of them.'
                         % manifest.called(self.folder))
        self.assertEqual(got["code"], '"map": "atc-1"')
        show, state, url = self.show("maya-map")
        self.assertEqual((state["errors"], show.map, show.map_from, show.row["map"]), ([], "maya-map", None, {"w": 40, "h": 30}))


class AnIslandInTheWholeGame(APageThatIsOpen):
    """The game asks for a list of islands when it starts, and play.py puts the one somebody is making into it."""

    def test_it_comes_after_everybody_elses(self):
        show = play.Show("mine")
        self.assertEqual(show.islands()[:-1], self.website)
        self.assertEqual((show.islands()[-1]["folder"], show.islands()[-1]["island"]["name"]), ("mine", "My First Island"))

    def test_one_that_is_in_the_game_already_takes_its_own_place(self):
        show = play.Show("band")
        self.website = [dict(i, island=dict(i["island"], name="Old")) if i["folder"] == "band" else i for i in self.website]
        self.assertEqual([i["folder"] for i in show.islands()], [i["folder"] for i in self.website])
        self.assertEqual(next(i for i in show.islands() if i["folder"] == "band")["island"]["name"], "Band")

    def test_two_that_want_the_same_spot(self):
        self.write("island.json", '"owner": "you"', '"spot": "track-field"')
        got, = play.Show("mine").state()["errors"]
        self.assertEqual(got["say"], 'islands/track-field and %s both want the spot "track-field" on the ocean. Write another one as "spot" '
                         "in the island.json of one of them." % manifest.called(self.folder))
        self.assertEqual(got["code"], '"spot": "track-field",')

    def test_a_wrong_word_is_said_and_stays_out_of_the_game(self):
        self.write("island.json", '"owner": "you"', '"spot": "track-feild"')
        show = play.Show("mine")
        got, = show.state()["errors"]
        self.assertTrue(got["say"].endswith('says "track-feild", and there\'s no spot called that. Did you mean "track-field"?'), got)
        self.assertNotIn("spot", show.islands()[-1]["island"])

    def test_a_website_from_before_there_was_a_list(self):
        self.website = []
        self.assertIn("is older than this folder", play.Show("mine").state()["errors"][0]["say"])

    def test_a_folder_that_is_gone_leaves_nothing_behind(self):
        show = play.Show("mine")
        self.assertEqual(len(show.islands()), len(self.website) + 1)
        shutil.rmtree(self.folder)
        self.assertEqual(show.islands(), self.website)
        self.assertIn("If you gave it a new name", show.state()["errors"][0]["say"])

    def test_the_schools_own_two_are_on_no_list(self):
        with mock.patch.object(play, "find_islands", lambda: {"the-hub": os.path.join(pump.ISLANDS, "the-hub")}):
            show = play.Show("the-hub")
            self.assertEqual((show.islands(), show.map), (self.website, "hub"))

    def test_the_game_gets_it_over_http(self):
        asked = []

        class Website(play.Handler):
            def do_GET(self):
                asked.append(self.path)
                self.answer(200, b"theirs", "image/png")

        def serve(handler):
            server = play.Server(("127.0.0.1", 0), handler)
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            return "http://127.0.0.1:%d" % server.server_port

        self.put("pictures/map.webp", b"my picture")
        site = serve(Website)
        with mock.patch.object(play, "GAME", site), mock.patch.object(play.Handler, "show", play.Show("mine")):
            at = serve(play.Handler)

            def get(path):
                with urllib.request.urlopen(at + path) as got:
                    return got.headers["Content-Type"], got.read()
            self.assertEqual(json.loads(get("/grapes/islands.json")[1])["islands"][-1]["folder"], "mine")
            self.assertEqual(get("/grapes/mine/pictures/map.webp"), ("image/webp", b"my picture"))
            # the painting is the club's, and somebody else's island is the one from the website
            self.assertEqual(get("/grapes/mine/map/scene.png")[1], b"theirs")
            self.assertEqual(get("/grapes/band/island.py")[1], b"theirs")
            self.assertEqual(asked, ["/grapes/atc/map/scene.png", "/grapes/band/island.py"])


if __name__ == "__main__":
    unittest.main()
