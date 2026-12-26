"""Somebody who plays Game Design for the first time. Year 1: runs, jumps, and pulls the thing until the dots land on it.
Year 2: gives the boss a warning, gets out of the light, runs up his arm and jumps on his head."""


def plays(me, game):
    if game.level == 1:
        unfinished(me, game)
    else:
        unfair(me, game)


def pull(me, game):
    """Holds E and pulls until it looks right."""
    halt = game.halt
    h = halt.handle
    if halt.on or (h and h.needed() and me.thinks((id(h), "stop"), 0.4)):
        far = h.right() - h.value
        good = (game.everybody() if game.goal_ledge and not game.head else game.lands) if h.high > 50 else abs(far) < 0.5 or (h.flips and abs(far) < 14 and h.right() > 20)
        if halt.on and good and me.thinks((id(h), "good", game.misses), 0.2):
            return False
        me.hold("e")
        if halt.on and not good and me.thinks((id(h), "pull"), 0.3):
            more = far > 0
            if h.flips:
                more = not more
            key = ("right" if more else "left") if h.axis == "x" else ("up" if more else "down")
            # the ship is quick, so he lets go of the arrow long before it's there
            if abs(far) > (0.25 * h.fast if h.high > 50 else 12):
                me.hold(key)
            else:
                # one after the other, and he looks at the number
                me.press(key, (id(h), int(h.value + 0.5)))
        return True
    return False


def unfinished(me, game):
    legs = game.legs
    if game.flight:
        coins = [p for p in game.props if p.name == "coin" and -60 < p.wy + game.lift < 210 and p.wy + game.lift < game.flight[1]]
        if coins:
            x = max(coins, key=lambda p: p.wy).wx - game.eye - game.flight[0]
            if abs(x) > 14:
                me.hold("right" if x > 0 else "left")
        return
    if pull(me, game) or not game.free:
        return
    if game.floor and game.wall == 1280 and not game.gate_open:
        # the button first, and then through the gate
        x = game.top.x + game.top.wide / 2
        if legs.on is game.floor:
            if legs.x > x + 8:
                me.hold("left")
            elif legs.x > x - 74:
                me.hold("right")
                # whoever misses it hops again
                me.press("space", ("hop", game.pushed, int(game.t / 1.2)))
            else:
                me.hold("right")
        elif not legs.on:
            me.hold("right" if legs.x < x else "left") if abs(legs.x - x) > 5 else None
        else:
            me.press("space", ("again", game.pushed)) if game.then else me.hold("right")
        return
    if game.back and legs.on is game.back:
        return
    if game.wall == 1920 and legs.heavy > 0.3:
        # nowhere to go, so he stands still and makes himself lighter
        if legs.x < 2060:
            me.hold("right")
        return
    me.hold("right")
    jump(me, game)


def jump(me, game, room=30):
    """Presses jump when the edge comes, and holds it until he's at the top."""
    legs = game.legs
    if legs.on:
        edge = legs.on.x + legs.on.wide - legs.x - room
        if edge < 150 or game.wall in (1920, 2560):
            me.leaps = (round(legs.on.x), game.misses)
            me.hold("space", me.leaps, into=0 if game.wall in (1920, 2560) else edge / 205)
    elif legs.vy < 0 and getattr(me, "leaps", None):
        me.hold("space", me.leaps)


# what each of them makes out of the boss: tenths of a second, balls of ink, hearts
WISHES = {"Slow": (11, 5, 9), "Normal": (8, 6, 15), "Good": (6, 8, 22)}


def unfair(me, game):
    hero, halt = game.hero, game.halt
    h = halt.handle
    if game.back is not None or game.dawn:
        return
    if h and (halt.on or h.needed() and me.thinks((id(h), "stop"), 0.5)):
        wish = WISHES.get(type(me).__name__, (8, 6, 15))
        want = wish[0] if h.high == 20 else wish[1] if h.high == 40 else wish[2]
        far = want - h.value
        if halt.on and abs(far) < 1 and me.thinks((id(h), "good"), 0.3):
            return
        me.hold("e")
        if halt.on and abs(far) >= 1 and me.thinks((id(h), "pull"), 0.3):
            key = "right" if far > 0 else "left"
            if abs(far) > 12:
                me.hold(key)
            else:
                me.press(key, (id(h), int(h.value + 0.5)))
        return
    if not game.free or hero.flat or hero.arc:
        return
    if game.climb:
        i, s, way = game.climb
        if way == 0 and game.hump is not None and s - game.hump < 5.5:
            me.press("space", ("hump", game.runs))
        return
    if game.rope is not None:
        turn = game.rope % 6.283
        if turn > 5.2:
            me.press("space", ("rope", int(game.rope / 6.283)))
        return
    # out of the light
    for i in (0, 1):
        what, gone, (x, y) = game.does[i]
        if what == "warn" and abs(hero.x - x) < 54 and abs(hero.y - y) < 34 and me.thinks(("light", i, x)):
            me.hold("right" if hero.x >= x and x < 545 or x < 190 else "left")
            return
    for one in game.inks:
        if one.back is None and one.gone > 0.55 and abs(one.ball.x - hero.x) < 48 and abs(one.to[1] - hero.y) < 32 and one.ball.z < 96:
            me.press("space", ("ball", id(one)))
            return
    way = None
    for i in (0, 1):
        if game.does[i][0] == "stuck" and me.thinks(("arm", i, game.does[i][2])):
            if game.bridge and i == 1:
                way = (398, 252)
            elif not game.bridge:
                x, y, _ = min(game.arms[i].spots[7:13], key=lambda s: abs(s[0] - hero.x) + abs(s[1] + 6 - hero.y))
                # and on it he keeps running to the head
                way = (x, y + 4) if abs(x - hero.x) > 12 or abs(y + 4 - hero.y) > 12 else (hero.x - 40 + 80 * (i == 0), hero.y)
    if way is None and game.inks:
        # under the next ball
        one = min(game.inks, key=lambda i: abs(i.gone - 0.7))
        if one.back is None and one.gone > 0.2:
            way = (one.to[0], one.to[1])
    if way:
        if abs(way[0] - hero.x) > 9:
            me.hold("right" if way[0] > hero.x else "left")
        if abs(way[1] - hero.y) > 8:
            me.hold("down" if way[1] > hero.y else "up")
