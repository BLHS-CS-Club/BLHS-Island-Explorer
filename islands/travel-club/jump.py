"""Year 2, Everybody Jump.  A sloth takes the group picture, and until its claw is down everybody has to stay in the air.

He runs with a neck pillow on his head, and whoever comes down on it flies up again. Whoever meets somebody
up there takes their hand, and from then on they fly as one row. Five corners of the world, one picture each.
"""
import math
import random

from hints import tell
from minigame import Actor, Box, Game, KeyPlate, Line, Words, clamp, people, pictures

LINE = people("boy-knit-hat girl-goggles boy-gray-jersey girl-red-braids boy-green-hoodie girl-rain-jacket boy-red-hair girl-curls")
STARS_UP = ["star-%d" % i for i in range(8)]
SITTING = ["sits-%d" % i for i in range(8)]
FACES = ["head-%d" % i for i in range(8)]           # the same heads that hang into the suitcase
pictures("eight_star.png", 64, 128, STARS_UP, whole=True)
pictures("eight_sit.png", 48, 52, SITTING)
pictures("heads.png", 44, 40, FACES)
pictures("falls.png", 64, 120, ["falls-%d" % i for i in range(6)], whole=True)

PILLOW = 60                                   # how high the pillow is
REACH = 48                                    # how far off its middle still counts
JOIN = 50                                     # whoever gets this close up there takes a hand
APART = 42                                    # two hands that hold each other are this far apart
SITS, DUCK = 0.8, 0.22
BREATH = 0.34                                 # and how long until his knees bend again
CAME, AROUND, HELP = 2, 140, 130            # whoever he has run towards comes to him a little, too
BLIND = 0.55                                  # nobody was next to him, so the pillow slides over his eyes for a moment
NEAR = 60                                     # whoever is this close to him can be tossed up, and that's when the key shows
STEPS = 14                                    # two get tossed from the same spot, and then he has to go a little
RUN = 300
LEFT, RIGHT = 232, 610                        # the sloth and its camera stand on the left
REST = -56                                    # how far the arm still has to go when it starts


class Place:
    """One corner of the world. ground is where the feet are, and top how high somebody flies over the pillow."""
    def __init__(self, name, date, friends, slow, picture, ground=284, top=98, air=2.5):
        self.name, self.date, self.friends, self.slow, self.picture, self.ground = name, date, friends, slow, picture, ground
        # up there for that many seconds and that high, and what has to pull on them so it comes out like that
        self.pull = 8 * top / air ** 2
        self.high = 4 * top / air
        self.low = self.high * 0.6


PLACES = (
    Place("Iceland", "JUN 21  11:40 PM", 4, 11, "place_iceland"),
    Place("Nara, Japan", "APR 4  6:10 AM", 5, 12, "place_nara"),
    Place("Cappadocia, Turkey", "JUL 12  5:40 AM", 6, 12.5, "place_cappadocia"),
    Place("Monteverde, Costa Rica", "JUL 8  3:15 PM", 7, 13.5, "place_monteverde", ground=278, top=92),
    Place("Uyuni, Bolivia", "FEB 2  8:45 PM", 8, 14, "place_uyuni", ground=252, top=72, air=2.35),
)


class Row:
    """One friend, or a few who hold hands. They have one middle, one speed and one height."""
    def __init__(self, who, x):
        self.who = [who]
        self.x, self.h = x, 0.0
        self.vx = self.vh = 0.0
        self.up = False
        self.sits = 0.0
        self.lone = 0.0                       # doesn't take a hand before that
        self.again = 0                        # how often the bridge has thrown them up already
        self.safe = 0.0                       # riding along in the basket
        self.bounced = False                  # nobody takes a hand before the pillow has had them once
        self.sat = 0.0                        # how long they've been down there

    @property
    def half(self):
        return (len(self.who) - 1) * APART / 2


