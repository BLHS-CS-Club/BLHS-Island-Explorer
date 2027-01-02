"""Year 1, pom. On a dance team everybody does the same thing in the same moment, so seven dancers do exactly what Thor does,
each one turned by an eighth. Every one of the eight has a pom-pom for a little kid from town, and that's the dance partner.

The floor is round and we see it from the side. A spot on it is (u, v), counted from the middle: u goes to the right and v comes
toward us. turned(u, v, 1) is the same spot an eighth further around, and that's the whole trick.
"""
import math
import random

from minigame import Actor, Game, KeyPlate, clamp, pictures, shuffled

MX, MY, FLAT = 320, 226, 0.28                        # the middle of the floor, and how flat it looks from here
GX, GY, GW, GH = 320, 84, 0.44, 0.193                # the same floor in the mirror
FAST, NEAR, FAR, EDGE = 235, 60, 240, 290            # his speed, and how close to the middle and how far out he gets
REACH, TOGETHER, GRAB = 39, 78, 0.15                 # how close a kid has to be, how close to the middle everybody meets, and how long it needs to grab it
HEADS = 85, 77, 79, 78, 76, 79, 76, 79              # how high over the feet of each of them a bubble hangs
SIDES = "south south-east east north-east north north-west west south-west".split()
TURN = [(math.cos(k * math.pi / 4), math.sin(k * math.pi / 4)) for k in range(8)]
GOLDS = ["gold%d" % n for n in range(8)]

for _pose in ("low2", "up2", "low1", "up1"):
    pictures("eight_%s.png" % _pose, 84, 102, ["%s-%d" % (_pose, n) for n in range(12)], turns=True, whole=True)
pictures("eight_v.png", 84, 102, ["%s-%d" % (p, n) for n in range(12) for p in ("v2", "v1")], whole=True)
pictures("kid_run.png", 28, 42, ["kid%d-r%d" % (n, f) for n in range(13) for f in range(8)], whole=True)
pictures("kid_wait.png", 28, 42, ["kid%d-w%d" % (n, f) for n in range(13) for f in range(4)], whole=True)
pictures("kid_want.png", 28, 72, ["kid%d-%s%s%d" % (n, c, p, f) for n in range(13) for c in "xy" for p, m in (("r", 8), ("w", 2)) for f in range(m)], whole=True)
pictures("kid_got.png", 32, 46, ["kid%d-%s%d" % (n, c, f) for n in range(13) for c in "tgh" for f in range(2)], whole=True)
pictures("eight_floor.png", 600, 168, ["floor%d" % n for n in range(8)], whole=True)
pictures("eight_small.png", 264, 116, ["small%d" % n for n in range(8)], whole=True)
pictures("eight_gold.png", 56, 72, ["gold%d" % n for n in range(8)], whole=True)
# the flower in the mirror: a ring of eight pom-poms, further out in every row and further around in every column
pictures("eight_near.png", 136, 68, ["ring%d-%d" % (r, t) for r in range(10) for t in range(5)], whole=True)
pictures("eight_wide.png", 264, 124, ["ring%d-%d" % (r + 10, t) for r in range(10) for t in range(5)], whole=True)
pictures("eight_petal.png", 28, 22, "petal0 petal1 bud tiny0 tiny1", whole=True)
pictures("eight_thinks.png", 28, 30, "thinks0 thinks1", whole=True)
pictures("eight_bulbs.png", 688, 204, ["bulbs%d" % n for n in range(3)], whole=True)
# light has to keep its empty edges, or it's a box
for _name, _w, _h in (("glow", 120, 120), ("middle", 260, 90), ("under", 78, 27), ("gilt", 78, 27), ("sun", 600, 168), ("beam", 260, 300), ("pool", 460, 130)):
    pictures("eight_%s.png" % _name, _w, _h, ["eight_" + _name], whole=True)
pictures("eight_shine.png", 184, 194, ["eight_shine_%s%d" % (h, n) for h in ("red", "wine", "night") for n in range(4)], whole=True)
pictures("eight_lamps.png", 392, 204, ["lamps0", "lamps1"], whole=True)
pictures("eight_captain.png", 77, 72, ["captain%d" % n for n in range(5)], whole=True)


# the colors of an hour: the wood, the lid, the golden dancers and the people
SUNSET = "#ffd6a6", "#ffe8cc", "#ffffff", "#ffffff"
WINE = "#d6a4b8", "#d0a2c0", "#e2b0b8", "#eed2dc"
NIGHT = "#7d79bd", "#8682c4", "#7672ac", "#c4c0ee"
GALA = "#ffe6bc", "#fff0d0", "#ffffff", "#ffffff"          # every lamp is on

# where the eleven golden dancers stand, and there's one for every time the team won state
GOLD = [(44, 191), (68, 177), (94, 167), (120, 160), (147, 154), (488, 153), (511, 157), (534, 163), (557, 171), (579, 182), (599, 195)]
CRANK = 104, 222                                     # where the crank turns, and the captain stands next to it

# the flower in the mirror, from the outside to the inside: the color of a ring, how far out it is when they run, and when it's open
RINGS = [("#ffffff", 0.84, 94), ("#ffc84a", 0.67, 77), ("#ff78aa", 0.5, 60), ("#46e0d0", 0.34, 43), ("#ffffff", 0.19, 26)]


def turned(u, v, k):
    c, s = TURN[k % 8]
    return u * c - v * s, u * s + v * c


def far(u, v):
    return math.sqrt(u * u + v * v)


def between(a, b, k):
    """A color on the way from one to the other, for the evening."""
    return "#" + "".join("%02x" % int(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k) for i in (1, 3, 5))


