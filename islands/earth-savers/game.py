"""Low tide. Grab the trash off the beach, and run before the wave gets you."""
import random

from minigame import Actor, Game

SEA = 284                                     # where the water is when it's all the way out
# how many points it's worth, and how far down the beach it lies
TRASH = {"bottle": (10, 222), "can": (20, 240), "tire": (50, 264), "bag": (50, 215)}
WARN = {1: 1.8, 2: 1.4, 3: 1.2, 4: 1.0}       # how many seconds he has when he sees the wave


class MyGame(Game):
    title = "Low tide"
    how = "Carry trash to the whale before the wave comes. More at once counts more, but it makes you slower."
    controls = [("arrows", "run"), ("hold space", "cut the net")]
    scene = "stage"
    painted = [("wet-sand", 0, 150, 640, 150)]
    bounds = (20, 116, 620, SEA - 8)          # left, top, right, bottom
    clock = {1: 90, 2: 110}
    goals = {1: (500, 1300, 2900), 2: (1400, 2300, 5100), 3: (1600, 2300, 5000), 4: (1400, 2300, 5200)}
    school = "Earth Savers meets on {days} from {time} in {where}."

    def start(self):
        self.whale = Actor("whale", 320, 108)
        self.foam = Actor("foam", 320, 185, layer="floor")     # how far the wave will come
        self.wave = Actor("wave", 320, SEA, joint="top", layer="air")
        self.thor = self.player(320, 140)
        self.friends = [Actor("boy-hoodie", 120, 146), Actor("girl-braids", 530, 146)]
        self.late = self.last = self.wet = False
        self.turtle = None
        self.job = "Bring the trash to the whale"
        self.kinds = ["bottle", "bottle", "can"]
        self.pause = 5
        self.turtles = 1
        # every school year has a new rule: first the wind, then the full moon, then the second turtle
        if self.level >= 2:
            self.kinds += ["bag", "bag"]
            self.pause = 4.5
        if self.level >= 3:
            self.foam.y = 150
        if self.level >= 4:
            self.turtles = 2
        self.trash = []
        self.new_trash()

    def play(self):
        """The story of the game. After every two waves there's something new."""
        if self.level < 2:
            first = self.trash[4]
            self.call(self.job)
            self.point(first)                 # an arrow shows him what to do before the first wave
            yield self.until(lambda: first not in self.trash, 10)
            self.point()
            yield self.until(lambda: self.score > 0, 5)
        yield from self.waves(2, show=self.level < 2)
        self.banner("The next wave has tires", "They count the most, but they lie far down.")
        self.kinds.append("tire")
        yield from self.waves(2)
        if self.level < 3:
            self.banner("The waves get bigger", "The foam shows you how far they come.")
            self.foam.y = 150
            yield from self.waves(2)
        else:
            self.banner("Two waves in a row", "After the first one, wait on the dry sand.")
            yield from self.waves(4, twice=True)
        if self.level < 2:
            self.banner("It's getting windy", "The next wave has bags, and they blow away.")
            self.kinds.append("bag")
            yield from self.waves(2)
        elif self.level < 4:
            self.banner("The waves come faster", "You have less time now.")
            self.pause = 3.5
            yield from self.waves(2)
        self.stuck()
        yield from self.waves(20)                # until the time is up

    def stuck(self):
        """A turtle is out there in an old net, and it can't get back into the water."""
        self.banner("A turtle is stuck", "Go next to it and hold Space to cut the net.")
        self.job = "Hold Space next to the turtle"
        if not self.foam.lit:
            self.call(self.job)
        self.turtle = Actor("turtle", random.choice([160, 480]), 266, bar=0)
        self.net = Actor("net", self.turtle.x + 20, 267)
        self.point(self.turtle)

    def waves(self, many, twice=False, show=False):
        for i in range(many):
            self.call(self.job)
            yield 0.6 if twice and i % 2 else self.pause
            self.call("Run! A wave is coming")
            self.sound("wave")
            self.foam.lit = True
            if show:
                self.point(self.whale)        # up there the sand stays dry
            yield self.wave.glide(320, SEA - 6, WARN[self.level])     # only a little at first, so you see it coming
            yield self.wave.glide(320, self.foam.y, 0.7)
            self.foam.lit = False
            self.new_trash()
            yield self.wave.glide(320, SEA, 1.5)
            if show:
                self.point()

    def new_trash(self):
        """The wave takes everything that's still there and brings new trash."""
        for thing in self.trash:
            thing.remove()
        self.trash = []
        for x in range(50, 620, 42 if self.last else 65):
            if self.turtle and abs(x - self.turtle.x) < 50:
                continue                      # nothing lies on top of the turtle
            kind = random.choice(self.kinds)
            points, deep = TRASH[kind]
            thing = Actor(kind, x + random.randint(-20, 20), deep + random.randint(-10, 10))
            self.trash.append(thing)
            if kind == "bag":
                thing.glide(700, thing.y, 7)

    def update(self, dt):
        self.thor.speed = max(90, 230 - 18 * len(self.thor.carrying))    # every piece makes him slower
        for thing in list(self.trash):
            if self.me and thing.near(self.thor, 26):
                self.trash.remove(thing)
                self.thor.lift(thing)
                self.sound("pick")
        if self.me and self.thor.y > self.wave.y:
            self.run(self.caught())
        if self.thor.carrying and self.thor.y < 178 and abs(self.thor.x - self.whale.x) < 150:
            self.drop_off()
        if self.turtle and self.held("space") and self.thor.near(self.turtle, 45):
            self.cut(dt)
        if self.level >= 2 and self.clock and self.clock < 24 and not self.last:
            self.last = True                  # the last part has the most trash
            self.banner("The ocean brings it all back", "The next waves have a lot more trash.")

    def caught(self):
        """The wave keeps everything he had and throws him up the beach. He can run again when it's gone."""
        self.me = None
        lost = self.thor.drop()
        self.bad(self.thor, "It took your trash" if lost else "It got you")
        self.sound("splash_big")
        for thing in lost:
            thing.toss(thing.x + random.randint(-90, 90), 340, 0.8)
            self.after(0.8, thing.remove)
        if not self.wet:
            self.wet = True
            self.banner("The wave got you", "Run up to the dry sand as soon as you see the foam.")
        yield self.thor.toss(self.thor.x, self.foam.y - 15, 0.7)
        yield self.until(lambda: self.wave.y > SEA - 10, 4)
        self.me = self.thor

    def drop_off(self):
        """It all flies into the whale. The third piece counts double and the sixth triple."""
        self.streak = 0
        for i, thing in enumerate(reversed(self.thor.drop())):
            self.after(0.12 * i, self.goes_in, thing)

    def goes_in(self, thing):
        thing.fly_into(self.whale)
        self.good((320, 70), TRASH[thing.picture][0])

    def cut(self, dt):
        """It takes three seconds, and the bar over the turtle stays when he has to run."""
        self.turtle.bar += dt / 3
        if self.turtle.bar >= 1:
            self.good(self.turtle, 300, "The turtle is free")
            self.slow(1, on=self.turtle)
            self.net.fly_into(self.whale, 0.8)
            self.turtle.bar = None
            self.turtle.glide(self.turtle.x, 360, 3)
            self.turtle = None
            self.point()
            self.job = "Bring the trash to the whale"
            if not self.foam.lit:
                self.call(self.job)
            self.cheer(self.friends)
            self.turtles -= 1
            if self.turtles:
                self.after(12, self.stuck)

    def time_up(self):
        """A turtle in a net gets 15 more seconds, and what he still carries counts too."""
        if self.turtle and not self.late:
            self.late = True
            self.clock = 15
            self.banner("The turtle is still stuck", "You have 15 more seconds to cut the net.")
        else:
            self.clock = None
            self.run(self.ending())

    def ending(self):
        self.me = None
        self.drop_off()
        yield 1.5
        self.cheer(self.friends)
        yield 1.5
        self.finish()
