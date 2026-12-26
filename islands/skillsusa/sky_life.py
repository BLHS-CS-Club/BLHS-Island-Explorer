"""Everybody and everything around the evening sky that isn't the plane: the people on the pier, the town, the boats and the water."""
import math
import random

from minigame import Actor, clamp, pictures, shuffled

pictures("sky_backs.png", 92, 116, ["back_%d%s" % (n, up) for n in range(12) for up in ("", "_up")], whole=True)
pictures("sky_tiny.png", 15, 18, ["tiny_%d%s" % (n, up) for n in range(6) for up in ("", "_up")], whole=True)
pictures("sky_boats.png", 92, 60, "boat_0 boat_1 boat_2 boat_3", whole=True)
pictures("sky_shine.png", 200, 70, "shine_a shine_b", whole=True)
pictures("sky_lamps.png", 220, 100, "town_lamps", whole=True)

LIGHT = {"sky_gold": "#ffffff", "sky_red": "#dc9fae", "sky_night": "#7f8cc4"}       # what the evening does to everybody's colors
FRONT, BEHIND = 346, 334        # the two rows on the pier. The pictures go on under the edge of the screen


def darker(color, much=0.74):
    return "#" + "".join(["%02x" % int(int(color[i:i + 2], 16) * much) for i in (1, 3, 5)])


class Back(Actor):
    """Somebody on the pier, from behind. Runs to a place there, looks up, ducks and throws their arms up."""

    def __init__(self, look, seat, floor, sky):
        Actor.__init__(self, "back_%d" % look, -60 if seat < 320 else 700, floor, shadow=False, flip=seat > 320)
        self.look = look
        self.seat = seat
        self.floor = floor
        self.here = False
        self.ducks = self.arms = self.low = 0
        self.turns = random.uniform(2, 9)
        self.evening(sky)

    def evening(self, sky):
        self.tint = LIGHT[sky] if self.floor == FRONT else darker(LIGHT[sky])

    def stands(self):
        """Was there before anything started."""
        self.x, self.y, self.here = self.seat, self.floor, True

    def tick(self, dt, time):
        if not self.here:
            gap = self.seat - self.x
            self.x += clamp(gap, -250 * dt, 250 * dt)
            self.y = self.floor - abs(math.sin(time * 11 + self.seat)) * 6
            if abs(gap) < 2:
                self.here = True
                self.y = self.floor
                self.arms = 0.7
            return
        self.ducks = max(0, self.ducks - dt)
        self.arms = max(0, self.arms - dt)
        self.turns -= dt
        if self.turns < 0:                      # looks somewhere else now and then
            self.turns = random.uniform(3, 9)
            self.flip = not self.flip
        want = 34 if self.ducks else 0
        if self.low != want:
            self.low += clamp(want - self.low, -280 * dt, 280 * dt)
        up = self.arms > 0 and not self.low
        self.y = self.floor + self.low - (abs(math.sin(self.arms * 9 + self.seat)) * 6 if up else 0)
        name = "back_%d%s" % (self.look, "_up" if up else "")
        if name != self.picture:
            self.picture = name


ROAD = [(622, 271), (590, 262), (556, 254), (520, 251)]      # from the big door down to the pier


class Tiny(Actor):
    """Somebody far away, who comes out of a house and goes to the end of the old pier."""

    def __init__(self, look, x, sky):
        Actor.__init__(self, "tiny_%d" % look, ROAD[0][0], ROAD[0][1], shadow=False, layer="floor", tint=LIGHT[sky])
        self.look = look
        self.way = ROAD[1:] + [(x, 252)]
        self.up = random.uniform(1, 4)
        self.falls = False

    def tick(self, dt, time):
        if self.falls:
            return
        if self.way:
            x, y = self.way[0]
            d = math.sqrt((x - self.x) ** 2 + (y - self.y) ** 2)
            if d < 1.5:
                self.way.pop(0)
                return
            self.x += (x - self.x) / d * 34 * dt
            self.y += (y - self.y) / d * 34 * dt
            self.angle = math.sin(time * 12 + self.look) * 7
        else:
            self.angle = 0
            self.up -= dt
            if self.up < -1:
                self.up = random.uniform(2, 6)
            self.picture = "tiny_%d%s" % (self.look, "_up" if self.up < 0 else "")


