"""Year 2, an old cartoon. He plays everybody in it, one after the other, and each of them is after the one he was before."""
import math
import random
from array import array

from minigame import Actor, Game, KeyPlate, Line, Words, clamp, crowd, pictures

FILM = 15                                       # seconds, and twelve drawings in each of them
LEFT, RIGHT = 144, 510
LAMPS = 167, 248, 331, 412, 494                 # the middles of the painted rooms with their light on
MOVES = {5: ("tv_0", 152, 5, 261), 7: ("toy_train", 333, 5, 265), 8: ("washer_2", 434, 5, 288)}
LOW, TOP, ATTIC = 292, 204, 115
WEST, EAST = 226, 440                           # as far as they can stand under the roof
FLOORS = ((LOW, LEFT, RIGHT), (TOP, LEFT, RIGHT), (ATTIC, WEST, EAST))
ORDER = ("mouse", "cat", "dog", "gran", "mouse")
# how fast, how well it stops, how far it reaches, how many pictures its run has and how far one of them takes it
KINDS = {"mouse": (180, 1.0, 28, 8, 7), "cat": (168, 0.9, 46, 8, 13), "dog": (255, 0.17, 50, 8, 16), "gran": (130, 1.0, 66, 8, 7)}
STARTS = {"mouse": (160, LOW), "cat": (490, TOP), "dog": (160, TOP), "gran": (178, LOW)}
CELLS = {"mouse": (60, 48), "cat": (112, 62), "dog": (116, 66), "gran": (60, 74)}
JOBS = ("You're the mouse. Get the cheese", "You're the cat. Catch the mouse", "You're the dog. Catch the cat", "You're grandma. Catch the dog")
CHEESE = [(x, LOW) for x in (196, 236, 276, 330, 384, 428, 480)] + [(x, TOP) for x in (156, 204, 262, 322, 380, 440, 500)] + [(x, ATTIC) for x in (268, 334, 400)]
STARS = 50, 100, 125
STANDS = {"mouse": 0, "cat": 2, "dog": 2, "gran": 0}     # the picture with every foot on the floor
MIDDLES = (167, 248, 331, 412, 490)             # of the five rooms next to each other
PULL, UP = 1500, 570                            # how hard everybody falls, and how fast they jump up
WHEEL, HOLE = (248, TOP), (500, LOW)

for _kind, (_wide, _tall) in CELLS.items():
    pictures("cartoon_%s.png" % _kind, _wide, _tall, ["%s_%d" % (_kind, i) for i in range(8)], whole=True)
    pictures("cartoon_%s_rough.png" % _kind, _wide, _tall, ["%s_rough_%d" % (_kind, i) for i in range(8)], whole=True)
    pictures("cartoon_%s_steps.png" % _kind, _wide, _tall, ["%s_step_%d" % (_kind, i) for i in range(5)], whole=True)
    if _kind != "gran":
        pictures("cartoon_%s_flat.png" % _kind, _wide, _tall + 10, [_kind + "_flat", _kind + "_rough_flat"], whole=True)
pictures("teal_light.png", 380, 200, "teal_light", whole=True)
pictures("house_rooms.png", 84, 92, ["room_%d" % i for i in range(10)], whole=True)


def back(picture, x, deep, y, **more):
    """Something behind everybody, with its lowest row at y. Whatever has the bigger deep is in front."""
    return Actor(picture, x, deep, z=deep - y, layer="floor", shadow=False, **more)


def under(x, y):
    """The floor below somebody."""
    for f, a, b in reversed(FLOORS):
        if y <= f + 1 and a <= x <= b:
            return f
    return LOW


class Runner:
    """How one of them moves. It knows nothing about pictures."""

    def __init__(self, kind, x, y):
        self.kind, self.x, self.y = kind, x, y
        self.fast, self.grip = KINDS[kind][:2]
        self.vx = self.vy = 0
        self.floor, self.left, self.still, self.flat = y, False, 0, 0

    def step(self, dt, way, up, down):
        """One step of the way, and what happened in it: "jump" "drop" "land" "wall" "bonk" or None."""
        did = None
        if self.still > 0:
            self.still -= dt
            self.flat -= dt
            way, up, down = 0, False, False
        if way:
            self.left = way < 0
        k = 14 * self.grip * (0.6 if self.floor is None else 1) * dt
        self.vx += (way * self.fast - self.vx) * min(1, k)
        x = self.x + self.vx * dt
        if x < LEFT or x > RIGHT:
            x = clamp(x, LEFT, RIGHT)
            if abs(self.vx) > 200:
                did, self.still, self.flat = "wall", 0.34, 0.2
                self.vx *= -0.45
            else:
                self.vx = 0
        self.x = x
        if self.floor is not None:
            if up:
                self.vy, self.floor, did = -UP, None, "jump"
            elif down and self.y < LOW:
                self.vy, self.floor, did = 90, None, "drop"
                self.y += 3
            else:
                for f, a, b in FLOORS:
                    if f == self.floor and not a <= x <= b:
                        self.floor = None
        if self.floor is None:
            was = self.y
            self.vy += PULL * dt
            self.y += self.vy * dt
            if self.vy < 0:
                top = 116 + 46 if was <= TOP and not WEST < x < EAST and was > 130 else 14 + abs(x - 333) * 0.6 + 40
                if self.y < top:
                    self.y, self.vy, did = top, 30, "bonk"
            else:
                for f, a, b in FLOORS:
                    if was <= f <= self.y and a <= x <= b:
                        self.y, self.vy, self.floor, did = f, 0, f, "land"
        return did

    def how(self):
        """What it looks like right now, as one small number for the film."""
        return self.left + 2 * (self.floor is None) + 4 * (self.still > 0 and self.flat <= 0) + 8 * (self.flat > 0)


