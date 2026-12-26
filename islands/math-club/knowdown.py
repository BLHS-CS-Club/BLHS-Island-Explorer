"""Year 4. The Knowdown: things fly over the stage of an old theater, and Thor cuts them exactly in half with a golden string."""
import math
import random

from areas import AREAS
from job import Job
from minigame import Actor, Box, Game, Key, Line, Words, clamp, crowd, people, pictures, shuffled

FLOOR, BACK = 246, 232                                 # where he runs, and where the scale stands
WALK = 34, FLOOR, 606, FLOOR
PIVOT, REACH, STAGE = 74, 114, 212                     # the middle of the beam, how long its arms are, where the floor begins
STRIP, TALL = {"rainier": 16}, {"rainier": 140}        # how wide a strip is and how tall the thing. Everything else is 8 and 120
for name, row in AREAS.items():
    pictures(name + "_cut.png", STRIP.get(name, 8), TALL.get(name, 120), [name + str(n) for n in range(len(row))], whole=True)
    pictures(name + "_whole.png", STRIP.get(name, 8) * len(row), TALL.get(name, 120), [name + "_whole"], whole=True)
RIVALS = people("girl-goggles boy-teal-shirt girl-curls boy-red-hair")
SPOTS = 588, 52, 118, 522                              # where their columns are
EASY = "flex_chair", "the_shoe", "school_bus", "painted_rock", "washington", "black_stairs"
MORE = "teapot", "sneaker", "hat", "duck", "robot", "mitten"
PARTS = {25: "a quarter", 33.33: "a third", 66.67: "two thirds", 75: "three quarters"}
PLACE = "1st", "2nd", "3rd", "4th", "5th"


def puts(thing, x, y, row, angle=0):
    """row says who is in front of it, like y does for everybody else."""
    thing.x, thing.y, thing.z, thing.angle = x, row, row - y, angle


