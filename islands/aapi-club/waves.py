"""AAPI Club, year 3: six people in a sailing canoe, at night on the open sea. A star stands over the island and says how much time is left."""
import math
import random

from minigame import Actor, Game, KeyPlate, Line, Words, clamp, pictures

LEANS, COLUMNS, STEP = 21, 20, 16                       # a wave is made of strips, and every strip is there with 21 different slants
for hour in ("night", "dawn"):
    pictures("wave_%s.png" % hour, 17, 206, ["%s-%d" % (hour, i) for i in range(LEANS * COLUMNS)], whole=True)
for name, w, h in (("star_glow", 72, 72), ("moon_glow", 230, 230), ("breaker", 344, 192)):
    pictures(name + ".png", w, h, [name], whole=True)
pictures("mirror.png", 688, 98, ["mirror_top", "mirror_low"], whole=True)
WIDE = 47                                               # so many strips lie next to each other
SEA, HORIZON = 216, 126                                 # where the water is without waves, and where the sky begins
LIGHT, HEAVY, DRAG = 700, 1600, 0.28                    # what pulls them down a wave, sitting up and leaning forward
AIR, DIVE = 380, 1500                                   # the same in the air
SPRING = 220                                            # how hard the wave throws them when he lets go at the bottom
LONG = 480                                              # from one wave to the next
NEEDS = (1, 3, 5)                                       # so many paws have to be left for each of the three stars
EARLY = 0.5                                             # so many seconds before it has to happen the key says it
SINKS, PAW = 0.72, 10                                   # how far the star goes down in a second, and how high one paw is
CREW = [("crew-0", -78), ("crew-1", -50), ("crew-2", -23), ("crew-3", 4), ("crew-6", 32)]
# Maui's Fishhook the way the canoe rides over it: how far along and how high every star is
HOOK = [(0, 235), (230, 176), (460, 92), (740, 18), (1040, 0), (1330, 44), (1600, 176), (1830, 335), (2060, 505), (2300, 600)]

# the same hook as it stands in the sky, one point for every star of it, counted from its middle
SMALL_HOOK = [(22, -36), (17, -29), (6, -4), (5, 10), (3, 28), (-11, 31), (-31, 30), (-39, 18), (-35, 14), (-28, 6)]
RING = [(math.cos(i * math.pi / 12), math.sin(i * math.pi / 12)) for i in range(25)]


def smooth(k):
    k = clamp(k, 0, 1)
    return k * k * (3 - 2 * k)


