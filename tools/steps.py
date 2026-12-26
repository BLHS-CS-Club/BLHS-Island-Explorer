"""The eight things everybody's lighthouse has to do, and which of them work.

    python tools/steps.py done first/maya   says what's missing, and GitHub runs this on a pull request
    python tools/steps.py page              writes first/README.md again after somebody changed the words in here
    python tools/steps.py pictures          draws the three pictures on that page again after somebody painted the lighthouse

It talks to everybody on the island, picks every answer and holds the light like somebody who plays it.
So what counts is what the island does, and it doesn't matter how it's written.
"""
import ast
import functools
import json
import os
import random
import re
import struct
import subprocess
import sys
import threading
import time
import traceback
from collections import namedtuple

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from tools import errors, manifest  # noqa: E402  (needs the path line above)

with open(os.path.join(REPO, "tools", "home.json"), encoding="utf-8") as _f:
    # the folder that's only for the lighthouse has it on its front page
    PAGE = "README.md" if "next" in json.load(_f) else "first/README.md"
FINISHED = os.path.join(REPO, "template", "lighthouse")

# where all the words are, the way the page links to it
WORDS = "[docs/VOCABULARY.md](../docs/VOCABULARY.md)"
# where things are on the map and in the game
with open(os.path.join(FINISHED, "map", "map.json"), encoding="utf-8") as _f:
    SPOTS = {a["name"]: (a["x"], a["y"]) for a in json.load(_f)["anchors"]}
HARBOR = (320, 262)
# what the finished one gives one, two and three stars for
STARS = (100, 200, 350)
# the sailor stands here, a bit to the left of where they come onto the island
BY_THE_DOCK = SPOTS["dock"][0] - 38, SPOTS["dock"][1] - 11

# the first lines anybody writes, and the page has them so nobody starts with an empty file
FIRST_LINES = """from grape import on_talk, person
from vine import say

person("ben", "sailor", at=(%d, %d), label="Ben")


@on_talk("ben")
def ben():
    yield say("Hello.", who="ben")
""" % BY_THE_DOCK

# what is what has to happen, words and examples are what somebody needs for it, and more is what the examples don't show
Thing = namedtuple("Thing", "name what words examples more code", defaults=("", ""))

THINGS = (
    Thing("The sailor talks",
          "A sailor stands near the dock, and when you press E next to him, he talks to you.",
          "`person`, `on_talk` and `say`",
          ("01-talk",),
          "Type these lines into `island.py` and save the file, and then he's there. The two numbers after `at` are how far right and how far down he stands, and `sailor` is what he looks like. "
          "After that you change what he says, because it only counts when the words are yours.",
          FIRST_LINES),
    Thing("He asks you something",
          "He asks you something with two buttons, and what he says after that depends on which one you press.",
          "`choose`, `if` and `else`",
          ("02-choice",),
          "`choose` gives you a number back, and that's 0 for the first button and 1 for the second one. Write down the number with `pick =` in front, and then ask with `if` which one it is."),
    Thing("The keeper opens your game",
          "The keeper stands in front of the lighthouse and asks you for help. After that a sign comes up with the name of your game and how to play it, and then the game starts. After a minute and a half it's over, and you get up to three stars for your points.",
          "`person` and `island` in island.py, and `class`, `Game`, `title`, `how`, `clock` and `goals` in lighthouse.py",
          ("skeleton", "08-click"),
          "The spot in front of the lighthouse is called `host`, so write `at=\"host\"` for her and leave the two numbers away. What she can look like is in %s, under People. "
          "Your game is a `class` in `lighthouse.py`, and nothing happens in it yet. `clock` is how many seconds it takes, and `goals` is how many points you need for one, two and three stars. In the finished one a ship is 10 points, and you get the stars for %d, %d and %d. "
          "Then `island.py` imports your game, the same way the skeleton gets its [kitchen](../examples/skeleton/kitchen.py). `island` goes at the very end, and `host=` is the name you gave her in `person`." % ((WORDS,) + STARS)),
    Thing("You hold the light",
          "It's night on the water, and there's a light that goes where your mouse goes. You can also do it with the arrow keys, one of the two is enough.",
          "`scene`, `darkness`, `start`, an `Actor` that `shines`, `update` and `self.mouse`. For the arrow keys it's `self.arrows` and `move`",
          ("16-flashlight", "14-follow"),
          "The water is `scene = \"stage\"`, and `darkness` goes right under that. An `Actor` is anything in your game that you can move. A light doesn't have a picture, so you write `None` there, and `shines` is how far it goes."),
    Thing("Ships come in",
          "Ships come in from the left and from the right edge, again and again until the game is over, and they move by themselves.",
          "a list with `append`, `every`, `for` and `random`",
          ("15-more-and-more",),
          "Your game keeps all of its ships in a list, and `append` puts a new one in there. The left edge is at 0 and the right one at 640. The ship in the picture sails to the right, so the ones that come from the right need `flip=True`. "
          "You can't see a ship in the dark, so let every one of them shine a little, about 6. For now all of them can sail to the harbor."),
    Thing("The light brings them home",
          "A ship in the light sails to the harbor. When it's there it goes away, and you get points for it.",
          "`near`, `if`, `toward`, `good` and `remove`",
          ("16-flashlight", "15-more-and-more"),
          "The harbor is at %d and %d. `near` is true when two things are closer to each other than the number you give it, and a ship is in the light when it's closer than the light `shines`. "
          "The ships in the dark stand still until you get to number 7. `remove` on your list takes a ship out of the list, and `remove` on the ship takes it off the screen, so you need both." % HARBOR),
    Thing("The dark takes them to the rocks",
          "A ship in the dark drifts to one of the rocks. When it gets there, you see and hear that something went wrong.",
          "`else`, `toward` and `bad`",
          ("09-falling", "15-more-and-more"),
          "There are no rocks on the water yet, so put a few there in `start`. A ship is either in the light or in the dark, so the `else` belongs to your `if` from number 6. "
          "Every ship picks its rock when it comes in and remembers it, the way a bug in example 15 remembers how fast it is. If it picks a new one in every `update`, it never gets there."),
    Thing("Your own rule",
          "There's one thing in your game that nobody else has, and you come up with it. Write it down in one sentence as `my_rule`, right under the title.",
          "whatever your rule needs, and %s has all the words there are" % WORDS,
          (),
          "In the finished one that's the sea monster. When you don't have an idea yet, look at the pictures and the lines at the end of this page. Take something you like, and think about what it does when the light is on it and what it does in the dark. "
          "The check can't know what your rule does, so somebody from the club reads your sentence and tries it out."),
)
# the first three are on the island, and everything after that happens in the game
IN_THE_GAME = 3
# the pictures in the order they have on the page. The eight things need the first two
PICTURES = ("ship", "rock", "wreck", "pirate", "fog", "light", "barrel", "bottle", "buoy", "whale", "shark", "tentacle", "monster", "monster_scared", "monster_asleep", "mother")
SHIPS = ("ship", "pirate")
NOT_A_SHIP = tuple(name for name in PICTURES if name not in SHIPS)


# ---- one visit after the other -------------------------------------------------------------------

class Stopped(Exception):
    """Something in the island broke, and .said is the sentence about it."""

    def __init__(self, said):
        super().__init__(said["say"])
        self.said = said


class Missing(Exception):
    """The sentence about what isn't there yet."""


