"""Year 3. Hole 2 at night, against Sumner, and both teams hit from a rowboat.

Rocking the boat is like a swing: the more it rocks, the farther the ball goes. The dots in the air show
where it would come down right now, so he leans left and right until the ring gets to the green, and hits.
The green moves later on, because it's the back of a turtle. boat_parts.py in the engine cuts the pictures.
"""
import math
import random

from minigame import Actor, Game, KeyPlate, Line, Words, clamp, people, pictures

people("girl-rain-jacket")
pictures("b3_host.png", 106, 70, " ".join("b3_host_%d" % i for i in range(13)))
pictures("b3_thor.png", 128, 128, " ".join("b3_thor_%d" % i for i in range(9)), whole=True)
pictures("b3_turtle.png", 320, 200, "b3_turtle", whole=True)
pictures("b3_flipper.png", 320, 200, "b3_flipper", whole=True)
pictures("b3_heads.png", 120, 84, "b3_head b3_head_shut b3_head_open b3_head_full", whole=True)
pictures("b3_flag.png", 40, 86, "b3_flag_0 b3_flag_1 b3_flag_2 b3_flag_3", whole=True)
pictures("b3_fish.png", 38, 34, "b3_fish_up b3_fish_down")
pictures("b3_path.png", 170, 50, " ".join("b3_path_%d" % i for i in range(8)), whole=True)
pictures("b3_sheep_shadow.png", 172, 134, "b3_sheep_ready b3_sheep_hit", whole=True)
# soft light keeps its edges, or there's a hard line where it should be gone already
for one, wide, high in (("b3_moon", 460, 460), ("b3_lamp", 90, 90), ("b3_deep_mint", 64, 32), ("b3_deep_gold", 64, 32), ("b3_disc", 210, 210), ("b3_mint", 28, 28), ("b3_gold", 28, 28),
                        ("b3_beam_0", 120, 60), ("b3_beam_1", 200, 74), ("b3_beam_2", 280, 88), ("b3_beam_3", 360, 102), ("b3_beam_4", 440, 116)):
    pictures(one + ".png", wide, high, one, whole=True)
for one in ("b3_boat", "b3_boat_front", "b3_boat2", "b3_boat2_front"):
    pictures(one + ".png", 176, 88, one, whole=True)

# the painting, measured on the screen: where the sea begins, how high the water is around the boats, how high the grass is
SKY, SEA, FLAT = 148, 207, 177
GREEN = 332                           # the middle of the green
HALF, CLOSE, HOLE = 44, 13, 4         # so many steps from the flag is still on the green, close to it, and in the hole
# how many yards, and how far that is on the screen. In April 2026 they really moved the start of hole 2 back like this
FAR = {110: 128, 130: 152, 145: 172, 160: 190, 170: 206, 180: 220}
CALM, MORE = 106, 4.0                 # how far a ball goes when the boat lies still, and how much farther for every degree
SLOWS, PUSH, OVER = 0.42, 6.0, 46
TURNS = 2.3, 2.6, 2.9, 3.1            # so many seconds to rock from one side to the other and back, after 0, 1, 2 and 3 lost rounds
FIRST = 70, 60, 50, 40                # the points for the first star, the same way
LATE = 0.16, 0.24, 0.32, 0.36         # whoever hits so much too late still gets the edge of the green
FALL = 560                            # how fast a ball falls
TEE = (44, -38)                       # where the ball lies in the boat, counted from its middle at the water
NEXT = 0.9                            # so many seconds later the next ball lies there
HIGH = 36                             # how high the long hills of water are before that
RIDE = 74                             # how high the big waves lift the boats at the end
LAMP = (508, 42)                      # the lamp of the lighthouse
WALL = (238, 100)                     # where her shadow falls on the clouds
LONG = (120, 200, 280, 360, 440)      # the light of it, in these lengths
MOUTH = -128                          # where her mouth is, counted from the flag

ROW = {"back": 150, "turtle": 180, "front": 196, "hill": 198, "her": 200, "his": 206, "near": 225, "dark": 297}


def put(thing, x, y, row=None):
    """Puts it at x, y on the screen, and row says who it's in front of."""
    if row is not None:
        thing.y = row
    thing.x = x
    thing.z = thing.y - y


def soft(u):
    """From 0 to 1, slow at both ends."""
    u = clamp(u, 0, 1)
    return u * u * (3 - 2 * u)


class Boat:
    """A rowboat with everything in it. way is 1 when it hits to the right and -1 when it hits to the left."""

    def __init__(self, way, looks, row):
        self.way, self.row = way, row
        self.x, self.lift, self.tilt = GREEN - way * (FAR[110] + TEE[0]), 0, 0
        self.things = []
        self.has(looks, 0, 0, 0, joint=(88, 66))
        self.has(looks + "_front", 0, 0, 4, joint=(88, 66))

    def has(self, picture, dx, dy, order, **more):
        """Something in the boat: dx toward the front and dy down from its middle, and who it's in front of."""
        thing = Actor(picture, shadow=False, flip=self.way < 0, **more)
        thing.joint = thing.joint or "bottom"
        thing.y = self.row + order * 0.1
        thing.place = [dx, dy, thing.y, 0]
        self.things.append(thing)
        return thing

    def spot(self, dx, dy):
        """Where on the screen something in the boat is."""
        a = math.radians(-self.tilt * 0.8)
        x, y = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
        return self.x + self.way * x, SEA + 3 - self.lift + y

    def moves(self):
        a, way = math.radians(-self.tilt * 0.8), self.way
        c, s, x, y, turn = math.cos(a), math.sin(a), self.x, SEA + 3 - self.lift, -self.tilt * 0.8
        for thing in self.things:
            dx, dy, row, more = thing.place
            thing.x = x + way * (dx * c - dy * s)
            thing.z = row - y - dx * s - dy * c
            thing.angle = way * (more + turn)


