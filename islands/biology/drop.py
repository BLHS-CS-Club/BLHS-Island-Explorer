"""Year 1, Biology. One drop of Lake Tapps lies under the microscope of the class, and he's one cell in it.

He eats, gets full and splits in two, and a minute later he's a whole swarm. At the end the drop dries up.
"""
import math
import random

from minigame import Actor, Line, Words, clamp, pictures
from top import Top

# the hairs around the mouth of the rotifer, and they go around like a wheel
pictures("crown.png", 84, 40, ["crown-%d" % i for i in range(6)], whole=True)
pictures("crown_neon.png", 84, 40, ["crown_neon-%d" % i for i in range(6)], whole=True)

# how long the clock runs, and what it says when somebody new comes
LONG, SLIPPERS, DARK, BEAR, DRY = 86, 70, 55, 41, 25
FULL = 4                      # so many balls until one of them splits
MOST = 36                     # so many get drawn, the others are only counted
LEFT, TOP, RIGHT, BOTTOM = 24, 30, 616, 280
# where number i swims, counted from the middle of the swarm
PLACES = [(16 * i ** 0.5 * math.cos(i * 2.4), 14.5 * i ** 0.5 * math.sin(i * 2.4)) for i in range(180)]
SIX = [(math.cos(i * 1.05) * 25, math.sin(i * 1.05) * 20) for i in range(6)]
LOOKS = "cell_1", "cell_2", "cell_3", "cell_3", "cell_4"
EDGE = [(math.cos(i * math.pi / 18), math.sin(i * math.pi / 18)) for i in range(37)]


class Cell(Actor):
    """One of him. ahead is how far it shoots out in front of its place, and dry for how long it's been out of the water."""

    def __init__(self, x, y):
        self.food = self.full = self.dry = 0
        self.ahead_x = self.ahead_y = 0
        Actor.__init__(self, "cell_1", x, y, joint="middle", shadow=False)


class Slipper(Actor):
    """A paramecium. It shoots around in curves, eats what's in the way and bumps into everybody."""

    def __init__(self, x, y):
        self.way = math.atan2(150 - y, 320 - x)
        self.bends = self.next = self.bumps = 0
        Actor.__init__(self, "slipper", x, y, joint="middle", shadow=False, speed=205)


