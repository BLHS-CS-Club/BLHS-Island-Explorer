"""The ship of year two. She's sawn open like a doll house, and everything in her turns around one point, the middle of the beam's upper edge."""
import math
import random

from minigame import Actor, clamp

WIDE, FLOOR, ROOF = 146, 90, 86                        # from that point to the walls, down to the floor and up to the ceiling
BLOCK = 11                                             # half of the end of the beam. a real one is four inches wide
REST, SEA = 166, 286                                   # where the beam is while it's calm, and nobody gets lower than the sea
CORNERS = ((-WIDE, FLOOR), (WIDE, FLOOR), (WIDE, -26), (97, -ROOF), (-97, -ROOF), (-WIDE, -26))
STEEP = 62                                             # nobody can stand on anything steeper than this
PULL = 720


def put(thing, x, y, turn=None):
    """Its own y only says who's in front of whom, so where it is goes into x and z."""
    thing.x, thing.z = x, thing.y - y
    if turn is not None:
        thing.angle = turn


class Ship:
    """roll is how many degrees she has turned, clockwise, and tips is how much of it he feels up on the beam."""

    def __init__(self, game):
        self.game, self.roll, self.x, self.y, self.t = game, 0, 320, REST, 0
        self.tips, self.over, self.shiver, self.floats = 0, False, 0, True
        self.hull = Actor("inches_ship", 320, 10, layer="floor", joint=(201, 134), shadow=False)
        self.beam = Actor("inches_beam", 320, 13, layer="floor", joint="top", shadow=False)
        self.lamps = [Lamp(self, side) for side in (-1, 1)]
        self.loose, self.rows, self.was = [], ([], [], []), None
        self.turns()

    def spot(self, x, y):
        """Where a spot in the ship is on the screen, counted from the beam."""
        return self.x + x * self.cos - y * self.sin, self.y + x * self.sin + y * self.cos

    def stand(self):
        """The top of the beam. When she turns that's another side of it, and in the end it's the underside."""
        return self.x - BLOCK * self.sin, self.y + BLOCK * self.cos - 8 * abs(self.sin) - BLOCK * abs(self.cos)

    def under(self, dx):
        """How far down the ground is at this spot, and how steep it is there. First that's the floor, then a wall, then the ceiling."""
        for x0, y0, x1, y1, steep in self.ground:
            if x0 <= dx <= x1:
                return y0 + (y1 - y0) * (dx - x0) / max(1, x1 - x0), steep
        x0, y0, x1, y1, steep = self.ground[0 if dx < self.ground[0][0] else -1]
        return (y0 if dx < x0 else y1), steep

    def turns(self):
        """Works out what's down right now."""
        if self.roll == self.was:
            return
        self.was = self.roll
        a = math.radians(self.roll)
        self.sin, self.cos = math.sin(a), math.cos(a)
        at = [(x * self.cos - y * self.sin, x * self.sin + y * self.cos) for x, y in CORNERS]
        self.ground = []
        for i, (x1, y1) in enumerate(at):
            x0, y0 = at[i - 1]
            if x1 > x0 + 1:                            # this wall is under us, because everything goes around clockwise
                steep = math.degrees(math.atan2(y1 - y0, x1 - x0))
                if abs(steep) < STEEP:
                    self.ground.append((x0, y0, x1, y1, steep))
        self.ground.sort(key=lambda wall: wall[0])
        self.deep = max(y for x, y in at)
        self.left, self.right = self.ground[0][0], self.ground[-1][2]

    def update(self, dt):
        self.t += dt
        self.turns()
        if self.floats:
            self.y += (max(100, min(REST, SEA - self.deep)) + 2 * math.sin(self.t * 1.3) - self.y) * min(1, 9 * dt)
        self.shiver = max(0, self.shiver - dt * 3)
        put(self.hull, self.x, self.y, self.roll)
        put(self.beam, self.x, self.y, self.roll + 3 * self.shiver * math.sin(self.t * 50))
        for lamp in self.lamps:
            lamp.step(dt)
        for one in self.loose:
            one.step(dt)
        self.apart()
        for one in self.loose:
            one.shows(dt)

    def apart(self):
        """Nobody stands on somebody else. Everybody's place in the row is kept, so only somebody who has passed somebody else has to move in it."""
        for row in self.rows:
            left = None
            for i, one in enumerate(row):
                if left:
                    close = (left.wide + one.wide) / 2 - one.dx + left.dx
                    if close > 0:
                        if one.dx < left.dx:
                            row[i - 1], row[i] = one, left
                        left.dx -= close / 2
                        one.dx += close / 2
                        left.fast = one.fast = (left.fast + one.fast) / 2
                left = one


