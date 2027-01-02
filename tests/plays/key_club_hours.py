"""How somebody plays year 4 of Key Club. key-club.py asks this one when it's that year."""


def hours(me, game):
    """Reads the big word of every job, looks at its keys and does it."""
    job = game.job
    if job:
        moved = job.x0 - getattr(me, "place", 0)            # the mouse stays where it is on the screen when the next place slides in
        me.place, me.hand = job.x0, (me.hand[0] + moved,) + tuple(me.hand[1:])
        JOBS[type(job).__name__](me, game, job)


def to(me, job, thing, x, y, near=12):
    """Steers something with the arrows or the mouse."""
    if me.clicks:
        me.aim(job.x0 + x, y)
        return
    dx, dy = x - (thing.x - job.x0), y - thing.y
    if abs(dx) > near:
        me.hold("right" if dx > 0 else "left")
    if abs(dy) > near:
        me.hold("down" if dy > 0 else "up")


def tap(me, game, what, into=None, key="space", at=None):
    """Once, with the key or with the mouse."""
    if me.clicks:
        me.click((game.job.x0 + at[0], at[1]) if at else tuple(me.hand[:2]), what, into=into)     # the sign says a click anywhere is enough
    else:
        me.press(key, what, into=into)


def scrub(me, game, job):
    spots = [one.sx for one in job.dirty if not one.gone]
    if spots:
        at, side = job.hand.x - job.x0, getattr(me, "side", -1)
        if side > 0 and at >= min(560, max(spots) + 30):
            side = -1
        elif side < 0 and at <= max(90, min(spots) - 30):
            side = 1
        me.side = side
        to(me, job, job.hand, 580 if side > 0 else 70, job.hand.y)


def dog(me, game, job):
    if job.phase in ("warn", "pull"):                       # the key hangs there as soon as the dog looks at something
        me.hold("mouse" if me.clicks else "left" if job.side > 0 else "right", job.nr)


def shine(me, game, job):
    out = [one for one in job.out if not one.inside]
    if out:
        to(me, job, job.hand, min(out, key=lambda one: abs(one.x - job.hand.x)).x - job.x0, 236)


def waltz(me, game, job):
    to(me, job, job.hand, job.where(), 238, 20)


def fives(me, game, job):
    for one in job.kids:
        t = job.time - one.at_time
        if one.got is None and 0.02 < t < one.long + 0.1:
            tap(me, game, one, None, ("left", "up", "right")[one.col], (job.spots[one.col], 220))
            return


def push(me, game, job):
    turn = 2 * 3.14159
    soon = (-job.phase % turn) / turn * job.beat
    if soon > job.beat - 0.2:
        soon -= job.beat                                    # it's just over, and somebody who's late presses now
    tap(me, game, int((job.phase + soon / job.beat * turn) / turn + 0.5), soon)


def jump(me, game, job):
    if job.done or job.pressed is not None:
        return
    which, left = job.flight, (job.long if job.on != job.to else job.low) - job.t
    if job.late > 0 and job.on == job.to:
        which, left = job.flight - 1, -job.t
    tap(me, game, which, left - 0.07)


def sled(me, game, job):
    if job.clocks:
        to(me, job, job.hand, 210, job.clocks[0].py + 36)


def fly(me, game, job):
    if job.clocks and job.y + job.vy * 0.22 > job.clocks[0].py - 22:
        me.hold("mouse" if me.clicks else "space")


def pickup(me, game, job):
    if job.clocks:
        one = job.clocks[0]
        tap(me, game, one, (one.px - 206) / -one.vx1 - 0.34)


def spout(me, game, job):
    if job.clocks:
        to(me, job, job.hand, job.clocks[0].px, 140)


def stage(me, game, job):
    for one in job.kids:
        soon = (one.x - job.thor.x) / 82
        if one.got is None and -0.2 < soon < 1:
            tap(me, game, one, soon)
            return


JOBS = {"Bus": scrub, "Whale": scrub, "Dog": dog, "Chase": dog, "Shine": shine, "Waltz": waltz, "Fives": fives, "Push": push, "Mud": push,
        "Jump": jump, "Bunch": jump, "Sled": sled, "Fly": fly, "Pickup": pickup, "Spout": spout, "Stage": stage}
