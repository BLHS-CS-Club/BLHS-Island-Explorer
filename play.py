"""Run the real game on your island.

    python play.py                  plays your own island, or the starter if you don't have one yet
    python play.py show me          plays the finished lighthouse, so you see what yours has to do
    python play.py list             says which of the tasks are done in your lighthouse
    python play.py atc              plays the island in that folder
    python play.py atc --year 2     plays it in that school year, 1 to 4
    python play.py --new            makes the folder for your island, when your idea for it has a yes in MAPVIS
    python play.py connect          tells MAPVIS that this is your computer
    python play.py check            looks for mistakes, and nothing goes to GitHub
    python play.py hand in          looks for mistakes and puts your island on GitHub
    python play.py get the newest   gets everything new, and your own island stays the way it is
    python play.py review           shows the islands that got handed in, for the ones who say yes to them

Leave it running, because the game reloads every time you save a file, and if
something is wrong it shows on top of the game and here in the terminal. While
it runs you can type  hand in  or  get the newest  right there, and  draw boat
opens a page where you draw a picture called boat for your island.

You don't need the engine, Node or a build for any of this, since play.py gets
the game from the website and puts the island from this folder into it. It's on
the ocean, on the Map, in the schedule and in the Guide, only on your computer.
"""
import gzip
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

REPO = os.path.dirname(os.path.abspath(__file__))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from tools import button, editor, errors, finished, github, manifest, mapvis, names, review, steps  # noqa: E402  (needs the path line above)
from tools.errors import rel  # noqa: E402

# where the game itself comes from (set BLHS_GAME_URL to point at a different copy)
GAME = os.environ.get("BLHS_GAME_URL", "https://blhs-island-explorer.vercel.app").rstrip("/")

# the folders that hold islands: first/ has everybody's first one, islands/ has the ones for the game,
# the finished ones and the ones somebody still builds, games/ has nine small games to change,
# examples/ has small islands that show one thing each, and template/ has the starter and the
# finished lighthouse that everybody builds first
ROOTS = ("first", "islands", "games", "games/steps", "examples", "template")
FINISHED = "lighthouse"

# the map an island runs on when its own map hasn't been painted yet (the CS Club room)
ROOM = "atc-1"

# the game is served here on your own machine (set BLHS_PLAY_PORT to use a different number)
PORT = int(os.environ.get("BLHS_PLAY_PORT") or 5290)
# the finished lighthouse is next to it
NEXT_TO_IT = PORT + 1
YEARS = ("1", "2", "3", "4")
HOOK = '<script src="/_play/hook.js"></script>'
# what every island runs on
KIT = ("vine.py", "grape.py", "minigame.py")
KINDS = {".py": "text/x-python; charset=utf-8", ".json": "application/json; charset=utf-8", ".png": "image/png",
         ".webp": "image/webp"}
PASS_ALONG = ("Cache-Control", "Content-Encoding", "Content-Range", "Accept-Ranges", "ETag",
              "Last-Modified")


def find_islands():
    """Every island folder here, as {name: folder path}, where the name is the folder's own name."""
    found = {}
    for root in ROOTS:
        base = os.path.join(REPO, root)
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            folder = os.path.join(base, name)
            if os.path.isfile(os.path.join(folder, "island.json")) and name not in found:
                # in template/ is only what everybody starts with
                found[name] = finished.folder() if name == FINISHED else folder
    return dict(found, **review.here)


def kit():
    """The python every island runs on, out of this folder. The game takes it when it's newer than its own."""
    out = {}
    for name in KIT:
        if os.path.isfile(os.path.join(REPO, name)):
            with open(os.path.join(REPO, name), encoding="utf-8") as f:
                out[name] = f.read()
    return out


def made_of():
    """What play.py itself runs on, as {file: when it was saved}, so it knows when  get the newest  brought a newer one."""
    here = [os.path.join(REPO, "play.py")] + [os.path.join(REPO, "tools", n) for n in os.listdir(os.path.join(REPO, "tools"))]
    out = {}
    for file in here:
        if file.endswith((".py", ".js", ".html")):
            with open(file, "rb") as f:
                out[file] = github.sha(f.read())
    return out


def stamp(folder):
    """A number that changes whenever a file in the island gets saved, copied in or deleted."""
    all_of_them = 0.0
    for here in [folder] + [os.path.join(folder, sub) for sub in ("art", "map", "pictures")]:
        for name in os.listdir(here) if os.path.isdir(here) else ():
            if name.endswith(tuple(KINDS)) or name == "paint.txt":
                try:
                    # the sum and not the newest one, because a file that's copied in from Drive can be older than the rest
                    all_of_them += os.path.getmtime(os.path.join(here, name))
                except OSError:
                    pass  # it was deleted or renamed just now, and the next look sees that
    return all_of_them


