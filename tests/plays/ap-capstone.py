"""Somebody who plays AP Seminar and AP Research."""
import math


def plays(me, game):
    if game.level == 1:
        says_who(me, game)
    else:
        ask_everybody(me, game)


def says_who(me, game):
    man = game.man
    if game.part == "waits":
        return me.press("space", "go")
    key = "mouse" if me.clicks else "space"
    if game.part == "school" and game.pulls < 3:
        return me.press("space", ("pull", game.pulls))
    if game.part == "dives" and game.ahead and game.ahead.kind == "house":
        if wants(me, game) is False:
            me.hold(key, ("down", round(game.ahead.x)))
        return
    if game.part != "swings" or game.ahead is None:
        return
    if man.lamp is None:
        lamps = [light.x for light in game.lamps if not light.dark and man.x + 14 < light.x < game.ahead.x]
        if not lamps:
            return
        into = man.stuck if man.stuck > 0 else -1 if man.y > 150 else (-60 - man.vy) / 720
        if game.inside:
            into = game.inside["of"] - game.inside["t"] + 0.083
        return me.hold(key, ("throw", lamps[0]), into=into, till=9)
    last = game.ahead.x - man.lamp < 150
    angle = math.degrees(math.atan2(man.x - man.lamp, man.y - 56))
    turning = max(20, math.sqrt(man.vx ** 2 + man.vy ** 2) / max(man.long, 1) * 57.3)
    up = wants(me, game)
    want = (54 if up else -4) if last else 42
    if last and up is None:
        want = 200
    me.hold(key, ("throw", man.lamp), into=0, till=(want - angle) / turning if man.vx > 0 else 1)


def wants(me, game):
    """Which floor he wants to get to, or None while he still thinks."""
    stop = game.ahead
    if stop.kind == "sheets":
        if not me.thinks(stop, 0.9):
            return None
        return stop.right if me.knows(stop, 0.93) else not stop.right
    if not me.thinks(stop, 0.35):
        return None
    right = [r.up for r in stop.rooms if r.role in ("way", "end")]
    if not right:
        return True
    return right[0] if me.knows(stop, 0.96) else not right[0]


def ask_everybody(me, game):
    if game.part == "picks":
        return me.go(330, 268)
    if game.part in ("learns", "asks"):
        return library(me, game)
    if game.part == "runs":
        return shelves(me, game)
    if game.part in ("flies", "dark") and game.goal_now:
        return defends(me, game)


def library(me, game):
    """From behind, never through a light, and the grade he has the fewest of first."""
    thor = game.thor
    free = [w for w in game.crowd if w.state in ("walks", "stands")]
    if game.up > 0 or not free:
        return
    if game.part == "learns":                            # the arrow shows where
        if game.near(free[0]) and not game.sees(free[0]):
            return me.press("space", ("first", round(game.time)))
        return me.go(free[0].body.x - 38, free[0].body.y + 6, near=6)
    fine = [w for w in free if game.asked[w.grade] <= min(game.asked) + 2 and 24 < w.body.x < 616]
    group = [w for w in free if w in game.group]
    if group:                                            # wait next to the table until they laugh
        near = any(game.near(w) for w in group)
        if near and (game.laughing or not me.knows(("table", round(game.time / 4)), 0.8)):
            return me.press("space", ("table", round(game.time / 4)))
        return None if near and not any(game.sees(w) for w in group) else me.go(game.table.x, 296 if game.laughing else 298, near=8)
    if not fine:
        return
    near = [w for w in fine if game.near(w)]
    if near and not any(game.sees(w) for w in near):
        return me.press("space", ("ask", near[0].grade, round(game.time)))
    who = min(fine, key=lambda w: abs(w.body.x - 26 * w.look - thor.x) + abs(w.body.y - thor.y) * 1.3 + game.asked[w.grade] * 30)
    ahead = 0.25 * who.way * who.speed * (who.stops <= 0)
    x, y = who.body.x - 36 * who.look + ahead, who.body.y + 6
    if not me.knows(("lights", round(game.time / 3)), 0.88):
        return me.go(x, y, near=8)

    def dark(px, py, soon):
        for w in free:
            a, b = w.body.x + 42 * w.look + soon * w.way * w.speed, w.body.y
            if ((px - a) / 56) ** 2 + ((py - b) / 35) ** 2 < 1:
                return 0
        return 1
    if not dark(thor.x, thor.y, 0) and 0.05 < game.still < 3.5:
        return                                           # he stands still behind his book
    best = steps(thor.x, thor.y, x, y, lambda px, py: 0 if dark(px, py, 0.2) else 90, 34, (48, 214, 592, 296))
    if best:
        me.go(best[0], best[1], near=6)


