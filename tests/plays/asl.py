"""How somebody plays the two days with the big hands. tools/people.py says what me can do."""


def plays(me, game):
    part = game.part
    if part and not part.over:
        {"Door": door, "Boat": boat, "School": school, "Butterfly": butterfly, "Night": night}.get(type(part).__name__, mash)(me, game, part)


def tap(me, what, into=None):
    """A short press, with the key or with the button of the mouse."""
    me.hold("mouse", what, into=into, till=-1) if me.clicks else me.press("space", what, into=into)


def move(me, game, x, near=16, most=300, slide=0):
    """Moves the hands there. True once they are."""
    far = x - game.hands.x
    if me.clicks:
        me.aim(x, 200)
        return abs(far) < near
    held = next((key for key in ("left", "right") if me.down.get(key, 0) > me.now and ("hold", key, "move") in me._wants), None)
    if not held and abs(far) < near:
        return True
    key = held or ("right" if far > 0 else "left")
    # at the edge of the screen he lets go too. in the browser a key needs a moment until the hands move, so he waits a bit before he believes that they stand
    if getattr(me, "stood", None) != game.hands.x:
        me.stood, me.since = game.hands.x, me.now
    stands = game.hands.x not in (None, x) and me.now - me.since > 0.35
    me.hold(key, "move", till=-9 if held and stands else ((far if key == "right" else -far) - slide) / most)
    return False


def spot(me, game, part, x):
    """Goes to one of the spots, with as many presses as it takes. True once the hands are there."""
    if me.clicks:
        me.aim(x, 200)
    elif part.spots[game.spot] != x:
        me.mash("right" if x > part.spots[game.spot] else "left", x)
    return part.spots[game.spot] == x


def door(me, game, part):
    """Holds it open as long as somebody waits, and lets go in time when a gull is on its way."""
    key = "mouse" if me.clicks else "space"
    coming = [b.due - game.time for b in part.birds if b.x < 640]
    soon = min(coming) if coming else 9
    # once it's open he keeps an eye on the gull, and lets go a little earlier when he isn't that quick
    if part.line and part.line[0].x > 180 and (soon > 0.9 or me.down.get(key, 0) > me.now):
        me.hold(key, "open", till=soon - {"slow": 0.5, "normal": 0.35, "good": 0.25}[me.name] if coming else None)


def boat(me, game, part):
    """Fills it up, goes across, and jumps over what floats there."""
    if not part.aboard:
        me.out = False
    elif len(part.aboard) == part.SEATS:
        me.out = True
    out = getattr(me, "out", False)
    move(me, game, part.HIGH if out else part.LOW, 20, 330, 40)
    thing = part.thing
    if thing and part.air is None and (thing.x > game.hands.x) == out and (out or not part.aboard):
        far = abs(thing.x - game.hands.x) - 155
        if far < 160:
            tap(me, (me._name(thing), out), into=far / 330)


def school(me, game, part):
    """Picks a gull that has just sat down, goes there and claps over it."""
    if part.claps is not None:
        me.bird = None
        return
    there = [b for b in part.birds if b.sits and b.bar and me.thinks((id(b), round(b.table.x)), 0.1)]
    if getattr(me, "bird", None) not in there:
        fresh = [b for b in there if b.bar > 0.35]
        me.bird = min(fresh, key=lambda b: abs(b.x - game.hands.x)) if fresh else None
    if me.bird and spot(me, game, part, me.bird.table.x):
        tap(me, (id(me.bird), me.bird.table.x))


def mash(me, game, part):
    if me.clicks:
        me.hold("mouse", part.much, till=-1)
    else:
        me.mash("space")


def butterfly(me, game, part):
    """Looks at what comes next, flaps fast to get up there and now and then to stay there."""
    ahead = [t for t in part.things if t.x > part.X - 60 and (t.kind != "team" or t.waits)]
    want = 160
    if not game.pressed:
        # nothing moves before the first press, and the key hangs next to the hands
        return tap(me, "the first one")
    if ahead:
        thing = min(ahead, key=lambda t: t.x)
        if me.thinks(me._name(thing), 0.1):
            want = {"team": 196, "tree": 204 - thing.much, "truck": 148, "cloud": thing.much + 104}[thing.kind]
    y = game.hands.y
    if y > want + 26:
        me.hold("mouse", part.flaps, till=-1) if me.clicks else me.mash("space")
    elif part.fall >= 0:
        tap(me, ("up here", part.flaps), into=(want - y) / max(40, part.fall))


def where(me, part, way, what, into=None, till=None):
    """Puts the hands over him, under him or in front of him, with the key or with the mouse."""
    if me.clicks:
        me.aim(part.far + part.at + {"up": 0, "down": 0, "right": 90}[way], 204 - part.high + {"up": -70, "down": 60, "right": 0}[way])
        me.hold("mouse", (way, what), into=into, till=till)
    elif way == "up":
        me.press("up", (way, what), into=into)
    else:
        me.hold(way, (way, what), into=into, till=till)


def night(me, game, part):
    """Runs from A to Z: a door for the wind, a boat for the sea and a butterfly for a castle."""
    phase = part.phase
    if phase == "opening":
        if me.thinks("a book", 0.3):
            tap(me, part.opened)
    elif phase == "trying":
        for key in ("over", "front", "under"):
            if key in part.keys_up:
                return where(me, part, {"over": "up", "front": "right", "under": "down"}[key], "try", till=0.3)
    elif phase == "running":
        for piece in part.pieces:
            if not piece.done:
                return reach(me, game, part, piece)
    elif phase == "breathing":
        if part.sails:
            return
        if part.breath == "in":
            where(me, part, "up", ("cloud", part.on, part.flaps, part.turns), till=-1)
        else:
            where(me, part, "right", ("breath", part.turns))
    elif phase == "flashing":
        if part.flashes < 2 and me.thinks("flash", 0.5):
            tap(me, ("flash", part.flashes))
    elif phase == "flying":
        ahead = [t for t in part.dreams if t.kind == "star" and t.x > part.far + part.at]
        if ahead and part.high < ahead[0].z - 24 and part.up < 40:
            where(me, part, "up", round(game.time * 4), till=-1)
    elif phase == "closing":
        tap(me, "the end")


def reach(me, game, part, piece):
    kind, name = piece.needs, piece.letter
    # now and then somebody takes the wrong one, and sees it only when it's nearly there
    if kind == "front":
        if piece.state == "out":
            where(me, part, "right", name, into=(piece.curl.x - part.thor.x - 148) / (300 + part.speed) - 0.2)
        elif piece.state == "push":
            where(me, part, "right", name)
    elif kind == "under":
        if piece.ahead < 420:
            where(me, part, "down", name, into=piece.ahead / part.speed - 0.2)
    elif piece.ahead < 420:
        high = piece.much > 40
        flaps = getattr(me, "flaps", {})
        me.flaps = flaps
        if part.up <= 0 and part.high <= 0:
            where(me, part, "up", (name, 1), into=(piece.ahead - (196 if high else 112)) / part.speed, till=-1)
        elif high and part.up < 90 and part.high < piece.much + 4:
            where(me, part, "up", (name, 2), into=-0.2, till=-1)
        elif part.high < piece.much and part.up < 0:
            where(me, part, "up", (name, 3), into=-0.2, till=-1)