def in_the_game():
    """Every island on the website, out of the list the game asks for when it starts. None when it doesn't answer."""
    try:
        with urllib.request.urlopen(GAME + "/grapes/islands.json", timeout=15) as got:
            return json.loads(got.read().decode("utf-8"))["islands"]
    except (urllib.error.HTTPError, ValueError, KeyError):
        return []
    except Exception:
        return None


def check(folder, shown=None):
    """What is wrong with the island before the game even runs it, as a list of errors. shown is the island together with what MAPVIS has for it."""
    # it needs no map before it's handed in, so only the terminal says that there is none
    no_map = manifest.NO_MAP % manifest.read(folder).at
    return errors.in_the_code(folder, shown) + errors.in_the_json(folder, [f for f in manifest.faults(folder) if f != no_map])


def say(text):
    print(text, flush=True)


def school_year(asked):
    """The year in an address, or None when there isn't a real one in it."""
    year = (asked.get("year") or [""])[0]
    return year if year in YEARS else None


def playing(island, year=None):
    return "  playing   %s%s" % ("the finished lighthouse" if island == FINISHED else rel(find_islands()[island]), " in year %s" % year if year else "")


def next_up(island):
    """What somebody can type in the terminal while they play this one."""
    if island == "starter":
        return "  this is the starter, so type  first  here to make an island of your own, or  stop  to end it"
    if island == FINISHED:
        return "  this is the finished one, so type  first  here to build your own, or  stop  to end it"
    at = rel(find_islands()[island])
    if at.startswith("first/") and github.my_first() == island:
        return "  type  list  here to see your tasks,  show me  to play the finished one, or  stop  to end it"
    if at.startswith("islands/") and github.is_own(island) and (github.mine() == island or not github.untouched(island)):
        return "  when it's good, type  hand in  here, or  stop  to end it"
    own = "first" if github.my_first() else github.mine()
    if at.startswith("examples/") and own:
        return "  open %s/island.py and change something in it, and type  %s  here to go back to your own island" % (at, own)
    return "  type  stop  here to end it"


