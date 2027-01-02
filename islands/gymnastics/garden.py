"""The old winter garden where state is. Its wall goes by slower than the floor, people stand on the balcony, and behind the glass it gets dark and light again."""
import math
import random

from minigame import Actor, clamp, crowd

WIDE, SLOW, FOOT = 688, 0.45, 240                       # one piece of the wall, how much it moves next to the floor, and where it ends
NEAR, CLOSE = 512, 1.3                                 # the leaves right in front of us, and how much they move
LAMPS = (65, 243, 418, 592)                            # where the lamps are on a piece of the wall
PEOPLE = "#1f8f86 #23252f #7d3f48 #3f4f86 #c9a15a #4d6b52 #8c8fa6"


class Garden:
    """The place. night goes from 0 on Friday at five to 1 in the middle of the night, and day is 1 once the sun is up."""

    def __init__(self, game):
        self.game, self.t, self.night, self.day, self.snows, self.shift, self.low, self.down = game, 0, 0, 0, 1, 0, 0, False
        self.skies = {name: self.far("six_sky_" + name, y, alpha=on, z=y - 238) for name, y, on in (("dusk", -4, 1), ("night", -3, 0))}
        self.sun = []
        self.snow = [self.far(name, 1) for name in ("six_snow_far", "six_snow_near") for _ in range(2)]
        self.walls = [[self.wall("six_garden_night", 3, i), self.wall("six_garden_front_night", FOOT, i)] for i in range(2)]
        self.fans = [crowd("stand", rows=2, colors=PEOPLE, x=0, y=208, wide=660, layer="floor", step=12, full=0.86, tint="#b3a4c4", mix=3 + i) for i in range(2)]
        self.glows = [[self.far("six_lamp_light", 5, joint="middle") for _ in LAMPS] for _ in range(2)]
        self.leaves = [Actor("six_leaves_dark", 0, 396, layer="air", shadow=False) for _ in range(3)]
        self.floors, self.sun_at, self.beams = [], (400, 330), None
        self.update(0)

    def far(self, name, y, **more):
        return Actor(name, 0, y, layer="floor", shadow=False, **more)

    def wall(self, name, y, i, foot=FOOT, **more):
        return Actor(name, 0, y, z=y - foot, layer="floor", shadow=False, flip=i == 1, **more)

    def update(self, dt):
        self.t += dt
        cam = self.game.camera
        for sky in self.skies.values():
            sky.x = cam + 320
        left = cam * SLOW + self.shift
        first = int((left - 24) // WIDE)
        for k in (first, first + 1):
            x, i = cam + k * WIDE + WIDE / 2 - left, k % 2
            for part in self.walls[i] + [self.fans[i]]:
                part.x = x
            for n, glow in enumerate(self.glows[i]):
                off = LAMPS[n] - WIDE / 2
                glow.x, glow.z = x + (-off if i else off), glow.y - 112
                glow.alpha = (0.55 + 0.08 * math.sin(self.t * 7 + n * 2 + k) + 0.05 * math.sin(self.t * 17 + n)) * (1 - 0.6 * self.day)
        first = int((cam - 24) // WIDE)
        for k in (first, first + 1):
            if self.floors:
                self.floors[k % 2].x = self.floors[2 + k % 2].x = k * WIDE + WIDE / 2
        self.low += ((70 if self.down else 0) - self.low) * min(1, dt * 5)  # the leaves go down while he has to see where he lands
        near = cam * CLOSE
        first = int((near - 24) // NEAR)
        for k in range(first, first + 3):
            for n in range(k % 3, len(self.leaves), 3):
                one = self.leaves[n]
                one.z = -self.low
                one.x, one.flip, one.angle = cam + k * NEAR + NEAR / 2 - near, k % 2 == 1, 0.8 * math.sin(self.t * 1.3 + k)
        for i, one in enumerate(self.snow):
            down = (self.t * (34 if i < 2 else 58) + i * 40) % 320
            one.x, one.z = cam + 320 + 14 * math.sin(self.t * 0.4 + i), one.y - (down + 320 * (i % 2))
            one.alpha = 0.8 * self.snows
        for one in self.sun:
            one.x, one.z = cam + self.sun_at[0], one.y - self.sun_at[1]
        if self.sun:
            self.sun[2].alpha = self.day * (0.42 + 0.08 * math.sin(self.t * 1.7))
        if self.beams:
            self.beams.x, self.beams.alpha = cam + 320 + 10 * math.sin(self.t * 0.3), self.day * (0.5 + 0.12 * math.sin(self.t * 0.9))

    def window(self, cam, x):
        """Moves the wall while nobody can see it, so that an arch without leaves in the middle is at x when the view is at cam."""
        off = (506 - x - cam * SLOW) % (2 * WIDE)
        self.shift = off if off < WIDE else off - 2 * WIDE

    def late(self, k):
        """It gets dark outside. k goes from 0 to 1."""
        self.night = k
        if "night" in self.skies:
            self.skies["night"].alpha = k

    def morning(self):
        """Gets everything ready that the sun is going to light."""
        self.skies["dawn"] = self.far("six_sky_dawn", -2, alpha=0, z=-2 - 238)
        self.sun = [self.far(name, -1, joint="middle", alpha=0) for name in ("six_sun_light", "six_sun_disc")]
        self.sun.append(self.far("six_sun_light", FOOT + 2, joint="middle", alpha=0))              # and it dazzles a little
        for i, wall in enumerate(self.walls):
            wall += [self.wall("six_garden_day", 4, i, alpha=0), self.wall("six_garden_front_day", FOOT + 1, i, alpha=0)]
        self.beams = Actor("six_sun_beams", 0, 342, layer="air", shadow=False, alpha=0)
        self.floors = [self.wall("six_garden_floor", FOOT - 2, i, foot=FOOT + 76) for i in range(2)]             # so the sun is behind it
        self.floors += [self.wall("six_garden_floor_day", FOOT - 1, i, foot=FOOT + 76, alpha=0) for i in range(2)]
        self.leaves += [Actor("six_leaves_day", 0, 397, layer="air", shadow=False, alpha=0) for _ in range(3)]

    def dawn(self, k):
        """The sun comes up. k goes from 0 to 1."""
        self.day, self.snows = k, max(0, self.snows - k)
        for one in [w for wall in self.walls for w in wall[2:]] + self.floors[2:] + self.leaves[3:]:
            one.alpha = k
        self.skies["dawn"].alpha = k
        for one in self.sun[:2]:
            one.alpha = clamp(k * 2, 0, 1)
        for fans in self.fans:
            fans.tint = "#b3a4c4" if k < 0.5 else "#ffe2bc"
        if k >= 1 and "night" in self.skies:
            self.tidies()

    def tidies(self):
        """Everything of the night is behind the morning now, so it can go."""
        old = [self.skies.pop(name) for name in list(self.skies) if name != "dawn"] + self.snow + self.floors[:2] + self.leaves[:3]
        for one in old + [w for wall in self.walls for w in wall[:2]]:
            one.remove()
        self.walls, self.leaves, self.floors, self.snow = [wall[2:] for wall in self.walls], self.leaves[3:], self.floors[2:] * 2, []
