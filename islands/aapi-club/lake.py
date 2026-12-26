"""AAPI Club: the lake, and a long boat with twenty people in it who paddle as one."""
import math

from minigame import Actor, Box, Game, Words, clamp, pictures

CREW = ["crew-%d" % i for i in range(21)]
OTHERS = ["other-%d" % i for i in range(21)]
pictures("crew.png", 52, 50, CREW)
pictures("others.png", 52, 50, OTHERS)
# everybody has an arm of their own, it reaches from the shoulder to the paddle
pictures("crew_arms.png", 30, 12, [name + "-arm" for name in CREW])
pictures("others_arms.png", 30, 12, [name + "-arm" for name in OTHERS])
# 5, 7 and 17 wear something on their head that nothing wet may land on, so they never sit in front of Thor. 20 has the drum
NEAR = [0, 1, 2, 5, 4, 3, 6, 19, 8, 9]
FAR = [7, 10, 13, 11, 14, 12, 15, 17, 16, 18]
GAP, FIRST, THOR = 31, 92, 8                            # how far apart the rows are, where the last one sits, and Thor's row


def reach(since, beat, high=0):
    """How somebody looks so long after his last stroke: how far the paddle is turned, how high it is, and how far he leans."""
    pull = min(0.28, beat * 0.36)
    if since < pull:
        k = since / pull
        return -36 + 64 * k, 0, 14 - 21 * k
    k = min(1, (since - pull) / min(0.32, beat * 0.4))
    return 28 - 64 * k, (12 + high) * math.sin(k * 1.57), -7 + 21 * k


class Paddler:
    """One of the twenty. When he's asleep his paddle hangs in the water and holds the boat back."""

    def __init__(self, boat, picture, n, far):
        self.n, self.far, self.since, self.late, self.awake, self.tilt, self.low, self.arms = n, far, 9, None, True, 0, 0, 0
        self.off = FIRST + n * GAP + (15 if far else 0)
        # whoever sits further back is drawn over the one in front, so you see every face
        self.body = Actor(picture, 0, boat.y - (10 if far else 2) - n * 0.02, joint="bottom", shadow=False)
        self.paddle = Actor("paddle", 0, boat.y + (-12 if far else 18), joint="top", shadow=False)
        self.arm = None if far else Actor("thor_arm" if picture == "thor_paddles" else picture + "-arm", 0, boat.y + 18.1, joint=(25, 6), shadow=False)

    def stroke(self, late=0):
        self.late = late

    def step(self, boat, dt):
        self.since += dt
        if self.late is not None:
            self.late -= dt
            if self.late <= 0:
                self.late, self.since = None, 0
                if self.awake and not self.far:
                    boat.game.burst("drops", (boat.x + self.off + 40, boat.y + 14), 3 if boat.up > 0.5 else 2)
        turn, high, lean = reach(self.since, boat.beat, boat.high)
        if not self.awake:
            turn, high, lean = 24 + 3 * math.sin(boat.game.time * 3 + self.n), 0, 15 + 2 * math.sin(boat.game.time * 1.7 + self.n)
        # low is somebody who ducks, and arms is a paddle straight up in the air
        lean += self.tilt + 26 * self.low
        turn += (-168 - turn) * self.arms
        high += 10 * self.arms
        x = boat.x + self.off
        up = boat.lift_at(self.off)
        body, paddle = self.body, self.paddle
        body.x, body.z, body.angle = x, (22 if self.far else 20) + up + high * 0.25 - (0 if self.awake else 3) - 17 * self.low, lean
        paddle.x, paddle.z, paddle.angle = x + 13 + lean * 0.6, (38 if self.far else 57) + up + high - 14 * self.low, turn
        if self.arm:
            # the hand holds the paddle a bit under its end, and the arm points from the shoulder to it
            bend = math.radians(turn)
            hand_x, hand_z = paddle.x - 13 * math.sin(bend), paddle.z - 13 * math.cos(bend)
            away_x, away_z = hand_x - (x - 4 + lean * 0.3), hand_z - (body.z + 32 - 6 * self.low)
            self.arm.x, self.arm.z, self.arm.angle = hand_x, hand_z, -math.degrees(math.atan2(away_z, max(6, away_x)))


