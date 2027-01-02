"""Year 2. The last boss isn't fair. He doesn't warn anybody, he does too much at once and he never ends, so Thor changes him and then beats him with the class."""
import math
import random

from minigame import Actor, Game, KeyPlate, Line, Words, clamp, crowd, people

from kraken import Arm, Face, pulls
from places import GILT, QUICK
from pieces import RINGS
from stop import Handle, Stop

people("boy-teal-hat girl-braids boy-backpack")

# where he can run, and how fast
LEFT, RIGHT, FAR, NEAR = 128, 604, 238, 292
RUN = 190
# where the arms come out of the water, and where his head is
ROOTS = ((138, 222), (366, 204))
# the splashes his arms come out of. an arm on the beach begins right behind them, and the water round his head is behind that
WATER = 236
# no arm is ever shorter than this
LONG = 170
# how far each of them can hit
REACH = ((176, 420), (300, 590))
HEAD = (268, 214)
# the white water in front of him begins here, and when he comes up nothing of him is under that
SEA = 216
HEAD_ORDER = 100
CROWN = 104
MATES = ("boy-teal-hat", "girl-braids", "boy-backpack")
# so many hearts are worth one star, two or three. FIRST is also how many he has to take for the first one
FIRST, SECOND, THIRD = NEEDS = (8, 14, 20)
DAWN = 58
# where the row of hearts hangs, right under the line that says what to do
ROW = 84
# and where it hangs in the last fight: on the left under the stars, so nobody who stands on his head is behind it
ASIDE = (44, 68)
IN_A_ROW = 15
# less warning than this is no warning, in tenths of a second
SHORT = 5
# he plays Thor, so the others are a little darker in the last fight
SHADE = "#a3a8c4"
# how fast he runs up an arm, in pieces of the arm a second
UP = 8
# how long a jump on his arm takes
HOP = 0.72
# where he gets on the arm that's a bridge
BRIDGE = (398, 246)


def mix(a, b, k):
    return a + (b - a) * k


def shape(root, pull, tip):
    """How an arm is bent: where it begins, what pulls on its first and on its second half, and where it ends."""
    return (root,) + pulls(root, pull, tip) + (tip,)


def bent(a, b, k):
    """The way from one shape of an arm to another."""
    return tuple((mix(p[0], q[0], k), mix(p[1], q[1], k)) for p, q in zip(a, b))


class Runner:
    """Thor or one of the others on the beach. x and y are on the sand, z is how high he is."""

    def __init__(self, name, x, y):
        self.name = name
        self.x = x
        self.y = y
        self.z = 0
        self.up = 0
        self.flat = 0
        self.spin = 0
        self.slow = 0
        self.shade = None
        # a throw: from, to, how high, how long, how far along
        self.arc = None
        self.body = Actor(name, x, y)

    def jump(self, power=250):
        if self.z <= 0 and not self.flat and not self.arc:
            self.up = power
            self.z = 0.1
            return True

    def fly(self, x, y, z, high, seconds):
        self.arc = [(self.x, self.y, self.z), (x, y, z), high, seconds, 0]

    def step(self, dt, dx=0, dy=0):
        self.slow = max(0, self.slow - dt)
        self.spin = max(0, self.spin - dt)
        if self.arc:
            a, b, high, seconds, gone = self.arc
            gone += dt
            k = min(1, gone / seconds)
            self.arc[4] = gone
            self.x, self.y = mix(a[0], b[0], k), mix(a[1], b[1], k)
            self.z = mix(a[2], b[2], k) + high * 4 * k * (1 - k)
            if k >= 1:
                self.arc = None
                self.up = 0
            return
        if self.flat > 0:
            self.flat -= dt
            if self.flat <= 0:
                self.flat = 0
                self.jump(170)
            return
        fast = RUN * (0.5 if self.slow else 1)
        self.x = clamp(self.x + dx * fast * dt, LEFT, RIGHT)
        self.y = clamp(self.y + dy * fast * 0.7 * dt, FAR, NEAR)
        if self.z > 0:
            self.z += self.up * dt
            self.up -= 760 * dt
            if self.z <= 0:
                self.z = self.up = 0

    def show(self, dx=0):
        one = self.body
        want = "flat-" + self.name if self.flat else self.name
        if one.picture != want:
            one.picture = want
            one.face = None
        one.x, one.y, one.z = self.x, self.y, self.z
        one.angle = -900 * (0.4 - self.spin) if self.spin else 0
        one.tint = "#6a6090" if self.slow else self.shade

    def squash(self, seconds=1.1):
        self.flat = seconds
        self.z = self.up = 0
        self.arc = None


class Ink:
    """One ball of ink on its way to the sand, with its shadow."""

    def __init__(self, game, x, y, late=0, seconds=1.15):
        self.game = game
        self.to = (x, y)
        self.gone = -late
        self.seconds = seconds
        self.back = None
        self.ball = Actor("ink-ball", HEAD[0], y, shadow=False, alpha=0)
        self.spot = Actor("ink-puddle", x, y, layer="floor", shadow=False, alpha=0, scale=0.4)
        self.spot.y = 420
        self.spot.z = 420 - y - 5
        self.hang()

    def hang(self):
        k = clamp(self.gone / self.seconds, 0, 1)
        x, y = self.to
        self.ball.x = mix(HEAD[0], x, k)
        self.ball.y = y
        self.ball.z = mix(y - HEAD[1] + 30, 0, k) + 96 * 4 * k * (1 - k)
        self.ball.angle = 500 * k

    def step(self, dt):
        """True when it's over."""
        self.gone += dt
        if self.gone < 0:
            return False
        self.ball.alpha = 1
        if self.back is not None:
            self.back += dt
            k = min(1, self.back / 0.28)
            a = self.start
            self.ball.x, self.ball.z = mix(a[0], HEAD[0], k), mix(a[1], self.ball.y - HEAD[1] + 52, k) + 40 * k * (1 - k)
            if k >= 1:
                self.game.splat(self)
                return True
            return False
        self.spot.alpha = 0.35 + 0.4 * min(1, self.gone / self.seconds)
        self.hang()
        if self.gone >= self.seconds:
            self.game.lands(self)
            return True
        return False

    def hit(self):
        self.back = 0
        self.start = (self.ball.x, self.ball.z)
        self.spot.alpha = 0

    def remove(self):
        self.ball.remove()
        self.spot.remove()


