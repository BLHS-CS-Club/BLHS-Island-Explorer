"""The map of an island, straight from MAPVIS, where somebody draws it, and which islands somebody may build.

    connect     lets MAPVIS show your maps on this computer. You only do that once

play.py asks for the map when it starts, when you save a file and when you come back to the page with the game. It never asks
on a timer, because a program that did that took the old MAPVIS down for a month.

The key for MAPVIS and the last map it sent are in a folder of your own on this computer and not in this one, so the key can't
end up on GitHub, and the island still has its map when there's no internet.
"""
import ast
import concurrent.futures
import hashlib
import json
import os
import re
import secrets
import shutil
import struct
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from types import SimpleNamespace

from tools import errors, github, manifest

# where MAPVIS is (set BLHS_MAPVIS_URL for a different copy)
AT = os.environ.get("BLHS_MAPVIS_URL", "https://mapvis-csc.vercel.app").rstrip("/")
# the key and the last maps
KEPT = os.path.join(os.path.expanduser("~"), ".blhs-islands")
KEY = re.compile(r"[\w-]{43}")
# what comes out of MAPVIS. The code and island.json only ever come out of the island's own folder
PAINTED = re.compile(r"(map|pictures|art)/|paint\.txt$")

# nobody waits longer than this for MAPVIS after they save a file
SECONDS = 5
# when it didn't answer, the next few saves don't wait for it again
QUIET = 60

_lock = threading.RLock()
# the letters MAPVIS has to send back with a key, so nobody else can give play.py one
_state = secrets.token_urlsafe(16)
_was = SimpleNamespace(silent=0.0, sent=False, asked=None, lit=None, boxes={}, words="")


# ---- what this computer keeps --------------------------------------------------------------

def _file(*names):
    return os.path.join(KEPT, *names)


def stored(path):
    """What's in one of the files in there, or nothing when there is none."""
    try:
        with open(path, encoding="utf-8") as f:
            said = json.load(f)
    except (OSError, ValueError):
        return {}
    return said if isinstance(said, dict) else {}


def store(path, what):
    """Writes it next to the old one first, so a computer that goes off in the middle doesn't leave half a file."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    new = "%s.%s" % (path, secrets.token_hex(4))
    # only the person this computer belongs to can read it
    with os.fdopen(os.open(new, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_BINARY", 0), 0o600), "wb") as f:
        f.write(what)
    os.replace(new, path)


def key():
    """The key for MAPVIS, or None when this computer has none yet."""
    has = stored(_file("keys.json")).get(AT)
    return has if isinstance(has, str) and KEY.fullmatch(has) else None


def keep_key(new):
    """Keeps a key for this MAPVIS, and None forgets the one there was."""
    keys = {k: v for k, v in stored(_file("keys.json")).items() if k != AT}
    store(_file("keys.json"), json.dumps(dict(keys, **({AT: new} if new else {}))).encode("utf-8"))


def _map_file(slug):
    return _file("maps", re.sub(r"\W+", "-", AT.split("://")[-1]), slug + ".json")


# ---- asking MAPVIS -----------------------------------------------------------------------------

def talk(page, with_key=None, tell=None):
    """Asks MAPVIS for something, or tells it something, as (status, answer). The status is 0 when it doesn't answer."""
    page = urllib.request.Request(AT + page, None if tell is None else json.dumps(tell).encode("utf-8"), {"User-Agent": "blhs-play", "Content-Type": "application/json"})
    if with_key:
        # this one doesn't go along when a website sends the question somewhere else
        page.add_unredirected_header("Authorization", "Bearer " + with_key)
    try:
        with urllib.request.urlopen(page, timeout=SECONDS) as got:
            said, status = got.read(), 200
    except urllib.error.HTTPError as e:
        said, status = e.read(), e.code
    except Exception:
        return 0, {}
    try:
        said = json.loads(said.decode("utf-8"))
    except ValueError:
        said = {}
    return status, said if isinstance(said, dict) else {}


def ask(slug, with_key=None):
    """What MAPVIS says about a map, as (status, answer). The status is 0 when it doesn't answer."""
    status, said = talk("/api/v1/maps/%s%s" % (urllib.parse.quote(slug), "?now=1" if with_key else ""), with_key)
    return (status, said) if status != 200 or isinstance(said.get("map"), dict) else (0, {})


