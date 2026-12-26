"""The lawn in the woods where the team practices, and everybody on it: the girls who come running with the ball, and Thor, who wants their flags."""
import math
from minigame import Actor, clamp, pictures
from field import YARD
from first_game import OURS
from players import RUN, STEPS, Player, Runner

# where his feet are on the screen, the row where the lawn would end if it never ended, and how fast things get smaller
FEET, HILL, DEEP = 285, 142, 12
# how big people are on it. He mustn't hide whoever he stands in front of
BIG = 1.12
# how far to the side somebody can run, how fast he does, and how fast he gets there
EDGE, QUICK, STARTS = 12, 10.5, 80
# he throws himself this far to the side in so many seconds, slides on, and then he needs a moment to get up
FAR, AIR, SLIDES, UP = 2.6, 0.2, 0.16, 0.34
# the color of everybody close to us and far away, first with the sun behind them and then when it's almost gone
DAY = ((255, 236, 206), (214, 160, 112))
LATE = ((232, 170, 158), (150, 84, 84))

LONG = ["1", "3", "5", "7", "stand"]
pictures("practice_long.png", 108, 216, ["%s-long-%s" % (who, step) for who in OURS for step in LONG], whole=True)
pictures("practice_bare.png", 60, 98, ["%s-bare-%s" % (who, what) for who in OURS for what in RUN + ["stand", "cheer"]], whole=True)
pictures("practice_dive.png", 92, 58, ["practice-dive-%d" % i for i in range(1, 5)], whole=True)
pictures("practice_deer.png", 128, 116, ["practice-deer-%d" % i for i in range(1, 5)], whole=True)


class Lawn:
    """A place on it is (side, up) in yards. side counts from the middle, and up is how far it is from the row where he stands."""
    light = 320

    def __init__(self):
        self.up = 0
        # 0 is the afternoon, and 1 is when the sun is almost gone
        self.late = 0
        # the colors it has worked out already
        self.known = {}

    def size(self, up):
        """How big somebody looks there. Whoever has run past him doesn't get any bigger, she only leaves at the bottom."""
        return DEEP / (DEEP + up) if up > 0 else 1 - up * 0.04

    def spot(self, side, up):
        size = self.size(up)
        return 320 + side * YARD * size, HILL + (FEET - HILL) * size if up > 0 else FEET - up * 32

    def put(self, actor, side, up, big=1):
        size = self.size(up)
        actor.x, actor.y = self.spot(side, up)
        actor.scale = size * big
        return size

    def color(self, up):
        """What color the light gives somebody there."""
        far, late = clamp(int((up - 0.5) / 5), 0, 5), int(self.late * 6 + 0.5)
        if (far, late) in self.known:
            return self.known[(far, late)]
        key, far, late = (far, late), far / 5, late / 6
        near = [a + (b - a) * late for a, b in zip(DAY[0], LATE[0])]
        away = [a + (b - a) * late for a, b in zip(DAY[1], LATE[1])]
        self.known[key] = "#%02x%02x%02x" % tuple(int(a + (b - a) * far) for a, b in zip(near, away))
        return self.known[key]

    @property
    def air(self):
        return self.color(0)


