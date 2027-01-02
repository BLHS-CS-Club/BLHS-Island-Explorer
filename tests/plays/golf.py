"""How somebody plays golf."""
import math
import random


def plays(me, game):
    return {1: nine, 2: the_range, 3: boat, 4: putt}[game.level](me, game)


def boat(me, game):
    """Year 3 has a file of its own."""
    from tests.plays.golf_boat import boat as rows
    return rows(me, game)


def nine(me, game):
    """He looks at the dots, pulls back about that far, and presses when the ball is over the hole."""
    if game.fall:
        one = game.bells.get(game.i - 1) if game.state == "tree" else None
        if one and "at" in one and not game.made and game.tip.text:             # the key hangs next to the bell
            now_or(me, game, "bell %d" % game.i, (one["at"] - game.fx) / (game.fast or 1) / game.gentle, 24 / abs(game.fast or 1))
        return
    if game.state == "fly":
        f = game.flight
        if f.rolls or f.heavy or f.held or f.over or not game.tip.text:                     # the key hangs over the hole
            return
        key = "drop %d %d" % (game.n, game.tries)
        if getattr(me, "seen", None) != key:
            me.seen, me.fine = key, goes_in(f)
        if not me.fine and abs(f.vx) > 1:
            now_or(me, game, key, comes(game, f), 0.3)
        return
    if game.state != "aim" or game.early:
        return
    key = "hit %d %d %d" % (game.n, game.tries, len(game.card))
    if not me.thinks(key, 0.55):
        return
    if getattr(me, "guessed", None) != key:
        a, p = {"slow": (8, 0.13), "normal": (4.5, 0.07), "good": (2.2, 0.035)}[me.name]
        me.guessed, me.guess = key, (random.gauss(0, a), 1 + random.gauss(0, p))
    steep, much = game.good_hit()
    steep, much = max(3, steep + me.guess[0]), min(1, max(0.05, much * me.guess[1]))
    if me.clicks:
        if game.hand is None:
            me.aim(320, 150)                            # anywhere is fine, he only needs some room to pull
            if abs(me.hand[0] - 320) + abs(me.hand[1] - 150) < 90:
                me.hold("mouse", key)
        else:
            x = game.hand[0] - game.side * math.cos(math.radians(steep)) * 110 * much
            y = game.hand[1] + math.sin(math.radians(steep)) * 110 * much
            me.aim(x, y)
            me.hold("mouse", key, till=-1 if me.thinks(key + "x", 0.75) else None)
        return
    off = steep - game.turn
    if abs(off) > 18 and not game.filled and not game.putting():
        me.hold("up" if off > 0 else "down", key + "turn", till=0.28 + (abs(off) - 14) / 32)
    elif abs(off) > {"slow": 6, "normal": 3, "good": 2}[me.name] and not game.filled and not game.putting():
        me.press("up" if off > 0 else "down", key + "tap%d" % round(game.turn))
    else:
        me.hold("space", key, till=much * game.full - game.filled if game.filled else 1)


def now_or(me, game, key, into, early):
    """Presses Space, or clicks somewhere, right at that moment."""
    if into > early + 0.5:
        return
    if me.clicks:
        if getattr(me, "spot", (None,))[0] != key:
            me.spot = key, tuple(me.hand)                # a click counts anywhere, so the mouse stays where it is
        me.click(me.spot[1], key, into=into)
    else:
        me.press("space", key, into=into)


def comes(game, f):
    """How long until the ball is over the hole. On its way down it's slower."""
    from nine import SLOWER
    left, up = (f.cup() - f.x) / f.vx, 0 if f.calm else max(0, -f.vy / 560)
    return left if left < up else up + (left - up) / (SLOWER - 0.06 * game.lost_rounds)


def goes_in(f):
    """Would this one go in without him doing anything?"""
    from flight import Flight
    g = Flight(dict(f.hole), f.x, f.y, f.vx, f.vy, f.clock)          # the browser's python has no copy.copy for this
    for one in ("rolls", "heavy", "over", "skips", "held", "told", "age", "calm", "falls_in"):
        setattr(g, one, getattr(f, one))
    for _ in range(420):
        word = g.step(1 / 60)
        if word == "gull" or word == "sheep":
            return True
        if g.over:
            return word == "in"
    return False


def the_range(me, game):
    """Year 2: he picks something out, puts the ring where it's going to be, and holds as long as it's far away."""
    from range import air, held_for
    if game.part in ("baa", "comes", "end"):
        return
    if game.part == "smash":
        if ring_goes(me, game, game.front.x + game.shines.off[0] if game.shines else 236, "part %d" % len(game.spots)):
            me.mash("mouse" if me.clicks else "space")
        return
    turn = "hit %d" % game.swings
    cart = game.way.at(game.now) if game.cart else None
    if turn != getattr(me, "turn", None):
        # the sign he just hit at is still standing until the ball gets there, so he looks for another one
        me.turn = turn
        me.lead = random.uniform(0.6, 1.3) if me.name == "slow" else random.uniform(0.8, 1.2) if me.name == "normal" else random.uniform(0.9, 1.1)
        up = [b for b in game.boards if b.down <= 0 and b is not getattr(me, "goal", None)]
        me.goal = random.choice(up) if up else None
    if not cart:
        if not me.goal:
            me.turn = None
            return
        x, hold = me.goal.x, held_for(me.goal.yards, game.stay)
    else:
        under = game.part == "umbrella" and game.under_umbrella(game.now) and (me.knows("under", 0.6) or game.tip.text.endswith("Tap"))
        hold = 0.02 if under else held_for(min(205, cart[1] + (22 if game.part == "long" else 0)), game.stay)
        x = max(40, min(540, cart[0] + ((game.light.x if game.light.alpha else cart[0]) - cart[0]) * me.lead))
    if game.fill is None and not ring_goes(me, game, x, turn):
        return
    if game.fill is not None:
        ring_goes(me, game, x, turn + "b")
    me.hold("mouse" if me.clicks else "space", turn, till=hold - (game.fill or 0))


def ring_goes(me, game, x, what):
    """Puts the ring there with the mouse or with the arrows. True once it's close enough."""
    if me.clicks:
        me.aim(x, 200)
        return abs(game.rx - x) < 16
    # when he's close he lets go of the arrow, and the ring does the rest by itself
    off = x - game.rx
    if abs(off) > 44:
        me.hold("right" if off > 0 else "left", "%s %d" % (what, off > 0), till=(abs(off) - 26) / ((240 if game.lost_rounds or game.part in ("aim", "longer") else 360) if abs(off) > 100 else 200))
        return False
    return True


def putt(me, game):
    """He leans the way the light grass goes, a bit late and a bit off, and on the edge he goes from side to side with the count."""
    if game.part == "edge":
        return edge(me, game)
    if not game.rolling:
        return
    much = {"slow": 58, "normal": 32, "good": 14}[me.name]
    if me.now - getattr(me, "read", -9) > 0.4:
        me.read, me.wrongly = me.now, random.gauss(0, much)
    side = game.wanted({"slow": 0.5, "normal": 0.62, "good": 0.66}[me.name], me.wrongly)
    if me.clicks:
        me.aim(game.ball.x + 62 * side, 200)
    elif side:
        me.hold("right" if side > 0 else "left")


def edge(me, game):
    """From side to side with the count, always to the sign that's bright right now."""
    side = "left" if game.went > 0 else "right"
    if not game.keys[side == "right"].now:
        return
    if me.clicks:
        me.aim(190 if side == "left" else 450, 200)
    else:
        me.press(side, "edge %d" % len(game.used))
