"""AAPI Club, year 4: the long boat with twenty people in it, and the dragon in front that sees every bridge first."""
import math

from minigame import Actor, clamp, pictures

pictures("crew.png", 52, 50, ["crew-%d" % i for i in range(21)])
pictures("red_crew.png", 52, 50, ["red-%d" % i for i in range(21)])
pictures("crew_arms.png", 30, 12, ["crew-%d-arm" % i for i in range(21)])
pictures("red_arms.png", 30, 12, ["red-%d-arm" % i for i in range(21)])
for part in ("dragon_head", "dragon_tail"):
    pictures(part + ".png", 128, 130, [part], whole=True)
# 5, 7 and 17 wear something on their head that no snow may land on
NEAR = [0, 1, 2, 5, 4, 3, 6, 19, 8, 9]
FAR = [7, 10, 13, 11, 14, 12, 15, 17, 16, 18]
DRY = (5, 7, 17)
GAP, FIRST, DRUM, HEAD = 31, 92, 432, 480               # how far apart the rows are, where the last one sits, where Thor sits, and where the dragon's neck begins
HIS = ("fish", "duck", "straw-hat", "life-ring", "paddle_red")


def reach(since, beat):
    """How somebody looks so long after his last stroke: how far the paddle is turned, how high it is, and how far he leans."""
    pull = min(0.28, beat * 0.36)
    if since < pull:
        k = since / pull
        return -36 + 64 * k, 0, 14 - 21 * k
    k = min(1, (since - pull) / min(0.32, beat * 0.4))
    return 28 - 64 * k, 12 * math.sin(k * 1.57), -7 + 21 * k


class Paddler:
    """One of the twenty. low is how far down he is and arms is how high his paddle is."""

    def __init__(self, boat, who, n, far):
        self.n, self.far, self.since, self.late, self.tilt, self.low, self.arms, self.cap = n, far, 9, None, 0, 0, 0, None
        self.off, self.dry = FIRST + n * GAP + (15 if far else 0), int(who.split("-")[1]) in DRY
        self.body = Actor(who, 0, boat.y - (10 if far else 2) - n * 0.02, joint="bottom", shadow=False)
        self.paddle = Actor("paddle_red", 0, boat.y + (-12 if far else 18), joint="top", shadow=False)
        self.arm = None if far else Actor(who + "-arm", 0, boat.y + 18.1, joint=(25, 6), shadow=False)

    def parts(self):
        return [p for p in (self.body, self.paddle, self.arm, self.cap) if p]

    def step(self, boat, dt):
        self.since += dt
        if self.late is not None:
            self.late -= dt
            if self.late <= 0:
                self.late, self.since = None, 0
        if self.since > 1.2 and not self.low and not self.arms and not self.tilt and self.x == boat.x and boat.calm:
            return
        self.x = boat.x
        turn, high, lean = reach(self.since, boat.beat)
        lean += self.tilt + 26 * self.low
        turn += (-168 - turn) * self.arms
        high += 10 * self.arms
        x, up = boat.x + self.off, boat.lift_at(self.off)
        body, paddle = self.body, self.paddle
        body.x, body.z, body.angle = x, round((22 if self.far else 20) + up + high * 0.25 - 22 * self.low), round(lean)
        paddle.x, paddle.z, paddle.angle = round(x + 13 + lean * 0.6), round((38 if self.far else 57) + up + high - 18 * self.low), round(turn)
        if self.arm:
            # the hand holds the paddle a bit under its end, and the arm points from the shoulder to it
            bend = math.radians(turn)
            hand_x, hand_z = paddle.x - 13 * math.sin(bend), paddle.z - 13 * math.cos(bend)
            away_x, away_z = hand_x - (x - 4 + lean * 0.3), hand_z - (body.z + 32 - 6 * self.low)
            # whoever ducks takes the arm along behind the golden rim, or it hangs on the scales with nobody attached
            down = 20 if self.low > 0.2 else 0
            self.arm.y = boat.y + 18.1 - down
            self.arm.x, self.arm.z, self.arm.angle = round(hand_x), round(hand_z) - down, -round(math.degrees(math.atan2(away_z, max(6, away_x))))
        if self.cap:
            self.cap.x, self.cap.z = x + 1, body.z + 36

    x = None


