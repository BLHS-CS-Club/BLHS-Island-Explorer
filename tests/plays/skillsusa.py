"""Somebody who plays SkillsUSA: pulls wires, finds switches, sorts lines and tells a panther when to jump."""
import math
import random


def clamp(value, low, high):
    return max(low, min(high, value))


# ---- year one, a pointer that runs along the line in front of the plane

def dist(a, x, y):
    return math.hypot(a.x - x, a.y - y)


def line_of(stroke):
    """The whole line as points, and a ring goes on a bit after it's closed."""
    out = []
    for _, _, points in stroke.parts:
        out += points[1:] if out else points
    return out


class Trace:
    """Which line he's on and how far along it he looks."""

    def __init__(self, game):
        self.ad = game.ad
        self.row = self.at = None
        self.tried = []

    def pick(self, game):
        """The next line: the closest one he hasn't tried, and after all of them the lanterns he missed."""
        p, best = game.plane, None
        for n, s in enumerate(game.strokes):
            if n not in self.tried:
                x, y = s.spots[0]
                d = dist(p, x, y)
                if best is None or d < best[0]:
                    best = d, n
        self.row, self.at = (best[1], 0) if best else (None, None)

    def ahead(self, game, far):
        way = line_of(game.strokes[self.row])
        while self.at < len(way) - 1 and dist(game.plane, *way[self.at]) < far:
            self.at += 1
        if self.at >= len(way) - 1 and dist(game.plane, *way[-1]) < 16:
            self.tried.append(self.row)
            self.row = None
        return way[self.at]


def flies(me, game):
    p = game.plane
    if game.ended:
        if game.shots is not None and me.thinks(game.shots, 0.25):
            me.press("space")
        return
    if game.guided:
        me.hold("space")
        return
    it, smoke = me._kept.get("trace"), True
    if it is None or it.ad != game.ad or it.ad is None or game.done != it.done:
        if not game.lanterns:
            return
        it = me._kept["trace"] = Trace(game)
        it.done = list(game.done)
    if it.row is None:
        it.pick(game)
    hot = [o for o in game.lanterns if o.hot and not o.done]
    if game.gull and me.thinks(game.gull, 0.4):
        got = [o for o in game.lanterns if o.taken]
        x, y = (got[0].x, got[0].y) if got else (320, 150)
    elif it.row is not None:
        x, y = it.ahead(game, 34)
        if it.row is None:
            pass
        elif not any(o.done for o in game.lanterns if o.row == it.row):
            x, y = game.strokes[it.row].spots[0]
            it.at = 0
            smoke = dist(p, x, y) < (45 if me.clicks else 75)
            if dist(p, x, y) < 14:
                it.at = 1
        elif it.at > 14 and not any(o.done and dist(o, x, y) < 100 for o in game.lanterns if o.row == it.row) and hot:
            o = min(hot, key=lambda o: dist(p, o.x, o.y))         # he lost the line, so he goes back to what burns
            x, y = o.x, o.y
    elif hot:
        o = min(hot, key=lambda o: dist(p, o.x, o.y))
        x, y = o.x, o.y
    else:
        x, y = 320, 150
    near = [r for r in game.reds if dist(r, x, y) < 80 or dist(r, p.x, p.y) < 60]
    if near and me.thinks("red", 0.6):
        r = min(near, key=lambda r: dist(r, p.x, p.y))
        x, y, smoke = r.x, r.y, False
    if smoke:
        me.hold("space")
    if me.clicks:
        me.aim(x, y)
        return
    if me._kept.get("odd", (0, 0))[0] < game.time:
        me._kept["odd"] = game.time + random.uniform(0.25, 0.6), random.gauss(0, me.shaky * 2.2)
    way = round((math.degrees(math.atan2(y - p.y, x - p.x)) + me._kept["odd"][1]) / 45) % 8
    for key, ways in (("right", (7, 0, 1)), ("down", (1, 2, 3)), ("left", (3, 4, 5)), ("up", (5, 6, 7))):
        if way in ways:
            me.down.pop({"right": "left", "left": "right", "up": "down", "down": "up"}[key], None)
            me.hold(key)


# ---- year three, he looks at the house and sorts the lines

