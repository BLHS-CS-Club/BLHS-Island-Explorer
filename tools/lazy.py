"""Plays every game with four lazy players who never look at the screen, and none of them may get a star.
Then three people play it who really try, a slow one, a normal one and a good one, and all of them can win.

    python tools/lazy.py                    every game of every island, all four years
    python tools/lazy.py spanish            the games of one island
    python tools/lazy.py spanish --year 2   one of its years
    python tools/lazy.py spanish --rounds   every round they played, and what they did in it
    python tools/lazy.py spanish --times 3  three times as many rounds

Nobody has to write anything for the lazy ones. They know nothing about a game, so they find it the way
somebody does who talks to everybody, and they play it without a browser. The three who try have to know
how it works, and that's one function in tests/plays/spanish.py. tools/people.py says what goes in there.
"""
import concurrent.futures
import hashlib
import inspect
import json
import math
import os
import random
import re
import runpy
import struct
import subprocess
import sys
import tempfile
import time
import traceback

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from tools import errors, manifest, people  # noqa: E402  (needs the path line above)

# where the games are. first/ isn't in here, because the twelve things say what a lighthouse has to do
ROOTS = ("islands", "practice", "template", "games", "examples")
YEARS = (1, 2, 3, 4)
PLAYS = os.path.join(REPO, "tests", "plays")
# what else decides how a round goes, besides the island
ALSO = ("tools/lazy.py", "tools/people.py", "tests/pump.py", "minigame.py", "grape.py", "vine.py", "pictures.json")
FOREVER = 1e9
# a click hits a thing a little next to it too, like in the game
ROOM = 4
# somebody who doesn't look only knows the places where something has been standing for this many seconds
KNOWN = 2.5


COST = "Make a wrong try cost something, like points or a heart."


class Lazy:
    """Somebody who plays without looking. n says how: how fast, which key, which thing."""
    # how many different ways there are to play like that
    ways = 1
    # he presses and clicks this many sixtieths of a second apart at the least
    tick = 3
    does = "does nothing at all"
    fix = "Give points only for something the player gets right."

    def how(self):
        return ""

    def __init__(self, n):
        self.n = n
        self.down = {}
        self.mouse = None
        self.waited = 0
        self.next = 0
        self.seen = {}

    def places(self, game, now):
        """Everything he can click that has been in the same place for a while. What moves about he'd have to look for."""
        there = {}
        for a in game._all:
            if a.clicks and a.on is None and a.alpha > 0.2:
                x, y, since = self.seen.get(a._id, (None, None, None))
                there[a._id] = (x, y, since) if (x, y) == (a.x, a.y) else (a.x, a.y, now)
        self.seen = there
        return [a for a in game._all if a._id in there and now - there[a._id][2] > (KNOWN if now > 4 else 1)]

    def press(self, key, now, seconds=0.05):
        self.down[key] = now + seconds
        return ["press", key]

    def click(self, game, x, y):
        """A click on whatever is at that spot right now."""
        self.mouse = (x, y, True)
        return ["click", x, y, [a._id for a in under(game, x, y)]]

    def do(self, game, now):
        return []


class Nothing(Lazy):
    pass