class Boat:
    """Ten rows of two, somebody with a drum in front and somebody with a long oar at the back. x is where its tail is on the screen."""

    def __init__(self, game, x, y, ours=True, boss="crew-20"):
        self.game, self.x, self.y, self.ours, self.beat, self.up, self.rise, self.dip, self.calm = game, x, y, ours, 0.8, 0, 0, 0, False
        crew = "crew-" if ours else "red-"
        self.hull = Actor("dragon_hull" if ours else "boat_red", x + 260, y, joint="bottom", shadow=False)
        self.near = [Paddler(self, crew + str(NEAR[n]), n, False) for n in range(10)]
        self.back = [Paddler(self, crew + str(FAR[n]), n, True) for n in range(10)] if ours else []
        self.all = self.back + self.near
        self.wave = Actor("bow_wave", x + 480, y + 12, joint="right", shadow=False)
        self.drum = Actor("drum", 0, y - 4, shadow=False)
        self.boss = Actor(boss, 0, y - 5, flip=True, joint="bottom", shadow=False)
        self.swing = self.duck = self.arms = 0
        self.steers = Actor(crew + "8", 0, y - 8, joint="bottom", shadow=False)
        self.parts = [self.hull, self.wave, self.drum, self.boss, self.steers]
        self.dive, self.yawn, self.shook, self.many = 0, 0, -9, 0
        if ours:
            self.head = Actor("dragon_head", 0, y - 1, joint=(46, 101), shadow=False)
            self.tail = Actor("dragon_tail", 0, y - 1, joint=(84, 99), shadow=False)
            self.lamp = Actor("lantern", 0, 0, joint="top", shadow=False, swings=6)
            self.head.attach(self.lamp, 62, -14)
            self.glow = Actor("star_glow", 0, 0, joint="middle", shadow=False, tint="#ffb040", scale=1.5, alpha=0.9)
            self.head.attach(self.glow, 62, -32)
            self.parts += [self.head, self.tail]
        self.held = None
        self.step(0)

    def lift_at(self, off):
        """How much higher this spot of the boat is, because the front comes out of the water."""
        return off * 0.03 * self.up + self.dip

    def step(self, dt):
        x, y, time = self.x, self.y, self.game.time
        self.up += (self.rise - self.up) * min(1, 4 * dt)
        self.dip = round(1.4 * math.sin(time * 2.1 + y))
        self.hull.x, self.hull.z, self.hull.angle = x + 260, round(self.lift_at(260)), -round(1.7 * self.up, 1)
        self.wave.x, self.wave.z = x + 516, 6 + round(self.lift_at(300) * 0.4)
        for one in self.all:
            one.step(self, dt)
        up = round(self.lift_at(420))
        self.drum.x, self.drum.z = x + 402, 24 + up
        self.boss.x, self.boss.z, self.boss.angle = x + DRUM, round(28 + up + 9 * (1 - self.swing) - 22 * self.duck + 6 * self.arms), round(-20 * self.duck)
        self.steers.x, self.steers.z = x + 58, 26 + round(self.lift_at(58))
        if self.ours:
            shake = 9 * math.sin((time - self.shook) * 34) * (1 - (time - self.shook) / 0.5) if time - self.shook < 0.5 else 0
            self.head.x, self.head.z = x + HEAD, 28 + up - round(18 * self.dive)
            self.head.angle = round(76 * self.dive - 16 * self.yawn + 3 * math.sin(time * 1.7) + shake)
            self.tail.x, self.tail.z = x + 44, 30 + round(self.lift_at(44)) - round(20 * self.low_tail)
            self.tail.angle = round(-62 * self.low_tail + 4 * math.sin(time * 1.9 + 1))

    low_tail, snow = 0, None                            # snow is the light that lies on it right now

    def shakes(self):
        """Behind every bridge it has something else in its mouth."""
        self.shook = self.game.time
        self.drops()
        self.held = Actor(HIS[self.many % len(HIS)], 0, 0, joint="middle", shadow=False, angle=90 if HIS[self.many % len(HIS)] == "paddle_red" else 0)
        self.many += 1
        self.head.attach(self.held, 74, -38)
        self.game.after(1.7, self.drops, self.held)

    def drops(self, what=None):
        if self.held and (what is None or what is self.held):
            thing, self.held = self.held, None
            thing.remove()

    def stroke(self, late=0):
        """Everybody puts the paddle in."""
        for one in self.all:
            one.late = late

    def snow_on(self, n):
        """What falls off a bridge when somebody bumps into it. Whoever wears a scarf or a hood ducks in time."""
        for one in self.all:
            hides = not one.far and any(q.far and q.dry and q.n in (n, n - 1) for q in self.all)
            if one.n == n and not one.dry and not one.cap and not hides:
                one.cap = Actor("snow_cap", 0, self.y + (-9.9 if one.far else -1) - n * 0.02, joint="bottom", shadow=False, tint=self.snow)
                self.game.after(2.2, self.melts, one)

    def melts(self, one):
        if one.cap:
            one.cap.remove()
            one.cap = None

    def remove(self):
        for one in self.parts + [p for q in self.all for p in q.parts()]:
            one.remove()


def slides_by(way, i, wide=688):
    """Where the piece i of a row of pictures is that goes by and comes again."""
    return (i * wide - way) % (2 * wide) - wide // 2


def smooth(k):
    k = clamp(k, 0, 1)
    return k * k * (3 - 2 * k)
