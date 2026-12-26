"""The bars. He goes around as long as he holds on, and when he lets go he flies the way he was going."""
import math
import random

from minigame import Actor, Box, Key

from hall import ARMS, LATE, LOW, TEAM, Girl

G, SPIN = 520, 880                                     # how fast he falls, and how many degrees he turns in a second when he's small
REACH = 44                                             # how far he can grab
BACK = -65                                              # how far back he is when he gets hold of a bar
SAFE = 262                                             # where the foam starts
MAT, SIDES = 236, (66, 574)                            # how high the two mats are and where they lie


class Bar:
    """One bar. The team is one short, so two of them hold one up, and one hangs on the crane from next door."""

    def __init__(self, game, kind, x, y):
        self.game, self.kind, self.home, self.y, self.since = game, kind, x, y, random.uniform(0, 6)
        self.end = Actor("bar_end", x, 246, z=238 - y, shadow=False)
        self.parts, self.girls = [self.end], []
        if kind == "held":
            self.girls = [Girl(who, x, at, z=26, shadow=False) for who, at in ((TEAM[0], 243), (TEAM[1], 256))]
            self.box = Actor("mat_short", x, 257, shadow=False)
            self.box.y, self.box.z = 242, -15
            self.parts += self.girls + [self.box]
        elif kind == "crane":
            self.parts += [Actor("crane_hook", x, 245, z=238 - y + 8, shadow=False), Box(x, 244, 2, y, "#4d525c", z=244 - y + 30)]
        else:
            self.parts.append(Box(x, 245, 5, SAFE - y + 6, "#b9bec9", line="#4d525c", z=-23))
            if getattr(game, "feet", False):
                self.parts.append(Actor("bar_foot", x, 246, z=-26, shadow=False))
        self.off = [p.x - x for p in self.parts]

    def at(self, later=0):
        """Where it is in so many seconds."""
        now = self.game.time + later + self.since
        return self.home + (32 * math.sin(now * 1.3) if self.kind == "held" else 50 * math.sin(now * 2.1) if self.kind == "crane" else 0)

    def step(self):
        self.x = self.at()
        for part, off in zip(self.parts, self.off):
            part.x = self.x + off

    def remove(self):
        for part in self.parts:
            part.remove()


