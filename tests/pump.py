"""Run your island with no game and no browser open.

An island is a set of generators that yield dicts, so a plain Python test can
drive one: send it an answer, look at what it asks for next.

    from tests import pump

    pump.load("skeleton")
    seen = pump.run("talk:cook", pump.answering())
    print(pump.only(seen, "say")[0]["text"])

This checks your island's logic only. Nothing here performs a word, so a green
test still leaves the game as the only place your island really runs.
"""
import inspect
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISLANDS = os.path.join(REPO, "islands")
TEMPLATE = os.path.join(REPO, "template")
EXAMPLES = os.path.join(REPO, "examples")
GAMES = os.path.join(REPO, "games")
ROOTS = (ISLANDS, TEMPLATE, GAMES, EXAMPLES)
if REPO not in sys.path:
    sys.path.insert(0, REPO)

import grape  # noqa: E402  (after the path fix above, on purpose)
import minigame  # noqa: E402
import vine  # noqa: E402
from tools import manifest, this_year  # noqa: E402

# stops a handler that keeps yielding instead of hanging the test
MAX_STEPS = 10_000


class Refused(Exception):
    """Raise this from your `answer` to make the engine refuse that word.

    The refusal lands at the line that yielded, so a handler that does not catch
    it stops there, exactly as it would in the game.
    """


ROOM = 345                                              # as many pixels of its font fit in one row
WIDE = {4: ".:;|", 5: "!',i", 6: " ()[]`jl", 7: '"-1f{}', 8: "<>It", 11: "&@ABDGJKNOQRTVXY", 12: "HM", 13: "Wmw"}
WIDE = {letter: n for n, letters in WIDE.items() for letter in letters}


def wide(text):
    return sum(WIDE.get(letter, 9 if letter.islower() or letter in "$*+/=?FLZ^_~" else 10) for letter in text)


_call = minigame.Game.call


def _call_that_fits(game, text=None, *more, **others):
    """The line on top, and a word about it when it's so long that it would take two rows and cover the game."""
    at_the_top = not (others.get("over") or len(more) > 2 and more[2])
    if text and at_the_top and type(game).__module__ != "monday" and wide(text) > ROOM:
        raise AssertionError("the line on top takes two rows, so say it shorter: %s" % text)
    return _call(game, text, *more, **others)


minigame.Game.call = _call_that_fits


def locked(path):
    """Whether a picture only opens in the game, which goes for the paintings of the finished islands."""
    with open(path, "rb") as f:
        return f.read(8) == b"BLHS Art"


# what the last load() brought in, so this one can take it back out again
_loaded = ()
# who the game finds in that island's code by itself, like castIn in src/vine/py/runGrape.ts does
_cast = []
# what its island.json says, for the sounds it has words of its own for
_said = {}


def load(island, root=None, day=None):
    """Import one island the way the engine will, and return what manifest() gives it.

    Only that island's folder is on sys.path, so a file from somewhere else
    fails here the same way it fails in the game.

    `root` is the folder the island is in. Leave it out and it gets found in
    islands/, template/, games/ or examples/.
    `day` is another day than today, like "2028-01-31", for the lines with a last day.
    """
    global _loaded, _cast, _said
    folder = next((f for f in (os.path.join(r, island) for r in ([root] if root else ROOTS)) if os.path.isdir(f)), None)
    if not folder:
        raise LookupError("there's no island called %s" % island)
    isle = manifest.read(folder)
    known, _said = manifest.in_python(isle), isle.said

    sys.path[:] = [p for p in sys.path if not p.startswith(ROOTS)]
    sys.path.insert(0, folder)

    # drop the cached modules of both islands, so an edited file is re-imported
    for name in set(_loaded) | {_module_name(n) for n in known["modules"]}:
        sys.modules.pop(name, None)
    _loaded = tuple(_module_name(n) for n in known["modules"])
    _cast = []
    for name in known["modules"]:
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            _cast += re.findall(r"""\b(?:Actor|player)\([^()"']*["']([a-z]+(?:-[a-z]+)*)["']""", f.read())

    grape._forget()
    minigame._forget()
    vine._day = day
    this_year.tell(manifest.wants(island, isle.said).own)
    # describe before the import, so a module-level manifest() call works
    grape._describe(known)
    __import__(_module_name(known["entry"]))
    return known


def handlers():
    """Every handler key the loaded island registered."""
    return grape._registered()


