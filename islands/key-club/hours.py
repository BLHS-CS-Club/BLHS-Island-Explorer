"""Year 4 of Key Club. One whole year of helping, a job every month, and in June everybody he helped comes back and helps him."""
import math
import random

from minigame import Actor, Game, KeyPlate, Line, Words, clamp, pictures

from jobs import CLASS, CREAM, GOLD, TEAL, WIDE, Bunch, Bus, Chase, Dog, Fives, Job, Jump, Mud, Push, Shine, Waltz, Whale
from rides import RIDES
from street import under_the_line

ALL = 40                                                    # hours a year for the navy cord
NAVY, NAVY_LIGHT = "#22357c", "#5a78d8"
pictures("h_tassels.png", 32, 72, "tassel0 tassel1", whole=True)
YEAR = (Bus, Dog, Shine, Fives, Push, Jump, Mud, Chase, Bunch, Waltz, Whale) + RIDES


def count(n):
    return "%d hour%s" % (n, "" if n == 1 else "s")


class Stage(Job):
    """Graduation. The grandmothers catch him with a bed sheet, and everybody he helped is there."""
    month, word, line = "June", "HIGH FIVE!", "High five your friends"
    taps = True
    place = "h_stadium"
    seconds = 999
    drift = (("blossom", "petal"), 20, 44, .16, None)

    def set_up(self):
        self.sheet_dip = 10
        self.catchers = [self.put("grandmother", 58, 268, face="east"), self.put("judge-man-gray", 186, 268, face="west"), self.put("judge-woman-green", 122, 252, face="south")]
        self.sheet = self.line_of("#f4f1ff", 8, layer=None)
        self.fold = self.line_of("#b9b4dc", 3, layer=None)
        self.class_of = []
        for k in range(8):
            x, y = 246 + 50 * (k % 4) + (25 if k > 3 else 0), 218 + 18 * (k // 4)
            one = self.put(CLASS[k], x, y, face="south")
            self.dress(one)
            self.class_of.append(one)
        self.coat = self.put("h_coat", 612, 240)
        self.coat.hat = Actor("h_cap")
        self.coat.attach(self.coat.hat, 0, -88)
        self.dog = self.put("dog9", 580, 232, flip=True)
        self.host = self.put("corn0", 490, 254)               # left of Thor, so what he says at the end covers nobody's face
        self.kids = []
        for k in range(4):
            one = self.put("kid%d" % (k * 2 + 1), 296 + 84 * k, 400, shadow=False)
            one.got = None
            self.kids.append(one)
        self.thor = self.put("t41", 20, 20, shadow=False, alpha=0)
        self.gown = self.cap = None
        self.lane = None
        self.good = 0
        self.cords, self.caps, self.floats = [], [], []
        self.long = 0
        self.glad = 0
        self.live(0)

    def dress(self, one):
        one.robe, one.hat = Actor("h_gown"), Actor("h_cap")
        one.attach(one.robe, 0, -10)
        one.attach(one.hat, 0, -56)

    def live(self, dt):
        t = self.age
        sag = self.sheet_dip
        row = [(self.x0 + 64 + 116 * k / 8, 230 + sag * math.sin(math.pi * k / 8)) for k in range(9)]
        self.sheet.points = row
        self.fold.points = [(x, y + 5) for x, y in row[1:-1]]
        for k in range(4):
            one = self.kids[k]
            up = 0
            if self.lane is not None and self.thor and not one.gone:
                near = abs(self.thor.x - one.x)
                up = clamp(1.7 - near / 60, 0, 1) * 56            # he sees them a good second before
            if one.got:
                up = max(up, 14 + abs(math.sin(t * 9 + k)) * 16)
            if self.glad:
                up = 26 + abs(math.sin(t * 8 + k * .8)) * 24
            one.y += (410 - up - one.y) * min(1, dt * 16 + .01)
        for one in self.cords:
            one.swing(max(dt, .001))
        for one in self.caps:
            one.up -= 230 * dt
            one.z += one.up * dt
            one.x += one.away * dt
            one.angle += one.away * 5 * dt
        for one in self.floats:
            one.z += 92 * dt
        if self.glad:
            self.dog.z = abs(math.sin(t * 9)) * 8
            self.next_burst = getattr(self, "next_burst", 0) - dt
            if self.next_burst <= 0:
                self.next_burst = .24
                x, y = self.x0 + random.randint(50, 590), random.randint(60, 150)
                self.game.burst(random.choice(("confetti", "confetti", "stars")), (x, y), 14)

    def press(self, key):
        if self.lane is None or self.game.job is not self:
            return
        if self.reach > 0:
            return
        near = [one for one in self.kids if -26 < one.x - self.thor.x < 40 and one.got is None]
        self.reach = .24 if near else .8
        if near:
            near[0].got = True
            self.good += 1
            self.game.sound("catch")
            self.game.sound("right")
            self.game.shake(3, .1)
            self.game.burst("stars", (near[0].x, 232), 8)

    def hint(self):
        if self.lane is None:
            return None
        near = any(-26 < one.x - self.thor.x < 56 and one.got is None for one in self.kids)
        return "space", "High five", near and self.reach <= 0, self.thor.x - self.x0, 168

    def party(self):
        game, thor = self.game, self.thor
        # he falls out of the sun into the sheet
        thor.alpha = 1
        for i in range(30):
            k = (i + 1) / 30
            thor.x, thor.y, thor.z = self.x0 + 10 + 112 * k, 270, 250 - 205 * k * k
            thor.angle, thor.picture = i * 26, "t41"
            yield
        game.sound("cloth")
        for i in range(9):
            self.sheet_dip = 10 + 30 * math.sin(math.pi * (i + 1) / 18)
            thor.z = 45 - 28 * math.sin(math.pi * (i + 1) / 18)
            yield
        game.sound("whoosh")
        for one in self.catchers:
            one.hop(14)
        self.gown, self.cap = self.put("h_gown", -30, 120, layer="air", shadow=False), self.put("h_cap", -60, 70, layer="air", shadow=False)
        for i in range(54):                                 # up, and right into his gown
            k = (i + 1) / 54
            self.sheet_dip = max(-6, 40 - i * 6) if i < 16 else 10
            thor.x, thor.z = self.x0 + 122 + 106 * k, 20 + 4 * 172 * k * (1 - k)
            thor.y = 270 - 6 * k
            thor.angle, thor.picture = (i * 24, "t41") if k < .6 else (0, "t23")
            far = clamp(k / .6, 0, 1)
            if self.gown:
                self.gown.x, self.gown.y = self.x0 - 30 + (thor.x - self.x0 + 30) * far, 120 + (thor.y - thor.z - 22 - 120) * far
                self.cap.x, self.cap.y = self.x0 - 60 + (thor.x - self.x0 + 60) * far, 70 + (thor.y - thor.z - 64 - 70) * far
                self.gown.angle = self.cap.angle = 360 * far
                if far >= 1:
                    self.gown.remove()
                    self.cap.remove()
                    self.gown = None
                    thor.robe, thor.hat = Actor("h_gown"), Actor("h_cap")
                    thor.attach(thor.robe, 0, -16)
                    thor.attach(thor.hat, 3, -66)
                    game.burst("stars", (thor.x, thor.y - thor.z - 40), 12)
                    game.sound("win")
            yield
        thor.z, thor.angle, thor.picture = 0, 0, "t9"
        thor.thump(3)
        # one more high five for everybody
        game.show(self)
        game.job = self
        self.lane, self.reach = 0, 0
        while thor.x < self.x0 + 560:
            thor.x += 82 * game.dt
            self.reach = max(0, self.reach - game.dt)
            thor.picture = "t23" if self.reach else "t%d" % (int(self.age * 11) % 9)
            thor.z = 0
            yield
        game.job = None
        self.lane = None
        game.tell("The cord is as long as your hours")
        thor.picture = "t9"
        game.add(2 if self.good >= 3 else 1 if self.good else 0)
        # the cord is as long as his hours
        self.host.picture = "corn1"
        self.host.say("Here's your cord!", 1.2, big=True)
        game.sound("clap_hall")
        self.cords = [Cord(self, side) for side in (-1, 1)]
        far = 4 + game.score * 2.1
        for i in range(66):
            self.long = far * min(1, (i + 1) / 54)
            if i % 7 == 0 and i < 54:
                game.sound("tap")
            if i == 50:
                thor.say(count(game.score) + "!", 1.4, big=True)
                thor.hop(20)
            yield
        # and they throw him up in the air
        self.glad = 1
        everybody = self.class_of + self.catchers + [self.host, self.coat]
        yield from self.arc(560, 335, 264, 243, 0, 50, 60, .5, "t18")
        self.floats = [self.put("balloon%d" % k, 72 + 128 * k, 210, z=-150 - 60 * (k % 2), shadow=False) for k in range(5)]
        for toss in range(3):
            game.cheer(everybody, 1.2)
            game.sound(("crowd", "firework", "firework")[toss])
            game.shake(3, .15)
            if toss == 0:
                self.caps_fly()
            yield from self.arc(335, 335, 243, 243, 50, 50, (54, 64, 74)[toss], (.75, .85, .95)[toss], "")
        thor.picture = "t23"
        game.cheer(everybody, 2)

    def arc(self, x1, x2, y1, y2, z1, z2, high, seconds, picture):
        """He flies from one spot to another one."""
        thor, t = self.thor, 0
        while t < seconds:
            t += self.game.dt
            k = min(1, t / seconds)
            thor.x, thor.y = self.x0 + x1 + (x2 - x1) * k, y1 + (y2 - y1) * k
            thor.z = z1 + (z2 - z1) * k + 4 * high * k * (1 - k)
            thor.picture = picture or "t%d" % (52 + int(self.age * 9) % 5)
            yield

    def caps_fly(self):
        for one in self.class_of + [self.coat, self.thor]:
            x, y = one.x - self.x0, one.y - one.z - 60
            one.hat.remove()
            cap = self.put("h_cap", x, 298, z=298 - y, shadow=False)
            cap.up, cap.away = random.randint(230, 330), random.randint(-60, 60)
            self.caps.append(cap)


class Cord:
    """One side of the cord around his neck. It swings, and it has a tassel at its end."""

    def __init__(self, job, side):
        self.job, self.side = job, side
        self.dark, self.light = job.line_of(NAVY, 5, layer="air"), job.line_of(NAVY_LIGHT, 2, layer="air")
        self.end = job.put("tassel0" if side < 0 else "tassel1", 0, 0, joint=(17 if side < 0 else 16, 6), layer="air", shadow=False)
        x, y = job.thor.x + side * 9, job.thor.y - job.thor.z - 44
        self.at = [[x, y] for k in range(8)]
        self.was = [[x, y] for k in range(8)]

    def swing(self, dt):
        thor, part = self.job.thor, self.job.long / 7
        self.at[0] = [thor.x + self.side * 9, thor.y - thor.z - 44]
        for k in range(1, 8):
            (x, y), (ox, oy), (px, py) = self.at[k], self.was[k], self.at[k - 1]
            self.was[k] = [x, y]
            x, y = x + (x - ox) * .94 + self.side * 6 * dt, min(y + (y - oy) * .94 + 1500 * dt * dt, 252)
            far = math.sqrt((x - px) ** 2 + (y - py) ** 2)
            if far > part:
                x, y = px + (x - px) * part / far, py + (y - py) * part / far
            self.at[k] = [x, y]
        self.dark.points = [tuple(p) for p in self.at]
        self.light.points = [(x - 1, y) for x, y in self.at]
        (x, y), (px, py) = self.at[7], self.at[5]
        self.end.x, self.end.y = x, y
        self.end.angle = clamp(math.degrees(math.atan2(px - x, max(1, y - py))), -75, 75)


class Hours(Game):
    title = "Forty Hours"
    how = "Every month somebody needs your help. The key you need hangs next to you. A job done well is 2 hours, half of it is 1."
    controls = [("arrows", "scrub, pull, follow"), ("space", "jump, push"), ("mouse", "click anywhere, it does the same as the keys")]
    arrows_by = {"left": "[click]", "right": "[click]", "up": "[click]", "down": "[click]"}
    scene = "h_pier"
    goals = (28, 35, 40)
    moves = ()
    sounds_like = "school"
    bounds = (0, 0, WIDE * (len(YEAR) + 1), 300)

    def start(self):
        self.job = None                                     # the one he's at right now
        self.live = []                                      # the places you can see
        self.quick = False
        self.key = KeyPlate(layer="screen")                 # the key he needs, right where he is
        self.striking = False
        self.lately, self.calm = [], 0                      # when he pressed something, and how long nothing counts
        self.watch = Actor("h_watch", 606, 84, layer="screen", shadow=False)
        self.pointer = Line([], "#3a2418", 2, layer="screen")
        self.ticks = self.lag = 0
        self.build(0)
        self.set_watch(0)
        self.host = self.live[0].put("corn1", 60, 288)
        self.tell("Help people all year long")

    # ---- the year
    def play(self):
        yield from self.hello()
        for nr in range(len(YEAR)):
            if nr:
                yield from self.go_on(nr)
            job = self.live[-1]
            self.show(job)
            self.job = job
            while not job.over:
                yield
            self.job = None
            self.set_watch(1)
            if not job.counted:
                self.striking = True
                self.run(self.strike(job.hours(), job.how_much()))
            yield from job.end()
            while self.striking:                            # first he sees what he got, and then comes the next one
                yield
        yield from self.go_on(len(YEAR))
        self.watch.alpha = self.pointer.alpha = 0
        stage = self.live[-1]
        yield from stage.party()
        self.finish("You graduated!", "You helped people for %d of 40 hours this year." % self.score)
        while True:                                         # and they go on until the card is there
            stage.tick(self.dt, False)
            yield

    def hello(self):
        """What it's all for."""
        self.cord = self.live[0].put("h_cord", 60, 146, shadow=False, layer="air", hovers=3)
        self.host.say("40 hours by June, and this cord is yours!", 3, big=True)
        self.live[0].time = 0
        yield self.until(lambda: self.quick, 2.9)

    def build(self, nr):
        kind = YEAR[nr] if nr < len(YEAR) else Stage
        job = kind(self, nr)
        job.seconds *= 1 + .12 * min(2, self.lag) + .05 * job.ease        # whoever falls behind gets a little more time
        self.live.append(job)
        return job

    def go_on(self, nr):
        """The next place slides in from the right."""
        old = self.live[-1]
        job = self.build(nr)
        self.tell(job.month + ": " + job.line)
        self.sound("whoosh")
        self.darkness = job.dark
        if job.month == "June":                             # now he catches clocks, and this one looks like one of them
            self.watch.alpha = self.pointer.alpha = 0
        t = 0
        while t < .27:
            t += self.dt
            k = 1 - (1 - min(1, t / .27)) ** 3
            self.camera = old.x0 + (job.x0 - old.x0) * k
            yield
        self.camera = job.x0
        old.clear()
        self.live.remove(old)

    def show(self, job):
        """The word, big."""
        self.tell(job.month + ": " + job.line)
        self.run(self.word(job))

    def word(self, job):
        month = Words(job.month, 320, 88, size=2, color=TEAL, plate=True, layer="screen")
        big = Words(job.word, 320, 156, size=3, color=GOLD, plate=True, layer="screen")
        big.scale = 1.5
        big.pop(1.4)
        yield .85
        for i in range(8):
            big.alpha = month.alpha = 1 - (i + 1) / 8
            big.y -= 3
            yield
        big.remove()
        month.remove()

    def strike(self, n, how_much):
        """The clock strikes, and his hours fly up to the others. When it wasn't all of it, he reads what he got done."""
        self.lag = 0 if n else self.lag + 1
        if n:
            self.sound("bell")
        else:
            self.sound("wrong")
        sign = Words("+" + count(n) if n else "0 hours", 320, 160, size=3, color=GOLD if n == 2 else CREAM, plate=True, layer="screen")
        sign.pop(1.5)
        if n < 2:
            why = Words(how_much, 320, 196, size=2, color=CREAM, plate=True, layer="screen")
            yield 1.1
            why.remove()
        else:
            yield .42
        for i in range(12):                                 # it stops under the line on top, where the number is
            sign.y -= 7
            sign.alpha = 1 - max(0, i - 6) / 6
            yield
        sign.remove()
        self.add(n)
        self.striking = False

    def hang(self):
        """The key he needs hangs where he is, and not at the edge where nobody looks."""
        hint = self.job.hint() if self.job and not self.job.over else None
        if not hint:
            self.key.show()
            return
        key, word, now, x, y = hint
        half = (18 if key in ("up", "down", "left", "right") else 27) + len(word) * 4.3 + 8
        self.key.x, self.key.y = clamp(x, half, 640 - half), clamp(y, 78, 290)
        self.key.show(key, word, now)

    def add(self, n):
        self.score = min(ALL, self.score + n)
        self.tell(self.told)

    def catch(self, clock):
        """A clock is an hour."""
        self.sound("right")
        self.burst("stars", clock, 6)
        self.float("+1 hour", (clock.x + 54, clock.y - 4), "good")
        clock.remove()
        self.add(1)

    def float(self, text, at, tone="plain"):
        """Small words stop below the line on top."""
        Game.float(self, text, under_the_line(at), tone)

    def tell(self, text):
        self.told = text
        self.call(text, "%d of %d hours" % (self.score, ALL))

    def set_watch(self, k):
        a = 2 * math.pi * k - math.pi / 2
        self.pointer.points = [(606, 62), (606 + 12 * math.cos(a), 62 + 12 * math.sin(a))]

    # ---- what he does
    def update(self, dt):
        for job in list(self.live):
            job.tick(dt, job is self.job)
        self.hang()
        job = self.job
        if job and job.seconds < 100 and job.month != "June":
            k = min(1, job.time / job.seconds)
            self.set_watch(k)
            left = job.seconds - job.time
            if left < 1.6 and int(left * 4) != self.ticks:
                self.ticks = int(left * 4)
                self.watch.angle = 9 if self.ticks % 2 else -9
                self.sound("tap")
            elif left >= 1.6:
                self.watch.angle = 0

    def press(self, key):
        if self.job and not self.hammers():
            self.job.press(key)

    def click(self, x, y, thing):
        if self.job and not self.hammers():
            self.job.tapped(x - self.job.x0, y)

    def hammers(self):
        """Five at once help nobody, so nothing counts until he lets go for a moment. Where he holds or rubs he can be as fast as he wants."""
        if not self.job.taps:
            return False
        self.lately = [t for t in self.lately if self.time - t < 1.1] + [self.time]
        if len(self.lately) >= 5:
            if self.time > self.calm:
                self.float("Too fast, press it once", (self.camera + 320, 130), "bad")
            self.calm = self.time + .7
        return self.time < self.calm

    def demo(self):
        self.quick = True
        self.live[0].seconds = 99
        yield .3
        for i in range(6):
            yield self.hold("left", .66)
            yield self.hold("right", .66)
        yield 3
