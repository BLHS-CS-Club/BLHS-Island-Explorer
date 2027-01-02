"""How somebody plays the Latino Club's games."""
import math
import random


def swings(me, swing):
    """The end of the first year. He gets on, and then he leans the way it's going already. The slow one holds on to one side."""
    if not swing.play_:
        if swing.waits_:
            me.press("space", "on")
        return
    way = 1 if me.now % 5 < 2.5 else -1
    if me.name != "slow":
        way = 1 if swing.w > 0 else -1
    if me.clicks:
        return me.aim(swing.g.big.x + way * 90, 200)
    me.hold("right" if way > 0 else "left", "swing %d" % way)


def flies(me, game):
    """The first year. He looks for the one that's lowest and closest, and flies at it."""
    if game.mode == "ride":
        return swings(me, game.swing)
    if not game.nines:
        return
    slow, good = me.name == "slow", me.name == "good"
    k = getattr(me, "goal", None)
    if me.now >= getattr(me, "looks", 0) or (k and k.calm > 0):
        me.looks = me.now + {"slow": 0.55, "normal": 0.3, "good": 0.16}[me.name] * random.uniform(0.7, 1.3)
        some = [k for k in game.nines if k.here and k.calm <= 0 and (k.h < 0.72 or k is game.heavy or not k.up or game.mode == "pull")]
        best = None
        arrow = game.next_ if slow and random.random() < 0.7 else None      # an arrow hangs over the one that needs him first
        for k in some:
            d = math.hypot(k.x - game.x, k.y - game.y)
            turn = abs((math.atan2(k.y - game.y, k.x - game.x) - game.a + math.pi) % (2 * math.pi) - math.pi)
            left = 0 if game.mode == "pull" else k.h * 9 / (3 if k is game.heavy else 1) if k.up else 2.5
            cost = d / 170 + random.uniform(0, 1.2) + left * 0.1 if slow else d / (150 if k.y < game.y - 20 else 200) + turn / 6 + left * (0.28 if good else 0.22)
            if k is arrow:
                cost -= 1.5
            if best is None or cost < best[0]:
                best = cost, k
        me.goal = best[1] if best else None
        me.miss = random.gauss(0, {"slow": 0.42, "normal": 0.2, "good": 0.08}[me.name])
    k = me.goal
    if game.tip.text and game.tip.now:                              # the key hangs at his kite, and the slow one only goes by that
        me.press("space", "tug %d" % int(me.now / 1.5))
    elif k and me.name != "slow" and game.shows:                    # he pulls on the string when he's nearly there and still too slow
        turn = abs((math.atan2(k.y - game.y, k.x - game.x) - game.a + math.pi) % (2 * math.pi) - math.pi)
        if turn < 0.6 and math.hypot(k.x - game.x, k.y - game.y) < (120 if good else 95) and game.v < 190 and game.rest <= 0:
            me.press("space", "tug %d" % int(me.now * 2))
    k = me.goal
    if not k:
        return
    a = math.atan2(k.y - game.y, k.x - game.x) + me.miss
    if k.x > 520 and k.y > 180 and game.x > 520 and not slow:
        a = math.atan2(120 - game.y, k.x - game.x)
    if me.clicks:
        d = max(30, math.hypot(k.x - game.x, k.y - game.y))
        return me.aim(game.x + math.cos(a) * d, game.y + math.sin(a) * d)
    n = round(a / (math.pi / 4)) % 8
    for key, ways in (("right", (7, 0, 1)), ("down", (1, 2, 3)), ("left", (3, 4, 5)), ("up", (5, 6, 7))):
        if n in ways:
            me.hold(key, "fly")


