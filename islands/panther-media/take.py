"""Year 1. A chase in one single take. He walks backwards with the camera, the girl has to stay in the picture, and the sun won't wait."""
import math
import random

from minigame import Actor, Game, KeyPlate, Line, clamp, people, pictures

FANS = people("boy-knit-hat boy-teal-shirt girl-headscarf boy-backpack girl-curls cook baker girl-goggles boy-letterman")
GIRL = "girl-rain-jacket"
people(GIRL)
# two pictures of every moment for the film at the end, and then five for what can go wrong
CLIPS = "box nets barrel donuts boats sunset halves bump dark glitter glass moon down wet near far cap".split()
pictures("film.png", 300, 158, ["film-%s-%d" % (name, k) for name in CLIPS for k in (0, 1)])
# who sits in front of the sail, from behind, and how they look around
SEATS = "a b c d e f g h i".split()
pictures("seats.png", 50, 72, ["%s-%s" % (who, way) for who in SEATS for way in ("back", "left", "right", "front")])
pictures("film_camera.png", 52, 49, "camera-off camera-on")
# the humps when he's torn, with cotton coming out, and they sit where the whole ones do
pictures("hump_back.png", 241, 142, ["hump-back"], whole=True)
pictures("hump_front.png", 241, 142, ["hump-front"], whole=True)
# the sun, and the clouds of the sky once more, so it can go down behind them. the light on the water glitters in four pictures
pictures("sunlight.png", 180, 180, ["sunlight"], whole=True)
pictures("front_red.png", 180, 131, ["front_red"], whole=True)
pictures("front_wine.png", 180, 131, ["front_wine"], whole=True)
pictures("hills_red.png", 688, 18, ["hills_red"], whole=True)
LIGHTS = ("red", "wine", "night")
UNDER = ("night", "wine", "red")          # the next light already lies under the one before
for light in LIGHTS:
    pictures("shine_%s.png" % light, 184, 194, ["shine-%s-%d" % (light, k) for k in range(4)], whole=True)
# the sea is six strips, and the closer one is the faster it goes by: its top, and how much it moves
SEA = ((134, 0), (158, 0.13), (176, 0.26), (194, 0.42), (222, 0.63), (267, 0.9))
HUES = {"red": None, "wine": "#d8b4d2", "night": "#8d93c4"}     # what the light does to the pier
LANES = (246, 266, 286)                              # the three ways over the pier, and the girl runs in the middle one
MIDDLE, BACK, DECK = 266, 212, 206                   # where she runs, where the wagons stand, where the planks begin
ROOM, WIDE, TALL, CENTER = 173, 102, 120, 210        # the picture of his camera: how far in front of him, how big, how far down
AIR, HIGH = 0.7, 40                                 # how long he's up, and how high
MOMENT, ENOUGH = 7.8, 0.66                           # how long a moment is, and how much of it she has to be in the picture
GOLD, RED = "#ffd98a", "#d8553d"
BAR = 30                                             # half of how long the bar over the corners is
DUSK, DARK = 0.16, 0.66                               # when the sun is low, and when it's gone
BOATS = ("boat1", "boat2", "boat3")
# the dragon is four parts, and there's somebody under each one. so far behind the head it is
PARTS = (("dragon_tail", -278), ("dragon_hump", -197), ("dragon_hump", -105), ("dragon_head", 0))
HANGS = 22                                           # how far over the floor the cloth ends
SHY = "#b79a9c"                                      # whoever only watches is a little darker than the ones who run
WAGONS = ("pier1", "pier2", "pier3", "pier4")
LONG = {"pier1": 160, "pier2": 148, "pier3": 135, "pier4": 110, "pier5": 35}
CREW = people("girl-goggles boy-blond-letterman")          # they only wanted to bring a window home
LEGS = people("boy-red-hair boy-teal-sweater boy-green-hoodie boy-gray-jersey")
# how fast everybody runs, what lies around, and what else happens
MOMENTS = [
    (150, None, None), (162, "boxes", None), (174, "nets", None), (184, None, "donuts"),
    (194, None, "boat_trip"), (206, None, None), (216, None, "halves"), (226, "both", None),
    (236, "both", "dark"), (248, "two", None), (280, "both", "lights"), (284, None, "leap"),
]
# so many seconds lie between two things: he gets time to look at her again
PAUSE = {"boxes": (2.3, 2.9), "nets": (2.2, 2.7), "both": (1.9, 2.4), "two": (1.7, 2.1)}
LATE, SEES = 0.95, 1.7                                # a jump counts this early, and the key hangs there so long before
# where the sun stands: seconds, and how far down
SUN, SUNK = 220, ((0, 78), (31, 102), (39, 112), (47, 126), (62, 174))


