"""Heads together. The other one pushes and Thor pushes back, and as soon as a foot comes up, he lets him fly over his hip with his own push."""
import math
import random

from minigame import clamp, pictures

from mat import FLOOR

pictures("thor_holds.png", 104, 68, ["thor-tie-%d" % i for i in range(4)], whole=True)

PUSH = (1.2, 2.2)                                      # so long he pushes before his foot comes up
SLIDES, HELD, LEANS = 95, 12, 1.5                      # how fast he shoves you when you don't push back and when you do, and how long it takes until he lies on you with everything he has
FOOT = 1.1, .95, .6                                    # so long his foot is in the air, the first time, the second time and from then on
SOON, LEANED = .3, .12                                 # a throw that's this much too early still counts, and so much he has to have pushed back before
CHANGE, TWITCH = .45, .5                               # from the second throw on: how often he suddenly pulls the other way, and how often the foot only twitches first
EDGE = 170                                             # that far from the middle you're off the mat
FLIES, LIES, AGAIN, EARLY, OFF = .8, .5, .6, .8, 1.2   # how long he flies and lies there, how long it takes until they hold each other again, and what too early and off the mat cost
THOR, HIM = -31, 27                                    # where they stand, seen from the middle between them


class Tie:
    """act is "comes", "push", "foot", "flies", "lies", "trips" or "off", and way is the side he pushes to."""
    rate, taught, against, twitch, shown = 1, False, False, 0, 0

    def __init__(self, game, him, plan=None):
        self.game, self.him, self.plan = game, him, plan
        self.x, self.way, self.lean, self.time, self.dust = 0.0, -1, 0.0, 0.0, 0.0
        self.throws = self.outs = self.early = 0
        self.over = False
        self.comes(AGAIN)

    # ---- one after the other

    def comes(self, long):
        """Both of them walk up to each other. When he lies on the other side of Thor he jumps right over his head, so they always look at each other."""
        self.act, self.clock, self.long = "comes", long, long
        self.from_thor, self.from_him = self.game.thor.x, self.him.x
        self.over_him = self.him.x < self.game.thor.x + 20
        if self.over_him:
            self.him.stop()
            self.game.sound("whoosh")
        self.him.does, self.him.face = "rolls" if self.over_him else None, "west"

    def push(self):
        """A new push, always to one side, and later in the match not only to that one."""
        self.act, self.lean, self.fake, self.change = "push", 0.0, 0, 0
        if self.plan:
            self.way, self.left = self.plan.pop(0)
            return
        self.way, self.left = random.choice((-1, 1)), random.uniform(*PUSH) * max(1, self.game.ease)
        # nobody gets pushed off the mat by the first push from the edge
        if abs(self.x) > 90:
            self.way = -1 if self.x > 0 else 1
        if self.throws:
            self.change = self.left * random.uniform(.35, .6) if random.random() < CHANGE else 0
            self.fake = random.uniform(.35, .6) if random.random() < TWITCH and self.throws > 1 and not self.game.lost_rounds else 0

    def is_comes(self, dt):
        if self.clock <= 0:
            self.game.sound("tap")
            self.push()

    def is_push(self, dt):
        game = self.game
        self.against = game.way(320 + self.x, 12) == -self.way
        self.x += self.way * (HELD if self.against else SLIDES if self.throws > 1 else .8 * SLIDES) * dt
        self.lean = min(1, self.lean + dt / LEANS) if self.against else max(0, self.lean - dt)
        self.left -= dt
        self.dust -= dt
        if self.dust < 0:
            self.dust = .3
            game.burst("dust", (320 + self.x + (THOR if self.way < 0 else HIM) + 10 * self.way, FLOOR), 3)
            game.sound("cloth" if self.against else "slide")
        if self.change and self.left < self.change:
            self.way, self.change, self.left = -self.way, 0, self.left + .5
            game.sound("whoosh")
        if self.fake and self.left < self.fake:
            self.twitch, self.fake = .2, 0
        if abs(self.x) > EDGE:
            self.outs += 1
            self.act, self.clock = "off", .5
            game.off_the_mat()
        elif self.left <= 0 and self.plan:
            self.push()
            game.sound("whoosh")
        elif self.left <= 0:
            if self.lean > LEANED:
                self.act, self.clock, self.shown = "foot", FOOT[min(self.throws, 2)] * max(1, game.ease) * (1.35 if game.by_mouse else 1), 0
                game.foot_is_up(self)
            else:
                self.push()

    def is_foot(self, dt):
        if self.clock <= 0:
            self.game.bad(self.game.thor, "Too late!")
            self.push()

    def is_flies(self, dt):
        if self.clock <= 0:
            self.act, self.clock = "lies", LIES
            self.him.lie(self.to, self.way)
            self.throws += 1
            self.game.threw(self)

    def is_lies(self, dt):
        if self.clock <= 0 and not self.over:
            if self.him.x > self.game.thor.x:
                self.him.rise(.2)
            self.x *= .5
            self.comes(AGAIN)

    def is_trips(self, dt):
        if self.clock <= 0:
            self.comes(.3)

    def is_off(self, dt):
        if self.clock <= 0:
            self.x = 0.0
            self.comes(OFF)

    # ---- what Thor can do

    def space(self):
        game = self.game
        if self.act == "foot" or self.act == "push" and self.left < SOON and self.lean > LEANED and not self.plan:
            self.taught = True
            self.act, self.clock = "flies", FLIES
            self.high = 44 + 60 * self.lean
            self.from_ = self.him.x
            self.to = clamp(320 + self.x + self.way * 104, 96, 544)
            game.sound("whoosh")
        elif self.act == "push":
            self.early += 1
            self.act, self.clock = "trips", EARLY
            game.bad(game.thor, "Too early!", 10)

    def right(self):
        if self.act == "foot":
            return "space"
        if self.act == "push":
            return "left" if self.way > 0 else "right"

    # ---- every step

    def update(self, dt):
        dt *= self.rate
        self.time += dt
        self.clock -= dt
        self.twitch -= dt
        getattr(self, "is_" + self.act)(dt)
        self.place()

    def place(self):
        """Where both of them are, and how much they lean."""
        thor, him, act, way, t = self.game.thor, self.him, self.act, self.way, self.time
        mid = 320 + self.x
        thor.y, thor.joint, thor.flip = FLOOR, "bottom", False
        if act in ("comes", "off"):
            u = clamp(1 - self.clock / self.long, 0, 1) if act == "comes" else 0
            if act == "comes":
                x = self.from_thor + (mid + THOR - self.from_thor) * u
                thor.picture = "thor-runs%d" % (int(abs(x - self.from_thor) / 11) % 8 + 1) if abs(mid + THOR - self.from_thor) > 8 and u < 1 else "thor-stands"
                thor.flip, thor.x = mid + THOR < self.from_thor - 30, x
                him.x = self.from_him + (mid + HIM - self.from_him) * (min(1, u / .8) if self.over_him else u)
            thor.angle = thor.z = him.angle = him.z = 0
            if act == "comes" and self.over_him:
                k = min(1, u / .8)
                him.does, him.z, him.angle = ("rolls", 14 + 4 * 104 * k * (1 - k), 450 * k) if k < 1 else (None, 0, 0)
        elif act in ("push", "trips", "foot"):
            him.does, him.face = "grabs", "west"
            k = self.lean if self.against or act == "foot" else 0
            shake = math.sin(t * 66) * (.5 + 1.3 * k) if act == "push" else 0
            step = 2 * abs(math.sin(t * 11)) if act == "push" and not self.against else 0
            thor.picture = "thor-tie-3"
            thor.angle, him.angle = (4 + 10 * k, -4 - 10 * k) if k else (8 * way, 8 * way)
            # the more they lean the further back their feet are, so their heads never get closer than that
            back = 44 * math.sin(math.radians(4 + 10 * k)) if k else 0
            thor.x, him.x = mid + THOR + shake - back, mid + HIM - shake + back
            thor.z, him.z = step, 2 - step if step else 0
            if self.twitch > 0:
                him.angle, him.z = him.angle + 7 * way, 3
            if act == "foot":
                # he has so much push that one foot doesn't touch the mat anymore
                him.angle, him.z, him.x = 27 * way, 10, him.x + 7 * way
                thor.angle = 5 * way
            elif act == "trips":
                thor.picture, thor.angle, thor.z = "thor-runs2", 26 * way * math.sin(math.pi * clamp(self.clock / EARLY, 0, 1)), 0
        elif act == "flies":
            u = clamp(1 - self.clock / FLIES, 0, 1)
            him.does = "rolls"
            him.x, him.z, him.angle = self.from_ + (self.to - self.from_) * u, 4 * self.high * u * (1 - u) + 14 * (1 - u), 540 * way * u
            # he turns his hip in and lets go
            thor.x, thor.z = mid + THOR * (1 - u) + 8 * way * u, 0
            thor.picture, thor.flip, thor.angle = "thor-tie-1" if u < .3 else "thor-dives1" if u < .75 else "thor-stands", way < 0 and u > .12, 14 * way * math.sin(math.pi * u)
        elif act == "lies":
            thor.picture, thor.angle, thor.z = "thor-stands", 0, 0
