"""Year 1. One hill with four neighborhoods on it. He climbs it from door to door for cans, and comes down again on a trash bag."""
import math
import random

from minigame import Actor, Box, Game, KeyPlate, Words, clamp, people, pictures, shuffled
from street import SEAT, STOPS, WHEELS, under_the_line

FEET, LOW = 205, -55                        # how far down the screen he stands, and how far down the view goes
RUN, JUMP, UP, DOWN = 205, 500, 1150, 1500  # how fast he runs and jumps, and what pulls at him on the way up and on the way down
FULL, RIPS = 20, 4                          # so many cans fit into one bag, and with more in it the bag rips after so many landings
THROW = 900                                 # what pulls at a can
TOP = 16
ALL = ((-40, 680),)

# every row of doors: how far it is over the one below, its porches from x to x, and its doors with their cans. Without cans there's only candy
HILL = (
    (0, ALL, ((420, 3), (560, 3))),
    (84, ((-40, 196), (268, 680)), ((90, 3), (390, 3))),
    (84, ((-40, 196), (268, 420), (492, 680)), ((70, 3), (344, 0), (590, 3))),
    (84, ((-40, 196), (268, 420), (492, 680)), ((110, 3), (344, 0), (580, 6))),
    (84, ALL, ((110, 3), (590, 3))),
    (300, ((-40, 680),), ((90, 3), (440, 3), (590, 3))),
    (84, ((-40, 254), (364, 616)), ((70, 3), (200, 3), (520, 3))),
    (84, ((-40, 254), (364, 496), (550, 680)), ((50, 6), (420, 3), (610, 3))),
    (84, ALL, ((110, 3), (560, 3))),
    (300, ((-40, 165), (230, 410), (460, 680)), ((75, 3), (320, 0), (550, 3))),
    (84, ((230, 410), (460, 680)), ((320, 3), (550, 3))),
    (84, ((-40, 165), (230, 410), (460, 680)), ((75, 3), (320, 0), (550, 6))),
    (84, ALL, ((60, 3), (600, 3))),
    (300, ((18, 202), (438, 622)), ((110, 4), (530, 4))),
    (140, ((228, 412),), ((320, 4),)),
    (140, ((18, 202), (438, 622)), ((110, 4), (530, 4))),
    (140, ((228, 412),), ((320, 0),)),
)
# which rock floats where up there, if it is turned over, and how far its door is from its middle
ROCKS = {(13, 0): (2, False), (13, 1): (3, False), (14, 0): (1, False), (15, 0): (3, True), (15, 1): (2, True), (16, 0): (0, False)}
DOOR_AT = (28, -3, -26, -4)
FALLS = (262, 356)                          # the waterfall comes down between these two, next to the doors of Falling Water
COAT = (11, 550)                            # that door is busy with somebody in a long coat
BRANCHES = ((9, 412, 458), (10, -40, 120))  # whoever lands on one of these gets flung up
SKY = (400, 380, 344, 384)                  # how high the picture behind each neighborhood is
LIGHT = (0.12, 0.34, 0.5, 0.28)             # how dark it is in every neighborhood
NIGHT = (0.58, 0.42)                         # how much of the picture goes away when the lights are out, and how much up on Sky Island, where the moon is
SKY_LOW = 40                                # so much lower he stands in the picture up there, because the next rock is so far up
# the way down: from which row they throw, how high, and where the cans cross his way. It's one long line that he can swing along
WAY = ((15, 110, 400), (14, 110, 530), (13, 110, 390), (12, 250, 230), (12, 110, 90), (11, 110, 170), (10, 110, 320), (9, 110, 470), (8, 250, 560),
       (8, 110, 430), (7, 110, 270), (6, 110, 110), (5, 110, 90), (4, 250, 230), (4, 110, 390), (3, 110, 530), (2, 110, 450), (1, 110, 340))

LEAVES = ("maple-leaf", "yellow-leaf", "red-leaf")
SHOTS = ["paw%d" % n for n in range(63)]
pictures("hill_thor.png", 96, 88, SHOTS, whole=True)
pictures("hill_rows.png", 688, 140, ["row%d" % n for n in range(1, 13)], whole=True)
pictures("hill_leaves.png", 76, 84, ["leaf_%s_%s" % (color, state) for color in ("red", "green", "rock", "wood") for state in ("lit", "candy", "open", "dark")], whole=True)
CANS = ["tin%d" % n for n in range(4)]
pictures("hill_cans.png", 26, 28, CANS, whole=True)
pictures("hill_near.png", 84, 60, "near0 near1", whole=True)
pictures("hill_bats.png", 40, 22, "bat0 bat1", whole=True)
pictures("hill_falls.png", 96, 376, ["falls%d" % n for n in range(6)], whole=True)
pictures("hill_homes.png", 216, 184, "home0 home1 home2 home3", whole=True)
pictures("hill_bases.png", 216, 108, "base0 base1 base2 base3", whole=True)
pictures("hill_bags.png", 130, 134, "bag_small bag_round bag_huge bag_giant chute", whole=True)
NEIGHBORS = people("neighbor fisherman boy-teal-hat cook boy-backpack judge-woman judge-man judge-woman-green judge-man-gray dancer boy-sweater girl-red-braids boy-letterman girl-blue-rain-jacket boy-gray-jersey girl-headscarf boy-blond-letterman girl-blond-curls")
KIDS = people("sister brother")
FRIENDS = people("girl-braids boy-green-hoodie girl-goggles boy-red-hair girl-curls boy-knit-hat girl-rain-jacket boy-teal-shirt")
GHOST = "boy-knit-hat"
MATES = {1: ("girl-braids", 330, 470), 3: ("girl-goggles", 480, 520), 5: ("boy-teal-shirt", 500, 640), 6: ("girl-rain-jacket", 440, 480), 9: ("girl-curls", 480, 640), 12: ("boy-red-hair", 440, 560)}


def zone(n):
    """Which neighborhood a row is in."""
    return 0 if n < 5 else 1 if n < 9 else 2 if n < 13 else 3


