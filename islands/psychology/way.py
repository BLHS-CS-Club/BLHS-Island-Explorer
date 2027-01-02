"""How Thor gets through his own head. On a Way he jumps from cell to cell, on a Lane he hops from gap to gap."""
import math
import random

from minigame import Actor, Line, Words, clamp

FAST = 470        # how far he flies in a second
REACH = 40        # a cell catches him this far from its middle
MIDDLE = 11       # and this close is right in the middle
BACK = 0.4        # seconds until he's back when he missed
HELP = 2          # after so many misses on one cell his arm stays where it should be
HASTY = 6         # and that many misses are somebody who only taps
SEEN = 0.055      # what he sees on the screen is this old, so that's where the arm was when he pressed
HIT = 0.13        # in a lane he may press this much too early or too late, and more as long as it's slow
PATIENT = 1.8     # whoever hasn't pressed for so long gets an arm that stops at the next cell
SOON = 0.25       # so long before the right moment the key over the next cell gets bright
KNOWS = 4         # after so many right ones in a row he knows the key, and it only comes back when he needs it
TAIL = 25, 27            # and his tail round this one
ARM, PAW, TIP = (-7, 15), 66, 100      # his arm turns round this spot in its picture. so far away his paw ends, and so far the light in it reaches


class Cell:
    """A nerve cell. It's a bare tree with an arm, and it blooms when he lands on it."""

    def __init__(self, place, x, y, kind="sway", lead=0.5, swing=50, turn=2, tree=None):
        self.x, self.y = x, y
        self.kind = kind        # sway: its arm goes there and back. round: it goes all the way round. big: he has to push it
        self.lead = lead        # this long after he lands the arm points at the next cell, and that's what makes the rhythm
        self.swing = swing
        self.turn = turn
        self.lit = False
        self.place = place
        self.bare = tree or place.tree
        self.tree = None

    def grow(self):
        """The tree only comes when he gets close to it."""
        if not self.tree:
            self.tree = self.place.add(Actor(self.bare, self.x, self.y, joint="middle", layer="floor", shadow=False, swings=3))

    def bloom(self):
        self.lit = True
        self.tree.picture = self.bare + "_bloom"
        self.tree.alpha = 1
        self.tree.tint = None

    def wither(self):
        self.lit = False
        self.tree.picture = self.bare


class Arm:
    """His arm. It goes round, and a beam of light comes out of his paw, so nobody has to guess where he would fly."""

    def __init__(self, place):
        self.arm = place.add(Actor("arm", joint=ARM, shadow=False, alpha=0))
        self.beam = place.add(Line([], "#fff3bd", 2, alpha=0))
        self.tip = place.add(Actor("gold_spark", joint="middle", shadow=False, alpha=0))

    def points(self, x, y, way):
        """He sits at x and y, and that's the way it points."""
        dx, dy = math.cos(math.radians(way)), math.sin(math.radians(way))
        self.arm.x, self.arm.y, self.arm.angle = x, y - 0.5, way
        self.beam.points = [(x + dx * PAW, y + dy * PAW), (x + dx * TIP, y + dy * TIP)]
        self.tip.x, self.tip.y = x + dx * TIP, y + dy * TIP
        self.arm.alpha = self.beam.alpha = self.tip.alpha = 1

    def hide(self):
        self.arm.alpha = self.beam.alpha = self.tip.alpha = 0


