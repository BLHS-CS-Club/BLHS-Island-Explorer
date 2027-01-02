"""The big race at Fort Steilacoom after a night of rain. Thor slides down the hills on his belly, and when he lets go on the way up he flies."""
import math
import random

from minigame import Actor, Box, Game, KeyPlate, Words, clamp, people, pictures
from runners import OTHERS, OURS, THEIRS, Runner, ordinal

BASE = 268                                             # where the valleys are on the screen
SWAY, GRAB = 74, 44                    # how far up and down the tents fly, and how close he has to get to one
FLOP = 3                               # so many run past him when he goes down on his belly at the wrong moment
MOUNDS = {"1": (440, 60), "2": (560, 96), "3": (680, 132), "4": (520, 120)}     # how long and how high the hills are, like in mudday.py
RAMP = 245                                             # so much is left of the last one
FALL, AIR, HEAVY, DIVE = 560, 380, 1500, 3400          # how hard he's pulled down: running, flying, sliding, and when he dives out of the air
RUN, NEED, STEEP = 130, 140, 0.10                      # as slow as he gets, and how fast and how steep it has to be to take off
MANY = 280
FOOD = ["taco", "pizza", "burger", "lemonade"]
EVERYBODY = OTHERS + OURS + THEIRS + ["gus"]
people("boy-letterman grandmother girl-curls boy-teal-hat sister")
pictures("thor_mud.png", 92, 58, ["belly_%d_%d" % (d, i) for d in range(4) for i in range(4)], whole=True)
pictures("thor_up.png", 68, 84, ["up_%d_%d" % (d, i) for d in range(4) for i in range(6)], whole=True)
pictures("mud_bits.png", 16, 16, ["mud_bit_%d" % n for n in range(6)], whole=True)
pictures("lamp_warm.png", 240, 190, "lamp_warm", whole=True)
pictures("sun_air.png", 560, 420, "sun_air", whole=True)
pictures("mudmen.png", 64, 72, ["%s_%s" % (look, who) for look in ("mud_front", "mud_side") for who in OURS + ["gus"] + THEIRS + OTHERS], whole=True)


