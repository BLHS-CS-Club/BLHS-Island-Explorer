"""Year 3. It's April, a storm is coming, and they hit everything at the center field fence. Thor takes the balls back until the fence gives up.
After that it's our turn to bat, and he's still on the wrong side of it."""
import math
import random

from minigame import Actor, KeyPlate, Words, clamp, people, pictures

from plate import Field, mix, shade

GROUND, RAIL = 250, 144                                # where his feet are, and the top of the fence
LEFT, RIGHT = 36, 604                                  # as far as he can run
RUN, PULL = 250, 1080                                  # how fast he runs, and how hard the ground pulls
JUMP, KICK = 376, 362                                  # how hard he jumps, and how hard he kicks off the boards
HANG, HANGS_AT = 1.2, 27                               # so long he can hold on to the rail, and how high his feet are then
STEPS = 92                                             # so far he goes by himself when he let go too early or too late
NEAR = 26                                              # a ball this close to his glove is his
SPARE = 4                                              # so often he can jump for one ball, and after that he waits for the next
DEEP = 4.5                                             # how much bigger a ball is when it flies past us
GAPS, HOLE = (262, 446), 520                           # where the two loose boards are, and where he goes through
LIES = 58                                              # how his legs hang out of the hole
PUDDLES = ((88, 26), (178, 18), (258, 20), (446, 30))  # where they are in the painting, and how far they go
VISITORS, OURS, ANSWERS = 2, (0, 2, 4, 6, 7), 7                    # what's on the board when he comes in, and what we have before each inning

# where the glove is, counted from his feet, in every picture of him that has one
POSES = "stand run0 run1 run2 run3 run4 run5 run6 run7 up over kick hang slide0 slide1 slide2 slide3 throw1 throw2 throw3 throw4 throw5".split()
GLOVE = {"stand": (17, -24), "up": (12, -84), "over": (21, -74), "kick": (38, -52), "hang": (21, -80), "slide": (46, -12)}
pictures("cf_thor.png", 116, 104, " ".join("cf%d_%s" % (mud, name) for mud in range(4) for name in POSES), whole=True)
for n in "12":
    pictures("cf_boat_%s.png" % n, 148, 65, "cf_boat_" + n, whole=True)
    pictures("cf_boat_%s_front.png" % n, 148, 65, "cf_boat_%s_front" % n, whole=True)
pictures("cf_net.png", 100, 100, "cf_net", whole=True)
pictures("cf_mates.png", 92, 112, " ".join("mate%d_%s" % (n, way) for way in ("down", "up") for n in range(4)), whole=True)
pictures("cf_rival.png", 64, 84, "rival0 rival1 rival2 rival3 rival4 rival5 rival6 rival7 rival8", whole=True)
pictures("cf_legs.png", 48, 36, "legs0 legs1 legs2", whole=True)
pictures("cf_splints.png", 26, 26, "splint0 splint1 splint2 splint3 splint4 splint5")
pictures("april_shore.png", 688, 81, "shore0 shore1 shore2 shore3", whole=True)
pictures("cf_cards.png", 20, 20, " ".join("card%d" % n for n in range(10)), whole=True)
people("fisherman sister boy-gray-jersey")

# what they hit in each inning: how high it is at the fence, how many seconds it flies, and how much of that time he has to run for it
UNDER, LOW, OVER, HIGH = 72, 12, 132, 182
INNINGS = [
    ("Catch it at the fence", [(UNDER, 2.5, .35), (LOW, 2.3, .6), (UNDER, 2.2, .7), (LOW, 2.1, .85)]),
    ("They hit it over the fence now. Jump!", [(OVER, 3, .4), (OVER, 2.5, .55), (HIGH, 3, .4), (HIGH, 2.6, .55), (OVER, 2.0, .75)]),
    ("The nets want it too. Be faster!", [(OVER, 2.2, .6), (HIGH, 2.2, .7), (LOW, 2.0, .85), (HIGH, 2.1, .7), (OVER, 1.9, .8)]),
    ("The wind moves the ball. Run after it!", [(OVER, 2.1, .6), (HIGH, 2.1, .7), (LOW, 1.9, .85), (HIGH, 2.0, .75), (OVER, 1.9, .9)]),
]


def apart(x, y):
    return math.sqrt(x * x + y * y)


class Fly:
    """One ball from the bat to the fence. It comes from behind us, so it's big at first and gets small."""

    def __init__(self, to, high, seconds, start=320, picture="baseball"):
        self.to, self.high, self.seconds, self.start = to, high, seconds, start
        self.arc = 74 if high > 60 else 34
        self.time, self.bend, self.state = 0, 0, "flies"
        self.x = self.up = 0
        self.ball = Actor(picture, start, 340, shadow=False)
        self.tail = [Actor(picture, start, 340, shadow=False, alpha=0) for _ in range(3)]
        self.shade = shade(start, 340, 60)
        self.been = []
        self.place()

    @property
    def left(self):
        """In how many seconds it's at the fence."""
        return self.seconds - self.time

    def place(self):
        f = min(1, self.time / self.seconds)
        d = 1 + (DEEP - 1) * f
        way, size = f * DEEP / d, DEEP / d
        ground = mix(350, GROUND + 3, way)
        self.x = mix(self.start, self.to, way) + self.bend * max(0, (f - .5) / .5) ** 2
        self.up = mix(40, self.high, f) + 4 * self.arc * f * (1 - f)
        self.show(ground, self.up * size, min(1.7, size * .46))
        self.shade.x, self.shade.y, self.shade.scale = self.x, ground, size * .34
        self.shade.alpha = clamp(f * 3, 0, .8)

    def show(self, line, z, size):
        """line is which row it lies on, so it's in front of him or behind the fence."""
        b = self.ball
        b.x, b.y, b.z, b.scale = self.x, line, max(0, z - 14 * size), size
        b.angle = self.time * 620
        self.been = (self.been + [(b.x, b.y, b.z, size)])[-10:]
        for n, one in enumerate(self.tail):
            if len(self.been) > 3 * n + 3:
                one.x, one.y, one.z, one.scale = self.been[-3 * n - 4]
                one.scale *= .86 - .14 * n
                one.alpha = .34 - .1 * n

    @property
    def y(self):
        """How far down the screen it is right now."""
        return self.ball.y - self.ball.z - 14 * self.ball.scale

    def stops(self, seen):
        """Nothing flies behind it any more. In the lake you don't see the ball either."""
        for one in self.tail:
            one.alpha = 0
        if not seen:
            self.ball.alpha = self.shade.alpha = 0

    def remove(self):
        for one in self.tail + [self.ball, self.shade]:
            one.remove()


