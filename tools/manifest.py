"""What's wrong with an island's folder, in sentences that say what to do about it.

    python tools/manifest.py islands/chess     looks at one island
    python tools/manifest.py                   looks at every island in islands/

Somebody who builds the game reads the same sentences, so when this has nothing to
say the game takes your island. Everything an island.json can have in it, and every
word that can go there, is in tools/words.json.
"""
import hashlib
import json
import os
import re
import struct
import sys
from types import SimpleNamespace

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from tools import button, dates  # noqa: E402  (needs the path line above)

# the engine writes these lists and tools/sync.py copies them here
with open(os.path.join(REPO, "tools", "words.json"), encoding="utf-8") as _file:
    _all = json.load(_file)
BLOCKS, LIKE, ALSO, WORDS, SPOTS = (_all[k] for k in ("blocks", "like", "also", "words", "spots"))
LISTS = dict(WORDS, spot=[s["id"] for s in SPOTS])


def sounds(said=None):
    """Every name of a sound. A minigame knows a few more, and its island can have words of its own, so give it what's in the island.json for those."""
    names = LISTS["sound"] + LISTS["other_sound"]
    if said is None:
        return names
    # when they stand in the wrong place that's one mistake, and somebody hears about it once
    own = [block.get("game_sounds") for block in (said, said.get("extras")) if isinstance(block, dict)]
    return names + LISTS["game_sound"] + [word for words in own if isinstance(words, dict) for word in words]

# lower case letters, digits and single hyphens
SLUG = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
# what you can type after import
STEM = re.compile(r"[a-z_][a-z0-9_]*")
# a picture's file name is also what python calls it by
PICTURE = re.compile(r"[a-z0-9]+([_-][a-z0-9]+)*\.png")
# the most .py files one island can have, because the game gets them all at once
MAX_MODULES = 24
# the school's own two come with the game, and they have no spot on the ocean
OWN = ("panther-maw", "the-hub")
# what in "extras" is about the painting, so whoever borrows the painting needs it too
OF_THE_MAP = ("air", "now_and_then", "ground", "ground_by_color", "patches", "stairs", "dock")


# ---- one field at a time ----------------------------------------------------------------

def show(value):
    """A value on one line, the way somebody would type it."""
    return json.dumps(value, ensure_ascii=False)


def typed(value, before=""):
    """A whole island.json the way somebody would type it, with a line for every sentence."""
    row = before + "  "
    if isinstance(value, dict) and "text" not in value:
        return "{\n%s\n%s}" % (",\n".join("%s%s: %s" % (row, show(k), typed(v, row)) for k, v in value.items()), before)
    if isinstance(value, list) and len(value) > 1 and any(" " in str(v) for v in value):
        return "[\n%s\n%s]" % (",\n".join(row + show(v) for v in value), before)
    return show(value)


def _apart(a, b):
    """How many letters are different. Two that changed places are one mistake."""
    d = [[i + j if not i or not j else 0 for j in range(len(b) + 1)] for i in range(len(a) + 1)]
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[-1][-1]