class Bars:
    """Thor on a row of bars between two mats. state is what he's doing: stands, jumps, swings, flies, lands or lies."""

    def __init__(self, game, thor):
        self.game, self.thor, self.way, self.x = game, thor, 1, SIDES[0]
        self.state, self.bars, self.on, self.t, self.lets, self.falls = "stands", [], None, 0, 0, 0
        self.speed, self.easy, self.dots_long, self.landed, self.fell, self.caught = 250, 2, 1, None, None, None
        self.hint, self.hints = None, 2
        self.dots = [Box(0, 0, 4, 4, "#ffffff", layer="air", alpha=0) for _ in range(11)]
        self.mats = [Actor("mat", x, 249, z=249 - MAT - 30, shadow=False) for x in SIDES]
        if getattr(self.game, "feet", False):
            self.mats.append(Actor("bars_mat", 320, 297, layer="floor", shadow=False))

    def remove(self):
        self.no_hint()
        for thing in self.bars + self.dots + self.mats:
            thing.remove()

    def set_up(self, kinds, high, far):
        """New bars come up on the way to the other mat. far says how far apart they are."""
        for bar in self.bars:
            bar.remove()
        here, self.mat = SIDES if self.way > 0 else (SIDES[1], SIDES[0])
        self.bars = [Bar(self.game, kind, here + self.way * sum(far[:i + 1]), y) for i, (kind, y) in enumerate(zip(kinds, high))]
        self.on, self.next, self.state = None, 0, "stands"

    # ---- where he'd fly

    def target(self, later=0):
        if self.next < len(self.bars):
            bar = self.bars[self.next]
            return bar.at(later) - self.way * ARMS * 0.9, bar.y + ARMS * 0.43
        return self.mat, MAT - LOW[None]

    def flight(self, turn, x=None, y=None, later=0):
        """Where he'd go if he let go now: how fast, how long until he's there, and how many pixels he'd miss it by."""
        x, y = self.thor.mx if x is None else x, self.thor.my if y is None else y
        bar, up, seconds = self.next < len(self.bars), math.radians(turn), 0.6
        tx, ty = self.target(later + seconds)
        far, high = max(40, self.way * (tx - x)), y - ty
        # as fast as he has to be to get there, but only up to a point. so later is higher, until it's too late
        usual, across = math.sqrt(G * far * far / max(20, far - high)), math.cos(up)
        needs = 2 * across * across * (far * math.tan(up) - high) if abs(turn) < 85 else 0
        fast = max(0.8 * usual, min(1.2 * usual, math.sqrt(G * far * far / needs) if needs > 0 else 9999))
        vx, vy = fast * across, fast * math.sin(up)
        if not bar:
            seconds = (vy + math.sqrt(max(0, vy * vy - 2 * G * high))) / G
            return vx, vy, seconds, vx * seconds - far
        if vx < 30:
            return vx, vy, 9, 999
        for _ in range(2):
            tx, ty = self.target(later + seconds)
            seconds = max(0.05, self.way * (tx - x) / vx)
        steep = (vy - G * seconds) / vx
        return vx, vy, seconds, (vy * seconds - G * seconds * seconds / 2 - high) / math.sqrt(1 + steep * steep)

    def fits(self, off):
        return abs(off) < (REACH if self.next < len(self.bars) else 52)

    # ---- what he does

    def press(self):
        if self.state == "stands" and self.bars:
            self.state, self.t = "jumps", 0
            self.start = self.thor.mx, self.thor.my
            self.game.sound("whoosh")

    def update(self, dt):
        self.t += dt
        for bar in self.bars:
            bar.step()
        for dot in self.dots:
            dot.alpha = 0
        getattr(self, self.state)(dt)

    def stands(self, dt):
        """Whoever holds on already goes right on."""
        self.thor.be(self.x, MAT - LOW[None], way=self.way)
        if self.game.hands() and self.lets:
            self.press()

    def jumps(self, dt):
        """Up to the first one."""
        k, (tx, ty) = min(1, self.t / 0.34), self.target()
        self.thor.be(self.start[0] + (tx - self.start[0]) * k, self.start[1] + (ty - self.start[1]) * k - 60 * k * (1 - k), -BACK * self.way * k, "swing", self.way)
        if k == 1:
            self.grab(0)

    def fast(self, turn, gone):
        """How fast he goes around. It's the fastest at the bottom, and he needs a moment to get going."""
        return self.speed * (1 + 0.35 * math.cos(math.radians(turn))) * min(1, 0.55 + 0.6 * gone)

    def swings(self, dt):
        faster = self.fast(self.turn, self.t)
        self.turn += faster * dt
        if self.turn > 300:
            self.turn -= 360
            self.rounds += 1
        self.hang()
        if self.rounds > 1 and self.t % 0.3 < dt:
            self.game.burst("drops", (self.on.x, self.on.y), 2)       # his hands are getting wet
        if self.game.hands() and self.rounds < 4:
            return self.show_way()
        self.let_go(self.turn - faster * LATE)

    def hang(self):
        up = math.radians(self.turn)
        self.thor.be(self.on.x + self.way * ARMS * math.sin(up), self.on.y + ARMS * math.cos(up), -self.way * self.turn, "swing", self.way)

    def show_way(self):
        """The dots show where he'd fly. They turn yellow when that's far enough."""
        if not -10 < self.turn < 100:
            self.ready = False
            return
        vx, vy, seconds, off = self.flight(self.turn)
        self.ready = self.fits(off)
        for i, dot in enumerate(self.dots[:round(11 * self.dots_long)]):
            t = min(seconds, 1.4) * (i + 1) / 11
            dot.x, dot.y = self.thor.mx + self.way * vx * t, self.thor.my - vy * t + G * t * t / 2
            dot.alpha, dot.color = (1, "#ffd23f") if self.ready else (0.6, "#ffffff")

    def let_go(self, turn):
        if self.easy > 0 and self.rounds < 4:
            turn = max(28, min(56, turn))                             # the first ones can't go wrong
        self.vx, self.vy, self.due, self.off = self.flight(turn)
        self.turn = turn if turn > -90 else turn + 360
        self.start, self.state, self.t, self.till, self.flips = (self.thor.mx, self.thor.my), "flies", 0, None, 0
        self.lets += 1
        self.next_ok = self.fits(self.off)
        if self.rounds > 3:
            self.game.float("My hands!", self.thor, "bad")
        elif self.next < len(self.bars) and self.hints and self.next_ok:
            self.hints -= 1
            self.hint = Key("space", self.bars[self.next].x, self.bars[self.next].y - 26)
        self.game.sound("whoosh")
        self.game.burst("dust", (self.on.x, self.on.y), 5)

    def flies(self, dt):
        """Small he turns fast. When he holds on again he stretches out for the bar, and the later he does that, the more flips he gets."""
        t, last = self.t, self.next >= len(self.bars)
        x, y = self.start[0] + self.way * self.vx * t, self.start[1] - self.vy * t + G * t * t / 2
        wants = self.game.hands() or last and t > self.due - 0.17
        if wants and self.till is None:
            whole = 0
            while whole * 360 + (360 if last else 360 + BACK) < self.turn + 25:
                whole += 1
            self.till, self.flips = whole * 360 + (360 if last else 360 + BACK), whole + last
        if self.till is None:
            self.turn += SPIN * dt
        else:
            self.turn += min(1500, (self.till - self.turn) / max(dt, self.due - t)) * dt if self.turn < self.till else 0
        self.thor.be(x, y, -self.way * self.turn, "tuck" if self.till is None else "swing", self.way)
        if self.next_ok and t >= self.due:
            if last:
                return self.land(x)
            if self.till is not None:
                return self.grab(self.flips)
            if t > self.due + 0.1:                                    # a little late is all right
                return self.bonk(x, y)
        if y > SAFE - 14 or not -30 < x < 670:
            self.fall(x)

    def bonk(self, x, y):
        """He forgot to hold on, so that was his head."""
        self.next_ok, self.start, self.t, self.vx, self.vy, self.due = False, (x, y), 0, -30, 60, 9
        self.no_hint()
        self.game.burst("stars", (x, y), 8)
        self.game.sound("bonk")
        self.game.float("Hold on!", self.thor, "bad")
        self.next += 1                                                # it's too late for this one now

    def no_hint(self):
        if self.hint:
            self.hint.remove()
        self.hint = None

    def grab(self, flips):
        self.no_hint()
        self.on, self.turn, self.rounds, self.state, self.t, self.ready = self.bars[self.next], BACK, 0, "swings", 0, False
        self.next += 1
        self.easy -= 1
        self.hang()
        for i, girl in enumerate(self.on.girls):
            girl.hop(6)
        self.game.burst("dust", (self.on.x, self.on.y), 7)
        self.caught(flips, self.on)

    def land(self, x):
        self.state, self.t, self.x, self.easy = "lands", 0, x, self.easy - 1
        self.thor.be(x, MAT - LOW["swing"], 0, "swing", self.way)
        self.way = -self.way
        self.landed(self.flips, abs(x - self.mat) < 16)

    def lands(self, dt):
        """Arms up, and everybody waits for the next one."""

    def fall(self, x):
        self.state, self.t, self.falls = "lies", 0, self.falls + 1
        self.down = max(30, min(610, x)), self.thor.angle % 360, "tuck" if self.till is None else "swing"
        self.slide = self.way * 90 if self.vx > 150 and self.vy < 60 else 0      # flat in, so he goes on on his belly
        self.no_hint()
        self.game.splash(self.down[0], SAFE)
        self.fell()

    def lies(self, dt):
        """However he went in, that's how he sticks in the foam, and then he climbs out."""
        x, angle, pose = self.down
        if self.slide:
            x, angle, pose = max(24, min(616, x + self.slide * (1 - (1 - min(1, self.t / 0.6)) ** 2))), 90 * self.way, "swing"
            if self.t < 0.5 and self.t % 0.12 < dt:
                self.game.splash(x + 20 * self.way, SAFE, 3)
        if self.t < 0.6:
            self.thor.be(x, SAFE + 2 + 3 * math.sin(self.t * 30) * (0.6 - self.t), angle, pose, self.way)
            return
        k = min(1, (self.t - 0.6) / 0.3)
        self.thor.be(x + (self.x - x) * k, SAFE + (MAT - LOW[None] - SAFE) * k - 200 * k * (1 - k), 0, "swing" if k < 1 else None, self.way)
        if k == 1:
            self.next, self.on, self.state = 0, None, "stands"
