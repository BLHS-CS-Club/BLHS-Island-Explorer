"""Year one of SkillsUSA. He draws ads in the evening sky with a plane, and the whole town comes to the pier to look at them.

Somebody hands you an ad, you copy it exactly before time is up, and people have to get it in one look. That's advertising design.
"""
import math
import random

from minigame import Actor, Game, KeyPlate, Line, Words, clamp, pictures, shuffled

from sky_ads import ORDER, middle, strokes
from sky_life import FRONT, Harbor

DRAW, MORE, TOP, FLY = 104, 5, 190, 210     # how fast he is with smoke, how much every lantern in a row adds, the most, and without smoke
NEAR, HELPS = 17, 70                        # this close a lantern lights up, and from here the nose turns to it a little by itself
HELP = {"mouse": 0.25, "keys": 0.85}
BURNS = {"donut": 15, "ball": 19, "note": 13, "paw": 18, "fish": 16, "mask": 17, "robot": 17, "cap": 16, "panther": 30}
LONG, WIND, GULL, RED, LAST = 92, 70, 59, 45, 20        # the clock, and what it says when it gets windy, when the gull comes, the gull's plane, the last ad
SHORT = 9                                   # with less time than this before the last ad, no other one begins
SEES = {"donut": ("Donuts!", "Is that a tire?"), "ball": ("There's a game tonight!", "Is that a pumpkin?"),
        "note": ("The band plays!", "Is that a golf club?"), "paw": ("Go Panthers!", "Are those grapes?"),
        "fish": ("Marine Biology!", "Is that a whale?"), "mask": ("Drama Club!", "Is that my uncle?"),
        "robot": ("Robotics!", "Is that a toaster?"), "cap": ("Graduation!", "Is that a diving board?")}
CALLED = {"donut": "donut", "ball": "basketball", "note": "music note", "paw": "paw", "fish": "fish", "mask": "mask",
          "robot": "robot", "cap": "graduation cap", "panther": "panther"}
COLORS = {"donut": "#ffc8d8", "ball": "#ffbc7c", "note": "#b4ccf6", "paw": "#8ce2d0", "fish": "#a4daf6", "mask": "#ffde86",
          "robot": "#dae2ee", "cap": "#dccaf0", "panther": "#ffe2d6"}
EYES = (271, 369), 141

pictures("sky_plane.png", 104, 104, "plane_a plane_b plane_c plane_half plane_thin red_a red_b red_c red_half red_thin", whole=True)
pictures("sky_puffs.png", 32, 32, "puff_1 puff_2 puff_3 puff_4", whole=True)
pictures("sky_reds.png", 48, 48, "smear_1 smear_2 smear_3 smear_4", whole=True)
pictures("sky_lanterns.png", 56, 56, "light_off light_on light_red light_held", whole=True)
pictures("sky_ads.png", 92, 124, ["ad_%s" % name for name in ORDER], whole=True)
pictures("sky_papers.png", 84, 66, ["paper_%s" % name for name in ORDER], whole=True)
pictures("sky_eyes.png", 96, 80, "eye_open eye_half eye_shut eye_slit", whole=True)
pictures("sky_whiskers.png", 84, 40, "whisker_0 whisker_1 whisker_2", whole=True)
pictures("sky_works.png", 96, 96, ["work_%d_%d" % (n, k) for n in range(3) for k in range(8)], whole=True)
for _name in ORDER:
    pictures("smoke_%s.png" % _name, 104, 104, ["%s_%d_%d" % (_name, n, k) for n, s in enumerate(strokes(_name)) for k in range(len(s.parts))], whole=True)


def turned(want, now):
    """How far it is from one direction to another, the short way round."""
    return (want - now + 180) % 360 - 180


def way(ax, ay, bx, by):
    return math.degrees(math.atan2(by - ay, bx - ax))


def far(ax, ay, bx, by):
    return math.sqrt((ax - bx) ** 2 + (ay - by) ** 2)


class Spot:
    """A place where nothing is, for the small numbers that fly up."""

    def __init__(self, x, y):
        self.x = x
        self.y = y


class Plane(Actor):
    """A plane that never stands still. a is where its nose points, 0 is right and 90 is down."""

    def __init__(self, x, y, a, kind="plane"):
        Actor.__init__(self, kind + "_a", x, y, joint="middle", shadow=False, layer="air")
        self.kind = kind
        self.a = a
        self.fast = FLY
        self.over_for = 0       # how long he has been upside down
        self.rolling = None
        self.whirled = False
        self.blades = 0

    def fly(self, want, dt, round_in):
        """One step. want is where he'd like to go, and round_in the size of the smallest circle he can fly."""
        most = math.degrees(self.fast / round_in) * dt
        self.a = (self.a + clamp(turned(want, self.a), -most, most)) % 360
        self.x += math.cos(math.radians(self.a)) * self.fast * dt
        self.y += math.sin(math.radians(self.a)) * self.fast * dt

    def place(self, ahead, up=0):
        """A spot on the plane, so far ahead of its middle and so far over it."""
        c, s = math.cos(math.radians(self.a)), math.sin(math.radians(self.a))
        up = -up if self.flip else up
        return self.x + c * ahead + s * up, self.y + s * ahead - c * up

    def show(self, dt):
        """Rolls over when his head has been down for a while, because that's how he likes it."""
        c = math.cos(math.radians(self.a))
        self.over_for = self.over_for + dt if (c > 0.15 if self.flip else c < -0.15) else 0
        if self.over_for > 0.35 and self.rolling is None:
            self.rolling = 0
            self.whirled = False
        how = None
        if self.rolling is not None:
            self.rolling += dt * 4.5
            k = self.rolling
            if k > 0.5 and not self.whirled:
                self.flip = not self.flip
                self.whirled = True
            if 0.12 < k < 0.88:
                how = "half" if k < 0.32 or k > 0.68 else "thin"
            if k >= 1:
                self.rolling = None
                self.over_for = 0
        if how is None:
            self.blades = (self.blades + dt * 26) % 3
            how = "abc"[int(self.blades)]
        self.picture = "%s_%s" % (self.kind, how)
        self.angle = self.a - 180 if self.flip else self.a


