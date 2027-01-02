"""Golf, the second year. The range at six in the morning, and a sheep that drives the cart that picks up the balls."""
import math
import random

from minigame import Actor, Game, KeyPlate, Line, Words, clamp, pictures

pictures("y2_thor.png", 150, 120, "y2_ready y2_hit y2_through y2_done", whole=True)
pictures("y2_host.png", 106, 70, " ".join("y2_host%d" % n for n in range(13)))
pictures("y2_glow.png", 72, 72, "y2_shine", whole=True)
pictures("y2_trot.png", 112, 96, " ".join("y2_trot%d" % n for n in range(9)), whole=True)
pictures("y2_fog.png", 720, 46, "y2_mist", whole=True)
pictures("y2_spot.png", 110, 40, "y2_spot", whole=True)
for yards, wide, tall in ((50, 44, 46), (100, 30, 32), (150, 22, 24)):
    # from the front, half turned, from its edge, half down and flat on the grass
    pictures("y2_sign_%d.png" % yards, wide, tall, " ".join("y2_sign%d_%d" % (yards, n) for n in range(5)), whole=True)

# the valley. Something Y yards away stands on this row, and it's this much smaller than next to him
FLOOR, LOW, SHRINK = 134, 152, 0.41
FIRST, MIDDLE, LAST = 50, 98, 150                      # how many yards it is to the three lawns
LAKE = 205


def small(yards):
    return SHRINK ** (yards / 100)


def row(yards):
    return FLOOR + LOW * small(yards)


ROUND = [(math.cos(a * math.pi / 9), math.sin(a * math.pi / 9)) for a in range(19)]
SHORT, LONG = 38, 215                                  # a tap goes 38 yards, and it never goes farther than 215
CLIMB = 190                                            # so many yards the ring goes up in a second
STAY = 0.32                                            # and so long it waits on every lawn, so he has time to let go
LATE = 0.05                                            # a screen and a keyboard are this much behind his hand
REST = 0.5                                             # so long until he can hit again
ROLL = 24                                              # so far a ball rolls under the umbrella, and everywhere else a quarter of it
MAT = 362, 290
HAND = {"y2_ready": (-37, -51), "y2_hit": (-39, -53), "y2_through": (-14, -46), "y2_done": (-46, -50)}
SIGNS = [(FIRST, 182), (FIRST, 312), (MIDDLE, 240), (MIDDLE, 388), (LAST, 292), (LAST, 436)]
HALF = {"l": 76, "m": 46, "s": 30}                     # half as wide as the cart on every lawn
# what falls off her when she stands right in front of him, and where it sits: so far from her middle and so far over the edge of the floor
SPOTS = [("y2_part_lamp_l", -52, -31), ("y2_part_horn", -93, -61), ("y2_part_bumper", 4, 9), ("y2_part_lamp_r", 49, -31), ("y2_part_pipe", -88, -109)]


def ring_at(held, stay=STAY, first=0.05):
    """How far it goes when he has held it so long. It waits on every lawn and on top, and then it starts again."""
    at = SHORT
    held -= first
    for lawn, waits in ((FIRST, stay), (MIDDLE, stay), (LAST, stay), (LONG, 0.7)):
        if held <= 0:
            return at
        if held < (lawn - at) / CLIMB:
            return at + held * CLIMB
        held -= (lawn - at) / CLIMB + waits
        at = lawn
    return at if held <= 0 else ring_at(held, stay, first)


def held_for(yards, stay=STAY):
    """How long he has to hold it for that. On a lawn it's the middle of the time the ring waits there."""
    return 0.05 + max(0, yards - SHORT) / CLIMB + sum(stay * (0.5 if abs(yards - lawn) < 12 else yards > lawn) for lawn in (FIRST, MIDDLE, LAST))


def air(yards):
    return 0.4 + yards / 380


class Way:
    """Where the cart is, now and later. It's all known before, so a ball can come down where she's going to be."""

    def __init__(self):
        self.legs = []

    def drive(self, x, yards, begin, *legs):
        """From x on, one leg after the other: (to where, how many pixels a second)."""
        for to, speed in legs:
            seconds = abs(to - x) / speed
            self.leg(begin, seconds, x, to, yards)
            x, begin = to, begin + seconds
        return begin

    def leg(self, begin, seconds, x, to, yards, far=None, ease=1, up=0):
        self.legs.append((begin, begin + seconds, x, to, yards, yards if far is None else far, ease, up))
        return begin + seconds

    def at(self, t):
        for begin, end, x, to, yards, far, ease, up in self.legs:
            if begin <= t < end:
                q = (t - begin) / (end - begin)
                return x + (to - x) * q ** ease, yards + (far - yards) * q, 4 * up * q * (1 - q), to > x
        return None


class Shot:
    """One golf ball from the mat into the valley."""

    def __init__(self, game, x, yards, gold=False, begin=MAT, mine=True, high=None):
        self.game, self.x, self.yards, self.gold, self.mine = game, x, yards, gold, mine
        self.from_x, self.seconds, self.t = begin[0] - 320, air(yards), 0
        self.low = begin[1] - row(0)
        self.high = high or 64 + yards * 0.4
        self.to = (x - 320) / small(yards)
        self.actor = Actor("y2_gold" if gold else "y2_ball", *begin)
        self.line = Line([], "#ffd75e" if gold else "#fff4d6", 3 if mine else 1, alpha=0.9 if mine else 0.3)
        self.trail, self.rolls, self.off = [], None, None

    def place(self, x, yards, high):
        k = small(yards)
        a = self.actor
        a.x, a.y, a.z = 320 + x * k, row(yards), high
        a.scale = clamp(k, 0.24, 1)

    def step(self, dt):
        """False when it's done with everything."""
        self.t += dt
        if self.rolls is None:
            q = min(1, self.t / self.seconds)
            self.place(self.from_x + (self.to - self.from_x) * q, self.yards * q, 4 * self.high * q * (1 - q) - self.low * (1 - q))
            self.trail.append((self.t, self.actor.x, self.actor.y - self.actor.z - 4 * self.actor.scale))
            if q >= 1:
                return self.game.lands(self)
        else:
            q = min(1, (self.t - self.rolls) / 0.5)
            hop = abs(math.sin(q * 7)) * 12 * (1 - q) * small(self.yards)
            self.place(self.to, self.yards + self.game.roll() * (1 - (1 - q) ** 2), hop)
            if self.game.rolled_into(self) or q >= 1:
                return False
        self.draw()
        return True

    def draw(self):
        self.trail = [p for p in self.trail if self.t - p[0] < 0.35]
        self.line.points = [(x, y) for _, x, y in self.trail]

    def end(self, keep=False):
        self.line.remove()
        if not keep:
            self.actor.remove()


