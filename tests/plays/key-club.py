"""How somebody plays Key Club who's seeing it for the first time."""
import random

from tests.plays.key_club_hours import hours       # noqa: F401, year 4


def plays(me, game):
    globals()[type(game).__name__.lower()](me, game)


def soak(me, game):
    """Looks for the shadow that's darkest and gets out of its way, or over it, or under it."""
    t = game.thor
    if game.part == "tub":
        if game.wants and me.thinks(("rope", game.wants), 0.4):
            far = game.rope.x - t.x if game.wants == "up" else 0
            if me.clicks:
                me.click(game.pulls(), game.wants)
            elif abs(far) > 80:
                me.hold("right" if far > 0 else "left", "to the rope")
            else:
                me.press(game.wants, game.wants)
        return
    if game.state != "free":
        return
    # the key over his head already says what to do while the balloon is still far away
    soon = 2.6 if game.tip.text else 1.35
    coming = [s for s in game.shots if s.lands - game.time < soon and me.thinks((id(s), s.turned), 0.1)]
    if not coming:
        if me.clicks:
            me.aim(t.x, 170)
        else:
            steps_aside(me, t)
        return
    first = min(coming, key=lambda s: s.lands)
    wave = [s for s in coming if s.lands - first.lands < 0.34]
    left = first.lands - game.time
    solid = [s.x for s in wave if s.high == 37 or s.kind == "rain"]
    lows = [s for s in wave if s.high == 12 and s.kind == "wall" and abs(s.x - t.x) < 36]
    highs = [s for s in wave if s.high == 59 and abs(s.x - t.x) < 36]
    to = t.x
    if any(abs(x - t.x) < 34 for x in solid):
        # somebody slow runs a bit farther to be sure
        room = {"slow": 58, "normal": 42, "good": 34}[me.name]
        away = [(min(abs(x - s) for s in solid), x) for x in range(188, 453, 6)]
        room = min(room, max(away)[0])
        to = min([x for far, x in away if far >= room], key=lambda x: abs(x - t.x))
    if me.clicks:
        if highs and left < 0.55:
            return me.aim(t.x, 272)
        if lows:
            return me.click((round(t.x / 30) * 30, 170), ("over", id(lows[0])), into=lows[0].lands - game.time - 0.28)
        return me.aim(to, 170)
    if highs and left < (1.0 if "lide" in game.tip.text else 0.55):
        return me.hold("down", ("under", id(highs[0])))
    if lows:
        me.press("up", ("over", id(lows[0])), into=None if lows[0].shows and left < 0.4 else lows[0].lands - game.time - 0.28)
    if abs(to - t.x) > 5:
        me.goal = to, 1 if to > t.x else -1, ("away", id(first), first.turned)
    steps_aside(me, t)


def steps_aside(me, t):
    """He knows how far he wants to go, and lets go of the key when he's nearly there."""
    if getattr(me, "goal", None):
        to, way, what = me.goal
        till = (to - t.x) * way / 235 - 0.09
        if till < -0.35 or me.hold("right" if way > 0 else "left", what, till=till) is False and till < -0.05:
            me.goal = None


def doors(me, game):
    """Goes to the doors with a light on, follows the cans up the hill, and swings into what they throw on the way down."""
    if game.phase == "down":
        best = None
        for can in game.cans:
            soon = max(0, can.up) / can.pull
            top = can.h + max(0, can.up) * soon / 2
            if can.state == "air" and top < game.ph + 74 and (best is None or top > best):
                best, me.to = top, can.x + can.off * soon
        runs(me, game, getattr(me, "to", 320), 20)
        return
    if game.phase == "top":
        me.press("up", "top")
    if game.phase != "climb":
        return
    here = game.ground
    if here is None:
        if not game.flown:
            runs(me, game, getattr(me, "to", game.px), 8)
        return
    row = here.row
    if not me.thinks(row, 0.25):
        return
    if not hasattr(me, "skips"):
        me.skips = {}
    want = {"slow": 0.6, "normal": 0.85, "good": 0.97}[me.name]
    lit = [d for d in row.doors if d.state == "lit" and not d.coat and me.skips.setdefault(d, random.random() < want)]
    if game.bag_has > game.full and row.n not in (0, 1, 2, 5, 6, 9, 10):
        lit = [d for d in lit if abs(d.x - game.px) < 90]
    lying = [c for c in game.cans if c.state == "lies" and c.kind == "can" and abs(c.h - game.ph) < 20 and here.a <= c.x <= here.b]
    up = False
    if lying and me.name != "slow":
        to = min(lying, key=lambda c: abs(c.x - game.px)).x
    elif lit:
        to = min(lit, key=lambda d: abs(d.x - game.px)).x
    elif row.road:
        to = game.truck.x + 52
        up = abs(to - game.px) < 60 and game.truck.stands
    elif row.n < 16:
        above = [p for p in game.rows[row.n + 1].porches if not p.kind]
        spots = [min(max(game.px, p.a + 24, 24), p.b - 24, 616) for p in above]
        to = min(spots, key=lambda s: abs(s - game.px))
        leap = min(max(to, here.a + 26), here.b - 26)          # from the edge when the next one isn't right above him
        if abs(leap - game.px) > 12:
            me.to = to
            runs(me, game, leap, 10, abs(to - leap) > 12 and abs(leap - game.px) < 40)
            return
        up = True
    else:
        to = game.px
    way = 1 if to > game.px else -1
    purple = [d for d in row.doors if d.state == "candy" and 0 < (d.x - game.px) * way < 74 and (to - d.x) * way > 0]
    if purple and me.knows("purple", 0.7):
        up = True
    me.to = to
    runs(me, game, to, 10, up)


