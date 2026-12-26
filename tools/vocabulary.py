"""Writes docs/VOCABULARY.md and docs/pictures.png, so nobody has to keep them up to date by hand.

The game decides what the words are, in its file src/vine/intents.ts. This reads that
file, looks up the function with the same name in vine.py for each of them, and writes
the page. It stops when one of them is missing.

It needs a copy of the game, so members don't run this. Whoever changes the game does,
and commits what comes out.

    python tools/vocabulary.py                     the game in ../AdventureGame
    python tools/vocabulary.py C:\\path\\to\\it      somewhere else
    BLHS_GAME=... python tools/vocabulary.py       the same thing
"""
import ast
import glob
import json
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC = os.path.join(HERE, "docs", "VOCABULARY.md")
SHEET = os.path.join(HERE, "docs", "pictures.png")
INTENTS = os.path.join("src", "vine", "intents.ts")

# the stretch of intents.ts each list lives in
UNION = ("export type Intent =", "export type BeatDeclaration")
RUN_PATHS = ("export type RunPath =", "export type IntentResult")

# a comment has no words in it that anybody can use
COMMENT = re.compile(r"/\*.*?\*/", re.S)

# each heading starts at the word next to it and goes on until the next one, in the
# order the game has them, so a new word lands under the heading above it
HEADINGS = (
    ("say", "talking"),
    ("guide_to", "showing the player where to go"),
    ("pose", "how the player stands"),
    ("actor_move", "moving other people"),
    ("route", "paths and the camera"),
    ("wait", "waiting and sound"),
    ("movie", "what's on the screen"),
    ("play", "questions with a score"),
    ("show", "making things appear"),
    ("enter", "going somewhere else"),
    ("get", "what the game remembers"),
)

# the words that only take what's on a list, and what that list is called in the game
CHOICES = (
    ("view(shot)", "VIEW_SHOTS"),
    ("actor_move(pace=) and lead_to(pace=)", "PACES"),
)


def engine_dir(argv):
    if argv:
        return argv[0]
    return os.environ.get("BLHS_GAME") or os.path.join(os.path.dirname(HERE), "AdventureGame")


def _between(src, start, end):
    a = src.index(start)
    return COMMENT.sub("", src[a:src.index(end, a)])


def words(ts):
    """Every word the engine performs, in the order it lists them."""
    found = re.findall(r"kind: '([a-z_]+)'", _between(ts, *UNION))
    # you yield a game itself, so it isn't a word anybody types
    return [w for w in found if w != "minigame"]


def paths(ts):
    """Every path `get` can be asked for."""
    return re.findall(r"'([a-z_]+)'", _between(ts, *RUN_PATHS))


def panels(ts):
    """The panels `open` will draw."""
    m = re.search(r"kind: 'open'; ui: ([^;]+);", _between(ts, *UNION))
    return re.findall(r"'([a-z_]+)'", m.group(1)) if m else []


def listed(ts, name):
    """One of the engine's small exported lists, as its values."""
    m = re.search(r"export const %s[^=]*=\s*\[(.*?)\]" % name, ts, re.S)
    return re.findall(r"'([a-z_]+)'", m.group(1)) if m else []


def builders(py):
    """Every builder in vine.py: its name, its arguments, and its first line."""
    return {fn.name: {"args": ast.unparse(fn.args), "first": (ast.get_docstring(fn) or "").split("\n")[0]}
            for fn in ast.parse(py).body if isinstance(fn, ast.FunctionDef)}


def first_game():
    """The island from examples/08-click, which is the smallest one with a game on it."""
    with open(os.path.join(HERE, "examples", "08-click", "island.py"), encoding="utf-8") as f:
        return f.read().rstrip()


def small_games():
    """A line for each of the small games, with what's new in it."""
    out = []
    for path in sorted(glob.glob(os.path.join(HERE, "examples", "[0-9][0-9]-*", "island.py"))):
        with open(path, encoding="utf-8") as f:
            first = ast.get_docstring(ast.parse(f.read()))
        example, says = re.match(r"Example (\d+): (.*)", first).groups()
        if int(example) >= 8:
            out.append("- `%s`: %s" % (os.path.basename(os.path.dirname(path)), says))
    return "\n".join(out)


