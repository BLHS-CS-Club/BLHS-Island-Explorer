"""How somebody plays gymnastics: the bars, the beam, the floor and the vault. tools/people.py says what me can do."""
import math
import random


def plays(me, game):
    if game.level == 1:
        fifteen(me, game, game.bars)
    elif game.level == 2:
        inches(me, game)
    elif game.level == 3:
        springs(me, game, game.springs)
    else:
        six(me, game)


# ---- fifteen days on the bars

def fifteen(me, game, b):
    """Hangs on, lets go when he sees the number he wants, and hangs on again before he's there."""
    key = "mouse" if me.clicks else "space"
    if me.clicks:
        me.aim(320, 150)
    if b.state in ("stands", "jumps", "climbs"):
        me.hold(key, b.lets)
    elif b.state == "swings":
        turn = {"slow": 44, "normal": 50, "good": 60}[me.name]
        if b.turn > turn + 90:
            turn += 360
        me.hold(key, b.lets, till=b.until(turn) if b.turn < turn else (turn - b.turn) / b.speed)
    elif b.state == "turns":                               # on the clock he dares so many times around, and he lets go when the bell rings
        speed, much = b.on.fast(b.rounds), {"slow": 3, "normal": 5, "good": 7}[me.name]
        if game.left > -me.sees:
            me.hold(key, b.lets, till=(360 * much + 20 - b.turn) / speed)
    elif b.state == "flies":
        me.hold(key, b.lets, into=b.due - b.t - 0.2)


# ---- the bars


def until_there(b, turn):
    """How many seconds until he's that far around."""
    now, seconds = b.turn, 0
    while now < turn:
        seconds += 4 / b.fast(now, b.t + seconds)
        now += 4
    return seconds


def best(me, b):
    """When to let go: in the middle of where the dots are yellow. Right after he caught it nobody is that fast."""
    for more in (0, 360):
        good = []
        for turn in range(0, 90, 6):
            wait, up = until_there(b, turn + more), math.radians(turn)
            x, y = b.on.at(wait) + b.way * 43 * math.sin(up), b.on.y + 43 * math.cos(up)
            if b.fits(b.flight(turn, x, y, wait)[3]):
                good.append(wait)
        if good and sum(good) / len(good) > 0.2 + me.sees * 0.6:
            return sum(good) / len(good)
    return 1.5


def bars(me, game, b):
    key = "mouse" if me.clicks else "space"
    if me.clicks:
        me.aim(320, 150)
    if b.state in ("stands", "jumps"):
        me.hold(key, b.lets)
    elif b.state == "swings":
        plan = getattr(me, "plan", None)
        if not plan or plan[0] != b.lets:
            me.plan = plan = b.lets, game.time + best(me, b)
        me.hold(key, b.lets, till=plan[1] - game.time)
    elif b.state == "flies" and b.next < len(b.bars):
        me.hold(key, b.lets, into=b.due - b.t - 0.2)
    elif b.state in ("flies", "lands"):
        me.hold(key, b.lets, into=b.due - b.t + 0.3 if b.state == "flies" else 0.3 - b.t)


# ---- the floor

def tap(me, what, into=None):
    if me.clicks:
        me.click(me.hand, what, into)
    else:
        me.press("space", what, into)


def floor(me, game, f):
    """Counts how many flips fit in, and is sometimes wrong about it. The last press is for the next jump."""
    if getattr(game, "last", False):
        if game.up_there:
            tap(me, ("roof", game.flips))
        return
    beat = getattr(me, "beat", None)
    if f.state == "sits":
        me.beat = None
        return
    if beat and f.jumps == beat[0] + 1 and not f.hit and game.time < beat[1] + 0.3:
        # his feet have left the floor again already, but this press is still for that beat
        return tap(me, ("jump", beat[0]), beat[1] - game.time)
    if f.state == "air":
        if getattr(me, "jumped", None) != f.jumps:
            me.jumped, me.spare = f.jumps, random.uniform(-0.5, 1) * me.off
        if f.room() > 0.4 + me.spare and f.until() > 0.45:
            return tap(me, ("flip", f.jumps, f.flips))
    me.beat = f.jumps, game.time + f.until()
    if not f.wish:
        tap(me, ("jump", f.jumps), f.until())


