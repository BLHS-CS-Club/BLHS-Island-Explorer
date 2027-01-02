"""The last part of year 1, E for ELEVATION. The bear slides down the mountain on his back like a ship, and his
bandaged leg is the mast. It has to stay up, because a hurt foot goes higher than the heart."""
import math
import random

from giant import Face, Leg, soft
from minigame import Actor, Box, Line, clamp

LONG, HILL = 25, 4                    # so many seconds, and so many degrees the mountain goes down
X, Y = 236, 247                       # the middle of the bear. any higher, and the sign on top covers his foot
BUMPS = (3.0, 5.3, 7.4, 11.0, 12.8, 14.4, 18.4, 20.4, 21.8, 23.2)
GOOSE, CRACK, CLOUDS = 8.2, 15.4, 18.6
PERCH = 65, 46                        # that's where she sits, on the side of his foot. on top the sign would be over her
# how the ground goes by: the picture, how wide it is, where its middle is, how fast it goes, what's in front
ROWS = (("ride_ice", 1196, 270, 0.24, 350, "floor"), ("ride_snow", 688, 304, 0.8, 352, "floor"), ("ride_near", 688, 322, 1.2, 280, None))


class Ride:
    def __init__(self, game):
        self.game, self.t, self.gone, self.fast = game, 0, 0, 60
        self.c = self.s = self.x = self.y = 0
        self.a = self.spin = self.kick = 0      # how far the leg leans, how fast it's falling over, what hits it
        self.side, self.pull, self.busy = -1, 0, 0
        self.fell, self.way, self.up, self.row, self.shown, self.falls = 0, 1, 0, 0, -1, 0
        self.pitch = self.high = self.nod = self.jump = 0
        self.goose = self.hut = None
        self.sits = self.rises = 0
        self.edges = [-900, -900]
        self.hops = [0] * 4
        self.night = False
        self.day = Actor("pass_sky", 320, 342, layer="floor", shadow=False)
        self.sky = Actor("night_sky", 320, 343, layer="floor", alpha=0, shadow=False)
        self.rows = [[Actor(p, 0, y, layer=l, joint="middle", shadow=False) for i in range(2)] for p, w, h, r, y, l in ROWS]
        self.cliffs = [Actor("ride_cliff", -400, 353, layer="floor", joint="top", angle=HILL, shadow=False) for i in range(2)]
        self.firs = [Actor("snow_fir", 0, 351, layer="floor", joint="bottom", scale=0.55 + 0.12 * (i % 3), tint="#8c7aa8", shadow=False) for i in range(5)]
        self.close = [Actor("close_tip", -300, 700 + i, layer="air", joint="bottom", scale=1.15, shadow=False) for i in range(2)]
        self.front = Leg(0, 250)
        self.mast = Leg(0, 251)
        self.strips = [Actor("strip-8", 0, 252, joint="middle", shadow=False) for i in range(7)]
        self.belly = Actor("giant_belly", 0, 255, joint="middle", shadow=False)
        self.heart = Actor("soft_glow", 0, 256, joint="middle", tint="#ff5a5a", scale=1, shines=34, shadow=False)
        self.face = Face(0, 258, z=0)
        self.face.beside = (22, -96)
        self.friends = game.friends
        for i, friend in enumerate(self.friends):
            friend.stop()
            friend.angle, friend.z, friend.shadow, friend.y = 0, 0, False, 260
            friend.face = "east"
            friend.joint = "bottom"
        self.friends[4].joint, self.friends[4].y, self.friends[4].face = "top", 253, None
        self.wild = False
        self.thor = Actor("thor_balance", 0, 257, joint="bottom", shadow=False)
        self.rope = Line([], "#efe6d2", 2)
        self.spray = game.bits
        self.spray.falls = 520
        self.mound = Actor("mound", -300, 279, joint="bottom", shadow=False)
        self.white = Box(320, 900, 760, 420, "#ffffff", z=555, layer="screen")
        self.light = 1.0                        # how white it is
        self.puffs = []
        # the letters come back at the end. their light and their bright rim have to go too, or you see four empty squares in the sky
        for block in game.ices.values():
            block.alpha, block.lit, block.shines = 0, False, 0
        game.darkness = 0.12
        self.place()

    # ---- what happens on the way

    def story(self):
        game = self.game
        game.shake(10, 0.5)
        game.sound("stone")
        self.spray.spray(300, 250, 281, 24, 420, 330, size=1.6)
        self.face.feels("shut", 0.5)
        game.call("ELEVATION.  Keep his foot up", "0 of 20 seconds")
        yield game.until(lambda: self.t > GOOSE)
        yield from self.lands_on_it()
        yield game.until(lambda: self.t > CRACK)
        yield from self.crack()
        yield game.until(lambda: self.t > CLOUDS)
        yield from self.clouds()
        yield game.until(lambda: self.t > LONG)
        yield from self.stops()

    def tells(self):
        """The key that helps right now. It's pale while the leg stands well, and gone once he has done it for a while."""
        shows, thor = self.game.shows, self.thor

        def show(key=None, word="", now=True):
            shows(key, word, now, thor, 0, -32)
        if self.fell > 0:
            return show("space", "Pull it up")
        lean = self.a + self.spin * 0.4
        if self.sits:
            return show("left" if self.sits > 0 else "right", "Pull away from the goose")
        if abs(lean) < 0.1 or self.rises > 0:
            return show()
        show("left" if lean > 0 else "right", "Pull", now=abs(lean) > 0.2)

    def lands_on_it(self):
        """A goose sits down on one side of his toes. Lean the other way for a second, and she leaves."""
        game, way = self.game, -1 if self.a > 0 else 1
        self.goose = Actor("goose", 700, 262, z=300, flip=True, joint="bottom", shadow=False)
        game.sound("gull")
        for i in range(36):
            x, y = self.mast.spot(-way * PERCH[0], PERCH[1])
            self.goose.x += (x - self.goose.x) / (36 - i)
            self.goose.z += (262 - y - self.goose.z) / (36 - i)
            yield
        self.sits, self.tired = way, 0
        self.face.feels("look")
        # a bubble over her would be under the sign, so she says it to the side
        game.float("Honk!", (self.goose.x + way * 40, 262 - self.goose.z + 32))
        yield game.until(lambda: self.tired > 0.9, 5)
        self.sits = 0
        game.sound("wings")
        goose, self.goose = self.goose, None
        for i in range(40):
            goose.x += way * 7
            goose.z += 5
            goose.angle += way * 5
            yield
        goose.remove()

    def crack(self):
        """There's nothing under him for a moment."""
        game = self.game
        game.sound("whoosh")
        game.slow(1.5, speed=0.55)
        self.face.says("Wheeeee", 1.2)
        self.edges = [self.gone + 420, self.gone + 1010]
        for i in range(66):
            self.jump = math.sin(math.pi * i / 66)
            yield
        self.jump = 0
        game.shake(9, 0.4)
        game.sound("stone")
        self.spray.spray(330, 262, 281, 26, 420, 330, -120, size=1.7)
        self.spin += 0.55 * (1 if self.a > 0 else -1)

    def clouds(self):
        """He dives into the clouds, and under them it's night."""
        game = self.game
        game.sound("wash")
        for i in range(7):
            self.puffs.append([Actor(random.choice(("puff_1", "puff_2")), 0, 800 + i, layer="air", joint="middle", scale=2.6 + i % 3 * 0.5, shadow=False), 860 + i * 110, 70 + i % 3 * 90, 1150])
        yield 0.55
        for i in range(16):
            self.light = max(self.light, i / 15)
            yield
        self.light = 1.25
        self.night, self.sky.alpha = True, 1
        game.darkness = 0.42
        for row, dye in zip(self.rows, ("#6a78c0", "#8f9ce0", "#a4b0ee")):
            for a in row:
                a.tint = dye
        for fir in self.firs:
            fir.tint = "#3c4680"
        game.lantern = Actor("lit_lantern", 0, 259, joint="top", shines=95, shadow=False)

    def stops(self):
        """There's the hut. He brakes, and his foot goes up on its roof."""
        game = self.game
        self.hut = Actor("hut", 860, 249, z=-15, joint="bottom", shadow=False)
        self.window = Actor(None, 860, 249, shines=90)
        self.fell = self.pull = 0
        game.shows(who=self.thor)
        self.ends = 1
        game.call("The hut! His foot can rest there")
        game.sound("sand")
        speed = self.fast
        for i in range(80):
            k = i / 79
            self.fast = speed * (1 - k)
            self.hut.x = 860 - 346 * (1 - (1 - k) ** 2)
            if i % 3 == 0:
                self.spray.spray(585, 280, 281, 3, 120, 330 * (1 - k) + 60, 160, size=1.8)
            yield
        for i in range(24):
            self.a = soft(self.a, 0.78, 1 / 60, 7)
            yield
        self.a, self.nod = 0.78, 6
        game.shake(8, 0.3)
        game.sound("cloth")
        self.spray.spray(500, 130, 281, 12, 200, 160)
        self.face.feels("happy")
        self.face.says("Ahhhh", 1.4)
        if self.up >= 8:
            block = game.ices["e"]
            block.layer, block.x, block.y, block.z, block.scale = None, 400, 283, 190, 1.1
            game.pops("e")
        yield 1.5
        # the roof was full of snow
        game.sound("wash")
        for i in range(8):
            self.spray.spray(420 - i * 34, 150, 281, 4, 60, 40, -160, size=2)
            self.light = max(self.light, (i - 3) / 4)
            yield 0.05
        self.light = 1.3
        heaps = []
        for friend in self.friends + [self.thor]:
            heaps.append((friend, Actor("splat", friend.x, 262, z=262 - friend.y + friend.z - 6, joint="bottom", scale=1.7, shadow=False)))
        yield 0.9
        for friend, heap in heaps:
            self.spray.spray(heap.x, 262 - heap.z - 30, 281, 5, 110, 190)
            game.sound("pop")
            friend.hop(18, 0.35)
            heap.grow(0.5, 0.3)
            yield 0.17
        self.face.feels("happy")
        game.cheer(self.friends)
        game.sound("win")
        for i, c in enumerate("rice"):
            block = game.ices[c]
            block.layer, block.y, block.z, block.alpha = None, 283, 60, 1
            block.lit, block.shines = c in game.earned, 34 if c in game.earned else 0
            block.x, block.scale = 250 + i * 44, 1.1
            block.toss(250 + i * 44, 283, 0.4, 40)
            yield 0.1
        yield 1.3
        lines = ["You kept his foot up for %d of 20 seconds." % self.up]
        won = game.score >= game.goals[0]
        game.finish("His foot is higher than his heart" if won else "His ankle is still too big", *lines)

    # ---- his hands

    def heave(self):
        """Every press helps when the leg lies in the snow."""
        if self.fell > 0.1:
            self.busy = 1.2
            self.fell = max(0.05, self.fell - 0.42)
            self.a -= self.way * 0.07
            self.game.sound("rope")
            self.spray.spray(*self.mast.spot(0, 30), depth=281, many=2)

    def leans(self):
        """Where he pulls, from -1 left to 1 right. With the mouse it's the side of the bear he's on."""
        game = self.game
        across = game.arrows[0]
        if game.mouse_moved:
            self.mouse, self.busy = True, 3
        if across:
            self.mouse = False
            if across != self.pull:
                self.busy = 3
            return across
        if getattr(self, "mouse", False) and game.mouse:
            off = (game.mouse[0] - self.mast.x) / 100
            return 0 if abs(off) < 0.12 else clamp(off, -1, 1)
        return 0

    # ---- one step

    def step(self, dt):
        game = self.game
        self.t += dt
        self.fast = soft(self.fast, 430, dt, 0.9) if not getattr(self, "ends", 0) else self.fast
        self.gone += self.fast * dt * (0.5 if self.jump else 1)
        self.busy = max(0, self.busy - dt)
        self.light = max(0, self.light - dt * 2.2)
        self.white.alpha = clamp(self.light, 0, 1)
        self.bumps(dt)
        if not getattr(self, "ends", 0):
            self.pull = self.leans()
            self.leg_moves(dt)
            self.counts(dt)
            self.tells()
        self.place()
        self.ground()
        x, y = self.mast.spot(0, 60)
        self.nod = soft(self.nod, 0, dt, 5)
        self.face.look(x, y, dt)
        if self.fast > 90 and not self.jump:
            if self.t % 0.05 < dt:
                x, y = self.front.spot(30, 10)
                self.spray.fly(x + 20, y - 20 + random.uniform(-10, 30), 281, random.uniform(-260, 60), random.uniform(-260, -90), 0.6, 1.5)

    def bumps(self, dt):
        """You see them coming: his front foot goes up first, then the wave runs through him, and last his head nods."""
        self.kick = self.high = 0
        wave, front = 0, 0
        for b in BUMPS:
            k = self.t - b
            if -0.5 < k < 1.2 and not getattr(self, "ends", 0):
                more = 1.1 * (1 + self.t / 24)
                if 0 <= k < 0.2:
                    self.kick = -2.4 * more
                if 0.45 <= k < 0.65:
                    self.kick = 2.2 * more
                if 0 <= k < 0.45:
                    front = 13 * math.sin(math.pi * k / 0.45)
                if 0.1 <= k < 0.9:
                    wave = -5 * math.sin(2 * math.pi * (k - 0.1) / 0.8)
                    self.high = 14 * math.sin(math.pi * (k - 0.1) / 0.8)
                if 0.62 <= k < 0.62 + dt:
                    self.nod = -9
                    self.game.sound("sand")
                    self.hops[0] = self.hops[1] = 20
                if 0.3 <= k < 0.3 + dt:
                    self.hops[2], self.hops[3] = 18, 26
                if 0 <= k < dt:
                    self.spray.spray(600, 268, 281, 8, 160, 260, -60, size=1.5)
                    self.game.shake(3)
                self.mound.x = 575 - k * self.fast
                break
        else:
            self.mound.x = -300
        self.pitch, self.lifted = wave - 7 * self.jump, front

    def leg_moves(self, dt):
        """The leg wants to fall over, he pulls against it, and the bumps and the goose push."""
        if self.fell > 0:
            self.fell -= dt
            self.a = soft(self.a, self.way * 1.12, dt, 10)
            if self.fell <= 0:
                self.fell, self.spin, self.rises = 0, 0, 0.55
                self.game.sound("whoosh")
            return
        if self.rises > 0:
            # everybody heaves, and it's up again
            self.rises -= dt
            self.a = soft(self.a, self.way * 0.07, dt, 8)
            return
        a, dt = self.a, dt * (0.6 if self.jump else 1)
        # it falls over slowly at first. there's time to see where it leans and to find the key
        heavy = clamp(0.3 + self.t / 30, 0.3, 1) * (1 - 0.15 * self.game.lost_rounds)
        goose = self.sits * 0.8 * heavy
        self.spin += (3.8 * heavy * math.sin(a) + 3.9 * (0.4 + 0.6 * heavy) * self.pull + self.kick * heavy + goose - (2.25 - 1.5 * heavy) * self.spin) * dt
        self.a += self.spin * dt
        if abs(self.a) > 0.87 and self.spin * self.a > 0:
            self.way = 1 if self.a > 0 else -1
            self.fell, self.row, self.spin = 2.4, 0, 0
            self.falls += 1
            game = self.game
            game.shake(6)
            if self.way < 0:
                self.face.feels("shut", 1.6)
                self.face.says("Ow", 1)
                game.sound("cloth")
            else:
                game.sound("sand")
            self.spray.spray(338 + self.way * 190, 220, 281, 14, 200, 220, size=1.5)
            game.float("His foot fell down", (338, 120))

    def counts(self, dt):
        if self.fell > 0 or self.t < 0.6 or self.t > LONG or not self.busy:
            self.row = 0 if self.fell > 0 else self.row
            return
        was, self.up, self.row = self.up, min(20, self.up + dt), self.row + dt
        if self.sits and self.pull * self.sits < 0:
            self.tired += dt
        if int(self.up) > int(was):
            game = self.game
            game.score += 4 * min(5, int(self.row))
            game.call("ELEVATION.  Keep his foot up", "%d of 20 seconds" % self.up)
            if int(self.row) in (5, 10, 15):
                game.cheer(self.friends)
                game.sound("right")

    def on(self, u, v):
        """Where a spot on the bear is on the screen."""
        return self.x + u * self.c - v * self.s, self.y + u * self.s + v * self.c

    def place(self):
        """Everything that lies, stands or hangs on the bear."""
        deck = HILL + self.pitch
        self.c, self.s = math.cos(math.radians(deck)), math.sin(math.radians(deck))
        self.x, self.y = X, Y - self.high - 26 * self.jump
        lean = math.degrees(self.a)
        x, y = self.on(25, 7)
        self.belly.x, self.belly.z, self.belly.angle = x, 255 - y, deck
        x, y = self.on(-26, -30)
        self.heart.x, self.heart.z, self.heart.scale = x, 256 - y, 0.9 + 0.2 * max(0, math.sin(self.t * 7.5))
        x, y = self.on(-92, -54)
        self.face.x, self.face.z, self.face.angle = x, 258 - y, deck - 90 + self.nod
        x, y = self.on(126, 26)
        self.front.x, self.front.z = x, 250 - y
        self.front.lean(deck - 90 - getattr(self, "lifted", 0))
        x, y = self.on(102, 34)
        self.mast.x, self.mast.z = x, 251 - y
        self.mast.lean(180 + lean)
        for i, strip in enumerate(self.strips):
            x, y = self.mast.spot(0, 92 + 13 * i)
            strip.x, strip.z, strip.angle = x, 252 - y, lean - (4 if i % 2 else 2)
        # he pulls from the left or from the right, and hops over when he changes his mind
        if self.pull:
            self.side = 1 if self.pull > 0 else -1
        self.at = soft(getattr(self, "at", -1), self.side, 1 / 60, 13)
        x, y = self.on(102 + 78 * self.at, -36 + 9 * self.at)
        hop = 26 * (1 - self.at * self.at)
        self.thor.x, self.thor.z, self.thor.flip = x, 257 - y + hop + 10 * self.jump, self.side < 0
        self.thor.angle = clamp(self.pull * 20, -20, 20) + deck
        x2, y2 = self.mast.spot(0, 30)
        self.rope.points = [(x2, y2), (x + 26 * -self.side, y - hop - 46)] if self.t > 0.3 else []
        for i in range(4):
            # two on his belly, and two on the leg that lies in front, where it goes up first
            if i < 2:
                x, y = self.on(-62 + 34 * i, -24 - 8 * i)
            else:
                x, y = self.front.spot((44, 74)[i - 2], (128, 40)[i - 2])
            friend = self.friends[i]
            friend.x, friend.z, friend.angle = x, 260 - y + 16 * self.jump + self.hops[i], deck + 4 * math.sin(self.t * 5 + i)
            self.hops[i] = max(0, self.hops[i] - 1.6)
        # the last one holds on to his toe with both hands, and the wind has him
        x, y = self.mast.spot(47, 62)
        friend = self.friends[4]
        friend.picture = "hangs_%d" % (1 + int(self.t * (7 if self.fast > 90 else 2)) % 2)
        friend.x, friend.z = x, 253 - y
        friend.angle = min(80, self.fast / 5) + 8 * math.sin(self.t * 9)
        self.arms(self.jump > 0.04 or self.t < 0.9 or CLOUDS < self.t < CLOUDS + 1.3)
        if self.goose and self.sits:
            x, y = self.mast.spot(-self.sits * PERCH[0], PERCH[1])
            self.goose.x, self.goose.z, self.goose.angle = x, 262 - y, lean
        if self.night:
            x, y = self.on(-62, -60)
            self.game.lantern.x, self.game.lantern.z = x + 16, 259 - y
        if self.hut:
            self.window.x, self.window.y, self.window.z = self.hut.x - 20, 249, 25

    def arms(self, wild):
        """When he flies, everybody throws both arms up, like on a roller coaster."""
        if wild != self.wild:
            self.wild = wild
            for i, (friend, who) in enumerate(zip(self.friends[:4], self.game.names)):
                friend.picture, friend.face = ("up_%d" % (i + 1), None) if wild else (who, "east")

    def ground(self):
        """The mountain goes by."""
        c, s = math.cos(math.radians(HILL)), math.sin(math.radians(HILL))
        gap = min(1, self.jump * 3)
        for (p, wide, high, rate, depth, layer), row in zip(ROWS, self.rows):
            under = high + (gap * 300 if rate > 0.5 else 120 * self.jump)
            for i, a in enumerate(row):
                d = (i * wide - self.gone * rate) % (2 * wide) - wide
                a.x, a.z, a.angle = 320 + d * c, depth - under - d * s, HILL
        for i, fir in enumerate(self.firs):
            x = (i * 190 + i % 2 * 60 - self.gone * 0.42) % 950 - 130
            fir.x, fir.z = x, 351 - (226 + (x - 320) * s) - 110 * self.jump
        for i, fir in enumerate(self.close):
            fir.x = (i * 1130 - self.gone * 1.75) % 2300 - 260
            fir.z = fir.y - 392 - 150 * self.jump
        # the edge he jumps off, and the one he comes down on
        for cliff, there in zip(self.cliffs, self.edges):
            cliff.x = there - self.gone
            cliff.z = 353 - (246 + (cliff.x - 320) * s) - 150 * self.jump
        self.mound.z = 279 - 304 - (self.mound.x - 320) * s + 14 - 200 * self.jump
        for i, flakes in enumerate(self.game.snow):
            fast = 150 if i < 2 else 420
            flakes.x, flakes.z = 320 + 688 - (self.t * fast + i % 2 * 688) % 1376, flakes.y - 342
        for puff in self.puffs[:]:
            puff[1] -= puff[3] / 60
            puff[0].x, puff[0].z = puff[1], puff[0].y - puff[2]
            if puff[1] < -260:
                puff[0].remove()
                self.puffs.remove(puff)
