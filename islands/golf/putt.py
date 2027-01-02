"""Golf, year 4: the second day at state. Three holes are left, and you're the ball."""
import math
import random

from hills import CALM, EYE, FAST, FEW, FLAT, HILL, HOLES, LEAN, LOOP, MOST, ROLLS, ROWS, SIZES, SLOW, STEPS, STOP, TEE, TOP, WAYS, down, hill, soft, way
import minigame
from minigame import Actor, Box, Game, KeyPlate, Line, Words, chance, clamp, people, pictures
from sheets4 import SHEETS

HALF = {}                                               # where the middle of a row of the light way is in its picture
RUNS = people("boy-hoodie girl-curls boy-knit-hat girl-braids boy-letterman girl-red-braids boy-gray-jersey girl-goggles boy-green-hoodie girl-headscarf boy-red-hair girl-blond-curls")
KINDS = {}                                              # which sizes there are of everything: {"lamp": (1, 17)}
for _file, _wide, _tall, _names, _whole in SHEETS:
    pictures(_file, _wide, _tall, _names, whole=_whole)
    if _file[:8] == "day2_way":
        HALF[_file[9:-4]] = _wide / 2
    for _one in _names.split():
        _kind, _k = _one[:_one.rfind("_")], int(_one[_one.rfind("_") + 1:])
        KINDS[_kind] = (min(_k, KINDS[_kind][0]), max(_k, KINDS[_kind][1])) if _kind in KINDS else (_k, _k)
GROUND = ["ground_%d" % _k for _k in range(STEPS)]
NAMED = {_kind: ["%s_%d" % (_kind, _k) for _k in range(20)] for _kind in KINDS if _kind[:4] != "way_"}
ROAD = {_tag: [["way_%s_%d_%d" % (_tag, _i, _k) for _k in range(STEPS)] for _i in range(len(ROWS))] for _tag in ("w", "s")}

AWAY = [EYE / (_row + _high / 2) for _row, _high in ROWS]        # how far away every row of the light way is
SEES = 8.2                                              # nothing farther away than that gets drawn, the giants close it off
WALL, GAP, GIANTS = 392, 0.98, 7                        # how far to the side they stand, how close together, and how many on each side at once
LEFT, RIGHT = (0, 2, 3, 1, 4, 5, 1), (5, 1, 4, 3, 2, 0, 3)   # who stands where, and never two of the same coat next to each other
AROUND = {16: ((3, 38, 80), (0, 196, 74), (1, 436, 72), (4, 606, 84)),                          # who looks into which hole, and where they stand
          17: ((5, 44, 82), (1, 190, 74), (0, 440, 72), (3, 604, 82)),
          18: ((1, -6, 86), (4, 52, 78), (2, 192, 74), (5, 438, 72), (0, 584, 78), (3, 656, 88))}
LAMPS, BETWEEN = 3, 2.4                                 # lanterns on each side at once, and how far apart they are
NUMBERS = "ten nine eight seven six five four three two one".split()
PACE = {16: 0.85, 17: 1.1, 18: 1.15}                    # the first hole goes slower than the others
BEND, MORE = 1.1, 0.17                                  # how much the light way bends, and how much more on hole 17 as long as nobody lost a round
AWAY_LESS, LET_GO = 0.2, 2.5                            # how much less a key does that takes you away from it, and how soon it calms down when he lets go
CLOSE, LEARNS = 12, 20                                  # a bit beside the light grass still counts, and up to here on the first hole nobody lies still
BEAT = 1.05                                             # that long is one of the ten seconds on the edge


# where the kit has the seven things that change on something flat
PLACES = [minigame._FIELDS.index(f) for f in ("picture", "x", "y", "angle", "scale", "alpha", "shines")]


class Flat(Actor):
    """Something that is only ever where draws() puts it. Nothing else has to be done for it, and there are a lot of these."""

    told = None

    def _step(self, dt):
        pass


class Far(Flat):
    """Something on the green, far away or close. It comes in 20 sizes, so its pixels never get big."""

    def __init__(self, kind, side, far, up=0, own=0, **more):
        Actor.__init__(self, NAMED[kind][KINDS[kind][1]], -200, 400, joint="bottom", shadow=False, **more)
        self.side, self.far, self.up, self.own, self.seen, self.spread = side, far, up, own, 1, 0
        self.turns_into(kind)

    def turns_into(self, kind):
        self.kind, self.names, self.k = kind, NAMED[kind], -1
        self.first, self.last = KINDS[kind]

