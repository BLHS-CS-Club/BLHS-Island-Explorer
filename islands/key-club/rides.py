"""June, and he's late. Everybody he helped in the year helps him now, and every clock he catches on the way is an hour."""
import math
import random

from minigame import Actor, clamp

from jobs import Job


class Ride(Job):
    """Clocks come along, and he catches them."""
    month, line = "June", "Catch the clocks, each is an hour"
    seconds = 11
    reading = .5
    counted = True
    first, apart = .3, 1.15                                 # when the first clock comes and how long until the next one
    hurry = 1.6                                             # how much faster the last clock is
    places = ()
    tall = 31                                               # how far off he can be, up and down

    def set_up(self):
        self.clocks, self.sent, self.got = [], 0, 0
        self.slow = 1 - .1 * self.ease
        self.apart = self.apart / self.slow
        self.ready_up()
        self.live(0)

    def ready_up(self):
        pass

    def me(self):
        """Where the middle of him is."""
        return self.thor.x - self.x0, self.thor.y - self.thor.z - 38

    def send(self, place):
        one = self.put("h_clock", 690, 0, shadow=False, layer="air")
        one.px, one.py, one.vx1, one.vy1 = 690, place, -310 * self.slow, 0
        return one

    def go(self, dt):
        if self.sent < len(self.places) and self.time > self.first + self.sent * self.apart:
            self.clocks.append(self.send(self.places[self.sent]))
            self.sent += 1
            if self.sent == len(self.places) and not self.ease:         # the last one's in a hurry, but not after a lost round
                self.clocks[-1].vx1 *= self.hurry
                self.clocks[-1].vy1 *= self.hurry
        self.move(dt)

    def tick(self, dt, on):
        Job.tick(self, dt, on)
        mx, my = self.me()
        for one in list(self.clocks):
            one.px += one.vx1 * dt
            one.py += one.vy1 * dt
            one.x, one.y = self.x0 + one.px, one.py + 27 + math.sin(self.age * 6 + one.px * .02) * 3
            one.angle = math.sin(self.age * 9) * 9
            if abs(one.px - mx) < 44 and abs(one.py - my) < self.tall and not self.game.over:
                self.clocks.remove(one)
                self.got += 1
                self.game.catch(one)
            elif one.px < -40 or one.py > 340:
                self.clocks.remove(one)
                one.remove()

    def move(self, dt):
        pass

    def hours(self):
        return self.got

    def ready(self):
        return self.sent == len(self.places) and not self.clocks

    def end(self):
        yield .05


class Sled(Ride):
    """The big dog pulls him through the woods."""
    word = "STEER!"
    place = "h_jungle"
    drift = (("green-leaf", "round-leaf", "blossom"), -520, 20, .1, None)
    places = (176, 268, 176, 262)

    def ready_up(self):
        self.trunks = [self.put("h_trunk", 200 + 420 * k, 214, shadow=False, tint="#9fb8a4") for k in range(2)]
        self.hand = self.put(None, 210, 262, shadow=False, alpha=0)
        self.dog = self.put("dog0", 420, 262)
        self.sled = self.put("h_sled", 210, 262)
        self.thor = self.put("t29", 196, 262, shadow=False)
        self.rope = self.line_of("#8d3a2c", 3)
        self.dog_y = 262

    def move(self, dt):
        self.hand.steer(250, (self.x0 + 210, 214, self.x0 + 210, 298))

    def hint(self):
        far = self.clocks[0].py + 36 - self.hand.y if self.clocks else 0
        if abs(far) < 18:
            return None
        return "up" if far < 0 else "down", "Steer", True, 186, self.hand.y - 122

    def live(self, dt):
        t, y = self.age, self.hand.y
        self.dog_y += (y - self.dog_y) * min(1, dt * 14)
        for one in self.trunks:
            one.x -= 640 * dt
            if one.x < self.x0 - 160:
                one.x += 960
        hop = abs(math.sin(t * 13)) * 5
        self.dog.picture = "dog%d" % (int(t * 20) % 8)
        self.dog.y, self.dog.x = self.dog_y, self.x0 + 418 + math.sin(t * 5) * 8
        self.sled.y, self.sled.z, self.sled.angle = y, hop, clamp((self.dog_y - y) * .5, -10, 10) + math.sin(t * 13) * 2
        self.thor.x, self.thor.y, self.thor.z = self.x0 + 186, y + 1, hop + 22
        self.thor.picture = "t%d" % (29 + int(t * 5) % 3)
        self.rope.points = [(self.x0 + 268, y - hop - 34), (self.dog.x - 40, self.dog_y - 48), (self.dog.x + 34, self.dog_y - 62)]
        self.bit("puff", 150 + random.randint(-20, 20), y - 4, -random.randint(200, 420), -random.randint(10, 70), .35) if dt and random.random() < .5 else None

    def me(self):
        return 250, self.hand.y - 36