# the words a game uses, each with what goes in front of it
A_GAMES_WORDS = """\
## the words for a game

This is what you write at the top of your class, like in the example above:

%s

`clock`, `lives` and `goals` go there too. When one of these should be different in another school year,
write it like `clock = {1: 40, 3: 30}`, and then it's 30 from the third year on.

These functions go in your class, and the game runs them by itself when it's time for them:

%s

These are the things your game can do. They need `self.` in front:

%s

And these are the ones it can look up, or change:

%s

The last ones don't need anything in front, but they have to be behind the import in your first
lines, like `from minigame import Actor, Game, distance`:

%s

`crowd` is a whole stand full of people, and every one of them looks different. This one is three
rows in neon colors. x and y are the middle of the first row, where its feet are:

```python
self.fans = crowd("stand", rows=3, colors="neon", x=320, y=130, wide=600)
self.cheer(self.fans, 2)
self.fans.wave()
```

`"stand"` is people standing in rows, `"far"` is tiny ones for a big stadium, and `"hall"` is big ones
from behind along the bottom of the screen, like at a concert. They can wear `"panthers"`, `"teal"`,
`"black"`, `"white"`, `"neon"`, `"pink"`, `"purple"`, `"red"` or `"mixed"`, or colors of your own like
`"#ff8a1c #d8f53c"`. They jump by themselves when `self.good()` goes off.

Games can also have moving things in the background and a few more settings, and those are at the top
of `class Game` in `minigame.py`.

## the words for a picture in a game

An `Actor` is one picture in your game. You give it a name, and that name goes in front of these. When
it's called `self.bug`, you write `self.bug.toward(210, 160, 2)`:

%s

These are what it looks like. You can write them in the brackets when you make it, like
`Actor("bug", 210, 160, scale=2)`, or change them later, like `self.bug.scale = 2`:

%s

It also remembers what you write down on it yourself. After `self.bug.fast = 2` you can look at
`self.bug.fast` whenever you need it, and every other bug can have a number of its own.

These go on the screen like an `Actor` does, and everything from up there works for them too. They have
to be behind the import as well, and when you hover over one you see what else it can do:

%s"""


def for_a_game():
    """Everything in minigame.py that somebody can use, in tables."""
    with open(os.path.join(HERE, "minigame.py"), encoding="utf-8") as f:
        body = ast.parse(f.read()).body
    game, actor = [next(n for n in body if isinstance(n, ast.ClassDef) and n.name == name) for name in ("Game", "Actor")]

    def table(rows):
        return "\n".join(["| how you write it | what it does |", "|---|---|"] + ["| `%s` | %s |" % (how.strip(), re.sub(r"^(?:a(?= )|[a-z]{2,})", lambda m: m[0].capitalize(), " ".join(what.split()))) for how, what in rows])

    def works(functions, front=""):
        """The ones with something written down about them, without self, which nobody types in the brackets."""
        for fn in functions:
            if isinstance(fn, ast.FunctionDef) and not fn.name.startswith("_") and ast.get_docstring(fn):
                fn.args.args = [a for a in fn.args.args if a.arg != "self"]
                yield "%s%s(%s)" % (front, fn.name, ast.unparse(fn.args)), ast.get_docstring(fn).split("\n")[0]

    def written(of):
        """The lines at the top of a class that say what each word in it is, and the lines that go on belong to the one above."""
        text = ast.get_docstring(of).split("These make the place feel alive")[0]
        return re.findall(r"^((?:self\.)?\w+(?:\([^)]*\) *| {2,}))(.+(?:\n {6,}.+)*)", text, re.M)

    def others():
        """What else goes on the screen. A crowd has a function that makes it."""
        for kind in body:
            if isinstance(kind, ast.ClassDef) and [ast.unparse(b) for b in kind.bases] == ["Actor"] and kind.name != "Crowd":
                args = next(fn.args for fn in kind.body if isinstance(fn, ast.FunctionDef) and fn.name == "__init__")
                args.args = args.args[1:]
                yield "%s(%s)" % (kind.name, ast.unparse(args)), ast.get_docstring(kind).split("\n")[0]

    about = written(game)
    alone = [fn for fn in body if isinstance(fn, ast.FunctionDef) and fn.name in ("people", "crowd", "distance", "chance", "pick", "shuffled", "clamp")]
    return A_GAMES_WORDS % (
        table((how, what) for how, what in about if re.fullmatch(r"\w+ *", how)),
        table((how, what) for how, what in about if "(" in how),
        table((how, what) for how, what in works(game.body, "self.") if not what.startswith(("For demo", "Plays the game by itself"))),
        table((how, what) for how, what in about if how.startswith("self.")),
        table(works(alone)), table(works(actor.body)), table(written(actor)), table(others()))


def pictures():
    with open(os.path.join(HERE, "pictures.json"), encoding="utf-8") as f:
        return json.load(f)


