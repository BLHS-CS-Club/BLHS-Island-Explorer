"""How somebody plays Biology. tools/people.py says what me can do."""
import random


def plays(me, game):
    {"Drop": drop, "Escape": escape, "Run": run, "Flight": flight}[type(game).__name__](me, game)


def steers(me, him, x, y, speed, near=10):
    """With the mouse he points at it, and with the keys he holds the way there."""
    if me.clicks:
        return me.aim(x, y)
    for ways, far in ((("left", "right"), x - him.x), (("up", "down"), y - him.y)):
        if abs(far) > near:
            me.hold(ways[far > 0], "steer", till=abs(far) / speed)


def drop(me, game):
    """He swims to where the most food is, keeps away from the mouths, and splits when some of them are full."""
    if not game.awake:
        return
    him = game.aimer
    full = [c for c in game.cells if c.food >= 4]
    ring, bear = game.ring, game.bear
    many = {"slow": 4, "normal": 2, "good": 1}[me.name]
    if full and (len(full) >= min(many, len(game.cells) / 3 + 1) or game.time - min(c.full for c in full) > 2.6):
        me.press("space", len(game.cells))
    if me.thinks(("looks", int(game.time * {"slow": 0.7, "normal": 1.4, "good": 3}[me.name])), 0) or not hasattr(me, "to"):
        there = [(c.x, c.y, 6) for c in game.clumps] + [(b.x, b.y, 1) for b in game.balls]
        best, me.to = -9999, (him.x, him.y)
        for x, y, n in there:
            if ring and (x - ring.x) ** 2 + (y - ring.y) ** 2 > (game.wide * 0.5) ** 2:
                continue
            near = sum([m for a, b, m in there if abs(a - x) + abs(b - y) < 60]) * 22 - ((x - him.x) ** 2 + (y - him.y) ** 2) ** 0.5
            for m in game.mouths:
                if me.knows("the mouth is bad", 0.95) and abs(m.at_x - x) + abs(m.at_y - y) < m.reach * 1.1 + 30:
                    near -= 400
            if near > best:
                best, me.to = near, (x, y)
        if ring:
            k = min(1, max(0, 1.5 - game.wide / 260)) * {"slow": 0.5, "normal": 0.8, "good": 0.95}[me.name]
            me.to = me.to[0] + (ring.x - me.to[0]) * k, me.to[1] + (ring.y - me.to[1]) * k
        elif bear and bear.x < 500 and me.knows("the bear digs up food", 0.85):
            me.to = bear.x + 165, bear.y - 44
    steers(me, him, me.to[0], me.to[1], 235)