class Isle:
    """An island with nobody watching: who's on it, what they say and which game they start."""

    def __init__(self, folder):
        from tests import pump
        from tools import play_through
        import grape
        import minigame
        self.folder, self.pump, self.grape, self.minigame, self.short = folder, pump, grape, minigame, play_through.in_short
        self.known = self.careful("load", 1, lambda: pump.load(os.path.basename(folder), os.path.dirname(folder)))
        self.keys = sorted(pump.handlers())
        # island() makes some of them, and those are the game's words and not theirs
        self.own = [k for k in self.keys if grape._handlers[k].__module__ != "grape"]
        # somebody can stand on a spot by its name or by two numbers, and whoever walks around has no place
        self.people = {p["name"]: SPOTS.get(p["at"]) if isinstance(p["at"], str) else p["at"] for p in grape._people}
        self.hosts = [k[5:] for k in self.keys if k.startswith("talk:")]
        self.started = {}
        self.code = code_of(folder)
        # how they hold the light, and it's both until somebody has tried it. holds is the number the game gives to their light
        self.by, self.holds = ("mouse", "arrows"), None

    def careful(self, when, year, what):
        try:
            return what()
        except Stopped:
            raise
        except (Exception, SystemExit) as e:
            trace = "".join(traceback.format_exception(type(e), e, e.__traceback__))
            if isinstance(e, KeyError) and re.search(r'pump\.py", line \d+, in answer', trace):
                said = self.nothing_called(str(e.args[0]))
            else:
                said = errors.crash(self.folder, when, self.short(e), trace)
            raise Stopped(dict(said, say=said["say"] + (" That's in year %d." % year if year > 1 else "")))

    def nothing_called(self, word):
        """Somebody asked get for something the game doesn't have."""
        name, line = errors.line_with(self.folder, word) or (errors.files(self.folder)[0], None)
        return errors.problem(self.folder, name, line, "asks get for %s, and the game has nothing called that.%s" % (word, errors.meant(word, self.pump.FRESH_RUN)))

    def visit(self, key, year=1, flags=None, pick=0, stars=3):
        """One talk, as everything that happened in it. The words it writes down go into `flags`."""
        flags = [] if flags is None else flags
        engine = self.pump.answering(year=year, flags=flags, stars=stars, rank=dict(self.pump.FRESH_RUN["rank"], taken=year - 1))

        def answer(intent):
            kind = intent["kind"]
            if kind == "set_flag" and intent.get("flag") not in flags:
                flags.append(intent.get("flag"))
            if kind == "choose":
                return min(pick, max(0, len(intent.get("options") or ()) - 1))
            return engine(intent)
        random.seed(5)
        return self.careful(key, year, lambda: self.pump.run(key, answer))

    def games(self, year=1):
        """Every game somebody on the island starts, as (who starts it, the game)."""
        if year in self.started:
            return self.started[year]
        found = self.started[year] = []
        for key in self.keys:
            for pick in range(3):
                for intent in self.visit(key, year, pick=pick):
                    if intent["kind"] == "minigame" and type(intent["game"]) not in [type(g) for _, g in found]:
                        found.append((key, intent["game"]))
        return found

    def game(self, year=1):
        """Their game in that school year."""
        if not self.games(year):
            raise Missing("There's no game yet, so the keeper comes first.")
        return self.games(year)[0][1]

    def fresh(self, game, seed=1):
        """The same game from the beginning."""
        def begin():
            random.seed(seed)
            return self.pump.begin(type(game)(game.level, **game.settings))
        return self.careful("start", game.level, begin)


def words(seen):
    """What somebody read in a talk."""
    return [(i.get("who"), i.get("text") or i.get("prompt"), tuple(i.get("options") or ())) for i in seen if i["kind"] in ("say", "choose")]


# ---- one night with a pretend player ------------------------------------------------------------------

class Seen:
    """Something on the water: what it was called when it came, where that was, where it is now and if it's gone."""

    def __init__(self, actor, at):
        self.actor, self.first, self.since, self.until, self.gone = actor, actor.picture, at, at, False
        self.start = self.at = (actor.x, actor.y)
        # the last place it was at for a while, and since when
        self.place, self.there = self.at, at

    @property
    def from_the_edge(self):
        x, y = self.start
        return x <= 14 or x >= 626 or y <= 14 or y >= 296

    @property
    def is_a_ship(self):
        return bool(self.first) and self.first not in NOT_A_SHIP and self.actor.on is None

    def moved(self):
        return far(self.start, self.at) > 12


def far(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


class Night:
    """A game with a pretend player in it, and everything that happened on the water."""

    def __init__(self, isle, year, player, seconds, until=None, seed=1, by_eye=False, score=0):
        self.isle, self.by_eye, self.on, self.held = isle, by_eye, None, None
        self.game = game = isle.fresh(isle.game(year), seed)
        # when something went right or wrong, everything that was on the water, and what's there now
        self.rights, self.wrongs, self.seen, self.now = [], [], [], {}
        # somebody who loses every ship has to get to the end too
        game.lives = game.lives and 99
        game.score = score
        good, bad, sound = game.good, game.bad, game.sound

        def right(*a, **k):
            self.rights.append(game.time)
            return good(*a, **k)

        def wrong(*a, **k):
            self.wrongs.append(game.time)
            return bad(*a, **k)

        def heard(name, at=None):
            if name == "wrong":
                self.wrongs.append(game.time)
            return sound(name, at)
        game.good, game.bad, game.sound = right, wrong, heard
        isle.careful("start", game.level, lambda: self.go(player, seconds, until))

    def go(self, player, seconds, until):
        game = self.game
        self.look()
        for n in range(int(seconds * 60)):
            if game.over or until and until(self):
                return
            lives, score = game.lives or 0, game.score
            says = dict({"h": (), "m": (0, 0), "p": None, "e": []}, **(player(self, n) or {}))
            self.isle.minigame._step(game, dict(says, n=1))
            if (game.lives or 0) < lives or game.score < score:
                self.wrongs.append(game.time)
            elif game.score > score:
                self.rights.append(game.time)
            self.look()

    def look(self):
        here = {a._id: a for a in self.game._all}
        for i, actor in here.items():
            was = self.now.get(i)
            # one that jumps back to the edge is a new ship
            if not was or far(was.at, (actor.x, actor.y)) > 100:
                if was:
                    was.gone = True
                was = self.now[i] = Seen(actor, self.game.time)
                self.seen.append(was)
            was.first = was.first or actor.picture
            if not was.gone:
                was.at, was.until = (actor.x, actor.y), self.game.time
                if far(was.at, was.place) > 4:
                    was.place, was.there = was.at, self.game.time
                was.gone = actor.picture == "wreck" != was.first
        for i, was in self.now.items():
            was.gone = was.gone or i not in here

    @property
    def light(self):
        """What somebody holds, and it stays the same one until it's gone."""
        if self.held not in self.game._all:
            there = lights(self.game)
            self.held = next((a for a in there if a._id == self.isle.holds), there[0] if there else None)
        return self.held

    def ships(self, picture=None):
        """Everything that came in from an edge, in the order it came."""
        came = [s for s in self.seen if s.is_a_ship and s.from_the_edge]
        # a bird that flies over the water isn't one, when the ships are called ship
        came = [s for s in came if "ship" in s.first or s.first in SHIPS] or came
        return [s for s in came if picture is None or s.first == picture]

    def home(self, picture=None):
        """The ones that got to the harbor and are gone."""
        return [s for s in self.ships(picture) if s.gone and at_home(s)]

    def ended(self, ship, times):
        """If one of these times is when that ship was gone."""
        return any(abs(ship.until - at) < 0.5 for at in times)

    def rocks(self):
        return [a for a in self.game._all if a.picture == "rock"]

    def hold(self, x, y):
        """Moves the light over there, with whatever theirs listens to."""
        light, says = self.light, {}
        if not light:
            return says
        # a light with a picture hangs over its x and y, so a second try looks at the middle of it and of the ship
        up = (middle(light)[1] - light.y) + 18 if self.by_eye else 0
        if "mouse" in self.isle.by:
            says["p"] = (x, y - up, False)
        if "arrows" in self.isle.by:
            dx, dy = x - light.x, y - up - light.y
            across, down = (dx > 6) - (dx < -6), (dy > 6) - (dy < -6)
            says["m"] = (across, down)
            says["h"] = [k for k, on in (("left", across < 0), ("right", across > 0), ("up", down < 0), ("down", down > 0)) if on]
        return says


def middle(actor):
    """The middle of its picture, because x and y are where its feet are. A light without a picture is right there."""
    return actor.x, actor.y - actor.z - (size(actor.picture)[1] / 2 * actor.scale if actor.picture else 0)


def lights(game):
    """Everything that can be the light somebody holds. What's called light comes first, and then what shines the farthest."""
    there = [a for a in game._all if a.picture == "light" or a.shines and a.picture not in SHIPS + NOT_A_SHIP]
    return sorted(there, key=lambda a: (a.picture != "light", -a.shines))


def still(night, n):
    """Doesn't touch anything."""


def away(night, n):
    """Keeps the light where the ships aren't."""
    if n % 20 == 0:
        ships = [s.at for s in night.ships() if not s.gone]
        night.on = max([(320, 6), (24, 24), (616, 24), (24, 290), (616, 290)], key=lambda at: min([far(at, ship) for ship in ships] or [0]))
    return night.hold(*night.on)


def follows(picture=None):
    """Goes to one ship and stays with it until it's home or on the rocks."""
    def player(night, n):
        if night.on is None or night.on.gone:
            out = [s for s in night.ships(picture) if not s.gone and (picture or s.first != "pirate")]
            night.on = out[0] if out else None
        return night.hold(*night.on.at) if night.on else night.hold(320, 150)
    return player


# ---- what's missing in every one of them ---------------------------------------------------------------

def plain(text):
    return re.sub(r"\W+", " ", str(text)).strip().lower()


def texts(folder):
    """Everything that's in quotes in an island."""
    return {plain(n.value) for tree in errors.trees(folder).values() for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)}


