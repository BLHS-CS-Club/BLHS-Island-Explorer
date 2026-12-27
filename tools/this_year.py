"""Finds the names, rooms and times that are different every school year and that somebody wrote out anyway.

    python tools/this_year.py islands/chess         looks at one island
    python tools/this_year.py                       looks at every island in islands/
    python tools/this_year.py islands/band --write  puts the words in by itself

Who runs a club, its room and when it meets are all in this-year.json, and that file gets new ones every
summer. So an island only says which one it wants, and the right one shows up:

    yield say("We meet {days} in {where}.", who="host")        "We meet Tuesdays in room 506."

docs/ISLAND-JSON.md has all of the words.
"""
import ast
import difflib
import functools
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

import vine  # noqa: E402  (needs the path line above)
from tools import dates  # noqa: E402

with open(os.path.join(REPO, "this-year.json"), encoding="utf-8") as _f:
    YEAR = json.load(_f)

# the words that go in { }, in the order somebody needs them
WORDS = ("host", "who", "days", "time", "where", "when", "a day", "start time", "principal", "athletic director", "office", "asb price")
_WHAT = {"host": "nobody", "who": "nobody", "days": "no day", "time": "no time", "where": "no room", "when": "no time", "a day": "no day", "start time": "no time"}
_WORD = re.compile(r"\{([a-z][a-z ]*(?: of [a-z0-9-]+)?)\}")
# these are about the whole school, and the club that meets on the same day isn't meant
_SCHOOL = re.compile(r"\badvisory\b|\blate start\b|\bstarts? late\b|\bhalf days?\b", re.I)

_HISTORY = re.compile(r"\b(?:19|20)\d\d\b")
_BACK_THEN = re.compile(r"\b(?:was|were|went|won|had|did|led|ran|got|made|took|came|gave|beat|lost|\w+ed)\b")


def tell(own):
    """Gives vine.py this school year, the way the game does when an island starts."""
    vine._year, vine._own = YEAR, own


@functools.lru_cache(None)
def _names():
    """The name of every club, sport and class, as (how all of them look, whose name it is)."""
    from tools import manifest
    whose = {n: s["id"] for s in manifest.SPOTS for n in s["names"]}
    return re.compile(r"\b(?:%s)\b" % "|".join(re.escape(n) for n in sorted(whose, key=len, reverse=True))), whose


def _named(text):
    """The clubs, sports and classes a text says the name of."""
    looks, whose = _names()
    return [whose[n] for n in looks.findall(text)]


def _near(own, text):
    """What a text can be about: a club that's in it, and after that whoever stands on the island."""
    out = []
    for one in _named(text) + [own]:
        out += [one, YEAR["hosts"].get(one), "boys-" + one, "girls-" + one]
    return list(dict.fromkeys(o for o in out if o and (vine._row(o) is not None or o in YEAR["hosts"])))


def _looks(said, flags=0):
    return re.compile(r"(?<![\w{])%s(?![\w}])" % said, flags)


def _people(own, text):
    """The names that could be in a text on that island, as (how it looks, the word for it)."""
    out = [(_looks(re.escape(vine._word(word))), word) for word in ("principal", "athletic director")]
    for of in _near(own, text):
        what = "%s" if of == own else "%s of " + of
        row, hosts = vine._row(of), vine._hosts(of)
        every = vine._people(row) if row else hosts
        if len(every) > 1:
            one = "(?:%s)" % "|".join(sorted((re.escape(n) for name in every for n in vine._names(name)), key=len, reverse=True))
            out.append((_looks("%s(?:(?:, | and |, and | or |, or )%s)+" % (one, one)), what % "who"))
        if hosts:
            short, whole = vine._names(hosts[0])
            if " " in short:
                out.append((_looks(re.escape(short)), what % "host"))
            if short == whole:
                # the list doesn't say if it's Mr. or Ms., and somebody found out
                out.append((_looks(r"(?:Mr|Mrs|Ms|Mx|Dr|Coach|Chef|Major)\.? %s" % re.escape(short.split(" ")[-1])), what % "host"))
        if len(every) == 1 and " " in vine._names(every[0])[1]:
            out.append((_looks(re.escape(vine._names(every[0])[1])), what % "who"))
    return out


