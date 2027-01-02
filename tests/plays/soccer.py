"""How somebody plays soccer: shoot, dribble, pass, and stand in the goal. tools/people.py says what me can do."""
import random


def plays(me, game):
    {1: tryouts, 2: halftime, 3: pink_out, 4: final}[game.level](me, game)


# ---- the first year: aim, kick, and bend it away from the goalkeeper

def aim_at(me, game, x, y):
    """Moves the ring there with the arrow keys. True once it's close."""
    a, there = game.ring, True
    for (less, more), far, speed in ((("left", "right"), x - a.x, 300), (("up", "down"), y - a.y, 220)):
        held = next((k for k in (less, more) if me.down.get(k, 0) > me.now and ("hold", k, "aim") in me._wants), None)
        if held or abs(far) > 20:
            there = False
            key = held or (more if far > 0 else less)
            left = far if key == more else -far
            me.hold(key, "aim", till=left / speed if left > 0 else -9)
    return there


def in_slow_motion(me, rate):
    """His eyes and hands are as fast as ever then, so for the game he's faster."""
    me.own = getattr(me, "own", (me.sees, me.off))
    me.sees, me.off = me.own[0] * rate, me.own[1] * rate


def tryouts(me, game):
    in_slow_motion(me, game.rate)
    # the arrow next to the ball says where to bend it
    told = {"left": -1, "right": 1}.get(game.told[0]) if game.state == "flies" else None
    if told and getattr(me, "told", None) != (game.kicks, told):
        me.told, me.way = (game.kicks, told), told
    n = game.kicks if game.state == "ready" else game.kicks - 1
    if game.state == "ready":
        if getattr(me, "kick", None) != n:
            me.kick = n
            knows = random.random() < {"slow": 0.6, "normal": 0.85, "good": 0.95}[me.name]
            open_side = -game.side if game.side else (1 if game.leans < 320 else -1)
            if game.windy:
                me.way, me.spot = 0, (320 + random.uniform(-70, 70), 66 + random.uniform(-6, 6))
            elif game.side and random.random() < 0.5:
                # high over the wall
                me.way, me.spot = 0, (320 + 74 * game.side + random.uniform(-25, 25), 184 - random.uniform(78, 100))
            else:
                # a bit to one side, and as soon as he jumps there, it goes to the other one
                x = 320 + open_side * random.uniform(20, 60)
                me.way, me.spot = open_side if knows else 0, (x, 184 - random.uniform(24, 96))
                if game.leans != 320 and not game.side:
                    me.way = me.way and (1 if x > game.leans else -1)
        if not me.thinks(("ready", n), 0.25):
            return
        if me.clicks:
            me.click(me.spot, ("kick", n))
        elif aim_at(me, game, *me.spot):
            me.press("space", ("kick", n))
    elif game.state == "flies" and game.windy:
        # the ring has to stay on the bar
        off = game.ring.y - 66
        if me.clicks:
            me.aim(me.spot[0], 66)
        elif abs(off) > 9:
            me.hold("up" if off > 0 else "down", ("lift", n, int(game.time * 3)), till=abs(off) / 110)
    elif game.state == "flies" and game.three:
        # past one after the other: he sees where the last one jumps, and bends it the other way
        gone = [k for k in game.three if k.there]
        if gone:
            k, n = gone[-1], len(gone)
            if getattr(me, "past", None) != n:
                me.past, me.way = n, -k.jumps or random.choice((-1, 1))
            if me.clicks:
                me.aim(k.there[0] + 90 * me.way, 120)
            else:
                me.hold("left" if me.way < 0 else "right", ("slalom", n))
    elif game.state == "flies" and game.jumped and me.way:
        # away from where he is now
        far = me.spot[0] - 320
        if me.clicks:
            me.aim(me.spot[0] + 100 * me.way, me.spot[1])
        else:
            me.hold("left" if me.way < 0 else "right", ("bend", n))


# ---- halftime: around the kids and past the little goalkeeper