def not_theirs(folder):
    """What people say in the finished one and in the examples, because that's not anybody's own."""
    folders = [f for f in others(folder) if f == FINISHED] + [os.path.join(REPO, "examples", name) for name in os.listdir(os.path.join(REPO, "examples"))]
    return set().union({plain(n.value) for n in ast.walk(ast.parse(FIRST_LINES)) if isinstance(n, ast.Constant)}, *(texts(f) for f in folders))


def near(isle, spot):
    """Everybody of theirs who stands near a spot, with the nearest one first."""
    return [name for gone, name in sorted((far(at, SPOTS[spot]), name) for name, at in isle.people.items() if at) if gone < 75]


def talkers(isle, spot):
    """The ones of them who have something to say."""
    return [name for name in near(isle, spot) if name in isle.hosts]


def the_sailor(isle):
    if not isle.known or not "".join(errors.read(os.path.join(isle.folder, f)) for f in errors.files(isle.folder)).strip():
        raise Missing("island.py is still empty. Look at the first example, and then type the sailor in there and save the file.")
    if not isle.people:
        raise Missing("There's nobody on your island yet. Write person at the very left of island.py, with a name, a picture and where he stands.")
    theirs = [n for n in talkers(isle, "dock") if "talk:" + n in isle.own]
    if theirs:
        return theirs[0]
    here = near(isle, "dock")
    if not here:
        name, at = next(iter(isle.people.items()))
        if not at:
            raise Missing("Nobody stands near the dock, because %s walks around. Take walks out and write at=(%d, %d) instead." % ((name,) + BY_THE_DOCK))
        raise Missing("Nobody stands near the dock. You put %s at %d and %d, and the dock is at %d and %d." % ((name, at[0], at[1]) + SPOTS["dock"]))
    slip = next((h for h in isle.hosts if h not in isle.people and errors.closest(h, here)), None)
    if slip:
        raise Missing("You call them %s in one place and %s in the other. Write the same name in person and in @on_talk." % (errors.closest(slip, here), slip))
    raise Missing('Nothing happens when you talk to %s yet. Write @on_talk("%s"), and a function with a say in it right under that.' % (here[0], here[0]))


def sailor_talks(isle):
    name = the_sailor(isle)
    said = [i for i in isle.visit("talk:" + name) if i["kind"] == "say"]
    if not said:
        raise Missing('%s doesn\'t say anything yet. Put a yield say in the function under @on_talk("%s").' % (name, name))
    if not [i for i in said if i.get("who")]:
        raise Missing('Nobody can see who is talking. Put a comma and who="%s" after the words in say.' % name)
    names = list(isle.people) + list(SPOTS) + ["thor"]
    for i in said:
        if i.get("who") and i["who"] not in names and errors.closest(str(i["who"]), names):
            raise Missing('say has who="%s", and the name is %s everywhere else. Write it the same way.' % (i["who"], errors.closest(str(i["who"]), names)))
    known = not_theirs(isle.folder)
    if all(plain(i["text"]) in known for i in said):
        raise Missing("He's there, and now change what %s says to something of your own." % name)


def sailor_asks(isle):
    key = "talk:" + the_sailor(isle)
    asked = [i for i in isle.visit(key) if i["kind"] == "choose"]
    if not asked:
        raise Missing("The sailor doesn't ask you anything yet. Put a choose with two buttons in his function.")
    if isinstance(asked[0].get("options"), str):
        raise Missing('choose needs its buttons in square brackets. Write them like choose(["one", "two"]).')
    if len(asked[0].get("options") or ()) < 2:
        raise Missing("There's only one button. Put a second one in the square brackets, with a comma in between.")
    first, second = [words(isle.visit(key, pick=pick)) for pick in (0, 1)]
    if first == second:
        raise Missing("He says the same thing no matter which button you press. Ask with if whether it was 0, and let him say something else in the else.")


def keeper_opens_it(isle):
    found = isle.games()
    if not found:
        classes = errors.games(isle.folder)
        if classes:
            raise Missing("Nobody starts your game yet. Import %s in island.py, and write island at the very end of it with game=%s in its brackets." % ((classes[0][1].name,) * 2))
        raise Missing("There's no game yet. Write class, a name that you like and (Game): in lighthouse.py, and give it a title.")
    key, game = found[0]
    who = key[5:] if key.startswith("talk:") else ""
    if who and who not in list(SPOTS) + list(isle.people):
        raise Stopped(errors.no_spot(isle.folder, who, list(SPOTS) + list(isle.people)))
    if who not in talkers(isle, "host"):
        here = [n for n in near(isle, "host") if n not in talkers(isle, "dock")]
        if here:
            raise Missing('Your game doesn\'t start when you talk to %s in front of the lighthouse. Write host="%s" in the brackets of island, because that\'s the name you wrote in person.' % (here[0], here[0]))
        raise Missing("Nobody in front of the lighthouse opens your game. Put the keeper at about %d and %d with person, and write her name after host= in island." % SPOTS["host"])
    isle.fresh(game)
    if game.title == isle.minigame.Game.title:
        raise Missing("Your game has no name yet. Write title = and the name in quotes, right under the line with class.")
    if not game.how:
        raise Missing("The sign doesn't say how to play it. Write how = and one sentence in quotes under the title.")
    said = [i["text"] for i in isle.visit(key) if i["kind"] == "say"]
    if not said:
        raise Missing("The keeper doesn't ask for help before the game starts. Put hello= in the brackets of island, with a list of what she says.")
    if plain(said[0]) in not_theirs(isle.folder):
        raise Missing("The keeper says somebody else's words, so change them in hello=.")
    fresh = isle.fresh(game)
    if fresh.clock and fresh.clock > 300:
        raise Missing("Your game goes on for %d seconds, and nobody plays that long. Write a smaller number after clock." % fresh.clock)
    if not Night(isle, 1, still, (fresh.clock or 90) + 5).game.over:
        raise Missing("Your game never ends. Write clock = 90 under the title, and it's over after a minute and a half.")
    if fresh.goals is isle.minigame.Game.goals:
        raise Missing("You didn't say yet how many points a star is. Write goals = with three numbers in brackets under clock.")
    if fresh.goals and not isinstance(fresh.goals[0], str) and list(fresh.goals) != sorted(set(fresh.goals)):
        raise Missing("The numbers in goals have to get bigger, because the first one is for one star and the last one is for three.")


