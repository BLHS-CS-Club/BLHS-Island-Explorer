"""How somebody plays Art Club. In year 1 he looks for the bucket and the barest spot, in year 2 he looks a little ahead of the ant,
in year 3 he draws what he remembers, and in year 4 he presses when the ring closes. The browser only gets this one file."""
import math
import random


def far(x, y):
    """The small python in the game has no hypot, and this player also plays in there."""
    return math.sqrt(x * x + y * y)

ALL = {"blue": ["blue"], "red": ["red"], "yellow": ["yellow"], "green": ["yellow", "blue"], "orange": ["yellow", "red"], "purple": ["red", "blue"], "teal": ["yellow", "blue"]}
RECIPES = {"yellow": ["yellow"], "green": ["yellow", "blue"], "orange": ["yellow", "red"], "purple": ["red", "blue"], "teal": ["blue", "blue", "yellow"]}


def next_jump(me, game):
    """Where he wants to land now, on the screen."""
    pots = {pot.color: (pot.x, pot.low) for pot in game.pots}
    parts = [part for part in game.parts() if all([color in pots for color in RECIPES[part.color]])]
    if parts:
        part = [p for p in parts if p.color == game.paint] or [p for p in parts if game.load and game.paint in RECIPES[p.color]] or parts
        part = part[0]
        if game.load and game.paint == part.color:
            u, v = part.bare()
            return game.sail_at(u, v)
        if not game.load:
            return pots[min(RECIPES[part.color], key=lambda c: far(pots[c][0] - game.x, pots[c][1] - game.y))]
        if game.paint in RECIPES[part.color]:
            return pots[[c for c in RECIPES[part.color] if c != game.paint][0]]
        return clamped(game.x, 180, 460), 268      # the wrong color on him, so into the water
    # everything comes alive now: a color that isn't there yet, and the corners of the sail are free
    left = [c for c in ALL if c not in game.alive]
    corner = game.sail_at(*random.choice([(52, 40), (322, 36), (40, 168), (334, 168), (186, 60)]))
    if len(pots) < 3:
        return corner
    if game.load and game.paint in left or not left:
        return corner if game.load else pots["blue"]
    if not game.load:
        return pots[ALL[left[0]][0]]
    if game.paint == "green" and "teal" in left:
        return pots["blue"]
    for color in left:
        if len(ALL[color]) == 2 and game.paint in ALL[color]:
            return pots[[c for c in ALL[color] if c != game.paint][0]]
    return (clamped(game.x, 180, 460), 268) if random.random() < 0.6 else corner


def clamped(x, low, high):
    return max(low, min(high, x))


def brush(me, game):
    state = game.state
    if state == "ready":
        return me.press("space", "first") if not me.clicks else me.click(game.pots[0].wood, "first")
    if game.part == "pad":
        return pad(me, game)
    if game.part == "heave":
        if game.ho is not None:
            return me.press("space", game.ho, into=game.ho - game.time)
        return
    if state in ("hang", "busy") or state == "air" and game.bounced and getattr(me, "bounce", None) != game.began:
        # he knows where he goes next before he's out of the bucket
        turn = state, game.since if state == "hang" else game.began
        if getattr(me, "turn", None) != turn and not (state == "busy" and not game.load):
            me.turn, me.goal = turn, next_jump(me, game)
            if state == "air":
                me.bounce = game.began
        me.long = far(me.goal[0] - game.x, me.goal[1] - game.y) > 150
    if state == "hang":
        if me.clicks:
            me.click(me.goal, ("jump", game.since))
        elif me.long:
            me.hold("space", ("jump", game.since), till=0.4 if me.long else 0.05)
        else:
            me.press("space", ("jump", game.since))
    if state in ("air", "busy"):
        x, y = me.goal
        if me.clicks:
            return me.aim(x, y)
        if me.long and state == "air" and not game.bounced and game.up > 0:
            me.hold("space", ("jump", game.since), till=0.3)
        # he lets go a bit before he's there, because he keeps flying for a moment
        near = {"slow": 44, "normal": 40, "good": 36}[me.name]
        if abs(x - game.x) > near:
            me.hold("right" if x > game.x else "left")
        if abs(y - game.y) > near:
            me.hold("down" if y > game.y else "up")


