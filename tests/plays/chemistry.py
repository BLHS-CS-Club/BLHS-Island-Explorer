"""How somebody plays chemistry: atoms on models in the first class, and shirts in AP. tools/people.py says what me can do."""
import math
import random


def plays(me, game):
    (atoms if game.level == 1 else shirts)(me, game)


def run(me, game, x, near=14):
    """Runs there with the arrow keys, or points where he wants to go. True once he's there."""
    far = x - game.thor.x
    if me.clicks:
        me.aim(x, 240)
        return abs(far) < near
    held = next((key for key in ("left", "right") if me.down.get(key, 0) > me.now and ("hold", key, "run") in me._wants), None)
    if not held and abs(far) < near:
        return True
    key = held or ("right" if far > 0 else "left")
    me.hold(key, "run", till=(far if key == "right" else -far) / game.thor.speed)
    return False


# ---- the first class

def turns(game, m):
    """How far a model has turned after every 0.07 seconds, because it slows down whenever a stick he can use points down."""
    out, more = [], 0
    for n in range(80):
        out.append(more)
        more += m.speed * game.hot * game.pace(m, more) * 0.07
    return out


def where(m, p, more):
    """Where a part of a model is when it has turned that much further."""
    turn = math.radians(more)
    x, y = p.u - m.x, p.v - m.y
    return m.x + x * math.cos(turn) - y * math.sin(turn), m.y + x * math.sin(turn) + y * math.cos(turn)


def best(me, game, atom):
    """When a stick that's still free comes down to him, and where he has to stand for it."""
    ahead = [(m, turns(game, m)) for m in game.models]
    for n in range(60):
        wait = 0.25 + 1.5 * me.sees + n * 0.07          # what's down in a moment he can't get any more
        for m, much in ahead:
            more = much[min(79, round((wait + 0.17) / 0.07))]
            for p in m.free():
                if not any(q.kind == atom.kind and q.stem is p.stem for q in m.free()):
                    continue
                x, y = where(m, p, more)
                if y < m.y or abs(x - game.thor.x) / game.thor.speed > wait - 0.25 or not 104 < x < 536:
                    continue
                if any(abs(w.x + w.goes * (wait + 0.05) - x) < 30 for w in game.walkers):
                    continue
                others = [where(m, q, more) + (q.r,) for q in m.parts if q.here and q.r]
                if all(abs(u - x) > atom.r + r - 5 or v < y + 6 for u, v, r in others):
                    return game.time + wait, x
    return None


def waits(me, game, atom):
    """Whoever is slow goes where the key next to Thor sends him, and throws once it says so and is bright."""
    near = [m for m in game.models if any(p.kind == atom.kind for p in m.free())]
    if near and run(me, game, min(near, key=lambda m: abs(m.x - game.thor.x)).x, 30) and game.tip.now:
        if me.clicks:
            me.click((round(game.thor.x), 150), me._name(atom))
        else:
            me.press("space", me._name(atom))


def atoms(me, game):
    atom = game.atom
    if not atom or game.flying:
        return
    if not me.thinks(atom, 0.3):                       # which one is it, and where is a stick for it
        return
    if me.sees >= 0.5 and game.tip.text:
        return waits(me, game, atom)
    plan = getattr(me, "plan", None)
    if not plan or plan[0] is not atom or game.time > plan[1][0] + 0.35:
        found = best(me, game, atom)
        if not found:
            return
        plan = me.plan = atom, found
    when, x = plan[1]
    there = run(me, game, x)
    if me.clicks:
        me.click((round(x), 150), (me._name(atom), when), into=when - game.time)
    elif there or when - game.time < 0.3:
        me.press("space", (me._name(atom), when), into=when - game.time)


# ---- AP: pink out, blackout, neon night. Close is enough, because Thor steps to the glass by himself when he pours

def shirts(me, game):
    {"pink": pink_out, "black": blackout, "neon": neon_night}.get(game.act, lambda me, game: None)(me, game)


def to(me, game, p):
    """An arrow key takes him to the next glass, and the mouse to the one it's at. True once he can pour."""
    if me.clicks:
        return run(me, game, p.x, 50)
    far = round((p.x - game.thor.go) / 150)
    if far:
        me.press("right" if far > 0 else "left", (p, far))
    return not far and abs(p.x - game.thor.x) < 50


def pour(me, game, p, what, seconds):
    if to(me, game, p):
        me.hold("mouse" if me.clicks else "space", what, till=seconds)


def pink_out(me, game):
    """Pours until it looks right, lets go, and pours a bit more when the pink goes away again."""
    ready = [p for p in game.places if p.open and p.who and not (p.got >= 1 and p.idle)]
    mine = getattr(me, "mine", None)
    if mine not in ready:
        if not ready:
            return
        mine = me.mine = min(ready, key=lambda p: abs(p.x - game.thor.x))
        me.had, me.enough = mine.got, random.uniform(0.9, 1.12)
    if mine.got > me.had and mine.idle:
        if mine.blush > 0.6 or not me.thinks(("it went away", me._name(mine.who), mine.got), 0.15):
            return
        me.had, me.enough = mine.got, mine.got + random.uniform(0.06, 0.16)
    pour(me, game, mine, (me._name(mine.who), me.had), (me.enough - mine.got) * mine.slow)


def blackout(me, game):
    left = [p for p in game.places if p.pushed is None and p.open and p.n <= game.now + 1]        # the key hangs there one count longer
    if left:
        soon = max(left, key=lambda p: p.n)
        if to(me, game, soon) and soon.n - 1 <= game.now <= soon.n:
            me.click((soon.x, 240), me._name(soon.who)) if me.clicks else me.press("space", me._name(soon.who))


def neon_night(me, game):
    """Always the darkest one, and he stops just under the edge."""
    mine = getattr(me, "dark", None)
    if not mine or not mine.low or mine.out:
        low = [p for p in game.places if p.got < 0.6 and not p.out]
        if not low:
            return
        mine = me.dark = min(low, key=lambda p: p.got + abs(p.x - game.thor.x) / 900)
        me.turn = getattr(me, "turn", 0) + 1
    pour(me, game, mine, ("fill", me.turn), (0.88 - mine.got) / 0.7 + (0.14 if game.poured < 0.18 else 0))
