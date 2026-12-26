# the Panther's Maw, the big room inside the mountain that you keep coming back to
from grape import on_start, on_talk
from vine import actor_move, as_a_cutscene, get, open, place, play, say

import lines
from clarke import (
    CLARKE, MET, end_of_year, first_day, new_year, on_tour, says, tour, welcomed, your_name,
)
from counselor import COUNSELOR, cords


@on_start
def walk_in():
    year = yield get("year")
    flags = yield get("flags")
    phase = yield get("phase")
    showing_around = yield from on_tour()
    new = phase in ("core", "plan") and welcomed(year) not in flags

    if MET not in flags or new or phase == "yearbook":
        # Clarke is already on the bridge, so he doesn't stand around for the whole walk
        yield place(CLARKE, CLARKE, off=(30, 16))
    else:
        yield place(CLARKE, "trophy_wall", off=(18, -12))

    if MET not in flags:
        yield from as_a_cutscene(first_day())
    elif showing_around:
        yield place(CLARKE, "thor")
    elif new:
        yield from as_a_cutscene(new_year(year))
    elif phase == "yearbook":
        yield from as_a_cutscene(comes_to_end_it(year))

    if showing_around:
        yield from tour()


def comes_to_end_it(year):
    yield actor_move(CLARKE, "thor")
    yield from end_of_year(year)


@on_talk(CLARKE)
def principal():
    showing_around = yield from on_tour()
    phase = yield get("phase")
    if showing_around:
        yield from tour()
    elif phase == "yearbook":
        year = yield get("year")
        yield from as_a_cutscene(end_of_year(year))
    elif phase in lines.STILL:
        yield says(lines.STILL[phase])
    else:
        name = yield from your_name()
        yield says(lines.NICE % name)


@on_talk("chart_table")
def schedule():
    yield open("planner", wait=True)
    planned = yield get("planned")
    showing_around = yield from on_tour()
    if planned and showing_around:
        yield from tour()


@on_talk("hearth")
def fire():
    advisory = yield get("advisory")
    if not advisory:
        yield say(lines.ADVISORY_DONE)
        return
    yield play(advisory)
    advisory = yield get("advisory")
    showing_around = yield from on_tour()
    if showing_around and not advisory:
        yield from tour()


@on_talk("trophy_wall")
def trophies():
    yield open("wall")


@on_talk("outfitter")
def clothes():
    yield open("wardrobe")


@on_talk(COUNSELOR)
def counselor():
    yield from cords()
