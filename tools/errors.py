"""Says what went wrong in an island in one sentence, with the file, the line and the code on it.

    apples.py line 12 uses the name aple, which doesn't exist. Did you mean apple?

The python inside the game is a small one and its errors are short, like
"function missing required positional argument #2". So this reads the line the
error came from, works out what was meant, and says that.
"""
import ast
import builtins
import difflib
import io
import json
import os
import re
import tokenize
import warnings

from tools import button, dates, manifest, meant as likely, this_year

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# the files the game brings, which are never where a member's mistake is
GAMES = ("vine", "grape", "minigame")
# what else an island can import
LIBRARY = ("random", "math", "time", "json", "re")
# the python in the game is a small one, and this is everything it has in these. The tests run in the big one, where nobody would notice
SMALL = {
    "random": "choice getrandbits randint random randrange seed uniform",
    "math": "acos acosh asin asinh atan atan2 atanh ceil copysign cos cosh degrees e erf erfc exp expm1 fabs factorial floor fmod frexp gamma inf "
            "isclose isfinite isinf isnan ldexp lgamma log log10 log2 modf nan pi pow radians sin sinh sqrt tan tanh tau trunc",
    "time": "const gmtime localtime mktime sleep sleep_ms sleep_us strftime ticks_add ticks_cpu ticks_diff ticks_ms ticks_us time time_ns",
    "json": "dump dumps load loads",
    "re": "compile match search sub",
    "str": "center count encode endswith find format index isalpha isdigit islower isspace isupper join lower lstrip partition replace rfind "
           "rindex rpartition rsplit rstrip split splitlines startswith strip upper",
}
# and how to do some of the rest
INSTEAD = {
    "shuffle": "Write things = shuffled(things), and import shuffled from minigame.",
    "sample": "Write pick(things, 3), and import pick from minigame.",
    "choices": "Write [random.choice(things) for n in range(3)].",
    "gauss": "Write random.uniform(-1, 1) + random.uniform(-1, 1).",
    "hypot": "Write math.sqrt(x * x + y * y).",
    "dist": "Write distance(a, b) for two actors, and import distance from minigame.",
    "capitalize": "Write word[0].upper() + word[1:].",
    "title": "Write word[0].upper() + word[1:].",
    "zfill": 'Write "%03d" % number.',
    "ljust": 'Write "%-10s" % word.',
    "rjust": 'Write "%10s" % word.',
}

# what makes something on the screen
ACTORS = ("Actor", "Words", "Button", "Key", "Board", "Box", "Line", "Code", "Ball")

# how a type is called when somebody says it out loud
CALLED = {"str": "text", "int": "a number", "float": "a number", "bool": "True or False", "list": "a list",
          "dict": "a dict", "tuple": "a tuple", "set": "a set", "function": "a function", "bound_method": "a function",
          "closure": "a function", "generator": "a function with yield in it", "NoneType": "None", "type": "a class"}
SIGNS = {"add": "+", "iadd": "+", "sub": "-", "isub": "-", "mul": "*", "imul": "*", "truediv": "/", "floordiv": "//",
         "mod": "%", "lt": "<", "gt": ">", "le": "<=", "ge": ">=", "pow": "**"}

FRAME = re.compile(r'File "(?:[^"]*[/\\])?(\w+)\.py", line (\d+)')
# the word that's wrong, in every error that is about one word
WRONG = re.compile(r"""name '(\w+)' isn't defined|no attribute '(\w+)'|can't import name (\w+)|no anchor named "(.*?)"|"""
                   r"""there is no \w+ called ['"](.*?)['"]""")


# ---- reading the island's files --------------------------------------------------

def read(path):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return ""


def files(folder):
    """The names of the island's own python files."""
    return sorted(n for n in os.listdir(folder) if n.endswith(".py") and not button.is_one(os.path.join(folder, n))) if os.path.isdir(folder) else []


def parsed(path):
    try:
        return ast.parse(read(path))
    except (SyntaxError, ValueError):
        return None


def trees(folder):
    """Every file of the island that python can read, as {name: tree}."""
    found = {name: parsed(os.path.join(folder, name)) for name in files(folder)}
    return {name: tree for name, tree in found.items() if tree}


_ours = {}


def our_tree(module):
    file = os.path.join(REPO, module + ".py")
    saved = os.path.getmtime(file) if os.path.isfile(file) else 0
    if _ours.get(module, (None,))[0] != saved:
        _ours[module] = saved, parsed(file) or ast.Module([], [])
    return _ours[module][1]


def tops(tree):
    """The names a file makes at its top level, which are the ones another file can import."""
    out = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            out.add(node.name)
        for part in ast.walk(node) if isinstance(node, (ast.Assign, ast.AnnAssign, ast.For, ast.If)) else ():
            if isinstance(part, ast.Name) and isinstance(part.ctx, ast.Store):
                out.add(part.id)
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            out.update((a.asname or a.name).split(".")[0] for a in node.names)
    return out


def words_of(module):
    """The names somebody can import from vine, grape or minigame."""
    return {n for n in tops(our_tree(module)) if not n.startswith("_") and n not in LIBRARY and n not in GAMES and n != "gc"}


def our_words():
    """Everything somebody can write with vine, grape and minigame, as {name: what goes in its brackets}. What a game has is self.something in here."""
    out = {}
    for node in [n for m in GAMES for n in our_tree(m).body if isinstance(n, (ast.ClassDef, ast.FunctionDef)) and not n.name.startswith("_")]:
        parts = [p for p in node.body if isinstance(p, ast.FunctionDef)] if isinstance(node, ast.ClassDef) else [node]
        for fn in parts:
            if fn is node or fn.name == "__init__":
                out[node.name] = inside(fn)[0]
            elif not fn.name.startswith("_"):
                out[("self." if node.name == "Game" else "%s." % node.name.lower()) + fn.name] = inside(fn)[0]
    return out


def attributes(tree):
    """Everything that is called .something on self in a file, and every function in a class."""
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store):
            out.add(node.attr)
        elif isinstance(node, ast.ClassDef):
            for part in node.body:
                if isinstance(part, ast.FunctionDef):
                    out.add(part.name)
                elif isinstance(part, ast.Assign):
                    out.update(t.id for t in part.targets if isinstance(t, ast.Name))
    return {n for n in out if not n.startswith("_")}


def classes(folder):
    """Every class an island can use, its own and the game's, as {name: ClassDef}."""
    out = {}
    for tree in [our_tree("minigame")] + list(trees(folder).values()):
        out.update((n.name, n) for n in ast.walk(tree) if isinstance(n, ast.ClassDef))
    return out


def pictures(kind):
    """The names in pictures.json, which are the `things`, the `people` and the `places` the game can show."""
    try:
        return json.loads(read(os.path.join(REPO, "pictures.json")))[kind]
    except (ValueError, KeyError):
        return []


def code_at(folder, name, line):
    lines = read(os.path.join(folder, name)).split("\n") if name else []
    return lines[line - 1].strip() if line and 0 < line <= len(lines) else ""


def closest(word, among, sure=0.62):
    """The name that was probably meant, or an empty string."""
    names = sorted({n for n in among if n and n != word})
    plain = {n.lower(): n for n in names}
    if word.lower() in plain:
        return plain[word.lower()]
    got = difflib.get_close_matches(word, names, 1, sure)
    return got[0] if got else ""


# how somebody would call a sound or an instrument that isn't there, and what comes closest to it
LIKE_IT = {
    "whoosh leaves sail cloth": "air breeze fly gust jump storm swing swish swoosh wind",
    "splash plop wash": "bubble drip fountain pour rain river swim water",
    "wave wash splash": "beach lap ocean sea surf",
    "drop plop knock": "bonk bump fall falls land thud thump",
    "hurdle crate board": "box ladder plank planks",
    "win chime right": "correct goal good level magic point score success yes",
    "wrong deny knock": "bad error fail lose no",
    "ball catch board": "bat bounce dribble hit kick punch racket shoot throw",
    "crowd gasp aww": "applause boo clap claps laugh people scream yay",
    "bell chime mark": "alarm beep buzzer ding horn phone ring siren start timer whistle",
    "firework crate parts": "bang boom crash explode explosion smash thunder",
    "burner breaker firework": "burn electric fire flame fry sizzle spark zap",
    "pin key bottle": "bells cowbell glockenspiel marimba triangle xylophone",
    "knock stick kick": "bass drum drums ride snare sticks timpani tom",
    "firework metal crate": "cannon cymbal gong",
    "knock gasp door_close": "trombone tuba",
    "gasp aww laugh": "aah choir ooh sing singing",
    "whistle bell banner": "clarinet fanfare flute guitar horn music piano song trumpet violin",
    "motor wheel switch": "car drill engine machine robot saw truck",
    "blackbird gull wings": "bird birds chicken duck owl",
    "step_wood step_grass runners": "feet footstep footsteps run running step steps walk",
    "keys_fall metal tap": "cash coin coins money",
    "bottle metal parts": "break cup dish glass plate window",
    "tap switch key": "clack clock tick tock",
    "stick board pencil": "chop cut knife scissors wood write",
    "mouse key digit": "computer keyboard type typing",
    "flute clarinet horn": "oboe recorder sax saxophone whistle",
    "bass xylophone bells": "banjo cello guitar harp keyboard piano ukulele viola violin",
    "bass-drum snare ride": "drum drums hihat kick tom",
}


def nearest(word, among, like=LIKE_IT):
    """The three names that come closest to it, by what they mean and then by how they're spelled."""
    parts = set(re.split(r"[^a-z0-9]+", word.lower()))
    names = [name for names, words in like.items() if parts & set((names + " " + words).split()) for name in names.split()]
    names += [name for name in among if parts & set(re.split("[_-]", name))]
    names += difflib.get_close_matches(word.lower().replace(" ", "_"), sorted(among), 3, 0)
    return listed([name for name in dict.fromkeys(names) if name in among][:3])


OLDER = " If MAPVIS wrote this line, your folder is older than MAPVIS. Type  get the newest  and it works."
NOT_YET = ", and that's right. The game on the website is older than your folder and doesn't know it yet, so tell somebody who runs the club."


def meant(word, among, mark="", pythons=()):
    """`pythons` are the words python brings, and those only count when they're nearly the same."""
    got = closest(word, among) or closest(word, pythons, 0.75)
    return " Did you mean %s%s?" % (mark, got) if got else ""


# ---- calls and what goes in their brackets ------------------------------------------

def piece_at(folder, name, line):
    """The piece of code that line is a part of, because one call can be written over many lines."""
    tree = parsed(os.path.join(folder, name)) if name and line else None
    here = [n for n in ast.walk(tree) if isinstance(n, ast.stmt) and n.lineno <= line <= n.end_lineno] if tree else []
    return max(here, key=lambda n: (n.lineno, -n.end_lineno)) if here else None


def calls_at(folder, name, line):
    """The calls in that piece of code."""
    piece = piece_at(folder, name, line)
    calls = [n for n in ast.walk(piece) if isinstance(n, ast.Call)] if piece else []
    return [c for c in calls if c.lineno <= line <= c.end_lineno] or calls


def line_of(folder, name, line, word):
    """The line the word is really on. The game only knows about where the piece of code starts."""
    piece = piece_at(folder, name, line)
    lines = [getattr(n, "end_lineno", 0) for n in ast.walk(piece)
             if word in [getattr(n, part, None) for part in ("id", "attr", "value", "name")]] if piece else []
    return min((n for n in lines if n >= line), default=line)


def called(call):
    f = call.func
    return f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""


def made(folder, name):
    """How a function or a class is written, or None when it can't be found. The self in front is left out."""
    for tree in list(trees(folder).values()) + [our_tree(m) for m in GAMES]:
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name == name:
                for part in node.body:
                    if isinstance(part, ast.FunctionDef) and part.name == "__init__":
                        return inside(part)
            if isinstance(node, ast.FunctionDef) and node.name == name:
                return inside(node)
    return None


def inside(fn):
    """What goes in a function's brackets, as (all of it, the ones that have to be there)."""
    names = [a.arg for a in fn.args.posonlyargs + fn.args.args]
    need = names[:len(names) - len(fn.args.defaults)]
    if names[:1] == ["self"]:
        names, need = names[1:], need[1:]
    return names + [a.arg for a in fn.args.kwonlyargs], need


