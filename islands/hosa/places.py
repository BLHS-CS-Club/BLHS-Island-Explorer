"""Where he flies around in the bear: the lungs, the heart and the glass eye.
Every place is hot at first, and with every right letter it gets a bit healthier."""
import math
import random

from giant import soft
from minigame import Actor, Words, clamp, pictures

for GLOW in ("lungs_bulbs", "lungs_hot_bulbs"):
    pictures(GLOW + ".png", 688, 384, GLOW, whole=True)


class Place:
    """One part of the bear. game.wind is what it does to everything that floats in there."""
    cold, hot, first, big = "lungs", "lungs_hot", (0, 1), 1
    parts = {}

    def __init__(self, game):
        self.game, self.word, self.t = game, None, 0
        self.slide = self.pulls = self.cool = self.shown = self.off = self.up = 0
        self.walls = [self.wall(self.cold, 343)] + ([self.wall(self.hot, 344)] if self.hot else [])
        self.threads = [Actor("loose_threads", x, 400, z=430 + up, joint="top", layer="air", shadow=False, scale=size, flip=flip)
                        for x, up, size, flip in ((6, 0, 1, False), (640, 26, 1.1, True), (470, 150, 0.9, False))]
        self.at = [6, 640, 470]
        self.step(0)

    def wall(self, picture, y):
        return Actor(picture, 320, y, z=y - 150, joint="middle", layer="floor", shadow=False)

    def step(self, dt):
        """It shifts a little against his way, so it's behind him and not under him."""
        game = self.game
        self.t += dt
        self.shown = soft(self.shown, self.cool, dt, 3)
        self.off, self.up = soft(self.off, (320 - game.x) * 0.04, dt, 4), soft(self.up, (150 - game.y) * 0.06, dt, 4)
        self.lives(dt)
        for wall in self.walls:
            self.puts(wall)
        if self.hot:
            self.walls[1].alpha = 1 - self.shown
        for x, thread in zip(self.at, self.threads):
            thread.x = x + self.slide * 1.5 + self.off * 2.4 - self.pulls * 2
            thread.angle = 4 * math.sin(self.t * 1.1 + x) - game.wind[0] * 0.08

    def puts(self, wall, x=0, y=0):
        # it never goes so far to the side that you'd see where the painting ends
        room = 344 * self.big - 342
        wall.x, wall.z, wall.scale = 320 + self.slide + clamp(self.off - self.pulls + x, -room, room), wall.y - 150 - self.up - y, self.big

    def lives(self, dt):
        """What this place does by itself."""

    def begins(self, word):
        self.word, self.t = word, 0
        self.cooler(0)

    def shines(self, much):
        """A word is done, and everything in here that can glow lights up."""

    def rocks(self, spin, fast):
        """The board with the word hangs in here too, so it feels what this place does."""
        board = self.game.rack
        if board and not board.leaves:
            board.spin += spin
            board.fast += fast

    def cooler(self, k):
        low, high = self.parts.get(self.word, (0, 1))
        self.cool = low + (high - low) * k

    def ends(self):
        self.cooler(1)
        self.word = None
        self.game.wind[0] = self.game.wind[1] = 0

    def go(self):
        for thing in self.walls + self.threads:
            thing.remove()


class Lungs(Place):
    """He breathes slowly, he coughs, and later there are germs in here."""
    parts = {"FEVER": (0, 0.35), "COUGH": (0.35, 0.65), "PNEUMONIA": (0.65, 1), "ASTHMA": (1, 1)}

    def __init__(self, game):
        self.glow = 1
        Place.__init__(self, game)
        # the bulbs only burn between two words, because the letters are as white as they are
        self.bulbs = [self.wall("lungs_bulbs", 345), self.wall("lungs_hot_bulbs", 346)]
        self.walls += self.bulbs
        self.step(0)

    def shines(self, much):
        self.glow = much

    def lives(self, dt):
        game, wind = self.game, self.game.wind
        breath = math.sin(self.t * 0.785)
        if self.word == "ASTHMA":
            # that's how it feels when the way for the air is too small
            breath = math.sin(self.t * 4)
        self.big = 1.05 + 0.022 * breath
        self.glow = soft(self.glow, 0.1 + 0.1 * breath if self.word else 0.75 + 0.2 * breath, dt, 2.2)
        if len(self.walls) > 2:
            self.bulbs[0].alpha, self.bulbs[1].alpha = self.glow, self.glow * (1 - self.shown)
        if self.word in ("PNEUMONIA", "ASTHMA"):
            wind[1] = -34 * math.cos(self.t * 0.785)
        if self.word == "COUGH":
            k = self.t % 2.6
            was = (self.t - dt) % 2.6
            if was < 1.6 <= k:
                game.sound("sail")
            if was > k:
                game.sound("blow")
                game.shake(5, 0.3)
                self.koff()
                self.rocks(70, 0)
            if self.t < 1.6:
                wind[0] = 0
            elif k > 1.6:
                wind[0] = -60 * math.sin((k - 1.6) * 3.14)
            else:
                wind[0] = 190 * max(0, 1 - k / 0.9)
                self.big += 0.03 * max(0, 1 - k / 0.4)

    def koff(self):
        """Out it comes, with everything that's loose in there."""
        game = self.game
        game.run(self.flies_by(Words("koff!", 40, random.uniform(90, 200), size=2, color="#ffe3f4", angle=-8)))
        for i in range(9):
            game.fluff.fly(-10, random.uniform(30, 280), 213, random.uniform(500, 800), random.uniform(-60, 60), 1, 1.7)

    def flies_by(self, word):
        for i in range(44):
            word.x += 10
            word.scale += 0.015
            word.alpha = 1 - max(0, i - 24) / 20
            yield
        word.remove()

    def begins(self, word):
        Place.begins(self, word)
        if word == "PNEUMONIA":
            for i in range(3):
                self.game.after(2.5 + i * 3.5, self.game.germ_comes, i)


