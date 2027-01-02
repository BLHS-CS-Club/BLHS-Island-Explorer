"""The chalk line, how somebody rides on it, and the graphs made of dots."""
import math

from minigame import Actor, Line, Words, clamp

GRID = 4                                               # the line knows how high it is every four pixels
TOP, LOW = 126, 246                                    # the highest and the lowest the chalk can go
ROOF = 124                                             # and the highest he flies
TRAY = 270                                             # so far down he falls, and there the gulls catch him
FALLS = 420                                            # how fast he falls when there's no line under him
KICK = 1.6                                             # he takes off faster than he rolls, or he never gets over the rain
# what it's called, how wide it is, how high it is, and its height on the way through it, from 0 to 1
GRAPHS = {
    "y = x": (190, 100, lambda t: t),
    "y = -x": (190, 100, lambda t: -t),
    "y = |x|": (340, 96, lambda t: abs(2 * t - 1) - 1),
    "y = -|x|": (340, 96, lambda t: 1 - abs(2 * t - 1)),
    "y = x^2": (380, 74, lambda t: (2 * t - 1) ** 2 - 1),
    "y = -x^2": (380, 74, lambda t: 1 - (2 * t - 1) ** 2),
    "y = sin x": (380, 84, lambda t: math.sin(2 * math.pi * t) / 2),
    "y = x^3": (330, 90, lambda t: ((2 * t - 1) ** 3 + 1) / 2),
}
ROUND = 72                                             # how big the circle is, from its middle to the line


