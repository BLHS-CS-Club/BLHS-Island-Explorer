"""Works out what somebody meant with a line python can't read.

Python often stops at the line after the mistake and says something that only helps when you know
python already. So this changes one small thing at a time, a colon, a comma or the spaces in front,
until python can read on. That change is nearly always what was missing, and the sentence says it.
"""
import ast
import difflib
import re

# the words a line can start with, and all the words python has
STARTS = "import from class def if elif else for while return yield with try except pass break continue".split()
WORDS = STARTS + "in not and or is as lambda".split()
# these need a : at the end of their line
OPENS = "class def if elif else for while with try except".split()
# how other languages write it
OTHERS = (("&&", " and "), ("||", " or "), ("else if", "elif"), ("++", " += 1"), ("--", " -= 1"), ("//", "#"))

# one piece of a line: some text, a comment, a number, a word or a sign
PIECE = re.compile(r'''[rbf]?"(?:\\.|[^"\\])*"|[rbf]?'(?:\\.|[^'\\])*'|#.*|\d[\w.]*|[^\W\d]\w*|\S''')


def stuck(rows):
    """The first line python can't read, or 0 when it can read all of them."""
    try:
        ast.parse("\n".join(rows))
        return 0
    except SyntaxError as e:
        return e.lineno or 1
    except ValueError:
        return 1


def is_word(piece):
    return bool(re.match(r"[^\W\d]\w*$", piece))


def ends_something(piece):
    """If a value can end with this piece, like a name, a number, text or a closing bracket."""
    return piece not in WORDS and bool(re.search(r"""[\w"')\]}]$""", piece)) and len(piece.strip("\"'")) + is_word(piece) > 0 or piece in ('""', "''")


def begins_something(piece):
    return piece not in WORDS and bool(re.match(r"""[\w"'\[({]""", piece)) and piece not in ('"', "'")


def short(piece):
    return piece if len(piece) < 28 else piece[:24].rstrip() + "..." + piece[0]


def ways(row, known=()):
    """What one line could have been, as (the line, what was wrong with it), with the likely ones first. `known` are the words the game brings."""
    found = [m for m in PIECE.finditer(row) if m.group()[0] != "#"]
    if not found:
        return
    said, first = [m.group() for m in found], found[0].group()

    def swap(n, new):
        return row[:found[n].start()] + new + row[found[n].end():]

    def behind(n, new):
        return row[:found[n].end()] + new + row[found[n].end():]

    for n, word in enumerate(said):
        if is_word(word) and word not in WORDS:
            among = STARTS if n == 0 else WORDS
            for near in [w for w in among if w != word and sorted(w) == sorted(word.lower())] + difflib.get_close_matches(word.lower(), among, 3, 0.6):
                yield swap(n, near), ("writes %s with a big letter, and python only knows %s with small ones." if near == word.lower()
                                      else "has %s in it. Did you mean %s?") % (word, near)
    for theirs, ours in OTHERS:
        if theirs in row:
            yield row.replace(theirs, ours).rstrip() if ours != "#" else row.replace(theirs, ours, 1), (
                "starts a comment with //, and in python it starts with #." if ours == "#" else "has %s in it, and python writes that %s." % (theirs, ours.strip()))
    if said[-1] == ";" and first in OPENS:
        yield swap(-1, ":"), "has a ; at the end, and it needs a : there."
    if said[-1] != ":" and first in OPENS:
        yield behind(-1, ":"), "needs a : at the end."
    # a dot where a comma goes
    for n, word in enumerate(said[:-1]):
        if word == "." and (row[found[n].end()] == " " or said[n + 2:n + 3] == ["="]):
            yield swap(n, ","), "has a dot where a comma goes."
        elif word[0].isdigit() and word[-1] == ".":
            yield swap(n, word[:-1] + ","), "has a dot where a comma goes."
    # text with a ' in the middle of it
    if row.count("'") > 2:
        a, b = row.index("'"), row.rindex("'")
        yield row[:a] + '"' + row[a + 1:b] + '"' + row[b + 1:], "has a ' in the middle of its text, and the text ends there. Put \" around the text instead."
    # nothing between two things that need something there
    gaps = [n for n in range(len(said) - 1) if ends_something(said[n]) and begins_something(said[n + 1])
            and not (is_word(said[n]) and said[n + 1] in "([") and not (said[n][-1] in ")]" and said[n + 1] in "([")]
    for n in gaps:
        lead = said[:n + 1]
        inside = sum((w in ("(", "[", "{")) - (w in (")", "]", "}")) for w in lead) > 0
        # two words with nothing between them are mostly something somebody reads
        loose = first not in ("def", "class", "from") and all(is_word(w) and w not in known and w != "self" for w in said[n:n + 2]) and "." not in said[max(n - 1, 0):n + 3]
        if inside and loose:
            yield behind(n, ","), "has %s and %s next to each other. If that's text it needs quotes around it, and if it's two things they need a comma between them." % (said[n], said[n + 1])
        elif inside or first == "from" or "=" in lead and not loose:
            yield behind(n, ","), "is missing a comma between %s and %s." % (short(said[n]), short(said[n + 1]))
        elif first not in WORDS and said[n] not in known and all(w == "." or is_word(w) for w in lead):
            yield behind(n, " ="), "is missing an = after %s." % "".join(lead)
    if len(said) > 3 and said[1] == "=" and all(is_word(w) or w in ",.!?'" for w in said[2:]):
        yield row[:found[2].start()] + '"text"', 'needs quotes around its words, like %s = "%s".' % (first, short(row[found[2].start():].strip()))
    # brackets that don't come in twos
    for opens, closes in ("()", "[]"):
        if said.count(closes) == said.count(opens):
            continue
        if said.count(closes) > said.count(opens):
            sure = [n for n in gaps if is_word(said[n])] if opens == "(" else [n for n, w in enumerate(said[:-1]) if w in ("(", ",") or w == "=" and not is_word(said[n + 1])]
            loose = [n for n, w in enumerate(said[:-1]) if is_word(w) and w not in WORDS and said[n + 1] != "("] if opens == "(" else []
            for n in sure:
                yield behind(n, opens), "has a %s and no %s that goes with it. The %s goes in front of %s." % (closes, opens, opens, short(said[n + 1]))
            if first not in ("class", "def"):
                for n in [n for n, w in enumerate(said) if w == closes][::-1]:
                    yield swap(n, ""), "has one %s too many." % closes
            for n in loose[::-1]:
                yield behind(n, opens), "has a %s and no %s that goes with it. The %s goes after %s." % (closes, opens, opens, short(said[n]))
        for n, w in enumerate(said):
            # the wrong one of the two
            if w in (")", "]") and w != closes:
                yield swap(n, closes), "has a %s where a %s goes." % (w, closes)
    if ":" in said[:-1] and first not in OPENS:
        yield swap(said.index(":"), " ="), "has a : where an = goes."
    if "==" in row and first not in WORDS:
        yield row.replace("==", "=", 1), "has two = signs, and that only asks if two things are the same. One = is enough to change something."