def light_moves(isle):
    game = isle.fresh(isle.game())
    if not game.scene and not game.backs:
        raise Missing('Your game has no place yet, so everything is green. Write scene = "stage" under how, and it\'s the water in front of the lighthouse.')
    there = lights(game)
    if not there and game.darkness:
        raise Missing("It's dark now, and nothing in your game shines. %s" % (
            "Make an Actor in start that shines." if "start" in methods(game) else "Write def start(self): under darkness, and make an Actor in there that shines."))
    if not there:
        raise Missing("There's no light in your game yet. Write darkness = 0.9 under scene, so it gets dark, and make an Actor that shines in start.")
    ids = [a._id for a in there]
    works, across, gone = [], False, True
    for by in ("mouse", "arrows"):
        isle.by, isle.holds = (by,), ids[0]
        ends = []
        for way in (1, -1):
            to = min(600, max(40, there[0].x + 180 * way)), min(270, max(30, there[0].y + 70 * way))
            ends.append({a._id: (a.x, a.y) for a in Night(isle, 1, lambda night, n: night.hold(*to), 4).game._all})
        for i in ids:
            if i in ends[0] and i in ends[1]:
                # it can hang a little over the mouse or under it, but it has to be somewhere else when the mouse is
                right, down = ends[0][i][0] - ends[1][i][0], ends[0][i][1] - ends[1][i][1]
                across, gone = across or right > 100, False
                if right > 100 and down > 30:
                    works.append((by, i))
                    break
    if works:
        isle.by, isle.holds = tuple(by for by, _ in works), works[0][1]
        return
    isle.by, isle.holds = ("mouse", "arrows"), None
    if gone:
        raise Missing("The light is there at the start, and then it's gone.")
    if across:
        raise Missing("The light only goes left and right. Let it go up and down too.")
    if "update" not in methods(game):
        raise Missing("The light doesn't move yet. Write def update(self, dt): in your game, and move the light in there to where self.mouse is.")
    name = next((name for name, a in vars(game).items() if a is there[0]), "light")
    raise Missing("I moved the mouse and pressed the arrow keys, and the light stayed where it is. In update, write self.%s.x = self.mouse[0], and the same with y and self.mouse[1]." % name)


def ships_come(isle):
    night = Night(isle, 1, still, 45, until=lambda night: len([s for s in night.ships() if s.moved()]) >= 4 and sides(night) > 1)
    ships = night.ships()
    if not ships:
        others = [s for s in night.seen if s.is_a_ship and s.since > 0.1]
        if others:
            raise Missing("Your ships start in the middle of the water, at %d and %d. Let them come in from the edge, where x is 0 or 640." % others[0].start)
        if [s for s in night.seen if s.is_a_ship]:
            raise Missing("Your ships are there right from the start. Make a function that puts one at the edge, where x is 0 or 640, and run it again and again with self.every.")
        if "every(" in isle.code and any(isinstance(n, ast.Call) and errors.called(n) == "Actor" and n.args and isinstance(n.args[0], ast.Constant) and n.args[0].value in SHIPS
                                         for tree in errors.trees(isle.folder).values() for n in ast.walk(tree)):
            raise Missing("Your ships are gone again right after they come in. Look at every remove in update, and at the if over it.")
        raise Missing("No ship comes in yet. Make a function that puts an Actor with the picture ship at the edge, where x is 0 or 640, and run it again and again with self.every.")
    moved = [s for s in ships if s.moved()]
    if not moved and any(s.moved() for s in Night(isle, 1, follows(), 20, until=lambda night: any(s.moved() for s in night.ships())).ships()):
        # at number 6 they only sail when the light is on them, and number 7 is for the ones in the dark
        moved = ships
    if not moved:
        raise Missing("There are ships at the edge, but they stay there. In update, go through all of them with for and move each one.")
    if len(ships) < 4:
        raise Missing("Only %s came in the first 45 seconds. Use self.every, so new ones come until the game is over." % ("one ship" if len(ships) == 1 else "%d ships" % len(ships)))
    if len(moved) < 4:
        raise Missing("Only the first few ships move. In update, go through all of them with for and move each one.")
    if sides(night) < 2:
        raise Missing("All of your ships come from the same side. Use random.choice, so some of them come from the other one.")


def sides(night):
    return len({s.start[0] < 320 for s in night.ships()})


def light_brings_home(isle):
    water_first(isle)
    stays = unpaid = None
    for by_eye in (False, True):
        for seed in (1, 2, 3):
            night = Night(isle, 1, follows(), 30, until=lambda night: night.home() and night.game.time > night.home()[0].until + 0.5, seed=seed, by_eye=by_eye)
            if [s for s in night.home() if night.ended(s, night.rights)]:
                dark = Night(isle, 1, away, 25, seed=seed)
                if [s for s in dark.home() if dark.ended(s, dark.rights)]:
                    raise Missing("Ships get home in the dark too. Ask with if and near whether the light is on them.")
                return
            unpaid = unpaid or night.home()
            stays = stays or [s for s in night.ships() if not s.gone and far(s.at, HARBOR) < 20]
    if unpaid:
        raise Missing("A ship gets to the harbor, but there are no points for it. Use self.good there.")
    if stays:
        raise Missing("A ship gets to the harbor and stays there. toward is True when it's there, so take it off the screen with remove then, and out of your list.")
    raise Missing("I held the light on a ship for a long time, and it didn't get to the harbor. In update, ask with if and near whether the ship is in the light, and let it go toward %d and %d then." % HARBOR)


def water_first(isle):
    """Nobody can say anything about a ship in the light when there's no light or no ship."""
    night = Night(isle, 1, still, 12)
    if not night.light or not night.ships():
        raise Missing("There %s first." % ("has to be a light" if not night.light else "have to be ships that come in from the edge"))


def at_home(ship):
    return far(ship.at, HARBOR) < 60


def dark_takes_them(isle):
    water_first(isle)
    night = Night(isle, 1, away, 35, until=lambda night: night.wrongs and on_the_rocks(night))
    if not night.rocks():
        raise Missing("There are no rocks in your game yet. Put a few Actors with the picture rock in start.")
    if on_the_rocks(night) and night.wrongs:
        if len(night.wrongs) > 20:
            raise Missing("A ship on the rocks is a mistake again and again, because it stays there. Take it out of your list after self.bad, the same way as in the harbor.")
        return
    if on_the_rocks(night):
        raise Missing("A ship gets to the rocks, and nothing happens. Use self.bad there, so everybody sees that something went wrong.")
    if night.wrongs:
        raise Missing("Something goes wrong for the ships in the dark, but they don't end up on the rocks. Let them go toward one of the rocks.")
    if [s for s in night.ships() if s.moved()] and not night.home():
        raise Missing("Your ships move in the dark, but none of them got to a rock in 35 seconds. Let every ship pick its rock when it comes in and remember it, because with a new one in every update it never gets there.")
    raise Missing("I kept the light away from the ships, and none of them got to the rocks. Put an else in update, and let a ship in the dark go toward one of the rocks.")


