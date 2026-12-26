"""The bear from the island when he's as big as a house: his face, his legs, and the snow and fluff that fly around him."""
import math
import random

from minigame import Actor, clamp


class Face(Actor):
    """His face. x, y is his chin, z is how high it is, and he looks at whatever you tell him to. light is "sun" in the last sun."""

    def __init__(self, x, y, light="giant", **settings):
        self.light = light
        Actor.__init__(self, light + "_face", x, y, joint="bottom", shadow=False, **settings)
        self.pupils = [Actor("giant_pupil", x, y, joint="middle", shadow=False) for i in range(2)]
        self.mood, self.since, self.blinks = "look", 0, 2
        # his words come out next to his mouth, because over his head there's no room
        self.voice, self.beside = Actor(None, x, y), (-104, 4)

    def feels(self, mood, seconds=0):
        """look, shut or happy. After that many seconds he looks around again."""
        self.mood, self.since = mood, seconds

    def says(self, text, seconds=1):
        self.voice.say(text, seconds)

    def look(self, x, y, dt):
        """One step of his face. He looks at x, y."""
        self.voice.x, self.voice.y, self.voice.z = self.x + self.beside[0], self.y, self.z - self.beside[1]
        if self.since:
            self.since -= dt
            if self.since <= 0:
                self.mood, self.since = "look", 0
        self.blinks -= dt
        if self.blinks < 0:
            self.blinks = random.uniform(2, 4.5)
        shut = self.mood == "shut" or self.blinks < 0.12
        self.picture = self.light + ("_happy" if self.mood == "happy" else "_shut" if shut else "_face")
        c, s = math.cos(math.radians(self.angle)), math.sin(math.radians(self.angle))
        for u, pupil in zip((-49, 51), self.pupils):
            u, v = self.x + (u * c + 103 * s) * self.scale, self.y - self.z + (u * s - 103 * c) * self.scale
            far = math.sqrt((x - u) ** 2 + (y - v) ** 2) or 1
            r = min(7, far / 8) * self.scale
            pupil.x, pupil.y, pupil.z = u + (x - u) / far * r, self.y + 1, self.y + 1 - v - (y - v) / far * r
            pupil.alpha = self.alpha if self.mood != "happy" and not shut else 0
            pupil.scale = self.scale

    def go(self):
        for thing in self.pupils + [self.voice]:
            thing.remove()
        self.remove()


class Leg(Actor):
    """One of his legs. It hangs from a spot over the picture and swings round it. y only says what's in front."""

    def __init__(self, x, y, low=0, light="giant", **settings):
        self.c, self.s = 1, 0
        Actor.__init__(self, light + "_leg", x, y, z=256 - low, joint="top", shadow=False, **settings)

    def lean(self, angle):
        self.angle = angle
        self.c, self.s = math.cos(math.radians(angle)), math.sin(math.radians(angle))

    def spot(self, side, up):
        """Where a spot on it is right now: so far to the side of its middle, and so far up from the sole."""
        far = 256 - up
        return self.x + side * self.c - far * self.s, self.y - self.z + side * self.s + far * self.c

    def back(self, x, y):
        """The other way round: which spot on the leg is at x, y."""
        dx, dy = x - self.x, y - self.y + self.z
        return dx * self.c + dy * self.s, 256 + dx * self.s - dy * self.c


class Bits:
    """Snow or fluff that flies around. There are never more than so many, and they get used again and again."""

    def __init__(self, picture, many, falls=420, **settings):
        self.all = [Actor(picture, -60, 0, joint="middle", alpha=0, shadow=False, **settings) for i in range(many)]
        self.ways = [None] * many
        self.next, self.falls = 0, falls

    def fly(self, x, y, depth, vx, vy, seconds=0.7, size=1):
        """One of them starts at x, y on the screen and flies vx, vy pixels a second."""
        bit = self.all[self.next]
        self.ways[self.next] = [x, y, vx, vy, seconds, seconds]
        self.next = (self.next + 1) % len(self.all)
        bit.scale, bit.y = size * random.uniform(0.6, 1.3), depth
        bit.x, bit.z = x, depth - y

    def spray(self, x, y, depth, many, much=120, up=150, way=0, seconds=0.7, size=1):
        for i in range(many):
            self.fly(x + random.uniform(-8, 8), y, depth, way + random.uniform(-much, much), -random.uniform(0.3, 1) * up, seconds, size)

    def step(self, dt):
        for i, way in enumerate(self.ways):
            if way:
                bit = self.all[i]
                way[0] += way[2] * dt
                way[1] += way[3] * dt
                way[3] += self.falls * dt
                way[4] -= dt
                bit.x, bit.z, bit.alpha = way[0], bit.y - way[1], clamp(way[4] / way[5] * 2, 0, 1)
                if way[4] <= 0:
                    self.ways[i], bit.alpha = None, 0

    def go(self):
        for bit in self.all:
            bit.remove()


def soft(now, to, dt, fast=6):
    """A bit closer to where it should be, quickly at first and then slower."""
    return now + (to - now) * min(1, fast * dt)
