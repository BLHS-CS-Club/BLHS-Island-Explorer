"""The stuffed animals of the hospital: where their eyes and rips are, the kids they belong to, and the needle that sews them."""
import math
import random

from minigame import Actor, Line, chance, clamp, people, pictures

INK = "#3b2433"
KINDS = "teddy rabbit giraffe elephant octopus whale panther pig"
# on the arm of a kid they're small. the first row is well, and in the second one something came off
pictures("small.png", 48, 48, " ".join(["small-" + k for k in KINDS.split()] + ["hurt-" + k for k in KINDS.split()]))
KIDS = people("sister cousin boy-red-hair girl-curls boy-knit-hat girl-braids boy-backpack girl-red-braids")

# everything here is counted from the middle between the feet: the eyes and how big they are, the mouth
FACES = {
    "teddy": (((-10, -147), (38, -147)), 6, (14, -112)),
    "rabbit": (((-22, -112), (22, -112)), 6, (0, -86)),
    "giraffe": (((-18, -174), (14, -174)), 5, (-2, -146)),
    "elephant": (((-27, -138), (27, -138)), 6, (24, -104)),
    "octopus": (((-22, -59), (22, -59)), 8, (0, -28)),
    "whale": (((-76, -76),), 6, (-92, -52)),
    "panther": (((-23, -142), (23, -142)), 6, (0, -112)),
    "panther_top": (((-23, -75), (23, -75)), 6, (0, -45)),
}
# what comes off, where it is when it's on, and how it hangs down
LOOSE = {"teddy": ("teddy_arm", 86, -30, 6, 8, 20), "rabbit": ("rabbit_ear", 24, -114, 32, 4, 74)}


class Toy(Actor):
    """One of them on the table, as big as the lamp makes it. Its eyes follow whatever comes close."""

    def __init__(self, kind, x, y, **settings):
        Actor.__init__(self, kind, x, y, shadow=False, **settings)
        spots, self.far, self.mouth = FACES[kind]
        self.spots, self.mood, self.since, self.loose = spots, "look", 0, 1
        self.middle = 75 if kind == "whale" else 100
        self.pupils = [Actor("pupil", shadow=False) for s in spots]
        self.marks = [Line([], INK, 3) for s in spots]
        self.gasp = Actor("gasp", shadow=False, alpha=0)
        self.part = Actor(LOOSE[kind][0], shadow=False) if kind in LOOSE else None
        self.look(x, y - 300, 0)

    def feels(self, mood, seconds=0):
        """look, shut, happy, gone or scared. After that many seconds it looks around again."""
        self.mood, self.since = mood, seconds

    def look(self, x, y, dt):
        """One step of its face. It looks at x, y."""
        if self.since:
            self.since -= dt
            if self.since <= 0:
                self.mood, self.since = "look", 0
        self.gasp.alpha = 1 if self.mood == "scared" and self.alpha == 1 else 0
        self.gasp.x, self.gasp.y, self.gasp.z = self.x + self.mouth[0], self.y + 2, self.z - self.mouth[1] - 6
        c, s = math.cos(math.radians(self.angle)), math.sin(math.radians(self.angle))
        for (u, v), pupil, mark in zip(self.spots, self.pupils, self.marks):
            # it turns round its middle
            v += self.middle
            u, v = self.x + u * c - v * s, self.y - self.z - self.middle + u * s + v * c
            far = math.sqrt((x - u) ** 2 + (y - v) ** 2) or 1
            r = min(self.far, far / 6)
            pupil.x, pupil.y, pupil.z = u + (x - u) / far * r, self.y + 1, self.y - v - (y - v) / far * r - 4
            pupil.alpha = self.alpha if self.mood in ("look", "scared") else 0
            side = 1 if u < self.x or len(self.spots) == 1 else -1
            mark.points = {"shut": [(u - 5 * side, v - 5), (u + 5 * side, v), (u - 5 * side, v + 5)],
                           "happy": [(u - 7, v + 3), (u - 3, v - 4), (u + 3, v - 4), (u + 7, v + 3)],
                           "gone": [(u - 5, v - 5), (u + 5, v + 5), None, (u + 5, v - 5), (u - 5, v + 5)]}.get(self.mood, [])
        if self.part:
            _, ox, oy, off, drop, angle = LOOSE[self.picture]
            self.part.x, self.part.y = self.x + ox + self.loose * off, self.y + 1
            self.part.z = self.z - oy - self.loose * drop
            wave = 14 * math.sin(self.x + pupil.x + dt * 9) if self.mood == "happy" else 0
            self.part.angle = self.loose * angle + wave

    def go(self):
        """It's off the table, with everything on it."""
        for thing in self.pupils + self.marks + [self.gasp, self.part, self]:
            if thing:
                thing.remove()