def _when(own, text):
    """The rooms and the times that could be in it, the same way."""
    out = [(re.compile(r"\(?253\)?[ .-]*891[ .-]*5700"), "office")]
    if re.search(r"\bASB\b", text):
        out.append((re.compile(re.escape(vine._word("asb price")) + r"(?![\d.,]*\d)"), "asb price"))
    for of in _near(own, text):
        what, there = "%s" if of == own else "%s of " + of, {}
        for word in ("where", "days", "time", "a day", "start time") if vine._row(of) else ():
            said = vine._word("%s of %s" % (word, of))
            if said and re.search(r"(?<!\w)%s(?!\w)" % re.escape(said), text, re.I):
                there[word] = said
        # "the library" and "Mondays" can be about something else, and "Mondays in the library" isn't
        room = re.search(r"\d", there.get("where", ""))
        if room or "time" in there or len(set(there) - {"start time"}) > 1 or "days" in there and of == own and not _SCHOOL.search(text):
            for word, said in there.items():
                if word != "start time" or len(there) > 1:
                    # "in the 200 Flex" is wrong when it's "in the room 304" next year
                    the = "(?:the )?" if word == "where" and not said.startswith("the ") else ""
                    out.append((_looks(the + re.escape(said), re.I), what % word))
    return out


def better(text, own, f=False):
    """The same text with a word in { } for everything that's in this-year.json, and what got taken out. With an f in
    front of a text it takes {{ }}."""
    tell(own)
    gone, parts = [], []
    people, when = _people(own, text), _when(own, text)
    for part in vine._sentences(text):
        # with a year in it, it's about what somebody did back then
        for looks, word in ([] if _HISTORY.search(part) else people) + when:
            found = looks.search(part)
            if found:
                gone.append(found[0])
                part = looks.sub(("{{%s}}" if f else "{%s}") % word, part)
        parts.append(part)
    return " ".join(parts), sorted(dict.fromkeys(gone), key=text.find)


def _left(text, own):
    """The clubs with a day or a time that's still in a text after that, because the list has it in other words."""
    tell(own)
    out = []
    for of in dict.fromkeys(word.partition(" of ")[2] or own for word in _WORD.findall(text) if word.partition(" of ")[0] in vine._TIMES):
        row = vine._row(of) or {}
        said = "%s %s" % (row.get("days", ""), row.get("time", ""))
        rest = [t for t in re.findall(r"\d+:\d\d|(?:Mon|Tues|Wednes|Thurs|Fri)day", _WORD.sub("", text)) if t in said]
        if rest:
            out.append(of)
    return out


def _listed(all_):
    return ", ".join(all_[:-1]) + (" and " if len(all_) > 1 else "") + all_[-1]


def wrong(text, own, f=False):
    """What's wrong with one text, or None. `f` is for one with an f in front of it, or .format() behind it."""
    tell(own)
    for word in _WORD.findall(text):
        what, _, of = word.partition(" of ")
        if vine._word(word) is not None:
            continue
        if what in _WHAT and (of and vine._row(of) is None and of not in YEAR["hosts"]):
            return 'has {%s} in it, and this-year.json has nothing called "%s".' % (word, of)
        if what in _WHAT:
            return "has {%s} in it, but this-year.json has %s for %s, so write it out." % (word, _WHAT[what], of or "this island")
        close = difflib.get_close_matches(what, WORDS, 1, .75)
        if close:
            return "has {%s} in it, and that has to be {%s}." % (word, close[0] + (_ + of if of else ""))
    new, gone = better(text, own)
    if not gone:
        return None
    names = [g for g in gone if not re.search(r"\d|day|^the ", g)]
    has = "has %s in it, and %s can be %s next school year" % (_listed(gone), *(("those", "different") if len(gone) > 1 else ("that", "somebody else") if names else ("that", "another one")))
    left = _left(new, own)
    if left:
        word = "{when}" if left[0] == own else "{when of %s}" % left[0]
        return "%s, so write %s for when it is. That's %s." % (has, word, json.dumps(vine._word(word[1:-1]), ensure_ascii=False))
    if f:
        new = better(text, own, True)[0]
        has += ", so write this: %s" % _listed(sorted(set(re.findall(r"\{\{[^}]*\}\}", new)), key=new.index))
    else:
        has += ", so write this: %s" % json.dumps(new, ensure_ascii=False)
    # "Mr. Cain won it with twenty people" is still true when somebody else has the band
    back = any(_BACK_THEN.search(part) and any(n in part for n in names) for part in vine._sentences(text))
    return has + (" If it's about something that's over, write in which year that was." if back else "")


