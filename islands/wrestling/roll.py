"""Year 3. Nobody can blow the whistle, so they roll all the way down the hill to Sumner, both of them in one big snowball."""
import math
import random

from minigame import Actor, Box, Game, Key, KeyPlate, Line, Words, clamp, people, pictures
from mat import Wrestler


SIZES = (88, 104, 118, 130, 150)                       # how big the ball is, and it only gets bigger
HALF = (.22, .22, .24, .25, .27)                       # so long half a turn takes with it
BOTH, CLOSE = .3, .45                                  # lying next to each other it hits them both, and turned this late it's worth double
SLOPES = (0, .2, .14, .08)                             # what the ground is painted in
WIDE = 172
LOW = "heap snowman pumpkin mailbox hay fence sled".split()
TALL = "tree sign gate post".split()
WASH = "sock sweater teal-sock red-sweater".split()

ON_THE_BUS = people("girl-braids boy-red-hair girl-red-braids boy-letterman girl-goggles boy-backpack girl-blond-curls boy-teal-hat")
people("boy-knit-hat girl-curls neighbor")
pictures("night_bus.png", 406, 132, "bus bus-front", whole=True)
pictures("snowballs.png", 176, 176, ["ball-%d" % i for i in range(5)], whole=True)
pictures("snowball_dark.png", 176, 176, ["dark-%d" % i for i in range(5)], whole=True)
pictures("snow_ground.png", 174, 240, ["ground-%d-%d" % (s, i) for s in range(4) for i in range(4)], whole=True)
pictures("snow_ramp.png", 132, 240, "ramp", whole=True)
pictures("hill_low.png", 104, 72, LOW, whole=True)
pictures("hill_tall.png", 150, 274, TALL, whole=True)
pictures("washing.png", 68, 86, WASH, whole=True)
pictures("washing_on.png", 52, 66, [w + "-on" for w in WASH], whole=True)
pictures("their_stands.png", 330, 112, "purple-half teal-half", whole=True)
pictures("their_doors.png", 170, 40, "door-1 door-2", whole=True)
pictures("thor_in.png", 62, 62, ["thor-in-%d" % i for i in range(7)], whole=True)
pictures("thor_paws.png", 62, 62, "thor_paws", whole=True)
pictures("him_arms.png", 48, 74, "him_arms", whole=True)

# One letter is half a beat. l and h lie on the ground and hang over the road, L and H are six in a row where he holds it down,
# and k is where the other one turns them. What stands behind a | is another way the same bar can go.
WOODS = {"base": 190, "size": 0, "slope": 1, "speed": 280, "tempo": 120, "low": "heap snowman heap pumpkin", "high": "tree tree sign", "bars": (
    "l...h...l...l...|l...h...h...l...", "h...l...l.l.h...|h...h.h.l...h...", "l...HLHLHL......|h...LHLHLH......", "h...l..h...l.l..|l...h..l...h.h..")}
ROAD = {"base": 205, "size": 2, "slope": 2, "speed": 340, "tempo": 140, "low": "mailbox fence snowman pumpkin", "high": "sign gate tree", "bars": (
    "l...h...l...k...|h...l...h...k...", "l...l...HLHLHL..|h...h...LHLHLH..", "..h..h..l...k...|..l..l..h...k...", "h...l..h..l.l...|l...h..l..h.h...",
    "k...l...LHLHLH..|k...h...HLHLHL..", "..l..h..l..h....|..h..l..h..l....")}
FIELDS = {"base": 246, "size": 4, "slope": 3, "speed": 400, "tempo": 160, "low": "hay pumpkin fence snowman", "high": "gate sign tree", "bars": (
    "l...h...k...h...|h...l...k...l...", "l...HLHLHL...l..|h...LHLHLH...h..", "l..h..k...l..h..|h..l..k...h..l..", "h...k...LHLHLH..|l...k...HLHLHL..",
    "..l..h..l...k...|..h..l..h...k...", "l..l..h..h..k...|h..h..l..l..k...", "l...HLHLHLHLHL..|h...LHLHLHLHLH..")}

# where the things hang on a heap of snow at the end: how far to the side, how high and how much they lean
ON_SNOW = {"carrot": (0, 54, 0), "pumpkin": (0, 60, 0), "sock-on": (20, 66, 20), "teal-sock-on": (-20, 66, -20), "sweater-on": (0, 22, 0), "red-sweater-on": (0, 22, 0)}

FIRS = (("fir_far", .3, 40, -16), ("fir_far", .3, 98, -10), ("fir_far", .3, 330, -14), ("fir_far", .3, 385, -8), ("fir_far", .3, 700, -12), ("fir_far", .3, 890, -12),
        ("fir", .55, 210, 4), ("fir", .55, 520, 2), ("fir", .55, 590, 10), ("fir", .55, 860, 4), ("fir_dark", 1.5, 300, 74), ("fir_dark", 1.5, 780, 84))


PANES = (46, 79, 112, 146, 179, 212, 245, 279)


class Ball:
    """turn() is half a turn, held keeps it turning. With soon it comes out right for the next thing in a row."""
    a = to = 0.0
    held = False
    half = .22

    def turn(self):
        if self.to - self.a < math.pi * .35:           # a press a little early counts too
            self.to += math.pi
            return True

    def step(self, dt, soon=None):
        speed = math.pi / self.half
        if self.held and self.to - self.a < .01:
            self.to += math.pi
        if soon:
            speed = clamp((self.to - self.a) / soon, .5 * speed, 2 * speed)
        self.a = min(self.to, self.a + speed * dt)

    def on_top(self):
        """True for Thor, False for the other one, None when they lie next to each other."""
        c = math.cos(self.a)
        return None if abs(c) < BOTH else c > 0


