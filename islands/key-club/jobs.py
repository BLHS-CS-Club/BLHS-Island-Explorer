"""The jobs of year 4. Each one is a place of its own, one word, and about seven seconds."""
import math
import random

from minigame import Actor, Line, Words, clamp, people, pictures, shuffled

WIDE = 688                                                  # how far it is from one place to the next one
GOLD, CREAM, TEAL = "#ffd75e", "#fff3c8", "#8fe0d8"
people("grandmother judge-man-gray judge-woman-green judge-man sister brother")
CLASS = people("girl-braids boy-red-hair girl-curls boy-backpack boy-black-hoodie girl-blond-curls boy-teal-sweater girl-red-braids")
pictures("h_thor.png", 96, 88, " ".join("t%d" % k for k in range(63)), whole=True)
pictures("h_mud.png", 104, 84, " ".join("mud%d" % k for k in range(12)), whole=True)
pictures("h_weeds.png", 104, 84, " ".join("weeds%d" % k for k in range(12)), whole=True)
pictures("h_dog.png", 176, 100, " ".join("dog%d" % k for k in range(10)), whole=True)
pictures("h_kids.png", 112, 136, " ".join("kid%d" % k for k in range(8)), whole=True)
pictures("h_balloons.png", 84, 127, "balloon0 balloon1 balloon2 balloon3 balloon4", whole=True)
pictures("h_awnings.png", 124, 24, "awning0 awning1", whole=True)
pictures("h_corn.png", 80, 80, "corn0 corn1 corn2", whole=True)
pictures("h_raccoon_run.png", 91, 45, " ".join("rr%d" % k for k in range(11)), whole=True)


PALE = .7                                                  # a key whose turn it isn't yet


class Job:
    """One job. It has a word, a month, a place, and a few seconds."""
    word = month = line = ""
    place = "h_pier"
    seconds = 5.2
    dark = 0
    reading = .75                                           # so long the big word is there, and his time doesn't run yet
    taps = False                                            # True when every press counts, so hammering the keys is no help
    counted = False                                         # True when he gets his hours on the way and not at the end
    drift = None                                            # what flies through the air: pictures, how fast, seconds between two, tint

    def __init__(self, game, nr):
        self.game, self.x0 = game, nr * WIDE
        self.all, self.bits = [], []
        self.time = self.age = self.next_drift = self.on_for = 0
        self.ease = min(3, game.lost_rounds)                # everything's a bit slower after a lost round
        self.over = False
        self.put(self.place, 320, -42, joint="top", layer="floor", shadow=False)
        self.set_up()
        for i in range(8):
            self.blow(i * 80 + 30)

    def put(self, picture, x, y, **settings):
        one = Actor(picture, self.x0 + x, y, **settings)
        self.all.append(one)
        return one

    def line_of(self, color, wide, **settings):
        one = Line([], color, wide, **settings)
        self.all.append(one)
        return one

    def thor_at(self, x, y, picture="t9", **settings):
        return self.put(picture, x, y + 4, **settings)

    def bit(self, picture, x, y, sx=0, sy=0, life=.6, fall=0, turns=0, front=297, **settings):
        """Something small that flies by, and then it's gone."""
        if len(self.bits) > 24:
            return None
        one = Actor(picture, self.x0 + x, front, z=front - y, shadow=False, **settings)
        one.sx, one.sy, one.life, one.fall, one.turns = sx, sy, life, fall, turns
        self.bits.append(one)
        return one

    def blow(self, x=None):
        """A leaf, a petal or a snowflake."""
        if self.drift:
            names, sx, sy, every, tint = self.drift
            if x is None:
                x = random.randint(-10, 650) if abs(sx) < 200 else (-20 if sx > 0 else 660)
                y = -10 if abs(sx) < 200 else random.randint(40, 280)
            else:
                y = random.randint(10, 270)
            self.bit(random.choice(names), x, y, sx * (.7 + random.random() * .6), sy * (.7 + random.random() * .6), 6, 0, random.randint(-90, 90), random.choice((150, 299)), tint=tint)

    def tick(self, dt, on):
        """Everything that moves. on is True while he's at it."""
        self.age += dt
        for one in list(self.bits):
            one.life -= dt
            one.sy += one.fall * dt
            one.x += one.sx * dt
            one.z -= one.sy * dt
            one.angle += one.turns * dt
            if one.life < .2:
                one.alpha = max(0, one.life / .2)
            if one.life <= 0 or one.z < -30 or not -60 < one.x - self.x0 < 710:
                one.remove()
                self.bits.remove(one)
        if self.drift:
            self.next_drift -= dt
            if self.next_drift <= 0:
                self.next_drift = self.drift[3]
                self.blow()
        self.live(dt)
        if on:
            self.on_for += dt
            self.time += dt if self.begun() else 0
            self.go(dt)
            if self.time >= self.seconds or self.ready():
                self.over = True

    def clear(self):
        for one in self.all + self.bits:
            if not one.gone:
                one.remove()
        self.all, self.bits = [], []

    def mouse(self):
        return (self.game.mouse[0] - self.x0, self.game.mouse[1]) if self.game.mouse else None

    def begun(self):
        """The clock waits until he has read the big word."""
        return self.on_for > self.reading

    # ---- what each job fills in
    def set_up(self):
        pass

    def live(self, dt):
        pass

    def go(self, dt):
        pass

    def press(self, key):
        pass

    def tapped(self, x, y):
        self.press("space")

    def ready(self):
        return False

    def hours(self):
        return 0

    def hint(self):
        """The key he needs now: key, word, if it's time already, and where it hangs."""
        return None

    def how_much(self):
        """What he got done, when it wasn't all of it."""
        return ""

    def end(self):
        yield .35