def _near(word, among):
    """The word that was probably meant."""
    said = re.sub("[ _]", "-", word.lower())
    best, least = None, max(1, len(said) // 3) + 1
    for w in among:
        d = _apart(said, re.sub("[ _]", "-", w.lower()))
        if d < least:
            best, least = w, d
    return best


def _meant(word, among):
    near = _near(word, among)
    return ' Did you mean "%s"?' % near if near else ""


def _number(value):
    # True is a number to python and not to anybody else
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _value(value, shape, file, name, of=None, listed=False):
    """Everything wrong with one value. `name` is its field, and `of` is the block that field is in when that isn't clear."""
    label = '"%s"%s in %s' % (name, ' of "%s"' % of if of else "", file)
    not_like = ["%s isn't right. It has to look like this: \"%s\": %s" % (label, name, show(LIKE.get(name)))]

    def first(checks):
        """A list says what's wrong with the first line that is wrong."""
        return next(filter(None, (_value(v, s, file, name, of, True) for v, s in checks)), [])

    def word(among):
        if value in LISTS[among]:
            return []
        words = LISTS[among]
        every = "All of them are in tools/words.json." if len(words) > 12 else "It can be %s or %s." % (", ".join(words[:-1]), words[-1])
        return ['%s says "%s", and there\'s no %s called that.%s' % (label, value, among, _meant(value, words) or " " + every)]

    if isinstance(shape, list):
        if not isinstance(value, list):
            return not_like
        if len(shape) == 1:
            return first((v, shape[0]) for v in value)
        rest = shape[-1][3:] if isinstance(shape[-1], str) and shape[-1].startswith("...") else None
        each = shape[:-1] if rest else shape
        least = sum(not isinstance(s, str) or not s.endswith("?") for s in each)
        if len(value) < least or (not rest and len(value) > len(each)):
            return not_like
        checks = [(v, s.replace("?", "") if isinstance(s, str) else s) for v, s in zip(value, each)]
        return first(checks + ([(value[len(each):], rest)] if rest else []))
    if isinstance(shape, dict):
        if not isinstance(value, dict):
            return not_like
        for key, v in value.items():
            if not SLUG.fullmatch(key.replace("_", "-")):
                return ['%s has "%s" in it, and a name like that can only have small letters, numbers and hyphens in it.' % (label, key)]
            found = _value(v, shape["*"], file, key) if isinstance(v, dict) else _value(v, shape["*"], file, name, of, True)
            if found:
                return found
        return []
    if shape in BLOCKS:
        return _block(value, shape, file, name) if isinstance(value, dict) else not_like
    if shape.endswith(" or more"):
        one = shape[:-len(" or more")]
        return _value(value, [one] if value and isinstance(value, list) else one, file, name, of, listed)
    if " or " in shape:
        return _value(value, shape.split(" or ")[isinstance(value, dict)], file, name, of, listed)
    if shape in LISTS:
        return word(shape) if isinstance(value, str) else not_like

    what, _, most = shape.partition(" ")
    if what == "yes":
        return [] if isinstance(value, bool) else not_like
    if what == "number":
        return [] if _number(value) else not_like
    if what == "part":
        return [] if _number(value) and 0 <= value <= 1 else not_like
    if what == "corners":
        return [] if isinstance(value, list) and len(value) >= 6 and len(value) % 2 == 0 and all(map(_number, value)) else not_like
    if not isinstance(value, str):
        return not_like
    if not value.strip():
        return ["%s is empty." % label]
    if what == "id":
        return [] if SLUG.fullmatch(value) else ['%s is "%s", and it can only have small letters, numbers and hyphens in it.' % (label, value)]
    if what == "day":
        wrong = dates.not_a_day(value)
        return ['%s is "%s", and %s.' % (label, value, wrong)] if wrong else []
    # a sentence, or the name of one of the game's facts
    if what == "line" and " " not in value:
        return word("fact")
    if most and len(value) > int(most):
        return ["%s%s is %d letters long, and only %s fit." % ("A line of " if listed else "", label, len(value), most)]
    return []


def _fields(block):
    return [field.rstrip("!") for field in BLOCKS[block]]


def _block(value, block, file, name=None):
    """Everything wrong with the fields of a block."""
    fields, where = _fields(block), '"%s" in %s' % (name, file) if name else file
    typed, out = set(), []
    for key in value:
        if key in fields:
            continue
        if block == "island" and key in _fields("extras"):
            out.append('"%s" goes inside of "extras" in %s.' % (key, file))
        elif block == "extras" and key in _fields("island"):
            out.append('"%s" doesn\'t go inside of "extras" in %s. Put it next to "name".' % (key, file))
        else:
            near = _near(key, [f for f in fields if f not in value]) or (ALSO.get(key) if block in ("island", "extras") else None)
            typed.add(near)
            out.append('%s has "%s" in it, and there\'s no field called that.%s' % (where, key, ' Did you mean "%s"?' % near if near else ""))
    for field, shape in BLOCKS[block].items():
        key = field.rstrip("!")
        if key in value:
            out += _value(value[key], shape, file, key, name if name != "extras" else None)
        elif field != key and key not in typed:
            out.append('%s needs %s "%s", like this: "%s": %s' % (where, "an" if key[0] in "aeiou" else "a", key, key, show(LIKE[key])))
    return out


# ---- a whole folder ---------------------------------------------------------------------

HEADINGS = ("ISLAND", "GAME", "THINGS", "MOVES", "HOST", "COVER", "TROPHY")
NAME = re.compile(r"[a-z][a-z0-9]*(_[a-z0-9]+)*")
# a jump takes longer than the other moves until it's painted, and twelve pictures go by in a second
JUMPS, SOME, JUMP = re.compile(r"\b(jump|leap)(s|ing)?\b", re.I), 8, 13


# in the paint.txt of an island with a map in MAPVIS, everything under this line gets written by tools/mapvis.py
FROM_MAPVIS = "Everything under this line comes out of MAPVIS by itself."


# scripts/islands/things.mjs in the engine reads a paint.txt the same way
def _named(text, part):
    """What stands in front of the : in every line of one part of a paint.txt, and what comes after it."""
    out, here = [], False
    for line in text.split("\n"):
        head = re.fullmatch(r"\s*#*\s*([A-Za-z]+)\s*(:?)\s*", line)
        if head and (head.group(1).upper() if head.group(2) else head.group(1)) in HEADINGS:
            here = head.group(1).upper() == part
        elif here:
            named = re.match(r"([^:]{1,60}):\s*(\S.*)", " ".join(line.split()))
            if named:
                out.append((named.group(1).lower().strip(), named.group(2)))
    return out


def _plain(name):
    return re.sub(r"[\s-]+", "_", name.strip())


def things_in(text):
    """The names under THINGS in a paint.txt."""
    names = [_plain(name) for name, _ in _named(text, "THINGS") if len(name) <= 40]
    return [n for n in dict.fromkeys(names) if NAME.fullmatch(n) and n != "stage"]


def moves_in(text, art):
    """What the things do, like {"girl-shoot": 8}, from the lines under MOVES in a paint.txt and the files in the art folder.

    girl-shoot-8.png has eight pictures next to each other. -8 is a move nobody has painted yet that is as long as eight of them.
    """
    things, out = things_in(text), {}
    for line, says in _named(text, "MOVES"):
        who, _, move = line.partition(",")
        who, move = who.strip(), _plain(move)
        one = "%s-%s" % (_plain(who) if _plain(who) in things else who.replace(" ", "-"), move)
        if NAME.fullmatch(move) and PICTURE.fullmatch(one + ".png"):
            many = [int(f[len(one) + 1:-4]) for f in art if re.fullmatch(re.escape(one) + r"-\d{1,2}\.png", f)]
            out[one] = max(many, default=0) or -(JUMP if JUMPS.search(says) else SOME)
    return out


def still_gray(isle):
    """The things from paint.txt that nobody has painted yet, without the ones the game has a picture of already."""
    with open(os.path.join(REPO, "pictures.json"), encoding="utf-8") as f:
        shared = set(json.load(f)["things"])
    return [name for name in dict.fromkeys(isle.gray + list(getattr(isle, "boxes", ()))) if name not in shared]


def unpainted(isle):
    """The moves from paint.txt that nobody has painted yet, like "girl shoot"."""
    return [" ".join(name.rsplit("-", 1)) for name, many in isle.moves.items() if many < 0]


def walk(folder):
    """Every file in there, with a / between the folders."""
    out = []
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if re.fullmatch(r"\..*|__pycache__|Thumbs\.db|desktop\.ini", name) or button.is_one(path):
            continue
        out += ["%s/%s" % (name, f) for f in walk(path)] if os.path.isdir(path) else [name]
    return out


def called(folder):
    """What the sentences call an island's folder, like islands/chess."""
    at = os.path.relpath(folder, REPO).replace(os.sep, "/")
    return os.path.basename(os.path.normpath(folder)) if at.startswith("..") else at


def _json(folder, at, file):
    """What a file has in it, or the sentence for when nobody can read it."""
    def neither(word):
        raise ValueError(word)
    with open(os.path.join(folder, *file.split("/")), encoding="utf-8-sig", errors="replace") as f:
        text = f.read()
    try:
        value = json.loads(text, parse_constant=neither)
    except ValueError as e:
        line = min(getattr(e, "lineno", 1), text.rstrip().count("\n") + 1)
        return None, ("%s/%s has a mistake on line %d or right before it, so nothing can read it. Most of the time that's a comma "
                      "that is missing or one that is too many." % (at, file, line))
    return (value, None) if isinstance(value, dict) else (None, "%s/%s has to start with { and end with }." % (at, file))


def _in_new_words(m):
    """The first island.json there was, in the words this one has."""
    if "format" not in m:
        return m
    content = m.get("content") if isinstance(m.get("content"), dict) else {}
    out = {"name": m.get("title"), "about": content.get("blurb"), "owner": m.get("owner"), "map": m.get("map"),
           "badges": content.get("stickers"), "facts": {k: content[k] for k in _fields("facts") if k in content} or None}
    return {k: v for k, v in out.items() if v is not None}


# ---- the sentences somebody still has to write --------------------------------------------

# every sentence the game needs from somebody who makes an island: what it's called when it isn't there yet, and the question new
# writes where it goes. %s is the name of the island or the school year
ASKS = {
    "about": ("what people do there", "Write in one sentence what people do in %s."),
    "what": ("what it is", "Explain what it is to a new student who has never heard of it."),
    "when": ("when it meets", "When and where does it meet? Like: Wednesdays after school in the library."),
    "how_to_join": ("how to join", "How do you join? Like: Just come to the first meeting."),
    "later_years": ("what you do in later years", "What do you do there when you come back in year %s?"),
    "great": ("what people at school say", "What does somebody at school say when you did great? Like: You rode a chair past the moon?"),
    "good": ("what people at school say", "What do they say when it went okay? Like: Somebody rode a chair to the moon. Was that you?"),
    "rough": ("what people at school say", "What nice thing do they say when it went wrong? Like: I always fall off that chair."),
    "yearbook": ("what goes in the yearbook", "What do you write under your photo? Like: I rode a graph."),
}
# a team and a class don't meet the way a club does
ASKS_ELSEWHERE = {
    "sport": {"when": ("when the season is", "When is the season? Like: It starts in August and ends in November."),
              "how_to_join": ("how to get on the team", "How do you get on the team? Like: Come to tryouts in the first week.")},
    "class": {"when": ("when you can take it", "When can you take it? Like: Any year from grade 10 to grade 12."),
              "how_to_join": ("how to get into the class", "How do you get into it? Like: Ask for it when you choose your classes.")},
}
# somebody who only changed the example, or wrote the answer behind the question, still has to take the question out
QUESTION = re.compile(r"\s*(%s)" % "|".join(re.escape(re.split(" Like: |%s", ask)[0]) for asks in (ASKS, *ASKS_ELSEWHERE.values()) for _, ask in asks.values()))


def questions(kind, name, many, by):
    """What new writes into an island.json where a sentence still goes. `many` is how many years people play it."""
    ask = {field: words[1] for field, words in dict(ASKS, **ASKS_ELSEWHERE.get(kind, {})).items()}
    return dict({"about": ask["about"] % name, "facts": {f: {"text": ask[f], "source": by} for f in _fields("facts")}},
                **({"later_years": [ask["later_years"] % year for year in range(2, many + 1)]} if many > 1 else {}),
                people_say={"great": [ask["great"]], "good": [ask["good"]], "rough": ask["rough"]}, extras={"yearbook": [ask["yearbook"]]})


def answered(value):
    """The same without the questions that are still in it, so the game only ever says what somebody wrote. None when nothing is left."""
    if isinstance(value, str):
        return None if QUESTION.match(value) else value
    if not value or not isinstance(value, (dict, list)):
        return value
    if isinstance(value, list):
        return [v for v in map(answered, value) if v is not None] or None
    left = {k: v for k, v in ((k, answered(v)) for k, v in value.items()) if v is not None}
    # where a fact is from says nothing without the fact
    return None if "text" in value and "text" not in left else left or None


def still_needs(isle, file="Your island.json"):
    """The sentence about everything in an island.json that nobody has written yet, or an empty string."""
    if isle.raw is None:
        # nobody can read that file, and there's a sentence about that already
        return ""
    # what's written the wrong way isn't there yet
    said = _right(_in_new_words(isle.raw), "island")
    there = dict(said.get("facts") or {}, **said.get("people_say") or {}, about=said.get("about"), later_years=said.get("later_years"),
                 yearbook=(said.get("extras") or {}).get("yearbook"))

    def done(field):
        # a question somebody left over his answer has to go too, because the finished game reads the file the way it is
        text = there.get(field) or []
        return answered(text) == text and (len(text) >= years(isle.folder, said) - 1 if field == "later_years" else bool(text))
    ask = dict(ASKS, **ASKS_ELSEWHERE.get(wants(isle.folder, said).kind, {}))
    needs = list(dict.fromkeys(words[0] for field, words in ask.items() if not done(field)))
    return "%s still needs: %s." % (file, ", ".join(needs)) if needs else ""


def wants(folder, said):
    """Which spot on the ocean an island gets, what it is, and what the game calls its map and its place."""
    classes, name = said.get("classes"), said.get("name")
    spot = next((s for s in SPOTS if s["id"] == said.get("spot")), None)
    if not said.get("spot"):
        spot = (next((s for s in SPOTS if s["id"] == folder), None) or next((s for s in SPOTS if name in s["names"]), None)
                or next((s for s in SPOTS if classes and classes[0] in s.get("courses", ())), None))
    guest = not spot or not (folder == spot["id"] or name in spot["names"] or any(c in spot.get("courses", ()) for c in classes or ()))
    kind = said.get("kind") or ("class" if classes is not None else "club" if guest else spot["kind"])
    if classes is None and not guest:
        classes = spot.get("courses")
    return SimpleNamespace(spot=spot and spot["id"], kind=kind, classes=classes if kind == "class" else None,
                           map=said["map"] if said.get("map") not in (None, folder) else folder + "-map",
                           place=said.get("saved_as") or folder + "-room",
                           # the line in this-year.json that's about it
                           own=folder if guest else spot["id"])


def years(folder, said):
    """How many school years people play an island. A class comes up as often as the schedule has a next one. scripts/islands/needs.mjs in the engine counts the same way."""
    it = wants(folder, said)
    return 4 if it.kind != "class" or said.get("every_year") is True else min(4, len(it.classes or ()) or 1)


def places():
    """Every place on the sea, with its name, one sentence about it and who builds it. tools/sync.py writes that list."""
    path = os.path.join(REPO, "places.json")
    if not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)["places"]


