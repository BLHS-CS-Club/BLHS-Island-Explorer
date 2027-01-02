# the counselor: your yearbook at the end of a year, and the cords for graduation
from vine import get, open, say, set_flag

import lines

COUNSELOR = "counselor"
MET = "maw:counselor"
# the seal is a medal, and the school doesn't say what the two AP ones are
NOT_CORDS = {"Seal of Biliteracy": "the Seal of Biliteracy", "AP Honors": "AP Honors", "AP Capstone": "AP Capstone"}


def says(line):
    return say(line, who=COUNSELOR)


def called(cord):
    return NOT_CORDS.get(cord["name"], "the %s cord" % cord["name"])


def about(board):
    """How many cords you have, or the one you're closest to and can really still get."""
    board = [c for c in board if c["earned"] or c.get("in_reach", True)]
    earned = [c for c in board if c["earned"]]
    started = [c for c in board if c["progress"] > 0 and not c["earned"]]
    # the two GPA cords move with every grade, so they only count when nothing else has
    started.sort(key=lambda c: (bool(c.get("settlesAtGraduation")), -c["progress"]))
    if len(earned) > 1:
        return lines.EARNED_MORE % len(earned)
    if earned:
        return lines.EARNED % called(earned[0])
    if started:
        so_far = started[0].get("detail") or ""
        return lines.CLOSEST % called(started[0]) + (" " + lines.SO_FAR % so_far if so_far[:1].isdigit() and not started[0].get("settlesAtGraduation") else "")
    if [c for c in board if c["id"] == "career-readiness"]:
        return lines.FIRST_CORD
    return lines.NO_CORDS


def at_graduation(board):
    """What a senior gets to wear. The GPA cords only come at graduation, so a GPA that's high enough counts here."""
    worn = [c for c in board if c["earned"] or (c.get("settlesAtGraduation") and c["progress"] >= 1)]
    if len(worn) > 1:
        return lines.WEAR_MORE % len(worn)
    return lines.WEAR % called(worn[0]) if worn else None


def cords():
    flags = yield get("flags")
    if MET in flags:
        board = yield get("cord_board")
        yield says(about(board))
    else:
        # whoever had Advisory with her has a grade by now and knows who she is
        known = yield get("gpa")
        yield says(lines.WHAT_CORDS if known is not None else lines.HI + " " + lines.WHAT_CORDS)
        yield set_flag(MET)
    yield open("cords", wait=True)


def yearbook(year):
    """Gives you the yearbook, then shows you your cords. It's False if you closed the book before the end."""
    flags = yield get("flags")
    new = MET not in flags
    yield says(lines.YEARBOOK[year])
    yield open("yearbook", wait=True)
    flags = yield get("flags")
    if "yearbook:y%d" % year not in flags:
        return False

    board = yield get("cord_board")
    line = at_graduation(board) if year == 4 else about(board)
    if line:
        yield says(lines.WHAT_CORDS + " " + line if new and year < 4 else line)
        yield set_flag(MET)
        yield open("cords", wait=True)
    return True
