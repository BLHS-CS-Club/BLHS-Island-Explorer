"""What all four years of soccer need: the whistle, the panther in the speakers, long shadows, the line behind a ball and somebody who falls over."""
import math

from minigame import Actor, Game, Line, clamp


def circle(r):
    """The points of a circle. It's a bit flat, because we look at everything from a little above."""
    return [(r * math.cos(i * math.pi / 8), r * 0.8 * math.sin(i * math.pi / 8)) for i in range(17)]


def ring(r, color, wide=2):
    """A circle around its own x and y."""
    return Line(circle(r), color, wide)


def opens(r, *rings):
    """Makes rings that big. Their lines stay as thin as they are, and with scale they'd get fat."""
    for one in rings:
        if one.points[0][0] != r:
            one.points = circle(r)


class Shade(Actor):
    """The long shadow of somebody, toward us, because the light is behind them. A light tint and little alpha is a reflection in wet grass."""

    def __init__(self, who, tint="#0a1228", alpha=0.45, lean=0, sun=320):
        Actor.__init__(self, who.picture, who.x, who.y, layer="floor", joint="bottom", shadow=False, tint=tint, alpha=alpha)
        self.who, self.dark, self.lean, self.sun = who, alpha, lean, sun
        self.follows()

    def follows(self):
        """Does what they do. It lies on the grass, so whoever jumps gets away from it."""
        w = self.who
        if w.gone:
            return self.remove()
        self.picture, self.face, self.flip = w.picture, w.face, not w.flip
        # away from the light, which is far behind them at x = sun
        self.x, self.y = w.x, w.y + 1 + w.z * 0.6
        self.angle = 180 - w.angle - self.lean * (w.x - self.sun)
        self.scale, self.alpha = w.scale, self.dark * w.alpha


class Trail:
    """A thin line behind a ball that's gone again after half a second."""

    def __init__(self, color="#fff3cf", wide=2, long=0.4):
        self.line, self.long, self.spots = Line([], color, wide, layer="air"), long, []

    def follows(self, ball, dt):
        self.spots = [(age + dt, x, y) for age, x, y in self.spots if age + dt < self.long]
        if ball and not ball.gone:
            self.spots.append((0, ball.x, ball.y - ball.z - 9 * ball.scale))
        self.line.points = [(x, y) for age, x, y in self.spots] if len(self.spots) > 1 else []


class Soccer(Game):
    help = 0                                            # goes up when it goes badly, and then they're a bit slower
    speakers = ()

    # what there is to do right now, and until when something else stands up there
    now, busy = (None, None), 0

    def job(self, text=None, sub=None):
        """What there is to do right now. It stays on top while it's true, and comes back after everything else up there."""
        if (text, sub) != self.now:
            self.now = text, sub
            if self.time >= self.busy:
                self.call(text, sub)

    def news(self, text, seconds=2.5):
        """Something that just happened, and then the job is there again."""
        self.call(text, seconds=seconds)
        self.waits_for(seconds)

    def waits_for(self, seconds):
        self.busy = self.time + seconds
        self.after(seconds + 0.05, self.job_again)

    def job_again(self):
        if self.time >= self.busy and not self.over:
            self.call(*self.now)

    ends = False

    def before(self, seconds):
        """True once there are fewer seconds left than that."""
        return self.clock is None or self.clock < seconds

    def time_up(self):
        """The clock says so in every step, but it's only over once."""
        if not self.ends:
            self.ends, self.clock = True, None
            self.run(self.ending())

    def whistle(self, times=1):
        """The referee blows it once, or for a long time when it starts or when it's over."""
        self.sound("whistle_long" if times > 2 else "whistle")
        if times == 2:
            self.after(0.35, self.sound, "whistle")

    def growl(self):
        """That's what comes out of the speakers when the Panthers score at home."""
        self.run(self.growling())

    def growling(self):
        self.sound("growl")
        for s in self.speakers:
            s.say("GRRRRR", 1.3, big=True)
        for i in range(32):
            if i % 4 == 0:
                self.shake(3, 0.12)
                for s in self.speakers:
                    s.pop(1.2)
            yield 0.04

    shades = ()

    def shade(self, *who, **how):
        """Gives them a long shadow, and shades_go() in every update() moves all of them."""
        for one in who:
            one.shadow = False
            self.shades = list(self.shades) + [Shade(one, **how)]

    def shades_go(self):
        for one in self.shades:
            one.follows()
        self.shades = [one for one in self.shades if not one.gone]

    def steps(self, who, looks, every=9):
        """The next foot goes in front every few pixels. The first picture is how they stand."""
        x, y = who.x - who.was[0], who.y - who.was[1]
        far = math.sqrt(x * x + y * y)
        who.was = who.x, who.y
        who.far = who.far + far if far > 0.1 else 0
        who.picture = looks[1 + int(who.far / every) % (len(looks) - 1)] if who.far else looks[0]

    def falls(self, who, way=1, seconds=0.7):
        """Flat on the grass, and up again after a moment."""
        who.angle = 84 * way
        who.thump(2)
        self.after(seconds, self.gets_up, who)

    def gets_up(self, who):
        if not who.gone:
            who.angle = 0

    def luck(self, went_well):
        """Somebody it goes badly for gets a little more time, and somebody it goes well for a little less."""
        self.help = clamp(self.help + (-0.12 if went_well else 0.16), -0.35, 1)