def listed(names):
    names = list(names)
    return " and ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names)


def things(n):
    return "nothing" if n == 0 else "1 thing" if n == 1 else "%d things" % n


# ---- one sentence for each kind of mistake ------------------------------------------

class Told(Exception):
    """The rest of the sentence after "apples.py line 12", and the line when it's really about another one."""

    def __init__(self, rest, name=None, line=None):
        super().__init__(rest)
        self.rest, self.name, self.line = rest, name, line


def fn_at(tree, line):
    """The function a line is in, or None."""
    here = [n for n in ast.walk(tree or ast.Module([], [])) if isinstance(n, ast.FunctionDef) and n.lineno <= line <= n.end_lineno]
    return max(here, key=lambda n: n.lineno) if here else None


def makes(fn):
    """The names a function gives a value, as {name: the first line where it does}."""
    out = {}
    for n in ast.walk(fn) if fn else ():
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            out[n.id] = min(n.lineno, out.get(n.id, n.lineno))
    return out


def in_this_function(folder, name, line, word, tree):
    """What to say about a word that nothing in its own function makes, when that's nearly sure."""
    fn, piece = fn_at(tree, line), piece_at(folder, name, line)
    if not fn or not piece:
        return
    if any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == word for n in ast.walk(piece)):
        return
    used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    near = closest(word, [n for n in makes(fn) if n not in used], 0.7)
    if near:
        at = makes(fn)[near]
        raise Told("uses %s, and line %d calls it %s. Write it the same way in both places." % (word, at, near) if at != line else "uses the name %s, which doesn't exist. Did you mean %s?" % (word, near))
    # self.ships.append(ship) says where every ship is
    lists = {on_self(c.func.value): c for c in ast.walk(tree) if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr == "append"
             and on_self(c.func.value) and c.args and isinstance(c.args[0], ast.Name) and c.args[0].id == word}
    for each, call in lists.items():
        if fn.lineno <= call.lineno <= fn.end_lineno:
            raise Told("uses %s, and nothing over it makes one. Write %s = in front of what it is, like %s = Actor(...)." % (word, word, word))
        raise Told('uses %s, and this function doesn\'t know which one. Write "for %s in self.%s:" over it, and move what you do with each %s under that line.' % (word, word, each, word))
    if any(isinstance(n, ast.Compare) and isinstance(n.ops[0], ast.In) and getattr(n.comparators[0], "id", "") == word for n in ast.walk(piece)) and fn.decorator_list:
        raise Told('looks into %s, and nothing over it says what that is. Write %s = yield get("flags") first.' % (word, word))
    asks = [n for n in ast.walk(fn) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Yield) and isinstance(n.value.value, ast.Call)
            and called(n.value.value) == "choose" and n.lineno < line]
    if asks:
        raise Told("asks something and doesn't keep the answer. Write %s = in front of yield, because that's what line %d looks at." % (word, line), name, asks[-1].lineno)
    if any(isinstance(n, ast.Compare) and any(isinstance(side, ast.Name) and side.id == word for side in [n.left] + n.comparators) for n in ast.walk(piece)) and word in brought_words():
        raise Told("asks about %s, and nothing over it gives it a value. Write a line with %s = first." % (word, word))


def brought_words():
    """Every word somebody can import from the game."""
    return set().union(*(words_of(m) for m in GAMES))


def not_brought(module, tree):
    """Every word of a module that a file uses and never imports."""
    there = {a.asname or a.name for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names} | {
        n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)} | {
        n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))} | {a.arg for n in ast.walk(tree) if isinstance(n, ast.arguments) for a in n.args}
    return sorted({n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)} & words_of(module) - there)


def a_name(folder, name, line, text):
    """Somebody used a word python doesn't know."""
    found = re.match(r"name '(\w+)' isn't defined", text)
    if not found:
        return
    word = found.group(1)
    all_trees = trees(folder)
    tree = all_trees.get(name)
    if word == "self":
        raise Told("has self right under the class, and it only works inside of a function. Take the self. away." if in_a_class(tree, line) else
                   "has self outside of your game, so it probably starts too far to the left.")
    if word in PLACES and in_a_class(tree, line):
        raise Told("has %s alone, and python doesn't know whose %s you mean. Write self.%s.%s." % (word, word, an_actor(tree), word))
    in_this_function(folder, name, line, word, tree)
    for module in GAMES:
        if word in words_of(module):
            if tree and any(isinstance(n, ast.ImportFrom) and n.module == module for n in ast.walk(tree)):
                raise Told('uses %s, but this file never imports it. Put it on the line at the top that says "from %s import".' % (word, module))
            # all of them at once, or the next one is missing right after
            raise Told('uses %s, but this file never imports it. Put "from %s import %s" at the top.' % (word, module, ", ".join(not_brought(module, tree) if tree else [word])))
    if word in LIBRARY:
        raise Told('uses %s, but this file never imports it. Put "import %s" at the top.' % (word, word))
    home = next((m for m in ("random", "math") if word in SMALL[m].split()), None)
    if home:
        raise Told("uses %s without %s. in front. Write %s.%s." % (word, home, home, word))
    for other, theirs in all_trees.items():
        if other != name and word in tops(theirs):
            raise Told('uses %s, which is in %s. Put "from %s import %s" at the top.' % (word, other, other[:-3], word))
    picture = any(called(call) == "Actor" and any(isinstance(n, ast.Name) and n.id == word for n in call.args[:1])
                  for call in calls_at(folder, name, line))
    if picture and word in pictures("things"):
        raise Told('uses %s without quotes around it. The name of a picture needs them, like "%s".' % (word, word))
    if tree and any(isinstance(n, ast.ClassDef) and n.name == word and n.lineno < line <= n.end_lineno for n in ast.walk(tree)):
        raise Told("is inside of %s, because it starts too far to the right. Move it all the way to the left." % word)
    if tree and word in attributes(tree):
        raise Told("uses %s without self in front. Did you mean self.%s?" % (word, word))
    started = next((c for c in calls_at(folder, name, line) if called(c) == "island" and any(k.arg == "game" and isinstance(k.value, ast.Name) and k.value.id == word for k in c.keywords)), None)
    if started:
        games = {n.name: other for other, theirs in all_trees.items() for n in theirs.body
                 if isinstance(n, ast.ClassDef) and any(isinstance(b, ast.Name) and b.id == "Game" for b in n.bases)}
        if closest(word, games):
            raise Told("starts a game called %s, but the one in %s is called %s." % (word, games[closest(word, games)], closest(word, games)))
        # the game goes in a file of its own, and that's the one that's still empty or the one the examples have
        empty = next((n for n in files(folder) if n != name and not read(os.path.join(folder, n)).strip()), "game.py")
        raise Told('starts a game called %s, and there isn\'t one yet. Write class %s(Game): in %s, and put "from %s import %s" at the top of %s.' % (
            word, word, empty, empty[:-3], word, name))
    # a name that only one function of their game knows
    theirs = next((n for n in ast.walk(tree or ast.Module([], [])) if isinstance(n, ast.ClassDef) and n.lineno < line <= n.end_lineno), None)
    made_it = next((n for n in ast.walk(theirs) if isinstance(n, ast.Name) and n.id == word and isinstance(n.ctx, ast.Store)), None) if theirs else None
    if made_it:
        raise Told("makes %s without self in front, so only that function knows it. Write self.%s everywhere." % (word, word), name, made_it.lineno)
    if word in of_a_game() and in_a_class(tree, line):
        raise Told("uses %s without self in front. Write self.%s." % (word, word))
    if word in pictures("places") + pictures("things") + pictures("people"):
        raise Told('uses %s without quotes around it. Write "%s".' % (word, word))
    known, brought = set(), set().union(*(words_of(m) for m in GAMES))
    if tree:
        known |= {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
        known |= {a.arg for n in ast.walk(tree) if isinstance(n, ast.arguments) for a in n.args}
        known |= {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))} | tops(tree)
    got = (meant(word, known) or (meant(word, attributes(tree), "self.") if tree else "")
           or meant(word, (), "", brought | set(dir(builtins))))
    raise Told("uses the name %s, which doesn't exist.%s" % (word, got or " If it's words somebody reads, put quotes around them."))


# what belongs to a thing on the screen and not to the whole game
PLACES = ("x", "y", "z", "angle", "scale", "picture", "flip")


def an_actor(tree):
    """The name of something they put in their game, for the end of a sentence."""
    return next((on_self(t) for n in ast.walk(tree or ast.Module([], [])) if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call) and called(n.value) == "Actor"
                 for t in n.targets if on_self(t)), "apple")


def of_a_game():
    """What every game has after self."""
    return attributes(ast.Module([n for n in our_tree("minigame").body if isinstance(n, ast.ClassDef) and n.name == "Game"], []))


def in_a_class(tree, line):
    return bool(tree) and any(isinstance(n, ast.ClassDef) and n.lineno < line <= n.end_lineno for n in ast.walk(tree))


def an_import(folder, name, line, text):
    found = re.match(r"can't import name (\w+)", text)
    if found:
        word, piece = found.group(1), piece_at(folder, name, line)
        module = piece.module or "" if isinstance(piece, ast.ImportFrom) else ""
        theirs = trees(folder).get(module + ".py")
        among = words_of(module) if module in GAMES else tops(theirs) if theirs else ()
        if module in GAMES and word in among:
            raise Told("asks %s for %s%s" % (module, word, NOT_YET))
        if module in GAMES and not closest(word, among):
            raise Told("asks for %s, and there's nothing called that in %s.%s" % (word, module, OLDER))
        if module + ".py" in files(folder) and not closest(word, among):
            raise Told("asks for %s, and it isn't in %s.py yet. Write %s in there first." % (
                word, module, "class %s(Game):" % word if word[:1].isupper() else "it"))
        raise Told("asks for %s, and there's nothing called that in %s.%s" % (word, module + ".py" if theirs else module or "that file", meant(word, among)))
    found = re.match(r"no module named '?([\w.]+)'?", text)
    if found:
        word = found.group(1)
        among = [n[:-3] for n in files(folder)]
        raise Told("imports %s, and there's no file called %s.py in this folder.%s" % (word, word, meant(word, among, "", GAMES + LIBRARY)))


def on_the_game(folder):
    """What their games have after self, which is what they gave a value there and their own functions."""
    out = set()
    for _, home in games(folder):
        out |= {f.name for f in home.body if isinstance(f, ast.FunctionDef)}
        out |= {on_self(n) for n in ast.walk(home) if isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Store)}
    return out - {""}


def made_in(folder, home, word, name, line):
    """The functions of a class that give it something by that name, without the line that already needs it."""
    return {fn.name for file, tree in trees(folder).items() for part in ast.walk(tree) if isinstance(part, ast.ClassDef) and part.name == home
            for fn in part.body if isinstance(fn, ast.FunctionDef)
            for n in ast.walk(fn) if isinstance(n, ast.Attribute) and n.attr == word and isinstance(n.ctx, ast.Store) and on_self(n) and (file, n.lineno) != (name, line)}