def mine():
    """The islands somebody builds in MAPVIS, as (what happened, their nickname and their islands). "here" has an answer. The others are "no key" when MAPVIS
    doesn't know this computer, "silent" when it doesn't answer, and "old" for the first MAPVIS, because that one has no accounts."""
    has = key()
    status, said = talk("/api/v1/mine", has)
    if status == 200 and isinstance(said.get("islands"), list):
        return "here", said
    if status == 401:
        if has:
            keep_key(None)
        return "no key", {}
    return "silent" if status == 0 or status >= 500 else "old", {}


def lighthouse():
    """Tells MAPVIS how many of the eight tasks are done, because whoever says yes to somebody's idea sees that next to it. Nobody waits for this."""
    works, has = github.kept_first().get("works") or [], key()
    now = sum(map(bool, works)), len(works)
    if not has or not now[0] or now == _was.lit:
        return

    def tell():
        if talk("/api/v1/lighthouse", has, {"done": now[0], "of": now[1]})[0] == 200:
            _was.lit = now
    threading.Thread(target=tell, daemon=True).start()


def newest(slug):
    """The newest map with that name this computer may see, as (its answer or None, what happened)."""
    has = key()
    status, said = ask(slug, has)
    if has and status == 401:
        keep_key(None)
        has, (status, said) = None, ask(slug)
    how, not_ready = "now" if has else "published", said.get("error") == "not ready"
    if has and status == 404 and not not_ready:
        # it can still be in the game, and that one is for everybody
        status, said = ask(slug)
        how = "published"
    # a map nobody can walk on yet has its boxes already
    _was.boxes, _was.words = boxes_in(said), words_in(said)
    if status == 200 and all_here(said):
        store(_map_file(slug), json.dumps(said).encode("utf-8"))
        tidy()
        # only the new MAPVIS has a folder in its answer, and the old one has no keys
        return said, how if has or "folder" not in said else "no key"
    if status == 404:
        # the old MAPVIS has no keys, and it doesn't say anything with its 404 either
        return None, "not ready" if not_ready else "missing" if has or "say" not in said else "connect"
    _was.silent = time.monotonic()
    return last(slug)


def last(slug):
    """The one from the last time, for when MAPVIS doesn't answer."""
    said = stored(_map_file(slug))
    there = isinstance(said.get("map"), dict) and all(os.path.isfile(_file("files", f["sha256"])) for f in files(said).values())
    return (said, "kept") if there else (None, "silent")


def boxes_in(said):
    """The boxes on the Scene that nobody has painted yet, as {name: (wide, high, color)}."""
    out = {}
    for name, box in ((said or {}).get("boxes") or {}).items():
        if manifest.NAME.fullmatch(name) and re.fullmatch(r"#[0-9a-fA-F]{6}", str(box[2])):
            out[name] = (max(3, min(688, int(box[0]))), max(3, min(384, int(box[1]))), box[2])
    return out


def words_in(said):
    """What somebody wrote about the pictures on the page Paint, or an empty string when MAPVIS didn't send it."""
    folder = (said or {}).get("folder")
    f = files({"folder": folder}).get("paint.txt") if isinstance(folder, dict) else None
    return errors.read(_file("files", f["sha256"])).replace("\r\n", "\n").strip() if f and all_here({"folder": {"paint.txt": f}}) else ""


