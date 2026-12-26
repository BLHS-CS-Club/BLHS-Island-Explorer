"""The map of an island comes out of MAPVIS while somebody works on it, here with a pretend MAPVIS on this computer."""
import hashlib
import json
import os
import re
import shutil
import struct
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from unittest import mock

import play
from tests import pump
from tests.test_practice_and_examples import the_website
from tools import errors, github, manifest, mapvis, names

MAYA, FINN = "m" * 43, "f" * 43
WEBSITE = the_website()


class PretendMapvis(BaseHTTPRequestHandler):
    """Answers like server/publish.ts in MAPVIS: the one in the game for everybody, and the newest with a key for whoever may see it."""
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        at, _, query = self.path.partition("?")
        self.server.asked.append(self.path)
        if at.startswith("/file/"):
            what = self.server.files.get(at[6:])
            return self.answer(200 if what else 404, what or b"", "image/png")
        m, who = self.server.maps.get(at.split("/")[-1]), (self.headers.get("Authorization") or "").replace("Bearer ", "")
        if self.server.broken:
            return self.answer(500, b"<h1>oh no</h1>", "text/html")
        if at == "/api/v1/mine":
            if not self.server.new:
                return self.answer(404, b'{"error":"no such map"}', "application/json")
            nick = self.server.keys.get(who)
            return self.answer(200, json.dumps({"nick": nick, "lighthouse": None, "islands": self.server.ideas.get(nick, [])}).encode("utf-8"), "application/json") if nick else self.no(401, "key")
        if "now=1" in query:
            if who not in self.server.keys:
                return self.no(401, "key")
            if not m or self.server.keys[who] not in m["people"]:
                return self.no(404, "missing")
            return self.has(m["now"], "now-%d" % m["rev"]) if m["now"] else self.no(404, "not ready", boxes=m.get("boxes") or {}, **self.sent(m.get("sent")))
        return self.has(m["live"], 1) if m and m["live"] else self.no(404, "missing")

    def do_POST(self):
        said = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        nick = self.server.keys.get((self.headers.get("Authorization") or "").replace("Bearer ", ""))
        self.server.told.append((nick, self.path, said))
        self.answer(200, b'{"ok":true}', "application/json") if nick else self.no(401, "key")

    def no(self, status, code, **more):
        self.answer(status, json.dumps(dict(more, error=code, say="A sentence.")).encode("utf-8") if self.server.new else b'{"error":"no such map"}', "application/json")

    def sent(self, words):
        """What the page Paint says, when that comes along with a map that isn't ready yet."""
        sha = hashlib.sha256(words or b"").hexdigest()
        self.server.files[sha] = words
        return {"folder": {"paint.txt": {"bytes": len(words), "sha256": sha, "url": "/file/" + sha}}} if words else {}

    def has(self, island, version):
        def one(name):
            sha = hashlib.sha256(island[name]).hexdigest()
            self.server.files[sha] = island[name]
            return {"bytes": len(island[name]), "sha256": self.server.wrong or sha, "url": "/file/" + sha}
        m = dict(json.loads(island["map/map.json"]), version=version, provenance={"publishedAt": "x", "version": version})
        said = {"slug": m["slug"], "version": version, "map": m, "files": {n[4:]: one(n) for n in island if n.startswith("map/") and n != "map/map.json"}}
        if self.server.new:
            said["folder"] = {n: one(n) for n in island if not n.startswith("map/")}
            said["boxes"] = self.server.maps[m["slug"]].get("boxes") or {}
        self.answer(200, json.dumps(said).encode("utf-8"), "application/json")

    def answer(self, status, body, kind):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        pass


def painted(slug, scene=b"the first scene", spots=("host", "the_pot"), **more):
    """The files of an island in MAPVIS."""
    m = {"slug": slug, "w": 300, "h": 200, "spawn": [10, 20], "anchors": [{"name": s, "kind": "post", "x": 1, "y": 2} for s in spots], "paths": [{"name": "the_way", "points": [[1, 1], [2, 2]]}]}
    out = {"map/map.json": json.dumps(m).encode("utf-8"), "map/scene.png": scene, "map/levels.png": b"levels", "plan.json": b"{}"}
    return dict(out, **{n.replace("__", "/").replace("_png", ".png").replace("_txt", ".txt").replace("_webp", ".webp"): what for n, what in more.items()})


def pretend_mapvis(test):
    """Starts one, and everything play.py keeps about it goes into a folder that's gone after the test."""
    kept = tempfile.mkdtemp()
    test.addCleanup(shutil.rmtree, kept, ignore_errors=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), PretendMapvis)
    server.asked, server.files, server.broken, server.wrong, server.new, server.told, server.ideas = [], {}, False, None, True, [], {}
    server.keys = {MAYA: "maya", FINN: "finn"}
    server.maps = {"kelp": {"people": ["maya"], "rev": 1, "now": painted("kelp"), "live": None}}
    threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
    test.addCleanup(server.server_close)
    test.addCleanup(server.shutdown)
    for on, name, what in ((names, "AT", os.path.join(kept, "typings")), (mapvis, "KEPT", os.path.join(kept, "kept")),
                           (mapvis, "AT", "http://127.0.0.1:%d" % server.server_port), (mapvis, "_was", SimpleNamespace(silent=0.0, sent=False, asked=None, lit=None, boxes={}, words=""))):
        fake = mock.patch.object(on, name, what)
        fake.start()
        test.addCleanup(fake.stop)
    return server


