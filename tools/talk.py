"""Everything people say on an island, in the order the player hears it, and the lines nobody at school would say.

    python tools/talk.py basketball         reads you one island, so you hear if they sound like different people
    python tools/talk.py islands/chess      the same for one that isn't in the game yet
    python tools/talk.py                    only what's wrong, on every island in islands/

It can't know if a line is good. It finds the things that made the first lines of this game sound like a
computer: too many boxes in a row, exclamation marks where nobody shouts, long lines, "You're back!", people who
talk in years and scores, and two islands that say the same thing. A line may explain something. Somebody who never
heard of the club has to understand what it is, what's going on and what to do.
It also finds the words that somebody could take the wrong way who sees only that line, and it looks for those
in the games too. What's shouted inside of a game doesn't count, and a poster or a notice board can have as many numbers on it
as it wants.
"""
import ast
import inspect
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)
sys.dont_write_bytecode = True

import grape  # noqa: E402  (needs the path lines above)
from tests import pump  # noqa: E402
from tools import errors, manifest  # noqa: E402

# Ash loves what people say on these five and got their old lines back on Dec 24, so they stay word for word and nobody gets told to change them
LOVED = ("ap-human-geo", "band", "robotics", "spanish", "track-field")

# somebody who wants to play reads this many letters, and a board gets a few more because he went there to read
LONG, BOARD = 120, 130
# this many boxes, and then it's the player's turn again. the host has one more in the first year, to say who he is
BOXES = 2
# a shout is short, like "Cheese!" or "Let's go Panthers!"
SHOUT = 3
# how many longer lines of the whole island may have an exclamation mark
LOUD = 2
# how many lines of the whole island can have a year or a score in them. a fan really remembers a few
NUMBERS = 3
# as many words in a row as two islands can't have in common
SAME = 7
# and this is what anybody would say, so everybody may
PLAIN = "talk to me when you want to try it again. talk to me when you want to try again. do you want to help us again. you can still look around the island"
# what everybody says in every other game
WORN = ("you're back", "welcome back", "good to see you", "nice to see you", "glad you're here", "nice to meet you",
        "good luck", "have fun", "well done", "good job", "great job", "nice job", "nice work", "great work", "congratulations",
        "you did it", "are you ready", "how can i help")
YEARS = ("first", "second", "third", "fourth")
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
NUMBER = re.compile(r"\b(?:19|20)\d\d\b|(?<![:\d])\b\d{1,3} ?(?:to|-) ?\d{1,3}\b(?!:)|\b(?:%s) \d" % MONTHS)
# somebody sees one line on a photo of the screen and doesn't know the game. "I see you shooting on the roof" is a disaster then,
# and it's fine as soon as the same line says that it's about a ball
BADLY = re.compile(r"\b(?:shoot(?:s|ing|ers?|outs?)?|shots?|guns?|kill(?:s|ed|ing|ers?)?|die[sd]?|dying|dead|bomb(?:s|ed|ing)?|attack(?:s|ed|ing|ers?)?"
                   r"|weapons?|fight(?:s|ing|ers?)?|alone with)\b(?! (?:put|clock|song))", re.I)
ABOUT = re.compile(r"\b(?:basket)?balls?\b|\b(?:basket|hoop|rim|net|free throw|goal|puck|camera|picture|photo|video|film|battery|phone)(?:s|ies)?\b", re.I)
NEAR = re.compile(r"\btouch(?:ed|es|ing)? (?:(?:me|you|him|us|them|somebody|someone|anybody|anyone|each other)\b|her\b(?! \w))|\b(?:nobody|somebody|anybody) touched\b"
                  r"|\bone on top\b|\bon top of (?:me|you|him|her|us|them)\b", re.I)
COLORS = re.compile(r"\b(?:black|white|brown|yellow) (?:teams?|people|person|kids?|guys?|girls?|boys?|students?|players?)\b", re.I)
# when the player gets to do something
HIS_TURN = ("choose", "minigame", "play", "wait_for", "award")
# the club president's lines are Ash's own words
HIS_OWN = "atc"


