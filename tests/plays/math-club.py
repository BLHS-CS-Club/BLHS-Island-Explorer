"""How somebody plays the four Math Club games. tools/people.py says what me can do."""
import itertools
import math
import random

from minigame import clamp


def plays(me, game):
    (hill, break_down, ship, knowdown)[game.level - 1](me, game)


def between(spots, x):
    """How high the way through these spots is at x."""
    before = [s for s in spots if s[0] <= x]
    after = [s for s in spots if s[0] > x]
    if not before or not after:
        return (before[-1:] or after[:1] or [(0, None)])[0][1]
    (x0, y0), (x1, y1) = before[-1], after[0]
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


# ---- year 1

def hill(me, game):
    """The chalk goes from dot to dot, and over a wet place it goes to where Thor is going to come down."""
    chalk, speed = game.chalk, max(game.ride.speed, 100)
    spots = sorted([(d.x, d.y) for one in game.graphs for d in one.dots] + [(m.x, m.y + 6) for m in game.path if m.x > chalk.x])
    if not spots:
        return
    if me.clicks:
        # nobody holds the mouse still, so he's a little off somewhere else at every dot
        me.offs = getattr(me, "offs", {})
        n = int(chalk.x / 40)
        off = me.offs.setdefault(n, random.gauss(0, 1.5 * me.shaky))
        me.aim(chalk.x, between(spots, chalk.x + 34 - speed * me.sees * 0.2) + off)
        return
    # with the keys he holds the way the dots go. he sees the next turn coming, and when he's off he goes back to them
    ahead, off = chalk.x + speed * me.sees, between(spots, chalk.x + 30) - chalk.y
    way = off if abs(off) > 14 else between(spots, ahead + 24) - between(spots, ahead)
    if abs(way) > 4:
        me.hold("down" if way > 0 else "up", "chalk")


# ---- year 2

HARD = 9, 15, 21, 27, 39, 51, 57, 87, 91               # these look like primes


def break_down(me, game):
    """He looks a second ahead: over a number that breaks he wants to come down from above, and into a prime he runs."""
    him, around = game.runner, tuple(s.n for s in game.stones)
    if him.down <= 0 and (me.now >= getattr(me, "again", 0) or around != me.around):
        me.again, me.around = me.now + 0.35, around
        me.to, up = (finale if game.crown else ahead)(me, game)
        me.up = None if up is None else me.now + up
    if me.clicks:
        me.aim(me.to, 200)
    elif abs(me.to - him.x) > 14:
        me.hold("right" if me.to > him.x else "left", "run")
    if me.up is not None:
        me.jumps = getattr(me, "jumps", 0)
        me.hold("mouse" if me.clicks else "space", me.jumps, into=me.up - me.now, till=me.up + 0.45 - me.now)
        if not him.ground:
            me.jumps, me.up = me.jumps + 1, None


def is_prime(me, game, stone):
    """What he thinks it is. When it's gold he sees it, and else he's wrong every now and then."""
    if game.asleep or stone.n in game.shown or stone.known or "gold" in stone.ball.picture:
        return stone.prime
    me.thinks_so = getattr(me, "thinks_so", {})
    if stone.n not in me.thinks_so:
        odds = {"slow": 0.86, "normal": 0.92, "good": 0.97}[me.name]
        me.thinks_so[stone.n] = random.random() < (odds - 0.15 if stone.n in HARD else odds)
    return stone.prime == me.thinks_so[stone.n]


def twin(one, *values):
    """The same stone or runner once more, to see what's going to happen."""
    new = type(one)(*values)
    for name in ("calm", "cruise", "age", "y", "vx", "vy", "ground", "down", "safe", "late", "flung", "floor"):
        if hasattr(one, name):
            setattr(new, name, getattr(one, name))
    return new


