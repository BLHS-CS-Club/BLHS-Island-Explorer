"""Year 2: the first state contest ever. Five people have to get there, and then it's all about the hands."""
import math

from hands import Part, Signs
from minigame import Actor, Box, KeyPlate, Words, clamp, people
from night import Night
from theater import Theater

TEAM = "girl-braids boy-teal-sweater girl-headscarf boy-red-hair girl-curls"
people(TEAM)
FLOOR = 232


class Butterfly(Part):
    """The bus is stuck in traffic, so the hands carry it. Every press is one flap."""
    sign, word, place, seconds, middle = "butterfly", "BUTTERFLY", "road", 25, (190, 190)
    how, tip = "Pick up all five people on the way!", "Tap Space to flap. Stay off the green trees and the clouds."
    keys = ()
    X, PACE = 190, 165
    # what comes, how high a tree is or how low a cloud hangs, and how many pixels until the next one
    WAY = (("tree", 76, 330), ("cloud", 56, 300), ("team", 0, 300), ("truck", 72, 350), ("tree", 84, 300), ("team", 0, 270), ("cloud", 84, 330), ("tree", 106, 310),
           ("team", 0, 280), ("tree", 104, 300), ("cloud", 74, 290), ("team", 0, 300))

    def begin(self):
        game = self.game
        self.bus = Actor("school_bus", self.X, 250, shadow=False)
        self.windows = [Box(0, 0, wide, 9, "#ffe28a", alpha=0) for wide in (9, 9, 9, 10, 10)]
        self.fall, self.things, self.got, self.hurt, self.flaps = 0, [], 0, 0, 0
        self.inside, self.donut = [], None
        # so much of a tree or a cloud doesn't count, and after a lost round even more
        self.room = 9 + 5 * min(2, game.lost_rounds)
        self.ouch = Words("Bump! -6", self.X + 128, 0, 2, "#ff9c8c", plate=True, layer="screen", alpha=0)
        self.plate = KeyPlate("space", "Flap", x=self.X + 118, y=140, layer="screen")
        self.next = 60
        self.way = list(self.WAY)
        self.team = TEAM.split()
        self.hands.x, self.hands.y, self.hands.z = self.X, 170, 0
        # he looks out of the roof of the bus
        game.on_stage, self.thor = True, game.thor
        self.thor.stop()
        self.thor.face, self.thor.stride = "east", 9999
        game.goal(0, 5)
        # the first of the five is nearly there already
        self.bring("team", 0)
        self.things[0].x = 520

    def step(self, dt):
        game, hands = self.game, self.hands
        self.fall = min(150, self.fall + 300 * dt)
        hands.y = clamp(hands.y + self.fall * dt, 92, 216)
        if hands.y == 216:
            self.fall = 0
        hands.far = clamp(hands.far - dt * 3, 0, 1)
        self.ride()
        self.hint()
        self.hurt = max(0, self.hurt - dt)
        if not self.hurt:
            self.ouch.alpha = 0
        for hand in hands.both + [self.bus]:
            hand.alpha = 0.4 if int(self.hurt * 10) % 2 else 1
        go = self.PACE * dt
        game.gone += go
        self.next -= go
        if self.next <= 0 and self.way:
            kind, much, room = self.way.pop(0)
            self.next += room
            self.bring(kind, much)
        for thing in list(self.things):
            thing.x -= go
            if thing.kind == "truck":
                self.sweet(thing)
            if thing.x < -110:
                self.things.remove(thing)
                self.clear(thing)
            elif thing.kind == "team":
                if abs(thing.x - hands.x) < 48 and hands.y > 168 - self.room and thing.waits:
                    self.pick_up(thing)
            elif abs(thing.x - hands.x) < (96 if thing.kind == "truck" else 50) and not self.hurt and self.hits(thing):
                self.bump(thing)
            elif thing.x < hands.x - 60 and not thing.past:
                thing.past = True
                if not thing.hit:
                    game.good(hands.both[0], 4)

    def ride(self):
        """The bus hangs under the hands, and Thor looks out of its roof."""
        hands = self.hands
        self.bus.x, self.bus.y = hands.x, hands.y + 56
        self.bus.angle = clamp(self.fall * 0.03, -6, 6)
        self.thor.x, self.thor.y, self.thor.z = hands.x + 28, hands.y + 50, 14
        for i, (window, along) in enumerate(zip(self.windows, (-34.5, -16.5, 0.5, 18, 35))):
            window.x, window.y, window.angle = hands.x + along, self.bus.y + 0.5, self.bus.angle
            window.z = 25.5 - along * math.radians(self.bus.angle)
            window.alpha = 1 if i < self.got else 0
        if self.donut:
            self.donut.x, self.donut.y = hands.x - 16, hands.y + 16 + abs(self.bus.angle)
            self.donut.angle = self.bus.angle

    def hint(self):
        """The key comes back when he's too low for what comes next."""
        ahead = [thing for thing in self.things if thing.kind in ("tree", "truck") and -30 < thing.x - self.X < 290 and not thing.hit]
        low = ahead and self.hands.y + 42 > GROUND - ahead[0].much - 4
        self.plate.y = self.hands.y - 30
        self.plate.show(*(("space", "Flap") if low else ()))

    def sweet(self, truck):
        """There's a donut on the roof of the food truck. Whoever flies just over the roof gets it."""
        donut = truck.donut
        if donut and donut is not self.donut:
            donut.x = truck.x
            if abs(truck.x - self.hands.x) < 50 and self.hands.y + 56 > GROUND - 104 and not truck.hit:
                self.donut = donut
                donut.z, donut.layer = 0, None
                self.game.score += 10
                self.game.float("A donut!", self.bus, "good")
                self.game.burst("stars", donut)
                self.game.sound("pop")

    def clear(self, thing):
        if thing.kind == "truck" and thing.donut is not self.donut:
            thing.donut.remove()
        thing.remove()

    def hits(self, thing):
        if thing.kind in ("tree", "truck"):
            return self.hands.y + 42 - self.room > GROUND - thing.much
        return self.hands.y - 46 + self.room < thing.much

    def bring(self, kind, much):
        if kind == "team":
            thing = Actor(self.team.pop(0), 700, GROUND, face="south", stride=9999)
            thing.say("!", None, big=True)
        elif kind == "tree":
            thing = Actor("fir_tree", 700, GROUND + 150 - much, shadow=False, layer="floor")
        elif kind == "truck":
            thing = Actor("donut_van", 720, GROUND - 4, shadow=False)
            thing.donut = Actor("donut", 720, GROUND - 3, z=much - 8, shadow=False)
        else:
            thing = Actor("rain_cloud", 700, much, shadow=False)
        thing.kind, thing.much, thing.waits, thing.hit, thing.past = kind, much, True, False, False
        self.things.append(thing)

    def count(self):
        return self.got and "%d of 5 are on the bus" % self.got

    def pick_up(self, kid):
        game = self.game
        self.things.remove(kid)
        kid.hush()
        self.inside.append(kid.picture)
        self.got += 1
        game.riders = self.got
        game.goal(self.got, 5)
        game.good(kid, 12)
        game.sound("pick")
        game.run(self.hop_in(kid))

    def hop_in(self, kid):
        yield kid.toss(self.X, self.hands.y + 40, 0.25, 30)
        kid.remove()

    def bump(self, thing):
        game = self.game
        thing.hit, self.hurt = True, 0.8
        self.bus.wiggle()
        # next to him, because nobody can read it on top of the bus
        game.bad(None, None, 6)
        self.ouch.y, self.ouch.alpha = self.hands.y + 10, 1
        game.shake(4, 0.25)
        game.sound({"tree": "leaves", "truck": "metal"}.get(thing.kind, "wash"))
        self.fall = 80 if thing.kind == "cloud" else -150

    def press(self):
        self.fall = -140
        self.flaps += 1
        self.hands.far = 1
        self.game.sound("wings")

    def end(self):
        """The other school comes along the road. He lands in front of it, and everybody runs in."""
        game, hands = self.game, self.hands
        self.plate.remove()
        self.ouch.remove()
        school = Actor("other_school", 960, GROUND - 40, shadow=False, layer="floor")
        name = Words("EMERALD RIDGE", 960, GROUND - 128, 2, "#ffffff", plate=True)
        while school.x > 470:
            go = min(school.x - 470, (120 + school.x - 470) * game.dt)
            game.gone += go
            for one in self.things + [school, name]:
                one.x -= go
            self.fall = 0
            hands.far = 0.5 + 0.5 * math.sin(game.time * 12)
            hands.y += (196 - hands.y) * min(1, game.dt * 3)
            self.ride()
            yield
        hands.far = 0
        game.call("%s of 5 are there." % self.got if self.got < 5 else "All five are there.")
        crew = []
        for kid in self.inside:
            kid = Actor(kid, hands.x + 40, GROUND, speed=210)
            crew.append(kid)
            kid.go_to(hands.x + 60 + 38 * len(crew), GROUND)
            game.sound("step_wood")
            yield 0.16
        if self.donut and crew:
            yield 0.5
            yield from self.eat(crew)
        for kid in crew:
            kid.go_to(470, GROUND - 38)
            game.after(1.1, kid.remove)
            yield 0.12
        yield 0.9
        game._goal = None
        # all of it stays until the lights go off
        game.leaves_behind += self.things + self.windows + [self.bus, school, name] + [t.donut for t in self.things if t.kind == "truck"] + (self.donut and [self.donut] or [])
        game.crew = self.inside
        self.thor.face, self.thor.stride, self.thor.z = "south", None, 0
        self.thor.x, self.thor.y, game.on_stage = 320, 294, False

    def eat(self, crew):
        """One bite each. Nobody has to stop talking."""
        game, donut = self.game, self.donut
        yield donut.toss(crew[0].x - 6, GROUND + 1, 0.3, 40, 40)
        for i, kid in enumerate(crew):
            donut.picture = "donut_%d" % min(4, i + 1)
            kid.hop(10, 0.2)
            game.sound("fruit")
            game.burst("dust", (donut.x, donut.y - donut.z - 16), 3)
            if i + 1 < len(crew):
                yield donut.glide(crew[i + 1].x - 6, GROUND + 1, 0.16)
        donut.alpha = 0
        crew[-1].say("We can talk with our mouths full.", 1.7, big=True)
        yield 1.6


