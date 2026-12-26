"""How somebody plays the four trips. tools/people.py says what me can do."""
import random


def plays(me, game):
    if game.level == 1:
        return packs(me, game)
    if game.level == 2:
        return runs(me, game)
    if game.level == 3:
        return dogs(me, game)
    if game.level == 4:
        return train(me, game)


def packs(me, game):
    """Year 1. He digs to the nearest passport, kicks what's hard on the way, and catches them all again in the sky."""
    if game.place == "outside":
        return me.press("space", "dive")
    if game.place == "heap":
        return finds(me, game)
    if game.place == "floats":
        things = game.passes or game.coins
        if things:
            x, y = game.thor.x, game.thor.y
            it = min(things, key=lambda p: abs(p.x - x) + abs(p.y - p.z - y))
            heads_for(me, it.x - x, it.y - it.z - y, 16)
        return
    if game.place == "sky" and game.told:
        # in the hail he looks for the way through
        balls = [b for b in game.rubbish if b.ice and not b.hit and -30 < b.y - game.thor.y < 190 and me.knows(b, 0.35)]
        if balls and not game.passes:
            def risk(x):
                return sum(max(0, 70 - abs(b.x - x)) * (3 if b.y - game.thor.y < 110 else 1) for b in balls) + abs(x - game.thor.x) * 0.12
            goal = min(range(60, 590, 22), key=risk)
            return heads_for(me, goal - game.thor.x, 0, 14)
        # he goes for the one that flies off, and when there is none for whichever is close
        here = [p for p in game.passes if p.off or p.stolen] or game.passes
        if here:
            now = getattr(me, "after", None)
            if now not in here:
                x, y = game.thor.x, game.thor.y
                now = me.after = min(here, key=lambda p: (not p.off, abs(p.x - x) + abs(p.y - y)))
            if me.thinks(now, 0.25):
                x, y = now.x - game.thor.x, now.y - game.thor.y
                for boot in game.rubbish:              # and around the boots, when he sees them
                    if not boot.hit and 0 < boot.y - game.thor.y < 110 and abs(boot.x - game.thor.x) < 44 and me.knows(boot, 0.6):
                        x = -60 if boot.x > game.thor.x else 60
                heads_for(me, x, y, 14)


def dogs(me, game):
    from dogs import LEAD, LOW, SLED, TOP
    if not game.steers:
        return
    if game.dragged is not None:
        return me.mash("space")
    if game.hare and game.hare.fun and me.thinks(game.hare, 0.5):
        return me.press("space", game.hare)
    cam = game.base
    front = SLED if game.on_sled or game.climbs else LEAD
    ahead = game.speed * (0.95 if me.name == "good" else 0.7 if me.name == "normal" else 0.5)
    # the sled goes where the dogs went, so only what's still in front of the dogs matters
    wants = [f for f in game.sitting if cam + front - 15 < f.x < cam + 640]
    first = min(wants, key=lambda f: f.x) if wants else None
    goal, goal_x = (first.lane, first.x) if first else (game.lane, 0)
    bad = [(t.x, t.lane) for t in game.trees if not t.hit] + [(d.x, d.lane) for d in game.herd if not d.met] + [(c.x, c.lane) for c in game.flat if c.reach < 50 and not c.hit]
    bad = sorted(b for b in bad if cam + front - 25 < b[0] < cam + front + 60 + ahead)
    # up the hill he looks at the next snowballs, and everybody needs a moment until he has seen one
    balls = [b for b in game.snowballs if not b.met and b.x > cam + front - 40 and me.thinks(b, 0.35)] if game.climbs else []

    def cost(y):

        rolls = sum(max(0, (36 if "big" in b.kind else 30) - abs(y - b.lane)) * (14 if b.x < cam + front + 250 else 3) for b in balls)
        return abs(y - goal) * (1.5 if wants else 0.5) + abs(y - game.lane) * 0.3 + rolls + sum(max(0, 30 - abs(y - b[1])) * (14 if not wants or b[0] < goal_x + 50 else 3) for b in bad)
    gate = min((t.gate for t in game.trees if game.on_sled and hasattr(t, "gate") and t.x > cam + front - 10), default=None)
    if gate is not None:
        # down there everybody aims for the middle of the next gate, more or less
        if me.thinks(("gate", int(gate)), 0.1) and getattr(me, "gate", None) != gate:
            me.gate, two = gate, [t.lane for t in game.trees if getattr(t, "gate", None) == gate]
            me.aims = sum(two) / len(two) + random.uniform(-3, 3) * me.shaky
    elif me.thinks(int(game.time * 5), 0.05):
        me.aims = min(range(TOP, LOW + 1, 6), key=cost)
    aims = getattr(me, "aims", game.lane)
    if game.climbs:
        me.mash("space")
    if me.clicks:
        return me.aim(game.camera + 400, aims + game.rise(cam + (LEAD if game.climbs else front)))
    # he sees how far it is and knows about how long that takes
    far = aims - game.lane
    if abs(far) > 9 or game.held("up") or game.held("down"):
        key = me.key = ("down" if far > 0 else "up") if abs(far) > 9 else getattr(me, "key", "up")
        # it still slides on for a bit when he lets go, and that's what he has learned by now
        far -= game.vlane * 0.11
        me.hold(key, (key, aims), till=(far if key == "down" else -far) / 168 - 0.03)