def path(corners, x, y):
    """A function that says where somebody is who has gone that much of the way along the corners. Under 0 and over 1 it goes straight on."""
    spots, far = [(x + a, y + b) for a, b in corners], [0]
    for (a, b), (c, d) in zip(spots, spots[1:]):
        far.append(far[-1] + math.sqrt((c - a) ** 2 + (d - b) ** 2))

    def at(k):
        want, i = k * far[-1], 1
        while i < len(spots) - 1 and far[i] < want:
            i += 1
        k = (want - far[i - 1]) / (far[i] - far[i - 1])
        (a, b), (c, d) = spots[i - 1], spots[i]
        return a + (c - a) * k, b + (d - b) * k
    return at


def circle(x, y, r):
    """The same for a ring. It begins at the top and goes round like a clock."""
    return lambda k: (x + r * math.sin(k * 2 * math.pi), y - r * math.cos(k * 2 * math.pi))


# the thread is painted: 16 directions, and every one of them twice, so it doesn't look like a chain
pictures("yarn.png", 13, 13, " ".join("yarn-%d" % i for i in range(32)), whole=True)
pictures("stitch.png", 19, 19, "stitch-0 stitch-1 stitch-2 stitch-3 stitch-4", whole=True)


class Yarn:
    """The thread. It lies along any line you give it, in little pieces like a chain."""
    STEP = 6.5

    def __init__(self, many=30, **settings):
        self.bits = [Actor("yarn-0", joint="middle", shadow=False, alpha=0, **settings) for i in range(many)]

    def lies(self, spots):
        """Along all of these, and what's too much of it can't be seen."""
        left, n = 0, 0
        for (a, b), (c, d) in zip(spots, spots[1:]):
            far = math.sqrt((c - a) ** 2 + (d - b) ** 2)
            while far and left <= far and n < len(self.bits):
                one, k = self.bits[n], left / far
                one.x, one.y, one.alpha = a + (c - a) * k, b + (d - b) * k, 1
                one.picture = "yarn-%d" % (int(math.degrees(math.atan2(a - c, d - b)) / 11.25 + 32.5) % 16 + n % 2 * 16)
                left, n = left + self.STEP, n + 1
            left -= far
        for one in self.bits[n:]:
            one.alpha = 0

    def go(self):
        for one in self.bits:
            one.remove()


def bend(a, b, c, d, many=9):
    """A soft line from a to d that b and c pull to themselves."""
    spots = []
    for i in range(many + 1):
        k = i / many
        j = 1 - k
        w = (j * j * j, 3 * j * j * k, 3 * j * k * k, k * k * k)
        spots.append((a[0] * w[0] + b[0] * w[1] + c[0] * w[2] + d[0] * w[3], a[1] * w[0] + b[1] * w[1] + c[1] * w[2] + d[1] * w[3]))
    return spots