def a_dot(folder, name, line, text):
    """Somebody asked a thing for something it doesn't have."""
    found = re.match(r"'(\w+)' object has no attribute '(\w+)'", text)
    if not found:
        return
    kind, word = found.groups()
    if word == "self":
        raise Told("has a dot where a comma goes, right in front of self.")
    if kind == "NoneType":
        raise Told("uses .%s on something that is None, so there's nothing there yet. Check that it isn't None first." % word)
    if kind == "module":
        module = next((m for m in list(GAMES) + list(LIBRARY) if "%s.%s" % (m, word) in code_at(folder, name, line)), "")
        among = words_of(module) if module in GAMES else SMALL[module].split() if module else ()
        raise Told("asks for %s, and there's nothing called that in %s.%s" % (
            "%s.%s" % (module, word) if module else word, module or "that file", meant(word, among)))
    if kind in ("str", "int", "float", "list", "dict", "tuple", "set"):
        has = SMALL["str"].split() if kind == "str" else [n for n in dir(getattr(builtins, kind)) if not n.startswith("_")]
        if kind == "tuple" and word in dir(list):
            raise Told("uses .%s on something with round brackets, and that only works with square ones. Make it like self.things = []." % word)
        got = " Did you mean .append?" if kind == "list" and word in ("add", "push", "put") else meant(word, has, ".")
        if kind == "list" and not got and word in attributes(our_tree("minigame")):
            raise Told("uses .%s on a whole list. Go through the list with for, and do it with each one in there." % word)
        raise Told("uses .%s on %s, and that doesn't have one.%s" % (word, CALLED[kind], got))
    mine = kind in [home.name for _, home in games(folder)]
    makes = made_in(folder, kind, word, name, line)
    if "start" in makes:
        raise Told("uses self.%s before start makes it. Make it further up in start." % word)
    if makes:
        raise Told("uses self.%s, and there isn't one yet, because %s %s it. Make it in start, then it's there from the beginning." % (
            word, listed(sorted(makes)), "makes" if len(makes) == 1 else "make"))
    if mine and closest(word, on_the_game(folder), 0.8):
        raise Told("uses .%s, and your game has nothing called that. Did you mean .%s?" % (word, closest(word, on_the_game(folder), 0.8)))
    for other, tree in trees(folder).items():
        for part in ast.walk(tree):
            if isinstance(part, ast.ClassDef) and part.name == kind and word not in attributes(ast.Module([part], [])):
                made_it = next((n for n in ast.walk(part) if isinstance(n, ast.Name) and n.id == word and isinstance(n.ctx, ast.Store)), None)
                if made_it:
                    raise Told("makes %s without self in front, so only that function knows it. Write self.%s." % (word, word), other, made_it.lineno)
    if word in PLACES and mine:
        raise Told("asks the whole game for its %s. Write which thing you mean, like self.%s.%s." % (word, an_actor(trees(folder).get(name)), word))
    known, all_classes = set(), classes(folder)
    for part in [kind, "Actor" if kind in ACTORS else "Game"]:
        if part in all_classes:
            known |= attributes(ast.Module([all_classes[part]], []))
    if kind not in ACTORS:
        for tree in trees(folder).values():
            known |= attributes(tree)
    known = {n for n in known if len(n) > 2 or len(word) < 3}
    tree = trees(folder).get(name)
    game = kind in all_classes and kind not in ACTORS
    # what they made up themselves comes first, and for the game's own words it has to be nearly the same
    theirs = set().union(*(attributes(t) for t in trees(folder).values()))
    near = closest(word, on_the_game(folder) if mine else theirs) if game else closest(word, known) or closest(word, theirs, 0.7)
    near = near or closest(word, known, 0.75)
    who = next((ast.unparse(n.value) for n in ast.walk(piece_at(folder, name, line) or ast.Module([], [])) if isinstance(n, ast.Attribute) and n.attr == word), "")
    if not near and game and tree and who == "self":
        uses = [n for n in ast.walk(tree) if isinstance(n, ast.Attribute) and n.attr == word and on_self(n) == word]
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)]
        if any(n is c.func or n in c.args and called(c) in ("every", "after") or n in [k.value for k in c.keywords if k.arg == "do"] for n in uses for c in calls):
            raise Told("uses self.%s, and there's no function called that in your game. Write def %s(self): and what it does." % (word, word))
        each = any(isinstance(n, ast.For) and n.iter in uses or isinstance(n, ast.Attribute) and n.value in uses and n.attr in dir(list) for n in ast.walk(tree))
        raise Told("uses self.%s, and nothing in your game makes it. Write self.%s = %s." % (word, word, "[] in start" if each else "0 in start, or whatever it is at the beginning"))
    rest = " Did you mean .%s?" % near if near else " Give it one where you make it, like %s.%s = 1." % (who, word) if re.match(r"\w+$", who) and who != "self" and not game else ""
    raise Told("uses .%s, and %s has nothing called that.%s" % (word, "your game" if game else "it", rest))


def brackets(folder, name, line, text):
    """The wrong things went in a function's brackets."""
    found = re.match(r"(\w+)\(\) takes (\d+) positional arguments but (\d+) were given", text)
    if found:
        fn, takes, given = found.group(1), int(found.group(2)), int(found.group(3))
        for other, tree in trees(folder).items():
            for node in ast.walk(tree):
                for part in node.body if isinstance(node, ast.ClassDef) else ():
                    if isinstance(part, ast.FunctionDef) and part.name == fn and [a.arg for a in part.args.args][:1] != ["self"]:
                        raise needs_self(part, other)
        if fn == "__init__":
            fn = next((called(c) for c in calls_at(folder, name, line) if called(c)[:1].isupper()), "it")
        call = next((c for c in calls_at(folder, name, line) if called(c) == fn), None)
        how, at = made(folder, fn), call.lineno if call else line
        if given < takes and call and how:
            missing = [a for a in how[1][len(call.args):] if a not in [k.arg for k in call.keywords]]
            if missing:
                raise Told("calls %s() without %s, and it can't work without %s." % (
                    fn, listed(missing), "that" if len(missing) == 1 else "those"), name, at)
        if given < takes:
            raise Told("calls %s() with something missing in the brackets." % fn, name, at)
        gave, most = (len(call.args), len(how[0])) if call and how else (given, takes)
        raise Told("gives %s() %s and it %s." % (fn, things(gave), "only takes %s" % most if most else "doesn't take any"), name, at)

    found = re.match(r"unexpected keyword argument '(\w+)'", text)
    if found:
        word = found.group(1)
        call = next((c for c in calls_at(folder, name, line) if word in [k.arg for k in c.keywords]), None)
        how = made(folder, called(call)) if call else None
        at = next((k.value.lineno for k in call.keywords if k.arg == word), line) if call else line
        ours = call and any(called(call) in tops(our_tree(m)) for m in GAMES)
        if ours and how and word in how[0]:
            raise Told("gives %s() a %s%s" % (called(call), word, NOT_YET), name, at)
        raise Told("gives %s a %s, and it doesn't take one.%s" % (
            called(call) + "()" if call else "a function", word, (meant(word, how[0]) if how else "") or (OLDER if ours else "")), name, at)

    found = re.match(r"function missing (?:required positional argument #(\d+)|required keyword argument '(\w+)')", text)
    if found:
        for call in calls_at(folder, name, line):
            how = made(folder, called(call))
            missing = [a for a in how[1][len(call.args):] if a not in [k.arg for k in call.keywords]] if how else []
            if missing:
                raise Told("calls %s() without %s, and it can't work without %s." % (
                    called(call), listed(missing), "that" if len(missing) == 1 else "those"), name, call.lineno)
        raise Told("calls a function with something missing in the brackets.")


def needs_self(fn, name):
    rest = [a.arg for a in fn.args.args]
    return Told("has %s inside your class without self. Write it like def %s(%s):" % (fn.name, fn.name, ", ".join(["self"] + rest)), name, fn.lineno)


def mixed_up(folder, name, line, text):
    """Two things that don't go together, or something used as what it isn't."""
    found = re.match(r"unsupported types for __(\w+)__: '(\w+)', '(\w+)'", text)
    if found:
        sign, a, b = SIGNS.get(found.group(1), found.group(1)), found.group(2), found.group(3)
        kinds = {CALLED.get(a, a), CALLED.get(b, b)}
        if sign == "+" and kinds == {"text", "a number"}:
            raise Told("puts text and a number together with +. Put str() around the number, like str(score).")
        if kinds == {"text", "a number"} and re.search(r"""(["'])\d+\1""", code_at(folder, name, line)):
            raise Told("has quotes around a number, so python reads it as text. Take the quotes away.")
        if "Actor" in (a, b) and "a number" in kinds:
            raise Told("uses %s on a whole thing. Change only its x or its y, like self.%s.x." % (sign, an_actor(trees(folder).get(name))))
        if kinds == {"text", "a number"} and sign in ("<", ">", "<=", ">="):
            raise Told("compares text with a number using %s. Put int() around the text first." % sign)
        if "None" in kinds:
            raise Told("uses %s on something that is None, so it has no value yet." % sign)
        raise Told("uses %s between %s and %s, and that doesn't work." % (sign, CALLED.get(a, a), CALLED.get(b, b)))
    text = re.sub(r"^.*argument after \* must be an iterable, not (\w+)", r"'\1' object isn't iterable", text)
    found = re.match(r"'(\w+)' object isn't (callable|iterable|subscriptable|an iterator)", text)
    if found:
        kind, what = CALLED.get(found.group(1), found.group(1)), found.group(2)
        if what == "callable":
            call = next((c for c in calls_at(folder, name, line) if len(c.args) == 1 and not c.keywords and on_self(c.func)), None)
            if call and kind in ("a tuple", "a list", "a dict"):
                raise Told("needs square brackets here. Write %s[%s]." % (ast.unparse(call.func), ast.unparse(call.args[0])))
            raise Told("puts brackets after something that isn't a function. It's %s." % kind)
        if what in ("subscriptable", "iterable") and kind == CALLED.get("NoneType", "None") and re.search(r"self\.mouse\b", code_at(folder, name, line)):
            raise Told('asks where the mouse is, and it\'s None until somebody moves it. Write "if self.mouse:" over that line, and move the line four spaces to the right.')
        if what == "subscriptable":
            raise Told("uses [ ] on %s, and that only works on a list, a dict or text." % kind)
        raise Told("goes through %s as if it was a list, and it isn't one." % kind)


def plain(folder, name, line, kind, text):
    """The ones that only need better words."""
    if "maximum recursion depth" in text:
        raise Told("is in a function that calls itself over and over and never stops.")
    if kind == "MemoryError" or "memory allocation failed" in text:
        raise Told("used up all the memory. Something in there probably keeps getting longer.")
    if "referenced before assignment" in text:
        piece, tree = piece_at(folder, name, line), trees(folder).get(name)
        word = next((n.id for n in ast.walk(piece) if isinstance(n, ast.Name) and n.id in attributes(tree)), "") if piece and tree else ""
        if word in PLACES and in_a_class(tree, line):
            raise Told("has %s alone, and python doesn't know whose %s you mean. Write self.%s.%s." % (word, word, an_actor(tree), word))
        if word:
            raise Told("uses %s without self in front. Did you mean self.%s?" % (word, word))
        asked = next((c.args[0].id for c in calls_at(folder, name, line) if called(c) == "get" and c.args and isinstance(c.args[0], ast.Name)), "")
        if asked:
            raise Told('needs quotes in the brackets of get. Write get("%s").' % asked)
        later = makes(fn_at(tree, line)) if tree else {}
        early = [n.id for n in ast.walk(piece) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and later.get(n.id, 0) >= line] if piece else []
        raise Told("uses %s before it has a value. Give it one higher up in the same function." % (early[0] if len(set(early)) == 1 else "a name"))
    if kind == "IndexError":
        raise Told("asks for a place in a list that isn't there. The first one is 0, so a list of 3 ends at 2.")
    if kind == "KeyError":
        raise Told("asks a dict for %s, and there's nothing in it called that." % (text or "something"))
    if kind == "ZeroDivisionError":
        raise Told("divides by zero.")
    if text.startswith("invalid syntax for integer") or text.startswith("invalid syntax for number"):
        raise Told("tries to make a number out of text that isn't one.")
    found = re.match(r"there is no (picture|instrument|sound|note) called '(.*?)'\. (?:There is: ([\w, -]*)|.*)", text, re.S)
    if found:
        what, word, among = found.groups()
        if what == "picture" and word in pictures("people"):
            raise Told('shows %s, and the game has to know about people beforehand. Write people("%s") at the top, over your class.' % (word, word))
        raise Told(no_picture(folder, word, among.split(", ") if among else [], manifest.read(folder).from_mapvis) if what == "picture" else no_note(word) if what == "note" else
                   no_sound(word, manifest.read(folder).said) if what == "sound" else no_such(what, word, manifest.LISTS["instrument"]))
    found = re.match(r"([\w-]+) is (an instrument|a drum|people who \w+), and a game only plays (.*)", text, re.S)
    if found:
        raise Told("plays %s, and that's %s. A game only plays %s" % found.groups())
    found = re.match(r"there is no place called '(.*?)'\. There is: ([\w, -]*)", text, re.S)
    if found:
        raise Told(no_place(*found.groups(), manifest.read(folder).from_mapvis))
    found = re.match(r"there is no move called '(.*?)' for ([\w-]+)\.(?: There is: ([\w, ]*)\.)?", text)
    if found:
        raise Told(no_move(found.group(1), found.group(2), (found.group(3) or "").split(", "), manifest.read(folder).from_mapvis))
    if text.startswith("only something with a picture can play a move"):
        raise Told("asks for a move of something that has no picture, and words, boxes and buttons can't do one.")
    if text.startswith("a thing can't be fixed to itself"):
        raise Told("fixes a thing to itself. The big one goes in front of attach and the small one in its brackets, like self.robot.attach(self.arm, 10, -40).")