# ---- listening ----------------------------------------------------------------------------------

def went(who, **run):
    """What happens when he talks to somebody, and the engine for the next time."""
    engine = pump.answering(**run)
    return ask(who, engine), engine


def ask(who, engine):
    try:
        return pump.run("talk:" + who, engine)
    except Exception:
        # it broke, and tools/play_through.py is the one who says so
        return []


def talks(years=4):
    """Every talk on the island that's loaded, as (who, which year, when, what happened)."""
    host, fresh = grape._meet[0] if grape._meet else None, pump.FRESH_RUN["rank"]
    for who in [h[5:] for h in pump.handlers() if h.startswith("talk:")]:
        for year in range(1, years + 1):
            rank = dict(fresh, taken=year - 1)
            seen, _ = went(who, year=year, rank=rank)
            yield who, year, "", seen
            if who == host:
                yield who, year, "again", went(who, year=year, rank=dict(rank, stars=3), choices=(1,))[0]
                # somebody who got no star gets told so once, and the next time the host has a tip
                seen, engine = went(who, year=year, rank=rank, stars=0)
                yield who, year, "no star", seen
                yield who, year, "the next try", ask(who, engine)
                continue
            # everybody else gets asked again, until every answer was picked once
            most = max([len(s.get("options") or ()) for s in seen if s["kind"] == "choose"] or [1])
            for pick in range(1, most):
                yield who, year, "", went(who, year=year, rank=rank, choices=(pick,) * 9)[0]
        if who == host:
            yield who, 1, "didn't pick it", went(who, rank=dict(fresh, picked=False))[0]
            if years == 4:
                yield who, 4, "only year 4", went(who, year=4)[0]


def boxes(seen):
    """A talk in pieces, as (True after the game, the lines). A new one starts when the player gets to do something or somebody else talks."""
    out, last, played = [(False, [])], None, False
    for s in seen:
        if s["kind"] == "say" and s.get("who") != last:
            last = s.get("who")
            out.append((played, []))
        if s["kind"] == "say" or s["kind"] == "choose" and s.get("prompt"):
            out[-1][1].append(s["text"] if s["kind"] == "say" else s["prompt"])
        if s["kind"] in HIS_TURN:
            played = played or s["kind"] in ("minigame", "play")
            out.append((played, []))
    return [(played, piece) for played, piece in out if piece]


def heard(years=4):
    """Everything somebody can hear, as (who, which year, when, the lines in a row), and everything only once."""
    out, had = [], set()
    for who, year, when, seen in talks(years):
        for played, piece in boxes(seen):
            if (who, tuple(piece)) not in had:
                had.add((who, tuple(piece)))
                out.append((who, year, when or ("year %d, after" if played else "year %d") % year, piece))
    return out


def harbor(folder):
    """What somebody at the harbor calls over to him when he comes back from this island, as (when, the line)."""
    try:
        with open(os.path.join(folder, "island.json"), encoding="utf-8") as f:
            says = (manifest.answered(json.load(f)) or {}).get("people_say") or {}
    except (OSError, ValueError, AttributeError):
        says = {}
    # a line with a last day can be heard too
    text = lambda line: line["text"] if isinstance(line, dict) else line
    return [("%s, year %d" % (how, year), text(line)) for how in ("great", "good") for year, line in enumerate(says.get(how) or (), 1)] + (
        [("rough", text(says["rough"]))] if says.get("rough") else [])


def things(folder):
    """What the player can read on the island and nobody says, like a poster, and what's on its name tag."""
    try:
        with open(os.path.join(folder, "map", "map.json"), encoding="utf-8") as f:
            there = json.load(f).get("anchors") or []
    except (OSError, ValueError):
        there = []
    # somebody made with person() isn't on the map
    people = {p["name"] for p in grape._people}
    return {a["name"]: a.get("label") or a["name"].replace("_", " ") for a in there if not a.get("placement") and a["name"] not in people}


def bare(name):
    """A name without the little word in front, so "the contest table" and "Contest table" are the same."""
    return re.sub(r"^(?:the|an?|our|my) ", "", name.lower())


