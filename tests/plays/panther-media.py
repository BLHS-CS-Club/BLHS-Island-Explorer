"""How somebody plays the four shows of Panther Media. tools/people.py says what me can do."""
import random
LANES = (240, 262, 284)


class Screen(tuple):
    """The middle of a small screen. It's 126 wide, so he doesn't have to aim."""
    clicks = (52, 0, 0)


def plays(me, game):
    (take, words, storm, screens)[game.level - 1](me, game)


def push(me, what, *ways):
    """Holds the arrow keys until he thinks it's far enough. Every way is how far, the two keys for it, how fast it goes and when he starts.
    Without a speed it's the microphone, which starts slowly."""
    for far, one, two, speed, near in ways:
        held = next((key for key in (one, two) if me.down.get(key, 0) > me.now and ("hold", key, what) in me._wants), None)
        if held or abs(far) > near:
            key = held or (two if far > 0 else one)
            far = far if key == two else -far
            me.hold(key, what, till=far / speed if speed else far / 245 if far < 61 else 0.25 + (far - 61) / 360)


def nudge(me, what, far, one, two, speed, near):
    """Holds an arrow until he thinks it's far enough."""
    held = next((k for k in (one, two) if me.down.get(k, 0) > me.now and ("hold", k, what) in me._wants), None)
    if held or abs(far) > near:
        key = held or (two if far > 0 else one)
        me.hold(key, what, till=(far if key == two else -far) / speed)


def take(me, game):
    if game.phase == "film":
        return
    if game.phase == "fly":
        x, y = game.target()
        if me.clicks:
            me.aim(x, y)
        else:
            nudge(me, "x", x - game.far - game.cx, "left", "right", 230, 20)
            nudge(me, "y", y - game.cy, "up", "down", 230, 24)
        return
    far, tx, v = game.far, game.tx, max(80, game.v)
    x = far + tx
    # what's coming, and in how many seconds
    coming = []
    for o in game.lies:
        if o.kicked:
            continue
        speed = o.speed - (0 if o.rolls else v)
        d = o.x - x
        if d * speed < 0:
            coming.append((abs(d) / abs(speed), o.y, o.big, o))
    if game.loose and game.going:
        for px in (game.loose[0], game.loose[0] - 78):
            speed = 260 if game.going > 0 else -0.8 * v
            d = px - tx
            if d * speed < 0:
                coming.append((abs(d) / abs(speed), game.loose[1], True, "loose"))
    holes = [((a - x) / v, a, b) for a, b in game.holes if b > x]
    lane = game.lane
    if holes and holes[0][0] < 0.5:
        me.press("space", ("hole", holes[0][1]), into=holes[0][0] - 0.3)
        coming = []
    soon = sorted([c for c in coming if c[0] < 1.3 and me.thinks(id(c[3]), 0.12)], key=lambda c: c[0])
    lanes = (246, 266, 286)

    def free(n):
        return not any(abs(y - lanes[n]) < 14 for t, y, big, o in soon if t < 0.95)
    if soon and not free(lane):
        best = [n for n in (lane - 1, lane + 1) if 0 <= n <= 2 and free(n)]
        first = [c for c in soon if abs(c[1] - lanes[lane]) < 14][0]
        if best and first[0] > 0.3:
            if not me.clicks:
                me.press("down" if best[0] > lane else "up", ("lane", id(first[3])))
        elif not first[2]:
            me.press("space", ("jump", id(first[3])), into=first[0] - 0.55)
    if me.clicks:
        goal = far + game.hx + 173 + 0.1 * v            # the street moves away under the mouse
        n = lane
        if soon and not free(lane):
            best = [n_ for n_ in (lane - 1, lane + 1) if 0 <= n_ <= 2 and free(n_)]
            n = best[0] if best else lane
        me.aim(goal, lanes[n])
    else:
        nudge(me, "x", game.hx + 173 - tx, "left", "right", 155, 14)


def words(me, game):
    """He goes to the teal circle, or to where the next word comes out of the picture, and stays out of it himself."""
    best = None
    shown = game.spot.alpha > 0.4
    if shown and me.thinks((id(game.next), int(game.goal_x / 30), int(game.goal_y / 30)), 0.1):
        best = (0, game.spot.x, game.spot.y)
    for w in () if shown else game.air:
        if w.t < -0.25 or not me.thinks((w.n, w.text, id(w)), 0.1):
            continue
        for k in range(24):
            t = max(0, w.t) + 0.05 + k * 0.1
            if t > w.life:
                break
            x, y = w.way(t)
            y -= 8
            if game.sees(x, y):
                continue
            far = ((x - game.x) ** 2 + (y - game.y) ** 2) ** 0.5 / 330
            if far <= t - max(0, w.t) + 0.12 or k == 23:
                if best is None or t < best[0]:
                    best = (t, x, y)
                break
    if not best:
        return
    x, y = best[1:]
    for r in game.rings:                                    # away from what's loud
        dx, dy = x - r.x, y - r.mid
        d = max(1, (dx * dx + dy * dy) ** 0.5)
        if r.full > 0.35 and d < r.r + 10 and me.thinks(id(r), 0.2):
            x, y = r.x + dx / d * (r.r + 16), r.mid + dy / d * (r.r + 16)
    for f in game.frames:                                   # around the picture and not through it
        a, b = f.w / 2 + 22, f.h / 2 + 16
        if abs(game.x - f.x) < a and abs(game.y - f.y) < b:
            if a - abs(game.x - f.x) < b - abs(game.y - f.y):
                x, y = f.x + (a + 14) * (1 if game.x > f.x else -1), game.ty
            else:
                x, y = game.tx, f.y + (b + 14) * (1 if game.y > f.y else -1)
        elif (game.x - f.x) * (x - f.x) < 0 and abs(game.y - f.y) < b + 4 and abs(game.x - f.x) > a - 6:
            x, y = game.tx, f.y - b - 16 if f.y - b - 16 > 62 else f.y + b + 16
        elif (game.x - f.x) * (x - f.x) < 0 and abs(y - f.y) < b and abs(game.y - f.y) >= b:
            y = game.ty
    if me.clicks:
        me.aim(x, y)
        return
    nudge(me, "x", x - game.tx, "left", "right", 250, 12)
    nudge(me, "y", y - game.ty, "up", "down", 250, 12)