class Drop(Top):
    title = "One Drop of Water"
    how = "You're one cell in a drop of water. Eat the green balls, split in two, and don't get eaten."
    controls = [("arrows", "swim"), ("mouse", "swim"), ("space", "split in two")]
    scene = "drop"
    backs = [("drop_dark", -42, 0), ("drop_soft", -42, 0)]
    goals = (160, 230, 275)
    darkness = 1
    own_start = True
    sounds_like = "class"
    moves = []

    def start(self):
        self.aimer = Actor("cell_1", 250, 172, alpha=0, shadow=False)
        self.cells, self.browns, self.balls, self.clumps = [], [], [], []
        self.slippers, self.mouths, self.rocks, self.drifting, self.loose = [], [], [], [], []
        self.crown = None
        self.near = [Actor("near_left", 60, 200, joint="middle", layer="air", shadow=False), Actor("near_right", 580, 200, joint="middle", layer="air", shadow=False)]
        self.more, self.turn, self.slides = 0, 0, 0
        self.ways = 1, 0
        self.half = self.quarter = 0
        self.ring = self.bear = None
        self.neon = self.awake = False
        # behind the start sign there's light from the beginning
        self.showing = self._acting
        self.told = 1
        # it's all very close in the beginning, and what's too close to the lens isn't sharp
        self.close, self.slid = 2, 0
        self.soft = [Actor("soft_%d" % (i + 1), x, y, joint="middle", shadow=False, alpha=0, layer=layer, vx=vx, seen=seen)
                     for i, (x, y, vx, layer, seen) in enumerate(((480, 96, -11, "floor", 0.44), (110, 240, 15, "floor", 0.36), (690, 250, -26, "air", 0.24)))]
        for it in self.soft + ([] if self.showing else self.near):
            it.scale = 1.35
        self.lamp = Actor("ball_green", 330, 176, alpha=0, shadow=False, shines=420 if self.showing else 0)
        if self.showing:
            self.darkness = 0
        self.cells.append(Cell(250, 172))
        self.cells[0].picture = "big_1" if self.showing else "big_shut"
        for i in range(5):
            big = i % 2 == 0
            self.drifting.append(Actor("bubble_2" if big else "bubble_1", random.randint(60, 580), random.randint(20, 290), joint="middle",
                                       shadow=False, alpha=0.75 if big else 0.5, layer="air" if big else "floor", speed=22 if big else 11))

    # ---- the story, and it goes by the clock

    def play(self):
        self.fade("drop_dark", 0, 0.01)
        if not self.showing:
            yield 0.3
        if self.showing:
            self.fade("drop_soft", 0, 0.01)
            return
        # he's asleep in the dark, until somebody turns on the light
        me = self.cells[0]
        me.shines = 84
        self.above("Is it on?", 1.2)
        yield 1.2
        self.sound("switch")
        for i in range(24):
            self.lamp.shines = 18 * i
            if i == 12:
                me.picture, me.shines = "big_1", 0
                me.pop()
            yield
        self.above("Why does it have ears?", 2)
        self.fade("drop_soft", 0, 1.4)
        for i in range(40):
            self.darkness = 1 - i / 40
            yield
        self.darkness = 0
        self.awake = True
        first = self.ball(350, 160)
        self.job("Swim to the green ball and eat it")
        self.point(first)
        yield self.until(lambda: first.gone, 9)
        self.point()
        for x, y in (400, 138), (436, 158), (470, 184):
            self.ball(x, y)
        self.tells()
        yield self.until(lambda: self.cells[0].food >= FULL, 9)
        if self.cells[0].food >= FULL:
            self.job("Now you're full. Press Space to split in two")
            self.show_key("space", self.cells[0])
        yield self.until(lambda: len(self.cells) > 1, 5)
        self.clock = LONG
        self.tells()
        self.run(self.brings_food())
        self.run(self.class_talks())
        yield 7
        self.glass()
        yield self.until(lambda: self.clock < SLIPPERS)
        for x, y in (690, 70), (-50, 230), (690, 240):
            self.slippers.append(Slipper(x, y))
        self.finds(self.slippers[0], "a paramecium", "Ew, what is that?")
        self.news("They push you around. Four of you can eat one", 4)
        yield self.until(lambda: self.clock < DARK)
        yield from self.other_light()
        yield self.until(lambda: self.clock < BEAR)
        yield from self.first_light()
        self.run(self.bear_walks())
        yield self.until(lambda: self.clock < DRY)
        yield from self.dries_up()

    def tells(self):
        self.job("The drop dries up. Stay in the water!" if self.ring else "Eat, get full and split", "%d cell%s" % (self.many, "" if self.many == 1 else "s"))

    @property
    def many(self):
        return len(self.cells) + len(self.browns) + self.more

    def above(self, text, seconds=2.4):
        """What somebody up there says, who looks through the microscope."""
        self.run(self.talks(text, seconds))

    def talks(self, text, seconds):
        wide = len(text) * 2.4 + 16
        x = random.choice((clamp(118, wide, 300), clamp(522, 340, 640 - wide)))
        said = Words('"%s"' % text, x, 58, color="#ffe2a8", plate=True)
        yield seconds
        said.remove()

    def class_talks(self):
        yield 3
        for text in "That's from the lake? I swim in there.", "It split! Now there are two.", "Which one's the first one?":
            self.above(text)
            yield 5.4

    def finds(self, animal, name, text):
        """That's what they do in this class. They look, they find something, and they write down what it is."""
        self.above(text, 2)
        self.run(self.name_of(animal, name))

    def name_of(self, animal, name):
        sign = Words(name, animal.x, animal.y, color="#ffffff", plate=True)
        till = self.time + 4
        while self.time < till and not animal.gone:
            sign.x, sign.y = clamp(animal.x, 60, 580), clamp(animal.y - 34, 66, 290)
            yield
        sign.remove()

    # ---- what there is to eat

    def look(self, name):
        """In the other light everything glows."""
        return name + "_neon" if self.neon else name

    def looks(self, food):
        """How one of them looks, and that's a lot bigger as long as there are only a few."""
        name = LOOKS[food]
        return self.look(name) if self.neon or not self.close else ("big" if self.close > 1 else "mid") + name[4:]

    def further(self):
        """The more there are, the further away the microscope goes."""
        close = 1 if len(self.cells) < 4 else 0
        if close < self.close and len(self.cells) > 1:
            self.close = close
            for c in self.cells:
                c.picture = self.looks(c.food)
                c.scale = 1.4
                c.grow(1, 0.4)
            for it in self.near:
                it.grow(1.15 if close else 1, 0.6)
            for it in self.soft:
                it.grow(1 if close else 0.72, 0.6)

    def ball(self, x, y, vx=0, vy=0):
        ball = Actor(self.look("ball_green"), x, y, joint="middle", shadow=False, vx=vx, vy=vy, bends=None, till=None)
        self.balls.append(ball)
        return ball

    def clump(self, x, y, vx=0, vy=0, bends=0, lasts=9):
        """A big green ball with six small ones in it. It bursts when somebody touches it, that's how they really do it."""
        clump = Actor(self.look("clump"), x, y, joint="middle", shadow=False, vx=vx, vy=vy, bends=bends, till=self.time + lasts)
        self.clumps.append(clump)
        return clump

    def brings_food(self):
        """They come in rows on a current. In the last part they're only where the water still is."""
        yield 0.2
        while self.clock:
            late = 1 - self.clock / LONG
            if len(self.clumps) + len(self.balls) / 6 < 13:
                if self.ring:
                    a, far = random.uniform(0, 6.28), random.uniform(0.3, 0.85) * self.wide
                    x, y = self.ring.x + math.cos(a) * far, self.ring.y + math.sin(a) * far
                    if LEFT < x < RIGHT and TOP < y < BOTTOM:
                        clump = self.clump(x, y, random.randint(-20, 20), random.randint(-20, 20), 0, 6)
                        clump.scale = 0.2
                        clump.grow(1, 0.3)
                else:
                    self.run(self.current(3 if late < 0.3 else 4 if late < 0.6 else 5, 62 + 70 * late))
            yield 0.62 if self.ring else 2.3 if late < 0.2 else 2.5

    def current(self, many, fast):
        side = random.randint(0, 3)
        x, y = ((-26, random.randint(60, 250)), (666, random.randint(60, 250)), (random.randint(90, 550), 26), (random.randint(90, 550), 322))[side]
        to_x, to_y = random.randint(200, 440), random.randint(100, 210)
        if self.clock > LONG - 16:
            # in the beginning they always come close to him
            to_x, to_y = self.aimer.x, self.aimer.y
        a = math.atan2(to_y - y, to_x - x)
        bends = random.choice((-1, 1)) * random.uniform(0.05, 0.4)
        for i in range(many):
            self.clump(x, y, math.cos(a) * fast, math.sin(a) * fast, bends)
            yield 52 / fast

    def drifts(self, dt):
        """Everything that swims by itself."""
        if self.crown:
            now = "%s-%d" % (self.look("crown"), int(self.time * 16) % 6)
            if self.crown.picture != now:
                self.crown.picture = now
        if self.turn == 0:
            self.floats(dt * 3)
        push = math.sin(self.time * 7) * 260 if self.slides > self.time else 0
        reach = 16 * len(self.cells) ** 0.5 + 62
        near, spots = (36, 42, 52)[self.close], None
        # half of them in every step, like the cells
        twice = dt * 2
        for it in (self.clumps + self.balls)[self.half::2]:
            for m in self.mouths:
                dx, dy = m.at_x - it.x, m.at_y - it.y
                far = (dx * dx + dy * dy) ** 0.5 + 1
                if far < m.reach * 1.5:
                    it.vx += dx / far * 210 * twice
                    it.vy += dy / far * 210 * twice
                    if far < 18:
                        it.till = 0
            if it.bends is None:
                it.vx *= 1 - 3 * twice
                it.vy *= 1 - 3 * twice
            elif it.bends:
                it.vx, it.vy = it.vx - it.vy * it.bends * twice, it.vy + it.vx * it.bends * twice
            it.x += (it.vx + push) * twice
            it.y += it.vy * twice
            if it.till is not None and self.time > it.till or not (-30 < it.x < 670 and -30 < it.y < 330):
                self.sinks(it)
            elif it in self.clumps and abs(it.x - self.aimer.x) < reach and abs(it.y - self.aimer.y) < reach:
                if spots is None:
                    spots = [(c.x, c.y) for c in self.cells]
                x, y = it.x, it.y
                for cx, cy in spots:
                    if -near < cx - x < near and -near < cy - y < near:
                        self.bursts(it)
                        break
        for rock in self.rocks:
            rock.x += rock.vx * dt
            rock.y += rock.vy * dt
            rock.angle += rock.turns * dt
        self.rocks = [r for r in self.rocks if -90 < r.x < 730]

    def floats(self, slow):
        """The plants, the bubbles and what isn't sharp. They're so slow that every third step is enough."""
        # what's close to the glass goes the other way, and that makes it deep
        self.slid += ((320 - self.aimer.x) * 0.06 - self.slid) * min(1, slow * 3)
        left, right = self.near
        left.x, left.y = self.slid - 22 + 85 * left.scale, 324 - 171 * left.scale
        right.x, right.y = self.slid + 662 - 23 * right.scale, 324 - 171 * right.scale
        for s in self.soft:
            s.x += s.vx * slow
            s.alpha += ((0 if self.neon else s.seen) - s.alpha) * min(1, slow * 2)
            if not -150 < s.x < 790:
                s.x, s.y = 780 if s.vx < 0 else -140, random.randint(50, 270)
        for b in self.drifting:
            b.y -= b.speed * slow
            if b.y < -16:
                b.x, b.y = random.randint(40, 600), 312

    def bursts(self, clump):
        self.clumps.remove(clump)
        clump.remove()
        self.sound("pop")
        self.burst("sparks", clump, 5)
        for x, y in SIX:
            ball = self.ball(clump.x + x * 0.3, clump.y + y * 0.3, x * 5, y * 5)
            ball.till = self.time + 5

    def sinks(self, it):
        (self.clumps if it in self.clumps else self.balls).remove(it)
        it.remove()

    def glass(self):
        """Two shells of glass drift by, hard as stone, and everybody has to swim around them."""
        for x, y, vx, turns in (-70, 90, 34, 14), (710, 216, -30, -11):
            self.rocks.append(Actor("glass_shell", x, y, joint="middle", shadow=False, vx=vx, vy=0, turns=turns))
        self.above("Is that gold?")

    # ---- him

    def update(self, dt):
        if self.awake:
            was = self.aimer.x, self.aimer.y
            # the bigger they are together, the earlier they stop at the edge
            room = 30 if self.close else min(62, 9 * len(self.cells) ** 0.5)
            self.aimer.steer(235, (LEFT + room, TOP + room * 0.8, RIGHT - room, BOTTOM - room * 0.6))
            dx, dy = self.aimer.x - was[0], self.aimer.y - was[1]
            far = (dx * dx + dy * dy) ** 0.5
            if far > 0.4:
                self.ways = dx / far, dy / far
        self.swims(dt)
        self.drifts(dt)
        self.eats()
        if self.loose:
            self.picks_up(dt)
        for one in list(self.slippers):
            self.shoots_around(one, dt)
        if self.ring:
            self.in_the_circle(dt)
        self.score = self.many

    def swims(self, dt):
        """Every one of them hangs on a spring that pulls it to its place. The outer ones have a softer one, so they move like jelly."""
        ax, ay = self.aimer.x, self.aimer.y
        # half of them in every step, that looks the same and is a lot less work for a small laptop
        self.half = 1 - self.half
        dt *= 2
        back = max(0, 1 - 1.9 * dt)
        push = math.sin(self.time * 7) * 1500 * dt if self.slides > self.time else 0
        eaten, mouths, rocks, cells = None, self.mouths, [(r.x, r.y, r) for r in self.rocks], self.cells
        wide = 1.9 if self.close else 1
        for i in range(self.half, len(cells), 2):
            c = cells[i]
            x, y = PLACES[i]
            pulls = 74 - i
            cx, cy = c.x, c.y
            vx = c.vx + ((ax + x * wide + c.ahead_x - cx) * pulls - c.vx * 11) * dt + push
            vy = c.vy + ((ay + y * wide + c.ahead_y - cy) * pulls - c.vy * 11) * dt
            if c.ahead_x or c.ahead_y:
                c.ahead_x = c.ahead_x * back if abs(c.ahead_x) > 1 else 0
                c.ahead_y = c.ahead_y * back if abs(c.ahead_y) > 1 else 0
            for m in mouths:
                dx, dy = m.at_x - cx, m.at_y - cy
                if -m.reach < dx < m.reach and -m.reach < dy < m.reach and self.time > m.busy - 0.4:
                    far = (dx * dx + dy * dy) ** 0.5 + 1
                    if far < m.reach:
                        k = m.pull * (1 - far / m.reach) / far * dt
                        vx += dx * k
                        vy += dy * k
                        if far < 24:
                            eaten = c, m
            cx += vx * dt
            cy += vy * dt
            for rx, ry, r in rocks:
                dx, dy = cx - rx, cy - ry
                if -74 < dx < 74 and -74 < dy < 74:
                    far = (dx * dx + dy * dy) ** 0.5 + 0.1
                    if far < 74:
                        cx, cy = rx + dx / far * 74, ry + dy / far * 74
                        r.vy -= dy / far * 0.8
            c.x = 8 if cx < 8 else 632 if cx > 632 else cx
            c.y = 14 if cy < 14 else 292 if cy > 292 else cy
            c.vx, c.vy = vx, vy
            leans = int(vx / 60) * 5
            if c.angle != leans:
                c.angle = leans
            if c.food >= FULL and self.time - c.full > 4:
                self.goes_apart(c, 0)
                self.sound("plop")
                break
        if eaten and self.many > 2 and self.time > eaten[1].busy:
            self.gets_eaten(*eaten)

    def eats(self):
        """A quarter of the balls in every step. That's enough for the eye, and a lot less work."""
        self.quarter = (self.quarter + 1) % 4
        self.turn = (self.turn + 1) % 3
        ax, ay = self.aimer.x, self.aimer.y
        reach = 16 * len(self.cells) ** 0.5 + 110
        bite, hungry = (21, 27, 36)[self.close], None
        for ball in self.balls[self.quarter::4]:
            x, y = ball.x, ball.y
            if not (-reach < x - ax < reach and -reach < y - ay < reach):
                continue
            if hungry is None:
                # asking everybody once where he is, that's a lot less work than once for every ball
                hungry = [(c.x, c.y, c) for c in self.cells if c.food < FULL]
            for cx, cy, c in hungry:
                if -bite < cx - x < bite and -bite < cy - y < bite and c.food < FULL:
                    self.balls.remove(ball)
                    ball.fly_into(c, 0.14, 0)
                    self.feeds(c)
                    break

    def feeds(self, c):
        c.food += 1
        c.picture = self.looks(c.food)
        self.sound("bite")
        if c.food >= FULL:
            c.full = self.time
            c.shines = 24
            c.pop()

    def press(self, key):
        if key == "space":
            self.splits()

    def click(self, x, y, thing):
        self.splits()

    def splits(self):
        """Everybody who is full splits in two, and both halves shoot out ahead. That's how he gets more, and how he gets away."""
        if not self.awake:
            return
        full = [c for c in self.cells if c.food >= FULL]
        if not full:
            for c in self.cells[:6]:
                c.pop(0.85)
            return
        self.sound("pop")
        for n, c in enumerate(full):
            self.goes_apart(c, 96)
            if n < 6:
                self.burst("drops", c, 3)
        if len(full) > 2:
            self.float("+%d" % len(full), (self.aimer.x + self.ways[0] * 70, self.aimer.y + self.ways[1] * 60 - 12), "good")
        if len(full) > 3:
            self.shake(min(6, len(full) / 3), 0.2)

    def goes_apart(self, c, shot):
        c.food, c.shines = 0, 0
        c.picture = self.looks(0)
        dx, dy = self.ways
        side = random.uniform(16, 44)
        c.ahead_x, c.ahead_y = dx * shot - dy * side, dy * shot + dx * side
        if len(self.cells) < MOST:
            other = Cell(c.x, c.y)
            other.picture = c.picture
            other.vx, other.vy = c.vx, c.vy
            other.ahead_x, other.ahead_y = dx * shot + dy * side, dy * shot - dx * side
            self.cells.append(other)
            if self.close:
                self.further()
        else:
            self.more += 1
        if self.awake and self.clock is not None:
            self.tells()
        if self.many >= self.told * 2:
            self.told *= 2
            self.float("%d!" % self.told, (self.aimer.x, self.aimer.y - 30), "good")

    def takes_out(self, c):
        """The last one takes its place, so only one of them has to move."""
        last = self.cells.pop()
        if last is not c:
            self.cells[self.cells.index(c)] = last
        if self.more:
            self.more -= 1
            self.cells.append(Cell(self.aimer.x, self.aimer.y))
            self.cells[-1].picture = self.looks(0)

    def gets_eaten(self, c, mouth):
        self.takes_out(c)
        c.fly_into(mouth.who, 0.12, 0)
        mouth.has += 1
        mouth.busy = self.time + (0.26 if mouth.has % 8 else 2.4)
        mouth.who.pop(1.12)
        self.sound("gulp")
        self.float("-1", (mouth.at_x, mouth.at_y - 22), "bad")
        self.tells()

    # ---- the others in the drop

    def shoots_around(self, one, dt):
        if self.time > one.next:
            one.next = self.time + random.uniform(0.5, 1.2)
            one.bends = random.uniform(-2.2, 2.2)
        x0, y0, x1, y1 = (70, 60, 570, 240) if not self.ring else (self.ring.x - self.wide * 0.6, self.ring.y - self.wide * 0.6, self.ring.x + self.wide * 0.6, self.ring.y + self.wide * 0.6)
        if not (x0 < one.x < x1 and y0 < one.y < y1):
            to = math.atan2((y0 + y1) / 2 - one.y, (x0 + x1) / 2 - one.x)
            off = (to - one.way + math.pi) % (2 * math.pi) - math.pi
            one.way += clamp(off, -4 * dt, 4 * dt)
        else:
            one.way += one.bends * dt
        c, s = math.cos(one.way), math.sin(one.way)
        one.x += c * one.speed * dt
        one.y += s * one.speed * dt
        one.angle = int(math.degrees(one.way) / 6) * 6
        for clump in self.clumps:
            if abs(clump.x - one.x) < 34 and abs(clump.y - one.y) < 34:
                self.sinks(clump)
                one.pop(1.15)
                break
        reach = 16 * len(self.cells) ** 0.5 + 110
        if abs(one.x - self.aimer.x) > reach or abs(one.y - self.aimer.y) > reach:
            return
        touch = []
        for cell in self.cells:
            dx, dy = cell.x - one.x, cell.y - one.y
            along, across = dx * c + dy * s, dy * c - dx * s
            if -58 < along < 58 and -30 < across < 30:
                touch.append(cell)
                cell.vx += (c * 90 - s * (1 if across > 0 else -1) * 60) * dt * 8
                cell.vy += (s * 90 + c * (1 if across > 0 else -1) * 60) * dt * 8
        if len(touch) >= 4:
            self.swallows(one)
        elif touch and self.time > one.bumps:
            one.bumps = self.time + 0.5
            self.knocks_out(touch[0], c, s)

    def knocks_out(self, c, x, y):
        """He's got a few seconds to pick it up again."""
        self.sound("plop")
        self.shake(3, 0.15)
        if self.many < 3:
            return
        self.takes_out(c)
        c.vx, c.vy, c.till, c.shines = x * 260, y * 260, self.time + 5, 0
        self.loose.append(c)
        self.float("-1", c, "bad")
        self.tells()

    def picks_up(self, dt):
        for c in list(self.loose):
            c.x = clamp(c.x + c.vx * dt, 14, 626)
            c.y = clamp(c.y + c.vy * dt, 30, 286)
            c.vx *= 1 - 2.4 * dt
            c.vy *= 1 - 2.4 * dt
            c.angle = int(self.time * 5) % 2 * 24 - 12
            left = c.till - self.time
            c.alpha = 1 if left > 1.6 or int(left * 8) % 2 else 0.35
            if left < 4.4 and any([-28 < o.x - c.x < 28 and -28 < o.y - c.y < 28 for o in self.cells]):
                self.loose.remove(c)
                self.cells.append(c)
                c.alpha = 1
                c.pop()
                self.sound("pick")
                self.tells()
            elif left < 0:
                self.loose.remove(c)
                c.remove()

    def swallows(self, one):
        """Four of them together can eat a paramecium. It's as good as eight balls."""
        self.slippers.remove(one)
        self.freeze(0.06)
        self.shake(4)
        self.sound("splash")
        self.float("Yum!", (one.x, one.y - 10), "good")
        self.run(self.goes_down(one))

    def goes_down(self, one):
        one.glide(self.aimer.x, self.aimer.y, 0.3)
        yield one.grow(0.25, 0.3)
        hungry = [c for c in self.cells if c.food < FULL]
        for i in range(8):
            c = hungry[i % len(hungry)] if hungry else None
            if c and c.food < FULL:
                self.feeds(c)
                c.pop()
        self.burst("sparks", one, 10)
        one.remove()
        yield 6
        if self.clock and not self.ring:
            self.slippers.append(Slipper(random.choice((-50, 690)), random.randint(40, 260)))

    def turns(self, neon):
        """The other light. The water's black, and whatever is in it glows."""
        self.neon = neon
        for it in self.cells:
            it.picture = self.looks(it.food)
        for name, them in ("ball_green", self.balls), ("clump", self.clumps), ("slipper", self.slippers), ("glass_shell", self.rocks):
            for it in them:
                it.picture = self.look(name)
        self.fade("drop_dark", 1 if neon else 0, 0.12)

    def other_light(self):
        self.above("Try the other light.", 1.6)
        yield 1.4
        self.sound("switch")
        self.turns(True)
        self.above("Whoa.", 1.4)
        # it's as clear as glass, so you only see it in this light. its foot holds on behind the shell
        beast = Actor(self.look("rotifer"), 566, 224, shadow=False, swings=3, joint="bottom")
        self.crown = Actor(self.look("crown") + "-0", 0, 0, joint="middle", shadow=False)
        beast.attach(self.crown, 0, -68)
        shell = Actor(self.look("boat_shell"), 570, 238, joint="middle", shadow=False)
        self.beast, self.perch = beast, shell
        self.mouths.append(Mouth(beast, 566, 142, 172, 5200))
        yield 1
        self.finds(beast, "a rotifer", "Look, its hair is spinning!")
        self.news("It pulls in everything. Take its food, but don't get too close", 4.5)

    def first_light(self):
        self.above("Sorry!", 1.6)
        self.sound("knock")
        self.shake(9, 0.6)
        self.slides = self.time + 1.9
        self.turns(False)
        self.mouths = []
        self.beast.picture, self.perch.picture = "rotifer", "boat_shell"
        self.beast.glide(780, 224, 1.6)
        self.perch.glide(784, 238, 1.6)
        yield 1.7
        self.beast.remove()
        self.perch.remove()
        self.crown = None

    def bear_walks(self):
        """The water bear. He's a third of the picture long, and he sucks in everything in front of him."""
        self.bear = bear = Actor("bear", 756, 226, shadow=False, sneezed=-9)
        legs = []
        for i in range(8):
            leg = Actor("bear_leg" if i % 2 else "bear_leg_far", 0, 0, joint="top", shadow=False)
            bear.attach(leg, -56 + 40 * (i // 2) + (0 if i % 2 else 14), -26 if i % 2 else -30, behind=not i % 2)
            legs.append(leg)
        mouth = Mouth(bear, 650, 176, 120, 5600)
        self.mouths.append(mouth)
        self.finds(bear, "a water bear", "It's a bear! A tiny one!")
        self.news("He's too big to eat. Follow him, he digs up food", 4.5)
        n = 0
        while bear.x > 60 and not self.ring:
            bear.x -= 40 * self.dt
            step = self.time * 5
            bear.z = abs(math.sin(step)) * 4
            bear.angle = math.sin(step) * 2.4
            for i, leg in enumerate(legs):
                leg.angle = math.sin(step * 1.6 + i * 2.2) * 20
            mouth.at_x, mouth.at_y = bear.x - 100, bear.y - 56
            n += self.dt
            if n > 0.62 and bear.x < 600:
                n = 0
                self.clump(bear.x + 140, clamp(bear.y - 40 + random.randint(-60, 40), 60, 262), 26, random.randint(-10, 10), 0, 6)
            if self.time - bear.sneezed > 4 and len([c for c in self.cells if 60 < c.x - bear.x < 116 and abs(c.y - bear.y + 50) < 46]) > 2:
                self.sneezes(mouth)
            yield
        self.mouths = []
        while not self.ring or (bear.x - self.ring.x) ** 2 + (bear.y - 50 - self.ring.y) ** 2 < (self.wide + 60) ** 2:
            yield
        bear.angle = bear.z = 0
        for leg in legs:
            leg.remove()
        bear.picture = "bear_ball"
        bear.pop()
        self.sound("stick")

    def sneezes(self, mouth):
        """It tickles back there."""
        bear = mouth.who
        bear.sneezed = self.time
        bear.pop(1.15)
        bear.hop(26, 0.4)
        self.sound("blow")
        self.shake(5)
        self.burst("drops", (mouth.at_x, mouth.at_y), 14)
        self.float("Achoo!", (mouth.at_x, mouth.at_y - 40))
        for i in range(min(mouth.has, 4)):
            self.cells.append(Cell(mouth.at_x, mouth.at_y))
            self.cells[-1].picture = self.looks(0)
        mouth.has = 0
        for i in range(3):
            self.clump(mouth.at_x - 30 - 34 * i, mouth.at_y + 24 * (i - 1), -40, 30 * (i - 1), 0, 7)
        self.tells()

    # ---- the last part

    def dries_up(self):
        self.above("Who left the lamp on?", 2)
        self.sound("burner")
        self.wide = 400
        self.heads = 0
        self.ring = Actor("ball_green", 320, 160, alpha=0, shadow=False, shines=400)
        self.line = Line([], "#ffd27a", 2)
        self.lamp.shines = 0
        self.tells()
        till = self.clock
        while self.clock:
            k = clamp((till - self.clock) / 15, 0, 1)
            self.wide = 360 - 226 * k ** 0.75
            self.darkness = clamp(k * 1.6, 0, 0.84)
            yield

    def in_the_circle(self, dt):
        ring = self.ring
        self.heads += random.uniform(-3, 3) * dt
        if not (150 < ring.x < 490 and 110 < ring.y < 190):
            to = math.atan2(150 - ring.y, 320 - ring.x)
            self.heads += ((to - self.heads + math.pi) % (2 * math.pi) - math.pi) * dt * 2
        ring.x += math.cos(self.heads) * 40 * dt
        ring.y += math.sin(self.heads) * 26 * dt
        ring.shines = self.wide * 1.12
        if self.turn == 0:
            wobble = self.time * 3
            self.line.points = [(ring.x + a * (self.wide + 3 * math.sin(wobble + i)), ring.y + b * (self.wide + 3 * math.sin(wobble + i))) for i, (a, b) in enumerate(EDGE)]
        out = self.wide ** 2
        for c in self.cells[self.turn::3]:
            if (c.x - ring.x) ** 2 + (c.y - ring.y) ** 2 > out:
                c.dry += dt * 3
                if c.dry > 1 and len(self.cells) > 1:
                    self.dries_out(c)
                    break
            else:
                c.dry = 0

    def dries_out(self, c):
        """Outside the water a cell makes a hard shell and waits. It still counts, but it can't eat any more."""
        self.takes_out(c)
        self.browns.append(c)
        c.picture, c.shines, c.angle = "cell_brown", 0, 0
        c.pop()
        self.sound("stick")

    def time_up(self):
        self.clock = None
        self.run(self.new_water())

    def new_water(self):
        """One big drop comes down, and everybody in a shell wakes up."""
        self.above("Quick, some water!", 1.6)
        self.job("Here comes the water!")
        yield 1.1
        self.sound("splash_big")
        self.shake(14, 0.7)
        self.fade("drop_soft", 1, 0.05)
        self.darkness = 0
        self.line.remove()
        ring, self.ring = self.ring, None
        self.burst("drops", (320, 150), 30)
        self.awake = False
        yield 0.35
        self.fade("drop_soft", 0, 1.1)
        them, woken = list(self.cells), self.browns
        self.browns = []
        for c in woken:
            c.picture = self.looks(0)
            c.dry = 0
            self.cells.append(c)
        self.aimer.x, self.aimer.y = 320, 158
        yield 0.5
        self.more *= 2
        for n, c in enumerate(them):
            c.food = c.shines = 0
            c.picture = self.looks(0)
            if len(self.cells) < 84:
                other = Cell(c.x, c.y)
                other.picture = c.picture
                self.cells.append(other)
                c.ahead_x, other.ahead_x = -20, 20
            else:
                self.more += 1
            c.pop()
            if n % 3 == 0:
                yield 0.07
        self.score = self.many
        self.job("%d cells, and you started as one" % self.many)
        self.sound("chime")
        yield 1.6
        self.finish("%d cells!" % self.many, "You started as one. Everybody who's alive did, you too.")

    def demo(self):
        """He eats four, splits, and does it again, all on the left, because the sign covers the right side."""
        self.awake = True
        self.cells[0].x = self.aimer.x = 128
        self.cells[0].y = self.aimer.y = 164
        for i in range(4):
            self.ball(186 + 28 * i, 164 - 4 * i)
        for x, y in (338, 104), (352, 196):
            self.clump(x, y, 0, 0, 0, 30)
        yield 0.5
        yield self.hold("right", 0.66)
        yield 0.5
        yield self.tap("space")
        yield 0.7
        yield self.hold("up", 0.24)
        yield self.hold("right", 0.14)
        yield 0.5
        yield self.tap("space")
        yield 0.5
        yield self.hold("down", 0.34)
        yield 0.6
        yield self.tap("space")
        yield 1.6


class Mouth:
    """Something that sucks in the water. pull is how hard, reach is how far, and has is how many it ate."""

    def __init__(self, who, x, y, reach, pull):
        self.who, self.at_x, self.at_y, self.reach, self.pull, self.has, self.busy = who, x, y, reach, pull, 0, 0
