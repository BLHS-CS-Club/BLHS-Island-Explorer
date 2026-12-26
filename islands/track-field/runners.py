"""The people in the meet and how they move.

Everybody has nine pictures of running, which are two steps. A foot lands every
STEP pixels, so the picture comes from how far they've gone and nobody slides.
"""
import math

from minigame import Actor, clamp, pictures

STEP = 84
# how many pixels a meter is
METER = 39
# he presses for every other step, which is slow enough for one finger
STRIDE = 2 * STEP
# where everybody lines up, how far down the screen every lane is, and how much
# further along each lane starts than the one below it
LINE = 200
LANES = (178, 203, 228, 254)
SLANT = 22
# the fastest he can run
TOP = 395
# how long and how high a jump over a hurdle is
HOP = 160
HOP_HIGH = 36
# everybody can do these, and Thor can do three more
MOVES = (("run", 9), ("crouch", 6), ("leap", 5))
JUMPS = (("long", 12), ("high", 16), ("win", 12))
TEAMS = {"thor": MOVES + JUMPS, "mate": MOVES, "crimson-girl": MOVES, "crimson-boy": MOVES, "gold-girl": MOVES, "gold-boy": MOVES}
# where the hand with the baton is in every picture: this far ahead and this high up
HANDS = {
    "run": ((26, 47), (25, 47), (11, 35), (20, 37), (28, 45), (28, 44), (22, 34), (14, 35), (25, 46)),
    "leap": ((24, 45), (29, 41), (34, 40), (30, 39), (20, 38)),
    "crouch": ((-5, 18), (11, 26), (8, 4), (8, 4), (8, 4), (8, 4)),
    "win": tuple((-22, up) for up in (28, 82, 84, 86, 85, 79, 75, 81, 84, 86, 84, 79)),
}

for name, moves in TEAMS.items():
    shots = ["%s-%s-%d" % (name, move, n) for move, many in moves for n in range(many)]
    pictures(name + ".png", 96, 88, shots, whole=True)
    pictures(name + "-shade.png", 171, 30, [shot + "-shade" for shot in shots], whole=True)


def hop(gone, far=HOP, high=HOP_HIGH):
    """How high somebody going over a hurdle is, this far after they left the ground."""
    k = gone / far
    return 4 * high * k * (1 - k)


def steps(first, last):
    """The paws for a stretch of running."""
    return [(first + STRIDE * n, "paw") for n in range(int((last - first) // STRIDE) + 1)]


class Athlete(Actor):
    """Somebody on the track, and the long shadow they have because the sun is low."""

    def __init__(self, name, x, y):
        super().__init__(name + "-crouch-0", x, y, shadow=False)
        self.name = name
        self.shade = Actor(name + "-crouch-0-shade", x, y, layer="floor", shadow=False)

    def show(self, move, n=0):
        """Puts up one picture of what they're doing."""
        shot = "%s-%s-%d" % (self.name, move, n)
        if shot != self.picture:
            self.picture = shot
            self.shade.picture = shot + "-shade"

    def run(self, gone, left=None, far=HOP, high=HOP_HIGH):
        """This far from the line. left is how far they had gone when they jumped, if they're over a hurdle."""
        if left is None or not 0 <= gone - left < far:
            self.z = 0
            self.show("run", self.beat(gone))
            return
        k = (gone - left) / far
        self.z = hop(gone - left, far, high)
        self.show("leap", 0 if k < 0.1 else 1 if k < 0.26 else 2 if k < 0.76 else 3 if k < 0.92 else 4)

    def beat(self, gone):
        """Which of the nine pictures it is."""
        return int((gone / (2 * STEP) + 0.27) * 9) % 9

    def hand(self):
        """Where the baton goes if they're the one who has it."""
        move, n = self.picture.split("-")[-2:]
        ahead, up = HANDS[move][int(n)]
        return self.x + ahead, up + self.z

    def follow(self):
        """The shadow stays on the ground, and it's farther away the higher they are."""
        self.shade.x = self.x - 37 - self.z * 0.85
        self.shade.y = self.y + 26 + self.z * 0.34
        self.shade.alpha = self.alpha

    def remove(self):
        self.shade.remove()
        super().remove()


class Rival(Athlete):
    """Somebody else in the race, who runs it by themselves."""

    def __init__(self, name, ours, x, y):
        super().__init__(name, x, y)
        self.ours = ours
        self.team = "Bonney Lake" if ours else "Visitors"
        self.start = x
        self.v = 0
        # a function that says how far ahead of him they want to be, and the slowest and the fastest they go
        self.plan = None
        # their team is out of the race
        self.out = False
        # where he stops after the race
        self.stop = None

    def line_up(self):
        """Goes back to the line."""
        self.x = self.start
        self.z = self.v = 0
        self.stop = self.plan = None
        self.out = False
        self.alpha = 1
        self.show("crouch", 0)

    def keep_up(self, gone, flow, hurdles, dt):
        """Runs next to somebody who has gone this far, the way their plan says. flow is how fast he has been lately, so one bad step of his doesn't stop anybody else."""
        ahead, low, high = self.plan()
        mine = self.x - self.start
        want = clamp(flow + (gone + ahead - mine) * 0.9, low, high)
        # nobody is at full speed right away
        self.v += (want - self.v) * min(1, 2.2 * dt)
        self.x += self.v * dt
        mine += self.v * dt
        left = None
        for h in hurdles:
            if abs(h - LINE - mine) < HOP / 2:
                left = h - LINE - HOP / 2
        self.run(mine, left)
