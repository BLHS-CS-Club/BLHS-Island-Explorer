"""Year 1: a Monday on which it rains so much that somebody has to help, and it takes two big hands."""
import math
import random

from hands import Part, Signs
from minigame import Actor, Box, chance, clamp, people, shuffled

KIDS = ("boy-hoodie girl-braids boy-backpack girl-headscarf boy-teal-sweater girl-curls boy-letterman girl-rain-jacket "
        "boy-knit-hat girl-red-braids boy-black-hoodie girl-blond-curls boy-green-hoodie girl-goggles")
people(KIDS)
GROUND = 228
WATER = 216


class Kids:
    """Sends out somebody new every time, and nobody twice before everybody was there."""

    def __init__(self):
        self.left = []

    def __call__(self, x, y, **more):
        self.left = self.left or shuffled(KIDS.split())
        return Actor(self.left.pop(), x, y, **more)


class Bird(Actor):
    """A gull that flaps when it's in the air."""

    def __init__(self, game, x, y, **more):
        super().__init__("gull", x, y, shadow=False, scale=1.5, layer="air", **more)
        self.game = game

    def fly(self, x, y, left):
        self.x, self.y, self.flip = x, y, left
        self.picture = "gull" if int(self.game.time * 7) % 2 else "gull-flap"


class Door(Part):
    """Hold it open for everybody who is out in the rain, and shut it before a gull gets in."""
    sign, word, place, seconds, middle = "door", "DOOR", "front", 23, (320, 226)
    how, tip = "Let everybody in, but shut the door when a gull comes!", "Hold Space to open the door."

    def count(self):
        return self.game.dry and "%d people are inside" % self.game.dry

    def begin(self):
        self.line, self.birds, self.last, self.opened, self.inside = [], [], 0, 0, 0
        self.game.run(self.bus())
        self.game.run(self.flock())

    def bus(self):
        while not self.over:
            if len(self.line) < 9:
                self.line.append(self.game.kid(-30, GROUND, speed=230))
                self.move_up()
            yield random.uniform(0.25, 0.55)

    def move_up(self):
        for i, kid in enumerate(self.line):
            kid.go_to(240 - 27 * i, GROUND)

    def flock(self):
        for wait, takes in ((3.4, 2), (3.2, 1.9), (3, 1.8), (2.7, 1.7), (2.5, 1.6), (2.3, 1.5), (2.1, 1.5), (2, 1.4)):
            yield wait
            if self.over:
                return
            self.game.run(self.dive(takes))

    def dive(self, takes):
        """One gull. It wants to go where it's dry too."""
        game = self.game
        bird = Bird(game, 690, 50)
        bird.due = game.time + takes
        self.birds.append(bird)
        game.sound("gull")
        while game.time < bird.due:
            k = 1 - (bird.due - game.time) / takes
            bird.fly(690 - 390 * k, 50 + 128 * k * k, True)
            yield
        self.birds.remove(bird)
        if self.over:
            bird.remove()
        elif self.hands.far > 0.4:
            game.bad(bird, "It got in!")
            game.score = max(0, game.score - 25)
            game.inside += 1
            yield bird.glide(300, 172, 0.3)
            bird.remove()
        else:
            yield from self.bonk(bird)

    def bonk(self, bird):
        """It flies against the hands. The later he shut them, the better."""
        game = self.game
        game.sound("knock")
        game.shake(2, 0.15)
        bird.picture = "gull-standing"
        late = game.time - self.opened
        if late < 0.4:
            game.good(bird, 8, "Just in time!")
        elif late < 1.6:
            game.good(bird, 3)
        yield bird.toss(334, GROUND + 14, 0.5, 30)
        yield 0.7
        since = game.time
        while game.time < since + 1:
            k = game.time - since
            bird.fly(334 + 360 * k, 242 - 200 * k, False)
            yield
        bird.remove()

    def step(self, dt):
        game = self.game
        self.hands.far = clamp(self.hands.far + (dt if game.down else -dt) * 9, 0, 1)
        if self.hands.far < 0.9:
            # it takes a moment until somebody dares to go
            self.last = game.time + 0.02
            return
        self.opened = game.time
        if self.line and self.line[0].x > 230 and game.time > self.last + 0.3:
            self.last = game.time
            game.run(self.go_in(self.line.pop(0)))
            self.move_up()

    def press(self):
        self.game.sound("door_open")

    def go_in(self, kid):
        self.game.good(kid, 1)
        self.game.dry += 1
        yield kid.go_to(300, GROUND - 6)
        kid.face = "north"
        kid.glide(300, GROUND - 16, 0.4)
        for i in range(8):
            kid.alpha -= 0.12
            yield 0.05
        kid.remove()

    def end(self):
        """The street has had enough, and everything in it goes inside."""
        game = self.game
        for one in self.line + self.birds:
            one.remove()
        self.hands.far = 0
        game.call("Oh no.")
        yield 0.5
        game.flood = Actor("wave", -510, 342, shadow=False)
        game.sound("wash")
        game.shake(5, 0.8)
        yield game.flood.glide(446, 342, 0.7)
        yield 0.2