class Show:
    """Keeps track of which island the game is showing, where its map is, which school year it is and what's wrong."""
    painted = True

    def __init__(self, island, at=None, year=None):
        self.lock = threading.Lock()
        self.turn = 0
        self.switch(island, at, year)

    def switch(self, island, at=None, year=None):
        self.island, self.at, self.year = island, at, year
        self.folder = find_islands()[island]
        # goes up by one when another island is asked for, so the page knows it isn't just a save
        self.turn += 1
        self.moving = False
        self.came = mapvis.NOTHING
        self.checked = []
        self.runtime = []
        self.printed = set()
        self.seen = None
        self.said_map = self.said_gray = self.said_years = None
        self.theirs, self.row, self.map, self.map_from = [], None, ROOM, None
        # only somebody's own first island gets counted, and nobody knows anything about it until play.py has played it
        self.first = rel(self.folder).startswith("first/") and github.my_first() == island
        self.works, self.told, self.starts = "", None, None

    def plan(self):
        """Find the map, write the island's line for the game's list, and look for anything that is already wrong."""
        there, self.map_from = in_the_game(), None
        self.theirs, self.painted = there or [], True
        if not os.path.isdir(self.folder):
            self.row = None
            self.checked = [{"say": "There's no folder called %s anymore. If you gave it a new name, press ctrl+c in the terminal and start play.py again with that name."
                                    % rel(self.folder), "code": "", "link": rel(self.folder)}]
            return
        isle = manifest.read(self.folder)
        if self.island not in manifest.OWN:
            self.came = mapvis.of(isle, {manifest.wants(i["folder"], i["island"]).map for i in self.theirs if i["folder"] != self.island}, PORT)
        if self.came.folder:
            isle = manifest.read(self.came.folder, isle.at)
            # a box from the Scene stays one until somebody has painted it
            isle.boxes = self.came.gray
        self.checked = check(self.folder, isle)
        # nobody has to paint the lighthouse, it's the same pictures for everybody
        gray = "" if self.island == FINISHED or rel(self.folder).startswith(("first/", "template/")) else errors.still_gray(self.folder, isle)
        if gray != (self.said_gray or ""):
            say("  " + (gray or "Everything in your game is painted now."))
        self.said_gray = gray
        years = errors.too_many_years(self.folder, isle) if rel(self.folder).startswith("islands/") and github.is_own(self.island) else ""
        if years != (self.said_years or "") and years:
            say("  " + years)
        self.said_years = years
        if there == []:
            self.checked.append({"say": "The game at %s is older than this folder, so it can't play your island." % GAME,
                                 "code": "", "link": GAME})
        if self.island in manifest.OWN:
            # the school's own two are a part of the game, so they're on no list
            self.row, self.map = None, (isle.raw or {}).get("map", ROOM)
            return
        others = {i["folder"]: i for i in self.theirs if i["folder"] != self.island}
        shape, borrowed = self.find_map(isle, others)
        self.row = manifest.row(isle, shape, **borrowed)
        self.map = manifest.wants(self.island, self.row["island"]).map
        everybody = [SimpleNamespace(folder=f, at="islands/" + f, said=i["island"]) for f, i in others.items()]
        self.checked += errors.in_the_json(self.folder, manifest.between(
            everybody + [SimpleNamespace(folder=self.island, at=isle.at, said=self.row["island"])]))
        names.offer(os.path.join(self.came.folder or self.folder, "map", "map.json") if not self.map_from else
                    os.path.join(REPO, "islands", self.map_from.split("/")[2], "map", "map.json"))

    def find_map(self, isle, others):
        """Where its painting is: with the island, out of its folder or out of MAPVIS, or with one that's in the game already."""
        nothing = {"w": 512, "h": 512}
        wanted = manifest.for_the_game(isle).get("map")
        self.painted = bool(isle.map or wanted)
        if self.came.slug and isle.map:
            self.note(mapvis.where(self.came, self.folder))
        if isle.map:
            return isle.shape or nothing, {}
        maps = {manifest.wants(f, i["island"]).map: i for f, i in others.items()}
        if wanted and wanted not in maps:
            # nearly every map ends like another one, so only a real typo is close enough
            near = errors.closest(wanted, maps, 0.75)
            if near:
                self.checked.append(errors.no_map(self.folder, wanted, near))
            else:
                self.note(mapvis.no_map(self.came, self.island))
        elif not wanted:
            self.note("  the island isn't painted yet, so %s runs in the CS Club room for now, and only the spots that room has work"
                      % self.island)
        # the map keeps its own name, so an island that borrows it goes without one
        isle.said = {k: v for k, v in isle.said.items() if k != "map"}
        lender = maps.get(wanted) or maps.get(ROOM)
        if not lender:
            return nothing, {}
        self.map_from = "/grapes/%s/map/" % lender["folder"]
        extras = {k: v for k, v in lender["island"].get("extras", {}).items() if k in manifest.OF_THE_MAP}
        return lender["map"], {"extras": extras, "alive": lender.get("alive")}

    def note(self, text):
        if text != self.said_map:
            say(text)
            self.said_map = text

    def islands(self):
        """The list the game asks for when it starts: the website's, with this island in it."""
        self.state()
        rows = [self.row if self.row and i["folder"] == self.island else i for i in self.theirs]
        return rows if not self.row or self.row in rows else rows + [self.row]

    def state(self, fresh=False):
        with self.lock:
            now = stamp(self.folder), max([os.path.getmtime(f) for f in (os.path.join(REPO, name) for name in KIT) if os.path.isfile(f)] or [0])
            if self.moving and not all(os.path.isfile(os.path.join(self.folder, f)) for f in ("island.json", "island.py")):
                # every island has a branch of its own, so Git takes this folder away right before the game goes to the new one
                pass
            elif now != self.seen:
                self.seen = now
                self.printed = set()
                before = self.checked + self.runtime
                self.runtime = []
                self.plan()
                self.tell(self.checked)
                if before and not self.checked:
                    say("\n  saved, so try it again in the game")
                self.count()
            elif fresh:
                self.runtime = []
            return {"island": self.island, "turn": self.turn, "stamp": self.stamp(),
                    "errors": self.checked + self.runtime, "works": self.works}

    def count(self):
        """Finds out what works in a first island. That takes a few seconds, so the game doesn't wait for it."""
        if self.first and os.path.isdir(self.folder):
            threading.Thread(target=self.look, args=(self.stamp(), self.island, self.folder), daemon=True).start()

    def look(self, stamp, island, folder):
        now = steps.check(folder)
        if github.my_first() == island:
            now["works"] = steps.since(now["works"], github.kept_first().get("works"))
            github.keep_first(works=now["works"])
            mapvis.lighthouse()
        with self.lock:
            # somebody saved again in the meantime, and then there's a newer look on the way
            if stamp != self.stamp():
                return
            self.starts = now["starts"] or self.starts
            if now["say"] and now["say"]["link"]:
                self.tell([now["say"]])
            was, self.told, self.works = self.told, now, steps.in_short(now["works"])
            github.say(steps.news(was, now, rel(folder)))

    def back(self, reloaded=False):
        """Somebody comes back to the page with the game or loads it again, and the map in MAPVIS may be a newer one now."""
        if mapvis.newer(self.came, reloaded):
            with self.lock:
                self.seen = None

    def stamp(self):
        return ":".join(map(str, (self.island, self.turn) + (self.seen or ()) + (self.came.version,)))

    def url(self, year=None):
        self.state()
        q = [("scene", "pmap"), ("map", self.map), ("deep", "1")]
        at = self.at
        if self.first and not at and self.told and all(self.told["works"][:steps.IN_THE_GAME]):
            # everything new is in the game now, so they start next to whoever opens it
            at = self.starts
        if at:
            q.append(("at", at))
        q.append(("grape", "/grapes/%s/" % self.island))
        if year or self.year:
            q.append(("year", year or self.year))
        return "/?" + urllib.parse.urlencode(q, safe="/")

    def heard(self, news, stamp=None):
        """What the island printed and what went wrong in it, in the order it happened."""
        with self.lock:
            # a page that hasn't reloaded yet is still playing the code from before the save
            if stamp and stamp != self.stamp():
                return self.checked + self.runtime
            for it in news:
                if "print" in it:
                    say(it["print"])
                    continue
                if "crash" in it:
                    # python already couldn't read the file, so don't also say the game couldn't
                    if self.checked and it["when"] == "load" and (
                            not it.get("traceback") or it["crash"].startswith("SyntaxError")):
                        continue
                    found = [errors.crash(self.folder, it["when"], it["crash"], it.get("traceback") or "", it.get("has") or ())]
                elif not self.painted:
                    continue
                elif "astray" in it:
                    lost = it["astray"]
                    found = [errors.nowhere(self.folder, lost["who"], lost["spot"], lost["has"]) if "spot" in lost
                             else errors.no_line(self.folder, lost["who"], lost["line"], lost["has"]) if "who" in lost else errors.nobody(self.folder, lost["nobody"], lost["line"])]
                else:
                    found = [errors.no_spot(self.folder, spot, it["has"]) for spot in it["lost"]]
                found = [e for e in found if e not in self.checked + self.runtime]
                self.runtime += found
                self.tell(found)
            return self.checked + self.runtime

    def drawn(self, name, picture):
        """Puts a picture somebody drew in the art folder of their island. The game sees it like any other file that was saved."""
        name = github.slug(name)
        if not name or not picture.startswith(b"\x89PNG"):
            return {"say": "That didn't get here in one piece, so press Save again."}
        if rel(self.folder).startswith(("games/", "examples/", "template/")):
            return {"say": "The island in the game right now isn't yours. Type the name of your own in the terminal, and then press Save again."}
        os.makedirs(os.path.join(self.folder, "art"), exist_ok=True)
        with open(os.path.join(self.folder, "art", name + ".png"), "wb") as f:
            f.write(picture)
        return {"at": rel(self.folder, "art/%s.png" % name)}

    def tell(self, found):
        for e in found:
            key = (e["link"], e["say"])
            if key in self.printed:
                continue
            self.printed.add(key)
            say("")
            say(e["link"])
            say("  " + e["say"])
            if e["code"]:
                say("      " + e["code"])


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    show = None
    # get the newest  brought a newer play.py
    again = False
    # the new that waits until MAPVIS knows this computer, as the words somebody typed
    waits = None

    def answer(self, status, body, ctype, extra=None):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        headers = {"Cache-Control": "no-store"}
        headers.update(extra or {})
        for key, value in headers.items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def answer_json(self, value):
        self.answer(200, json.dumps(value).encode("utf-8"), "application/json")

    def do_GET(self):
        path, _, query = self.path.partition("?")
        asked = urllib.parse.parse_qs(query)

        if path == "/_play/mapvis":
            # MAPVIS sends somebody back here with a key, and after that the game opens
            waits, Handler.waits = Handler.waits, None
            if mapvis.came_back(asked):
                self.show.seen = None
                if waits:
                    threading.Thread(target=go_on, args=(self.show, waits), daemon=True).start()
            path, asked = "/", {}
        # the bare address goes to the game on whichever island is being played
        if path == "/" and "scene" not in asked:
            self.send_response(302)
            game = self.show.url(school_year(asked))
            self.send_header("Location", mapvis.first_time(self.show.came, PORT) or game)
            self.send_header("Content-Length", "0")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return None
        if path == "/_play/state":
            if "fresh" in asked:
                # the page just opened, and whoever reloads it may have changed the map in MAPVIS. It doesn't wait for the answer
                threading.Thread(target=self.show.back, args=(True,), daemon=True).start()
            return self.answer_json(self.show.state(fresh="fresh" in asked))
        if path == "/_play/switch":
            island = (asked.get("island") or [""])[0]
            if island in find_islands():
                with self.show.lock:
                    self.show.switch(island, (asked.get("at") or [None])[0], school_year(asked))
                say(playing(island, self.show.year))
            return self.answer_json({"island": self.show.island})
        if path == "/_play/show-me":
            show_me()
            return self.answer_json({"at": NEXT_TO_IT})
        if path == "/_play/hook.js":
            theirs = "window.__blhsKit = %s;\n" % json.dumps({"island": self.show and self.show.island, "files": kit()})
            with open(os.path.join(REPO, "tools", "play_hook.js"), "rb") as f:
                return self.answer(200, theirs.encode("utf-8") + f.read(), "text/javascript; charset=utf-8")
        if path == "/_play/draw":
            with open(os.path.join(REPO, "tools", "draw.html"), "rb") as f:
                return self.answer(200, f.read(), "text/html; charset=utf-8")
        if path == "/_play/draw.png":
            drawn = os.path.join(self.show.folder, "art", github.slug((asked.get("name") or [""])[0]) + ".png")
            if not os.path.isfile(drawn):
                return self.answer(404, b"", "text/plain")
            with open(drawn, "rb") as f:
                return self.answer(200, f.read(), "image/png")
        if path == "/grapes/islands.json":
            return self.answer_json({"islands": self.show.islands()})
        if path.startswith("/grapes/"):
            return self.island_file(path)
        # nothing you do while playing gets written to the game's real records. a name with _ in
        # front is a piece of the game's own code, which a dev server hands out one file at a time
        if path.startswith("/api/") and not path.startswith("/api/_"):
            return self.answer(204, b"", "text/plain")
        return self.from_the_game()

    do_HEAD = do_GET

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else b""
        if self.path.startswith("/_play/log"):
            try:
                said = json.loads(body.decode("utf-8"))
            except ValueError:
                said = {}
            return self.answer_json({"errors": self.show.heard(said.get("news") or [], said.get("stamp"))})
        path, _, query = self.path.partition("?")
        if path == "/_play/back":
            self.show.back()
        # only the page that  draw  opens can save a picture, and no other website
        if path == "/_play/draw" and self.headers.get("Origin") in ("http://localhost:%d" % PORT, "http://127.0.0.1:%d" % PORT):
            return self.answer_json(self.show.drawn((urllib.parse.parse_qs(query).get("name") or [""])[0], body))
        return self.answer(204, b"", "text/plain")

    def island_file(self, path):
        """The file in this folder for /grapes/<island>/<file>, or the website's when the island isn't from here."""
        show, (name, *file) = self.show, [p for p in path.split("/") if p][1:] or [""]
        file = "/".join(file) or "island.json"
        kind = KINDS.get(os.path.splitext(file)[1])
        # the website has its own copy of everybody else's islands
        there = name in manifest.OWN or name in [i["folder"] for i in show.theirs]
        folder = show.came.folder or show.folder if name == show.island else None if there else find_islands().get(name)
        if not folder or not os.path.isdir(folder) or not kind or "\\" in file or ".." in file:
            return self.from_the_game()
        if file == "island.json":
            return self.answer(200, json.dumps(manifest.for_the_game(manifest.read(folder))).encode("utf-8"), kind)
        full = os.path.join(folder, *file.split("/"))
        if os.path.isfile(full):
            with open(full, "rb") as f:
                return self.answer(200, f.read(), kind)
        if name != show.island or not file.startswith("map/") or not show.map_from:
            return self.from_the_game()
        return self.from_the_game(show.map_from + file[4:])

    def from_the_game(self, path=None):
        """Get anything else from the website and pass it straight through."""
        ask = urllib.request.Request(GAME + (path or self.path), method=self.command, headers={
            "Accept-Encoding": "gzip", "User-Agent": "blhs-play"})
        if self.headers.get("Range"):
            ask.add_header("Range", self.headers["Range"])
        try:
            with urllib.request.urlopen(ask, timeout=30) as got:
                status, headers, body = got.status, got.headers, got.read()
        except urllib.error.HTTPError as e:
            status, headers, body = e.code, e.headers, e.read()
        except Exception as e:
            page = ("<h1>Can't reach the game</h1><p>play.py gets the game from %s and it didn't "
                    "answer, so check that you're online and reload the page.</p><p><small>%s</small></p>" % (GAME, e))
            return self.answer(502, page.encode("utf-8"), "text/html; charset=utf-8")

        ctype = headers.get("Content-Type", "application/octet-stream")
        extra = {k: headers[k] for k in PASS_ALONG if headers.get(k)}
        if "text/html" in ctype:
            # the only change to the game is one extra script tag in its page
            if headers.get("Content-Encoding") == "gzip":
                body = gzip.decompress(body)
            text = body.decode("utf-8", "replace")
            text = text.replace("<head>", "<head>" + HOOK, 1) if "<head>" in text else HOOK + text
            body, extra = text.encode("utf-8"), {"Cache-Control": "no-store"}
        return self.answer(status, body, ctype, extra)

    def log_message(self, fmt, *args):
        pass


