"""Cheer, the third year. Forty cheerleaders hold one pom up each, and for the TV camera on its crane that's a picture. Thor is the dot that's missing."""
import math
import random

from minigame import Actor, Game, KeyPlate, Line, Words, clamp, pictures
from spots import BODY, EYE, HEART, LEGS, PEOPLE, RUN, SHOW, where

LOOKS = 8                                              # so many different people are on the team
STATES = "gold red orange green white blue brown pink teal down skip kick nwhite nblue ngold ndown nskip".split()
pictures("parade_team.png", 72, 142, " ".join(["dot_%s_%d" % (s, n) for n in range(LOOKS) for s in STATES]), whole=True)
pictures("parade_leaps.png", 72, 172, " ".join(["dot_leap%d_%d" % (k, n) for n in range(LOOKS) for k in range(4)]), whole=True)
# Thor is two pictures: he's in front of everybody, and what the wet street shows of him stays under his feet
for low, name in (("", "dotme_"), ("_low", "dotlow_")):
    pictures("parade_thor%s.png" % low, 144, 156, " ".join([name + "%s%d" % (c, k) for c in ("teal", "gold", "night") for k in range(5)]), whole=True)
    pictures("parade_thor_leaps%s.png" % low, 144, 186, " ".join([name + "leap%d" % k for k in range(4)]), whole=True)
pictures("parade_heads.png", 700, 48, "parade_heads_a parade_heads_b", whole=True)
pictures("parade_fans.png", 270, 76, " ".join(["parade_fans_%s%d" % (c, k) for k in range(3) for c in "abcdef"]), whole=True)
# grandma's living room: on her television the panther runs, and the last four are Thor from close up
pictures("parade_tv.png", 63, 64, " ".join(["parade_tv%d" % k for k in range(12)]), whole=True)
pictures("parade_granny.png", 170, 180, " ".join(["parade_granny%d" % k for k in range(7)]), whole=True)
pictures("parade_fire.png", 27, 50, " ".join(["parade_fire%d" % k for k in range(4)]), whole=True)
pictures("parade_table.png", 74, 110, "parade_table", whole=True)
pictures("parade_phone.png", 46, 37, "parade_phone", whole=True)
pictures("parade_front.png", 688, 118, "parade_front_a parade_front_b", whole=True)
UNDER, MINE = 61, 68                                   # so much of the picture is only what the wet street shows of them
HIGH = 65                                              # and so high over the feet is the pom
LEAP = 1.0                                             # how long a leap takes
RISES = (8, 20, 31, 38)                                # how high the four pictures of it are

# between two songs a marching band only has this: left, left, left right left
MARCH = {"snare": "x x x/2 x/2 x"}

SAYS = {"wave": "Ride on top of the wave", "shark": "Stay in front of the shark", "back": "Get on the other side of the shark"}
FIND, STAY, ROPE = "Run to the hole", "Stay in it when it moves", "Follow the end of the rope"
ROUND = [(math.sin(k * math.pi / 12), -math.cos(k * math.pi / 12)) for k in range(25)]      # a circle that begins at the top
STARS = (7, 14, 16)                                    # how many pictures each star costs, and after a lost round the first one costs less


DEEP = 400                                             # the sidewalk belongs to the street, so whoever stands there is under everybody who runs or flies over it
WIDE = 680                                             # how wide a row of heads on our side is
FRONT = 200                                            # so nobody ever stands in front of Thor


def easy(k):
    return k * k * (3 - 2 * k)


class Dot(Actor):
    """One of the team. She runs to her next spot, and when she's there her pom goes up."""

    def __init__(self, n):
        Actor.__init__(self, "dot_down_%d" % (n % LOOKS), 0, 0, shadow=False)
        self.n, self.kind = n, n % LOOKS
        self.here = self.start_at = self.end_at = (0, 0)
        self.from_beat, self.to_beat, self.way = 0, 0, "run"
        self.pom, self.wears = None, None
        self.wet = -9                                  # until when her pom hangs down, because she's standing in a puddle
        self.bump = None                               # when it's her turn to hop, in a wave that goes out from Thor
        self.rests = None                              # True or False once she stands still, and that's if she's dressed for the dark

    def puts_on(self, state, dark):
        """Which of her pictures it is. There's one set for the sun and one for under the cloud."""
        if dark:
            state = "n" + state if state in ("white", "blue", "gold", "down", "skip") else "nwhite"
        if state != self.wears:
            self.wears = state
            self.picture = "dot_%s_%d" % (state, self.kind)

    def off_to(self, x, y, pom, begins, ends, way):
        self.rests = None
        self.start_at, self.end_at = self.here, (x, y)
        self.from_beat, self.to_beat, self.way = begins, ends, way
        if way == "run":
            self.pom = None
            self.next_pom = pom
        else:
            self.pom = self.next_pom = pom

    def goes(self, beat, time, dark):
        if self.rests is dark and self.bump is None:
            return
        k = 1 if self.to_beat <= self.from_beat else clamp((beat - self.from_beat) / (self.to_beat - self.from_beat), 0, 1)
        (x, y), (u, v) = self.start_at, self.end_at
        j = easy(k) if self.way == "run" else 1 - (1 - k) * (1 - k) if self.way == "step" else k
        x, y = x + (u - x) * j, y + (v - y) * j
        self.here = x, y
        up = 0
        if self.way == "run" and 0 < k < 1:
            swing = math.sin(time * 17 + self.n)
            up = abs(swing) * 4
            self.puts_on("skip" if swing > 0 else "down", dark)
        else:
            if self.pom != self.next_pom:
                self.pom = self.next_pom
            if self.way != "run" and 0 < k < 1:
                up = 5 * math.sin(math.pi * k)
            self.puts_on(self.pom or "down", dark)
        if self.bump is not None:
            j = (time - self.bump) / 0.3
            if j > 1:
                self.bump = None
            elif j > 0:
                up += 15 * math.sin(math.pi * j)
        self.x, self.y, self.z = x, y + UNDER, up
        self.rests = dark if k >= 1 and self.bump is None else None


