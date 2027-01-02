"""How somebody plays choir. tools/people.py says what me can do."""
import math
import random


def plays(me, game):
    {1: street, 2: flight, 3: stairs, 4: window}[game.level](me, game)


def notes_to(me, game, start, y, what, when):
    """One press for every note up or down, from there to there. He reads ahead, so his fingers only have to be quick enough."""
    now, there = round((238 - start) / 22), round((238 - max(62, y)) / 22)
    way = 1 if there > now else -1
    for i, n in enumerate(range(now, there, way)):
        me.press("up" if way > 0 else "down", (what, n), into=when + i / me.fast - 0.05)


def street(me, game):
    """He looks where the next window is, and stays away from the ones where somebody's asleep."""
    x = game.tip.x
    if game.square_time:
        dark = [b for b in game.bulbs if b.picture == "bulb"] if not game.home else []
        if dark:
            b = min(dark, key=lambda b: abs(b.x - game.tip.x) + abs(b.y - b.z - game.tip.y))
            dx, dy = b.x - game.tip.x, b.y - b.z - 8 - game.tip.y
            if me.clicks:
                return me.aim(b.x, b.y - b.z - 8)
            if abs(dx) > 9:
                me.hold("right" if dx > 0 else "left", "tree", till=abs(dx) / 300)
            if abs(dy) > 9:
                me.hold("down" if dy > 0 else "up", "tree up", till=abs(dy) / 300)
        return
    here = game.tip.y if game.wanted is None else game.wanted
    if not game.lights and game.stuck > 1.5 and game.hint.text and not me.clicks:
        # the street stands still, and the key at the end of his voice says where he has to go
        return me.press(game.hint.text[1:].split("]")[0], "the key")
    howls = [h for h in game.standing if hasattr(h, "at") and h.x - 20 < x + 26 < h.right]
    if howls:
        # he goes along the dog's line, and he looks a little ahead
        y = howls[0].at(x + 26 * me.slow)
        if game.hint.text and me.fast < 4 and not me.clicks:
            # somebody slow doesn't read the line, he keeps the key down that hangs at the end of his voice
            key = game.hint.text[1:].split("]")[0]
            return me.hold(key, "dog " + key)
        return me.aim(x, y) if me.clicks else notes_to(me, game, here, y, round(x / 14), -1)
    rows = [w for w in game.ahead if w.mine and x - 60 < w.x - w.half + 16 < x + 330]
    good = [w for w in rows if w.kind != "baby" and not w.lit and not w.past]
    sleeps = [w for w in rows if w.kind == "baby" and not w.past and w.x < x + 150]
    if sleeps and (not good or good[0].x > sleeps[0].x + 20):
        baby = sleeps[0]
        if abs(baby.y - here) < 40:
            y = baby.y + (46 if baby.y < 150 else -46)
            return me.aim(x, y) if me.clicks else notes_to(me, game, here, y, me._name(baby), -1)
        return
    if not good:
        return
    if good[0].kind == "lamp":
        # the lamps he follows, and he looks a little ahead
        there = next((w for w in good if w.x > x + 20 * me.slow), good[-1])
        return me.aim(x, there.y) if me.clicks else notes_to(me, game, here, there.y, me._name(there), -1)
    # he's still in a wide one, so he stays there until it's over
    now = [w for w in rows if w.lit and w.half > 16 and w.x + w.half - 8 > x]
    if me.clicks:
        return me.aim(x, now[0].y if now else good[0].y)
    notes_to(me, game, here, good[0].y, me._name(good[0]), (now[0].x + now[0].half - 8 - x) / 109 if now else -1)
    if len(good) > 1 and good[1].kind == "window":
        notes_to(me, game, good[0].y, good[1].y, me._name(good[1]), (good[0].x - good[0].half + 6 - x) / 109)


