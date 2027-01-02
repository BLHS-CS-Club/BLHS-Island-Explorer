"""How somebody plays the Pantherettes: little kids on stars, former dancers at halftime, two lines, and a spotlight. tools/people.py says what me can do."""
import math
import random

from eight import FAST, FLAT, MX, MY, far, turned


def plays(me, game):
    {1: eight, 2: giants, 3: clockwork, 4: kick}[game.level](me, game)


def run(me, him, x, y, speed, near=10):
    """Runs there with the arrow keys, or points where he wants to go."""
    if me.clicks:
        me.aim(x, y)
        return
    for keys, far in ((("left", "right"), x - him.x), (("up", "down"), y - him.y)):
        held = next((k for k in keys if me.down.get(k, 0) > me.now and ("hold", k, "run") in me._wants), None)
        if held or abs(far) > near:
            key = held or keys[far > 0]
            me.hold(key, "run", till=(far if key == keys[1] else -far) / speed)


def eight(me, game):
    """Looks for a kid and for whoever is close to it, and works out where Thor has to run so that she gets there. Then everybody into the middle."""
    cat = game
    if game.asleep:                                                         # along the edge, to whoever isn't awake yet
        if not me.thinks("edge", 0.6):
            return
        u, v = min((turned(g.u, g.v, -k) for g in game.asleep for k in range(8)), key=lambda p: far(p[0] - cat.u, p[1] - cat.v))
    elif game.missing == 0 or game.calls:
        if not me.thinks(("middle", game.flowers), 0.3):
            return
        u, v = 0, 0
        if game.calls and me.knows(int(game.time / 2), 0.6):
            me.mash("space")
    else:
        free = [w for w in game.eight if not w.partner]
        kids = [k for k in game.kids if k.mood in ("waits", "runs", "shy", "goes")]
        pairs = [(w, k) for w in free for k in kids if k.wants is None or k.wants == w.k % 2]
        if not pairs or game.missing < 0:
            return
        goal = getattr(me, "goal", None)
        if goal not in pairs:
            sees = {"slow": 0.12, "normal": 0.35, "good": 0.8}[me.name]
            some = [p for p in pairs if random.random() < sees] or [random.choice(pairs)]

            def way(p):
                u, v = turned(p[1].u, p[1].v, -p[0].k)
                return far(u - cat.u, v - cat.v)
            goal, me.since = min(some, key=way), game.time
            me.goal = goal
        if not me.thinks((goal[0].k, goal[1].n, game.sets), 0.45):
            return
        u, v = turned(goal[1].u, goal[1].v, -goal[0].k)
    if me.clicks:
        me.aim(MX + u, MY + v * FLAT)
        return
    speed = FAST * (1.4 if game.leaps else 1)
    for keys, d in ((("left", "right"), u - cat.u), (("up", "down"), v - cat.v)):
        held = next((k for k in keys if me.down.get(k, 0) > me.now and ("hold", k, "run") in me._wants), None)
        if held or abs(d) > 16:
            key = held or keys[d > 0]
            till = (d if key == keys[1] else -d) / speed
            if till < 0 and far(cat.u, cat.v) > cat.farthest - 3:           # at the edge everybody sees that it doesn't go any further
                till = -9
            me.hold(key, "run", till=till)