class Take(Game):
    title = "One Take"
    how = "You film a chase, and you walk backwards. Keep the girl inside the corners until the small bar is full, and don't trip over what's behind you."
    controls = [("arrows", "walk, also around things"), ("space", "jump"), ("mouse", "walks there, and a click jumps")]
    arrows_by = "mouse"
    sign = "left"
    backs = [("sky_" + light, -42, 0) for light in UNDER] + [("sea%d_%s" % (n, light), SEA[n][0], SEA[n][1]) for light in UNDER for n in range(6)]
    bounds = (0, 240, 40000, 290)
    windows = ((-30, -50, 700, 201),)                   # the sky over the hills, the moon comes up in there
    goals = (5, 9, 12)
    moves = []
    sounds_like = "school"

    def start(self):
        self.v, self.fast, self.far, self.edge = 0, 0, 0, -60          # how fast, how far, and where the way ends so far
        self.tx, self.ty, self.tz, self.lane = 410, MIDDLE, 0, 1       # Thor, counted from the left edge of the screen
        self.hx, self.want = 237, 237                                  # the girl, and where she wants to be
        self.air, self.long, self.down, self.wet, self.safe = None, AIR, 0, 0, 0
        self.used, self.stage, self.kind, self.next = None, 0, None, 0
        self.rolling, self.film, self.filmed, self.why = False, 0, [], {}
        self.holes, self.place, self.lies, self.fans, self.foam, self.lamps = [], [], [], [], [], []
        self.boats, self.ends, self.phase, self.hue = 0, None, "run", None
        self.calm, self.sore, self.guests = 0, 0, []                   # until when nothing new comes, how often he fell lately, who carries the glass
        self.sun = Actor("sunlight", 0, 0.1, layer="behind", shadow=False, shines=230)
        self.veils = [Actor("front_" + light, 0, 0.12 - n / 100, z=-151, layer="behind", shadow=False) for n, light in enumerate(LIGHTS[:2])]
        self.ridge = Actor("hills_red", 0, 0.14, z=-151.8, layer="behind", shadow=False)
        self.path = [Actor("shine-%s-0" % light, 0, 0.4 + n / 10, z=n / 10 - 341.6, layer="floor", shadow=False, alpha=0 if n else 1) for n, light in enumerate(LIGHTS)]
        self.waves = [Actor("wave_red", 0, 2.5, z=-339.5, layer="floor", shadow=False) for _ in range(2)]
        self.ships, self.docked, self.hung = [], 0, 0
        self.rope = [Actor("rope", 0, 311, shadow=False) for i in range(4)]
        self.thor = Actor("thor", 0, 0, face="west")
        self.girl = Actor(GIRL, 0, 0, face="east")
        self.corndog = Actor("corndog", 0, 0, shadow=False)
        self.girl.attach(self.corndog, 17, -26)
        self.film_camera, self.bob, self.low, self.shown = Actor("camera-on", 0, 0, shadow=False), 0, 0, 0
        self.legs = [Actor(name, -400, 0, face="east", stride=70) for name in LEGS]
        self.dragon = [Actor(name, -400, 0, shadow=False) for name, back in PARTS]
        self.jaw = Actor("dragon_jaw", joint=(10, 3), shadow=False)
        self.lid = Actor("dragon_lid", shadow=False, alpha=0)
        self.dragon[3].attach(self.jaw, -18, -44)
        self.dragon[3].attach(Actor("dragon_snout", shadow=False), 11, -33)
        self.dragon[3].attach(self.lid, 1, -76)
        self.loose, self.roar, self.going = None, 0, 0
        self.arms = Actor("arms", shadow=False, alpha=0, joint="left")
        self.dragon[1].attach(self.arms, 62, -74)
        self.lamp, self.red = Actor(None, 0, 0, shines=108), Actor(None, 0, 0, shines=0)
        # the four golden corners are one line, so it only has to be moved
        ease = self.ease = min(2, self.lost_rounds)                    # after a lost round everything is slower, and the picture is wider
        self.wide, self.enough = WIDE + 9 * ease, ENOUGH
        w, h, c = self.wide / 2, TALL / 2, 18
        way = [q for a in (-1, 1) for b in (-1, 1) for q in ((a * w, b * (h - c)), (a * w, b * h), (a * (w - c), b * h), None)]
        self.shade, self.corners = Line(way, "#1a0c18", 6), Line(way, GOLD, 3)
        self.good = False
        # over the corners is how much of this moment is on film. when it's full, he has it
        w = BAR + 4
        self.edges = Line([(-w, -5), (w, -5), (w, 5), (-w, 5), (-w, -5)], "#f3e3c3", 2)
        self.empty, self.full = Line([(-w, 0), (w, 0)], "#1a0c18", 10), Line([(-BAR, 0), (-BAR, 0)], GOLD, 5)
        self.tip, self.pointer = KeyPlate(None, "", self.thor), KeyPlate(None, "", self.corners, 0, -84)
        self.got, self.out, self.sun_time, self.teach, self.patience = False, 0, 0, False, 0
        self.build()
        self.puts(0)
        self.rattles = 0

    # ---- what he can do

    def press(self, key):
        if self.phase != "run":
            return
        if key == "space":
            self.jump()
        elif key in ("up", "down") and self.can():
            self.used = "keys"
            self.lane = clamp(self.lane + (1 if key == "down" else -1), 0, 2)

    def click(self, x, y, thing):
        if self.phase == "run":
            self.jump()

    def can(self):
        return self.down <= 0 and self.wet <= 0

    def jump(self):
        if self.air is None and self.can():
            self.air, self.long = 0, self.reaches()
            if self.teach:
                self.v = self.fast
            self.sound("whoosh")
        elif self.air is not None and self.air > 0.8:
            self.again = True                           # whoever presses a moment too early means the next one

    again = False

    def reaches(self):
        """How long this jump is. Whoever presses early flies a little further, so he still gets over it."""
        long, x, v = AIR, self.far + self.tx, max(100, self.fast if self.teach else self.v)
        for o in self.lies:
            if not o.big and not o.kicked and abs(o.y - self.ty) < o.deep:
                speed = o.speed - (0 if o.rolls else v)
                away = (o.x - x) / -speed
                if 0 < away < LATE:
                    long = max(long, away + 0.3)
        for a, b in self.holes:
            if x < a and (a - x) / v < LATE - 0.15:
                long = max(long, (b + 14 - x) / v)
        return min(long, 1.3)

    # ---- what comes next, and which key it takes

    def coming(self, seconds):
        """Everything that gets to him so soon: in how many seconds, how far down it is, how deep, and if it's too big for a jump."""
        x, v, out = self.far + self.tx, max(100, self.v), []
        for o in self.lies:
            if not o.kicked:
                out.append((o.x - x, o.speed - (0 if o.rolls else v), o.half + 7, o.y, o.deep, o.big))
        if self.loose and self.going:
            for back in (0, 81):
                out.append((self.loose[0] - back - self.tx, 260 if self.going > 0 else -0.8 * v, 29, self.loose[1], 12, True))
        soon = []
        for d, speed, half, y, deep, big in out:
            if abs(d) < half:
                soon.append((0, y, deep, big))
            elif d * speed < 0 and (abs(d) - half) / abs(speed) < seconds:
                soon.append(((abs(d) - half) / abs(speed), y, deep, big))
        return sorted(soon)

    def helps(self):
        """The key he needs next hangs over his head, and what it does."""
        x, v = self.far + self.tx, max(100, self.v)
        if not self.can() or self.air is not None:
            return self.tip.show()
        jump = "click" if self.used == "mouse" else "space"
        for a, b in self.holes:
            if x < a + 9 and (a - x) / v < 1.5:
                return self.tip.show(jump, "Jump", (a - x) / v < LATE - 0.2)
        soon = self.coming(SEES)
        mine = [s for s in soon if abs(s[1] - LANES[self.lane]) < s[2]]
        if mine and self.safe < 0.6:
            if not mine[0][3]:
                return self.tip.show(jump, "Jump", mine[0][0] < LATE - 0.15)
            free = [n for n in (self.lane - 1, self.lane + 1, self.lane - 2, self.lane + 2) if 0 <= n <= 2 and not any(abs(s[1] - LANES[n]) < s[2] for s in soon)]
            if free:
                return self.tip.show("down" if free[0] > self.lane else "up", "Go around")
        off = self.tx - self.hx - ROOM
        if self.good or self.out < 0.3:
            return self.tip.show()
        self.tip.show("right" if off < 0 else "left", "Back up" if off < 0 else "Go closer", self.stage < 4 or self.out > 1)

    # ---- 60 times a second

    def update(self, dt):
        if self.phase == "fly":
            return self.flying(dt)
        if self.phase == "film":
            self.camera = self.far + 5 * math.sin(0.9 * self.time)      # everybody sits on a boat
            return self.water(330)
        slow = 0.3 if self.down > 0 or self.wet > 0 else 1
        if self.teach and self.air is None and self.patience < 6:        # the first two things wait until he has pressed the key
            mine = [o for o in self.lies if not o.kicked and 0 < o.x - self.far - self.tx < 96 and abs(o.y - self.ty) < o.deep]
            if mine:
                slow, self.patience = 0.05, self.patience + dt
        self.v += (self.fast * (1 - 0.07 * self.ease) * slow - self.v) * min(1, dt * (6 if slow < 1 else 2))
        self.sun_time = min(MOMENT, self.sun_time + dt) if self.stage == 0 else self.sun_time + dt
        self.far += self.v * dt
        self.camera = self.far
        self.build()
        self.walks(dt)
        self.runs(dt)
        self.puts(dt)
        self.hits(dt)
        self.films(dt)
        self.helps()

    def walks(self, dt):
        """Thor. The arrows or the mouse, and what a jump does."""
        a = self.arrows[0]
        if a or self.arrows[1]:
            self.used = "keys"
        elif self.mouse and (self.mouse_moved or self.used == "mouse"):
            self.used = "mouse"
            a = clamp((self.mouse[0] - self.far - self.tx) / 24, -1, 1)
            if self.can():
                y = self.mouse[1]
                if abs(y - LANES[self.lane]) > 12:
                    self.lane = 0 if y < 256 else 1 if y < 276 else 2
        if self.over_water(self.far + self.tx, 130):
            self.lane = 1                               # a boat only has room for one
        self.down, self.wet, self.safe = max(0, self.down - dt), max(0, self.wet - dt), max(0, self.safe - dt)
        if self.can():
            self.tx = clamp(self.tx + a * 155 * dt, 300, 520)
            self.ty += clamp(LANES[self.lane] - self.ty, -160 * dt, 160 * dt)
        x = self.far + self.tx
        if self.air is not None:
            self.air += dt / self.long
            if self.air >= 1 and any(b - 26 < x < b for a_, b in self.holes):
                self.air = 0.985                        # the next boat is nearly there, so he makes it
            self.tz = 4 * HIGH * self.air * (1 - self.air)
            if self.air >= 1:
                self.air, self.tz = None, 0
                self.sound("drop")
                self.dips(x)
                if self.again and self.can():
                    self.again = False
                    self.jump()
        if self.air is None and self.wet <= 0 and self.over_water(x, -9):
            self.splash(x)
        if self.wet > 0:
            self.tz = max(-38, self.tz - 260 * dt)
            if self.wet < 0.1:                          # and the next boat takes him along
                end = ([b for a_, b in self.holes if b > x] + [x])[0]
                self.wet, self.air, self.safe = 0, 0, 1.2
                self.long = clamp((end + 34 - x) / max(60, self.v), 0.6, 1.6)
                self.sound("rope")

    def splash(self, x):
        self.wet, self.v, self.calm = 1.1, self.v * 0.3, self.time + 2.6
        self.tell("wet")
        self.sound("splash_big")
        self.burst("drops", (x, 262), 12)
        self.shake(3)

    def falls(self):
        self.down, self.safe, self.air, self.tz = 1.1, 3.6, None, 0
        self.sore = min(4, self.sore + 1)
        self.calm = self.time + 2.1 + 0.7 * self.sore   # what starts then needs more than a second to get here
        self.tell("down")
        self.sound("pinata")
        self.shake(5)
        self.burst("stars", self.thor, 6)
        self.girl.say(random.choice(("You tripped!", "Your camera fell over!", "Look behind you!")), 1)

    def runs(self, dt):
        """The girl and the dragon, who jump by themselves."""
        want = self.tx - 126 if self.down > 0 else self.want
        self.hx += clamp(want - self.hx, -(95 + 8 * self.stage) * dt, (95 + 8 * self.stage) * dt)

    def over_water(self, x, more=0):
        for a, b in self.holes:
            if a - more < x < b + more:
                return True
        return False

    def lift(self, x, high=30, crates=False):
        """How high somebody is at this x who jumps over the water without being told."""
        up = 0
        for a, b in self.holes:
            if a - 26 < x < b + 26:
                u = (x - a + 26) / (b - a + 52)
                up = 4 * high * u * (1 - u)
        if crates:
            for o in self.lies:
                if abs(o.y - MIDDLE) < 14 and abs(o.x - x) < 44 and o.deep < 12 and not o.kicked:
                    up = max(up, 34 * (1 - (o.x - x) * (o.x - x) / 1936))
        return up

    def ride(self, x):
        """How far down the boat is that he stands on."""
        for boat in self.place:
            if boat.boat and abs(boat.x - x) < boat.half:
                return boat.dip
        return 0

    def dips(self, x):
        for boat in self.place:
            if boat.boat and abs(boat.x - x) < boat.half:
                boat.push = 90
                self.burst("drops", (boat.x - boat.half + 8, 282), 3)

    def puts(self, dt):
        """Everybody goes to where they are."""
        t, far = self.time, self.far
        x = far + self.tx
        lying = self.down > 0
        self.thor.alpha = 0.45 if self.safe > 0 and not lying and self.wet <= 0 and int(t * 9) % 2 else 1      # nothing can hit him now
        if not lying:
            self.thor.angle = 0
        elif self.down > 0.9:
            self.thor.angle = 84
        self.thor.x, self.thor.y, self.thor.z = x, self.ty, self.tz - self.ride(x) + (4 if lying else 0)
        self.shoulders(x, self.ty + 0.1, self.thor.z, 84 if lying else 0, dt)
        gx = far + self.hx
        self.girl.x, self.girl.y, self.girl.z = gx, MIDDLE, self.lift(gx, 34, True) - self.ride(gx)
        head = self.hx - 106
        for i, (part, (name, back)) in enumerate(zip(self.dragon, PARTS)):
            if head + back < -190 and not self.loose:
                continue                                # too far left for anybody to see
            px, py = far + head + back, MIDDLE - 3 + i / 10
            if self.loose and i < 2:
                px, py = far + self.loose[0] - 81 * (1 - i), self.loose[1] + i / 10
            z = self.lift(px, 34) - self.ride(px)
            self.carries(i, px, py, z + HANGS + 5 * math.sin(t * 9 - i * 1.1), z)
        self.chews(dt)
        if self.loose:
            self.arms.angle = 9 * math.sin(6 * t) + 5 * math.sin(11 * t)
        for boat in self.place:
            if boat.boat:
                boat.push += (-boat.dip * 120 - boat.push * 6) * dt
                boat.dip += boat.push * dt
                boat.z = boat.base - boat.dip - 2 * math.sin(t * 1.7 + boat.x)
        # the corners hang in front of the camera, and when he lies on his back it films the sky
        self.corners.x = x - ROOM
        self.corners.y = CENTER - self.tz * 0.5 - (74 * min(1, self.down * 4) if lying else 0)
        self.shade.x, self.shade.y, self.shade.z = self.corners.x + 1, self.corners.y - 0.5, -1.5
        self.meter()
        self.railing(dt, self.ends is not None and self.ends < far + 640 or any(a < far + 600 and b > far + 60 for a, b in self.holes))
        for one in self.ships:
            one.x = far + one.at_ - 0.5 * far
        if self.darkness:
            self.lamp.x, self.lamp.y = self.corners.x + 10, self.corners.y + 10
            self.red.x, self.red.y, self.red.z = x - 8, self.ty, self.thor.z + 30
        self.water(SUN)

    def railing(self, dt, sea):
        """There's no rope out on the water."""
        self.low += ((48 if sea else 0) - self.low) * min(1, dt * 4)
        for i, one in enumerate(self.rope):
            x = (i * 230 - self.far * 1.35) % 920 - 140
            if x < 770:                                 # nobody sees the one that's further right
                one.x, one.z = self.far + x, -self.low

    def water(self, x):
        """The sun is the clock, the light on the sea glitters, and the closest wave runs by in front of the boats."""
        t, far, clock = self.time, self.far, self.sun_time
        self.sun.x, self.ridge.x = far + SUN, far + 320
        for one in self.veils:
            one.x = far + SUN
        for (s0, y0), (s1, y1) in zip(SUNK, SUNK[1:]):
            if s0 <= clock <= s1:
                self.sun.z = 0.1 - 90 - int(y0 + (y1 - y0) * (clock - s0) / (s1 - s0))
        for light, one in zip(LIGHTS, self.path):
            if one.alpha > 0:
                one.x, one.picture = far + x - 10, "shine-%s-%d" % (light, int(t * 7) % 4)
        for i, one in enumerate(self.waves):
            x = (840 * i - 1.15 * far) % 1680 - 420
            if x < 1080:
                one.x = far + x

    def shoulders(self, x, y, z, angle, dt):
        """The big camera sits on his shoulder, a moment behind him, because it's heavy."""
        cam = self.film_camera
        self.bob += (z - self.bob) * min(1, dt * 16)
        if angle:                                       # he lies there, and it looks up at the sky
            cam.x, cam.y, cam.z, cam.angle = x + 4, y, 26, 78
        else:                                           # on the other shoulder, so you see his face
            cam.x, cam.y, cam.z, cam.angle = x - 19, y - 0.4, self.bob + 23 + 1.5 * math.sin(self.time * 13), 2 * math.sin(self.time * 6)
        lamp = "camera-on" if self.time % 1 < 0.6 else "camera-off"
        if cam.picture != lamp:
            cam.picture = lamp

    def carries(self, i, x, y, z, feet):
        """One part of the dragon, and whoever is under it."""
        part, leg = self.dragon[i], self.legs[i]
        part.x, part.y, part.z = x, y, z
        leg.x, leg.y, leg.z = x + (-34 if i == 3 else 10 if i == 0 else 0), y - 0.5, feet

    def chews(self, dt):
        """His mouth goes open and shut while he runs, wide open when he roars, and he blinks."""
        t = self.time
        self.roar = max(0, self.roar - dt)
        self.jaw.angle = 7 if self.roar > 0 else -7 + 6 * math.sin(t * 9)
        self.lid.alpha = 1 if t % 3.1 < 0.12 or 0.3 < self.roar < 0.5 else 0

    # ---- the picture

    def runs_film(self):
        """The camera rattles as long as she's in the picture, so he hears that it's on film."""
        if self.good and self.time > self.rattles:
            self.rattles = self.time + 1
            self.sound("film")

    def films(self, dt):
        far = self.tx - self.hx - ROOM
        self.good = abs(far) < self.wide / 2 - 14 and self.can()
        self.corners.color = GOLD if self.good else RED
        self.out = 0 if self.good or not self.can() else self.out + dt
        if not self.rolling:
            return
        self.runs_film()
        self.fills(dt)
        if not self.good and self.can():
            self.tell("near" if far < 0 else "far", dt)
            if self.stage and self.shown < 2 and self.why.get("near" if far < 0 else "far", 0) > 0.3:
                self.shown += 1                         # the first two times she says it too
                self.girl.say("You're too close!" if far < 0 else "You're too far away!", 1.5)

    def fills(self, dt):
        """While she's in the picture the bar fills up, and a full one is a moment on film."""
        if self.good:
            self.film += dt
        if self.film >= self.need() and not self.got:
            self.got = True
            self.score = len([f for f in self.filmed if f is None]) + 1
            self.sound("right")
            self.float("On film!", (self.corners.x, max(54, self.corners.y - 82)), "good")          # never under the line on top
            self.corners.pop(1.15)
            if not self.teach and self.phase == "run":
                self.say_it()

    def need(self):
        return self.enough * MOMENT

    def meter(self):
        """The bar over the corners, or under them when they're up at the line on top."""
        to = -TALL / 2 - 11
        if self.corners.y + to < 56:
            to = TALL / 2 + 11
        for one, up in ((self.empty, -1.2), (self.full, 1), (self.edges, 1.2)):
            one.x, one.y, one.z = self.corners.x, self.corners.y + to, up
            one.alpha = 1 if self.rolling else 0
        to = -BAR + int(2 * BAR * min(1, self.film / self.need()))
        if self.full.points[1][0] != to:
            self.full.points = [(-BAR, 0), (to, 0)]
        self.full.color = "#fff3c4" if self.got else GOLD

    def tell(self, why, much=1):
        """Remembers what went wrong, because that's what people see at the end."""
        self.why[why] = self.why.get(why, 0) + much

    # ---- the way: planks and wagons, or water and boats

    def add(self, picture, x, bottom, order, **how):
        """Something of the place. order says what's over what."""
        how.setdefault("tint", self.hue)
        one = Actor(picture, x, order, z=order - bottom, layer="floor", shadow=False, boat=False, **how)
        self.place.append(one)
        return one

    def build(self):
        while self.edge < self.far + 800 and self.edge != self.ends:
            if self.boats > 0:
                a = self.edge
                b = a + min(72, 100 - 7 * self.boats) - 7 * min(2, self.sore)      # the first ones lie close to each other
                self.holes.append((a, b))
                self.boats -= 1
                if self.boats == 0:                     # back on the pier
                    self.edge = b
                    self.add("pier_end", b, 310, 4.2, flip=True)
                    continue
                name = BOATS[self.boats % 3]
                boat = self.add(name, b + 76, 304, 2)
                boat.boat, boat.half, boat.dip, boat.push, boat.base = True, 76, 0, 0, boat.z
                self.edge = b + 152
            else:
                name = "pier5" if self.since_mast > 1 and random.random() < 0.6 else random.choice([w for w in WAGONS if w not in self.last_two])
                self.since_mast = 0 if name == "pier5" else self.since_mast + 1
                if name != "pier5":
                    self.last_two = (self.last_two[1], name)
                    self.customer(self.edge + LONG[name] / 2)
                self.add(name, self.edge + LONG[name] / 2, 310, 3 + (self.edge % 97) / 100, flip=name != "pier5" and random.random() < 0.4, shines=0 if name == "pier5" else 62)
                self.edge += LONG[name]
                self.hung = max(self.hung, self.edge - 400)
                while self.hung + 234 < self.edge:
                    self.lamps.append(self.add("lamps", self.hung + 117, 100, 5, tint=None if self.lit else "#6a5866", shines=120 if self.lit else 0))
                    self.hung += 234
        while not self.boats and self.docked - 0.5 * self.far < 1100:
            ship = self.add("ships", 0, 218, 0.8)
            ship.at_ = max(self.docked, 0.5 * self.far + (760 if self.docked else 0)) + 344
            self.docked = ship.at_ + 344
            self.ships.append(ship)
        for one in list(self.place):
            if one.x < self.far - (360 if one in self.ships else 200):
                self.place.remove(one)
                one.remove()
                for some in (self.lamps, self.ships):
                    if one in some:
                        some.remove(one)
        while self.holes and self.holes[0][1] < self.far - 500:
            self.holes.pop(0)

    def customer(self, x):
        if random.random() < 0.35:
            self.fans.append(Actor("gull-standing", x + random.randint(-30, 30), BACK + 6, z=random.choice((82, 84)), near=False, shadow=False, flip=random.random() < 0.5))
        if random.random() < (1 if self.stage > 8 else 0.75):       # when the lamps go on somebody has to be there
            self.fans.append(Actor(random.choice(FANS), x + random.randint(-26, 26), BACK + 7, face="north", near=False, tint=SHY))
        elif not self.dogs or x > self.dogs[-1] + 900:  # a white dog waits for something to fall down
            self.dogs = (x,)
            self.fans.append(Actor("dog_white", x, BACK + 9, near=False, tint="#e6cfc4"))

    last_two, since_mast, dogs = (None, None), 1, ()

    # ---- what lies around, and what happens to it

    def hits(self, dt):
        far, tx = self.far, self.tx
        if self.kind and not self.loose and far > self.next and self.time > self.calm and self.edge > far + 700:
            self.lays()
        for o in list(self.lies):
            o.x += (o.speed + (self.v if o.rolls and not o.kicked else 0)) * dt
            here = o.x - far
            if here < -90 or here > 760 and (o.rolls or o.kicked):          # what's still ahead of him stays, no matter how far
                self.lies.remove(o)
                o.remove()
                continue
            if o.kicked:
                continue
            if o.rolls and self.over_water(o.x, -8):    # a donut can't swim
                o.kicked = True
                self.run(self.sinks(o))
            elif o.speed == 0 and here < self.hx - 84:        # the dragon doesn't stop for a crate
                self.kick(o)
            elif self.can() and self.safe <= 0 and self.tz < (90 if o.big else 8) and abs(here - tx) < o.half + 7 and abs(o.y - self.ty) < o.deep:
                self.falls()
                if o.speed == 0:
                    o.wiggle()
        if self.loose and self.can() and self.safe <= 0 and abs(self.loose[1] - self.ty) < 12:
            if min(abs(self.loose[0] - tx), abs(self.loose[0] - 81 - tx)) < 29:
                self.falls()
        for fan in list(self.fans):
            here = fan.x - far
            if here < -60:
                self.fans.remove(fan)
                fan.remove()
            elif here < self.hx + 30 and not fan.near:
                fan.near = True
                if fan.picture == "gull-standing":
                    self.run(self.leaves(fan))
                    continue
                if fan.picture == "dog_white":
                    self.sound("pop")
                else:
                    fan.face = "south"
                fan.hop(14)

    def leaves(self, gull):
        """The dragon comes, and the gull has seen enough."""
        self.sound("flock")
        up, side = 60, random.uniform(0.5, 1.1) * self.v + 60
        while not gull.gone and gull.z < 330:
            if gull.picture != "goose":
                gull.picture = "gull-flap" if self.time * 9 % 2 < 1 else "gull"
            up += 150 * self.dt
            gull.z += up * self.dt
            gull.x += side * self.dt
            yield

    def kick(self, o):
        o.kicked = True
        o.speed = self.v * random.uniform(0.1, 0.35)                       # up and away over his back, so nothing stays in the picture
        o.stop()
        self.run(self.tumbles(o))
        self.burst("dust", (o.x, o.y - 8), 4)

    def sinks(self, o):
        up = 90
        while o.z > -26:
            up -= 620 * self.dt
            o.z += up * self.dt
            yield
        self.sound("plop")
        self.burst("drops", (o.x, 288), 7)
        if o in self.lies:
            self.lies.remove(o)
        o.remove()

    def tumbles(self, o):
        o.turn(random.choice((-320, 260)), 0.7)
        up = random.uniform(250, 330)
        while not o.gone and o.z > -80:
            up -= 520 * self.dt
            o.z += up * self.dt
            yield

    def lay(self, picture, lane, x=None, half=15, speed=0, big=False, deep=11):
        """Puts something behind him. He can jump over what's low, and he has to go around what's big."""
        one = Actor(picture, self.far + 720 if x is None else x, LANES[lane], half=half, speed=speed, big=big, deep=deep, kicked=False)
        self.lies.append(one)
        return one

    def lays(self):
        """The next things behind him. Never so many that there's no way through."""
        lane = self.lane if random.random() < 0.75 else random.randint(0, 2)
        what = self.kind
        if what in ("both", "two"):                     # never the same thing twice in a row
            self.turn = not self.turn
            what = "nets" if self.turn else what
        if what == "nets":                              # the net lies over the whole pier, so there's only one way
            for n in range(3):
                self.lay("nets", n, self.far + 720 + 5 * n)
        else:
            self.bigs(lane)
            if what == "two":
                self.bigs((lane + random.choice((1, 2))) % 3, random.randint(-8, 8))
        if self.sore > 1 and self.girl.bubble is None:  # whoever keeps falling gets more time, and she tells him
            self.girl.say("Jump!" if what == "nets" else "Behind you!", 1.1)
        self.next = self.far + self.v * random.uniform(*PAUSE[self.kind]) * (1 + 0.15 * self.ease + 0.16 * max(0, self.sore - 1))

    turn = False

    def bigs(self, lane, more=0):
        picture = random.choice(("box_big", "barrel_big"))
        self.lay(picture, lane, self.far + 720 + more, 20 if picture == "box_big" else 17, big=True)

    def lesson(self):
        """One thing after the other: the picture, what he goes around, and what he jumps over. It only goes on when he has done it."""
        self.teach = True
        self.call("Keep the girl inside the corners", "The corners are what your camera sees")
        if not self.demos:
            self.want = self.hx - 82
        yield self.until(lambda: self.out > 0.3, 2)
        since = self.time
        inside = 0
        while inside < 0.7 and self.time < since + 6:
            inside = inside + self.dt if self.good else 0
            yield
        self.rolling = True
        for what, sub, lanes, shout in (("Go around the crate", "The arrows up and down change your lane", 1, "Behind you!"), ("Jump over the net", "Space or a click is a jump", 3, "Jump!")):
            self.call(what, sub)
            self.patience = 0
            self.girl.say(shout, 1.4)
            x = self.far + 680
            first = self.lay("box_big", self.lane, x, 24, big=True) if lanes == 1 else [self.lay("nets", n, x + 5 * n) for n in range(3)][0]
            yield self.until(lambda: first.gone or first.x < self.far + self.tx - 34, 12)
        self.teach = False
        self.call("Keep the girl inside the corners", "When the bar over them is full, it's on film")
        yield self.until(lambda: self.got, 4)

    # ---- the round

    def demo(self):
        """Whoever plays behind the start card does it right. She runs off, he goes along, and he looks behind himself."""
        self.demos = True
        self.tx, self.hx, self.want = 516, 343, 343     # further right, or the card would be in front of the dragon
        self.run(self.teases())
        end = self.time + 40
        while self.time < end:
            far = self.tx - self.hx - ROOM
            coming = [o for o in self.lies if not o.kicked and 0 < o.x - self.far - self.tx < 125 and abs(o.y - LANES[self.lane]) < 12]
            if coming and coming[0].big:
                yield self.tap("down" if self.lane == 0 else "up")
                yield 0.4
            elif coming and coming[0].x - self.far - self.tx < 70:
                yield self.tap("space")
                yield 0.5
            elif abs(far) > 26:
                yield self.hold("left" if far > 0 else "right", clamp(abs(far) / 155, 0.1, 0.5))
            else:
                yield 0.05

    demos = False

    def teases(self):
        yield 2.6
        for k in range(12):
            self.want = 343 - 58 * (k % 2 == 0)
            yield 2.7

    def play(self):
        self.say_it()
        for light in LIGHTS[1:]:                        # nobody sees them under the first one, so nobody has to draw them
            self.fades(light, 0, 0)
        clap = Actor("clapper", self.far + self.tx - 60, 196, layer="air", shadow=False)
        clap.pop(1.3)
        yield 0.7
        self.sound("board")
        clap.pop(1.5)
        self.shake(3)
        yield 0.35
        clap.glide(clap.x + 40, 330, 0.4)
        self.after(0.5, clap.remove)
        self.fast = MOMENTS[0][0]
        for n, (fast, kind, what) in enumerate(MOMENTS):
            self.stage, self.fast, self.kind = n, fast, kind
            self.film, self.got, self.why = 0, False, {}
            if not n:
                yield from self.lesson()
                self.cut(0)
                continue
            if n == 5:
                self.dusk("wine", 9)
                self.darkness = DUSK
            if what:
                self.run(getattr(self, what)())
            if what == "leap":
                yield self.until(lambda: self.phase != "run", 14)
                break
            end = self.time + MOMENT
            easy = (0.7 if n < 5 else 0.85 if n < 9 else 1) * (1 - 0.09 * self.ease)
            while self.time < end - 0.3:                # she's faster or slower for a while, and always so much that he has to go along
                self.want = clamp(self.tx - ROOM + random.choice((-1, 1)) * random.uniform(74, 106) * easy, 165, 345)
                yield min(random.uniform(1.7, 2.6) / easy, max(0.05, end - self.time))
            self.cut(n)
        while not self.over:
            yield 1

    def cut(self, n):
        """One moment is over. Is it on film?"""
        good = self.got
        self.sore = max(0, self.sore - 1)
        self.enough = ENOUGH if good else max(0.42, self.enough - 0.09)     # whoever keeps losing her gets it easier
        self.filmed.append(None if good else max(self.why, key=lambda w: self.why[w]) if self.why else "near")
        self.score = len([f for f in self.filmed if f is None])
        self.sound("board")
        if not good:
            self.corners.wiggle()
        if n == 11:
            self.call("Cut!", self.counts())
        elif good:
            self.say_it()
        else:
            self.call("Keep the girl inside the corners", "Hold her in there until the bar is full")

    def counts(self):
        return "%d of 12 moments %s on film" % (self.score, "is" if self.score == 1 else "are")

    def say_it(self):
        self.call("Keep the girl inside the corners", self.counts())

    # ---- what else happens on the way

    def donuts(self):
        """The dragon runs straight through the donut stand, and what was on it rolls along with them."""
        stand = self.lay("donut_stand", 1, self.far + 740, 26, big=True)
        yield self.until(lambda: stand.kicked or stand.gone, 9)
        self.sound("parts")
        self.shake(4)
        for i in range(7):
            one = Actor("donut", stand.x + random.randint(-16, 16), 262, z=30 + 8 * i)
            one.turn(500, 1.4)
            one.toss(self.far + 300 + 70 * i, 262 + 4 * i, 1.2, 90 + 12 * i)
            self.after(1.2, one.remove)
        yield 0.5
        while not any(a < self.far + 560 for a, b in self.holes):       # until the sea is there
            lane = self.lane if random.random() < 0.75 else random.randint(0, 2)
            self.lay("donut", lane, self.far - 30, 13, 185).rolls = True
            yield 1.25
            yield self.until(lambda: self.time > self.calm - 0.8)

    def boat_trip(self):
        self.boats = 8
        self.add("pier_end", self.edge, 310, 4.2)
        yield 0

    def halves(self):
        """The back half tears off. The two under it can't see a thing, so they run past everybody, and then they come right at him."""
        yield 1
        self.sound("tape")
        self.sound("cloth")
        self.freeze(0.08)
        self.shake(4)
        self.dragon[1].picture, self.dragon[2].picture, self.arms.alpha = "hump-back", "hump-front", 1
        for i in range(9):
            self.sheds(self.dragon[1 + i % 2], (-1) ** i * -60, 60 + 22 * random.random())
        self.dragon[1].say("Where's the head?", 1.6)
        self.loose = [self.hx - 303, MIDDLE]
        self.run(self.loses())
        for way in range(2):
            lane = 0 if self.lane == 2 else 2           # it runs past him, and comes back where he is
            self.going = 1
            while self.loose[0] < 790:
                self.loose[0] += 260 * self.dt
                self.loose[1] += clamp(LANES[lane] - self.loose[1], -60 * self.dt, 60 * self.dt)
                yield
            self.dragon[1].say(("Is anybody there?", "I think we're winning.")[way], 1.6)
            to, self.going = LANES[self.lane], -1
            while self.loose[0] > -190:
                self.loose[0] -= 0.8 * self.v * self.dt
                self.loose[1] += clamp(to + 5 * math.sin(2.3 * self.time) - self.loose[1], -90 * self.dt, 90 * self.dt)
                yield
        self.loose[1], self.going = MIDDLE, 0
        while self.loose[0] < self.hx - 303:
            self.loose[0] += 300 * self.dt
            yield
        self.loose = None
        self.dragon[1].picture = self.dragon[2].picture = "dragon_hump"
        self.arms.alpha = 0
        self.sound("pinata")
        self.shake(4)
        self.burst("stars", self.dragon[2], 8)
        self.dragon[3].say("There you are!", 1.4)

    def sheds(self, part, side, high):
        """A piece of cotton falls out of him."""
        tuft = Actor("tuft", part.x + side, MIDDLE + random.randint(-18, 26), z=part.z + random.randint(30, 90), shadow=False, flip=random.random() < 0.5)
        tuft.turn(random.choice((-200, 240)), 1)
        tuft.toss(tuft.x + random.uniform(-20, 0.9 * self.v), tuft.y, random.uniform(0.7, 1), high)
        self.after(1.3, tuft.remove)

    def loses(self):
        while self.loose and self.phase == "run":
            yield random.uniform(0.35, 0.6)
            if self.loose:
                k = random.randint(1, 2)
                self.sheds(self.dragon[k], 62 if k == 1 else -62, 14)

    def fades(self, light, to, seconds):
        self.fade("sky_" + light, to, seconds)
        for n in range(6):
            self.fade("sea%d_%s" % (n, light), to, seconds)

    def dusk(self, light, seconds):
        """The old light goes away, in the sky and on the water, and the next one lies under it already."""
        self.fades(light, 1, 0)
        self.fades(LIGHTS[LIGHTS.index(light) - 1], 0, seconds)
        self.run(self.turns(light, seconds))

    def turns(self, light, seconds):
        old, new = self.path[LIGHTS.index(light) - 1], self.path[LIGHTS.index(light)]
        share = 0
        while share < 1:
            share = min(1, share + self.dt / seconds)
            old.alpha, new.alpha = 1 - share, share if light == "wine" else 0
            self.veils[LIGHTS.index(light) - 1].alpha = 1 - share
            if light == "night":
                self.sun.alpha = self.ridge.alpha = 1 - share
            if share > 0.5 and self.hue != HUES[light]:
                self.hue = HUES[light]
                for one in self.place + self.ships:
                    if one.picture != "lamps":
                        one.tint = self.hue
                for one in self.waves:
                    one.picture = "wave_" + light
            yield

    def dark(self):
        """The sun is gone, and only the lamp on his camera is left. When the dragon sneezes, the glitter lights everything up."""
        self.dusk("night", 3)
        self.sun.shines = 0
        self.darkness, self.lamp.shines, self.red.shines = DARK, 112, 40
        self.girl.say("Keep going!", 1.6)
        while self.stage in (8, 9):
            yield 1.2
            self.roar = 0.6
            head = self.dragon[3]
            self.sound("firework")
            self.burst("sparks", (head.x + 40, head.y - 70), 14)
            self.darkness = 0.1
            yield 0.55
            if self.stage in (8, 9):                    # or it gets dark again when the lamps are already on
                self.darkness = DARK

    def lights(self):
        """All the lamps on the pier go on, faster than anybody can run."""
        self.darkness = 0.14
        self.lit = True
        for one in sorted(self.lamps, key=lambda lamp: lamp.x):
            one.tint, one.shines = None, 120
            self.sound("switch")
            yield 0.1
        self.sound("crowd")
        last, many = self.hx - 20, 0
        for fan in sorted(self.fans, key=lambda one: one.x):
            here = fan.x - self.far
            if fan.picture in FANS and last + 84 < here < 612 and many < 3:
                last, many = here, many + 1             # two or three of them, and only where nobody else stands in front
                fan.face = "south"
                fan.say("Ohhh!", 1.2)
        yield from self.glass()

    lit = False

    def glass(self):
        """Two people run away with a big pane of glass, across two of the three lanes. Everybody gets past it, and then a goose sits down."""
        kind, self.kind = self.kind, None
        yield 0.5
        pane = self.lay("pane", 0, self.far + 740, 30, 150, True, 22)
        pane.y = 257
        crew = self.guests = [Actor(name, pane.x, 256.5, face="east", stride=60) for name in CREW]
        goose, sits, told = None, 0, False
        while not pane.gone and self.phase == "run" and sits < 0.9:
            for one, side in zip(crew, (-42, 42)):
                one.x = pane.x + side
            if not told and pane.x - self.far < 545:
                told = True
                crew[0].say("Watch the glass!", 1.8)
            if goose is None and pane.x - self.far < 570:
                goose, since = Actor("goose_small", 0, 257.2, shadow=False, flip=True), self.time
                self.guests.append(goose)
                self.sound("flock")
            if goose:                                   # she comes down with her wings open, and then she folds them and feels at home
                u = clamp((self.time - since) / 1.1, 0, 1)
                goose.x, goose.z = pane.x + 230 * (1 - u), 75 + 125 * (1 - u) * (1 - u) + 5 * abs(math.sin(14 * self.time)) * (u < 1)
                if u >= 1:
                    if goose.picture != "goose":
                        goose.picture = "goose"
                        pane.wiggle()
                        self.sound("tap")
                    sits += self.dt
            yield
        if self.phase != "run":
            return
        if sits >= 0.9 and not pane.gone:
            self.sound("glass")
            self.shake(3)
            self.burst("sparks", (pane.x, pane.y - 44), 16)
            self.lies.remove(pane)
            pane.remove()
            self.run(self.takes_off(goose))
            crew[1].say("Really?", 1.4)
        self.kind = kind if self.stage == 10 else self.kind
        yield 2
        for one in crew[:2]:
            one.remove()

    def takes_off(self, goose):
        """She has seen enough too."""
        goose.picture, goose.flip = "goose_small", False
        up = 30
        while not goose.gone and goose.z < 330:
            up += 190 * self.dt
            goose.z += up * self.dt
            goose.x += (self.v + 70) * self.dt
            goose.angle = 7 * math.sin(16 * self.time)
            yield

    def leap(self):
        """The pier ends, and nobody stops."""
        self.ends = self.edge
        self.add("pier_end", self.edge, 310, 4.2)
        yield self.until(lambda: self.far + self.tx > self.ends - 16, 14)
        self.run(self.flight())

    # ---- the last jump, in slow motion

    def flight(self):
        self.phase, self.down, self.wet, self.air = "fly", 0, 0, None
        self.kind, self.film, self.got, self.why = None, 0, False, {}
        self.tip.show()
        self.sound("whoosh")
        self.darkness, self.lamp.shines, self.red.shines = 0.08, 0, 0
        self.moon = Actor("moonrise", self.far + 350, 0.15, z=-340, layer="behind", shadow=False, alpha=0)
        self.hills = Actor("hills_night", self.far + 320, 0.3, z=-151.7, layer="behind", shadow=False, alpha=0)
        for one in [self.sun, self.ridge] + self.veils:
            one.alpha = 0
        self.thor.alpha = 1
        self.cx, self.cy = self.tx - ROOM, CENTER
        self.since, self.from_ = self.time, (self.tx, self.hx)
        for one in self.lies + self.fans + self.guests:                   # nobody else hangs in the air out there
            one.remove()
        self.lies, self.fans, self.guests = [], [], []
        for text, target, long in (("Move the corners onto the girl", "girl", 2.3), ("Now onto the dragon", "dragon", 2.7), ("Now onto the corn dog", "corndog", 2.5)):
            self.call(text, "You all jumped off the pier" if target == "girl" else self.counts())
            if target != "girl":
                self.sound("film")
            if target == "corndog":                     # up it goes, out of her hand and right into his mouth
                x, y = self.girl.x + 18 - self.far, self.girl.y - self.girl.z - 40
                self.girl.drop(self.corndog)
                self.corndog.y = 290
                self.snack, self.threw = (x, y), self.time
            self.aimed = target
            yield long
        self.aimed = None
        self.pointer.show()
        self.cut(11)
        yield 0.4
        for one in self.dragon + [self.girl]:
            one.hush()
        self.darkness = 1
        yield 0.6
        yield from self.cinema()

    snack, aimed = None, "girl"

    def target(self):
        """Where the middle of the thing is that he should film now."""
        if self.aimed == "dragon":
            head = self.dragon[3]
            return head.x + 14, head.y - head.z - 78
        if self.aimed == "corndog":
            return self.corndog.x, self.corndog.y - self.corndog.z - 14
        return self.girl.x, self.girl.y - self.girl.z - 36

    def flying(self, dt):
        """Everybody hangs in the air in front of the moon. Now the arrows only move the picture."""
        self.far += (120 + 170 * math.exp(-1.6 * (self.time - self.since))) * dt      # the water goes on under them, and the pier stays behind
        self.camera = self.far
        t, far = self.time - self.since, self.far
        a, b = self.arrows
        if a or b:
            self.used = "keys"
            self.cx, self.cy = self.cx + a * 230 * dt, self.cy + b * 230 * dt
        elif self.mouse and (self.mouse_moved or self.used == "mouse"):
            self.used = "mouse"
            dx, dy = self.mouse[0] - far - self.cx, self.mouse[1] - self.cy
            d = max(1, math.sqrt(dx * dx + dy * dy))
            step = min(d, 330 * dt)
            self.cx, self.cy = self.cx + dx / d * step, self.cy + dy / d * step
        self.cx, self.cy = clamp(self.cx, 60, 580), clamp(self.cy, 70, 236)
        self.corners.x, self.corners.y = far + self.cx, self.cy
        self.shade.x, self.shade.y, self.shade.z = self.corners.x + 1, self.corners.y - 0.5, -1.5
        self.railing(dt, True)
        self.moon.x, self.moon.z, self.hills.x = far + 350, -340 + 192 * soft((t - 0.9) / 2.8), far + 320
        self.moon.alpha = self.hills.alpha = 1 if t > 0.9 else 0
        self.path[2].alpha = soft((t - 1.6) / 2)
        self.water(360)
        drop = max(0, t - 7.6)
        up = 62 * soft(t / 1.4) - 300 * drop * drop
        tx, hx = self.from_
        self.thor.x, self.thor.y, self.thor.z = far + tx + (566 - tx) * soft(t / 3), 262, 0.6 * up + 8 * math.sin(1.7 * t)
        self.thor.angle = 9 * math.sin(1.1 * t)
        self.shoulders(self.thor.x, 262.1, self.thor.z, 0, dt)
        self.girl.x, self.girl.y, self.girl.z = far + hx + (232 - hx) * soft(t / 3) + 12 * math.sin(0.9 * t), MIDDLE + 14, up - 20 * soft((t - 1.6) / 2) + 12 * math.sin(1.3 * t + 1)
        self.girl.angle = 10 * math.sin(1.4 * t)
        head = hx - 106 + (452 - hx) * soft((t - 1.7) / 3)
        for i, (part, (name, back)) in enumerate(zip(self.dragon, PARTS)):
            z = 1.15 * up + 13 * math.sin(1.9 * t - i * 0.9)
            self.carries(i, far + head + back, MIDDLE - 3 + i / 10, z + HANGS, z + 3 * math.sin(7 * t + 2 * i))
        if self.snack:
            u = min(1, (self.time - self.threw) / 2.2)
            head, (x, y) = self.dragon[3], self.snack
            to = head.x + 44, head.y - head.z - 44
            self.corndog.x = far + x + (to[0] - far - x) * u
            self.corndog.z = 290 - (y + (to[1] - y) * u - 4 * 86 * u * (1 - u)) - 14
            self.corndog.angle = 560 * u
            self.roar = 0.4 if u < 1 else 0
            if u >= 1 and self.corndog.alpha:
                self.corndog.alpha = 0
                self.sound("teeth_shut")
                self.dragon[3].pop(1.15)
                self.dragon[3].say("Mmmh!", 1.2)
        self.chews(dt)
        x, y = self.target()
        self.good = abs(x - far - self.cx) < 42 and abs(y - self.cy) < 48
        self.corners.color = GOLD if self.good else RED
        self.runs_film()
        self.fills(dt)
        self.meter()
        dx, dy = x - far - self.cx, y - self.cy
        if self.good or self.aimed is None:
            self.pointer.show()
        elif abs(dx) > abs(dy):
            self.pointer.show("right" if dx > 0 else "left", "This way")
        else:
            self.pointer.show("down" if dy > 0 else "up", "This way")

    # ---- the sail is the movie screen, and this is what he really filmed

    def cinema(self):
        self.phase = "film"
        for one in self.place + self.rope + self.dragon + self.legs + [self.thor, self.film_camera, self.girl, self.corners, self.shade, self.empty, self.full, self.edges, self.tip, self.pointer, self.sun, self.ridge, self.moon, self.hills, self.corndog] + self.veils:
            one.remove()
        self.place, self.fans = [], []
        far = self.far
        self.sail = Actor("sail", far + 320, 1, z=-241, layer="floor", shadow=False)
        self.heads = [Actor("%s-back" % SEATS[n % 9], far + 26 + 59 * n, 334 + 5 * (n % 2), shadow=False) for n in range(11)]
        rail = Actor("boat_rail", far + 320, 342, layer="front", shadow=False)       # they all sit in a boat
        rail.tint = HUES["night"]
        self.glow = Actor(None, far + 320, 130, shines=300)
        self.path[2].alpha, self.path[0].alpha = 0, 0.75    # and the film shines on the water
        self.sheet = Actor("film-cap-0", far + 320, 2, z=-203, layer="floor", shadow=False)
        self.call("And this is your film:")
        self.darkness = 0.5
        yield 0.9
        before = None
        for n, why in enumerate(self.filmed):
            name = "cap" if not self.score else why if why else CLIPS[n]
            again, before = name == before, name        # the same thing went wrong twice, so it's short and the other way round
            self.sheet.flip = again and not self.sheet.flip
            self.sound("shutter")
            for k in range(3 if again else 6):          # an old film shakes and flickers
                self.sheet.picture = "film-%s-%d" % (name, k % 2)
                self.sheet.alpha = 0.94 + 0.06 * (k % 3 == 0)
                self.sheet.x = far + 320 + random.randint(-1, 1)
                self.glow.shines = 292 + 14 * (k % 2)
                yield 0.11
            if why or random.random() < 0.3:            # somebody turns around and looks for him
                head = random.choice(self.heads)
                head.picture = head.picture[:2] + random.choice(("left", "right"))
        self.sound("crowd" if self.score else "groan")
        for n, head in enumerate(self.heads):
            head.picture = head.picture[:2] + "front"
            head.hop(10 + 4 * (n % 3), 0.3)
        yield 0.9
        self.finish("That was great. Now once more!" if self.score >= self.goals[1] else "Cut!", "%d of 12 moments %s on film." % (self.score, "is" if self.score == 1 else "are"))


def soft(u):
    """from 0 to 1, slow at both ends"""
    u = clamp(u, 0, 1)
    return u * u * (3 - 2 * u)