class Lantern(Actor):
    """Hangs where the picture goes. It can only be lit when it burns, and it burns when the one next to it is lit."""

    def __init__(self, x, y, row, n):
        Actor.__init__(self, "light_off", x, y, joint="middle", shadow=False, layer="floor", alpha=0.5, swings=5)
        self.home = x, y
        self.row = row
        self.n = n
        self.done = False
        self.hot = False
        self.stuck = False      # it would burn, but there's red smoke on it
        self.taken = False


class LookUp(Game):
    title = "Look Up"
    how = "You draw ads in the sky. Hold Space and fly from lantern to lantern. The more you light, the more people come."
    controls = [("mouse", "he flies to it, hold the button for smoke"), ("arrows", "fly"), ("space", "smoke")]
    goals = (88, 140, 165)
    sounds_like = "fair"
    backs = [("sky_gold", -42, 0), ("sky_red", -42, 0), ("sky_night", -42, 0)]
    moves = []

    def start(self):
        self.day()
        self.sky = "sky_gold"
        self.lanterns = []
        self.pieces = {}
        self.string = None
        self.puffs = []
        self.reds = []
        self.away = []
        self.row = self.since = self.best_row = 0
        self.hand = "mouse"
        self.guided = True          # until the first three are lit he only has to hold Space
        self.learning = False       # and for the next three he only has to steer, slowly and without a clock
        self.calm = 1 - 0.08 * min(self.lost_rounds, 3)         # after a lost round he's slower, and it's easier to hit one
        self.near = NEAR + 2 * min(self.lost_rounds, 3)
        self.told = -9              # when he flew through a lantern the last time and his smoke was off
        self.steers = False         # he has gone up or down too, or taken the mouse
        self.in_red = False         # the red smoke is right in front of him
        self.showing = False        # and behind the start sign he goes on like that
        self.nose = -10             # where the plane points while it flies by itself
        self.smoking = False
        self.next = None
        self.left = None
        self.ad = None
        self.done = []
        # everybody starts with the donut, and later there's always something they haven't seen yet
        self.order = ["donut"] + shuffled(["ball", "note"]) + ["paw"] + shuffled(["fish", "mask", "robot", "cap"])
        self.wind = self.gust = 0
        self.rival = self.gull = None
        self.puffed = self.hats = self.hinted = 0
        self.ended = self.rests = self.pressed = False
        self.shots = None           # how many fireworks he has made, once he can
        self.eyes = []
        self.whiskers = []
        self.harbor = Harbor(self)
        for i in range(2):
            self.harbor.come().stands()
        self.plane = Plane(-44, 172, -8)
        self.scarf = Line([], "#e8803a", 5, layer="air")
        self.tail = [(-44, 172)] * 8
        self.tip = KeyPlate("", "", self.plane)
        self.arrow = None           # the arrow key that hangs at the next lantern
        self.here = KeyPlate("", "", self.plane)
        self.paper = Actor("ad_donut", 56, -8, joint="top", shadow=False, layer="floor", swings=2)
        self.hang("donut")
        self.call("Hold Space")
        self.run(self.story())

    def day(self):
        self.fade("sky_red", 0, 0)
        self.fade("sky_night", 0, 0)

    # ---- the story

    def story(self):
        """He flies in with a loop, and the first three lanterns can't go wrong. For three more he learns to steer, and then something new comes every 15 seconds."""
        self.day()
        yield self.until(lambda: self.plane.x > 92)
        looped = 0
        while looped < 340:
            was = self.plane.a
            self.nose = self.plane.a - 80
            yield
            looped += abs(turned(self.plane.a, was))
        self.nose = None
        yield self.until(lambda: self.count >= 3 and not self.showing or self.time > 14)
        self.guided = False
        self.learning = True
        self.since = 0
        self.top()
        had, began = self.count, self.time
        yield self.until(lambda: self.count >= had + 3 or self.time > began + 9)
        self.learning = False
        self.clock = LONG
        self.top()
        yield self.until(lambda: self.clock is not None and self.clock <= WIND)
        self.run(self.windy())
        yield self.until(lambda: self.clock is not None and self.clock <= GULL)
        self.run(self.gull_comes())
        yield self.until(lambda: self.clock is not None and self.clock <= RED)
        self.harbor.somebody().say("The gull has a plane now!", 3)
        while self.clock is not None and self.clock > LAST + 6:
            sick = yield from self.red_comes()
            yield 6 if sick else 2.5

    def top(self):
        """The line on top says the one thing to do now. It has only one row, so nothing hangs in front of the highest lanterns."""
        if self.ended or self.guided:
            return
        what = "Hold Space and steer" if self.learning else "Light every lantern"
        if self.in_red:
            what = "Let go of Space in the red smoke"
        if self.gull:
            what = "Get the lantern from the gull"
        if self.ad == "panther":
            what = "Draw the panther"
        self.call(what)

    # ---- an ad

    def hang(self, name):
        """The lanterns of the next ad pop up, and its paper comes down on two ropes."""
        self.ad = name
        self.strokes = strokes(name)
        self.lanterns = []
        self.pieces = {}
        self.count = 0
        self.left = BURNS[name] + 3 * min(self.lost_rounds, 3)
        spots = []
        for n, s in enumerate(self.strokes):
            for k, (x, y) in enumerate(s.spots):
                self.lanterns.append(Lantern(x, y, n, k))
            for _, _, points in s.parts:
                spots += points
            spots.append(None)
        self.string = Line(spots, "#ffe9c4", 1, alpha=0.45, layer="floor")
        self.burn()
        self.paper.picture = "ad_" + name
        self.paper.y = -130
        self.paper.glide(56, -8, 0.4)
        if name == "panther":
            self.run(self.harbor.walk_off())

    def burning(self, it):
        """Only the first one of a line burns, and whatever is one or two away from a lit one."""
        s = self.strokes[it.row]
        n = len(s.spots)
        none = True
        for o in self.lanterns:
            if o.row == it.row and o.done:
                none = False
                d = abs(o.n - it.n)
                if d <= 2 or s.ring and n - d <= 1:
                    return True
        return none and it.n == 0

    def burn(self):
        for it in self.lanterns:
            if it.done or it.taken:
                continue
            red = any(far(r.x, r.y, it.x, it.y) < 23 for r in self.reds)
            hot = self.burning(it)
            it.hot = hot and not red
            it.stuck = hot and red
            it.picture = "light_red" if red else "light_on" if hot else "light_off"
            it.alpha = 1 if hot or red else 0.5
            it.scale = 1

    def next_one(self):
        """The lantern he'd light next: the closest one that burns, but rather one in front of him than behind."""
        best, much, p = None, 999, self.plane
        for it in self.lanterns:
            if it.hot and not it.done and not (self.guided and it.row):
                d = far(p.x, p.y, it.x, it.y)
                d += abs(turned(way(p.x, p.y, it.x, it.y), p.a)) * 0.25
                if d < much:
                    best, much = it, d
        return best

    def light(self, it):
        """He flew through it with smoke: a piece of the picture, and somebody comes."""
        it.done = True
        it.hot = False
        self.row += 1
        self.since = 0
        self.best_row = max(self.best_row, self.row)
        self.score += 1
        self.sound("lantern")
        self.count += 1
        self.burst("sparks", (it.x, it.y), 4)
        lit = [o.n for o in self.lanterns if o.row == it.row and o.done]
        for k, (a, b, points) in enumerate(self.strokes[it.row].parts):
            if it.n in (a, b) and a in lit and b in lit and (it.row, k) not in self.pieces:
                self.piece(it.row, k, points)
        self.run(self.falls(it))
        self.burn()
        if self.ad == "panther":
            self.darkens(len(self.pieces))
        self.harbor.fills(self.score)
        self.top()

    def piece(self, row, k, points):
        x, y = middle(points)
        self.pieces[row, k] = p = Actor("%s_%d_%d" % (self.ad, row, k), x, y, joint="middle", shadow=False, layer="floor", scale=0.5)
        p.grow(1, 0.22)

    def falls(self, it):
        """The lantern comes loose and drops into somebody's hands."""
        to, best = None, 999
        for b in self.harbor.people:
            d = abs(b.seat - it.x) + random.random() * 160
            if d < best:
                to, best = b, d
        it.picture = "light_held"
        it.alpha = it.scale = 1
        it.layer = "air"
        yield it.toss(clamp(to.x, 20, 620), 252, 0.75, 14)
        if not to.ducks:
            to.arms = max(to.arms, 0.45)
        it.remove()

    def same(self):
        return sum([1 for o in self.lanterns if o.done]) / max(1, len(self.lanterns))

    def what_next(self):
        if self.clock is not None and self.clock <= LAST + SHORT:
            return "panther"
        return self.order[len(self.done) % len(self.order)]

    def ad_ends(self):
        """The paper lies down on his smoke, and everybody says what they see."""
        name, k = self.ad, self.same()
        lit, many = self.count, len(self.lanterns)
        self.left = None
        for o in self.lanterns:
            if not o.done:
                o.remove()
        self.string.remove()
        pieces = list(self.pieces.values())
        self.lanterns, self.pieces, self.string = [], {}, None
        self.done.append((k, name))
        self.sound("paper")
        self.paper.glide(56, -130, 0.3)
        paper = Actor("paper_" + name, 56, 118, shadow=False, layer="air")
        yield paper.glide(320, 182, 0.28)
        paper.pop(1.12)
        words = Words("All of it!" if k == 1 else "%d of %d lanterns" % (lit, many), 320, 106, size=2, color="#fff2d8", plate=True)
        right, wrong = SEES[name]
        who = self.harbor.somebody()
        bunch = 8 if k > 0.97 else 4 if k >= 0.75 else 1            # when they can tell what it is, a whole bunch comes running
        if k >= 0.75:
            self.sound("town")
            who.say(right, 2.5)
            self.harbor.arms(0.8, 1.5)
            self.harbor.boat_comes()
            self.run(self.party(name))
        elif k >= 0.4:
            self.sound("laugh")
            who.say(wrong, 2.6)
        else:
            self.sound("deny")
            self.run(self.potato(who))
        for i, p in enumerate(pieces):
            p.age = -i * 0.012
            self.away.append(p)
        yield 0.3
        self.more(bunch, Spot(406, 206))
        yield 0.45
        words.remove()
        paper.glide(paper.x, -20, 0.35)
        self.after(0.4, paper.remove)
        if not self.ended:
            self.hang(self.what_next())
            self.top()

    def potato(self, who):
        """When nobody can tell what it is, it's a potato, and one man holds his next to it to be sure."""
        who.say("Is that a potato?", 2.4)
        who.arms = 1.9
        it = Actor("potato", who.x + 26, 290, shadow=False)
        yield it.glide(who.x + 26, 238, 0.2)
        yield 1.6
        yield it.glide(who.x + 26, 330, 0.3)
        it.remove()

    # ---- whatever they saw up there shows up on the pier

    def party(self, name):
        yield 0.3
        some = self.harbor.somebody
        if name == "donut":
            for n in range(5):
                self.run(self.thrown("donut_real", some().x, some().x + 30, 80))
                yield 0.28
        elif name == "ball":
            x = some().x
            ball = Actor("sky_ball", x, 248, shadow=False, rolls=True, joint="middle")
            for n in range(6):
                x = clamp(x + random.choice((-110, -70, 70, 110)), 60, 580)
                yield ball.toss(x, 248, 0.42, 50)
                self.sound("ball")
            yield ball.glide(x, 330, 0.3)
            ball.remove()
        elif name == "note":
            for n in range(4):
                it = Actor("notes", some().x, 262, shadow=False)
                it.glide(it.x + random.randint(-20, 20), 196, 1.2)
                self.after(1.2, it.remove)
                yield 0.2
        elif name == "paw":
            for x in (104, 330, 566):
                flag = Actor("paw_flag", x, 340, shadow=False, swings=10, joint="bottom")
                flag.glide(x, 272, 0.4)
                self.sound("cloth")
                yield 0.25
        elif name == "fish":
            for x in (190, 420, 290, 90):
                self.run(self.thrown("fish", x, x + random.choice((-50, 50)), 60, "splash"))
                yield 0.35
        elif name == "mask":
            for n in range(7):
                self.run(self.thrown("flower", some().x, random.randint(120, 520), 70))
                yield 0.14
        elif name == "robot":                   # everybody does the robot
            for n in range(6):
                for i, b in enumerate(self.harbor.people):
                    b.arms = 0.24 if i % 2 == n % 2 else 0
                self.sound("switch")
                yield 0.3
        elif name == "cap":
            for b in shuffled(self.harbor.people)[:9]:
                self.run(self.thrown("grad_cap", b.x, b.x + random.randint(-30, 30), random.randint(70, 110)))

    def thrown(self, what, x, to, high, noise=None):
        it = Actor(what, x, 268, shadow=False, joint="middle")
        if noise:
            self.sound(noise)
        it.turn(random.choice((-360, 360)), 0.9)
        yield it.toss(to, 276, 0.9, high)
        if noise:
            self.burst("drops", (to, 270), 5)
        it.remove()

    # ---- wind, and a gull that likes lanterns

    def windy(self):
        """Everything drifts to the right, and now and then a gust pushes him down."""
        self.wind = 12
        self.sound("leaves")
        while self.wind and not self.ended:
            streaks = []
            for n in range(4):
                y = random.randint(40, 215)
                s = Line([(0, 0), (30, 0), (64, 2), (84, 6)], "#fff2dc", 1, alpha=0.45, x=-90 - n * 70, y=y, layer="floor")
                s.glide(720, y + 30, 1.15)
                streaks.append(s)
            self.gust = 1
            yield 1.4
            for s in streaks:
                s.remove()
            yield 2.6

    def gull_comes(self):
        it = None
        while not it:                           # never the first one of a line, or he couldn't begin
            if self.clock is None or self.clock < RED + 6:
                return
            some = [o for o in self.lanterns if o.hot and not o.done and any([q.done and q.row == o.row for q in self.lanterns])]
            it = random.choice(some) if len(some) > 1 else None
            yield
        gull = Actor("gull-flap", 660, 60, shadow=False, layer="air")
        self.sound("gull")
        wait = 0
        while abs(gull.x - it.x) + abs(gull.y - it.y + 8) > 8:
            wait += self.dt
            if it.done or it not in self.lanterns or wait > 4:
                it = None
                break
            self.chase(gull, it.x, it.y - 8, 5)
            gull.flip = it.x < gull.x
            yield
        if it:
            yield from self.steals(gull, it)
        self.gull = None
        self.top()
        yield gull.glide(-50 if gull.x < 320 else 690, 10, 1.4)
        gull.remove()

    def chase(self, thing, x, y, step):
        thing.x += clamp(x - thing.x, -step, step)
        thing.y += clamp(y - thing.y, -step, step)

    def steals(self, gull, it):
        """It flies once around the picture with the lantern in its beak, and he can light it on the way."""
        self.gull = gull
        it.taken = it.hot = True
        it.picture = "light_on"
        it.alpha = 1
        self.top()
        a, since = math.atan2(it.y - 146, it.x - 320), 0
        while since < 6 and not it.done and it in self.lanterns:
            since += self.dt
            a += self.dt * 0.85
            x, y = 320 + math.cos(a) * 118, 142 + math.sin(a) * 82
            gull.flip = x < gull.x
            gull.picture = "gull" if int(since * 7) % 2 else "gull-flap"
            self.chase(gull, x, y, 3)
            if not it.done:
                it.x, it.y = gull.x, gull.y + 9
            yield
        self.sound("gull")
        if it.done:
            self.burst("dust", gull, 6)
            self.more(2, gull)
        elif it in self.lanterns:
            it.taken = False
            it.glide(it.home[0], it.home[1], 0.6)
        self.burn()

    def more(self, n, at):
        """More people come for something funny."""
        self.score += n
        self.float("+%d people" % n if n > 1 else "+1 person", (at.x, at.y - 14), "good")
        self.harbor.fills(self.score)
        self.top()

    # ---- the gull has a plane now

    def red_comes(self):
        """It pulls thick red smoke across the picture. Gives back True when he made it cough."""
        side = random.choice((-1, 1))
        open_ones = [o for o in self.lanterns if not o.done]
        y = clamp(random.choice(open_ones).y if open_ones else 140, 80, 200)
        red = self.rival = Plane(-60 if side > 0 else 700, y, 0 if side > 0 else 180, "red")
        red.flip = side < 0
        red.fast = 150
        sick, last, t = 0, red.x, 0
        self.sound("motor")
        while -90 < red.x < 730 and red.y < 268:
            t += self.dt
            if sick:
                sick += self.dt
                bend = 24 + sick * 26 + math.sin(t * 15) * 30
            else:
                bend = math.cos(t * 2.2) * 16
            red.fly(bend if side > 0 else 180 - bend, self.dt, 40)
            red.show(self.dt)
            if not sick:
                if abs(red.x - last) > 24 and 178 < red.x - 36 * side < 462 and self.ad != "panther":
                    last = red.x
                    x, y = red.place(-36)
                    p = Actor("smear_%d" % random.randint(1, 4), x, y, joint="middle", shadow=False, layer="floor", scale=0.5)
                    p.grow(1, 0.35)
                    p.old = self.time
                    self.reds.append(p)
                    self.burn()
                    self.top()
                if self.smoking and far(red.x, red.y, self.plane.x, self.plane.y) < 48:
                    sick = 0.01
                    self.sound("laugh")
                    self.burst("smoke", red, 8)
                    self.more(3, red)
                    self.harbor.somebody().say("It can't see a thing!", 2.6)
            yield
        if red.y >= 268:
            self.sound("splash_big")
            self.burst("drops", (red.x, 262), 12)
            gull = Actor("gull-flap", red.x, 258, shadow=False, layer="air")
            gull.glide(red.x + 200 * side, -20, 1.8)
            self.sound("gull")
            self.after(1.8, gull.remove)
        red.remove()
        self.rival = None
        return bool(sick)

    def blow(self):
        """Without smoke his propeller blows the red away."""
        p = self.plane
        gone = [r for r in self.reds if far(r.x, r.y, p.x, p.y) < 36]
        for r in gone:
            self.reds.remove(r)
            self.run(self.blown(r, p.a + random.uniform(-50, 50), 70))
        if gone:
            self.sound("whoosh")
            self.burn()
            self.top()

    def blown(self, r, a, much):
        r.glide(r.x + math.cos(math.radians(a)) * much, r.y + math.sin(math.radians(a)) * much, 0.45)
        for n in range(9):
            r.alpha = 0.95 - n * 0.1
            yield 0.05
        r.remove()

    # ---- the last one makes it night

    def darkens(self, k):
        """Every lantern he lights takes a bit of the daylight."""
        if k >= 5:
            self.evening("sky_red")
        if k >= 13:
            self.evening("sky_night")

    def evening(self, sky):
        if sky == self.sky or self.sky == "sky_night":
            return
        self.sky = sky
        self.fade(sky, 1, 2.5)
        self.harbor.evening(sky)

    def last_picture(self):
        """Everybody gives the lanterns back, and she's whole no matter who flew."""
        self.call()
        self.evening("sky_red")
        self.evening("sky_night")
        self.harbor.fills(999)
        for o in self.lanterns:
            if not o.done:
                o.remove()
        self.string.remove()
        self.sound("wash")
        yield 1
        lights = []
        for i, b in enumerate(sorted(self.harbor.people, key=lambda b: b.seat)):
            b.arms = 5
            it = Actor("light_held", clamp(b.seat, 14, 626), 268, joint="middle", shadow=False, layer="air", scale=0.3)
            it.grow(1, 0.25)
            it.glide(it.x, 246, 0.4)
            lights.append(it)
            yield 0.05
        yield 0.5
        holes = []
        for n, s in enumerate(self.strokes):
            for k in range(len(s.parts)):
                if (n, k) not in self.pieces:
                    holes.append((n, k))
        whole = len(holes) + len(self.pieces)
        holes = shuffled(holes)
        for i, it in enumerate(lights):
            each = -(-len(holes) // (len(lights) - i))
            mine, holes = holes[:each], holes[each:]
            self.run(self.rises(it, mine, i))
        yield 1.5
        yield self.until(lambda: len(self.pieces) >= whole, 2.5)
        yield 0.35
        yield from self.wakes()
        self.sound("purr")
        for w in self.whiskers:
            w.wiggle()
        for how, wait in (("eye_half", 0.07), ("eye_shut", 0.55), ("eye_half", 0.07), ("eye_open", 0)):
            self.eyes[1].picture = how
            self.eyes[3].alpha = 1 if how == "eye_open" else 0
            yield wait
        self.harbor.somebody().say("Did she just wink?", 2.6)
        self.sound("laugh")
        self.after(0.8, self.sound, "town")
        for b in self.harbor.people:
            self.after(b.seat / 640, self.arms_up, b)
        self.run(self.fireworks())
        self.call("Space makes fireworks")
        self.shots = 0
        yield 3.4
        self.call()
        self.shots = None
        self.rests = True
        yield 1.6
        great = max(self.done) if self.done else (self.same(), "panther")
        self.finish("They all looked up!" if self.score >= self.goals[0] else "It got dark too soon.", "1 person came to the pier." if self.score == 1 else "%d people came to the pier." % self.score,
                    "Best ad: the %s, %d%% the same." % (CALLED[great[1]], round(great[0] * 100)) if great[0] > 0.1 else "Nobody could tell what it's supposed to be.")

    def wakes(self):
        """Two teal lights go on, and she looks for whoever drew her."""
        xs, y = EYES
        self.eyes = [Actor("eye_shut", x, y, joint="middle", shadow=False, layer="air", flip=x > 320) for x in xs]
        self.eyes += [Actor("eye_slit", x, y, joint="middle", shadow=False, layer="front", alpha=0) for x in xs]
        yield 0.35
        for how in ("eye_half", "eye_open"):
            for e in self.eyes[:2]:
                e.picture = how
            yield 0.1
        for e in self.eyes[2:]:
            e.alpha = 1
        for n in range(3):
            for side in (-1, 1):
                w = Actor("whisker_%d" % n, 320 + side * 78, 172 + n * 11, joint=(76, 20), shadow=False, layer="air", flip=side > 0, scale=0.3)
                w.grow(1, 0.3)
                self.whiskers.append(w)
        self.sound("lantern")
        self.harbor.arms(2)
        yield 1.7

    def arms_up(self, b):
        b.arms = 1.2

    def fireworks(self):
        for n, (x, y) in enumerate(((112, 84), (532, 70), (66, 130), (584, 128), (150, 60), (500, 100), (92, 104), (560, 84), (320, 40), (140, 120), (596, 60))):
            self.run(self.firework(n % 3, x, y))
            yield 0.42

    def firework(self, n, x, y):
        it = Actor("work_%d_0" % n, x, y, joint="middle", shadow=False, layer="floor")
        self.sound("firework")
        for k in range(8):
            it.picture = "work_%d_%d" % (n, k)
            yield 0.09
        it.remove()

    def rises(self, it, holes, i):
        """One lantern goes up and fills the holes he left."""
        yield random.uniform(0, 0.4)
        for n, k in holes:
            points = self.strokes[n].parts[k][2]
            x, y = middle(points)
            yield it.glide(x, y, 1 if it.y > 220 else 0.3)
            self.piece(n, k, points)
            self.burst("sparks", (x, y), 3)
        a = math.pi * (0.92 + 1.16 * i / max(1, len(self.harbor.people) - 1))
        yield it.glide(320 + math.cos(a) * (190 + i % 3 * 34), 150 + math.sin(a) * (92 + i % 2 * 22), 1.5)
        it.hovers = 3

    # ---- every step

    def press(self, key):
        if key in ("left", "right", "up", "down"):
            self.hand = "keys"
            self.steers = self.steers or key in ("up", "down")
        elif key == "space":
            self.shoots()

    def shoots(self):
        """At the very end he can make fireworks, right where he flies."""
        if self.shots is not None and self.shots < 24:
            self.shots += 1
            self.run(self.firework(self.shots % 3, clamp(self.plane.x, 50, 590), clamp(self.plane.y, 48, 190)))

    def time_up(self):
        if not self.ended:
            self.ended = True
            self.clock = self.left = None
            self.run(self.last_picture())

    def update(self, dt):
        p = self.plane
        self.since += dt
        if self.mouse_moved:
            self.hand = "mouse"
            self.steers = True
        self.smoking = (self.held("space") or self.mouse_down) and not self.ended
        if self.mouse_down and not self.pressed:
            self.shoots()
        self.pressed = self.mouse_down
        was, self.next = self.next, self.next_one()
        if was is not self.next and was:
            was.scale = 1
        if self.next:
            self.next.scale = 1.1 + 0.14 * math.sin(self.time * 9)
        if self.since > 1.8:
            self.row = 0
        close = self.next and far(p.x, p.y, self.next.x, self.next.y) < 60
        quick = min(TOP, DRAW + MORE * self.row) if self.smoking else 130 if close and not self.reds else FLY - 40 * (self.clock is None or self.since > 4)
        quick *= self.calm
        if self.guided:
            quick = 185 if p.x < 190 else 100 if self.smoking or p.x < 262 or self.count else 10
        elif self.learning:
            quick = min(quick, 84)
        if self.ended:
            quick = 150 if not self.rests else 230 if 138 < p.x < 522 else 24
        p.fast += (quick - p.fast) * min(1, dt * 7)
        p.fly(self.wanted(), dt, 15.5 if self.smoking or close else 28)
        if self.wind and not self.ended:
            self.gust = max(0, self.gust - dt)
            p.x += self.wind * dt
            p.y += 26 * dt if self.gust else 0
        if not self.guided:
            p.x = clamp(p.x, 8, 632)
        p.y = clamp(p.y, 34, 258)
        p.show(dt)
        self.trail(dt)
        self.waves(dt)
        # when he's trying and hasn't hit one for a while, close is good enough
        wide = self.near + (clamp(self.since * 3 - 5, 0, 8) if self.steers else 0)
        if self.smoking:
            for it in self.lanterns:
                if it.hot and not it.done and far(it.x, it.y, p.x, p.y) < wide:
                    self.light(it)
        else:
            if self.reds:
                self.blow()
            if not self.guided and self.time > self.told + 0.2 and any([o.hot and not o.done and far(o.x, o.y, p.x, p.y) < wide for o in self.lanterns]):
                self.told = self.time
        old = [r for r in self.reds if self.time - r.old > 9 - 2 * min(self.lost_rounds, 3) or self.ad == "panther"]
        for r in old:                           # nobody has to clean up all of it, some of it goes by itself
            self.reds.remove(r)
            self.run(self.blown(r, -60, 30))
        if old:
            self.burn()
            self.top()
        if p.y > 232:
            self.harbor.under(p.x)
            self.hat(p.x)
        self.harbor.tick(dt, self.time)
        self.hinted -= 1
        if self.hinted < 0:         # a few times a second is enough, the plates follow him by themselves
            self.hinted = 3
            self.hint()
        self.drifts(dt)
        if self.left is not None and self.clock is not None:
            self.burns_down(dt)
        for n, e in enumerate(self.eyes):       # she keeps her eyes on him
            x, y = EYES[0][n % 2], EYES[1]
            much = 2 if n < 2 else 9
            e.x += (x + clamp((p.x - x) / 18, -much, much) - e.x) * 0.12
            e.y += (y + clamp((p.y - y) / 24, -much / 3, much / 3) - e.y) * 0.12

    def burns_down(self, dt):
        """An ad's lanterns only burn for a while. In the last three seconds they flicker."""
        self.left -= dt
        if self.left < 3:
            for it in self.lanterns:
                if not it.done and not it.taken:
                    it.alpha = 0.3 + 0.6 * (int(self.time * 6) % 2)
        full = all([o.done for o in self.lanterns])
        if self.ad == "panther":
            if full:
                self.time_up()
        elif full or self.left <= 0 or self.clock <= LAST:
            self.left = None
            self.run(self.ad_ends())

    def wanted(self):
        """Where his nose goes: to the pointer or the way the arrows say, and a little to the next lantern."""
        p, ahead = self.plane, self.next
        want = p.a
        if self.guided:
            if self.nose is not None:
                return self.nose
            if self.count == 0 and ahead:
                return way(p.x, p.y, max(p.x + 40, ahead.x - 50), ahead.y)
            return way(p.x, p.y, ahead.x, ahead.y) if ahead else p.a
        if self.rests:                                  # he goes out of her face, and then only floats there
            side = 548 if p.x > 320 else 112
            return way(p.x, p.y, side, 150) if abs(p.x - side) > 26 else 0 if p.x > 320 else 180
        if self.hand == "keys":
            if self.arrows[0] or self.arrows[1]:
                want = math.degrees(math.atan2(self.arrows[1], self.arrows[0]))
        elif self.mouse and far(p.x, p.y, self.mouse[0], self.mouse[1]) > 24:
            want = way(p.x, p.y, self.mouse[0], self.mouse[1])
        if ahead and (self.smoking or not self.reds):
            there = way(p.x, p.y, ahead.x, ahead.y)
            if far(p.x, p.y, ahead.x, ahead.y) < HELPS and abs(turned(there, want)) < 50 + 10 * min(self.lost_rounds, 3) + 30 * (self.steers and self.since > 2.5):
                want += turned(there, want) * HELP[self.hand]
        out = math.cos(math.radians(want))
        if p.x < 24 and out < 0 or p.x > 616 and out > 0 or p.y >= 257 and math.sin(math.radians(want)) > 0.3 or p.y <= 35 and math.sin(math.radians(want)) < -0.3:
            want = way(p.x, p.y, 320, 150)      # at the edge he turns round by himself
        return want

    def hint(self):
        """Space hangs at the plane when his smoke should be on or off, and the next lantern says which way, until he finds it alone."""
        p, it, key, word = self.plane, self.next, "", ""
        stuck, much = [], 999
        if self.reds:
            stuck = [o for o in self.lanterns if o.stuck and not o.done]
            much = min([far(r.x, r.y, p.x, p.y) for r in self.reds])
        red = bool(stuck and not self.ended and (not it or much < (130 if self.in_red else 85)))
        if red != self.in_red:
            self.in_red = red
            self.top()
        if red and stuck:
            it = min(stuck, key=lambda o: far(o.x, o.y, p.x, p.y))
        if self.ended:
            if self.shots is not None and self.shots < 3:
                key, word = "space", "Fireworks"
        elif self.guided:
            if p.x > 150 and not self.smoking:
                key, word = "space", "Hold"
        elif red:
            if self.smoking and much < 130:
                key, word = "space", "Let go"
        elif it and not self.smoking and (self.learning or self.time < self.told + 1.2 or self.since > 1.2 and far(p.x, p.y, it.x, it.y) < 110):
            key, word = "space", "Hold for smoke"
        # over the plane, and under it when it flies high
        self.tip.aside = 0, 26 if p.y > 130 else 140
        self.tip.show(key, word)
        # only one of them at a time
        if it and not key and not self.ended and not self.guided and (self.learning or self.since > 2.2) and far(p.x, p.y, it.x, it.y) > 44:
            to = self.toward(it)
            over = it.y > 210 or to == "up" and it.y > 100          # higher up it would be behind the line on top
            self.here.who = it
            self.here.aside = 0, 32 if over else 104
            self.here.show("mouse" if self.mouse and self.hand == "mouse" else to, "Fly here")
        else:
            self.here.show()

    def toward(self, it):
        """The arrow key that brings him closer. It only changes when another one is clearly better, so it doesn't flicker."""
        x, y = it.x - self.plane.x, it.y - self.plane.y
        side, high = abs(x), abs(y)
        if self.arrow in ("up", "down"):
            high += 24
        else:
            side += 24
        self.arrow = ("right" if x > 0 else "left") if side > high else "down" if y > 0 else "up"
        return self.arrow

    def hat(self, x):
        self.hats -= 1
        if self.hats < 0:
            self.hats = 200
            self.run(self.thrown("straw-hat", x, x + 40, 50))

    def trail(self, dt):
        """Fresh smoke behind him. Between two lit lanterns it stays, everywhere else it's gone after a second."""
        self.puffed -= dt
        if self.smoking and self.puffed <= 0:
            self.puffed = 0.07
            x, y = self.plane.place(-36)
            p = Actor("puff_%d" % random.randint(1, 4), x, y, joint="middle", shadow=False, tint=COLORS[self.ad], scale=0.5, angle=random.choice((0, 180)))
            p.age = 0
            self.puffs.append(p)
        for p in self.puffs:
            p.age += dt
            p.scale = min(1, 0.5 + p.age * 1.8)
            p.alpha = clamp(1.3 - p.age * 1.5, 0, 1)
            p.y -= 6 * dt
            if p.age > 0.86:
                p.remove()
        self.puffs = [p for p in self.puffs if p.age <= 0.86]

    def drifts(self, dt):
        """The smoke of the last ad turns into clouds and floats away."""
        for p in self.away:
            p.age += dt
            p.x += (14 + (p.x - 320) * 0.14) * dt
            p.y -= 16 * dt
            p.alpha = clamp(1 - p.age * 0.9, 0, 1)
            if p.age > 1.1:
                p.remove()
        self.away = [p for p in self.away if p.age <= 1.1]

    def waves(self, dt):
        """His scarf hangs behind him like something on a string."""
        t, a = self.time * 14, math.radians(self.plane.a)
        spots = [self.plane.place(-12, 14)]
        for n in range(1, len(self.tail)):
            bx, by = spots[-1]
            x, y = self.tail[n]
            x += -math.cos(a) * 30 * dt + math.sin(a) * math.sin(t - n) * 0.7
            y += -math.sin(a) * 30 * dt - math.cos(a) * math.sin(t - n) * 0.7 + 14 * dt
            d = far(bx, by, x, y) or 1
            spots.append((bx + (x - bx) / d * 5, by + (y - by) / d * 5))
        self.tail = spots
        self.scarf.points = [(round(x), round(y)) for x, y in spots]

    def demo(self):
        self.showing = True
        yield self.hold("space", 8)