# ---- the vault

def vault(me, game, v):
    key = "mouse" if me.clicks else "space"
    if v.state in ("waits", "runs"):
        me.hold(key, ("run", v.tries, game.what, game.counted), till=v.to_board() if v.state == "runs" else None)
    elif v.state in ("hops", "pushes"):
        me.hold(key, ("push", v.tries, game.counted), into=(0.4 if v.state == "hops" else 0) - v.t)
    elif v.state == "flies" and (v.t < 0.1 or game.hands()):
        me.hold(key, ("push", v.tries, game.counted), into=0, till=open_up(me, v))


def open_up(me, v):
    """In how many seconds he has to let go to land on his feet, with as many flips as he dares."""
    rest = v.air - v.t
    small = [(360 * n - v.turn - 110 * rest) / 650 for n in (1, 2, 3)]
    if v.t < 0.1:
        me.flips = max(n for n in range(3) if n == 0 or small[n] < rest - 0.12 - me.sees * 0.4)
    return small[me.flips]


# ---- the floor with springs under it, year three

def springs(me, game, s):
    """Steers to the light and holds on until all the flips he wants are done. Now and then he wants one more than he has time for."""
    if s.state != "air" or s.long > 90:
        return
    if getattr(me, "plan", (None,))[0] != s.jumps:
        safe = s.long - 1
        if me.sees > 0.3 and safe > 1 and random.random() < 0.5 or me.sees > 0.2 and safe > 1 and random.random() < 0.2:
            safe -= 1
        me.plan = s.jumps, safe, getattr(game, "two", False) and random.random() < 0.7
    _, wants, risky = me.plan
    light = game.far if risky and abs(game.far.to - s.x) < (s.until() - 0.2) * 170 else game.light
    away = light.to - s.x - s.vx * 0.1
    if me.clicks:
        me.aim(light.to, 150)
    elif abs(away) > 9 and s.since > 0.2:
        me.hold("right" if away > 0 else "left", ("steer", s.jumps, away > 0))
    if game.part == "steer":
        return
    key = "mouse" if me.clicks else "space"
    done = s.done + wants - s.whole if s.rolled else max(s.since, 0.3) + 0.7 + wants - 1
    if s.rolled or s.turn < 360 * wants - 70 and s.until() > 0.9 * s.per:
        # nobody waits for the last flip when the floor is already there
        me.hold(key, ("flip", s.jumps), till=min((done - s.since) * s.per, s.until() - 0.2))


# ---- state: six vaults, and then all four events in one run

def six(me, game):
    if game.now:
        six_vault(me, game, game.now)
    elif game.sat:
        six_saturday(me, game, game.sat)


def six_vault(me, game, v):
    """Space on every paw, he sees a few of them coming. The last one he keeps holding until it's just enough to come round."""
    key, last = "mouse" if me.clicks else "space", len(v.goals) - 1
    if v.state in ("runs", "hops", "pushes"):
        for i in range(v.i, min(v.i + 3, last)):
            into = None if v.waited else v.until(i)
            if i == last - 1:                                # Hold, says the key over the board
                me.hold(key, (v.n, "table"), into=into)
            else:
                me.click(me.hand, (v.n, i), into) if me.clicks else me.press(key, (v.n, i), into)
        if v.i >= last - 1 and v.waited > 1 and not game.hands():
            me.hold(key, (v.n, "waits for him"))             # she stands there and the key is still over the board
        elif v.i == last:
            me.hold(key, (v.n, "table"), into=None if v.waited else v.until())
    elif v.state == "flies" and game.hands():
        me.hold(key, (v.n, "table"), into=0, till=v.rest() - 0.36 - me.sees * 0.4)