class Bus(Job):
    """He hangs on a big sponge and rubs until it shines."""
    word, month, line = "SCRUB!", "September", "Scrub the mud off the bus"
    place = "h_pier"
    seconds = 7
    reach = 52                                              # how far up and down the sponge gets
    thing, size, at, dirt = "h_bus", (373, 146), (330, 274), "mud"
    spots = [(38 + 58 * (k % 6), 44 if k < 6 else 98) for k in range(12)]
    need, top, low = 300, 150, 236
    drops = "#ffffff"

    def set_up(self):
        x, y = self.at
        self.body = self.put(self.thing, x, y)
        self.left, self.up = x - self.size[0] / 2, y - self.size[1]
        self.dirty = []
        for k in range(len(self.spots)):
            sx, sy = self.spots[k]
            one = self.put("%s%d" % (self.dirt, k), self.left + sx, y + 1, z=y + 1 - (self.up + sy + 42), shadow=False)
            one.worn, one.sx, one.sy = 0, self.left + sx, self.up + sy
            self.dirty.append(one)
        self.hand = self.put(None, 566, 200, shadow=False, alpha=0)
        self.sponge = self.put("h_sponge", 566, 291, shadow=False)
        self.thor = self.put("t22", 566, 292, joint=(44, 8), shadow=False)
        self.swing = self.spin = self.shake = self.was = self.foam = 0
        self.way = 0
        self.clean = 0
        self.side = -1                                      # where the next mud is
        self.follow()

    def follow(self):
        self.sponge.x, self.sponge.z = self.hand.x, 291 - self.hand.y - 30
        self.sponge.angle = clamp(self.spin * .02, -12, 12)
        self.thor.x, self.thor.z = self.hand.x + 6, 292 - self.hand.y - 26
        self.thor.angle = clamp(self.swing, -70, 70)

    def live(self, dt):
        self.shake = max(0, self.shake - dt * 5)
        wob = math.sin(self.age * 46) * 1.6 * self.shake
        self.body.x = self.x0 + self.at[0] + wob
        for one in self.dirty:
            if not one.gone:
                one.x = self.x0 + one.sx + wob
        fast = (self.hand.x - self.was) / dt if self.was and dt else 0
        self.was = self.hand.x
        self.spin += ((-fast * .11 - self.swing) * 60 - self.spin * 6) * dt      # he swings behind the sponge
        self.swing += self.spin * dt
        self.thor.picture = "t%d" % (22 + int(self.age * 6) % 3)
        self.follow()

    def begun(self):
        """In the very first job it waits until he rubs."""
        return Job.begun(self) and (self.x0 > 0 or self.foam > 0 or self.clean > 0 or self.age > 11)

    def hint(self):
        left = [one.sx for one in self.dirty if not one.gone]
        if not left:
            return None
        x = self.hand.x - self.x0
        if x <= max(80, min(left) - 20):
            self.side = 1
        elif x >= min(570, max(left) + 20):
            self.side = -1
        return "left" if self.side < 0 else "right", "Scrub", True, x, self.hand.y - 52

    def how_much(self):
        return "%d of %d spots are clean" % (self.clean, len(self.spots))

    def go(self, dt):
        x, y = self.hand.x, self.hand.y
        self.hand.steer(600, (self.x0 + 70, self.top, self.x0 + 580, self.low))
        self.rub(abs(self.hand.x - x) + abs(self.hand.y - y), self.hand.x - x)

    def rub(self, far, dx):
        if far < 1:
            return
        hx, hy = self.hand.x - self.x0, self.hand.y
        on = False
        for one in self.dirty:
            if not one.gone and abs(one.sx - hx) < 56 and abs(one.sy - hy) < self.reach:
                on = True
                one.worn += far
                one.alpha = 1 - min(.55, one.worn / self.need * .55)
                if one.worn >= self.need:
                    one.remove()
                    self.clean += 1
                    self.game.sound("pop")
                    self.game.burst("stars", (self.x0 + one.sx, one.sy), 5)
                    for i in range(3):
                        self.bit("h_soap", one.sx + random.randint(-30, 30), one.sy, random.randint(-60, 60), random.randint(-120, -50), .8)
        if on:
            self.shake = 1
            self.foam += far
            if dx * self.way < 0:
                self.game.sound("sand")
            self.way = dx or self.way
            while self.foam > 34:
                self.foam -= 34
                self.bit("puff", hx + random.randint(-50, 50), hy + random.randint(-18, 26), random.randint(-50, 50), random.randint(-90, -20), .5, 160)

    def ready(self):
        return self.clean == len(self.dirty)

    def hours(self):
        return 2 if self.clean >= 10 else 1 if self.clean >= 5 else 0

    def end(self):
        """It shakes itself like a wet dog."""
        self.game.sound("splash_big")
        for i in range(24):
            self.shake = 3.4 if i < 18 else 1
            if i % 2 == 0:
                x = random.randint(-170, 170)
                self.bit("splash", self.at[0] + x, self.up + 30, x * 1.6, -random.randint(120, 260), .7, 700)
            yield
        self.shake = 0
        yield .15