def steps(x, y, tx, ty, costs, far, area):
    """The next step on the way there that stays away from everything he shouldn't touch."""
    best, least = None, 9999
    for k in range(17):
        a = k * 0.3927
        px, py = (x + far * math.cos(a), y + far * math.sin(a)) if k < 16 else (x, y)
        if area[0] <= px <= area[2] and area[1] <= py <= area[3]:
            hx, hy = (x + px) / 2, (y + py) / 2
            c = math.sqrt((px - tx) ** 2 + (py - ty) ** 2) + costs(px, py) + costs(hx, hy) * 0.7
            if c < least:
                best, least = (px, py) if k < 16 else None, c
    return (tx, ty) if (tx - x) ** 2 + (ty - y) ** 2 < far * far and not costs(tx, ty) else best


def shelves(me, game):
    """A hop for the low pages, a big jump for the high ones and the wide gaps."""
    from shelves import BIG, GRAVITY, HALF, RUN, TOP
    key = "mouse" if me.clicks else "space"
    here = min(q for q in game.tops if q > game.x - HALF - 9)        # where he stands, or where he comes down next
    while here + 68 in game.tops:                        # two right next to each other
        here += 68
    gap = min(q for q in game.tops if q > here) - here
    page = [p for p in game.pages if here < p.x < here + gap and p.mine]
    big = gap > 170 or bool(page) and page[0].z > 268 - TOP + 70
    if gap < 170 and not me.knows(("gap", round(here)), 0.9):
        big = not big
    if game.air and me.down.get(key):
        me.hold(key, me.jump, till=(0.3 if me.big else 0.03) - (game.vy + BIG) / GRAVITY)
        return
    leap = here + (22 if gap > 170 else -14 if big else 4)
    me.big, me.jump = big, ("jump", round(here))
    me.hold(key, me.jump, into=(leap - game.x) / RUN / game.pace(), till=9)


def defends(me, game):
    """To the closest lantern that's right, around the wrong ones, and then into the middle of the shadow."""
    if game.part == "dark":
        return steers(me, game, 586, 216) if me.thinks("wrong", 1.4) else None
    if not me.thinks(game.goal_now, 0.8):
        return
    left = [q for q in game.right_ones if q not in game.ring]
    wrong = [q for q in game.lamps if q not in game.right_ones and not q.down] if me.knows(("around", round(game.time / 2)), 0.9) else []
    arms = [(h.x - (190 if h.n else -190), 238 - h.z) for h in game.hands]
    x, y = min([q.home for q in left], key=lambda q: abs(q[0] - game.x) + abs(q[1] - game.y)) if left else (334, 86)

    def costs(px, py):
        return sum(80 for q in wrong if (q.home[0] - px) ** 2 + (q.home[1] - py) ** 2 < 900) + sum(120 for a, b in arms if (a - px) ** 2 + (b - py) ** 2 < 3000)
    best = steps(game.x, game.y, x, y, costs, 40, (34, 62, 606, 206))
    if best:
        steers(me, game, best[0], best[1])


def steers(me, game, x, y):
    if me.clicks:
        return me.aim(x, y)
    if abs(x - game.x) > 12:
        me.hold("right" if x > game.x else "left")
    if abs(y - game.y) > 10:
        me.hold("down" if y > game.y else "up")
