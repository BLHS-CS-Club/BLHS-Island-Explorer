"""Year four: the iron panther runs over a bridge that never ends, and she only does what's in the program."""
import math
import random

from minigame import Actor, Game, KeyPlate, Words, chance, clamp, people, pick, pictures

RUN = ["br_run%d" % i for i in range(8)]
pictures("br_run.png", 232, 124, RUN + ["br_duck", "br_duck2"], whole=True)
pictures("br_ghosts.png", 232, 156, "br_ok_jump br_ok_duck br_ok_run br_no_jump br_no_duck br_no_run", whole=True)
pictures("br_thor.png", 88, 92, "br_ride br_go br_flat", whole=True)
pictures("br_arches.png", 168, 128, "br_arch0 br_arch1", whole=True)
pictures("br_shores.png", 143, 128, "br_shore_r br_shore_l", whole=True)
pictures("br_water.png", 52, 72, "br_water0 br_water1 br_water2 br_water3", whole=True)
# without whole the light around the moon gets cut into a square, and the mist ends in a straight line
pictures("br_moon.png", 67, 67, "br_moon", whole=True)
pictures("br_mist.png", 688, 115, "br_mist", whole=True)
pictures("br_glow.png", 120, 120, "br_glow", whole=True)
pictures("br_halo.png", 280, 280, "br_halo", whole=True)
pictures("br_sun.png", 85, 85, ["br_sun%d" % i for i in range(46)], whole=True)
pictures("br_stones.png", 14, 12, "br_stone0 br_stone1 br_stone2")

TEAM = people("judge-man boy-teal-hat girl-red-braids boy-teal-sweater")

# where she is on the screen, the line her paws are on, from one place to the next, and from one lamp to the next
HERE, ROAD, PLACE, LAMP = 196, 236, 160, 640
# how long a piece of the bridge is, and how wide a hole
ARCH, HOLE = 168, 350
# how far before and after a place she's in the air, and how far she's flat
JUMP, DUCK, LATE = (88, 72), (82, 74), 16
# px a second at the start, faster with every place, how long a crash takes
SLOW, MORE, OOPS = 280, 9, 1.0
# from when on, how fast she can get, how far he sees, how many lines are wrong at the next lamp
PARTS = [(0, 440, 450, (1, 1, 2)), (22, 540, 340, (1, 2, 2)), (42, 590, 450, (1, 2, 2)), (64, 690, 450, (2, 2, 3, 1))]
LONG = 98
# from here on every line is wrong at every lamp, and only an if can keep up. With it she gets this fast while he holds Space
CRAZY, RUNS_BY_ITSELF, TURBO = 83, 620, 860
# how high Thor sits on every step of hers
SEAT = (53, 54, 56, 61, 61, 58, 55, 52)
# the key he needs hangs at the red one until he got this many right in a row, and it comes back when she's this close, in seconds
SURE, SOON = 5, 1.1
# how slow she gets in front of a wrong line, and how much closer the bridge comes with a crash: in the first round, after one lost one, after two
DOUBT, NEARER = (0.55, 0.34, 0.28, 0.24), (75, 60, 50, 45)
# with a mouse she gets slower this far in front of a wrong line
EARLY = 260
WORDS = {".": "pass", "J": "jump()", "D": "duck()"}
OK, NO, DULL, LOOP = "#7ff0e0", "#ff7a5a", "#b7a48f", "#ffbf66"


class Place:
    """One spot on the bridge: nothing, a block, a beam, a tower with some blocks (a number), a hole or the end."""

    def __init__(self, n, x, kind):
        self.n, self.x, self.kind = n, x, kind
        self.things, self.beam, self.bird, self.ghost, self.word, self.red = [], None, None, None, None, None
        self.seen = self.done = self.forced = False

    def hole(self):
        return self.kind == "H" or self.kind == "E"

    def shape(self, line):
        """From where to where she needs with this line, and how high she gets."""
        if self.hole():
            return self.x - HOLE / 2 - 50, self.x + HOLE / 2 + 60, 92
        if line == "D":
            return self.x - DUCK[0], self.x + DUCK[1], 0
        if isinstance(line, int):
            return self.x - JUMP[0] - 10 * (line - 1), self.x + JUMP[1] + 12 * (line - 1), 32 * line + 16
        return self.x - JUMP[0], self.x + JUMP[1], 46


class Road:
    """What stands on the bridge between two lamps. It's nearly the same as between the last two."""

    def __init__(self):
        self.now, self.n, self.calm, self.high, self.mouse = [".", "J", ".", "D"], 0, False, 0, False

    def part(self, part):
        self.n, self.calm, self.high = 0, False, 0
        self.now = list(random.choice((("J", ".", "D", "."), (".", "D", "J", "."), ("D", ".", ".", "J"))))
        if part == 2:
            self.high, self.now = 1, [".", 1, ".", "D"]

    def crazy(self):
        """Something at every place, and never what's in the program."""
        self.now = [{"J": "D", "D": "J"}.get(k, random.choice("JD")) for k in self.now]
        return list(self.now)

    def lamp(self, part):
        self.n += 1
        if self.n == 1:
            return list(self.now)
        if self.high and self.high < 5:
            self.high += 1
            self.now[1] = self.high
            self.now[3] = "J" if self.now[3] == "D" else "D"
            return list(self.now)
        if self.high:
            self.high, self.now[1] = 0, "J"
        # once exactly the same, so he sees that she does it by herself. And after a crash nothing changes, so nobody drowns
        if self.n == 2 or self.calm:
            self.calm = False
            return list(self.now)
        many = random.choice(PARTS[part][3])
        for i in pick(range(4), 1 if self.mouse else many):
            self.now[i] = {"J": "D", "D": "J", ".": random.choice("JD")}[self.now[i]]
        if "." not in self.now and random.random() < 0.5:
            self.now[random.randint(0, 3)] = "."
        return list(self.now)