class Whale(Bus):
    """The same thing with a whale, and he's ticklish."""
    word, month, line = "SCRUB!", "May", "Scrub the whale, he's ticklish"
    place = "h_deck"
    seconds = 8
    reach = 96
    thing, size, at, dirt = "h_whale", (416, 190), (330, 262), "weeds"
    spots = [(48, 74), (118, 42), (176, 40), (236, 52), (292, 80), (62, 124), (112, 140), (184, 98), (246, 112), (168, 150), (222, 152), (330, 112)]
    need, top, low = 290, 130, 222
    drift = (("blossom",), 24, 34, .3, None)

    def set_up(self):
        Bus.set_up(self)
        self.laugh = 1.5
        self.fling = 0

    def go(self, dt):
        self.laugh -= dt
        if self.laugh <= 0:
            self.laugh = 1.7
            self.fling = .24
            self.away = 1 if self.hand.x < self.x0 + 330 else -1
            self.shake = 4
            self.game.sound("blow")
            self.game.shake(4, .2)
            self.body.say(random.choice(("Hee hee!", "That tickles!", "Ha ha ha!")), .8)
            for i in range(9):
                self.bit("splash", 236 + random.randint(-14, 14), 84, random.randint(-90, 90), -random.randint(120, 330), .9, 620)
        if self.fling > 0:
            self.fling -= dt
            self.hand.x = clamp(self.hand.x + self.away * 640 * dt, self.x0 + 70, self.x0 + 580)
            self.hand.y = max(self.top - 26, self.hand.y - 300 * dt)
            self.spin += self.away * 2600 * dt
        else:
            Bus.go(self, dt)


class Dog(Job):
    """A dog as big as a pony, and he wants to go somewhere."""
    word, month, line = "HOLD ON!", "October", "Pull back when the dog pulls"
    place = "h_woods"
    seconds = 10
    ways = (1, 1, 1)
    warns = .85                                             # so long the dog looks before he runs
    drift = (("yellow-leaf", "red-leaf", "maple-leaf"), -30, 46, .22, None)
    ground = 276

    def set_up(self):
        self.x, self.side = 200, 1
        self.dog = self.put("dog0", 345, self.ground)
        self.thor = self.thor_at(200, self.ground + 8)
        self.rope = self.line_of("#8d3a2c", 3)
        self.phase, self.left, self.nr, self.got = "walk", 1.1, 0, 0
        self.strain = self.early = 0
        self.dog_x = 345
        self.rival = None
        self.air = 0
        self.live(0)

    def holds(self):
        """Is he pulling the other way?"""
        game = self.game
        return game.mouse_down or game.held("left" if self.side > 0 else "right")

    def live(self, dt):
        dog, thor, t = self.dog, self.thor, self.age
        away = self.phase == "pull" and self.strain <= 0
        if self.phase == "sit":
            dog.picture = "dog9"
        elif self.phase == "warn":
            dog.picture = "dog8"
        else:
            dog.picture = "dog%d" % (int(t * (20 if self.phase == "pull" else 9)) % 8)
        dog.flip = self.side < 0
        dog.x = self.x0 + self.dog_x + (math.sin(t * 60) * 2 if self.phase == "pull" and self.strain > 0 else 0)
        dog.z = abs(math.sin(t * 14)) * 9 if self.phase == "warn" else 0
        thor.flip = self.side < 0
        thor.x = self.x0 + self.x
        if away:
            self.air = min(1, self.air + dt * 7)
            thor.picture, thor.angle = "t17", (math.sin(t * 22) * 13 - 6) * self.side
        elif self.phase == "pull":
            self.air = 0
            thor.picture, thor.angle = "t31", -14 * self.side
        else:
            self.air = max(0, self.air - dt * 5)
            thor.picture, thor.angle = ("t9" if self.phase in ("warn", "sit") else "t%d" % (int(t * 9) % 9)), 0
        thor.z = self.air * (48 + math.sin(t * 17) * 10)
        ax, ay = thor.x + self.side * (34 if self.phase == "pull" else 14), thor.y - thor.z - (40 if away else 34)
        bx, by = dog.x + self.side * 34, dog.y - dog.z - 62
        sag = 0 if self.phase == "pull" else 18
        self.rope.points = [(ax + (bx - ax) * k / 6, ay + (by - ay) * k / 6 + sag * math.sin(math.pi * k / 6)) for k in range(7)]
        if self.rival:
            r = self.rival
            edge = self.x0 + (598 if self.side > 0 else 42)
            if abs(edge - r.x) > 210 * dt and (edge - r.x) * self.side > 0:
                r.x += self.side * 210 * dt
                r.picture = "rr%d" % (int(t * 18) % 11)
            else:                                           # it stops there and looks back at him, so he sees what the dog wants
                r.x, r.picture, r.flip = edge, "rr0", self.side > 0

    def go(self, dt):
        holds = self.holds()
        self.early = self.early + dt if holds else 0
        aim = self.x + self.side * 145
        if self.phase in ("walk", "sit"):
            if self.phase == "walk" and self.early > .4 and self.left < .4:
                self.phase = "sit"                          # nobody walks when the leash is tight all the time
                self.game.float("Too early", (self.thor.x, self.thor.y - 90))
            elif self.phase == "sit" and not holds:
                self.left -= dt
                if self.left <= 0:
                    self.phase, self.left = "walk", .3
            elif self.phase == "walk":
                self.left -= dt
                self.x = clamp(self.x + self.side * 46 * dt, 90, 500)
                if self.left <= 0 and self.nr < len(self.ways):
                    self.warn()
            self.dog_x = clamp(self.dog_x + (aim - self.dog_x) * min(1, dt * 9), 84, 566)
        elif self.phase == "warn":
            self.left -= dt
            self.dog_x += (aim - self.dog_x) * min(1, dt * 12)
            if self.left <= 0:
                self.phase, self.left, self.strain = "pull", .8, 0
                self.game.sound("bark")
        elif self.phase == "pull":
            self.left -= dt
            if holds and (self.left > .3 or self.strain > 0):
                self.strain += dt
                self.dog_x += (self.x + self.side * 165 - self.dog_x) * min(1, dt * 14)
                self.bit("puff", self.dog_x - self.side * 50, self.ground - 6, -self.side * random.randint(80, 190), -random.randint(30, 90), .4)
            else:
                self.strain = 0 if self.left > .2 else self.strain
                if self.strain <= 0:
                    self.x = clamp(self.x + self.side * 200 * dt, 60 if self.side > 0 else 220, 410 if self.side > 0 else 580)
                    self.dog_x = clamp(self.x + self.side * 170, 84, 566)
            if self.left <= 0:
                self.nr += 1
                if self.strain > .2:
                    self.got += 1
                    self.game.sound("right")
                    self.game.burst("hearts", (self.dog.x, self.dog.y - 90), 4)
                else:
                    self.game.sound("bark")
                    self.game.shake(4, .2)
                self.phase, self.left = "sit", .34
                if self.rival:
                    r, self.rival = self.rival, None
                    r.flip = self.side < 0
                    r.glide(r.x + self.side * 110, r.y, .3)
                    self.game.after(.35, r.remove)

    def warn(self):
        self.side = self.ways[self.nr]
        self.phase, self.left = "warn", self.warns * (1 + .15 * self.ease)
        self.dog.say("!", self.left, big=True)
        self.game.sound("deny")

    def ready(self):
        return self.nr >= len(self.ways) and self.left < .1

    def hours(self):
        return 2 if self.got == 3 else 1 if self.got else 0

    def hint(self):
        if self.phase not in ("warn", "pull"):
            return None
        return "left" if self.side > 0 else "right", "Pull", True, self.x, self.ground - 100 - 62 * self.air

    def how_much(self):
        return "You held him %d of 3 times" % self.got