def giants(me, game):
    """Runs to where most people still sit, leaps for the top row, lands next to the old team while there's a star, and is up in the air on 8."""
    if not game.mine or not me.thinks("go", 0.4):
        return
    cat, beat, button = game.cat, (game.began + game.song.beat) % 8, "mouse" if me.clicks else "space"
    left = (7 - beat) % 8 * 60 / game.song.speed                            # seconds until the 8
    if game.rears:
        me.hold(button, "rear", till=left)
        return
    plan = getattr(me, "plan", None)
    if plan is None or game.time > me.until or abs(plan - cat.x) < 22:
        ready = [o for o in game.team if o.ready and abs(o.home - cat.x) < 260]
        if game.moth and not game.big:
            plan = game.moth.x
        elif game.stays and game.stays.ready:
            plan = game.stays.home
        elif ready and me.knows("team%d" % int(game.time / 3), 0.75):
            plan = ready[0].home
        elif me.name == "slow":                                             # from one side to the other
            plan = 80 if cat.x > 320 else 560
        else:                                                               # where the most people don't stand yet, and the top row counts a bit more
            def worth(c):
                return sum((1 + 0.3 * t) * (not game.stand[t][k].awake) for t in range(3) for k in (c - 1, c, c + 1) if 0 <= k < 16) - abs(c * 40 + 20 - cat.x) / 150
            plan = max(range(1, 15), key=worth) * 40 + 20
        me.plan, me.until = plan, game.time + 1.6 * me.slow
    if me.clicks:
        me.aim(plan, 150)
    elif abs(plan - cat.x) > 14:
        me.hold("right" if plan > cat.x else "left", "run")
    # a leap on 7 is at its top on 8, and everybody hears it coming. before that long ones for the top row, but none that's still in the air when the 7 comes
    # the count is on the giant and the key hangs over it, so nobody has to remember anything for it
    if left < 1.1 and game.number.alpha:
        me.hold(button, ("eight", game.eights), into=left - 0.5, till=left - 0.08)
        return
    # the sign hangs where he has to leap, and it gets bright when he's there
    if (game.moth or game.stays) and not game.big:
        if game.spot.text and game.spot.now and cat.z == 0 and me.thinks(("here", int(game.time / 1.5)), 0.2):
            me.hold(button, ("here", int(game.time / 1.5)), till=0.3)
        return
    if cat.z == 0 and game.time > getattr(me, "again", 0) + 0.3:
        near = [o for o in game.team if o.ready and abs(o.home - cat.x) < 34]
        long = 0
        if left > 1.9 or left > 1.5 and near:
            long = 0.42 if not near else 0.08
        if long:
            me.leap, me.long, me.again = game.time, long, game.time + 0.9 + 0.3 * (me.slow - 0.65)
    if getattr(me, "long", 0) and game.time - me.leap < 0.5:
        me.hold(button, ("leap", me.leap), till=me.long - (game.time - me.leap))


def clockwork(me, game):
    """Holds on, lets go when he points at the next line, and holds on again on the way there. Some dare the long way under the bells."""
    key = "mouse" if me.clicks else "space"
    if game.state == "last":
        if game.last_part == "round":                           # lets go at every bell, a slow one only at every other one
            n = max(1, int(game.tick_at + 0.4) + (game.tick_at % 1 < 0.6))
            n += n % 2 if me.name == "slow" else 0
            if n < 24:
                me.hold(key, ("bell", n), into=(n - 0.7 - game.tick_at) * game.pace, till=(n - 0.12 - game.tick_at) * game.pace)
        return
    if game.state in ("slides", "sits"):
        if me.name != "slow":
            me.mash("space")
        return
    line = game.next if game.state == "flies" else game.k, game.falls
    if game.state != "holds":
        me.hold(key, line)
        return
    dares = getattr(me, "dares", None)
    if dares is None:
        dares = me.dares = {}
    if line not in dares:
        dares[line] = random.random() < {"slow": 0.15, "normal": 0.5, "good": 0.9}[me.name]
    now = line, game.way, bool(game.turning), bool(game.about) and me.thinks(("face", game.about), 0.4)
    if now != getattr(me, "sure", None) or game.beat > me.goes + 2:                     # whoever is late lets go late
        me.sure, me.goes = now, 0
        if game.about and now[3]:
            me.goes = game.about + 3
        elif game.turning:
            me.goes = game.turning[3]
        for n in range(1 if game.beat % 1 > 0.6 and not game.lesson else 0, 9 if not me.goes else 0):
            far = game.leads(game.turned + game.way * n)
            if far == 1 or far == 2 and (dares[line] or game.k + 1 in game.empties):
                me.goes = game.last + n
                break
    me.hold(key, line, till=-1 if game.lesson and game.points() else (me.goes + 0.35 - game.beat) * game.length())


def kick(me, game):
    """Sees a light roll up and kicks with that leg when it's at his foot. Without the drums he goes on just as fast."""
    def go(side, what, into=None):
        if me.clicks:
            me.click(({"l": 280, "r": 360, "b": 320}[side], 170), what, into=into)
        else:
            me.press({"l": "left", "r": "right", "b": "space"}[side], what, into=into)
    if game.dark:
        if not game.counting:
            return
        side = "l" if game.thor.side == "r" else "r"
        return go(side, ("dark", game.kicked), into=None if game.last is None else game.last + game.pace - game.time)
    if game.first_one:
        if game.first_one.gap < 0.1:
            go(game.first_one.side, ("wait", id(game.first_one), game.kicked))
        return
    count = 60 / game.song.speed if game.song else 1
    for light in game.lights:
        if light.beat_at is not None and light.gap * count < 1.4:
            go(light.side, ("light", light.beat_at, light.kind), into=light.gap * count)