class Finished(Handler):
    """The finished lighthouse in a second tab, next to the one somebody builds."""
    show = None


class Server(ThreadingHTTPServer):
    # left off because with it on, windows lets a second copy share the port and both break
    allow_reuse_address = False
    daemon_threads = True
    open = []

    def __init__(self, *args):
        super().__init__(*args)
        Server.open.append(self)

    def handle_error(self, request, client_address):
        # when the game reloads, the browser hangs up on whatever it was still loading, and
        # that isn't something to print a traceback about
        if isinstance(sys.exc_info()[1], ConnectionError):
            return
        super().handle_error(request, client_address)


# what somebody types around the name of an island
AROUND = ("hand", "in", "hand-in", "handin", "it", "my", "island", "new", "anyway", "first", "check")


def wants(words):
    """What somebody means who types more than the name of an island: "hand in", "newest", "new", "first", "show me", "list", "draw", "check" or None."""
    words = [w.lower().strip("-") for w in words]
    if re.search(r"\bhand[ -]?(it |my island |my first island )?in\b", " ".join(words)):
        return "hand in"
    if words[:1] in (["first"], ["list"], ["draw"], ["check"]):
        return words[0]
    if words[:1] == ["show"]:
        return "show me"
    return "newest" if {"newest", "latest", "update"} & set(words) else "new" if "new" in words else None