class Chase(Dog):
    """He has seen a raccoon, and it isn't always on the same side."""
    word, month, line = "HOLD ON!", "April", "Pull away from the raccoon"
    place = "h_green"
    seconds = 10
    warns = .7
    drift = (("yellow-butterfly", "butterfly"), 26, 14, .8, None)
    ground = 280

    def set_up(self):
        self.ways = random.choice(((1, -1, 1), (-1, 1, -1), (1, -1, -1), (-1, -1, 1)))
        Dog.set_up(self)
        self.x, self.dog_x = 280, 425

    def warn(self):
        Dog.warn(self)
        self.rival = self.put("rr0", self.x + self.side * 185, self.ground - 26, flip=self.side < 0)


class Shine(Job):
    """The lights are out, and they only walk where they can see something."""
    word, month, line = "SHINE!", "November", "Light their way to the door"
    place = "h_dark"
    dark = .62
    seconds = 9
    doors = ((42, 156), (384, 274), (603, 489))
    who = ("grandmother", "judge-man-gray", "judge-woman-green")
    calls = ("Hello?", "Over here!", "I can't see!")

    def set_up(self):
        self.lamp_on(236, 124)
        self.out, self.home, self.goal = [], 0, None
        for k in range(3):
            x, door = self.doors[k]
            one = self.put(self.who[k], x, 246, face="south")
            one.door, one.inside, one.next, one.lit_up = door, False, .2 + k * .5, False
            self.glow(door, 204, .42, 46)                       # a lamp at the door they want to go to
            one.word = self.calls[k]
            self.out.append(one)
        self.rain = []
        for k in range(12):
            one = self.line_of("#9fd6e0", 1, alpha=.5)
            x, y = random.randint(0, 640), random.randint(0, 280)
            one.points = [(self.x0 + x, y), (self.x0 + x - 7, y + 22)]
            one.fell = random.random()
            self.rain.append(one)
        self.flash = 2.6

    def glow(self, x, y, big, far):
        """Warm light on a wall, behind the people."""
        return self.put("hunger_warm", x, y, joint="middle", layer="floor", shadow=False, scale=big, shines=far)

    def lamp_on(self, y, far):
        """He stands down in front with a flashlight, and where it points it's bright."""
        self.hand = self.put(None, 320, y, shadow=False, shines=far)
        self.spot = self.glow(320, y - 26, .95, 0)
        self.thor = self.put("t32", 320, 312, shadow=False, shines=40)
        self.beam = self.put("hunger_beam", 0, 20, joint="left", layer="screen", shadow=False, alpha=.7)
        self.torch = self.put("flashlight", 0, 313, shadow=False)
        self.points()

    def points(self):
        """The flashlight turns to where the light is."""
        at = self.hand.x
        self.thor.x = self.x0 + 320 + (at - self.x0 - 320) * .35
        if abs(at - self.thor.x) > 14:
            self.thor.flip = at < self.thor.x
        x, y = self.thor.x + (-20 if self.thor.flip else 20), 262
        way = math.atan2(self.spot.y - y, at - x)
        self.spot.x = at
        self.torch.angle = self.beam.angle = math.degrees(way)
        self.torch.x, self.torch.z = x, self.torch.y - y
        self.beam.x, self.beam.z = x + 13 * math.cos(way) - self.game.camera, self.beam.y - y - 13 * math.sin(way)
        self.beam.scale = clamp(math.sqrt((at - x) ** 2 + (self.spot.y - y) ** 2) / 150, .45, 1.2)

    def live(self, dt):
        self.points()
        for one in self.rain:
            one.y += 620 * dt
            one.x -= 190 * dt
            if one.y > 300:
                one.y -= 330
                one.x += 101

    def go(self, dt):
        self.hand.steer(560, (self.x0 + 30, 236, self.x0 + 610, 236))
        self.flash -= dt
        if -.12 < self.flash <= 0:
            self.game.darkness = 0
        elif self.flash <= -.12:
            self.flash = 2.7
            self.game.darkness = self.dark
        for one in self.out:
            if one.inside:
                continue
            lit = abs(one.x - self.hand.x) < 72
            if lit and not one.lit_up and self.on_for > .9:     # not under the big word
                one.say("Stay with me!", 1.1)
                one.next = .8
            one.lit_up = lit and self.on_for > .9
            if lit:
                way = 1 if self.x0 + one.door > one.x else -1
                one.x += way * 118 * dt
                if abs(one.x - self.x0 - one.door) < 4:
                    self.arrive(one)
            else:
                one.next -= dt
                if one.next <= 0:
                    one.next = 1.7
                    one.say(one.word, .9)

    def arrive(self, one):
        one.inside = True
        one.hush()
        self.home += 1
        self.game.sound("door_close")
        self.game.sound("right")
        self.glow(one.door, 204, .6, 64)
        self.game.burst("hearts", (one.x, one.y - 70), 3)
        one.remove()

    def ready(self):
        return self.home == 3

    def hours(self):
        return 2 if self.home == 3 else 1 if self.home == 2 else 0

    def hint(self):
        """To the nearest one who's still outside, and then along with her."""
        if not self.goal or self.goal.inside:
            out = [one for one in self.out if not one.inside]
            if not out:
                return None
            self.goal = min(out, key=lambda one: abs(one.x - self.hand.x))
        far = self.goal.x - self.hand.x
        if abs(far) < 26:
            return None
        return "left" if far < 0 else "right", "Follow" if self.goal.lit_up else "Light", True, self.hand.x - self.x0, 140

    def how_much(self):
        return "%d of 3 got home" % self.home

    def end(self):
        if self.home == 3:
            self.game.darkness = .25                        # the power's back
            self.game.sound("switch")
        yield .5


