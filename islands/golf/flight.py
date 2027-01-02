"""How a golf ball flies, bounces and rolls in year 1."""
import math

FALLS, HARD, PUTT = 560, 600, 200                        # how fast a ball falls, the hardest hit, and how far the hardest putt rolls
BOUNCE, GRASS, SLOW = 0.5, 150, 150                      # what's left after a bounce, how fast grass stops it, and slower than this it drops in
SEA = 292


def clamp(value, low, high):
    return max(low, min(high, value))


class Flight:
    """A ball on its way. The real one goes by these rules, and a test player who tries things out does too."""

    def __init__(self, hole, x, y, vx, vy, clock=0):
        self.hole, self.x, self.y, self.vx, self.vy, self.clock = hole, x, y, vx, vy, clock
        self.rolls, self.heavy, self.over = vy == 0, False, False
        self.skips, self.held, self.told, self.age = 0, 0, "", 0
        self.calm = False                                        # it's past the top of its way, where there's time to look

    def cup(self):
        return self.hole["cup"]

    def wind(self):
        """Two and a half seconds to the right, one second nothing, two and a half to the left."""
        q = self.clock % 7
        return self.hole.get("wind", 0) * (1 if q < 2.5 else 0 if q < 3.5 else -1 if q < 6 else 0)

    def ground(self, x):
        for a, b, high in self.hole["ground"]:
            if a <= x <= b:
                return high
        return None

    def drop(self):
        """He pressed: it stops in the air and comes straight down, and there it stays. Close to the hole it still gets there."""
        self.vy = max(self.vy, 150)
        self.heavy = True
        if not self.over_it():
            self.vx *= 0.06
            return
        h = self.hole
        low = h["mouth"][1] + 30 if "mouth" in h else self.ground(self.cup())
        down = (math.sqrt(self.vy * self.vy + 4 * FALLS * max(8, low - self.y)) - self.vy) / (2 * FALLS)
        self.vx = clamp((self.cup() - self.x) / down, -240, 240)
        self.falls_in = True

    falls_in = False                                             # he dropped it close enough, and now nothing holds it up

    def over_it(self):
        """Is it close enough to the hole to drop it now?"""
        return abs(self.cup() - self.x) < self.hole.get("reach", 0)

    def step(self, dt):
        """One small step. Gives back a word when something happened."""
        self.clock += dt
        if self.over:
            return None
        if self.held:
            return None
        self.age += dt
        if self.age > 8:                                         # it got stuck somewhere, so it's gone
            self.over = True
            return "wet"
        cup = self.cup()
        if self.rolls:
            return self.roll(cup, dt)
        h, x, y = self.hole, self.x, self.y
        self.vy += FALLS * (2 if self.heavy else 1) * dt
        if not self.falls_in:
            self.vx += self.wind() * dt
        self.calm = self.calm or self.vy > 0
        self.x += self.vx * dt
        self.y += self.vy * dt
        word = None
        if "falls" in h and h["falls"][0] < self.x < h["falls"][1]:
            self.vy += 4600 * dt
            if self.told != "falls":
                self.told = word = "falls"
        if h["place"] == "temple" and self.y < 6:
            self.y, self.vy, word = 6, abs(self.vy) * 0.3, "rock"      # the hall has a roof
        if "head" in h:
            hx, hy, r = h["head"]
            dx, dy = self.x - hx, self.y - hy
            far = math.sqrt(dx * dx + dy * dy)
            if far < r:
                word = "rock"
                nx, ny = dx / far or 0.1, dy / far
                self.x, self.y = hx + nx * r, hy + ny * r
                into = self.vx * nx + self.vy * ny
                if into < 0:
                    self.vx, self.vy = (self.vx - 1.5 * into * nx) * 0.8, (self.vy - 1.5 * into * ny) * 0.8
        if "mouth" in h:
            mx, high, low, half = h["mouth"]
            if abs(self.x - mx) < half and high < self.y < low and self.vy > -160:
                if self.falls_in or mouth_open(self.clock):
                    self.x, self.y, self.over = mx, low - 14, True
                    return "in"
                self.x, self.y, self.vx, self.vy = x, y, -self.vx * 0.3, 40
                word = "teeth"
        if "trunk" in h:
            a, b, hx, hy, r = h["trunk"]
            if a < self.x < b and abs(self.y - hy) > r:
                if a < x < b:
                    self.y, self.vy = y, -self.vy * 0.3
                else:
                    self.x, self.vx, word = x, -self.vx * 0.45, "trunk"
            elif h.get("gull") and abs(self.x - hx) < 16:
                h["gull"], self.held = False, 1
                return "gull"
        if h.get("sheep") and abs(self.x - h["sheep"]) < 32 and self.y > self.ground(h["sheep"]) - 34 and self.vy > -200:
            return self.bumps(h, x)
        if self.x > 652 or self.x < -12:
            self.x, self.vx, word = x, -self.vx * 0.25, "bush"
        ground = self.ground(self.x)
        if ground is not None and self.y >= ground:
            if y > ground + 12:
                self.x, self.vx = x, -self.vx * 0.3      # it hit the side of the cliff
                return "rock"
            return self.lands(ground, cup)
        if ground is None and self.y >= h.get("water", SEA):
            return self.wet(h)
        if (x - cup) * (self.x - cup) <= 0 and not self.heavy:
            under = self.ground(cup)
            if under is not None and under - 90 < self.y < under:
                self.x, self.vx, self.heavy = cup, 0, True
                return "pole"
        return word

    def bumps(self, h, x):
        """The sheep. Asleep she's a trampoline, and later she just lies there."""
        if h["sheep"] == h["cup"]:
            self.vy, self.vx = -430, (h["cup"] - self.x) / 1.5
            return "sheep"
        self.x, self.vx = x, -self.vx * 0.3
        return "wool"

    def lands(self, ground, cup):
        fast, self.y = abs(self.vy), ground
        if abs(self.x - cup) < self.hole.get("wide", 9) and abs(self.vx) < 260:
            return self.sinks(cup)
        if self.heavy or fast * BOUNCE < 60:
            self.rolls, self.vy, self.vx = True, 0, self.vx * (0.3 if self.heavy else 0.9)
        else:
            self.vy, self.vx = -fast * BOUNCE, self.vx * 0.72
        return "land"

    def wet(self, h):
        fast = math.sqrt(self.vx * self.vx + self.vy * self.vy)
        if "water" in h and self.skips < 6 and fast > 230 and abs(self.vy) < abs(self.vx) * 0.55 and not self.heavy:
            self.y, self.vx, self.vy = h["water"], self.vx * 0.86, -max(abs(self.vy) * 0.8, 74)
            self.skips += 1
            return "skip"
        self.over = True
        return "wet"

    def roll(self, cup, dt):
        away = self.x - cup
        near = abs(away) < self.hole.get("bowl", 26)
        slower = (50 if near else GRASS) * dt
        self.vx = 0 if abs(self.vx) < slower else self.vx - slower * (1 if self.vx > 0 else -1)
        if near:
            self.vx -= (120 if away > 0 else -120) * dt
        x = self.x
        self.x += self.vx * dt
        if h_sheep(self.hole, self.x):
            return self.nudge(x)
        if self.x > 652 or self.x < -12:
            self.x, self.vx = x, -self.vx * 0.3
        over = (x - cup) * (self.x - cup) < 0                    # a low hit rolls fast, so there the flag stops it too
        if abs(self.vx) < SLOW and (abs(self.x - cup) < self.hole.get("wide", 4) or over) or over and abs(self.vx) < self.hole.get("quick", 0):
            return self.sinks(cup)
        ground = self.ground(self.x)
        if ground is None:
            self.rolls = False
            return None
        self.y = ground
        if abs(self.vx) < 4 and not near:
            self.over = True
            return "rest"
        return None

    def nudge(self, x):
        h = self.hole
        self.x = x
        if h["sheep"] == h["cup"]:
            self.rolls, self.vy, self.vx = False, -260, (h["cup"] - self.x) / 0.9
            return "sheep"
        self.vx *= -0.3
        return "wool"

    def sinks(self, cup):
        self.x, self.over = cup, True
        return "in"


def mouth_open(clock):
    """Two seconds open, one and a half shut."""
    return clock % 3.5 < 2


def h_sheep(hole, x):
    return hole.get("sheep") and abs(x - hole["sheep"]) < 32