# an island that isn't painted yet has none, and until then it can still be played in the CS Club room
NO_MAP = 'There\'s no map for %s. Put its folder "map" in there, or write the name of your map in MAPVIS as "map" in its island.json.'


def shape_of(m):
    """The few numbers of a map that the sea needs."""
    meta = m.get("meta") or {}
    out = {"w": m.get("w"), "h": m.get("h"), "base": m.get("base"), "person": (m.get("character") or {}).get("heightPx"),
           "spawn": m.get("spawn"), "pier": meta.get("pier") or meta.get("berth"), "bearing": meta.get("bearing")}
    return {k: v for k, v in out.items() if v is not None}


def read(folder, at=None, now=None):
    """An island's folder with everything that's in it, and in `faults` what's wrong with it. `now` is another day than today."""
    name, at = os.path.basename(os.path.normpath(folder)), at or called(folder)
    has, faults, raw, said = walk(folder), [], None, {}

    def inside(sub):
        return [f[len(sub) + 1:] for f in has if f.startswith(sub + "/")]

    if not SLUG.fullmatch(name):
        faults.append('The folder %s needs a simpler name. Use small letters, numbers and hyphens, like "chess-club".' % at)
    elif name in WORDS["taken"] and name not in OWN:
        faults.append('The game has something called "%s" already, so give the folder %s another name.' % (name, at))

    if "island.json" not in has:
        faults.append("There's no island.json in %s, and that's the file that says what the island is called." % at)
    else:
        raw, broken = _json(folder, at, "island.json")
        if broken:
            faults.append(broken)
        else:
            asked, file = _in_new_words(raw), at + "/island.json"
            said = answered(asked) or {}
            # a question that nobody has answered yet isn't a mistake, and every island needs an "about"
            whole = dict(said, about=asked["about"]) if "about" in asked else said
            wrong = _block(whole, "island", file)
            faults += wrong
            if not wrong:
                it = wants(name, said)
                # the ocean has a place for a few classes that the schedule doesn't have yet, and somebody can build those already
                later = any(s["id"] == it.spot and s["kind"] == "class" and not s.get("courses") for s in SPOTS)
                if it.kind == "class" and not it.classes and not later:
                    faults.append('%s needs "classes", because this is a class, like this: "classes": %s' % (file, show(LIKE["classes"])))
                for key in ("classes", "every_year"):
                    if it.kind != "class" and key in said:
                        faults.append('"%s" in %s is only for a class, and this is a %s.' % (key, file, it.kind))
                faults += dates.in_json(whole, file, now)
                if said.get("map") in WORDS["taken"] and name not in OWN:
                    faults.append('"map" in %s is "%s", and that\'s one of the game\'s own maps. Use one that you made.' % (file, said["map"]))

    modules, art = [f for f in has if "/" not in f and f.lower().endswith(".py")], inside("art")
    if "island.py" not in modules:
        faults.append("There's no island.py in %s, and that's where the game starts." % at)
    if len(modules) > MAX_MODULES:
        faults.append("%s has %d .py files in it, and %d is the most." % (at, len(modules), MAX_MODULES))
    for f in modules:
        if f.lower() in WORDS["brought"]:
            faults.append("The game brings its own %s, so delete the one in %s." % (f.lower(), at))
        elif not f.endswith(".py") or not STEM.fullmatch(f[:-3]):
            faults.append('%s/%s needs a simpler name. Use small letters, numbers and _, because the name is what you type after "import".' % (at, f))
        elif f[:-3] in WORDS["python"]:
            faults.append("Python already has something called %s, so give %s/%s another name." % (f[:-3], at, f))
    for f in art:
        if f.lower().endswith(".png") and not PICTURE.fullmatch(f):
            faults.append("%s/art/%s needs a simpler name. Use small letters, numbers and _, because the name is what you call the picture in your code." % (at, f))
    for sub in dict.fromkeys(f.split("/")[0] for f in has if "/" in f):
        if sub not in ("art", "map", "pictures"):
            faults.append('%s has a folder called "%s", and the game never looks in there. Pictures for your game go in "art".' % (at, sub))

    map_files, pictures, shape = inside("map"), inside("pictures"), None
    # when nobody can read island.json it could still name one
    if not map_files and raw is not None and not said.get("map"):
        faults.append(NO_MAP % at)
    if map_files:
        needs = ["map.json", "scene.png", "levels.png"]
        things = (_json(folder, at, "map/assets.json")[0] or {}) if "assets.json" in map_files else {}
        needs += ["atlas.json", "atlas.png"] if things.get("atlas") or things.get("assets") else []
        needs += ["alive.webp"] if "alive.json" in map_files else []
        if "map.json" in map_files:
            m, broken = _json(folder, at, "map/map.json")
            if broken:
                faults.append(broken)
            else:
                shape = shape_of(m)
                needs += ["occluders.png"] if m.get("occluders") else []
        faults += ["The map in %s/map has no %s. Get the map from MAPVIS again, with all of its files." % (at, f) for f in needs if f not in map_files]

    for f in pictures:
        if f not in WORDS["picture"] and not re.fullmatch(r"cover-[a-z0-9-]+\.webp|face-[a-z0-9-]+\.png", f):
            faults.append('%s/pictures has "%s" in it, and the game doesn\'t use a picture called that.%s'
                          % (at, f, _meant(f, [w for w in WORDS["picture"] if w not in pictures])))
    more = {}
    for f in ("sizes", "cover"):
        if f + ".json" in pictures:
            more[f], broken = _json(folder, at, "pictures/%s.json" % f)
            if broken:
                faults.append(broken)
    sizes, cover = more.get("sizes") or {}, more.get("cover")
    for f, size in (("sea.webp", "sea"), ("host.png", "host")):
        if f in pictures and not sizes.get(size):
            faults.append("%s/pictures has a %s, but its sizes.json doesn't say how big it is. The script that makes the picture writes that too." % (at, f))
    pieces = cover.get("pieces") if cover else None
    for p in dict.fromkeys(p.get("src") if isinstance(p, dict) else None for p in (pieces if isinstance(pieces, list) else [])):
        if "%s.webp" % p not in pictures:
            faults.append('%s/pictures/cover.json has a piece called "%s", and there\'s no %s.webp next to it.' % (at, p, p))

    gray, moves, words = [], {}, ""
    if "paint.txt" in has:
        with open(os.path.join(folder, "paint.txt"), encoding="utf-8-sig", errors="replace") as f:
            words = f.read()
        gray, moves = [n for n in things_in(words) if n + ".png" not in art], moves_in(words, art)

    return SimpleNamespace(folder=name, at=at, dir=folder, raw=raw, said=said, faults=faults, modules=modules,
                           art=[f for f in art if PICTURE.fullmatch(f)], gray=gray, moves=moves, map=map_files, pictures=pictures, shape=shape, sizes=sizes, cover=cover,
                           from_mapvis=FROM_MAPVIS in words)


