"""Year 4. The last show is live, thirty cameras are on, and a dog ran off with the only microphone. Whatever screen shines is what everybody sees at home."""
import random

from minigame import Actor, Game, KeyPlate, Line, clamp, people, pictures

GAITS = "0 1 2 3 4 5 6 7 duck sit".split()
pictures("dog_big.png", 176, 100, ["big" + g for g in GAITS], whole=True)
pictures("dog_free.png", 176, 100, "dog_free", whole=True)
pictures("dog_mid.png", 116, 66, ["mid" + g for g in GAITS], whole=True)
pictures("dog_small.png", 88, 50, ["small" + g for g in GAITS], whole=True)
pictures("dog_tiny.png", 63, 36, ["tiny" + g for g in GAITS], whole=True)
pictures("four.png", 306, 117, ["four%d%s" % (n, off) for n in range(4) for off in ("", "_off")])
pictures("nine.png", 204, 78, ["nine%d%s" % (n, off) for n in range(9) for off in ("", "_off")])
pictures("wall_lit.png", 102, 47, ["lit%d" % n for n in range(30)])
# where something moves in the picture: a ball, snow, robots, the water, bowling pins. late.py says what it is
MOVES = {"four": (0, 1, 2, 3), "nine": (0, 1, 3, 4, 5, 6, 7, 8), "lit": (0, 5, 6, 8, 9, 10, 15, 16, 21, 22, 23, 24, 28, 29)}
pictures("four_alive.png", 306, 117, ["four%d%s_%d" % (n, off, k) for n in MOVES["four"] for off in ("", "_off") for k in range(6)])
pictures("nine_alive.png", 204, 78, ["nine%d%s_%d" % (n, off, k) for n in MOVES["nine"] for off in ("", "_off") for k in range(6)])
pictures("alive_lit.png", 102, 47, ["lit%d_%d" % (n, k) for n in MOVES["lit"] for k in range(12)])
pictures("alive_dark.png", 102, 47, ["dim%d_%d" % (n, k) for n in MOVES["lit"] for k in range(12)])
pictures("splash_crown.png", 212, 163, ["crown%d" % k for k in range(4)], whole=True)
pictures("morning_light.png", 688, 384, "morning_light", whole=True)      # light fades out, so the game may not cut its thin edges off
pictures("desk_lamps.png", 462, 46, "desk_lamps", whole=True)
people("boy-gray-jersey girl-braids girl-blond-curls cook girl-red-braids boy-knit-hat girl-rain-jacket")

WAY = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}
BACK = {"left": "right", "right": "left", "up": "down", "down": "up"}
LEFT, TOP, WIDE, TALL = 14, 27, 612, 235                # where the wall hangs
GOOD, BAD = "#ffd98a", "#ff6b4a"                        # gold when the dog is in the screen, red when he isn't
DIM = "#82829a"                                         # what stays on at the end is darker than the one he's on

# every word of the last hello makes the morning a bit brighter
HOURS = ("#77719c", "#968aa8", "#bba8b2", "#dfd0c8", None)
# whoever was in the show comes to the last picture: who, where they stand, and where they come from
FRIENDS = (("girl-rain-jacket", 326, 247, 598), ("tuba-boy", 384, 243, 594), ("cook", 438, 249, 598), ("girl-braids", 592, 246, 600), ("boy-gray-jersey", 52, 250, 38))

# the six places of the one big screen: where the ground is, and which way he comes in and goes out
PLACES = [(236, "right", "right"), (240, "right", "up"), (222, "up", "right"), (176, "right", "down"), (232, "down", "left"), (208, "left", "right")]


def way(text):
    """r l u d is one jump, a capital letter is two quick ones in the same direction, and a dot is a beat where he only looks around"""
    names, out, beat = {"r": "right", "l": "left", "u": "up", "d": "down"}, [], 0
    for c in text.replace(" ", ""):
        beat += 1
        if c != ".":
            out.append((beat, names[c.lower()], c.isupper()))
        if c.isupper():
            out.append((beat + 0.5, names[c.lower()], False))
    return out


# columns, rows, the dog's size, where he starts, how fast it is at the beginning and at the end, and his way
FOUR = (2, 2, "mid", (0, 1), 60, 68, way("ruld ruld . urlr dlud"))
NINE = (3, 3, "small", (0, 2), 74, 84, way("rruu lldd . Ru Lu Rd ld . U r D L ur ul dd"))
WALL = (6, 5, "tiny", (0, 4), 84, 98, way("rururu . rur DL lu R Dd . lululd l Uu . Rd R D L L uuu"))
LAST = (6, 5, "tiny", (0, 0), 112, 132, way("rrrrr dddd lllll uuu rrrr dd lll u rr"))
JUMPS = 6 + sum([len(part[-1]) for part in (FOUR, NINE, WALL, LAST)])