def escape(me, game):
    """He hides when a light comes, and otherwise he's on his way to the next thing to eat."""
    him, place = game.him, game.place
    key = "mouse" if me.clicks else "space"
    sharp = {"slow": 0, "normal": 1, "good": 2}[me.name]
    # the key over his head, when it's bright
    shown = game.tip.text if game.tip.alpha > 0.9 else ""
    if place == "leap":
        if game.flock:
            # the ones he can still get to, and of those the nearest
            can = [f for f in game.flock if f.y < 250 and abs(f.y - him.y) < 110] or game.flock
            it = min(can, key=lambda f: abs(f.x - him.x) + abs(f.y - him.y))
            if me.clicks:
                me.aim(it.x, him.y)
            elif abs(it.x - him.x) > 26:
                me.hold(("left", "right")[it.x > him.x], "sails", till=abs(it.x - him.x) / 330)
        elif him.layer == "front" and ("Hold" in shown or me.knows("the big leap", (0.7, 0.95, 1)[sharp])):
            me.hold(key, "the big leap", till=(0.8, 1.5, 1.7)[sharp])
        return
    if not game.free or him.alpha < 1:
        return
    far = lambda it: ((it.x - him.x) ** 2 + (it.y - him.y) ** 2) ** 0.5

    def looks_at(x, y):
        """where he'll leap to when he lets go"""
        if me.clicks:
            me.aim(x, y)
        else:
            for ways, off in ((("left", "right"), x - him.x), (("up", "down"), y - him.y)):
                if abs(off) > 0.4 * max(abs(x - him.x), abs(y - him.y)):
                    me.hold(ways[off > 0], "looks")

    def leaps(x, y, stay=False):
        """hides, looks there, and lets go when the row of dots is long enough"""
        looks_at(x, y)
        need = min(1, max(0.1, (((x - him.x) ** 2 + (y - him.y) ** 2) ** 0.5 - 74) / 104))
        me.hold(key, ("leap", game.tries), till=None if stay else (need - game.load) * 0.85)

    if place in ("hall", "drain"):
        danger = any([(l.glow.x - him.x) ** 2 + (l.glow.y - him.y) ** 2 < (l.reach + (16, 30, 40)[sharp]) ** 2 for l in game.lights])
        danger = danger or game.moon > (0.9, 0.5, 0.3)[sharp] and game.moonlit(him.x, him.y)
        food = [s for s in game.snacks if not s.gone]
        it = min(food, key=far) if food else None
        if place == "drain":
            if abs(him.x - 512) < 40 and him.y > 200:
                return me.hold(key, "drain")
            return steers(me, him, 512, 228, 135)
        if danger and (game.flat or "Hide" in shown or me.knows("hide in the light", 0.95)):
            return leaps(it.x if it else him.x + 80, it.y if it else him.y, stay=True)
        if not it:
            return
        row = [s for s in food if getattr(s, "row", None) and s.row is getattr(it, "row", None)]
        if game.flat or len(row) >= 4 and far(it) < 40 and me.knows("a whole row", (0.2, 0.7, 0.98)[sharp]):
            end = max(row, key=far) if row else it
            return leaps(end.x, end.y)
        steers(me, him, it.x, it.y, 135)
    elif place == "pipe":
        if game.floats:
            it = max([f for f in game.floats if f.k < 1.12] or game.floats, key=lambda f: f.k)
            import math
            x, y = 323 + math.cos(it.to) * 118, 154 + math.sin(it.to) * 92
            if me.clicks:
                me.aim(x, y)
            else:
                off = (math.atan2(y - 154, x - 323) - math.atan2(him.y - 154, him.x - 323) + math.pi) % (2 * math.pi) - math.pi
                if abs(off) > 0.12:
                    bottom = him.y > 154
                    me.hold("left" if (off > 0) == bottom else "right", "slides", till=abs(off) / 3.6)
    elif place == "sea":
        near = [f for f in game.fish if far(f) < 92]
        if game.flat:
            # they come to him, and when enough of them are there he leaps right through the middle
            full = game.around >= (3, 5, 7)[sharp] or game.breath > (1.4, 2.2, 2.7)[sharp]
            x = sum([f.x for f in near]) / len(near) if near else 320
            y = sum([f.y for f in near]) / len(near) if near else 170
            return leaps(x, y, stay=not full)
        if game.ball and me.knows("the swarm", (0.4, 0.8, 1)[sharp]):
            x, y = game.ball
        elif game.cones:
            spot = min(game.cones, key=lambda c: abs(c["x"] - him.x))
            x, y = spot["x"] + (-60 if him.x < spot["x"] else 60), 196
        else:
            return
        if len(near) > 1 or abs(x - him.x) < 60 and abs(y - him.y) < 60:
            if "Hold" in shown or me.knows(("fish come when he's flat", int(game.time / 4)), (0.5, 0.85, 0.97)[sharp]):
                return leaps(x, y, stay=True)
        steers(me, him, x, y, 180)
    elif place == "ride":
        pole = min([p.x - him.x for p in game.poles if p.x > him.x - 34] or [999])
        bow = min([s.x - him.x for s in game.snacks if s.x > him.x - 20] or [999])
        first = [s for s in game.snacks if s.x > him.x + 20]
        if game.calf_comes and game.calf.x > him.x - 70 and ("Duck" in shown or me.knows("the little one", (0.5, 0.85, 0.97)[sharp])):
            return me.hold(key, "the little one")
        if pole < (150, 190, 180)[sharp] or game.flat and pole < 250 and bow > pole:
            me.hold(key, ("duck", game.tries))
        elif bow < 230 and first:
            me.hold(key, ("up", game.tries), till=(bow - 30) / (235 + 6 * max(0, 20 - (game.clock or 0))))