class Range(Game):
    title = "The Range"
    how = "You're at golf practice. Hold longer and the ring goes farther. Let go when it's gold. Hit the signs and the cart."
    controls = [("left right", "aim"), ("space", "hold, let go"), ("mouse", "aim and hold")]
    arrows_by = "mouse"
    scene = "y2_valley"
    sounds_like = "field"
    sign = "left"
    goals = (30, 60, 85)
    first_star = (24, 24, 24)                                  # below that somebody who only hits every key would get one
    moves = ["birds", ("glitter", 190, 172, 270, 28)]

    # ---- everybody in their place

    def start(self):
        self.now, self.part, self.begun = 0, "first", 0
        self.sun = Actor("y2_sun", 320, 342, layer="floor", shadow=False, alpha=0)
        self.hut = Actor("y2_hut", 320, 262, joint=(344, 304), shadow=False)
        self.lamps = [Actor("y2_lantern", x, 14, joint="top", layer="air", shadow=False, swings=3) for x in (46, 594)]
        self.glows = [Actor("y2_shine", x, 66, layer="air", shadow=False, alpha=0.8) for x in (46, 594)]
        self.fog = [Actor("y2_mist", x, y, shadow=False, alpha=a) for x, y, a in ((300, row(LAST) - 7, 0.95), (360, row(MIDDLE) - 9, 0.5), (250, row(FIRST) - 12, 0.4))]
        self.trees = [Actor("y2_trees_left", 64, 250, joint=(88, 255), shadow=False), Actor("y2_trees_right", 607, 250, joint=(57, 254), shadow=False)]
        self.mat = Actor("y2_mat", MAT[0] + 10, 286, joint=(54, 18), shadow=False)
        self.basket = Actor("y2_basket", 600, 298)
        self.crow = Actor("pigeon", 606, 232, tint="#4b5066", scale=0.8, shadow=False, flip=True, there=True)
        self.host = Actor("y2_host0", 52, 274)               # left of every gold mark
        self.thor = Actor("y2_hit", 452, 304)
        self.club = Actor("y2_club", joint=(3, 2), shadow=False, angle=48)
        self.thor.attach(self.club, *HAND["y2_hit"], behind=True)
        self.tee = Actor("y2_ball", *MAT, shadow=False)
        self.halo = Actor("y2_shine", MAT[0], MAT[1] + 28, shadow=False, alpha=0)
        self.spare = [Actor("y2_ball", 384 + 11 * n, 297, shadow=False) for n in range(4)]
        self.dark_ring = Line([], "#1a2030", 5, alpha=0.6)
        self.ring = Line([], "#fff4d6", 3)
        self.mark = Line([], "#ffcf4a", 3)
        self.dots = Line([], "#fff4d6", 2, alpha=0.55)
        self.drawn = None
        self.says, self.said = Words("", 0, 0, size=2, plate=True, layer="air", alpha=0), 9
        self.boards = [self.board(yards, x) for yards, x in SIGNS]
        for one in self.boards:
            if one is not self.boards[1]:
                one.picture, one.down = one.look % 4, 99999
        self.heaps = [Actor("y2_lie_" + s, x, row(y) + d, shadow=False, yards=y) for s, y, d, x in (
            ("s", LAST, 1, 215), ("s", LAST, -2, 340), ("s", LAST, 2, 392), ("m", MIDDLE, 2, 172), ("m", MIDDLE, -3, 300), ("m", MIDDLE, 3, 452), ("l", FIRST, 4, 240), ("l", FIRST, -2, 376))]
        self.out, self.loose, self.lying, self.puffs = [], [], [], []
        self.way, self.cart, self.covered, self.jolt = Way(), None, [], 0
        self.rx, self.fill, self.was_down, self.rest, self.stock = 300, None, False, 0, 5
        self.shows_how = False
        self.hits, self.line_of, self.gold, self.since_hit, self.swung, self.yelled = 0, 0, False, 0, 9, 0
        self.by_mouse, self.front, self.shines, self.swings, self.went, self.speed = False, None, None, 0, 0, 200
        self.stay = STAY + 0.12 * self.lost_rounds              # after a lost round the ring waits longer and she drives slower
        self.gentle = 1 - 0.1 * self.lost_rounds
        self.sure, self.still = 0, 0                            # how many he hit in a row, and how long he has done nothing
        self.tip = KeyPlate("space", "Hold", x=300, y=276)
        self.tell("Hold, and let go on the sign")

    def board(self, yards, x):
        name = {FIRST: "y2_sign50_%d", MIDDLE: "y2_sign100_%d", LAST: "y2_sign150_%d"}[yards]
        return Actor(name % 0, x, row(yards), yards=yards, down=0, look=name, shadow=False, half={FIRST: 24, MIDDLE: 17, LAST: 14}[yards])

    def tell(self, what=None):
        """The line on top: what to do now, and how many hits he has."""
        self.what = what or self.what
        self.call(self.what, "%d hits" % self.hits if self.hits != 1 else "1 hit")

    def chapter(self, name, what=None):
        self.part, self.begun, self.sure = name, self.now, 0
        if what:
            self.tell(what)

    # ---- the morning, one thing after the other

    def play(self):
        # one sign at a time: first only hold and let go, then aim, then hold longer
        yield self.until(lambda: self.hits, 12)
        for n, name, what in ((0, "aim", "Now move the ring to this sign"), (2, "longer", "This one is farther, hold longer")):
            yield self.until(lambda: not self.out, 1)
            for one in self.boards:
                if one.down <= 0:
                    self.run(self.lies_down(one, 99999))
            self.chapter(name, what)
            self.run(self.stands_up(self.boards[n]))
            had = self.hits
            yield self.until(lambda: self.hits > had, 9)
        self.chapter("signs", "Put the ring on a sign, let go")
        for one in self.boards:
            if one.down > 0:
                self.run(self.stands_up(one))
            yield 0.12
        yield self.until(lambda: self.now > self.begun + 14)
        yield from self.she_comes()
        yield from self.she_climbs()
        yield from self.umbrella()
        yield from self.right_in_front()
        yield from self.baa()
        yield from self.runaway()
        yield from self.over_the_lake()
        yield from self.rain_of_balls()

    def she_comes(self):
        """Far away, two lamps in the fog. The signs know what's coming."""
        self.honk(far=True)
        for one in self.boards:
            self.run(self.lies_down(one, 99999))
            yield 0.08
        self.chapter("far", "Hit the gold mark ahead of the cart")
        self.bring("s")
        end = self.drive(540, LAST, (200, 64), (430, 64), (190, 64), (330, 64), (560, 170))
        self.host.say("There she is.", 2)
        yield self.until(lambda: self.now >= end)

    def she_climbs(self):
        """One lawn closer, twice as fast, and she has seen that somebody hits her. Smoke comes before she brakes."""
        self.chapter("middle", "Stay on the gold mark")
        self.host.say("Black smoke means she brakes.", 3.5)
        self.bring("m")
        end = self.drive(570, MIDDLE, (330, 118), (300, 30), (110, 170), (210, 112), (235, 28), (450, 175), (340, 112), (312, 28), (90, 185), (270, 118), (300, 30), (590, 200))
        for begin, till, x, to, *_ in self.way.legs[-12:]:
            if abs(to - x) / (till - begin) < 40:
                self.after(max(0, begin - self.now - 0.5), self.smokes)
        yield self.until(lambda: self.now >= end)

    def drive(self, x, yards, *legs):
        """From now on she drives there, a bit slower after a lost round."""
        return self.way.drive(x, yards, self.now, *[(to, speed * self.gentle) for to, speed in legs])

    def umbrella(self):
        """Right below them, with an umbrella on top. Whatever comes from above bounces off, only a short one rolls under it."""
        self.chapter("umbrella", "Only tap. It rolls under the umbrella")
        self.bring("l")
        self.host.say("That's our umbrella.", 2)
        self.shade = Actor("y2_umbrella", shadow=False)
        self.cart.attach(self.shade, 4, -122)
        now = self.now
        self.covered = [(now - 1, now + 4.6), (now + 5.8, now + 9.8), (now + 11, now + 20)]
        end = self.drive(620, FIRST, (180, 122), (400, 122), (110, 132), (395, 136), (190, 142), (-120, 210))
        swings, hits = self.swings, self.hits
        yield self.until(lambda: self.now >= end or self.swings > swings + 2 or self.hits > hits)
        if self.hits == hits and self.now < end:
            self.shows_how = True
            self.host.say("Just tap it.", 2)
        yield self.until(lambda: self.now >= end)
        self.shade = None

    def right_in_front(self):
        """She has had enough and drives up to the hut. For eight seconds nothing can miss."""
        self.bring(None)
        self.chapter("comes", "Here she comes")
        self.fill = None
        self.sound("engine")
        self.front = Actor("y2_front", 236, 258, joint=(100, 188), shadow=False, z=-230)
        self.spots = []
        for name, x, y in SPOTS:
            part = Actor(name, shadow=False)
            self.front.attach(part, x, y)
            self.spots.append((part, x, y))
        self.glow = Actor("y2_shine", shadow=False, alpha=0)
        self.front.attach(self.glow, 0, 0)
        for n in range(22):
            self.front.z = -230 + 230 * ((n + 1) / 22) ** 0.6
            if n % 6 == 0:
                self.shake(2, 0.15)
            yield 0.05
        self.honk()
        self.shake(6, 0.4)
        self.next_part()
        self.chapter("smash", "Hit the part under the arrow")
        yield self.until(lambda: self.now > self.begun + 8)
        self.shines, self.glow.alpha = None, 0
        self.point()

    def next_part(self):
        """Something else on her starts to shine."""
        self.point()
        self.shines, self.left_on = None, 2
        if self.spots:
            self.shines, x, y = self.spots.pop(0)
            self.shines.lit = True
            self.shines.off = x, y - 16
            self.point(self.shines)
            self.glow.x, self.glow.y = x, y + 18

    def baa(self):
        """The door opens, and she tells him what she thinks of that."""
        self.chapter("baa", "Uh oh")
        self.front.picture = "y2_front_empty"
        self.sheep = Actor("y2_sheep", 330, 262, shadow=False)
        yield from self.trots(330, 296, 0.5)
        yield 0.25
        self.sheep.picture = "y2_sheep_baa"
        self.sound("sheep")
        self.shake(5, 1.1)
        self.big = Words("BAAAAAAH!", 330, 206, size=3, color="#fff4d6")
        self.run(self.shakes(self.big))
        self.wind = [Line([], "#fff4d6", 2, alpha=0.7) for _ in range(5)]
        self.thor.turn(9, 0.1)
        self.host.turn(-7, 0.1)
        self.lamps[0].turn(40, 0.2)
        for n in range(24):
            for i, one in enumerate(self.wind):
                x = 372 + (n * 21 + i * 57) % 250
                one.points = [(x, 226 + i * 13), (x + 34, 224 + i * 13)]
            yield 0.05
        for one in self.wind + [self.big]:
            one.remove()
        self.sheep.picture = "y2_sheep"
        self.thor.turn(0, 0.3)
        self.host.turn(0, 0.3)
        self.lamps[0].turn(0, 0.8)
        # and behind her something squeaks
        self.sound("squeak")
        for n in range(24):
            k = ((n + 1) / 24) ** 1.5
            self.front.scale, self.front.y, self.front.z = 1 - 0.36 * k, 258 - 27 * k, 22 * k
            yield 0.05
        self.front.remove()
        self.front = None
        self.sheep.flip = True
        self.sheep.say("Baaa?", 1.6)

    def shakes(self, words):
        x, y = words.x, words.y
        while not words.gone:
            words.x, words.y = x + random.randint(-4, 4), y + random.randint(-3, 3)
            yield 0.04

    def trots(self, x, y, seconds):
        """The sheep walks there on her own four legs."""
        s = self.sheep
        from_x, from_y, s.flip = s.x, s.y, x < s.x
        n = max(1, int(seconds / 0.07))
        for i in range(n):
            s.picture = "y2_trot%d" % (i % 9)
            s.x, s.y = from_x + (x - from_x) * (i + 1) / n, from_y + (y - from_y) * (i + 1) / n
            yield 0.07
        s.picture = "y2_sheep"

    def runaway(self):
        """Nobody at the wheel, down the whole valley."""
        self.chapter("runaway", "Nobody's driving, hit the gold mark")
        self.sound("engine")
        self.run(self.trots(532, 297, 1.1))
        self.bring("l", "y2_roll_")
        slow = 1.2 / self.gentle
        t = self.way.leg(self.now, 4.2 * slow, 236, 60, FIRST, ease=1.5)
        t = self.way.leg(t, 0.6, 60, 110, FIRST, MIDDLE, up=34)
        t = self.way.leg(t, 3.8 * slow, 110, 470, MIDDLE, ease=1.35)
        t = self.way.leg(t, 0.6, 470, 446, MIDDLE, LAST, up=24)
        end = self.way.leg(t, 2.5 * slow, 446, 272, LAST, ease=1.3)
        yield self.until(lambda: self.now >= end)

    def over_the_lake(self):
        """The trunk at the end of the road is a ramp."""
        self.chapter("long", "One more, hold as far as you can")
        self.host.say("One more!", 2)
        self.gold = True
        self.sound("wheel")
        self.burst_at = None
        end = self.way.leg(self.now, 5.2, 272, 296, LAST, LAKE, up=52)
        yield self.until(lambda: self.now >= end or self.burst_at)

    def rain_of_balls(self):
        """The cage bursts, and every ball of the whole morning comes down again. The sun breaks through."""
        x, y = self.burst_at or (296, row(LAKE))
        self.chapter("end", "Every ball comes back")
        self.bring(None)
        self.fill = None
        self.shake(8, 0.6)
        self.sound("splash_big")
        self.sound("parts")
        self.duck = Actor("y2_duck", 296, row(LAKE) + 2, hovers=2, shadow=False)
        jet = Actor("y2_splash_1", x, row(LAKE) + 6, shadow=False, scale=0.62)
        for n in (2, 3, 4, 5, 4, 3, 2, 1):
            jet.picture = "y2_splash_%d" % n
            yield 0.12
        jet.remove()
        self.sun.alpha = 0.01
        self.run(self.shines_through())
        rain = [Actor("y2_rain", 320, y, layer="air", shadow=False) for y in (0, -300)]
        self.after(0.2, self.boards_again)
        begin = self.now
        white = [(size, yards, down, x) for down, spots in (
            (3, (("l", FIRST, 250), ("m", MIDDLE, 420), ("s", LAST, 268), ("l", FIRST, 452))),
            (-3, (("m", MIDDLE, 236), ("s", LAST, 470), ("l", FIRST, 130), ("s", LAST, 160))),
            (6, (("m", MIDDLE, 352), ("l", FIRST, 372), ("m", MIDDLE, 486), ("s", LAST, 416)))) for size, yards, x in spots]
        while self.now < begin + 4.2:
            for one in rain:
                one.y += 9
                if one.y > 640:
                    one.y -= 600
            if random.random() < 0.3:
                self.sound("pock")
            # and the valley gets white
            if white and self.now > begin + 0.6 + (12 - len(white)) * 0.3:
                size, yards, down, x = white.pop()
                self.heaps.append(Actor("y2_lie_" + size, x, row(yards) + down, shadow=False, yards=yards))
                self.heaps[-1].hop(6, 0.2)
            yield 0.02
        for one in rain:
            one.glide(one.x, one.y + 400, 0.8)
        self.tell("The mountain's out")
        self.host.say("The mountain's out.", 2.5)
        yield 0.9
        yield from self.she_plays()
        self.finish("She made the team", "You got %d hits." % self.hits if self.hits != 1 else "You got 1 hit.")

    def she_plays(self):
        """She takes the club out of his paws, and she's better at it than anybody."""
        self.tell("She's next")
        yield from self.trots(300, 297, 1.5)
        self.club.alpha = 0
        self.thor.picture = "y2_done"
        self.sheep.picture, self.sheep.flip = "y2_sheep_aims", False
        yield 0.85
        self.sheep.picture, self.sheep.flip = "y2_sheep_golf", True
        self.sheep.hop(8, 0.2)
        self.sound("driver")
        self.shake(4, 0.2)
        # right over the top of the mountain, and down on the cart
        shot = Shot(self, self.duck.x, LAKE - 6, gold=True, begin=(330, 290), mine=False, high=172)
        shot.line.wide, shot.seconds = 2, 1.35
        while shot.t < shot.seconds - 0.02:
            shot.step(1 / 60)
            yield
        shot.end()
        self.sound("clang")
        self.honk()
        self.shake(8, 0.5)
        self.freeze(0.08)
        self.tell("She made the team")
        self.duck.hop(24, 0.5)
        self.duck.turn(-16, 0.4)
        self.burst("sparks", (self.duck.x, self.duck.y - 20), 12)
        self.run(self.fountain(self.duck.x, 0.5))
        self.run(self.scares_crow())
        self.cheer([self.host], 2.4)
        self.after(0.7, lambda: self.host.say("Where did she learn that?", 2.4))
        self.run(self.jumps(self.sheep, 4))
        self.run(self.jumps(self.thor, 3, 0.2))
        # every sign in the valley goes around, from the back to the front
        for one in sorted(self.boards, key=lambda b: -b.yards):
            self.run(self.goes_around(one))
            self.burst("stars", (one.x, one.y - 26), 5)
            yield 0.2
        yield 1.5

    def jumps(self, who, times, wait=0):
        yield wait
        for _ in range(times):
            who.hop(13, 0.34)
            yield 0.46

    def goes_around(self, one):
        """A sign turns on its post, three times, and stands there again."""
        self.sound("plank")
        for n in range(20):
            one.picture = one.look % (1, 2, 1, 0)[n % 4]
            yield 0.05

    def fountain(self, x, scale):
        self.sound("splash_big")
        jet = Actor("y2_splash_1", x, row(LAKE) + 6, shadow=False, scale=scale)
        for n in (2, 3, 4, 5, 4, 3, 2, 1):
            jet.picture = "y2_splash_%d" % n
            yield 0.12
        jet.remove()

    def shines_through(self):
        for n in range(40):
            self.sun.alpha = (n + 1) / 40
            for one in self.trees:
                one.alpha = 1 - self.sun.alpha
            for one in self.fog:
                one.alpha *= 0.93
            yield 0.05

    def boards_again(self):
        for one in self.boards:
            self.run(self.stands_up(one))
            yield 0.3
            self.sound("plank")

    # ---- the cart

    def bring(self, size, look="y2_cart_"):
        if self.cart:
            self.cart.remove()
            self.lamp.remove()
            self.light.remove()
        self.size, self.look, self.cart = size, look, None
        if size:
            self.cart = Actor(look + size, 700, row(LAST), shadow=True)
            self.lamp = Actor("y2_shine", shadow=False, alpha=0.9, scale=0.9)
            self.light = Actor("y2_spot", 700, 200, layer="floor", shadow=False, alpha=0)
            self.covered = []

    def drives(self, dt):
        """Puts her where she is at this second, and eats the balls she drives over."""
        spot = self.way.at(self.now)
        self.jolt = max(0, self.jolt - dt * 3)
        if not self.cart or not spot:
            return
        x, yards, up, right = spot
        size = "l" if yards < 74 else "m" if yards < 125 else "s"
        if size != self.size:
            self.size = size
            self.cart.picture = self.look + size
        base = {"l": FIRST, "m": MIDDLE, "s": LAST}[size]
        c = self.cart
        c.scale = min(1, small(yards) / small(base))
        c.x, c.y, c.z, c.flip = x + math.sin(self.now * 60) * self.jolt * 3, row(yards), up + abs(math.sin(self.now * 22)) * 1.4, right
        wild = self.part in ("runaway", "long")
        if self.part == "umbrella" and self.shade:
            self.shade.picture = "y2_umbrella" if self.under_umbrella(self.now) else "y2_umbrella_shut"
        c.angle = math.sin(self.now * (9 if wild else 5)) * (7 if wild else 1.5) + self.jolt * (8 if right else -8)
        half = HALF[size] * c.scale
        self.lamp.x, self.lamp.y, self.lamp.z = x + (half if right else -half) * 0.8, c.y + 1, c.z + half * 0.3
        self.lamp.scale = min(1, half / 50 + 0.2)
        # her lamps shine onto the grass in front of her, just where a ball meets her that he hits now
        later = self.way.at(self.now + air(yards))
        self.light.alpha = 0.95 if later and 10 < later[0] < 620 else 0
        if later:
            self.light.x, self.light.y, self.light.scale = later[0], row(later[1]) + 9 * small(later[1]), clamp(small(later[1]) + 0.1, 0.2, 1)
        for heap in self.heaps[:]:
            if heap.yards == base and abs(heap.x - x) < half * 0.5:
                self.heaps.remove(heap)
                heap.remove()
                self.sound("cork_pop")
        for ball in self.lying[:]:
            if abs(ball.y - c.y) < 9 and abs(ball.x - x) < half * 0.6:
                self.lying.remove(ball)
                ball.remove()
                self.sound("cork_pop")

    def smokes(self):
        """Black smoke: in half a second she brakes, or she steps on it."""
        if self.cart and self.part == "middle":
            for n in range(3):
                x = self.cart.x + (-44 if self.cart.flip else 44)
                self.puffs.append([Actor("y2_smoke", x, self.cart.y + 1, z=20, shadow=False, scale=0.5), 0])
                yield 0.09

    def honk(self, far=False):
        self.sound("horn_far" if far else "car_horn")

    def under_umbrella(self, t):
        for begin, end in self.covered:
            if begin <= t < end:
                return True
        return False

    # ---- hitting

    def update(self, dt):
        self.now += dt
        self.since_hit += dt
        self.said += dt
        self.says.alpha = clamp((1.3 - self.said) * 4, 0, 1)
        if self.says.text[:4] == "Gold" and self.rx > 436:
            self.says.alpha = 0             # the key under the ring hangs there
        self.swung += dt
        self.rest = max(0, self.rest - dt)
        self.stock = min(5, self.stock + dt / 1.1)
        self.aims(dt)
        self.drives(dt)
        for shot in self.out[:]:
            if not shot.step(dt):
                self.out.remove(shot)
                shot.end()
        self.flies(dt)
        self.stands(dt)
        for n, one in enumerate(self.fog):
            one.x = 320 + 24 * math.sin(self.now * (0.11 + 0.04 * n) + n * 2)
        if self.front:
            self.front.x = 236 + 18 * math.sin(self.now * 2.2) + math.sin(self.now * 70) * (1 + self.jolt * 5)
            self.front.angle = math.sin(self.now * 3.1) * 1.5
            self.glow.alpha = 0.55 + 0.45 * math.sin(self.now * 9) if self.shines else 0
        if random.random() < dt * 0.6 and self.part in ("signs", "far", "middle", "umbrella", "runaway"):
            self.somebody_else()

    def aims(self, dt):
        """The ring goes sideways with the arrows or after the mouse, and up the valley while he holds."""
        if self.mouse_moved:
            self.by_mouse = True
        way = self.held("right") - self.held("left")
        if way:
            self.by_mouse = False
            # it gets faster the longer he holds the arrow, and slows down wherever there's something to hit
            self.speed = clamp(self.speed + 1500 * dt, 220, 260 if self.part in ("first", "aim", "longer") or self.lost_rounds else 420) if way == self.went else 220
            if any(abs(x - self.rx) < 48 for x in self.marks()):
                self.speed = min(self.speed, 150)
            self.rx += way * self.speed * dt
        elif self.by_mouse and self.mouse:
            # pointing a bit beside it is good enough, like with the arrows
            to = min([x for x in self.marks() if abs(x - self.mouse[0]) < 34] or [self.mouse[0]], key=lambda x: abs(x - self.mouse[0]))
            self.rx += clamp(to - self.rx, -480 * dt, 480 * dt)
        else:
            # arrows are clumsy, so the ring slides the last bit by itself and stays with what drives away
            goals = [x for x in self.marks() if abs(x - self.rx) < 48]
            if goals:
                near = min(goals, key=lambda x: abs(x - self.rx))
                self.rx += clamp(near - self.rx, -240 * dt, 240 * dt)
        self.went = way
        self.rx = clamp(self.rx, 24, 560) if self.cart else clamp(self.rx, 140, 480)
        down = self.held("space") or self.mouse_down
        if self.part == "smash":
            if down and not self.was_down and self.rest <= 0:
                self.smashes()
            self.fill = None
        elif self.part in ("baa", "end", "comes"):
            self.fill = None
        elif down and self.fill is None and not self.was_down and self.rest <= 0 and self.stock >= 1:
            self.fill = 0
        elif down and self.fill is not None:
            self.fill += dt
        elif self.fill is not None:
            self.lets_go()
        self.was_down = down and (self.was_down or self.fill is not None or self.part == "smash" or self.rest <= 0)
        self.draw_ring()
        self.still = 0 if down or way or self.mouse_moved else self.still + dt
        self.hints()

    def reach(self):
        """Where the ring is for as long as he has held it. It waits longer down there when a tap is right."""
        return ring_at(self.fill or 0, self.stay, 0.4 if self.part == "umbrella" else 0.05)

    def hints(self):
        """The key he needs next, right under the ring: an arrow until it's in line, then hold, and let go when it's gold."""
        marks = self.marks()
        if self.part in ("baa", "end", "comes") or not marks:
            self.tip.show()
            return
        x = min(marks, key=lambda x: abs(x - self.rx))
        off = x - self.rx
        smash = self.part == "smash"
        taps = self.cart and self.part == "umbrella" and self.under_umbrella(self.now + 0.6)
        if self.is_gold:
            self.tip.show("space", "Let go")
        elif self.fill is not None:
            self.tip.show("space", "Hold", now=False)
        elif self.sure > 2 and self.still < 3 and not smash:
            self.tip.show()
        elif abs(off) > (30 if smash or not self.cart else 46):
            self.tip.show("right" if off > 0 else "left", "Aim")
        else:
            self.tip.show("space", "Hit it" if smash else "Tap" if taps else "Hold")
        # by the mat his ball would be under it
        self.tip.x, self.tip.y = (clamp(self.rx, 176, 270), 292) if smash else (self.rx, row(self.reach()) + 40)

    def marks(self):
        """Where there's something to hit right now."""
        if self.part == "smash":
            return [self.front.x + self.shines.off[0]] if self.shines and self.front else []
        if self.cart:
            return [self.light.x] if self.light.alpha else [self.cart.x]
        return [one.x for one in self.boards if one.down <= 0]

    def draw_ring(self):
        if self.part in ("baa", "end", "comes"):
            self.mark.points, self.ring.points, self.dark_ring.points, self.dots.points, self.drawn, self.is_gold = [], [], [], [], None, False
            return
        if self.part == "smash":
            x, y, k = self.rx, 262 + (self.shines.off[1] if self.shines else -90), 0.8
            self.dots.points = []
            flat = 1
        else:
            yards = self.reach()
            x, y, k, flat = self.rx, row(yards), small(yards) + 0.06, 0.34
            self.dots.points = self.arc(x, yards) if self.fill is not None else []
        self.is_gold = self.fill is not None and bool(self.meets(self.rx, yards))
        self.ring.color = self.dots.color = "#ffd75e" if self.is_gold else "#fff4d6"
        self.marks_it()
        if self.drawn != (x, y, k):
            self.drawn, wide, deep = (x, y, k), 32 * k, 32 * k * flat
            self.ring.points = [(x + wide * a, y + deep * b) for a, b in ROUND]
            self.dark_ring.points = list(self.ring.points)

    def marks_it(self):
        """Four gold corners on the grass in front of the cart, right where the ring has to be."""
        if not self.cart or not self.light.alpha or self.part == "long":
            self.mark.points = []
            return
        x, y, k = self.light.x, self.light.y - 9 * self.light.scale, self.light.scale
        wide, deep = 34 * k + 8, 12 * k + 5
        self.mark.points = []
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            self.mark.points += [(x + a * wide, y + b * deep * 0.3), (x + a * wide, y + b * deep), (x + a * wide * 0.55, y + b * deep), None]

    def arc(self, x, yards):
        """Dots from the mat to the ring, the way the ball would go."""
        dots, to, mid = [], (x - 320) / small(yards), MAT[0] - 320
        for n in range(1, 11):
            q = n / 11
            k, high = small(yards * q), 4 * (64 + yards * 0.4) * q * (1 - q)
            px, py = 320 + (mid + (to - mid) * q) * k, FLOOR + LOW * k - high
            dots += [(px, py), (px + 2, py), None]
        return dots

    def club_for(self, yards):
        return "wedge" if yards <= 70 else "iron" if yards <= 130 else "DRIVER"

    def lets_go(self):
        self.fill = max(0, self.fill - LATE)
        yards, self.fill = self.reach(), None
        self.rest, self.swung = REST, 0
        self.stock -= 1
        self.swings += 1
        club = self.club_for(yards)
        self.sound({"wedge": "wedge", "iron": "iron", "DRIVER": "driver"}[club])
        if club == "DRIVER":
            self.shake(2, 0.12)
        x, target = self.rx, self.meets(self.rx, yards)
        if target:
            x, yards = target
        shot = Shot(self, x, yards, self.gold)
        shot.part = self.part
        self.gold = self.part == "long"
        self.out.append(shot)
        self.burst("dust", MAT, 3)
        if x < 128 and yards < 80 and not target and self.cart and self.now > self.yelled + 6:
            # that one goes past her head, and on a golf course you have to yell then
            self.yelled = self.now
            self.thor.say("Fore!", 1)
            self.after(0.25, self.ducks)

    def ducks(self):
        self.host.turn(-24, 0.12)
        yield 0.5
        self.host.turn(0, 0.2)

    def meets(self, x, yards):
        """Where the ball ends up when something is close enough: it goes there by itself. From further away when he's behind."""
        behind = clamp((0.42 * self.now - self.hits) / 10 + 0.3 * self.lost_rounds, 0, 1)
        wide, deep = 14 + 16 * behind + (0 if self.by_mouse else 7), 11 + 6 * behind      # arrows are clumsy
        for one in self.boards:
            if yards >= 44 and one.down <= 0 and abs(one.yards - yards) < deep and abs(one.x - x) < one.half + wide:
                return one.x, one.yards
        spot = self.way.at(self.now + air(yards)) if self.cart else None
        if spot and spot[2] < 60 and abs(spot[0] - x) < HALF[self.size] + wide:
            half = HALF[self.size]
            there = spot[0] + clamp(x - spot[0], -half * 0.5, half * 0.5)
            if self.part == "umbrella" and self.under_umbrella(self.now + air(yards)):
                return (there, yards) if yards < 44 else None            # only what rolls gets her now
            if yards >= 44 and abs(spot[1] - yards) < (34 if self.part == "long" else deep):
                return there, spot[1]
        return None

    def roll(self):
        return ROLL if self.part == "umbrella" else ROLL / 4

    def what_was_off(self, x, yards):
        """Two words for a ball that comes down next to everything."""
        spot = self.way.at(self.now) if self.cart else None
        things = [(spot[0], spot[1], HALF[self.size])] if spot else [(one.x, one.yards, one.half) for one in self.boards if one.down <= 0]
        lined = [t for t in things if abs(t[0] - x) < t[2] + 20]
        if lined:
            far = yards - min(lined, key=lambda t: abs(t[1] - yards))[1]
            return "So close" if abs(far) < 9 else "Too short" if far < 0 else "Too far"
        if things:
            return "Too far left" if x < min(things, key=lambda t: abs(t[0] - x))[0] else "Too far right"
        return None

    def lands(self, shot):
        """It comes down. False when that's the end of it, True when it goes on."""
        x, yards = shot.x, shot.yards
        if not shot.mine:
            shot.rolls = shot.t
            return True
        shot.off = self.what_was_off(x, yards) if shot.part == self.part else None
        for one in self.boards:
            if one.down <= 0 and abs(one.yards - yards) < 6 and abs(one.x - x) < one.half + 6:
                self.dong(one, shot)
                return False
        spot = self.way.at(self.now) if self.cart else None
        if spot and abs(spot[1] - yards) < 9 and abs(spot[0] - x) < HALF[self.size] + 8:
            if self.under_umbrella(self.now):
                self.boing(shot)
                return False
            self.clang(shot)
            return False
        if yards > 180:
            self.sound("plop")
            self.burst("drops", (x, row(yards)), 4)
            return self.missed(shot)
        self.sound("thud")
        shot.rolls = shot.t
        return True

    def rolled_into(self, shot):
        a = shot.actor
        yards = shot.yards + self.roll() * (1 - (1 - min(1, (shot.t - shot.rolls) / 0.5)) ** 2)
        if not shot.mine:
            if shot.t - shot.rolls >= 0.5:
                self.stays(a)
            return False
        for one in self.boards:
            if one.down <= 0 and abs(one.yards - yards) < 4 and abs(one.x - a.x) < one.half + 4:
                self.dong(one, shot)
                return True
        spot = self.way.at(self.now) if self.cart else None
        if spot and spot[2] < 4 and abs(spot[1] - yards) < 5 and abs(spot[0] - a.x) < HALF[self.size] + 4:
            self.clang(shot)
            return True
        if shot.t - shot.rolls >= 0.5:
            self.missed(shot)
            self.stays(a)
        return False

    def stays(self, a):
        """A ball that hit nothing lies there until she comes and eats it."""
        self.lying.append(Actor("y2_ball", a.x, a.y, scale=a.scale, shadow=False))
        if len(self.lying) > 7:
            self.lying.pop(0).remove()

    def missed(self, shot):
        if shot.mine:
            self.line_of = self.sure = 0
            if shot.off:
                # big enough to read, right where the ball came down
                wide = len(shot.off) * 5 + 12
                self.says.text, self.said = shot.off, 0
                self.says.x, self.says.y = clamp(shot.actor.x, wide, 640 - wide), shot.actor.y - 12
        return False

    def counts(self, shot, at, much=1):
        if shot.mine:
            self.adds(3 if shot.gold and much == 1 else much, at, shot.gold)

    def adds(self, much, at, gold):
        """A hit. Three in a row and the next ball is gold, and that one counts three."""
        self.hits += much
        self.score = self.hits
        self.since_hit = 0
        self.sure += 1
        self.float("+%d" % much, at, "good" if much > 1 else "plain")
        self.line_of = 0 if gold else self.line_of + 1
        if self.line_of >= 3:
            self.line_of, self.gold = 0, True
            self.says.text, self.says.x, self.says.y, self.said = "Gold ball, 3 points", 548, 224, -0.5
        self.tell()

    def dong(self, one, shot):
        self.sound("plank")
        self.burst("sparks", (one.x, one.y - 40 * small(one.yards)), 6)
        self.freeze(0.04)
        self.counts(shot, (one.x, one.y - 70 * small(one.yards)))
        self.run(self.lies_down(one, 2.4 if self.part == "signs" else 99999, 3))

    def lies_down(self, one, seconds, spins=0):
        """It spins around, falls on its back, and after so many seconds it gets up again."""
        one.down = seconds
        for n in range(spins):
            for look in (1, 2, 1, 0):
                if one.down != seconds:
                    return                                  # somebody has put it up again already
                one.picture = one.look % look
                yield 0.035
        one.picture = one.look % 3
        yield 0.06
        one.picture = one.look % 4
        if seconds < 90:
            yield seconds
            if one.down < 90:
                yield from self.stands_up(one)

    def stands_up(self, one):
        one.picture = one.look % 3
        yield 0.06
        one.picture, one.down = one.look % 0, 0
        one.hop(5, 0.15)

    def clang(self, shot):
        c = self.cart
        self.jolt = 1
        self.sound("clang")
        self.run(self.scares_crow())
        self.burst("sparks", (shot.actor.x, c.y - 20), 8)
        self.freeze(0.05)
        self.shake(2 if self.size != "l" else 4, 0.15)
        for n in range(2 if self.size == "s" else 3):
            self.throws_ball(c.x, c.y, HALF[self.size])
        if self.part == "long":
            self.burst_at = c.x, c.y - c.z
        self.counts(shot, (c.x, c.y - HALF[self.size] * 1.5), 5 if self.part == "long" else 1)
        if self.part in ("far", "middle", "umbrella") and random.random() < 0.4:
            self.honk(far=self.size == "s")

    def scares_crow(self):
        """It sits on the basket and takes off at every loud noise."""
        if not self.crow.there:
            return
        crow, self.crow.there = self.crow, False
        crow.flip = False
        for n in range(24):
            crow.picture = "pigeon-up" if n % 4 < 2 else "pigeon-down"
            crow.x += 4
            crow.z += 6 - n * 0.12
            yield 0.05
        yield random.uniform(3, 6)
        crow.flip = True
        for n in range(20):
            crow.picture = "pigeon-up" if n % 4 < 2 else "pigeon-down"
            crow.x, crow.z = 606 + 90 * (1 - n / 19), 110 * (1 - n / 19) ** 1.4
            yield 0.05
        crow.picture, crow.x, crow.z, crow.there = "pigeon", 606, 0, True

    def throws_ball(self, x, y, half):
        """A ball that jumps out of the cage."""
        self.loose.append([Actor("y2_ball", x, y, z=half, scale=clamp(half / 90, 0.25, 0.8), shadow=False), random.uniform(-90, 90), random.uniform(60, 150), 0])

    def boing(self, shot):
        """Off the umbrella and back onto their own roof."""
        self.sound("boing")
        shot.off = "Only tap"
        self.missed(shot)
        self.shade.pop(1.1)
        ball = Actor("y2_ball", shot.actor.x, shot.actor.y, z=80, shadow=False, layer="air", scale=0.8)
        self.run(self.onto_roof(ball))

    def onto_roof(self, ball):
        yield ball.toss(ball.x + 40, 40, 0.7, high=60)
        self.sound("pock")
        self.shake(1, 0.1)
        ball.remove()

    def smashes(self):
        """She's right there, and every tap gets her. But only what shines counts."""
        self.rest, self.swung = 0.27, 0
        x, y = self.rx, 180
        close = self.shines and abs(self.front.x + self.shines.off[0] - x) < 34
        if self.shines:
            y = 262 + self.shines.off[1]
        if close:
            x = self.front.x + self.shines.off[0]
        self.sound("iron")
        ball = Actor("y2_gold" if self.gold else "y2_ball", *MAT, shadow=False, layer="air")
        self.run(self.smash(ball, x, y, close, self.gold))
        self.gold = False

    def smash(self, ball, x, y, close, gold):
        yield ball.toss(x, y, 0.16, high=24)
        ball.remove()
        if self.part != "smash" or abs(self.front.x - x) > 110:
            return
        self.jolt = 1
        self.throws_ball(x, 262, 262 - y)
        if self.shines and not close:
            self.sound("pock")
            return
        self.sound("clang")
        self.burst("sparks", (x, y), 8)
        self.shake(3, 0.12)
        self.adds(3 if gold else 1, (x, y - 20), gold)
        if close and self.shines:
            self.shines.flash()
            self.left_on -= 1
            if self.left_on <= 0:
                self.falls_off()

    def falls_off(self):
        """The second hit, and it sails away in a high curve."""
        part = self.shines
        x, y = self.front.x + part.off[0], part.off[1] + 16
        self.front.drop(part)
        part.lit, part.x, part.y, part.z, part.angle = False, x, 262, -y, 0
        self.sound("falls")
        self.freeze(0.06)
        self.loose.append([part, random.choice((-190, 190)), 330, random.choice((-500, 500))])
        self.next_part()

    def flies(self, dt):
        """What jumped out of the cage or fell off the cart, and the smoke."""
        for one in self.loose[:]:
            a, side, up, turns = one
            a.x += side * dt
            a.z += up * dt
            a.angle += turns * dt
            one[2] = up - 620 * dt
            if a.z <= 0 and up < 0 and not turns:
                a.z, one[2], one[1] = 0, -up * 0.45, side * 0.6
                if one[2] < 40:
                    self.loose.remove(one)
                    a.remove()
            elif a.z < -120:
                self.loose.remove(one)
                a.remove()
        for one in self.puffs[:]:
            a, t = one
            one[1] = t + dt
            a.z += 34 * dt
            a.scale, a.alpha = min(1, 0.5 + t * 0.6), clamp(1.2 - t, 0, 1)
            if t > 1.2:
                self.puffs.remove(one)
                a.remove()

    def somebody_else(self):
        """The others from the team hit too. Nobody sees them, but their balls come in from the sides."""
        if len(self.out) < 4:
            left = random.random() < 0.5
            shot = Shot(self, random.randint(120, 470), random.choice((38, 60, 86, 108, 138, 160)), begin=(-20, 268) if left else (660, 268), mine=False)
            shot.seconds *= 1.2
            self.out.append(shot)

    def stands(self, dt):
        """How Thor stands, what his club does, and which balls lie next to the mat."""
        if self.part == "end":
            self.tee.alpha = self.halo.alpha = 0
            return
        if self.fill is not None:
            pose, angle = ("y2_hit", 48 + 60 * self.fill / 0.12) if self.fill < 0.12 else ("y2_ready", 108 + 110 * min(1, self.fill))
        elif self.swung < 0.06:
            pose, angle = "y2_hit", 48
        elif self.swung < 0.3:
            q = min(1, (self.swung - 0.06) / 0.12)
            pose, angle = "y2_through" if q < 1 else "y2_done", 20 - 200 * q
        else:
            pose, angle = "y2_hit", 48
        if self.thor.picture != pose:
            self.thor.picture = pose
            self.thor.drop(self.club)
            self.thor.attach(self.club, *HAND[pose], behind=True)
        self.club.angle = angle
        self.tee.alpha = 0 if self.rest > 0.25 or self.stock < 1 else 1
        self.tee.picture = "y2_gold" if self.gold else "y2_ball"
        self.halo.alpha = (0.7 + 0.3 * math.sin(self.now * 8)) if self.gold and self.tee.alpha else 0
        for n, one in enumerate(self.spare):
            one.alpha = 1 if self.stock >= n + 2 else 0

    def demo(self):
        # the start card hangs right where she stands
        self.host.x = 218
        # and the signs on the left would be behind the card or behind her
        for one, x in zip(self.boards, (290, 350, 300)):
            one.x = x
        while True:
            up = [one for one in self.boards if one.down <= 0]
            spot = self.way.at(self.now) if self.cart else None
            if not spot and not up:
                yield 0.1
                continue
            one = up[self.swings % len(up)] if up else None
            yards = spot[1] if spot else one.yards
            for _ in range(14):
                off = (self.light.x if spot else one.x) - self.rx
                if abs(off) < 6:
                    break
                yield self.hold("right" if off > 0 else "left", 0.05 if abs(off) < 60 else 0.12)
            yield self.hold("space", held_for(yards, self.stay) + LATE)
            yield 1.5