class Applause(Part):
    """The whole hall claps with both hands up in the air, and nobody makes a sound. The moon claps along."""
    sign, word, place, seconds, middle = "applause", "APPLAUSE", "story", 7, (320, 190)
    how, tip = "Clap the way Deaf people do!", "Left and right turn your hands."
    keys = "left", "right"
    ENOUGH = 24
    SPOTS = 252, 388, 206, 434, 160

    def begin(self):
        game = self.game
        self.much, self.last, self.was, self.crew = 0, None, None, []
        game.on_stage = True
        game.thor.stop()
        game.thor.x, game.thor.y, game.thor.face = 320, 240, "south"
        game.house.stand_up(0)

    def turn_to(self, key):
        """Left and right in turns, that's how the hands go round."""
        if key in ("left", "right") and key != self.last:
            self.last = key
            self.turn()

    def press(self):
        self.turn()

    def put(self, x, y):
        self.game.knows("left", "right")
        self.turn()

    def step(self, dt):
        # shaking the mouse is clapping too
        mouse = self.game.mouse and self.game.mouse[0]
        if mouse is not None:
            if self.was is None:
                self.was = mouse
            elif abs(mouse - self.was) > 46:
                way = "right" if mouse > self.was else "left"
                self.was = mouse
                self.turn_to(way)

    def turn(self):
        game = self.game
        if self.over:
            return
        self.much += 1
        self.hands.far = self.much % 2
        game.score += 1
        game.house.stand_up(self.much)
        if self.much % 4 == 0 and self.much > 4 and len(self.crew) < len(game.crew):
            self.come(game.crew[len(self.crew)])
        if self.much >= self.ENOUGH:
            self.over = True

    def come(self, who):
        """One of the five runs onto the stage."""
        x = self.SPOTS[len(self.crew)]
        kid = Actor(who, -30 if x < 320 else 670, 238, speed=330)
        self.crew.append(kid)
        self.game.run(self.stand(kid, x))

    def stand(self, kid, x):
        yield kid.go_to(x, 238)
        kid.face = "south"
        self.game.cheer([kid], 8)

    def end(self):
        game = self.game
        game.house.stand_up(99)
        for who in game.crew[len(self.crew):]:
            self.come(who)
        game.burst("confetti", (190, 110), 22)
        game.burst("confetti", (450, 110), 22)
        game.sound("win")
        for i in range(10):
            self.hands.far = i % 2
            if i in (3, 6):
                game.burst("confetti", (320, 90), 20)
            yield 0.2


