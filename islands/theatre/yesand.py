"""The second year. All you have is a broom. The class yells what it is, and you play it."""
import math
import random

from minigame import Actor, Box, Game, KeyPlate, chance, clamp, people, pictures, shuffled

# the main actor always sits in front, and he always falls off first
KIDS = ("boy-black-hoodie", "girl-curls", "boy-backpack", "girl-red-braids", "boy-letterman", "girl-rain-jacket", "boy-green-hoodie", "girl-braids", "boy-teal-hat")
CALLS = ("girl-headscarf", "girl-black-headscarf")     # the two who yell everything
people(" ".join(KIDS) + " " + " ".join(CALLS))
pictures("arms_up.png", 74, 84, " ".join("up-" + name for name in KIDS + CALLS), whole=True)       # all of them with both arms up

COUNT = "None One Two Three Four Five Six Seven Eight Nine".split()
MISSING = ["All of them are on. Don't lose anybody!", "One is still missing. Get them!"] + ["%s are still missing. Get them!" % n for n in COUNT[2:]]
GROUND = 274                                           # where their feet are on the street and on the stage
WAVE, TOPS = 440, (56, 64, 80, 100, 80, 64, 100, 80)   # how long the waves are, and how high one after the other
VALLEY = 268                                           # the water between two of them
DRAG, HEAVY = 320, 4.6                                 # how fast the boat falls, and how much faster when he holds
# how wide and how high it is, and what the two girls yell. whatever is 0 high hangs in the air, so you slide
THINGS = {"drum": (30, 22, "AND A DRUM!"), "cone": (22, 24, "AND A CONE!"), "dog": (30, 20, "AND A DOG!"), "crates": (30, 50, "AND TWO BOXES!"),
          "sheep": (42, 30, "AND A SHEEP!"), "banner": (184, 0, "AND A LOW SIGN!")}
JOBS = {"drum": "Jump over the drum", "cone": "Jump over the cone", "dog": "Jump over the dog", "crates": "Jump over the two boxes",
        "sheep": "Jump over the sheep", "banner": "Slide under the low sign"}
AFTER = {"drum": "BOOM", "dog": "Woof?", "sheep": "Baa."}
SEATS = {"cloud_1": (4, 74), "cloud_3": (10, 34)}      # where somebody stands in a cloud, so only the top half of him looks out
STORMS = {"thunder_1": (72, 50, 30), "thunder_2": (98, 46, 40)}      # how high the picture is, and how far its lightning reaches


class Kid:
    """Somebody from class. He sits in the front row, he jumps on, he hangs on, and once in a while he falls off."""

    def __init__(self, name, seat, actor=None):
        self.name, self.seat = name, seat
        self.on = self.falls = self.asks = False
        self.k = 1                                     # how far he has come on his way to the broom
        self.x = self.up = self.vx = self.vy = self.spin = 0
        self.actor = actor or Actor(name, seat, 350, shadow=False, stride=78)
        if not actor:
            self.sits()

    def sits(self, up=0):
        a = self.actor
        self.on = self.falls = False
        a.picture = self.name
        a.layer, a.face, a.tint, a.x, a.y, a.z, a.angle, a.alpha = "screen", "north", "#665f86", self.seat, 350, up, 0, 1

    def stands(self):
        a = self.actor
        a.layer, a.face, a.tint = None, "east", None