def welds(me, game):
    """Year 3: goes to the nearest dot, holds the flame on it until it's white, and lets go when she lifts her paw."""
    if not game.hands or game.dizzy > 0:
        return
    dots = game.seen_dots()
    if not dots:
        return
    d = getattr(me, "dot", None)
    here = min(dots, key=lambda q: math.hypot(q.x - game.fx, q.y - game.fy))
    near = math.hypot(here.x - game.fx, here.y - game.fy)
    if d not in dots or not me.clicks and d is not here and near < 10 or game.tip and game.tip is not d and near < 30:
        d = me.dot = game.tip or here
        me.rest = me.now + {"slow": 0.5, "normal": 0.22, "good": 0.06}[me.name] * random.uniform(0.5, 1.5)
        me.brave = {"slow": 0.55, "normal": 0.72, "good": 0.82}[me.name] * random.uniform(0.85, 1.15)
    dx, dy = d.x - game.fx, d.y - game.fy
    if me.clicks:
        me.aim(d.x, d.y)
    else:
        if math.hypot(dx, dy) > 12:
            if abs(dx) > abs(dy) * 0.4:
                me.hold("right" if dx > 0 else "left")
            if abs(dy) > abs(dx) * 0.4:
                me.hold("down" if dy > 0 else "up")
    if me.now < me.rest or game.tip is not d:
        return
    # somebody careful lets go before the paw comes, somebody greedy finishes the dot
    left = 0.8 - d.hot
    if game.awake:
        if game.want > me.brave and left > 0.25:
            me.rest = me.now + 0.5
            return
        if not d.hot and game.want > 0.34:
            return
    me.hold("mouse" if me.clicks else "space", (d, d.holes, me.rest), till=left)


# ---- year two, the cartoon: the mouse goes for the cheese, and everybody else to where the pencil line says

def film_goal(me, game, it):
    """Where he wants to be. Whoever is good waits for the other one, and whoever is slow runs behind him."""
    if game.n == 0:
        left = [a for a in game.cheese if a.alpha > 0.5] or game.cheese
        best = min(left, key=lambda a: abs(a.x - it.x) + 1.6 * abs(a.y - it.y) + (60 if (a.x < it.x) != it.left else 0))
        return best.x, best.y
    if game.n == 4:
        return game.home() if game.load else game.wheel_at()
    was, lag = game.films[-1], me.sees
    far = clamp(1.7 - 3.2 * lag, 0.1, 1.45)
    for k in range(0, 16):
        a = far * k / 15
        x, y, how = was.at(game.t + a)
        if abs(x - it.x) / it.fast + abs(y - it.y) / 82 * 0.42 <= a + 0.05:
            return x, y
    return was.at(game.t + far * 0.6)[:2]


def cartoon(me, game):
    it = game.you
    if game.mode not in ("run", "wait") or it.still > 0:
        return
    now = me.now
    if now >= getattr(me, "again", 0):
        me.again = now + me.sees * random.uniform(0.7, 1.4)
        me.heads = film_goal(me, game, it)
    x, y = me.heads
    if it.kind == "gran":
        fx, fy, how = game.films[-1].at(game.t + 0.08)
        if abs(fx - it.x) < 70 and abs(fy - it.y) < 40:
            if me.clicks:
                me.click(game.toons[-1].who, game.catches)
                return
            else:
                me.mash("space")
    if me.clicks:
        me.aim(x, y - 8)
        return
    way, up, down = game.head_for(it, x, y)
    if way:
        me.hold("right" if way > 0 else "left")
    # the key with its word hangs over him for as long as he needs it, so it's one and the same thing to him
    if up:
        me.press("up", it.floor)
    if down:
        me.press("down", it.floor)


def fixes_red(me, game):
    """Year 4: the first red ghost he sees gets the right key, up for a stone and down for a beam. At a hole and for the if it's Space,
    and with the mouse it's a click high up or low down."""
    def does(key, what):
        if me.clicks:
            # the view moves on while his hand is on its way, so the spot moves with it
            if not hasattr(me, "spots"):
                me.spots = {"up": [0, 142], "down": [0, 200], "space": [0, 142]}
            me.spots[key][0] = game.camera + 330
            me.hand = me.spots[key][0], me.hand[1]
            me.click(me.spots[key], what)
        else:
            me.press(key, what)

    hole = game.hole_ahead()
    if hole:
        does("space", ("hole", hole.n))
    elif game.in_trouble():
        does("space", "if")
    elif game.smart:
        me.hold("mouse" if me.clicks else "space", "run")
    else:
        for p in game.ahead():
            if game.wrong(p):
                does("down" if p.kind == "D" else "up", (p.n, game.lines[p.n % 4]))
                return


def plays(me, game):
    {1: flies, 2: cartoon, 3: welds, 4: fixes_red}[game.level](me, game)
