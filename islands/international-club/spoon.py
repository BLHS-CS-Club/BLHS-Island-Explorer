"""International Club, the second year. One giant bowl of soup, a spoon to sail in, and chopsticks nobody can feed himself with."""
import math
import random

from minigame import Actor, Game, KeyPlate, Line, chance, clamp, people, pictures, shuffled

SHORT, STEP, MANY, TIPS = 38, 8, 13, 34                  # the sticks come in 13 lengths, because one that points away from us looks shorter. the tips go on to 302
pictures("spoons.png", 232, 100, ["spoon%d" % n for n in range(9)], whole=True)      # the last ones are nearly under the soup
pictures("bowl.png", 688, 384, "bowl", whole=True)
pictures("thor_sinks.png", 62, 67, ["sinks%d" % n for n in range(10)], whole=True)
pictures("drift.png", 38, 20, ["oil%d" % n for n in range(8)] + ["leaf%d" % n for n in range(3)], whole=True)
pictures("moonpath.png", 170, 50, ["moonpath%d" % n for n in range(8)], whole=True)
pictures("wakes.png", 118, 26, "wake0 wake1 wake2 wake3", whole=True)
pictures("wisps.png", 84, 40, "wisp0 wisp1 wisp2", whole=True)
pictures("sticks.png", 302, 7, ["stick%d" % n for n in range(MANY)] + ["tip%d" % n for n in range(TIPS)], whole=True)

SX, SY, SW, SD = 318, 211, 279, 55                       # the middle of the soup, and half of how wide and deep it looks
FAST, LOADED, HOT = 185, 160, 300                        # how fast the spoon sails, with something on the sticks, and on a chili
CLOSES, OPENS, PATIENCE = 1.2, 2.0, 0.55                 # seconds from open to shut and back, and how long the wrong grip is still fine
SOFTLY = 0.55                                            # around something soft they close slower, so there's time to see the needle
LONG, CARRY, REACH, BITE = 122, 86, 134, 26              # his paws to the tips, the same with food in them, how far he can reach a mouth, how close is a bite
FLIES = 385                                              # how fast an egg leaves the sticks
NEAR, FAR = 30, 172                                      # how close and how far food can be
LANTERNS = ((14, 218, "l"), (28, 240, "l"), (60, 256, "l"), (110, 276, "l"), (432, 280, "r"), (486, 274, "r"), (536, 262, "r"), (578, 246, "r"), (612, 228, "r"))
PEOPLE = people("girl-curls boy-teal-shirt girl-headscarf boy-red-hair girl-braids boy-letterman")
pictures("arms.png", 24, 12, ["arm_" + who.replace("-", "_") for who in "girl-curls boy-teal-shirt girl-headscarf boy-red-hair girl-braids boy-letterman".split()], whole=True)
SPOTS = {"girl-curls": (112, 143), "boy-teal-shirt": (236, 127), "girl-headscarf": (404, 127), "boy-red-hair": (524, 138), "girl-braids": (32, 198), "boy-letterman": (606, 196)}
# what it's called, how tight it has to be held, and from where on that's too much
FOODS = {"dumpling": ("Dumpling", 0.25, 9), "tofu": ("Tofu", 0.15, 0.7), "tofu_half": ("Tofu", 0.12, 0.75), "gimbap_one": ("Gimbap", 0.3, 0.8),
         "egg_one": ("Egg", 0.45, 0.7), "noodle_nest": ("Noodles", 0.5, 9), "gimbap_ring": ("Gimbap", 0.25, 0.85), "chili_one": ("Chili", 0.5, 9)}
JOB = "Feed the open mouths!"
CHILIES, MOUTHS = (1, 2, 3), (2, 2, 3)                    # how many chilies swim around and how many mouths are open, a bit more in every part
CALM, NEXT_TO, SHY, CHEWS, COSTS = 110, 26, 30, 3, 3     # the fastest he can pick up something, how far off the line it may lie, and what a chili costs
FREE = 2                                                 # so many drops in a row cost nothing


def side(way):
    return 1 if way > 0 else -1


