"""Year 1. A splat next to the paw isn't wrong, it comes alive. Every color is another animal, and every one of them goes somewhere else."""
import math
import random

from minigame import Actor, clamp
from moment import becomes, spray

WHAT = {"yellow": "alive_yellow", "blue": "alive_blue", "red": "alive_red", "green": "alive_green", "orange": "alive_orange",
        "purple": "alive_purple", "teal": "alive_teal", "brown": "boot"}
HOW = {"yellow": "just yellow", "blue": "just blue", "red": "just red", "green": "yellow and blue", "orange": "yellow and red",
       "purple": "red and blue", "teal": "yellow and two times blue"}
SEA = 270                                      # how far down the water goes before the pier starts


class Alive:
    """One of them, from the moment it's on the sail until the ship is gone."""

    def __init__(self, game, color, u, v):
        self.game, self.color = game, color
        self.free = self.leaving = False       # off the sail, and on its way behind the ship
        self.sit = None                        # where on the sail or the ship it sits, when it stays there
        self.body = game.put_up(WHAT[color], u, v)
        self.life = game.run(self.lives())

    def lives(self):
        """It's paint, it's a picture, and then it jumps."""
        game, body = self.game, self.body
        yield from becomes(game, body, game.paints[self.color], game.bigger(body, 1), 1, 6)
        for n in range(16):
            body.angle = 14 * math.sin(n * 0.8)
            yield
        body.angle = 0
        if self.color == "yellow":
            yield from self.star()
            return
        game.hung.remove(body)
        body.layer, self.free = None, True
        yield from getattr(self, self.color)()

    def hops_to(self, x, y, z=0, high=90, seconds=0.9, turns=1):
        """Off the sail in a high arc, and it turns over on the way."""
        body = self.body
        fx, fy, up = body.x, body.y - body.z, 0
        body.y = y
        self.game.sound("whoosh")
        steps = max(2, round(seconds * 60))
        for n in range(1, steps + 1):
            k = n / steps
            up = high * 4 * k * (1 - k)
            body.x = fx + (x - fx) * k
            body.z = y - (fy + (y - z - fy) * k) + up
            body.angle = 360 * turns * k * (1 if x > fx else -1)
            yield
        body.angle = 0

    def splash(self, big=1):
        game, body = self.game, self.body
        game.sound("splash_big" if big > 1 else "splash")
        ring = Actor("crown_splash", body.x, SEA + 6, z=-10, scale=0.3 * big, shadow=False, tint="#e6e4c8" if body.x < 320 else "#9cc3c4")
        ring.grow(min(1.2, 0.75 * big), 0.16)
        game.after(0.3, ring.remove)
        spray(game, body.x, SEA - 8, "#bfe6ea", 5 + 3 * big, 40 * big, 40)

    # where they go

    def star(self):
        """The star stays up there, right over the paw."""
        body, (u, v, size) = self.body, self.body.spot
        for n in range(1, 41):
            k = n / 40
            body.spot[0], body.spot[1] = u + (186 - u) * k, v + (10 - v) * k - 40 * 4 * k * (1 - k)
            body.angle = 360 * k
            self.game.lay(body)
            yield
        body.angle = 0
        self.game.sound("mark")

    def blue(self):
        """A whale. It lies in the water and blows."""
        body, game = self.body, self.game
        yield from self.hops_to(206, SEA, 0, 120, 1.2, 0)
        self.splash(2)
        game.shake(5, 0.4)
        game.crew_hops()
        body.picture = "swims_blue"         # what's under the water doesn't get drawn
        way, n = -1, 0
        while not self.leaving:
            n += 1
            body.x += way * 0.22
            body.flip = way > 0
            body.z = 1.6 * math.sin(n * 0.05) - 2
            if not 150 < body.x < 216:
                way = 1 if body.x < 180 else -1
            if n % 170 == 60:
                game.sound("wave")
                for k in range(9):
                    drop = Actor("drop_white", body.x + 26 * way, SEA, z=26, tint="#cfeef2", scale=0.7, shadow=False)
                    drop.toss(drop.x + random.randint(-22, 22), SEA, random.uniform(0.6, 0.9), random.randint(44, 74))
                    game.after(0.9, drop.remove)
                    yield 0.04
            yield

    def green(self):
        """A turtle that paddles around next to the ship."""
        body = self.body
        yield from self.hops_to(436, SEA, 0, 90, 1.0)
        self.splash()
        body.picture = "swims_green"
        n = 0
        while not self.leaving:
            n += 1
            body.x = 432 + 26 * math.sin(n * 0.012)
            body.flip = math.cos(n * 0.012) < 0
            body.angle = 5 * math.sin(n * 0.09)
            body.z = 1.5 * math.sin(n * 0.09) - 3
            yield

    def teal(self):
        """A fish that never stops jumping."""
        body, side = self.body, 1
        yield from self.hops_to(120, SEA, 0, 80, 0.9)
        self.splash()
        while not self.leaving:
            body.alpha = 0
            yield random.uniform(0.7, 1.3)
            if self.leaving:
                break
            body.alpha = 1
            fx, far = body.x, 92 * side
            for n in range(1, 47):
                k = n / 46
                body.x = fx + far * k
                body.z = 4 * 52 * k * (1 - k)
                body.flip = side > 0
                body.angle = (50 - 100 * k) * -side
                if n == 1 or n == 45:
                    spray(self.game, body.x, SEA - 4, "#bfe6ea", 4, 20, 20)
                yield
            side = -side
        body.alpha = 1
        body.angle = 0

    def red(self):
        """A crab, and it lives on the pier now."""
        body, game = self.body, self.game
        yield from self.hops_to(300, 296, 17, 70, 0.9)
        game.sound("crab")
        body.hop(10)
        way, n = 1, 0
        while True:
            n += 1
            body.x += way * (1.4 if n % 90 < 60 else 0)
            body.picture = "alive_red_up" if n % 90 >= 60 else "alive_red"
            if not 240 < body.x < 402:
                way = -way
                body.x = clamp(body.x, 240, 402)
            yield

    def orange(self):
        """An octopus. It holds on to the back of the ship."""
        yield from self.hops_to(self.game.where[0] + 44, 262, 262 - 236, 80, 0.9)
        self.game.sound("plop")
        self.sit = 44, -4
        n = 0
        while True:
            n += 1
            self.body.angle = 6 * math.sin(n * 0.07)
            yield

    def purple(self):
        """A jellyfish that can fly. It glows when it gets dark."""
        body = self.body
        body.shines = 46
        yield from self.hops_to(538, 200, 152, 30, 1.2, 0)
        n = 0
        while not self.leaving:
            n += 1
            body.x = 538 + 10 * math.sin(n * 0.017)
            body.z = 154 + 7 * math.sin(n * 0.04)
            yield

    def brown(self):
        """All three colors are mud, and mud is a boot."""
        yield from self.hops_to(258, 294, 11, 60, 0.8, 2)
        self.body.thump(2)
        self.game.artist.say("That's a boot.", 1.6)

    # and at the end

    def goes_with(self, x, y, size, n):
        """Behind the ship, smaller and smaller."""
        body = self.body
        if self.sit:
            body.x, body.z, body.scale = x + self.sit[0] * size, body.y - (y + self.sit[1] * size), size
        elif self.leaving:
            row = {"blue": (58, 16), "green": (100, 24), "teal": (134, 14), "purple": (84, -60)}.get(self.color)
            if row:
                body.scale = 0.2 + 0.8 * size
                body.x += (x + row[0] * (0.35 + 0.65 * size) - body.x) * 0.03
                low = y + row[1] * size + 8 * size
                hop = 16 * size * abs(math.sin(n * 0.08)) if self.color == "teal" else 2 * math.sin(n * 0.06)
                body.z += (body.y - low + hop - body.z) * 0.06
                body.flip = False
