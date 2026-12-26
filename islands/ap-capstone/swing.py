"""How he swings, falls and dives, without any pictures. x and y are the middle of his body.

SWING  Hold, and his thread flies to the next lamp ahead and gets shorter, so he swings. Let go, and he flies.
DIVE   In the pool there are no lamps. Hold is down, and let go is up and out of the water like a dolphin.
"""
import math

GRAVITY, FAR, SHORT, PULL = 720, 200, 104, 240          # how far his thread reaches, how short it gets, and how fast
SLOWEST, FASTEST, FLIES = 310, 380, 0.09                 # and how long the thread is in the air before it catches
LAMP, STREET, UP = 56, 244, 330                         # how high the lamps hang, and where the umbrellas are
MIDDLE, UPPER, LOWER = 144, 91, 197                     # over the middle he goes through the upper room, and there he goes through
HOUSE, GAP, THROUGH, STUCK = 190, 210, 0.46, 0.5
SEA, HALF, BOTTOM = 146, 168, 226                       # the pool: its top, and where the lower rooms begin


class Swinger:
    def __init__(self, x, y):
        self.x, self.y, self.vx, self.vy = x, y, 330, -100
        self.lamps = []
        self.lamp, self.long, self.again = None, 0, 0   # the lamp he hangs on, how long his thread is, and when he throws it again
        self.thrown, self.aims = 0, None                 # how far the thread is on its way there, from 0 to 1, and to which one
        self.wet, self.stuck, self.falls = False, 0, 0

    def reach(self):
        """The next lamp in front of him that his thread gets to."""
        for lx in self.lamps:
            if lx > self.x + 14:
                far = math.sqrt((lx - self.x) ** 2 + (LAMP - self.y) ** 2)
                return lx if far <= FAR + (50 if self.wet else 0) else None
        return None

    def step(self, dt, holding):
        """One moment. It gives back what just happened: "caught", "missed", "umbrella" or None."""
        what = None
        if self.stuck > 0:
            self.stuck -= dt
            return "up" if self.stuck <= 0 else None
        if holding and self.lamp is None:
            self.again -= dt
            if self.again <= 0:
                self.aims = self.reach()
                self.thrown += dt / FLIES
                if self.aims is None:
                    self.again, self.thrown, what = 0.2, 0, "missed"
                elif self.thrown >= 1:
                    self.lamp = self.aims
                    self.long, self.wet, what = math.sqrt((self.lamp - self.x) ** 2 + (LAMP - self.y) ** 2), False, "caught"
        if not holding:
            self.lamp, self.again, self.thrown = None, 0, 0
        self.vy += GRAVITY * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.lamp is not None:
            self.long = max(SHORT, self.long - PULL * dt)
            dx, dy = self.x - self.lamp, self.y - LAMP
            far = math.sqrt(dx * dx + dy * dy) or 1
            if far > self.long:
                nx, ny = dx / far, dy / far
                self.x, self.y = self.lamp + nx * self.long, LAMP + ny * self.long
                out = self.vx * nx + self.vy * ny
                if out > 0:
                    self.vx -= out * nx
                    self.vy -= out * ny
                fast = math.sqrt(self.vx ** 2 + self.vy ** 2)
                if abs(dx) < 26 and self.vx > 0 and fast < SLOWEST:
                    self.vx *= SLOWEST / max(fast, 1)
                    self.vy *= SLOWEST / max(fast, 1)
        fast = math.sqrt(self.vx ** 2 + self.vy ** 2)
        if fast > FASTEST:
            self.vx *= FASTEST / fast
            self.vy *= FASTEST / fast
        if self.y > STREET:
            self.y, self.vy, self.vx = STREET, -UP, max(self.vx * 0.7, 90)
            self.lamp, self.wet, self.stuck, what = None, True, STUCK, "umbrella"
            self.falls += 1
        return what

    def way(self, door, dots=7):
        """Where he would fly if he let go right now, and how high he would be at the next wall."""
        if self.vx < 40:
            return [], None
        t = (door - self.x) / self.vx
        if t <= 0:
            return [], None
        out = []
        for i in range(1, dots + 1):
            s = t * i / dots
            out.append((self.x + self.vx * s, self.y + self.vy * s + GRAVITY * s * s / 2))
        return out, out[-1][1]


def dive(y, vy, dt, holding, sea=SEA):
    """How high he is a moment later, and how fast he goes down."""
    if y > sea:
        vy += (1150 if holding else -1150) * dt
        vy = max(vy * math.exp(-1.4 * dt), -400)
    else:                                               # in the air he can point his nose down
        vy += (GRAVITY + (1700 if holding else 0)) * dt
    y += vy * dt
    if y > BOTTOM:
        y, vy = BOTTOM, min(vy, 0)
    if y < 40:
        y, vy = 40, 0
    return y, vy
