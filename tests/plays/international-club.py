"""How somebody plays International Club: a table that turns, one giant bowl, two streets at once and a paper plate. tools/people.py says what me can do."""
import math
import random

CELL, RUN = 86, 240


def plays(me, game):
    (table, spoon, streets, plate)[game.level - 1](me, game)


# ---- the first Monday: he looks for the turn that feeds the most of them, throws the table and holds it there

def table(me, game):
    if game.part == "gulls":
        if game.job == "gulls":
            if me.clicks:
                me.click((330, 190))
            else:
                me.mash("left" if game.way > 0 else "right", "gulls")
        return
    gull = game.gull if game.part == "food" else None
    if gull and gull.far is not None and gull.x < 520 and me.thinks("gull", 0.6):
        if me.clicks:
            swing(me, game)
        elif abs(game.spin) < 215:
            me.mash("left" if game.spin > 20 else "right", "gull")      # the plate beside his paw says which one
        me.goal = None
        return
    if game.part == "swap":
        me.goal = None
        return
    turns = {}
    if game.cake:
        f = game.next_one
        if f and f.wants and not game.cake.up and me.thinks(("cake", f.seat), 0.35):
            turns[(game.far_to(f) + round(game.turned / 40)) * 40] = 1
    else:
        for f in game.friends:
            if f.wants and f.cloud.alpha and me.thinks((me._name(f), f.wants), 0.45):
                s = game.need(f)
                if s is not None:
                    go = (s - game.turned / 40 + 4.5) % 9 - 4.5
                    at = round(game.turned / 40 + go) * 40
                    turns[at] = turns.get(at, 0) + 1
    goal = getattr(me, "goal", None)
    if goal is not None and (game.stands and abs(goal - game.turned) < 1 or not any((goal - t) % 360 == 0 for t in turns)):
        goal = me.goal = None
    if goal is None:
        if not turns or abs(game.spin) > 60:
            return
        # a good one sees where two of them are fed at once, a slow one takes the closest
        care = {"slow": 0.6, "normal": 1.6, "good": 2.4}[me.name]
        goal = me.goal = max(turns, key=lambda t: turns[t] * care - abs(t - game.turned) / 40 * 0.55)
        me.tries = getattr(me, "tries", 0) + 1
        me.pull, me.way = 0, None
        me.sloppy = me.off * 60 * (1 if me.name == "slow" else 0.7)
    left = goal - game.turned
    if abs(left) > 4:
        (drag if me.clicks else keys)(me, game, left)


def keys(me, game, left):
    """One seat is one press. For more the slow one holds the key and lets go one seat before, the others throw it and hold on to it."""
    way, key = (1, "left") if left > 0 else (-1, "right")
    far, speed, cake = abs(left), game.spin * way, bool(game.cake)
    if cake:
        if far > 40:
            me.hold(key, me.tries, till=(far - 34) / 60)
        elif speed < 12:
            me.press(key, (me.tries, "one"))
        return
    if me.name == "slow":
        if far > 47:
            me.hold(key, me.tries, till=(far - 36) / 100)
        elif speed < 12:
            me.press(key, (me.tries, "one", round(far / 40)))
        return
    if speed < -30:
        me.hold("space", (me.tries, "back"))
    elif speed > 60 and speed * speed / 1800 + speed * 0.1 >= far - 6:
        me.hold("space", (me.tries, "stop"))
    elif speed * speed / 300 < far - 14:
        wet = any(d and d.wet for d in game.dishes)
        if speed < (150 if wet and me.name == "good" else 230):
            me.mash(key, me.tries)


def drag(me, game, go):
    """Takes the table by its edge and pulls it to where it has to be."""
    if me.way is None:
        # he takes it on the side that's close to him, so that he has room to pull
        me.way, me.pull = 90 - max(-70, min(70, go / 2)), 0
        me.goes = go
    at = table_spot(me.way + me.pull)
    near = math.sqrt((me.hand[0] - at[0]) ** 2 + (me.hand[1] - at[1]) ** 2) < (24 if me.pull else 45)      # he can take it anywhere, so close is enough
    if not me.pull and not near:
        me.aim(*at)
        return
    if near and abs(me.goes - me.pull) < 1:
        me.kept = getattr(me, "kept", 0) + me.tick / 60
        if me.kept > 0.12:
            me.way, me.kept, me.goal = None, 0, None   # it's there, so he lets go of it
            return
    if not me.hold("mouse", me.tries):
        slides(me, *at)
        return
    wet = any(d and d.wet for d in game.dishes)
    top = 62 if game.cake else min({"slow": 130, "normal": 200, "good": 260}[me.name], 165 if wet else 999)
    step = top * me.tick / 60
    me.pull += max(-step, min(step, me.goes - me.pull))
    slides(me, *table_spot(me.way + me.pull))