def _unread(tree):
    """The parts of a python file nobody ever sees, like a line that explains the code or the name of a picture in a dict."""
    out = set()
    for n in ast.walk(tree):
        parts = []
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant):
            parts = [n]
        elif isinstance(n, ast.Call) and dates._called(n) in dates.QUIET or isinstance(n, ast.Compare):
            parts = [n]
        elif isinstance(n, ast.Dict):
            parts = [k for k in n.keys if k is not None]
        out |= {id(x) for part in parts for x in ast.walk(part)}
    return out


def _texts(tree):
    """Every text in a python file, as (the piece of code, the text, if a { in it has to be {{)."""
    quiet, inside = _unread(tree), set()
    formats = {id(n.func.value) for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "format"}
    for n in ast.walk(tree):
        if isinstance(n, ast.JoinedStr):
            inside |= {id(v) for v in n.values}
            if id(n) not in quiet:
                yield n, "".join(v.value for v in n.values if isinstance(v, ast.Constant)), True
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in quiet and id(n) not in inside:
            yield n, n.value, id(n) in formats


def in_python(source, own):
    """The lines of a .py file with something of this school year written out, as (the line, what's wrong)."""
    # what the club president says is in Ash's own words, and he changes those himself
    if own == "cs-club":
        return []
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return []
    out = []
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)} | {n.arg for n in ast.walk(tree) if isinstance(n, ast.arg)} \
        | {a.asname or a.name for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
    for n, text, f in _texts(tree):
        for v in n.values if isinstance(n, ast.JoinedStr) else ():
            if isinstance(v, ast.FormattedValue) and isinstance(v.value, ast.Name) and v.value.id in WORDS and v.value.id not in names:
                out.append((n.lineno, "has an f in front of the text, so write {{%s}} with two of them." % v.value.id))
                break
        else:
            said = wrong(text, own, f)
            if said:
                out.append((n.lineno, said))
    return out


def json_texts(said):
    """Every text in an island.json that somebody reads, as (what to call it, the text)."""
    def words(line):
        return line if isinstance(line, str) else line.get("text", "") if isinstance(line, dict) else ""

    def many(name, lines):
        return [("A line of \"%s\"" % name, words(line)) for line in (lines if isinstance(lines, list) else [])]

    extras, says = said.get("extras") or {}, said.get("people_say") or {}
    yield '"run_by"', words(said.get("run_by", ""))
    yield '"about"', words(said.get("about", ""))
    yield from many("later_years", said.get("later_years"))
    for how, lines in says.items():
        yield from many(how, lines) if isinstance(lines, list) else [('"%s" of "people_say"' % how, words(lines))]
    for what, facts in (said.get("facts") or {}).items():
        for fact in facts if isinstance(facts, list) else [facts]:
            yield '"%s" of "facts"' % what, words(fact)
    yield from many("yearbook", extras.get("yearbook"))
    yield from many("learned", list((extras.get("learned") or {}).values()))
    for part, lines in (extras.get("report") or {}).items():
        yield from many(part, lines)


def in_json(said, file, own):
    """The same for an island.json, as sentences like the ones in manifest.py."""
    out = []
    for label, text in json_texts(said):
        rest = wrong(text, own)
        # a time is gone when the school year is over, and these can't be empty
        if label in ('"run_by"', '"about"', 'A line of "later_years"') and any(vine._gone(part) for part in vine._sentences(better(text, own)[0])):
            rest = 'has a room or a time in it, and that belongs in "when" of "facts".'
        if rest:
            out.append("%s in %s %s" % (label, file, rest))
    return out


def write(folder, own):
    """Puts the words into an island's files, and gives back how many lines are different now."""
    count = 0
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if name != "island.json" and not name.endswith(".py"):
            continue
        with open(path, encoding="utf-8", newline="") as f:
            source = f.read()
        new = source
        if name == "island.json":
            for _, text in json_texts(json.loads(source)):
                right = better(text, own)[0]
                if right != text and not _left(right, own):
                    new = new.replace(json.dumps(text, ensure_ascii=False), json.dumps(right, ensure_ascii=False))
        elif own != "cs-club":
            for n, text, f in _texts(ast.parse(source)):
                right, gone = better(text, own)
                piece = gone and not _left(right, own) and ast.get_source_segment(source, n)
                if piece:
                    new = new.replace(piece, better(piece, own, f)[0])
        if new != source:
            count += sum(a != b for a, b in zip(source.split("\n"), new.split("\n")))
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(new)
    return count


_TITLED = re.compile(r"\b(?:Mr|Mrs|Ms|Mx|Dr|Coach|Chef|Major|Principal)\b\.? [A-Z][\w'-]+")
_THEM = re.compile(r"\b(?:he|she|him|her|his|hers|himself|herself)\b", re.I)


def about_somebody(folder, own):
    """The texts that say more about somebody than the name, as (the file, the line, the text). When it's somebody else
    next year, a new line in this-year.json isn't enough for those."""
    tell(own)
    every = [n for part in ("clubs", "teams") for row in YEAR[part].values() for name in vine._people(row) for n in vine._names(name) if " " in n]
    with open(os.path.join(folder, "island.json"), encoding="utf-8-sig") as f:
        said = json.load(f)
    texts = [("island.json", None, text) for _, text in json_texts(said)]
    for name in sorted(f for f in os.listdir(folder) if f.endswith(".py")):
        with open(os.path.join(folder, name), encoding="utf-8-sig") as f:
            texts += [(name, n.lineno, text) for n, text, _ in _texts(ast.parse(f.read()))]
    out = []
    for name, line, text in texts:
        words = {w.partition(" of ")[0] for w in _WORD.findall(text)}
        them = words & {"host", "who", "principal", "athletic director"} and _THEM.search(_WORD.sub("", text))
        # what the club president says is written out, so his room and his time are too
        his = own == "cs-club" and (re.search(r"\d:\d\d|\b(?:in|room) \d{3}\b", text) or re.search("Wednesday", text))
        if them or his or _TITLED.search(text) or any(n in text for n in every):
            out.append((name, line, text))
    return list(dict.fromkeys(out))


def main(argv=()):
    from tools import errors, manifest
    if "--people" in argv:
        # for npm run year in the game's repo
        print(json.dumps([[os.path.basename(f), *one] for f in manifest.islands() for isle in [manifest.read(f)] for one in about_somebody(f, manifest.wants(isle.folder, isle.said).own)]))
        return 0
    writes, bad = "--write" in argv, 0
    for folder in [os.path.abspath(a) for a in argv if a != "--write"] or manifest.islands():
        isle = manifest.read(folder)
        own = manifest.wants(isle.folder, isle.said).own
        if writes:
            print("%s  %d lines have the words now" % (isle.folder, write(folder, own)))
            continue
        found = [w["say"] for w in errors.written_out(folder)]
        bad += len(found)
        print("\n    ".join([isle.folder] + found) if found else "%s  ok" % isle.folder)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