class LetItRun(Game):
    title = "Let It Run"
    how = "She does your program again and again. Where she's red, she'll crash, so change that line. Every lamp you light is a point."
    controls = [("up", "jump() over a block"), ("down", "duck() under a plank"), ("space", "break at a hole"),
                ("mouse", "click high to jump, low to duck, or at a hole to break")]
    arrows_by = "click"
    backs = [("br_dawn", -42, 0), ("br_violet", -42, 0), ("br_night", -42, 0), ("br_firs_far", 168, 0.1), ("br_mist", 190, 0.2), ("br_firs", 200, 0.42)]
    bounds = (0, 250, 99000, 290)
    goals = (25, 52, 65)
    sounds_like = "summit"

    def start(self):
        self.far, self.speed, self.pace, self.want_pace, self.here = 60.0, SLOW, 1, 1, HERE
        self.part, self.road, self.lines = 0, Road(), ["."] * 4
        self.counts, self.broke, self.smart, self.may_if, self.since = False, False, False, False, None
        self.row, self.lamps, self.spans, self.loose = [], [], [], []
        self.made, self.laid, self.pieces, self.hole, self.last = 0, -ARCH, 0, None, None
        self.lit = self.changed = self.steps = self.crashes = 0
        self.clean, self.jam = True, 0
        self.does, self.sits, self.lesson, self.end = None, 0, 0, None
        self.lead, self.paws, self.points_at, self.hanging, self.sun, self.next_star = None, 0, 0, None, None, 5
        self.wind, self.trail = [], []
        self.moon = Actor("br_moon", 330, 91, layer="floor", shadow=False)
        self.water = Actor("br_water0", 114, 220, layer="floor", shadow=False)
        self.rusty = Actor(RUN[0], self.far, ROAD, shadow=False)
        self.thor = Actor("br_ride", self.far, ROAD + 1, shadow=False)
        self.head = None
        self.fogs = []
        self.write()
        self.sure, self.said, self.tip = 0, 0, KeyPlate()
        self.hung = self.blinks = 0
        # goes up with every wrong key and slowly down again
        self.hurry, self.note = 0, None
        # how far the picture went down, and who went with it
        self.low, self.lower = 0, {}
        self.build()
        self.types()
        self.follows()
        self.call(self.how_to("J"))

    # ---- the bridge comes up on the right and is gone on the left

    def x_of(self, n):
        return 440 + n * PLACE

    def build(self):
        sees = self.far + 560
        while self.x_of(self.made) - PLACE / 2 < sees and self.last is None:
            self.more()
        while self.laid < sees:
            if self.hole and self.laid + ARCH > self.hole[0]:
                if self.laid < self.hole[1]:
                    self.shore(self.hole[0] - 71, 1)
                    self.shore(self.hole[1] + 71, 0)
                    self.laid = self.hole[1] + 143
            a = Actor("br_arch%d" % (self.pieces % 2), self.laid + ARCH / 2, ROAD + 98, layer="floor", shadow=False)
            self.spans.append(a)
            self.laid += ARCH
            self.pieces += 1
        gone = self.far - 420
        for some in (self.spans, self.loose, self.lamps):
            for one in some[:]:
                if one.x < gone or one.gone or one.y > 700:
                    one.remove()
                    some.remove(one)
        for p in self.row[:]:
            if p.x < gone:
                for t in p.things:
                    t.remove()
                self.row.remove(p)

    def shore(self, x, left):
        a = Actor("br_shore_l" if left else "br_shore_r", x, ROAD + 98.5, layer="floor", shadow=False)
        self.spans.append(a)

    def more(self):
        """The next four places, and the lamp before them."""
        n = self.made
        x = self.x_of(n)
        self.made += 4
        hole = "E" if self.end else "H" if self.time_for_hole() else None
        if n:
            lamp = Actor("br_lamp", x - PLACE / 2, ROAD - 5, shadow=False, passed=False)
            self.lamps.append(lamp)
        if hole:
            p = Place(n, x + PLACE * 1.5, hole)
            self.row.append(p)
            self.hole = (p.x - HOLE / 2, p.x + HOLE / 2)
            if hole == "E":
                self.last = p
                self.gate(p.x + HOLE / 2)
            return
        crazy = self.part == 3 and self.clock is not None and LONG - self.clock >= CRAZY
        if crazy and not self.may_if:
            self.may_if = n
        for i, kind in enumerate(self.road.crazy() if crazy else self.road.lamp(self.part)):
            p = Place(n + i, x + i * PLACE, kind)
            if kind == "D":
                p.beam = Actor("br_beam", p.x, ROAD - 3, z=155, joint="top", shadow=False)
                p.things = [Actor("br_crane", p.x - 25, ROAD - 4, z=12, shadow=False), p.beam]
                if chance(0.4):
                    p.bird = Actor("pigeon", p.x + random.randint(-26, 26), ROAD - 2.5, z=112, tint="#93a4cc", shadow=False)
                    p.things.append(p.bird)
            elif kind != ".":
                p.things = [Actor("br_block", p.x, ROAD - 2, z=32 * k, shadow=False) for k in range(kind if isinstance(kind, int) else 1)]
            self.row.append(p)

    def time_for_hole(self):
        return self.clock is not None and self.part < 3 and LONG - self.clock >= PARTS[self.part + 1][0] and not any(p.hole() for p in self.row)

    # ---- the program on its plate

    def write(self):
        self.plate = Actor("br_plate", 72, 20, z=-117, layer="screen", shadow=False)
        self.light = Actor("br_light", 72, 21, z=-49, layer="screen", shadow=False)
        self.text = [Words("", 38, 59 + 13 * i, color=DULL, align="left", layer="screen") for i in range(6)]
        self.text[0].x, self.text[0].text, self.text[0].color = 24, "while True:", LOOP

    def types(self):
        """Writes what's in the program, and a line that's wrong is red."""
        if self.smart:
            for i, (x, word) in enumerate(((38, "if block:"), (52, "jump()"), (38, "else:"), (52, "duck()"), (38, "break" if self.broke else ""))):
                self.text[i + 1].x = x
                self.written(self.text[i + 1], word, LOOP if x == 38 else OK)
            return
        bad = [p.n % 4 for p in self.row if p.seen and not p.done and not p.hole() and self.wrong(p)]
        for i, line in enumerate(self.lines):
            word = "jump(%s)" % ("i" if self.counts else line) if isinstance(line, int) else WORDS[line]
            self.written(self.text[i + 1], word, NO if i in bad else DULL if line == "." else OK)
        last = self.text[5]
        if self.broke:
            self.written(last, "break", LOOP)
        else:
            self.written(last, "i += 1" if self.counts else "", OK)

    def written(self, line, word, color):
        if line.text != word:
            line.text = word
            if word:
                line.pop(1.3)
        if line.color != color:
            line.color = color

    def wrong(self, p):
        if p.kind == "." or p.forced:
            return False
        if p.hole():
            return not self.broke
        if self.smart or self.end:
            return False
        line = self.lines[p.n % 4]
        if isinstance(p.kind, int):
            return line != p.kind and not (self.counts and isinstance(line, int))
        return line != p.kind and not (p.kind == "J" and isinstance(line, int))

    # ---- his hands

    def press(self, key, mouse=False):
        self.road.mouse = mouse
        if self.over or self.end == "there":
            return
        if key == "space" and self.hole_ahead():
            self.breaks(self.hole_ahead())
        elif self.smart:
            return
        elif key == "space" and self.in_trouble():
            self.writes_if()
        elif key in ("up", "space"):
            self.puts("J")
        elif key == "down":
            self.puts("D")

    def how_to(self, kind):
        """The line on top for a block or a plank, for the keys or for the mouse."""
        press = ("Click high", "Click low") if self._mousy else ("Press up", "Press down")
        return press[0] + " to jump over the block" if kind == "J" else press[1] + " to duck under the plank"

    def top(self):
        """How fast she can get in this part, less with a mouse, because a mouse has a longer way than a finger."""
        return PARTS[self.part][1] * (0.9 if self.road.mouse else 1)

    def click(self, x, y, thing):
        # a click a bit too low or too high counts as what the red one needs
        red = [p for p in self.ahead() if self.wrong(p)]
        split = 170 if not red else 150 if red[0].kind == "D" else 190
        self.press("space" if self.hole_ahead() or self.in_trouble() else "up" if y < split else "down", True)

    def hole_ahead(self):
        for p in self.row:
            if p.hole() and p.seen and not p.done and not self.broke:
                return p
        return None

    def in_trouble(self):
        """Four wrong lines at once are too many for two hands."""
        return self.may_if and not self.smart and any(p.n >= self.may_if and p.seen for p in self.row)

    def writes_if(self):
        """One line that looks what's coming, and she never needs help again."""
        if self.jammed():
            return
        self.smart = True
        self.changed += 1
        self.points_at = 0.8
        self.sound("key")
        self.types()
        self.tells()
        for q in self.ahead():
            self.haunt(q)
        self.burst("stars", (self.far + 190, 150), 16)
        self.plate.pop(1.2)
        self.trail = [Actor(RUN[0], self.far, ROAD - 1, tint="#38d8c8", alpha=0, shadow=False) for i in (0, 1)]

    def ahead(self):
        """The places he sees where a line can still be changed."""
        return [p for p in self.row if p.seen and not p.done and not p.hole() and not p.forced and not (self.does and self.does[0] is p)]

    def jammed(self):
        """Whoever hits everything at once has to take his hands off for a moment."""
        if self.time >= self.jam:
            return False
        self.hurry += 1
        if self.hurry > 3:
            self.jam = max(self.jam, self.time + 0.6)
        return True

    def puts(self, word):
        """The key goes to the first red one, and when nothing is red to the next place."""
        some = self.ahead()
        if self.jammed() or not some:
            return
        bad = [p for p in some if self.wrong(p)]
        p = (bad or some)[0]
        i = p.n % 4
        was = self.lines[i]
        self.lines[i] = p.kind if word == "J" and isinstance(p.kind, int) else word
        if self.lines[i] == 3 and not self.counts:
            self.counts = True
            self.run(self.tells_it("Now it counts up by itself"))
        if self.lines[i] != was:
            self.changed += 1
        self.sound("key")
        if bad and not self.wrong(p):
            self.fixed(p)
        elif self.wrong(p):
            self.sound("deny")
            self.sure = 0
            self.hurry += 1
            many = self.hurry > 3
            self.tells_why("One key at a time" if many else ("Too low, click higher" if self.road.mouse else "Too low, press up") if p.kind != "D" else "Too high, click lower" if self.road.mouse else "Too high, press down")
            # whoever hammers on everything gets nowhere
            self.jam = self.time + (0 if self.lesson < 2 else 1.6 if many else 0.4)
        for q in some:
            self.haunt(q)
        self.types()

    def fixed(self, p):
        self.points_at = 0.3
        self.sure += 1
        line = self.lines[p.n % 4]
        if p.word:
            p.word.remove()
        # the word goes right on her ghost, so he sees what up and down are called
        p.word = Words("jump(%s)" % line if isinstance(line, int) else WORDS[line], p.x, 172 if line == "D" else 166, color="#ffffff", layer="air")
        p.word.pop(1.5)
        if self.sure > SURE and p.shape(line)[0] - self.far < 80:
            # he waited until the very last moment, and that makes her faster
            self.speed = min(self.top(), self.speed + MORE * 4)
            self.burst("sparks", (self.far + 70, ROAD - 8), 12)
            self.tells_why("Just in time!", "good")
            self.sound("whoosh")
            self.freeze(0.05)

    def tells_why(self, words, tone="bad", now=False):
        """One short word at a time, or they lie on top of each other, and always at the same spot."""
        if now or self.time > self.said:
            self.said = self.time + 1.5
            if self.note and not self.note.gone:
                self.note.remove()
            self.note = Words(words, 374, 96, size=2, color=NO if tone == "bad" else OK, layer="screen", plate=True)
            self.run(self.reads(self.note))

    def reads(self, words):
        words.pop(1.2)
        yield 1.1
        for i in range(20):
            words.alpha = 1 - i / 20
            yield
        if not words.gone:
            words.remove()

    def breaks(self, hole):
        self.broke = True
        self.changed += 1
        self.points_at = 0.6
        self.sound("key")
        hole.word = Words("break", hole.x, 150, color="#ffffff", layer="air")
        hole.word.pop(1.5)
        self.call("break ends the loop, so she leaps")
        self.haunt(hole)
        self.types()

    # ---- her ghosts show what she'll do when she gets there

    def haunt(self, p):
        if p.done or p.forced:
            return
        line = self.broke if p.hole() else p.kind if self.smart or self.end else self.lines[p.n % 4]
        bad = self.wrong(p)
        tall = p.kind if isinstance(p.kind, int) and self.counts and isinstance(line, int) else line
        look = (bad, tall)
        if look == p.red:
            return
        first, p.red = p.red is None, look
        if p.kind == "." and line == ".":
            if p.ghost:
                p.ghost.remove()
                p.ghost = None
            return
        if p.ghost is None:
            p.ghost = Actor("br_ok_run", p.x, ROAD, layer="air", shadow=False)
        g = p.ghost
        g.angle = g.z = 0
        g.x = p.x
        g.alpha = 1 if bad else 0.85
        if p.hole():
            g.picture = "br_no_run" if bad else "br_ok_jump"
            if not bad:
                g.z = 84
        elif tall == "D":
            g.picture = "br_no_duck" if bad else "br_ok_duck"
            if bad:
                g.x = p.x - 92
        elif tall == ".":
            g.picture = "br_no_run"
            g.x = p.x - (92 if p.kind != "D" else 74)
        else:
            g.picture = "br_no_jump" if bad else "br_ok_jump"
            high = p.shape(tall)[2]
            g.z = high if not bad else 34 if p.kind == "D" else max(6, high - 34)
            if bad:
                g.x = p.x - (52 if p.kind == "D" else 88)
        if not first:
            g.pop(1.12)

    def ghosts(self, dt):
        """The first red one shivers, because the next key goes to that one. When she gets there she runs right into hers."""
        first = next((p for p in self.row if p.ghost and p.red[0] and not p.done), None)
        for p in self.row:
            g = p.ghost
            if not g:
                continue
            if p.done or self.far > p.x - (96 if not p.hole() else 190):
                g.alpha -= dt * 6
                if p.word:
                    p.word.remove()
                    p.word = None
                if g.alpha <= 0:
                    g.remove()
                    p.ghost = None
            elif p.red[0]:
                if p.hole():
                    k = self.time * 0.9 % 1
                    g.x, g.z, g.angle, g.alpha = p.x - 110 + 90 * k, 10 - 190 * k * k, 62 * k, 1 if k < 0.6 else 2.5 * (1 - k)
                else:
                    g.alpha = 1 if p is first else 0.6
                    g.angle = 2.4 * math.sin(self.time * 42) if p is first else 0

    # ---- running

    def update(self, dt):
        self.life(dt)
        if self.end == "there":
            self.follows()
            return
        self.pace += (self.want_pace - self.pace) * min(1, dt * 10)
        if self.sits > 0:
            self.sits -= dt
            self.bumped()
        else:
            self.far += self.speed * self.pace * dt
            self.runs()
        self.sees()
        self.build()
        self.follows()
        self.looks_up()
        self.shows()
        if self.lead is not None:
            self.falls(dt)

    def sees(self):
        """Every place that comes into sight gets its ghost."""
        far, new = self.far + PARTS[self.part][2], False
        for p in self.row:
            if not p.seen and p.x < far + (120 if p.hole() else 0):
                p.seen = new = True
                self.haunt(p)
                if self.may_if and p.n == self.may_if and not self.smart:
                    self.call("Press Space and let her look")
                    self.sound("deny")
                if p.hole():
                    self.call("A hole! Press Space to break out")
                    self.sound("deny")
                    if p.kind == "E":
                        self.risen = 0
                        self.halo = Actor("br_halo", 0, 9, layer="floor", alpha=0, scale=0.7, shadow=False)
                        self.sun = Actor("br_sun0", 0, 206, layer="floor", shadow=False)
        if new:
            self.types()

    def runs(self):
        """What she's doing right now: running, in the air, or flat on her belly."""
        p = next((q for q in self.row if not q.done), None)
        self.want_pace = 1
        if p and self.does is None:
            line = "J" if p.hole() else p.kind if p.forced or self.smart or self.end else self.lines[p.n % 4]
            if isinstance(p.kind, int) and self.counts and isinstance(line, int):
                line = p.kind
            a, b, high = p.shape(line)
            if self.wrong(p):
                if not self.waits_for_him(p, a - self.far) and self.far >= a + LATE:
                    if p.hole():
                        p.forced = "late"
                        self.broke = True
                    else:
                        self.bump(p)
                    return
            elif p.kind == "." and line == ".":
                if self.far >= p.x:
                    self.passes(p)
            elif self.far >= a:
                self.does = (p, self.far, b, high, line)
                self.takes_off(p, line)
        if self.road.mouse and self.does is None:
            self.sees_it_early()
        r = self.rusty
        r.x = self.far
        if self.does:
            p, a, b, high, line = self.does
            k = clamp((self.far - a) / (b - a), 0, 1)
            if line == "D":
                r.picture, r.z, r.angle = "br_duck" if k < 0.5 else "br_duck2", 0, 0
            else:
                # her front goes up first and comes down first, and her other paws stay on the ground as long as they can
                up = min(1, k * 7, (1 - k) * 7)
                r.angle = -24 * math.cos(math.pi * k) * up
                r.z = high * 4 * k * (1 - k) + 68 * abs(math.sin(math.radians(r.angle)))
                r.picture = RUN[4] if k < 0.12 else RUN[7] if k < 0.55 else RUN[0]
                if p.hole():
                    self.want_pace = 0.42 if k < 0.85 else 1
                    if p.kind == "E":
                        r.tint = self.thor.tint = "#3c2c4a" if 0.12 < k < 0.86 else None
                elif high > 100:
                    self.want_pace = 1 - high / 420
            if self.far >= p.x and not p.done:
                self.passes(p)
            if k >= 1:
                self.does = None
                r.z = r.angle = 0
                self.lands(p, line)
        else:
            r.z = r.angle = 0
            r.picture = RUN[int(self.far / PLACE * 8) % 8]
            # iron paws on the bridge, two steps for every place
            if int(self.far / PLACE * 2) != self.paws:
                self.paws = int(self.far / PLACE * 2)
                self.sound("iron_paws")

    def waits_for_him(self, p, left):
        """The first two, every hole and the four wrong lines wait nearly still, so he has the time to find the key.
        In front of every other wrong line she gets slower, because she can see it isn't right."""
        if self.lesson < 2:
            if left > 150:
                return False
            if self.since is None:
                self.since = self.time
            if self.time - self.since > 7:
                return False
            self.call(self.how_to(p.kind))
            self.want_pace = 0.05 if left > 60 else 0
            return True
        long = p.hole() or self.may_if and p.n < self.may_if + 4
        if left < (210 if p.hole() else 170):
            if self.since is None:
                self.since = self.time
            self.want_pace = (0.12 if self.time - self.since < 2 else 1) if long else self.help(DOUBT)
        return False

    def sees_it_early(self):
        """A mouse has a longer way than a finger, so with one she gets slower for a wrong line before she's past the place in front of it."""
        bad = next((q for q in self.ahead() if self.wrong(q)), None)
        if bad and self.lesson > 1 and bad.x - JUMP[0] - self.far < EARLY:
            self.want_pace = min(self.want_pace, self.help(DOUBT))

    def help(self, many):
        return many[min(self.lost_rounds + (1 if self.road.mouse else 0), 3)]

    def shows(self):
        """The key he needs now hangs at the spot where she needs it: over the block, under the plank, over the hole."""
        key, word, x, y = None, "", 0, 0
        hole = self.hole_ahead()
        if self.over or self.end == "there":
            pass
        elif hole:
            key, word, x, y = "space", "Leap", hole.x - 10, 130
        elif self.in_trouble():
            key, word, x, y = "space", "Let her look", self.camera + 330, 130
        elif self.smart:
            if not (self.held("space") or self.mouse_down) and not self.end:
                key, word, x, y = "space", "Hold", self.far + 100, 100
        else:
            p = next((q for q in self.ahead() if self.wrong(q)), None)
            if p and (self.sure < SURE or self.far + self.speed * SOON > p.x - JUMP[0]):
                if p.kind == "D":
                    key, word, x, y = "down", "Duck", p.x + 26, 190
                else:
                    many = p.kind if isinstance(p.kind, int) else 1
                    key, word, x, y = "up", "Jump" if many < 2 else "Jump higher", p.x + 14, 196 - 32 * many
        # to another spot it never slides, because on its way it would hang over the wrong block
        if key and abs(x - self.hung) > 60:
            self.blinks = 3
        self.hung = x
        if self.blinks > 0:
            self.blinks -= 1
            key = None
        self.tip.show(key, word)
        self.tip.x, self.tip.y = clamp(x, self.camera + 70, self.camera + 602 - 4.5 * len(word)), y + self.low

    def takes_off(self, p, line):
        self.since = None
        if line != "D":
            self.burst("dust", (self.far - 60, ROAD), 5)
        if p.hole():
            self.crumbs(6)

    def lands(self, p, line):
        if line == "D":
            return
        self.burst("sparks" if self.speed > 380 else "dust", (self.far + 50, ROAD), 7)
        self.sound("iron_lands")
        if p.hole() and p.forced:
            self.hanging, self.sits = p, 1.5
            self.sound("deny")
            self.crumbs(6)
        elif p.hole():
            self.other_side(p)
        elif isinstance(line, int) and line > 3:
            self.shake(2 + line / 2, 0.2)

    def passes(self, p):
        """She got through, and that makes her a little faster."""
        p.done = True
        self.steps += 4
        if p.beam:
            self.run(self.sways(p.beam))
        if p.bird:
            self.run(self.flies(p.bird))
        if p.hole():
            return
        if not p.forced and not self.smart:
            self.speed = min(self.top(), self.speed + MORE)
        if self.lesson < 2 and p.kind != ".":
            self.lesson += 1
            if self.lesson == 2:
                self.run(self.knows_now())
        if p.n % 4 == 3:
            self.lamp()

    def sways(self, beam):
        for i in range(24):
            if beam.gone:
                return
            beam.angle = -14 * math.sin(i * 0.55) * (1 - i / 24)
            yield

    def flies(self, bird):
        """The pigeon had a good place up there."""
        self.sound("flock")
        for i in range(80):
            if bird.gone:
                return
            bird.picture = "pigeon-up" if i // 5 % 2 else "pigeon-down"
            bird.x += 2.2 + self.speed / 60
            bird.z += 1.9
            yield
        bird.z = 400

    def lamp(self):
        """It only goes on when nothing went wrong since the last one."""
        clean, self.clean = self.clean, True
        for l in self.lamps:
            if l.picture == "br_lamp" and not l.passed:
                l.passed = True
                if not clean:
                    self.tells_why("No lamp after a crash")
                    self.sound("breaker")
                    return
                l.picture = "br_lamp_on"
                glow = Actor("br_glow", l.x, ROAD - 6, z=54, shadow=False)
                self.loose.append(glow)
                glow.pop(1.5)
                self.sound("switch")
                break
        self.lit += 1
        self.score = self.lit
        self.tells()

    def tells(self):
        if self.hole_ahead() or self.in_trouble():
            return
        self.call("Hold Space and let it run" if self.smart else "The bridge is falling, fix the red" if self.lead is not None else "Red is wrong. Click high or low" if self._mousy else "Red is wrong. Press up or down", "%d lamp%s" % (self.lit, "" if self.lit == 1 else "s"))

    def tells_it(self, words):
        self.call(words)
        yield 1.8
        self.tells()

    def knows_now(self):
        """The same two come once more, and she does them by herself. Then the clock starts."""
        self.sure = 0
        yield 0.3
        self.call("She does it again by herself")
        yield self.until(lambda: self.lit >= 2, 8)
        self.clock = LONG
        self.tells()

    # ---- when a line is wrong

    def bump(self, p):
        """Bong. She sits there until her head has stopped turning, and then she climbs over it."""
        self.sits, p.forced, self.since = OOPS, True, None
        self.sure = 0
        words = ("Crash! Click high", "Crash! Click low") if self._mousy else ("Crash! Up for a block", "Crash! Down for a plank")
        self.tells_why(words[p.kind == "D"])
        if p.word:
            p.word.remove()
            p.word = None
        self.crashes += 1
        self.clean = False
        self.speed = max(SLOW, self.speed * 0.6)
        self.road.calm = True
        self.far = p.x - (72 if p.kind != "D" else 62)
        r = self.rusty
        r.picture, r.x, r.z, r.angle = "br_body", self.far, 0, 0
        self.head = Actor("br_head", self.far + 30, ROAD + 2, z=52, joint="middle", shadow=False)
        self.head.turn(360, OOPS * 0.75)
        self.shake(5, 0.25)
        self.sound("metal")
        self.sound("parts")
        self.burst("sparks", (self.far + 56, ROAD - 70), 14)
        self.burst("stars", (self.far + 40, ROAD - 100), 5)
        self.run(self.bug())
        if p.beam:
            self.run(self.sways(p.beam))
        if p.ghost:
            p.ghost.remove()
            p.ghost = None
        if self.lead is not None:
            self.lead -= self.help(NEARER)
        self.types()

    def hangs(self):
        """Nobody said break, so she only got her claws on the other side. She has to climb up."""
        k, r = 1 - self.sits / 1.5, self.rusty
        edge = self.hanging.x + HOLE / 2
        up = clamp((k - 0.55) / 0.4, 0, 1)
        up = up * up * (3 - 2 * up)
        r.picture = RUN[int(self.time * 14) % 8] if up < 1 else RUN[0]
        r.x, r.z, r.angle = edge - 34 + 94 * up, -58 * (1 - up) + 34 * math.sin(math.pi * up), -66 * (1 - up) + 3 * math.sin(self.time * 30) * (1 - up)
        if self.sits <= 0:
            p, self.hanging = self.hanging, None
            self.far = r.x = edge + 60
            r.z = r.angle = 0
            self.speed = SLOW
            self.other_side(p)

    def bumped(self):
        if self.hanging:
            self.hangs()
            return
        k = 1 - self.sits / OOPS
        self.rusty.x = self.far - 10 * math.sin(math.pi * min(1, k * 2.5))
        self.head.x, self.head.z = self.rusty.x + 30, 75 + 16 * math.sin(math.pi * min(1, k * 1.4))
        if self.sits <= 0:
            self.head.remove()
            self.head = None

    def bug(self):
        """There it is. It comes out of her ear and flies off, and the line is still wrong."""
        b = Actor("bug", self.far + 34, ROAD + 3, z=112, scale=0.7, layer="air", shadow=False)
        self.loose.append(b)
        yield 0.35
        for i in range(70):
            b.x += 1.6 + 4 * math.sin(i * 0.3)
            b.z += 1.9
            b.angle = 18 * math.sin(i * 0.5)
            yield
        b.remove()

    # ---- a hole in the bridge

    def other_side(self, p):
        """On the other side her program is empty, and something new begins."""
        self.hole, self.broke = None, False
        self.shake(5, 0.25)
        self.sound("stone")
        self.crumbs(5)
        if p.kind == "E":
            self.call()
            self.run(self.arrives())
            return
        self.clean = True
        self.part += 1
        self.lines, self.counts = ["."] * 4, False
        self.road.part(self.part)
        self.types()
        self.tells()
        if self.part == 1:
            self.fogs = [Actor("br_fog", 0, ROAD - 30 - 10 * i, z=-120, layer="air", alpha=0, shadow=False) for i in (0, 1)]
        elif self.part == 2:
            self.fade("br_night", 0, 14)
        else:
            self.lead = 260
            self.fade("br_violet", 0, 16)

    def falls(self, dt):
        """The bridge comes down behind her, one arch after the other, and every crash brings it closer."""
        if self.smart:
            fast = self.held("space") or self.mouse_down
            self.speed += ((TURBO if fast else RUNS_BY_ITSELF) - self.speed) * min(1, dt * 1.8)
            self.lead += dt * (26 if fast else -16)
            if fast and self.does is None and random.random() < 0.3:
                self.burst("sparks", (self.far - 50, ROAD - 4), 4)
        else:
            self.lead += dt * 20
        self.lead = min(140, self.lead)
        front = self.far - self.lead
        for s in self.spans:
            if s.x + 40 < front and not s.playing and s.layer == "floor" and s.angle == 0:
                s.angle = 0.1
                self.run(self.comes_down(s))
        if self.lead < 30 and self.does is None and self.sits <= 0:
            # a leap over the last hole would never come down again, so right before it nobody gets caught
            if any(p.hole() and not p.done and p.x < self.far + LAMP + HOLE for p in self.row):
                self.lead = 30
            else:
                self.caught()

    def comes_down(self, s):
        self.sound("stone_lands")
        self.shake(2, 0.2)
        if self.smart:              # she is so fast now that the smoke would only be a white lump at the edge
            for i in (-36, -8, 20):
                self.burst("dust", (s.x + i, ROAD + 2), 2)
        else:
            self.burst("smoke", (s.x, ROAD + 10), 8)
        turn, fall = random.choice((-1, 1)) * random.randint(18, 40), 40.0
        while s.y < 620 and not s.gone:
            fall += 14
            s.y += fall / 60
            s.angle += turn / 60
            yield
        s.y = 900

    def caught(self):
        """It got her. She jumps out of the dust all the way to the next lamp but one, and that costs three."""
        self.lead = 150
        self.lit = max(0, self.lit - 3)
        self.score = self.lit
        self.tells_why("Too slow, 3 lamps lost", now=True)
        self.shake(8, 0.4)
        self.sound("crate")
        self.speed = SLOW * 1.4
        for i in (-60, 0, 50):
            self.burst("smoke", (self.far + i, ROAD), 9)
        for q in self.row:
            if not q.hole() and q.x < self.far + LAMP + 70:
                q.done = True
        leap = Place(0, self.far, "L")
        leap.done = True
        self.does = (leap, self.far, self.far + LAMP, 104, "J")
        self.types()
        self.tells()

    def crumbs(self, n):
        for i in range(n):
            s = Actor("br_stone%d" % (i % 3), self.far + random.randint(-70, 40), ROAD + 4, layer="floor", shadow=False)
            self.loose.append(s)
            s.glide(s.x + random.randint(-30, 50), ROAD + 130, 0.9 + random.random() * 0.5)
            s.turn(random.randint(-300, 300), 1.3)

    # ---- everything else

    def follows(self):
        self.camera = self.far - self.here
        r, t = self.rusty, self.thor
        flat = r.picture in ("br_duck", "br_duck2")
        if r.picture == "br_body":
            t.x, t.z, t.angle, t.picture = r.x - 6, 60 + 6 * abs(math.sin(self.time * 14)), -8, "br_go" if self.points_at > 0 else "br_ride"
        else:
            seat = 26 if flat else SEAT[RUN.index(r.picture)]
            lean = math.radians(r.angle)
            t.x, t.z, t.angle = r.x + (seat - 16) * math.sin(lean), r.z + 16 + (seat - 16) * math.cos(lean), r.angle
            if self.does and self.does[3] > 100:
                t.z += 12
            t.picture = "br_flat" if flat else "br_go" if self.points_at > 0 else "br_ride"
        fast = self.smart and self.end != "there"
        self.here += ((268 if fast else HERE) - self.here) * 0.03 if self.end != "there" else 0
        for i, a in enumerate(self.trail):
            a.picture, a.x, a.z, a.angle = r.picture if r.picture != "br_body" else RUN[0], r.x - 26 - 28 * i, r.z, r.angle
            a.alpha = (0.42 - 0.2 * i) * clamp((self.speed - 600) / 160, 0, 1) if fast else 0
        self.moon.x, self.water.x = self.camera + 330, self.camera + 114
        self.water.picture = "br_water%d" % (int(self.time * 9) % 4)
        if self.sun:
            self.sun.x = self.halo.x = self.camera + 304
        for i, f in enumerate(self.fogs):
            f.x = self.camera + 604 - 34 * i + 8 * math.sin(self.time * 0.7 + i * 2)
        n = int((self.far - 440 + PLACE / 2) // PLACE)
        i = n % 4 + 1 if n >= 0 else 0
        if self.smart:
            i = 4 if self.rusty.picture in ("br_duck", "br_duck2") else 2 if self.does else 1
        self.light.z = 18 - (59 + 13 * (5 if self.broke else i))

    def looks_up(self):
        """On a high jump the picture goes up with her, or Thor's head is gone."""
        low = 0.86 * max(0, self.rusty.z - 70) if self.does and self.end != "there" else 0
        if low == self.low == 0:
            return
        self.low = low
        some = self.spans + self.lamps + [self.rusty, self.thor] + [a for a in self.loose if not (a.picture or "").startswith("br_stone")]
        for p in self.row:
            some += p.things + [a for a in (p.ghost, p.word) if a]
        for a in some:
            # whoever came into the picture a moment ago hasn't moved yet
            a.y += low - self.lower.get(a, 0)
        self.lower = dict((a, low) for a in some) if low else {}

    def life(self, dt):
        """What moves by itself."""
        self.points_at -= dt
        self.hurry = max(0, self.hurry - dt * 0.6)
        self.next_star -= dt
        if self.next_star < 0 and self.part < 2:
            self.next_star = random.randint(9, 15)
            self.run(self.falling_star())
        if self.smart and self.end != "there" and len(self.wind) < 6 and random.random() < 0.2:
            self.wind.append(Actor("br_wind", self.camera + 760, random.randint(60, 226), layer="air", alpha=0.55, shadow=False))
        for w in self.wind[:]:
            w.x -= dt * 700
            if w.x < self.camera - 90:
                w.remove()
                self.wind.remove(w)
        self.ghosts(dt)
        self.moon.y += dt * 0.7
        if self.sun:
            # it comes up from behind the land, one row at a time
            self.risen = min(45, self.risen + dt * 7.5)
            self.sun.picture, self.sun.y = "br_sun%d" % int(self.risen), 206 - int(self.risen)
            self.halo.scale = 0.7 + self.risen / 110
            self.halo.z = self.halo.y - 163 + int(self.risen) - 140 * self.halo.scale
            self.halo.alpha = min(1, self.risen / 16) * (0.94 + 0.06 * math.sin(self.time * 1.6))
        if self.part >= 2:
            self.moon.alpha = max(0, self.moon.alpha - dt / 14)
        for i, f in enumerate(self.fogs):
            f.alpha = clamp(f.alpha + (dt if self.part == 1 else -dt), 0, (0.94, 0.6)[i])

    def falling_star(self):
        s = Actor("br_wind", 0, random.randint(56, 76), layer="floor", angle=-24, scale=0.6, shadow=False)
        x = random.randint(220, 330)
        for i in range(30):
            s.x, s.y, s.alpha = self.camera + x - i * 5, s.y + 2.2, 1 - i / 30
            yield
        s.remove()

    def time_up(self):
        """The last lamp. After it there's no bridge any more, and what's left before it she does by herself."""
        self.clock = None
        if not self.end:
            self.end = "soon"
            for p in self.ahead():
                self.haunt(p)
            self.types()

    def gate(self, x):
        """Where the bridge ends: the gate, two judges and the team."""
        self.finish_at = x + 200
        self.people = [Actor("br_gate", x + 560, ROAD - 8, shadow=False)]
        self.judge = Actor("judge-woman", self.finish_at + 100, ROAD + 1, face="west")
        self.people += [Actor(n, x + 470 + 44 * i, ROAD - 1 - i % 2, face="west") for i, n in enumerate(TEAM)]

    def arrives(self):
        self.end = "there"
        r, x = self.rusty, self.far
        r.picture = RUN[0]
        for one in [self.plate, self.light] + self.text:
            one.glide(one.x - 170, one.y, 0.7)
        for i in range(66):
            k = (i + 1) / 66
            self.far = x + (self.finish_at - x) * (1 - (1 - k) ** 2)
            self.here = HERE - 62 * k
            r.x = self.far
            if i % 6 == 0 and k < 0.8:
                self.burst("sparks", (self.far + 40, ROAD), 4)
            self.judge.angle = 10 * k
            self.build()
            yield
        yield 0.6
        r.picture, r.x = "br_body", self.far + 26
        self.head = Actor("br_head", r.x + 30, ROAD + 2, z=75, joint="middle", shadow=False)
        self.sound("purr")
        for i in range(48):
            self.head.x = r.x + 30 + 5 * abs(math.sin(i * 0.2))
            self.head.angle = 9 * math.sin(i * 0.4)
            yield
        self.judge.angle = 0
        self.points_at = 9
        self.cheer(self.people[1:], 3)
        self.burst("confetti", (self.far + 60, 60), 30)
        self.judge.say("Good cat.", 2)
        yield 2.4
        self.finish("She made it!", "You changed %d line%s." % (self.changed, "" if self.changed == 1 else "s"), "She took %d steps." % self.steps, "BLHS took first and third in this at state in 2026.")

    def demo(self):
        for key in ("up", "down"):
            yield self.until(lambda: self.tip.text and self.want_pace < 0.1, 8)
            yield 0.9
            yield self.tap(key)
            yield 0.5
        yield 4