def on_the_rocks(night):
    """The ones that are gone at a rock or stay there, because the others only sail past it."""
    rocks = [(rock.x, rock.y) for rock in night.rocks()]
    return [s for s in night.ships() if (s.gone or s.until - s.there > 1) and any(far(s.at, rock) < 30 for rock in rocks)]


def own_rule(isle):
    rule = getattr(type(isle.game()), "my_rule", None)
    if rule is None:
        raise Missing("Now comes the one that only you have. Think of a rule, put it in your game, and write it down as my_rule = and one sentence in quotes under the title.")
    if not isinstance(rule, str) or len(plain(rule).split()) < 4:
        raise Missing("Write my_rule as a whole sentence, so somebody who has never played your game knows what's different in it.")
    for folder in others(isle.folder):
        if plain(rule) == plain(rule_of(folder) or ""):
            raise Missing("%s has the same rule already, so you need another one." % ("The finished one" if folder == FINISHED else os.path.basename(folder)))


def rule_of(folder):
    """The sentence after my_rule in somebody's game."""
    return next((n.value.value for tree in errors.trees(folder).values() for n in ast.walk(tree)
                 if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant) and [t.id for t in n.targets if isinstance(t, ast.Name)] == ["my_rule"]), None)


LOOKS = (sailor_talks, sailor_asks, keeper_opens_it, light_moves, ships_come, light_brings_home, dark_takes_them, own_rule)


# ---- the mistakes that are nearly always why ------------------------------------------------------

def code_of(folder):
    """All of their code without the comments and without what's in quotes."""
    out = []
    for tree in errors.trees(folder).values():
        for n in ast.walk(tree):
            if isinstance(n, ast.Constant) and isinstance(n.value, str):
                n.value = ""
        out.append(ast.unparse(tree))
    return "\n".join(out)


def methods(game):
    """What their class can do, without what every game can."""
    return {n for home in type(game).__mro__ if home.__module__ != "minigame" for n in vars(home) if callable(getattr(home, n, None))}


def used_names(folder):
    """Every name that's used somewhere, so what isn't in here never runs."""
    out = set()
    for tree in errors.trees(folder).values():
        for n in ast.walk(tree):
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
                out.add(n.id)
            elif isinstance(n, ast.Attribute):
                out.add(n.attr)
            elif isinstance(n, ast.ImportFrom):
                out |= {a.name for a in n.names}
    return out


# everything from the light on happens in the game
GAME = tuple(range(IN_THE_GAME, len(THINGS)))
# which of the eight a function belongs to that never runs
RUNS_FOR = {"start": GAME, "update": (3, 4, 5, 6), "time_up": (2,), "click": GAME, "press": GAME, "play": GAME, "demo": ()}


def slipped(folder):
    """Mistakes nobody says anything about, as (which of the eight they matter for, the mistake)."""
    used = used_names(folder)
    for name, tree in errors.trees(folder).items():
        over = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
        vines = {a.asname or a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module == "vine" for a in n.names}
        picks = {t.id for n in ast.walk(tree) if isinstance(n, ast.Assign) and isinstance(n.value, ast.Yield) and isinstance(n.value.value, ast.Call)
                 and errors.called(n.value.value) == "choose" for t in n.targets if isinstance(t, ast.Name)}

        def tell(which, node, rest):
            return which, errors.problem(folder, name, node.lineno, rest)
        for n in ast.walk(tree):
            if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Name) and n.value.func.id in vines:
                yield tell((0, 1), n, "has %s without yield in front, so it does nothing." % n.value.func.id)
            if isinstance(n, ast.Compare) and isinstance(n.left, ast.Name) and isinstance(n.comparators[0], ast.Constant) and isinstance(n.comparators[0].value, str) and n.left.id in picks:
                yield tell((1,), n, "looks for the words on a button, but %s is a number. Write %s == 0 for the first button." % (n.left.id, n.left.id))
            if isinstance(n, ast.Expr) and isinstance(n.value, (ast.Attribute, ast.Name)):
                yield tell(tuple(range(len(THINGS))), n, "has %s with nothing after it, so it doesn't do anything. It needs its brackets." % ast.unparse(n.value))
            if isinstance(n, ast.ClassDef):
                # a list that never gets anything, and a loop through it that never does anything then
                empty = {errors.on_self(t): None for part in ast.walk(n) if isinstance(part, ast.Assign) and isinstance(part.value, ast.List) and not part.value.elts for t in part.targets}
                full = {errors.on_self(part.func.value) for part in ast.walk(n) if isinstance(part, ast.Call) and isinstance(part.func, ast.Attribute) and part.func.attr in ("append", "insert", "extend")}
                full |= {errors.on_self(t) for part in ast.walk(n) if isinstance(part, ast.Assign) and not (isinstance(part.value, ast.List) and not part.value.elts) for t in part.targets}
                full |= {errors.on_self(part.target) for part in ast.walk(n) if isinstance(part, ast.AugAssign)}
                for part in ast.walk(n):
                    # list(self.ships) and self.ships[:] are the same list
                    word = next((w for w in map(errors.on_self, ast.walk(part.iter)) if w), "") if isinstance(part, ast.For) else ""
                    if word in empty and word not in full:
                        one = part.target.elts[-1] if isinstance(part.target, ast.Tuple) else part.target
                        yield tell(GAME, part, "goes through self.%s, and nothing ever gets put in there. Write self.%s.append(%s) where you make one." % (word, word, ast.unparse(one)))
                names = [part.name for part in n.body if isinstance(part, ast.FunctionDef)]
                for part in n.body:
                    if isinstance(part, ast.FunctionDef) and names.count(part.name) > 1:
                        yield tell(GAME, part, "makes %s, and there's another %s in your game. Only the last one counts, so put both into one." % (part.name, part.name))
                        break
                    word = part.targets[0].id if isinstance(part, ast.Assign) and isinstance(part.targets[0], ast.Name) else ""
                    near = errors.closest(word, errors.of_a_game(), 0.75) if word and word not in errors.of_a_game() | used | {"my_rule"} else ""
                    if near:
                        yield tell((2,) + GAME, part, "makes %s, and every game calls that %s. Write it the same way." % (word, near))
                    if word and errors.closest(word, ["my_rule"], 0.7) and word != "my_rule":
                        yield tell((len(THINGS) - 1,), part, "makes %s, and the check looks for my_rule. Write it the same way." % word)
            if isinstance(n, ast.Expr) and isinstance(n.value, ast.BinOp) and isinstance(n.value.left, (ast.Attribute, ast.Name)):
                left = ast.unparse(n.value.left)
                yield tell(GAME, n, "works out a new number and then forgets it. Write %s = %s." % (left, ast.unparse(n.value)))
            if isinstance(n, ast.Call) and errors.called(n) in ("every", "after") and len(n.args) > 1 and isinstance(n.args[1], ast.Call):
                yield tell(GAME, n, "runs %s right away, because of the brackets after it. Write only its name in there, without them." % errors.called(n.args[1]))
            if not isinstance(n, ast.FunctionDef) or n.decorator_list:
                continue
            home, game = over.get(n), n.name in errors.ASKED
            if game and isinstance(home, ast.FunctionDef):
                yield tell(RUNS_FOR[n.name], n, "is a part of %s, because it starts too far to the right. Move it back until it lines up with def %s." % (home.name, home.name))
            elif game and isinstance(home, ast.Module) and [a.arg for a in n.args.args][:1] == ["self"]:
                yield tell(RUNS_FOR[n.name], n, "starts at the very left, so it isn't in your game. Move it and everything under it four spaces to the right.")
            elif isinstance(home, ast.ClassDef) and not game and n.name not in used and not n.name.startswith("__"):
                near = errors.closest(n.name, errors.ASKED, 0.7)
                yield tell(RUNS_FOR[near] if near else GAME, n, "makes %s, and nothing ever runs it.%s" % (n.name, " Did you mean %s?" % near if near else " Write self.%s() where it should happen, or put self.%s into self.every or self.after in start." % (n.name, n.name)))
            elif isinstance(home, ast.Module) and n.name not in used:
                if errors.yields(n):
                    yield tell((0, 1), n, 'makes %s, and nothing ever runs it. Write @on_talk with a name in its brackets on the line over it.' % n.name)
                else:
                    yield tell(GAME, n, "makes %s, and nothing ever runs it. Write %s() where it should happen." % (n.name, n.name))