def pad(me, game):
    if game.three is None:
        return
    x, y = game.sail_at(*game.pad.bare())
    if me.clicks:
        me.aim(x, y)
        return me.click((x, y), ("three", game.three), into=game.three - game.time)
    if game.state == "hang":
        if abs(x - game.x) > 12:
            me.hold("right" if x > game.x else "left")
        if abs(y - game.y) > 12:
            me.hold("down" if y > game.y else "up")
    me.press("space", ("three", game.three), into=game.three - game.time)


def walks_along(me, game):
    if game.state == "rest" or not hasattr(game, "way"):
        # the chain of the lamp, and in the end one pull on the rope after the other
        return me.press("space", ("chain", len(game.pictures), game.pulls))
    if game.careful:
        if getattr(me, "still", None) != game.careful:
            me.still, me.minds, me.saw = game.careful, random.random() > {"slow": 0.3, "normal": 0.14, "good": 0.04}[me.name], game.time
        # it takes everybody a moment to see it
        if me.minds and game.time - me.saw > {"slow": 0.5, "normal": 0.35, "good": 0.25}[me.name]:
            return
    way, ahead = game.way, {"slow": 0.3, "normal": 0.24, "good": 0.2}[me.name]
    if getattr(me, "was_at", None) != (way.name, way.at):
        me.was_at, me.since_at = (way.name, way.at), game.time
    # when the ant sits in a corner under his pointer he goes on ahead of it
    more = 6 if game.time - me.since_at > 0.7 else 0
    n = min(len(way.dots) - 1, way.at + more + int((13 + ahead * game.fast) / 3))
    x, y = way.dots[n]
    if me.clicks:
        nx, ny = way.across(n)
        return me.aim(x + nx * 2, y + ny * 2)
    if n == len(way.dots) - 1:
        x, y = x * 2 - way.dots[n - 6][0], y * 2 - way.dots[n - 6][1]
    turn = round(math.atan2(y - game.y, x - game.x) / (math.pi / 4)) % 8
    for key, turns in (("right", (7, 0, 1)), ("down", (1, 2, 3)), ("left", (3, 4, 5)), ("up", (5, 6, 7))):
        if turn in turns:
            me.hold(key)


# ---- years 3 and 4

# how many pixels a corner is off, how wrong the whole shape is, and how fast he draws with the mouse
HANDS = {"slow": (7.5, 0.13, 150), "normal": (5, 0.08, 230), "good": (3, 0.05, 300)}


def between(ax, ay, bx, by):
    return math.sqrt((bx - ax) ** 2 + (by - ay) ** 2)


def about(most):
    """A bit more or a bit less, and mostly only a little."""
    return 1.22 * most * (random.uniform(-1, 1) + random.uniform(-1, 1))


def simple(line, off):
    """The same line with fewer corners."""
    if len(line) < 3:
        return line
    (ax, ay), (bx, by) = line[0], line[-1]
    much = between(ax, ay, bx, by)
    away = [between(ax, ay, x, y) if much < 1 else abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) / much for x, y in line]
    n = away.index(max(away))
    return [line[0], line[-1]] if away[n] <= off else simple(line[:n + 1], off)[:-1] + simple(line[n:], off)


def lines_of(way):
    """The lines somebody draws, out of the pieces of an outline."""
    out = [[]]
    for x, y, r, d in way[0]:
        if out[-1] and between(*out[-1][-1], x, y) > 17:
            out.append([])
        out[-1].append((x, y))
    return [line + line[:1] if len(line) > 4 and between(*line[0], *line[-1]) < 20 else line for line in out if len(line) > 1]


def remembered(me, name, x, y):
    """The thing the way he remembers it, with its feet at x and y. Every other time he draws it the simple way."""
    from known import KNOWN
    off, bent, _ = HANDS[me.name]
    w, h, turn = 1 + about(bent), 1 + about(bent), about(bent / 2)
    out = []
    for line in lines_of(random.choice(KNOWN[name])):
        dots = [(a * w + about(off), b * h + about(off)) for a, b in simple(line, 5)]
        if line[0] == line[-1]:
            dots[-1] = dots[0]
        out.append([(x + a * math.cos(turn) - b * math.sin(turn), y + a * math.sin(turn) + b * math.cos(turn)) for a, b in dots])
    return out


