"""Drawing with a finger on a foggy window: the finger, the line it leaves, and what that line looks like."""
import math

from minigame import Actor, Line, clamp
from known import KNOWN

# a line this close to the outline counts in full, and from this far away it doesn't count anymore
SHARP, REACH = 5, 24
# a line that runs another way than the outline counts as if it were that much further away
TURN = 26
# this many times as much line as the thing has is still fine. A scribble has more
PLENTY = 1.7
# a line in the middle of the thing costs a bit, and one next to it all of it
INSIDE = 0.45
# a drawing that looks this much is worth something, and like this it's worth everything
LEAST, MOST = 0.5, 0.86
# how much it costs when it looks more like a plain loop
LOOP = 3.2


def far(ax, ay, bx, by):
    return math.sqrt((bx - ax) ** 2 + (by - ay) ** 2)


def long(lines):
    """How long some lines are together."""
    return sum([far(*a, *b) for line in lines for a, b in zip(line, line[1:])])


def steps(lines, step=8):
    """Points in even steps along some lines, each one with the way the line runs there: (x, y, right, down)."""
    out = []
    for line in lines:
        dots, wait = [line[0]], step
        for i in range(1, len(line)):
            (ax, ay), (bx, by) = line[i - 1], line[i]
            much = far(ax, ay, bx, by)
            while much and wait <= much:
                dots.append((ax + (bx - ax) * wait / much, ay + (by - ay) * wait / much))
                wait += step
            wait -= much
        last = len(dots) - 1
        for i in range(last + 1 if last else 0):
            (ax, ay), (bx, by) = dots[max(0, i - 2)], dots[min(last, i + 2)]
            much = far(ax, ay, bx, by) or 1
            out.append((dots[i][0], dots[i][1], (bx - ax) / much, (by - ay) / much))
    return out


def frame(dots):
    """The box round some points: left, top, how wide and how tall."""
    left, top = min([d[0] for d in dots]), min([d[1] for d in dots])
    return left, top, max([d[0] for d in dots]) - left + 0.1, max([d[1] for d in dots]) - top + 0.1


def fits(mine, way, x, y, across, up, tilt):
    """How well a drawing fits one way to draw a thing whose feet are at x and y, from 0 to 1.

    Then come how far the thing should move to fit better, and how much bigger it should be."""
    marks, left, top, wide, tall, spots = way
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    k, middle = clamp((across + up) / 2, 0.6, 1.1), (top + 28) / 2
    found = [0] * len(marks)
    clean = count = right = down = grow = whole = 0
    for px, py, dx, dy in mine:
        # where that spot is on the thing itself, which stands straight and has its own size
        ax, ay = px - x, py - y
        ax, ay = (ax * c + ay * s) / across, (ay * c - ax * s) / up
        col, row = int((ax - left) / 8), int((ay - top) / 8)
        if ax < left or ay < top or col >= wide or row >= tall:
            count += 1
            continue
        i = spots[row * wide + col]
        free = i > 127
        i &= 127
        mx, my, r, d = marks[i]
        ox, oy = ax - mx, ay - my
        beside, off = ox * r + oy * d, abs(ox * d - oy * r)
        if abs(beside) > 7:
            off = math.sqrt(off * off + (abs(beside) - 7) ** 2)
        off *= k
        u, v = (dx * c + dy * s) / across, (dy * c - dx * s) / up
        # a click that only makes a dot goes no way at all
        away = off + TURN * (1 - abs(r * u + d * v) / (math.sqrt(u * u + v * v) or 1))
        much = clamp((REACH - away) / (REACH - SHARP), 0, 1)
        if much:
            for n in (i - 1, i, i + 1):
                if 0 <= n < len(found) and much > found[n]:
                    found[n] = much
            clean += much
            count += 1
            whole += much
            right += much * ox
            down += much * oy
            grow += much * ((ax * mx + (ay - middle) * (my - middle)) / (mx * mx + (my - middle) ** 2 + 60) - 1)
        else:
            count += INSIDE if free and off > 9 else 1
    if whole < 4:
        return 0, 0, 0, 0
    seen, clean = sum(found) / len(found), clean / count
    much = 2 * seen * clean / (seen + clean) * min(1, PLENTY * len(marks) * 11 / (len(mine) * 8))
    ox, oy = right / whole * across, down / whole * up
    return much, ox * c - oy * s, oy * c + ox * s, grow / whole