# what isn't a word with yield in front of it, and is where most islands start
A_GAME = """\
## an island with a game on it

`island()` sets up everything around your game: the arrow to the host, the start sign, the stars
and all four school years. You write the game and what the host says, and this is all of it:

```python
%s
```

There are ten small games in `examples/`, and each one shows you something new:

%s

`examples/skeleton` is a bigger one with something else to say and a new rule in every school year.

`games/` has nine whole games that you can turn into your own, and each one is a different kind. The
[README](../README.md#from-an-idea-to-a-game) shows how somebody got from an idea to a game with them.

%s

## pictures, people and places

A game can use all of these by name, like `Actor("apple")`, `Actor("cook")` or `scene = "market"`:

![every picture with its name](pictures.png)

When you want a picture of your own, type `draw rocket` in the terminal where the game is running. A
page opens where you can draw it, and it's saved as `rocket.png` in a folder called `art` in your
island's folder. A png from another program works too when you put it in there. In your game it's
`Actor("rocket")`, and a big one works as a scene.

People and things can also do something, like throw a ball or open up. Write what it looks like under
`MOVES` in `paint.txt`, one line for each, and then it's one word in your game. Until somebody has
painted it, she hops and has the word over her head, so you can already play it:

```
MOVES
girl-braids, dribble: runs to the right and bounces a ball on the ground, again and again
girl-braids, shoot: jumps and throws the ball up with both hands
```

```python
%s
```

`person()` puts one of these people on a spot you made in MAPVIS, and then they can talk like the
host does:

```python
%s
```

`does` is for somebody who does something all day where they stand. It's `"cheers"`, `"dances"`,
`"jogs"` or `"chats"`, and that last one is with whoever is next to them. One or two people next to
the host are enough on most islands, because with ten of them nobody finds the host any more.

Somebody with `walks` in their brackets walks around all day. `"anywhere"` lets them go from one
thing on your island to the next, and the name of a line you drew in MAPVIS keeps them on that line.
They go around the player and around each other, and if they have an `@on_talk` they stop when the
player comes close. With `pace="run"` they run along their line:

```python
%s
```

`thing()` puts something on a spot, out of the pictures above or out of your own `art` folder. As
long as there's no picture yet, it's a gray box with its name on it. `hidden=True` keeps it out of
sight until your code shows it, and a ball with `rolls=True` rolls off when the player runs into it:

```python
%s
```

## a line with a date in it

`until()` has two lines in it, one for up to a day and one for after it, so nobody says something that's
over. It goes in the brackets of another word, and it's the only one that doesn't need a `yield`:

```python
yield say(until("2027-04-18", "The play is this Friday.", "Ask me about the next play."), who="host")
```

The [README](../README.md#a-line-with-a-date-in-it) shows how it goes in a list and in `island.json`."""
A_MOVE = """\
self.girl.play("dribble", again=True)             # goes on until she does something else
self.girl.play("shoot")                           # once, and then she stands there again
self.girl.play("shoot", at=7, do=self.let_go)     # let_go runs when the seventh picture comes
yield self.girl.play("shoot")                     # and this one waits until it's over"""
SOMEBODY = """\
from grape import on_talk, person
from vine import say

person("ana", "boy-hoodie", at="the_corner", label="A sophomore")


@on_talk("ana")
def ana():
    yield say("I'm in Spanish II this year.", who="ana")"""
WALKING = """\
person("girl-curls", walks="anywhere")
person("boy-letterman", walks="the_round")
person("boy-gray-jersey", walks="the_track", pace="run")"""
PUT = """\
from grape import on_talk, person, thing
from vine import say, show

person("girl-braids", at="the_stand", does="cheers")
thing("chest", at="by_the_tree", hidden=True)
thing("ball", at="the_field", rolls=True)


@on_talk("girl-braids")
def fan():
    yield say("Somebody left a chest over there!", who="girl-braids")
    yield show("chest")"""


def render(ts, py):
    """The whole document, as one string."""
    engine = words(ts)
    built = builders(py)

    missing = [w for w in engine if w not in built]
    if missing:
        raise SystemExit("vine.py has no function for %s. Run python tools/sync.py" % ", ".join(missing))
    if engine[0] != HEADINGS[0][0]:
        raise SystemExit("The first word is %r now and not %r, so fix HEADINGS in tools/vocabulary.py."
                         % (engine[0], HEADINGS[0][0]))

    heads = dict(HEADINGS)
    out = [
        "# The words",
        "",
        "These are the %d things your island can tell the game to do. They only happen when there's a" % len(engine),
        "`yield` in front of them, and when you forget it, play.py shows you which line it is.",
        "",
        "Where it says `anchor`, `at` or `to`, you write the name of a spot on your map. The CS Club room",
        "has `host`, `the_desk`, `trophies` and `the_lab`, and on your own map they're the names you gave",
        "them in MAPVIS.",
        "",
        "Hover over a word in VS Code to see what goes in its brackets, with a line you can copy.",
        "",
        "If you're building the lighthouse, [first/README.md](../first/README.md) says which of these words you need",
        "for what, so you don't have to read all of this first.",
        "",
        A_GAME % (first_game(), small_games(), for_a_game(), A_MOVE, SOMEBODY, WALKING, PUT),
    ]
    for word in engine:
        if word in heads:
            out += ["", "## %s" % heads[word], "",
                    "| word | how you write it | what it does |", "|---|---|---|"]
        b = built[word]
        out.append("| `%s` | `%s(%s)` | %s |"
                   % (word, word, b["args"], b["first"] or "see vine.py"))

    out += ["", "## words that only take what's on their list", ""]
    for where, const in CHOICES:
        out.append("- `%s`: %s" % (where, ", ".join("`%s`" % v for v in listed(ts, const))))
    out.append("- `open(ui)`: %s" % ", ".join("`%s`" % v for v in panels(ts)))
    out.append("- `get(path)`: %s" % ", ".join("`%s`" % v for v in paths(ts)))
    out.append("")
    return "\n".join(out)


