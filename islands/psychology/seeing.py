"""Psychology, year 1. Friends throw things at Thor and he catches them with a net. What he doesn't see is what the test is about.

Where everything is only depends on two clocks, so it can stand still and run backwards: T for what gets thrown, and
air for the lamps, the petals and the moths."""
import math
import random

from minigame import Actor, Board, Button, Game, KeyPlate, Line, Words, clamp, people, pictures, shuffled

FRIENDS = {"l": "girl-goggles", "r": "boy-letterman", "u": "girl-red-braids"}
READERS = ["host_boy", "girl-curls", "boy-knit-hat", "boy-red-hair"]              # whoever has the red notebook. It's never the same one
people(" ".join(list(FRIENDS.values()) + READERS[1:]))

THINGS = "pillow bucket clock cactus teapot sneaker cone pumpkin donut ducky melon bell cake books boot goose umbrella sofa".split()
CALLED = {"clock": "alarm clock", "cone": "pine cone", "ducky": "rubber duck", "melon": "watermelon"}
# these stay on his head for a moment when he misses them, and everything else bounces off
STAYS = ("bucket", "clock", "pumpkin", "ducky", "cake", "goose", "umbrella", "teapot")
OVER = ("bucket", "cake", "teapot")                                                # and these land upside down
HEAVY = ("sofa", "bucket", "clock", "pumpkin", "bell", "books", "teapot", "melon")
SOUND = {"pillow": "cloth", "bucket": "metal", "clock": "bell", "cactus": "stick", "teapot": "glass", "sneaker": "board", "cone": "tap",
         "pumpkin": "fruit", "donut": "plop", "ducky": "cork_pop", "melon": "fruit", "bell": "bell", "cake": "plop", "books": "book_close",
         "boot": "stick", "goose": "gull", "umbrella": "sail", "sofa": "cloth"}
pictures("throw.png", 56, 56, " ".join(THINGS), whole=True)
pictures("net-side.png", 114, 67, "side_0 side_1 side_2 side_3", whole=True)
pictures("net-up.png", 80, 77, "up_0 up_1 up_2 up_3 up_4 up_5", whole=True)
pictures("net-duck.png", 100, 63, "duck_0 duck_1 duck_2 duck_3 duck_4", whole=True)
pictures("owls.png", 268, 120, " ".join("owl_%d" % i for i in range(10)), whole=True)
pictures("bear_walk.png", 46, 71, " ".join("bear_walk_%d" % i for i in range(16)))
for soft, wide, tall in (("soft_glow", 72, 72), ("net", 128, 80), ("hub_arrow", 42, 42), ("disc", 208, 208), ("pale", 208, 208), ("rim", 208, 208), ("rim_2", 208, 208),
                         ("lamp_on", 144, 150), ("lamp_off", 144, 150)):
    pictures(soft + ".png", wide, tall, soft, whole=True)

# Under every step of a test stands who throws in it: l left, r right, u from above, d is the owl, and two letters are two right behind
# each other. With a capital letter the arrow points to the wrong side first. A dot is a rest, and a rest is what somebody slow needs to turn
TESTS = {  # steps in a minute, how long a thing is in the air, and who throws
    1: (76, 1.5, [". l ll r r u u . d", ". ll l u u r rr . d"]),
    2: (98, 0.6, [". uu . r r . ll l . d", ". l ll . uu u . r rr", ". r l l uu . r r ll l u . d"]),
    3: (105, 0.6, [". Rr r . ll l . uu u r . d", ". Ll l . r rr u u l ll . d", ". Rr r l u uu r l . d"]),
}
EASIER = 0.06                                       # every lost round makes everything so much slower
LEAD, FLIP, EARLY, LATE = 1.1, 0.75, 0.08, 0.2      # the arrow shows a side this long before, a wrong one turns around FLIP before, and so much too early or too late still counts
MOST, KNOT = 4, 1.3                                 # more turns into nothing than that in a second and a half, and for so long his head is in his own net
SIDES = {"l": ("left", "Left", 206, 268), "r": ("right", "Right", 434, 268), "u": ("up", "Up", 392, 158), "d": ("down", "Duck", 320, 294)}
STORM = 16                                          # so many fly around him at the end
SURE = 8                                            # after so many in a row he doesn't need to see every key any more
STARS = ("a star", "two stars", "three stars")
SHOUTS = {"l": "Left!", "r": "Right!", "u": "Up!", "d": "Duck!"}

HUB = (320, 128)
NET = {"l": (238, 220), "r": (402, 220), "u": (320, 156), "0": (376, 190)}          # the middle of the ring
FROM = {"l": (108, 212), "r": (532, 212), "u": (190, 84)}
TURN = {"l": 180, "u": 270, "r": 360, "0": 318}                                     # which way the net points, and "0" is on his shoulder
HOLD = {"l": (302, 220), "u": (320, 220), "r": (338, 220), "0": (334, 234)}
POINTS = {"l": 180, "r": 0, "u": 270, "d": 90}
SLANT = 12.2                                         # the handle isn't quite straight in the painting
KEYS = {"left": "l", "right": "r", "up": "u"}
HEAD = 192
HEAP = [(0, 0), (-28, 0), (28, 0), (-14, -18), (15, -18), (-55, 1), (54, 1), (0, -35), (-42, -17), (42, -17)]
SIDE = {"l": 188, "r": 452}
LAMPS = [(28, 53), (138, 63), (470, 59), (548, 66), (626, 53)]                      # where they hang from the ropes in the painting
FAR = 1e9
BEAR_IN, BEAR_X, BEAR_WAVES, BEAR_WALKS = 676, 470, 2.0, 104
HILL = 380                                           # where everything lies in the end
RING = 16                                            # so far the wooden ring hangs down under the lantern's shoulders


def arc(a, b, u, high):
    """The way from a to b, with u from 0 to 1. high is how far up it goes on the way."""
    return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u - high * 4 * u * (1 - u)


def step_of(x):
    """How somebody in a bear costume looks who has got to x. It goes by the place and not by the time, so the feet never slide."""
    return "bear_walk_%d" % (int(-x / 74 * 16) % 16)


