"""How somebody plays flag football. tools/people.py says what me can do."""
import random


def plays(me, game):
    (first_game, who_has_it, long_ball, signals)[game.level - 1](me, game)


def keeps(me, name):
    """Something he remembers for the whole round."""
    if not hasattr(me, name):
        setattr(me, name, {})
    return getattr(me, name)


def clamp(x, low, high):
    return max(low, min(high, x))


def spin(me, game, what, into=None):
    """Space, or a click wherever the mouse is right now."""
    if me.clicks:
        me.hold("mouse", what, into=into, till=-1 if into is None else into + 0.1)
    else:
        me.press("space", what, into=into)


def turn(me, game, way, what, into=None):
    """Runs to one side for a moment."""
    if me.clicks:
        # it takes him a moment to get the mouse going, and he knows that
        late = keeps(me, "late").setdefault(what, random.uniform(-me.off, me.off))
        if into is None or into < me.sees + 0.05 + late:
            me.goes_to = clamp(game.thor.x + way * 130, 40, 600) if getattr(me, "goes_for", None) != what else me.goes_to
            me.goes_for = what
            me.aim(me.goes_to, 220)
    else:
        me.hold("right" if way > 0 else "left", what, into=into, till=None if into is None else into + 0.45)


def run_to(me, game, side, near=0.9):
    """Runs to a place between the sidelines, with the arrow keys or with the mouse."""
    far = side - game.thor.side
    if me.clicks:
        return me.aim(320 + side * 18, 220)
    held = next((k for k in ("left", "right") if me.down.get(k, 0) > me.now and ("hold", k, "there") in me._wants), None)
    if held or abs(far) > near:
        key = held or ("right" if far > 0 else "left")
        # he slides on for a moment after he lets go
        me.hold(key, "there", till=(far if key == "right" else -far) / 9 - 0.07)


def first_game(me, game):
    thor, field = game.thor, game.field
    ahead = sorted((g for g in game.girls if (g.does in ("runs", "jumps") or hasattr(g, "post") and g.does == "waits") and g.up > field.up + 0.3), key=lambda g: g.up)
    if not game.live:
        return
    if not ahead:
        # nobody's left between him and the end zone
        return me.thinks(("the end zone", game.touchdowns), 9)
    girl = ahead[0]
    # he still speeds up in the first moment
    left = (girl.up - field.up) / (max(game.pace, thor.fast) + girl.fast) + max(0, game.pace - thor.fast) * 0.02
    if game.hint:
        return spin(me, game, "lesson") if game.hint.key == "space" else turn(me, game, 1 if game.hint.key == "right" else -1, "lesson")
    # the key that hangs beside him, once it's there
    shown = game.tip.text[1:].partition("]")[0] if game.tip else ""
    if left > 1.3 and not shown:
        me.thinks(("who's coming", me._name(girl)), 9)
        return
    if hasattr(girl, "post"):
        # she guards one spot, so he runs for the middle of the closest gap
        row = sorted(g.post for g in game.girls if hasattr(g, "post") and abs(g.up - girl.up) < 1)
        gaps = [(a + b) / 2 for a, b in zip(row, row[1:])] + ([-13, 13] if len(row) == 3 else [])
        return run_to(me, game, min(gaps, key=lambda gap: abs(gap - thor.side)))
    if not girl.alone:
        if not thor.spins and (shown == "space" or not game.guides):
            spin(me, game, ("spin", me._name(girl)), left - (0.5 if game.guides else 0.26))
        return
    # the arrow says when she has made up her mind and which way he should turn
    if shown in ("left", "right"):
        turn(me, game, 1 if shown == "right" else -1, ("cut", me._name(girl)))
    if game.guides:
        return
    # in the third year no key hangs there. He waits until she's close, and then he turns back, or goes to the side with more room
    ways = keeps(me, "turns_to")
    if left > 0.55 or me._name(girl) not in ways:
        ways[me._name(girl)] = (-1 if thor.was > 0 else 1) if abs(thor.was) > 2 and abs(thor.side) < 13 else -1 if thor.side > 0 else 1
    turn(me, game, ways[me._name(girl)], ("cut", me._name(girl)), left - 0.42)


# how often each of them loses sight of the ball when two girls cross, against the C team, JV and varsity
LOSES = {"slow": (0.12, 0.34, 0.42, 0.42), "normal": (0.03, 0.18, 0.26, 0.26), "good": (0.01, 0.07, 0.11, 0.11)}