class HoleTwo(Game):
    title = "Hole 2"
    how = "You play Sumner, and more points wins. Rock the boat, and hit when the ring is on the green. A ball in the water costs a point."
    controls = [("left right", "rock the boat"), ("space", "hit"), ("mouse", "move it to rock the boat, click to hit")]
    arrows_by = "mouse"
    scene = "b3_sea"
    sounds_like = "sea"
    sides = ("Panthers", "Sumner")
    goals = ("Get 70 points", "Get more points than Sumner", "Win by 28 points")
    first_star = tuple(["Get %d points" % n for n in FIRST[1:]])
    bounds = (0, 0, 640, 300)
    moves = []

    def start(self):
        self.secs, self.part = 0, "calm"
        lost = min(3, self.lost_rounds)
        self.turn, self.late = TURNS[lost], LATE[lost]
        self.sway = 2 * math.pi / self.turn
        self.half = HALF + 2 * lost
        self.new_to_it = True                          # until he has rocked the first one onto the green, no ball costs anything
        self.begun = 99                                # when the rocking starts
        self.takes, self.lit_at, self.lit_reach, self.lit = 1, -9, 0, False
        self.side, self.side_at, self.in_a_row, self.hit_at, self.weak = "left", 0, 0, 0, 0
        self.yards, self.back_to, self.away = 110, FAR[110], FAR[110]
        self.rough, self.trim = 0.12, 4.6
        self.tips = self.lean = self.wet = self.falling = self.raised = self.sunk = 0
        self.turned, self.leap = False, None
        self.near = 0                                  # the circle for a birdie is there
        self.green, self.up, self.drifts, self.awake = GREEN, 0, 0, False
        self.yawn, self.open_for, self.blink, self.full, self.shaken = 3, 0, 2, 0, 0
        self.ball_in = self.hits = self.on_green = self.birdies = self.gulps = self.dunks = 0
        self.left_in, self.wave_at, self.pose, self.pose_for = 0, 0, 2, 0
        self.by_mouse, self.was_mouse, self.early, self.ticks = False, None, 0, 0
        self.on_side = self.side_since = 0
        self.flying, self.lying, self.lost, self.later, self.hills, self.mountains, self.big = [], [], [], [], [], [], []
        self.hers, self.fish_in, self.star_in = 99, 4, 6
        self.the_sea()
        self.the_green()
        self.the_boats()
        self.dots = [Actor("b3_dot", 0, 280, layer="screen", shadow=False, joint="middle") for i in range(7)]
        self.ring = Actor("b3_ring", 0, 281, layer="screen", shadow=False, joint="middle")
        self.swims(0)
        self.places()

    # ---- what's there

    def far(self, picture, x, y, row, joint="middle", **more):
        thing = Actor(picture, layer="floor", shadow=False, joint=joint, **more)
        put(thing, x, y, row)
        return thing

    def the_sea(self):
        self.moon = self.far("b3_moon", 172, 116, 10)
        self.clouds = []
        for i, (x, y) in enumerate(((20, 64), (330, 70), (450, 40), (660, 84))):
            one = self.far("b3_cloud_%d" % (i % 3 + 1), x, y, 14 + i, alpha=0.75, flip=i % 2 == 0)
            one.fast = 3 + i % 3 * 2
            self.clouds.append(one)
        self.far("b3_water", 320, 342, 200, joint="bottom")
        self.path = self.far("b3_path_0", 176, SKY - 1, 204, joint="top")
        self.ferry = self.far("b3_ferry", 700, SKY + 9, 206, joint="bottom")
        self.lamp = Actor("b3_lamp", layer="screen", shadow=False, joint="middle", alpha=0.8)
        put(self.lamp, LAMP[0], LAMP[1], 0)
        self.beam = self.lit_up = self.disc = self.shadow_of = None
        self.waves = []
        for i, (y, row) in enumerate(((176, "back"), (199, "front"), (209, "near"), (258, "dark"))):
            one = Actor("b3_row_%d" % i, shadow=False, joint="top")
            put(one, 320, y, ROW[row])
            one.home = y
            self.waves.append(one)
        self.edges = []

    def the_green(self):
        y = ROW["turtle"]
        self.turtle = Actor("b3_turtle", 0, y, shadow=False, joint=(175, 28))
        self.flipper = Actor("b3_flipper", 0, y + 0.3, shadow=False, joint=(136, 116))
        self.head = Actor("b3_head", 0, y + 0.1, shadow=False, joint=(94, 69))
        self.flag = Actor("b3_flag_0", 0, y + 0.5, shadow=False, joint=(2, 85))
        self.close = Actor("b3_near", 0, y + 0.4, shadow=False, joint="middle", alpha=0)
        self.keys = [KeyPlate(), KeyPlate()]
        self.space = KeyPlate()

    def the_boats(self):
        self.boat = Boat(1, "b3_boat", ROW["his"])
        self.host = self.boat.has("b3_host_0", -48, -20, 1)
        self.thor = self.boat.has("b3_thor_2", -2, -21, 3, joint=(62, 119), shines=44)
        self.ball = self.boat.has("b3_mint", TEE[0], TEE[1], 3.5, joint="middle")
        self.lantern = self.boat.has("b3_lantern", 76, -52, 5, joint="top", shines=84)
        self.hers_boat = Boat(-1, "b3_boat2", ROW["her"])
        self.girl = self.hers_boat.has("girl-rain-jacket", -4, -21, 1, face="west", shines=40)
        self.girl.flip = False
        self.hers_club = self.hers_boat.has("b3_club", 6, -44, 1.5, joint=(1, 3))
        self.hers_ball = self.hers_boat.has("b3_gold", TEE[0], TEE[1], 3.5, joint="middle")
        self.hers_lantern = self.hers_boat.has("b3_lantern", 76, -52, 5, joint="top", shines=84)
        self.hers_boat.x = 780

    # ---- what happens when

    def play(self):
        self.call("Hit when the ring is on the green", "110 yards")
        yield self.until(lambda: self.secs > 1.2 and self.lit, 5)
        if not self.hits:
            self.slow(1.4)
        # nothing costs anything here, and it goes on when he has done it twice
        yield self.until(lambda: self.secs > 10 and self.on_green > 1 or self.secs > 18)
        self.goes_back(130)
        self.begun = self.secs
        self.trim, self.rough, self.part = -1, 0.2, "rock"
        self.call("Hold the bright key, then the other" if not self.by_mouse else "Go to the bright sign, then back", "130 yards")
        self.host.say("Lean with me, then it goes farther!", 3)
        before = self.on_green
        yield self.until(lambda: self.on_green > before, 8)
        self.new_to_it = False
        self.run(self.she_comes())
        yield self.until(lambda: self.rocking(17) and self.on_green > before or self.rocking(22))
        self.begun = self.secs - 17
        self.goes_back(145)
        self.trim, self.part, self.near, self.rough = 0, "flag", 1, 0.45
        self.call("Keep rocking, the flag is 4 points", "145 yards")
        self.hill()
        self.every(5.5, self.hill)
        yield self.until(lambda: self.rocking(33))
        self.goes_back(160)
        self.part = "turtle"
        yield from self.wakes()
        yield self.until(lambda: self.rocking(51))
        self.goes_back(170)
        self.part = "beam"
        yield from self.cloudy()
        yield self.until(lambda: self.rocking(67))
        self.goes_back(180)
        self.part = "dark"
        self.lamp_out()
        yield self.until(lambda: self.rocking(81))
        yield from self.big_waves()
        yield from self.jumps()
        yield from self.counts()

    def rocking(self, secs):
        """If they have been rocking the boat for so long."""
        return self.secs > self.begun + secs

    def enough(self):
        """So many points are the first star. After a lost round it takes fewer."""
        return FIRST[min(3, self.lost_rounds)]

    def goes_back(self, yards):
        self.yards, self.back_to = yards, FAR[yards]
        self.sound("wave")

    def she_comes(self):
        yield self.until(lambda: self.hers_boat.x < GREEN + self.away + TEE[0] + 6)
        self.girl.say("Hi, Panthers!", 2)
        self.hers = 1.5

    def hill(self):
        """A long hill of water comes through and lifts her, then the green and then him."""
        # none of them hides the turtle while she wakes up
        if self.part in ("flag", "turtle", "beam", "dark") and not 26 < self.secs - self.begun < 35:
            if not self.rocking(21):
                self.host.say("Here comes a wave!", 2)
            one = Actor("b3_mountain", shadow=False, joint="top")
            put(one, 860, 210, ROW["hill"])
            self.hills.append(one)

    def wakes(self):
        """What he has been hitting at all the time is a turtle."""
        self.shake(3, 0.6)
        self.sound("blow")
        self.awake = True
        self.call("It swims! Hit when the ring glows", "160 yards")
        for i in range(7):
            self.burst("drops", (GREEN + random.randint(-120, 100), 206), 8)
            yield 0.15
        self.host.say("The green is a turtle!", 2.6)

    def cloudy(self):
        self.call("Keep rocking, the light shows where", "170 yards")
        for i, one in enumerate(self.clouds):
            self.run(self.rolls_in(one, (120, 196, 262, 60)[i]))
        self.beam = Actor("b3_beam_2", LAMP[0], 4, z=4 - LAMP[1], layer="screen", shadow=False, joint="left", alpha=0)
        self.lit_up = Actor(None, -300, 205, shines=0)
        self.disc = Actor("b3_disc", WALL[0], 4.5, z=4.5 - WALL[1], layer="screen", shadow=False, joint="middle", alpha=0)
        self.shadow_of = Actor("b3_sheep_ready", WALL[0], 5, z=5 - WALL[1], layer="screen", shadow=False, joint="middle", alpha=0)
        yield 1.5
        self.darkness = 0.7
        self.path.alpha = 0
        yield 1
        self.run(self.light_goes())

    def rolls_in(self, one, x):
        one.fast = 0
        one.alpha = 1
        yield one.glide(x, one.y, 3)

    def light_goes(self):
        """The light goes around, and only where it is he sees the green."""
        while self.part == "beam":
            if self.rocking(61):
                yield from self.the_sheep()
                return
            for i in range(50):
                self.light(640 - i * 15, 200, 118)
                yield 0.033
            self.light()
            yield 0.6

    def light(self, x=None, y=0, wide=0):
        """The light of the lighthouse goes there, or away."""
        if not self.beam:
            return
        self.lit_up.shines = wide
        self.beam.alpha = 0 if x is None else 0.7
        if x is None:
            return
        dx, dy = x - LAMP[0], y - LAMP[1]
        far = math.sqrt(dx * dx + dy * dy)
        i = 0
        while i < 4 and far > (LONG[i] + LONG[i + 1]) / 2:
            i += 1
        self.beam.picture = "b3_beam_%d" % i
        self.beam.angle = math.degrees(math.atan2(dy, dx))
        put(self.lit_up, x, y, 0)

    def the_sheep(self):
        """Somebody plays golf up there too, and she hits the lamp."""
        self.light(WALL[0], WALL[1], 100)
        self.shadow_of.alpha, self.disc.alpha = 0.92, 0.9
        self.host.say("There's a sheep in the lighthouse!", 2.4)
        yield 2
        self.shadow_of.picture = "b3_sheep_hit"
        self.sound("golf")
        self.shadow_of.pop(1.1)
        yield 0.35
        self.sound("glass")
        self.burst("sparks", LAMP, 14)
        for i in range(14):
            on = i % 2 == 0 or i % 5 == 0
            self.lamp.alpha = 0.8 if on else 0.1
            self.beam.alpha = 0.7 if on else 0.05
            self.lit_up.shines = 110 if on else 0
            self.shadow_of.alpha = self.disc.alpha = 0.9 if on else 0
            yield 0.05 + 0.02 * (i % 3)
        self.shadow_of.alpha = self.disc.alpha = 0
        self.light()
        yield 0.5
        self.light(GREEN - 40, 190, 130)

    def lamp_out(self):
        self.sound("breaker")
        self.burst("sparks", LAMP, 14)
        self.shake(3, 0.3)
        for one in (self.beam, self.lit_up, self.disc, self.shadow_of):
            one.remove()
        self.beam = None
        self.darkness = 0.8
        self.lamp.alpha = 0
        # only the edges of the waves, so there's something to see when it's dark
        self.edges = [Actor("b3_edge_%d" % i, 320, 1, z=-300, layer="screen", shadow=False, joint="top", alpha=0.45) for i in (1, 2)]
        self.call("Hit it to the balls on the green", "180 yards")

    def big_waves(self):
        """Two waves as high as houses pick up the boats, and he hits everything he has left from up there."""
        self.left_in, self.before = 10, (self.score, self.theirs)
        self.sound("wash")
        self.shake(4, 1.2)
        self.call("No leaning now, hit all ten balls", "10 left")
        for one in self.hills:
            one.remove()
        self.hills = []
        self.darkness = 0.62
        for i in (0, 1):
            self.mountains.append((Actor("b3_mountain", shadow=False, joint="top", flip=i == 1), Actor("b3_mountain_edge", layer="screen", shadow=False, joint="top", flip=i == 1, alpha=0.8)))
        self.wave_at = self.secs
        self.part = "wave"
        yield self.until(lambda: self.secs - self.wave_at > 11 or not self.left_in)
        self.left_in = 0
        self.call("Hold on!")
        yield 0.9
        self.part = "leap"
        yield self.until(lambda: not self.flying, 1.5)


    def jumps(self):
        """The waves fall into the middle, and the turtle comes out of there like a fish, with everything on her back."""
        self.call()
        self.falling = RIDE
        self.raised = 0
        self.sound("wash")
        yield 0.4
        self.sound("splash_big")
        self.shake(8, 0.5)
        self.big_splash("b3_spray", self.green, 270, 170)
        for i, one in enumerate(self.clouds):
            one.fast = -240 if one.x < 330 else 240
        put(self.moon, 330, 108)
        self.darkness = 0.1
        for one in self.edges:
            one.remove()
        self.edges = []
        yield 0.2
        self.leap = 0
        yield 0.35
        self.slow(1.5, speed=0.4)
        yield self.until(lambda: self.leap >= 1, 6)
        self.leap = None
        self.sound("splash_big")
        self.shake(7, 0.5)
        self.big_splash("b3_spray", self.green - 96, 292, 150)
        self.big_splash("b3_spray", self.green + 104, 292, 150, True)
        self.tips, self.rough = 80, 0.3
        yield 0.5
        self.path.alpha, self.path.x = 1, 330
        self.sound("switch")
        self.lamp.alpha = 0.8

    def big_splash(self, picture, x, y, high, flip=False):
        one = Actor(picture, shadow=False, joint="bottom", flip=flip)
        put(one, x, y + high, ROW["hill"] + 1)
        self.run(self.goes_up(one, y, high))

    def goes_up(self, one, y, high):
        for i in range(16):
            put(one, one.x, y + high - high * math.sin(min(1, (i + 1) / 10) * math.pi / 2))
            yield 0.02
        for i in range(14):
            one.alpha = 1 - i / 14
            put(one, one.x, y + i * 7)
            yield 0.03
        one.remove()

    def counts(self):
        """What came down in the dark gets counted now, first hers and then ours."""
        self.part = "count"
        self.call("Who has more points?")
        self.big = [Words(str(self.score), 72, 92, 3, "#a8ffe2"), Words(str(self.theirs), 566, 92, 3, "#ffd98a")]
        yield 0.6
        for ours in (False, True):
            for one, points in [w for w in self.later if w[0].ours == ours]:
                if ours:
                    self.score += points
                    self.big[0].text = str(self.score)
                    self.big[0].pop(1.3)
                    self.sound("right")
                else:
                    self.theirs += points
                    self.big[1].text = str(self.theirs)
                    self.big[1].pop(1.2)
                    self.sound("mark")
                if one in self.lying:
                    one.pop(1.6)
                self.float("+%d" % points, (one.x, one.y - one.z), "good" if ours else "plain")
                yield 0.17
            yield 0.3
        won = self.score - self.theirs
        for i, enough in enumerate((self.score >= self.enough(), won > 0, won >= 28)):
            if enough:
                self.earn(i + 1)
        if won > 0:
            self.sound("win")
            self.burst("confetti", (self.boat.x, 110), 24)
            self.burst("confetti", (self.green, 120), 24)
        yield 1.4
        title = "You beat Sumner!" if won > 0 else "It's a tie!" if won == 0 else "Sumner has more points"
        n = self.on_green
        self.finish(title, "%d to %d" % (self.score, self.theirs), "%d of your balls %s on the green." % (n, "is" if n == 1 else "are"))

    def demo(self):
        self.secs = 19
        for n in range(3):
            for i in range(2 if n else 3):
                yield self.hold("left", 1.1)
                yield self.hold("right", 1.15)
            yield self.until(lambda: self.ball_in <= 0 and self.lit, 3)
            yield self.tap("space")
            yield 0.6
        yield 1

    # ---- his hands

    def leans(self):
        """Where his weight is, -1 is all the way to the back of the boat and 1 all the way to the front."""
        if self.mouse and self.was_mouse and abs(self.mouse[0] - self.was_mouse[0]) > 2:
            self.by_mouse = True
        self.was_mouse, much = self.mouse, 0
        if self.held("left") or self.held("right"):
            self.by_mouse = False
            much = (1 if self.held("right") else 0) - (1 if self.held("left") else 0)
        elif self.by_mouse and self.mouse:
            much = (self.mouse[0] - self.boat.x) / 26
            much = 0 if abs(much) < 0.3 else clamp(much, -1, 1)
        side = (much > 0) - (much < 0)
        if side != self.on_side:
            self.on_side, self.side_since = side, self.secs
        return much

    def press(self, key):
        if key == "space":
            self.hit()

    def click(self, x, y, thing):
        self.by_mouse = True
        self.hit()

    def hit(self):
        if self.over or self.wet > 0 or self.part in ("leap", "count"):
            return
        if self.ball_in > 0:
            # there's no ball yet, and swinging at nothing takes a moment
            self.ball_in = max(self.ball_in, 0.55)
            self.early += 1
            if self.early % 6 == 4 and not self.host.bubble:
                self.host.say("Wait until the next ball is there.", 2)
            return
        self.early = 0
        if self.part == "wave":
            if not self.left_in:
                return
            self.left_in -= 1
            if self.left_in:
                self.call("No leaning now, hit all ten balls", "%d left" % self.left_in)
        self.hits += 1
        self.ball_in = 0.3 if self.part == "wave" else NEXT
        far, self.hit_at = self.reach(), self.secs
        if not self.lit and self.secs - self.lit_at < self.late:
            far = self.lit_reach                       # a moment too late still gets the edge
        self.shot(self.boat, far, "b3_mint")
        self.sound("golf")
        self.sound("whoosh")
        self.freeze(0.04)
        self.burst("sparks", self.boat.spot(*TEE), 4)
        self.pose, self.pose_for = 4, 0.04
        self.tips *= 0.85
        self.boat.tilt *= 0.95

    def poses(self, dt):
        """Which picture of the swing he's in: the club goes up with the boat."""
        self.pose_for -= dt
        if self.pose_for <= 0:
            if self.pose in (4, 5):
                self.pose += 1
                self.pose_for = 0.13 if self.pose == 5 else 0.3
            else:
                need = (self.back_to - CALM) / MORE
                self.pose = 3 if self.tips > 4 and self.boat.tilt > need * 0.2 and self.ball_in <= 0 else 2 if self.ball_in <= 0.2 else 1
                self.pose_for = 0.09
        self.thor.picture = "b3_thor_%d" % self.pose

    # ---- where the ball goes

    def reach(self, tilt=None):
        """How far a ball goes right now."""
        tilt = self.boat.tilt if tilt is None else tilt
        if self.part == "wave":
            return FAR[180] + 5 * tilt
        return max(14, CALM + MORE * tilt)

    def ring_x(self):
        return GREEN - self.away + self.reach()

    def rise(self, far):
        return max(8, 40 + 62 * (far - CALM) / 114) if self.part != "wave" else 34

    def path_of(self, x, y, to, down, rise):
        """How fast it flies off, across and up, and for how many seconds."""
        up = math.sqrt(2 * FALL * rise)
        takes = up / FALL + math.sqrt(2 * max(2, rise + down - y) / FALL)
        return (to - x) / takes, up, takes

    def mouth(self, x):
        """If somebody who comes down there lands in her open mouth."""
        return self.open_for > 0 and abs(x - self.green - MOUTH) < 23

    def ground(self, x):
        if self.mouth(x):
            return self.flat() + 46
        return self.flat() + 3 if abs(x - self.green) <= self.half + 4 else SEA + 1

    def green_at(self, secs):
        """Where the turtle has swum to by then."""
        return GREEN + self.drifts * math.sin(2 * math.pi * (secs - self.begun - 33) / 5)

    def wave_tilt(self, secs):
        return 14 * math.sin(2 * math.pi * (secs - self.wave_at) / (self.turn * 0.74) - 1)

    def swell(self, x):
        """How high the hills of water lift something that swims there."""
        return sum(HIGH * math.exp(-((x - one.x) / 74) ** 2) for one in self.hills)

    def flat(self):
        return FLAT - self.up + self.sunk + 1.5 * math.sin(self.secs * 1.7) - self.swell(self.green)

    def shot(self, boat, far, picture):
        x, y = boat.spot(*TEE)
        to = boat.x + boat.way * (TEE[0] + far)
        self.sends(picture, boat.way > 0, x, y, to, self.ground(to), self.rise(far))

    def sends(self, picture, ours, x, y, to, down, rise):
        ball = Actor(picture, layer="screen", shadow=False, joint="middle")
        ball.ours, ball.x0, ball.y0, ball.flown = ours, x, y, 0
        ball.vx, ball.vy, ball.takes = self.path_of(x, y, to, down, rise)
        ball.trail = Line([(x, y)], "#a8ffe2" if ours else "#ffd27a", 2, layer="screen", alpha=0.55)
        put(ball, x, y, 290)
        self.flying.append(ball)

    # ---- all the time

    def update(self, dt):
        self.secs += dt
        self.ball_in -= dt
        if abs(self.away - self.back_to) > 0.5:
            self.away += clamp(self.back_to - self.away, -26 * dt, 26 * dt)
        self.rocks(dt)
        self.swims(dt)
        self.she(dt)
        self.poses(dt)
        self.places()
        self.flies(dt)
        self.little_things(dt)

    def rocks(self, dt):
        t, boat = self.secs, self.boat
        boat.x = GREEN - self.away - TEE[0]
        if self.part == "wave":
            self.raised = min(1, self.raised + dt * 0.8)
        self.falling = max(0, self.falling - 280 * dt)
        high = soft(self.raised)
        self.sunk = 26 * high if self.part in ("wave", "leap") else 0
        boat.lift = RIDE * high + self.falling
        if self.wet > 0:
            self.wet -= dt
            boat.tilt *= 0.9
            self.tips = 0
        elif self.part == "wave":
            k = min(1, (t - self.wave_at) * 1.6)
            boat.tilt = boat.tilt * (1 - k) + self.wave_tilt(t) * k
            self.tips = 0
        else:
            self.lean += (self.leans() - self.lean) * min(1, dt * 12)
            pull = self.leans_to(t, self.lean, self.tips, self.side_since)
            for one in self.hills:
                off = (boat.x - one.x) / 74
                much = math.exp(-off * off)
                boat.lift += HIGH * much
                pull -= off * much * 3
            self.tips += (self.sway ** 2 * (pull - boat.tilt) - SLOWS * self.tips) * dt
            boat.tilt += self.tips * dt
            if boat.tilt * self.tips < 0 and not self.turned:
                self.turned = True
                if abs(boat.tilt) > 9:
                    self.sound("hull")
                    self.burst("drops", (boat.x + (-66 if boat.tilt > 0 else 66), SEA + 4), 5)
            elif boat.tilt * self.tips > 0:
                self.turned = False
            self.weak = 0 if self.swings() > 0.6 * self.needs() or self.part == "calm" else self.weak + dt
            if self.weak > 6 and not self.host.bubble:
                self.weak = 0
                self.host.say("Lean one way, then the other, like on a swing!", 3)
            if abs(boat.tilt) > OVER:
                if self.part in ("rock", "flag", "turtle", "beam", "dark") and not self.rocking(77):
                    self.falls_in()
                else:
                    # not right before the big wave, or he'd miss it
                    boat.tilt, self.tips = clamp(boat.tilt, -OVER, OVER), self.tips * 0.5
        for one in list(self.hills):
            one.x -= 105 * dt
            if one.x < -240:
                self.hills.remove(one)
                one.remove()

    def leans_to(self, t, lean, tips, since):
        """Which way the water and his weight push the boat."""
        # whoever stays on one side gets balanced out by the other one in the boat, so only rocking does something
        push = PUSH * lean * clamp((self.turn / 2 + 0.6 - t + since) / 0.4, 0, 1)
        # hands are late, so leaning with the boat does more and against it less. when it rocks enough it doesn't get much wilder
        push *= (1.25 if lean * tips < 0 else 0.25) * clamp((self.needs() + 16 - self.swings()) / 8, 0.15, 1)
        if self.part == "calm":
            # nobody rocks it yet, so the ring goes over the green and back by itself, nice and slow
            push -= 9 * math.sin(2 * math.pi * t / 3.4)
        return self.trim - push + self.rough * (1.4 * math.sin(2 * math.pi * t / 2.9) + math.sin(2 * math.pi * t / 1.83 + 1))

    def swings(self):
        """How far the boat rocks to each side."""
        return math.sqrt((self.boat.tilt - self.trim) ** 2 + (self.tips / self.sway) ** 2)

    def needs(self):
        """How far it has to rock, so the ring gets to the flag."""
        return (self.back_to - CALM) / MORE - self.trim

    def falls_in(self):
        """Too much, and he slides out of the boat. He comes back with a fish."""
        self.wet = 2.4
        self.dunks += 1
        self.sound("splash_big")
        self.shake(5, 0.3)
        self.host.say("Lean the other way to calm it down!", 2.4)
        self.run(self.climbs_back(-1 if self.boat.tilt > 0 else 1))

    def climbs_back(self, side):
        x = self.boat.x + side * 90
        self.big_splash("b3_splash_1", x, 236, 80)
        self.thor.alpha = 0
        yield 1
        wet, fish = Actor("b3_thor_8", shadow=False, joint=(62, 119), tint="#a8fff0"), Actor("fish", shadow=False, joint="bottom")
        for i in range(24):
            u = i / 23
            put(wet, x + (self.boat.x - 2 - x) * u, 262 - (76 + self.boat.lift) * u - 60 * math.sin(math.pi * u), ROW["his"] + 0.25)
            put(fish, wet.x, wet.y - wet.z - 62, ROW["his"] + 0.3)
            yield 0.03
        wet.remove()
        self.thor.alpha = 1
        self.sound("plop")
        for i in range(20):
            put(fish, self.boat.x - 2 - side * i * 3, 124 + i * 4 - 40 * math.sin(math.pi * i / 19), ROW["his"] + 0.3)
            fish.angle = i * 18
            yield 0.03
        fish.remove()

    def swims(self, dt):
        """The turtle, and everything that's on her."""
        self.up += ((44 if self.awake else 0) - self.up) * min(1, dt * 1.6)
        self.drifts += ((24 if self.awake and self.leap is None else 0) - self.drifts) * min(1, dt * 0.5)
        self.green = self.green_at(self.secs)
        flat, turn, loose, flap = self.flat(), 2 * math.sin(self.secs * 0.9) if self.awake else 0, 0, 0
        if self.leap is not None:
            self.leap += dt / 1.8
            u = min(1, self.leap)
            flat += 40 - 124 * math.sin(math.pi * u)
            turn = 12 - 26 * u
            loose = 30 * math.sin(math.pi * clamp((u - 0.25) / 0.7, 0, 1))
            flap = 24 * math.sin(u * 16)
        a, green = math.radians(turn), self.green
        c, s = math.cos(a), math.sin(a)

        def on(thing, dx, dy, more=0):
            thing.x = green + dx * c - dy * s
            thing.z = thing.y - flat - dx * s - dy * c
            thing.angle = turn + more
        on(self.turtle, 0, 0)
        on(self.flipper, -39, 88, flap)
        # she looks after the balls, blinks, and opens her mouth from time to time
        up = [b for b in self.flying if b.x < self.green]
        self.nod = 17 + (6 if up else 0) + 2 * math.sin(self.secs * 1.3) if self.awake and self.leap is None else 0
        on(self.head, -57, 81, self.nod)
        self.shaken = max(0, self.shaken - dt)
        self.flag.picture = "b3_flag_%d" % (int(self.secs * 7) % 4)
        on(self.flag, 0, 6, 9 * self.shaken * math.sin(self.secs * 30) if self.shaken else 0)
        if self.near:
            on(self.close, 0, 6)
            self.close.alpha = 0.9
        for one in self.lying:
            dx, dy = one.off, one.deep - loose * one.light
            one.x = green + dx * c - dy * s
            one.z = one.y - flat - dx * s - dy * c
        self.yawn -= dt
        self.open_for -= dt
        self.blink -= dt
        self.full -= dt
        if self.yawn < 0 and self.awake and self.part in ("turtle", "beam"):
            self.yawn, self.open_for = 6, 1.9
        if self.blink < -0.14:
            self.blink = 2 + random.random() * 3
        self.head.picture = "b3_head_full" if self.full > 0 else "b3_head_open" if self.open_for > 0 or self.leap is not None else "b3_head_shut" if self.blink < 0 else "b3_head"

    def gulp(self, ball):
        """Right into her mouth, and she spits it back onto the green."""
        ball.remove()
        self.gulps += 1
        self.open_for, self.full = 0, 0.8
        self.sound("cork_pop")
        self.run(self.spits())

    def spits(self):
        yield 0.75
        self.sound("pop")
        self.sends("b3_mint", True, self.green + MOUTH, self.flat() + 40, self.green_at(self.secs + 1) + random.choice((0, 0, 6, -8)), self.flat(), 60)

    def she(self, dt):
        boat = self.hers_boat
        if self.part != "calm":
            boat.x += clamp(GREEN + self.away + TEE[0] - boat.x, -120 * dt, 120 * dt)
        wave = self.part == "wave"
        need = 13 if wave else (self.away - CALM) / MORE + 4
        boat.tilt += (need * math.sin(2 * math.pi * self.secs / (1.1 if wave else 2.05)) - boat.tilt) * min(1, dt * 9)
        boat.lift = RIDE * soft(self.raised) + self.falling
        boat.lift += self.swell(boat.x)
        self.hers -= dt
        if self.hers < 0 and boat.tilt > need * 0.85 and self.part not in ("calm", "leap", "count"):
            self.hers = 0.7 if wave else 1.6
            # she's good. when she's far ahead she misses a little more, and a little less when she's behind
            misses = 0.19 + 0.04 * min(3, self.lost_rounds) + clamp((self.theirs - self.score) / 150, -0.12, 0.26)
            off = random.randint(56, 80) if random.random() < misses else random.randint(0, 11) if random.random() < 0.36 else random.randint(15, 34)
            off *= random.choice((-1, 1))
            self.shot(boat, self.away - (self.green_at(self.secs + 1) - GREEN) - off, "b3_gold")
            self.hers_club.place[3] = -150
            self.sound("golf")
        self.hers_ball.alpha = 1 if self.hers < 0.7 and self.part != "calm" else 0
        self.hers_club.place[3] += (-80 * max(0, boat.tilt / need) - self.hers_club.place[3]) * min(1, dt * (4 if self.hers > 1.2 else 9))

    def places(self):
        self.ticks += 1
        if self.ticks % 3 == 1:
            self.slow_things()
        boat, hers = self.boat, self.hers_boat
        for (one, edge), b in zip(self.mountains, (boat, hers)):
            y = SEA - 14 - b.lift + 120 * (1 - min(1, b.lift / RIDE))
            put(one, b.x, y)
            put(edge, b.x, y)
            one.alpha = 1 if b.lift > 2 else 0
            edge.alpha = 0.8 * one.alpha
        for one in self.hills:
            put(one, one.x, SEA + 2 - HIGH + 3 * math.sin(self.secs + one.x / 60))
        self.hints()
        self.thor.place[0] = -2 + 10 * self.lean
        self.thor.place[3] = 5 * self.lean
        self.host.place[0] = -48 + 5 * self.lean
        self.lantern.place[3] = boat.tilt * 0.7
        self.hers_lantern.place[3] = hers.tilt * 0.7
        self.ball.alpha = 1 if self.ball_in <= 0 and (self.part != "wave" or self.left_in) else 0
        boat.moves()
        # hers waits far out on the right until it's her turn
        if self.part != "calm" or self.ticks < 3:
            hers.moves()
            self.girl.angle = hers.tilt * 0.8
        self.shows_way()

    def slow_things(self):
        """Water, clouds and what's far away. Nobody sees that these only move twenty times a second."""
        t, dt = self.secs, self.dt * 3
        self.path.picture = "b3_path_%d" % (int(t * 6) % 8)
        drop = 22 * soft(self.raised)
        for i, one in enumerate(self.waves):
            put(one, 320 + (12 + 6 * i) * math.sin(t * (0.35 + 0.1 * i) + i * 2), one.home + 2 * math.sin(t * 1.1 + i) + (drop if i else 0))
        for i, one in enumerate(self.edges):
            put(one, self.waves[i + 1].x, self.waves[i + 1].y - self.waves[i + 1].z)
        for one in self.clouds:
            if one.fast:
                one.x += one.fast * dt
                if one.x > 760 and one.fast < 50:
                    one.x = -120
        for i, one in enumerate(self.lost):
            x, y = one.home
            put(one, x + 5 * math.sin(t * 0.9 + i), y + 2 * math.sin(t * 1.4 + i * 2))
            one.alpha = 0.72 + 0.2 * math.sin(t * 2 + i)
        if self.ferry:
            put(self.ferry, self.ferry.x - 13 * dt, SKY + 9 + math.sin(t))
            if self.ferry.x < -110:
                self.ferry.remove()
                self.ferry = None

    def shows_way(self):
        """The dots in the air and the ring at their end."""
        x0, y0 = self.boat.spot(*TEE)
        far = self.reach()
        to = GREEN - self.away + far
        vx, vy, takes = self.path_of(x0, y0, to, self.ground(to), self.rise(far))
        play = self.part not in ("leap", "count") and self.wet <= 0 and (self.part != "wave" or self.left_in)
        ready = 0 if not play else 1 if self.ball_in <= 0 else 0.35
        # the ring only lights up when a ball hit right now comes down on the green, also when she swims
        self.takes, off = takes, abs(to - self.green_at(self.secs + takes))
        on = self.lit = play and off <= self.half
        if off <= self.half - 4:
            self.lit_at, self.lit_reach = self.secs, far
        if self.ticks % 2:
            looks = "b3_dot_on" if on else "b3_dot"
            for i, dot in enumerate(self.dots):
                u = takes * (i + 1) / 8
                dot.x, dot.z = x0 + vx * u, 280 - y0 + vy * u - FALL * u * u / 2
                dot.picture = looks
                # when it's dark he only sees the first half of the way, and the rest is up to him
                dot.alpha = ready * (0.5 + 0.06 * i) if self.part != "dark" or i < 5 else 0
        put(self.ring, to, self.ground(to) + (3 if on else 0))
        self.ring.picture = "b3_ring_flag" if on and self.near and off <= CLOSE or self.mouth(to) else "b3_ring_on" if on else "b3_ring"
        self.ring.scale = 1.25 if on and ready == 1 else 1
        self.ring.shines = 46 if on else 24
        self.ring.alpha = ready * (0.65 if self.part == "dark" else 1)

    def hints(self):
        """Which way to lean right now, and when to hit. Both get pale when he can do it."""
        part, mouse = self.part, self.by_mouse
        # where the boat will be tipping to when his finger gets there
        soon = self.tips * math.cos(self.sway * 0.2) - (self.boat.tilt - self.trim) * self.sway * math.sin(self.sway * 0.2)
        side = "left" if soon > 0 else "right"
        if side != self.side and self.secs - self.side_at > 0.4:
            self.side, self.side_at = side, self.secs
        show, x = part in ("rock", "flag", "turtle", "beam", "dark") and self.wet <= 0, max(44, self.boat.x - 46)
        good = self.swings() > self.needs() + 3
        for plate, key, at in zip(self.keys, ("left", "right"), (x, x + 92)):
            plate.x, plate.y = at, 264
            plate.show(key if show else None, "Lean", now=key == self.side)
            plate.alpha = 0 if not show else 0.3 if key != self.side else 0.65 if good else 1
            if show and mouse:
                plate.text = "Mouse"
        play = part not in ("leap", "count") and self.wet <= 0 and (part != "wave" or self.left_in)
        help_him = part in ("calm", "wave") or self.in_a_row < 3 or self.secs - self.hit_at > 4
        now = self.lit and self.ball_in <= 0
        # while he learns to rock the boat there's nothing else to look at
        ready = play and help_him and (now or part != "rock" or self.on_green > 2 and self.swings() > self.needs() * 0.6)
        self.space.x, self.space.y = GREEN, 264
        self.space.show("space" if ready else None, "Hit", now=now)
        if ready:
            self.space.alpha = 1 if now else 0.5
            if mouse:
                self.space.text = "Click"

    def says_why(self, x, text):
        """Why a ball got him nothing, and what it cost."""
        words = Words(text, clamp(x, 80, 560), 235, 2, "#ffc4a8", plate=True, layer="screen")
        for i in range(34):
            words.scale = 1.15 if i < 3 else 1
            words.alpha = min(1, (34 - i) / 8)
            yield 0.04
        words.remove()

    def flies(self, dt):
        for ball in list(self.flying):
            ball.flown += dt
            u = min(ball.flown, ball.takes)
            put(ball, ball.x0 + ball.vx * u, ball.y0 - ball.vy * u + FALL * u * u / 2)
            ball.trail.add(ball.x, ball.y - ball.z)
            if ball.flown >= ball.takes:
                self.flying.remove(ball)
                self.lands(ball)

    def lands(self, ball):
        self.run(self.trail_goes(ball.trail))
        if ball.ours and self.mouth(ball.x):
            return self.gulp(ball)
        off = ball.x - self.green
        if abs(off) > self.half:
            return self.sinks(ball, off)
        points = 5 if abs(off) <= HOLE else 4 if self.near and abs(off) <= CLOSE else 3
        if points > 3:
            self.shaken = 0.8
        if ball.ours:
            self.on_green += 1
            self.in_a_row += 1
            self.birdies += points > 3
        if self.part in ("wave", "leap"):
            self.later.append((ball, points))
            self.sound("tap")
        elif ball.ours:
            self.score += points
            if self.score >= self.enough():
                self.earn(1)
            self.float({3: "Par, 3", 4: "Birdie, 4", 5: "Hole in one, 5"}[points], (ball.x, max(112, self.flat() - 14)), "good")
            self.sound("right")
            if points == 5:
                self.sound("ship_horn")
                self.burst("stars", (self.green, self.flat()), 14)
        else:
            self.theirs += points
        if points == 5 and self.part not in ("wave", "leap"):
            return ball.remove()                       # it's in the hole
        self.stays(ball, off)

    def stays(self, ball, off):
        ball.off, ball.deep = off, random.randint(1, 11)
        ball.layer = None
        ball.y = ROW["turtle"] + 0.6 + ball.deep * 0.01
        ball.shines = 15
        ball.light = 0.5 + random.random()
        self.lying.append(ball)
        if len(self.lying) > 12:
            self.lying.pop(0).remove()

    def sinks(self, ball, off):
        self.sound("plop")
        x = ball.x
        self.burst("drops", (x, SEA), 7)
        why, free = "Too far" if off > 0 else "Too short", self.new_to_it or self.part in ("wave", "leap")
        if ball.ours:
            self.in_a_row = 0
            self.run(self.says_why(x, why if free or not self.score else why + "  -1"))
        if not free:
            # a ball in the water costs one more hit, so here it costs a point
            if ball.ours:
                self.score = max(0, self.score - 1)
            else:
                self.theirs = max(0, self.theirs - 1)
        ball.remove()
        one = Actor("b3_deep_mint" if ball.ours else "b3_deep_gold", shadow=False, joint="middle", shines=26)
        put(one, x, SEA + 24 + random.randint(0, 44), 240)
        one.home = x, one.y - one.z
        self.lost.append(one)
        if len(self.lost) > 6:
            self.lost.pop(0).remove()

    def trail_goes(self, trail):
        for i in range(8):
            trail.alpha = 0.55 - i * 0.07
            yield 0.04
        trail.remove()

    def little_things(self, dt):
        """A fish now and then, and a star that falls."""
        self.fish_in -= dt
        if self.fish_in < 0:
            self.fish_in = 4 + random.random() * 4
            self.run(self.fish_jumps(random.randint(150, 520), random.choice((-1, 1))))
        self.star_in -= dt
        if self.star_in < 0:
            self.star_in = 7 + random.random() * 5
            if self.part not in ("beam", "dark", "wave"):
                self.run(self.star_falls(random.randint(230, 560), random.randint(4, 30)))

    def fish_jumps(self, x, way):
        fish = Actor("b3_fish_up", shadow=False, joint="middle", flip=way < 0, shines=22)
        for i in range(26):
            u = i / 25
            put(fish, x + way * 66 * u, 238 - 46 * math.sin(math.pi * u), ROW["near"] + 1)
            fish.picture = "b3_fish_up" if i % 6 < 3 else "b3_fish_down"
            fish.angle = way * (-34 + 74 * u)
            if i == 1:
                self.burst("drops", (x, 236), 5)
            yield 0.033
        self.burst("drops", (x + way * 66, 238), 6)
        fish.remove()

    def star_falls(self, x, y):
        star = Line([(x, y)], "#fff6dc", 1, layer="floor", alpha=0.9)
        star.y = 9
        for i in range(12):
            star.add(x - i * 9, y + i * 4 - 9)
            yield 0.02
        for i in range(10):
            star.alpha = 0.9 - i * 0.09
            yield 0.03
        star.remove()
