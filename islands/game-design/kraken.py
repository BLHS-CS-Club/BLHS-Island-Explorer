"""The kraken: a head, two eyes that follow somebody, and arms that bend like real ones."""
import math

from minigame import Actor, clamp

GOLD = "#ffe28c"


def pulls(a, b, c):
    """One pull as two, one for each half of the way."""
    return tuple((p[0] + (b[0] - p[0]) * 2 / 3, p[1] + (b[1] - p[1]) * 2 / 3) for p in (a, c))


def along(a, b, c, many):
    """Points on a bent line from a to c, equally far apart. b is where it's pulled to, one point or two."""
    if len(b) == 2 and not isinstance(b[0], tuple):
        b = pulls(a, b, c)
    (x1, y1), (x2, y2) = b
    pts, out = [], []
    far = [0]
    for i in range(17):
        t = i / 16
        u = 1 - t
        k0, k1, k2, k3 = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
        pts.append((k0 * a[0] + k1 * x1 + k2 * x2 + k3 * c[0], k0 * a[1] + k1 * y1 + k2 * y2 + k3 * c[1]))
        if i:
            far.append(far[-1] + math.sqrt((pts[i][0] - pts[i - 1][0]) ** 2 + (pts[i][1] - pts[i - 1][1]) ** 2))
    i = 1
    for n in range(many):
        want = far[-1] * n / (many - 1)
        while i < 16 and far[i] < want:
            i += 1
        k = (want - far[i - 1]) / ((far[i] - far[i - 1]) or 1)
        (x0, y0), (x1, y1) = pts[i - 1], pts[i]
        out.append((x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, math.degrees(math.atan2(y1 - y0, x1 - x0)) + 90))
    return out


class Arm:
    """One arm out of slices. bend(root, pull, tip) puts it somewhere.

    With low it lies on the ground: it begins at low, under the splash, and every slice is as far in front as the ground it lies on.
    """

    def __init__(self, order=50, ready=False, many=14, flip=False, layer=None):
        self.order = order
        self.ready = ready
        self.many = many
        self.parts = []
        for i in range(many):
            name = "tip" if i == many - 1 else "arm%d" % min(3, i * 4 // (many - 1))
            one = Actor(name if ready else name + "-line", -99, order + i * 0.01, joint="middle", shadow=False, flip=flip, layer=layer)
            one.name = name
            self.parts.append(one)
        self.at = ((0, 0), (0, 0), (0, 0))
        self.low = None
        self.spots = []

    def bend(self, root, pull, tip, order=None, low=None):
        self.at = (root, pull, tip)
        self.low = low
        if order is not None:
            self.order = order
        self.spots = along(root, pull, tip, self.many)
        for i, (x, y, angle) in enumerate(self.spots):
            one = self.parts[i]
            one.x = x
            one.y = self.order + i * 0.01
            if low is not None:
                k = (i - 3) / (self.many - 4)
                one.y = low + i * 0.01 if k <= 0 else low + 2 + (self.order - low - 2) * k + i * 0.01
            # a slice is 26 high and turns round its middle
            one.z = one.y - y - (19 if i == self.many - 1 else 13)
            one.angle = angle

    def paint(self, i=None):
        """The color runs along him, one slice after the other. Without i it's all of him at once."""
        for n, one in enumerate(self.parts):
            if (i is None or n == i) and one.picture.endswith("-line"):
                one.picture = one.name
                one.flash("#7df0d4")
        self.ready = self.ready or i is None or i >= self.many - 1

    def tint(self, color):
        for one in self.parts:
            one.tint = color

    def fade(self, alpha):
        for one in self.parts:
            one.alpha = alpha

    def remove(self):
        for one in self.parts:
            one.remove()
        self.parts = []


class Face:
    """His head. look(x, y) turns his eyes there."""

    def __init__(self, x, y, order=40, ready=False):
        self.x = x
        self.y = y
        self.order = order
        self.ready = ready
        self.head = Actor("face" if ready else "whole-face-line", x, order, shadow=False)
        self.eyes = [Actor("pupil", x, order + 0.02, shadow=False, alpha=1 if ready else 0) for i in range(2)]
        self.gaze = [0, 0]
        self.hurt = 0
        self.put(x, y)

    def put(self, x, y):
        self.x = x
        self.y = y
        self.head.x = x
        self.head.z = self.order - y
        for i, eye in enumerate(self.eyes):
            eye.x = x + (-35, 32)[i] + self.gaze[0]
            eye.z = self.order - (y - 37 + self.gaze[1])

    def comes(self, y, water):
        """He comes up out of the water, and what's under it isn't there. y is where he would end."""
        n = clamp(math.ceil((water - y + 122) / 15.25), 0, 8)
        self.y = y
        self.head.alpha = 1 if n else 0
        if n:
            if self.head.picture != "rise-%d" % (n - 1):
                self.head.picture = "rise-%d" % (n - 1)
            self.head.z = self.order - (y - 122 + round(122 * n / 8))

    def look(self, x, y, dt):
        dx, dy = x - self.x, y - (self.y - 50)
        far = math.sqrt(dx * dx + dy * dy) or 1
        k = min(1, dt * 7)
        self.gaze[0] += (dx / far * 8 - self.gaze[0]) * k
        self.gaze[1] += (dy / far * 6 - self.gaze[1]) * k

    def paint(self):
        if not self.ready:
            self.ready = True
            self.head.picture = "face"
            self.head.flash(GOLD)
            for eye in self.eyes:
                eye.alpha = 1

    def ouch(self, on):
        self.head.picture = "ouch" if on else "face" if self.ready else "whole-face-line"
        for eye in self.eyes:
            eye.alpha = 0 if on or not self.ready else 1

    def remove(self):
        for one in [self.head] + self.eyes:
            one.remove()
