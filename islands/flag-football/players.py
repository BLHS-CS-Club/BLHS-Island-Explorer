"""Everybody on the field: whoever has the ball, the two flags on the belt, and the girls who want them."""
import math
from minigame import Actor, Game, Key, clamp, pictures
from field import FEET, SKY, WIDE, YARD, Field

# how much bigger than their picture people are, how fast he runs, how fast he gets to the side, and how fast he starts doing that
BIG, FAST, QUICK, STARTS = 1.35, 7.5, 9, 60
# how long he spins, how long until he can do it again, and how long he's dizzy when that didn't fool anybody
SPIN, REST, DIZZY = 0.46, 0.5, 1.2
# how close she has to be to get a flag, how long before that she jumps and how fast, and how late she sees that he turns
REACH, EARLY, JUMP, SEES = 1.35, 0.42, 9.5, 0.2
ROUND = ("north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west")
# where a fist is when somebody holds it up, counted from the middle of her feet, and how many pictures of a run go by in a second
FIST, STEPS = (22, 61), 12
RUN = ["run%d" % i for i in range(1, 9)]
# his flags in every way they can hang
pictures("flag.png", 52, 46, ["flag%d" % i for i in range(105)], whole=True)


def team(name, many, dives=True):
    """Everybody on one team. One picture file has a girl in every row and what she does from left to right, and the second one has how
    she throws herself at a flag. It gives back their names, and Girl("lake-2", ...) is the third one."""
    names = ["%s-%d" % (name, i) for i in range(many)]
    pictures(name + ".png", 60, 98, ["%s-%s" % (who, what) for who in names for what in RUN + ["stand", "cheer"]], whole=True)
    if dives:
        pictures(name + "_dives.png", 136, 92, ["%s-%s" % (who, what) for who in names for what in ("reach", "flies", "lies")], whole=True)
    return names


class Flag:
    """One yellow flag. It hangs on somebody's hip and swings after them when they turn, until somebody has it in her hand."""

    def __init__(self, on, side):
        self.on, self.side = on, side
        self.cloth = Actor("flag52", joint=(26, 22), shadow=False)
        self.top = self.end = self.fast = self.age = 0
        # how far it's from the middle of whoever has it, how high, and how big it is
        self.out, self.up, self.big = 13, 18, 1
        # on his hip it stands off a little, and in a hand it hangs straight down
        self.off = 0.3
        self.hung = True

    def hangs(self, dt, pull, wild=0):
        """One step of it. pull is how hard it's pulled to the side, and wild how far it stands off when he spins."""
        self.age += dt
        on, time, cloth = self.on, self.age, self.cloth
        want = clamp(-pull, -1.1, 1.1) + (wild + self.off) * self.side + math.sin(time * 13 + self.side) * 0.16
        self.fast += ((want - self.top) * 170 - self.fast * 13) * dt
        self.top += self.fast * dt
        self.end += (self.top - self.end) * min(1, dt * 9)
        # there's a picture of it for every 15 degrees, and for every way its end can hang behind
        turn = clamp(round(math.degrees(self.top) / 15), -10, 10)
        bend = clamp(round(math.degrees(self.end - self.top) / 28 + math.sin(time * 17 + self.side) * 0.7), -2, 2)
        cloth.picture = "flag%d" % ((bend + 2) * 21 + turn + 10)
        cloth.x, cloth.y = on.x + self.side * self.out * on.scale, on.y + 0.4
        # she holds it up over her head
        cloth.z, cloth.scale, cloth.alpha = on.z + self.up * on.scale, on.scale * self.big, on.alpha

    def goes_to(self, hand, side, fist=FIST):
        """Off his belt and into her hand."""
        self.on, self.side, self.hung = hand, side, False
        self.out, self.up = fist
        self.big, self.off = 1.3, 0

    def remove(self):
        self.cloth.remove()


class Shade(Actor):
    """The long shadow of somebody. It's the same picture once more, only dark and upside down, and it points away from the light."""

    def __init__(self, picture, **more):
        Actor.__init__(self, picture, layer="floor", joint="bottom", shadow=False, tint="#04141c", **more)

    def under(self, who, light):
        if self.picture != who.picture:
            self.picture = who.picture
        self.flip = not who.flip
        self.x, self.y, self.scale, self.alpha = who.x, who.y, who.scale, 0.42 * who.alpha
        self.angle = 180 + clamp(math.degrees(math.atan2(light - who.x, max(12, who.y - SKY))), -62, 62)