class Way:
    """A row of cells. He sits on one, its arm goes round, and he flies wherever it points when he presses."""

    def __init__(self, place, cells, skips=True, ahead=5, rests=()):
        self.place, self.game = place, place.game
        self.cells = cells
        self.ahead = ahead      # so many trees stand there at once
        self.skips = skips      # he may jump over a cell and land on the one after it
        self.rests = rests      # so many seconds the arm stays at the next cell, for the first few of them
        self.rested = 0
        self.waits = False      # his arm has stopped for him
        self.on = 0
        self.age = 0            # how long the arm has been going
        self.flies = None       # the way he flies, while he's in the air
        self.out = 0            # seconds until he's back
        self.tries = 0
        self.fair = 0           # how often he missed this one although he took his time
        self.sure = False       # he flies right at the next one
        self.late = False       # if he pressed too late the last time, or too early
        self.reach = REACH
        self.charge = 0
        self.done = False
        self.stuck = False      # True while he has to wait for something
        self.arm = Arm(place)
        self.ring = place.add(Actor("gap_ring", joint="middle", shadow=False))
        self.dark = False       # True while nobody can see where the next one is
        self.line = place.add(Line([], "#ffd97a", 2, layer="floor"))
        self.number = place.add(Words("", 0, 0, size=2, color="#fff6d8", plate=True, alpha=0))
        self.game.thor.x, self.game.thor.y = cells[0].x, cells[0].y
        self.game.thor.alpha = 1
        self.game.light.lands()
        self.light(cells[0], False)
        self.aims()

    @property
    def cell(self):
        return self.cells[self.on]

    @property
    def next(self):
        return self.cells[min(self.on + 1, len(self.cells) - 1)]

    def points(self, age):
        """Where the arm points when it's that old. After lead seconds it's right at the next cell."""
        c, to = self.cell, self.next
        goal = math.degrees(math.atan2(to.y - c.y, to.x - c.x))
        # it slows down where it has to go, so there's time to see it and press
        part, slow = (age - c.lead) / c.turn, self.game.lingers
        side = math.sin(part * 2 * math.pi)
        if c.kind == "sway":
            return goal + c.swing * side * (slow + (1 - slow) * side * side)
        return goal + 360 * part - (1 - slow) * side * 57.3

    def into(self):
        """In how many seconds it points at the next cell. Right after that it's a little under 0."""
        return ((self.cell.lead - self.age + 0.4) % self.again() - 0.4) / self.game.easy

    def again(self):
        """It points there every so many seconds."""
        return self.cell.turn / 2 if self.cell.kind == "sway" else self.cell.turn

    def press(self):
        if self.done or self.flies or self.out > 0 or self.stuck:
            return
        c = self.cell
        if c.kind == "big":
            return self.push(c)
        self.late = (c.lead - self.age) % self.again() > self.again() / 2
        way = math.radians(self.points(self.age - SEEN * self.game.easy))
        self.flies = math.cos(way), math.sin(way)
        x, y = self.next.x - c.x, self.next.y - c.y
        self.sure = self.flies[0] * x + self.flies[1] * y > 0 and abs(x * self.flies[1] - y * self.flies[0]) < self.reach
        self.went = 0
        self.arm.hide()
        self.game.light.leaps(*self.flies)
        self.game.sound("whoosh")

    # ---- a cell that only lets go when it has had enough

    def push(self, c):
        """Every press is worth three, and at -55 it lets go. Never a little, always all of it."""
        self.charge += 1
        self.idle = 0
        c.tree.scale = 1 + 0.05 * self.charge
        self.game.light.pumps(self.charge % 2)
        self.game.thor.pop(1.15)
        self.game.sound("pushes")
        self.game.burst("sparks", (c.x, c.y - 10), 4)
        self.told(c)
        if self.charge >= c.swing:
            self.number.alpha = 0
            self.charge = 0
            c.tree.scale = 1
            self.game.shake(3, 0.2)
            self.place.fired(c)
            if self.on == len(self.cells) - 1:
                self.done = True
                return
            to = self.next
            far = math.sqrt((to.x - c.x) ** 2 + (to.y - c.y) ** 2)
            self.flies = (to.x - c.x) / far, (to.y - c.y) / far
            self.went = 0
            self.game.light.leaps(*self.flies)

    def aims(self):
        """A ring hangs where he has to go."""
        self.ring.x, self.ring.y = self.next.x, self.next.y
        self.ring.alpha = 0 if self.done or self.dark or self.cell.kind == "big" else 1
        self.ring.pop(1.5)

    def hints(self):
        """The key hangs at the next cell, because that's where he looks. It's pale until it's time."""
        tip, c, to = self.game.tip, self.cell, self.next
        if self.done:
            tip.show()
        elif c.kind == "big":
            tip.x, tip.y = c.x, c.y + 82
            tip.show("space", "Press fast")
        elif self.flies or self.out > 0 or self.stuck or self.dark or self.game.knows >= KNOWS and self.game.light.sat < 3:
            tip.show()
        else:
            tip.x, tip.y = to.x, to.y + (-46 if to.y > 200 else 72)
            tip.show("space", "Jump", now=self.age == c.lead or -0.2 < self.into() < SOON)

    def told(self, c):
        self.number.text = "-%d mV" % round(70 - 15 * self.charge / c.swing)
        self.number.x, self.number.y, self.number.alpha = c.x, c.y - 48, 1

    # ---- every step

    def update(self, dt):
        if self.done:
            return
        thor, c = self.game.thor, self.cell
        if self.flies:
            return self.fly(dt)
        if self.out > 0:
            self.out -= dt
            if self.out > 0:
                long, x, y = self.fell
                part = 1 - self.out / long
                thor.x, thor.y = x + (c.x - x) * part, y + (c.y - y) * part - math.sin(part * math.pi) * 28
                return self.game.light.tumbles(part, x > c.x)
            thor.x, thor.y = c.x, c.y
            self.game.light.lands()
            thor.pop(1.3)
            self.age = c.lead - (0 if self.fair >= HELP else max(0.7, c.lead * 0.8))
            self.rested = 0
            self.waits = False
        self.age += dt * self.game.easy
        thor.x += (c.x - thor.x) * min(1, dt * 20)
        thor.y += (c.y - thor.y) * min(1, dt * 20)
        self.game.light.rests(dt)
        if c.kind == "big":
            self.idle += dt
            if self.idle > 0.7 and self.charge > 0:
                self.idle = 0.2
                self.charge -= 1
                self.told(c)
            return
        rest = self.rests[self.on] if self.on < len(self.rests) else 0
        # the first time it only goes by. after that it has to come from the front again, and then it stays
        part = (self.age - c.lead) % self.again()
        if self.game.light.sat > PATIENT - 0.4 * min(2, self.game.lost_rounds) and self.age > c.lead and part < 0.1:
            self.age, self.waits = c.lead, True
        if self.waits or rest > self.rested and self.age > c.lead:
            self.age = c.lead
            self.rested += dt
        if (self.fair >= HELP - min(1, self.game.lost_rounds) or self.tries >= HASTY) and self.age > c.lead:
            self.age = c.lead       # he really tried twice, and now his arm waits for him. whoever only taps never gets this far
        self.arm.points(c.x, c.y, self.points(self.age))

    def fly(self, dt):
        thor, step = self.game.thor, FAST * dt
        thor.x += self.flies[0] * step
        thor.y += self.flies[1] * step
        self.went += step
        self.game.light.leave()
        for n in range(self.on + 1, min(self.on + (4 if self.skips else 2), len(self.cells))):
            to = self.cells[n]
            x, y = to.x - thor.x, to.y - thor.y
            if x * x + y * y < (self.reach if n == self.on + 1 else REACH) ** 2:
                return self.land(n, abs(x * self.flies[1] - y * self.flies[0]) < MIDDLE)
            if to.kind == "big":
                break
        lost = self.place.bumps(thor)
        if lost or self.went > 215 or not 34 < thor.y < 312:
            self.miss(lost or BACK)

    def land(self, n, middle):
        game, c = self.game, self.cells[n]
        if self.tries == 0:
            game.easy = min(1.35, game.easy * 1.02)
        self.on, self.flies, self.tries, self.reach = n, None, 0, REACH
        self.age = self.idle = self.fair = self.rested = 0
        self.waits = False
        game.knows += 1
        game.light.lands()
        game.light.glad = middle
        self.light(c, middle)
        if c.kind == "big":
            self.told(c)
        if n == len(self.cells) - 1 and c.kind != "big":
            self.done = True
        self.aims()
        self.place.lands(c, n)

    def light(self, c, middle):
        game, on = self.game, self.on
        # only what's close to him is there, so a slow computer has less to do
        for one in self.cells[on:on + self.ahead]:
            one.grow()
        for one in self.cells[max(0, on - 7):max(0, on - 3)]:
            if one.tree:
                one.tree.remove()
        c.bloom()
        c.tree.pop(1.22)
        self.line.add(c.x, c.y)
        game.petals.puff(c.x, c.y, 6, 110)
        if middle:
            game.petals.puff(c.x, c.y, 6, 170)
            game.middle(c)
        game.hit()

    def miss(self, lost):
        """He tumbles back to the last cell. After that everything is a little easier."""
        game, thor = self.game, self.game.thor
        game.easy = max(0.65, game.easy * 0.9)
        game.burst("sparks", (thor.x, thor.y), 8)
        game.missed()
        game.knows = 0
        if lost == BACK:
            # over his head. short words are twice as big
            game.float("Late!" if self.late else "Early!", (self.cell.x, self.cell.y - 56))
            if game.pause > 1:          # he took his time. somebody who taps along never does
                self.fair += 1
        self.flies, self.out, self.fell = None, lost, (lost, thor.x, thor.y)
        self.tries += 1
        self.reach = min(REACH * 1.75, self.reach * 1.2)
        self.place.misses(self.next)

    def shorten(self):
        """The last cell is the next one now, because he's been in here long enough."""
        last, c = self.cells[-1], self.cell
        for c2 in self.cells[self.on + 1:-1]:
            if c2.tree:
                c2.tree.remove()
        self.cells = self.cells[:self.on + 1] + [last]
        last.x, last.y = c.x + 130, clamp(c.y + random.choice((-34, 34)), 116, 232)
        if last.tree:
            last.tree.remove()
            last.tree = None
        last.grow()
        last.tree.pop(1.4)
        self.aims()


