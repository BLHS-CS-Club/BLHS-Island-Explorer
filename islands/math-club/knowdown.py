"""Year 4. The Knowdown: things fly over the stage of an old theater, and Thor cuts them exactly in half with a golden string."""
import math
import random

from areas import AREAS
from job import Job
from minigame import Actor, Box, Game, KeyPlate, Line, Words, clamp, crowd, people, pictures, shuffled

FLOOR, BACK = 246, 232                                 # where he runs, and where the scale stands
WALK = 64, FLOOR, 576, FLOOR                          # between the two fires, so nothing burns in front of him
PIVOT, REACH, STAGE = 74, 114, 212                     # the middle of the beam, how long its arms are, where the floor begins
STRIP, TALL = {"rainier": 16}, {"rainier": 140}        # how wide a strip is and how tall the thing. Everything else is 8 and 120
for name, row in AREAS.items():
    pictures(name + "_cut.png", STRIP.get(name, 8), TALL.get(name, 120), [name + str(n) for n in range(len(row))], whole=True)
    pictures(name + "_whole.png", STRIP.get(name, 8) * len(row), TALL.get(name, 120), [name + "_whole"], whole=True)
RIVALS = people("girl-goggles boy-teal-shirt girl-curls boy-red-hair")
SPOTS = 588, 52, 118, 522                              # where their columns are
EASY = "flex_chair", "the_shoe", "school_bus", "painted_rock", "washington", "black_stairs"
MORE = "teapot", "sneaker", "hat", "duck", "robot", "mitten"
PARTS = {25: "a quarter", 33.33: "a third", 66.67: "two thirds"}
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
        self.extra, self.vx, self.gone, self.marked = [], 0, False, False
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

    def spot(self):
        """Where it has to be cut, seen from its middle."""
        x = -self.wide / 2
        while self.share(self.x + x) < self.want and x < self.wide / 2:
            x += 1
        return x

    def marks(self):
        """A chalk line where it has to be cut."""
        x = self.spot_x = self.spot()
        self.marked = True
        points = []
        for y in range(4, self.tall + 8, 12):
            points += [(x, 4 - y), (x, -3 - y), None]
        self.extra.append(Line(points, "#ffffff", 2, layer="front"))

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
    how = "Your golden string cuts what hangs over you. Cut everything exactly in half. Whoever's off the most sits down."
    controls = [("left", "run"), ("right", "run"), ("space", "cut"), ("mouse", "he runs to it, click to cut")]
    arrows_by = "mouse"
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
        self.shown = Words("", 320, 150, 2, "#ffe9a8", plate=True, alpha=0)
        self.why = Words("", 320, 178, 2, "#ffb39a", plate=True, alpha=0)
        self.reads = Words("", 320, 100, 2, "#ffe9a8", plate=True, alpha=0)
        self.rivals = []
        for name, x in zip(RIVALS, SPOTS):
            who = Actor(name, x, 0, layer="behind", shadow=False, face="south", off=0, high=70)
            who.column = Actor("y4_column", x, 0, layer="behind", shadow=False, tint=None if x < 320 else "#a9c4ec")
            self.rivals.append(who)
        self.off, self.cuts, self.all_offs = 0, 0, []  # how far off he was, since the last time somebody sat down
        self.calculator, self.last, self.rounds, self.downs = False, None, 0, 0
        self.tip = KeyPlate(None, "", self.thor, 62, 30)
        self.missed, self.waits_since = False, 0
        # when he's last he gets one more cut, until he has his first star. Not when he only hits the key all the time
        self.spare, self.empty, self.wild = 1 + self.lost_rounds, 0, 0
        self.hooked, self.push, self.by_mouse = None, 0, False
        self.task = "Run under the white line"
        # the longer he has lost, the longer the string holds on to everything, and the more chalk lines there are
        self.holds = (0.14, 0.12, 0.1, 0.09)[min(3, self.lost_rounds)]
        self.settle(0)

    # ---- every step

    def update(self, dt):
        self.job(self.task, self.place())
        self.runs(dt)
        self.settle(dt)
        self.hints(dt)

    def hints(self, dt):
        """The key he needs hangs next to him while there's a chalk line, and when he stands under something and does nothing."""
        thing = self.things[0] if self.things and self.things[0].name == "paw" else self.hooked
        cuts = "mouse" if self.by_mouse else "space"
        self.tip.aside = 80 if self.by_mouse else 62, 30
        self.waits_since = self.waits_since + dt if thing and not self.arrows[0] else 0
        if not thing or thing not in self.things or self.ready:
            self.tip.show()
        elif thing.marked:
            far = thing.x + thing.spot_x - self.thor.x
            # when he stands there and thinks he's right, close is good enough
            if abs(far) < 7 or self.waits_since > 2 and not self.calculator and abs(far) < (44 if thing.name == "paw" else 26):
                self.tip.show(cuts, "Cut")
            else:
                self.tip.show("right" if far > 0 else "left", "Run")
        elif self.waits_since > 2.5:
            self.tip.show(cuts, "Cut")
        else:
            self.tip.show()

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
        for thing in self.things:
            for part in thing.extra:
                part.x, part.y = thing.x, thing.y - getattr(part, "above", 0)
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
                # it hangs on the side of the left piece, because that's the one it counts
                self.reads.text = "%d%%" % here[0].share(x)
                self.reads.x, self.reads.y = x - 42, FLOOR - 20
                self.reads.color = "#9cf0a0" if abs(here[0].share(x) - here[0].want) < 3.5 else "#ffe9a8"
            now = here[0] if here else self.things[0] if self.things else None
            if now:
                self.task = "The left piece has to be %d%%" % now.want

    def place(self):
        """Where he is right now, by how far off everybody was."""
        if not self.cuts:
            return None
        better = len([who for who in self.rivals if who.off < self.off])
        if better == len(self.rivals):
            return "You're last, and the last one sits down"
        return "You're %s of %d" % (PLACE[better], len(self.rivals) + 1)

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
        self.empty += 1
        self.wild += 1
        for thing in [self.hooked] if self.hooked in self.things else list(self.things):
            # a key that was meant for the one before doesn't cut what's still coming in
            if thing.under(self.string_x) and 30 < thing.x < 610:
                self.empty -= 1
                self.wild -= 1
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
        self.last, self.missed = (share, off), False
        self.all_offs.append(off)
        if self.calculator:
            self.scores(off, 3, 12)
            self.float("Exactly!" if off < 1 else "So close!" if off <= 4 else self.beside(share, thing.want), (clamp(x, 90, 550), thing.y - 70), "good" if off <= 4 else "bad")
            for half in self.pieces:
                self.run(self.drops(half))
            self.pieces = []

    # ---- one thing after the other

    def beside(self, share, want):
        """What was wrong with his cut, in words."""
        return ("Too far %s" if abs(share - want) > 12 else "A bit too far %s") % ("right" if share > want else "left")

    def flies(self, thing, seconds, side):
        """It flies over the stage, high in the middle and low at both ends. Once all of it is in the picture, the string holds it."""
        t = 0
        while t < 1 and not thing.gone:
            wants = side * 830 / seconds * (self.holds if self.hooked is thing and abs(thing.x - 320) < 290 - thing.wide / 2 else 1)
            thing.vx = thing.vx + clamp(wants - thing.vx, -900 * self.dt, 900 * self.dt) if thing.vx else wants
            t += abs(thing.vx) * self.dt / 830
            u = 2 * t - 1
            thing.goes(320 - side * 415 + side * 830 * t, 172 + 60 * u * u * u * u)
            yield
        if not thing.gone:
            thing.remove()
            self.things.remove(thing)
            self.last, self.missed = ((0 if side > 0 else 100), 30), True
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
        self.shown.text = "%d : %d" % (round(share), 100 - round(share)) if want == 50 else "%d instead of %d" % (round(share), round(want))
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
        self.shown.alpha = self.why.alpha = 0

    def drops(self, half):
        while half.y < 420:
            half.falls(self.dt)
            yield
        half.remove()

    def nice(self, text):
        self.float(text, (clamp(self.thor.x, 70, 570), 136), "good")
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

    def one(self, name, want, seconds, low=0, high=0, paper=False, mark=False):
        """One thing flies, he cuts it, and it gets weighed. Says how far off he was."""
        # it comes in where he is, and pulls him over to the other side
        side = 1 if self.thor.x < 320 else -1
        thing = Thing(name, 320 - side * 415, 232, want)
        if paper:
            thing.on_paper()
        if mark or self.missed:
            # the one after a miss has a chalk line too
            thing.marks()
        self.things.append(thing)
        self.last = None
        self.sound("whoosh")
        self.run(self.flies(thing, seconds, side))
        yield self.until(lambda: self.last)
        share, off = self.last
        if self.pieces:
            yield from self.weighs(share, want)
            if off > 4:
                self.why.text, self.why.alpha = self.beside(share, want), 1
        if high:
            self.scores(off, low, high)
        yield 1.25
        self.clears()
        return off

    def sits_down(self):
        """Whoever was off the most goes down with the column. When that's him, one more cut decides."""
        worst = max(self.rivals[1:], key=lambda who: who.off)
        stays = self.off < worst.off
        if not stays and self.spare and not self.rounds and self.empty < 8:
            self.spare -= 1
            stays = yield from self.one_more(worst)
        if stays:
            self.rounds += 1
            if self.rounds < 3:
                self.earn(self.rounds)
        else:
            self.downs += 1                            # there are three of these, and two stars in them
            self.out_of_reach(*range(4 - self.downs, 3))
            self.news("You were off the most", "Somebody else sits down for you, but you get no star.", 3.4)
        self.rivals.remove(worst)
        worst.say("Aww.", 1.2)
        self.sound("rock")
        self.run(self.sinks(worst))
        self.off = self.cuts = self.empty = 0
        for who in self.rivals:
            who.off = 0
            who.hop(10)
        yield 1.6 if stays else 3

    def one_more(self, worst):
        """One more cut for him, and he has to be closer than the one who's next to last. True if he is."""
        theirs = 9 + 5 * random.random() + 3 * self.lost_rounds
        self.news("You're last, so you get one more cut", "Be less than %d percent off and you stay in." % (theirs + 1), 4)
        yield 2.2
        self.task = "Cut it exactly in half"
        off = yield from self.one(random.choice(EASY), 50, 4, mark=self.lost_rounds > 0)
        return off < int(theirs + 1)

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
        begins = self.time
        for n, name in enumerate(shuffled(EASY)):
            # whoever is quick gets a few more
            if n > 3 and self.time > begins + 20:
                break
            yield from self.one(name, 50, 3.6 - 0.12 * n, 5, 12, mark=n < 1 + 2 * self.lost_rounds)
        yield from self.sits_down()
        self.news("Now you have paper", "The left piece has to be a quarter.", 2.6)
        begins = self.time
        for n, (name, want) in enumerate((("school_bus", 25), ("painted_rock", 66.67), ("black_stairs", 33.33), ("washington", 33.33))):
            if n > 2 and self.time > begins + 15:
                break
            self.task = "The left piece has to be %s" % PARTS[want]
            yield from self.one(name, want, 3.6, 2, 8, paper=True, mark=n < 1 + self.lost_rounds)
        yield from self.sits_down()
        yield from self.with_calculator()
        yield from self.sits_down()
        yield from self.last_two()

    def first_one(self):
        """Nothing counts yet. He runs under the chalk line and cuts, and when that went wrong there's another paw."""
        for n in range(2):
            self.last = None
            paw = Thing("paw", 400, 178)
            paw.marks()
            self.things.append(paw)
            spot = Actor(None, 400 + paw.spot_x, FLOOR, shadow=False)
            self.point(spot)
            while not self.last:
                there = self.tip.text.endswith("Cut")
                self.point(spot if abs(self.thor.x - spot.x) > 130 else None)
                self.task = "Cut it in half now" if there else "Run under the white line"
                yield
            self.point()
            spot.remove()
            share, off = self.last
            yield from self.weighs(share, 50)
            if off < 10 or n:
                break
            self.why.text, self.why.alpha = self.beside(share, 50), 1
            yield 1.4
            self.clears()
        self.nice("Perfect!" if off < 1.5 else "That's how it works")
        self.flare = 1
        yield 1.2
        self.clears()

    def with_calculator(self):
        """Every thing has its own number. Two are there at the same time once he has cut a few."""
        self.calculator = True
        self.news("Now you have a calculator", "The number next to you is how big the left piece is.", 3.2)
        names = shuffled(MORE + EASY[:3])
        begins, n = self.time, 0
        while self.time < begins + 21 and n < 11:
            side = 1 if self.thor.x < 320 else -1
            thing = Thing(names[n % len(names)], 320 - side * 415, 232, random.choice((50, 25, 75, 30, 40, 60)))
            number = Words("%d%%" % thing.want, 0, 0, 2, "#ffffff", plate=True)
            # so two numbers never lie on top of each other
            number.above = 76 if n % 2 else 40
            thing.extra.append(number)
            if n < 1 + self.lost_rounds or self.missed:
                thing.marks()
            self.things.append(thing)
            self.sound("whoosh")
            self.run(self.quick(thing, 4.6 - n * 0.1, side))
            n += 1
            yield 1.6
            yield self.until(lambda: len(self.things) < (1 if n < 3 or self.lost_rounds else 2))
        yield self.until(lambda: not self.things, 9)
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
            text = "You were %.1f percent off" % mine if mine < 50 else "You didn't cut it in time"
            if self.rounds:
                self.finish("Second place!", "%s, and she was %.1f off." % (text, hers))
            else:
                self.finish("She won the Knowdown", "You were off the most in every round, so there's no star yet.")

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
        spot, off = -thing.wide / 2, 2.5 + 2.5 * random.random() + min(2, self.lost_rounds)
        if self.wild > 25:
            # against somebody who only hits the key all the time she's better
            off = 0.5
        while thing.share(thing.x + spot) < 50 - off:
            spot += 1
        string = Line([(0, -10), (0, -9)], "#8ff0e0", 2, layer="front") if her else None
        # it never comes down with its middle right over him
        x = 320 if her else 358 if self.thor.x < 320 + thing.spot() else 282
        while t < 0.9:
            t += self.dt
            thing.goes(x, -20 + 210 * min(1, t / 0.9))
            yield
        self.things = [] if her else [thing]
        while not self.last:
            t += self.dt
            thing.goes(x + 24 * math.sin((t - 0.9) * 1.4), 190)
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
            far = thing.x + thing.spot() - self.thor.x
            if abs(far) > 5:
                yield self.hold("right" if far > 0 else "left", clamp(abs(far) / 300, 0.05, 0.6))
            else:
                yield self.tap("space")


PAN = 120                                              # the chains are so long