class Waltz(Shine):
    """The storm is over, the lights still don't work, and now they want to dance."""
    word, month, line = "SHINE!", "May", "Keep your light on the dancers"
    place = "h_dock"
    dark = .6
    seconds = 7.5
    long = 3.7                                              # how many seconds of dancing it takes

    def set_up(self):
        self.lamp_on(238, 116)
        self.rain, self.danced, self.lost = [], 0, 0
        self.pair = [self.put("grandmother", 300, 252), self.put("judge-man-gray", 336, 252), self.put("judge-woman-green", 320, 236)]
        self.turn = random.choice((-1, 1))
        self.spin = 0

    def where(self):
        s = self.danced
        slow = 1 - .12 * self.ease
        return 320 + self.turn * (190 * math.sin(s * 1.6 * slow) + 36 * math.sin(s * 4.2 * slow))

    def live(self, dt):
        self.points()

    def go(self, dt):
        self.hand.steer(520, (self.x0 + 30, 238, self.x0 + 610, 238))
        x = self.x0 + self.where()
        if abs(self.hand.x - x) < 72:
            self.danced += dt
            self.spin += dt * 7
            self.lost = 0
            if int(self.spin / 2) != int((self.spin - dt * 7) / 2):
                self.bit("note", x - self.x0 + random.randint(-30, 30), 170, random.randint(-20, 20), -50, .9)
        else:
            self.lost += dt
            if self.lost > .5 and self.long - self.danced > 1 and self.seconds - self.time > 1.3:
                self.lost = -1
                self.pair[0].say("Where did you go?", .9)
        x = self.x0 + self.where()
        for k in range(3):
            one, a = self.pair[k], self.spin + k * 2.1
            one.x, one.y = x + math.cos(a) * 25, 248 + math.sin(a) * 9
            one.z = abs(math.sin(self.spin * 1.5)) * 7

    def ready(self):
        return self.danced >= self.long

    def hours(self):
        return 2 if self.danced >= self.long * .93 else 1 if self.danced > self.long * .5 else 0

    def hint(self):
        far = self.where() - (self.hand.x - self.x0)
        if abs(far) < 34:
            return None
        return "left" if far < 0 else "right", "Follow", True, self.hand.x - self.x0, 140

    def how_much(self):
        return "They were in the dark too long"

    def end(self):
        if self.ready():
            self.game.darkness = .2
            self.game.burst("hearts", self.pair[0], 6)
        yield .5