def carries(me, game):
    """The third year. He runs where the giant leans, and swings the arms when a paw is next to a hand."""
    noise, dead = {"slow": (12, 14), "normal": (7, 9), "good": (4, 6)}[me.name]
    if game.mode == "dance":
        return smacks(me, game)
    if game.mode not in ("street", "pair") or game.lying > 0:
        return
    if me.now > getattr(me, "again", 0):                       # he can't look at everything all the time
        me.again, me.off_by = me.now + 0.3, random.gauss(0, noise)
    # which hand he wants next, and where he has to be for it
    cam, top, want = game.camera, game.top, None
    arms = getattr(me, "arms", False)
    seen = [one for one in game.todo if 40 < one.reach_x - cam < 600]
    if seen:
        paws = [game.giant.paw(0), game.giant.paw(1)] if not game.pal else [game.giant.paw(0), game.pal.paw(1)]
        near = lambda one: min(abs(one.reach_x - game.scroll * me.sees * 0.6 - p[0]) for p in paws)
        one = min(seen, key=lambda o: (near(o), o.reach_x))
        if me.now > getattr(me, "swung", 0):
            if one.high == arms and near(one) < 105:           # get ready for the other kind of swing
                me.arms, me.swung = not arms, me.now + 0.62
            elif one.high != arms and near(one) < 20:
                me.arms, me.swung = one.high, me.now + 0.62
        out = 84 if one.high else 49
        at = one.reach_x - cam
        want = min((at - out, at + out), key=lambda x: abs(x - top))
        want = 320 + max(-60, min(60, want - 320))
    papers = [p for p in game.papers if -60 < p.x - cam - top < 90 and not p.caught]
    if papers and me.knows(papers[0], {"slow": 0.6, "normal": 0.85, "good": 1}[me.name]):
        if me.clicks:
            me.duck = True
        else:
            me.hold("down", papers[0])
        me.arms = False
    else:
        me.duck = False
    if getattr(me, "arms", False):
        me.hold("mouse" if me.clicks else "space", "arms")
    tilt = 0 if want is None else max(-60, min(60, want - top)) * (0.18 if me.name == "slow" else 0.35)
    # it keeps falling and he keeps running until his fingers do something else, and everybody who has carried it for a while knows that
    late, k = me.sees + 0.12, (game.fall * game.easy * (1 + 0.6 * game.up)) ** 0.5
    goal = (top - game.feet) * math.cosh(k * late) + game.tipping / k * math.sinh(k * late) - game.quick * late * 0.8 + me.off_by - tilt
    if me.clicks:
        return me.aim(cam + game.feet + max(-70, min(70, goal * 1.5)), 285 if me.duck else 230)
    if abs(goal) > dead:
        me.hold("right" if goal > 0 else "left", "run")


def smacks(me, game):
    """The harbor. He sees the paw come up and hits it on the drum, more or less. With the mouse he can click where the mouse is."""
    if game.first is not None:                                 # the first two wait for him
        what = "first %d" % game.first
        return me.click(me.hand, what) if me.clicks else me.press(("left", "right")[game.first], what)
    if not game.beats or not game.song:
        return
    at, side, done = game.beats[0]
    left = (at - game.now) * 60 / game.song.speed
    if at - game.now > game.early:                            # the key is bright from here on
        return
    if me.clicks:
        return me.click(me.hand, "beat %.1f" % at, into=left)
    me.press(("left", "right", "space")[side], "beat %.1f" % at, into=left)


def leads(me, game):
    """The fourth year. He goes for whoever is closest, and when another line comes by he cuts it off."""
    t, now = game.thor, me.now
    if game.ring:
        if not game.closed and getattr(game, "asks", False):
            return me.aim(game.sister.x, game.sister.y) if me.clicks else me.hold("right" if game.sister.x > t.x else "left", "her")
        return me.thinks("ring")
    smart = {"slow": 0, "normal": 0.5, "good": 1}[me.name]
    if now > getattr(me, "again", 0):
        me.again = now + {"slow": 0.5, "normal": 0.28, "good": 0.16}[me.name] * random.uniform(0.7, 1.3)
        to, seen = None, [c for c in game.others if abs(c.first.x - t.x) < 330]
        if seen and len(game.mine.people) > 7 and random.random() < 0.3 + smart * 0.65:
            c = min(seen, key=lambda c: abs(c.first.x - t.x) + abs(c.first.y - t.y))
            lead = 62 if smart > 0.7 else 46
            to = c.first.x + math.cos(c.way) * lead, c.first.y + math.sin(c.way) * lead * 0.8
        near = [o for o in game.waiting if abs(o.x - t.x) < 330]
        if not to and near:
            one = min(near, key=lambda o: math.hypot(o.x - t.x, o.y - t.y) + (40 if (o.x - t.x) * math.cos(game.mine.way) < 0 else 0))
            to = one.x, one.y
        if not to:
            me.far = getattr(me, "far", 1)
            me.far = -1 if t.x > 1250 else 1 if t.x < 130 else me.far
            to = t.x + me.far * 300, random.uniform(150, 270)
        a = math.atan2((to[1] - t.y) / 0.8, to[0] - t.x) + random.gauss(0, {"slow": 0.3, "normal": 0.13, "good": 0.05}[me.name])
        for q in (40, 75):                                     # round the bench, and round everybody who's in another line
            x, y = t.x + math.cos(a) * q, t.y + math.sin(a) * q * 0.8
            if ((x - 688) / 96) ** 2 + ((y - 200) / 42) ** 2 < 1:
                a += 0.9 if math.sin(a - math.atan2(200 - t.y, 688 - t.x)) > 0 else -0.9
            elif any(c.hit(x, y, 99, 20, 16) for c in game.others) and random.random() < 0.4 + smart * 0.6:
                a += random.choice((-1.4, 1.4))
        me.way = a
    a = getattr(me, "way", 0)
    if me.clicks:
        return me.aim(t.x + math.cos(a) * 90, t.y + math.sin(a) * 72)
    if abs(math.cos(a)) > 0.38:
        me.hold("right" if math.cos(a) > 0 else "left", "way")
    if abs(math.sin(a)) > 0.38:
        me.hold("down" if math.sin(a) > 0 else "up", "way")