def run(handler, answer=None):
    """Drive one handler to the end. Returns every intent it yielded, in order.

    `answer` is called with each intent and returns what the engine would have
    sent back: the index for a choose, the value for a get, None for the rest.
    Leave it out and everything is answered with None.

    Raise `pump.Refused("why")` out of `answer` and it is thrown back into your
    island at the yield that asked for it, the same as a refusal in the game.
    """
    fn = grape._handlers.get(handler)
    if fn is None:
        raise LookupError(
            "no handler called %r. This island registered: %s"
            % (handler, ", ".join(handlers()) or "nothing"))

    # judged on what calling it returns, so a decorated handler still counts
    body = fn()
    if not inspect.isgenerator(body):
        raise TypeError(
            "%s() has no yield in it, so nothing would ever reach the engine. "
            "Put `yield` in front of the things that take time."
            % getattr(fn, "__name__", handler))

    seen = []
    reply = None
    raise_in = None
    for _ in range(MAX_STEPS):
        try:
            intent = body.throw(raise_in) if raise_in else body.send(reply)
        except StopIteration:
            return seen
        raise_in = None
        # the words in { } are filled in, so a test sees what the player sees
        intent = {"kind": "minigame", "game": intent} if isinstance(intent, minigame.Game) else vine._fill_in(intent)
        seen.append(intent)
        if intent["kind"] == "sound" and intent["name"].replace("-", "_") not in manifest.sounds():
            # what the game says to that, at the line that yielded
            reply, raise_in = None, RuntimeError('sound is not built yet. "%s" is not in the sound library.' % intent["name"])
            continue
        if not answer:
            continue
        try:
            reply = answer(intent)
        except Refused as no:
            # the engine raises a RuntimeError at the line that yielded
            reply = None
            raise_in = RuntimeError(str(no))

    raise RuntimeError("%s yielded %d times without finishing" % (handler, MAX_STEPS))


def kinds(seen):
    """Just the words, in order. Reads well in an assertion."""
    return [intent["kind"] for intent in seen]


def only(seen, kind):
    """Every intent of one kind, so a test can look at the questions alone."""
    return [intent for intent in seen if intent["kind"] == kind]


def _module_name(filename):
    return filename[:-3] if filename.endswith(".py") else filename

# the run paths the engine answers, with the values a save nobody has played yet
# gives. Override any of them by keyword in answering(); an unknown path raises
# KeyError.
FRESH_RUN = {
    "year": 1,
    "gpa": 0,
    "cords": [],
    "cord_board": [],
    "trophies": {"stickers": [], "badges": []},
    "advisory": None,
    "flags": [],
    "planned": False,
    "islands": {},
    "handle": None,
    "graduated": False,
    "phase": None,
    "picks": {"classes": [], "activities": [], "graded": [], "gpa": None},
    # how many times this island has been taken. a fresh run has never taken it
    "rank": {"taken": 0, "years": [], "best": None, "rung": 0, "picked": True},
    # his bests in this island's game, which the engine keeps as flags
    "records": {},
    # what the school has heard about him, like {"island": "band", "name": "Band", "year": 1, "stars": 3, "says": ["..."]}
    "news": [],
}


def begin(game):
    """Starts a minigame, so a test can look at it before anything happens."""
    with open(os.path.join(REPO, "pictures.json"), encoding="utf-8") as f:
        names = json.load(f)
    moves = grape._manifest.get("moves", {})
    # girl-shoot-8.png isn't a picture of its own, it's what girl does when she shoots
    strips = ["%s-%d.png" % move for move in moves.items()]
    own = [file[:-4] for file in grape._manifest.get("art", []) if file not in strips] + grape._manifest.get("gray", [])
    minigame._moves.clear()
    minigame._moves.update(moves)
    # the others only come when people(...) at the top of a file asks for them, and that wrote their names down already
    cast = [name for name in names["people"] if name in _cast]
    minigame._names.update(names["things"] + cast + names["places"] + own + ["thor", "stage"])
    minigame._tones.update(manifest.LISTS["instrument"])
    minigame._sounds.clear()
    minigame._sounds.update(manifest.sounds(_said))
    minigame._places.update(names["places"])
    minigame._floor = tuple(names["floors"].get(game.scene) or ()) or None
    minigame._open(game)
    return game