class Fives(Job):
    """Winter night, and you look out of his eyes. The little kids hop up, and his big paw claps."""
    word, month, line = "HIGH FIVE!", "December", "High five the kids"
    place = "h_yard"
    seconds = 12
    drift = (("h_flake",), -14, 40, .12, None)
    spots = (150, 320, 490)
    taps = True
    beats = (1.4, 1.3, 1.2, 1.1, .95, .85, .75, .68)           # how long each kid is up, and they get faster

    def set_up(self):
        faces = shuffled(range(8))
        self.kids, last, at = [], 1, .1
        for k in range(8):
            col = random.choice([c for c in range(3) if c != last]) if k else 0
            last = col
            one = self.put("kid%d" % faces[k % 8], self.spots[col], 470, shadow=False)
            one.col, one.at_time, one.got = col, at, None
            one.long = self.beats[k] * (1 + .15 * self.ease)
            at += one.long
            self.kids.append(one)
        self.paw = self.put("h_paw", 560, 330, joint=(304, 46), layer="air", shadow=False, flip=True, angle=40)
        self.home = (560, 292, 40)
        self.signs = [self.put(None, 0, 0, alpha=0, shadow=False)]
        for key, x in zip(("left", "up", "right"), self.spots):
            one = Words("[%s]" % key, self.x0 + x, 168, size=2, plate=True, alpha=PALE)
            self.all.append(one)
            self.signs.append(one)
        self.reach, self.goal = 0, None
        self.got = self.wait = self.waited = 0

    def live(self, dt):
        self.wait = max(0, self.wait - dt)
        self.reach = max(0, self.reach - dt)
        if self.goal and self.reach > 0:
            x, y, angle, flip = self.goal
            fast = min(1, dt * 34)
        else:
            x, y, angle = self.home
            y += math.sin(self.age * 5) * 5
            flip, fast = True, min(1, dt * 11)
        if flip != self.paw.flip:
            self.paw.flip = flip
            self.paw.angle = angle
            self.paw.x, self.paw.y = self.x0 + x + (120 if flip else -120), y + 120
        self.paw.x += (self.x0 + x - self.paw.x) * fast
        self.paw.y += (y - self.paw.y) * fast
        self.paw.angle += (angle - self.paw.angle) * fast
        for one in self.kids:
            t = self.time - one.at_time
            long = one.long + .28
            if 0 < t < long and not self.over:
                up = math.sin(math.pi * t / long)
                up = min(1, up * 1.35)
                one.y = 470 - 148 * up - (16 * math.sin(self.age * 20) ** 2 if one.got else 0)
            else:
                one.y = 480
        now = [one.col for one in self.kids if one.got is None and 0 < self.time - one.at_time < one.long + .1]
        for k in range(3):                                  # the key where a kid is up gets bright
            sign, bright = self.signs[k + 1], k in now
            if bright and sign.alpha < 1:
                sign.pop(1.5)
            sign.alpha = 1 if bright else PALE

    def go(self, dt):
        """The first two kids stay up a little, until he has seen how it goes."""
        for one in self.kids[:2]:
            if one.got is None and one.long * .6 < self.time - one.at_time < one.long and self.waited < 2.4:
                self.waited += dt
                self.time -= dt

    def clap(self, col):
        if self.wait > 0:
            return
        x = self.spots[col]
        self.goal = (x + (34 if col == 0 else 40 if col == 1 else 34), 176, (-38, 58, 38)[col], col != 0)
        self.reach = .2
        hit = [one for one in self.kids if one.col == col and one.got is None and .08 < self.time - one.at_time < one.long + .25]
        if hit:
            one = hit[0]
            one.got = True
            self.got += 1
            self.game.sound("catch")
            self.game.shake(3, .12)
            self.game.burst("stars", (self.x0 + x + 34, 176), 8)
        else:
            self.wait = .3
            self.game.sound("whoosh")

    def press(self, key):
        if key in ("left", "right", "up", "space", "down"):
            self.clap(0 if key == "left" else 2 if key == "right" else 1)

    def tapped(self, x, y):
        self.clap(0 if x < 235 else 1 if x < 405 else 2)

    def ready(self):
        return self.time > self.kids[-1].at_time + self.kids[-1].long + .1

    def hours(self):
        return 2 if self.got >= (7 if self.ease else 8) else 1 if self.got >= 3 else 0

    def how_much(self):
        return "You got %d of 8 kids" % self.got