def do(what, words, now=None):
    """Hands in, gets the newest or makes a new island. What comes back is the island to play next, or None for the same one."""
    name = github.slug(" ".join(w for w in words if w.lower().strip("-") not in AROUND))
    if what == "newest":
        github.newest()
    elif what == "show me":
        show_me()
    elif what == "list":
        show_list(now, next((int(w) for w in words if w.isdigit()), None))
    elif what == "draw":
        draw(github.slug(re.sub(r"\.png$", "", " ".join(words[1:]), flags=re.I)))
    elif what == "first":
        # somebody who has one already just wants to play it
        own = github.my_first()
        if own and name in ("", own):
            return own
        name = github.new_island(name, first=True)
        if Handler.show:
            show_me()
        return name
    elif what == "new":
        return github.new_island(name)
    elif what == "check":
        github.look_over(name or github.meant(now))
    else:
        github.hand_in(name or github.meant(now), "anyway" in words)
        # the starter got a name on the way
        return github.mine() if now == "starter" else None


def show_me():
    """Opens the finished lighthouse in a tab of its own, and the game with somebody's own island stays open."""
    if not Finished.show:
        try:
            server = Server(("127.0.0.1", NEXT_TO_IT), Finished)
        except OSError:
            # a play.py that's still running has it open already, or something else is using that port
            return github.say("  the finished lighthouse is at http://localhost:%d/" % NEXT_TO_IT)
        Finished.show = Show(FINISHED)
        threading.Thread(target=server.serve_forever, daemon=True).start()
    page = "http://localhost:%d/" % NEXT_TO_IT
    github.say("  the finished one %s\n  %s" % ("opens in a new tab" if github.opens else "is here", page))
    if github.opens:
        webbrowser.open(page)


