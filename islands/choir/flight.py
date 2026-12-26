"""Choir, the second year. A piece of the stage of the PAC flies to New York, and it only stays up while somebody sings.

The choir stands in two halves. One half sings for as long as its air lasts while the other half breathes, so the song
never has a hole in it. That's how real choirs do it. Both halves together are louder, and then the stage climbs.
"""
import math
import random

from minigame import Actor, Game, Key, Line, Words, clamp, crowd, people, pictures, pitch, tune

from voices import GOLD, SINGERS, Ribbon, soft

HERE, MIDDLE, GROUND = 250, 320, 262                                # where the stage flies, where it stands before that, and where its floor is all the way down
FAST = 100                                             # that far it flies in a second
AIR, FILL, GASP = 3.0, 1.2, 1.6                        # a side sings that long, fills up again that quickly, and gasps that long
UP, SINK, DOWN = 70, 20, 95                            # how fast it goes up with both, down with one, and down with nobody
CLOSE = 14                                             # that much too high or too low is fine at a dock
BEAT = 60 / 76
pictures("sails.png", 140, 126, "limp half full", whole=True)
pictures("air.png", 150, 13, ["air%d" % n for n in range(7)], whole=True)
pictures("towers.png", 130, 290, "rock fir barn water_tower roof old_tower crane pillar", whole=True)
CAST = ["grandmother", "neighbor", "fisherman", "boy-red-hair", "girl-braids", "sister", "baker", "boy-teal-sweater", "sailor", "cousin", "cook", "girl-curls",
        "friend", "boy-backpack", "girl-goggles", "boy-teal-shirt", "dancer", "boy-black-hoodie", "girl-rain-jacket", "singer", "brother", "boy-teal-hat"]
people(" ".join(CAST))

# the little docks on the way: the second when he gets there, how high it is, how many wait, and what it stands on
DOCKS = [(16, 46, 1, "fir"), (19, 62, 1, "rock"), (22.5, 48, 2, "fir"), (26, 92, 1, "rock"), (30.5, 142, 3, "rock"), (34.5, 100, 1, "fir"),
         (38.5, 62, 2, "rock"), (42, 54, 1, "fir"), (46, 92, 2, "rock"), (50, 72, 1, "fir"),
         (54.5, 34, 1, "barn"), (58, 24, 2, "water_tower"), (62, 46, 1, "barn"), (65.5, 26, 2, "water_tower"), (69, 30, 1, "barn"),
         (73.5, 72, 2, "roof"), (77.5, 112, 2, "old_tower"), (82, 80, 1, "crane"), (86, 64, 2, "roof"),
         (91.5, 92, 1, "crane"), (96, 74, 2, "pillar"), (100.5, 100, 2, "old_tower"), (104.5, 126, 2, "pillar"), (109, 152, 3, "pillar")]
# when somebody on the way takes over the note, and everybody's air is full again
HELP = [(92, "tuba", "Bb2"), (98, "horn", "F3"), (102.5, "goose", ""), (107, "bridge", "")]
GUSTS = [(73.8, 1), (76.6, -1), (79.6, 1), (83.4, -1), (87.2, 1)]

# America the Beautiful, because it's about what they fly over: the purple mountain, the wheat, and from sea to shining sea
SONG = ("G4 G4*1.5 E4/2 E4 G4 G4*1.5 D4/2 D4 E4 F4 G4 A4 B4 G4*3 G4 G4*1.5 E4/2 E4 G4 G4*1.5 D4/2 D4 D5 C#5 D5 E5 A4 D5*3 G4 "
        "E5*1.5 E5/2 D5 C5 C5*1.5 B4/2 B4 C5 D5 B4 A4 G4 C5*3 C5 C5*1.5 A4/2 A4 C5 C5*1.5 G4/2 G4 G4 A4 C5 G4 D5 C5*3")
CHORDS = "C G G7 C C G D7 G C G G7 C F C G7 C".split()
TONES = {"C": "E4 G3 C5 C3", "G": "D4 G3 B4 G2", "G7": "F4 B3 D5 G2", "D7": "F#4 A3 C5 D3", "F": "F4 A3 C5 F2"}

# the second each part of the country begins, what it looks like and what goes by close to us
LANDS = [(12, "cloud_sea", "clouds_near"), (51, "storm_wheat", "wheat_near"), (71, "chicago_night", "lake_near"), (90, "new_york_fog", "water_near")]


