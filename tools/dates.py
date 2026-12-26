"""Finds the sentences that are going to be wrong one day, because there's a date in them.

    python tools/dates.py practice/chess    looks at one island
    python tools/dates.py                   looks at every island in islands/

"The play is on April 16" is right until April 16, and nobody goes through all the islands every week to take
out what's over. So a sentence like that says its own last day, and it's gone by itself after that:

    until("2027-04-16", "The play is on April 16.", "Ask me about the next play.")     in python
    {"text": "The play is on April 16.", "until": "2027-04-16"}                        in island.json

What's over already is history, and history stays true, like "It opened in 2019." The engine has the same rules
in scripts/islands/dates.mjs, and both of them are tested with tests/mistakes.json.
"""
import ast
import json
import os
import re
import sys
from datetime import date, timedelta

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

MONTHS = "January February March April May June July August September October November December".split()
DAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()

_LONG = "|".join(MONTHS + [m.upper() for m in MONTHS])
_MONTH = r"(%s|(?:Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)\b\.?)" % _LONG
_DAY = r"(3[01]|[12]\d|0?[1-9])(?:st|nd|rd|th)?\b(?![:%]|,?\d| (?:steps|beats|counts|times|people|points|feet|laps)\b)"
_YEAR = r"(20\d\d)\b"

EXACT = re.compile(r"\b(20\d\d)-(\d\d)-(\d\d)\b")
SLASHED = re.compile(r"\b(\d{1,2})/(\d{1,2})/(20\d\d|\d\d)\b")
SHORT = re.compile(r"\b(?:on|by|until|from|before|after) (\d{1,2})/(\d{1,2})\b(?!/)")
MONTH_DAY = re.compile(r"\b%s %s(?:(?: to | and |, and |, | or |-|\u2013| & )%s)*(?:,? %s)?" % (_MONTH, _DAY, _DAY, _YEAR))
DAY_MONTH = re.compile(r"\b%s(?: of)? (%s)\b(?:,? %s)?" % (_DAY, _LONG, _YEAR))
PART = re.compile(r"\b(?:%s|([Ss]pring|[Ss]ummer|[Ff]all|[Aa]utumn|[Ww]inter))(?: of)?,? %s" % (_MONTH, _YEAR))
TWO_YEARS = re.compile(r"\b(20\d\d)(?:-|\u2013|/| to )(?:20)?(\d\d)\b")
ONE_YEAR = re.compile(r"(?<![\d#$.,/:-])\b%s(?![%%:]|,\d|\.\d| (?:points|people|students|meals)\b)" % _YEAR)
WEEKDAY = re.compile(r"\b([Tt]his|[Nn]ext|[Cc]oming)(?: coming)? (%s)\b" % "|".join(DAYS))
NEAR = re.compile(r"\b([Tt]omorrow|[Tt]onight|[Yy]esterday|(?:[Tt]his|[Nn]ext) (?:week|weekend|month))\b")
# "We're watching film tomorrow" and "Fog tonight" are about the game, until somebody says when or where too
MEETING = re.compile(r"\d:\d\d|\bat \d|\b[Rr]ooms? \d")

# a bigger number than this is no year, like in 2048
LAST = 2045

# what says that something has happened, because a date can't when its year or its month isn't over yet
HAPPENED = re.compile(r"\b(?:was|were|had|did|won|lost|went|came|got|made|beat|took|ran|sang|stood|said|told|gave|began|built|found|held|led|met|sold|sent|spent"
                      r"|taught|threw|wore|wrote|drew|flew|grew|knew|saw|champions?|gold|silver|bronze|awards?|\w{3,}ed)\b", re.I)
# and what only looks like it, like "planned for fall" and "New this year"
NOT_YET = re.compile(r"\b(?:is|are|be|gets?|being|not) \w+ed\b|\b(?:need|speed|feed|seed|exceed|indeed|hundred|planned|supposed|scheduled|expected)\b", re.I)
NEW = re.compile(r"\bnew (?:in|for|since) (?:the )?$", re.I)
# where another sentence starts, or the half of one that's about something else
PIECE = re.compile(r"[.!?;](?= |$)|, (?:and|but|so|now)\b")


def _day(year, month, day):
    """That day, or None when there is no such day."""
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _month(word):
    return next(n for n, m in enumerate(MONTHS, 1) if m[:3].lower() == word[:3].lower())