def swing(me, game):
    """Takes it on the right, pulls it to the left fast, and lets go while it's still moving."""
    fast = {"slow": 300, "normal": 380, "good": 440}[me.name]
    if getattr(me, "round", None) is None:
        if abs(game.spin) > 200:
            return
        slides(me, *table_spot(40))
        if me.hand[0] > 440:
            me.round, me.tries = 40, getattr(me, "tries", 0) + 1
    elif me.hold("mouse", ("swing", me.tries), till=(150 - me.round) / fast):
        me.round += fast * me.tick / 60
        slides(me, *table_spot(me.round))
    elif me.round > 60:
        me.round = None


def slides(me, x, y, fast=1100):
    """His hand on the mouse, quicker than aim(), because this isn't about hitting something small."""
    far = math.sqrt((x - me.hand[0]) ** 2 + (y - me.hand[1]) ** 2)
    k = min(1, fast * me.tick / 60 / max(1, far))
    me.hand = me.hand[0] + (x - me.hand[0]) * k, me.hand[1] + (y - me.hand[1]) * k
    me.mouse, me._busy = me.hand + (False,), True


def table_spot(angle):
    a = math.radians(angle)
    return 320 + 170 * math.cos(a), 176 + 66 * math.sin(a)


# ---- the giant bowl of soup: he picks up what's closest, keeps his grip right and brings it to an open mouth

HOLDS = {"dumpling": (0.25, 9), "tofu": (0.15, 0.7), "tofu_half": (0.12, 0.75), "gimbap_one": (0.3, 0.8), "egg_one": (0.45, 0.7), "noodle_nest": (0.5, 9), "gimbap_ring": (0.25, 0.85)}


def spoon(me, game):
    boat = game.boat
    if game.part == "last":
        big = game.big
        if big and me.thinks("the big one", 0.3):
            sail(me, game, big.x, 214, 14, 14)
        return
    if game.part == "mouth":
        there = [o for o in game.offers if o.kind != "chili_one" and me.thinks(("piece", id(o)), 0.25)]
        if there:
            o = min(there, key=lambda o: abs(o.spot[0] - boat.x) + 2 * abs(o.spot[1] - boat.y))
            sail(me, game, o.spot[0], o.spot[1], 16, 10)
        return
    if game.part != "soup":
        return
    food = game.carry
    if food:
        me.food = None
        if food.kind == "chili_one":
            return                                              # nobody wants that, so he lets go of it
        low, high = HOLDS[food.kind]
        if getattr(me, "held_for", None) is not food:
            me.held_for, me.feels = food, random.uniform(-1, 1) * {"slow": 0.62, "normal": 0.42, "good": 0.2}[me.name]
        want = low + (high - low) * (0.6 + me.feels) if high < 1 else 1.5
        # he knows it goes on closing until he has let go
        soon = game.grip + (0.6 / 1.2 * (0.55 if high < 1 else 1) if game.holding and "space" in game.holding or game.mouse_down else -0.6 / 2) * me.sees
        if soon < want:
            me.hold("mouse" if me.clicks else "space", "grip")
        if food.kind == "noodle_nest" and game.pull_x is not None:
            go = boat.x + 150 * (1 if game.pull_x < 320 else -1)
            sail(me, game, go, None, 10, 10)
            return
        f = getattr(me, "eater", None)
        if not f or not f.wants:
            open_ones = [f for f in game.friends if f.wants]
            f = me.eater = min(open_ones, key=lambda f: abs(f.home[0] - boat.x)) if open_ones else None
        if f and me.thinks((f.home[0], f.wants > 0), 0.2):
            if me.clicks:
                me.aim(f.home[0], f.home[1] - 40)
            else:
                sail(me, game, f.home[0], 200, 66, 16)
        return
    if getattr(me, "food", None) not in game.foods:
        nice = [f for f in game.foods if f.kind != "chili_one" and (HOLDS[f.kind][1] > 1 or me.name != "slow" or f.kind != "egg_one")]
        if not nice:
            return
        me.food = min(nice, key=lambda f: abs(abs(f.x - boat.x) - 110) + abs(f.y - boat.y))
        me.tries = getattr(me, "tries", 0) + 1
    it = me.food
    if game.shut and me.thinks(("shut", me.tries), 0.3):
        return                                                  # lets go once, or they never open again
    if not me.thinks(("food", me.tries), 0.25):
        return
    side = 1 if it.x > boat.x else -1
    there = game.in_front()
    if there and there.kind != "chili_one":
        me.hold("mouse" if me.clicks else "space", "grip")
    if me.clicks:
        me.aim(it.x, it.y - 8)
    else:
        sail(me, game, it.x - side * 100, it.y, 44, 14, side=side)