class Fly(Ride):
    """The balloons lift him over the clouds."""
    word = "FLY!"
    tall = 25
    hurry = 1.4
    place = "h_clouds"
    drift = (("blossom",), -200, 6, .25, "#ffd9c8")
    places = (156, 214, 160, 212)

    def ready_up(self):
        self.y, self.vy = 200, 0
        self.thor = self.put("t23", 200, 200, joint=(44, 8), shadow=False, layer="air")
        self.bunch = [self.put("balloon%d" % k, 200, 120, shadow=False) for k in range(5)]
        self.gulls = [self.put("gull-flap", 500 + 300 * k, 90 + 60 * k, shadow=False) for k in range(2)]
        self.puffs = [self.put(("h_cloud_1", "h_cloud_3")[k % 2], 140 + 230 * k, 300 + 12 * (k % 3), shadow=False, layer=("air" if k % 2 else None)) for k in range(4)]

    def move(self, dt):
        up = self.game.mouse_down or self.game.held("space") or self.game.held("up")
        self.vy += (-560 if up else 420) * dt
        self.vy = clamp(self.vy, -230, 210)
        self.y += self.vy * dt
        if self.y < 138 or self.y > 224:
            self.y, self.vy = clamp(self.y, 138, 224), 0

    def hint(self):
        """Bright while he's below the clock, and pale when he can let go."""
        if not self.clocks:
            return "space", "Hold", False, 84, self.y + 20
        return "space", "Hold", self.y + self.vy * .2 > self.clocks[0].py - 24, 84, self.y + 20

    def live(self, dt):
        t = self.age
        self.thor.y = self.y + math.sin(t * 3) * 2
        self.thor.angle = math.sin(t * 2.4) * 10
        self.thor.picture = "t%d" % (22 + int(t * 5) % 3)
        for k in range(5):
            one, a = self.bunch[k], (k - 2) * 25
            one.x += (self.x0 + 204 + a * 1.2 + math.sin(t * 3 + k) * 3 - one.x) * min(1, dt * 12 + .01)
            one.y += (self.y - 8 + abs(a) * .28 - (24 if k % 2 else 0) - one.y) * min(1, dt * 12 + .01)
            one.angle = a * .45
        for one in self.gulls:
            one.x -= 150 * dt
            one.picture = "gull-flap" if int(t * 7) % 2 else "gull"
            if one.x < self.x0 - 40:
                one.x += 740
        for k in range(4):
            one = self.puffs[k]
            one.x -= (420 if k % 2 else 250) * dt
            if one.x < self.x0 - 90:
                one.x += 920

    def me(self):
        return self.thor.x - self.x0, self.y + 22


class Pickup(Ride):
    """The truck takes him along, and he jumps on the back of it."""
    word = "JUMP!"
    place = "h_harbor"
    places = (128, 118, 128, 112)
    first, apart = .5, 1.25
    hurry = 1                                               # the gulls are enough here
    street = 270
    tall = 42
    taps = True

    def ready_up(self):
        self.strips = []
        for k in range(2):
            self.strips.append(self.put("h_harbor", 688 * k + 320, 342, shadow=False, flip=k == 1, layer="floor"))
        self.truck = self.put(None, 150, self.street + 46, z=46, shadow=False)
        self.truck.attach(Actor("h_pickup"), 96, 0)
        self.wheels = [Actor("h_wheel", joint="middle") for far in (29, 161)]
        for wheel, far in zip(self.wheels, (29, 161)):
            self.truck.attach(wheel, far, -16)
        self.driver = self.put("judge-man", 277, self.street + 45, z=88, face="east", shadow=False)
        self.thor = self.put("t9", 206, self.street + 47, shadow=False)
        self.high, self.up = 0, 0
        self.pressed = self.flat = 0
        self.gulls = []

    def press(self, key):
        if key in ("space", "up", "enter"):
            self.pressed = .3

    def tapped(self, x, y):
        self.pressed = .16

    def hint(self):
        soon = [(one.px - 206) / -one.vx1 for one in self.clocks]
        return "space", "Jump", self.high <= 0 and self.flat <= 0 and any(.1 < s < .75 for s in soon), 106, 176

    def move(self, dt):
        self.pressed = max(0, self.pressed - dt)
        self.flat = max(0, self.flat - dt)
        if len(self.gulls) < min(self.sent, 3):
            self.gulls.append(self.put("gull-flap", 690 + 330 * .55, 170, z=30, shadow=False, layer="air"))
        for one in self.gulls:
            if not one.gone and abs(one.x - self.thor.x) < 30 and self.high > 40 and self.flat <= 0:
                self.flat = .6                              # that was the gull, and he lies on his back for a while
                self.up = min(self.up, 0)
                self.game.sound("gull")
                self.game.shake(4, .2)
                self.game.burst("dust", self.thor, 8)
        if self.pressed and self.high <= 0 and self.flat <= 0:
            self.up, self.pressed = 390, 0
            self.game.sound("sail")
            self.game.burst("dust", (self.x0 + 206, self.street - 46), 5)

    def live(self, dt):
        t = self.age
        for one in self.strips:
            one.x -= 300 * dt
            if one.x < self.x0 - 368:
                one.x += 1376
        self.up -= 900 * dt
        self.high = max(0, self.high + self.up * dt)
        shake = math.sin(t * 21) * 1.2
        self.truck.z = 46 + shake
        self.truck.angle = math.sin(t * 9) * .8
        self.driver.z = 88 + shake
        for wheel in self.wheels:
            wheel.angle += 1100 * dt
        self.thor.z = 47 + 45 + shake + self.high
        for one in self.gulls:
            if not one.gone:
                one.x -= 330 * dt
                one.picture = "gull-flap" if int(t * 8) % 2 else "gull"
                if one.x < self.x0 - 40:
                    one.remove()
        if self.flat > 0:
            self.thor.picture = "t45"
        elif self.high > 3:
            self.thor.picture = "t%d" % (24 if self.up > 0 else 21)
        else:
            self.thor.picture = "t9"

    def me(self):
        return 206, self.street - 45 - self.high - 40


