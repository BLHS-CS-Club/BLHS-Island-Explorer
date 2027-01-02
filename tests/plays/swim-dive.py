"""How somebody plays swim-dive. tools/people.py says what me can do."""


def plays(me, game):
    {1: practice, 2: tower, 3: medley, 4: seniors}[game.level](me, game)


def practice(me, game):
    """He swims out when there's room to get past somebody, goes back in, and flips when his head is at the wall."""
    if game.mode == "dry":
        if me.thinks("jump", 0.4):
            me.press("space", "jump")
        return
    if game.fly_out:
        return me.press("space", "out")
    if game.mode not in ("laps", "whirl"):
        return
    left, v = game.to_wall(), max(60, game.v)
    wall, right = game.wall(), game.s % 1040 < 520
    if left / v < 1 and game.stun <= 0:
        me.hold("mouse" if me.clicks else "space", ("wall", wall), into=left / v - 0.13, till=left / v + (0.62 if game.mode == "laps" and me.name != "slow" else 0.1))
    away = "up" if right else "down"
    home = "down" if right else "up"
    if game.mode == "whirl":
        return steer(me, game, right, -0.3, home)
    if game.under or left < 60:
        return steer(me, game, right, 0, None)
    look = 66 + v * {"slow": 0.5, "normal": 0.32, "good": 0.2}[me.name]
    near = [f for f in game.free if f.right == right and f.out < 0.6 and -34 < game.ahead(f) < look]
    comes = [f for f in game.free if f.right != right and f.out > 0.4 and 0 < (f.x - game.thor.x) * (1 if right else -1) < v * 0.8 + 170]
    beside = [f for f in game.free if f.right == right and f.out >= 0.6 and -34 < game.ahead(f) < look]
    want = 0
    soon = [f for f in comes if abs(f.x - game.thor.x) < 150]
    if soon and me.name != "slow" and game.out > 0.3 and not game.taken(right):
        near = []                                       # back in, somebody's coming
    if near and (not comes or game.out > 0.5 and me.name == "slow"):
        want = 2 if beside else 1
    steer(me, game, right, want, away if want else None)


def steer(me, game, right, out, key):
    if me.clicks:
        return me.aim(320, (276 - out * 31 if right else 214 + out * 31) - 12)
    if key and (game.mode == "whirl" or game.out < out - 0.12):
        me.hold(key)


def tower(me, game):
    """He holds it for as many half flips as they want, lets go a little early, and does his twists while he's straight."""
    from tower import DIVES
    name, way, wanted, twists = DIVES[game.n]
    key = "mouse" if me.clicks else "space"
    if game.ready:
        if me.thinks(("up here", game.n), 0.4):
            me.hold(key, ("dive", game.n), till=5)
        me.twisted, me.again = 0, ()
        return
    if not game.falling:
        return
    if game.near() and game.hands is None and me.down.get(key, 0) <= me.now:       # the ring closes on the water
        if key == "space":
            me.press(key, ("hands", game.n), into=game.until_water() if game.n else -1)
        else:
            me.click((320, 200), ("hands", game.n), into=game.until_water() if game.n else -1)
        return
    time = game.long - game.t
    halves = wanted or {"slow": 1, "normal": 3, "good": 3}[me.name]
    if wanted is None and me.name == "good":
        halves = 5
    more = halves * 180 - 72 - game.turned
    held = me.down.get(key, 0) > me.now
    if not held and game.tip.text == "[space] Hold" and getattr(me, "let_go", None) == game.n:
        me.let_go, me.again = None, (me.now,)              # the key beside him says it wasn't enough
    if getattr(me, "let_go", None) != game.n and (more > 0 or held):
        slow = 0.3 if game.slow_left > 0 and game.halves == (wanted or (99 if game.n else 1)) else 1     # it gets slow when he's there, and the key says let go
        me.hold(key, ("dive", game.n) + getattr(me, "again", ()), till=more / max(300, game.spin) / slow)
        if held and me.down.get(key, 0) <= me.now:
            me.let_go = game.n
    elif game.twists < twists and not held and time > 0.6 and game.twisting <= 0.05:
        me.press(key, ("twist", game.n, game.twists)) if key == "space" else me.click((320, 120), ("twist", game.n, game.twists))