class WithMapvis(unittest.TestCase):
    """play.py with somebody's own island that names a map in MAPVIS, and the website and the browser are only pretend."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(dir=pump.REPO)
        self.addCleanup(shutil.rmtree, self.dir)
        self.folder = os.path.join(self.dir, "mine")
        shutil.copytree(os.path.join(pump.PRACTICE, "starter"), self.folder)
        self.server = pretend_mapvis(self)
        self.said, self.website = [], WEBSITE
        self.patch(play, find_islands=lambda: {"mine": self.folder}, in_the_game=lambda: self.website, say=self.said.append)
        self.patch(github, say=self.said.append, opens=False)
        self.write("island.json", '"atc-1"', '"kelp"')

    def patch(self, on, **new):
        for name, what in new.items():
            fake = mock.patch.object(on, name, what)
            fake.start()
            self.addCleanup(fake.stop)

    def write(self, name, old, new):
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
            f.write(what)

    def later(self):
        """Some time goes by, so the next question isn't the same one as the last."""
        if mapvis._was.asked:
            mapvis._was.asked = (mapvis._was.asked[0], mapvis._was.asked[1] - 60, mapvis._was.asked[2])

    def scene(self, show):
        """What the game gets for the painting."""
        if not show.came.folder and not os.path.isfile(os.path.join(self.folder, "map", "scene.png")):
            return None
        with open(os.path.join(show.came.folder or self.folder, "map", "scene.png"), "rb") as f:
            return f.read()

    def show(self, key=MAYA):
        if key:
            mapvis.keep_key(key)
        show = play.Show("mine")
        show.state()
        return show

    def maps_asked(self):
        got = [a for a in self.server.asked if a.startswith("/api/")]
        del self.server.asked[:]
        return got