class Rider:
    """One of the two heads in the snow. on is 0 for the one who starts on top, and what hits him stays on him."""

    def __init__(self, body, joint, arms, reach, on, places, room=3):
        self.body, self.arms = Actor(body, joint=joint, shadow=False), Actor(arms, joint=joint, shadow=False)
        self.mouth = Actor(None, 0, 0, shadow=False)
        self.room = room
        self.reach, self.on, self.places, self.wears, self.shake, self.at = reach, on, places, [], 0, (0, 0)

    def put(self, game, x, y, r, a, z):
        """Upright at the top, upside down in front, and between them deep in the snow under the ball."""
        p = (a + self.on * math.pi) % (2 * math.pi) / math.pi
        turn = -10 + 135 * p if p < 1 else 125 + 225 * (p - 1)
        deep = 40 * max(0, 1 - abs(turn - 195) / 60)
        turn += self.shake * 14 * math.sin(game.time * 55) + 3 * math.sin(game.rolled * 6.3 + 2 * self.on)
        t, far = math.radians(turn), r - self.reach - deep
        for one, order in ((self.body, 190), (self.arms, 212)):
            one.x, one.y, one.z, one.angle = x + far * math.sin(t), order, order - (y - far * math.cos(t)), turn
        self.arms.alpha = 0 if 140 < turn < 262 else 1
        self.mouth.x, self.mouth.y = x + (r + 30) * math.sin(t), y - (r + 30) * math.cos(t) + (0 if p > 1 or p < .3 else -24)
        self.at = x + (r + 20) * math.sin(t), y - (r + 20) * math.cos(t)

    def says(self, game, text, seconds=1.2):
        """A bubble next to the head, also when it's upside down."""
        self.mouth.say(text, seconds)

    def wear(self, game, what):
        """It stays on him, if he has a place for it and until there are too many."""
        if what not in self.places or any(w.picture == what for w in self.wears):
            return
        x, y, angle = self.places[what]
        thing = Actor(what, shadow=False, angle=angle, joint=(52, 72) if what in LOW else "middle")
        self.body.attach(thing, x, y)
        thing.pop(1.4)
        self.wears.append(thing)
        if len(self.wears) > self.room:
            old = self.wears.pop(0)
            self.body.drop(old)
            old.remove()


class Thing:
    """Something on the hill. X is how far the ball has rolled when it gets there."""

    def __init__(self, X, what, high, row, off, high_up):
        self.X, self.what, self.high, self.row, self.off, self.up, self.pic, self.done, self.key = X, what, high, row, off, high_up, None, False, None


