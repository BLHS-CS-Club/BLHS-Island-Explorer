"""How somebody in the game runs and jumps, and where he comes down.

The dots in the air come out of the same numbers that move him, so they're always right.
"""
import math

from minigame import clamp

RUN = 205
JUMP = 460
# how fast he's pulled down on the way up, and on the way down
UP = 1150
DOWN = 1500
# this far past an edge his toes still hold him, and this far under one he still gets up
TOES = 10
KNEES = 15
# the game goes sixty steps a second, so he can be this much farther before it sees where he is
STEP = 0.019
# how long after an edge a jump still counts, and how long before the ground
LATE = 0.14
EARLY = 0.13


class Ledge:
    """Something to stand on: its left end, its top and how long it is."""

    def __init__(self, x, y, wide):
        self.x = x
        self.y = y
        self.wide = wide
        # how far it moved in this step, so whoever stands on it goes along
        self.dx = 0

    def under(self, x):
        return self.x - TOES <= x <= self.x + self.wide + TOES


class Legs:
    """Where somebody is, how fast they are and what they stand on. y is where their feet are."""

    def __init__(self, x, y, speed=RUN, power=JUMP):
        self.x = x
        self.y = y
        self.speed = speed
        self.power = power
        self.vx = 0
        self.vy = 0
        self.way = 1
        self.on = None
        self.landed = None
        self.hit = 0
        # 1 is how heavy everybody is
        self.heavy = 1
        # in the air he flies on just as fast until he presses an arrow
        self.keeps = False
        # nobody can make this jump shorter
        self.thrown = False
        self.wants = 0
        self.since = 9
        self.air = 0

    def ask(self):
        """He pressed jump."""
        self.wants = EARLY

    def leap(self, power=None):
        self.vy = -(power or self.power)
        self.on = None
        self.wants = 0
        self.since = 9
        self.air = 0
        self.thrown = power is not None

    def step(self, dt, way=0, up=True, ledges=()):
        """One step. way is -1, 0 or 1, and up is whether he still holds jump. True when he took off."""
        self.landed = None
        took = False
        if way:
            self.way = way
            self.keeps = False
        if self.on or not self.keeps:
            quick = self.speed * (10 if way else 12) * (1 if self.on else 0.7) * dt
            self.vx += clamp(way * self.speed - self.vx, -quick, quick)
        self.wants -= dt
        if self.on:
            self.since = 0
            self.x += self.on.dx
            self.y = self.on.y
        else:
            self.since += dt
        if self.wants > 0 and (self.on or self.since < LATE):
            self.leap()
            took = True
        self.x += self.vx * dt
        if self.on:
            if not self.on.under(self.x):
                self.on = None
                self.vy = 0
                self.thrown = False
        if not self.on:
            self.air += dt
            pull = (UP if self.vy < 0 else DOWN) * self.heavy
            if self.vy < 0 and not up and not self.keeps and not self.thrown:
                pull *= 2.3
            was = self.y
            self.y += self.vy * dt + pull * dt * dt / 2
            self.vy += pull * dt
            if self.vy > 0:
                for ledge in ledges:
                    if self._gets(ledge, was):
                        self._land(ledge)
                        break
        return took

    def _gets(self, ledge, was):
        if not ledge.under(self.x) or self.y < ledge.y:
            return False
        # he comes from above, or he just gets his feet over the edge
        if was <= ledge.y + 1:
            return True
        near = self.x - ledge.x if self.vx >= 0 else ledge.x + ledge.wide - self.x
        return near < 16 and self.y <= ledge.y + KNEES and abs(self.vx) > 40

    def _land(self, ledge):
        self.hit = self.vy
        self.y = ledge.y
        self.vy = 0
        self.on = self.landed = ledge
        self.keeps = False
        self.thrown = False
        self.air = 0

    def path(self, ledges, many=20, low=330):
        """The way he flies from here: the points, the ledge he comes down on or None, and in how many seconds."""
        x, y, vx, vy = self.x, self.y, self.vx, self.vy
        up, down = UP * self.heavy, DOWN * self.heavy
        rise = max(0, -vy / up)
        top = y + vy * rise + up * rise * rise / 2
        start = max(0, vy)
        best = (self._when(low, top, start, down) + rise, None)
        for ledge in ledges:
            if ledge.y < top:
                continue
            t = rise + self._when(ledge.y, top, start, down)
            if not (ledge.under(x + vx * t) and ledge.under(x + vx * (t + STEP))) and vx:
                # the knees: he gets to the edge a little too low. the dots only say so when he gets it in every case, and he goes step by step
                edge = ledge.x - TOES if vx > 0 else ledge.x + ledge.wide + TOES
                late = (edge - x) / vx
                fell = late - rise + STEP
                if late <= t or top + start * fell + down * fell ** 2 / 2 > ledge.y + KNEES:
                    continue
                t = late
            elif not vx and not ledge.under(x):
                continue
            if t < best[0]:
                best = (t, ledge)
        points = []
        for i in range(1, many + 1):
            t = best[0] * i / many
            if t < rise:
                points.append((x + vx * t, y + vy * t + up * t * t / 2))
            else:
                points.append((x + vx * t, top + start * (t - rise) + down * (t - rise) ** 2 / 2))
        return points, best[1], best[0]

    def _when(self, y, top, start, down):
        """In how many seconds he's that low, counted from the top."""
        return (-start + math.sqrt(max(0, start * start + 2 * down * (y - top)))) / down
