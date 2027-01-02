"""How somebody plays French: in year 1 and 2 he hears the word and does it, in year 3 he keeps the cake over the truck, and in year 4 he beats the ogre with words."""
import random


class Spot:
    """A place on the screen that he clicks on, and that moves along with the street."""
    clicks = 60, 20, 20

    def __init__(self):
        self.x = self.y = 0

    def __iter__(self):
        return iter((self.x, self.y))


OVER, UNDER, AHEAD = Spot(), Spot(), Spot()


def cheese(me, game):
    """Hears the word and does it. Whoever doesn't know the word does anything."""
    # the mouse stays where it is on the screen while the street goes by
    me.hand = (me.hand[0] + game.camera - getattr(me, "camera", 0), me.hand[1])
    me.camera = game.camera
    OVER.x = UNDER.x = game.thor.x
    OVER.y, UNDER.y = game.thor.y - game.thor.z - 74, game.thor.y - game.thor.z + 16
    AHEAD.x, AHEAD.y = game.camera + 420, 250
    if not game.began:
        if me.thinks("cours", 0.5):
            me.click(AHEAD, "cours") if me.clicks else me.press("right", "cours")
        return
    if game.flat or game.caught:
        return
    s = game.scare
    for word in game.known:
        me.learns(word)                                 # the first time is slow and shows the key, so he knows it from then on
    if game.riding:
        return rides(me, game)
    if game.standing:
        if game.go_on and me.thinks("go on", 0.3):
            runs(me, game, 480)
        return
    if s and not s.done and not s.did:
        if me.thinks(s, 0.16 * len(s.word.split("-"))):
            if s.word == "Cours !":
                runs(me, game, 480)
            elif me.knows(s.word, 0.9) or plate(me, game):
                moves(me, game, {"Saute !": "up", "Monte !": "up", "Baisse-toi !": "down", "Arrête-toi !": "left"}[s.word], s)
            else:
                if getattr(me, "asked", None) is not s:
                    me.asked, me.guess = s, random.choice(("up", "down"))
                moves(me, game, me.guess, s)
        return
    if game.spot and me.thinks(game.spot, 0.1):             # not the light under the lamps, only the loaf that's coming down
        runs(me, game, game.spot.x - game.camera)
    elif game.sx < 285:
        runs(me, game, 320)


def plate(me, game):
    """True once he has seen the key that hangs over Thor for this word."""
    return bool(game.tip.text) and me.thinks(("plate", game.scare), 0.1)


def rides(me, game):
    """Stays in the middle of the cheese, jumps over what comes round and ducks under what comes from the front."""
    things = [t for t in game.stuck if 230 < game.turned(t) < 345]
    signs = [t for t in game.street if t.picture == "gate_far" and 50 < t.x - game.thor.x < 260]
    if things and not game.air:
        return moves(me, game, "up", ("round", things[0]), (360 + game.lean - game.turned(things[0])) / 286 - 0.3)
    if signs:
        return moves(me, game, "down", signs[0], (signs[0].x - 50 - game.thor.x) / game.full() - 0.2)
    runs(me, game, None)


def runs(me, game, sx):
    """Goes to a place on the screen. On top of the cheese it's the middle of it."""
    if game.riding:
        if me.clicks:
            me.aim(game.thor.x - game.lean * 1.5, 120)
        elif abs(game.lean) > 9:
            me.hold("left" if game.lean > 0 else "right")
        return
    if me.clicks:
        me.aim(game.camera + sx, 280)
    elif abs(game.sx - sx) > 14:
        me.hold("right" if sx > game.sx else "left")


def moves(me, game, key, what, into=None):
    if not me.clicks:
        return me.press(key, what, into=into)
    if key == "left":
        return me.aim(game.camera + 180, 280)
    me.click(OVER if key == "up" else UNDER, what, into=into)


def raccoon(me, game):
    """Follows what people shout. Whoever doesn't know the words goes anywhere."""
    t, floors = game.thor, (0, 1, 2)
    if game.has_key or game.lying:
        dark = [l for l in game.lamps if l.full < 1]
        if game.lying:
            return walks(me, game, game.key.x, game.lying[0])
        near = sorted(dark, key=lambda l: abs(l.floor - t.floor) * 300 + abs(l.x - t.x))
        close = [c for c in (game.coon, game.sister) if c.at_place[0] == t.floor and abs(c.x - t.x) < 110]
        if close and me.thinks(("run", int(game.time)), 0.1):
            return walks(me, game, t.x, t.floor + 1 if t.floor < 2 else 1)
        if near:
            walks(me, game, near[0].x, near[0].floor)
        return
    said = [(at, one[0].replace("|", " ")) for at, one in sorted(game.plates.items()) if one[0].startswith("Il ")]
    if not said or not game.after_him:
        return
    will = [(at, text) for at, text in said if " va " in text]
    at, text = will[0] if will else said[0]
    what = (at, text, len(game.heard), round(getattr(me, "shouts", 0)))
    if getattr(me, "last", None) != (at, text):
        me.last, me.shouts = (at, text), getattr(me, "shouts", 0) + 1
        return
    if len(said) > 1 and not me.knows("va and est", 0.85):
        at, text = said[me.shouts % len(said)]
    if me.thinks(what, 0.12 + 0.07 * len(text.split())):
        word = text.replace(" !", "").split()[-1]
        if game.hint:
            me.learns(word)                         # the key for it hangs over his head
            return goes(me, game, game.after_him, what + ("hint",))
        goes(me, game, place(game, at, text) if me.knows(word, 0.9) else random.choice([p for p in sorted(game.doors) if abs(p[0] - at[0]) + abs(p[1] - at[1]) == 1]), what)