class Lane:
    """A nerve with sleeves on it. He hops from gap to gap, and every right press makes him faster."""

    def __init__(self, place, x, y, many, slow, best, apart=84, down=False):
        self.place, self.game = place, place.game
        self.x, self.y, self.many, self.apart, self.down = x, y, many, apart, down
        self.slow, self.best = slow, best
        self.long = slow        # seconds for one hop
        self.n, self.part = 0, -1.0      # he's between gap n and the next one, and that's how far. he starts a little before the first
        self.right = [True] + [False] * (many + 1)
        self.open = False       # he has just landed and may still press
        self.good = self.hits = 0
        self.done = False
        self.beads = [place.add(Actor("bead", x, y, joint="middle", layer="floor", shadow=False, angle=90 if down else 0)) for i in range(6 if down else 9)]
        self.thread = place.add(Line([(x, y - 80), (x, y + 560)] if down else [(x - 60, y), (x + (many + 6) * apart, y)], "#f0cf86", 3, layer="floor"))
        self.gap = place.add(Actor("gap_ring", x + apart, y, joint="middle", shadow=False))
        self.move()

    def near(self):
        """So many seconds he may be off. While it's slow that's a lot more."""
        return max(HIT, self.long * (0.36 + 0.05 * min(2, self.game.lost_rounds)))

    def hints(self):
        """The key goes along with the ring."""
        tip = self.game.tip
        if self.done or self.game.knows >= KNOWS + 2:
            return tip.show()
        tip.x, tip.y = (self.x + 64, self.gap.y + 12) if self.down else (self.gap.x, self.y + 58)
        tip.show("space", "", now=self.into() < self.near() and not self.right[self.n + 1])

    def into(self):
        """In how many seconds he's at the next gap."""
        return (1 - self.part) * self.long

    def ago(self):
        """How many seconds ago he was at the last one."""
        return self.part * self.long

    def press(self):
        if self.done:
            return
        if self.open and self.ago() < self.near() and not self.right[self.n]:
            self.hit(self.n)
        elif self.into() < self.near() and not self.right[self.n + 1]:
            self.hit(self.n + 1)
        else:
            self.game.missed()
            self.trip()

    def hit(self, n):
        self.right[n] = True
        self.good += 1
        self.game.knows += 1
        self.long = max(self.best, self.long * 0.88)
        self.game.sound("bead")
        self.gap.pop(1.6)
        self.place.gap(self, n)

    def trip(self):
        """Too early or not at all. He rolls over the next sleeve, and that's slow."""
        self.long = min(self.slow, self.long * 1.22)
        self.game.knows = 0
        self.game.thor.wiggle()

    def update(self, dt):
        if self.done:
            return
        self.part += dt / self.long
        if self.part >= 1:
            self.part -= 1
            self.n += 1
            self.open = True
            if self.right[self.n]:
                self.game.petals.puff(self.game.thor.x, self.game.thor.y, 2, 80)
            if self.n >= self.many:
                self.done = True
        if self.open and self.ago() > self.near():
            self.open = False
            if not self.right[self.n]:
                self.trip()
        self.move()

    def move(self):
        thor, part = self.game.thor, max(0, self.part)
        high = 4 * part * (1 - part)
        if self.down:
            # he falls and the shaft goes up past him, so he stays where he is on the screen
            at = self.n + part
            # and he runs down it head first, once on this side and once on the other, always with his paws on it
            side = math.sin(at * math.pi)
            thor.x, thor.y = self.x + side * 42, self.y + 8 * high
            self.game.light.leaps(math.cos(at * math.pi) * 0.5, 1, None if self.right[self.n] else "light_glide", side < 0)
            for i, bead in enumerate(self.beads):
                bead.y = self.y + ((i + 0.5 - at + 2) % 6 - 2) * self.apart
            self.gap.x, self.gap.y = self.x, self.y + (1 - part) * self.apart
        else:
            thor.x = self.x + (self.n + part) * self.apart
            thor.y = self.y - 20 - 30 * high * (1 if self.right[self.n] else 0.15)
            # a leap from gap to gap, and when he missed one he slides over the sleeve on his belly
            if not self.right[self.n]:
                self.game.light.leaps(1, 0, "light_glide")
            elif 0.12 < part < 0.86:
                self.game.light.leaps(1, 1.3 * part - 0.65)
            else:
                self.game.light.leaps(1, 0, "light_duck")
            self.gap.x = self.x + (self.n + 1) * self.apart
            # the same nine sleeves all the way, and the ones he got right are lit
            for i, bead in enumerate(self.beads):
                k = self.n - 3 + (i - self.n + 3) % 9
                bead.x = self.x + (k + 0.5) * self.apart
                bead.tint = "#ffdc8c" if 0 <= k < self.n and self.right[k + 1] else None
        self.game.light.leave()