def drawn(wide, high, color):
    """The picture of a box: one color, with a darker line round it."""
    inside = bytes(int(color[i:i + 2], 16) for i in (1, 3, 5))
    line = bytes(part * 6 // 10 for part in inside)
    edge, row = b"\0" + line * wide, b"\0" + line + inside * (wide - 2) + line
    def part(kind, what):
        return struct.pack(">I", len(what)) + kind + what + struct.pack(">I", zlib.crc32(kind + what))
    return (b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", wide, high, 8, 2, 0, 0, 0))
            + part(b"IDAT", zlib.compress(edge + row * (high - 2) + edge)) + part(b"IEND", b""))


def files(said):
    """The files MAPVIS has for the island, as {name in its folder: what it says about it}. That's pictures and what belongs to them, and never code."""
    everything = {"map/" + n: f for n, f in (said.get("files") or {}).items()}
    everything.update(said.get("folder") or {})
    return {n: f for n, f in everything.items() if PAINTED.match(n) and n != "map/map.json" and github.FITS.fullmatch(n)
            and re.fullmatch(r"[0-9a-f]{64}", str(f.get("sha256")))}


def all_here(said):
    """Gets every file of a map that isn't on this computer yet. False when one of them didn't come."""
    def get(f):
        try:
            with urllib.request.urlopen(urllib.parse.urljoin(AT + "/", f["url"]), timeout=30) as got:
                what = got.read()
        except Exception:
            return False
        if hashlib.sha256(what).hexdigest() != f["sha256"]:
            return False
        try:
            store(_file("files", f["sha256"]), what)
        except OSError:
            # Windows says no when the same picture gets there twice at the same moment
            return os.path.isfile(_file("files", f["sha256"]))
        return True
    new = {f["sha256"]: f for f in files(said).values() if not os.path.isfile(_file("files", f["sha256"]))}
    if not new:
        return True
    with concurrent.futures.ThreadPoolExecutor(8) as several:
        return all(several.map(get, new.values()))


def ahead(slug):
    """Gets the files of a map before somebody needs them. False when MAPVIS doesn't answer, so nobody asks for the next one."""
    status, said = ask(slug, key())
    if status == 200:
        all_here(said)
    return status != 0


def tidy():
    """Throws away the pictures that no map on this computer has any more."""
    needed, at = set(), _file("maps")
    for here, _, names in os.walk(at):
        for name in names:
            needed |= {f["sha256"] for f in files(stored(os.path.join(here, name))).values()}
    for name in os.listdir(_file("files")) if os.path.isdir(_file("files")) else ():
        path = _file("files", name)
        try:
            # a play.py in another window may be getting one right now
            if name not in needed and time.time() - os.path.getmtime(path) > 3600:
                os.remove(path)
        except OSError:
            pass


# ---- the island with its map ---------------------------------------------------------------------

NOTHING = SimpleNamespace(slug=None, said=None, how=None, folder=None, version=None, boxes={}, gray=())

WHY = {
    "missing": "there's no map called %s in MAPVIS, or it's in a group you aren't in",
    "not ready": "%s isn't painted in MAPVIS yet, or nothing says where people can walk",
    "connect": "%s is in MAPVIS, and you haven't said yet that it may show your maps on this computer",
    "silent": "MAPVIS doesn't answer right now",
}
HOW = {
    "now": "  map       %s, the way it is in MAPVIS right now",
    "published": "  map       %s, straight from MAPVIS",
    "no key": "  map       %s, straight from MAPVIS. That's the one in the game, so type  connect  if you have a newer one.",
    "kept": "  map       %s from the last time, because MAPVIS doesn't answer right now",
}


def where(came, folder):
    """The line in the terminal about the map."""
    if not came.said:
        return "  %s, so the game uses the one in the folder" % why(came)
    both = in_both(folder, came.said)
    return HOW[came.how] % came.slug + ("\n  %s %s in your folder and in MAPVIS, and the game shows yours" % (
        errors.listed(both), "is" if len(both) == 1 else "are") if both else "")


def no_map(came, island):
    """The line for an island that has no map to show."""
    return "  %s, so %s runs in the CS Club room for now%s" % (why(came), island, ". Type  connect  to change that" if came.how == "connect" else "")


def why(came):
    """Half a sentence about why there's no map."""
    said = WHY[came.how]
    return said % came.slug if "%s" in said else said


def brought(folder):
    """What came into this folder from MAPVIS when somebody said yes to it, as {file: sha256}, or None when its map never was in MAPVIS."""
    made = stored(os.path.join(folder, "map", "map.json")).get("provenance")
    if not isinstance(made, dict):
        return None
    return made["files"] if isinstance(made.get("files"), dict) else {}


def now(slug):
    """newest(), and it remembers the answer for a moment, because a save and a look at the game right after it are one question."""
    _was.silent, _was.asked = 0.0, None
    got = newest(slug)
    _was.asked = (slug, time.monotonic(), got)
    return got


def of(isle, maps, port):
    """What MAPVIS has for an island. `maps` are the ones in the game already, and nobody has to ask for those."""
    slug = manifest.for_the_game(isle).get("map")
    if not slug or slug in maps or isle.map and brought(isle.dir) is None:
        return NOTHING
    with _lock:
        if _was.silent and time.monotonic() - _was.silent < QUIET:
            said, how = last(slug)
        elif _was.asked and _was.asked[0] == slug and time.monotonic() - _was.asked[1] < 3:
            said, how = _was.asked[2]
        else:
            said, how = now(slug)
        boxes, words = boxes_in(said) or _was.boxes, words_in(said) or _was.words
        came = SimpleNamespace(slug=slug, said=said, how=how, folder=None, version=said and said.get("version"), boxes=boxes,
                               gray=[n for n in boxes if "art/%s.png" % n not in together(isle.dir, said)])
        if said or boxes:
            came.folder = laid_out(isle.dir, said, _file("shown", str(port), isle.folder), boxes, words)
    return came


def newer(came, just_now=False):
    """Somebody comes back to the game, maybe from MAPVIS, so this looks if there's something new for their island. An answer from a moment ago is good enough
    for a page that loads again after a save."""
    if not came or not came.slug:
        return False
    with _lock:
        fine = just_now and _was.asked and _was.asked[0] == came.slug and time.monotonic() - _was.asked[1] < 3
        said, how = _was.asked[2] if fine else now(came.slug)
    return (said and said.get("version")) != came.version or how != came.how or not said and _was.boxes != came.boxes


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def together(folder, said):
    """Every file of the island the way the game shows it, as {name: where it is}. This is what goes into the island's folder with a yes too."""
    out = {n: os.path.join(folder, *n.split("/")) for n in manifest.walk(folder)}
    new, before = files(said or {}), brought(folder) or {}
    for part in ("map/", "pictures/"):
        # half a map from here and half from there wouldn't fit together
        if any(n.startswith(part) for n in new) or part == "map/" and said:
            out = {n: at for n, at in out.items() if not n.startswith(part)}
    for name, f in new.items():
        # a picture somebody put in the folder by hand is the one they want to see
        if name not in out or sha(out[name]) == before.get(name):
            out[name] = _file("files", f["sha256"])
    return out


def in_both(folder, said):
    """The pictures that are in the folder and in MAPVIS and aren't the same."""
    mine = together(folder, said)
    return sorted(n for n, f in files(said).items() if n.startswith("art/") and sha(mine[n]) != f["sha256"])


def map_json(folder, said):
    """The map.json for the folder, and it says which of the other files came with it."""
    mine, m = together(folder, said), dict(said["map"])
    came = {n: f["sha256"] for n, f in files(said).items() if not n.startswith(("map/", "pictures/")) and sha(mine[n]) == f["sha256"]}
    m["provenance"] = dict(m.get("provenance") or {}, files=came)
    return json.dumps(m, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def own_words(folder, text):
    """What's in a paint.txt that isn't from MAPVIS: what somebody wrote in there himself, and the names of the small game that came with new. Those stay for as
    long as the code asks for them."""
    found, out, head = errors.trees(folder), [], []
    asked = {word for tree in found.values() for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) for word in re.findall(r"[a-z0-9_]+", n.value)}
    for line in text.replace("\r\n", "\n").split(manifest.FROM_MAPVIS)[0].split("\n"):
        name, says = (part.strip() for part in line.partition(":")[::2]) if ":" in line else ("", line.strip())
        name = re.sub(r"[\s-]+", "_", name.lower())
        if says.lower().startswith("write here what") or name and says == name.replace("_", " "):
            # nobody said anything about this one. A file python can't read may still ask for it
            if not name or name not in asked and len(found) == len(errors.files(folder)):
                continue
            line = "%s: %s" % (name, name.replace("_", " "))
        # a heading with nothing under it doesn't say anything
        if line.strip("#: \t") in manifest.HEADINGS:
            head = [""] * bool(out) + [line.strip()]
        elif line.strip() or not head:
            out, head = out + head + [line], []
    return "\n".join(out).strip()


def painted(folder, said, boxes, words):
    """The paint.txt of an island with a map in MAPVIS: what's only in the folder, and under it what the page Paint says and a line for every other box and picture
    there is. The name alone is enough for the game, and while nobody has said what they look like, the moves come out of the code."""
    at = os.path.join(folder, "paint.txt")
    own = own_words(folder, errors.read(at) if os.path.isfile(at) else "")
    names = list(boxes) + [n[4:-4] for n in files(said or {}) if re.fullmatch(r"art/%s\.png" % manifest.NAME.pattern, n) and n != "art/stage.png"]
    known = manifest.things_in(words) + manifest.things_in(own)
    more = "\n".join("%s: %s" % (n, n.replace("_", " ")) for n in dict.fromkeys(names) if n not in known)
    # MAPVIS only sends the words of a painted island, so before that the code says who does what
    asked = [] if words else [(who, move) for tree in errors.trees(folder).values() for _, move, looks in errors.played(tree) if manifest.NAME.fullmatch(move)
                              for who in (names if None in looks else sorted(looks))]
    did = manifest.moves_in(own, [])
    moves = ["%s, %s: %s" % (who, move, move.replace("_", " ")) for who, move in dict.fromkeys(asked) if "%s-%s" % (who, move) not in did]
    if more:
        head = re.search(r"^[ \t]*#*[ \t]*THINGS[ \t]*:?[ \t]*$", words, re.M)
        words = "%s\n%s%s" % (words[:head.end()], more, words[head.end():]) if head else "\n\n".join(filter(None, [words, "THINGS\n" + more]))
    if moves:
        words = "\n\n".join(filter(None, [words, "MOVES\n" + "\n".join(moves)]))
    return "\n\n".join(filter(None, [own, manifest.FROM_MAPVIS, words])) + "\n"


def paint(folder):
    """Writes the paint.txt of an island out of MAPVIS, because the check on GitHub can't ask there. What comes back is a sentence when MAPVIS didn't say
    anything about its pictures. An island without a map in MAPVIS keeps the one somebody wrote."""
    isle = manifest.read(folder)
    slug = manifest.for_the_game(isle).get("map")
    if isle.raw is None or not slug or slug in manifest.maps() or isle.map and brought(folder) is None:
        return ""
    with _lock:
        said, how = now(slug)
        boxes, words = boxes_in(said) or _was.boxes, words_in(said) or _was.words
    if not said and how != "not ready":
        return "  %s, so your pictures have the names from the last time%s." % (
            why(SimpleNamespace(slug=slug, how=how)), ". Type  connect  to change that" if how == "connect" else "") if isle.from_mapvis or how != "missing" else ""
    at, text = os.path.join(folder, "paint.txt"), painted(folder, said, boxes, words)
    if not os.path.isfile(at) or errors.read(at) != text:
        github.write(at, text.encode("utf-8"))
    return ""


def laid_out(folder, said, to, boxes, words=""):
    """Puts the island and its map from MAPVIS together in a folder of their own, and the game gets its files from there. What isn't painted yet is the box from
    the Scene, and that one only exists in here."""
    want = together(folder, said)
    for name, box in boxes.items():
        if "art/%s.png" % name not in want:
            want["art/%s.png" % name] = _file("boxes", "%s-%d-%d-%s.png" % ((name,) + box[:2] + (box[2][1:],)))
            if not os.path.isfile(want["art/%s.png" % name]):
                store(want["art/%s.png" % name], drawn(*box))
    # the game knows every name from there, also when the paint.txt in the folder is an older one
    names, text = _file("shown", os.path.basename(os.path.dirname(to)), os.path.basename(to) + ".txt"), painted(folder, said, boxes, words)
    if not os.path.isfile(names) or errors.read(names) != text:
        store(names, text.encode("utf-8"))
    want["paint.txt"] = names
    for name, at in want.items():
        put, now = os.path.join(to, *name.split("/")), os.stat(at)
        if not os.path.isfile(put) or (os.path.getsize(put), os.path.getmtime(put)) != (now.st_size, now.st_mtime):
            os.makedirs(os.path.dirname(put), exist_ok=True)
            shutil.copy2(at, put)
    if said:
        store(os.path.join(to, "map", "map.json"), map_json(folder, said))
    for name in manifest.walk(to):
        if name not in want and not (said and name == "map/map.json"):
            os.remove(os.path.join(to, *name.split("/")))
    return to


# ---- the key ---------------------------------------------------------------------------------------

class WhoIsIt(SystemExit):
    """Somebody wants their island, and MAPVIS doesn't know this computer yet."""


def door(port):
    """The page in MAPVIS that asks if it may show somebody's maps on this computer, and then sends them back here with a key."""
    return "%s/play?%s" % (AT, urllib.parse.urlencode({"back": "http://localhost:%d/_play/mapvis" % port, "state": _state}))


def first_time(came, port):
    """The page to go to before the game opens, or None. It only ever comes up by itself once, because somebody may not want it."""
    if not came or came.how != "connect" or _was.sent or not github.opens:
        return None
    _was.sent = True
    return door(port)


def connect(show, port):
    """Opens that page because somebody typed connect."""
    _was.sent = True
    github.say("  On this page you say if MAPVIS may show your maps on this computer, and then the game comes back.")
    github.show(door(port))


def came_back(asked):
    """Keeps the key MAPVIS sent along. Only somebody play.py sent there comes back with the right letters."""
    def one(name):
        return (asked.get(name) or [""])[0]
    if not secrets.compare_digest(one("state").encode("utf-8"), _state.encode("utf-8")):
        return False
    if not KEY.fullmatch(one("key")):
        github.say("  You go on without MAPVIS for now. Type  connect  when you want your maps from there.")
        return False
    keep_key(one("key"))
    _was.asked = None
    github.say("  MAPVIS knows this computer now, so your maps show up in the game by themselves.")
    lighthouse()
    return True