def looks_like(lines, name, place=None, size=1):
    """How much some lines look like a thing. It takes a few moments, so there's a yield after every bit of work, and then comes
    (how much from 0 to 1, x and y of its feet, how big, how tilted).

    place is where its feet should be, and then it can't be far away from there. Without a place it can be anywhere."""
    mine = steps(lines)
    best = 0, 0, 0, 1, 0
    if len(mine) < 6:
        yield best
        return
    left, top, wide, tall = frame(mine)
    for way in KNOWN[name]:
        a, b, w, t = frame(way[0])
        same = clamp(math.sqrt(wide * tall / w / t), 0.55, 1.6)
        for tilt in (0, 15, -15):
            x, y, k = left + wide / 2 - (a + w / 2) * same, top + tall / 2 - (b + t / 2) * same, same
            for turn in range(3):
                if place:
                    x, y = clamp(x, place[0] - 34, place[0] + 34), clamp(y, place[1] - 30, place[1] + 30)
                    k = clamp(k, 0.72 * size, 1.4 * size)
                much, right, down, grow = fits(mine, way, x, y, k, k, tilt)
                if much > best[0]:
                    best = much, x, y, k, tilt
                x, y, k = x + right, y + down, clamp(k * (1 + grow), 0.5, 1.7)
                if not much:
                    break
            yield
    # a bit wider or taller than it should be is still the same thing
    much, x, y, k, tilt = best
    if 0.2 < much < 0.95:
        for way in KNOWN[name]:
            for across, up in ((1.15, 0.9), (0.88, 1.12)):
                more = fits(mine, way, x, y, k * across, k * up, tilt)[0]
                if more > best[0]:
                    best = more, x, y, k, tilt
            for turn in (8, -8):
                more = fits(mine, way, x, y, k, k, tilt + turn)[0]
                if more > best[0]:
                    best = more, x, y, k, tilt + turn
            yield
    yield best


def reads(lines, name, place=None, size=1):
    """Like looks_like, but with 0 to 100 percent, and a plain loop round everything isn't worth much."""
    for best in looks_like(lines, name, place, size):
        yield
    much = best[0]
    mine = steps(lines)
    if much > LEAST:
        left, top, wide, tall = frame(mine)
        # a balloon is round, so there only a box is wrong
        loop = max([fits(mine, way, left + wide / 2, top + tall, wide / 100, tall / 100, 0)[0] for way in KNOWN["loop"][name == "balloon":]])
        much -= LOOP * max(0, loop - much)
        yield
    yield (int(100 * clamp((much - LEAST) / (MOST - LEAST), 0, 1)),) + best[1:]


def path(name, x, y, size=1, tilt=0):
    """The outline of a thing as points on the screen, with its feet at x and y."""
    c, s = math.cos(math.radians(tilt)) * size, math.sin(math.radians(tilt)) * size
    out = [(x + a * c - b * s, y + b * c + a * s) for a, b, r, d in KNOWN[name][0][0]]
    return out + out[:1]