def no_picture(folder, word, own, scene=False):
    """The rest of the sentence about a picture nobody made. `own` are the names this island has besides the ones everybody can use, and with
    `scene` they come from MAPVIS."""
    if word.lower().endswith((".png", ".jpg")):
        return "has %s at the end of a picture's name. Leave that away and only write %s." % (word[-4:], word[:-4])
    among = list(own) + pictures("things") + pictures("people")
    near, clean = closest(word, among), re.sub(r"[^a-z0-9]+", "_", word.lower()).strip("_")
    rest = "asks for a picture called %s, and there isn't one." % word
    if near:
        rest += " Did you mean %s?" % near
    if not re.fullmatch(r"[a-z0-9_-]+", word):
        return rest + " The name of a picture only has small letters, and _ instead of a space, like %s." % clean
    if not near:
        rest += " There's %s." % nearest(word, among, {})
    if os.path.basename(os.path.dirname(os.path.abspath(folder))) == "first":
        return rest if closest(word, [near], 0.85) else rest + " If you drew it yourself, it has to be art/%s.png." % clean
    if scene:
        return rest + " If it's a new one, draw a box called %s on the Scene in MAPVIS%s." % (clean, "" if clean == word else ", and call it that here too")
    return rest + ' If it\'s a new one, write a line for it under THINGS in paint.txt, like "%s: what it looks like"%s.' % (
        clean, "" if clean == word else ", and call it that here too")


def no_such(what, word, among):
    """The same for a sound or an instrument. A new sound is somebody's recording, and that isn't there on the same day."""
    return "plays %s %s called %s, and there isn't one. There's %s." % ("an" if what == "instrument" else "a", what, word, nearest(word, among))


def no_sound(word, said=None):
    """`said` is what's in the island.json when a minigame plays it. That one knows more words, and people who cheer."""
    if said is not None and word in manifest.LISTS["instrument"]:
        return no_instruments(word)
    return no_such("sound", word, manifest.sounds(said))


def no_instruments(word):
    """The same for an instrument, because a game only has some when it's about making music."""
    if word in ("applause", "claps", "cheer"):
        return "plays %s, and people do that by themselves when you write self.cheer()." % word
    return "plays %s, and that's an instrument. A game only plays recordings of real things, like %s." % (word, nearest(word, manifest.LISTS["sound"]))


def no_air(word):
    return "wants to sound like %s, and nobody has recorded a place called that. There's %s." % (word, nearest(word, manifest.LISTS["air"], {}))


def no_note(word):
    return "plays a note called %s, and there isn't one. A note is a letter from A to G and a number, like C4, F#4 or Bb3." % word


def no_place(word, among, page=False):
    """The rest of the sentence about a scene that isn't a place in the game or a painting in the art folder."""
    names = among.split(", ") if isinstance(among, str) else among
    return "plays in a place called %s, and there isn't one.%s If it's a place of your own, call it stage and write what it looks like %s." % (
        word, meant(word, names) or " It can be %s, or the name of a painting in your art folder." % ", ".join(names),
        "under Place on the page Paint in MAPVIS" if page else "under GAME in paint.txt")


def no_move(move, who, there, page=False):
    """The rest of the sentence about a move that nobody wrote a line for. With `page` the place for that is the page Paint in MAPVIS."""
    return 'asks for a move called %s, and %s has none with that name.%s If it\'s a new one, write a line for it under %s, like "%s, %s: what it looks like".' % (
        move, who, meant(move, there), "Moves on the page Paint in MAPVIS" if page else "MOVES in paint.txt", who, move)


def turned_down(text, has):
    """The game said no to a game word."""
    found = re.match(r'no anchor named "(.*?)" on ', text)
    if found:
        raise Told(lost(found.group(1), has))
    found = re.match(r'sound is not built yet\. "(.*?)" is not in the sound library', text)
    if found:
        raise Told(no_sound(found.group(1)))
    found = re.match(r'there is no map called "(.*?)"', text)
    if found:
        raise Told("goes to the map %s, and there's no map called that." % found.group(1))
    if re.match(r"yielded .*, which is not an intent|[Tt]his island yielded something the engine cannot", text, re.S):
        raise Told("puts yield in front of something that isn't a game word. It only goes in front of say, choose and the others from vine.")


def lost(spot, has):
    return "says %s, and there's no spot called that on this map.%s" % (
        spot, meant(spot, has) or (" It has %s." % listed(sorted(has)) if has else ""))


def in_words(folder, name, line, error, has=()):
    """The rest of the sentence for one error the game sent back."""
    kind, _, text = error.partition(": ") if re.match(r"\w+(Error|Exception|Interrupt): ", error) else ("", "", error)
    try:
        for look in (a_name, an_import, a_dot, brackets, mixed_up):
            look(folder, name, line, text)
        turned_down(text, has)
        plain(folder, name, line, kind, text)
    except Told as said:
        return said
    if kind in ("SyntaxError", "IndentationError"):
        return Told("has something the small python in the game can't read. Write it a simpler way.")
    call = next((c for c in calls_at(folder, name, line) if called(c) == "island"), None)
    found = re.match(r'the anchor "(.*?)" is already handled by (\w+)\(\), so (\w+)\(\)', text)
    if found and found.group(3) == "hosting":
        return Told("lets %s start the game, and %s has an @on_talk already. Everybody only does one of the two, so write somebody else after host."
                    % (found.group(1), found.group(1)), name, line)
    if found:
        return Told("has another @on_talk for %s, and only one of them can run. Put everything into one function." % found.group(1), name, line)
    if text.startswith("island() needs game to be your class"):
        at = next((k.value.lineno for k in call.keywords if k.arg == "game"), line) if call else line
        return Told("has () after your game's name. island() needs only the name, like game=Apples.", name, at)
    found = re.match(r"island\(\) needs (\w+), which is (.*)", text)
    if found:
        return Told("calls island() without %s, which is %s." % found.groups(), name, call.lineno if call else line)
    # anything else is a sentence somebody wrote for this, like what a game word says when it's refused
    text = re.sub(r"\s+", " ", text).strip().replace("`", "")
    return Told("stopped. %s" % (text[:1].upper() + text[1:]) if text else "stopped with %s." % (kind or "an error"))


# ---- where it happened ---------------------------------------------------------------

def handler(folder, when):
    """The function the game called, as (its file, its def), going by the line over it."""
    for name, tree in trees(folder).items():
        for fn in ast.walk(tree):
            for over in fn.decorator_list if isinstance(fn, ast.FunctionDef) else ():
                if isinstance(over, ast.Name) and over.id == "on_start" and when == "start":
                    return name, fn
                if (isinstance(over, ast.Call) and called(over) == "on_talk" and over.args
                        and isinstance(over.args[0], ast.Constant) and when == "talk:%s" % over.args[0].value):
                    return name, fn
    return None


def line_with(folder, word):
    """The first line with this in quotes, as (file, line)."""
    for name in files(folder):
        for number, line in enumerate(read(os.path.join(folder, name)).split("\n"), 1):
            if re.search(r"""(["'])%s\1""" % re.escape(word), line) and not line.lstrip().startswith("#"):
                return name, number
    return None


ENDLESS = "has a loop that never ends, so the game couldn't go on. Put a yield in it."


def endless(folder, surely=False):
    """The while loops with nothing in them that lets the game go on. `surely` leaves only the while True ones."""
    for name, tree in trees(folder).items():
        for loop in ast.walk(tree):
            if (isinstance(loop, ast.While) and (not surely or isinstance(loop.test, ast.Constant) and loop.test.value)
                    and not any(isinstance(n, (ast.Yield, ast.YieldFrom, ast.Break, ast.Return, ast.Raise)) for n in ast.walk(loop))):
                yield name, loop.lineno


MIXED = "goes through a {} one after another, but the game mixes up the order of what's in a {}. Make it a list, like %s."


def out_of_order(folder):
    """The loops where you see in which order a {} comes. Python on a laptop keeps the order and the one in the game doesn't."""
    for name, tree in trees(folder).items():
        home, made = {}, {}
        for fn in ast.walk(tree):
            if isinstance(fn, ast.FunctionDef):
                home.update((n, fn) for n in ast.walk(fn))
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict):
                for at in node.targets:
                    if on_self(at) or isinstance(at, ast.Name):
                        made[None if on_self(at) else home.get(node), on_self(at) or at.id] = node.value

        def behind(part):
            """The {} a loop goes through, also behind enumerate(DISHES.items()) or DISHES[self.level]."""
            if isinstance(part, ast.Call):
                if isinstance(part.func, ast.Attribute) and part.func.attr in ("items", "keys", "values"):
                    return behind(part.func.value)
                return behind(part.args[0]) if part.args and called(part) in ("enumerate", "list", "tuple") else None
            if isinstance(part, ast.Subscript):
                rows = behind(part.value)
                return next((row for row in rows.values if isinstance(row, ast.Dict)), None) if rows else None
            if isinstance(part, ast.Dict):
                return part
            fn, word = home.get(part), getattr(part, "id", "")
            given = fn and word in [a.arg for a in ast.walk(fn.args) if isinstance(a, ast.arg)]
            return made.get((None, on_self(part) or word)) if not given and (fn, word) not in made else made.get((fn, word))

        for node in ast.walk(tree):
            for loop in [node] if isinstance(node, ast.For) else getattr(node, "generators", []):
                rows = behind(loop.iter)
                if not rows or len(rows.keys) < 2:
                    continue
                does = [n for part in getattr(loop, "body", []) for n in ast.walk(part)]
                counted = {n.target.id for n in does if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name)}
                # it shows when each one gets a number or a place, or when they come one after another
                if (isinstance(loop.iter, ast.Call) and called(loop.iter) == "enumerate" or any(isinstance(n, (ast.Yield, ast.YieldFrom)) for n in does)
                        or any(isinstance(n, ast.Name) and n.id in counted for call in does if isinstance(call, ast.Call) for part in call.args for n in ast.walk(part))):
                    pairs = ["(%s, %s)" % (ast.unparse(k), ast.unparse(v)) for k, v in list(zip(rows.keys, rows.values))[:2] if k]
                    like = "[%s]" % ", ".join(pairs).replace("'", '"')
                    yield problem(folder, name, loop.iter.lineno, MIXED % (like if len(like) < 60 else '[("first", 1), ("second", 2)]'))


def rel(folder, name=""):
    """The path from the repo's top folder, with forward slashes, so VS Code can link to it."""
    return os.path.relpath(os.path.join(folder, name), REPO).replace(os.sep, "/").rstrip("/")


def problem(folder, name, line, rest):
    """One mistake the way the terminal and the box over the game both show it."""
    where = "%s line %s" % (name, line) if line else name
    return {"say": "%s %s" % (where, rest), "code": code_at(folder, name, line) if line else "",
            "link": "%s:%s" % (rel(folder, name), line) if line else rel(folder, name) if name else rel(folder)}


