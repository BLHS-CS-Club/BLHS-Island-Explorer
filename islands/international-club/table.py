"""International Club, the first Monday. A big round table turns, and everybody on it wants something from the other side."""
import math
import random

from minigame import Actor, Game, KeyPlate, Words, chance, clamp, people, pictures, shuffled

# the table from above in thirty steps of 4 degrees, and three more for when it's so fast that you only see rings
pictures("tops.png", 400, 164, ["top%d" % n for n in range(33)], whole=True)
pictures("birthday.png", 70, 69, ["cake%d" % n for n in range(9)], whole=True)        # so many pieces are left
pictures("gulls.png", 104, 88, "gull_stands gull_brakes gull_screams gull_up gull_down gull_holds", whole=True)

CX, CY, WIDE, DEEP = 320, 184, 200, 72                  # the middle of the table, and half of how wide and deep it looks
HOME, SEATS, STEP = 0.7, 9, 40                          # a dish stands at 0.7, the edge is at 1, and there's a seat every 40 degrees
SHOVE, ROLLS, HOLDS, WALKS, MOST = 110, 150, 900, 100, 430    # one push, how fast it gets slower, both paws on it, the key held down
SLIPS = 170                                             # from here on the soup slides
FRIENDS = people("girl-headscarf boy-red-hair girl-curls boy-letterman girl-black-headscarf boy-teal-shirt girl-braids boy-sweater")
DRY = ["gimbap", "delight", "dumplings", "tacos", "salad", "melon", "flatbread"]
SOUPS = ["pho", "red_soup"]
NAMES = {"gimbap": "gimbap", "delight": "Turkish Delight", "dumplings": "dumplings", "tacos": "tacos", "salad": "salad", "melon": "watermelon",
         "flatbread": "flatbread", "pho": "pho", "red_soup": "borscht", "cake": "cake"}
DRAGS = {"Hold the right arrow key.": "Drag the front of it to the right.", "Hold the left arrow key.": "Drag the front of it to the left.",
         "Hold an arrow key, and let go to stop.": "Drag it, and hold still to stop.", "Space stops the table.": "Drag it slowly.",
         "Scare the gull! Tap one arrow fast.": "Scare the gull! Drag it fast.", "Get it back! Tap one arrow key fast!": "Get it back! Click as fast as you can!"}
TRUE = {"pho": "People eat pho for breakfast.", "red_soup": "The red comes from beets.", "gimbap": "Gimbap is picnic food.", "delight": "This one tastes like roses."}
SIDES = ["east", "south-east", "south", "south-west", "west", "north-west", "north", "north-east"]
BACK = 113                                              # the two at the back: right under the line on top, and over everybody's head
CLOUDS = [(320, 236), (112, 286), (52, 178), (92, 112), (184, BACK), (456, BACK), (548, 112), (588, 178), (528, 286)]
FEED = "Turn every dish to whoever wants it"


def around(angle, far=1):
    """A spot on the table. 0 is on the right, 90 is close to us, and far is 0 in the middle and 1 at the edge."""
    a = math.radians(angle)
    return CX + WIDE * far * math.cos(a), CY + DEEP * far * math.sin(a)