class Push(Job):
    """The truck rocks forward and back, and he pushes when it goes forward."""
    word, month, line = "PUSH!", "January", "Push when it rolls forward"
    place = "h_snow"
    seconds = 9
    drift = (("h_flake",), -40, 60, .1, None)
    beat, street, spray, pile = 1.4, 284, "#e6f0ff", "h_bank"
    need = 4
    taps = True

    def set_up(self):
        self.at_x = 250
        self.truck = self.put(None, self.at_x, self.street, shadow=False)
        self.truck.attach(Actor("h_pickup"), 96, 0)
        self.wheels = [Actor("h_wheel", joint="middle") for far in (29, 161)]
        for wheel, far in zip(self.wheels, (29, 161)):
            self.truck.attach(wheel, far, -16)
        self.driver = self.put("judge-man", self.at_x + 127, self.street - 3, z=40, face="east", shadow=False)
        self.piles = [self.put(self.pile, self.at_x + far, self.street + 6, shadow=False) for far in (52, 184)]
        self.thor = self.thor_at(self.at_x - 30, self.street + 2)
        self.beat = self.beat * (1 + .15 * self.ease)
        self.phase, self.good, self.lean, self.fell, self.out = -3.4, 0, 0, 0, 0
        self.pushed = -9

    def forward(self):
        return math.cos(self.phase) > .1

    def hint(self):
        """Pale while it rolls back, and bright a moment before it comes forward."""
        if self.out or self.fell > 0:
            return None
        soon = math.cos(self.phase + .2 * 2 * math.pi / self.beat) > .1
        return "space", "Push", (soon or self.forward()) and self.phase - self.pushed > 2.6, self.thor.x - self.x0 - 30, self.street - 104

    def live(self, dt):
        self.phase += dt * 2 * math.pi / self.beat
        far = (12 + self.good * 9) * math.sin(self.phase)
        if self.out:
            self.out += dt
            far += 900 * self.out * self.out
        x = self.at_x + far
        old = self.truck.x
        self.truck.x = self.x0 + x
        self.truck.angle = -2.2 * math.cos(self.phase) if not self.out else -4
        self.driver.x = self.truck.x + 127
        for wheel in self.wheels:
            wheel.angle += (self.truck.x - old) * 3.4 + (900 * dt if self.lean > 0 else 0)
        self.lean = max(0, self.lean - dt)
        self.fell = max(0, self.fell - dt)
        thor = self.thor
        if self.out:
            thor.x += (self.x0 + self.at_x + 8 - thor.x) * min(1, dt * 6)
            return
        thor.x = self.x0 + x - 34 + (10 if self.lean > 0 else 0)
        if self.fell > 0:
            thor.picture, thor.angle = "t45", 0
        elif self.lean > 0:
            thor.picture, thor.angle = "t31", 16
        else:
            thor.picture, thor.angle = "t%d" % (int(self.age * 9) % 9), 8

    def press(self, key):
        if key not in ("space", "right", "up", "enter") or self.out or self.fell > 0 or self.phase - self.pushed < 2.6:
            return
        self.pushed = self.phase
        close = math.cos(self.phase) > -.45
        if self.forward() or close:
            self.good += 1 if self.forward() else .5
            self.lean = .26
            if not self.forward():
                self.game.float("A bit early" if math.sin(self.phase) < 0 else "A bit late", (self.thor.x - 20, self.street - 112))
            self.game.sound("motor")
            self.game.sound("right")
            self.game.shake(3 + self.good, .2)
            for i in range(7 + int(self.good * 2)):
                self.bit("puff", self.at_x + random.randint(-10, 40), self.street - 12, -random.randint(60, 330), -random.randint(60, 300), .8, 560, tint=self.spray)
            if self.good >= self.need:
                self.out = .01
                self.game.sound("whoosh")
        else:
            self.fell = .45
            self.game.float("It rolled back", (self.thor.x - 20, self.street - 112))
            self.good = max(0, self.good - 1)
            self.game.sound("deny")
            self.bit("puff", self.at_x - 40, self.street - 20, -60, -80, .6, tint=self.spray)

    def ready(self):
        return self.out > .35

    def hours(self):
        return 2 if self.good >= self.need else 1 if self.good >= 1.5 else 0

    def how_much(self):
        return "You got it half out" if self.good >= 1.5 else "The truck is still stuck"

    def end(self):
        """All the snow comes down on him."""
        if self.out:
            self.snow_man()
            yield .75
        else:
            yield .35

    def snow_man(self):
        self.game.sound("plop")
        self.game.burst("smoke", self.thor, 10)
        self.thor.picture, self.thor.angle = "h_snowman", 0
        self.thor.pop(1.3)
        self.thor.say("Brr!", .7)


class Mud(Push):
    """In the spring it's mud, and this time the truck takes him along."""
    word, month, line = "PUSH!", "March", "Push when it rolls forward"
    place = "h_wheat"
    seconds = 7.6
    drift = (("thin-leaf", "curled-leaf"), 430, 30, .09, None)
    beat, street, spray, pile = 1.0, 282, "#8a5230", "h_mudbank"

    def live(self, dt):
        Push.live(self, dt)
        if self.out:
            self.thor.x = self.truck.x - 40
            self.thor.z = min(46, self.out * 200)
            self.thor.picture, self.thor.angle = "t17", math.sin(self.age * 24) * 9

    def snow_man(self):
        self.thor.say("Stop!", .7)

    def end(self):
        yield .45