class Spout(Ride):
    """The whale carries him over the bay on its fountain."""
    word = "CATCH!"
    place = "h_bay"
    places = (130, 470, 220, 540)
    first, apart = .3, 1.2
    drift = (("blossom",), 30, 20, .4, "#fff0d8")

    def ready_up(self):
        self.whale = self.put("h_whale", 400, 384, shadow=False)
        self.hand = self.put(None, 320, 140, shadow=False, alpha=0)
        self.jets = [self.line_of(color, wide, layer=None) for color, wide in (("#5fb7cf", 26), ("#a9e4ee", 16), ("#f2feff", 6))]
        for one in self.jets:
            one.y = 0
        self.thor = self.put("t45", 320, 300, layer="air", shadow=False)
        self.was, self.tilt, self.high = 320, 0, 0

    def send(self, place):
        one = self.put("h_clock", place, 0, shadow=False, layer="air")
        one.px, one.py, one.vx1, one.vy1 = place, -30, 0, 112 * self.slow
        return one

    def move(self, dt):
        self.hand.steer(430, (self.x0 + 70, 140, self.x0 + 570, 140))

    def hint(self):
        far = self.clocks[0].px - (self.hand.x - self.x0) if self.clocks else 0
        if abs(far) < 30:
            return None
        return "left" if far < 0 else "right", "Catch", True, self.hand.x - self.x0 + (-84 if far < 0 else 84), 176

    def live(self, dt):
        t = self.age
        x = self.hand.x - self.x0
        dx = x - self.was
        self.was = x
        self.tilt += (clamp(dx * 5, -22, 22) - self.tilt) * min(1, dt * 10)
        base = x + 88
        self.whale.x = self.x0 + base + math.sin(t * 2) * 3
        self.whale.y = 386 + math.sin(t * 3) * 5
        top = 138 + math.sin(t * 7) * 5 - self.high
        foot = self.whale.y - 184
        for k in range(3):
            self.jets[k].points = [(self.x0 + x + math.sin(t * 13 + n * 1.3 + k) * (2.5 + n * .5) - self.tilt * .5 * (1 - n / 6), top + 6 + (foot - top) * n / 6) for n in range(7)]
        self.thor.x, self.thor.y = self.x0 + x, 300
        self.thor.z = 300 - top - 24
        self.thor.picture = "t%d" % (44 + int(t * 6) % 3)
        self.thor.angle = self.tilt
        if dt:
            for i in range(2):
                self.bit("splash", x + random.randint(-14, 14), top + 8, random.randint(-150, 150), -random.randint(20, 150), .7, 620)

    def me(self):
        return self.was, 128 - self.high

    def end(self):
        """One big breath, and he flies right into the sun."""
        self.game.sound("blow")
        self.game.sound("whoosh")
        self.game.shake(6, .4)
        for i in range(26):
            self.high += 3 + i * .7
            yield


RIDES = (Sled, Fly, Pickup, Spout)