class YesAnd(Game):
    title = "Yes, And"
    how = "All you have is a broom. The class yells what it is, and you play it. Get all nine of them on it!"
    controls = [("space", "jump, or hold it on the water"), ("down", "slide"), ("arrows", "fly"), ("mouse", "click to jump, low down to slide, later he flies to it")]
    arrows_by = "mouse"
    goals = ("Six classmates on the broom", "Eight classmates on the broom", "All nine on the broom at the end")
    first_star = ("Five classmates on the broom", "Four classmates on the broom")
    sounds_like = "class"
    school = "In Beginning Acting you do improv, learn lines by heart and play scenes alone, with a partner or in a group."
    backs = [("bare", -42, 0, True), ("street", -42, 1), ("storm", -42, 0.1), ("sky", -42, 0.15)]
    moves = []

    def start(self):
        self.lost = min(2, self.lost_rounds)           # after a lost round it's slower, and fewer of them have to get on
        self.many = 6 - self.lost
        self.only("bare")
        self.mode, self.act = "bare", ""
        self.x, self.z, self.up, self.fall = 320, 0, 0, 0   # where Thor is on his way, and how high
        self.sx, self.vx, self.vy = 320, 0, 0          # where he is on the screen
        self.speed = 0
        self.path, self.lows, self.mark = [0] * 160, [False] * 160, self.x // 3
        self.low = self.slides = self.rose = 0
        self.riders, self.fallers, self.things, self.floors = [], [], [], []
        self.clean = self.good_ones = self.most = 0
        self.rough = 0                                 # how many things he ran into one after the other, and jumps over nothing count even more
        self.leapt = False                             # True after a jump, until something comes of it
        self.soon = None
        self.all, self.sags, self.left = False, 0, 150
        self.shore, self.tilt, self.flies, self.since, self.heavy = 0, 0, False, 0, False
        self.waves, self.back_waves, self.guests, self.told = [], [], [], None
        self.dim = Box(320, 0.5, 760, 420, "#07060d", z=-360, shadow=False, alpha=0)     # the street gets darker, so what lies on it stands out
        self.taps, self.awake = [], 0                  # when he pressed something, and when he last did anything at all
        self.missed = []                               # what he ran into, so the next one of those waits for him
        self.dark = Box(320, 1, 760, 420, "#07060d", z=-360, shadow=False, alpha=0)
        self.thor = Actor("thor", 320, GROUND, face="east", stride=92)
        self.stick = [Actor("stick", 0, -90, joint="left", shadow=False, alpha=0) for i in range(15)]
        self.brush = Actor("brush", 0, -90, joint="right", shadow=False, alpha=0)
        self.boat = Actor("rowboat", 0, -90, shadow=False, alpha=0, joint="middle")
        self.tip = KeyPlate("space", "Jump", self.thor)
        self.tip.show()
        self.kids = [Kid(name, 92 + 57 * i) for i, name in enumerate(KIDS)]
        self.girls = [Actor(CALLS[0], 30, 340, face="east", layer="screen", shadow=False), Actor(CALLS[1], 610, 340, face="west", layer="screen", shadow=False)]
        self.turn = 0
        self.rain = []

    # ---- the story

    def play(self):
        yield from self.first()
        yield from self.horse()
        yield from self.sea()
        yield from self.air()
        yield from self.only_a_broom()
        yield from self.all_of_it()
        yield from self.breaks()

    def only(self, place):
        """One of the four places, and the other three are gone. The one that's there has to be said too, or what the last round did to it stays."""
        for back in ("bare", "street", "storm", "sky"):
            self.fade(back, 1 if back == place else 0, 0)
        self.place = place

    def yells(self, text, seconds=1.3):
        """One of the two girls in front yells it."""
        girl = self.girls[self.turn % 2]
        self.turn += 1
        girl.say(text, seconds, big=True)
        girl.hop(10, 0.25)
        self.sound("hey")

    def switch(self, place, mode, act):
        """The lamp clicks off while he's in the air, and when it clicks on he's somewhere else."""
        self.sound("switch")
        self.dark.alpha = 1
        self.only(place)
        if place == "bare":
            self.no_water()
        for it in self.things:
            it.gone()
        self.things, self.floors, self.soon = [], [], None
        self.dim.alpha = 0.25 if place == "street" else 0
        self.tip.show()
        self.point()
        self.mode, self.act = mode, act
        yield 0.28
        self.sound("switch")
        self.dark.alpha = 0

    def first(self):
        """The bare stage, one lamp and a broom."""
        self.only("bare")
        thor = self.thor
        thor.face = "south"
        self.job("All you have is a broom.")
        self.stands_with_it(True)
        yield 1.2
        self.yells("IT'S A HORSE!", 2)
        yield 0.8
        thor.face = "east"
        self.stands_with_it(False)
        self.sound("whoosh")
        self.fall, self.z = 330, 1
        self.mode = "horse"
        yield 0.12
        yield from self.switch("street", "horse", "Jump!")

    def stands_with_it(self, yes):
        for a, x, up, angle in ((self.stick[0], 22, 14, -90), (self.brush, 22, 18, -90)):
            a.alpha = 1 if yes else 0
            a.x, a.y, a.z, a.angle = self.x + x, GROUND + 1, up, angle
        self.held_up = yes

    # ---- the street

    def horse(self):
        self.job(JOBS["drum"])
        self.speed = pace = 260 - 25 * self.lost
        yield 0.35
        first = Thing(self, "drum", self.x + 330, waits=True)
        self.yells("AND A DRUM!")
        yield self.until(lambda: first.done, 12)
        kinds = ["cone", "dog", "banner", "sheep", "crates"]
        n = 0
        end = self.time + 19
        while self.time < end:
            kind = kinds[n] if n < len(kinds) else random.choice([k for k in THINGS if k != kinds[-1]])
            if n >= len(kinds):
                kinds.append(kind)
            n += 1
            # the first ones wait for him, and so does whatever he ran into the last time
            waits = n < 4 or self.lost and n < 7 or kind in self.missed
            if kind in self.missed:
                self.missed.remove(kind)
            self.yells(THINGS[kind][2])
            yield 0.45
            it = Thing(self, kind, self.x + self.speed * 1.35 + (60 if kind == "banner" else 0), waits=waits)
            if kind == "banner" and not self.slid:
                self.slid = True
                yield self.until(lambda: it.done, 11)
                yield 0.25
                continue
            self.speed = min(pace + 70, self.speed + 9)
            yield 1.05 if kind != "banner" else 1.3
            yield self.until(lambda: not self.halts)
        yield 1
        yield from self.bus()

    def bus(self):
        """The whole school bus comes down. Two stairs up, along its roof, and off its front into the air."""
        self.yells("AND A BUS!", 1.8)
        self.job("Jump up the boxes, onto the bus")
        self.speed = 235                               # slow enough for hop, hop, hop
        yield 0.3
        x = self.x + 420
        for i, (dx, h) in enumerate(((0, 30), (175, 62))):
            for level in range(1 + i):
                box = Prop(self, "crate", x + dx, 30 * level, falls=300 + 40 * level)
            self.floors.append([x + dx - 18, x + dx + 18, h, False])
        long = 432
        bus = Prop(self, "long_bus", x + 350 + long / 2, 0, falls=420, loud=True)
        self.floors.append([x + 350, x + 350 + long, 112, False])
        self.bus_at = x + 350, x + 350 + long
        yield self.until(lambda: self.x > self.bus_at[0] + 30, 8)
        if self.time - self.awake < 2:                 # he jumped up there himself
            self.good_one(None)
        self.speed = 330
        self.job("Run along the roof!")
        yield self.until(lambda: self.x > self.bus_at[1] - 12, 8)
        # and off its front
        self.fall, self.z = 470, self.z + 2
        self.sound("whoosh")
        self.yells("IT'S A PADDLE!", 1.8)
        yield 0.35

    # ---- the sea

    def sea(self):
        yield from self.to_sea()
        self.job("Hold Space down the wave, then let go")
        end = self.time + 21
        n, whale = 0, False
        while self.time < end:
            k = int((self.x - self.shore) // WAVE)
            if k != n:
                n = k
                if k == 3 and not whale:
                    whale = True
                    self.yells("AND A WHALE!")
                    self.run(self.whale())
                elif k > 1 and k % 3 == 2:
                    self.balloon(k)
                if k == 6:
                    self.yells("AND THUNDER!")
                    self.run(self.thunders())
            yield
        # one last wave throws all of them up into the sky
        self.yells("IT'S A WITCH'S BROOM!", 1.8)
        yield self.until(lambda: self.flies or self.slope_here() > 0.2, 2.5)
        if not self.flies:
            self.flies, self.since = True, self.time
        self.vy = 420
        self.sound("splash_big")
        self.burst("drops", (self.x, VALLEY - self.up), 24)
        yield 0.45

    def to_sea(self):
        self.shore = self.x - WAVE * 0.56
        self.sea_from = self.good_ones
        self.v, self.vx, self.vy, self.flies, self.since = 240, 240, -40, True, self.time + 9
        self.up = 190
        yield from self.switch("storm", "sea", "Fly off the waves!")

    def wave_at(self, x):
        """How high the water is there, and how steep."""
        u = x - self.shore
        h = self.top_of(int(u // WAVE))
        p = 2 * math.pi * (u % WAVE) / WAVE
        return h * (1 - math.cos(p)) / 2, h * math.pi / WAVE * math.sin(p)

    def top_of(self, k):
        return TOPS[k % len(TOPS)]

    def slope_here(self):
        return self.wave_at(self.x)[1]

    def goes_down(self):
        """If it's the right moment to hold: down the back of a wave, or on the way down through the air."""
        return self.vy < -30 if self.flies else self.slope_here() < -0.02

    def balloon(self, k):
        """Somebody hangs on a balloon over the next top."""
        kid = self.next_kid()
        if not kid:
            return
        kid.stands()
        x = self.shore + (k + 1.5) * WAVE + 130
        b = Actor(random.choice(("balloon-red", "balloon-gold", "balloon-teal")), x, GROUND, shadow=False)
        self.guests.append([kid, b, x, min(178, self.top_of(k + 1) + 92), "balloon"])      # what he says stays under the line on top
        kid.asks = True
        kid.on = None                                  # he isn't in the front row any more

    def whale(self):
        w = Actor("small_whale", self.x + 420, 200, shadow=False, z=-60)
        x = w.x
        for i in range(70):
            k = i / 70
            w.x, w.z = x + 260 * k, 8 + 460 * k * (1 - k)
            w.angle = -50 + 100 * k
            if i in (4, 66):
                self.burst("drops", (w.x, 200), 16)
                self.sound("splash_big" if i > 9 else "blow")
            yield
        w.remove()

    def thunders(self):
        flash = Box(320, 2, 760, 420, "#cfe8ff", z=-360, shadow=False, alpha=0)
        self.sound("thunder")
        for i in range(2):
            flash.x = self.camera + 320
            flash.alpha = 0.75
            self.shake(5, 0.3)
            for j in range(12):
                flash.x, flash.alpha = self.camera + 320, 0.75 * (1 - j / 12)
                yield
            yield 0.3
        flash.remove()

    # ---- the sky

    def air(self):
        self.sx, self.vx, self.vy = self.x - self.camera, 0, 0
        self.up = clamp(self.up, 60, 150)
        self.path = [self.up] * 200
        yield from self.switch("sky", "air", "Fly!")
        self.job("Fly to whoever sits on a cloud")
        end, n = self.time + 21, 0
        while self.time < end:
            n += 1
            if n == 3:
                self.yells("AND GEESE!")
                self.geese()
            elif n > 4 and n % 3 == 2:
                if n == 5:
                    self.yells("AND THUNDER!")
                    self.job("Stay away from the black clouds", 3.4)
                self.black_cloud()
            else:
                self.cloud()
            yield 1.5
        yield 0.8

    def cloud(self, up=None, on=0):
        """A cloud in the low sun with somebody in it, always somewhere else than he is."""
        kid = self.next_kid()
        if up is None:
            up = clamp(self.up + random.choice((-1, 1)) * random.randint(80, 130), 52, 178)
            if abs(up - self.up) < 60:
                up = 178 if self.up < 120 else 52
        name = "cloud_1" if up > 110 else "cloud_3"
        cloud = Actor(name, self.camera + 710 + on, GROUND + 0.3, shadow=False)
        cloud.seat = SEATS[name]
        if kid:
            kid.stands()
            kid.on = None
        self.guests.append([kid, cloud, cloud.x, up, "cloud"])

    def black_cloud(self, many=None):
        """One with lightning in it, and it's always near him. The more people he has, the more of them there are."""
        for i in range(many or (2 if len(self.riders) > 5 else 1)):
            up = clamp(self.up + random.randint(-40, 40) + 95 * i, 50, 196)
            Flier(self, random.choice(list(STORMS)), self.camera + 710 + 70 * i, up, -40)

    def geese(self):
        up = random.choice((70, 170))
        for i, (dx, dy) in enumerate(((0, 0), (44, 20), (44, -20), (88, 40), (88, -40))):
            Flier(self, "goose", self.camera + 690 + dx, up + dy, -70, harmless=True)
        self.sound("flock")

    # ---- it's a broom

    def only_a_broom(self):
        """All of them fall flat on the floor, and then he sweeps."""
        self.yells("It's a broom.", 2)
        self.job()
        yield 0.3
        yield from self.switch("bare", "sweep", "")
        self.drops_all()
        self.sound("parts")
        self.shake(7, 0.3)
        thor = self.thor
        thor.angle = 0
        self.crumbs = []
        for i in range(16):
            c = Actor(random.choice(("paper-ball", "candy", "candy2", "petal", "red-leaf", "yellow-leaf", "round-leaf")), self.camera + 330 + random.randint(-34, 34), GROUND + 4, z=random.randint(0, 10), shadow=False, angle=random.randint(0, 360))
            self.crumbs.append(c)
        self.strokes, self.side = 0, None
        yield 0.9
        self.job("Sweep! Left, right, left, right")
        end = self.time + 6.5
        yield self.until(lambda: self.strokes > 9 or self.time > end)
        lead = self.kids[0]
        lead.actor.angle = 0
        self.lay(lead.actor, lead.actor.x, 33, 0)
        lead.actor.say("Can we go back to the horse?", 1.6)
        yield 1.5
        for c in self.crumbs:
            c.remove()

    def drops_all(self):
        """Everybody lies on the floor, one on top of the other."""
        self.sx = 214
        for i, kid in enumerate(self.riders):
            kid.k = 1
            kid.actor.face = "east"
            self.lay(kid.actor, self.camera + 420 + 24 * (i % 5) + 8 * (i // 5), 12 + 14 * (i // 5), 82 if i % 2 else -82)
            kid.actor.y = GROUND - 2 - i

    def sweeps(self, side):
        """One stroke with the broom."""
        if side == self.side:
            return
        self.side = side
        self.strokes += 1
        self.sound("paper")
        push = 26 if side == "right" else 8
        for c in list(self.crumbs):
            c.toss(c.x + push + random.randint(0, 16), GROUND + 4, 0.2, high=random.randint(4, 18))
            if c.x > self.camera + 660:
                self.crumbs.remove(c)
                c.remove()
        self.burst("dust", (self.x + 40, GROUND), 3)

    # ---- and now no idea goes away any more

    def all_of_it(self):
        self.yells("It's a horse!")
        yield 0.5
        for kid in self.riders:
            kid.actor.angle = 0
        self.path, self.lows = [0] * 200, [False] * 200
        self.sx, self.up, self.z = 250, 70, 0
        self.vx = self.vy = 0
        yield from self.switch("sky", "big", "All of it!")
        self.tides = 0                                 # how high the water has come
        self.wet = 0
        self.shore = self.camera
        self.job("Fly to everybody you can reach!")
        start = self.time
        said = n = 0
        lines = ((1, "And it can fly!"), (4, "And there's a storm!"), (8, "And it's raining tacos!"), (13, "And there's a bus!"))
        while self.time < start + 17:
            gone = self.time - start
            if said < len(lines) and gone > lines[said][0]:
                self.yells(lines[said][1], 1.6)
                said += 1
                if said == 2:
                    self.fade("storm", 1, 1.5)
                    self.wet = 1
                    self.run(self.thunders())
                elif said == 4:
                    Flier(self, "school_bus", self.camera + 760, 80, -60, bus=True)
            n += 1
            if said >= 3 and n % 2:
                Flier(self, "taco", self.camera + random.randint(420, 700), 300, -20, taco=True)
            if n % 3 == 0:
                self.cloud()
            if n % 4 == 1 and 4 < gone < 15:
                self.black_cloud()
            yield 0.95 - 0.012 * gone
        yield from self.last_call()
        yield from self.everybody()

    def last_call(self):
        """The storm is over and the two girls want to get on too. Whoever isn't on it yet sits in one of these clouds."""
        self.fade("storm", 0, 3)
        self.wet = 0
        self.yells("Is everybody on?", 1.8)
        self.missing = True
        yield 0.4
        end, up = self.time + 8.6, 56 if self.up > 117 else 178
        while self.time < end:
            left = end - self.time
            if self.next_kid() and left > 1.5:
                self.cloud(up)
                # and a black one right where he'd be if he didn't steer
                Flier(self, random.choice(list(STORMS)), self.camera + 740, up + (112 if up < 120 else -112), -30)
                there = [u for u in (56, 90, 124, 158, 178) if 30 < abs(u - up) < 140]
                yield 1.12
                # never right where he is, so he has to fly there
                up = random.choice([u for u in there if abs(u - self.up) > 60] or there)
            elif len(self.riders) > 7 and left > 3.4:      # he has all of them, so now he has to keep them
                self.black_cloud(1)
                yield 1.7
            elif len(self.riders) == 9 and left < 2 or not self.next_kid() and not [g for g in self.guests if g[0]] and left < 2:
                break
            else:
                yield 0.2
        self.missing = False

    def everybody(self):
        """The whole class jumps on, and so do the two who yelled all of it. That's more than any broom can take."""
        self.at_end = len([kid for kid in self.riders if kid.k >= 1])
        nine = self.at_end > 8
        self.all = True
        self.yells("And everybody's on it!", 1.6)
        if nine:
            self.earn(3)
            self.banner("All nine!")
            self.sound("win")
            self.burst("confetti", (self.camera + 320, 120), 24)
        self.job("Hold on, all of you!" if nine else "You got %s. Now the rest jump on!" % COUNT[self.at_end].lower() if self.at_end else "Now everybody jumps on!")
        yield 0.5
        for name, girl, seat in zip(CALLS, self.girls, (30, 610)):
            self.kids.append(Kid(name, seat, girl))
        for i, kid in enumerate(self.kids):
            if not kid.on and not kid.falls:
                self.gets_on(kid, i % 3 == 0)
                yield 0.22
        for i in range(3):
            yield 1.1
            self.sound("wardrobe_open")                # the broom creaks
            self.shake(2 + i, 0.4)
            self.sags = i + 1
        yield 0.7

    def breaks(self):
        """Crack. All of them fall, and all of them catch him."""
        self.job()
        self.mode = "crack"
        self.sound("crate")
        self.shake(9, 0.5)
        self.slow(1.1, on=self.thor)
        for kid in list(self.riders):
            self.throws_off(kid, 40 + 20 * (kid.seat % 7), 160)
        for s in self.stick + [self.brush]:
            if s.alpha:
                s.glide(s.x + random.randint(-60, 60), s.y + 120, 1.2)
                s.turn(random.choice((-300, 300)), 1.2)
        yield 1.1
        for g in self.guests:
            g[1].remove()
        self.guests = []
        yield from self.switch("bare", "end", "")
        for it in self.stick + [self.brush]:
            it.stop()
            it.alpha = 0
        self.tableau()
        self.dark.alpha = 1
        yield 0.7
        self.sound("breaker")
        self.dark.alpha = 0
        yield 1.1
        self.kids[5].actor.say("Again!", 1)            # one of them says it, and then all of them want it
        yield 0.5
        self.cheer([])                                 # nobody jumps, you only hear them
        for high in (52, 74):
            yield from self.throws_up(high)
            self.burst("confetti", (self.camera + 200, 120), 16)
            self.burst("confetti", (self.camera + 440, 120), 16)
        self.yells("And scene.", 2.4)
        yield 1.7
        self.finish("And scene.", "All nine were still on your broom at the end!" if self.at_end > 8 else "%s of the nine %s still on your broom at the end." % (COUNT[self.at_end], "was" if self.at_end == 1 else "were"))

    def tableau(self):
        """Thor lies on the hands of his whole class, with half a broom, and nobody stands behind him."""
        front, back = (9, 1, 2, 0, 4, 6, 10), (3, 5, 7, 8)
        for row, spots, y in ((front, (-138, -92, -46, 0, 46, 92, 138), GROUND), (back, (-115, 115, -69, 69), GROUND - 20)):
            for i, dx in zip(row, spots):
                if i < len(self.kids):
                    kid = self.kids[i]
                    a = kid.actor
                    kid.stands()
                    kid.falls, kid.on = False, True
                    a.picture, a.face = "up-" + kid.name, None
                    a.x, a.y, a.z, a.angle = self.camera + 320 + dx, y, 0, 0
        self.fallers = []
        self.thor.face = "south"
        self.brush.alpha = 0
        self.stick[0].alpha = 1
        self.holds_him(0)

    def holds_him(self, up, turn=0):
        """That high over their hands."""
        c, thor, stick = self.camera + 320, self.thor, self.stick[0]
        self.lay(thor, c, 86 + up, -84 + turn)
        thor.y = GROUND - 1
        thor.z -= 1
        stick.x, stick.y, stick.z, stick.angle = c + 4, GROUND - 0.5, 92 + up, -58 + turn

    def throws_up(self, high):
        """One, two, and up he goes."""
        for i in range(12):
            self.holds_him(-7 * math.sin(math.pi * i / 12))
            yield
        self.sound("whoosh")
        for kid in self.kids:
            kid.actor.hop(random.randint(5, 9), 0.25)
        for i in range(42):
            k = i / 42
            self.holds_him(4 * high * k * (1 - k), 24 * math.sin(math.pi * 2 * k))
            yield
        self.sound("cloth")

    # ---- everybody on the broom

    def next_kid(self):
        """Who gets on next: whoever sits furthest in front, and the main actor always wants to."""
        for kid in self.kids:
            if kid.on is False and not kid.falls:
                return kid

    def gets_on(self, kid=None, says=True):
        """And me!"""
        kid = kid or self.next_kid()
        if not kid:
            return
        a = kid.actor
        kid.x, kid.up = (self.camera + a.x, GROUND - 330) if a.layer == "screen" else (a.x, a.z + GROUND - a.y)
        kid.stands()
        kid.on, kid.k = True, 0
        if kid is self.kids[0]:
            self.riders.insert(0, kid)
        else:
            self.riders.append(kid)
        if says:
            a.say("And me!", 0.9)
        self.sound("right")
        self.burst("stars", (a.x if a.layer is None else self.camera + a.x, 240), 6)
        for other in self.kids:
            if other.on is False:
                other.actor.hop(9, 0.25)

    def throws_off(self, kid, vx=-40, vy=260):
        """He falls off, laughing, and sits in the front row again."""
        if kid in self.riders:
            self.riders.remove(kid)
        kid.on, kid.falls = False, True
        a = kid.actor
        kid.x, kid.up, kid.vx, kid.vy, kid.spin = a.x, a.z, vx + self.speed * 0.4, vy, random.choice((-420, 420))
        a.say("Whoa!" if self.mode == "crack" else random.choice(("Oops, I fell off!", "Ha ha, I fell off!", "Whoa, I fell off!")), 1.1)
        self.fallers.append(kid)

    def wild(self):
        """If he hits everything at once, or nothing at all. Nobody gets on for that."""
        self.taps = [at for at in self.taps if at > self.time - 1.5]
        return len(self.taps) > 6 or self.time - self.awake > 6

    def good_one(self, at):
        """A good jump, slide or flight. The first one gets on right away, and once there are three it takes two of them."""
        if self.wild():
            if self.taps:
                self.float("One key at a time", (self.x + 30, GROUND - self.high() - 86), "bad")
            return
        self.clean += 1
        self.good_ones += 1
        self.sound("right")
        self.burst("stars", at or (self.x, GROUND - self.high() - 60), 6)
        kid = self.next_kid()
        # after three bad ones in a row, or two jumps over nothing, one good one isn't enough, or hitting any key would fill the broom
        sure, self.rough, self.leapt = self.rough < 3 or self.lost, 0, False
        if self.clean % 2 == 0 or sure and len(self.riders) < 3 + self.lost and self.mode in ("horse", "sea"):
            self.gets_on(kid)
        elif kid:
            kid.actor.z = 16                           # he can't sit still any more
            kid.actor.hop(14, 0.3)

    def lose(self, i, many):
        """So many of them fall off, starting with that one. The last two hold on tight, so he never has to start with nobody."""
        off = self.riders[i:i + min(many, max(0, len(self.riders) - 2))]
        for kid in off:
            self.throws_off(kid)
        if many and self.riders and not off:
            self.riders[0].actor.say("That was close!", 1.1)

    def bump(self, at=None, many=1, text="Ouch"):
        self.clean = 0
        self.rough, self.leapt = self.rough + 1, False
        self.shake(5, 0.25)
        self.sound("crate")
        self.burst("dust", at or (self.x, GROUND - self.high()), 6)
        self.lose(0, many)
        self.float(text, (self.x + 70, GROUND - self.high() - 112), "bad")

    def high(self):
        return self.up if self.mode in ("sea", "air", "big") else self.z

    def job(self, text=None, seconds=None):
        """What he does now. With seconds it's something he only has to know once."""
        if seconds:
            self.busy = self.time + seconds
            self.call(text)
            return
        self.now, self.busy = text, 0
        self.told = None
        if text is None:
            self.call()

    def line(self):
        n = len([k for k in self.riders if k.k >= 1])
        if self.time < self.busy:
            return
        if self.missing:
            self.now = MISSING[max(0, 9 - n)]
        now = MISSING[0] if n == 9 and self.now and self.now.startswith("Fly to") else self.now      # nobody sits in the clouds then
        if now and self.told != (now, n):
            self.told = now, n
            self.call(now, "%d of 9 are on the broom" % n if self.mode != "bare" and not self.all else None)
        if self.all:                                   # they all jump on at the end, and that isn't his doing
            return
        self.most = max(self.most, n)
        for i, many in enumerate((self.many, 8)):              # the third one is for whoever still has all nine at the end
            if n >= many:
                self.earn(i + 1)

    slid, halts, now, held_up, bus_at, crumbs, side, strokes, tides, wet, sea_from, mouse_drives, v = False, False, None, False, (0, 0), [], None, 0, 0, 0, 0, False, 240
    busy, missing, hopped, at_end = 0, False, False, 0

    # ---- his hands

    def press(self, key):
        self.awake = self.time
        if self.mode != "sweep":
            self.taps.append(self.time)
        if self.mode == "horse" and key in ("space", "up"):
            self.jumps()
        elif self.mode == "horse" and key == "down":
            self.slides = self.time + 0.7
        elif self.mode == "sweep" and key in ("left", "right"):
            self.sweeps(key)
        elif self.mode == "sweep" and key == "space":
            self.sweeps("left" if self.side == "right" else "right")

    def click(self, x, y, thing):
        self.press("mouse")
        if self.mode == "horse":
            if y > 262:
                self.slides = self.time + 0.7
            else:
                self.jumps()
        elif self.mode == "sweep":
            self.sweeps("left" if self.side == "right" else "right")

    early = 0

    def jumps(self):
        if self.z <= self.floor() + 1:
            self.fall, self.z, self.rose, self.slides = 430, self.z + 1, 0, 0
            self.hopped = not self.floors
            self.rough += 1.5 * (self.leapt and self.hopped)
            self.leapt = self.hopped
            self.sound("whoosh")
        else:
            self.early = self.time + 0.13              # a moment too early is meant for the next one

    def floor(self, x=None):
        """How high the ground is there. It's only more than 0 on the way up the bus."""
        x = self.x if x is None else x
        return max([0] + [f[2] for f in self.floors if f[0] <= x <= f[1]])

    # ---- every step

    def hints(self):
        """The key he needs next, over his head. It's pale while it's coming, and bright when it's time."""
        mode, tip, x = self.mode, self.tip, self.x
        # beside the "And me!" on the street, higher over the boat, and under him when he's so high up that the line on top is in the way
        tip.aside = (22, 0) if mode == "horse" else (0, 0) if mode == "sea" else (0, 127) if mode != "sweep" and self.up > 140 else (0, 0)
        if mode == "horse":
            it = min([t for t in self.things if not t.done and t.x > x - 10], key=lambda t: t.x, default=None)
            step = min([f[0] - x for f in self.floors if f[0] > x and f[2] > self.floor() + 8], default=None)
            self.point(it.actor if it else None)
            if it:
                if self.now != JOBS[it.kind]:
                    self.job(JOBS[it.kind])
                if it.tall:
                    tip.show("space", "Jump", now=it.x - x < 125) if self.z <= 0 else tip.show()
                else:
                    tip.show("down", "Slide", now=it.x - x < 190)
            elif step is not None and step < 230 and self.z <= self.floor():
                tip.show("space", "Jump", now=step < 95)
            else:
                tip.show()
        elif mode == "sea":
            if self.goes_down():
                tip.show("space", "Hold")
            elif self.heavy:
                tip.show("space", "Let go")
            else:
                tip.show()
        elif mode in ("air", "big") and not self.all:
            storms = [t.up for t in self.things if t.kind in STORMS and not t.done and -30 < t.x - x < 300]
            free = self.up
            if [up for up in storms if abs(up - self.up) < 50]:      # one is right in front of him, and there can be a second one over or under it
                free = min(range(40, 197, 6), key=lambda h: abs(h - self.up) + (1000 if [up for up in storms if abs(up - h) < 52] else 0))
            kid = min([g for g in self.guests if g[0] and g[2] > x - 10], key=lambda g: g[2], default=None)
            self.point(kid[0].actor if kid and kid[2] < self.camera + 640 and kid[3] < 160 else None)
            if free != self.up:
                tip.show("up" if free > self.up else "down", "Get away")
            elif kid and abs(kid[3] - self.up) > 24:
                tip.show("up" if kid[3] > self.up else "down", "Fly up" if kid[3] > self.up else "Fly down", now=kid[2] - x < 400)
            else:
                tip.show()
        elif mode == "sweep" and self.now:
            tip.show("left" if self.side == "right" else "right", "Sweep")
        else:
            tip.show()
            self.point()

    def update(self, dt):
        mode = self.mode
        if self.mouse_moved or self.mouse_down or self.arrows[0] or self.arrows[1] or self.held("space"):
            self.awake = self.time
        if self.mouse_moved:
            self.mouse_drives = True
        elif self.arrows[0] or self.arrows[1]:
            self.mouse_drives = False
        if mode == "horse":
            self.gallops(dt)
        elif mode == "sea":
            self.rides(dt)
        elif mode in ("air", "big"):
            self.soars(dt)
        elif mode == "sweep":
            self.x = self.camera + self.sx + (14 if self.side == "right" else -4)
            if self.mouse_drives and self.mouse:
                way = "right" if self.mouse[0] > self.x + 60 else "left"
                if way != self.side:
                    self.sweeps(way)
        elif mode == "crack":
            self.thor.angle += dt * 90
        for it in list(self.things):
            it.step(dt)
        self.falling(dt)
        if mode not in ("bare", "crack", "end"):
            self.puts_everybody(dt)
        self.hints()
        self.dark.x = self.dim.x = self.camera + 320
        for i, r in enumerate(self.rain):
            r.x = self.camera + 320 - (self.time * (150 + 90 * i)) % 80
            r.z = -330 - (self.time * (330 + 190 * i)) % 330
        self.line()

    def trace(self):
        """Remembers how high he was every three steps, because everybody behind him goes the same way."""
        to, up = int(self.x // 3), self.high()
        while self.mark < to:
            self.mark += 1
            self.path.append(up)
            self.lows.append(bool(self.low))
        if len(self.path) > 700:
            self.path, self.lows = self.path[-240:], self.lows[-240:]

    def back(self, far):
        i = far / 3
        n = int(i)
        a, b = self.path[-1 - n], self.path[-2 - n]
        return a + (b - a) * (i - n)

    def gallops(self, dt):
        """The horse. It jumps, higher when he holds it, and it slides."""
        waits = [t for t in self.things if t.waits and not t.done and 0 < t.x - self.x < (74 if t.tall else 116)]
        speed = self.speed
        self.halts = bool(waits and self.z <= 0 and not self.low)
        if self.halts:
            speed = 0
            waits[0].patience -= dt
            if waits[0].patience < 0:
                waits[0].gives_up()
                return
        self.x += speed * dt
        holds = self.held("space") or self.held("up") or self.mouse_down
        ground = self.floor()
        if self.fall or self.z > ground:
            self.rose += dt
            self.fall -= 1500 * (0.5 if holds and self.rose < 0.25 and self.fall > 0 else 1) * dt
            self.z += self.fall * dt
            if self.z <= ground and self.fall < 0:
                if ground - self.z > 26 and ground:
                    self.climbs(ground)
                self.z, self.fall = ground, 0
                self.sound("hurdle")
                if self.hopped:                        # there was nothing to jump over, and nobody gets on for that
                    self.clean = 0
                self.hopped = False
                self.burst("dust", (self.x, GROUND - ground), 3)
                if self.time < self.early:
                    self.jumps()
        elif ground - self.z > 8:
            self.climbs(ground)
        self.low = 1 if self.z <= ground and (self.held("down") or self.time < self.slides or self.mouse_drives and self.mouse and self.mouse[1] > 262) else 0
        self.trace()
        want = clamp(196 + 12 * len(self.riders), 196, 300)
        self.sx += (want - self.sx) * min(1, dt * 1.5)
        self.camera = self.x - self.sx
        self.thor.x, self.thor.y, self.thor.z = self.x, GROUND, self.z + abs(math.sin(self.x * 0.05)) * (3 if not self.low else 0)
        self.thor.angle = clamp(-self.fall * 0.03, -14, 12) if self.z > ground else 0
        if self.low:
            self.thor.play("slide", stay=True)
        elif self.thor.playing == "slide":
            self.thor.stop()

    def climbs(self, ground):
        """He ran into the boxes, so he gets up there the hard way, and nobody has to fall off for that."""
        self.bump(many=0, text="Jump!")
        self.z, self.fall = ground, 200

    def rides(self, dt):
        """The boat. Heavy down the wave and light at the bottom, and she flies off the top."""
        self.heavy = self.held("space") or self.mouse_down
        k = int((self.x - self.shore) // WAVE)
        if k < 3:
            dt *= 0.62
        pull = DRAG * (HEAVY if self.heavy else 1)
        h, s = self.wave_at(self.x)
        if not self.flies:
            r = math.sqrt(1 + s * s)
            self.v = clamp(self.v - pull * s / r * dt + (240 - self.v) * 0.15 * dt, 170, 480)
            self.vx = self.v / r
            self.vy = self.vx * s
            self.x += self.vx * dt
            h2 = self.wave_at(self.x)[0]
            free = h + self.vy * dt - 0.5 * pull * dt * dt
            if free > h2 + 0.01 and s > 0.02:
                self.flies, self.since, self.up = True, self.time, free
                self.vy -= pull * dt
            else:
                self.up = h2
        else:
            self.vy -= pull * dt
            self.up += self.vy * dt
            self.x += self.vx * dt
            h2, s2 = self.wave_at(self.x)
            if self.up <= h2 and self.vy < self.vx * s2 + 20:
                self.lands(s2)
                self.up = h2
        self.speed = self.vx
        self.trace()
        self.sx += (210 + 6 * len(self.riders) - self.sx) * min(1, dt * 2)
        self.camera = self.x - self.sx
        slope = self.vy / max(60, self.vx) if self.flies else self.slope_here()
        self.tilt += (clamp(-math.degrees(math.atan(slope)), -42, 42) - self.tilt) * min(1, dt * (5 if self.flies else 12))
        self.water()
        self.meets()

    def lands(self, s):
        flew = self.time - self.since
        self.flies = False
        hard = self.vy
        r = math.sqrt(1 + s * s)
        self.v = clamp((self.vx + self.vy * s) / r, 170, 480)
        if self.since > self.time:
            flew = 0
        if s > 0.22 and hard < -150:
            self.v = 190
            self.bump((self.x, VALLEY - self.up), text="Splash!", many=0)
            self.sound("splash_big")
            self.burst("drops", (self.x + 60, VALLEY - self.up), 20)
        elif flew > 0.7:
            self.good_one((self.x, VALLEY - self.up - 60))
            self.float("%.1f seconds in the air" % flew, (self.x + 170, VALLEY - self.up - 100), "good")      # the sea pulls it to the left
            self.sound("splash_big")
            self.shake(3, 0.2)
            self.burst("drops", (self.x - 60, VALLEY - self.up), 14)
            self.burst("drops", (self.x + 70, VALLEY - self.up), 14)
        else:
            self.sound("splash")

    def water(self):
        """The waves in front of the boat and the ones behind it. Every picture is one whole wave."""
        cam = self.camera
        if not self.waves:
            self.waves = [Actor("wave_80", 0, 330, shadow=False) for i in range(3)]
            self.back_waves = [Actor("wave_80", 0, 180, shadow=False, tint="#7f8bb0") for i in range(4)]
            self.rain = [Actor("rain_far", 0, 199, shadow=False, alpha=0.5), Actor("rain", 0, 331, shadow=False, alpha=0.7)]
        first = int((cam - self.shore) // WAVE)
        for i, w in enumerate(self.waves):
            w.picture = "wave_%d" % self.top_of(first + i)
            w.x = self.shore + (first + i + 0.5) * WAVE
            w.z = 330 - VALLEY - 150 + self.tides
        # they go by a little slower, and they come from somewhere else
        far = cam * 0.6
        first = int((far - self.shore + 150) // WAVE)
        for i, w in enumerate(self.back_waves):
            w.picture = "wave_%d" % self.top_of(first + i + 3)
            w.x = cam + self.shore + (first + i + 0.5) * WAVE - 150 - far
            w.z = 180 - 226 - 150 + self.tides * 0.8

    def no_water(self):
        for w in self.waves + self.back_waves + self.rain:
            w.remove()
        self.waves, self.back_waves, self.rain = [], [], []

    def meets(self):
        """Everybody who hangs on a balloon or sits on a cloud, and whoever comes close takes them along."""
        for g in list(self.guests):
            kid, a, x, up, what = g
            if what == "cloud":
                g[2] = x = x - 30 * self.dt
            bob = 5 * math.sin(self.time * 3 + a._id)
            side, seat = a.seat if what == "cloud" else (0, 0)
            a.x, a.z = x - side, up + bob + (28 if what == "balloon" else -33 - seat)
            if kid:
                k = kid.actor
                k.y = GROUND - 1
                k.x, k.z, k.angle = x, up + bob - 33, 6 * math.sin(self.time * 4 + a._id)
                k.face = "west" if what == "balloon" else None
                k.picture = kid.name if what == "balloon" or x > self.camera + 660 else "up-" + kid.name
                reach = 62 if what == "balloon" else 46 if len(self.riders) > 3 else 54          # whoever has few people gets them more easily
                if what == "balloon" and kid.asks and x < self.camera + 600:
                    kid.asks = False
                    k.say("Fly up to me!", 1.6)
                near = abs(x - self.x) < reach and abs(up - self.high() - (44 if self.mode == "sea" else 0)) < reach
                if near and self.wild():
                    continue
                if near and what == "cloud" and abs(self.vy) > 130:
                    if k.bubble is None:               # nobody jumps onto a broom that shoots past him
                        k.say("Slow down!", 0.7)
                elif near:
                    g[0] = None
                    kid.actor.angle = 0
                    kid.actor.picture = kid.name
                    self.gets_on(kid)
                    if what == "balloon":
                        a.toss(a.x + 60, a.y, 1.4, high=200)
                        self.guests.remove(g)
                        self.after(1.2, a.remove)
                        continue
                    a.pop(1.3)
            if x < self.camera - 60:
                self.guests.remove(g)
                a.remove()
                if kid:
                    kid.sits()

    def soars(self, dt):
        """The witch's broom flies wherever he steers it, and the others hang behind it like the tail of a kite."""
        across, down = self.arrows
        if self.mouse_drives and self.mouse:
            mx, my = self.mouse[0] - self.camera, self.mouse[1]
            across, down = clamp((mx - self.sx) / 40, -1, 1), clamp((my - (GROUND - self.up)) / 30, -1, 1)
        quick = min(1, dt * 7)
        self.vx += (230 * across - self.vx) * quick
        self.vy += (-230 * down - self.vy) * quick
        if not down:                                   # nearly there is good enough, the last bit he glides by himself
            for kid, cloud, x, up, what in self.guests:
                if kid and 0 < x - self.x < 280 and abs(up - self.up) < 56:
                    self.up += clamp(up - self.up, -70 * dt, 70 * dt)
                    break
        self.left += (150 + 26 * len(self.riders) - self.left) * min(1, dt * 1.6)      # the more there are, the further in front he flies
        self.sx = clamp(self.sx + self.vx * dt, self.left, 560)
        self.up = clamp(self.up + self.vy * dt, 34, 196)     # any higher and the line on top covers him
        self.speed = 270 if self.mode == "big" else 250
        self.camera += self.speed * dt
        self.x = max(self.camera + self.sx, self.x + 24 * dt)
        self.sx = self.x - self.camera
        if self.mode == "big":
            self.tides += ((8 if self.wet else -190) - self.tides) * min(1, dt * 0.7)
            self.water()
            wet = self.wave_at(self.x)[0] + self.tides + GROUND - VALLEY + 26
            if self.up < wet and self.tides > -150:
                self.up = wet
                self.vy = 380
                self.sound("splash_big")
                self.burst("drops", (self.x, GROUND - self.up), 16)
        self.trace()
        self.meets()

    def falling(self, dt):
        """Whoever fell off turns round and round, and then he sits in front again."""
        for kid in list(self.fallers):
            a = kid.actor
            kid.vy -= 900 * dt
            kid.x += kid.vx * dt
            kid.up += kid.vy * dt
            a.x, a.y, a.z = kid.x, GROUND + 2, kid.up
            a.angle += kid.spin * dt
            if kid.up < -110:
                self.fallers.remove(kid)
                kid.sits()
                a.hop(10, 0.3)

    def lay(self, a, x, up, angle):
        """Puts somebody down with the middle of him that high over the ground, turned that far."""
        a.x, a.y, a.z, a.angle = x, GROUND, up - 33, angle

    def puts_everybody(self, dt):
        """Everybody where he belongs, and the broom under all of them."""
        mode, x = self.mode, self.x
        nodes = []                                     # where the broom goes through, from the front to the back
        if mode == "sea":
            self.in_the_boat(dt)
            return
        self.boat.alpha = 0
        if mode != "big" and self.waves:
            self.no_water()
        if mode == "sweep":
            self.thor.x, self.thor.z, self.thor.angle, self.thor.y = x, 0, 0, GROUND + 3
            turn = 28 if self.side == "right" else -14
            self.hides_broom(1)
            s, b = self.stick[0], self.brush
            c, d = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            s.alpha = b.alpha = 1
            s.x, s.y, s.z, s.angle = x + 26, GROUND + 4, 44, 90 - turn
            b.x, b.y, b.z, b.angle = x + 26 + 34 * d, GROUND + 4, 44 - 34 * c, -90 - turn
            return
        flying = mode in ("air", "big")
        gap = 38 if flying else 27
        if flying:
            lean = clamp(-self.vy * 0.12, -26, 26)
            self.lay(self.thor, x, self.up, lean + 12)
            nodes.append((x + 44, self.up - 6 + self.vy * 0.05))
            nodes.append((x, self.up - 10))
        else:
            nodes.append((x + 36, self.z + 26))
            nodes.append((x, self.z + 24))
        for i, kid in enumerate(self.riders):
            far = gap * (i + 1)
            # in the air it bends softly, on the street everybody jumps where he jumped
            high = (self.back(far - 30) + 2 * self.back(far) + self.back(far + 30)) / 4 if flying else self.back(far)
            px, up = x - far, high - self.sags * 0.0003 * far * far
            steep = math.degrees(math.atan2(self.back(far - 10) - self.back(far + 10), 20))
            a = kid.actor
            if flying:
                middle, angle = up, 72 - steep * 0.8 + 5 * math.sin(self.time * 6 + i)
                nodes.append((px, up - 6))
            elif self.lows[-1 - int(far / 3)]:
                middle, angle = 13, 80
                nodes.append((px, 14))
            else:
                middle, angle = up + 33 + abs(math.sin(px * 0.05)) * 3, clamp(-steep * 0.25, -14, 14)
                nodes.append((px, up + 24))
            if kid.k < 1:
                kid.k = min(1, kid.k + dt / 0.5)
                k = kid.k
                kid.x += self.speed * dt               # the street goes by, he doesn't
                px, middle, angle = kid.x + (px - kid.x) * k, kid.up + 33 + (middle - kid.up - 33) * k + 260 * k * (1 - k), angle * k - 360 * k * (k < 1)
            self.lay(a, px, middle, angle)
            a.y = GROUND - 0.02 * (i + 1)
            a.stride = 100000 if flying else 78
        self.thor.stride = 100000 if flying else 92
        self.draws_broom(nodes)

    def draws_broom(self, nodes):
        """One stick from everybody to the one behind him, so the whole broom goes up and down with them."""
        last = nodes[-1]
        nodes.append((last[0] - 24, last[1] - 2))
        self.hides_broom(len(nodes) - 1)
        for i in range(len(nodes) - 1):
            if i >= len(self.stick):
                break
            front, behind = nodes[i], nodes[i + 1]
            s = self.stick[i]
            s.alpha = 1
            s.x, s.y, s.z = behind[0], GROUND + 0.5, behind[1]
            s.angle = -math.degrees(math.atan2(front[1] - behind[1], front[0] - behind[0]))
        end = nodes[-1]
        self.brush.alpha = 1
        self.brush.x, self.brush.y, self.brush.z, self.brush.angle = end[0] + 6, GROUND + 0.6, end[1], self.stick[min(len(nodes) - 2, len(self.stick) - 1)].angle

    def hides_broom(self, first):
        for s in self.stick[first:]:
            s.alpha = 0

    def in_the_boat(self, dt):
        """Thor rows in front, and everybody else sits behind him."""
        b, up = self.boat, self.up - (7 if self.heavy and not self.flies else 0)
        b.alpha = 1
        top = VALLEY - up
        c, s = math.cos(math.radians(self.tilt)), math.sin(math.radians(self.tilt))
        b.x, b.y, b.z, b.angle = self.x, 262, 262 - top + 10, self.tilt

        def seat(a, along, high, lean):
            x, y = self.x + along * c + high * s, top + along * s - high * c
            a.x, a.y, a.z, a.angle = x, 261, 261 - y - 33, self.tilt * 0.7 + lean
        push = 10 if self.heavy else 0
        self.thor.stride = 100000
        seat(self.thor, 56, 34 - push * 0.6, push)
        self.hides_broom(1)
        paddle, blade = self.stick[0], self.brush
        row = 40 * math.sin(self.time * 7)
        paddle.alpha = blade.alpha = 1
        px, py = self.x + 66 * c + 26 * s, top + 66 * s - 26 * c
        paddle.x, paddle.y, paddle.z, paddle.angle = px - 10, 263, 263 - py, 60 + row + self.tilt
        d = math.radians(60 + row + self.tilt)
        blade.x, blade.y, blade.z, blade.angle = px - 10 + 34 * math.cos(d), 263, 263 - py - 34 * math.sin(d), 60 + row + self.tilt + 180
        for i, kid in enumerate(self.riders):
            a = kid.actor
            a.stride = 100000
            along = 56 - 15.5 * (i + 1)
            lag = clamp(self.vy * 0.03, -8, 8) * math.sin(i + 1) if self.flies else 0
            seat(a, along, 32 - push * 0.6 + lag, push)
            a.y = 260.9 - 0.02 * i
            if kid.k < 1:
                kid.k = min(1, kid.k + dt / 0.5)
                k = kid.k
                kid.x += self.speed * dt
                y = GROUND - kid.up
                a.x, a.z, a.angle = kid.x + (a.x - kid.x) * k, (a.y - y) + (a.z - (a.y - y)) * k + 200 * k * (1 - k), a.angle * k

    # ---- the game that plays itself with the start sign over it

    def demo(self):
        yield self.until(lambda: self.mode == "horse" and self.things, 6)
        while self.mode == "horse":
            ahead = [t for t in self.things if not t.done and t.x - self.x < 80]
            if ahead:
                if THINGS[ahead[0].kind][1]:
                    yield self.hold("space", 0.25)
                else:
                    yield self.hold("down", 0.8)
                yield 0.4
            else:
                yield


class Prop:
    """Something that falls out of the sky and lies there."""

    def __init__(self, game, picture, x, z, falls, loud=False):
        self.game, self.x, self.floor, self.z, self.v, self.loud, self.done, self.waits, self.sign = game, x, z, z + falls, 0, loud, True, False, None
        self.kind = picture
        self.actor = Actor(picture, x, GROUND - 3, z=self.z, shadow=not loud)
        self.rests = False
        game.things.append(self)

    def step(self, dt):
        g = self.game
        if not self.rests:
            self.v -= 1100 * dt
            self.z += self.v * dt
            if self.z <= self.floor:
                self.z = self.floor
                hard = self.v < -120
                self.v = -self.v * 0.26 if hard else 0
                self.rests = not hard
                if hard:
                    g.sound("hull" if self.loud else "crate")
                    g.burst("dust", (self.x - 20, GROUND), 6 if not self.loud else 16)
                    if self.loud:
                        g.shake(9, 0.5)
            self.actor.z = self.z
        if self.x < g.camera - 460:
            self.gone()
            g.things.remove(self)

    def gone(self):
        self.actor.remove()
        if self.sign:
            self.sign.remove()


class Thing(Prop):
    """Something you jump over, or slide under. With waits=True nothing goes on until he does."""

    def __init__(self, game, kind, x, waits=False):
        self.wide, self.tall, _ = THINGS[kind]
        Prop.__init__(self, game, {"crates": "crate", "banner": "hill_banner"}.get(kind, kind), x, 0 if self.tall else 42, 330)
        self.kind, self.waits, self.done, self.hit, self.again = kind, waits, False, False, None
        self.more, self.patience = [], 8
        if kind == "crates":
            self.more = [Actor("crate", x, GROUND - 3, z=self.z + 26, shadow=False)]
        elif kind == "banner":
            self.actor.shadow = False
            self.more = [Actor("balloon-teal", x + dx, GROUND - 4, z=self.z + 26, shadow=False, swings=5) for dx in (-84, 84)]

    def step(self, dt):
        Prop.step(self, dt)
        g, a = self.game, self.actor
        if a.gone:
            return
        up = 0
        if self.kind == "sheep" and self.rests and not self.done:
            up = 17 * abs(math.sin(g.time * 5.2))      # it jumps too
            a.z = up
            a.picture = "sheep_up" if up > 4 else "sheep"
        for i, m in enumerate(self.more):
            m.z = self.z + 26
        dx = self.x - g.x
        if self.hit:
            return
        if self.tall:
            if abs(dx) < self.wide / 2 + 6 and g.z < (self.tall + up) * 0.72 and not self.done:
                self.hits()
            elif dx < -self.wide / 2 - 12 and not self.done:
                self.passes()
        else:
            if 0 < dx < self.wide / 2 - 4 and not g.low and g.z < 60 and not self.done:
                self.hits()
            elif dx < -self.wide / 2 and not self.done:
                self.passes()

    def gives_up(self):
        """Nobody did anything, so it gets out of the way itself."""
        self.done = self.hit = True
        if self.sign:
            self.sign.remove()
            self.sign = None
        for m in [self.actor] + self.more:
            m.toss(m.x + 500, m.y, 1.2, high=60)

    def passes(self):
        self.done = True
        g = self.game
        if self.sign:
            self.sign.remove()
            self.sign = None
        g.hopped = False
        g.good_one((self.x, GROUND - 60))
        text = AFTER.get(self.kind)
        if text:
            self.actor.say(text, 0.8)
        if self.kind == "dog":
            g.sound("bark")

    def hits(self):
        self.hit = self.done = True
        g, a = self.game, self.actor
        g.missed.append(self.kind)
        g.bump((self.x, GROUND - 20), text="Ouch!" if self.tall else "Bonk!")
        if self.sign:
            self.sign.remove()
            self.sign = None
        if self.kind == "dog":
            a.say("Woof!", 0.9)
            a.hop(20)
        elif self.tall:
            for m in [a] + self.more:
                m.toss(m.x + random.randint(120, 240), m.y, 0.8, high=130)
                m.turn(random.choice((-400, 400)), 0.8)

    def gone(self):
        Prop.gone(self)
        for m in self.more:
            m.remove()


class Flier:
    """Something that comes toward him through the air: a black cloud, a goose, a taco or a bus."""

    def __init__(self, game, picture, x, up, speed, harmless=False, taco=False, bus=False):
        self.game, self.x, self.up, self.speed, self.harmless, self.taco, self.bus = game, x, up, speed, harmless, taco, bus
        self.kind, self.done, self.waits, self.sign, self.hot = picture, False, False, None, 0
        self.actor = Actor(picture, x, GROUND - (1 if not bus else 3), z=up - 14, shadow=False)
        game.things.append(self)

    def step(self, dt):
        g, a = self.game, self.actor
        self.x += self.speed * dt
        if self.taco:
            self.up -= 105 * dt
            a.angle += 160 * dt
        a.x = self.x
        storm = STORMS.get(self.kind)
        a.z = self.up - (storm[0] / 2 if storm else 14) + (4 * math.sin(g.time * (3 if storm else 7) + self.x * 0.02) if not self.taco else 0)
        if storm and g.time > self.hot:                # it flickers in there
            self.hot = g.time + random.uniform(0.3, 1.1)
            a.flash("#bcd8ff")
        if self.x < g.camera - 120 or self.up < -30:
            self.gone()
            g.things.remove(self)
            return
        dx, dy = self.x - g.x, self.up - g.up
        if self.taco:
            if abs(dx) < 34 and abs(dy) < 34 and not self.done:
                self.done = True
                g.sound("pick")
                g.float("Taco!", (self.x, GROUND - self.up - 20), "good")
                g.good_one((self.x, GROUND - self.up))
                self.gone()
                g.things.remove(self)
        elif self.bus:
            if abs(dx) < 92 and abs(g.up - 80) < 62 and g.time > self.hot:
                self.hot = g.time + 1
                g.up, g.vy = 146, 260
                g.sound("hull")
                g.good_one(None)
        elif self.harmless:
            if abs(dx) < 34 and abs(dy) < 30 and not self.done:
                self.done = True
                a.say("Honk!", 0.7)
                self.speed = -150
                g.sound("flock")
                g.bump(None, 1, "Honk!")
        elif not self.done:
            _, across, high = storm
            if abs(dx) < across and abs(dy) < high + 6:
                self.zaps(0)
            else:
                for i in range(len(g.riders)):
                    far = 38 * (i + 1)
                    if abs(self.x - g.x + far) < across - 18 and abs(self.up - g.back(far)) < high - 4:
                        self.zaps(i)
                        break

    def zaps(self, i):
        """Whoever sits there falls off, and once he has the first star so does the one behind him."""
        g = self.game
        self.done = True
        g.clean = 0
        g.shake(6, 0.3)
        g.sound("breaker")
        g.burst("sparks", (self.x, GROUND - self.up), 14)
        self.actor.flash("#ffffff")
        g.lose(i, 2 if len(g.riders) > 4 and g.most >= g.many and not g.lost else 1)
        g.float("Zap!", (self.x + 90, GROUND - self.up - 50), "bad")

    def gone(self):
        self.actor.remove()
