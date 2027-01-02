"""How somebody plays football. tools/people.py says what me can do."""
import math
import random

MIDDLE = 232


def plays(me, game):
    if game.over or not hasattr(game, "receivers"):
        return
    if game.waiting:
        return me.press("space", "the first dive")
    if game.dancing:
        return me.mash("space")
    if game.kicking:
        return kick(me, game, *game.kicking)
    who = next((r for r in game.receivers if r.lit and r.line), None)
    if game.live:
        throw(me, game)
    elif who:
        draw(me, game, who)
    elif game.level > 2 and game.defense:
        defend(me, game)
    elif game.level == 4 and game.holder and not game.stopped:
        run(me, game, game.holder)
    elif game.level == 4 and not game.holder and not game.stopped or game.ball.z > 4 and game.level == 4:
        move(me, game, game.thor, game.ball.x, game.ball.y)


def move(me, game, who, x, y=None):
    """Thor runs after the mouse, or he runs with the arrow keys."""
    if me.clicks:
        return me.aim(x, who.y if y is None else y)
    for ways, far in ((("left", "right"), x - who.x), (("up", "down"), 0 if y is None else y - who.y)):
        if abs(far) > 9:
            me.hold(ways[far > 0], "run", till=abs(far) / who.speed)


def shape(me, game, who):
    """The corners of the line he wants to draw. The coach says that a sharp turn helps, but not everybody read that. After a miss it's on the screen, and in the first year after the first touchdown too."""
    up, x, y = -1 if who.y > MIDDLE else 1, who.x, who.y
    if game.wrong.get("straight", 0) > 1 or game.level == 1 and game.touchdowns:
        me.learns("turn")
    if game.wrong.get("slip", 0) > 1:
        me.learns("round turns")
    if not me.knows("turn", 0.75):
        end = random.randint(120, 220)
        return [(x + end, y + up * random.randint(0, 90))]
    if game.wet and me.knows("round turns", 0.8):
        a = random.choice((40, 90, 140))
        if me.clicks:
            return [(x + a, y), (x + a + 35, y + up * 15), (x + a + 58, y + up * 45), (x + a + 60, y + up * 100)]
        return [(x + a, y), (x + a + 45, y + up * 45), (x + a + 45, y + up * 100)]
    a = random.randint(60, 130)
    return random.choice(([(x + a, y), (x + a, y + up * 100)], [(x + a, y), (x + a + 60, y + up * 100)], [(x + a + 40, y), (x + a - 40, y + up * 80)]))


def draw(me, game, who):
    """One line. The mouse draws it in one go, and the arrow keys corner by corner."""
    if getattr(me, "drawing", None) is not who.line:
        me.drawing, me.corners = who.line, shape(me, game, who)
        if game.others:
            # round the one in the middle, as far away from him as he can
            me.corners = [(x, min(288, max(176, y + (24 if who.y > MIDDLE else -24)))) for x, y in me.corners[:1]] + me.corners[1:]
        me.pen = who.x, who.y
    if not me.thinks(("line", id(who.line)), 0.9):
        return
    chalk = who.line.points[-1]
    if not me.corners or not who.line.chalk > 0:
        if who.line.long < 45:
            me.drawing = None                          # that was too short, so he draws it again
        elif me.clicks:
            me._busy = True                             # he lets go of the button, and that's all
        else:
            me.press("space", ("done", id(who.line)))
        return
    x, y = me.corners[0]
    x, y = min(606, max(20, x)), min(288, max(176, y))
    if me.clicks:
        if not me.hold("mouse", ("line", id(who.line))):
            me.hand = me.pen
            return
        far = math.hypot(x - me.pen[0], y - me.pen[1])
        if far < 6:
            me.corners.pop(0)
        else:
            step = 300 * me.tick / 60
            me.pen = me.pen[0] + (x - me.pen[0]) / far * min(far, step), me.pen[1] + (y - me.pen[1]) / far * min(far, step)
        me.hand = me.pen[0] + random.gauss(0, 1), me.pen[1] + random.gauss(0, 1)
        return
    across, down = x - chalk[0], y - chalk[1]
    if abs(across) < 9 and abs(down) < 9:
        me.corners.pop(0)
    if abs(across) >= 9:
        me.hold("right" if across > 0 else "left", "draw", till=abs(across) / 300)
    if abs(down) >= 9:
        me.hold("down" if down > 0 else "up", "draw", till=abs(down) / 300)


def throw(me, game):
    """He throws when somebody says he's open."""
    if game.ball._trip:
        return
    who = next((r for r in game.receivers if r.bubble), None) or game.coming and game.hint.text and game.hint.who
    if who:
        me.click(who, "throw") if me.clicks else me.press("space", ("throw", who._id))
    elif all(r.went > r.line.long + 90 for r in game.receivers):
        me.click(game.receivers[0], "throw") if me.clicks else me.press("space", "throw anyway")


def kick(me, game, gone, swing):
    """The line is between the goal posts twice every time it goes there and back. He takes the next one that he can still get."""
    was, me.middle = getattr(me, "middle", None), None
    if was and was[0] == game.touchdowns and gone < was[1] + 0.3:
        me.middle = was
    else:
        n = 0
        while swing * (0.25 + 0.5 * n) < gone + me.sees:
            n += 1
        me.middle = game.touchdowns, swing * (0.25 + 0.5 * n)
    me.press("space", ("kick",) + me.middle, me.middle[1] - gone)


def defend(me, game):
    """He stays with their receiver, runs to the cross and jumps when the ball comes down."""
    them, trip = game.receivers[0].guard, game.ball._trip
    if game.cross.alpha and trip:
        move(me, game, game.thor, game.cross.x, game.cross.y)
        jump(me, trip, trip.total - trip.gone - 0.24)
    elif game.holder and game.holder.shirt == "white_shirt":
        if game.holder is not game.rusher:
            them = game.holder
        move(me, game, game.thor, them.x - 16, them.y)


def jump(me, what, into):
    """It says Space on the screen, so the ones with the mouse press it too."""
    me.press("space", ("jump", id(what)), into)


def run(me, game, who):
    """He runs round whoever is in front of him and jumps when one of them bends down."""
    near = [one for one in game.hunters if one.x > who.x - 10 and not one.lying and one.x - who.x < 150]
    bent = [one for one in game.hunters if one.bubble and one.near(who, 100)]
    if bent:
        one = bent[0]
        jump(me, ("dive", one._id, int(one._hush * 10) if one._hush else 0), None)
    if near:
        one = min(near, key=lambda g: g.x)
        move(me, game, who, who.x + 40 if me.clicks else who.x, max(180, min(284, one.y + (60 if one.y < MIDDLE else -60))))