class Dot:
    """A place for a stitch. got is how many of them it has."""

    def __init__(self, beat, x, y, front):
        self.beat, self.x, self.y, self.front, self.got, self.now, self.threads = beat, x, y, front, 0, False, []
        self.ring = Actor("dot", x, y + 5, layer="air", shadow=False)

    def stitch(self, neat):
        """A cross over the rip, a straight one when it was right on the dot."""
        kind, off = ("stitch-%d" % random.randrange(3), 0) if neat else (random.choice(("stitch-3", "stitch-4")), random.choice((-2, 2)))
        one = Actor(kind, self.x + off, self.front, z=self.front - self.y - 10, shadow=False)
        one.pop(1.5)
        self.threads.append(one)
        self.got += 1

    def undo(self):
        self.threads.pop().remove()
        self.got -= 1


class Rip:
    """The needle goes along a rip by itself, there and back, and whoever presses over a dot makes a stitch.

    at says where it is after so much of the way, beats when it's over which dot, beat how many seconds one of them lasts.
    With round it goes on in a circle. With waits it stops at every dot the first time. need is how many stitches close a dot,
    and front is where the stitches stand, so they lie on whatever is behind that.
    """
    # the eyes and the keyboard are a little late, so what counts is a moment after the needle is right over it
    LATE, WIDE, NEAT = 0.06, 0.17, 0.06

    def __init__(self, at, beats, beat, round=False, waits=False, need=1, front=337):
        self.beat, self.round, self.waits, self.need = beat, round, waits, need
        self.long = beats[-1] + (1 if round else 2)
        self.at = at if round else lambda t: at((t - 0.6) / (beats[-1] + 0.8))
        self.t, self.way, self.passes, self.rest, self.waited, self.dip, self.last = 0, 1, 0, 0.25, 0, 0, None
        self.dots, self.held = [], False
        if round:
            self.at = lambda t: at(t / self.long)
        for b in beats:
            b += 0.5 if round else 1
            self.dots.append(Dot(b, *self.at(b), front=front))
        self.needle = Actor("needle", *self.at(0), layer="air", shadow=False, joint="bottom")
        self.string = Yarn(layer="air")

    def close(self):
        """A dot that has all of its stitches is done."""
        for d in self.dots:
            d.ring.alpha = 0 if d.got >= self.need else 1

    @property
    def stitched(self):
        """Which dots are done as one number, so there's a picture of the rip for all of them: 1 is the first, 2 the second, 4 the third."""
        return sum(1 << i for i, d in enumerate(self.dots) if d.got >= self.need)

    @property
    def done(self):
        return all(d.got >= self.need for d in self.dots)

    def late(self, d):
        return (self.t - d.beat) * self.way * self.beat - self.LATE

    def press(self):
        """What a press right now does: "neat", "good", "again" for a dot that has its cross already, or None next to a dot."""
        self.dip = 0.18
        near = [d for d in self.dots if abs(self.late(d)) < self.WIDE and not d.now]
        if not near:
            return None
        d = self.last = min(near, key=lambda d: abs(self.late(d)))
        d.now, self.waited = True, 0
        if d.got >= self.need:
            return "again"
        neat = abs(self.late(d)) < self.NEAT
        d.stitch(neat)
        self.close()
        return "neat" if neat else "good"

    def undo(self):
        """The last stitch comes out again."""
        had = [d for d in self.dots if d.got]
        if had:
            d = self.last if self.last in had else had[-1]
            d.undo()
            self.close()

    def stuck(self, dt):
        """The first time it waits over every dot, over the first one as long as it takes."""
        if not self.waits or self.passes:
            return False
        d = next((d for d in self.dots if not d.now), None)
        if not d or self.t < d.beat + self.LATE / self.beat:
            return False
        self.waited += dt
        return d is self.dots[0] or self.waited < 1.6

    def step(self, dt):
        """Moves the needle. True when it has got to the end and turns round."""
        turned, self.dip = False, max(0, self.dip - dt)
        self.held = self.rest <= 0 and self.stuck(dt)
        if self.rest > 0:
            self.rest -= dt
        elif not self.held:
            self.t += self.way * dt / self.beat
            if self.t > self.long or self.t < 0:
                turned, self.waited = True, 0
                self.passes += 1
                for d in self.dots:
                    d.now = False
                if self.round:
                    self.t -= self.long
                else:
                    self.t, self.way, self.rest = clamp(self.t, 0, self.long), -self.way, 0.25
        x, y = self.at(self.t)
        n = self.needle
        n.x, n.y, n.z, n.angle = x, y, 13 - 13 * math.sin(self.dip / 0.18 * math.pi), 16 * self.way
        for d in self.dots:
            # it gets bigger until the needle is right over it, and that's when he has to press
            d.ring.scale = 1 + (0 if d.now else 0.6 * max(0, 1 - abs(self.late(d)) / 0.4))
        self.thread(x + 11 * self.way, y - n.z - 38)
        return turned

    def back(self, beats):
        """The needle jumps back, and the dots it comes to again count once more."""
        self.t = clamp(self.t - self.way * beats, 0, self.long)
        for d in self.dots:
            if (d.beat - self.t) * self.way > 0:
                d.now = False

    def thread(self, x, y):
        """From the last stitch through the eye of the needle, and a loose end."""
        w, swing = self.way, 3 * math.sin(self.t * 3)
        a, b = (self.last.x + 5 * w, self.last.y - 5) if self.last else (x - 34 * w + swing, y + 34)
        sag = 16 + swing
        self.string.lies(bend((x + 9 * w - swing, y + 25), (x + 12 * w, y + 12), (x + 7 * w, y - 7), (x, y), 4)
                         + bend((x, y), (x - (x - a) * 0.3, y + (b - y) * 0.2 + sag), (a + (x - a) * 0.25, b + sag * 0.6), (a, b), 8)[1:])

    def go(self):
        """The needle and its thread are gone, and the stitches stay."""
        self.needle.remove()
        self.string.go()
        for d in self.dots:
            d.ring.remove()