def faults(folder):
    """Every reason the game can't take this folder. Empty means it can."""
    return read(folder).faults


def between(isles):
    """What two islands both have and only one of them can."""
    out, seen = [], {}
    for isle in isles:
        it = wants(isle.folder, isle.said)
        # one class is enough to say, when they teach the same ones
        classes = [c for c in it.classes or () if ("class", c) in seen][:1] or it.classes or ()
        for what, value, say in (
                [("spot", it.spot, '%s want the spot "%s" on the ocean. Write another one as "spot" in the island.json of one of them.')]
                + [("class", c, '%s teach "%s". Take it out of "classes" in the island.json of one of them.') for c in classes]
                + [("map", it.map, '%s have a map called "%s". Write another name as "map" in the island.json of one of them.'),
                   ("place", it.place, '%s have "%s" as "saved_as". Write another one in the island.json of one of them.')]):
            if value is None:
                continue
            if (what, value) in seen:
                out.append(say % ("%s and %s both" % (seen[what, value], isle.at), value))
            else:
                seen[what, value] = isle.at
    return out


# ---- what the game gets -----------------------------------------------------------------

def _right(value, block):
    """The fields there's nothing wrong with, so the game goes on while somebody is still fixing the others."""
    shapes = {field.rstrip("!"): shape for field, shape in BLOCKS[block].items()}
    out = {k: v for k, v in value.items() if k in shapes and not _value(v, shapes[k], "", k)}
    if isinstance(value.get("extras"), dict) and block == "island":
        out["extras"] = _right(value["extras"], "extras")
    return out