def draw(name):
    """Opens the page where somebody draws a picture for the island that's in the game right now."""
    page = "http://localhost:%d/_play/draw?name=%s" % (PORT, name)
    try:
        urllib.request.urlopen(page, timeout=3).close()
    except OSError:
        return github.say("  Start your island first, and then type  draw  and a name in the same terminal.")
    if not name:
        return github.say("  Every picture needs a name, so type it too, like  draw boat .")
    github.say("  you can draw %s.png on the page that opens now, and it's on your island when you press Save\n  %s" % (name, page))
    if github.opens:
        webbrowser.open(page)


def show_list(now=None, one=None):
    """All the tasks in the terminal with what's missing, or the page of one of them."""
    if one:
        return github.say("\n" + steps.told(max(1, min(one, len(steps.THINGS))) - 1))
    islands = find_islands()
    name = now if now and rel(islands.get(now, "")).startswith("first/") else github.my_first()
    if not name:
        return say("  You don't have a lighthouse on this computer yet. Type  %s  to start it." % github.typed("first"))
    got = steps.check(islands[name])
    if name == github.my_first():
        got["works"] = steps.since(got["works"], github.kept_first().get("works"))
    github.say(steps.listed(got, rel(islands[name])))


def island_of(file):
    """The island a file is in, or None when it isn't in one."""
    file = os.path.normcase(os.path.abspath(file))
    return next((n for n, f in find_islands().items() if file.startswith(os.path.normcase(f) + os.sep)), None)