def draws(me, finger, line, what, done, shift=0):
    """Draws one line with the mouse button down."""
    if getattr(me, "what", None) != what:
        me.what, me.at, me.began = what, 0, None
        me.dots = []
        for (ax, ay), (bx, by) in zip(line, line[1:]):
            n = max(1, int(between(ax, ay, bx, by) / 6))
            me.dots += [(ax + (bx - ax) * k / n, ay + (by - ay) * k / n) for k in range(n)]
        me.dots.append(line[-1])
    if me.clicks:
        if me.began is None:
            me.aim(me.dots[0][0] + shift, me.dots[0][1])
            # first the button, and then he pulls
            if between(me.hand[0] - shift, me.hand[1], *me.dots[0]) < 12 and me.hold("mouse", what):
                me.began = me.now
            return
        at = int((me.now - me.began) * HANDS[me.name][2] / 6)
        if at < len(me.dots) + 5:
            me.hold("mouse", what)
            me.aim(me.dots[min(at, len(me.dots) - 1)][0] + shift, me.dots[min(at, len(me.dots) - 1)][1])
            return
        return done()
    raise AssertionError("with the keys he slides")


def slides(me, finger, kid, what):
    """With the keys the finger sticks to the outline, and he only has to press where it goes."""
    if finger.down and finger.rail:
        dx, dy = finger.along(finger.rail[3] or 1)
        where = what, finger.rail[1]
    else:
        x, y = kid.pieces[0][0]
        dx, dy = x + kid.x - kid.home - finger.tip[0], y - finger.tip[1]
        if abs(dx) < 40 and abs(dy) < 40:
            return None if finger.down else me.press("space", (what, "on", int(me.now)))
        where, much = what, max(abs(dx), abs(dy))
        dx, dy = dx / much, dy / much
    keys = [key for key, much in (("right", dx), ("left", -dx), ("down", dy), ("up", -dy)) if much > 0.38]
    if keys != getattr(me, "keys", None):
        me.keys, me.turns = keys, getattr(me, "turns", 0) + 1
    for key in keys:
        me.hold(key, (where, key, me.turns))


def winter(me, game):
    finger = game.finger
    if not finger:
        return me.thinks("looking", 999)
    if game.press.__name__ == "breathe":
        return me.press("space", "breathes") if me.thinks("a small girl", 1) else None
    if game.splat and me.thinks("snow on the window", 0.5):
        # he rubs it off
        x = game.splat.x + 40 * math.sin(me.now * 7)
        if me.clicks:
            me.hold("mouse", "rubs")
            return me.aim(x, game.splat.y - 60)
        if not finger.down:
            return me.press("space", "rubs")
        dy = game.splat.y - 60 - finger.tip[1]
        me.hold("right" if x > finger.tip[0] else "left", ("rub", x > finger.tip[0]))
        return me.hold("down" if dy > 0 else "up", ("rubs", dy > 0)) if abs(dy) > 30 else None
    if game.sky is not None:
        if me.clicks:
            me.hold("mouse", "lamps")
            return me.aim(320 + 230 * math.sin(me.now * 0.9), 100 + 50 * math.sin(me.now * 2.1))
        if not finger.down:
            return me.press("space", "lamps")
        me.hold("right" if math.sin(me.now * 0.9) > 0 else "left", ("sky", math.sin(me.now * 0.9) > 0))
        return me.hold("down" if finger.tip[1] < 100 else "up", ("sky up", finger.tip[1] < 100))
    kid = getattr(me, "kid", None)
    if not kid or kid.happy or kid.gone:
        waiting = [k for k in game.kids if k.here and not k.happy]
        if not waiting:
            if finger.down and not me.clicks:
                me.press("space", ("lifts", kid.wish))
            return
        kid = min(waiting, key=lambda k: k.since)
        if not me.thinks((kid.wish, "wants something"), 0.7):
            return
        me.kid, me.stroke, me.tries, me.lines = kid, 0, 0, None
    if me.lines is None or me.tries != kid.tries:
        me.tries, me.stroke, me.lines = kid.tries, 0, remembered(me, kid.wish, *kid.spot)
    if me.stroke >= len(me.lines):
        if me.thinks((kid.wish, me.tries, "still nothing"), 3):
            me.lines = None
        return

    def done():
        me.stroke += 1

    if not me.clicks:
        return slides(me, finger, kid, (kid.wish, me.tries))
    draws(me, finger, me.lines[me.stroke], (kid.wish, me.tries, me.stroke), done, kid.x - kid.home if kid.walks else 0)