def play(game, bot, most=400):
    """Plays one minigame to the end with no screen, and gives it back.

    `bot(game)` is called sixty times a second and says what the player does,
    as a list of `tap(actor)` and `press("space")`, or None for nothing. It can
    set `game.arrows` itself to walk, and `bot.mouse` to (x, y, True) to hold the
    mouse there.
    """
    begin(game)
    while not game.over and game.time < most:
        events = bot(game) or []
        minigame._step(game, {"h": game.holding, "m": game.arrows, "p": getattr(bot, "mouse", None), "e": events, "n": 1})
    if not game.over:
        raise AssertionError("%s was still going after %d seconds" % (game.title, most))
    return game


def tap(thing):
    """A click on somebody or something."""
    return ["click", thing.x, thing.y, [thing._id]]


def press(key):
    return ["press", key]


# the second button for somebody who keeps losing, and how often a person tries again before he presses it
MOVES_ON = ("Move on without a medal", "Keep the F and move on")
TRIES_AGAIN = 2


def answering(refuse=(), choices=(), score=3.4, scores=(), arrives=(), stars=3, **state):
    """An engine that answers every question about the run, and refuses on cue.

    `refuse` is the intent kinds this map cannot do, which come back to the island
    as the engine's own refusal at the line that yielded. `choices` is what the
    player presses, in order, and anything past the end of it is the first button.
    Only the question whether he wants to move on without a medal is different: he
    tries again twice and then he moves on, because nobody tries forever.
    `score` is what a scored beat comes back as. `scores` is several of them, one
    per beat in turn, and past the end of it a beat comes back as `score`.
    `arrives` is where the player walks, one answer for each `wait_for` in turn:
    a spot's name or False for a wait on a list of spots, and True or False for
    a wait on one spot. Past the end of it, a list comes back as its first name
    and one spot comes back as True, as if the player walked straight there.
    `stars` is how a minigame ends, or None for a player who walks out of it.
    Everything else is a run value: `answering(year=2, flags=["maw:railed"])`.

    A `set_flag` really lands, so an island can read back a flag it just wrote.
    Hand the same engine to two runs and the second one sees the first one's flags,
    which is how a test fails an activity, walks off and comes back.
    """
    unknown = [k for k in state if k not in FRESH_RUN]
    if unknown:
        raise KeyError("no such run path: %s" % ", ".join(sorted(unknown)))
    run = dict(FRESH_RUN)
    run.update(state)
    run["flags"] = list(run["flags"])
    queue = list(choices)
    graded = list(scores)
    walked = list(arrives)
    tried = []

    def answer(intent):
        kind = intent["kind"]
        if kind in refuse:
            raise Refused("%s: this map cannot do that" % kind)
        if kind == "get" and intent["path"] == "records":
            kept = [f.split(":") for f in run["flags"] if f.startswith("best:")]
            return dict(run["records"], **{name: float(value) for _, name, value in kept})
        if kind == "get":
            return run[intent["path"]]
        if kind in ("set_flag", "greet"):
            # the flag of a greet lands once he has read it
            name = intent.get("flag")
            if name and name not in run["flags"]:
                run["flags"].append(name)
            return None
        if kind == "choose":
            if queue or (intent.get("options") or [""])[-1] not in MOVES_ON:
                return queue.pop(0) if queue else 0
            tried.append(intent)
            return 0 if len(tried) <= TRIES_AGAIN else 1
        if kind == "award" and intent.get("move_on"):
            # the year is done for him, so the host doesn't ask him again
            run["rank"] = dict(run["rank"], done=True)
            return None
        if kind == "play":
            return graded.pop(0) if graded else score
        if kind == "minigame":
            game = intent["game"]
            game.over = stars is not None
            game.quit = stars is None
            game.stars = stars or 0
            return game
        if kind == "wait_for":
            if walked:
                return walked.pop(0)
            spots = intent.get("anchor")
            if isinstance(spots, (list, tuple)):
                return spots[0] if spots else False
            return True
        return None

    return answer


def askable():
    """Every path `get` documents, read out of vine.py's own docstring.

    It reads that docstring's two-column table: a path, some spaces, then its
    description.
    """
    with open(os.path.join(REPO, "vine.py"), encoding="utf-8") as f:
        src = f.read()
    body = re.search(r'def get\(path\):\n    """(.*?)"""', src, re.S)
    if not body:
        raise AssertionError("vine.py's get() has no docstring to read the paths out of")
    out = set()
    for line in body.group(1).split("\n"):
        # two spaces is enough: `cord_board` has the longest name and only two
        m = re.match(r"    ([a-z_]{2,20})  +\S", line)
        if m:
            out.add(m.group(1))
    if len(out) < 12:
        raise AssertionError("only found %d paths in the docstring: %s" % (len(out), sorted(out)))
    return out