class Beat:
    """A ring closes on every beat. It waits for the first push, and it's gone once somebody can feel the beat without it."""
    LATE, WIDE, NEAT = 0.06, 0.15, 0.06

    def __init__(self, x, y, speed):
        self.x, self.y, self.speed, self.count, self.last, self.help = x, y, speed, 0, -1, 1
        self.ring, self.spot = Line([], "#ffd24a", 3), Line([], "#ffffff", 2)

    def begin(self):
        self.count, self.last = -0.02, -1

    def press(self):
        """"neat" or "good" on the beat, and "early" or "late" next to it."""
        n = max(0, int(self.count + 0.45))
        late = (self.count - n) * 60 / self.speed - self.LATE if self.last >= 0 else 0
        if abs(late) < self.WIDE + 0.05 * self.help and n > self.last:
            self.last, self.help = n, max(0, self.help - 0.07)
            return "neat" if abs(late) < self.NEAT else "good"
        self.help = min(1, self.help + 0.1)
        return "early" if late < 0 or n <= self.last else "late"

    def step(self, dt):
        """True when a beat went by without a push."""
        if self.last < 0:
            return False
        self.count += dt * self.speed / 60
        if self.count - self.last <= 1.6:
            return False
        self.last, self.help = self.last + 1, min(1, self.help + 0.12)
        return True

    def show(self, on):
        """The yellow ring gets to the white one when it's time to push."""
        alpha = min(1, self.help * 1.5) if on and self.help > 0.05 else 0
        left = 1 - self.count % 1 if self.last >= 0 else 0
        left = 0 if left > 0.93 else left
        for line, r in ((self.ring, 24 + 54 * left), (self.spot, 24)):
            line.alpha = alpha
            if alpha:
                line.points = [(self.x + r * 1.3 * math.cos(a * math.pi / 10), self.y + r * 0.8 * math.sin(a * math.pi / 10)) for a in range(21)]

    def go(self):
        self.ring.remove()
        self.spot.remove()