def ceiling(me, game):
    """He watches the rings and presses when they close. From the second panel on he pushes the brush the way it has to go."""
    if game.press_:
        return me.press("space", ("lights", game.lit)) if me.thinks(("lights", game.lit), 0.3) else None
    if game.pen:
        # a name with a few loops, in the corner
        me.signs = getattr(me, "signs", None) or me.now
        t = me.now - me.signs
        if me.clicks:
            if t > 4.4:
                return
            me.hold("mouse", "his name")
            return me.aim(332 + 32 * t + 9 * math.sin(t * 7), 172 + 17 * math.cos(t * 7))
        return me.hold(("right", "up", "right", "down")[int(me.now * 4) % 4], ("his name", int(me.now * 4)))
    if not game.track:
        return
    from ceiling import SPEEDS
    second = 60 / SPEEDS[game.panel]
    beat = game.track.beat
    # somebody slow presses into nothing about three times on every tile, and then it drips and the umbrella comes out
    if me.name == "slow" and me.now - getattr(me, "oops", 0) > 7:
        busy = game.now and beat < game.now.beat + game.now.long + 0.1
        if not busy and not [s for s in game.strokes if s.state == "waits" and abs(s.beat - beat) < 0.7]:
            me.oops = me.now
            return me._tap("space")
    late = {"slow": 0.34, "normal": 0.22, "good": 0.14}[me.name]
    now = game.now
    if now and now.long:
        left = (now.beat + now.long - beat) * second
        if game.track.speed < 1:
            return me.hold("mouse" if me.clicks else "space", "now")
        if me.clicks:
            x, y = now.spot(clamped((beat - now.beat) / now.long - late * 0.4 / second / now.long, 0, 1))
            me.aim(x, y)
            return me.hold("mouse", now, till=left)
        if game.panel == 0:
            return me.hold("space", now, till=left)
        # he sees the arrow a moment later than it's there
        seen = getattr(me, "seen", None)
        which = now.arrow(min(1, now.done + 0.35 / now.long))
        if not seen or seen[0] is not now or seen[1] != which:
            me.before = seen[1] if seen and seen[0] is now else which
            me.seen = now, which, me.now
        which = me.seen[1] if me.now - me.seen[2] > late else me.before
        return me.hold(which, (now, which), till=left)
    waiting = [stroke for stroke in game.strokes if stroke.state == "waits" and (not stroke.his or me.takes_his(stroke))]
    if waiting:
        stroke = waiting[0]
        into = (stroke.beat - beat) * second
        if game.track.speed < 1:
            # everything waits for him
            return me.hold("mouse" if me.clicks else "space", "now") if me.thinks("everything waits", 0.6) else None
        if into < 1.1:
            if me.clicks:
                me.aim(*stroke.spot(0))
                me.hold("mouse", stroke, into=into, till=into + (stroke.long * second or 0.1))
            elif stroke.long:
                me.hold("space" if game.panel == 0 else stroke.arrow(0), stroke, into=into, till=into + stroke.long * second)
            else:
                me.press("space", stroke, into=into)


def plays_later(me, game):
    if not hasattr(me, "takes_his"):
        # once in a while somebody slow presses for the artist's ring too
        taken = {}

        def takes_his(stroke):
            if id(stroke) not in taken:
                taken[id(stroke)] = random.random() < {"slow": 0.25, "normal": 0.08, "good": 0}[me.name]
            return taken[id(stroke)]
        me.takes_his = takes_his
    return winter(me, game) if game.level == 3 else ceiling(me, game)


def plays(me, game):
    return (brush, walks_along, plays_later, plays_later)[game.level - 1](me, game)