def crash(folder, when, error, traceback="", has=()):
    """Something the island did stopped it while the game was running. `has` is every spot on its map."""
    for slip in list(too_early(folder)) if "'_add'" in error else list(two_islands(folder)) if "already handled by" in error else ():
        return slip
    frames = [(n + ".py", int(line)) for n, line in FRAME.findall(traceback) if n not in GAMES and n + ".py" in files(folder)]
    name, line = frames[-1] if frames else (None, None)
    wrong = WRONG.search(error)
    if name and wrong:
        line = line_of(folder, name, line, next((w for w in wrong.groups() if w), ""))

    found = re.match(r"(?:\w+: )?(\w+)\(\) (?:has no yield in it|never yielded)", error)
    if found:
        for other, tree in trees(folder).items():
            for fn in ast.walk(tree):
                if isinstance(fn, ast.FunctionDef) and fn.name == found.group(1):
                    return problem(folder, other, fn.lineno, "makes %s, and there's no yield in it. Put yield in front of say and the other game words." % fn.name)

    if "stopped answering" in error or "never finished importing" in error or "without finishing" in error:
        loops = list(endless(folder))
        if len(loops) == 1:
            return problem(folder, loops[0][0], loops[0][1], ENDLESS)
        at = handler(folder, when)
        rest = "never finishes, so the game couldn't go on. Look for a loop that never ends and put a yield in it."
        return problem(folder, at[0], at[1].lineno, rest) if at else problem(folder, files(folder)[0] if files(folder) else "", None, rest)

    if not name:
        # only the game's own files were running when it broke, and one of these is nearly always why
        for slip in list(for_nothing(folder)) + list(in_quotes(folder)) + list(silent(folder)) + list(too_early(folder)) + list(slips(folder)) + list(nearly(folder)) + list(lights(folder)):
            return slip
        quoted = next((line_with(folder, w) for w in re.findall(r"""["']([\w-]+)["']""", error) if line_with(folder, w)), None)
        at = handler(folder, when)
        name, line = quoted or ((at[0], at[1].lineno) if at else (None, None))
    said = in_words(folder, name, line, error, has)
    if not name and not said.name:
        return {"say": "Your island %s" % said.rest, "code": "", "link": rel(folder)}
    return problem(folder, said.name or name, said.line or line, said.rest)


def no_map(folder, wanted, near):
    """The map's name is almost one that exists, so it's a typo and not a map that isn't painted yet."""
    text = read(os.path.join(folder, "island.json"))
    line = next((n for n, row in enumerate(text.split("\n"), 1) if re.search(r'"map"\s*:', row)), None)
    return problem(folder, "island.json", line, "names the map %s, and there's no map called that. Did you mean %s?" % (wanted, near))


def brought(folder, word):
    """Every person() or thing() in the island, as the file it's in and what goes in its brackets."""
    ours = next((n for n in our_tree("grape").body if isinstance(n, ast.FunctionDef) and n.name == word), None)
    wants = [a.arg for a in ours.args.args] if ours else []
    for name, tree in trees(folder).items():
        # a function of their own with the same name is something else
        if any(isinstance(n, ast.FunctionDef) and n.name == word for n in ast.walk(tree)):
            continue
        for call in ast.walk(tree):
            if isinstance(call, ast.Call) and called(call) == word:
                yield name, {**dict(zip(wants, call.args)), **{k.arg: k.value for k in call.keywords}}


def people_in(folder):
    return brought(folder, "person")


def called_on_the_map(line):
    """The name of a line the way MAPVIS writes it, so "the round" is the_round."""
    return re.sub(r"[^a-z0-9]+", "_", line.lower()).strip("_")


def no_line(folder, who, line, has):
    """Somebody is supposed to walk along a line that isn't on the map."""
    name, at = next(((n, given["walks"].lineno) for n, given in people_in(folder)
                     if isinstance(given.get("walks"), ast.Constant) and given["walks"].value == line), (files(folder)[0], None))
    return problem(folder, name, at, "lets %s walk along %s, and there's no line called that on your map.%s" % (
        who, line, meant(called_on_the_map(line), has) or (" It has %s." % listed(sorted(has)) if has else ' Draw one in MAPVIS, or write walks="anywhere".')))


def nowhere(folder, who, spot, has):
    """Somebody or something is supposed to be at a spot that isn't on the map."""
    name, at = next(((n, given["at"].lineno) for word in ("person", "thing") for n, given in brought(folder, word)
                     if isinstance(given.get("at"), ast.Constant) and given["at"].value == spot), (files(folder)[0], None))
    return problem(folder, name, at, "puts %s at %s, and there's no spot called that on your map.%s" % (
        who, spot, meant(called_on_the_map(spot), has) or (" It has %s." % listed(sorted(has)) if has else " Make one in MAPVIS.")))


def nobody(folder, who, line):
    """A line on the map is for somebody who isn't on the island and isn't one of the people everybody can use either."""
    return problem(folder, "map/map.json", None, "has a line called %s that %s walks along, and there's nobody called that.%s" % (
        line, who, meant(who, pictures("people")) or " The names are in pictures.json."))


def no_spot(folder, spot, has):
    """The island talks about a spot that isn't on its map."""
    found = line_with(folder, spot)
    # nobody wrote that name himself, it's where somebody reads what's in board=
    board = not found and spot == "the_board" and next(((name, given["board"].lineno) for name, given in brought(folder, "island") if "board" in given), None)
    if board:
        return problem(folder, *board, 'has board= in it, and there\'s no spot called the_board on this map. Make one in MAPVIS and call it "the board".')
    name, line = found or (files(folder)[0], None)
    return problem(folder, name, line, lost(spot, has))


# ---- before the game even starts -------------------------------------------------------

def unread(folder, name, e):
    """A line python can't read at all."""
    msg, line, rows = e.msg or "", e.lineno or 1, read(os.path.join(folder, name)).split("\n")
    code = code_at(folder, name, line)
    if "tabs and spaces" in msg:
        return problem(folder, name, line, "mixes tabs and spaces at the start. Only use spaces.")
    # the spaces in front, and that can be another line than the one python stopped at
    after = re.match(r"expected an indented block after (.*?) on line (\d+)", msg)
    if isinstance(e, IndentationError) or "unindent" in msg or re.match(r"(else|elif|except)\b", code):
        found = likely.spaces(rows, line)
        has = [likely.width(row) for row in rows]
        if found and found[2]:
            return problem(folder, name, found[0], "has %d spaces in front of it and line %d has %d. They have to start at the same place." % (has[found[0] - 1], found[2], has[found[2] - 1]))
        # when the line python stopped at fits under the one with the :, it probably only starts too far to the left
        if found and not (after and likely.fits(rows, line, has[int(after.group(2)) - 1] + 4)):
            return problem(folder, name, found[0], likely.lined_up(has[found[0] - 1], found[1]))
    if after:
        over = int(after.group(2))
        if likely.width(rows[line - 1]) < likely.width(rows[over - 1]) or re.match(r"def |class |@", code):
            return problem(folder, name, over, "has nothing in it yet. Write what should happen under it, four spaces further to the right.")
        return problem(folder, name, line, "has to start further to the right if it belongs to line %d. If it doesn't, line %d has nothing in it yet." % (over, over))
    quote = re.match(r"invalid character '(.)'", msg)
    if quote:
        return problem(folder, name, line, "has a %s in it that python can't read. Type it again on your keyboard." % quote.group(1))
    if msg.startswith("positional argument follows") and re.search(r"\bat\s*=\s*\d+\s*,\s*\d+", code):
        return problem(folder, name, line, "needs brackets around the two numbers, like at=(280, 130).")
    if ("instead of '='" in msg or "cannot assign" in msg) and re.match(r"(if|elif|while)\b", code):
        return problem(folder, name, line, "has one = where it needs two, because == is how you ask if two things are the same.")
    if re.search(r"=[<>]", code):
        return problem(folder, name, line, "has the = on the wrong side. It's >= and <=.")
    found = likely.one_change(rows, line, set().union(*(words_of(m) for m in GAMES)))
    if found:
        return problem(folder, name, found[0], found[1])
    never = re.match(r"'(.)' was never closed", msg)
    other = re.match(r"closing parenthesis '(.)' does not match opening parenthesis '(.)'", msg)
    extra = re.match(r"unmatched '(.)'", msg)
    if never:
        rest = "opens a %s and never closes it." % never.group(1)
    elif other:
        rest = "opens a %s and never closes it, so one is missing in front of the %s." % (other.group(2), other.group(1))
    elif extra:
        rest = "has a %s and no bracket that goes with it." % extra.group(1)
    elif "unterminated" in msg or "EOL while" in msg or "EOF while" in msg:
        rest = "has a quote on only one side of some text. It needs one at the start and one at the end."
    elif msg.startswith("unexpected indent"):
        rest = "starts further to the right than the line over it, and that's only right under a line with a : at its end. Maybe that line is missing."
    elif msg.startswith("unindent"):
        rest = "doesn't start under any of the lines over it. It or one of them has the wrong number of spaces in front."
    elif msg.startswith("positional argument follows"):
        rest = "has its brackets in the wrong order. What has a = in it comes last."
    elif re.match(r"(else|elif)\b", code):
        rest = "has no if that it belongs to. It starts as far to the right as its if."
    elif msg.startswith("invalid syntax"):
        rest = "has something python can't read. Look for a missing quote, comma or bracket, there or on the line over it."
    else:
        rest = "has something python can't read, because of this: %s." % msg.rstrip(".?")
    return problem(folder, name, line, rest)


# what goes in the brackets of the game's words and is always a number
NUMBERS = set("x y z dx dy seconds points speed shines alpha scale angle size wide high tall rows reach step count low minus space swings hovers".split())
# these get a function right under them
OVER = ("on_talk", "on_start")


def as_text(part):
    """If it's a number with quotes around it, or a few of them."""
    if isinstance(part, (ast.Tuple, ast.List)):
        return bool(part.elts) and all(as_text(one) for one in part.elts)
    return isinstance(part, ast.Constant) and isinstance(part.value, str) and bool(re.match(r"-?\d+(\.\d+)?$", part.value))


def in_quotes(folder):
    """Numbers with quotes around them, where the game needs a real one."""
    known = {"randint": ["x", "y"], "uniform": ["x", "y"], "randrange": ["x", "y"]}
    for tree in [our_tree(m) for m in GAMES] + list(trees(folder).values()):
        for n in ast.walk(tree):
            if isinstance(n, ast.ClassDef):
                known.update((n.name, inside(f)[0]) for f in n.body if isinstance(f, ast.FunctionDef) and f.name == "__init__")
            elif isinstance(n, ast.FunctionDef):
                known[n.name] = inside(n)[0]
    for name, tree in trees(folder).items():
        for n in ast.walk(tree):
            if isinstance(n, (ast.Tuple, ast.List)):
                parts = [one for one in n.elts if as_text(one)] if any(isinstance(one, ast.Constant) and type(one.value) in (int, float) for one in n.elts) else []
            elif isinstance(n, ast.Call):
                given = list(zip(known.get(called(n), ()), n.args)) + [(k.arg, k.value) for k in n.keywords]
                parts = [part for what, part in given if as_text(part) and (what in NUMBERS or what == "at" and isinstance(part, ast.Tuple))]
            elif isinstance(n, ast.Assign):
                words = [getattr(t, "attr", None) or getattr(t, "id", None) for t in n.targets]
                parts = [n.value] if as_text(n.value) and set(words) & (NUMBERS | {"goals", "clock", "lives", "darkness"}) else []
            elif isinstance(n, ast.Subscript) and on_self(n.value) == "mouse":
                parts = [n.slice] if as_text(n.slice) else []
            elif isinstance(n, ast.Compare):
                sides = [n.left] + n.comparators
                parts = [one for one in sides if as_text(one)] if any(getattr(one, "attr", "") in ("level", "score", "x", "y") for one in sides) else []
            else:
                continue
            for part in parts:
                yield problem(folder, name, part.lineno, "has quotes around a number, so python reads it as text. Take the quotes away.")