def run_to(me, game, who, x, y, speed, near=16):
    """Runs there with the arrow keys or after the mouse. True once he's there."""
    if me.clicks:
        me.aim(x, y)
        return abs(x - who.x) < near and abs(y - who.y) < near
    there = True
    for (less, more), far in ((("left", "right"), x - who.x), (("up", "down"), y - who.y)):
        held = next((k for k in (less, more) if me.down.get(k, 0) > me.now and ("hold", k, "run") in me._wants), None)
        if held or abs(far) > near:
            there = False
            key = held or (more if far > 0 else less)
            left = far if key == more else -far
            me.hold(key, "run", till=left / speed if left > 0 else -9)
    return there


def halftime(me, game):
    d = game.dino
    if game.flying:
        # through one lantern after the other, and at the end into the goal
        y = d.y - d.z - 38
        dark = [one for one in game.hung if not one.lights]
        if game.flying < 3.2 or not dark:
            goal = game.goal_of[game.side]
            x, y = (goal.x, 200) if game.flying < 3.2 else (320, 160)
        else:
            it = min(dark, key=lambda one: abs(one.x - d.x) + abs(one.y + 24 - y))
            x, y = it.x, it.y + 60
        if me.name == "slow":
            x += 60 * random.choice((-1, 0, 1))
        if me.clicks:
            me.aim(x, y)
        else:
            y0 = d.y - d.z
            if abs(x - d.x) > abs(y - y0):
                me.hold("right" if x > d.x else "left", "fly")
            else:
                me.hold("down" if y > y0 else "up", "fly")
        return
    if game.ends:
        return
    mine = game.owns(d)
    if not mine:
        b = min(game.balls, key=lambda b: abs(b.x - d.x) + abs(b.y - d.y)) if game.balls else None
        if b:
            run_to(me, game, d, b.x, b.y, 184, 8)
        return
    x, far, close = game.there()
    n = len(game.tail)
    free = [k for k in game.kids if k.does == "roams"]
    want = {"slow": 2, "normal": 4, "good": 6}[me.name]
    if game.keeps:
        want = 0 if n else 1
    go = not game.made or n >= want or not free or game.clock is not None and game.clock < 4
    if go and close and far < {"slow": 120, "normal": 140, "good": 146}[me.name]:
        me.press("space", ("kick", game.made, len(game.balls))) if not me.clicks else me.click((x, 232), ("kick", game.made, len(game.balls)))
        return
    # eight ways to go, and the one with the most room and the nearest kid is the best
    if game.time > getattr(me, "think", 0) or getattr(me, "goes", None) is None:
        me.think = game.time + {"slow": 0.45, "normal": 0.28, "good": 0.2}[me.name] * random.uniform(0.7, 1.3)
        near = min(free, key=lambda k: abs(k.x - d.x) + abs(k.y - d.y)) if free else None
        chase = [k for k in game.teal if k.does == "hunts"]
        best = None
        for dx, dy in ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)):
            nx, ny = min(max(d.x + dx * 58, 58), 582), min(max(d.y + dy * 44, 186), 282)
            fx = nx + 30 * (dx or game.way)
            danger = min([((k.x + (mine.x - k.x) * 0.4 - fx) ** 2 + ((k.y + (mine.y - k.y) * 0.4 - ny) * 1.4) ** 2) ** 0.5 for k in chase] or [200])
            s = min(danger, 70) + random.gauss(0, {"slow": 26, "normal": 15, "good": 8}[me.name])
            if go:
                s -= abs(x - nx) * 0.35 + abs(ny - 232) * 0.2
            else:
                s -= (abs(near.x - nx) + abs(near.y - ny)) * 0.4
            if best is None or s > best[0]:
                best = s, nx, ny
        me.goes = best[1:]
    run_to(me, game, d, me.goes[0], me.goes[1], 120, 6)


# ---- pink out: he looks who's coming, waits as long as he dares, and passes or lifts it

def goes_along(me, game):
    """The view moves, and the hand on the mouse goes along with it."""
    was = getattr(me, "cam", game.camera)
    me.hand, me.cam = (me.hand[0] + game.camera - was, me.hand[1]), game.camera


