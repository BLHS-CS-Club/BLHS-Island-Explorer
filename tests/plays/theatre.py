"""How somebody plays theatre: a tree behind the lead, places from everybody in class, a monologue, and the flower. tools/people.py says what me can do."""
import random


def plays(me, game):
    (mirror, yes_and, heart, forest)[game.level - 1](me, game)


def walk(me, game, x, near=20):
    """Goes there with the arrow keys, or points where he wants to go."""
    far = x - game.thor.x
    if me.clicks:
        me.aim(x, 250)
    elif abs(far) > near:
        me.hold("right" if far > 0 else "left", "walk", till=abs(far) / 140)


# ---- the mirror: he sees his key a moment before the count does it

def stands(me, game, x, near=12, into=None, what="walk"):
    """Thor goes to that spot, with the keys or by pointing there."""
    far = x - game.thor.x
    if me.clicks:
        me.aim(x, 150)
    elif abs(far) > near:
        me.hold("right" if far > 0 else "left", what, into=into, till=max(0.05, abs(far) / 230 - 0.08))


def shape(me, game, pose, what, into=None):
    """He jumps, ducks or opens the cape. With the mouse that's over his head, under the frame, or the button."""
    if not me.clicks:
        if pose == "jump":
            me.press("up", what, into=into)
        else:
            me.hold("down" if pose == "duck" else "space", what, into=into, till=0.5)
    elif pose == "cape":
        me.hold("mouse", what, into=into, till=0.5)
    elif into is None or into < 0.12:
        me.aim(game.thor.x, 40 if pose == "jump" else 262)


