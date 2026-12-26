"""What every year of choir has: notes as steps of a scale, a voice you can see, and somebody who sings."""
import math

from minigame import Actor, Line, people, pitch

SCALE = (0, 2, 4, 5, 7, 9, 11)
GOLD, PALE, SHAKY = "#ffd36b", "#bfe6ff", "#ff7a6b"
SINGERS = ["girl-curls", "boy-green-hoodie", "girl-black-headscarf", "boy-knit-hat", "girl-red-braids", "boy-gray-jersey", "girl-blond-curls"]
people(" ".join(SINGERS))


def pitch_of(step):
    """The note of a step of the scale, counted from middle C."""
    return 60 + 12 * (step // 7) + SCALE[step % 7]


def step_of(note):
    """The other way round, for a white key like "E4" or 64."""
    n = pitch(note) - 60
    return SCALE.index(n % 12) + 7 * (n // 12)


def soft(k):
    """From 0 to 1, slowly at both ends."""
    k = max(0, min(1, k))
    return k * k * (3 - 2 * k)


class Ribbon(Line):
    """A voice, as a ribbon of light that comes out of somebody's mouth."""

    def __init__(self, color=GOLD, wide=5, **settings):
        self.glow = Line([], color, wide * 2.6, alpha=0.25)
        Line.__init__(self, [], color, wide, **settings)

    def show(self, points, color=None, wide=None):
        self.points = points
        self.glow.points = points
        if color:
            self.color = self.glow.color = color
        if wide:
            self.wide, self.glow.wide = wide, wide * 2.6

    def hide(self):
        self.show([])

    def wave(self, x, y, x2, y2, much, turn, long=60, n=16):
        """From here to there, and it shakes that much on the way."""
        out = []
        for i in range(n + 1):
            k = i / n
            at = x + (x2 - x) * k
            out.append((round(at, 1), round(y + (y2 - y) * soft(k * 1.6) + much * soft(k * 3) * math.sin(at * 6.283 / long - turn), 1)))
        self.show(out)


class Singer(Actor):
    """Somebody who sings. mouth is where the voice comes out."""

    @property
    def mouth(self):
        return self.x + 6, self.y - 27 * self.scale


class Sung:
    """Somebody who sings for as long as you want and slides from note to note.

    A recording only sounds like a person close to the note it was sung on, so there are a few of them that start on
    different notes and all sing the same thing, and only the one that's closest can be heard.
    """

    def __init__(self, game, starts="D4 G4 B4 D5", instrument="aah"):
        self.starts = [pitch(n) for n in starts.split()]
        self.voices = [game.voice(instrument) for n in self.starts]
        self.near = 0
        self.awake = False

    def sing(self, note, loud=0.7):
        if loud <= 0:
            return self.quiet()
        best = min(range(len(self.starts)), key=lambda i: abs(self.starts[i] - note))
        if abs(self.starts[best] - note) + 0.7 < abs(self.starts[self.near] - note):
            self.near = best
        for i, v in enumerate(self.voices):
            # the first time each one is on its own note, that's how it finds its recording
            v.note = round(note, 2) if self.awake else self.starts[i]
            v.loud = round(loud, 2) if i == self.near and self.awake else 0.01
        self.awake = True

    def quiet(self):
        self.awake = False
        for v in self.voices:
            v.loud = 0