class Rail:
    """The way his finger goes round one kid with the keys: the lines of the outline one after the other, and how far he is."""

    def __init__(self, pieces):
        self.pieces = pieces
        self.n = 0                             # which line of it
        self.at = 0                            # how many points of that line he has
        self.way = 1                           # a line that closes can go round the other way
        self.key = None                        # the arrow key that pushes it on right now
        self.slips = 0
        self.whole = False                     # he went all the way

    def closes(self):
        """Does the line end where it starts?"""
        piece = self.pieces[self.n]
        return far(*piece[0], *piece[-1]) < 20

    def dot(self, at):
        piece = self.pieces[self.n]
        return piece[int(at * self.way) % len(piece) if self.closes() else int(clamp(at, 0, len(piece) - 1))]

    def ahead(self, more=0):
        """Which way the line goes from here, or from a bit further on."""
        a = self.dot(self.at + more)
        # where a line closes two points lie on top of each other, so he looks a bit further there
        for further in (2, 3, 4, 5):
            b = self.dot(self.at + more + further)
            dx, dy = b[0] - a[0], b[1] - a[1]
            if abs(dx) + abs(dy) > 4:
                break
        much = math.sqrt(dx * dx + dy * dy)
        if not much:
            # the end of an open line
            a, b = self.dot(self.at - 2), self.dot(self.at)
            dx, dy = b[0] - a[0], b[1] - a[1]
            much = math.sqrt(dx * dx + dy * dy) or 1
        return dx / much, dy / much

    def best_key(self):
        """The arrow key that goes along the line. It stays the same one as long as it still pushes well, so nobody has to change all the time."""
        dx, dy = self.ahead()
        much = {"right": dx, "left": -dx, "down": dy, "up": -dy}
        if not self.key or much[self.key] < 0.4:
            self.key = max(("right", "left", "down", "up"), key=lambda k: much[k])
        return self.key

    def pushed(self, ax, ay, steps):
        """An arrow key is down. True when that moves it on."""
        if self.whole or not (ax or ay):
            return False
        dx, dy = self.ahead()
        if not self.at and self.closes() and ax * dx + ay * dy < 0.2:
            # at the start he can go round either way
            self.way = -self.way
            dx, dy = self.ahead()
            if ax * dx + ay * dy < 0.5:
                self.way = -self.way
            self.key = None
            dx, dy = self.ahead()
        if ax * dx + ay * dy < 0.2:
            return False
        a, b = self.dot(self.at), self.dot(self.at + 1)
        self.at += steps / max(3, far(*a, *b))
        piece = self.pieces[self.n]
        if self.at >= len(piece) - (not self.closes()):
            self.at, self.way, self.key = 0, 1, None
            self.n += 1
            if self.n == len(self.pieces):
                self.n, self.whole = 0, True
        return True

    def slip(self, ax, ay):
        """An arrow key that doesn't fit. His finger slides back a bit."""
        for more in (0, 1, 2):
            dx, dy = self.ahead(more)
            if ax * dx + ay * dy > 0.1:
                return False
        if not self.at:
            return False
        self.at = max(0, self.at - 2)
        self.slips += 1
        return True


class Finger(Actor):
    """His finger on the window. It follows the mouse, or the arrow keys when he used those last.

    The keys push it, so it needs a moment to get going. Space puts it on the glass and takes it off."""
    speed = 190

    def __init__(self, picture, tip, area, mouse, **settings):
        Actor.__init__(self, picture, layer="front", shadow=False, **settings)
        self.off, self.area, self.still = tip, area, mouse
        self.keys, self.pressed = False, None
        self.known = False                     # he touched the mouse or the keys once, so the game knows which one he uses
        self.down = False                      # Space or a short click left it on the glass
        self.goes = [0, 0]
        self.flies = False
        self.rail = None                       # which outline it sticks to
        self.touch(440, 214)

    def touch(self, x, y):
        """Its tip goes to this spot."""
        self.tip = x, y
        self.x, self.y = x + self.off[0], y + self.off[1]

    def follow(self, game, dt, rail=None, shift=0, rest=None):
        """Moves it. True while it touches the glass. rail is the outline it sticks to when he uses the keys, and rest is where it waits then."""
        ax, ay = game.arrows
        mouse = game.mouse
        self.flies = False                     # with the keys it's still on its way to the snowflakes
        self.rail = None
        if ax or ay:
            self.keys, self.known, self.still = True, True, mouse
        elif mouse and mouse != self.still:
            self.keys, self.known, self.still = False, True, mouse
        left, top, right, bottom = self.area
        if not self.keys and mouse and self.known:
            self.goes = [0, 0]
            self.touch(clamp(mouse[0], left, right), clamp(mouse[1], top, bottom))
            return self.down or game.mouse_down
        if self.down and rail:
            self.rail = rail
            self.slides(ax, ay, dt, rail, shift)
            return True
        if rest and not self.down:
            # it waits next to them, so nobody's face is behind his hand
            k = min(1, dt * 7)
            self.goes = [0, 0]
            self.touch(self.tip[0] + (rest[0] - self.tip[0]) * k, self.tip[1] + (rest[1] - self.tip[1]) * k)
            return False
        slow = 0.71 if ax and ay else 1
        for i, way in enumerate((ax, ay)):
            self.goes[i] += (way * slow * self.speed - self.goes[i]) * min(1, dt * 14)
        self.touch(clamp(self.tip[0] + self.goes[0] * dt, left, right), clamp(self.tip[1] + self.goes[1] * dt, top, bottom))
        return self.down

    def slides(self, ax, ay, dt, rail, shift):
        """The keys can't draw a curve. So his finger stays on the snowflakes, and a key that points along them pushes it on."""
        x, y = rail.dot(rail.at)
        if far(self.tip[0] - shift, self.tip[1], x, y) < 20:
            rail.pushed(ax, ay, self.speed * dt)
            x, y = rail.dot(rail.at)
        # his hand shakes a little, so it's still a drawing
        x, y = x + shift + 2.5 * math.sin(rail.at * 0.9), y + 2.5 * math.cos(rail.at * 0.7)
        k = min(1, dt * 20)
        self.flies = far(self.tip[0], self.tip[1], x, y) > 14
        self.touch(self.tip[0] + (x - self.tip[0]) * k, self.tip[1] + (y - self.tip[1]) * k)


