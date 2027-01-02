"""How somebody plays HOSA. tools/people.py says what me can do."""
import math
import random


def plays(me, game):
    (ankle, fever, state, under)[game.level - 1](me, game)


def stitch(me, game, rip):
    """Presses when the needle gets to the next dot that has no cross yet."""
    if rip.held:
        d = next(d for d in rip.dots if not d.now)
        what = ("first", rip.dots.index(d))
        return me.click(me.hand, what) if me.clicks else me.press("space", what)
    ways = [(d.beat - rip.t) * rip.way * rip.beat for d in rip.dots]
    todo = [(w, d) for w, d in zip(ways, rip.dots) if not d.now and d.got < rip.need and w > -0.3]
    if not todo:
        return
    w, d = min(todo, key=lambda t: t[0])
    if w < 1.2:
        what = (rip.passes, rip.dots.index(d))
        if me.clicks:
            me.click(me.hand, what, into=w)
        else:
            me.press("space", what, into=w)


def sewing(me, game):
    if game.pulls is not None:
        me.mash("space")
    elif game.rip and game.rip.rest < 0.3:
        stitch(me, game, game.rip)


def listening(me, game):
    """Goes to the closest thing he has heard. It takes him a moment to hear where it is."""
    if game.stage == "big":
        return me.mash("space")
    finds(me, game)


def finds(me, game):
    things = [t for t in game.inside if not t.heart]
    if not things or not game.stage:
        return
    d = game.disc
    mine = getattr(me, "mine", None)
    if mine not in things:
        mine = me.mine = min(things, key=lambda t: abs(t.x - d.x) + abs(t.y - d.y))
        me.turn = getattr(me, "turn", 0) + 1
    if game.time < game.deaf or not me.thinks(("where", me.turn), 0.8):
        return
    far = math.sqrt((mine.x - d.x) ** 2 + (mine.y - d.y) ** 2)
    if me.clicks:
        me.aim(mine.x, mine.y)
        if far < 22:
            me.click(mine.look, me.turn)
        return
    if steer(me, d, mine.x, mine.y, game.KEYS) or far < 22:
        me.press("space", me.turn)


def steer(me, him, x, y, speed, near=16):
    """Moves something there with the arrow keys. True once it's there."""
    there = True
    for keys, off in ((("left", "right"), x - him.x), (("up", "down"), y - him.y)):
        held = next((k for k in keys if me.down.get(k, 0) > me.now and ("hold", k, "steer") in me._wants), None)
        if held or abs(off) > near:
            there = False
            key = held or keys[off > 0]
            me.hold(key, "steer", till=(off if key == keys[1] else -off) / speed)
    return there


def state(me, game):
    beat = 60 / game.tempo
    if game.mode == "push":
        on_the_beat(me, game.beat)
    elif game.mode == "alone" and game.beat.shown():
        on_the_beat(me, game.beat)
    elif game.mode == "alone":
        # nobody taps as badly in his own time as he hits what comes along
        if not game.taps:
            return pushes(me, "alone", None)
        last = game.taps[-1]
        if getattr(me, "tapped", None) != last:
            me.tapped = last
            me.gap = beat + random.uniform(-me.off, me.off) * 0.4
        pushes(me, me.tapped, me.tapped + me.gap - game.time)
    elif game.mode in ("tap", "button"):
        pushes(me, (game.mode, game.tapped), None)
    elif game.mode == "point":
        # he takes the one the light is on already, or somebody next to them
        if me.thinks(("who", len(game.asked)), 0.6):
            pushes(me, ("who", len(game.asked)), None)
    elif game.mode == "pads" and game.pad and not game.stuck and not game.flying:
        # once it lies over the spot the key on the screen says Space, so he lets go of the arrow and the mouse stays where it is
        there = abs(game.goal_at.x - game.pad.x) < 3
        if not there and me.clicks:
            me.aim(game.goal_at.x, 250)
        elif not there:
            steer(me, game.pad, game.goal_at.x, game.pad.y, 150)
        if there:
            n = int(game.beat.count + 0.1)
            # the hands go up and down all the time, so he sees the next time they're up and the one after it
            for k in (n, n + 1):
                pushes(me, ("pad", game.pads, k), (k + 0.62 - game.beat.count) * beat)
    elif game.breath:
        if game.let_go is None:
            me.hold("mouse" if me.clicks else "space", ("breath", game.blown), till=1 - game.blow)