class Petals:
    """What flies off a cell when it blooms. It's always the same few petals, so nobody has to make new ones."""

    def __init__(self, many=15):
        self.all = [Actor(random.choice(("petal", "blossom")), 0, -90, joint="middle", layer="air", shadow=False, alpha=0) for _ in range(many)]
        self.turn = 0

    def puff(self, x, y, many, fast):
        start = random.random()
        for k in range(many):
            p = self.all[self.turn]
            self.turn = (self.turn + 1) % len(self.all)
            a = (k + start) * 2 * math.pi / many
            p.x, p.y, p.life = x + math.cos(a) * 20, y + math.sin(a) * 20, 1
            p.dx, p.dy = math.cos(a) * fast, math.sin(a) * fast - 20

    def update(self, dt):
        for p in self.all:
            if getattr(p, "life", 0) > 0:
                p.life -= dt * 1.1
                p.dx *= 1 - 2.2 * dt
                p.dy += (60 - p.dy) * 1.6 * dt
                p.x += p.dx * dt
                p.y += p.dy * dt
                p.angle += 200 * dt
                p.alpha = clamp(p.life * 2, 0, 1)


class Drift:
    """Small things that are always on their way behind the cells: sparks, leaves in the wind, petals."""

    def __init__(self, place, pictures, many, dx, dy, spin=0, alpha=0.9):
        self.game, self.dx, self.dy, self.spin = place.game, dx, dy, spin
        self.turn = 0
        self.all = []
        for i in range(many):
            a = place.add(Actor(random.choice(pictures), place.start + i * 660 / many, random.randint(50, 290), joint="middle", layer="floor", shadow=False, alpha=alpha))
            a.own = random.uniform(0.6, 1.4)
            if a.picture == "gold_spark":
                a.scale = 0.6       # so the light in front of his paw is the only big one
            self.all.append(a)

    def update(self, dt):
        # a third of them every time, that's enough for something so small and three times less to do
        left = self.game.camera - 12
        self.turn = (self.turn + 1) % 3
        for a in self.all[self.turn::3]:
            step = a.own * dt * 3
            a.x = round(left + (a.x + self.dx * step - left) % 664, 1)
            a.y = round(40 + (a.y + self.dy * step - 40) % 260, 1)
            if self.spin:
                a.angle = round(a.angle + self.spin * step)