# ---- what's wrong with them ---------------------------------------------------------------------

def place(folder, text):
    """The file and the line somebody wrote it on. None when the code puts it together out of pieces."""
    for name, tree in errors.trees(folder).items():
        for n in ast.walk(tree):
            if isinstance(n, ast.Constant) and n.value == text:
                return name, n.lineno
    for n, line in enumerate(errors.read(os.path.join(folder, "island.json")).split("\n"), 1):
        if json.dumps(text, ensure_ascii=False) in line:
            return "island.json", n
    return None


def in_a_row(text):
    """Every few words in a row inside of one sentence, the way talk.SAME says."""
    out = []
    for part in re.split(r"[.?!]", text.lower().replace("\u2019", "'")):
        words = re.findall(r"[a-z0-9']+", part)
        out += [" ".join(words[i:i + SAME]) for i in range(len(words) - SAME + 1)]
    return out


def elsewhere(folder):
    """What gets said on the other islands in the game, as {a few words in a row: the island}."""
    out = {}
    for at in manifest.islands():
        if os.path.basename(at) == os.path.basename(folder):
            continue
        for name in ("island.py", "lines.py"):
            for n in ast.walk(errors.parsed(os.path.join(at, name)) or ast.Module([], [])):
                if isinstance(n, ast.Constant) and isinstance(n.value, str):
                    out.update((few, os.path.basename(at)) for few in in_a_row(n.value))
        out.update((few, os.path.basename(at)) for _, line in harbor(at) for few in in_a_row(line))
    return out


def badly(text):
    """What somebody could think who only sees this one line."""
    word, near, color = None if ABOUT.search(text) else BADLY.search(text), NEAR.search(text), COLORS.search(text)
    if word:
        yield 'says "%s", and that could be read badly away from the game. %s' % (
            word.group(), "Write \"in front of\"." if "alone" in word.group().lower() else "Take another word, or say what it's about, like a ball.")
    if near:
        yield 'says "%s", and that could be read badly away from the game. Say it another way, like "bump into".' % near.group()
    if color:
        yield 'says "%s", and that could be read badly away from the game. Say it another way, like "the other team".' % color.group()


def written(folder):
    """Every sentence that's on the screen and nobody says: what's in island.json, and the signs and cards in the games."""
    def inside(it, name=None):
        if isinstance(it, str):
            if name != "source" and " " in it:
                yield it
        elif isinstance(it, (dict, list)):
            for key, more in it.items() if isinstance(it, dict) else ((name, more) for more in it):
                yield from inside(more, key)
    try:
        yield from inside(manifest.answered(json.loads(errors.read(os.path.join(folder, "island.json")))))
    except ValueError:
        pass
    for tree in errors.trees(folder).values():
        # a text between three quotes at the top of something explains the code, and a list in one string gets cut into words
        notes = {id(n.value) for n in ast.walk(tree) if isinstance(n, (ast.Expr, ast.Attribute))}
        yield from (n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and " " in n.value and id(n) not in notes)


def faults(text, board=False):
    """What's wrong with one line when nobody looks at the others."""
    low, words, most = text.lower().replace("\u2019", "'"), re.findall(r"[\w'\u2019]+", text), BOARD if board else LONG
    if len(text) > most:
        yield "is %d letters long, and %d is a lot already. Leave the half that matters." % (len(text), most)
    yield from badly(text)
    if board:
        return
    worn = next((w for w in WORN if re.search(r"\b%s\b" % re.escape(w), low)), None)
    if worn:
        yield 'says "%s", the way somebody does in every other game. Write what this person would say.' % worn
    if re.search("[\u2013\u2014;]", text):
        yield "has a long dash or a semicolon in it, and nobody talks like that. Write a comma or a period."