class Drawing(Line):
    """The line his finger leaves in the fog. The dark night shows through it, and water runs down from it."""

    def __init__(self, color="#13264a", wide=6, **settings):
        Line.__init__(self, [], color, wide, alpha=0.92, **settings)
        self.drops = []

    @property
    def lines(self):
        """What he drew, each line as a list of points."""
        out = [[]]
        for dot in self.points:
            if dot:
                out[-1].append(dot)
            elif out[-1]:
                out.append([])
        return [line for line in out if len(line) > 1]

    def becomes(self, dots, seconds=0.2):
        """It pulls itself together: every point slides to the outline of what it should have been."""
        lines = [line[::2] + line[-1:] for line in self.lines]
        ways = []
        for line in lines:
            ways.append([min(dots, key=lambda d: (d[0] - x) ** 2 + (d[1] - y) ** 2) for x, y in line])
            yield
        n = int(seconds * 60)
        for i in range(1, n + 1):
            k = i / n
            k *= k
            out = []
            for line, way in zip(lines, ways):
                out += [(x + (a - x) * k, y + (b - y) * k) for (x, y), (a, b) in zip(line, way)] + [None]
            self.points = out
            self.wide = 6 + 3 * k
            yield

    def runs_down(self, seconds=0.9):
        """Nobody can tell what it is, so it runs down the window like water."""
        lines = [line[::3] + line[-1:] for line in self.lines]
        for i in range(int(seconds * 60)):
            k = i / seconds / 60
            out = []
            for n, line in enumerate(lines):
                out += [(x, y + 70 * k * k * (1 + math.sin(j * 2.1 + n) * 0.8)) for j, (x, y) in enumerate(line)] + [None]
            self.points = out
            self.alpha = 0.92 * (1 - k)
            yield
        self.remove()


