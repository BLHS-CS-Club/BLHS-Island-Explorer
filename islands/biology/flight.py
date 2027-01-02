"""Year 4, AP Biology: he's a bat in a black forest behind the stadium, and he only sees what his call lights up.

Everything out here has a way (how far along the flight it is), an x and a height. self.way is how far he has come, so
what's left between the two is how far away it still is, and 1 divided by that is how big it looks.
"""
import math
import random

from minigame import Actor, Box, KeyPlate, Line, Words, clamp, pictures, shuffled
from top import Top

SIZES = [0.08 * 1.2137 ** i for i in range(14)]                    # every tree is painted in these sizes
FAR, NEAR = 12, 0.62                                               # that's where things come up and where they go
MID, GROUND = 150, 177                                             # where he looks to, and how far below that the ground right under him is
TRUNKS, LOW = ("trunk_a", "trunk_b", "trunk_c", "trunk_d"), ("thin_a", "thin_b", "fern", "stump", "moss_a", "moss_b")
TALL = {"trunk_a": 900, "trunk_b": 900, "trunk_c": 900, "trunk_d": 900, "thin_a": 180, "thin_b": 180, "fern": 60, "stump": 40, "moss_a": 9, "moss_b": 9}     # how high he has to be to fly over it
WINGS = 8                                                          # so close the owl spreads his wings, and then he can't turn any more
TOP = 205                                                          # higher up he would be behind the line on top
BODY = 36                                                          # so far over his feet is the middle of him
MOTHS = ("smooth", "furry", "ears", "tiger")
BLUE, ALL = ("blue", "call"), ("blue", "gold", "call")
for family, kinds, lights, sizes in (("trunks", TRUNKS[:2], BLUE, ((62, 201), (134, 244), (198, 283), (292, 420))), ("bark", TRUNKS[2:], ALL, ((42, 201), (90, 244), (132, 283), (194, 420))),
                                     ("low", LOW, ALL, ((21, 42), (45, 91), (66, 133), (97, 196)))):
    for part, first, last, (wide, tall) in zip("smlx", (0, 6, 10, 12), (6, 10, 12, 14), sizes):
        pictures("%s-%s.png" % (family, part), wide, tall, ["%s-%d-%s" % (tree, i, light) for light in lights for tree in kinds for i in range(first, last)])
pictures("logs.png", 580, 78, ["log-%d-%s" % (i, light) for light in ("blue", "call") for i in range(14)])
pictures("lanterns.png", 50, 110, ["lantern-%d" % i for i in range(4, 14)])
pictures("owls.png", 268, 120, ["owl-%d" % i for i in range(4, 14)])
pictures("bats.png", 128, 76, ["bat-%s-%d" % (wings, i) for wings in ("up", "down") for i in range(4, 14)])
pictures("goals.png", 200, 304, ["goal-%d" % i for i in range(2, 14)])
pictures("moths.png", 65, 29, ["%s-%s-%d" % (kind, wings, i) for kind in MOTHS for wings in ("open", "shut") for i in range(4, 14)])

NIGHTS = ({"name": "First night", "speed": 3, "gap": 4.4, "reach": 11},
          {"name": "Second night", "speed": 3.8, "gap": 6, "reach": 5.4},
          {"name": "Third night", "speed": 4.4, "gap": 7, "reach": 11})
START = {"smooth": 19, "furry": 4, "ears": 5, "tiger": 2}          # thirty moths live here
WORTH = {"smooth": 1, "furry": 2, "ears": 2, "tiger": -1}
AFTER = 0.1                                                        # so long he has to fly toward a moth before his neck helps
WIDE, PULL = (50, 58), (0, 360)                                  # how far beside him he still gets one, and how much his neck helps, with the mouse and with the keys
CALM = 2.4                                                         # so many turns in a second are fine, with more of them he gets dizzy
SLIDE = 0.84                                                       # what's left of his speed after every step without a key
NECK = 0.9                                                         # so long after a key he still goes for what he was flying to


def size_of(d):
    """which of the fourteen sizes something has when it's that far away"""
    s, i = 1 / d, 0
    while i < 13 and s > SIZES[i] * 1.1017:
        i += 1
    return i


class Thing:
    """Something in the forest: a tree, a moth, the owl. The actor is only there while it's close enough to see."""

    def __init__(self, what, way, x, high=0):
        self.what, self.way, self.x, self.high = what, way, x, high
        self.lit = 0                                               # so many seconds the call still shows it
        self.wanted = [0, 0]                                       # so long he has flown toward it, to the side and up
        self.size, self.actor, self.passed = -1, None, False
        self.turn = random.random() * 6