class Boat:
    """A rowboat behind the fence, and somebody in it who wants a ball too."""

    def __init__(self, n, who, x, speed, back=0):
        self.x = self.to = x
        self.line = 160 - back                         # the old man is a bit further out, so they never bump into each other
        self.speed, self.drift, self.time = speed, 0, n * 1.7
        self.back = Actor("cf_boat_%d" % n, x, self.line, shadow=False)
        self.who = Actor(who, x, self.line + 1, shadow=False)
        self.net = Actor("cf_net", x, self.line + 1.4, shadow=False, joint="bottom")
        self.front = Actor("cf_boat_%d_front" % n, x, self.line + 2, shadow=False)
        self.up = self.wants_up = 0                    # 0 is put away, 1 is right over the rail
        self.high = 118                                # where the middle of the net should be then
        self.ball = None
        self.hop = 0
        self.seat, self.arm = -10, 38                  # where they sit in the boat, and where the net is

    def step(self, dt):
        self.time += dt
        want = clamp((self.to - self.x) * 3, -self.speed, self.speed)
        self.drift += clamp(want - self.drift, -500 * dt, 500 * dt)
        self.x += self.drift * dt
        self.up += clamp(self.wants_up - self.up, -4 * dt, 4 * dt)
        self.place()

    def place(self):
        rocks = 1.6 * math.sin(self.time * 2.1)
        self.back.x = self.front.x = self.x
        self.back.z = self.front.z = rocks + self.hop * .25
        self.back.angle = self.front.angle = clamp(self.drift / 60, -3, 3)
        self.who.x, self.who.z = self.x + self.seat, 18 + rocks + self.hop * .4
        # the middle of the net is 71 over the end of its handle and 16 to the right of it
        x, y = self.middle()
        self.net.x, self.net.z = x - 16, self.net.y - y - 71 + rocks
        self.net.angle = (1 - self.up) * 46 + 4 * math.sin(self.time * 3)
        if self.ball:
            self.ball.x, self.ball.y, self.ball.z = x, self.line + 1.6, self.line - y - 2

    def middle(self):
        """Where the middle of the net is on the screen."""
        return self.x + self.arm, mix(150, self.high, self.up) - self.hop