def for_the_game(isle):
    """The island.json the game gets, with every file in the folder on its two lists."""
    files = {"modules": [f for f in isle.modules if STEM.fullmatch(f[:-3]) and f not in WORDS["brought"] and f[:-3] not in WORDS["python"]],
             "art": isle.art}
    if isle.gray:
        # the game shows a gray box with its name on it for each of these
        files["gray"] = isle.gray
    if isle.moves:
        files["moves"] = isle.moves
    if isle.folder in OWN:
        return dict(isle.raw or {}, **files)
    said = _right(isle.said, "island")
    if said.get("map") in WORDS["taken"]:
        del said["map"]
    return dict(said, name=said.get("name") or isle.folder, about=said.get("about") or said.get("name") or isle.folder, **files)


def _all_of(value):
    return value if isinstance(value, list) else [value]


def in_python(isle):
    """What manifest() gives an island while the game runs it."""
    m = for_the_game(isle)
    if isle.folder in OWN:
        return m

    def fact(what):
        said = _all_of(m.get("facts", {}).get(what, []))
        return {"text": " ".join(dates.still(said)), "source": said[0].get("source", "unknown") if said else "unknown"}
    content = dict({k: fact(k) for k in _fields("facts")}, blurb=m["about"], **({"stickers": m["badges"]} if "badges" in m else {}))
    return {"format": 1, "programme": isle.folder, "map": wants(isle.folder, m).map, "title": m["name"], "owner": m.get("owner", ""),
            "entry": "island.py", "modules": m["modules"], "art": m["art"], "gray": isle.gray, "moves": isle.moves, "content": content}


