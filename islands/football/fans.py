"""Everybody who watches: the people in the stand, the cheerleaders, and what the scoreboard and the announcer say."""
import random

from minigame import Actor, Box, Words, pictures

# eight pieces of the stand, first watching and then cheering, and the same again in neon yellow and orange
pictures("crowd.png", 72, 90, ["%s_%d%s" % (kind, n, up) for kind in ("crowd", "neon") for up in ("", "_up") for n in range(8)], whole=True)
# the same ones after the lights went out, when only the shirts glow
pictures("glow.png", 72, 90, ["glow_%d%s" % (n, up) for up in ("", "_up") for n in range(8)], whole=True)
# everybody in the big stadium of the last year, in eight pieces too
pictures("far.png", 86, 203, ["far_%d%s" % (n, up) for up in ("", "_up") for n in range(8)], whole=True)
# four cheerleaders, standing and with their arms up, and the Mini Panthers, who are little kids
pictures("squad.png", 60, 62, "squad_0 squad_1 squad_2 squad_3 squad_0_up squad_1_up squad_2_up squad_3_up")
pictures("mini.png", 60, 52, "mini_0 mini_1 mini_2 mini_3 mini_0_up mini_1_up mini_2_up mini_3_up")
LEFT, PIECE = 141, 41                                  # where our stand starts, and how wide one piece of it is


class Fans:
    """kind is who watches: "crowd", "neon", or "far" for the big stadium."""

    def __init__(self, kind, board):
        self.kind = kind
        self.board = board                             # the two lines on the scoreboard, or None
        self.far = kind == "far"
        self.left_x, self.wide, foot = (-24, 86, 161) if self.far else (LEFT, PIECE, 116)
        self.pieces = [Actor("%s_%d" % (kind, n), self.left_x + self.wide * n + self.wide // 2, foot, layer="behind", shadow=False) for n in range(8)]
        self.up = [0] * len(self.pieces)               # how many more seconds each piece cheers
        self.next = 3
        self.flashes = [Box(0, 0, 2, 2, "#ffffff", layer="behind", alpha=0) for n in range(14)] if self.far else []
        self.squad = [Cheerleader("squad_%d" % n, x, 157, z=31) for n, x in enumerate((141, 229, 404, 490))]
        for girl in self.squad:
            Actor("paw_box", girl.x, 158, layer="floor", shadow=False)
        self.booth = Actor(None, 306, 62, shadow=False)
        # what lies over the stand, once for its roof and its lamps and once behind the people
        self.night = [Box(305, foot, 344, bottom, "#040716", alpha=0, layer=layer, shadow=False) for foot, bottom, layer in ((60, 34, "front"), (115, 55, "behind"))] if kind == "neon" else []
        self.left = 0                                  # how many more seconds the scoreboard says something else
        self.lines = []
        if board:
            Box(79, 97, 66, 35, "#1d1a25", layer="floor", shadow=False)
            self.lines = [Words(text, 79, y, color="#ffb43c", layer="floor") for text, y in zip(board, (76, 90))]

    def cheer(self, n, seconds):
        if not self.up[n] and not self.far:
            self.pieces[n].hop(4, 0.25)
        self.up[n] = max(self.up[n], seconds)

    def follow(self, x):
        """Somebody with the ball runs past there."""
        n = int((x - self.left_x) // self.wide)
        if 0 <= n < len(self.pieces):
            self.cheer(n, 0.5)

    def roar(self, seconds):
        """All of them jump up."""
        for n in range(len(self.pieces)):
            self.cheer(n, seconds + random.random() * 0.8)
        for girl in self.squad:
            girl.cheer(seconds)

    def says(self, text, seconds=2.4):
        """The announcer says something out of his window."""
        self.booth.say(text, seconds)

    def lamps(self, on):
        """All the lamps in the stand go off or on again. In the dark nothing but the neon shirts can be seen."""
        self.kind = "neon" if on else "glow"
        for n, piece in enumerate(self.pieces):
            piece.picture = "%s_%d%s" % (self.kind, n, "_up" if self.up[n] else "")
        for one in self.night:
            one.alpha = 0 if on else 0.82
        for girl in self.squad:
            girl.tint = None if on else "#6a76a6"

    def phones(self):
        """Everybody in the stand holds up a phone with its light on."""
        self.flashes = [Box(0, 0, 2, 2, "#ffffff", layer="behind", alpha=0) for n in range(34)]
        self.next = 0

    def shows(self, first, second, seconds=3):
        """The scoreboard says something else for a while, and it blinks."""
        if self.lines:
            self.lines[0].text, self.lines[1].text = first, second
            self.left = seconds

    def step(self, dt):
        self.next -= dt
        if self.next < 0:
            self.next = random.uniform(1, 3)
            self.cheer(random.randrange(len(self.pieces)), 0.6)
        for light in self.flashes:
            if not self.far:
                # a phone goes up, moves a bit and goes down again
                if random.random() < 0.012:
                    light.x, light.y, light.alpha = random.randint(LEFT + 4, LEFT + 8 * PIECE - 4), random.randint(58, 104), 1
                elif random.random() < 0.05:
                    light.x += random.choice((-1, 1))
            elif light.alpha:
                light.alpha = 0
            elif random.random() < (0.2 if self.squad[0].up else 0.01):
                # people far away take pictures
                light.x, light.y, light.alpha = random.randint(-10, 650), random.choice((random.randint(24, 58), random.randint(86, 132))), 1
        for n, piece in enumerate(self.pieces):
            if self.up[n]:
                self.up[n] = max(0, self.up[n] - dt)
                piece.picture = "%s_%d%s" % (self.kind, n, "_up" if self.up[n] else "")
        for girl in self.squad:
            girl.step(dt)
        if self.left:
            self.left = max(0, self.left - dt)
            for line in self.lines:
                line.alpha = 0.2 if self.left * 3 % 1 > 0.75 else 1
            if not self.left:
                self.lines[0].text, self.lines[1].text = self.board


class Cheerleader(Actor):
    """One of the big ones on the boxes with the paws, or one of the Mini Panthers."""

    def __init__(self, look, x, y, **settings):
        self.look = look
        self.up = 0                                    # how many more seconds her arms are up
        Actor.__init__(self, look, x, y, **settings)

    def cheer(self, seconds):
        self.picture, self.up = self.look + "_up", seconds
        self.hop(18, min(0.45, seconds))

    def step(self, dt):
        if self.up:
            self.up = max(0, self.up - dt)
            if not self.up:
                self.picture = self.look