class TheNewestMap(WithMapvis):
    def test_the_way_it_was_saved_last_is_in_the_game(self):
        show = self.show()
        self.assertEqual((show.checked, show.map, self.scene(show)), ([], "kelp", b"the first scene"))
        self.assertEqual(show.row["map"], {"w": 300, "h": 200, "spawn": [10, 20]})
        self.assertIn("the way it is in MAPVIS right now", self.said[0])

    def test_nobody_asks_as_long_as_nobody_does_anything(self):
        show = self.show()
        self.assertEqual(self.maps_asked(), ["/api/v1/maps/kelp?now=1"])
        for _ in range(200):
            self.later()
            show.state()
        self.assertEqual(self.server.asked, [])

    def test_a_save_and_coming_back_both_get_what_is_new(self):
        show = self.show()
        before = show.state()["stamp"]
        self.later()
        show.back()
        self.assertEqual(show.state()["stamp"], before, "nothing is new, so the game doesn't start over")
        self.server.maps["kelp"].update(rev=2, now=painted("kelp", b"the second scene"))
        self.later()
        show.back()
        after = show.state()["stamp"]
        self.assertNotEqual(after, before)
        self.assertEqual(self.scene(show), b"the second scene")
        self.server.maps["kelp"].update(rev=3, now=painted("kelp", b"the third scene"))
        self.later()
        self.write("island.py", "you made it", "you did it")
        self.assertNotEqual(show.state()["stamp"], after)
        self.assertEqual(self.scene(show), b"the third scene")

    def test_a_save_and_a_look_at_the_game_right_after_it_are_one_question(self):
        show = self.show()
        self.maps_asked()
        self.later()
        show.back()
        show.seen = None
        show.state()
        self.assertEqual(len(self.maps_asked()), 1)

    def test_the_same_picture_only_comes_once(self):
        show = self.show()
        self.server.maps["kelp"].update(rev=2, now=dict(painted("kelp"), **{"map/levels.png": b"other levels"}))
        del self.server.asked[:]
        self.later()
        show.back()
        self.assertEqual(len([a for a in self.server.asked if a.startswith("/file/")]), 1)

    def test_pictures_for_the_game_come_along_and_the_plan_stays_in_mapvis(self):
        self.server.maps["kelp"]["now"] = painted("kelp", art__pot_png=b"a pot", pictures__card_webp=b"a card", paint_txt=b"A pot.")
        show = self.show()
        self.assertEqual(manifest.for_the_game(manifest.read(show.came.folder))["art"], ["pot.png"])
        self.assertEqual(show.row["pictures"], ["card.webp"])
        self.assertFalse(os.path.exists(os.path.join(show.came.folder, "plan.json")))
        self.assertEqual(sorted(manifest.walk(self.folder)), ["island.json", "island.py"], "nothing gets written into somebody's own folder")

    def test_what_is_painted_in_mapvis_is_not_gray(self):
        with open(os.path.join(manifest.REPO, "tools", "gray", "game.py"), "rb") as f:
            self.put("game.py", f.read())
        self.show()
        self.assertIn("The place of the game is a gray room until it's painted.", "\n".join(self.said))
        del self.said[:]
        self.server.maps["kelp"]["now"] = painted("kelp", art__stage_png=b"a room")
        self.later()
        self.show()
        self.assertNotIn("gray room", "\n".join(self.said))

    def test_the_boxes_from_the_scene_are_in_the_game_until_they_are_painted(self):
        with open(os.path.join(manifest.REPO, "tools", "gray", "game.py"), "rb") as f:
            self.put("game.py", f.read() + b"\n\nclass Tennis(MyGame):\n    def start(self):\n        self.machine = Actor(\"machine\", 320, 80)\n")

        def missing():
            return [e["say"] for e in show.checked if "machine" in e["say"]]

        # there's no painting and no floor yet, only a box on the Scene
        self.server.maps["kelp"].update(now=None, live=None, boxes={"machine": [34, 44, "#2f918b"], "../../evil": [1, 1, "#000000"]})
        show = self.show()
        self.assertIsNone(show.came.said)
        self.assertEqual(missing(), [])
        self.assertEqual(os.listdir(os.path.join(show.came.folder, "art")), ["machine.png"])
        with open(os.path.join(show.came.folder, "art", "machine.png"), "rb") as f:
            self.assertEqual(struct.unpack(">II", f.read()[16:24]), (34, 44))
        self.assertFalse(os.path.exists(os.path.join(self.folder, "art")), "a box isn't a picture, so it never gets into their own folder")
        self.assertIn("has to be painted: machine.", "\n".join(self.said))
        # somebody changes it on the Scene and comes back to the game
        self.server.maps["kelp"]["boxes"] = {"machine": [50, 44, "#2f918b"]}
        self.later()
        self.assertTrue(mapvis.newer(show.came))
        # and then it's painted
        self.server.maps["kelp"]["now"] = painted("kelp", art__machine_png=b"a machine")
        self.later()
        show = self.show()
        with open(os.path.join(show.came.folder, "art", "machine.png"), "rb") as f:
            self.assertEqual(f.read(), b"a machine")
        self.assertEqual(missing(), [])

    def test_a_picture_somebody_drew_is_the_one_they_see(self):
        self.put("art/pot.png", b"their own pot")
        self.server.maps["kelp"]["now"] = painted("kelp", art__pot_png=b"a pot", art__lid_png=b"a lid")
        show = self.show()
        with open(os.path.join(show.came.folder, "art", "pot.png"), "rb") as f:
            self.assertEqual(f.read(), b"their own pot")
        self.assertIn("art/pot.png is in your folder and in MAPVIS", "\n".join(self.said))
        self.assertTrue(os.path.isfile(os.path.join(show.came.folder, "art", "lid.png")))

    def test_the_page_gets_all_of_it_over_http(self):
        self.server.maps["kelp"]["now"] = painted("kelp", art__pot_png=b"a pot")
        self.show()
        server = play.Server(("127.0.0.1", 0), play.Handler)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.patch(play.Handler, show=play.Show("mine"))
        threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()

        def get(path, **more):
            with urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:%d%s" % (server.server_port, path), **more)) as got:
                return got.read()
        self.assertEqual(json.loads(get("/_play/state"))["errors"], [])
        self.assertEqual(json.loads(get("/grapes/mine/map/map.json"))["slug"], "kelp")
        self.assertEqual(get("/grapes/mine/map/scene.png"), b"the first scene")
        self.assertEqual(get("/grapes/mine/art/pot.png"), b"a pot")
        self.assertIn("pot.png", json.loads(get("/grapes/mine/island.json"))["art"])
        self.server.maps["kelp"].update(rev=2, now=painted("kelp", b"the second scene"))
        self.later()
        get("/_play/back", data=b"")
        get("/_play/state")
        self.assertEqual(get("/grapes/mine/map/scene.png"), b"the second scene")

        # and whoever only loads the page again gets it too, a moment later
        self.server.maps["kelp"].update(rev=3, now=painted("kelp", b"the third scene"))
        self.later()
        was = json.loads(get("/_play/state?fresh=1"))["stamp"]
        until = time.monotonic() + 20
        while json.loads(get("/_play/state"))["stamp"] == was and time.monotonic() < until:
            time.sleep(0.05)
        self.assertEqual(get("/grapes/mine/map/scene.png"), b"the third scene")

    def test_the_names_on_the_map_are_there_for_vs_code(self):
        show = self.show()

        def offered(module="vine"):
            with open(os.path.join(names.AT, module + ".pyi"), encoding="utf-8") as f:
                return f.read()
        self.assertIn("Spot = Literal['host', 'the_pot']", offered())
        self.assertIn("Walk = Literal['the_way']", offered())
        self.assertIn("def guide_to(anchor: Spot)", offered())
        self.assertIn("def on_talk(anchor: Spot)", offered("grape"))
        self.assertIn("Line = Literal['the_way', 'anywhere']", offered("grape"))
        self.assertIn("Does = Literal['cheers', 'dances', 'jogs', 'chats']", offered("grape"))
        self.assertIn("at: Spot=None, facing: Any='south', label: Any='A student', walks: Line=None, does: Does=None, pace: Pace=None", offered("grape"))
        self.server.maps["kelp"].update(rev=2, now=painted("kelp", spots=("host", "the_lid")))
        self.later()
        show.back()
        show.state()
        self.assertIn("Spot = Literal['host', 'the_lid']", offered())