def for_nothing(folder):
    """What python reads without a word, and it does nothing or something else than it looks like."""
    for name, tree in trees(folder).items():
        pieces = list(tokenize.generate_tokens(io.StringIO(read(os.path.join(folder, name))).readline))
        for one, after in zip(pieces, pieces[1:]):
            if one.type == after.type == tokenize.STRING and one.end[0] == after.start[0]:
                yield problem(folder, name, after.start[0], "is missing a comma between %s and %s." % (likely.short(one.string), likely.short(after.string)))
        for home in ast.walk(tree):
            inside_of = isinstance(home, ast.FunctionDef)
            for n in ast.walk(home) if inside_of else ():
                if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and called(n.value) == "island":
                    yield problem(folder, name, n.lineno, "has island inside of %s. It has to start at the very left, under everything." % home.name)
            if isinstance(home, ast.ClassDef):
                for part in home.body:
                    first = part.args.args[0].arg if isinstance(part, ast.FunctionDef) and part.args.args else "self"
                    if first != "self" and any(isinstance(n, ast.Name) and n.id == "self" for n in ast.walk(part)):
                        near = closest(first, ["self"], 0.6)
                        said = needs_self(part, name)
                        yield problem(folder, name, part.lineno, "has %s in its brackets, and it has to be self." % first if near else said.rest)
        for n in ast.walk(tree):
            if isinstance(n, ast.Expr) and isinstance(n.value, ast.Name):
                word = n.value.id
                near = closest(word, ("return", "pass", "break", "continue"), 0.7)
                if near:
                    yield problem(folder, name, n.lineno, "has %s in it. Did you mean %s?" % (word, near))
            if isinstance(n, ast.Expr):
                first = n.value.elts[0] if isinstance(n.value, ast.Tuple) and n.value.elts else n.value
                if isinstance(first, ast.Compare) and isinstance(first.ops[0], ast.Eq):
                    yield problem(folder, name, n.lineno, "has two = signs, and that only asks if two things are the same. One = is enough to change something.")
                if isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Name) and n.value.func.id in OVER:
                    yield problem(folder, name, n.lineno, "needs an @ in front of %s." % n.value.func.id)
            if isinstance(n, ast.AnnAssign) and n.value is None and not (isinstance(n.annotation, ast.Name) and n.annotation.id in CALLED):
                yield problem(folder, name, n.lineno, "has a : where an = goes.")
            if isinstance(n, (ast.For, ast.While)) and n.orelse and not any(isinstance(x, ast.Break) for x in ast.walk(n)):
                # the else of a loop isn't in the tree, so it's the last line with one over what's in there
                at = next(k for k in range(n.orelse[0].lineno, 0, -1) if code_at(folder, name, k).startswith("else"))
                yield problem(folder, name, at, "belongs to the for and not to an if. Move the else and what's under it four spaces to the right.")
            for block in [getattr(n, part, None) for part in ("body", "orelse")]:
                for one, after in zip(block, block[1:]) if isinstance(block, list) else ():
                    if isinstance(one, ast.Return) and not isinstance(after, ast.FunctionDef):
                        before = block[block.index(one) - 1] if block.index(one) else None
                        yield problem(folder, name, one.lineno, "ends the function, so line %d never runs. %s" % (
                            after.lineno, "Move the return four spaces to the right, and then it belongs to the if." if isinstance(before, ast.If) else "Take the return away or put it further down."))


def taken(folder):
    """A line under the class that has the name of something every game can do, like goal, so it means nothing or breaks that."""
    game = next((n for n in our_tree("minigame").body if isinstance(n, ast.ClassDef) and n.name == "Game"), None)
    does = {f.name for f in game.body if isinstance(f, ast.FunctionDef) and not f.name.startswith("_")} if game else set()
    for name, home in games(folder):
        for n in home.body:
            word = n.targets[0].id if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) else ""
            if word in does:
                near = closest(word, of_a_game() - does, 0.85)
                yield problem(folder, name, n.lineno, "makes %s, and every game calls that %s. Write it the same way." % (word, near) if near
                              else "calls something %s, and that's already something every game can do. Take another name." % word)


def quiet_words(folder):
    """Game words with no yield in front, which do nothing and never say so."""
    for name, tree in trees(folder).items():
        mine = {a.asname or a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module == "vine" for a in n.names}
        for node in ast.walk(tree):
            if not isinstance(node, ast.Expr) or not isinstance(node.value, ast.Call):
                continue
            f = node.value.func
            word = f.id if isinstance(f, ast.Name) and f.id in mine else (
                f.attr if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "vine" else "")
            if word == "until":
                yield problem(folder, name, node.lineno, "has until on its own, so nobody says that line. Put it in the brackets of say, like yield say(until(...)).")
            elif word:
                yield problem(folder, name, node.lineno, "has %s without yield in front, so it does nothing." % word)


def yields(fn):
    """If a function has a yield of its own, which means it does nothing until something starts it."""
    look = list(fn.body)
    while look:
        n = look.pop()
        if isinstance(n, (ast.Yield, ast.YieldFrom)):
            return True
        if not isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Lambda)):
            look.extend(ast.iter_child_nodes(n))
    return False


def on_self(node):
    """The word after self. in self.word, or an empty string."""
    return node.attr if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "self" else ""


# what the game calls in a member's class, and it always puts the same things in the brackets
ASKED = ("start", "play", "update", "press", "click", "time_up", "demo")


def games(folder):
    """The classes of the island that are games, as (file, class)."""
    known, found = {"Game"}, trees(folder)
    homes = [(name, n) for name, tree in found.items() for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
    for _ in homes:
        known |= {home.name for _, home in homes if known & {b.id for b in home.bases if isinstance(b, ast.Name)}}
    return [(name, home) for name, home in homes if home.name in known]


def silent(folder):
    """What a game can get wrong without anything breaking, or breaks where nobody can see which line it was."""
    theirs = {f.name: inside(f)[0] for n in our_tree("minigame").body if isinstance(n, ast.ClassDef) and n.name == "Game"
              for f in n.body if isinstance(f, ast.FunctionDef)}
    for name, home in games(folder):
        mine = {f.name: f for f in home.body if isinstance(f, ast.FunctionDef)}
        for word in ASKED:
            fn, needs = mine.get(word), theirs.get(word, [])
            if fn and [a.arg for a in fn.args.args][:1] == ["self"] and not fn.args.vararg and not len(inside(fn)[1]) <= len(needs) <= len(inside(fn)[0]):
                gone = [a for a in needs if a not in inside(fn)[0]]
                yield problem(folder, name, fn.lineno, "%s in its brackets. Write it like def %s(%s):" % (
                    "needs %s" % listed(gone) if gone else "has too much", word, ", ".join(["self"] + needs)))
        for word, why in (("start", "It"), ("update", "It runs 60 times a second and")):
            if word in mine and yields(mine[word]):
                yield problem(folder, name, mine[word].lineno, "has a yield in %s, so %s never does anything. %s can't wait, so put whatever waits into play." % (word, word, why))
        # a helper can hand it on with return, and then the yield is where the helper gets called
        waited = [n.value for n in ast.walk(home) if isinstance(n, (ast.Yield, ast.Return))]
        for call in ast.walk(home):
            if isinstance(call, ast.Call) and on_self(call.func) in ("clicked", "until") and call not in waited:
                yield problem(folder, name, call.lineno, "has self.%s() without yield in front, so it never waits. Write yield self.%s()." % (
                    call.func.attr, call.func.attr))
        click = [a.arg for a in mine["click"].args.args] if "click" in mine else []
        if len(click) != 4 or any(isinstance(n, ast.Attribute) and n.attr == "clicks" for n in ast.walk(home)):
            continue
        # what the click gets compared with has to be something that can be clicked
        asked = {on_self(side) for n in ast.walk(mine["click"]) if isinstance(n, ast.Compare)
                 and any(isinstance(s, ast.Name) and s.id == click[3] for s in [n.left] + n.comparators) for side in [n.left] + n.comparators}
        for part in ast.walk(home):
            if (isinstance(part, ast.Assign) and isinstance(part.value, ast.Call) and called(part.value) == "Actor"
                    and asked & {on_self(t) for t in part.targets} - {""} and "clicks" not in [k.arg for k in part.value.keywords]):
                yield problem(folder, name, part.lineno, "makes self.%s, and nobody can click on it yet. Put clicks=True in its brackets." % on_self(part.targets[0]))


def too_early(folder):
    """Something for the screen that gets made while the file is only being read."""
    actors = set(ACTORS) | {n.name for tree in trees(folder).values() for n in ast.walk(tree) if isinstance(n, ast.ClassDef) and "Actor" in [getattr(b, "id", "") for b in n.bases]}
    for name, tree in trees(folder).items():
        todo, word = list(tree.body), ""
        while todo:
            node = todo.pop()
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                word = node.targets[0].id
            if isinstance(node, ast.Call) and called(node) in actors:
                yield problem(folder, name, node.lineno, "makes %s outside of a function, and there's no game yet that it could be in. Make it in start, like self.%s = %s(...)." % (
                    "an " + called(node) if called(node) == "Actor" else "a " + called(node), (word or called(node)).lower(), called(node)))
            elif not isinstance(node, (ast.FunctionDef, ast.Lambda)):
                todo += ast.iter_child_nodes(node)


def two_islands(folder):
    """Somebody copied a small game with its last line, and the island has one of those already."""
    calls = sorted((name != "island.py", name, call.lineno) for name, tree in trees(folder).items() for call in ast.walk(tree)
                   if isinstance(call, ast.Call) and called(call) == "island")
    for _, name, line in calls[1:]:
        yield problem(folder, name, line, "calls island() a second time, and there can only be one. Take this one out, because the one in %s stays." % calls[0][1])


def lights(folder):
    """What goes wrong with darkness and shines. Most of it breaks nothing, it only looks like the light doesn't work."""
    for name, home in games(folder):
        words, first = {}, None
        for node in ast.walk(home):
            got = [(k.arg, k.value) for k in node.keywords] if isinstance(node, ast.Call) else [
                (getattr(t, "id", None) or getattr(t, "attr", None), node.value) for t in node.targets] if isinstance(node, ast.Assign) else []
            for word, value in got:
                if word == "shines":
                    first = first or value.lineno
                for said in value.values if isinstance(value, ast.Dict) else [value]:
                    if not isinstance(said, ast.Constant):
                        words.setdefault(word, None)
                        continue
                    number = type(said.value) in (int, float)
                    words[word] = said if number else words.get(word)
                    if word == "darkness" and not (number and 0 <= said.value <= 1):
                        yield problem(folder, name, said.lineno, "gives darkness %r, and it only goes from 0, which is day, to 1, which is black. Try darkness = 0.9." % (said.value,))
                    if word == "shines" and not (number and said.value >= 0):
                        yield problem(folder, name, said.lineno, "gives shines %r, and it's how far the light goes in pixels. Try shines=60." % (said.value,))
        if "darkness" in words:
            continue
        wrote = next(((w, n) for w, n in words.items() if n and w and (w.lower().startswith("dark") or closest(w, ["darkness"], 0.75))), None)
        if wrote:
            yield problem(folder, name, wrote[1].lineno, "has %s = %s, and the game's word for that is darkness." % (wrote[0], wrote[1].value))
        elif first:
            yield problem(folder, name, first, "makes something that shines, but it's day, so nobody can see the light. Write darkness = 0.9 under the title of your game.")


def nearly(folder):
    """A word in the brackets of an Actor that's nearly one of ours. Nothing breaks, because a picture remembers whatever it gets."""
    found, actor = trees(folder), next((n for n in our_tree("minigame").body if isinstance(n, ast.ClassDef) and n.name == "Actor"), None)
    ours = attributes(actor) - {f.name for f in actor.body if isinstance(f, ast.FunctionDef)} if actor else set()
    parts = [n for tree in found.values() for n in ast.walk(tree)]
    actors = {"Actor"} | {n.name for n in parts if isinstance(n, ast.ClassDef) and "Actor" in [getattr(b, "id", "") for b in n.bases]}
    # what they look at somewhere is a word of their own
    own = {n.attr for n in parts if isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Load)}
    # and the little key over somebody has a few words that no other picture has
    own |= {word for n in our_tree("minigame").body if isinstance(n, ast.ClassDef) and n.name == "KeyPlate" for word in attributes(n)}
    for name, tree in found.items():
        for n in ast.walk(tree):
            for t in n.targets if isinstance(n, ast.Assign) else ():
                near = closest(t.attr, ours, 0.8) if isinstance(t, ast.Attribute) and not on_self(t) and t.attr not in ours | own else ""
                if near:
                    yield problem(folder, name, n.lineno, "gives %s a value, and the game's word for that is %s." % (t.attr, near))
            for k in n.keywords if isinstance(n, ast.Call) and called(n) in actors else ():
                near = closest(k.arg, ours, 0.8) if k.arg and k.arg not in ours | own else ""
                if near:
                    yield problem(folder, name, k.value.lineno, "writes %s in the brackets of %s, and the game's word for that is %s." % (k.arg, called(n), near))


