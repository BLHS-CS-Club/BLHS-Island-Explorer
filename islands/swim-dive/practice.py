"""The first year. It's the first practice, and everybody swims in a circle and stays on the right, like cars."""
import math
import random

from minigame import Actor, KeyPlate, Line, clamp, people, pictures

from pool import Pool

LEFT, RIGHT = 50, 570                       # where a swimmer turns around
LONG, ROUND = RIGHT - LEFT, 2 * (RIGHT - LEFT)
NEAR, MIDDLE, FAR, STEP = 276, 245, 214, 31  # to the right they swim at the bottom, to the left at the top, and in the middle people pass
GAP = 49                                    # how far apart the ones behind him are
GRACE = 0.2                                 # that much too late at the wall is still fine
FLOATS = 190                                # the red floats are this far from the wall, and there everybody has to come up
WHO = "a b c d e".split()
STROKES = "crawl1 crawl2 crawl3 back1 back2 back3 breast1 breast2 breast3 fly1 fly2 fly3 board happy air under".split()
SWIMMERS = pictures("lane.png", 80, 42, [s + "-" + w for w in WHO for s in STROKES] + [s + "-" + w + "-teal" for w in WHO for s in STROKES], whole=True)
CAT = pictures("laps_thor.png", 84, 50, "cat-paddle1 cat-paddle2 cat-breath cat-crawl1 cat-crawl2 cat-crawl3 cat-under1 cat-under2 cat-ball cat-happy", whole=True)
SWIRL = pictures("whirl.png", 560, 104, ["swirl%d" % i for i in range(12)], whole=True)
FINS = pictures("fins.png", 48, 32, "fins fin1 fin2", whole=True)
CROWD = people("girl-curls")
# how fast they are, and what the host calls. a pair swims next to each other and never stops talking
PACE = {"crawl": 74, "board": 58, "back": 86, "breast": 72, "fly": 98, "fast": 135}

SORRY = ["Sorry!", "Ow! Sorry.", "My bad!"]
WHOA = ["Whoa!", "Wait for me!", "So fast!"]


def place(s, out):
    """Where somebody is who's this far around the circle and this far out of their own side, and if they swim to the right."""
    s %= ROUND
    right = s < LONG
    along = s if right else s - LONG
    x, y = (LEFT + along, NEAR - out * STEP) if right else (RIGHT - along, FAR + out * STEP)
    turn = min(along, LONG - along)
    if turn < 16:
        y = MIDDLE + (y - MIDDLE) * math.sin(turn / 16 * 1.57)
    return x, y, right


class Swimmer(Actor):
    """Somebody at practice. You only see what sticks out of the water."""

    def __init__(self, who, s, stroke="crawl", pace=None):
        Actor.__init__(self, "crawl1-" + who, -90, 0, shadow=False)
        self.who, self.s, self.stroke = who, s, stroke
        self.pace = pace or PACE[stroke] * random.uniform(0.94, 1.06)
        self.out = self.row = self.now = 0          # 0 is their own side, 1 is the middle, 2 is the other side
        self.beat, self.stuck, self.dizzy, self.behind = random.random() * 3, 0, 0, None
        self.teal, self.pal, self.slow, self.was, self.right, self.shy = False, None, None, 0, True, 0

    def go(self, dt, ease):
        """How fast they are right now. Everybody swims this stroke in another way."""
        self.beat += dt
        if self.dizzy > 0:
            self.dizzy -= dt
            return 24
        if self.stroke == "breast":                 # pull, kick, and then he glides
            k = self.beat % 1.4
            return ease * (125 - 70 * k if k < 1 else 42)
        if self.stroke == "fly":
            return self.pace * ease * (1.35 if self.beat % 1.5 < 0.5 else 0.82)
        return self.pace * ease

    def draw(self, x, y, right, moved, deep=False):
        self.x, self.y, self.right, self.flip = x, y, right, not right
        k = self.beat
        if deep:
            look = "under"
        elif self.dizzy > 0:
            look = "back%d" % (1 + int(k * 4) % 3)
        elif self.stroke == "breast" and not self.teal:
            k %= 1.4
            look = "breast3" if k < 0.3 else "breast1" if k < 0.95 else "breast2"
        elif self.stroke == "fly" and not self.teal:
            k %= 1.5
            look = "fly1" if k < 0.5 else "fly2" if k < 0.95 else "fly3"
        elif self.stroke in ("board", "back") and not self.teal:
            look = "board" if self.stroke == "board" else "back%d" % (1 + int(k * 3.2) % 3)
        else:
            look = "crawl%d" % (1 + int(k * 2.6 * (1 + moved / 160)) % 3)
        self.picture = look + "-" + self.who + ("-teal" if self.teal else "")
        self.layer = "floor" if deep else None
        self.z = 0 if deep else 1.6 * math.sin(self.beat * 5 + self.s * 0.03)