def wrong(folder, years=4):
    """What a program can hear on the island that's loaded, as a list like the ones in tools/errors.py, with the words themselves in `line`."""
    if os.path.basename(folder) == HIS_OWN:
        return []
    out, had, said, read_only, others = [], set(), [], things(folder), elsewhere(folder)
    calls, plain = [line for _, line in harbor(folder)], set(in_a_row(PLAIN))
    # what the host says as long as nobody wrote it
    not_theirs = {p.default: p.name for p in inspect.signature(grape.island).parameters.values() if isinstance(p.default, str)}

    def add(text, rest):
        if text in had:
            return
        had.add(text)
        at = place(folder, text)
        out.append(dict(errors.problem(folder, at[0], at[1], rest) if at else
                        {"say": "A line " + rest, "code": text, "link": errors.rel(folder)}, line=text))

    def copied(text):
        same = next((few for few in in_a_row(text) if few in others and few not in plain), None)
        if same:
            add(text, 'has "%s" in it, and somebody on %s says that too. Say it another way.' % (same, others[same]))

    for who, year, when, piece in heard(years):
        board = who in read_only or who == "the_board"
        for text in piece:
            for rest in faults(text, board):
                add(text, rest)
            if who in read_only and bare(text).startswith(bare(read_only[who])):
                add(text, 'starts with "%s", and that\'s on the name tag right over it already. Leave it out.' % read_only[who])
            if board or text in said:
                continue
            said.append(text)
            if text not in not_theirs:
                copied(text)
        if len(piece) > BOXES + (who == "host" and year == 1) and not board:
            add(piece[0], "is the first of %d boxes in a row%s, and then everybody clicks without reading. Leave the ones that matter." % (
                len(piece), " in the %s year" % YEARS[year - 1] if years > 1 else ""))
    for text in calls:
        for rest in faults(text):
            add(text, rest)
        copied(text)
    for text in written(folder):
        for rest in badly(text):
            add(text, rest)
    left = [not_theirs[text] for text in not_theirs if text in said]
    if left:
        at = next(((name, n.lineno) for name, tree in errors.trees(folder).items() for n in ast.walk(tree)
                   if isinstance(n, ast.Call) and errors.called(n) == "island"), ("island.py", None))
        out.append(dict(errors.problem(folder, at[0], at[1], "leaves out %s, so the host says the same there as on every other island. Write lines of your own for that." % (
            errors.listed(left))), line=""))
    # these are fine once or twice, and everybody sounds the same when it's in every line
    for lines, most, rest in (
            ([t for t in said if NUMBER.search(t)], NUMBERS, "with a year, a date or a score in them, and people don't talk in numbers. "
                                                             "Leave three on the whole island and put the others on the notice board."),
            ([t for t in said + calls if "!" in t and len(re.findall(r"[\w'\u2019]+", t)) > SHOUT], LOUD, "with an exclamation mark, and nobody is shouting there. Write a period.")):
        for text in lines if len(lines) > most else ():
            add(text, "is one of %d lines %s" % (len(lines), rest))
    return out


# ---- reading it out loud ------------------------------------------------------------------------

def told(folder, years=4):
    """The whole island as a page somebody can read out loud."""
    out, last = [], None
    for who, _, when, piece in heard(years):
        if who != last:
            out.append("\n%s" % who)
            last = who
        out += ["  %-15s %s" % ("" if n else when, text) for n, text in enumerate(piece)]
    calls = harbor(folder)
    return "\n".join(out + (["\nsomebody at the harbor, afterwards"] if calls else []) + ["  %-15s %s" % it for it in calls])


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    as_json, argv = "--say" in argv, [a.replace("\\", "/").rstrip("/") for a in argv if a != "--say"]
    folders = [os.path.abspath(a if "/" in a else os.path.join(pump.ISLANDS, a)) for a in argv]
    for folder in folders or [f for f in manifest.islands() if os.path.basename(f) not in manifest.OWN + LOVED]:
        pump.load(os.path.basename(folder), os.path.dirname(folder))
        found = wrong(folder)
        if as_json:
            print("\n" + json.dumps(found))
            continue
        if folders:
            print(told(folder))
        for w in found:
            print(("\n%s\n  %s\n      %s" % (w["link"], w["say"], w["line"])).rstrip())
        if not found:
            print("\n%s  nothing a program can hear" % os.path.basename(folder))


if __name__ == "__main__":
    main(sys.argv[1:])