def slips(folder):
    """The brackets that are easy to mix up in a game. The game breaks a little later, and then it can't say where."""
    found = trees(folder)
    for name, tree in found.items():
        for home in ast.walk(tree):
            if not isinstance(home, ast.ClassDef):
                continue
            mine = {f.name: f for f in home.body if isinstance(f, ast.FunctionDef)}
            for part in home.body:
                word = part.targets[0].id if isinstance(part, ast.Assign) and isinstance(part.targets[0], ast.Name) else ""
                text = word and isinstance(part.value, ast.Constant) and isinstance(part.value.value, str)
                if word == "goals" and isinstance(part.value, ast.Constant) and isinstance(part.value.value, (int, float)):
                    yield problem(folder, name, part.lineno, "needs three numbers for goals, like goals = (30, 60, 120).")
                if word == "controls" and text:
                    yield problem(folder, name, part.lineno, 'needs a list for controls, like controls = [("arrows", "run")].')
            for node in ast.walk(home):
                if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                    fn = mine.get(on_self(node.value.func))
                    if fn and yields(fn):
                        yield problem(folder, name, node.lineno, "calls self.%s() on its own, so it never starts. It has a yield in it, so write %s." % (
                            fn.name, started(fn)))
                if not isinstance(node, ast.Call) or not node.args:
                    continue
                for k in node.keywords:
                    if k.arg == "do" and isinstance(k.value, ast.Call) and on_self(k.value.func) in mine:
                        fn = mine[on_self(k.value.func)]
                        yield problem(folder, name, k.value.lineno, "has () after self.%s, but do needs only the name. Take the () away." % fn.name)
                word, last = on_self(node.func), node.args[min(1, len(node.args) - 1)]
                if word in ("every", "after") and isinstance(last, ast.Call):
                    fn = mine.get(on_self(last.func))
                    if fn and not any(isinstance(n, ast.Return) and n.value for n in ast.walk(fn)):
                        yield problem(folder, name, last.lineno, "has () after self.%s, but %s() needs only the name. Take the () away." % (fn.name, word))
                if word == "run" and mine.get(on_self(node.args[0])):
                    fn = mine[on_self(node.args[0])]
                    yield problem(folder, name, node.args[0].lineno, "has no () after self.%s, and run() needs them. Write %s." % (fn.name, started(fn)))
    # a class for a game has to say that it's a game
    games = {n.id for tree in found.values() for part in ast.walk(tree)
             for n in ([k.value for k in part.keywords if k.arg == "game"] if isinstance(part, ast.Call) and called(part) == "island"
                       else [part.value.func] if isinstance(part, ast.Yield) and isinstance(part.value, ast.Call) else [])
             if isinstance(n, ast.Name)}
    for name, tree in found.items():
        for part in tree.body:
            if isinstance(part, ast.ClassDef) and part.name in games and not part.bases:
                yield problem(folder, name, part.lineno, "makes %s, but never says it's a game. Write class %s(Game):" % (part.name, part.name))


def too_big(folder):
    """The words of python that only the big one on a laptop has. The game would stop there, and no test would."""
    found = trees(folder)
    own = {n.name for tree in found.values() for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    for name, tree in found.items():
        for node in ast.walk(tree):
            home, words = "", []
            if isinstance(node, ast.ImportFrom) and node.module in SMALL:
                home, words = node.module, [a.name for a in node.names]
            elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in LIBRARY:
                home, words = node.value.id, [node.attr]
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr not in own:
                home, words = "str", [node.func.attr]
            for word in words:
                if home and word != "*" and word not in SMALL[home].split() and word in dir(str if home == "str" else __import__(home)):
                    yield problem(folder, name, node.lineno, "uses %s, and the small python in the game doesn't have that. %s" % (
                        "." + word if home == "str" else "%s.%s" % (home, word), INSTEAD.get(word, "Write it another way.")))


def started(fn):
    return "self.run(self.%s(%s))" % (fn.name, ", ".join(inside(fn)[1]))


def strangers(folder):
    """Somebody person() was asked for that the game has no picture of, who just never shows up."""
    there = pictures("people")
    for name, given in people_in(folder) if there else ():
        asked = given.get("picture", given.get("name"))
        if isinstance(asked, ast.Constant) and asked.value not in there:
            yield problem(folder, name, asked.lineno, "asks for a person who looks like %s, and there isn't one.%s" % (
                asked.value, meant(str(asked.value), there) or " The names are in pictures.json."))


def lost_lines(folder):
    """Who walks along a line that isn't there, and whose line it is that nobody walks. Only an island with its own map has any."""
    try:
        its = json.loads(read(os.path.join(folder, "map", "map.json")))
    except ValueError:
        return
    lines = {p["name"]: p.get("meta") or {} for p in its.get("paths") or [] if p.get("kind") == "walk"}
    there = pictures("people") + [a["name"] for a in its.get("anchors") or [] if a.get("placement")]
    for _, given in people_in(folder):
        who, line = [part.value if isinstance(part, ast.Constant) else None for part in (given.get("name"), given.get("walks"))]
        there.append(who)
        if isinstance(line, str) and line != "anywhere" and called_on_the_map(line) not in lines:
            yield no_line(folder, who or "somebody", line, list(lines))
    for line, meta in lines.items():
        if meta.get("all_day") is True and meta.get("who") and meta["who"] not in there:
            yield nobody(folder, meta["who"], line)


def lost_spots(folder):
    """Who and what is at a spot that isn't there. Only an island with its own map has any."""
    try:
        has = [a["name"] for a in json.loads(read(os.path.join(folder, "map", "map.json"))).get("anchors") or []]
    except ValueError:
        return
    for word in ("person", "thing"):
        for _, given in brought(folder, word):
            who, spot = [part.value if isinstance(part, ast.Constant) else None for part in (given.get("name"), given.get("at"))]
            if isinstance(spot, str) and spot not in has and called_on_the_map(spot) not in has:
                yield nowhere(folder, who or "somebody", spot, has)


# the place that's described under GAME in paint.txt, and the ones MAPVIS gives year 2, 3 and 4
STAGE = re.compile(r"stage(-[2-4])?")


def lost_places(folder):
    """A scene that is no place in the game and no painting in the art folder."""
    there, art = pictures("places"), os.path.join(folder, "art")
    own = {os.path.splitext(name)[0] for name in os.listdir(art)} if os.path.isdir(art) else set()
    found = trees(folder)
    for name, tree in found.items() if there else ():
        for home in ast.walk(tree):
            for part in home.body if isinstance(home, ast.ClassDef) else ():
                if not isinstance(part, ast.Assign) or [t.id for t in part.targets if isinstance(t, ast.Name)] != ["scene"]:
                    continue
                for said in part.value.values if isinstance(part.value, ast.Dict) else [part.value]:
                    word = said.value if isinstance(said, ast.Constant) else None
                    # a stage without a painting is a gray room
                    if isinstance(word, str) and word not in there and word not in own and not STAGE.fullmatch(word) and not cut(found, word):
                        yield problem(folder, name, said.lineno, no_place(word, there, manifest.read(folder).from_mapvis))


# what a thing on the screen can turn around
JOINTS = ("left", "right", "top", "bottom", "middle")


def played(tree):
    """Every move the game asks for, as (the call, the word in it, the pictures of whoever does it). None is one of them when nobody can know that."""
    # who each self.girl is, when that's always the same picture
    looks = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call):
            call, looks_like = n.value, None
            if called(call) in ("Actor", "player"):
                at = 0 if called(call) == "Actor" else 2
                said = next((k.value for k in call.keywords if k.arg == "picture"), call.args[at] if len(call.args) > at else None)
                looks_like = said.value if isinstance(said, ast.Constant) and isinstance(said.value, str) else "thor" if said is None and at else None
            for t in n.targets:
                if on_self(t):
                    looks.setdefault(on_self(t), set()).add(looks_like)
    for call in ast.walk(tree):
        if isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and called(call) == "play" and call.args and isinstance(call.args[0], ast.Constant):
            if isinstance(call.args[0].value, str):
                yield call, call.args[0].value, looks.get(on_self(call.func.value), {None})


def lost_moves(folder, shown=None):
    """A move that nobody wrote a line for, and one that the whole game gets asked for."""
    isle = shown or manifest.read(folder)
    moves = [name.rsplit("-", 1) for name in isle.moves]
    mine = [(name, home.lineno, home.end_lineno) for name, home in games(folder)]
    for name, tree in trees(folder).items():
        for call in ast.walk(tree):
            if not isinstance(call, ast.Call):
                continue
            for k in call.keywords:
                if k.arg == "joint" and isinstance(k.value, ast.Constant) and isinstance(k.value.value, str) and k.value.value not in JOINTS:
                    yield problem(folder, name, k.value.lineno, 'has joint="%s", and it can only be "left", "right", "top", "bottom" or "middle". You can also count the pixels from the top left corner of the picture, like joint=(4, 12).' % k.value.value)
        for call, word, who in played(tree):
            if isinstance(call.func.value, ast.Name) and call.func.value.id == "self" and any(f == name and a < call.lineno <= b for f, a, b in mine):
                yield problem(folder, name, call.lineno, 'has self.play("%s"), and self is the whole game. Say who does it, like self.%s.play("%s").' % (word, an_actor(tree), word))
                continue
            if None in who and word not in [move for _, move in moves] or None not in who and not any([one, word] in moves for one in who):
                one = on_self(call.func.value) if None in who else sorted(who)[0]
                yield problem(folder, name, call.lineno, no_move(word, one or "it", [move for whose, move in moves if None in who or whose in who], isle.from_mapvis))


def written(node):
    """The names that are written out right there, also when it's one of a few."""
    if isinstance(node, ast.IfExp):
        return written(node.body) + written(node.orelse)
    if isinstance(node, (ast.List, ast.Tuple)):
        return [one for part in node.elts for one in written(part)]
    if isinstance(node, ast.Call) and called(node) in ("choice", "pick", "shuffled") and node.args:
        return written(node.args[0])
    return [node] if isinstance(node, ast.Constant) and isinstance(node.value, str) else []


def handed(call, at, word):
    """What a call gets for one of the words in its brackets, as the names in there."""
    return written(next((k.value for k in call.keywords if k.arg == word), call.args[at] if len(call.args) > at else None))


def own_pictures(isle, found):
    """The names of the pictures only this island has. None when it makes some of them up while it runs, so nobody can know them."""
    names, strips = {"thor", "stage"}, ["%s-%d.png" % move for move in isle.moves.items()]
    for call in [n for tree in found.values() for n in ast.walk(tree) if isinstance(n, ast.Call) and called(n) == "pictures"]:
        said = handed(call, 3, "names")
        if not said:
            return None
        names.update(word for one in said for word in one.value.split())
    return names.union(isle.gray, [f[:-4] for f in isle.art if f not in strips])