def on_the_beat(me, beat):
    """He sees two rings: the next one, and the one after it that's still further out."""
    for n in (beat.last + 1, beat.last + 2)[:2 if beat.last >= 0 else 1]:
        pushes(me, (id(beat), n), (n - beat.count) * 60 / beat.speed if beat.last >= 0 else None)


def pushes(me, what, into):
    """It doesn't matter where he clicks, so the mouse stays where it is."""
    if me.clicks:
        me.click(me.hand, what, into=into)
    else:
        me.press("space", what, into=into)


def under(me, game):
    """Jumps over what lies around, and looks at every pair of trails before he goes up on the books."""
    him, key = game.thor, "mouse" if me.clicks else "space"
    if game.mode == "photo":
        pushes(me, "photo", None)
    elif game.mode == "follow":
        me.hold("mouse" if me.clicks else "right", "follow")
    elif game.mode in ("run", "dark"):
        todo = [(o.x - 58 - him.x, "over", game.toys.index(o) if o.gone else o._id) for o in game.toys if not o.passed and o.x - 40 > him.x]
        for f in game.forks:
            # slow ones see the claws too late
            if not f.done and f.left > him.x and (f.up if f.helps or me.knows(("fork", f.n), 0.86) else not f.up):
                todo.append((f.left - 92 - him.x, "up", f.n))
        if todo:
            far, what, n = min(todo)
            if far > 330:
                return
            if what == "up":
                me.hold(key, ("up", n), into=far / game.speed, till=far / game.speed + 0.3)
            else:
                pushes(me, ("over", n), far / game.speed)
    elif game.mode == "sneak":
        if not game.open_ and not game.shut_soon:
            me.hold("mouse" if me.clicks else "right", ("sneak", int(game.time * 0.8)))
    elif game.mode == "ride" and game.kids:
        v = game.vac
        one = min(game.kids, key=lambda k: abs(k.x - v.x) + abs(k.y - v.y))
        if me.clicks:
            me.aim(one.x, one.y)
        else:
            steer(me, v, one.x, one.y, 250, 30)
    elif game.mode == "sew":
        stitch(me, game, game.rip)


# ---- year 1

def ankle(me, game):
    """Every part of RICE is something else for his hands."""
    if game.ride:
        return ride(me, game.ride)
    if game.part in ("rest", "ice", "wrap", "push"):
        {"rest": rest, "ice": ice, "wrap": wrap, "push": push}[game.part](me, game)


def rest(me, game):
    """He stands where the foot goes by, jumps when the key over his head gets bright, and holds on."""
    key = "mouse" if me.clicks else "space"
    if game.hang is not None:
        return me.hold(key, "foot")
    off = 326 - game.thor.x
    if me.clicks:
        me.aim(326, 262)
    elif abs(off) > 18:
        me.hold("right" if off > 0 else "left", "under", till=(abs(off) - 6) / 190)
    if game.tip.now and "Jump" in game.tip.text and not game.roll:
        me.hold(key, "foot")