# ---- copies ------------------------------------------------------------------------------------------

def others(folder):
    """The finished one, and everybody else's in first/."""
    home = os.path.join(REPO, "first")
    names = sorted(os.listdir(home)) if os.path.isdir(home) else ()
    here = [os.path.join(home, name) for name in names if os.path.isfile(os.path.join(home, name, "island.py"))]
    return [f for f in [FINISHED] + here if os.path.normcase(os.path.abspath(f)) != os.path.normcase(os.path.abspath(folder))]


_ours = set()


def our_names():
    """The names that everybody writes the same way, because they come from us or from Python."""
    if not _ours:
        for name in ("vine", "grape", "minigame"):
            with open(os.path.join(REPO, name + ".py"), encoding="utf-8") as f:
                for n in ast.walk(ast.parse(f.read())):
                    _ours.update(w for w in (getattr(n, "id", 0), getattr(n, "attr", 0), getattr(n, "name", 0), getattr(n, "arg", 0)) if isinstance(w, str))
        _ours.update(dir(random) + dir(__builtins__) if not isinstance(__builtins__, dict) else dir(random) + list(__builtins__))
    return _ours


class Even(ast.NodeTransformer):
    """Takes out what somebody would change in a copy, which is names, numbers and what people say."""

    def visit_Name(self, n):
        return ast.Name(n.id if n.id in our_names() else "_", n.ctx)

    def visit_Attribute(self, n):
        return ast.Attribute(self.visit(n.value), n.attr if n.attr in our_names() else "_", n.ctx)

    def visit_Constant(self, n):
        return n if n.value is None or isinstance(n.value, bool) else ast.Constant("" if isinstance(n.value, str) else 0)


def threes(folder):
    """Every three lines in a row of their code with all of that taken out, and it doesn't matter which function comes first."""
    out = []
    for tree in errors.trees(folder).values():
        for home in ast.walk(tree):
            if not isinstance(home, (ast.Module, ast.FunctionDef)):
                continue
            said = [even(n) for n in in_order(home) if not isinstance(n, (ast.Import, ast.ImportFrom, ast.ClassDef, ast.FunctionDef))]
            out += list(zip(said, said[1:], said[2:]))
    return out


def in_order(home):
    """What's in a function or a file from the top to the bottom, without what's in the functions inside of it."""
    for n in ast.iter_child_nodes(home):
        if isinstance(n, ast.stmt):
            yield n
        if not isinstance(n, (ast.FunctionDef, ast.expr)):
            yield from in_order(n)


def even(n):
    head = [n.test] if isinstance(n, (ast.If, ast.While)) else [n.target, n.iter] if isinstance(n, ast.For) else [n]
    return " ".join(ast.unparse(Even().visit(ast.parse(ast.unparse(part)))) for part in head)


# a copy with new names and new numbers in it has nearly all of them, and people who wrote their own share one or two
TOO_MANY = 0.5


def like(folder, other):
    """How much of their code is in somebody else's too, from 0 to 1."""
    mine, theirs = threes(folder), threes(other)
    same = 0
    for three in mine:
        if three in theirs:
            theirs.remove(three)
            same += 1
    # everybody's first few lines look the same
    return same / len(mine) if len(mine) >= 25 else 0


def copied(folder):
    """The sentence for somebody who didn't write it alone, or None."""
    most, who = max([(like(folder, other), other) for other in others(folder)] or [(0, None)])
    if most < TOO_MANY:
        return None
    return "Most of your code is the same as %s, so it doesn't count yet. Write those parts again by yourself, without looking." % (
        "the finished one's" if who == FINISHED else "the one from %s" % os.path.basename(who))


# ---- the answer ---------------------------------------------------------------------------------

def look(folder):
    """Which of the eight work, one sentence about the first one that doesn't, and one when it's a copy. None is for when something broke on the way there."""
    nothing = {"works": None, "say": None, "copied": None, "starts": None}
    before = errors.in_the_code(folder)
    if before:
        return dict(nothing, say=before[0])
    try:
        isle = Isle(folder)
    except Stopped as e:
        return dict(nothing, say=e.said)
    works, said = [], None
    for n, one in enumerate(LOOKS):
        try:
            one(isle)
            works.append(True)
        except (Missing, Stopped) as e:
            works.append(None if isinstance(e, Stopped) else False)
            if not said:
                slip = next((slip for which, slip in slipped(folder) if n in which), None)
                said = e.said if isinstance(e, Stopped) else slip or sentence(e)
    return {"works": works, "say": said, "copied": copied(folder), "starts": who_starts(isle)}


def who_starts(isle):
    """The name of the one you talk to for the game."""
    try:
        return next((key[5:] for key, _ in isle.games() if key.startswith("talk:")), None)
    except Stopped:
        return None


def sentence(text):
    return {"say": str(text), "code": "", "link": ""}


ENDLESS = 86


def give_up_after(seconds):
    """Ends this python when it has worked for that long."""
    def watch():
        while time.process_time() < seconds:
            time.sleep(0.25)
        os._exit(ENDLESS)
    threading.Thread(target=watch, daemon=True).start()


def check(folder, seconds=90):
    """The same with a python of its own, in case something in the island never ends. Only the seconds the computer
    really worked on it count, so a slow or a busy one doesn't call a finished island endless."""
    nothing = {"works": None, "say": None, "copied": None, "starts": None}
    try:
        got = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), folder, str(seconds)], cwd=REPO, capture_output=True,
                             text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=seconds * 10)
        if got.returncode == ENDLESS:
            raise subprocess.TimeoutExpired(got.args, seconds)
        return json.loads(got.stdout.strip().split("\n")[-1])
    except subprocess.TimeoutExpired:
        return dict(nothing, say=errors.crash(folder, "start", "never finished importing"))
    except ValueError:
        # the check itself broke, and that says nothing about the island
        return nothing


# ---- the words -------------------------------------------------------------------------------------

def since(works, before):
    """What works now. Where something broke it's the way it was before, because that's only a mistake and not a step back."""
    return [bool(was if one is None else one) for one, was in zip(works or [None] * len(THINGS), before or [False] * len(THINGS))]


def left(works):
    """The ones that don't work yet."""
    return [n for n in range(len(THINGS)) if not works or not works[n]]


def in_short(works):
    """The one line the game shows."""
    return "%d of %d work" % (len(THINGS) - len(left(works)), len(THINGS))


ALL_OF_IT = "All of it works, so type  hand in  now. The check can't know what your own rule does, so somebody from the club tries it out."


def missing(now):
    """What's next, as one sentence, or an empty string when there's nothing left."""
    undone, say = left(now["works"]), now["say"]
    if not undone:
        return now["copied"] or ""
    if say and say["link"]:
        return say["say"]
    return 'Next is number %d, "%s". %s' % (undone[0] + 1, THINGS[undone[0]].name, say["say"] if say else THINGS[undone[0]].what)


