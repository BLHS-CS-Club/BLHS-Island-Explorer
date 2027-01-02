"""The fourth year. The whole class is a forest, and it walks up to the castle of a king who was told that this can never happen."""
import math
import random

from minigame import Actor, KeyPlate, clamp, people, pictures, shuffled

from room import LEAD, Room

people("girl-blond-curls")
WHO = people("boy-sweater girl-braids boy-red-hair girl-headscarf boy-letterman girl-curls boy-knit-hat girl-goggles boy-teal-sweater girl-red-braids "
             "boy-green-hoodie girl-black-headscarf boy-blond-letterman boy-teal-hat")
KIDS, THOR = len(WHO), len(WHO)                        # how many of them there are, and his tree is the one after theirs, the orange one
pictures("trees.png", 100, 122, " ".join("%s%d" % (how, i) for how in ("still", "left", "right", "high") for i in range(15)))
pictures("costumes.png", 100, 122, " ".join("bare%d" % i for i in range(6)))
pictures("flock.png", 96, 80, "sheep_1 sheep_2 sheep_yells sheep_stands sheep_down", whole=True)
pictures("beams.png", 512, 112, " ".join("beam%d" % i for i in range(9)), whole=True)
WALL, LOW = 444, 300                                   # where the castle wall begins, and how far down the hill he can go
GAP, DOT, MOST = 28, 4, 4                                       # how far apart they walk, how close together the points of his way are, and how many he can take
ROUND, FLAT = 56, 25                                   # how wide the king's light is on the hill, and how far it goes up and down
BALCONY, FLAME = (578, 127), (550, 101)                # where the king stands behind his railing, and where the light in his lantern is
TOES = 11                                              # how much higher a tree is when you can see its shoes
MIDDLE, ROW = 490, 41                                  # where the giant tree stands, and how much higher every row of it is
# where the grass begins. behind it is the sea, and nobody stands on that
HILL = ((-60, 234), (30, 234), (76, 240), (100, 248), (120, 255), (146, 263), (176, 268), (206, 267), (236, 261), (256, 257), (300, 253), (390, 249), (416, 254),
        (441, 260), (466, 259), (496, 256), (540, 258), (700, 258))
TREES = ("Hm. Just trees.", "Only a bush.", "Was that one there before?", "Nice and green tonight.", "A lot of trees this year.")
ALARM = ("It has FEET!", "Trees RUN?!", "It WALKED!", "A SNEAKER!")   # one line each, because there's only room for one over his crown
TALKS = ("My nose itches.", "Are we there yet?", "I'm a tree. I'm a tree.", "Who stepped on my roots?", "I can't see anything.", "Is this really Shakespeare?")
HUSH = ("Don't laugh.", "Nobody breathe.", "Think like a tree.", "Shh.")


def ground(x, y=0):
    """How far down somebody has to be there so his feet are on the grass, or y when that's further down."""
    for (x1, y1), (x2, y2) in zip(HILL, HILL[1:]):
        if x < x2:
            return max(y, y1 + (y2 - y1) * max(0, x - x1) / (x2 - x1))
    return max(y, HILL[-1][1])