class TheNamesOfThePictures(WithMapvis):
    """Everything in the game has its name from MAPVIS already, so nobody writes it into paint.txt a second time. check and hand in do that, because GitHub can't ask MAPVIS."""

    def setUp(self):
        super().setUp()
        with open(os.path.join(manifest.REPO, "tools", "gray", "game.py"), "rb") as f:
            self.put("game.py", f.read())
        self.server.maps["kelp"].update(now=None, live=None, boxes={"machine": [34, 44, "#2f918b"], "tennis_ball": [8, 8, "#d8e04a"]})
        mapvis.keep_key(MAYA)

    def paper(self):
        with open(os.path.join(self.folder, "paint.txt"), encoding="utf-8") as f:
            return f.read()

    def asks_for(self, *names, more=""):
        """The game is one of their own now, and these are the pictures in it."""
        self.put("game.py", ("from minigame import Actor, Game\n\n\nclass MyGame(Game):\n    def start(self):\n%s%s" % (
            "".join("        self.a_%s = Actor(\"%s\", 320, 80)\n" % (n, n) for n in names), more)).encode("utf-8"))
        return [e["say"] for e in errors.in_the_code(self.folder) if "asks for" in e["say"]]

    def test_the_scene_is_enough(self):
        self.asks_for("machine", "tennis_ball")
        self.assertEqual(mapvis.paint(self.folder), "")
        self.assertEqual(self.paper(), manifest.FROM_MAPVIS + "\n\nTHINGS\nmachine: machine\ntennis_ball: tennis ball\n")
        self.assertEqual((self.asks_for("machine", "tennis_ball"), manifest.read(self.folder).gray), ([], ["machine", "tennis_ball"]))
        # somebody draws another box, and the old one is gone
        self.server.maps["kelp"]["boxes"] = {"machine": [34, 44, "#2f918b"], "net": [60, 20, "#ffffff"]}
        self.assertRegex(self.asks_for("net")[0], r"game\.py line 6 asks for a picture called net, and there isn't one\. .*If it's a new one, draw a box called net on the Scene in MAPVIS\.$")
        mapvis.paint(self.folder)
        self.assertEqual((self.asks_for("net"), manifest.read(self.folder).gray), ([], ["machine", "net"]))

    def test_a_move_in_the_game_is_enough_too(self):
        self.server.maps["kelp"]["boxes"]["net"] = [60, 20, "#ffffff"]
        mapvis.paint(self.folder)
        game = dict(more='        self.a_machine.play("shoot")\n        for one in [self.a_net]:\n            one.play("fly_away")\n')
        self.assertRegex(self.asks_for("machine", "net", **game)[0], r'a move called shoot, and machine has none .* under Moves on the page Paint in MAPVIS, like "machine, shoot: what it looks like"\.$')
        mapvis.paint(self.folder)
        self.assertTrue(self.paper().endswith("\n\nMOVES\nmachine, shoot: shoot\n" + "".join("%s, fly_away: fly away\n" % n for n in ("machine", "tennis_ball", "net"))), self.paper())
        self.assertEqual(self.asks_for("machine", "net", **game), [])
        # there are words for it now, so a move without a line is a mistake again
        self.server.maps["kelp"]["sent"] = b"THINGS\nmachine: a ball machine\n\nMOVES\nmachine, shoot: throws a ball out\n"
        mapvis.paint(self.folder)
        self.assertEqual([re.search(r"a move called (\w+)", say)[1] for say in self.asks_for("machine", "net", **game)], ["fly_away"])

    def test_a_move_with_a_strange_name_stays_out(self):
        self.asks_for("machine", more='        self.a_machine = Actor(5, 1, 1)\n        self.a_machine.play("Oh no:\\n")\n')
        mapvis.paint(self.folder)
        self.assertNotIn("MOVES", self.paper())

    def test_what_somebody_wrote_on_the_page_paint_comes_along(self):
        words = b"ISLAND\r\nA tennis court on a rock.\r\n\r\nTHINGS\r\nmachine: a ball machine\r\n\r\nMOVES\r\nmachine, shoot: throws a ball out\r\n"
        self.server.maps["kelp"].update(now=painted("kelp", art__net_png=b"a net", art__stage_png=b"a room", paint_txt=words))
        self.assertEqual(mapvis.paint(self.folder), "")
        self.assertIn("ISLAND\nA tennis court on a rock.\n\nTHINGS\ntennis_ball: tennis ball\nnet: net\nmachine: a ball machine\n\nMOVES\nmachine, shoot: throws a ball out\n", self.paper())
        isle = manifest.read(self.folder)
        self.assertEqual((manifest.things_in(self.paper())[-3:], list(isle.moves), isle.map), (["tennis_ball", "net", "machine"], ["machine-shoot"], []))

    def test_the_words_can_come_before_anything_is_painted(self):
        self.server.maps["kelp"]["sent"] = b"THINGS\nmachine: a ball machine\n\nMOVES\nmachine, shoot: throws a ball out"
        mapvis.paint(self.folder)
        self.assertIn("THINGS\ntennis_ball: tennis ball\nmachine: a ball machine\n\nMOVES\nmachine, shoot: throws a ball out\n", self.paper())
        self.assertEqual(manifest.read(self.show().came.folder).moves, {"machine-shoot": -8})

    def test_the_running_game_knows_all_of_it_before_that(self):
        self.put("paint.txt", b"THINGS\nold_thing: something from before")
        self.server.maps["kelp"].update(now=painted("kelp", paint_txt=b"MOVES\nmachine, shoot: throws a ball out"))
        self.asks_for("machine", more="        self.a_machine.play(\"shoot\")\n")
        show = self.show()
        self.assertEqual([e["say"] for e in show.checked if "asks for" in e["say"]], [])
        self.assertEqual(manifest.read(show.came.folder).moves, {"machine-shoot": -8})
        self.assertEqual(self.paper(), "THINGS\nold_thing: something from before", "the game only looks, and check and hand in write it")

    def test_the_small_game_from_new_and_his_own_words_stay(self):
        with open(os.path.join(manifest.REPO, "tools", "gray", "paint.txt"), "rb") as f:
            self.put("paint.txt", f.read().rstrip() + b"\nlid: the lid of a big pot\n")
        mapvis.paint(self.folder)
        self.assertTrue(self.paper().startswith("THINGS\nfirst_thing: first thing\nsecond_thing: second thing\nthird_thing: third thing\nlid: the lid of a big pot\n\n" + manifest.FROM_MAPVIS), self.paper())
        once = self.paper()
        mapvis.paint(self.folder)
        self.assertEqual(self.paper(), once)
        # a file with a mistake in it can still ask for them
        self.put("game.py", b"class MyGame(\n")
        mapvis.paint(self.folder)
        self.assertEqual(self.paper(), once)
        self.asks_for("machine")
        mapvis.paint(self.folder)
        self.assertTrue(self.paper().startswith("THINGS\nlid: the lid of a big pot\n\n" + manifest.FROM_MAPVIS), self.paper())

    def test_when_mapvis_does_not_say_anything_the_names_stay(self):
        mapvis.paint(self.folder)
        once, self.server.broken = self.paper(), True
        self.assertEqual(mapvis.paint(self.folder), "  MAPVIS doesn't answer right now, so your pictures have the names from the last time.")
        self.server.broken = False
        del self.server.keys[MAYA]
        self.assertEqual(mapvis.paint(self.folder), "  kelp is in MAPVIS, and you haven't said yet that it may show your maps on this computer, so your pictures have the names from the last time. "
                                                    "Type  connect  to change that.")
        self.assertEqual(self.paper(), once)

    def test_an_island_without_a_map_in_mapvis_keeps_its_own(self):
        self.put("paint.txt", b"THINGS\nfirst_thing: write here what it looks like, and give it a better name\n")
        self.maps_asked()
        self.write("island.json", '"kelp"', '"atc-1"')
        self.assertEqual((mapvis.paint(self.folder), self.maps_asked()), ("", []), "that one is in the game already")
        self.write("island.json", '"atc-1"', '"nowhere"')
        self.assertEqual(mapvis.paint(self.folder), "")
        self.assertIn("write here what it looks like", self.paper())
        self.assertIn('write a line for it under THINGS in paint.txt, like "pot: what it looks like".', self.asks_for("pot")[0])


