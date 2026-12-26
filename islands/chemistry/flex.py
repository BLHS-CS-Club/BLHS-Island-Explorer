"""The flex is the wide part of the hallway where class happens, with a big window, a black table and shelves on both sides."""
import random

from minigame import Actor, Game, clamp

LEFT, RIGHT, LINE = 100, 540, 290                      # where Thor runs
AISLE = 270                                            # where everybody else comes through
GLASS = (134, 34, 372, 152)                            # the big window


def mix(a, b, much):
    """A color between two others."""
    much = clamp(much, 0, 1)
    return "#" + "".join("%02x" % int(int(a[i:i + 2], 16) * (1 - much) + int(b[i:i + 2], 16) * much) for i in (1, 3, 5))


class Flex(Game):
    scene = "stage"
    bounds = (LEFT, LINE, RIGHT, LINE)
    stops = ()                                         # with these an arrow key takes him to the next one, without them he runs
    windows = (GLASS,)
    painted = [("floor", 0, 238, 640, 62), ("shelf", 6, 32, 92, 208), ("shelf", 542, 32, 92, 208), ("window",) + GLASS]

    def furnish(self):
        """The table is a thing of its own, so people can stand behind it. And Thor is in front of it."""
        self.table = Actor("lab_table", 320, 260, z=-2, shadow=False)
        self.thor = Actor("thor", 320, LINE, speed=250, go=320)
        self.was = self.said = None
        self.told = 0
        for i in range(14):
            self.run(self.rains(Actor("rain", 0, 0, layer="behind", shadow=False, alpha=0.6)))

    def shelves(self, picture, **settings):
        """Twelve jars, one for each molecule."""
        return [Actor(picture, (31, 69, 571, 609)[i % 4], (89, 145, 201)[i // 4], shadow=False, **settings) for i in range(12)]

    def rains(self, drop):
        """It always rains out there."""
        x, y, wide, tall = GLASS
        while True:
            drop.x, drop.y = x + random.randint(0, wide + 80), y
            yield random.uniform(0, 0.4)
            yield drop.glide(drop.x - 90, y + tall + 18, 0.5)

    def steer(self, dt):
        """Thor runs with the arrow keys, or to where the mouse is. True once he's there."""
        t = self.thor
        if self.arrows[0] and not self.stops:
            t.go = clamp(t.x + self.arrows[0] * t.speed * dt, LEFT, RIGHT)
        elif self.was and self.mouse and self.mouse != self.was:
            t.go = clamp(self.mouse[0], LEFT, RIGHT)
        self.was = self.mouse
        return t.toward(t.go, LINE, t.speed * dt)

    def step(self, key):
        way = {"left": -1, "right": 1}.get(key, 0)
        ahead = [x for x in self.stops if (x - self.thor.go) * way > 10]
        if ahead:
            self.thor.go = min(ahead, key=lambda x: abs(x - self.thor.go))

    def top_line(self, text, sub=None):
        """What there is to do right now and how far he is. It stays at the top for as long as it's true."""
        if self.time >= self.told and (text, sub) != self.said:
            self.said = text, sub
            self.call(text, sub)

    def tell(self, text, sub=None, seconds=3):
        """Something new. It stands there for a moment, and then the line is back."""
        self.told, self.said = self.time + seconds, None
        self.call(text, sub)

    def time_up(self):
        if self.clock is not None:
            self.clock = None
            self.call()
            self.run(self.ending())
