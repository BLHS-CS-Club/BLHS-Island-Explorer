"""Giants out of paper. Somebody stands inside of them, and everything up to the ears leans when that one leans."""
import math

from minigame import Actor, pictures

TURNS = 10                             # so many pictures until the panther has gone round once
pictures("faces.png", 32, 32, "face-thor face-boy-knit-hat face-girl-curls face-boy-backpack face-girl-goggles face-boy-red-hair", whole=True)
pictures("robe-turns.png", 184, 156, " ".join("robe-turn%d" % i for i in range(TURNS)), whole=True)
pictures("head-turns.png", 184, 96, " ".join("head-turn%d" % i for i in range(TURNS)), whole=True)
pictures("feet.png", 44, 16, "feet0 feet1 feet2 feet3", whole=True)

GROUND = 286
SHOULDER, OUT, ARM = 130, 36, 73       # how high the shoulders are, how far out, and how long an arm is
DOWN, UP, SLANT = 80, -49, 9.5         # an arm hangs like this, it's up like this, and in its picture it lies a little crooked
NECK = 142
WINDOW = 97                            # how high the window in the robe is


class Puppet:
    def __init__(self, who, x, y=GROUND, inside="thor"):
        self.who, self.x, self.y, self.z = who, x, y, 0
        self.lean, self.low, self.nod, self.arm, self.front = 0, 0, 0, [0, 0], 1
        self.face = Actor("face-" + inside, x, y, joint="middle", shadow=False)
        self.feet = Actor("feet0", x, y, joint="bottom", shadow=False)
        self.walked, self.was = 0, x
        self.robe = Actor("robe-" + who, x, y, joint="bottom")
        self.head = Actor("head-" + who, x, y, joint="bottom", shadow=False)
        self.arms = [Actor("arm-%s-l" % who, x, y, joint=(98, 19), shadow=False), Actor("arm-%s-r" % who, x, y, joint=(3, 19), shadow=False)]
        self.hung = []                                 # what got caught on it: (thing, how far out, how high, how much it's turned)
        self.settle()

    def spot(self, out, up):
        """Where something is that would be this far out and this high if it stood straight."""
        a = math.radians(self.lean)
        return self.x + out * math.cos(a) + up * math.sin(a), self.y - up * math.cos(a) + out * math.sin(a)

    def paw(self, side):
        a = math.radians(DOWN + (UP - DOWN) * self.arm[side])
        out = OUT + ARM * math.cos(a)
        return self.spot(out if side else -out, SHOULDER - self.low - ARM * math.sin(a))

    def settle(self):
        """Puts every part of it where it belongs."""
        self.walked, self.was = self.walked + abs(self.x - self.was), self.x
        self.feet.picture = "feet%d" % (int(self.walked / 9) % 4)
        self.put(self.feet, 0, 0, self.lean * 0.5, -0.3)
        self.put(self.face, -1, WINDOW - 0.3 * self.low, self.lean, -0.2)
        self.put(self.robe, 0, 7, self.lean, 0)
        self.put(self.head, 0, NECK - self.low, self.lean + self.nod, 0.1)
        for side, arm in enumerate(self.arms):
            a = DOWN + (UP - DOWN) * self.arm[side]
            self.put(arm, OUT if side else -OUT, SHOULDER - self.low, self.lean + (a - SLANT if side else SLANT - a), 0.2)
        for thing, out, up, turned in self.hung:       # what hangs on it goes around with it, and what's on its chest is behind it then
            self.put(thing, out * self.front, up - self.low, self.lean + self.nod + turned * self.front, 0.3 if self.front > 0 or abs(out) > 30 else -0.4)

    def put(self, thing, out, up, angle, front):
        x, y = self.spot(out, up)
        thing.x, thing.y, thing.z, thing.angle = x, self.y + front, self.y + front - y, angle

    def turns(self, k):
        """How far it has gone round, from 0 to 1. The robe flies, and for a moment you see its back."""
        i = int(k * TURNS) if 0 <= k < 1 else 0
        self.front = math.cos(2 * math.pi * i / TURNS)
        self.robe.picture, self.head.picture = ("robe-turn%d" % i, "head-turn%d" % i) if i else ("robe-" + self.who, "head-" + self.who)
        self.face.alpha = 1 if i < 2 or i > 8 else 0

    def parts(self):
        return [self.feet, self.face, self.robe, self.head] + self.arms + [h[0] for h in self.hung]

    def all(self, **how):
        for one in self.parts():
            for name, value in how.items():
                setattr(one, name, value)

    def remove(self):
        for one in self.parts():
            one.remove()

    def sways(self, beat):
        """It walks along with the music."""
        self.lean, self.nod, self.low = 5 * math.sin(beat), 4 * math.sin(beat * 2), 4 * abs(math.sin(beat))
        self.arm = [0.12 + 0.12 * math.sin(beat), 0.12 - 0.12 * math.sin(beat)]
        self.settle()

    def hop(self, high=16, seconds=0.3):
        self.low = -4


def fade(game, thing, to, seconds):
    """Lets it come in or go away."""
    def slowly():
        was, t = thing.alpha, 0
        while t < seconds:
            t += game.dt
            thing.alpha = was + (to - was) * min(1, t / seconds)
            yield
    return game.run(slowly())