class Boat(Part):
    """The Commons is under water, and everybody is stuck on the stairs. He takes them across."""
    sign, word, place, seconds, middle = "boat", "BOAT", "stage", 29, (330, 224)
    how, tip = "Bring everybody from the stairs to the dry side!", "The arrows move the boat, and Space jumps."
    keys = "left", "space"
    LOW, HIGH, SEATS = 176, 486, 4

    def begin(self):
        self.stairs, self.aboard, self.thing = [], [], None
        self.air, self.last = None, 0
        for i in range(7):
            self.stairs.append(self.game.kid(*self.stair(i), face="south", speed=120))
        self.game.run(self.drift())

    def count(self):
        return self.game.brought and "%d people are across" % self.game.brought

    def stair(self, i):
        return 98 - 17 * i, 212 - 12 * i

    def drift(self):
        """What the water has brought along comes up in the middle, and goes down again after a while."""
        yield 3.5
        for i in range(30):
            if self.over:
                return
            x = random.randint(326, 344)
            for bubble in range(3):
                self.game.burst("drops", (x, WATER + 8), 3)
                yield 0.2
            thing = self.thing = Actor(("crate", "barrel", "box", "duck")[i % 4], x, WATER + 14, z=-40, scale=1.5, shadow=False)
            since = self.game.time
            while self.thing is thing and not self.over and self.game.time < since + 5.5 - i * 0.2:
                old = self.game.time - since
                thing.z = min(4, 90 * old - 40) + 2 * math.sin(old * 4)
                yield
            if self.thing is thing:
                self.thing = None
            yield thing.glide(thing.x, thing.y + 40, 0.4)
            thing.remove()
            yield 0.7

    def step(self, dt):
        game, hands = self.game, self.hands
        game.steer(dt, 330, self.LOW, self.HIGH, 1100)
        if self.air is not None:
            self.air += dt / 0.9
            if self.air >= 1:
                self.air = None
                game.sound("splash")
                game.burst("drops", (hands.x, WATER), 6)
        hands.z = 200 * self.air * (1 - self.air) if self.air is not None else 2 * math.sin(game.time * 3)
        # up the wave and down again
        hands.lean = 0 if self.air is None else 12 * self.air - 6
        for i, kid in enumerate(self.aboard):
            if not kid._trip:
                kid.x, kid.y, kid.z = hands.x - 39 + 25 * i, hands.y, hands.z + 17
        if self.thing and self.thing.z > -10 and abs(self.thing.x - hands.x) < 48 and hands.z < 18:
            self.bump(self.thing)
        if self.air is None and game.time > self.last + 0.2:
            if hands.x < self.LOW + 26 and self.stairs and len(self.aboard) < self.SEATS:
                self.hop_in()
            elif hands.x > self.HIGH - 26 and self.aboard:
                self.hop_out()

    def hop_in(self):
        game, kid = self.game, self.stairs.pop(0)
        self.last = game.time
        kid.stop()
        kid.stride, kid.face = 9999, "south"
        self.aboard.append(kid)
        kid.toss(self.hands.x - 64 + 25 * len(self.aboard), self.hands.y, 0.25, 26, z=17)
        game.sound("pop")
        for i, one in enumerate(self.stairs):
            one.go_to(*self.stair(i))
        self.stairs.append(game.kid(-30, 126, face="south", speed=150))
        self.stairs[-1].go_to(*self.stair(len(self.stairs) - 1))

    def hop_out(self):
        kid = self.aboard.pop()
        self.last = self.game.time - 0.06
        kid.stride = kid.face = None
        kid.speed = 220
        self.game.run(self.dry(kid))

    def dry(self, kid):
        yield kid.toss(588, WATER - 6, 0.3, 30)
        self.game.brought += 1
        self.game.good(kid, 5)
        yield kid.go_to(690, WATER - 6)
        kid.remove()

    def bump(self, thing):
        """He ran into something, so the last one in falls out and swims back."""
        game = self.game
        self.thing = None
        game.shake(3, 0.2)
        game.sound("crate")
        game.speed *= -0.4
        game.score = max(0, game.score - 5)
        game.bad(self.hands.both[0], "Bump!")
        if self.aboard:
            game.run(self.fall(self.aboard.pop()))

    def fall(self, kid):
        yield kid.toss(self.hands.x - 60, WATER + 26, 0.4, 50, z=-40)
        self.game.sound("splash_big")
        self.game.burst("drops", (kid.x, WATER), 10)
        kid.remove()

    def press(self):
        if self.air is None:
            self.air = 0
            self.game.sound("splash")

    def end(self):
        yield 0.3
        for kid in self.aboard + self.stairs:
            kid.remove()


