"""How somebody plays year 3 of cross country: he runs from one tired teammate to the next, rings for the cow, and lights the way in the dark."""

FEET = (290, 206, 122)


def run_to(me, game, x, ledge):
    """Gets to a spot on one of the ledges, and hops over whatever stands in his way."""
    him, way = game.thor, 1 if x > game.thor.x else -1
    for it in game.things:
        gap = (it.x - him.x) * way
        if it.ledge == game.ledge and 12 < gap < 170 and abs(x - him.x) > gap - 12:
            into, what = (gap - 58) / 380, (it.kind, it.x, way)
            if me.clicks:
                me.click((him.x + 90 * way, FEET[ledge] - 34), what, into=into)
            else:
                me.press("space", what, into=into)
    if me.clicks:
        return me.aim(x, FEET[ledge] - 34)
    if ledge != game.ledge:
        me.press("up" if ledge > game.ledge else "down", ("leap", game.ledge, ledge))
    if abs(x - him.x) > 12:
        me.hold("right" if way > 0 else "left", "run", till=abs(x - him.x) / 380)


def seen(one):
    return 10 < one.x < 630


def five(me, game):
    if game.heat == 2:
        return dark(me, game)
    if not game.going and not game.warm:
        return
    him, early = game.thor, {"slow": 0.05, "normal": 0.15, "good": 0.3}[me.name]
    if game.heat == 1 and cow(me, game):
        return
    tired = [one for one in game.ours if one.far < 2330 and seen(one) and one.breath < early and one.fast <= 0]
    after = getattr(me, "after", None)
    if after not in tired:
        me.after = after = min(tired, key=lambda one: abs(one.x - him.x) / 380 + 0.35 * abs(one.ledge - game.ledge) + one.breath) if tired else None
    if after:
        lead = 30 * (1 if after.x > him.x else -1)
        run_to(me, game, max(16, min(624, after.x + lead)), after.ledge)


def cow(me, game):
    """He gets in front of a few of theirs and rings."""
    if not game.cow or not me.knows("the cow", 0.85) or not me.thinks("the cow", 1.5):
        return False
    if game.told and "blue hand" in game.told:         # the line on top says what helps more right now
        return False
    cow = game.cow
    if cow.stays > 0.5 or cow.full > 0.3 or cow.to or cow.leap or game.time - getattr(me, "rang_at", -9) < {"slow": 7, "normal": 4, "good": 2.5}[me.name]:
        return False
    best = None
    for ledge in range(3):
        theirs = sorted([one.x for one in game.rivals if one.ledge == ledge and -60 < one.x < 470 and one.far < 2200])
        if theirs:
            x = max(100, theirs[-1] + 130)
            many = len([t for t in theirs if t > x - 420]) - 0.4 * len([one for one in game.ours if one.ledge == ledge and x - 420 < one.x < x])
            many -= (abs(x - game.thor.x) / 380 + 0.4 * abs(ledge - game.ledge)) * 0.8
            if best is None or many > best[0]:
                best = many, x, ledge
    if not best or best[0] < 0.6:
        return False
    many, x, ledge = best
    if game.ledge == ledge and x - 60 < game.thor.x < x + 130 and not game.leap:
        what = ("ring", int(game.time * 1.5))
        if me.clicks:
            me.click((game.thor.x, FEET[ledge] - 34), what)
        else:
            me.press("space", what)
        if game.rung > getattr(me, "rings", 0):
            me.rings, me.rang_at = game.rung, game.time
        return True
    run_to(me, game, x, ledge)
    return True


def dark(me, game):
    """The next lantern first, then a high five when his tongue hangs out, and in between he runs ahead."""
    if not game.going and not game.warm:
        return
    boy, him = game.boy, game.thor
    off = [lamp for lamp in game.lamps if lamp.far > boy.far + 6 and not lamp.burns]
    on_way = [lamp for lamp in game.lamps if lamp.far > boy.far + 6]
    near = on_way.index(off[0]) if off else 9
    ahead = {"slow": 0, "normal": 1, "good": 1}[me.name]
    if near == 0:
        return run_to(me, game, off[0].x, off[0].ledge)
    if boy.breath < 0.1 and boy.fast <= 0 and seen(boy):
        return run_to(me, game, max(16, min(624, boy.x + (30 if boy.x > him.x else -30))), boy.ledge)
    if near <= ahead:
        return run_to(me, game, off[0].x, off[0].ledge)
    if seen(boy) and abs(him.x - boy.x) > 90:
        run_to(me, game, min(620, boy.x + 50), boy.ledge)