class Lamp:
    """It always hangs straight down, and that's how you see how far she has turned."""

    def __init__(self, ship, side):
        self.ship, self.side, self.turn, self.fast, self.on = ship, side, 0, 0, 1
        self.shine = Actor("inches_glow", 320, 11, layer="floor", joint="middle", shadow=False, scale=0.8, alpha=0.6, tint="#ffb45a")
        self.body = Actor("inches_lantern", 320, 12, layer="floor", joint="top", shadow=False)

    def step(self, dt):
        ship = self.ship
        x, y = ship.spot(self.side * 76, -ROOF)
        # it can't hang through the ceiling, so when that's down it lies on it
        crooked = (ship.roll + 180) % 360 - 180
        wants = crooked + clamp(-crooked, -80, 80)
        self.fast += ((wants - self.turn + 180) % 360 - 180) * 40 * dt - self.fast * 2.2 * dt
        self.turn += self.fast * dt
        put(self.body, x, y, self.turn)
        a = math.radians(self.turn)
        put(self.shine, x - 32 * math.sin(a), y + 32 * math.cos(a))
        self.shine.alpha += (self.on * (0.5 + 0.05 * math.sin(ship.t * 9 + self.side)) - self.shine.alpha) * min(1, 6 * dt)
        self.body.tint = None if self.on else "#6a7078"


class Loose(Actor):
    """Somebody or something in the ship that isn't nailed down. It slides to the low side, and people walk back when it's calm."""

    def __init__(self, ship, picture, dx, lane=0, wide=27, grip=8, drag=1.9, pace=56, walks=False, **more):
        Actor.__init__(self, picture, 320, 200, joint="bottom", shadow=False, **more)
        self.ship, self.dx, self.home, self.lane, self.wide = ship, dx, dx, lane, wide
        self.grip, self.drag, self.pace, self.walks = grip, drag, pace, walks
        self.fast, self.lean, self.steep, self.up, self.rises, self.tied = 0, 0, 0, 0, 0, False
        self.low, self.rams = random.uniform(-3, 3), None
        ship.loose.append(self)
        ship.rows[lane].append(self)
        ship.rows[lane].sort(key=lambda one: one.dx)

    def leaves(self):
        self.ship.loose.remove(self)
        self.ship.rows[self.lane].remove(self)
        self.remove()

    def step(self, dt):
        ship = self.ship
        self.slides = False
        if self.tied:
            return
        steep = self.steep
        if abs(steep) > self.grip or abs(self.fast) > self.pace + 30:
            self.slides = abs(steep) > self.grip
            self.fast += (PULL * steep / 60 - self.fast * self.drag) * dt
        elif self.pace:
            self.fast += (clamp((self.home - self.dx) * 4, -self.pace, self.pace) - self.fast) * min(1, 8 * dt)
        else:
            self.fast -= self.fast * min(1, 3 * dt)
        self.dx += self.fast * dt
        if self.rams and not ship.over and abs(self.dx) < 24:
            # the leg of the beam is in the way
            side = 1 if self.home > 0 else -1
            hard, self.dx, self.fast = abs(self.fast), 24 * side, side * abs(self.fast) * 0.45
            if hard > 45:
                ship.shiver = 1
                self.rams(self, -side)
        low, high = ship.left + self.wide * 0.7, ship.right - self.wide * 0.7
        if not low <= self.dx <= high:
            to = low if self.dx < low else high
            if abs(self.fast) > 90:
                self.hits(abs(self.fast))
            self.fast *= -0.2
            self.dx += clamp(to - self.dx, -420 * dt, 420 * dt)

    def hits(self, hard):
        """It got to the wall."""

    def shows(self, dt):
        down, steep = self.ship.under(self.dx)
        self.steep = steep
        if self.up or self.rises:
            self.rises -= 500 * dt
            self.up = max(0, self.up + self.rises * dt)
            if not self.up:
                self.rises = 0
        wants = steep * (0.45 if self.walks else 1)
        self.lean += (wants - self.lean) * min(1, 10 * dt)
        self.y = 200 + self.lane * 40 + self.low
        if self.walks and self.ship.t * 1.6 % 1 > 0.6 + self.low / 20:
            down += 1                                  # everybody breathes
        put(self, self.ship.x + self.dx, self.ship.y + down + (-6, 5, 10)[self.lane] + self.low - self.up, self.lean)
        if self.walks:
            if abs(self.fast) > 14 and not self.slides:
                self.flip = self.fast < 0
                self.play("walk", 0.7, again=True)
            elif self.playing:
                self.stop()
                self.flip = False