class School(Part):
    """The gulls from outside eat everybody's breakfast. Two claps over one of them, and it's gone."""
    sign, word, place, seconds, middle = "school", "SCHOOL", "stage", 23, (320, 190)
    how, tip = "Clap the gulls away from everybody's breakfast!", "Go over one and press Space."
    keys = "right", "space"
    spots = 100, 210, 320, 430, 540

    def count(self):
        return self.game.hungry and "%d gulls are gone" % self.game.hungry

    def begin(self):
        self.tables = [Actor("table_boat", x, WATER + 8, shadow=False) for x in self.spots]
        self.birds, self.claps, self.when, self.hit = [], None, 0, []
        self.hands.y, self.hands.z = WATER + 10, 62
        self.game.run(self.flock())

    def flock(self):
        while not self.over:
            free = [t for t in self.tables if all(b.table is not t for b in self.birds)]
            if len(self.birds) < 3 and free:
                self.game.run(self.eat(random.choice(free)))
            yield 0.9 if self.game.clock and self.game.clock > 12 else 0.6

    def eat(self, table):
        game = self.game
        bird = Bird(game, random.choice((-30, 670)), 60)
        bird.table, bird.sits = table, False
        self.birds.append(bird)
        game.sound("gull")
        for turn in range(3):
            yield from self.land(bird, bird.table)
            bird.sits = True
            bird.picture, bird.flip = "gull-standing", chance(0.5)
            since = game.time
            stay = 3 if game.clock and game.clock > 12 else 2.3
            while game.time < since + stay and bird in self.birds and not self.over:
                bird.bar = 1 - (game.time - since) / stay
                yield
            bird.bar = None
            bird.sits = False
            if bird not in self.birds or self.over:
                return
            free = [t for t in self.tables if all(b.table is not t for b in self.birds)]
            if turn == 2 or not free:
                break
            bird.table = random.choice(free)
        self.birds.remove(bird)
        yield from self.land(bird, None)
        bird.remove()

    def land(self, bird, table):
        """Flies in an arc, to a table or out of here."""
        x0, y0 = bird.x, bird.y - bird.z
        x1, y1 = (table.x, WATER - 14) if table else (bird.x + random.choice((-300, 300)), -40)
        since, bird.z = self.game.time, 0
        takes = 0.35 + abs(x1 - x0) / 500
        while self.game.time < since + takes:
            k = (self.game.time - since) / takes
            bird.fly(x0 + (x1 - x0) * k, y0 + (y1 - y0) * k - 60 * k * (1 - k), x1 < x0)
            yield

    def step(self, dt):
        hands, game = self.hands, self.game
        if self.claps is None:
            game.along(dt, self.spots)
            return
        self.when += dt
        hands.x += (self.table.x - hands.x) * min(1, dt * 25)
        # together, apart, together, and then they stay up for a moment when there was nobody
        hands.far = 1 if self.when < 0.12 or 0.2 < self.when < 0.34 else 0
        if self.claps < 2 and self.when > 0.08 + 0.22 * self.claps:
            self.claps += 1
            game.sound("knock")
            game.shake(2, 0.1)
            game.burst("dust", (hands.x, hands.y - hands.z - 26), 5)
            if self.claps == 1:
                self.scare()
        if self.when > (0.42 if self.hit else 0.66):
            self.claps = None

    def press(self):
        if self.claps is None:
            self.claps, self.when, self.table = 0, 0, self.tables[self.game.spot]

    def scare(self):
        game = self.game
        self.hit = [b for b in self.birds if b.sits and b.table is self.table]
        for bird in self.hit:
            self.birds.remove(bird)
            game.run(self.flee(bird))
        if not self.hit:
            game.score = max(0, game.score - 5)
            game.bad(self.hands.both[0], "Nobody's there.")

    def flee(self, bird):
        """It leaves everything on the plate."""
        game = self.game
        game.hungry += 1
        game.good(bird, 7)
        game.sound("wings")
        since, x, y, way = game.time, bird.x, bird.y, 1 if bird.x > 320 else -1
        while game.time < since + 0.9:
            k = (game.time - since) / 0.9
            bird.fly(x + way * 90 * k + way * 260 * k * k, y - 230 * k, way < 0)
            yield
        bird.remove()

    def end(self):
        yield 0.4
        for one in self.birds + self.tables:
            one.remove()


