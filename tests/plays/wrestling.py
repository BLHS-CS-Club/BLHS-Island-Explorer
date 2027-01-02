"""How somebody plays wrestling: he goes the way they go, and presses Space when the mat lights up. tools/people.py says what me can do."""
import math


def plays(me, game):
    if game.level == 1:
        return lights(me, game)
    if game.level == 2:
        return kids(me, game)
    if game.level == 3:
        return hill(me, game)
    if game.level == 4:
        return at_state(me, game)
    now = game.now
    if now:
        {"Duel": duel, "Tower": tower, "Waits": waits, "Bench": bench, "Hunt": hunt, "Run": run, "Ride": ride}[type(now).__name__](me, game, now)


def lean(me, x, way, what):
    """Holds the key, or keeps the mouse a little to that side."""
    if me.clicks:
        me.aim(x + 45 * way, 190)
    elif way:
        me.hold("left" if way < 0 else "right", what)


def space(me, x, what):
    me.click((x, 190), what) if me.clicks else me.press("space", what)


def duel(me, game, d):
    if d.pin:
        lean(me, d.x, d.pin.up, (d.one.who, "pin", d.pin.kicks, d.pin.up))
    elif d.act in (d.up, d.looks) or d.act == d.wait and d.lit:
        space(me, d.x + 45 * d.side, (d.one.who, d.left, "down"))
    elif d.act == d.lean:
        lean(me, d.x, d.side, (d.one.who, d.side))
    elif d.act == d.hold and me.name == "good" and d.soon > 0.3:
        lean(me, d.x, 1, (d.one.who, "push"))


def tower(me, game, t):
    """He swings along, a little better each time, and lets go for the photo."""
    if not t.act or t.still:
        return
    if len(t.on) <= 2 and t.act == t.shake:
        return space(me, t.x, ("roar", game.roars))
    rock(me, game, t, t.x, t.beat())


def ride(me, game, r):
    if r.pin:
        lean(me, r.pin.x, r.pin.up, (r.left, "pin", r.pin.kicks, r.pin.up))
    elif r.act == r.loose:
        space(me, r.home, "off")
    elif r.act == r.shake:
        rock(me, game, r, r.home, r.beat())


def run(me, game, r):
    """To his mat, and over whoever rolls into the way."""
    thor = game.thor
    for one in r.rollers:
        far = (one.x - thor.x) * r.way
        if 0 < far < 260 and not one.hit:
            into = (far - 62) / (310 + abs(one.goes))
            if me.clicks:
                me.click((thor.x + 120 * r.way, 200), one, into=into)
            else:
                me.press("space", one, into=into)
    if me.clicks:
        me.aim(thor.x + 120 * r.way, 200)
    else:
        me.hold("right" if r.way > 0 else "left", "run")


def rock(me, game, t, x, beat):
    """It goes there and back like a swing, so he knows where it's going to be by the time his hand has moved."""
    if abs(t.sway) < 7 and abs(t.speed) < 25:
        return lean(me, x, 1, "rock")
    fast = 2 * math.pi / beat
    then = math.atan2(-t.speed / fast, t.sway) + fast * (me.sees + (0.12 * me.slow if me.clicks else 0))
    lean(me, x, 1 if math.sin(then) < 0 else -1, "rock")


def waits(me, game, w):
    if not w.done and me.thinks("what now", 1):
        space(me, 320, "the last one")


def bench(me, game, b):
    """Out of every stripe he's standing on."""
    way = b.right()
    if way and not b.down:
        walk(me, game, 0, -1 if way == "up" else 1)
    elif me.clicks:
        me.aim(game.thor.x, game.thor.y + 10)


def walk(me, game, dx, dy):
    """Which way he walks, 0 for nowhere."""
    if me.clicks:
        me.aim(game.thor.x + 70 * dx, game.thor.y + 10 + 50 * dy)
        return
    if dx:
        me.hold("left" if dx < 0 else "right", "walk")
    if dy:
        me.hold("up" if dy < 0 else "down", "walk")