class WhenSomethingIsWrong(WithMapvis):
    def test_without_internet_it_is_the_map_from_the_last_time(self):
        self.show()
        self.server.broken, self.said[:] = True, []
        self.later()
        show = self.show()
        self.assertEqual((show.map, self.scene(show)), ("kelp", b"the first scene"))
        self.assertIn("from the last time, because MAPVIS doesn't answer", self.said[0])

    def test_without_internet_and_without_a_last_time_it_is_the_club_room(self):
        self.server.broken = True
        show = self.show()
        self.assertEqual((show.checked, show.map, show.map_from), ([], "mine-map", "/grapes/atc/map/"))
        self.assertIn("MAPVIS doesn't answer right now, so mine runs in the CS Club room", self.said[0])

    def test_the_next_saves_do_not_wait_for_a_mapvis_that_is_off(self):
        self.server.broken = True
        show = self.show()
        self.maps_asked()
        self.write("island.py", "you made it", "you did it")
        show.state()
        self.assertEqual(self.maps_asked(), [])
        # somebody who comes back to the game gets a new try
        self.server.broken = False
        show.back()
        show.state()
        self.assertEqual(self.scene(show), b"the first scene")

    def test_a_picture_that_does_not_arrive_in_one_piece(self):
        show = self.show()
        self.server.maps["kelp"].update(rev=2, now=painted("kelp", b"the second scene"))
        self.server.wrong = "0" * 64
        self.later()
        show.back()
        show.state()
        self.assertEqual(self.scene(show), b"the first scene")

    def test_a_key_that_does_not_work_any_more(self):
        show = self.show("x" * 43)
        self.assertIsNone(mapvis.key())
        self.assertEqual((show.map, show.came.how), ("mine-map", "connect"))
        self.assertIn("Type  connect  to change that", self.said[0])

    def test_somebody_who_is_not_in_the_group(self):
        show = self.show(FINN)
        self.assertEqual((show.map, show.came.how), ("mine-map", "missing"))
        self.assertIn("there's no map called kelp in MAPVIS, or it's in a group you aren't in", self.said[0])
        # once it's in the game everybody can see that one
        self.server.maps["kelp"]["live"] = painted("kelp", b"the one in the game")
        self.later()
        show.back()
        show.state()
        self.assertEqual(self.scene(show), b"the one in the game")

    def test_a_map_that_is_not_painted_yet(self):
        self.server.maps["kelp"]["now"] = None
        self.assertEqual(self.show().map, "mine-map")
        self.assertIn("kelp isn't painted in MAPVIS yet", self.said[0])

    def test_a_map_in_the_game_and_one_in_mapvis_with_the_same_name(self):
        self.write("island.json", '"kelp"', '"plaza-1"')
        self.server.maps["plaza-1"] = {"people": ["maya"], "rev": 1, "now": painted("plaza-1"), "live": None}
        show = self.show()
        self.assertEqual((show.map_from, self.maps_asked()), ("/grapes/spanish/map/", []))

    def test_a_map_that_somebody_painted_by_hand_is_never_replaced(self):
        for name, what in (("map.json", b'{"w": 40, "h": 30, "anchors": []}'), ("scene.png", b"by hand"), ("levels.png", b"b")):
            self.put("map/" + name, what)
        show = self.show()
        self.assertEqual((self.scene(show), self.maps_asked()), (b"by hand", []))

    def test_a_name_that_would_leave_the_folder(self):
        said = {"files": {"../../play.py": {"sha256": "0" * 64}, "scene.png": {"sha256": "1" * 64}, "x.exe": {"sha256": "1" * 64}},
                "folder": {"island.py/../../x.py": {"sha256": "0" * 64}, "art/pot.png": {"sha256": "../../../x"}, "plan.json": {"sha256": "1" * 64}}}
        self.assertEqual(list(mapvis.files(said)), ["map/scene.png"])

    def test_mapvis_cannot_send_code(self):
        # the game runs an island.py, and that one only ever comes out of the folder
        self.assertEqual(mapvis.files({"files": {}, "folder": {n: {"sha256": "1" * 64} for n in ("island.py", "island.json", "vine.py")}}), {})