def who_has_it(me, game):
    """He stays in front of whoever he thinks has the ball, and goes for her flag when she's right there."""
    thor = game.thor
    if not game.has or game.got:
        return
    if game.mesh:
        # two of them run past each other, and he looks which one comes out with it
        me.pair, me.sure = game.mesh[:2], False
    elif game.flight:
        me.thinks_she, me.sure = game.flight[1], True
    elif not game.hides:
        me.thinks_she, me.sure = game.has, True
    elif game.snake:
        # nobody knows, so he stays in front of the first one
        me.thinks_she, me.sure = min(game.wave, key=game.close), True
    elif not getattr(me, "sure", True):
        other = me.pair[0] if game.has is me.pair[1] else me.pair[1]
        me.thinks_she, me.sure = other if random.random() < LOSES[me.name][game.team] else game.has, True
    her = getattr(me, "thinks_she", None)
    if her not in game.wave:
        return
    near, far = game.close(her), her.side - thor.side
    if me.clicks:
        if near > 7:
            me.aim(her.x, her.y - 40 * her.scale)
        else:
            me.aim(320 + her.side * 18 * game.field.size(thor.deep), 235)
    elif near > 7 or abs(far) > 1.2:
        run_to(me, game, her.side, 1.4)
    if game.comes and near < 4.5 and abs(far) < 4 and thor.free:
        spin(me, game, ("flag", id(her)), (near - 2) / max(2.5, her.fast))

def long_ball(me, game):
    """He runs to the ring and jumps when the two rings meet, and then he runs like in the first year."""
    air = game.air
    if not air:
        return first_game(me, game)
    left = air["of"] - air["gone"]
    if game.does_now:
        return
    # with some wind he runs to where the ring will be, and with the sun in his eyes he only has the shadow
    ring = air["side"] + air["wind"] * min(left, 0.6) if game.mark.points else game.lies
    if me.thinks(("the ball", air["start"], id(air)), 0.6):
        run_to(me, game, ring)
    if game.hint:
        if game.hint.key == "space":
            spin(me, game, "lesson")
    elif left < 1 and abs(ring - game.thor.side) < 6:
        if me.clicks:
            me.hold("mouse", ("jump", id(air)), into=left - 0.36, till=left)
        else:
            me.press("space", ("jump", id(air)), into=left - 0.36)


# how often each of them forgets or mixes up one of her signs, and how often he doesn't get one while he does it with her
FORGETS = {"slow": 0.14, "normal": 0.05, "good": 0.015}
SLEEPS = {"slow": 0.3, "normal": 0.12, "good": 0.03}


def goes(me, game, sign, far):
    """To the side where that sign says."""
    if me.clicks:
        # the field is a bit further right in that stadium
        me.aim(400 + (-far if sign == "left" else far) * 18, 220)
    else:
        run_to(me, game, -far if sign == "left" else far)


def with_her(me, game):
    """The whole line does what she shows, and he does it too."""
    which, sign = ("does it", game.shown_all), game.shown
    misses = keeps(me, "misses")
    if which not in misses:
        misses[which] = random.random() < SLEEPS[me.name]
    if game.hint:
        misses[which] = False
    if sign not in ("left", "right", "spin") or misses[which] or not me.thinks(which, 0.3):
        return
    if sign == "spin":
        spin(me, game, which)
    else:
        goes(me, game, sign, 2.6)


def signals(me, game):
    """He does what she shows, remembers it, and does one after the other when he runs."""
    if game.dancing:
        return with_her(me, game)
    if not game.live:
        return
    if not game.rows_left:
        return me.thinks(("the end zone", game.touchdowns), 9)
    up, girls, sign = game.rows_left[0]
    left = (up - game.field.up) / 6.6
    known = keeps(me, "known")
    row = me._name(girls[0])
    if row not in known:
        # the screen or the key over his head says it
        known[row] = sign if game.now or game.helps and game.part != "dark" or game.again or random.random() >= FORGETS[me.name] else random.choice([s for s in ("left", "right", "spin") if s != sign])
    sign = known[row]
    if (game.now or game.again) and not me.thinks(("sees", row), 0.25):
        return
    if sign == "spin":
        if game.waited:
            spin(me, game, ("lesson", row))
        elif left < 1 and not game.thor.spins:
            spin(me, game, ("spin", row), left - 0.22)
        else:
            me.thinks(("waits for them", row), 9)
        return
    goes(me, game, sign, 4)
    me.thinks(("runs there", row), 9)
