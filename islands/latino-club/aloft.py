"""How the first year ends. A long swing hangs on the biggest kite, and they kept a place on it free for him."""
import math

from minigame import Actor, Key, Line, clamp, pictures

# twelve pictures of each of them with their legs swinging, and eight where the arms go up
pictures("riders.png", 84, 88, " ".join(["ride%d-%d" % (n, i) for n in range(6) for i in range(20)]), whole=True)
pictures("puffs.png", 30, 22, "puff0 puff1 puff2", whole=True)
# where everybody sits, counted from the middle of the swing, and the third place is his. the ones on the outside get on first
SEATS, HIS, FIRST = (-104, -64, -21, 25, 65, 104), 2, (5, 0, 4, 1, 3)
# how far it is from the middle of the big kite down to the seat, and from the middle of the seat out to a rope
ROPE, SIDE, END = 206, 149, 178
# the town goes this far down until they're over the clouds
DEEP = 392
# how hard it pulls back to the middle, how fast it calms down, how much he can push, and how far it goes at most
BACK, DRAG, PUSH, MOST = 6.6, 0.34, 0.44, 0.43


def soft(t):
    """Slow at both ends and fast in the middle."""
    t = clamp(t, 0, 1)
    return t * t * (3 - 2 * t)


class Swing:
    def __init__(self, game):
        self.g = g = game
        self.a, self.w, self.sag, self.sinks, self.time, self.rise, self.most = 0.03, 0., 0., 0., 0., 0., 0.
        self.play_, self.cheers, self.calm, self.waits_, self.on, self.there = False, -9., False, False, False, False
        self.seat = Actor("seat", 320, 262, joint=(186, 11), shadow=False)
        self.dark, self.rope = Line([], "#2c1a2a", 6, layer="floor"), Line([], "#c9ad84", 3, layer="floor")
        self.town = Actor("morning", 320, -42, joint="top", layer="floor", shadow=False)
        self.high = Actor("high", 320, -60, joint="top", layer="floor", shadow=False, z=366)
        self.bank = Actor("bank", 320, -30, joint="middle", layer="floor", shadow=False, z=140)
        self.veil = Actor("bank", 320, 0, joint="middle", layer="air", shadow=False, z=400, alpha=0)
        self.low = [Actor("low", 320 + 688 * n, 340, shadow=False, flip=n == 1, alpha=0) for n in (0, 1)]
        # everything of the town that isn't in the painting, and where it stands
        self.things = [(one, one.z, 1.) for one in [k.who for k in g.nines if k.who.y < 290]] + [(g.crown, g.crown.z, 1.12)] + [(p, p.z, 1.3) for p in g.pots] + [(g.near, g.near.z, 1.3)]
        self.crew = [g.nines[2].who, g.nines[4].who, g.thor, g.nines[0].who, g.nines[6].who, g.nines[8].who]
        self.riders = [Actor("thor" if n == HIS else "ride%d-0" % n, 320, 263 + n * 0.1, joint=(42, 64), shadow=False, alpha=0) for n in range(6)]
        self.flock = [g.kite] + g.nines
        for k in self.flock:
            k.layer, k.from_ = "floor", (k.x, k.y)
        self.far, self.gull, self.was, self.air, self.last = 0., None, 0., None, 0.
        self.up_at = [-9.] * 6

    # ---- what moves all the time

    def always(self):
        while True:
            self.step(self.g.dt)
            yield

    def shows(self, n, i):
        """Picture i of the twenty each of them has. His are a move of thor's, so he keeps the color of his own shirt."""
        one = self.riders[n]
        if n == HIS:
            one.playing, one.frame = "ride", i
        else:
            one.picture = "ride%d-%d" % (n, i)

    def step(self, dt):
        g = self.g
        self.time += dt
        t = self.time
        push = 0
        if self.play_:
            g.chases = not g.arrows[0] and (g.chases or bool(g.mouse_moved))        # whatever he used on the kites, both work up here
            push = g.arrows[0] or (clamp((g.mouse[0] - g.big.x) / 90, -1, 1) if g.chases and g.mouse else 0)
        before = self.last                                          # the gull changes it too, so it's the one from the picture before
        self.w += (-BACK * math.sin(self.a) - (DRAG if not self.calm else 0.9) * self.w + push * PUSH + math.sin(t * 2.5) * 0.09) * dt
        self.a += self.w * dt
        if abs(self.a) > MOST - 0.09:                               # from here on it gets steep, so nobody goes over the top
            self.w -= (self.a - (MOST - 0.09 if self.a > 0 else 0.09 - MOST)) * 34 * dt
            self.a = clamp(self.a, -MOST, MOST)
        self.sinks += (-self.sag * 120 - self.sinks * 7 + self.w * self.w * 620) * dt      # the faster it goes, the heavier they are down there
        self.sag += self.sinks * dt
        big, seat, a = g.big, self.seat, self.a
        big.x += (320 - math.sin(a) * 16 + math.sin(t * 0.8) * 5 - big.x) * min(1, 4 * dt)
        big.angle = math.degrees(a) * 0.35
        x, y = big.x + math.sin(a) * ROPE, big.y + math.cos(a) * ROPE + self.sag
        c, s = math.cos(-a), math.sin(-a)
        seat.x, seat.z, seat.angle = x, seat.y - y, -math.degrees(a)
        lines = []
        for side in (-1, 1):                                        # they turn with the seat and go past the outside of everybody, never behind a head
            lines += [(big.x + side * 108 * c - 33 * s, big.y + side * 108 * s + 33 * c), (x + side * SIDE * c + 8 * s, y + side * SIDE * s - 8 * c), None]
        self.dark.points = self.rope.points = lines
        lifts = clamp((abs(a) - 0.16) * 26, 0, 5) * (1 - min(1, abs(self.w) * 1.4))        # right at the top nobody weighs anything
        for n, one in enumerate(self.riders):
            up = t - self.up_at[n]
            if 0 < up < 0.85:                                       # up they go, the legs fly out, and down again
                i = 12 if up < 0.06 or up > 0.78 else 13 + int((up - 0.06) * 10) % 5 if up < 0.6 else 18 + int((up - 0.6) * 10) % 2
            else:
                i = int(t * 9 + n * 5) % 12
            self.shows(n, i)
            r = SEATS[n]
            one.x = x + r * c
            one.z = one.y - (y + r * s) + lifts
            one.angle = -math.degrees(a) * 0.7
        if self.air:                                                # he's still on his way from the wall to the seat
            one = self.riders[HIS]
            self.air[0] += dt / 0.48
            f, x0, y0 = self.air
            if f >= 1:
                self.air = None
                one.y = 263 + HIS * 0.1
            else:
                y1 = one.y - one.z
                one.y = 300 if f < 0.4 else 263 + HIS * 0.1
                one.x, one.z = x0 + (one.x - x0) * f, one.y - (y0 + (y1 - y0) * f - 200 * f * (1 - f))
                self.shows(HIS, 14 if 0.15 < f < 0.85 else 12)
        if self.gull:
            self.gull.x, self.gull.z, self.gull.angle = x - END * c, self.gull.y - (y - END * s + 2), -math.degrees(a) * 0.7
        self.last = self.w
        if before * self.w < 0 and (push or abs(self.a) > 0.1):
            self.turns(abs(self.a))
        if self.play_ and self.was * a < 0 and abs(self.w) > 0.5:
            self.skims()
        self.was = a
        if self.far:
            self.far = min(1., self.far + dt * 0.8)
            for n, k in enumerate(self.flock):
                q = self.time * 0.8 + n * math.pi / 5
                kx, ky = big.x + math.cos(q) * 262, 62 + math.sin(q) * 46
                f = soft(self.far)
                k.x, k.y, k.angle = k.from_[0] + (kx - k.from_[0]) * f, k.from_[1] + (ky - k.from_[1]) * f, math.cos(q) * 16 + getattr(k, "turned", 0)
        for n, one in enumerate(self.low):
            one.x -= 20 * dt
            if one.x < 320 - 688:
                one.x += 1376

    def turns(self, high):
        """The highest point on one side. The higher it is, the more they like it."""
        g = self.g
        if not self.play_ or self.time - self.cheers < 0.5:
            return
        self.cheers = self.time
        self.most = max(self.most, high)
        g.sound("whoosh")
        if high > 0.17:
            self.hands()
        if high > 0.29:
            g.burst("confetti", (self.seat.x + (SIDE if self.a > 0 else -SIDE), self.seat.y - self.seat.z - 30), 7)
            for k in self.flock:
                if abs(k.x - self.seat.x) < 200:
                    k.pop(1.2)

    def skims(self):
        """At the lowest point their feet go through the clouds, and the faster it is the more fly up."""
        g, way = self.g, 1 if self.w > 0 else -1
        for n in range(3 + int(abs(self.w) * 5)):
            r = (n * 47 + int(self.time * 100)) % 230 - 115
            one = Actor("puff%d" % (n % 3), self.seat.x + r, 261, joint="middle", shadow=False, z=261 - (self.seat.y - self.seat.z + 26), scale=0.7 + 0.1 * (n % 4))
            g.run(self.flies(one, way * (30 + n * 9 % 40), 16 + n * 11 % 20))
        g.sound("cloth")

    def flies(self, one, far, high):
        t, x, z = 0., one.x, one.z
        while t < 0.8:
            t += self.g.dt
            f = t / 0.8
            one.x, one.z, one.alpha = x + far * f, z + high * math.sin(f * 2.4), 1 - f * f
            yield
        one.remove()

    def hands(self):
        for n in range(6):
            if self.riders[n].alpha:
                self.up_at[n] = self.time + 0.05 * abs(n - (5 if self.a > 0 else 0))

    # ---- one thing after the other

    def goes(self):
        g = self.g
        g.run(self.always())
        yield from self.comes()
        yield from self.fills()
        yield from self.climbs()
        yield from self.swings()

    def comes(self):
        """The big one goes up a little more, and what hangs on it comes up behind the wall."""
        g = self.g
        g.sound("rope")
        g.shake(4, 0.3)
        t, low = 0., g.big.y
        while t < 1.1:
            t += g.dt
            g.big.y = low + (38 - low) * soft(t / 1.1)
            self.far = max(self.far, 0.01)
            yield
        self.sinks = 90

    def fills(self):
        g = self.g
        g.call("There's a swing on it!")
        self.on = False                                             # whoever is too quick is the next one who gets on
        for n in FIRST:
            g.run(self.hops(n))
            yield 0.24
        yield 0.5
        self.riders[4].say("We saved you a seat.", 4)               # not the one next to the gap, or it's in his way when he jumps
        g.call("Hop on!")
        key = Key("space", self.riders[HIS].x, 226)
        self.waits_, since = True, self.time
        yield g.until(lambda: self.on, 3.2)
        self.waits_ = False
        key.remove()
        yield from self.hops(HIS)
        self.hands()
        g.sound("win")
        g.cheer([k.who for k in g.nines if k.who.y < 290], 2)
        yield max(0.5, 1.9 - self.time + since)                     # so everybody has read it
        self.riders[4].hush()

    def hops(self, n):
        g, one, rider = self.g, self.crew[n], self.riders[n]
        one.hush()
        one.shadow = False
        g.sound("whoosh")
        if n == HIS:
            self.air = [0., one.x, 281.]
            one.alpha, rider.alpha = 0, 1
            yield g.until(lambda: not self.air, 1)
        else:
            trip = one.toss(rider.x, 264 + n * 0.1, 0.42, 58)
            g.after(0.12, self.looks, one, "west" if SEATS[n] > 0 else "east")
            g.after(0.24, self.looks, one, "south")
            yield trip
            one.alpha, rider.alpha = 0, 1
        rider.pop(1.2)
        self.sinks += 60
        self.w += SEATS[n] * 0.0016
        g.sound("tap")

    def looks(self, one, way):
        one.face = way

    def climbs(self):
        """Up through the clouds. The town sinks away under them."""
        g = self.g
        g.call("Hold on tight!")
        g.sound("wind")
        g.sound("sail")
        g.shake(3, 0.5)
        self.sinks = 160
        self.play_ = True                                           # he can swing right away, also on the way up
        t, low, through = 0., g.big.y, False
        for p in g.petals:
            p.push = 0, 260
        while t < 2.8:
            t += g.dt
            r = soft(t / 2.8)
            if r > 0.7 and not through:
                through = True
                g.call("Swing! Left, right, left, right!")
            down = DEEP * r
            g.big.y = low + (6 - low) * r
            self.town.z = -down
            for one, z, much in self.things:
                one.z = z - down * much
            self.high.z = 366 - (366 + 36) * r                      # it ends 24 over the top, so the mountain isn't cut off
            self.bank.z = 145 - 640 * r                             # closer to us than the rest, so it goes by faster
            self.veil.z, self.veil.alpha = 420 - 1100 * r, 1
            for one in self.low:
                one.alpha = 1 if r > 0.6 else 0
                one.z = -130 * (1 - clamp((r - 0.6) / 0.4, 0, 1))
            yield
        for one, z, much in self.things:                            # nobody can see them anymore
            one.alpha = 0
        for one in (self.veil, self.bank, self.town):
            one.remove()

    def lands(self):
        """The gull that sat on the kites all morning wants to come along."""
        g = self.g
        one = Actor("gull_fat", -50, 60, shadow=False, flip=True)
        g.sound("gull")
        t, x, y = 0., one.x, one.y
        while t < 1.3:
            t += g.dt
            r = soft(t / 1.3)
            one.x, one.y = x + (self.seat.x - END * math.cos(self.a) - x) * r, y + (self.seat.y - self.seat.z + END * math.sin(self.a) - y) * r - 30 * math.sin(r * math.pi)
            yield
        one.y = 262.5
        self.gull = one
        self.w -= 0.35
        self.sinks += 70
        one.pop(1.2)
        g.sound("tap")

    def along(self, n, x, y):
        """Two more of them fly next to the swing for a while, in front of the sun."""
        g = self.g
        one = Actor("gull-flap", 700, y - 40, joint="middle", layer="floor", shadow=False)
        yield 0.8 + n * 0.7
        t, a, b = 0., 700., y - 40.
        while True:
            t += g.dt
            r = soft(t / 2.6)
            one.x, one.y = a + (x - a) * r + math.sin(t * 0.9 + n) * 9 * r, b + (y - b) * r + math.sin(t * 1.7 + n * 2) * 6
            one.picture = "gull" if (t * 5 + n * 1.3) % 4 < 2.6 and r > 0.9 or int(t * 8) % 2 else "gull-flap"
            yield

    def swings(self):
        g = self.g
        g.after(3.2, self.lands)
        self.there = True
        g.run(self.along(0, 552, 104))
        g.run(self.along(1, 598, 138))
        yield 9.2
        g.sound("bell")
        g.dial.text = "9:00"
        g.call()
        self.play_, self.calm = False, True
        yield 0.5
        self.riders[3].say("We're going to be late.", 2.2)
        yield 2.3
        self.riders[1].say("Again!", 2)
        self.hands()
        g.done()
        yield 1.6
