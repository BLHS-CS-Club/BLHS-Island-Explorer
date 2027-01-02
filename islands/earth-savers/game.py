"""Low tide. Grab the trash off the beach, and run before the wave gets you."""
import random

from minigame import Actor, Game, KeyPlate, Words, clamp

SEA = 284                                     # where the water is when it's all the way out
DRY = 178                                     # from here on up the trash flies into the whale by itself
# how many points it's worth, and how far down the beach it lies
TRASH = {"bottle": (10, 222), "can": (20, 240), "tire": (50, 264), "bag": (50, 215)}
TURTLE = 400
WARN = {1: 2.2, 2: 2, 3: 1.8, 4: 1.6}         # how many seconds he has when he sees the wave


class MyGame(Game):
    title = "Low tide"
    how = "Carry trash to the whale before the wave comes. More at once counts more, but it makes you slower."
    controls = [("arrows", "run"), ("hold space", "free a turtle"),
                ("mouse", "click where he should run, hold it on a turtle")]
    scene = "stage"
    painted = [("wet-sand", 0, 150, 640, 150)]
    bounds = (20, 116, 620, SEA - 8)          # left, top, right, bottom
    clock = {1: 90, 2: 110}
    goals = {1: (800, 1400, 2500), 2: (1500, 2400, 4700), 3: (1400, 2400, 4700), 4: (1400, 2400, 4800)}
    # the first star after one and after two lost rounds
    first_star = {1: (600, 450), 2: (1200, 900), 3: (1120, 840), 4: (1120, 840)}
    school = "Earth Savers meets on {days} from {time} in {where}."

    def start(self):
        self.whale = Actor("whale", 320, 108)
        self.foam = Actor("foam", 320, 185, layer="floor")     # how far the wave will come
        self.wave = Actor("wave", 320, SEA, joint="top", layer="air")
        self.thor = self.player(320, 140)
        self.friends = [Actor("boy-hoodie", 38, 150), Actor("girl-braids", 602, 150)]
        self.drop_here = Actor("can", 238, 96, alpha=0, shadow=False)      # nobody sees it, it holds the arrow over the whale
        self.run_key = KeyPlate(None, "", self.thor, 64, 57)
        self.cut_key = KeyPlate()
        self.sum = Words("", 320, 118, size=2, plate=True, layer="air", alpha=0)
        self.news = Words("", 320, 118, size=2, plate=True, layer="air", alpha=0)
        self.won = self.sum_till = self.news_till = 0
        self.late = self.last = self.done = self.wet = self.rush = self.again = False
        self.brought = 0                      # how often he has carried something up
        self.came = 0                         # how many waves there were
        self.turtle = None
        self.clicked = False                  # he plays with the mouse
        self.line = self.pointed = None
        self.easy = min(self.lost_rounds, 2)
        self.kinds = ["bottle", "bottle", "can"]
        self.pause = 5.5
        # every school year has a new rule: first the wind, then the full moon, then the second turtle
        if self.level >= 2:
            self.kinds += ["bag", "bag"]
            self.pause = 5
        if self.level >= 3:
            self.foam.y = 150
        self.trash = []
        self.new_trash()
        self.first = self.trash[4]

    def play(self):
        """The story of the game. After every two waves there's something new."""
        if self.level < 2:
            yield self.until(lambda: self.score > 0, 15)       # no wave before he knows how it works
        yield from self.waves(2)
        self.banner("The next wave has tires", "They count the most, but they lie far down.")
        self.kinds.append("tire")
        yield from self.waves(2)
        if self.level == 4:
            # two turtles this year, one now and one at the end
            self.stuck("A turtle is stuck")
            yield from self.waves(3, free=True)
        if self.level < 3:
            self.banner("The waves get bigger", "The white line shows you how far they come.")
            self.foam.y = 150
            yield from self.waves(2)
        else:
            self.banner("Two waves in a row", "After the first one, wait on the dry sand.")
            yield from self.waves(4, twice=True)
        if self.level in (2, 3):
            self.banner("The waves come faster", "You have less time now.")
            self.pause = 4
            yield from self.waves(2)
        while self.turtle:
            yield from self.waves(1)
        self.stuck("The second turtle is stuck" if self.level == 4 else "A turtle is stuck")
        yield from self.waves(20)                # until the time is up

    def stuck(self, title):
        """A turtle is out there in an old net, and it can't get back into the water."""
        self.banner(title, "Go to it and hold %s. It counts %d points." % ("the mouse button" if self.clicked else "Space", TURTLE))
        self.turtle = Actor("turtle", random.choice([250, 430]), 250, bar=0, scale=1.5, lit=True)
        self.net = Actor("net", self.turtle.x + 30, 251, scale=1.5)
        for thing in [t for t in self.trash if abs(t.x - self.turtle.x) < 80]:
            self.trash.remove(thing)
            thing.remove()

    def waves(self, many, twice=False, free=False):
        """Waves come and go. With free it ends as soon as the turtle is out of its net."""
        for i in range(many):
            if free and not self.turtle:
                return
            self.again = twice and i % 2 == 1
            # the first one takes its time, and so do all of them while a turtle needs him
            calm = 2.5 if self.level >= 2 and not self.came else 0
            # a clean beach doesn't wait that long, or he stands around with nothing to do
            yield 0.6
            if not self.again:
                yield self.until(self.clean, max(self.pause, 6 if self.turtle else 0) + calm + self.easy * 0.7 - 0.6)
            self.sound("wave")
            self.foam.lit = True
            # only a little at first, so you see it coming
            yield self.wave.glide(320, SEA - 16, WARN[self.level] + (0 if self.came else 1) + self.easy * 0.4)
            self.came += 1
            self.rush = True
            yield self.wave.glide(320, self.foam.y, 0.7 + self.easy * 0.15)
            self.foam.lit = self.rush = self.again = False
            self.new_trash()
            yield self.wave.glide(320, SEA, 1.5)

    def clean(self):
        """Nothing lies on the beach any more, and he has brought it all up."""
        return not self.turtle and not self.thor.carrying and not [t for t in self.trash if t.x < 640]

    def new_trash(self):
        """The wave takes everything that's still there and brings new trash."""
        for thing in self.trash:
            thing.remove()
        self.trash = []
        for x in range(50, 620, 42 if self.last else 65):
            if self.turtle and abs(x - self.turtle.x) < 90:
                continue                      # the turtle has some room, so he sees it
            kind = random.choice(self.kinds)
            points, deep = TRASH[kind]
            thing = Actor(kind, x + random.randint(-20, 20), deep + random.randint(-10, 10))
            self.trash.append(thing)
            if kind == "bag":
                thing.glide(700, thing.y, 7)

    def click(self, x, y, thing):
        self.clicked = True

    def press(self, key):
        self.clicked = False

    def update(self, dt):
        thor = self.thor
        thor.speed = max(90, 230 - 18 * len(thor.carrying))    # every piece makes him slower
        # up there Rio and Ivy stand on the left and the right, and he goes round them
        room = clamp((215 - thor.y) * 1.6, 0, 80)
        thor.x = clamp(thor.x, 20 + room, 620 - room)
        for thing in list(self.trash):
            if self.me and thing.near(thor, 30):
                self.trash.remove(thing)
                thor.lift(thing)
                self.sound("pick")
        if self.me and self.rush and thor.y > self.wave.y:
            self.run(self.caught())
        if thor.carrying and thor.y < DRY:
            self.drop_off()
        if self.turtle and (self.held("space") or self.mouse_down) and thor.near(self.turtle, 56):
            self.cut(dt)
        if self.level >= 2 and self.clock and self.clock < 24 and not self.last and not self.turtle:
            self.last = True                  # the last part has the most trash
            self.banner("The ocean brings it all back", "The next waves have a lot more trash.")
        self.shows()

    def shows(self):
        """The line on top, the arrow and the keys always say the same one thing: what to do right now."""
        thor, turtle = self.thor, self.turtle
        load = len(thor.carrying)
        key = aim = None
        if self.done:
            line = "Time is up, and the whale has your trash"
        elif self.foam.lit or self.again:
            if thor.y > self.foam.y:
                line = "Run up past the white line!"
                key = "up"
            else:
                line = "Wait here, one more wave comes" if self.again else "Wait here until the wave is gone"
        elif self.wave.y < SEA - 20 and thor.y < self.foam.y:
            line = "Wait here until the wave is gone"
        elif turtle:
            line = "Hold Space next to the turtle"
            # when he's there the arrow would be right in his face
            aim = None if thor.near(turtle, 56) else turtle
        elif self.clean():
            line = "The beach is clean, wait for the wave"
        elif load:
            line = "Bring it up to the whale" if self.brought < 2 else "Bring the trash to the whale"
            if self.brought < 2 or load > 4:
                aim = self.drop_here
        else:
            line = "Pick up the trash, just run into it"
            if not self.brought and self.first in self.trash:
                aim = self.first
        if not self.me:
            key = aim = None
        if self.pointed is not aim:
            self.pointed = aim
            self.point(aim)
        if line != self.line:
            self.line = line
            self.call(line)
        # on the right it hangs on his other side, or it covers Ivy
        self.run_key.aside = (-64 if thor.x > 470 else 64), 57
        self.run_key.show(key, "Run" if key else "")
        if turtle and self.me and line.startswith("Hold"):
            self.cut_key.x, self.cut_key.y = turtle.x + 8, turtle.y + 26
            self.cut_key.show("space", "Hold")
        else:
            self.cut_key.show()
        self.sum.alpha = 1 if self.time < self.sum_till else 0
        self.news.alpha = 1 if self.time < self.news_till else 0

    def caught(self):
        """The wave keeps everything he had and throws him up the beach. He can run again when it's gone."""
        self.me = None
        lost = self.thor.drop()
        self.bad(self.thor)
        self.news.text = "It took your trash" if lost else "It got you"
        self.news.x = clamp(self.thor.x, 90, 550)
        self.news.y = self.foam.y + 34            # under him, where it doesn't cover his face
        self.news_till = self.time + 2
        self.sound("splash_big")
        for thing in lost:
            thing.toss(thing.x + random.randint(-90, 90), 340, 0.8)
            self.after(0.8, thing.remove)
        if not self.wet:
            self.wet = True
            self.banner("The wave got you", "Run up past the white line as soon as it lights up.")
        yield self.thor.toss(self.thor.x, self.foam.y - 15, 0.7)
        yield self.until(lambda: self.wave.y > SEA - 10, 4)
        self.me = self.thor

    def drop_off(self):
        """It all flies into the whale. The third piece counts double and the sixth triple."""
        self.streak = self.won = 0
        self.brought += 1
        # the number comes up next to him and not on top of him, and on the right there's the key
        self.sum.x = self.thor.x - 100 if 200 < self.thor.x < 430 else 320
        for i, thing in enumerate(reversed(self.thor.drop())):
            self.after(0.12 * i, self.goes_in, thing)

    def goes_in(self, thing):
        thing.fly_into(self.whale)
        self.won += self.good(None, TRASH[thing.picture][0])
        self.sum.text = "+%d" % self.won
        self.sum_till = self.time + 1.4

    def cut(self, dt):
        """It takes two and a half seconds, and the bar over the turtle stays when he has to run."""
        self.turtle.bar += dt / (2.5 - self.easy * 0.4)
        if self.turtle.bar >= 1:
            self.streak = 0                   # it always counts the same
            self.good(self.turtle, TURTLE, "The turtle is free")
            self.slow(1, on=self.turtle)
            self.net.fly_into(self.whale, 0.8)
            self.turtle.bar = None
            self.turtle.glide(self.turtle.x, 360, 3)
            self.turtle = None
            self.cheer(self.friends)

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
        self.done = True
        if self.thor.carrying:
            self.drop_off()
        if self.thor.y > 135:
            self.thor.glide(self.thor.x, 135, 0.5)     # out of the last wave
        yield 1.5
        self.cheer(self.friends)
        yield 1.5
        self.finish()