class Light:
    """Thor made of light: how he sits and leaps, his tail, the glow around him, and the gold he leaves behind when he's fast."""

    def __init__(self, thor):
        self.thor = thor
        self.sat = 0            # how long he's been sitting there
        self.glad = False       # he was right in the middle, so he laughs all the way to the next one
        self.glow = Actor("light_glow", 0, -90, joint="middle", layer="floor", shadow=False, alpha=0)
        self.tail = Actor("light_tail", 0, -90, joint=TAIL, shadow=False, alpha=0, swings=16)
        self.all = [Actor("light_leap", 0, -90, joint="middle", layer="floor", shadow=False, alpha=0) for _ in range(4)]
        self.turn = self.wait = 0

    def pose(self, name):
        if self.thor.picture != name:
            self.thor.picture = name

    def leaps(self, dx, dy, name=None, back=None):
        """He flies that way with his nose first, and he's never upside down. back is True when he should look to the left."""
        thor = self.thor
        self.pose(name or ("light_laugh" if self.glad else "light_leap"))
        thor.flip = dx < 0 if back is None else back
        way = math.degrees(math.atan2(dy, dx))
        thor.angle = (way if way < 0 else way - 360) + 180 if thor.flip else way

    def tumbles(self, part, left):
        """He missed, so he turns over once on the way back."""
        self.pose("light_duck")
        self.thor.flip, self.thor.angle = not left, (-360 if left else 360) * part
        self.leave()

    def lands(self):
        """All four paws down, and then he sits up again."""
        self.sat = 0
        self.thor.flip, self.thor.angle = False, 0
        self.pose("light_duck")

    def pumps(self, up):
        """On a fat cell he throws his arms up and ducks again, once for every press."""
        self.sat = 0
        self.pose("light_cheer" if up else "light_duck")

    def rests(self, dt):
        """He waits, swings his tail, and now and then he blinks."""
        self.sat += dt
        if self.sat > 0.12:
            self.pose("light_shut" if self.sat % 1.9 > 1.8 else "light_sit")

    def leave(self):
        """A bit of gold stays behind where he just was."""
        self.wait -= 1
        if self.wait <= 0:
            self.wait = 3
            thor, g = self.thor, self.all[self.turn]
            self.turn = (self.turn + 1) % 4
            g.picture, g.flip = thor.picture, thor.flip
            g.x, g.y, g.angle, g.alpha = thor.x, thor.y, thor.angle, 0.5

    def update(self, dt):
        thor, glow, tail = self.thor, self.glow, self.tail
        # in front of the tree, so the blossoms around him are bright too
        glow.x, glow.y, glow.z, glow.alpha = thor.x, thor.y + 1, 1, thor.alpha
        # it's behind him, down where he sits
        tail.x, tail.y, tail.z = thor.x - 14, thor.y - 0.3, -26
        tail.alpha = thor.alpha if thor.picture in ("light_sit", "light_shut") else 0
        for g in self.all:
            if g.alpha > 0:
                g.alpha = max(0, g.alpha - 2.6 * dt)