class Unfair(Game):
    """The last boss of the class's game. Nobody has beaten him, because he isn't fair."""

    title = "The Unfair Boss"
    how = "Nobody can beat this boss because he isn't fair. Change him, and then beat him with your class."
    controls = [("arrows", "run"), ("space", "jump and hit back"), ("e", "hold it to change him"),
                ("mouse", "hold it where he should go, a short click jumps")]
    arrows_by = "click"
    goals = ("Take 8 of his hearts", "Give him 14 hearts and beat him", "Give him 20 hearts and beat him")
    scene = "storm"
    moves = []
    sounds_like = "sea"

    def start(self):
        self.t = 0
        self.eye = 0
        self.warning = 0
        self.ink = 40
        self.full = 999
        self.hearts = 999
        self.taken = 0
        self.flight = None
        self.hero = Runner("thor", 452, 268)
        self.thor = self.hero.body
        self.mates = []
        self.head = Face(HEAD[0], 360, HEAD_ORDER)
        self.head.head.alpha = 0
        self.arms = [Arm(96, False, 14), Arm(98, False, 14)]
        for arm in self.arms:
            arm.fade(0)
        # what each arm is doing: "idle", "warn", "slam", "stuck" or "back", since when, and where it goes
        self.does = [["idle", 0, (320, 262)], ["idle", 0, (420, 262)]]
        # how far his head and his arms are still under water, 0 is all the way up
        self.down = 1
        self.deep = [1, 1]
        # the water around him
        self.foam = []
        for i, (name, x, y) in enumerate((("foam", HEAD[0], 239), ("foam-arm", ROOTS[0][0], ROOTS[0][1] + 31), ("foam-arm", ROOTS[1][0], ROOTS[1][1] + 31))):
            one = Actor(name + "-0", x, WATER + i * 0.1 if i else WATER - 2, shadow=False, alpha=0)
            one.z = one.y - y
            self.foam.append((one, name, x))
        self.rain = Actor("rain-0", 320, 330, layer="air", shadow=False, alpha=0.8)
        self.lamp = Actor(None, 566, 58, shines=60)
        self.bell = Actor("bell", 566, 100, z=42, shadow=False)
        self.glow = Actor(None, HEAD[0], 170, shines=150)
        self.near = Actor(None, 452, 240, shines=70)
        self.aim = Actor(None, 0, 0, shines=0)
        self.black = False
        self.swings = None
        self.rings = [Line([], "#ffe28c", 3, layer="floor") for i in range(2)]
        self.spots = [Actor("spot", 0, 420, layer="floor", shadow=False, alpha=0) for i in range(2)]
        self.bits = []
        self.dawn = None
        self.inks = []
        self.puddles = []
        self.fallen = []
        self.spare = []
        self.tape = []
        self.back = None
        self.climb = None
        self.hump = None
        self.rope = None
        self.free = False
        self.ouch = 0
        self.lit = 0
        self.halt = Stop(self)
        self.wave = None
        self.class_ = crowd("hall", x=92, wide=150, layer="screen")
        self.count = Words("999", 172, ROW + 2, size=2, align="right", alpha=0)
        self.row = []
        self.marks = []
        self.pins = []
        # what he just lost, on his forehead. it's on a plate because he turns red when it hurts
        self.minus = Words("", HEAD[0], 116, size=2, color="#ffe28a", layer="air", plate=True, alpha=0)
        self.minus_at = -9
        self.minus_many = 0
        self.darkness = 0.34
        self.fight = False
        self.bridge = False
        self.dizzy = 0
        self.stuck_for = 2.2
        self.asleep = 0
        self.rope_shown = Line([], "#c98b4a", 5)
        self.jumped = [0, 0, 0, 0]
        # the key he needs next, and the arrow at the arm he can run up
        self.tip = KeyPlate(None, "", self.thor, 0, 0)
        self.foot = Actor(None, 0, 0)
        self.foot_shown = False
        # how well he knows each part. from 3 on the key is only pale
        self.knows = {"light": 0, "arm": 0, "ink": 0, "rope": 0, "bump": 0}
        self.still = 0
        self.waited = 0
        self.line = None

    # ---- what he has to do now

    def learns(self, what, much=1):
        self.knows[what] = clamp(self.knows[what] + much, 0, 4)

    def in_light(self):
        """The arm that's about to hit him, or None."""
        for i in (0, 1):
            what, gone, (x, y) = self.does[i]
            if what == "warn" and abs(self.hero.x - x) < 50 and abs(self.hero.y - y) < 32:
                return i

    def next_key(self):
        """(key, word, what it's about, is it time) for what he should do right now, or None."""
        hero = self.hero
        if self.climb:
            i, s, way = self.climb
            if way or self.hump is None or self.lift or not -1 < s - self.hump < 12:
                return None
            return "space", "Jump", "bump", s - self.hump < 8
        if self.bridge:
            if self.does[1][1] < 0.3:
                return None
            far = BRIDGE[0] - hero.x
            return ("right" if far > 0 else "left") if abs(far) > 50 else "up", "To his arm", "bridge", True
        if self.rope is not None:
            turn = self.rope % 6.283
            return "space", "Jump", "rope", (6.283 - turn) / 6.283 * self.round_ < 0.56 and hero.z <= 0
        if self.fight and 0 < self.dizzy < 50:
            far = HEAD[0] - hero.x
            if abs(far) < 80:
                return "space", "Jump", "head", True
            return "right" if far > 0 else "left", "To his head", "head", True
        i = self.in_light()
        if i is not None:
            x = self.does[i][2][0]
            return "right" if hero.x >= x and x < 545 or x < 190 else "left", "Run", "light", True
        spot = self.way_up()
        if spot:
            dx, dy = spot[0] - hero.x, spot[1] + 6 - hero.y
            key = ("down" if dy > 0 else "up") if abs(dx) < 16 < abs(dy) else "right" if dx > 0 else "left"
            return key, "Up his arm", "arm", True
        balls = [one for one in self.inks if one.back is None and one.gone > 0]
        if balls:
            one = max(balls, key=lambda ball: ball.gone)
            if self.can_hit(one):
                return "space", "Hit it", "ink", True
            far = one.to[0] - hero.x
            if abs(far) > 40:
                return "right" if far > 0 else "left", "Under it", "ink", True
            return "space", "Hit it", "ink", False

    def way_up(self):
        """The spot where he gets on the arm that's lying there, the one that's closest to him."""
        spots = []
        for i in (0, 1):
            if self.does[i][0] == "stuck" and 0.06 < self.does[i][1] < self.stuck_for - 0.3:
                spots += self.arms[i].spots[7:13]
        if spots:
            return min(spots, key=lambda s: abs(s[0] - self.hero.x) + abs(s[1] + 6 - self.hero.y))

    def can_hit(self, ball):
        hero = self.hero
        return ball.back is None and ball.gone > 0.39 * ball.seconds and abs(ball.ball.x - hero.x) < 52 and abs(ball.to[1] - hero.y) < 34 and ball.ball.z < 104

    def hints(self, dt):
        """The key over his head, the arrow at the arm, and the line on top."""
        hero = self.hero
        self.still = 0 if self.arrows != (0, 0) or self.held("space") or self.mouse_down else self.still + dt
        quiet = self.shows or not self.free or self.halt.on or self.waits() or self.back is not None or self.dawn or self.rang
        now = None if quiet or hero.flat or hero.arc else self.next_key()
        if now:
            key, word, what, soon = now
            if self.knows.get(what, 0) >= 3 and self.still < 3:
                # he knows that one
                now = None if not soon or key != "space" and what != "light" else (key, word, False)
            else:
                now = key, word, soon
        if now:
            self.tip.show(now[0], now[1], now=now[2])
        else:
            self.tip.show()
        if self.bridge:
            return
        up = None if quiet or self.climb or hero.arc or self.dizzy or self.knows["arm"] >= 3 and self.still < 3 else self.way_up()
        if up and abs(up[0] - hero.x) < 46:
            # he's nearly there, and it would hang right in front of him
            up = None
        if up:
            self.foot.x, self.foot.y = up[0], up[1] - 4
        if bool(up) != self.foot_shown:
            self.foot_shown = bool(up)
            self.point(self.foot if up else None)
        if self.lesson and not quiet:
            self.say_line("Run up his arm!" if self.climb or self.way_up() else "Get out of the light!" if self.in_light() is not None else "Watch for the light on the sand.")

    def no_line(self):
        """Nothing hangs in front of Thor while he's on the boss's head. He did what the line said anyway."""
        if self.fight:
            self.line = None
            self.call()

    def still_dizzy(self):
        if self.fight and self.dizzy > 0.6 and self.hearts > 1 and self.line is None:
            self.say_line("He's dizzy! Jump on his head!")

    def say_line(self, text):
        if text != self.line:
            self.line = text
            self.call(text)

    # he's learning the arms, and the first light waits for him
    lesson = False
    patient = False
    round_ = 1

    def too_long(self, dt):
        """Somebody who never pulls on anything gets help after a while, so the game always goes on."""
        self.waited = self.waited + dt if self.waits() else 0
        if self.waited > (70 if self.halt.on else 40):
            self.waited = 0
            one = self.halt.handle
            one.value = one.right()
            one.put(one.value)
            if one.high > 40:
                # the hearts are what the stars are for, so he has to pick them himself
                self.class_.say("I'll take %d hearts. Next time you pick." % self.hearts, 2.4)
            else:
                self.class_.say("I'll do that part.", 1.6)

    # ---- what the arms do

    def rear(self, i, k):
        """An arm that reaches back. The longer he warns, the farther back it goes."""
        x, y = ROOTS[i]
        side = (-1, 1)[i]
        s = math.sin(self.t * 2.6 + i * 2)
        return shape((x, y), (x + side * (66 + 50 * k), 96 - 20 * k), (x + side * (30 + 60 * k) + 6 * s, 26 - 10 * k + 5 * s))

    def idle(self, i):
        x, y = ROOTS[i]
        side = (-1, 1)[i]
        s, c = math.sin(self.t * 1.9 + i * 2), math.cos(self.t * 1.4 + i)
        if self.swings is not None:
            # he picks two of them up, and they swing on his arms
            one = self.mates[2 * i]
            k = clamp((self.swings - 0.45) / 0.8, 0, 1)
            k = k * k * (3 - 2 * k)
            s, c = math.sin(self.swings * 3.4 + i * 2), math.cos(self.swings * 6.8)
            return bent(shape((x, y), (x + side * 60, 110), (one.x, one.y - 60)), shape((x, y), (x + side * 76, 70), (x + side * (54 + 34 * s), 74 + 9 * c)), k)
        return shape((x, y), (x + side * (70 + 12 * c), 110), (x + side * 14 + 16 * s, 34 + 8 * c))

    def lying(self, i):
        """An arm on the beach. When he hits close by it goes up in a bow and comes down again, so it's always a long arm."""
        x, y = ROOTS[i]
        tx, ty = self.does[i][2]
        root, first, second, tip = shape((x, y), (mix(x, tx, 0.5), mix(y, ty, 0.35) - 34), (tx, ty))
        side = 1 if tx >= x else -1
        more = max(0, LONG - math.sqrt((tx - x) ** 2 + (ty - y) ** 2))
        return (root, (first[0] - side * more * 0.2, first[1] - more * 0.6), (second[0] + side * more * 0.65, second[1] - more * 0.6), tip)

    turns = 0
    # how often he ran up one
    runs = 0
    thrown = 0

    def swing(self, i, step):
        do, arm = self.does[i], self.arms[i]
        do[1] += step
        what, gone, spot = do
        # a small laptop has enough to do: an arm that only waves moves every second time, and one that lies there doesn't
        self.turns += 1
        if what == "idle" and self.turns % 4 > 1 and not self.deep[i] or what == "stuck" and 0.1 < gone < self.stuck_for and not self.climb:
            return
        drop = self.deep[i] * 190
        order, low = 96 + 2 * i, None
        if what == "idle":
            pose = self.idle(i)
        elif what == "warn":
            pose = bent(self.idle(i), self.rear(i, min(1, self.warning / 1.4)), min(1, gone / 0.18))
            if gone >= self.warning and not self.waits() and not (self.patient and gone < 4 and self.in_light() is not None):
                self.does[i] = ["slam", 0, spot]
        elif what == "slam":
            pose = bent(self.rear(i, min(1, self.warning / 1.4)), self.lying(i), min(1, gone / 0.1) ** 2)
            order, low = spot[1] - 1, WATER - 1
            if gone >= 0.1:
                self.does[i] = ["stuck", 0, spot]
                self.slammed(i)
        elif what == "stuck":
            pose = self.lying(i)
            # the bridge to the lighthouse goes past his head, everything else lies on the sand
            order, low = (HEAD_ORDER + 2, None) if self.bridge and i else (spot[1] - 1, WATER - 1)
            if gone > self.stuck_for and not (self.climb and self.climb[0] == i):
                self.does[i] = ["back", 0, spot]
                self.learns("arm", -1)
        else:
            pose = bent(self.lying(i), self.idle(i), min(1, gone / 0.4))
            if gone >= 0.4:
                self.does[i] = ["idle", 0, spot]
        root, first, second, tip = [(px, py + drop) for px, py in pose]
        arm.bend(root, (first, second), tip, order, low)
        if self.deep[i]:
            # it always comes out of the same spot in the white water, and what's still under that isn't there
            out = [px for px, py, _ in arm.spots if py < ROOTS[i][1]]
            if out:
                far = ROOTS[i][0] - out[0]
                arm.bend((root[0] + far, root[1]), ((first[0] + far, first[1]), (second[0] + far, second[1])), (tip[0] + far, tip[1]), order, low)
            for n, one in enumerate(arm.parts):
                one.alpha = 1 if n and arm.spots[n][1] < ROOTS[i][1] + 8 else 0
        if self.climb and self.climb[0] == i and self.hump is not None:
            # something runs down the arm toward him
            for n, one in enumerate(arm.parts):
                far = abs(n - self.hump)
                if far < 1.6:
                    one.z += 15 * (1 - far / 1.6)

    def aims(self, i, x, y):
        """He's going to hit this spot."""
        self.does[i] = ["warn", 0, (clamp(x, *REACH[i]), clamp(y, 244, 288))]

    def slammed(self, i):
        x, y = self.does[i][2]
        self.shake(8, 0.35)
        self.sound("crate")
        self.burst("dust", (x, y), 16)
        if abs(self.hero.x - x) < 130:
            self.learns("light")
        for one in [self.hero] + self.mates:
            if abs(one.x - x) < 42 and abs(one.y - y) < 26 and one.z < 26 and not one.flat and not one.arc:
                one.squash(1.3 if one is self.hero else 1.0)
                if one is self.hero:
                    self.gets_one_back()
                    self.knows["light"] = 0
                    self.float("Too slow!", (one.x, one.y - 30), "bad")
                self.sound("wrong" if one is self.hero else "drop")

    # ---- the wave

    def color(self, name, x, y):
        """The color runs along him, or at the end the whole night breaks open."""
        self.freeze(0.09)
        self.shake(5, 0.3)
        self.sound("win")
        self.burst("stars", (x, y), 14)

    def paints(self, i):
        for n in range(14):
            self.after(0.04 * n, self.arms[i].paint, n)

    def morning(self):
        """Behind the storm there's the same beach in the sun."""
        self.dawn = 0.001
        for one in self.mates:
            one.shade = None
        self.scene_ = Actor("morning", 320, 342, layer="floor", shadow=False)
        for n, (ring, x, y) in enumerate(RINGS["storm"]):
            one = Actor("storm-r%d" % n, x, 400 + ring, layer="floor", shadow=False)
            one.z = 400 + ring - y
            self.bits.append([one, 0.03 + ring * 44 / 330, False])
        self.shake(9, 0.8)
        self.darkness = 0
        self.bell.flash()
        for one in (self.lamp, self.glow, self.near):
            one.shines = 0
        self.rain.alpha = 0

    def spread(self, dt):
        if not self.dawn:
            return
        self.dawn += dt
        if self.dawn > 0.5:
            for one, name, x in self.foam:
                one.picture = "%s-day-%d" % (name, int(self.t * 3) % 3)
        for bit in list(self.bits):
            one, at, lit = bit
            if self.dawn < at:
                continue
            if not lit:
                bit[2] = True
                one.picture = one.picture.replace("-r", "-g")
                one.scale = 2
            k = (self.dawn - at) / GILT
            one.alpha = 1 if k < 0.35 else max(0, 1 - (k - 0.35) / 0.65)
            if k >= 1:
                one.remove()
                self.bits.remove(bit)

    shows = False

    def demo(self):
        """The light, the arm, up on it and onto his head."""
        self.shows = True
        self.warning = 0.9
        hero = self.hero
        hero.x = 330
        yield self.until(lambda: self.here)
        while True:
            self.aims(0, hero.x - 6, hero.y)
            yield 0.3
            self.hold("right", 0.45)
            yield self.until(lambda: self.does[0][0] == "stuck", 3)
            yield 0.25
            self.hold("left", 0.6)
            yield self.until(lambda: self.climb, 2)
            yield self.until(lambda: self.climb and self.hump is not None and self.climb[1] - self.hump < 3.6, 2)
            self.hold("space", 0.2)
            yield self.until(lambda: not self.climb and not hero.arc, 3)
            yield 0.6
            self.hold("left", 0.4)
            yield self.until(lambda: self.does[0][0] == "idle", 3)
            yield 0.4

    # ---- the story

    def play(self):
        yield from self.rises()
        if self.shows:
            return
        yield from self.no_warning()
        yield from self.arms_go()
        yield from self.too_much()
        yield from self.never_ends()
        yield from self.together()

    here = False

    def rises(self):
        """The sea shoots up in the lightning, and he comes out of it, first his head and then his arms."""
        self.free = True
        self.lightning()
        yield 0.12
        self.sound("splash_big")
        self.shake(7, 1)
        jet = Actor("splash-0", HEAD[0], 200, z=-42, shadow=False)
        foam, up = self.foam[0][0], self.foam[0][0].z
        foam.alpha = 1
        gone = spray = 0
        while gone < 1.2:
            yield
            gone += self.dt
            # the water goes up fast and comes down again, and he comes up right in it
            n = int(gone / 0.05) if gone < 0.36 else 4 - int((gone - 0.36) / 0.1)
            jet.picture = "splash-%d" % clamp(n, 0, 4)
            jet.alpha = clamp((0.92 - gone) / 0.16, 0, 1)
            foam.z = up + 9 * math.sin(math.pi * min(1, gone / 0.9))
            self.down = max(0.001, (1 - clamp((gone - 0.08) / 0.75, 0, 1)) ** 2)
            self.head.y = HEAD[1] + 132 * self.down
            for i in (0, 1):
                k = clamp((gone - 0.45 - 0.18 * i) / 0.45, 0, 1)
                white = self.foam[1 + i][0]
                if k and not white.alpha:
                    white.alpha = 1
                    self.sound("splash")
                    self.burst("drops", (ROOTS[i][0], ROOTS[i][1] - 10), 16)
                self.deep[i] = max(0.001, (1 - k) ** 2)
            spray -= self.dt
            if spray < 0 and gone < 0.8:
                spray = 0.09
                for x in (-92, 92):
                    self.burst("drops", (HEAD[0] + x * random.uniform(0.5, 1), 206), 6)
        jet.remove()
        foam.z = up
        self.down = 0
        self.deep = [0, 0]
        for arm in self.arms:
            arm.fade(1)
            # the first piece is always under water
            arm.parts[0].alpha = 0
        self.here = True
        self.call("Beat the last boss!")
        yield 0.9

    def lightning(self):
        # first the dark over everything goes away, or the bright clouds would only get gray
        self.lit = 0.54
        self.after(0.1, self.sound, "thunder")

    def no_warning(self):
        """Bam. Nobody can see that coming."""
        halt = self.halt
        x, y = self.hero.x, self.hero.y
        self.does[1] = ["slam", 0, (x, y)]
        self.lightning()
        yield 0.14
        self.hero.squash(9)
        self.class_.say("That's not fair!", 1.8)
        yield 1.15
        yield from self.rewind(1.0, "Give him a longer warning.", "If it's short, your hits take more hearts.")
        self.does[1] = ["warn", 0, (x, y)]
        self.warning = 0
        halt.handle = Handle(0, 0, 20, "x", lambda: (432, 150), self.warn, self.how_long, tap=1, fast=13, px=9,
                             needed=lambda: self.warning < SHORT / 10, right=lambda: 8)
        halt.handle.good = lambda: self.warning >= SHORT / 10
        # the world waits for him
        self.wait_for = lambda: self.warning < SHORT / 10
        yield self.until(lambda: self.warning >= SHORT / 10 and not halt.on)
        self.does[1][1] = 0
        # this first time the arm waits until he's out of there
        self.patient = self.lesson = True
        self.stuck_for = 9
        yield self.until(lambda: self.does[1][0] == "stuck")
        self.patient = False

    def how_long(self, value):
        """The sign on his warning."""
        n = int(value + 0.5)
        return "%.1f s, %s" % (n / 10, "too short" if n < SHORT else "hard for you" if n <= 6 else "good" if n <= 10 else "easy for you")

    def warn(self, value):
        self.warning = int(value + 0.5) / 10

    def worth(self):
        """The less he warns, the more a hit counts."""
        return self.counts(self.warning)

    def counts(self, warning):
        return 4 if warning <= 0.6 else 3 if warning <= 1 else 2

    def rewind(self, seconds, line, sub=None):
        """The game runs backward: the rain goes up, the arm goes up, and he pops up again."""
        self.back = len(self.tape) - 1
        self.sound("whoosh")
        end = max(0, self.back - int(seconds * 60) - 80)
        while self.back > end:
            yield
            self.back -= 2
            self.play_back(max(0, self.back))
        self.back = None
        self.hero.flat = 0
        self.hero.arc = None
        self.hero.z = 0
        self.call(line, sub)

    def play_back(self, n):
        hero, poses, drop = self.tape[n]
        self.hero.x, self.hero.y, self.hero.z, self.hero.flat = hero
        for arm, (pose, order, low) in zip(self.arms, poses):
            arm.bend(pose[0], pose[1], pose[2], order, low)
        self.hero.show()
        self.t -= 2 / 60

    def arms_go(self):
        """Left, right, and then both at once."""
        turn = 0
        since = self.t
        while self.t - since < 24 and turn < 4:
            side = turn % 2
            if turn == 3:
                self.aims(0, self.hero.x - 70, self.hero.y)
                self.aims(1, self.hero.x + 50, self.hero.y)
                side = 1
            elif turn:
                self.aims(side, self.hero.x, self.hero.y)
            yield self.until(lambda: self.does[side][0] == "stuck", 4)
            if not turn:
                # the first one stays down until he's on it
                yield self.until(lambda: self.climb, 8)
                self.stuck_for = 2.4
            yield self.until(lambda: self.does[side][0] == "idle", 5)
            yield self.until(lambda: not self.climb and not self.hero.arc and not self.hero.flat, 3)
            yield 0.35
            turn += 1
        self.lesson = False
        self.line = None

    def too_much(self):
        """So much ink that nobody sees anything."""
        halt = self.halt
        self.sleepy = False
        self.call()
        while True:
            gone = 0
            while gone < 0.6:
                yield
                gone += self.dt
                self.head.head.scale = 1 + 0.12 * min(1, gone / 0.5)
            self.head.head.scale = 1
            self.sound("splash")
            self.darkness = 1
            self.black = True
            self.lamp.shines = 0
            self.class_.say("I can't see anything!", 1.6)
            yield 1.5
            yield from self.rewind(0.6, "That's too much ink. Take some away.")
            self.darkness = 0.34
            self.black = False
            self.volley(40, 0)
            for one in self.inks:
                one.gone = 0.25 + 0.6 * random.random()
                one.ball.alpha = 1
                one.spot.alpha = 0.3
                one.hang()
            halt.handle = Handle(40, 1, 40, "x", lambda: (268, 246), self.less, self.how_much, tap=1, fast=26, px=6,
                                 needed=lambda: self.ink > 12, right=lambda: 6)
            halt.handle.good = lambda: 3 < self.ink <= 12
            self.wait_for = lambda: self.ink > 12
            while True:
                yield self.until(lambda: self.ink <= 12 and not halt.on)
                if self.ink > 3:
                    break
                self.asleep = 1.6
                self.class_.say("Now it's boring.", 1.5)
                yield 1.6
                halt.handle.value = self.ink = 13
                self.less(13)
            break
        self.call("Hit the ink back at him!")
        for one in self.inks:
            one.remove()
        self.inks = []
        self.flies = 1.5
        self.volley(self.ink, 0.6)
        yield 0.8
        yield self.until(lambda: not self.inks, 16)
        yield 0.3

    # how long a ball of ink is in the air
    flies = 1.15

    def how_much(self, value):
        n = int(value + 0.5)
        return "%d ball%s, %s" % (n, "" if n == 1 else "s", "too many" if n > 12 else "good" if n > 3 else "too few")

    def less(self, value):
        self.ink = int(value + 0.5)
        while len(self.inks) > self.ink:
            one = self.inks.pop()
            self.burst("smoke", (one.ball.x, one.ball.y - one.ball.z), 3)
            one.remove()

    def volley(self, many, late=0.42):
        """He spits, one ball after the other, always close to where Thor is."""
        for n in range(many):
            if late:
                self.after(late * n, self.spit)
            else:
                self.inks.append(Ink(self, random.uniform(170, 590), random.uniform(246, 288)))

    def spit(self):
        if self.over or self.dawn:
            return
        hero = self.hero
        self.sound("pop")
        self.head.head.pop(1.05)
        # next to him and never on him, so he has to run to it. close to the end of the beach it's the other side
        far = random.uniform(30, 105)
        x = hero.x + random.choice((-1, 1)) * far
        x = 2 * hero.x - x if not 170 <= x <= 590 else x
        self.inks.append(Ink(self, clamp(x, 170, 590), clamp(hero.y + random.uniform(-16, 16), 246, 288), seconds=self.flies))

    def lands(self, ink):
        x, y = ink.to
        self.sound("splash")
        self.learns("ink", -1)
        self.burst("drops", (x, y - 4), 6)
        up = Actor("ink-splash", x, y, shadow=False)
        up.pop(1.15)
        self.after(0.26, up.remove)
        spot = Actor("ink-puddle", x, y, layer="floor", shadow=False)
        spot.y = 420
        spot.z = 420 - y - 8
        self.puddles.append([spot, x, y, 5])
        for one in [self.hero] + self.mates:
            if abs(one.x - x) < 24 and abs(one.y - y) < 18 and one.z < 20 and not one.flat:
                one.slow = 1.4

    def splat(self, ink):
        """Right in his face."""
        self.sound("splash_big")
        self.loses(1, HEAD[0], 150)
        spot = Actor("ink-face", HEAD[0] + random.uniform(-26, 26), 101, shadow=False, scale=0.8)
        spot.z = 101 - 198
        spot.pop(1.2)
        self.after(0.9, spot.remove)
        if not self.head.ready:
            self.head.paint()
            self.color("head", HEAD[0], 160)

    def never_ends(self):
        """He has 999 hearts."""
        halt = self.halt
        self.count.alpha = 1
        self.row = [Actor("heart", *self.place(i), layer="screen", shadow=False) for i in range(32)]
        self.marks = [Actor("goal-star", self.row[need - 1].x, ROW - 14, layer="screen", shadow=False) for need in NEEDS]
        self.pins = [[need - 1, need - 1, 0] for need in NEEDS]
        self.class_.say("That takes forever!", 2)
        self.call("How many hearts should he have?", "More hearts give you more stars.")
        self.free = True
        halt.handle = Handle(self.hearts, 1, self.hearts, "x", lambda: (360, 122), self.fewer, self.priced, tap=1, fast=700, px=0.8,
                             needed=lambda: self.hearts > 30, right=lambda: FIRST - 1)
        halt.handle.grows = 40
        halt.handle.good = lambda: FIRST <= self.hearts <= 30
        self.wait_for = lambda: self.hearts > 30
        yield self.until(lambda: self.hearts <= 30 and not halt.on)
        self.full = self.hearts
        self.taken = 0
        halt.handle = None
        self.wait_for = None
        self.show_hearts()
        yield from self.stars_move()

    def priced(self, value):
        """The sign on the row: how many hearts, and what they're worth."""
        many = int(value + 0.5)
        stars = sum(many >= need for need in NEEDS)
        return "%d heart%s" % (many, "" if many == 1 else "s") + (", %s" % ("no star", "1 star", "2 stars", "3 stars")[stars] if many < 100 else "")

    # how far the row is on its way to the left, and the stars on theirs to the hearts they're for
    aside = 0
    moved = 0

    def place(self, i):
        """Where heart number i hangs right now."""
        k = self.aside * self.aside * (3 - 2 * self.aside)
        return mix(190 + 14.5 * i, ASIDE[0] + 13 * (i % IN_A_ROW), k), mix(ROW, ASIDE[1] + 28 * (i // IN_A_ROW), k)

    def stars_move(self):
        """Each star goes to the heart it's for: one where the eighth is gone, the others on his very last heart."""
        pins, marks = [], []
        for i, (one, need) in enumerate(zip(self.marks, NEEDS)):
            if self.full < need:
                one.gone or one.remove()
            else:
                marks.append(one)
                pins.append([need - 1, self.full - FIRST if not i else 0, (0, -8, 8)[i] * (self.full >= THIRD)])
        self.marks, self.pins = marks, pins
        yield from self.row_goes(1)

    def row_goes(self, to):
        """The whole row goes to the left for the fight, or back to the middle."""
        start, gone = self.aside, 0
        while gone < 0.5:
            yield
            gone += self.dt
            self.aside = mix(start, to, min(1, gone / 0.5))
            self.moved = max(self.moved, self.aside)
            for i, heart in enumerate(self.row):
                heart.x, heart.y = self.place(i)
            for one, (old, new, x) in zip(self.marks, self.pins):
                a, b = self.place(old), self.place(new)
                one.x, one.y = mix(a[0], b[0] + x, self.moved), mix(a[1], b[1], self.moved) - 14
            x, y = self.place(0)
            self.count.x, self.count.y = x - mix(18, 14, self.aside), y + 2

    def fewer(self, value):
        now = int(value + 0.5)
        if now < self.hearts:
            if now >= len(self.row) and self.time - self.fell > 0.06:
                self.fell = self.time
                self.falls_out(random.uniform(200, 630))
            for one in self.row[now:self.hearts]:
                self.falls_out(one.x)
        self.hearts = now
        # slowly at the end, so he can pick
        self.halt.handle.fast = 11 if now < 42 else 700
        self.show_hearts()

    fell = 0

    def falls_out(self, x):
        """A heart falls out of the row, behind the sign and down onto the beach."""
        if len(self.fallen) > 25:
            return
        one = self.spare.pop() if self.spare else Actor("heart", x, 260, shadow=False)
        one.x, one.y, one.alpha = x, random.uniform(244, 294), 1
        one.z = one.y - ROW
        self.fallen.append([one, random.uniform(-50, 50), random.uniform(20, 130), 0])

    def hearts_fall(self, dt):
        for row in list(self.fallen):
            one = row[0]
            row[3] += dt
            if row[2] is not None:
                row[2] -= 560 * dt
                one.x += row[1] * dt
                high = one.z + row[2] * dt
                if high < 0:
                    # it bounces once or twice, and then it lies there
                    high = 0
                    row[1] *= 0.5
                    row[2] = -0.42 * row[2] if row[2] < -90 else None
                one.z = high
            if row[3] > 1.3:
                one.alpha = max(0, (1.6 - row[3]) / 0.3)
                if row[3] > 1.6:
                    self.fallen.remove(row)
                    self.spare.append(one)

    def gets_one_back(self):
        """Every time Thor gets squashed the kraken feels better. He never has more hearts than in the beginning, and at the end he's too tired for it."""
        if self.fight and 5 < self.hearts < self.full:
            self.hearts += 1
            x, y = self.place(len(self.row))
            self.row.append(Actor("heart", x, y, layer="screen", shadow=False))
            self.float("+1 heart", (x, y + 22), "bad")
            self.show_hearts()

    def show_hearts(self):
        self.count.text = str(self.hearts)
        if self.fight or self.wait_for is None:
            while len(self.row) > self.hearts:
                self.row.pop().remove()
        for i, heart in enumerate(self.row):
            heart.alpha = 1 if i < self.hearts else 0
        if self.wait_for is not None:
            # a star he can't get any more is only a shadow
            for one, need in zip(self.marks, NEEDS):
                one.tint = None if self.hearts >= need else "#3c4668"

    def says_minus(self, many):
        """When two of them get him at nearly the same moment it's one number."""
        self.minus_many = many + (self.minus_many if self.time - self.minus_at < 0.8 else 0)
        self.minus_at = self.time
        self.minus.text = "-%d heart%s" % (self.minus_many, "" if self.minus_many == 1 else "s")

    def loses(self, many, x, y):
        """Somebody got him."""
        many = min(many, self.hearts - 1) if self.fight else many
        self.hearts -= many
        self.taken += many
        if self.fight and self.taken >= FIRST and self.stars_ < 1:
            self.stars_ = 1
            # a moment later, because the sign for it hangs right where Thor is on his head
            self.after(0.7, self.earn, 1)
            if self.marks:
                one = self.marks.pop(0)
                self.pins.pop(0)
                self.burst("stars", (one.x, one.y - 6), 10)
                one.remove()
        self.burst("hearts" if many else "stars", (x, y), 5 + 2 * many)
        if many:
            self.says_minus(many)
        self.show_hearts()

    def bonk(self, who, many):
        """With both feet on his head."""
        self.sound("crate")
        self.sound("right")
        self.ouch = 0.8
        if who is self.hero:
            self.thrown = max(0, self.thrown - 1)
        self.head.ouch(True)
        self.shake(6, 0.25)
        self.freeze(0.06)
        self.burst("stars", (HEAD[0], CROWN), 10)
        self.loses(many, HEAD[0], CROWN - 6)
        who.fly(random.uniform(400, 500) if not self.shows else 400, random.uniform(254, 276), 0, 60, 0.6)

    # ---- everybody together

    stars_ = 0

    def together(self):
        """The three jump in. He does everything Thor gave him, in an order you can learn."""
        self.class_.remove()
        for i, name in enumerate(MATES):
            one = Runner(name, 70 + 34 * i, 292)
            one.z = -60
            one.fly(330 + 62 * i, 252 + 14 * i, 0, 130, 0.7)
            one.n = i
            one.wants = None
            one.shade = SHADE
            self.mates.append(one)
            self.sound("whoosh")
            yield 0.15
        yield 0.6
        self.head.paint()
        for i in (0, 1):
            self.paints(i)
        self.fight = True
        self.taken = 0
        self.call("Beat him before the sun comes up!")
        lost = min(3, self.lost_rounds)
        # whoever lost here has a longer night, and his arms and his ink are slower
        self.clock = DAWN + 8 * lost
        self.quick = 1 - 0.1 * lost
        self.flies = 1.15 + 0.15 * lost
        yield 1.6
        while self.hearts > 1:
            for part in (self.hit_left, self.hit_right, self.some_ink, self.skip_rope):
                yield from part()
                if self.hearts <= 1:
                    break
            self.quick = min(1.4, self.quick + (0.1 if not lost else 0.05))
        yield from self.last_heart()

    def one_arm(self, side):
        x, y = self.hero.x, self.hero.y
        if random.random() < 0.4:
            who = random.choice(self.mates)
            x, y = mix(x, who.x, 0.5), who.y
        self.stuck_for = 2 / self.quick
        self.say_line("Dodge his arm, then run up it!")
        self.aims(side, x, y)
        yield self.until(lambda: self.does[side][0] == "idle", 6)
        yield self.until(lambda: not self.climb and not self.hero.arc, 2)
        yield 0.15

    def hit_left(self):
        yield from self.one_arm(0)

    def hit_right(self):
        yield from self.one_arm(1)

    def some_ink(self):
        self.say_line("Hit the ink back at him!")
        self.volley(self.ink, 0.38 / self.quick)
        yield 0.5
        yield self.until(lambda: not self.inks, 9)

    def skip_rope(self):
        """He swings a rope, faster and faster, until he's all tangled up."""
        self.say_line("Jump over the rope!")
        self.jumped = [0, 0, 0, 0]
        self.rope = 3.14
        every = [1.25, 1.1, 0.95, 0.82]
        for n in range(4):
            seconds = self.round_ = every[n] / self.quick
            start, gone = self.rope, 0
            while gone < seconds:
                yield
                gone += self.dt * self.halt.flow
                self.rope = start + 6.283 * min(1, gone / seconds)
                if self.hearts <= 1:
                    self.rope = None
                    self.rope_shown.points = []
                    return
        self.rope = None
        self.rope_shown.points = []
        self.dizzy = 3.2
        self.say_line("He's dizzy! Jump on his head!")
        self.does = [["stuck", 0, (300, 270)], ["stuck", 0, (470, 268)]]
        self.stuck_for = 3.2
        self.sound("crate")
        self.shake(5, 0.3)
        # they only follow him when he jumped too
        made = [m for m in self.mates if self.jumped[0] >= 2 and self.jumped[m.n + 1] >= 2 and not m.flat]
        for one in made:
            yield 0.24
            if self.hearts <= 1:
                break
            one.fly(HEAD[0] + 24 * (one.n - 1), 262, 262 - CROWN, 90, 0.42)
            self.after(0.42, self.bonk, one, 1)
        yield self.until(lambda: self.dizzy <= 0 and not self.climb, 4.6)

    def last_heart(self):
        """One heart is left. An arm falls across to the lighthouse, and up there is a bell."""
        self.clock = None
        self.bridge = True
        for one in self.inks:
            one.remove()
        self.inks = []
        self.rope = None
        self.rope_shown.points = []
        self.call("Run up his arm and ring the bell!")
        self.dizzy = 99
        self.does[0] = ["idle", 0, (300, 262)]
        self.does[1] = ["stuck", 0, (538, 92)]
        # this one stays down until somebody rang the bell
        self.stuck_for = 99
        self.sound("hull")
        self.shake(6, 0.4)
        yield self.until(lambda: self.climb is None and self.hero.arc is None, 3)
        self.start_here = Actor(None, BRIDGE[0], BRIDGE[1] - 26)
        self.point(self.start_here)
        yield self.until(lambda: self.rang or self.climb, 14)
        self.point(None)
        if not self.rang and not self.climb:
            self.hops_on()
        yield self.until(lambda: self.rang, 6)
        self.hearts = 0
        self.taken = self.full
        self.show_hearts()
        self.count.alpha = 0
        yield from self.sunrise(True)

    rang = False

    def sunrise(self, won):
        self.sound("bell") if won else None
        self.freeze(0.16)
        if self.stars_:
            self.earn(1)
        self.fight = False
        self.call("You beat him!" if won else "The sun is up. He goes home.", seconds=4)
        self.color("sun", 560, 70)
        self.morning()
        self.dizzy = 0
        self.bridge = False
        self.does = [["back", 0, (300, 262)], ["back", 0, (420, 262)]]
        if not won:
            # one of the three swings on his left arm now, right where the hearts are
            self.run(self.row_goes(0))
        if won:
            for one in self.marks:
                self.burst("stars", (one.x, one.y - 6), 10)
                one.remove()
            self.marks = []
            for n, need in enumerate(NEEDS, 1):
                if self.full >= need and self.stars_ < n:
                    self.stars_ = n
                    self.earn(n)
        yield 1.1
        if won:
            crown = Actor("crown", HEAD[0], 103, z=260, shadow=False, angle=-20)
            gone = 0
            while gone < 0.5:
                yield
                gone += self.dt
                k = min(1, gone / 0.5)
                crown.z = mix(260, -6, k * k)
                crown.angle = -20 + 12 * k
            self.crown = crown
            self.sound("trophy")
            self.burst("stars", (HEAD[0], 90), 10)
        self.cheer([m.body for m in self.mates], 3)
        if self.mates:
            self.swings = 0
        if self.mates:
            self.mates[1].body.say("That was so close!" if won else "Can we try again?", 2.4)
        yield 3.2
        if won:
            self.finish("You beat the boss!", "He had %d hearts." % self.full)
        else:
            self.finish("The sun is up!", "You took %d of his hearts." % self.taken)

    crown = None

    def time_up(self):
        self.clock = None
        if self.fight and self.hearts > 1:
            for story in list(self._scripts):
                self.cancel(story[0])
            self.inks_gone()
            self.run(self.sunrise(False))

    def inks_gone(self):
        for one in self.inks:
            one.remove()
        self.inks = []
        self.rope = None
        self.rope_shown.points = []
        self.climb = None

    # ---- his hands

    def can_stop(self):
        return self.back is None and not self.dawn

    def stopped(self, on):
        pass

    def press(self, key):
        if self.halt.press(key):
            return
        if key == "space" and self.free:
            self.leaps()

    def click(self, x, y, thing):
        if self.halt.click(x, y):
            return
        self.clicked_at = self.time

    clicked_at = -9

    def leaps(self):
        """Space jumps, and when a ball of ink is close he spins and hits it back with his tail."""
        hero = self.hero
        if self.puffs() or self.useless():
            return
        if self.climb:
            if self.climb[2] == 0 and self.lift == 0:
                self.lift = 0.001
                self.sound("whoosh")
            return
        if 0 < self.dizzy < 50 and self.fight and self.hearts > 1 and not hero.arc and not hero.flat and abs(hero.x - HEAD[0]) < 84:
            # while he's dizzy one jump next to his head is enough. his friends do it the same way
            self.leapt = self.time
            self.sound("whoosh")
            hero.fly(HEAD[0], 262, 262 - CROWN, 90, 0.42)
            self.no_line()
            self.after(0.42, self.bonk, hero, self.worth())
            self.after(1, self.still_dizzy)
            return
        near = [i for i in self.inks if self.can_hit(i)]
        if self.inks and self.time - self.missed_at < 0.7:
            # he just swung at nothing
            near = []
        elif near and not hero.flat:
            self.missed_at = -9
        elif self.inks:
            self.missed_at = self.time
        if near and not hero.flat:
            near[0].hit()
            self.learns("ink", 2)
            hero.spin = 0.4
            self.sound("racket")
            self.burst("stars", (near[0].ball.x, near[0].ball.y - near[0].ball.z), 5)
        if hero.jump():
            self.leapt = self.time
            self.sound("whoosh")

    # how many times in a row he pressed Space for nothing. it goes away by itself in a few seconds
    wild = 0
    puffed = -9

    def puffs(self):
        """Somebody who only hits the key all the time is out of breath, and then he can't jump or run up an arm."""
        if self.wild < 4:
            return False
        self.wild = min(6, self.wild + 0.5)
        if self.time - self.puffed > 2:
            self.puffed = self.time
            self.float("Out of breath!", (self.hero.x, self.hero.y - self.hero.z - 60), "bad")
        return True

    def useless(self):
        """Counts a jump nobody needs. The jump itself still happens, only not the one too many."""
        hero = self.hero
        if self.bridge or hero.flat or self.climb and self.hump is not None or any(self.can_hit(one) for one in self.inks):
            return False
        if self.rope is not None:
            # in the air already, or the rope is still far away
            self.wild += 1 if hero.z > 0 else 0.5 if (6.283 - self.rope % 6.283) / 6.283 * self.round_ > 0.85 else 0
        elif not self.dizzy or not hero.arc and abs(hero.x - HEAD[0]) >= 84:
            self.wild += 0.5 if self.inks or self.dizzy else 1
        return self.puffs()

    lift = 0
    leapt = -9
    missed_at = -9
    leaves = 1.2

    def ways(self):
        """Which way he wants to go."""
        if not self.free or self.halt.on:
            return 0, 0
        if self.arrows != (0, 0):
            return self.arrows
        if self.mouse_down and self.mouse and not self.halt.mouse and self.time - self.clicked_at > 0.13:
            dx, dy = self.mouse[0] - self.hero.x, self.mouse[1] - self.hero.y
            far = math.sqrt(dx * dx + dy * dy)
            if far > 10:
                return dx / far, dy / far
        return 0, 0

    # ---- every step

    wait_for = None
    bent = None

    def waits(self):
        """The game stands still until he changed something."""
        return self.wait_for is not None and self.halt.handle is not None and self.back is None and self.wait_for()

    def update(self, dt):
        halt, hero = self.halt, self.hero
        halt.lazy = 0 if self.waits() else 1
        if not self.mouse_down and self.clicked_at > 0 and self.time - self.clicked_at < 0.2 and self.free and not halt.on:
            self.clicked_at = -9
            self.leaps()
        halt.step(dt)
        step = 0 if self.back is not None else dt * halt.flow
        self.t += step
        self.wild = max(0, self.wild - 0.4 * dt)
        self.minus.alpha = clamp((1.3 - self.time + self.minus_at) / 0.3, 0, 1)
        if step and self.back is None:
            dx, dy = self.ways()
            if self.climb:
                self.climbs(step)
            else:
                hero.step(step, dx, dy)
                # and whoever stands there already when the bridge comes down doesn't have to run anywhere
                if dx or dy or self.bridge and self.does[1][1] > 0.8:
                    self.mounts()
            if self.back is None and not self.dawn or self.dawn:
                for i in (0, 1):
                    self.swing(i, step)
            for one in list(self.inks):
                if one.step(step):
                    self.inks.remove(one)
                    one.remove()
            for row in list(self.puddles):
                row[3] -= step
                row[0].alpha = min(1, row[3])
                if row[3] <= 0:
                    row[0].remove()
                    self.puddles.remove(row)
            for one in self.mates:
                self.mate(one, step)
            self.ropes(step)
            self.tape.append(((hero.x, hero.y, hero.z, hero.flat), [(a.at, a.order, a.low) for a in self.arms], 0))
            if len(self.tape) > 400:
                self.tape = self.tape[-200:]
        elif self.back is None:
            # the arm bends back while he pulls on its number
            for i in (0, 1):
                if self.does[i][0] == "warn" and self.bent != (i, self.warning):
                    self.bent = (i, self.warning)
                    pose = self.rear(i, min(1, self.warning / 1.4))
                    self.arms[i].bend(pose[0], pose[1:3], pose[3], 96 + 2 * i)
        if self.back is None:
            hero.show()
        for one in self.mates:
            one.show()
            if self.swings is None:
                one.body.alpha = 0.45 if self.fight and one.y > hero.y and abs(one.x - hero.x) < 30 and not one.arc else 1
        if self.swings is not None:
            self.swings += dt
            for i in (0, 1):
                if self.swings > 0.45:
                    one = self.mates[2 * i].body
                    x, y, _ = self.arms[i].spots[13]
                    one.x, one.y, one.z = x, WATER + 2, WATER + 2 - y - 52
                    one.angle = 16 * math.sin(self.swings * 3.4 + i * 2 - 0.6)
        if self.fallen:
            self.hearts_fall(dt)
        self.too_long(dt)
        self.hints(dt)
        self.face(dt, step)
        self.weather(dt)
        self.spread(dt)
        spots = [(hero.x, hero.y - 34, 70)]
        if halt.on:
            x, y = halt.handle.spot()
            spots.append((x, y - 20, 110))
        for i, one in enumerate(halt.lights):
            if halt.on and i < len(spots):
                one.x, one.y, one.shines = spots[i]
            else:
                one.shines = 0
        halt.show([])

    def face(self, dt, step):
        head = self.head
        self.ouch = max(0, self.ouch - step)
        self.asleep = max(0, self.asleep - dt)
        self.dizzy = max(0, self.dizzy - step)
        if self.down:
            head.comes(head.y, SEA)
            return
        picture = "ouch" if self.ouch else "asleep" if self.asleep else "face" if head.ready else "whole-face-line"
        if head.head.picture != picture:
            head.head.picture = picture
            for eye in head.eyes:
                eye.alpha = 1 if picture == "face" else 0
        if self.dizzy:
            head.gaze = [8 * math.cos(self.t * 9), 7 * math.sin(self.t * 9)]
        else:
            head.look(self.hero.x, self.hero.y - self.hero.z - 30, dt)
        head.put(HEAD[0] + (5 * math.sin(self.t * 4) if self.dizzy else 0), HEAD[1] + 3 * math.sin(self.t * 1.6))
        if self.crown:
            self.crown.x = head.x + 2
            self.crown.z = -6 - (head.y - HEAD[1]) + 3
        # a spot of light on the sand says where it comes down
        self.aim.shines = 0
        for i, ring in enumerate(self.rings):
            what, gone, (x, y) = self.does[i]
            if what in ("warn", "slam") and self.back is None and not self.dawn:
                self.aim.x, self.aim.y, self.aim.shines = x, y - 6, 64
            spot = self.spots[i]
            if what in ("warn", "slam") and self.back is None and (self.warning or self.halt.on):
                # the ring closes until he hits
                k = 1.05 + 0.55 * (1 - min(1, gone / max(0.1, self.warning)))
                ring.points = [(round(x + 54 * k * math.cos(a * 0.2244)), round(y + 22 * k * math.sin(a * 0.2244))) for a in range(29)]
                spot.x, spot.z = x, 420 - y - 23
                spot.alpha = 0.95 if self.time % 0.16 < 0.1 else 0.7
            elif ring.points:
                ring.points = []
                spot.alpha = 0

    def weather(self, dt):
        way = -1 if self.back is not None else 1
        if self.halt.flow > 0.1 or self.back is not None:
            self.rain.picture = "rain-%d" % (int(self.time * 15 * way) % 4)
            for one, name, x in self.foam:
                if not self.dawn:
                    one.picture = "%s-%d" % (name, int(self.time * 3.2) % 3)
                one.x = x + 3 * math.sin(self.time * 1.5 + x)
        self.lit = max(0, self.lit - dt)
        if not self.dawn:
            dark = 1 if self.black else 0 if self.lit > 0.05 else 0.34
            if self.darkness != dark:
                self.darkness = dark
            on = 0.28 < self.lit < 0.42 or 0.06 < self.lit < 0.16
            if on != self.bright:
                self.bright = on
                if on:
                    self.flashed = Actor("storm-lit", 320, 343, layer="floor", shadow=False)
                elif self.flashed:
                    self.flashed.remove()
                    self.flashed = None
            if self.halt.flow > 0.5 and random.random() < dt / 7:
                self.lightning()
        if self.bridge and int(self.time * 3) != int((self.time - dt) * 3):
            self.bell.flash()
        if self.black:
            # nothing but his two eyes
            for one, x in ((self.near, -35), (self.glow, 32)):
                one.x, one.y, one.shines = HEAD[0] + x, 164, 27
        elif not self.dawn:
            self.near.x, self.near.y, self.near.shines = self.hero.x, self.hero.y - 30, 70
            self.glow.x, self.glow.y, self.glow.shines = HEAD[0], 170, 150
            self.lamp.shines = 56 + 10 * math.sin(self.time * 1.7)

    bright = False
    flashed = None

    # ---- up his arm

    def mounts(self):
        """Whoever runs into an arm that's stuck runs up on it."""
        hero = self.hero
        if hero.flat or hero.arc or hero.z > 30 or not self.free or self.wild >= 4 and not self.bridge:
            return
        for i in (0, 1):
            if self.does[i][0] != "stuck" or self.does[i][1] < 0.06:
                continue
            if self.bridge and i == 1:
                if abs(hero.x - BRIDGE[0]) < 56 and hero.y < BRIDGE[1] + 20:
                    self.hops_on()
                    return
                continue
            for n in range(6, 14):
                x, y, _ = self.arms[i].spots[n]
                if abs(x - hero.x) < 20 and abs(y + 6 - hero.y) < 20:
                    self.climb = [i, float(n), 0]
                    self.runs += 1
                    self.learns("arm", 2)
                    # he jumps off where the arm is highest
                    self.leaves = max(1.2, min(range(1, 14), key=lambda k: self.arms[i].spots[k][1]) - 0.8)
                    # the bump meets him shortly before that, and he always has time to see it come.
                    # whoever was thrown off twice gets up there the third time
                    meets = self.leaves + 1.2
                    sees = (n - meets) / UP
                    self.hump = meets - 4.5 * sees if not self.dizzy and self.runs > 1 and self.thrown < 2 and self.lost_rounds < 2 and sees > 0.6 else None
                    self.lift = 0
                    self.sound("whoosh")
                    return

    def hops_on(self):
        """One hop out of the sand onto the arm that goes to the lighthouse."""
        x, y, _ = self.arms[1].spots[2]
        self.hero.fly(x, HEAD_ORDER + 3, HEAD_ORDER + 3 - (y - 8), 24, 0.3)
        self.sound("whoosh")
        self.after(0.3, self.gets_on)

    def gets_on(self):
        self.climb = [1, 2.0, 1]

    def climbs(self, step):
        """He runs along the arm. One way goes to the head, and at the end the other way goes to the bell."""
        hero, (i, s, way) = self.hero, self.climb
        spots = self.arms[i].spots
        if self.hump is not None and self.knows["bump"] < 2:
            # the first bumps are slow
            step *= 0.7
        s += (11 if way else -UP) * step
        if way and s >= 13 or not way and s <= self.leaves:
            self.climb = None
            self.hump = None
            hero.z = hero.y - (spots[int(clamp(s, 0, 13))][1] - 6)
            if way:
                self.rings_bell()
            else:
                hero.fly(HEAD[0], 262, 262 - CROWN, 46, 0.34)
                self.no_line()
                self.after(0.34, self.bonk, hero, self.worth())
                if not self.arms[i].ready and not self.fight:
                    self.paints(i)
                    self.color("arm", spots[4][0], spots[4][1])
            return
        n = int(clamp(s, 0, 12.99))
        k = s - n
        (x0, y0, _), (x1, y1, _) = spots[n], spots[min(13, n + 1)]
        if self.lift:
            self.lift += step
            if self.lift > HOP:
                self.lift = 0
        up = 44 * 4 * (self.lift / HOP) * (1 - self.lift / HOP) if self.lift else 0
        hero.x = mix(x0, x1, k)
        hero.y = self.arms[i].order + 1
        hero.z = hero.y - (mix(y0, y1, k) - 8) + up
        self.climb[1] = s
        if self.hump is not None:
            was, self.hump = self.hump, self.hump + 4.5 * step
            if was <= s < self.hump and up >= 12:
                self.learns("bump")
            if self.hump > 13:
                self.hump = None
            elif abs(self.hump - s) < 0.8 and up < 12:
                # it throws him off, with a somersault
                self.climb = None
                self.hump = None
                self.thrown += 1
                self.sound("wrong")
                hero.spin = 0.4
                self.float("You hit the bump!", (hero.x, hero.y - hero.z - 50), "bad")
                hero.fly(clamp(hero.x + 90, LEFT, RIGHT), 268, 0, 70, 0.6)

    def rings_bell(self):
        """One long jump in slow motion."""
        hero = self.hero
        self.free = False
        hero.fly(566, hero.y, hero.y - 74, 30, 0.7)
        self.slow(0.9, on=hero.body, speed=0.35)
        self.after(0.7, self.dong)

    def dong(self):
        self.rang = True
        self.bell.flash("#ffffff")
        for n in range(9):
            self.after(0.09 * n, self.swung, 30 * math.cos(n * 1.6) * (1 - n / 9))
        self.shake(12, 0.8)
        self.hero.fly(480, 268, 0, 40, 1.1)

    def swung(self, angle):
        self.bell.angle = angle

    # ---- the rope and the others

    def ropes(self, step):
        if self.rope is None:
            return
        c = math.cos(self.rope)
        low = 200 + 82 * c
        a, b = (170, 176), (606, 176)
        points = []
        for n in range(15):
            k = n / 14
            y = a[1] + (low - a[1]) * 4 * k * (1 - k)
            points.append((round(mix(a[0], b[0], k)), round(y)))
        self.rope_shown.points = points
        for i, tip in enumerate((a, b)):
            x, y = ROOTS[i]
            side = (-1, 1)[i]
            s = 10 * math.sin(self.rope)
            self.arms[i].bend((x, y), (x + side * (20 if i else 60), 90), (tip[0], tip[1] + s), 96 + 2 * i)
            self.does[i] = ["idle", 0, self.does[i][2]]
        turn = self.rope % 6.283
        was = self.rope_was
        self.rope_was = turn
        # it comes by under everybody's feet once every time around
        if was > 5 and turn < 1.3:
            self.sound("rope")
            for n, one in enumerate([self.hero] + self.mates):
                if one.z > 5 and (n or self.time - self.leapt < 0.9):
                    self.jumped[n] += 1
                    if not n:
                        self.learns("rope")
                elif one.z <= 5 and not one.flat and not one.arc:
                    one.squash(0.55)
                    if not n:
                        self.learns("rope", -2)
                        self.float("Too late!" if self.time - self.leapt > 1 else "Too early!", (one.x, one.y - 30), "bad")
                    self.sound("drop")

    rope_was = 0

    def mate(self, one, step):
        """They run out of the light, jump over the rope and fold themselves up again when they were flat."""
        way = (0, 0)
        for i in (0, 1):
            what, gone, (x, y) = self.does[i]
            if what == "warn" and gone > 0.3 + 0.08 * one.n and abs(one.x - x) < 62 and abs(one.y - y) < 40:
                way = (1 if one.x >= x else -1, 0)
        if self.rope is not None:
            turn = self.rope % 6.283
            home = 316 + 66 * one.n + (60 if one.n == 2 else 0)
            if abs(one.x - home) > 8:
                way = (1 if home > one.x else -1, 0)
            if abs(home - self.hero.x) < 46:
                # not where he's jumping
                home += (-62, 56, 62)[one.n]
            late = 5.25 + 0.12 * one.n - 0.2 * (self.quick - 1)
            if turn > late and one.wants != int(self.rope / 6.283):
                one.wants = int(self.rope / 6.283)
                if random.random() < 0.86:
                    one.jump(230)
        elif way == (0, 0) and not self.dawn and random.random() < 0.02:
            one.stroll = [random.choice((-1, 0, 0, 1)), 0.5]
        if self.fight and not self.dawn and self.rope is None and way == (0, 0) and abs(one.x - self.hero.x) < 56:
            # they leave him some room, and nobody runs in front of him
            way = ((1 if one.x >= self.hero.x else -1) * (-1 if one.x < LEFT + 20 or one.x > RIGHT - 20 else 1), -1 if one.y > self.hero.y - 6 else 0)
        if self.dawn and abs(one.x - self.hero.x) < 64:
            # nobody stands in front of Thor in the last picture
            right = one.x >= self.hero.x
            if self.hero.x > RIGHT - 70 or self.hero.x < LEFT + 70:
                right = self.hero.x < 320
            way = (1 if right else -1, 0)
        if way == (0, 0) and getattr(one, "stroll", None) and one.stroll[1] > 0:
            one.stroll[1] -= step
            way = (one.stroll[0] * 0.5, 0)
        one.step(step, *way)

    def told(self):
        h = self.halt.handle
        return "x %d y %d z %d %s%s | %s %s warn %.1f ink %d hearts %d/%d taken %d clock %s handle %s flow %.1f" % (
            self.hero.x, self.hero.y, self.hero.z, "FLAT " if self.hero.flat else "", "climb %.1f" % self.climb[1] if self.climb else "", self.does[0][0], self.does[1][0],
            self.warning, self.ink, self.hearts, self.full, self.taken, self.clock and int(self.clock), h and "%.1f%s" % (h.value, "!" if self.halt.on else ""), self.halt.flow)