class Runner(Actor):
    """Thor from behind, with the ball under his arm. side is how far right of the middle he is, in yards."""

    def __init__(self, field):
        Actor.__init__(self, "thor", 320, FEET, face="north", scale=BIG, stride=20, tint=field.air)
        self.shade = Shade("thor", face="north", stride=20)
        self.field = field
        self.side = self.rush = self.was = self.age = 0
        self.runs = False
        self.fast = 0
        # how long he has been spinning, if that fooled somebody, how long he's still dizzy, and how long ago he wanted the next one
        self.spun, self.good, self.dizzy, self.wants = None, False, 0, 9
        # how long one spin takes, and how long he needs after one that fooled somebody
        self.long, self.rest = SPIN, REST
        # how many spins fooled nobody in this run
        self.wasted = 0
        self.flags = [Flag(self, -1), Flag(self, 1)]
        self.ball = Actor("football", joint="middle", scale=1.1)
        self.belt = Actor("belt", shadow=False, scale=BIG)

    @property
    def spins(self):
        return self.spun is not None

    def spin(self):
        """Once around, and nobody gets a flag while he does. False when he's still dizzy, and trying it then makes it worse."""
        self.wants = 0
        if self.spins or self.dizzy > 0:
            if self.dizzy > 0.15:
                self.dizzy = max(self.dizzy, REST)
            return False
        self.spun, self.good, self.wants = 0, False, 9
        return True

    def step(self, dt, across, most=FAST):
        """One step up the field. across is where he wants to go, from -1 for left to 1 for right."""
        self.age += dt
        self.fast += clamp((most if self.runs else 0) - self.fast, -40 * dt, 22 * dt)
        self.rush += clamp(across * QUICK - self.rush, -STARTS * dt, STARTS * dt)
        side = clamp(self.side + self.rush * dt, 0.6 - WIDE, WIDE - 0.6)
        if side == self.side:
            self.rush = 0
        self.side = side
        self.was += (self.rush - self.was) * min(1, dt / SEES)
        self.dizzy = max(0, self.dizzy - dt)
        wild = 0
        if self.spins:
            self.spun += dt
            wild = 1.35
            if self.spun >= self.long:
                self.spun, self.dizzy = None, self.rest if self.good else DIZZY
                self.wasted += not self.good
        self.look()
        for flag in self.flags:
            if flag.hung:
                flag.hangs(dt, self.rush / 11, wild)

    def look(self):
        """Puts him where he is on the screen. He runs on the spot, because the field is what moves."""
        moves = 0.8 if self.runs or abs(self.rush) > 1 else 0
        sways = math.sin(self.age * 15) * 5 * min(1, self.dizzy) if not self.good else 0
        self.x = 320 + self.side * YARD + math.cos(self.age * 40) * moves + sways
        self.y = FEET + math.sin(self.age * 40) * moves
        if self.spins:
            self.face = ROUND[int(self.spun / self.long * 8) % 8]
        else:
            self.face = "north-west" if self.rush < -4 else "north-east" if self.rush > 4 else "north"
        self.ball.x, self.ball.y = self.x + 15 * BIG, self.y - 0.4
        self.ball.z, self.ball.angle = self.z + 30 * BIG, 72
        self.ball.alpha = 0 if self.face in ROUND[4:7] else 1
        self.belt.x, self.belt.y, self.belt.z = self.x, self.y + 0.2, self.z + 15 * BIG
        self.shade.under(self, self.field.light)
        self.shade.face = self.face


class Player(Actor):
    """Somebody on her feet. She runs when she gets somewhere, and she stands when she doesn't."""

    def __init__(self, name, **more):
        Actor.__init__(self, name + "-stand", 0, 0, **more)
        self.name = name
        self.side = self.up = self.steps = 0
        self.last = None
        self.shade = Shade(self.picture, alpha=0)

    def stands(self, field, side, up):
        """Where she is on the field, with her shadow."""
        self.tint = field.air
        field.put(self, side, up, BIG)
        self.shade.under(self, field.light)

    def remove(self):
        self.shade.remove()
        Actor.remove(self)

    def looks(self, what, flip=False):
        self.picture = self.name + "-" + what
        self.flip = flip

    def runs(self, dt, fast=1):
        """The next picture of her run."""
        self.steps = (self.steps + STEPS * fast * dt) % 8
        self.looks(RUN[int(self.steps)])

    def on_her_feet(self, dt):
        """She runs if she's somewhere else than a moment ago."""
        here = (self.side, self.up)
        if self.last and abs(here[0] - self.last[0]) + abs(here[1] - self.last[1]) > dt:
            self.runs(dt)
        else:
            self.looks("stand")
        self.last = here