class AfterAYes(WithMapvis):
    """The map got copied into the island's folder with a yes, and then somebody goes on with it in MAPVIS."""

    def setUp(self):
        super().setUp()
        self.server.maps["kelp"]["now"] = painted("kelp", art__pot_png=b"a pot")
        mapvis.keep_key(MAYA)
        said, _ = mapvis.newest("kelp")
        self.put("map/map.json", mapvis.map_json(self.folder, said))
        for name, at in mapvis.together(self.folder, said).items():
            if name.startswith(("map/", "art/")):
                with open(at, "rb") as f:
                    self.put(name, f.read())

    def test_the_newer_one_is_in_the_game_and_the_old_picture_goes_too(self):
        self.server.maps["kelp"].update(rev=2, now=painted("kelp", b"the second scene", art__pot_png=b"a better pot"))
        show = self.show()
        self.assertEqual(self.scene(show), b"the second scene")
        with open(os.path.join(show.came.folder, "art", "pot.png"), "rb") as f:
            self.assertEqual(f.read(), b"a better pot")
        self.assertNotIn("in your folder and in MAPVIS", "\n".join(self.said))

    def test_without_mapvis_the_one_in_the_folder_is_good_enough(self):
        shutil.rmtree(os.path.join(mapvis.KEPT, "maps"))
        self.server.broken = True
        show = self.show()
        self.assertEqual((show.map, show.came.folder, self.scene(show)), ("kelp", None, b"the first scene"))
        self.assertIn("MAPVIS doesn't answer right now, so the game uses the one in the folder", self.said[0])