def names_on(sheet):
    """Every name on docs/pictures.png, which are also written inside of the file where nobody sees them."""
    with open(sheet, "rb") as f:
        raw = f.read()
    at = 8
    while at < len(raw):
        size, kind = struct.unpack(">I4s", raw[at:at + 8])
        if kind == b"tEXt" and raw[at + 8:].startswith(b"names\0"):
            return raw[at + 14:at + 8 + size].decode("latin-1").split()
        at += size + 12
    return []


def draw(game):
    """docs/pictures.png, every picture, person and place with its name under it."""
    from PIL import Image, ImageDraw, ImageFont
    from PIL.PngImagePlugin import PngInfo

    art, lists, known = os.path.join(game, "public", "art"), os.path.join(game, "src", "game", "minigame"), pictures()

    def listed_in(file):
        with open(os.path.join(lists, file), encoding="utf-8") as f:
            return json.load(f)

    # the small ones are 32 by 32, eight in a row, and they're twice as big here
    found = {}
    for order, sheet in ((listed_in("life.json"), "minigame/life.png"), (listed_in("things.json"), "things.png")):
        sheet = Image.open(os.path.join(art, *sheet.split("/"))).convert("RGBA")
        for i, name in enumerate(order):
            x, y = i % 8 * 32, i // 8 * 32
            found[name] = sheet.crop((x, y, x + 32, y + 32)).resize((64, 64), Image.NEAREST)
    for name, size in listed_in("people.json").items():
        found[name] = Image.open(os.path.join(art, "people", name + ".png")).convert("RGBA").crop((0, 0, size["w"], size["h"]))
    # the paintings in islands/ can be locked, and the game has a copy of them that's open
    for path in glob.glob(os.path.join(game, "public", "grapes", "*", "art", "*.png")):
        name = os.path.basename(path)[:-4]
        if name in known["places"]:
            big = Image.open(path).convert("RGBA")
            found[name] = big.resize((big.width * 100 // big.height, 100), Image.LANCZOS)

    wide, tall, put = 1210, 12, []
    for group, across, down in (("things", 11, 92), ("people", 9, 104), ("places", 6, 128)):
        cell = wide // across
        for i, name in enumerate(known[group]):
            put.append((name, i % across * cell + cell // 2, tall + i // across * down + down - 22))
        tall += (len(known[group]) + across - 1) // across * down + 16
    out, font = Image.new("RGB", (wide, tall), "#7a9686"), ImageFont.load_default(12)
    pen = ImageDraw.Draw(out)
    for name, x, y in put:
        im = found[name]
        out.paste(im, (x - im.width // 2, y - im.height), im)
        pen.text((x, y + 2), name, fill="#181c1a", font=font, anchor="ma")
    info = PngInfo()
    info.add_text("names", " ".join(name for name, _, _ in put))
    out.save(SHEET, pnginfo=info, optimize=True)


def main(argv=()):
    game = engine_dir(list(argv))
    intents = os.path.join(game, INTENTS)
    if not os.path.isfile(intents):
        print("There's no copy of the game at %s, and this needs one." % game)
        print("Members don't have to run this, because docs/VOCABULARY.md is up to date already.")
        return 1

    with open(intents, encoding="utf-8") as f:
        ts = f.read()
    with open(os.path.join(HERE, "vine.py"), encoding="utf-8") as f:
        py = f.read()

    doc = render(ts, py)
    old = None
    if os.path.isfile(DOC):
        with open(DOC, encoding="utf-8") as f:
            old = f.read()
    if doc == old:
        print("docs/VOCABULARY.md  already the same")
    else:
        with open(DOC, "w", encoding="utf-8", newline="\n") as f:
            f.write(doc)
        print("docs/VOCABULARY.md  written, %d words" % len(engine_words(doc)))
    draw(game)
    print("docs/pictures.png   written, %d pictures" % len(names_on(SHEET)))
    return 0


def engine_words(doc):
    """The words the written doc lists, so the line printed is about the file."""
    return re.findall(r"^\| `([a-z_]+)` \| `", doc, re.M)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