class UntilTheWhistle(Game):
    title = "Until the Whistle"
    how = "You two roll downhill in one big snowball. Space turns you half round, so the snow and the branches hit him, not you."
    controls = [("space", "turn around"), ("mouse", "click to turn around")]
    pointing = False                                   # he plays with the mouse
    goals = (950, 1900, 3200)
    scene = None
    sounds_like = "summit"
    school = "Sumner High School really is down the hill from us."

    # ---- what there is

    def start(self):
        # low is how high the town has come up already. at first he sees its roofs over the edge of the hill
        self.X, self.speed, self.rate, self.rolled, self.bx, self.base, self.low = 0, 0, 1, 0, 175, 190, .5
        self.ball, self.size, self.r, self.hop_z, self.air = Ball(), 0, 46, 0, None
        self.land, self.tiles, self.things, self.kicks, self.bits, self.trees = [], [], [], [], [], []
        self.pressed, self.hits, self.said, self.lead, self.busy = -9, 0, 0, 0, False
        self.seen = []
        self.wind, self.lines, self.coming = [], [], []
        # when the picture shakes something dark is behind the edge of it
        Box(320, -900, 900, 470, "#070512", layer="floor", z=-1270)
        self.far = Actor("valley", 320, 1, layer="floor", joint="bottom", shadow=False)
        self.shade = Actor("ball_shadow", 0, 0, joint="middle", alpha=0, shadow=False, tint="#0a0e20")
        self.snow = Actor("ball-0", 0, 0, alpha=0, shadow=False)
        self.dark = Actor("dark-0", 0, 0, alpha=0, shadow=False)
        self.thor = Rider("thor-in-6", (31, 62), "thor_paws", 22, 0, {
            "sock-on": (19, -50, 20), "teal-sock-on": (-19, -50, -20)}, 1)     # only a sock, so everybody sees at once who is Thor
        self.him = Rider("purple-blond", (24, 60), "him_arms", 18, 1, {
            "carrot": (0, -28, 0), "pumpkin": (0, -44, 0), "sock-on": (16, -44, 20), "teal-sock-on": (-16, -44, -20), "sweater-on": (0, 11, 0), "red-sweater-on": (0, 11, 0)})
        self.riders = (self.thor, self.him)
        # after a lost round everything comes slower, with the same room between it
        ease = self.ease = 1 + .12 * self.lost_rounds
        self.woods, self.road, self.fields = [dict(part, speed=part["speed"] / ease, tempo=part["tempo"] / ease) for part in (WOODS, ROAD, FIELDS)]
        # sure is how often he turned right, and turns is how often he turned since something hit one of them
        self.tip, self.sure, self.turns, self.down_for = KeyPlate(), 0, 0, 0
        self.spun = Words("", 0, 0, 2, "#ffe08a", plate=True, layer="air", alpha=0)      # how often they've turned in the air
        self.you = Words("You", 0, 0, 2, "#8ff0e6", plate=True, layer="air", alpha=0)
        self.whistle_ = Actor("gold-whistle", shadow=False, joint="top")
        self.thor.body.attach(self.whistle_, 26, -20)
        self.ref, self.ref_y, self.steps = Actor("referee-1", 40, 195, joint="bottom", shadow=False), None, 0
        self.deck, self.rolling, self.teach, self.waited, self.shown, self.counted, self.set = 0, True, False, 0, False, 0, []
        self.flat(WIDE * 3, 0, X=86 - WIDE * 3)
        self.flat(20000, 1)
        self.vy = self.ground(0) - self.base
        # firs in three depths: far ones are small and slow, and the black ones rush by right in front of us
        for i, (name, fast, X, up) in enumerate(FIRS):
            tree = Actor(name, 0, 0, layer="air" if fast > 1 else "floor", joint="bottom", shadow=False)
            tree.y = 420 if fast > 1 else 20 + 100 * fast
            tree.z = 120 - up
            self.trees.append([tree, X + random.randint(-20, 20), up, fast])
        self.town = Actor("valley_lights", 320, 2, layer="floor", joint="bottom", shadow=False)
        for name, layer, fast in (("snow_far", "floor", .35), ("snow_near", "air", 1.25)):
            for i in range(2):
                self.wind.append(((i, fast), Actor(name, 0, 90 if layer == "floor" else 400, layer=layer, joint="bottom", shadow=False)))
        for one in (self.snow, self.dark, self.shade, self.thor.body, self.thor.arms, self.him.body, self.him.arms):
            one.alpha = 0
        self.away = 1
        self.place()

    def flat(self, long, slope, X=None, drop=0):
        """The hill goes on like this for a while. drop is how far down it starts, and slope None is a ramp."""
        y = 0
        if X is None:
            X = self.land[-1][1]
            y = self.ground(X - .01) + drop
        self.land.append([X, X + long, y, slope])
        if len(self.land) > 6:
            self.land.pop(0)
        return X + long

    def ground(self, X):
        """How far down the snow is at this spot."""
        for a, b, y, slope in reversed(self.land):
            if a <= X < b:
                return y - 52 * ((X - a) / 130) ** 2 if slope is None else y + SLOPES[slope] * (X - a)
        a, b, y, slope = self.land[-1] if X > self.land[0][0] else self.land[0]
        return y + SLOPES[slope or 0] * (X - a)

    # ---- his hands

    def press(self, key):
        self.pointing = False
        if key == "space":
            self.turn()

    def click(self, x, y, thing):
        self.pointing = True
        self.turn()

    def turn(self):
        if self.last:
            self.done = True
        if self.busy:
            return
        if self.ball.turn():
            self.pressed = self.time
            self.sound("whoosh")
            self.turns += 1
            if self.turns > 2 and self.things and not (self.teach or self.air or self.scrambles):
                # two turns bring him back to where he was, so more of them are only luck
                self.bad(None, minus=10)
                self.float("Too many turns!", (self.cx + self.r + 76, self.cy), "bad")
        self.rate = 1

    # ---- what goes on all the time

    def update(self, dt):
        ball = self.ball
        holds = not self.busy and (self.held("space") or self.mouse_down)
        self.down_for = self.down_for + dt if holds else 0
        holds = 0 < self.down_for < 5                    # whoever never lets go doesn't get the rows for free
        ball.held = holds and self.air is not None      # on the ground one press is one turn, however long it is
        if self.teach:
            self.teacher(dt)
        go = dt * self.rate
        self.X += self.speed * go
        self.rolled += self.speed * go / self.r * self.rolling
        soon = None
        ahead = self.things[0] if self.things else None
        if ahead and ahead.row and self.speed and (holds or ahead.row > 1 and ball.to > ball.a):
            # with Space held he comes out right for everything in a row, the first one too
            soon = max(.02, (ahead.X - self.X) / self.speed)
            if holds and soon < .5 and (math.cos(ball.to) > 0) == ahead.high and ball.to - ball.a < .01:
                ball.to += math.pi
        ball.half = HALF[self.size]
        ball.step(go, soon)
        while self.things and self.X >= self.things[0].X:
            self.hit(self.things.pop(0))
        while self.kicks and self.X >= self.kicks[0]:
            self.kicks.pop(0)
            if self.trouble < 1.9:
                self.reversal()
        if ahead and ahead.row == 1 and not self.rowed and ahead.X - self.X < self.speed * 1.5:
            self.run(self.first_row())
        if self.kicks and not self.kicked and self.X > self.kicks[0] - self.speed * .9:
            self.run(self.first_kick())
        if self.kicks and self.trouble < 1.9 and self.X > self.kicks[0] - self.speed * .5:
            self.him.shake = 1
        if self.air:
            n = int((ball.a - self.air["from"]) / math.pi + .01)
            if n > self.air["n"]:
                self.air["n"] = n
                self.sound("cloth")
                self.spun.text, self.spun.alpha = str(n), 1
                self.spun.pop(1.3)
            self.spun.x, self.spun.y = self.cx + self.r + 34, max(84, self.cy - 30)
        self.place(dt)
        self.helps()

    def helps(self):
        """The key he needs right now lies on the ball, between the two of them."""
        ball, air, t, word = self.ball, self.air, self.things[0] if self.things else None, None
        top = math.cos(ball.to) > 0
        left = (t.X - self.X) / self.speed if t and self.speed else 9
        if air:
            rest = air["long"] - air["t"]
            if rest > 1.1:
                word = "Hold"
            elif top and ball.held:
                word = "Let go"
            elif not top and not ball.held:
                word = "Turn"
        elif self.scrambles:
            word = None if top else "Turn"
        elif t and t.row:
            word = "Hold" if left < 1.2 else None
        elif left < 1.3 and top == t.high and self.sure < 8:
            word = "Turn"
        if word and not self.busy:
            self.tip.show("space", word, now=word != "Turn" or self.sure < 4)
        else:
            self.tip.show()
        self.tip.x, self.tip.y = self.cx, self.cy + 9
        self.you.x, self.you.y = self.thor.at[0], self.cy - self.r - 52
        self.you.alpha = 1 if self.teach and ball.on_top() and not self.hits else 0

    def place(self, dt=0):
        """Everything has a spot on the hill, and what he sees is that minus where the view is."""
        air, here = self.air, self.ground(self.X)
        floor = here - self.deck
        if air:
            air["t"] += dt * self.rate
            k = min(1, air["t"] / air["long"])
            floor = air["a"] + (air["b"] - air["a"]) * k
            self.up = 4 * air["high"] * k * (1 - k)
            deck = air["deck"] if k > .5 else self.deck
            self.bx = 175 + (air["to"] - 175) * math.sin(math.pi * k)
        else:
            self.up, deck = 0, self.deck
        self.base += (self.base_to - self.base) * min(1, dt * 1.5)
        self.vy += (floor - self.base - self.vy) * (min(1, dt * 9) if dt else 1)
        # the view goes up with them, or whoever is on top would be out of the picture
        vx, vy, r = self.X - self.bx, self.vy - .7 * self.up, self.r
        half = (self.ball.to - self.ball.a) / math.pi
        hop = 14 * math.sin(math.pi * clamp(1 - half, 0, 1)) if self.ball.to > self.ball.a else 0
        x, y = self.bx, floor - vy - r + 5 - self.up - hop - abs(math.sin(self.rolled * 1.5)) * 2
        self.cx, self.cy = x, y
        for one, order in ((self.snow, 200), (self.dark, 201)):
            one.x, one.y, one.z = x, order, order - (y + 88)
        self.snow.angle = math.degrees(self.rolled)
        for rider in self.riders:
            rider.shake = max(0, rider.shake - dt * 4)
            rider.put(self, x, y, r, self.ball.a, 0)
            if self.away or self.gone_:
                rider.arms.alpha = 0
        self.low += clamp(self.low_to - self.low, -dt * .12, dt * .12)
        self.far.z = 1 - 342 - 80 * (1 - self.low)
        self.shade.x, self.shade.y, self.shade.z = x + 8, 185, 185 - (here - deck - vy + 3)
        for one, X, up in self.set:
            one.x, one.z = X - vx, one.y - (self.ground(X) - up - vy)
        self.shade.scale = min(1, r / 75) * (1 - min(.5, self.up / 300))
        if air:
            self.shade.alpha = .4 * max(0, 1 - self.up / 34)
        if self.bus:
            riding = not self.rolling or self.air and self.air["to"] < 400
            self.bus_at += (52 - self.bus_at) * min(1, dt * 3) if riding else -430 * dt
            shakes = abs(math.sin(self.time * 9)) * 1.5
            for i, one in enumerate(self.bus):
                pane = i - 2
                one.x = self.bus_at + self.bx + (0 if i < 2 else PANES[pane] - 214)
                # they stand on their seats, so their faces are where the windows are
                up = shakes if i < 2 else 35 + (6 * abs(math.sin(self.time * 7 + pane)) if self.scrambles and self.ball.on_top() else 1.5 * math.sin(self.time * 2.4 + pane))
                one.z = one.y - (here - vy - up)
            if random.random() < dt * 7 and riding:
                self.bits.append([Actor("puff", self.bus_at + self.bx - 206, 194, z=194 - 268, shadow=False, tint="#8a90a8"), self.speed * .5 - 60, -30, .7])
            if self.bus_at < -700:
                for one in self.bus:
                    one.remove()
                self.bus = None
        if self.indoor:
            return self.fly_bits(dt)
        # the ground, and only as much of it as he sees
        while self.tiles and self.tiles[0][0] < vx - WIDE - 40:
            self.tiles.pop(0)[2].remove()
        X = self.tiles[-1][0] + self.tiles[-1][3] if self.tiles else self.land[0][0]
        while X < vx + 700 and X < self.land[-1][1] - 1:
            a, b, y0, slope = [s for s in self.land if s[0] <= X + 1 < s[1]][0]
            wide = WIDE if slope is not None else 130
            tile = Actor("ramp" if slope is None else "ground-%d-%d" % (slope, int((X - a + 1) / WIDE) % 4), layer="floor", joint=(0, 90 if slope is None else 40), shadow=False)
            self.tiles.append((X, self.ground(X + .01), tile, wide))
            X += wide
        for X, Y, tile, wide in self.tiles:
            tile.x, tile.y, tile.z = X - vx, 500 + X / 1000, 500 + X / 1000 - (Y - vy)
        while self.coming and self.coming[0].X < vx + 760:
            t = self.coming.pop(0)
            if t in self.things:
                # whoever keeps getting hit has less in his way for a while
                if self.trouble > 1.9 and not t.row and t.X - self.last_X < self.speed * .95:
                    self.things.remove(t)
                    continue
                self.last_X = t.X
                self.build(t)
        for t in self.seen[:]:
            self.show(t, vx, vy)
        for one in self.lines[:]:
            rope, X, up = one
            rope.x, rope.y = X - vx, 299
            rope.z = rope.y - (self.ground(X) - up - vy)
            if rope.x < -700:
                rope.remove()
                self.lines.remove(one)
        slope, rolled = SLOPES[1], self.X
        for tree in self.trees:
            one, X, up, fast = tree
            tx = X - rolled * fast
            while tx < -70:
                tree[1] += 980
                tx += 980
            if fast > 1:
                one.x = tx
            else:
                one.x, one.z = tx, one.y - (here - vy + (tx - 175) * slope * fast + up)
        for (i, fast), one in self.wind:
            one.x = 320 - (self.X * fast + self.time * 14 * (1 + fast)) % 688 + 688 * i
            one.z = one.y - 310 - 6 * math.sin(self.time * .7 + fast * 3)
        self.town.z, self.town.alpha = self.far.z + 1, .5 + .5 * math.sin(self.time * 1.9)
        self.ref_at += (40 - self.ref_at) * min(1, dt * 1.5) if self.speed else 0
        gx = vx + self.ref_at
        gy = self.ground(gx) - vy
        if self.bus and self.bus_at + self.bx - 200 < self.ref_at:
            gy -= 122
        self.ref_y = gy if self.ref_y is None else self.ref_y + (gy - self.ref_y) * min(1, dt * 10)
        self.steps += dt * self.speed * self.rate / 20
        self.ref.picture = "ref-" + self.arm if self.time < self.armed else "referee-%d" % (int(self.steps) % 8 + 1) if self.speed else "referee"
        self.ref.x, self.ref.z = self.ref_at, 195 - self.ref_y
        self.fly_bits(dt)

    ref_at, armed, arm, low_to, trouble, last_X = 40, 0, "green", 0, 0, -999

    def lifts(self, color, seconds=.5):
        """The referee lifts an arm: green is Thor, red is the other one."""
        self.arm, self.armed = color, self.time + seconds

    def fly_bits(self, dt):
        for bit in self.bits[:]:
            one, sx, sy, left = bit
            bit[3] = left - dt
            bit[2] += 420 * dt
            one.x += (sx - self.speed * .6) * dt
            one.z -= bit[2] * dt
            one.alpha = clamp(left * 3, 0, 1)
            if left <= 0:
                self.bits.remove(bit)
                one.remove()

    def build(self, t):
        """Its picture, once it's close enough to be seen."""
        if t.high:
            wash = t.row > 0
            t.pic = Actor(t.what, joint=(34, 0) if wash else (40, 74) if t.what == "gate" else (40, 60), shadow=False, layer=None if wash else "floor")
            if t.row in (1, 2):
                # the line they hang on, from one post to the next
                last = [o.X for o in self.things if o.row and o.X - t.X < self.speed * 2.4][-1]
                a, b = t.X - 58, last + 74
                self.lines.append((Line([(0, 0), ((b - a) * .5, 7 + (self.ground((a + b) / 2) - self.ground(a))), (b - a, self.ground(b) - self.ground(a))], "#c9d2e4", 2, layer="floor"), a, t.up + 53))
                for X in (a, b):
                    self.lines.append((Actor("post", joint=(40, 14), shadow=False, layer="floor"), X, t.up + 60))
        else:
            t.pic = Actor(t.what, joint=(52, 72), shadow=False)
        if t.what == "sign":
            t.pic.attach(Words("SUMNER", 0, 0, 1, "#f0e2bc"), 1, 8)
        self.seen.append(t)

    def show(self, t, vx, vy):
        x = t.X + t.off - vx
        if x < -150:
            t.pic.remove()
            self.seen.remove(t)
            return
        if t.done and not t.high:
            return
        y = self.ground(t.X + t.off) - vy
        if not t.high:
            t.pic.x, t.pic.y, t.pic.z = x, 215, 215 - y - 3
        elif t.row:
            t.pic.x, t.pic.y, t.pic.z = x, 195, 195 - (y - t.up - 52)
        else:
            t.pic.x, t.pic.y, t.pic.z = x, 300, 300 - (y - t.up)

    # ---- what hits them

    def hit(self, t):
        """It gets whoever is there right now."""
        self.turns = 0
        top = self.ball.on_top()
        got = self.him if top is not None and top != t.high else self.thor
        good = got is self.him
        x, y = got.at
        t.done = True
        got.shake = 1
        y = max(y, 66)
        # what it says next to whoever is up there, because over them it would go behind the points
        says = (x + 56, max(86, y + 6)) if t.high or y < 130 else (self.cx + self.r + 56, y - 4)
        if says[0] < self.cx + 90 and says[1] > self.cy - 12:      # half way up on the left it would lie on the key
            says = self.cx + self.r + 56, says[1]
        if not t.high:
            self.spray(x, y + 6, 7, t.what)
            t.pic.remove()
            self.seen.remove(t)
        elif t.row:
            t.pic.remove()
            self.seen.remove(t)
        else:
            t.pic.wiggle()
            self.spray(x, y - 14, 5)
        got.wear(self, {"snowman": "carrot"}.get(t.what, t.what + "-on" if t.row and t.high else t.what))
        self.sound({"heap": "sand", "snowman": "sand", "pumpkin": "fruit", "mailbox": "parts", "hay": "leaves", "fence": "hurdle", "tree": "stick", "sign": "crate", "gate": "metal"}.get(t.what, "cloth"))
        if good:
            self.hits, self.trouble = self.hits + 1, max(0, self.trouble - .5)
            if not t.row and self.time - self.pressed < 1.5:
                self.sure += 1
            late = not t.row and self.time - self.pressed < CLOSE
            self.good(says, 20 if late else 10, "Close!" if late else None)
            if late or self.streak == 3:
                self.lifts("green")
            if not self.asked:
                self.wants()
        else:
            had = self.score
            self.bad(None, minus=5 if t.row else 10)
            self.sure = 0
            self.trouble = min(4, self.trouble + (.3 if t.row else 1))
            self.float("Ouch! -%d" % (had - self.score) if had > self.score else "Ouch!", says, "bad")
            self.lifts("red")
        self.shake(3 if t.row else 4, .12)

    def spray(self, x, y, many, what=None):
        """Snow flies everywhere."""
        for i in range(many):
            one = Actor("puff", x, 220, z=220 - y, shadow=False, tint="#e4ecff", scale=random.choice((.7, 1, 1)))
            self.bits.append([one, random.uniform(-60, 230), random.uniform(-210, -60), random.uniform(.35, .6)])

    def reversal(self):
        """He wants on top too."""
        self.ball.to += math.pi
        # next to them, because over them it would stand on the line at the top
        side = 1 if self.cx < 400 else -1
        self.float("Reversal!", (self.cx + side * (self.r + 46), max(70, self.cy - 30)), "bad")
        self.sound("rope")

    # ---- the way down

    def wants(self, text=None, sub=None):
        """What he has to do right now, and how many things have hit the other one."""
        self.asked = text
        if self.pointing:
            # the key on the ball says Click then, so this says it too
            text, sub = [w and w.replace("Press Space", "Click").replace("Hold Space", "Hold the button") for w in (text, sub)]
        self.call(text or "Make him hit it, not you!", sub or "%d so far" % self.hits)

    def teacher(self, dt):
        """The first few things wait for him, with the key next to it."""
        ball, t = self.ball, self.things[0] if self.things else None
        wrong = t and self.speed and (t.X - self.X) / self.speed < .5 and (math.cos(ball.to) > 0) == t.high
        if wrong and self.waited < 6:
            self.waited += dt
            self.rate = .03
            if not self.shown:
                self.shown = True
                self.call("%s to turn around!" % ("Click" if self.pointing else "Press Space"), "The branch would hit you." if t.high else "The snow would hit you.")
        else:
            if wrong:
                self.turn()
            self.rate, self.waited = 1, 0
            if self.shown:
                self.shown = False
                self.wants()

    def bigger(self, size):
        """More and more snow sticks to them."""
        if size > self.size:
            self.size, self.r = size, SIZES[size] / 2
            self.snow.picture, self.dark.picture = "ball-%d" % size, "dark-%d" % size
            self.snow.pop(1.12)

    def first_row(self):
        """The first time six things come in a row, he hears how that goes."""
        self.rowed = True
        self.wants("Hold Space until they're past!", "He gets all of them.")
        yield self.until(lambda: not self.things or self.things[0].row != 1, 4)
        yield 1.4
        self.wants()

    def first_kick(self):
        self.kicked = True
        self.wants("He can turn you too!", "Press Space and turn back.")
        yield 2.6
        self.wants()

    rowed = kicked = False

    def lay_out(self, part, X):
        """Puts a whole part of the way there: the bars, half a beat for every letter."""
        step = part["speed"] * 30 / part["tempo"]
        for i, bar in enumerate(part["bars"]):
            bar, row = random.choice(bar.split("|")), 0
            for j, what in enumerate(bar):
                at = X + (i * 16 + j) * step
                if what == "k":
                    self.kicks.append(at)
                elif what != ".":
                    row = row + 1 if what in "LH" else 0
                    self.thing(at, what in "hH", row, part)
        return X + len(part["bars"]) * 16 * step

    def thing(self, at, high, row, part, name=None):
        if not name:
            names = part["high" if high else "low"].split()
            name = random.choice(names) if not row else random.choice(WASH if high else ("pumpkin", "snowman"))
        r = SIZES[part["size"]] / 2
        self.things.append(Thing(at, name, high, row, 6 if high else .82 * r + 16, 2 * r + 14))
        self.coming.append(self.things[-1])

    def extra(self, points, text):
        """Points that don't get doubled."""
        self.score += points
        # next to the head that's on top
        self.float("%s +%d" % (text, points), (self.cx + 62 + 3 * len(text), max(84, self.cy - self.r - 8)), "good")
        self.burst("stars", (self.cx, self.cy - self.r - 20), 10)
        self.sound("win" if points >= 100 else "right")

    def brake(self, far):
        """The hill is flat here, so the ball runs out."""
        v, left = self.speed, far
        while left > 2:
            left -= self.speed * self.dt
            self.speed = max(24, v * math.sqrt(max(0, left / far)))
            yield
        self.speed = 0

    def scramble(self, outs, most, last=False):
        """He gets out again and again, faster every time. Two seconds on top are a pin."""
        ball, began, i, on = self.ball, self.time, 0, 0
        number, count, before = Words("", 320, 120, 3, "#ffe08a", alpha=0), 0, None
        self.wants("Stay on top for two seconds!", "He turns you. Press Space to turn back.")
        self.scrambles = True
        while self.time - began < most + 2.6:
            if self.time - began > most:
                # he's out of breath, so now it's enough to stay up there once
                i = len(outs)
            top = ball.on_top() if ball.to - ball.a < .01 else None
            on = on + self.dt if top else 0
            if top and i < len(outs) and on > outs[i] - .35:
                self.him.shake = 1
            if top and i < len(outs) and on > outs[i]:
                i, on = i + 1, 0
                self.reversal()
            now = 0 if on < .9 else 1 if on < 1.9 else 2
            if now != count:
                count = now
                number.text, number.alpha = str(now) if now else "", 1 if now else 0
                number.x, number.y = self.cx + 58, self.cy - self.r - 8
                number.pop(1.5)
                if now:
                    self.counts(now)
                    if last:
                        self.sound("slap")
                    self.shake(3, .1)
                if last and now == 1:
                    self.ref.hop(4, .15)
            if last and top and i == len(outs) and on > .15 and not self.slid:
                self.slid = True
                self.run(self.slides_in())
            if last and top != before and top is not None:
                before = top
                self.jumps(self.teal if top else self.purple)
            if on >= 2:
                number.remove()
                self.scrambles = False
                self.pins += 1
                self.extra(100, "Pin!")
                return True
            yield
        self.scrambles = False
        number.remove()

    scrambles = slid = False
    near = ()

    def counts(self, now):
        """Whoever stands next to it counts along."""
        for one in self.near:
            one.say(("One!", "Two!")[now - 1], .8)

    def stand(self, who, X, up=0, y=180, **settings):
        """Somebody or something that has a place on the hill."""
        one = Actor(who, -200, y, shadow=False, **settings)
        self.set.append((one, X, up))
        return one

    def off_set(self):
        for one, X, up in self.set:
            one.remove()
        self.set = []

    def roll(self, part, then):
        """One part of the hill. The tempo is how close together everything comes. then is what the ground does after the ramp: its slope, how far down it is and how long."""
        beat = 60 / part["tempo"]
        self.speed, self.rolling = part["speed"], True
        end = self.lay_out(part, self.X + part["speed"] * beat * 2)
        self.end_at(end)
        if then[1]:
            self.flat(130, None)
        lip = self.land[-1][1]
        self.flat(then[2], then[0], drop=then[1] + 52 if then[1] else 0)
        grow = self.X + (end - self.X) * .5
        yield self.until(lambda: self.X >= grow)
        self.bigger(min(4, part["size"] + 1))
        yield self.until(lambda: self.X >= lip - 640)
        if not then[1]:
            self.base_to = 176
        yield self.until(lambda: self.X >= lip - 8)

    def end_at(self, X):
        """The ground he's on goes on until there, and every piece of it is as long as the others."""
        self.land[-1][1] = self.land[-1][0] + math.ceil((X - self.land[-1][0]) / WIDE) * WIDE
        for tile in [t for t in self.tiles if t[0] >= self.land[-1][1] - 2]:
            self.tiles.remove(tile)
            tile[2].remove()

    def fly(self, long, high, deck=0, to=190):
        """Off the ramp. Nothing can hit them up there, so he may turn as often as he likes, if Thor is on top when they land."""
        Y, end = self.ground(self.X) - self.deck, self.X + self.speed * long
        self.air = {"t": 0, "long": long, "high": high, "a": Y, "b": self.ground(end) - deck, "from": self.ball.to, "n": 0, "to": to, "deck": deck}
        self.sound("whoosh")
        self.wants("Hold Space and spin!", "Let him land first!")
        if to > 400:
            # they fly right through the sign, and it's the third time anyway
            self.call()
        yield self.until(lambda: self.air["t"] >= long)
        n, top = self.air["n"], self.ball.on_top()
        self.air, self.deck, self.bx, self.shade.alpha = None, deck, 175, .4
        self.spun.alpha = 0
        self.vy = self.ground(self.X) - deck - self.base
        self.shake(8, .3)
        self.sound("hull" if deck else "sand")
        self.spray(self.cx - 30, self.cy + self.r, 8)
        self.spray(self.cx + 30, self.cy + self.r, 8)
        self.snow.pop(1.1)
        if top and n:
            self.extra(10 * n, "%d half turns!" % n if n > 1 else "Half a turn!")
        elif not top and n:
            self.thor.shake = 1
            self.bad(None, minus=10)
            # next to the ball, because over it somebody's face is there
            self.float("Face first!", (self.cx + self.r + 66, max(84, self.cy - 30)), "bad")
        self.wants()

    def go_on(self, part):
        """Over the edge again."""
        self.wants()
        self.end_at(self.X + 120)
        edge = self.land[-1][1]
        self.flat(20000, part["slope"])
        self.base_to, self.speed = part["base"], 60
        while self.X < edge:
            self.speed = min(part["speed"], self.speed + 700 * self.dt)
            yield

    def play(self):
        yield from self.top_of_the_hill()
        self.clock = round(86 + 58 * (self.ease - 1))
        yield from self.roll(self.woods, (0, 60, 20000))
        yield from self.fire()
        yield from self.go_on(self.road)
        yield from self.roll(self.road, (0, 40, 20000))
        yield from self.the_bus()
        self.low_to = 1
        yield from self.roll(self.fields, (1, 0, 20000))
        yield from self.steep()
        yield from self.their_gym()

    pins, asked, base_to, bus, bus_at, indoor = 0, None, 190, None, 0, False

    def top_of_the_hill(self):
        """Two people on a mat, and nobody can find the whistle."""
        self.stand("hill_vault_mat", 0, -30, 170, joint="bottom")
        self.stand("hill_street_lamp", -110, -4, 160, joint="bottom")
        self.stand("hill_street_lamp", 92, -4, 160, joint="bottom", flip=True)
        y = 190
        thor = Actor("thor", 146, 200, z=200 - y, face="east", joint="bottom", shadow=False)
        thor.play("grabs", .2, stay=True)
        him = Actor("purple-blond-grabs", 204, 200, z=200 - y, flip=True, joint="bottom", shadow=False)
        whistle = Actor("gold-whistle", shadow=False, joint="top")
        thor.attach(whistle, -34, -24)
        self.ref_at = 78
        self.call("Nobody stops until the whistle blows!")
        yield .5
        self.ref.say("Where's my whistle?", 1.8)
        yield .6
        self.burst("stars", (112, y - 24), 6)
        self.sound("mark")
        yield .9
        self.sound("rope")
        for one in (thor, him):
            one.turn(24, .5)
            one.glide(one.x + 26, 200, .5)
        yield .5
        self.spray(175, 180, 14)
        self.sound("sand")
        thor.remove()
        him.remove()
        for rider in self.riders:
            rider.body.alpha = 1
        self.away = 0
        self.snow.alpha = self.dark.alpha = 1
        self.shade.alpha = .4
        self.speed, self.teach = 120, True
        for i, (high, name) in enumerate(((0, "heap"), (1, "tree"), (0, "snowman"), (1, "sign"))):
            self.thing(self.X + 400 + 300 * i, high, 0, WOODS, name)
        self.wants(sub="He's below, so the snow hits him.")
        while self.things:
            self.speed = min(260, self.speed + 180 * self.dt)
            yield
        self.teach = False

    def fire(self):
        """A flat place with a fire. They lie still, so this is about who's on top."""
        X = self.X + WOODS["speed"] * 1.6 + 330
        self.stand("hill_fire", X + 212, -2)
        him, her = self.stand("boy-knit-hat", X + 160, -2, face="west"), self.stand("girl-curls", X + 264, -2, face="west")
        self.near = (him,)
        yield from self.fly(1.6, 70)
        self.wants("It's flat here. Get ready!", "You want to be on top when you stop.")
        yield from self.brake(330)
        self.bigger(2)
        if (yield from self.scramble((1.05, .95), 5.4)):
            him.say("That's a pin!", 1.3)
            yield .9
            self.ref.say("I didn't see it!", 1.4)
            yield .5

    def the_bus(self):
        """They come down on the roof of a school bus with half of our school in it."""
        self.bus = [Actor(who, 900, y, shadow=False, joint="bottom", face="south") for who, y in [("bus", 191), ("bus-front", 194)] + [(who, 192) for who in ON_THE_BUS]]
        self.bus_at, self.low_to = 800, .25
        yield from self.fly(1.7, 80, deck=122)
        self.rolling, self.near = False, self.bus[3::4]
        yield from self.scramble((.95, .8), 5)
        self.wants("The bus is stopping!", "Hold Space and spin!")
        self.sound("slide")
        self.shake(5, .3)
        yield .5
        self.end_at(self.X + 200)
        self.flat(20000, FIELDS["slope"], drop=50)
        self.rolling, self.base_to, self.near = True, FIELDS["base"], ()
        yield from self.fly(2.3, 110, to=470)

    def steep(self):
        """Straight down, and there are two rows of windows at the bottom."""
        self.wants("Hold on!", "That's their gym down there.")
        self.base_to = 188
        self.end_at(self.X + 100)
        self.flat(20000, 1)
        door = self.X + 1750
        self.stand("their_hall", door + 110, -8, 150, joint="bottom")
        self.him.says(self, "Can you stop?", 1.2)
        n = 0
        while self.X < door - 60:
            self.speed = min(700, self.speed + 170 * self.dt)
            n += self.dt
            if n > .16:
                n = 0
                self.sound("step_snow")
            for rider in self.riders:
                rider.shake = max(rider.shake, .35)
            if self.X > door - 900 and self.X - self.speed * self.dt <= door - 900:
                self.thor.says(self, "No!", 1)
            yield

    def their_gym(self):
        """Through the doors and onto their mat, and everybody looks at them."""
        self.clock, self.indoor, self.busy, self.speed = None, True, True, 0
        # bigger than the screen, because everything shakes at the same time
        white = Actor("white", 320, 356, layer="screen", shadow=False, joint="bottom", scale=1.4)
        for sound in ("hurdle", "crate", "hull"):
            self.sound(sound)
        self.shake(14, .6)
        self.call()
        for tile in self.tiles:
            tile[2].remove()
        for one in [t[0] for t in self.trees] + [t.pic for t in self.seen if t.pic] + [self.far, self.town, self.shade] + [w for _, w in self.wind] + [l[0] for l in self.lines]:
            one.remove()
        self.off_set()
        self.tiles, self.trees, self.seen, self.things, self.kicks, self.wind, self.lines = [], [], [], [], [], [], []
        self.land, self.X, self.bx, self.base, self.base_to = [[-2000, 2000, 0, 0]], 0, 320, 266, 266
        self.vy = -266
        Actor("their_gym", 320, 1, z=-341, layer="floor", shadow=False, joint="bottom")
        Actor("their_mat", 320, 2, z=-292, layer="floor", shadow=False, joint="bottom")
        self.purple, self.teal = Actor("purple-half", 164, 3, z=-225, layer="floor", shadow=False, joint="bottom"), Actor("teal-half", 494, 3, z=-225, layer="floor", shadow=False, joint="bottom")
        for name, x, y in (("door-1", 96, 292), ("door-2", 556, 300)):
            Actor(name, x, 4, z=4 - y, layer="floor", shadow=False, joint="bottom")
        self.ref.x, self.ref.y, self.ref.z = -90, 240, 0
        self.ball.a = self.ball.to = 0
        self.lumps = [Actor("heap", x, y, shadow=False, joint=(52, 72)) for x, y in ((112, 262), (556, 264))]
        man = Actor("purple-round", 594, 280, face="west", joint="bottom")
        Actor("mop", 624, 287, joint="bottom")
        yield .15
        yield from self.fade_out(white, .7)
        self.snow.pop(1.05)
        yield .5
        man.say("I just mopped.", 1.7)
        yield 1.5
        self.busy = False
        won = yield from self.scramble((1.05, .95, .8, .65, .55, .45), 13, last=True)
        self.busy = True
        self.call()
        yield from self.over_now(won, man)

    def jumps(self, half, times=2):
        """Half of the stands goes wild."""
        def go():
            for i in range(times):
                half.hop(9, .26)
                yield .27
        self.run(go())

    def slides_in(self):
        """She comes through the door on somebody's sled, gets her whistle back, and has to see it."""
        ref = self.ref
        sled = Actor("sled", -90, 252, shadow=False, joint=(52, 72))
        ref.picture, ref.joint, ref.y = "ref-lies", "bottom", 253
        self.sound("slide")
        sled.glide(700, 252, .75)
        ref.glide(330, 253, .36)
        yield .36
        self.thor.body.drop(self.whistle_)
        self.whistle_.fly_into(ref, .2, 30)
        self.sound("pick")
        yield ref.glide(476, 253, .22)
        ref.flip = True
        ref.hop(5, .15)

    def over_now(self, won, man):
        """The whistle, and all the snow comes off."""
        ref = self.ref
        if ref.x < 300:
            ref.picture, ref.joint, ref.flip = "ref-lies", "bottom", True
            ref.x, ref.y, ref.z = 476, 253, 0
        ref.picture = "ref-slap"
        self.sound("whistle_long")
        self.freeze(.25)
        yield .5
        ref.picture, ref.flip = "ref-green" if won else "ref-red", False
        ref.hop(12)
        self.jumps(self.teal if won else self.purple, 5)
        self.cheer([])                                 # jumps() makes them jump, so this is only what you hear
        x, y = self.cx, self.cy
        for i in range(3):
            self.spray(x + random.randint(-60, 60), y + 40 * i - 40, 9)
        self.shake(8, .4)
        self.sound("sand")
        for one in (self.snow, self.dark, self.thor.body, self.thor.arms, self.him.body, self.him.arms):
            one.alpha = 0
        self.gone_ = True
        for x, y, s in ((322, 246, 1), (252, 252, .8), (392, 250, .8), (322, 284, .5)):
            self.lumps.append(Actor("heap", x, y, shadow=False, joint=(52, 72), scale=s))
        for rider, heap in ((self.him, self.lumps[0]), (self.thor, self.lumps[1])):
            self.run(self.dresses(rider, heap))
        # everybody lands on the side of their own people, so they never have to walk past each other
        thor = Actor("thor", 352, 262, face="south", joint="bottom")
        him = Actor("purple-blond", 286, 262, face="south", joint="bottom")
        for one, rider in ((thor, self.thor), (him, self.him)):
            one.z = 30
            one.hop(24)
            one.glide(one.x + (18 if one is thor else -18), 262, .3)
        carrot = Actor("carrot", shadow=False, joint="middle")
        him.attach(carrot, 0, -42)
        yield .3
        thor.z = him.z = 0
        yield .9
        # he takes the carrot off his nose
        him.drop(carrot)
        him.attach(carrot, 13, -37)
        yield .5
        self.sound("cork_pop")
        carrot.pop(.7)
        carrot.scale = .6
        him.say("Not bad.", 1.2)
        yield 1
        him.drop(carrot)
        carrot.remove()
        thor.face, him.face = "west", "east"
        thor.glide(346, 262, .3)
        him.glide(300, 262, .3)
        yield .35
        thor.play("grabs", .15, stay=True)
        him.picture = "purple-blond-grabs"
        self.sound("tap")
        yield .8
        thor.stop()
        # everybody to their own people, and she makes room at the back
        him.picture, him.face, thor.face, ref.picture = "purple-blond", "west", "east", "referee"
        ref.face = "south"
        ref.glide(446, 233, .3)
        thor.glide(362, 270, .2)
        yield him.glide(284, 250, .2)
        thor.glide(520, 276, .9)
        yield him.glide(196, 250, .9)
        him.face = thor.face = "south"
        yield from self.last_word(thor)
        ref.picture = "ref-green" if won else "ref-red"
        yield 2.4
        self.finish("You pinned him!" if won else "The whistle blew!", "%d things on the hill hit him." % self.hits)

    def dresses(self, rider, heap):
        """Everything that stuck to him flies onto a heap of snow, and now that one looks like him."""
        x0, y0 = rider.at
        for thing in list(rider.wears):
            rider.body.drop(thing)
            thing.remove()
            x, z, angle = ON_SNOW[thing.picture]
            one = Actor(thing.picture, x0, heap.y + 1, z=max(0, heap.y - y0), shadow=False, joint=(52, 72) if thing.picture in LOW else "middle", angle=angle)
            self.lumps.append(one)
            yield one.toss(heap.x + x, heap.y + 1, .45, 60, z=z)
            self.sound("cloth")
            heap.wiggle()
        rider.wears = []

    def last_word(self, thor):
        """Everybody from our school says it, and the last word is his."""
        self.done = False
        for i, word in enumerate(("Build", "the")):
            text = Words(word, (500, 566)[i], 98, 3, "#8ff0e6")
            text.pop(1.4)
            self.lumps.append(text)
            self.jumps(self.teal)
            yield .55
        self.call("Finish the cheer!", "Everybody waits for your word.")
        key = KeyPlate("space", "Say it", thor)
        self.last = True
        yield self.until(lambda: self.done, 6)
        self.last = False
        self.call()
        key.remove()
        thor.play("wins", .1, stay=True)
        thor.hop(30)
        word = Words("HILL!", 526, 152, 3, "#ffe08a", scale=1.4)
        word.pop(1.6)
        self.shake(9, .5)
        self.sound("cheer_gym")
        self.burst("confetti", (526, 120), 30)
        self.jumps(self.teal, 6)
        if self.done:
            self.score += 50

    gone_ = last = done = False

    def fade_out(self, one, seconds):
        while one.alpha > 0:
            one.alpha = max(0, one.alpha - self.dt / seconds)
            yield
        one.remove()

    def time_up(self):
        """The clock only says how far it is to the bottom."""

    def demo(self):
        """Somebody plays it who knows how."""
        while self.time < 24:
            if self.things and self.things[0].row and self.things[0].X - self.X < self.speed:
                yield self.hold("space", .2)
            elif self.right():
                yield self.tap("space")
                yield .25
            else:
                yield .04

    def right(self):
        """The key somebody presses who knows how it goes."""
        if self.last:
            return None if self.done else "space"
        top = math.cos(self.ball.to) > 0
        if self.scrambles:
            return None if top else "space"
        if self.things and self.speed:
            t = self.things[0]
            left = (t.X - self.X) / self.speed
            if t.row and left < 1 or left < .8 and top == t.high:
                return "space"