class Table(Game):
    title = "The Table Turns"
    how = "Everybody here is thinking of a dish. Turn the table until that dish stands in front of them. Feed as many people as you can before 3:30."
    controls = [("left right", "turn the table"), ("space", "stop it"), ("drag", "turn the table with it, or click to stop it")]
    scene = "harbor"
    goals = (20, 44, 62)
    school = "International Club meets {days} in {where}, from {time}."
    moves = []
    darkness = 0.5

    def start(self):
        self.turned, self.spin, self.went, self.still, self.stands, self.way = 0, 0, 0, 0, True, 1
        self.grab, self.many, self.fed, self.asked, self.reads, self.part, self.top_speed = None, 1, 0, 0, False, "food", 0
        self.cake, self.gull, self.next_one, self.pushed, self.creaks, self.wet, self.told, self.hears = None, None, None, 0, 0, 0, [], 0
        self.job, self.stopping, self.by_hand, self.reading = None, False, False, (None, None)
        self.lesson, self.taps, self.rests, self.helps, self.wrongs, self.wave = True, False, 0, None, 0, 0
        self.sheets()
        self.table = Actor("top0", CX, 165.4, z=165.4 - 276, shadow=False)
        self.dishes = [None] * SEATS
        self.thor = Actor("thor", CX, 324, face="north", shadow=False, seat=0)
        self.paws = [Actor("paw_left", 0, 0, shadow=False, home=276), Actor("paw_right", 0, 0, shadow=False, home=364)]
        self.friends, self.named = [], []
        seats = shuffled([1, 2, 3, 4, 6, 7, 8])
        for p in FRIENDS:
            seat = 5 if p == "girl-curls" else seats.pop()
            f = Actor(p, 0, 0, shadow=False, seat=seat, wants=None, reads=False, full=0, low=0, lean=0, looks=0)
            f.cloud = Actor("thought", 0, 0, layer="screen", shadow=False, alpha=0)
            f.dot = Actor("thought_dot", 0, 0, layer="screen", shadow=False, alpha=0)
            f.dream = Actor("gimbap", 0, 0, layer="screen", shadow=False, alpha=0)
            f.word = Words("", 0, 0, size=2, color="#fff4d8", plate=True, layer="screen")
            f.mouth = Actor(None, 0, 0, layer="screen", shadow=False)
            self.sit(f, 90 + STEP * seat)
            self.friends.append(f)
        self.her = [f for f in self.friends if f.picture == "girl-curls"][0]
        self.letterman = [f for f in self.friends if f.picture == "boy-letterman"][0]
        for slot, kind in zip((7, 1, 3, 5, 0), ["dumplings"] + shuffled([k for k in DRY if k != "dumplings"])):
            self.put(kind, slot)
        self.place()
        self.tip = KeyPlate(None, "", None, CX, 286, layer="screen")
        self.every(0.35, self.life)

    def life(self):
        """Steam over the soups, and drops on the railing."""
        for d in self.dishes:
            if d and d.wet and not d.up and abs(self.spin) < 120 and chance(0.6):
                self.run(self.steams(d))
        self.burst("drops", (random.choice([random.uniform(6, 215), random.uniform(425, 634)]), 63), 1)

    def steams(self, d):
        p = Actor("puff", d.x + random.uniform(-6, 6), d.y + 0.3, z=d.z + 20, shadow=False, alpha=0.4, scale=0.7)
        for n in range(40):
            p.z += 0.45
            p.x += 0.25 * math.sin(n / 5)
            p.alpha = 0.4 * (1 - n / 40)
            yield
        p.remove()

    def thunder(self):
        """A flash over the harbor, and a moment later you hear it."""
        dark, self.darkness = self.darkness, 0
        yield 0.1
        self.darkness = dark
        yield 0.7
        self.sound("thunder")
        self.shake(2, 0.5)

    def sheets(self):
        """The harbor in the rain, and the roof we sit under."""
        self.steps = 0
        Actor("pavilion", CX, 342, layer="floor", shadow=False)
        self.lantern = Actor("big_lamp", CX, 28, layer="air", joint="top", shadow=False, swing=0, push=0)
        self.light = Actor(None, CX, 150, shines=235)
        self.rains = [Actor("rain", CX, 300 + n, layer="floor", shadow=False, alpha=0.8) for n in range(2)]
        self.ferry = Actor("ferry", 800, 310, z=246, layer="floor", shadow=False, tint="#7d98a6")
        self.time_now = Words("Monday 2:30", 606, 34, color="#ffd98a", plate=True)

    # ---- who sits where, and what stands where

    def sit(self, f, angle):
        f.at_angle = angle
        a = math.radians(angle)
        f.home = CX + 214 * math.cos(a), CY + 84 * math.sin(a) + 34
        f.x, f.y = f.home
        f.face = self.side(CX - f.x, (CY + 34 - f.y) * 2)

    def speaks(self, f, text, seconds):
        """The two at the back sit right under the line on top, so what they say stands next to them, and at the sides it would be in front of somebody else."""
        if f.home[1] > 250:
            f.say(text, seconds)
            return
        line = len(text) if len(text) < 24 else len(text) / 2 + 1
        f.mouth.x, f.mouth.y = f.home[0] + math.copysign(27 + (1.8 * line if f.home[1] < 150 or f.home[1] > 200 else 0), f.home[0] - CX), max(112, f.home[1] - 62)
        for w in self.named:
            if self.covers(w, f.mouth):
                w.alpha = 0
        f.mouth.say(text, seconds)

    def covers(self, name, mouth):
        """The name of a dish is bigger and would be in front of what somebody says right there."""
        return abs(mouth.x - name.x) < 190 and abs(mouth.y - name.y) < 50

    def hushes(self, f):
        f.hush()
        f.mouth.hush()

    def side(self, x, y):
        return SIDES[round(math.degrees(math.atan2(y, x)) / 45) % 8]

    def put(self, kind, slot, high=0):
        """A new dish comes down on the table."""
        dish = Actor("cake8" if kind == "cake" else kind, 0, 0, shadow=False, kind=kind, slot=slot, far=HOME, up=high, tips=0, wet=kind in SOUPS)
        self.dishes[slot] = dish
        return dish

    def place(self):
        """Everything on the table goes along with it, and leans out when it's fast."""
        self.table.picture = "top%d" % (30 + self.steps % 3 if abs(self.spin) > 330 and self.steps % 2 else int(self.turned % 120 / 4) % 30)
        for dish in self.dishes:
            if dish:
                self.stand(dish, self.turned + 90 + STEP * dish.slot)

    def stand(self, thing, angle):
        x, y = around(angle, thing.far)
        thing.x, thing.y = x, 166 + (y - 98) * 0.1 + (0.2 if getattr(thing, "at_angle", None) is not None else 0)
        thing.z = thing.y - y - 8 + thing.up
        thing.angle = clamp((x - CX) / WIDE, -1, 1) * min(1.4, (self.spin / 220) ** 2) * 14

    def shift(self):
        return round(self.turned / STEP) % SEATS

    def front_of(self, f, shift=None):
        """What stands in front of somebody, now or after the table has turned."""
        return self.dishes[(f.seat - (self.shift() if shift is None else shift)) % SEATS]

    def need(self, f):
        """How far the table has to turn for this one, or None when the dish isn't there."""
        for d in self.dishes:
            if d and d.kind == f.wants and not d.up:
                return (f.seat - d.slot) % SEATS

    # ---- the story

    def play(self):
        yield from self.first()
        self.lesson = False
        self.clock = self.length = 94
        self.many = 2
        self.tell(FEED, "Hold an arrow key, and let go to stop.")
        self.after(7, self.tell)
        yield from self.late(88)
        self.many = 3
        yield from self.late(80)
        yield from self.soup()
        yield from self.late(63)
        yield from self.bird()
        yield from self.late(47)
        yield from self.swap()
        self.many, self.reads = 4, True
        yield from self.late(30)
        yield from self.cakes()

    def first(self):
        """Two people, one after the other: first the right key, then the left one. Nothing can go wrong, because the table stops there by itself."""
        self.ask(self.her, self.dishes[7])
        self.call("Turn the dumplings to her!", "Hold the right arrow key.")
        self.point(self.dishes[7])
        yield self.until(lambda: self.fed)
        self.point()
        yield 1.1
        two = [f for f in self.friends if f is not self.her and self.front_of(f, self.shift() + 2)]
        f = random.choice(two)
        dish = self.front_of(f, self.shift() + 2)
        self.ask(f, dish)
        self.call("Now turn the %s to %s!" % (NAMES[dish.kind], "her" if "girl" in f.picture else "him"), "Hold the left arrow key.")
        self.point(dish)
        since = self.time
        yield self.until(lambda: self.fed > 1 or self.time - since > 20)
        self.point()

    def late(self, seconds):
        """Until there's only so much time left, or none at all."""
        yield self.until(lambda: self.clock is None or self.clock < seconds)

    def call(self, text=None, sub=None, seconds=None, over=None):
        """The line on top says what his hand is on, the keys or the mouse."""
        self.reading = text, sub
        if self.by_hand:
            text, sub = DRAGS.get(text, text), DRAGS.get(sub, sub)
        super().call(text, sub, seconds, over)

    def tell(self, text=None, sub=None):
        """The line on top says what to do. Under it stands how many had something so far, because a line that changes all the time would fade in all the time."""
        self.job = text or FEED
        self.call(self.job, sub if sub or text else "%d dish%s so far" % (self.score, "" if self.score == 1 else "es"))

    def soup(self):
        """Two soups come, and those slide."""
        self.tell("Soup! Turn slowly, or it slides off.", "Space stops the table.")
        self.after(5, self.tell)
        self.run(self.thunder())
        empty = [n for n in range(SEATS) if not self.dishes[n]]
        for kind, slot in zip(SOUPS, shuffled(empty)):
            self.run(self.lands(kind, slot))
            yield 0.6
        self.fill()

    def fill(self, gap=0.4):
        """Whatever isn't on the table comes down on an empty place."""
        left = shuffled([k for k in DRY + (SOUPS if self.clock and self.clock < 82 else []) if not any(d and d.kind == k for d in self.dishes)])
        for n, (kind, slot) in enumerate(zip(left, shuffled([n for n in range(SEATS) if not self.dishes[n]]))):
            self.after(gap * n, self.lands, kind, slot)

    def lands(self, kind, slot):
        if self.dishes[slot] or self.part != "food":
            return
        dish = self.put(kind, slot, 190)
        self.place()
        yield from self.falls(dish)

    def falls(self, dish):
        fast = 60
        while dish.up > 0:
            fast += 1500 * self.dt
            dish.up = max(0, dish.up - fast * self.dt)
            self.place()
            yield
        self.sound("plate")
        self.shake(2, 0.15)
        self.burst("drops" if dish.wet else "dust", dish, 5)
        dish.pop(1.15)
        self.looks()

    def bird(self):
        """A gull lands in the middle and eats one plate after the other, until the table's too fast for it."""
        self.gull = g = Actor("gull_up", 700, 166, z=150, shadow=False, far=0, at_angle=0, up=0, flip=True)
        self.sound("gull")
        n = 0
        while n < 54:
            n += 1
            g.x, g.z = 700 - 380 * n / 54, 150 - 190 * (n / 54) ** 2
            g.picture = "gull_up" if n // 6 % 2 else "gull_down"
            yield
        g.thump(2)
        self.tell("Scare the gull! Tap one arrow fast.", "It only leaves when the table is fast.")
        g.at_angle, g.far, g.eats, fast, since = self.turned + 90, 0.0, 0, 0, self.time
        while fast < 0.35 and self.time - since < 14:
            much = abs(self.spin)
            g.far = clamp(g.far + ((much / 140) ** 2 - 1) * 0.5 * self.dt, 0, 0.62)
            fast = fast + self.dt if much > 185 - 20 * self.lost_rounds else 0
            g.eats += self.dt if much < 60 else 0
            g.picture = "gull_screams" if much > 170 else "gull_brakes" if much > 60 else "gull_stands"
            self.stand(g, self.turned + g.at_angle)
            g.angle = clamp(-self.spin / 9, -28, 28)
            if g.eats > 2.5:
                g.eats = 0
                self.peck(g)
            yield
        self.gull, self.went = None, 0
        self.sound("gull")
        self.sound("flock")
        self.run(self.label("Bye!" if fast else "Now it's full.", CX, CY, 1.1, "#ffe28a" if fast else "#ff9c80"))
        self.burst("smoke", (g.x, g.y - g.z), 6)
        self.run(self.leaves(g))
        self.tell()
        self.fill()

    def leaves(self, g):
        """It goes past the boy in the letterman jacket and takes his dumpling along."""
        f, x, y = self.letterman, g.x, g.y - g.z
        g.layer, g.z = "air", 0
        for n in range(1, 31):
            much = n / 30
            g.x, g.y = x + (f.x - x) * much, y + (f.y - 40 - y) * much - 30 * math.sin(math.pi * much)
            g.flip, g.picture = f.x > x, "gull_up" if n // 4 % 2 else "gull_down"
            g.angle = 0
            yield
        food = Actor("p_dumplings", g.x, g.y, shadow=False, scale=0.5, layer="air")
        f.wiggle()
        self.speaks(f, "My dumpling!", 1.6)
        self.sound("huh")
        way = 1 if f.x > CX else -1
        for n in range(70):
            g.x, g.y = g.x + way * 5, g.y - 2.4
            food.x, food.y = g.x + way * 14, g.y + 4
            g.picture = "gull_up" if n // 4 % 2 else "gull_down"
            yield
        g.remove()
        food.remove()

    def peck(self, g):
        near = [d for d in self.dishes if d and not d.up]
        if len(near) < 5:
            return
        d = random.choice(near)
        self.sound("fruit" if d.kind == "melon" else "crab")
        self.burst("dust", d, 6)
        self.dishes[d.slot] = None
        d.fly_into(g, 0.3, 20)
        for f in self.friends:
            if f.wants == d.kind:
                f.wants = None
                self.dream(f, False)
                f.wiggle()

    def swap(self):
        """Everybody gets up, runs around the table and sits down somewhere else."""
        self.tell("Everybody changes seats!")
        self.after(3, self.tell)
        self.sound("runners")
        self.part = "swap"
        for f in self.friends:
            f.mouth.hush()
            if f.wants:
                self.dream(f, False)
        seats = [f.seat for f in self.friends]
        new = shuffled(seats)
        while any(a == b for a, b in zip(seats, new)):
            new = shuffled(seats)
        ways = []
        for f, seat in zip(self.friends, new):
            far = (seat - f.seat) * STEP
            ways.append((f.at_angle, far))
            f.seat = seat
        for n in range(1, 91):
            much = n / 90
            for f, (was, far) in zip(self.friends, ways):
                # nobody runs through him, so they all go behind the table
                self.sit(f, was + far * much * much * (3 - 2 * much))
                f.z = 5 * abs(math.sin(n * 0.35))
            yield
        self.part = "food"
        for f in self.friends:
            f.full, f.z = self.time + 0.4, 0
            if f.wants:
                self.dream(f, True)

    # ---- the cake

    def cakes(self):
        """The lantern goes out, and the only light is on the cake. Too fast, and the candles are out as well."""
        self.part = "cake"
        self.grab = None
        for f in self.friends:
            f.wants = None
            self.dream(f, False)
        self.sound("thunder")
        self.shake(5, 0.5)
        self.light.shines = 0
        self.darkness = 0.93
        self.lantern.glide(CX, -130, 0.8)                    # somebody pulls it up, so the cake isn't behind it
        for n, d in enumerate(self.dishes):
            if d:
                self.after(0.06 * n, self.clear, d)
        self.dishes = [None] * SEATS
        self.call()
        yield 0.9
        slot = -self.shift() % SEATS
        self.cake = c = self.put("cake", slot, 190)
        c.lit_up, c.wind, c.again = 4, 0, 0
        self.flames = [Actor("flame", 0, 0, shadow=False, layer="air", joint="bottom") for i in range(4)]
        self.glow()
        yield from self.falls(c)
        job = "Bring the cake to the orange lantern"
        self.tell(job, "Slowly, or the candles go out.")
        self.lamp = Actor("lantern-orange", 0, 0, layer="air", joint="top", shadow=False, swings=9, alpha=0)
        for f in self.friends:
            f.hop(12)
            self.sound("huh")
            yield 0.09
        yield 0.5
        until, left = self.time + 21, list(self.friends)
        while left and self.time < until:
            near = [f for f in left if 2 <= min(self.far_to(f), 9 - self.far_to(f)) <= 4]
            f = self.next_one = random.choice(near or left)
            left.remove(f)
            self.speaks(f, "Me next!", None)
            f.wants = "cake"
            self.sound("match")
            wave = 0
            while f.wants and self.time < until:
                wave += self.dt
                if wave > 0.7:
                    wave = 0
                    f.hop(10)
                self.holds_up(f)
                yield
            self.lamp.shines = self.lamp.alpha = 0
            self.hushes(f)
        self.next_one = None
        self.lamp.remove()
        yield from self.gulls()

    def holds_up(self, f):
        """A paper lantern in the dark, so he sees from anywhere who's next."""
        side = 1 if f.home[0] < CX else -1                   # on the side of the table, so nobody's face is behind it
        if f.home[1] > 250:
            side = -side                                     # the two in front hold it on the other side, because the key hangs there
        self.lamp.x, self.lamp.y, self.lamp.z = f.x + side * 21, f.y + 1, f.z + 34
        self.lamp.alpha, self.lamp.shines = 1, 46 + 3 * math.sin(self.time * 7)

    def far_to(self, f):
        return (f.seat - self.cake.slot - self.shift()) % SEATS

    def clear(self, d):
        d.fly_into(min(self.friends, key=lambda f: abs(f.x - d.x) + abs(f.y - d.y)), 0.35, 40)

    def glow(self):
        c = self.cake
        c.shines = 62 + 26 * c.lit_up + 4 * math.sin(self.time * 13)
        lean = clamp(self.spin / 90, -1.3, 1.3) * 62
        for n, fl in enumerate(self.flames):
            fl.alpha = 1 if n < c.lit_up else 0
            fl.x, fl.y = c.x + (-17, -7, 5, 16)[n], c.y - c.z - (55, 58, 55, 55)[n]
            fl.angle = lean + 8 * math.sin(self.time * 11 + n * 2)

    def candles(self, dt):
        """One goes out when the table's too fast for a moment, and he needs a second to light it again."""
        c = self.cake
        if c.up:
            return
        if abs(self.spin) > 92 and c.lit_up:
            c.wind += dt
            c.again = 0
            if c.wind > 0.3:
                c.wind = 0.05
                c.lit_up -= 1
                self.sound("puff")
                self.burst("smoke", (c.x, c.y - c.z - 58), 3)
        else:
            c.wind = max(0, c.wind - dt)
            if c.lit_up < 4 and abs(self.spin) < 70:
                c.again += dt
                if c.again > 1:
                    c.again = 0
                    c.lit_up += 1
                    self.sound("match")
        self.glow()

    # ---- the last part: five gulls sit on the table, and one of them has his piece

    def gulls(self):
        self.part, self.clock = "gulls", None
        for f in self.friends:
            self.hushes(f)
            f.wants = None
        c, self.cake = self.cake, None
        self.dishes = [None] * SEATS
        for fl in self.flames:
            fl.remove()
        self.sound("switch")
        self.light.shines = 235
        self.darkness = 0.5
        self.lantern.glide(CX, 28, 0.6)
        self.lantern.push = 60
        self.birds = []
        for n, (at, far) in enumerate(((95, 0.62), (170, 0.55), (250, 0.6), (310, 0.5), (25, 0.55))):
            g = Actor("gull_stands", 0, 0, shadow=False, far=far, at_angle=at - self.turned, up=0, flip=n % 2 == 0, limit=(540, 200, 290, 380, 460)[n], over_it=0)
            self.birds.append(g)
            self.stand(g, self.turned + g.at_angle)
        c.remove()
        self.sound("gull")
        self.shake(3)
        self.thief = self.birds[0]
        self.piece = Actor("slice", 0, 0, shadow=False, layer="air")
        self.thor.say("That's my piece!", 1.6)
        yield 0.8
        self.job = "gulls"
        began = self.time
        fly = 0
        while self.birds:
            turns = abs(self.spin) / 6
            self.top_speed = max(self.top_speed, turns)
            easy = max(0, self.time - began - 5) * 30
            self.call("Get it back! Tap one arrow key fast!", "%d turn%s a minute" % (turns, "" if int(turns) == 1 else "s"))
            for g in list(self.birds):
                self.holds_on(g, max(120, g.limit - easy), g is self.birds[1 if len(self.birds) > 1 else 0])
            fly += self.dt * abs(self.spin) / 80
            if fly > 1:
                fly = 0
                self.paper()
            for f in self.friends:
                f.lean = clamp((abs(self.spin) - 120) / 300, 0, 1)
            if self.time - began > 18:
                break                                   # even a gull gets full
            yield
        yield from self.ends()

    def holds_on(self, g, limit, turn):
        """They slide off one after the other. The last one only holds on with its beak, and flies behind the table like a flag."""
        much, last = abs(self.spin) / limit, g is self.thief
        if not turn:
            much = min(much, 0.8)
        g.over_it = g.over_it + self.dt if much > 1 else max(0, g.over_it - self.dt * 0.5)
        g.far = clamp(0.55 + 0.5 * much * much, 0.55, 1.02)
        self.stand(g, self.turned + g.at_angle)
        out = clamp((g.x - CX) / WIDE, -1, 1)
        g.angle = clamp(-self.spin / 12, -35, 35) if much < 0.75 else out * 75 + 14 * math.sin(self.time * 40)
        g.picture = "gull_stands" if much < 0.25 else "gull_brakes" if much < 0.6 else "gull_screams" if not (last and turn and much > 0.8) else "gull_holds"
        g.flip = self.spin > 0 if abs(self.spin) > 40 else g.flip
        if last:
            self.piece.x, self.piece.y = g.x + (12 if g.flip else -12), g.y - g.z - 4
        if g.over_it > (1.5 if last else 0.35):
            self.birds.remove(g)
            self.sound("gull")
            self.shake(3 + len(self.birds), 0.2)
            self.burst("smoke", (g.x, g.y - g.z - 8), 6)
            self.run(self.away(g, out))

    def away(self, g, out):
        g.layer = "air"
        x = 7 * (out if abs(out) > 0.35 else math.copysign(0.35, out or 1))
        y = g.y - g.z
        g.z = 0
        g.flip = x > 0
        for n in range(70):
            g.x += x
            y -= 1.4 + n * 0.05
            g.y, g.angle = y, g.angle * 0.9
            g.picture = "gull_up" if n // 4 % 2 else "gull_down"
            yield
        g.remove()

    def paper(self):
        """Napkins and paper plates fly off like frisbees."""
        at = random.uniform(0, 360)
        for f in self.friends:
            if "headscarf" in f.picture and abs((90 + STEP * f.seat - at + 180) % 360 - 180) < 30:
                at += 60                                   # not right past the two with a headscarf
        x, y = around(at)
        p = Actor(random.choice(["napkin", "party_plate"]), x, y, layer="air", shadow=False)
        p.turn(random.choice([-500, 500]), 0.8)
        self.after(0.01, self.sails, p, at)
        if chance(0.6):
            self.burst("sparks", (around(random.uniform(40, 140))[0], 262), 3)

    def sails(self, p, at):
        a = math.radians(at)
        yield p.glide(CX + 520 * math.cos(a), CY - 60 + 240 * math.sin(a), 0.8)
        p.remove()

    def ends(self):
        """The piece comes down on the plate of the boy who lost his dumpling, and he gives half of it back."""
        self.job = None
        self.call()
        f, p = self.letterman, self.piece
        for g in self.friends:
            g.lean = 0
        for g in self.birds:                                     # the ones that are full leave, too
            self.run(self.away(g, clamp((g.x - CX) / WIDE, -1, 1)))
        self.birds = []
        self.slow(1.2, None, 0.35)
        self.sound("whoosh")
        yield p.toss(f.x, f.y - 10, 0.9, 110)
        self.sound("win")
        self.burst("confetti", p, 14)
        self.darkness = 0.12
        f.hop(14)
        self.score += 1
        yield 0.7
        half = Actor("slice", p.x, p.y, shadow=False, layer="air")
        f.say("Half of it's yours.", 2)
        yield half.toss(self.thor.x, 236, 0.6, 50)
        self.burst("hearts", (CX, 240), 6)
        self.cheer(self.friends, 1.6)
        yield 1.6
        self.best("turns", int(self.top_speed))
        self.finish("It's 3:30!", "You fed %d dishes to eight people." % self.score, "Your table did %d turns a minute." % self.top_speed)

    # ---- what they think of

    def ask(self, f, dish):
        f.wants, f.since = dish.kind, self.time
        f.reads = self.reads and (dish.kind in TRUE or len(NAMES[dish.kind]) < 8 and chance(0.4))
        self.dream(f, True)
        f.cloud.pop(1.2)
        self.sound("think")
        self.looks()

    def looks(self):
        """Something new is there, so everybody has another look at what stands in front of them."""
        if not self.spin:
            self.stands, self.still = False, 0

    def dream(self, f, shown):
        x, y = CLOUDS[f.seat % SEATS]
        f.cloud.x, f.cloud.y, f.dream.x, f.dream.y, f.dream.z = x, y, x, y + 1, 9
        f.dot.x, f.dot.y = (x + f.home[0]) / 2, (y - 4 + f.home[1] - 58) / 2
        f.dream.picture = f.wants or "gimbap"
        for a in (f.cloud, f.dot, f.dream):
            a.alpha = 1 if shown else 0
        f.word.text = NAMES[f.wants] if shown and f.reads and f.wants else ""
        f.word.x, f.word.y = x, y + 12
        if f.word.text == NAMES["delight"]:                      # so wide that it has to stay away from people's faces
            f.word.x = clamp(x + (24 if x > CX else -24), 72, 568)
            f.word.y = {112: 71, 178: 208}.get(y, y + 12)
            if y == BACK:                                        # no room for it up there, and the picture says it
                f.word.text = ""

    def label(self, text, x, y, seconds=1.1, color="#fff4d8"):
        """A few words on a dark plate, so they can be read over the table and over people."""
        w = Words(text, x, y, size=2, color=color, plate=True, layer="screen")
        w.pop(1.15)
        if any(f.mouth.bubble and self.covers(w, f.mouth) for f in self.friends):
            w.alpha = 0
        self.named.append(w)
        yield seconds
        self.named.remove(w)
        w.remove()

    def wish(self):
        """Somebody gets hungry. Often it fits with what somebody else wants already, so one stop feeds both of them."""
        free = [f for f in self.friends if not f.wants and self.time > f.full]
        there = [d for d in self.dishes if d and not d.up]
        if not free or not there:
            return
        f, now = random.choice(free), self.shift()
        taken = [g.wants for g in self.friends if g.wants]
        shifts = [s for s in (self.need(g) for g in self.friends if g.wants) if s is not None and s != now]
        fits = [self.front_of(f, s) for s in shifts]
        fits = [d for d in fits if d and not d.up and d.kind not in taken]
        others = [d for d in there if d.kind not in taken and d is not self.front_of(f)]
        if fits and random.random() < 0.6:
            self.ask(f, random.choice(fits))
        elif others:
            self.ask(f, random.choice(others))

    # ---- the table

    def click(self, x, y, thing):
        self.grab = self.hand(x, y) - self.turned
        if not self.by_hand:
            self.by_hand = True
            self.call(*self.reading)
        if self.job == "gulls":
            self.shove(self.way)                         # with the mouse every click is a push here

    def press(self, key):
        if self.by_hand:
            self.by_hand = False
            self.call(*self.reading)
        if key == "left" or key == "right":
            self.taps = False
            # with the gulls every push helps, even when he takes turns with the two keys
            self.shove(self.way if self.job == "gulls" and abs(self.spin) > 40 else 1 if key == "left" else -1)

    def shove(self, way):
        """Every press is a push on top of what the table's doing already. A cake is heavier than it looks."""
        much, most = (42, 170) if self.part == "cake" else (SHOVE, 720 if self.part == "gulls" else MOST)
        self.spin = clamp(self.spin + way * much, -most, most)
        self.pushed, self.way = 1, way
        self.sound("shove")

    def hand(self, x, y):
        return math.degrees(math.atan2((y - CY) / DEEP, (x - CX) / WIDE))

    def reach(self, speed, much):
        """The table gets closer to a speed, but only this much at once."""
        self.spin += clamp(speed - self.spin, -much, much)

    def push(self, dt):
        """What his hands do to it. The key held down walks along with it, Space or a still mouse holds it."""
        cake, storm = self.part == "cake", self.part == "gulls"
        busy = still = False
        self.stopping = self.held("space")
        if self.grab is not None and self.mouse_down and self.mouse and not storm:
            far = self.hand(*self.mouse) - self.grab - self.turned
            far -= 360 * round(far / 360)
            self.stopping = abs(far) < 2 and abs(self.spin) > 40
            most = 170 if cake else 460
            self.reach(clamp(far * 9, -most, most), (500 if cake else 2200) * dt)
            still = abs(self.turned - round(self.turned / STEP) * STEP) > 9      # his hand holds it between two seats
            if abs(far) > 4:
                busy, self.way = True, 1 if far > 0 else -1
                self.pushed = max(self.pushed, 0.4)
        else:
            self.grab = None
            way, walks = 0 if self.taps else -self.arrows[0], 60 if cake else WALKS
            if self.stopping:
                self.reach(0, HOLDS * dt)
            elif way and self.spin * way < walks and not storm:
                self.reach(walks * way, 600 * dt)
                busy, self.way = True, way
                self.pushed = max(self.pushed, 0.5)
            elif storm:
                self.reach(0, (150 + 0.9 * abs(self.spin)) * dt)
            else:
                self.reach(0, (60 if cake else ROLLS) * dt)
        if busy or still or abs(self.spin) > 50:
            self.stands, self.still = False, 0
        elif not storm:
            self.settle(dt)
        if self.stopping and abs(self.spin) > 60:
            self.creaks -= dt
            if self.creaks < 0:
                self.creaks = 0.3
                self.sound("creak")
                self.burst("dust", (276, 268), 2)
                self.burst("dust", (364, 268), 2)

    def settle(self, dt):
        """Under 50 it clicks into the next seat, the way it was going."""
        way = 0 if self.stopping or self.by_hand else (self.spin > 0) - (self.spin < 0)
        to = round((self.turned + way * 8) / STEP) * STEP
        # close counts: a bit too far or not far enough, and it still goes to the seat where somebody gets something
        glad = [g for g in self.goals_near() if abs(g - self.turned) < 31 + 2 * self.lost_rounds]
        if glad and not self.stopping:
            to = min(glad, key=lambda g: abs(g - self.turned))
        if abs(to - self.turned) > 0.8:
            self.reach(clamp((to - self.turned) * 10, -60, 60), 900 * dt)
            return
        if self.spin or self.turned != to:
            self.turned, self.spin = to, 0
            self.place()
            if not self.stands:
                self.sound("clack")
        self.still += dt
        if not self.stands and self.still > 0.2:
            self.stands = True
            self.stopped()

    def update(self, dt):
        self.push(dt)
        if not self.arrows[0]:
            self.taps = False
        if self.spin:
            before = self.turned // STEP
            self.turned += self.spin * dt
            self.went += abs(self.spin) * dt
            if self.turned // STEP != before:
                self.sound("tick")
            if self.lesson:
                self.catches()
        self.guide(dt)
        self.slide(dt)
        self.place()
        self.body(dt)
        if self.cake:
            self.candles(dt)
        if self.clock is not None:
            minutes = int(clamp((self.length - self.clock) / (self.length - 8), 0, 1) * 59)
            self.time_now.text = "Monday %d:%02d" % (2 + (30 + minutes) // 60, (30 + minutes) % 60)
        if self.part == "food" and not self.lesson and self.time > self.asked and sum(1 for f in self.friends if f.wants) < self.many:
            self.asked = self.time + random.uniform(0.15, 0.4)
            self.wish()

    def nearest(self):
        """Who he can feed with the shortest turn, which dish that takes, and how many seats it is. More than 0 is the left key.
        It stays the same one until that one has something, or the key would jump from one side to the other."""
        ways = []
        for f in self.friends:
            dish = self.cake or next((d for d in self.dishes if d and d.kind == f.wants and not d.up), None)
            if f.wants and dish and not dish.up:
                ways.append(((f.seat - dish.slot - self.turned / STEP + 4.5) % SEATS - 4.5, f, dish))
        best = min(ways, key=lambda w: (w[1] is not self.helps, abs(w[0]))) if ways else None
        self.helps = best and best[1]
        return best

    def goals_near(self):
        """Where the table has to stop so that somebody gets something, each of them the closest way round."""
        goals = []
        for f in self.friends:
            if f.wants:
                slot = self.cake.slot if self.cake else next((d.slot for d in self.dishes if d and d.kind == f.wants and not d.up), None)
                if slot is not None:
                    seats = f.seat - slot
                    goals.append((seats + SEATS * round((self.turned / STEP - seats) / SEATS)) * STEP)
        return goals

    def catches(self):
        """In the first two turns the table stops by itself when the dish is there, and it waits until he lets go of the key."""
        to = self.nearest()
        if to and abs(to[0]) < 0.12:
            self.grab = None
            self.turned, self.spin, self.stands, self.still, self.taps = round(self.turned / STEP) * STEP, 0, True, 1, True
            self.sound("clack")
            self.stopped()

    def guide(self, dt):
        """The key he needs next hangs beside his paw. In the beginning it's always there, later only when he stands still or got something wrong."""
        self.rests = 0 if abs(self.spin) > 60 and self.rests < 9 else self.rests + dt
        way = self.spin if abs(self.spin) > 20 else -1
        if self.part == "gulls" and self.job != "gulls" or self.part == "swap":
            self.hangs()
            return
        if self.job == "gulls" or self.gull and self.job != FEED:
            self.hangs("left" if way > 0 else "right", "Tap fast!")
            return
        if self.part == "food" and abs(self.spin) > SLIPS and any(d and d.wet and not d.up for d in self.dishes):
            self.hangs("space", "Stop")
            return
        to = self.nearest()
        if not to or self.fed > 5 and self.rests < (2.5 if self.part == "food" else 1.2) / (1 + self.lost_rounds):
            self.hangs()
            self.helps = None                                  # next time it's the closest one again
            return
        far, f, dish = to
        if abs(far) < 0.3:
            self.hangs()
            if abs(self.spin) < 60:
                self.rests = 0
            return
        self.hangs("left" if far > 0 else "right", "Turn", dish if self.part == "food" else None)
        self.wave += dt
        if self.wave > 1.2:
            self.wave = 0
            f.cloud.pop(1.15)

    def hangs(self, key=None, word="", dish=None):
        """The plate beside his paw, and an arrow over the dish it's about."""
        self.tip.aside = self.tip.x, self.tip.y = CX + (-84 if key == "left" else 84), 286
        if key and self.by_hand and key != "space":
            key, word = ("click", word) if self.job == "gulls" else ("drag", "Fast!" if "fast" in word else word)
        self.tip.show(key, word)
        if not self.lesson:
            self.point(dish)

    def body(self, dt):
        """His paws go hand over hand, everybody looks at what they want, and the lantern swings."""
        self.pushed = max(0, self.pushed - dt * 4.5)
        for n, p in enumerate(self.paws):
            go = math.sin(math.pi * self.pushed) * (1 if self.pushed > 0.5 else 0.5)
            p.x = p.home - self.way * 26 * go + (0 if n else 0)
            lift = max(0, math.sin(2 * math.pi * self.pushed)) * 5 if (n == 0) == (self.way > 0) else 0
            p.y, p.z = 290, 290 - 278 + lift - (3 if self.stopping else 0)
        self.thor.x = CX - self.way * 7 * self.pushed
        self.thor.angle = clamp(-self.way * 8 * self.pushed - self.spin / 60, -13, 13)
        if self.part == "swap":
            return
        self.steps += 1
        for f in self.friends[self.steps % 2::2]:               # half of them each time, that's plenty and a school laptop likes it
            f.low = max(0, f.low - 2 * dt)
            f.z = -13 * min(1, f.low * 5) if f.low else round(0.8 + 0.8 * math.sin(self.time * 2.6 + f.seat * 2))
            out = f.lean * 12
            f.x = f.home[0] + out * clamp((f.home[0] - CX) / 90, -1, 1) + (random.uniform(-1, 1) if f.lean > 0.6 else 0)
            f.angle = f.lean * 16 * clamp((f.home[0] - CX) / 90, -1, 1)
            f.looks -= 2 * dt
            if f.looks < 0:
                f.looks = random.uniform(0.15, 0.4)
                see = self.cake or self.gull or next((d for d in self.dishes if d and d.kind == f.wants), None)
                if see:
                    f.face = self.side(see.x - f.home[0], (see.y - see.z - f.home[1] + 26) * 2)
                else:
                    f.face = self.side(CX - f.home[0], (CY + 34 - f.home[1]) * 2)
        self.ferry.x = round(800 - self.time * 13 % 1000)
        self.ferry.z = round(247 + math.sin(self.time * 1.3))
        for n, r in enumerate(self.rains):
            r.z = 120 + 300 * n - self.time * 460 % 300
        lamp = self.lantern
        lamp.push = max(0, lamp.push - dt * 10, min(60, abs(self.spin) / 9) if self.part == "gulls" else 0)
        lamp.swing += dt * (2 + lamp.push / 14)
        lamp.angle = round(math.sin(lamp.swing) * (4 + lamp.push * 0.7) * 4) / 4
        self.light.x = CX - 90 * math.sin(math.radians(lamp.angle))

    def slide(self, dt):
        """Soup slides out when the table's too fast. On the very edge it waits a moment, so he can still save it."""
        for d in self.dishes:
            if not d or d.up or not d.wet:
                continue
            fast = abs(self.spin) / SLIPS
            if fast > 1:
                d.far = min(0.97, d.far + (fast * fast - 1) * 0.5 * dt)
                self.wet -= dt
                if self.wet < 0:
                    self.wet = 0.06
                    self.burst("drops", d, 1)
                if d.far >= 0.97:
                    d.tips += dt
                    d.angle += 16
                    if d.tips > 0.22:
                        self.fly(d)
            elif d.far > HOME:
                if d.far > 0.9:
                    self.float("Phew!", d)
                    d.far = 0.9
                d.far, d.tips = max(HOME, d.far - 0.35 * dt), 0

    def fly(self, d):
        """Off it goes. Everybody ducks but Thor."""
        self.dishes[d.slot] = None
        at = (self.turned + 90 + STEP * d.slot) % 360
        self.lose("The soup's gone!")
        self.run(self.splash(d, at))

    def splash(self, d, at):
        self.sound("whoosh")
        for f in self.friends:
            f.low = 0.9
            if f.wants == d.kind:
                f.wants = None
                self.dream(f, False)
        on_him = 25 < at < 155
        x, y = (self.thor.x, 262) if on_him else around(at, 1.9)
        d.layer, d.y, d.z, d.angle = "air", d.y - d.z, 0, 0
        d.turn(400 if d.x > CX else -400, 0.45)
        yield d.toss(x, y, 0.45, 60)
        self.burst("drops", (x, y), 14)
        self.sound("splash")
        d.remove()
        if on_him:
            self.shake(5)
            hat = Actor("noodles", x, 259, shadow=False, layer="air")
            for i in range(150):
                hat.x, hat.y = self.thor.x, 262 + (i % 40 > 20)
                yield
            hat.remove()
        yield 1.4
        if self.part == "food":
            free = [n for n in range(SEATS) if not self.dishes[n]]
            if free and not any(e and e.kind == d.kind for e in self.dishes):
                yield from self.lands(d.kind, random.choice(free))

    def lose(self, why, costs=True):
        """Something went wrong, and that's one dish less."""
        if self.lesson:
            return
        self.streak = 0
        self.rests = 9                                         # so the key he needs comes right away
        if self.score and costs:
            self.score -= 1
            why += " -1"
        self.run(self.label(why, CX, CY + 12, 1.5, "#ff9c80"))
        self.sound("huh")
        if self.job == FEED:
            self.tell()

    # ---- when it stops, everybody takes what's in front of them

    def stopped(self):
        """Everybody who has the right thing in front of them takes it. When nobody has and nobody will, that was a wrong stop."""
        hungry = [f for f in self.friends if f.wants]
        if self.cake:
            glad = [f for f in hungry if self.far_to(f) == 0]
        else:
            glad = [f for f in hungry if self.front_of(f) and self.front_of(f).kind == f.wants]
        for f in glad:
            self.feed(f, len(glad))
        if len(glad) > 1:
            self.run(self.label("%s at once!" % {2: "Two", 3: "Three", 4: "Four"}.get(len(glad), "All"), CX, CY, 1.1, "#ffe28a"))
        turned, self.went = self.went, 0
        if hungry and not glad and turned > 20 and not self.lesson and not self.gull and self.part == "food":
            # one seat at a time is fine as long as he's on his way to somebody
            on = [(self.need(f) - self.shift()) * self.way % SEATS for f in hungry if self.need(f) is not None]
            if not any(0 < n <= 2 for n in on):
                for f in hungry:
                    f.wiggle()
                self.wrongs += 1
                self.lose("Nobody here wants that", self.wrongs > 1)

    def feed(self, f, many):
        self.streak += 1
        self.wrongs = 0
        f.full = self.time + 1.6
        kind, f.wants = f.wants, None
        self.dream(f, False)
        dish = self.cake or self.front_of(f)
        if self.cake:
            self.hushes(f)
        bite = Actor("slice" if self.cake else kind, dish.x, dish.y, z=dish.z, shadow=False, scale=0.8, layer="air")
        bite.fly_into(f, 0.3, 26)
        dish.pop(1.2)
        self.fed += 1
        self.score += 1
        self.sound("right")
        self.burst("stars", dish, 6)
        if self.job == FEED and not self.lesson:
            self.tell()
        self.after(0.3, self.yum, f, kind)

    def yum(self, f, kind):
        f.hop(12)
        self.burst("hearts", (f.x, f.y - 62), 3)
        if kind in TRUE and kind not in self.told and self.part == "food":
            self.told.append(kind)
            self.speaks(f, TRUE[kind], 2.6)
            if f.home[1] < 250:
                f.full = max(f.full, self.time + 2.4)         # up there the next cloud comes right where the words are, so it waits
        elif kind != "cake":
            x, y = CLOUDS[f.seat]
            self.run(self.label(NAMES[kind].replace(" ", "\n"), x, y + 2 if y == BACK else y - 18))

    def time_up(self):
        self.clock = None

    def demo(self):
        yield 0.5
        for i in range(8):
            f = next((f for f in self.friends if f.wants), None)
            if f and self.need(f) is not None:
                go = (self.need(f) - self.shift() + 4) % SEATS - 4
                if go:
                    yield self.hold("left" if go > 0 else "right", 0.05 + 0.4 * (abs(go) - 1))
            yield 1.1
