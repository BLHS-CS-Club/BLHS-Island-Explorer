"""Everybody who plays, and how they run, jump and shoot. The ball is painted into their hands while they hold it."""
import math

from minigame import Actor, pictures

FLOOR = 264                                            # where everybody stands
OVER = 80                                              # how high over the floor the ball is when somebody holds it up
SHOOT = "stand hold-1 hold-2 up top flick-1 flick-2 land".split()
JUMP = ["jump-1", "jump-2", "jump-3"]
RUN = ["run-%d" % i for i in range(1, 13)]
GUARD = ["guard-%d" % i for i in range(2, 13, 2)]
# where the ball is in Thor's hands, for a ball in another color that has to be drawn over the painted one
HANDS = {"hold-1": (20, 26), "hold-2": (18, 25), "up": (10, 70), "top": (4, 79)}

ours = [("thor", SHOOT + JUMP + RUN), ("girl", SHOOT + RUN), ("boy", SHOOT + RUN), ("kid", SHOOT + RUN)]
pictures("ours.png", 96, 112, ["%s-%s" % (who, pose) for who, poses in ours for pose in poses], whole=True)
for team in ("gray", "gray-b", "gray-c", "red", "purple", "green"):
    pictures(team + ".png", 96, 112, ["%s-%s" % (team, pose) for pose in SHOOT + JUMP + RUN + GUARD], whole=True)


class Player(Actor):
    """Somebody who can hold the ball, jump and shoot. who is "thor", "girl", "boy", "kid" or a team.

    A jump goes up, hangs there for a moment and comes down again. high is how far up it goes, and rise how
    many seconds that takes. While somebody hangs up there is when he has to let go of the ball.
    """
    high, rise = 52, 0.46
    hang, fall = 0.32, 0.28
    ball = None
    since = 0                                          # how long ago he jumped
    threw = None                                       # when in his jump he let go of the ball
    steps = beat = bounces = 0
    heard = None                                       # the sound function of the game, for the ball while he runs
    faking = guards = False                            # guards is True for somebody who stands in the way with his arms out
    floats = False                                     # True while he stays up there until the button is let go
    low = False                                        # True while he only hops and keeps the ball in front of him
    lifts = False                                      # True while he stands there and holds the ball up high, right before he jumps

    def __init__(self, who, x, y=FLOOR, **settings):
        self.who, self.was = who, x
        Actor.__init__(self, who + "-stand", x, y, **settings)

    def take(self, ball):
        self.ball = ball
        ball.flying = False

    def leap(self):
        self.since, self.threw, self.faking = 0.001, None, False

    def fake(self):
        """It was only a tap, so he comes right back down."""
        self.faking = True

    @property
    def late(self):
        """How many seconds after the middle of the top it is. Before that it's less than 0."""
        return self.since - self.rise - self.hang / 2

    @property
    def up(self):
        """True while he's high enough to get his hands on somebody's shot."""
        return self.z > 20 and not self.faking

    @property
    def real(self):
        """True while he really jumps, and it isn't a fake."""
        return bool(self.since) and not self.faking

    def show(self, dt, bounce=False):
        """One step: how high up he is, which picture of him that is, and where his ball goes."""
        far, self.was = self.x - self.was, self.x
        self.beat += dt
        self.steps += abs(far) / 12
        if self._trip and abs(far) > 0.2 and not self.since:
            self.face = "east" if far > 0 else "west"
        if self.since:
            self.since += dt
            if self.floats:
                self.since = min(self.since, self.rise + self.hang / 2)
            self.z = max(0, self.z - 190 * dt) if self.faking else self.up_at(self.since)
            if not self.z:
                self.since = 0
        pose = self.pose(abs(far) > 0.3, bounce)
        self.picture = self.who + "-" + pose
        self.flip = self.face == "west"
        if self.ball:
            self.carry(self.ball, pose)

    def up_at(self, since):
        """How high he is this long after he jumped."""
        left = 1 - since / self.rise if since < self.rise else max(0, (since - self.rise - self.hang) / self.fall)
        return max(0, self.high * (1 - left * left))

    def pose(self, runs, bounce):
        k = self.since / (self.rise + self.hang + self.fall)
        if self.lifts and self.ball and not self.since:
            return "up"
        if self.since and self.ball:
            return "hold-2" if self.low or self.since < self.rise * 0.15 else "up" if self.since < self.rise * 0.6 or self.faking else "top"
        if self.since and self.threw is not None:
            return "flick-1" if self.since < self.threw + 0.14 else "flick-2" if k < 0.9 else "land"
        if self.since:
            return "jump-1" if k < 0.15 else "jump-2" if k < 0.8 else "jump-3"
        if self.guards and not self.ball:
            return GUARD[int(self.beat * 7 + self.steps) % 6]
        if runs:
            return RUN[int(self.steps) % 12]
        if self.ball:
            return "hold-1" if self.beat % 0.9 < 0.45 else "hold-2"
        return "stand"

    def carry(self, ball, pose):
        """The ball bounces next to him while he runs. The rest of the time it's painted, and only one in another color gets drawn."""
        side = -1 if self.flip else 1
        x, z = HANDS.get(pose) or (30, abs(math.sin(self.beat * 9)) * 22)
        bounces = int(self.beat * 9 / math.pi)
        if bounces != self.bounces and pose not in HANDS:
            self.heard("ball")
        self.bounces = bounces
        ball.x, ball.z = self.x + side * x, self.z + z
        ball.alpha = 1 if ball.tint or pose not in HANDS else 0