class Spoon(Game):
    title = "The Long Chopsticks"
    how = "Nobody can reach their own mouth, so you feed each other. Hold Space to squeeze, and bring the food to whoever has their mouth open."
    controls = [("arrows", "sail the spoon"), ("space", "squeeze the chopsticks"), ("drag", "the spoon sails to it, hold the button to squeeze")]
    arrows_by = "mouse"
    scene = "clouds_night"
    sounds_like = "summit"
    goals = (33, 48, 60)
    school = "In International Club you meet the exchange students, and everybody shares food."
    moves = []
    darkness = 0.25

    def start(self):
        self.vx, self.vy, self.way, self.turning, self.grip, self.aimed = 0, 0, -1, -1.0, 0, 202
        self.carry, self.loose, self.tight, self.squeaks, self.part, self.job, self.long, self.behind = None, 0, 0, 0, "soup", None, LONG, 1
        self.shut, self.had, self.stuck, self.slips, self.steps, self.hints, self.obeyed = False, None, 0, 0, 0, 0, None
        self.given, self.gotten, self.many, self.hot, self.deep, self.rocks, self.pull_x, self.waves = 0, 0, 1, 0, 0, 0, None, 0
        self.fog, self.eater, self.mousing, self.chilies, self.go = 0, None, False, 0, (0, 0)
        self.foods, self.named, self.offers, self.lamps, self.full_at, self.wish = [], [], [], [], 0, 4
        self.banks = [Actor("cloud_bank", 320 + 688 * n, 300, z=300 - 280, layer="floor", shadow=False) for n in range(2)]
        Actor("bowl", 320, 342, layer="floor", shadow=False)
        self.moon = Actor("moonpath0", 216, 343, z=343 - 223, layer="floor", shadow=False)
        self.drift = [self.adrift(n) for n in range(17)]
        self.wake = Actor("wake0", 330, 346, z=100, layer="floor", joint="right", shadow=False, alpha=0)
        for x, y, which in LANTERNS:
            Actor("lantern_" + which, x, y, joint="top", swings=random.uniform(3, 6), shadow=False, shines=40)
        self.boat = Actor("spoon0", 330, 226, shadow=False, joint="bottom", tint="#d6def4")
        self.thor = Actor("rows3", 330, 218, shadow=False, joint="bottom")
        self.lamp = Actor(None, 330, 150, shines=135)
        for x, y, much in ((237, 60, 190), (216, 200, 90), (480, 214, 110)):      # the moon, its light on the soup, and a little from the lanterns
            Actor(None, x, y, shines=much)
        self.sticks = [Actor("stick12", 0, 0, layer="air", joint="left", shadow=False) for i in range(2)]
        self.gauge = [Line([], c, wide, layer="air", alpha=0) for c, wide in (("#0d1226", 8), ("#8fa4d8", 4), ("#9af07c", 4), ("#ff6a50", 4))]
        self.needle = Line([], "#fff6d8", 4, layer="air", alpha=0)
        self.flight = Line([], "#fff0c0", 2, layer="air", alpha=0)
        self.threads = [Line([], c, 2, layer="air", alpha=0) for c in ("#e9c46a", "#f4dc94", "#d8a848")]
        self.fire = Actor("fire_breath", 0, 0, shadow=False, layer="air", joint="right", alpha=0)
        self.friends = []
        for name in PEOPLE:
            x, y = SPOTS[name]
            f = Actor(name, x, y, shadow=False, home=(x, y), wants=0, chews=0, rests=random.uniform(0, 1), sad=0, burning=0, looks="east" if x < 60 else "west" if x > 580 else None)
            f.face = f.looks or "south"
            f.wide_open = Actor("open_" + name.replace("-", "_"), x, y, shadow=False, alpha=0)
            f.arm, f.reaches, f.way = Actor("arm_" + name.replace("-", "_"), x, y, shadow=False, joint="left", alpha=0), 0, 1
            self.friends.append(f)
        self.plate, self.idle = KeyPlate(x=190, y=272), 0
        self.calm, self.waiting = CALM + 30 * self.lost_rounds, PATIENCE + 0.25 * self.lost_rounds
        self.her, self.letterman = self.friends[0], self.friends[5]
        self.own = [Actor("stick12", 0, 0, joint="left", shadow=False) for i in range(2)]
        self.his = None
        first = self.float_in("dumpling", 190, 228)
        first.vx = first.vy = 0
        self.float_in("dumpling", 520, 214)
        self.float_in("dumpling", 96, 208)
        self.sails(0)
        self.holds(0)

    # ---- the story

    def play(self):
        self.opens(self.her, 9999)
        self.call("Pick up the dumpling", "Hold Space to squeeze.")
        yield self.until(lambda: self.carry, 45)
        self.may_sail = True
        self.call("Sail to her, and don't let go", "She has her mouth open.")
        yield self.until(lambda: self.given, 45)              # who's still looking for the keys gets a round anyway
        self.her.wants = min(self.her.wants, 8)
        self.clock = 100
        self.many = 2
        self.tell()
        self.run(self.throws())                                 # only dumplings at first, and one new thing every quarter of a minute
        yield from self.late(84)
        self.hint("Pull the noodles out of the soup!", "Grab them, then sail away.")
        self.float_in("noodle_nest", 220, 230, True)
        self.float_in("noodle_nest", 430, 200, True)
        yield from self.late(68)
        for x in (210, 420):
            self.float_in("tofu", x, random.uniform(200, 232), True)
        yield from self.late(52)
        self.chilies, self.many = self.spicy(0), MOUTHS[0]
        self.hint("Nobody wants a red chili!", "Sail over it and eat it yourself. It makes you fast.", 7)
        yield from self.late(38)
        self.chilies, self.many = self.spicy(1), MOUTHS[1]
        self.hint("Eggs fly when you squeeze too hard!", "Let one fly into an open mouth.")
        for x in (180, 330, 470):
            self.float_in("egg_one", x, random.uniform(196, 236), True)
            yield 0.4
        yield from self.late(29)
        self.chilies, self.many = self.spicy(2), MOUTHS[2]
        self.hint("The soup boils! Watch the bubbles.", None, 4)
        self.shake(3, 0.6)
        self.sound("bubbles")
        self.run(self.boils())
        self.run(self.lights_up())
        yield from self.late(21)
        yield from self.their_turn()

    def spicy(self, n):
        return max(1, CHILIES[n] - self.lost_rounds)

    def late(self, seconds):
        """Until there's only so much time left, or none at all."""
        yield self.until(lambda: self.clock is None or self.clock < seconds)

    def tell(self, text=None, sub=None):
        self.job, self.more = text or JOB, sub
        self.show()

    def hint(self, text, sub=None, seconds=6, obeyed=None):
        """Says something new for a while, or until he did it, and then what he always does stands there again."""
        self.hints += 1
        self.obeyed = obeyed
        self.tell(text, sub)
        self.after(seconds, self.back_to_it, self.hints)

    def back_to_it(self, n):
        if n == self.hints and self.part == "soup":
            self.obeyed = None
            self.tell()

    def show(self):
        # the number stands in the small line, because a big line that changes fades in again every time
        self.call(self.job, "%d bite%s so far" % (self.score, "" if self.score == 1 else "s") if self.job == JOB else self.more)

    def throws(self):
        """The boy in the letterman jacket still tries to feed himself, and it always goes over his shoulder into the soup."""
        while self.part == "soup":
            f = self.letterman
            if not self.his:
                kind = self.next_food()
                self.his = Actor(kind, 0, 0, shadow=False, kind=kind)
            yield random.uniform(1.0, 1.6) if len(self.good_ones()) > 4 else 0.5
            if self.part != "soup":
                break
            if len(self.good_ones()) > 5 and self.his.kind != "chili_one":
                continue
            f.wiggle()
            self.sound("whoosh")
            food, self.his = self.his, None
            food.layer = "air"
            x, y = self.free_spot()
            if chance(0.25):
                f.say("Too hot!" if food.kind == "chili_one" else random.choice(["Almost!", "So close!", "One more time."]), 1.2)
            yield food.toss(x, y, 0.8, 70)
            kind = food.kind
            food.remove()
            self.float_in(kind, x, y, True)
        if self.his:
            self.his.remove()
            self.his = None

    def good_ones(self):
        return [f for f in self.foods if f.kind != "chili_one"]

    def next_food(self):
        if sum(1 for f in self.foods if f.kind == "chili_one") < self.chilies and chance(0.45):
            return "chili_one"
        kinds, left = ["dumpling"], self.clock or 100
        if left < 84:
            kinds += ["noodle_nest", "dumpling"]
        if left < 68:
            kinds += ["tofu", "gimbap_one"]
        if left < 38:
            kinds += ["egg_one", "egg_one"]
        here = [f.kind for f in self.foods]
        fresh = [k for k in kinds if k not in here]
        return random.choice(fresh or kinds)

    def free_spot(self):
        """Somewhere in the soup where nothing is, and not right under him."""
        best, far = (320, 216), -1
        for i in range(8):
            a, r = random.uniform(0, 2 * math.pi), random.uniform(0.2, 0.82)
            x, y = SX + SW * r * math.cos(a), SY + SD * r * math.sin(a)
            d = min([abs(f.x - x) + abs(f.y - y) * 2 for f in self.foods] + [abs(self.boat.x - x)])
            if d > far:
                best, far = (x, y), d
        return best

    def float_in(self, kind, x, y, splash=False):
        food = Actor(kind if kind == "noodle_nest" else kind + "_in", x, y, shadow=False, joint="bottom", kind=kind, vx=random.uniform(-6, 6), vy=random.uniform(-2, 2), bobs=random.uniform(0, 6))
        self.foods.append(food)
        if splash:
            self.splash(x, y, 6)
        return food

    def adrift(self, n):
        """Drops of oil and three leaves. They lie flat on the soup and go wherever it goes."""
        a, much = n * 2.4, math.sqrt((n + 0.5) / 17) * 0.86
        x, y = SX + SW * much * math.cos(a), SY + SD * much * math.sin(a)
        name = "leaf%d" % (n // 5) if n in (2, 7, 12) else "oil%d" % (n % 8)
        return Actor(name, x, 344, z=344 - y, layer="floor", shadow=False, over=x, row=y, vx=0, vy=0, sways=random.uniform(0, 6), nth=n)

    def splash(self, x, y, many=8):
        self.burst("drops", (x, y), many)

    # ---- mouths

    def opens(self, f, seconds=9):
        f.wants = seconds + 2 * self.lost_rounds
        f.hop(10)

    def shuts(self, f, why="sigh"):
        f.wants = 0
        f.rests = random.uniform(0.5, 1.2)
        if why == "sigh":
            f.sad = 0.8

    def hungry(self, dt):
        self.steps += 1
        dt *= 3                                                 # two of them each time, that's plenty and a school laptop likes it
        for f in self.friends[self.steps % 3::3]:
            f.chews, f.rests, f.sad, f.burning = max(0, f.chews - dt), max(0, f.rests - dt), max(0, f.sad - dt), max(0, f.burning - dt)
            x, y = f.home
            lean = 0
            if f.wants:
                f.wants -= dt
                near = clamp(1 - (abs(self.tip[0] - x) + abs(self.tip[1] - y + 40)) / 200, 0, 1)
                lean = clamp((self.tip[0] - x) / 10, -10, 10) * near
                f.y = round(y - abs(math.sin(self.time * 7 + x)) * (3 if f.wants > 2.5 else 6))
                if f.wants <= 0:
                    self.shuts(f)
            else:
                f.y = round(y + 3 * min(1, f.sad * 3))
            if f.reaches > 0:
                f.face = "east" if f.way > 0 else "west"
            elif not f.looks:                                   # the ones in the back look after him
                f.face = "south-west" if self.boat.x < x - 90 else "south-east" if self.boat.x > x + 90 else "south"
            f.x, f.angle = round(x + lean * 0.5), round(lean + (math.sin(self.time * 22) * 3 if f.chews else 0))
            wide = f.wants > 0 or f.burning                     # only somebody hungry, or nobody knows who to feed
            o = f.wide_open
            o.lit = bool(self.carry) and f is self.eater        # the sticks point at this one
            o.x, o.y, o.angle, o.alpha, f.alpha = f.x, f.y, f.angle, 1 if wide else 0, 0 if wide else 1
        if self.part == "soup" and self.clock and sum(1 for f in self.friends if f.wants) < self.many:
            free = [f for f in self.friends if not f.wants and not f.rests and not f.chews and not f.burning and (f is not self.letterman or self.many > 2)]
            if free:
                self.opens(random.choice(free))

    def fed(self, f, food, count=1):
        self.shuts(f, "yum")
        f.chews = CHEWS
        f.hop(12)
        name = FOODS[food][0]
        self.given += count
        self.slips = max(0, self.slips - 1)
        self.count(count, (f.x + 34, f.y - 14), name if name not in self.named else None)
        if name not in self.named:
            self.named.append(name)
        self.burst("hearts", (f.x, f.y - 62), 3)
        if f is self.letterman and not self.finally_:
            self.finally_ = True
            f.say("Finally!", 1.6)

    def burns(self, f):
        """A chili for somebody else. Fire comes out, and it blows the spoon to the other side."""
        self.shuts(f, None)
        self.streak = 0
        self.burned += 1
        self.score = max(0, self.score - COSTS)
        self.float("-%d" % COSTS, (f.x + 34, f.y - 14), "bad")
        if self.job == JOB:
            self.show()
        if "headscarf" in f.picture:                            # she's seen that trick before
            f.wiggle()
            f.say("Nice try!", 1.4)
            self.sound("huh")
            return
        f.burning = 1.3
        f.say("Hot! Hot!", 1.2)
        self.sound("whoosh")
        self.shake(3, 0.3)
        way = side(self.boat.x - f.home[0])
        self.vx, self.vy, self.rocks = way * 280, 50, 8
        self.run(self.breathes(f, way))

    def breathes(self, f, way):
        """Four flames one behind the other, each one a bit bigger, down over the soup."""
        flames = [Actor("fire_breath", f.x, f.y, shadow=False, layer="air", joint="right") for n in range(4)]
        while f.burning > 0.1:
            far = min(1, (1.3 - f.burning) * 5)
            for n, flame in enumerate(flames):
                a = math.radians(24 + 5 * math.sin(self.time * 19 - n))
                flame.x, flame.y = f.x + way * (8 + n * 25 * far * math.cos(a)), f.y - 38 + n * 25 * far * math.sin(a)
                flame.angle = (180 + 24 if way > 0 else -24) + 7 * math.sin(self.time * 31 + n * 2)
                flame.scale = (0.7 + 0.2 * n) * (0.9 + 0.2 * math.sin(self.time * 27 + n))
            if chance(0.4):
                self.burst("sparks", (f.x + 90 * way * far, f.y + 6), 3)
            yield
        for flame in flames:
            flame.remove()

    def count(self, n, at, text=None):
        if (self.score + n) // 10 > self.tens:
            self.tens = (self.score + n) // 10
            self.cheer(self.friends, 0.9)
        self.score += n
        self.streak += 1
        self.float(text or "+%d" % n, at, "good")
        self.sound("right")
        if self.job == JOB:
            self.show()

    def oops(self, at, why):
        """Dropped or squashed. He reads what was wrong, and only somebody who keeps on doing it loses a bite."""
        if self.part != "soup" or not self.clock:
            return
        self.streak = 0
        self.slips = min(5, self.slips + 1)                     # whoever drops a lot gets a bit more time for it
        self.sound("huh")
        costs = self.score and self.slips > FREE
        self.float("%s -1" % why if costs else why, (clamp(at[0], 90, 550), at[1]), "bad")
        if costs:
            self.score -= 1
            if self.job == JOB:
                self.show()

    # ---- the chopsticks

    def lays(self, stick, kind, x, y, angle, long):
        """Puts a stick so that its thin end is at (x, y). angle goes clockwise, and 0 points to the right."""
        n = int(clamp(round((long - SHORT) / STEP), 0, (TIPS if kind == "tip" else MANY) - 1))
        long, a = SHORT + STEP * n, math.radians(angle)
        stick.picture = "%s%d" % (kind, n)
        stick.x, stick.y, stick.angle, stick.alpha = x - long * math.cos(a), y - long * math.sin(a), angle, 1

    def paws(self):
        return self.boat.x + 33 * self.turning, self.boat.y - 41 + self.deep * 0.5

    def holds(self, dt):
        """Hold Space and they close, let go and they open slowly. What's between them gets squashed."""
        squeezes = (self.held("space") or self.mouse_down) and self.part == "soup"
        self.grip = min(1, self.grip + dt / CLOSES * (SOFTLY if self.carry and FOODS[self.carry.kind][2] < 1 else 1)) if squeezes else max(0, self.grip - dt / OPENS)
        food = self.carry
        # sticks that are still shut can't take anything, so he has to let go once in between
        self.shut = squeezes and (self.shut or self.had and not food)
        self.had = food
        px, py = self.paws()
        it = self.in_front() if self.part == "soup" and not food else None
        up, long, behind = -21, LONG, 1
        if it and (it.x - self.boat.x) * self.way > 0:
            up, long = -math.degrees(math.atan2(it.y - 9 - py, max(8, (it.x - px) * self.way))), max(30, math.sqrt((it.x - px) ** 2 + (it.y - 9 - py) ** 2))
        elif it and squeezes and self.may_sail and not self.shut and self.go[0] * self.way <= 0:
            self.way = -self.way                                # there's only something behind him, so he turns around
        elif food:
            up, long, behind = self.reaches(food, px, py)
        goal = up if self.way > 0 else 180 - up
        self.aimed += clamp((goal - self.aimed) * 10, -680, 680) * dt
        a = math.radians(self.aimed)
        self.long += clamp((long - self.long) * 13, -560, 560) * dt
        self.behind += clamp((behind - self.behind) * 9, -6, 6) * dt
        self.tip = px + self.long * math.cos(a), py - self.long * math.sin(a)
        wide = (5 + 9 * (1 - self.grip) if not food else 5 + 5 * (1 - self.grip)) * (1 if math.cos(a) >= 0 else -1)
        for n, s in enumerate(self.sticks):
            if self.part != "soup":
                s.alpha = 0
                continue
            # one lies still and the other one closes. what he doesn't need in front of him sticks out behind him
            out = -self.aimed - (wide if n == 0 else -3 * (1 if math.cos(a) >= 0 else -1))
            back = math.radians(out)
            self.lays(s, "stick", px + self.long * math.cos(back), py + self.long * math.sin(back) + (2 if n else -4), out, self.long + self.behind * max(0, 134 - self.long))
        for s in self.sticks:
            s.lit = not food and self.part == "soup"                                    # dark sticks on dark soup, and the tips are what he grabs with
        for f in self.foods:
            f.lit = f is it
        if food:
            self.grips(food, dt)
        elif it:
            if self.shut:
                self.stuck += dt
                if self.stuck > 1:
                    self.stuck = -9
                    self.hint("Let go first, then grab the next one.", None, 4, lambda: not self.shut)
            elif self.grip >= FOODS[it.kind][1] and abs(self.tip[0] - it.x) + abs(self.tip[1] - it.y + 9) < 22:
                if abs(self.vx) < self.calm:
                    self.takes(it)
                elif self.time > self.skids:
                    self.knocks(it)
        if self.obeyed and self.obeyed():
            self.back_to_it(self.hints)                         # an old line never says something else than the key under him
        self.shows_grip(food)
        self.shows_flight(food)

    def knocks(self, food):
        """Nobody picks anything up at full speed. The sticks only knock it away, so he has to let go of the arrow and glide."""
        self.skids = self.time + 0.5
        self.fast_ones += 1
        food.vx = clamp(self.vx * 0.55, -110, 110)
        food.hop(12)
        self.splash(food.x, food.y, 5)
        if self.fast_ones in (1, 4):
            self.hint("Too fast! Stop sailing, then grab it." if not self.mousing else "Too fast! Wait until the spoon is slow.", None, 3, lambda: self.carry or self.shut)

    def in_front(self):
        """What the sticks reach for: whatever's closest in front of him. Only when there's nothing it can be behind him."""
        near = []
        for n, f in enumerate(self.foods):
            far = (f.x - self.boat.x) * self.way
            if NEAR < abs(far) < FAR and abs(f.y - self.boat.y) < NEXT_TO:
                near.append((abs(abs(far) - 100) + 2 * abs(f.y - self.boat.y) - (40 if f.lit else 0) + (200 if far < 0 else 0) + (SHY if f.kind == "chili_one" else 0), n))
        return self.foods[min(near)[1]] if near else None

    def reaches(self, food, px, py):
        """With food in them the sticks point at an open mouth, and when it's close enough they go all the way there."""
        if food.kind == "noodle_nest" and self.pull_x is not None:
            self.eater = None
            return 8, LONG, 1
        f = self.eater = self.next_mouth(px, py)
        if not f:
            return 14, CARRY, 1
        across, up = f.x - px, py - f.y + 40
        far = math.sqrt(across * across + up * up)
        if abs(f.home[0] - self.boat.x) > 14 and far < 230:     # he looks at whoever he feeds, also when he backs up
            self.way = side(f.home[0] - self.boat.x)
        across *= self.way
        if far < REACH:
            return math.degrees(math.atan2(up, across)), far, 0
        return clamp(math.degrees(math.atan2(up, max(30, across))), 0, 50), CARRY, 1

    def next_mouth(self, px, py):
        """The closest open mouth. One he's sailing to counts as closer."""
        go, best, least = self.go[0], None, 9999
        for f in self.friends:
            if f.wants:
                across, down = f.home[0] - px, f.home[1] - 40 - py
                far = math.sqrt(across * across + down * down) - (70 if go * across > 0 else 0) - (30 if f is self.eater else 0)
                if far < least:
                    best, least = f, far
        return best


    def takes(self, food):
        self.foods.remove(food)
        self.carry, self.loose, self.tight, food.picture, self.may_sail = food, 0, 0, food.kind, True
        food.lit, food.layer = False, "air"
        self.sound("plop")
        self.burst("drops", (food.x, food.y), 5)
        self.pull_x = food.x if food.kind == "noodle_nest" else None
        self.pull_y = food.y
        if food.kind == "tofu" and not self.steps_with("tofu"):
            self.hint("Tofu is soft! Don't squeeze too hard.", "Tap it, and keep the needle in the green.", 5)
        elif food.kind == "chili_one":
            self.hint("Drop that chili!", "Let go of Space.", 3, lambda: self.carry is not food)

    def steps_with(self, kind):
        """True when he had one of these before."""
        had = kind in self.named
        self.named.append(kind)
        return had

    def grips(self, food, dt):
        name, low, high = FOODS[food.kind]
        wrong = self.grip < low or self.grip > high
        shake = random.uniform(-2, 2) if wrong else 0
        food.x, food.y, food.z = self.tip[0] + shake, self.tip[1] + 11, 0
        food.angle = (self.aimed - 90) * -0.12 + shake * 4
        if food.kind == "noodle_nest" and self.pull_x is not None:
            return self.pulls(food, dt)
        self.loose = self.loose + dt if self.grip < low else 0
        self.tight = self.tight + dt if self.grip > high else 0
        if wrong and self.time > self.squeaks:
            self.squeaks = self.time + 0.16
            self.sound("squeak")
        if self.loose > self.waiting + self.slips * 0.1:
            self.lets_go(food)
        elif self.tight > self.waiting + self.slips * 0.1:
            self.bursts(food)
        else:
            for f in self.friends:
                if f.wants and math.sqrt((self.tip[0] - f.x) ** 2 + (self.tip[1] - f.y + 40) ** 2) < BITE:
                    kind, self.carry, self.grip = food.kind, None, min(self.grip, 0.1)
                    food.fly_into(f.wide_open, 0.12, 4)
                    if kind == "chili_one":
                        self.burns(f)
                        break
                    self.fed(f, kind, 2 if kind == "noodle_nest" else 1)
                    if kind == "noodle_nest":
                        self.sound("slurp")
                        self.vx += clamp((f.x - self.boat.x) * 2, -160, 160)
                    break

    def pulls(self, food, dt):
        """Noodles get longer and longer, and then they come off."""
        far = abs(self.boat.x + self.way * 140 - self.pull_x) + 1.4 * abs(self.boat.y - self.pull_y)
        self.vx *= 1 - 2.2 * dt
        self.vy *= 1 - 2.2 * dt
        for n, t in enumerate(self.threads):
            t.alpha = 1
            sag = 5 * math.sin(self.time * 9 + n)
            t.points = [(self.pull_x - 8 + 8 * n, self.pull_y - 3), ((self.pull_x + food.x) / 2 + sag, (self.pull_y + food.y) / 2 + 8 - n * 3), (food.x - 4 + 4 * n, food.y - 6)]
        if self.grip < FOODS["noodle_nest"][1]:
            self.loose += dt
            if self.loose > self.waiting + self.slips * 0.1:
                self.lets_go(food)
        elif far > 74:
            self.pull_x = None
            self.splash(food.x, food.y, 10)
            self.vx += self.way * -60
            self.no_threads()

    def no_threads(self):
        for t in self.threads:
            t.alpha = 0

    def lets_go(self, food):
        """Too loose, and it falls back into the soup. Nobody minds that with a chili."""
        if food.kind != "chili_one":
            self.oops((food.x, food.y - 20), "Dropped it!")
        self.carry = None
        self.no_threads()
        self.run(self.falls(food, food.x, self.boat.y))

    def falls(self, food, x, y, seconds=0.35):
        kind = food.kind
        x, y = self.into(x, y)
        yield food.toss(x, y, seconds, 12)
        food.remove()
        if self.part == "soup":
            self.float_in(kind, x, y, True)
        else:
            self.splash(x, y, 6)

    def bursts(self, food):
        """Too tight. Tofu breaks, the middle of the gimbap pops out, and an egg flies."""
        kind, self.carry = food.kind, None
        self.sound("pop")
        self.shake(2, 0.15)
        x, y = food.x, food.y
        if kind in ("tofu", "gimbap_one"):
            self.oops((x, y - 20), "Too hard!")
        if kind in ("tofu_half", "gimbap_ring"):
            food.remove()
            self.burst("smoke", (x, y), 6)
        elif kind == "tofu":
            food.remove()
            for way in (-1, 1):
                half = Actor("tofu_half", x + 6 * way, y, layer="air", shadow=False, kind="tofu_half", flip=way > 0)
                self.run(self.falls(half, x + 26 * way, self.boat.y + 8 * way, 0.4))
        elif kind == "gimbap_one":
            food.picture = food.kind = "gimbap_ring"
            self.run(self.falls(food, x, self.boat.y))
            self.run(self.gulps(Actor("gimbap_mid", x, y, layer="air", shadow=False)))
        elif kind == "egg_one":
            self.run(self.zooms(food))

    def gulps(self, bit):
        yield bit.toss(self.boat.x + 14 * self.way, self.boat.y - 44, 0.6, 60)
        bit.remove()
        self.thor.pop(1.1)
        self.sound("gulp")
        self.float("Mmm!", (self.boat.x, self.boat.y - 82))

    def leaves(self):
        """How fast an egg leaves the sticks, across and down."""
        a = math.radians(self.aimed + 7 * self.way)
        return FLIES * math.cos(a), -FLIES * math.sin(a)

    def shows_flight(self, food):
        """With an egg he sees where it would fly."""
        on = food and food.kind == "egg_one" and self.long < CARRY + 8
        self.flight.alpha = 0.75 if on else 0
        if not on:
            return
        vx, vy = self.leaves()
        points = []
        for n in range(1, 10):
            t = n * 0.055
            x, y = self.tip[0] + vx * t, self.tip[1] + vy * t + 210 * t * t
            if y > 250:
                break
            points += [(round(x), round(y)), (round(x + vx * 0.012), round(y + (vy + 420 * t) * 0.012)), None]
        self.flight.points = points

    def zooms(self, egg):
        """It goes right along the sticks. When there's an open mouth in the way, that counts three."""
        vx, vy = self.leaves()
        self.sound("whoosh")
        egg.y -= 11
        while -20 < egg.x < 660 and egg.y < 262:
            egg.x += vx * self.dt
            egg.y += vy * self.dt
            vy += 420 * self.dt
            egg.angle += 700 * self.dt
            for f in self.friends:
                if f.wants and "headscarf" not in f.picture and abs(egg.x - f.x) < 24 and abs(egg.y - f.y + 40) < 26:
                    egg.remove()
                    self.freeze(0.08)
                    self.float("Right in!", (f.x, f.y - 40), "good")
                    self.fed(f, "egg_one", 3)
                    return
            if vy > 0 and egg.y > 190 and self.inside(egg.x, egg.y):
                break
            yield
        x, y = self.into(clamp(egg.x, 90, 550), clamp(egg.y, 180, 250))
        egg.remove()
        self.oops((x, y - 20), "Missed!")
        self.float_in("egg_one", x, y, True).vx = clamp(vx * 0.3, -90, 90)

    def shows_grip(self, food):
        """A thin arc over the food: too loose, just right, too tight."""
        on = food and food.kind != "chili_one" and (food.kind != "noodle_nest" or self.pull_x is not None)
        for g in self.gauge + [self.needle]:
            g.alpha = 1 if on else 0
        if not on:
            return
        name, low, high = FOODS[food.kind]
        x, y, r = food.x, food.y - 12, 31
        spot = lambda v, far=r: (x + far * math.cos(math.pi * (1.15 + 0.7 * v)), y + far * math.sin(math.pi * (1.15 + 0.7 * v)))
        for g, (a, b) in zip(self.gauge, ((-0.02, 1.02), (0, low), (low, min(1, high)), (min(1, high), 1))):
            g.points = [spot(a + (b - a) * n / 8) for n in range(9)] if b > a else []
        self.needle.points = [spot(self.grip, r - 7), spot(self.grip, r + 5)]

    def helps(self, dt):
        """The key he needs next, under the spoon or under the food. Once he knows it, only when he waits or it goes wrong."""
        b, food, part = self.boat, self.carry, self.part
        squeezes, sails = self.held("space") or self.mouse_down, self.go[0] or self.go[1]
        self.idle = 0 if sails or squeezes and not food and not self.shut else self.idle + dt
        new, key, word, now = self.given < 4 or self.lost_rounds and self.given < 8, None, "", True
        squeeze = "mouse" if self.mousing else "space"
        x, y = b.x, max(b.y + 46, 272)                          # down there it covers nothing he wants
        if part == "soup" and food and food.kind == "chili_one":
            key, word = squeeze, "Let go"
        elif part == "soup" and food:
            low, high = FOODS[food.kind][1:]
            soft = high < 1
            if squeezes and soft and self.grip > low + (high - low) * 0.6:
                key, word = squeeze, "Let go"
            elif not squeezes and self.grip < low + (min(high, 1) - low) * 0.35:
                key, word = squeeze, "Hold on"
            elif self.pull_x is not None and food.kind == "noodle_nest":
                key, word = "right" if self.pull_x < 320 else "left", "Pull"
            elif self.eater and (new or self.idle > 1.5) and not self.mousing:
                across = self.eater.home[0] - b.x
                if abs(across) > 80:
                    key, word, now = "right" if across > 0 else "left", "Sail", not sails
                elif self.long < CARRY + 10:
                    key, word = "up", "Sail"
        elif part == "soup":
            it = next((f for f in self.foods if f.lit), None)
            if self.shut:
                key, word = squeeze, "Let go"
            elif it and (new or self.idle > 1.5) and it.kind != "chili_one":
                key, word, now = squeeze, "Hold", abs(self.vx) < self.calm
                x, y = it.x, it.y + 36
            elif not it and self.may_sail and (new or self.idle > 1.5) and not self.mousing:
                good = self.good_ones()
                if good:
                    f = good[min((abs(f.x - b.x) + 2 * abs(f.y - b.y), n) for n, f in enumerate(good))[1]]
                    if abs(f.y - b.y) >= NEXT_TO and abs(f.x - b.x) < FAR:
                        key = "down" if f.y > b.y else "up"
                    else:
                        key = "right" if f.x > b.x else "left"
                    word, now = "Sail", not sails
                    if abs(f.x - x) < 64 and abs(f.y - y) < 24:       # not on top of the food it's about
                        x = f.x + (80 if f.x < 320 else -80)
        elif part == "mouth" and not self.mousing:
            good = [o for o in self.offers if o.kind != "chili_one"]
            if good and (self.gotten < 3 or self.idle > 1.5):
                o = good[min((abs(o.spot[0] - b.x), n) for n, o in enumerate(good))[1]]
                if abs(o.spot[0] - b.x) > 26:
                    key, word = "right" if o.spot[0] > b.x else "left", "Sail"
                elif abs(o.spot[1] - b.y) > 15:
                    key, word = "down" if o.spot[1] > b.y else "up", "Sail"
        self.plate.x, self.plate.y = clamp(x, 60, 580), clamp(y, 200, 300)
        self.plate.show(key, word, now)

    # ---- the spoon

    def click(self, x, y, thing):
        pass

    def inside(self, x, y, much=1.0):
        return ((x - SX) / SW) ** 2 + ((y - SY) / SD) ** 2 < much

    def into(self, x, y):
        """The closest place to it that's still in the soup."""
        far = math.sqrt(((x - SX) / SW) ** 2 + ((y - SY) / SD) ** 2)
        return (x, y) if far < 0.95 else (SX + (x - SX) * 0.95 / far, SY + (y - SY) * 0.95 / far)

    def steers(self):
        """Where he wants to go: the arrow keys, or the tips of the sticks go to the mouse."""
        ax, ay = self.arrows
        if ax or ay:
            self.mousing = False
        elif self.mouse and (self.mouse_moved or self.mouse_down):
            self.mousing = True
        if not self.mousing or not self.mouse:
            return ax, ay
        mx, my = self.mouse
        dx = mx - self.boat.x
        if self.part != "soup":
            return clamp(dx / 40, -1, 1), clamp((my + 6 - self.boat.y) / 14, -1, 1) if my > 160 else 0
        if abs(dx) > 50 and not self.carry:
            self.way = side(dx)
        if self.carry and self.pull_x is None:                  # close enough to reach it is enough
            return clamp((dx - clamp(dx, -70, 70)) / 30, -1, 1), clamp((max(my, 188) + 6 - self.boat.y) / 14, -1, 1)
        return clamp((dx - self.way * 105) / 40, -1, 1), clamp((my + 6 - self.boat.y) / 14, -1, 1)

    def sails(self, dt):
        """It speeds up slowly and glides on, and bumps softly into the rim. The fuller he is, the slower it gets."""
        ax, ay = self.go if self.may_sail else (0, 0)
        if self.part == "over":
            ax = ay = 0
        if ax and self.arrows[0] and not self.eater and self.pull_x is None and self.may_sail:
            self.way = side(ax)
        fast = HOT if self.hot > 0 else LOADED if self.carry else FAST - self.deep * 2.2
        ease = 3.6 if ax or ay else 1.6
        self.vx += (ax * fast - self.vx) * min(1, ease * dt)
        self.vy += (ay * fast * 0.45 - self.vy) * min(1, (ease + 1) * dt)
        b = self.boat
        x, y = b.x + self.vx * dt, b.y + self.vy * dt
        w, d = SW - 34, SD - 12
        if ((x - SX) / w) ** 2 + ((y - SY - 6) / d) ** 2 > 1:
            if abs(self.vx) + abs(self.vy) > 60:
                self.sound("bump")
                self.rocks = 7
                self.grip = max(0, self.grip - 0.12)            # that shakes what's in the sticks
            a = math.atan2((y - SY - 6) / d, (x - SX) / w)
            x, y = SX + w * math.cos(a), SY + 6 + d * math.sin(a)
            self.vx, self.vy = self.vx * -0.35, self.vy * -0.35
        b.x, b.y = x, y
        self.turning += clamp((self.way - self.turning) * 10, -7, 7) * dt
        self.rocks = max(0, self.rocks - dt * 9)
        b.flip = self.turning < 0
        tilt = clamp(self.vx / 26, -9, 9) + self.rocks * math.sin(self.time * 14)
        b.angle = tilt * 0.6
        b.z = 1.5 * math.sin(self.time * 2.4)
        b.picture = "spoon%d" % min(8, self.deep / 8)
        self.thor.x, self.thor.y, self.thor.z = x - (12 * self.turning if self.part == "soup" else 0), y + 0.4, max(0, 12 - self.deep) + b.z
        self.thor.flip, self.thor.angle = self.turning < 0, -tilt * 0.5
        if self.part == "soup":
            self.thor.picture = "rows4" if self.grip > 0.1 else "rows3"
        self.lamp.x, self.lamp.y = x - 100 * self.turning, y - 66 + self.deep
        self.waves += abs(self.vx) * dt
        if self.waves > 26:
            self.waves = 0
            self.burst("drops", (x - 46 * side(self.vx), y), 1)
        # a chili that lies in his way goes right into his mouth
        for f in self.foods:
            if f.kind == "chili_one" and self.part == "soup" and abs(x - f.x) < 46 and abs(y - f.y) < 17:
                self.foods.remove(f)
                f.fly_into(self.thor, 0.12, 10)
                self.eats_chili(3)
                break
        fire = self.fire
        fire.alpha = 1 if self.hot > 0 and self.part != "over" else 0
        if fire.alpha:
            fire.x, fire.y, fire.angle = x + 24 * self.turning, y - 47, (0 if self.way < 0 else 180) + 6 * math.sin(self.time * 31)
            fire.scale = 0.9 + 0.25 * math.sin(self.time * 23)
            if chance(0.2):
                self.burst("sparks", (x + 60 * self.way, y - 50), 3)

    def eats_chili(self, seconds):
        self.hot = seconds
        self.sound("gulp")
        self.sound("whoosh")
        self.float("Hot! Hot! Hot!", (self.boat.x, self.boat.y - 84), "bad")

    def floats(self, dt):
        """What's in the soup drifts, bobs, and gets pushed by the spoon. Eggs roll and bounce."""
        dt *= 2
        for f in self.foods[self.steps % 2::2]:
            f.bobs += dt * 2.6
            f.z = round(1.5 * math.sin(f.bobs) - 2)
            slick = f.kind == "egg_one"
            near = self.boat.x - f.x
            if abs(near) < 62 and abs(self.boat.y - f.y) < 15 and f.kind != "chili_one":
                f.vx -= side(near) * (260 if slick else 130) * dt * (1 - abs(near) / 90)
            if slick and abs(f.vx) < 26:
                f.vx += side(f.vx) * 20 * dt
            f.vx *= 1 - (0.25 if slick else 0.9) * dt
            f.vy *= 1 - 0.9 * dt
            f.x += f.vx * dt
            f.y += f.vy * dt
            if slick:
                f.angle = 14 * math.sin(f.x / 9)
            if not self.inside(f.x, f.y, 0.92):
                f.x, f.y = self.into(f.x, f.y)
            if not self.inside(f.x, f.y, 0.8):
                f.vx -= (f.x - SX) / SW * 90 * dt * (6 if slick else 1)
                f.vy -= (f.y - SY) / SD * 60 * dt
                if slick and (f.x - SX) * f.vx > 0:
                    f.vx *= -0.8

    def drifts(self, dt):
        """The drops and the leaves. A quarter of them moves in every step, and nobody sees that."""
        b, dt = self.boat, dt * 4
        for d in self.drift[self.steps % 4::4]:
            across, down = d.over - b.x, d.row - b.y
            far = math.sqrt(across * across / 4 + down * down * 2.2)
            if far < 34:
                push = (1 - far / 34) * (90 + abs(self.vx) * 2.2)
                d.vx += side(across) * push * dt * (1.4 if across * self.vx > 0 else 0.7)
                d.vy += side(down) * push * dt * 0.45
            other = self.drift[(self.steps // 4 + d.nth) % len(self.drift)]     # one of the others in every step is enough
            if other is not d and abs(other.over - d.over) < 34 and abs(other.row - d.row) < 12:
                d.vx += side(d.over - other.over) * 5
                d.vy += side(d.row - other.row) * 2
            d.vx += (11 * (d.row - SY) / SD + 4 * math.sin(self.time * 0.4 + d.sways) - d.vx) * 1.1 * dt
            d.vy += (-2.6 * (d.over - SX) / SW - d.vy) * 1.3 * dt
            if not self.inside(d.over, d.row, 0.74):
                d.vx -= (d.over - SX) / SW * 70 * dt
                d.vy -= (d.row - SY) / SD * 40 * dt
            d.over += d.vx * dt
            d.row += d.vy * dt
            d.x, d.z = round(d.over), 344 - round(d.row)
        self.wish -= dt / 4
        if self.wish < 0:
            self.wish = random.uniform(5, 9)
            self.run(self.shooting_star())
        if self.steps % 3:
            return
        dt *= 0.75
        self.moon.picture = "moonpath%d" % (self.time * 5 % 8)
        for p in list(self.lamps):
            p.y -= p.up * dt
            p.x += 6 * math.sin(self.time * 0.7 + p.sways) * dt
            p.alpha = clamp((250 - p.y) / 40, 0, 1) * clamp((p.y + 12) / 30, 0, 1)
            if p.y < -12:
                self.lamps.remove(p)
                p.remove()
        # the boy in the jacket still holds his piece up, over his own shoulder
        f, up = self.letterman, 96 + 4 * math.sin(self.time * 3)
        seen = 1 if self.part == "soup" and not f.wants and not f.chews and not f.burning else 0
        hx, hy = self.reach(f, math.radians(190 + 4 * math.sin(self.time * 3)), -1) if seen else (f.x, f.y)
        for n, s in enumerate(self.own):
            s.x, s.y, s.angle, s.alpha = hx + 3, hy + 9 + 3 * n, -up + (4 if n else -4), seen
        if self.his:
            self.his.x, self.his.y, self.his.alpha = hx + 116 * math.cos(math.radians(up)), hy + 19 - 116 * math.sin(math.radians(up)), seen
        for f in self.friends:                                  # whoever holds nothing takes their arm down
            f.reaches -= dt
            if f.reaches <= 0 and f.arm.alpha:
                f.arm.alpha = 0

    def leaves_a_wake(self, dt):
        b, w, fast = self.boat, self.wake, abs(self.vx)
        w.picture = "wake%d" % (self.time * 9 % 4)
        w.x, w.z, w.angle = b.x + 52 * side(self.vx), 346 - b.y + 1, 0 if self.vx > 0 else 180
        w.alpha += (clamp((fast - 30) / 110, 0, 0.9) - w.alpha) * min(1, 6 * dt)

    # ---- the sky

    def lights_up(self):
        """Paper lanterns come up out of the clouds behind everybody. First a few, and at the end the whole sky is full of them."""
        while self.part != "over" or self.time < self.full_at + 6:
            if len(self.lamps) < (4 if self.part == "soup" else 13):
                x = random.uniform(20, 620)
                p = Actor("lantern_l", x, 250, layer="floor", shadow=False, alpha=0, swings=4, up=random.uniform(16, 27), sways=random.uniform(0, 6), shines=34 if len(self.lamps) % 3 == 0 else 0)
                self.lamps.append(p)
            yield 1.6 if self.part == "soup" else 0.45

    def shooting_star(self):
        x, y, way = random.uniform(60, 560), random.uniform(6, 34), side(random.uniform(-1, 1))
        star = Line([], "#fff6d8", 2, layer="floor", y=100, x=0)
        for n in range(26):
            a, b = x + way * n * 7, y + n * 1.9
            star.points = [(round(a - way * 24), round(b - 6.5 - 100)), (round(a), round(b - 100))]
            star.alpha = math.sin(math.pi * (n + 1) / 27)
            yield
        star.remove()

    # ---- it boils

    def boils(self):
        """Bubbles come up all over, and they don't stop before the end."""
        while self.part != "over":
            if chance(0.8):
                self.run(self.bubble())
            yield random.uniform(0.3, 0.6)

    def bubble(self):
        a, r = random.uniform(0, 2 * math.pi), random.uniform(0.1, 0.8)
        x, y = SX + SW * r * math.cos(a), SY + SD * r * math.sin(a)
        b = Actor("broth_bubble", x, y, shadow=False, joint="bottom", scale=0.2)
        yield b.grow(1.1, 0.8)
        b.remove()
        self.burst("drops", (x, y - 8), 9)
        self.burst("smoke", (x, y - 20), 3)
        for f in self.foods + [self]:
            fx, fy = (f.x, f.y) if f is not self else (self.boat.x, self.boat.y)
            far = math.sqrt((fx - x) ** 2 + (2 * (fy - y)) ** 2)
            if far < 95:
                k = (1 - far / 95) * 210
                f.vx += side(fx - x) * k
                f.vy += side(fy - y) * k * 0.3
                if f is self:
                    self.rocks = 9

    # ---- the last part: now they feed him

    def their_turn(self):
        self.part = "mouth"
        self.job = None
        self.call("Now they feed you! Sail under it.", "But not under the chili.")
        if self.carry:
            food, self.carry = self.carry, None
            self.run(self.falls(food, food.x, self.boat.y))
        self.no_threads()
        self.eater = None
        for f in self.friends:
            self.shuts(f, None)
            f.chews = 0
        self.thor.picture = "thor_eats"
        start, self.clock, most = self.time, self.clock and min(self.clock, 21), 0
        while self.time < start + 15.5:
            t = self.time - start
            now = 2 if t < 5 else 3 if t < 9.5 else 5
            if now == 5 and most < 5:
                self.call("All of them at once!", None)
            most = now
            if len(self.offers) < most:
                self.run(self.offer(3 if t < 3 else 2.6 if most < 5 else 2.2))
            yield 0.25 if t < 9.5 else 0.14
        yield from self.last_bite()
        yield from self.under()

    def reach(self, f, a, way):
        """An arm comes out from behind somebody who stands sideways. Gives back where the hand is."""
        f.reaches, f.way, f.face = 0.15, way, "east" if way > 0 else "west"
        x, y = f.home[0] + 3 * way, f.home[1] - 31
        arm = f.arm
        arm.x, arm.y, arm.z, arm.angle, arm.alpha = x, f.home[1] - 1, f.home[1] - 1 - y, math.degrees(a), 1
        return x + 18 * math.cos(a), y + 18 * math.sin(a)

    def holds_out(self, f, parts, x, y, out):
        """Somebody on the rim reaches over the soup. The sticks start in the hand, and the end behind it is behind the arm."""
        way = side(x - f.home[0])
        hx, hy = self.reach(f, math.atan2(y - f.home[1] + 31, x - f.home[0] - 3 * way), way)
        a = math.atan2(y - hy, x - hx)
        tx, ty = hx + (x - hx) * out, hy + (y - hy) * out
        long = math.sqrt((tx - hx) ** 2 + (ty - hy) ** 2)
        for n in range(2):
            turn = math.degrees(math.atan2(2 if n else -2, max(long, 40)))      # both of them end in the hand, however long they are
            self.lays(parts[n], "tip", tx, ty + 3 * n, math.degrees(a) + turn, long)
            self.lays(parts[n + 2], "stick", hx + 29 * math.cos(a), hy + 29 * math.sin(a) + 4 * n - 2, math.degrees(a) + turn, SHORT)
            if long < SHORT - 4:
                parts[n].alpha = 0
        return tx, ty

    def four_sticks(self):
        return [Actor("tip12", 0, 0, joint="left", layer="air", shadow=False, alpha=0) for i in range(2)] + [Actor("stick0", 0, 0, joint="left", shadow=False, alpha=0) for i in range(2)]

    def offer(self, seconds):
        """Somebody holds a piece over the soup with their long sticks, and it's gone after a moment."""
        spots = []
        for f in shuffled([f for f in self.friends if not any(o.whose is f for o in self.offers)]):
            home = f.home[0]
            way = 1 if home < 60 else -1 if home > 580 else side(320 - home) if chance(0.65) else side(home - 320)
            x = clamp(home + way * (random.uniform(100, 140) if home < 60 or home > 580 else random.uniform(36, 92)), 96, 544)
            y = random.uniform(200, 240)
            if abs(x - self.boat.x) > 84 and not any(abs(o.spot[0] - x) < 44 for o in self.offers):
                spots.append((f, x, y))
        if not spots:
            return
        f, x, y = spots[0]
        hot = self.gotten > 2 and chance(0.45) and sum(1 for o in self.offers if o.kind == "chili_one") < (2 if len(self.offers) > 2 else 1)
        kind = "chili_one" if hot else random.choice(["dumpling", "gimbap_one", "tofu", "egg_half"])
        for old in self.foods:
            if old.kind == kind or old.kind == "egg_one" and kind == "egg_half" or not hot and chance(0.3) and old.kind != "chili_one":
                self.foods.remove(old)                          # it comes out of the soup, so that gets emptier bite by bite
                self.splash(old.x, old.y, 5)
                old.remove()
                break
        o = Actor(kind, x, y, z=52, layer="air", shadow=False, whose=f, spot=(x, y), kind=kind)
        ring = Actor("oil0", x, 345, z=345 - y - 5, layer="floor", shadow=False, alpha=0, tint="#ff7050" if hot else None)      # the ring on the soup shows where he has to be
        self.offers.append(o)
        parts = self.four_sticks()
        self.sound("think")
        age, eaten = 0, False
        while age < seconds and self.part == "mouth":
            age += self.dt
            out = min(1, age * 4) if age < seconds - 0.25 else max(0, (seconds - age) * 4)
            tx, ty = self.holds_out(f, parts, x, y - 52 + self.deep * 0.7 + math.sin(self.time * 8 + x) * 1.5, out)
            o.x, o.y, o.z = tx, y, y - ty - 10
            ring.alpha = out * (0.75 + 0.25 * math.sin(self.time * 9))
            ring.scale = 1.25 + 0.12 * math.sin(self.time * 9)
            if abs(self.boat.x - x) < 30 and abs(self.boat.y - y) < 17 and out > 0.7:
                eaten = True
                break
            yield
        self.offers.remove(o)
        ring.remove()
        for s in parts:
            s.remove()
        if eaten and kind == "chili_one":
            o.fly_into(self.thor, 0.1, 6)
            self.score = max(0, self.score - COSTS)
            self.float("-%d" % COSTS, (self.boat.x, self.boat.y - 104), "bad")
            self.eats_chili(1.5)
            self.vx, self.rocks = self.way * 300, 9
            f.say("Oops!", 1)
        elif eaten:
            o.fly_into(self.thor, 0.1, 6)
            self.swallows(1)
            f.hop(12)
        elif self.part == "mouth":
            self.run(self.falls(o, x, y))
        else:
            o.remove()

    def swallows(self, n):
        """Bite after bite his cheeks get fuller and the spoon lies deeper."""
        self.gotten += n
        self.count(n, (self.boat.x, self.boat.y - 90))
        self.deep = min(26, self.deep + 1.5 * n)
        self.rocks = max(self.rocks, 4)
        if self.gotten >= 3:
            self.thor.picture = "thor_glad"
        if self.gotten >= 7:
            self.thor.picture = "thor_full"
        self.thor.pop(1.15)
        self.burst("drops", (self.boat.x, self.boat.y), 4)
        self.sound("gulp")

    def last_bite(self):
        """All six hold one giant dumpling together, and nobody can hold that for long."""
        self.part = "last"
        yield 0.3
        for o in list(self.offers):
            yield self.until(lambda: not self.offers, 0.5)
        self.call("One last bite! Get under it!", None)
        x = 210 if self.boat.x > 320 else 430
        big = self.big = Actor("dumpling_big", x, 226, z=246, layer="air", joint="bottom")
        parts = [(f, self.four_sticks()) for f in self.friends]
        self.many, step, seconds = 0, 0, 3.8
        while step < seconds:
            step += self.dt
            down = min(1, step / 1.1)
            slips = max(0, step - seconds + 0.9)
            x += (46 if x < 320 else -46) * self.dt * down
            big.x, big.z = x + 14 * math.sin(self.time * 2.2), 246 - 168 * (1 - (1 - down) ** 3) - slips * 16
            big.angle = 5 * math.sin(self.time * 3.1) + slips * random.uniform(-6, 6)
            for f, four in parts:
                self.holds_out(f, four, big.x + clamp((f.home[0] - big.x) / 6, -44, 44), 226 - big.z - 18 - 20 * abs(math.sin(f.home[0])), min(1, step * 2.4))
            yield
        self.sound("squeak")
        for f, four in parts:
            for s in four:
                s.remove()
        catches = lambda: abs(self.boat.x - big.x) < 56
        while big.z > 0:
            big.z = max(0, big.z - (300 + (106 - big.z) * 2.4) * self.dt)
            yield
            if 226 - big.z > self.boat.y - 50 and catches():
                break
        if catches():
            self.freeze(0.12)
            self.shake(5, 0.4)
            self.thor.picture = "thor_full"
            big.fly_into(self.thor, 0.18, 4)
            self.swallows(5)
            self.float("The whole thing!", (self.boat.x, self.boat.y - 104), "good")
            self.caught = True
        else:
            self.shake(5, 0.4)
            self.sound("splat")
            self.splash(big.x, 226, 26)
            big.remove()
            self.vx, self.rocks = side(self.boat.x - big.x) * 260, 14
        yield 0.5

    caught, big, burned, may_sail, skids, fast_ones, tens, finally_ = False, None, 0, False, 0, 0, 0, False

    def under(self):
        """One bite too many. The spoon goes under, and everybody fishes him out by his shirt."""
        self.part, self.clock, self.full_at = "over", None, self.time
        self.call()
        self.thor.picture = "thor_full"
        self.thor.say("I'm full.", 1.2)
        yield 1
        self.sound("gulp")
        for n in range(80):
            self.deep = min(66, self.deep + 0.9)
            self.thor.picture = "sinks%d" % clamp((self.deep - 12) / 6, 0, 9)
            if n % 6 == 0:
                self.burst("drops", (self.boat.x + random.uniform(-40, 40), self.boat.y), 3)
            yield
        self.splash(self.boat.x, self.boat.y, 16)
        yield 1
        # four of them get him out by his shirt
        parts = [(f, self.four_sticks()) for f in self.friends[:4]]
        for f, four in parts:
            four[0].layer = four[1].layer = None                # they get hold of the back of his shirt, so the sticks are behind his head
        self.sound("whoosh")
        for step in range(110):
            if step > 30:
                self.deep = max(26, self.deep - 0.8)
                self.thor.picture = "sinks%d" % clamp((self.deep - 12) / 6, 0, 9)
                if step % 9 == 0:
                    self.burst("drops", (self.boat.x + random.uniform(-26, 26), self.boat.y - 6), 2)
            tx, ty = self.boat.x, self.boat.y - 14 - (66 - self.deep) * 0.5
            for f, four in parts:
                self.holds_out(f, four, tx + clamp((f.home[0] - tx) / 12, -14, 14), ty, min(1, step / 25))
            yield
        his, one = self.four_sticks(), Actor("dumpling", 0, 0, layer="air", shadow=False)
        self.letterman.say("One more?", 1.6)
        for step in range(48):
            x, y = self.holds_out(self.letterman, his, clamp(self.boat.x + 74, 360, 500), 168, min(1, step / 18))
            one.x, one.y = x, y + 10
            if step == 30:
                self.thor.wiggle()
                self.sound("huh")
            yield
        self.cheer(self.friends, 1.5)
        yield 0.9
        self.finish("Everybody's full!", "You fed them %d bites, and they fed you %d." % (self.given, self.gotten),
                    *(["You even caught the giant dumpling."] if self.caught else []), stars=0 if self.given < 4 else None)

    def update(self, dt):
        self.hot = max(0, self.hot - dt)
        self.go = self.steers()
        self.sails(dt)
        self.holds(dt)
        self.floats(dt)
        self.drifts(dt)
        self.leaves_a_wake(dt)
        self.hungry(dt)
        self.helps(dt)
        for n, b in enumerate(self.banks):
            b.x = round(320 + 688 * n - self.time * 7 % 688)
        self.fog -= dt
        if self.fog < 0:
            self.fog = 0.8
            self.run(self.steams())

    def steams(self):
        """Thin steam comes off the soup and goes along with the wind."""
        a, high = random.uniform(0, 2 * math.pi), 0.13 if self.part == "soup" and self.many < 3 else 0.24
        p = Actor("wisp%d" % random.randint(0, 2), SX + SW * 0.75 * math.cos(a), SY + 10 + SD * 0.7 * math.sin(a), layer="air", shadow=False, alpha=0, flip=chance(0.5))
        for n in range(55):
            p.y -= 1.3
            p.x += 0.6
            p.alpha = high * math.sin(math.pi * n / 55)
            yield 0.07
        p.remove()

    def time_up(self):
        self.clock = None

    def demo(self):
        yield 0.6
        yield self.hold("space", 0.6)
        yield self.hold("left", 0.9)
        yield 2
