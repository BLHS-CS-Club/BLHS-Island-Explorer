"""The first year. Nine kites over the roofs at sunrise and hardly any wind, so his is the one that keeps all the others up."""
import math
import random

from aloft import Swing
from minigame import Actor, Game, Line, Words, clamp, people, pictures, shuffled

pictures("kites.png", 108, 144, "k-butterfly k-parrot k-star k-six k-square k-violet k-long k-round k-green k-panther", whole=True)
pictures("hostess.png", 48, 66, "hostess", turns=True)
people("girl-braids girl-goggles boy-blond-letterman boy-letterman girl-headscarf boy-green-hoodie boy-knit-hat girl-curls boy-red-hair")

# three words are what the kite looks like, so those three never change
SAME = {"Papalote": "k-butterfly", "Papagayo": "k-parrot", "Cometa": "k-star"}
OTHERS = ["Barrilete", "Volantín", "Chiringa", "Chichigua", "Piscucha", "Pandorga"]
LOOKS = ["k-six", "k-square", "k-violet", "k-long", "k-round", "k-green"]
# who holds it, where they stand, and where their kite belongs in the sky. three heights, so nobody gets through by flying left and right
NINE = [("hostess", 356, 300, 334, 58), ("girl-braids", 36, 244, 42, 56), ("boy-green-hoodie", 150, 300, 114, 128), ("boy-blond-letterman", 526, 254, 484, 52),
        ("sister", 226, 300, 262, 126), ("girl-goggles", 604, 200, 594, 62), ("boy-letterman", 436, 300, 410, 124), ("boy-knit-hat", 124, 240, 188, 52),
        ("girl-headscarf", 506, 300, 544, 132)]
ROOFS = [(-30, 226, 172), (486, 238, 560)]
TREE = (640, 246, 84, 60)
BOW = [(64, 166), (92, 124), (149, 90), (228, 67), (319, 60), (411, 67), (490, 90), (547, 124), (575, 166)]
UP, HALF, TIRES, WEAK, DIVE = -math.pi / 2, math.pi, 40, 152, 170
LONG, CALM, GUST, SINK, BASE, REACH, TUG, LAST, HOLD, LOOSE, LITTLE = 74, 54, 62, 26, 147, 46, 1.1, 8, 1.5, 2.2, 0.4


def off(a, b):
    """How far it is from one way to the other, the short way round."""
    return (b - a + HALF) % (2 * HALF) - HALF