class Mud(Game):
    title = "Mud Day"
    how = "Hold Space to slide down, and let go on the way up to fly. You start last out of 280. Get into the first 130."
    controls = [("space", "slide"), ("mouse", "click to slide")]
    goals = ("Finish in the first 130", "Finish in the top 80", "Finish in the top 30")
    backs = [("wet_woods", -42, 0.12), ("wet_night", -42, 0.12), ("gray_woods", -42, 0.12), ("gold_woods", -42, 0.12), ("wet_flash", -42, 0.12)]
    bounds = (0, 0, 200000, 300)
    darkness = 0.34
    school = "79 schools came to Fort Steilacoom in 2024, with tents, grills and food trucks."
    sounds_like = "field"

    def start(self):
        for back in ("wet_night", "gray_woods", "gold_woods", "wet_flash"):
            self.fade(back, 0, 0.01)
        self.part = "rain"                             # rain, tent, edge, wave, home, done
        self.hills, self.floors, self.end, self.first = [], [], 0, 0
        self.stuff, self.people, self.spare, self.tents, self.puddles, self.chain, self.snacks, self.eats = [], [], [], [], [], [], [], None
        self.rise = 0                                  # how much higher we look when he's up in the air
        self.look = "wet_"
        for name in "2321":
            self.add(name)
        self.thor = Actor("thor", self.hills[0][1] / 2 - 6, BASE + 14, face="east", shadow=False, shines=78)
        self.shade = Actor("mud_shade", -500, BASE + 4, shadow=False, joint="middle")
        self.y, self.vx, self.vy, self.flies = self.ground(self.thor.x), 0, 0, False
        self.waits, self.slides, self.let_go, self.smooth, self.over_them = True, False, -9, 0, 0
        self.flopped, self.passed, self.due, self.dirt, self.steps, self.next, self.lean, self.turns, self.held_for, self.swing, self.ran = -9, 0, 300, 0, 0, 0, 0, 0, 0, 0, 0
        self.pressed, self.exact, self.last, self.goes, self.way, self.sun, self.flight = -9, False, None, 0, [], None, 0
        self.camera = self.thor.x - 190
        self.plate = Words(ordinal(MANY), 0, 0, 2, plate=True)
        self.news, self.news_till, self.news_low = Words("", 0, 0, 2, plate=True, layer="screen", alpha=0), -9, False
        self.tip = KeyPlate("space", "Hold")
        self.flown, self.wrong, self.hand = -3 * self.lost_rounds, 0, "space"       # how often he flew without the key telling him
        self.splats, self.diving, self.tapped = 0, False, -9
        self.drops = [Box(random.randint(-20, 660), random.randint(0, 300), 1, 15, "#bcdcec", alpha=0.5, angle=14, layer="screen") for i in range(34)]
        for i in range(8):
            self.somebody(self.thor.x + 48 + i * 31 + random.randint(-7, 7), random.uniform(60, 84))
        self.middle = [Actor("mid_storm", 0, -300, layer="floor", shadow=False) for i in range(2)]
        self.close = [Actor("near_fir_%d" % (1 + i % 2), -400, BASE + 60, layer="air", shadow=False, far=300 + i * 560, down=60) for i in range(4)]
        self.place_him(False, 1)
        self.place_all(0)

    # ---- the hills

    def add(self, name):
        if name == "flat":
            w, h, long = 1500, 0, 1500
        elif name == "ramp":
            (long, h), w = MOUNDS["3"], RAMP
        else:
            (w, h), long = MOUNDS[name], MOUNDS[name][0]
        self.hills.append((self.end, w, h, long))
        wide = w + 14 if name == "ramp" else w
        self.floors.append(self.set(self.look + name, self.end + wide // 2, BASE + 60, -(100 if name == "flat" else 60), layer="floor"))
        if self.look == "sunny_" and not self.sun:
            self.floors[-1].tint = "#8496b8"           # the sun isn't out yet
        self.end += w

    def hill_at(self, x):
        for i in range(self.first, len(self.hills)):
            if x < self.hills[i][0] + self.hills[i][1]:
                break
        return self.hills[i]

    def ground(self, x):
        x0, w, h, long = self.hill_at(x)
        return BASE - h * (1 - math.cos(2 * math.pi * (x - x0) / long)) / 2

    def slope(self, x):
        """How steep it is. More than 0 goes down."""
        x0, w, h, long = self.hill_at(x)
        return -h * math.pi / long * math.sin(2 * math.pi * (x - x0) / long)

    def set(self, picture, x, at, y=BASE, **more):
        """Puts something into the hills. at is how far down the screen its feet are, and y only says what it's in front of."""
        one = Actor(picture, x, y, at=at, shadow=False, **more)
        one.z = y - at - self.rise
        self.stuff.append(one)
        return one

    def lamp(self, x, at, wide=1, shines=105):
        """The warm air around a lamp."""
        return self.set("lamp_warm", x, at, BASE + 30, layer="air", scale=wide, joint="middle", shines=shines)

    def tent(self, x, at=BASE - 3, y=BASE - 2, look=None):
        one = self.set(look or "lit_tent_%d" % random.randint(1, 3), x, at, y, hit=-9)
        self.tents.append(one)
        one.glow = self.lamp(x, at - 44)
        return one

    def grow(self):
        """The next hills. Later they're higher, and things stand in the valleys."""
        while self.end < self.camera + 1700 and self.last is None:
            valley, t = self.end, self.time
            if self.part == "wave":
                if self.time - self.goes > 14:
                    self.last = self.end + RAMP
                    self.add("ramp")
                    self.add("flat")
                    self.camp_at_the_end()
                    return
                self.add("2")
                for i in range(2):
                    self.somebody(self.end - 262 + i * 36, 0, "stand", worth=1)
                if random.random() < 0.5:
                    self.somebody(valley + random.randint(-30, 30), random.uniform(66, 90))
                continue
            if self.look == "sunny_":
                self.add("2")
                continue
            self.add(random.choice("1232") if t < 22 else random.choice("2343"))
            if t > 40:
                self.puddles.append(self.set("wet_puddle", valley, BASE + 16, BASE + 2, layer="floor"))
            if t > 12 and (random.random() < 0.7 if t < 48 else random.random() < 0.35):
                self.tent(valley, y=BASE - 4)
                if random.random() < 0.55:
                    x = valley + random.choice((-112, 112))
                    self.set("lit_truck_%d" % random.randint(1, 2), x, BASE - 14, BASE - 6)
                    self.lamp(x, BASE - 56)
                    self.snacks.append(self.set(random.choice(FOOD), x - 34, BASE - 36, BASE - 4, hovers=3))

    def tidy(self):
        left = self.camera - 420
        while self.hills[self.first][0] + self.hills[self.first][1] < left:
            self.first += 1
        for row in (self.stuff, self.tents, self.puddles, self.floors, self.snacks):
            for one in row[:3]:
                if one.x < left - (700 if row is self.floors or one in self.floors else 0):
                    row.remove(one)
                    if row is self.stuff:
                        one.remove()

    # ---- how it goes

    def play(self):
        for back in ("wet_night", "gray_woods", "gold_woods", "wet_flash"):
            self.fade(back, 0, 0.01)
        self.call("Hold Space to slide down")
        self.run(self.storm())
        yield self.until(lambda: not self.waits, 9)
        self.waits = False
        self.vx = max(self.vx, 150)
        yield self.until(lambda: self.slope(self.thor.x) < -0.2 and not self.flies)
        if self.wants():
            self.call("Let go now!")
            self.slow(2.5, speed=0.12)
            yield self.until(lambda: not self.wants(), 0.5)
        self.call("Hold going down, let go going up")
        yield self.until(lambda: self.time > 4 and self.flies and self.shade.picture == "mud_shine", 14)
        if self.flies and not self.wants():            # the third thing to know: his shadow lights up where it's good to come down
            self.call("Hold it now and drop down there")
            self.slow(2, speed=0.15)
            yield self.until(lambda: self.wants() or not self.flies, 0.4)
            self.call("Hold going down, let go going up")
        yield self.until(lambda: self.time > 29 and not self.flies)
        yield from self.copycat()
        self.fade("wet_night", 1, 3)
        self.darkness = 0.46
        self.call("Hold in the water, let go going up")
        yield self.until(lambda: self.time > 74)
        yield from self.take_a_tent()
        yield from self.at_the_edge()
        yield self.until(lambda: self.part == "home")
        self.can_still_pass(5)
        self.call()
        yield self.until(lambda: self.part == "done")
        yield from self.came_in()

    def tell(self, text, bad=False):
        """Words about him. They stay next to him, because the hill is gone before you've read what lies on it."""
        self.news.text, self.news.color, self.news_low = text, "#ffb3a6" if bad else "#fff3b8", bad
        self.news_till = self.time + 1 + 0.2 * len(text.split())
        self.news.pop(1.15 if bad else 1.05)

    def put_news(self):
        """The good ones stand next to his number, the bad ones down in the dark hill."""
        here, half = self.plate.x - self.camera, 8 + 4.6 * len(self.news.text)
        beside = here + 42 + half
        self.news.x = clamp(here if self.news_low else beside, half + 6, 634 - half)
        self.news.y = min(298, self.y + self.rise + 78) if self.news_low else self.plate.y
        self.news.alpha = clamp((self.news_till - self.time) * 4, 0, 1)

    def free(self, x, y, wide):
        """0 where the words about him stand right now, so two signs never lie on each other."""
        near = 8 + 4.6 * len(self.news.text) + wide
        return 0 if self.news.alpha > 0 and abs(x - self.camera - self.news.x) < near and abs(y - self.news.y) < 27 else 1

    def advice(self):
        """What his finger has to do right now: hold it, let go, or nothing."""
        x, want = self.thor.x, self.wants()
        if self.waits or self.diving:
            return "Hold"
        if self.part == "tent":
            t = self.next_tent()
            if not t or t.x > x + 420 or self.y > 230:
                return "Let go" if self.y > 230 and want else None
            off = t.at - 44 - self.y - self.vy * 0.2
            return "Hold" if off > 12 else "Let go" if off < -12 else None
        if self.part not in ("rain", "wave"):
            return None
        if self.flies:
            return "Hold" if want or self.shade.picture == "mud_shine" else None
        for p in self.puddles:
            if -104 < x - p.x < 84:
                return "Hold"
        if self.slope(x) > -0.05:
            return "Let go" if want and self.slope(x + self.vx * 0.15) < -0.2 else "Hold"
        return "Let go" if want else None

    def hints(self, want, dt):
        """The key hangs over his number. It's bright when he has to do something, and gone once he knows how it goes."""
        word = self.advice()
        ok = word is None or want == (word == "Hold")
        self.wrong = 0 if ok else self.wrong + dt
        if self.mouse_down or self.held("space"):
            self.hand = "mouse" if self.mouse_down else "space"
        if word and (self.flown < 5 or self.wrong > 0.7 or self.part == "tent"):
            self.tip.show(self.hand, word, now=not ok)
        else:
            self.tip.show()
        half = 30 + 4.3 * len(word or "")
        self.tip.x = clamp(self.thor.x, self.camera + half + 4, self.camera + 636 - half)
        self.tip.y = self.plate.y - 25

    def next_tent(self):
        ahead = [t for t in self.tents if t.hit < 0 and t.x > self.thor.x + 10]
        return min(ahead, key=lambda t: t.x) if ahead else None

    def flop(self):
        """Down on his belly at the wrong moment. He gets slower, and somebody runs past him."""
        self.vx = max(RUN, self.vx * 0.84)
        self.flown = min(self.flown, 2)
        taps = self.time - self.pressed < 0.6
        self.tapped = self.time if taps else self.tapped
        why, many = "Hold it longer!" if taps else "Wait for the top!", FLOP + 3 if taps else FLOP
        if self.time < 14 or self.passed < many:       # at first it costs nothing
            self.tell(why, bad=True)
        elif self.time - self.flopped > 0.5:
            self.flopped = self.time
            self.passed -= many
            self.plate.text = ordinal(MANY - self.passed)
            self.tell("%s %d run past you" % (why, many), bad=True)
            for i in range(many):
                self.run(self.runs_past(self.somebody(self.camera - 30 - 34 * i, 0, "jump"), i))

    def runs_past(self, one, i):
        """Over his back and away. Whoever is fast enough gets them again."""
        yield from self.jumps_ahead(one, i)
        one.mood = 250
        yield self.until(lambda: one.mood != 250 or one.far > self.camera + 720, 9)
        if one.mood == 250 and one in self.people:
            self.gone(one)

    def wants(self):
        return self.mouse_down or self.held("space")

    def update(self, dt):
        if self.part == "done":
            self.place_all(dt)
            return
        want = self.wants()
        if self.slides and not want and self.swing > 0.42:
            self.let_go = self.time
            x0, w, h, long = self.hill_at(self.thor.x)
            self.exact = self.slope(self.thor.x) < -0.72 * math.pi * h / long       # right where it's steepest
        if want and not self.slides:
            if not self.flies and self.part in ("rain", "wave") and (self.slope(self.thor.x) < -0.08 or self.time - self.pressed < 0.6):
                self.flop()
            self.pressed = self.time
        self.slides = want
        self.swing = min(1, self.swing + dt) if want else max(0, self.swing - 2.5 * dt)      # he needs a real slide before he can fly, tapping won't do
        self.held_for = self.held_for + dt if want else 0
        if self.waits:
            self.waits = not want
            if not self.waits:
                self.vx = 170
                self.sound("whistle")
        elif self.part == "tent":
            self.hang(want, dt)
        elif self.part == "home":
            self.go_home(dt)
        elif self.part != "edge":
            self.move(want, dt)
            if self.part == "wave":
                self.way.append((self.thor.x, self.y, self.lean))
                if self.last and self.thor.x > self.last - 16:
                    self.part, self.fly, self.from_, self.turns = "home", 0, self.ground(self.last - 16), 0
                    self.slow(1.6, speed=0.4)
                    self.sound("whoosh")
        self.watch(dt)
        self.grow()
        self.tidy()
        self.place_him(want, dt)
        self.hints(want, dt)
        self.move_people(dt)
        self.place_all(dt)

    def watch(self, dt):
        """We go along with him, and when he's high up we look higher too."""
        far = {"tent": 210, "edge": 250, "wave": 330, "home": 330}.get(self.part, 176 + clamp(self.vx - 300, -80, 400) * -0.1)
        if self.part == "home":
            self.camera += (min(self.thor.x - far, self.last + 330) - self.camera) * min(1, dt * 5)
        else:
            self.camera += (self.thor.x - far - self.camera) * min(1, dt * (3 if self.part in ("edge", "wave") and self.time - self.goes < 1.5 else 7))
        self.rise = max(self.rise + (clamp(134 - self.y, 0, 190) - self.rise) * min(1, dt * 8), 122 - self.y)

    def place_all(self, dt):
        for one in self.stuff:
            one.z = one.y - one.at - self.rise
        for i, row in enumerate(self.middle):          # the firs behind the hills go by half as fast, and what's close to us goes by faster
            row.x = self.camera - self.camera * 0.4 % 688 + 344 + i * 688
            row.z = row.y - BASE - 14 - self.rise * 0.55
        for one in self.close:
            x = one.far - self.camera * 1.5
            if x < -200:
                one.far += random.randint(1500, 2300)
                x = one.far - self.camera * 1.5
                one.picture, one.down = random.choice(self.near_things())
            if one.down > 0 and self.part in ("home", "done"):
                one.down += 170 * dt                   # nothing stands in front of the finish
            one.x = self.camera + x
            one.z = one.y - BASE - one.down - (self.rise * 1.3 if one.down > 0 else 0)
        fast = 150 + self.vx * 0.3
        for drop in self.drops:
            drop.x -= fast * dt
            drop.y += 620 * dt
            if drop.y > 316 or drop.x < -30:
                drop.x, drop.y = random.randint(0, 820), random.randint(-30, 0)
        if self.sun:
            self.sun_at += ((342 if self.part in ("home", "done") else 452) - self.sun_at) * min(1, dt * 4)
            self.sun.x = self.halo.x = self.camera + self.sun_at

    def near_things(self):
        """Branches at the top, the tips of firs at the bottom, and people with umbrellas where the camp is."""
        if self.part in ("edge", "wave", "home") or self.time < 12:
            return [("near_fir_1", 118), ("near_fir_2", 112), ("near_arm_1", -222), ("near_arm_2", -226)]
        return [("near_fir_1", 118), ("near_arm_1", -222), ("near_arm_2", -226), ("wet_fans_1", 104), ("wet_fans_2", 104), ("wet_fans_3", 104)]

    # ---- Thor

    def move(self, want, dt):
        """He falls, and where the ground is in the way he slides along on it."""
        me = self.thor
        s = self.slope(me.x)
        long = math.sqrt(1 + s * s)
        if not self.flies and not want and self.time - self.let_go < 0.8 and s < -STEEP and self.vx * long > NEED:
            if self.slope(me.x + 8) > s or self.time - self.let_go > 0.7:      # who lets go early still gets to where it's steepest
                self.take_off(s, long)
        if self.flies:
            self.vy += (DIVE if want else AIR + max(0, 20 - self.y) * 9) * dt
        else:
            self.vy += (HEAVY if want and s > -0.05 else FALL) * dt
        me.x += self.vx * dt
        y, floor = self.y + self.vy * dt, self.ground(me.x)
        if y >= floor:
            s = self.slope(me.x)
            long = math.sqrt(1 + s * s)
            along, hit = (self.vx + self.vy * s) / long, (self.vy - self.vx * s) / long
            if self.flies:
                along = self.land(along, hit, s)
            along -= along * along * 0.0004 * dt * (1 if want or s > 0 else 0.6)
            along -= 110 * dt if want and s < -0.2 else 0      # up the hill on his belly doesn't work
            along -= 420 * dt if self.held_for > 1.7 and not self.flies else 0      # by then he's pushing a whole pile of mud
            along = clamp(along, RUN, 660 + 40 * min(5, self.smooth))
            self.vx, self.vy, y = along / long, along * s / long, floor
            self.steps = 0
            self.flies = False
            self.wade(want)
            if want and along > 240 and self.time > self.next:
                self.next = self.time + 0.07           # mud flies up behind him
                self.throw_mud(2 if self.smooth > 2 else 1, -50)
        else:
            self.steps += 1
            if self.steps > 5 and not self.flies:
                self.flies, self.over_them, self.flight = True, 0, self.time
        if self.flies and self.vy > 0:
            self.bounce(y)
        self.y = y
        self.snack()

    def take_off(self, s, long):
        v = self.vx * long
        self.flown += 1
        if self.exact:
            v += 70
            self.burst("stars", (self.thor.x, self.y + self.rise - 10), 6)
        self.vx, self.vy = v / long, min(-230, v * s / long * 1.2 - 90)
        self.flies, self.steps, self.over_them, self.let_go, self.flight = True, 6, 0, -9, self.time
        self.y -= 2
        self.turns = 360 if self.vy < -390 else 0       # when it's a high one he turns over once
        self.sound("whoosh")
        self.throw_mud(5, -40)

    def land(self, along, hit, s):
        """Coming down along the hill keeps all of his speed. Coming down flat is a splat."""
        self.turns = 0
        if self.time - self.flight < 0.45:             # that was only a hop
            return along * (1 if s > -0.1 or hit < 240 else 0.85)
        if self.over_them > 3:
            self.tell("%d people!" % self.over_them)
        if s > 0.08:
            self.smooth += 1
            self.sound("step_water")
            self.throw_mud(4, -30)
            self.crown(self.thor.x + 26, self.y, 0.7 + min(5, self.smooth) * 0.08)
            if self.smooth in (3, 6, 10, 15):
                self.tell("%d in a row!" % self.smooth)
            return along + 34
        if hit > 240:
            self.smooth = 0
            self.splat(min(9, int(hit / 60)))
            if self.part == "wave":
                self.they_fly_by()
            elif self.splats < 3:
                self.splats += 1
                self.tell("Splat! Land where it goes down", bad=True)
            return along * 0.75
        return along

    def away(self, one):
        if one in self.stuff:
            self.stuff.remove(one)
        one.remove()

    def splat(self, n):
        self.dirt = min(3, self.dirt + 0.34)
        self.sound("splash")
        self.shake(4)
        crown = self.set("mud_splash", self.thor.x + 18, self.y + 12, BASE + 8, joint="bottom")
        crown.grow(1.4, 0.12)
        self.after(0.3, self.away, crown)
        self.throw_mud(n, 20)

    def throw_mud(self, n, way):
        for i in range(n):
            bit = Actor("mud_bit_%d" % random.randint(0, 5), self.thor.x + way * 0.6 + 10, BASE + 20, z=BASE + 20 - self.y - self.rise, shadow=False)
            bit.toss(self.thor.x + way + random.randint(-80, 60), BASE + 20, 0.55, random.randint(20, 80), z=BASE + 10 - self.y - self.rise)
            self.after(0.55, bit.remove)

    def bounce(self, y):
        """The roof of a tent throws him back up."""
        for t in self.tents:
            if abs(t.x - self.thor.x) < 54 and t.at - 90 < y < t.at - 52 and self.time - t.hit > 0.5:
                t.hit = self.time
                self.vy, self.vx = -390, min(760, self.vx + 60)
                self.turns = 360
                self.sound("sail")
                t.wiggle()
                t.say(random.choice(("Hey!", "That's our tent!", "Again?", "Our snacks!")), 1.2)

    def snack(self):
        """Somebody holds something to eat out of every food truck, and whoever comes by low enough gets it."""
        for dog in self.snacks:
            if abs(dog.x - self.thor.x) < 52 and abs(dog.at - 24 - self.y) < 56:
                self.snacks.remove(dog)
                self.away(dog)
                self.sound("pick")
                self.tell("Free %s!" % dog.picture)
                self.vx = min(740, self.vx + 90)
                if self.eats:
                    self.eats.remove()
                self.eats = Actor(dog.picture, 0, 0, shadow=False)
                self.thor.attach(self.eats, 48, -14)
                self.after(3, self.eaten, self.eats)
                return

    def eaten(self, dog):
        if not dog.gone:
            dog.remove()
        if self.eats is dog:
            self.eats = None

    def wade(self, want):
        """Standing up in the water is slow, and on his belly he goes right over it."""
        for p in self.puddles:
            if abs(p.x - self.thor.x) < 104:
                if not want:
                    self.vx = max(RUN * 0.7, self.vx * 0.95)
                if self.time > getattr(p, "wet", 0):
                    p.wet = self.time + 0.12
                    self.burst("drops", (self.thor.x, self.y + self.rise), 5 if want else 8)
                    if not hasattr(p, "loud"):
                        p.loud = True
                        self.sound("splash" if want else "splash_big")
                        if not want:
                            self.tell("Too deep! Hold it in the water", bad=True)

    def place_him(self, want=False, dt=0.016):
        me = self.thor
        if self.flies or self.part in ("tent", "home"):
            goal = math.degrees(math.atan2(self.vy, max(120, self.vx))) * 0.8
        else:
            goal = math.degrees(math.atan(self.slope(me.x)))
        flat = self.flies or self.part in ("tent", "home") or (want or self.vx > 260) and self.part != "edge" and not self.waits
        self.turns = max(0, self.turns - 620 * dt)
        self.lean += ((goal if flat else goal * 0.3) - self.lean) * min(1, dt * 16)
        me.angle = self.lean - self.turns
        d = int(self.dirt)
        if flat:
            me.picture = "belly_%d_%d" % (d, 1 + int(self.time * 9) % 3)
        else:
            self.ran += max(0, self.vx) * dt
            me.picture = "up_%d_%d" % (d, 0 if self.waits or self.part == "edge" else int(self.ran / 21) % 6)
        me.y = BASE + 14
        me.z = BASE + 14 - self.y - self.rise - (6 if flat else 0)
        floor = self.ground(me.x)
        self.shade.x, self.shade.z, self.shade.angle = me.x, BASE + 4 - floor - self.rise, math.degrees(math.atan(self.slope(me.x)))
        good = self.flies and self.part in ("rain", "wave") and self.slope(me.x + self.vx * 0.12) > 0.14 and floor - self.y > 40
        self.shade.picture = "mud_shine" if good else "mud_shade"
        self.shade.alpha = 1 if good else clamp(1.1 - (floor - self.y) / 260, 0.25, 1)
        self.plate.x, self.plate.y = me.x, max(66, self.y + self.rise - (56 if flat else 78))
        self.put_news()

    # ---- everybody else

    def somebody(self, x, mood, does="run", worth=1, who=None):
        who = who or random.choice(EVERYBODY[:-1])
        one = self.spare.pop() if self.spare else Runner(who, shadow=False)
        one.who, one.far, one.lane, one.mood, one.does, one.worth, one.met, one.slips, one.tint, one.angle, one.alpha = who, x, random.randint(-8, 8), mood, does, worth, False, 0, None, 0, 1
        one.picture, one.up = who, 0
        self.people.append(one)
        return one

    def move_people(self, dt):
        """They run up the hills with small steps, and now and then one of them slides back down."""
        if self.part in ("rain", "tent"):
            behind = self.passed < 1.25 * self.time and self.time - self.let_go < 6 < self.time - self.tapped      # then there are more people in front of him, as long as he tries
            self.due -= max(0, self.vx - 140) * dt * (2.1 if behind else 0.85)
            if self.due < 0:
                self.due += random.choice((33, 40, 48, 62, 300, 400))
                self.somebody(self.camera + 720 + random.randint(0, 24), random.uniform(88, 150))
        him = self.thor.x
        if self.part in ("wave", "home"):
            for n, one in enumerate(sorted([one for one in self.people if one.does == "wave"], key=lambda one: one.back)):
                one.slot = n
        for one in list(self.people):
            if one.does == "wave":
                self.follow_him(one, dt)
                continue
            if one.does == "copy":
                continue
            s = self.slope(one.far)
            if one.does == "stand" and self.part == "wave" and one.worth == 1 and self.vx < 300 and 0 < one.far - him < 190:
                one.does, one.mood = "run", 330        # he's too slow, so they go without him
            if one.does == "run":
                speed = one.mood * (1 + 0.9 * s) if self.time > one.slips else -60
                if s < -0.5 and self.time > one.slips + 1.5 and random.random() < 0.01:
                    one.slips = self.time + 0.5
                one.far += speed * dt
                one.legs(speed * dt * 1.6)
                one.angle += ((0 if speed > 0 else 50) - one.angle) * 0.2
            one.x, one.y = one.far, BASE + one.lane
            one.z = one.y - self.ground(one.far) - 2 - self.rise - one.lane + one.up
            if not one.met and one.far < him:
                one.met = True
                self.pass_by(one)
            if one.far < self.camera - 60:
                self.gone(one)

    def gone(self, one):
        self.people.remove(one)
        one.x = -500
        self.spare.append(one)

    def pass_by(self, one):
        if self.passed < MANY - 1:
            self.passed = min(MANY - 1, self.passed + one.worth)
            self.plate.text = ordinal(MANY - self.passed)
        if self.flies or self.part == "tent":
            self.over_them += 1
            if self.over_them % 6 == 3 and self.part == "rain":
                one.say(random.choice(("Whoa!", "What was that?", "Wait, he can fly?", "Hey!")), 1.2)
        elif self.part != "wave":
            one.tint = "#c9a987"
            one.hop(14, 0.3)
        if self.part == "wave" and not self.last:
            self.join(one)

    # ---- somebody has watched him

    def copycat(self):
        """She slides down next to him and flies too, until the water gets deep."""
        him, t0, ahead, wet = self.thor, self.time, False, None
        her = self.somebody(self.camera - 50, 0, "copy", who="others_1")
        her.met, her.vx, her.vy, her.yy, her.air = True, self.vx + 160, 0, self.ground(her.far), False
        self.call("Stay in front of the copycat!")
        tag = Words("Copycat", her.far, BASE, 2, plate=True, layer="air")
        her.say("That looks fun!", 1.6)
        while wet is None or self.time < t0 + 14:
            dt = 1 / 60
            for p in self.puddles:
                if self.time > t0 + 13 and abs(p.x - her.far) < 70 and not her.air:
                    wet = p
            goal = self.vx + (him.x + 90 * math.sin((self.time - t0) * 0.8 - 0.6) - her.far) * 1.5
            her.vx += (clamp(goal, 120, 900) - her.vx) * dt * 4
            s = self.slope(her.far)
            her.far += her.vx * dt
            floor = self.ground(her.far)
            if her.air:
                down = self.slope(her.far + her.vx * 0.12) > 0.2 and floor - her.yy > 34
                her.vy += (DIVE if down else AIR) * dt
                her.yy += her.vy * dt
                if her.yy >= floor:
                    her.yy, her.air = floor, False
                    self.crown(her.far + 10, floor)
            else:
                her.yy = floor
                if s < -0.3 and self.slope(her.far + 8) > s and her.vx > 200:
                    her.vy, her.air = her.vx * s * 1.05 - 80, True
            lean = math.degrees(math.atan2(her.vy, max(120, her.vx))) if her.air else math.degrees(math.atan(s))
            her.picture, her.angle = "others_1_%d" % (1 + int(self.time * 9) % 8 if her.air else 3), 74 + lean
            her.x, her.y = her.far - 24, BASE + 10
            her.z = her.y - her.yy - self.rise - 12
            tag.x, tag.y = clamp(her.far, self.camera + 50, self.camera + 590), min(284, floor + self.rise + 38)
            tag.alpha = self.free(tag.x, tag.y, 42)
            tag.color = "#ffb3a6" if ahead else "#fff3b8"
            if ahead != (her.far > him.x + 6):
                ahead = not ahead
                self.passed += -1 if ahead else 1
                self.plate.text = ordinal(MANY - self.passed)
                self.sound("whoosh")
            if self.time > t0 + 30:
                break
            yield
        tag.remove()
        her.angle, her.does, her.mood = 0, "run", 46    # she stands up in the water, and it's up to her knees
        if ahead:
            self.passed += 1
            self.plate.text = ordinal(MANY - self.passed)
        self.sound("splash_big")
        self.burst("drops", (her.far, BASE + self.rise - 10), 14)
        her.say("It's deep! Stay down!", 2)

    def crown(self, x, y, scale=0.7):
        """The mud jumps up where somebody lands."""
        bit = self.set("mud_splash", x, y + 12, BASE + 9, joint="bottom", scale=scale)
        self.after(0.18, self.away, bit)

    # ---- the wind takes a tent, and he hangs on to it

    def storm(self):
        """Lightning behind the firs, and a moment later the thunder."""
        yield 5
        while self.part in ("rain", "tent"):
            dark = self.darkness
            for much in (1, 0.7):
                self.fade("wet_flash", much, 0.03)
                self.darkness = 0
                yield 0.09
                self.fade("wet_flash", 0, 0.16)
                self.darkness = dark
                yield 0.12
            yield 0.5
            self.sound("thunder")
            yield 0.5
            self.shake(2, 0.5)
            for one in self.people:
                if one.does == "run" and random.random() < 0.6:
                    one.hop(10, 0.25)
            yield random.uniform(8, 12)

    def can_still_pass(self, many):
        """From here he gets past this many at most, and a star that's further away is gone."""
        self.out_of_reach(*[n + 1 for n, most in enumerate((130, 80, 30)) if MANY - self.passed - many > most])

    def take_a_tent(self):
        """One of the tents comes along through the air, and whoever gets hold of it flies a long way."""
        self.can_still_pass(150)
        self.call("A tent! It takes you along.")
        self.sound("wings")
        tent = self.set("lit_tent_3", self.camera + 760, 90, BASE + 12, swings=9)
        light = tent.glow = self.lamp(tent.x, 60, 1, 120)
        far, t0 = 600, self.time
        while far > 26 or self.waits:
            far -= 3.4 + (self.time - t0) * 0.4
            high = max(0, 1 - far / 420)
            tent.x = self.thor.x + far
            tent.at = (92 + 12 * math.sin(self.time * 3)) * (1 - high) + (self.y - 18) * high
            light.x, light.at = tent.x, tent.at - 40
            yield
        self.sound("sail")
        self.part, self.over_them, self.turns, self.goes = "tent", 0, 0, self.time
        self.call("Hold to go down, let go to go up")
        told = False
        self.shake(3)
        self.way = [(self.thor.x - 40, self.y, 0), (self.thor.x, self.y, 0)]
        while self.end < self.thor.x + 4300:           # low hills, and a tent on every one of them and in every valley
            valley = self.end
            self.add("1" if len(self.hills) % 2 else "2")
            x0, w, h, long = self.hills[-1]

        for i in range(12):                            # the wind has all of these already, one behind the other like on a string
            self.tent(self.thor.x + 1000 + i * 285, 160 + SWAY * math.sin(i * 0.85 + self.goes), BASE - 4)
        self.look = "sunny_"
        self.add("2")
        self.edge = self.end - 280                     # that's where it lets go of him
        prize = Words("3 places", 0, -100, 2, plate=True, color="#fff3b8", layer="air")
        grab = GRAB + 3 * min(2, self.lost_rounds)
        while self.thor.x < self.edge - 90:
            if not told and self.time - self.goes > 1.7:
                told = True
                self.call("Fly into the tents, 3 places each!")
            t = self.next_tent()
            if t:
                prize.x, prize.y = t.x, max(42, t.at - 102)
            prize.alpha = self.free(prize.x, prize.y, 46) if t and t.x < self.camera + 600 else 0
            tent.x, tent.at = self.thor.x + 8, self.y - 20
            light.x, light.at = tent.x, tent.at - 40
            for t in self.tents:
                if t.hit < 0 and abs(t.x - self.thor.x) < 62 and abs(t.at - 44 - self.y) < grab:
                    t.hit = self.time
                    self.chain.append(t)
                    t.i, t.back = 0, 60
                    self.chain[(len(self.chain) - 1) % 2].say(random.choice(("That's our tent!", "Hey!", "Come back!", "Our sandwiches!")), 1.2)
                    self.passed = min(MANY - 1, self.passed + 3)      # its whole team runs after it now
                    self.plate.text = ordinal(MANY - self.passed)
                    self.sound("sail")
                    self.tell("1 tent! 3 places up" if len(self.chain) == 1 else "%d tents! 3 places up" % len(self.chain))
                elif t.hit == -9 and t.x < self.thor.x - 62:
                    t.hit = -8                         # he knows why he didn't get that one
                    self.tell("Too high!" if t.at - 44 > self.y else "Too low!", bad=True)
            for t in self.tents:
                if t.hit < 0:
                    t.angle = 10 * math.sin(self.time * 2.6 + t.x)
            for n, t in enumerate(self.chain):
                t.back += (96 * (n + 1) - t.back) * 0.05
                t.x = self.thor.x - t.back
                while t.i < len(self.way) - 1 and self.way[t.i][0] < t.x:
                    t.i += 1
                t.at = self.way[t.i][1] - 20 + 6 * math.sin(self.time * 4 + n)
                t.angle = 9 * math.sin(self.time * 3 + n * 1.3)
                t.glow.x, t.glow.at = t.x, t.at - 44
            yield
        prize.remove()
        for n, t in enumerate([tent] + self.chain):    # and off they go over the trees
            self.run(self.sails_off(t, n * 0.12))
        self.tents = []

    def sails_off(self, t, wait):
        yield wait
        vx, vy = 260, -40
        while t.at > -120 and not t.gone:
            vy -= 130 * 0.016
            t.x += vx * 0.016
            t.at += vy * 0.016
            t.angle += 0.5
            t.glow.x, t.glow.at = t.x, t.at - 44
            yield
        self.away(t.glow)
        self.away(t)

    def hang(self, want, dt):
        """He holds on to it. Up is far, and down is close to all the people."""
        far = self.edge - self.thor.x if hasattr(self, "edge") else 4000
        self.vx += ((610 if far > 500 else 420) - self.vx) * dt * 3
        self.vy += ((230 if want else -190) - self.vy) * dt * 5
        self.thor.x += self.vx * dt
        self.y = clamp(self.y + self.vy * dt, 60, self.ground(self.thor.x) - 22)
        self.flies = True
        self.way.append((self.thor.x, self.y, 0))

    # ---- on top of the last hill nobody wants to go first

    def at_the_edge(self):
        me, looks = self.thor, EVERYBODY[:]
        self.plate.alpha, self.news_till = 0, -9
        self.part, self.goes, self.flies = "edge", self.time, False
        self.can_still_pass(90)
        self.call()
        for one in list(self.people):
            if one.far > self.edge - 160:
                self.gone(one)
            else:
                one.does, one.met = "stand", True      # whoever is behind them waits as well
        looks.remove("others_1")
        for i in range(10):
            one = self.somebody(self.edge + 46 + i * 21, 0, "stand", worth=3, who=looks.pop(random.randrange(len(looks))) if i else "others_1")
            one.lane = (-9, 7)[i % 2]
        self.fade("wet_flash", 1, 0.03)                # one last flash, and behind it the woods have changed
        yield 0.05
        self.fade("gray_woods", 1, 0.01)
        for row in self.middle:
            row.picture, row.tint = "mid_gold", "#8496b8"
        self.fade("wet_flash", 0, 0.4)
        self.darkness = 0.3
        x0, y0, t = me.x, self.y, 0
        while t < 1:                                   # he drops down behind them
            t = min(1, t + 0.03)
            me.x = x0 + (self.edge - x0) * t
            self.y = y0 + (self.ground(self.edge) - y0) * t * t
            yield
        self.vx = self.vy = self.dirt = 0              # and the rain has washed him
        self.sound("splash")
        self.throw_mud(5, 0)
        crew = [one for one in self.people if one.does == "stand"]
        for i in range(40):                            # the rain stops
            for drop in self.drops[:len(self.drops) * i // 38]:
                drop.alpha = max(0, drop.alpha - 0.06)
            yield 0.02
        crew[0].say("You go first.", 1.2)
        self.sound("plop")
        yield 0.9
        crew[6].say("No, you go.", 1.2)
        self.sun_comes_out()
        yield 0.9
        self.call("Hold it and dive past all 30!")
        self.diving = True
        yield self.until(self.wants, 6)
        self.diving = False
        self.call("They all copy you. Land going down!")
        self.after(1.2, self.tell, "30 people at once!")
        self.part, self.goes, self.vx, self.smooth, self.plate.alpha = "wave", self.time, 260, 0, 1
        self.way = [(me.x - 60, self.ground(me.x - 60), 0), (me.x, self.y, 0)]
        self.sound("whistle")

    def sun_comes_out(self):
        self.fade("gold_woods", 1, 1.6)
        self.darkness = 0.1
        self.halo = Actor("sun_air", 0, 84, z=0, layer="floor", shadow=False, joint="middle", alpha=0)
        self.sun = Actor("sun_disc", 0, 84, scale=0.72, z=0, layer="floor", shadow=False, joint="middle", alpha=0)
        self.sun_at = 452
        self.halo.y, self.sun.y, self.halo.z, self.sun.z = -400, -399, -484, -483
        self.sound("blackbird")
        self.run(self.get_warm())
        for i in range(5):
            self.run(self.bird(i))

    def bird(self, i):
        """The gulls have waited in the firs until it stops raining."""
        yield 0.3 + i * 0.35
        one = Actor("gull-flap", self.camera + 560 - i * 34, -300, z=-300 - 150 - i * 9, layer="floor", shadow=False, flip=True)
        x, up, t = one.x - self.camera, 0, 0
        while t < 9 and self.part != "done":
            t += 1 / 60
            x -= 0.9 + i * 0.08
            up += 0.34 + 0.1 * math.sin(t * 2 + i)
            one.x, one.z = self.camera + x, -300 - 170 - i * 9 + up
            one.picture = "gull" if (t * 5 + i * 0.3) % 1 < 0.5 else "gull-flap"
            yield
        one.remove()

    def get_warm(self):
        for i in range(1, 41):
            k = i / 40
            self.sun.alpha, self.halo.alpha = k, k
            for floor in self.floors + self.middle:
                if floor.tint:
                    floor.tint = "#%02x%02x%02x" % (int(132 + 123 * k), int(150 + 105 * k), int(184 + 71 * k))
            yield 0.04
        for floor in self.floors + self.middle:
            floor.tint = None

    # ---- the wave: thirty people do exactly what he does

    def join(self, one):
        """She jumps in behind him, and the others make room."""
        one.does, one.back, one.i, one.air, one.tint, one.slot = "wave", max(30, self.thor.x - one.far), 0, False, "#f2dfc6", 0

    def follow_him(self, one, dt):
        n = one.slot
        one.back += (44 + n * 32 - one.back) * min(1, dt * 2.5)
        x = self.thor.x - one.back
        if x < self.way[0][0]:
            return
        while one.i < len(self.way) - 1 and self.way[one.i][0] < x:
            one.i += 1
        px, y, angle = self.way[one.i]
        floor = self.ground(x)
        air = floor - y > 12
        if one.air and not air and self.time > self.next:
            self.next = self.time + 0.05
            self.crown(x + 10, floor)
        one.air = air
        one.picture = "%s_%d" % (one.who, 3 if not air else 1 + int(self.time * 9 + n) % 8)
        one.angle = 74 + angle
        one.x, one.y = x - 24, BASE + 3 + n % 3
        one.z = one.y - y - self.rise - 12 + 3 * math.sin(self.time * 7 + n * 1.7)
        if x < self.camera - 90:
            self.gone(one)

    def they_fly_by(self):
        """He came down flat, so eight of them fly over him and are in front again."""
        crew = [one for one in self.people if one.does == "wave"][:8]
        for i, one in enumerate(crew):
            one.does, one.met, one.angle, one.lane = "jump", False, 0, random.randint(-8, 8)
            self.run(self.jumps_ahead(one, i))
        if crew:
            self.passed = max(0, self.passed - len(crew))
            self.plate.text = ordinal(MANY - self.passed)
            self.tell("Flat landing! %d fly past you" % len(crew), bad=True)

    def jumps_ahead(self, one, i):
        yield i * 0.05
        x0, x1, t = one.x, self.thor.x + 150 + i * 38, 0
        while t < 1:
            t = min(1, t + 0.03)
            one.far = x0 + (x1 + self.vx * 0.5 - x0) * t
            one.up = 4 * 90 * t * (1 - t)
            one.angle = 74 * (1 - abs(2 * t - 1))
            yield
        one.up, one.does, one.mood, one.angle = 0, "run", random.uniform(80, 110), 0
        self.sound("plop")

    # ---- the end

    def camp_at_the_end(self):
        """Flat ground behind the last hill, the finish, and everybody who came to watch."""
        x = self.line = self.last + 700
        for i, far in enumerate((-296, -190, 176, 282)):
            self.set("lit_tent_%d" % (1 + i % 3), x + far, BASE - 26, BASE - 40)
        self.set("lit_truck_1", x - 408, BASE - 26, BASE - 40)
        self.fans = []
        for far, who in zip((-352, -306, -258, 226, 268), ("boy-letterman", "grandmother", "girl-curls", "boy-teal-hat", "sister")):
            fan = self.set(who, x + far, BASE - 14, BASE - 10, face="south")
            self.fans.append(fan)
        self.set("sunny_puddle", x + 6, BASE + 27, BASE - 18, layer="floor")
        self.arch = self.set("arch", x + 4, BASE - 6, BASE - 16)

    def go_home(self, dt):
        """Off the last hill and right through the sun."""
        self.fly = min(1, self.fly + dt / 1.5)
        t = self.fly
        x, y = self.thor.x, self.y
        self.thor.x = self.last - 16 + (self.line - self.last + 16) * t
        self.y = self.from_ + (BASE + 8 - self.from_) * t - 4 * 132 * t * (1 - t)
        if dt:
            self.vx, self.vy = (self.thor.x - x) / dt, (self.y - y) / dt
        self.way.append((self.thor.x, self.y, self.lean))
        if t >= 1:
            self.part = "done"

    def came_in(self):
        """Everybody lands in the same puddle, and nobody can tell who's who."""
        me, place, x = self.thor, MANY - self.passed, self.line
        self.plate.remove()
        self.news.remove()
        self.shade.alpha = 0
        self.sound("splash_big")
        self.shake(9, 0.7)
        self.dirt = 3
        me.angle, me.picture, me.y, me.z = 0, "belly_3_2", BASE + 34, 0
        for far, name, size in ((0, "mud_huge_5", 1.1), (-104, "mud_huge_4", 0.8), (104, "mud_huge_4", 0.8)):
            big = self.set(name, x + far, BASE + 26, BASE + 40 - abs(far) / 10, scale=0.3, joint="bottom")
            big.grow(size, 0.16)
            self.after(0.5, self.sinks, big)
        self.cheer(self.fans, 0.8)
        self.throw_mud(9, 0)
        crew = [one for one in self.people if one.does == "wave" or one.x > self.last - 300][:12]
        for one in list(self.people):
            if one not in crew:
                self.gone(one)
        while len(crew) < 12:
            one = self.somebody(self.last - 300, 0, "wave")
            one.back, one.i, one.air, one.x, one.slot = 900, 0, False, self.camera - 80, 0
            crew.append(one)
        spots = [(far, 1) for far in (-206, -164, 66, 108, 150, 192)] + [(far, 0) for far in (-185, -143, 45, 87, 129, 171)]     # and a gap for the last one
        self.sits = []
        for i, one in enumerate(crew):
            far, row = spots.pop(random.randrange(len(spots)))
            self.sits.append((one, x + far, BASE + (-8, 14)[row]))
            self.run(self.plops(one, x + far, BASE + (-8, 14)[row], 0.12 + i * 0.13))
        yield 0.5
        yield 2.2                                      # now it's quiet
        self.sound("plop")
        me.picture, me.z = "thor_brown", 0
        me.hop(12, 0.3)
        self.banner("%s!" % ordinal(place), "of %d runners" % MANY, 1.5)
        yield 0.7
        for i, (one, far, y) in enumerate(self.sits):
            one.picture, one.angle, one.x, one.z = "mud_front_" + one.who, 0, far, 0
            one.hop(12, 0.25)
            yield 0.05
        yield from self.the_last_one(x)
        for star, most in ((1, 130), (2, 80), (3, 30)):
            if place <= most:
                self.earn(star)
        self.party = False                             # everybody's back on their feet before the card comes
        yield 0.9
        self.finish("You came in %s!" % ordinal(place), "Nobody could tell what color your shirt was.")

    def mud_fight(self):
        """All 280 are in now, so they jump around and throw mud at each other until the card comes."""
        self.cheer(self.fans, 1)
        while self.party:
            one = random.choice(self.sits)[0]
            one.hop(random.randint(8, 16), 0.28)
            if random.random() < 0.45:
                self.throw_from(one)
            if random.random() < 0.12:
                self.thor.hop(12, 0.3)
            yield random.uniform(0.05, 0.14)

    def sinks(self, big):
        yield big.grow(0.2, 0.22)
        self.away(big)

    def plops(self, one, x, y, wait):
        """She comes down out of the air next to him, flat on her belly."""
        yield wait
        one.does = "still"
        one.picture, one.tint, one.y = "mud_side_" + one.who, None, y
        x0, z0 = one.x, max(60, one.y - self.y + 90)
        for i in range(1, 17):
            t = i / 16
            one.x, one.z = x0 + (x - 22 - x0) * t, z0 * (1 - t * t)
            one.angle = 74 + 12 * t
            yield
        self.sound("plop")
        crown = self.set("mud_splash", x, y + 2, y + 1, joint="bottom", scale=0.6)
        crown.grow(1.1, 0.1)
        self.after(0.2, self.away, crown)

    def the_last_one(self, x):
        """He's always the last one in, and this time a goose comes in after him."""
        gus = self.somebody(self.camera - 60, 0, "still", who="gus")
        gus.picture, gus.y, gus.z, gus.angle = "mud_side_gus", BASE + 30, 0, -80
        gus.x = self.camera - 40
        go, end = 420, x - 104
        self.sound("splash")
        while gus.x < end:
            go = max(26, (end - gus.x) * 1.7)
            gus.x += go / 60
            if random.random() < go / 2600:
                self.throw_from(gus)
            yield
        self.fans[1].say("Come on!", 1.2)
        self.cheer([])
        for i in range(4):
            gus.turn(-80 + (8 if i % 2 else -8), 0.12)
            yield gus.glide(gus.x + 12, gus.y, 0.24)
        gus.angle, gus.picture = 0, "mud_front_gus"
        gus.hop(14, 0.3)
        self.party = True
        self.run(self.mud_fight())
        goose = Actor("goose", self.camera - 20, BASE + 32, shadow=False)
        yield goose.glide(x - 122, BASE + 33, 1.2)
        gus.say("I'm not the last one!", 1.6)
        self.sound("win")
        self.burst("confetti", (x, BASE - 110), 26)
        self.cheer([one for one, far, y in self.sits] + [gus], 1.4)
        self.cheer(self.fans, 1.6)
        yield 1.1

    def throw_from(self, one):
        bit = Actor("mud_bit_%d" % random.randint(0, 5), one.x, one.y + 1, z=12, shadow=False)
        bit.toss(one.x - random.randint(20, 70), one.y + 1, 0.4, random.randint(14, 40))
        self.after(0.4, bit.remove)

    def demo(self):
        while True:
            yield 0.05
            if self.slope(self.thor.x + self.vx * 0.12) > 0.02 or self.waits:
                x0, w, h, long = self.hill_at(self.thor.x)     # all the way down and a bit up again
                yield self.hold("space", clamp((x0 + w + 50 - self.thor.x) / max(230, self.vx * 1.1), 0.5, 2.5))