class TheKey(WithMapvis):
    """It comes through the browser once: play.py sends somebody to a page in MAPVIS, and that page sends them back with a key."""

    def setUp(self):
        super().setUp()
        self.patch(github, opens=True)
        self.opened = []
        self.patch(github.webbrowser, open=self.opened.append)
        self.page = play.Server(("127.0.0.1", 0), play.Handler)
        self.addCleanup(self.page.server_close)
        self.addCleanup(self.page.shutdown)
        self.patch(play.Handler, show=play.Show("mine"))
        threading.Thread(target=self.page.serve_forever, args=(0.01,), daemon=True).start()

    def go(self, path):
        """Where the browser gets sent."""
        class Stay(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *_):
                return None
        try:
            with urllib.request.build_opener(Stay).open("http://127.0.0.1:%d%s" % (self.page.server_port, path)) as got:
                return got.status
        except urllib.error.HTTPError as e:
            e.close()
            return e.headers["Location"]

    def test_the_first_look_at_the_game_goes_past_mapvis_and_the_next_one_does_not(self):
        to = urllib.parse.urlparse(self.go("/"))
        asked = urllib.parse.parse_qs(to.query)
        self.assertEqual("%s://%s%s" % (to.scheme, to.netloc, to.path), mapvis.AT + "/play")
        self.assertEqual(asked["back"], ["http://localhost:%d/_play/mapvis" % play.PORT])
        self.assertIn("scene=pmap", self.go("/"), "somebody who doesn't want to can go on without it")
        back = self.go("/_play/mapvis?key=%s&state=%s" % (MAYA, asked["state"][0]))
        self.assertIn("map=kelp", back)
        self.assertEqual(mapvis.key(), MAYA)
        self.assertIn("map=kelp", self.go("/"))

    def waits_for_the_key(self):
        """Somebody types new on a computer that MAPVIS doesn't know. This is the state in the address that opens."""
        self.made = []

        def new_island(name=None, first=False):
            if not mapvis.key():
                raise mapvis.WhoIsIt("  who")
            self.made.append(name)
            return "chess"
        self.patch(github, new_island=new_island, remember=lambda name: None)
        self.patch(play, find_islands=lambda: {"mine": self.folder, "chess": self.folder})
        self.assertTrue(play.follow(play.Handler.show, "new", ["new", "chess"]))
        self.assertIn("Press Show them on that page, and then your island comes by itself.", self.said[-1])
        return urllib.parse.parse_qs(urllib.parse.urlparse(self.opened[-1]).query)["state"][0]

    def test_new_goes_on_by_itself_after_that(self):
        self.go("/_play/mapvis?key=%s&state=%s" % (MAYA, self.waits_for_the_key()))
        until = time.monotonic() + 10
        while play.Handler.show.island != "chess" and time.monotonic() < until:
            time.sleep(0.01)
        self.assertEqual((self.made, play.Handler.show.island, play.Handler.waits), (["chess"], "chess", None))

    def test_and_not_when_somebody_does_not_want_to(self):
        self.go("/_play/mapvis?state=" + self.waits_for_the_key())
        self.assertEqual((self.made, play.Handler.waits), ([], None))

    def test_nobody_gets_a_question_they_cannot_answer(self):
        with mock.patch.object(github.nobody, "asks", True, create=True), self.assertRaises(SystemExit) as out:
            github.ask("  Which one, Low Tide or Chess? ")
        self.assertEqual(str(out.exception), "  Which one, Low Tide or Chess?\n  Type  new  again, and then you can answer that.")

    def test_nobody_else_can_give_it_a_key(self):
        self.go("/")
        for wrong in ("", "&state=", "&state=x", "&state=%C3%A4"):
            self.assertIn("scene=pmap", self.go("/_play/mapvis?key=%s%s" % (FINN, wrong)))
            self.assertIsNone(mapvis.key())
        self.assertIn("scene=pmap", self.go("/_play/mapvis?key=short&state=" + mapvis._state))
        self.assertIsNone(mapvis.key())

    def test_not_now_goes_on_without_one(self):
        self.go("/")
        self.assertIn("map=mine-map", self.go("/_play/mapvis?state=" + mapvis._state))
        self.assertIn("You go on without MAPVIS for now.", self.said[-1])

    def test_it_is_in_a_folder_of_the_person_and_never_in_this_one(self):
        self.go("/")
        self.go("/_play/mapvis?key=%s&state=%s" % (MAYA, mapvis._state))
        for here, _, files in os.walk(self.dir):
            for name in files:
                with open(os.path.join(here, name), "rb") as f:
                    self.assertNotIn(MAYA.encode("ascii"), f.read(), name)
        self.assertNotIn(MAYA, "\n".join(self.said))

    def test_nobody_gets_sent_anywhere_when_no_one_sits_at_the_terminal(self):
        self.patch(github, opens=False)
        self.assertIn("scene=pmap", self.go("/"))
        self.assertEqual(self.opened, [])

    def test_the_old_mapvis_has_no_keys(self):
        self.server.new = False
        self.assertIn("scene=pmap", self.go("/"))
        self.assertIn("there's no map called kelp in MAPVIS", self.said[0])
        self.server.maps["kelp"]["live"] = painted("kelp")
        self.later()
        play.Handler.show.back()
        self.assertIn("map=kelp", self.go("/"))
        self.assertNotIn("connect", "\n".join(self.said))

    def test_connect_opens_the_page_again(self):
        mapvis.connect(play.Handler.show, play.PORT)
        self.assertEqual(self.opened, [mapvis.door(play.PORT)])

    def test_every_mapvis_has_a_key_of_its_own(self):
        mapvis.keep_key(MAYA)
        self.patch(mapvis, AT="http://127.0.0.1:1")
        self.assertIsNone(mapvis.key())
        mapvis.keep_key(FINN)
        mapvis.keep_key(None)
        self.patch(mapvis, AT="http://127.0.0.1:%d" % self.server.server_port)
        self.assertEqual(mapvis.key(), MAYA)


