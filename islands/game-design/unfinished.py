"""Year 1. Thor falls into a game that isn't finished. He stops it in the middle of a jump, changes one thing, and the color runs through the picture."""
import math

from minigame import Actor, Game, KeyPlate, Line, clamp, crowd

from hero import Hero
from kraken import Arm, Face
from legs import DOWN, UP, Ledge, Legs
from mates import Mate
from places import QUICK, Coin, Counter, Paper, Prop
from stop import Handle, Stop



class Unfinished(Game):
    """You're inside the game your class is making, and only the first rock is painted."""

    title = "The Unfinished Game"
    how = "You're inside a game that isn't finished. Stop it, change what doesn't work, and get everybody to the ship."
    controls = [("arrows", "run"), ("space", "jump"), ("e", "hold it to stop the game"),
                ("mouse", "hold it where he should go, over him he jumps")]
    arrows_by = "click"
    goals = ("Get onto the ship", "Take two friends with you", "Nobody falls at the end and 35 coins")
    scene = "one-line"
    moves = []
    sounds_like = "beach"

    def start(self):
        self.eye = self.origin = 0
        self.lift = 0
        self.t = 0
        self.props = []
        self.papers = []
        self.coins = []
        self.ledges = []
        self.wave = None
        self.misses = 0
        self.legs = Legs(66, -150)
        self.thor = Hero(self, self.legs)
        # the key he needs next, over his head
        self.tip = KeyPlate(None, "", self.thor)
        self.still = self.landings = 0
        # where his friends get another try, right after he fell
        self.again = None
        # he's on his way up to the button
        self.hops = False
        self.halt = Stop(self)
        self.halt.brakes = self.brakes
        self.safe = None
        self.free = False
        self.back = None
        self.many = Counter(self)
        self.lands = self.floor = self.top = self.flight = self.night = None
        self.wall = self.breath = self.jet = self.tried = self.pushed = self.then = self.gate_open = self.dance = self.spark = 0
        self.strength = 1
        self.slow_for = 5
        self.sign_ends = 640
        self.gets_over = self.hurry = False
        # with how much she blew him up there, 0 as soon as he's down again, and how far to the side her breath goes
        self.blew = self.lean = 0
        self.opened, self.gate_long = 0, 3.3
        self.then_did = set()
        self.arc = []
        self.spray = []
        self.tossed = self.inside = self.running = self.moved = False
        self.mates = []
        self.trail = []
        self.falling = []
        self.arm = self.head = self.heap = self.ride = self.goal_ledge = self.push_to = None
        self.follows = False
        self.kept = 120
        self.wish = 0
        self.riding = 0
        self.class_ = crowd("hall", x=92, wide=150, layer="screen")
        self.room_one(False)
        self.idle = 0
        # while it counts he's still over the picture
        self.thor.look(0)

    # ---- the rooms

    def room_one(self, ready, x0=0):
        """The sea at sunset. The second rock hangs far too far away."""
        self.origin = x0
        self.papers.append(Paper(self, "one", x0, ready))
        put = lambda *a, **k: Prop(self, *a, **k)
        put("whale", x0 + 330, 92, 20, ready, 0.9, ("swims", 13, 520, 7), film=8)
        put("fort", x0 + 238, 142, 30, ready, 0.92, ("bobs", 2.5, 0.9))
        put("oldtree", x0 + 474, 152, 31, ready, 0.92, ("bobs", 3, 0.7))
        put("clouds-back", x0 + 320, 300, 40, ready, 0.95, ("drifts", 5, 8))
        put("palm", x0 + 40, 214, 90, ready, does=("sways", 1.4, 1.1), joint="bottom")
        put("rock-a", x0 + 72, 306, 100, True)
        put("bush", x0 + 128, 212, 110, True, does=("sways", 1.6, 1.7), joint="bottom")
        self.rock_b = put("rock-b", x0 + 457, 280, 101, ready)
        put("treefern", x0 + 622, 184, 95, ready, does=("sways", 1.5, 1.3), joint="bottom")
        put("fern", x0 + 590, 182, 112, ready, does=("sways", 1.2, 1.5), joint="bottom")
        put("rock-c", x0 + 705, 286, 102, ready)
        put("clouds-front", x0 + 320, 330, 300, ready, 1.05, ("drifts", -7, 8))
        put("leaf-l", x0 + 2, 324, 310, ready, 1.15)
        self.first = Ledge(x0 - 60, 206, 216)
        self.second = Ledge(x0 + 372, 190, 170)
        self.third = Ledge(x0 + 566, 176, 282)
        self.ledges = [self.first, self.second, self.third]
        self.gap = 372 - 150

    # ---- the wave

    def color(self, x, y):
        """What he changed works, so it gets painted: the color runs through the picture from here."""
        self.wave = [0, x, y]
        self.freeze(0.09)
        self.shake(5, 0.3)
        self.burst("stars", (x - self.eye, y), 14)
        self.sound("win")
        for paper in self.papers:
            if -300 < paper.x0 - self.eye < 300:
                paper.paint()
        for one in self.props:
            if not one.ready:
                far = math.sqrt((one.wx - x) ** 2 + (one.wy - 40 - y) ** 2)
                # a row of clouds is as wide as the picture, so it waits until the gold is halfway to its ends
                one.turns = (far + 130 * ("cloud" in one.name)) / QUICK

    def spread(self, dt):
        if not self.wave:
            return
        self.wave[0] += dt
        gone = self.wave[0]
        for paper in self.papers:
            paper.step(gone)
        for one in self.props:
            if one.turns is not None and gone >= one.turns:
                one.turns = None
                one.paint()
        if gone > 1.8:
            self.wave = None

    def room_two(self, ready, x0=640):
        """Rainier over the clouds, and band's island behind them. A whale lies in the gap."""
        self.origin = x0
        self.papers.append(Paper(self, "two", x0, ready))
        put = lambda *a, **k: Prop(self, *a, **k)
        put("whale", x0 + 230, 70, 20, ready, 0.9, ("swims", 9, 520, 6), film=8)
        put("balloon", x0 + 316, 130, 30, ready, 0.92, ("bobs", 5, 0.8))
        put("clouds-back", x0 + 320, 304, 40, ready, 0.95, ("drifts", 6, 8))
        put("banana-tree", x0 + 30, 184, 95, ready, does=("sways", 1.3, 1.2), joint="bottom")
        put("bush", x0 + 150, 182, 110, ready, does=("sways", 1.6, 1.6), joint="bottom")
        self.whale = put("whale", x0 + 350, 302, 104, ready, does=("bobs", 3, 1.3, 5), film=8)
        put("rock-d", x0 + 620, 284, 102, ready)
        put("palm-2", x0 + 640, 192, 96, ready, does=("sways", 1.5, 1.2), joint="bottom")
        put("clouds-front", x0 + 320, 334, 300, ready, 1.05, ("drifts", -8, 8))
        put("leaf-r", x0 + 612, 332, 310, ready, 1.15)
        self.back = Ledge(x0 + 276, 246, 156)
        self.hole = x0 + 384
        self.ledges += [self.back, Ledge(x0 + 524, 186, 194)]
        self.ring = [Coin(self, x0 + 470 + 27 * math.cos(i * 0.785), 106 + 27 * math.sin(i * 0.785)) for i in range(8)]
        self.spray = [Actor("blow", -99, 103 - i * 0.1, shadow=False, alpha=0) for i in range(6)]

    def room_three(self, ready, x0=1280):
        """A dark ruin with one round window. The gate is shut, and the button does nothing so far."""
        self.origin = x0
        self.papers.append(Paper(self, "three", x0, ready))
        self.floor = Ledge(x0 - 14, 250, 660)
        # a little wider than the button looks, so nobody hops around it for ages
        self.top = Ledge(x0 + 122, 196, 60)
        self.ledges += [self.floor, self.top]
        Prop(self, "stone", x0 + 152, 250, 100, ready)
        self.button = Prop(self, "button", x0 + 152, 222, 101, ready)
        self.gate = Prop(self, "gate", x0 + 546, 254, 100, ready)
        self.slab = Prop(self, "slab0", x0 + 547, 250, 101, ready)
        self.crab = Prop(self, "crab", x0 + 392, 252, 240, ready, does=("bobs", 0, 1, 3), film=2)
        self.wire = Line([], "#ffa63d", 3, layer="floor")
        self.wire.y = 500

    def room_four(self, ready, x0=1920):
        """A cliff over rainier, and after that there's only sky."""
        self.origin = x0
        self.sky = Paper(self, "four", x0, ready)
        self.papers.append(self.sky)
        put = lambda *a, **k: Prop(self, *a, **k)
        put("harbor", x0 + 300, 120, 30, ready, 0.92, ("bobs", 3, 0.8))
        put("spain", x0 + 560, 196, 31, ready, 0.95, ("bobs", 4, 0.7))
        put("palm", x0 + 26, 222, 95, ready, does=("sways", 1.4, 1.1), joint="bottom")
        put("rock-e", x0 + 94, 316, 100, ready)
        put("bush", x0 + 72, 220, 110, ready, does=("sways", 1.6, 1.5), joint="bottom")
        put("clouds-front", x0 + 320, 338, 300, ready, 1.05, ("drifts", -7, 8))
        put("leaf-l", x0 + 4, 330, 310, ready, 1.15)
        self.ledges += [Ledge(x0 - 60, 214, 270)]

    def leave(self, before):
        """Takes away what's far behind him."""
        for one in list(self.props):
            if one.home[0] < before and one.wx < before + 300:
                one.remove()
                self.props.remove(one)
        for paper in list(self.papers):
            if paper.x0 + 700 < before:
                paper.remove()
                self.papers.remove(paper)
        self.ledges = [ledge for ledge in self.ledges if ledge.x + ledge.wide > before - 100]

    def clear(self):
        for one in self.props:
            one.remove()
        for paper in self.papers:
            paper.remove()
        self.props = []
        self.papers = []
        self.ledges = []

    def slide(self, x, seconds=0.45):
        """The view goes on to the next room."""
        start, gone = self.eye, 0
        while gone < seconds:
            yield
            gone += self.dt
            k = min(1, gone / seconds)
            self.eye = start + (x - start) * k * k * (3 - 2 * k)
            self.moved = True
        self.wall = x

    # ---- behind the start sign

    def demo(self):
        """He jumps, stops the game in the air, pulls the rock under his feet and lands on it."""
        legs, halt = self.legs, self.halt
        # the start sign is on the right, so his has to stay on the left of it
        self.sign_ends = 366
        yield self.until(lambda: self.free)
        self.hold("right", 9)
        yield self.until(lambda: legs.x > 146)
        self.hold("space", 0.5)
        yield self.until(lambda: halt.handle and halt.handle.needed(), 2)
        yield 0.7
        self._keys["right"] = 0
        self.hold("e", 9)
        yield 0.6
        self.hold("left", 5)
        yield self.until(lambda: self.gap < 104, 4)
        self._keys["left"] = 0
        yield 0.5
        self._keys["e"] = 0
        yield 3.6

    # ---- the story

    def play(self):
        yield from self.falls_in()
        yield from self.one()
        yield from self.two()
        yield from self.three()
        yield from self.four()
        yield from self.moon()
        yield from self.run_all()

    def falls_in(self):
        legs, thor = self.legs, self.thor
        thor.do("ball", 620)
        yield self.until(lambda: legs.on)
        thor.do("flat")
        self.shake(6, 0.3)
        self.burst("dust", (legs.x - self.eye, legs.y), 12)
        self.sound("crate")
        yield 0.35
        nut = Actor("palm-nuts", 52, 250, z=170, shadow=False)
        nut.toss(legs.x - self.eye + 14, 250, 0.42, 0, z=66)
        yield 0.42
        self.sound("stick")
        self.burst("stars", (legs.x + 10, legs.y - 34), 5)
        self.class_.say("He's in!", 1.6)
        thor.do("sit")
        nut.toss(210, 250, 0.7, 26, z=-90)
        self.free = True
        yield 0.3
        thor.do(None)

    def one(self):
        """How far. The second rock hangs too far away."""
        legs, halt = self.legs, self.halt
        self.call("Run to the right and jump.")
        for i in range(8):
            self.arc.append(Coin(self, 0, 0))
        halt.handle = Handle(self.gap, 6, 330, "x", lambda: (min(self.second.x + 85 - self.eye, self.sign_ends), self.second.y + 62), self.pull_second,
                             lambda v: "distance %d" % v, needed=self.falls, right=self.gap_that_works, sticks=self.under_him,
                             can=lambda: legs.on is not self.second and (legs.on or 6 <= self.gap_that_works() <= 330))
        self.pull_second(self.gap)
        yield self.until(lambda: legs.landed is self.second or halt.on or halt.lazy < 1)
        if legs.landed is not self.second:
            self.call("Pull the rock right under him.")
            yield self.until(lambda: legs.landed is self.second)
        self.kept = self.gap
        self.works("one")
        self.call("It works, so it gets painted.", seconds=3)
        # the next hole needs the same rock, so as soon as he's over it the line says that
        yield self.until(lambda: legs.landed is self.third or halt.handle.needed())
        if legs.landed is not self.third:
            self.call("Jump! Then pull it to the right.")
            yield self.until(lambda: legs.landed is self.third)
            self.call()
        halt.handle = None
        self.room_two(False)
        yield self.until(lambda: legs.x > 640)
        self.arc = []

    def gap_that_works(self):
        """The distance that puts the rock right under him."""
        return self.comes_to(self.second.y) - 70 - 150

    def under_him(self):
        """He comes down on the rock, and not only on its end."""
        return not self.legs.on and abs(self.gap - self.gap_that_works()) < 20

    def comes_to(self, y):
        """How far to the right he is when he's that low, or -999 if he never gets that high."""
        points, ledge, _ = self.legs.path([Ledge(-9999, y, 99999)])
        return points[-1][0] if ledge else -999

    def pull_second(self, gap):
        was = self.second.x
        self.gap = gap
        self.second.x = 150 + gap
        self.second.dx += self.second.x - was
        self.rock_b.wx = self.second.x + 85
        self.rock_b.show()
        # coins hang on the way there, one for every 28 of distance
        many = int(clamp(gap / 28, 2, 8))
        for i, coin in enumerate(self.arc):
            if coin.gone:
                continue
            k = (i + 1) / (many + 1)
            coin.wx = 156 + (gap - 6) * k
            coin.wy = 206 - 16 * k - 78 * 4 * k * (1 - k) - 20
            coin.alpha = 1 if i < many else 0
            coin.show()

    def falls(self):
        """He's in the air, there's nothing under him, and pulling on the thing would still help."""
        legs = self.legs
        return not legs.on and legs.vy > -260 and not self.lands and self.halt.handle.can()

    def two(self):
        """How strong. She blows, and he only gets lifted two inches."""
        legs, halt = self.legs, self.halt
        halt.handle = None
        yield from self.slide(640)
        self.leave(560)
        self.strength = 1
        self.blew = 0
        self.call("Too high! The whale can blow you up.")
        halt.handle = Handle(1, 1, 10, "y", lambda: (self.hole - self.eye - 30, 293), self.make_strong, lambda v: "strength %d" % v,
                             tap=1, fast=7, px=13, needed=lambda: self.tried > 0 and not 5 <= self.strength <= 7, right=lambda: 6)
        far = self.ledges[-1]
        self.run(self.here_she_is())
        yield self.until(lambda: self.tried > 0 or legs.on is far)
        said = None
        while legs.on is not far and not self.gets_over:
            # what's wrong with her right now. while he pulls on the number the line stays, or it would jump
            line = "Make the whale stronger!" if self.strength < 5 else "Now she's too strong. Make her weaker." if self.strength > 7 else "Now it should work. Land on her."
            if line != said and not halt.on:
                said = line
                self.call(line)
            yield
        # it works the moment she throws him far enough. the color begins with her and runs along under him while he flies
        self.works("two", self.hole, 246)
        self.call("Now she's strong enough!", seconds=2)
        yield self.until(lambda: legs.on is far)
        halt.handle = None
        self.room_three(False)
        yield self.until(lambda: legs.x > 1290)

    def here_she_is(self):
        """The whale is only a drawing between a lot of others, so she's lit until she's strong enough."""
        self.whale.lit = True
        yield self.until(lambda: self.whale.gone or self.whale.ready)
        self.whale.lit = False

    def make_strong(self, value):
        self.strength = int(value + 0.5)

    def blow(self, power):
        """Pfff."""
        legs = self.legs
        if legs.on:
            legs.x = self.hole
        self.lean = legs.x - self.hole
        self.blew = power
        legs.leap(150 + 72 * power)
        legs.vx = self.push_of(power)
        legs.way = 1
        legs.keeps = True
        # above 7 he only gets as far as the leaves
        self.gets_over = power <= 7 and legs.path(self.ledges)[1] is self.ledges[-1]
        self.tried += 1
        self.breath = 0
        self.sound("blow")
        self.jet = 0.55
        self.shake(1 + power / 3, 0.2)

    def over_her(self):
        """She already blew him up there with too little, and he's still close enough for her next breath."""
        legs = self.legs
        return bool(self.back and self.blew and not legs.on) and self.blew != self.strength and abs(legs.x - self.hole) < 84 and 176 < legs.y < 250

    def push_of(self, power):
        """How far to the side she blows him. A little breath only lifts him two inches."""
        return 215 * min(1, power / 5)

    def breathe(self, step):
        """He slides to the hole in her back, and she blows."""
        legs = self.legs
        if self.back and legs.on is self.back:
            # her back is soft, so he ends up at the hole no matter where he wants to go
            legs.x += clamp(self.hole - legs.x, -150 * step, 150 * step)
            legs.vx = 0
            self.breath = self.breath + step if abs(legs.x - self.hole) < 18 else 0
            if self.breath > (0.12 if self.running or self.held("space") else 0.5):
                self.blow(self.strength)
        if self.back and self.strength > 7 and legs.y < 66 and not legs.on and legs.vx > 0 and not self.running:
            # up into the leaves, and a coconut comes down with him
            legs.vx = -40
            legs.vy = 60
            self.sound("stick")
            self.burst("stars", (legs.x - self.eye, legs.y - 50), 8)
            self.float("Too strong", (legs.x - self.eye, 60), "bad")
            self.misses += 1
        self.jet = max(0, self.jet - step)
        for i, one in enumerate(self.spray):
            if one.gone:
                continue
            high = min(1, (0.55 - self.jet) * 9) * (24 + 18 * min(self.strength, 9))
            one.alpha = min(1, self.jet * 5) * (1 - i * 0.12) if self.back else 0
            one.x = self.hole - self.eye + self.lean * i / 6 + (3 if (i + int(self.t * 12)) % 2 else -3)
            one.z = one.y - 250 + high * i / 6

    THEN = ("nothing happens", "it rains bananas", "the crab dances", "the gate opens")

    def three(self):
        """When and then. The button works once its cable goes to something."""
        legs, halt = self.legs, self.halt
        yield from self.slide(1280)
        self.back = None
        self.leave(1180)
        self.then = 0
        self.call("Jump on the button.")
        self.run(self.tells_button())
        halt.handle = Handle(0, 0, 3, "x", lambda: (206, 96), self.plug, lambda v: "then %s" % self.THEN[int(v + 0.5)], tap=1, fast=4, px=60,
                             needed=lambda: self.pushed > 0 and legs.on and self.then != 3 and (self.then == 0 or self.then in self.then_did), right=lambda: 3)
        yield self.until(lambda: self.inside)
        halt.handle = None

    def tells_button(self):
        """What he has to do with it, one thing after the other. The button shines when it's time to jump on it."""
        said = "Jump on the button."
        self.button.lit = True
        while not self.opened and not self.button.gone:
            if self.pushed:
                line = "Now jump on the button again." if self.then == 3 else "Make the button open the gate."
                if line != said and not self.halt.on:
                    said = line
                    self.call(line)
            self.button.lit = not self.pushed or self.then == 3
            yield
        self.button.lit = False

    def plug(self, value):
        self.then = int(value + 0.5)

    def push(self):
        """He landed on the button."""
        self.pushed += 1
        self.sound("switch")
        self.button.picture = "button-down"
        self.after(0.35, self.button_up)
        self.burst("sparks", (152 + 1280 - self.eye, 236), 6)
        if self.then == 1:
            for i in range(12):
                self.after(0.1 * i, self.banana, 1280 + 60 + (i * 197) % 520)
            self.then_did.add(1)
        elif self.then == 2:
            self.dance = 3
            if 2 not in self.then_did:
                for i in range(5):
                    Coin(self, self.crab.wx - 48 + i * 24, 170 - 14 * (2 - abs(i - 2)))
            self.then_did.add(2)
        elif self.then == 3:
            # whoever has missed it twice gets more time from then on
            self.opened += 1
            self.hurry = True
            self.gate_open = self.gate_long = 3.3 + 0.9 * clamp(self.opened - 2, 0, 4)
            self.sound("stone")
            self.call("Run through the gate!")
            if not self.gate.ready:
                self.after(0.25, self.gate_works)

    def gate_works(self):
        self.gate.ready = True
        self.gate.picture = "gate-lit"
        self.works("three", self.gate.wx, 180)

    def button_up(self):
        if not self.button.gone:
            self.button.picture = self.button.look()

    def banana(self, x):
        if 1 not in self.then_did or self.inside:
            return
        one = Coin(self, x, -20)
        one.live = lambda dt, t: None
        one.picture = "banana"
        one.drops = 40
        self.sound("pop")

    def gate_step(self, step):
        """The slab goes up, waits and comes down again. He goes under it upright, or he slides."""
        legs, thor = self.legs, self.thor
        was = self.gate_open
        left = self.gate_open = max(0, was - step)
        if was and not left and self.hurry and not self.inside:
            self.hurry = False
            self.call("It's shut again. Jump on the button.")
        gone = self.gate_long - left
        k = clamp(gone / 0.3, 0, 1) if gone < 0.4 else clamp(left / 0.9, 0, 1)
        n = int(k * 5.99)
        self.slab.alpha = 0 if n > 5 else 1
        want = "slab%d" % min(5, n) + ("" if self.slab.ready else "-line")
        if self.slab.picture != want:
            self.slab.picture = want
        self.slab.wy = 250 - k * 78
        self.slab.show()
        room = 6 + k * 78
        x = self.gate.wx - 26
        if not self.inside and legs.on is self.floor and legs.x > x - 60:
            if room > 60:
                thor.do(None)
            elif room > 22:
                thor.do("slide")
                legs.vx = max(legs.vx, 230)
            elif legs.x > x - 14:
                legs.x = x - 14
                if legs.vx > 90:
                    self.sound("knock")
                    self.burst("smoke", (legs.x + 16 - self.eye, legs.y - 40), 5)
                legs.vx = -90
                thor.do(None)
            if legs.x > x + 8:
                self.inside, self.hurry = True, False
        # the end of the cable
        ends = ((1280 + 214, 246), (1280 + 236, 40), (self.crab.wx, 240), (self.gate.wx - 40, 130))
        a, b = (1280 + 152 + 14, 240), ends[self.then]
        bend = 14 + abs(b[0] - a[0]) * 0.05 + (3 * math.sin(self.t * 9) if not self.then else 0)
        self.wire.points = [(round(a[0] + (b[0] - a[0]) * i / 12 - self.eye), round(a[1] + (b[1] - a[1]) * i / 12 + bend * 4 * i / 12 * (1 - i / 12))) for i in range(13)]
        self.spark -= step
        if self.spark < 0:
            self.spark = 0.5
            self.burst("sparks", (b[0] - self.eye, b[1]), 3)
        if self.dance > 0:
            self.dance -= step
            self.crab.flip = int(self.dance * 5) % 2 == 0
            self.crab.wx = 1280 + 392 + 20 * math.sin(self.dance * 7)
            self.crab.wy = 252 - abs(12 * math.sin(self.dance * 14))
            if not self.crab.ready:
                self.crab.picture = "crab-%d" % (int(self.dance * 7) % 2)
            self.crab.show()

    def swallow(self):
        """Dark for a moment, and then he's somewhere else."""
        self.free = False
        self.night = 1
        self.sound("whoosh")
        yield 0.32

    def four(self):
        """How heavy. There's no way on, only up."""
        legs, halt, thor = self.legs, self.halt, self.thor
        yield from self.swallow()
        self.clear()
        self.wire.points = []
        self.floor = None
        thor.do(None)
        self.eye = self.wall = 1920
        self.room_four(False)
        for i in range(6):
            Coin(self, 1920 + 150, 150 - i * 26)
        legs.x, legs.y, legs.vx, legs.on = 1960, 214, 60, None
        self.inside = False
        self.free = True
        self.night = 0
        self.call("There's no way on. Make him lighter.")
        halt.handle = Handle(10, 1, 40, "y", lambda: (legs.x - self.eye, legs.y + 34 if legs.y < 200 else legs.y - 84), self.weigh,
                             lambda v: "gravity %d" % (v + 0.5), tap=1, fast=16, px=9, needed=lambda: legs.heavy > 0.3 and legs.on, right=lambda: 2)
        light = lambda: legs.heavy <= 0.3 and not halt.on
        while not (light() and not legs.on and not self.tossed):
            if light() and legs.on:
                self.call("Now jump!")
                yield self.until(lambda: not light() or not legs.on)
                if not light():
                    self.call("There's no way on. Make him lighter.")
            yield
        halt.handle = None
        yield from self.fly()

    def weigh(self, value):
        self.legs.heavy = value / 10

    def fly(self):
        """He just keeps rising. He steers like in water."""
        legs, thor = self.legs, self.thor
        self.free = False
        self.flight = [legs.x - self.eye, legs.y, legs.vx, -160, 40]
        self.call("Grab the coins with the arrow keys.")
        thor.do("top1")
        for i in range(30):
            Coin(self, 1920 + 320 + 140 * math.sin(i * 0.27 + 5.5), -30 - i * 34)
        for x, y, way in ((420, -330, -1), (200, -760, 1)):
            whale = Prop(self, "whale", 1920 + x, y, 120, self.sky.ready, does=("swims", 30 * way, 900, 6), film=8, flip=way < 0)
            whale.pushes = True
        # the moon he flies to. it's so far away that it comes down slowly
        Prop(self, "moon-disc", 1920 + 330, -190, 5, self.sky.ready, 0.32)
        yield self.until(lambda: self.lift > 1120)
        self.night = 1
        yield 0.3
        self.flight = None

    def flying(self, step):
        """x, y, how fast to the side, how fast up or down, and how fast the sky goes by."""
        f, legs = self.flight, self.legs
        way = self.where_to()
        f[2] += (way[0] * 230 - f[2]) * min(1, step * 3.4)
        f[3] += ((way[1] * 120 + (176 - f[1]) * 1.2) - f[3]) * min(1, step * 3)
        f[0] = clamp(f[0] + f[2] * step, 40, 600)
        f[1] = clamp(f[1] + f[3] * step, 80, 280)
        self.lift += f[4] * step
        legs.way = 1 if f[2] > -20 else -1
        legs.x, legs.y = self.eye + f[0], f[1] - self.lift
        self.thor.angle = clamp(f[2] / 9, -24, 24)
        for one in self.props:
            if getattr(one, "pushes", False) and one.wx and abs(one.wx - legs.x) < 70 and 0 < one.wy - legs.y < 70 and f[4] > 0:
                one.pushes = False
                f[4] = 330
                self.sound("blow")
                self.burst("drops", (legs.x - self.eye, f[1]), 10)
        f[4] += (190 - f[4]) * step * 1.4 if f[4] > 0 else 0

    def moon(self):
        """He made it to the moon. The only way back is down."""
        legs, halt, thor = self.legs, self.halt, self.thor
        self.clear()
        self.lift = 0
        self.eye = self.wall = self.origin = 2560
        self.papers.append(Paper(self, "moon", 2560))
        ground = Ledge(2500, 252, 900)
        self.ledges = [ground]
        thor.do(None)
        legs.x, legs.y, legs.vx, legs.vy, legs.on, legs.heavy, legs.power, legs.way = 2650, -40, 40, 70, None, 0.12, 340, 1
        self.night = 0
        self.free = True
        yield self.until(lambda: legs.on)
        legs.heavy = 0.3
        self.works("moon")
        for i in range(15):
            k = (i % 5 + 0.5) / 5
            Coin(self, 2560 + 190 + (i // 5) * 140 + 120 * k, 214 - 96 * 4 * k * (1 - k))
        had = self.many.many
        yield self.until(lambda: self.many.many - had > 12 or legs.x > 2560 + 575, 6)
        self.call("Now make him heavy again.")
        # over his head, because the others who watch stand in front of the ground
        halt.handle = Handle(2, 1, 40, "y", lambda: (legs.x - self.eye, legs.y + 34 if legs.y < 200 else legs.y - 84), self.weigh, lambda v: "gravity %d" % (v + 0.5), tap=2, fast=30, px=5,
                             needed=lambda: legs.heavy < 2.6, right=lambda: 40)
        yield self.until(lambda: legs.heavy > 2.5 and not halt.on and legs.on, 30)
        legs.heavy = max(2.6, legs.heavy)
        halt.handle = None
        yield from self.comet()

    def comet(self):
        """Straight through the moon and all the way down."""
        legs, thor = self.legs, self.thor
        self.free = False
        self.shake(9, 0.5)
        self.sound("stone")
        self.burst("smoke", (legs.x - self.eye, 252), 16)
        thor.do("stomp")
        yield 0.25
        self.burst("dust", (legs.x - self.eye, 252), 16)
        x = legs.x - self.eye
        moon = self.papers[0]
        thor.do("dive")
        self.call("Fly through the rings!")
        self.sound("whoosh")
        self.sky_back = Paper(self, "four", 2560, True)
        self.sky_back.under.y = 341
        self.lift = 900
        self.papers.append(self.sky_back)
        for ring in range(4):
            for i in range(8):
                Coin(self, 2560 + (190, 440, 250, 420)[ring] + 34 * math.cos(i * 0.785), -640 + ring * 210 + 34 * math.sin(i * 0.785))
        self.flight = [x, 120, 0, 0, -60]
        gone = 0
        self.ledges = []
        # what the moon looks like from below
        under = Actor("moon-under", 320, 343, layer="floor", shadow=False)
        self.run(self.crumbs(x))
        while gone < 0.46:
            yield
            gone += self.dt
            moon.under.z = gone * gone * 3200
            under.z = moon.under.z - 98
        self.papers.remove(moon)
        moon.remove()
        under.remove()
        self.flight[4] = -330
        yield self.until(lambda: self.lift < -40)
        self.night = 1
        yield 0.12
        self.flight = None

    def crumbs(self, x):
        """Pieces of the moon come down with him, a little slower."""
        rocks = [Actor("moon-bit-%d" % (i % 3), x + dx, 262, z=-60 - 14 * (i % 3), shadow=False, joint="middle") for i, dx in enumerate((-58, 66, 130, -122, 196, -190))]
        gone = 0
        while gone < 1.5:
            yield
            gone += self.dt
            for i, one in enumerate(rocks):
                one.z += (150 + 46 * (i * 5 % 4) + 240 * gone) * self.dt
                one.angle += (90, -140, 120, -80, 200, -170)[i] * self.dt
        for one in rocks:
            one.remove()

    def run_all(self):
        """Back where he fell in. Now it's all painted, and the others jump in. Only the kraken isn't finished."""
        legs, thor, halt = self.legs, self.thor, self.halt
        self.call()
        self.clear()
        self.lift = 0
        self.eye = self.wall = 0
        self.room_one(True)
        self.pull_second(self.kept)
        legs.x, legs.y, legs.vx, legs.vy, legs.on, legs.heavy, legs.power, legs.way = 66, -60, 0, 900, None, 1, 460, 1
        self.night = 0
        yield self.until(lambda: legs.on)
        self.shake(11, 0.6)
        self.freeze(0.12)
        self.sound("crate")
        self.burst("dust", (66, 206), 18)
        self.burst("stars", (66, 190), 16)
        thor.do("flat")
        self.sound("win")
        for one in self.props:
            self.after(0.002 * abs(one.wx - 66), self.shine, one)
        yield 0.4
        nut = Actor("palm-nuts", 52, 250, z=170, shadow=False)
        nut.toss(66, 250, 0.5, 0, z=46)
        thor.do(None)
        self.push_to = 104
        yield 0.5
        self.sound("stick")
        nut.toss(20, 250, 0.7, 26, z=-90)
        self.class_.say("Can we play too?", 1.5)
        yield 1.1
        self.push_to = None
        self.class_.remove()
        self.running = True
        for i in range(3):
            mate = Mate(self, i, 26 + 24 * i, 330)
            mate.does = "own"
            mate.legs.leap(620)
            mate.legs.vx = 10
            self.mates.append(mate)
            self.sound("whoosh")
            yield 0.16
        yield 0.5
        self.call("The kraken isn't finished yet! Run!", seconds=4)
        self.arm = Arm(150, False, 15)
        self.reach = [(6, 336), (-70, 190), (30, 330)]
        self.sound("splash_big")
        self.run(self.rise((74, 44)))
        yield 0.5
        for mate in self.mates:
            mate.does = "trail"
        self.trail = [(legs.x, legs.y, legs.on)] * 60
        self.free = True
        self.safe = self.second
        self.run(self.smash_later(self.first, "rock-a", lambda: legs.x > 330, 3.6))
        for i in range(5):
            Coin(self, 500 + i * 22, 128 - 10 * (2 - abs(i - 2)))
        # somebody pulls the second rock away while all of them are in the air
        yield self.until(lambda: not legs.on and legs.x > 130 or legs.on is self.second)
        if legs.on is not self.second:
            yield from self.yank()
        yield self.until(lambda: legs.on in (self.second, self.third))
        halt.handle = None
        self.call("Run!", seconds=3)
        self.run(self.shine(self.rock_b))
        self.room_two(True)
        self.ring += [Coin(self, 640 + 420 + 20 * i, 60 - 4 * i) for i in range(3)]
        self.safe = self.third
        self.run(self.smash_later(self.second, "rock-b", lambda: legs.x > 700, 4))
        yield self.until(lambda: legs.x > 640)
        self.call("Jump on the whale!")
        yield from self.slide(640)
        self.safe = self.back
        self.run(self.smash_later(self.third, "rock-c", lambda: legs.x > 640 + 420, 4))
        yield self.until(lambda: legs.landed is self.ledges[-1])
        self.call()
        self.room_three(True)
        self.then = 3
        self.gate.picture = "gate-lit"
        yield self.until(lambda: legs.x > 1290)
        yield from self.slide(1280)
        self.back = None
        self.leave(1180)
        self.safe = self.floor
        self.call("Jump on the button again!")
        yield self.until(lambda: self.inside)
        yield from self.crab_helps()
        yield from self.last()

    def shine(self, one):
        """A bright line round it for a moment, because it was right."""
        one.lit = True
        one.pop(1.05)
        yield 0.45
        one.lit = False

    def rise(self, tip):
        """The arm comes up out of the clouds."""
        gone = 0
        start = self.reach[2]
        while gone < 0.5 and self.arm:
            yield
            gone += self.dt * self.halt.flow
            k = min(1, gone / 0.5)
            self.reach[2] = (start[0] + (tip[0] - start[0]) * k, start[1] + (tip[1] - start[1]) * k)

    def arm_step(self, step):
        """It sways, and it always leans toward them."""
        if self.arm:
            root, pull, tip = self.reach
            s = math.sin(self.t * 3.4)
            self.arm.bend(root, (pull[0] + 14 * s, pull[1]), (tip[0] + 9 * s, tip[1] + 6 * math.sin(self.t * 5)))

    def smash_later(self, ledge, name, left, seconds):
        """When everybody is off a rock, or after a while, the arm comes down on it."""
        t = self.t
        yield self.until(lambda: left() or self.t - t > seconds)
        yield 0.45
        rocks = [p for p in self.props if p.name == name]
        if not rocks or not self.arm:
            return
        rock = rocks[0]
        x = clamp(rock.wx - self.eye, -60, 560)
        for end, long in (((x - 40, -10), 0.22), ((x + 10, ledge.y + 4), 0.13)):
            start, gone = self.reach[2], 0
            first = self.reach[0]
            while gone < long:
                yield
                gone += self.dt * self.halt.flow
                k = min(1, gone / long)
                self.reach = [(first[0] + (x - 130 - first[0]) * k, 334), (x - 150, 20), (start[0] + (end[0] - start[0]) * k, start[1] + (end[1] - start[1]) * k)]
        self.shake(7, 0.35)
        self.sound("crate")
        self.burst("dust", (x, ledge.y), 14)
        if ledge in self.ledges:
            self.ledges.remove(ledge)
        if self.safe is ledge and self.goal_ledge:
            self.safe = self.goal_ledge
        for one in self.props:
            if one is rock or one.order < 120 and abs(one.wx - rock.wx) < 90 and one.name in ("palm", "bush", "fern", "treefern", "banana-tree"):
                one.does = None
                self.falling.append([one, 40, 0])
        yield 0.25
        self.run(self.rise((clamp(x + 20, 70, 300), 46)))

    def yank(self):
        """An arm out of the clouds pulls the rock away, and he has to get it back under all of them."""
        legs, halt = self.legs, self.halt
        self.call("Pull the rock back!")
        self.sound("rope")
        hand = Arm(140, False, 9)
        start, gone = self.gap, 0
        far = 300
        while gone < 0.3:
            yield
            gone += self.dt
            k = min(1, gone / 0.3)
            self.pull_second(start + (far - start) * k)
            x = self.second.x - self.eye
            hand.bend((x + 250, 340), (x + 230, 230), (x + 150, 214))
        halt.handle = Handle(self.gap, 6, 330, "x", lambda: (min(self.second.x + 85 - self.eye, self.sign_ends), self.second.y + 62), self.pull_second,
                             lambda v: "distance %d" % v, needed=self.falls, right=self.gap_that_works, sticks=self.under_him, can=lambda: legs.on is not self.second and (legs.on or 6 <= self.gap_that_works() <= 330))
        self.run(self.lets_go(hand))

    def lets_go(self, hand):
        gone = 0
        root, pull, tip = hand.at
        while gone < 0.6:
            yield
            gone += self.dt
            down = gone * gone * 700
            hand.bend(root, (pull[0], pull[1] + down), (tip[0] + 30 * gone, tip[1] + down))
        hand.remove()

    def crab_helps(self):
        """The slab comes down in front of the last one, and the crab jumps on the button."""
        legs, thor = self.legs, self.thor
        self.free = False
        thor.alpha = 0
        for mate in self.mates[:2]:
            mate.does = "enters"
        last = self.mates[2]
        last.does = "enters"
        gone = 0
        self.gate_open = min(self.gate_open, 0.9)
        while gone < 0.9:
            yield
            gone += self.dt
            for mate in self.mates:
                stop = self.gate.wx - 66 if mate is last else 9999
                if mate.legs.x < min(stop, self.gate.wx):
                    mate.legs.x += 215 * self.dt
                elif mate is not last:
                    mate.body.alpha = 0
                mate.legs.y = 250
        last.hop = 1.4
        self.crab.does = None
        self.crab.film = 0
        start = self.crab.wx
        for a, b, high, long in ((start, 1280 + 200, 40, 0.26), (1280 + 200, 1280 + 152, 60, 0.3)):
            gone = 0
            while gone < long:
                yield
                gone += self.dt
                k = min(1, gone / long)
                self.crab.wx = a + (b - a) * k
                self.crab.wy = (252 if b > 1440 else 252 - 56 * k) - high * 4 * k * (1 - k)
                self.crab.show()
        self.push()
        self.float("click", (self.crab.wx - self.eye, 160), "good")
        yield 0.3
        gone = 0
        while gone < 0.5:
            yield
            gone += self.dt
            last.legs.x += 215 * self.dt
            if last.legs.x > self.gate.wx - 4:
                last.body.alpha = 0

    # ---- the end: build it while you run

    def last(self):
        """Night, stars, and the level ends here. Rocks out of the dark, and then a whole ship."""
        legs, thor, halt = self.legs, self.thor, self.halt
        yield from self.swallow()
        self.clear()
        self.wire.points = []
        self.floor = None
        self.inside = False
        x0 = self.eye = self.wall = self.origin = 4000
        sky = Paper(self, "four", x0, True)
        sky.still = 716
        self.papers.append(sky)
        put = lambda *a, **k: Prop(self, *a, **k)
        put("moon-disc", x0 + 452, 188, 5, True, 0.1)
        put("whale", x0 + 520, 110, 20, True, 0.25, ("swims", 14, 900, 6), film=8)
        put("oldtree", x0 + 330, 180, 30, True, 0.3, ("bobs", 4, 0.7), tint="#8d8fd6")
        put("harbor", x0 + 760, 150, 30, True, 0.34, ("bobs", 4, 0.8))
        put("clouds-back", x0 + 320, 322, 40, True, 0, ("drifts", -26, 700), tint="#8388cf")
        put("clouds-back", x0 + 1020, 322, 40, True, 0, ("drifts", -26, 700), tint="#8388cf")
        put("clouds-front", x0 + 320, 360, 270, True, 0, ("drifts", -44, 704), tint="#a9a6f0")
        put("clouds-front", x0 + 1024, 360, 270, True, 0, ("drifts", -44, 704), tint="#a9a6f0")
        put("rock-e", x0 + 94, 316, 100, True, tint="#a3a6e6")
        put("palm", x0 + 24, 222, 95, True, does=("sways", 1.4, 1.1), joint="bottom", tint="#a3a6e6")
        self.ride = put("whale", x0 - 200, 344, 280, True, does=("rides", 0, 0, 6), film=8)
        cliff = Ledge(x0 - 60, 214, 270)
        self.ledges = [cliff]
        self.safe = self.goal_ledge = cliff
        legs.x, legs.y, legs.vx, legs.on, legs.heavy = x0 + 110, 214, 0, cliff, 1
        thor.alpha = 1
        for i, mate in enumerate(self.mates):
            mate.does = "own"
            mate.body.alpha = 1
            # nothing may be left of his jump at the start of the run, or it throws him off the cliff here
            mate.legs.x, mate.legs.y, mate.legs.vx, mate.legs.vy, mate.legs.on = x0 + 82 - 25 * i, 214, 0, 0, cliff
        self.follows = self.goal_first = True
        self.fell = False
        self.night = 0
        self.arm.remove()
        self.arm = Arm(150, False, 15)
        self.reach = [(-10, 336), (-80, 160), (50, 60)]
        self.free = True
        self.halt.line = "Jump! Then pull the rock to them."
        self.call(self.halt.line)
        self.run(self.smash_later(cliff, "rock-e", lambda: legs.x > x0 + 330, 7))
        # one: it hangs too far away
        yield from self.catch("rock-f", 132, Ledge(x0 + 210 + 300, 206, 132), "x", 300, 40, 420, "distance %d", 5, 210 + x0)
        # two: it hangs too high
        one = self.goal_ledge
        edge = one.x + one.wide
        self.run(self.smash_later(one, "rock-f", lambda: legs.x > edge + 80, 7))
        yield from self.catch("rock-g", 112, Ledge(edge + 98, 76, 112), "y", 234, 60, 250, "height %d", 3.5, edge)
        two = self.goal_ledge
        edge = two.x + two.wide
        self.run(self.smash_later(two, "rock-g", lambda: legs.x > edge + 80, 7))
        self.halt.line = "Jump! Then pull the ship to them." if not self.halt.told else None
        self.call("Jump! Then pull the ship to them.")
        yield from self.catch("ship", 126, Ledge(edge + 900, 212, 126), "x", 900, 40, 960, "distance %d", 3.4, edge, 600)
        yield from self.on_board()

    def catch(self, name, wide, ledge, axis, value, low, high, text, limit, edge, fast=240):
        """The next thing to stand on. It isn't where it should be, and all four are about to jump."""
        legs, halt = self.legs, self.halt
        ship = name == "ship"
        rock = Prop(self, name, ledge.x + wide / 2, ledge.y + (36 if ship else 80), 105 if ship else 102, True, tint=None if ship else "#a3a6e6")
        self.goal_ledge = ledge
        self.ledges.append(ledge)

        def put(v):
            if axis == "x":
                ledge.dx += edge + v - ledge.x
                ledge.x = edge + v
            else:
                ledge.y = 310 - v
            rock.wx = ledge.x + wide / 2
            rock.wy = ledge.y + (36 if ship else 80)
            rock.show()

        def right():
            if axis == "y":
                return 118
            return 205 * 0.74 - wide / 2 - 8
        # the first rock stops as soon as it's right, and the others only for somebody who needs that
        help = self.goal_first or self.lost_rounds > 0 or any(mate.does == "whale" for mate in self.mates)
        self.goal_first = False
        halt.limit = limit + self.lost_rounds
        halt.handle = Handle(value, low, high, axis, lambda: (clamp(rock.wx - self.eye, 90, 550), min(rock.wy + 14, 288) if axis == "x" else rock.wy + 24), put, lambda v: text % v, fast=fast,
                             tap=6 if ship else 4, needed=lambda: not legs.on and legs.vy > -300 and not self.everybody(), right=right, can=lambda: not legs.on and (axis == "y" and legs.vy < 200 or axis == "x" and self.comes_to(ledge.y) > -900),
                             sticks=lambda: help and not legs.on and self.everybody())
        yield self.until(lambda: legs.landed is ledge)
        if ship:
            self.free = False
            self.push_to = ledge.x + 92
            # whoever only just gets the end of the deck stays on it
            legs.vx, legs.x = 0, clamp(legs.x, ledge.x + 14, ledge.x + wide - 14)
        self.safe = ledge
        halt.handle = None
        self.run(self.shine(rock))
        self.sound("right")
        # the next one is there before he can run over the edge
        yield 0.12

    def everybody(self):
        """All the dots end on something."""
        ways = [self.legs.path(self.ledges)] + [mate.way() for mate in self.mates]
        return all(way is None or way[1] is self.goal_ledge for way in ways)

    def on_board(self):
        """They're on the ship, and the kraken comes up right behind it."""
        legs, halt = self.legs, self.halt
        self.free = False
        if halt.pulls > 2:
            self.earn(1)
        ship = [p for p in self.props if p.name == "ship"][0]
        t = self.t
        yield self.until(lambda: all(m.does == "whale" or m.legs.on is self.goal_ledge for m in self.mates) or self.t - t > 2.5)
        self.free = False
        self.legs.vx = 0
        self.riding = len([m for m in self.mates if m.does == "own"])
        if halt.pulls > 2 and self.riding >= 2:
            self.earn(2)
            if self.riding == 3 and not self.fell and self.many.many >= 35:
                self.earn(3)
        self.arm.remove()
        self.arm = None
        self.follows = False
        start, gone = self.eye, 0
        end = ship.wx - 452
        self.sound("splash_big")
        self.shake(5, 0.8)
        self.head = Face(176, 420, 60)
        self.hands = [Arm(56, False, 17), Arm(57, False, 17)]
        # he comes up out of a heap of clouds, and it's always in front of his chin
        self.heap = Actor("night-heap", 176, 70, shadow=False)
        while gone < 1.1:
            yield
            gone += self.dt
            k = min(1, gone / 1.1)
            self.eye = start + (end - start) * k * k * (3 - 2 * k)
            self.moved = True
            self.head.put(176, 420 - 156 * k)
            self.heap.z = 70 - 315 - 70 * max(0, 1 - 2.2 * k)
            self.moods(1.3 - 1.3 * k)
            if k < 1 and int(gone * 9) != int((gone - self.dt) * 9):
                self.burst("smoke", (176 + (-96, 88, -50, 60, 0)[int(gone * 9) % 5], 262), 5)
        self.call("What does the kraken want? You pick.")
        self.wish = 0
        halt.limit = None
        halt.handle = Handle(0, 0, 2, "x", lambda: (190, 288), self.wishes, lambda v: ("wants to catch you", "wants to wave", "wants to dance")[int(v + 0.5)], tap=1, fast=4, px=60,
                             needed=lambda: self.wish == 0, right=lambda: 1)
        t = self.time
        yield self.until(lambda: self.wish and not halt.on or self.time - t > 11)
        self.wish = self.wish or 1
        halt.handle = None
        self.call()
        self.shake(5, 0.4)
        self.freeze(0.1)
        self.sound("win")
        self.head.paint()
        for i in range(17):
            for hand in self.hands:
                self.after(0.04 * i, hand.paint, i)
        self.burst("stars", (176, 200), 16)
        yield 0.7
        self.cheer([m.body for m in self.mates], 3)
        for mate in self.mates:
            mate.hop = 3.2
        self.thor.do("win")
        self.sound("ship_horn")
        yield 1.7
        self.mates[1].body.say("Can we go again?", 2)
        yield 1.5
        # the view goes closer now, and the card says how many coins he has
        self.many.coin.alpha = self.many.text.alpha = 0
        self.finish("The game is finished!", "%d coins" % self.many.many, ("Everybody is on the ship, but somebody fell on the way." if self.riding == 3 and self.fell else "Everybody is on the ship." if self.riding == 3 else "%d of your friends are on the ship." % self.riding if self.riding != 1 else "One of your friends is on the ship."))

    def wishes(self, value):
        self.wish = int(value + 0.5)

    def moods(self, down=0):
        """What he does with his arms: he reaches for them, waves, or dances."""
        t, drop = self.t, down * 260
        s, c = math.sin(t * 5), math.cos(t * 5)
        if self.wish == 1 and self.head.ready:
            tips = ((60 + 34 * s, 40), (330 + 40 * s, 24))
            pulls = ((-10, 150), (350, 160))
        elif self.wish == 2 and self.head.ready:
            tips = ((90 + 50 * c, 60 + 34 * s), (300 + 50 * c, 60 - 34 * s))
            pulls = ((-30 + 40 * s, 170), (360 + 40 * s, 150))
        else:
            tips = ((80, 26 + 8 * s), (452 + 12 * s, 96 + 10 * c))
            pulls = ((-20, 120), (330, -10))
        for hand, root, pull, tip in zip(self.hands, ((60, 330), (296, 330)), pulls, tips):
            hand.bend((root[0], root[1] + drop), (pull[0], pull[1] + drop), (tip[0], tip[1] + drop))

    def works(self, name, x=None, y=None):
        """What he changed works."""
        self.misses = 0
        self.color(self.legs.x if x is None else x, self.legs.y if y is None else y)

    # ---- every step

    def can_stop(self):
        """Nobody can stop the game while a cloud throws him back, or when it wouldn't help him any more."""
        return (self.free or self.head is not None) and not self.tossed and self.halt.handle.can()

    def told(self):
        legs, h = self.legs, self.halt.handle
        return "wall %d x %d y %d v %d %d %s%s miss %d coins %d pulls %d handle %s flow %.2f" % (
            self.wall, legs.x - self.eye, legs.y, legs.vx, legs.vy, "ON " if legs.on else "air ", self.thor.act or "", self.misses, self.many.many, self.halt.pulls,
            h and "%.1f>%.1f%s" % (h.value, h.right(), "!" if self.halt.on else ""), self.halt.flow)

    def stopped(self, on):
        legs = self.legs
        if not on and not legs.on:
            # he comes down right where the dots ended, also when he isn't holding jump any more
            legs.keeps = legs.thrown = True
        if on and legs.on and self.halt.handle.high > 50 and legs.vx < 60:
            # he looks where he's going
            legs.way = 1
            legs.vx = legs.speed

    def press(self, key):
        if self.halt.press(key):
            return
        if key == "space" and self.free:
            self.legs.ask()

    def click(self, x, y, thing):
        self.halt.click(x, y)

    def where_to(self):
        """The arrows, or where the mouse is held, for when he flies."""
        if self.arrows != (0, 0) or not (self.mouse_down and self.mouse):
            return self.arrows
        dx, dy = self.mouse[0] - self.flight[0], self.mouse[1] - self.flight[1] + 34
        return (clamp(dx / 40, -1, 1), clamp(dy / 40, -1, 1))

    def where(self):
        """Which way he wants to go: the arrows, or to where the mouse is held."""
        if self.push_to is not None:
            return (self.push_to > self.legs.x + 6) - (self.push_to < self.legs.x - 6)
        if not self.free or self.tossed:
            return 0
        if self.arrows[0]:
            return self.arrows[0] if not self.halt.on and not self.halt.late else 0
        if self.mouse_down and self.mouse and not self.halt.mouse:
            far = self.mouse[0] - (self.legs.x - self.eye)
            if self.mouse[1] < self.legs.y - 74 and self.legs.on and abs(far) < 280:
                self.legs.ask()
            return (far > 12) - (far < -12)
        return 0

    def update(self, dt):
        legs, halt = self.legs, self.halt
        if halt.handle and self.misses > 3 and halt.handle.needed() and not halt.on:
            self.comes_by_itself(dt)
        stood = halt.on
        halt.step(dt)
        if stood and not halt.on and self.over_her():
            # he made her stronger while he was still in the air, so she blows again right away
            self.blow(self.strength)
        step = dt * halt.flow
        self.t += step
        self.lands = None
        self.many.make_room([mate.body for mate in self.mates if mate.does != "trail"], dt)
        way = None
        if not legs.on and self.free and not self.tossed:
            way = legs.path(self.ledges)
            self.lands = way[1]
        if halt.on and self.back and not self.running and (not self.blew or self.over_her()):
            # how high she would throw him with that number, and it's only right when he gets to the other side
            points, ledge, seconds = self.throw()
            way = (points, None if ledge is self.back or ledge is self.third else ledge)
        elif halt.on and legs.on:
            way = self.jump_from(legs)
        ways = [way[:2]] if way and (halt.on or halt.lazy < 1) else []
        if ways and self.goal_ledge and not self.head:
            ways += [w and w[:2] for w in (mate.way() for mate in self.mates)]
        # from the world into the picture
        halt.show([w and ([(x - self.eye, y + self.lift) for x, y in w[0]], w[1]) for w in ways])
        lazy = halt.handle and self.falls_now() and self.slow_for > 0
        self.slow_for = 5 if legs.on else self.slow_for - dt if lazy else self.slow_for
        if lazy:
            # he has five seconds, no matter how late he jumped and which key he lets go of
            if halt.lazy < 1:
                legs.keeps = legs.thrown = True
            halt.lazy = clamp((self.helps_for() - 0.04) / max(0.1, self.slow_for), 0.001, 0.04 if self.misses < 2 else 0.02)
        else:
            halt.lazy = 1
        spot = halt.handle.spot() if halt.handle else None
        halt.light([(legs.x - self.eye, legs.y - 34 + self.lift, 74), spot and (spot[0], spot[1] - 40, 104),
                    (way[0][-1][0] - self.eye, way[0][-1][1], 46) if way else None])
        if step:
            if self.flight:
                self.flying(step)
                self.thor.look(step)
            else:
                self.walk(step)
            if self.back:
                self.breathe(step)
            if self.floor:
                self.gate_step(step)
            self.grab(step)
            self.trail.append((legs.x, legs.y, legs.on))
            if len(self.trail) > 120:
                self.trail = self.trail[-60:]
            for mate in self.mates:
                mate.step(step)
                if self.again and mate.does == "whale" and mate.missed is self.goal_ledge:
                    mate.comes_back(self.again)
            self.arm_step(step)
            self.drop_rocks(step)
            if self.follows:
                want = max(self.eye, legs.x - 236)
                self.eye += (want - self.eye) * min(1, step * 6)
                self.wall = self.eye - 30
                self.moved = True
            if self.ride:
                self.ride.wx += (self.eye + 250 + (110 if self.head else 0) - self.ride.wx) * min(1, step * 2.4)
                self.ride.wy = 346 + 5 * math.sin(self.t * 2)
                self.ride.picture = "whale-%d" % (int(self.t * 7) % 8)
                self.ride.show()
        if self.head and self.hands:
            self.head.look(legs.x - self.eye, legs.y - 30, dt)
            if halt.flow > 0.5:
                self.moods()
            self.head.put(self.head.x, self.head.y)
            if self.head.y < 266:
                self.heap.z = 70 - 315 - 2 * math.sin(self.t * 1.3)
        for ledge in self.ledges:
            ledge.dx = 0
        for one in self.props:
            if one.ready and (one.does or one.film):
                one.live(step, self.t)
            if one.does or self.moved or self.flight:
                one.show()
        if self.moved or self.flight or self.papers:
            for paper in self.papers:
                paper.show()
        self.moved = False
        self.spread(dt)
        if self.night is not None:
            # dark for a moment, when he goes from one place to the next
            if self.darkness != self.night:
                self.darkness = self.night
            if self.night == 0:
                self.night = None
        self.hints(dt)
        # whoever plays has all the time he needs, and only when nobody touches anything it ends by itself
        self.idle = 0 if self.holding or self.mouse_down or self.arrows != (0, 0) else self.idle + dt
        if (self.idle > 45 or self.time > 420) and not self.over:
            self.finish("Time!")

    def falls_now(self):
        """He's in the air and has to change something before he can land."""
        return not self.legs.on and self.free and not self.tossed and self.halt.handle.needed() and self.halt.handle.can() and (self.halt.handle.axis == "x" or self.goal_ledge)

    def helps_for(self):
        """In how many seconds he's so low that pulling on it wouldn't help him any more."""
        legs = self.legs
        if self.halt.handle.axis == "y":
            return max(0, -legs.vy) / UP + (200 - max(0, legs.vy)) / DOWN
        return legs.path([Ledge(-9999, (self.goal_ledge or self.second).y, 99999)])[2]

    def brakes(self):
        """How fast it may still go when he holds E, so that it stands still while pulling on it helps him."""
        if self.legs.on or self.halt.handle.high < 50:
            return 1
        return clamp((self.helps_for() - 0.005) * 17, 0, 1)

    def throw(self):
        """Where she would throw him to."""
        legs = self.legs
        ghost = Legs(legs.x, legs.y) if self.over_her() else Legs(self.hole, 246)
        ghost.vx = self.push_of(self.strength)
        ghost.leap(150 + 72 * self.strength)
        points, ledge, seconds = ghost.path(self.ledges)
        if self.strength > 7:
            # too strong, so he only gets as far as the leaves
            stuck = next((i for i, (x, y) in enumerate(points) if y < 66), None)
            if stuck is not None:
                return points[:stuck + 1], None, seconds
        return points, ledge, seconds

    def jump_from(self, legs):
        """Where he would come down if he jumped right now."""
        ghost = Legs(legs.x, legs.y, legs.speed, legs.power)
        ghost.heavy = legs.heavy
        ghost.vx = legs.way * 90
        ghost.leap(legs.power)
        points, ledge, seconds = ghost.path(self.ledges, 26)
        return [p for p in points if p[1] > -40] or points[:1], ledge

    def comes_by_itself(self, dt):
        """After four misses the thing goes to the right spot without him, and that doesn't count as his."""
        h = self.halt.handle
        far = h.right() - h.value
        h.value += clamp(far, -h.fast * dt, h.fast * dt)
        h.put(h.value)

    def walk(self, step):
        legs, thor = self.legs, self.thor
        up = self.held("space") or self.mouse_down
        was = legs.on
        if self.back and was is self.back and not self.running:
            # he can't jump away from her, she has to blow him over
            up = False
        # he stays up on the button until it opens the gate, or until something falls down that he wants to get
        stays = self.hops or was is self.top and was and not self.gate_open and self.then in (0, 3)
        took = legs.step(step, 0 if stays else self.where(), up, self.ledges)
        if self.floor and not self.inside:
            self.at_the_stone(was, took)
        if was and not legs.on and not took and self.misses > 1 and self.free and not self.tossed:
            # he ran over the edge without a jump again and again, so his legs do it for him
            legs.leap()
            legs.thrown = took = True
        if took:
            self.again = None
            self.sound("whoosh")
            self.burst("dust", (legs.x - self.eye, legs.y), 5)
        if legs.landed and self.halt.on:
            # he came down before the game stood still
            self.halt.tired = "landed"
        elif self.halt.tired == "landed" and not legs.on:
            # whoever just keeps holding the key stops it the next time he's in the air
            self.halt.tired = False
        if legs.landed:
            self.blew = 0
            if legs.hit > 260:
                thor.landed()
                self.burst("dust", (legs.x - self.eye, legs.y), 7)
            if self.tossed:
                self.tossed = False
                legs.heavy = self.was_heavy
                thor.do(None)
            if legs.landed is self.top:
                self.push()
            if legs.landed is not self.back and not self.running:
                self.safe = legs.landed
        if self.free:
            low = self.wall + 16
            if legs.x < low:
                legs.x, legs.vx = low, max(0, legs.vx)
            # the moon ends where the picture ends, and in the room with the whale he has to get out on the right
            far = self.wall + (600 if self.wall == 2560 else 700)
            cliff = self.wall == 1920 and legs.heavy > 0.3 and self.ledges
            if cliff:
                # as long as he's heavy there's nowhere to go, so he stops at the edge
                far = self.ledges[-1].x + self.ledges[-1].wide - 12
            if (cliff or self.wall in (640, 2560) and not self.running) and legs.x > far:
                legs.x, legs.vx = far, min(0, legs.vx)
        if legs.y > 322 and self.free and not legs.on and (not self.tossed or legs.vy > 0):
            self.bounced()
        thor.look(step)

    def at_the_stone(self, was, took):
        """The stone with the button is in his way, so nobody runs past it, and one jump from close by always gets him up there."""
        legs, top = self.legs, self.top
        far = top.x + top.wide / 2 - legs.x
        if legs.landed:
            self.hops = False
        if self.gate_open:
            return
        if took and abs(far) < 110 and (was is top or legs.vx * far >= 0):
            self.hops = legs.keeps = legs.thrown = True
        if self.hops:
            legs.vx = clamp(far * 7, -205, 205)
        elif legs.on is self.floor and abs(far) < top.wide / 2 + 14:
            legs.x = top.x + top.wide / 2 - (top.wide / 2 + 14) * (1 if far > 0 else -1)
            legs.vx = 0

    def hints(self, dt):
        """The key he needs next, over his head. It goes away once he can do it, and comes back when he stands still or falls."""
        legs, halt, tip = self.legs, self.halt, self.tip
        if legs.landed:
            self.landings += 1
        self.still = self.still + dt if legs.on and abs(legs.vx) < 30 else 0
        h = halt.handle
        # on the left his sign hangs next to the coins and not on top of them
        x = legs.x - self.eye
        tip.aside = (120 - x if x < 120 and 140 < legs.y < 230 else 0), 0
        if not (self.free and legs.on) or halt.on or self.head or self.flight or self.push_to is not None or h and h.needed() or legs.on is self.back:
            return tip.show()
        learns = self.landings < 4 or self.misses > 0 or self.still > 2.5
        if self.floor and not self.inside:
            far = self.top.x + self.top.wide / 2 - legs.x
            if self.gate_open:
                return tip.show("right", "Run")
            if abs(far) < 110:
                return tip.show("space", "Jump")
            return tip.show("right" if far > 0 else "left", "Run")
        if self.wall == 1920 and legs.heavy <= 0.3:
            return tip.show("space", "Jump")
        left = legs.on.x + legs.on.wide - legs.x
        if (learns or self.goal_ledge) and left < (170 if legs.vx > 60 else 70):
            return tip.show("space", "Jump", now=left < 70)
        if (learns or self.goal_ledge) and self.wall not in (1920, 2560):
            return tip.show("right", "Run")
        tip.show()

    helped = 0

    def bounced(self):
        """He fell into a cloud, and it throws him back onto the last thing he stood on."""
        legs, back = self.legs, self.safe
        self.misses += 1
        self.blew = 0
        if not self.tossed:
            self.was_heavy, legs.heavy = legs.heavy, 1
        self.tossed = True
        self.sound("whoosh")
        self.burst("smoke", (legs.x - self.eye, 296), 9)
        legs.y = 322
        # far enough from the edge that he can run up again
        x = clamp(legs.x, back.x + 40, back.x + max(40, back.wide - 128))
        x = clamp(x, self.wall + 40, self.wall + 600)
        if self.running and self.misses - self.helped > 2:
            # after three tries at the same spot the cloud throws him over it
            on = [l for l in self.ledges if l.x > back.x + back.wide - 10 and l.y < 290]
            if on:
                back = min(on, key=lambda l: l.x)
                x = back.x + min(50, back.wide / 2)
                self.helped = self.misses
        high = 322 - back.y + 60
        legs.leap(math.sqrt(2 * 1150 * legs.heavy * high))
        legs.vx = (x - legs.x) / (math.sqrt(2 * high / (1150 * legs.heavy)) + math.sqrt(120 / (1500 * legs.heavy)))
        legs.keeps = True
        self.thor.do("ball", 700 if legs.vx > 0 else -700)
        # all of them jumped at the same moment, so whoever fell with him gets another try too
        self.fell = True
        self.out_of_reach(3)
        self.again = back if self.goal_ledge and self.helped != self.misses else None

    def grab(self, step):
        """He gets every coin he touches."""
        legs = self.legs
        for one in list(self.props):
            if type(one) is not Coin or one.alpha == 0:
                continue
            if one.drops:
                one.drops += 420 * step
                one.wy += one.drops * step
                one.show()
                if one.wy > 262:
                    self.props.remove(one)
                    one.remove()
                    continue
            if abs(one.wx - legs.x) < 27 and -14 < legs.y - one.wy + 12 < 74 or self.friend_near(one):
                self.props.remove(one)
                one.remove()
                self.sound("paw_coin")
                self.burst("sparks", (one.wx - self.eye, one.wy + self.lift - 9), 4)
                self.many.more()

    def friend_near(self, coin):
        return any(abs(coin.wx - m.legs.x) < 24 and -8 < m.legs.y - coin.wy + 12 < 70 for m in self.mates)

    def drop_rocks(self, step):
        for row in list(self.falling):
            one = row[0]
            row[1] += 900 * step
            one.wy += row[1] * step
            one.angle += 30 * step
            one.show()
            if one.wy > 520:
                self.falling.remove(row)
                if one in self.props:
                    self.props.remove(one)
                one.remove()