class Film:
    """What one of them did, twenty times a second."""

    def __init__(self, kind):
        self.kind = kind
        self.xs, self.ys, self.hows = array("h"), array("h"), array("b")
        self.got, self.pows = [], []            # when it got a piece of cheese, and when it caught somebody and where

    def keeps(self, t, it):
        while len(self.xs) <= t * 20:
            self.xs.append(int(it.x))
            self.ys.append(int(it.y))
            self.hows.append(it.how())

    def at(self, t):
        """Where it was at that moment."""
        k = clamp(t * 20, 0, len(self.xs) - 1.01)
        i = int(k)
        k -= i
        return self.xs[i] + (self.xs[i + 1] - self.xs[i]) * k, self.ys[i] + (self.ys[i + 1] - self.ys[i]) * k, self.hows[i]

    def has(self, t):
        """How many pieces it had got by then."""
        n = 0
        for g in self.got:
            n += g <= t
        return n


class Toon:
    """One of them on the screen, in color or as the rough blue drawing it is once its film is done."""

    def __init__(self, kind, x, y):
        self.kind, self.stride = kind, KINDS[kind][4]
        self.who = Actor(kind + "_0", x, y)
        self.x, self.gone, self.turn, self.rough = x, 0, 0, False
        self.rest = 0
        self.broom = None
        if kind == "gran":
            self.broom = Actor("broomstick", joint=(8, 14), shadow=False)
            self.who.attach(self.broom, 12, -30)

    def put(self, x, y, how, time, swing=0):
        """Shows it there. Which picture it is comes from how far it has run."""
        a = self.who
        floor = under(x, y)
        a.x, a.y, a.z = x, floor, floor - y
        step = abs(x - self.x)
        self.x = x
        if step < 30:
            self.gone += step
        self.rest = 0 if step > 0.05 else self.rest + 1
        a.flip = bool(how & 1)
        kind = self.kind + "_rough" if self.rough else self.kind
        tilt = 0
        if how & 8 and self.kind != "gran":
            a.picture = kind + "_flat"
        elif how & 2:
            a.picture = kind + "_0"
            tilt = 10 if a.flip else -10
        else:
            n = STANDS[self.kind] if self.rest > 4 else int(self.gone / self.stride) % 8
            a.picture = "%s_%d" % (kind, n)
        if how & 4:
            tilt = 9 * math.sin(time * 15)
        if self.turn > 0:
            tilt = self.turn * (360 if a.flip else -360)
        a.angle = tilt
        if self.broom:
            self.broom.tint = "#9db4d8" if self.rough else None
            self.broom.angle = 78 if how & 2 else swing if swing else 14 * math.sin(self.gone / 9)