def pink_out(me, game):
    goes_along(me, game)
    b, i = game.ball, game.lane
    if game.state == "cross" and game.meets:
        n = "head", int(game.meets)
        return me.click(game.there, n, into=game.meets - game.time) if me.clicks else me.press("space", n, into=game.meets - game.time)
    if game.state == "box":
        n = game.since, game.shots
        if not me.thinks(("box", n), 0.2):
            return
        if getattr(me, "shot", None) != n:
            me.shot, me.at, me.goes = n, i, 1 if i != 1 else random.choice([0, 2])
        if i == me.at:
            return send(me, game, me.goes, ("aside", n))
        return me.click((game.goal_at - 90, 200), ("in", n)) if me.clicks else me.press("space", ("in", n))
    if game.state == "theirs" and game.runner:
        # now he's the goalkeeper, and he goes where the ball goes. while she still runs that's where she runs
        r = game.spot_there
        to = min(range(3), key=lambda l: abs(204 + 41 * l - (r.y if r.alpha else b.y)))
        n = game.visits, to, bool(r.alpha)
        if to != game.post and me.thinks(("stop", n), {"slow": 0.3, "normal": 0.12, "good": 0.05}[me.name]):
            if me.clicks:
                return me.click((110, 204 + 41 * to), ("stand", n, to))
            me.press("down" if to > game.post else "up", ("stand", n, game.post))
        return
    if game.state != "runs":
        return

    def comes(lane):
        """Who gets the ball first in this lane, and when."""
        soon, who = 9, None
        for r in game.them:
            t = game.when(r)
            if not r.beaten and r.kind not in ("between", "slips") and t > -0.05 and (r.lane == lane or r.kind == "follows" and not r.down) and t < soon:
                soon, who = t, r
        for w in game.wets:
            t = (w.x - b.x - 44) / max(60, game.pace) - 0.05
            if not w.used and w.lane == lane and -0.1 < t < soon:
                soon, who = t, w
        return soon, who

    now, who = comes(i)
    if now > game.early + 0.8 * max(0, game.help):
        return
    key = who.x0, i
    if not me.thinks(("see", key), 0.12):
        return
    if getattr(me, "mind", None) != key:
        me.mind = key
        flies = [u.lane for u in game.flown if abs(u.x - b.x) < 280]
        free = sorted((l for l in range(3) if l != i), key=lambda l: (l not in flies, -min(2.0, comes(l)[0]), abs(l - i)))
        me.to = free[0] if comes(free[0])[0] > now + 0.12 or free[0] in flies or getattr(who, "kind", "") == "follows" else "up"
        if random.random() < {"slow": 0.1, "normal": 0.04, "good": 0.01}[me.name]:
            me.to = random.choice([0, 1, 2])
        me.dare = {"slow": 0.66, "normal": 0.5, "good": 0.36}[me.name] + random.uniform(-0.08, 0.08)
    if me.to == "up":
        me.click(game.ours[i], ("over", key), into=now - 0.32) if me.clicks else me.press("space", ("over", key), into=now - 0.32)
    elif me.to != i:
        soon = [abs(u.x - b.x) / 340 for u in game.flown if u.lane == me.to]
        send(me, game, me.to, ("pass", key), into=soon[0] - 0.1 if soon else now - me.dare)


def send(me, game, to, what, into=None):
    if me.clicks:
        me.click(game.ours[to], what, into=into)
    else:
        me.press("up" if to < game.lane else "down", what, into=into)


# ---- the final: run to where it comes in, dive when it's too far, and then run over the whole field