def _end(year, month):
    return date(year + month // 12, month % 12 + 1, 1) - timedelta(1)


def _dates(text, now, talk):
    """Everything that's a date, as [where, the words, first day, last day, what it is]. A day without a year has no first day yet."""
    left, out = text, []

    def every(pattern):
        # what got found is taken out, so nothing counts twice
        nonlocal left
        for m in list(pattern.finditer(left)):
            left = left[:m.start()] + "\0" * len(m.group()) + left[m.end():]
            yield m

    def add(m, first, last, kind="day"):
        if last:
            out.append([m.start(), m.group().strip(), first, last, kind])

    for m in every(EXACT):
        day = _day(int(m[1]), int(m[2]), int(m[3]))
        add(m, day, day)
    for m in every(SLASHED):
        day = _day(2000 + int(m[3]) % 100, int(m[1]), int(m[2]))
        add(m, day, day)
    # a day without a year gets one later, and until then it's in one that has a February 29
    for m in every(SHORT):
        add(m, None, _day(2028, int(m[1]), int(m[2])))
    for m in every(MONTH_DAY):
        last = _day(int(m[4] or 2028), _month(m[1]), int(m[3] or m[2]))
        add(m, last if m[4] else None, last)
    for m in every(DAY_MONTH):
        last = _day(int(m[3] or 2028), _month(m[2]), int(m[1]))
        add(m, last if m[3] else None, last)
    for m in every(PART):
        year, season = int(m[3]), (m[2] or "").lower()
        if season == "winter":
            # nobody can tell which end of the year that is
            add(m, date(year - 1, 12, 1), _end(year + 1, 3), "part")
        else:
            start, stop = {"spring": (3, 6), "summer": (6, 9)}.get(season, (9, 12)) if season else (_month(m[1]),) * 2
            add(m, date(year, start, 1), _end(year, stop), "part")
    for m in every(TWO_YEARS):
        one, two = int(m[1]), 2000 + int(m[2])
        if two == one + 1:
            add(m, date(one, 9, 1), date(two, 8, 31), "part")
        elif two > one:
            add(m, date(one, 1, 1), date(two, 12, 31), "part")
    for m in every(ONE_YEAR):
        if int(m[1]) <= LAST:
            add(m, date(int(m[1]), 1, 1), date(int(m[1]), 12, 31), "part")
    for m in every(WEEKDAY):
        days = (DAYS.index(m[2]) - now.weekday()) % 7
        if m[1].lower() == "next" and days + now.weekday() < 7:
            days += 7
        add(m, now, now + timedelta(days), "near")
    for m in every(NEAR):
        word, sunday = m[1].lower(), 6 - now.weekday()
        if MEETING.search(text) or not talk and word != "tonight":
            if word.endswith("month"):
                add(m, now, _end(now.year + now.month // 12, now.month % 12 + 1) if word[0] == "n" else _end(now.year, now.month), "near")
            else:
                add(m, now, now + timedelta({"tomorrow": 1, "tonight": 0, "yesterday": 0}.get(word, sunday + 7 * (word[0] == "n"))), "near")
    return sorted(out, key=lambda d: d[0])


def ahead(text, now=None, talk=False):
    """What in a text is over one day, as (the words, the last day), or None when nothing is.

    The last day is None when it has happened already and only the year is missing. `talk` is for what somebody
    says, because "We're watching film tomorrow" is a part of the game, and on a notice board it isn't.
    """
    now = now or date.today()
    found, out = _dates(text, now, talk), []
    ends = [0] + [m.end() for m in PIECE.finditer(text)] + [len(text) + 1]
    happened = HAPPENED.search(NOT_YET.sub("", text))
    for at, words, first, last, kind in found:
        if first is None:
            start, stop = next((a, b) for a, b in zip(ends, ends[1:]) if at < b)
            # it's in the year next to it, and when there is none it's the next time that day comes
            years = [d[3].year for d in found if at < d[0] < stop and d[2]] or [d[3].year for d in found if start <= d[0] < at and d[2]][-1:]
            if years:
                last = _day(years[0], last.month, last.day) or last
            else:
                last = next(d for d in (_day(now.year + n, last.month, last.day) for n in range(9)) if d and d >= now)
                if (last - now).days > 183 and HAPPENED.search(NOT_YET.sub("", text[start:stop])):
                    out.append((words, None))
                    continue
        if last < now or (kind == "part" and first <= now and happened and not NEW.search(text[:at])):
            continue
        out.append((words, last))
    if not out:
        return None
    # a line with two dates in it is true until the second one
    return out[0][0], max((last.isoformat() for _, last in out if last), default=None)


def named(text):
    """The last day a text itself says, or None when it doesn't say one with a year."""
    days = [last.isoformat() for _, _, first, last, kind in _dates(text, date.today(), True) if first and kind != "near"]
    return max(days, default=None)


def not_a_day(word):
    """What's wrong with a last day, or an empty string when it's one like "2027-04-18"."""
    if not isinstance(word, str) or not re.fullmatch(r"20\d\d-\d\d-\d\d", word):
        return 'it has to be a day with the year first, like "2027-04-18"'
    return "" if _day(*map(int, word.split("-"))) else "there's no such day"


def still(lines, now=None):
    """The texts out of some lines of an island.json that aren't over yet."""
    today = (now or date.today()).isoformat()
    return [line if isinstance(line, str) else line["text"] for line in lines if isinstance(line, str) or line.get("until", today) >= today]


# ---- in python --------------------------------------------------------------------------

# what's in the brackets of these doesn't get read by anybody
QUIET = ("log", "set_flag")


def _quoted(text):
    return json.dumps(text, ensure_ascii=False)


def _code(n):
    return _quoted(n.value) if isinstance(n, ast.Constant) and isinstance(n.value, str) else ast.unparse(n)


def _called(n):
    f = n.func if isinstance(n, ast.Call) else None
    return getattr(f, "id", None) or getattr(f, "attr", "")


def _untils(tree):
    """Every until() from vine in a file. A game has a self.until() too, and that one waits for something."""
    names = {a.asname or a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module == "vine" for a in n.names if a.name == "until"}
    return [n for n in ast.walk(tree) if isinstance(n, ast.Call) and len(n.args) > 1 and (
        isinstance(n.func, ast.Name) and n.func.id in names or ast.unparse(n.func) == "vine.until")]


def in_python(source, now=None):
    """The lines of a .py file that need a last day or have a wrong one, as (the line, what's wrong)."""
    now = now or date.today()
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return []
    done, lists, board, out, untils = set(), {}, set(), [], _untils(tree)
    # the ones with nothing for the day after
    goes = {id(n) for n in untils if len(n.args) == 2 and not n.keywords}

    def inside(*parts):
        return {id(n) for part in parts for n in ast.walk(part)}

    for n in ast.walk(tree):
        word, said = _called(n), {k.arg: k.value for k in getattr(n, "keywords", ()) if isinstance(n, ast.Call)}
        # a text on its own line explains the code
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) or word in QUIET:
            done |= inside(n)
        if isinstance(n, (ast.List, ast.Tuple)):
            lists.update((id(e), n) for e in n.elts)
        if word == "island" and "board" in said:
            board |= inside(said["board"])
        if word == "say" and getattr(said.get("who"), "value", None) == "the_board":
            board |= inside(n)
    # what comes after a last day gets read on the day after that one
    later = {}
    for n in untils:
        done |= inside(n.args[0], n.args[1])
        if not not_a_day(getattr(n.args[0], "value", None)):
            for part in inside(*n.args[2:], *(k.value for k in n.keywords)):
                later[part] = date.fromisoformat(n.args[0].value) + timedelta(1)
    for n in ast.walk(tree):
        # the buttons of a question get counted, so none of them can go away
        if _called(n) == "choose" and n.args and isinstance(n.args[0], (ast.List, ast.Tuple)):
            lists.update((id(e), None) for e in n.args[0].elts)

    for n in untils:
        day, line, among = n.args[0], n.args[1], lists.get(id(n))
        day = day.value if isinstance(day, ast.Constant) else None
        last = named(line.value) if isinstance(line, ast.Constant) and isinstance(line.value, str) else None
        if day is not None and not_a_day(day):
            out.append((n.lineno, "has until(%s, ...), and %s." % (_code(n.args[0]), not_a_day(day))))
        elif day and last and day > last:
            out.append((n.lineno, 'has a line that\'s over on %s, so write until("%s", %s)' % (last, last, ", ".join(map(_code, n.args[1:])))))
        elif id(n) in goes and not among:
            out.append((n.lineno, 'has nothing for the day after that, so write that where the dots are: until(%s, %s, "...")' % (_code(n.args[0]), _code(line))))
        elif id(n) in goes and among.elts[0] is n and all(id(e) in goes for e in among.elts):
            out.append((n.lineno, "starts a list that's empty when all of it is over, so add a line that's always true."))
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in done and re.search("[A-Za-z]", n.value):
            there = ahead(n.value, max(now, later.get(id(n), now)), id(n) not in board)
            if there and not there[1]:
                out.append((n.lineno, _NO_YEAR % there[0]))
            elif there and lists.get(id(n)):
                out.append((n.lineno, "has %s in it, so write until(\"%s\", %s), and it's gone by itself after that day." % (there[0], there[1], _code(n))))
            elif there:
                out.append((n.lineno, 'has %s in it, so write until("%s", %s, "..."), with what comes after that day where the dots are.' % (there[0], there[1], _code(n))))
    return sorted(set(out))


# ---- in island.json ---------------------------------------------------------------------

_NO_YEAR = "says %s without a year, so nobody can tell that it's over. Write the year too."


def in_json(said, file, now=None):
    """The same for an island.json that has nothing else wrong with it, as sentences like the ones in manifest.py."""
    out, extras = [], said.get("extras", {})

    def look(label, line, how):
        text, day = (line, None) if isinstance(line, str) else (line["text"], line.get("until"))
        if day:
            last = named(text)
            if last and day > last:
                out.append('%s has an "until" that\'s later than the day in its text, so write "until": "%s".' % (label, last))
            return
        there = ahead(text, now, how == "talk")
        if not there:
            return
        if not there[1]:
            out.append("%s %s" % (label, _NO_YEAR % there[0]))
        elif how == "always":
            out.append("%s has %s in it, and this one never goes away, so write it without the date." % (label, there[0]))
        elif how == "fact":
            out.append('%s has %s in it, so write "until": "%s" next to its "text", and it\'s gone by itself after that day.' % (label, there[0], there[1]))
        else:
            out.append('%s has %s in it, so write it like this, and it\'s gone by itself after that day: {"text": %s, "until": "%s"}' % (
                label, there[0], _quoted(text), there[1]))

    look('"about" in %s' % file, said["about"], "always")
    for line in said.get("later_years", ()):
        look('A line of "later_years" in %s' % file, line, "always")
    for how, lines in said.get("people_say", {}).items():
        for line in lines if isinstance(lines, list) else [lines]:
            look('%s"%s" of "people_say" in %s' % ("A line of " if isinstance(lines, list) else "", how, file), line, "talk")
    for what, facts in said.get("facts", {}).items():
        label, facts = '"%s" of "facts" in %s' % (what, file), facts if isinstance(facts, list) else [facts]
        for fact in facts:
            look(label, fact, "fact")
        if facts and all("until" in f for f in facts):
            out.append('%s has nothing left when that\'s over, so write a second one that\'s always true: "%s": [{...}, {...}]' % (label, what))
    for line in extras.get("yearbook", ()):
        look('A line of "yearbook" in %s' % file, line, "always")
    for line in extras.get("learned", {}).values():
        look('A line of "learned" in %s' % file, line, "always")
    report = extras.get("report", {})
    for part, lines in report.items():
        for line in lines:
            look('A line of "%s" in %s' % (part, file), line, "line")
    every = [line for lines in report.values() for line in lines]
    if every and all(isinstance(line, dict) and "until" in line for line in every):
        out.append('"report" in %s has nothing left when all of it is over, so add a line that\'s always true.' % file)
    return out


def main(argv=()):
    from tools import errors, manifest
    bad = 0
    for folder in [os.path.abspath(a) for a in argv] or manifest.islands():
        file = manifest.called(folder) + "/island.json"
        isle = manifest.read(folder)
        found = [w["say"] for w in errors.last_days(folder)] + (in_json(isle.said, file) if "about" in isle.said else [])
        bad += len(found)
        print("\n    ".join([os.path.basename(folder)] + found) if found else "%s  ok" % os.path.basename(folder))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