class Kites(Game):
    title = "Nine Kites"
    how = "Nine kites, and they all want to come down. Dive past one and it goes up again. Get all nine up at the same time."
    controls = [("arrows", "fly"), ("mouse", "flies too"), ("space", "pull the string")]
    scene = "morning"
    goals = ("Eight kites up at once", "All nine up at once", "All nine up for 8 seconds")
    sounds_like = "school"
    moves = []

    def start(self):
        self.mode, self.went, self.auto = "keep", None, False
        self.x, self.y, self.a, self.v, self.dash, self.rest, self.bent = 288., 176., UP, 120., 0., 0., 0.
        self.loose, self.tugged, self.empty = 0., False, 0
        self.want, self.chases, self.eaten, self.lazy, self.tumble = None, False, 0, 0, 0
        self.wind, self.most, self.nine, self.held_for, self.heavy, self.news = 1., 0, 0., [0.] * 10, None, -9
        self.streak_ = []
        self.near = Actor("wall", 320, 342, layer=None, shadow=False)
        self.near.y, self.near.z = 284, -58
        self.crown = Actor("treetop", 636, 286, shadow=False)
        self.pots = [Actor("pot", x, 304, shadow=False) for x in (18, 598)]
        # the strings are all one line, and the slack ones are another
        self.tight, self.slack = Line([], "#fff1d6", 1, layer="floor", alpha=0.85), Line([], "#ffb36b", 1, layer="floor")
        self.mine, self.gust = Line([], "#ffffff", 1, layer="floor"), Line([], "#fff1d6", 2, layer="floor", alpha=0)
        self.thor = Actor("thor", 288, 300, face="north", tint="#e2c2d0")
        self.kite = Actor("k-panther", self.x, self.y, joint="middle", shadow=False)
        self.tail = [[self.x, self.y + 30 + 9 * i] for i in range(10)]
        self.ribbon = Line([], "#f4b942", 2, shadow=False, layer="floor")
        self.bows = [Actor("petal", self.x, self.y, joint="middle", shadow=False) for _ in range(3)]
        words, looks = shuffled(OTHERS), shuffled(LOOKS)
        names = ["Papalote"] + shuffled(["Papagayo", "Cometa"] + words)
        self.nines, self.owners = [], []
        for i, (who, x, y, u, v) in enumerate(NINE):
            word = names[i]
            home = y - (84 if who == "sister" else 90)
            k = Actor(SAME.get(word) or looks.pop(), x, home, joint="middle", shadow=False, alpha=0)
            k.i, k.word, k.home, k.sky, k.seen, k.speed_ = i, word, (x, home), (u, v), 0., 0.
            k.h, k.up, k.lift, k.calm, k.here, k.pace, k.gull = 0., False, 0., 0., False, random.uniform(0.9, 1.12), None
            self.nines.append(k)
            one = Actor(who, x, y, face="north" if y > 290 else "south", shadow=y > 290, alpha=1 if i in (0,) else 0, tint="#d9b4c0" if y > 290 else "#f6d3c4")
            k.who = one
            self.owners.append(one)
        self.petals = [Actor("petal", random.uniform(0, 640), random.uniform(0, 290), joint="middle", shadow=False, angle=random.uniform(0, 360)) for _ in range(6)]
        self.dial = Words("8:30", 320, 40, size=1, plate=True)
        self.comes(self.nines[0], 0.42)

    # ---- his kite

    def fly(self, dt):
        if self.eaten > 0:                                          # the tree had it for a moment, and spits it out again
            self.eaten -= dt
            if self.eaten <= 0:
                self.a, self.v, self.y, self.kite.alpha = UP, 230., 150., 1
                self.sound("pop")
                self.burst("confetti", (self.x, 170), 6)
            return
        across, down = self.arrows
        if self.mode == "ride":
            return
        if self.tumble > 0:                                         # a gull flew into it, and it spins down a little way
            self.tumble -= dt
            self.a += 13 * dt
            self.v = 100
            self.y = min(270, self.y + 74 * dt)
            return
        turn = 4.4
        if across or down:
            self.chases, self.want = False, math.atan2(down, across)
        elif self.mouse_moved:
            self.chases = True
        elif not self.chases:
            self.want = None
        if self.chases and self.mouse and not (across or down):
            dx, dy = self.mouse[0] - self.x, self.mouse[1] - self.y
            d = math.sqrt(dx * dx + dy * dy)
            self.want = math.atan2(dy, dx) if d > 12 else None
            turn += clamp((90 - d) / 30, 0, 3)                      # close to the pointer it turns tighter, or it flies in circles round it
        if self.auto:
            self.want = self.wish()
        want = self.want
        if want is None:
            want, turn = UP, 1.4
            self.lazy += dt
        else:
            self.lazy = 0
        d = off(self.a, want)
        if abs(d) > 2.5:                                            # a half turn goes over the top, or under it when there's no room
            d = abs(d) * (1 if (math.cos(self.a) > 0) == (self.y > 130) else -1) * -1
        b = clamp(d, -turn * dt, turn * dt)
        self.a += b
        self.bent += abs(b) - self.bent * 3 * dt
        self.v += ((90 if self.loose > 0 else max(105, BASE + DIVE * math.sin(self.a) - self.bent * TIRES)) - self.v) * min(1, 1.4 * dt)   # it's only fast when it comes from above, and turning costs speed
        go = self.v
        self.rest -= dt
        if self.dash > 0:
            self.dash -= dt
            go += 260
        self.x = clamp(self.x + math.cos(self.a) * go * dt, 16, 624)
        self.y = clamp(self.y + math.sin(self.a) * go * dt, 26, 280)
        if ((self.x - TREE[0]) / TREE[2]) ** 2 + ((self.y - TREE[1]) / TREE[3]) ** 2 < 0.36:
            self.eaten, self.kite.alpha = 1.2, 0
            self.sound("leaves")
            self.crown.wiggle()
            return
        for left, top, right in ROOFS:
            if left - 8 < self.x < right + 8 and self.y > top - 6:
                self.y, self.a, self.v = top - 7, UP + random.uniform(-0.6, 0.6), 110
                self.sound("tap")

    def tug(self):
        if self.swing:
            self.swing.on = True
        if self.rest <= 0 and self.loose <= 0 and not self.eaten > 0 and self.mode != "ride":
            self.dash, self.rest, self.tugged = 0.35, TUG, True
            self.sound("whoosh")
            self.thor.hop(8)

    def press(self, key):
        if key == "space":
            self.tug()

    def click(self, x, y, thing):
        self.tug()

    def wish(self):
        """Where he'd fly if he did it by himself, for the start sign."""
        some = [k for k in self.nines if k.here and k.calm <= 0]
        k = min(some, key=lambda k: k.h) if some else self.nines[0]
        return math.atan2(k.y - self.y, k.x - self.x)

    # ---- the others

    def comes(self, k, h=0.):
        """Somebody comes with a new kite, and it's still in their hands."""
        k.here, k.who.alpha = True, 1
        k.h = k.seen = h
        k.up = h > 0
        k.alpha = 1
        k.who.pop(1.15)

    def sink(self, dt):
        if self.mode == "ride":
            return
        self.loose -= dt
        if self.tugged and self.dash <= 0:                          # he pulled and nobody was there, so the string hangs loose for a moment
            self.tugged = False
            if self.mode == "keep" and self.went is not None:
                self.loose = LOOSE
                self.sound("plop")
                if self.empty < 4:
                    self.empty += 1
                    self.float("Missed", (self.x, self.y - 24), "bad")
        t = self.time_()
        pace = (1. if t > 20 else 0.8) * (0.75 + 0.5 * min(1, t / LONG)) * (1.8 if CALM < t < GUST else 1)
        missing = sum(1 for k in self.nines if k.here and not k.up)
        if missing:                                                 # the last ones are the hardest, so they get a little more time
            pace *= 0.72 if missing < 4 else 0.85
        for k in self.nines:
            if not k.here:
                continue
            k.calm -= dt
            if k.up and self.mode == "keep" and self.went is not None:
                if k.lift > 0:
                    k.h = min(1, k.h + 2.2 * dt)
                    k.lift -= 2.2 * dt
                else:
                    k.h -= dt / (SINK * k.pace) * pace * (3 if k is self.heavy else 1)
                if k.h <= 0:
                    self.down(k)
            k.speed_ += ((k.h - k.seen) * 90 - k.speed_ * 9) * dt       # it swings a little past its place and back
            k.seen += k.speed_ * dt
            s, w = k.seen, self.time * 1.3 + k.i * 2
            bad = k.up and k.h < 0.3
            hx, hy = k.home
            u, v = k.sky
            k.x = hx + (u - hx) * s + math.sin(w) * 5 * min(1, s * 2)
            k.y = hy + (v - hy) * s + math.cos(w * 1.4) * 3
            if self.mode == "keep":
                k.angle = (math.sin(self.time * 9 + k.i) * 24 if bad else math.sin(w * 1.2) * 7) if k.up else 0
            if self.mode != "ride" and k.calm <= 0 and self.eaten <= 0 and self.tumble <= 0 and (k.x - self.x) ** 2 + (k.y - self.y) ** 2 < REACH * REACH:
                self.push(k)

    def push(self, k):
        flat = abs(math.sin(self.a)) < 0.3                          # from the side there's hardly any wind, no matter how hard he pulls
        go = self.v + (200 if self.dash > 0 and self.bent < 0.8 and not flat else 0)
        if self.mode == "pull":
            return self.pull(k)
        if self.loose > 0:
            return
        self.tugged = False
        k.calm = 0.8
        if go < WEAK and self.went is not None:                                             # hardly any wind, so it only shakes a little
            k.lift, k.calm = 0.1 if k.up else 0, 0.5
            k.pop(1.08)
            if self.slow_ones < 3 and self.time > self.told:
                self.slow_ones, self.told = self.slow_ones + 1, self.time + 5
                self.float("From above!" if flat else "Too slow", (k.x, k.y - 20), "bad")
                self.news = self.time + 3
                self.call("From the side it only shakes. Dive at it!" if flat else "Too slow! Come from above, or press Space.")
            return
        new, low = not k.up, k.h < 0.3
        k.lift, k.up = LITTLE if self.v < WEAK else 0.7 if go < 190 else 0.9 if go < 240 else 1., True   # a pull only gets it halfway up, a dive all the way
        self.sound("whoosh")
        k.pop(1.25)
        self.blow(k, 4 if new or low else 2)
        if new:
            self.said(k)
            k.who.hop(12)
        if k is self.heavy:
            self.shoo(k)
        if self.went is None:
            self.went = self.time

    def down(self, k):
        k.h, k.up = 0., False
        self.sound("drop")
        if k is self.heavy:
            self.shoo(k)

    def said(self, k, seconds=1.1):
        k.who.say(k.word + "!", seconds)

    def blow(self, at, n):
        """The wind his kite makes takes a few petals along."""
        for p in self.petals[:n]:
            if abs(p.x - at.x) > 60:
                p.x, p.y = at.x + random.uniform(-14, 14), at.y + random.uniform(-10, 14)
                p.push = random.uniform(-90, 90), random.uniform(-150, -40)
        self.petals = self.petals[n:] + self.petals[:n]

    def shoo(self, k):
        self.heavy = None
        g, k.gull = k.gull, None
        if g:
            k.drop(g)
            self.sound("gull")
            self.run(self.away(g))

    def crosses(self):
        """A gull comes across at the height he's flying at, so nobody gets by with going left and right."""
        side = 1 if self.x < 320 else -1
        g = Actor("gull-flap", 320 + side * 360, clamp(self.y, 50, 236), shadow=False, flip=side < 0, joint="middle")
        self.sound("gull")
        hit = False
        while -60 < g.x < 700:
            g.x -= side * 250 * self.dt
            g.y += clamp(self.y - g.y, -22, 22) * self.dt * (0 if hit else 1)
            g.picture = "gull" if int(self.time * 7) % 3 == 0 else "gull-flap"
            if not hit and self.eaten <= 0 and self.mode == "keep" and (g.x - self.x) ** 2 + (g.y - self.y) ** 2 < 28 * 28:
                hit = True
                self.tumble = 1.1
                self.sound("wings")
                self.sound("wrong")
                self.shake(3, 0.2)
                self.burst("dust", (self.x, self.y), 6)
                g.say("!", 0.7)
            yield
        g.remove()

    def away(self, g):
        g.say("!", 0.6)
        yield g.glide(g.x + (260 if g.x > 320 else -260), -60, 1.1)
        g.remove()

    def lands(self):
        """A fat gull sits down on the highest one."""
        some = [k for k in self.nines if k.up and k.h > 0.5]
        if not some or self.heavy:
            return
        k = max(some, key=lambda k: k.h)
        g = Actor("gull_fat", -40 if k.x > 320 else 680, 20, shadow=False, flip=k.x < 320)
        self.sound("gull")
        while abs(g.x - k.x) > 8 or abs(g.y - k.y + 20) > 8:
            g.x += clamp(k.x - g.x, -4, 4)
            g.y += clamp(k.y - 20 - g.y, -3, 3)
            yield
        k.attach(g, 0, -22)
        k.gull, self.heavy = g, k
        self.sound("tap")

    # ---- what you see

    def time_(self):
        return 0. if self.went is None else self.time - self.went

    def show(self, dt):
        """The strings, the tail, the petals and where everybody looks."""
        if self.mode == "ride":
            self.odd = (self.odd + 1) % 3
            return self.drift(dt * 3) if self.odd == 1 else None
        k = self.kite
        k.x, k.y, k.angle = self.x, self.y, math.degrees(self.a) + 90 + (math.sin(self.time * 17) * 26 if self.loose > 0 else 0)
        pull = clamp((self.x - 288) * 0.07, -20, 20)
        self.thor.x += clamp(288 + pull - self.thor.x, -60 * dt, 60 * dt)
        # the tail comes after it, one piece pulling the next one
        px, py = self.x - math.cos(self.a) * 33, self.y - math.sin(self.a) * 33
        for i, p in enumerate(self.tail):
            p[1] += 26 * dt
            p[0] += math.sin(self.time * 9 - i) * 14 * dt
            dx, dy = p[0] - px, p[1] - py
            d = math.sqrt(dx * dx + dy * dy) or 1
            if d > 9:
                p[0], p[1] = px + dx / d * 9, py + dy / d * 9
            px, py = p
        shown = self.eaten <= 0
        self.ribbon.points = [(p[0], p[1]) for p in self.tail] if shown else []
        for n, b in enumerate(self.bows):
            p, q = self.tail[n * 3 + 3], self.tail[n * 3 + 2]
            b.x, b.y, b.alpha, b.angle = p[0], p[1], 1 if shown else 0, math.degrees(math.atan2(p[1] - q[1], p[0] - q[0]))
        fast = self.dash > 0 or self.v > WEAK
        if fast and shown:
            self.streak_.append((self.x, self.y))
            self.streak_ = self.streak_[-14:]
        elif self.streak_:
            self.streak_.pop(0)
        c, s = math.cos(self.a + 1.57) * 17, math.sin(self.a + 1.57) * 17
        self.gust.points = [(x + c, y + s) for x, y in self.streak_] + [None] + [(x - c, y - s) for x, y in self.streak_] if len(self.streak_) > 1 else []
        self.gust.alpha = 0.45
        self.odd = (self.odd + 1) % 3
        if self.odd == 1:
            self.drift(dt * 3)
        if self.odd:
            return
        tight, slack = [], []
        for k in self.nines:
            if not k.up:
                continue
            hx, hy = k.home if self.mode == "keep" else self.knot
            bad = k.h < 0.3 and self.mode == "keep"
            sag = 26 if bad else 5
            out = slack if bad else tight
            hy += 30 if self.mode == "keep" else 0
            dx, dy = k.x - hx, k.y + 24 - hy
            for i in range(5 if bad else 3):
                f = i / (4 if bad else 2)
                out.append((hx + dx * f + (math.sin(self.time * 5 + i * 2 + k.i) * 5 if bad and 0 < i < 4 else 0), hy + dy * f + sag * 4 * f * (1 - f)))
            out.append(None)
        self.tight.points, self.slack.points = tight, slack
        hx, hy = self.thor.x + 12, 300 - 50
        dx, dy = self.x - hx, self.y - hy
        sag = 4 if fast else 16
        self.mine.points = [(hx + dx * i / 6, hy + dy * i / 6 + sag * 4 * i / 6 * (1 - i / 6)) for i in range(7)] if shown else []

    def drift(self, dt):
        """The petals go where the wind goes, and straight down when there isn't any."""
        for p in self.petals:
            vx, vy = getattr(p, "push", (0, 0))
            p.push = vx * (1 - 2 * dt), vy * (1 - 2 * dt)
            p.x += (vx - 46 * self.wind + math.sin(self.time * 2 + p._id) * 10) * dt
            p.y += (vy + 22 + (1 - min(1, self.wind)) * 26) * dt
            p.angle += (60 + 200 * abs(vx) / 90) * dt
            if p.y > 296 or p.x < -12 or p.x > 660:
                p.x, p.y = (random.uniform(200, 660), -8) if self.wind < 2 else (652, random.uniform(0, 260))

    def look(self):
        """Everybody follows a kite with their eyes. The ones in front have their backs to us."""
        for k in self.nines:
            if k.here and self.mode != "ride":
                dx = (self.x if k.up else k.x) - k.who.x
                side = "" if abs(dx) < 50 else "-east" if dx > 0 else "-west"
                k.who.face = ("north" if k.who.y > 290 else "south") + side

    def update(self, dt):
        self.fly(dt)
        self.sink(dt)
        self.show(dt)
        if self.mode == "keep" and self.went is not None:
            up = sum(1 for k in self.nines if k.up)
            self.up = up
            for n in range(1, 10):                              # how long that many have been up without a break
                self.held_for[n] = self.held_for[n] + dt if up >= n else 0
                if n > self.most and self.held_for[n] > HOLD:
                    self.most = n
            self.nine = max(self.nine, self.held_for[9])
            for n, there in ((1, self.most >= 8), (2, self.most >= 9), (3, self.nine >= LAST)):
                if there and self.given < n:
                    self.given = n
                    self.earn(n)
            t = self.time_()
            now = 30 + int(t * 30 / 100)
            self.dial.text = "8:%d" % min(59, now)

    given, odd, up, knot, slow_ones, told, swing = 0, 0, 0, (320, 262), 0, 0, None

    # ---- how the morning goes

    def play(self):
        self.point(self.nines[0])
        self.call("Fly past her kite!")
        self.every(0.12, self.look)
        yield self.until(lambda: self.went is not None, 15)
        if self.went is None:
            self.push(self.nines[0])
        self.point()
        self.run(self.alarm())
        self.say_now()
        yield 5
        self.comes(self.nines[1])
        self.sound("pop")
        yield 4
        self.comes(self.nines[2])
        self.sound("pop")
        self.run(self.first())
        for k in self.nines[3:]:
            yield 4.6
            self.comes(k)
            self.sound("pop")
            if k.i == 6:
                self.run(self.late(k.who))
        yield self.until(lambda: self.time_() > CALM)
        yield from self.no_wind()
        yield self.until(lambda: self.time_() > LONG)
        yield from self.together()

    def say_now(self, text=None):
        self.call(text or "Keep them all up!", "%d of %d are up" % (self.up, sum(1 for k in self.nines if k.here)) if not text else None)

    def first(self):
        """The first time one's nearly down, everything goes slower and the arrow shows it."""
        k = self.nines[0]
        yield self.until(lambda: any(k.up and k.h < 0.36 for k in self.nines), 14)
        low = [k for k in self.nines if k.up and k.h < 0.4]
        if not low:
            return
        k = low[0]
        self.point(k)
        self.call("It's coming down! Fly past it again.")
        self.slow(1.4, None, 0.45)
        yield self.until(lambda: k.h > 0.5 or not k.up, 5)
        self.point()

    def alarm(self):
        """The two lowest ones get shouted for, and every little while there's a gull."""
        gulls, passes = [32, 47, 66], 19
        last = {}
        shown = None
        while self.mode == "keep":
            low = sorted([k for k in self.nines if k.up and k.h < 0.3], key=lambda k: k.h)[:2]
            for k in low:
                if self.time - last.get(k.i, -9) > 2.6 and not k.who.bubble:
                    last[k.i] = self.time
                    self.said(k)
                    self.sound("tick")
            if gulls and self.time_() > gulls[0]:
                gulls.pop(0)
                self.run(self.lands())
            if self.time_() > passes and not CALM - 3 < self.time_() < GUST:
                passes += random.uniform(5.5, 7.5)
                self.run(self.crosses())
            here = sum(1 for k in self.nines if k.here)
            if self.time > self.news and (shown != (self.up, here) or self.news > 0):
                self.news = 0
                shown = self.up, here
                self.say_now()
            yield 0.15

    def late(self, who):
        """Every morning somebody comes up the stairs and asks if this is the right room."""
        yield 0.4
        who.say("Is this {where}?", 1.8)
        yield 2.2
        who.say("Oh. Never mind.", 1.5)

    def no_wind(self):
        self.news = self.time + 7
        self.call("The wind's gone! Keep them up!")
        self.darkness = 0.22
        self.wind = 0
        yield 7.6
        self.wind = 6
        self.darkness = 0
        self.sound("wind")
        self.shake(3, 0.4)
        for k in self.nines:
            if k.up:
                k.lift = 0.5
        shirt = Actor("shirt", 670, 90, joint="middle", shadow=False, layer="air")
        shirt.turn(-700, 2)
        yield shirt.glide(-40, 150, 1.6)
        shirt.remove()
        self.wind = 1.

    # ---- the big one

    def together(self):
        """All nine strings go to one rope, and at the other end of it is the biggest kite there is."""
        self.mode, self.pulls, self.clock_ = "pull", 0, 0
        if self.heavy:
            self.shoo(self.heavy)
        self.call("Pull up the big one! Fly past every kite.")
        self.big = Actor("big_kite", 320, 440, joint="middle", layer="floor", shadow=False)
        order = sorted(self.nines, key=lambda k: k.x)
        for k, (x, y) in zip(order, BOW):
            k.up, k.h, k.lift, k.home, k.sky, k.angle = True, 1., 0, (k.x, k.y), (x, y), (x - 320) * 0.06
            k.seen, k.speed_ = 0., 0.
        self.sound("rope")
        n = 0
        while self.pulls < 26:
            yield 0.1
            n += 0.1
            self.knot = 320, clamp(self.big.y - 118, 100, 262)
            if n > 1.5:
                n = 0
                self.pulls += 1
        yield from self.lift_off()

    def pull(self, k):
        k.calm = 3
        self.sound("whoosh")
        self.pulls += 1
        k.pop(1.3)
        k.speed_ -= 3
        self.said(k)
        self.blow(k, 4)
        self.big.glide(320, 440 - 290 * min(1, self.pulls / 26), 0.5)

    def lift_off(self):
        """There's a swing on the big one, and the rest of it is in aloft.py."""
        self.call()
        self.mode = "ride"
        self.tight.points, self.slack.points, self.mine.points, self.ribbon.points, self.gust.points = [], [], [], [], []
        for b in self.bows:
            b.alpha = 0
        self.swing = Swing(self)
        yield from self.swing.goes()

    def done(self):
        n = self.most
        self.finish("It's nine o'clock!", "%d kites were up at the same time." % n if n > 1 else "One kite was up." if n else "They all came down.")

    def demo(self):
        self.auto = True
        yield 24