def place(game, at, text):
    ways = {"monter": "up", "descendre": "down", "gauche": "left", "droite": "right", "mont": "up", "descendu": "down"}
    way = next(w for word, w in ways.items() if word in text)
    return game.next(at, way) or at


def goes(me, game, to, what):
    me.goal = getattr(me, "goal", {})
    to = me.goal.setdefault(what, to)
    walks(me, game, (69, 344, 656)[to[1]], to[0], what)


def walks(me, game, x, floor, what=None):
    """Runs to a place in the palace, with the keys or with a click."""
    t = game.thor
    if me.clicks:
        AHEAD.x, AHEAD.y = x, (283, 195, 97)[floor] - 30
        if not game.aims_at and (abs(x - t.x) > 24 or floor != t.floor):
            me.click(AHEAD, what or ("go", round(x), floor))
        return
    if floor != t.floor:
        if not game.flying:
            me.press("up" if floor > t.floor else "down", ("floor", t.floor, floor))
    elif abs(x - t.x) > 26 + abs(game.vx) * 0.24:
        me.hold("right" if x > t.x else "left")


def cake(me, game):
    """Drives to the side the tower tips to, goes slow before a bump, and takes the road the map says."""
    if game.mode == "waits":
        return
    if game.mode == "air":
        rows = [r for r in game.falling if not r.done]
        if rows and me.thinks(rows[0], 0.12):
            steer(me, game, rows[0].x - game.tray[0], 14)
        return
    said = getattr(game, "said", None)
    fork = game.fork_says
    if fork:
        if me.name == "slow" and not me.knows("si", 0.6) or getattr(me, "deaf", False):
            way = "up" if fork["n"] % 2 else "down"
        else:
            way = "up" if fork["right"] > 0 else "down"
        if me.thinks(("fork", fork["n"]), 1.6):
            if me.clicks:
                me.click(game.ways[1 if way == "up" else -1], ("fork", fork["n"]))
            else:
                me.press(way, ("fork", fork["n"]))
    if game.wants_honk and not getattr(me, "deaf", False) and me.thinks(("honk", game.wants_honk), 0.35):
        me.click(game.truck, ("honk", game.wants_honk)) if me.clicks else me.press("space", ("honk", game.wants_honk))
    tips = game.lean + 0.45 * game.swing
    care = {"slow": 0.3, "normal": 0.22, "good": 0.16}[me.name]
    if game.mode == "learns":
        return go(me, game, game.pull) if game.pull and abs(game.lean) > 0.25 else None
    want = {"slow": 170, "normal": 200, "good": 215}[me.name]
    if game.slow_down and not getattr(me, "deaf", False):
        want = 125
    if tips > care:
        way = 1
    elif tips < -care:
        way = 0 if game.icy and not getattr(me, "deaf", False) else -1
    else:
        way = 1 if game.v < want - 10 else -1 if game.v > want + 25 and not game.icy else 0
    if way:
        go(me, game, way)


def go(me, game, way):
    if me.clicks:
        me.aim(game.truck.x + 150 * way, 200)
        me.hold("mouse", ("go", way))
    else:
        me.hold("right" if way > 0 else "left", ("go", way))


def steer(me, game, off, near):
    if me.clicks:
        me.aim(game.truck.x + off, 200)
        me.hold("mouse", "steer")
    elif abs(off) > near:
        me.hold("right" if off > 0 else "left", ("steer", off > 0))