class Snow(Part):
    """He presses as fast as he can, and then nobody has to be anywhere."""
    sign, word, place, seconds, middle = "snow", "SNOW", "stage", 11, (320, 226)
    how, tip = "Make it snow!", "Press Space as fast as you can."
    ENOUGH = 26

    def begin(self):
        self.flakes, self.much, self.new = [], 0, 1

    def step(self, dt):
        for flake in list(self.flakes):
            flake.y += flake.pace * dt
            flake.x += math.sin(self.game.time * 2 + flake.pace) * 0.5
            if flake.y > WATER + 30:
                self.flakes.remove(flake)
                flake.remove()
        self.new = min(1, self.new + dt * 7)
        self.hands.show(self.new)
        ice = self.much / self.ENOUGH
        self.game.ice.alpha, self.game.ripples.alpha = ice, 0.7 * (1 - ice)

    def press(self):
        """Every press brings the hands down a bit. From the bottom they don't go up, they start again."""
        game, hands = self.game, self.hands
        self.much += 1
        way = self.much % 6
        if way:
            hands.far = way
        else:
            hands.be("snow")
            self.new = 0
        game.score += 1
        for i in range(4):
            x, y = (hands.x + random.randint(-80, 80), hands.y - 72 + 10 * way) if i % 2 else (random.randint(0, 640), random.randint(20, 60))
            flake = Box(x, y, 2 + i % 3, 2 + i % 3, "#ffffff", layer="air")
            flake.pace = random.uniform(90, 170)
            self.flakes.append(flake)
        if self.much % 5 == 0:
            game.sound("step_snow")
        if self.much >= self.ENOUGH:
            self.over = True

    def end(self):
        """The water is ice now, and everybody slides across it with both hands in the air."""
        game, hands = self.game, self.hands
        game.call("No school today!")
        game.sound("step_snow")
        hands.show(1)
        hands.be("applause")
        hands.z = 30
        hands.say(4)
        for i in range(10):
            left = i % 2
            kid = game.kid(-40 if left else 680, 251 + i % 3, z=9, stride=9999, face="south")
            kid.glide(320 + (-1 if left else 1) * (290 - 28 * i), kid.y, 1.6)
            yield 0.22
        game.burst("confetti", (320, 120), 20)
        yield 2


class Monday(Signs):
    title = "Monday morning"
    how = "Two big hands copy everything you sign. Use them to get as many people as you can through the rain and into class."
    controls = [("arrows", "move them"), ("space", "the rest"), ("mouse", "the hands follow it, click for the rest")]
    arrows_by = "mouse"
    scene = "stage"
    sounds_like = "rain"
    bare_words = True
    parts = Door, Boat, School, Snow
    places = ("front",)
    goals = 350, 650, 900
    # the Commons: the stairs come down on the left, and on the right it's dry
    painted = [("", 90 - 17 * i, 212 - 12 * i, 17, 16 + 12 * i) for i in range(8)] + [
        ("black stairs", -10, 206, 90, 18), ("windows", 130, 10, 90, 110), ("white banner", 250, 4, 44, 96), ("panther banner", 346, 4, 44, 96),
        ("windows", 420, 10, 90, 110), ("dry steps", 562, 210, 102, 18)]

    def start(self):
        self.kid = Kids()
        self.dry = self.brought = self.inside = self.hungry = 0
        self.flood = None
        # everything that stands in the water is behind this
        self.water, self.ripples, self.ice = [Actor(name, 320, 250 + i / 10, alpha=0, shadow=False)
                                              for i, name in enumerate(("water", "ripples", "ice"))]
        self.ripples.z = 8
        self.rain = [Box(random.randint(0, 660), random.randint(0, 226), 2, 11, "#b9d3e6", alpha=0.7, layer="air") for i in range(26)]
        super().start()

    def bye(self):
        self.finish("No school today", "You got %d people out of the rain and %d off the stairs." % (self.dry, self.brought),
                    "%d gull%s left without breakfast." % (self.hungry, "" if self.hungry == 1 else "s"))

    def demo(self):
        """Behind the start sign the door opens for people, and shuts when a gull comes."""
        yield self.until(lambda: self.part)
        while isinstance(self.part, Door):
            free = min([bird.due for bird in self.part.birds] + [self.time + 1.4]) - self.time - 0.4
            yield self.hold("space", free) if free > 0 else 0.1

    def go_to_place(self, name):
        super().go_to_place(name)
        self.water.alpha, self.ripples.alpha = (0, 0) if name == "front" else (0.88, 0.7)
        # the wave stays until everybody is inside
        if self.flood:
            self.flood.remove()
            self.flood = None
        for drop in self.rain:
            drop.alpha = 0.7 if name == "front" else 0

    def update(self, dt):
        super().update(dt)
        self.ripples.x = 320 + 22 * math.sin(self.time * 0.5)
        if self.rain[0].alpha:
            for drop in self.rain:
                drop.y += 420 * dt
                drop.x -= 60 * dt
                if drop.y > 236:
                    drop.x, drop.y = random.randint(0, 700), random.randint(-60, 0)