def ice(me, game):
    """He throws at the reddest place, and looks for the next one when the ball is gone."""
    if game.cold:
        return me.mash("space")
    if getattr(me, "spot", None) is None or game.thrown != me.thrown or game.t > me.again:
        me.spot = min(range(9), key=lambda k: game.cover[k] + random.random() * {"slow": 0.8, "normal": 0.45, "good": 0.2}[me.name])
        me.thrown, me.again = game.thrown, game.t + 2
    x, y = 310 + me.spot % 3 * 40, 160 - me.spot // 3 * 22
    if game.icicle and game.icicle.lit and me.knows(("icicle", game.hung_up), 0.7):
        x, y = game.icicle.x, 34
    if me.clicks:
        return me.click((x, y), me.thrown)
    near = True
    for keys, off in ((("left", "right"), x - game.mark.x), (("up", "down"), y - game.mark.y)):
        if abs(off) > 44:
            near = False
            me.hold(keys[off > 0], ("aim", me.thrown), till=(abs(off) - 16) / 170)
    if near:
        me.press("space", me.thrown)


def wrap(me, game):
    """Right in front, left behind, and a jump when the ring of snow comes."""
    due = [d for d in game.due if d > game.t - 0.1]
    if due and not game.roll:
        me.press("space", ("ring", due[0]), into=due[0] - 0.3 - game.t)
    front = math.sin(game.p + 0.25) > 0
    if me.clicks:
        a = game.p + 0.9
        return me.aim(350 - 150 * math.cos(a), 254 + 44 * math.sin(a) - 20)
    me.hold("right" if front else "left", int((game.p + 0.25) / math.pi))


def push(me, game):
    if me.clicks:
        me.aim(520, 150)
        return me.hold("mouse", "push")
    me.hold("right", "push")


def ride(me, way):
    """He leans against it before it really tips."""
    if way.hut:
        return
    if way.fell:
        return me.mash("space")
    ahead = {"slow": 0.26, "normal": 0.34, "good": 0.42}[me.name]
    if way.game.t % 0.5 < 0.02:
        me.drift = random.uniform(-me.off, me.off) * 0.8
    leans = way.a + way.spin * ahead + getattr(me, "drift", 0)
    if way.sits and way.fell <= 0:
        leans = way.sits * 0.3
    if me.clicks:
        return me.aim(338 - max(-120, min(120, leans * 340)), 150)
    if leans > 0.07:
        me.hold("left", "lean")
    elif leans < -0.07:
        me.hold("right", "lean")


# ---- year 2

def fever(me, game):
    """He looks for the letter, flies there, and goes around the wrong ones. Not everybody knows every letter."""
    if game.part == "bed":
        return goes(me, game, 272, 206)
    if game.part != "word" or not game.wants:
        return
    for germ in game.germs:
        far = math.hypot(germ.x - game.x, germ.y - germ.z - game.y)
        if far < 74 and me.knows(("germ", germ._id), 0.6):
            me.press("space", ("ram", germ._id, int(game.time)))
            return goes(me, game, germ.x, germ.y - germ.z)
    right = game.cells.sees()[0]
    if right is None:
        return
    letter = (game.word, game.n)
    if getattr(me, "letter", None) != letter:
        me.letter, me.looks = letter, game.time + {"slow": 0.6, "normal": 0.35, "good": 0.18}[me.name]
    if game.time < me.looks or not game.told and not me.knows(letter, 0.82):
        return
    goes(me, game, right.x, 200 - right.z)


def goes(me, game, x, y):
    dx, dy = x - game.x, y - game.y
    far = math.hypot(dx, dy) or 1
    for bead in game.free:
        if bead.letter != game.wants:
            bx, by = bead.x - game.x, 200 - bead.z - game.y - 6
            ahead, side = (bx * dx + by * dy) / far, (by * dx - bx * dy) / far
            if 0 < ahead < min(far, 100) and abs(side) < 36:
                k = -0.8 if side > 0 else 0.8
                dx, dy = dx - dy * k, dy + dx * k
                break
    if me.clicks:
        return me.aim(game.x + dx, game.y + dy)
    far = math.hypot(dx, dy) or 1
    for keys, off in ((("left", "right"), dx), (("up", "down"), dy)):
        if abs(off) > max(10, 0.36 * far):
            me.hold(keys[off > 0], "fly")


# ---- the end of year 2