def sail(me, game, x, y, near, nary, side=None):
    """Sails there with the arrow keys and lets go before, because the spoon glides on. With the mouse it comes along by itself."""
    b = game.boat
    if me.clicks:
        if game.part == "soup":
            me.aim(x + game.way * 110, 200 if y is None else y)
        else:
            me.aim(x, y)
        return
    dx = x - b.x - game.vx * 0.3
    if side and side != game.way and abs(dx) < near + 10:
        me.hold("right" if side > 0 else "left", "sail x")
    elif abs(dx) > near:
        me.hold("right" if dx > 0 else "left", "sail x")
    if y is not None:
        dy = y - b.y - game.vy * 0.25
        if abs(dy) > nary:
            me.hold("down" if dy > 0 else "up", "sail y")


# ---- the two streets: he sees where his is blocked, and trades or jumps a little before that

def streets(me, game):
    if game.busy or not game.near:
        return
    me.high = False
    if game.riding:
        rides(me, game)
    elif game.part == "both":
        runs(me, game, True)
    elif game.ball.alpha or (game.ground is None and game.z > 8):
        flies(me, game)
    else:
        runs(me, game)
    if me.clicks:
        me.aim(game.x + 170, 40 if me.high else 205)
    else:
        me.hold("right", "runs")


class Pointer:
    """Wherever the mouse is right now. It doesn't matter in these two games where he clicks."""

    def __init__(self, me):
        self.me = me

    def __iter__(self):
        return iter(self.me.hand)


def clicks(me, what, into=None):
    if not hasattr(me, "pointer"):
        me.pointer = Pointer(me)
    me.click(me.pointer, what, into=into)


def trades(me, game, what, into=None):
    if me.clicks:
        clicks(me, what, into)
    else:
        me.press("space", what, into=into)


def jumps(me, what, into):
    """Up with the keys, and with the mouse he only has to point high enough."""
    if me.clicks:                                      # at an edge he jumps by himself
        me.high = into is None or into < 0.02 * me.slow
    elif into is None:
        me.mash("up", ("jump", what))
    else:
        me.press("up", ("jump", what), into=into)
        me.hold("up", ("high", what), into=into + 0.02, till=into + 0.42)


def flies(me, game):
    """In the air he looks for where he comes down, and when that's in the other street he trades."""
    spots = [it for it in game.near if it.high and it.does in ("throws", "floats") and 20 < it.x - game.x < 330]
    if spots and (spots[0].does == "floats" or game.ball.alpha):
        it = min(spots, key=lambda i: i.x)
        if it.street != game.there and game.vz < 160:
            trades(me, game, ("lands", me._name(it)))
        return
    down = (game.vz + math.sqrt(max(0, game.vz ** 2 + 3266 * max(0, game.z)))) / 1633
    to = game.x + max(120, game.vx) * down
    s = game.there
    if game.part == "bells" and 0 < game.strikes - game.time < down:
        s = 1 - s                                      # the bell trades for him, and no key hangs there
    if not game.road(s, to) and game.road(1 - s, to):
        trades(me, game, ("over", round(to / 200)))


