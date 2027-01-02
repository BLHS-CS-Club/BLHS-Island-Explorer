"""How somebody plays the AAPI Club's four games. tools/people.py says what me can do."""
import random


def plays(me, game):
    {1: row, 2: poles, 3: waves, 4: drummer}.get(game.level, row)(me, game)


SPOTS = {"up": (384, 228), "down": (384, 284), "left": (352, 258), "right": (416, 258)}


def row(me, game):
    """Does what his neighbor does when it gets to him. Later on he knows it, and then he does what the light shows."""
    if game.alone and not game.answered or game.unled:
        what = "first %s" % game.teaches if game.alone else "the last"
        if (game.unled or getattr(game, "first_key", False)) and me.thinks(what, 0.4):
            hit(me, game.teaches or "up", what)
        return
    for m in game.waves:                               # he sees the next one come while he's still doing this one
        into = m.due - game.time
        if m.done is None and into > -game.late(m):
            hit(me, m.kind, "%s %.2f" % (m.kind, m.due), into)


def hit(me, kind, what, into=None):
    if me.clicks:
        me.click(SPOTS[kind], what, into=into)
    else:
        me.press(kind, what, into=into)


def steer(me, y, now, near=8):
    """Up and down with the keys, or he points where he wants to go."""
    if me.clicks:
        me.aim(320, y)
    elif abs(y - now) > near:
        me.hold("down" if y > now else "up", "lane %d" % (y / 16), till=(abs(y - now) - 6) / 165)


DARES = {"slow": 0.25, "normal": 0.55, "good": 0.9}
ROOM = {"slow": 0.42, "normal": 0.24, "good": 0.13}