class Eight(Game):
    title = "Eight of You"
    how = "Everybody on the team does what you do. Get each one of you next to a little kid, then run to the middle together. Ten times is good."
    controls = [("arrows", "run"), ("mouse", "run there"), ("space", "leap")]
    arrows_by = "mouse"
    scene = "eight_red"
    goals = (8, 10, 13)
    school = "The Pantherettes teach dance classes for the town's little kids, and the kids get to dance at a real game."
    sounds_like = "kids"
    moves = ["birds"]

    # ---- the place ----

    def flat(self, picture, x, bottom, row, **more):
        """Something that lies behind everybody or on the floor. row says who's in front of whom down there."""
        return Actor(picture, x, row, z=row - bottom, layer="floor", shadow=False, **more)

    def start(self):
        self.wine = self.flat("eight_wine", 320, 342, 1, alpha=0)
        self.dark = self.flat("eight_night", 320, 342, 2, alpha=0)
        self.water = self.flat("eight_shine_red0", 74, 327, 3)
        self.lid = self.flat("eight_mirror", 320, 172, 5)
        self.lamps = self.flat("lamps0", 320, 182, 5.5, alpha=0.5)
        self.map = self.flat("small0", GX, GY + 58, 6, alpha=0.6)
        self.petals = [self.flat("petal0", GX, GY, 7) for k in range(8)]
        self.rings = [self.flat("ring0-0", GX, GY, 7.1 + n / 10, tint=ring[0], alpha=0) for n, ring in enumerate(RINGS)]
        self.bud = self.flat("bud", GX, GY + 11, 7.9)
        self.tiny = [self.flat("tiny0", GX, GY, 8, alpha=0) for k in range(8)]
        self.path, self.open, self.has_rings = [], 0, 1
        self.rim = self.flat("eight_ring", 320, 328, 20)
        self.wood = self.flat("floor0", MX, MY + 84, 21)
        self.sun = self.flat("eight_sun", MX, MY + 84, 22)
        self.heart = self.flat("eight_middle", MX, MY + 45, 23, alpha=0)
        self.bulbs = self.flat("bulbs0", 320, 328, 24, alpha=0.25)
        self.hour = self.now = SUNSET
        self.wood.tint = self.rim.tint = self.map.tint = SUNSET[0]
        self.lid.tint = SUNSET[1]
        self.gold = []
        for x, y in GOLD:
            g = Actor("gold0", x, y)
            g.u, g.v, g.awake, g.phase, g.shown = x - MX, (y - MY) / FLAT, False, len(self.gold) * 0.7, 0
            self.gold.append(g)
        x, y = CRANK                                        # its row is 194, so whoever dances past it is in front of it
        self.hub = Actor("eight_hub", x, 194, z=194 - y, shadow=False)
        self.bar = Actor("eight_bar", x, 193.8, z=204.8 - y, joint="bottom", shadow=False)
        self.ball = Actor("eight_ball", x, 193.9, shadow=False)
        self.captain = Actor("captain1", 56, 242)
        self.crank = 0
        self.parents = Actor("eight_parents", 320, 312, layer="air", shadow=False)

        self.u, self.v = 0, 152
        self.vu = self.vv = 0
        self.way, self.follows = 0, False              # which of the eight sides he looks to, and if he runs after the mouse
        self.z, self.leaps, self.lands = 0, 0, 0
        self.stuck, self.pose, self.ta_da = 0, None, 0
        self.lean, self.angle, self.turns = 0, 0, 0
        self.spring, self.lasts, self.runs, self.still = 1, 15, False, 0
        self.flowers, self.sets, self.took, self.stops = 0, 0, 0, 1
        self.colors, self.mood, self.last, self.asked = False, "waits", None, None
        self.wound, self.ticked = False, 0
        self.beat, self.tempo = 0, 120
        self.kids, self.eight = [], []
        self.deck = shuffled(range(12))
        for k in range(8):
            who = Actor("low2-%d" % k, 0, 0)
            who.k, who.partner, who.was, who.sign = k, None, None, None
            self.eight.append(who)
        self.thor = self.eight[0]
        self.thor.lit = True
        self.spots = [self.flat("eight_under", 0, 0, 25, alpha=0) for k in range(11)]
        self.stand = Actor("eight_stand", MX, MY - 1, z=-21, shadow=False, alpha=0)
        self.pool = self.flat("eight_pool", MX, MY + 65, 23.5, alpha=0)
        self.beam = Actor("eight_beam", MX, MY - 0.5, z=-10, shadow=False, alpha=0)
        self.paw = self.flat("eight_paw", GX, GY + 27, 9, alpha=0)
        self.circle, self.high_up = 0, 0
        self.late, self.sister, self.brother, self.quiet, self.read, self.at_once, self.when = 0, False, None, 0, 0, 0, -9
        self.apart = True                               # nobody thinks of a partner while they're all in one heap
        self.pace = 1
        self.tip = KeyPlate("right", "Run", self.thor, y=18)
        self.first_kids()
        self.move_kids(0)                               # twice, because whoever waits only moves every second time
        self.move_kids(0)
        self.show(0)
        self.glass()

    def first_kids(self):
        """The first eight sit exactly between the dancers, so one step gets all of them. That's how he finds out."""
        a = math.pi / 2 + math.pi / 8
        for k in range(8):
            self.kid(*turned(165 * math.cos(a), 165 * math.sin(a), k), here=True)
        self.missing = 8

    # ---- the story ----

    def play(self):
        self.on_top()
        yield self.until(lambda: self.missing < 8 or self.time > 25)
        self.captain.say("See? They all do what you do.", 3)
        yield self.until(lambda: self.flowers > 0 or self.time > 25)
        self.runs = self.wound = True
        began = self.time
        yield self.until(lambda: self.new_ones(began + 13))
        self.mood = "runs"
        for k in self.kids[::2]:                        # and half of them get up right now, so it's true
            if k.mood == "waits":
                k.mood = "runs"
            elif k.mood == "comes":
                k.after = "runs"
        self.tell("Some kids run now. Get next to them!")
        yield self.until(lambda: self.new_ones(began + 33))
        self.run(self.evening())
        yield self.until(lambda: self.new_ones(began + 53))
        self.run(self.night())
        yield self.until(lambda: self.time > began + 80 and not self.ta_da)
        yield from self.wake_up()

    def new_ones(self, when):
        """Is it time for something new? It starts together with eight new kids, so its line at the top never hides that they all
        have to go to the middle. But it doesn't wait longer than eight seconds for them."""
        return self.time > when + 8 or self.time > when and self.missing > 5

    def evening(self):
        """The sun goes down, and somebody's brother sits down on the crank, so the floor turns."""
        self.tell("The floor turns now. Watch the kids!")
        self.captain.say("Somebody's brother is riding the crank!", 3)
        self.brother = Actor("boy-black-hoodie", CRANK[0], 193.7, shadow=False)
        self.after(3.2, self.brother.say, "Whee!", 2)   # after the captain, because their words would lie on each other
        self.sound("motor")
        self.turns = 24
        while self.wine.alpha < 1:
            self.wine.alpha = min(1, self.wine.alpha + self.dt / 3)
            self.light(WINE, self.wine.alpha)
            yield

    def night(self):
        """It's dark, and half of the pom-poms are gold. A kid only takes the one it's thinking of."""
        self.turns, self.colors = 0, True
        self.tell("Match the colors! Gold goes to gold")
        waiting = [k for k in self.kids if not k.dancer and k.mood != "leaves"]
        for w in self.eight:                            # there's one who thinks of the right color for everybody
            kid = w.partner or (waiting.pop() if waiting else None)
            if kid:
                kid.wants = w.k % 2
            if w.sign:
                w.sign.picture = "thinks%d" % (w.k % 2)
        self.run(self.gets_off(self.brother))
        self.brother = None
        while self.dark.alpha < 1:
            self.dark.alpha = min(1, self.dark.alpha + self.dt / 3)
            self.light(NIGHT, self.dark.alpha)
            yield
        for n in range(9):
            self.run(self.lantern(n))
            yield 3.4

    def gets_off(self, him):
        """He has gone around for twenty seconds, and now he can't walk straight."""
        him.say("Everything is still turning.", 2.2)
        him.y, him.z = CRANK[1], 0
        for n in range(6):
            yield him.glide(CRANK[0] + (26, 8, 30, 4, -30, -90)[n], CRANK[1] + (8, 14, 22, 30, 36, 40)[n], 0.42)
            him.angle = 9 if n % 2 else -9
        him.remove()

    def lantern(self, n):
        """The parents let paper lanterns fly, on both sides of the mirror."""
        x = (24, 604, 96, 548, 60, 580)[n % 6]
        one = Actor("lantern-orange" if n % 3 else "lantern-teal", x, 3.5, z=3.5 - 150, layer="floor", shadow=False, alpha=0)
        t = 0
        while t < 26:
            t += self.dt
            one.x, one.z = x + 9 * math.sin(t * 0.7 + n), 3.5 - 150 + t * 7
            one.alpha = min(1, t / 2, (26 - t) / 2)
            yield
        one.remove()

    def light(self, hour, k):
        """The color of everything goes over into another hour. The last one is how much of the sun is left on the floor."""
        old = self.hour
        now = [between(a, b, k) for a, b in zip(old, hour)]
        self.wood.tint = self.rim.tint = now[0]
        self.lid.tint, self.map.tint = now[1], now[0]
        for g in self.gold:
            if not g.awake:
                g.tint = now[2]
        for a in self.eight + self.kids + [self.captain, self.bar, self.ball, self.hub]:
            a.tint = now[3]
        self.now = now
        sun = {SUNSET: 1, WINE: 0.55, NIGHT: 0, GALA: 0}
        self.sun.alpha = sun[old] * (1 - k) + sun[hour] * k
        self.bulbs.alpha = 1 - 0.75 * self.sun.alpha
        self.lamps.alpha = 1 - 0.5 * self.sun.alpha
        if k >= 1:
            self.hour = hour

    def wake_up(self):
        """The last part. Everybody has a partner now, and there's a golden dancer for every time the team won state."""
        self.last, self.colors, self.missing = "gold", False, -1
        self.runs, self.spring = False, 1
        left = [w for w in self.eight if not w.partner]
        for k in [k for k in self.kids if k.mood != "has"]:
            if left and k.mood != "leaves":
                k.wants, k.mood, k.dancer = None, "joins", left.pop()
                k.dancer.partner = k
            elif k.mood != "leaves":
                k.mood = "leaves"
        for w in left:                                  # somebody new for whoever has nobody
            k = self.kid(w.u * 1.3, w.v * 1.3)
            k.mood, k.dancer, w.partner = "joins", w, k
        self.asleep = list(self.gold)
        self.on_top()
        yield self.until(lambda: not self.asleep, 10)
        if self.asleep:                                 # whoever is left wakes up by herself
            for g in list(self.asleep):
                self.awake(g)
                yield 0.12
        else:
            self.flowers += 1
            self.score += 1
            self.run(self.opens())
        self.after(1.5, self.captain.say, "One for every time we won state!", 3.4)      # before that somebody dances right behind her
        yield 0.5
        self.missing = 0
        self.on_top()
        yield self.until(lambda: far(self.u, self.v) < TOGETHER, 4)
        yield from self.finale()

    def awake(self, g):
        if g.awake:
            return
        self.asleep.remove(g)
        self.idle = 0
        g.awake, g.tint = True, None
        g.glow = self.flat("eight_glow", g.x, g.y + 8, 26, alpha=0.9)
        if self.last == "middle":
            g.glow.shines = 40
        g.pop(1.2)
        self.sound("golden")
        self.burst("sparks", (g.x, g.y - 50), 6)
        self.on_top()

    def finale(self):
        """The middle of a music box is where the dancer stands. This one is a panther."""
        self.last, self.missing, self.ta_da = "middle", -1, 0
        self.map.alpha, self.paw.alpha, self.bud.alpha = 0.4, 1, 0
        self.has_rings, self.open = 0, 1
        self.stand.alpha = 1
        self.captain.shadow, self.captain.y, self.captain.z = False, 290, 48     # she stands where she stood, but the golden dancers go by behind her
        self.vu = self.vv = 0
        self.jump(46)
        self.turns, self.runs, self.spring, self.lasts = 40, True, 1, 60
        for n, g in enumerate(self.gold):
            g.to = math.radians(160 + n * 360 / 11)
        t = 0
        while t < 0.6:                                  # up on the stand, and everybody else around him
            t += self.dt
            self.high_up = clamp(t / 0.6, 0, 1)
            self.light(GALA, self.high_up)
            self.pool.alpha, self.beam.alpha = self.high_up, 0.8 * self.high_up
            yield
        self.calls = 8
        self.on_top()
        yield self.until(lambda: self.calls <= 0, 8)
        if self.calls <= 0:
            self.flowers += 1
            self.score += 1
        self.calls = 0
        self.call()
        self.has_rings = 3
        self.run(self.opens())
        self.sound("cheer_kids")
        for n in range(4):
            self.burst("confetti", (120 + n * 134, 90), 14)
        yield 1.4
        self.spring, self.lasts = 0.75, 3.6             # the box gets slower and slower
        yield self.until(lambda: self.still > 0)
        self.still = 99
        yield 0.8
        self.thor.shines = 70
        self.sound("lid")
        t = 0
        while t < 1:                                    # the lid comes down
            t += self.dt / 0.9
            self.darkness, self.paw.alpha = 0.94 * min(1, t), max(0, 1 - 2 * t)
            yield
        yield 0.3
        front = [k for k in self.kids if k.dancer and k.y > k.dancer.y + 3 and abs(k.x - MX) > 80]
        kid = max(front or self.kids, key=lambda k: k.y)    # somebody nobody stands in front of
        kid.shines = 26
        kid.say("Again!", 1.6)
        yield 1
        self.finish("Everybody danced!", self.how_often())

    def how_often(self):
        """The line on the last card. The start card asks for ten times, so it says how many times it was."""
        if not self.flowers:
            return "The flower in the mirror didn't open this time."
        return "The flower in the mirror opened %s." % ("once" if self.flowers == 1 else "%d times" % self.flowers)

    def high_v(self):
        """Arms up like a V. That's what they really call it."""
        self.calls -= 1
        self.jump(40)
        n = 8 - self.calls
        self.has_rings = min(3, n // 2)
        self.run(self.opens())
        self.sound("whoosh")
        self.burst("stars", (self.thor.x, self.thor.y - 80), 6)
        self.on_top()

    # ---- the kids ----

    def kid(self, u, v, wants=None, mood="waits", here=False):
        if mood == "shy":
            n = 12
        else:
            if not self.deck:
                self.deck = shuffled(range(12))
            n = self.deck.pop()
            if any(k.n == n for k in self.kids):
                n = next((m for m in range(12) if not any(k.n == m for k in self.kids)), n)
        k = Actor("kid%d-w0" % n, 0, 0)
        k.n, k.wants, k.mood, k.after, k.dancer, k.was = n, wants, "waits" if here else "comes", mood, None, None
        k.tu, k.tv, k.t, k.a, k.fast = u, v, random.uniform(0, 1.6), random.uniform(0, 6.28), 150
        r = 1 if here else 330 / max(1, far(u, v))
        k.u, k.v = u * r, v * r
        k.beats, k.tint, k.near, k.pom = random.uniform(0, 1), self.now[3], 0, None
        self.kids.append(k)
        return k

    def next_kids(self):
        """Eight new ones. stops is at how many places he has to be so that everybody gets one."""
        self.sets += 1
        if self.took and self.took < 5.5:
            self.stops += 1
        elif self.took > 11:
            self.stops -= 1
        self.stops = clamp(self.stops, 2, 5 if self.sets > 3 else 3)
        order = shuffled(range(8))
        if self.colors:                                 # the ones with the same color are next to each other in the list
            order.sort(key=lambda k: k % 2)
        groups = [order[i::self.stops] for i in range(self.stops)]
        spots, u, v = [], self.u, self.v
        for g in groups:
            for _ in range(40):
                r, a = random.uniform(92, 216), random.uniform(0, 6.283)
                su, sv = r * math.cos(a), r * math.sin(a)
                close = min(far(su - turned(u, v, k)[0], sv - turned(u, v, k)[1]) for k in range(8))
                mine = [(turned(su, sv, k), k) for k in g]
                if close > 48 and all(abs(p[0] - q[0][0]) + abs(p[1] - q[0][1]) * 0.6 > 44 for p, _k in mine for q in spots):
                    break
            u, v = su, sv
            spots += mine
        moody = 0
        for (su, sv), k in shuffled(spots):
            su, sv = su + random.uniform(-9, 9), sv + random.uniform(-9, 9)
            moody += 1
            how = "runs" if self.mood == "runs" and moody % 2 else "waits"
            if self.mood == "runs" and not self.sister:
                self.sister, how = True, "shy"
                self.captain.say("That's my sister. She's three, and she runs from everybody.", 4.6)
                self.read = self.time + 3               # that long it takes to read it, so she doesn't say anything else before
            self.kid(su, sv, wants=(k % 2 if self.colors else None), mood=how)
        self.missing, self.took, self.idle = 8, 0, 0

    def move_kids(self, dt):
        slow = 0.45 + 0.55 * self.pace
        self.odd, frame = 1 - self.odd, dt
        for n, k in enumerate(list(self.kids)):
            dt = frame
            if k.mood in ("waits", "runs"):             # whoever only waits moves every second time, nobody can see that
                if n % 2 == self.odd:
                    continue
                dt = 2 * frame
            k.t += dt * slow
            z, name, flip = 0, None, k.flip
            step = int((k.t + k.beats) * 9) % 8
            near = self.friend(k) if self.stands > 0.12 and self.busy > 0 and k.mood in ("waits", "runs") else None
            if near:                                    # when they stand still, a kid close by runs over by itself
                d = max(1, far(near.u - k.u, near.v - k.v))
                du, dv = (near.u - k.u) / d * 120 * dt, (near.v - k.v) / d * 120 * dt
                k.u, k.v, flip, name = k.u + du, k.v + dv, du < 0, "r%d" % step
            elif k.mood == "comes":
                d = far(k.tu - k.u, k.tv - k.v)
                if d < 5:
                    k.mood = k.after
                else:
                    go = min(d, 260 * dt)
                    du, dv = (k.tu - k.u) / d * go, (k.tv - k.v) / d * go
                    k.u, k.v, flip, name = k.u + du, k.v + dv, du < 0, "r%d" % step
            elif k.mood == "joins":
                w = k.dancer
                d = max(1, far(w.u - k.u, w.v - k.v))
                if d < 34:
                    k.mood, k.side = "has", 1 if k.x > w.x else -1
                    k.pop(1.2)
                    self.sound("cloth")
                else:
                    du, dv = (w.u - k.u) / d * 330 * dt, (w.v - k.v) / d * 330 * dt
                    k.u, k.v, flip, name = k.u + du, k.v + dv, du < 0, "r%d" % step
            elif k.mood == "goes":                       # it gets tired of waiting and comes by itself
                who = min((w for w in self.eight if not w.partner and (k.wants is None or k.wants == w.k % 2)), key=lambda w: far(w.u - k.u, w.v - k.v), default=None)
                if who:
                    d = max(1, far(who.u - k.u, who.v - k.v))
                    du, dv = (who.u - k.u) / d * 95 * dt * slow, (who.v - k.v) / d * 95 * dt * slow
                    k.u, k.v, flip, name = k.u + du, k.v + dv, du < 0, "r%d" % step
            elif k.mood == "shy":                        # his little sister is three, and she runs away from everybody
                w = min(self.eight, key=lambda w: far(w.u - k.u, w.v - k.v))
                d = max(1, far(w.u - k.u, w.v - k.v))
                if d < 88:
                    du, dv = (k.u - w.u) / d * 74 * dt * slow, (k.v - w.v) / d * 74 * dt * slow
                    if 66 < far(k.u + du, k.v + dv) < 228:
                        k.u, k.v, flip, name = k.u + du, k.v + dv, du < 0, "r%d" % step
                        if not k.bubble and random.random() < 0.02:
                            k.say("Eee!", 0.8)
            elif k.mood == "runs" and k.t % 1.6 < 0.9:
                du, dv = math.cos(k.a) * 88 * dt * slow, math.sin(k.a) * 88 * dt * slow
                r = far(k.u + du, k.v + dv)
                if 80 < r < 225:
                    k.u, k.v, flip, name = k.u + du, k.v + dv, du < 0, "r%d" % step
                else:
                    k.a = math.atan2(-k.v, -k.u) + random.uniform(-0.9, 0.9) + (3.14 if r < 90 else 0)
            elif k.mood == "runs" and random.random() < 0.1:
                k.a = random.uniform(0, 6.283)
            elif k.mood == "leaves":
                r = max(1, far(k.u, k.v))
                k.u, k.v, name = k.u + k.u / r * 250 * dt, k.v + k.v / r * 250 * dt, "r%d" % step
                flip = k.u < 0
                k.alpha = clamp((345 - r) / 40, 0, 1)
                if k.pom:
                    k.pom.alpha = k.alpha
                if r > 344:
                    k.remove()
                    self.kids.remove(k)
                    continue
            elif k.mood == "has":
                w = k.dancer
                if w.k == 0 and abs(self.vu) > 60:
                    k.side = -1 if self.vu > 0 else 1
                z = 7 * abs(math.sin(math.pi * (self.beat + 0.35))) + max(0, self.z * 0.8 - 4)
                tx, ty = w.x + k.side * 27, w.y + 1
                k.x += (tx - k.x) * min(1, 11 * dt)
                k.y += (ty - k.y) * min(1, 11 * dt)
                k.u, k.v = k.x - MX, (k.y - MY) / FLAT
                name = "%s%d" % ("h" if k.n == 12 else "g" if k.wants else "t", int(self.beat * 2) % 2)
            if k.mood in ("waits", "runs", "shy", "comes") and self.turns and not name:
                a = math.radians(self.turns) * dt * slow
                c, s = math.cos(a), math.sin(a)
                k.u, k.v = k.u * c - k.v * s, k.u * s + k.v * c
            if not name:
                z = 9 * abs(math.sin(math.pi * (self.beat + k.beats)))
                name = "w%d" % (int(self.beat + k.beats) % 2 * 2 + 1)
            if k.mood != "has":
                k.x, k.y = MX + k.u, MY + k.v * FLAT
            k.z, k.flip = z, flip
            if k.mood in ("waits", "runs", "shy", "goes") and self.missing > 0:       # it thinks of a pom-pom
                name = ("y" if k.wants else "x") + (name if name[0] == "r" else "w%d" % (int(self.beat + k.beats) % 2))
            if name != k.was:
                k.was = name
                k.picture = "kid%d-%s" % (k.n, name)

    def friend(self, k):
        """Whoever stands close to a kid and still has the right pom-pom for it."""
        for w in self.eight:
            if not w.partner and (k.wants is None or k.wants == w.k % 2) and abs(w.u - k.u) + abs(w.v - k.v) < 92:
                return w

    def meet(self, dt):
        """Does a kid stand next to somebody who has a pom-pom for it? It needs a moment to grab it, so running past isn't enough."""
        reach = REACH + (8 if self.lands > 0 else 0)
        if self.flowers:                                # the first eight stand just out of reach on purpose
            reach += 2 + 3 * min(2, self.lost_rounds)
        if self.wild > 5:                               # nobody can grab anything from somebody who hits every key at once
            return
        for k in list(self.kids):
            if k.mood in ("waits", "runs", "shy", "goes"):
                for w in self.eight:
                    if not w.partner and (k.wants is None or k.wants == w.k % 2) and far(w.u - k.u, (w.v - k.v) * 0.62) < reach:
                        k.near += dt
                        if k.near > (GRAB if self.flowers else 0):
                            self.give(w, k)
                        break
                else:
                    k.near = 0

    def give(self, w, k):
        w.partner, k.dancer, k.mood = k, w, "has"
        k.side = 1 if k.x > w.x else -1
        self.missing -= 1
        self.idle = 0
        self.at_once = self.at_once + 1 if self.time - self.when < 0.3 else 1
        self.when = self.time
        if self.at_once == 3:
            self.after(0.32, self.many)
        if k.n == 12:
            self.after(max(0, self.read - self.time), self.captain.say, "You caught my sister! She thinks it's a wig.", 4)
        if self.at_once == 1:
            self.sound("pom")
        k.pop(1.25)
        self.burst("stars", (k.x, k.y - 40), 4)
        self.on_top()

    def many(self):
        if self.at_once < 8 and self.missing >= 0:
            self.bonus = self.time + 1.6
            self.on_top()
            self.after(1.65, self.on_top)

    # ---- all eight together ----

    def bloom(self):
        """Everybody meets in the middle, and from high up it's a flower."""
        self.flowers += 1
        self.score += 1
        self.missing, self.ta_da, self.runs, self.apart = -1, 0.85, True, False
        self.idle = 0
        self.spring, self.lasts = 1, 15 if self.flowers < 3 else 13
        self.freeze(0.06)
        self.jump(46)
        self.has_rings = min(5, 1 + (self.flowers + 1) // 2)
        self.run(self.opens())
        self.sound("whoosh")
        self.burst("confetti", (MX, MY - 60), 16)
        self.on_top()
        self.wound = True
        self.after(0.75, self.leave)

    def opens(self):
        """The flower opens all the way to the edge of the mirror, and then it does what he does again."""
        for wanted, seconds in ((1.12, 0.28), (0.97, 0.14), (1, 0.1), (1, 0.8), (0, 0.5)):
            if not wanted and self.last == "middle":        # in the end it stays open
                return
            was, t = self.open, 0
            while t < seconds:
                t += self.dt
                self.open = was + (wanted - was) * min(1, t / seconds)
                yield

    def leave(self):
        """The kids run to their parents with their pom-poms, and the next ones come."""
        for w in self.eight:
            w.partner = None
        go = [k for k in self.kids if k.mood == "has"]
        for k in go:
            k.mood = "leaves"
            k.pom = Actor("petal1" if k.wants else "petal0", shadow=False, tint=self.now[3])
            k.attach(k.pom, 0 if k.n == 12 else 4, -21 if k.n == 12 else -6)
        if go:
            self.after(0.4, self.shows, max(go, key=lambda k: k.u))      # on the right, because the captain stands on the left
        if not self.last:
            self.next_kids()
        self.on_top()

    def shows(self, kid):
        if not kid.gone and not self.captain.bubble:    # one after the other
            kid.say(random.choice(("Mom, look!", "It's so fluffy!", "I got one!", "Look what I have!")), 0.9)

    def jump(self, high):
        self.leaps, self.high, self.hopped = 0.001, high, 0.46

    def bonk(self):
        """Eight heads and one middle."""
        self.stuck = 0.7
        self.shake(3, 0.2)
        self.sound("knock")
        self.burst("stars", (MX, MY - 50), 8)
        got = [w for w in self.eight if w.partner and w.partner.mood == "has"]
        for w in shuffled(got)[:2]:                     # two of the kids let go and sit down again
            k = w.partner
            w.partner, k.dancer = None, None
            k.tu, k.tv = turned(random.uniform(120, 200), 0, random.randint(0, 7))
            k.mood, k.after = "comes", "waits"
            self.missing += 1
        if got:
            self.float("Ow!", (MX, MY - 80), "bad")
        self.tell("Not the middle yet! Find the kids first")

    # ---- sixty times a second ----

    def press(self, key):
        self.wild += 0.5
        if key == "space" and self.last == "middle":
            if self.calls > 0 and not self.leaps:
                self.high_v()
            elif self.still <= 0 and not self.leaps:
                self.jump(34)
        elif key == "space" and not self.leaps and self.stuck <= 0 and self.still <= 0:
            self.jump(34)
            self.sound("whoosh")

    def click(self, x, y, thing):
        self.follows = True
        self.wild += 0.5
        if self.last == "middle":
            self.press("space")

    def update(self, dt):
        self.wind(dt)
        if self.quiet and self.time >= self.quiet:
            self.on_top()
        if self.still <= 0:
            self.steer(dt)
            self.move_kids(dt)
            if self.missing > 0:
                self.took += dt
                self.meet(dt)
                if self.took > 8 - 2 * min(2, self.lost_rounds) and self.missing <= 3 and self.busy > 0 and self.wild < 1.5 and self.time - self.looked < 5:
                    for k in self.kids:
                        if k.mood in ("waits", "runs", "shy"):
                            k.mood = "goes"
            r = far(self.u, self.v)
            if self.missing == 0 and r < TOGETHER + (0 if self.flowers else 24) and not self.last:
                self.bloom()
            self.show(dt)
        self.hint(dt)
        if self.thor.sign:                              # the key hangs where his bubble is
            self.thor.sign.alpha = 0 if self.tip.text and self.tip.who else 1
        self.machine(dt)

    # ---- the key over his head ----

    idle, goal, key, bonus = 0, None, None, 0

    def hint(self, dt):
        """The key that gets him there. It hangs over his head all the time at first, and later only when nothing has happened for a while."""
        self.idle += dt
        if self.goal and self.goal[1].lit and (self.goal[1].mood == "has" or self.missing < 1):
            self.goal[1].lit = False
        if self.still > 0 or self.stuck > 0 or self.ta_da or self.over:
            return self.tip.show()
        if self.last == "middle":
            self.tip.who = self.thor
            return self.tip.show("space", "High V", now=not self.leaps) if self.calls > 0 else self.tip.show()
        wait = 0 if not self.flowers else max(1, (1.2 if self.flowers < 3 else 3) - self.lost_rounds)
        to = self.next_spot() if self.idle >= wait else None
        if not to:
            self.key = None
            return self.tip.show()
        word = "Middle" if self.missing == 0 else "Run"
        if self.follows:                                # the mouse goes there, so the sign hangs there
            at = (self.mouse[0] - MX, (self.mouse[1] - MY) / FLAT) if self.mouse else (999, 999)
            if far(at[0] - to[0], at[1] - to[1]) < 70 and far(self.u - at[0], self.v - at[1]) > 14:
                return self.tip.show()                  # he's on his way there, and the sign would hang on his face
            self.tip.who = None
            self.tip.x, self.tip.y = clamp(MX + to[0], 60, 580), min(340, MY + to[1] * FLAT + 13)
            return self.tip.show("Mouse", "Middle" if self.missing == 0 else "Here")
        self.tip.who = self.thor
        self.tip.show(self.arrow(to[0] - self.u, to[1] - self.v), word)

    def next_spot(self):
        """Where Thor has to be, so that everybody is in the middle, or the closest free one of them is at a kid or at a golden dancer."""
        if self.missing == 0:
            return 0, 0
        if self.asleep:
            return min((turned(g.u, g.v, -k) for g in self.asleep for k in range(8)), key=self.way_to)
        if self.missing < 0:
            return None
        w, k = self.goal or (None, None)
        if not k or w.partner or k.gone or k.mood not in ("waits", "runs", "shy", "goes") or (k.wants is not None and k.wants != w.k % 2):
            if k:
                k.lit = False
            pairs = [(w, k) for k in self.kids if k.mood in ("waits", "runs", "shy", "goes") for w in self.eight
                     if not w.partner and (k.wants is None or k.wants == w.k % 2)]
            self.goal = min(pairs, key=lambda p: self.way_to(turned(p[1].u, p[1].v, -p[0].k))) if pairs else None
            if not self.goal:
                return None
            w, k = self.goal
        k.lit = self.flowers > 0
        return turned(k.u, k.v, -w.k)

    def way_to(self, to):
        """How far it is, and right through the middle is a lot further, because eight heads would meet there."""
        du, dv = to[0] - self.u, to[1] - self.v
        t = clamp(-(self.u * du + self.v * dv) / max(1, du * du + dv * dv), 0, 1)
        return far(du, dv) + (200 if far(self.u + t * du, self.v + t * dv) < NEAR + 12 else 0)

    def arrow(self, du, dv):
        """One key at a time: it stays the same until he's far enough that way."""
        left = {"left": -du, "right": du, "up": -dv, "down": dv}
        r = max(1, far(self.u, self.v))
        if self.missing > 0 and r < NEAR + 24:          # next to the middle never straight at it
            for name, inward in (("left", self.u), ("right", -self.u), ("up", self.v), ("down", -self.v)):
                if inward > 0.75 * r:
                    left[name] = -999
        if left.get(self.key, 0) < 12:
            self.key = max(("left", "right", "up", "down"), key=lambda name: left[name])
        return self.key

    def wind(self, dt):
        """The box runs down, and it ticks slower and slower. When it stops, everybody stands still until she has wound it up again."""
        self.pace = 0.35 + 0.65 * self.spring ** 0.6
        if self.still > 0:
            self.still -= dt
            self.crank -= 700 * dt
            if self.still <= 0:
                self.spring, self.darkness = 1, 0
        elif self.runs and not self.ta_da:
            self.spring = max(0, self.spring - dt / self.lasts)
            if self.spring == 0:
                self.still = 1.5
                if not self.last:
                    self.darkness = 0.3
                    self.captain.say("I'll wind it up again!", 1.6)
                    self.sound("motor")
        if self.wound:
            self.tempo = 0.01 if self.still > 0 else 44 + 92 * self.spring ** 0.6
        self.beat += dt * self.tempo / 60
        if self.ticked != int(self.beat):
            self.ticked = int(self.beat)
            if self.wound and self.runs:
                self.sound("ticks")

    busy, stands, looked, asleep, calls, wild, odd = 0, 0, 0, (), 0, 0, 0

    def steer(self, dt):
        """Where he runs, on the flat floor. All the others only look at him."""
        for name in ("stuck", "ta_da", "lands", "busy"):
            setattr(self, name, max(0, getattr(self, name) - dt))
        self.wild -= self.wild * dt / 2                 # about how many keys he hits in a second
        across, down = self.arrows
        if across or down:
            self.follows, self.busy = False, 3
        elif self.mouse_moved:
            self.follows = True
        wu = wv = 0
        if across or down:
            n = 1 / far(across, down)
            wu, wv = across * n, down * n
        elif self.follows and self.mouse:
            u, v = self.mouse[0] - MX, (self.mouse[1] - MY) / FLAT
            if self.missing > 0 and far(u, v) < NEAR + 16:      # the mouse still lies in the middle after a flower, so he waits right next to it
                r = max(1, far(self.u, self.v))
                u, v = self.u / r * (NEAR + 16), self.v / r * (NEAR + 16)
            elif self.missing == 0 and far(u, v) < 100:         # and a bit beside it still means the middle
                u = v = 0
            most = max(1, far(u, v) / self.farthest)
            du, dv = u / most - self.u, v / most - self.v
            d = far(du, dv)
            if d > 7:
                self.busy = 3
                wu, wv = du / d * min(1, d / 26), dv / d * min(1, d / 26)
                r = far(self.u, self.v)                 # he runs around the middle and not through it
                inward = -(wu * self.u + wv * self.v) / max(1, r)
                if self.missing and r < NEAR + 45 and inward > 0.3 and d > r:
                    side = 1 if self.u * dv - self.v * du > 0 else -1
                    wu, wv = -self.v / r * side, self.u / r * side
        if self.stuck > 0:
            r = max(1, far(self.u, self.v))
            wu, wv = self.u / r * 0.5, self.v / r * 0.5
            if self.stuck < 0.45:
                wu = wv = 0
        fast = FAST * (0.8 + 0.2 * self.pace)
        if self.leaps:
            fast *= 1.6
        if self.ta_da:
            fast = 0
        k = min(1, dt * 16)
        self.vu += (wu * fast - self.vu) * k
        self.vv += (wv * fast - self.vv) * k
        self.u += self.vu * dt
        self.v += self.vv * dt
        if self.missing == 0 and wu * self.u + wv * self.v < -0.4 * far(self.u, self.v):      # nearly there is good enough
            pull = max(0, 1 - 125 * dt / max(1, far(self.u, self.v)))
            self.u, self.v = self.u * pull, self.v * pull
        self.stands = self.stands + dt if far(self.vu, self.vv) < 50 else 0
        if self.stands > 0.25:                          # he looks around. whoever only runs back and forth never does
            self.looked = self.time
        r = far(self.u, self.v)
        most = self.farthest
        if r > most:
            self.u, self.v = self.u * most / r, self.v * most / r
        elif r < NEAR and self.missing:
            inward = -(self.vu * self.u + self.vv * self.v) / max(1, r)
            self.u, self.v = self.u * NEAR / max(1, r), self.v * NEAR / max(1, r)
            if self.missing > 0 and inward > 0.92 * fast and self.stuck <= 0 and not self.ta_da:    # not straight at it is around it
                self.bonk()
        if far(self.vu, self.vv) > 40 and self.stuck <= 0:
            a = math.degrees(math.atan2(self.vv, self.vu))
            self.way = int(round((90 - a) / 45)) % 8
        if self.leaps:
            self.leaps += dt / self.hopped
            if self.leaps >= 1:
                self.leaps, self.lands = 0, 0.15
                for w in self.eight:
                    self.burst("dust", (w.x, w.y), 2)

    @property
    def farthest(self):
        return EDGE if self.last else FAR

    def show(self, dt):
        """Puts all eight where they are."""
        going = far(self.vu, self.vv) > 60
        hop = abs(math.sin(math.pi * self.beat))
        self.z = 4 * self.leaps * (1 - self.leaps) * self.high if self.leaps else hop * (6 if going else 3)
        up = int(self.beat * (2 if going else 1)) % 2
        cheer = self.ta_da > 0 or (self.leaps and not going) or (self.last == "middle" and self.leaps)
        self.circle += dt * math.radians(self.turns) * self.pace if self.last == "middle" else 0
        figure = self.last == "middle" and self.lasts < 9 and self.spring < 0.25
        for w in self.eight:
            k = w.k
            w.u, w.v = turned(self.u, self.v, k)
            if self.last == "middle":                   # he's up on the stand, and the others dance around him
                h = self.high_up
                if k == 0:
                    w.u, w.v = self.u * (1 - h), self.v * (1 - h)
                else:
                    a = self.circle + (k - 1) * 6.283 / 7
                    w.u, w.v = w.u * (1 - h) + 168 * math.cos(a) * h, w.v * (1 - h) + 168 * math.sin(a) * h
            w.x, w.y, w.z = MX + w.u, MY + w.v * FLAT, self.z + (21 * self.high_up if k == 0 and self.last == "middle" else 0)
            has = 1 if w.partner else 2
            n = 8 + k // 2 if self.colors and k % 2 else k
            name = "v%d-%d" % (has, n) if cheer or (figure and k == 0) else "%s%d-%d" % ("up" if up or self.leaps else "low", has, n)
            if name != w.was:
                w.picture = w.was = name
            w.face = None if cheer or (figure and k == 0) else SIDES[(self.way - k) % 8]
            if self.last == "middle" and w.face:
                w.face = SIDES[int(self.beat * 4) % 8 if k == 0 else int(round((90 - math.degrees(self.circle + (k - 1) * 0.8976 + 1.57)) / 45)) % 8]
            w.angle = (12 if k % 2 else -12) * min(1, self.stuck * 3) if self.stuck > 0 else 0
        if far(self.u, self.v) > 95 or 0 < self.missing < 8 or self.took > 0.8:
            self.apart = True
        for w in self.eight:                                # whoever still needs a partner thinks of a little kid
            if self.apart and 0 < self.missing < 5 and not w.partner:     # more than four of them only cover each other and the kids
                if not w.sign:
                    w.sign = Actor("thinks%d" % (self.colors and w.k % 2), shadow=False)
                    w.attach(w.sign, 0, -HEADS[w.k])
                    w.sign.scale = 0.2
                    w.sign.grow(1, 0.2)
            elif w.sign:
                w.sign.remove()
                w.sign = None
        for n, spot in enumerate(self.spots):               # and she stands in a light, and later whoever is asleep
            if n < len(self.asleep):
                g = self.asleep[n]
                spot.x, spot.z, spot.alpha = g.x, 24 - g.y, 0.7 + 0.3 * math.sin(self.time * 6 + n)
            elif n > 7 or self.missing <= 0 or self.eight[n].partner:
                spot.alpha = 0
            else:
                w = self.eight[n]
                gold = self.colors and w.k % 2
                spot.picture = "eight_gilt" if gold else "eight_under"
                spot.x, spot.z, spot.alpha = w.x, 24 - w.y, 1

    def glass(self):
        """The mirror shows the floor from above, and from up there the eight of them are a flower. It opens when they run out and closes
        when they come together. Every ring further in is a little late, so it twists when he runs around."""
        self.path.append((far(self.u, self.v), math.atan2(self.v, self.u)))
        if len(self.path) > 12:
            self.path.pop(0)
        o, around = self.open, self.last == "middle"
        for w, petal in zip(self.eight, self.petals):
            u, v = w.u * GW, w.v * GH
            if o and not (around and w.k == 0):
                r = max(1, far(u, v / 0.44))
                u, v = u + (112 * u / r - u) * o, v + (112 * v / r - v) * o
            petal.x, petal.z = int(GX + u), 7 - int(GY + v) - 11
            petal.picture = "petal1" if self.colors and w.k % 2 else "petal0"
        for n, ring in enumerate(self.rings):
            if n >= self.has_rings:
                ring.alpha = 0
                continue
            r, a = self.path[max(0, len(self.path) - 2 - 2 * n)]
            if around:
                a = self.circle * (1 if n % 2 else -1)
            _, live, full = RINGS[n]
            out = r * GW * live
            out += (full - out) * o
            step = clamp(int((out - 4) / 6 + 0.5), 0, 19)
            t = (int(math.degrees(a) / 5.625 + 0.5) + 4 * (n % 2 == 0)) % 8       # an eighth of the way around has eight steps,
            ring.flip = t > 4                               # and the last ones are the first ones turned over
            ring.picture = "ring%d-%d" % (step, 8 - t if t > 4 else t)
            ring.z = ring.y - GY - (34 if step < 10 else 62)
            ring.alpha = 1
        n = 0
        for k in self.kids:                                 # and a tiny pom-pom for every kid who's still waiting
            if n < 8 and k.mood in ("waits", "runs", "shy", "goes"):
                tiny = self.tiny[n]
                tiny.x, tiny.z = int(GX + k.u * GW), 8 - int(GY + k.v * GH) - 11
                tiny.picture = "tiny1" if k.wants else "tiny0"
                tiny.alpha = 1
                n += 1
        for tiny in self.tiny[n:]:
            tiny.alpha = 0

    def machine(self, dt):
        """What runs by itself in the box: the crank, the floor and the golden dancers. Fifteen times a second is enough for that."""
        self.late += dt
        if self.late < 0.06:
            return
        dt, self.late = self.late, 0
        run = self.pace if self.runs and self.still <= 0 else 0.25 if self.still <= 0 else 0
        self.crank += 70 * run * dt
        a = math.radians(self.crank)
        self.bar.angle = self.crank % 360
        x, y = CRANK
        self.ball.x, self.ball.z = x + 34 * math.sin(a), 194 - y + 2 + 34 * math.cos(a)
        if self.brother:                                    # he sits in the middle of it, and it shakes him like a rodeo
            him = self.brother
            him.x, him.z, him.angle = x + 5 * math.sin(a), 194 - y + 13 + 6 * abs(math.cos(a)), 13 * math.sin(a)
            him.face = ("south", "south-east", "south", "south-west")[int(self.crank / 90) % 4]
        self.captain.picture = "captain%d" % ([1, 2][int(self.beat) % 2] if self.still <= 0 else 1 + int(self.time * 8) % 2)
        if self.turns:
            self.angle += self.turns * run * dt
            n = int(self.angle / 5.625) % 8
            if self.wood.picture != "floor%d" % n:
                self.wood.picture, self.map.picture = "floor%d" % n, "small%d" % n
        if self.asleep:
            for w in self.eight:
                for g in list(self.asleep):
                    if far(w.u - g.u, w.v - g.v) < 54:
                        self.awake(g)
        around = self.last == "middle"
        for n, g in enumerate(self.gold):
            if around and self.still <= 0:              # they come down and go around everybody, eleven of them
                g.to += math.radians(self.turns) * run * dt
                a, h = g.to, min(1, 3 * dt)
                g.u, g.v = g.u + (306 * math.cos(a) - g.u) * h, g.v + (306 * math.sin(a) - g.v) * h
                g.x, g.y = MX + g.u, MY + g.v * (FLAT if g.v > 0 else 0.2)       # in the back they stay under the paw in the mirror
                g.z = 6 * abs(math.sin(math.pi * (self.beat + n * 0.5)))
                g.glow.x, g.glow.z = g.x, 26 - g.y - 8 + g.z
            elif g.awake:
                g.z = 6 * abs(math.sin(math.pi * (self.beat + n * 0.5)))
            g.phase += dt * (2.6 if g.awake else 1.3) * run
            f = int(g.phase * 4) % 8
            if f != g.shown:
                g.shown = f
                g.picture = GOLDS[f]
        self.glass()
        self.bulbs.picture = "bulbs%d" % (int(self.time * (3 + 5 * run)) % 3)
        self.lamps.picture = "lamps%d" % (int(self.beat) % 2)
        light = "red" if self.wine.alpha < 0.5 else "wine" if self.dark.alpha < 0.5 else "night"
        self.water.picture = "eight_shine_%s%d" % (light, int(self.time * 4) % 4)
        self.parents.z = 2 * (int(self.beat) % 2)
        self.heart.alpha += ((0.75 + 0.2 * math.sin(self.time * 9) if self.missing == 0 else 0) - self.heart.alpha) * min(1, 8 * dt)

    # ---- the line at the top ----

    def tell(self, text):
        """Something new. It stays at the top until everybody has read it, and then it says what to do again."""
        self.call(text)
        self.quiet = self.time + 1 + len(text.split()) / 3

    def on_top(self):
        if self.time < self.quiet:
            return
        self.quiet = 0
        bonus = "%d at once!" % self.at_once if self.time < self.bonus else None
        if self.asleep:
            self.call("Run past gold dancers to wake them", "%d of 11 awake" % (11 - len(self.asleep)))
        elif self.last == "middle":
            if self.calls:
                self.call("High V! Press Space 8 times", "%d of 8 jumps" % (8 - self.calls))
        elif self.missing == 0:
            self.call("Now run to the middle together!", bonus)
        elif self.missing == 8 and not self.flowers:
            self.call("Run! The whole team runs with you")
        elif self.missing > 0:
            count = "%d of 8 done" % (8 - self.missing)
            self.call("Teal to teal, and gold to gold" if self.colors else "Get everybody next to a little kid", count + ", " + bonus if bonus else count)

    # ---- it plays by itself behind the start sign ----

    def demo(self):
        yield 0.8
        yield self.hold("left", 0.3)
        yield 0.8
        yield self.hold("up", 0.8)
        yield 2.6