def one_change(rows, line, known=()):
    """The one small change that lets python read on, as (its line, what was wrong), or nothing when there isn't one."""
    here = min(line, len(rows))
    over = next((n for n in range(here - 1, 0, -1) if rows[n - 1].strip()), 0)
    further = None
    for n in [here] + [over] * (over > 0):
        for new, rest in ways(rows[n - 1], known):
            if new == rows[n - 1]:
                continue
            now = stuck(rows[:n - 1] + [new] + rows[n:])
            if not now:
                return n, rest
            # another mistake further down is a different one
            if now > here + 1 and not further:
                further = n, rest
    return further


# ---- the spaces in front of a line ------------------------------------------------------

def width(row):
    return len(row) - len(row.lstrip())


def odd(rows):
    """How many things python can read but nobody writes. The best way to line the code up is the one with the fewest."""
    n = 0
    for part in ast.walk(ast.parse("\n".join(rows))):
        for name in ("body", "orelse", "finalbody"):
            block = getattr(part, name, None)
            if not isinstance(block, list) or not block:
                continue
            # what belongs to a line starts four further to the right
            if hasattr(part, "col_offset") and block[0].lineno > part.lineno and not isinstance(block[0], ast.ExceptHandler):
                n += block[0].col_offset - part.col_offset not in (4, 0 if name == "orelse" else 4)
            n += sum(isinstance(one, (ast.Return, ast.Break, ast.Continue)) for one in block[:-1])
            if isinstance(part, ast.ClassDef):
                n += sum(not isinstance(one, (ast.FunctionDef, ast.ClassDef, ast.Assign, ast.AnnAssign, ast.Pass)) for one in block[1:])
            if isinstance(part, (ast.ClassDef, ast.Module)):
                n += sum(isinstance(name, ast.Name) and name.id == "self" for one in block if not isinstance(one, (ast.FunctionDef, ast.ClassDef)) for name in ast.walk(one))
                n += sum(isinstance(one, ast.FunctionDef) and [a.arg for a in one.args.args][:1] == ["self"] for one in block) * isinstance(part, ast.Module)
        if isinstance(part, (ast.For, ast.While)) and part.orelse and not any(isinstance(x, ast.Break) for x in ast.walk(part)):
            n += 1
        if isinstance(part, ast.FunctionDef):
            n += sum(isinstance(x, ast.FunctionDef) for x in ast.walk(part)) - 1
            n -= sum(isinstance(x, (ast.Yield, ast.Return)) for x in ast.walk(part))
        # a yield or a return outside of a function
        n += isinstance(part, (ast.Yield, ast.Return))
    return n


def fits(rows, n, needs):
    """If the code is fine when line n starts with that many spaces."""
    now = rows[:n - 1] + [" " * needs + rows[n - 1].lstrip()] + rows[n:]
    return not stuck(now) and not odd(now)


def spaces(rows, line):
    """The line that starts in the wrong place, as (its line, how many spaces it needs, the line it has to match), or nothing.

    The last one is only there when it could be either of the two.
    """
    here = min(line, len(rows)) - 1
    full = [n for n, row in enumerate(rows) if row.strip() and not row.lstrip().startswith("#")]
    found = []
    for n in [n for n in full if n <= here][-30:] + [n for n in full if n > here][:1]:
        over = max([m for m in full if m < n], default=None)
        under = min([m for m in full if m > n], default=None)
        has, top = width(rows[n]), width(rows[over]) if over is not None else 0
        could = set(range(0, top + 5, 4)) | {top} | ({width(rows[under])} if under is not None else set())
        found += [(n, needs, under) for needs in sorted(could, key=lambda k: (abs(k - has), k != top)) if needs != has and fits(rows, n + 1, needs)][:1]
    if not found:
        return None
    # python only notices it on a later line, so it's the first one
    n, needs, under = found[0]
    either = under is not None and needs == width(rows[under]) and (under, width(rows[n])) in [one[:2] for one in found]
    return n + 1, needs, under + 1 if either else None


def lined_up(has, needs):
    """The rest of the sentence about a line that starts in the wrong place."""
    rest = "has %s in front of it, and it needs %s." % ("no spaces" if not has else "1 space" if has == 1 else "%d spaces" % has, needs or "none")
    if needs - has == 4:
        rest += " Click in front of the first word there and press Tab."
    if has - needs == 4:
        rest += " Click on that line and press Shift and Tab."
    return rest