class Flight(Top):
    title = "Ears in the Dark"
    how = "You're a bat in the dark. Press Space to call, fly to the moths that light up, and don't hit a tree."
    controls = [("arrows", "fly"), ("space", "call"), ("mouse", "he flies to it, click to call")]
    arrows_by = "mouse"
    sounds_like = "garden"
    goals = (90, 130, 220)
    darkness = 0.6
    own_start = False

    def start(self):
        self.behind = Box(320, 60, 1000, 900, "#04070f", layer="floor", z=-450)       # when the world turns over or shakes, there's only the night behind it
        self.sky = Actor("woods", 320, 150, layer="floor", shadow=False, joint="middle")
        self.rings = [Actor("woods_%d" % i, 320, 150, layer="floor", shadow=False, joint="middle", alpha=0) for i in (1, 2, 3)]
        self.golden = Actor("woods_gold", 320, 150, layer="floor", shadow=False, joint="middle", alpha=0)
        self.whole = Actor("woods_whole", 320, 150, layer="floor", shadow=False, joint="middle")
        self.lines = Actor("woods_lines", 320, 150, layer="floor", shadow=False, joint="middle", alpha=0)
        self.places = [self.sky, self.golden, self.whole, self.lines] + self.rings
        self.swarm = []                                            # everybody who sits in the light at the very end
        self.glow = Actor(None, 320, 110, shines=340)
        self.bat = Actor("bat_up", 320, 327, z=150, shadow=False)
        self.x, self.high, self.push, self.lift_ = 0, 150, 0, 0
        self.way, self.speed, self.wanted = 0, 0, 0
        self.trees, self.moths, self.spare = [], [], []
        self.later = []                                            # moths that are still too far away, so nobody has to look after them
        self.wave, self.in_a_row, self.caught, self.stuck = None, 0, 0, 0
        self.wild, self.last_way = 0, [0, 0]
        self.by_mouse, self.flaps, self.light, self.tries = False, 0, "blue", [0, 0]
        self.going = [0, 0]                                        # which way he flew last, to the side and up
        self.lives_here = dict(START)
        self.missed, self.had = {}, {}
        self.seeds = [random.random() * 6 for _ in range(4)]
        self.bend, self.curve_from, self.swing = 1, 0, 0.7         # swing is how far the moths fly to the sides, less in the first night
        self.next_tree, self.next_near, self.next_fern = 1.2, 5, 1
        self.flying = False                                        # no trees until he lets go of his branch
        self.reach, self.dark = 11, 0.6
        self.owls, self.logs, self.lanterns = [], [], []
        self.nights, self.ate = [], []                             # who lived in the forest in every night, and whom he caught
        self.post, self.good_kick, self.saw_log = None, False, False
        self.asleep, self.last_bite = False, 0                     # during the day he doesn't call
        self.mid_x, self.mid_y = 320, MID
        self.aside = 0                                             # so far to the right of the middle he looks. The field lies there
        self.easy = self.lost_rounds                               # after a lost round he flies slower, gets them from further away and hears the orange ones sooner
        self.tip = KeyPlate(None, "", self.bat, side="under")             # it hangs under him, because the moths come from above and from ahead
        self.told_red, self.ate_red = False, False                 # what the red ones do is said when the first one lights up and when he eats one
        self.right_calls, self.need, self.tip_since, self.misses, self.by_owl = 0, 0, 9, 0, False
        self.hoop = Line([], "#cfe2f4", 1, alpha=0)
        self.rain = None
        self.free = False                                          # out over the field there are no trees, but he still flies
        for place in self.places:                                  # he sleeps upside down, so the forest hangs upside down
            place.angle = 180
        self.bat.picture, self.bat.angle, self.bat.y, self.bat.z = "bat_hang", 180, 176, 0

    # ---- where things are ----

    def path(self, way):
        """The way through the trees where nothing ever stands. The moths fly on it, so whoever follows them never hits one."""
        a, b, c, d = self.seeds
        p = (way - self.curve_from) * self.bend
        much, side = clamp(p / 9, 0, 1) * self.swing, math.sin(p * 0.21 + a)
        # most of the time it's somewhere left or right and not in the middle, so nobody gets rich by just sitting there
        return (much * ((150 if side > 0 else -150) * math.sqrt(abs(side)) + 34 * math.sin(p * 0.53 + b)),
                118 + much * (50 * math.sin(p * 0.19 + c) + 24 * math.sin(p * 0.47 + d)))

    def shows(self, thing, picture):
        if thing.actor is None:
            thing.actor = self.spare.pop() if self.spare else Actor(None, 0, 0, shadow=False)
            thing.actor.z, thing.actor.angle, thing.actor.flip, thing.actor.shines = 0, 0, False, 0
            thing.actor.layer = None
        thing.actor.picture = picture

    def leaves_it(self, thing):
        if thing.actor:
            thing.actor.alpha, thing.actor.shines = 0, 0
            thing.actor.x = -400
            self.spare.append(thing.actor)
            thing.actor = None

    # ---- the trees ----

    def grows(self):
        """One more tree far ahead, and every now and then one right next to the way he has to fly."""
        way = self.next_tree
        x, high = self.path(way)
        trunks = TRUNKS if self.light == "blue" else TRUNKS[2:]    # only two of them are painted in the light of the stadium
        if way >= self.next_near:
            self.next_near += random.uniform(3.6, 5) * max(1, self.wanted / 3.2)
            side = -1 if x > 60 else 1 if x < -60 else random.choice((-1, 1))
            tree = Thing(random.choice(trunks), way, x + side * random.uniform(84, 118))
        else:
            what = random.choice(trunks if random.random() < 0.5 else LOW[:4] if self.light == "blue" else LOW[2:4])
            side = random.choice((-1, 1))
            far = random.uniform(105, 620) if random.random() < 0.62 else random.uniform(620, 1500)
            tree = Thing(what, way, side * far)
            if abs(tree.x - x) < 100:
                tree.x = x + (100 if tree.x > x else -100) * random.uniform(1, 1.5)
        tree.flip = random.random() < 0.5
        self.trees.append(tree)
        self.next_tree += random.uniform(0.24, 0.66) * (1 if self.light == "blue" else 1.7)

    def grows_low(self):
        """Ferns, mushrooms and stones with moss, so the ground goes by under him. They only come up when he's close, further away nobody would see them."""
        self.next_fern = max(self.next_fern + random.uniform(0.18, 0.42), self.way + 4.5)
        fern = Thing(random.choice(("fern", "fern", "stump", "moss_a", "moss_a", "moss_b", "moss_b")), self.next_fern, random.choice((-1, 1)) * random.uniform(10, 460))
        fern.flip, fern.low = random.random() < 0.5, True
        self.trees.append(fern)

    def update(self, dt):
        if self.flying or self.free:
            self.steers(dt)
        self.speed += clamp(self.wanted - self.speed, -8 * dt, 6 * dt)
        if self.stuck > 0:
            self.stuck -= dt
            self.speed = 0
            if self.stuck <= 0:
                self.bat.angle = 0
        self.way += self.speed * dt
        while self.flying and self.next_tree < self.way + FAR:
            self.grows()
        while self.flying and self.next_fern < self.way + 6:
            self.grows_low()
        before = self.wave
        if self.wave is not None:
            self.wave += 15 * dt
        # the whole picture leans a little against him, that makes it deep
        self.mid_x, self.mid_y = 320 + self.aside - self.x * 0.05, MID + (self.high - 150) * 0.06
        for place in self.places:
            place.x, place.y = self.mid_x - self.aside, self.mid_y
        self.glow.x, self.glow.y = self.mid_x, self.mid_y - 40
        for tree in self.trees[:]:
            self.moves_tree(tree, before, dt)
        while self.later and self.later[0].way < self.way + FAR + 0.5:
            self.moths.append(self.later.pop(0))
        for moth in self.moths[:]:
            self.moves_moth(moth, before, dt)
        for log in self.logs[:]:
            self.moves_log(log, before, dt)
        for owl in self.owls[:]:
            self.moves_owl(owl, dt)
        for lamp in self.lanterns[:]:
            self.moves_lantern(lamp)
        if self.post:
            self.moves_post(self.post)
        self.moves_hoop()
        if self.rain:
            self.rain.y = 300 + (self.time * 560) % 330
            self.rain.x = self.mid_x - (self.time * 150) % 90 + 40
        if self.swarm:
            self.flutters(dt)
        if self.wave is not None and self.wave > FAR:
            self.wave = None
        if self.flying or self.free:
            self.bat.x = self.mid_x + self.x * 0.65
            self.bat.y, self.bat.z = self.mid_y + GROUND, self.high
            self.hints(dt)

    def hints(self, dt):
        """The one key he needs next: away from the owl, a call when nothing is lit up, and at first also the way to the next moth."""
        self.tip_since += dt
        if self.asleep or self.stuck > 0:
            self.tip.show()
            return
        for owl in self.owls:
            if 1 < owl.way - self.way < WINGS + 0.5 and abs(owl.x - self.x) < 120 and abs(owl.high - self.high) < 100:
                self.tip.show(self.away_from(owl), "Dodge")
                return
        ahead = [m for m in self.moths if 1.1 < m.way - self.way < 10 and m.what != "tiger"]
        lit = [m for m in ahead if m.lit > 0.15]
        dark = [m for m in ahead if m.lit <= 0.15 and m.way - self.way < self.hears(m) - 0.3]
        near = min([m.way for m in lit] or [999])
        if self.wave is None and dark and min([m.way for m in dark]) < near:
            self.need += dt
            self.tip.show("space", "Call", now=self.right_calls < 5 or self.need > 0.9)       # once he knows it, it's only pale until he forgets it
            return
        self.need = 0
        soon = [m for m in lit if m.way - self.way > 1 + self.speed * 0.2]
        if not soon or self.by_mouse or self.caught > 9 and self.misses < 3:
            self.tip.show()
            return
        moth = min(soon, key=lambda m: m.way)
        x, high = moth.x - self.x, moth.high - self.high
        if max(abs(x), abs(high)) < 34:
            self.tip.show()
            return
        way = ("right" if x > 0 else "left") if abs(x) > abs(high) else "up" if high > 0 else "down"
        if self.tip_since > 0.35:                                  # or it jumps from one arrow to the other
            self.tip_since, self.tip_way = 0, way
        self.tip.show(self.tip_way, "Fly")

    def away_from(self, owl):
        """The shorter way out. When the owl comes right at him it's the way to the outside, because he seems to come from the middle."""
        gap = self.x - owl.x if abs(self.x - owl.x) > 12 else self.x
        if gap >= 0:
            return "right" if owl.x < 165 else "left"
        return "left" if owl.x > -165 else "right"

    def moves_tree(self, tree, before, dt):
        d = tree.way - self.way
        if d < NEAR:
            self.leaves_it(tree)
            self.trees.remove(tree)
            return
        if d < 1 and not tree.passed:
            tree.passed = True
            self.goes_past(tree)
        s = 1 / d
        x = self.mid_x + (tree.x - 0.35 * self.x) * s
        if tree.lit > 0:
            tree.lit -= dt
        if before is not None and before <= d < self.wave:
            tree.lit = 0.42 if self.light == "blue" else 0
        if x < -170 or x > 810:
            self.leaves_it(tree)
            tree.size = -1
            return
        size = size_of(d)
        look = "call" if tree.lit > 0 else "blue" if tree.what in TRUNKS[:2] else self.light
        if (size, look) != tree.size:
            tree.size = size, look
            self.shows(tree, "%s-%d-%s" % (tree.what, size, look))
            tree.actor.flip = tree.flip
        it = tree.actor
        it.x, it.y = x, self.mid_y + GROUND * s + 4 * s
        it.alpha = clamp((d - NEAR) / 0.3, 0, 1) if d < 0.92 else clamp((FAR - d) / 1.5, 0, 1)

    def goes_past(self, tree):
        """The tree is where he is. Right in front of him he hits it, and a little beside it he hears it."""
        away = 999 if getattr(tree, "low", False) else abs(tree.x - self.x)
        high = TALL[tree.what]
        if self.stuck > 0 or self.high > high * 0.8 or not self.wanted:
            return
        if away < (48 if tree.what in TRUNKS else 32):
            self.hits(tree)
        elif away < 84:
            self.sound("whoosh")
            self.burst("dust", (self.bat.x + (30 if tree.x > self.x else -30), self.bat.y - self.high), 3)

    def hits(self, tree):
        """He sticks to it for a moment and shakes his head. Nothing gets lost but time."""
        self.stuck, self.in_a_row = 0.8, 0
        tree.way += 0.1                                            # so he's in front of it and not behind it
        self.push = -300 if tree.x > self.x else 300
        self.bat.angle = 0
        self.sound("crate")
        self.shake(6, 0.3)
        self.burst("stars", (self.bat.x, self.bat.y - self.high), 5)
        self.bat.wiggle()

    # ---- the bat ----

    def steers(self, dt):
        across, down = self.arrows
        self.tries = [t - dt for t in self.tries]
        self.wild = max(0, self.wild - CALM * dt)                   # somebody who only hammers on the keys turns around all the time
        for i, way in enumerate((across, down)):
            if way and way != self.last_way[i]:
                self.wild += 1
                self.last_way[i] = way
        if self.wild > 7 and self.stuck <= 0:
            self.wild = 0
            self.float("dizzy", (self.bat.x, self.bat.y - self.high - 30), "bad")
            self.run(self.tumbles())
        used = self.by_mouse
        if across or down:
            self.by_mouse = False
            for i, way in enumerate((across, -down)):
                if way:
                    self.tries[i], self.going[i] = NECK, way
        elif self.mouse and self.mouse_moved:
            self.by_mouse, self.tries = True, [0.5, 0.5]
        if used != self.by_mouse:
            self.wild += 1.6
        if self.by_mouse and self.mouse:
            to_x = clamp((self.mouse[0] - self.mid_x) / 0.65, -255, 255)
            to_high = clamp(self.mid_y + GROUND - self.mouse[1] - BODY, 40, TOP)
            across = clamp((to_x - self.x) / 26 - self.push / 260, -1, 1)
            down = -clamp((to_high - self.high) / 26 - self.lift_ / 260, -1, 1)
            self.going = [to_x - self.x, to_high - self.high]
        if self.stuck > 0:
            across = down = 0
        self.push = clamp(self.push + across * 1500 * dt, -310, 310)
        self.lift_ = clamp(self.lift_ - down * 1500 * dt, -280, 280)
        if not across:
            self.push *= SLIDE ** (60 * dt)
        if not down:
            self.lift_ *= SLIDE ** (60 * dt)
        self.snaps(dt)
        if max(self.tries) < -2.5 and not self.by_mouse:           # whoever doesn't fly for a while sinks to the ground
            self.high -= 24 * dt
        self.x = clamp(self.x + self.push * dt, -255, 255)
        self.high = clamp(self.high + self.lift_ * dt, 40, TOP)
        # he leans into the curve, beats fast on the way up and glides on the way down
        if self.stuck <= 0:
            self.bat.angle = self.push / 310 * 24
        self.flaps += dt * (3.2 + max(-2.4, self.lift_ / 60))
        self.bat.picture = "bat_up" if self.flaps % 1 < 0.5 else "bat_down"

    def snaps(self, dt):
        """He stretches his neck for a moth that lights up right in front of him, but only when he was already flying toward it."""
        near = [m for m in self.moths if m.lit > 0 and m.what != "tiger" and 1 < m.way - self.way < 2.4 and abs(m.x - self.x) < 125 and abs(m.high - self.high) < 100]
        if not near or self.stuck > 0 or self.wild > 3.5:
            return
        moth, pull = near[0], (PULL[0] if self.by_mouse else PULL[1]) * self.eases() * dt     # keys are harder than the mouse, so they get more of it
        to = moth.x - self.x, moth.high - self.high
        for i in (0, 1):                                           # once he goes for this one he doesn't fly past it any more
            if self.tries[i] > 0.75 and self.going[i] * to[i] > 0:
                moth.wanted[i] += dt
        if moth.wanted[0] > AFTER and self.tries[0] > 0:
            self.x += clamp(to[0], -pull, pull)
        if moth.wanted[1] > AFTER and self.tries[1] > 0:
            self.high += clamp(to[1], -pull, pull)

    def eases(self):
        """Whoever tries and still misses most of them gets a little more help."""
        came = sum(self.had.values())
        part = 1 if came < 5 else 1 - sum(self.missed.values()) / came
        if min(self.tries) < -3 or self.wild > 3:                  # but only when he really steers, up and down too
            return 1
        return 1.5 if part < 0.35 else 1.2 if part < 0.55 else 1

    def calls(self):
        """One call runs out into the forest, and whatever it touches answers."""
        if self.wave is not None and self.wave < 4 or self.stuck > 0 or self.asleep:
            return
        self.wave = 0.5
        if self.need:
            self.right_calls += 1
        self.sound("bat")
        self.darkness = self.dark * 0.4
        self.after(0.45, self.dark_again)
        if self.rain:
            self.rain.alpha = 0.9
        for i, ring in enumerate(self.rings if self.flying else [self.lines]):
            self.after(0.05 + i * 0.09, self.lights_up, ring)
        self.bat.pop(1.12)
        near = [moth.way - self.way for moth in self.moths if 0.6 < moth.way - self.way < self.hears(moth)]
        if near:
            self.after(0.06 + 0.07 * min(near), self.sound, "echo")      # from the closest one, and from further away it takes longer

    def lights_up(self, ring):
        """The painting's own lines, first the ones close to him and then the ones far away."""
        ring.alpha = 0.95
        for step in range(8):
            yield 0.06
            ring.alpha = 0.95 - step * 0.13
        ring.alpha = 0

    def moves_hoop(self):
        """The call itself: a thin ring that flies away into the forest and gets smaller."""
        if self.wave is None:
            self.hoop.alpha = 0
            return
        s = 1 / max(0.8, self.wave)
        x, y, r = self.mid_x + 0.65 * self.x * s, self.mid_y + (GROUND - self.high) * s, 20 + 150 * s
        self.hoop.alpha = clamp(1.1 - self.wave / 9, 0, 0.9)
        self.hoop.points = [(x + r * math.cos(a * 0.314), y + r * 0.8 * math.sin(a * 0.314)) for a in range(21)]

    def dark_again(self):
        self.darkness = self.dark
        if self.rain:
            self.rain.alpha = 0.16

    def hears(self, moth):
        """How far away the call still finds this one. Fur swallows the sound."""
        return min(self.reach, 4.4 + 0.5 * self.easy) if moth.what == "furry" else self.reach

    def press(self, key):
        if key == "space":
            self.calls()

    def click(self, x, y, thing):
        self.calls()

    # ---- the moths ----

    def five_come(self, kinds, way, step=0.72):
        """A few in a row, right on the way between the trees."""
        for i, kind in enumerate(kinds):
            x, high = self.path(way + i * step)
            if kind == "furry":                                    # nobody hears them, so they fly wherever they like
                high = high + (92 if high < 130 else -92)
            self.later.append(Thing(kind, way + i * step, x, high))

    def all_by(self, left=0):
        """True when no more than that many still have to come by."""
        return len(self.moths) + len(self.later) <= left

    def moves_moth(self, moth, before, dt):
        d = moth.way - self.way
        if d > (FAR if self.light == "blue" else 9.5):             # in the big swarm there are so many that nobody misses the farthest ones
            return
        if d < 1 and not moth.passed:
            moth.passed = True
            self.meets(moth)
        if d < NEAR or moth.passed == "eaten":
            self.leaves_it(moth)
            self.moths.remove(moth)
            return
        if moth.what == "ears" and moth.lit > 50:
            pass
        elif before is not None and before <= d < self.wave and d < self.hears(moth):
            moth.lit = {"smooth": 3, "furry": 1.2, "ears": 1.6, "tiger": 1.6}[moth.what] + 0.3 * self.easy
            if moth.what == "ears" and d < 7 and moth.high > 60:
                moth.falls = 0.6
        if getattr(moth, "falls", 0) > 0:
            moth.falls -= dt
            moth.high = max(46, moth.high - 260 * dt)
        if moth.what == "tiger":
            self.sees_red(moth)
        if moth.lit > 0:
            moth.lit -= dt
        moth.turn += dt * 11
        s, size = 1 / d, max(6 if moth.lit > 0 else 4, size_of(d))       # one that answers is never only a few pixels
        wings = "shut" if moth.turn % 2 < 0.8 else "open"
        if (size, wings) != moth.size:
            moth.size = size, wings
            self.shows(moth, "%s-%s-%d" % (moth.what, wings, size))
        it = moth.actor
        it.layer = "air" if moth.lit > 0 and d > 1.4 and self.light == "blue" else None       # he sees with his ears, so nothing hides the ones that answer
        it.x = self.mid_x + (moth.x - 0.35 * self.x + 5 * math.sin(moth.turn * 0.7)) * s
        it.y, it.z = self.mid_y + GROUND * s, (moth.high + 22 + 6 * math.sin(moth.turn)) * s         # as high as he is means in the middle of him, not at his feet
        seen = clamp(moth.lit / 0.35, 0, 1) if moth.lit > 0 else 0
        it.alpha = max(seen, 0.55 * clamp((1.9 - d) / 0.6, 0, 1))
        it.shines = (12 + 42 * s) * seen

    def meets(self, moth):
        """It's where he is, so either he has it or it's gone."""
        kind = moth.what
        self.had[kind] = self.had.get(kind, 0) + 1
        flies = max(self.tries) > 0 and self.wild < 3.5
        steers = flies and not self.by_mouse and min(self.tries) > -3          # only left and right all the time isn't flying to them
        wide = WIDE[steers] + (5 * self.easy + 16 * (self.eases() - 1) if flies else -20 if self.wild > 3.5 else 0)
        if self.stuck <= 0 and abs(moth.x - self.x) < wide and abs(moth.high - self.high) < wide * 0.86:
            moth.passed = "eaten"
            self.misses = 0
            self.eats(kind)
        else:
            self.misses += kind != "tiger"
            self.missed[kind] = self.missed.get(kind, 0) + 1
            if self.light == "blue" and (kind == "smooth" or moth.lit > 0 and kind != "tiger"):       # in the big swarm nobody can get all of them
                self.in_a_row = 0

    def by_him(self, over):
        """A place for words over the bat, or next to him when he's right under the line on top."""
        x, y = self.bat.x, self.bat.y - self.high
        return (x, y - over) if y - over > 104 else (x + (-100 if x > 320 else 100), max(104, y))

    def eats(self, kind):
        spot = self.bat.x, self.bat.y - self.high - 14
        before = self.score
        self.score = max(0, self.score + WORTH[kind])
        if kind == "tiger":
            self.in_a_row = 0
            self.sound("wrong")
            self.bat.flash("#7fd060")
            self.float("Yuck -1" if before else "Yuck", self.by_him(62))
            if self.light == "blue" and not self.ate_red and not self.owls:          # in the big swarm it's on top the whole time
                self.ate_red = True
                self.news("A red moth takes 1 point away", 2.4)
            return
        self.caught += 1
        if self.light == "gold" and self.time - self.last_bite > 0.55:       # in the big swarm a row is over when he hasn't had one for a moment
            self.in_a_row = 0
        self.last_bite = self.time
        self.in_a_row += 1
        if self.in_a_row % 5 == 0 and self.clock:                                 # five without missing one, that's a whole line
            self.score += 5
            self.float("%d in a row  +5" % self.in_a_row if self.light == "blue" else "+5", (spot[0], spot[1] - 26), "good")
            self.burst("stars", spot, 8)
        self.sound("moth")
        self.burst("sparks", spot, 4)
        if WORTH[kind] > 1 and self.light == "blue":
            self.float("+%d" % WORTH[kind], (spot[0] + 34, spot[1] - 8), "good")
        self.bat.pop(1.15)
        self.tells()

    def tells(self):
        red = self.light == "gold" and self.lives_here["tiger"] and not self.free
        self.job(self.tells_what, ("Red ones take 1 point away" if red else "5 in a row are 5 extra points") if self.clock else None)

    def sees_red(self, moth):
        """The first red one that lights up comes with a warning, while there's still time to fly around it."""
        if not self.told_red and self.light == "blue" and not self.owls and moth.lit > 0 and moth.way - self.way < 7:
            self.told_red = True
            self.news("Red moths taste bad. Fly around them!", 2.6)

    # ---- the owl, the fallen trunks and the lantern ----

    def owl_comes(self):
        owl = Thing("owl", self.way + FAR, self.x * 0.5, 150)
        owl.took = 0
        owl.side = 1 if self.high < 190 else -1                    # he comes from above, or the bat would hide him
        self.owls.append(owl)
        self.sound("flock")
        self.news("The owl! Get out of his way!", 2)

    def moves_owl(self, owl, dt):
        """As long as there are only two eyes he follows the bat. Once he spreads his wings he can't turn any more."""
        owl.way -= (self.speed * 0.35 + (1.6 if owl.passed else 0)) * dt       # once he's past he's gone fast, or he hides the bat and what it cost
        d = owl.way - self.way
        if d < 0.55:
            self.leaves_it(owl)
            self.owls.remove(owl)
            if owl.took:
                self.float("Owl -%d" % owl.took, self.by_him(66))
            return
        far = d > WINGS
        if far:
            owl.x += clamp(self.x - owl.x, -1, 1) * 260 * dt
            owl.high += clamp(self.high - owl.high, -1, 1) * 200 * dt
        if d < 1 and not owl.passed:
            owl.passed = True
            if abs(owl.x - self.x) < 78 and abs(owl.high - self.high) < 62:
                owl.took = self.owl_has_him()
            else:
                self.sound("crate")
                self.burst("dust", (self.mid_x + (owl.x - 0.35 * self.x), self.mid_y + GROUND - owl.high), 8)
                self.float("bonk", (self.mid_x + (owl.x - 0.35 * self.x), self.mid_y + GROUND - 75 - owl.high))
        if d > FAR:
            return
        s, size = 1 / d, max(4, size_of(d))
        if (size, far) != owl.size:
            if not far and owl.size and owl.size[1]:
                self.sound("wings")
            owl.size = size, far
            self.shows(owl, "owl_eyes" if far else "owl-%d" % size)
            owl.actor.layer = "air" if far else None               # his eyes shine through between the trees
            if far:
                owl.actor.pop(2)
        it = owl.actor
        it.x, it.y, it.z = self.mid_x + (owl.x - 0.35 * self.x) * s, self.mid_y + GROUND * s, (owl.high - 24) * s
        it.z += owl.side * 74 * clamp((d - 1.2) / 3.5, 0, 1)
        it.alpha = clamp((d - 0.55) / 0.3, 0, 1) if d < 0.9 else 1
        it.shines = 50 if far else 60 * s + 30

    def owl_again(self):
        """The second one over the light only comes when he got away from the first."""
        if not self.by_owl:
            self.owl_comes()

    def owl_has_him(self):
        """The last three he ate fly out of his cheeks again. Says how many points that were."""
        self.by_owl = True
        lost = min(3, self.caught)
        self.caught -= lost
        taken = min(lost, self.score)
        self.score -= taken
        self.in_a_row = 0
        self.sound("wings")
        self.shake(9, 0.4)
        self.freeze(0.1)
        self.run(self.tumbles())
        spot = self.bat.x, self.bat.y - self.high
        self.burst("dust", spot, 10)
        self.news("The owl got you and took %d point%s" % (taken, "" if taken == 1 else "s") if taken else "The owl got you", 2)
        for i in range(lost):
            moth = Actor("smooth-open-10", spot[0], spot[1] + 14, z=14, shadow=False, layer="air")
            self.run(self.gets_away(moth, (i - 1) * 90))
        self.tells()
        return taken

    def gets_away(self, moth, x):
        yield moth.glide(moth.x + x, moth.y - 120, 0.7)
        moth.remove()

    def tumbles(self):
        self.stuck = 0.6
        for i in range(12):
            self.bat.angle += 30
            yield 0.05
        self.bat.angle = 0

    def lantern_comes(self, kinds, way):
        """An old lantern at the way. Moths fly around the light, so nobody has to call, but the owl knows that too."""
        x = clamp(self.path(way)[0], -170, 170)
        self.lanterns.append(Thing("lantern", way, x))
        for i, kind in enumerate(kinds):
            turn = i * 1.257
            moth = Thing(kind, way - 0.5 + i * 0.3, x + 52 * math.cos(turn), 78 + 40 * math.sin(turn))
            moth.lit = 99
            self.later.append(moth)

    def moves_lantern(self, lamp):
        d = lamp.way - self.way
        if d > FAR:
            return
        if d < NEAR:
            self.leaves_it(lamp)
            self.lanterns.remove(lamp)
            return
        s, size = 1 / d, max(4, size_of(d))
        if size != lamp.size:
            lamp.size = size
            self.shows(lamp, "lantern-%d" % size)
        it = lamp.actor
        it.x, it.y = self.mid_x + (lamp.x - 0.35 * self.x) * s, self.mid_y + GROUND * s
        it.alpha = clamp((d - NEAR) / 0.3, 0, 1) if d < 0.92 else 1
        it.shines = 30 + 130 * s
        if d < 3.2 and not lamp.passed:
            lamp.passed = True
            self.owl_comes()

    def log_comes(self, way, high):
        """It hangs between two big trunks, or it would float in the air."""
        x = self.path(way)[0] * 0.5
        self.logs.append(Thing("log", way, x, high))
        for side in (-1, 1):
            trunk = Thing(random.choice(TRUNKS), way - 0.03, x + side * 285)
            trunk.flip, trunk.low = side < 0, True
            self.trees.append(trunk)

    def moves_log(self, log, before, dt):
        """A trunk that fell across the way. He goes over it or under it."""
        d = log.way - self.way
        if d > FAR:
            return
        if d < NEAR:
            self.leaves_it(log)
            self.logs.remove(log)
            return
        if d < 7 and not self.saw_log:
            self.saw_log = True
            self.news("A fallen tree! Fly over it or under it", 2.4)
        if d < 1 and not log.passed:
            log.passed = True
            if self.stuck <= 0 and abs(log.high - self.high) < 34:
                self.hits(log)
        if log.lit > 0:
            log.lit -= dt
        if before is not None and before <= d < self.wave:
            log.lit = 0.5
        size, look = size_of(d), "call" if log.lit > 0 else "blue"
        if (size, look) != log.size:
            log.size = size, look
            self.shows(log, "log-%d-%s" % (size, look))
        s, it = 1 / d, log.actor
        it.x, it.y, it.z = self.mid_x + (log.x - 0.35 * self.x) * s, self.mid_y + GROUND * s, (log.high - 3) * s
        it.alpha = clamp((d - NEAR) / 0.3, 0, 1) if d < 0.92 else clamp((FAR - d) / 1.5, 0, 1)

    tells_what = "Space lights up the moths. Catch them!"

    # ---- the story ----

    def play(self):
        yield from self.wakes_up()
        self.clock = 99
        for number, night in enumerate(NIGHTS):
            yield from self.night(number, night)
            yield from self.morning(number)
        yield from self.river()
        yield from self.stadium()

    def wakes_up(self):
        """He calls, lets go, and the whole world turns over."""
        self.job("Press Space to call")
        self.tip.show("space", "Call")
        yield self.until(lambda: self.wave is not None, 12)
        self.tip.show()
        if self.wave is None:
            self.calls()
        five = [Actor("smooth-open-%d" % (7 + i % 3), 200 + i * 60, 120 + (i * 37) % 50, shadow=False, alpha=0, shines=20) for i in range(5)]
        for moth in five:
            yield 0.1
            moth.alpha = 1
            self.sound("echo")
        self.job("Bats see with their ears!")
        yield 1.4
        self.sound("whoosh")
        self.bat.turn(0, 0.35)
        for moth in five:
            moth.glide(moth.x, 270 - moth.y, 0.45)
        for step in range(28):                                     # it comes close while it turns, that's him letting go and diving
            k = (step + 1) / 28
            k = k * k * (3 - 2 * k)
            for place in self.places:
                place.angle, place.scale = 180 * (1 - k), 1 + 1.25 * math.sin(math.pi * k)
            yield
        for moth in five:
            moth.remove()
        self.places = [place for place in self.places if place not in (self.whole, self.lines)]
        self.lines.remove()
        self.run(self.goes_dark(self.whole))
        self.flying, self.x, self.high, self.wanted = True, 0, 120, 2.6
        self.next_tree, self.next_fern, self.next_near, self.curve_from = self.way + 3, self.way + 1, self.way + 13, self.way + 9
        self.five_come(["smooth"] * 5, self.way + 5)
        self.five_come(["smooth"] * 5, self.way + 13)
        for moth in self.later[:5]:
            moth.lit = 3
        self.tells()
        # the first five are lit already. In front of the next five he waits in the air until he has called
        second = self.way + 13
        yield self.until(lambda: second - self.way < 4.5, 8)
        self.wanted, called = 0.25, self.right_calls
        # whoever calls all the time hears them before the sign comes, and that's just as good
        yield self.until(lambda: self.right_calls > called or [m for m in self.moths if m.way >= second and m.lit > 0], 9)
        self.wanted = 2.6
        yield self.until(self.all_by, 12)

    def slower(self):
        return 1 - 0.06 * self.easy

    def goes_dark(self, place):
        """The big trees from the beginning come closer and closer, he flies in between them, and behind them is the real forest."""
        for step in range(30):
            k = (step + 1) / 30
            place.scale, place.alpha = 1 + 1.1 * k * k, clamp(1.35 - 1.35 * k, 0, 1)
            yield
        place.remove()

    def time_up(self):
        """Whoever is slow still gets to see the stadium."""
        self.clock = None

    def night(self, number, night):
        self.reach = night["reach"]
        kinds = shuffled([kind for kind in MOTHS for _ in range(self.lives_here[kind])])
        self.nights.append(dict(self.lives_here))
        self.missed, self.had = {}, {}
        self.wanted = night["speed"] * self.slower()
        self.bend, self.curve_from = 3.2 / night["speed"], self.way
        self.swing = (0.7, 0.9, 1)[number]
        self.next_near = self.way + 6
        self.news("%s%s" % (night["name"], ("", ", and it's foggy", ", and it rains")[number]), 2.2)
        if number:                                                 # what's different about the ones there are more and more of
            self.after(2.3, self.news, (None, "Orange moths light up close to you",
                                        "Blue moths drop. Fly down!")[number], 3.6)
        self.dark = (0.68, 0.5, 0.72)[number]
        if number == 1:
            self.golden.picture = "woods_fog"
        else:
            self.run(self.fades(self.golden, 0, 0.8))
        self.dark_again()
        if number == 2:
            self.rain = Actor("rain", 320, 300, layer="air", shadow=False, alpha=0.16)
        for tree in self.trees:
            self.stands_clear(tree)
        way = self.way + 7
        fives = 0
        while kinds:
            if number and fives in (1, 4):
                self.lantern_comes(kinds[:5], way + 1.4)
            else:
                self.five_come(kinds[:5], way)
            kinds = kinds[5:]
            if number == 2 and fives % 2 == 1:
                high = self.path(way + 5)[1]
                self.log_comes(way + 5, high + (82 if high < 140 else -82))
            way += 4 * 0.72 + night["gap"]
            fives += 1
        yield self.until(self.all_by, 40)

    def stands_clear(self, tree):
        x, high = self.path(tree.way)
        if abs(tree.x - x) < 90:
            tree.x = x + (100 if tree.x > x else -100)

    def babies(self):
        """The ones he missed have babies of their own kind until it's thirty again. That's all that happens here."""
        much = {}
        for kind in MOTHS:                                         # one half more on both sides, because somebody always hides so well that he never even comes by
            had = self.had.get(kind, 0)
            much[kind] = had * ((self.missed.get(kind, 0) + 0.5) / (had + 0.5)) ** 2
        much["tiger"] = min(much["tiger"], 0.2 * sum([much[kind] for kind in MOTHS[:3]]))
        whole = sum(much.values()) or 1
        now = {kind: int(much[kind] * 30 / whole) for kind in MOTHS}
        rest = sorted(MOTHS, key=lambda kind: now[kind] - much[kind] * 30 / whole)
        for kind in rest[:30 - sum(now.values())]:
            now[kind] += 1
        return now

    def morning(self, number):
        """The sun comes up, he hangs there and sleeps, and the ones he missed come out. Hearts, and then it's thirty again."""
        self.wanted, self.flying, self.wave, self.asleep = 0, False, None, True
        self.dark, self.darkness = 0, 0
        for thing in self.trees + self.logs + self.owls + self.lanterns:
            self.leaves_it(thing)
        self.trees, self.logs, self.owls, self.lanterns = [], [], [], []
        if self.rain:
            self.rain.alpha = 0
        self.golden.picture = "woods_dawn"
        self.run(self.fades(self.golden, 1, 0.4))
        self.x, self.high = 0, 150
        self.bat.picture, self.bat.angle, self.bat.x, self.bat.y, self.bat.z = "bat_hang", 0, 320, 132, 0
        self.job("The ones you missed have babies")
        self.sound("blackbird")
        old = [kind for kind in MOTHS for _ in range(self.missed.get(kind, 0))][:30]
        self.ate.append({kind: self.had.get(kind, 0) - self.missed.get(kind, 0) for kind in MOTHS})
        self.lives_here = self.babies()
        seats = self.seats(172)
        self.swarm = [None] * 30
        for i, kind in zip(shuffled(list(range(30))), old):
            self.sits(i, kind, seats[i], seats[i][0] + random.uniform(-90, 90), -30, 0.5)
        yield 0.75
        yield from self.fills_up(self.lives_here, seats)
        yield 0.8
        for moth in self.swarm:
            if moth:
                moth.glide(moth.x + random.uniform(-120, 120), -40, 0.45)
        self.sound("flock")
        yield 0.4
        for moth in self.swarm:
            if moth:
                moth.remove()
        self.swarm = []
        self.flying, self.asleep = True, False
        self.next_tree = self.next_fern = self.way + 2

    def seats(self, top):
        """Thirty places in three rows, the same ones in every morning and at the very end."""
        return [(320 + (i % 10 - 4.5) * 56 + (i // 10 % 2) * 14 - 7, top + i // 10 * 46) for i in range(30)]

    def river(self):
        """Every moth in the forest flies to the light over the field, exactly the kinds he left over, and he's in the middle of them."""
        self.nights.append(dict(self.lives_here))
        self.reach, self.light = 11, "gold"
        if self.rain:
            self.rain.remove()
            self.rain = None
        self.dark, self.darkness = 0.12, 0.12
        self.golden.picture = "woods_gold"
        self.run(self.fades(self.golden, 1, 3))
        self.tells_what = "They all fly to the light. Eat!"
        self.tells()
        self.wanted = 5 * self.slower()
        self.bend, self.curve_from, self.next_near = 0.62, self.way, self.way + 8
        self.swing = 0.9
        for tree in self.trees:
            self.stands_clear(tree)
        # two bands that wind around each other, and he follows one of them or jumps over to the other
        kinds = [kind for _ in range(8) for kind in shuffled([kind for kind in MOTHS for _ in range(self.lives_here[kind])])]
        way = self.way + 6
        for i, kind in enumerate(kinds):
            x, high = self.path(way)
            turn = way * 0.55 + (i % 2) * math.pi
            moth = Thing(kind, way, x + 78 * math.cos(turn), clamp(high + 48 * math.sin(turn), 50, 240))
            moth.lit = 99
            self.later.append(moth)
            way += 0.33
        self.by_owl = False
        self.after(5, self.owl_comes)
        self.after(10, self.owl_again)
        self.after(1, self.sound, "far_crowd")                      # the people in the stadium, and he gets closer to them
        self.after(10, self.sound, "near_crowd")
        yield self.until(lambda: self.all_by(150), 20)
        self.wanted = 6 * self.slower()
        yield self.until(lambda: self.all_by(12), 20)

    def fades(self, place, to, seconds):
        """A back that slowly comes in or goes away."""
        was = place.alpha
        for i in range(12):
            place.alpha = was + (to - was) * (i + 1) / 12
            yield seconds / 12

    def stadium(self):
        """Out of the forest and over the field, along the last moths and right through the goal post."""
        self.clock = None
        self.sound("whoosh")
        field = Actor("field", 320, 150, layer="floor", shadow=False, joint="middle", alpha=0)
        self.flying, self.free = False, True                       # no new trees any more
        self.places.append(field)
        for step in range(24):
            field.alpha, self.aside = min(1, (step + 1) / 18), 66 * (step + 1) / 24
            yield
        for place in (self.sky, self.golden):
            place.alpha = 0
        for thing in self.trees + self.owls:
            self.leaves_it(thing)
        self.trees, self.owls = [], []
        self.sound("near_crowd")
        self.dark, self.darkness = 0, 0
        self.wanted = 3.4
        self.tells_what = "Fly through the goal post!"
        self.tells()
        self.post = Thing("goal", self.way + 13.5, 0)
        for moth in self.moths[:]:
            self.leaves_it(moth)
        # the last ones fly to the light too, in one long line that goes right between the two poles
        kinds = shuffled([kind for kind in MOTHS for _ in range(self.lives_here[kind])])[:18]
        self.moths, self.later = [], []
        for i, kind in enumerate(kinds):
            k = i / 17
            moth = Thing(kind, self.way + 4 + i * 0.52, 190 * math.sin(k * 5.2) * (1 - k), 196 + 50 * math.sin(k * 6 + 1) * (1 - k))
            moth.lit = 99
            self.later.append(moth)
        yield self.until(lambda: self.post.passed, 9)
        self.free, self.asleep = False, True
        self.job("It's good!" if self.good_kick else "Off the post!")
        self.run(self.flies_away())
        if self.good_kick:
            self.sound("whistle_long")
            self.banner("It's good!", seconds=1.6)
            self.sound("cheer_stadium")
            for x in (120, 320, 520):
                self.burst("confetti", (x, 120), 16)
            self.shake(5)
        yield 1.9
        yield from self.shows_the_nights()

    def moves_post(self, post):
        """The goal post at the end of the field. He fits through when he's over the bar and between the poles."""
        d = post.way - self.way
        if d > FAR or not post.passed and d < NEAR:
            return
        if d < 1 and not post.passed:
            post.passed = True
            self.good_kick = abs(self.x) < 66 and self.high > 124
            if not self.good_kick:
                self.sound("backboard")
                self.shake(6)
                self.burst("stars", (self.bat.x, self.bat.y - self.high), 5)
                self.float("doink", (self.bat.x, self.bat.y - self.high - 30))
        if d < NEAR:
            self.leaves_it(post)
            self.post = None
            return
        s, size = 1 / d, max(2, size_of(d))
        if size != post.size:
            post.size = size
            self.shows(post, "goal-%d" % size)
        it = post.actor
        it.x, it.y = self.mid_x - 0.35 * self.x * s, self.mid_y + GROUND * s
        it.alpha = clamp((d - NEAR) / 0.3, 0, 1) if d < 0.92 else clamp((FAR - d) / 1.5, 0, 1)

    def flies_away(self):
        """He gets smaller and smaller over the field, until he's one dot in the light."""
        x, y = self.bat.x, self.bat.y - self.bat.z
        for step in range(34):
            k = (step + 1) / 34
            self.bat.angle *= 0.8
            self.bat.picture = "bat-%s-%d" % ("up" if step // 3 % 2 else "down", 13 - int(k * 9))
            self.bat.x, self.bat.y, self.bat.z = x + (392 - x) * k, y + (108 - y) * k - 50 * math.sin(k * 3.14), 0
            yield 0.05
        self.bat.alpha = 0

    def shows_the_nights(self):
        """All thirty of them in the light over the field, one night after the other. He comes and eats, the rest have babies, and
        everybody sees the white ones turn into orange ones. Nobody planned that, he did it by eating."""
        self.dark, self.darkness = 0.3, 0.3
        self.glow.shines, self.bat.layer = 0, "screen"             # the field gets darker, and he and the moths stay bright
        names = "First night", "Second night", "Third night", "Tonight"
        kinds = shuffled([kind for kind in MOTHS for _ in range(self.nights[0].get(kind, 0))])
        seats = self.seats(102)
        self.swarm = [None] * 30
        easy, hard = Words("", 200, 262, 2, "#fff3d8", plate=True), Words("", 440, 262, 2, "#ffb04a", plate=True)
        self.job(names[0], "these moths lived in the forest")
        self.sound("flock")
        for i, kind in enumerate(kinds[:30]):
            self.sits(i, kind, seats[i], -30 if i % 10 < 5 else 670, seats[i][1], 0.7)       # from the sides, so nobody flies over the numbers
            if i % 3 == 2:
                yield 0.03
        self.counts_them(easy, hard)
        yield 1.5
        for night in range(3):
            yield from self.eats_again(self.ate[night])
            yield from self.fills_up(self.nights[night + 1], seats)
            self.job(names[night + 1], "these moths %s in the forest" % ("lived" if night < 2 else "live"))
            self.counts_them(easy, hard)
            yield 0.55
        self.job("Tonight", "the ones you missed had all the babies")
        self.cheer([moth for moth in self.swarm if moth])
        yield 2.4
        first, now = self.nights[0].get("smooth", 0), self.nights[-1].get("smooth", 0)
        told = "In the first night %d of 30 were easy to catch. Tonight it's %d." % (first, now)
        if now > first - 3:
            told = "%d of 30 moths were easy to catch in the first night, and tonight it's still %d." % (first, now)
        self.finish("You caught %d moths" % self.caught, told, "Whoever isn't eaten has the babies. That's evolution.")

    def sits(self, i, kind, seat, x, y, seconds):
        """One more moth in the light. It flies to its place and stays there."""
        moth = Actor("%s-open-12" % kind, x, y, shadow=False, hovers=4, layer="screen", kind=kind, beat=random.random() * 2)
        moth.glide(seat[0], seat[1], seconds)
        self.swarm[i] = moth

    def flutters(self, dt):
        for moth in self.swarm:
            if moth:
                moth.beat += dt * 9
                moth.picture = "%s-%s-12" % (moth.kind, "shut" if moth.beat % 2 < 0.8 else "open")

    def counts_them(self, easy, hard):
        many = len([moth for moth in self.swarm if moth and moth.kind == "smooth"])
        easy.text, hard.text = "%d easy to catch" % many, "%d hard to catch" % (len([moth for moth in self.swarm if moth]) - many)
        easy.pop(1.2)
        hard.pop(1.2)

    def eats_again(self, ate):
        """He flies once through all of them, and as many as he caught in that night are gone."""
        left = dict(ate)
        gone = []
        for i in shuffled(list(range(30))):
            moth = self.swarm[i]
            if moth and left.get(moth.kind, 0) > 0:
                left[moth.kind] -= 1
                gone.append(i)
        self.bat.alpha, self.bat.angle = 1, 0
        self.sound("wings")
        for step in range(26):
            k = (step + 1) / 26
            self.bat.x, self.bat.y, self.bat.z = -70 + 780 * k, 184 + 50 * math.sin(k * 15), 0
            self.bat.picture = "bat_up" if step // 3 % 2 else "bat_down"
            for i in gone[:]:
                moth = self.swarm[i]
                if moth.x < self.bat.x:
                    gone.remove(i)
                    self.swarm[i] = None
                    self.burst("sparks", moth, 3)
                    moth.remove()
            yield 0.03
        self.bat.alpha = 0

    def fills_up(self, night, seats):
        """The ones that are left have babies of their own kind, until it's thirty again."""
        here = [moth for moth in self.swarm if moth]
        for moth in here[::3]:
            self.burst("hearts", moth, 1)
        for moth in here:
            moth.hop(8)
        yield 0.3
        wanted = dict(night)
        for i, moth in enumerate(self.swarm):
            if moth and wanted.get(moth.kind, 0) > 0:
                wanted[moth.kind] -= 1
            elif moth:                                             # there were more of them than there are now, so one flies away
                self.swarm[i] = None
                self.run(self.gets_away(moth, random.uniform(-200, 200)))
        new = shuffled([kind for kind in MOTHS for _ in range(max(0, wanted.get(kind, 0)))])
        for n, i in enumerate([i for i in range(30) if self.swarm[i] is None][:len(new)]):
            mothers = [moth for moth in here if moth.kind == new[n] and not moth.gone] or [None]
            mother = random.choice(mothers)
            self.sits(i, new[n], seats[i], mother.x if mother else seats[i][0], mother.y if mother else -30, 0.3)
            if n % 2 == 1:
                yield 0.03
        yield 0.3

    def demo(self):
        """He calls, lets go, and flies after the moths that answer."""
        self.run(self.wakes_up())
        yield 1
        yield self.tap("space")
        yield self.until(lambda: self.flying, 5)
        for turn in range(60):
            ahead = [moth for moth in self.moths if not moth.passed]
            if not ahead:
                yield 0.1
                continue
            if turn % 12 == 5:
                yield self.tap("space")
            across, up = ahead[0].x - self.x, ahead[0].high - self.high
            if abs(across) > 26 or abs(up) > 26:
                yield self.hold(("right" if across > 0 else "left") if abs(across) > abs(up) else ("up" if up > 0 else "down"), 0.1)
            else:
                yield 0.1