class Putt(Game):
    title = "The Second Day"
    how = "You're the golf ball. Lean left and right and stay on the light grass. On the dark grass you stop, and that costs an extra hit."
    controls = [("left right", "lean to that side"), ("mouse", "or move it to that side")]
    arrows_by = "mouse"
    scene = "day2_green"
    clock = None
    goals = ("Do it in 9 hits", "Do it in 5 hits", "Do it in 3 hits")
    darkness = 0.12
    moves = []
    sounds_like = "field"

    # ---- getting ready

    def start(self):
        self.lost = min(3, self.lost_rounds)
        self.hole, self.z, self.x, self.v, self.sideways = HOLES[0], 0.0, 0.0, 0.0, 0.0
        self.hits = self.mine = 0                       # all of them, and the ones on this hole
        self.high = self.lifts = 0.0                    # how high it flies
        self.lean = self.tilt = self.dip = self.view = 0.0
        self.cos, self.sin = 1.0, 0.0
        self.by, self.rolling, self.dug, self.turned, self.wider = "keys", False, 0, 0.0, 0
        self.part, self.things, self.told, self.on, self.free = "ride", [], None, True, False
        self.level_y = FLAT
        self.sky = Flat("day2_dusk", 320, 0, joint=(372, 236 - 400), layer="floor", shadow=False)
        self.green = Flat("ground_0", 320, 0, joint=(372, -200), layer="floor", shadow=False)
        self.road = [Flat(ROAD["w"][i][0], 320, 0, layer="floor", shadow=False) for i in range(len(ROWS))]
        self.giants = [Far("g%d" % who, side * WALL, 0, flip=side > 0) for side, row in ((-1, LEFT), (1, RIGHT)) for who in row]
        self.lamps = [Far("lamp", s * 322, 0) for s in (-1, 1) for i in range(LAMPS)]
        self.shade = Flat("day2_shadow", 320, 250, joint="middle", shadow=False, layer="floor")
        self.ball = Actor("ball_0", 320, 248, joint="bottom", shadow=False, shines=54)
        self.front = Flat("day2_front", 320, 382, joint=(380, 136), layer="air", shadow=False)
        self.corners = Flat("day2_corners", 320, 342, layer="air", shadow=False)
        self.night = Box(320, 460, 760, 540, "#09070e", layer="air", alpha=0)
        self.club = Actor("day2_club", 346, -180, joint=(84, 0), layer="air", shadow=False, angle=-52)
        self.bug = Flat("day2_bug", 320, 180, joint="bottom", shadow=False, alpha=0, layer="air")
        self.bug.off, self.bug.away = 0, 1
        self.keys = [KeyPlate(None, "", self.ball, -88, 40), KeyPlate(None, "", self.ball, 88, 40)]
        self.bright, self.since = 0, 0.0                # which way the bright key points, and for how long already
        self.here = Words("Leaf", 320, 100, size=2, color="#ffe9b8", plate=True, layer="air", alpha=0)
        self.flown, self.heart, self.phone, self.pressed = 0, 0, None, 0
        self.sets(self.hole)
        self.draws(0)

    def sets(self, hole):
        """Everything that lies and stands on this hole. After a lost round the light way bends less."""
        bend = BEND - 0.13 * self.lost + (MORE if hole["name"] == 17 and not self.lost else 0)
        a, one, b, two, turned = hole["way"]
        gentle = dict(hole, way=(a * bend, one, b * bend, two, turned))
        gentle["dents"] = [(z, side + way(gentle, z) - way(hole, z)) for z, side in hole["dents"]]
        hole = gentle
        self.part = "ride"
        for one in (self.ball, self.shade, self.front, self.corners):
            one.alpha = 1
        for one in self.things:
            one.remove()
        self.hole, self.z, self.x, self.v, self.sideways, self.mine, self.view, self.lean, self.high, self.wider = hole, 0.0, 0.0, 0.0, 0.0, 0, 0.0, 0.0, 0.0, 0
        self.pace = PACE[hole["name"]] * (1 - 0.07 * self.lost)
        self.sky.picture = {16: "day2_dusk", 17: "day2_blue", 18: "day2_night"}[hole["name"]]
        self.darkness = {16: 0.08, 17: 0.24, 18: 0.32}[hole["name"]]
        tag = "w" if hole["name"] == 16 else "s"
        self.wide, self.pics = WAYS[hole["name"]], ROAD[tag]
        self.curve = [way(hole, i / 4 - 4) for i in range(4 * (hole["long"] + 26))]     # looking it up is faster
        for i, one in enumerate(self.road):
            one.joint = (HALF[tag + ("_far" if i < FEW else "_near")], -60)
        for i, one in enumerate(self.giants):
            one.far = -0.1 + (i % GIANTS) * GAP + (0.45 if i < GIANTS else 0)
            one.side = (WALL + random.randint(-14, 30)) * (-1 if i < GIANTS else 1)
            one.hop, one.breath, one.aside = 0, random.random() * 6, 0
        for i, one in enumerate(self.lamps):
            one.far = 0.5 + (i % LAMPS) * BETWEEN + (1.2 if i < LAMPS else 0)
        self.things, self.dents, self.leaves, self.jets, self.frog = [], [], [], [], None
        self.ahead = [(z, "dent", side, 0, 0) for z, side in hole["dents"]] + [(z, "leaf", way(hole, z), 0, 0) for z in hole["leaves"]]
        self.ahead += [(z, "jet", 0, turn, begins) for z, turn, begins in hole["jets"]] + [(hole["long"] + 0.12, "hole", 0, 0, 0), (hole["long"] + 0.2, "pole", 34, 0, 0)]
        if hole["frog"]:
            self.ahead.append((hole["frog"], "frog", way(hole, hole["frog"]), 0, 0))
        self.ahead.sort(key=lambda one: one[0])

    def arrives(self):
        """Makes what's close enough to see, and takes away what's behind us, so there are never many things at once."""
        while self.ahead and self.ahead[0][0] - self.z < SEES:
            z, kind, side, turn, begins = self.ahead.pop(0)
            if z < self.z - 0.3:
                continue
            one = Far(kind, side, z, layer="floor" if kind in ("dent", "leaf", "hole") else None)
            self.things.append(one)
            if kind == "frog":
                self.frog = one
            elif kind == "jet":
                one.turn_time, one.begins = turn, begins
                self.jets.append(one)
            elif kind == "dent":
                self.dents.append(one)
            elif kind == "leaf":
                self.leaves.append(one)
        for one in [thing for thing in self.things if thing.far - self.z < -0.4]:
            one.remove()
            for some in (self.things, self.jets, self.dents, self.leaves):
                if one in some:
                    some.remove(one)

    # ---- the story

    def play(self):
        for hole in HOLES:
            if hole is not HOLES[0]:
                self.sets(hole)
                self.fades(0, 0.4)
            self.tells(self.now())
            yield 0.5
            yield from self.hit()
            yield self.until(lambda: self.z >= hole["long"] - 0.35 and not self.free)
            self.rolling = False
            if hole["name"] == 18:
                yield from self.on_the_edge()
            elif abs(self.x) > 130 + 12 * self.lost:
                yield from self.past_it()
            yield from self.drops_in()
        yield from self.looks_up()

    def tells(self, what=None):
        """The one thing to do now, and how many hits it took so far."""
        if what:
            self.what = what
        elif not getattr(self, "what", None):
            self.what = "Stay on the light grass"
        line = self.what, "Hole %d, %d hit%s so far" % (self.hole["name"], self.hits, "" if self.hits == 1 else "s")
        if line != self.told:
            self.told = line
            self.call(*line)
        # every hole that's left takes one more hit at least
        least = self.hits + HOLES[-1]["name"] - self.hole["name"]
        self.out_of_reach(*[n + 1 for n, most in enumerate((9, 5, 3)) if least > most])

    def hit(self):
        """TOCK. The club comes in from the right and goes on to the left."""
        club = self.club
        club.x, club.y = self.ball.x + 26, self.ball.y - 395
        club.angle, club.alpha = -52, 1
        self.sound("whoosh")
        yield club.turn(2, 0.2)
        self.hits, self.mine = self.hits + 1, self.mine + 1
        self.sound("golf")
        self.sound("tap")
        self.tells()
        self.freeze(0.06)
        self.shake(5, 0.2)
        self.burst("dust", (self.ball.x, self.ball.y - 6), 10)
        for one in self.giants:
            one.hop = 0.5
        self.v, self.sideways, self.wider, self.rolling = TEE * self.pace, 0.0, 10, True
        self.run(self.follows_through())

    def follows_through(self):
        yield self.club.turn(-0.1, 0.02)
        yield self.club.turn(74, 0.24)
        self.club.alpha = 0

    def again(self, why):
        """It lies still, so one more hit."""
        self.rolling = False
        self.run(self._again(why))

    def _again(self, why):
        if why == "dent":
            self.sound("rock")
            self.shake(3, 0.2)
        yield 0.35
        self.tells_why("In a dirt hole! One extra hit" if why == "dent" else "Dark grass! One extra hit")
        to = clamp(self.x, -150, 150) * 0.6 + way(self.hole, self.z) * 0.4
        if why == "dent":
            to = way(self.hole, self.z)
        while abs(self.x - to) > 3:
            self.x += (to - self.x) * min(1, self.dt * 9)
            yield
        self.dug = 0
        yield from self.hit()

    def tells_why(self, text):
        """Why there's one more hit, on a dark sign so you can read it over everything."""
        sign = Words(text, 320, 78, size=2, color="#ffb48a", plate=True, layer="air")
        sign.pop(1.2)
        self.after(1.9, sign.remove)

    def fades(self, to, seconds):
        self.run(self._fades(to, seconds))

    def _fades(self, to, seconds):
        start, t = self.night.alpha, 0
        while t < seconds:
            t += self.dt
            self.night.alpha = start + (to - start) * min(1, t / seconds)
            yield

    # ---- rolling

    def leaning(self):
        """How far he leans, -1 to 1. The arrows, or the side of the ball the mouse is on."""
        if self.arrows[0]:
            self.by = "keys"
        elif self.mouse_moved:
            self.by = "mouse"
        if self.by == "mouse" and self.mouse:
            return clamp((self.mouse[0] - (self.ball.x if self.part == "ride" else 320)) / 70, -1, 1)
        return self.arrows[0]

    def rolls(self, dt):
        hole, last = self.hole, self.hole["name"] == 18
        left = hole["long"] - self.z
        calm = last and left < 22                       # the last few steps to the last hole
        middle, wide = way(hole, self.z), self.wide + CLOSE + 8 * self.lost + (16 if self.wider > 0 else 0)
        self.on = abs(self.x - middle) < wide or self.high > 0
        falls = hill(hole, self.z)
        self.pressed = 0.5 if self.arrows[0] else self.pressed - dt
        calms = CALM + (LET_GO if self.by == "keys" and not self.arrows[0] and self.pressed > 0 else 0)      # whoever lets go wants to go straight
        off = self.x - middle
        helps = 1 if self.lean * off <= 0 else 1 - (AWAY_LESS + 0.1 * self.lost) * min(1, abs(off) / wide)      # the wrong key takes you less far than the right one
        self.sideways += (LEAN * helps * self.lean + HILL * (1 - 0.2 * self.lost) * falls - calms * self.sideways) * dt
        self.x += self.sideways * dt
        steep, top = down(hole, self.z), (TOP + 2.2 * down(hole, self.z)) * self.pace
        if self.high > 0 or self.lifts > 0:
            self.lifts -= 620 * dt
            self.high += self.lifts * dt
            if self.high <= 0:
                self.high = self.lifts = 0
                self.lands()
        elif calm:
            self.v += (max(0.34, 0.34 + 2.3 * (left / 22) ** 0.85) - self.v) * min(1, 2.4 * dt)
        elif self.on:
            self.v = min(max(self.v, top), self.v + ((top - self.v) * FAST + 1.4 * steep) * dt)
        else:
            self.v += (-SLOW + 0.9 * steep) * dt
        if left < 7:
            self.v = max(self.v, 1.4 if not calm else 0.34)
        if hole["name"] == 16 and self.z < LEARNS:
            self.v = max(self.v, 2.2)
        if self.mine >= MOST and not calm:
            self.v = max(self.v, ROLLS)
        self.z += self.v * dt
        self.wider -= self.v * dt
        self.tells(self.now())
        self.downhill(dt)
        if calm:
            self.quiet(dt)
        for one in self.dents:
            if one.seen == 1 and self.z >= one.far:
                one.seen = 0.999
                if abs(self.x - one.side) < 48 - 5 * self.lost and not self.high and self.mine < MOST:
                    self.dug = 9
                    return self.again("dent")
        for one in self.leaves:
            if one.seen == 1 and self.z >= one.far:
                one.seen = 0.999
                if abs(self.x - one.side) < 100:
                    self.high, self.lifts = 1, 280
                    self.v = max(self.v, TOP * self.pace)
                    self.sound("whoosh")
                    self.sound("leaves")
        for one in self.jets:
            if abs(self.z - one.far) < 0.45 and abs(one.side - self.x) < 62:
                self.sideways += (1 if self.x > one.side else -1) * 1000 * dt
                self.v -= 1.2 * dt
                if one.seen == 1:
                    one.seen = 0.999
                    self.sound("splash")
                    self.burst("drops", (self.ball.x, self.ball.y - 30), 12)
        if self.frog and self.frog.seen == 1 and self.frog.far - self.z < 1.1:
            self.frog.seen = 0.999
            self.rolling = False
            return self.run(self.gulp())
        if abs(self.x) > 262 and self.x * self.sideways > 0 and not self.high:
            self.bumps()
        if self.v < STOP and not calm and left > 7 and not self.high:
            self.again("slow")

    def bumps(self):
        """Right into somebody's shoe. Whoever stands there hops on one foot."""
        hard = abs(self.sideways)
        self.x, self.sideways = clamp(self.x, -264, 264), -0.55 * self.sideways
        if hard < 50:
            return
        self.v *= 0.8
        self.sound("kick")
        self.shake(4, 0.2)
        self.burst("dust", (self.ball.x + (30 if self.x > 0 else -30), self.ball.y - 26), 7)
        for i, one in enumerate(self.giants):
            if (i >= GIANTS) == (self.x > 0) and one.far - self.z < 2.5:
                one.hop = 1
        if chance(0.5):
            self.somebody(random.choice(["Ow!", "My toe!", "Hey!"]), self.x > 0)

    def somebody(self, text, right, seconds=1.3):
        """Somebody up there says something."""
        one = Actor(None, 500 if right else 140, 150, shadow=False)
        one.say(text, seconds)
        self.after(seconds + 0.2, one.remove)

    def plates(self, show, bright, both=True):
        """The two keys, left and right. bright is the one he needs, and with both the other one is there too, but pale."""
        for key, side, name in zip(self.keys, (-1, 1), ("left", "right")):
            if not show or not (both or bright == side):
                key.show()
            elif self.by == "mouse":
                key.show(name, "", now=bright == side)
                key.text = "Left" if side < 0 else "Right"
            else:
                key.show(name, "Lean", now=bright == side)

    def hints(self, dt):
        """On the first hole both keys are next to the ball and the right one is bright. Later one only comes when he rolls off the light grass."""
        if self.part != "ride":
            return
        if not self.rolling or self.high > 0 or self._acting:       # behind the start sign there's no room for them
            return self.plates(0, 0)
        self.since += dt
        if self.since > 0.3:                            # ten times a second is enough, and nothing flickers
            side = self.wanted(0.5)
            self.since = 0.2 if side == self.bright or not self.bright else 0.0
            self.bright = side
        learns = self.hole["name"] == 16 or self.lost > 0
        self.plates(learns or not self.on, self.bright, learns)

    def now(self):
        """What to do right now, for the line on top."""
        z, hole = self.z, self.hole
        if hole["name"] != 18 and hole["long"] - z < 10:
            return "Roll it into the hole"
        if hole["name"] == 17:
            if self.frog and self.frog.seen == 1:
                return "A big frog! Just keep rolling"
            for one in self.things:                     # the next one comes first
                if 0 < one.far - z < 6 and one.kind in ("leaf", "dent"):
                    return "Roll over the leaf to jump" if one.kind == "leaf" else "Roll around the dirt hole"
        if hole["name"] == 18:
            if hole["long"] - z < 22:
                return "Line the ball up with the hole"
            if z > 56:
                return "Downhill! Stay on the light grass"
            for one in self.jets:
                if 0 < one.far - z < 7:
                    return "Stay away from the water"
        return "Stay on the light grass"

    def downhill(self, dt):
        """Faster and faster, and hats fly."""
        steep = down(self.hole, self.z) if self.hole["name"] == 18 else 0
        self.flown -= dt
        if steep > 0.4 and self.flown < 0:
            self.flown = 0.3
            right = chance(0.5)
            hat = Actor("day2_hat_" + random.choice("abc"), 470 if right else 170, 110, shadow=False, layer="air")
            hat.toss(random.randint(200, 440), 330, 1.0, high=random.randint(60, 120))
            hat.turn(500 if right else -500, 1.0)
            self.after(1.02, hat.remove)

    def quiet(self, dt):
        """The last steps. Nobody makes a sound, there's only a heart, and of course somebody's phone."""
        self.heart -= dt
        if self.heart < 0:
            self.heart = 0.62 + 0.5 * clamp((self.hole["long"] - self.z) / 22, 0, 1)
            self.sound("heartbeat")
        if self.phone is None and self.hole["long"] - self.z < 11:
            self.phone = self.giants[GIANTS]
            for one in self.giants[GIANTS:]:
                if 1.3 < one.far - self.z + 1 < abs(self.phone.far - self.z + 1 - 2) + 2:
                    self.phone = one if abs(one.far - self.z - 1.4) < abs(self.phone.far - self.z - 1.4) else self.phone
            self.run(self.rings())

    def rings(self):
        self.sound("phone_buzz")
        yield 0.8
        self.somebody("Sorry.", True, 1.5)
        who = self.phone
        for _ in range(9):
            who.hop = 0.5
            self.sound("tap")
            for _ in range(9):
                who.side += 5
                yield

    def lands(self):
        self.sound("ball")
        self.shake(3, 0.2)
        self.burst("dust", (self.ball.x, self.ball.y), 8)

    def gulp(self):
        """The frog doesn't know that golf balls aren't food."""
        self.free = True
        self.frog.turns_into("gape")
        self.sound("gasp")
        self.shake(3, 0.3)
        yield 0.42
        mouth = self.where(self.frog.side, self.frog.far - self.z + 1, 118)
        tongue = Line([mouth, (self.ball.x, self.ball.y - 30)], "#e0637c", 15)
        self.sound("whoosh")
        t, start = 0, (self.x, self.high)
        yield 0.05
        while t < 0.16:
            t += self.dt
            k = min(1, t / 0.16)
            self.x, self.high = start[0] + (self.frog.side - start[0]) * k, 70 * k
            tongue.points = [mouth, (self.ball.x, self.ball.y - 30)]
            yield
        tongue.remove()
        self.night.alpha = 1
        self.sound("cork_pop")
        gulp = Words("Gulp.", 320, 170, size=3, color="#9ad06a", layer="screen")
        yield 0.75
        gulp.remove()
        self.sound("blow")
        self.night.alpha = 0
        self.frog.seen = 0
        self.z, self.high, self.lifts, self.v, self.x, self.sideways = self.hole["long"] - 13, 20, 470, 5.6, 0, 0
        self.rolling, self.free = True, False
        self.somebody("Whoa!", True)

    def past_it(self):
        yield 0.3
        self.tells_why("Past the hole! One extra hit")
        self.hits += 1
        self.tells()
        self.sound("tap")
        while abs(self.x) > 4:
            self.x -= self.x * min(1, 7 * self.dt)
            yield

    def drops_in(self):
        """It falls, and for a moment you see the hole from the side, under the grass. Somebody lives down there."""
        self.sound("whoosh")
        self.fades(1, 0.14)
        t = 0
        while t < 0.14:
            t += self.dt
            self.dug = t / 0.14 * 44
            yield
        self.part, self.dug = "under", 0
        self.tells("It's in!")
        for one in [self.ball, self.shade, self.bug, self.front]:
            one.alpha = 0
        self.corners.alpha = 0
        name, mine = self.hole["name"], self.mine
        here = [Actor("day2_under", 320, 0, joint=(355, 0), layer="screen", shadow=False), Actor("day2_cupfront", 321, 279, joint="bottom", layer="screen", shadow=False)]
        around = [Actor("g%d_10" % who, x, y, joint="bottom", layer="screen", shadow=False, flip=x > 320, angle=-3 if x > 320 else 3) for who, x, y in AROUND[name]]
        worm = Actor("day2_worm", 218, 251, joint="bottom", layer="screen", shadow=False)
        mole = Actor("day2_mole", 492, 304, joint="bottom", layer="screen", shadow=False)
        ball = Actor("day2_small", 320, -30, joint="middle", layer="screen", shadow=False)
        fast = 60
        yield 0.12
        while ball.y < 242:
            fast += 1500 * self.dt
            ball.y += fast * self.dt
            ball.angle += 300 * self.dt
            yield
        ball.y = 242
        self.sound("drop")
        self.sound("bottle")
        self.shake(4, 0.2)
        worm.jump(26, 0.4)
        mole.jump(12, 0.3)
        for i, one in enumerate(around):
            one.jump(9 + 4 * (i % 3), 0.34)
        here.append(Words("Only one hit!" if mine == 1 else "%d hits on this hole" % mine, 320, 78, size=2, color="#ffe9b8", plate=True, layer="screen"))
        yield ball.glide(320, 222, 0.12)
        yield ball.glide(320, 242, 0.12)
        self.sound("tap")
        worm.flip = True
        yield 0.95
        for one in here + around + [worm, mole, ball]:
            one.remove()

    # ---- the edge

    def on_the_edge(self):
        """It hangs over the edge of the last hole, and in golf you get ten seconds for that. Everybody leans from side to side, and it tips a bit further."""
        self.fades(1, 0.1)
        yield 0.16
        self.part, self.view, self.tip, self.steps, self.used, self.went, self.jolt = "edge", 0, 0.0, 0.0, [], 0, 0
        self.leant, self.leant_at, self.leans = 0, -1, 0
        for one in self.things:
            one.remove()
        self.things = []
        for one in self.road + [self.ball, self.shade, self.bug]:
            one.alpha = 0
        self.first, self.bright = self.time + 1.5, 0
        for key, x in zip(self.keys, (176, 464)):
            key.who, key.x, key.y = None, x, 112
        self.ring = Actor("day2_ring", 0, 0, joint="bottom", layer="floor", shadow=False)
        self.big = Actor("day2_large", 0, 0, joint="middle", layer="air", shadow=False, shines=110)
        self.lies = Actor("day2_shadow", 0, 0, joint="middle", layer="floor", shadow=False)
        self.draws(0)
        self.fades(0, 0.2)
        self.tells("Lean to the bright side each time")
        number = Words("", 320, 104, size=3, color="#fff1c4")
        said = -1
        while self.steps < 4.5 and self.time < self.first + 10 * BEAT:
            n = int((self.time - self.first) / BEAT) if self.time >= self.first else -1
            if n != said and n < 10:
                said, number.text = n, NUMBERS[n]
                number.pop(1.2)
                self.sound("heartbeat")
            side = 1 if self.went <= 0 else -1
            self.plates(side, side * (self.time > self.first - 0.2 and int((self.time - self.first + 0.2) / BEAT) not in self.used))
            yield
        self.plates(0, 0)
        number.remove()
        if self.steps < 4.5:
            self.hits, self.mine = self.hits + 1, self.mine + 1
            self.tells_why("Out of time! One extra hit")
            self.sound("golf")
            self.tells()
        self.tip, self.big.alpha, self.lies.alpha = 9, 0, 0
        falls = Actor("falling_0", *self.hangs(-120, -40), joint=(0, 0), layer="air", shadow=False)
        self.sound("whoosh")
        for k in range(8):
            falls.picture, falls.angle = "falling_%d" % k, self.tilt
            falls.x, falls.y = self.hangs(-114 + 32 - 40, 100 - 47 - 90)
            yield 0.055
        for one in (falls, self.ring, self.big, self.lies):
            one.remove()

    def leans_again(self):
        """Once is enough for a number. One more is fine, but whoever goes on and on loses a step every time."""
        n = int((self.time - self.first + 0.2) / BEAT)
        if n != self.leant_at:
            self.leant_at, self.leans = n, 0
        self.leans += 1
        if self.leans > 2 and self.time > self.first:
            self.steps = max(0, self.steps - 1)
            if self.leans == 3:
                self.float("Only once a number", (320, 150), "bad")

    def changes(self, side):
        """He leans to the other side now. Soon after they say a number that's a whole step, and one step a number is all you get."""
        t = self.time - self.first + 0.2                # a bit too early is fine
        n = int(t / BEAT)
        if t < 0 or n in self.used:
            return
        self.went = side
        self.used.append(n)
        whole = t - n * BEAT < 0.9
        self.steps += 1 if whole else 0.5
        self.jolt = 9 if whole else 4
        self.shake(7 if whole else 3, 0.22)
        self.sound("hurdle" if whole else "tap")
        if whole and self.steps < 4.5:
            self.float("Yes!" if self.steps < 4 else "Now!", (250, 120), "good")
        for one in self.giants:
            if whole or chance(0.4):
                one.hop = 0.6 + random.random() * 0.4

    # ---- big again

    def looks_up(self):
        """Out of the hole, and somebody looks in."""
        self.part, self.darkness = "up", 0
        self.call()
        stars = Actor("day2_stars", 320, -2, joint="top", layer="screen", shadow=False)
        frog = Actor(NAMED["frog"][4], 210, 420, joint="bottom", layer="screen", shadow=False)
        thor = Actor("day2_thor", 330, 660, joint="bottom", layer="screen", shadow=False, scale=0.86)
        rim = Actor("day2_inside", 320, 500, joint=(344, 542), layer="screen", shadow=False)
        self.night.alpha = 0
        self.sound("crowd")
        yield 0.5
        yield frog.glide(300, 300, 0.4)
        self.sound("pop")
        yield 0.6
        thor.glide(326, 318, 0.35)
        frog.glide(130, 400, 0.3)
        self.sound("cloth")
        yield 0.55
        thor.pop(1.04)
        self.sound("win")
        yield 0.75
        paw = Actor("day2_paw", 420, -10, joint="bottom", layer="screen", shadow=False)
        paw.glide(350, 260, 0.22)
        yield 0.2
        for one in (stars, frog, thor, rim, paw):
            one.remove()
        yield from self.party()

    def party(self):
        """He holds it up, and everybody runs to him."""
        self.part = "party"
        for one in self.giants + self.lamps + self.road + [self.green, self.sky, self.corners, self.front]:
            one.remove()
        self.giants, self.lamps, self.road = [], [], []
        self.darkness = 0.12
        thor = Actor("thor", 320, 262, shines=90, holds="day2_tiny")
        everybody = []
        for i, name in enumerate(RUNS):
            side, row = -1 if i % 2 else 1, i // 2
            one = Actor(name, 320 + side * (350 + 30 * row), 250 + (row * 15) % 40, holds="lamp_12" if i % 3 == 0 else None, speed=330)
            one.go_to(320 + side * (60 + 30 * row), one.y)
            everybody.append(one)
        self.sound("crowd")
        self.shake(5, 0.4)
        thor.jump(60, 0.7)
        self.burst("confetti", (320, 150), 26)
        yield 0.75
        thor.jump(50, 0.7)
        yield 0.35
        self.cheer(everybody + [thor], 5)
        for i in range(8):
            hat = Actor("day2_hat_" + "abc"[i % 3], 96 + 64 * i, 215, shadow=False, layer="air")
            hat.toss(80 + 68 * i, 440, 2.2 + 0.1 * (i % 3), high=170 + 20 * (i % 4))
            hat.turn(300 * (-1 if i % 2 else 1), 2.2)
        self.sound("cloth")
        for i in range(5):
            self.burst("confetti" if i % 2 else "stars", (110 + 105 * i, 70 + 30 * (i % 2)), 16)
            self.sound("firework")
            if i < 3 and self.hits <= (9, 5, 3)[i]:
                self.earn(i + 1)
            yield 0.36
        self.finish("It's in!", "Three holes, %d hits." % self.hits, stars=3 if self.hits <= 3 else 2 if self.hits <= 5 else 1 if self.hits <= 9 else 0)

    # ---- what you see

    def where(self, side, d, up=0):
        """The place on the screen of something that's d away and up high."""
        s = 1 / d
        across, below = (side - self.view) * s, (EYE - up) * s
        return 320 + across * self.cos - below * self.sin, FLAT + self.dip + across * self.sin + below * self.cos

    def hangs(self, across, below):
        """The same for something that isn't on the ground, counted from the middle of the horizon."""
        return 320 + across * self.cos - below * self.sin, FLAT + self.dip + across * self.sin + below * self.cos

    def places(self, many, spread=1):
        """Puts everything where it has to be right now, big when it's close and small when it's far away."""
        z, view, cos, sin, level, tilt = self.z - 1, self.view, self.cos, self.sin, self.level_y, self.tilt
        for one in many:
            d = one.far - z
            if d < 0.63 or d > SEES or not one.seen:
                if one.alpha:
                    one.alpha = 0
                continue
            s, k = 1 / d, one.k
            if k < one.first:
                k = one.first
            while k > one.first and SIZES[k] < s:
                k -= 1
            while k < one.last and SIZES[k + 1] >= s:
                k += 1
            if k != one.k:
                one.k, one.picture = k, one.names[k]
            one.scale = s / SIZES[k]
            across, below = (one.side * (one.spread or spread) - view) * s, (EYE - one.up) * s
            one.x = 320 + across * cos - below * sin
            one.y = level + across * sin + below * cos
            one.angle = tilt + one.own
            one.alpha = 1 if d < SEES - 1.4 else (SEES - d) / 1.4

    def _news(self):
        """What the screen has to know. Almost everything here only changes its place, and asking for all 25 things about 45 of them
        sixty times a second is too much for a Chromebook, so for those it's only seven."""
        everybody, changed = self._all, []
        self._all = [one for one in everybody if not isinstance(one, Flat) or one.told is None]
        out = Game._news(self)
        self._all = everybody
        for one in everybody:
            if not isinstance(one, Flat):
                continue
            now = (one.picture, one.x, one.y, one.angle, one.scale, one.alpha, one.shines)
            old = one.told
            if now == old:
                continue
            one.told = now
            if old is None:
                continue
            row = [one._id]
            for i in range(7):
                if now[i] != old[i]:
                    row.append(PLACES[i])
                    row.append(round(now[i], 2) if type(now[i]) is float else now[i])
            changed.append(row)
        if changed:
            out["a"] = out.get("a", []) + changed
        return out

    def draws(self, dt):
        if self.part in ("up", "party", "under"):
            return
        hole, z, view, ride = self.hole, self.z, self.view, self.part == "ride"
        tilt = self.tilt = round(self.tilt, 2)
        turn = math.radians(tilt)
        cos, sin = self.cos, self.sin = math.cos(turn), math.sin(turn)
        level = self.level_y = FLAT + self.dip
        k = int(z % LOOP / LOOP * STEPS) % STEPS
        self.sky.x, self.sky.y = self.hangs(-view * 0.12, -400)
        self.green.x, self.green.y = self.hangs(0, -200)
        self.green.picture = GROUND[k]
        self.sky.angle = self.green.angle = tilt
        if ride:
            end, curve, pics = hole["long"] - 0.6, self.curve, self.pics
            for i, one in enumerate(self.road):
                d = AWAY[i]
                there = z + d
                if there > end + 2 or there < -2:
                    if one.alpha:
                        one.alpha = 0
                    continue
                if not one.alpha:
                    one.alpha = 1
                there = (there + 3) * 4
                j = int(there)
                across, below = (curve[j] + (curve[j + 1] - curve[j]) * (there - j) - view) / d, ROWS[i][0] - 62
                one.picture, one.angle = pics[i][k], tilt
                one.x, one.y = 320 + across * cos - below * sin, level + across * sin + below * cos
            self.arrives()
        near = soft(z, 60, 106, 100, 6) if hole["name"] == 18 and ride else 0
        for i, one in enumerate(self.giants):
            if one.far - z < -0.14:
                one.far += GIANTS * GAP
                one.side, one.aside = (WALL + random.randint(-14, 30)) * (-1 if i < GIANTS else 1), 0
            one.own = self.lean * 5 + 0.8 * math.sin(self.time * 1.7 + one.breath)
            if one.hop:
                one.hop = max(0, one.hop - dt * 3)
                one.up = 40 * math.sin(one.hop * math.pi)
            if near:                                    # downhill they stand in the way, and jump aside at the last moment
                if one.far - z < 2.1 and not one.aside:
                    one.aside, one.hop = 0.01, 1
                if one.aside:
                    one.aside = min(1, one.aside + 5 * dt)
                one.spread = 1 - near * (1 - one.aside) / WALL
            elif one.spread:
                one.spread = 0
        self.places(self.giants, 1 if ride else 0.86)
        self.places(self.lamps)
        for one in self.lamps:
            if one.far - z < -0.2:
                one.far += LAMPS * BETWEEN
            shines = int(15 / (one.far - z + 1)) * 10 if one.alpha else 0
            if shines != one.shines:
                one.shines = shines
        for one in self.jets:
            turn = (self.time / one.turn_time + one.begins) % 1
            one.side = -330 + 660 * (turn * 2 if turn < 0.5 else 2 - turn * 2)
        self.places(self.things)
        self.here.alpha = 0
        for one in self.leaves:
            if 1.5 < one.far - z + 1 < 6.5 and ride and self.rolling:
                self.here.x, self.here.y = self.where(one.side, one.far - z + 1, 20)
                self.here.y -= 22
                self.here.alpha, one.shines = 1, 60
                break
        self.front.angle = self.tilt * 0.5 + math.sin(self.time * 1.3)
        if self.part == "edge":
            return self.hangs_over(dt)
        b = self.ball
        b.x, b.y = self.where(self.x, 1, self.high)
        b.y += self.dug
        self.shade.x, self.shade.y = self.where(self.x, 1, -2)
        self.shade.angle = self.tilt
        self.turned = (self.turned + self.v * dt * (0 if not self.rolling else 1) * 11) % 16
        b.picture = "ball_%d" % int(self.turned)
        b.angle = self.tilt + self.sideways * 0.05
        self.rides(dt)
        self.front.x = 320 - self.view * 0.12 + 3 * math.sin(self.time * 9) * self.v / TOP * self.rolling

    def hangs_over(self, dt):
        """The big ball on the edge. The more steps, the further it hangs over."""
        self.jolt = max(0, self.jolt - 40 * dt)
        much = min(1, self.steps / 4.5)
        self.tip += (much - self.tip) * min(1, 9 * dt) if self.tip < 5 else 0
        self.ring.x, self.ring.y = self.hangs(32, 147 - self.jolt * 0.5)
        self.ring.angle = self.lies.angle = self.tilt
        x = -96 + 44 * self.tip + 5 * self.lean
        self.big.x, self.big.y = self.hangs(x, 50 + 9 * self.tip - self.jolt)
        self.big.angle = self.tilt + 70 * self.tip + 9 * self.lean
        self.lies.x, self.lies.y = self.hangs(x - 6, 103)

    def rides(self, dt):
        """The ladybug lands on the ball after a while, and up there she has to keep walking."""
        bug, b, there = self.bug, self.ball, self.z > 9 and self.rolling
        bug.away = max(0, bug.away - dt * 1.4) if there else min(1, bug.away + dt * 2.2)
        bug.alpha = 0 if bug.away >= 1 else 1
        bug.off = 15 * math.sin(self.time * 1.9) + 5 * math.sin(self.time * 4.7)
        bug.flip = math.cos(self.time * 1.9) < 0
        fly = bug.away * bug.away
        bug.x, bug.y = b.x + bug.off + 300 * fly, b.y - 60 + abs(bug.off) * 0.22 - 1.6 * abs(math.sin(self.time * 14)) - 150 * fly
        bug.angle = self.tilt + bug.off * 1.2

    def update(self, dt):
        want = self.leaning()
        self.lean += clamp(want - self.lean, -7 * dt, 7 * dt)
        if self.part == "ride":
            if self.rolling:
                self.rolls(dt)
            falls = hill(self.hole, self.z) if self.rolling else 0
            self.tilt += (7 * self.lean + 4 * falls - self.tilt) * min(1, 6 * dt)
            self.dip += (-20 * down(self.hole, self.z) + min(26, self.high * 0.2) - self.dip) * min(1, 3 * dt)
            self.view += (0.55 * self.x - self.view) * min(1, 9 * dt)
        elif self.part == "edge":
            side = (want > 0.3) - (want < -0.3)
            if side != self.leant:
                self.leant = side
                if side and self.steps < 4.5:
                    self.leans_again()
            if side and side != self.went and self.steps < 4.5:
                self.changes(side)
            self.tilt += (9 * self.lean - self.tilt) * min(1, 9 * dt)
            self.dip += (0 - self.dip) * min(1, 3 * dt)
        self.hints(dt)
        self.draws(dt)

    def demo(self):
        """Leans the way the light grass goes."""
        yield 1
        while True:
            side = self.wanted()
            if side:
                yield self.hold("right" if side > 0 else "left", 0.12)
            else:
                yield 0.05

    def wanted(self, ahead=0.55, noise=0, gain=0.9):
        """Which way he'd have to lean right now to stay on the light grass, for the demo and the test players."""
        z = self.z
        aim = way(self.hole, z + self.v * ahead) + noise
        for one in self.dents:
            if 0 < one.far - z < 3.4 and abs(one.side - aim) < 74:
                aim = one.side + (84 if way(self.hole, one.far) > one.side else -84)
        for one in self.jets:
            if 0 < one.far - z < 2.6 and abs(one.side - aim) < 80:
                aim = aim + 70 if aim > one.side else aim - 70
        want = ((aim - self.x) * 6 * gain - self.sideways * 2.2 - hill(self.hole, z) * HILL * gain) / LEAN
        return 0 if abs(want) < 0.22 else (1 if want > 0 else -1)