class Jump(Job):
    """He bounces from one awning to the next one. The better he times it, the higher it goes."""
    word, month, line = "JUMP!", "February", "Jump from awning to awning"
    place = "h_street"
    seconds = 9
    drift = (("blossom",), 22, 40, .2, None)
    ways = ((130, 232), (264, 186), (398, 140))
    taps = True
    long, low = .74, .98
    early = .32                                             # so long before he lands it counts already
    apart = 1

    def set_up(self):
        self.awnings = []
        for k in range(len(self.ways)):
            x, y = self.ways[k]
            one = self.put("awning%d" % (k % 2), x, y + 20)
            one.dip = 0
            self.awnings.append(one)
        self.set_goal()
        self.thor = self.thor_at(self.ways[0][0], self.ways[0][1], "t18")
        self.long, self.low = self.long * (1 + .12 * self.ease), self.low * (1 + .12 * self.ease)
        self.on, self.to, self.t, self.high = 0, 0, .12, 34
        self.pressed = None
        self.late = 0
        self.top = self.flight = 0
        self.last = -9
        self.done = False

    def set_goal(self):
        self.balloon = self.put("balloon0", 520, 176, z=0, hovers=5, shadow=False, layer="air")
        self.kid = self.put("sister", 560, 282)
        self.kid.say("My balloon!", 1.4)

    def spot(self, k):
        return self.ways[k] if k < len(self.ways) else (506, 150)

    def live(self, dt):
        for k in range(len(self.awnings)):
            one = self.awnings[k]
            one.dip = max(0, one.dip - dt * 4)
            one.y = self.ways[k][1] + 20 + math.sin(one.dip * math.pi) * 9
        self.late = max(0, self.late - dt)
        if self.done:
            return
        self.t += dt
        (x1, y1), (x2, y2) = self.spot(self.on), self.spot(self.to)
        long = self.long if self.on != self.to else self.low
        u = min(1, self.t / long)
        x, y = x1 + (x2 - x1) * u, y1 + (y2 - y1) * u - 4 * self.high * u * (1 - u)
        self.thor.x, self.thor.y = self.x0 + x, y + 4
        self.thor.picture = "t%d" % ((16 if u < .5 else 18) if self.on != self.to else (21 if u < .5 else 19))
        self.thor.angle = 0
        self.passing(u)
        if u >= 1:
            self.landed()

    def passing(self, u):
        pass

    def landed(self):
        self.on = self.to
        self.t = 0
        self.flight += 1
        if self.on >= len(self.ways):
            self.done = True
            self.caught()
            return
        self.awnings[self.on].dip = 1
        self.top = max(self.top, self.on)
        if self.pressed is not None and self.age - self.pressed < self.early:
            self.leap()
        else:
            if self.pressed is not None:
                self.game.run(self.too_early(min(self.thor.x + 84, self.x0 + 586), self.thor.y - 30))
            self.to, self.high, self.late = self.on, 48, .2
            self.game.sound("cloth")
        self.pressed = None

    def too_early(self, x, y):
        """It says so on a plate of its own, on the side where the key doesn't hang."""
        sign = Words("Too early", x, y, size=2, color=CREAM, plate=True, layer="air")
        self.all.append(sign)
        sign.pop(1.3)
        flight = self.flight
        yield self.game.until(lambda: self.to != self.on or self.flight > flight, .9)
        if not sign.gone:
            sign.remove()

    def leap(self):
        self.to = self.on + 1
        self.high = 62
        self.late = 0
        self.awnings[self.on].dip = 1.0
        self.game.sound("right")
        self.game.sound("sail")
        self.game.burst("dust", (self.x0 + self.ways[self.on][0], self.ways[self.on][1]), 5)

    def press(self, key):
        if key not in ("space", "up", "enter", "right") or self.done:
            return
        calm, self.last = self.age - self.last > .32, self.age
        if self.late > 0 and self.on == self.to and self.pressed is None and calm:
            self.pressed = self.age
            self.leap()
        elif self.pressed is None:
            self.pressed = self.age

    def hint(self):
        """Bright when he's about to land, that's when it counts."""
        if self.done:
            return None
        left = (self.long if self.on != self.to else self.low) - self.t
        time = left < self.early + .06 or (self.late > 0 and self.on == self.to)
        x, y = self.thor.x - self.x0, self.thor.y
        return "space", "Jump", time and self.pressed is None, x - 74 if x > 120 else x + 74, y - 46

    def how_much(self):
        return "You got to awning %d of 3" % (self.top + 1)

    def caught(self):
        self.game.sound("win")
        self.game.burst("stars", self.thor, 10)

    def ready(self):
        return self.done

    def hours(self):
        return 2 if self.done else 1 if self.top >= 1 else 0

    def end(self):
        if self.done:                                       # they float down to her
            self.balloon.hovers = 0
            for i in range(44):
                k = (i + 1) / 44
                self.thor.x, self.thor.y = self.x0 + 506 + math.sin(k * 6) * 14, 154 + 118 * k
                self.thor.picture = "t23"
                self.balloon.x, self.balloon.y = self.thor.x + 4, self.thor.y - 72
                yield
            self.kid.hop(18)
            self.game.burst("hearts", self.kid, 5)
            yield .25
        else:
            for i in range(20):
                self.balloon.y -= 8
                yield


class Bunch(Jump):
    """Five balloons, five awnings, and then the balloons take him along."""
    word, month, line = "JUMP!", "April", "Jump and catch the balloons"
    place = "h_market"
    seconds = 9
    drift = None
    ways = ((84, 236), (196, 200), (308, 240), (420, 200), (532, 238))
    long, low = .7, .92
    early = .28

    def set_goal(self):
        self.floats, self.mine = [], []
        for k in range(4):
            x = (self.ways[k][0] + self.ways[k + 1][0]) / 2
            self.floats.append(self.put("balloon%d" % k, x + 6, 150 + (k % 2) * 14, hovers=5, shadow=False))
        self.floats.append(self.put("balloon4", 604, 176, hovers=5, shadow=False))
        self.kid = self.put("brother", 196, 294)
        for x, y in self.ways:                              # the posts of the market stalls
            for side in (-52, 52):
                post = self.line_of("#3b2620", 4, layer=None)
                post.y = y + 18
                post.points = [(self.x0 + x + side, 0), (self.x0 + x + side, 284 - y)]

    def spot(self, k):
        return self.ways[k] if k < len(self.ways) else (592, 170)

    def passing(self, u):
        if self.on != self.to and u > .45 and len(self.mine) <= self.on < len(self.floats) and self.floats[self.on] not in self.mine:
            one = self.floats[self.on]
            self.mine.append(one)
            one.hovers = 0
            self.game.burst("stars", one, 6)
            self.game.sound("pick")
        for k in range(len(self.mine)):
            a = (k - (len(self.mine) - 1) / 2) * 24
            one = self.mine[k]
            one.x += (self.thor.x + a * 1.35 - one.x) * .35
            one.y += (self.thor.y - 74 - abs(a) * -.25 - one.y) * .35
            one.angle = a * .5

    def ready(self):
        return self.done

    def hours(self):
        return 2 if len(self.mine) >= (4 if self.ease else 5) else 1 if len(self.mine) >= 2 else 0

    def how_much(self):
        return "You caught %d of 5 balloons" % len(self.mine)

    def end(self):
        if len(self.mine) >= 4:
            self.kid.say("Wait!", .8)
            for i in range(40):
                self.done = True
                self.thor.picture = "t23"
                self.thor.y -= 1 + i * .16
                self.thor.x -= 2
                self.passing(0)
                yield
        else:
            yield .35