def lost_names(folder, shown=None):
    """A sound, an instrument, a note or a picture that isn't there. Most of them only stop the game when it gets to that line, and a test can miss it."""
    isle, found = shown or manifest.read(folder), trees(folder)
    own, tones = own_pictures(isle, found), manifest.LISTS["instrument"]
    # the ones it may play. most games have none
    here = os.path.basename(os.path.abspath(folder))
    may = tones if here in manifest.LISTS["music"] else manifest.LISTS["dance_drum"] if here in manifest.LISTS["dance"] else []
    shared = pictures("things") + pictures("people") + pictures("places")
    # a function of their own can have the same name as one of ours
    mine = {n.name for tree in found.values() for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    for name, tree in found.items():
        for node in ast.walk(tree):
            plays, notes, shows = [], [], []
            if isinstance(node, ast.Call) and called(node) not in mine:
                word, home = called(node), node.func.value if isinstance(node.func, ast.Attribute) else None
                # vine has a say and a sound too, and those don't belong to a game
                vines = home is None or isinstance(home, ast.Name) and home.id in GAMES
                if word == "sound":
                    said = None if vines else isle.said
                    among = manifest.sounds(said)
                    yield from (problem(folder, name, one.lineno, no_sound(one.value, said)) for one in handed(node, 0, "name")
                                if one.value not in among and one.value.replace("-", "_") not in among)
                elif word in ("drum", "voice") and not vines:
                    plays = handed(node, 0, "name" if word == "drum" else "instrument")
                elif word == "note" and not vines:
                    notes, plays = handed(node, 0, "note"), handed(node, 2, "instrument")
                elif word == "tune":
                    notes = handed(node, 0, "text")
                elif word == "music" and node.args and isinstance(node.args[0], ast.Dict):
                    # two of the same are "clarinet" and "clarinet 2"
                    plays = [ast.copy_location(ast.Constant(one.value.split()[0]), one) for one in written(ast.List(node.args[0].keys)) if one.value.strip()]
                    notes = written(ast.List(node.args[0].values))
                elif word in ("Actor", "Ball"):
                    shows = handed(node, 0, "picture") + handed(node, 99, "holds")
                elif word in ("player", "say") and not vines:
                    shows = handed(node, 2, "picture")
            elif isinstance(node, ast.Assign):
                for spot in node.targets:
                    word = getattr(spot, "id", None) or getattr(spot, "attr", None)
                    if word == "instruments":
                        plays = [ast.copy_location(ast.Constant(one), node.value) for part in written(node.value) for one in part.value.split()]
                    elif word == "sounds_like":
                        # the game goes on without it, so nobody would notice
                        at_all = node.value.values if isinstance(node.value, ast.Dict) else [node.value]
                        yield from (problem(folder, name, one.lineno, no_air(one.value)) for part in at_all for one in written(part) if one.value not in manifest.LISTS["air"])
                    elif word == "backs" and isinstance(node.value, (ast.List, ast.Tuple)):
                        shows = [one for back in node.value.elts if isinstance(back, (ast.List, ast.Tuple)) and back.elts for one in written(back.elts[0])]
                    elif word in ("picture", "holds") and isinstance(spot, ast.Attribute) and not on_self(spot):
                        shows = written(node.value)
            # one line gets told once
            for one in [one for one in plays if one.value not in may][:1]:
                yield problem(folder, name, one.lineno, no_instruments(one.value) if one.value in tones or not may else no_such("instrument", one.value, may))
            for one in notes:
                for word in one.value.split():
                    word = re.split(r"[*/]", word)[0]
                    if word not in ("|", "-", "x", "") and not re.fullmatch(r"[A-G][#b]*\d", word):
                        yield problem(folder, name, one.lineno, no_note(word))
            yield from (problem(folder, name, one.lineno, no_picture(folder, one.value, own, isle.from_mapvis)) for one in shows
                        if own is not None and one.value not in own and one.value not in shared)


def gray_parts(folder, isle):
    """If the place of the game is a gray room, and the names of the things that are gray boxes."""
    found = trees(folder)
    room = any(
        isinstance(n, ast.Constant) and isinstance(n.value, str) and STAGE.fullmatch(n.value) and "%s.png" % n.value not in isle.art
        for tree in found.values() for part in ast.walk(tree)
        if isinstance(part, ast.Assign) and "scene" in [t.id for t in part.targets if isinstance(t, ast.Name)] for n in ast.walk(part.value))
    return room, [n for n in manifest.still_gray(isle) if not cut(found, n)]


def still_gray(folder, isle):
    """How much of the game isn't painted yet, as one sentence, or an empty string when all of it is."""
    room, names = gray_parts(folder, isle)
    few = names if len(names) < 7 else names[:5] + ["%d more" % (len(names) - 5)]
    boxes = "%s still gray and %s to be painted: %s." % (
        "1 thing is" if len(names) == 1 else "%d things are" % len(names), "has" if len(names) == 1 else "have", listed(few)) if names else ""
    moves = manifest.unpainted(isle)
    hops = "%s painted yet and only %s: %s." % (
        "1 move isn't" if len(moves) == 1 else "%d moves aren't" % len(moves), "hops" if len(moves) == 1 else "hop", listed(moves)) if moves else ""
    return " ".join(filter(None, ["The place of the game is a gray room until it's painted." if room else "", boxes, hops]))


def years_made(folder, isle):
    """How many school years somebody made something for, like a badge, a line of the host or a rule in the game."""
    said, last = isle.said, [1]

    def many(value, more=0):
        """What goes up to year 3 is a list of three, or a dict with a 3 in it."""
        if isinstance(value, ast.Dict):
            last.extend(k.value for k in value.keys if isinstance(k, ast.Constant) and type(k.value) is int)
        elif isinstance(value, (ast.List, ast.Tuple, list)):
            last.append(len(value if isinstance(value, list) else value.elts) + more)

    def asks(node):
        return isinstance(node, ast.Attribute) and node.attr == "level" or isinstance(node, ast.Name) and node.id == "level"
    many(list(said["badges"]) if isinstance(said.get("badges"), dict) else None)
    many(said.get("later_years"), 1)
    for value in said["people_say"].values() if isinstance(said.get("people_say"), dict) else ():
        many(value)
    for tree in trees(folder).values():
        tables = {t.id: node.value for node in tree.body if isinstance(node, ast.Assign) for t in node.targets if isinstance(t, ast.Name)}
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and called(node) == "island":
                for word in node.keywords:
                    if isinstance(word.value, ast.Dict) or word.arg == "badges":
                        many(word.value)
            elif isinstance(node, ast.Compare) and asks(node.left) and isinstance(node.comparators[0], ast.Constant) and type(node.comparators[0].value) is int:
                last.append(node.comparators[0].value + isinstance(node.ops[0], (ast.Gt, ast.LtE)))
            elif isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
                at = node.slice
                if asks(at):
                    many(tables.get(node.value.id), -1)
                elif isinstance(at, ast.BinOp) and isinstance(at.op, ast.Sub) and asks(at.left):
                    many(tables.get(node.value.id))
    return min(4, max(last))


def too_many_years(folder, isle):
    """One sentence for somebody who made more years than people get to play, or an empty string."""
    made, seen = years_made(folder, isle), manifest.years(isle.folder, isle.said)
    return "" if made <= seen else 'You made %d years, but people only play %s, because it\'s a class. If you can really take it every year, write "every_year": true in island.json.' % (
        made, "the first one" if seen == 1 else "%d of them" % seen)


def unwritten(folder):
    """The sentences that nobody has written in an island.json yet, as one problem in a list, or an empty list."""
    isle = manifest.read(folder)
    says = "" if isle.faults else manifest.still_needs(isle)
    rows = enumerate(read(os.path.join(folder, "island.json")).split("\n"), 1) if says else ()
    # the first one of the questions that are in there
    line = next((n for n, row in rows if any(manifest.QUESTION.match(json.loads(text)) for text in re.findall(r'"(?:[^"\\]|\\.)*"', row))), None)
    return [{"say": says, "code": "", "link": rel(folder, "island.json") + (":%d" % line if line else "")}] if says else []


def unheard(folder):
    """What's wrong without anybody noticing, because the game goes on without it: names that aren't there, fields of island.json nobody reads, and years nobody gets to play."""
    isle = manifest.read(folder)
    years = too_many_years(folder, isle)
    return list(lost_names(folder)) + in_the_json(folder, [f for f in isle.faults if f != manifest.NO_MAP % isle.at]) + (
        [{"say": years, "code": "", "link": rel(folder, "island.json")}] if years else [])


def cut(found, word):
    """If one of the island's own pictures gets that name from pictures()."""
    return any(word in n.value.split() for tree in found.values() for call in ast.walk(tree)
               if isinstance(call, ast.Call) and called(call) == "pictures"
               for n in ast.walk(call) if isinstance(n, ast.Constant) and isinstance(n.value, str))


def last_days(folder):
    """The lines with a date in them that nobody would take out after that day."""
    for name in files(folder):
        for line, rest in dates.in_python(read(os.path.join(folder, name))):
            yield problem(folder, name, line, rest)


def written_out(folder):
    """The names, rooms and times of this school year that somebody typed, when there's a word in { } for them."""
    try:
        said = manifest.answered(json.loads(read(os.path.join(folder, "island.json")))) or {}
        own = manifest.wants(os.path.basename(folder), said).own
    except (ValueError, TypeError, AttributeError):
        # that has its own sentence already
        return
    for name in files(folder):
        for line, rest in this_year.in_python(read(os.path.join(folder, name)), own):
            yield problem(folder, name, line, rest)
    if "format" not in said:
        yield from in_the_json(folder, this_year.in_json(said, manifest.called(folder) + "/island.json", own))


def in_the_code(folder, shown=None):
    """What can be seen to be wrong just by reading the files. shown is the island together with what MAPVIS has for it, when the game shows it that way."""
    out = []
    for name in files(folder):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                compile(read(os.path.join(folder, name)), name, "exec")
        except SyntaxError as e:
            out.append(unread(folder, name, e))
        except ValueError:
            out.append(problem(folder, name, None, "has something in it that isn't text, so python can't read it."))
    for name, tree in trees(folder).items():
        for node in ast.walk(tree):
            for part in node.body if isinstance(node, ast.ClassDef) else ():
                if isinstance(part, ast.FunctionDef) and not part.args.args and not part.args.vararg and not part.decorator_list:
                    said = needs_self(part, name)
                    out.append(problem(folder, name, said.line, said.rest))
    out += [problem(folder, name, line, ENDLESS) for name, line in endless(folder, surely=True)]
    return out + list(for_nothing(folder)) + list(in_quotes(folder)) + list(taken(folder)) + list(quiet_words(folder)) + list(silent(folder)) + list(too_early(folder)) + list(two_islands(folder)) + list(too_big(folder)) + list(slips(folder)) + list(nearly(folder)) + list(lights(folder)) + list(strangers(folder)) + list(lost_places(folder)) + list(lost_lines(folder)) + list(lost_moves(folder, shown)) + list(lost_spots(folder)) + list(last_days(folder)) + list(lost_names(folder, shown)) + list(written_out(folder))


def in_the_json(folder, faults):
    """The same for what manifest.py found in the folder, with the line of island.json when it's about one."""
    at, text, out = manifest.called(folder), read(os.path.join(folder, "island.json")), []
    there = {p for f in manifest.walk(folder) for p in (f, os.path.dirname(f)) if p}
    for fault in faults:
        if fault.startswith("%s/island.json has a mistake" % at):
            try:
                json.loads(text)
            except ValueError as e:
                out.append(broken_json(folder, text, e))
            continue
        line = None
        if "island.json" in fault:
            # what's wrong is in quotes in the sentence and in the file, so that's the line it's on
            words, rows = re.findall(r'"([^"]+)"', fault.split("like this:")[0]), text.split("\n")
            dated = re.search(r'\{"text": (".+"), "until": ', fault)
            line = next((n for n, row in enumerate(rows, 1) if dated and dated[1] in row), None) or next((n for word in words for sign in ('"%s"\\s*:', '"%s"') for n, row in enumerate(rows, 1)
                         if re.search(sign % re.escape(word), row)), None)
        # the longest one it talks about, so a picture comes before the folder it's in
        about = max((p for p in there if "%s/%s" % (at, p) in fault), key=len, default="island.json" if line else "")
        out.append({"say": fault, "code": code_at(folder, "island.json", line),
                    "link": "%s:%s" % (rel(folder, "island.json"), line) if line else rel(folder, about)})
    return out


def broken_json(folder, text, e):
    rows = text.split("\n")
    # python points at where it gave up, and the mistake is nearly always on the line before that
    before = e.lineno
    if not rows[e.lineno - 1][:e.colno - 1].strip():
        before -= 1
        while before > 1 and not rows[before - 1].strip():
            before -= 1
    if e.msg.startswith("Expecting ','"):
        return problem(folder, "island.json", before, "needs a comma at the end.")
    if e.msg.startswith(("Expecting property name", "Illegal trailing comma")):
        return problem(folder, "island.json", before, "has a comma at the end, and the last one never gets a comma.")
    if e.msg.startswith("Expecting ':'"):
        return problem(folder, "island.json", e.lineno, "needs a : between the name and what it is.")
    if e.msg.startswith(("Unterminated string", "Invalid control character")):
        return problem(folder, "island.json", e.lineno, "starts something with a quote and never ends it.")
    if e.msg.startswith("Expecting value"):
        if rows[before - 1].rstrip().endswith(","):
            return problem(folder, "island.json", before, "has a comma at the end, and the last one never gets a comma.")
        return problem(folder, "island.json", e.lineno, "has something in it that isn't in quotes, or nothing after the :.")
    return problem(folder, "island.json", e.lineno, "can't be read. Look for a missing quote, comma or bracket, there or on the line over it.")