class Fly:
    """One thing that gets thrown. Where it is only depends on the time."""

    def __init__(self, when, side, what, air):
        self.when, self.side, self.what, self.air = when, side, what, air
        self.got = None                              # True is in the net, False is on his head
        self.at = when
        self.until = FAR                             # then something newer takes its place in the heap
        self.place = self.actor = None
        self.lies = False                            # True once it's on the heap and stays there
        self.high = random.uniform(30, 52) if side == "u" else random.uniform(54, 92)
        self.spin = random.choice((-1, 1)) * random.uniform(190, 380)
        self.rest = random.uniform(-24, 24)

    def where(self, t, net):
        """x, y, angle and how much of it can be seen, or None"""
        early = t - self.when + self.air
        if early < 0 or t >= self.until:
            return None
        if self.got is None or t < self.at:
            x, y = arc(FROM[self.side], NET[self.side], min(1, early / self.air), self.high)
            if early > self.air:                     # too late for the middle of the net, but it isn't at his head yet
                x, y = arc((x, y), (320, HEAD - 6), min(0.6, (early - self.air) * 3), 0)
            return x, y, self.spin * (t - self.when) + self.rest, 1
        late = t - self.at
        if self.got:
            if late < 0.09:
                return net[0], net[1], self.rest, 1
            u = (late - 0.09) / 0.36
            if u >= 1:
                return self.place[0], self.place[1], self.rest, 1
            x, y = arc(NET[self.side], self.place, u, 52)
            return x, y, self.rest + self.spin * (1 - u) * 0.6, 1
        start = arc(NET[self.side], (320, HEAD - 6), 0.6, 0)
        if late < 0.09:
            x, y = arc(start, (320, HEAD - 6), late / 0.09, 6)
            return x, y, self.rest, 1
        way = -1 if self.side == "r" else 1
        if self.what in STAYS and late < 0.95:
            wobble = math.sin(late * 15) * 7 * (1 - late)
            return 320 + wobble * 0.6, HEAD - (-3 if self.what in OVER else 14), wobble + (180 if self.what in OVER else 0), 1
        u = (late - (0.95 if self.what in STAYS else 0.09)) / 0.55
        if u >= 1:
            return None
        x, y = arc((320, HEAD - 8), (320 + way * 62, 262), u, 34)
        return x, y, self.rest + way * u * 300, 1 if u < 0.7 else (1 - u) / 0.3