def runs(me, game, both=False):
    x, n, s = game.x, int(game.x // CELL), game.there
    ring = game.strikes - game.time
    if game.part == "bells" and 0 < ring < 0.9:          # the ring and the key light up
        return jumps(me, ("ring", round(game.strikes, 1)), ring - 0.3)
    edge = game.ground.x + game.ground.wide / 2 + 4 if hasattr(game.ground, "wide") else None
    if edge is None:
        k = next((k for k in range(n, n + 4) if not game.road(s, k * CELL + 5)), None)
        edge = None if k is None else k * CELL
    wall = min((it.x - it.wide / 2 - 10 for it in game.near if it.does == "wall" and it.street == s and it.x + it.wide / 2 > x), default=None)
    stand = min((it.x - it.wide / 2 - 62 for it in game.near if it.kind == "S" and (it.street == s or both) and it.x - it.wide / 2 - 8 > x), default=None)
    if both:
        k = next((k for k in range(n, n + 3) if k < len(game.rows) and game.rows[k][2 + k % 2] in "wm" and k * CELL > x - 10), None)
        if k is not None:
            jumps(me, k, (k * CELL + 8 - x) / 300)
        return
    if wall is not None and wall - x < 210 and not (edge is not None and edge < wall):
        other = min((abs(it.x - wall) for it in game.near if it.kind == "S" and it.street != s), default=999)
        trades(me, game, ("wall", round(wall)), (wall - x - (60 if other < 200 else 26)) / RUN if game.vx > 60 else None)
    elif stand is not None and stand - x < 200:
        jumps(me, round(stand), (stand - x) / RUN if game.vx > 60 else None)
    elif edge is not None and edge - x < 200:
        wide = next((k for k in range(1, 5) if game.road(s, edge + k * CELL + 5)), 9) if game.ground == "road" else 9
        if game.road(1 - s, edge + 30) and wide > 1:
            trades(me, game, ("edge", round(edge)), (edge - x - 18) / RUN if game.vx > 60 else None)
        else:
            jumps(me, round(edge), (edge - x - 14) / RUN if game.vx > 60 or game.by == "mouse" else None)
    else:                                              # nothing in the way, so he looks where more stamps hang
        care = {"slow": 0.5, "normal": 0.8, "good": 1}[me.name]
        for k in range(n + 1, n + 3):
            if k + 1 < len(game.rows):
                if game.rows[k][2 + s] in "n/" and me.knows(("sees", k), care):
                    return jumps(me, k, ((k + (1 if game.rows[k][2 + s] == "/" else 0.5)) * CELL - 84 - x) / RUN)
        mine, hers = [sum(1 for it in game.stamps if it.street == t and 30 < it.x - x < 200) for t in (s, 1 - s)]
        if hers > mine + 1 and all(game.road(1 - s, x + f) for f in (20, 80, 140)) and me.knows(("turn", n), care * 0.7):
            trades(me, game, ("stamps", n // 3))


def rides(me, game):
    ahead = [it for it in game.near if it.does == "stops" and not it.done]
    if ahead:
        it = min(ahead, key=lambda i: i.x)
        left = (it.x - game.x - 64) / max(120, game.fast)
        if it.street == game.there and left < 1.1:
            return trades(me, game, ("stops", me._name(it)), left - 0.3)
    high = [i for i in game.stamps if i.street == game.there and i.z > 100 and 0 < i.x - game.x < 220]
    if high and me.knows(("up", me._name(high[0])), 0.7):
        jumps(me, ("deck", me._name(high[0])), (high[0].x - game.x - 60) / max(120, game.fast))


# ---- the paper plate: he goes from one to the next, and always under what leans

def plate(me, game):
    if game.over_now:
        return
    seen = getattr(me, "seen", [])
    seen.append((game.time, game.lean, game.slip, game.v))
    late = game.time - {"slow": 0.3, "normal": 0.2, "good": 0.14}[me.name]
    while len(seen) > 2 and seen[1][0] <= late:
        seen.pop(0)
    me.seen = seen
    lean, slip, v = seen[0][1:]
    n = len(game.pile)
    goal = min((g for g in game.givers if g.food and g.spot > game.x - 130), key=lambda g: g.spot, default=None)
    if game.back_to and me.knows(("goes back", me._name(game.back_to)), 0.9):
        goal = game.back_to                            # the key beside him says "Go back"
        to = goal.spot
    else:
        to = goal.spot if goal and me.knows(("takes", me._name(goal)), 0.92) else game.x + 90
    if game.coming:
        to = min((g.spot for g in game.givers), key=lambda x: abs(x - game.x))
    # he walks to the light and stops there. When the pile leans too far he walks to where it leans until it stands again
    far, calm = to - game.x, {"slow": 25, "normal": 19, "good": 13}[me.name]
    rest = far - v * 0.22                              # he lets go of the key a bit before he's there
    go = 0 if abs(rest) < 14 else 1 if rest > 0 else -1
    soon = lean + slip * 0.25
    if n > 5 and (abs(soon) > calm or me.__dict__.get("saves") and abs(soon) > 7):
        me.saves, go = True, 1 if soon > 0 else -1
    else:
        me.saves = False
    if me.__dict__.get("went", (0, -9))[0] != go and game.time - me.__dict__.get("went", (0, -9))[1] < 0.1 * me.slow:
        go = me.went[0]                                # nobody changes his mind that fast
    elif me.__dict__.get("went", (9, 0))[0] != go:
        me.went = go, game.time
    string = game.string
    me.low = n > 1 and -52 < string.x - 26 - game.x < 40 and not string.hit and string.x + 34 > game.x
    if game.gull and not game.gull.gone and game.gull.picture == "gull-standing" and me.thinks("the gull", 0.4):
        hop(me, "gull")
    if game.part == "stage_boat" and n > 5 and game.z <= 0:
        left = 1.1 - game.time % 1.1
        hop(me, ("beat", int(game.time / 1.1)), left - 0.16)
    if me.clicks:
        me.aim(to if abs(far) < 130 and not me.saves else game.x + 62 * go, 292 if me.low else 200)
    elif go:
        me.hold("right" if go > 0 else "left", "walks")
    if me.low and not me.clicks:
        me.hold("down", "ducks")
    b = game.here(game.x)
    if b and not game.sails_on and go > 0.2 and game.x > b.right - 22 and not game.here(b.right + 30):
        hop(me, ("over", b.name, b.left, int(game.time / 1.5)), None)


def hop(me, what, into=None):
    if me.clicks:
        clicks(me, what, into)
    else:
        me.press("space", what, into=into)


def clamp(v, low, high):
    return max(low, min(high, v))