def hunt(me, game, h):
    """Out of the stripe, and then to where the mat is lit. Standing still is good for the breath."""
    if h.pin:
        return lean(me, h.pin.x, h.pin.up, (h.left, "pin", h.pin.kicks, h.pin.up))
    if h.down:
        return
    him, thor = h.him, game.thor
    if h.act == h.flat:
        return space(me, him.x, (h.left, game.score, "on him"))
    if not h.lane:
        me.out = (None,)
    # whoever is good at it has seen that the yellow stripe comes along, so he waits until it's red
    if h.lane and (h.fixed or me.name != "good"):
        x, y = h.to
        dx, dy = x - him.x, y - him.y
        far = math.sqrt(dx * dx + dy * dy) or 1
        off = ((thor.x - him.x) * dy - (thor.y - him.y) * dx) / far
        if abs(off) < 32:
            # off to the side of the stripe where he already is, and he doesn't change his mind halfway
            which = (h.one.who, h.left, h.fixed, h.turned)
            if getattr(me, "out", (None,))[0] != which:
                flat = abs(dx) > abs(dy)
                way = (-1 if dx > 0 else 1) if flat else (1 if dy > 0 else -1)
                way = way if off >= 0 else -way
                left, top, right, low = game.area
                here, least, most = (thor.y, top + 36, low - 36) if flat else (thor.x, left + 40, right - 40)
                way = 1 if here < least else -1 if here > most else way
                me.out = which, (0, way) if flat else (way, 0)
            return walk(me, game, *me.out[1])
    if me.clicks:
        me.aim(thor.x, thor.y + 10)


def hill(me, game):
    """Two heads in a snowball. What lies there should hit whoever is underneath, and what hangs there whoever is on top."""
    ball, turn = game.ball, lambda what: me.click((320, 150), what) if me.clicks else me.press("space", what)
    top = math.cos(ball.to) > 0
    if game.last:
        if not game.done and me.thinks("what now", 1):
            turn("the last word")
    elif game.air:
        # up there he keeps turning, and stops when Thor would land on top
        left = (game.air["long"] - game.air["t"]) / ball.half
        if left > (2.6 if me.name == "good" else 3.6) + me.sees * 2 or not top and left > .7:
            me.hold("mouse" if me.clicks else "space", ("air", game.air["from"]))
    elif game.scrambles:
        if not top:
            turn(("under", ball.to))
    elif game.things and game.speed:
        t = game.things[0]
        if t.row:
            # the key on the ball says hold, until the last one is past
            if (t.X - game.X) / game.speed < 1.2:
                me.hold("mouse" if me.clicks else "space", ("row", len(game.things) + t.row))
        elif (t.X - game.X) / game.speed < 1.25 and top == t.high:
            turn((t, ball.to))


def lights(me, game):
    """Whoever is closest first: over the ones who are low, at the legs of the ones who stand. And when nobody is near, onto whoever lies there."""
    f = getattr(game, "fight", None)
    if type(game.now).__name__ == "LampPin":
        return last_pin(me, game, game.now)
    if not f or game.now is not f:
        return
    near = sorted([o for o in f.coming() if o.act != "hides" and abs(o.spot - f.x) < 330], key=lambda o: abs(o.spot - f.x))
    alone = me.name == "slow" or not any(abs(o.spot - f.x) < (190 if o.low else 120) for o in near)
    if alone and me.name != "slow" and (f.act == "dive" or not f.act and [o for o in f.ones if o.act == "fly" or o.act == "down" and o.clock > 1.9 and abs(o.spot - f.x) < 80]):
        # the start card says to keep Space down, so he does
        return holds(me, f, game)
    if f.act == "pin":
        return holds(me, f, game) if alone else None
    if f.act:
        return
    for o in near:
        far, way = abs(o.spot - f.x), 1 if o.spot > f.x else -1
        if o.act in ("sink", "dive"):
            return jumps(me, f, (id(o), o.told), o.clock if o.act == "sink" else o.clock - 0.4)
        if o.act == "walk" and o.low and far < 262:
            return jumps(me, f, (id(o), o.told), (far - 190) / (f.walk * 0.8) + 0.45 * max(1, game.ease) * (1.4 if game.by_mouse else 1))
        if o.act == "flat" and far < 70:
            return jumps(me, f, (id(o), "flat"), None)
        if o.act == "walk" and not o.low and far < 200:
            return dives(me, f, o, way, (far - 104) / f.walk)
    lying = [o for o in f.ones if o.act == "down" and o.clock > 0.3 and abs(o.spot - f.x) < 76]
    if lying and not [o for o in near if abs(o.spot - f.x) < 250]:
        return holds(me, f, game)
    # back to the middle, because that's where the light is
    if abs(f.x - 320) > 90 and not [o for o in near if abs(o.spot - f.x) < 260]:
        way = 1 if f.x < 320 else -1
        me.aim(f.x + 90 * way, 236) if me.clicks else me.hold("right" if way > 0 else "left", "home")