class Seeing(Game):
    title = "Seeing Things"
    how = "Friends throw things at you from three sides. Catch them with your net."
    controls = [("left up right", "turn the net"), ("down", "duck under the owl"), ("mouse", "points the net, and down to duck")]
    arrows_by = "mouse"
    scene = "garden"
    moves = []
    goals = ("Catch 52", "Catch 82", "Catch 95")
    first_star = ("Catch 50", "Catch 48")
    sounds_like = "garden"
    school = "In Intro to Psychology you do a research project of your own."
    called = "the test"

    # ---- the place

    def start(self):
        self.T = self.air = 0
        self.pace = self.drift = 1                   # how fast the two clocks run
        self.part = "first"
        self.wanted = [int(g.split()[1]) for g in self.goals]
        self.count = self.row = self.given = 0
        self.lit = 1
        self.turns, self.downs, self.dips, self.hits = [(-9, "0", "0")], [], [], []
        self.swings, self.knot, self.knots = [], -9, 0
        self.flies, self.going, self.groups = [], [], []
        self.lying = {"l": [None] * 10, "r": [None] * 10}
        self.filled = {"l": 0, "r": 0}
        self.bag, self.swirl = [], []
        self.dx = self.dy = 0                        # he stands somewhere else at the end
        self.bear_from = self.spins_from = FAR
        self.loot = self.pressed = self.last_way = None
        self.seen = self.wheel_time = self.sheet_time = self.caught_bear = None
        self.all = 4 + sum(len([c for c in row if c not in ". "]) for n in TESTS for row in TESTS[n][2]) + STORM
        self.tips = [KeyPlate(), KeyPlate()]         # the key for the next one, and a pale one for the one after that
        self.easy = 1 + EASIER * self.lost_rounds

        self.front = Actor("hedge", 320, 346, shadow=False)
        self.banner_ = Actor("banner_small", 156, 206, shadow=False)
        self.lamps = [Actor("lamp_off", x, y, joint=(72, 50)) for x, y in LAMPS]
        self.friends = {side: Actor(who, *at) for (side, who), at in zip((("l", FRIENDS["l"]), ("r", FRIENDS["r"]), ("u", FRIENDS["u"])), ((92, 262), (548, 262), (176, 178)))}
        self.friends["l"].face, self.friends["r"].face, self.friends["u"].face = "east", "west", "south-east"
        self.reader = Actor(READERS[0], 604, 298)
        self.readers = 0
        self.disc = Actor("disc", HUB[0], 232, z=232 - HUB[1], joint="middle")
        self.rim = Actor("rim", HUB[0], 232.5, z=232.5 - HUB[1], joint="middle")
        self.arrow = Actor("hub_arrow", HUB[0], 233, z=233 - HUB[1], joint="middle", alpha=0)
        self.thor = Actor("up_5", 320, 256)
        self.net = Actor("net", 330, 257, z=40, joint=(33, 52))
        self.owl = Actor("owl_0", 320, 259, alpha=0, shadow=False)
        self.flies_ = [Actor("soft_glow", 0, 299, joint="middle", scale=0.16) for i in range(6)]
        self.moths = [Actor("moth", 0, 300, joint="middle") for i in range(2)]
        self.light(1)
        self.first_four()
        self.see()

    def light(self, n):
        """So many of the five lamps burn."""
        for i, lamp in enumerate(self.lamps):
            if i < n and lamp.picture == "lamp_off":
                lamp.pop(1.12)
            lamp.picture = "lamp_on" if i < n else "lamp_off"
        self.lit = n

    def next_reader(self):
        """While nobody looks, somebody else takes the notebook."""
        self.readers += 1
        self.reader.remove()
        self.reader = Actor(READERS[self.readers], 604, 298, holds="notebook")

    # ---- what gets thrown, and when

    def first_four(self):
        """Four slow ones that wait for him. The first test comes right behind them, so both are in one list."""
        self.deck = []
        self.flies = [Fly(1.5 + 2.0 * i, side, self.next_thing(), 1.3) for i, side in enumerate("lrud")]
        self.waits = 4                               # so many of them still wait

    def next_thing(self):
        if not self.deck:
            self.deck = shuffled(THINGS)
        return self.deck.pop()

    def load(self, n):
        """Writes down everything that gets thrown in this test."""
        speed, air, rows = TESTS[n]
        step, air, steps = 60 / speed * self.easy, air * self.easy, " ".join(rows).split()
        self.step, start = step, self.T + 2 * step
        more = []
        for k, who in enumerate(steps):
            when = start + k * step
            for j, c in enumerate(who):
                if c == "d":
                    more.append(Fly(when, "d", "owl", max(0.7, air)))
                elif c != ".":
                    more.append(Fly(when + j * step / len(who), c.lower(), self.next_thing(), air))
                    more[-1].first_wrong = c.isupper()
        if n == 1:
            self.flies += more
        else:
            self.flies = more
        self.group(more if n > 1 else [])
        return start, start + len(steps) * step

    def group(self, flies):
        """Things from the same side right behind each other need one arrow."""
        self.groups, last = [], None
        for f in flies:
            if last and self.groups[-1][2] == f.side and f.when - last.when < 0.7 and not getattr(f, "first_wrong", False):
                self.groups[-1][1] = f.when
            else:
                shows = max(f.when - LEAD * self.easy, last.when + 0.05 if last else 0)
                other = None
                if getattr(f, "first_wrong", False) and f.when - FLIP > shows + 0.1:
                    other = {"l": "r", "r": "l", "u": random.choice("lr")}[f.side]
                self.groups.append([f.when, f.when, f.side, other, shows, False])
            last = f

    # ---- his hands

    def turn(self, side):
        since, _, now = self.turns[-1]
        if side == now or self.T < self.knot:
            return
        self.turns.append((self.T, now, side))
        self.sound("swish")
        if self.part == "test" and self.T - since > 0.04:        # a mouse on its way to the other side doesn't count
            self.swings = [t for t in self.swings if t > self.T - 1.5] + [self.T]
            if len(self.swings) > MOST:
                self.tangle()

    def tangle(self):
        """Whoever swings the net around like crazy catches himself."""
        self.swings, self.knot = [], self.T + KNOT
        self.knots += 1
        self.turns.append((self.T, self.turns[-1][2], "0"))
        self.float("Slower!", (320, 168))        # short words are twice as big
        self.sound("caught")
        self.shake(3, 0.2)

    def duck(self, seconds=0.35):
        if self.downs and self.downs[-1][1] >= self.T:
            self.downs[-1][1] = max(self.downs[-1][1], self.T + seconds)
        else:
            self.downs.append([self.T, self.T + seconds])

    def is_down(self, t):
        for a, b in reversed(self.downs[-6:] if self.part != "back" else self.downs):
            if a <= t:
                return t < b
        return False

    def way_of(self, x, y):
        """Which side of him that is. Under him is duck."""
        dx, dy = x - 320, y - 212
        if abs(dx) + abs(dy) < 22:
            return None
        if dy > 30 and abs(dx) < dy * 1.3:
            return "d"
        return ("r" if dx > 0 else "l") if abs(dx) > -dy * 1.1 else "u"

    def press(self, key):
        if key in ("space", "enter"):
            self.pressed = "space"
        if self.part == "storm" and key in ("left", "right", "up", "down"):
            self.spin()
        elif self.part == "jump" and key == "up":
            self.turn("u")
        elif self.part in ("first", "test"):
            if key == "down":
                self.duck()
            elif key in KEYS:
                self.turn(KEYS[key])

    def click(self, x, y, thing):
        self.pressed = getattr(thing, "answer", "space")
        if self.part == "storm":
            self.spin()
        else:
            self.points_at(x, y)

    def points_at(self, x, y):
        way = self.way_of(x, y)
        if self.part == "storm":
            if way and way != self.last_way:
                if self.last_way:
                    self.spin()
                self.last_way = way
        elif self.part == "jump":
            if way == "u":
                self.turn("u")
        elif self.part in ("first", "test") and way:
            if way == "d":
                self.duck(0.1)
            else:
                self.turn(way)

    # ---- in the net or on his head

    def update(self, dt):
        if self.mouse and (self.mouse_moved or self.way_of(*self.mouse) == "d" and self.downs and self.downs[-1][1] > self.T - 0.05):
            self.points_at(*self.mouse)
        if self.held("down") and self.part in ("first", "test") and self.downs:
            self.duck(0.06)
        self.air += dt * self.drift
        self.T += dt * self.pace
        if self.part == "first":
            self.hang()
        if self.part in ("first", "test"):
            self.judge()
        self.see()
        self.show_keys()

    def hang(self):
        """The first four stay in the air next to him until he turns the right way."""
        for f in self.flies[:4]:
            if f.got is None:
                right = self.is_down(self.T) if f.side == "d" else self.turns[-1][2] == f.side and not self.is_down(self.T)
                if not right and self.patience > 0 and self.T > f.when - 0.16:
                    self.T = f.when - 0.16
                    self.patience -= self.dt
                    # only the thing in the air stands still. he gets up again and the net still turns
                    when, was, now = self.turns[-1]
                    self.turns[-1] = (when - self.dt, was, now)
                    if self.downs:
                        self.downs[-1] = [at - self.dt for at in self.downs[-1]]
                return

    patience = 7

    def judge(self):
        t, side, down = self.T, self.turns[-1][2], self.is_down(self.T)
        for f in self.flies:
            if f.got is None:
                if t < f.when - EARLY:
                    return
                if t >= self.knot and (down if f.side == "d" else side == f.side and not down):
                    self.caught(f)
                elif t > f.when + LATE:
                    self.missed(f)

    def caught(self, f):
        f.got, f.at = True, max(f.when, self.T)
        self.count += 1
        self.row += 1
        self.patience = 7
        if f.side == "d":
            self.sound("wings")
        else:
            self.lay(f)
            self.swings = self.swings[:-1]           # this turn was a good one
            self.dips.append((f.at, 7 if f.what in HEAVY else 3))
            self.sound("caught")
        if self.row % 4 == 0 and self.lit < 5 and not (self.part == "test" and self.nth == 3):
            self.light(self.lit + 1)
            self.sound("lamp_on")
        self.reached()
        self.tell()

    def lay(self, f):
        side = f.side if f.side in "lr" else "l" if self.filled["l"] <= self.filled["r"] else "r"
        k = self.filled[side] % 10
        self.filled[side] += 1
        old = self.lying[side][k]
        if old:
            old.until = f.at + 0.4
            if old not in self.flies:
                self.going.append(old)
        self.lying[side][k] = f
        dx, dy = HEAP[k]
        f.place = SIDE[side] + dx, 274 + dy

    def missed(self, f):
        f.got, f.at = False, self.T
        self.row = 0
        self.hits.append((self.T, f.what))
        left = [t for t, was, now in self.turns[-3:] if was == f.side and f.when - 0.4 < t < f.when]
        self.float("Too early" if left else "Too late", SIDES[f.side][2:] if f.side == "d" else (266 if f.side == "u" else SIDES[f.side][2], 176))
        self.sound("wings" if f.side == "d" else SOUND[f.what])
        self.shake(3, 0.15)
        if f.side != "d":
            self.burst("stars", (320, HEAD), 4)
            self.friends[f.side].hop()
        if self.lit > 1 and not (self.part == "test" and self.nth == 3):
            lamp = LAMPS[self.lit - 1]
            self.light(self.lit - 1)
            self.burst("smoke", (lamp[0], lamp[1] + 30), 5)
        self.tell()

    def tell(self):
        if self.part == "test":
            self.call(self.line, self.so_far())

    def so_far(self):
        """How many he has, and how many the next star costs."""
        for much, stars in zip(self.wanted, STARS):
            if self.count < much:
                return "%d of %d for %s" % (self.count, much, stars)
        return "%d caught" % self.count

    def show_keys(self):
        """The key for the next one hangs on the side it comes from. Later the arrow says it, and a key only comes back after a miss."""
        tip, later = self.tips
        side = after = None
        if self.part in ("first", "test") and self.T >= self.knot:
            if self.part == "first" or self.nth == 1:
                for f in self.flies:
                    if f.got is None:
                        if self.T < f.when - f.air + 0.1:
                            break
                        if not side:
                            side = f.side
                        elif f.side != side:
                            after = f.side
                            break
            elif self.groups and self.arrow.alpha == 1 and (self.row < 2 or self.lost_rounds or self.shows == "d" and self.nth == 2):
                side = self.shows
        sure = self.part == "test" and self.row >= SURE
        for plate, which, now in ((tip, side, not sure or side == "d"), (later, None if sure else after, False)):
            if which:
                key, word, plate.x, plate.y = SIDES[which]
                plate.layer = "screen" if self.part == "test" and self.nth == 3 else "air"
                if which == "u" and plate.layer == "screen":
                    plate.x, plate.y = 478, 142      # next to the lantern and not behind it
                plate.show(key, word, now)
            else:
                plate.show()

    # ---- everything where it belongs at this moment

    def see(self):
        t = self.T
        if self.part not in ("storm", "sheet", "over"):
            self.see_him(t)
            self.see_things(t)
        self.see_air(self.air)
        if self.bear_from < FAR:
            self.see_bear(t - self.bear_from)
        if self.spins_from < FAR and self.part == "test":
            self.see_wheel(t - self.spins_from)
        if self.groups:
            self.see_arrow(t)

    def see_him(self, t):
        thor, net = self.thor, self.net
        when, was, side = self.turns[0]
        for when, was, side in reversed(self.turns):
            if when <= t:
                break
        late = t - when
        u = late / 0.08
        way = 1 if TURN[side] > TURN[was] else -1
        if u < 1:
            angle = TURN[was] + (TURN[side] - TURN[was]) * u
            hx, hy = HOLD[was][0] + (HOLD[side][0] - HOLD[was][0]) * u, HOLD[was][1] + (HOLD[side][1] - HOLD[was][1]) * u
        else:
            angle = TURN[side] + way * 11 * math.exp((0.08 - late) * 15) * math.cos((late - 0.08) * 34)
            hx, hy = HOLD[side]
        dip = swell = 0
        for at, much in reversed(self.dips):
            if at <= t:
                gone = t - at
                if gone < 0.6:
                    dip, swell = much * math.exp(-gone * 8), 0.13 * math.exp(-gone * 13)
                break
        if side == "l":
            angle -= dip * 1.4
        elif side == "r":
            angle += dip * 1.4
        hy += dip * 0.7
        lift = tilt = 0
        if self.knot - KNOT < t < self.knot:
            gone = t - self.knot + KNOT
            swing = math.sin(gone * 20) * math.exp(-gone * 3)
            thor.picture, thor.flip = "up_5", False
            thor.x, thor.y, thor.z, thor.angle = 320 + self.dx + swing * 4, 256 + self.dy, 9 * abs(swing), swing * 7
            net.angle, net.scale = 92 + swing * 16 + SLANT, 1 + 0.12 * math.exp(-gone * 9)
            net.x, net.y, net.z = thor.x + 2, thor.y + 1, 121 - 26 * min(1, gone / 0.08) + thor.z + 26
            self.ring = thor.x, 200
            return
        for at, what in reversed(self.hits):
            if at <= t:
                gone = t - at - 0.08
                if 0 < gone < 0.7:
                    tilt = 9 * math.sin(gone * 26) * math.exp(-gone * 6)
                    if what == "umbrella":
                        lift = 20 * math.sin(gone / 0.7 * math.pi)
                break
        down = self.is_down(t)
        if down:
            picture = "duck_2"
            net.y, hx, hy, angle = 257, 372 if side != "l" else 268, 246, 366 if side != "l" else 174
        elif side == "0":
            picture = "up_5"
        elif side == "u":
            picture = "up_2" if late < 0.3 or dip > 1 else "up_3"
        else:
            picture = "side_1" if dip > 1.5 else "side_2"
        thor.picture, thor.flip = picture, side == "l"
        hx, hy = hx + self.dx, hy + self.dy
        thor.x, thor.y = 320 + self.dx + (way * 3 * (1 - u) if u < 1 else 0), 256 + self.dy
        thor.z, thor.angle = lift, tilt
        net.x, net.y, net.angle, net.scale = hx, thor.y + (-1 if side in "u0" and not down else 1), angle + SLANT, 1 + swell
        net.z = net.y - hy + lift
        turned = math.radians(angle)
        self.ring = hx + 64 * math.cos(turned), hy + 64 * math.sin(turned) - lift

    def see_things(self, t):
        lean = {"l": 0, "r": 0, "u": 0}
        owl = None
        for f in self.flies:
            early = t - f.when + f.air
            if early < -0.3:
                continue
            if f.side == "d":
                if early >= 0 and t < f.when + 1.5:
                    owl = f
                continue
            if f.lies:
                if f.at + 0.5 < t < f.until:
                    continue
                f.lies = False
            if early < 0.2:
                lean[f.side] = -13 * (1 + early / 0.3) if early < 0 else 13 * (1 - early / 0.2)
            where = f.where(t, self.ring)
            if where:
                if not f.actor:
                    f.actor = Actor(f.what, where[0], 258, joint="middle")
                lying = f.got and t > f.at + 0.45
                a = f.actor
                a.x, a.angle, a.alpha = where[0], where[2], where[3]
                a.y = f.place[1] + 16 if lying else 259
                a.z = a.y - where[1]
                f.lies = lying
            elif f.actor:
                f.actor.remove()
                f.actor = None
        for f in self.going[:]:
            if t >= f.until:
                self.going.remove(f)
                if f.actor:
                    f.actor.remove()
        for side, a in lean.items():
            self.friends[side].angle = -a if side == "r" else a
        self.see_owl(owl, t)

    def see_owl(self, f, t):
        owl = self.owl
        if not f:
            owl.alpha = 0
            return
        u = (t - f.when + f.air) / f.air
        if f.got is None or t < f.at or u < 1:
            x, y, n = 320 + 46 * math.cos(u * 3), 74 + 116 * u * u, int(clamp(u * 7, 0, 7))
        elif f.got:
            v = (t - f.when) / 0.5
            x, y, n = 320 - 46 * (1 + v), 190 - 330 * v * v, 8 if v < 0.2 else 9
        else:
            v = t - f.at
            if v < 1:
                x, y, n = 320 + 2 * math.sin(v * 20), HEAD + 4, 3 if int(v * 9) % 2 else 2
            else:
                x, y, n = 320 - 200 * (v - 1), HEAD - 420 * (v - 1), 4
        if self.part == "test" and self.nth == 3:
            # in the dark there's only a pair of eyes, and they come from the side, so nothing gets in front of the lantern's face
            side = -1 if int(f.when * 7) % 2 else 1
            if u < 1:
                x, y = 320 + side * 190 * (1 - u) * (1 - u * 0.3), 150 + 40 * u
            elif f.got:
                x, y = 320 - side * 420 * (u - 1), 190 - 60 * (u - 1)
            owl.picture, owl.x, owl.z, owl.alpha = "owl_eyes", x, owl.y - y, 1 if int(t * 5) % 9 else 0
            return
        owl.picture, owl.x, owl.z, owl.alpha = "owl_%d" % n, x, owl.y - y, 1

    def see_air(self, a):
        for i, lamp in enumerate(self.lamps):
            lamp.angle = 5 * math.sin(a * 1.2 + i * 1.9)
        for i, p in enumerate(self.flies_):
            # fireflies
            p.x = (i * 113 + 26 * math.sin(a * 0.5 + i * 2.1) + a * 3) % 664 - 12
            p.z = p.y - (150 + i * 37 % 120 + 16 * math.sin(a * 0.8 + i))
            p.alpha = max(0, math.sin(a * 1.6 + i * 1.7))
        self.rim.picture = "rim_2" if int(a * 4) % 2 else "rim"
        for i, m in enumerate(self.moths):
            x, y = LAMPS[(i * 2) % 5]
            m.x, m.z = x + 30 * math.sin(a * 1.7 + i * 2), m.y - (y + 32 + 20 * math.sin(a * 2.9 + i))
            m.picture = "moth_open" if int(a * 9 + i) % 2 else "moth"

    def see_bear(self, t):
        bear, prize = self.bear, self.prize
        walk = (BEAR_IN - BEAR_X) / BEAR_WALKS
        if t < 0 or t > walk + BEAR_WAVES + (BEAR_X + 40) / BEAR_WALKS:
            bear.alpha = prize.alpha = 0
            return
        bear.alpha = 1
        if walk <= t < walk + BEAR_WAVES:
            bear.x, bear.picture = BEAR_X, "bear_up" if int(t * 4) % 2 else "bear"
        else:
            bear.x = BEAR_IN - BEAR_WALKS * t if t < walk else BEAR_X - BEAR_WALKS * (t - walk - BEAR_WAVES)
            bear.picture = step_of(bear.x)
        if bear.x < SIDE["l"] + 16 and self.loot is None and self.part == "test":
            # on his way out he takes the newest thing off the heap on the left
            lies = [f for f in self.lying["l"] if f and f.at < self.T - 0.5]
            if lies:
                f = max(lies, key=lambda one: one.at)
                f.until = self.T
                self.lying["l"][self.lying["l"].index(f)] = None
                self.loot, self.loot_from, prize.picture = f.what, t, f.what
        prize.alpha = 1 if self.loot and t >= self.loot_from else 0
        prize.x, prize.z = bear.x - 17, prize.y - 216

    def see_wheel(self, t):
        """1.2 turns a second, always the same, or it doesn't stay in his eyes."""
        self.disc.angle = -432 * (t * t / 2 if t < 1 else t - 0.5)

    def see_arrow(self, t):
        arrow = self.arrow
        for g in self.groups:
            first, last, side, other, shows, told = g
            if t < last + 0.04:
                if t < shows:
                    arrow.alpha = 0.35
                    arrow.scale = 1
                    return
                turned = other and t >= first - FLIP
                now = other if other and not turned else side
                since = t - (first - FLIP if turned else shows)
                arrow.alpha, arrow.angle, arrow.scale = 1, POINTS[now], 1 + 0.22 * math.exp(-since * 14)
                self.shows = now
                if not told or turned and told != "again":
                    g[5] = "again" if turned else "once"
                    if turned:
                        self.sound("tock")
                    else:
                        self.shouted = None
                        if self.shouts:
                            self.shout(side)
                return
        arrow.alpha = 0

    shows = shouted = None                           # what the arrow says right now, and what a friend shouted that's wrong
    shouts = 0
    asks = False                                     # True while the game waits for an answer

    def shout(self, side):
        """Every other time a friend shouts where it comes from, and every other shout is wrong."""
        self.shouts += 1
        if self.shouts % 2 == 0:
            wrong = self.shouts % 4 == 0
            word = random.choice([s for s in "lrud" if s != side]) if wrong else side
            self.shouted = word if wrong else None
            who = "l" if self.shouts % 8 < 4 else "r"
            self.friends[who].hop(8, 0.2)
            self.run(self.loud(SHOUTS[word], 74 if who == "l" else 540))

    def loud(self, text, x):
        """The shout comes out of the friend's mouth, and it's so big that he can't help reading it."""
        word = Words(text, x, 196, 2, "#ffe08a", plate=True, layer="air")
        try:
            for i in range(8):
                word.y -= 3
                yield 0.02
            yield 0.55
        finally:
            word.remove()

    # ---- the story

    def play(self):
        for f in self.flies[:4]:
            self.call({"l": "Catch it! Press left.", "r": "Now press right.", "u": "Now press up.", "d": "An owl! Press down to duck."}[f.side], "Or point there with the mouse")
            yield self.until(lambda: f.got is not None)
        yield 0.5
        yield from self.test(1, "Turn the net to what's coming!")
        yield from self.back_in_time()
        yield from self.test(2, "Watch the arrow!")
        yield from self.still_wheel()
        yield from self.lantern_comes()
        yield from self.test(3, "Watch the arrow on the nose!")
        yield from self.storm()
        yield from self.empty_sheet()
        yield from self.real_one()
        yield from self.results()

    def test(self, n, line):
        self.nth, self.line = n, line
        start, end = self.load(n)
        self.part = "test"
        self.tell()
        if n == 1:
            self.bear_from = start + 7 * self.step
            self.bear = Actor("bear", 0, 247, alpha=0)
            self.prize = Actor("donut", 0, 248, joint="middle", alpha=0)
        if n == 2:
            self.spins_from = self.T
            self.sound("wheel_starts")
            quiet = len(" ".join(TESTS[2][2][:2]).split())
            yield self.until(lambda: self.T > start + (quiet - 0.5) * self.step)
            self.shouts, self.line = 1, "Trust the arrow, not the shouts!"
            self.tell()
        yield self.until(lambda: self.T > end + 0.15)
        self.shouts = 0

    def back_in_time(self):
        """Everything stops, and he pulls the time back himself until he sees who was there."""
        self.part, now = "back", self.T
        self.pace = self.drift = 0
        self.sound("tape")
        self.call("Who walked by? Go back and look!", "Hold the left arrow or the mouse button")
        key = KeyPlate("left", "Hold", self.thor)
        goal = self.bear_from + (BEAR_IN - BEAR_X) / BEAR_WALKS + 0.9
        alone = 0
        while self.T > goal:
            on = self.held("left") or self.mouse_down
            alone = 0 if on else alone + self.dt
            self.pace = self.drift = (-3.6 if on or alone > 3 else 0)
            yield
        key.remove()
        self.pace = self.drift = 0
        self.darkness, self.bear.shines = 0.86, 96
        for f in self.flies:                         # what's in the air right now isn't in his way
            if f.actor and f.when - f.air < self.T < f.at + 0.45:
                f.actor.remove()
                f.actor = None
        self.sound("lamp_on")
        self.next_reader()
        self.call("A bear was here for nine seconds.", "He took your %s, too." % CALLED.get(self.loot, self.loot) if self.loot else None)
        yield 2.6
        self.call("Had you seen it?")
        yes, no = Button("Yes", 262, 292, key="left", clicks=True), Button("No", 378, 292, key="right", clicks=True)
        yes.answer, no.answer = "yes", "no"
        self.pressed, self.asks = None, True
        yield self.until(lambda: self.pressed in ("yes", "no"), 9)
        self.asks = False
        self.seen = self.pressed == "yes"
        self.sound("tap")
        yes.remove()
        no.remove()
        self.call("Half the people in the real test", "never saw it.")
        yield 1.9
        self.darkness, self.bear.shines = 0, 0
        self.pace = self.drift = 9
        yield self.until(lambda: self.T >= now)
        self.T, self.pace, self.drift = now, 1, 1
        self.bear_from = FAR
        self.bear.remove()
        self.prize.remove()

    def measure(self, word, seconds=12, deaf=1.0, **where):
        """How long it takes until he presses Space. Keys that are still from before don't count."""
        yield deaf
        self.pressed, self.asks = None, True
        key = KeyPlate("space", word, **where)
        gone = 0
        while self.pressed is None and gone < seconds:
            gone += self.dt
            yield
        key.remove()
        self.asks = False
        self.took = 0 if gone < 0.7 else gone + deaf

    def still_wheel(self):
        """Not one thing moves on the whole screen, and for him the wheel still turns."""
        self.groups, self.arrow.alpha = [], 0
        self.call("Look at the middle of the wheel.")
        yield 1.2                                    # until the owl has gone and nothing sits on his head any more
        self.part = "still"
        self.pace = self.drift = 0
        if self.downs:
            self.downs[-1][1] = min(self.downs[-1][1], self.T)
        self.knot = min(self.knot, self.T)           # time stands still now, and he shouldn't be stuck in his net for all of it
        self.arrow.alpha = 0
        self.groups = []
        pale = Actor("pale", self.disc.x, 232.2, z=232.2 - HUB[1], joint="middle", angle=self.disc.angle, alpha=0)
        self.call("The wheel has stopped.", "Keep looking at the middle.")
        for i in range(18):
            pale.alpha = (i + 1) / 18
            yield
        yield 1.2
        self.call("Now look at your real hand!", "Does it turn? Press Space when it stands still.")
        yield from self.measure("It stands still", who=self.thor)
        self.wheel_time = self.took + 1.9 if self.took else 0
        self.pale = pale
        self.sound("pencil")
        self.call("Your eyes got used to the turning.", "It turned for %.1f seconds." % self.wheel_time if self.wheel_time else None)
        yield 1.5

    def lantern_comes(self):
        """The wheel rolls away, the lamps go out, and something big comes down from above."""
        self.pace = self.drift = 1
        self.sound("wheel")
        self.call("Watch the arrow on the nose!")
        self.disc.remove()
        both = (self.pale, self.rim)
        speed = 0
        lamps = 0
        while self.rim.x < 800:
            speed += 520 * self.dt
            for one in both:
                one.x += speed * self.dt
                one.angle += speed * self.dt * 0.55
            if self.rim.x > 340 + lamps * 60 and lamps < 5:
                lamps += 1
                self.sound("switch")
                x, y = LAMPS[5 - lamps]
                if self.lit > 5 - lamps:
                    self.burst("smoke", (x, y + 30), 4)
                self.light(min(self.lit, 5 - lamps))
                self.darkness = lamps * 0.155
            yield
        for one in both:
            one.remove()
        self.next_reader()
        rope = Line([(320, -60), (320, 34)], "#12343a", 2, layer="screen")
        self.lantern = Actor("lantern", 320, 214, z=260 - RING, shadow=False, tint="#1b4a52", layer="screen")
        self.sound("rope")
        gone = 0
        while gone < 1.1:
            gone += self.dt
            u = min(1, gone / 0.8)
            self.lantern.z = 260 * (1 - u) ** 2 - RING - (7 * math.sin((gone - 0.8) * 20) * math.exp((0.8 - gone) * 8) if gone > 0.8 else 0)
            yield
        self.lantern.z = -RING
        self.rope = rope
        self.lantern.tint = None
        self.sound("lamp_on")
        for one in (self.thor, self.net, self.arrow, self.owl):
            one.layer = "screen"
        self.arrow.x, self.arrow.y, self.arrow.z = 320, 215, 215 - 110

    def spin(self):
        """One more goes into the net, and the net gets fatter."""
        if not self.swirl:
            return
        self.spun += 1
        side = "lr"[self.spun % 2]
        near = min(self.swirl, key=lambda one: abs(one.x - NET[side][0]) + abs(one.y - one.z - NET[side][1]))
        self.swirl.remove(near)
        self.bag.append(near)
        self.turns.append((self.T, self.turns[-1][2], side))
        self.count += 1
        self.sound("caught")
        self.dips.append((self.T, 4))
        self.number.text = "+%d" % len(self.bag)
        self.call("Spin! Move the mouse in circles!" if self._mousy else "Spin! Press the arrows, fast!", self.so_far())

    def reached(self):
        """A star he has earned waits while his eyes get used to the bear, so nothing on the screen changes."""
        if self.part in ("sheet", "storm") or self.part == "test" and self.nth == 3:
            return
        n = sum(1 for much in self.wanted if self.count >= much)
        while self.given < n:
            self.given += 1
            self.earn(self.given)

    def storm(self):
        """Both heaps go up into the air at once."""
        self.sound("wings")
        self.groups = []
        self.arrow.alpha = 0
        for f in self.flies + self.going + self.lying["l"] + self.lying["r"]:
            if f and f.actor:
                f.actor.remove()
                f.actor = None
        self.flies, self.going = [], []
        self.part, self.spun, self.last_way = "storm", 0, None
        self.swirl = []
        for i in range(STORM):
            one = Actor(self.next_thing(), 320, 256, joint="middle", layer="screen")
            one.turn_, one.wide_, one.high_ = i * 2.4, random.uniform(92, 218), random.uniform(-26, 26)
            self.swirl.append(one)
        self.number = Words("", 320, 128, 3, "#ffffff")
        self.call("Spin! Move the mouse in circles!" if self._mousy else "Spin! Press the arrows, fast!", self.so_far())
        gone = 0
        while gone < 5 and self.swirl:
            gone += self.dt
            self.see_him(self.T)
            grow = min(1, gone / 0.5)
            for one in self.swirl:
                a = one.turn_ + gone * 2.6
                deep = math.sin(a)
                one.x, one.y = 320 + one.wide_ * grow * math.cos(a), 256 + 24 * deep
                one.z = one.y - (222 + deep * 40 + one.high_)
                one.angle = gone * 200 + one.turn_ * 60
            for i, one in enumerate(self.bag):
                far = 4.6 * math.sqrt(i)
                one.x += (self.ring[0] + far * math.cos(i * 2.4) - one.x) * 0.4
                one.y = 254 + i * 0.02               # behind him, so nothing covers his face
                high = one.y - (self.ring[1] + far * math.sin(i * 2.4))
                one.z += (high - one.z) * 0.4
            yield
        yield 0.25

    def empty_sheet(self):
        """Dark, a crash that he only hears, and a sheet with nothing on it. The bear on it is only in his eyes."""
        self.part = "sheet"
        for one in self.swirl + self.bag + [self.number, self.lantern, self.rope]:
            one.remove()
        self.call()
        self.darkness = 1
        for one in (self.thor, self.net, self.owl):
            one.alpha = 0
            one.layer = None
        for wait, name in ((0.05, "pins"), (0.3, "wardrobe_close"), (0.55, "metal"), (0.8, "bell"), (1.5, "cork_pop")):
            self.after(wait, self.sound, name)
        sheet = Actor("sheet", 320, 2 - 390, z=-340, layer="screen", shadow=False)
        paw = Actor("sheet_paw", 320, 343, z=343 - 120, layer="screen", shadow=False, alpha=0)
        yield 0.25
        self.sound("sail")
        yield sheet.glide(320, 2, 0.16)
        paw.alpha = 1
        self.call("Look at the paw and blink.", "Don't look away.")
        yield 2.6
        self.call("Do you see a pink bear there?", "Press Space when you see no bear.")
        yield from self.measure("No bear", 12, 0.5, x=320, y=286, layer="screen")
        self.sheet_time = self.took + 2.6 if self.took else 0
        self.sound("pencil")
        self.call("Nobody painted a bear on there.", "Your eyes made it for %.1f seconds." % self.sheet_time if self.sheet_time else "Some people see a pink one.")
        yield 2.2
        self.sheet, self.paw = sheet, paw
        paw.remove()

    def real_one(self):
        """The sheet falls, every lamp burns, and the bear stands on top of everything that got thrown."""
        self.next_reader()
        self.darkness = 0
        self.light(5)
        self.pile = []
        for row, many in enumerate((8, 7, 5, 3, 1)):
            for i in range(many):
                x, y, middle = HILL + (i - (many - 1) / 2) * 26 + random.uniform(-3, 3), 282 - 8 * row, 266 - 21 * row
                self.pile.append(Actor(self.next_thing(), x, y, z=y - middle, joint="middle", angle=random.uniform(-38, 38)))
        thor, net = self.thor, self.net
        bear = self.bear = Actor("bear", 0, 249)
        self.dx, self.dy = -114, 14
        self.turns.append((self.T, "0", "0"))
        thor.alpha = net.alpha = 1
        self.pace = self.drift = 1
        bear.x, bear.y, bear.z = HILL, 249, 249 - 170
        self.part = "jump"
        self.sound("sail")
        self.call()
        self.sheet.glide(320, 420, 0.45)
        yield 0.3
        yield 0.15
        self.sheet.remove()
        for i in range(7):
            bear.picture = "bear" if i % 2 else "bear_up"
            if i % 2:
                bear.hop(7, 0.16)
            yield 0.17
        self.call("This one's real. Catch him!", "Point up" if self._mousy else "Press up")
        key = KeyPlate("up", "Catch him", self.thor, side="under")
        bear.picture = "bear_up"
        self.sound("whoosh")
        gone = 0
        while gone < 1.5:
            gone += self.dt
            s = min(1, gone / 1.5)
            u = s + 0.1 * math.sin(s * math.pi * 2)              # slow at the top
            bear.x, y = arc((HILL, 170), (320 + self.dx, 226), u, 100)
            bear.y = 249 + 24 * s
            bear.z = bear.y - y
            bear.angle = -26 * u + 9 * math.sin(gone * 12)
            yield
        key.remove()
        self.caught_bear = self.turns[-1][2] == "u"
        self.part = "over"
        self.shake(7, 0.4)
        self.sound("pins")
        for i in range(9):
            one = Actor("feather_%d" % (1 + i % 2), 226, 292, z=50, joint="middle")
            one.toss(226 + random.uniform(-130, 130), 292, random.uniform(0.9, 1.9), random.uniform(60, 150), z=random.uniform(0, 14))
            one.turn(random.uniform(-300, 300), 1.6)
            self.after(2.4, one.remove)
        thor.picture, thor.flip, thor.angle, thor.x, thor.y, thor.z = "up_4", False, -7, 186, 284, 0
        bear.picture, bear.angle, bear.x, bear.y, bear.z = "bear", 6, 238, 285, 0
        if self.caught_bear:
            net.x, net.y, net.z, net.angle, net.scale = 306, 284.5, 284.5 - 226, 180 + SLANT, 1
        else:
            net.x, net.y, net.z, net.angle, net.scale = 130, 290, 8, SLANT, 1
        self.call("Got him!" if self.caught_bear else "He landed on you.", None, 2)
        self.reached()
        self.cheer(list(self.friends.values()) + [self.reader])
        yield 1.5

    def results(self):
        """The page out of the notebook, one row after the other, and then the banner that hung there all the time."""
        self.call("This is what the test was about.")
        self.friends["r"].glide(262, 246, 1.5)                 # behind the pile, and never in front of him or the bear
        rows = [["The bear next to you", "seen" if self.seen else "not seen"],
                ["The wheel that stood still", "turned for %.1f seconds" % self.wheel_time if self.wheel_time else "stood still"],
                ["The bear nobody painted", "%.1f seconds" % self.sheet_time if self.sheet_time else "not seen"],
                ["People with this notebook", "4"]]
        board = None
        for i in range(4):
            if board:
                board.remove()
            board = Board(rows[:i + 1], 330, 92, title="What you saw", lit=i)
            self.sound("page")
            if i == 3:
                self.reader.remove()
                self.four = [Actor(who, 496 + 38 * k, 292 - k % 2 * 4, holds="notebook" if k else None) for k, who in enumerate(READERS)]
                for one in self.four:
                    one.hop()
            if i == 1:
                self.friends["r"].glide(140, 262, 0.7)
            yield 1.3
        yield 0.6
        board.remove()
        self.call("Did you ever read the banner?", "Read it again, slowly.")
        banner = self.banner_
        self.sound("banner")
        banner.layer = "air"
        self.darkness = 0.55
        banner.shines = 80
        yield banner.glide(320, 122, 0.5)
        yield 1.4
        round_it = Line([(305 + 14 * math.cos(a / 3), 105 + 8 * math.sin(a / 3)) for a in range(20)], "#ffd23f", 2)
        self.sound("mark")
        yield 1.7
        self.darkness = 0
        self.cheer()
        self.finish("That was the test!", "You caught %d of %d things%s." % (self.count, self.all, " and one bear" if self.caught_bear else ""))

    def demo(self):
        for key in ("left", "right", "up", "down"):
            side = KEYS.get(key, "d")
            yield self.until(lambda: any(f.side == side and f.got is None and self.T > f.when - 0.17 for f in self.flies[:4]), 6)
            yield 0.25
            yield self.tap(key)
        yield 3