class Wet(Drawing):
    """What his finger really leaves on a foggy window: clear glass, a thin bright edge on both sides where the water gets pushed to, and a few drops that run down.

    The middle of the line is only there to take the white of the fog away, so everything behind it can be seen."""
    EDGE = 3.7                                 # how far the edges are from the middle
    EVERY = 5                                  # one point of the edges every so many steps
    PIECE = 26                                 # so many points are in one piece, and only the last piece changes while he draws
    RUNS = 150                                 # a drop comes down after so much line

    def __init__(self, game, **settings):
        Drawing.__init__(self, "#081226", 7, **settings)
        self.game, self.alpha = game, 0.36
        self.mids, self.pieces, self.ran, self.way = [], [], 60, None
        self.dry = False                       # it isn't water any more

    def goes_with(self, x):
        """The line stays on somebody who walks."""
        self.x = x
        for bright, dim in self.pieces:
            bright.x = dim.x = x
        for drop, trail in self.drops:
            drop.x, trail.x = drop.home + x, x

    def add(self, x, y):
        Line.add(self, x, y)
        if self.dry:
            return
        last = self.mids[-1] if self.mids else None
        if not last:
            self.mids.append((x, y))
            return
        much = far(*last, x, y)
        if much < self.EVERY:
            return
        dx, dy = (x - last[0]) / much, (y - last[1]) / much
        if self.way:
            # halfway between the way it came and the way it goes, so a curve stays round
            mx, my = dx + self.way[0], dy + self.way[1]
            m = math.sqrt(mx * mx + my * my)
            mx, my = (mx / m, my / m) if m > 0.3 else (dx, dy)
        else:
            mx, my = dx, dy
            self.new_piece()
            self.cap(last, -dx, -dy)
        self.edge(last, mx, my)
        self.way = dx, dy
        self.wipes(x, y)
        self.mids.append((x, y))
        self.ran += much
        if self.ran > self.RUNS and len(self.drops) < 3:
            self.ran = 0
            self.game.run(self.runs(x, y))

    def new_piece(self):
        lines = [Line([], color, 1.6, alpha=alpha, x=self.x) for color, alpha in (("#f4fbff", 0.95), ("#a9d0f0", 0.85))]
        self.pieces.append(lines)
        return lines

    def edge(self, mid, dx, dy):
        """The two edges next to one spot of the line. The one that looks up catches the light."""
        if len(self.pieces[-1][0].points) + len(self.pieces[-1][1].points) > 2 * self.PIECE:
            ends = [line.points[-1] if line.points else None for line in self.pieces[-1]]
            for line, end in zip(self.new_piece(), ends):
                if end:
                    line.points.append(end)
        up = 1 if dx * 0.8 - dy * 0.6 > 0 else -1
        for line, side in zip(self.pieces[-1], (up, -up)):
            dot = mid[0] + dy * self.EDGE * side, mid[1] - dx * self.EDGE * side
            last = line.points[-1] if line.points else None
            if last and far(*last, *dot) > 3 * self.EVERY:
                line.points.append(None)
            if not self.inside(dot):
                line.points.append(dot)

    def cap(self, mid, dx, dy):
        """The round end of the line."""
        out = [(mid[0] + self.EDGE * (dx * a + dy * b), mid[1] + self.EDGE * (dy * a - dx * b)) for a, b in ((0, 1), (0.7, 0.7), (1, 0), (0.7, -0.7), (0, -1))]
        self.pieces[-1][0].points += [None] * bool(self.pieces[-1][0].points) + out + [None]

    def inside(self, dot):
        """Is that spot wiped already?"""
        for x, y in [mid for mid in self.mids[:-3] if mid]:
            if abs(x - dot[0]) < 3.2 and abs(y - dot[1]) < 3.2:
                return True
        return False

    def wipes(self, x, y):
        """Where the finger goes, the old edges are gone."""
        for piece in self.pieces[:-1] or ():
            for line in piece:
                for i, dot in enumerate(line.points):
                    if dot and abs(x - dot[0]) < 3.2 and abs(y - dot[1]) < 3.2:
                        line.points[i] = None

    def up(self):
        Line.up(self)
        if self.way and self.mids and not self.dry:
            self.edge(self.mids[-1], *self.way)
            self.cap(self.mids[-1], *self.way)
        self.mids.append(None)
        self.way = None

    def runs(self, x, y):
        """A drop comes loose, waits, and runs on, and behind it the glass is clear."""
        drop = Actor("drop_white", x + self.x, y + 4, tint="#dff1ff", scale=0.45, alpha=0.9, layer="air", shadow=False)
        trail = Line([(x, y), (x, y + 1)], "#cfe6fa", 1.4, alpha=0.4, x=self.x)
        drop.home = x
        self.drops.append((drop, trail))
        gone, much, n = 0, 34 + (x * 7 + y * 3) % 40, 0
        while gone < much and not drop.gone:
            n += 1
            gone += max(0.05, 0.75 * math.sin(n / 13 + x))
            drop.y = y + 4 + gone
            trail.points = [(x, y), (x, y + gone)]
            yield

    def dries(self, color=None):
        """Only the middle of the line is left, in the color of the paint it turns into."""
        for one in [line for piece in self.pieces for line in piece] + [one for pair in self.drops for one in pair]:
            one.remove()
        self.pieces, self.drops, self.dry = [], [], True
        if color:
            self.color, self.alpha = color, 0.95

    def runs_down(self, seconds=0.9):
        self.dries("#a9d0f0")
        return Drawing.runs_down(self, seconds)

    def remove(self):
        self.dries()
        Drawing.remove(self)
