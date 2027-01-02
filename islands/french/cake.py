"""French III. He drives a wedding cake up a mountain, sixty cream puffs high, and the only map is in French."""
import math
import random

from minigame import Actor, Game, KeyPlate, chance, clamp, people, pictures, shuffled

PIECE, GROUND, SLOPE = 128, 250, 30                    # how long a piece of the road is, where the truck stands on the screen, and how much a hill is
ROWS = (15, 12, 10, 8, 6, 5, 3, 1)                     # so many cream puffs are in each row, from the plate up
STEPS = (17, 14, 16, 16, 15, 16, 15, 16)               # and so high is each of them
BACK, FRONT = -69, 82                                  # where the wheels are
CALM, TIPS = 0.38, 1.7                                 # up to here the tower only wobbles, and after that it tips over this fast
KINDS = ("flat", "up", "down", "bump", "hole")
for road in ("road", "road_low", "ice"):
    pictures(road + ".png", PIECE, 200, " ".join("%s_%s_%d" % (road, k, n) for k in KINDS for n in range(5)), whole=True)
pictures("waterfall.png", 110, 224, "water_0 water_1 water_2 water_3", whole=True)
SHOUTS = "bump hole up down goats honk hush ice fast late soft".split()
CARDS = "rouge bleue verte roof no_goat bear smoke".split()
pictures("map_shouts.png", 200, 80, " ".join("says_" + w for w in SHOUTS), whole=True)
pictures("map_says.png", 276, 80, " ".join("map_%s_%s" % (c, way) for c in CARDS for way in ("up", "down")), whole=True)
pictures("cake_rows.png", 112, 34, " ".join("cake_%d" % n for n in range(8)), whole=True)
pictures("snow_bits.png", 32, 28, "snow_0 snow_1 snow_2 snow_3 snow_4", whole=True)
GUESTS = people("baker sister boy-teal-hat girl-blond-curls neighbor boy-green-hoodie grandmother")
people("girl-red-braids")

# what she shouts
SAYS = {
    "bump": "Une bosse !", "hole": "Un trou !", "up": "Ça monte !", "down": "Ça descend !", "goats": "Les chèvres ! Klaxonne !",
    "honk": "Klaxonne !", "hush": "Ne klaxonne pas !", "ice": "De la glace ! Ne freine pas !", "fast": "Plus vite !",
    "late": "Trop tard !", "soft": "Doucement !",
}
UP, DOWN = 1, -1
COLORS = {"rouge": ("#ff5a4a", "red"), "bleue": ("#58a8ff", "blue"), "verte": ("#5fe08a", "green")}
# what the paper for the fork means, and he only gets to read that when he took the wrong road
MEANS = {"roof": "If there's a goat on the roof, go %s.", "no_goat": "If there's no goat, go %s.", "bear": "If the bear sleeps, go %s.", "smoke": "If there's smoke, go %s."}
LANTERNS = (81, 217, 325, 461, 553, 671, 763)          # where they hang in the painting of the tunnel
TUNNEL, ROAD_END = 841, 170                            # how long the paintings are


def rise(kind, u):
    """How much higher the road is u pixels into a piece than where it began."""
    if kind in ("up", "down"):
        t = clamp(u / PIECE, 0, 1)
        return (SLOPE if kind == "up" else -SLOPE) * t * t * (3 - 2 * t)
    if kind in ("bump", "hole"):
        t = clamp(1 - abs(u - 64) / 34, 0, 1)
        return (9 if kind == "bump" else -9) * t * t * (3 - 2 * t)
    return 0


class Piece:
    """128 pixels of the road. more is what stands there or what she says about it."""

    def __init__(self, kind, x, high, n, look):
        self.kind, self.x, self.high, self.n, self.look, self.who, self.bumped, self.slick = kind, x, high, n, look, None, False, False

    def end(self):
        return self.high + {"up": SLOPE, "down": -SLOPE}.get(self.kind, 0)


