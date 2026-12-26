"""What the four years have in common: the hall, the team, and Thor, who turns around his own middle in the air."""
import math
import random

from minigame import Actor, Game

TEAM = ["team_braids", "team_curls", "team_red_braids", "team_blond_curls", "team_black_headscarf"]
LATE = 0.055                                           # the screen and the keys are this many seconds late, and that's not his fault
LOW = {"swing": 36, "tuck": 21, "balance": 42, None: 34}         # how far his feet are from his middle in every pose
ARMS = 43                                              # and how far his hands are from it when he hangs from something
NUMBERS = (7.5, 8.8, 9.6)                              # what the three stars are for when there's a judge
FOAM = ["foam_teal", "foam_black", "foam_white"]


class Girl(Actor):
    """Somebody from one of the teams. She looks at us, and when she goes somewhere she really walks there."""

    def __init__(self, who, x, y, **more):
        Actor.__init__(self, who, x, y, **more)
        self.rounds, self.pace = 0, 0.7

    def glide(self, x, y, seconds):
        self.flip = x < self.x
        self.rounds = max(1, round(seconds / 0.7))
        self.pace = seconds / self.rounds
        self.walk_on()
        return Actor.glide(self, x, y, seconds)

    def walk_on(self):
        """Eight steps, and eight more until she's there."""
        if self.rounds:
            self.rounds -= 1
            self.play("walk", self.pace, do=self.walk_on)
        else:
            self.flip = False


class Gymnast(Actor):
    """Thor. be() puts his middle somewhere, and he turns around it."""

    def __init__(self, x, y, depth=250):
        Actor.__init__(self, "thor", x, depth, joint="bottom", face="east", shadow=False)
        self.be(x, y - LOW[None])

    def be(self, x, y, angle=0, pose=None, way=1):
        """pose is one of the three painted moves, and None is just standing there."""
        if pose:
            self.play(pose, 0.07, stay=True)
        elif self.playing:
            self.stop()
        turned, low = math.radians(angle), LOW[pose]
        self.mx, self.my, self.angle, self.flip = x, y, angle, way < 0
        self.x = x - low * math.sin(turned)
        self.z = self.y - y - low * math.cos(turned)


class Hall(Game):
    scene = "stage"
    moves = []
    raw, number = 0, 0

    def count(self, much):
        """The judge's number. It gets harder and harder to get closer to a ten, and 9.6 is what somebody from here got at state in 2016."""
        self.raw = max(0, self.raw + much)
        self.number = int(100 * (1 - math.exp(-self.raw / self.worth))) / 10
        for i, needs in enumerate(NUMBERS):
            if self.number >= needs:
                self.earn(i + 1)

    def hands(self):
        """If he's holding on right now."""
        return self.held("space") or self.mouse_down

    def splash(self, x, y, many=12):
        """Foam cubes fly out of the pit."""
        for _ in range(many):
            cube = Actor(random.choice(FOAM), x + random.randint(-20, 20), 286, z=286 - y, shadow=False, rolls=True)
            cube.toss(cube.x + random.randint(-95, 95), 330, random.uniform(0.6, 1), random.randint(50, 130))
            self.after(1, cube.remove)
        self.sound("foam")
