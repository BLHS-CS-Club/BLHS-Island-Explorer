# Principal Clarke: showing you around the first time, starting each year, and ending it
from vine import actor_move, choose, enter, get, lead_to, objective, open, play, say, set_flag

import lines
from counselor import COUNSELOR, yearbook

CLARKE = "principal_desk"
# beside him at the counselor's table, on the side away from the fire
BY_THE_TABLE = (26, 18)

MET = "maw:founding"
GUIDE = "handbook:granted"
MAP = "chart:granted"


def welcomed(year):
    return "vignette:y%d" % year


def says(line):
    return say(line, who=CLARKE, portrait="principal")


def your_name():
    name = yield get("handle")
    return name or "Panther"


def follow_him(spot, off=None):
    yield objective("Follow {principal}.")
    yield lead_to(CLARKE, spot, off=off)
    yield objective(None)


def first_day():
    name = yield from your_name()
    yield actor_move(CLARKE, "thor")
    yield says(lines.HELLO % name)
    yield says(lines.COME_ALONG)
    yield set_flag(MET)
    yield set_flag(welcomed(1))


def tour():
    # skips whatever is already done, so it picks up wherever you left it
    advisory = yield get("advisory")
    if advisory:
        yield from follow_him("hearth")
        yield play(advisory)
        advisory = yield get("advisory")
        if advisory:
            yield says(lines.NOT_PASSED)
            return

    planned = yield get("planned")
    if not planned:
        yield from follow_him("chart_table", off=(16, 16))
        yield open("planner", wait=True)
        planned = yield get("planned")
        if not planned:
            yield says(lines.NOT_SET)
            return

    yield set_flag(GUIDE)
    yield says(lines.GO)
    yield set_flag(MAP)


def on_tour():
    year = yield get("year")
    flags = yield get("flags")
    return year == 1 and MAP not in flags


def new_year(year):
    name = yield from your_name()
    yield actor_move(CLARKE, "thor")
    yield says(lines.WELCOME_BACK[year] % name)
    yield set_flag(welcomed(year))


def best_thing(year):
    """The best thing you did this year. The news has the best island of each year first."""
    news = yield get("news")
    mine = [did for did in news or [] if did["year"] == year]
    for did in mine:
        if did["says"]:
            return " " + did["says"][0]
    return " I heard you finished %s." % mine[0]["name"] if mine else ""


def end_of_year(year):
    name = yield from your_name()
    heard = yield from best_thing(year)
    yield says(lines.THERE_YOU_ARE[year] % name + heard)
    yield says(lines.GET_BOOK[year])
    yield from follow_him(COUNSELOR, off=BY_THE_TABLE)
    done = yield from yearbook(year)
    if done:
        yield choose([lines.SAIL_HOME], prompt=lines.GOODBYE[year], who=CLARKE)
        yield enter("hub")
