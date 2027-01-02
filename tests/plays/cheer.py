"""How somebody plays cheer. tools/people.py says what me can do."""
import random


def plays(me, game):
    (stand, hill, one_dot, paws)[game.level - 1](me, game)


# ---- the first year: catch what they yell and shout back on the beat

def stand(me, game):
    from stand import BEAT, SPEED
    if game.done:
        if game.score and me.thinks("the cards", 2.4):
            me.press("space", "roar")
        return
    if game.now:
        return shout(me, game, ("now", game.beat > 100), None)
    if game.time < game.cough:
        return
    # he runs to the word that comes down next
    coming = [w for w in game.words if w.beat > game.beat - 0.5]
    if coming:
        word = min(coming, key=lambda w: w.beat)
        # the three spots of BUILD THE HILL are there together, so he looks once and runs along
        if me.thinks(("sees", word.row), 0.12):
            far = word.x - game.thor.x
            if me.clicks:
                me.aim(word.x, 200)
            elif abs(far) > 14:
                me.hold("right" if far > 0 else "left", ("run", word.turn), till=abs(far) / SPEED)
    if game.quiet:
        me.then = None
        return
    if me.slow > 1.2:
        # somebody slow shouts when there's something in it, and doesn't think about the beat
        if game.full:
            shout(me, game, ("some", game.shouted), None)
        return
    # he shouts one beat after he has caught it, and he knows that before it's there
    then = getattr(me, "then", None)
    if then is None or game.beat > then + 0.4:
        then = me.then = int(game.beat) + (1 if game.beat % 1 < 0.5 else 2) if game.full else word.beat + 1 if coming else None
    if then and (game.full or game.beat < then - 0.3):
        shout(me, game, then, (then - game.beat) * BEAT)


def shout(me, game, what, into):
    if me.clicks:
        me.hold("mouse", ("shout", what), into=into)
    else:
        me.press("space", ("shout", what), into=into)


# ---- the second year: thrown up a hill

def hill(me, game):
    if game.done:
        return
    if game.state == "hands":
        if not game.on.goats and not game.quick():
            me.hold("mouse" if me.clicks else "space", ("five", game.throws), till=game.deep() + 0.06 - (game.dip or 0))
    elif game.state == "down":
        if game.next and game.next.part != "kids" and me.knows("left and right in turn", 0.8):
            way = "right" if game.next.x > game.x else "left"
            if me.clicks:
                me.hold("mouse", ("slap", game.leg))
            else:
                me.press(way, ("slap", game.leg))
    elif game.state == "air":
        if not game.tricked and not game.lost and (game.still > 0 or game.v > -300):
            what, into = ("seven", game.throws), None if game.still > 0 else game.v / 1383 / game.pace
            if me.clicks:
                me.hold("mouse", what, into=into)
            else:
                me.press("space", what, into=into)
        if game.next and not game.lost:
            there = game.next.spot()
            if me.clicks:
                me.aim(there, 200)
            elif abs(there - game.x) > 12:
                me.hold("right" if there > game.x else "left")


# ---- the third year: the dot that's missing

class Him:
    """Where he is, for me.go. Thor's pom goes to the hole, and not his feet."""
    walls = ()


def one_dot(me, game):
    him = Him()
    him.x, him.y, him.speed = game.px, game.py, 226
    view = Him()
    view.me = him
    if game.part in ("line", "team"):
        name = game.row[0]
        if game.beat < game.ready - 1 and name not in ("shark", "back") and not game.ghost.alpha:
            return
        # he looks at the picture until he sees what's missing, or until the white ring is there
        if not (game.ghost.alpha and me.thinks(("glows", name), 0.15) or me.thinks(("hole", name), 0.8)):
            return
        x, y = game.hole
        if me.clicks:
            return me.aim(x, y - 65)
        me.game = view
        me.go(x, y, near=9)
        me.game = game
    elif game.part == "runs":
        y = game.hook[1] + 65 if hasattr(game, "hook") else game.py
        if me.clicks:
            me.aim(game.px + 60, y - 65)
        elif abs(y - game.py) > 9:
            me.hold("down" if y > game.py else "up", "rope", till=abs(y - game.py) / 118)
        for p in game.puddles:
            into = (p.x - game.px + 18) / 330 - 0.5
            if not p.done and into < 1.5:
                me.press("space", p, into=into)
        if game.last_call:
            me.press("space", "rope")
    elif game.part == "end" and not game.pressed and game.big.y:
        me.press("space", ("pull", int(game.big.y)))


# ---- the last year: holes in a ring

def paws(me, game):
    """She tips and he pushes there, she lands and he pushes that paw, and on EIGHT he lets go."""
    left, mid, right = ((game.hands - 110, 240), (game.hands, 240), (game.hands + 110, 240)) if me.clicks else ("left", "space", "right")

    def presses(where, what, into=None):
        if me.clicks:
            me.click(where, what, into=into)
        else:
            me.press(where, what, into=into)

    def holds(where, what, into=None, till=None):
        if me.clicks:
            me.aim(*where)
            me.hold("mouse", what, into=into, till=till)
        else:
            me.hold(where, what, into=into, till=till)

    count = 60 / 132
    if game.part == "dark":
        holds(mid, "first", till=0.6 - game.bend)
    elif game.part == "dip":
        if game.let_go is None:
            holds(mid, ("dip", game.tries), till=(game.eight - game.beat) * count)
    elif game.part == "air" and game.land:
        presses(mid, ("catch", game.land), into=(game.land - game.beat) * count)
    elif game.part == "hops" and game.hop:
        side, at, i = game.hop
        soon = (at - game.beat) * count
        if me.clicks:
            # with the mouse only the moment counts, so the hand stays where it is
            me.hold("mouse", ("hop", i), into=soon, till=soon + 0.1)
        else:
            me.press("left" if side < 0 else "right", ("hop", i), into=soon)
    elif game.part == "under":
        far, left_over = game.light_x - game.hands, (game.land - game.beat) * count
        if me.clicks:
            me.aim(game.light_x, 240)
        elif abs(far) > 14:
            me.hold("left" if far < 0 else "right", far < 0)
        if left_over < 0.8:
            if me.clicks:
                me.hold("mouse", "last", into=left_over, till=left_over + 0.2)
            else:
                me.press("space", "last", into=left_over)
    elif game.part == "stand" and not game.falling:
        ahead = {"slow": 0.15, "normal": 0.25, "good": 0.32}.get(me.name, 0.25)
        tips = game.tilt + game.turning * ahead
        if abs(tips) > (4 if me.name == "good" else 5):
            holds(left if tips < 0 else right, tips < 0)
