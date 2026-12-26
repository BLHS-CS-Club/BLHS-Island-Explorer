"""The dunk contest, for whoever is through with the ten games early. It's just for fun, so there's no star in it and nobody can lose one.

He always jumps exactly as far as the cross is away. So only two things matter: where he jumps, and that he holds on till he's at the rim.
"""
import random

from court import HOOPS, Ball
from endings import Endings
from minigame import clamp
from team import FLOOR

# how far the cross is from the ring, how often he turns over on the way, what it says at the top, and what the card calls it.
# most of them are lines on the floor, and it's the other hoop every time
SPOTS = [(76, 0, "From the free throw line", "the free throw line"), (116, 1, "From the three point line", "the three point line"),
         (180, 1, "Even further back", "way behind the three point line"), (246, 1, "From half court", "half court"),
         (310, 2, "Past half court", "the wrong half of the court"), (375, 2, "From the other three point line", "the other three point line"),
         (416, 3, "From the other free throw line", "the other free throw line"), (468, 3, "From the other hoop", "the other hoop")]
RIM = 24                                               # he hangs this far in front of the middle of the ring
EARLY, LATE = 28, 60                                   # he can jump this many pixels before the cross, or after it
ROW = 226                                              # where everybody stands and watches


class Dunks(Endings):
    contest = ticks = False                            # contest is True while he can dunk, and ticks once the clock runs
    side = 1                                           # 1 is the hoop on the right, and -1 the one on the left
    rung = 0                                           # which of the SPOTS it is
    longest = None                                     # the furthest one he made
    flight = None                                      # where he jumped, how far it goes, how often he turns over, and how he was turned before

    def dunk_contest(self, seconds):
        """Nobody goes home. They all line up behind the court, and he dunks from further and further back."""
        thor = self.thor
        yield self.landed(thor)
        self.no_balls()
        self.guard.guards = self.other.guards = False
        for who, x in ((thor, 270), (self.guard, 700), (self.friend, -60), (self.other, 700)):
            who.speed = 240
            who.go_to(x, who.y)
        if not self.guests:
            self.storm()
        for i, who in enumerate(sorted(self.guests, key=lambda one: one.x)):
            who.speed = 220
            who.go_to(150 + 48 * i, ROW)
        self.ours = "left", "middle", "right"
        self.left, self.side = seconds, -1
        self.big.text, self.big.color = "%.1f" % seconds, "#ffd35a"
        self.banner("Dunk contest", None, 1.8)
        self.write("Jump from the cross, and let go at the rim.")
        yield self.until(lambda: not thor._trip, 1.5)
        thor.stop()
        thor.face, self.vx = "east", 0
        thor.take(Ball(thor.x, 24))
        self.next_cross()
        yield 0.5
        self.pressed, self.still, self.contest = False, self.mouse, True
        yield self.until(lambda: self.way() or self.pressed)
        self.write()
        self.ticks = True
        yield self.until(lambda: self.left <= 0 and not self.flight)
        self.contest, self.pace, self.cross.alpha = False, 1, 0
        self.point()
        self.call()
        self.tell()
        self.cheer(1)
        self.burst("confetti", thor, 50)
        yield 1.4

    def next_cross(self):
        """It's always the other hoop, because he's standing under this one."""
        self.side = -self.side
        far, turns, call, where = SPOTS[self.rung]
        self.cross.x, self.cross.alpha = HOOPS[self.side > 0] - self.side * far, 0.9
        self.point(self.cross)
        self.call(call)
        self.run_there = "Run [right]" if self.side > 0 else "Run [left]"
        self.tell(self.run_there)

    # ---- every step

    def dunking(self, dt):
        thor, side = self.thor, self.side
        if self.ticks:
            if self.left > 0 >= self.left - dt:
                self.horn()
                self.big.color = "#ff7a5c"
            self.left -= dt
            self.big.text = "%.1f" % max(0, self.left)
        if self.flight:
            self.pressed = False
            x, far, turns, angle = self.flight
            thor.x = x + side * far * min(1, (thor.since + dt) / thor.rise)
            self.pace = 0.6 if self.left <= 0 and thor.ball else 1      # the very last one, and everybody holds their breath
            if thor.ball and not self.down:
                self.at_the_rim()
        elif self.left > 0:
            self.run_about(dt)
            if thor.ball and self.pushed():
                self.take_off()
        if not self.longest and thor.ball:             # a sign says what comes next until he has made one
            near = thor.since or (self.cross.x - thor.x) * side < 70
            self.tell("Let go" if thor.since > thor.rise - 0.08 else "Hold [space]" if near else self.run_there, True)
        for who in (thor, self.guard, self.friend, self.other):
            who.show(dt)
        if self.flight:
            self.up_there()
        for who in self.guests:
            if not who._trip:
                who.face = "south" if abs(thor.x - who.x) < 40 else "south-east" if thor.x > who.x else "south-west"

    def take_off(self):
        """Off he goes. From too far away he comes down before he's there."""
        thor, side = self.thor, self.side
        spot, turns, call, where = SPOTS[self.rung]
        far = (HOOPS[side > 0] - thor.x) * side - RIM
        self.short, self.close = far > spot - RIM + EARLY, far < spot - RIM - LATE
        far = min(far, spot - RIM + EARLY)
        thor.rise, thor.hang = 0.4 + abs(far) / 480, 0.36
        thor.face = "east" if side > 0 else "west"
        self.flight, self.vx = (thor.x, far, turns, thor.angle), 0
        thor.leap()
        self.sound("whoosh")
        self.burst("dust", (thor.x, FLOOR), 8)

    def up_there(self):
        """How high he is on the way, and how far he has turned over. Then he's down again, and somebody throws him the next ball."""
        thor, side = self.thor, self.side
        x, far, turns, angle = self.flight
        if thor.since:
            k = min(1, thor.since / thor.rise)
            thor.z += abs(far) * 0.64 * k * (1 - k)
            k = clamp((k - 0.15) / 0.7, 0, 1)
            thor.angle = angle + side * 360 * turns * k * k * (3 - 2 * k)
            return
        self.flight = None
        if thor.ball:
            self.float("You jumped too early" if self.short else "You landed with it", thor, "bad")
        else:
            self.throw_him_one()
        if self.left > 0 and (not self.short or (self.cross.x - thor.x) * side < 30):
            self.next_cross()

    def at_the_rim(self):
        """He lets go of the ball."""
        thor, hoop = self.thor, HOOPS[self.side > 0]
        if thor.since < thor.rise - 0.08:
            self.float("Hold it till you're at the rim", thor, "bad")
            self.let_go(thor, hoop, late=-0.4)
        elif self.short:
            self.float("You jumped too early", thor, "bad")
            self.let_go(thor, hoop, late=0.4)
        else:
            ball = self.let_go(thor, hoop, dunk=True)
            if not ball.late:                          # it didn't slip
                self.sound("rim")
                self.shake(6, 0.3)

    def dunked(self, ball):
        """It went in, and the cross goes further back. When he was too close to the hoop it stays where it was."""
        self.cheer(0.4 + 0.07 * self.rung)
        for i, who in enumerate(self.guests):
            self.after(0.04 * i, who.hop, 20, 0.4)
        if self.close:
            return self.float("Jump from the cross", (ball.hoop, 90), "bad")
        self.longest = SPOTS[self.rung][3]
        self.rung = min(self.rung + 1, len(SPOTS) - 1)
        self.sound("right")
        self.float("Dunk!", (ball.hoop, 90), "good")
        self.burst("confetti", (ball.hoop, 130), 20)
        if self.rung > 1:
            random.choice(self.guests).say(random.choice(("No way!", "Again!", "Further!", "Yes!")), 1.2)

    def throw_him_one(self):
        thor = self.thor
        self.one_ball()
        if self.left > 0:
            who = min(self.guests, key=lambda one: abs(one.x - thor.x))
            ball = Ball(who.x, 40)
            ball.toss(thor.x, FLOOR + 1, 0.25, 20, 40)
            self.after(0.25, self.catch, ball)

    def catch(self, ball):
        self.sound("catch")
        self.thor.take(ball)

    def no_balls(self):
        """Takes every ball off the court."""
        players = self.thor, self.guard, self.friend, self.other
        for ball in self.balls + [who.ball for who in players if who.ball]:
            ball.remove()
        self.balls = []
        for who in players:
            who.ball = None