def heads_for(me, dx, dy, near):
    if me.clicks:
        return me.aim(me.game.thor.x + dx, me.game.thor.y + dy)
    if abs(dx) > near:
        me.hold("right" if dx > 0 else "left")
    if abs(dy) > near:
        me.hold("down" if dy > 0 else "up")


WAYS = {"right": (1, 0), "left": (-1, 0), "down": (0, 1), "up": (0, -1)}


def finds(me, game):
    """He picks the passport that's easiest to get to and stays with it until he has it. Things that are hard he kicks."""
    clock = game.ringer
    if not (game.passes or clock) or game.flat > 0:
        return
    seen = [clock] if clock and me.thinks("rings", 0.8) else [p for p in game.passes if me.thinks(("sees", p.whose), 0.5 if p.alpha > 0.3 else 1.2)]
    if getattr(me, "target", None) not in seen:
        if not seen:
            return
        me.target = min(seen, key=lambda p: abs(p.c - game.c) + 1.5 * abs(p.r - game.r))
        me.route = None
        me.began = me.now
    at = game.c2, game.r2
    side = me.target.c - at[0], me.target.r - at[1]
    if clock and side in WAYS.values():
        # he's right next to it. he turns to it and kicks
        if game.faces == side:
            return me.press("space", ("clock", int(me.now * 1.5)))
        if me.clicks:
            return me.aim(32 + 36 * clock.c, 98 + 36 * clock.r)
        return me.hold(next(k for k, v in WAYS.items() if v == side), ("clock", at))
    if not getattr(me, "route", None) or me.route[0] != at or me.now > me.route[2]:
        me.route = at, way_to(game, at, (me.target.c, me.target.r)), me.now + 0.4
    ways = me.route[1]
    if not ways:
        return
    key = ways[0][0]
    dc, dr = WAYS[key]
    v = game.at_cell(at[0] + dc, at[1] + dr)
    if v not in (None, "wall") and v.hard and game.faces == (dc, dr):
        return me.press("space", (id(v), at, int(me.now * 1.2)))
    if me.clicks:
        return me.aim(32 + 36 * (at[0] + 2 * dc), 98 + 36 * (at[1] + 2 * dr))
    if me.name != "slow" and me.now > me.began + 2.5:
        # he slid past it too often, so now he goes step by step
        return me.hold(key, (key, at, int(me.now * 2.4)), till=0.1)
    # he sees where he has to turn, and presses the next arrow when he gets there
    now = (1 - min(1, game.gone_by)) * game.takes if game.going else 0
    far, n = now, 0
    while n < len(ways) and ways[n][0] == key:
        far += ways[n][1]
        n += 1
    if game.going and game.going != (dc, dr):
        return me.hold(key, (key, at), into=now)
    me.hold(key, (key, at[1] if dc else at[0]))
    if n < len(ways):
        me.hold(ways[n][0], ("next", ways[n][0], at[0] + dc * n, at[1] + dr * n), into=far)