def slams(me, game):
    """The second year. He goes up over one that's near the edge, on the side of the middle, and lets go there."""
    top = game.me_
    if game.mode in ("first", "all", "last"):
        if game.mode != "last" and not top.gone:
            return me.hold("mouse" if me.clicks else "space", "all %d" % game.hits, till=0.6 - (game.up or 0) - 0.2)
        return
    if top.gone:
        me.plan = None
        return
    sees, off = {"slow": (0.5, 30), "normal": (0.3, 17), "good": (0.17, 9)}[me.name]
    some = [t for t in game.tops if t is not top and not t.gone and not t.air]
    danger = [w for w in game.warn if w[3] > sees and math.hypot(w[0] - top.u, w[1] - top.v) < 80]
    if game.up is None:
        goal = None
        if danger and random.random() < {"slow": 0.4, "normal": 0.8, "good": 0.97}[me.name]:
            w = danger[0]
            d = math.hypot(top.u - w[0], top.v - w[1]) or 1
            goal = top.u + (top.u - w[0]) / d * 90 - top.u * 0.5, top.v + (top.v - w[1]) / d * 90 - top.v * 0.5
        elif some:
            goal = -top.u * 0.2, -top.v * 0.2
        if "jump" in game.tip.text and game.wait <= 0:            # the plate at his top says so
            me.again = 0
        if some and game.wait <= 0 and me.now >= getattr(me, "again", 0):
            me.now_at = game.hits
            t = max(some, key=lambda t: math.hypot(t.u, t.v) + random.uniform(0, {"slow": 160, "normal": 70, "good": 25}[me.name]) - (60 if t.look == "robot" else 0))
            me.plan, me.miss, me.since_ = t, (random.gauss(0, off), random.gauss(0, off)), me.now
            me.hold("mouse" if me.clicks else "space", "up %d" % game.hits, till=2)
            if me.clicks:
                me.aim(320 + top.u, 196 + top.v * 0.4)
        elif goal:
            steers(me, game, *goal)
        return
    t = getattr(me, "plan", None)
    if not t or t.gone:
        t = me.plan = max(some, key=lambda t: math.hypot(t.u, t.v)) if some else None
    if not t:
        return
    d = math.hypot(t.u, t.v) or 1
    lead = 0 if me.name == "slow" else 0.3
    miss = getattr(me, "miss", None) or (0, 0)
    u, v = t.u + t.a * lead - t.u / d * 30 + miss[0], t.v + t.b * lead - t.v / d * 30 + miss[1]
    near = math.hypot(u - top.u, v - top.v)
    steers(me, game, u, v)
    done = near < 18 + off * 0.5 and game.up > 0.5 or game.up > {"slow": 1.7, "normal": 1.3, "good": 1.1}[me.name]
    me.hold("mouse" if me.clicks else "space", "up %d" % game.hits, till=-1 if done else 2)
    me.again = me.now + {"slow": 1.0, "normal": 0.5, "good": 0.25}[me.name]


def steers(me, game, u, v):
    top = game.me_
    if me.clicks:
        return me.aim(320 + u, 196 + v * 0.4)
    # with the keys he lets go a little before he's there
    fast = 1 if game.up is None else 0.75
    if abs(u - top.u) > 10:
        me.hold("right" if u > top.u else "left", "way", till=abs(u - top.u) / 380 / fast - 0.05)
    if abs(v - top.v) > 14:
        me.hold("down" if v > top.v else "up", "way", till=abs(v - top.v) / 500 / fast - 0.05)


def plays(me, game):
    {1: flies, 2: slams, 3: carries, 4: leads}[game.level](me, game)