def ahead(me, game):
    """What gets him the most: where he runs to, and in how many seconds he jumps."""
    him, tracks = game.runner, []
    for stone in game.stones:
        ghost = twin(stone, stone.n, stone.x, stone.y, stone.vx, stone.vy)
        ghost.gold = "gold" in stone.ball.picture
        tracks.append((ghost, [], is_prime(me, game, stone)))
    for _ in range(39):
        # he sees how they are going to bump into each other
        __import__("stones").push_apart([ghost for ghost, _, _ in tracks], 1 / 30)
        for ghost, track, _ in tracks:
            ghost.step(1 / 30)
            track.append((ghost.x, ghost.y, ghost.age))
    best, clumsy = None, me.off * 2
    was = getattr(me, "to", him.x)
    for far in (None, -500, -160, -90, -40, 0, 40, 90, 160, 500):
        to = was if far is None else min(max(him.x + far, 26), 614)
        for up in (None, 0.15, 0.3, 0.45, 0.6, 0.8) if him.ground else (None,):
            worth = tries(me, twin(him, him.x), tracks, was, to, up) + random.uniform(-clumsy, clumsy)
            if best is None or worth > best[0]:
                best = worth, to, up
    return best[1:]


def finale(me, game):
    """Up onto the head from beside it, and over the waves."""
    him = game.runner
    far, side = abs(him.x - 320), 1 if him.x > 320 else -1
    if game.steady:
        if him.ground and him.floor < 200:
            return 320 + 20 * side, 0.1 if "jump" in game.task else None
        return 320 + 20 * side if far < 200 else 320 + 170 * side, 0.1 if 130 < far < 195 else None
    small = [s for s in game.stones if s.age > 0.6]
    near = [w for w in game.waves if w[0] == side and 0 < far - w[1] < 150]
    if near:
        return him.x, max((far - near[0][1]) / 240 - 0.2, 0)
    if small and game.waves:
        return small[0].x, None
    if far > 200:
        return 320 + 160 * side, None
    return 320 + 60 * side, 0.1 if him.ground else None


def tries(me, him, tracks, was, to, up):
    """What he touches first when he does it like that. It takes him a moment to turn round."""
    for n in range(39):
        t = n / 30
        if up is not None and up <= t < up + 1 / 30:
            him.jump()
        far = (was if t < me.sees else to) - him.x
        him.step(1 / 30, (far > 0) - (far < 0) if abs(far) > 14 else 0, True)
        for ghost, track, whole in tracks:
            ghost.x, ghost.y, age = track[n]
            how = him.meets(ghost) if age > 0.25 else None
            if how == "beside" and not (whole and (him.runs_to(ghost) or ghost.gold)) and not him.runs_into(ghost):
                return -1 - t
            if how:
                return (3 if (how == "beside") == whole else -4) - t
    return -min([abs(him.x - ghost.x) for ghost, _, _ in tracks] or [0]) / 400


# ---- year 3

def ship(me, game):
    """He swings the crane over the mark where the crate fits, and lets go when it comes by there."""
    if game.part == "storm":
        return storm(me, game)
    crate = game.load
    if not crate or crate.does != "hangs":
        me.mark = None
        return
    if not me.thinks(crate, 0.35):
        return
    if getattr(me, "mark", None) is None:
        mark = game.answer(crate.n)
        if game.shows_mark:
            mark = game.shows_mark
        elif mark is None:
            mark = (1 if game.more < 0 else -1) * (1 if abs(game.more) < 9 else 2)
        elif random.random() > {"slow": 0.55, "normal": 0.8, "good": 0.95}[me.name]:
            # the next mark over, but never the mast and never past the end of the ship
            mark = random.choice([m for m in (mark - 1, mark + 1) if 0 < abs(m) < 6])
        me.mark = mark
    goal = game.on_ship(me.mark * 40, game.stands(me.mark))[0]
    far, calm = goal - game.under[0], abs(game.speed) + abs(game.swings)
    move = getattr(me, "move", None)
    if move:
        # he lets go when he thinks it's far enough, and then he looks where it hangs
        if me.hold(move[0], move, till=move[1] - me.now) or me.now < move[1] + 0.15:
            return
        me.move = None
    if abs(far) < {"slow": 14, "normal": 11, "good": 9}[me.name] and calm < {"slow": 40, "normal": 60, "good": 90}[me.name]:
        if me.clicks:
            me.click((320 + 40 * me.mark, 160), crate)
        else:
            me.press("space", crate)
    elif me.clicks:
        # his hand is never exactly there, so he moves it over by what's missing
        me.aim(me.hand[0] + clamp(goal - game.crane, -260, 260) if game.mouse and calm < 25 else goal, 160)
    elif game.rests != me.mark:
        # one tap is one mark, and when it's more than one he holds the key
        far = me.mark - game.rests
        marks = abs(far) - (me.mark * game.rests < 0)
        me.move = "right" if far > 0 else "left", me.now + me.sees + (0.1 if marks < 2 else 0.16 + 0.12 * (marks - 1))


