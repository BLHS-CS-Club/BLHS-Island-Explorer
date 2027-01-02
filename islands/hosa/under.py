"""HOSA, the fourth year: somebody took the bear's heart, and the prints go under his bed."""
import math
import random

from minigame import Actor, Game, KeyPlate, Words, chance, clamp, pictures

from toys import Rip, Toy, path

pictures("prints.png", 44, 36, "print_cat print_old print_dog print_duck print_wheels print_ball", whole=True)
# his belly while he gets sewn up: which of the six stitches are in it already, and the last two are the thread getting pulled tight
pictures("rip.png", 104, 72, " ".join("rip-%d" % i for i in range(66)), whole=True)
# he runs on the floor in front of the toys, or up on top of them
LANE, TOYS, TOP, HERO = 280, 262, 84, 200
# what's right about her prints, and whose the other ones are
RULES = [("Follow the round prints with four toes", ("print_duck", "print_wheels", "print_ball")),
         ("She has no claws. A dog does", ("print_dog",)),
         ("Skip the dusty prints. Hers are fresh", ("print_old", "print_dog"))]
FORKS = 11
DUST, DUST_LOW = 0.5, 20
# what lies around under a bed, and how high it is
LOST = [("toy_shoe", 30), ("toy_duck", 32), ("toy_bus", 27), ("toy_king", 20), ("toy_pencil", 9)]
BEASTS = "elephant panther rabbit giraffe".split()
NIGHT = "#4a5486"
INK = "#3a3450"


