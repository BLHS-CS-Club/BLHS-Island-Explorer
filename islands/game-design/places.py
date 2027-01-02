"""The rooms of the game. Everything in them is there twice, as a drawing made of light and painted."""
import math

from minigame import Actor, Words, clamp
from pieces import RINGS

# how fast the color runs through the picture, and how wide one ring of it is
QUICK = 420
RING = 44
# and how long a piece of the drawing stays gold before the painting comes through
GILT = 0.34


class Prop(Actor):
    """One thing in a room. wx and wy are its middle and its bottom in the world, and whoever has the bigger order is in front."""

    def __init__(self, game, name, wx, wy, order=100, ready=False, far=1, does=None, film=0, **settings):
        self.name = name
        self.wx = wx
        self.wy = wy
        self.order = order
        self.ready = ready
        self.far = far
        self.does = does
        self.film = film
        self.home = (wx, wy)
        # what's far away goes by more slowly, counted from where its room begins
        self.base = game.origin
        self.turns = None
        self.beat = (wx * 7 + wy * 3) % 100 / 16
        self.world = game
        settings.setdefault("shadow", False)
        super().__init__(self.look(), 0, order, **settings)
        self.show()
        game.props.append(self)

    def look(self):
        if not self.ready:
            return self.name + "-line"
        return self.name + "-0" if self.film else self.name

    def show(self):
        self.x = self.wx - self.base - (self.world.eye - self.base) * self.far
        self.z = self.order - self.wy - self.world.lift * self.far

    def paint(self, flash=True):
        """The color gets here."""
        if not self.ready:
            self.ready = True
            self.picture = self.look()
            # it swells up for a moment. the clouds are too big for that
            if flash and "cloud" not in self.name:
                self.pop(1.04 if self.name.startswith("rock") else 1.12)

    def live(self, dt, t):
        """What it does by itself, once it's painted. In a drawing nothing moves."""
        kind = self.does and self.does[0]
        if self.film:
            self.picture = "%s-%d" % (self.name, int(t * self.does[-1] + self.beat) % self.film)
        if kind == "bobs":
            self.wy = self.home[1] + self.does[1] * math.sin(t * self.does[2] + self.beat)
        elif kind == "sways":
            self.angle = self.does[1] * math.sin(t * self.does[2] + self.beat)
        elif kind == "drifts":
            self.wx += self.does[1] * dt
            wide = self.does[2]
            if self.wx - self.home[0] > wide:
                self.wx -= wide
            elif self.wx - self.home[0] < -wide:
                self.wx += wide
        elif kind == "swims":
            self.wx += self.does[1] * dt
            self.wy = self.home[1] + 5 * math.sin(t * 0.9 + self.beat)
            if self.wx - self.home[0] > self.does[2]:
                self.wx = self.home[0] - self.does[2]


class Paper:
    """The picture behind a room: first the drawing, and then it breaks open and the painting is behind it."""

    def __init__(self, game, name, x0, ready=False):
        self.game = game
        self.name = name
        self.x0 = x0
        self.ready = ready
        # how far up a sky stays that doesn't go along
        self.still = None
        self.under = Actor(name if ready else name + "-line", 0, 342, layer="floor", shadow=False)
        self.bits = []
        self.show()

    def show(self):
        self.under.x = 320 + self.x0 - self.game.eye
        if self.still:
            self.under.x = 320
            self.under.z = -self.still
        elif self.name == "four":
            # three screens high, and it goes by more slowly than what's close
            self.under.z = -clamp(self.game.lift * 0.66, 0, 716)
        # the wave belongs to its room, so it goes along when the view slides on
        for bit in self.bits:
            bit[0].x = bit[3] + self.x0 - self.game.eye

    def remove(self):
        self.under.remove()
        for bit in self.bits:
            bit[0].remove()
        self.bits = []

    def paint(self):
        """Puts the pieces of the drawing over the painting. step() takes them away, ring after ring."""
        if self.ready:
            return
        self.ready = True
        self.under.picture = self.name
        dx = self.x0 - self.game.eye
        for i, (ring, x, y) in enumerate(RINGS.get(self.name, ())):
            one = Actor("%s-r%d" % (self.name, i), x + dx, 400 + ring, layer="floor", shadow=False)
            one.z = 400 + ring - y
            self.bits.append([one, 0.05 + ring * RING / QUICK, False, x])

    def step(self, gone):
        """gone is how many seconds ago the wave began."""
        for bit in list(self.bits):
            one, at, lit, _ = bit
            if gone < at:
                continue
            if not lit:
                # the front of the wave is the painting in gold leaf, half as big to save memory
                bit[2] = True
                one.picture = one.picture.replace("-r", "-g")
                one.scale = 2
            k = (gone - at) / GILT
            one.alpha = 1 if k < 0.35 else max(0, 1 - (k - 0.35) / 0.65)
            if k >= 1:
                one.remove()
                self.bits.remove(bit)


class Coin(Prop):
    """A paw coin. It turns, and whoever touches it has it."""

    def __init__(self, game, wx, wy, order=230):
        super().__init__(game, "coin", wx, wy, order, True, film=4, does=("turns", 9))
        # how fast it falls, for the ones that do
        self.drops = 0

    def live(self, dt, t):
        self.picture = "coin-%d" % (int(t * 8 + self.wx / 40) % 4)


class Counter:
    """How many coins he has, at the top on the left, under the list of keys from the start."""

    def __init__(self, game):
        self.coin = Actor("coin-0", 20, 74, layer="screen", shadow=False)
        self.text = Words("0", 33, 74, size=2, align="left", layer="screen")
        self.many = 0

    def more(self):
        self.many += 1
        self.text.text = str(self.many)
        self.coin.pop(1.3)

    def make_room(self, bodies, dt):
        """A friend up there would hang right over the number, so it goes to the right of him until he's gone."""
        x = max([20] + [b.x + 34 for b in bodies if b.alpha and -14 < b.x < 70 and 64 < b.y - b.z < 164])
        self.coin.x += clamp(x - self.coin.x, -500 * dt, 500 * dt)
        self.text.x = self.coin.x + 13