class OneDot(Game):
    title = "One Dot"
    how = "Your team is one big picture, and you're the dot that's missing. Run to the hole with the white ring and stay in it when it moves."
    controls = [("arrows", "run"), ("mouse", "he runs to it, click to jump over puddles"), ("space", "jump over puddles")]
    arrows_by = "mouse"
    goals = tuple(["Fill %d pictures" % n for n in STARS])
    first_star = tuple(["Fill %d pictures" % (STARS[0] - lost) for lost in (1, 2, 3)])
    scene = "parade_avenue"
    bounds = (40, 113, 600, 294)
    instruments = "snare"
    sounds_like = "fair"
    school = "Two of our cheerleaders were in the Macy's Thanksgiving Day Parade in New York in 2025."
    called = "the parade"

    def start(self):
        self.speed, self.beat, self.phase = 118, 0.0, 0.0
        self.part = "line"                             # line, team, runs, end
        self.fits = self.dark = self.guessed = self.auto = False
        self.filled = self.aside = 0
        self.missed = self.said = False
        self.gone_by = []                              # the pictures that nobody could guess
        self.row, self.frame = None, 0
        self.ready, self.whole_time, self.need, self.lit_from = 0, 0, 0.5, 0
        self.easier = min(3, self.lost_rounds)
        self.star_at = (STARS[0] - self.easier,) + STARS[1:]
        self.line_now, self.pointed, self.ran_at, self.axis, self.was_in = None, False, 0, 0, False
        self.voices = [Actor(None, x, 292, layer="air", shadow=False) for x in (92, 548)]
        self.night = Actor("parade_avenue_night", 320, 342, layer="floor", alpha=0, shadow=False)
        self.glow = Actor("parade_glow", 479, 122, layer="floor", alpha=0.7, scale=1.2, shadow=False)
        self.fans = [Actor("parade_fans_%s0" % c, x, 104 + DEEP, z=DEEP, layer="floor", shadow=False) for c, x in (("a", 115), ("b", 291), ("c", 659))]
        self.louder = 0                                # until when the people behind the barrier have their arms up
        # the barrier with the trees in it, so nobody is ever in front of a tree
        self.fences = [Actor("parade_front_a", 320, 132 + DEEP, z=DEEP, layer="floor", shadow=False)]
        self.near_ones = [Actor("parade_heads_b", 320, 324, layer="air", shadow=False), Actor("parade_heads_a", 312, 334, layer="air", shadow=False)]
        self.dots = [Dot(n) for n in range(PEOPLE)]
        self.ghost = Actor("parade_ghost", 320, 150, layer="air", alpha=0, shadow=False)
        # the ring around the hole, and how long he has been in it
        self.ring = [Line([(16 * a, 16 * b) for a, b in ROUND], color, wide, layer="air", alpha=0) for color, wide in (("#0a0612", 7), ("#ffffff", 3))]
        self.fills = [Line([], color, wide, layer="air") for color, wide in (("#0a0612", 7), ("#ffd23e", 4))]
        self.filled_to = 0
        self.thor = Actor("dotme_teal0", 200, 290 + MINE, shadow=False)
        self.low = Actor("dotlow_teal0", 200, 290 + MINE, shadow=False)
        self.px, self.py, self.vx, self.vy, self.pz = 196.0, 286.0, 0.0, 0.0, 0.0
        self.hops_since = None
        self.mousy = False
        self.last_call, self.caught, self.pressed, self.roped, self.rest = 0, False, False, False, 0
        self.hint = KeyPlate(None, "", self.thor)
        self.why, self.why_ends = Words("", 0, 0, size=2, color="#ffc08a", plate=True, layer="air", alpha=0), 0
        self.leaves = [Actor(name, 90 + 210 * k, 100, shadow=False) for k, name in enumerate(("maple-leaf", "yellow-leaf", "curled-leaf"))]
        self.birds = [Actor("pigeon", 74, 128), Actor("pigeon", 112, 134, flip=True)]
        self.count_in = Words("", 320, 70, size=3, color="#ffe9a8", alpha=0, plate=True)
        self.hole = self.hole_was = self.hole_next = (0, 0)
        self.hole_begins = self.hole_ends = 0
        self.takes(SHOW[0], 0)
        for d in self.dots:
            d.here = d.end_at
            d.goes(0, 0, False)
        self.places()
        self.drums = None
        self.run(self.show())
        self.run(self.balloons())
        self.run(self.pigeons())
        self.run(self.steam())

    # ---- the parade, one picture after the other

    def show(self):
        self.drums = self.music(MARCH, self.speed, 0.5, again=True)
        practice = "This one is only for practice"
        self.call("Run to the hole in the line", practice)
        yield self.until(lambda: self.guessed, 14)
        if self.guessed:
            # and right away what every hole does later
            yield 0.7
            self.call("Now it moves. Stay in it", practice)
            for k in range(3):
                self.moves_over()
                yield self.until(lambda: self.beat > self.hole_ends and self.fits, 4)
        yield self.until(self.on_beat(1))
        self.part = "team"
        for row in SHOW[1:-1]:
            name, life = row[0], row[3]
            if name == "wave":
                self.cloud(True)
            if name == "paw":
                self.cloud(False)
            counts = 3 if name in ("shark", "back") else 4
            self.faster(name)
            self.takes(row, counts)
            self.tells(SAYS.get(name, FIND))
            yield from self.counts_in(counts, name in ("donut", "heart", "smile", "clock", "blhs", "paw"))
            yield self.until(self.on_beat(life))
            self.missed = not self.guessed
            if self.missed:
                self.gone_by.append(name)
                self.sound("pom")
                self.says_why(self.what_was_off())
        yield from self.chase()

    def on_beat(self, more):
        """When so many counts are over."""
        then = int(self.beat + 0.5) + more
        return lambda: self.beat >= then

    def faster(self, name):
        self.speed = {"clock": 122, "snow": 126, "wave": 128, "shark": 132, "back": 138, "paw": 128}.get(name, 118) * (1 - 0.06 * self.easier)
        self.drums.speed = self.speed

    def tells(self, text):
        if self.line_now != (text, self.filled):
            self.line_now = text, self.filled
            self.call(text, "%d of 16 pictures" % self.filled)

    def says_why(self, text):
        """A word right at him, big enough to read it, and it goes where he goes."""
        self.why.text, self.why.alpha, self.why_ends = text, 1, self.time + 1.5

    def what_was_off(self):
        """One short reason why this picture didn't count."""
        if self.whole_time or self.fits:
            return "Stay in the hole longer"
        x, y = self.hole[0] - self.px, self.hole[1] - self.py
        if abs(x) + abs(y) > 110:
            return "Too far away"
        if abs(x) > abs(y):
            return "Too far left" if x > 0 else "Too far right"
        return "Too low" if y < 0 else "Too high"

    def moves_over(self):
        """In the first line the one next to the hole takes one step into it, and then the hole is where she was."""
        x, y = self.hole
        d = min(self.dots, key=lambda d: abs(d.end_at[0] - x - 32) + abs(d.end_at[1] - y))
        self.frame = 1
        self.hole_was, self.hole_next = self.hole, d.end_at
        self.hole_begins, self.hole_ends = self.beat, self.beat + 1
        d.off_to(x, y, d.pom, self.beat, self.beat + 1, "step")

    def counts_in(self, counts, aloud):
        for k in range(counts):
            if aloud:
                self.count_in.text = ("Five", "Six", "Seven", "Eight")[k + 4 - counts]
                self.count_in.alpha, self.count_in.scale = 1, 1.25
                self.count_in.grow(1, 0.2)
            yield self.until(self.on_beat(1))
        self.count_in.alpha = 0

    def spot(self, at, n):
        x, y, pom = where(at, n)
        return x + self.aside, y, pom

    def takes(self, row, counts):
        """Everybody goes to where they are in this picture."""
        self.row, self.frame = row, 0
        life, stay, frames = row[3], row[4], row[6]
        at, hole = frames[0]
        now = self.beat
        self.ready = int(now + 0.5) + counts if counts else now
        for i, d in enumerate(self.dots):
            x, y, pom = self.spot(at, i)
            far = abs(x - d.here[0]) + abs(y - d.here[1])
            d.off_to(x, y, pom, now + random.random() * 0.3, now + counts * clamp(0.5 + far / 900 + random.random() * 0.12, 0.5, 0.95), "run")
        self.hole = self.hole_was = self.hole_next = hole[0] + self.aside, hole[1]
        self.whole_time = 0
        self.need = 0.4 if row[0] == "line" else life * 60 / self.speed * (0.4 - 0.06 * self.easier)
        self.guessed = self.said = self.was_in = False
        # the first ones, the one after a miss and all of them after a lost round have their ring as soon as the team starts to run
        self.helped = self.filled < 3 or self.missed or self.easier > 0
        self.lit_from = now + 0.5 if self.helped and counts else self.ready - 1.5

    def next_frame(self, n):
        row = self.row
        stay, smooth, frames = row[4], row[5], row[6]
        if row[0] in ("ball", "wave"):
            n = min(n, len(frames) - 1)
        self.frame = n
        at, hole = frames[n % len(frames)]
        begins = self.ready + n * stay
        ends = begins + (1 if smooth else 0.7)
        for i, d in enumerate(self.dots):
            x, y, pom = self.spot(at, i)
            if (x, y) != d.end_at or pom != d.pom:
                d.off_to(x, y, pom, begins, ends, "flow" if smooth else "step")
        self.hole_was, self.hole_next = self.hole, (hole[0] + self.aside, hole[1])
        self.hole_begins, self.hole_ends = begins, ends
        if row[0] == "blhs" and self.fits:
            self.shouts("BLHS"[n % 4] + "!")
        if row[0] == "snow" and n == 3:
            self.shouts("His head!")

    # ---- every step

    def update(self, dt):
        self.beat += dt * self.speed / 60
        if self.part in ("line", "team"):
            stay = self.row[4]
            n = int((self.beat - self.ready) / stay)
            if self.part == "team" and self.beat >= self.ready and n != self.frame:
                self.next_frame(n)
            if self.frame and self.hole_ends > self.hole_begins:
                k = clamp((self.beat - self.hole_begins) / (self.hole_ends - self.hole_begins), 0, 1)
                k = k if self.row[5] else 1 - (1 - k) * (1 - k)
                (x, y), (u, v) = self.hole_was, self.hole_next
                self.hole = x + (u - x) * k, y + (v - y) * k
            for d in self.dots:
                d.goes(self.beat, self.time, self.dark)
            self.runs_about(dt)
            self.looks(dt)
        elif self.part == "runs":
            self.gallops(dt)
        elif self.part == "end":
            self.ending(dt)
        elif self.part == "home":
            return
        if self.time > self.why_ends:
            self.why.alpha = 0
        elif self.why.alpha:
            self.why.x, self.why.y = clamp(self.px, 90, 550), min(286, self.py + 14)
        self.places()
        self.shines_on(dt)
        self.drifts(dt)

    def runs_about(self, dt):
        """The arrow keys, or to where the mouse is. Close to his spot it pulls him in a little."""
        across, down = self.arrows
        if self.auto:
            across, down = self.by_itself()
        x = y = 0
        fast = 226
        if across or down:
            self.mousy = False
            k = 0.7071 if across and down else 1
            x, y = across * fast * k, down * fast * k
        elif self.mouse_moved:
            self.mousy = True
        if self.mousy and self.mouse:
            # what he points at is where the pom should go
            dx, dy = self.mouse[0] - self.px, self.mouse[1] + HIGH - self.py
            far = math.sqrt(dx * dx + dy * dy)
            if far > 2:
                k = min(196, far * 7.5) / far
                x, y = dx * k, dy * k
        k = min(1, dt * 15)
        self.vx += (x - self.vx) * k
        self.vy += (y - self.vy) * k
        dx, dy = self.vx * dt, self.vy * dt
        hx, hy = self.hole[0] - self.px, self.hole[1] - self.py
        far = math.sqrt(hx * hx + hy * hy)
        # with the keys he can't go just any way, so they pull a little harder
        if 0 < far < (24 if self.mousy else 38):
            # and he never runs past it when that's where he's going
            k = min(1, dt * (7 if self.mousy else 10))
            if x or y:
                along = (x * hx + y * hy) / (far * math.sqrt(x * x + y * y))
                if along > 0.4 and math.sqrt(dx * dx + dy * dy) >= far:
                    dx, dy, k = hx, hy, 0
                elif along < 0.2:
                    k = 0
            dx, dy = dx + hx * k, dy + hy * k
        left, top, right, bottom = self.bounds
        self.px, self.py = clamp(self.px + dx, left, right), clamp(self.py + dy, top, bottom)
        if self.hops_since is not None:
            k = (self.time - self.hops_since) / 0.42
            self.pz = 0 if k >= 1 else 26 * 4 * k * (1 - k)
            if k >= 1:
                self.hops_since = None

    def by_itself(self):
        dx, dy = self.hole[0] - self.px, self.hole[1] - self.py
        return (0 if abs(dx) < 8 else 1 if dx > 0 else -1), (0 if abs(dy) < 8 else 1 if dy > 0 else -1)

    def looks(self, dt):
        """Is he in the hole? Only then is it a picture, and only then somebody can say what it is."""
        far = math.sqrt((self.hole[0] - self.px) ** 2 + (self.hole[1] - self.py) ** 2)
        was = self.fits
        self.fits = far < (31 if was else 23)
        there = self.beat >= self.ready - 0.4
        if self.fits and there:
            if not self.whole_time:
                self.ripples()
                self.sound("pom")
            self.whole_time += dt
            if not self.guessed and self.whole_time >= self.need and (self.row[0] != "ball" or self.frame >= 7):
                self.got()
        elif there and not self.guessed and not self.said and self.beat > self.ready + 1.2 and self.part == "team":
            self.said = True
            self.shouts(self.row[1], False)
        if self.part == "team" and there and not self.guessed and self.row[0] not in SAYS and self.row[0] != "runs":
            if self.fits:
                self.tells(STAY)
            elif self.was_in:
                self.tells(FIND)
        self.was_in = self.fits
        self.rings()
        if self.row[0] in ("shark", "back") and there and not self.fits:
            self.gulp()

    def rings(self):
        """A white ring and an arrow where the hole is. Once he's in it, a yellow one grows around his pom until the picture counts."""
        x, y = self.hole[0], self.hole[1] - HIGH
        glows = not self.fits and self.beat > self.lit_from
        bright = 0 if not glows else 0.4 if self.guessed else 0.8 + 0.2 * math.sin(self.time * 9)
        self.ghost.x, self.ghost.y, self.ghost.alpha = x, y + 11, bright
        for one in self.ring:
            one.x, one.y, one.alpha = x, y, bright
        k = 0 if self.guessed or not self.fits else int(24 * clamp(self.whole_time / self.need, 0, 1))
        if k != self.filled_to:
            self.filled_to = k
            for one in self.fills:
                one.points = [(20 * a, 20 * b) for a, b in ROUND[:k + 1]] if k else []
        for one in self.fills:
            one.x, one.y = self.px, self.py - self.pz - HIGH
        points = glows and not self.guessed and (self.helped or self.beat > self.ready + 1)
        if points != self.pointed:
            self.pointed = points
            self.point(self.ghost if points else None)
        # and the key that gets him there, in the first line and when he stands still
        if abs(self.vx) + abs(self.vy) > 25:
            self.ran_at = self.time
        if glows and not self.guessed and not self.mousy and (self.part == "line" or self.time - self.ran_at > 2.5):
            far = self.hole[0] - self.px, self.hole[1] - self.py
            if abs(far[self.axis]) < 12:
                self.axis = 1 - self.axis
            # on the side where the hole isn't
            self.hint.aside = -62 if far[0] > 0 else 62, 62
            self.hint.show((("left", "right"), ("up", "down"))[self.axis][far[self.axis] > 0], "Run")
        else:
            self.hint.show()

    def no_rings(self):
        for one in self.ring + self.fills + [self.ghost]:
            one.alpha = 0
        self.point()
        self.hint.show()

    def ripples(self):
        """It goes out from him through everybody, like a ring in water."""
        for d in self.dots:
            if d.pom:
                d.bump = self.time + math.sqrt((d.x - self.px) ** 2 + (d.y - UNDER - self.py) ** 2) / 620
        self.burst("stars", (self.px, self.py - HIGH), 6)

    def got(self):
        self.guessed = True
        if self.part == "line":
            self.sound("right")
            return self.shouts(self.row[2])
        self.filled += 1
        self.tells(SAYS.get(self.row[0], "You filled the picture"))
        self.float("+1 picture", (self.px, self.py - 92), "good")
        if self.filled in self.star_at:
            self.earn(self.star_at.index(self.filled) + 1)
            self.cheer([])
        self.shouts("S!" if self.row[0] == "blhs" else self.row[2])
        self.louder = self.time + 1.6
        for _ in range(3):
            self.burst("sparks", (random.randint(40, 600), 288), 3)

    def shouts(self, text, right=True):
        """Somebody in the crowd says what it is, on the side where there's more room."""
        side = 1 if self.hole[0] < 320 else 0
        for one in self.voices:
            one.hush()
        self.voices[side].say(text, 1.5 if right else 1.9, big=True)

    def gulp(self):
        side = -1 if self.row[0] == "shark" else 1
        if self.px * -side < (self.hole[0] + side * 34) * -side and abs(self.py - self.hole[1]) < 46 and abs(self.px - self.hole[0]) < 120:
            self.px, self.py = self.hole[0] + side * 26, self.hole[1]
            self.vx = self.vy = 0
            self.hops_since = self.time
            self.sound("plop")
            self.shake(4, 0.2)
            self.float("Gulp", (self.px, self.py - 60), "bad")

    # ---- the sun and the cloud

    def cloud(self, comes):
        self.dark = comes
        self.sound("whoosh")
        for one in self.fans + self.fences + self.leaves:
            one.tint = "#5b6bb0" if comes else None

    def shines_on(self, dt):
        self.night.alpha += ((1 if self.dark else 0) - self.night.alpha) * min(1, dt * 3)
        self.glow.alpha = (0.62 + 0.12 * math.sin(self.time * 1.7)) * (1 - self.night.alpha)
        for k, one in enumerate(self.fans):
            if one.x > 805:
                continue
            one.picture = "parade_fans_%s%d" % ("abcfed"[k], 1 if self.time < self.louder else 2 if self.part == "runs" or int(self.beat + k * 3) % 11 < 3 else 0)
            one.z = DEEP + (6 if self.time < self.louder or self.part == "runs" else 1.5) * abs(math.sin(math.pi * (self.beat + k * 0.33)))
        for k, one in enumerate(self.near_ones):
            one.z = 2.5 * abs(math.sin(math.pi * (self.beat / 2 + k * 0.5)))

    def drifts(self, dt):
        """Three leaves go down the avenue behind everybody, and a lot faster once they all run."""
        fast = self.pace if self.part == "runs" else 0
        for k, one in enumerate(self.leaves):
            one.x -= (24 + 9 * k + fast) * dt
            one.y = 74 + 30 * k + 14 * math.sin(self.time * 1.3 + k * 2)
            one.angle = 50 * math.sin(self.time * 1.7 + k)
            if one.x < -16:
                one.x = 656

    def pigeons(self):
        """They look for crumbs until forty people need the street."""
        while self.part == "line":
            for one in self.birds:
                one.picture = "pigeon-peck" if random.random() < 0.45 else "pigeon"
            yield 0.3
        for k in range(16):
            for n, one in enumerate(self.birds):
                one.picture = "pigeon-up" if (k + n) % 2 else "pigeon-down"
                one.x += (6 + 2 * n) * (1 if n else -1)
                one.z += 9 + 2 * n
            yield 0.07
        for one in self.birds:
            one.remove()

    def steam(self):
        """It comes out of the manhole at the barrier, until they run away from there."""
        one = Actor("puff", 152, 124, alpha=0, shadow=False)
        while self.part in ("line", "team"):
            for k in range(24):
                one.picture = ("puff", "puff-big", "puff-gone")[k // 8]
                one.x, one.z, one.alpha = 152 + 4 * math.sin(k * 0.3), 1.5 * k, 0.5 * (1 - k / 24)
                yield 0.08
        one.remove()

    def balloons(self):
        for k, name in enumerate(("turtle", "duck", "fish", "starfish")):
            yield (3, 9, 9, 16)[k]
            if self.part in ("runs", "end", "home"):
                return
            big = Actor(name + "_balloon", 770, 112, hovers=7, shadow=False)
            low = Actor(name + "_balloon", 770, 236, layer="floor", tint="#0a0612", alpha=0.2, shadow=False)
            for one in (big, low):
                one.glide(-140, one.y, 21)
            self.after(21.2, big.remove)
            self.after(21.2, low.remove)

    # ---- where everybody is on the screen

    def places(self):
        """Thor's picture hangs on his dot."""
        fast = abs(self.vx) + abs(self.vy) > 40
        k = 4 if self.pz > 3 else int(self.time * 11) % 4 if fast else 0
        look = "%s%d" % ("night" if self.dark else "gold" if self.row[0] in ("paw", "runs") else "teal", k)
        up = self.pz
        if self.part == "runs" and up > 4:
            # the leaps are drawn, with the street far under him
            look, up = "leap%d" % (0 if up < 14 else 1 if up < 26 else 2 if up < 35 else 3), 0
        self.thor.picture, self.low.picture = "dotme_" + look, "dotlow_" + look
        self.thor.x, self.thor.y, self.thor.z = self.px, self.py + MINE + FRONT, up + FRONT
        self.low.x, self.low.y = self.px, self.py + MINE

    def press(self, key):
        if key == "space" and self.part in ("line", "team") and self.hops_since is None:
            self.hops_since = self.time
            if self.fits:
                self.ripples()
            self.sound("pop")
        elif key == "space" and self.part == "end":
            self.pressed = True
        elif key == "space" and self.part == "runs" and self.leapt is None:
            self.leapt = self.time
            self.sound("whoosh")
            for p in self.puddles:
                if not p.done:
                    p.tried = "Too late" if p.x - p.half < self.px - 18 else "Too early"

    def click(self, x, y, thing):
        if self.part in ("runs", "end"):
            self.press("space")

    # ---- the panther

    def chase(self):
        """The paw stands up and is a panther. From here on he doesn't look for a spot any more, because all forty go where he goes."""
        self.drums.loud = 0
        self.fits = False
        self.takes(SHOW[-1], 4)
        self.part = "team"
        self.big = Actor("panther_6", 700, 96, hovers=6, shadow=False)
        self.big.glide(566, 108, 1.6)
        self.tells("You're the eye")
        yield from self.counts_in(4, True)
        self.drums.loud = 0.5
        yield self.until(lambda: self.fits, 2.5)
        self.sound("gasp")
        self.sound("whoosh")
        self.no_rings()
        self.gets_loose()
        yield self.until(lambda: self.caught, 26)
        yield from self.high_five()

    def gets_loose(self):
        """The biggest balloon of the parade flies away, and they run after it."""
        self.part = "runs"
        self.speed = 146
        self.drums.speed = self.speed
        self.ground = [Actor("parade_avenue", 320 + 688 * k, 342, layer="floor", flip=k == 1, shadow=False) for k in range(2)]
        self.fences.append(Actor("parade_front_b", 1008, 132 + DEEP, z=DEEP, layer="floor", shadow=False))
        # the people stay where they are and the parade runs past them, the ones close to us are gone the fastest
        self.fans += [Actor("parade_fans_%s0" % c, 1008 + x, 104 + DEEP, z=DEEP, layer="floor", flip=True, shadow=False) for c, x in (("f", 205), ("e", 29), ("d", -339))]
        self.near_ones += [Actor("parade_heads_%s" % c, x + WIDE, y, layer="air", shadow=False) for c, x, y in (("b", 320, 324), ("a", 312, 334))]
        # who it is, where they stand, how wide half of them is, how fast they go by, after how much street they come again, and if they can be seen
        self.passing = [[one, one.x, 344, 1, 1376, True] for one in self.ground + self.fences]
        self.passing += [[one, one.x, 135, 1, 1376, True] for one in self.fans]
        self.passing += [[one, one.x, 350, 1.3 + 0.15 * (k % 2), 2 * WIDE, True] for k, one in enumerate(self.near_ones)]
        self.gone_past = 0
        self.pace, self.off, self.push = 0.0, 0.0, 0.0
        self.trail, self.tip = [(0, 0, False)] * 128, 0
        self.began, self.leapt = self.time, None
        self.gap, self.sway, self.caught = 96.0, 0.0, False
        self.puddles = []
        self.next_puddle, self.many = self.time + 2.2, 0
        self.rope = Line([], "#f1e3c4", 2, layer="air")
        nx, ny, wide, tall = RUN
        spots = [(x, y, None) for x, y in BODY] + [(x, y, k) for k, (x, y) in enumerate(LEGS)]
        for d in self.dots:
            u, v = (d.end_at[0] - nx) / wide, (d.end_at[1] - HIGH - ny) / tall
            d.slot = min(spots, key=lambda s: (s[0] - u) ** 2 + (s[1] - v) ** 2)
            d.wet, d.over_it = -9, None
        self.shouts("The balloon's loose!")
        self.tells(ROPE)

    def goes_by(self, went):
        """The whole street with everybody who stands there. What nobody can see doesn't have to move."""
        self.gone_past += went
        for row in self.passing:
            one, stands, half, fast, round_, seen = row
            x = (stands - self.gone_past * fast + half + 26) % round_ - half - 26
            row[5] = x < 666 + half
            if seen or row[5]:
                one.x = x

    def gallops(self, dt):
        nx, ny, wide, tall = RUN
        self.pace += (330 - self.pace) * min(1, dt * 1.1)
        self.phase += dt * (6 + self.pace / 42)
        went = self.pace * dt
        self.goes_by(went)
        # up and down with the keys or the mouse, and the others run where he ran
        down = self.arrows[1]
        if down or self.arrows[0]:
            self.mousy = False
        elif self.mouse_moved:
            self.mousy = True
        want = down * 118
        if self.mousy and self.mouse:
            want = clamp((self.mouse[1] - (ny + EYE[1] * tall + self.off)) * 9, -118, 118)
        self.push += (want - self.push) * min(1, dt * 12)
        self.off = clamp(self.off + self.push * dt, -34, 30)
        rise = 0
        if self.leapt is not None:
            k = (self.time - self.leapt) / LEAP
            rise = 38 * 4 * k * (1 - k) if k < 1 else 0
            if k >= 1:
                self.leapt = None
                self.sound("step_stone")
        # what's right under him now, and everybody behind him gets the same a little later
        wet = False
        for p in self.puddles:
            if rise < 5 and abs(self.px - 18 - p.x) < p.half:
                wet = True
                if p.dry:
                    p.dry = False
                    self.sound("splash_big")
        self.tip = (self.tip + 1) % 128
        self.trail[self.tip] = self.off, rise, wet
        for d in self.dots:
            sx, sy, leg = d.slot
            off, up, splash = self.trail[(self.tip - int(clamp((EYE[0] - sx) * wide / max(60, self.pace) * 60, 0, 126))) % 128]
            x, y = nx + sx * wide, ny + HIGH + sy * tall + off + self.rocks(sx)
            if leg is not None:
                turn = self.phase + (0, 0.8, 2.9, 3.7)[leg // 2]
                far = 10 if leg % 2 == 0 else 27
                x += far * math.sin(turn)
                y -= max(0, math.cos(turn)) * (5 if leg % 2 == 0 else 14)
            elif sx < -7.5:
                y += (-7.5 - sx) * 3 * math.sin(self.phase * 0.5 + sx * 0.6)
            d.here = x, y
            if up > 4:
                d.wears = None
                d.picture = "dot_leap%d_%d" % (0 if up < 14 else 1 if up < 26 else 2 if up < 35 else 3, d.kind)
            elif d.wet > self.time:
                d.puts_on("down", False)
            else:
                d.puts_on("teal" if math.sin(self.phase + d.n * 2.1) > 0 else "kick", False)
            d.x, d.y, d.z = x, y + UNDER, 0
            if splash and d.wet < self.time:
                d.wet = self.time + 0.7
                self.burst("drops", (x - 14, y), 4)
        # he's the eye
        self.px, self.py = nx + EYE[0] * wide, ny + HIGH + EYE[1] * tall + self.off + self.rocks(EYE[0])
        self.pz = rise
        for p in list(self.puddles):
            p.x -= went
            if not p.done and p.x + p.half < self.px - 20:
                p.done = True
                self.jumped(p.dry, p.tried)
            if p.x < -200:
                self.puddles.remove(p)
                p.remove()
        self.rope_and_balloon(dt)
        self.shows_keys()
        if self.time > self.next_puddle and self.many < 3:
            self.puddle()

    def shows_keys(self):
        """Space for a puddle and for the rope, and the arrow that gets him to the rope."""
        self.hint.aside = 0, 0
        for p in self.puddles:
            into = (p.x - self.px + 18) / max(60, self.pace)
            if not p.done and -0.1 < into < 2.5:
                return self.hint.show("space", "Jump", now=into < 1.05 and self.leapt is None)
        far = self.hook[1] - (self.py - HIGH)
        if self.last_call:
            self.hint.show("space", "Jump")
        elif self.mousy or abs(far) < (8 if self.hint.text else 16):
            self.hint.show()
        else:
            self.hint.show("down" if far > 0 else "up", "Follow")

    def rocks(self, sx):
        """A running cat goes up in front when it goes down behind, and its back bends."""
        return 7 * math.sin(self.phase) * (sx + 3.5) / 5 + 4 * math.cos(self.phase) * (1 - min(1, abs(sx + 3.5) / 4))

    def puddle(self):
        self.many += 1
        self.next_puddle = self.time + 3.5
        long = (0.5, 0.6, 0.68)[self.many - 1]
        p = Actor("parade_puddle", 640 + 125 + 330, 292, layer="floor", scale=0.12 + long, shadow=False)
        p.half = 125 * long * (0.8 - 0.08 * self.easier)      # a foot on the edge of it is still dry
        p.dry, p.done, p.tried = True, False, None
        self.puddles.append(p)
        self.tells("Jump over the puddle")

    def jumped(self, dry, tried):
        """The photographers got it, or everybody has wet feet."""
        if dry:
            self.filled += 1
            if self.filled in self.star_at:
                self.earn(self.star_at.index(self.filled) + 1)
            self.sound("shutter")
            self.float("+1 picture", (self.px, self.py - 92), "good")
            self.louder = self.time + 1.4
            for _ in range(5):
                self.burst("sparks", (random.randint(30, 610), 288), 3)
            self.gap = max(30, self.gap - 14)
        else:
            self.gone_by.append("puddle")
            self.sound("step_water")
            self.says_why("Jump with Space" if tried is None else tried)
            self.gap += 16
        self.tells(ROPE)

    def rope_and_balloon(self, dt):
        """The rope swings over the street. As long as he's right behind it he gets closer."""
        self.sway += dt
        y = RUN[1] + EYE[1] * RUN[3] + 24 * math.sin(self.sway * 1.5) - 2
        late = self.sway > 13.5
        near = abs(y - (self.py - HIGH)) < 15
        self.gap = max(12, self.gap - dt * (13 if near else 2) - (dt * 40 if late else 0))
        x = self.px + self.gap
        self.rope.color, self.rope.wide = ("#ffd977", 5) if near else ("#fff3d0", 4)
        if self.gap <= 12:
            y -= 22 * min(1, max(0, self.sway - 12) / 1.5) if late else 0
        self.big.x = x + 26 + 5 * math.sin(self.sway * 2)
        self.big.y = 104 + 7 * math.sin(self.sway * 1.3)
        self.big.angle = 7 * math.sin(self.sway * 1.9)
        bx, by = self.big.x, self.big.y
        self.rope.points = [(bx, by - 4), (bx - 10, by + (y - by) * 0.4), (x + 6, by + (y - by) * 0.8), (x, y)]
        self.hook = x, y
        if late and self.many >= 3 and not self.puddles:
            if not self.last_call:
                self.last_call = self.time
                self.call("Jump and grab the rope")
                self.slow(1.2, None, 0.5)
            up = self.leapt is not None and self.time - self.leapt > LEAP * 0.35
            if up or self.time > self.last_call + 3.5:
                self.caught = True

    # ---- they've got it

    def slides(self, x, y, seconds):
        """Thor goes there by himself."""
        a, b, began = self.px, self.py, self.time
        while self.time < began + seconds:
            k = easy((self.time - began) / seconds)
            self.px, self.py = a + (x - a) * k, b + (y - b) * k
            yield
        self.px, self.py = x, y

    def gather(self, rows, seconds, poms):
        """Everybody runs to him, and nobody stands where he is."""
        spots = [(x, y) for y, xs in rows for x in xs]
        free = list(self.dots)
        for n, (x, y) in enumerate(spots[:len(free)]):
            d = min(free, key=lambda d: abs(d.here[0] - x) + abs(d.here[1] - y))
            free.remove(d)
            d.off_to(x, y, poms[n % len(poms)], self.beat, self.beat + seconds * self.speed / 60 * (0.7 + 0.3 * random.random()), "run")

    def ending(self, dt):
        # the street runs out so that the sun stands right behind the balloon
        self.pace = min(480, math.sqrt(840 * max(0, self.rest)) + 6) if self.rest > 0.5 else 0
        went = min(self.rest, self.pace * dt)
        self.rest -= went
        self.goes_by(went)
        for d in self.dots:
            d.goes(self.beat, self.time, False)
        # the balloon pulls, and its rope hangs down to his paw
        self.big.angle = 6 * math.sin(self.time * 2.1)
        x, y = self.big.x, self.big.y
        self.rope.points = [(x, y - 4), (x + (self.px - x) * 0.3 - 5, y + (self.py - self.pz - HIGH - y) * 0.5), (self.px, self.py - self.pz - HIGH)] if self.roped else []

    def high_five(self):
        """He flies up with it, forty people pull it down again, and it gives him five."""
        self.part, self.roped, self.leapt, self.pz = "end", True, None, 0
        self.hint.show()
        self.hops_since = None
        for p in self.puddles:
            p.remove()
        self.puddles = []
        for d in self.dots:
            d.wears, d.bump, d.start_at = None, None, d.here
        self.call("Hold on")
        self.sound("rope")
        self.louder = self.time + 1.5
        suns = [(one.x + (-159 if one.flip else 159) - 320) % 1376 for one in self.ground]
        self.rest = min([s for s in suns if s > 170])
        self.big.glide(330, 66, 1.3)
        wings = [54 + 27 * k for k in range(7)] + [424 + 27 * k for k in range(7)]
        self.gather([(204, wings), (231, wings), (258, wings)], 1.6, ["down"])
        yield from self.slides(330, 226, 1.2)
        self.call("Pull it down")
        self.hint.show("space", "Pull")
        for k in range(3):
            self.pressed = False
            yield self.until(lambda: self.pressed, 1)
            self.sound("rope")
            self.shouts("Pull!")
            self.big.glide(320, 66 + 27 * (k + 1), 0.22)
            for d in self.dots:
                d.bump = self.time + 0.02 * (d.n % 5)
            yield from self.slides(330 - 9 * (k + 1), 226 + 19 * (k + 1), 0.22)
        self.hint.show()
        yield self.until(lambda: self.rest < 1, 3)
        self.roped = self.pressed = False
        self.call("High five")
        self.hint.show("space", "Jump")
        yield self.until(lambda: self.pressed, 1.6)
        self.hint.show()
        self.sound("whoosh")
        began = self.time
        while self.time < began + 0.26:
            self.pz = 84 * (self.time - began) / 0.26
            yield
        # there it is
        self.call()
        self.freeze(0.12)
        self.sound("catch")
        self.sound("cheer_stadium")
        self.shake(6, 0.35)
        self.louder = self.time + 9
        self.big.pop(1.12)
        for x in (150, 330, 510):
            self.burst("confetti", (x, 90), 22)
        free = list(self.dots)
        for x, y in HEART:
            d = min(free, key=lambda d: abs(d.here[0] - x) + abs(d.here[1] - y))
            free.remove(d)
            d.off_to(x, y, "red", self.beat, self.beat + 2.1 + random.random() * 0.6, "run")
        self.big.z = 16
        self.big.glide(320, 114, 0.8)
        while self.time < began + 0.62:
            self.pz = max(0, 84 * (1 - (self.time - began - 0.26) / 0.36))
            yield
        self.pz = 0
        self.burst("confetti", (240, 70), 16)
        yield from self.slides(320, 290, 0.4)
        yield 0.25
        self.shouts("PANTHERS!")
        for k in range(7):
            for d in self.dots:
                far = int(math.sqrt((d.here[0] - 320) ** 2 + (d.here[1] - 230) ** 2) / 34)
                d.next_pom = d.pom = ("red", "gold", "pink", "white")[(far - k) % 4]
            if k % 2 == 0:
                self.ripples()
            if k < 5:
                # the last of it is down before the picture goes black
                self.burst("confetti", (random.randint(90, 550), 60), 17)
            yield 0.3
        yield 0.3
        yield from self.at_home()

    def at_home(self):
        """It's three hours earlier in Bonney Lake, and somebody got up for this."""
        self.drums.loud *= 0.4
        self.darkness = 1
        yield 0.7
        self.part = "home"
        for one in self.dots + self.leaves + self.fans + self.fences + self.near_ones + self.ground + [self.big, self.rope, self.thor, self.low, self.glow, self.night, self.ghost]:
            one.remove()
        Actor("parade_room", 320, 342, layer="floor", shadow=False)
        self.warm = Actor("parade_glow", 30, 334, layer="floor", scale=1.3, shadow=False)
        self.cold = Actor("parade_glow", 352, 292, layer="floor", scale=1.5, tint="#38f0ff", shadow=False)
        self.fire = Actor("parade_fire0", 17.5, 272, shadow=False)
        self.tv = Actor("parade_tv0", 317.5, 208, shadow=False)
        self.granny = Actor("parade_granny0", 500, 299, shadow=False)
        Actor("parade_table", 618, 285, shadow=False)
        phone = Actor("parade_phone", 610, 286, z=74, shadow=False)
        cat = Actor("parade_cat", 158, 293, shadow=False)
        self.waves = self.cheers = False
        self.run(self.living_room())
        self.darkness = 0
        yield 1.3
        for _ in range(2):
            self.sound("phone_buzz")
            for k in range(10):
                phone.x += 2 if k % 2 else -2
                phone.z = 75 if k % 2 else 74
                yield 0.05
            yield 0.3
        phone.say("Grandma, did you see us?", 2.2, big=True)
        yield 2.4
        # she has pom-poms too
        self.cheers = self.time
        self.granny.hop(10, 0.32)
        self.granny.say("I saw you! Who was the eye?", 4, big=True)
        self.sound("pom")
        yield 0.5
        cat.picture = "parade_cat_up"
        cat.hop(8, 0.25)
        yield 1
        # and there he is
        self.waves = True
        self.sound("cheer_gym")
        self.tv.pop(1.12)
        yield 1.9
        n = self.filled
        self.finish("You were on TV", "%d of 16 pictures had no hole in them." % n if n != 1 else "1 of 16 pictures had no hole in it.")

    def living_room(self):
        """What moves in there by itself, also while the card is coming."""
        while True:
            t, beat = self.time, self.beat
            self.fire.picture = "parade_fire%d" % (0, 2, 1, 3, 2, 0, 3, 1)[int(t * 9) % 8]
            self.warm.alpha = 0.3 + 0.07 * math.sin(t * 9) + 0.05 * math.sin(t * 23)
            self.tv.picture = "parade_tv%d" % (8 + (0, 1, 2, 3)[int(t * 7) % 4] if self.waves else int(t * 10) % 8)
            self.cold.alpha = 0.2 + 0.05 * math.sin(t * 13) + 0.04 * math.sin(t * 5)
            # her slipper goes along with the music
            self.granny.picture = "parade_granny%d" % (3 + int((t - self.cheers) * 9) % 4 if self.cheers else (1, 2, 1, 0)[int(beat * 4) % 4])
            yield

    def demo(self):
        # the card is on the right, so everybody moves over a bit
        self.auto, self.aside = True, -58
        self.takes(SHOW[0], 0)
        for d in self.dots:
            d.here = d.end_at
            d.goes(0, 0, False)
        yield 9