class Harbor:
    """The people, the boats, the lamps and the water. The game asks it for things and calls tick() in every step."""

    def __init__(self, game):
        self.game = game
        self.sky = "sky_gold"
        self.people = []
        self.tiny = []
        self.boats = []
        self.smoke = []
        self.next_smoke = 0
        front = [(26 + 74 * n + random.randint(-8, 8), FRONT) for n in range(9)]
        behind = [(62 + 74 * n + random.randint(-8, 8), BEHIND) for n in range(8)]
        self.seats = shuffled(front[::2] + behind[1::3]) + shuffled(front[1::2] + behind[::3]) + shuffled(behind[2::3])
        self.pier = shuffled([452 + 9 * n for n in range(8)])
        self.shines = [Actor(name, 235, 300, shadow=False, layer="floor") for name in ("shine_a", "shine_b")]
        self.lamps = Actor("town_lamps", 530, 290, shadow=False, layer="floor", alpha=0.6)
        self.gulls = [Actor("gull", 90, 130, shadow=False, layer="floor", scale=0.7), Actor("gull", 160, 110, shadow=False, layer="floor", scale=0.7)]
        for x, y, n in ((36, 268, 3), (250, 262, 0)):
            self.boat(n, x, y)

    def boat(self, n, x, y):
        it = Actor("boat_%d" % n, x, y, shadow=False, layer="floor", hovers=1.5, swings=1.5, tint=LIGHT[self.sky])
        self.boats.append(it)
        return it

    def boat_comes(self):
        """One more boat, from the side that has fewer of them."""
        rows = [b for b in self.boats if b.x < 640]
        if len(rows) < 5:
            n = len(rows)
            to = {2: 392, 3: 175, 4: 330}[n]
            it = self.boat((n + 2) % 3, -60 if to < 320 else 700, 262 + n * 2)
            it.flip = to > 320
            it.glide(to, it.y, 5)

    def come(self):
        """The next one runs to a place on the pier."""
        if len(self.people) < len(self.seats):
            x, floor = self.seats[len(self.people)]
            looks = [n for n in range(12) if n not in [b.look for b in self.people[-8:]]]
            self.people.append(Back(random.choice(looks), x, floor, self.sky))
            return self.people[-1]

    def comes_far_away(self):
        if len(self.tiny) < len(self.pier):
            self.tiny.append(Tiny(len(self.tiny) % 6, self.pier[len(self.tiny)], self.sky))

    def fills(self, count):
        """So many lanterns are lit: the first people come quickly."""
        while len(self.people) < min(len(self.seats), 2 + int(count / 8.4)):
            self.come()
        while len(self.tiny) < min(len(self.pier), int(count / 14)):
            self.comes_far_away()

    def walk_off(self):
        """Three of them far away only look up, and they walk right off the end of the old pier, one after the other."""
        while len(self.tiny) < 3:
            self.comes_far_away()
        yield 7                                 # so long it takes the last one to walk down to the pier
        there = sorted([t for t in self.tiny if not t.way], key=lambda t: t.x)[:3]
        for t in there:
            t.falls = True
            t.picture = "tiny_%d" % t.look
            yield t.glide(445, 252, (t.x - 445) / 24 + 0.1)
            t.picture = "tiny_%d_up" % t.look
            t.turn(-170, 0.7)
            yield t.toss(424, 262, 0.7, 30)     # over the heads in front, so everybody sees it
            self.game.sound("splash")
            self.game.burst("drops", (424, 256), 10)
            t.remove()
            yield 0.3
        self.tiny = [t for t in self.tiny if not t.falls]

    def somebody(self):
        here = [b for b in self.people if b.here and 100 < b.x < 540]
        return random.choice(here) if here else self.people[0]

    def arms(self, low, high=None):
        for b in self.people:
            b.arms = random.uniform(low, high or low)

    def under(self, x):
        """The plane is that low over them: whoever is there ducks, and somebody loses a hat."""
        for b in self.people:
            if b.here and not b.ducks and abs(b.x - x) < 56:
                b.ducks = 0.45
                b.arms = 0

    def evening(self, sky):
        self.sky = sky
        for b in self.people:
            b.evening(sky)
        for it in self.tiny + self.boats + self.gulls:
            it.tint = LIGHT[sky]
        for it in self.shines:
            it.tint = {"sky_gold": "#ffffff", "sky_red": "#ffb98c", "sky_night": "#b4d4ff"}[sky]

    def tick(self, dt, time):
        for b in self.people:
            b.tick(dt, time)
        for t in self.tiny:
            t.tick(dt, time)
        for n, it in enumerate(self.shines):
            it.alpha = 0.5 + 0.5 * math.sin(time * 2.6 + n * 3.1)
            it.x = 235 + math.sin(time * 0.9 + n * 2) * 3
        self.lamps.alpha = (0.95 if self.sky == "sky_night" else 0.6) + math.sin(time * 7) * 0.05 + math.sin(time * 3.1) * 0.08
        for n, g in enumerate(self.gulls):
            a = time * (0.5 + n * 0.12) + n * 2.4
            x = 118 + math.cos(a) * (62 + n * 18)
            g.flip = x < g.x
            g.x, g.y = x, 148 + n * 12 + math.sin(a) * 16
            g.picture = "gull-flap" if int(time * 3 + n) % 3 == 0 else "gull"
        self.next_smoke -= dt
        if self.next_smoke < 0:                 # smoke out of the two chimneys
            self.next_smoke = 0.8
            x, y = random.choice(((589, 186), (641, 192)))
            p = Actor("puff_%d" % random.randint(1, 4), x, y, joint="middle", shadow=False, layer="floor", tint=darker(LIGHT[self.sky], 0.62), scale=0.35, alpha=0.7)
            p.age = 0
            self.smoke.append(p)
        for p in self.smoke:
            p.age += dt
            p.x += (7 + p.age * 3) * dt
            p.y -= 11 * dt
            p.scale = 0.35 + p.age * 0.14
            p.alpha = max(0, 0.7 - p.age * 0.22)
            if p.age > 3:
                p.remove()
        self.smoke = [p for p in self.smoke if p.age <= 3]