def poles(me, game):
    """In, turn around as often as there's time for, sometimes over the shut poles, and out."""
    if game.does_ in ("ouch", "sits", "flies", "waits"):
        return
    if game.running:
        n = game.spot
        there = next((p for p in game.pairs if p.n == n // 2), None)
        return steps(me, "up" if n % 2 == 0 and there and there.shut_ else "right", "run %d" % n)
    if not game.moves_on:
        what = "first %d %d" % (game.spot, game.turns)
        if game.tip.text and me.thinks(what, 0.4):
            steps(me, "space" if game.spot == 7 and not game.turns else "right", what)
        return
    pair, way = game.inside(), getattr(me, "way", 1)
    if not pair:
        if game.red and game.red.red:
            way = 1 if game.red.x > game.thor.x else -1
        if not 1 <= game.spot + way <= 13:
            way = -way
        me.way = way
        there = game.inside(game.spot + way)
        part, beat = there.part(), game.beat
        soon = (3 - part if part >= 2 else -part) * beat
        trip = "%d %d" % (there.n, int(game.phase * 3 - there.late * there.n) // 3 + (part >= 2))
        if there.left() > 0.7 or part >= 2:
            steps(me, "right" if way > 0 else "left", "in " + trip, into=soon)
            plans(me, trip, way)                                       # he knows the whole trip before he hops in
        return
    left = pair.left()
    if pair.rests > game.time:
        left = 9
    if left < 0:
        return
    trip = "%d %d" % (pair.n, int(game.phase * 3 - pair.late * pair.n) // 3)
    plans(me, trip, way)
    free = game.until_ - game.time
    if left - max(0, free) > 0.27 + 0.07 + ROOM[me.name]:
        return steps(me, "space", "turn %s %d" % (trip, game.turns % 4), into=free)
    if not hasattr(me, "dared"):                                        # the small python in the browser has no __dict__ you can write into
        me.dared = {}
    dares = me.dared
    if trip not in dares:
        dares[trip] = random.random() < DARES[me.name] and game.teach and pair.jumps < 3 and game.time - game.clock_from < 82
    if dares[trip] and (getattr(me, "kind", "") != "beginner" or "Jump" in game.tip.text):   # he does what the key in front of him says
        return steps(me, "up", "jump " + trip, into=left - 0.2)
    if not 1 <= game.spot + way <= 13:
        way = me.way = -way
    steps(me, "right" if way > 0 else "left", "out " + trip, into=free)


def plans(me, trip, way):
    for n in range(4):
        steps(me, "space", "turn %s %d" % (trip, n), into=9)
    steps(me, "up", "jump " + trip, into=9)
    steps(me, "right" if way > 0 else "left", "out " + trip, into=9)


def steps(me, key, what, into=None):
    """One step, with a key or with the mouse: on him, over his head, or on the side he should go to."""
    if not me.clicks:
        return me.press(key, what, into=into)
    game = me.game
    x = (game.pier_x if game.running else game.x_of)(game.spot)
    to = {"space": (0, -32), "up": (0, -95), "left": (-46, -32), "right": (46, -32)}[key]
    me.click((x + to[0], (236 if game.running else 226) + to[1]), what, into=into)


def waves(me, game):
    """Leans forward down the wave and sits up before the bottom. A slow one goes by the key that says hold or let go."""
    key = "mouse" if me.clicks else "space"
    if me.name == "slow" and game.part in ("sea", "hook", "morning", "last"):
        if game.tip.text.endswith("Hold") and (game.tip.now or game.down):
            me.hold(key, "down")
        return
    if game.part == "calm":
        wait = game.stroke_at + 0.55 - game.time
        if me.clicks:
            return me.click((320, 200), "stroke %d" % game.strokes, into=wait)
        return me.press("space", "stroke %d" % game.strokes, into=wait)
    if game.part == "slide":
        if not me.thinks("tail", 0.12) if game.tail_up > 0.05 else True:
            me.hold(key, "whale")
        return
    if game.part == "last":
        if game.ride < 0.5 or getattr(me, "low", False) and game.ride < 0.62:
            me.low = True
            return me.hold(key, "surf")
        me.low = False
        return
    if game.part not in ("sea", "hook", "morning"):
        return
    ahead = game.x + max(120, game.fast) * (me.sees + 0.075) * {"slow": 0.5, "normal": 0.65, "good": 0.8}[me.name]
    s = game.slope(ahead)
    if s > 0.08 or (game.flying and s > 0):
        me.hold(key, "down")


def drummer(me, game):
    """Hits the drum when the paddles are in front, and ducks or lifts them where he has to."""
    if game.part == "bay":
        if game.last_hit:
            me.press("space", "boom")
        elif game.moves_on:
            me.press(("up", "left", "space", "right", "down")[game.done % 5], "move %d" % game.done, into=game.last + 0.5 - game.time)
        return
    need, into, till, what = 0, 0, 9, "asked"
    if game.asks in (-1, 1):
        need = game.asks
    elif game.funny:
        need, what = (0, -1, 0, 1)[int(game.time / 0.55) % 4], "funny %d" % (game.time / 0.55)
    else:
        # a slow one goes by the key over Thor's head, which gets bright a bit too soon and says when to let go
        room, wide = {"slow": (0.45, game.far()), "normal": (0.24, 32), "good": (0.2, 32)}[me.name]
        for gate in game.gates:
            begins, ends = [(gate.x + side * wide - game.way - 432) / max(120, game.fast) for side in (-1, 1)]
            if game.waited:                             # the boat stands in front of it and the key is bright
                begins = room - 1
            if ends + (0.1 if me.name == "slow" else room) > 0:
                if begins - room < (1.85 if me.name == "slow" else 1.1):
                    need, into, till, what = gate.need, begins - room, ends + (0.1 if me.name == "slow" else room), "gate %d" % gate.x
                break
    if me.clicks:
        # the hand is on its way before the bridge is there, because the dragon ducks first
        me.aim(320, {0: 170, 1: 112, -1: 228}[need if into < me.sees + 0.12 and till > me.sees * 0.6 else 0])
    elif need:
        me.hold("down" if need < 0 else "up", what, into=into if what[0] == "g" else None, till=till)
    if game.part == "sprint":
        me.mash("space") if not me.clicks else me.click((320, 170), "fast %d" % game.hits)
    elif (not need or into > 0.12) and not game.pose:
        wait = game.last + game.ready - game.time
        if me.clicks:
            me.click((320, 170), "drum %.2f" % game.last, into=wait)
        else:
            me.press("space", "drum %.2f" % game.last, into=wait)