def way_to(game, at, goal):
    """The arrows of the shortest way there, and how long each one takes. Turning around costs a bit too, so he doesn't zigzag."""
    from suitcase import CRAWL, DIG, KICK, TALL, WIDE
    face = next(k for k, v in WAYS.items() if v == game.faces)
    best, todo, came = {(at, face): 0}, [(0, at, face)], {}
    while todo:
        todo.sort()
        t, here, key = todo.pop(0)
        if abs(here[0] - goal[0]) + abs(here[1] - goal[1]) < 2:
            ways = []
            while (here, key) in came:
                last, took = came[here, key]
                ways.insert(0, (key, took))
                here, key = last
            return ways
        for way, (dc, dr) in WAYS.items():
            c, r = here[0] + dc, here[1] + dr
            if not (0 <= c < WIDE and 0 <= r < TALL):
                continue
            v = game.cells[r][c]
            took = CRAWL if v is None else KICK + 0.5 if v.hard else DIG
            n = t + took + (0.16 if way != key else 0)
            if n < best.get(((c, r), way), 99):
                best[(c, r), way], came[(c, r), way] = n, ((here, key), took)
                todo.append((n, (c, r), way))


def runs(me, game):
    """Year 2. He runs to where the next one comes down, and whoever sits there gets tossed up when there's time."""
    from jump import LEFT, PILLOW, RIGHT, RUN
    PULL = game.here.pull
    if game.stage == "together":
        return me.press("space", ("stomp", game.due), into=game.due - game.time)
    if game.stage != "jump":
        return
    x, air = game.thor.x, []
    for row in game.rows:
        if row.up and not row.safe:
            a = row.h - PILLOW
            if a <= 0 and row.vh < 0:
                continue
            t = (row.vh + max(0, row.vh * row.vh + 2 * PULL * max(a, 0)) ** 0.5) / PULL
            land = min(RIGHT, max(LEFT, row.x + row.vx * t))
            if (abs(land - x) - 24) / RUN <= t:
                air.append((t, land, len(row.who)))
    air.sort()
    down = sorted((abs(r.x - x), r.x) for r in game.rows if not r.up and not r.safe and not r.sits)
    goal = air[0][1] if air else None
    if down and me.thinks("toss", 2):
        far, there = down[0]
        if not air or air[0][0] > far / RUN + 0.3 + abs(air[0][1] - there) / RUN:
            goal = there
            if far < 46:
                return me.press("space", ("up", int(game.time * 2)))
    if goal is None:
        if game.thor.x > RIGHT - 60 and not me.clicks:
            me.hold('left')
        return
    if len(air) > 1 and me.knows("aims", 0.5):
        goal -= max(-12, min(12, (air[1][1] - goal) * 0.1))
    if me.clicks:
        return me.aim(goal, 200)
    if abs(goal - x) > 9:
        me.hold("right" if goal > x else "left", till=abs(goal - x) / RUN)


def leans(me, game):
    """Goes where the car goes up, and gets in the goat's way when nothing tips."""
    thor, n = game.thor, max(1, len(game.riders))
    if not game.clock and not game.over_there:                          # it only leaves when it's level
        if me.clicks:
            return me.aim(330, 200)
        return abs(thor.u) > 40 and me.hold("right" if thor.u < 0 else "left", "go", till=abs(thor.u) / 260)
    where = sum(r.u for r in game.riders) / n
    others = where * (game.many + 0.07 * n) / 178 + sum(b.side * 0.7 * b.sits for b in game.birds) + 2.5 * game.looking      # everybody sees where they all are
    spot = max(-160, min(160, -20 * (game.push * 0.7 + game.wind * 1.5 + others + game.tilt * 0.35 + game.turning * 0.2)))
    if game.rolls:
        spot = game.cake_u
    elif game.goat and game.cake and abs(game.tilt) < 4 and not game.wind and abs(game.goat.u - game.cake_u) < 75:
        spot = game.goat.u
    if me.clicks:
        return me.aim(320 + spot, 200)
    if abs(spot - thor.u) > 20:
        me.hold("right" if spot > thor.u else "left", "run", till=(abs(spot - thor.u) - 8) / 260)


