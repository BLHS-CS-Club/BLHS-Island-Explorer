"""How somebody plays the four basketball games. tools/people.py says what me can do."""


def plays(me, game):
    if game.reads:                                     # big words over the people, and the game goes on while he reads them
        me.thinks(game.reads, 0.25 * len(game.reads.split()))
    if game.level > 2 and game.party:                  # they've won, and all of them jump
        me.won = True
        return None if game.thor.since else tap(me, ("the party", round(game.time)))
    (shootout, one_on_one, last_seconds, playoff)[game.level - 1](me, game)


def shoot(me, who, what, into=None):
    """Holds the button until he's all the way up there. He can see him go up, so he knows when that is."""
    left = who.rise + who.hang / 2 - (who.since or 0)
    if not who.floats or left > 0.05:                  # the first time he waits up there, and the sign says "Let go!"
        me.hold("mouse" if me.clicks else "space", what, into=into, till=left if into is None else into + left)


def tap(me, what):
    """Only a short push. With the ball that's a fake, and without it a jump."""
    me.hold("mouse", what, till=-1) if me.clicks else me.press("space", what)


def run(me, game, x):
    """Runs there with the arrow keys, or points where he wants to go. True once he's there."""
    far = x - game.thor.x
    if me.clicks:
        me.aim(x, 250)
        return abs(far) < 14
    held = next((key for key in ("left", "right") if me.down.get(key, 0) > me.now and ("hold", key, "run") in me._wants), None)
    if not held and abs(far) < 14:
        return True
    key = held or ("right" if far > 0 else "left")
    me.hold(key, "run", till=(far if key == "right" else -far) / 215)
    return False


def stop_and_shoot(me, game, x):
    """Runs there and already knows that he's going to shoot as soon as he stands."""
    thor = game.thor
    there = thor.x > x - 14 or run(me, game, x)
    far = (x - thor.x) / 215
    if there or far < 0.5:
        shoot(me, thor, (me._name(thor.ball), "shot"), None if there else far + 0.1)


def defend(me, game, him, close=44):
    """Stays close to somebody with the ball, and jumps when he does. When it's only a fake he sees that he comes right back down."""
    if close:
        run(me, game, him.x - close)
    if (him.since or him.lifts) and not him.faking and not game.thor.since:
        tap(me, (me._name(him.ball), him.lifts or round(game.time - him.since, 1)))


# ---- year 1

def shootout(me, game):
    who = game.shooter
    if who.ball and me.thinks(who.who, 0.6) and not who.faking:
        me.ball = who.ball
        shoot(me, who, who.ball)
    if game.blown and getattr(me, "ball", None) and getattr(me.ball, "worth", 0) == 20:
        me.won = me.ball.scored


# ---- year 2

def one_on_one(me, game):
    thor, him = game.thor, game.guard
    if him.ball:
        me.thinks((me._name(him.ball), "watches him"), 9)      # it could be a real jump at any moment
        return defend(me, game, him, close=0)
    if not thor.ball:
        return
    if thor.since and not thor.faking and getattr(me, "aims", None) is thor.ball:
        return shoot(me, thor, (me._name(thor.ball), "shot"))
    if not him.bubble and not game.faked:
        return
    if thor.since and thor.faking:
        me.faked = thor.ball
    faked = getattr(me, "faked", None) is thor.ball
    words = me.words = him.bubble[0] if him.bubble else me.words      # they go away when Thor jumps, but he has read them
    if not me.thinks((words, me._name(thor.ball)), 0.4 + 0.25 * len(words.split())):
        return
    if "fake" not in words and not faked:
        return tap(me, thor.ball)
    if faked and game.can_run and him.since:
        if me.clicks:
            me.hold("mouse", (me._name(thor.ball), "run"))
        return run(me, game, 560)
    if not (thor.since and thor.faking):
        me.aims = thor.ball
        shoot(me, thor, (me._name(thor.ball), "shot"))


# ---- year 3

def last_seconds(me, game):
    thor, him, now = game.thor, game.guard, game.game
    if game.contest:
        return dunks(me, game) if game.ticks or me.thinks("dunks", 2) else None
    if not me.thinks((now["team"], len(game.won), now in getattr(me, "seen", ())), 0.3 * len(now["what"].split())):
        return
    if game.catching or "catch" in now and not game.live:
        return run(me, game, game.cross.x)
    if "theirs" in now:
        me.won = getattr(me, "won", False) or False
        if him.ball and game.plate.text == "[space] Jump" and game.plate.now:      # the key gets bright when he really jumps
            return tap(me, (me._name(him.ball), "jump"))
        return run(me, game, him.x - 44) if him.ball and not thor.since else None
    if "putback" in now:
        if game.bounced and not thor.since:
            return tap(me, "put it back")
        return None if thor.since else run(me, game, 505)
    if "steal" in now and him.ball:                    # he waits next to him until he turns around with the ball
        if him.x - thor.x > 62:
            return run(me, game, him.x - 44)
        return tap(me, ("take it", game.turns)) if him.face == "west" and game.live else None
    if "mate" in now:
        return tap(me, ("pass", game.turns)) if game.free and thor.ball else None
    if not thor.ball or thor._trip:
        return
    if thor.since and thor.faking:
        me.faked = thor.ball
    faked = getattr(me, "faked", None) is thor.ball
    if "free" in now or "heave" in now or "catch" in now:
        return shoot(me, thor, thor.ball)
    if "under" in now:
        if not faked:
            return tap(me, thor.ball)
        if thor.x < 480:
            return run(me, game, 540)
    elif not thor.since:
        return stop_and_shoot(me, game, now.get("spot", 520))
    if not (thor.since and thor.faking):
        shoot(me, thor, (me._name(thor.ball), "shot"))


def dunks(me, game):
    """Runs to the cross, jumps there, and holds on until he's at the rim."""
    thor, side = game.thor, game.side
    jump = "mouse" if me.clicks else "space", ("dunk", game.shots, side)
    if game.flight:
        if thor.ball:
            me.hold(*jump, till=thor.rise + 0.12 - thor.since)
        return
    if me.clicks:
        me.aim(320 + 300 * side, 250)
    else:
        me.hold("right" if side > 0 else "left", "run")
    if thor.ball:
        into = (game.cross.x - thor.x) * side / 215
        me.hold(*jump, into=into, till=into + 0.5 + abs(game.cross.x - 320 - 222 * side) / 480)


# ---- year 4

def playoff(me, game):
    """He does what the key over his head says, and when it gets bright he sees that too."""
    thor, him, says = game.thor, game.them, game.plate.text
    if not me.thinks("what the key says", 1):
        return
    if game.state == "theirs":
        return defend(me, game, him, 60)
    if thor.since and not thor.faking and thor.ball:
        return shoot(me, thor, (me._name(thor.ball), "shot", game.returns, game.turn))
    if "Run" in says:
        return run(me, game, 548 if game.state != "loose" else game.loose.x)
    if "Pass" in says and me.thinks(("she wants it", game.turn, game.returns), 0.4):
        return tap(me, ("pass", game.turn, game.returns))
    if "Tap" in says and not thor.since:
        return tap(me, ("fake", game.turn, game.returns, round(game.time)))
    if "Hold" in says and not thor.since:
        shoot(me, thor, (me._name(thor.ball), "shot", game.returns, game.turn))