class Outfield(Field):
    title = "Not Over My Fence"
    how = "You play center field. Catch 8 balls to win a star. When you're in the air, jump again off the boards."
    controls = [("arrows", "run"), ("mouse", "run"), ("space", "jump"), ("click", "jump")]
    goals = (8, 15, 22)
    first_star = (6, 6, 6)                             # with less than that you'd win it by hitting all keys
    scene = "april"
    sounds_like = "stadium"
    school = "In April 2026 they won 12 to 2, and the last hit was a home run over center field."

    def start(self):
        self.storm = Actor("april_storm", 725, 168, layer="floor", shadow=False)
        self.storm_to = 675
        self.lake = Actor("shore0", 320, 150, layer="floor", shadow=False)
        self.tree = Actor("april_tree", 64, 152, shadow=False)
        self.fence = Actor("april_fence", 320, 243, shadow=False)
        Actor("cf_score", 170, 236, z=1, shadow=False).y = 243.2
        self.runs = {"visitors": self.two_cards(202), "home": self.two_cards(228)}
        self.visitors, self.home = VISITORS, 0
        self.shows("visitors", VISITORS)
        self.shows("home", 0)
        self.thor = Actor("cf0_stand", 320, GROUND, shadow=False)
        self.under = shade(320, GROUND, 46)
        self.halo = [Actor(None, 320, GROUND - 26, shines=0, shadow=False) for _ in (0, 1)]        # in the storm he'd be dark in front of a dark fence
        self.ring = Actor("ring", 0, 0, layer="floor", shadow=False, alpha=0)
        # the ring in the air has a dark edge on both sides, or nobody sees it on the yellow sky and the snow
        self.edges = [Actor("round", 0, 0, layer="air", shadow=False, alpha=0, tint="#101830") for _ in (0, 1)]
        self.mark = Actor("round", 0, 0, layer="air", shadow=False, alpha=0)
        self.tip = KeyPlate("space", "Jump", self.thor, y=22)     # lower, because his pictures have empty space on top
        self.tip.show()
        self.reason, self.told = Words("", 0, 0, size=2, plate=True, layer="air", alpha=0), 0
        self.lost = min(2, self.lost_rounds)           # after a lost round the balls fly longer, and the rings stay
        self.leaps, self.jumped, self.knows_it = 0, None, {"Jump": 0, "Again": 0}
        self.got = Actor("baseball", 0, 0, shadow=False, alpha=0, scale=.5)      # the ball in his glove
        self.boats = [Boat(1, "fisherman", 150, 150, 7), Boat(2, "sister", 396, 170)]
        self.mates = [Actor("mate%d_down" % n, x, 352, shadow=False) for n, x in enumerate((38, 140, 520, 606))]
        self.birds = [Actor("sparrow", x, 243.6, z=243.6 - RAIL - 1, shadow=False) for x in (268, 292, 566)]
        for one in self.birds:
            one.away, one.beat = 0, random.uniform(0, 3)
        self.lamps = [Actor("lantern-orange", x, 243.5, z=62, shadow=False, swings=4, shines=74) for x in (34, 330, 604)]
        self.gull = Actor("cf_gull_0", -60, 96, layer="floor", shadow=False)
        self.rain = [Actor("cf_rain", 320, 300 + 360 * n, layer="air", shadow=False, alpha=0) for n in (0, -1)]
        self.pours, self.prints = 0, []
        self.petals = [self.petal(random.uniform(0, 640), random.uniform(20, 280)) for _ in range(12)]
        self.ball = self.yellow = self.nets = None
        self.part = "fence"
        self.blows = 0                                 # where the wind is going to be in a moment
        self.vx = self.vz = self.z = 0
        self.mud, self.face, self.way = 0, 1, 0
        self.kicked = self.hung = self.sliding = self.early = self.posing = 0
        self.pose = "stand"
        self.target = None                             # where the mouse wants him
        self.wind, self.missed, self.wet = 0, 0, None
        self.inning, self.rings, self.now_do = 0, True, INNINGS[0][0]
        self.shown = None                              # the balls of the start sign, when this is the start sign
        self.rows_to = None                            # where she rows by herself, when it's over
        for one in self.boats:
            one.place()                                # everybody sits right before anything moves
        self.free = True                               # False while the story moves him

    def petal(self, x, y):
        one = Actor("petal", x, 298, z=298 - y, shadow=False, layer="air", scale=random.choice((.45, .55, .7)))
        one.beat = random.uniform(0, 6)
        return one

    def weather(self, dt):
        """The petals show where the wind goes. It never jumps, it turns."""
        self.wind += clamp(self.blows - self.wind, -1.6 * dt, 1.6 * dt)
        self.storm.x += clamp(self.storm_to - self.storm.x, -26 * dt, 26 * dt)
        self.lake.picture = "shore%d" % (int(self.time * 4) % 4)
        self.tree.angle = (.5 + abs(self.wind) * .8) * math.sin(self.time * (.8 + abs(self.wind))) + self.wind * .8
        self.birds_do(dt)
        for one in self.rain:
            one.alpha += clamp(self.pours - one.alpha, -dt, dt)
            one.y += 620 * dt
            if one.y > 680:
                one.y -= 720
        g = self.gull                                  # in a storm it flies as fast as it can, and backwards
        g.x += (46 - 74 * self.wind) * dt
        g.z = 6 * math.sin(self.time * 1.7)
        g.picture = "cf_gull_%d" % (int(self.time * (3 + 6 * abs(self.wind))) % 2)
        if g.x > 700 or g.x < -80:
            g.x = -70 if g.x > 700 else 690
        for one in self.petals:
            one.beat += dt * (2 + 4 * abs(self.wind))
            one.x += (16 + 330 * self.wind + 18 * math.sin(one.beat)) * dt
            one.z -= (20 + 14 * math.cos(one.beat * .7)) * dt
            one.angle = 60 * math.sin(one.beat)
            if one.z < 0 or not -20 < one.x < 660:
                side = -14 if self.wind > .2 else 654 if self.wind < -.2 else random.uniform(-10, 650)
                one.x, one.z = side, random.uniform(60, 290) if abs(self.wind) > .2 else 300

    def two_cards(self, y):
        """Where the numbers of one team hang."""
        return [Actor("card0", x, 243.4, z=243.4 - y, shadow=False, alpha=0) for x in (192, 215)]

    def shows(self, who, n):
        tens, ones = self.runs[who]
        ones.picture, ones.alpha = "card%d" % (n % 10), 1
        tens.picture, tens.alpha = "card%d" % (n // 10), 1 if n > 9 else 0
        ones.x = 215 if n > 9 else 204

    def birds_do(self, dt):
        """They sit on the rail and peck, until he comes flying up right next to them."""
        for n, one in enumerate(self.birds):
            one.beat += dt
            if one.away > 0:
                one.away -= dt
                one.x += (150 if n % 2 else -150) * dt
                one.z += 120 * dt
                one.picture = "sparrow" if int(one.beat * 14) % 2 else "sparrow-peck"
                if one.away <= 0:
                    one.x, one.z = random.uniform(250, 580), 243.6 - RAIL - 1
                    one.alpha = 1 if self.part == "fence" and not self.pours else 0
                elif one.z > 280:
                    one.alpha = 0
            else:
                one.picture = "sparrow-peck" if one.beat % 2.6 > 2.2 else "sparrow"
                if one.alpha and (abs(self.thor.x - one.x) < 74 and self.z > 16 or self.pours):
                    one.away = 5 + n
                    self.sound("flock")

    # ---- his hands

    def press(self, key):
        if key in ("space", "up"):
            self.leap()

    def click(self, x, y, thing):
        self.target = x
        self.leap()

    def leap(self):
        """The first one is a jump, and the second one kicks off the boards."""
        if not self.free:
            return
        self.leaps += 1
        if self.leaps > SPARE:                         # whoever only hits the key gets nothing for it
            if self.leaps == SPARE + 1:
                self.why("Too many jumps. Wait for the ring")
            return
        b = self.ball
        if b and b.state == "flies":
            self.jumped = b.left
        if self.part == "boat":
            if self.raft.hop <= 0:
                self.hop_v = 300
                self.raft.hop = .1
                self.sound("whoosh")
            return
        if self.z <= 0 and not self.sliding:
            self.vz, self.kicked, self.hung = JUMP, 0, HANG
            self.z = 1
            self.sound("whoosh")
            self.burst("dust", (self.thor.x, GROUND), 5)
        elif self.z > 14 and not self.kicked:
            self.vz, self.kicked, self.hung = KICK, .22, 0
            self.sound("hurdle")
            if self.mud:                               # his feet aren't clean any more
                self.prints.append(Actor("cf_paw", self.thor.x + random.uniform(-8, 8), 243.12, z=self.z + 4, shadow=False, angle=random.uniform(-25, 25)))
                if len(self.prints) > 12:
                    self.prints.pop(0).remove()
            self.burst("dust", (self.thor.x, GROUND - self.z), 7)
            self.shake(3, .15)
        else:
            self.early = .14                           # he meant the next one

    def holds(self):
        return self.held("space") or self.held("up") or self.mouse_down

    def wants(self):
        """-1, 0 or 1, from the keys or from the mouse, whichever he used last."""
        if self.arrows[0]:
            self.target = None
            return self.arrows[0]
        if self.mouse_moved and self.mouse:
            self.target = self.mouse[0]
        if self.target is None:
            return 0
        return clamp((self.target - self.thor.x) / 22, -1, 1)

    def lines_up(self, want):
        """When he lets go close to where it comes down, he takes the last few steps by himself."""
        b = self.ball
        if abs(want) > .4 or not b or b.state != "flies" or b.left > 1.8 + .3 * self.lost:
            return want
        off = b.to + b.bend - 10 * self.face - self.thor.x
        if b.high < 40:                                # for a low one he stops a bit away from it, and slides
            off -= 54 if off > 0 else -54
            if abs(off) < 54:
                return 0 if abs(off) < 30 else clamp(off / 20, -.9, .9)
        return clamp(off / 20, -.9, .9) if abs(off) < STEPS + 20 * self.lost else want

    # ---- how he moves

    def step(self, dt):
        t = self.thor
        want = self.lines_up(self.wants()) if self.free else self.way
        self.early = max(0, self.early - dt)
        self.posing = max(0, self.posing - dt)
        if self.sliding > 0:
            self.sliding -= dt
            self.vx *= 1 - 3.2 * dt
            if self.sliding <= 0:
                self.sliding = 0
                self.vx *= .4
        elif self.hangs(dt):
            self.vx = want * 90
        else:
            quick = 2300 if self.z <= 0 else 1300
            self.vx += clamp(want * RUN - self.vx, -quick * dt, quick * dt)
        if abs(want) > .1 and not self.sliding:
            self.face = 1 if want > 0 else -1
        t.x = clamp(t.x + (self.vx + (self.wind * 30 if self.z > 0 else 0)) * dt, LEFT, RIGHT)
        if self.z > 0 and self.pose != "hang":
            self.z += self.vz * dt
            self.vz -= PULL * dt
            if self.z <= 0:
                self.lands()
        for n, (x, wide) in enumerate(PUDDLES):        # he runs right through them
            if self.z <= 0 and abs(t.x - x) < wide and abs(self.vx) > 120 and self.wet != n:
                self.wet = n
                self.sound("plop")
                self.burst("drops", (t.x, GROUND + 4), 7)
            elif self.wet == n and abs(t.x - x) > wide + 20:
                self.wet = None
        if self.kicked > .01:
            self.kicked = max(.01, self.kicked - dt)
        self.looks()

    def hangs(self, dt):
        """When he keeps it pressed up there, he holds on to the rail and waits."""
        if self.pose == "hang":
            self.hung -= dt
            if self.holds() and self.hung > 0:
                return True
            self.hung, self.vz, self.pose = 0, 0, "up"
        elif self.z >= HANGS_AT and self.vz < 60 and self.hung > 0 and self.holds() and not self.kicked:
            self.pose, self.z, self.vz = "hang", HANGS_AT, 0
            self.sound("board")
            return True
        return False

    def lands(self):
        self.z = self.vz = self.kicked = 0
        self.burst("dust", (self.thor.x, GROUND), 6)
        self.sound("fall_grass")
        if self.early:
            self.leap()

    def looks(self):
        """Which picture of him it is right now."""
        t = self.thor
        if self.pose != "hang":
            b = self.ball
            if self.sliding:
                self.pose = "slide%d" % (0 if self.sliding > .5 else 1 + int(self.sliding * 12) % 3)
            elif self.z > 0:
                self.pose = "kick" if self.kicked > .01 else "over" if self.vz < 120 else "up"
            elif self.posing or (b and b.state == "flies" and 50 < b.high < 100 and b.left < .4 and abs(b.x - t.x) < 44):
                self.pose = "over"
            elif abs(self.vx) > 24:
                self.pose = "run%d" % (int(t.x / 115 * 8) % 8)
            else:
                self.pose = "stand"
        t.picture = "cf%d_%s" % (self.mud, self.pose)
        t.flip = self.face < 0
        t.z = max(0, self.z)
        t.angle = clamp(self.vx / RUN, -1, 1) * (7 if self.z > 0 and self.pose != "hang" else 0)
        self.under.x, self.under.alpha = t.x, clamp(1 - self.z / 160, .25, 1)
        for one, wide in zip(self.halo, (62, 40)):
            one.x, one.z, one.shines = t.x, self.z, wide if self.darkness > .1 else 0
        gx, gy = self.hand()
        self.got.x, self.got.y, self.got.z = gx, t.y + 1, t.y + 1 - gy - 7

    def hand(self):
        """Where his glove is on the screen."""
        dx, dy = GLOVE.get("slide" if self.pose[:5] == "slide" else self.pose, (17, -26))
        return self.thor.x + dx * self.face, GROUND - self.z + dy

    # ---- the ball

    def update(self, dt):
        self.weather(dt)
        for one in self.boats:
            one.step(dt)
            b = self.ball
            far = b.x - one.x if b and b.state in ("flies", "over") else 0
            one.who.face = "south-east" if far > 60 else "south-west" if far < -60 else "south"
        if self.part == "fence":
            self.step(dt)
        elif self.part == "boat":
            self.row(dt)
        self.fly_yellow(dt)
        self.hints()
        b = self.ball
        if not b:
            return
        b.time += dt
        if b.state == "flies":
            b.place()
            self.show_where(b)
            if self.part == "boat":
                self.scoop(b)
            else:
                self.reach(b)
            if b.state == "flies" and self.nets and b.left < -.06 and b.high > 110:
                self.netted(b, self.nets)
            if b.state == "flies" and b.left < -.12:
                self.gone(b)
        elif b.state == "over":
            late = -b.left
            b.show(RAIL + 10, max(0, b.high - 98 + 60 * late - 420 * late * late), .46 - .12 * late)
            b.shade.alpha = 0
            if late > .1 and b.ball.z <= 1:
                b.state = "done"
                b.stops(False)
                self.splash(b)
        elif b.state == "falls":
            late = clamp((-b.left - .12) / .4, 0, 1)
            b.x += b.bounce * dt
            b.show(GROUND + 4 + 14 * late, max(0, b.high * (1 - late * late)), .48)
            if late >= 1:
                b.state = "done"
                b.stops(True)

    def show_where(self, b):
        """In the first two innings a ring closes where it comes down. After that there's only the shadow, until he misses one."""
        k = clamp(b.left / b.seconds, 0, 1)
        shown = clamp((1 - k) * 5, 0, 1) if self.rings or self.lost or self.missed else 0
        to = b.to + b.bend
        self.ring.x, self.ring.y = to, GROUND + 14
        self.ring.alpha = shown * .9 if self.part == "fence" else 0      # behind the fence there's no ground
        self.ring.scale = 1 + .8 * k
        self.mark.x, self.mark.y, self.mark.scale = to, GROUND - b.high + 22 * (.55 + 1.5 * k), .55 + 1.5 * k
        self.mark.alpha = shown * (.75 + .25 * (1 - k)) if b.high > 60 else 0
        for one, size in zip(self.edges, (.09, -.09)):
            one.scale, one.alpha = self.mark.scale + size, self.mark.alpha
            one.x, one.y = to, self.mark.y + 22 * size

    def hints(self):
        """The key over his head when it's time to jump, until he can do it, and again when he missed one."""
        if self.time > self.told:
            self.reason.alpha = 0
        b = self.ball
        need = self.needs(b) if b and b.state == "flies" and self.free and not self.shown else None
        if not need or self.leaps >= SPARE or not self.missed and not self.lost and self.knows_it[need] > 1:
            return self.tip.show()
        boat = self.part == "boat"
        now = b.left < (.42 if boat else .62 if need == "Again" else .8 if b.high > 150 else .58)
        self.tip.show("click" if self.target is not None else "space", need, now)
        self.tip.alpha = max(0.9, self.tip.alpha)      # the boards and the boats are right behind it

    def needs(self, b):
        """The word for what he has to do for this ball right now."""
        if b.left > 1.5 or b.high < 110:
            return None
        if self.part == "boat":
            return "Jump" if b.high > 160 and self.raft.hop <= 0 and abs(b.to - self.raft.middle()[0]) < 60 else None
        if abs(b.to + b.bend - self.thor.x) > 70:
            return None
        if self.z <= 0:
            return "Jump"
        return "Again" if b.high > 150 and not self.kicked else None

    def why(self, text, seconds=1.3):
        """What was off, right under him. Up there the two in the boats talk."""
        wide = len(text) * 4.5 + 14
        self.reason.text, self.reason.alpha = text, 1
        self.reason.x, self.reason.y = clamp(self.thor.x, wide, 640 - wide), 172 if self.part == "boat" else 274
        self.told = self.time + seconds

    def missed_by(self, b):
        """Why he doesn't have it, in two or three words."""
        boat = self.part == "boat"
        off = b.x - (self.raft.middle()[0] if boat else self.thor.x)
        if abs(off) > 44:
            return "Too far left" if off > 0 else "Too far right"
        if b.high < 110 or boat and b.high < 160:
            return "Just missed it"
        if self.jumped is None:
            return "You have to jump for that one"
        if not boat and b.high > 150 and not self.kicked and self.leaps < 2:
            return "Jump twice for a high one"
        return "You jumped too early" if self.jumped > (.5 if boat else 1 if b.high > 150 else .66) else "You jumped too late"

    def reach(self, b):
        """Is it in his glove? The low ones he slides for by himself."""
        t = self.thor
        if b.high < 40 and self.z <= 0 and not self.sliding and .04 < b.left < .34 and 14 < abs(b.x - t.x) < 96 and self.free:
            self.face = 1 if b.x > t.x else -1
            self.vx = (b.x - t.x - 46 * self.face) / max(.1, b.left) * 1.25
            self.sliding = .62
            self.sound("cloth")
            self.burst("dust", (t.x, GROUND), 8)
        if abs(b.left) > .12:
            return
        gx, gy = self.hand()
        near = NEAR + max(6 if self.missed > 1 else 0, 4 * self.lost) + (10 if b.high < 100 else 0)
        if apart((b.x - gx) * .8, b.y - gy) < near or apart((b.x - t.x) * .8, b.y - (GROUND - self.z - 66)) < near - 4:
            self.caught(b)

    def caught(self, b):
        b.state = "done"
        self.missed = 0
        if b.high > 110:
            self.knows_it["Jump"] += 1
            self.knows_it["Again"] += b.high > 150
        self.score += 1
        self.sound("glove")
        self.freeze(.07 if b.high > 100 else .04)
        self.got.alpha = 1
        self.posing = .25
        gx, gy = self.hand()
        self.burst("sparks", (gx, gy), 8)
        self.float("Out!", (gx, max(60, min(gy - 24, GROUND - self.z - 74))), "good")      # over his head and not on his face
        if self.sliding and self.mud < 3:
            self.mud += 1
        self.show_job()

    def gone(self, b):
        """Nobody has it."""
        self.why(self.missed_by(b))
        self.missed += 1
        if b.high > 110:
            b.state = "over"
        else:
            b.state = "falls"
            b.bounce = random.choice((-1, 1)) * 60
            self.sound("board")

    def splash(self, b):
        self.sound("plop")
        self.burst("drops", (b.x, RAIL - 4), 9)
        if self.part == "fence":
            self.more_for_them()

    def flips(self, who, n):
        self.shows(who, n)
        for one in self.runs[who]:
            one.pop(1.5)
        self.sound("card")

    def netted(self, b, boat):
        """Somebody in a boat has it. That's a home run."""
        self.why(self.missed_by(b))
        b.state = "done"
        self.missed += 1
        if boat.ball:
            boat.ball.remove()
        boat.ball = Actor("baseball", b.x, 161.6, scale=.42, shadow=False)
        b.remove()
        self.sound("cloth")
        self.sound("pick")
        boat.who.hop(14)
        boat.who.say(random.choice(("I got one!", "Mine!", "Look at that!")), 1.4)
        if self.part == "fence":
            self.more_for_them()

    def more_for_them(self):
        self.visitors += 1
        self.flips("visitors", self.visitors)

    # ---- the yellow ball from the softball field

    def fly_yellow(self, dt):
        y = self.yellow
        if not y:
            return
        y.time += dt
        y.place()
        gx, gy = self.hand()
        if y.left < .1 and apart(y.x - gx, y.y - gy) < 30:
            self.sound("glove")
            self.float("That's softball's", (gx, gy - 26), "bad")
            y.remove()
            self.yellow = None
        elif y.left < -.05:
            self.sound("board")
            self.burst("dust", (y.x, GROUND), 5)
            y.remove()
            self.yellow = None

    # ---- the story

    def show_job(self):
        """What there is to do, and how many he needs for the next star."""
        left = [g for g in self.goals if g > self.score]
        self.job(self.now_do, "%d of %d" % (self.score, left[0]) if left else "%d" % self.score)

    def do_now(self, what):
        self.now_do = what
        self.show_job()

    def play(self):
        yield .3                                       # until then the start sign has said that it is one
        if self.shown:
            yield from self.shows_off()
            return
        for n, (what, balls) in enumerate(INNINGS):
            self.inning, self.now_do = n, what
            self.rings = n < 2
            if n:
                yield from self.we_bat(n)
            yield from getattr(self, "inning_%d" % (n + 1))()
            self.show_job()
            yield .4
            for k, (high, seconds, part) in enumerate(balls):
                if n == 1 and high == HIGH:
                    self.do_now("Too high? Jump again in the air!")
                if n == 3 and k == 3:
                    self.blows = -self.blows           # the wind turns round
                    yield .8
                yield from self.one(high, seconds, part, (n + k) % 3 > 0, k)
        self.nets = None
        self.blows = 0
        self.darkness, self.pours = .2, .4
        yield from self.last_out()
        yield from self.our_turn()
        yield from self.the_end()

    def demo(self):
        """What the start sign shows: he runs under one, and then he takes one back that's over the fence already."""
        self.shown = [(UNDER, 2.2, 214), (OVER, 2.1, 372), (HIGH, 2.3, 230)]
        for high, _, to in self.shown:
            yield self.until(lambda: self.ball and self.ball.state == "flies" and self.ball.to == to, 6)
            b = self.ball
            yield .25
            way = "right" if to > self.thor.x else "left"
            yield self.hold(way, max(.05, (abs(to - self.thor.x) - 26) / RUN))
            if high > 100:
                yield self.until(lambda: b.left < (.6 if high == HIGH else .38), 3)
                yield self.tap("space")
            if high == HIGH:
                yield self.until(lambda: b.left < .33, 3)
                yield self.tap("space")
            yield self.until(lambda: self.ball is not b, 4)
        yield .4

    def shows_off(self):
        """The balls of the start sign, always the same three."""
        for high, seconds, to in self.shown:
            yield from self.hit(to, high, seconds)
            b = self.ball
            yield self.until(lambda: b.state == "done", seconds + 2)
            yield from self.after_ball(b)

    def inning_1(self):
        yield

    def inning_2(self):
        yield

    def inning_3(self):
        """They all heard that there are balls."""
        for one, x in zip(self.boats, (190, 430)):
            one.to, one.wants_up = x, 1
            one.who.say("Over here!" if x > 300 else "I want one too!", 1.6)
        self.sound("splash")
        yield .5

    def inning_4(self):
        """The storm is here. The boats get out of the way, and the fence starts to come apart."""
        for one, x in zip(self.boats, (60, 590)):
            one.to, one.wants_up = x, 0
        self.blows = 1
        self.storm_to = 432
        self.darkness = .34
        self.sound("leaves")
        yield .6
        self.run(self.board_falls(0))
        self.after(7, self.board_falls, 1)
        self.pours = .8
        self.after(3.4, self.lightning)
        self.after(9.5, self.lightning)
        yield .4

    def lightning(self):
        """For a moment everything is as bright as day."""
        one = Actor("cf_bolt", random.choice((400, 470, 560)), 112, layer="floor", shadow=False)
        dark = self.darkness
        for on in (1, 0, 1):
            one.alpha = on
            self.darkness = 0 if on else dark
            yield .07
        self.shake(4, .3)
        self.after(.5, self.sound, "storm")
        yield .12
        one.remove()
        self.darkness = dark

    def board_falls(self, n):
        x = GAPS[n]
        plank = Actor("cf_plank_%d" % (n + 1), x + (16 if n == 0 else -16), 243.1, shadow=False, joint=(32 if n == 0 else 0, 86))
        for k in range(6):
            plank.angle = (-1) ** k * (1 + k * .4)
            self.sound("board")
            yield .07
        Actor("cf_gap_%d" % (n + 1), x, 243.05, z=2, shadow=False)
        self.sound("hurdle")
        yield plank.turn(86 if n == 0 else -86, .45)
        plank.y = GROUND - 4
        self.sound("crate")
        self.shake(4, .2)
        self.burst("dust", (x + (60 if n == 0 else -60), GROUND), 10)

    def one(self, high, seconds, part, other_way, k=0):
        """One ball. It comes down somewhere he can get to, most of the time on the other side."""
        x = self.thor.x
        far = RUN * (seconds - .4) * part * (.8 if self.missed > 1 else 1)
        side = 1 if x < 320 else -1
        if not other_way:
            side = -side
        to = x + side * far
        if not LEFT + 14 < to < RIGHT - 14:
            to = x - side * far
        to = clamp(to, LEFT + 14, RIGHT - 14)
        yield from self.hit(to, high, seconds * (1 + .1 * self.lost))
        b = self.ball
        if self.inning == 2:
            self.nets = None
            if high > 110:                             # whoever is closer rows there and holds the net up
                boat = min(self.boats, key=lambda one: abs(one.x - to))
                boat.to, boat.high = to - boat.arm, GROUND - high + 10
                self.nets = boat
                if boat.ball:
                    boat.ball.remove()
                    boat.ball = None
            if k == 2:
                self.yellow = Fly(clamp(x - side * 90, 60, 580), UNDER, seconds - .7, 700, "softball")
        if self.inning == 3:
            b.bend = 52 * self.blows
        yield self.until(lambda: b.state == "done", seconds + 2)
        yield from self.after_ball(b)

    def hit(self, to, high, seconds, start=None):
        if self.ball:
            self.ball.remove()
        self.sound("crack_far")
        self.shake(2, .1)
        self.leaps, self.jumped = 0, None
        self.ball = Fly(to, high, seconds, 320 + random.uniform(-60, 60) if start is None else start)
        yield

    def lets_go(self, b):
        """It's decided, so everything that showed where it goes is gone."""
        self.no_ring()
        b.shade.alpha = 0
        if self.got.alpha:
            for one in b.tail + [b.ball]:
                one.alpha = 0

    def no_ring(self):
        for one in self.edges + [self.ring, self.mark]:
            one.alpha = 0

    def after_ball(self, b):
        self.lets_go(b)
        if self.got.alpha:
            yield .3
            yield from self.throws()
        else:
            yield .25

    def throws(self):
        """He throws it back in, and it flies past us."""
        g = self.got
        g.alpha = 0
        b = Actor("baseball", g.x, GROUND + 6, z=g.z, scale=.5, shadow=False)
        self.sound("whoosh")
        b.grow(1.9, .32)
        yield b.toss(320 + random.uniform(-80, 80), 352, .32, 40)
        b.remove()

    def our_runs(self, n):
        """For each of the first few that he lets through we hit one more. After that he's on his own."""
        return OURS[n] + min(self.visitors - VISITORS, ANSWERS)

    def we_bat(self, n):
        """Between two innings we're up. That takes one second, and the board says how it went."""
        yield .2
        self.home = self.our_runs(n)
        for k in range(2):
            self.sound("crack_far")
            b = Fly(random.choice((120, 230, 420)) + 30 * k, 160, .8, 320)
            for _ in range(48):
                b.time += self.dt
                b.place()
                yield
            b.remove()
            self.sound("plop")
            self.burst("drops", (b.x, RAIL - 4), 8)
        self.flips("home", self.home)
        yield .3

    # ---- the last out, and the hole

    def last_out(self):
        """The highest ball of the day. He has it, and the fence hasn't."""
        self.rings = True
        self.boats[1].to = 390
        self.do_now("Last out! Jump, and jump again")
        yield .7
        yield from self.hit(HOLE, HIGH + 2, 3.2, 180)
        b = self.ball
        slowed = False
        while b.state == "flies":
            if not slowed and self.kicked > .05 and b.left < .8:
                slowed = True
                self.slow(1.3, self.thor, .35)
            yield
        has_it = self.got.alpha > 0
        self.lets_go(b)
        yield from self.crash(has_it)

    def crash(self, has_it):
        """He comes down so fast that he goes right through the boards."""
        self.free, self.way = False, 0
        t = self.thor
        if abs(t.x - HOLE) > 60 or self.z <= 0:        # he was somewhere else, so he takes a run at it
            self.way = 1 if t.x < HOLE else -1
            yield self.until(lambda: abs(self.thor.x - HOLE) < 90, 3)
            self.z, self.vz, self.pose = 1, JUMP, "up"
            yield .25
        self.part = "story"
        self.pose = "kick"
        t.picture = "cf%d_kick" % self.mud
        self.got.alpha = 0
        x, z = t.x, t.z
        for k in range(16):
            f = (k + 1) / 16
            t.x, t.z, t.angle = mix(x, HOLE, f), max(8, z - 100 * f * f), 30 * f
            self.under.x = t.x
            yield
        self.sound("hurdle")
        self.sound("crate")
        self.sound("board")
        self.freeze(.12)
        self.shake(9, .5)
        t.alpha = self.under.alpha = 0
        Actor("cf_cat", HOLE, 243.1, z=4, shadow=False)
        self.burst("dust", (HOLE, GROUND - 40), 14)
        for k in range(12):
            bit = Actor("splint%d" % (k % 6), HOLE + random.uniform(-26, 26), GROUND + 2, z=random.uniform(20, 80), shadow=False)
            bit.turn(random.uniform(-500, 500), .7)
            bit.toss(HOLE + random.uniform(-130, 110), GROUND + random.uniform(-2, 30), random.uniform(.45, .8), random.uniform(20, 70))
        yield .5
        self.sound("splash_big")
        self.burst("drops", (HOLE, RAIL - 4), 14)
        self.call()
        yield .5
        g = Actor("glove_up" if has_it else "cf_net", HOLE + 6, 160, z=-40, shadow=False)
        for k in range(24):
            g.z = mix(-40, 12, min(1, k / 20))
            yield
        if has_it:
            self.cheer([])                             # our infielders jump by themselves, so this is only what you hear
            self.float("Out!", (HOLE, 70), "good")
            self.cheer_all(1.6)
        else:
            self.sound("groan")
        yield .8
        g.remove()

    def cheer_all(self, seconds=1.2):
        """Our infielders throw their arms up."""
        for n, one in enumerate(self.mates):
            one.picture = "mate%d_up" % n
            one.hop(8 + 3 * (n % 2))
        self.after(seconds, self.arms_down)

    def arms_down(self):
        for n, one in enumerate(self.mates):
            one.picture = "mate%d_down" % n

    # ---- our turn, and he's still behind the fence

    def our_turn(self):
        """There's no time to climb back. She rows, he has the net, and five home runs come over the fence."""
        self.now_do = "Catch our home runs with the net"
        self.darkness, self.storm_to, self.pours = 0, 760, 0
        man, girl = self.boats
        self.raft = girl
        girl.to = HOLE - 40
        yield self.until(lambda: abs(girl.x - girl.to) < 20, 2.5)
        self.home = self.our_runs(4)
        self.flips("home", self.home)
        t = self.thor
        t.picture, t.angle, t.flip = "cf%d_over" % self.mud, 0, False
        t.y, t.alpha, t.z = 161.2, 1, -50
        self.vx, self.hop_v, self.target, self.climb = 0, 0, None, 0
        self.part, self.free = "boat", True
        self.tip.aside = 0, 139                        # on the fence under him, because the ball comes down next to his head
        self.sound("splash")
        girl.wants_up, girl.high = 1, 116
        girl.seat, girl.arm = -36, 56                  # she makes room for him
        self.show_job()
        yield .7
        # the first two are easy
        yield from self.ours(self.over_there(170), 136, 2.6)
        yield from self.ours(self.over_there(230), 136, 2.3)
        # the old man wants the next two, and he's tall
        for far in (150, 210):
            to = self.over_there(far)
            side = 1 if man.x > to else -1
            man.x = clamp(man.x, to - 330, to + 330)
            man.to, man.wants_up, man.high = to - man.arm + side * 6, 1, 122
            if far == 150:
                man.who.say("This one's mine!", 1.5)
            yield from self.ours(to, 178, 2.4, man)
        man.wants_up = 0
        man.to = 90
        # under the last one runs their center fielder
        yield from self.the_last_one()

    def over_there(self, far):
        """That far away from the boat, on the side with more room."""
        x = self.raft.x + self.raft.arm
        return clamp(x - far if x > 320 else x + far, 80, 570)

    def ours(self, to, high, seconds, other=None):
        yield from self.hit(to, high, seconds)
        b = self.ball
        self.nets = other
        while b.state not in ("done",):
            yield
        self.home += 1
        self.flips("home", self.home)
        self.no_ring()
        self.nets = None
        yield .5

    def row(self, dt):
        """He has the net and she rows. The boat needs a moment until it goes."""
        boat = self.raft
        want = self.wants_row()
        b = self.ball
        if abs(want) < .3 and b and b.state == "flies" and b.left < 1.6 and abs(b.to - boat.arm - boat.x) < 110:
            want = clamp((b.to - boat.arm - boat.x) / 26, -.9, .9)     # she sees where it goes too
        boat.speed = 0
        self.vx += clamp(want * 240 - self.vx, -1100 * dt, 1100 * dt)
        boat.x = clamp(boat.x + self.vx * dt, 20, 560)
        boat.to, boat.drift = boat.x, self.vx
        self.climb = min(1, self.climb + dt * 2.4)
        if boat.hop > 0 or self.hop_v > 0:
            boat.hop = max(0, boat.hop + self.hop_v * dt)
            self.hop_v -= 1000 * dt
            if boat.hop <= 0:
                self.hop_v = 0
                self.sound("splash")
                self.burst("drops", (boat.x, RAIL - 4), 5)
        t = self.thor
        t.x, t.z = boat.x + 14, mix(-50, 22, self.climb) + boat.hop * .5
        t.flip = False

    def wants_row(self):
        if self.rows_to is not None:
            return clamp((self.rows_to - self.raft.x) / 40, -1, 1)
        if self.arrows[0]:
            self.target = None
            return self.arrows[0]
        if self.mouse_moved and self.mouse:
            self.target = self.mouse[0]
        return 0 if self.target is None else clamp((self.target - self.raft.arm - self.raft.x) / 30, -1, 1)

    def scoop(self, b):
        """Is it in the net?"""
        x, y = self.raft.middle()
        if -.16 < b.left < .12 and apart((b.x - x) * .75, b.y - y) < 36:
            b.state = "done"
            if self.raft.ball:
                self.raft.ball.remove()
            self.raft.ball = Actor("baseball", b.x, 161.6, scale=.42, shadow=False)
            b.remove()
            self.score += 1
            self.sound("catch")
            self.freeze(.05)
            self.burst("sparks", (x, y), 8)
            self.show_job()
            self.cheer_all()

    def kicks(self):
        """Half of him is in the hole, and the other half would like to be somewhere else."""
        self.legs.picture = "legs%d" % (int(self.time * 11) % 3)
        self.legs.angle = LIES + 15 * math.sin(self.time * 26)

    def the_last_one(self):
        """Their center fielder does everything Thor did. He runs, he jumps, he wants to kick off the boards, and right there is the hole."""
        r = Actor("rival0", -30, GROUND + 1, shadow=False)
        under = shade(-30, GROUND, 40)
        yield from self.hit(HOLE + 4, 150, 3.7, 260)
        b = self.ball
        r.say("I got it!", 1.2)
        jumps = 1.0                                    # so many seconds before the ball is there
        while b.left > jumps:
            r.x += (HOLE - 74 - r.x) / max(self.dt, b.left - jumps) * self.dt
            r.picture = "rival%d" % (1 + int(r.x / 13) % 8)
            under.x = r.x
            yield
        self.sound("whoosh")
        x = r.x
        while b.left > jumps - .42:
            f = (jumps - b.left) / .42
            r.x, r.z = mix(x, HOLE - 10, f), 34 * f + 170 * f * (1 - f)
            r.angle = 62 * f
            r.picture = "rival5"
            under.x, under.alpha = r.x, 1 - f
            yield
        r.remove()
        self.sound("hurdle")
        self.sound("board")
        self.shake(6, .3)
        self.burst("dust", (HOLE, GROUND - 50), 10)
        self.legs = Actor("legs0", HOLE - 8, 243.3, z=22, shadow=False, angle=LIES, joint="top")
        self.slow(1.5, self.legs, .35)
        while b.state != "done":
            self.kicks()
            yield
        self.home += 1
        self.flips("home", self.home)
        self.no_ring()
        for k in range(54):
            self.kicks()
            yield
        self.legs.remove()
        under.remove()
        self.rows_to = HOLE - 40                       # and she gets him out of the water
        self.sound("splash_big")
        self.burst("drops", (HOLE, RAIL - 4), 14)
        yield .4
        yield self.until(lambda: abs(self.raft.x - self.rows_to) < 8, 2.5)
        r = Actor("boy-gray-jersey", self.rows_to - 66, 160.5, z=-50, shadow=False)
        for k in range(20):
            r.z = mix(-50, 6, (k + 1) / 20)
            yield
        r.say("Good game." if self.home - self.visitors > 9 else "See you next inning.", 2.4)
        self.thor.hop(8)
        yield 1.3

    def the_end(self):
        """Ten runs ahead and it's over. With less than that everybody has to stay. The card says who's ahead and what he caught."""
        ahead = self.home - self.visitors
        score = "%d to %d" % (self.home, self.visitors)
        if ahead > 9:
            self.cheer([])
            self.cheer_all(4)
            for one in self.boats:
                one.wants_up = 1
                one.who.hop(12)
            for k in range(4):
                self.burst("confetti", (100 + 150 * k, 70), 12)
            self.banner(score, "Ten runs ahead after five innings, so it's over.", 2.6)
        else:
            if self.score < self.goals[0]:
                self.sound("groan")
            self.banner(score, "We're ahead, but not by ten runs." if ahead > 0 else
                        "They're ahead, and the game goes on." if ahead else "It's a tie, and the game goes on.", 2.6)
        yield 2.8
        title = "We win %s" if ahead > 9 else "We're ahead %s" if ahead > 0 else "We're behind %s" if ahead else "It's a tie, %s"
        self.finish(title % score, "You caught %d of 25 balls.%s" % (self.score, "" if self.score >= self.goals[0] else " You need %d for a star." % self.goals[0]))
