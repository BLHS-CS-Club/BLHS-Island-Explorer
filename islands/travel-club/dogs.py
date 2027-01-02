"""Year 3. The very north of Finland in December: six dogs, one long sled, and eight friends who sit in the snow."""
import math
import random

from hints import tell
from minigame import Actor, Box, Game, KeyPlate, Line, chance, clamp, people, pictures, shuffled

# she sits right in the way, so she's always the first one. the others come in any order
EIGHT = people("girl-curls boy-knit-hat girl-goggles boy-gray-jersey girl-red-braids boy-green-hoodie girl-rain-jacket boy-red-hair")
SAYS = {"girl-curls": "It's 4 pm! Where's the sun?", "boy-knit-hat": "Zzz", "girl-goggles": "Faster!", "boy-gray-jersey": "Any snacks?",
        "girl-red-braids": "One more picture!", "boy-green-hoodie": "It's so cold!", "girl-rain-jacket": "Gloves, anybody?", "boy-red-hair": "Not so fast!"}

# the same eight with both arms up, for when there are no brakes anymore
LINE = "boy-knit-hat girl-goggles boy-gray-jersey girl-red-braids boy-green-hoodie girl-rain-jacket boy-red-hair girl-curls".split()
pictures("eight_star.png", 64, 128, ["star-%d" % i for i in range(8)], whole=True)

COATS = ("gray", "brown", "black")
SITS = {"gray": "gray-howls", "brown": "brown-sits", "black": "black-sits"}
STEPS = {"gray": 6, "brown": 8, "black": 6}            # so many pictures until they put their paws down in the same place again
pictures("husky_run.png", 88, 52, ["%s-%d" % (coat, i) for coat in COATS for i in range(8)], whole=True)
pictures("husky_sits.png", 60, 50, "gray-howls brown-sits black-sits gray-stands brown-stands black-stands", whole=True)
pictures("dog_sled.png", 152, 76, "sled-front sled", whole=True)
pictures("handlebar.png", 28, 36, "handlebar")
pictures("snow_trees.png", 80, 124, "tree-1 tree-2 tree-3 bare-1 bare-2 bare-3", whole=True)
pictures("sloth.png", 104, 108, "sloth-walks sloth-sits sloth-stands sloth-reaches", whole=True)
pictures("crack.png", 132, 34, "crack")
TURNS = 16                                            # a snowball turns around in so many pictures. mid and big roll down the hill, and -in has somebody in it
for ball, wide in (("fell", 76), ("mid", 64), ("mid_in", 100), ("big", 90), ("big_in", 128)):
    pictures("roll_%s.png" % ball, wide, wide, ["%s-%d" % (ball, i) for i in range(TURNS)], whole=True)
pictures("snow_things.png", 96, 60, "heap snowball hare red-lamp post root big-ball")
pictures("reindeer.png", 88, 96, "reindeer-1 reindeer-2 reindeer-3", whole=True)

SLED, LEAD = 128, 318                                 # where the sled and the first two dogs are on the screen
TOP, LOW, MIDDLE = 200, 288, 246                      # how far up and down the trail goes
LOOKS = ("south-east", "south-east", "south", "south-east", "south-east", "south")          # they look around, and you always see a face
ROUND = ("south", "south-east", "east", "north-east", "north", "north-west", "west", "south-west")
UNDER = {"mid": 2, "mid_in": 20, "big": 2, "big_in": 21, "fell": 16}                        # so many empty rows are under each ball
TEAM = ((0, -8), (-13, 8), (-48, -8), (-61, 8), (-96, -8), (-109, 8))
SEATS = ((24, 0), (-4, 0), (38, 1), (10, 1), (52, 0), (-32, 0), (-18, 1), (-46, 1))         # 1 is the row in the back
DOG_SEATS = ((78, 14, 1), (62, 68, 0), (36, 82, 0), (4, 87, 0), (-28, 85, 0), (-56, 74, 0))       # 1 sits in front of everybody, the others look over their heads
LAST_SEATS = ((38, 4), (4, 4), (-30, 4), (60, 6), (22, 26), (-12, 26), (-44, 24), (46, 28))         # with their arms up they need more room
UP, DOWN, TILE, STEP = -0.28, 0.15, 688, 43           # how steep the hills are. north.py bends the snow the same way
PUSHERS = ((-122, 9), (-134, -9), (-158, 1))          # where the three who help stand, behind the sled


def bends():
    """How high the ground is every 43 pixels, from the foot of the hill to the other side."""
    high, y = [0], 0
    for steep in [UP * (i + 1) / 8 for i in range(8)] + [UP] * 16 + [UP * (7 - i) / 8 for i in range(8)] + [DOWN * (i + 1) / 16 for i in range(16)]:
        y += STEP * steep
        high.append(y)
    return high


HILL = bends()
FOOT, PEAK = 0, 2 * TILE                               # where the hill begins and where its top is

TALL = (260, 410, 398, 315, 363, 363)                 # how high the six pieces are, north.py says it