class Half:
    """The left or the right half of the choir."""

    def __init__(self, game, way, key):
        self.way, self.key = way, key
        self.air, self.out, self.hic, self.quiet = AIR, 0, 0, 0
        self.sings = self.hiccups = False
        self.voices, self.last = [game.voice("aah"), game.voice("aah")], None
        self.people = []

    def sing(self, n, note, loud):
        """n is which note of the song it is. Every new one starts on its own recording, so it always sounds like a person."""
        if n != self.last:
            self.voices[0].loud = 0
            self.voices.reverse()
            self.voices[0].note = note
            self.last = n
        self.voices[0].loud = loud

    def hush(self):
        self.last = None
        for v in self.voices:
            v.loud = 0


class Dock:
    """A little wooden dock on something high. Whoever waits there wants to come along."""

    def __init__(self, second, high, many, tower):
        self.second, self.high, self.many, self.tower = second, high, many, tower
        self.x, self.top = HERE + (second - 12) * FAST, GROUND - high
        self.gone, self.hops = False, 0

    def build(self):
        self.post = Actor(self.tower, self.x, 236, z=236 - self.top - 234, shadow=False)
        self.people = []
        for i in range(self.many):
            who = Actor(random.choice(CAST), self.x - 14 + 24 * i - 8 * self.many, 237, z=237 - self.top, face="west", scale=0.75, shadow=False)
            self.people.append(who)
        return self