class WhoIsWho(unittest.TestCase):
    """MAPVIS knows which islands somebody may build, and it hears how far the lighthouse is."""

    def setUp(self):
        self.server = pretend_mapvis(self)
        self.works = [True] * 7 + [False] * 5
        fake = mock.patch.multiple(github, kept_first=lambda: {"name": "maya", "works": self.works}, say=lambda text: None)
        fake.start()
        self.addCleanup(fake.stop)

    def told(self):
        """Nobody waits for it, so the test does."""
        for t in threading.enumerate():
            if t.name.endswith("(tell)"):
                t.join(5)
        return self.server.told

    def test_whose_islands(self):
        self.assertEqual(mapvis.mine(), ("no key", {}))
        mapvis.keep_key(MAYA)
        self.server.ideas["maya"] = [{"slug": "surf", "title": "Surf", "spot": "surf", "idea": "yes"}]
        there, said = mapvis.mine()
        self.assertEqual((there, said["nick"], [i["idea"] for i in said["islands"]]), ("here", "maya", ["yes"]))
        self.server.broken = True
        self.assertEqual(mapvis.mine()[0], "silent")
        self.server.broken, self.server.new = False, False
        self.assertEqual(mapvis.mine()[0], "old")
        self.assertEqual(mapvis.key(), MAYA, "the old one says nothing about a key, so it stays")

    def test_a_key_that_got_taken_back(self):
        mapvis.keep_key("x" * 43)
        self.assertEqual(mapvis.mine(), ("no key", {}))
        self.assertIsNone(mapvis.key())

    def test_how_far_the_lighthouse_is(self):
        mapvis.lighthouse()
        self.assertEqual(self.told(), [], "nobody knows whose it is yet")
        mapvis.keep_key(MAYA)
        for n in (7, 7, 12):
            self.works = [True] * n + [False] * (12 - n)
            mapvis.lighthouse()
            self.told()
        self.assertEqual(self.server.told, [("maya", "/api/v1/lighthouse", {"done": n, "of": 12}) for n in (7, 12)], "the same number only goes there once")

    def test_a_lighthouse_nobody_has_started(self):
        mapvis.keep_key(MAYA)
        self.works = []
        mapvis.lighthouse()
        self.assertEqual(self.told(), [])


class TheNames(unittest.TestCase):
    def test_every_word_is_in_there(self):
        for module in ("vine", "grape"):
            with open(os.path.join(pump.REPO, module + ".py"), encoding="utf-8") as f:
                source = f.read()
            out = names.written(source, (["host"], [], []))
            compile(out, module, "exec")
            for word in re.findall(r"^def ([a-z]\w*)\(", source, re.M):
                self.assertIn("\ndef %s(" % word, out)

    def test_a_map_without_names_and_no_map_at_all(self):
        with tempfile.TemporaryDirectory() as temp:
            path = os.path.join(temp, "map.json")
            self.assertEqual(names.on_the_map(path), ([], [], []))
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"anchors": [{"name": "it's \"here\""}, {"name": 3}, "x", {}]}, f)
            self.assertEqual(names.on_the_map(path)[0], ['it\'s "here"'])
            names.offer(path, temp)
            with open(os.path.join(temp, "vine.pyi"), encoding="utf-8") as f:
                compile(f.read(), "vine.pyi", "exec")

    def test_a_file_that_is_the_same_stays_the_way_it_is(self):
        # VS Code reads it again every time it gets written
        with tempfile.TemporaryDirectory() as temp:
            at = os.path.join(pump.ISLANDS, "track-field", "map", "map.json")
            names.offer(at, temp)
            os.utime(os.path.join(temp, "vine.pyi"), (1, 1))
            names.offer(at, temp)
            self.assertEqual(os.path.getmtime(os.path.join(temp, "vine.pyi")), 1)


if __name__ == "__main__":
    unittest.main()