# the light of every place on the wall, that's what falls onto the desk
LIGHT = """#edbb9a #edcfab #ed98cc #bfc3ed #edc997 #acafed #cfedb3 #eda391 #edbea6 #cec6ed #edc3b1 #edc9c4 #edd0af #edc790 #a2ede9
#edc2b0 #e7ede0 #a1d0ed #edac96 #edc2b5 #ede4d1 #e5c9ed #c3e1ed #edbeb7 #edc195 #edd39c #edd3a7 #ed9f9d #a5ebed #83edec""".split()
# what you hear in some of the places when he comes through
HEARD = {"nine": {0: "metal", 1: "ball", 2: "aww", 3: "motor", 4: "gull", 5: "fruit", 6: "splash", 8: "flock"},
         "tiny": {0: "ball", 1: "kick", 4: "metal", 6: "kick", 9: "motor", 10: "gull", 11: "aww", 16: "splash", 18: "gasp", 20: "catch", 24: "pins", 26: "catch", 29: "racket"}}


def soft(u):
    """slow, fast and slow again on the way from 0 to 1"""
    u = clamp(u, 0, 1)
    return u * u * (3 - 2 * u)


class Screens(Game):
    title = "Thirty Screens"
    how = "The dog runs from screen to screen. Go where he goes, so the screen that's lit up always has him in it."
    controls = [("arrows", "go one screen over"), ("mouse", "click a screen")]
    arrows_by = "click"
    scene = "room"
    goals = (48, 96, 119)
    sounds_like = "room"

    def start(self):
        self.cols = self.rows = 0
        self.size, self.tv, self.wall, self.stays = "big", {}, None, []
        self.cell, self.on = (0, 0), (0, 0)
        self.jumps, self.k, self.first, self.late = [], 0, 0, 0
        self.hops = self.got = self.told = self.row = 0
        self.last = self.up = False
        self.dog = self.nose = None
        self.cut = self.go = None
        self.beat, self.pace, self.busy, self.landed = 0, 60, 0, 0   # the dog jumps on whole beats, and pace is how many go by in a minute
        self.seen = self.with_him = 0
        self.cast = []                                               # who's in the last picture
        self.falls = 320                                             # where the light of the wall falls onto the desk
        self.film, self.moving = 0, []                               # what goes on in the screens all by itself
        self.props = []
        self.corners = Line([], GOOD, 2, layer="air")
        self.arrow = Line([], GOOD, 4, layer="air", alpha=0)
        self.tip_at, self.tip_wait = None, 0
        self.tip, self.pointing = KeyPlate(), False                  # the key that's next, and whether he plays with the mouse
        self.ease = min(3, self.lost_rounds)                         # after a lost round the dog is slower and waits sooner
        self.calm = 1 - 0.03 * self.ease                             # and every jump he misses makes the dog a bit slower too
        self.held, self.stops, self.touched, self.most = 0, False, 0, 0            # the dog sits and waits for him
        self.shaky = self.wrongs = self.astray = 0
        self.desk = Actor("desk", 320, 379, layer="front", shadow=False)
        self.lamps = Actor("desk_lamps", 320, 379.2, z=71.2, layer="front", shadow=False)
        self.glow = Actor("desk_glow", 320, 379.4, z=58, layer="front", shadow=False)
        self.thor = Actor("thor", 320, 380, z=48, layer="front", shadow=False, face="north")
        self.phones = Actor("phones", 0, 0, shadow=False)
        self.thor.attach(self.phones, 0, -38)
        self.crew = [Actor("crew_boy", 52, 381, z=48, layer="front", shadow=False), Actor("girl-blond-curls", 588, 381, z=48, layer="front", shadow=False, face="north")]
        self.show(0)

    # ---- the wall

    def middle(self, cell):
        """the middle of a screen, and where the ground is in it"""
        w, h = WIDE / self.cols, TALL / self.rows
        return LEFT + w * (cell[0] + 0.5), TOP + h * (cell[1] + 1) - (12 if self.cols < 6 else 7)

    def clear(self):
        for thing in list(self.tv.values()) + self.props + self.stays + [self.wall, self.dog]:
            if thing and not thing.gone:
                thing.remove()
        for thing in self.moving:
            thing.remove()
        self.tv, self.props, self.stays, self.wall, self.dog, self.moving = {}, [], [], None, None, []

    def show(self, n):
        """one big screen with one of the six places"""
        self.clear()
        self.cols = self.rows = 1
        self.size, self.on = "big", (0, 0)
        self.tv[0, 0] = Actor("place%d" % n, 320, 1, z=-(TOP + TALL - 1), layer="floor", shadow=False)
        self.props = [Actor("frame", 320, 2, z=-(TOP + TALL - 2), layer="air", shadow=False)]
        self.frame_it(320, TOP + TALL / 2, WIDE - 4, TALL - 4)
        self.falls = 320
        self.shine(("#edbb9a", "#edc997", "#ed98cc", "#edc9c4", "#a2ede9", "#ed98cc")[n])

    def lay(self, cols, rows, size):
        """the wall gets new screens"""
        self.clear()
        self.cols, self.rows, self.size = cols, rows, size
        if cols == 6:
            self.wall = Actor("wall_dark", 320, 1, z=-(TOP + TALL - 1), layer="floor", shadow=False)
            self.tv = {(c, r): None for r in range(rows) for c in range(cols)}
            self.wakes()
            self.props = [Actor("lit0", 0, 3, layer="floor", shadow=False, n=0)]
        else:
            for r in range(rows):
                for c in range(cols):
                    x, foot = self.middle((c, r))
                    self.tv[c, r] = Actor(self.name((c, r)) + "_off", x, 1 + r / 10, z=1 + r / 10 - foot - 12, layer="floor", shadow=False)
        self.frame_it(0, 0, WIDE / cols - 2, TALL / rows - 2, all_around=cols == 6)

    def wakes(self):
        """the dark screens where something moves"""
        for n in MOVES["lit"]:
            x, foot = self.middle((n % 6, n // 6))
            self.moving.append(Actor("dim%d_0" % n, x, 1.5, z=1.5 - foot - 7, layer="floor", shadow=False, n=n))

    def lit(self, n):
        """a screen that stays on"""
        x, foot = self.middle((n % 6, n // 6))
        one = Actor(self.now("lit", n), x, 2, z=2 - foot - 7, layer="floor", shadow=False, n=n)
        self.stays.append(one)
        return one

    def now(self, name, n, off=""):
        """the picture that belongs to this moment: name, which place, and when something moves in there also which one of its pictures"""
        return "%s%d%s" % (name, n, off) + ("_%d" % (self.film % (12 if name in ("lit", "dim") else 6)) if n in MOVES["lit" if name == "dim" else name] else "")

    def plays_on(self):
        """seven new pictures a second in every screen where something happens"""
        film = int(self.time * 7)
        if film == self.film or self.cols == 1:
            return
        self.film = film
        if self.cols == 6:
            for one in self.moving:
                one.picture = self.now("dim", one.n)
            for one in self.stays + self.props[:1]:
                if getattr(one, "n", None) in MOVES["lit"]:
                    one.picture = self.now("lit", one.n)
        else:
            self.four_or_nine()

    def four_or_nine(self):
        for cell, tv in self.tv.items():
            name = self.name(cell)
            tv.picture = self.now(name[:4], int(name[4:]), "" if cell == self.on else "_off")

    def name(self, cell):
        return ("four" if self.cols == 2 else "nine") + str(cell[1] * self.cols + cell[0])

    def light(self):
        """the one that's on the air shines, and its light falls onto the desk"""
        n = self.on[1] * self.cols + self.on[0]
        x, foot = self.middle(self.on)
        if self.cols == 6:
            lit = self.props[0]
            lit.n, lit.x, lit.z = n, x, 3 - foot - 7
            lit.picture = self.now("lit", n)
        else:
            self.four_or_nine()
        self.falls = clamp(x, 130, 510)
        self.shine(LIGHT[n] if self.cols == 6 else LIGHT[[4, 0, 19, 9, 10, 7, 16, 2, 22][n] if self.cols == 3 else [0, 7, 4, 2][n]])

    def shine(self, color):
        self.glow.tint = color

    def frame_it(self, x, y, wide, tall, all_around=False):
        """the golden corners, one line that only moves. a tiny screen gets a whole frame, or nobody finds it"""
        w, h, c = wide / 2, tall / 2, min(16, tall / 4)
        self.corners.points = [p for sx in (-1, 1) for sy in (-1, 1) for p in ((sx * w, sy * (h - c)), (sx * w, sy * h), (sx * (w - c), sy * h), None)]
        if all_around:
            self.corners.points = [(-w, -h), (w, -h), (w, h), (-w, h), (-w, -h)]
        self.corners.wide = 3 if all_around else 2
        self.corners.x, self.corners.y = x, y

    # ---- what he does

    def press(self, key):
        if key not in WAY or self.over:
            return
        self.pointing, self.touched = False, self.time
        if self.cols == 1:
            self.cut = key
        else:
            self.move((self.on[0] + WAY[key][0], self.on[1] + WAY[key][1]))

    def click(self, x, y, thing):
        self.pointing, self.touched = True, self.time
        if self.cols == 1:
            across, down = (x - 320) / WIDE, (y - TOP - TALL / 2) / TALL
            self.cut = ("right" if across > 0 else "left") if abs(across) > abs(down) else ("down" if down > 0 else "up")
        elif self.cols:
            self.move((int((x - LEFT) // (WIDE / self.cols)), int((y - TOP) // (TALL / self.rows))))

    def far(self, a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def move(self, cell):
        if cell not in self.tv or cell == self.on or not self.jumps:
            return
        # away from the dog, and away from where he's about to jump: the first time he only hears about it, a row of them costs one each
        ahead = self.jumps[self.k][1] if self.k < len(self.jumps) else None
        soon = (self.cell[0] + WAY[ahead][0], self.cell[1] + WAY[ahead][1]) if ahead else self.cell
        if self.far(cell, self.cell) >= self.far(self.on, self.cell) and self.far(cell, soon) >= self.far(self.on, soon):
            self.wrongs += 1
            self.row = 0
            costs = self.wrongs > 1 and self.got > max([0] + [g for g in self.goals if g <= self.got])      # a star he has stays his
            if costs:
                self.got -= 1
                self.count()
            x, foot = self.middle(cell)
            self.float("Wrong way, minus 1" if costs else "Wrong way", (x, foot - 20), "bad")
        self.on = cell
        self.sound("switch")
        self.light()

    def count(self):
        self.score = self.got

    def caught(self):
        """he was there for this jump, so everybody hears the dog land"""
        self.told = self.hops
        self.got += 1
        self.row += 1
        self.wrongs = 0
        self.shaky = max(0, self.shaky - 1)
        self.calm = min(1 - 0.03 * self.ease, self.calm + 0.02)
        self.count()
        if self.last:
            self.lit(self.cell[1] * 6 + self.cell[0]).tint = DIM
        what = HEARD.get("tiny" if self.cols == 6 else "nine" if self.cols == 3 else "", {}).get(self.cell[1] * self.cols + self.cell[0])
        self.sound(what if what and self.row % 4 == 0 else "paws")

    def missed(self):
        self.row = 0
        self.shaky = 3
        if self.time - self.touched < 5:
            self.calm = max(0.88 - 0.03 * self.ease, self.calm - 0.03)

    # ---- every step

    def update(self, dt):
        self.beat += dt * self.pace / 60
        self.pointing = self.pointing or self.mouse_moved
        if self.jumps:
            self.holds_on(dt * self.pace / 60)
            self.run_dog()
            self.keys(dt)
            self.hints(dt)
        elif self.cols != 1:
            self.arrow.alpha = 0
        self.plays_on()
        self.crew_nods()

    def keys(self, dt):
        """whoever holds an arrow runs on"""
        self.busy = self.busy + dt if self.arrows != (0, 0) and self.arrows in WAY.values() else 0
        if self.busy > 0.3:
            self.busy -= 0.15
            self.press([k for k in WAY if WAY[k] == self.arrows][0])
        x, foot = self.middle(self.on)
        y = foot + (12 if self.cols < 6 else 7) - TALL / self.rows / 2
        near = min(1, dt * 26)
        self.corners.x += (x - self.corners.x) * near
        self.corners.y += (y - self.corners.y) * near
        there = self.on == self.cell
        self.corners.color = GOOD if there or self.hops == 0 else BAD
        self.seen += dt
        self.with_him += dt if there else 0
        if there and self.told < self.hops:
            self.caught()

    def holds_on(self, beats):
        """somebody who lost him, or is still learning it, gets a dog who sits down and waits until he's there"""
        if not self.stops or self.k >= len(self.jumps):
            return
        left = self.jumps[self.k][0] - (self.beat - self.first - self.late)
        if self.on == self.cell:
            if self.beat - self.landed > 0.6:
                self.late -= max(0, left - 1)                        # found him, so he goes on with the next beat
                self.stops = False
        elif left <= 1.05 and self.held < 4 and self.late < self.most and self.time - self.touched < 5:
            self.late += beats
            self.held += beats

    def learns(self):
        """the first few jumps on four screens, and a few more after a lost round"""
        return self.cols == 2 and self.k < (5 if not self.ease else 8)

    def hints(self, dt):
        """the next key, right on the screen that's lit up: always at the start, and later only when he lost the dog"""
        there = self.on == self.cell
        self.astray = 0 if there else self.astray + dt
        w, h = WIDE / self.cols, TALL / self.rows
        key, at = None, self.on
        if there and self.k < len(self.jumps):
            when, go, two = self.jumps[self.k]
            if (self.learns() or self.shaky or self.ease > 1) and when - (self.beat - self.first - self.late) < 1:
                key = go
                at = (self.cell[0] + WAY[go][0], self.cell[1] + WAY[go][1]) if self.pointing else at
        elif not there and self.astray > 0.35:
            x, y = self.cell[0] - self.on[0], self.cell[1] - self.on[1]
            key = ("right" if x > 0 else "left") if abs(x) >= abs(y) else ("down" if y > 0 else "up")
            at = self.cell if self.pointing else at
        if at != self.tip_at:
            self.tip_at, self.tip_wait = at, 0.05           # it's gone for a blink, or it would hang in the old screen with the new arrow
        self.tip_wait -= dt
        if not key or self.tip_wait > 0:
            self.tip.show()
            return
        self.tip.x = LEFT + w * (at[0] + 0.5)
        top = TOP + h * at[1]
        # over the dog when he's in there, and in the middle of an empty screen
        self.tip.y = top + h / 2 + 11 if at != self.cell else top + {2: 32, 3: 14, 6: 2}[self.cols]
        if self.tip.y < 40:
            self.tip.y = top + h + 24
        self.tip.show("click" if self.pointing else key, "Follow" if self.cols == 2 else "")

    def run_dog(self):
        """he comes in on one side, looks where he wants to go, and leaps over on the beat"""
        b, dog = self.beat - self.first - self.late, self.dog
        while self.k < len(self.jumps) and b >= self.jumps[self.k][0]:
            if self.told < self.hops:
                self.missed()
            self.landed = self.first + self.late + self.jumps[self.k][0]  # when he left the ground, no matter how long he waits after it
            go = self.jumps[self.k][1]
            self.cell = (self.cell[0] + WAY[go][0], self.cell[1] + WAY[go][1])
            self.hops += 1
            self.k += 1
            self.held, self.stops = 0, False
            if (self.learns() or self.far(self.on, self.cell) > 1) and self.k < len(self.jumps) and self.late < self.most and self.time - self.touched < 5:
                more = 1 if self.jumps[self.k][0] - self.jumps[self.k - 1][0] >= 1 else 1.5
                self.stops = True                                    # he sits down and waits until somebody finds him
                self.late += more
                b -= more
        old = self.jumps[self.k - 1] if self.k else (0, None, False)
        new = self.jumps[self.k] if self.k < len(self.jumps) else (old[0] + 9, None, False)
        x, foot = self.middle(self.cell)
        side = WIDE / self.cols / 2 - {"mid": 46, "small": 34, "tiny": 25}[self.size]
        comes, goes = WAY.get(old[1], (0, 0))[0], WAY.get(new[1], (0, 0))[0]
        a, z = x - comes * side, x + goes * side                    # where he lands and where he leaps
        since, left = self.beat - self.landed, new[0] - b
        rest = since + left
        h = 0.13 if rest < 0.8 else 0.18                             # how long half of a leap takes, in beats
        tall = TALL / self.rows
        dog.angle = 0
        early = min(0.55, rest * 0.6) + (0.3 if new[2] else 0)       # so long before a leap you see where he wants to go
        look = new[1] if left < early else None
        if old[1] and since < h:                                     # the second half of the leap
            u = 0.5 + since / h / 2
            self.leap(old[1], u, x, foot, a, tall, side)
        elif new[1] and left < h:                                    # and the first half of the next one
            u = 0.5 - left / h / 2
            cx, cy = self.middle((self.cell[0] + WAY[new[1]][0], self.cell[1] + WAY[new[1]][1]))
            self.leap(new[1], u, cx, cy, cx - goes * side, tall, side)
        else:
            stop = h if goes else early                              # up and down he looks from the spot where he leaps
            sits = rest > 1.6 and left > 1
            if rest > 1.6:                                           # a long wait: he runs to the middle, sits there, and gets up a beat before he leaps
                k = soft((since - h) / (0.5 - h)) / 2 + soft((1 - left) / (1 - stop)) / 2
            else:
                k = soft((since - h) / max(0.05, rest - h - stop))
            dog.x, dog.y, dog.z = a + (z - a) * k, foot, 0
            if look in ("up", "down"):
                dog.picture = self.size + "duck"
                dog.angle = (-24 if look == "up" else 14) * (-1 if dog.flip else 1)
            elif sits and since > 0.5:
                dog.picture = self.size + "sit"
            elif look and new[2] and left > 0.25:
                dog.picture = self.size + "duck"                    # two in one go: he wiggles his behind first
                dog.flip = goes < 0
                dog.angle = 5 if int(b * 12) % 2 else -5
            else:
                dog.flip = goes < 0 if goes and k > 0.3 else comes < 0 if comes else dog.flip
                dog.picture = self.size + str(int(b * (16 if self.cols < 6 else 14)) % 8)
        dog.y += 0.01
        self.arrow.alpha = 0

    def leap(self, go, u, x, foot, lands, tall, side):
        """u goes from 0 to 1, over the frame between two screens. x, foot and lands belong to the screen where he comes down"""
        dx, dy = WAY[go]
        dog = self.dog
        fx = lands - dx * (WIDE / self.cols - 2 * side) if dx else x
        dog.x = fx + (lands - fx) * u
        dog.y = foot
        dog.z = dy * tall * (1 - u) + {"mid": 26, "small": 18, "tiny": 11}[self.size] * 4 * u * (1 - u)
        dog.picture = self.size + ("0" if u < 0.7 else "1")
        if dx:
            dog.flip = dx < 0
        dog.angle = {"up": -30, "down": 26}.get(go, 0) * (-1 if dog.flip else 1) * (1 - abs(2 * u - 1) * 0.4)

    def point_to(self, go, x, y, wide, tall):
        dx, dy = WAY[go]
        px, py = x + dx * wide, y + dy * tall
        self.arrow.points = [(px - dx * 9 - dy * 9, py - dy * 9 - dx * 9), (px, py), (px - dx * 9 + dy * 9, py - dy * 9 + dx * 9)]

    def crew_nods(self):
        """everybody at the desk leans to where the dog is, and nods to the beat"""
        beat = self.beat % 1
        self.lamps.alpha = max(0.15, 1 - beat * 1.6) if self.darkness < 0.5 else 0
        self.glow.x += (self.falls - self.glow.x) * 0.2
        x = self.dog.x if self.dog and not self.dog.gone else 320
        lean = clamp((x - 320) / 300, -1, 1) * 9
        nod = 2.5 * abs(1 - 2 * beat)
        for k, one in enumerate([self.thor] + self.crew):
            if self.up and not k:
                continue                                             # he's on the desk
            one.angle += (lean - one.angle) * 0.12
            one.z = 48 - nod * (1 if k else 0.6)

    def crosses(self, picture, row, seconds, says=None):
        """a goose or a turkey who's in a hurry too, but in the other direction. nobody has to follow them"""
        h = TALL / self.rows
        one = Actor(picture, 670, TOP + h * (row + 1) - 8, shadow=False, flip=True)
        self.props.append(one)
        if says:
            self.sound("flock")
        t = 0
        while t < seconds and not one.gone:
            t += 1 / 60
            one.x = 670 - 720 * t / seconds
            one.angle = 7 * (1 if int(t * 9) % 2 else -1) if says else -t * 300
            one.z = 5 * abs((t * 5) % 2 - 1) if says else 0
            yield
        if not one.gone:
            one.remove()

    # ---- one big screen, six places

    def scene_in(self, n):
        """who's there when he comes through"""
        def put(picture, x, y, **more):
            self.props.append(Actor(picture, x, y, **more))
            return self.props[-1]
        if n == 0:
            self.a, self.b = put("boy-gray-jersey", 190, 214, face="south"), put("girl-braids", 470, 214, face="south")
            self.ball = put("basketball", 470, 214.2, z=15, shadow=False)     # she holds it with both hands
        elif n == 1:
            self.a = put("cook", 130, 236, face="east")
            self.pans = [put("pan", 230 + 62 * k, 120, shadow=False, angle=180) for k in range(5)]
        elif n == 2:
            self.gulls = [put("gull-standing", 150 + 70 * k, 214 + k % 2 * 8) for k in range(4)]
        elif n == 3:
            self.a, self.b = put("girl-red-braids", 236, 172, face="east"), put("boy-knit-hat", 420, 172, face="west")
        elif n == 5:
            self.a = put("tuba-boy", 160, 206)

    def scene_goes(self, n):
        """and what happens to them"""
        if n == 0:
            yield 0.45
            for one in (self.a, self.b):
                one.hop(14)
            self.b.say("Hey!", 1.2)
            for x, seconds, high in ((424, 0.5, 74), (388, 0.38, 30), (366, 0.26, 12)):         # and now she doesn't
                yield self.ball.toss(x, 226, seconds, high)
                if self.ball.gone:
                    return
                self.sound("ball")
        elif n == 1:
            self.a.say("My pans!", 1.4)
            for pan in self.pans:
                self.run(self.drops(pan))
                yield 0.13
        elif n == 2:
            for gull in self.gulls:
                gull.picture = "gull"
                gull.glide(gull.x + random.randint(60, 200), -30, 1.1)
            self.sound("wings")
            yield 0.1
        elif n == 3:
            yield 0.3
            self.b.say("That's not in the play.", 1.6)
            self.a.face = "west"
        elif n == 4:                                                 # right into the hot water
            yield 0.52
            self.sound("splash_big")
            self.shake(4)
            self.burst("drops", (320, 226), 16)
            crown = Actor("crown0", 320, 252, layer="air", shadow=False)
            self.props.append(crown)
            for k, seconds in ((1, 0.06), (2, 0.06), (3, 0.16), (2, 0.09), (1, 0.09), (0, 0.1)):
                yield seconds
                crown.picture = "crown%d" % k
            crown.remove()
        elif n == 5:
            yield 0.5
            self.a.hop(8)
            yield 0.9

    def drops(self, pan):
        yield pan.glide(pan.x + 6, 238, 0.34)
        if not pan.gone:
            self.sound("metal")
            pan.hop(12)

    def steals(self):
        """it all starts with a dog on the desk"""
        self.show(0)
        self.scene_in(0)
        dog = self.dog = Actor("midsit", 236, 377, z=110, layer="front", shadow=False)
        self.crew[1].say("Hey, our microphone!", 1.8)
        dog.hop(10)
        yield 0.7
        dog.picture = "midduck"
        self.sound("bark")
        yield 0.35
        self.sound("whoosh")
        for k, size in enumerate(("mid", "mid", "big", "big")):
            dog.picture = size + "0"
            yield dog.toss(236 + (k + 1) * 21, 377 - (k + 1) * 9, 0.09, 0, (128, 150, 142, 105)[k])
        dog.remove()

    def one(self, n):
        """he runs in where he came from, right through, and out where he goes next. then it's Thor's turn"""
        ground, comes, goes = PLACES[n]
        a, b = WAY[comes], WAY[goes]
        x0, y0 = 320 - a[0] * 400, ground - a[1] * 260
        if n:
            self.show(n)
            self.scene_in(n)
        else:
            x0, y0 = 320, ground - 40                                # he comes from the desk
        self.cut, self.go = None, None
        dog = self.dog = Actor("big0", x0, y0, layer="air", shadow=False, flip=a[0] < 0)
        dog.y, dog.z = ground, ground - y0
        self.run(self.scene_goes(n))
        t, along = 0, 1.0
        while t < along:
            t += 1 / 60
            k = t / along
            dog.x = x0 + ((320 if n else 366) - x0) * k
            dog.z = (ground - y0) * (1 - min(1, k * 1.7)) ** 2
            dog.picture = "big0" if dog.z > 4 else "big" + str(int(self.time * 17) % 8)
            yield
        dog.flip = b[0] < 0 if b[0] else dog.flip
        dog.picture = "bigduck"
        dog.angle = {"up": -24, "down": 14}.get(goes, 0) * (-1 if dog.flip else 1)
        self.go = goes
        self.run(self.blink(goes))
        # he waits with the microphone, and the key hangs over him. the first time he waits really long
        t, most = 0, 8 if not n else 3.2 + 0.6 * self.ease
        while t < most and (self.cut != goes or t < 0.2):
            t += 1 / 60
            self.tip.x, self.tip.y = dog.x, ground - 104
            if self.pointing:                                        # with the mouse it hangs where he has to click
                self.tip.x, self.tip.y = 320 + b[0] * 225, 155 + b[1] * (75 if b[1] > 0 else 70)
            self.tip.show("click" if self.pointing else goes, "Follow")
            dog.angle = ({"up": -24, "down": 14}.get(goes, 0) + (4 if int(t * 10) % 2 else 0)) * (-1 if dog.flip else 1)
            yield
        self.tip.show()
        t, x0 = 0, dog.x
        while t < (0.2 if self.cut == goes else 0.42):               # whoever goes with him sees him leap and is there
            t += 1 / 60
            k = t / 0.42
            dog.picture = "big0"
            dog.x = x0 + b[0] * 420 * k
            dog.z = 40 * 4 * k * (1 - k) if b[0] else -b[1] * 330 * k * (k if b[1] > 0 else 1)
            dog.angle = {"up": -30, "down": 26}.get(goes, 0) * (-1 if dog.flip else 1)
            yield
        self.hops += 1
        if self.cut == goes:
            self.caught()
            self.sound("switch")
        else:
            self.missed()
        self.arrow.alpha = 0
        self.go = None

    def blink(self, go):
        """a golden arrow at the edge shows where he goes"""
        t = 0
        self.point_to(go, 320, TOP + TALL / 2, WIDE / 2 - 24, TALL / 2 - 22)
        while self.go == go:
            t += 1 / 60
            self.arrow.alpha = 1 if int(t * 5) % 2 == 0 else 0.65
            yield
        self.arrow.alpha = 0

    # ---- four, nine and thirty

    def chase(self, part, last=False):
        cols, rows, size, start, slow, fast, jumps = part
        self.lay(cols, rows, size)
        self.cell = self.on = start
        self.light()
        x, foot = self.middle(start)
        self.corners.x, self.corners.y = x, foot + (12 if cols < 6 else 7) - TALL / rows / 2
        self.dog = Actor(size + "0", x, foot, shadow=False)
        self.last, self.k, self.late, self.stops = last, 0, 0, False
        self.most = (12 if cols == 2 else 4 if last else 8) + (self.ease if cols > 2 else 0)      # so many beats he waits altogether, or the show never ends
        self.call("Keep the lit screen on the dog")
        if last:
            self.lit(0).tint = DIM
        self.pace = slow
        self.first = self.landed = int(self.beat) + 1
        self.jumps = jumps
        end = jumps[-1][0]
        while self.k < len(jumps):
            if cols == 3 and self.k == 8 and len(self.props) == 0:
                self.run(self.crosses("goose_small", 1, 3.4, "Honk"))
            if cols == 6 and not last and self.k == 24 and len(self.props) == 1:
                self.run(self.crosses("turkey_tiny", 4, 4.5))
            self.pace = (slow + (fast - slow) * self.k / len(jumps)) * self.calm
            yield
        yield self.until(lambda: self.beat - self.first - self.late > end + 0.9)
        self.jumps = []
        self.tip.show()

    def power_out(self):
        """bzzt, and then the whole school comes on, one place after the other, from where he sits"""
        self.sound("breaker")
        self.shake(5, 0.4)
        self.clear()
        self.frame_it(-400, -400, 10, 10)
        self.glow.alpha = 0
        self.darkness = 0.9
        yield 0.9
        self.darkness = 0
        self.cols, self.rows, self.size = 6, 5, "tiny"
        self.wall = Actor("wall_dark", 320, 1, z=-(TOP + TALL - 1), layer="floor", shadow=False, tint="#30303c")
        x, foot = self.middle((0, 4))
        self.dog = Actor("tinysit", x, foot, shadow=False)
        self.glow.alpha = 0.5
        for far in range(10):
            for c in range(6):
                r = 4 - (far - c)
                if 0 <= r < 5:
                    self.lit(r * 6 + c).pop(1.12)
            self.sound("switch")
            yield 0.13
        yield 1.1

    def sunrise(self):
        """the ones he missed come on too, the whole school is awake, and then the wall is one window"""
        self.jumps = []
        self.corners.color = GOOD
        self.call()
        for one in self.stays:
            one.tint = None
        have = [one.n for one in self.stays]
        late = [n for n in range(30) if n not in have]
        for m, n in enumerate(late):
            self.lit(n).pop(1.1)
            if m % 3 == 0:
                self.sound("switch")
            yield 0.05
        self.frame_it(-400, -400, 10, 10)
        yield 1.1                                                        # thirty places, and in every one of them it's morning
        yield 0.5
        self.sky = Actor("sunrise", 320, 4, z=4 - TOP - TALL, layer="floor", shadow=False, alpha=0, tint=HOURS[0])
        self.table = Actor("news_desk", 180, 8, z=8 - 250, layer="floor", shadow=False, alpha=0, tint=HOURS[0])
        self.shine("#ffc878")
        frame = Actor("frame", 320, 2, z=-(TOP + TALL - 2), layer="air", shadow=False, alpha=0)
        self.props.append(frame)
        self.falls = 480
        t = 0
        while t < 1:
            t += 1 / 60
            self.sky.alpha = self.table.alpha = frame.alpha = min(1, t)
            self.glow.alpha = 0.5 + 0.5 * t
            yield
        for one in self.stays + self.moving + [self.wall]:               # nobody sees the small screens any more
            one.remove()
        self.stays, self.moving = [], []
        self.light_in = Actor("morning_light", 320, 342, layer="air", shadow=False, alpha=0)
        # he jumps out of the wall onto the desk, and gives the microphone back
        x, up = self.dog.x, 377 - self.dog.y + self.dog.z
        self.dog.remove()
        dog = self.dog = Actor("tiny0", x, 377, z=up, layer="front", shadow=False, flip=x > 236)
        self.sound("bark")
        for n, size in enumerate(("tiny", "small", "mid", "mid", "mid"), 1):
            u = n / 5
            dog.picture = size + str(n)
            yield dog.toss(x + (236 - x) * u, 377, 0.12, 0, up + (112 - up) * u + 180 * u * (1 - u))
        dog.picture = "midsit"
        dog.flip = False
        self.sound("drop")
        mic = Actor("gold_mic", 250, 379, z=160, layer="front", shadow=False)
        self.run(self.warms())
        yield mic.toss(330, 379, 0.45, 40, 122)
        self.sound("catch")
        self.thor.hop(10)
        yield 0.55
        # four years behind the camera, and now he jumps right into the picture
        mic.remove()
        self.phones.remove()
        self.up = True
        self.sound("whoosh")
        yield self.thor.toss(182, 380, 0.5, 46, 380 - 210)
        self.thor.remove()
        self.sound("drop")
        thor = self.thor = self.stands("thor", 182, 210, 6)
        thor.hop(8)
        self.stands("gold_mic", 213, 215, 8.1)
        yield dog.toss(112, 377, 0.42, 40, 377 - 238)
        dog.remove()
        dog = self.dog = self.stands("bigsit", 112, 240, 5.5)
        self.sound("bark")
        dog.hop(8)
        yield 0.3
        good = self.got >= self.goals[0]
        hour = 0
        for n, one in enumerate(FRIENDS):
            self.after(0.24 * n, self.comes, *one)
        for name, x, foot in ((("say_good", 92, 80), ("say_morning", 146, 128)) if good else (("say_woof", 104, 100),)) + (("say_bonney", 498, 80), ("say_lake", 498, 124)):
            word = Actor(name, x, 5, z=5 - foot, layer="floor", shadow=False)
            word.pop(1.35)
            if name == "say_woof":                                       # nobody asked the dog
                self.sound("bark")
                dog.hop(14)
            elif not thor.playing:
                thor.play("shout", again=True)
            hour += 1 if good or name != "say_woof" else 2
            for thing in [self.sky, self.table] + self.cast:
                thing.tint = HOURS[hour]
            self.shake(3)
            yield 0.52
        thor.stop()
        self.sound("crowd")
        self.burst("confetti", (320, 60), 34)
        for one in self.crew + [one for one in self.cast if one.picture not in ("bigsit", "gold_mic")]:
            self.run(self.cheers(one))
        # and the goose thinks that she's in the show too
        goose = self.stands("goose_small", 700, 90, 5.7)
        goose.flip = True
        self.sound("flock")
        for k in range(48):
            u = soft(k / 47)
            goose.x, goose.z = 700 - 456 * u, 5.7 - 90 - 122 * u * u
            goose.angle = 6 * (1 if k // 4 % 2 else -1)
            yield
        goose.picture, goose.angle = "goose", 0
        goose.hop(6)
        self.sound("tap")

    def stands(self, picture, x, foot, order, **more):
        """somebody in the last picture. foot is where they stand, order says who's in front of whom"""
        one = Actor(picture, x, order, z=order - foot, layer="floor", shadow=False, tint=self.sky.tint, **more)
        self.cast.append(one)
        return one

    def comes(self, name, x, foot, from_):
        """the ones from the screens run in, and everybody brings what they had in their hands"""
        parts = [self.stands(name, from_, foot, 9 + foot / 1000, alpha=0)]
        one = parts[0]
        if name in ("girl-rain-jacket", "girl-braids"):
            parts.append(Actor("corndog" if name == "girl-rain-jacket" else "basketball", shadow=False))
            parts[1].alpha = 0
            one.attach(parts[1], 17 if name == "girl-rain-jacket" else 0, -26 if name == "girl-rain-jacket" else -15)
        self.run(self.shows(parts))
        yield one.glide(x, one.y, 0.9)
        one.face = "south"

    def shows(self, parts):
        """they come in at the edge of the picture and not through the wall next to it"""
        for k in range(1, 11):
            for one in parts:
                one.alpha = k / 10
            yield

    def warms(self):
        """the first sun of the day falls into the dark room"""
        for t in range(40):
            self.light_in.alpha = t / 40
            yield

    def cheers(self, one):
        for _ in range(5):
            one.hop(9)
            yield random.uniform(0.3, 0.42)

    def demo(self):
        while True:
            yield self.until(lambda: self.go)
            yield 0.4
            yield self.tap(self.go or "right")
            yield 0.3

    def play(self):
        yield from self.steals()
        self.count()
        self.call("Go where the dog goes", "1 point for every jump you follow")
        for n in range(6):
            yield from self.one(n)
        self.arrow.alpha = 0
        self.sound("breaker")
        yield from self.chase(FOUR)
        self.sound("breaker")
        yield from self.chase(NINE)
        yield from self.power_out()
        yield from self.chase(WALL)
        yield from self.chase(LAST, last=True)
        yield from self.sunrise()
        yield 2.6
        self.finish("Good morning!", "The dog was on the air for %d of %d jumps." % (self.got, JUMPS))