class Waves(Game):
    title = "The Star"
    sign = "left"
    how = "Hold Space while you go down a wave and let go at the bottom. That makes you fast. Get to the island before the paws run out."
    controls = [("space", "hold it going down"), ("mouse", "hold it going down")]
    goals = ("Arrive with 1 paw left", "Arrive with 3 paws left", "Arrive with 5 paws left")
    scene = "night_back"
    bounds = (0, 0, 640, 300)
    sounds_like = "sea"
    school = "In March 2026 the AAPI Club did a Samoan dance at the district's Community Cultural Celebration, and about 650 people came."

    def start(self):
        self.part, self.hour = "sea", "night"
        self.x, self.fast, self.up, self.across, self.away = 0, 0, 0, 0, 0
        self.began, self.flying, self.down, self.was = False, False, False, 0
        self.load, self.bottom, self.let_go, self.lean, self.turn, self.lift = 0, 0, 0, 0, 0, 0
        self.high, self.flights, self.friends, self.row, self.surf, self.ride, self.washed, self.leaned = 109, 0, 0, 0, 0, 0.45, 0, -9
        self.calm, self.again, self.hill, self.whale_x, self.tail_up, self.hook = None, None, 0, 0, 0, None
        self.last, self.strokes, self.stroke_at, self.thrown, self.rung, self.morning_at = -9, 0, -9, 1, 0, 0
        self.place_on, self.flap, self.bump = 236, 0, 0
        self.x = max(range(500, 980, 4), key=self.height) + 26
        self.first_x = self.x
        self.y = self.water_at(self.x)
        self.sky()
        self.strips = [Actor("night-0", 0, 200, joint="top", shadow=False, n=None) for i in range(WIDE)]
        self.boat()
        self.flocks, self.flying_with, self.next_flock = [], [], 0
        # after a lost round everything on the water goes slower, so there's more time to see the key and press
        self.pace = 1 - 0.05 * min(3, self.lost_rounds)
        self.tip = KeyPlate("space", "Hold", x=400, y=150)
        self.word = Words("", 400, 120, size=2, plate=True, alpha=0)
        self.said_at, self.late, self.knows, self.pressed, self.rocks = -9, False, 0, False, 0
        self.shows = False
        self.draws(0)

    # ---- the water

    def height(self, x):
        """How high the water is there. The waves get bigger on the way, and every seventh is a big one."""
        big = 30 + 34 * clamp((x - 500) / 14000, 0, 1)
        if self.again is not None:
            big = 46 * smooth((x - self.again) / 260)
        elif self.calm is not None:
            big *= 1 - smooth((x - self.calm) / 620)
        big *= 0.88 + 0.16 * math.sin(x / 640)
        h = big * (math.sin(x * 0.01309) + 0.22 * math.sin(x * 0.02775 + 1.3)) if big else 0
        if self.surf:
            # one wave as wide as the screen, and the canoe is on the front of it
            k = clamp((x - self.camera - 30) / 470, 0, 1)
            h += (128 * (0.5 + 0.5 * math.cos(k * 3.14)) - 40 - h * 0.86) * self.surf
        return h

    def ground(self, x):
        """What carries them there: the water, the whale's back, or the line from star to star."""
        if self.hook is not None and self.hook <= x <= self.hook + HOOK[-1][0]:
            return self.star_line(x - self.hook) + self.hook_high
        h = self.height(x)
        if self.hill:
            h += self.hill * self.back(x - self.whale_x)
        return h

    def back(self, d):
        """The whale's back: a hill that's highest behind the head and goes down slowly to the tail."""
        return smooth((d + 240) / 150) if d < -60 else 1 - smooth((d + 60) / 330)

    def star_line(self, d):
        for i in range(len(HOOK) - 1):
            a, b = HOOK[i], HOOK[i + 1]
            if d <= b[0]:
                before, after = HOOK[max(0, i - 1)], HOOK[min(len(HOOK) - 1, i + 2)]
                w = b[0] - a[0]
                k = (d - a[0]) / w
                s = (b[1] - before[1]) / (b[0] - before[0]) * w
                e = (after[1] - a[1]) / (after[0] - a[0]) * w
                return a[1] + k * (s + k * (3 * (b[1] - a[1]) - 2 * s - e + k * (s + e - 2 * (b[1] - a[1]))))
        return HOOK[-1][1]

    def water_at(self, x):
        return SEA - self.ground(x)

    def slope(self, x):
        return (self.ground(x - 5) - self.ground(x + 5)) / 10

    # ---- the story

    def play(self):
        self.call("Hold Space to go down the wave")
        yield self.until(lambda: self.began, 15)
        self.begins()
        yield self.until(lambda: self.slope(self.x) < 0.1, 5)
        self.call("Hold going down, let go at the bottom")
        yield self.until(lambda: self.flights > 1 or self.time > 14)
        self.call("Get there before the paws run out")
        for paw in self.paw:
            paw.pop(1.5)
        yield self.until(lambda: self.way() > 4000 or self.time > 30)
        self.friends = max(self.friends, 2)
        yield self.until(lambda: self.way() > 8500 or self.time > 54)
        yield from self.clouds_come()
        yield self.until(lambda: self.way() > 14500 or self.time > 88)
        yield from self.no_wind()
        yield from self.the_whale()
        yield self.until(lambda: self.part == "morning")
        yield from self.morning()
        yield from self.the_last_wave()
        yield from self.beach()

    def begins(self):
        if not self.began:
            self.began, self.fast, self.began_at = True, 130, self.time

    def way(self):
        return self.x - self.first_x

    def clouds_come(self):
        """First the moon goes out and then the star. What's left is the lantern and what the waves feel like."""
        self.sound("cloth")
        self.call("It's dark, the waves are the same")
        t = 0
        while t < 2.4:
            t += self.dt
            self.cover = smooth(t / 2.4)
            self.darkness = 0.5 * self.cover
            yield
        self.run(self.lightning())

    def lightning(self):
        while self.cover > 0.9:
            yield random.uniform(3.2, 4.6)
            if self.cover < 0.9:
                return
            for bright, seconds in ((0, 0.09), (0.45, 0.06), (0.05, 0.22)):
                self.darkness, self.flash_on = bright, bright < 0.2
                yield seconds
            self.darkness, self.flash_on = 0.5, False
            yield 0.9
            self.sound("thunder")

    def no_wind(self):
        """The clouds tear open, the wind stops, and the sea lies there like a mirror."""
        self.calm = self.x + 380
        t = 0
        while t < 1.8 or self.x < self.calm + 520 and t < 6:
            t += self.dt
            self.cover = 1 - smooth(t / 1.8)
            self.darkness = 0.5 * self.cover
            yield
        yield self.until(lambda: not self.flying, 2)
        self.part, self.last = "calm", self.time
        self.call("No wind. Paddle!")
        yield self.until(lambda: self.strokes >= 6, 7)
        self.call()

    def the_whale(self):
        """The light under them doesn't go out any more. Something opens an eye, and then they stand on it."""
        self.part, self.whale_x = "whale", self.x + 96
        self.sound("blow")
        self.whale.alpha = 0.01
        t = 0
        while t < 1.5:
            t += self.dt
            self.whale_deep = 96 - 40 * smooth(t / 1.5)
            self.whale.alpha = 0.75 * smooth(t / 1.2)
            yield
        self.crew[3].say("That's not the island.", 1.8)
        yield 0.9
        self.sound("wash")
        t = 0
        while t < 1.3:
            t += self.dt
            self.hill = 108 * smooth(t / 1.3)
            self.whale_deep = 56 * (1 - smooth(t / 1.3))
            self.whale.alpha = 1
            if self.hill < 90:
                self.shake(1, 0.1)
            yield
        self.call("Slide down to the tail")
        self.part, self.fast = "slide", 100
        yield self.until(lambda: self.x > self.whale_x + 210, 5)
        self.call("The tail comes up, let go!")
        self.sound("splash_big")
        t, self.held_once, good = 0, self.down, 0.55
        while t < 0.9:
            t += self.dt
            self.tail_up = smooth(t / 0.9)
            if self.held_once and not self.down and t > 0.08:
                good = 1
            self.held_once = self.held_once or self.down
            yield
        self.throws(good)

    def throws(self, much):
        """The tail throws them up through the clouds. Everybody flies, and whoever let go in time flies twice as high."""
        self.call()
        self.part, self.flying, self.away, self.across = "thrown", True, 0, 330
        self.up, self.thrown = -math.sqrt(2 * AIR * (470 + 430 * (much > 0.9))), much
        self.sound("whoosh")
        self.sound("splash_big")
        self.shake(6, 0.4)
        self.burst("drops", (self.x, self.y + self.lift), 26)
        top = self.up * self.up / 2 / AIR
        self.hook = self.x + self.across * (-self.up / AIR) - 30
        self.hook_high = (SEA - self.y) + top - HOOK[0][1] - 14
        self.star_actors()

    def morning(self):
        self.call("Fly into the birds and they pull you")
        self.next_flock = self.x + 900
        yield self.until(lambda: self.x > self.again + 4800 or self.time > self.morning_at + 32)
        self.next_flock = 0

    def the_last_wave(self):
        """The biggest one of all breaks right behind them, and it carries them all the way to the beach."""
        self.call("Look behind you", seconds=2)
        yield self.until(lambda: not self.flying, 3)
        self.part = "last"
        self.sound("wash")
        while self.surf < 1:
            self.surf = min(1, self.surf + 0.7 * self.dt)
            yield
        self.call("Don't let the wave catch you")
        for i in range(20):
            if i % 2:
                self.burst("drops", (self.camera + random.randint(70, 150), 60 + random.randint(0, 40)), 6)
            yield 0.5

    def beach(self):
        """The wave breaks over everything, and when the foam is gone they're there."""
        self.call()
        self.sound("splash_big")
        self.foam = Actor("foam", self.camera - 380, 400, z=60, shadow=False)
        t = 0
        while t < 0.45:
            t += self.dt
            self.foam.x = self.camera - 380 + 700 * t / 0.45
            yield
        self.lands_on_the_beach()
        t = 0
        while t < 0.6:
            t += self.dt
            self.foam.x = self.camera + 320 + 800 * t / 0.6
            yield
        self.foam.remove()
        self.sound("sand")
        yield self.until(lambda: self.fast == 0, 4)
        self.shake(4)
        self.burst("dust", (self.x + 90, 280), 10)
        yield 0.4
        self.crew[0].say("Are we there?", 1.8)
        yield 1.2
        paws = self.paws()
        self.call("How many paws high is the star?")
        for i in range(min(NEEDS[-1], paws)):
            self.paw[i].pop(1.8)
            if i + 1 in NEEDS:
                self.earn(NEEDS.index(i + 1) + 1)
            yield 0.45
        self.call()
        self.cheer([])
        for i, one in enumerate(self.crew):
            self.after(0.08 * i, one.hop, 14)
        self.canoe.hop(8, 0.3)
        yield 0.5
        self.finish("You found it!" if paws else "You're there!", "The star is still %d paw%s high." % (paws, "" if paws == 1 else "s") if paws else "The star's gone, but the birds knew the way.")

    def lands_on_the_beach(self):
        self.part, self.surf, self.lift = "beach", 0, 0
        for one in [self.night, self.dawn, self.moon, self.halo, self.sea, self.far_island, self.breaker] + self.rows + self.near + self.strips + self.storm:
            one.remove()
        self.beach_at = Actor("beach", self.camera + 320, 5, z=5 - 342, shadow=False)
        self.x, self.fast = self.camera - 130, 520

    def paws(self):
        """How high the star still is. It only goes down, so a star for more paws than that is gone."""
        return max(0, min(10, int(self.high / PAW)))

    # ---- the canoe

    def press(self, key):
        if key == "space":
            self.paddles_in()

    def click(self, x, y, thing):
        self.paddles_in()

    def paddles_in(self):
        """Without wind they have to paddle, and it's fastest when everybody waits for the next stroke."""
        if self.part != "calm" or self.time - self.stroke_at < 0.2:
            return
        self.strokes += 1
        self.stroke_at = self.time
        self.fast = min(240, self.fast + 75)
        self.sound("stroke")
        self.light_ring()

    def hears_the_wave(self):
        """In the dark there's a deep sound right before the next wave goes down, so his ears can do it."""
        if self.slope(self.x + self.fast * 0.45) > 0.1 and self.time - self.last > 1:
            self.last = self.time
            self.sound("wave")

    def update(self, dt):
        self.out_of_reach(*[n + 1 for n, many in enumerate(NEEDS) if many > self.paws()])
        down = self.held("space") or self.mouse_down
        if down and not self.began:
            self.pressed = True
            self.begins()
        if self.down and not down:
            self.let_go = self.time
        if down and not self.down:
            # up and down all the time only rocks the canoe
            if self.time - self.leaned < 0.5 and self.part not in ("calm", "whale", "last", "beach"):
                self.rocks += 1
                self.fast *= 0.8
                if self.rocks > 2:                         # once or twice is nothing, but a whole row of it costs time
                    self.high -= 0.25
                    if self.rocks % 6 == 3:
                        self.tells("One long hold")
            elif self.time - self.leaned > 1:
                self.rocks = 0
            self.leaned = self.time
        self.down = down
        self.which_key()
        dt *= self.pace
        self.lean += ((1 if down else 0) - self.lean) * min(1, 12 * dt)
        # while he learns the first two waves the star waits for him
        learns = self.pressed and self.flights < 2 and self.time - self.began_at < 8 and self.part == "sea"
        if self.began and self.part != "beach" and not learns:
            self.high -= SINKS * dt
        if self.part == "beach":
            # up on the sand it gets slower, and then it stands there
            self.fast = max(0, self.fast - (90 if self.x < self.camera + 130 else 700) * dt)
            self.x += self.fast * dt
            self.y = 276 - 6 * smooth((self.x - self.camera) / 280)
        elif self.part == "last":
            self.surfs(dt)
        elif self.part in ("calm", "whale"):
            self.fast = max(24, self.fast - self.fast * 1.1 * dt) if self.part == "calm" else self.fast * (1 - 2.5 * dt)
            self.x += self.fast * dt
            self.y = self.water_at(self.x)
        elif self.tail_up and self.part == "slide":
            self.x += 90 * dt
            self.y = SEA - max(self.ground(self.x), 120 * self.tail_up)
        elif self.began:
            self.flies(dt) if self.flying else self.slides(dt)
        self.draws(dt)

    def slides(self, dt):
        """On the water. Down the wave it gets faster, up the wave slower, and both a lot more when they lean forward."""
        s, on_stars = self.slope(self.x), self.hook is not None
        flat = 1 / math.sqrt(1 + s * s)
        pull = (1500 if s > 0 else 420) if on_stars and self.down else 380 if on_stars else HEAVY if self.down else LIGHT
        self.fast = clamp(self.fast + (pull * s * flat + 46 - self.fast * DRAG) * dt, 300 if on_stars else 90, 760)
        if s > 0.1 and self.down:
            self.load = min(1, self.load + dt / 0.35)
        elif s < -0.2 and self.down and self.fast > 120 and not on_stars and self.time - self.bottom > 0.6:
            self.fast -= 180 * dt                          # the nose is under water
            self.bump += dt
            if self.bump > 0.12:
                self.bump = 0
                self.burst("drops", (self.x + 96, self.y + self.lift), 3)
        if s < -0.1 and self.down and not self.late and not on_stars and self.time - self.bottom > 0.65 and self.leaned < self.bottom:
            self.late = True
            self.tells("Too late")
        if self.was > 0 >= s:
            self.bottom, self.late = self.time, False
        rise = self.fast * s * flat
        self.x += self.fast * flat * dt
        y = self.water_at(self.x)
        if on_stars:
            self.y = y
            self.rings()
            if self.x > self.hook + HOOK[-1][0] - 8:
                self.off_the_hook()
        elif self.load > 0.25 and not self.down and -0.6 < s < 0.1 and self.was < 0 and self.fast > 110:
            # all the leaning on the way down goes off like a spring, and best when he let go right at the bottom
            wrong = self.let_go - self.bottom
            off = 1 - clamp((wrong - 0.45 if wrong > 0 else -wrong - 0.25) / 0.6, 0, 0.6)
            if off > 0.75 and self.let_go - self.leaned > 0.3:
                # a good wave always gets them going again, however slow they were
                self.fast = max(self.fast, min(400, self.fast + 130))
            if not self.late:
                self.tells("Good!" if off > 0.75 else "A bit early" if self.let_go < self.bottom else "A bit late", off > 0.75)
            self.takes_off(min(rise, 0) - SPRING * self.load * off, flat, dt)
        elif self.y + (rise + pull * dt) * dt < y - 0.03 and s < 0.1 and self.fast > 170:
            self.takes_off(rise, flat, dt)
        else:
            self.y = y
        if self.cover > 0.5 and s < 0:
            self.hears_the_wave()
        if s > 0.3 and not self.down:
            self.load = max(0, self.load - dt)
        self.was = s

    def takes_off(self, up, flat, dt):
        self.flying, self.up, self.away, self.across, self.load = True, up, 0, self.fast * flat, 0
        self.y += up * dt
        self.sound("whoosh")
        self.burst("drops", (self.x - 60, self.y + self.lift), 6)
        if self.friends and self.up < -120:
            self.fish_jump()

    def flies(self, dt):
        self.away += dt
        own = self.part in ("thrown", "falls")             # up there nobody can do anything wrong
        self.up += (DIVE if self.down and not own else AIR) * dt
        self.across = max(60, self.across)
        self.x += self.across * dt
        self.y += self.up * dt
        if self.part == "falls":
            self.falls()
        elif self.cover > 0.5 and self.up > 0:
            self.hears_the_wave()
        if self.up < 0 and own:
            return
        y = self.water_at(self.x)
        if self.y >= y:
            self.lands(y)

    def lands(self, y):
        """Whoever comes down along the wave goes on fast. Whoever comes down flat stops nearly."""
        s = self.slope(self.x)
        flat, much = 1 / math.sqrt(1 + s * s), math.sqrt(self.across ** 2 + self.up ** 2)
        along = (self.across + self.up * s) * flat
        self.y, self.flying, self.was = y, False, s
        if self.part == "thrown":
            self.part, self.fast = "hook", 380
            self.sound("wave")
            self.call("Hawaii calls them Maui's Fishhook", seconds=5)
            return
        at = (self.x, y + self.lift)
        if self.part == "falls":
            self.part, self.fast, self.morning_at, self.hook = "morning", 420, self.time, None
            self.sound("splash_big")
            self.shake(6)
            self.burst("drops", at, 30)
            return
        if self.away < 0.22:
            self.fast = along
            return
        self.flights += 1
        if along > much * 0.7:
            self.fast = min(760, along * 1.04)
            self.row += 1
            self.friends = min(8, self.friends + 1) if self.friends else 0
            self.sound("right")
            self.sound("stroke")
            self.burst("drops", at, 10)
        elif along > much * 0.35:
            self.fast = along
            self.sound("splash")
            self.burst("drops", at, 14)
        else:
            self.fast, self.row = max(along * 0.72, much * 0.5), 0
            self.sound("splash_big")
            self.shake(4)
            self.burst("drops", at, 26)
            self.tells("Belly flop")

    # ---- what to press

    def tells(self, text, good=False):
        """How that wave went, in a word or two over the key."""
        self.word.text, self.word.color, self.said_at = text, "#a8f0a0" if good else "#ffc9a0", self.time
        self.knows = min(6, self.knows + 1) if good else 0

    def which_key(self):
        """Hold or let go, a moment before it has to happen, because eyes and fingers need that long."""
        word, now = "", True
        if not self.began:
            word = "Hold"
        elif self.part in ("sea", "hook", "morning"):
            fast = max(120, self.fast) * self.pace
            # in the air leaning only helps when there's a wave going down under them
            first = self.slope(self.x + fast * (EARLY - 0.25 if self.flying else EARLY)) > 0.06
            if self.down and (self.flying or self.slope(self.x) > 0.06):
                first = self.slope(self.x + fast * (EARLY - 0.25)) > 0.06
            if first and not (self.flying and self.away < 0.4):
                word = "Hold"
            elif self.down:
                word = "Let go"
            elif self.slope(self.x) < 0.06 and self.slope(self.x + fast * (EARLY + 0.5)) > 0.06:
                word, now = "Hold", False
        elif self.part == "calm":
            word, now = "Paddle", self.time - self.stroke_at > 0.4
        elif self.part == "slide":
            word = "Hold" if not self.tail_up else "Let go" if self.down else ""
        elif self.part == "last" and self.surf == 1:
            word = "Hold" if self.ride < (0.52 if self.down else 0.44) else "Let go" if self.down else ""
        self.tip.show("space" if word else None, word, now)
        if self.knows > 4 and now and word and self.part == "sea":
            self.tip.alpha = 0.6                           # he can do it, so it's only there in case

    # ---- up in the sky

    def star_actors(self):
        """Every star of the hook, and the line between them that only gets bright where they've been."""
        self.hook_stars = [Actor("star_red" if d == 2060 else "star_big", self.hook + d, 60, alpha=0.55, shadow=False, high=h) for d, h in HOOK]
        self.glow = [Actor("star_glow", self.hook + d, 58, alpha=0, shadow=False, high=h) for d, h in HOOK]
        self.thread = Line([(0, 0), (1, 1)], "#a9c4ff", 1, layer=None, y=56, z=56)
        self.gold = Line([(0, 0), (1, 1)], "#ffe39a", 2, layer=None, y=57, z=57)

    def rings(self):
        if self.rung < len(HOOK) and self.x >= self.hook + HOOK[self.rung][0] - 4:
            star = self.hook_stars[self.rung]
            star.alpha, star.scale = 1, 1.3
            self.glow[self.rung].alpha = 1
            self.burst("stars", (star.x, SEA - star.high - self.hook_high + self.lift), 6)
            self.rung += 1
            self.fast = min(760, self.fast + 40)

    def off_the_hook(self):
        self.part, self.flying, self.away = "falls", True, 0
        self.across, self.up = 330, -300
        self.sound("whoosh")
        self.burst("stars", (self.x, self.y + self.lift), 16)

    def falls(self):
        """While they fall through the clouds the night is over."""
        if self.hour == "night" and self.up > 420:
            self.hour, self.morning_at = "dawn", self.time
            self.again = self.x + 700 - (self.x + 700 - 380) % LONG
            for n in range(WIDE):
                self.strips[n].n = None

    # ---- the big one

    def surfs(self, dt):
        """The big wave carries them. Leaning takes them down the front of it, and sitting up lets it catch up."""
        self.x += 330 * dt
        self.ride += ((0.5 if self.down else -0.3) + 0.2 * math.sin(self.time * 1.9) + 0.12 * math.sin(self.time * 4.3)) * dt
        if self.surf < 1:
            self.ride = 0.45
        if self.ride > 0.97 or self.ride < 0.03:
            self.ride = 0.6 if self.ride > 0.5 else 0.36
            self.sound("splash_big")
            self.burst("drops", (self.x + 60, self.y + self.lift), 26)
            self.shake(5)
            # the last ten seconds can't take away much more than one paw
            self.washed += 1
            if self.washed < 7:
                self.high -= 2
        self.y = self.water_at(self.x)

    # ---- how everything looks

    def sky(self):
        """What hangs in the sky and what lies far away. y is only which one is in front, put() says where it is."""
        self.cover, self.flash_on, self.whale_deep = 0, False, 90
        self.night = Actor("sky_night", 0, 1, shadow=False)
        self.dawn = Actor("sky_dawn", 0, 2, alpha=0, shadow=False)
        self.moon = Actor("moon", 0, 3, joint="middle", shadow=False)
        self.star = Actor("star_big", 0, 9.5, joint="middle", shadow=False)
        self.halo = Actor("moon_glow", 0, 2.5, joint="middle", shadow=False)
        self.shine = Actor("star_glow", 0, 9, joint="middle", shadow=False)
        self.paw = [Actor("paw_gold" if i + 1 in NEEDS else "paw_pale", 0, 10, shadow=False) for i in range(10)]
        self.storm = [Actor("storm", 0, 11, shadow=False, flip=bool(i)) for i in range(2)]
        self.far_island = Actor("island_night", 0, 8.5, shadow=False)
        self.sea = Actor("sea_night", 0, 13, shadow=False)
        self.rows = [Actor("back_night", 0, 20 + i // 2, shadow=False) for i in range(4)]
        self.near = [Actor("near_night", 0, 330, shadow=False) for i in range(2)]
        # the still water is two halves, because the whale lies between the upper one and the lower one
        self.mirror = Actor("mirror_top", 0, 201, alpha=0, shadow=False)
        self.still = Actor("mirror_low", 0, 201.5, alpha=0, shadow=False)
        self.whale = Actor("whale", 0, 202, alpha=0, joint="top", shadow=False)
        self.front = Actor("mirror_low", 0, 202.5, alpha=0, shadow=False)
        self.fluke = Actor("fluke", 0, 203, alpha=0, joint="top", shadow=False)
        self.banks = [Actor("bank_" + hour, 0, 300, alpha=0, shadow=False) for hour in ("night", "dawn")]
        self.breaker = Actor("breaker", 0, 190, alpha=0, shadow=False)
        self.rain = [Actor("rain_far", 0, 14, alpha=0, shadow=False) for i in range(2)]
        self.old_hook = Line([(0, 0), (1, 1)], "#ffe9a8", 1, layer=None, y=2.7, z=2.7, alpha=0)
        self.edge = Line([(0, 0), (1, 1)], "#cfe8ff", 1, layer="screen", alpha=0)

    def put(self, thing, x, y):
        thing.x, thing.z = self.camera + x, thing.y - y

    def boat(self):
        self.canoe = Actor("hull", self.x, 260, joint="bottom", shadow=False)
        self.sail = Actor("sail", 0, 0, joint="bottom", shadow=False)
        self.canoe.attach(self.sail, 2, -20, behind=True)
        self.crew = []
        for who, x in CREW + [("thor_paddles", 66)]:
            one = Actor(who, 0, 0, joint="bottom", shadow=False)
            self.canoe.attach(one, x, -31, behind=True)
            self.crew.append(one)
        self.thor = self.crew[-1]
        # nobody needs them while there's wind
        self.oars = [Actor("paddle", 0, 0, joint="top", shadow=False, alpha=0) for i in range(6)]
        for i, one in enumerate(self.oars):
            self.canoe.attach(one, (-65, -37, -10, 17, 45, 79)[i], -38)
        self.lamp = Actor("star_glow", 0, 0, joint="middle", shadow=False, tint="#ffb860", scale=1.1)
        self.canoe.attach(self.lamp, 111, -34)
        self.bow = Actor("bow_wave", 0, 0, joint="right", shadow=False, alpha=0)
        self.canoe.attach(self.bow, 104, -8)
        self.wake, self.snores = 0, 0

    def draws(self, dt):
        where = 236 if not self.shows else 372
        if self.part in ("thrown", "falls"):
            where = 150
        elif self.part in ("whale", "slide"):
            where = clamp(self.x - self.whale_x + 330, 200, 460)
        elif self.part == "last":
            where = 250 + 230 * self.ride
        self.place_on += (where - self.place_on) * min(1, (2.5 if self.part != "last" else 5) * dt)
        if self.part == "beach":
            self.word.alpha = 0
            return self.on_the_beach(dt)
        self.camera = cam = self.x - self.place_on
        # when they fly high everything else goes down, so the sail always stays in the picture
        want = max(0, 186 - self.y)
        self.lift += (want - self.lift) * min(1, 7 * dt)
        self.lift = lift = clamp(self.lift, want - 26, want + 50)
        self.draws_sky(cam, lift, dt)
        self.draws_water(cam, lift)
        self.draws_boat(lift, dt)
        self.birds(dt)
        # the key goes along in front of the bow, next to Thor or under him, and how the wave went is right over it
        x, y = cam + min(584, self.place_on + 172), clamp(self.y + lift - 62 + 95 * smooth((self.place_on - 400) / 40), 70, 270)
        self.tip.x, self.tip.y = self.word.x, self.word.y = x, y
        self.word.y -= 30
        self.word.alpha = clamp((1.1 - self.time + self.said_at) / 0.3, 0, 1) if self.part != "beach" else 0
        if self.hook is not None:
            self.draws_hook(cam, lift)

    def on_the_beach(self, dt):
        """The star stands still over the island now, and the paws show how high."""
        self.draws_boat(0, dt)
        many = self.paws()
        self.put(self.star, 452, 141 - self.high)
        self.put(self.shine, 452, 141 - self.high)
        self.star.alpha = self.shine.alpha = 1 if self.high > 2 else 0
        self.star.scale = 1.2 + 0.12 * math.sin(self.time * 5)
        for i, one in enumerate(self.flying_with):         # the birds go home
            one.x += (150 + 14 * i) * dt
            one.z += (46 + 6 * i) * dt
            one.scale = 1 + 0.05 * math.sin(self.time * 15 + 2 * i)
        for i, paw in enumerate(self.paw):
            paw.alpha = 1 if i < many else 0
            self.put(paw, 452 + 5 * (1 if i % 2 else -1), 140 - PAW * i)

    def draws_sky(self, cam, lift, dt):
        far = 0.3 * lift
        put = self.put
        put(self.night, 320, HORIZON + 2 + far)
        # the moon goes under before the sun comes up, on the same side
        risen = smooth((self.time - self.morning_at) / 30) if self.hour == "dawn" else 0
        for one in (self.moon, self.halo):
            put(one, 118, (92 if self.hour == "night" else HORIZON + 34 - 70 * risen) + far)
        put(self.star, 544, HORIZON - self.high + far)
        put(self.shine, 544, HORIZON - self.high + far)
        self.star.scale = 1 + 0.12 * math.sin(self.time * 5)
        many = self.paws()
        for i, paw in enumerate(self.paw):
            paw.alpha = (1 if i < many else 0) * (1 - self.cover)
            put(paw, 566 + 5 * (1 if i % 2 else -1), HORIZON - PAW * i - 1 + far)
        self.star.alpha = self.shine.alpha = (1 - self.cover) * (1 if self.high > 2 else 0)
        for i, one in enumerate(self.storm):
            put(one, (320 + 688 * i - 12 * self.time) % 1376 - 368, 156 + far)
            one.alpha = self.cover                          # it comes up like fog, because its lower edge is straight
            one.tint = "#cdbcff" if self.flash_on else None
        if self.hour == "dawn":
            # it's a bit closer after every big wave
            near = 3 if self.part == "last" else clamp(int((self.x - self.again) / 1300), 0, 2)
            self.far_island.picture = "island_%d" % near
        put(self.far_island, 544, HORIZON + (2 if self.hour == "night" else 16 + 4 * near) + far)
        put(self.sea, 320, HORIZON + 200 + far)
        if self.hour == "dawn" and self.dawn.alpha < 1:
            self.dawn.alpha = min(1, self.dawn.alpha + 1.4 * dt)
            put(self.dawn, 320, HORIZON + 2 + far)
            self.sea.picture = "sea_dawn"
            self.moon.picture, self.halo.tint = "sun", "#ffb070"
            for one in self.rows:
                one.picture = "back_dawn"
            for one in self.near:
                one.picture = "near_dawn"
        elif self.hour == "dawn":
            put(self.dawn, 320, HORIZON + 2 + far)
        for i, one in enumerate(self.rows):
            speed, y, down = ((0.35, 262, 0.45), (0.6, 288, 0.7))[i // 2]
            put(one, ((i % 2) * 688 - cam * speed) % 1376 - 368, y + lift * down + 3 * math.sin(self.time * 0.9 + i // 2))
        for i, one in enumerate(self.near):
            put(one, (i * 688 - cam * 1.3) % 1376 - 368, 334 + 44 * self.mirror.alpha + lift * 1.25 + 3 * math.sin(self.time * 1.3))
        # rain, and the clouds they fly through on the way up and on the way down
        for i, one in enumerate(self.rain):
            one.alpha = 0.4 * self.cover
            put(one, 320, 310 + (self.time * 520 + 300 * i) % 600 - 300)
        up = self.part == "thrown" and self.hour == "night"
        for one, there, high in zip(self.banks, (up, self.part == "falls"), (400, 620)):
            one.alpha = 1 if there else max(0, one.alpha - 3 * dt)     # gone before the fishhook takes them down again
            put(one, 320, SEA - high + 96 + lift)
        # the hook they came down from goes out with the last stars
        self.old_hook.alpha = 0.75 * (1 - self.dawn.alpha) if self.hour == "dawn" else 0
        if self.old_hook.alpha:
            self.old_hook.points = [(cam + 300 + x, 72 + y + far) for x, y in SMALL_HOOK]

    def draws_water(self, cam, lift):
        still = 1 - clamp((self.x - self.calm - 300) / 260, 0, 1) if self.calm is not None and self.again is None else 1
        first = int(cam // STEP) - 3                    # a few more on the left, because the picture runs after a fast boat
        left = self.height(first * STEP)
        for n in range(first, first + WIDE if lift < 220 else first):
            strip = self.strips[n % WIDE]
            right = self.height((n + 1) * STEP)
            lean = clamp(int(round((left - right) / 2)), -10, 10) + 10
            strip.x = n * STEP + 8
            strip.z = 200 - (SEA - (left + right) / 2 + lift - 14)
            strip.picture = "%s-%d" % (self.hour, lean * COLUMNS + n % COLUMNS)
            strip.alpha = still
            left = right
        self.mirror.alpha = 1 - still if self.part != "falls" else 0
        self.still.alpha = self.mirror.alpha
        self.put(self.mirror, 320, HORIZON + 98 + 0.3 * lift)
        self.put(self.still, 320, HORIZON + 196 + 0.3 * lift)
        if self.part == "last":
            # it comes closer when they sit up for too long
            self.breaker.alpha = 1
            self.put(self.breaker, -230 + 330 * smooth(self.surf) + 60 * (0.5 - self.ride), 216 + 60 * (1 - self.surf) + 3 * math.sin(self.time * 2.2) + lift)
        dark = self.cover * 0.8 * (0 if self.flash_on else 1)
        if dark:
            self.edge.points = [(x, round(self.water_at(cam + x) + lift)) for x in range(int(self.place_on) + 116, 640, 14)]
        self.edge.alpha = dark

    def draws_boat(self, lift, dt):
        calm = self.part in ("calm", "whale")
        s = -0.04 if self.part == "beach" else self.slope(self.x)
        want = math.degrees(math.atan2(self.up, max(1, self.across))) * 0.75 if self.flying else math.degrees(math.atan(s))
        want = clamp(want, -40, 36)
        self.turn += (want + 5 * self.lean - self.turn) * min(1, 10 * dt)
        canoe = self.canoe
        canoe.x, canoe.z, canoe.angle = self.x, 260 - self.y - lift - 9, self.turn
        # the sail is full while they lean, and flaps when they sit up
        full = self.down and not calm
        self.flap += (9 if self.flying else 5) * dt
        self.sail.angle = (-3 if full else 5 + 3 * math.sin(self.flap * 2.2)) if not calm else 2 * math.sin(self.time)
        self.sail.picture = "sail" if full or self.flying else "sail_loose"
        stroke = max(0, 1 - (self.time - self.stroke_at) / 0.4)
        for i, one in enumerate(self.crew):
            to = 15 * self.lean if not calm else 20 * stroke
            one.angle += (to + 2 * math.sin(self.time * 2.4 + i) - one.angle) * min(1, (6 + i) * dt)
        for i, one in enumerate(self.oars):
            one.alpha = 1 if calm else 0
            one.angle = 30 - 66 * smooth(1 - stroke) if self.time - self.stroke_at < 0.8 else -30
        wet = not self.flying and self.part in ("sea", "morning", "last", "beach") and self.fast > 200
        self.bow.alpha += ((0.9 if wet else 0) - self.bow.alpha) * min(1, 9 * dt)
        self.bow.scale = 0.6 + clamp(self.fast / 900, 0, 0.7)
        self.wake -= dt
        if wet and self.wake < 0 and self.fast > 260:
            self.wake = 0.1
            self.burst("drops", (self.x - 100, self.y + lift + 4), 1)
        # the one in the back sleeps through all of it
        self.crew[0].angle = 13 + 3 * math.sin(self.time * 1.6)
        self.snores -= dt
        if self.snores < 0 and self.part not in ("beach", "last"):
            self.snores = 1.9
            self.run(self.snore())
        self.front.alpha = 0
        if self.part in ("whale", "slide", "thrown"):
            self.put(self.whale, self.whale_x - self.camera, SEA - self.hill + self.whale_deep + lift - 8)
            # the water he lies in, so only his back is out of it
            self.front.alpha = 0.86 * self.whale.alpha
            self.put(self.front, 320, HORIZON + 196 + 0.3 * lift)
            self.fluke.alpha = 1 if self.tail_up else 0
            self.put(self.fluke, self.whale_x + 262 - self.camera, SEA - 116 * self.tail_up + lift)

    def snore(self):
        z = Words("z", self.x, 262, z=0, color="#dff0ff")
        t = 0
        while t < 1.2:
            t += self.dt
            z.x, z.z, z.alpha = self.x - 92 - 9 * t, 262 - (self.y + self.lift - 78 - 20 * t), min(1, 2.4 - 2 * t)
            if self.cover < 0.5 and (z.x - self.moon.x) ** 2 + (z.y - z.z - self.moon.y + self.moon.z) ** 2 < 54 ** 2:
                z.alpha = 0                            # nobody can read it on the moon
            yield
        z.remove()

    def draws_hook(self, cam, lift):
        base = SEA - self.hook_high + lift
        for star, glow in zip(self.hook_stars, self.glow):
            star.z, glow.z = 60 - (base - star.high) - 12, 58 - (base - star.high) - 36
        a, b = max(0, cam - self.hook), min(HOOK[-1][0], cam + 660 - self.hook)
        if b > a:
            points = [(self.hook + a + (b - a) * i / 24, base - self.star_line(a + (b - a) * i / 24)) for i in range(25)]
            self.thread.points = points
            here = [p for p in points if p[0] <= self.x] if self.part != "thrown" else []
            self.gold.points = here if len(here) > 1 else [points[0], points[0]]

    def light_ring(self):
        """Every stroke turns a ring of light in the water."""
        self.run(self.ring_goes(Line([(0, 0), (1, 1)], "#bfe9ff", 1, layer=None, y=206, z=206), self.x + 20))

    def ring_goes(self, ring, x):
        t = 0
        while t < 1.5:
            t += self.dt
            r, y = 16 + 95 * t, SEA + 6 + self.lift
            ring.points = [(x + r * c, y + 0.2 * r * s) for c, s in RING]
            ring.alpha = 0.9 * (1 - t / 1.5)
            yield
        ring.remove()

    def birds(self, dt):
        """In the morning birds come from where the land is. Whoever flies through them takes them along, and they pull."""
        if self.next_flock and self.x + 760 > self.next_flock:
            x = self.next_flock
            while self.slope(x) < 0:
                x += 20
            flock = [Actor("white_bird", x + 60 + 34 * i, 258, flip=True, shadow=False, over_it=62 + (0, 20, -8, 26)[i]) for i in range(4)]
            self.flocks.append(flock)
            self.next_flock += LONG * 2
        for flock in list(self.flocks):
            for i, one in enumerate(flock):
                one.x -= 22 * dt
                one.z = 258 - (SEA - 40 - one.over_it + self.lift) + 5 * math.sin(self.time * 4 + i)
                one.scale = 1 + 0.05 * math.sin(self.time * 13 + 2 * i)
            near = min(abs(one.x - self.x) for one in flock)
            if self.flying and near < 70 and self.y < SEA - 34:
                self.flocks.remove(flock)
                self.fast = self.across = min(760, self.across + 110)
                self.sound("wings")
                self.flying_with += flock
                for one in flock:
                    one.flip = False
            elif flock[-1].x < self.camera - 60:
                self.flocks.remove(flock)
                for one in flock:
                    one.remove()
        for i, one in enumerate(self.flying_with):
            row, side = i % 4, i // 4
            x, y = self.x + 128 + 30 * row + 14 * side, self.y - 70 + 22 * side - 14 * row + 5 * math.sin(self.time * 4 + i)
            one.x += (x - one.x) * min(1, 4 * dt)
            one.z += (258 - y - self.lift - one.z) * min(1, 4 * dt)
            one.scale = 1 + 0.05 * math.sin(self.time * 15 + 2 * i)

    def fish_jump(self):
        """They only jump when somebody flies well, and there are more of them every time."""
        for i in range(self.friends):
            self.after(0.05 + 0.07 * i, self.one_fish, i)

    def one_fish(self, i):
        x = self.x + (-150 + 47 * ((i * 3) % 8))
        fish = Actor("flying_fish" if i % 2 else "flying_fish_2", x, 250, joint="middle", shadow=False)
        up, y, fast = self.up * random.uniform(0.8, 1.05), self.water_at(x), self.across * random.uniform(0.95, 1.1)
        yield
        while not fish.gone:
            up += AIR * self.dt
            y += up * self.dt
            fish.x += fast * self.dt
            fish.z = 250 - y - self.lift
            fish.angle = math.degrees(math.atan2(up, fast))
            if up > 0 and y > self.water_at(fish.x) + 6 or fish.x < self.camera - 40:
                fish.remove()
            yield

    def demo(self):
        self.shows, self.place_on = True, 372              # the start sign covers the left side
        yield 0.5
        while True:
            if self.slope(self.x + 20) > 0.05 and not self.flying:
                yield self.hold("space", 0.3)
            yield 0.05