class KeepRight(Pool):
    title = "Keep Right"
    how = "Swim past somebody, and they get a teal cap and follow you. When everybody follows you, the water starts to turn. Do it three times."
    controls = [("up down", "hold it to swim past somebody"), ("space", "turn at the wall, hold it to stay under water"),
                ("mouse", "he swims to it, click to turn, hold it to stay under")]
    arrows_by = "mouse"
    goals = ("get all 8 behind you", "get all 12 behind you", "get all 18 behind you")
    school = "Nobody gets cut from the swim team, so a lane can get pretty full."
    scene = "dawn"
    darkness = 0.2
    clock = 86
    sounds_like = "pool"
    bounds = (0, 0, 640, 300)
    moves = ["birds", ("flow", 573, 137, 24, 54), ("flow", 621, 57, 14, 62), ("glitter", 78, 196, 118, 62)]
    CIRCLES = [(8, 6), (12, 7), (18, 0)]        # how many people there are, and for how many seconds the water turns

    def start(self):
        self.gold = Actor("morning", 320, -42, joint="top", layer="floor", shadow=False, alpha=0)
        self.sun = Actor("sun", 104, 67, joint="middle", layer="floor", shadow=False, alpha=0)
        self.firs = Actor("firs", 106, 90, layer="floor", shadow=False)
        self.net = [Actor("light_net", x, 262, layer="floor", shadow=False, alpha=0.16, tint="#ffcf8a") for x in (0, 640)]
        self.swirl = Actor("swirl0", 310, 296, layer="floor", shadow=False, alpha=0)
        self.marks = [Line([(x, y - 13), (x, y + 13)], "#8fe0d8", 3, layer="floor", alpha=0.3) for x, y in ((RIGHT + 2, 268), (LEFT - 2, 206))]
        self.host = Actor("host_dry", 446, 170)
        self.crowd = [self.host] + [Actor(who, x, 170, face=face) for who, x, face in (("fan_towel", 96, "south"), ("fan_teal_cap", 126, "south"), ("fan_white_cap", 256, "south"), ("fan_hoodie", 288, "south"), ("girl-curls", 500, "south-west"))]
        self.lamps = [Actor(None, x, 90, shines=60) for x in (147, 310, 435)]
        self.free, self.line, self.jumpers, self.toys = [], [], [], []
        self.way = [0] * 320                    # how far out he was, every four pixels, and 10 more when he was under water
        self.mode, self.s, self.out, self.v, self.lean, self.need, self.circle = "dry", 40, 0, 0, 0, 1, 0
        self.stun = self.tired = self.under = self.spin = self.turns = self.closed = self.lost = 0
        self.flipped, self.late, self.perfect, self.mouse_used, self.dressed = None, 0, False, False, False
        self.pull, self.fly_out, self.done, self.ends = 40, False, False, False
        self.easy, self.fins, self.next_fins, self.pair, self.tail = False, 0, 0, None, 0
        self.feet = Actor("fin1", -90, 0, shadow=False, alpha=0)
        self.thor = Actor("thor", 24, 262, face="south-east", shadow=False)
        self.tip, self.tip_since, self.real = KeyPlate(None, "", self.thor), 0, False
        self.walls_done = self.passes_done = self.waits_behind = 0      # what he can do already needs no key any more

    # ---- how it goes

    def play(self):
        if self.free:                                   # the game that plays itself has its own people
            return
        self.real = True
        slow = Swimmer("a", 232, "crawl", 46)
        self.free.append(slow)
        self.call("Jump in")
        yield self.until(lambda: self.mode != "dry", 4)
        if self.mode == "dry":
            self.crowd[1].say("Everybody fits!", 2)
            self.jump_in()
        yield self.until(lambda: self.mode == "laps")
        self.call("Swim past the red cap")
        yield self.until(lambda: self.line, 14)
        if self.line:
            self.call("Teal caps swim behind you now", None, 2.2)
        for self.circle, (many, turns) in enumerate(self.CIRCLES):
            self.need = many
            self.everybody_in(many)
            yield from self.laps()
            if self.ends and len(self.line) < many:
                break
            yield from self.close(turns)
        if not self.done:
            yield from self.last_one()
        yield from self.everybody_out()

    def laps(self):
        """Until everybody's behind him, and every few seconds the host calls something else."""
        calls = [["board"], ["back", "breast"], ["fast"]][self.circle]
        began = self.since = self.time
        self.easy, self.next_fins = False, self.time + 19
        if self.circle == 2:
            self.shout("Everybody else, butterfly!", "fly")
        while len(self.line) < self.need and not self.ends:
            gone = self.time - began
            if calls and gone > (4, 0.5, 13)[self.circle] + 8 * (len(calls) % 2 == 1 and self.circle == 1):
                stroke = calls.pop(0)
                if stroke == "fast":
                    self.shout("The fast ones are coming!")
                    self.call("Careful, fast ones in the middle!", None, 2.2)
                    self.jumps([Swimmer(w, self.s + ROUND * 0.45 - 30 * i, "fast") for i, w in enumerate("bde")])
                else:
                    self.shout({"board": "You two, take a kickboard!", "back": "Everybody else, on your back!", "breast": "Everybody else, breaststroke!"}[stroke], stroke)
            if (self.circle or self.lost_rounds) and self.time > self.next_fins and not self.fins and not self.pair:
                self.throws_fins()
            yield
        if self.pair:
            self.pair.remove()
            self.pair = None

    def shout(self, text, stroke=None):
        """The host whistles, and everybody who swims alone does that now. What Thor has to do stays on top."""
        self.sound("whistle")
        self.host.say(text, 2)
        if not stroke:
            return
        alone = [f for f in self.free if f.stroke != "fast"]
        if stroke == "board":                       # only two of them, side by side
            alone = sorted(alone, key=lambda f: -((f.s - self.s) % ROUND))[:2]
            if len(alone) == 2:
                (a, b) = alone
                a.pal, b.pal, b.s, b.row, a.pace, b.pace = b, a, a.s, 1, 58, 58
                self.after(2.5, self.gossips, a)
        for f in alone:
            f.stroke = stroke
            if stroke != "board":
                f.pace, f.pal, f.row = PACE[stroke] * random.uniform(0.94, 1.06), None, 0

    # ---- the fins

    def throws_fins(self):
        """When a circle takes that long she throws him her fins. From then on nobody passes anybody any more, and a bump costs less."""
        self.easy, self.next_fins = True, self.time + 15
        self.shout("Here, take my fins!")
        self.call("Swim into the fins to get fast", None, 2.4)
        self.host.hop(10)
        s = self.s + self.v * 0.8 + 190
        if (s % LONG) < 70 or (s % LONG) > LONG - 50:
            s += 120                                    # not right at the wall
        x, y, _ = place(s, 0.3)
        pair = Actor("fins", self.host.x, 126, shadow=False)
        pair.at = None

        def flies():
            yield pair.toss(x, y, 0.8, 60)
            if not pair.gone:                           # the circle can be closed while they're still in the air
                self.splash(x, y - 4, 0.4)
                pair.at = s % ROUND
        self.pair = pair
        self.run(flies())

    def finds_them(self, dt):
        """They float right where he swims, so he can't miss them."""
        pair = self.pair
        if pair and pair.at is not None:
            pair.z = 2 + 2 * math.sin(self.time * 5)
            if -20 < (self.s - pair.at + ROUND / 2) % ROUND - ROUND / 2 < 60 and self.stun <= 0:
                pair.remove()
                self.pair, self.fins = None, 6.5
                self.sound("splash")
                self.call("Now nobody can stop you!", None, 1.6)
                self.float("Fins!", (self.thor.x, self.thor.y - 40), "good")
                self.burst("stars", (self.thor.x, self.thor.y - 24), 8)
        if self.fins > 0:
            self.fins -= dt
            if self.fins <= 0:
                self.sound("plop")
                self.next_fins = self.time + 9
        t, right = self.thor, self.s % ROUND < LONG
        on = self.fins > 0 and self.spin <= 0 and self.mode == "laps" and min(self.s % LONG, self.to_wall()) > 14
        self.feet.alpha = 1 if on else 0
        self.feet.x, self.feet.y, self.feet.z, self.feet.flip, self.feet.layer = t.x + (-40 if right else 40), t.y + 1, t.z + 3, not right, t.layer
        self.feet.picture = "fin%d" % (1 + int(self.time * 9) % 2)
        if on and int(self.time * 12) != int((self.time - dt) * 12):
            self.burst("drops", (self.feet.x, t.y - 16), 2)

    def gossips(self, f):
        f.say("And then he just left?", 2)
        self.quiet = self.time + 2

    def everybody_in(self, many):
        """More people jump in, and nobody lands on him."""
        there = len(self.free) + len(self.line)
        spots = [self.s + ROUND * (0.16 + 0.8 * (i + 0.5) / (many - there)) for i in range(many - there - (3 if self.circle == 2 else 0))]
        stroke = ("crawl", "crawl", "fly")[self.circle]
        self.jumps([Swimmer(WHO[(i + there) % 5], s % ROUND, stroke) for i, s in enumerate(spots)])

    def jumps(self, who):
        for i, f in enumerate(who):
            f.air = -0.12 * i
            self.jumpers.append(f)

    def hints(self, dt):
        """The key he needs next hangs over him. What went right four times needs none, until it goes wrong again."""
        right, left = self.s % ROUND < LONG, self.to_wall() / max(60, self.v)
        away, home = ("up", "down") if right else ("down", "up")
        sign = 1 if right else -1
        key, word, now = None, "", True
        self.tip.aside = 0, 0
        if self.mode == "dry":
            key, word = "space", "Jump in"
        elif self.mode == "whirl" and self.fly_out:
            key, word = "space", "Jump out"
        elif self.late > 0:                             # a moment too late is still fine
            key, word = "space", "Turn"
        elif self.mode not in ("laps", "whirl") or self.stun > 0:
            pass
        elif self.under:
            if self.turns < 4 and self.mode == "laps":
                key, word = "space", "Stay under"
        elif left < (0.8 if self.mode == "whirl" else 1.1):
            if self.flipped != self.wall() and (self.walls_done < 4 or self.mode == "whirl"):
                key, word, now = "space", "Turn", left < self.early_enough()
        elif self.mode == "whirl":
            key, word, now = home, "Hold", self.out > 0.2 or not self.held(home)
        elif self.fins <= 0:
            ahead = [f for f in self.free if f.right == right and f.out < 0.6 and -34 < self.ahead(f) < 130]
            comes = [(f.x - self.thor.x) * sign for f in self.free if f.right != right and f.out > 0.45]
            comes = [far for far in comes if 0 < far < (self.v + 74) * 1.3]
            self.waits_behind = self.waits_behind + dt if self.out < 0.3 and [f for f in ahead if self.ahead(f) < 70] else 0
            if comes:
                if self.out > 0.4:
                    key, word = home, "Back"
            elif ahead and (self.passes_done < 4 or self.waits_behind > 2 or self.out > 0.4 and self.tip.text):
                key, word = away, "Swim past"
        if word == "Swim past" or not key and self.tip.text.endswith("Swim past"):
            if self.time < self.tip_since + 0.4 and self.tip.text and not key and self.stun <= 0 and left > 1.1:
                return                                  # it doesn't blink
        if not self.tip.text and key:
            self.tip_since = self.time
        self.tip.show(key, word, now)

    # ---- the circle is closed

    def close(self, seconds):
        """The last one gets hold of the first one, and everybody goes around like water in a sink."""
        yield self.until(lambda: self.time - self.joined > 0.5)
        self.closed += 1
        self.earn(self.closed)
        self.mode, self.pull = "whirl", 40 + 25 * self.circle
        self.sound("splash_big")
        self.shake(5, 0.4)
        self.call("All %d swim behind you!" % self.need, None, 1.6)
        self.gold_to((0.4, 0.75, 1)[self.circle])
        self.cheer(self.crowd, 2)
        if self.circle < 2:
            self.toys_in(self.circle)
            yield seconds
            self.let_go()
        else:
            yield from self.whirlpool()
            self.done = True

    def let_go(self):
        """Most of them are dizzy and swim alone again. The first ones hold on, because they want to do that once more."""
        self.mode = "laps"
        hold = (3, 7)[self.circle]
        for f in self.line[hold:]:
            f.teal, f.behind, f.row, f.out, f.dizzy, f.stroke, f.s, f.pace = False, None, 0, f.out, random.uniform(1, 1.8), "crawl", f.s % ROUND, PACE["crawl"] * random.uniform(0.94, 1.06)
            f.was = self.ahead(f)
        self.free, self.line = self.free + self.line[hold:], self.line[:hold]
        self.line_up()
        self.sound("laugh")
        if not self.dressed:
            self.dressed = True
            hat = Actor("cap_teal", self.host.x, 120, shadow=False, layer="air")
            hat.fly_into(self.thor, 0.5, 60)
            self.host.say("This cap has holes for your ears!", 2.5)

    def last_one(self):
        """Practice is almost over, and whoever is still alone comes too."""
        self.followed = len(self.line)                  # the others come along by themselves now, so they don't count
        self.shout("All together!")
        self.call("Time's up! Everybody swims along", None, 2)
        for f in list(self.free) + [j for j in self.jumpers]:
            if f in self.jumpers:
                self.jumpers.remove(f)
            elif f in self.free:
                self.free.remove(f)
            else:
                continue
            self.joins(f, False)
            yield 0.12
        yield 0.8
        self.circle, self.mode, self.pull = 2, "whirl", 85
        self.gold_to(1)
        yield from self.whirlpool()

    def whirlpool(self):
        """The big one. It gets faster and faster, and everything that lies around at the pool swims along."""
        self.clock = None
        self.toys_in(2)
        first, since = self.turns, self.time
        self.began = first
        while self.turns < first + 10 and self.time < since + 26:
            self.pull = 70 + 5 * (self.turns - first)
            if chance_of(0.012):
                self.shake(2, 0.2)
            yield
        self.fly_out = True

    def toys_in(self, much):
        for i, what in enumerate(("duck life-ring", "straw-hat ball", "water crate gull-standing")[much].split()):
            toy = Actor(what, random.choice((60, 330, 520)), 172, shadow=False)
            toy.at, toy.far, toy.t = random.random() * 6.3, 0.35 + 0.2 * i, 0
            self.toys.append(toy)
            self.after(0.2 * i, self.sound, "plop")

    def everybody_out(self):
        """One press, and everybody shoots out of the water at once."""
        self.call("Everybody out!")
        yield self.until(lambda: self.mode == "out", 1.6)
        self.mode = "out"
        self.call()
        self.freeze(0.15)
        self.shake(8, 0.6)
        self.sound("splash_big")
        self.swirl.alpha = 0
        for i, f in enumerate(self.line):
            f.out_at, f.layer, f.angle = 0, None, 0
            if i % 3 == 0:
                self.splash(f.x, f.y - 6, random.uniform(0.9, 1.5))
        t = self.thor
        t.picture, t.joint, t.layer, t.flip = "cat-ball", "middle", "air", False
        x, y, up = t.x, t.y - 20, 0
        while up < 1:
            up = min(1, up + self.dt / 1.5)
            t.x, t.y, t.angle = x + (372 - x) * up, y + (128 - y) * up - 330 * up * (1 - up), 1080 * up
            for f in self.line:
                f.picture = "happy-%s-teal" % f.who
                f.z = 46 * abs(math.sin(min(3.1, up * 4.2 + 0.0)))
            yield
        t.picture, t.joint, t.angle, t.x, t.y, t.layer = "soaked_thor", None, 0, 372, 178, None
        self.sound("tap")
        self.shake(3)
        self.cheer(self.crowd, 2)
        yield 0.7
        t.picture = "thor"
        t.face = "south"
        t.wiggle()
        self.burst("drops", (t.x, t.y - 30), 26)
        self.sound("splash")
        for who in self.crowd:
            who.hop()
            self.burst("drops", (who.x, 130), 3)
        yield 0.9
        t.picture = "thor_towel"
        self.sound("purr")
        yield 1.2
        many = len(self.line)
        self.finish("Practice is over!", ("They didn't all swim behind you this time.", "Everybody swam behind you once.", "Everybody swam behind you twice.", "Everybody swam behind you, all three times.")[self.closed],
                    "%d people swam in the last one." % many if self.closed > 2 else "When the time was up, %d of %d followed you." % (self.followed, self.need))

    def time_up(self):
        self.clock = None
        self.ends = True

    def gold_to(self, much):
        """The sun is a little higher, and the lanterns go out."""
        def brighter():
            while self.gold.alpha < much:
                self.gold.alpha = min(much, self.gold.alpha + self.dt * 0.3)
                self.sun.y, self.sun.alpha = 67 - 26 * self.gold.alpha, min(1, self.gold.alpha * 5)
                self.darkness = 0.2 * (1 - self.gold.alpha)
                for lamp in self.lamps:
                    lamp.shines = 60 * (1 - self.gold.alpha)
                yield
        self.run(brighter())

    def what_now(self):
        pass

    def small_talk(self):
        """What there is to do, when there's no news."""
        if self.time < self.quiet or self.over:
            return
        now = None
        if self.mode == "laps" and not self.ends:
            now = "Get everybody behind you: %d of %d" % (len(self.line), self.need)
        elif self.mode == "whirl":
            now = "Stay away from the middle!"
        if now and now != self.said:
            self.said = now
            Pool.call(self, now)
            self.said, self.quiet = now, 0

    # ---- his hands

    def press(self, key):
        if key == "space":
            self.space()

    def click(self, x, y, thing):
        self.space()

    def space(self):
        """A flip at the wall. Anywhere else there's nothing to push off from."""
        if self.mode == "dry":
            self.jump_in()
        elif self.fly_out and self.mode == "whirl":
            self.mode = "out"
        elif self.mode in ("laps", "whirl") and self.flipped != self.wall():
            left = self.to_wall() / max(self.v, 60)
            if self.late > 0:                           # he was only a moment too late
                perfect, self.late, self.stun = self.late > self.late_enough() - 0.09, 0, 0
                self.off_the_wall(perfect)
            elif self.stun > 0 or self.under:
                pass
            elif left < self.early_enough():
                self.flipped, self.perfect = self.wall(), left < 0.14
            else:
                self.spin, self.stun = 0.7, 0.7
                self.sound("whoosh")
                self.walls_done = min(self.walls_done, 2)
                self.float("Too early!", (self.thor.x, self.thor.y - 56), "bad")
                if self.to_wall() > 170 and self.mode == "laps" and self.turns > 2:
                    self.lose(1, "Turn only at the wall!")      # a flip in the middle of the pool, and the one behind him has to let go

    def jump_in(self):
        if self.mode != "dry":
            return
        self.mode = "jumps"
        t = self.thor
        t.picture, t.joint = "cat-ball", "middle"
        self.sound("tap")

        def flies():
            k = 0
            while k < 1:
                k = min(1, k + self.dt / 0.55)
                t.x, t.y, t.angle = 24 + 66 * k, 236 + 34 * k - 260 * k * (1 - k), 200 * k
                yield
            t.angle, t.joint = 0, None
            self.splash(92, 278, 1.1)
            self.shake(3)
            self.mode = "laps"
        self.run(flies())

    def wall(self):
        """The number of the wall he's swimming to."""
        return int(self.s // LONG)

    def early_enough(self):
        """That many seconds before the wall he can turn. The first round through the pool is easier, and so is every one after a lost game."""
        return 0.42 if self.mode == "whirl" or self.circle == 0 or self.lost_rounds else 0.32

    def late_enough(self):
        return GRACE + (0.12 if self.circle == 0 or self.lost_rounds else 0)

    def to_wall(self):
        return LONG - self.s % LONG

    def ahead(self, f):
        """How far somebody is in front of him, and below 0 they're behind him."""
        far = (f.s - self.s) % ROUND
        return far - ROUND if far > ROUND / 2 else far

    def wants(self):
        """How far out he wants to be, from the arrows or from the mouse."""
        up, down = self.held("up"), self.held("down")
        right = self.s % ROUND < LONG
        if up or down:
            self.mouse_used = False
            away = up if right else down
            return (2 if away else -0.35), away, not away
        if self.mouse_moved:
            self.mouse_used = True
        if self.mouse_used and self.mouse:
            y = self.mouse[1] + 12
            out = clamp((NEAR - y if right else y - FAR) / STEP, -0.35, 2)
            return (0 if out < 0.4 else out), out > 0.4, out < 0.3
        return 0, False, False

    # ---- every step

    def update(self, dt):
        self.small_talk()
        for i, net in enumerate(self.net):
            net.x -= 9 * dt
            if net.x < -330:
                net.x += 1280
        t = self.thor
        if self.mode in ("laps", "whirl"):
            self.swim(dt)
        if self.mode != "dry" and self.mode != "out":
            self.traffic(dt)
        self.fly_in(dt)
        if self.mode in ("laps", "whirl"):
            self.snake(dt)
            self.finds_them(dt)
        self.turn_water(dt)
        if self.real:
            self.hints(dt)

    def swim(self, dt):
        t, whirl = self.thor, self.mode == "whirl"
        right = self.s % ROUND < LONG
        want, away, home = self.wants()
        if self.late > 0:
            self.late -= dt
            if self.late <= 0:
                self.hits_the_wall(whirl)
        fast = 275 if self.fins > 0 else min(235, 150 + 5 * len(self.line))
        if whirl:
            fast = 225 + (115 * clamp((self.turns - self.began) / 10, 0, 1) if self.circle == 2 else 15 * self.circle)
        if self.stun > 0:
            self.stun -= dt
            fast = 14 if self.spin <= 0 else 40
        self.spin = max(0, self.spin - dt)
        if self.under:                                  # as long as he holds it, and at the end of the red floats he's up again
            fast = 345 if self.perfect else 300
            self.under += fast * dt
            if self.under > FLOATS or (self.under > 46 and not (self.held("space") or self.mouse_down)):
                self.come_up()
            want = 0
        if whirl:                                       # the water pulls him in, and only the outside is safe
            hole = clamp((min(self.s % LONG, self.to_wall()) - 70) / 90, 0, 1)      # at the walls it lets go of him, there he has to turn
            self.lean += ((-150 if home else self.pull * hole) - self.lean) * min(1, dt * 9)
            self.out = max(0, self.out + self.lean / STEP * dt)
            if self.out > 1.05 and self.stun <= 0:
                self.sucked_in()
        else:
            if want > 1 and not self.mouse_used and not self.pair_there(right):
                want = 1                                # all the way over only when somebody's in the middle too
            side = clamp((want - self.out) * 420, -150, 150)
            if want < self.out and self.taken(right):
                side = 0                                # there's still somebody next to him
            self.lean += (side - self.lean) * min(1, dt * 14)
            self.out = clamp(self.out + self.lean / STEP * dt, 0, 2)
            self.tired = max(0, self.tired + (dt if self.out > 0.45 else -3 * dt))
            if self.tired > 1.1 and not self.under:     # out there the waves of both sides come together
                fast *= 0.8
                if int(self.time * 5) != int((self.time - dt) * 5):
                    self.burst("drops", (t.x + (24 if right else -24), t.y - 22), 2)
        if not self.under and self.stun <= 0 and not whirl:
            fast = self.look_out(fast, right)
        self.v += (fast - self.v) * min(1, dt * (14 if fast < self.v else 6))
        was = self.wall()
        a = int(self.s // 4)
        self.s += self.v * dt
        for i in range(a + 1, int(self.s // 4) + 1):
            self.way[i % 320] = self.out + (10 if self.under else 0)
        if self.wall() > was:
            self.turns += 1
            if self.flipped == was:
                self.off_the_wall(self.perfect)
            else:
                self.stun, self.late, self.under, self.v = 0.65 if whirl else 1, self.late_enough(), 0, 10
        self.draw_him(dt)

    def hits_the_wall(self, whirl):
        """Nobody pressed, not even a moment too late."""
        self.walls_done = min(self.walls_done, 2)
        self.float("Too late!", (clamp(self.thor.x, 60, 580), self.thor.y - 56), "bad")
        if not whirl and self.turns > 2 and self.fins <= 0:     # the first two walls cost nothing
            self.lose(1, "Too late at the wall!")
        self.sound("knock")
        self.burst("stars", (self.thor.x, self.thor.y - 30), 5)

    def off_the_wall(self, perfect):
        self.under, self.v, self.perfect = 1, 345 if perfect else 300, perfect
        self.walls_done += 1
        x = RIGHT + 24 if self.s % ROUND > LONG else LEFT - 24
        self.sound("splash")
        self.burst("drops", (x, 236), 8)
        if perfect:
            self.sound("mark")
            self.float("Perfect!", (clamp(x, 44, 596), 196), "good")

    def come_up(self):
        self.under = 0
        self.sound("plop")
        for f in self.free:
            if abs(self.ahead(f)) < 32 and f.out < 0.5:
                f.say(random.choice(SORRY), 1)
                self.stun = 0.45
                self.sound("knock")
                f.hop(8)
                return

    def taken(self, right):
        """True when there's somebody next to him on his own side."""
        for f in self.free:
            if f.right == right and abs(f.x - self.thor.x) < 42 and f.out < self.out - 0.25 and self.out - f.out < 1.35:
                return True
        return False

    def pair_there(self, right):
        for f in self.free:
            if f.right == right and f.out > 0.6 and -48 < self.ahead(f) < 84:
                return True
        return False

    def look_out(self, fast, right):
        """Behind somebody he's as slow as they are, and whoever comes toward him bumps into him."""
        x, y, _ = place(self.s, self.out)
        if self.fins > 0:                               # with fins he makes such a wave that they all make room
            for f in self.free:
                front = (f.x - x) * (1 if right else -1)
                if 0 < front < 92 and abs(f.y - y) < 24 and f.shy <= 0:
                    f.shy, f.row, f.slow = 0.8, 0, None
                    f.hop(8)
                    if self.time > self.quiet:
                        f.say(random.choice(WHOA), 1)
                        self.quiet = self.time + 0.7
            return fast
        for f in self.free:
            dx, dy = f.x - x, f.y - y
            if abs(dx) < 54 and abs(dy) < 13:
                front = dx if right else -dx
                if f.right == right:
                    if 0 < front < 52:
                        fast = min(fast, max(20, f.now))
                elif front > 0 and abs(self.ahead(f)) > 150 and self.time > self.safe:    # right at the wall they've only turned around already
                    self.bump(f)
                    return 10
        return fast

    def bump(self, f):
        """Both of them go under for a moment, and the ones at the end let go."""
        self.stun, self.v = 0.85, 0
        self.sound("knock")
        self.sound("splash")
        self.shake(4)
        self.streak = 0
        self.thor.hop(12)
        f.hop(12)
        if self.time > self.quiet:
            f.say(random.choice(SORRY), 1.2)
        self.burst("drops", ((f.x + self.thor.x) / 2, f.y - 20), 12)
        if f in self.free:
            f.slow = None
            if not f.pal:                               # those two stay side by side, or they'd lie on top of each other
                f.row = 0
        self.passes_done = min(self.passes_done, 2)
        self.lose(1 if self.easy or self.lost_rounds else 1 + self.circle, "You bumped somebody!")
        self.safe = self.time + 1.6

    def lose(self, many, why):
        """The last ones let go, and the line on top says what it was and how many it cost."""
        many = min(many, len(self.line))
        self.call(why + (" %d swam away." % many if many else ""), None, 2.4)
        if many:
            last = self.line[-1]
            self.float("-%d" % many, (clamp(last.x, 40, 600), last.y - 40), "bad")
        for f in self.line[-many:]:
            f.teal, f.behind, f.row, f.s, f.dizzy = False, None, 0, f.s % ROUND, 0.6
            f.was = self.ahead(f)
            f.pop(0.8)
            self.free.append(f)
        if self.line:
            self.sound("splash")
        self.line = self.line[:len(self.line) - many]
        self.line_up()

    def sucked_in(self):
        """The middle got him, and he spins like a leaf."""
        self.stun, self.spin, self.lean = 0.7, 0.7, 0
        self.sound("whoosh")
        self.shake(4)
        self.lost += 1
        self.call("Too close to the middle!", None, 1.6)
        self.out = 1
        if self.circle == 2:
            for f in self.line[-2:]:
                self.flies_off(f)
            if len(self.line) > 8:
                self.line = self.line[:-2]

        def back():
            yield 0.35
            while self.out > 0.05 and self.mode == "whirl" and self.stun > 0:
                self.out = max(0, self.out - 3 * self.dt)
                yield
        self.run(back())

    def flies_off(self, f):
        if len(self.line) <= 8:
            return
        f.picture, f.layer = "air-%s-teal" % f.who, "air"
        self.splash(f.x, f.y - 8, 0.8)

        def flies():
            x, y, k = f.x, f.y, 0
            while k < 1:
                k += self.dt / 0.9
                f.x, f.y, f.angle = x + (random_side(x) - x) * k, y - 90 * k - 200 * k * (1 - k), 700 * k
                yield
            f.remove()
        self.run(flies())

    # ---- everybody else

    def line_up(self):
        self.free.sort(key=lambda f: f.s)

    def traffic(self, dt):
        """Nobody swims into somebody else, so behind a slow one it gets full."""
        free, many = self.free, len(self.free)
        ease = 0.7 if self.mode == "laps" and (self.time - self.joined > 9 or self.time - self.since > 24) else 1 - 0.07 * min(3, self.lost_rounds)
        for i, f in enumerate(free):
            go = f.go(dt, ease)
            front = free[(i + 1) % many] if many > 1 else None
            if many > 2 and abs(front.out - f.out) >= 0.6:
                front = free[(i + 2) % many]            # that one is out in the middle, so the next one counts
            if front and front is not f.pal and f.stroke != "fast":
                room = (front.s - f.s) % ROUND
                if room < 58 and abs(front.out - f.out) < 0.6:
                    if room < 40 and f.row == 0 and front.row == 0 and f.dizzy <= 0:
                        go = min(go, front.now * 0.5)   # so nobody lies on top of somebody else
                    if go > front.now:
                        go = front.now
                        f.stuck += dt
                    if f.stuck > (3 if self.circle == 0 else 1.6) and f.row == 0 and not f.pal and f.dizzy <= 0 and not self.easy and not [g for g in free if (g.row == 1 or g.slow) and not g.pal]:      # only one of them at a time
                        f.stuck, f.slow = -2, front
                        f.say("Excuse me!", 1)
                        self.after(0.4, self.swings_out, f)
                if f.pal:
                    go = min(go, f.pal.now + (8 if f.row == 0 else 0)) if f.pal.now else go
            if f.slow and (f.slow not in free or 44 < (f.s - f.slow.s) % ROUND < ROUND / 2):
                f.row, f.slow = 0, None
            want = f.row
            if f.stroke == "fast":
                want = 1
            elif f.stroke == "back" and f.dizzy <= 0:   # they can't see where they're going
                want = 1 if f.row else 0.3 + 0.34 * math.sin(f.beat * 1.3 + f.pace)
            if f.shy > 0:
                f.shy -= dt
                want = -0.4
            f.out += clamp(want - f.out, -2.6 * dt, 2.6 * dt)
            f.now = go
            f.s = (f.s + go * dt) % ROUND
            x, y, right = place(f.s, f.out)
            f.draw(x, y, right, go)
            far = self.ahead(f)
            if f.was >= -34 > far > -200 and self.mode == "laps":
                self.passed(f)
            f.was = far
            if f.stroke == "breast" and f.beat % 1.4 < dt and self.mode == "laps" and not self.under and self.fins <= 0 and 4 < far < 42 and 0.3 < abs(self.out - f.out) < 1.4:
                self.kicked(f)
        if int(self.time * 4) != int((self.time - dt) * 4):
            self.line_up()

    def swings_out(self, f):
        """Out to the middle, but only when nobody's coming."""
        comes = f.right != (self.s % ROUND < LONG) and self.out > 0.3 and abs(f.x - self.thor.x) < 230
        if f in self.free and f.slow and self.mode == "laps" and not comes:
            f.row = 1
        else:
            f.slow = None

    def kicked(self, f):
        """Legs like a frog, and if you're next to them you get a foot."""
        self.lean, self.stun, self.spin = 90, 0.4, 0.4
        self.sound("knock")
        f.say("Oops, my foot!", 1)
        self.burst("drops", (self.thor.x, self.thor.y - 20), 8)

    def passed(self, f):
        """He's past them, so they swim behind him now."""
        self.after(0, self.free_no_more, f)

    def free_no_more(self, f):
        if f in self.free:
            self.free.remove(f)
            self.joins(f)

    def joins(self, f, by_him=True):
        if f.pal:
            f.pal.pal = None
            f.pal = None
        f.teal, f.stroke, f.slow, f.dizzy = True, "crawl", None, 0
        f.behind = max(20, (self.s - f.s) % ROUND)
        self.line.append(f)
        self.joined = self.time
        n = len(self.line)
        self.sound("pop")
        f.pop(1.35)
        if by_him:
            self.passes_done += 1
            self.float(str(n), (f.x, f.y - 40), "good")
            self.burst("stars", (f.x, f.y - 26), 5)
            if n == self.need:
                self.freeze(0.08)

    joined = began = safe = since = quiet = 0

    def snake(self, dt):
        """Everybody behind him takes the way he took, under water too."""
        many = len(self.line)
        whirl = self.mode == "whirl"
        gap = ROUND / (many + 1) if whirl else min(GAP, ROUND / (many + 1))
        self.tail += clamp((26 if self.fins > 0 and not whirl and many < 16 else 0) - self.tail, -40 * dt, 60 * dt)      # fins need room behind him
        for i, f in enumerate(self.line):
            f.beat += dt
            want = gap * (i + 1) + self.tail
            if f.behind < want - 1:
                f.behind = min(want, f.behind + max(30, self.v - 40) * dt)
            elif f.behind > want + 1:
                f.behind = max(want, f.behind - 90 * dt)
            at = self.s - f.behind
            way = self.way[int(at // 4) % 320]
            deep = way >= 10 and abs(f.behind - want) < 30
            out = way - 10 if way >= 10 else way
            if abs(f.behind - want) > 30 or f.behind > 150 and abs(f.x - self.thor.x) < 130:    # nobody in his own line bumps into him
                out = 0
            f.out += clamp(out - f.out, -6 * dt, 6 * dt)
            f.s, f.now = at, self.v
            x, y, right = place(at, f.out)
            f.draw(x, y, right, self.v, deep)

    def fly_in(self, dt):
        """Whoever jumps in from the deck rolls up in the air."""
        for f in list(self.jumpers):
            f.air += dt / 0.6
            k = clamp(f.air, 0, 1)
            if k <= 0:
                continue
            f.s = (f.s + 40 * dt) % ROUND
            x, y, right = place(f.s, 0)
            f.x, f.y, f.z, f.flip = x, 176 + (y - 176) * k, 90 * k * (1 - k) * 2 + 10 * (1 - k), not right
            f.picture = "air-" + f.who
            f.angle = (80 * k - 30) * (1 if right else -1)          # head first into the water
            if k >= 1:
                self.jumpers.remove(f)
                f.z = f.angle = 0
                f.was = self.ahead(f)
                self.free.append(f)
                self.line_up()
                self.splash(f.x, f.y - 6, 0.55)

    def turn_water(self, dt):
        """The whole pool goes around."""
        whirl = self.mode == "whirl"
        full = (0.55, 0.75, 1)[self.circle] if whirl else 0
        self.swirl.alpha += clamp(full - self.swirl.alpha, -1.2 * dt, 0.9 * dt)
        self.spins = getattr(self, "spins", 0) + dt * (6 + 10 * clamp(self.v / 340, 0, 1))
        if self.swirl.alpha > 0.01:
            self.swirl.picture = "swirl%d" % (int(self.spins) % 12)
        for toy in list(self.toys):
            toy.t += dt
            if whirl or toy.t < 6:
                toy.at += dt * self.v / 210 * (1.3 - toy.far)
            x, y = 310 - 260 * toy.far * math.cos(toy.at), 240 + 38 * toy.far * math.sin(toy.at)
            k = min(1, toy.t / 0.8)
            toy.x += (x - toy.x) * k
            toy.y += (y - toy.y) * k
            toy.angle = 14 * math.sin(toy.t * 4)

    def draw_him(self, dt):
        t = self.thor
        x, y, right = place(self.s, self.out)
        t.x, t.y, t.flip, t.joint, t.angle, t.layer, t.alpha = x, y + 2, not right, None, 0, None, 1
        turn = min(self.s % LONG, LONG - self.s % LONG)
        t.z = 1.5 * math.sin(self.time * 6)
        if self.spin > 0 or (turn < 16 and self.flipped is not None and self.stun <= 0):
            t.picture, t.joint = "cat-ball", "middle"
            t.y -= 24
            t.angle = (720 * self.spin / 0.7) if self.spin > 0 else (180 + (16 - turn if self.s % LONG > LONG / 2 else 16 + turn) * 5.6) * (1 if right else -1)
        elif self.under:
            t.picture = "cat-under%d" % (1 + int(self.time * 7) % 2)
            t.layer = "floor"
        elif not self.dressed:
            t.picture = "cat-paddle%d" % (1 + int(self.time * 5) % 2)
        else:
            k = int(self.time * (4 + self.v / 50)) % 9
            t.picture = "cat-breath" if k == 7 else "cat-crawl%d" % (1 + k % 3)
            t.angle = clamp(self.lean * 0.06, -10, 10) * -1
        now = self.to_wall() / max(60, self.v)
        for mark, side in zip(self.marks, (True, False)):
            mark.alpha = 1 if side == right and now < self.early_enough() and self.flipped != self.wall() else 0.3

    def demo(self):
        """He's on his way to the left already, past two people and down at the wall under a third."""
        self.dressed, self.mode, self.s = True, "laps", LONG + 150
        self.free = [Swimmer(who, LONG + at, "crawl", 62) for who, at in (("a", 215), ("c", 300), ("d", ROUND - LONG + 40), ("b", ROUND - LONG + 190))]
        for f in self.free:
            f.was = self.ahead(f)
        yield 0.2
        yield self.hold("down", 1.7)
        yield self.until(lambda: self.to_wall() < 30, 3)
        yield self.hold("space", 0.7)
        yield 0.4
        yield self.hold("up", 0.8)
        yield 0.8


def chance_of(odds):
    return random.random() < odds


def random_side(x):
    return x + random.choice((-150, 150))