class EverybodyJump(Game):
    title = "Everybody Jump"
    how = "A sloth takes five group pictures. Toss your friends up and catch them with the pillow. Only who is in the air when it clicks counts."
    controls = [("arrows", "run"), ("space", "toss up"), ("mouse", "he runs to it, click to toss up")]
    arrows_by = "mouse"
    scene = "place_iceland"
    clock = None
    goals = (170, 350, 460)
    sounds_like = "field"
    moves = []

    def start(self):
        self.told = None
        self.first, self.pressed, self.pressed_early = 0, -9.0, -9.0
        self.stage = "wait"
        self.rows = []
        self.place = 0
        self.wind = 0.0
        self.half_pillow = REACH
        self.duck = self.blind = self.rests = 0.0
        self.lazy = 1.0 - 0.1 * min(3, self.lost_rounds)
        self.easy = self.lazy                 # a little less pulls on them when the last picture was nearly empty
        self.arm_at = 0.0
        self.basket = self.deer = self.bridge = None
        self.still = 0.0
        self.was_x = 320
        self.dust = 0
        self.here = here = PLACES[0]
        self.back = Actor(here.picture, 320, 342, layer="floor", shadow=False)
        self.scenery = []
        self.thor = Actor("thor", 300, here.ground, speed=RUN)
        self.pillow = Actor("neck_pillow", 300, here.ground, z=PILLOW - 10, shadow=False)
        self.sloth = Actor("sloth_back", 44, 345, layer="air", shadow=False)
        self.box = Actor("old_camera", 166, 346, layer="air", shadow=False)
        self.arm = Actor("sloth_arm", 10, 284, layer="air", joint=(16, 118), shadow=False, angle=REST)
        self.sleeps = Words("", 186, 400, z=236, size=2, plate=True, layer="air")     # 3, 2, 1 over the camera
        self.friends = [Actor(STARS_UP[i], -80, here.ground) for i in range(8)]
        self.marks = [Actor("lands_here", -80, here.ground + 5, layer="floor", alpha=0, shadow=False) for _ in range(8)]
        self.mirror = []
        self.by_mouse = False
        self.tip = KeyPlate(None, "", self.friends[0], 0, 34)        # over whoever he can toss up
        self.way = KeyPlate(None, "", self.thor, 0, 87)              # and at his feet, where he has to run
        self.learning = False
        self.good = 0                         # how many he has caught, and the plates go when it's enough
        self.idle = 0.0                       # but they come back when nothing has happened for a while
        self.tossed = 0
        self.bounced = 0
        self.ran = -9.0
        self.walked = 0.0                     # how far he has gone since he tossed somebody
        self.stood = 0                        # and how many he has tossed without going anywhere
        self.blinked = -9.0
        self.click_at = 0.0

    # ------------------------------------------------------------ the trip around the world

    def play(self):
        self.special(0)
        for n in range(len(PLACES)):
            yield from self.arrives(n)
            yield from self.keeps_them_up(n)
            if n == len(PLACES) - 1:
                yield from self.one_more()
            else:
                yield from self.red_car(PLACES[n + 1])
        self.finish("Too many were on the ground." if self.score < self.goals[0] else "That's the one!" if self.score >= self.goals[1] else "Somebody blinked.",
                    "%d of 30 friends were in the air." % self.were_up)

    def demo(self):
        yield 0.6
        yield self.hold("right", 0.2)
        yield 0.5
        yield self.tap("space")
        # and now under whoever comes down, a few times
        for n in range(4):
            yield 0.9
            there = [self.comes_down(row)[1] for row in self.rows if row.up]
            if there and abs(there[0] - self.thor.x) > 12:
                yield self.hold("right" if there[0] > self.thor.x else "left", min(1, abs(there[0] - self.thor.x) / RUN))

    were_up = 0

    def arrives(self, n):
        here = self.here
        many = here.friends
        self.stage = "wait"
        self.rows = []
        self.half_pillow = REACH
        self.pillow.scale = 1
        self.pillow.picture = "neck_pillow"
        self.arm.angle = REST
        gap = min(84, (RIGHT - LEFT - 40) / many)
        first = 440 - gap * (many - 1) / 2
        for i in range(8):
            who = self.friends[i]
            who.angle = 0
            who.x = -80
            who.z = 0
            if i < many:
                row = Row(who, first + gap * i)
                who.x, who.y = row.x, here.ground - 2 + i % 2
                self.rows.append(row)
                who.i = i
        self.thor.x, self.thor.y = max(LEFT - 12, first - 74), here.ground
        self.counts(True)
        self.stage = "jump"
        yield 0.5
        if n == 0:
            yield from self.learns()
        # they all jump by themselves the first time, one after the other
        for i, row in enumerate([row for row in self.rows if not row.up]):
            self.throws(row, here.high)
            self.counts()
            self.sound("whoosh")
            yield gap / RUN * 1.02

    def learns(self):
        """Nobody counts anything yet. He tosses one up and catches them, and then it starts. Whoever doesn't is only held up for a while."""
        self.learning = True
        since = self.time
        while self.good < 1 and self.time - since < 16:
            if any(row.up for row in self.rows):
                tell(self, "Now run under your friend!", "The pillow throws them up again")
            else:
                tell(self, "Stand by a friend and toss them up!", "The sloth isn't ready yet")
            yield 0
        self.learning = False
        self.counts(True)

    def counts(self, new=False):
        """How many are up right now, because that's what the picture is going to be worth."""
        many = sum(len(row.who) for row in self.rows if row.up or row.safe)
        if new or self.told and self.told[0].startswith("Keep"):
            tell(self, "Keep everybody up until it clicks!", "Picture %d of 5, %d of %d are up" % (self.place + 1, many, self.here.friends))

    def special(self, n):
        """What there is only in this place."""
        for one in self.scenery + self.mirror:
            one.remove()
        self.scenery, self.mirror = [], []
        self.basket = self.deer = self.bridge = None
        self.gust = 0.0
        self.next_gust = self.time + 4.2
        if n == 1:
            self.deer = Actor("deer", 580, self.here.ground - 4)
            self.deer.eats = 0.0
            self.bites = 0
            self.scenery = [self.deer, Actor("blossoms", 600, 0, layer="air", joint=(150, 4), swings=2, shadow=False)]
            for i in range(9):
                p = Actor("petal", random.randint(0, 640), random.randint(0, 280), layer="air", shadow=False)
                p.falls, p.sways = random.randint(24, 44), random.uniform(1, 2)
                self.scenery.append(p)
        elif n == 2:
            self.basket = Actor("balloon_basket", 760, 270, z=100, shadow=False)
            self.rim = Actor("basket_front", 760, 292, z=122, shadow=False)
            self.riders = []
            deck = Actor("lookout", 320, 420, z=420 - self.here.ground - 36, layer="floor", shadow=False)
            self.scenery = [self.basket, self.rim, deck]
            for i, (name, x, y) in enumerate((("balloon_far_1", 60, 120), ("balloon_far_2", 420, 60), ("balloon_far_1", 330, 90))):
                b = Actor(name, x, 420 + i, z=420 - y, layer="floor", hovers=5, shadow=False)
                b.drifts = (7, 11, 5)[i]
                self.scenery.append(b)
        elif n == 3:
            self.bridge = Actor("bridge", 320, 420, z=420 - self.here.ground - 34, layer="floor", shadow=False)
            self.scenery = [self.bridge]
            for i in range(2):
                r = Actor("rain", 320, 300 - 300 * i, layer="air", alpha=0.55, shadow=False)
                r.pours = 520
                self.scenery.append(r)
        elif n == 4:
            for i in range(9):
                self.mirror.append(Actor(STARS_UP[i % 8] if i < 8 else "thor", -80, 400 + i, layer="floor", joint="bottom", angle=180, flip=True, alpha=0.5, shadow=False))
        if n == 0:
            self.falls = Actor("falls-0", 496, 400, z=180, layer="floor", shadow=False)
            self.scenery = [self.falls]

    # ------------------------------------------------------------ until it clicks

    def keeps_them_up(self, n):
        slow = self.here.slow
        began = self.time
        stops = 0.0
        slept = False
        while True:
            t = self.time - began - stops
            if n == 4 and not slept and t > slow - 1.2:
                slept = True
                self.sleeps.text = "z z z"
                tell(self, "It fell asleep! Keep them up!", "The picture comes when it wakes up")
                since = self.time
                yield 4
                self.sleeps.text = ""
                stops += self.time - since
                self.counts(True)
                continue
            if n == 3 and not slept and t > 5.5:
                slept = True
                since = self.time
                self.sleeps.text = "Hi, Mom!"
                yield 2.4
                self.sleeps.text = ""
                stops += self.time - since
                continue
            if t >= slow:
                break
            left = math.ceil(slow - t)
            self.sleeps.text = str(left) if left <= 3 else ""
            k = t / slow
            self.arm.angle = REST - REST * k + 1.5 * math.sin(self.time * 2)
            yield 0
        yield from self.photo(self.here.date, n)

    def photo(self, date, n=None):
        """The white flash, and then everything stands still, so he sees what he did."""
        self.arm.angle = 0
        self.stage = "still"
        self.sleeps.text = ""
        self.tip.show()
        self.way.show()
        self.sound("shutter")
        # a bit bigger than the screen, because on some laptops there's more to see on every side
        flash = Box(320, 390, 900, 480, "#ffffff", layer="screen")
        last = n is None
        side, roof = (50, 44) if last else (16, 14)     # when it's over the view moves in, so the last one needs more border to still have one
        frame = [Box(320, roof, 900, 90 + roof, "#f4ead2", layer="screen"), Box(320, 380, 900, 108 if last else 126, "#f4ead2", layer="screen"),
                 Box(side - 70, 380, 140, 470, "#f4ead2", layer="screen"), Box(710 - side, 380, 140, 470, "#f4ead2", layer="screen")]
        stamp = Words("%s   %s" % (self.here.name, date), 320, 392, z=101, size=1, color="#8a5630", layer="screen")
        up = [r for r in self.rows if (r.up and r.h > 8) or r.safe]
        was = self.comes_closer(1.25, self.thor.x) if last else self.comes_closer()
        for k in range(8):
            flash.alpha = 1 - k / 8
            yield 0.03
        flash.remove()
        many = sum(len(r.who) for r in up)
        longest = max([len(r.who) for r in up] + [0])
        self.were_up += many
        if n is not None:
            self.easy = max(0.6, self.easy - 0.15) if many * 2 < self.here.friends and self.bounced + self.tossed > 2 else min(self.lazy, self.easy + 0.15)
            self.tossed = 0
            self.bounced = 0
        self.tells = getattr(self, 'tells', []) + [(many, longest)]
        self.call()
        self.told = None
        if n is not None:
            points = 10 * many + 5 * (longest if longest > 1 else 0)
            result = Words("%d of %d in the air%s   +%d" % (many, self.here.friends, ", %d hand in hand" % longest if longest > 1 else "", points) if many else "Nobody was in the air   +0",
                           320, 393, z=116, size=2, color="#3f7a3a" if many * 2 >= self.here.friends else "#a8432f", layer="screen")
            frame.append(result)
            for r in up:
                for who in r.who:
                    self.float("+10", (who.x, who.y - who.z + 16), "good")       # under his feet, so his face stays in the picture
                    self.sound("right")
                    yield 0.09
            self.score += points
        for i in (1, 2, 3):
            if self.score >= self.goals[i - 1] and self.stars < i:
                self.earn(i)
        yield 1.5
        if last:                               # the last one stays, and the card with the result lies on it
            return
        for one in frame + [stamp]:
            one.remove()
        for it, x, y, z, scale, alpha in was:
            it.x, it.y, it.z, it.scale, it.alpha = x, y, z, scale, alpha

    def comes_closer(self, by=1.32, middle=None):
        """The print is what the camera saw, so the sloth isn't in it, and everybody is a bit bigger. Gives back how it was before."""
        hands = min([self.here.ground - 90] + [who.y - who.z - 92 for who in self.friends if 0 < who.x < 640])
        left, top = 640 - 640 / by, clamp(hands - 22, 14, 314 - 300 / by)          # a bit lower, because the words are under it
        if middle:                             # the last one has him right in the middle
            left, top = middle - 320 / by, clamp(hands - 44, 0, 300 - 300 / by)
        was = []
        for it in (self.sloth, self.box, self.arm):
            was.append((it, it.x, it.y, it.z, it.scale, it.alpha))
            it.alpha = 0
        for it in list(self._all):
            if it.layer == "screen" or it.part_of or any(it is one[0] for one in was):
                continue
            was.append((it, it.x, it.y, it.z, it.scale, it.alpha))
            it.x, it.y, it.z, it.scale = (it.x - left) * by, (it.y - top) * by, it.z * by, it.scale * by
        return was

    def red_car(self, place):
        """The red cable car goes by right in front of everything, and behind it is the next place."""
        car = Actor("red_car", 1140, 310, layer="screen", shadow=False)
        heads = [Actor(FACES[i], 1140, 206 + i % 2, layer="screen", shadow=False) for i in range(8)]
        sign = Words(place.name, 1140, 262, size=2, color="#ffe6b0", plate=True, layer="screen")
        self.call()
        self.sound("motor")
        begun = self.time
        swapped = False
        while self.time - begun < 1.7:
            x = 1140 - 1640 * (self.time - begun) / 1.7
            car.x = sign.x = x
            for i, h in enumerate(heads):
                h.x = x - 366 + 104 * i
                h.z = 3 * abs(math.sin(self.time * 8 + i))
            if x < 330 and not swapped:
                swapped = True
                self.goes_to(place)
            yield 0
        for one in [car, sign] + heads:
            one.remove()

    def goes_to(self, place):
        """Everything of the last place goes, while the red car is in front of it."""
        self.here = place
        self.place = PLACES.index(place)
        self.back.picture = place.picture
        self.rows = []
        for who in self.friends:
            who.x, who.z = -80, 0
        for mark in self.marks:
            mark.alpha, mark.y = 0, place.ground + 5
        self.special(self.place)
        self.thor.y = place.ground

    # ------------------------------------------------------------ his hands

    def press(self, key):
        if key == "space":
            hammers, self.pressed = self.time < self.pressed + 0.45, self.time
            if self.stage == "jump" and self.duck <= 0 and self.blind <= 0 and self.time > self.rests:
                if hammers:
                    self.slips()
                else:
                    self.duck = DUCK
            elif self.stage == "together":
                if self.time > self.due - 0.35:
                    self.first = self.first or self.time
                elif self.time > self.pressed_early + 1:
                    self.pressed_early = self.time
                    self.float("Too early!", (self.thor.x, self.here.ground - 110), "bad")

    def click(self, x, y, thing):
        self.press("space")

    def update(self, dt):
        if self.stage in ("jump", "wait"):
            self.runs(dt)
        if self.stage == "jump":
            self.fly(dt)
            self.happens(dt)
        if self.stage != "still":
            self.draw_rows(dt)
            self.moves_by_itself(dt)

    def runs(self, dt):
        thor = self.thor
        self.blind = max(0, self.blind - dt)
        if self.duck > 0:
            self.duck -= dt
            if self.duck <= 0:
                self.tosses()
        else:
            thor.steer(RUN, (LEFT - 12, self.here.ground, RIGHT, self.here.ground))
        if self.arrows[0]:
            self.by_mouse = False
        elif self.mouse_moved:
            self.by_mouse = True
        self.shows(dt)
        if abs(thor.x - self.pillow.x) > 1:
            self.ran = self.time
            self.walked += abs(thor.x - self.pillow.x)
            if self.walked > STEPS:
                self.stood = 0
        self.pillow.x = thor.x
        self.pillow.y = thor.y + 1
        self.pillow.z = PILLOW - 10 - (12 if self.duck > 0 else 26 if self.blind else 0)
        self.pillow.angle = 14 * math.sin(self.time * 18) if self.blind else 0

    def reach(self):
        """Whoever stands next to him, the closest one first."""
        near = [r for r in self.rows if not r.up and not r.safe and not r.sits and abs(r.x - self.thor.x) < NEAR]
        return sorted(near, key=lambda r: abs(r.x - self.thor.x))

    def comes_down(self, row):
        """In how many seconds somebody is on the pillow again, and where that is."""
        pull = self.here.pull * self.easy
        t = (row.vh + math.sqrt(max(0, row.vh * row.vh + 2 * pull * max(0, row.h - PILLOW)))) / pull
        return t, clamp(row.x + (row.vx + self.wind) * t, LEFT, RIGHT)

    def shows(self, dt):
        """The key for what he can do now: Space over whoever he can toss up, or the arrow to where he's needed next."""
        self.idle += dt
        if self.stage != "jump" or self.duck > 0 or self.blind > 0:
            self.tip.show()
            self.way.show()
            return
        x, near = self.thor.x, self.reach() if self.stood < 2 else []
        falls = sorted(self.comes_down(r) for r in self.rows if r.up and not r.safe and (r.h > PILLOW or r.vh > 0))
        falls = [(t, there) for t, there in falls if (abs(there - x) - 24) / RUN <= t and t < 1.5]
        if near:
            self.tip.who = near[0].who[0]
            self.tip.show("click" if self.by_mouse else "space", "Toss", now=self.time > self.rests)
        else:
            self.tip.show()
        goal = None
        if self.learning or self.good < 4 or self.idle > 3:
            stands = sorted((abs(r.x - x), r.x) for r in self.rows if not r.up and not r.safe and not r.sits)
            if falls:
                goal = falls[0][1]
            elif stands and not near:
                goal = stands[0][1]
        if goal is not None and (falls or not near) and abs(goal - x) > 26 and not self.by_mouse:
            self.tip.show()                                # one sign at a time, and whoever comes down can't wait
            self.way.show("right" if goal > x else "left", "Run")
        else:
            self.way.show()

    def tosses(self):
        """Up from a deep bend of the knees, and whoever is next to him goes up."""
        near = self.reach() if self.stood < 2 else []
        up = False
        # when most of them are down there he gets two at once, so it's never hopeless
        few = sum(len(r.who) for r in self.rows if r.up or r.safe) * 2 < self.here.friends
        for row in near[:2 if few and not self.learning else 1]:
            up = True
            self.throws(row, self.here.high * 0.86, random.choice((-1, 1)) * random.randint(34, 72))
            row.bounced = True
            row.sat = 0.0
            self.tossed += 1
            self.idle = 0.0
            self.walked = 0.0
            self.sound("whoosh")
            self.burst("dust", (row.x, self.here.ground), 5)
        self.rests = self.time + BREATH
        if up:
            self.stood += 1
            self.counts()
        else:
            self.float("Too far away!" if self.stood < 2 else "Run to somebody else!", (self.thor.x, self.here.ground - 96), "bad")
            self.slips()

    def slips(self):
        """The pillow slides over his eyes, and it takes longer when he keeps pressing with nobody there."""
        self.blind = BLIND + (0.7 if self.time < self.blinked + 3 else 0)
        self.blinked = self.time
        self.sound("cloth")

    def throws(self, row, fast, side=0.0):
        row.up = True
        row.vh, row.vx = fast * math.sqrt(self.easy), side
        row.again = 0
        for who in row.who:
            who.picture = STARS_UP[who.i]

    # ------------------------------------------------------------ up there

    def fly(self, dt):
        thor = self.thor
        for row in list(self.rows):
            if row.safe:
                continue
            if not row.up:
                self.waits_down_there(row, dt)
                continue
            row.vh -= self.here.pull * self.easy * dt
            row.h += row.vh * dt
            row.x += (row.vx + self.wind) * dt
            edge = min(row.half, 150)
            # whoever is close to him steers a little, because they want to land on the pillow too
            d = thor.x - row.x
            if row.vh < 0 and row.bounced and abs(d) < AROUND + row.half and self.time < self.ran + CAME:
                row.x += clamp(d * HELP / 50, -HELP, HELP) * dt
            if row.x < LEFT + edge:
                row.x, row.vx = LEFT + edge, abs(row.vx)
            if row.x > RIGHT - edge:
                row.x, row.vx = RIGHT - edge, -abs(row.vx)
            if self.blind <= 0 and row.vh < 0 and 30 < row.h <= PILLOW + 4 and abs(row.x - thor.x) < self.half_pillow + 16 * (len(row.who) - 1) and self.duck <= 0 and self.blind <= 0:
                self.bounces(row)
            elif row.h <= 0:
                self.lands(row)
        self.take_hands()

    def waits_down_there(self, row, dt):
        """Sits for a moment, gets up, and hops there with both arms up until he comes and tosses them up again."""
        who = row.who[0]
        row.sat += dt
        if row.sits > 0:
            row.sits = max(0, row.sits - dt)
            if not row.sits:
                who.picture = STARS_UP[who.i]
            return
        who.hop(5, 0.24) if int(row.sat * 3.2 + who.i) % 2 and who.z == 0 else None

    def splits(self, row, d):
        """The pillow wasn't under their middle, so whoever is on the other side lets go."""
        n = len(row.who)
        i = clamp(int(round((self.thor.x - row.x) / APART + (n - 1) / 2)), 0, n - 1)
        keeps = clamp(n - 2, 1, 3)
        first = clamp(i - keeps // 2, 0, n - keeps)
        x0 = row.x - (n - 1) / 2 * APART
        mine = row.who[first:first + keeps]
        for one in (row.who[:first], row.who[first + keeps:]):
            if one:
                part = Row(one[0], 0)
                part.who = one
                a = row.who.index(one[0])
                part.x = x0 + (a + (len(one) - 1) / 2) * APART
                part.up, part.bounced = True, True
                part.h, part.vh, part.vx = row.h, self.here.high * 0.5, (-46 if one is not mine and a < first else 46)
                part.lone = self.time + 0.7
                self.rows.append(part)
        row.x = x0 + (first + (keeps - 1) / 2) * APART
        row.who = mine
        self.sound("cloth")
        self.float("Let go!", (row.x, self.here.ground - 150), "bad")

    def bounces(self, row):
        d = row.x - self.thor.x
        n = len(row.who)
        if n > 2 and abs(d) > 24 + 4 * n:
            self.splits(row, d)
            d = row.x - self.thor.x
            n = len(row.who)
        row.bounced = True
        self.bounced += 1
        self.good += 1
        self.idle = 0.0
        k = clamp(1 - abs(d) / (self.half_pillow + 9 * (n - 1)), 0, 1)
        self.throws(row, self.here.low + (self.here.high - self.here.low) * min(1, k * 1.25), clamp((d * 2.4 + random.uniform(-34, 34)) / (1 + 0.4 * (n - 1)), -100, 100))
        self.sound("ball")
        self.pillow.pop(1.35)
        self.burst("dust", (row.x, self.here.ground - PILLOW), 3)
        if n > 2:
            self.shake(1 + n / 2, 0.12)

    def lands(self, row):
        """Missed. Everybody in it sits down for a moment."""
        self.rows.remove(row)
        self.sound("mat")
        n = len(row.who)
        for i, who in enumerate(row.who):
            x = clamp(row.x + (i - (n - 1) / 2) * APART, LEFT, RIGHT)
            one = Row(who, x)
            if self.bridge and row.again < 1 and n < 3:
                self.throws(one, 0.7 * self.here.high, random.uniform(-30, 30))
                one.again = row.again + 1
                self.bridge.pop(1.01)
            else:
                one.sits = SITS
                who.picture = SITTING[who.i]
                who.angle = 0
                self.burst("dust", (x, self.here.ground), 4)
            self.rows.append(one)
        self.counts()

    def take_hands(self):
        rows = self.rows
        for i in range(len(rows)):
            a = rows[i]
            if not a.up or a.safe or not a.bounced or a.lone > self.time:
                continue
            for b in rows[i + 1:]:
                if b.up and not b.safe and b.bounced and b.lone < self.time and abs(a.x - b.x) < JOIN + a.half + b.half and abs(a.h - b.h) < JOIN and min(a.h, b.h) > 40:
                    n, m = len(a.who), len(b.who)
                    left, right = (a, b) if a.x < b.x else (b, a)
                    a.x = (a.x * n + b.x * m) / (n + m)
                    a.vx = (a.vx * n + b.vx * m) / (n + m) * 0.6
                    a.vh = max(45, (a.vh * n + b.vh * m) / (n + m))
                    a.h = max(a.h, b.h)
                    a.who = left.who + right.who
                    rows.remove(b)
                    self.sound("pick")
                    self.burst("stars", (a.x, self.here.ground - a.h - 40), 5)
                    for who in a.who:
                        who.angle = 0
                    return

    def draw_rows(self, dt):
        k = min(1, 14 * dt)
        for mark in self.marks:
            mark.alpha = 0
        for j, row in enumerate(self.rows):
            n = len(row.who)
            for i, who in enumerate(row.who):
                x = row.x + (i - (n - 1) / 2) * APART
                h = max(0, row.h + (4 * math.sin(self.time * 6 + i * 0.9) if row.up and n > 1 else 0))
                who.x += (x - who.x) * k if row.up else x - who.x
                who.z = h
                if row.up and n == 1:
                    who.angle = clamp(row.vx * 0.22, -24, 24) + 6 * math.sin(self.time * 5 + who.i)
            if row.up and not row.safe and row.vh < 60:
                t, there = self.comes_down(row)
                mark = self.marks[j % 8]
                mark.x = there
                mark.alpha = clamp(1.1 - t * 0.5, 0, 0.9)
                mark.scale = 0.7 + 0.3 * n ** 0.5

    def moves_by_itself(self, dt):
        """Water, petals, rain, balloons, and in the last place everybody a second time."""
        if self.place == 0:
            self.falls.picture = "falls-%d" % (int(self.time * 11) % 6)
        for one in self.scenery:
            if hasattr(one, "falls"):
                one.y += one.falls * dt
                one.x -= (14 + 16 * math.sin(self.time * one.sways)) * dt
                one.angle = 50 * math.sin(self.time * one.sways * 1.7)
                if one.y > 296:
                    one.x, one.y = random.randint(20, 700), -8
            elif hasattr(one, "pours"):
                one.y += one.pours * dt
                if one.y >= 600:
                    one.y -= 600
            elif hasattr(one, "drifts"):
                one.x += one.drifts * dt
                if one.x > 700:
                    one.x = -40
        for i, m in enumerate(self.mirror):
            who = self.friends[i] if i < 8 else self.thor
            m.x = who.x
            m.z = m.y - self.here.ground - 1 - who.z * 0.4
            if i < 8:
                m.picture = who.picture

    # ------------------------------------------------------------ what there is only in this place

    def happens(self, dt):
        if self.place == 0:
            if self.time > self.next_gust:
                self.next_gust = self.time + 3.5
                self.gust = 1.0
                self.sound("sail")
                for i in range(4):
                    self.run(self.blows(i))
            self.gust = max(0, self.gust - dt)
            self.wind = -44 if self.gust else 0
        else:
            self.wind = 0
        if self.deer:
            self.deer_wants_some(dt)
        if self.basket:
            self.basket_goes_by(dt)

    def blows(self, i):
        """One streak of wind with a bit of the waterfall in it."""
        yield 0.12 * i
        y = random.randint(60, 230)
        gust = Line([(0, 0), (34, -3), (70, 0), (100, -4)], "#e8f4f4", 1, alpha=0.55)
        gust.x, gust.y = 660, y
        self.burst("drops", (520, y), 3)
        gust.glide(-130, y + 14, 0.8)
        yield 0.8
        gust.remove()

    def deer_wants_some(self, dt):
        """It comes after him, and whenever he stands still it takes a bite out of the pillow."""
        deer, thor = self.deer, self.thor
        d = thor.x + (52 if deer.x > thor.x else -52) - deer.x
        deer.eats = max(0, deer.eats - dt)
        self.still = self.still + dt if abs(thor.x - self.was_x) < 1 else 0
        self.was_x = thor.x
        if deer.eats:
            return
        if abs(d) > 8:
            deer.x += clamp(d * 2, -150, 150) * dt
            deer.flip = d > 0
            deer.z = 3 * abs(math.sin(self.time * 11))
        elif self.still > 1.8 and self.bites < 2:
            self.bites += 1
            self.half_pillow -= 8
            self.pillow.scale = 1 - 0.16 * self.bites
            self.pillow.picture = "bitten_pillow"
            deer.jump(34, 0.5)
            deer.eats = 1.0
            self.still = 0
            self.sound("crab")
            self.float("Crunch! Keep moving!", (clamp(deer.x, 250, 540), self.here.ground - 120), "plain")

    def basket_goes_by(self, dt):
        """Whoever comes down into it rides along for a while, and that counts as up."""
        b = self.basket
        b.x -= 56 * dt
        if b.x < 40:
            b.x = 730
        self.rim.x = b.x
        for row in list(self.rows):
            if row.safe:
                row.safe = max(0, row.safe - dt)
                for i, who in enumerate(row.who):
                    row.x = b.x
                    row.h = 104
                if not row.safe or b.x < LEFT - 20:
                    row.safe = 0
                    self.riders.remove(row)
                    self.throws(row, 120, 60)
            elif row.up and row.vh < 0 and len(row.who) < 4 and len(self.riders) < 1 and 84 < row.h < 124 and abs(row.x - b.x) < 34:
                row.safe = 5.0
                row.vx = row.vh = 0
                self.riders.append(row)
                self.sound("crate")
                self.float("All aboard!", b, "good")

    # ------------------------------------------------------------ one more, and this time he's in it too

    def one_more(self):
        """Nobody lets go any more. Nine in one row, three jumps, and Space at the moment their boots touch the mirror."""
        self.due = self.time + 9
        self.stage = "together"
        self.tip.show()
        self.way.show()
        self.told = None
        tell(self, "One more! Jump all together!", "Click when the sign lights up" if self.by_mouse else "Press Space when the key lights up")
        self.sound("cheer_kids")
        for row in self.rows:
            for who in row.who:
                who.picture = STARS_UP[who.i]
        spots = [424 + (i - 4) * APART for i in range(9)]
        order = self.friends[:4] + [None] + self.friends[4:]
        self.rows = []
        for who, x in zip(order, spots):
            if who:
                who.angle = 0
                who.glide(x, self.here.ground, 0.7)
        self.pillow.alpha = 0
        self.thor.picture = "thor_star"
        yield self.thor.glide(424, self.here.ground, 0.7)
        yield 0.3
        for j, high in enumerate((46, 78, 118)):
            self.first = 0
            self.due = due = self.time + 0.9
            jump = "click" if self.by_mouse else "space"
            self.tip.who, self.tip.aside = self.thor, (0, 0)
            # a bit early counts, and when he's late everybody waits for him
            while self.time < due + 1.6 and not (self.first and self.time >= due - 0.1):
                self.tip.show(jump, "Jump", now=self.time >= due)
                yield 0
            self.tip.show()
            near = self.first > 0
            if near:
                points = 15 if abs(self.first - due) < 0.5 else 10
                self.score += points
                self.float("+%d" % points if points > 10 else "A bit late  +10", (424, self.here.ground - 110), "good")
                self.burst("stars", (424, self.here.ground - 60), 6 + 4 * j)
            else:
                self.float("Press it when it lights up!", (424, self.here.ground - 110), "bad")
            tall = high if near else high * 0.5
            self.sound("ball")
            self.shake(3 + j * 2, 0.25)
            self.burst("drops", (424, self.here.ground), 10 + 6 * j)
            long = 2 * math.sqrt(2 * tall / self.here.pull)
            t = 0
            last = j == 2
            while t < long:
                t += self.dt * (0.45 if last and t > long * 0.3 else 1)
                h = self.here.pull * t * (long - t) / 2
                for i, who in enumerate(order):
                    z = max(0, h + 5 * math.sin(self.time * 5 + i * 0.8) * min(1, h / 20))
                    if who:
                        who.z = z
                    else:
                        self.thor.z = z
                self.arm.angle = REST - REST * (j + t / long) / 3 if j < 2 or t < long / 2 else 0
                if last and t >= long / 2:
                    break
                yield 0
            if last:
                break
        yield from self.photo(self.here.date)
