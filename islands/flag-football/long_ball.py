"""Away at Sumner in the third year. Our quarterback throws it far, he has to be under it when it comes down, and whoever jumps first has it."""
import math
import random
from minigame import Actor, Line, clamp, crowd, pictures, shuffled
from field import DEEP, FAR, FEET, LONG, PAST, WHITE, WIDE, YARD, ZONE, Field
from first_game import FirstGame
from opening_night import AWAY, HOME, OURS, Gate, OpeningNight, Rival, Watcher
from players import BIG, FAST, FIST, RUN, Player, Runner, team

SUMNER = team("sumner", 6)
# Thor when he throws himself at the ball
pictures("thor_dives.png", 92, 58, ["dives%d" % i for i in range(4)], whole=True)
# and when he jumps: he turns around to see the ball, and then he has it between his paws
pictures("thor_reaches.png", 72, 100, ["thor-reaches", "thor-has-it"], whole=True)
pictures("sumner_jumps.png", 60, 98, [who + "-jumps" for who in SUMNER], whole=True)
pictures("sun_glare.png", 400, 300, ["sun_glare"], whole=True)
pictures("quarterback.png", 164, 200, ["qb-ready", "qb-thrown"], whole=True)

# how close to the middle of the ring he has to be to catch it on his feet, and how far he can throw himself
NEAR, DIVE = 2.1, 6.5
# the two rings meet that long before the ball comes down, and he can jump that much sooner or later
MEET, SOON, LATE = 0.34, 0.13, 0.16
# how far in front of the quarterback he starts, how long she holds the ball, and where she stands on the screen
AHEAD, HOLDS, QB = 5.5, 0.75, (150, 314)
LEAVES = ["yellow-leaf", "maple-leaf", "curled-leaf", "thin-leaf"]
# where the ball leaves her hand
HAND = (222, 62)
# the row of the screen where this field ends. We see it from lower down than the others, so there's room for the valley
EYE = 92
DROP = FEET - EYE
# the six light poles, and what color they and the evening give everybody
LAMPS, EVENING, NIGHT = ((218, 53), (418, 53), (182, 35), (458, 35), (96, 7), (544, 7)), "#ffd6cc", "#c6d6ff"
FANS, FANS_AT_NIGHT = "#c79fb6", "#8c9fd6"

# how high over his feet his paws are when he reaches up, and how high he jumps
PAWS, HIGH = 118, 40
# every ball she throws: what the line on top says, what's under it, how long it's in the air, how far to the side it comes down, how many
# of them want it too, how far from the end zone it starts, and who's behind them, one row after the other
THROWS = (("Run to the yellow ring!", "Jump when the two rings meet.", 2.5, (4, 7), 0, 42, (1, 1)),
          ("She wants the ball too.", "Jump before she does!", 2.4, (5, 8), 1, 43, (1, 2)),
          ("The sun is in your eyes.", "Follow the shadow of the ball!", 2.9, (6, 9), 1, 45, (2, 1)),
          ("It's too far away. Dive for it!", "Run there, and press Space.", 1.95, None, 0, 18, ()),
          ("This one is short and fast!", "Be quick, and then run!", 1.35, (3, 5), 0, 47, (1, 2, 1)),
          ("It's windy, so the ring moves.", "Two of them want the ball now.", 2.8, (5, 9), 2, 45, (2, 1)))
SUNNY, WINDY = 2, 5


class Valley(Field):
    """The field at Sumner. Behind its end the sun goes down over the valley, and later it's night."""

    def __init__(self, up, end, light, air):
        # joint is far over the picture, so everything else on the floor lies on top of it
        self.night = Actor("night_sumner", 320, -500, joint=(344, 134 - EYE - 500), layer="floor", shadow=False, alpha=0)
        Field.__init__(self, up, end, light, air)

    def spot(self, side, up):
        size = self.size(up)
        return 320 + side * YARD * size, EYE + DROP * size

    def put(self, actor, side, up, big=1, high=0):
        ahead = up - self.up
        if ahead > FAR or ahead < -PAST:
            actor.alpha = 0
            return
        size = DEEP / (DEEP + max(ahead, 0.8 - DEEP))
        actor.alpha = min(1, (FAR - ahead) / 6)
        actor.x, actor.y, actor.scale = 320 + side * YARD * size, EYE + DROP * size, size * big
        if high:
            actor.z = high * YARD * size

    def _row(self, points, up, parts):
        size = self.size(up)
        y = round(EYE + DROP * size, 1)
        for left, right in parts:
            points.append((round(320 + left * YARD * size, 1), y))
            points.append((round(320 + right * YARD * size, 1), y))
            points.append(None)