# one thing after the other, because new can go on by itself while somebody types
_doing = threading.Lock()


def typed(show, reviews=False):
    """Listens to what somebody types in the terminal while the game is running."""
    if reviews:
        review.start(show, PORT)
    while True:
        try:
            words = input().split()
        except (EOFError, OSError, RuntimeError, KeyboardInterrupt):
            return
        if not words:
            continue
        what, name = wants(words), words[0].lower()
        if "--file" in words:
            # the triangle in VS Code types its whole command in here when the game is running in that terminal already
            what, name = None, island_of(" ".join(words[words.index("--file") + 1:]).strip("\"' ")) or show.island
        if name in github.STOP:
            stop()
        if name in ("review", "connect"):
            Handler.waits = None
            (review.start if name == "review" else mapvis.connect)(show, PORT)
            continue
        if not follow(show, what, words, name):
            github.say("  play.py is a newer one too, so it starts again by itself.")
            Handler.again = True
            return Server.open[0].shutdown()


def follow(show, what, words, name=None):
    """Does what somebody typed, and the game goes along when another island comes out of it. False when there's a newer play.py now."""
    with _doing:
        show.moving, was = bool(what), made_of() if what == "newest" else None
        try:
            name = do(what, words, show.island) if what else name
        except mapvis.WhoIsIt:
            show.moving = False
            first_connect(show, words)
            return True
        except SystemExit as e:
            show.moving = False
            github.say(str(e))
            return True
        if name and name not in find_islands():
            github.say("  You can type  show me ,  list ,  check ,  hand in ,  get the newest ,  new ,  draw boat  or the name of an island here.")
        elif name and name != show.island:
            with show.lock:
                show.switch(name)
            github.remember(name)
            say(playing(name))
            say(next_up(name))
        show.moving = False
        return not was or was == made_of()


def first_connect(show, words):
    """MAPVIS has to know this computer before anybody gets an island, and what somebody typed goes on by itself after that."""
    mapvis.connect(show, PORT)
    Handler.waits = words
    say("  Press Show them on that page, and then your island comes by itself.")


def go_on(show, words):
    """The new that somebody typed before MAPVIS knew this computer. The terminal listens to them again already, so nobody can answer a question in here."""
    github.nobody.asks = True
    say("  getting your island")
    follow(show, "new", words)


def start_again(island, year=None):
    """The new play.py runs in the same terminal, and this one only waits for it to end."""
    for server in Server.open:
        # the new one needs both ports
        server.server_close()
    env = {k: v for k, v in os.environ.items() if k != "BLHS_PLAY_F5"}
    try:
        ended = subprocess.call([sys.executable, os.path.join(REPO, "play.py"), island, "--no-open"] + (["--year", year] if year else []), env=env)
    except KeyboardInterrupt:
        ended = 0
    os._exit(ended)


def stop():
    say("\n  stopped")
    # the thread that waits for somebody to type would keep python from ending on its own
    os._exit(0)


def asked(path):
    """What a play.py that's running already says, or None when there isn't one."""
    try:
        with urllib.request.urlopen("http://localhost:%d%s" % (PORT, path), timeout=3) as got:
            return json.loads(got.read().decode("utf-8"))
    except Exception:
        return None


def up_to_date():
    """Gets what's new since the last time, without a word when there's nothing. True when play.py changed too."""
    before = made_of()
    if github.newest_is() in ("", github.made_from()):
        return False
    github.newest_download()
    return made_of() != before


def open_code(island):
    """Opens VS Code with the island in it. start.cmd does that, because nobody has it open yet when they start there."""
    at = rel(find_islands()[island])
    # the first task is next to the code of somebody who starts
    page = steps.TASKS + "/1.md" if at.startswith("first/") and not any(github.kept_first().get("works") or ()) else "README.md"
    if github.opens and not editor.show(page, at + "/island.py"):
        say("  There's no VS Code on this computer. Open %s/island.py in another editor, it's in %s" % (at, REPO))


def already_running(island, at, year):
    """If play.py is already running, ask it to show this island instead of starting again."""
    said = asked("/_play/switch?" + urllib.parse.urlencode([(k, v) for k, v in (("island", island), ("at", at), ("year", year)) if v]))
    if said is None:
        return False
    if said.get("island") != island:
        raise SystemExit("a play.py from a different folder is already using port %d, so stop that one first" % PORT)
    say("  the game is already open, so it switched to %s" % island)
    if rel(find_islands()[island]).startswith("examples/") and github.my_first():
        say("  type  first  in the terminal it runs in to go back to your own island")
    return True