class Spot(tuple):
    """a place on the wall he can click on"""
    clicks = (30, 40, 10)


def remembers(me):
    """what this one still knows from before. the small python in the browser doesn't let anybody write into __dict__"""
    if not hasattr(me, "notes"):
        me.notes = {}
    return me.notes


def screens(me, game):
    """he copies every leap in the order he saw it, a moment after the dog looked that way and not before the beat"""
    d = remembers(me)
    if game.cols == 1:
        if game.go and not game.cut and me.thinks(("one", game.hops), 0.3):
            if me.clicks:
                me.click(Spot((320 + {"left": -250, "right": 250}.get(game.go, 0), 144 + {"up": -90, "down": 90}.get(game.go, 0))), ("one", game.hops))
            else:
                me.press(game.go, ("one", game.hops))
        return
    if not game.jumps or not game.dog:
        d["q"] = []
        return
    q, now, beat = d.setdefault("q", []), game.time, 60 / game.pace
    b = game.beat - game.first - game.late
    if game.k < len(game.jumps):
        at, go, two = game.jumps[game.k]
        half = game.k and at - game.jumps[game.k - 1][0] < 0.8
        if (half or at - b < 0.55 + 0.3 * two) and d.get("k") != (game.cols, game.last, game.k):
            d["k"] = (game.cols, game.last, game.k)
            known = half or (game.last and d.get("way") == go)
            due = now + (0 if known else me.sees + 0.05 * me.slow + abs(random.gauss(0, me.off / 2)))
            q.append((max(due, now + (at - b) * beat + random.gauss(0.02, me.off / 2)), go))
            d["way"] = go
    if game.on == game.cell:
        d["lost"] = now
    if q and now >= q[0][0] and now >= d.get("free", 0):
        t, go = q.pop(0)
        if random.random() < 1 / me.wrong:
            go = random.choice(["left", "right", "up", "down"])
        d["free"] = now + 1 / me.fast
        d["lost"] = max(d.get("lost", 0), now - me.sees / 2)
        step(me, game, (game.on[0] + WAY[go][0], game.on[1] + WAY[go][1]), go)
    elif not q and now > d.get("lost", 0) + me.sees and now >= d.get("free", 0):
        dx, dy = game.cell[0] - game.on[0], game.cell[1] - game.on[1]
        d["free"] = now + 1 / me.fast + (0.2 if me.clicks else 0)
        go = ("right" if dx > 0 else "left") if abs(dx) >= abs(dy) else ("down" if dy > 0 else "up")
        step(me, game, game.cell if me.clicks else (game.on[0] + WAY[go][0], game.on[1] + WAY[go][1]), go)


WAY = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}


def step(me, game, cell, key):
    """one screen over, with the key or with a click on that screen"""
    me._busy = True
    if me.clicks and cell in game.tv:
        x, y = game.middle(cell)
        me.hand = (x, y - 16)
        me.events.append(["click", x, y - 16, []])
    else:
        me._tap(key)


def storm(me, game):
    """he sees the picture a moment late and pushes toward it, a bit before he's there he lets go"""
    if not me.thinks("start", 0.4) or not game.up:
        return
    d = remembers(me)
    if not game.text:
        x, y = 240, 118
    else:
        d.setdefault("saw", []).append((game.time, game.fx, game.fy))
        while len(d["saw"]) > 2 and game.time - d["saw"][0][0] > me.sees * 0.8:
            d["saw"].pop(0)
        x, y = d["saw"][0][1:]
    for f in game.fly:
        if -30 < f.x - game.px < 170 + f.half[0] and abs(f.row - y) < f.half[1] + 14 and me.thinks(id(f), 0.15):
            y = f.row + (-1 if f.row >= y and y > 80 else 1) * (f.half[1] + 16)
    if me.clicks:
        me.aim(x, y)
        me._busy = me._busy or abs(x - game.px) > 25 or abs(y - game.py) > 20
        return
    fly(me, "x", x - game.px - game.vx * 0.25, "left", "right", 22)
    fly(me, "y", y - game.py - game.vy * 0.25, "up", "down", 16)


def fly(me, what, far, less, more, near):
    """holds the key as long as he's further away than that"""
    d = remembers(me)
    wants = less if far < -near else more if far > near else None
    if wants != d.get(what + "_is") and me.now >= d.get(what + "_at", 0):
        d[what + "_is"], d[what + "_at"] = wants, me.now + me.sees * 0.35 + abs(random.gauss(0, me.off / 2))
    wants = d.get(what + "_is")
    if wants and me.now >= d.get(what + "_at", 0):
        me.down[wants] = me.now + 0.06
        me._busy = True
