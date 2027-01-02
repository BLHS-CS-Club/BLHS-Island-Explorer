"""The players, and the chalk lines they run along."""
import math

from minigame import Actor, Box, pictures

# eight pictures of somebody running, for each team, and everything again with a brown and a dark skin
LOOKS = ("", "2", "3")
for look in LOOKS:
    pictures("runs%s.png" % look, 80, 62, ["%s%s_%d" % (team, look, n) for team in ("black", "white") for n in range(8)], whole=True)
pictures("poses.png", 90, 64, [team + pose + look for look in LOOKS[1:] for team in ("black_shirt", "white_shirt") for pose in ("", "_jumps", "_lies")])
# Thor in our black shirt and a helmet that's big enough for him
pictures("quarterback.png", 68, 80, ["qb_ready", "qb", "qb_jumps"] + ["qb_%d" % n for n in range(8)], whole=True)
EVERY = 7                                              # how many pixels it is from one point of a line to the next


class Line:
    """A chalk line on the grass."""

    def __init__(self, x, y, color="#ffffff", chalk=330):
        self.color = color
        self.points = [(x, y)]
        self.chalk = chalk                             # how many more pixels he can draw
        self.corners = []                              # the points where it turns sharply
        self.sharp = False                             # True for a line with a sharp turn in it
        self.dots = []

    def draw_to(self, x, y):
        """Draws on to this place, as far as the chalk lasts."""
        while self.chalk > 0:
            px, py = self.points[-1]
            far = math.sqrt((x - px) ** 2 + (y - py) ** 2)
            if far < EVERY:
                return
            self.points.append((px + (x - px) / far * EVERY, py + (y - py) / far * EVERY))
            self.chalk -= EVERY
            n = len(self.points)
            if n % 2 == 0:
                self.dots.append(Box(px, py + 1, 6, 3, self.color, layer="floor"))
            if n > 6 and self.turn(n - 4) > 50 and n - 4 - (self.corners or [-9])[-1] > 5:
                self.corners.append(n - 4)
                self.sharp = True

    def turn(self, i):
        """How many degrees it turns at a point."""
        a, b, c = self.points[i - 3], self.points[i], self.points[i + 3]
        angle = math.atan2(b[1] - a[1], b[0] - a[0]) - math.atan2(c[1] - b[1], c[0] - b[0])
        return abs((math.degrees(angle) + 180) % 360 - 180)

    def at(self, far):
        """The place that many pixels along it."""
        i = int(far / EVERY)
        if i >= len(self.points) - 1:
            return self.points[-1]
        k = far / EVERY - i
        a, b = self.points[i], self.points[i + 1]
        return a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k

    @property
    def long(self):
        return (len(self.points) - 1) * EVERY

    def move_to(self, x):
        """Moves all of it over, so it starts at this x, and rubs most of it out."""
        far = x - self.points[0][0]
        self.points = [(a + far, b) for a, b in self.points]
        for dot in self.dots:
            dot.x += far
            dot.color = "#ffffff"                      # so it doesn't look like the new one
        self.fade(0.3)

    def fade(self, alpha):
        for dot in self.dots:
            dot.alpha = alpha

    def wipe(self):
        for dot in self.dots:
            dot.remove()
        self.dots = []


class Player(Actor):
    """Somebody on the field. shirt is "black_shirt" or "white_shirt", and None for Thor."""
    slide = 0.1                                        # how long it takes him to get going, so he turns right when you do
    many = [0, 0]                                      # how many there are on each team
    low = True                                         # False for Thor when he has the ball and stands up straight
    glad = False                                       # True for whoever has won, and then his arms stay up

    def __init__(self, shirt, x, y, **settings):
        self.shirt = shirt
        self.look = ""
        if shirt:
            team = 1 if shirt == "white_shirt" else 0
            self.look = LOOKS[Player.many[team] % 3]
            Player.many[team] += 1
        self.home = y                                  # how far down the field he lines up
        self.line = None
        self.old = None                                # the last line of his that worked
        self.went = 0                                  # how far along his line he is
        self.lying = 0                                 # how many more seconds he's on the ground
        self.open = False
        self.until = 0                                 # how long he's open
        self.guard = None                              # who stays with him
        self.pushes = False                            # he runs against somebody and doesn't get anywhere
        self.was = (x, y)
        self.ran = self.age = 0
        Actor.__init__(self, shirt + self.look if shirt else "qb_ready", x, y, **settings)

    def show(self, dt):
        """Puts on the picture that goes with what he's doing."""
        dx, dy = self.x - self.was[0], self.y - self.was[1]
        far = math.sqrt(dx * dx + dy * dy)
        self.was = (self.x, self.y)
        self.ran += far or self.pushes
        self.age += dt
        self.lying = max(0, self.lying - dt)
        if abs(dx) > 0.3:
            self.flip = dx < 0
        elif far < 0.3:
            self.flip = self.shirt == "white_shirt"    # they look at each other
        if self.lying or self.z > 4 or self.age < 0.2 or far < 0.3 and not self.pushes:
            self.picture = (self.shirt or "qb") + ("_lies" if self.lying else "_jumps" if self.z > 4 or self.glad else "" if self.low else "_ready") + self.look
        else:
            self.picture = "%s%s_%d" % (self.shirt[:5] if self.shirt else "qb", self.look, self.ran // 8 % 8)

    def fall(self, seconds):
        self.lying = seconds
        self.vx = self.vy = 0

    def sprint(self, x, y, dt):
        """Runs straight there. True once he's there."""
        was = self.x, self.y
        there = self.toward(x, y, self.speed * dt)
        self.vx, self.vy = (self.x - was[0]) / dt, (self.y - was[1]) / dt
        return there

    def line_up(self, x, y=None, seconds=0.6):
        """Goes to where the next play starts."""
        self.glide(x, self.home if y is None else y, seconds)
        self.line = None
        if self.open:
            self.hush()                                # after a sack he still said that he's open
        self.open = self.lit = False
        self.went = self.lying = self.vx = self.vy = self.until = 0


class Guard(Player):
    """Stays with somebody from the other team, but he only sees where that one was a moment ago."""
    late = 0.5                                         # how long that moment is, in seconds
    slide = 0.12

    def line_up(self, x, y=None, seconds=0.6):
        super().line_up(x, y, seconds)
        self.seen = []
        self.goes_for = None                           # where the ball comes down, once he has seen it
        self.knows = True                              # he thinks it's the same line as the last time
        self.fooled = 0                                # how long he has been running after that one

    def watch(self, who, dt):
        """One step after the receiver. He remembers the last line that worked, so he runs that way first."""
        if self.lying:
            return
        if self.goes_for:
            return self.sprint(*self.goes_for, dt)
        self.seen.append((who.x, who.y, who.vx, who.vy) if self.seen else (who.x, who.y, who.speed, 0))
        if len(self.seen) > self.late * 60:
            self.seen.pop(0)
        x, y, vx, vy = self.seen[0]
        x += vx * (self.late + 0.36)
        y += vy * (self.late + 0.36)
        if who.old and self.knows:
            ox, oy = who.old.at(who.went)
            x, y = who.old.at(who.went + 50)
            if (ox - who.x) ** 2 + (oy - who.y) ** 2 > 400:
                self.fooled += dt
                self.knows = who.went > 60 and self.fooled < 0.25
                if self.fooled >= 0.25:
                    return self.fall(1)
        self.drive_to(x + 14, y)