class Chalkline:
    """The line. It knows how high it is everywhere, and where there is none."""

    def __init__(self, x, y):
        self.high = [y]                                # its height at 0, 4, 8 and so on, or None where it rains
        self.last = x, y
        self.parts = []

    def draw_to(self, x, y):
        """It goes on to here. With None for y the chalk only slides along."""
        x0, y0 = self.last
        while len(self.high) * GRID <= x:
            k = (len(self.high) * GRID - x0) / max(x - x0, 0.001)
            self.high.append(None if y is None or y0 is None else y0 + (y - y0) * k)
        self.last = x, y
        if y is None:
            return
        # it's made of short parts, so the sponge can take one after the other away
        part = self.parts[-1] if self.parts and y0 is not None else None
        if part is None or part.points[-1][0] - part.points[0][0] > 48:
            part = Line([part.points[-1] if part else (x, y) if y0 is None else (x0, y0)], "#f4f1e6", 3, layer="floor")
            self.parts.append(part)
        if x - part.points[-1][0] >= 6:
            part.points.append((round(x, 1), round(y, 1)))

    def at(self, x):
        """How high it is there, or None."""
        i = int(x // GRID)
        if i < 0 or i + 1 >= len(self.high) or self.high[i] is None or self.high[i + 1] is None:
            return None
        k = x / GRID - i
        return self.high[i] * (1 - k) + self.high[i + 1] * k

    def slope(self, x):
        a, b = self.at(x - 6), self.at(x + 6)
        return 0 if a is None or b is None else (b - a) / 12

    def wipe(self, x):
        """Takes away what's to the left of this."""
        while self.parts and self.parts[0].points[-1][0] < x:
            self.parts.pop(0).remove()


class Ride:
    """Somebody who rolls along the line, and flies where it stops or falls away under him."""

    def __init__(self, line, x, y, speed=150, push=0, cruise=160):
        self.line = line
        self.x, self.y = x, y
        self.speed = speed
        self.push = push                               # how much faster the dots make him
        self.vx, self.vy = speed, 0
        self.tilt = 0
        self.where = "line"                            # or "air", "ring" or "gulls"
        self.ring = None                               # the middle of the circle he's going to ride round
        self.way = 0                                   # how far round he is, from 0 to 1
        self.cruise = cruise                           # how fast he rolls when it's flat
        self.power = False                             # on the last hill only the dots make him faster
        self.leap = None                               # how fast he takes off at the next wet place

    def step(self, dt):
        self.push -= self.push * 0.5 * dt
        if self.where == "line":
            self.roll(dt)
        elif self.where == "air":
            self.fly(dt)
        elif self.where == "ring":
            return self.go_round(dt)
        else:
            self.get_carried(dt)
        if self.ring and self.x >= self.ring[0]:
            self.where, self.way = "ring", 0
        lean = math.degrees(math.atan2(self.vy, self.vx))
        self.tilt += (lean - self.tilt) * min(1, dt * (14 if self.where == "line" else 4))

    def go_round(self, dt):
        """Once round the circle, and he hangs upside down at the top."""
        self.way += dt / 1.5
        k = 2 * math.pi * min(self.way, 1)
        self.x, self.y = self.ring[0] + ROUND * math.sin(k), self.ring[1] + ROUND * math.cos(k)
        self.tilt = -math.degrees(k)
        if self.way >= 1:
            self.where, self.ring, self.speed, self.tilt, self.vy = "line", None, 260, 0, 0

    def roll(self, dt):
        slope = self.line.slope(self.x)
        flat = 1 / math.sqrt(1 + slope * slope)
        if not self.power:
            self.speed += (260 * slope * flat - 0.9 * (self.speed - self.cruise - self.push)) * dt
            self.speed = clamp(self.speed, self.cruise * 0.78, 380)
        x, falls = self.x + self.speed * flat * dt, self.y + self.vy * dt + FALLS * dt * dt / 2
        floor = self.line.at(x)
        if floor is None or floor > falls + 0.8:
            self.where = "air"
            if floor is None and self.leap:
                self.vx, self.vy = self.leap
                self.leap = None
            return self.fly(dt)
        self.vx, self.vy = self.speed * flat, clamp((floor - self.y) / dt, -400, 400)
        self.x, self.y = x, floor

    def fly(self, dt):
        under = self.line.at(self.x)
        # a line that begins a little too high still catches him
        above = under is None or self.y <= under + 20
        self.vy += FALLS * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        floor = self.line.at(self.x)
        if above and floor is not None and self.y >= floor:
            slope = self.line.slope(self.x)
            flat = 1 / math.sqrt(1 + slope * slope)
            self.speed = clamp((self.vx + self.vy * slope) * flat, 110, 380)
            self.y = floor
            self.vy = self.speed * flat * slope
            self.where = "line"

    def get_carried(self, dt):
        """He fell off. Three gulls carry him along until there's a line over him, and throw him back up."""
        self.x += 140 * dt
        self.y += (TRAY - 26 - self.y) * 3 * dt
        self.vx, self.vy = 140, 0
        up, on = self.line.at(self.x + 70), self.line.at(self.x + 110)
        if up is not None and on is not None:
            self.vy = (up - 14 - self.y) / 0.5 - FALLS / 4
            self.where = "air"


def jump(ride, start):
    """How fast he takes off when the line stops at start, and the spots he flies through."""
    ghost = Ride(ride.line, ride.x, ride.y, ride.speed, ride.push, ride.cruise)
    ghost.where, ghost.vx, ghost.vy = ride.where, ride.vx, ride.vy
    for _ in range(120):
        ghost.step(1 / 30)
        if ghost.x > start - 6:
            break
    # he never flies so high that his ears are behind the signs on top, and a line that's nearly flat still throws him a little
    vx, vy = ghost.vx * KICK, clamp(ghost.vy * KICK, -math.sqrt(2 * FALLS * max(ghost.y - ROOF, 6)), -60)
    spots, seconds = [], 0
    while ghost.y + vy * seconds + FALLS * seconds ** 2 / 2 < LOW:
        spots.append((ghost.x + vx * seconds, ghost.y + vy * seconds + FALLS * seconds ** 2 / 2))
        seconds += 24 / vx
    return (vx, vy), spots


def graph(name, x, y):
    """The spots of one of the graphs. It begins close to y, but all of it has to fit in the picture."""
    wide, size, high = GRAPHS[name]
    heights = [high(n / 20) for n in range(21)]
    y = clamp(y, TOP + 10 + max(heights) * size, LOW - 10 + min(heights) * size)
    many = int(wide / 38)
    return [(x + wide * n / many, y - high(n / many) * size) for n in range(many + 1)]


class Dots:
    """The dots of a graph. The chalk lights them, and Thor collects the ones that are lit."""

    def __init__(self, name, spots):
        self.name = name
        self.dots = [Actor("dot", x, y, joint="middle", layer="floor", shadow=False) for x, y in spots]
        self.x, self.ends = spots[0][0], spots[-1][0]
        self.next = 0                                  # the first dot the chalk hasn't got to
        self.lit = 0                                   # how many the chalk went through
        self.behind = 0                                # the first one Thor hasn't got to
        self.got = 0
        self.words = []
        self.over = False

    def touch(self, x, y, near=22):
        """The chalk is here now. A dot it goes past closely lights up and sits down on the line."""
        while self.next < len(self.dots) and self.dots[self.next].x <= x:
            dot = self.dots[self.next]
            if abs(dot.y - y) < near:
                dot.picture = "dot_lit"
                dot.y = y
                dot.pop(1.4)
                self.lit += 1
            else:
                dot.alpha = 0.35
            self.next += 1
            if self.lit == len(self.dots) and self.name in GRAPHS:
                self.write()

    def passed(self, x, y):
        """Thor is here now. Gives back the dots he got."""
        got = []
        while self.behind < len(self.dots) and self.dots[self.behind].x <= x:
            dot = self.dots[self.behind]
            if dot.picture == "dot_lit" and abs(dot.y - y) < 44:
                got.append(dot)
                self.got += 1
            dot.remove()
            self.behind += 1
        return got

    @property
    def whole(self):
        return self.got == len(self.dots)

    def write(self):
        """Its equation, under the line or so high that Thor fits through below it."""
        text, _, small = self.name.partition("^")
        middle = self.dots[len(self.dots) // 2].y
        x, y = (self.x + self.ends) / 2, middle + (52 if middle < 205 else -112)
        self.words = [Words(text, x, y, 2, "#ffe9a8", layer="floor")]
        if small:
            self.words.append(Words(small, x + 5 * len(text), y - 7, 1, "#ffe9a8", layer="floor"))

    def remove(self):
        for one in self.dots + self.words:
            one.remove()


def hill(x, most):
    """The dots of y = 2^x. Every number is twice as big as the one before it, and that's how high it hangs."""
    return [(x + 52 * n, LOW - 1.85 * 2 ** n) for n in range(most + 1)]


def down(x, y, wide=230):
    """A smooth way down from y to the lowest spot."""
    return [(x + wide * n / 6, y + (LOW - y) * (1 - math.cos(math.pi * n / 6)) / 2) for n in range(7)]

