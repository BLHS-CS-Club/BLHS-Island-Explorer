"""How somebody plays baseball. tools/people.py says what me can do."""
import random


def plays(me, game):
    (tryout, catcher, outfield, final)[min(game.level, 4) - 1](me, game)


def swing(me, what, into):
    me.click((324, 226), what, into=into) if me.clicks else me.press("space", what, into=into)


def tryout(me, game):
    """Holds the ring on the good ones and swings. Not everybody sees that a ball is bad, and the first slow one gets everybody."""
    p = game.next_ball()
    if not p or game.busy:
        return
    if p.kind == "golf" or p.n == 45 and p.far > 0.9:
        return swing(me, ("wait", p.kind, p.n), None)
    if p.kind == "slow" and not me.knows("slow one", 0.15) and not getattr(me, "fooled", None):
        if p.time > 0.8:
            me.fooled = p.n
            swing(me, (p.n, "too early"), 0)
        return
    if p.kind not in ("song", "last") and p.far > 0.2 and (p.good or p.far < 0.6):
        if not hasattr(p, "seen"):
            miss = {"slow": 15, "normal": 9, "good": 5}[me.name]
            p.seen = p.to[0] + random.gauss(0, miss), p.to[1] + random.gauss(0, miss)
        x, y = max(262, min(386, p.seen[0])), max(178, min(268, p.seen[1]))
        if me.clicks:
            me.aim(x, y)
        elif abs(x - game.hand.x) > 9:
            me.hold("right" if x > game.hand.x else "left")
        elif abs(y - game.hand.y) > 9:
            me.hold("down" if y > game.hand.y else "up")
    if p.far < 0.45 or not p.good and me.knows(("bad", p.n), {"slow": 0.7, "normal": 0.85, "good": 0.96}[me.name]):
        return
    # with the mouse he clicks wherever he is, so that's as quick as a key
    me.press("space", p.n, into=p.left)


# ---- behind the plate

def glove(me, game, x, y):
    """Puts the glove there, with the mouse or in steps with the arrow keys."""
    if me.clicks:
        return me.aim(x, y)
    cell = [max(-1, min(1, round((a - b) / c))) for a, b, c in zip((x, y), (322, 156), (92, 88))]
    for (less, more), want, now in zip((("left", "right"), ("up", "down")), cell, game.cell):
        if want != now:
            me.press(more if want > now else less, (id(game.ball), game.held, game.part, less, now))


def catcher(me, game):
    b = game.ball
    if game.part == "sky":
        if game.dot.scale > 0.12:
            glove(me, game, *game.spot)
    elif game.shown and not game.held:                 # the ring says where the glove should be
        glove(me, game, *game.shown)
    elif game.part == "choose":
        # he shows where he swings, and now and then somebody mixes it up
        high = (game.zone == "high") == me.knows(("side", game.strikes, game.outs, game.zone), {"slow": 0.95, "normal": 0.94, "good": 0.98}[me.name])
        if not game.swung and me.thinks(("he shows it", game.zone, game.strikes), 0.3):
            glove(me, game, 322, 250 if high else 70)
    elif b and not b.over:
        # nobody sees where it goes before it's halfway there, and a curve fools him for longer
        if b.touched and b.far > 0.05 or b.far > (0.66 if b.bend[0] else 0.4) and not (b.dirt and b.far < 0.5):
            glove(me, game, *b.goal)
    elif game.held and game.part == "home":
        if game.slider:                                # touch him with it before he's there
            glove(me, game, game.slider.x + 60, 250)
    elif game.held and game.part == "throw":
        if me.thinks(("he runs", id(b)), 0.15):
            me.click(me.hand, ("throw", id(b))) if me.clicks else me.press("space", ("throw", id(b)))
    elif game.held:
        glove(me, game, 322 + max(-30, min(30, game.x - 322)), 156 + max(-28, min(28, game.y - 156)))


# ---- center field

def run(me, x, far, near=10, speed=250):
    """Runs there with the arrow keys, or after the mouse. far is how much of the way is left."""
    if me.clicks:
        me.aim(x, 200)
        return
    held = next((k for k in ("left", "right") if me.down.get(k, 0) > me.now and ("hold", k, "run") in me._wants), None)
    if held or abs(far) > near:
        key = held or ("right" if far > 0 else "left")
        me.hold(key, "run", till=(far if key == "right" else -far) / speed)


def leap(me, spot, what, into=None):
    me.click(spot, what, into=into) if me.clicks else me.press("space", what, into=into)


def outfield(me, game):
    b = game.ball
    if not b or b.state != "flies" or not game.free or not me.thinks(("ball", b.ball._id), .1):
        return
    x = b.to                                           # the ring or the shadow says so
    off = x - (game.raft.middle()[0] if game.part == "boat" else game.thor.x)
    run(me, x, off)
    if b.high > 100 and abs(off) < 90:
        high = b.high > 150
        leap(me, (x, 200), ("jump", b.ball._id), b.left - (.58 if high else .34))
        if high and game.z > 14:
            leap(me, (x, 200), ("kick", b.ball._id), b.left - .28)


# ---- the state final

def final(me, game):
    """He looks at the glove, and at the hand to know how fast it is. A curve still fools him now and then."""
    if game.part == "wave":
        me.mash("right")
        return
    if game.part == "plate":
        me.press("space", "home")
        return
    if game.part == "clap":
        me.mash("space")
        return
    p = game.pitch
    if p and p.swung or game.leave.alpha:              # "Let it go"
        return
    plate = game.tip.text[1:].split("]")[0]            # the key over his head is there before the ball
    if plate and not game.first:
        into = p.left if p and not p.over else 9
        if me.clicks:
            me.click((402, 128 if plate == "up" else 170), game.count.text, into=into)
        else:
            me.press(plate, game.count.text, into=into)
        return
    if not p or p.over:
        if me.clicks:
            me.aim(402, game.mitt.y - 15)              # the glove is there before the ball
        return
    if p.out and me.knows(("far", p.n), {"slow": 0.6, "normal": 0.85, "good": 0.97}[me.name]):
        return
    high = p.high
    if game.first:
        # the first two stay there until somebody swings at them, so whoever was too early swings again
        if p.left < 0:
            me.click((402, 128 if high else 170), "first", into=None) if me.clicks else me.press("up" if high else "down", "first", into=None)
        return
    if p.kind == "curve" and not me.knows(("curve", p.n), {"slow": 0.65, "normal": 0.8, "good": 0.95}[me.name]):
        high = True
    if me.clicks:
        me.click((402, 128 if high else 170), p.n, into=p.left)
    else:
        me.press("up" if high else "down", p.n, into=p.left)