class Space(Lazy):
    """Runs from one side to the other, or up and down, and presses space all the time."""
    ways = 8
    does = "only goes left and right and presses space"
    fix = COST

    def __init__(self, n):
        Lazy.__init__(self, n)
        self.keys = ("up", "down") if n % 2 else ("left", "right")
        # seconds between two presses, where nothing means that he holds it down, and how many seconds he goes one way at the most
        self.rest, self.far = ((0.15, 3), (0.1, 3), (None, 3), (0.3, 1))[n // 2 % 4]
        self.way = 1
        self.turned = -FOREVER
        self.at = None

    def how(self):
        return "%s, %s" % (" and ".join(self.keys), "space every %s s" % self.rest if self.rest else "holds space down")

    def do(self, game, now):
        out = []
        at = (game.me.x, game.me.y) if game.me else None
        if now - self.turned > self.far or at and at == self.at and now - self.turned > 0.3:
            # he's at the wall, so he goes back
            self.down.pop(self.keys[self.way], None)
            self.way = 1 - self.way
            self.turned = now
            out.append(self.press(self.keys[self.way], now, FOREVER))
        self.at = at
        if now >= self.next:
            self.next = now + (self.rest or FOREVER)
            out.append(self.press("space", now, 0.05 if self.rest else FOREVER))
        return out


class Everything(Lazy):
    """Presses every key and clicks everywhere, as fast as somebody can with two hands."""
    ways = 4
    does = "presses every key and clicks everywhere"
    fix = COST
    MOST_KEYS = ("space", "left", "right", "up", "down")
    KEYS = ("enter", "e", "a", "s", "d", "w", "1", "2", "3", "4")

    def __init__(self, n):
        Lazy.__init__(self, n)
        self.next_click = 0.2

    def do(self, game, now):
        out = []
        places = self.places(game, now)
        if self.mouse and self.mouse[2]:
            self.mouse = self.mouse[:2] + (False,)
        if now >= self.next:
            self.next = now + random.uniform(0.08, 0.16)
            out.append(self.press(random.choice(self.MOST_KEYS if random.random() < 0.8 else self.KEYS), now, random.uniform(0.05, 0.3)))
        if now >= self.next_click:
            self.next_click = now + random.uniform(0.2, 0.35)
            if places and random.random() < 0.6:
                it = random.choice(places)
                x, y = it.x + random.uniform(-6, 6), it.y - it.z - random.uniform(2, 14)
            else:
                x, y = game.camera + random.uniform(0, 640), random.uniform(20, 300)
            out.append(self.click(game, x, y))
        return out


class Same(Lazy):
    """Always takes the same answer: the same thing, the same key or the same spot on the screen. What he can carry goes to everybody."""
    ways = 9
    does = "always takes the same thing"
    fix = "Ask for something else every time, and make a wrong one cost something."
    KEYS = ("up", "down", "left", "right")

    def __init__(self, n):
        Lazy.__init__(self, n)
        way = n % self.ways
        self.key = self.KEYS[way - 5] if way >= 5 else None
        # the first one from the left, the last one, the one in the middle or any of them
        self.which = (0, 1, 0.5, random.random())[way] if way < 4 else None
        self.spot = (random.uniform(60, 580), random.uniform(60, 270))
        self.pace = (0.6, 0.35, 1.1)[n // self.ways % 3]
        self.mine = None
        self.turn = 0

    def how(self):
        what = "the %s key" % self.key if self.key else "the same spot at %d, %d" % self.spot if self.which is None else "the same thing (%s)" % (
            self.mine[0] if self.mine else "there was none")
        return "%s every %s s" % (what, self.pace)

    def do(self, game, now):
        places = self.places(game, now)
        if self.mouse and self.mouse[2]:
            self.mouse = self.mouse[:2] + (False,)
        if now < self.next:
            return []
        self.next = now + self.pace
        if self.key:
            return [self.press(self.key, now)]
        if self.which is None:
            return [self.click(game, game.camera + self.spot[0], self.spot[1])]
        kind = lambda a: getattr(a, "action", None) or type(a)
        if self.mine is None:
            if not places:
                return [self.press("space", now)]
            places.sort(key=lambda a: (a.x, a.y))
            it = places[int(self.which * (len(places) - 1) + 0.5)]
            self.mine = it.picture, it.x, it.y - it.z, kind(it)
        picture, x, y, what = self.mine
        others = [a for a in places if kind(a) != what]
        self.turn += 1
        if others and self.turn % 2 == 0:
            it = others[self.turn // 2 % len(others)]
            x, y = it.x, it.y - it.z
        elif self.n % self.ways == 3:
            # he goes by what it looks like, and everybody else goes by the place
            x, y = next(((a.x, a.y - a.z) for a in places if a.picture == picture), (x, y))
        return [self.click(game, x, y - 8)]


PLAYERS = {"space": Space, "everything": Everything, "same": Same, "nothing": Nothing}


# ---- what's under the mouse ---------------------------------------------------------------------

_sizes = {}


def size(a):
    """How big it is on the screen, about."""
    from minigame import Button, _sheets
    if isinstance(a, Button):
        return len(a.text) * 7 + 24, 24
    if not a.picture:
        return getattr(a, "wide", 24), getattr(a, "tall", 24)
    if a.picture not in _sizes:
        _sizes[a.picture] = next(((wide * 0.8, tall * 0.8) for wide, tall, names, turns, whole in _sheets.values() if a.picture in names), None) or drawn(a.picture)
    wide, tall = _sizes[a.picture]
    return wide * a.scale, tall * a.scale


def drawn(name):
    """The size of a picture that's a file of its own. The ones the game brings along are about this big."""
    try:
        with open(os.path.join(sys.path[0], "art", name + ".png"), "rb") as f:
            return struct.unpack(">II", f.read(24)[16:])
    except (OSError, struct.error):
        return 28, 32


def under(game, x, y):
    """Everything at a spot, the one in front first. src/game/minigame/puppet.ts has the same sum."""
    hit = []
    for a in game._all:
        if a.on is None and a.alpha > 0.2 and (a.picture or a.clicks):
            wide, tall = size(a)
            across = x - (game.camera if a.layer == "screen" else 0) - a.x
            beside, over, below = (ROOM, ROOM, ROOM) if a.clicks in (True, False) else a.clicks
            if abs(across) <= max(24, wide) / 2 + beside and -max(24, tall) - over <= y - a.y + a.z <= below:
                hit.append(a)
    return sorted(hit, key=lambda a: -a.y)


# ---- playing ------------------------------------------------------------------------------------

def play(game, player, most=200):
    """Plays it to the end, and says how many points and stars he has. Somebody who never gets to the end has what he had."""
    from tests import pump
    pump.begin(game)
    there = pump.minigame._names | {None}

    def news():
        # nobody draws anything here, so what the screen would get to know goes away. only a picture that isn't there still stops the game
        game._shows, game._notes, game._gone = [], [], []
        for a in game._all:
            if a.picture not in there or a.holds not in there:
                pump.minigame._check(a.picture if a.picture not in there else a.holds)
    game._news = news
    ticks = 0
    while not game.over and ticks < most * 60:
        now = ticks / 60
        events = player.do(game, now)
        held = [key for key, till in player.down.items() if till > now and key != "mouse"]
        across, down = ("right" in held) - ("left" in held), ("down" in held) - ("up" in held)
        pump.minigame._step(game, {"h": held, "m": (across, down), "p": player.mouse, "e": events, "n": player.tick})
        ticks += player.tick
    return game.score, game.stars if game.over else game._reached()


def games(folder):
    """Every game on an island as (year, handler, class, level, settings). It talks to everybody and tries every answer."""
    from tests import pump
    pump.load(os.path.basename(folder), os.path.dirname(folder))
    found = {}
    for year in YEARS:
        flags = []
        for turn in range(3):
            engine = pump.answering(year=year, flags=flags, rank=dict(pump.FRESH_RUN["rank"], taken=year - 1))

            def answer(intent):
                if intent["kind"] == "set_flag":
                    flags.append(intent.get("flag"))
                got = engine(intent)
                return turn % max(1, len(intent.get("options") or [0])) if intent["kind"] == "choose" else got

            for key in sorted(pump.handlers(), key=lambda key: key != "start"):
                try:
                    seen = pump.run(key, answer)
                except Exception:
                    # what's wrong with the talking is what play_through.py finds
                    continue
                for intent in pump.only(seen, "minigame"):
                    game = intent["game"]
                    found.setdefault((type(game).__module__, type(game).__name__, game.level), (year, key, game.settings))
    return [(year, key, module, name, level, settings) for (module, name, level), (year, key, settings) in found.items()]


def knows_how(folder):
    """The file in tests/plays/ that says how somebody plays this island, or None."""
    file = os.path.join(PLAYS, os.path.basename(folder) + ".py")
    return file if os.path.isfile(file) else None


def look(folder, year, times=1, within=None):
    """What everybody gets in the games of one island, as a list with a row for each game and player.
    After `within` seconds nobody starts another round, and "left" says how many somebody didn't get to."""
    from tests import pump
    from tools.play_through import in_short
    rows, until = [], time.monotonic() + (FOREVER if within is None else within)
    how = knows_how(folder)
    for school_year, key, module, name, level, settings in games(folder):
        if school_year != year:
            # a game that doesn't know which year it is only gets played once
            continue
        players = dict(PLAYERS, **(people.PEOPLE if how else {}))
        theirs = {who: {"island": os.path.basename(folder), "year": school_year, "game": name, "player": who, "rounds": [], "crash": None, "left": 0} for who in players}
        # everybody plays once before anybody plays again, so a slow computer still finds out a little about all of them
        for n in range(max(player.ways for player in players.values()) * times):
            for who, player in players.items():
                row = theirs[who]
                if n >= player.ways * times:
                    continue
                if time.monotonic() >= until:
                    row["left"] += 1
                    continue
                # a fresh copy every time, because a game can remember things between two rounds
                pump.load(os.path.basename(folder), os.path.dirname(folder))
                random.seed(1000 * n + 7)
                kind = getattr(sys.modules[module], name)
                game = kind(level, **settings)
                playing = player(n, runpy.run_path(how)["plays"]) if who in people.PEOPLE else player(n)
                try:
                    points, stars = play(game, playing, 600 if who in people.PEOPLE else 200)
                except Exception as e:
                    row["crash"] = errors.crash(folder, key, in_short(e), "".join(traceback.format_exception(type(e), e, e.__traceback__)))
                    if who in people.PEOPLE:
                        row["crash"]["link"] = "%s in %s" % (traceback.extract_tb(e.__traceback__)[-1].lineno, traceback.extract_tb(e.__traceback__)[-1].filename)
                    continue
                won = getattr(playing, "won", game.score > game.theirs if game.sides else None)
                row["rounds"].append((None if game._tasks or not game.goals else points, stars, playing.how(), round(game.time), round(playing.waited, 1), won))
        kind = getattr(sys.modules[module], name)
        for row in theirs.values():
            row["at"] = "%s:%d" % (errors.rel(folder, os.path.basename(inspect.getsourcefile(kind))), inspect.getsourcelines(kind)[1])
            rows.append(row)
    return rows


def stars(row):
    return max([r[1] for r in row["rounds"]] or [0])


def points(row):
    return max([r[0] for r in row["rounds"] if r[0] is not None] or [None], key=lambda p: p or 0)


def middle(values):
    """What comes out most of the time."""
    values = sorted(v for v in values if v is not None)
    return values[len(values) // 2] if values else None


def often(row):
    """In how many of his rounds somebody who tries gets what he should."""
    return len([r for r in row["rounds"] if r[1] >= people.GETS[row["player"]][0]])


def too_hard(row):
    """True when somebody who tries doesn't get his stars often enough, or loses the end more often than he wins it."""
    if row["player"] not in people.PEOPLE:
        return False
    won = [r[5] for r in row["rounds"] if r[5] is not None]
    return often(row) * 10 < people.GETS[row["player"]][1] * len(row["rounds"]) or row["player"] == "normal" and len(won) * 0.5 > sum(won)


def said(rows):
    """One sentence for every player who gets a star without looking, and for everybody who tries and gets too few, for whoever makes the game."""
    out = []
    for who, player in PLAYERS.items():
        for at in sorted({row["at"] for row in rows}):
            theirs = [row for row in rows if row["player"] == who and row["at"] == at]
            got = []
            for n, word in ((3, "three stars"), (2, "two stars"), (1, "a star")):
                years = [str(row["year"]) for row in theirs if stars(row) == n]
                if years:
                    got.append("%s %s" % (word, "every year" if len(years) == 4 else "in year%s %s" % ("s"[len(years) == 1:], errors.listed(years))))
            if got:
                out.append({"say": "Somebody who %s gets %s. %s" % (player.does, errors.listed(got), player.fix), "code": "", "link": at})
    for row in rows:
        if too_hard(row) and not row["crash"]:
            most, times = people.GETS[row["player"]]
            enough = often(row) * 10 >= times * len(row["rounds"])
            out.append({"say": "In year %d the %s one %s. %s" % (
                row["year"], row["player"], "loses the end more often than he wins it" if enough else "gets %s in %d of %d rounds, and it should be %d" % (
                    ("a star", "two stars", "three stars")[most - 1], often(row), len(row["rounds"]), math.ceil(times * len(row["rounds"]) / 10)),
                "Let the game get easier for somebody who's losing, or make the stars easier to get."), "code": "", "link": row["at"]})
    crashed = {row["crash"]["say"]: row["crash"] for row in reversed(rows) if row["crash"]}
    return list(crashed.values()) + out


# ---- many at the same time ------------------------------------------------------------------------

def islands(names=()):
    """The folder of every island there is, or of the ones that are asked for. "practice" is all of the ones in there."""
    out = []
    for root in ROOTS + ("first", "games/steps"):
        base = os.path.join(REPO, root)
        for name in sorted(os.listdir(base)) if os.path.isdir(base) else ():
            if os.path.isfile(os.path.join(base, name, "island.py")) and (name in names or root in names or not names and root in ROOTS):
                out.append(os.path.join(base, name))
    return out


def stamp(folder):
    """Changes when anything changes that decides how a round goes."""
    all = hashlib.sha1(sys.version.encode())
    files = [os.path.join(REPO, *name.split("/")) for name in ALSO] + [file for file in [knows_how(folder)] if file]
    files += [os.path.join(folder, name) for name in sorted(os.listdir(folder)) if name.endswith((".py", ".json", ".txt"))]
    for file in files:
        with open(file, "rb") as f:
            all.update(f.read())
    art = os.path.join(folder, "art")
    all.update(repr(sorted(os.listdir(art)) if os.path.isdir(art) else []).encode())
    # a sound it asks for can come into the lists later, and the other new ones don't matter here
    says = {word for file in files if file.startswith(folder) for word in re.findall(r"\w+", errors.read(file).replace("-", "_"))}
    all.update(repr(sorted(says & {word.replace("-", "_") for words in manifest.LISTS.values() for word in words})).encode())
    return all.hexdigest()


def one(job):
    """One year of one island in a python of its own, so a game that never ends doesn't stop the others.
    What came out is kept, so nobody waits again for a game that's still the same."""
    folder, year, times, within = job
    kept = os.path.join(tempfile.gettempdir(), "blhs-lazy", "%s-%d-%d.json" % (stamp(folder), year, times))
    if os.path.isfile(kept):
        with open(kept, encoding="utf-8") as f:
            return json.load(f)
    env = dict(os.environ, PYTHONHASHSEED="0", PYTHONIOENCODING="utf-8")
    got = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), folder, "--year", str(year), "--times", str(times), "--json"]
                         + ([] if within is None else ["--within", str(within)]), cwd=REPO, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    try:
        rows = json.loads(got.stdout.strip().split("\n")[-1])
    except ValueError:
        raise RuntimeError("%s in year %d stopped:\n%s" % (errors.rel(folder), year, got.stderr[-1500:]))
    if any(row["left"] for row in rows):
        # not all of it, so the next one who asks plays it again
        return rows
    os.makedirs(os.path.dirname(kept), exist_ok=True)
    with open("%s.%d" % (kept, os.getpid()), "w", encoding="utf-8") as f:
        json.dump(rows, f)
    os.replace("%s.%d" % (kept, os.getpid()), kept)
    return rows


def everybody(folders, years=YEARS, times=1, within=None, done=lambda year: None):
    """The rows of these islands, played by a few pythons at the same time. `done` hears about every year that's over."""
    def play(job):
        rows = one(job)
        done(job[1])
        return rows
    todo = [(folder, year, times, within) for folder in folders for year in years]
    with concurrent.futures.ThreadPoolExecutor(min(8, os.cpu_count() or 2)) as pool:
        return [row for rows in pool.map(play, todo) for row in rows]


def told(row):
    """What the table says at the end of a line."""
    if row["crash"]:
        return "it crashed: %s" % row["crash"]["say"]
    rounds = row["rounds"]
    if row["player"] not in people.PEOPLE:
        won = len([r for r in rounds if r[1]])
        return "in %d of %d rounds" % (won, len(rounds)) if won else ""
    won = [r[5] for r in rounds if r[5] is not None]
    return "%s  %d s%s%s%s" % ("".join(str(r[1]) for r in rounds), middle(r[3] for r in rounds),
                               ", %.0f s with nothing to do" % max(r[4] for r in rounds) if max(r[4] for r in rounds) >= 1.5 else "",
                               ", won the end %d of %d times" % (sum(won), len(won)) if won else "", "  <-- too hard" if too_hard(row) else "")


def table(rows, rounds=False):
    """One line for each island, year and player. Years that came out the same share theirs. For somebody lazy it's the best he
    got in any round, and for the three who try it's what they get most of the time, and then the stars of every round."""
    out = ["%-16s %-6s  %-10s  %6s  %5s" % ("island", "year", "player", "points", "stars")]
    blocks = {}
    for row in rows:
        same = blocks.setdefault((row["island"], row["game"]), [])
        if not same or same[-1][0][-1] != row["year"]:
            same.append(([row["year"]], []))
        same[-1][1].append(row)
    for (island, game), years in blocks.items():
        lines = []
        for (year,), played in years:
            if lines and [r["rounds"] for r in lines[-1][1]] == [r["rounds"] for r in played]:
                lines[-1][0].append(year)
            else:
                lines.append(([year], played))
        for years, played in lines:
            when = str(years[0]) if len(years) == 1 else "%d to %d" % (years[0], years[-1])
            for row in played:
                tries = row["player"] in people.PEOPLE
                most = middle(r[0] for r in row["rounds"]) if tries else points(row)
                got = (middle(r[1] for r in row["rounds"]) or 0) if tries else stars(row)
                out.append("%-16s %-6s  %-10s  %6s  %5d  %s" % (island, when, row["player"], "-" if most is None else most, got, told(row)))
                if rounds:
                    out += ["%43s  %5d  %s" % ("-" if r[0] is None else r[0], r[1], r[2] + (", %d s" % r[3] if tries else "")) for r in row["rounds"] if r[2]]
            out.append("")
    return "\n".join(line.rstrip() for line in out)


def main(argv):
    def value_of(flag):
        if flag in argv:
            at = argv.index(flag)
            value = int(argv[at + 1])
            del argv[at:at + 2]
            return value
    year, times, within = value_of("--year"), value_of("--times") or 1, value_of("--within")
    names = [os.path.basename(a.rstrip("/\\")) for a in argv if not a.startswith("--")]
    if "--json" in argv:
        return print("\n" + json.dumps(look(os.path.abspath(argv[0]), year, times, within)))
    if "--say" in argv:
        # what play.py asks for before somebody hands in. it hears about every year, so nobody looks at a terminal where nothing happens
        isle = manifest.read(os.path.abspath(argv[0]))
        years = YEARS[:manifest.years(isle.folder, isle.said)]
        rows = everybody([os.path.abspath(argv[0])], years, within=within, done=lambda year: print("year %d of %d" % (year, len(years)), flush=True))
        return print("\n" + json.dumps({"say": said(rows), "played": sum(len(row["rounds"]) for row in rows), "left": sum(row["left"] for row in rows)}))
    folders = islands(names)
    rows = everybody(folders, (year,) if year else YEARS, times)
    print(table(rows, "--rounds" in argv))
    at = None
    # a name that isn't there only stops the game on its line, and maybe none of them got that far. they play all four years too, also when nobody else does
    wrong = [one for folder in folders for one in errors.unheard(folder)]
    for one in wrong + [one for one in (said(rows) if names else []) if one["say"] not in [w["say"] for w in wrong]]:
        print(("" if one["link"] == at else "\n%s\n" % one["link"]) + "  " + one["say"])
        at = one["link"]


if __name__ == "__main__":
    main(sys.argv[1:])