def built(n, x):
    """What the house around a door is made of."""
    if n < 5:
        return "green" if n in (0, 4) or (n + x // 60) % 2 else "red"
    return "rock" if n < 9 else "wood"


class Porch:
    """What he can stand on, from a to b. The rocks up there go down a little under him."""

    def __init__(self, row, a, b, kind=""):
        self.row, self.a, self.b, self.kind = row, a, b, kind
        self.dip = self.fall = 0
        self.thing = None

    @property
    def h(self):
        return self.row.h - self.dip


class Door:
    """Whoever lives here has cans, and behind the purple ones there's only candy."""

    def __init__(self, row, x, cans, who):
        self.row, self.x, self.cans, self.who = row, x, cans, who
        self.state = "lit" if cans or row.n == TOP else "candy"
        self.leaf = self.somebody = self.porch = None
        self.coat = False


class Row:
    """One row of doors. It only gets built when it's close to the picture."""

    def __init__(self, n, h, porches, doors, who):
        self.n, self.h, self.zone = n, h, zone(n)
        self.road = n in (4, 8, 12)
        self.porches = [Porch(self, a, b) for a, b in porches] + [Porch(self, a, b, "branch") for r, a, b in BRANCHES if r == n]
        self.doors = [Door(self, x, cans, who()) for x, cans in doors]
        for door in self.doors:
            door.porch = [p for p in self.porches if p.a <= door.x <= p.b][0]
            door.coat = (n, door.x) == COAT
        self.things = []
        self.mate = None


class Doors(Game):
    title = "Cans, Not Candy"
    how = "Run to the doors with a light on. People throw you cans, and every can is a point. Empty your bag in the truck before it rips."
    controls = [("arrows", "run and jump"), ("down", "drop down"), ("mouse", "hold it where he should go")]
    arrows_by = "click"
    goals = (106, 144, 166)
    scene = "hill_back4"                        # only behind everything else, the pictures that move are put on it in scenery()
    sounds_like = "school"
    moves = ()
    darkness = LIGHT[0]
    full = FULL
    school = "Key Club meets {days} from {time} in {where}."

    def start(self):
        self.view = -8
        self.looked = -999                                  # where the rows were built for
        self.things, self.cans, self.scraps = [], [], []
        self.phase, self.zone = "climb", 0
        self.loaded, self.bag_has, self.tears, self.ripped, self.hugs = 0, 0, 0, 0, 0
        self.px, self.ph, self.vx, self.vh = 330, 0, 0, 0
        self.side, self.ran, self.ground, self.left_at, self.asked, self.sank = 1, 0, None, 0, -9, -9
        self.through, self.flown, self.stun, self.gazes = None, False, 0, 0
        self.nine, self.begun, self.dusk, self.landed, self.jumped, self.short, self.leapt = 999, None, -400, 0, -9, False, 0
        self.kid = self.speaker = self.truck = self.stood = None
        self.counted = -9
        self.gifts, self.tries, self.taught, self.sure, self.crew = [], 0, [], False, []
        self.floats, self.passed = None, False
        self.calm, self.ready = 0, False
        self.best = None
        self.tip = None
        deck = []

        def who():
            if not deck:
                deck.extend(shuffled(NEIGHBORS))
            return deck.pop()
        self.rows, h = [], 0
        for n, (more, porches, doors) in enumerate(HILL):
            h += more
            self.rows.append(Row(n, h, porches, doors, who))
        self.edges = [self.rows[n].h + 200 for n in (4, 8, 12)]
        self.skies = [self.put(Actor("hill_back1", shadow=False), 320, 0, 0), self.put(Actor("hill_back2", shadow=False, alpha=0), 320, 0, 1)]
        self.street = self.put(Actor("hill_street", shadow=False), 320, -164, 100)
        self.mists, self.motes, self.near = [], [], []
        self.shade = self.put(Actor("hill_dusk", shadow=False, alpha=0), 320, 0, 560)
        self.falls = None
        self.crates, self.raccoons, self.branches = [], [], []
        self.bag = self.put(Actor("bag_small", joint="top", shadow=False), 300, 40, 699)
        self.bag.turned = 0
        self.swinging = 0
        self.thor = self.put(Actor("paw9", self.px, 0, shadow=False, shines=44), self.px, 0, 700)
        self.number = Words("", 0, -40, size=1, color="#fff1cf")
        self.tip = KeyPlate(None, "", self.thor)            # the key he needs next, over his head
        self.shown = -9
        self.truck = Truck(self, self.rows[0], 60)
        self.sheet = None
        self.plate = Actor("street_sign", 92, 10, z=60, layer="screen", shadow=False)
        self.post = Words("", 92, -40, size=2, color="#fff1cf", layer="screen")
        self.run(self.sign_post(0))
        self.run(self.tell())
        self.scenery()
        self.swing(0)                                       # so everything is where it belongs behind the 3, 2, 1
        self.lively(0)
        self.dress()
        self.set_out()

    # ---- where everything is

    def put(self, thing, x, h, k):
        """x is across and h is how high up the hill it stands. A bigger k is closer to us."""
        thing.x, thing.y, thing.h, thing.k = x, k, h, k
        self.things.append(thing)
        return thing

    def high(self, h):
        """Where that height is on the screen."""
        return FEET + self.view - h

    def set_out(self):
        gone = False
        for thing in self.things:
            if thing.gone:
                gone = True
            else:
                thing.z = thing.k - FEET - self.view + thing.h
        if gone:
            self.things = [thing for thing in self.things if not thing.gone]

    def scenery(self):
        """The picture behind, what's close enough to be there, and how dark it is."""
        middle = self.view + 55
        come = [1] + [clamp((middle - edge + 60) / 90, 0, 1) for edge in self.edges]
        z = max(i for i in range(4) if come[i] > 0)
        under, over = self.skies
        over.alpha = come[z] if z else 0
        for sky, i in ((under, max(0, z - 1)), (over, z)):
            low = LOW if i == 0 else self.edges[i - 1] - 55
            high = self.edges[i] - 55 if i < 3 else self.rows[TOP].h + SKY_LOW
            sky.picture = "hill_back%d" % (i + 1)
            sky.h = FEET + self.view - 312 - (SKY[i] - 324) * clamp((self.view - low) / (high - low), 0, 1)
        self.zone = z if come[z] >= 0.5 else z - 1
        if self.phase != "end":
            self.darkness = LIGHT[max(0, z - 1)] * (1 - come[z]) + LIGHT[z] * come[z]
        if self.view < 260 and not self.street:
            self.street = self.put(Actor("hill_street", shadow=False), 320, -164, 100)
        elif self.view >= 260 and self.street:
            self.street.remove()
            self.street = None
        for edge in self.edges:
            close = abs(middle - edge) < 330
            here = [mist for mist in self.mists if mist.edge == edge]
            if close and not here:
                for j, (off, k) in enumerate(((-104, 801), (-44, 800))):
                    mist = self.put(Actor("hill_mist", shadow=False, flip=j == 1, scale=1.1, tint=("#c9a8c8", "#7f93b8", "#c8d2ff")[self.edges.index(edge)]), 320, edge + off, k)
                    mist.edge = edge
                    self.mists.append(mist)
            for j, mist in enumerate(here):
                mist.x = 320 + math.sin(self.time * 0.4 + j * 3) * 22
                if not close:
                    mist.remove()
                    self.mists.remove(mist)
        for row in self.rows if abs(self.view - self.looked) > 3 else ():
            low, tall = (120, 245) if row.n > 12 else (36, 110)
            near = row.h - low < self.view + FEET and row.h + tall > self.view - 155
            if near and not row.things:
                self.build(row)
            elif not near and row.things:
                self.clear(row)
        if abs(self.view - self.looked) > 3:
            self.looked = self.view
        wet = self.rows[5].h - 330 < self.view < self.rows[8].h + 130
        if wet and not self.falls:
            self.falls = self.put(Actor("falls0", shadow=False), 309, self.rows[8].h - 390, 500)
        elif self.falls and not wet:
            self.falls.remove()
            self.falls = None
        if self.falls:
            self.falls.picture = "falls%d" % (int(self.time * 11) % 6)
        self.shade.h = min(self.dusk - 190, self.view - 110)    # far below the dark it's still dark
        self.shade.alpha = 0 if self.phase in ("down", "end") else NIGHT[0] + (NIGHT[1] - NIGHT[0]) * come[3]

    def build(self, row):
        """The walls of a row are one picture, and what can move is put on it."""
        k = 100 + row.n * 10
        if 0 < row.n < 13:
            row.things.append(self.put(Actor("row%d" % row.n, shadow=False), 320, row.h - 14, k))
        for i, porch in enumerate(row.porches):
            if row.n > 12:
                rock, flip = ROCKS[(row.n, i)]
                porch.thing = self.put(Actor("home%d" % rock, flip=flip, shadow=False), (porch.a + porch.b) / 2, row.h, k)
                porch.base = self.put(Actor("base%d" % rock, flip=flip, shadow=False), porch.thing.x, row.h - 108, k + 3)
                porch.door_at = DOOR_AT[rock] * (-1 if flip else 1)
                row.things += [porch.thing, porch.base]
            if porch.kind == "branch":
                left = porch.a < 0 or porch.a > 300
                porch.thing = self.put(Actor("hill_branch", joint="left" if left else "right", flip=not left, shadow=False), porch.a if left else porch.b, row.h - 10, k + 4)
                row.things.append(porch.thing)
        for door in row.doors:
            door.leaf = self.put(Actor(self.leaf(door) if row.n < 13 else None, shadow=False), door.x, row.h if row.n < 13 else row.h + 60, k + 1)
            door.leaf.shines = 64 if door.state != "dark" else 0
            row.things.append(door.leaf)
            if door.state == "open":
                self.steps_out(door)
        if row.n in MATES and self.phase != "end" and not (self.crew and row.n < 5):
            name, a, b = MATES[row.n]
            row.mate = self.put(Actor(name, shadow=False), a, row.h, k + 4)
            row.mate.play("trick", 0.7, again=True)
            row.mate.to = b
            row.things.append(row.mate)
        if not row.things:
            row.things.append(self.put(Actor(None, shadow=False), 320, row.h, k))

    def clear(self, row):
        for thing in row.things:
            thing.remove()
        row.things = []
        row.mate = None
        for door in row.doors:
            if door.somebody:
                door.somebody.remove()
            door.leaf = door.somebody = None

    def leaf(self, door):
        return "leaf_%s_%s" % (built(door.row.n, door.x), door.state)

    def turn_door(self, door, state):
        door.state = state
        if door.leaf:
            if door.row.n < 13:
                door.leaf.picture = self.leaf(door)
            else:
                door.porch.thing.tint = door.porch.base.tint = "#6a6f98" if state == "dark" else None
            door.leaf.shines = 0 if state == "dark" else 64

    def steps_out(self, door):
        if not door.row.things:
            self.build(door.row)
        if not door.somebody and door.leaf:
            up = door.row.n > 12
            # the houses up there are tiny, so whoever lives in one stands in front of it with his shoes in the grass
            door.somebody = self.put(Actor(door.who, face="south", shadow=False), door.x + (door.porch.door_at if up else 0), door.row.h - (3 if up else 0), 100 + door.row.n * 10 + 2)

    # ---- what people say and what the line on top says

    def talk(self, who, text, seconds=1.8):
        """Only one of them talks at a time."""
        if self.speaker and not self.speaker.gone and self.speaker.bubble:
            return
        self.speaker = who
        who.say(text, seconds)

    def tell(self):
        """What to do right now, and how many cans he has got so far. It's up there the whole time."""
        told, sent = None, -1
        while not self.over:
            road = self.near_road()
            full = self.bag_has > FULL
            plate = self.tip.text if self.tip.alpha else ""     # the line and the key never say two different things
            if self.phase == "end":
                now = "Everything is in the truck"
            elif self.phase == "down":
                now = "Catch what they throw"
            elif self.phase == "top":
                now = "Jump off the hill with all your cans" if self.ready else "You get all the cans from this house"
            elif self.phase == "load":
                now = "The truck throws you up the hill"
            elif self.phase == "sheet":
                now = "They throw you up to the next doors"
            elif self.flown:
                now = "Up to the next street"
            elif self.stun > 0:
                now = "Your bag ripped, pick up the cans"
            elif self.kid:
                now = "Purple doors only have candy"
            elif road and full:
                now = "Bag's full. Jump into the truck"
            elif road and not any(door.state == "lit" for door in road.doors):
                now = "Jump into the truck"
            elif self.in_the_dark():
                now = "Go up, the lights are going out"
            elif "Drop in" in plate:
                now = "Drop down into the truck"
            elif 0 < self.time - self.nine < 4 and not full and "Door" not in plate and "Truck" not in plate:
                now = "Go up, the lights are going out"
            elif full:
                now = "Your bag is too full, get to the top" if self.zone == 3 else "Drop down into the truck" if self.over_truck() else "Your bag is too full, go up to the truck"
            elif not self.light_on() and self.ground:
                now = "Go up, there are more doors"
            else:
                now = "Go to the doors with a light on"
            climbs = self.phase not in ("top", "down", "end")
            many = self.bag_has if climbs else self.so_far()
            if (now, many) != told or (self.time < 8 and int(self.time * 3) != sent):   # nobody hears it behind the 3, 2, 1, so it's said again
                told, sent = (now, many), int(self.time * 3)
                self.call(now, "%d of %d cans in your bag" % (many, FULL) if climbs else "%d %s" % (many, "can" if many == 1 else "cans"))
            yield 0.1

    def so_far(self):
        """Every can counts as soon as he has it. What falls out of a ripped bag is gone again."""
        return self.loaded + self.bag_has

    def count(self):
        """Every can is a point right when he gets it, one after the other."""
        if self.phase == "climb" and self.score > self.so_far():
            self.score = self.so_far()
        if self.phase != "end" and self.score < self.so_far() and self.time - self.counted > 0.05:
            self.counted, had = self.time, self.score
            self.score += 1 + (self.so_far() - had) // 16
            if any(had < goal <= self.score for goal in self.goals):
                self.burst("stars", (self.px, self.high(self.ph + 40)), 16)
                for who in [door.somebody for row in self.rows if row.things for door in row.doors if door.somebody]:
                    who.hop(16, 0.35)

    def near_road(self):
        """The road he's on, also while he jumps on it."""
        row = self.ground.row if self.ground else self.stood
        return row if row and row.road and not self.flown and abs(self.ph - row.h) < 112 else None

    def over_truck(self):
        """He climbed past it, and now it waits right under him."""
        return self.truck.row.n and 40 < self.ph - self.truck.row.h < 130 and not self.truck.go

    def float(self, text, at, tone="plain"):
        """Small words stop below the line on top."""
        Game.float(self, text, under_the_line(at), tone)

    def light_on(self):
        """Is there a door with a light on anywhere in the picture?"""
        return any(door.state == "lit" and 12 < self.high(row.h + 34) < 296 for row in self.rows if row.things for door in row.doors)

    def in_the_dark(self):
        """Everybody around him has gone to bed."""
        return self.phase in ("climb", "sheet") and not self.flown and self.ph + 30 < self.dusk

    def sign_post(self, z):
        """The green sign of the neighborhood comes down on its chains, hangs there for a moment and goes up again."""
        self.post.text = STOPS[(1, 2, 3, 0)[z]]
        for i in range(24):
            y = 78 - 100 * (1 - (i + 1) / 24) ** 2
            self.plate.z, self.post.y = 10 - y, y - 6
            yield
        yield 2.4
        for i in range(20):
            self.plate.z += 7
            self.post.y -= 7
            yield

    # ---- the start

    def play(self):
        if not self._acting:
            self.run(self.first_door())
        yield self.until(lambda: self.begun is not None, 12)
        if self.begun is None:
            self.begun = self.time

    def first_door(self):
        """She has candy, he doesn't want any, and then she gets it."""
        door = self.rows[0].doors[0]
        door.state = "open"
        yield 0.35
        self.sound("knock")
        yield 0.3
        self.turn_door(door, "open")
        self.sound("door_open")
        self.steps_out(door)
        door.somebody.say("Do you want candy?", 1.5)
        yield 1.5
        self.thor.wiggle()
        self.thor.say(None, 0.9, "tin1")
        yield 0.8
        if door.somebody:                                   # he may be three rows up by now
            door.somebody.say("Oh, for the food bank!", 2.4)
        yield 0.5
        for i in range(3):
            if not door.somebody:
                return
            self.throw(door.x - 10, door.row.h + 40, clamp(self.px, 250, 480) + 5 * i, self.rows[0].h + 34, 30)
            yield 0.14
        yield 0.5
        if self.begun is None:
            self.point(self.rows[1].doors[1].leaf)
            yield self.until(lambda: self.begun is not None, 10)
            self.point()

    # ---- the key over his head

    def hint(self, dt):
        """The key he needs next. After the first truck it only comes back when he stands around, and at every truck."""
        if self.phase == "down":
            self.steer()
            return
        if self.phase == "top" and self.ready:
            self.tip.show("up", "Jump off")
            return
        here = self.ground
        if self.phase != "climb" or self.flown or self.kid or self.stun > 0:
            self.tip.show()
            return
        # whoever gets a can or gets higher knows what he's doing
        now = self.so_far(), self.stood
        self.calm = self.calm + dt if now == self.best else 0
        self.best = now
        far = self.truck.x + 52 - self.px
        if self.over_truck() and (here or abs(far) < 50):
            if abs(far) < 50:
                self.tip.show("down", "Drop in")
            else:
                self.tip.show("right" if far > 0 else "left", "Truck")
        elif here:
            key, word, truck = self.next_step(here)
            lost = self.calm > 2.2 or self.ph + 30 < self.dusk
            if truck or lost or self.lost_rounds or not self.loaded:
                self.tip.show(key, word)
            else:
                self.tip.show()
        elif self.tip.text:
            self.tip.alpha = 0.65

    def next_step(self, here):
        """Which key gets him to the next door with a light on, into the truck or up, and if it's about the truck."""
        row, full = here.row, self.bag_has > FULL
        lit = [door.x for door in row.doors if door.state == "lit" and not door.coat]
        if lit and not full:
            to = min(lit, key=lambda x: abs(x - self.px))
            return "right" if to > self.px else "left", "Door", False
        if row.road:
            to = self.truck.x + 52
            if abs(to - self.px) > 46:
                return "right" if to > self.px else "left", "Truck", True
            return "up", "Jump in", True
        if row.n == TOP:
            return None, "", False
        spots = [clamp(self.px, p.a + 20, p.b - 20) for p in self.rows[row.n + 1].porches if not p.kind]
        to = min(spots, key=lambda x: abs(x - self.px))
        edge = clamp(to, here.a + 26, here.b - 26)          # he jumps from the edge when the next floor isn't right above him
        if abs(edge - self.px) > 14:
            return "right" if edge > self.px else "left", "Run", False
        return "up", "Jump" if abs(to - self.px) < 24 else "Jump right" if to > self.px else "Jump left", False

    def steer(self):
        """On the way down it points to the next can that comes up next to him."""
        best = None
        for can in self.cans:
            if can.state == "air" and can.kind == "can" and can.h < self.ph + 60 and (best is None or can.h > best.h):
                best = can
        if self.ph < 160 or not best or abs(best.x - self.px) < 30:
            if self.tip.text:
                self.tip.alpha = 0.5
            if self.ph < 160:
                self.tip.show()
            return
        right = best.x > self.px
        self.tip.aside = (104 if right else -104, -6)
        self.tip.show("right" if right else "left", "Steer")

    def demo(self):
        """The start card: past a door, up to the road with what comes out, and into the truck."""
        row = self.rows[3]
        self.begun = self.time
        self.ground, self.px, self.ph, self.vx, self.vh = row.porches[0], 0, row.h, 0, 0
        self.view = row.h - 60
        yield 0.6
        while self.px < 128:
            yield self.hold("right", 0.1)
        yield 0.1
        yield self.hold("up", 0.5)
        while self.px < self.truck.x + 40 and self.phase == "climb" and self.px < 300:
            yield self.hold("right", 0.1)
        yield 0.4
        if self.phase == "climb":
            yield self.hold("up", 0.4)
        yield 5

    # ---- his hands

    def press(self, key):
        if key in ("up", "space"):
            self.asked = self.time
        elif key == "down":
            self.sank = self.time

    def wishes(self):
        """Which way he wants to go, and if he wants to go up or down."""
        go = (1 if self.held("right") else 0) - (1 if self.held("left") else 0)
        up = self.time - self.asked < 0.16
        down = self.time - self.sank < 0.12
        if self.mouse_down and self.mouse:
            x, y = self.mouse[0], self.mouse[1]
            feet = self.high(self.ph)
            if abs(x - self.px) > 12:
                go = 1 if x > self.px else -1
            # while he's in the air it counts from where he jumped, or he'd stop halfway up
            # and after he has landed there's a moment to point somewhere else
            if y < (feet if self.ground else self.high(self.leapt)) - 84 and not (self.ground and self.time - self.landed < 0.32):
                up = True
            elif y > feet + 30 and self.time - self.landed > 0.3:
                down = True
        return go, up, down

    def update(self, dt):
        if self.phase == "climb":
            self.climb(dt)
        elif self.phase == "down":
            self.sink(dt)
        self.fly_cans(dt)
        self.swing(dt)
        self.hint(dt)
        self.lively(dt)
        self.watch(dt)
        self.count()
        self.scenery()
        self.dress()
        self.set_out()

    def climb(self, dt):
        go, up, down = self.wishes()
        if self.stun > 0:
            self.stun -= dt
            go, up, down = 0, False, False
        load = min(1, self.bag_has / FULL)
        if self.flown and self.sure:
            go = 0
        light = self.ph > self.edges[2] - 40
        top = 110 if self.kid else RUN - 45 * load
        pull = (150 if light else 380) if self.flown else 2600 if self.ground else 1700
        if go or not self.flown:
            was = self.vx
            self.vx += clamp(go * top - self.vx, -pull * dt, pull * dt)
            self.swinging -= (self.vx - was) * 0.55
        if go:
            self.side = go
        wet = self.wet()
        self.px = clamp(self.px + self.vx * dt * (0.8 if wet else 1), 16, 624)
        if self.ground:
            porch = self.ground
            self.ph = porch.h
            if self.px < porch.a - 9 or self.px > porch.b + 9:
                self.ground, self.left_at = None, self.time
                # whoever runs over an edge hops, so nobody falls down just because he was fast
                self.vh = (175 if light else 335 - 25 * load) if abs(self.vx) > 100 and go else 0
                self.short = True
            elif down and porch.row.n not in (0, 4, 5, 8, 9, 12, 13):
                self.ground, self.through, self.sank, self.vh = None, porch, -9, -60
                self.left_at = -9
        if up and (self.ground or self.time - self.left_at < 0.12):
            self.jump_up(JUMP * 0.86 if light else JUMP - 40 * load)
        if self.ground:
            return
        before = self.ph
        if not self.short and self.vh > 240 and self.time - self.jumped > 0.07 and not (self.held("up") or self.held("space") or up) and not self.flown:
            self.short = True
            self.vh = 240 if light else 230
        gravity = (UP if self.vh > 0 else DOWN) * (0.4 if light else 1)
        self.vh = max(self.vh - gravity * dt, -300 if light else -620)
        self.ph += self.vh * dt - (160 * dt if wet else 0)
        truck = self.truck
        if truck.row.n and truck.stands and not self.flown and truck.x + 4 < self.px < truck.x + 100 and self.vh < 130 and self.ph > truck.row.h + 22 and self.ph < truck.row.h + 150:
            self.phase = "load"
            self.run(self.load(truck))
            return
        if self.vh <= 0 or wet:
            self.land(before)

    def jump_up(self, speed):
        self.vh, self.ground, self.asked, self.left_at, self.jumped, self.short, self.leapt = speed, None, -9, -9, self.time, False, self.ph
        self.swinging += 60 * self.side
        self.sound("whoosh")
        if self.begun is None:
            self.begun = self.time

    def land(self, before):
        """He only lands on what he comes down on from above."""
        for row in self.rows:
            if row.h - 30 > before or row.h + 30 < self.ph:
                continue
            for porch in row.porches:
                if porch is self.through:
                    continue
                if self.ph <= porch.h <= before + 3 and porch.a - 8 <= self.px <= porch.b + 8:
                    self.comes_down(porch)
                    return
        if self.through and self.ph < self.through.h - 8:
            self.through = None

    def comes_down(self, porch):
        hard = self.vh < -420
        self.ph, self.ground, self.through, self.flown, self.landed, self.stood = porch.h, porch, None, False, self.time, porch.row
        porch.fall += 60
        self.swinging -= 70 * self.side
        self.vh = 0
        self.burst("dust", (self.px, self.high(self.ph)), 5 if hard else 3)
        if porch.kind == "branch":
            self.run(self.fling(porch))
            return
        if self.bag_has > FULL:
            self.tear()
        if porch.row.n == TOP and self.phase == "climb":
            self.phase = "top"
            self.run(self.pantry())

    def wet(self):
        """Is he in the waterfall?"""
        return self.zone == 1 and FALLS[0] < self.px < FALLS[1] and self.rows[5].h - 130 < self.ph < self.rows[8].h - 60 and not self.ground and not self.flown

    # ---- the bag

    def tear(self):
        self.tears += 1
        self.sound("tape")
        self.bag.pop(1.2)
        if self.tears < RIPS:
            self.float(("Rip", "Riip", "Riiip")[self.tears - 1], (self.px - 30 * self.side, self.high(self.ph + 60)), "bad")
            return
        self.tears = 0
        self.ripped += 1
        self.stun = 0.5
        self.sound("cloth")
        self.sound("metal")
        self.shake(4, 0.25)
        lost = min(12, self.bag_has)
        self.bag_has -= lost
        self.float("Your bag ripped", (self.px, self.high(self.ph + 84)), "bad")
        self.show_number()
        for i in range(lost):
            can = self.throw(self.px, self.ph + 30, self.px + random.choice((-1, 1)) * random.randint(40, 170), self.ph, random.randint(20, 90))
            can.fresh = self.time + 0.45

    def show_number(self):
        self.number.text = str(self.bag_has) if self.bag_has else ""
        self.shown = self.time

    def swing(self, dt):
        """The bag hangs on his back like a pendulum."""
        bag = self.bag
        self.swinging += (-40 * bag.turned - 4 * self.swinging) * dt
        bag.turned = clamp(bag.turned + self.swinging * dt, -75, 75)
        many = self.bag_has
        bag.picture = "bag_giant" if self.phase == "down" or many > 34 else "bag_huge" if many > FULL else "bag_round" if many > 8 else "bag_small"
        if self.phase in ("climb", "load", "top"):
            bag.x, bag.h = self.px - 13 * self.side, self.ph + 46
        elif self.phase == "down":
            bag.x, bag.h = self.px + 2, self.ph + 10
        bag.angle = -bag.turned

    # ---- cans

    def throw(self, x, h, to, low, high, pull=THROW, kind="can"):
        """In a high curve from there to there. high is how far over the start it goes."""
        can = self.put(Actor(random.choice(CANS) if kind == "can" else kind, shadow=False, joint="middle"), x, h, 738)
        can.up = math.sqrt(2 * pull * high)
        seconds = can.up / pull + math.sqrt(2 * max(4, h + high - low) / pull)
        can.off, can.pull, can.kind = (to - x) / seconds, pull, kind
        can.state, can.since, can.fresh, can.spin = "air", self.time, 0, random.choice((-1, 1)) * random.randint(180, 420)
        self.cans.append(can)
        return can

    def aim(self, door):
        """Where his next porch starts, so the cans show him the way up."""
        row = door.row
        if row.n in (4, 8, 12):
            return clamp(door.x, 200, 420), row.h
        above, best = self.rows[min(row.n + 1, TOP)], None
        for porch in above.porches:
            if porch.kind:
                continue
            for to in (door.x - 78, door.x + 78):
                on = clamp(to, max(20, porch.a + 16), min(620, porch.b - 16))
                cost = abs(on - to) + abs(on - 320) * 0.05
                if best is None or cost < best[0]:
                    best = cost, on
        return best[1], above.h

    def answer(self, door):
        """Somebody opens the door and throws out what they have."""
        self.turn_door(door, "open")
        self.sound("knock")
        yield 0.1
        self.sound("door_open")
        self.steps_out(door)
        somebody = door.somebody
        if not somebody:
            return
        somebody.hop(8, 0.2)
        if door.row.n == 5 and "costume" not in self.taught:
            self.taught.append("costume")
            self.talk(somebody, "Great costume!", 1.6)
            self.run(self.looks_down())
        to, low = self.aim(door)
        way = 1 if to > door.x else -1
        for i in range(door.cans):
            if somebody.gone:
                return
            somebody.hop(5, 0.1)
            self.throw(door.x + 14 * way, door.row.h + 46, to + way * (i - 1) * 15, low, 100 if low > door.row.h else 70)
            yield 0.12

    def candy(self, door):
        """Nobody here has a can. The candy goes to a tiny kid who thinks it's all his."""
        self.turn_door(door, "open")
        self.sound("door_open")
        self.steps_out(door)
        yield 0.05
        for i in range(3):
            self.throw(door.x, door.row.h + 40, self.px + (i - 1) * 24 + self.vx * 0.3, door.row.h, 40, kind="chocolate").fresh = 0
            yield 0.08

    def hug(self):
        """The kid hangs on his leg until he has all the candy."""
        self.hugs += 1
        self.kid = self.put(Actor(KIDS[self.hugs % 2], scale=0.75, face="east" if self.side > 0 else "west", shadow=False), self.px - 25 * self.side, self.ph, 745)
        self.sound("laugh")
        self.talk(self.kid, "Candy!", 1)
        yield 1.7
        if self.kid:
            self.talk(self.kid, "Thanks!", 0.7)
            yield 0.4
            kid, self.kid = self.kid, None
            for i in range(24):
                kid.x -= self.side * 4
                kid.alpha = 1 - i / 24
                yield
            kid.remove()

    def fly_cans(self, dt):
        down = self.phase == "down"
        reach, low, high = (33, -12, 80) if down else (30, -8, 76)
        busy = self.phase in ("load", "end")
        for can in list(self.cans):
            if can.gone:
                self.cans.remove(can)
                continue
            if can.state == "air":
                can.x += can.off * dt
                before = can.h
                can.h += can.up * dt
                can.up -= can.pull * dt
                can.angle += can.spin * dt
                if can.up < 0 and not down:
                    self.can_lands(can, before)
            elif can.state == "lies":
                if self.time - can.since > 2.5:
                    can.state = "rolls"
                    middle = (can.on_porch.a + can.on_porch.b) / 2
                    can.off = 70 if can.x > middle else -70
                    if can.on_porch.row.road:
                        can.state, can.since = "bye", self.time
            elif can.state == "rolls":
                can.x += can.off * dt
                can.angle += can.off * dt * 6
                if can.x < can.on_porch.a or can.x > can.on_porch.b:
                    can.state, can.up = "air", 0
            elif can.state == "bye":
                can.alpha = 1 - (self.time - can.since)
                if can.alpha <= 0:
                    can.remove()
                    continue
            elif can.state == "caught":
                far = min(1, (self.time - can.since) / 0.13)
                can.x += (self.bag.x - can.x) * far
                can.h += (self.bag.h - 14 - can.h) * far
                can.scale = 1 - 0.5 * far
                if far >= 1:
                    can.remove()
                continue
            if can.h < self.view - (420 if down else 130) or can.x < -30 or can.x > 670:
                can.remove()
                continue
            if busy or self.time < can.fresh:
                continue
            if abs(can.x - self.px) < reach and low < can.h - self.ph < high:
                self.catch(can)

    def can_lands(self, can, before):
        for row in self.rows:
            if row.h <= before and row.h + 20 > can.h - 1:
                for porch in row.porches:
                    if can.h <= porch.h + 7 <= before + 1 and porch.a <= can.x <= porch.b and not porch.kind:
                        can.h = porch.h + 7
                        if can.up < -260:
                            can.up *= -0.3
                            can.off *= 0.5
                        else:
                            can.state, can.since, can.on_porch, can.angle = "lies", self.time, porch, 0
                        return

    def catch(self, can):
        if can.kind != "can":
            can.remove()
            if not self.kid and self.phase == "climb" and self.time - self.last_hug() > 3:
                self.hugged = self.time
                self.run(self.hug())
            return
        can.state, can.since = "caught", self.time
        self.bag_has += 1
        self.sound("can")
        self.bag.pop(1.12)
        self.show_number()

    def last_hug(self):
        return getattr(self, "hugged", -9)

    # ---- what gets him further up

    def load(self, truck):
        """All the cans tumble out of his bag, the truck goes down on its springs and throws him up to the next neighborhood."""
        self.vx = 0
        while self.ph > truck.row.h + 30:
            self.vh = min(self.vh, 60) - 1700 * self.dt
            self.ph = max(truck.row.h + 30, self.ph + self.vh * self.dt)
            self.px += (truck.x + 52 - self.px) * 0.2
            yield
        self.vh = 0
        truck.push = 60 + 9 * self.bag_has
        self.sound("crate")
        self.shake(3, 0.2)
        many, shown = self.bag_has, min(self.bag_has, 16)
        for i in range(shown):
            part = many * (i + 1) // shown - many * i // shown
            self.bag_has -= part
            self.loaded += part
            can = self.throw(self.px + 10, self.ph + 70, truck.x + 20 + random.randint(0, 62), self.ph - 10, random.randint(16, 46))
            can.state, can.off = "air", can.off
            can.fresh = self.time + 9
            can.k = can.y = 719
            if i % 3 == 0:
                self.sound("metal")
                self.show_number()
            yield 0.035
        self.tears = 0
        truck.pile = min(4, truck.pile + 1)
        self.number.text = ""
        yield 0.22
        self.sound("truck_horn")
        self.talk(truck.driver, ("Next street!", "Hold on tight!", "That's the last road!")[(4, 8, 12).index(truck.row.n)], 1.5)
        truck.push = 330
        yield 0.2
        above = self.rows[truck.row.n + 1]
        if above.n == 13:
            # whoever fell off the rocks gets thrown one row higher every time, so nobody ever stays down here
            above = self.rows[min(TOP, 13 + self.tries)] if self.time - self.begun < 84 else self.rows[TOP]
            self.tries += 1
        self.fly_to(above, 70)
        self.sound("sail")
        self.sound("whoosh")
        self.shake(5, 0.3)
        self.burst("dust", (self.px, self.high(truck.row.h)), 12)
        truck.stands = False
        for can in self.cans:
            if can.k == 719:
                can.remove()
        self.run(self.sign_post(above.zone))
        yield 0.8
        truck.go = 700

    def fly_to(self, row, over):
        """Up through the air, and down on that row. Things weigh less on Sky Island."""
        light = self.edges[2] - 40
        slow = max(0, row.h + over - max(light, self.ph))
        fast = max(0, min(light, row.h + over) - self.ph)
        self.vh = math.sqrt(2 * UP * fast + 2 * UP * 0.4 * slow)
        seconds = (self.vh - math.sqrt(2 * UP * 0.4 * slow)) / UP + math.sqrt(2 * slow / UP / 0.4) + math.sqrt(2 * over / DOWN / (0.4 if slow else 1))
        spots = [clamp(self.px + 90, p.a + 40, p.b - 40) for p in row.porches if not p.kind]
        to = min(spots, key=lambda x: abs(x - self.px - 60))
        self.vx = (to - self.px) / seconds
        self.flown, self.phase, self.ground, self.sure = True, "climb", None, row.n == TOP

    def fling(self, porch):
        """The branch bends down, and then it doesn't any more."""
        side, root = (-1, porch.b) if porch.thing.flip else (1, porch.a)
        for i in range(8):
            porch.thing.angle = 1.8 * (i + 1) * side
            porch.dip = abs(self.px - root) * math.sin(math.radians(1.8 * (i + 1)))
            self.ph = porch.h
            yield
        porch.dip = 0
        self.sound("rope")
        self.ground = None
        self.vh = math.sqrt(2 * UP * (2 * 84 + 46))
        self.burst("dust", (self.px, self.high(self.ph)), 6)
        for i in range(24):
            if porch.thing and not porch.thing.gone:
                porch.thing.angle = -14 * math.exp(-i / 7) * math.cos(i * 0.9) * side
            yield
        if porch.thing and not porch.thing.gone:
            porch.thing.angle = 0

    def bed_sheet(self):
        """Whoever stays behind in the dark gets thrown up by the robot and the dinosaur."""
        self.phase = "sheet"
        self.vx = self.vh = 0
        h, rock = self.ph, self.ground if self.ground and self.ground.row.n > 12 else None
        # there's nothing to run on next to the rocks, so up there they come out of the house
        places = (max(rock.a + 16, self.px - 46), min(rock.b - 16, self.px + 46)) if rock else (self.px - 45, self.px + 45)
        come = [(rock.a + rock.b) / 2] * 2 if rock else [self.px - 170, self.px + 170]
        pair = [self.put(Actor(name, shadow=False, alpha=0 if rock else 1), x, h, 710) for name, x in zip(("girl-goggles", "boy-green-hoodie"), come)]
        for one in pair:
            one.play("trick", 0.5, again=True)
        for i in range(24):
            for one, x, to in zip(pair, come, places):
                one.x, one.alpha = x + (to - x) * (i + 1) / 24, min(1, one.alpha + 0.12)
            yield
        sheet = self.put(Actor("hill_sheet", shadow=False), self.px, h + 14, 708)
        self.talk(pair[0], "One, two, three!", 1)
        for i in range(30):
            sheet.h = h + 14 + 8 * math.sin(i / 30 * math.pi * 3)
            self.ph = sheet.h + 6
            yield
        goal = [row for row in self.rows if row.h > min(max(self.dusk, h + 60), self.rows[TOP].h - 9)][0]
        roads = [row for row in self.rows if row.road and h + 20 < row.h < goal.h]
        goal = self.rows[TOP] if self.zone == 3 and self.time - self.begun > 86 else roads[0] if roads else goal
        self.fly_to(goal, 44)
        self.sound("sail")
        self.sound("whoosh")
        yield 0.5
        sheet.remove()
        for i in range(40):
            for one, way in zip(pair, (-1, 1)):
                one.x += way * 5
                one.alpha = 1 - i / 40
            yield
        for one in pair:
            one.remove()

    # ---- everybody else

    def lively(self, dt):
        for porch in [p for row in self.rows if row.things and row.zone == 3 for p in row.porches]:
            porch.fall += (-90 * porch.dip - 7 * porch.fall) * dt
            if porch is self.ground:
                porch.fall += 320 * dt
            porch.dip += porch.fall * dt
            if porch.thing:
                porch.thing.h, porch.base.h = porch.h, porch.h - 108
        for row in self.rows:
            if not row.things:
                continue
            for door in row.doors:
                if row.zone == 3 and door.leaf:
                    door.leaf.h = door.porch.h + 60
                    if door.somebody:
                        door.somebody.h = door.porch.h - 3
            if row.mate and not row.mate.gone:
                mate = row.mate
                far = mate.to - mate.x
                if abs(far) < 2:
                    a, b = MATES[row.n][1:]
                    mate.to = a if mate.to == b else b
                else:
                    mate.x += (40 if far > 0 else -40) * dt
                    mate.face = "east" if far > 0 else "west"
        self.flies(dt)
        if self.kid:
            self.kid.x, self.kid.h = self.px - 25 * self.side, self.ph
        if self.truck:
            self.truck.step(dt)
        self.water(dt)
        self.thieves(dt)

    def flies(self, dt):
        """Leaves in the wind, fireflies in the woods, bats in front of the moon, and black branches with a lantern that are closer to us than he is."""
        if self.phase == "end" and self.motes:              # now it's about the people
            for mote in self.motes:
                mote.remove()
            self.motes = []
        while len(self.motes) < 5 and self.phase != "end":
            self.motes.append(self.put(Actor("red-leaf", shadow=False), random.randint(0, 640), self.view + random.randint(-90, 210), 850))
            self.motes[-1].kind = None
        for i, mote in enumerate(self.motes):
            z = self.zone
            if mote.kind != z or mote.h < self.view - 110 or mote.h > self.view + 240 or mote.x < -30 or mote.x > 670:
                new = mote.kind is not None
                mote.kind = z
                mote.picture = LEAVES[i % 3] if z < 2 else "firefly" if z == 2 else "bat0"
                mote.shines = 16 if z == 2 else 0
                mote.x = random.randint(0, 640) if z < 3 else -28 - 60 * i
                mote.h = self.view + (random.randint(-60, 210) if z > 1 or not new else 230)
                mote.angle = 0
            if z < 2:
                mote.h -= (26 + 7 * i) * dt
                mote.x += (18 + 30 * math.sin(self.time * 1.3 + i * 2)) * dt
                mote.angle += (50 + 20 * i) * dt
            elif z == 2:
                mote.x += 26 * math.sin(self.time * 0.9 + i * 2.1) * dt
                mote.h += 22 * math.cos(self.time * 1.2 + i * 1.7) * dt
                mote.alpha = 0.55 + 0.45 * math.sin(self.time * 3 + i * 2)
            else:
                mote.x += (70 + 9 * i) * dt
                mote.h += 30 * math.sin(self.time * 2.2 + i) * dt
                mote.picture = "bat%d" % (int(self.time * 8 + i) % 2)
        if not self.near:
            for i in range(2):
                branch = self.put(Actor("near%d" % (i % 2), shadow=False, flip=i % 2 == 0), 8 if i % 2 == 0 else 632, 0, 900)
                lamp = self.put(Actor("lantern-orange", joint="top", swings=7, shines=46, shadow=False), 24 if i % 2 == 0 else 616, 0, 899)
                self.near.append((branch, lamp))
        for i, (branch, lamp) in enumerate(self.near):
            # half as fast again as everything else
            up = (i * 250 + 120 - self.view * 1.5) % 520 - 210
            branch.h = self.view + up
            lamp.h = branch.h + 34

    def water(self, dt):
        """Crates come down in the waterfall, and it washes the cans out of his bag."""
        if self.zone == 1 and self.phase == "climb" and self.view > self.rows[5].h - 60 and self.view < self.rows[7].h + 40:
            if self.time - getattr(self, "last_crate", -9) > 2.3 and len(self.crates) < 3:
                self.last_crate = self.time
                crate = self.put(Actor("crate", shadow=False, joint="middle"), random.randint(286, 334), min(self.rows[8].h - 30, self.view + 240), 510)
                self.crates.append(crate)
        for crate in list(self.crates):
            crate.h -= 150 * dt
            crate.angle = math.sin(self.time * 3 + crate.x) * 14
            if abs(crate.x - self.px) < 40 and abs(crate.h - self.ph - 30) < 46 and self.phase == "climb":
                self.crates.remove(crate)
                self.sound("hurdle")
                self.burst("sparks", (crate.x, self.high(crate.h)), 8)
                for i in range(3):
                    self.throw(crate.x, crate.h, self.px + (i - 1) * 16, self.ph + 30, 34)
                crate.remove()
            elif crate.h < self.rows[5].h - 150:
                self.crates.remove(crate)
                crate.remove()
        if self.wet() and self.phase == "climb":
            if self.time - getattr(self, "washed", -9) > 0.5:
                self.washed = self.time
                self.sound("splash")
                self.burst("drops", (self.px, self.high(self.ph + 50)), 7)
                if self.bag_has:
                    self.bag_has -= 1
                    self.show_number()
                    if "water" not in self.taught:
                        self.taught.append("water")
                        self.float("The water takes your cans", (self.px, self.high(self.ph + 84)), "bad")
                    can = self.throw(self.bag.x, self.bag.h, self.px, self.ph - 90, 6)
                    can.fresh = self.time + 9

    def thieves(self, dt):
        """Raccoons with cans run along the porches of Tehaleh, and three of them are in one coat."""
        if self.zone != 2:
            for one in self.raccoons:
                one.loot.remove()
                one.remove()
            self.raccoons = []
        elif self.phase == "climb":
            for n, a, b in ((9, 470, 640), (10, 240, 400), (11, 0, 150)):
                row = self.rows[n]
                if row.things and not getattr(row, "robbed", False):
                    row.robbed = True
                    self.raccoons.append(self.raccoon(a, row.h, a, b))
        for one in list(self.raccoons):
            one.x += one.way * one.quick * dt
            if one.a is not None and (one.x < one.a or one.x > one.b):
                one.x = clamp(one.x, one.a, one.b)
                one.way = -one.way
            one.face = "east" if one.way > 0 else "west"
            one.loot.x, one.loot.h = one.x + one.way * 22, one.h + 32
            if one.a is None:
                one.up -= 1100 * dt
                one.h += one.up * dt
            if one.a is not None and self.phase == "climb" and abs(one.x - self.px) < 36 and abs(one.h - self.ph) < 40:
                one.a, one.up, one.quick = None, 260, 210
                one.way = 1 if one.x > self.px else -1
                self.sound("crab")
                for i in range(3):
                    self.throw(one.x, one.h + 30, self.px + (i - 1) * 20, self.ph + 20, 60).fresh = self.time + 0.2
                one.loot.alpha = 0
            if one.h < self.view - 160 or one.x < -80 or one.x > 720:
                self.raccoons.remove(one)
                one.loot.remove()
                one.remove()
        row = self.rows[COAT[0]]
        if row.things and not getattr(self, "coat", None) and not getattr(self, "undone", False):
            self.coat = self.put(Actor("coat", shadow=False), COAT[1] - 52, row.h, 100 + 10 * row.n + 4)
            door = row.doors[-1]
            self.turn_door(door, "open")
            self.steps_out(door)
        coat = getattr(self, "coat", None)
        if coat:
            coat.angle = math.sin(self.time * 5) * 3
            if self.ground and self.ground.row is row and "polite" not in self.taught and row.doors[-1].somebody:
                self.taught.append("polite")
                self.talk(row.doors[-1].somebody, "Such polite young men.", 2.6)
            if abs(coat.x - self.px) < 38 and abs(row.h - self.ph) < 60 and self.phase == "climb":
                self.run(self.undo(coat, row))
                self.coat, self.undone = None, True
            elif not row.things or coat.h < self.view - 200:
                coat.remove()
                self.coat = None

    def raccoon(self, x, h, a=None, b=None):
        one = self.put(Actor("raccoon", shadow=False), x, h, 640)
        one.play("run", 0.6, again=True)
        one.a, one.b, one.way, one.quick, one.up = a, b, 1, 95, 0
        one.loot = self.put(Actor(random.choice(CANS), shadow=False), x, h + 30, 641)
        return one

    def undo(self, coat, row):
        """The coat flies off, and there were three of them in it."""
        self.sound("cloth")
        self.sound("crab")
        self.shake(3, 0.2)
        coat.picture = "coat_empty"
        coat.k = coat.y = 690
        for i, (way, up) in enumerate(((-1, 300), (1, 380), (1, 180))):
            one = self.raccoon(coat.x + (i - 1) * 16, row.h + 24 * i)
            one.way, one.up, one.quick = way, up, 170 + 40 * i
            one.loot.alpha = 0
            self.raccoons.append(one)
        for i in range(6):
            self.throw(coat.x, row.h + 50, coat.x + (i - 2.5) * 34, row.h, 90 + 12 * i).fresh = self.time + 0.25
        for i in range(60):
            coat.x -= 2.4
            coat.h += 4.5 - i * 0.12
            coat.angle -= 7
            yield
        coat.remove()

    def stands_at(self, h):
        """How high the view is when he stands that high."""
        return h + SKY_LOW * clamp((h - self.edges[2] + 100) / 160, 0, 1)

    def watch(self, dt):
        """The view, the doors he comes past, and the dark that comes up behind him."""
        want = self.view
        if self.phase == "down":
            want = max(LOW, self.ph - 54)
            self.view += (want - self.view) * min(1, dt * 5)
        elif self.phase == "end":
            self.view += (-8 - self.view) * min(1, dt * 3)  # up a bit, so there's more to see than the wall under the street
        else:
            light = self.ph > self.edges[2] - 40
            if self.ground:
                want = max(LOW, self.stands_at(self.ground.row.h))
            elif light:
                want = self.ph - 40                         # he jumps twice as high up there, so the view goes up with him
            if want > self.view:
                self.view = min(want, self.view + ((want - self.view) * 9 + 30) * dt)
            if not self.ground:
                self.view = max(self.view, self.ph - (78 if self.flown or light else 104))
            if not self.flown and self.phase == "climb":
                self.view = min(self.view, self.stands_at(self.ph))
            self.view = max(LOW, self.view)
        if self.phase != "climb":
            return
        for row in self.rows:
            if not row.things or abs(self.ph + 6 - row.h - 40) > 46:
                continue
            for door in row.doors:
                if door.state == "lit" and not door.coat and abs(door.x - self.px) < 50 and row.n < TOP:
                    door.state = "open"
                    self.run(self.answer(door))
                elif door.state == "candy" and self.ground and self.ground.row is row and abs(door.x - self.px) < 38 and row.n < TOP:
                    door.state = "open"
                    self.run(self.candy(door))
        self.lights_out(dt)
        self.trucks()

    def lights_out(self, dt):
        """From nine on people go to bed, one row after the other. It's slower when he's behind and faster when he's far ahead."""
        if self.begun is None or self.time - self.begun < 2:
            return
        if self.nine > 900 and self.dusk > -20:
            self.nine = self.time
            self.sound("bell")
        ahead = self.ph - self.dusk
        self.dusk = max(self.dusk, -160)
        self.dusk = min(self.dusk + dt * 24 * (1.5 if ahead > 330 else 1.15 if ahead > 200 else 1 if ahead > 0 else 0.75) * (1 - 0.12 * self.lost_rounds), self.ph + 230)
        for row in self.rows:
            if row.h + 30 < self.dusk:
                for door in row.doors:
                    if door.state in ("lit", "candy") and not (row.n == COAT[0] and door.coat):
                        self.turn_door(door, "dark")
                        self.sound("switch")
        late = self.zone == 3 and self.time - self.begun > 86
        if (self.ph < self.dusk - 175 or late) and self.ground and not self.ground.row.road and self.stun <= 0 and self.phase == "climb":
            self.run(self.bed_sheet())

    def trucks(self):
        """The truck takes the road up the hill, and it's there before he is."""
        for n in (4, 8, 12):
            row = self.rows[n]
            if (self.truck.row is not row or self.truck.x >= 780) and row.h - 100 < self.ph < row.h + 160 and not self.flown:
                pile = self.truck.pile
                self.truck.away()
                self.truck = Truck(self, row, -240)
                self.truck.pile = pile
                self.truck.to = 236
                self.sound("truck_horn")
        truck = self.truck
        # somebody who doesn't get it gets picked up
        if truck.row.n and -9 < self.ph - truck.row.h < 130 and not truck.go and not self.flown and self.phase == "climb":
            truck.waits_since += self.dt
            if truck.waits_since > 9:
                truck.to = clamp(self.px - 52, -30, 580)
                if abs(truck.x + 52 - self.px) < 40:
                    self.phase, self.ground = "load", None
                    self.ph = max(self.ph, truck.row.h + 44)
                    self.run(self.load(truck))

    # ---- the way down

    def pantry(self):
        """Whoever lives on top of the hill gives him everything there is."""
        self.vx = 0
        door = self.rows[TOP].doors[0]
        yield 0.35
        door.state = "open"
        self.turn_door(door, "open")
        self.sound("door_open")
        self.steps_out(door)
        somebody = door.somebody
        self.talk(somebody, "You came all the way up here? Take everything!", 2.7)
        self.side = 1
        for i in range(20):
            can = self.throw(door.x + 6, door.row.h + 50, self.px + random.randint(-14, 14), self.ph + 30, 40 + i % 5 * 12)
            if i % 6 == 0:
                somebody.hop(6, 0.16)
            yield 0.1
        yield 0.7
        self.ready = True
        asked = self.time
        yield self.until(lambda: self.asked > asked - 0.2 or self.mouse_down, 2.5)
        self.chute = self.put(Actor("chute", joint="bottom", shadow=False), self.px, self.ph + 60, 698)
        self.phase = "down"
        for thing, k in ((self.thor, 822), (self.bag, 821), (self.chute, 820)):
            thing.k = thing.y = k
        self.vh = 300
        self.vx = 60
        self.ground = None
        self.sound("sail")
        self.shake(4, 0.3)
        self.freeze(0.06)
        self.sank_from, self.dropped = self.ph, self.time
        self.speed_down = (self.ph - 30) / 21
        self.gifts = list(WAY)
        self.rider = None
        for row in self.rows:
            for door in row.doors:
                self.turn_door(door, "lit")

    def sink(self, dt):
        go = self.wishes()[0]
        self.vx += go * 800 * dt
        if not go:
            self.vx -= self.vx * 2.4 * dt
        if go and go * self.vx < 0:
            self.vx += go * 700 * dt
        self.vx = clamp(self.vx, -250, 250)
        self.swinging -= go * 100 * dt
        if go:
            self.side = go
        last = self.ph < 190
        if self.ph < 105:
            self.vx = (290 - self.px) * 4
        self.px += self.vx * dt
        if self.px < 40 or self.px > 600:
            self.px = clamp(self.px, 40, 600)
            self.vx *= -0.3
        self.vh += (-self.speed_down - self.vh) * min(1, dt * (1.6 if self.vh > 0 else 3))
        self.ph += self.vh * dt
        while self.gifts and self.vh < 0 and self.ph + 26 - (self.rows[self.gifts[0][0]].h + 40 + self.gifts[0][1]) < self.speed_down * 1.15:
            row, up, cross = self.gifts.pop(0)
            self.run(self.gift(self.rows[row], up, cross, self.gifts[0][2] if self.gifts else 290))
        if self.ph < self.rows[10].h + 40 and not self.rider:
            self.rider = self.put(Actor("raccoon", shadow=False), self.px + 90, self.ph - 60, 823)
            self.rider.play("run", 0.5, again=True)
            self.sound("crab")
        if self.rider:
            # one of the raccoons wants to come along, and it holds on to his foot
            self.rider.x += (self.px - 22 * self.side - self.rider.x) * min(1, dt * 9)
            self.rider.h += (self.ph - 24 - self.rider.h) * min(1, dt * 9)
            self.rider.angle = self.vx * 0.1 + math.sin(self.time * 7) * 8
        if self.ph < self.rows[9].h - 30 and not self.passed:
            self.passed, self.floats = True, self.ghost(146, self.ph - 215, 812)
        if self.floats:
            one = self.floats
            one.x, one.angle = 146 + 9 * math.sin(self.time * 1.2), 5 * math.sin(self.time * 1.9)
            one.h += 9 * math.sin(self.time * 2.3) * dt
            if one.h > self.ph - 80 and not one.called:
                one.called = True
                self.talk(one, "Hey, wait for me!", 2.4)
            if one.h > self.view + 290:
                one.remove()
                self.floats = None
        if self.ph < 250 and not self.crew:
            self.run(self.gather())
        if last and self.truck.row.n:
            self.truck.away()
            self.truck = Truck(self, self.rows[0], 236)
            self.truck.pile = 4
        if self.ph < self.rows[0].h + 34:
            self.phase = "end"
            self.run(self.home())

    def gift(self, row, high, cross, then):
        """Everybody has found some more cans, and they throw them right across his way, one line after the other."""
        door = min(row.doors, key=lambda d: abs(abs(d.x - cross) - 100))
        self.turn_door(door, "open")
        self.sound("door_open")
        self.steps_out(door)
        way = 1 if cross > door.x else -1
        many = 4 if row.n % 2 or high > 200 else 3
        yield 0.12
        for i in range(many):
            if door.somebody and not door.somebody.gone:
                door.somebody.hop(6, 0.12)
            # it's at its highest right when he comes by
            to, up = cross + (then - cross) * i * 0.13, high - i * 12
            soon = max(0.4, (self.ph + 26 - (row.h + 46 + up)) / self.speed_down)
            can = self.throw(door.x + 14 * way, row.h + 46, to, row.h, up, 2 * up / soon ** 2)
            can.off = (to - can.x) / soon
            can.k = can.y = 824                             # in front of the giant bag, or he couldn't see them coming
            yield 0.09

    def home(self):
        """He lands in the truck, and everybody is there."""
        truck, self.truck.push = self.truck, 420
        self.ph = truck.row.h + 30
        self.vx = self.vh = 0
        self.score = self.loaded = self.loaded + self.bag_has
        self.bag_has = 0
        self.sound("crate")
        self.sound("metal")
        self.shake(8, 0.4)
        self.freeze(0.08)
        self.darkness = 0.05
        truck.tips = 190
        cap = self.put(Actor("wheel", joint="middle", scale=0.62, shadow=False), truck.x + 175, 8, 722)
        self.run(self.rolls_off(cap))
        for i in range(9):
            can = self.throw(self.px, 60, truck.x + random.randint(-10, 200), 40, random.randint(60, 170))
            can.fresh = self.time + 9
            can.k = can.y = 699
        self.burst("confetti", (self.px, self.high(90)), 20)
        if self.rider:
            self.rider.remove()
        chute = self.chute
        for one in self.crew:
            for when in (0.05, 0.75, 1.5):
                self.after(when + random.uniform(0, 0.4), one.hop, random.randint(12, 22), 0.35)
        self.run(self.comes_late(192))
        for row in self.rows[:4]:
            for door in row.doors:
                self.turn_door(door, "open")
                self.steps_out(door)
                if door.somebody:
                    self.after(random.uniform(0.1, 0.9), door.somebody.hop, 14, 0.3)
        for i in range(30):
            chute.h += 1.4
            chute.x += 2.4
            chute.angle += 1.5
            chute.alpha = 1 - i / 30
            yield
        chute.remove()
        yield 0.5
        self.talk(truck.driver, "Everybody say beans!", 1.7)
        yield 1.5
        truck.driver.hush()
        self.thor.say("Beans!", 1.2, big=True)
        for one in self.crew:
            one.hop(20, 0.4)
        self.thor.hop(16, 0.4)
        yield 0.25
        self.sound("shutter")
        flash = Box(320, 300, 700, 320, "#ffffff", layer="screen", alpha=0.8)
        for i in range(20):
            flash.alpha = 0.8 * (1 - i / 20)
            yield
        flash.remove()
        yield 0.7
        many = self.loaded
        self.finish("%d %s for the food bank" % (many, "can" if many == 1 else "cans"),
                    "Your bag ripped %s." % ("once" if self.ripped == 1 else "%d times" % self.ripped) if self.ripped else "Your bag never ripped.",
                    "%s thought you had candy." % ("One kid" if self.hugs == 1 else "%d kids" % self.hugs) if self.hugs else None)

    def ghost(self, x, h, k):
        """One of the friends is dressed up as a ghost and had an idea with balloons."""
        one = self.put(Actor(GHOST, joint="bottom", shadow=False), x, h, k)
        one.play("wait", 1.4, again=True)
        one.called = False
        one.balloons = [Actor(name, shadow=False) for name in ("balloon-red", "balloon-teal", "balloon-gold", "balloon-blue", "balloon-red")]
        for balloon, (far, up) in zip(one.balloons, ((-15, -66), (0, -64), (15, -67), (-8, -84), (8, -86))):
            one.attach(balloon, far, up, behind=True)
        return one

    def comes_late(self, x):
        """He gets there right in time for the picture, and the balloons go on without him."""
        yield 0.15
        one = self.ghost(x, self.view + 300, 750)
        self.crew.append(one)
        top = one.h
        for i in range(120):
            left = 1 - (i + 1) / 120
            one.h = -12 + (top + 12) * left ** 1.6
            one.x, one.angle = x + 14 * math.sin(left * 8) * left, 9 * math.sin(left * 7) * left
            yield
        one.angle = 0
        self.sound("pop")
        for balloon in one.balloons:
            one.drop(balloon)
        for i in range(150):
            for j, balloon in enumerate(one.balloons):
                balloon.z += 1.6 + 0.3 * j
                balloon.x += 0.5 * math.sin(i * 0.06 + j)
            yield

    def gather(self):
        """Everybody hears him coming and runs to the truck, from both sides."""
        for row in self.rows[:5]:                           # the ones up on the porches come down too, so nobody is there twice
            if row.mate:
                row.mate.remove()
                row.mate = None
        seen = [door.who for row in self.rows[:5] for door in row.doors]
        more = [name for name in NEIGHBORS if name not in seen][:4]
        friends = shuffled([name for name in FRIENDS if name != GHOST])
        friends.insert(3, GHOST)
        for i, name in enumerate(friends + shuffled(list(KIDS) + ["coat", "raccoon"] + more)):
            if name == GHOST:
                continue                                    # he's still up there on his balloons
            back, left = i < 8, i % 8 < 4
            x = (28, 84, 138, 192, 448, 502, 558, 612)[i % 8] + (0 if back else 27 if left else -27)
            one = self.put(Actor(name, shadow=False), x + (-250 if left else 250), -12 if back else -44, 750 if back else 760)
            one.to, one.late = x, random.uniform(0, 0.35)
            one.face = "east" if left else "west"
            if back:
                one.play("trick", 0.5, again=True)
            self.crew.append(one)
        while any(one.x != one.to for one in self.crew):
            for one in self.crew:
                one.late -= self.dt
                if one.late < 0 and one.x != one.to:
                    one.x += clamp(one.to - one.x, -260 * self.dt, 260 * self.dt)
                    if one.x == one.to:
                        one.face = "south"
                        if one.k == 750:
                            one.play("wait", 1.4, again=True)
            yield

    def rolls_off(self, cap):
        """One of the hubcaps has had enough."""
        up = 210
        while cap.x < 700 and not cap.gone:
            cap.x += 150 * self.dt
            cap.angle += 520 * self.dt
            up -= 900 * self.dt
            cap.h += up * self.dt
            if cap.h < -14:
                cap.h, up = -14, abs(up) * 0.55
            yield

    # ---- how he looks

    def looks_down(self):
        yield 0.3
        self.gazes = self.time + 0.7

    def dress(self):
        """Which of his pictures fits what he's doing."""
        thor = self.thor
        thor.x, thor.h = self.px, self.ph - 2
        thor.flip = self.side < 0
        thor.angle = 0
        if self.phase == "down":
            thor.picture = SHOTS[22 + int(self.time * 5) % 3] if abs(self.vx) < 70 else SHOTS[25 + int(self.time * 6) % 3]
            thor.angle = clamp(self.vx * 0.07, -14, 14)
            self.chute.x, self.chute.h = self.px - self.vx * 0.06, self.ph + 48
            self.chute.angle = clamp(self.vx * 0.09, -16, 16)
        elif self.phase == "end":
            thor.picture = SHOTS[49 + int(self.time * 10) % 11]
        elif self.phase == "sheet":
            thor.picture = SHOTS[45]
        elif self.phase == "load":
            thor.picture = SHOTS[49 + int(self.time * 10) % 11]
        elif self.stun > 0:
            thor.picture = SHOTS[29 + int(self.time * 8) % 3]
        elif self.ground:
            if abs(self.vx) > 24:
                self.ran += abs(self.vx) * self.dt
                thor.picture = SHOTS[int(self.ran / 15) % 9]
            else:
                thor.picture = SHOTS[48 if self.time < self.gazes else 9]
        elif self.vh > 260:
            thor.picture = SHOTS[15 if abs(self.vx) < 60 else 16]
        elif self.vh > -160:
            thor.picture = SHOTS[17 if abs(self.vx) > 60 else 20]
        elif self.vh > -330:
            thor.picture = SHOTS[18]
        else:
            thor.picture = SHOTS[19]
        if self.phase != "down":
            # he runs past in front of the truck, and inside of it he's behind its side
            for thing, k in ((thor, 740), (self.bag, 739)):
                thing.k = thing.y = k - 40 if self.phase in ("load", "end") else k
        self.number.x, self.number.y = self.bag.x, self.high(self.bag.h) + 34
        self.number.alpha = clamp(1.6 - (self.time - self.shown), 0, 1) if self.phase in ("climb", "top") else 0


class Truck:
    """The red pickup from Kiwanis. x is its back end, and he fits into its bed."""

    def __init__(self, game, row, x):
        self.game, self.row, self.x, self.to = game, row, x, x
        self.sits, self.push, self.go, self.pile, self.tips, self.waits_since, self.nose = 0, 0, 0, 0, 0, 0, 0
        self.stands = x > -100
        h = row.h - 8 if row.n else -20
        self.h = h
        self.body = game.put(Actor("pickup", shadow=False), x + 96, h, 720)
        self.wheels = [game.put(Actor("wheel", joint="middle", shadow=False), x + far, h + 16, 721) for far in WHEELS]
        self.driver = game.put(Actor("grandmother", face="east", shadow=False), x + SEAT, h + 26, 718)
        self.light = game.put(Actor(None, shines=80), x + 220, h + 30, 717)
        self.heap = game.put(Actor("hill_heap", alpha=0, shadow=False), x + 52, h + 30, 719)

    def step(self, dt):
        """It rolls to where it has to be, and the springs go up and down."""
        if self.go:
            self.x += self.go * dt
            if self.x > 800:
                self.x = 800
        else:
            self.x += clamp((self.to - self.x) * 5, -520, 520) * dt
            self.stands = abs(self.to - self.x) < 60 and self.stands or abs(self.to - self.x) < 8
        self.push += (-420 * self.sits - 13 * self.push) * dt
        self.sits += self.push * dt
        if self.tips or self.nose:
            self.nose += self.tips * dt
            self.tips -= 640 * dt
            if self.nose <= 0:
                self.nose, self.tips = 0, -self.tips * 0.35 if self.tips < -60 else 0
        lean = math.sin(math.radians(self.nose))
        self.body.x, self.body.h, self.body.angle = self.x + 96, self.h - self.sits + 67 * lean, -self.nose
        self.driver.x, self.driver.h, self.driver.angle = self.x + SEAT - 26 * lean, self.h + 26 - self.sits + 98 * lean, -self.nose
        self.light.x = self.x + 220
        self.heap.x, self.heap.h = self.x + 52, self.h + 22 + self.pile * 5 - self.sits
        self.heap.alpha = 1 if self.pile else 0
        for wheel, far in zip(self.wheels, WHEELS):
            wheel.x, wheel.h = self.x + far, self.h + 16 + (far - 29) * lean
            wheel.angle = self.x * 3.5

    def away(self):
        for thing in [self.body, self.driver, self.light, self.heap] + self.wheels:
            thing.remove()