class Cover(Player):
    """Somebody from Sumner who wants the ball too. She runs in front of him with her eyes on the ball, and she jumps a moment before it's there."""

    def __init__(self, name, side, gap, off, jumps):
        Player.__init__(self, name)
        # how far in front of him she is, which side of the ring she goes for, and how long before the ball comes down she jumps
        self.side, self.gap, self.off, self.jumps = side, gap, off, jumps
        self.leap, self.ends_at = None, 1.1
        self.steps = gap * 2.3

    def goes(self, game, ring, left, dt):
        """One step of her while the ball is in the air."""
        want = clamp(ring + self.off - self.side, -1, 1)
        if self.leap is None:
            self.side += clamp((ring + self.off - self.side) * 4, -8.2, 8.2) * dt
            self.gap += (self.ends_at - self.gap) * min(1, dt * 1.5)
            self.runs(dt)
            if left < self.jumps:
                self.leap = 0
        else:
            self.leap += dt
            self.side += want * 1.5 * dt
            self.looks("jumps")
            # she leans toward the ball
            self.angle = clamp(-self.off * 5, -13, 13)
        self.up = game.him + self.gap

    @property
    def z_now(self):
        return 40 * math.sin(clamp(self.leap / 0.6, 0, 1) * math.pi) if self.leap is not None else 0