class Girl(Player):
    """Somebody on the other team who wants a flag. She goes wherever he goes, and in the end she throws herself at it.

    One who's alone has to guess then: she goes for the side he's running to. So he waits until she's close and turns the other way.
    Two or more next to each other don't have to guess, and only a spin helps.
    """

    def __init__(self, name, side, up, apart=None, fast=2.5, **more):
        Player.__init__(self, name, **more)
        self.side, self.up, self.apart, self.fast = side, up, apart or 0, fast
        # so they don't all run in step
        self.steps = (side * 3.1 + up) % 8
        self.alone = apart is None
        self.wakes = 26
        self.rush = self.since = 0
        # which way she falls, and how far through her jump she is, from 0 to 1
        self.falls, self.leap = 1, 0
        self.does = "waits"
        # the flags in her hand, and which one it is, 1 for the one on the right
        self.has, self.hand = [], 1

    def chase(self, him, dt):
        """One step of her. It says "got it" or "missed" at the moment when she gets to him."""
        far = self.up - him.field.up
        left = max(0.01, far / (him.fast + self.fast))
        self.since += dt
        if self.does == "waits" and far < self.wakes and him.runs:
            self.does = "runs"
        if self.does == "has it":
            self.side += (self.beside - self.side) * min(1, dt * 12)
        if self.does not in ("runs", "jumps"):
            return None
        self.up -= self.fast * dt
        if self.does == "runs" or not self.alone:
            self.follows(him, left, dt)
        self.side = clamp(self.side + self.rush * dt, 0.5 - WIDE, WIDE - 0.5)
        if self.does == "runs" and left < EARLY:
            self.does, self.since = "jumps", 0
            if self.alone:
                self.rush = clamp(him.was * 1.6, -JUMP, JUMP)
            self.falls = 1 if self.rush > 0 or not self.rush and self.apart <= 0 else -1
        if self.does == "jumps":
            self.leap = clamp(self.since / EARLY, 0, 1)
            self.z = 14 * math.sin(self.leap * math.pi)
            if far < 0.5:
                self.does, self.z, self.leap = "lies", 0, 1
                return "got it" if abs(self.side - him.side) < REACH and not him.spins else "missed"
        return None

    @property
    def seen(self):
        """Where her picture goes. When she lies in the air she's longer than she's wide, and her feet stay where she jumped.
        The ones who jump next to each other land one behind the other, or everybody would have somebody's legs in her face."""
        lies = self.leap * self.falls if self.does in ("jumps", "row jumps", "lies") else 0
        return self.side + lies * 2.8, self.up + lies * self.apart * 0.28

    def lets_see(self, thor):
        """Whoever has jumped past him lies between us and him, so she's half see through until she's gone and nobody loses him."""
        if self.y > thor.y and self.does != "has it":
            over = clamp((self.y - thor.y) / 9, 0, 1) * clamp((118 - abs(self.x - thor.x)) / 34, 0, 1)
            self.alpha *= 1 - 0.66 * over

    def shown(self, dt):
        """Gives her the picture for what she does right now."""
        if self.does == "runs":
            self.runs(dt)
        elif self.does == "row":
            self.runs(dt, 0.6)
        elif self.does in ("jumps", "row jumps"):
            self.looks("reach" if self.leap < 0.3 else "flies", self.falls < 0)
        elif self.does == "lies":
            self.looks("lies", self.falls < 0)
        elif self.does == "has it":
            self.looks("cheer", self.hand > 0)
        else:
            self.looks("stand")

    def follows(self, him, left, dt):
        """She stays in front of him, going by how he ran a moment ago."""
        go = clamp((him.side + him.was * min(left, 0.3) + self.apart - self.side) / max(left * 0.6, 0.1), -12, 12)
        self.rush += clamp(go - self.rush, -70 * dt, 70 * dt)


class FieldGame(Game):
    """What all four years have: the field, Thor on it, and his hands."""
    scene = "stage"
    # where the light comes from, and what color everybody gets from it
    light, air = 100, "#e4ecf6"
    # True for a practice on a lawn without lines
    lawn = False
    # how far up the field he starts
    first_line = 5
    # what he does for the first time. Everything waits at the right moment until he has done it once
    learns = ()

    def start(self):
        self.field = Field(self.first_line, "end" if self.lawn else self.scene.replace("stage", "end"), self.light, self.air, self.lawn)
        self.thor = Runner(self.field)
        self.girls = []
        self.lesson, self.waited = list(self.learns), 0
        # what the line on top says as long as nothing else does
        self.task = ()
        # the key he needs right now
        self.hint = None
        # where the mouse wants him to be, or None when he goes with the arrow keys
        self.there = None

    def wants(self):
        """Where he wants to go, from -1 for left to 1 for right. The keys or the mouse, whichever he used last."""
        if self.arrows[0]:
            self.there = None
            return self.arrows[0]
        if self.mouse_moved:
            self.there = self.mouse[0]
        return 0 if self.there is None else clamp((self.there - self.thor.x) / 20, -1, 1)

    def press(self, key):
        if key in ("space", "up", "enter"):
            self.does()

    def click(self, x, y, thing):
        self.there = x
        self.does()

    def does(self):
        """What space and a click do."""

    def asks(self, *words):
        """The line on top, which says what to do now. It stays until it's something else, and with nothing it goes away."""
        self.task = words
        self.call(*words)

    # ---- the first time

    def shows_key(self, key=None):
        """Shows the key he needs right now next to him, or takes it away."""
        if self.hint and self.hint.key != key:
            self.hint.remove()
            self.hint = None
        if key:
            self.hint = self.hint or Key(key, 0, 0, layer="screen")
            self.hint.x, self.hint.y = self.thor.x + (-66 if key == "left" else 66), self.thor.y - 30

    def learned(self, what):
        """He has done it, or he just stood there for a while, so it goes on."""
        self.lesson.remove(what)
        self.waited = 0
        self.shows_key()
        self.call(*self.task)

    def demo(self):
        """Presses whatever key is shown."""
        while self.lesson:
            yield self.until(lambda: self.hint)
            yield 0.5
            if self.hint:
                yield self.hold(self.hint.key, 0.42)
            yield 0.1
        yield 1