def medley(me, game):
    """He presses when a hand goes into the water, and lets go when the legs kick, behind the flags and when somebody touches."""
    key = "mouse" if me.clicks else "space"
    if game.state == "ready":
        return me.hold(key, "ready", till=-1 if game.beep else 9)
    if game.state == "home" and not game.gone_at:
        return me.hold(key, ("block", game.leg), till=game.for_that - game.turned)
    if game.state == "under" and not game.auto:
        return me.hold(key, ("wall", game.length - 1), till=(480 - game.behind()) / max(100, game.speed))
    if game.state != "swim":
        return
    n, name, last = game.n, game.kind["name"], game.wall if game.wall is not None else 9999
    again = int(game.stands / 1.5)                                      # the hand waits for him and the key is right over it, so he tries again
    if game.length % 2 == 0 and n <= last < 9999:                       # he sees the wall come from the flags on
        me.hold(key, ("wall", game.length), into=game.until_it(last), till=9)
    if name == "breast" and n < last:
        k = n // 2
        return me.hold(key, ("pull", game.leg, k, again if k == n // 2 else 0), into=game.until_it(2 * k), till=game.until_it(2 * k + 1))
    for k in (n, n + 1, n + 2):                                         # whoever has the song in his head knows the next ones too
        if k < last + game.length // 7 and game.until_it(k) < 0.9:
            me.press(key, ("arm", game.leg, k, again if k == n else 0), into=game.until_it(k))


def bounce(me, game, key, s, most=7):
    """The board swings on and on, so he knows when it's down the next time, too."""
    wait = s.beat - game.time

    def tap(n, into):
        if key == "mouse":
            me.click(me.hand, ("bounce", s.turn, n), into=into)
        else:
            me.press(key, ("bounce", s.turn, n), into=into)
    if not s.used:
        tap(s.bounces, wait)
    level = s.level if s.used else s.level + 1
    if level < most:
        high = type(game).highest(game, type("Next", (), dict(kind=s.kind, level=level)))
        tap(s.bounces + 1, wait + 0.26 + 2 * (2 * high / 900) ** 0.5)


def seniors(me, game):
    """He bounces as high as he dares, looks who's still dry, sails over there and rolls up again."""
    key = "mouse" if me.clicks else "space"
    s = game.now
    if game.divers:                                                     # everybody in, as fast as he can
        return me.press(key, ("in", len(game.divers)))
    if game.row:                                                        # one tap for everybody who lands on the board, and the ring says when
        for c in game.row:
            if not c.used and -0.1 < c.beat - game.time < 1.5:
                if key == "mouse":
                    me.click(me.hand, ("row", c.n), into=c.beat - game.time)
                else:
                    me.press(key, ("row", c.n), into=c.beat - game.time)
        return
    if not s:
        return
    if s.kind == "thor":
        if s.state == "moon":
            return me.hold(key, "the big one", till=9) if s.asked else None
        return bounce(me, game, key, s) if s.state == "bounces" and s.level < 7 else None
    if s.state == "bounces":
        till, brave = s.beat - game.time, 5 if me.name == "good" else 4 if me.name == "normal" else 3
        if game.time - s.began > 8.5:
            brave = 0
        if s.stops:                                                     # the board stays down and waits, and the key under it says what to do
            n = ("waits", s.bounces, int(s.stood / 1.5))
            if s.level >= brave - 1 or s.level > 1 and me.name == "slow":
                return me.hold(key, n, till=0.9)
            return me.click(me.hand, n) if key == "mouse" else me.press(key, n)
        if s.level >= brave - 1:
            return me.hold(key, ("jump", s.turn), into=till if not s.used else None, till=till + 9)
        return bounce(me, game, key, s, brave - 1)
    if s.state == "skips":
        return me.hold(key, ("duck", s.turn, s.again), till=0.08)
    if s.state != "flies":
        return
    rows, half = max(1, min(5, s.level)), game.half(s.level)
    dry = [f for f in game.fans if not f.wet and not f.host and f.row < rows]
    best = max(range(210, 600, 12), key=lambda x: sum(abs(f.by - x) <= half - 7 * f.row for f in dry) - abs(x - 400) / 900)
    if s.friend:
        best = max(range(284, 530, 12), key=lambda x: sum(abs(abs(f.by - x) - 74) <= half - 7 * f.row for f in dry))
    if me.clicks:
        me.aim(best, 200)
    elif best > s.x + 12:
        me.hold("right", ("over", s.turn), till=9)
    elif best < s.x - 30:
        me.hold("left", ("back", s.turn), till=9)
    fall = max(0, s.v) / 900 + (max(0, s.up + 62) / 480) ** 0.5
    if game.time - s.flown < 0.3 and not s.again:                       # he's off the board, so he lets go
        return me.hold(key, ("jump", s.turn), till=s.flown + 0.1 - game.time)
    there = min((best - game.lands_at(s)) / max(120, s.vx), fall - 0.3)   # he sees where he'd come down
    if there < 0.5:
        me.hold(key, ("splash", s.turn, s.again), into=there, till=9)
