# the island in the middle, where the school is
from grape import on_start, on_talk
from heard import around_town
from people import ON_THE_WAY, PEOPLE
from vine import award, end_run, get, greet


@on_start
def arrive():
    year = yield get("year")
    flags = yield get("flags")
    if "yearbook:y%d" % year in flags:
        yield end_run()
    else:
        yield from say_hi(year, flags)


def say_hi(year, flags):
    """Everybody he walks past says one sentence and he never has to stop. What he did comes first."""
    news = yield get("news")
    for line, flag in around_town(news, flags):
        yield greet(ON_THE_WAY, line, flag=flag)
    for name in ON_THE_WAY + [n for n in PEOPLE if n not in ON_THE_WAY]:
        flag = heard(name, year)
        if flag not in flags:
            yield greet(name, PEOPLE[name].years[year - 1], flag=flag)


def heard(name, year):
    return "heard:%s:y%d" % (name, year)


def answers(name):
    tip, fact, years = PEOPLE[name]

    @on_talk(name)
    def tell():
        """The tip comes first, then the sentence for this year, and after that he can hear the tip again."""
        year = yield get("year")
        flags = yield get("flags")
        if "asked:" + name in flags and heard(name, year) not in flags:
            yield greet(name, years[year - 1], flag=heard(name, year))
        else:
            yield greet(name, tip, flag="asked:" + name)
            if fact:
                yield award(fact=fact)


# whoever has no tip is only there when he walks past, so nobody at the ship asks him to stop
for name in PEOPLE:
    if PEOPLE[name].tip:
        answers(name)
