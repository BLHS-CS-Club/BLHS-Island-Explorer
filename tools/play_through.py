"""Sends a pretend player through all four school years of an island, without the game, and says where it stops.

    python tools/play_through.py islands/maya

The player talks to everybody, picks every answer once and plays each game for a few seconds. Then
somebody comes who loses every time, tries again and goes on without a medal. What goes wrong comes out as one line of json, with the same sentences the game shows.
"""
import json
import os
import re
import sys
import traceback

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.dont_write_bytecode = True

import grape  # noqa: E402  (needs the path line above)
from tests import pump  # noqa: E402
from tools import errors, manifest  # noqa: E402

# how many seconds of each game get played
SECONDS = 12
# how often somebody who keeps losing comes back to the same person. from the second time on he gets asked if he wants to move on
VISITS = 3
# the python on a computer says the same things as the small one in the game, only longer
IN_SHORT = (
    (r"name '(\w+)' is not defined.*", r"name '\1' isn't defined"),
    (r"cannot import name '(\w+)' from .*", r"can't import name \1"),
    (r"No module named '([\w.]+)'.*", r"no module named '\1'"),
    (r"(?:\w+\.)*(\w+\(\)) takes (?:from \d+ to )?(\d+) positional arguments? but (\d+) (?:was|were) given", r"\1 takes \2 positional arguments but \3 were given"),
    (r"(?:\w+\.)*\w+\(\) missing \d+ required positional arguments?: .*", "function missing required positional argument #1"),
    (r"(?:\w+\.)*\w+\(\) missing \d+ required keyword-only arguments?: '(\w+)'.*", r"function missing required keyword argument '\1'"),
    (r"(?:\w+\.)*\w+\(\) got an unexpected keyword argument '(\w+)'.*", r"unexpected keyword argument '\1'"),
    (r"can only concatenate str \(not \"(\w+)\"\) to str", r"unsupported types for __add__: 'str', '\1'"),
    (r"'(\w+)' object is not (callable|iterable|subscriptable|an iterator).*", r"'\1' object isn't \2"),
    (r"module '\w+' has no attribute '(\w+)'.*", r"'module' object has no attribute '\1'"),
    (r"('\w+' object has no attribute '\w+').*", r"\1"),
    (r"cannot access local variable '(\w+)'.*", r"local variable '\1' referenced before assignment"),
)
SIGNS = {sign: word for word, sign in errors.SIGNS.items() if not word.startswith("i")}


def in_short(e):
    text = str(e)
    signs = (re.match(r"unsupported operand type\(s\) for (\S+?)=?: '(\w+)' and '(\w+)'", text)
             or re.match(r"'(\S+)' not supported between instances of '(\w+)' and '(\w+)'", text))
    if signs:
        text = "unsupported types for __%s__: '%s', '%s'" % (SIGNS.get(signs.group(1), "add"), signs.group(2), signs.group(3))
    for long, short in IN_SHORT:
        if re.fullmatch(long, text, re.S):
            text = re.sub(long, short, text, flags=re.S)
    return "%s: %s" % (type(e).__name__, text)


class Player:
    """Answers whatever the island asks, and picks something else every time so nobody asks forever."""

    def __init__(self, folder):
        self.flags, self.turns, self.played = [], 0, set()
        # the part that looks at it can be in any file of the island
        self.easier = any("lost_rounds" in errors.read(os.path.join(folder, f)) for f in errors.files(folder))

    def year(self, year):
        return pump.answering(year=year, flags=self.flags, rank=dict(pump.FRESH_RUN["rank"], taken=year - 1))

    def answer(self, engine, intent):
        kind = intent["kind"]
        self.turns += 1
        if kind == "set_flag" and intent.get("flag") not in self.flags:
            self.flags.append(intent.get("flag"))
        if kind == "minigame":
            self.play(intent["game"])
        got = engine(intent)
        if kind == "choose":
            return self.turns % max(1, len(intent.get("options") or [0]))
        if kind == "play":
            return 4.0 if self.turns % 2 else 1.0
        return got

    def play(self, game):
        """Runs left and right, presses everything and clicks everything."""
        # a game that gets easier for somebody who lost is another game then, and after the second time once more
        lost = game.lost_rounds if self.easier else 0
        if (type(game), game.level, lost) in self.played:
            return
        self.played.add((type(game), game.level, lost))
        pump.begin(game)
        for n in range(SECONDS * 60):
            if game.over:
                break
            can = [a for a in game._all if a.clicks]
            events = [pump.tap(can[n // 40 % len(can)])] if can and n % 40 == 20 else [pump.press("space")] if n % 40 == 0 else []
            pump.minigame._step(game, {"h": (), "m": (1 if n // 90 % 2 else -1, 0), "p": None, "e": events, "n": 1})


def through(folder):
    """Every mistake the player ran into, and the year it was in."""
    name, root = os.path.basename(folder), os.path.dirname(folder)
    found = []

    def went_wrong(when, e, year=None):
        trace = "".join(traceback.format_exception(type(e), e, e.__traceback__))
        if re.search(r'pump\.py", line \d+, in answer', trace):
            # the pretend game doesn't know that one, and the game might
            return
        said = errors.crash(folder, when, in_short(e), trace)
        if said["link"] not in [f["link"] for f in found]:
            found.append(dict(said, say=said["say"] + (" That's in year %d." % year if year and year > 1 else "")))

    try:
        pump.load(name, root)
    except (Exception, SystemExit) as e:
        went_wrong("load", e)
        return found
    keys = sorted(pump.handlers(), key=lambda key: key != "start")
    if not keys:
        return [{"say": "Nothing in island.py ever starts. Put @on_start or @on_talk over a function, or use island().",
                 "code": "", "link": errors.rel(folder, "island.py")}]
    player = Player(folder)
    for year in (1, 2, 3, 4):
        engine = player.year(year)
        for key in keys:
            try:
                pump.run(key, lambda intent: player.answer(engine, intent))
            except Exception as e:
                if "without finishing" not in str(e):
                    went_wrong(key, e, year)
        for key in keys:
            for e in loses(key, year, manifest.wants(name, manifest.read(folder).said), player):
                went_wrong(key, e, year)
    return found


def loses(key, year, wants, player):
    """What breaks for somebody who never wins, tries again twice when he's asked, and moves on."""
    rank = dict(pump.FRESH_RUN["rank"], taken=year - 1)
    if wants.kind == "class":
        # only a class has an F
        rank["course"] = (wants.classes or [wants.spot])[0]
    engine = pump.answering(year=year, stars=0, rank=rank)

    def answer(intent):
        if intent["kind"] == "minigame":
            player.play(intent["game"])
        return engine(intent)

    for _ in range(VISITS):
        try:
            pump.run(key, answer)
        except Exception as e:
            return [] if "without finishing" in str(e) else [e]
    return []


if __name__ == "__main__":
    print("\n" + json.dumps(through(os.path.abspath(sys.argv[1]))))