def six_saturday(me, game, s):
    """Chalk, the vault once more, five bars, the light on the floor, the parrots, and the flip off the beam."""
    key = "mouse" if me.clicks else "space"
    if me.clicks and not 0 < me.hand[0] - game.camera < 640:
        me.hand = game.camera + 320, me.hand[1]              # his hand lies on the table, and the view moves on without it
    if game.chalk is not None:
        me.press(key, ("chalk", game.chalk)) if key == "space" else me.click(me.hand, ("chalk", game.chalk))
    elif s.part == "vaults":
        six_vault(me, game, s.vault)
    elif s.part == "hangs":
        me.hold(key, ("bar", s.grips), into=None, till=six_lets_go(me, s))
    elif s.part == "flies" and s.then == "bar":
        me.hold(key, ("bar", s.grips + 1), into=None)
    elif s.part == "bounces":
        off = s.light - s.x
        if me.clicks:
            me.aim(s.light, 200)
        else:
            goes = [way for way in ("left", "right") if me.down.get(way, 0) > me.now]
            way = goes[0] if goes else "right" if off > 0 else "left"
            if goes or abs(off) > 20:                        # he sees himself coming closer, and lets go when he's there
                me.hold(way, (s.jumps, s.moved), till=(off if way == "right" else -off) / 190)
    elif s.part == "tips" and s.free:
        me.hold(key, "off")
    elif s.part == "tips":
        aim = s.w + s.v * 0.3 + 9 * s.pulls + random.gauss(0, me.shaky)
        if me.clicks:
            me.aim(s.beam - max(-70, min(70, 3 * aim + 1.6 * s.w)), 170)
        elif abs(aim) > 5:
            me.hold("left" if aim > 0 else "right", "lean")
    elif s.part == "leaps" and game.hands():
        me.hold(key, "off", into=0, till=s.rest() - 0.36 - me.sees * 0.4)


def six_lets_go(me, s):
    """In how many seconds it's right to let go of the bar he hangs on."""
    if s.i == 4:                                         # around once, and a little more
        return (395 - s.lean) / max(200, s.fast) if s.lean < 560 else (755 - s.lean) / s.fast
    if s.i == 3:
        way = (s.swing.way + 3.1416) % 6.2832 - 3.1416
        return (0.9 - way) / 1.43 if way < 1.6 else 9
    way = (s.phase + 2.86 * s.t + 3.1416) % 6.2832 - 3.1416
    till = (0.45 - way) / 2.86 if way < 1.5 else (0.45 + 6.2832 - way) / 2.86
    if s.i == 2 and not s.swing.comes_near(till + 0.95) and me.knows("wait", 0.8):
        till += 2.197
    return till


# ---- the ship

def inches(me, game):
    """Leans against where he's going to be in a moment, and holds a pose while the next wave is still far away."""
    him, ship, key = game.him, game.ship, "mouse" if me.clicks else "space"
    if him.state == "off":
        if him.turned < 560:
            me.hold(key, "flips")
        return
    if him.state != "on":
        return
    soon = him.tilt + him.fast * (me.sees * 0.5 + 0.12) + ship.tips * 0.35 + him.push * 0.02
    side = -1 if soon > 5 else 1 if soon < -5 else 0
    if me.clicks:
        # with the mouse he leans as much as he needs, but his hand is as late as anybody's
        me.saw = getattr(me, "saw", [])[-60:] + [(game.time, soon)]
        late = [was for when, was in me.saw if when <= game.time - me.sees * 0.9]
        me.aim(ship.x + max(-70, min(70, -4 * late[-1])) if late else ship.x, 170)
    elif side:
        me.hold("left" if side < 0 else "right")
    hits = [wave.LEAD - wave.t for wave in game.waves if wave.t < wave.LEAD + wave.long * 0.8]
    # whoever is in the middle of a pose dares a little more
    calm = min(hits + [9]) > (0.3 if him.pose else 0.6) + me.sees * 0.6 and abs(soon) < (20 if him.pose else 13)
    # most of the time he does what the key over his head says
    if game.need == 0 and abs(soon) < 20:
        calm = True
    if game.wants_a_pose if ship.over or game.ends else calm:
        me.hold(key, "pose")