class SledDogs(Game):
    title = "Never Let Go"
    how = "Drive your sled dogs to all eight friends with red lamps, and around the trees. When you hit a tree, somebody falls off."
    controls = [("up", "steer the dogs"), ("down", ""), ("space", "yell, but only when you see this key"),
                ("mouse", "the dogs follow it, click to yell")]
    arrows_by = "mouse"
    goals = ("3 friends at the cabin", "7 friends at the cabin", "All 8, and 5 trees at most")
    scene = None
    backs = [("north_valley", -42, 0), ("north_sky", -42, 0.004), ("north_glow_1", -42, 0.004), ("north_glow_2", -42, 0.004), ("north_ice", 172, 0.004),
             ("north_snow_1", 172, 0.4), ("north_wood", 102, 0.4, True), ("north_snow_2", 194, 1), ("north_snow_3", 296, 1.25)]
    bounds = (0, 0, 99999, 300)
    sounds_like = "summit"

    def start(self):
        self.ease = (1, 0.9, 0.82, 0.76)[min(3, self.lost_rounds)]          # after a lost round everything is slower and there are fewer trees
        self.told = self.hill = self.dragged = None
        self.pace = self.speed = self.since = self.long = 0
        self.fast = self.faster = 0
        self.do = self.word = ""
        self.word_ends = 0                             # until then the line on top says what just happened
        self.sure = self.shoves = 0                    # how many things went right, and how often he pushed up the hill
        self.lesson = self.teaches = self.calm = None  # what he learns at the moment, and how slow the dogs are until he has done it
        self.pieces = []
        self.climbs = False
        self.grip, self.tight, self.safe, self.push = 1, 0, 0, 0
        self.base = 0                                  # how far they've come
        self.ahead = self.leads = 0                    # how much further to the right they are on the screen, so there's room behind them
        self.path = []
        self.lane = self.row = MIDDLE
        self.vlane = self.vrow = self.shift = 0
        self.air = self.vair = self.spin = 0         # how high the sled is over the snow, and how long it still turns around
        self.way, self.old = [MIDDLE] * 100, int(LEAD / 4) - 99
        self.paws = self.crashes = self.clean = 0
        self.passed, self.walked = {}, []              # how often he drove past somebody, and who had enough of that
        self.fell = -9
        self.known = {}
        self.by_mouse = False
        self.gap_trees = self.gap_friends = 0
        self.next_tree = self.next_friend = 1e9
        self.trees, self.sitting, self.balls, self.herd, self.flat = [], [], [], [], []
        self.riders, self.behind = [], []
        self.snowballs, self.below = [], []            # what rolls down the hill, and who got rolled up in it
        self.digs = False
        self.hike, self.mercy = -9, 0                  # when he last yelled hike for nothing
        self.twins, self.icy, self.shine, self.seen_in_ice = [], False, 0, 0          # what you see of everybody in the ice
        self.out = [EIGHT[0]] + shuffled(EIGHT[1:])
        self.hare = None
        self.on_sled = self.steers = self.flies = self.over_there = False
        self.leans = 0
        self.last_yell = self.yell = 0
        self.fade("north_valley", 0, 0)
        self.fade("north_ice", 0, 0)
        self.fade("north_glow_1", 0, 0)
        self.fade("north_glow_2", 0, 0)

        self.rope = Line([], "#6b4a38", 2, layer="floor")
        self.ruts = [Line([], "#4a6c99", 2, layer="floor"), Line([], "#4a6c99", 2, layer="floor")]
        self.dogs = [Actor(COATS[i % 3] + "-0", 0, 0) for i in range(6)]
        for i, dog in enumerate(self.dogs):
            dog.coat, dog.back, dog.side, dog.off, dog.inside = COATS[(i * 2) % 3], TEAM[i][0], TEAM[i][1], MIDDLE + TEAM[i][1], None
        self.sled = Actor("sled", SLED, MIDDLE, shadow=False)
        self.front = Actor("sled-front", SLED, MIDDLE)
        self.thor = Actor("thor", SLED - 84, MIDDLE, face="east", shadow=False)
        self.lamp = Actor("glow_gold", SLED + 50, MIDDLE, layer="air", shadow=False)
        self.flakes = [Actor(name, 320, 0, layer="screen", shadow=False) for name in ("snow_far", "snow_far", "snow_near", "snow_near")]
        self.thor.play("grabs", stay=True)
        self.keyhole = Actor(None, LEAD, MIDDLE, shadow=False)
        self.tip = KeyPlate(None, "", self.keyhole)       # the next key hangs over the first two dogs, where he's looking
        self.mouth = Actor(None, 0, 0, shadow=False)   # everybody on the sled talks from up there, so no words lie on a face
        self.mouth.who = self.talker = None
        self.quiet = self.loud = 0
        self.posts = [Actor("post", 240 + 330 * i, TOP - 12) for i in range(3)]
        for post in self.posts:
            post.lane = TOP - 12
        self.put(0)

    # ---- the way -----------------------------------------------------------------------------------------------------

    def presses(self):
        return "Click" if self.by_mouse else "Press Space"

    def part(self, fast, faster, seconds, trees, friends, grip=1):
        """A new piece of the way: how fast it is at its start and at its end, how far the trees are apart and how far the friends."""
        if fast > 0:
            fast, faster, trees = fast * self.ease, faster * self.ease, trees / self.ease ** 2
        self.fast, self.faster, self.long, self.since = fast, faster, seconds, 0
        self.gap_trees, self.gap_friends, self.grip = trees, friends, grip
        edge = self.base + 700
        self.next_tree = edge + trees if trees else 1e9
        self.next_friend = edge + friends * 0.4 if friends else 1e9

    def rise(self, x):
        """How far up or down the ground is there, next to where the sled is."""
        if self.hill is None:
            return self.shift
        return self.high(x) - self.high(self.base + SLED) + self.shift

    def high(self, x):
        i = (x - self.hill) / STEP
        if i <= 0:
            return 0
        if i >= len(HILL) - 1:
            return HILL[-1] + (i - len(HILL) + 1) * STEP * DOWN
        n = int(i)
        return HILL[n] + (HILL[n + 1] - HILL[n]) * (i - n)

    def track(self, x):
        """Where the first two dogs ran when they were there."""
        return self.way[int(clamp(x / 4 - self.old, 0, len(self.way) - 1))]

    # ---- sixty times a second ----------------------------------------------------------------------------------------

    def update(self, dt):
        if self.over_there:
            return
        self.since += dt
        self.tight, self.safe = max(0, self.tight - dt), max(0, self.safe - dt)
        self.push = max(0, self.push - (60 + 0.7 * self.push if self.climbs else 90) * dt)
        want = self.fast + (self.faster - self.fast) * min(1, self.since / max(0.1, self.long)) + self.push
        if self.climbs:                                                        # whoever stops yelling slides back, but never further than to the foot of the hill
            want += self.mercy
            if self.base + SLED < self.hill + 40:
                want, self.speed = max(0, want), max(0, self.speed)
        if self.calm is not None:
            want = min(want, self.calm)
        self.speed += clamp(want - self.speed, -420 * dt, 240 * dt)
        self.base += self.speed * dt
        self.ahead += (self.leads - self.ahead) * min(1, dt * 2.5)
        self.camera = max(0, self.base - self.ahead)
        if self.steers:
            self.steer(dt)
        self.swing(dt)
        self.comes()
        self.meets(dt)
        if self.word and self.time > self.word_ends:
            self.word = ""
            self.told_count()
        self.put(dt)
        self.helps()

    def helps(self):
        """Which key he needs next. When a lot went right it gets pale and then it's gone, and after a mistake it's back."""
        spot, key, word, now = self.keyhole, None, "", True
        spot.x, spot.y = self.base + LEAD - 52, self.lane + self.rise(self.base + LEAD) + 4
        yell = "click" if self.by_mouse else "space"
        if self.dragged is not None:
            spot.x, spot.y = self.thor.x + 30, self.thor.y - 10
            key, word = yell, "Climb back"
        elif self.hare and self.hare.fun:
            key, word = yell, "Call them"
        elif self.steers and not self.over_there and not self.flies:
            key, word = self.way_there()
            if key and self.sure > 5 and not self.teaches:
                key, now = key if self.sure < 9 or self.lost_rounds else None, False
            if self.climbs and not key:
                key, word, now = yell, "Push", self.push < 150
            if self.on_sled:
                spot.x, spot.y = self.base + SLED + 150, self.lane + self.rise(self.base + SLED + 150)
        for friend in self.sitting:                     # never over the face of somebody who sits behind the dogs
            if abs(friend.x - spot.x) < 80 and self.dragged is None:
                spot.y = min(spot.y, friend.y - 8)
        self.tip.show(key, word, now=now)

    def way_there(self):
        """Up or down, and what for. Nothing when he's right where he is."""
        lane, front = self.lane, self.base + LEAD
        if self.on_sled:
            two = [t for t in self.trees if getattr(t, "gate", None) and t.x > self.base + SLED]
            two = [t.lane for t in two if t.gate == two[0].gate]
            far = sum(two) / len(two) - lane if two else 0
            return (("down" if far > 0 else "up") if abs(far) > 13 else None), "Between"
        if self.climbs:
            balls = [(b.lane, 12 + (43 if "big" in b.kind else 30) * 0.36) for b in self.snowballs if not b.met and self.base + SLED - 40 < b.x < self.base + 560]
            return self.way_around(balls, MIDDLE), "Dodge"
        near = 400 if self.teaches else self.speed * 1.3 + 60          # when the dogs wait for him, the key stays
        friends = [f for f in self.sitting if front - 10 < f.x < front + near + 60]
        goal = min(friends, key=lambda f: f.x).lane if friends else None
        trees = [(t.lane, 20) for t in self.trees if not t.hit and front - 20 < t.x < front + near and (goal is None or t.x < min(f.x for f in friends) + 50)]
        key = self.way_around(trees, MIDDLE if goal is None else goal)
        if key or goal is None:
            return key, "Around"
        far = goal - lane
        key = ("down" if far > 0 else "up") if abs(far) > 15 else None
        if key and any(0 < (y - lane) * (1 if far > 0 else -1) < 24 + room for y, room in trees):
            key = None                                 # there's a tree between them, so he waits until it's gone
        return key, "Pick up"

    def way_around(self, things, goal):
        """The shorter way to where nothing is, and when both are as long the one that ends nearer to his goal."""
        def free(y):
            return not any(abs(y - lane) < room for lane, room in things)
        if free(self.lane):
            return None
        open_ = [y for y in range(TOP, LOW + 1, 4) if free(y)]
        if not open_:
            return None
        return "up" if min(open_, key=lambda y: abs(y - self.lane) + 0.3 * abs(y - goal)) < self.lane else "down"

    def reason(self, text, seconds=2.4):
        """What just happened and why, in the line on top. Then it says again what to do."""
        self.word, self.word_ends = text, self.time + seconds
        self.told_count()

    def steer(self, dt):
        want = self.arrows[1] * 168
        self.by_mouse = not want and (self.by_mouse or self.mouse_moved)       # whatever he used last
        if self.by_mouse and self.mouse:
            want = clamp((self.mouse[1] - self.rise(self.base + (SLED if self.on_sled else LEAD)) - self.lane) * 6, -205, 205)
        if self.hare and self.hare.fun:
            want = clamp((self.hare.y - self.lane) * 6, -230, 230)             # they run after it, and nobody asks him
        if abs(want) > 120 and self.time > self.last_yell + 1.5 and want * self.yell <= 0:
            self.last_yell, self.yell = self.time, want
            if not self.on_sled:
                self.shouts("Haw!" if want < 0 else "Gee!", "left" if want < 0 else "right")      # that's what you really yell up there
        hard = 1500 if not self.on_sled else 1000
        self.vlane += clamp((want - self.vlane) * 9, -hard * self.grip, hard * self.grip) * dt
        self.lane = clamp(self.lane + self.vlane * dt, TOP, LOW)
        if self.lane in (TOP, LOW):
            self.vlane = 0

    def shouts(self, word, means):
        new = word not in self.known
        self.known[word] = True
        self.talks(self.thor, "%s That means %s." % (word, means) if new else word, 1.9 if new else 0.7, 2 if new else 0)

    def talks(self, who, text, seconds=1.4, loud=0):
        """One of them talks at a time. Whoever has something more important to say takes over."""
        if self.time < self.quiet and loud <= self.loud:
            return False
        if self.talker:
            self.talker.hush()
        self.quiet, self.loud = self.time + seconds, loud
        on_it = who is self.thor or who in self.riders
        self.mouth.who, self.talker = who if on_it else None, self.mouth if on_it else who
        self.over_heads()
        self.talker.say(text, seconds)
        return True

    def over_heads(self):
        """Right over the highest head on the sled, but above whoever talks."""
        who = self.mouth.who
        if who:
            near = [r.z - r.y + 74 for r in self.riders if abs(r.x - who.x) < 80] + [who.z - who.y + 72]
            self.mouth.x, self.mouth.y, self.mouth.z = who.x, 299, 299 + max(near)
            if self.on_sled:                                                   # with six dogs on their heads there's only room in front of them
                self.mouth.x, self.mouth.z = self.sled.x + 132, 299 - self.sled.y + self.sled.z + 58

    def swing(self, dt):
        """The sled hangs behind the dogs like a weight on a rope, and the more friends sit on it, the wilder it swings."""
        front = int((self.base + LEAD) / 4)
        while self.old + len(self.way) <= front:
            self.way.append(self.lane)
        while self.old + len(self.way) > front + 1 and len(self.way) > 100:       # when they slide back it's new snow once more
            self.way.pop()
        if len(self.way) > 220:
            self.way, self.old = self.way[100:], self.old + 100
        x = self.base + SLED
        goal, load = self.track(x), 1 + 0.13 * len(self.riders)
        if self.on_sled:                                                       # nobody pulls anymore, so it's his own weight that steers
            self.row, self.vrow = self.lane, self.vlane
        else:
            pull, brake = 64 / load, 1.2 + 5.2 * self.grip
            if self.tight:
                pull, brake = pull * 2.6, brake * 1.9
            before = (goal - self.track(x - 8)) / 8 * self.speed
            if self.climbs:                                                    # up there three of them steer from behind, so it goes where he wants right away
                goal, before, pull, brake = goal + (self.lane - goal) * 0.85, 0, pull * 2.4, brake * 1.5
            self.vrow += (pull * (goal - self.row) - brake * (self.vrow - 0.75 * before)) * dt
            self.row = clamp(self.row + self.vrow * dt, TOP - 10, LOW + 8)
        # over a bump the sled goes up, and whoever sits on it goes up a bit further
        if self.air > 0 or self.vair > 0:
            self.vair -= 760 * dt
            self.air += self.vair * dt
            if self.air <= 0 and not self.flies:
                self.air = self.vair = 0
                self.burst("dust", (x + 30, self.row + self.rise(x)), 8)
        self.spin = max(0, self.spin - dt)

    def bump(self, much):
        if not self.air:
            self.vair = much
            for who in self.riders:
                if who.pushes is None:
                    who.vup = much * random.uniform(1.05, 1.5)

    # ---- where everybody is ------------------------------------------------------------------------------------------

    def put(self, dt):
        cam = self.base
        x, up = cam + SLED, self.air
        y = self.row + self.rise(cam + SLED)
        tilt = clamp(self.vrow / max(140, self.speed), -1, 1) * 13
        if self.hill is not None:
            tilt = tilt + math.degrees(math.atan((self.high(x + 60) - self.high(x - 60)) / 120)) if not self.flies else self.leans
        turned = self.spin and int(self.spin * 6.6) % 2 == 1                   # on the ice it turns all the way around
        side = -1 if turned else 1
        lean = math.sin(math.radians(tilt)) * side
        for it, more in ((self.sled, -3), (self.front, 0)):
            it.x, it.y, it.z, it.angle, it.flip = x, y + more, up + more, tilt, turned
        for i, who in enumerate(self.riders if not self.flies else ()):
            if who.pushes is not None:
                self.where_pusher(who, x, dt)
                continue
            sx, back = SEATS[i]
            high = 3 + 20 * back
            if self.on_sled:
                sx, high = LAST_SEATS[i]
                back = high > 20
            who.inside = min(1, who.inside + dt / 0.4)
            who.vup -= 760 * dt
            who.up = max(up, who.up + who.vup * dt)
            if who.up <= up:
                who.vup = 0
            gone = 1 - who.inside
            tx, tz = x + sx * side, high + who.up - sx * lean + math.sin(self.time * 11 + i * 2) * 1.2
            who.x, who.z = tx + (who.from_x - tx) * gone, tz + math.sin(who.inside * math.pi) * 46
            who.y = y - 2 + 0.2 * (1 - back) + 0.02 * i
            who.face = "south-west" if turned else LOOKS[int(self.time * 0.7 + i * 1.9) % len(LOOKS)]
        if not self.flies:
            self.where_thor(x, y, up, side, lean, dt)
        if self.on_sled:
            for i, dog in enumerate(self.dogs):
                if dog.inside is not None and not self.flies:
                    dog.inside = min(1, dog.inside + dt / 0.45)
                    sx, z, near = DOG_SEATS[i]
                    if not near:                         # they sit on whoever is there, and without anybody they sit in the sled
                        n = len(self.riders)
                        z = 6 + (z - 6) * (0 if not n else 0.5 if n < 5 else 1)
                        dog.high += (z - dog.high) * min(1, dt * 7)
                        z = dog.high
                    tx = x + sx * side
                    dog.x, dog.y = tx + (dog.from_x - tx) * (1 - dog.inside), y - (1 if near else 2.5) + 0.03 * i
                    dog.z = z + up * 1.15 - sx * lean + math.sin(dog.inside * math.pi) * 60 + abs(math.sin(self.time * 7 + i)) * 2
        if not self.on_sled or self.dogs[-1].inside is None:
            self.where_dogs(cam, x, y, dt)
        self.where_rest(cam, dt)
        self.lamp.x, self.lamp.y, self.lamp.z = x + 47 * side, y + 0.6, up - 28 - 47 * lean
        self.lamp.alpha = 0.8 + 0.2 * math.sin(self.time * 9) * math.sin(self.time * 5.3)
        for i, snow in enumerate(self.flakes):          # two pictures above each other, twice, and they fall and drift against them
            fast = 26 if i < 2 else 52
            snow.y = (self.time * fast + (i % 2) * 320) % 640 + 10
            snow.x = 320 - (self.time * fast * 0.5 + self.base * (0.05 if i < 2 else 0.12)) % 24
        if self.speed > 90 and self.air <= 0 and not self.flies and chance(0.14):
            self.burst("dust", (x + random.uniform(-70, 60), y + 2), 2)
        self.over_heads()
        self.in_the_ice(dt)

    def in_the_ice(self, dt):
        """On the lake everybody is there twice, once upside down."""
        self.shine = clamp(self.shine + (0.16 if self.icy else -0.4) * dt, 0, 0.4)
        if not self.shine:
            while self.twins:
                self.twins.pop()[1].remove()
            return
        some = len(self.riders) + 10 * len(self.sitting)
        if some != self.seen_in_ice or not self.twins:   # only when somebody got on or off
            self.seen_in_ice = some
            all_of_them = self.dogs + [self.front, self.thor] + self.riders + self.sitting
            for who, twin in self.twins:
                if who not in all_of_them:
                    twin.remove()
            self.twins = [t for t in self.twins if t[0] in all_of_them]
            there = [t[0] for t in self.twins]
            for who in all_of_them:
                if who not in there:
                    self.twins.append((who, Actor(who.picture, who.x, who.y, layer="floor", shadow=False, angle=180, joint="bottom", flip=not who.flip)))
        shine = int(self.shine * 25) / 25
        for who, twin in self.twins:
            twin.x, twin.y, twin.z = who.x, who.y + 2, -who.z
            if twin.picture != who.picture:
                twin.picture = who.picture
            if twin.face != who.face:
                twin.face = who.face
            if twin.angle != 180 - who.angle or twin.flip == who.flip:
                twin.angle, twin.flip = 180 - who.angle, not who.flip
            if twin.alpha != shine:
                twin.alpha = shine

    def where_pusher(self, who, x, dt):
        """Three of them are behind the sled and push it up."""
        px, py = PUSHERS[who.pushes]
        who.inside = min(1, who.inside + dt / 0.45)
        who.vup = max(0, who.vup - dt)
        who.x = x + px + 9 * who.vup + (who.from_x - x - px) * (1 - who.inside)
        who.y = self.row + py + self.rise(who.x)
        who.z = math.sin(who.inside * math.pi) * 40 + abs(math.sin(self.time * 9 + who.pushes * 2)) * 2
        who.face, who.angle = "east", self.steep(who.x) + 11

    def where_thor(self, x, y, up, side, lean, dt):
        if self.dragged is None:
            self.thor.x, self.thor.y, self.thor.z, self.thor.flip = x - 92 * side, y + 1, 4 + up * 1.2 + 92 * lean, side < 0
            return
        # he lies on his belly behind the sled, and he doesn't let go
        self.dragged += (self.wants - self.dragged) * min(1, dt * 9)
        far = x - 92 - 78 * self.dragged
        self.thor.x, self.thor.y, self.thor.z = far, self.track(far) * 0.5 + y * 0.5, abs(math.sin(self.time * 13)) * 5
        if chance(0.25):
            self.burst("dust", (far - 20, self.thor.y), 2)

    def where_dogs(self, cam, x, y, dt):
        self.paws += max(self.speed, 170 if self.climbs else 0) * dt / 17       # up the hill they run, also when they don't get anywhere
        spots = [(x + 74, y - 14)]
        for i, dog in enumerate(self.dogs):
            if dog.inside is not None:
                continue
            dog.x = cam + LEAD + dog.back
            lane = self.track(dog.x) + dog.side
            for tree in self.trees:
                if abs(tree.x - dog.x) < 40 and abs(tree.lane - lane) < 12:    # a dog isn't stupid, it runs around it
                    lane += 12 if lane >= tree.lane else -12
            for ball in self.snowballs:
                if abs(ball.x - dog.x) < 58 and abs(ball.lane - lane) < 22 and not ball.met:
                    lane = clamp(lane + (22 if lane >= ball.lane else -22), TOP - 14, LOW + 10)
            dog.off += (lane - dog.off) * min(1, dt * 16)
            dog.y = dog.off + self.rise(dog.x)
            step = int(self.paws * STEPS[dog.coat] / 6 + i * 1.7) % STEPS[dog.coat]
            dog.picture = "%s-%d" % (dog.coat, step) if self.speed > 20 or self.climbs else dog.coat + "-stands"
            dog.angle = self.steep(dog.x)
            dog.z = max(0, dog.z - 90 * dt)
        for i in (4, 2, 0):
            one = self.dogs[i]
            if one.inside is None:
                spots.append((one.x - 4, one.y - 12))
        self.rope.points = spots if len(spots) > 1 else []

    def where_rest(self, cam, dt):
        for post in self.posts:
            post.lane = TOP - 12 if self.hill is None else TOP - 3             # on a hill you see right where it stands
            if post.x < cam - 60:
                post.x += 330 * 3
        for tree in self.trees:                          # whoever stands in front of the sled gets thin, so you still see everybody
            covers = tree.lane > self.row and abs(tree.x - cam - SLED + 15) < 118 and (tree.hit or abs(tree.lane - self.row) > 13)
            tree.alpha += ((0.3 if covers else 1) - tree.alpha) * min(1, dt * 9)
        if self.hill is not None:
            for it in self.trees + self.posts:
                it.y = it.lane + self.rise(it.x)
            for it in self.sitting:
                it.y = it.lane - 1 + self.rise(it.x)
                it.heap.y, it.lamp.y = it.y + 1, it.y + 1.5
            self.put_pieces()
        for it in self.sitting:
            if it.slips:                                # on the ice they turn slowly, like curling stones
                it.x += 14 * dt
                it.lamp.x = it.x + 22
                it.face = ROUND[int(self.time * 5 + it.lane) % 8]
        for ball in list(self.balls):
            self.rolls(ball, dt)
        for i, who in enumerate(self.behind):
            who.x += (cam + SLED - 128 - 24 * i - who.x) * min(1, dt * 5) + self.speed * dt
            who.y = clamp(self.track(who.x) * 0.5 + self.row * 0.5, TOP + 16, LOW) + self.rise(who.x) + 4
            who.z = 6 + abs(math.sin(self.time * 12 + i * 2)) * 6
        if int(self.time * 60) % 4 == 0:                 # the two lines the sled leaves in the snow
            spots = [cam + SLED - 10 - 14 * i for i in range(11)] if self.speed > 30 and self.hill is None else []
            for line, side in zip(self.ruts, (-8, 4)):
                line.points = [(x, self.track(x) + side + self.shift) for x in spots]

    def steep(self, x):
        """How much something that stands there leans, in degrees."""
        return 0 if self.hill is None else math.degrees(math.atan((self.high(x + 20) - self.high(x - 20)) / 40))

    # ---- what comes along --------------------------------------------------------------------------------------------

    def comes(self):
        edge = self.base + 700
        if edge > self.next_tree:
            self.next_tree = edge + self.gap_trees * random.uniform(0.75, 1.25)
            # more than half of them stand right where he drives at the moment
            self.tree(edge, clamp(self.lane + random.uniform(-16, 16) if chance(0.6) else random.uniform(TOP, LOW), TOP, LOW))
        if edge > self.next_friend:
            self.next_friend = edge + self.gap_friends * random.uniform(0.85, 1.15)
            if self.out:
                self.next_tree = max(self.next_tree, edge + 130)
                low, high = TOP + 8, LOW - 4
                spots = [y for y in range(low, high + 1, 6) if abs(y - self.lane) > 34 and not any(abs(t.x - edge) < 110 and abs(t.lane - y) < 26 for t in self.trees)]
                if spots:
                    self.sits(edge, random.choice(spots))

    def tree(self, x, lane, picture=None):
        tree = Actor(picture or random.choice(("tree-1", "tree-2", "tree-3")), x, lane + self.rise(x))
        tree.lane, tree.hit, tree.half = lane, False, 50
        self.trees.append(tree)
        return tree

    def sits(self, x, lane, who=None):
        """Somebody who fell off, up to the belly in the snow, with a red lamp."""
        who = who or self.out.pop(0)
        friend = Actor(who, x, lane - 1 + self.rise(x), face="south", shadow=False)
        friend.who, friend.lane, friend.asked, friend.mad = who, lane, False, False
        friend.heap = Actor("heap", x, lane + self.rise(x), shadow=False)
        friend.lamp = Actor("red-lamp", x + 22, lane + 0.5 + self.rise(x), z=22, swings=10, shadow=False)
        friend.slips = self.grip < 1
        if friend.slips:
            friend.heap.alpha = 0
        self.sitting.append(friend)
        return friend

    def meets(self, dt):
        x, y, cam = self.base + SLED, self.row, self.camera - 30
        self.balls_come(x, y, dt)
        for tree in list(self.trees):
            if tree.x < cam - tree.half:
                tree.remove()
                self.trees.remove(tree)
            elif not tree.hit and abs(tree.x - x - 26) < 32 and abs(tree.lane - y) < 10 and self.safe <= 0 and self.air < 26 and self.steers:
                self.crash(tree)
        for friend in list(self.sitting):
            if friend.x < cam - 50:
                (self.out if self.passed[friend.who] < 2 else self.walked).append(friend.who)
                self.goes(friend)
            elif abs(friend.x - x - 10) < 40 and abs(friend.lane - y) < 25 and self.steers:
                self.hops_on(friend)
            elif friend.x < x - 42 and not friend.mad:     # the second time they don't wait anymore
                friend.mad = True
                self.passed[friend.who] = self.passed.get(friend.who, 0) + 1
                self.sure = min(self.sure, 2)
                self.talks(friend, "Hey! Wait!" if self.passed[friend.who] < 2 else "Fine, I'll walk!", 1.2, 1)
            elif not friend.asked and friend.x < cam + 610:
                friend.asked = True
                self.talks(friend, "I can't stop!" if friend.slips else "Over here!", 1.2)
        for it in list(self.flat):
            if it.x < cam - 70:
                it.remove()
                self.flat.remove(it)
            elif not it.hit and abs(it.x - x) < 40 and abs(it.lane - y) < it.reach:
                it.hit = True
                it.do(it)
        for deer in list(self.herd):
            self.reindeer_walks(deer, x, y, dt)

    def goes(self, friend):
        self.sitting.remove(friend)
        friend.heap.remove()
        friend.lamp.remove()
        friend.remove()

    def seat(self, who, from_x):
        rider = Actor(who, from_x, self.row, face="south-east", shadow=False)
        rider.who, rider.from_x, rider.inside, rider.up, rider.vup, rider.pushes = who, from_x, 0, 0, 0, None
        self.riders.append(rider)
        return rider

    def hops_on(self, friend):
        self.goes(friend)
        self.sure += 1
        rider = self.seat(friend.who, friend.x)
        self.burst("dust", (friend.x, friend.y), 10)
        self.good()
        self.burst("stars", (friend.x, friend.y - 40))
        self.float("%d of 8" % len(self.riders), (self.base + LEAD + 90, max(56, self.row + self.rise(self.base + LEAD) - 104)), "good")     # ahead of the sled, so nobody's face is behind it
        self.talks(rider, SAYS[friend.who], 1.5, 1)
        self.told_count()

    def told_count(self, do=None):
        self.do = do or self.do
        n, late = len(self.riders), len(self.behind)
        tell(self, self.word or self.do, "%d on the sled, %d right behind it" % (n, late) if late else "You've got %d of 8" % n)

    # ---- what goes wrong ---------------------------------------------------------------------------------------------

    def crash(self, tree):
        """The whole tree drops its snow on them, and whoever sits on top falls off and rolls ahead."""
        tree.hit, self.safe = True, 1.7        # one mistake costs one friend, even where three trees stand together
        self.crashes += 1
        if self.crashes > 5:
            self.out_of_reach(3)
        self.clean = 0
        self.sure = min(self.sure, 2)
        self.freeze(0.07)
        self.shake(6, 0.3)
        self.sound("board")
        self.burst("dust", (tree.x, tree.y - 60), 26)
        tree.picture = "bare-" + tree.picture[-1]
        tree.wiggle()
        self.speed *= 0.5
        self.bump(110)
        self.bad(self.thor)
        if tree is self.lesson:                         # the first one costs nothing
            self.reason("Too close! Go further around.")
        elif self.on_sled and self.row_of and self.lost_rounds:
            self.reason("A tree! Steer between two of them.")
        elif self.riders:
            self.falls_off()
            self.reason("A tree! Your friend slid off." if self.on_sled else "A tree! Your friend fell off.")
        elif self.dragged is None and not self.on_sled:
            self.run(self.drags())

    def falls_off(self):
        rider = self.riders.pop()
        rider.remove()
        if self.on_sled:                                # down there he slides along behind them on his belly
            self.talks(self.slides(rider.who, rider.x), "Wait!", 1, 1)
        else:
            ball = Actor("fell-0", rider.x, self.row, z=60)
            ball.who, ball.lane, ball.vz, ball.goes_on = rider.who, self.row, 60, self.base + random.uniform(760, 900)
            ball.up = 60
            others = [y for y in range(TOP + 8, LOW, 6) if abs(y - self.row) > 34]
            ball.goal = random.choice(others)
            self.balls.append(ball)
        self.told_count()

    def slides(self, name, x):
        """Somebody who isn't on the sled anymore comes along behind it, on his belly."""
        late = Actor(name, x, self.row, angle=78, face="east", shadow=False)
        late.who = name
        self.behind.append(late)
        return late

    def rolls(self, ball, dt):
        """It rolls ahead, faster than the dogs, and then he sits in there again with his lamp."""
        ball.x += (self.speed + 380) * dt
        ball.vz -= 500 * dt
        ball.up = max(0, ball.up + ball.vz * dt)
        if ball.up == 0:
            ball.vz = 70
        ball.z = ball.up - UNDER["fell"]
        ball.lane += clamp(ball.goal - ball.lane, -90 * dt, 90 * dt)
        ball.y = ball.lane + self.rise(ball.x)
        ball.picture = "fell-%d" % (-int(ball.x / 9) % TURNS)
        if ball.x > ball.goes_on:
            self.balls.remove(ball)
            ball.remove()
            self.sits(ball.x, ball.goal, ball.who)
            self.next_tree = max(self.next_tree, ball.x + 90)

    def drags(self):
        """He's on his belly behind the sled now. Four times Space and he's back on it, or a bit later by himself."""
        self.dragged, self.wants, self.pulls, self.leads = 0.2, 1, 0, 120
        self.thor.play("slide", stay=True)
        self.sound("cloth")
        before = self.do
        self.told_count(self.presses() + " fast to climb back!")
        yield self.until(lambda: self.pulls >= 4, 3.6)
        self.dragged, self.leads = None, 0
        self.thor.play("grabs", stay=True)
        self.thor.pop(1.15)
        self.sound("whoosh")
        self.told_count(before)

    def press(self, key):
        if key == "space":
            self.yells()

    def click(self, x, y, thing):
        self.yells()

    def yells(self):
        """Space is his voice. It means hold on when he's behind the sled, on by when there's a hare, and go for all the rest."""
        if self.over_there:                             # whoever can't wait digs them out faster
            self.digs = True
        elif self.dragged is not None:
            self.pulls += 1
            self.wants = max(0, 1 - self.pulls * 0.25)
            self.thor.flash()
            self.sound("rope")
        elif self.hare and self.hare.fun:
            self.hare.fun = False
            self.hike = -9
            self.shouts("On by!", "leave it alone")
            self.good(self.hare)
            self.calm = None
        elif self.on_sled:                              # no dog is listening anymore, so they all just yell along
            if self.tight <= 0 and self.steers and not self.flies:
                self.tight = 0.4
                for who in self.riders:
                    who.vup = random.uniform(50, 110)
                self.talks(self.thor, "Wooo!", 0.6)
        elif self.climbs:
            if self.tight <= 0:                         # three times a second is enough, and everybody pushes
                self.tight, self.push = 0.18, min(236, self.push + 74)
                self.shoves += 1
                for who in self.riders:
                    if who.pushes is not None:
                        who.vup = 0.3
                        self.burst("dust", (who.x - 8, who.y), 2)
                for dog in self.dogs[:2]:
                    dog.z = 7
                self.sound("sand")
                if self.time > self.last_yell + 1.4:
                    self.last_yell = self.time
                    self.shouts("Hike!", "go")
        elif self.steers and self.tight <= 0:
            # they run by themselves. yelling makes all six of them jump, and the second time somebody falls off
            self.tight, self.push = 0.55, min(150, self.push + 75)
            self.sound("whoosh")
            for dog in self.dogs:
                dog.z = 14
            self.bump(120)
            if self.time < self.hike + 3.5 and self.riders:
                self.hike = self.time
                self.talks(self.riders[-1], "Aaah!", 0.8, 2)
                who = self.riders[-1].who               # and whoever fell off because of that doesn't wait as long the next time
                self.passed[who] = self.passed.get(who, 0) + 1
                self.falls_off()
                self.reason("Too much yelling! Somebody fell off.")
            else:
                self.hike = self.time
                self.reason("Only yell when you see the Space key!")
                if not self.riders or not self.talks(self.riders[-1], "Not so fast!", 1.2, 1):
                    self.shouts("Hike!", "go")

    # ---- the round ---------------------------------------------------------------------------------------------------

    def play(self):
        self.glows = self.run(self.lights())
        self.sits(self.base + 590, TOP + 4)            # she's there from the start, so he sees where it goes
        self.howls()
        yield 1.5
        self.shouts("Hike!", "go")
        self.steers = True
        self.bump(70)
        yield from self.forest()
        yield from self.root()
        yield from self.hares()
        yield from self.lake()
        yield from self.uphill()
        yield from self.downhill()
        yield from self.flight()
        yield from self.snow()

    def lights(self):
        """The northern lights move all the time, because one picture of them fades into the next."""
        while True:
            for name in ("north_glow_1", "north_glow_2"):
                self.fade(name, random.uniform(0.5, 1), 1.7)
                yield 1.8
                self.fade(name, 0, 2.2)
                yield random.uniform(0.6, 1.4)

    def howls(self):
        """Before they run they all howl."""
        for i, dog in enumerate(self.dogs):
            dog.picture = SITS[dog.coat]
        self.sound("howl")

    def forest(self):
        """First one friend, then one tree, and the dogs wait until he has steered the right way."""
        self.part(240, 240, 12, 0, 0)
        self.told_count("Drive up to your friend!")
        yield from self.learns(self.sitting[0], lambda it: abs(self.lane - it.lane) < 17)
        yield self.until(lambda: not self.sitting, 3)
        self.told_count("Now drive around the tree!")
        self.lesson = self.tree(self.base + 680, self.lane)
        yield from self.learns(self.lesson, lambda it: abs(self.lane - it.lane) >= 20)
        yield 1.2
        self.told_count("Pick up everybody with a red lamp!")
        self.part(220, 265, 16, 400, 900)
        self.after(8, self.somebody)
        yield 16

    def learns(self, it, done):
        self.teaches, since = it, 0
        while since < 7 and it.x > self.base + LEAD - 20:
            near = it.x < self.base + LEAD + 190
            self.calm = 20 if near and not done(it) else None
            since += self.dt if near else 0
            yield
        self.teaches = self.calm = None

    def somebody(self):
        """He's out here too, with his suitcase. Next year he's on the train."""
        who = Actor("sloth-walks", self.base + 720, TOP - 4, scale=0.5, shadow=False)
        seen = False
        while who.x > self.base - 60:
            who.x += 9 * self.dt
            who.z = 1.5 * abs(math.sin(self.time * 3))
            if not seen and self.riders and who.x < self.base + 250:
                seen = True
                self.talks(self.riders[-1], "Was that a sloth?", 1.6, 1)
            yield
        who.remove()

    def root(self):
        """Everybody hits this one. That's how he learns that he can hang on back there too."""
        self.next_tree = self.next_friend = 1e9
        root = Actor("root", self.base + 700, self.lane, layer="floor")
        root.lane, root.reach, root.hit, root.do = self.lane, 200, False, self.trips
        self.flat.append(root)
        yield self.until(lambda: root.hit, 4)
        yield self.until(lambda: self.dragged is None, 4)

    def trips(self, root):
        self.bump(190)
        self.shake(5, 0.3)
        self.sound("board")
        self.talks(self.thor, "Whoa!", 0.8, 1)
        self.run(self.drags())

    def hares(self):
        self.part(255, 300, 20, 400, 1050)
        for wait in (2.5, 6.5, 5.5):
            yield wait
            self.run(self.hare_comes())
            yield 1.5
            if wait != 2.5:
                self.reindeer_comes()
        yield 4

    def hare_comes(self):
        """It hops along in front of them, off to the side where the trees are, and the dogs want to go there too."""
        up = self.lane > MIDDLE
        hare = self.hare = Actor("hare", self.base + 700, self.lane, face="east")
        hare.fun, hare.lane = False, self.lane
        while hare.x > self.base + 455:
            hare.x += (self.speed - 330) * self.dt
            hare.z = abs(math.sin(self.time * 9)) * 14
            yield
        hare.fun = True
        self.told_count(self.presses() + ", or they chase the hare!")
        first, self.known["hare"] = "hare" not in self.known, True
        self.calm = 70 if first or self.lost_rounds else None
        end, since = TOP - 4 if up else LOW, 0
        thick = self.base + 800
        for i in range(3):
            self.tree(thick + 60 * i, end + (6 if up else -6) * (i % 2))
        self.next_tree = max(self.next_tree, thick + 420)
        while hare.fun and since < 3:
            since += self.dt
            hare.lane += clamp(end - hare.lane, -70 * self.dt, 70 * self.dt)
            hare.x += self.speed * self.dt
            hare.y, hare.z = hare.lane, abs(math.sin(self.time * 11)) * 18
            yield
        hare.fun, self.calm = False, None
        self.told_count("Pick up everybody with a red lamp!")
        while hare.x < self.base + 720 and hare.x > self.base - 60:
            hare.x += (self.speed + 260) * self.dt
            hare.z = abs(math.sin(self.time * 13)) * 20
            yield
        hare.remove()

    def reindeer_comes(self):
        """Three of them walk over the trail, one after the other, and they've got time."""
        down, first = chance(0.5), "deer" not in self.known
        for i in range(3):
            deer = Actor("reindeer-1", self.base + 760 + 96 * i, (TOP - 20 - 22 * i) if down else (LOW + 10 + 22 * i))
            deer.lane, deer.goes, deer.waits_for, deer.met = deer.y, 24 if down else -24, 0, False
            deer.flip = False
            self.herd.append(deer)
        self.next_tree = max(self.next_tree, self.base + 1150)
        if first:
            self.known["deer"] = True
            self.run(self.tells(self.herd[-1]))

    def tells(self, deer):
        """The dogs slow down for the first ones, so there's time to read what one of them says. It's true: the others lose theirs before winter."""
        fast = self.fast, self.faster
        yield self.until(lambda: deer.x < self.base + 590, 3)
        self.next_friend = max(self.next_friend, self.base + 1000)
        self.quiet = 0
        self.talks(deer, "We're all girls. In December the boys don't have antlers.", 4, 3)
        self.fast = self.faster = 120
        yield 2.9
        self.fast, self.faster = fast

    def reindeer_walks(self, deer, x, y, dt):
        deer.waits_for -= dt
        if deer.waits_for <= 0:
            deer.lane += deer.goes * dt
            deer.picture = "reindeer-%d" % (1 + int(self.time * 3 + deer.x) % 2)
        deer.y = deer.lane + self.rise(deer.x)
        if deer.x < self.camera - 80:
            deer.remove()
            self.herd.remove(deer)
        elif not deer.met and abs(deer.x - x - 60) < 60 and abs(deer.lane - y) < 15:
            # nobody runs into a reindeer. the dogs stop by themselves, and it looks at them for a while
            deer.met, deer.waits_for, deer.picture = True, 1.6, "reindeer-3"
            self.speed = 20
            self.bump(80)
            self.push = 0
            self.streak = 0
            self.talks(deer, "...", 1.2)
            deer.lane += 34 if deer.lane > y else -34

    def lake(self):
        """The trees end, and the whole sky lies under them too."""
        self.part(235, 260, 4, 0, 1150, grip=0.7)
        self.next_friend = self.base + 720
        self.fade("north_ice", 1, 2.5)
        self.icy = True
        for name in ("north_snow_1", "north_snow_2", "north_snow_3"):
            self.fade(name, 0, 2.5)
        self.told_count("Ice! Your friends slide on it.")
        yield 4.5
        self.part(310, 350, 13, 0, 1000, grip=0.42)
        self.told_count("It's slippery! Steer early!")
        since = wait = 0
        while since < 8.5 or (self.base + 760 + 365) % (2 * TILE) < 2 * TILE - 520:      # and then the hill begins right behind the lake
            since, wait = since + self.dt, wait - self.dt
            if wait <= 0:
                wait = 1.9
                crack = Actor("crack", self.base + 700, clamp(self.lane + random.uniform(-30, 30), TOP, LOW), layer="floor")
                crack.lane, crack.reach, crack.hit, crack.do = crack.y, 13, False, self.spins
                self.flat.append(crack)
            yield

    def spins(self, crack):
        self.spin = 0.9
        self.sound("glass")
        self.shake(3, 0.2)
        self.bump(120)
        self.talks(self.thor, "Whoa!", 0.8)
        self.vrow += random.choice((-150, 150))

    def uphill(self):
        """The hill is too steep for six dogs. Three friends get off and push, and the hares have been waiting for them up there."""
        for name in ("north_snow_1", "north_snow_2", "north_snow_3"):
            self.fade(name, 1, 1)
        self.icy = False
        for crack in self.flat:
            crack.hit = True
        self.run(self.goes_dim(self.flat[:], 0.8))
        self.next_friend = self.next_tree = 1e9
        self.told_count("Here comes the hill!")
        self.part(340, 320, 3, 0, 0)                    # they still have all of their speed
        yield 1.05                                      # first the ice is all snow, and then the hill comes, or you see where its first piece starts
        self.fade("north_ice", 0, 0.1)
        tile = int((self.base + 700) / TILE) + 1
        tile += tile % 2                                # the first piece of the hill isn't turned over, so it starts at an even one
        self.hill = tile * TILE
        self.pieces = []
        for i in range(6):
            it = Actor("hill_%d" % i, 0, 0, layer="floor", shadow=False)
            it.i = i
            self.pieces.append(it)
        self.put_pieces()
        self.fade("north_valley", 1, 0)
        yield self.until(lambda: self.base + SLED > self.hill + 70, 9)
        self.told_count(self.presses() + " again and again to push!")
        self.sure = min(self.sure, 4)
        self.part(-75 + 20 * self.lost_rounds, -75 + 20 * self.lost_rounds, 0.6, 0, 0)
        self.climbs, self.leads, self.push, self.mercy = True, 96, 130, 0
        strong = [r for r in self.riders[1:] if r.who != "girl-rain-jacket"]             # from the side her hood hides her face, so she stays on it
        for n, who in enumerate(strong[-3:]):
            who.pushes, who.inside, who.from_x, who.vup = n, 0, who.x, 0
            self.sound("step_snow")
        yield from self.pushes_up()
        self.climbs, self.leads = False, 0
        for who in self.riders:
            if who.pushes is not None:
                who.pushes, who.inside, who.from_x, who.angle, who.vup = None, 0, who.x, 0, 0
                self.sound("step_wood")

    def goes_dim(self, things, seconds):
        for i in range(int(seconds * 60)):
            for it in things:
                it.alpha = 1 - i / seconds / 60
            yield

    def pushes_up(self):
        """First he only pushes. Then a snowball comes slowly and right at him, then more of them, and the big ones wait near the top."""
        wait, since, balls, gone, slips = 0.5, 0, 0, False, 5
        while self.base + SLED < self.hill + PEAK - 30:
            since += self.dt
            if self.shoves > 3 or since > 4:
                wait -= self.dt
            self.mercy = max(0, since - 7) * 22         # whoever's too slow gets there too
            if not self.shoves and since > slips and self.riders:       # nobody pushes, so one after the other slides back down
                slips += 2
                self.slips_down()
            far = self.hill + PEAK - self.base - SLED
            if wait <= 0 and far > 440:
                balls += 1
                if balls == 1:
                    self.told_count("Now dodge the snowballs too!")
                big = balls > 2 and far < 900
                lane = clamp(self.lane + random.uniform(-9, 9), TOP + 8, LOW - 4)
                self.ball_starts(lane, big, balls % 2 == 1, (60 if balls == 1 else 90 if balls < 4 else 110) * self.ease)
                if balls > 3 and not big and not self.lost_rounds and chance(0.6):                       # two at the same time, and there's always room on one side
                    self.ball_starts(lane + (46 if lane < MIDDLE else -46), False, False, 90)
                wait = (2.2 if balls == 1 else 1.9) / self.ease ** 2
            if not gone and far < 170:                  # the trees in the sky's own picture go too, or they stand on top of the mountains
                gone = True
                self.cancel(self.glows)
                for name in ("north_snow_1", "north_snow_2", "north_snow_3", "north_wood", "north_sky", "north_glow_1", "north_glow_2"):
                    self.fade(name, 0, 1)
            yield

    def ball_starts(self, lane, big, hare, fast):
        kind = "big" if big else "mid"
        ball = Actor(kind + "-0", self.camera + 700, lane + self.rise(self.camera + 700))
        ball.kind, ball.lane, ball.fast, ball.met, ball.far, ball.hare = kind, lane, fast, False, 0, None
        if hare:
            ball.hare = Actor("hare", ball.x, ball.y, shadow=False)
            if "hares" not in self.known and self.riders:
                self.known["hares"] = True
                self.after(0.9, self.sees_them)
        self.snowballs.append(ball)

    def sees_them(self):
        if self.riders and self.climbs:
            self.talks(self.riders[0], "The hares are back!", 1.5, 2)

    def balls_come(self, x, y, dt):
        """They roll down the hill at him, and a hare runs on top of some of them."""
        for ball in list(self.snowballs):
            ball.fast += 26 * dt
            ball.x -= ball.fast * dt
            ball.far += ball.fast * dt
            half = 43 if "big" in ball.kind else 30
            ball.picture = "%s-%d" % (ball.kind, int(ball.far / half / 6.283 * TURNS) % TURNS)
            ball.y = ball.lane + self.rise(ball.x) + 3
            ball.z = abs(math.sin(ball.far / 34)) * 5 - UNDER[ball.kind]
            if ball.hare:
                ball.hare.x, ball.hare.y = ball.x, ball.y + 0.2
                ball.hare.z = ball.z + UNDER[ball.kind] + 2 * half - 5 + abs(math.sin(self.time * 14)) * 7
            if ball.x < self.camera - 80:
                self.snowballs.remove(ball)
                if ball.hare:
                    ball.hare.remove()
                ball.remove()
            elif not ball.met and ball.x < x - 66 - half * 0.5:
                ball.met = True
                self.good((x + 50, max(56, y + self.rise(x) - 126)))
                self.sure += 1
            elif not ball.met and self.climbs and self.safe <= 0 and abs(ball.x - x - 6) < 42 + half * 0.5 and abs(ball.lane - y) < 6 + half * 0.36:
                self.rolled_up(ball)

    def slips_down(self):
        """He doesn't push at all, so somebody slides off the back and walks home."""
        who = ([r for r in self.riders if r.pushes is None] or self.riders)[-1]
        self.riders.remove(who)
        who.remove()
        self.walked.append(who.who)
        self.sound("step_snow")
        self.burst("dust", (who.x, who.y), 12)
        self.reason("Nobody pushes! %s!" % self.presses(), 1.9)

    def rolled_up(self, ball):
        """Whoever sits in front gets rolled up in it, and only two boots stick out."""
        ball.met = True
        self.freeze(0.07)
        self.shake(7, 0.35)
        self.sound("board")
        self.burst("dust", (ball.x - 20, ball.y - 30), 26)
        self.bad(self.thor)
        self.speed, self.push, self.safe = -130, 60, 2
        self.sure = min(self.sure, 2)
        self.bump(110)
        inside = [r for r in self.riders if r.pushes is None] or self.riders
        if inside:
            who = inside[-1]
            self.riders.remove(who)
            who.remove()
            self.below.append(who.who)
            ball.kind += "_in"
            self.talks(self.thor, "Hey! Come back!", 1.2, 1)
            self.reason("A snowball took one! They'll be back.", 2.6)

    def put_pieces(self):
        """The hill is six pieces of snow, 688 wide, and the first one is still flat. The last two take turns, so the way down never ends, on neither side of the screen."""
        first = max(3, int((self.camera - 24 - self.hill) / TILE))
        for it in self.pieces:
            n = it.i - 1
            if n > 2:
                n = first if (first - n) % 2 == 0 else first + 1
            left = self.hill + TILE * n
            top = 194 + min(self.high(left), self.high(left + TILE)) - self.high(self.base + SLED) + self.shift       # its first row is the back of the snow
            it.x, it.y, it.z = left + TILE / 2, -500 + it.i, -(top + TALL[it.i] + 500 - it.i)

    def downhill(self):
        """On top it's quiet. Then there are fifteen of them on one sled, and it has no brakes."""
        self.part(0, 0, 1, 0, 0)
        self.next_friend = 1e9
        self.steers = False
        self.told_count("There's the cabin, way down there.")
        yield 1.6
        self.talks(self.thor, "Uh oh.", 1, 2)
        for i, dog in enumerate(self.dogs):
            dog.inside, dog.from_x, dog.picture, dog.angle, dog.high = 0, dog.x, SITS[dog.coat], 0, 30
            self.sound("step_wood")
            yield 0.16
        self.on_sled = True
        for who in self.riders:
            self.arms_up(who)
        self.all_yell()
        self.rope.points = []
        self.part(400, 520, 15, 0, 0, grip=1)
        self.steers = True
        self.told_count("No brakes! Steer between the trees!")
        for i, name in enumerate(self.below):           # whoever got rolled up on the other side comes along on his belly
            self.slides(name, self.camera - 60 - 70 * i)
        self.below = []
        self.sure = min(self.sure, 3)
        self.told_count()
        end = self.since + 19
        gate = self.base + 1000
        self.run(self.leans_down())
        self.after(5, self.somebody_looks)
        self.after(10.5, self.somebody_wins)
        middle, self.row_of = MIDDLE, 0                 # how many gates in a row went wrong
        while self.since < end:
            if self.base + 700 > gate:
                slow = self.since < 9 or self.lost_rounds
                half = 50 if self.row_of or self.since < 3 else min(50, (42 if slow else 35) + 4 * self.lost_rounds)
                middle = clamp(middle + random.choice((-1, 1)) * random.uniform(20, 40 if slow else 60), TOP + half - 8, LOW - half + 8)
                for y, off in ((middle - half, -42), (middle + half, 42)):      # the one further away comes first, so you see where they stand
                    self.tree(gate + off, y).gate = gate
                self.run(self.counts_gate(gate))
                gate += random.uniform(560, 640) if slow or self.row_of else random.uniform(470, 560)
            if chance(0.006) and not self.air:
                self.bump(random.uniform(90, 150))
                self.sound("whoosh")
            yield

    def somebody_looks(self):
        """The three reindeer from before stand next to the trail and don't get it."""
        some = [Actor("reindeer-3", self.base + 700 + 62 * i, 0) for i in range(3)]
        for i, deer in enumerate(some):
            deer.lane, deer.hit, deer.half = TOP - 16 - 5 * (i % 2), True, 50
            self.trees.append(deer)
        yield self.until(lambda: some[1].x < self.base + 330, 4)
        self.talks(some[1], "...", 1)

    def somebody_wins(self):
        """And the hare is faster than all of them."""
        kind, x, lane, far = "big", self.camera - 60, TOP - 12, 0
        ball, hare = Actor(kind + "-0", x, 0, z=-UNDER[kind]), Actor("hare", x, 0, shadow=False)
        while ball.x < self.camera + 720 and not self.over_there:
            far += (self.speed + 190) * self.dt
            ball.x = hare.x = x + far
            ball.y = lane + self.rise(ball.x)
            hare.y = ball.y + 0.2
            ball.picture = "big-%d" % (-int(far / 43 / 6.283 * TURNS) % TURNS)
            hare.z = 81 + abs(math.sin(self.time * 14)) * 7
            if self.riders and "won" not in self.known and ball.x > self.base + 300:
                self.known["won"] = True
                self.talks(self.riders[0], "Did a hare just pass us?", 1.8, 1)
            yield
        ball.remove()
        hare.remove()

    def counts_gate(self, x):
        yield self.until(lambda: self.base + SLED > x - 160, 5)
        before = self.crashes
        yield self.until(lambda: self.base + SLED > x + 50, 3)
        if self.crashes == before:
            self.clean += 1
            self.row_of = 0
            self.sure += 1
            self.good((self.base + SLED + 150, max(56, self.row + self.rise(self.base + SLED) - 138)), 10)
            if self.behind:                             # one good gate, and somebody climbs back on. after a lost round it's two
                for who in self.behind[:2 if self.lost_rounds else 1]:
                    self.behind.remove(who)
                    self.arms_up(self.seat(who.who, who.x))
                    who.remove()
                self.sound("step_wood")
                self.reason("Somebody climbed back on!", 1.6)
        else:
            self.row_of += 1

    def arms_up(self, who):
        who.picture = "star-%d" % LINE.index(who.who)

    def all_yell(self):
        """All of them yell like on a roller coaster."""
        self.sound("cheer_kids")

    def leans_down(self):
        """The view goes ahead of them, so you see what's coming down there."""
        self.leads = 60
        while self.shift > -34:
            self.shift -= 22 * self.dt
            yield

    def flight(self):
        """There's a cabin with snow up to its roof, and from the left it looks just like more hill."""
        self.next_tree = 1e9
        self.steers = False
        self.told_count("Never let go!")
        x = self.base + 900
        cabin = Actor("log_cabin", x, 0, shadow=False)
        cabin.lane, cabin.half, cabin.z = MIDDLE - 20, 170, -60            # behind them, so you see everybody go up over the roof
        self.trees.append(cabin)
        cabin.hit = True
        while self.base + SLED < x - 140:
            self.lane += clamp(MIDDLE + 16 - self.lane, -90 * self.dt, 90 * self.dt)
            yield
        while self.base + SLED < x - 10:                       # up over the roof
            self.air = 118 * (self.base + SLED - x + 140) / 130
            self.vair = 1
            yield
        self.sound("whoosh")
        self.flies, self.leans, self.vair = True, -20, 0
        self.fast = self.faster = 150
        self.leads = 270
        for who in self.riders:
            who.face = "east"
        start, since, shift = self.row + self.shift - self.air, 0, self.shift
        self.slow(1.8, speed=0.45)
        drift = 0
        while since < 3.4:
            since += self.dt
            t = since / 3.4
            wants = self.arrows[1] or (clamp((self.mouse[1] - self.path[0][1]) / 50, -1, 1) if self.by_mouse and self.mouse and self.path else 0)
            drift += (wants * 30 - drift) * min(1, self.dt * 3.5)              # up there he can still steer a bit, and the whole tail does the same
            high = drift + start + (128 - start) * min(1, t * 2.4) - 16 * math.sin(min(1, t * 1.6) * math.pi) + 900 * max(0, t - 0.6) ** 2
            self.shift = shift + 420 * t * t + 90 * t
            self.air = self.row + self.shift - high
            self.leans = -22 + 80 * max(0, t - 0.3)
            self.flight_of(high)
            yield
        self.sound("splash_big")

    def flight_of(self, high):
        """Thor has the handlebar, and everybody has the feet of the one in front of them."""
        x, turn = self.base + SLED, math.radians(self.leans)
        self.path.insert(0, (SLED - 88 * math.cos(turn), high - 6 - 88 * math.sin(turn)))
        self.path = self.path[:140]
        self.thor.x, self.thor.y, self.thor.z = self.base + self.path[0][0], 300, 300 - self.path[0][1]
        for i, who in enumerate(self.riders):
            px, py = self.path[min(len(self.path) - 1, 9 * (i + 1))]            # they fly along behind him like the tail of a kite
            goal_x, goal_y = self.base + px - 31 * (i + 1), py + (5 + 3 * i) * math.sin(self.time * 5 - i * 0.7)
            who.x += (goal_x - who.x) * min(1, self.dt * 9)
            who.y = 299 - i * 0.1
            who.z += (300 - goal_y - who.z) * min(1, self.dt * 9)
            who.angle = 24 * math.sin(self.time * 5 + i * 1.3)
        for i, dog in enumerate(self.dogs):
            dog.y = 301
            dog.x = x + 70 + 34 * (i % 3) + 10 * math.sin(self.time * 3 + i)
            dog.z = 300 - high + 44 * (i // 3) + 12 * math.sin(self.time * 4 + i * 2) - 20 * (i % 3)
            dog.picture = "%s-%d" % (dog.coat, int(self.time * 16 + i * 3) % STEPS[dog.coat])

    def snow(self):
        """Whump. Nothing moves. Then one head after the other comes out of the snow."""
        cloud = Box(320, 345, 720, 400, "#dcebf7", layer="screen")
        self.shake(9, 0.6)
        self.sound("whump")
        for it in self.trees + self.posts + self.pieces + self.dogs + self.behind + self.snowballs + [self.sled, self.front]:
            it.remove()
        came = [who.who for who in self.riders]
        late = [name for name in EIGHT if name not in came]
        self.mouth.who = None
        for who in self.riders:
            who.remove()
        self.trees, self.posts, self.pieces, self.herd, self.flat, self.behind, self.riders = [], [], [], [], [], [], []
        self.thor.alpha = 0
        self.over_there = True
        self.fast = self.faster = self.speed = self.shift = self.ahead = self.leads = self.base = self.camera = 0
        self.hill = None
        for name, to in (("north_valley", 0), ("north_sky", 1), ("north_snow_1", 1), ("north_snow_2", 1), ("north_snow_3", 1), ("north_wood", 1)):
            self.fade(name, to, 0.1)
        Actor("log_cabin", 492, 226, shadow=False)
        self.fire = Actor("campfire", 522, 256, shadow=False)
        self.glows = self.run(self.lights())
        self.rope.points = []
        for line in self.ruts:
            line.points = []
        wreck = Actor("sled", 92, 236, angle=-64, shadow=False)
        spots = [(44 + 41 * i, 264 if i % 2 else 287) for i in range(8)]
        heaps = [Actor("heap", x, y + 1, shadow=False) for x, y in spots] + [Actor("heap", 88, 241, shadow=False), Actor("heap", 448, 294, shadow=False)]      # his is right of where the card comes up
        self.tip.show()
        self.told_heads(0)
        yield cloud.glide(320, 342, 0.1)
        for i in range(30):
            cloud.alpha = 1 - i / 30
            yield
        cloud.remove()
        yield 0.4
        n = 0
        for (x, y), who in zip(shuffled(spots), came):
            self.tip.who = heaps[spots.index((x, y))]
            self.tip.show("click" if self.by_mouse else "space", "Dig")
            self.digs = False
            yield self.until(lambda: self.digs, 1.1)
            one = Actor(who, x, y, face=random.choice(("south", "south-east", "south-west")), shadow=False)
            one.hop(34, 0.34)
            self.burst("dust", (x, y - 30), 8)
            n += 1
            self.sound("step_snow")
            self.float(str(n), (x, y - 84), "good")
            self.told_heads(n)
            for star, needs in ((1, 3), (2, 7), (3, 8)):
                if n == needs and (star < 3 or self.crashes <= 5):
                    self.earn(star)
            yield 0.16
        self.tip.show()
        self.told_heads(n, done=True)
        for i in range(6):
            dog = Actor(SITS[COATS[i % 3]], 26 + 61 * i, 297 - 3 * (i % 2), shadow=False)
            dog.hop(26, 0.3)
            self.burst("dust", (dog.x, 270), 5)
            self.sound("step_snow")
            yield 0.1
        yield 0.4
        # he's the last one, he has a heap of his own next to the fire, and he didn't let go
        heaps[-1].wiggle()
        self.sound("cloth")
        yield 0.5
        heaps[-1].wiggle()
        yield 0.4
        self.thor.stop()
        self.thor.picture, self.thor.flip = "thor_star", False
        self.thor.x, self.thor.y, self.thor.z, self.thor.alpha, self.thor.angle = 448, 296, 22, 1, 0
        self.thor.hop(60, 0.55)
        bar = Actor("handlebar", 448, 295, shadow=False)
        self.thor.attach(bar, -41, -44)
        self.burst("dust", (448, 262), 26)
        self.shake(4, 0.25)
        self.sound("step_snow")
        yield 0.55
        self.thor.say("I didn't let go!", 2 if late else 3)
        self.cheer()
        yield 1.9
        for i, who in enumerate(late):                  # nobody stays out there. the others walked, four of them in a row
            row = i // 4
            one = Actor(who, 676 + 28 * (i % 4) + 14 * row, 293 - 20 * row, face="west", shadow=False)
            one.glide(552 + 28 * (i % 4) - 14 * row, one.y, 1.5)
            if i == 0:
                one.say("We walked!" if len(late) > 1 else "I walked!", 2.6)
        yield 0.5 if not late else 2.2
        self.finish("Everybody's there!" if n == 8 else "You're there!", "%d of 8 friends were on the sled when it landed." % n,
                    "You hit %d tree%s." % (self.crashes, "" if self.crashes == 1 else "s"))

    def told_heads(self, n, done=False):
        tell(self, "Everybody is there!" if n == 8 else "Is everybody there?" if done else self.presses() + " to dig them out!", "%d of 8 heads" % n)

    def demo(self):
        """Behind the start sign he picks up the first one and drives around a tree."""
        yield self.until(lambda: self.sitting and self.sitting[0].x < self.base + LEAD + 250, 6)
        yield self.hold("up", 0.3)
        yield self.until(lambda: self.trees and self.trees[0].x < self.base + LEAD + 250, 7)
        yield self.hold("down", 0.3)
        yield 3