def storm(me, game):
    """He looks what the wave counts and runs to that mark on the other side. Sometimes he's one mark off."""
    if not game.wave:
        # his own weight pulls her down too, so he goes back to the mast
        me.goes = None
        if me.clicks:
            me.aim(320, 190)
        elif abs(game.walks) > 30:
            me.hold("right" if game.walks < 0 else "left")
        return
    if getattr(me, "goes", None) is None:
        off = random.choice((-1, 1)) if random.random() < {"slow": 0.4, "normal": 0.2, "good": 0.05}[me.name] else 0
        me.goes = -game.wave * min(5, max(1, game.counts // 8 + off)) * 40
    if game.shows_mark and getattr(me, "saw", None) is not game.number and me.thinks(("arrow", game.number), 0.3):
        # the arrow and the line on top say where, and then he's seldom wrong
        me.saw = game.number
        off = random.choice((-1, 1)) if random.random() < {"slow": 0.2, "normal": 0.1, "good": 0.03}[me.name] else 0
        me.goes = (game.shows_mark + off if 0 < abs(game.shows_mark + off) < 6 else game.shows_mark) * 40
    if not me.thinks((game.wave, game.counts, me.goes), 0.3):
        return
    far = me.goes - game.walks
    if me.clicks:
        me.aim(320 + me.goes, 190)
    elif abs(far) > 12:
        me.hold("right" if far > 0 else "left")


# ---- year 4

def knowdown(me, game):
    """He runs along under the thing, right under the spot where he thinks it should be cut, and plucks when he's there."""
    here = [t for t in game.things if 30 < t.x < 610]
    if not here:
        me.spot = None
        return
    # the one that's gone first
    thing = getattr(me, "thing", None)
    if thing not in here:
        me.thing = thing = max(here, key=lambda t: (t.x - 320) * (1 if t.vx > 0 else -1))
        me.spot, me.near = None, None
    if me.spot is None:
        # nobody sees it exactly. squares help, the number helps more, and a chalk line says where it is
        blind = {"slow": 8, "normal": 5, "good": 2.4}[me.name] * thing.wide / 160
        me.spot = thing.spot() + random.gauss(0, blind * (0.25 if thing.marked else 0.5 if game.calculator else 1))
    if not me.thinks(thing, 0.4):
        return
    goal, him, what = thing.x + me.spot, game.thor.x, id(thing)
    if me.clicks:
        me.aim(clamp(goal + thing.vx * 0.09 * me.slow, 20, 620), 200)
        # the key next to him says when he's there
        says = game.tip.text.endswith("Cut")
        if game.hooked is thing and (abs(goal - him) < 16 or says) and me.thinks((what, "looks"), 0.5):
            me.click(game.thor, what)
        return
    walk = getattr(me, "walk", None)
    if walk:
        # he lets go when he thinks he's there or when the string got caught, and then he looks where he is
        caught = game.hooked is thing and not walk[2]
        if not caught and (me.hold(walk[0], walk, till=walk[1] - me.now) or me.now < walk[1] + 0.1):
            return
        me.walk = None
    far = goal - him
    if game.hooked is thing:
        # after two tries close is good enough
        if getattr(me, "room", (None, 0))[0] != what:
            me.room = what, 5
        if abs(far) < me.room[1] or thing.x * (1 if thing.vx > 0 else -1) > (520 if thing.vx > 0 else -120):
            me.press("space", what)
        else:
            me.room = what, me.room[1] + 4
            # the longer he holds it the faster he gets
            far_ = abs(far)
            seconds = (math.sqrt(576 + 680 * far_) - 24) / 340 if far_ < 54 else 0.5 + (far_ - 54) / 194
            me.walk = "right" if far > 0 else "left", me.now + me.sees + seconds, True
    elif abs(far) > 20 and not game.hooked:
        # it comes to him, so he goes where it's going to be
        me.walk = "right" if far > 0 else "left", me.now + me.sees + abs(far) / (300 + abs(thing.vx)), False