class Boat:
    """Ten rows of two, somebody with a drum in front and somebody with a long oar at the back. x is where its tail is."""

    def __init__(self, game, x, y, picture="boat", crew=CREW, thor=None, far=True, boss=None):
        self.game, self.x, self.y, self.beat, self.high, self.up, self.rise, self.dip = game, x, y, 0.9, 0, 0, 0, 0
        self.hull = Actor(picture, x + 260, y, joint="bottom", shadow=False)
        self.water = Box(x + 250, y + 25, 430, 24, game.DEEP, alpha=0.62)
        self.wave = Actor("bow_wave", x + 480, y + 12, joint="right", shadow=False)
        self.near = [Paddler(self, "thor_paddles" if n == thor else crew[NEAR[n]], n, False) for n in range(10)]
        self.back = [Paddler(self, crew[FAR[n]], n, True) for n in range(10)] if far else []
        self.all = self.back + self.near
        self.thor = self.near[thor] if thor is not None else None
        self.drum = Actor("drum", 0, y - 4, shadow=False)
        self.duck, self.arms = 0, 0
        self.boss = Actor(boss or crew[20], 0, y - 5, flip=True, joint="bottom", shadow=False)
        self.sticks = [Box(0, y - 3, 3, 22, "#f4e2b8", line="#5a3a1e", joint="bottom") for side in (0, 1)]
        self.steers = Actor(crew[8], 0, y - 8, joint="bottom", shadow=False)
        self.oar = Box(0, y + 16, 4, 92, "#d9b071", line="#6b4524", joint="top", angle=42)
        self.parts = [self.hull, self.water, self.wave, self.drum, self.boss, self.steers, self.oar] + self.sticks
        # it's called after the room where they meet
        self.name = Words("304", 0, y - 9, color="#ffe9b0") if picture == "boat" else None
        self.parts += [self.name] if self.name else []
        self.swing = 0                                  # 0 is a stick up in the air and 1 is on the drum
        self.step(0)

    def lift_at(self, off):
        """How much higher this spot of the boat is, because the front comes out of the water."""
        return off * 0.052 * self.up + self.dip

    def step(self, dt):
        self.up += (self.rise - self.up) * min(1, 4 * dt)
        self.dip += (1.6 * math.sin(self.game.time * 2.1 + self.y) - self.dip) * min(1, 5 * dt)
        x, y = self.x, self.y
        self.hull.x, self.hull.z, self.hull.angle = x + 260, self.lift_at(260), -3 * self.up
        self.water.x = x + 255
        self.wave.x, self.wave.z = x + 518, 7 + self.lift_at(300) * 0.4
        for one in self.all:
            one.step(self, dt)
        up = self.lift_at(420)
        if self.name:
            self.name.x, self.name.z = x + 446, up
        self.drum.x, self.drum.z = x + 402, 24 + up
        self.boss.x, self.boss.z, self.boss.angle = x + 432, 28 + up + 9 * (1 - self.swing) - 18 * self.duck, -20 * self.duck
        for i, stick in enumerate(self.sticks):
            stick.x, stick.z = x + 420 + 5 * i + 14 * i * self.arms, 46 + up + 9 * (1 - self.swing) - 14 * self.duck + 20 * self.arms
            stick.angle = (-8 + 14 * i) * (1 + self.arms) - 96 * self.swing
        self.steers.x, self.steers.z = x + 58, 26 + self.lift_at(58)
        self.oar.x, self.oar.z = x + 68, 58 + self.lift_at(58)

    def rows(self):
        return sum(1 for one in self.near if one.awake)

    def wake(self, n, yes=True):
        for one in self.all:
            if one.n == n:
                one.awake = yes
                one.since = 9

    def stroke(self, late=0):
        """Everybody who's awake puts the paddle in. Thor does it by himself."""
        for one in self.all:
            if one is not self.thor:
                one.stroke(late)

    def remove(self):
        for one in self.parts:
            one.remove()
        for one in self.all:
            one.body.remove()
            one.paddle.remove()
            if one.arm:
                one.arm.remove()


class Lake(Game):
    """What the years on the long boat have in common: how fast it is, the view, and what lies in the water."""
    scene = "stage"
    backs = [("shore", 30, 0.18)]
    bounds = (0, 0, 640, 300)
    DEEP = "#2f6f78"                                    # the water in front of the paddles
    LINE = 250                                          # where our boat meets the water

    def launch(self, thor, boss=None):
        """Puts the boat, the buoys and the light on the water there."""
        self.boat = Boat(self, 30, self.LINE, thor=thor, boss=boss)
        self.fast, self.view = 0, 0
        self.buoys = [Actor("buoy", 40 + i * 112, 297 if i < 7 else 192, shadow=False, row=784, scale=1 if i < 7 else 0.8) for i in range(14)]
        self.glints = [Box(random_spot(i), 104 + i * 23, 20 + i * 5, 2, "#ffffff", alpha=0.22, layer="floor", row=700) for i in range(8)]
        self.puddles = [Actor("puddles", -900, self.LINE + 14, alpha=0, shadow=False, layer="floor", row=0) for i in range(4)]
        self.puddle = 0

    def leave(self, much):
        """Every stroke leaves rings in the water, and the further apart they are the faster the boat is."""
        one = self.puddles[self.puddle % 4]
        self.puddle += 1
        one.x, one.alpha = self.boat.x + 252, clamp(much, 0.2, 1)

    def sail(self, dt, slows):
        """One step of the boat, and the view comes after it a little later, so every stroke jumps."""
        self.boat.x += self.fast * dt
        self.fast *= max(0, 1 - slows * dt)
        self.view += (self.boat.x - 6 - self.view) * min(1, 3.2 * dt)
        self.camera = self.view
        self.boat.wave.scale = clamp(self.fast / 190, 0.25, 1.5)
        for one in self.buoys + self.glints:
            if one.x < self.camera - 40:
                one.x += one.row
        for one in self.puddles:
            one.alpha = max(0, one.alpha - 0.7 * dt)


def random_spot(i):
    return (i * 211) % 640


class Sign:
    """A little white sign on the water that says how far it still is."""

    def __init__(self, text, x, y=196):
        self.post = Box(x, y, 3, 26, "#6b4524")
        self.plate = Box(x, y + 0.1, 34, 14, "#fff8e2", line="#6b4524", z=22)
        self.words = Words(text, x, y - 21, color="#23323a")

    def remove(self):
        for one in (self.post, self.plate, self.words):
            one.remove()