def flight(me, game):
    """He calls, looks where the moths are, and flies there in the dark. What he saw he remembers for a while."""
    tip = game.tip.text
    if "[space]" in tip:
        me.press("space", ("call", game.right_calls))
        if me.name == "slow":                                      # one thing at a time
            return
    elif me.thinks(int(game.time / (0.8 if me.fast else 1.3)), 0.3):
        me.press("space", int(game.time / 1.1))
    for owl in game.owls:                                          # once he has spread his wings, get away from there
        owl.since = getattr(owl, "since", game.time)
        if 0.9 < owl.way - game.way < 8 and ("Dodge" in tip or me.knows(("owl", owl.since), 0.75)):
            side = 1 if game.away_from(owl) == "right" else -1
            if me.clicks:
                me.aim(game.mid_x + (owl.x + side * 170) * 0.65, game.mid_y + 177 - 36 - game.high)
            else:
                me.hold("right" if side > 0 else "left", ("owl", owl.since), till=0.6)
            return
    ahead = []
    for moth in game.moths:
        if moth.lit > 0:
            moth.seen_by, moth.was = game.time, (moth.x, moth.high)
        if moth.actor and moth.way - game.way > 1.02 and moth.what != "tiger" and game.time - getattr(moth, "seen_by", -9) < 0.8:
            ahead.append(moth)
    if not ahead:
        return
    # what he can't get to any more he lets go, and looks at the next one
    can = [m for m in ahead if max(abs(m.was[0] - game.x), abs(m.was[1] - game.high)) / 270 < (m.way - game.way - 1) / max(1, game.speed) + 0.25]
    # he doesn't look at one moth, he sees the whole row and flies along it, so he goes for where it is in a moment
    row, soon = sorted(can or ahead, key=lambda m: m.way), game.way + 1 + game.speed * 0.18
    to = next((m for m in row if m.way >= soon), row[-1])
    came = [m for m in row if m.way < soon]
    much = (soon - came[-1].way) / (to.way - came[-1].way) if came and to.way > soon else 1
    x, high = [(came[-1].was[k] if much < 1 else 0) * (1 - much) + to.was[k] * much for k in (0, 1)]
    if me.clicks:
        me.aim(game.mid_x + x * 0.65, game.mid_y + 177 - 36 - high)
        return
    for ways, far in ((("left", "right"), x - game.x), (("down", "up"), high - game.high)):
        if abs(far) > 20:
            me.hold(ways[far > 0], ("fly", ways[far > 0]), till=(abs(far) - 34) / 290)


def run(me, game):
    """He sees the arrow below the hole and presses the opposite one when the hole is under him."""
    if game.mode == "learn" and game.wants is not None:
        me.press(game.way_of(game.wants), game.wants)
    elif game.mode == "copy" and game.long:
        long = game.long
        for i in sorted(game.holes):
            into = (i - game.col) * long
            if i not in game.done and -0.4 < into < 0.9:
                key = "space" if i in game.cuts else game.way_of(i)
                if key != "space" and i not in game.shown and not me.knows((game.copy, i), 0.93):    # when the answer hangs in the hole he only has to read it
                    key = {"left": "right", "right": "left", "up": "down", "down": "up"}[key]
                me.press(key, (game.copy, i), into=into)
                break
    elif game.mode == "gel":
        if game.heat < 0.72 and game.ran < 0.93:
            me.hold("mouse" if me.clicks else "space", ("run", game.melted, int(game.ran * 9)))
    elif game.mode == "who":
        if me.clicks:
            me.aim(min(532, game.strip_x + 60), 150)
        else:
            me.hold("right")
    elif game.mode == "lamp" and game.spots:
        spot = min(game.spots, key=lambda s: abs(s[0] - game.light.x) + abs(s[1] - game.light.y))
        if me.clicks:
            me.aim(spot[0], spot[1])
        else:
            for ways, far in ((("left", "right"), spot[0] - game.light.x), (("up", "down"), spot[1] + 12 - game.light.y)):
                if abs(far) > 16:                                # he keeps the lamp moving, and only turning round takes him a moment
                    me.hold(ways[far > 0], ("lamp", ways[far > 0]))