def runs(me, game, to, near, up=False):
    """Toward a spot, with the keys or with the mouse held down."""
    feet = game.high(game.ph)
    if me.clicks:
        if up or abs(to - game.px) > near:
            me.aim(to, max(4, feet - 120) if up else feet - 40)
            me.hold("mouse")
        return
    if abs(to - game.px) > near:
        me.hold("right" if to > game.px else "left")
    since = game.time - game.asked
    again = up and game.ground and since > 0.6                  # a real key only counts again after he has let go of it
    if again:
        me.press("up", (game.ground.row.n, int(game.time * 1.6)))
    if again or since < 0.42:
        me.hold("up", "high", till=0.4)


def hunger(me, game):
    """Year 3. Away from the hand first, then into a mouth that's open, then to the next can. Later over the pumpkins, and then the bag."""
    him, here = game.thor, game.stage
    if here in ("wakes", "eats"):
        if game.busy:
            return
        shadow = min(game.hands, key=lambda h: abs(h.x - him.x)) if game.hands else None
        if shadow and abs(shadow.x - him.x) < 66 and me.thinks(shadow, .1):
            return hunger_goes(me, game, him.x + (80 if him.x >= shadow.x and him.x < 520 or him.x < 130 else -80), "away")
        if game.sucks and him.x > 300:
            return hunger_goes(me, game, 120, "wind")
        wide = [f for f in game.faces if f.open]
        if game.aiming is not None and not me.clicks:
            # the arc goes up and down, and he holds on until it's in a mouth that's open
            if not game.aims_at[0]:
                me.saw_it = game.time
            return me.hold("space", (game.throws, "throw"), till=getattr(me, "saw_it", 0) + .15 - game.time)
        if wide and (len(game.stack) > (1 if me.name == "slow" else 2) or game.stack and not any(c.state == "lies" for c in game.cans)):
            face = max(wide, key=lambda f: f.i) if game.sucks else wide[0]
            if me.clicks:
                return me.click((face.home, face.deep + 18), (game.throws, "throw"))
            return me.hold("space", (game.throws, "throw"))
        near = [c for c in game.cans if c.state in ("lies", "falls") and c.goal < 600 and not (shadow and abs(c.goal - shadow.x) < 60)]
        if near and len(game.stack) < 8:
            can = min(near, key=lambda c: abs(c.x if c.state == "lies" else c.goal - him.x) + (0 if c.state == "lies" else 30))
            hunger_goes(me, game, can.x if can.state == "lies" else can.goal, "can")
    elif here == "climbs":
        for it in game.rolls_:
            far = it.far - game.far_up
            if it.what != "can" and not it.hit and 0 < far < 330:
                into = (far - 92) / (it.fast_ + 135)
                return me.click((400, 120), it, into=into) if me.clicks else me.press("up", it, into=into)
    elif here in ("flies", "bites"):
        if here == "bites" and me.thinks("open wide", .5):
            return me.click((200, 150), "let go") if me.clicks else me.press("space", "let go")
        if game.flying:
            can = max(game.flying, key=lambda c: c.speed_)
            if me.clicks:
                return me.aim(can.x, 170)
            if abs(can.x - game.fly_x) > 24:
                me.hold("right" if can.x > game.fly_x else "left", "air")


def hunger_goes(me, game, x, why):
    if me.clicks:
        return me.aim(max(50, min(600, x)), 282)
    far = x - game.thor.x
    held = next((k for k in ("left", "right") if me.down.get(k, 0) > me.now and ("hold", k, "hunger") in me._wants), None)
    if held or abs(far) > 12:
        key = held or ("right" if far > 0 else "left")
        me.hold(key, "hunger", till=(far if key == "right" else -far) / 245)
