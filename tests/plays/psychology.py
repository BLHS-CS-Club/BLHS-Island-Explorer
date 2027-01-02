"""How somebody plays psychology. tools/people.py says what me can do."""

def plays(me, game):
    if hasattr(game, "pencil"):
        ride(me, game)
    else:
        catch(me, game)


# ---- year 1

NAMES = {"l": "left", "r": "right", "u": "up", "d": "down"}
SPOTS = {"l": (200, 214), "r": (440, 214), "u": (320, 120), "d": (320, 290)}


def catch(me, game):
    """In the first test he sees every thing coming, and after that he goes by the arrow. Now and then he believes a wrong shout."""
    if game.part in ("first", "test"):
        turn(me, game)
    elif game.part == "back":
        if game.asks:
            me.press("left" if me.knows("the bear", 0.5) else "right", "had he seen it")
        elif me.clicks:
            me.aim(100, 200)
            me.hold("mouse", "back")
        else:
            me.hold("left", "back")
    elif game.part == "storm":
        me.mash("left")
    elif game.asks:
        if me.thinks(game.part, 3.4):
            me.press("space", game.part)
    elif game.part == "jump":
        me.press("up", "jump")


def turn(me, game):
    side, now = game.turns[-1][2], None
    for i, f in enumerate(game.flies):
        if f.got is None:
            break
    else:
        return
    if game.part == "first" or game.nth == 1:
        # what's in the air already. he knows where the one after that comes from before he's got this one
        for g in game.flies[i:i + 3]:
            if game.T < g.when - g.air + 0.08:
                return
            if g.side != side:
                go(me, g.side, g.when, f.when + 0.05 - game.T if g is not f and game.T < f.when else None)
                return
    elif game.shows and game.arrow.alpha == 1:
        now = game.shows
        if game.shouted and not me.knows(("shout", game.shouts), 0.85):
            now = game.shouted
        if now != side or now == "d":
            go(me, now, (f.side, f.when, now), None)


def go(me, side, what, into):
    if me.clicks:
        if (into is None or into < 0.02) and me.thinks(("where", what), 0.12):
            me.aim(*SPOTS[side])
    else:
        me.press(NAMES[side], what, into=into)


# ---- year 2

def ride(me, game):
    """He presses when the arm points at the next cell, on every gap in a lane, and as fast as he can on the fat ones."""
    place = game.place
    if not place:
        if not game.pressed:
            me.press("space", "the key" + str(game.presses))
        return
    way = place.ride
    if hasattr(way, "beads"):
        if way.open and not way.right[way.n]:
            me.press("space", ("gap", place.back, way.n), into=-way.ago())
        elif not way.done and not way.right[way.n + 1]:
            me.press("space", ("gap", place.back, way.n + 1), into=way.into())
    elif hasattr(way, "lamps"):
        if not way.done and not way.flies and way.out <= 0:
            me.press("space", ("lamp", game.presses, int((way.turn - way.lamps[2].way - 40) // 360)), into=way.into())
    elif way.done or way.flies or way.out > 0 or way.stuck:
        return
    elif way.cell.kind == "big":
        me.mash("space", ("big", way.on))
    elif way.age == way.cell.lead:
        # his arm has stopped right at the ring and the key is bright, so there's nothing to time
        me.press("space", ("waits", type(place).__name__, way.on, way.tries))
    else:
        # every time the arm comes round is a new chance
        me.press("space", (type(place).__name__, way.on, way.tries, int((way.age - way.cell.lead + 0.4) // way.again())), into=way.into())
