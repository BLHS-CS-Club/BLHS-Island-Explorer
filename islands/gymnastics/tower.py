"""The old clock tower of year one. We see the clock from behind, and its sky turns once around for every day of practice."""
import math

from minigame import Actor, Words, clamp

from hall import TEAM, Girl

MX, MY = 320, 118                                      # the middle of the clock on the screen
R = 119                                                # and how far from there its fifteen lamps are
WALL, WIDE = 0.35, 1024                                # the wall goes by that much slower than the bars, and after so many pixels it starts over
GEARS = (("gear_big", 0, 119, 1), ("gear_small", 64, 63, -1.7), ("gear_big", 512, 119, -1), ("gear_small", 448, 63, 1.7))
LAMPS = (200, 433, 591, 824)                           # where the oil lamps hang on it
SIDES = ((-40, -40, 155, 440), (525, -40, 155, 440))   # left and right of the two posts, that's where you see it
NOON = 0.375                                           # the sun is up for three quarters of a day


class Strip:
    """A picture that goes by and starts again. It fits on to itself, so nobody sees where."""

    def __init__(self, picture, y, z=0, wide=600):
        self.wide, self.parts = wide, [Actor(picture, 0, y, z=z, shadow=False) for _ in range(3)]

    def step(self, camera):
        first = int((camera - 24) // self.wide)
        for i, part in enumerate(self.parts):
            part.x = (first + i) * self.wide + self.wide / 2


class Tower:
    """The clock, the wheels on the walls and the team that runs along behind the pit."""

    def __init__(self, game):
        self.game, self.day, self.lamps, self.spins, self.after, self.way = game, 0, [], None, None, None
        self.gold, self.bright, self.big = None, 0, 0                   # the mat he has to get to, how bright it is, and how big the sun gets in the end
        self.sun = Actor(None, MX, MY, shines=170, layer="floor", shadow=False)
        self.sky = Actor("tower_sky", MX, MY, layer="behind", joint="middle", shadow=False)
        self.short = Actor("clock_short", MX, 11, z=11 - MY, joint=(11, 54), shadow=False)
        self.long = Actor("clock_long", MX, 12, z=12 - MY, joint=(11, 90), shadow=False)
        self.glow = Actor("tower_glow", MX, 13, z=13 - MY, joint="middle", shadow=False, alpha=0.8)
        self.rays = Actor("tower_rays", MX, 10, z=10 - MY, joint="middle", shadow=False)
        self.fixed = [(thing, MX) for thing in (self.sun, self.sky, self.short, self.long, self.glow, self.rays)]
        self.wheels = [(Actor(name, 0, 2, z=2 - y, layer="behind", joint="middle", shadow=False), x, fast) for name, x, y, fast in GEARS]
        self.flames = [(Actor("six_lamp_light", 0, 1, z=1 - 106, layer="behind", joint="middle", shadow=False), x) for x in LAMPS]
        self.pit = Strip("tower_pit", 230, z=230 - 318)
        self.front = Strip("tower_front", 300)
        self.shade = Actor("tower_shade", MX, 301, z=301 - 312, shadow=False)
        self.fixed.append((self.shade, MX))
        self.team = [Girl(who, 0, 226, z=226 - 207, shadow=False) for who in TEAM[2:]]
        self.places, self.was, self.runs, self.falls, self.at = [58, 100, 142], 0, 0, None, [58, 100, 142]
        self.close = Actor("lantern", 0, 302, z=302 - 74, joint="top", swings=5, shadow=False)
        self.close.z = 302 + 14
        self.bell = Actor("bell", MX - 226, 236, z=236 + 110, joint="top", shadow=False)
        self.count = Words("", MX - 226, 128, size=3, color="#ffd23f", alpha=0, plate=True)
        self.fixed += [(self.bell, MX - 226), (self.count, MX - 226)]
        self.swing, self.flicker = 0, -1
        self.step(0, 0)

    def last_day(self):
        """The bell comes down, and the team runs ahead to where he has to land."""
        self.bell.glide(self.bell.x, 236, 0.1)
        self.falls = 0
        self.places = [540, 582, 624]

    def shines_on(self, mat):
        """Light comes down through the roof on the mat over there, because that's where he has to land."""
        self.gold = mat
        self.ray = Actor("six_sun_ray", mat.x, 248, z=0, shadow=False, alpha=0, tint="#ffcf70")
        self.spot = Actor("six_sun_spot", mat.x, 250, z=-8, shadow=False, alpha=0, tint="#ffc25a")

    def ring(self, many):
        """The bell goes, chalk comes down from the beams, and the number under it gets bigger."""
        self.swing = 1
        if many:
            self.count.text, self.count.alpha = "+%d" % many, 1
            self.count.pop(1.6)
        for x in (90, 250, 470, 580):
            self.game.burst("dust", (self.game.camera + x, 22), 5)

    def all_on(self):
        """All fifteen lamps go up and down once, one after the other."""
        for i, lamp in enumerate(self.lamps):
            self.game.after(0.05 * i, lamp.pop, 1.4)
            self.game.after(0.05 * i + 0.9, lamp.pop, 1.4)

    def let_go(self):
        """He's off, and the sky turns on by itself until the sun is straight up."""
        self.after = self.spins, 0

    def comes(self, k):
        """The sky turns along with him already while he's on his way up to the axle."""
        if not self.way:
            now = self.sky.angle
            self.way, self.after = (now, now - (now - 245) % 360), None
        self.spins = self.way[0] + (self.way[1] - self.way[0]) * min(1, k)

    def turned(self, gone):
        """Where the sun is after so much of a day: 0 is straight up, and the night goes by three times as fast."""
        up = NOON * 2
        return -90 + 180 * gone / up if gone < up else 90 + 180 * (gone - up) / (1 - up)

    def step(self, gone, dt):
        """gone is how many days went by, like 3.4."""
        game, camera = self.game, self.game.camera
        for thing, x in self.fixed:
            thing.x = camera + x
        if self.after:                                                # it runs out and stops at noon
            start, t = self.after
            self.after = start, min(1.5, t + dt)
            end = 360 * math.floor(start / 360) - 720
            self.spins = end + (start - end) * (1 - t / 1.5) ** 2
        if self.spins is None:
            self.sky.angle = self.turned(gone % 1)
            self.long.angle, self.short.angle = 360 * (gone % 1), 24 * gone
        else:
            self.sky.angle = self.long.angle = self.spins
        if self.falls is not None:
            self.falls = min(1, self.falls + dt * 1.6)
            self.bell.z = 236 + 110 - 104 * (1 - (1 - self.falls) ** 3)
        if self.gold:
            right = game.bars.state == "turns" and game.axle.right(game.bars.turn, game.bars.rounds)
            self.bright += ((1 if right else 0.7) - self.bright) * min(1, dt * (24 if right else 9))
            self.ray.alpha, self.spot.alpha = round(self.bright * 0.9, 2), round(self.bright, 2)
            self.gold.things[0].lit = right
        self.swing = max(0, self.swing - dt * 0.5)
        self.bell.angle = 24 * self.swing * math.sin(game.time * 7)
        self.close.x = camera + 1500 - (camera * 1.5) % 1700
        self.rays.angle = self.sky.angle
        if self.day > 14 and self.big < 1:
            self.big = min(1, self.big + dt * 1.4)
            self.rays.scale = 1 + 0.4 * self.big
        high = math.cos(math.radians(self.sky.angle))
        if self.spins is None or self.after:
            game.darkness = round(0.22 - 0.17 * high, 2) if self.spins is None else 0.05
            self.glow.alpha = round(0.62 + 0.38 * high, 2)
        if self.gold:
            for i, lamp in enumerate(self.lamps):                      # the lamps are bright where he goes by, and in the end the light runs all the way around
                if self.day > 14:
                    seen = 1 if (i - int(game.time * 9)) % 3 else 0.2
                else:
                    seen = 1 if game.bars.state != "turns" or math.cos(math.radians(24 * (i + 1) - self.spins)) > 0.7 else 0.3
                if lamp.alpha != seen:
                    lamp.alpha = seen
        for wheel, x, fast in self.wheels:
            wheel.x = camera + self.on_wall(x)
            wheel.angle = fast * (camera * 0.4 + game.time * 14 - (self.spins or 0) * 0.5)
        flickers = int(game.time * 12)
        for i, (flame, x) in enumerate(self.flames):
            x = self.on_wall(x)
            flame.x, flame.shines = camera + x, 0 if 90 < x < 550 else 52
            if flickers != self.flicker:
                flame.alpha = round(0.8 + 0.2 * math.sin(flickers * (0.7 + 0.13 * i) + i), 2)
        self.flicker = flickers
        self.pit.step(camera)
        self.front.step(camera)
        fast = clamp((camera - self.was) / dt, 0, 300) if dt else 0
        self.was = camera
        self.runs += (fast - self.runs) * min(1, dt * 4)
        for i, girl in enumerate(self.team):                           # they run along, and they're always a bit late
            far = self.places[i] - self.at[i]
            self.at[i] += clamp(far, -230 * dt, 230 * dt)
            girl.x = camera + self.at[i] - self.runs * 0.12
            if self.runs > 36 or abs(far) > 2:
                girl.play("walk", 0.55, again=True)
            elif girl.playing:
                girl.stop()
        while self.day < min(15, int(gone)):
            self.day += 1
            self.light_up()

    def on_wall(self, x):
        """Where something on the wall is on the screen right now."""
        return (x - self.game.camera * WALL + 200) % WIDE - 200

    def light_up(self):
        """One more day is over, so one more lamp is lit."""
        a = math.radians(24 * self.day)
        x, y = MX + R * math.sin(a), MY - R * math.cos(a)
        lamp = Actor("day_lamp", self.game.camera + x, 14, z=14 - y, joint="middle", shadow=False)
        self.fixed.append((lamp, x))
        lamp.pop(2)
        self.lamps.append(lamp)
        self.game.ting(self.day)