def row(isle, shape, extras=(), alive=None):
    """An island's line in the list the game asks for when it starts, the same one the engine writes when it gets built.

    An island on a map from somewhere else gets the numbers of that map, and what "extras" has to say about it, from there.
    """
    said = {k: v for k, v in for_the_game(isle).items() if k not in ("owner", "badges", "modules", "art", "gray", "moves")}
    if "facts" in said:
        # where it's from stays here
        kept = {k: [{w: f[w] for w in ("text", "until") if w in f} for f in _all_of(facts)] for k, facts in said["facts"].items()}
        said["facts"] = {k: facts if isinstance(said["facts"][k], list) else facts[0] for k, facts in kept.items()}
    if extras:
        said["extras"] = dict(extras, **said.get("extras", {}))

    def there(f):
        with open(os.path.join(isle.dir, *f.split("/")), "rb") as file:
            return file.read()
    out = {"folder": isle.folder, "island": said, "map": shape}
    if isle.pictures:
        sizes = dict(isle.sizes)
        if "trophy.png" in isle.pictures:
            # a .png says how big it is in its first bytes. for a locked one it's in sizes.json already
            head = there("pictures/trophy.png")[:24]
            if head.startswith(b"\x89PNG"):
                sizes["trophy"] = list(struct.unpack(">II", head[16:]))
        out.update(pictures=[f for f in isle.pictures if not f.endswith(".json")], sizes=sizes)
    if isle.cover:
        out["cover"] = isle.cover
    if "alive.json" in isle.map and "alive.webp" in isle.map:
        alive = hashlib.sha1(there("map/alive.json") + there("map/alive.webp")).hexdigest()[:8]
    if alive:
        out["alive"] = alive
    return out


