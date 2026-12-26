"""How somebody runs cross country, a different way every year. tools/people.py says what me can do."""


import random
import sys

from tests.plays.cross_country_five import five
from tests.plays.cross_country_shoe import shoe


def plays(me, game):
    (shoe, mud, five, state)[game.level - 1](me, game)


# ---- year 2, he slides down and lets go

def mud(me, game):
    him, key = game.thor, "mouse" if me.clicks else "space"
    if me.clicks:
        me.aim(320, 150)
    if game.waits or game.part == "edge":
        return me.hold(key, "slide")
    if game.part == "tent":                            # the next tent, some are up in the air and some stand in a valley
        ahead = [t for t in game.tents if t.hit < 0 and him.x + 20 < t.x < him.x + 420]
        if ahead and game.y + game.vy * me.sees < min(ahead, key=lambda t: t.x).at - 44:
            me.hold(key, "down")
        return
    if game.part not in ("rain", "wave"):
        return
    ahead = me.sees * 0.9 + 0.05                       # he's used to it, so he does it a bit early
    x = him.x + game.vx * ahead
    s = game.slope(x)
    want = s > -0.2 and not (s < 0 and game.slope(x + 20) < s)          # down the hill and through the valley, and let go on the way up
    if game.flies:
        def lands(when):                               # where he comes down when he holds it from then on
            y, vy, t = game.y, game.vy, 0
            while t < 2.6 and y < game.ground(him.x + game.vx * t):
                t += 0.05
                vy += (380 if t < when else 3400) * 0.05
                y += vy * 0.05
            return him.x + game.vx * t
        here, there = game.hill_at(him.x)[0], lands(9)
        now = lands(ahead)
        if game.hill_at(now)[0] == here and game.hill_at(there)[0] != here and game.slope(there) > 0.2:
            want = False                               # by itself he gets over the whole valley
        else:
            want = game.slope(now) > 0.16 and not game.slope(there) > 0.25
    if any(abs(p.x - x) < 90 for p in game.puddles) and not game.flies:
        want = True
    if want:
        me.hold(key, "slide")


# ---- year 4, he runs from flag to flag

def room(me, n):
    """How close to that flag he thinks he can get."""
    if n not in me.rooms:
        close, off, slips = {"slow": (19, 9, 0.12), "normal": (14, 6, 0.06), "good": (9, 4, 0.02)}[me.name]
        me.rooms[n] = close + random.uniform(-off, off) + (random.choice((-1, 1)) * random.uniform(12, 28) if random.random() < slips else 0)
    return me.rooms[n]


def past(me, game, y):
    """Where he wants to go, and around the golf cart when he sees it."""
    cart = game.cart
    if cart and -60 < cart.x - game.thor.x < {"slow": 150, "normal": 200, "good": 250}[me.name] and abs(y - cart.lane) < 26:
        return cart.lane + (26 if cart.lane < game.trail.middle(cart.x) + 3 else -26)          # where there's more room
    return y


def state(me, game):
    him, flags, n = game.thor, game.trail.flags, game.next_flag
    me.rooms = getattr(me, "rooms", {})
    went, me.saw = game.camera - getattr(me, "saw", game.camera), game.camera
    me.hand = me.hand[0] + went, me.hand[1]            # the mouse lies still on the glass, and the place goes by under it
    if not game.runs or game.stands > 0:
        return
    if him.x > 30840 - 260 and not game.leans:
        me.press("space", "line", into=(30840 - him.x) / max(100, game.speed) - 0.16)
    if n >= len(flags):
        return
    if me.clicks:
        return me.aim(him.x + 60, past(me, game, game.line_at(him.x + 30 + game.speed * 0.14, room(me, n))))
    # with the keys he follows the line in his head, always a bit late, and he taps when it's nearly right
    late, me._busy = me.sees * 0.4, True               # there's always something to steer
    me.eyes = getattr(me, "eyes", [])
    me.eyes.append((me.now, past(me, game, game.line_at(him.x + game.speed * (late + 0.1), room(me, n))) - him.y - game.vy * 0.1))
    while len(me.eyes) > 1 and me.eyes[1][0] <= me.now - late:
        me.eyes.pop(0)
    off = me.eyes[0][1]
    if abs(off) > {"slow": 9, "normal": 6, "good": 4}[me.name]:
        me.down["down" if off > 0 else "up"] = me.now + 0.03