GROUND = 284


class Contest(Signs):
    title = "The state contest"
    how = "Your ASL class goes to its first state contest. Get all five people there, then wake up the moon with your ABC story."
    controls = [("space", "flap the bus over the trees"), ("arrows", "later on the stage: fly, boat or door"), ("mouse", "click over, under or in front of you")]
    arrows_by = "click"
    scene = "contest"
    parts = Butterfly, Night, Applause
    sounds_like = "room"
    goals = 330, 580, 800

    def start(self):
        # the sky stands still, Mount Rainier hardly moves, the hills go by slowly and the road is as fast as the bus
        self.land = []
        for name, y, low, slower, wide in (("valley_sky", -905, 138, 0, 688), ("valley_rainier", -904, 160, 0.03, 0), ("valley_land", -903, 206, 0.16, 688), ("valley_road", -900, 342, 1, 688)):
            for i in range(2 if slower and wide else 1):
                one = Actor(name, 320, y, z=y - low, layer="floor", shadow=False, flip=i == 1)
                one.slower, one.wide, one.first = slower, wide, i
                self.land.append(one)
        # the other lane stands still, bumper to bumper. that's why the hands carry the bus
        self.jam = [Actor("jam_%d" % (i % 5 + 1), 0, -899, z=-899 - 268, layer="floor", shadow=False) for i in range(8)]
        self.birds = [Actor("gull", 0, -890, layer="floor", shadow=False, flip=True) for i in range(3)]
        self.petals = [Actor("petal", 0, 0, shadow=False, layer="air", tint="#ffd24a") for i in range(7)]
        self.gone, self.letters, self.riders, self.crew, self.house, self.leaves_behind = 0, 0, 0, [], None, []
        # evening haze over everything far away, so nobody takes the dark trees back there for one to fly over
        self.leaves_behind.append(Box(320, -902, 700, 240, "#f2b88c", layer="floor", z=-902 - 214, alpha=0.24))
        self.roll()
        super().start()

    def go_to_place(self, name):
        """The road is there from the beginning. The stage comes when the lights are off, and then the road goes."""
        if name == "story" and not self.house:
            for one in self.land + self.jam + self.birds + self.petals + self.leaves_behind:
                one.remove()
            self.land, self.jam, self.birds, self.petals = [], [], [], []
            self.house = Theater(self)
        elif name == "story":
            self.house.open_for(self.house.told)

    def roll(self):
        """Everything along the road goes by, what's far away slower."""
        for one in self.land:
            if one.wide:
                far = (one.wide * one.first - self.gone * one.slower) % (one.wide * 2)
                one.x = 320 + (far if far < one.wide else far - one.wide * 2) if one.slower else 320
            else:
                one.x = 470 - self.gone * one.slower
        for i, car in enumerate(self.jam):
            car.x = (104 * i - self.gone) % 832 - 90
            car.z = -899 - 268 + (1 if int(self.time * 9 + i) % 5 == 0 else 0)
        for i, bird in enumerate(self.birds):
            bird.x, bird.z = 700 - (self.time * 34 + i * 26) % 900, bird.y - 58 - 12 * abs(i - 1) - 5 * math.sin(self.time * 2 + i)
            bird.picture = "gull" if int(self.time * 6 + i) % 2 else "gull-flap"
        # daffodil petals in the wind
        for i, petal in enumerate(self.petals):
            petal.x = 660 - (self.time * (46 + 9 * i) + self.gone * 0.5 + i * 97) % 690
            petal.y, petal.angle = 128 + 22 * (i % 5) + 9 * math.sin(self.time * 2 + i), self.time * 140 + i * 50

    def update(self, dt):
        super().update(dt)
        if self.land:
            self.roll()
        if self.house:
            self.house.clap(dt, isinstance(self.part, Applause) or self.house.told)

    def bye(self):
        first = self.letters > 22
        self.finish("First in ABC Story!" if first else "That's the contest", "You told %d of 26 letters and got %d %s there." % (self.letters, self.riders, "person" if self.riders == 1 else "people"),
                    "In March 2026 our five won ABC Story and came in third.")

    def demo(self):
        """Behind the start sign the hands flap over the trees."""
        yield self.until(lambda: self.part)
        while isinstance(self.part, Butterfly):
            if not self.pressed:
                yield self.tap("space")
            ahead = [thing for thing in self.part.things if thing.x > 130 and thing.waits]
            want = 160
            if ahead:
                want = {"team": 200, "cloud": ahead[0].much + 96}.get(ahead[0].kind, 214 - ahead[0].much)
            if self.hands.y > want and self.part.fall > 0:
                yield self.tap("space")
            yield

    def press(self, key):
        if self.part and not self.part.over and hasattr(self.part, "turn_to"):
            self.part.turn_to(key)
        super().press(key)

    def click(self, x, y, thing):
        if self.part and not self.part.over and hasattr(self.part, "put"):
            self.part.put(x, y)
            return
        super().click(x, y, thing)