class Flight(Game):
    title = "All the Way to New York"
    how = "The stage only flies while somebody sings. Let one side sing while the other one breathes, and pick up everybody on the docks."
    controls = [("left", "the left side sings"), ("right", "the right side sings"), ("left right", "both at once: the stage climbs"), ("mouse", "hold it on a side, or on Thor for both")]
    goals = (16, 27, 35)
    backs = [("pac", -42, 0), ("cloud_sea", -42, 0.016), ("storm_wheat", -42, 0.016), ("storm_flash", -42, 0.016), ("chicago_night", -42, 0.016),
             ("new_york_fog", -42, 0.016), ("new_york_morning", -42, 0.016)]
    instruments = "aah ooh tuba horn cymbal-swell"
    moves = []
    called = "the concert"
    school = "In 2023 there was a concert in our theater to pay for a real choir trip to New York."

    def start(self):
        self.bounds = (0, 0, 14000, 400)
        self.hidden = False
        self.stage = Actor("flying_stage", HERE, 250, joint=(172, 136), shadow=False)
        self.sails = [Actor("limp", HERE, 250.5, joint="top", shadow=False, scale=1) for i in (0, 1)]
        self.halves = [Half(self, -1, "left"), Half(self, 1, "right")]
        self.lamps = [Actor("air6", HERE, 256, joint="middle", shadow=False) for i in (0, 1)]
        self.front = []
        for i, dx in enumerate((-142, -108, -74, -40, 40, 74, 108, 142)):
            one = Actor((SINGERS + ["boy-letterman"])[i], HERE + dx, 253, face="south", scale=0.82, shadow=False, still=True)
            one.dx, one.dz, one.n = dx, 0, i
            self.halves[i > 3].people.append(one)
            self.front.append(one)
        self.thor = Actor("thor", HERE, 254, face="south", scale=0.88, shadow=False, still=True)
        self.thor.dx, self.thor.dz, self.thor.n = 0, -1, 0
        self.front.append(self.thor)
        self.riders, self.things, self.fresh = [], [], 0
        self.high, self.fast, self.lean, self.way = 0, 0, 0, 0
        self.middle, self.sx, self.sy, self.c, self.s = MIDDLE, MIDDLE, GROUND, 1, 0
        self.flies = self.landed = self.torn = False
        self.quiet = self.cur = self.longest = 0
        self.changes, self.was, self.pushed, self.bolt, self.touched = 0, None, 0, 0, 0
        self.ribbon, self.trail = Ribbon(GOLD, 5, layer="floor"), []
        self.ribbon.glow.layer = "floor"
        self.notes, self.long = tune(SONG)
        self.hum = [[self.voice("ooh"), None] for i in range(4)]
        self.docks, self.open = [Dock(*d) for d in DOCKS], []
        self.near = []
        self.hall = crowd("hall", colors="mixed")
        # the light in the theater comes from above, and it stays there when they leave
        self.beams = [Actor("stage_beam", MIDDLE + dx, 249, z=249 - 268, alpha=0.4, shadow=False) for dx in (-104, 0, 104)]
        self.sung, self.told, self.lands, self.missed, self.now = -1, 0, 0, 0, None
        self.snow = None
        # the two keys float over their sides until he knows how to climb. the one he needs now is big
        self.keys, self.asks, self.mice, self.climbed = [Key("left"), Key("right")], (True, False), False, 0
        self.call("Hold the left side, and they sing")
        if self._acting:
            self.up_there()

    # ---- the story

    def play(self):
        if self.flies:
            return
        left, right = self.halves
        yield self.until(lambda: left.sings or right.sings)
        began = self.time
        yield self.until(lambda: self.changes or min(h.air for h in self.halves) < 1.5, 8)
        self.asks = (False, True)
        self.call("Now the right side, before their lamps go out")
        yield self.until(lambda: self.changes, 7)
        self.asks = (True, False)
        self.call("And the left side again. Never let it stop")
        yield self.until(lambda: self.changes > 1, 12 - min(9, self.time - began))
        yield from self.lift_off()
        yield self.until(lambda: self.way > 27)
        # around the top of the mountain it snows
        self.snow = Actor("snow_near", self.camera + 320, 320, layer="air", shadow=False, alpha=0)
        yield self.until(lambda: self.way > 33)
        self.run(self.goes_out(self.snow))
        self.snow = None
        yield from self.hiccups(right, "right", 41)
        yield from self.hiccups(left, "left", 50)
        self.run(self.goose_comes())
        yield self.until(lambda: self.way > 51)
        self.say_now("Stay low, there's lightning in the clouds")
        self.run(self.thunder())
        yield self.until(lambda: self.way > 71)
        self.say_now("Watch the wind, and come by the docks")
        self.run(self.windy())
        yield self.until(lambda: self.way > 90)
        self.say_now("The last climb! They're all helping you")
        for at, who, note in HELP:
            yield self.until(lambda: self.way > at)
            self.helped(who, note)
            if who == "horn":
                self.fade("new_york_morning", 1, 5)
        yield self.until(lambda: self.way > 113)
        yield from self.land()

    def lift_off(self):
        self.shake(5, 0.6)
        self.sound("hull")
        for x in (-150, -60, 50, 150):
            self.burst("dust", (self.sx + x, GROUND + 6), 8)
        yield 0.5
        self.flies = True
        self.hall.glide(self.hall.x, self.hall.y + 170, 1.6)
        for i in range(9):
            self.run(self.hat(24 + 74 * i, 262, 230 + random.randint(0, 60)))
        for beam in self.beams:
            self.run(self.goes_out(beam))
        self.new_land(0)
        self.run(self.how_to_climb())

    def how_to_climb(self):
        """The one rule everybody needs: it only goes up when both sides sing. It stays there until he has done it."""
        self.asks = (True, True)
        self.say_now("Hold it on Thor to climb. One side alone sinks slowly" if self.mice else "Hold both sides to climb. One side alone sinks slowly")
        yield self.until(lambda: self.climbed > 0.8 and self.way > 15.5, 12)
        for k in self.keys:
            k.remove()
        self.keys = []
        self.say_now("Come by the docks, they want to come along")

    def goes_out(self, thing):
        while thing.alpha > 0.02:
            thing.alpha -= 0.02
            yield 0.03
        thing.remove()

    def hat(self, x, y, up):
        """When the stage takes off, nobody in the first row keeps their hat."""
        hat = Actor("straw-hat", x, 300, z=300 - y, layer="air", shadow=False, tint=random.choice((None, "#7fb4ff", "#ff9a8a", "#9adf9a")))
        for i in range(70):
            hat.x += random.uniform(-1, 1) - 1.2
            hat.z += up / 60
            up -= 2.2
            hat.angle += 6
            yield 0.016
        hat.remove()

    def new_land(self, i):
        """The next part of the country comes in behind a bank of clouds."""
        at, name, near = LANDS[i]
        self.fade(name, 1, 1.6)
        self.fade(LANDS[i - 1][1] if i else "pac", 0, 1.6)
        # birds are only out there where the sun is, over the clouds and in the harbor
        if i in (0, 3):
            self.run(self.gulls_come_by(i + 1))
        for old in self.near:
            old.leaves = True
        for k in (0, 1):
            # every second one is turned over, so their ends fit
            one = Actor(near, self.camera + 320 + 688 * k, 346, layer="air", shadow=False, alpha=0, flip=k == 1)
            one.leaves, one.at = False, one.x
            self.near.append(one)
        self.lands = i + 1
        if i == 3:
            # the bridge is full of people, and the pier is where all this ends
            self.folks = crowd("far", rows=1, colors="mixed", x=0, y=209, wide=420)
            self.folks.layer = "floor"
            self.pier = Actor("pier", (113 - 12) * FAST + FAST + 344 - 24 - 95, 258, z=258 - 322, shadow=False)

    def hiccups(self, half, name, end):
        """The only thing that helps is the real thing: hold your breath."""
        half.hiccups, half.quiet = True, 0
        self.say_now("Hiccups on the %s! Keep them quiet for two seconds" % name)
        who = half.people[1]
        while half.hiccups and self.way < end:
            yield 1.1
            if half.hiccups:
                who.hop(16, 0.26)
                who.say("Hic!", 0.5)
                self.sound("cork_pop")
                if half.sings:
                    half.hic = 0.28
                    self.fast -= 24
        half.hiccups = False
        self.sound("chime")
        self.say_now("Come by the docks, they want to come along")
        yield self.until(lambda: self.way > end)

    def thunder(self):
        """It flashes far away, so nobody forgets what's up there."""
        while self.way < 69:
            self.flashes(0.5)
            yield random.uniform(1.6, 3.4)

    def flashes(self, seconds):
        self.fade("storm_flash", 1, 0)
        self.after(0.09, self.fade, "storm_flash", 0.2, 0)
        self.after(0.17, self.fade, "storm_flash", 1, 0)
        self.after(0.24, self.fade, "storm_flash", 0, seconds)

    def windy(self):
        for at, up in GUSTS:
            yield self.until(lambda: self.way > at - 0.6)
            self.sound("whoosh")
            for i in range(9):
                leaf = Actor("yellow-leaf", self.camera + random.randint(20, 640), 258, z=60 + random.randint(0, 150), layer="air", shadow=False)
                self.run(self.blown(leaf, up))
            yield 0.6
            self.pushed = up
            yield 1.4
            self.pushed = 0

    def blown(self, leaf, up):
        for i in range(60):
            leaf.x += 3.5
            leaf.z += 2.6 * up
            leaf.angle += 9
            yield 0.03
        leaf.remove()

    def helped(self, who, note):
        """Somebody on the way takes over the note, and everybody can breathe."""
        for h in self.halves:
            h.air, h.out = AIR, 0
        self.shake(2)
        self.burst("sparks", (self.sx, self.sy - 60), 14)
        if note:
            self.note(note, 2.4, who, 0.9)
            self.run(self.tugboat(1 if who == "tuba" else -1))
        elif who == "goose":
            self.sound("flock")
            for i in range(6):
                self.run(self.gull(i))
        else:
            self.sound("crowd")
            self.folks.wave(2)

    def tugboat(self, way):
        """It blows its horn on the right note and goes by under them."""
        boat = Actor("tugboat", self.camera + (690 if way > 0 else -60), 240, z=-28, shadow=False, flip=way > 0)
        for i in range(260):
            boat.x += FAST / 60 - way * 2.6
            if i < 150 and i % 12 == 0:
                self.burst("smoke", (boat.x - 4 * way, 222), 3)
            boat.z = -28 + 1.5 * math.sin(i / 14)
            yield 0.016
        boat.remove()

    def gulls_come_by(self, land):
        """Now and then a gull or two crosses the sky behind the stage. They go along with the view, or nobody would ever see them."""
        while True:
            yield random.uniform(2.5, 5)
            if self.lands != land or self.landed:
                return
            way, speed, began = random.choice((-1, 1)), random.randint(70, 100), self.time
            birds = [Actor("gull", self.camera - 200, 298, z=random.randint(170, 236) - 9 * i, layer="floor", shadow=False, flip=way < 0)
                     for i in range(random.choice((1, 2, 2, 3)))]
            while (self.time - began) * speed < 780:
                t = self.time - began
                for i, bird in enumerate(birds):
                    bird.x = self.camera + 320 + way * (t * speed - 350 - 32 * i)
                    # a few beats, and then they let the wind carry them
                    bird.picture = "gull-flap" if (t * 1.4 + 0.4 * i) % 1.6 < 0.7 and int(t / 0.11 + i) % 2 else "gull"
                yield 0.016
            for bird in birds:
                bird.remove()

    def gull(self, i):
        bird = Actor("gull", self.camera - 40 - 34 * abs(i - 2), 298, z=170 + 22 * i, layer="air", shadow=False, scale=0.9)
        for k in range(210):
            bird.x += FAST / 60 + 3.4
            bird.z += 1.2 * math.sin(k / 9 + i)
            bird.picture = "gull-flap" if (k // 9 + i) % 2 else "gull"
            yield 0.016
        bird.remove()

    def land(self):
        """The last note stops, everybody breathes out, and the stage comes down on a pier."""
        self.landed = True
        self.call()
        for h in self.halves:
            h.hush()
            h.sings = False
        for v in self.hum:
            v[0].loud = 0
        began, was, high = self.time, self.camera, self.high
        while self.time - began < 2:
            # it rolls out, and only then it goes down
            k = (self.time - began) / 2
            self.camera = was + FAST * 2 * (k - k * k / 2)
            self.high = high * (1 - soft(k)) + 3 * k
            yield 0.016
        self.sound("hull")
        self.shake(5)
        self.burst("dust", (self.sx - 120, self.sy + 8), 10)
        self.burst("dust", (self.sx + 120, self.sy + 8), 10)
        # the first row is there already, and their hats come down too
        hall = crowd("hall", colors="mixed")
        hall.y += 90
        hall.glide(hall.x, hall.y - 90, 0.7)
        for i in range(8):
            self.run(self.hat_down(self.camera + 30 + 78 * i, 0.4 + 0.12 * i))
        self.cheer(self.front + self.riders, 1.8)
        self.sound("crowd")
        yield 2.6
        self.finish("New York!" if self.score > 15 else "You made it to New York!", "%d people came along%s." % (self.score, ", and a goose" if "goose" in [t.picture for t in self.things] else ""),
                    "The longest you sang without a hole was %d seconds." % round(self.longest))

    def hat_down(self, x, late):
        yield late
        hat = Actor("straw-hat", x, 300, z=330, layer="air", shadow=False, tint=random.choice((None, "#7fb4ff", "#ff9a8a", "#9adf9a")))
        yield hat.glide(x, 300, 0.01)
        while hat.z > 52:
            hat.z -= 4.5
            hat.angle = 14 * math.sin(hat.z / 18)
            yield 0.016
        hat.angle = 0

    # ---- all the time

    def say_now(self, text=None):
        self.now = text or self.now
        self.call(self.now, "%d %s with you" % (self.score, "person is" if self.score == 1 else "people are") if self.score else None)

    def update(self, dt):
        if not self.hidden:
            # only the theater is there in the beginning
            self.hidden = True
            here = LANDS[0][1] if self.flies else "pac"
            for name, top, much in self.backs:
                self.fade(name, int(name == here), 0)
        if self.flies and not self.landed:
            self.way = max(12, self.way) + dt
            self.camera = (self.way - 12) * FAST
            if self.lands < len(LANDS) and self.way > LANDS[self.lands][0]:
                self.new_land(self.lands)
        if self.way > 110 and self.near and not self.near[-1].leaves:
            # the pier comes in, so there's no more water in front of it
            for one in self.near:
                one.leaves = True
        for one in list(self.near):
            one.at -= FAST * 0.45 * dt * (self.flies and not self.landed)
            one.alpha = clamp(one.alpha + (-dt if one.leaves else dt) / 1.2, 0, 1)
            if one.leaves and not one.alpha:
                self.near.remove(one)
                one.remove()
                continue
            if one.at < self.camera - 380:
                one.at += 1376
            one.x = one.at
            if self.lands > 3:
                # the water in front of us is in the fog too, until the sun comes up
                k = int(12 * clamp((self.way - 98) / 5, 0, 1)) / 12
                one.tint = "#" + "".join("%02x" % int(c + (255 - c) * k) for c in (182, 146, 190))
        if self.snow:
            self.snow.alpha = min(0.9, self.snow.alpha + dt)
            self.snow.x, self.snow.y = self.camera + 320, 310 + (self.time * 70) % 40
        if not self.landed:
            self.hear(dt)
            self.fly(dt)
        self.sing()
        if self.lands > 3:
            self.folks.x = self.camera * 0.984 + 300 + 0.016 * 7800
        self.pass_docks()
        self.put_everybody()

    def wants(self):
        """Which sides he wants to hear right now."""
        both = [self.held("left"), self.held("right")]
        if both[0] or both[1]:
            self.mice = False
        if self.mouse_down and self.mouse:
            self.mice = True
            dx = self.mouse[0] - self.sx
            both = [both[0] or dx < 45, both[1] or dx > -45]
        return both

    def hear(self, dt):
        for half, want in zip(self.halves, self.wants()):
            half.hic = max(0, half.hic - dt)
            if half.out > 0:
                half.out -= dt
                if half.out <= 0:
                    half.air = AIR * 0.4
                half.sings = False
                continue
            half.sings = bool(want and half.air > 0 and not half.hic)
            if want and half.air > 0:
                half.air -= dt
                if half.air <= 0:
                    self.gasps(half)
            else:
                half.air = min(AIR, half.air + dt * AIR / FILL)
            if half.hiccups:
                half.quiet = 0 if half.sings else half.quiet + dt
                if half.quiet > 2:
                    half.hiccups = False
        left, right = [h.sings for h in self.halves]
        if left != right:
            self.changes += self.was not in (None, right)
            self.was = right

    def gasps(self, half):
        """They sang until nothing was left."""
        half.out = GASP
        self.sound("gasp")
        half.people[2].say("Haaah!", 1.2)

    def fly(self, dt):
        n = sum(h.sings for h in self.halves)
        if n:
            self.quiet, self.torn = 0, False
            self.cur += dt
            self.longest = max(self.longest, self.cur)
        else:
            self.quiet += dt
            if self.quiet > 0.35 and not self.torn and self.cur > 0:
                self.torn, self.cur = True, 0
                self.sound("rope")
        if not self.flies:
            return
        self.climbed += dt * (n == 2)
        goal = (-DOWN, -SINK, max(30, UP - 0.9 * len(self.riders)))[n] + 34 * self.pushed
        self.fast += (goal - self.fast) * min(1, 3 * dt)
        self.high = clamp(self.high + self.fast * dt, 0, 170)
        if self.high in (0, 170):
            self.fast = 0
        if self.high == 0 and self.time > self.touched and self.way > 14:
            self.touched = self.time + 7
            self.bumps()
        # deep clouds hang over the wheat, and the golden beam gets into them first
        if 52 < self.way < 70 and self.high > 66 and self.time > self.bolt:
            self.bolt = self.time + 2.5
            self.lightning()

    def goose_comes(self):
        """It got lost up there, and from now on it lives on their stage."""
        if "goose" in [t.picture for t in self.things]:
            return
        bird = Actor("goose", self.camera + 700, 255, z=250, scale=0.8, layer="air", shadow=False)
        self.sound("gull")
        x, z, began = 700, 250, self.time
        while self.time - began < 1.8:
            k = (self.time - began) / 1.8
            to = self.sx - 128 * self.c
            bird.x = self.camera + x + (to - self.camera - x) * k if to > self.camera else to
            bird.z = z + (255 - self.sy - z) * k + 40 * math.sin(k * 3.14) + 5 * math.sin(self.time * 22)
            yield 0.016
        bird.remove()
        self.on_board("goose", -128, 0, 255)
        self.things[-1].say("Honk!", 1.4)

    def on_board(self, what, dx, dz, row):
        it = Actor(what, self.sx, row, scale=0.8, shadow=False)
        it.dx, it.dz, it.n = dx, dz, 0
        self.things.append(it)
        it.pop(1.5)

    def bumps(self):
        """Whatever it touches down there leaves something on board."""
        self.shake(3)
        self.burst("dust", (self.sx, self.sy + 4), 8)
        self.sound("crate")
        what, dx, dz, row = [("goose", -128, 0, 255), ("scarecrow", 151, 10, 252.5), ("pizza", 58, 0, 255), ("pigeon", -58, 0, 255)][self.lands - 1]
        if what not in [t.picture for t in self.things]:
            self.on_board(what, dx, dz, row)

    def lightning(self):
        """It goes into the beam, everybody jumps, and after that they're wide awake."""
        self.shake(6, 0.4)
        self.flashes(0.9)
        self.stage.flash("#ffffff")
        self.sound("breaker")
        for one in self.front + self.riders:
            one.hop(random.randint(8, 18), 0.3)
        for h in self.halves:
            h.out, h.hic = 0, 0.9
            h.air = AIR

    # ---- the docks

    def pass_docks(self):
        while self.flies and self.docks and self.docks[0].x < self.camera + 720:
            d = self.docks.pop(0)
            if self.missed > 1:
                # whoever flies past two of them finds the next one lower
                d.high = min(d.high, max(30, round(self.high) + 20))
                d.top = GROUND - d.high
            self.open.append(d.build())
        for d in list(self.open):
            late = self.way - d.second
            if d.people and abs(late) < 1.5 and abs(self.high - d.high) < CLOSE and not self.landed:
                self.missed = 0
                self.sound("board")
                self.burst("stars", (d.x, d.top - 20), 8)
                for i, who in enumerate(d.people):
                    self.run(self.comes(who, 0.12 * i))
                d.people = []
            elif d.people and -3.4 < late < -1.4 and abs(self.high - d.high) < CLOSE and self.time > d.hops:
                # the stage is as high as they are, and they can see that
                if not d.hops:
                    d.people[0].say("Here!", 0.9)
                d.hops = self.time + 0.46
                for i, who in enumerate(d.people):
                    self.after(0.08 * i, who.hop, 9, 0.26)
            elif d.people and late > 1.5 and not d.gone:
                d.gone = True
                self.missed += 1
                if self.missed == 2:
                    self.run(self.reminds(self.high < d.high))
                d.people[0].say("Wait!", 1.4)
            if d.x < self.camera - 120:
                self.open.remove(d)
                for one in d.people + [d.post]:
                    one.remove()

    def reminds(self, low):
        """Two docks in a row went by without him, so the rule comes back for a moment."""
        was, both = self.now, "Hold it on Thor" if self.mice else "Hold both sides at once"
        hint = both + " to get up there" if low else "That's too high. Let only one side sing"
        self.say_now(hint)
        yield 5
        if self.now == hint:
            self.say_now(was)

    def comes(self, who, late):
        """Runs over the plank and up to a free place behind the others."""
        n = len(self.riders) + self.fresh
        self.fresh += 1
        yield late
        row = n % 2
        k = (n // 2 + 1) // 2 * (-1 if n // 2 % 2 else 1)
        who.dx, who.dz, who.n = k * 17 + 8 * row, 14 + 13 * row, n
        x, y, began = who.x, who.y - who.z, self.time
        who.y = 252 - row
        while self.time - began < 0.6:
            t = (self.time - began) / 0.6
            px, py = self.spot_of(who)
            who.x = x + (px - x) * t
            who.z = who.y - (y + (py - y) * t) + 34 * math.sin(math.pi * t)
            yield 0.016
        who.face, who.still = "south", True
        self.fresh -= 1
        self.riders.append(who)
        self.score += 1
        self.float("+1", who, "good")
        self.note(("C4", "D4", "E4", "G4", "A4")[self.score % 5], 0.4, "ooh", 0.6)
        self.say_now()

    # ---- the song

    def sing(self):
        left, right = self.halves
        beat = (self.way - 12) / BEAT
        i, note, chord = -1, "G4", "C"
        if beat >= 0 and self.flies and not self.landed:
            chord = CHORDS[int((beat - 1) // 4) % 16]
            at = beat % self.long
            for i, (b, long, n) in enumerate(self.notes):
                if b <= at < b + long:
                    note = n
                    break
        n = pitch(note)
        if i != self.sung and self.time > self.told and (left.sings or right.sings):
            self.sung, self.told = i, self.time + 0.3
            self.run(self.flies_off(random.choice([one for h in self.halves if h.sings for one in h.people])))
        for half, up in ((left, -12), (right, 0)):
            if half.sings:
                half.sing(i, n + up, 0.75)
            else:
                half.hush()
        # when both sing it's a whole chord, and every eight people who came along are one more voice
        many = 0 if not (left.sings or right.sings) else min(4, len(self.riders) // 8 + (left.sings and right.sings))
        for k, v in enumerate(self.hum):
            tone = TONES[chord].split()[k]
            if v[1] != tone:
                v[0].loud = 0
                v[1] = tone
            elif k < many:
                if not v[0].loud:
                    v[0].note = pitch(tone)
                v[0].loud = 0.4
            else:
                v[0].loud = 0

    def flies_off(self, who):
        note = Actor("gold_note", who.x, 254, z=254 - (who.y - who.z) + 58, shadow=False, scale=0.8)
        for k in range(50):
            note.x += FAST / 60 * self.flies * (not self.landed) - 1.1
            note.z += 1.1
            note.alpha = 1 - k / 50
            yield 0.016
        note.remove()

    # ---- where everybody is

    def spot_of(self, one):
        return self.sx + one.dx * self.c + one.dz * self.s, self.sy + one.dx * self.s - one.dz * self.c

    def put_everybody(self):
        left, right = self.halves
        self.lean += ((right.sings - left.sings) * -5 * self.flies - self.lean) * min(1, 2.5 * self.dt)
        self.middle += clamp((HERE if self.flies else MIDDLE) - self.middle, -40 * self.dt, 40 * self.dt)
        self.sx, self.sy = self.camera + self.middle, GROUND - self.high + (2 * math.sin(self.time * 1.7) if self.flies and not self.landed else 0)
        self.c, self.s = math.cos(math.radians(self.lean)), math.sin(math.radians(self.lean))
        self.stage.x, self.stage.z, self.stage.angle = self.sx, 250 - self.sy, self.lean
        for i, half in enumerate(self.halves):
            sail, lamps = self.sails[i], self.lamps[i]
            dx = 82 * half.way
            sail.x, sail.z, sail.angle = self.sx + dx * self.c + 126 * self.s, 250.5 - (self.sy + dx * self.s - 126 * self.c), self.lean
            sail.picture = "full" if half.sings and self.halves[1 - i].sings else "half" if half.sings else "limp"
            lamps.x, lamps.z, lamps.angle = self.sx + dx * self.c - 7 * self.s, 256 - (self.sy + dx * self.s + 7 * self.c), self.lean
            lamps.picture = "air%d" % math.ceil(max(0, half.air) / AIR * 6 - 0.01)
            for one in half.people:
                one.tint = None if half.sings else "#8a90b4"
        for key, half, on in zip(self.keys, self.halves, self.asks):
            key.x, key.y = self.sx + 90 * half.way * self.c + 138 * self.s, self.sy + 90 * half.way * self.s - 138 * self.c
            key.alpha, key.scale = 1 if on else 0.35, 1.5 + 0.15 * math.sin(self.time * 7) if on else 1
        beat = self.time * (4 if self.flies else 3)
        for one in self.front + self.riders + self.things:
            half = self.halves[one.dx > 0]
            bob = 2.2 * abs(math.sin(beat + one.n * 0.5)) if (half.sings if one.dx else self.cur > 0) else 0
            x, y = self.spot_of(one)
            one.x, one.z = x, one.y - y + bob
        if self.flies:
            self.draw_song()

    def draw_song(self):
        """The song flies behind them like a ribbon, and when nobody sings it has a hole."""
        x, y = self.sx - 160, self.sy - 34
        if self.quiet > 0.35 or self.landed:
            if self.trail and self.trail[-1]:
                self.trail.append(None)
        elif not self.trail or not self.trail[-1] or x - self.trail[-1][0] > 9:
            self.trail.append((round(x), round(y + 5 * math.sin(self.way * 5), 1)))
        while self.trail and (not self.trail[0] or self.trail[0][0] < self.camera - 30):
            self.trail.pop(0)
        self.ribbon.show(list(self.trail))

    # ---- behind the start sign

    def up_there(self):
        """They're over the clouds already, so whoever looks at the sign sees the stage fly."""
        self.hall.remove()
        for beam in self.beams:
            beam.remove()
        self.middle, self.way, self.high, self.flies, self.asks = HERE, 14.3, 66, True, (False, False)
        self.new_land(0)
        for one in self.near:
            one.alpha = 1

    def demo(self):
        """One side, then the other one, and both of them when the next dock is higher up."""
        for sides, seconds in (((1, 0), 1.5), ((0, 1), 1.2), ((1, 1), 1.4), ((1, 0), 1.2), ((0, 1), 1.5), ((1, 0), 1.5), ((1, 1), 1.4)):
            self.asks = sides
            for on, key in zip(sides, ("left", "right")):
                if on:
                    self.hold(key, seconds + 0.02)
            yield seconds