class Cartoon(Game):
    title = "Catch Yourself"
    how = "You're everybody in this cartoon. Get the cheese, then catch the one you just were."
    controls = [("arrows", "run, jump up, drop down"), ("mouse", "run there, click to sweep as grandma"), ("space", "sweep, once you're grandma")]
    arrows_by = "mouse"
    scene = "midnight"
    sounds_like = "room"
    goals = tuple("%d pieces%s" % (n, " of cheese" if n == STARS[0] else "") for n in STARS)
    first_star = ("38 pieces of cheese", "30 pieces of cheese")
    moves = [("glitter", -24, 128, 126, 66), ("glitter", 566, 150, 90, 50), ("sway", -24, 236, 120, 72), ("sway", 560, 236, 104, 72)]

    def start(self):
        self.need = list(STARS)
        if self.lost_rounds:
            # after a lost round the first star costs less, and everybody reaches a bit further
            self.need[0] = 38 if self.lost_rounds == 1 else 30
        self.reach = 12 * min(2, self.lost_rounds)
        self.keeps = 1 + min(2, self.lost_rounds)   # so many slices the blue ones never take
        self.knows = {"up": 0, "down": 0}       # how many times he did it when the key said so
        self.look_next = self.idle = self.seconds = 0
        self.wants_now, self.told = None, 0
        self.pieces, self.t, self.mode, self.films, self.toons, self.eats = 0, 0, "wait", [], [], []
        self.n, self.taken, self.up, self.down, self.swing, self.load, self.quiet = 0, 0, 0, 0, 0, 0, 0
        self.by_mouse, self.length, self.starts, self.catches, self.jumps = False, FILM, dict(STARTS), 0, 0
        self.path_next = self.paper_next = self.blinks = 0
        self.hits = []
        self.marks, self.mark, self.ticks = [], 0, 0
        self.cloud = back("cartoon_cloud", 210, 1, 41, alpha=0.5, tint="#7f9fb8")
        self.eyes = back("two_eyes", 8, 2, 181, tint="#7ff5e6")
        self.walls_ = back("house_walls", 325, 3, 308)
        self.lid = back("house_lid", 325, 3.5, 124)
        self.attic, self.attic_first = None, 99
        # the house is painted with every lamp on, and a room is there once more, dark, until somebody runs in
        self.rooms = [[MIDDLES[i % 5], (TOP, LOW)[i // 5], None, 99, None] for i in range(10)]
        self.hole = self.wheel = None
        self.cheese = [Actor("cheese_bit", x, y - 1, z=5, hovers=2, shadow=False) for x, y in CHEESE]
        self.back = [-99] * len(CHEESE)         # when each piece comes back
        self.line = Line([], "#fff2cc", 2, layer="air")
        self.pencil = Actor("pencil", -99, 100, layer="air", shadow=False, joint=(2, 25))
        self.skins = [Actor("mouse_0", -99, 100, alpha=0, shadow=False) for i in range(3)]
        self.trail = []
        self.tag = Words("", -99, 100, size=1, color="#ffe27a", plate=True)
        self.tag_too = Actor("cheese_bit", -99, 100, scale=0.6, layer="air", shadow=False)
        self.strips = [Actor("film_strip", x, 356, layer="air", shadow=False) for x in (-11, 648)]
        self.time_mark = Line([(638, 20), (660, 20)], "#ff6a4a", 3, layer="air")
        self.pile = Actor("paper_pile", 594, 300, z=-236, shadow=False)
        self.thor = Actor("thor_draws", 594, 301, z=-8, shadow=False)
        self.pen = Actor("pencil", 0, 0, shadow=False, joint=(2, 25))
        self.thor.attach(self.pen, -21, -3)
        self.papers = [[Actor("mouse_0", -99, 100, alpha=0, shadow=False, layer="air"), 0, 0, 9] for i in range(2)]
        self.number = Words("0 drawings", 594, 298, size=1, plate=True)
        self.on_back = []
        self.next_one("mouse")
        self.toon.who.lit = True
        self.tip = KeyPlate("right", "Run", self.toon.who)
        self.there = KeyPlate()                 # with the mouse it hangs where he should point
        self.place(0)

    def home(self):
        return HOLE

    def wheel_at(self):
        return WHEEL

    def head_for(self, it, x, y):
        return head_for(it, x, y)

    # ---- one film after the other

    def next_one(self, kind):
        x, y = self.starts[kind]
        self.you, self.toon, self.film = Runner(kind, x, y), Toon(kind, x, y), Film(kind)
        self.you.left = self.toon.who.flip = x > 330
        self.taken, self.moved, self.trail, self.load, self.quiet = 0, 0, [], 0, 0
        self.idle, self.wants_now = 0, None
        if self.n:
            self.tip.who = self.toon.who

    def play(self):
        for n, kind in enumerate(ORDER):
            self.n = n
            if n:
                yield from self.wind_back(kind)
            self.tell()
            self.mode = "wait"
            yield self.until(self.goes, 8 if n == 0 else 2.5)
            self.mode, self.ticks = "run", 0
            if n == 4:
                self.point(self.wheel)
            yield self.until(lambda: self.t >= self.length)
            self.mode = "stop"
            self.films.append(self.film)
            self.toons.append(self.toon)
            self.toon.who.lit = False
            self.marks += self.film.pows
            self.marks.sort()
            if 0 < n < 4 and not self.film.pows:
                self.float("It got away", (self.you.x, self.you.y - 50), "bad")
                yield 0.5
            yield 0.35
            self.rates()
        yield from self.show()

    def goes(self):
        way, up, down = self.wants()
        return way or up or down or self.swing > 0

    def tell(self):
        left = max(0, math.ceil(self.length - self.t))
        self.seconds = left
        if self.mode == "show":
            self.call("That's you, five times", self.many())
            return
        if self.n < 4:
            words = JOBS[self.n]
        else:
            words = "Carry it to the mouse hole" if self.load else "Get the big cheese upstairs"
        if self.n == 1 and not self.catches and self.t < 6:
            sub = "Go to the pencil, the mouse runs there"
        elif self.n == 4 and self.t < 5:
            sub = "Stay away from the blue ones"
        else:
            sub = "%s, %d second%s left" % (self.many(), left, "" if left == 1 else "s")
        self.call(words, sub)

    def many(self):
        """How much he has, and how much the next star costs."""
        for much in self.need:
            if self.pieces < much:
                return "%d of %d pieces" % (self.pieces, much)
        return "%d pieces" % self.pieces

    def wind_back(self, kind):
        """The film runs back to its start, and then he draws somebody new into it."""
        self.mode, self.trail = "back", []
        self.sound("whoosh")
        yield self.until(lambda: self.t <= 0)
        self.toons[-1].rough = True
        self.mark = 0
        self.next_one(kind)
        self.tell()
        it = self.toon
        self.mode = "draw"
        it.who.shadow = False
        self.sound("pencil")
        for i in range(5):
            it.who.picture = "%s_step_%d" % (kind, i)
            self.pencil.x, self.pencil.y = it.who.x - 26 + i * 13, it.who.y - 34 + 7 * (i % 2)
            yield 0.11
        self.pencil.x = -99
        it.who.shadow = it.who.lit = True
        it.who.pop(1.3)
        self.burst("stars", (it.who.x, it.who.y - 28), 6)
        self.sound({"dog": "bark", "gran": "laugh", "cat": "purr"}.get(kind, "right"))
        for a in self.cheese:                   # that was the mouse's film
            a.remove()
        self.cheese = []
        if self.n == 4:
            self.hole = back("mouse_hole", HOLE[0] + 6, 5, LOW - 1)
            self.wheel = Actor("cheese_wheel", WHEEL[0], WHEEL[1] - 2)
        yield 0.25

    # ---- his hands

    def press(self, key):
        if key != "space" or self.you.kind != "gran":
            self.trips()                        # with the broom it's fine to hurry
        if self.wants_now == key and self.mode == "run":
            self.knows[key] += 1
        if key == "up" or key == "space" and self.you.kind != "gran":
            self.up, self.by_mouse = 0.14, False
        elif key == "down":
            self.down, self.by_mouse = 0.14, False
        elif key == "space":
            self.sweep()

    def click(self, x, y, thing):
        if self.you.kind == "gran":
            self.sweep()
        else:
            self.trips()

    def trips(self):
        """Whoever hits all the keys at once falls over his own feet."""
        self.hits = [t for t in self.hits if t > self.time - 1] + [self.time]
        it = self.you
        if len(self.hits) > 7 and self.mode == "run" and it.still <= 0:
            self.hits = []
            it.still, it.flat, it.vx = 0.8, 0.5, 0
            self.sound("bumps")
            self.burst("stars", (it.x, it.y - 24), 5)

    def wants(self):
        """What he wants to do right now: which way, up, down."""
        way = self.arrows[0]
        if way:
            self.by_mouse = False
        elif self.mouse_moved:
            self.by_mouse = True
        up, down = self.up > 0, self.down > 0
        if self.by_mouse and self.mouse:
            way, up, down = head_for(self.you, *self.points_at())
        return way, up, down

    def points_at(self):
        """Where the mouse points. A bit beside the cheese or the hole still means the cheese or the hole."""
        x, y = self.mouse
        if self.n == 0:
            places = [c for i, c in enumerate(CHEESE) if self.back[i] <= self.t]
        else:
            places = [HOLE if self.load else WHEEL] if self.n == 4 else []
        best, most = (x, y), 44
        for a, b in places:
            if abs(a - x) < most and -60 < y - b < 24:
                best, most = (a, b), abs(a - x)
        return best

    def update(self, dt):
        self.up, self.down, self.swing = self.up - dt, self.down - dt, self.swing - dt
        if self.mode == "run":
            self.roll(dt)
        elif self.mode == "back":
            self.t = max(0, self.t - dt * self.length / 1.2)
        elif self.mode == "show":
            self.t = min(self.length, self.t + dt * 2)
        self.place(dt)

    def roll(self, dt):
        it, film = self.you, self.film
        self.t += dt
        if it.kind == "mouse":
            it.fast = 140 + 8 * (6 - self.load) if self.load else 180
        was = it.x, it.y
        did = it.step(dt, *self.wants())
        self.moved += abs(it.x - was[0]) + abs(it.y - was[1])
        if did == "jump":
            self.up = 0
            self.jumps += 1
            self.sound("step_wood")
            self.burst("dust", (it.x, it.y), 4)
        elif did == "drop":
            self.down = 0
        elif did == "land":
            self.burst("dust", (it.x, it.y), 3)
        elif did == "bonk":
            self.sound("knock")
        elif did == "wall":
            self.sound("bumps")
            self.shake(5, 0.2)
            self.burst("stars", (it.x, it.y - 24), 5)
        film.keeps(self.t, it)
        self.trail.append((it.x, it.y, self.toon.who.picture, self.toon.who.flip))
        if len(self.trail) > 24:
            self.trail.pop(0)
        self.idle = self.idle + dt if abs(it.vx) < 20 and it.still <= 0 else 0
        left = self.length - self.t
        if math.ceil(left) != self.seconds:
            self.tell()
        if left < 3 and int(left) != self.ticks:
            self.ticks = int(left)
            self.sound("tap")
        if self.n == 0:
            for i, (x, y) in enumerate(CHEESE):
                if self.t >= self.back[i] and abs(x - it.x) < 28 + self.reach and abs(y - it.y) < 26:
                    self.back[i] = self.t + 6
                    film.got.append(self.t)
                    self.eats.append((self.t, i))
                    self.gets((x, y - 14))
        elif self.n < 4:
            self.hunt()
        else:
            self.carry(dt)

    def gets(self, at, n=1):
        """n more pieces."""
        self.pieces += n
        self.sound("munch")
        self.burst("sparks", at, 4)
        self.tell()

    def rates(self):
        """The stars come between two films, so nothing lies over the house while he's running."""
        for i, much in enumerate(self.need):
            if self.pieces >= much and self.stars <= i:
                self.earn(i + 1)

    # ---- catching the one he was before

    def hunt(self):
        it, was = self.you, self.films[-1]
        x, y, how = was.at(self.t)
        near = abs(x - it.x)
        if it.still > 0 or near > KINDS[it.kind][2] + self.reach or abs(y - it.y) > 36:
            return
        if it.kind != "gran" or self.swing > 0:
            self.pow(it, was, x, y)

    def sweep(self):
        if self.swing <= -0.25 and self.you.still <= 0 and self.mode in ("run", "wait"):
            self.swing = 0.35
            self.sound("whoosh")
            x, y, how = self.films[-1].at(self.t)
            far = abs(x - self.you.x) > KINDS["gran"][2] + self.reach + 30
            if abs(y - self.you.y) > 60:
                self.float("The dog is %s" % ("upstairs" if y < self.you.y else "downstairs"), (self.you.x, self.you.y - 106), "bad")
            elif far:
                self.float("Too far away", (self.you.x, self.you.y - 106), "bad")

    def pow(self, it, was, x, y):
        """Got it. All the cheese it has on it is his, and it throws him back."""
        has = was.has(self.t)
        n = has - self.taken
        if n < 1 and self.moved > 120:
            n = 1                               # there's always something behind an ear
        self.taken, self.moved = has, 0
        self.catches += 1
        film = self.film
        film.pows.append((self.t, x, y))
        film.got += [self.t] * n
        if n > 1:
            self.float("+%d" % n, (x, y - 56), "good")
        self.star((x + it.x) / 2, y, 1)
        self.sound("pow")
        self.shake(6, 0.25)
        self.freeze(0.09)
        it.still, it.flat = 0.8, 0
        it.vx = 250 if it.x > x else -250
        if it.floor is not None:
            it.vy, it.floor = -190, None
        self.toons[-1].turn = 1
        for i in range(n):
            self.after(0.055 * i, self.fly, x, y)

    def star(self, x, y, big):
        a = Actor("pow_star", x, y - 8, scale=big, angle=random.randint(-20, 20), layer="air", shadow=False)
        a.pop(1.9)
        self.after(0.3, a.remove)

    def fly(self, x, y):
        a = Actor("cheese_bit", x, y, z=24, layer="air", shadow=False)
        a.x += random.randint(-14, 14)
        yield a.toss(x + random.randint(-46, 46), y - 6, 0.22, 34)
        yield a.fly_into(self.toon.who, 0.22, 30)
        self.gets((self.you.x, self.you.y - 30))

    # ---- the last film: the big piece has to get home, past everybody he has been

    def carry(self, dt):
        it = self.you
        self.quiet -= dt
        if not self.load:
            if abs(it.x - WHEEL[0]) < 32 + self.reach and abs(it.y - WHEEL[1]) < 10:
                self.loads(6)
                self.sound("right")
                self.wheel.pop()
                self.point(self.hole)
                self.tell()
        elif abs(it.x - HOLE[0]) < 34 + self.reach and abs(it.y - HOLE[1]) < 10:
            n = self.load
            self.loads(0)
            self.float("+%d" % n, (it.x - 20, it.y - 84), "good")
            self.gets((it.x, it.y - 20), n)
            self.point(self.wheel)
            self.hole.pop(1.4)
            self.sound("win")
        elif self.quiet <= 0:
            for f in self.films:
                x, y, how = f.at(self.t)
                if abs(x - it.x) < (34 if f.kind == "gran" else 26) and abs(y - it.y) < 28:
                    if self.load > self.keeps:
                        self.loads(self.load - 1)
                        if self.told < 3:
                            self.told += 1
                            self.float("You lost a slice", (it.x, it.y - 84 - 9 * self.load), "bad")
                    self.quiet = 1 + 0.4 * min(2, self.lost_rounds)
                    self.sound("board")
                    self.star(x, y, 0.8)
                    self.shake(3, 0.15)
                    a = Actor("cheese_bit", it.x, it.y, z=40, spin=1)
                    a.toss(it.x + random.randint(-50, 50), it.y, 0.5, 50)
                    self.after(0.7, a.remove)
                    break

    def loads(self, n):
        """So many slices lie on his back."""
        while len(self.on_back) > n:
            self.on_back.pop().remove()
        while len(self.on_back) < n:
            a = Actor("cheese_bit", 0, 0, scale=0.7, shadow=False)
            self.toon.who.attach(a, -6 + 3 * (len(self.on_back) % 2), -30 - 9 * len(self.on_back))
            self.on_back.append(a)
        self.load = n

    # ---- what everything looks like at this moment of the film

    def place(self, dt):
        t = self.t
        for k, f in zip(self.toons, self.films) if self.mode not in ("end", "fall") else ():
            x, y, how = f.at(t)
            k.turn = max(0, k.turn - dt * 2.6)
            k.put(x, y, how, self.time)
        if self.mode in ("run", "wait", "draw"):
            it = self.you
            step = self.mode == "draw" and self.toon.who.picture
            swing = 0
            if self.swing > 0:
                swing = 100 - 570 * (0.35 - self.swing)
            self.toon.put(it.x, it.y, it.how(), self.time, swing)
            if step:
                self.toon.who.picture = step
        if self.mode not in ("show", "end", "fall"):
            self.skins_()
            self.path(t)
        while self.mark < len(self.marks) and self.marks[self.mark][0] <= t and self.mode in ("run", "show"):
            m = self.marks[self.mark]
            self.mark += 1
            self.star(m[1], m[2], 1 if self.mode == "show" else 0.6)
            if self.mode == "show":
                self.laughs()
        self.cheeses(t)
        self.lamps(t)
        self.paper(dt)
        self.night(dt)
        self.guides()

    # ---- the key he needs next, over whoever he is

    def guides(self):
        it = self.you
        if self.mode not in ("run", "wait") or it.still > 0:
            self.wants_now = None
            self.tip.show()
            self.there.show()
            return
        if self.time < self.look_next:
            return
        self.look_next = self.time + 0.12
        self.tip.aside = 0, -9 * self.load      # over the cheese on his back
        self.wants_now = None
        self.there.show()
        if it.kind == "gran":
            x, y, how = self.films[-1].at(self.t + 0.1)
            near = abs(x - it.x) - KINDS["gran"][2] - self.reach
            if abs(y - it.y) < 40 and near < 70:
                self.tip.show("click" if self.by_mouse else "space", "Sweep", now=near < 12)
                return
        x, y = self.heads_to()
        way, up, down = head_for(it, x, y)
        first = self.mode == "wait" or self.idle > 1.2 or self.n == 0 and self.t < 1.2
        if self.by_mouse:
            self.tip.show()
            if first or up and self.jumps < 3:
                self.there.x, self.there.y = clamp(x, 80, 560), y - (92 if self.n == 4 else 46)     # over the arrow
                self.there.show("mouse", "Point up here" if up else "Point down here" if y > it.y + 26 else "Point here")
        elif up or down:
            key = "up" if up else "down"
            self.wants_now = key
            self.tip.show(key, "Jump up" if up else "Drop down", now=first or self.knows[key] < 4)
        elif way and first and it.floor is not None:
            self.tip.show("right" if way > 0 else "left", "Run")
        else:
            self.tip.show()

    def heads_to(self):
        """Where he should go now: the next cheese, where he can meet the one he's after, or the way home."""
        it, t = self.you, self.t
        if self.n == 4:
            return HOLE if self.load else WHEEL
        if self.n == 0:
            best, most = CHEESE[0], 9999
            for i, (x, y) in enumerate(CHEESE):
                far = abs(x - it.x) + 1.6 * abs(y - it.y) * (0.2 if t > 3 and not self.jumps else 1)
                if t > 3 and not self.jumps and y == it.y:
                    continue                    # he hasn't been upstairs yet
                if self.back[i] <= t and far < most:
                    best, most = (x, y), far
            return best
        was = self.films[-1]
        for k in range(16):
            x, y, how = was.at(t + k / 10)
            if abs(x - it.x) / it.fast + (0.45 if abs(y - it.y) > 40 else 0) <= k / 10 + 0.05:
                break
        return x, y

    def skins_(self):
        """Pale copies of where he was a moment ago, like under the paper of somebody who animates."""
        for i, s in enumerate(self.skins):
            k = len(self.trail) - 6 * (i + 1)
            s.alpha = 0
            if self.mode == "run" and k >= 0:
                x, y, pic, flip = self.trail[k]
                if abs(x - self.you.x) + abs(y - self.you.y) > 8:
                    f = under(x, y)
                    s.x, s.y, s.z, s.picture, s.flip, s.alpha = x, f - 1, f - y, pic, flip, 0.46 - 0.13 * i

    def cheeses(self, t):
        if self.cheese:
            for a in self.cheese:
                a.alpha = 1
            for when, i in self.eats:
                if when <= t < when + 6:
                    self.cheese[i].alpha = 0

    def lamps(self, t):
        """Wherever somebody runs in for the first time the lamp goes on."""
        you, time = self.you if self.mode == "run" else None, self.time
        for i, r in enumerate(self.rooms):
            if you and r[3] > t and abs(you.x - r[0]) < 41 and 0 <= r[1] - you.y < 60:
                r[3] = t
                self.wakes(i, r[0], r[1])
            if (r[3] > t) != (r[2] is not None):
                if r[2]:
                    r[2].remove()
                    r[2] = None
                    r[4] = back(*MOVES[i]) if i in MOVES else None
                else:
                    r[2] = back("room_%d" % i, LAMPS[i % 5], 4, r[1])
                    if r[4]:
                        r[4].remove()
                        r[4] = None
        if you and self.attic_first > t and you.y < ATTIC + 6:
            self.attic_first = t
        lit = self.attic_first <= t and self.mode not in ("end", "fall")
        if lit and not self.attic:
            self.attic = back("house_attic", 334, 4, 124)
        elif self.attic and not lit:
            self.attic.remove()
            self.attic = None
        # the television, the toy train and the washing machine
        a = self.rooms[5][4]
        if a:
            a.picture = "tv_%d" % (int(time * 7) * 5 % 3)
        a = self.rooms[7][4]
        if a:
            a.x = 333 + 9 * math.sin(time * 1.4)
        a = self.rooms[8][4]
        if a:
            runs = time % 5 < 3
            a.z = 5 - 288 + (abs(math.sin(time * 22)) * 2.5 if runs else 0)
            a.angle = 2 * math.sin(time * 31) if runs else 0

    def wakes(self, i, x, y):
        """What a room says when the light comes on."""
        if i == 0:
            self.burst("drops", (x - 12, y - 40), 8)
            self.sound("splash")
        elif i == 1:
            self.sound("metal")
        elif i == 2:
            self.sound("page")
        elif i == 6:
            self.sound("laugh")
        elif i == 7:
            self.sound("whistle")
            self.burst("smoke", (x - 18, y - 44), 4)
        elif i == 8:
            self.sound("motor")
        elif i == 9:
            self.sound("bottle")

    def path(self, t):
        """The pencil is where the other one will be in a moment, and its line is the way there."""
        hunts = 0 < self.n < 4 and self.mode in ("run", "wait")
        if not hunts and not (self.n == 4 and self.mode == "run"):
            if self.mode != "draw":
                self.pencil.x = -99
            self.line.points = []
            self.tag.x = self.tag_too.x = -99
            return
        ahead = 18 if hunts else 9
        if self.time >= self.path_next:
            self.path_next = self.time + 0.083
            points = []
            for f in self.films[-1:] if hunts else self.films:
                high = 20 if f.kind != "gran" else 34
                for k in range(1, ahead, 1 if hunts else 2):
                    x, y, how = f.at(t + k / 12)
                    points.append((int(x), int(y - high)))
                    x, y, how = f.at(t + (k + 0.6) / 12)
                    points.append((int(x), int(y - high)))
                    points.append(None)
            self.line.points = points
        if hunts:
            x, y, how = self.films[-1].at(t + 1.5)
            self.pencil.x, self.pencil.y, self.pencil.angle = x, y - 20, 9 * math.sin(self.time * 34)
            x, y, how = self.films[-1].at(t)
            on = self.films[-1].has(t) - self.taken
            self.tag.x, self.tag.y = x - 7 if on > 0 else -99, y - 46
            self.tag_too.x, self.tag_too.y = x + 9 if on > 0 else -99, y - 47
            self.tag.text = str(on)

    def paper(self, dt):
        """Thor draws, the sheets fly over to him, and the pile gets higher."""
        done = len(self.films) * self.length
        if self.mode in ("run", "wait"):
            done += self.t
        drawn = int(done * 12)
        self.number.text = "%d drawings" % drawn
        high = drawn / 4.4
        if self.mode != "fall":
            self.pile.z, self.thor.z = high - 236, high - 8
        runs = self.mode == "run"
        self.pen.angle = 16 * math.sin(self.time * 26) if runs else 0
        for p in self.papers:
            p[3] += dt
            a, k = p[0], p[3] / 0.7
            if k < 1:
                a.x = p[1] + (594 - p[1]) * k
                a.y = p[2] + (300 - high - p[2]) * k - 70 * k * (1 - k)
                a.angle = 200 * k
            elif a.alpha:
                a.alpha = 0
        if runs and self.time >= self.paper_next:
            self.paper_next = self.time + 0.4
            p = self.papers.pop(0)
            self.papers.append(p)
            p[0].picture, p[0].alpha = SHEETS[self.you.kind], 1
            p[1], p[2], p[3] = self.you.x, self.you.y - 26, 0
        # the film runs down both sides, and back up when it's wound back
        z = (len(self.films) * self.length + t_(self)) * 84 % 14
        for a in self.strips:
            a.z = -z
        self.time_mark.y = clamp(self.t / self.length, 0, 1) * 268

    def night(self, dt):
        """What moves outside."""
        c = self.cloud
        c.x += 5 * dt
        if c.x > 760:
            c.x = -110
        if self.time > self.blinks:
            self.eyes.alpha = 1 - self.eyes.alpha
            self.blinks = self.time + (0.14 if self.eyes.alpha == 0 else random.uniform(1.5, 4))

    # ---- the whole cartoon at once

    def laughs(self):
        self.sound("laugh")
        self.cheer(self.fans, 0.6)

    def show(self):
        self.mode = "back"
        self.sound("whoosh")
        self.loads(0)
        self.point()
        self.tip.show()
        self.wheel.alpha = 0
        yield self.until(lambda: self.t <= 0)
        for a in [p[0] for p in self.papers] + self.skins + [self.tag, self.tag_too, self.pencil, self.line, self.time_mark]:
            a.remove()
        for k in self.toons:
            k.rough = False
        self.fans = crowd("hall", colors="panthers", x=258, y=434, wide=560)
        self.mode, self.mark = "show", 0
        self.tell()
        yield self.until(lambda: self.t >= self.length)
        self.mode = "end"
        yield from self.looks_in()
        self.finish("The End", "You caught yourself %d %s." % (self.catches, "time" if self.catches == 1 else "times"), "It took 900 drawings.")

    def looks_in(self):
        """The two eyes from outside belong to somebody big, and she's hungry too."""
        self.call()
        self.blinks, self.eyes.alpha = 999, 0
        self.wheel.alpha = 1
        yield from self.steps_apart()
        self.sound("hull")
        self.shake(3, 0.9)
        her = back("rusty_looks", 262, 2.5, 352)
        shine = back("rusty_eyes", 262, 2.6, 352)
        for i in range(44):                     # the roof goes up like a lid
            k = i / 43
            k = k * k * (3 - 2 * k)
            self.lid.z, self.lid.angle = 3.5 - 124 + 66 * k, -2.5 * k
            if i % 9 == 0:
                self.burst("dust", (170 + i * 7, 116), 3)
            yield
        self.sound("gasp")
        for i in range(26):
            her.z += 82 / 26
            shine.z = her.z
            yield
        light = Actor("teal_light", 333, 306, layer="air", shadow=False, alpha=0.55)
        for k in self.toons:
            k.who.hop(20, 0.3)
            yield 0.07
        yield 0.5
        paw = Actor("rusty_paw", WHEEL[0] + 2, 206, z=206, shadow=False)
        for i in range(30):
            paw.z = 126 - 118 * math.sin(i / 29 * 1.57)
            yield
        self.sound("metal")
        self.wheel.pop(1.3)
        yield 0.22
        for i in range(24):
            paw.z += 6
            self.wheel.z += 6
            if i > 9:
                self.wheel.alpha = 0
            if i > 12:
                paw.alpha = 0
            yield
        light.remove()
        for i in range(9):                      # and she lets go of it
            k = 1 - i / 8
            self.lid.z, self.lid.angle = 3.5 - 124 + 66 * k, -2.5 * k
            her.z = shine.z = her.z - 9
            yield
        self.sound("stone")
        self.cheer([])                                 # nobody jumps, you only hear them
        self.shake(9, 0.4)
        for x in range(120, 560, 55):
            self.burst("dust", (x, 122), 4)
        self.fans.wave(1.4)
        yield from self.comes_down()

    def steps_apart(self):
        """Everybody gets down on the floor, and nobody stands in front of somebody else."""
        ways = []
        for floor in (TOP, LOW):
            here = [k for k in self.toons if (under(k.x, k.who.y - k.who.z) == LOW) == (floor == LOW)]
            here.sort(key=lambda k: k.x)
            n = len(here)
            for i, k in enumerate(here):
                wide = min(84, (RIGHT - LEFT) / max(1, n - 1)) if n > 1 else 0
                first = clamp(sum(q.x for q in here) / n - wide * (n - 1) / 2, LEFT + 8, RIGHT - 8 - wide * (n - 1))
                ways.append((k, k.x, k.who.y - k.who.z, first + wide * i, floor))
        for i in range(31):
            for k, x, y, to, floor in ways:
                p = i / 30
                x2 = x + (to - x) * p
                y2 = min(floor, y + 300 * p * p) if y < floor else floor
                k.put(x2, y2, 1 if to < x - 1 else 0, self.time)
                k.who.y, k.who.z = floor, floor - y2
            yield
        for k in self.toons:
            k.who.picture = "%s%s_%d" % (k.kind, "_rough" if k.rough else "", STANDS[k.kind])

    def comes_down(self):
        """That was too much for the pile of paper."""
        self.mode, high = "fall", self.pile.z
        self.number.text = "900 drawings"
        for i in range(12):
            a = Actor(SHEETS[ORDER[i % 4]], 594 + random.randint(-20, 20), 302 - i % 3, z=60 + i * 12, shadow=False)
            a.glide(random.randint(420, 640), 303 - i % 3, 1.1)
            self.after(0.02 * i, self.flutters, a)
        self.thor.wiggle()
        for i in range(34):
            k = (i / 33) ** 2
            self.pile.z = high + (30 - 236 - high) * k
            self.thor.z = self.pile.z + 228
            self.pile.angle = 2 * math.sin(i * 0.9)
            yield
        self.pile.angle = 0
        self.thor.hop(16)
        self.sound("paper")
        self.burst("dust", (594, 296), 8)
        yield 0.5

    def flutters(self, a):
        while a.z > 2:
            a.z = max(0, a.z - 3.2)
            a.angle = 40 * math.sin(a.z / 11)
            yield

    def demo(self):
        """The mouse gets some cheese, and then he's the cat and waits for it."""
        self.length, self.starts["cat"] = 4.1, (160, TOP)
        yield 0.3
        yield self.hold("right", 1.2)
        yield self.tap("up")
        yield 0.35
        yield self.hold("left", 0.95)
        yield self.until(lambda: self.n == 1 and self.mode == "wait")
        yield self.hold("right", 0.2)
        yield self.until(lambda: self.t > 2.2)
        yield self.hold("right", 0.5)
        yield 1.4


SHEETS = {"mouse": "cartoon_mouse_sheet", "cat": "cartoon_cat_sheet", "dog": "cartoon_dog_sheet", "gran": "cartoon_mouse_sheet"}


def t_(game):
    return game.t if game.mode != "stop" else 0


def head_for(it, x, y):
    """Which way to run, and if it takes a jump up or a drop down, to get to a place."""
    way = 0 if abs(x - it.x) < 8 else 1 if x > it.x else -1
    up = it.floor is not None and y < it.y - 58 and (it.y != TOP or WEST < it.x < EAST)
    if y < it.y - 58 and it.y == TOP and not WEST < it.x < EAST:
        way = 1 if it.x < 333 else -1
    down = it.floor is not None and y > it.y + 26 and abs(x - it.x) < 130
    return way, up, down