def jumps(me, f, what, into):
    if me.clicks: me.click(tuple(me.hand), what, into=into)
    else: me.press("up", what, into=into)

def dives(me, f, o, way, into):
    if me.clicks and abs(o.spot - f.x) < 190:
        # whoever plays with the mouse points at them
        me.aim(o.spot, 226)
    if me.name == "slow":
        return me.hold("mouse", (id(o), "dive"), into=into) if me.clicks else me.press("space", (id(o), "dive"), into=into)
    me.hold("mouse" if me.clicks else "space", ("pin", f.pins), into=into)

def holds(me, f, game):
    if me.clicks:
        me.aim(f.x, 236); me.hold("mouse", ("pin", f.pins))
    else: me.hold("space", ("pin", f.pins))

def last_pin(me, game, p):
    if p.up:
        if me.clicks: me.aim(p.x + 60 * p.up, 230)
        else: me.hold("left" if p.up < 0 else "right", ("up", p.count, p.up))


def kids(me, game):
    """He swings along with the tower, and lets them fly in the middle of a swing. The tall one is worth waiting for."""
    t = game.now
    if not t or not getattr(t, "act", None) or type(t).__name__ != "Tower":
        return
    if t.act == game.escape:
        if not game.key_there: return
        return spaces(me, t, "up")
    beat, fast = t.beat(), 2 * math.pi / t.beat()
    if game.frozen:
        # the line on top says hands off, and only a good one finds out that pushing back is quicker
        if me.name == "good" and (abs(t.sway) > 9 or abs(t.speed) > 55):
            leans(me, t, -1 if t.speed > 0 else 1, ("still", t.speed > 0))
        elif me.clicks:
            me.aim(t.x, 200)
        return
    far = math.hypot(t.sway, t.speed / fast)
    big = {"slow": 58, "normal": 56, "good": 53}[me.name] * (1.25 if t.grip > 70 else 1)
    last = t.act == game.all_of_them
    want = 7 if me.name == "good" else 6 if me.name == "normal" else 5
    if last:
        ready = len(t.on) > 20 and far > 42
    else:
        ready = len(t.on) >= (min(want, game.most()) if game.began else 5) and far > (47 if t.grip > 70 else 40)
        side = 1 if t.speed > 0 else -1
        # in half a swing the tower goes the other way, so that's the rope that has to have room
        ready = ready and len(game.ropes[0 if side < 0 else 1].them) + t.many() <= 8
        if me.name == "good" and game.night_side and side != game.night_side:
            ready = False
    # the sign beside the tower says Space, and only a good one waits for more kids
    if any("Let go" in tip.text for tip in game.tips.values()) and (me.name != "good" or not game.began):
        ready = True
    if far < big or last and far < 60:
        then = math.atan2(-t.speed / fast, t.sway) + fast * (me.sees * 0.5)
        leans(me, t, 1 if math.sin(then) < 0 else -1 if far > 4 else 1, ("rock", math.sin(then) < 0))
    if ready:
        # how long until it goes through the middle
        where = math.atan2(t.sway, t.speed / fast)
        into = (-where % math.pi) / fast
        if into > math.pi / fast - 0.12: into -= math.pi / fast
        # when nobody flew, he tries it again after a while, like everybody would
        spaces(me, t, ("fly", t.last, int((game.time - max(0, t.last)) / 2.5)), into)