class Heart(Place):
    """72 beats a minute. Every beat pushes the letters away from the middle, and then they float back."""
    cold, hot = "heart_hall", "heart_hall_hot"

    def __init__(self, game):
        self.beat, self.kick = 0.4, 0
        Place.__init__(self, game)

    def lives(self, dt):
        game = self.game
        self.beat += dt * 1.2
        if self.beat >= 1:
            self.beat -= 1
            self.kick = 1
            game.sound("heartbeat")
            for bead in game.free:
                dx, dy = bead.x - 320, 50 - bead.z
                far = math.sqrt(dx * dx + dy * dy) or 1
                bead.vx += dx / far * 62
                bead.vy += dy / far * 62
                bead.pop(1.2)
            self.rocks(random.choice((-9, 9)), 60)
        for bead in game.free:
            bead.vx -= (bead.x - 320) * 0.32 * dt
            bead.vy -= (40 - bead.z) * 0.95 * dt
        self.kick = max(0, self.kick - dt * 5)
        self.big = 1.035 + 0.05 * self.kick
        if self.word:
            dx, dy = game.x - 320, game.y - 150
            far = math.sqrt(dx * dx + dy * dy) or 1
            game.wind[0], game.wind[1] = 110 * self.kick * dx / far, 110 * self.kick * dy / far


class Eye(Place):
    """It's dark behind his glass eye. The lid goes up a bit with every letter, and outside is Spirit Harbor."""
    cold, hot, big = "eye_view", None, 1.1

    def __init__(self, game):
        self.now, self.to, self.sees, self.age, self.gulls = [0, 0], (0, 0), 3, 0, []
        Place.__init__(self, game)
        self.lid, self.cave = self.wall("eye_lid", 344), self.wall("eye_cave", 346)
        self.walls += [self.lid, self.cave]
        # outside is a harbor, so gulls fly by. they're behind the lid and behind the ring around the glass
        self.gulls = [Actor("gull", 320, 343.5, layer="floor", joint="middle", scale=0.55 + 0.15 * i, tint=("#d9a58c", "#efc0a0", "#ffe0c4")[i], shadow=False) for i in range(3)]
        self.threads += self.gulls
        self.step(0)

    def lives(self, dt):
        game = self.game
        # when he's about to sneeze it all gets pulled to the side, and bigger, so there's never an edge to see
        self.big = 1.12 + 0.004 * abs(self.pulls)
        self.age += dt
        for i, gull in enumerate(self.gulls):
            way = -1 if i == 1 else 1
            far = (self.age * (24 + 11 * i) + i * 150) % 460 - 230
            gull.x, gull.flip = 320 + way * far + self.now[0] * 0.6 + self.slide - self.pulls, way < 0
            gull.z = 343.5 - 92 - 30 * i + 9 * math.sin(self.age * 1.3 + i * 2)
            gull.picture = "gull-flap" if math.sin(self.age * 9 + i * 2) > 0 and math.sin(self.age * 1.1 + i) > -0.3 else "gull"
        game.darkness = 0.24 * (1 - self.shown)
        game.thor.light = 170 if game.darkness > 0.02 else 0
        if self.word:
            self.sees -= dt
            if self.sees < 0:
                # he looks somewhere else, and everything in here goes along
                self.sees = 3
                self.to = random.choice([(46, 8), (-46, 8), (30, -14), (-30, -14), (0, 0)])
                self.rocks((self.to[0] - self.now[0]) * 0.5, 0)
                game.sound("cloth")
            x, y = soft(self.now[0], self.to[0], dt, 7), soft(self.now[1], self.to[1], dt, 7)
            if dt:
                game.wind[0], game.wind[1] = (x - self.now[0]) / dt * 0.8, (y - self.now[1]) / dt * 0.8
            self.now = [x, y]
        else:
            self.now = [soft(k, 0, dt, 4) for k in self.now]

    def puts(self, wall):
        x, y = self.now
        if wall.picture == "eye_view":
            Place.puts(self, wall, x * 0.3, y * 0.3)
        elif wall.picture == "eye_lid":
            Place.puts(self, wall, x, y - 400 * self.shown)
        else:
            Place.puts(self, wall, x, y)

    def go(self):
        self.game.darkness = 0
        self.game.thor.light = 0
        Place.go(self)