def news(was, now, at):
    """What the terminal says after somebody saved."""
    fresh = [n for n, one in enumerate(now["works"]) if one and not was["works"][n]] if was else []
    out = ["", "  %s, %s" % (at, in_short(now["works"]))] + ["  New: %s." % THINGS[n].name for n in fresh]
    if not (now["say"] and now["say"]["link"]):
        # a mistake in the code is in the terminal already, with a link to its line
        out.append("  " + (missing(now) or ALL_OF_IT + " If you want to put more in it, there are ideas at the end of %s." % PAGE))
    return "\n".join(out)


def listed(now, at):
    """All eight, with a word in front of the ones that work."""
    out = ["", "  %s, %s" % (at, in_short(now["works"])), ""]
    out += ["  %5s  %2d  %s" % ("works" if now["works"][n] else "", n + 1, thing.name) for n, thing in enumerate(THINGS)]
    return "\n".join(out + ["", "  " + (missing(now) or ALL_OF_IT), "", "  Type  list  and a number to read about one of them."])


def told(n):
    """One of them the way the terminal shows it."""
    thing = THINGS[n]
    out = ["  %d. %s" % (n + 1, thing.name), "", "  " + thing.what, "", "  You need %s." % thing.words]
    if thing.examples:
        out.append("  %s you how that goes." % shows(["examples/" + e for e in thing.examples]))
    if thing.code:
        out += [""] + ["      " + line for line in thing.code.rstrip().split("\n")]
    # the terminal shows the name of a page and not where it links to
    return re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", "\n".join(out + ["", "  " + thing.more] if thing.more else out)).replace("`", "")


def shows(names):
    return " and ".join(names) + (" shows" if len(names) == 1 else " show")


# ---- the page --------------------------------------------------------------------------------------

START = """# The lighthouse

Everybody in the club builds this island first, and after that you can make islands for the game. The map, the pictures and the sounds are done, and you write the code. So it's up to you who's on the island, what they say and how the game goes.

![The lighthouse with the keeper in front of it](%(up)sdocs/lighthouse.png)

The keeper needs somebody who holds the light at night, and that's the game you build.

![A ship in the light, on its way to the harbor](%(up)sdocs/lighthouse-game.png)

%(start)s

It stays like that until the end. You write something, save it and look at it in the game. In the corner of the game it says how much of your island works, like `3 of 8 work`, and the terminal says what's next.

When you mistype something, the game and the terminal both say which line it is and what's wrong with it, so look there first.

Every number on this page says what has to happen, which words you need for it and which example has them in it. An example is a small island that shows one thing. Type its name in the terminal, like `02-choice`, and the game plays it. Then open its file, change something in there and save it, so you see what a line does. Type `first` when you want to go back to your own island.

A few things are the same everywhere:

- On the island you write `yield` in front of a word like `say`, and your function waits there until that's over.
- In your game you write `self.` in front, like `self.every`, because `self` is your game. When you want one picture to do something, you write its name in front, like `ship.toward`.
- A line that starts with an @ goes right over a function and says when that function runs.

The check only looks at what happens in your game. So everybody on your island can have another name, and it doesn't matter how you write your code. But when most of it is the same as somebody else's, it doesn't count.

## The eight things"""

# how somebody gets to their own empty island, when the game is there already
HERE = """## How you start

1. Type `first` in the terminal where the game is running, or `.\\play first` when it isn't, and pick a nickname.
2. Two pages open in your browser. The one in front is the finished lighthouse, so play that one first.
3. The other page is your island, and nobody is on it yet. In VS Code you open the folder `first` on the left, then the one with your nickname in it, and then `island.py`. It's empty.
4. Type in the lines from number 1 and save the file with Ctrl and S. Now there's a sailor on your island, and you can go and talk to him."""

PLACE = """## Where everything is

This is the island. A name works in `@on_talk("bell")` and in `at="shed"`. A place without a name needs two numbers, how far right it is and how far down, like `at=(%(right)d, %(down)d)`.

![The island with the name and the numbers of every spot](%(up)sdocs/lighthouse-island.png)

This is the water your game is on. You get it with `scene = "stage"`. It's 640 wide and 300 tall, and the harbor is at 320 and 262.

![The water with its numbers and the harbor](%(up)sdocs/lighthouse-water.png)

These are the pictures, and the word under each one is its name in `Actor`. The eight things only need the first two, so take the others for your own rule.

![Every picture of the lighthouse with its name](%(up)sdocs/lighthouse-pictures.png)

The x and y of an `Actor` are where the middle of its bottom edge is. For a light without a picture they're the middle of the light. With `alpha=0.5` you can see through something. `layer="floor"` puts it under everything else and `layer="air"` over everything else, and with `layer="screen"` it's even over the dark.

The picture `light` is only for a night without `darkness`. It's %(wide)d wide and %(tall)d tall, and with `scale=4` it's four times as big. `z=-%(half)d` moves it down then, so its middle is where your mouse is.

Some sounds that fit are `bell`, `metal`, `wave`, `gull`, `splash` and `rope`, and they work with `yield sound` on the island and with `self.sound` in your game. Hover over a word in VS Code to read about everything it can do.

## What else you can put in

You don't need any of this for the eight things. Every one of these works the way it's written here, so type one in, save the file and look at what it does. One or two more people on the island are enough, because with ten of them nobody finds the keeper.

These go into `island.py`. For the last two you add `thing` to what you import from `grape`, and `lead_to` to what you import from `vine`:

```python
%(on_the_island)s```

These go into your game, for example at the end of `start`. `Ball` comes from `minigame`, the same as `Actor`:

```python
%(in_the_game)s```

%(words)s has all of them."""

# what somebody can put in for fun, and tests/test_first_steps.py runs every line of it
MORE_ON_THE_ISLAND = """# Somebody dances. "cheers", "jogs" and "chats" work too.
person("ana", "girl-curls", at="shed", does="dances")

# Somebody walks around the whole island.
person("kim", "boy-hoodie", walks="anywhere")

# Something stands on a spot.
thing("chest", at="wreck")

# Somebody walks ahead, and you follow him. This one goes into a function.
yield lead_to("ben", "bell")
"""
MORE_IN_THE_GAME = """# Big words across the middle.
self.banner("Here they come!")

# The screen shakes.
self.shake()

# Everything is slow for a second.
self.slow(1)

# Confetti. "stars", "smoke", "drops" and "sparks" work too.
self.burst("confetti", (320, 100))

# Something swims over there and stops. In the dark it has to shine, or nobody sees it.
self.whale = Actor("whale", 100, 250, shines=50)
self.whale.go_to(400, 200)

# A ball flies over there, and it takes a second and a half.
self.ball = Ball("ball", 100, 262, shines=30)
self.ball.send(500, 262, 1.5)
"""

# what somebody can build when the eight things work, as (what happens, what they need for it, the examples)
MORE = (
    ("The bell on the small rock rings when you press E next to it.", '`@on_talk("bell")` and `sound`', ("04-go-somewhere",)),
    ("When you talk to the sailor again, he still knows which button you pressed.", "`set_flag` and `get`", ("03-remember",)),
    ("The keeper says something else when it went well than when you didn't get a star.", "`after=` and `lost=` in `island`", ("skeleton",)),
    ("After half a minute fog comes in, and the light doesn't reach as far any more.", '`after`, `banner` and an `Actor` with the picture `fog`. Write `layer="screen", alpha=0.3` in its brackets, so you see it in the dark', ("15-more-and-more",)),
    ("From the second year on there are pirates with black sails, and they aren't allowed in the harbor. You play the second year with the 2 at the bottom left.", "`self.level` and `ship.picture`", ("13-four-years",)),
)
HARDER = (
    "Ships in the light sail around the rocks and never over them.",
    "Every ship is its own thing that knows what to do, so you make a second class with `class Ship(Actor):` and your `update` gets a lot shorter.",
    "The light uses oil and gets smaller all the time. Now and then a barrel floats by, and when the light is on it, you get some oil back.",
    "Ships don't sail through each other. When two of them get too close, the one behind waits.",
)

END = """## When you want more

The finished lighthouse can do a few more things than the eight, and yours can do them too:

%(more)s

These are harder, for people who know Python already:

%(harder)s

%(end)s"""

ALL_EIGHT = """## When all eight work

Type `hand in`. It plays your island in all four school years, and when nothing breaks, it opens a page on GitHub, which is where everybody in the club puts their code, and tells you what to press. The check runs there again, somebody from the club plays your lighthouse and tries your own rule, and everybody can play it from the link on that page.

After that you can make an island for the game. Pick a gray place on the ocean in MAPVIS and answer the questions about it, and when somebody from the club has said yes to your idea, type `new`."""


@functools.lru_cache(None)
def size(name):
    """How wide and how tall one of the pictures is. A gray box is always the same."""
    try:
        with open(os.path.join(FINISHED, "art", name + ".png"), "rb") as f:
            return struct.unpack(">II", f.read(24)[16:])
    except OSError:
        return 40, 36


def page(up="../", start=HERE, end=ALL_EIGHT):
    """first/README.md, with everything about the lighthouse in it. `up` is how you get from the page to the big folder."""
    wide, tall = size("light")

    def link(name):
        return "[examples/%s](%sexamples/%s/island.py)" % (name, up, name)
    out = [START % {"up": up, "start": start}]
    for n, thing in enumerate(THINGS):
        out += ["", "### %d. %s" % (n + 1, thing.name), "", thing.what, "", "You need %s.%s" % (
            thing.words, " %s you how that goes." % shows([link(e) for e in thing.examples]) if thing.examples else "")]
        out += ["", "```python", thing.code.rstrip(), "```"] if thing.code else []
        out += ["", thing.more] if thing.more else []
    out += ["", PLACE % {"right": BY_THE_DOCK[0], "down": BY_THE_DOCK[1], "wide": wide, "tall": tall, "half": tall * 4 // 2, "up": up,
                         "on_the_island": MORE_ON_THE_ISLAND, "in_the_game": MORE_IN_THE_GAME, "words": WORDS}]
    more = "\n".join("- %s You need %s. %s you how that goes." % (what, words, shows([link(e) for e in examples])) for what, words, examples in MORE)
    out += ["", END % {"more": more, "harder": "\n".join("- " + one for one in HARDER), "end": end}]
    return "\n".join(out).replace("](../", "](" + up) + "\n"


def draw():
    """docs/lighthouse-island.png with the name of every spot on it, docs/lighthouse-water.png with the numbers, and docs/lighthouse-pictures.png with everything that can be on the water."""
    from PIL import Image, ImageDraw, ImageFont
    font, big = ImageFont.load_default(15), 2

    def save(picture, put, name):
        out = picture.resize((picture.width * big, picture.height * big), Image.NEAREST)
        pen = ImageDraw.Draw(out)
        for text, x, y, anchor in put:
            pen.text((x * big, y * big), text, fill="#ffffff", stroke_width=3, stroke_fill="#14181f", font=font, anchor=anchor)
        out.save(os.path.join(REPO, "docs", name), optimize=True)

    at = os.path.join(FINISHED, "map")
    with open(os.path.join(at, "map.json"), encoding="utf-8") as f:
        spots = [(a["name"], a["x"], a["y"]) for a in json.load(f)["anchors"]]
    island = Image.open(os.path.join(at, "scene.png")).convert("RGBA")
    sea = Image.new("RGBA", island.size, "#2f6f86")
    sea.alpha_composite(island)
    pen = ImageDraw.Draw(sea)
    for _, x, y in spots:
        pen.ellipse((x - 2, y - 2, x + 2, y + 2), fill="#ffffff", outline="#14181f")
    # over the dot, or where there's nothing else in the way
    side = {"host": (6, 0, "lm"), "game": (-6, 0, "rm"), "the_board": (0, 9, "mm"), "dock": (0, 9, "mm")}
    save(sea, [("%s  %d, %d" % (name, x, y), x + side.get(name, (0,))[0], y + side.get(name, (0, -9))[1], side.get(name, (0, 0, "mm"))[2]) for name, x, y in spots], "lighthouse-island.png")

    stage = Image.open(os.path.join(FINISHED, "art", "stage.png")).convert("RGB")
    left, top = (stage.width - 640) // 2, (stage.height - 300) // 2
    water = stage.crop((left, top, left + 640, top + 300))
    pen = ImageDraw.Draw(water)
    for x in range(160, 640, 160):
        pen.line((x, 0, x, 300), fill="#4a6a86")
    for y in range(100, 300, 100):
        pen.line((0, y, 640, y), fill="#4a6a86")
    pen.ellipse((HARBOR[0] - 3, HARBOR[1] - 3, HARBOR[0] + 3, HARBOR[1] + 3), fill="#ffffff", outline="#14181f")
    save(water, [("0, 0", 4, 9, "lm"), ("640, 0", 636, 9, "rm"), ("0, 300", 4, 290, "lm"), ("640, 300", 636, 290, "rm")] + [("%d" % x, x, 9, "mm") for x in (160, 320, 480)]
         + [("%d" % y, 4, y, "lm") for y in (100, 200)] + [("the harbor is at %d, %d" % HARBOR, HARBOR[0], HARBOR[1] - 12, "mm")], "lighthouse-water.png")

    # one picture next to the other until the row is full, and all of a row stand on the same line
    art = {name[:-4]: Image.open(os.path.join(FINISHED, "art", name)).convert("RGBA") for name in sorted(os.listdir(os.path.join(FINISHED, "art"))) if name != "stage.png"}
    rows, wide = [[]], 640
    for name in sorted(art, key=lambda name: PICTURES.index(name)):
        room = max(art[name].width, int(font.getlength(name)) // big) + 14
        if sum(r for _, r in rows[-1]) + room > wide:
            rows.append([])
        rows[-1].append((name, room))
    tall = [max(art[name].height for name, _ in row) + 26 for row in rows]
    sheet, put, y = Image.new("RGBA", (wide, sum(tall)), "#1d4a5c"), [], 0
    for row, high in zip(rows, tall):
        x, gap, y = 0, (wide - sum(room for _, room in row)) // len(row), y + high
        for name, room in row:
            sheet.alpha_composite(art[name], (x + (gap + room - art[name].width) // 2, y - 18 - art[name].height))
            put.append((name, x + (gap + room) // 2, y - 9, "mm"))
            x += gap + room
    save(sheet, put, "lighthouse-pictures.png")


if __name__ == "__main__":
    if sys.argv[1:] == ["page"]:
        with open(os.path.join(REPO, *PAGE.split("/")), "w", encoding="utf-8", newline="\n") as f:
            f.write(page())
    elif sys.argv[1:] == ["pictures"]:
        draw()
    elif sys.argv[1:2] == ["done"]:
        here = os.path.abspath(sys.argv[2])
        now = check(here)
        print("%s: %s" % (errors.rel(here), missing(now) or "all eight things work. The rule nobody else has: %s" % rule_of(here)))
        sys.exit(1 if missing(now) else 0)
    else:
        if sys.argv[2:]:
            give_up_after(float(sys.argv[2]))
        print("\n" + json.dumps(look(os.path.abspath(sys.argv[1]))))