class Fork:
    """Books with a dusty lid. Prints lead up on them and prints lead past them, and only one trail is hers."""

    def __init__(self, x, n, up, other, helps):
        self.n, self.up, self.other, self.done, self.helps = n, up, other, False, helps
        self.wide = (290, 330, 360)[n % 3]
        self.left, self.right, self.middle = x, x + self.wide, x + self.wide / 2
        self.pile = Actor("pile_%d" % (n % 3 + 1), self.middle, TOYS, shadow=False)
        self.trail, self.dust = [], []
        for i in range(self.wide // 62):
            # dark prints on a dark floor are hard to see, so there's pale dust under the ones down here
            self.dust.append(Actor("glow", x + 6 + i * 62, LANE + 10, z=-DUST_LOW, layer="floor", shadow=False, tint="#b9b4dc", alpha=0.8, scale=DUST))
            for high in (True, False):
                hers = high == up
                p = Actor("print_cat" if hers else other, x + 36 + i * 62 + (0 if high else -30), TOYS + 1 if high else LANE + 14,
                          z=TOP - 17 if high else 0, layer=None if high else "floor", shadow=False, lit=hers and helps)
                self.trail.append(p)

    def parts(self):
        return [self.pile] + self.trail + self.dust

    def shows(self):
        self.helps = True
        for p in self.trail:
            p.lit = p.lit or p.picture == "print_cat"


class UnderTheBed(Game):
    title = "Who Took His Heart?"
    how = "Somebody took the bear's heart. Follow the right prints under his bed and stay ahead of the vacuum."
    controls = [("arrows", "walk, and drive later"), ("space", "jump, hold it to jump high"), ("mouse", "click to jump, hold it to walk or drive there")]
    arrows_by = "click"
    backs = [("under_wall", -42, 0.45), ("under_floor", 198, 1)]
    bounds = (0, 0, 30000, 300)
    darkness = 0.12
    sounds_like = "room"
    goals = (160, 560, 750)
    school = "HOSA helped at the winter night for elementary school kids here in December 2025."

    def start(self):
        self.trying, self.mode = False, None
        self.speed, self.gap, self.near, self.high, self.up, self.held_for, self.row = 0, 230, 230, 0, 0, 0, 0
        self.airborne, self.wants, self.rolls, self.slowed, self.clean = False, 0, 0, 0, True
        self.hops, self.useful, self.empty = False, False, 0
        self.forks, self.toys, self.tufts, self.made, self.next = [], [], [], 0, 0
        self.right, self.count, self.old = 0, 0, []
        self.beasts, self.beast_n, self.vac, self.cat, self.kids, self.rip = [], 0, None, None, [], None
        self.thor = Actor("thor", 118, 294, face="east", shadow=False)
        self.torch = [Actor(None, 0, 236, shines=0) for i in range(3)]
        self.mine, self.red = Actor(None, 0, 240, shines=0), Actor(None, 0, 240, shines=0)
        self.cone = Actor("cone", HERO + 32, 250, layer="screen", shadow=False, joint="top", angle=-90, alpha=0, tint="#ffd27a")
        self.lamp = Actor("flashlight", 0, 0, shadow=False, alpha=0)
        self.blink = Actor("glow", 0, 340, layer="air", shadow=False, alpha=0, tint="#ff3a34")
        self.tip = KeyPlate(None, "", self.thor, 0, 0)
        self.jumped, self.picked, self.other = 0, 0, None
        self.easy = 1 - 0.07 * min(3, self.lost_rounds)
        # the bed lies over everything until he slides down
        self.bed = [Actor("bed", 320, 342, layer="floor", shadow=False), Actor("giant_shut", 280, 228, shadow=False, tint="#a9a4bc"),
                    Actor("giant_belly", 292, 334, shadow=False, tint="#b8a8b4"), Actor("hole", 292, 335, z=52, shadow=False)]

    # ---- one thing after the other

    def play(self):
        yield 0.3
        if self.trying:
            yield from self.down(0.1)
            return (yield from self.run_along())
        yield from self.case()
        yield from self.down()
        yield from self.run_along()
        yield from self.light_out()
        yield from self.nest()
        yield from self.ride()
        yield from self.last_part()

    def case(self):
        """His heart is gone. First of all somebody takes a photo, before anybody touches anything."""
        self.mode, self.snapped = "photo", False
        self.call("His heart is gone. Take a photo first")
        self.tip.show("space", "Photo")
        yield self.until(lambda: self.snapped, 5)
        self.tip.show()
        self.mode = None
        self.sound("shutter")
        self.bed[3].flash()
        self.lit = 0.3
        self.bed.append(Actor("sign_one", 208, 336, z=58, shadow=False))
        self.photo = Actor("photo", 292, 260, layer="screen", shadow=False, scale=0.4)
        self.photo.attach(Actor("print_cat", layer="screen", shadow=False), 0, -20)
        self.photo.attach(Words("Hers", color=INK, layer="screen"), 0, -3)
        self.photo.glide(596, 104, 0.5)
        self.photo.grow(1, 0.5)
        self.gets(10, self.thor)
        yield 0.5
        trail = [Actor("print_cat", 396 + i * 56, 262 + i * 9, shadow=False, alpha=0) for i in range(5)]
        for p in trail:
            p.alpha = 1
            p.pop(1.3)
            self.sound("tap")
            yield 0.22
        self.bed += trail
        self.call("Somebody left prints. Follow them", "Hold the button on the right" if self._mousy else "Hold right")
        self.mode = "follow"
        self.tip.show("right", "Walk")
        since = self.time
        yield self.until(lambda: self.thor.x > 610 or self.time - since > 7)
        self.tip.show()
        self.mode = None

    def down(self, seconds=1.1):
        """He slides down the sheet into the dark."""
        self.call()
        self.sound("cloth")
        for one in self.bed:
            one.glide(one.x, one.y - 390, seconds)
        self.darkness = 0.45
        self.thor.picture, self.thor.angle = "thor_belly", 40
        self.thor.x, self.thor.z = 60, 230
        yield self.thor.toss(HERO, LANE, seconds, 20)
        self.thor.picture, self.thor.angle = "thor", 0
        self.thor.thump(2)
        for one in self.bed:
            one.remove()
        self.vac = Actor("vacuum", -200, LANE + 10, shadow=False)
        self.torch_on = 1

    def run_along(self):
        """He runs, and she's somewhere in front of him. Behind him somebody cleans up the evidence."""
        self.mode, self.speed, self.next = "run", 200, self.thor.x + 330
        self.call(RULES[0][0])
        self.motor = self.every(0.9, self.hums)
        yield self.until(lambda: self.made >= FORKS and not self.forks, 90)
        self.cancel(self.motor)

    def hums(self):
        if self.gap < 330:
            self.sound("motor")

    # ---- the way under the bed

    def lays(self):
        """The next stretch: things to jump over, and then the way splits."""
        n = self.made
        self.made += 1
        for i in range(1 if n == 0 else 2):
            self.lies(self.next + 40 + i * 235, n)
        x = self.next + (300 if n == 0 else 520)
        rule = n // 4
        # never the same way three times
        ups = [f.up for f in self.old[-2:]]
        up = (True, False)[n] if n < 2 else not ups[0] if ups[0] == ups[1] else chance(0.5)
        # after a lost round the first one of every kind shines too
        f = Fork(x, n, up, random.choice(RULES[rule][1]), n < 1 or self.lost_rounds and n % 4 == 0)
        self.forks.append(f)
        self.old.append(f)
        self.next = f.right + 60

    def lies(self, x, n):
        picture, high = LOST[self.count % len(LOST)]
        self.count += 1
        t = Actor(picture, x, LANE - 3, shadow=False, hard=high, passed=False, costs=0 if self.count == 1 else 5, rolls=picture == "toy_pencil")
        self.toys.append(t)
        for off, z in ((-36, 42), (0, 60), (36, 42)):
            self.tufts.append(Actor("tuft", x + off, LANE + 1, z=z, shadow=False, hovers=2, scale=0.7, tint="#ffe9cf"))

    def step(self, dt):
        """One step of running, jumping and landing."""
        t = self.thor
        self.slowed, self.rolls, self.wants = max(0, self.slowed - dt), max(0, self.rolls - dt), max(0, self.wants - dt)
        t.x += self.speed * (0.62 if self.slowed else 1) * dt
        under = 0
        for f in self.forks:
            if f.left - 6 < t.x < f.right + 6 and self.high > TOP - 14:
                under = TOP
        holds = self.held("space") or self.held("up") or self.mouse_down
        if not self.airborne:
            if self.wants and self.mode in ("run", "dark"):
                self.airborne, self.up, self.held_for, self.wants, self.from_ = True, 335, 0, 0, t.x
                self.hops, self.useful = True, False
                self.sound("whoosh")
                self.burst("dust", t, 3)
            elif self.high > under:
                self.airborne, self.up = True, 0
        if self.airborne:
            self.held_for = self.held_for + dt if holds and self.up > 0 and self.held_for >= 0 and self.held_for < 0.27 else -1
            self.high += self.up * dt
            self.up -= (290 if self.held_for >= 0 else 1250) * dt
            # nearly up there is good enough
            for f in self.forks:
                if f.left - 26 < t.x < f.right and TOP - 16 < self.high < TOP and self.up > -160:
                    self.high, self.up = TOP, 0
            if self.up <= 0 and self.high <= under:
                self.high, self.airborne, self.up = under, False, 0
                self.sound("board" if under else "tap")
                self.burst("dust", t, 4)
                self.lands(under)
        t.z = self.high
        t.y = TOYS + 3 if self.high > TOP - 24 and any(f.left - 40 < t.x < f.right + 10 for f in self.forks) else LANE
        t.angle = self.rolls * 720 if self.rolls else 0
        t.picture = "thor_tuck" if self.rolls else "thor_leap" if self.airborne else "thor"
        self.camera = t.x - HERO

    def lands(self, on_top):
        """One hop over nothing is fine. From the second one in a row he only stirs up the dust, and there's a lot of it down here."""
        t = self.thor
        # too early or not high enough still counts as trying
        tried = any(not o.passed and o.x - t.x < 50 for o in self.toys) or any(-40 < t.x - f.left < 70 for f in self.forks)
        if self.hops:
            self.empty = 0 if self.useful or on_top or tried else self.empty + 1
            if self.empty > 1:
                # 10, 40 and then 70, so hopping around all the time never gets anybody a star
                self.minus("Nothing to jump over", min(70, 30 * self.empty - 50))
                self.burst("smoke", (t.x + 12, t.y - 8), 6)
                t.say("Achoo!", 0.7)
        self.hops = False

    def meets(self, dt):
        """What he runs into, what he collects, and whether it was the right way."""
        t = self.thor
        for one in self.toys[:]:
            if one.picture == "toy_pencil" and one.x - t.x < 380:
                one.x -= 46 * dt
            if not one.passed and abs(one.x - t.x) < 24 and self.high < one.hard * 0.75:
                one.passed = self.useful = True
                self.trips(one)
            elif not one.passed and one.x < t.x - 30:
                one.passed = self.useful = True
                if 28 < one.x - self.from_ < 128:
                    self.score += 5
                    self.jumped += 1
                    self.gap = min(260, self.gap + 12)
            if one.x < self.camera - 60 or self.vac and one.passed and one.x < self.vac.x + 96:
                if one.x > self.camera - 40:
                    self.vac.pop(1.05)
                    self.sound("pop")
                self.toys.remove(one)
                one.remove()
        for one in self.tufts[:]:
            if abs(one.x - t.x) < 26 and abs(one.z + 8 - self.high - 30) < 34 and abs(one.y - t.y) < 25:
                self.tufts.remove(one)
                self.useful = True
                self.score += 1
                self.burst("stars", (one.x, one.y - one.z), 2)
                self.sound("pick")
                one.remove()
            elif one.x < self.camera - 30:
                self.tufts.remove(one)
                one.remove()
        for f in self.forks[:]:
            if not f.done and t.x > f.middle:
                f.done = self.useful = True
                self.decides(f, self.high > TOP - 20)
            edge = self.vac.x + 90 if self.vac else self.camera
            for p in f.trail[:]:
                if p.x < edge:
                    f.trail.remove(p)
                    p.remove()
            if f.right < self.camera - 20:
                for one in f.parts():
                    one.remove()
                self.forks.remove(f)

    def decides(self, f, up):
        """Up on the books or past them: only one trail was hers."""
        if up == f.up:
            self.right += 1
            self.row += 1
            self.gets(20 + 10 * min(3, self.row), self.thor)
            self.gap = min(260, self.gap + 45)
            self.blink.alpha = 0.9
        else:
            # the very first one is only there to learn it
            self.minus("Not hers", 30 if f.n else 0)
            self.row = 0
            self.gap -= 80
            self.burst("smoke", (self.thor.x + 30, self.thor.y - self.high - 20), 7)
            ball = Actor("dust_ball", self.thor.x + 60, self.thor.y + 2, z=self.high, shadow=False)
            ball.hop(26)
            self.after(0.9, ball.remove)
            self.thor.say("Achoo!", 1)
            self.sound("sneeze")
            self.slowed = 0.4
            # the next ones of hers shine, so one mistake doesn't turn into three
            for o in self.forks:
                if not o.done and o is not f:
                    o.shows()
                    break
        rule = (f.n + 1) // 4
        if f.n + 1 < FORKS and (f.n + 1) % 4 == 0:
            self.call(RULES[rule][0])
            self.shows(RULES[rule][1][0])

    def shows(self, other):
        """The photo in the corner always has one of hers, and next to it there's one that isn't."""
        if self.photo:
            self.photo.pop(1.3)
            if self.other:
                self.other.remove()
            self.other = Actor("photo", 538, 104, layer="screen", shadow=False)
            self.other.attach(Actor(other, layer="screen", shadow=False), 0, -20)
            self.other.attach(Words("Not hers", color="#a8322c", layer="screen"), 0, -3)
            self.other.pop(1.3)
        self.sound("card")

    def trips(self, one):
        self.gap -= 40
        self.slowed, self.rolls = 0.55, 0.5
        # he jumped too late, or he came down on it, or he didn't jump at all
        what = "Too late" if self.airborne and self.up > 0 else "Too early" if self.airborne or one.x - self.from_ < 200 else "Jump over it"
        self.minus(what, one.costs)
        self.jumped = 0
        self.sound("crate")
        self.shake(3, 0.2)
        one.toss(one.x + 90, LANE - 20, 0.6, 60)

    def chased(self, dt):
        """It cleans, and nothing stops it. It has a red eye, and it isn't even angry."""
        self.near += (self.gap - self.near) * min(1, dt * 2.5)
        v = self.vac
        v.x, v.z = self.thor.x - self.near - 100, abs(math.sin(self.time * 31)) * 1.5
        self.red.x, self.red.y, self.red.shines = v.x + 84, v.y - 30, 46
        if self.near < 44 and self.mode == "run":
            # behind the last trail there's nothing left to clean, so it only stays close to him
            if self.made < FORKS or any(not f.done for f in self.forks):
                self.run(self.caught())
            else:
                self.near = 44

    def caught(self):
        """It sucks in his tail, and he rides backwards for a moment. Nobody ever loses here."""
        self.mode = "caught"
        self.sound("blow")
        self.shake(5, 0.3)
        self.minus("It caught you", 10)
        t = self.time
        while self.time - t < 1.7:
            self.thor.x = self.vac.x + 30 + self.speed * self.dt
            self.thor.y, self.high, self.thor.z = self.vac.y + 1, 48, 48
            self.thor.angle = math.sin(self.time * 14) * 8
            self.camera = self.thor.x - HERO + 30
            self.vac.x += self.speed * self.dt
            yield
        self.thor.angle, self.high, self.up, self.airborne, self.hops = 0, 50, 300, True, False
        self.sound("cork_pop")
        self.gap = self.near = 60
        self.gap = 190
        self.mode = "run"

    # ---- the light goes out

    def light_out(self):
        """She's right there, and nothing is lit but her red heart. He jumps where she jumped."""
        # when it has him at that moment, it lets him go first
        yield self.until(lambda: self.mode == "run")
        self.call()
        for i in range(3):
            self.torch_on = 0
            self.sound("switch")
            yield 0.12 + i * 0.1
            self.torch_on = 1
            yield 0.16
        self.torch_on, self.darkness = 0, 0.97
        self.call("The light is out. Keep going")
        self.sound("breaker")
        self.vac.glide(self.vac.x - 100, self.vac.y, 1)
        v, self.vac = self.vac, None
        self.after(1.2, v.remove)
        yield 0.9
        self.cat = c = Actor("cat_runs", self.thor.x + 330, LANE + 4, shadow=False)
        self.sound("purr")
        self.call("That's her! Jump where she jumps")
        # nobody needs the photos any more
        self.photo.glide(740, 104, 0.5)
        if self.other:
            self.other.glide(700, 104, 0.5)
        yield 0.7
        self.mode, self.speed, self.near, self.gap, self.shelf = "dark", 255 * self.easy, 230, 180, []
        x, self.spots, self.jumped = self.thor.x + 640, [], 0
        for i in range(9):
            self.spots.append([x, False, False])
            x += 330 - i * 14
        self.end = x + 60
        for i, (x, _, _) in enumerate(self.spots):
            self.lies(x, 0)
        yield self.until(lambda: self.thor.x > self.end, 25)
        self.speed, self.mode = 0, None

    def topples(self):
        """Behind him a whole row of big books falls over, one after the other, and it catches up with every mistake."""
        front = self.thor.x - self.near
        while not self.shelf or self.shelf[-1].x < self.thor.x + 190:
            x = self.shelf[-1].x + 62 if self.shelf else self.thor.x - 230
            self.shelf.append(Actor("book_%d" % (len(self.shelf) % 2 + 1), x, 246, shadow=False, fell=False, tint="#8f93c4"))
        self.torch[1].x, self.torch[1].y, self.torch[1].shines = front + 6, 214, 76
        for b in self.shelf[:]:
            if not b.fell and b.x < front:
                b.fell = True
                b.turn(84, 0.3)
                self.sound("book_close")
                self.shake(1.5, 0.12)
            if b.x < self.camera - 210 and len(self.shelf) > 1:
                self.shelf.remove(b)
                b.remove()

    def she_runs(self, dt):
        """She's always a second ahead of him, and where she jumps something red stays in the air."""
        c = self.cat
        c.x += (self.thor.x + 262 - c.x) * min(1, dt * 3)
        k = min(((c.x - x) / 105 for x, _, _ in self.spots), key=abs)
        c.z = max(0, 1 - k * k) * 74
        c.angle = clamp(k * 16, -16, 16) if abs(k) < 1 else 0
        self.red.x, self.red.y, self.red.shines = c.x + 84, c.y - 62 - c.z, 78 + 6 * math.sin(self.time * 12)
        todo = [s for s in self.spots if s[0] > self.thor.x - 20]
        if todo:
            self.torch[0].x, self.torch[0].y, self.torch[0].shines = todo[0][0], LANE - 42, 44 if c.x > todo[0][0] else 0

    # ---- the corner where she lives

    def nest(self):
        """She has four kittens, and the heart is the only warm thing down here."""
        self.call()
        for one in self.toys + self.tufts + self.shelf:
            one.remove()
        self.toys, self.tufts, self.shelf = [], [], []
        x = self.camera
        self.thor.picture = "thor_belly"
        self.thump_ = self.thor.glide(x + 96, LANE, 0.4)
        self.cat.glide(x + 760, self.cat.y, 0.4)
        yield 0.6
        self.cat.remove()
        self.thor.picture, self.thor.angle, self.high, self.thor.z = "thor", 0, 0, 0
        self.torch[0].shines = 0
        self.home = x
        self.mom = Actor("cat_open", x + 452, 296, shadow=False)
        self.heart = Actor("red_heart", x + 440, 280, shadow=False)
        self.red.x, self.red.y = x + 440, 256
        self.torch[1].shines = 0
        self.kids = [Actor("kitten_asleep", x + a, b, shadow=False) for a, b in ((396, 284), (418, 292), (470, 294), (500, 286))]
        self.darkness = 0.84
        self.sound("purr")
        self.mode, self.open_, since = "sneak", False, self.time
        self.hissed = 0
        while self.thor.x < x + 296 and self.time - since < 13:
            self.open_ = not self.open_
            self.mom.picture = "cat_open" if self.open_ else "cat_shut"
            self.call("Stand still when she looks", "Her eyes are open. Wait" if self.open_ else "Her eyes are shut. Hold %s" % ("the button on the right" if self._mousy else "right"))
            if self.open_:
                self.mom.pop(1.01)
            self.looks_since = self.time
            till = self.time + (1.0 if self.open_ else 1.6)
            while self.time < till and self.thor.x < x + 296:
                self.shut_soon = not self.open_ and till - self.time < 0.4
                if till - self.time < 0.25:
                    self.mom.picture = "cat_half"
                yield
        self.mode = None
        if self.thor.x >= x + 290:
            self.gets(60, self.thor)
        self.mom.picture = "cat_open"

    def sneaks(self, dt):
        moves = self.held("right") or self.held("space") or (self.mouse_down and self.mouse)
        if moves and self.hissed <= 0:
            self.thor.x += 74 * dt
            # nobody stops in the same moment
            if self.open_ and self.time - self.looks_since > 0.3 + 0.1 * self.lost_rounds:
                self.hissed = 0.7
                self.minus("She saw you", 10)
                self.mom.wiggle()
                self.mom.say("Hsss!", 0.7)
                self.sound("blow")
                self.thor.glide(max(self.home + 60, self.thor.x - 40), LANE, 0.3)
        self.hissed -= dt

    def ride(self):
        """The vacuum is warm on top, and that changes everything."""
        x = self.home
        self.sound("motor")
        self.call("The vacuum found her kittens")
        self.vac = v = Actor("vacuum", x - 120, 292, shadow=False)
        self.motor = self.every(0.9, self.sound, "motor")
        self.vac.say("RRRRR", 1.2)
        self.mom.say("Hsss!", 1)
        self.mom.glide(x + 474, 250, 0.7)
        self.heart.glide(x + 462, 251, 0.7)
        for one, a in zip(self.kids, (420, 446, 508, 538)):
            one.glide(x + a, 262, 0.7)
        self.shake(3, 0.5)
        yield v.glide(x + 130, 292, 0.9)
        k = self.kids.pop(0)
        k.picture = "kitten"
        yield k.toss(v.x + 60, v.y + 1, 0.5, 60, z=52)
        k.say("Warm!", 1.2)
        self.on_top = [k]
        yield 0.3
        yield self.thor.toss(v.x - 6, v.y + 1, 0.4, 50, z=52)
        self.call("Drive to her kittens and pick them up", "1 of 4")
        for i, one in enumerate(self.kids):
            one.picture, one.wait, one.way = "kitten_runs", 0.3 + i * 0.3, 0
        self.mode, self.until_, self.picked = "ride", self.time + 13, self.time - 9
        self.darkness = 0.55
        yield self.until(lambda: not self.kids, 14)
        self.mode = None
        self.call()
        h = self.heart
        yield h.toss(v.x + 20, v.y + 2, 0.5, 40, z=56)
        yield self.mom.toss(v.x - 10, v.y - 1, 0.6, 70, z=44)
        self.mom.picture = "cat_shut"
        v.thump(4)
        self.sound("purr")
        yield 0.8
        self.cancel(self.motor)

    def drives(self, dt):
        v = self.vac
        v.steer(260, (self.home + 100, 262, self.home + 545, 293))
        for i, one in enumerate(self.on_top):
            one.x, one.y, one.z = v.x + (60, -58, 34, -84)[i], v.y + 1, 52
        self.thor.x, self.thor.y, self.thor.z = v.x - 8, v.y + 2, 50
        self.red.x, self.red.y, self.red.shines = v.x + 84, v.y - 30, 110
        for one, x, r in zip(self.torch, (440, 610, 200), (150, 120, 130)):
            one.x, one.y, one.shines = self.home + x, 262, r
        for one in self.kids[:]:
            far = math.sqrt((one.x - v.x) ** 2 + (one.y - v.y) ** 2 * 4)
            if far < 78 or self.time > self.until_:
                self.kids.remove(one)
                one.picture = "kitten"
                self.on_top.append(one)
                if far < 78:
                    self.gets(40, one)
                    self.picked = self.time
                self.sound("cloth")
                self.call("Drive to her kittens and pick them up", "%d of 4" % len(self.on_top))
                continue
            one.wait -= dt
            if one.wait < 0 and far < 170:
                # they run away, stop and look at it again
                one.way = one.way or random.choice((-1, 1))
                one.x = clamp(one.x + (1 if one.x > v.x else -1) * 120 * dt, self.home + 20, self.home + 620)
                one.y = clamp(one.y + one.way * 40 * dt, 264, 292)
                if one.wait < -0.7:
                    one.wait, one.way = 0.8, 0

    # ---- the morning

    def last_part(self):
        """His heart goes back in, and six stitches close the seam, two and two like a heart beats."""
        self.call()
        x = self.camera
        for one in (self.vac, self.mom, self.heart, self.thor) + tuple(self.on_top):
            one.glide(one.x + 700, one.y, 0.9)
        self.sound("motor")
        yield 0.9
        self.darkness = 0
        self.torch_on = 0
        self.mine.shines = self.red.shines = 0
        for b in self.beasts:
            b.go()
        self.beasts = []
        bed = [Actor("bed_day", x + 320, -60, layer="floor", shadow=False), Actor("giant_shut", x + 280, -174, shadow=False), Actor("giant_belly", x + 292, -68, shadow=False)]
        for one, y in zip(bed, (342, 228, 334)):
            one.glide(one.x, y, 0.8)
        yield 0.85
        self.heart.x, self.heart.y, self.heart.z = x + 118, 300, 70
        self.thor.x, self.thor.y, self.thor.z = x + 118, 294, 0
        self.hole = Actor("hole", x + 292, 335, z=47, shadow=False)
        self.thor.picture = "thor"
        yield self.heart.toss(x + 292, 336, 0.5, 60, z=62)
        self.sound("mat")
        yield self.heart.grow(0.7, 0.2)
        # from here on it's in the picture of the rip, and that one closes a bit more with every stitch
        self.heart.remove()
        self.hole.picture, self.hole.z = "rip-0", 44
        self.hole.pop(1.08)
        self.call("Press when the needle is on a dot")
        # the needle goes along the seam that's painted on his belly
        self.rip = Rip(path([(-47, -4), (-24, -1), (0, 0), (24, -1), (47, -4)], x + 292, 255.5), [0, 0.8, 2.4, 3.2, 4.8, 5.6], 0.66 + 0.08 * min(3, self.lost_rounds))
        self.tip.remove()
        self.tip = KeyPlate("space", "Sew", None, x + 412, 278)
        self.mode, since = "sew", self.time
        yield self.until(lambda: self.rip.done, 15 + 2 * self.lost_rounds)
        self.mode = None
        self.tip.show()
        self.call()
        # one pull at the thread, and it's shut
        for i in (64, 65):
            self.hole.picture = "rip-%d" % i
            yield 0.08
        self.rip.go()
        self.hole.remove()
        # it beats by itself again, and with every beat there's more of the sun
        glow = Actor("glow", x + 292, 440, shadow=False, tint="#ff5a40", alpha=0.7)
        face, belly = bed[1], bed[2]
        for d in self.rip.dots:
            for one in d.threads:
                # the stitches are his now, so they go up and down with his belly
                belly.attach(one, one.x - belly.x, one.y - one.z - belly.y)
        for i in range(3):
            self.sound("heartbeat")
            glow.pop(1.2)
            self.shake(1.5, 0.1)
            yield belly.grow(1.03, 0.12)
            yield belly.grow(1, 0.16)
            yield 0.14
        glow.remove()
        face.picture = "giant_face"
        eyes = [Actor("giant_pupil", face.x + a, 229, z=95, shadow=False) for a in (-49, 51)]

        def looks(x, y, seconds):
            # the white of his eyes is 103 over the bottom of his face, and the pupils stay in it
            for one, a in zip(eyes, (-49, 51)):
                dx, dy = x - face.x - a, y - 125
                far = math.sqrt(dx * dx + dy * dy) or 1
                one.z = 95 - dy / far * 7
                one.glide(face.x + a + dx / far * 7, one.y, seconds)

        looks(self.thor.x, 250, 0.01)
        self.sound("win")
        self.burst("confetti", (x + 140, 60), 20)
        self.burst("confetti", (x + 480, 60), 20)
        v = self.vac
        v.x, v.y = x - 180, 346
        self.mom.x, self.mom.y, self.mom.z, self.mom.picture = v.x - 6, 345, 46, "cat_shut"
        small, *others = self.on_top
        for one, a in zip(others, (-70, 70, 92)):
            one.x, one.y, one.z = v.x + a, 347, 52
            one.glide(one.x + 1100, one.y, 3)
        for one in (v, self.mom):
            one.glide(one.x + 1100, one.y, 3)
        self.sound("motor")
        small.x, small.y, small.z, small.picture = x + 60, 348, 60, "kitten_runs"
        yield 1
        looks(face.x + 2, 150, 0.5)
        yield small.toss(face.x + 2, 232, 0.8, 60, z=76)
        small.picture = "kitten_asleep"
        small.say("Purr", 2)
        self.sound("purr")
        yield 1.3
        for one in eyes:
            one.remove()
        won = self.score >= self.goals[0]
        face.picture = "giant_happy" if won else "giant_shut"
        yield 0.7
        self.finish("His heart is back!" if won else "The stitches are still loose", "You followed the right prints %d times." % self.right)

    # ---- his hands

    snapped, lit, photo, torch_on, motor, old, spots, end, home, open_, hissed, shut_soon, slips = False, 0, None, 0, None, (), (), 0, 0, False, 0, False, 0
    looks_since = 0
    mom, heart, on_top, until_, shelf, from_ = None, None, (), 0, (), 0

    def press(self, key):
        if key in ("space", "enter", "up"):
            self.hit()

    def click(self, x, y, thing):
        self.hit()

    def hit(self):
        if self.mode == "photo":
            self.snapped = True
        elif self.mode in ("run", "dark"):
            self.wants = 0.16
        elif self.mode == "sew":
            self.sews()

    def sews(self):
        what = self.rip.press()
        if what in ("neat", "good"):
            self.gets(20 if what == "neat" else 15, self.thor)
            self.sound("stitch")
            self.shake(2, 0.1)
            self.hole.picture = "rip-%d" % self.rip.stitched
            self.hole.pop(1.05)
        else:
            ways = [self.rip.late(d) for d in self.rip.dots if d.got < self.rip.need]
            near = min(ways, key=abs) if ways else 0
            self.minus("Too early" if near < 0 else "Too late", 10)

    def gets(self, points, at):
        """Points that always count the same, however many came before."""
        self.score += points
        self.slips = 0
        self.float("+%d" % points, at, "good")
        self.burst("stars", at)
        self.sound("right")

    def minus(self, why, points):
        """What was wrong, and it stands higher than the key so he can read both."""
        # one slip never takes away a star he already has, but two in a row can
        safe = 0 if self.slips else max([0] + [goal for goal in self.goals if goal <= self.score])
        self.slips += 1
        points = min(self.score - safe, points)
        self.thor.wiggle()
        self.bad(None, None, points)
        # words stay where they are and he runs on, so they start a bit in front of him, and while he sews they're next to the needle
        t, ahead = self.thor, self.speed * 0.5 if self.mode in ("run", "dark", "caught") else 0
        at = (self.tip.x, self.tip.y - 34) if self.mode == "sew" else (t.x + ahead, t.y - t.z - 98)
        self.float("%s -%d" % (why, points) if points else why, at, "bad")

    # ---- every step

    def update(self, dt):
        if self.mode in ("run", "dark"):
            if self.mode == "run":
                self.speed = min(260, 200 + 60 * self.made / FORKS) * self.easy
                if self.made < FORKS and self.thor.x + 560 > self.next:
                    self.lays()
            self.step(dt)
            self.meets(dt)
        if self.vac and self.mode in ("run",):
            self.chased(dt)
        if self.mode == "dark":
            self.near += (self.gap - self.near) * min(1, dt * 2)
            if self.gap < 70:
                # one of them hits him on the head, and he runs a bit faster
                self.gap = 170
                self.minus("Bonk", 10)
                self.sound("board")
            self.she_runs(dt)
            self.topples()
        elif self.mode == "sneak":
            self.sneaks(dt)
        elif self.mode == "ride":
            self.drives(dt)
        elif self.mode == "sew":
            self.rip.step(dt)
        elif self.mode == "follow":
            if self.held("right") or self.mouse_down or self.time % 100 > 1e9:
                self.thor.x += 190 * dt
                # up over the hill that is his belly and down again
                self.thor.z = 74 * max(0, 1 - ((self.thor.x - 292) / 150) ** 2)
        self.shines(dt)
        self.walks_by(dt)
        self.hints()

    def hints(self):
        """The key he needs next hangs over his head. He knows how to jump after three good ones, and it comes back when he trips."""
        t, tip = self.thor, self.tip
        if self.mode in ("run", "dark"):
            todo = [(o.x - t.x, 58, "Jump") for o in self.toys if not o.passed and o.x - t.x > 30] if self.jumped < 3 else []
            # up on the books only when her prints shine already, or it would tell him which way is right
            todo += [(f.left - t.x, 92, "Hold to jump high") for f in self.forks if f.helps and f.up and not f.done and f.left > t.x]
            far, best, word = min(todo) if todo else (999, 0, "")
            if far < 330 and not self.airborne and not self.high and not self.slowed:
                tip.show("space", word, now=far < best + 0.3 * self.speed)
            else:
                tip.show()
        elif self.mode == "sneak":
            if self.open_ or self.shut_soon:
                tip.show()
            else:
                tip.show("right", "Walk")
        elif self.mode == "ride":
            if self.kids and self.time - self.picked > 3:
                # the way to the one that's closest to him
                v = self.vac
                one = min(self.kids, key=lambda k: abs(k.x - v.x) + 2 * abs(k.y - v.y))
                tip.show("left" if one.x < v.x else "right", "Drive")
            else:
                tip.show()
        elif self.mode == "sew":
            tip.show("space", "Sew", now=any(abs(self.rip.late(d)) < self.rip.WIDE and d.got < self.rip.need for d in self.rip.dots))
        elif self.mode in ("caught", None):
            tip.show()

    def shines(self, dt):
        """His flashlight, and what else gives light down here."""
        t = self.thor
        self.mine.x, self.mine.y, self.mine.shines = t.x + 6, t.y - t.z - 34, 62 if self.mode in ("run", "caught", "dark", "sneak") else 0
        if self.mode in ("run", "caught"):
            for i, one in enumerate(self.torch):
                one.x, one.y = t.x + (120, 240, 380)[i], 238 - self.high * 0.3
                one.shines = (66, 96, 122)[i] * self.torch_on
        on = self.mode in ("run", "caught")
        self.cone.y, self.cone.alpha = t.y - t.z - 26, 0.5 * self.torch_on if self.mode == "run" and not self.rolls else 0
        self.lamp.x, self.lamp.y, self.lamp.z, self.lamp.alpha = t.x + 22, t.y + 1, t.z + 19, 1 if on and not self.rolls else 0
        self.blink.x = self.camera + 610
        self.blink.alpha = max(0, self.blink.alpha - dt * 1.4)

    def walks_by(self, dt):
        """Our old big animals sit in the dark, and their eyes go after him."""
        if self.mode not in ("run", "dark", "caught"):
            return
        if not self.beasts or self.beasts[-1].at - self.camera * 0.7 < 260:
            kind = BEASTS[self.beast_n % len(BEASTS)]
            self.beast_n += 1
            b = Toy(kind, 0, 236, tint=NIGHT)
            b.loose = 0
            if b.part:
                b.part.tint = NIGHT
            b.at = self.camera * 0.7 + 800
            self.beasts.append(b)
        for b in self.beasts[:]:
            b.x = b.at + self.camera * 0.3
            b.look(self.thor.x, self.thor.y - self.thor.z - 30, dt)
            if b.x < self.camera - 150:
                b.go()
                self.beasts.remove(b)

    def demo(self):
        self.trying = True
        yield 1.2
        while True:
            t, hers = self.thor, [f for f in self.forks if not f.done and f.left > self.thor.x]
            near = [o for o in self.toys if not o.passed and 40 < o.x - t.x < 84]
            if hers and hers[0].up and hers[0].left - t.x < 100:
                yield self.hold("space", 0.3)
            elif near and not self.airborne:
                yield self.tap("space")
            yield 0.03