def main(argv):
    argv = list(argv)

    def value_of(flag):
        if flag not in argv:
            return None
        at = argv.index(flag)
        value = argv[at + 1] if at + 1 < len(argv) else None
        del argv[at:at + 2]
        return value

    at = value_of("--at")
    file = value_of("--file")
    alone, code = "--button" in argv, "--code" in argv
    asked_year = "--year" in argv
    year = value_of("--year")
    if asked_year and year not in YEARS:
        raise SystemExit("there are four school years, so --year needs a 1, 2, 3 or 4 after it")
    github.opens = "--no-open" not in argv and github.somebody_there()
    words, islands = [a for a in argv if a not in ("--no-open", "--only", "--button", "--code")], find_islands()
    if code and not github.with_git() and up_to_date():
        # play.py is another one now, so that one starts
        return sys.exit(subprocess.call([sys.executable, os.path.join(REPO, "play.py")] + sys.argv[1:]))
    for folder in [os.path.join(REPO, "python")] + list(islands.values()):
        button.put(folder)
    reviews = words[:1] == ["review"]
    if reviews:
        if review.is_open(PORT):
            raise SystemExit("  The game is running already, so type  review  in the terminal it runs in.")
        words = [github.mine() or "starter"]
    connects = words[:1] == ["connect"]
    if connects:
        if review.is_open(PORT):
            raise SystemExit("  The game is running already, so type  connect  in the terminal it runs in.")
        words = [github.mine() or "starter"]
    if words[:1] in (["help"], ["--help"], ["-h"]):
        return say(__doc__)
    what, before = wants(words) if words and " ".join(words) not in islands else None, github.my_first()
    if what == "show me":
        if asked("/_play/show-me"):
            return say("  the finished lighthouse is at http://localhost:%d/" % NEXT_TO_IT)
        # nothing is open yet, so it's the only one
        what, words = None, [FINISHED]
    try:
        wanted = do(what, words) if what else words[0] if words else None
    except mapvis.WhoIsIt:
        if "--only" in argv:
            raise
        if review.is_open(PORT):
            raise SystemExit("  MAPVIS has to know who you are first. Type  connect  in the terminal the game runs in, press the button on the page that opens, and then type  new  there.")
        # the page in MAPVIS sends them back to the game, so that one starts with whatever is there
        connects, wanted = True, github.mine() or "starter"
    if what and what not in ("new", "first") or "--only" in argv:
        return
    islands = find_islands()
    if file:
        # F5 in VS Code passes the file that's open, so play the island that file is in
        wanted = island_of(file) or wanted
    if wanted and wanted not in islands:
        raise SystemExit("there's no island called %r here, the ones that exist are %s"
                         % (wanted, ", ".join(sorted(islands))))
    # somebody who has nothing of their own yet starts with the lighthouse in its own folder, and with the starter here
    island = wanted or github.mine() or (github.new_island(first=True) if github.NEXT else "starter")
    islands = find_islands()
    github.remember(island)
    if code:
        open_code(island)

    if review.is_open(PORT) and already_running(island, at, year):
        return
    try:
        server = Server(("127.0.0.1", PORT), Handler)
    except OSError as e:
        raise SystemExit("port %d is busy and it isn't play.py using it (%s)" % (PORT, e))
    Handler.show = Show(island, at, year)

    url = "http://localhost:%d/" % PORT
    if os.environ.get("BLHS_PLAY_F5"):
        # F5 in VS Code types a long command into the terminal first, so start below it on a clean screen
        os.system("cls" if os.name == "nt" else "clear")
    say(playing(island, year))
    say("  game      %s" % url)
    say("  the game reloads when you save, and errors show up here")
    if not reviews:
        say(next_up(island))
    if alone:
        say("  VS Code can help you more when it has the whole folder open. Press File, Open Folder, and pick %s" % REPO)
    if github.news():
        say("  " + github.news())
    Handler.show.state()
    threading.Thread(target=typed, args=(Handler.show, reviews), daemon=True).start()
    threading.Thread(target=review.tell_mine, daemon=True).start()

    if connects and what == "new":
        first_connect(Handler.show, words)
    elif connects:
        mapvis.connect(Handler.show, PORT)
    elif github.opens:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    if github.my_first() == island != before:
        # it's brand new, so the finished one opens too and is the one they see
        show_me()

    server.serve_forever()
    if Handler.again:
        start_again(Handler.show.island, Handler.show.year)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except KeyboardInterrupt:
        stop()
    except SystemExit as e:
        if isinstance(e.code, str):
            github.say(e.code)
            sys.exit(1)
        raise