class Cake(Game):
    title = "Sixty Cream Puffs"
    how = "You drive a wedding cake up a mountain. When the tower tips, drive under it. Your friend reads the map in French. Keep 45 of the 60 cream puffs."
    controls = [("right", "gas"), ("left", "brake"), ("space", "honk"), ("up down", "upper or lower road"),
                ("mouse", "right of the truck is gas, left is brake"), ("click", "the truck to honk, a road to take it")]
    arrows_by = "click"
    goals = (8, 45, 60)
    clock = 100
    scene = "fog_far"
    bounds = (0, 0, 640, 300)
    sounds_like = "summit"
    moves = []
    darkness = 0.72
    school = "French III is a full immersion class, so everything is in French."

    def start(self):
        self.wx, self.v, self.lean, self.swing, self.left, self.cy = 300, 0, 0, 0, 60, 0
        self.clock = None                                  # it starts with the first gas
        self.tilt, self.slope, self.free, self.gap, self.eats, self.wild = 0, 0, 0, 330, 0, 0.45
        self.mode, self.lane, self.turn, self.fork, self.icy, self.spin = "waits", DOWN, 0, None, False, 0
        self.quick, self.air, self.sky, self.held_up, self.ends = 0, 0, 214, [], None
        self.gas, self.here, self.honked, self.quiet, self.zone, self.look = 0, 214, -9, None, 0, "road"
        self.road, self.first, self.upper, self.things, self.loose, self.backs_ = [], 0, {}, [], [], []
        self.end, self.hall = 1e9, (1e9, 1e9)
        self.missed, self.saved, self.knows, self.caught, self.best, self.late, self.tries, self.windy, self.hurry = 0, 0, {}, [], 0, 0, 0, 0, False
        self.score, self.began, self.map, self.why, self.dims, self.fed = 60, False, None, None, 0.72, 0
        self.fork_says, self.wants_honk, self.slow_down, self.falling, self.tray, self.asked = None, None, None, [], (0, 0), 0
        self.shown, self.kid, self.road_done, self.more = None, None, False, "On the right road you get some back!"
        self.far = [[self.back("fog_far", 0.05, 10, 1), self.back("fog_far", 0.05, 10, 1, 688)],
                    [self.back("gorge", 0.07, 11, 0), self.back("gorge", 0.07, 11, 0, 688)],
                    [self.back("cloud_sea", 0.012, 12, 0)]]
        self.water = Actor("water_0", 0, 13, layer="floor", shadow=False, alpha=0)
        self.firs = [Actor("snow_fir", 0, 40 + n, layer="floor", shadow=False, off=n * 211 + 37 * (n % 3), much=0.4 + 0.12 * (n % 2), low=14 * (n % 3)) for n in range(6)]
        self.close = [Actor("snow_fir", 0, 340, layer="air", shadow=False, tint="#0b1018", off=n * 1130, much=1.7) for n in range(2)]
        self.truck = Actor("cake_truck", 214, GROUND, shadow=False, clicks=True)
        self.thor = Actor("driver", shadow=False)
        self.friend = Actor("girl-red-braids", face="south-east", shadow=False)
        self.small_map = Actor("page_small", shadow=False)
        self.truck.attach(self.friend, -16, -46, behind=True)
        self.truck.attach(self.thor, 22, -45, behind=True)
        self.truck.attach(self.small_map, -2, -50, behind=True)
        self.wheels = [Actor("truck_wheel", joint="middle", shadow=False) for _ in range(2)]
        self.truck.attach(self.wheels[0], BACK, -19)
        self.truck.attach(self.wheels[1], FRONT, -19)
        self.plate = Actor("cake_plate", shadow=False)
        self.beam = Actor("headlight", 0, 0, joint="left", layer="screen", shadow=False, alpha=0.8)
        self.fog = [Actor("fog_bank", 0, 62 + n, layer="floor", shadow=False, off=688 * n, flip=n == 1) for n in range(2)]
        self.zone_from, self.top = 0, None
        self.put("bakery", 40, 26, layer="floor", order=64)
        self.put(None, 52, 60, shines=120)
        self.baker = self.put("baker", 150, 30, layer="floor", order=119, face="east", hops=True)
        self.rows = [Actor("cake_%d" % n, 0, 0, shadow=False, off=0.0) for n in range(8)]
        self.panther = Actor("sugar_panther", 0, 0, shadow=False)
        self.lights = [Actor(None, 0, 0, shines=r, off=off, up=up) for off, up, r in ((-20, 90, 150), (190, 34, 150))]
        self.goats = [Actor("goat_run", -90, GROUND, off=36 * n, shadow=False) for n in range(3)]
        self.rider = None
        # how to drive, when to honk, and the two roads where it splits
        self.tip, self.horn = KeyPlate(), KeyPlate()
        self.ways = {UP: KeyPlate(), DOWN: KeyPlate()}
        self.pushes = 0                                    # which pedal he holds with the mouse when it's on the plate over his head
        self.tipped, self.fine, self.holds_it, self.hushed = 0, 0, {"tip": 1 + self.lost_rounds, "bump": 1}, False
        self.plan = self.way()
        for n in range(-2, 4):
            self.lay("flat")
        self.build()
        self.show()

    # ---- what's behind everything

    def back(self, picture, speed, deep, alpha, off=0):
        return Actor(picture, 320 + off, deep, z=deep - 342, layer="floor", shadow=False, alpha=alpha, much=speed, off=off, flip=off > 0)

    def put(self, picture, x, high, deep=-10, kind=None, order=None, long=0, **more):
        """Something that stays where it is while he drives by. With an order it's drawn right before or behind a part of the road."""
        it = Actor(picture, 900, 0, shadow=False, **more)
        it.wx, it.high, it.deep, it.kind, it.order, it.long, it.melted, it.next, it.born = x, high, deep, kind, order, long, False, 0, self.time
        self.things.append(it)
        return it

    # ---- the road

    def lay(self, kind, look=None):
        last = self.road[-1] if self.road else None
        x, high = (last.x + PIECE, last.end()) if last else (-256, 0)
        self.road.append(Piece(kind, x, high, len(self.road) + self.first, look or self.look))
        return self.road[-1]

    def build(self):
        """There's always a bit more road than you can see."""
        while self.road[-1].x < self.wx + 660:
            what = next(self.plan)
            if what:
                self.lay(*what) if isinstance(what, tuple) else self.lay(what)
        while self.road[0].x + PIECE < self.wx - 620:
            gone = self.road.pop(0)
            self.first += 1
            for p in (gone, self.upper.pop(gone.n, None)):
                if p and p.who:
                    p.who.remove()

    def piece(self, x, lane=DOWN):
        n = int((x + 256) // PIECE)
        up = self.upper.get(n)
        if up and lane == UP:
            return up
        return self.road[int(clamp(n - self.first, 0, len(self.road) - 1))]

    def high(self, x, lane=DOWN):
        p = self.piece(x, lane)
        return p.high + rise(p.kind, x - p.x)

    def sx(self, x):
        return x - self.wx + self.here

    def sy(self, high):
        return GROUND - (high - self.cy)

    def way(self):
        """The whole way up, one piece after the other. Every part of it ends by the clock, so everybody gets to see all of it."""
        for _ in range(3):
            yield "flat"
        yield from self.tells("bump")
        while self.when() > 90:
            yield from self.tells(self.deal(("hole", "bump", "up", "down")))
        while self.when() > 81:
            yield from self.tells(self.deal(("hole", "goats", "bump", "up", "down", "bump")))
        yield from self.tunnel(1)
        for n, ask in enumerate(self.asks()):
            if self.when() < (38 if n < 3 else 62):
                break
            yield from self.forks(*ask)
            if n < 2:
                yield from self.tells(self.deal(("hole", "bump")))
        self.run(self.no_more_roads(self.road[-1].x - 5 * PIECE))
        yield from self.tunnel(2)
        n = 0
        while not self.road_done:
            self.road_done = self.when() <= 15
            if n in (0, 4) or self.road_done:
                yield from self.a_few_more()
            if not self.road_done:
                yield from self.tells(self.deal(("ice", "hole", "snow", "up", "ice", "bump", "snow")))
            n += 1
        yield from self.last()

    def when(self):
        """What the clock is going to say when he gets to the end of the road that's there already."""
        return (self.clock or 100) - (self.road[-1].x - self.wx) / max(self.v, 160)

    def deal(self, cards):
        if not [c for c in self.caught if c in cards]:
            self.caught = shuffled(cards)
        card = [c for c in self.caught if c in cards][0]
        self.caught.remove(card)
        return card

    def tells(self, what):
        """A stretch with one thing in it that she says before he can see it."""
        yield from ["flat"] * random.randint(1, 2)
        if what == "goats":
            p = self.road[-1]
            self.run(self.herd(p.x))
            return
        if what == "ice":
            p = self.lay("flat")
            p.slick = True
            self.run(self.warns(p.x, "ice"))
            for _ in range(3):
                self.lay("flat").slick = True
            yield None
            return
        if what == "snow":
            p = self.lay("flat")
            self.run(self.ledge(p))
            yield "flat"
            return
        p = self.lay(what)
        self.run(self.warns(p.x + (20 if what in ("up", "down") else 40), what))
        yield None

    def no_more_roads(self, x):
        """Behind the last fork nobody can take the right road anymore, but there's somebody at the wall."""
        yield self.until(lambda: self.wx > x)
        self.more = "Somebody up ahead has more for you!"

    def a_few_more(self):
        """Whoever hardly has any left gets a few from a boy at the road, so there's always something to catch when the truck flies. It's never enough for a star."""
        if self.left > 5:
            return
        yield "flat"
        p = self.lay("flat")
        kid = self.kid = self.put("boy-teal-hat", p.x + 70, p.high + 36, layer="floor", order=119, face="west", hops=True)
        self.put("bread_basket", p.x + 102, p.high + 50, layer="floor", order=119)
        self.run(self.throws(kid))
        yield "flat"

    def throws(self, kid):
        yield self.until(lambda: self.wx > kid.wx - 320)
        kid.say("Attrape !", 1.6)
        yield self.until(lambda: self.wx > kid.wx - 230)
        many = int(clamp(7 - self.left, 0, 3))
        for n in range(3):
            self.run(self.gift(kid, n < many))
            yield 0.2
        yield 0.6
        if many:
            self.good(self.panther, 0, "+%d" % many)
        if self.kid is kid:
            self.kid = None

    def what_now(self):
        """The line on top. With only a few left it says where the next ones come from, and only when that's true."""
        if self.fork:
            return self.fork_says["means"] or "What does the map say?"
        if self.hurry:
            return "Faster!"
        if self.windy > 0.2:
            return "Too fast! The wind takes them."
        if self.hushed and not self.knows.get("hush", 0):
            return "Quiet now! Do not honk."
        if self.icy and not self.knows.get("ice", 0):
            return "Ice! Do not brake."
        if self.left > 5 or self.road_done and not self.kid:
            return "Keep the tower over the truck!"
        return self.more

    def last(self):
        """The last hill. The bridge behind it is gone, so the road just breaks off."""
        while self.road[-1].n % 5 != 4:                    # this is the piece the broken end was painted to
            yield "flat"
        p = self.lay("up", "none")
        self.end = p.x + PIECE
        self.put("road_end", p.x + ROAD_END / 2, p.high - 116, layer="floor", order=121)
        self.run(self.leaps())
        while True:
            yield "gap"

    def tunnel(self, zone):
        """Through the mountain. The painting lies over the road, so nobody sees what turns into something else behind it."""
        yield "flat"
        a = self.lay("flat")
        for n in range(6):
            if zone == 2 and n == 5:
                self.look = "ice"                          # the snow begins where the tunnel ends
            self.lay("flat")
        x = a.x + 20
        self.put("tunnel", x + TUNNEL / 2, a.high - 68, layer="floor", order=122, long=TUNNEL)
        for n, off in enumerate(LANTERNS):
            self.put(None, x + off, a.high + 130, kind="lantern", shines=80, tint="#ffd9a0", flickers=n)
        for n in range(2):
            self.put("portal", x + TUNNEL * n, a.high - 84, layer="air", order=335, flip=n == 1)
        self.hall = x, x + TUNNEL
        self.run(self.inside(x, zone))
        yield None

    # ---- what happens on the way

    def tell(self, line, sub=None):
        """The line on top, and only when it says something new."""
        if (line, sub) != self.top:
            self.top = line, sub
            self.call(line, sub)

    def near(self, x, seconds=1.7):
        return x - self.wx - FRONT < max(self.v, 90) * seconds

    def shout(self, what, seconds=1.9):
        """She holds the map up, and what she reads is written on it."""
        self.put_away()
        card = "says_" + what if what in SAYS else what
        self.map = Actor(card, self.truck.x, self.truck.y - 58, layer="screen", shadow=False, scale=0.1, born=self.time,
                         ends=self.time + seconds if seconds else 1e9, wide=138 if card[:4] == "map_" else 100)
        self.sound("page")

    def put_away(self):
        if self.map:
            self.map.remove()
            self.map = None

    def reads(self):
        """The map jumps out of her hands, over the road in front of the truck, and goes back into them."""
        it = self.map
        self.small_map.alpha = 0 if it else 1
        if not it:
            return
        k = min(1, (self.time - it.born) / 0.24, max(0, (it.ends + 0.16 - self.time) / 0.16))
        k = 1 - (1 - k) * (1 - k)
        x, y = self.truck.x - 2, self.truck.y - 52
        it.x, it.y, it.scale = x + (640 - 12 - it.wide - x) * k, y + ((142 if it.wide > 100 else 130) - y) * k, 0.1 + 0.9 * k
        it.angle = -8 * (1 - k) + 1.2 * math.sin(self.time * 2.6)
        if self.time > it.ends + 0.16:
            self.put_away()

    def explains(self, line, sub=None):
        """After a mistake the line on top says what the French meant."""
        self.why = line, sub, self.time + 3

    def warns(self, x, what):
        yield self.until(lambda: self.near(x, 2.1 if what in ("bump", "hole") else 1.7))
        self.shout(what)
        if what in ("bump", "hole"):
            self.slow_down = what
            yield self.until(lambda: self.wx + FRONT > x + 30)
            self.slow_down = None

    def herd(self, x):
        yield self.until(lambda: self.near(x, 1))
        self.gap = min(self.gap, 40)
        self.shout("goats", 2.2)
        self.wants_honk = self.time
        yield self.until(lambda: self.gap > 200, 4)
        self.wants_honk = None

    def calls_honk(self):
        """One of them is on the truck, so she says it again until he does it."""
        while self.rider and self.mode == "road":
            if not self.fork:
                self.shout("honk", 1.4)
            self.wants_honk = self.wants_honk or self.time
            yield self.until(lambda: not self.rider, 3)
        self.wants_honk = None

    def ledge(self, p):
        """Snow hangs over the road. Sometimes it has to come down before he's there, and sometimes nobody may make a sound."""
        loud = chance(0.5)
        self.put("snow_cliff", p.x + 104, p.high + 34, layer="floor", order=64)
        snow = self.put("snow_heap", p.x + 98, p.high + 126, layer="floor", order=65)
        yield self.until(lambda: self.near(p.x, 3.1))
        self.shout("honk" if loud else "hush", 1.7)
        since = self.time
        self.wants_honk, self.hushed = since if loud else None, not loud
        yield self.until(lambda: self.honked > since or self.wx + FRONT > p.x + 30)
        heard = self.honked > since
        self.wants_honk, self.hushed = None, False
        if not loud:
            self.knows["hush"] = self.knows.get("hush", 0) + 1
        if not heard and not loud:
            self.saved += 1
            self.sound("right")
            return
        yield self.until(lambda: self.sx(snow.wx) < 590)       # he should see it come down
        for n in range(8 if heard == loud else 3):
            snow.high += 2 if n % 2 else -2                # it trembles first
            yield 0.05
        if heard == loud:
            # it slides off the ledge, and there it lies
            self.saved += 1
            self.sound("right")
            yield from self.comes_down(snow, p.x + 66, lambda: p.high - 4)
            yield self.until(lambda: self.wx + FRONT > snow.wx - 16)
            self.powder(snow.wx + 10, p.high + 10, 16, self.v)
            self.swing -= 0.5
            self.shake(5, 0.3)
        else:
            yield self.until(lambda: self.wx > p.x - 60)
            yield from self.comes_down(snow, None, lambda: self.cy + GROUND - self.panther.y + self.panther.z - 20)
            self.powder(self.wx - 60, snow.high, 13, self.v)
            self.slide(8, -1)
            self.explains("Klaxonne means honk." if loud else "Ne klaxonne pas means don't honk.", "The snow came down on the cake")
        self.sound("crate")
        snow.melted = True

    def comes_down(self, snow, x, floor):
        """Off the ledge and down. When there's no x it falls on the cake."""
        speed, snow.order, since, a = 0, 126, self.time, snow.wx
        while snow.high > floor():
            dt = self.dt or 1 / 60
            to = self.wx - 60 if x is None else x
            snow.wx = a + (to - a) * min(1, (self.time - since) / 0.3)
            speed += 620 * dt
            snow.high -= speed * dt
            yield
        snow.high = floor()
        self.shake(3, 0.2)
        self.sound("slide")
        self.powder(snow.wx, snow.high, 5)

    def powder(self, x, high, many, push=0):
        """The snow bursts into lumps. The big ones turn into powder, and the small ones fly out of the picture."""
        for n in range(many):
            big = n % 3 == 0
            it = self.put("snow_%d" % (n // 3 % 2 if big else 2 + n % 3), x + random.randint(-20, 20), high + random.randint(4, 26), 7, kind="snow", big=big, turns=random.randint(-300, 300))
            it.vx, it.vz = push + random.uniform(-110, 170) * (0.5 if big else 1), random.uniform(50, 130) if big else random.uniform(90, 250)
        self.burst("dust", (self.sx(x), self.sy(high) - 10), 8)

    def asks(self):
        """What it says on the map. Every one of them is a look at the road and a yes or a no."""
        colors, looks = shuffled(list(COLORS)), shuffled(("bear", "roof", "smoke"))
        cards = [colors[0], looks[0]] + shuffled((looks[1], looks[2], "no_goat", colors[1]))
        return [(card, chance(0.5), random.choice((UP, DOWN))) for card in cards]

    def forks(self, card, yes, way):
        """The road splits. If it's true, he takes the road she says, and if it isn't, the other one."""
        for _ in range(3):
            yield "flat"
        a = self.lay("flat")
        right = way if yes else -way
        self.run(self.splits(a, card, yes, way, right))
        yield None
        first = self.road[-1]
        kinds = ["flat"] * 4
        up, high = Piece("up", first.x + PIECE, first.end(), first.n + 1, self.look), 0
        self.upper[up.n] = up
        for k in kinds + ["down"]:
            last = self.upper[max(self.upper)]
            self.upper[last.n + 1] = Piece(k, last.x + PIECE, last.end(), last.n + 1, self.look)
        for k in ["down"] + kinds + ["up"]:
            self.lay(k, "road_low")

    def splits(self, a, card, yes, way, right):
        """Everything that isn't the truck stands behind the wall, so nobody is ever in his way."""
        x, wall = a.x + PIECE, dict(layer="floor", order=119)
        if card in COLORS:
            mine = card if yes else random.choice([c for c in COLORS if c != card])
            self.put("sign_post", x - 70, a.high + 40, **wall)
            self.put("post_lantern", x - 40, a.high + 50, tint=COLORS[mine][0], shines=46, **wall)
        elif card == "bear":
            if yes:
                self.put("bear_asleep", x - 80, a.high + 48, layer="floor", order=118)
            else:
                self.put("bear_awake", x - 80, a.high + 14, hops=True, **wall)
        else:
            self.put("stone_hut", x - 90, a.high - 10, kind="smoke" if card == "smoke" and yes else None, **wall)
            if yes if card == "roof" else not yes if card == "no_goat" else chance(0.5):
                self.put("goat_sit", x - 84, a.high + 66, layer="floor", order=119.5)
        yield self.until(lambda: self.near(x, 4))
        self.turn = 0
        self.fork = x
        self.asked += 1
        word = "up" if way == UP else "down"
        means = ("If the lantern is %s, go %%s." % COLORS[card][1] if card in COLORS else MEANS[card]) % word
        self.fork_says = {"n": self.asked, "right": right, "means": means if self.asked <= 1 + self.lost_rounds else None}
        self.shout("map_%s_%s" % (card, "up" if way == UP else "down"), None)
        yield self.until(lambda: self.wx + FRONT > x)
        self.lane = self.turn or random.choice((UP, DOWN))
        self.fork = self.fork_says = None
        self.put_away()
        self.sound("switch")
        # behind the wall when he drives on the upper road, and up on that road when he took the lower one
        up = self.lane == UP
        place = dict(layer="floor", order=79 if up else 81)
        high = a.high + SLOPE + (0 if up else 4)
        if self.lane == right:
            self.saved += 1
            self.sound("right")
            kid = self.put("boy-teal-hat", x + 400, high + (32 if up else 0), face="west", hops=True, **place)
            self.put("bread_basket", x + 432, high + (46 if up else 0), **place)
            yield self.until(lambda: self.wx > x + 170)
            many = min(3, 60 - self.left)
            for n in range(3):
                self.run(self.gift(kid, n < many))
                yield 0.2
            yield 0.6
            if many:
                self.good(self.panther, 0, "+%d" % many)
        else:
            bear = self.put("bear_awake", x + 400, high + (14 if up else 0), **place)
            yield self.until(lambda: self.wx > x + 200)
            self.explains(means, "That's what the map said")
            bear.say("Miam !", 1.6)
            bear.hops = True
            self.steals(bear, 12 - 2 * self.lost_rounds)
        yield self.until(lambda: self.wx > x + 6 * PIECE)
        self.lane = DOWN

    def flies(self, it, a, b, seconds, high):
        """Through the air from one thing that moves to another one."""
        since, k = self.time, 0
        while k < 1:
            k = min(1, (self.time - since) / seconds)
            (x0, y0), (x1, y1) = a(), b()
            it.x, it.y, it.angle = x0 + (x1 - x0) * k, GROUND + 5, 420 * k
            it.z = it.y - (y0 + (y1 - y0) * k - 4 * high * k * (1 - k))
            yield
        it.remove()

    def on_top(self):
        return self.panther.x, self.panther.y - self.panther.z - 6

    def gift(self, kid, counts):
        """The boy on the wall has a basket full, and he throws them back on top."""
        yield from self.flies(Actor("cream_puff", kid.x, GROUND, shadow=False), lambda: (kid.x - 10, kid.y - kid.z - 34), self.on_top, 0.5, 44)
        self.sound("pick")
        self.burst("stars", self.on_top(), 4)
        if counts and self.left < 60:
            self.left += 1

    def steals(self, bear, n):
        """The bear reaches over the wall, and what he gets he eats."""
        n = min(n if self.left > 30 else math.ceil(n * 0.6), self.left)
        for i in range(n):
            self.after(0.05 * i, self.takes, bear)
        self.left -= n
        self.missed += n
        self.lean, self.swing, self.free = 0.15, 0, 0.7
        if n:
            self.sound("plop")
            self.bad(self.panther, "-%d" % n)

    def takes(self, bear):
        self.run(self.flies(Actor("cream_puff", self.panther.x, GROUND, shadow=False), self.on_top, lambda: (bear.x - 6, bear.y - bear.z - 40), 0.45, 30))

    def inside(self, a, zone):
        """While he's in the mountain, the world outside turns into the next one."""
        yield self.until(lambda: self.wx > a - 30)
        self.dims = 0.42
        yield self.until(lambda: self.wx > a + 300)
        for n, layer in enumerate(self.far):
            for one in layer:
                one.alpha = 1 if n == zone else 0
        # nobody comes back here, so what's behind him doesn't have to be there anymore
        for f in self.fog + self.goats[1:]:
            f.remove()
        self.fog, self.goats = [], self.goats[:1]
        self.zone, self.look, self.zone_from = zone, "ice" if zone == 2 else "road", self.wx
        yield self.until(lambda: self.wx > a + TUNNEL - 170)
        self.dims = 0 if zone == 2 else 0.18

    def leaps(self):
        yield self.until(lambda: self.near(self.end, 4) and not self.kid)
        self.hurry = True
        self.shout("fast")
        if not self.near(self.end, 2):
            yield self.until(lambda: self.near(self.end, 2))
            self.shout("fast")
        yield self.until(lambda: self.wx > self.end - 40)
        yield from self.flight()

    # ---- driving

    def play(self):
        self.shout("soft", 1.6)
        self.tell("Doucement means go easy.")
        yield 1.6
        # the first two tips are slow, and they wait for him
        for way, line in ((1, "The tower tips! Drive under it."), (-1, "Now it tips back. Brake!")):
            self.tell(line)
            self.mode, self.pull, self.done = "learns", way, 0
            yield self.until(lambda: self.done > 0.4)
            self.sound("right")
        # and then the first goat, and that one doesn't eat anything yet
        self.pull = 0
        yield 0.5
        self.rider, self.wants_honk = Actor("goat_chew", -90, 0, shadow=False, clicks=True), self.time
        self.sound("cow_bell")
        self.shout("goats", 400)
        self.tell("Klaxonne means honk. Honk now!")
        yield self.until(lambda: not self.rider)
        self.wants_honk = None
        self.put_away()
        self.sound("right")
        yield 0.5
        self.mode, self.began = "road", True

    def foot(self):
        """Gas, brake, or nothing. With the mouse it's which side of the truck he holds, or the plate with the key on it."""
        gas = self.held("right") - self.held("left")
        if self.mouse_down and self.mouse:
            x, y = self.mouse
            if abs(x - self.tip.x) > 70 or abs(y - self.tip.y) > 34:
                self.pushes = 0
            gas = self.pushes or (1 if x > self.truck.x else -1)
        else:
            self.pushes = 0
        return gas

    def press(self, key):
        if key == "space":
            self.honk()
        if key in ("up", "down") and self.fork:
            self.takes_road(UP if key == "up" else DOWN)

    def takes_road(self, way):
        self.turn = way
        self.sound("tap")

    def click(self, x, y, thing):
        """A plate does what it says. Holding the mouse for gas never picks a road, only a click on one does."""
        def on(plate, wide):
            return plate.text and abs(x - plate.x) < wide and abs(y - plate.y) < 20
        self.pushes = {"right": 1, "left": -1}.get(self.tip_key(), 0) if on(self.tip, 60) else 0
        if thing is self.truck or thing and thing is self.rider or on(self.horn, 50):
            self.honk()
        elif self.fork:
            off = y - self.sy(self.high(self.fork - 4))
            for way in (UP, DOWN):
                if on(self.ways[way], 60):
                    self.takes_road(way)
                    return
            # the road itself counts too, until he has picked one
            if not self.turn and x > self.sx(self.fork) and 10 < abs(off) < 70:
                self.takes_road(UP if off < 0 else DOWN)

    def keys(self, dt):
        """The keys he needs right now: gas or brake over his head, the horn over the hood, and both roads where it splits."""
        self.fine += dt
        tips, key = self.lean + 0.45 * self.swing, None
        much = 0.3 if self.fine < 20 else 0.55             # whoever hasn't lost any for a while only needs it when it gets close
        if self.mode == "learns":
            key = {1: "right", -1: "left"}.get(self.pull) if abs(self.lean) > 0.2 else None
        elif tips > max(much, 0.5 if self.slow_down else 0):
            key = "right"
        elif tips < -much:
            key = None if self.icy else "left"
        elif self.slow_down and self.v > 150 or self.windy > 0.2:
            key = "left"
        elif self.mode != "road":
            key = None
        elif self.hurry or self.v < 118 and not self.slow_down:
            key = "right"
        self.tipped = self.tipped - dt if key != self.tip_key() else 0.3
        if key or self.tipped <= 0:
            word = "Gas" if key == "right" else "Slow down" if (self.slow_down or self.windy > 0.2) and not self.fork else "Brake"      # the map at a fork needs the room
            self.tip.show(key, word) if key else self.tip.show()
        # once he knows what klaxonne means, the key only comes when he's late
        late = 0 if self.knows.get("honk", 0) < 3 else 1.1
        self.horn.show("space", "Honk") if self.wants_honk and self.time - self.wants_honk >= late else self.horn.show()
        for way, name, word in ((UP, "up", "Up"), (DOWN, "down", "Down")):
            plate = self.ways[way]
            if not self.fork:
                plate.show()
                continue
            plate.show(name, word, now=self.turn in (0, way))
            plate.x = min(600, self.sx(self.fork) + 120)
            plate.y = self.sy(self.high(self.fork - 4)) + (-34 if way == UP else 44)

    def tip_key(self):
        text = self.tip.text
        return "right" if "right" in text else "left" if "left" in text else None

    def honk(self):
        if self.time - self.honked < 0.5:
            return
        self.honked = self.time
        if self.wants_honk:
            self.knows["honk"] = self.knows.get("honk", 0) + 1
        self.sound("car_horn")
        self.truck.pop(1.03)
        if self.rider or self.gap < 160:
            self.gap = 330
            if self.rider:
                self.rider.remove()
                self.rider = None

    def update(self, dt):
        if self.mode == "air":
            return self.fly(dt)
        if self.mode == "there":
            return
        self.score = self.left                             # what's still on the truck is what counts
        self.gas = self.foot()
        self.keys(dt)
        if self.mode == "learns":
            return self.learns(dt)
        a = 0
        if self.mode == "road":
            a = 170 if self.gas > 0 else (-260 if self.v > 0 else -170) if self.gas < 0 else 0
            if self.icy and self.gas < 0:
                # the wheels stop, and the truck doesn't
                a = -40
                self.spin += dt
                if self.spin > 0.3 and not self.free:
                    self.spin = -9
                    self.sound("deny")
                    self.shake(5, 0.4)
                    self.slide(5, 1)
                    self.explains("De la glace is ice.", "Ne freine pas means don't brake")
            a -= clamp(self.v, -30, 30)
            if self.v >= 300 and a > 0 or self.v <= -50 and a < 0:
                a = 0
            self.v = clamp(self.v + a * dt, -50, 300)
            if self.wx < self.best - 90:
                self.v = max(0, self.v)                    # it doesn't roll all the way down again
            self.clock = max(self.clock, 3)                # the wedding waits for him, but not until it's dark
            self.late += dt if self.clock <= 3 else 0
            if self.late > 28:
                self.mode = "there"
                self.run(self.too_late())
                return
        self.wx += self.v * dt
        self.best = max(self.best, self.wx)
        self.build()
        back, front = self.high(self.wx + BACK, self.lane), self.high(self.wx + FRONT, self.lane)
        slope = (front - back) / (FRONT - BACK)
        self.lean -= (slope - self.slope) * 0.8
        self.slope = slope
        for x in (self.wx + FRONT,):
            p = self.piece(x, self.lane)
            if p.kind in ("bump", "hole") and not p.bumped and x > p.x + 50:
                p.bumped = True
                self.shake(2 + max(0, self.v) / 60, 0.2)
                self.sound("crate")
                if self.v > 160 and self.mode == "road":
                    if not self.holds("bump"):
                        self.slide(5 if self.v < 185 else 8 - min(3, self.lost_rounds), -1 if p.kind == "bump" else 1)
                    self.explains("Une bosse is a bump." if p.kind == "bump" else "Un trou is a hole.", "Go slow when she reads that")
                else:
                    self.knows[p.kind] = self.knows.get(p.kind, 0) + 1
                    self.swing += (1 if p.kind == "hole" else -1) * 0.9 * (max(0, self.v) / 150) ** 1.7
            if p.kind in ("up", "down") and not p.bumped:
                p.bumped = True
                self.knows[p.kind] = self.knows.get(p.kind, 0) + 1
        if p.slick != self.icy:
            if self.icy:
                self.knows["ice"] = self.knows.get("ice", 0) + 1
            self.icy, self.spin = p.slick, 0
        if self.mode == "road":
            self.windy = self.windy + dt if self.v > 255 and not self.hurry else 0
            if self.windy > 0.6 and self.left and not self.free:
                self.slide(1, -1)                          # at full speed the wind takes them, one after the other
                self.free = 0.35
            self.balance(dt, a)
            self.chase(dt)
        self.show()

    def balance(self, dt, a):
        """Like a broom on your hand: it tips over by itself, and you drive under it. When the truck stands it calms down, but then the goats come."""
        out = abs(self.lean) - CALM
        wild = TIPS * (0.4 if self.icy else self.wild) * (1 - 0.15 * min(3, self.lost_rounds)) * (0.3 + 0.7 * self.left / 60)              # a small tower is easier to hold
        push = -2 * self.lean if self.v < 30 else -3 * self.lean if out < 0 else math.copysign(wild * out - 3 * CALM * max(0, 1 - out / 0.15), self.lean)
        self.swing += (push - 0.9 * self.swing - (0.007 if a > 0 else 0.0048) * a) * dt
        self.lean += self.swing * dt
        self.wild = min(1.3, self.wild + dt * 0.009)
        self.free = max(0, self.free - dt)
        if abs(self.lean) > 1 and not self.free:
            if self.holds("tip"):
                self.explains("That was close! Your friend held it.", "Drive to the side it tips to")
            else:
                self.slide(4 - min(1, self.lost_rounds), math.copysign(1, self.lean))
        if self.why and self.time > self.why[2]:
            self.why = None
        if self.why and not self.fork:
            self.tell(self.why[0], self.why[1])
        else:
            self.tell(self.what_now(), "%d of 60 left" % self.left)
        if self.left <= 0 and self.mode == "road":
            self.left = 0

    def holds(self, what):
        """The first time she catches it, so he finds out what happens before it costs him something."""
        if not self.holds_it[what]:
            return False
        self.holds_it[what] -= 1
        self.lean, self.swing, self.free, self.fine = math.copysign(0.4, self.lean), 0, 0.8, 0
        self.sound("crate")
        return True

    def slide(self, n, way):
        """The top of the tower comes off, and less of it when there isn't much left."""
        n = min(n if self.left > 30 else math.ceil(n * 0.6), self.left)
        x, y = self.panther.x, self.panther.y - self.panther.z
        for i in range(n):
            it = Actor("cream_puff", x, GROUND + 6, z=GROUND + 6 - y, shadow=False)
            it.vx, it.vz = way * random.uniform(20, 110), random.uniform(60, 190)
            self.loose.append(it)
        self.left -= n
        self.missed += n
        self.fine = 0
        self.lean, self.swing, self.free = math.copysign(0.15, self.lean), 0, 0.7
        self.wild = max(0.55, self.wild - 0.12)            # whoever just lost some gets a moment that's easier
        if n:
            self.sound("plop")
            self.bad(self.panther, "-%d" % n)

    def chase(self, dt):
        """Whoever is too slow gets company."""
        if self.rider is None:
            if self.v >= 118 or not self.slow_down:        # when she tells him to go slow nobody comes for that
                self.gap = clamp(self.gap + (self.v - 118) * dt * (1 if self.v < 118 else 0.6), 0, 330)
            if self.gap <= 0 and self.left > 0:
                self.rider = Actor("goat_chew", 0, 0, shadow=False, clicks=True)
                self.eats = 2 + self.lost_rounds
                self.sound("cow_bell")
                self.run(self.calls_honk())
        else:
            self.eats -= dt
            if self.eats <= 0 and self.left > 0:
                self.eats = 1.5
                self.left -= 1
                self.sound("leaves")

    def learns(self, dt):
        """The first two tips wait for him, and he only has to drive under them."""
        if self.gas or self.clock:
            self.tries += dt
            if self.tries < 25:
                self.clock = 100                           # the clock stands until he can do it, or until he's gone
        if not self.pull:
            self.v += (150 - self.v) * dt * 2
            self.lean -= self.lean * dt * 3
        elif self.gas == self.pull:
            self.done += dt
            self.v = clamp(self.v + 150 * dt * self.pull, 0, 170)
            self.lean += (-0.1 * self.pull - self.lean) * dt * 3
        else:
            self.v = max(0 if self.pull > 0 else 110, self.v - 20 * dt)
            self.lean += (0.55 * self.pull - self.lean) * dt * 1.6
        self.wx += self.v * dt
        self.build()
        self.show()

    # ---- where everything is

    def show(self):
        dt = self.dt or 1 / 60
        self.here += (214 + clamp((self.v - 150) * 0.16, -24, 26) - self.here) * dt * 2
        self.darkness += (self.dims - self.darkness) * min(1, dt * 2.6)
        back, front = self.high(self.wx + BACK, self.lane), self.high(self.wx + FRONT, self.lane)
        high = (back + front) / 2
        self.cy += (high - self.cy) * min(1, dt * 3)
        self.behind(self.wx)
        self.pieces()
        self.move_things(dt)
        self.tilt = -math.degrees(math.atan2(front - back, FRONT - BACK))
        self.stand(self.sx(self.wx), self.sy(high))
        self.reads()

    def move_things(self, dt):
        left, up = self.here - self.wx, GROUND + self.cy
        for t in list(self.things):
            if t.kind == "snow":
                self.snow_flies(t, dt)
            x, long = t.wx + left, t.long
            if x > 760 + long / 2:
                continue                                   # nobody sees it yet
            if x < -150 - long / 2 or t.melted:
                t.remove()
                self.things.remove(t)
                continue
            y = up - t.high
            t.x, t.y = x, t.order or y + t.deep
            t.z = t.y - y
            if t.kind == "lantern":
                t.shines = 80 + 5 * math.sin(self.time * 9 + t.flickers * 2.1) + 4 * math.sin(self.time * 23 + t.flickers)
            elif t.kind == "smoke" and self.time > t.next:
                t.next = self.time + 0.28
                it = self.put("puff-big", t.wx - 22, t.high + 122, kind="snow", layer="floor", order=118, big=True, turns=0, tint="#cfd3e0", scale=0.7)
                it.vx, it.vz = random.uniform(6, 26), 66

    def snow_flies(self, t, dt):
        """A big lump turns into powder, and a small one just flies."""
        age = self.time - t.born
        t.wx, t.high, t.vz = t.wx + t.vx * dt, t.high + t.vz * dt, t.vz - (150 if t.big else 520) * dt
        t.angle += t.turns * dt
        if t.big:
            t.scale, t.alpha = 0.9 + age * 1.5, clamp(1.35 - age * 1.5, 0, 1)
        t.melted = age > 0.9

    def behind(self, wx):
        """The far mountains hardly move, the firs move more, and the ones close to us fly by."""
        for n, layer in enumerate(self.far):
            for one in layer:
                if one.alpha:
                    one.x = 368 - min(96, (wx - self.zone_from) * one.much) if n == 2 else round(320 + (one.off - wx * one.much) % 1376 - 688)
        first = self.far[1][0]
        self.water.alpha = first.alpha
        if first.alpha:
            self.water.x, self.water.z, self.water.picture = first.x + 71, 13 - 302, "water_%d" % (int(self.time * 9) % 4)
        look = (("#3c566e", 206), ("#6d5a86", 214), (None, 232))[self.zone]
        sink = self.air * self.air * 60
        if self.zone == 2:
            self.glitter()
        edge = self.sx(self.end)                           # no tree stands past the end of the road
        for f in self.firs:
            f.x, f.tint, f.z = (f.off - wx * f.much) % 1290 - 100, look[0], f.y - look[1] - f.low - 14 - sink
            f.alpha = clamp((edge - f.x) / 50, 0, 1)
        lo, hi = self.sx(self.hall[0]), self.sx(self.hall[1])
        for f in self.close:
            f.x, f.z = (f.off - wx * f.much) % 2260 - 200, -sink - 34
            f.alpha = clamp(max(lo - f.x, f.x - hi) / 60, 0, 1)        # nothing grows in the mountain
        for f in self.fog:
            f.alpha = 1 if self.zone == 0 else 0
            f.x, f.z = (f.off - wx * 0.62 - self.time * 9) % 1376 - 344, f.y - 214 - 3 * math.sin(self.time * 0.9 + f.off)

    def glitter(self):
        """Where the road is all ice it sparkles."""
        if random.random() < 0.12:
            for p in self.road:
                if p.slick and -40 < self.sx(p.x) < 640:
                    self.burst("stars", (self.sx(p.x + random.randint(6, 122)), self.sy(p.high) + random.randint(-8, 10)), 1)

    def pieces(self):
        for deep, some, up in ((120, self.road, 0), (80, list(self.upper.values()), 1)):
            for p in some:
                x = self.sx(p.x) + 64
                if p.kind == "gap" or p.look == "none" or not -90 < x < 740:
                    if p.who:
                        p.who.remove()
                        p.who = None
                    continue
                if not p.who:
                    p.who = Actor("%s_%s_%d" % (p.look, p.kind, p.n % 5), x, deep, layer="floor", shadow=False)
                p.who.x, p.who.z = x, deep - (self.sy(p.high) + 116)

    def stand(self, x, y, tower=True):
        """The truck with everything on it."""
        t = self.truck
        t.x, t.y, t.angle = x, y, self.tilt
        a = math.radians(self.tilt)
        c, s = math.cos(a), math.sin(a)

        def at(off, up):
            return x + off * c + up * s, y + off * s - up * c
        for w in self.wheels:
            w.angle = (self.wx * 3.2) % 360
        self.friend.y = -46 - abs(math.sin(self.time * 7)) * min(3, self.v / 80)
        self.thor.y = -45 - abs(math.sin(self.time * 7 + 1)) * min(2, self.v / 100)
        self.thor.picture = "driver_back" if self.lean < -0.45 else "driver"
        self.tray = at(-61, 52)
        self.plate.x, self.plate.y, self.plate.angle = self.tray[0], y - 1.5, self.tilt
        self.plate.z = self.plate.y - self.tray[1]
        self.tray = at(-61, 66)
        if tower:
            self.tower(*self.tray)
        self.beam.x, by = at(104, 54)
        self.beam.y, self.beam.z, self.beam.angle = by + 18, 0, self.tilt
        self.beam.alpha = clamp(self.darkness * 1.3, 0, 1)
        for lamp in self.lights:
            lamp.x, wy = at(lamp.off, lamp.up)
            lamp.y, lamp.z = y, y - wy
        for g in self.goats:
            g.x = x - 170 - g.off * 1.6 - self.gap
            g.y = y - 4
            g.z = abs(math.sin(self.time * 9 + g.off)) * 12
        if self.rider:
            self.rider.x, wy = at(-112, 40)
            self.rider.y, self.rider.z = y - 3, y - 3 - wy
        # over his head, and in the air under the hood, because there the cake comes down from above
        for plate, off, up in ((self.tip, 76, 118), (self.horn, 162, 78)) if tower else ((self.tip, 120, 74),):
            plate.x, plate.y = at(off, up)
            plate.x = min(plate.x, 590)
        for p in list(self.loose):
            p.vz -= 520 * self.dt
            p.x += (p.vx - self.v) * self.dt
            p.z += p.vz * self.dt
            if p.z < 6 and p.vz < 0:
                p.z, p.vz, p.vx = 6, -p.vz * 0.35, p.vx * 0.6
            if p.x < -30 or p.x > 700:
                p.remove()
                self.loose.remove(p)

    def tower(self, x, y):
        """Every row stands a bit further to the side than the one under it, so it bends before it falls."""
        full, deep = 0, self.truck.y - 1
        for n, row in enumerate(self.rows):
            there = full < self.left
            if there and self.shown != self.left:
                # the top row is as long as there are cream puffs left for it
                row.picture = "cake_%d" % min(k for k in range(n, 8) if ROWS[k] <= self.left - full)
            full += ROWS[n]
            row.alpha = 1 if there else 0
            if not there:
                continue
            turn = self.lean * (7 + 5 * n) + self.swing * n * 2
            a = math.radians(turn)
            row.x, row.y, row.z, row.angle = x, deep + n * 0.01, deep + n * 0.01 - y, turn
            x += STEPS[n] * math.sin(a)
            y -= STEPS[n] * math.cos(a)
        self.panther.x, self.panther.y, self.panther.z = x, deep + 0.2, deep + 0.2 - y
        self.panther.angle = self.lean * 40
        self.shown = self.left

    # ---- the end

    def flight(self):
        """The road is over, the truck flies, and everything on it hangs in the air for a while."""
        self.clock = None
        self.put_away()
        self.horn.show()
        self.tip.show()
        for g in self.goats:
            g.alpha = 0                                    # they stay on the road
        self.score = self.left
        self.shake(4, 0.3)
        self.sound("crate")
        self.burst("dust", (self.sx(self.end + 20), self.sy(self.high(self.end - 2))), 12)
        self.slow(0.5)
        full, x, up, few = 0, self.sx(self.wx) - 61, 0, self.left <= 9
        for n, row in enumerate(self.rows):
            if full >= self.left:
                break
            many = min(ROWS[n], self.left - full)
            if few:                                        # the last few fly in small bunches, or there would only be one thing to catch
                many, one = 3 if self.left - full > 4 else 1, self.rows[0]
                row.picture, row.alpha, row.x, row.y, row.z = "cake_6" if many > 1 else "cake_7", 1, one.x, one.y, one.z + 4 * n
            full += many
            x = clamp(x + random.choice((-1, 1)) * random.uniform(54, 108), 90, 520)
            row.many, row.want, row.hang, row.turns, row.done, row.when = many, x, 112 - n * 6 + random.uniform(-10, 10), random.uniform(-40, 40), False, 2.6 + n * (1.16 + 0.1 * min(3, self.lost_rounds))
            row.sx, row.sy = row.x, row.y - row.z
            self.falling.append(row)
        self.panther.sx, self.panther.sy = self.panther.x, self.panther.y - self.panther.z
        self.mode = "air"
        self.tell("Catch the cream puffs!", "%d of 60 left" % self.score)
        yield self.until(lambda: all(r.done for r in self.falling))
        yield 0.9
        self.left = sum(r.many for r in self.held_up)
        yield from self.wedding()

    def fly(self, dt):
        self.air += dt
        t = self.air
        self.gas = self.foot()
        # right under the next ones he goes slower, so nobody shoots past them with a key
        rows = [r for r in self.falling if not r.done]
        under = rows and abs(rows[0].x - self.tray[0]) < 50
        off = rows[0].x - self.tray[0] if rows and t > 0.9 else 0
        self.tip.show("right" if off > 0 else "left", "Catch") if abs(off) > 30 else self.tip.show()
        self.quick += (self.gas * (120 if under else 280) - self.quick) * min(1, dt * 7)
        self.sky = clamp(self.sky + self.quick * dt, 120, 540)
        self.wx += 90 * dt
        self.cy += 170 * t * dt
        self.here = self.sky
        self.behind(self.wx)
        self.pieces()
        self.move_things(dt)
        lift = 46 * min(1, t / 1.2) + 6 * math.sin(t * 1.7)
        self.tilt = -10 * max(0, 1 - t / 2) + self.quick * 0.03 + 2 * math.sin(t * 1.3)
        self.stand(self.sky, GROUND - lift, tower=False)
        x, y = self.tray
        for row in self.held_up:
            row.x, row.y, row.z, row.angle = x + row.off, GROUND - 1, GROUND - 1 - y, self.tilt
            y -= STEPS[self.rows.index(row)]
        top = y
        for row in self.falling:
            if row.done:
                if row not in self.held_up and row.alpha:
                    row.z -= 330 * dt
                    row.alpha = 1 if row.y - row.z < 330 else 0
                continue
            k = clamp(t / 1.4, 0, 1)
            k = k * k * (3 - 2 * k)
            x = row.sx + (row.want - row.sx) * k
            y = row.sy + (row.hang - row.sy) * k + 4 * math.sin(t * 2 + row.want)
            row.angle = row.turns * k
            gone = t - row.when + 0.7
            if gone > 0:
                y += 300 * gone * gone + 30 * gone
                row.angle *= max(0, 1 - gone * 1.6)
            row.lit = -0.9 < gone and row is [r for r in self.falling if not r.done][0]
            row.x, row.y, row.z = x, GROUND + 2, GROUND + 2 - y
            if gone > 0 and y >= top:
                row.done, row.lit = True, False
                beside = abs(x - self.tray[0])
                if beside < 120 and (beside < 70 or row.many > 1):
                    if beside >= 70:
                        # only half of them land on the plate
                        off_it = row.many - row.many // 2
                        row.many -= off_it
                        row.picture = "cake_%d" % min(k for k in range(8) if ROWS[k] <= row.many)
                        self.score -= off_it
                        self.float("-%d  Almost!" % off_it, (x, min(y, 240)), "bad")
                    row.off = clamp((x - self.tray[0]) * 0.3, -21, 21)
                    self.held_up.append(row)
                    self.sound("puff")
                    self.truck.pop(1.02)
                    self.burst("stars", (x, y), 3)
                else:
                    self.score -= row.many
                    self.sound("whoosh")
                    self.float("-%d" % row.many, (x, min(y, 240)), "bad")
                self.tell("Catch the cream puffs!", "%d of 60 left" % self.score)
        px, py = self.panther.sx, self.panther.sy
        k = min(1, t / 1.4)
        self.panther.x, self.panther.y = px + (320 - px) * k, GROUND + 3
        up = py + (74 - py) * k + 5 * math.sin(t * 1.5)
        if self.falling and all(r.done for r in self.falling):
            self.ends = self.ends or t
            k = min(1, (t - self.ends) / 0.7)
            self.panther.x += (self.tray[0] - self.panther.x) * k
            up += (top - up) * k * k
        self.panther.z, self.panther.angle = GROUND + 3 - up, 20 * math.sin(t * 2)

    def wedding(self):
        """Everybody on top of the mountain gets one."""
        self.mode, self.shown = "there", None
        self.tip.show()
        self.tell(None)
        self.place = Actor("wedding", 320, 14, z=14 - 342, layer="floor", shadow=False, alpha=0)
        for k in range(1, 11):
            self.place.alpha = k / 10
            yield 0.04
        for t in self.things + self.firs + self.close + self.goats + [p.who for p in self.road if p.who]:
            t.remove()
        self.things, self.road, self.firs, self.close, self.goats = [], [], [], [], []
        names = shuffled(GUESTS)
        guests = [Actor(names[n % len(names)], 372 + n * 38, 262 + (n % 2) * 14, face="west", fed=0) for n in range(7)]
        pair = [Actor("goat_bride", 306, 262), Actor("goat_groom", 338, 274)]
        self.shown_left = self.left
        self.tilt = 0
        for k in range(40):
            f = 1 - (1 - k / 39) ** 2
            self.wx += 6 * (1 - f)
            self.drives_in(-140 + 306 * f)
            yield
        self.truck.thump(5)
        self.sound("bell")
        guests[2].say("Vive les mariés !", 2.4, big=True)
        self.cheer(guests + pair, 2)
        yield 1.4
        everybody = pair + guests
        n, wait = 0, min(0.16, 3.6 / max(1, self.left))
        while self.left > 0:
            who = everybody[n % len(everybody)]
            it = Actor("cream_puff", self.panther.x, 280, z=280 - (self.panther.y - self.panther.z), shadow=False)
            self.run(self.serve(it, who))
            self.left -= 1
            n += 1
            self.drives_in(166)
            yield wait
        yield 0.9
        self.cheer(everybody, 2)
        saved = n
        yield 0.6
        self.finish("Vive les mariés !", "%d of 60 cream puffs made it up the mountain." % saved, *self.learned())

    def serve(self, it, who):
        yield it.toss(who.x, who.y, 0.4, 50, 34)
        it.remove()
        who.hop(8, 0.2)
        self.fed += 1
        self.sound("puff")

    def too_late(self):
        """He stood around until everybody up there went home."""
        self.left = self.score = 0
        self.shout("late", 2)
        yield 2.2
        self.finish("Trop tard !", "That means too late. The wedding was over before the cake got there.", *self.learned())

    def _reached(self):
        """The stars are his from the start, and he loses them with the cream puffs."""
        return len([g for g in self.goals if self.score >= g]) if self.began else 0

    def _next(self):
        if not self.began:
            return "60 cream puffs"
        n = len([g for g in self.goals if self.score >= g])
        return "Keep %d for %d star%s" % (self.goals[n - 1], n, "s" if n > 1 else "") if n else "%d for 1 star" % self.goals[0]

    def learned(self):
        # small by hand, because the browser's python leaves a big Ç big
        small = (("bump", "une bosse"), ("hole", "un trou"), ("up", "ça monte"), ("down", "ça descend"), ("honk", "klaxonne"))
        know = [words for k, words in small if self.knows.get(k, 0) >= 2]
        return ["You know these now: " + ", ".join(know) + "."] if know else []

    def drives_in(self, x):
        self.stand(x, 272)

    def demo(self):
        yield 1.4
        yield self.hold("right", 1.2)
        yield 0.8
        yield self.hold("left", 0.8)
        yield 1