def leans(me, t, way, what):
    if me.clicks: me.aim(t.x + 90 * way, 190)
    else: me.hold("left" if way < 0 else "right", what)


def spaces(me, t, what, into=None):
    if me.clicks:
        # it counts wherever the mouse is, so it doesn't have to go anywhere first
        me._want("click", (320, 190), what).far = 0
        me.click((320, 190), what, into=into)
    else: me.press("space", what, into=into)


def at_state(me, game):
    """Three matches one after the other, and every one is played with something else."""
    now = game.now
    if now:
        {"Run": to_the_mat, "OnFeet": state_feet, "Tie": heads, "Ride": on_his_back, "Roll": over_again, "Count": counted, "Alone": looks, "Rolled": lets_down}[type(now).__name__](me, game, now)


def looks(me, game, a):
    """He walks around a little, and then he has seen the giant and jumps."""
    if game.sail and game.sail.light > .5:
        taps(me, game.thor.x, ("jumps", a.jumps, int(game.time)))


def lets_down(me, game, r):
    taps(me, game.thor.x, "the banner")


def pushes_to(me, x, way, what):
    """Holds the arrow, or the mouse on that side."""
    if me.clicks:
        me.aim(x + 90 * way, 200)
    else:
        me.hold("left" if way < 0 else "right", what)


def taps(me, x, what, into=None):
    me.click(tuple(me.hand), what, into=into) if me.clicks else me.press("space", what, into=into)


def to_the_mat(me, game, r):
    thor = game.thor
    for one in r.things:
        far = (one.x - thor.x) * r.way
        if not one.hit and not one.done and 20 < far < 420 and thor.z < 1 and r.fell <= 0:
            # the key over his head is bright from 250 on
            jumps(me, r, id(one), (far - 150) / 400)
    pushes_to(me, thor.x, r.way, ("run", r.to))


def state_feet(me, game, f):
    one = f.one
    if f.act and f.act != "pin":
        return
    if f.ready and one.act in ("down", "pinned"):
        return holds(me, f, game)
    far, way = abs(one.spot - f.x), 1 if one.spot > f.x else -1
    what = (len(f.did), f.downs, f.lost, one.told, one.act)
    if f.still > 0 and one.act == "script":
        if far < 150:
            taps(me, f.x, ("free", f.downs))
        else:
            pushes_to(me, f.x, way, ("closer", f.downs))
    elif one.act in ("sink", "dive"):
        if not one.fakes or me.name != "good":
            jumps(me, f, what[1:4], one.clock if one.act == "sink" else one.clock - .4)
    elif one.act == "walk" and not one.low and far < 200:
        dives(me, f, one, way, (far - 104) / f.walk)


def heads(me, game, t):
    if t.act == "foot":
        taps(me, 320 + t.x, ("foot", t.throws, round(t.lean, 2), t.outs))
    elif t.act == "push":
        if t.twitch > 0 and me.name == "slow" and t.throws:
            taps(me, 320 + t.x, ("twitch", t.throws))
        pushes_to(me, 320 + t.x, -t.way, ("against", t.way, t.throws))


def on_his_back(me, game, r):
    if r.act == "holds":
        pushes_to(me, r.home, r.wants, ("swing", r.wants, r.left))


def over_again(me, game, r):
    if not r.top() and abs(r.to - r.a) < .3:
        taps(me, r.x, ("over", r.to))


def counted(me, game, c):
    if not c.let and c.up <= 0:
        me.hold("mouse" if me.clicks else "space", ("count", c.ups))