def mirror(me, game):
    thor, count = game.thor, game.count
    if game.free:
        # five silly things, and he comes back when he sees that it's over
        left = [k for k in ("up", "space", "down", "right", "balance") if {"space": "shout", "down": "tuck", "right": "side"}.get(k, k) not in game.kinds]
        if left and not thor.silly:
            me.press("space" if left[0] == "balance" else left[0], len(game.kinds))
        return
    if thor.silly:
        return
    if game.mode == "free":                              # and now he has to be where the count is
        stands(me, game, count.x, 14, what=("home", len(game.kinds)))
        return
    if game.mode == "nose":
        return
    if game.mode == "dark":
        # the line on top says that he has to press the arrows
        left = [k for k in ("left", "right", "up", "down") if k not in game.looks]
        if left and game.time > game.opens:
            me.press(left[0], ("looks", len(game.looks)))
        return
    if game.mode == "lead":
        ready = [t for t in game.things if t.ready]
        if ready:
            it = min(ready, key=lambda t: abs(t.x - thor.x))
            if abs(it.x - thor.x) > 18:
                stands(me, game, it.x, 18, what=("to", game.hits, game.time // 1.5))
            elif it.kind != "bucket" and me.thinks(("sees", game.hits), 0.25):
                shape(me, game, {"cake": "duck", "lamp": "jump", "tower": "cape", "cat": "cape"}[it.kind], (game.hits, game.time // 1.2))
        return
    if game.mode == "cat" and game.cat:
        if me.clicks:
            me.aim(game.cat.x, 262)
        else:
            me.hold("down", "tail")
            stands(me, game, min(444, max(196, game.cat.x)), 16, what="after her")
        if game.asks:
            shape(me, game, "cape", "meow%d" % game.starts.get("cape", 0))
        return
    soon = game.soon
    if not soon:
        if game.mode in ("waltz", "cake", "first"):
            stands(me, game, count.x, 26, what=("back", game.time // 0.7))
        return
    what, x, at = soon
    when = None if at is None else at - game.time
    if what == "go":
        if me.clicks:
            if when is None or when < 0.1:
                me.aim(x, 150)
        else:
            stands(me, game, x, 12, when, (x, game.moves_shown))
    else:
        if game.mode == "waltz" and abs(count.x - thor.x) > 24 and (when is None or when > 0.3):
            stands(me, game, count.x, 24, what=("back", game.time // 0.7))
        shape(me, game, "cape" if what == "blow" else what, (what, game.moves_shown), when)


# ---- the broom: he jumps, slides, dives down the waves and flies to whoever sits on a cloud

def yes_and(me, game):
    space, mode = "mouse" if me.clicks else "space", game.mode
    if mode == "horse":
        ahead = [t for t in game.things if not t.done and t.x > game.x]
        stairs = [f for f in game.floors if f[0] > game.x and f[2] > game.z + 8]
        speed = max(game.speed, 60)
        if stairs:
            it = min(stairs, key=lambda f: f[0])
            me.hold(space, it[0], into=(it[0] - 60 - game.x) / speed, till=0.25)
        elif ahead:
            it = min(ahead, key=lambda t: t.x)
            if not it.rests and it.z > it.floor + 60:      # it's still up in the air, so he only sees where it'll be
                me.thinks((it.kind, int(it.x)))
                return
            tall = it.tall
            if game.halts:
                if tall or not me.clicks:
                    me.hold(space if tall else "down", (it.kind, int(it.x)), till=0.2 if tall else 0.8)
                else:
                    me.aim(game.sx, 280)
            elif tall:
                me.hold(space, (it.kind, int(it.x)), into=(it.x - 88 - game.x) / speed, till=0.32 if tall > 26 else 0.12)
            elif me.clicks:
                if it.x - 185 < game.x:
                    me.aim(game.sx, 280)
            else:
                me.hold("down", (it.kind, int(it.x)), into=(it.x - 180 - game.x) / speed, till=(it.x + 110 - game.x) / speed)
        if me.clicks and not (ahead and not min(ahead, key=lambda t: t.x).tall):
            me.aim(game.sx + 60, 150)
    elif mode == "sea":
        u = (game.x - game.shore) / 440
        k = int(u) if u % 1 >= 0.5 or (game.flies and game.vy < 0) else int(u) - 1
        speed = max(120, game.vx)
        top, low = (k + 0.5 - u) * 440 / speed, (k + 0.96 - u) * 440 / speed
        if game.flies and game.vy < 0 or u % 1 > 0.5:
            me.hold(space, ("wave", int(u + 0.2)), into=min(top, 0) if not game.flies else None, till=max(0.05, low))
        else:
            n = int(u)
            me.hold(space, ("wave", int(u + 0.7)), into=(n + 0.5 - u) * 440 / speed, till=max(0.05, (n + 0.96 - u) * 440 / speed))
    elif mode in ("air", "big"):
        there = [(g[2], g[3]) for g in game.guests if g[0] and g[2] > game.x - 10]
        there += [(t.x, t.up) for t in game.things if getattr(t, "taco", False) and t.x > game.x and 40 < t.up < 230 and mode == "big"]
        clouds = [t for t in game.things if t.kind.startswith("thunder") and not t.done and -70 < t.x - game.x < 330 and abs(t.up - game.up) < 84]
        soon = [g for g in game.guests if g[0] and 0 < g[2] - game.x < 330]
        if clouds and not (soon and abs(soon[0][3] - clouds[0].up) > 80):
            up = clouds[0].up + (96 if clouds[0].up < game.up and clouds[0].up < 130 or clouds[0].up < 96 else -96)
            x = game.x
        elif there:
            x, up = min(there)
        else:
            return
        if me.clicks:
            me.aim(min(600, max(20, x - game.camera)), 274 - min(220, max(40, up)))
        elif abs(up - game.up) > 16:
            me.hold("up" if up > game.up else "down", int(up) // 12, till=max(0.05, abs(up - game.up) / 230 - 0.1))
    elif mode == "sweep" and game.crumbs:
        me.press("left" if game.side == "right" else "right", game.strokes)


# ---- the speech: every word is its first letter. he reads it, or he knows it by now, or somebody has to help him.
# at the end of a line he holds the key or hits it three times, when he thinks of it

def heart(me, game):
    if not game.wanted:
        return
    word, here = game.line[game.at_word], (game.spoken, game.mode, len(game.keys))
    last, mood = game.at_word == len(game.line) - 1, "sad" if game.show and game.at_line == 7 else game.mood
    felt = last and mood in ("sad", "mad") and me.knows((mood, game.at_line, game.show), 0.85)
    if game.mode == "hit":
        if felt:
            me.mash(game.wanted, here[0])
    elif word.text == "_" and not me.knows((game.at_line, game.at_word), 0.86):
        return
    elif felt and mood == "sad":
        me.hold(game.wanted, here[0], till=game.enough if game.mode == "hold" else 1)
    elif game.mode == "say":
        me.press(game.wanted, here[0])


# ---- the forest that walks: to whoever waits, then to the wall, and still when the light is close or comes closer

def forest(me, game):
    thor = game.thor
    if game.part == "climb":
        if game.now[0] and not game.out and not game.now[0].startswith("Don't"):
            me.press("space" if game.now[0].startswith("Press Space") else "up", (game.now, len(game.placed)))
    elif game.part == "crown":
        far = game.crown.x - thor.x
        if abs(far) > 14:
            me.hold("right" if far > 0 else "left", "crown")
    elif game.part == "hill":
        danger = game.bright > game.time or game.time < game.busy and str(game._shown.get("call")).find("thunder") > 0
        danger = danger or game.tip.alpha == 1 and "[space]" in game.tip.text             # the key over his head says so
        for t in [thor] + game.line:
            for s in (0, 0.25, 0.5) if me.name == "good" else (0, 0.3, 0.6):
                x, y = t.x - game.lx - game.goes[0] * s, t.y - game.ly - game.goes[1] * s
                danger = danger or (x / 64) ** 2 + (y / 31) ** 2 < 1
        if danger or not game.lesson:
            if game.wind:
                me.hold("right" if game.wind > 0 else "left", "lean")
            me.hold("space", "still")
            return
        want = {"slow": 2, "normal": 3, "good": 4}[me.name]
        ready = [t for t in game.waiting if not t.busy]
        if len(game.line) < want and ready and (not game.line or thor.x < 130):
            it = min(ready, key=lambda t: abs(t.x - thor.x) + abs(t.y - thor.y))
            x, y = it.x + 24, it.y
        else:
            x, y = (486, 268) if game.line else (110, 268)
        if me.clicks:
            me.aim(x, y)
            if not game.used:
                me.click((x, y), "go")
            return
        if abs(x - thor.x) > 8:
            me.hold("right" if x > thor.x else "left", "x")
        if abs(y - thor.y) > 8:
            me.hold("down" if y > thor.y else "up", "y")