def final(me, game):
    if game.view == "side":
        return the_run(me, game)
    t, b, n = game.thor, game.ball, game.balls
    if game.view == "front":
        if game.state != "penalty" or game.jumped:
            return
        if getattr(me, "guess", None) != game.kick_at:
            me.guess, me.fooled = game.kick_at, random.random() < {"slow": 0.3, "normal": 0.14, "good": 0.05}[me.name]
        # he waits until the body leans
        if game.leans and me.thinks(("leans", game.kick_at), 0):
            way = -game.side if me.fooled else game.side
            if me.clicks:
                me.click((320 + 100 * way, 170), ("dives", game.kick_at))
            else:
                me.hold("left" if way < 0 else "right", "leans")
                game.arrows[0] == way and me.press("space", ("dives", game.kick_at))
        return
    if getattr(me, "no", None) != n:
        # sometimes he looks at the wrong side for a moment, and he's never exactly right
        me.no, me.lost = n, random.random() < {"slow": 0.2, "normal": 0.1, "good": 0.04}[me.name]
        me.beside = random.uniform(-1, 1) * {"slow": 24, "normal": 15, "good": 9}[me.name]
    if game.state == "runner":
        if not me.thinks(("alone", n, game.stops, game.misses), 0.1):
            return
        run_to(me, game, t, b.x, max(226, b.y + 6), 240, 8)
        if abs(t.x - b.x) < 56 and abs(t.y - b.y) < 32 or b.y > 252:
            way = "left" if b.x < t.x else "right"
            me.click(b, ("grab", game.stops, game.misses)) if me.clicks else me.press("space", ("grab", game.stops, game.misses))
        return
    if game.state in ("flies", "high") and me.thinks(("see", n, game.state), 0.12):
        if me.lost and game.lands - game.time > 0.6:
            return
        x = game.comes_to + me.beside
        y = game.spot[1] if game.state == "high" else t.y
        far, left = x - t.x, game.lands - game.time
        dives = game.state == "flies" and abs(far) > 26 and abs(far) - 24 > 285 * max(0, left - 0.1)
        if dives and not me.clicks:
            # he keeps on running that way, and jumps at the last moment
            me.hold("left" if far < 0 else "right", "run")
        else:
            run_to(me, game, t, x, y, 285, 9)
        if dives and left < 0.34 + 0.4 * me.sees:
            if me.clicks:
                me.click((x + (40 if far > 0 else -40), 240), ("dive", n))
            elif game.arrows[0]:
                me.press("space", ("dive", n))


def the_run(me, game):
    """Around everybody who comes, and over the one who slides."""
    goes_along(me, game)
    i = game.lane
    if game.state in ("ready", "asks"):
        n = game.state
        return me.click(game.thor, n) if me.clicks else me.press("space", n)
    if game.state == "bends":
        b, m = game.ball, game.last
        if not me.thinks("bend", 0.1):
            return
        way = -1 if m.y > 236 else 1
        if me.clicks:
            return me.aim(b.x + 60, b.y + 60 * way)
        return me.hold("up" if way < 0 else "down", "bend")
    if game.state != "runs":
        return

    def comes(lane):
        soon, who = 9, None
        for r in game.them:
            when = game.when(r)
            if not r.beaten and r.kind not in ("between", "slips") and -0.05 < when < soon and (r.lane == lane or r.kind == "follows" and not r.down):
                soon, who = when, r
        return soon, who

    now, who = comes(i)
    if now > game.early + 0.7 * max(0, game.help):
        return
    key = who.x0, i
    if not me.thinks(("see", key), 0.1):
        return
    if getattr(me, "mind", None) != key:
        me.mind = key
        free = sorted((l for l in range(3) if abs(l - i) == 1), key=lambda l: -min(2.0, comes(l)[0]))
        me.to = free[0] if comes(free[0])[0] > now + 0.25 and getattr(who, "kind", "") != "follows" else "hop"
        if random.random() < {"slow": 0.12, "normal": 0.05, "good": 0.01}[me.name]:
            me.to = random.choice([0, 1, 2, "hop"])
        me.at = me.hand[0], (170, 210, 270)[i if me.to == "hop" else me.to]
    if me.to == "hop":
        me.click(me.at, ("hops", key), into=now - 0.32) if me.clicks else me.press("space", ("hops", key), into=now - 0.32)
    elif me.to != i:
        me.click(me.at, ("around", key)) if me.clicks else me.press("up" if me.to < i else "down", ("around", key))


def clamp(value, low, high):
    return max(low, min(high, value))