class Thing:
    """Something that can be cut anywhere. In the air it's one picture, and only the cut turns it into strips."""

    def __init__(self, name, x, y, want=50):
        self.name, self.row, self.all, self.want = name, AREAS[name], sum(AREAS[name]), want
        self.strip, self.tall = STRIP.get(name, 8), TALL.get(name, 120)
        self.wide = self.strip * len(self.row)
        self.look = Actor(name + "_whole" if name in AREAS else name, 0, 0, joint="bottom", shadow=False)
        self.extra, self.vx, self.gone, self.slow = [], 0, False, 0
        self.goes(x, y)

    def goes(self, x, y):
        self.x, self.y = x, y
        puts(self.look, x, y, 244)

    def on_paper(self):
        """Graph paper, so he can count the squares. It's one line that never lifts the chalk for long."""
        points, half = [], self.wide / 2
        for n in range(self.wide // 16 + 1):
            points += [(n * 16 - half, 0), (n * 16 - half, -self.tall), None]
        for n in range(self.tall // 16 + 1):
            points += [(-half, -n * 16), (half, -n * 16), None]
        self.extra.append(Line(points, "#cfe6ff", 1, layer=None, alpha=0.5))

    def share(self, x):
        """How many percent of it are left of x."""
        at = clamp((x - self.x + self.wide / 2) / self.strip, 0, len(self.row))
        n = int(at)
        return 100 * (sum(self.row[:n]) + (self.row[n] * (at - n) if n < len(self.row) else 0)) / self.all

    def under(self, x):
        return abs(x - self.x) < self.wide / 2 + 6

    def halves(self, x):
        """Two pieces out of its strips."""
        at = int(clamp((x - self.x + self.wide / 2) / self.strip + 0.5, 0, len(self.row)))
        pieces = [Half(self, side, strips) for side, strips in ((-1, range(at)), (1, range(at, len(self.row))))]
        self.remove()
        return pieces

    def remove(self):
        self.gone = True
        for part in [self.look] + self.extra:
            part.remove()


class Half:
    def __init__(self, thing, side, strips):
        self.side = side
        self.middle = (strips.start + strips.stop) / 2 * thing.strip - thing.wide / 2
        self.x, self.y, self.angle = thing.x + self.middle, thing.y, 0
        self.vx, self.vy, self.turns = thing.vx * 0.3 + side * 70, -120, side * 60
        self.look = Box(self.x, self.y, 1, 1, "#d6a43c", layer=None, shadow=False)
        self.parts = [Actor(thing.name + str(n), 0, 0, shadow=False) for n in strips]
        for n, part in zip(strips, self.parts):
            self.look.attach(part, (n + 0.5) * thing.strip - thing.wide / 2 - self.middle, 0)
        self.on_pan = False
        # the mountain is wider than the scale, so its halves lie farther out and he sees where he cut
        self.out = side * 26 if thing.wide > 300 else 0
        self.shows()

    def shows(self):
        puts(self.look, self.x, self.y, 245, self.angle)

    def falls(self, dt):
        self.vy += 900 * dt
        self.x, self.y, self.angle = self.x + self.vx * dt, self.y + self.vy * dt, self.angle + self.turns * dt
        self.shows()

    def remove(self):
        self.look.remove()


class Scale:
    """The golden scale. The beam swings and both pans always hang straight."""

    def __init__(self):
        self.post = Actor("y4_post", 320, BACK, shadow=False, joint="bottom")
        self.dial = Actor("y4_dial", 320, 0, joint="bottom", shadow=False)
        self.beam = Actor("y4_beam", 320, 0, joint=(122, 13), shadow=False)
        self.pans = {side: Actor("y4_pan", 0, 0, joint="top", shadow=False) for side in (-1, 1)}
        self.lean = self.turns = self.wants = 0
        self.dark = None
        self.shade("#4a5478")
        self.step(0)

    def shade(self, color):
        if color != self.dark:
            self.dark = color
            for part in [self.post, self.beam, self.dial] + list(self.pans.values()):
                part.tint = color

    def step(self, dt):
        self.turns += (24 * (self.wants - self.lean) - 1.7 * self.turns) * dt
        self.lean += self.turns * dt
        c, s = math.cos(math.radians(self.lean)), math.sin(math.radians(self.lean))
        puts(self.dial, 320, PIVOT + 10, 236)
        puts(self.beam, 320, PIVOT, 238, self.lean)
        self.at = {side: (320 + side * REACH * c - 20 * s, PIVOT + side * REACH * s + 20 * c - 4) for side in self.pans}
        for side, pan in self.pans.items():
            puts(pan, self.at[side][0], self.at[side][1], 239)


class Knowdown(Job, Game):
    title = "The Knowdown"
    how = "Run under something and pluck the string to cut it. The closest one wins, whoever's off the most sits down."
    controls = [("left", "run"), ("right", "run"), ("space", "pluck the string"), ("mouse", "run and pluck, works too")]
    scene = "y4_theater"
    windows = ((0, 0, 170, STAGE + 6), (470, 0, 170, STAGE + 6))
    goals = ("Stay in for one round", "Stay in for two rounds", "Win the Knowdown")
    sounds_like = "hall"
    school = "The state math contest ends with a Knowdown. First you only have your head, then paper, then a calculator."

    def start(self):
        self.scale = Scale()
        self.thor = Actor("thor", 220, FLOOR)
        self.string = Line([(0, 0), (0, 1)], "#ffe9a0", 2, layer="front")
        self.string_x, self.shakes, self.ready = 220, 0, 0
        self.bowls = [Actor("y4_bowl", x, 292, shadow=False, layer="front") for x in (26, 614)]
        self.fires = [Actor("y4_flame", x, 0, joint="bottom", shadow=False, shines=130, layer="front") for x in (23, 611)]
        for fire in self.fires:
            puts(fire, fire.x, 234, 293)
        self.burns, self.flare = 1, 0
        self.fans = crowd("hall", colors="panthers", y=420)
        self.things, self.pieces = [], []
        self.shown = Words("", 320, 162, 2, "#ffe9a8", plate=True, alpha=0)
        self.reads = Words("", 320, 100, 2, "#ffe9a8", plate=True, alpha=0)
        self.rivals = []
        for name, x in zip(RIVALS, SPOTS):
            who = Actor(name, x, 0, layer="behind", shadow=False, face="south", off=0, high=70)
            who.column = Actor("y4_column", x, 0, layer="behind", shadow=False, tint=None if x < 320 else "#a9c4ec")
            self.rivals.append(who)
        self.off, self.cuts, self.all_offs = 0, 0, []  # how far off he was, since the last time somebody sat down
        self.calculator, self.last, self.rounds = False, None, 0
        self.key = None
        self.hooked, self.push, self.by_mouse = None, 0, False
        self.task = "Run under the middle of the paw"
        self.settle(0)

    # ---- every step

    def update(self, dt):
        self.job(self.task, self.place())
        self.runs(dt)
        self.settle(dt)

    def runs(self, dt):
        """He runs, until the string gets caught in something. Then that pulls him along, and the arrows move him under it bit by bit."""
        him, across = self.thor, self.arrows[0]
        if across:
            self.by_mouse = False
        elif self.mouse_moved:
            self.by_mouse = True
        if self.hooked and (self.hooked.gone or not self.hooked.under(him.x)):
            self.hooked = None
        if not self.hooked and not self.ready:
            self.hooked = next((t for t in self.things if t.under(him.x)), None)
            if self.hooked:
                self.sound("tap")
                self.burst("dust", him, 4)
        if not self.hooked:
            self.push = 0
            him.steer(300, WALK)
            return
        # a short press is a tiny step
        self.push = min(1, self.push + 2 * dt) if across else 0
        him.x += (self.hooked.vx + across * (24 + 170 * self.push)) * dt
        if self.by_mouse and self.mouse:
            him.toward(self.mouse[0], FLOOR, 700 * dt)
        # as long as the string is caught he can't fall out of the thing
        edge = self.hooked.wide / 2 - 3
        him.x = clamp(clamp(him.x, self.hooked.x - edge, self.hooked.x + edge), WALK[0], WALK[2])

    def settle(self, dt):
        self.scale.step(dt)
        self.ready = max(0, self.ready - dt)
        # the string goes from the sky to his paw, and it swings after he plucked it
        x, self.shakes = self.thor.x, max(0, self.shakes - dt)
        self.string_x = x
        much = 9 * self.shakes * math.sin(self.time * 95)
        self.string.points = [(x + much * math.sin(math.pi * n / 8), -10 + n * (FLOOR - 40) / 8) for n in range(9)] if self.shakes else [(x, -10), (x, FLOOR - 50)]
        if self.key:
            self.key.x, self.key.y = x + 40, FLOOR - 20
            if self.last:
                self.key.remove()
                self.key = None
        for thing in self.things:
            for part in thing.extra:
                part.x, part.y = thing.x, thing.y
        for half in self.pieces:
            if half.on_pan:
                at = self.scale.at[half.side]
                half.x, half.y, half.angle = at[0] + half.out, at[1] + PAN, 0
                half.shows()
        for who in self.rivals:
            wants = 130 - 78 * clamp(who.off / max(1, self.cuts) / 11, 0, 1) if who.high >= 0 else -90
            now = getattr(who, "now", 70)
            who.now = now + clamp(wants - now, -70 * dt, 70 * dt)
            who.column.y = STAGE - who.now + 250
            if not who._trip:
                who.y = STAGE - who.now + 5
        self.flare = max(0, self.flare - dt)
        for n, fire in enumerate(self.fires):
            fire.scale = max(0.01, self.burns * (1 + 0.06 * math.sin(self.time * 11 + n * 2) + 0.7 * self.flare))
            fire.shines = max(1, int(130 * self.burns * (1 + self.flare * 0.6)))
        if self.calculator:
            here = [self.hooked] if self.hooked in self.things else [t for t in self.things if t.under(x)]
            self.reads.alpha = 1 if here else 0
            if here:
                self.reads.text = "%d%%" % here[0].share(x)
                self.reads.x, self.reads.y = x, here[0].y + 26

    def place(self):
        """Where he is right now, by how far off everybody was."""
        if not self.cuts:
            return None
        better = len([who for who in self.rivals if who.off < self.off])
        return "%s of %d" % (PLACE[better], len(self.rivals) + 1)

    def got(self):
        """How many stars he has."""
        return len(self._done)

    # ---- his hands

    def press(self, key):
        if key == "space":
            self.plucks()

    def click(self, x, y, thing):
        self.plucks()

    def plucks(self):
        if self.ready or self.over:
            return
        self.ready, self.shakes = 0.4, 0.5
        self.sound("tap")
        self.burst("sparks", (self.string_x, 150), 4)
        for thing in [self.hooked] if self.hooked in self.things else list(self.things):
            if thing.under(self.string_x):
                self.cut(thing, self.string_x)

    def cut(self, thing, x):
        """When it flies past him, the screen and his key are a little late, so it counts where it was when he saw it."""
        if self.hooked is not thing:
            x += thing.vx * 0.06
        share = thing.share(x)
        off = abs(share - thing.want)
        self.things.remove(thing)
        self.pieces += thing.halves(x)
        self.freeze(0.06)
        self.shake(3, 0.15)
        self.burst("sparks", (x, thing.y - 60), 14)
        self.last = share, off
        self.all_offs.append(off)
        if self.calculator:
            self.scores(off, 3, 12)
            self.float("%d percent off" % round(off) if off >= 1 else "Exactly!", (x, thing.y - 70), "good" if off < 5 else "bad")
            for half in self.pieces:
                self.run(self.drops(half))
            self.pieces = []

    # ---- one thing after the other

    def flies(self, thing, seconds, side):
        """It flies over the stage, high in the middle and low at both ends. When the string holds it, it gets slower."""
        t = 0
        while t < 1 and not thing.gone:
            wants = side * 830 / seconds * (0.32 if self.hooked is thing else 1)
            thing.vx = thing.vx + clamp(wants - thing.vx, -900 * self.dt, 900 * self.dt) if thing.vx else wants
            t += abs(thing.vx) * self.dt / 830
            u = 2 * t - 1
            thing.goes(320 - side * 415 + side * 830 * t, 172 + 60 * u * u * u * u)
            yield
        if not thing.gone:
            thing.remove()
            self.things.remove(thing)
            self.last = (0 if side > 0 else 100), 30
            self.all_offs.append(30)
            self.float("Missed it", (clamp(self.thor.x, 60, 580), 130), "bad")
            if self.calculator:
                self.scores(20, 3, 12)

    def weighs(self, share, want):
        """Both halves come down on the pans, and the scale swings."""
        halves, self.pieces = self.pieces[-2:], self.pieces[-2:]
        froms = [(h.x, h.y) for h in halves]
        t = 0
        self.scale.shade(None)
        while t < 1:
            t = min(1, t + self.dt / 0.36)
            for (x, y), half in zip(froms, halves):
                goal = self.scale.at[half.side]
                half.x, half.y = x + (goal[0] + half.out - x) * t, y + (goal[1] + PAN - y) * t - 60 * t * (1 - t)
                half.angle = half.side * 16 * math.sin(math.pi * t)
                half.shows()
            yield
        for half in halves:
            half.on_pan = True
        self.sound("metal")
        self.scale.wants = clamp((100 - 2 * share) * (0.55 if want == 50 else 0.3), -17, 17)
        self.scale.turns += self.scale.wants * 1.5
        self.shown.text = "%d : %d" % (round(share), 100 - round(share))
        self.shown.alpha = 1

    def clears(self):
        """The next one takes off, so the scale gets dark and empty again."""
        for half in self.pieces:
            half.on_pan = False
            half.vx, half.vy, half.turns = half.side * 40, -160, half.side * 90
            self.run(self.drops(half))
        self.pieces = []
        self.scale.wants = 0
        self.scale.shade("#4a5478")
        self.shown.alpha = 0

    def drops(self, half):
        while half.y < 420:
            half.falls(self.dt)
            yield
        half.remove()

    def nice(self, text):
        self.float(text, (clamp(self.thor.x, 70, 570), 150), "good")
        self.burst("stars", (self.thor.x, FLOOR - 40), 8)

    def scores(self, off, low, high):
        """How far off he was, and everybody else cut one too."""
        self.off += off
        self.cuts += 1
        # when he has a hard time, the others have one too, but only in the first round
        same = clamp(self.off / self.cuts / 6, 0.8, 1.9 if len(self.rivals) == 4 else 1.3)
        for who in self.rivals:
            # the girl with the goggles is the one to beat
            who.off += (low + (high - low) * random.random()) * same * (0.6 if who is self.rivals[0] else 1)
        if off <= 1:
            self.flare = 1
            self.nice("Perfect!")
            self.cheer(self.fans, 1)
        elif off <= 4:
            self.nice("So close!")
        elif off > 14:
            self.sound("page")

    def one(self, name, want, seconds, low, high, paper=False):
        """One thing flies, he cuts it, and it gets weighed. The next one is in the air while the scale still swings."""
        # it comes in where he is, and pulls him over to the other side
        side = 1 if self.thor.x < 320 else -1
        thing = Thing(name, 320 - side * 415, 232, want)
        if paper:
            thing.on_paper()
        self.things.append(thing)
        self.last = None
        self.sound("whoosh")
        self.run(self.flies(thing, seconds, side))
        yield self.until(lambda: self.last)
        share, off = self.last
        if self.pieces:
            yield from self.weighs(share, want)
        self.scores(off, low, high)
        yield 1.25
        self.clears()

    def sits_down(self):
        """Whoever was off the most goes down with the column."""
        worst = max(self.rivals[1:], key=lambda who: who.off)
        if self.off >= worst.off:
            self.news("The two of you were off the most", "You get one more chance.", 2.6)
        else:
            self.rounds += 1
            if self.rounds < 3:
                self.earn(self.rounds)
        self.rivals.remove(worst)
        worst.say("Aww.", 1.2)
        self.sound("rock")
        self.run(self.sinks(worst))
        self.off = self.cuts = 0
        for who in self.rivals:
            who.off = 0
            who.hop(10)
        yield 1.6

    def sinks(self, who):
        while who.now > -80:
            who.now -= 90 * self.dt
            who.column.y, who.y = STAGE - who.now + 250, STAGE - who.now + 5
            yield
        who.column.remove()
        who.remove()

    # ---- the whole show

    def play(self):
        yield from self.first_one()
        self.task = "Cut it exactly in half"
        for n, name in enumerate(shuffled(EASY)[:5]):
            yield from self.one(name, 50, 3.2 - 0.12 * n, 5, 12)
        yield from self.sits_down()
        self.news("Now you have paper", "The left piece has to be a quarter.", 2.6)
        for name, want in ("school_bus", 25), ("washington", 33.33), ("painted_rock", 66.67), ("black_stairs", 25):
            self.task = "The left piece has to be %s" % PARTS[want]
            yield from self.one(name, want, 3.2, 2, 8, paper=True)
        yield from self.sits_down()
        yield from self.with_calculator()
        yield from self.sits_down()
        yield from self.last_two()

    def first_one(self):
        paw = Thing("paw", 400, 178)
        self.things.append(paw)
        spot = Actor(None, 400, FLOOR, shadow=False)
        self.point(spot)
        yield self.until(lambda: abs(self.thor.x - 400) < 8 or self.last)
        self.point()
        if not self.last:
            self.task = "Pluck the string"
            self.key = Key("space", 0, 0)
        yield self.until(lambda: self.last)
        yield from self.weighs(self.last[0], 50)
        self.nice("Perfect!" if self.last[1] < 1.5 else "That's how it works")
        self.flare = 1
        yield 1.2
        self.clears()

    def with_calculator(self):
        """Two or three at the same time, each with its own number."""
        self.calculator, self.task = True, "Cut each one at its number"
        self.news("Now you have a calculator", "Cut each one at its number.", 3.2)
        names = shuffled(MORE + EASY[:3])
        begins, n = self.time, 0
        while self.time < begins + 21:
            side = 1 if n % 2 else -1
            thing = Thing(names[n % len(names)], 320 - side * 415, 232, random.choice((50, 25, 75, 10, 40, 60)))
            thing.extra.append(Words("%d%%" % thing.want, 0, 0, 2, "#ffffff", plate=True))
            self.things.append(thing)
            self.sound("whoosh")
            self.run(self.quick(thing, 4.4 - n * 0.12, side))
            n += 1
            yield 2.6 - 0.09 * n
        yield self.until(lambda: not self.things, 4)
        self.calculator = False
        self.reads.alpha = 0

    def quick(self, thing, seconds, side):
        self.last = None
        yield from self.flies(thing, seconds, side)

    def last_two(self):
        """Only the best one is left, and Mount Rainier."""
        self.task = "Watch how she does it"
        self.burns = 0
        self.sound("burner")
        self.darkness, self.scale.dial.shines = 0.5, 230
        yield 0.8
        her = yield from self.comes_down(self.rivals[0])
        yield from self.rainier(her)
        hers = self.last[1]
        self.clears()
        self.run(self.walks(her, 566))
        self.task = "Cut Mount Rainier exactly in half"
        yield from self.rainier(None)
        mine = self.last[1]
        yield 0.6
        self.burns = 1
        self.flare = 1
        self.darkness = self.scale.dial.shines = 0
        if mine <= hers:
            self.earn(3)
            self.cheer(self.fans, 3)
            self.finish("You won the Knowdown!", "You cut Mount Rainier into %.1f and %.1f." % (self.last[0], 100 - self.last[0]))
        else:
            her.hop(20)
            mine = "You were %.1f percent off" % mine if mine < 50 else "You didn't cut it in time"
            self.finish("Second place!", "%s, and she was %.1f off." % (mine, hers))

    def comes_down(self, who):
        """She hops off her column, because now it's only the two of them."""
        x, high = who.x, FLOOR - who.y
        her = Actor(RIVALS[0], x, FLOOR)
        self.rivals = []
        who.remove()
        t = 0
        while t < 1:
            t = min(1, t + self.dt / 0.55)
            her.x, her.z = x + (530 - x) * t, high * (1 - t) + 110 * t * (1 - t)
            yield
        self.burst("dust", her, 6)
        self.sound("drop")
        return her

    def walks(self, who, x):
        while abs(who.x - x) > 2:
            who.toward(x, FLOOR, 190 * self.dt)
            yield
        who.face = "west"

    def rainier(self, her):
        """The whole mountain comes out of the sky. First she cuts it with a string of her own, then he does."""
        thing = Thing("rainier", 320, -20)
        self.last, t, waits = None, 0, 1.6 if her else 20
        # the spot she picks is a tiny bit off
        spot, off = -thing.wide / 2, 2.5 + 2.5 * random.random()
        while thing.share(thing.x + spot) < 50 - off:
            spot += 1
        string = Line([(0, -10), (0, -9)], "#8ff0e0", 2, layer="front") if her else None
        while t < 0.9:
            t += self.dt
            thing.goes(320, -20 + 210 * min(1, t / 0.9))
            yield
        self.things = [] if her else [thing]
        while not self.last:
            t += self.dt
            thing.goes(320 + 24 * math.sin((t - 0.9) * 1.4), 190)
            thing.vx = 34 * math.cos((t - 0.9) * 1.4)
            waits -= self.dt
            if her:
                her.toward(thing.x + spot, FLOOR, 230 * self.dt)
                string.points = [(her.x, -10), (her.x, FLOOR - 44)]
                if waits < 0 and abs(her.x - thing.x - spot) < 3:
                    self.things = [thing]
                    self.sound("tap")
                    self.cut(thing, thing.x + spot - thing.vx * 0.06)
            elif waits < 0:
                thing.remove()
                self.things, self.last = [], (0, 50)
            yield
        if her:
            string.remove()
        else:
            self.slow(1.5, None, 0.4)
        if self.pieces:
            yield from self.weighs(self.last[0], 50)
            self.shown.text = "%.1f : %.1f" % (self.last[0], 100 - self.last[0])
        yield 2.2

    def demo(self):
        """Runs under the middle of what's up there and plucks."""
        while self.time < 11:
            yield 0.05
            thing = self.things[0] if self.things else None
            if not thing or self.ready:
                continue
            spot = -thing.wide / 2
            while thing.share(thing.x + spot) < thing.want:
                spot += 2
            far = thing.x + spot - self.thor.x
            if abs(far) > 5:
                yield self.hold("right" if far > 0 else "left", clamp(abs(far) / 300, 0.05, 0.6))
            else:
                yield self.tap("space")


PAN = 120                                              # the chains are so long
