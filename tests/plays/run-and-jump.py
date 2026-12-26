"""How somebody plays the loose barrels. tools/people.py says what me can do."""


def plays(me, game):
    him = game.thor
    # in how many seconds he's at each thing that's coming, and the barrels come toward him
    comes = [((t.x - him.x) / max(game.speed + (40 if t.picture == "barrel" else 0), 1), t) for t in game.things if him.x - 30 < t.x < him.x + 500]
    gulls = [seconds for seconds, t in comes if t.picture.startswith("gull")]
    for seconds, thing in comes:
        # for a jump at this moment he'd be up there from 0.1 to 0.65 seconds later
        if thing.picture.startswith("gull") or thing.points and any(abs(gull - seconds) < 0.4 for gull in gulls):
            continue
        if seconds < 1.3:
            return me.press("space", thing, into=seconds - 0.36)
    me.thinks("what comes next", 99)
