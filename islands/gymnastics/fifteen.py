"""Year one. You need fifteen days of practice before your first meet, and as many flips as you can get into them. The clock behind the bars is the calendar."""
import math
import random

from minigame import Actor, clamp

from glass import GLASS
from hall import FOAM, TEAM, Girl, Hall
from swings import FOAM as FLOOR
from swings import BACK, HIGH, LOW, Axle, Flyer, Held, Mat, Pendulum, Post, Swinger, Wheel, bird
from tower import MX, MY, SIDES, WALL, Tower

DAY = 5.2                                              # seconds
STARS = (65, 115, 145)
TURN = 3                                               # every time around on the clock is worth that many flips
LAST = 16                                              # and he has that many seconds for it
ROWS = (1, 1, 2, 3, 3, 4, 3, 4, 4, 5)                  # so many bars come before the next mat
APART = 190
NEWS = {Held: "They hold the next bar for you!", Pendulum: "Catch the pendulum!", Wheel: "Ride the wheel up, then let go!"}
COUNTS = ("One!", "Two!", "Three!", "Four!", "Five!", "Six!", "Let go!", "Let go!", "LET GO!")


class FifteenDays(Hall):
    title = "Fifteen Days"
    how = "Hold Space to hang on, let go on the way up, and hold again to catch the next bar. At the end you hang on the big clock, and every time around is 3 flips. You get three stars for %d flips." % STARS[2]
    controls = [("space", "hold to hang on"), ("click", "hold to hang on")]
    goals = ("%d flips" % STARS[0], "%d flips" % STARS[1], "%d flips" % STARS[2])
    first_star = ("%d flips" % int(STARS[0] * 0.8), "%d flips" % int(STARS[0] * 0.6))
    school = "You need 15 days of practice before your first meet, more than in any other sport."
    sounds_like = "gym"
    scene, backs, bounds, windows = "tower", [("tower_wall", -34, WALL), ("tower", -34, 0)], (0, 0, 40000, 300), GLASS + SIDES

    def start(self):
        self.made, self.gone, self.row, self.high, self.seen = 0, 0, 0, 0, set()
        self.needs = (int(STARS[0] * (1, 0.8, 0.6)[min(2, self.lost_rounds)]),) + STARS[1:]            # after a lost round the first star is cheaper
        self.last, self.look = False, None
        self.left, self.axle, self.there = LAST, None, None              # the seconds on the clock
        self.tally, self.told, self.news, self.line = {"clock": 0, "mats": 0}, set(), ("", 0), None
        self.tower = Tower(self)
        self.bars = None
        self.thor = Flyer()
        self.bars = Swinger(self, self.thor)
        self.bars.on, self.bars.x = Mat(self, 180), 164
        self.far = 180
        self.more()
        self.bars.stands(0)
        self.tell()

    def play(self):
        self.line = None
        self.tell()
        yield self.until(lambda: self.bars.lets or self.time > 30)
        while self.gone < 14:
            yield
            self.gone = min(14, self.gone + self.dt / DAY)
        yield from self.the_clock()

    def tell(self):
        """The line on top: what's new, what to do, and in the end that it's over."""
        text, till = self.news
        after = "day %d of 15" % min(15, int(self.gone) + 1)
        if self.time >= till:
            lets = self.bars.lets if self.bars else 0
            text = "Hold Space to hang on!" if lets < 1 else "Let go on the way up, hold to catch!" if lets < 7 else "Let go while the number is big!"
        if self.axle:
            text = "Hold Space to hang on the clock!" if self.bars.state == "stands" else "Hold on, every turn is %d flips!" % TURN
            after = "%d s left" % math.ceil(self.left)
            if self.left <= 0:
                text, after = "Now let go and land it!" if self.bars.state in ("turns", "flies") else "One last time, and land it!", "it's morning"
            elif self.left < 1.5 and self.bars.state != "stands" and self.line:
                text = self.line[0]                    # it's over in a moment, so there's nothing new to read
            elif self.bars.rounds > 2 and self.bars.state != "stands":
                text = "Let go when the bell rings!"
        if self.gone >= 15:
            text, after = "All 15 days are done!", "the meet is today"
        left = [n for n in self.needs if n > self.made]
        line = text, "%s, %s" % ("%d of %d flips" % (self.made, left[0]) if left else self.flips(self.made), after)
        if line != self.line:
            self.line = line
            self.call(*line)

    def flips(self, many):
        return "1 flip" if many == 1 else "%d flips" % many

    def ting(self, day):
        self.sound("clock_tick")
        self.tell()

    # ---- what comes next over the pit

    def more(self):
        """The next bars and the next mat, up to a bit outside of the picture."""
        while self.far < self.camera + 1150 and not self.last:
            many, day = ROWS[min(self.row, len(ROWS) - 1)], self.gone + 1
            new = [None] * many
            if self.row > 1 and day >= 4.4:
                kinds = [kind for kind, since in ((Held, 4.4), (Pendulum, 7.4), (Wheel, 10.4)) if day >= since]
                fresh = [kind for kind in kinds if kind not in self.seen]
                kind = fresh[-1] if fresh else random.choice(kinds)
                self.seen.add(kind)
                new[many // 2] = kind
            for i, kind in enumerate(new):
                self.far += 150 if i == 0 else 215 if Wheel in (kind, new[i - 1]) else APART
                self.high = 0 if i == 0 else 1 - self.high
                self.bars.ahead.append(kind(self, self.far) if kind else Post(self, self.far, HIGH if self.high else LOW))
            if self.row > 2 and new[0] is None and random.random() < 0.45:
                self.bars.ahead[-many].sits()
            self.far += APART + (25 if new[-1] is Wheel else 0)
            self.bars.ahead.append(Mat(self, self.far))
            self.row += 1

    def leaves(self, station):
        """What's far behind him goes away. The mat next to the clock stays, he needs it more than once."""
        if self.look is not None and station not in (self.there, self.axle):
            self.sinks(station)
        elif self.look is None:
            self.after(4, station.remove)

    # ---- what happens

    def one_more(self, many):
        """While he swings up, every flip that fits in is a small tick, so he can hear when it's right."""
        self.sound("tick")

    def let_go(self):
        self.tell()

    def flipped(self, many):
        self.sound("flip")

    def got(self, many):
        """He caught it or he stands, so the flips on the way there count."""
        if many:
            if self.axle:
                self.tally["clock"] += many
            self.burst("stars", (self.thor.mx, self.thor.my), 2 + 2 * many)
            self.adds(many)
            if many > 2:
                self.cheer(self.tower.team, 0.8)

    def adds(self, many):
        self.made += many
        self.tell()
        for i, needs in enumerate(self.needs):
            if self.made >= needs:
                self.earn(i + 1)

    def caught(self, flips):
        self.sound("grab")
        self.got(flips)
        if self.bars.ahead:
            self.comes(self.bars.ahead[0])

    def comes(self, station):
        """What's next, and the first time it's something new the line on top says so."""
        kind = type(station)
        if kind is Held:
            station.girls[0].say(random.choice(("Hurry up!", "My arms.", "Go, go, go.", "Achoo!")), 1.1)
        if kind in NEWS and kind not in self.told:
            self.told.add(kind)
            self.news = NEWS[kind], self.time + 5
            self.tell()

    def landed(self, flips):
        if self.axle and self.bars.on is self.there:
            self.cat.toss(self.cat.x, 250, 0.5, 26, 17)
        self.thor.thump(2)
        self.sound("mat")
        self.got(flips)
        self.cheer(self.tower.team, 0.6)
        if self.bars.ahead:
            self.comes(self.bars.ahead[0])

    def fell(self):
        self.sound("mat")
        if self.axle:
            self.tower.team[1].say("That was too long!" if self.bars.daze > 1 else "Wait for the bell!", 1.3)

    # ---- the last day

    def the_clock(self):
        """The bars sink into the foam, and the only thing left to swing on is the clock itself."""
        bars = self.bars
        self.last = True
        for bar in bars.ahead[1:]:
            self.sinks(bar)
        del bars.ahead[1:]
        if not bars.ahead[0].lands:
            bars.ahead.append(Mat(self, bars.ahead[0].x + APART))
        mat = bars.ahead[-1]
        yield self.until(lambda: bars.on is mat and bars.state == "stands", 7)
        if bars.on is not mat:                                         # he couldn't make it there, so he gets a bit of help
            for bar in bars.ahead[:-1] + ([] if bars.on.lands else [bars.on]):
                self.sinks(bar)
            bars.climb([mat])
            yield self.until(lambda: bars.on is mat, 2)
        self.look = mat.x - 122
        self.call("Tomorrow is the first meet.", self.flips(self.made))
        self.tower.last_day()
        while self.gone < 14.375:                                      # the sun goes up once more and stays there
            yield
            self.gone += self.dt * 0.3
        self.axle, self.there = Axle(self, self.look + MX, MY), Mat(self, self.look + 500, False)
        self.more_mat = Mat(self, self.look + 604, False)
        self.tower.shines_on(self.there)
        self.cat = Actor("cat-asleep", self.look + 545, 250, z=17, shadow=False)          # of course it sleeps right where he has to land
        self.tell()
        yield from self.turn_the_clock(mat)
        yield from self.ending()

    def goes(self, done):
        """The clock goes until that's true."""
        while not done():
            yield
            self.left -= self.dt
            self.tell()

    def turn_the_clock(self, mat):
        """He turns it as often as he can until it's morning. From the mat and out of the foam he goes right back up, and the last time he always lands."""
        bars, axle, there, tower = self.bars, self.axle, self.there, self.tower
        while True:
            bars.ahead = [axle]
            if bars.on is mat:                                         # nothing goes on before he holds it
                yield self.until(lambda: bars.state != "stands", LAST)
                if bars.state == "stands":
                    bars.climb([there])
                    yield self.until(lambda: bars.on is there)
                    return
            yield from self.goes(lambda: bars.state != "stands" or self.left <= 0)
            if bars.state == "stands":                                 # he's over there already when it gets morning
                bars.ahead = []                                        # and nobody jumps off again while everybody is happy
                return
            yield from self.goes(lambda: bars.state == "turns")
            bars.ahead = [there]
            self.point(there.things[0] if self.tally["mats"] < 1 else None)
            yield from self.goes(lambda: bars.state != "turns")
            tower.let_go()
            if bars.state == "flies":
                if self.left < bars.due:
                    self.left = 0
                    self.slow(3, self.thor, 0.45)
                yield from self.goes(lambda: bars.on is there)
                self.tally["mats"] += 1
                self.point()
                if self.left <= 0:
                    return
            else:
                axle.falls += 1
                yield from self.goes(lambda: bars.state == "sticks")

    def circle(self, many):
        """The bell rings every time he's all the way around, everybody counts, and it's three more flips right away."""
        self.sound("flip")
        self.shake(2 + many // 2, 0.2)
        if self.left > 0 or many < 2:
            self.tally["clock"] += TURN
            self.adds(TURN)
            self.float("+%d" % TURN, (self.look + MX - 70, 150), "good")
        self.tower.ring(self.tally["clock"])
        for girl in self.tower.team:
            girl.hush()
            girl.hop(5 + many)
        self.tower.team[1].say(COUNTS[many - 1] if self.left > 0 else "LET GO!", 0.7)

    def sinks(self, station):
        for thing in station.things:
            thing.toss(thing.x, thing.y + 190, 0.9, 0)
        self.after(1, station.remove)

    def ending(self):
        """The last lamp goes on, the whole pit jumps, and the team lands on the mat with him, and so does the cat."""
        bars, tower, team, cat = self.bars, self.tower, self.tower.team, self.cat
        bars.arms = 9
        tower.team = []
        yield 0.3
        self.gone = 15
        self.tell()
        self.sound("dong")
        tower.ring(0)
        for i, girl in enumerate(team):
            girl.stop()
            girl.hush()
            girl.toss(self.thor.x + 44 + 42 * i, 250, 0.5, 46, 14)
            yield 0.08
        tower.all_on()
        # one comes up on each side of where the card with the stars will be
        two = [Girl(who, self.thor.x - 43 - 167 * i, 244 + i, z=-72, shadow=False) for i, who in enumerate(TEAM[:2])]
        for i in range(4):
            bird(self, self.camera + 700 + 50 * i, 70 + 18 * (i % 2), -760)
        yield 0.36
        self.sound("pop")
        self.shake(5, 0.3)
        for i, girl in enumerate(two):                                 # the two who held the bar were in there the whole time
            girl.toss(girl.x, girl.y, 0.6, 40, -16)
            self.splash(girl.x, FLOOR, 6)
        for i in range(9):                                             # one wave goes through the foam from him to the other side
            self.after(0.07 * i, self.jumps_up, self.thor.x - 40 - 52 * i)
        cat.toss(team[1].x, 251, 0.75, 74, 80)                         # and it doesn't even wake up
        self.cheer(team + two, 3)
        self.burst("confetti", (self.thor.x + 20, 90), 30)
        self.sound("win")
        yield 0.75
        for i in range(9):                                             # and back again
            self.after(0.06 * i, self.jumps_up, self.look + 16 + 50 * i)
        team[1].attach(cat, 0, -66)
        self.sound("coo")
        tower.ring(0)
        self.burst("confetti", (self.look + MX, 60), 40)
        yield 0.9
        self.finish("%s in 15 days!" % self.flips(self.made))

    def jumps_up(self, x):
        """A few cubes fly straight up and come back down where they were."""
        for d in (-12, 14):
            cube = Actor(random.choice(FOAM), x + d, 286, z=24, shadow=False, rolls=True)
            cube.toss(x + d + random.randint(-12, 12), 320, random.uniform(0.7, 0.95), random.randint(70, 130))
            self.after(1, cube.remove)

    # ---- his hands

    def press(self, key):
        if key == "space":
            self.bars.press()

    def click(self, x, y, thing):
        self.bars.press()

    def update(self, dt):
        bars = self.bars
        bars.speed = (120 if bars.lets < 2 else 150 + 100 * min(1, self.gone / 12)) * (1, 0.9, 0.8)[bars.lost]
        bars.update(dt)
        here = bars.on.x
        if bars.state in ("flies", "jumps", "climbs") and bars.ahead:
            k = clamp(bars.t / (bars.due if bars.state == "flies" else 0.4), 0, 1)
            here += (bars.ahead[0].x - here) * k * k * (3 - 2 * k)
        want = max(0, here - 262) if self.look is None else self.look
        self.camera += (want - self.camera) * min(1, dt * 5)
        if bars.state == "turns":
            self.tower.spins, self.tower.way = 180 - bars.turn, None
        elif self.axle and bars.state in ("jumps", "climbs") and bars.ahead[0] is self.axle:
            self.tower.comes(bars.t / (0.34 if bars.state == "jumps" else 0.5))
        self.tower.step(self.gone, dt)
        self.more()

    def demo(self):
        yield 0.5
        while True:
            bars = self.bars
            bars.t, was = 0, bars.t                                    # he counts from when he gets hold of it
            swing = bars.until(58, BACK)
            bars.t = was
            yield self.hold("space", (0.34 if bars.state == "stands" else max(0, bars.due - bars.t)) + swing)
            yield 0.45
            while bars.state not in ("flies", "stands") or bars.state == "flies" and bars.ahead[0].lands or bars.state == "stands" and bars.t < 0.5:
                yield
