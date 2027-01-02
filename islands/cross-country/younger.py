"""Thor from the last three years. Every one of them runs exactly as fast as he did back then."""
import math

from golf import FINISH, MIDDLE
from minigame import Actor, Words, clamp, pictures

TIMES = (119, 104.9, 102.8)                              # 19:50, 17:29 and 17:08 on the clock
NAMES = ("freshman", "sophomore", "junior")
COLORS = ("#bdf5cf", "#dcc4f8", "#ffe08a")               # everybody has a color of his own, and his name has it too
TIRED = 5900                                             # where the freshman can't any more
# how the junior runs: until when, and how fast next to a race where every second is the same. In the sun he gets tired, and on the last straight he has something left
RACE = ((6, 1.08), (50, 1.0), (82, 0.982), (92, 0.99), (102.8, 1.04))
ALL = sum((till - (0, 6, 50, 82, 92)[n]) * fast for n, (till, fast) in enumerate(RACE))
LOOKS = ["%d" % n for n in range(1, 9)] + ["stands", "front", "cheers", "sits"]

pictures("state_younger.png", 76, 88, [who + "_" + look for who in NAMES for look in LOOKS], whole=True)


class Younger:
    def __init__(self, game, year, far, lane):
        self.game, self.year, self.seconds, self.lane, self.name = game, year, TIMES[year - 1], lane, NAMES[year - 1]
        if year == 1:
            self.seconds += 4 * min(2, game.lost_rounds)                # after a lost round the first star is easier to get
        self.began = far                                                # everybody has a spot at the start
        self.far, self.y, self.asleep, self.ahead = far, MIDDLE + lane, False, False
        self.body = Actor(self.name + "_1", self.far, self.y, joint=(38, 82))
        self.said, self.edge = False, 0                                 # edge is how far he's over at the side of the trail
        self.lift = 0                                                   # how far his name moves out of the way
        # what's left of the giant pumpkin, a hot dog from the food truck, and a lantern from the hill
        look, x, y = (("state_lid", 1, -53), ("state_hot_dog", 21, -34), ("state_lamp", 21, -3))[year - 1]
        self.thing = Actor(look, shadow=False)
        self.body.attach(self.thing, x, y)
        self.title = self.name[0].upper() + self.name[1:]
        self.label = Words(self.title, self.far, self.y - 80, 2, color=COLORS[year - 1], plate=True)
        self.glow, self.beaten, self.aside = None, 0, 0
        if year == 3:                                                   # you see his light through the fog
            self.glow = Actor("glow_yellow", layer="screen", shadow=False, scale=0.8, alpha=0, tint="#ffc890")

    def far_at(self, t):
        """Where he is after that many seconds. The spot at the start is worth less and less."""
        return self.way_so_far(t) + (self.began - 200) * clamp(1 - t / 8, 0, 1)

    def way_so_far(self, t):
        if self.year == 1:                                              # he sprints off, and then he can't any more
            if t < 11:
                return 200 + 385 * t
            if t < 17:
                return 4435 + 385 * (t - 11) - 27 * (t - 11) ** 2
            if t < 30:
                return min(TIRED, 5773 + 61 * (t - 17))
            return TIRED + (FINISH - TIRED) * (t - 30) / (self.seconds - 30)
        if self.year == 2:                                              # fast at first, and slower and slower
            k = t / self.seconds
            k = 1.08 * k - 0.08 * k * k
        else:
            k = began = 0
            for till, fast in RACE:
                k += (min(t, till) - began) * fast / ALL
                began = till
                if t < till:
                    break
        return 200 + (FINISH - 200) * k

    def way(self, x):
        """The first one wobbles, the second one runs around the outside of every bend, and the third one goes from flag to flag."""
        trail = self.game.trail
        middle, side = trail.middle(x), trail.bend_at(x)
        if self.year == 1:
            return middle + 12 * math.sin(x / 90) * (1 - self.edge) + 50 * self.edge
        if self.year == 2:
            return middle - side * 17
        return self.game.line_at(x, 11)

    def run(self, t, dt):
        game, was = self.game, self.far
        goal = self.far_at(t)
        self.edge = clamp((t - 14) / 3, 0, 1) - clamp((t - 30) / 2, 0, 1)
        self.far = max(was, min(goal, was + 460 * dt)) if t < self.seconds else FINISH + 60
        way = self.way(self.far) + (self.lane if self.far < 700 else 0)
        close = abs(self.far - game.thor.x) < 74 and t > 2              # he runs past behind Thor and never in front of him
        self.aside += ((min(0, game.thor.y - (44 if self.year == 2 else 24) - way) if close else 0) - self.aside) * min(1, dt * (9 if close else 2))
        self.y += (way + self.aside - self.y) * min(1, dt * 8)
        body = self.body
        body.x, body.y = self.far, self.y
        seen = -60 < self.far - game.camera < 720
        body.alpha = self.thing.alpha = 1 if seen else 0
        sits = self.year == 1 and self.far >= TIRED and t < 30          # he just sits down on the trail
        if sits != self.asleep:
            self.asleep = sits
            body.hop(8)
        body.picture = self.name + "_sits" if sits else self.step(self.far)
        self.thing.angle = 9 * math.sin(self.far / 23) if self.year == 3 else -6
        self.label.x, self.label.y = self.far, self.y - 78 - (12 if self.year == 1 else 0)
        if self.glow:
            self.shine(seen)
        if self.ahead and game.thor.x > self.far + 6 and t > 4:
            self.ahead = False
            game.passed(self)
        elif self.far > game.thor.x + 30:
            if not self.ahead and self.beaten and self.year == 3:
                game.caught(self)
            self.ahead = True
        gap = self.far - game.thor.x
        if self.year == 1 and t > 17 and not self.said and 0 < gap < 360:
            self.said = True
            body.say("I went out too fast!", 3)
        elif self.said and body.bubble and gap < 86:                    # before it lies on Thor's face
            body.hush()
        self.label.alpha = 1 if seen and abs(self.far - game.thor.x) < 420 and not body.bubble else 0

    def stand_still(self, face):
        """After the race."""
        self.body.picture = "%s_%s" % (self.name, face)
        self.thing.angle = 0

    def step(self, far):
        """Eight pictures are two steps, and those take him 144 pixels."""
        return "%s_%d" % (self.name, 1 + int(far / 18) % 8)

    def shine(self, seen):
        """The light of his lantern."""
        game, x = self.game, self.far - self.game.camera
        self.glow.x, self.glow.y = x + 22, self.y + 74
        self.glow.alpha = (0.5 + 0.35 * game.haze - 0.2 * game.day + 0.07 * math.sin(game.time * 11)) if seen else 0

    def cheer(self):
        """Both arms up, and what he carries goes up too."""
        self.body.picture = self.name + "_cheers"
        x, y, turn = ((1, -61, -4), (27, -64, -50), (-27, -48, 0))[self.year - 1]
        self.body.attach(self.thing, x, y)
        self.thing.angle = turn

    def stop(self):
        self.label.alpha = 0
        self.body.alpha = self.thing.alpha = 1
        if self.glow:
            self.glow.alpha = 0
