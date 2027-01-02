"""The rocks that float up to the machine. Only the first one is painted, the others are a drawing until his level has a star, and then the color runs over them."""
from vine import fx, get, look_at, set_flag, show, sound, view, wait

ROCKS = [2, 3, 4, 5, 6]


def arriving():
    rank = yield get("rank")
    if "saw him" not in (yield get("flags")):
        # the very first time he sees the whole kraken and his machine, because from the dock they're too high up
        yield wait(300)
        yield look_at("all_of_him", ms=3400)
        yield set_flag("saw him")
    if not rank.get("stars") and not rank["taken"]:
        return
    new = "painted" not in (yield get("flags"))
    if new:
        yield wait(200)
        yield view("island")
    for number in ROCKS:
        if new:
            # quick, because nothing else works while he watches
            yield wait(120)
            yield sound("plop")
        yield show("block_%d" % number)
        yield show("light_%d" % number, False)
    if new:
        yield fx("spark", anchor="block_%d" % ROCKS[-1])
        yield wait(200)
        yield view("walk")
        yield set_flag("painted")
