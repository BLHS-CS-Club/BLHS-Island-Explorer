"""How it looks from behind home plate. A ball that comes gets big fast, and one that's hit gets small again."""
import math

from minigame import Actor, Game, pictures

GROUND = 286                                           # the plate
MOUND = 212
DROP = 0.72                                            # when a bad one hits the ground on the way


def coming(f, deep=3.2):
    """How much of the way it has come on the screen, and how big it is. f is how much of its time is over."""
    d = deep + (1 - deep) * f
    return f / d, 1 / d


def leaving(f, deep=12):
    """The same for a ball that flies away."""
    d = 1 + (deep - 1) * f
    return f * deep / d, 1 / d


def mix(a, b, k):
    return a + (b - a) * k


def whole(wide, tall, names):
    """The poses of one figure keep the empty space round them, so he stays where he is when he moves."""
    for name in names.split():
        pictures(name + ".png", wide, tall, name, whole=True)


def fade_words(words, alpha):
    """Words always lie in front of everything, so they have to go while something stands in front of them."""
    for one in words:
        one.alpha = alpha


def shade(x, y, wide):
    """A shadow for somebody whose pictures are a lot wider than he is."""
    return Actor("shade", x, y + 1, scale=wide / 60, layer="floor", shadow=False)


class Pitch:
    """One ball on its way to the plate. hand is where it leaves the hand, to is where it gets to, and seconds how long that takes.

    bend  how far next to that it seems to go until shortly before the end
    lob   how high it goes on the way
    drops True when it hits the ground on the way
    """

    def __init__(self, n, kind, good, hand, to, seconds, bend=(0, 0), lob=0, drops=False, floor=(MOUND, GROUND), deep=3.2, size=1):
        self.n, self.kind, self.good, self.hand, self.to, self.seconds = n, kind, good, hand, to, seconds
        self.bend, self.lob, self.drops, self.floor, self.deep, self.size = bend, lob, drops, floor, deep, size
        self.time = 0
        self.speed = 1                                 # less is slow motion, only for the ball
        self.over = False
        self.ball = Actor("baseball", hand[0], floor[0], z=floor[0] - hand[1], scale=0.3 * size)
        self.place()

    @property
    def far(self):
        return self.time / self.seconds

    @property
    def left(self):
        """In how many seconds it's at the plate."""
        return (self.seconds - self.time) / self.speed

    def step(self, dt):
        self.time += dt * self.speed
        self.place()

    def place(self):
        f = self.far
        k, size = coming(min(f, 1.2), self.deep)
        size *= self.size
        late = max(0, 1 - f ** 3) * k
        x, y = mix(self.hand[0], self.to[0], k) + self.bend[0] * late, mix(self.hand[1], self.to[1], k) + self.bend[1] * late
        y -= self.lob * max(0, 4 * f * (1 - f))
        ground = mix(self.floor[0] - 6, self.floor[1], k)
        if self.drops:
            on = coming(DROP, self.deep)[0]
            y = mix(self.hand[1], mix(self.floor[0] - 6, self.floor[1], on) - 6, k / on) if f < DROP else ground - 30 * size * math.sin(math.pi * min(1, (f - DROP) / 0.35))
        self.ball.x, self.ball.y, self.ball.scale = x, ground, size
        self.ball.z = max(0, ground - y - 14 * size)
        self.ball.angle = f * 700


class Field(Game):
    """What all four games need: a line on top that says what there is to do, and comes back after everything else up there."""
    now, news = (None, None), 0

    def job(self, text=None, sub=None):
        if (text, sub) != self.now:
            self.now = text, sub
            if self.time >= self.news:
                self.call(text, sub)

    def tell(self, text, sub=None, seconds=2.6):
        """Something that just happened. After that the job is there again."""
        self.call(text, sub, seconds)
        self.news = self.time + seconds
        self.after(seconds + 0.05, self.job_again)

    def job_again(self):
        if self.time >= self.news and not self.over:
            self.call(*self.now)

    def so_far(self):
        """His points, and how many the next star needs."""
        n = len([g for g in self.goals if self.score >= g])
        return "%d points" % self.score if n > 2 else "%d of %d points" % (self.score, self.goals[n])


class Plate(Field):
    """What both games behind the plate need."""
    bounds = (0, GROUND, 640, GROUND)