def train(me, game):
    if game.on_water:
        return water(me, game)
    if not game.fishing:
        me.way = None
        return
    door, tip, hangs = game.door(), game.tip, game.hangs
    ours = [f for f in game.friends if not f.odd and f.state not in ("in", "hops")]
    after = [f for f in ours if f.state == "runs"]
    near = [f for f in after if abs(f.x - hangs) < 80]
    if abs(hangs - door) < 29 and near and game.up <= 0:
        first = min(near, key=lambda f: abs(f.x - hangs))
        # he waits until they're all there, but not until somebody bites
        late = [f for f in after if f not in near and abs(f.x - hangs) < 170]
        if abs(first.x - hangs) < 60 and (not late or first.close > 0.1 or me.name == "slow"):
            me.press("space", (game.stop, game.count, len(game.heads)))
        me.way = None
        return
    # on the way through the light he sees that it's about to be right, and presses when it is
    speed = game.swings_by
    if game.up <= 0 and abs(speed) > 60 and (door - hangs) * speed > 0 and abs(door - hangs) < 110:
        soon = (door - hangs) / speed
        if [f for f in after if abs(f.x + f.v * soon - door) < 66]:
            me.press("space", ("soon", game.stop, len(game.heads), door), into=soon)
    way = getattr(me, "way", None)
    if way is None or way[0] == "out" and way[1].state in ("in", "hops") or way[0] == "in" and not after:
        # where most of them are, he goes to the one furthest out and comes back with everybody
        sides = [[f for f in ours if (f.x < door) == left and (f.full < 1 or f.state == "runs")] for left in (True, False)]
        most = max(sides, key=len)
        if not most:
            way = None
        else:
            most.sort(key=lambda f: abs(f.x - door))
            way = "out", most[min(len(most) - 1, 1 if me.name == "slow" else 2 if me.name == "normal" else 3)]
    if way and way[0] == "out" and way[1].state == "runs" and abs(way[1].x - hangs) < 90:
        way = "in", way[1]
    me.way = way
    if way is None:
        goal = door
    elif way[0] == "out":
        if getattr(me, "to", None) != way[1]:
            me.to, me.there = way[1], way[1].x + (8 if way[1].x > door else -8)
        goal = me.there
    else:
        lead = min(after, key=lambda f: abs(f.x - hangs)) if after else None
        goal = door if lead and abs(lead.x - hangs) < 100 else tip
    if me.thinks((int(game.time * 6), "goal"), 0.03):
        me.goal = goal
    goal = getattr(me, "goal", tip)
    if me.clicks:
        return me.aim(goal, 220)
    # he sees how far it is, and knows about how long that takes
    far = goal - tip
    if abs(far) > 12 or game.held("left") or game.held("right"):
        key = me.key = ("right" if far > 0 else "left") if abs(far) > 12 else getattr(me, "key", "right")
        me.hold(key, (key, int(goal / 24)), till=(far if key == "right" else -far) / 205 - 0.03)


def water(me, game):
    from train import THINGS
    if game.on_ramp:
        if me.name != "slow":
            me.press("space", "ramp", into=0.05)
        return
    if not game.steers:
        return
    me_x = game.camera + game.near
    comes = [t for t in game.floating if not t.done and t.x > me_x - 10]
    first = min(comes, key=lambda t: t.x) if comes else None
    if me.clicks:
        me.aim(game.camera + 610, 240)
    else:
        me.hold("right", "closer")
    if first and first.what != "pier" and game.air <= 0 and game.under <= 0:
        wide = THINGS[first.what][0]
        mid = (first.x - me_x) / game.speed
        if mid < 1.1:
            me.press("space", first, into=mid - 0.3)