class Mate(Player):
    """A girl from the team. The sun is behind her, so her long shadow comes down the lawn to where she's going to be."""

    def __init__(self, name, side=0, up=0):
        Actor.__init__(self, name + "-stand", 0, 0, alpha=0, shadow=False)
        self.name, self.side, self.up = name, side, up
        # they take turns with looking where the others are
        self.n = OURS.index(name)
        self.shade = Actor(name + "-long-stand", layer="floor", joint="top", shadow=False, alpha=0)
        self.steps, self.last = side * 3.1 % 8, None
        # what she does, how fast she comes, how much she's ahead of the others for a moment, and how she leans
        self.does, self.fast, self.ahead, self.leans = "waits", 0, 0, 0
        # where she's going, and when it's None she only runs straight on
        self.to = None
        self.bare = False
        # the ones in front are in row 1
        self.shown = self.row = 0
        # what light she's in, and True once she stands where she belongs
        self.light, self.there = None, False
        # for everything she does the picture of her, the one without flags and the one of her shadow
        self.pictures = {}
        for what in RUN + ["stand", "cheer"]:
            shade = name + "-long-" + (LONG[(int(what[-1]) - 1) // 2] if what in RUN else "stand")
            self.pictures[what] = name + "-" + what, name + "-bare-" + what, shade
        self.foot = None

    @property
    def far(self):
        return self.up + self.ahead

    def looks(self, what, flip=False):
        own, bare, shade = self.pictures[what]
        self.picture, self.flip, self.shade.picture = bare if self.bare else own, flip, shade
        self.foot = None

    def runs(self, dt, fast=1):
        """The next picture of her run, when it's time for it."""
        self.steps = (self.steps + STEPS * fast * dt) % 8
        foot = int(self.steps)
        if foot != self.foot:
            self.looks(RUN[foot])
            self.foot = foot

    def goes(self, dt, pace):
        """One step of the way to where she's going. True once she's there."""
        a, b = self.to[0] - self.side, self.to[1] - self.up
        far = math.sqrt(a * a + b * b)
        if far <= pace * dt:
            self.side, self.up = self.to
            return True
        self.side += a / far * pace * dt
        self.up += b / far * pace * dt
        return False

    def placed(self, lawn, dt):
        """Puts her and her shadow on the lawn. It happens seven times in every step, so it only does what has to be done."""
        far = self.up + self.ahead
        if far > 0:
            size = DEEP / (DEEP + far)
            y = HILL + (FEET - HILL) * size
        else:
            size, y = 1 - far * 0.04, FEET - far * 32
        x = 320 + self.side * YARD * size
        self.x, self.y, self.scale = x, y, size * BIG
        light = (int(far / 5), int(lawn.late * 6))
        if light != self.light:
            # whoever waits stands in the shadow of the trees
            self.light, self.tint = light, "#93a08c" if self.does == "watches" and not lawn.late else lawn.color(far)
        if self.leans or self.angle:
            self.angle += (self.leans - self.angle) * min(1, dt * 22)
            if abs(self.angle) < 0.3 and not self.leans:
                self.angle = 0
        # they come out from between the trees
        if self.shown < 1:
            self.shown = min(1, self.shown + dt * 4)
            self.alpha = self.shown
        shade = self.shade
        shade.x, shade.y, shade.scale, shade.alpha = x, y - 1, size * BIG, self.shown * (1 - 0.25 * lawn.late)
        shade.angle = -math.degrees(math.atan2(x - lawn.light, y - HILL + 8))


class Defender(Runner):
    """Thor without the ball. He runs to the side, and with a jump he gets a flag that's a bit too far away."""

    def __init__(self, field):
        Runner.__init__(self, field)
        self.ball.alpha = 0
        # how he looks when he isn't on his feet
        self.body = Actor("practice-dive-1", shadow=False, alpha=0)
        self.pose = None
        # how many yards he is up the lawn, how long ago he jumped, which way, and how high he is
        self.deep, self.jumped, self.way, self.high = 0, None, 0, 0
        # how long he's glad about a flag, and how much longer he needs to get up because he jumped for nothing
        self.glad = self.tired = 0
        self.skids = self.other = False
        self.puts()

    @property
    def grabs(self):
        """True while his paws are out."""
        return self.jumped is not None and self.jumped < AIR + 0.1

    @property
    def free(self):
        return self.jumped is None

    def jumps(self, way):
        """He goes for a flag, to the left, to the right or straight ahead."""
        self.jumped, self.way, self.rush, self.glad = 0, way, 0, 0
        self.tired = min(2.1, self.tired + 0.55)

    def moves(self, dt, across):
        """One step. across goes from -1 for left to 1 for right."""
        self.age += dt
        self.glad = max(0, self.glad - dt)
        self.tired = max(0, self.tired - 0.12 * dt)
        self.skids = False
        if self.jumped is None:
            if self.glad and abs(across) > 0.4:
                self.glad = 0
            was = self.rush
            self.rush += clamp(across * QUICK - self.rush, -STARTS * dt, STARTS * dt)
            self.skids = abs(across) > 0.5 and was * across < -4
            side = clamp(self.side + self.rush * dt, -EDGE - 1, EDGE + 1)
        else:
            self.jumped += dt
            speed = FAR / AIR if self.jumped < AIR else 4 if self.jumped < AIR + SLIDES else 0
            side = clamp(self.side + self.way * speed * dt, -EDGE - 1, EDGE + 1)
            self.high = 13 * math.sin(clamp(self.jumped / AIR, 0, 1) * math.pi)
            if self.jumped > (AIR + SLIDES + UP if self.way else AIR + UP) + max(0, self.tired - 0.55):
                self.jumped = None
                self.high = 0
        self.runs = abs(side - self.side) > 0.4 * dt
        self.side = side
        self.puts()
        # one flag in this step and the other one in the next
        self.other = not self.other
        flag = self.flags[self.other]
        flag.hangs(2 * dt, self.rush / 11, 0.5 if self.jumped is not None else 0)

    def puts(self):
        """Puts him where he is on the lawn, on his feet or on his belly."""
        size = self.field.put(self, self.side, self.deep, BIG)
        self.z = self.high
        self.tint = self.field.air
        steps = math.cos(self.age * 40) * 0.8 if self.runs else 0
        self.x += steps
        pose = None
        if self.jumped is not None and self.way:
            pose = "practice-dive-1" if self.jumped < 0.05 else "practice-dive-2" if self.jumped < AIR + SLIDES + UP * 0.6 + max(0, self.tired - 0.55) else "practice-dive-1"
        elif self.glad and abs(self.rush) < 2:
            pose = "practice_cheers"
        if pose != self.pose:
            self.pose = pose
            for flag in self.flags:
                if flag.hung:
                    flag.on = self.body if pose else self
                    # his belt is behind his middle when he lies there, and lower
                    flag.out, flag.up = (13, 18) if not pose or pose == "practice_cheers" else ((17, 14) if flag.side == -self.way else (-9, 14))
        self.alpha = 0 if pose else 1
        self.face = "north-west" if self.rush < -4 else "north-east" if self.rush > 4 else "north"
        body = self.body
        body.alpha = 1 if pose else 0
        body.x, body.y, body.z, body.scale, body.tint = self.x, self.y, self.z, self.scale, self.tint
        if pose:
            body.picture, body.flip = pose, self.way < 0 and pose != "practice_cheers"
        belt = self.belt
        belt.x, belt.y, belt.z, belt.scale, belt.alpha = self.x, self.y + 0.2, self.z + 15 * self.scale, self.scale, self.alpha
        self.shade.under(body if pose else self, self.field.light)
        if not pose:
            self.shade.face = self.face


class Rope:
    """Between two trees hangs a rope, and every flag he gets goes over it. The wind plays with them."""

    def __init__(self, places):
        self.places, self.cloths, self.age, self.turn = places, [], 0, 0

    def spot(self, n):
        return self.places[min(n, len(self.places) - 1)]

    def hangs(self, tint):
        x, y = self.spot(len(self.cloths))
        self.cloths.append(Actor("flag52", x, y, joint=(26, 22), shadow=False, scale=0.95, layer="floor", tint=tint))

    def moves(self, dt):
        self.age += dt
        self.turn = (self.turn + 1) % 4
        # a quarter of them in every step is enough
        for i in range(self.turn, len(self.cloths), 4):
            cloth = self.cloths[i]
            blows = 14 + 16 * math.sin(self.age * 1.3 - i * 0.35) + 9 * math.sin(self.age * 4.1 + i)
            turn, bend = clamp(round(blows / 15), -10, 10), clamp(round(math.sin(self.age * 5 - i * 0.6) * 1.4), -2, 2)
            cloth.picture = "flag%d" % ((bend + 2) * 21 + turn + 10)