class LongBall(OpeningNight):
    """Four long balls with two tries each, one of Sumner's that he can take away from them, and then the last one over the whole field."""
    title = "Down the hill"
    how = "Our quarterback throws the ball really far. Get to the yellow ring, jump when the two rings meet, and run to the end zone."
    controls = [("arrows", "run"), ("space", "jump, and spin when you have the ball"), ("mouse", "run there, click to jump")]
    sides = ("BLHS", "Sumner")
    colors = ("#3fb3a6", "#7a4ab0")
    goals = ("Score three touchdowns", "Get more than 30 points", "Win with the last ball")
    scene, them, fans = "stage_sumner", SUMNER, "purple"
    light, air = 320, EVENING
    cold = False
    learns = ("jump", "turn", "spin", "dive")

    def start(self):
        # who wants the ball too, and who's still free to come onto the field
        self.covers, self.names = [], []
        # the ball in the air, the one who throws it, and what he does about it: "free" while he runs without it, then "up" or "dives"
        self.air = self.qb = None
        self.free = self.taken = False
        self.does_now = None
        # how far ahead of us he is, if we stand still, and how long he can't jump again
        self.ahead, self.holds, self.tired = 0, False, 0
        self.wind = 0
        # what year one has, and what's on the field
        self.nth, self.wet, self.misses, self.pace = 0, False, 0, FAST
        self.ready = self.last = self.live = self.half = self.scored = False
        self.ran = self.slowed = self.tough = self.push = self.touchdowns = self.breath = self.turn = self.line = 0
        self.meets = self.down_there = self.extra = self.rolled = self.there = self.hint = None
        self.puddles, self.team, self.scenery, self.girls = [], [], [], []
        self.lesson, self.waited, self.task = list(self.learns), 0, ()
        self.field = Valley(LONG - THROWS[0][5], "end_sumner", self.light, self.air)
        self.thor = Runner(self.field)
        self.digits = [Actor("digit0", 0, 0, joint="middle", shadow=False) for i in range(4)]
        self.places()
        self.weather()
        self.pigskin = Actor("football_big", joint="middle", alpha=0, layer="air", shadow=False)
        # its shadow on the grass, and the light when he looks right into the sun
        self.shadow = Actor("football", joint="middle", alpha=0, layer="floor", shadow=False, tint="#04141c")
        self.glare = Actor("sun_glare", 320, EYE - 28, joint="middle", alpha=0, layer="air", shadow=False)
        self.mark = Line([], "#ffd23f", 3, layer="floor")
        self.ring = Line([], "#fff6d6", 2, layer="floor")
        self.lines_up(LONG - THROWS[0][5])

    # ---- the stadium

    def rolls(self):
        """Everything around the field goes by, like in year one, only from lower down."""
        up = self.field.up
        if up == self.rolled:
            return
        everything = self.rolled is None or abs(up - self.rolled) > 1
        self.rolled = up
        self.turn += 1
        turn = self.turn
        for actor, side, at, big, high, reach in self.scenery:
            turn += 1
            far = at - up
            if far > 13 and turn % (4 if far > 26 else 2) and not everything:
                continue
            if far > reach or far < -PAST:
                actor.alpha = 0
                continue
            size = DEEP / (DEEP + max(far, 0.8 - DEEP))
            actor.x, actor.y, actor.scale = 320 + side * YARD * size, EYE + DROP * size, size * big
            actor.alpha = 1 if far < reach - 6 else (reach - far) / 6
            if high:
                actor.z = high * YARD * size
        self.board()

    def weather(self):
        self.run(self.gulls())

    def gulls(self):
        """Three gulls on their way home, over the firs."""
        birds = [Actor("gull", 0, 44 - 9 * (i % 2), scale=0.5, tint="#c08a90", shadow=False) for i in range(3)]
        while True:
            for i, bird in enumerate(birds):
                bird.x = -20 - 36 * i
                bird.glide(780 - 36 * i, bird.y, 24)
            for flap in range(130):
                for i, bird in enumerate(birds):
                    bird.picture = "gull-flap" if (flap + 2 * i) % 7 < 3 else "gull"
                yield 0.18

    def places(self):
        """Purple everywhere, down to the rail. Only one corner on the right is ours, with our team in front of it."""
        air = self.field.air
        self.home, self.guests, self.things = [], [], []
        for up in range(3, 90, 6):
            reach = 96 if up % 24 == 3 else FAR
            for side in (-1, 1):
                ours = side > 0 and up in (21, 27, 57, 63)
                # six rows up to the wall, and two more in front of the gap to the next ones, so there's no empty bench down at the rail
                for rows, wide, off, at in ((6, 112, 30.7, up), (2, 72, 28.9, up + 3)):
                    people = crowd("stand", rows=rows, colors="panthers" if ours else "purple", x=0, y=0, wide=wide, full=1, mix=at + 40 * side, tint=FANS)
                    (self.home if ours else self.guests).append(self.puts(people, side * off, at, 1.6, 0.3, reach))
        self.ours = [self.puts(Watcher(who, tint=air), 17.4, 9 + i * 11, BIG) for i, who in enumerate(OURS[1:6])]
        self.lake = [self.puts(Watcher(who, tint=air), -17.4, 13 + i * 11, BIG) for i, who in enumerate(SUMNER[:5])]
        self.lake += [self.puts(Watcher(who, tint=air), -18.8, 6 + i * 9, BIG) for i, who in enumerate(AWAY)]
        for side in (-WIDE, WIDE):
            self.puts(Actor("cone", 0, 0), side, LONG + ZONE, 0.8)
        # the two at the corners of the end zone fly away when he slides into them
        self.cones = [self.puts(Actor("cone", 0, 0), side, LONG, 0.8) for side in (-WIDE, WIDE)]

    def blows(self):
        """Leaves in the wind, all across the field."""
        while self.wind:
            leaf = Actor(random.choice(LEAVES), -20 if self.wind > 0 else 660, random.uniform(120, 290), z=random.uniform(10, 90), layer="air", shadow=False,
                         scale=random.uniform(1, 2), angle=random.uniform(0, 360))
            seconds = random.uniform(0.8, 1.4)
            leaf.glide(680 if self.wind > 0 else -40, leaf.y + random.uniform(-20, 40), seconds)
            leaf.turn(leaf.angle + 500, seconds)
            self.after(seconds, leaf.remove)
            yield 0.07

    def blinds(self):
        """The sun is right over the end zone, and he looks into it."""
        while self.nth == SUNNY:
            self.glare.alpha += (0.62 + 0.12 * math.sin(self.time * 2.3) - self.glare.alpha) * 0.06
            yield
        while self.glare.alpha > 0.02:
            self.glare.alpha *= 0.94
            yield
        self.glare.alpha = 0

    # ---- before she throws

    @property
    def him(self):
        """How far up the field he is."""
        return self.field.up + self.ahead

    def rows(self, line):
        return ()

    def clean(self, line):
        """Everybody from the last play goes."""
        OpeningNight.clean(self, line)
        for one in self.covers:
            one.remove()
        if self.qb:
            self.qb.remove()
        self.covers, self.qb, self.air, self.has_it = [], None, None, None
        self.free = self.taken = self.holds = False
        self.does_now, self.ahead, self.tired, self.wasted = None, 0, 0, 0
        self.names = shuffled(SUMNER)
        thor = self.thor
        thor.picture, thor.scale, thor.z = "thor", BIG, 0

    def lines_up(self, line, side=5):
        """The quarterback stands big in front of us with the ball, and he waits at the line."""
        self.clean(line - AHEAD)
        self.ahead = AHEAD
        self.pigskin.alpha = 0
        self.free = True
        self.thor.side, self.thor.rush, self.thor.fast = side, 0, 0
        self.qb = Actor("qb-ready", QB[0], QB[1], scale=BIG, joint="bottom", layer="air", shadow=False, tint="#ffffff" if self.field.air == EVENING else NIGHT)
        self.field.roll()
        self.rolls()
        self.shifts()

    def shifts(self):
        """Puts him as far ahead of us as he is, with everything he wears."""
        thor, field = self.thor, self.field
        thor.x, thor.y = field.spot(thor.side, self.him)
        thor.scale = big = BIG * field.size(self.him)
        belt = thor.belt
        belt.x, belt.y, belt.z, belt.scale = thor.x, thor.y + 0.2, thor.z + 15 * big, big
        thor.ball.alpha = 0
        thor.shade.under(thor, field.light)
        for flag in thor.flags:
            if flag.hung:
                flag.hangs(0, thor.rush / 11)

    # ---- the ball in the air

    def throw(self, hand, seconds, far, wants, wide=46, high=8):
        """Off it goes. It comes down on the ring just when he gets there, or out in the corner where he can't run to."""
        here = self.thor.side
        # the very first one always goes to the left, away from the start sign
        way = -1 if here > 7 or "jump" in self.lesson else 1 if here < -7 else random.choice((-1, 1))
        side = clamp(here + way * random.uniform(*far), 2.5 - WIDE, WIDE - 2.5) if far else way * (WIDE - 1.6)
        self.air = {"gone": 0, "of": seconds, "side": side, "wind": self.wind, "hand": hand, "wide": wide, "high": high,
                    "far": not far, "tip": self.last, "start": -4}
        early = 0.2 + self.tough * 0.01
        for i in range(wants):
            off = ((3.5, -3.6), (-4.2, 3.7, 0.2))[wants > 2][i] * way
            self.covers.append(Cover(self.names.pop(), clamp(side - way * (3 + 3 * i), -13, 13), 7 + 2 * i, off, early - i * 0.03))
            self.covers[-1].ends_at = (1, 1.3, 2.6)[i]
        self.sound("whoosh")

    @property
    def left(self):
        """How long until it comes down."""
        return self.air["of"] - self.air["gone"]

    def flies(self, dt):
        """One step of the ball and its two rings on the grass."""
        air, field, thor = self.air, self.field, self.thor
        air["gone"] += dt
        air["side"] = clamp(air["side"] + air["wind"] * dt, 1.6 - WIDE, WIDE - 1.6)
        left, k = max(0, self.left), min(1, air["gone"] / air["of"])
        up = self.him + (max(thor.fast, FAST) if thor.runs else 0) * left
        size = field.size(up)
        self.casts(k, up)
        if self.nth == SUNNY and left > 1.05:
            # he can't see where it comes down yet
            self.mark.points = self.ring.points = []
        else:
            self.rings(air, left, up)
        # first it gets smaller, because it flies away from us, and then it comes down and gets bigger and bigger
        x, y = field.spot(air["side"], up)
        ball, (hx, hy) = self.pigskin, air["hand"]
        turn = 0.42
        if k < turn:
            part = 1 - (1 - k / turn) ** 2
            ball.y, wide = hy + (air["high"] - hy) * part, air["wide"] + (9 - air["wide"]) * part
        else:
            part = (k - turn) / (1 - turn)
            ball.y = air["high"] + (FEET - PAWS - HIGH - air["high"]) * part ** 1.7
            wide = 9 + 112 * min(1, part * 1.12) ** 2.6
        far = 1 - (1 - k) ** 1.6
        ball.x = hx + (x - hx) * far
        if left < 0.22:
            # the last bit it falls away from us again, into his paws
            near = 1 - left / 0.22
            wide += (34 - wide) * near
            if self.taken:
                ball.x += (thor.x - ball.x) * near
        self.shows_ball(wide)
        ball.angle += 620 * dt
        for one in self.covers:
            if one.leap is None or one.leap < 0.6:
                one.goes(self, air["side"], left, dt)
            else:
                self.after_it(one, dt)
        if left <= 0:
            self.lands()

    def rings(self, air, left, up):
        """As long as they haven't met the outer one shrinks, and then it's bright for a moment."""
        self.draws(self.mark, up, NEAR)
        self.draws(self.ring, up, NEAR + 7.5 * max(0, left - MEET) / (air["of"] - MEET))
        self.ring.color = "#ffffff" if left > MEET else "#7dffb0"
        self.ring.wide = 2 if left > MEET else 4

    def casts(self, k, up):
        """The shadow of the ball runs over the grass from her to the ring."""
        air, field, shadow = self.air, self.field, self.shadow
        self.lies = air["start"] + (air["side"] - air["start"]) * k
        up = field.up + 3 + (up - field.up - 3) * min(1, k * 1.15)
        size = field.size(up)
        shadow.x, shadow.y = field.spot(self.lies, up)
        shadow.scale, shadow.alpha = 1.9 * size, 0.55

    def shows_ball(self, wide):
        """The ball as wide as that. Close to us it's the big painting."""
        ball, big = self.pigskin, wide > 32
        what = "football_big" if big else "football"
        if ball.picture != what:
            ball.picture = what
        ball.alpha, ball.scale = 1, wide / (122 if big else 22)

    def draws(self, line, up, wide):
        """A ring that lies on the grass where the ball comes down."""
        x, y = self.field.spot(self.air["side"], up)
        size = self.field.size(up)
        r = wide * YARD * size
        line.points = [(round(x + math.cos(i * 0.3307) * r, 1), round(y + math.sin(i * 0.3307) * r * 0.42, 1)) for i in range(20)]

    def waits_for_him(self):
        """The first ball of every kind waits in the air until he's there and jumps. True while it does."""
        what = "dive" if self.air["far"] else "jump"
        if what not in self.lesson or self.left > MEET or self.does_now:
            return False
        far = self.air["side"] - self.thor.side
        close = NEAR * 0.7 if what == "jump" else DIVE * 0.8
        self.waited += self.dt
        if self.waited > 7:
            self.learned(what)
            return False
        self.call("To the yellow ring!" if abs(far) > close else "Jump!" if what == "jump" else "Dive!")
        self.shows_key("space" if abs(far) < close else "right" if far > 0 else "left")
        return True

    # ---- his hands

    def does(self):
        """A jump or a dive as long as he doesn't have the ball, and a spin after that."""
        thor = self.thor
        if not self.free:
            return FirstGame.does(self)
        if not self.air or self.does_now or self.tired > 0:
            return
        left = self.left
        far = self.air["side"] + self.air["wind"] * left - thor.side
        # the very last one is the hardest
        tight = 0.9 if self.last else 1
        good = MEET - LATE * tight < left < MEET + SOON * tight
        what = "dive" if self.air["far"] else "jump"
        if what in self.lesson and good and abs(far) < DIVE:
            self.learned(what)
        ready = [one.jumps for one in self.covers if one.leap is None or one.leap < 0.6]
        first = max(ready) if ready else 0
        if abs(far) < NEAR:
            self.does_now = "up"
            thor.picture = "thor-reaches"
            thor.jump(HIGH, 0.62)
            self.sound("whoosh")
            self.taken = good and left > first
            self.why_not = "Too early!" if left > MEET else "She was first!" if ready else "Too late!"
        elif abs(far) < DIVE and left < 1 and not self.air["tip"] and thor.rush * far > 0:
            self.does_now = "dives"
            self.taken = good or 0 < left - MEET < SOON + 0.08
            self.why_not = "Too early!" if left > MEET else "Too late!"
            self.dives(far, left)
        else:
            thor.jump(20, 0.4)
            self.wastes(0.9)
            return self.float("Too far away" if left < 1.2 else "Too early", thor, "bad")
        if self.taken:
            self.slow(1.1 if self.last else 0.7, thor, 0.3)

    def wastes(self, rests):
        """A jump for nothing. He has to rest then, and after the second one for the same ball he can't jump again until it's down."""
        self.wasted += 1
        self.tired = rests
        if self.wasted > 1 and self.air and ("dive" if self.air["far"] else "jump") not in self.lesson:
            self.tired = max(rests, self.left)

    def dives(self, far, left):
        """He throws himself to the side, as far as he can."""
        thor, way = self.thor, 1 if far > 0 else -1
        self.down_there = one = Actor("dives0", thor.x, thor.y + 1, scale=BIG, flip=way < 0, tint=self.field.air)
        thor.alpha = 0
        self.sound("whoosh")
        reach = min(abs(far) - 1.6, 4.6) if self.taken else 3.4
        thor.side = clamp(thor.side + way * reach, -WIDE, WIDE)
        thor.rush = 0
        one.glide(320 + thor.side * YARD, thor.y + 1, max(0.3, left))
        self.run(self.stretches(one, max(0.3, left), way))

    def stretches(self, one, seconds, way):
        """Up, long, and down on his belly."""
        gone = 0
        while gone < seconds:
            gone += self.dt
            k = min(1, gone / seconds)
            one.picture = "dives%d" % (0 if k < 0.2 else 1)
            one.z = 30 * math.sin(k * math.pi)
            yield
        one.z = 0
        one.thump(2)
        for cone in self.cones:
            if self.scored and abs(cone.x - one.x) < 150 and cone.alpha:
                self.scenery = [thing for thing in self.scenery if thing[0] is not cone]
                cone.toss(cone.x + way * 90, cone.y - 30, 0.8, 90)
                cone.turn(way * 700, 0.8)
        for i in (2, 3):
            one.picture = "dives%d" % i
            self.burst("dust", (one.x + way * 40, one.y - 4), 4)
            yield 0.08

    # ---- it comes down

    def tips(self):
        """All four of them have a hand on it, and it jumps up once more. If he was there in time it doesn't go far."""
        thor, ball, mine = self.thor, self.pigskin, self.taken
        thor.picture = "thor-reaches" if thor.z else "thor"
        self.shake(5)
        self.slow(0.9, thor, 0.35)
        self.sound("backboard")
        self.sound("gasp")
        self.burst("stars", (ball.x, ball.y), 10)
        way = -1 if thor.side > 0 else 1
        side = clamp(thor.side + way * (3 if mine else 6), 2 - WIDE, WIDE - 2)
        self.air = {"gone": 0, "of": 1.6, "side": side, "wind": 0, "hand": (ball.x, ball.y), "wide": 60, "high": 30, "far": False, "tip": False, "start": thor.side}
        # and whoever jumps too early for this one has lost it
        self.taken, self.tired, self.wasted, self.does_now, thor.runs = False, 0, 1, None, False
        self.asks("You tipped it! Now catch it!" if mine else "She tipped it! Now catch it!")
        if not mine:
            her = self.covers[0]
            her.leap, her.off, her.jumps, her.ends_at = None, way * 2.7, 0.2, 1

    def lands(self):
        """Either he has it, or she has it, or it's on the grass."""
        if self.air["tip"]:
            return self.tips()
        close = abs(self.air["side"] - self.thor.side) < NEAR
        self.air, self.free = None, False
        self.shadow.alpha = 0
        self.mark.points = self.ring.points = []
        self.thor.alpha = 0 if self.does_now == "dives" else 1
        if self.taken:
            return self.caught()
        ball = self.pigskin
        why = self.why_not if self.does_now else "Jump!" if close else "Too far away"
        self.bad(self.down_there or self.thor, why)
        self.sound("ball_down")
        if self.covers and not self.last:
            # she has it over her head, and everybody in purple is happy
            self.has_it = self.covers[0]
        else:
            ball.toss(ball.x + 60, FEET + 8, 0.5, 30)
        self.glad(self.lake, 1.2)
        self.ends(self.him)

    # who holds it up when he doesn't
    has_it = None

    def caught(self):
        """It's in his paws."""
        self.freeze(0.09)
        self.sound("catch")
        self.glad(self.ours, 1.4, True)
        at = (self.pigskin.x, self.pigskin.y)
        self.burst("stars", at, 14)
        if not self.last:
            self.float("Got it!" if self.does_now == "up" else "What a dive!", (at[0], 82 if self.does_now == "up" else 150), "good")
        self.live = self.does_now == "up"
        if self.live:
            self.thor.picture = "thor-has-it"
            self.thor.runs = True
            self.asks("Run to the end zone!")
        else:
            # whoever is on the grass can't run on, but the ball counts where he is, and the last one comes down right on the line
            self.scored = self.last or self.him >= LONG
            self.ends(self.him)

    # ---- every step

    def update(self, dt):
        air = self.air
        self.tired = max(0, self.tired - dt)
        if air and self.waits_for_him():
            self.thor.step(dt, self.wants(), 0)
            self.shifts()
            return
        thor, field = self.thor, self.field
        # in year one he gets faster when nobody is in front of him, and under the ball that would be too fast
        self.pace = FAST - 3 if self.free and not any(g.up > field.up for g in self.girls) else FAST
        OpeningNight.update(self, dt)
        if self.holds:
            # we stand still behind the quarterback while he's off already
            move = thor.fast * dt
            field.up -= move
            self.ahead += move
        elif self.ahead > 0:
            close = min(self.ahead, (2.5 + self.ahead * 2.2) * dt)
            self.ahead -= close
            field.up += close
        if self.air:
            self.flies(dt)
        for one in self.covers:
            if not self.air:
                self.after_it(one, dt)
            one.z = one.z_now
            one.stands(field, one.side, one.up)
        up_there = self.does_now == "up" and thor.z > 0
        if thor.picture != "thor" and thor.z <= 0:
            # he's down again
            thor.picture = "thor"
            if self.does_now == "up":
                self.does_now = None if self.air else "down"
                self.wastes(0.7)
        if self.free or self.ahead > 0:
            self.shifts()
        ball = self.pigskin
        if self.taken and not self.air:
            # he has it over his head until he's down again, and then it's under his arm
            if up_there:
                self.shows_ball(30)
                ball.x, ball.y, ball.angle = thor.x, thor.y - thor.z - PAWS, 20
                thor.ball.alpha = 0
            elif thor.alpha:
                ball.alpha = 0
            elif self.down_there:
                one = self.down_there
                self.shows_ball(28)
                ball.x, ball.y, ball.angle = one.x + (-58 if one.flip else 58), one.y - one.z - 20, 0
            else:
                # everybody is there, and he has another one over his head
                ball.alpha = 0
        elif self.has_it:
            one = self.has_it
            ball.x, ball.y = one.x + (-1 if one.flip else 1) * -FIST[0] * one.scale, one.y - one.z - (FIST[1] + 8) * one.scale
            self.shows_ball(22 * one.scale)
            ball.angle = 20

    def after_it(self, one, dt):
        """What she does when the ball is gone: she lands, and when he has it she's on the grass."""
        if one.leap is None or one.leap >= 0.6:
            one.angle = 0
            if one is self.has_it:
                one.looks("cheer", one.off > 0)
            elif (self.taken or self.last) and one.leap is not None:
                one.looks("lies", one.off > 0)
            else:
                one.looks("stand")
            return
        one.leap += dt
        if one.leap >= 0.6 and (self.taken or self.last):
            one.thump(1)

    # ---- one ball

    def add_row(self, up, many):
        """Who waits for him behind the ones who jumped."""
        fast = 2.2 + self.tough * 0.35
        if many == "sides":
            up = self.waits_at(up, 13, fast)
            some = [Gate(self.names.pop(), way, up, fast) for way in (-1, 1)]
        else:
            up = self.waits_at(up, 26, fast)
            side = clamp(self.air["side"] + random.uniform(-6, 6), -11, 11)
            some = [Rival(self.names.pop(), side, up, (i - (many - 1) / 2) * 2 if many > 1 else None, fast) for i in range(many)]
        for girl in some:
            girl.late = 0.31 - self.tough * 0.012
        self.girls += some

    def long_ball(self, line, seconds, far, wants, kinds, first=False):
        """She throws, he runs, and then he has it or not."""
        if not first:
            # for a ball into the corner he starts in the middle, so nobody knows which corner it is
            self.lines_up(line, 5 if far else 1)
        yield 0.35
        qb = self.qb
        # she leans back while he's already running
        self.holds = self.free = self.thor.runs = True
        qb.glide(QB[0] - 12, QB[1] + 4, HOLDS)
        qb.turn(-5, HOLDS)
        yield HOLDS
        qb.picture, qb.angle, qb.x = "qb-thrown", 3, QB[0] + 8
        self.throw(HAND, seconds, far, wants)
        up = self.him + FAST * seconds + 7.5
        for many in kinds:
            if up < LONG + 1:
                self.add_row(up, many)
            up += 8
        yield 0.22
        self.holds = False
        qb.glide(-230, QB[1] + 260, 0.55)
        qb.grow(BIG * 1.9, 0.55)
        self.after(0.56, self.puts_away, qb)
        yield self.until(lambda: not self.free and not self.live)

    def puts_away(self, one):
        one.alpha = 0

    def play(self):
        first = True
        for self.nth in range(len(THROWS)):
            self.darkness = self.nth * 0.035
            if self.nth == SUNNY:
                self.run(self.blinds())
            if self.nth == WINDY:
                yield from self.their_long_ball()
                self.wind = 2
                self.run(self.blows())
            yield from self.drive(first)
            first = False
            if self.nth < WINDY - 1:
                yield from self.their_ball()
        yield from self.last_ball()

    def drive(self, first=False):
        """Two tries for one kind of ball. When he catches it on the ground they go on from there, and that's not a try."""
        says, under, seconds, far, wants, line, kinds = THROWS[self.nth]
        line, tries = LONG - line, 2
        while tries:
            self.asks(says, under if tries > 1 else "This is your last try.")
            yield from self.long_ball(line, min(seconds, (LONG + 5 - line) / FAST - 1), far, wants, kinds, first)
            first = False
            self.asks()
            if self.scored:
                break
            if self.taken and self.does_now == "dives":
                line = min(self.him, LONG - 13)
                self.call("First down! We go on from here.", None, 0.9)
            else:
                tries -= 1
            yield 0.9
        self.tough = clamp(self.tough + (2 if self.scored else -1.5), 0, 8)
        if self.scored:
            yield from self.touchdown()

    def touchdown(self):
        """Six points, and one more for the kick that isn't there in flag football, so they run it in."""
        self.touchdowns += 1
        self.adds(6)
        self.float("+6", (self.thor.x, 130), "good")
        yield from self.pull_it_off()
        self.adds(1)

    def adds(self, ours, theirs=0):
        """Somebody scored. It's on the scoreboard right away, and he gets his stars. The third one is only there for the last ball."""
        self.score += ours
        self.theirs += theirs
        self.board()
        if self.touchdowns > 2:
            self.earn(1)
        if self.score > 30:
            self.earn(2)

    # ---- the other team

    def answers(self):
        """What they get when they have the ball. They go for two after a touchdown, so they're a little ahead again, but one of ours is always
        enough. When they're ahead already, or nobody has a point yet, we stop them."""
        behind = self.score - self.theirs
        return 0 if behind <= 0 else 7 if behind in (2, 9) else 8

    def they_answer(self):
        """The same without watching it, because it goes fast."""
        times = 0
        while self.answers():
            self.adds(0, self.answers())
            times += 1
        self.call(("We stopped them.", "Sumner scores again.", "Sumner scores twice.")[min(times, 2)], None, 1.2)
        self.glad(self.lake if times else self.ours, 1, times > 0)
        if not times:
            self.sound("whistle")
        yield 0.9

    def their_ball(self):
        """They answer. The second and the fourth time it goes fast."""
        if self.nth % 2:
            yield from self.they_answer()
            return
        more, field = self.answers(), self.field
        self.call("Sumner has the ball.")
        runner, mate = Player(random.choice(SUMNER)), Player(random.choice(OURS[1:]))
        ball = Actor("football", joint="middle", scale=1.1)
        side, up, stops = -7 if self.thor.side > -3 else 6, field.up + 27, field.up + 7
        while up > (field.up - 3.6 if more else stops):
            dt = self.dt
            up -= 18 * dt
            side += math.sin(self.time * 7) * 5 * dt
            runner.runs(dt, 1.4)
            runner.stands(field, side, up)
            mate.runs(dt, 1.4)
            mate.stands(field, side + 2.4, up + (2.6 if more else max(0.4, (up - stops) * 0.4)))
            ball.x, ball.y, ball.scale = runner.x - 16 * runner.scale, runner.y + 0.1, runner.scale
            ball.z, ball.angle = 30 * runner.scale, 72
            yield
        if more:
            self.adds(0, more)
            self.call("Sumner scores.", None, 1.2)
            self.glad(self.lake, loud=True)
        else:
            self.call("We stopped them.", None, 1.2)
            self.sound("whistle")
            self.glad(self.ours, 1)
        yield 0.6
        for one in (runner, mate, ball):
            one.remove()

    def their_long_ball(self):
        """Now Sumner throws one, and he can take it away from them."""
        self.clean(22)
        self.thor.side = 0
        self.asks("Sumner throws now.", "Jump before she does, and it's ours!")
        passer = Player(self.names.pop())
        passer.stands(self.field, random.choice((-3, 3)), self.field.up + 27)
        self.pigskin.alpha = 0
        yield 0.9
        passer.looks("cheer")
        yield 0.4
        self.free = True
        self.throw((passer.x, passer.y - 60 * passer.scale), 2.5, (4, 8), 1, 7, 34)
        her = self.covers[0]
        her.gap = 19
        for i, many in enumerate((2, 1)):
            self.add_row(self.field.up + 10 + 10 * i, many)
        yield self.until(lambda: not self.air)
        if self.taken:
            self.asks("It's ours! Run to the end zone!")
            yield self.until(lambda: not self.live)
            passer.remove()
            if self.scored:
                yield from self.touchdown()
            else:
                yield 0.8
            if self.answers():
                yield from self.they_answer()
        else:
            yield from self.they_answer()
            passer.remove()

    # ---- the last ball

    def last_ball(self):
        """It's dark, the lights go on, and there's one ball left. It goes over the whole field."""
        self.last, self.wind = True, 0
        self.asks()
        if self.answers():
            yield from self.they_answer()
        elif not self.theirs:
            # nobody has a point yet, so they pull him down in his own end zone
            self.adds(0, 2)
            self.call("Sumner gets 2 points.", None, 1.2)
            yield 0.9
        yield from self.lights()
        self.lines_up(14)
        self.banner("The last play", "It's %d to %d, and a touchdown wins it." % (self.score, self.theirs), 1.8)
        self.stomps = self.run(self.stomping(0.3))
        self.run(self.flashes())
        yield 1.8
        self.asks("It's really far, so run!", "Everybody jumps for it now.")
        yield from self.long_ball(14, 4.4, (9, 12), 3, (), True)
        self.asks()
        self.cancel(self.stomps)
        yield from self.wins() if self.scored else self.loses()

    def lights(self):
        """The sun is gone, and then the light poles go on, two at a time."""
        self.darkness = 0.88
        self.sound("gasp")
        self.call("It's dark now.")
        yield 0.8
        field = self.field
        field.night.alpha, field.air = 1, NIGHT
        field.fence.tint = "#8296c0"
        for one in self.home + self.guests:
            one.tint = FANS_AT_NIGHT
        for one in self.ours + self.lake + self.cones:
            one.tint = NIGHT
        thor = self.thor
        thor.tint = NIGHT
        lamps = []
        for i, (x, y) in enumerate(LAMPS):
            lamps.append(Actor(None, x, y, shines=60 + i * 26))
            if i % 2:
                self.sound("switch")
                self.shake(2, 0.12)
                yield 0.32
        self.darkness = 0
        self.cheer(self.home + self.guests, 1.4)
        yield 0.3
        for lamp in lamps:
            lamp.remove()

    def arrives(self, one, x, late):
        """Sumner's girls run too when they come onto the field."""
        if one.name not in SUMNER:
            yield from OpeningNight.arrives(self, one, x, late)
            return
        yield late
        steps = 0
        one.glide(x, one.y, 0.6)
        while abs(one.x - x) > 3:
            steps = (steps + 14 * self.dt) % 8
            one.picture = one.name + "-" + RUN[int(steps)]
            yield
        one.picture = one.name + "-stand"

    def everybody(self, ours, spots, late=0.1):
        """The team runs onto the field and stops around him."""
        self.comes(ours, spots, late)
        for one in self.team:
            one.glad = self.time + 60

    def wins(self):
        """He has it, he's in the end zone, and the whole team comes."""
        thor = self.thor
        self.touchdowns += 1
        self.adds(6)
        self.earn(3)
        self.freeze(0.15)
        self.sound("whistle-long")
        self.glad(self.ours, 60, True)
        for girl in self.covers:
            girl.remove()
        self.covers = []
        self.banner("Touchdown!", None, 1)
        # he goes to the middle, so everybody finds a place next to him
        self.meets = 0
        self.free = False
        # nobody from Sumner stays right behind them
        for one in self.lake:
            one.away = True
        # whoever came with us looks over their heads, always between two of them
        self.everybody(HOME[:6], [(way * x, -84) for x in (130, 206, 282) for way in (-1, 1)], 0.6)
        self.everybody(OURS[:6], [(way * x, y) for x, y in ((94, 0), (168, 4), (244, -2)) for way in (-1, 1)])
        yield 0.8
        where = self.down_there or thor
        self.star = star = Actor("thor_cheers", where.x, FEET + 8, scale=BIG * 1.12, tint=NIGHT)
        if self.down_there:
            self.down_there.remove()
            self.down_there = None
        thor.alpha = 0
        self.held = Actor("football", star.x, star.y, joint="middle", scale=1.7, angle=-20, shadow=False, layer="air")
        self.run(self.holds_it_up(star))
        for step in range(11):
            self.burst("confetti", (random.uniform(80, 560), random.uniform(20, 120)), 16)
            yield 0.32
        self.the_end()

    def holds_it_up(self, star):
        """He jumps in the middle of everybody with the ball over his head."""
        jump = 0
        while True:
            star.x += (320 - star.x) * min(1, self.dt * 5)
            if jump <= 0:
                star.hop(24, 0.42)
                jump = 0.46
            jump -= self.dt
            self.held.x, self.held.y, self.held.z = star.x + 37, star.y + 0.2, star.z + 106
            yield

    def loses(self):
        """It's on the grass. Sumner is happy, and his team comes to him anyway."""
        thor = self.thor
        yield 0.5
        way = 1 if thor.side > 0 else -1
        if self.down_there:
            thor.x = self.down_there.x
            self.down_there.remove()
            self.down_there = None
            thor.alpha = 1
        for girl in self.covers:
            girl.remove()
        self.covers = []
        self.meets = way * 7
        self.everybody(OURS[:4], [(way * x, y) for x, y in ((62, 4), (190, 4), (94, -26), (246, -12))])
        self.comes(SUMNER[:5], [(-way * x, y) for x, y in ((60, -16), (130, 2), (196, -14), (262, 4), (-6, -40))], 0.2)
        for one in self.team[4:]:
            one.glad = self.time + 60
        self.sound("groan")
        yield 0.3
        self.clears([320 + way * x for x in (62, 190, 94, 246)] + [320 - way * x for x in (60, 130, 196, 262)])
        yield 0.4
        # he sits down on the grass, right in the middle of them
        thor.alpha = 0
        self.down_there = Actor("thor_sits", thor.x, FEET + 1, scale=BIG, flip=way < 0, tint=NIGHT)
        self.down_there.thump(1)
        self.sound("fall_grass")
        yield 2.3
        self.the_end()

    def the_end(self):
        won = self.score > self.theirs
        self.finish("We beat Sumner!" if won else "So close", "%d to %d" % (self.score, self.theirs))