def boots(me, game):
    """Jumps for a word that works somewhere, leads the ogre there and throws it."""
    cat, ogre = game.cat, game.ogre
    deaf = getattr(me, "deaf", False)
    if game.stun > 0 or game.outdoors:
        return
    if game.table:
        return feast(me, game, deaf)
    # he watches his foot, and jumps when the dust gets to him. when there's a page over his head he gets that with the same jump
    if not deaf:
        # the key for it hangs over his head now
        if "[down]" in game.tip.text:
            me.learns(("wind", game.waves[-1].n if game.waves and game.waves[-1].high else game.stamped + 1))
        if "[up]" in game.tip.text and (game.waves or game.mood == "winds"):
            me.learns(("dust", game.waves[-1].n if game.waves else game.stamped + 1))
        high = [w for w in game.waves if w.high and -30 < (cat.x - w.x) * w.way < 260]
        if high or game.mood == "sneezes":
            n = high[0].n if high else game.stamped + 1
            if me.knows(("wind", n), {"slow": 0.55, "normal": 0.85, "good": 0.97}[me.name]) and me.thinks(("wind", n), 0.35):
                if me.clicks:
                    me.aim(cat.x, 284)
                    me.hold("mouse", ("down", n))
                else:
                    me.hold("down", ("down", n))
                return
        dust = [(w.n, (cat.x - w.x) * w.way) for w in game.waves if not w.high]
        if game.mood == "winds":
            dust.append((game.stamped + 1, abs(cat.x - ogre.x) - 26 + game.timer * 215))
        for n, away in dust:
            if 0 < away < 250 and me.knows(("dust", n), {"slow": 0.55, "normal": 0.8, "good": 0.95}[me.name]):
                jump(me, game, ("dust", n), into=(away - 52) / 215)
                if away < 90:
                    return
    if game.letters:
        right = [w for w in game.letters if w.says_ == "SOURIS"[game.spelled]]
        if deaf:
            right = game.letters
        if right and me.thinks(("letter", game.spelled), 0.25):
            w = min(right, key=lambda w: abs(w.x - cat.x))
            if abs(w.x - cat.x) > 24 and "[up]" not in game.tip.text or cat.z > 0:
                walk(me, game, w.x)
            else:
                jump(me, game, ("letter", game.spelled, int(game.time / 1.1)))
        return
    if game.has:
        place = game.BOOK_[game.has][1]
        if deaf or game.part == 0:
            return throw(me, game)
        if not me.thinks(("where", game.has, game.throws), 0.5):
            return
        if place is None or game.mood in ("walks", "winds", "sneezes") and game.where() == place and game.form is None:
            return throw(me, game)
        goal = {"fire": 60, "trap": 206 if ogre.x > cat.x else 434, "window": 545}[place]
        if place == "fire" and ogre.x < 200 or place == "window" and ogre.x > 440:
            goal = cat.x
        return walk(me, game, goal)
    some = [p for p in game.pages if 110 < p.x < 600]
    if deaf or game.part == 0:
        good = some
    else:
        good = [p for p in some if (game.BOOK_[p.word][1] or "petit" in p.word or me.name == "slow" and p.born % 1 < 0.3) and me.thinks(("read", p.word, int(p.born)), 1.6 if "." in p.word else 0.9)]
    if good:
        p = min(good, key=lambda p: abs(p.x - cat.x))
        if abs(p.x - cat.x) > 40 and "[up]" not in game.tip.text or cat.z > 0:         # the plate says when he's close enough
            walk(me, game, p.x - 14)
        else:
            jump(me, game, ("page", int(p.born * 10), int(game.time / (1.9 if me.clicks else 1.2))))


def feast(me, game, deaf):
    """On the table he does what she shouts, and at the end he waits until the mouse stops."""
    cat = game.cat
    if game.hunting:
        if game.stands and not deaf and me.thinks(("stands", game.caught, int(game.time)), 0.12) or deaf and int(game.time * 2) % 3 == 0:
            what = ("hat", game.caught, int(game.time))
            return me.click(tuple(me.hand[:2]), what) if me.clicks else me.press("space", what)
        return
    if not game.said:
        return
    n, what = game.said
    if deaf:
        what = ("up", "down", "left", "right")[n * 7 % 4]
    elif not me.thinks(("said", n), 0.35):
        return
    if not deaf and game.tip.text:
        me.learns(what)                                    # when he got it wrong once, the key is over his head the next time
    if deaf:
        pass
    elif not me.knows(what, {"slow": 0.55, "normal": 0.82, "good": 0.96}[me.name]):
        return
    if what == "up":
        it = [a for a in game.flying_now if a.x > cat.x]
        if it:
            jump(me, game, ("over", n), into=(min(a.x for a in it) - cat.x - 34) / 420 - 0.12)
    elif me.clicks:
        me.aim(cat.x + {"left": -120, "right": 150, "down": 0}[what], 290 if what == "down" else 226)
        me.hold("mouse", ("does", n))
    else:
        me.hold(what, ("does", n))


def walk(me, game, x):
    if me.clicks:
        me.aim(x, 130)
    elif abs(x - game.cat.x) > 12:
        me.hold("right" if x > game.cat.x else "left", ("walk", x > game.cat.x))


def jump(me, game, what, into=None):
    if me.clicks:
        # the mouse is up there already, with the word it's after
        over = game.has and abs(me.hand[0] - game.ogre.x) < 90
        me.click((game.cat.x, 100) if over or game.table else tuple(me.hand[:2]), what, into=into)
    else:
        me.press("up", what, into=into)


def throw(me, game):
    if me.clicks:
        me.click((game.ogre.x, 200), ("throw", game.throws))
    else:
        me.press("space", ("throw", game.throws))


def plays(me, game):
    (cheese, raccoon, cake, boots)[game.level - 1](me, game)