class Forest(Room):
    title = "The Walking Forest"
    how = "You're a forest that walks. Bring trees to the castle wall, and stand still when his light comes."
    controls = [("arrows", "walk"), ("space", "hold it to stand still"), ("mouse", "he walks to it, hold the button to stand still")]
    arrows_by = "mouse"
    scene = "castle"
    sign = "middle"                                    # so the start card doesn't hang in front of his tower
    moves = ["leaves", ("glitter", 96, 226, 110, 26), ("glitter", 440, 226, 80, 22), ("sway", 214, 44, 220, 120), ("sway", -20, 10, 110, 110)]
    darkness = 0.38
    goals = (3, 8, 11)
    school = "In the play the king is safe until the forest walks up to his castle. Then it does."

    def start(self):
        self.king = Actor(LEAD, BALCONY[0], BALCONY[1], face="west", shadow=False, shines=40)
        self.crown = Actor("paper_crown", shadow=False)
        self.king.attach(self.crown, 0, -53)
        Actor("railing", 578, 136, shadow=False)
        self.lantern = Actor("lit_lantern", FLAME[0], 137, z=137 - FLAME[1] + 21, joint="top", shadow=False, shines=34)
        self.pool = Actor("spotlight", 262, 288, layer="floor", shadow=False, tint="#ffdc92", scale=1.3)
        self.beam = Actor("beam0", FLAME[0], FLAME[1], layer="screen", joint="right", shadow=False)
        self.glow = Actor(None, 262, 274, shines=ROUND + 6, shadow=False)
        self.torches = [Actor(None, x, 220, shines=46, shadow=False) for x in (544, 610)]
        self.lavender = [Actor("lavender_%d" % (i + 1), x, 311, layer="air", shadow=False, joint="bottom") for i, x in enumerate((49, 3, 588, 638))]
        self.waiting, self.line, self.home, self.sheep, self.placed, self.crowd = [], [], [], [], [], []
        self.coming, self.path = shuffled(range(KIDS)), [(130, 274)]
        self.lx, self.ly, self.goes, self.calls, self.bright = 262, 274, (0, 0), None, 0
        self.still = self.lesson = self.used = self.out = self.caught_it = False
        self.stunned = self.wind = self.lean = self.odd = self.seen = self.steps = self.since = self.beaten = self.ups = self.beat = self.hm = self.woke = self.fallen = self.hush = 0
        self.quiet = self.swing = self.gust = 0
        self.to, self.fast, self.leaves = (262, 274), 54, 0    # where the light goes next, how fast, and when it starts
        self.soon, self.asks, self.idle, self.knows, self.trips, self.stood, self.under = False, 0, 0, 0, 0, 0, False
        self.part = "hill"
        self.thor = self.tree(THOR, 130, 274)
        self.thor.shines = 42
        self.tip = KeyPlate("space", "Hold", self.thor, now=False)
        self.lights(True)
        for i in range(2):
            self.comes(True)

    # ---- the trees

    def tree(self, n, x, y):
        it = Actor("still%d" % n, x, y, joint="bottom", shadow=False)
        it.n, it.feet, it.moved, it.busy, it.trip, it.went = n, False, 0, False, 0, -9
        return it

    def comes(self, now=False):
        """One more of them stands at the edge of the forest and waits for somebody to follow."""
        if self.part == "hill" and self.coming and len(self.waiting) < 4:
            spot = next(s for s in range(4) if s not in [t.spot for t in self.waiting])
            x, y = (60, 28, 68, 30)[spot], (246, 262, 280, 300)[spot]
            it = self.tree(self.coming.pop(), x if now else -44, y)
            it.spot = spot
            self.waiting.append(it)
            if not now:
                self.run(self.runs(it, x, y))

    def shows(self, it, moved):
        """Whoever walks has sneakers, and whoever stands has none."""
        if moved:
            it.feet, it.moved = True, it.moved + self.dt
            step = int(it.moved * 8)
            it.picture = ("left%d", "right%d")[step % 2] % it.n
            it.z = 3 * (step % 2)
        elif it.feet:
            it.feet, it.z = False, 0
            it.picture = "still%d" % it.n
            self.sound("tap")
            self.burst("dust", (it.x, it.y), 2)

    def update(self, dt):
        for torch in self.torches:
            torch.shines = 46 + 5 * math.sin(self.time * 9 + torch.x)
        self.gust += (self.wind - self.gust) * min(1, 2 * dt)
        for i, bush in enumerate(self.lavender):
            bush.angle = math.sin(self.time * 1.3 + 2 * i) + self.gust * (4 + math.sin(self.time * 8 + 2 * i))
        self.swing *= 1 - 1.2 * dt
        self.lantern.angle = (2 + self.swing) * math.sin(self.time * 4.6)
        if self.on:
            self.beam.alpha = 0.5 + 0.04 * math.sin(self.time * 11) + 0.03 * math.sin(self.time * 17)
        self.herds(dt)
        if self.part == "hill":
            self.walks(dt)
            self.looks(dt)
            self.guides(dt)
        elif self.part == "crown":
            self.thor.steer(300, (60, 294, 600, 294))

    def near(self, most):
        """True when his light gets to one of them in that many seconds, if he goes on walking now."""
        way = 120 if self.line else -120
        if self.thor.x < 60 and way < 0:
            way = 0
        dx, dy = self.to[0] - self.lx, self.to[1] - self.ly
        far = max(1, math.sqrt(dx * dx + dy * dy))
        t = 0
        while t <= most:
            gone = clamp((t - max(0, self.leaves - self.time)) * self.fast / far, 0, 1)
            x, y = self.lx + dx * gone - way * t, self.ly + dy * gone
            for it in [self.thor] + self.line:
                if ((it.x - x) / (ROUND + 3)) ** 2 + ((it.y - y) / (FLAT + 1)) ** 2 < 1:
                    return True
            t += 0.12
        return False

    def guides(self, dt):
        """The key he needs next hangs over his head. After a few times it only comes back when he stands around or got caught."""
        if not self.clock:
            return
        thor, tip, ready = self.thor, self.tip, [it for it in self.waiting if not it.busy]
        if self.time > self.asks:
            self.asks = self.time + 0.1
            # somebody who has done it a few times hears it later
            self.soon = self.near((0.75 if self.knows < 4 else 0.45) + (0.12 if self.soon else 0))
        lit = self.lit(thor)
        if self.under and not lit and self.still:
            self.knows += 1
        self.under = lit and self.still
        danger = self.soon or self.time < self.hush
        self.stood = 0 if thor.feet else self.stood + dt
        self.idle = 0 if thor.feet or danger else self.idle + dt
        more = ready and len(self.line) < 3 and thor.x < 150
        it = min(ready, key=lambda t: abs(t.x - thor.x)) if ready and (more or not self.line) else None
        if it is not self._aimed:
            self.point(it)
        tip.aside = (36 if thor.x < 200 else 0), 0             # not under the arrow over the next tree
        if danger:
            key = "left" if self.wind < 0 else "right"
            tip.show("space", "+ [%s] Lean" % key if self.wind else "Hold still", now=self.knows < 4 or not self.still)
        elif self.trips > 1 and self.idle < 2.5:
            tip.show()
        elif not self.line:
            tip.show("left" if thor.x > 120 and ready else None, "Fetch trees")
        elif not more or self.idle > 2.5:
            tip.show("right", "To the wall")
        else:
            tip.show()
        self.tells(danger)

    def walks(self, dt):
        thor = self.thor
        held = self.held("space") or self.mouse_down
        if held and not self.still:
            self.since, self.lesson = self.time, True
        self.still = held or self.time < self.stunned
        moved = False
        if not self.still:
            x, y = self.arrows
            if not (x or y) and self.mouse and self.used:
                far = math.sqrt((self.mouse[0] - thor.x) ** 2 + (self.mouse[1] - thor.y) ** 2)
                if far > 8:
                    x, y = (self.mouse[0] - thor.x) / far, (self.mouse[1] - thor.y) / far
            if x or y:
                # a long row is a slow one
                k = max(112, 170 - 10 * len(self.line)) * dt / math.sqrt(x * x + y * y)
                was = thor.x, thor.y
                thor.x = clamp(thor.x + x * k, 40, WALL - 8)
                # the hill goes down on his right over there, and whoever stands lower than he does stands in front of his face
                thor.y = clamp(thor.y + y * k, max(ground(thor.x + d) for d in (-80, -40, 0, 30, 60)) + 3, LOW)
                moved = (thor.x, thor.y) != was
                at = self.path[-1]
                if abs(thor.x - at[0]) + abs(thor.y - at[1]) >= DOT:
                    self.path.append((thor.x, thor.y))
                    if len(self.path) > 160:
                        del self.path[0]
        self.shows(thor, moved)
        if moved and self.time - self.steps > 0.34:
            self.steps = self.time
            self.sound("step_wood")
        for k, it in enumerate(self.line):
            walks = False
            if not self.still or self.time - self.since < 0.06 * (k + 1):
                x, y = self.path[max(0, len(self.path) - 1 - (k + 1) * GAP // DOT)]
                y = max(ground(x), min(y, thor.y - 2 - k))     # they walk behind him, so he never loses himself in his own forest
                far = math.sqrt((x - it.x) ** 2 + (y - it.y) ** 2)
                if far > 3:
                    # the further behind he is, the faster he goes
                    step = min(far, max(60, 14 * far) * dt)
                    it.x, it.y = it.x + (x - it.x) / far * step, it.y + (y - it.y) / far * step
                    it.went = self.time
                walks = self.time - it.went < 0.12     # he only stands when he has really stopped, or it knocks and dusts with every step
            self.shows(it, walks)
        # in the wind a tree that stands straight looks strange
        want = 0
        if self.still and self.wind:
            want = 15 * self.arrows[0] or (clamp((self.mouse[0] - thor.x) / 4, -15, 15) if self.mouse and self.mouse_down else 0)
        self.lean += (want - self.lean) * min(1, 9 * dt)
        for it in [thor] + self.line:
            it.angle = self.lean if self.still else 3 * math.sin(it.moved * 25)
        for it in list(self.waiting):
            if not it.busy and abs(it.x - thor.x) < 48 and abs(it.y - thor.y) < 44:
                if len(self.line) >= MOST:
                    if moved and not it.bubble:
                        it.say("Come back for me!", 1.4)
                    continue
                self.waiting.remove(it)
                self.line.append(it)
                it.hop(14)
                self.sound("pick")
        if self.line and thor.x > WALL - 14:
            self.arrive()

    def arrive(self):
        """Everybody he brought finds a place under the balcony, and the forest there gets thicker."""
        many = len(self.line)
        for it in self.line:
            n = len(self.home)
            self.home.append(it)
            it.angle = 0
            self.run(self.runs(it, 478 + 31 * (n % 5) + 14 * (n // 5 % 2), 260 + 19 * (n // 5)))
        self.good((566, 226), 0, "+%d" % many)        # at the wall, and not on the key over his head
        self.score = len(self.home)
        self.line = []
        self.trips += 1
        if self.score == KIDS:
            self.clock = 0.3

    def runs(self, it, x, y):
        """Somebody in a tree runs to a place and stands there, unless somebody sends him to another one on the way."""
        it.busy, it.trip = True, it.trip + 1
        trip, x1, y1, gone = it.trip, it.x, it.y, 0
        seconds = max(0.3, abs(x - x1) / 300) if abs(x - x1) > 4 or abs(y - y1) > 4 else 0
        while gone < seconds:
            gone += self.dt
            k = min(1, gone / seconds)
            it.x, it.y = x1 + (x - x1) * k, y1 + (y - y1) * k
            if k < 1:
                it.y = ground(it.x, it.y)
            it.moved += self.dt
            it.picture = ("left%d", "right%d")[int(it.moved * 11) % 2] % it.n
            yield
            if it.trip != trip:
                return
        it.busy, it.feet, it.picture = False, False, "still%d" % it.n
        it.hop(6, 0.2)

    # ---- the light

    def lit(self, it, more=0):
        return ((it.x - self.lx) / (ROUND + 2 * more)) ** 2 + ((it.y - self.ly) / (FLAT + more)) ** 2 < 1

    def looks(self, dt):
        """Whoever moves in the light has feet."""
        us = [self.thor] + self.line
        near = [t for t in us if t.feet and (self.bright > self.time or self.lit(t))]
        if near and self.lesson and self.time > self.stunned:
            self.seen += dt
            if self.seen > 0.3 + 0.04 * self.lost_rounds:
                self.caught(near)
        else:
            self.seen = max(0, self.seen - dt)
            # something rustles right next to the light, so he wants to see it from close up
            close = [t for t in us if t.feet and self.lit(t, 13)]
            if close and self.time > self.hm and self.lesson and self.clock:
                self.hm = self.time + 4
                self.king.say("Hm?", 0.8)
                self.calls = clamp(close[0].x, 120, 430), clamp(close[0].y, 250, 291)
        lit = self.still and self.lit(self.thor)
        if lit and self.time > self.beat:
            self.beat = self.time + 0.84
            self.sound("heartbeat")
        # and in the wind whoever doesn't bend
        if self.wind and lit and self.lean * self.wind < 5 and self.time > self.stunned:
            self.odd += dt
            if self.odd > 1.5 + 0.5 * self.lost_rounds:
                self.caught([t for t in us if self.lit(t)], "BEND, tree!")
        else:
            self.odd = max(0, self.odd - 2 * dt)

    def caught(self, who, text=None):
        self.seen = self.odd = 0
        self.beaten += 1
        self.stunned = self.time + 1
        self.shake(5)
        self.sound("gasp")
        self.king.say(text or ALARM[self.beaten % len(ALARM)], 1.6, big=True)
        self.knows = 0
        # the first time is only a warning, and after a lost round he never loses more than one
        who = [it for it in who if it is not self.thor][:0 if self.beaten == 1 else 1 if self.lost_rounds else 2]
        for it in who:
            self.line.remove(it)
            self.run(self.flees(it))
        why = "You have to lean with the wind" if text else "He saw you walk in his light"
        lost = "%d trees ran back. Get them again" % len(who) if len(who) > 1 else "1 tree ran back. Get it again" if who else "Hold Space until it's gone"
        if self.wind:
            # the key over his head says something new then, so the line on top says what it's for
            why, lost = "Hold Space and press %s to lean" % ("right" if self.wind > 0 else "left"), why + (". " + lost if who else "")
        self.tell(why, lost, 2.6)
        self.thor.wiggle()
        self.bad(self.thor)

    def flees(self, it):
        """The kid drops the tree and runs back, and there he can be picked up again."""
        n, x, y = it.n, it.x, it.y
        it.picture, it.feet, it.z = "bare%d" % (n % 5), False, 0
        it.turn(84 * random.choice((-1, 1)), 0.3)
        self.burst("dust", (x, y), 6)
        self.after(1.2, it.remove)
        kid = Actor(WHO[n], x, y, z=6, face="south")
        kid.hop(26, 0.35)
        yield 0.4
        kid.face = "west"
        while kid.x > -44:
            kid.x -= 330 * self.dt
            kid.y = ground(kid.x, y)
            yield
        kid.remove()
        self.coming.append(n)
        yield 0.4
        if self.part == "hill":
            self.comes()

    def shines_on(self):
        """The light goes from one side of the hill to the other and back, higher up or further down every time, so there's a way around it.
        Sometimes it turns round in the middle. The king turns his head first."""
        way = -1                                       # the first time it goes away from him
        while self.part == "hill":
            quick, self.calls = self.calls, None
            if quick:
                x, y = quick
            else:
                way = -way
                x, y = 293 + 134 * way, random.choice([y for y in (250, 270, 299) if abs(y - self.ly) > 8])
                if self.clock and self.clock < 58 and random.random() < 0.34:
                    x = random.randint(210, 330)
                if self.stood > 3:
                    # somebody who has stood there for a while gets a way out: the light ends next to his row and not on it
                    row = [t.x for t in [self.thor] + self.line]
                    x = max(20, min(x, min(row) - 95)) if way < 0 else min(480, max(x, max(row) + 95))
            self.swing = max(self.swing, 9 if quick else 5)
            self.king.face = "south-west" if x > 300 else "west"
            fast = 300 if quick else self.harder(140, 270) * (0.6 if self.beaten > 1 + self.score // 4 else 1)      # slower for somebody who gets caught a lot
            fast *= 1 - 0.06 * self.lost_rounds
            wait = 0.1 if quick else 0.34
            self.to, self.fast, self.leaves = (x, y), fast, self.time + wait
            yield wait
            while self.part == "hill" and not self.calls:
                far = math.sqrt((x - self.lx) ** 2 + (y - self.ly) ** 2)
                if far < 3:
                    break
                step = min(far, fast * self.dt)
                self.goes = (x - self.lx) / far * fast, (y - self.ly) / far * fast
                self.lx, self.ly = self.lx + self.goes[0] * step / fast, self.ly + self.goes[1] * step / fast
                self.puts_light()
                if self.still and abs(self.lx - self.thor.x) < 6 and not self.king.bubble and self.lit(self.thor):
                    self.king.say(random.choice(TREES), 1.5)
                    if self.line and not any(it.bubble for it in self.line) and random.random() < 0.6:
                        random.choice(self.line).say(random.choice(HUSH), 1)
                yield
            self.goes = 0, 0
            if not self.calls:
                # he looks longer at both ends in the beginning, so there's a moment to walk
                rest = random.uniform(0.1, 0.3) + (0.8 if quick else self.harder(0.9, 0.1) + 0.1 * self.lost_rounds)
                self.to, self.leaves = (293 - 134 * (way if not quick else -way), 274), self.time + rest + 0.34
                yield self.until(lambda: self.calls, rest)

    def lights(self, on):
        """His lantern is open, or its little door is shut."""
        self.on = on
        self.pool.alpha, self.beam.alpha, self.glow.shines = (0.85, 0.5, ROUND + 14) if on else (0, 0, 0)
        self.puts_light()

    def puts_light(self):
        """The round spot on the hill, and the way the light takes from his lantern to there."""
        self.pool.x, self.pool.y = self.lx, self.ly + 15
        self.glow.x, self.glow.y = self.lx, self.ly
        dx, dy = FLAME[0] - self.lx, self.ly - FLAME[1]
        far = math.sqrt(dx * dx + dy * dy)
        k = int(clamp((far - 160) // 40, 0, 8))
        self.beam.picture, self.beam.scale = "beam%d" % k, far / (180 + 40 * k)
        self.beam.angle = -math.degrees(math.atan2(dy, dx))

    # ---- the night

    def play(self):
        """The first light comes slowly and waits for him. Then there's wind, there are sheep, the queen walks in her sleep, and thunder."""
        self.job("Hold Space when the light comes", "Then you look like a tree")
        calm = 0
        while calm < 0.5 and not (self.woke and self.time > self.woke + 14):
            if not self.woke and (self.holding or self.used or self.thor.feet):
                self.woke = self.time
            # it goes after him until he has stood still in it once
            dx, dy = self.thor.x - self.lx, self.thor.y - self.ly
            far = max(1, math.sqrt(dx * dx + dy * dy))
            if far > 10:
                k = min(far, (54 if self.time < 8 else 80) * self.dt) / far
                self.lx, self.ly = self.lx + dx * k, self.ly + dy * k
                self.puts_light()
            self.tip.show("space", "Hold", now=self.lit(self.thor))
            calm = calm + self.dt if self.still and self.lit(self.thor) else 0
            yield
        self.king.say("Hm. Just trees.", 1.8)
        self.lesson = True
        yield 0.5
        self.clock = 76
        self.run(self.shines_on())
        self.run(self.more())
        for at, what in ((60, self.thunder), (50, self.windy), (39, self.flock), (25, self.sleepwalk), (21, self.thunder), (12, self.thunder)):
            yield self.until(lambda: self.part != "hill" or self.clock < at)
            if self.part != "hill":
                return
            self.run(what())

    def more(self):
        while self.part == "hill":
            yield 4
            self.comes()
            if self.line and not self.still and not any(it.bubble for it in self.line) and random.random() < 0.45:
                random.choice(self.line).say(random.choice(TALKS), 1.6)

    def tells(self, danger=False):
        many, way = len(self.line), "right" if self.wind > 0 else "left"
        if self.wind and "Lean" in self.tip.text:
            self.job("Hold Space and press %s to lean" % way, "In the wind even a tree bends")
        elif danger:
            self.job("Hold Space until the light is gone", "Then you look like a tree")       # the same as the key over his head
        elif many:
            self.job("Walk right to the castle wall", "%d tree%s you" % (many, " follows" if many == 1 else "s follow"))
        else:
            self.job("Go left and touch a tree", "%d of %d are at the wall" % (len(self.home), KIDS))

    def windy(self):
        self.wind = random.choice((-1, 1))
        self.tell("Wind! Lean with the leaves", "When his light comes, hold Space and press %s" % ("right" if self.wind > 0 else "left"), 4)
        end = self.time + 12
        # when he has just been caught it blows a bit longer, until he has read how to lean
        while self.time < max(end, self.stunned + 1.6) and self.part == "hill":
            leaf = Actor(random.choice(("green-leaf", "maple-leaf", "yellow-leaf")), -20 if self.wind > 0 else 660, random.randint(220, 300), z=random.randint(20, 190), layer="air", shadow=False, rolls=True)
            leaf.glide(leaf.x + 700 * self.wind, leaf.y + random.randint(-10, 20), random.uniform(1, 1.6))
            self.after(1.65, leaf.remove)
            yield 0.12
        self.wind = 0

    def graze(self):
        """Three sheep that are in the play too. As long as nobody looks they walk around on two legs."""
        for i in range(0 if self.sheep else 3):
            one = Actor("sheep_1", 176 + 84 * i + random.randint(-16, 16), (272, 296, 284)[i], shadow=False)
            one.way, one.runs, one.wait, one.mid, one.flees = random.choice((-1, 1)), 0, 0, 250 + 60 * (i - 1), False
            one.voice = Actor(None, one.x, one.y, shadow=False)
            one.attach(one.voice, 0, -152)
            one.pop()
            self.sheep.append(one)

    def herds(self, dt):
        """In the light a sheep lies there like a sheep, and a moment later it walks again."""
        for i, one in enumerate(self.sheep):
            if one.flees:
                continue
            seen = self.out or self.bright > self.time or self.on and self.lit(one, 12)
            down = one.picture == "sheep_down"
            if seen != down and self.time > one.wait:
                one.wait = self.time + (0.9 if seen else 0.5)
                one.picture, one.z = "sheep_down" if seen else "sheep_stands", 0
                self.sound("cloth")
                self.burst("dust", (one.x, one.y), 3)
                if not seen:
                    one.hop(8, 0.2)
                elif self.part == "hill" and self.time > self.quiet and not self.king.bubble:
                    self.quiet = self.time + 5
                    self.king.say("Just sheep.", 1.3)
            elif not down and self.time > one.wait and self.part == "hill":
                if abs(one.x - one.mid) > 70:
                    one.way = 1 if one.x < one.mid else -1
                if abs(one.x - self.thor.x) < 62 and abs(one.y - self.thor.y) < 40:
                    one.way = 1 if one.x > self.thor.x else -1                 # it doesn't stand in front of his face
                hurries = one.y > self.thor.y and abs(one.x - self.thor.x) < 38     # it's right in front of him, so it gets out of there
                one.x += (60 if hurries else 15) * one.way * dt
                one.y = ground(one.x, one.y)
                step = int(self.time * (8 if hurries else 3.4) + i / 2) % 2
                one.flip, one.picture, one.z = one.way < 0, ("sheep_1", "sheep_2")[step], 2 * step

    def bolts(self, one, x, y):
        """It screams, and then it runs away in three big jumps."""
        one.flees, one.z = True, 0
        one.picture, one.flip = "sheep_yells", self.thor.x > one.x
        yield 0.45
        one.flip = x < one.x
        for left in (3, 2, 1):
            one.picture = "sheep_2"
            there = one.x + (x - one.x) / left
            yield one.toss(there, ground(there, one.y + (y - one.y) / left), 0.25, 26)
            one.picture = "sheep_1"
            self.burst("dust", (one.x, one.y), 2)
        one.flees = False

    def flock(self):
        """When a sheep yells, the king looks at the sheep, and that can help."""
        self.graze()
        self.tell("Sheep! Walk around them", "When you bump into one, it yells and the light comes", 5)
        while self.part == "hill":
            for one in self.sheep:
                if self.time > one.runs and self.thor.feet and abs(one.x - self.thor.x) < 40 and abs(one.y - self.thor.y) < 22:
                    one.runs, way = self.time + 2.5, 1 if one.x > self.thor.x else -1
                    x, y = clamp(one.x + way * 170, 130, 410), clamp(one.y + random.randint(-30, 30), 254, 294)
                    self.sound("sheep")
                    if self.time > self.quiet - 4:
                        # one yells and the others only run, and it stands over the trees, so nobody's face is behind it
                        self.quiet = self.time + 5.6
                        one.voice.say("BAAA!", 1, big=True)
                    self.run(self.bolts(one, x, y))
                    self.calls = x, y
            yield

    def king_there(self, there):
        """He stands behind his railing with the lantern, or he's inside."""
        self.king.alpha = self.crown.alpha = self.lantern.alpha = 1 if there else 0
        self.king.shines, self.lantern.shines = (44, 34) if there else (0, 0)

    def sleepwalk(self):
        """The queen walks in her sleep, right through the forest. That's in the play too."""
        queen = Actor("girl-blond-curls", 590, 262, face="west", shines=40, shadow=False)
        queen.attach(Actor("paper_crown", shadow=False, scale=0.8), 0, -52)
        queen.attach(Actor("lit_lantern", shadow=False, scale=0.8), -21, -8)
        self.tell("The queen walks in her sleep", "Don't bump into her", 4)
        voice = Actor(None, 0, 0, shadow=False)
        while queen.x > 30 and self.part == "hill":
            queen.x -= 44 * self.dt
            queen.y = 272 + 16 * math.sin(queen.x / 50)
            if abs(queen.x - self.thor.x) < 32 and abs(queen.y - self.thor.y) < 26 and not voice.bubble:
                voice.x, voice.y = self.thor.x + 78, queen.y - 74            # next to his face and not over it
                if self.thor.feet:
                    voice.say("Oh! A tree.", 1.4)
                    self.calls = queen.x, queen.y
                else:
                    voice.say("Nice tree.", 1.4)
            yield
        queen.remove()
        voice.remove()

    def thunder(self):
        """Somebody says the name of the play. You never do that in a theater."""
        at = self._aimed                               # the arrow over that one covers what the ones next to it say
        who = random.choice((self.line or self.home if at else []) or self.waiting or self.line or self.home or [self.thor])
        who.say("I love Mac...", 0.8)
        yield 0.7
        loud = [who]
        for it in self.line + self.waiting + self.home:
            # not on top of each other
            if len(loud) < 4 and all(abs(it.x - one.x) > 50 for one in loud + [at] * bool(at)):
                it.say("SHHH!", 0.9)
                loud.append(it)
        self.hush = self.time + 1.75
        self.tell("Hold Space! It's going to thunder", "Somebody said the name of the play", 2.4)
        self.shake(2, 1)
        yield 1.1
        self.bright = self.time + 0.55
        self.darkness = 0
        self.sound("thunder")
        self.shake(6, 0.3)
        yield 0.55
        self.darkness = 0.38

    # ---- the giant tree

    def ending(self):
        """All fifteen climb onto each other, and nobody moves while he looks."""
        self.part, self.wind, self.bright = "climb", 0, 0
        self.busy = 0
        self.tip.show()
        self.point()
        self.job("%d tree%s got to the wall" % (len(self.home), "" if len(self.home) == 1 else "s"), "Now all of you climb up")
        self.lights(False)
        if not self.sheep:
            self.graze()
        for k, one in enumerate(self.sheep):
            one.stop()
            one.z, one.flees, one.flip, one.picture = 0, False, False, "sheep_stands"
            one.glide(150 + 66 * k, (274, 285, 277)[k], 1)
        rest = self.line + self.waiting
        here = [it.n for it in self.home + rest]
        late = [self.tree(n, -44 - 40 * k, 270 + 8 * (k % 4)) for k, n in enumerate([n for n in range(KIDS) if n not in here])]
        if rest or late:
            (rest + late)[0].say("Wait for us!", 1.4)
        self.crowd = self.home + rest + late
        for k, it in enumerate(self.crowd):
            it.stop()
            it.angle, it.busy = 0, False
            x = 344 - 30 * (k - 5)
            self.run(self.runs(it, *(self.place(k)[:2] if k < 5 else (x, ground(x, 262 + 17 * (k % 3))))))
        self.thor.angle = 0
        self.run(self.runs(self.thor, 60, 296))
        yield from self.goes_in()
        yield 1.4
        self.placed, self.crowd = self.crowd[:5], self.crowd[5:] + [self.thor]
        for row in range(1, 5):
            stop = random.randint(1, 4 - row) if row in (2, 3) else 9
            for k in range(5 - row):
                yield from self.waits_up()
                if k + 1 == stop < 5 - row:
                    yield from self.comes_out(row)
            if row < 4:
                yield from self.comes_out(row)
        yield from self.face_to_face()

    def place(self, n):
        """Where tree number n belongs: five at the bottom, then four, three, two, and Thor on top."""
        row = 0
        while n >= 5 - row:
            n, row = n - (5 - row), row + 1
        # whoever is higher up stands in front of the ones he stands on, between their two faces, so all fifteen can be seen
        return MIDDLE + (n - (4 - row) / 2) * 46, 296 + row, ROW * row + 2 * row

    def waits_up(self):
        """One more climbs up when he says so. Whoever is too slow for them gets one that climbs by itself."""
        self.ups = 0
        self.job("Press up! One more tree climbs", "%d of 15 are in it" % len(self.placed))
        it = self.crowd.pop(0)
        self.tip.who = it
        self.tip.show("up", "Climb")
        yield self.until(lambda: self.ups, 1.6)
        self.tip.show()
        yield from self.climbs(it, 0.45 if it is self.thor else 0.22)

    def climbs(self, it, seconds):
        x, y, z = self.place(len(self.placed))
        self.placed.append(it)
        self.sound("whoosh")
        it.stop()
        it.angle, it.busy, it.picture, it.trip = 0, False, "left%d" % it.n, it.trip + 1
        yield it.toss(x, y, seconds, 40 + z * 0.3, z)
        it.picture = ("still%d" if z < ROW else "high%d") % it.n       # up there nobody's ivy hangs in the face of the one below
        self.sound("leaves")
        self.burst("dust", (x, y - z), 4)
        self.shake(1.5, 0.12)

    def goes_in(self):
        self.king.face = "north"
        self.sound("door_close")
        self.lights(False)
        yield 0.25
        self.king_there(False)

    def comes_out(self, row):
        """The door creaks, and then he looks down for a moment. A tree in the air is strange even for him."""
        self.job("Don't press anything!", "He's looking at you")
        self.sound("door_open")
        yield 0.45
        king, began, end = self.king, self.time, self.time + random.uniform(1, 1.5)
        self.king_there(True)
        self.lights(True)
        self.pool.alpha, self.swing = 0, 9
        king.face, self.ups, self.out, fell = "south-west", 0, True, []
        king.say(("A bush.", "A hedge?", "A BIG hedge.")[row - 1], 1.4, big=True)
        while self.time < end and not self.ups:
            # his light goes up the whole tree, one row after the other
            k = (self.time - began) / (end - began)
            self.lx, self.ly = 424 + 56 * k, 280 - (ROW * row + 14) * k
            self.puts_light()
            yield
        if self.ups:
            king.say("WHAT is that?", 1.4, big=True)
            self.bad(self.placed[-1])
            for it in self.placed[-2:] if len(self.placed) > 6 else self.placed[-1:]:
                fell.append(it)
                self.fallen += 1
                self.sound("board")
                it.turn(random.choice((-80, 80)), 0.3)
                it.toss(330 + random.randint(-30, 30), 276, 0.4, 30)
                self.shake(4)
                yield 0.18
            yield 0.8
        self.out = False
        yield from self.goes_in()
        for it in fell:
            self.placed.remove(it)
        for it in fell:
            yield from self.climbs(it, 0.3)

    def face_to_face(self):
        """All the noise stops. His face is right in front of Thor's. And then his light goes down to where their feet are."""
        king, thor = self.king, self.thor
        self.job()
        self.sound("door_open")
        yield 0.6
        self.king_there(True)
        king.shines, king.face, self.swing = 62, "west", 6
        yield 1.2
        king.face = "south-west"
        yield 0.8
        king.face = "west"
        # three short ones, because over his crown there's room for one line, and because it's funnier when he takes his time
        king.say("Since when", None, big=True)
        yield 0.9
        king.say("do trees wear", None, big=True)
        king.face, down = "south-west", self.time
        self.lx, self.ly = 474, 150
        self.lights(True)
        while self.time - down < 0.9:
            self.pool.alpha = 0
            self.lx, self.ly = 474 + 12 * (self.time - down), 150 + 144 * (self.time - down)
            self.puts_light()
            yield
        for k, it in enumerate(self.placed):
            if k < 5:
                it.picture = "left%d" % it.n
            else:
                it.z += TOES                           # the five at the bottom stand on their toes, and that lifts all the others
        king.say("SNEAKERS?!", None, big=True)
        self.shake(3, 0.2)
        yield 0.8
        self.ups = 0
        self.job("Press Space and jump out!")
        self.show_key("space", thor)
        yield self.until(lambda: self.ups, 4)
        king.hush()
        self.lights(False)
        yield from self.jump_out()

    def jump_out(self):
        """Fifteen heads come out of fifteen trees, and his crown goes up into the air."""
        king, crown, self.everybody = self.king, self.crown, []
        self.shake(9, 0.5)
        self.sound("laugh")
        king.say("AAAH!", 1.6, big=True)
        king.jump(34, 0.6)
        king.drop(crown)
        x = random.randint(130, 330)
        self.slow(1.3, None, 0.4)
        for k, it in enumerate(self.placed):
            self.burst("confetti", it, 3)
            who = Actor("thor" if it.n == THOR else WHO[it.n], it.x, it.y, z=it.z + 20, face="south")
            self.everybody.append(who)
            it.shines = 0
            it.picture = "bare%d" % (5 if it.n == THOR else it.n % 5)
            lies = it.x + random.randint(-120, 70)
            it.toss(lies, ground(lies) + random.randint(2, 12), 0.8, 50 + it.z)
            it.turn(random.choice((-88, 88)), 0.6)
            if it.n != THOR:
                who.toss(64 + 37 * k, ground(64 + 37 * k, 280 - 16 * (k % 2)), 0.9, 90)
        self.thor = self.everybody[-1]
        self.fell_to = x
        crown.toss(x, 294, 2.9, 190)
        crown.turn(720, 2.9)
        yield self.thor.toss(470, 294, 0.7, 60)
        self.part = "crown"
        self.job("Catch his crown!")
        yield self.until(lambda: crown.z < 8 and crown.y > 290, 4)
        self.part, self.caught_it = "bow", abs(self.thor.x - x) < 44
        self.job()
        crown.angle = 0
        if self.caught_it:
            self.thor.lift(crown)
            self.thor.hop(20)
            self.sound("win")
        else:
            sheep = min(self.sheep, key=lambda one: abs(one.x - x))
            sheep.picture = "sheep_stands"
            yield sheep.glide(x, 292, 0.3)
            sheep.lift(crown)
            sheep.say("Baa.", 1.5)
        yield 0.6
        # it was only a play, and he bows the longest
        middle = 320 if self.caught_it or x < 256 else x + 66          # next to the sheep and not in front of it
        self.thor.glide(middle, 296, 0.5)
        self.darkness = 0.45
        king.shines = 0
        self.after(0.9, self.stage_light)
        self.run(self.comes_down(middle + 48))
        self.cheer([])                                 # nobody jumps, you only hear them
        yield 1.4
        king.face = "south"
        for n in range(2):
            for who in self.everybody + [king]:
                who.grow(0.8, 0.12)
            self.burst("confetti", (160 + 300 * n, 150), 14)
            yield 0.45
            for who in self.everybody:
                who.grow(1, 0.14)
            yield 0.4
        self.finish("The forest got there!" if len(self.home) >= self.goals[0] else "He saw you coming!", "%d of %d trees walked up to his wall." % (len(self.home), KIDS))

    def comes_down(self, x):
        """Nobody jumps off a tower. The king goes inside, and then he comes out of the door down there for the bow."""
        king = self.king
        king.alpha = 0
        yield 0.35
        king.x, king.y, king.alpha = 577, 264, 1
        king.hop(6, 0.2)
        yield king.go_to(x, 294)

    def stage_light(self):
        """His lantern hangs up there all alone, and now it shines on everybody who was in the play."""
        self.lx, self.ly = 320, 262
        self.lights(True)
        self.pool.alpha, self.glow.shines, self.swing = 0, 300, 8

    # ---- his hands

    def press(self, key):
        if key in ("up", "space"):
            self.ups += 1

    def click(self, x, y, thing):
        self.used = True
        self.ups += 1

    def demo(self):
        yield 1.5
        yield self.hold("space", 2.6)
        yield self.hold("left", 0.5)
        yield self.hold("right", 0.9)
        yield self.hold("space", 1)
        yield self.hold("left", 0.5)
        yield self.hold("right", 0.5)