def flight(me, game):
    """One side after the other, and both when the next dock is higher. How early he changes sides is different every time."""
    left, right = game.halves
    now = getattr(me, "side", 0)
    if not hasattr(me, "low"):
        me.side, me.low, me.mark = 0, 0.9, 0
    here, other = game.halves[now], game.halves[1 - now]
    if here.air < me.low and other.air > 0.7 or here.out > 0:
        me.side = now = 1 - now
        me.low = max(0.35, random.gauss(0.95, 0.2 * me.slow))
        here, other = other, here
    sides = [now]
    ahead = 0.9 * me.slow
    docks = [d for d in game.open + game.docks if d.people] if False else [d for d in game.open if d.people and d.second > game.way - 0.9]
    if game.flies and docks:
        due = docks[0].second - game.way
        there = game.high if due < ahead else game.high - 20 * (due - ahead) * 0.6
        if there < docks[0].high - 6 and min(left.air, right.air) > 0.45:
            sides = [0, 1]
    if 50 < game.way < 70 and game.high + game.fast * 0.5 > 50:
        sides = [now]
    for i, h in enumerate(game.halves):
        if h.hiccups and (game.halves[1 - i].air > 2.3 or h.quiet > 0.2):
            sides = [1 - i]
            me.side = 1 - i
    if me.clicks:
        me.aim(game.sx + (0 if len(sides) == 2 else (-90, 90)[sides[0]]), game.sy - 40)
        me.hold("mouse", "sing")
    else:
        for i in sides:
            me.hold(("left", "right")[i], ("sing", i))


UPSTAIRS = (283, 250, 225, 204, 184, 166, 151, 136, 119)


def stairs(me, game):
    """The next lights tell him where to go. He sees them as soon as they run, up to three ahead, and on the beat he presses the key."""
    if game.falls:
        return
    if game.free:
        # three pairs of lights run along his step, so he sees three beats ahead, and the key over him says which way
        at, up = game.thor.stair, game.climbs
        for beat in range(int(game.beat) + 1, int(game.beat) + 4):
            up = at < 2 or up and at < 8
            if not me.knows(("solo", beat), 0.85):
                continue
            at += 1 if up else -1
            if me.clicks:
                me.click((420, UPSTAIRS[at]), ("solo", beat), into=game.seconds_to(beat))
            else:
                me.press("up" if up else "down", ("solo", beat), into=game.seconds_to(beat))
        return
    at = game.thor.stair
    for n in game.notes[:3]:
        left = game.seconds_to(n.beat)
        if left > 3.2 * 60 / game.tempo and not game.patient:
            break
        if game.patient:
            # the first three lights wait for him, and the key over him is bright until he has done it
            if n is not game.notes[0]:
                break
            left = None if left < 0.05 else left
        way = n.step - at
        if me.clicks:
            me.click((420, UPSTAIRS[n.step]), id(n), into=left)
        else:
            me.press("up" if way > 0 else "down" if way < 0 else "space", id(n), into=left)
        at = n.step


def window(me, game):
    """He looks for the ring that's off the most and turns it back, and he lets go a little early because it rolls on."""
    if game.flies:
        # the glass ship goes to the closest seats that are still dark, first across and then up or down
        x, y = game.dark_seats()
        if me.clicks:
            return me.aim(x, y)
        dx, dy = x - game.sailor.x, y + 84 - game.sailor.y
        key, far = ("right" if dx > 0 else "left", abs(dx)) if abs(dx) > 50 else ("down" if dy > 0 else "up", abs(dy))
        return me.hold(key, ("fly", len(game.awake), key), till=far / 280)
    ring = game.rings[game.pick]
    if not game.going or ring.sits:
        return
    off = ring.off()
    side = 280 if off > 0 else 360                          # he stays close to the middle, so it's never far to the other side
    if game.bar is not None:
        if me.clicks:
            return me.click((side, 132), ("bar", game.bar, ring.n, off > 0))
        return me.press("left" if off > 0 else "right", ("bar", game.bar, ring.n, off > 0))
    if ring.jump or not me.thinks(("ring", ring.n, game.chord), 0.05):
        return
    what, till = ("turn", ring.n, game.chord, off > 0), (abs(off) - ring.speed * ring.speed / 1080 - 3) / 130
    if me.clicks:
        # with the mouse he holds the left or the right side of the window
        me.aim(side, 132)
        me.hold("mouse", what, into=-1 if abs(me.hand[0] - side) < 60 else 1, till=till)
    else:
        me.hold("left" if off > 0 else "right", what, till=till)