def islands(repo=None):
    """Every island folder in islands/, in order."""
    root = os.path.join(repo or REPO, "islands")
    names = sorted(os.listdir(root)) if os.path.isdir(root) else []
    return [os.path.join(root, n) for n in names if os.path.isdir(os.path.join(root, n)) and not re.match(r"\.|__pycache__$", n)]


def in_the_game():
    """The finished ones out of islands/. Somebody in the club still builds an island with their nickname on it, until places.json says it's done."""
    done = {p["id"] for p in places() if p["who"] == "done"}

    def built(folder):
        # it's read as text, because somebody who's in the middle of it can have a comma too much in there
        path = os.path.join(folder, "island.json")
        text = open(path, "rb").read().decode("utf-8", "replace") if os.path.isfile(path) else ""
        owner, spot, name = (re.search(r'"%s"\s*:\s*"([^"\n]*)"' % key, text) for key in ("owner", "spot", "name"))
        said = {key: found[1] for key, found in (("spot", spot), ("name", name)) if found}
        return bool(owner) and bool(SLUG.fullmatch(owner[1])) and wants(os.path.basename(folder), said).spot not in done
    return [folder for folder in islands() if not built(folder)]


def maps():
    """What the maps of the finished islands are called. MAPVIS doesn't get asked about those."""
    said = {os.path.basename(folder): _json(folder, "", "island.json")[0] for folder in in_the_game() if os.path.isfile(os.path.join(folder, "island.json"))}
    return {wants(name, _in_new_words(one)).map for name, one in said.items() if one}


def finished():
    """The spots that have a finished island in islands/."""
    return {wants(i.folder, i.said).spot for i in map(read, in_the_game()) if i.folder not in OWN}


def main(argv=()):
    folders, done = [os.path.abspath(a) for a in argv] or islands(), set(in_the_game())
    bad = 0
    for folder in folders:
        isle = read(folder)
        name, problems = isle.folder, isle.faults
        if not problems and folder in done and name not in OWN:
            # nobody needs all of the sentences while they build, and everybody in the game does
            problems = list(filter(None, [still_needs(isle, isle.at + "/island.json")]))
        bad += len(problems)
        print("\n    ".join([name] + problems) if problems else "%s  ok" % name)
    # somebody who only looks at their own folder doesn't need to hear about two others
    if not argv:
        for problem in between([i for i in map(read, folders) if i.folder not in OWN and not i.faults]):
            bad += 1
            print(problem)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
