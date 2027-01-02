"""Choir, the first year. They go caroling in Tehaleh, and Thor's voice is a line of light that he steers into the dark windows.

The street is the tune. Every note is a house, and its window is as high as the note, so he can see Jingle Bells
against the moon before he sings it. What's in front of his voice is cold and blue, and what's behind it is gold.
"""
import math
import random

from minigame import Actor, Game, KeyPlate, Line, Words, clamp, people, pictures, pitch, tune

from voices import GOLD, PALE, SHAKY, SINGERS, Ribbon, Singer, Sung, soft

BEAT, FAR = 0.55, 60                                   # a beat takes half a second, and the street is that long for each
TIP, HIGH, LOW = 290, 40, 238                          # where the end of his voice is on the screen
BASE = 264                                             # where the houses stand
STEP, G4 = 22, 150                                     # one note up is that much higher, and this is where a G is
COLD, SHADOW = (58, 84, 168), "#3a54a8"
AT_HOME = ["grandmother", "boy-teal-sweater", "sister", "neighbor", "girl-braids", "fisherman", "cousin", "boy-red-hair", "baker", "girl-headscarf", "friend", "cook"]
people(" ".join(AT_HOME))
pictures("fronts.png", 76, 264, ["front%d_%d" % (c, s) for c in range(5) for s in range(-3, 5)] + ["plain%d_%d" % (c, s) for c in range(5) for s in range(5)])
pictures("lows.png", 76, 136, "low0 low1 low2")
pictures("leaning.png", 52, 40, ["leaning%d" % n for n in range(12)], whole=True)
pictures("windows.png", 48, 58, "window window_lit window_gone baby baby_lit", whole=True)
pictures("long_windows.png", 218, 58, "long long_lit long_gone", whole=True)
pictures("bulbs.png", 14, 18, "bulb bulb0 bulb1 bulb2 bulb3 bulb4", whole=True)
pictures("note_lamps.png", 33, 45, "lamp lamp_lit", whole=True)
# how high the branches of the tree are and how far they go to each side
BRANCHES = [(43, 60), (69, 53), (97, 47), (120, 41), (141, 33), (158, 25), (174, 0)]

RAINBOW = ["#ff6b5e", "#ffd36b", "#6fdc8c", "#6bc7ff", "#d58bff"]

JINGLE = "B4 B4 B4*2 B4 B4 B4*2 B4 D5 G4 A4 B4*4 C5 C5 C5*2 C5 B4 B4*2 B4 A4 A4 B4 A4*2 D5*2"
DECK = "D5*2 B4 A4 G4 A4 B4 G4"
FALALA = [(0, "A4"), (0.5, "B4"), (1, "C5"), (1.5, "A4"), (2, "B4"), (3.5, "A4"), (4, "G4"), (5, "F#4"), (6, "G4")]
# we wish you a merry christmas, for two: beat, his note, hers. one goes up while the other goes down
WISH = [(0, "C5", "E4"), (2, "C5", "E4"), (3, "A4", "F4"), (5, "A4", "F4"), (6, "D5", "D4"), (8, "D5", "D4"), (9, "B4", "G4"), (11, "G4", "D4"),
        (12, "E5", "E4"), (14, "E5", "E4"), (15, "C5", "A4"), (17, "G4", "E4"), (18, "A4", "F4"), (20, "B4", "D4"), (21, "C5", "E4")]
# good tidings we bring. the two have crossed, so now she has the tune and he's the low one
TIDINGS = [(24, "E4", "C5"), (25, "E4", "C5"), (26, "E4", "C5"), (27, "G4", "B4"), (30, "E4", "C5"), (31, "D4", "B4"), (32, "F4", "A4"), (33, "E4", "G4"),
           (36, "G4", "E5"), (37, "F4", "D5"), (38, "A4", "C5"), (40, "E4", "G4"), (42, "F4", "A4"), (43, "D4", "D5"), (44, "G4", "B4"), (45, "E4", "C5")]
# what everybody else hums. the first one is the men, and the others come in when more people are awake
CHORDS = {"G": "G2 G3 D4 B3 G4 B4", "C": "C3 G3 E4 C4 G4 C5", "D": "D3 A3 F#4 D4 A4 D5", "A": "A2 A3 E4 C#4 G4 A4", "F": "F2 A3 F4 C4 A4 C5", "E": "E3 G#3 E4 B3 G#4 B4",
          "Am": "A2 A3 E4 C4 A4 C5", "Dm": "D3 A3 F4 D4 A4 D5"}


def steps(note):
    """How many white keys a note is over the G where his voice starts."""
    return "CDEFGAB".index(note[0]) + 7 * int(note[-1]) - 32


def dyed(warm):
    """From the blue of the night to no color at all."""
    return None if warm >= 1 else "#%02x%02x%02x" % tuple(int(c + (255 - c) * warm) for c in COLD)


def branch(high):
    """How far the branches go to both sides that high up in the tree."""
    for (low, wide), (top, slim) in zip(BRANCHES, BRANCHES[1:]):
        if high < top:
            return wide + (slim - wide) * max(0, high - low) / (top - low)
    return 3


class Caroler(Singer):
    """Somebody who walks along the street and sings to the right."""

    @property
    def mouth(self):
        return self.x + 10, self.y - (41 if self.picture == "thor" else 35) * self.scale


class Window:
    """A dark window. When a voice gets in, somebody wakes up."""

    def __init__(self, x, y, note=None, kind="window", half=16, mine=True):
        self.x, self.y, self.note, self.kind, self.half, self.mine = x, y, note, kind, half, mine
        self.lit = self.past = False
        self.look = "baby" if kind == "baby" else "window" if half == 16 else "long"
        self.held = self.off = 0
        self.color = self.frame = None                 # in the duet his windows are gold like his voice, and hers are blue

    def build(self):
        self.box = Actor(self.look, self.x, BASE + 1, z=BASE - 31 - self.y, shadow=False)
        self.bits = [self.box]
        if self.color:
            x, y = self.x, self.y
            self.frame = Line([(x - 20, y - 23), (x + 20, y - 23), (x + 20, y + 23), (x - 20, y + 23), (x - 20, y - 24)], self.color, 2, alpha=1 if self.mine else 0.6)
        return self


class Lamp:
    """A note of fa la la. It hangs on the wires where it would be on paper."""
    kind, mine, half = "lamp", True, 4

    def __init__(self, x, y, note, color):
        self.x, self.y, self.note, self.color = x, y, note, color
        self.lit = self.past = False

    def build(self):
        self.box = Actor("lamp", self.x, BASE + 3, z=BASE + 3 - self.y, shadow=False, joint="middle")
        self.bits = [self.box]
        return self


class House:
    """The front of a house, or whatever else stands there. It's blue until somebody in it is awake."""

    def __init__(self, picture, x, half, windows=(), because=None, low=0):
        self.picture, self.x, self.left, self.right = picture, x, x - half, x + half
        self.windows, self.because, self.low = windows, because or windows, low
        self.warm = self.puff = 0
        self.lamp = False

    def build(self, game):
        # a low one stands in front of a high one, because its roof goes over the wall next to it
        self.front = Actor(self.picture, self.x, BASE + self.low / 10, shadow=False, tint=SHADOW)
        self.bits = [self.front]
        for w in self.windows:
            w.build()
        if self.lamp:
            self.bits.append(Actor("street_lamp", self.right, BASE + 9, shadow=False, tint=SHADOW))

    def update(self, game, dt):
        if self.warm < 1 and any(w.lit for w in self.because):
            if not self.warm:
                for x in range(int(self.left) + 30, int(self.right), 60):
                    self.bits.append(Actor("snow_light", x, BASE + 34, layer="floor", shadow=False))
            self.warm = min(1, self.warm + 2.4 * dt)
            self.front.tint = dyed(self.warm)
            if self.lamp:
                self.bits[1].tint = dyed(self.warm)
        if self.picture[:3] == "low" and self.warm == 1 and game.time > self.puff:
            self.puff = game.time + 0.9
            game.burst("smoke", (self.x + 18, BASE - 128), 2)

    def remove(self):
        for bit in self.bits + [b for w in self.windows for b in w.bits + ([w.frame] if w.frame else [])]:
            bit.remove()


class Wires:
    """Five wires from roof to roof. The lamps of fa la la hang on them like notes on paper, and small lights show him the way."""
    # a treble clef out of a string of lights, counted from the wire of the G
    CLEF = [(0.05, -0.45), (-0.35, -0.15), (-0.25, 0.45), (0.25, 0.6), (0.7, 0.2), (0.65, -0.45), (0.1, -0.95), (-0.65, -0.8), (-1.05, -0.1), (-0.8, 0.8), (-0.1, 1.7),
            (0.45, 2.5), (0.45, 3.1), (0.15, 3.3), (-0.15, 2.9), (-0.1, 2.2), (0.1, 0.5), (0.35, -1.2), (0.3, -1.9), (-0.1, -2.1), (-0.45, -1.85), (-0.25, -1.6)]

    def __init__(self, x):
        self.left, self.right, self.x = x - 4 * FAR, x + 7 * FAR, x
        self.lamps = [Lamp(x + beat * FAR, G4 - STEP * steps(n), n, i % 5) for i, (beat, n) in enumerate(FALALA)]

    def build(self, game):
        self.bits = [Line([(self.left - 40, y), (self.right + 2.2 * FAR, y)], "#8c9ddb", 2, layer="floor") for y in (18, 62, 106, 150, 194)]
        x = self.x - 1.9 * FAR
        curve = []
        for a, b, c, d in zip(self.CLEF[:1] + self.CLEF, self.CLEF, self.CLEF[1:], self.CLEF[2:] + self.CLEF[-1:]):
            for k in (0, 0.25, 0.5, 0.75):
                # a soft line through all of them
                px, py = [((2 * b[i]) + (c[i] - a[i]) * k + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * k * k + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * k * k * k) / 2 for i in (0, 1)]
                curve.append((round(x + px * 40, 1), round(G4 - py * 44, 1)))
        self.bits += [Line(curve, GOLD, 9, alpha=0.18, layer="floor"), Line(curve, "#ffe6a8", 3, layer="floor")]
        self.bits += [Actor("bulb%d" % (i % 5), px, BASE + 2, z=BASE + 8 - py, scale=0.6, shadow=False) for i, (px, py) in enumerate(curve[::6])]
        for a, b in zip(self.lamps, self.lamps[1:]):
            for i in range(1, round((b.x - a.x) / 21)):
                k = i * 21 / (b.x - a.x)
                self.bits.append(Actor("far_light", a.x + (b.x - a.x) * k, BASE + 2, z=BASE - a.y - (b.y - a.y) * soft(k), shadow=False))
        self.garland = Line([], GOLD, 3, alpha=0.8)
        self.bits.append(self.garland)
        for lamp in self.lamps:
            self.bits += lamp.build().bits

    def update(self, game, dt):
        """What he sings in here stays there."""
        if self.x - 20 < game.tip.x < self.x + 6 * FAR + 20:
            self.garland.add(game.tip.x, game.tip.y)

    def remove(self):
        for bit in self.bits:
            bit.remove()


class Howl:
    """A dog in front of a door who's in a very good mood. He's in tune, so all the windows are on his line."""

    def __init__(self, x, long, middle, much, turn, color):
        self.x, self.left, self.right, self.middle, self.much, self.turn, self.color = x, x - 70, x + long, middle, much, turn, color
        self.starts = False

    def at(self, x):
        return self.middle - self.much * soft((x - self.x + 30) / 60) * math.sin((x - self.x) / self.turn * 6.2832)

    def build(self, game):
        self.dog = Actor("dog", self.x - 60, BASE + 10, tint=self.color)
        self.line = Line([], "#c98a4f", 4)
        self.glow = Line([], "#c98a4f", 10, alpha=0.2)
        self.voice = Sung(game, "G#3 B3 Eb4 B4", "ooh")
        self.bits = [self.line, self.glow]

    def update(self, game, dt):
        """His line comes out of his mouth and goes on in front of him, always further than one can see."""
        tip = game.tip.x
        if not self.starts and tip > self.x - 240:
            self.starts = self.drawn = self.x - 50
            self.dog.picture, self.dog.tint = "dog-tilt", None
            self.dog.hop(10)
        if not self.starts:
            return
        end = min(self.right, self.drawn + 520 * dt)
        while self.drawn < end:
            self.drawn += 6
            k = soft((self.drawn - self.x + 50) / 46)
            y = BASE - 8 + (self.at(self.drawn) - BASE + 8) * k
            self.line.points.append((round(self.drawn), round(y, 1)))
            self.glow.points.append((round(self.drawn), round(y, 1)))
        if tip < self.right:
            here = self.at(clamp(tip, self.x, self.right))
            on = abs(here - game.tip.y) < 13 and tip > self.x - 20
            self.line.color = "#ffc27a" if on else "#c98a4f"
            self.voice.sing(game.heard(here) - 12 + 0.25 * math.sin(game.time * 30), 0.5 if tip > self.x - 60 else 0.3)
        else:
            self.voice.quiet()

    def remove(self):
        self.voice.quiet()
        for bit in self.bits:
            bit.remove()


class Street(Game):
    title = "Every Window"
    how = "Steer your voice into the dark windows. Every one you light up wakes somebody, and they come along."
    controls = [("up down", "higher and lower"), ("mouse", "move it higher and lower")]
    arrows_by = "mouse"
    goals = (62, 90, 103)
    backs = [("valley", -42, 0.008), ("sidewalk", 262, 1)]
    instruments = "aah ooh xylophone triangle"
    called = "the song"
    school = "Anybody can join Concert Choir. You don't have to try out."

    def start(self):
        self.bounds = (0, 0, 14000, 360)
        self.choir = [Caroler(who, x, y, face="east", speed=300) for who, x, y in zip(SINGERS, (20, 44, 66), (284, 292, 282))]
        self.thor = Caroler("thor", 98, 290, face="east")
        # he starts too low, so the first window needs him
        self.tip = Actor("pearl", TIP, G4, scale=0.5, joint="middle", shadow=False, layer="air")
        self.raw, self.hers, self.trail, self.trail2, self.ahead, self.standing = G4, 0, [], [], [], []
        self.mine, self.other = Sung(self), Sung(self, "D4 G4 B4 D5")
        self.ribbon, self.core, self.second = Ribbon(GOLD, 6), Line([], "#fff6da", 2), Ribbon(PALE, 5)
        self.snow = [Actor(p, 320, 300 - 310 * i, layer="screen", shadow=False) for i, p in enumerate(("snow_near", "snow_near", "snow_far", "snow_far"))]
        self.snow = [(f, (0, 310)[i % 2], (62, 34)[i // 2]) for i, f in enumerate(self.snow)]
        # what stands close to us goes by faster than the street
        self.close = [(Actor("close_" + n, -400, 326, z=dz, layer="air", shadow=False, alpha=0), 380 * i) for i, (n, dz) in enumerate((("fence", 8), ("lamp", -14), ("wood", 0), ("fir", -4), ("lamp", -14)))]
        self.lights = self.faces = self.babies = self.lost = self.lamps = self.chain = 0
        self.pack = []
        self.pull = self.crying = self.near = 0
        self.wanted, self.again, self.steered = None, 0, -9
        self.two = self.square_time = self.the_end = self.auto = self.home = False
        self.beat, self.pairs, self.guests, self.bulbs, self.low, self.sharp = -9, [], [], [], 0, 11
        # a lost round makes the song slower, and the windows hear him from further away
        self.pace, self.near_by = BEAT + 0.03 * min(2, self.lost_rounds), 3 * min(2, self.lost_rounds)
        self.hint, self.needs_hint, self.stuck = KeyPlate(), 6, 0
        self.hurry, self.turned, self.cracks = 0, (None, -9), False
        self.news, self.news_until = Words("", 170, 90, size=2, color="#ffe9a8", plate=True, layer="screen"), 0
        self.lay()
        self.say_now("Sing into the dark windows")

    # ---- the street, made out of the songs

    def lay(self):
        """Every note is a house, and the houses go up next to each other."""
        self.todo, self.parts, self.hums, self.paints = [], [], [], 0
        x = TIP + 3 * FAR
        self.first = x
        self.part(x, "jingle", ((0, "G", 4), (4, "G", 4), (8, "G", 4), (12, "G", 4), (16, "C", 4), (20, "G", 4), (24, "A", 4), (28, "D", 4)))
        self.houses(JINGLE, x)
        x += 33 * FAR
        self.part(x, "deck", ((0, "G", 3), (3, "D", 1), (4, "G", 4)))
        self.houses(DECK, x)
        x = self.falala(x + 9 * FAR)
        self.part(x, "babies", ((7, "G", 3), (10, "D", 1), (11, "G", 4)))
        for i, s in enumerate((random.choice((1, 2)), random.choice((3, 4)), random.choice((0, 2)))):
            self.house(x + (1 + 2 * i) * FAR, [Window(x + (1 + 2 * i) * FAR, G4 - STEP * s, kind="baby")])
            self.house(x + (2 + 2 * i) * FAR, ())
        self.houses(DECK, x + 7 * FAR, babies=True)
        x = self.falala(x + 16 * FAR)
        x = self.dogs(x + FAR)
        self.part(x - FAR, "wish", [(b + 1, c, 3) for b, c in zip(range(0, 24, 3), "C F D G E Am Dm C".split())])
        self.duet(WISH, x)
        self.part(x + 22 * FAR, "cross", [(b + 2, c, 3) for b, c in zip(range(0, 24, 3), "C G Am C C C Dm C".split())])
        self.duet(TIDINGS, x)
        self.low_from = x - 2 * FAR
        self.end = x + 52 * FAR
        self.todo.sort(key=lambda h: h.left)
        for h in [h for h in self.todo if isinstance(h, House) and h.because][3::5]:
            h.lamp = True
        self.square_at = self.end - TIP

    def part(self, x, name, chords):
        self.parts.append((x - 2, name))
        self.hums += [(x + beat * FAR - 4, name, beats) for beat, name, beats in chords]

    def house(self, x, windows, because=None, room=30):
        """One house, as high as the highest window in it. Without a window it's a low one."""
        self.paints += 1
        if windows:
            high = clamp(round((G4 - min(w.y for w in windows)) / STEP), -3, 4)
            # where a window would be in front of the door there is no door
            wall = "plain" if high >= 0 and max(w.y for w in windows) > 176 else "front"
            self.todo.append(House("%s%d_%d" % (wall, self.paints * 3 % 5, high), x, 30, windows, low=4 - high))
        else:
            self.todo.append(House("low%d" % (self.paints % 3), x, 30, (), because, 9))

    def houses(self, song, x, babies=False):
        was = 0
        for beat, long, note in tune(song)[0]:
            name = [n for n in ("D4", "E4", "F#4", "G4", "A4", "B4", "C5", "D5") if pitch(n) == pitch(note)][0]
            s, at = steps(name), x + beat * FAR
            if long == 4:
                self.todo.append(House("long_front", at + 90, 120, [Window(at + 90, G4 - STEP * s, note, half=106)], low=2))
                continue
            here = [Window(at, G4 - STEP * s, note)]
            if babies and abs(was - s) == 2:
                # somebody's asleep where the last note was, so he can't be late
                here.append(Window(at, G4 - STEP * was, kind="baby"))
            was = s
            self.house(at, here)
            for i in range(1, int(long)):
                self.house(at + i * FAR, (), here)

    def falala(self, x):
        """Fa la la hangs over the street, and the next houses start behind it."""
        self.part(x + FAR, "falala", ((1, "D", 2), (3, "G", 3), (6, "D", 1), (7, "G", 2)))
        self.todo.append(Wires(x + 2 * FAR))
        return x + 11 * FAR

    def dogs(self, x):
        """Two dogs howl, and the second one gets a lot higher and lower."""
        self.part(x, "dogs", [(b, "G", 4) for b in (0, 4, 8)] + [(b, "D", 3) for b in (13, 16, 19)])
        for i, (at, long, middle, much, turn, tint) in enumerate(((x, 11.6 * FAR, 106, 44, 4 * FAR, SHADOW), (x + 13 * FAR, 10.4 * FAR, 139, 70, 4 * FAR, SHADOW))):
            howl = Howl(at, long, middle, much, turn, tint)
            self.todo.append(howl)
            for beat in ((1, 2, 3, 5, 6, 7, 9, 10, 11), (1, 2, 3, 5, 6, 7, 9, 10))[i]:
                self.house(at + beat * FAR, [Window(at + beat * FAR, howl.at(at + beat * FAR), "howl")])
            for beat in ((0, 4, 8, 12), (0, 4, 8))[i]:
                self.house(at + beat * FAR, (), [w for h in self.todo[-9:] if isinstance(h, House) for w in h.windows if abs(w.x - at - beat * FAR) < 95])
        return x + 25 * FAR

    def duet(self, notes, x):
        """Two windows in one house, one for each voice."""
        self.low, last = 1, None                       # these are in C, so all of them are one step lower
        for i, (beat, his, her) in enumerate(notes):
            at, y1, y2 = x + beat * FAR, G4 + STEP - STEP * steps(his), G4 + STEP - STEP * steps(her)
            here = [Window(at, y1, his), Window(at, y2, her, mine=False)]
            here[0].color, here[1].color = GOLD, PALE
            self.pairs.append((at, y1, y2))
            self.house(at, here)
            after = notes[i + 1][0] if i + 1 < len(notes) else beat + 3
            for k in range(1, int(after - beat)):
                self.house(at + k * FAR, (), here)
        self.low = 0

    def build(self, x):
        while self.todo and self.todo[0].left < x + 390:
            one = self.todo.pop(0)
            one.build(self)
            self.standing.append(one)
            self.ahead += one.windows if isinstance(one, House) else one.lamps if isinstance(one, Wires) else []
            if isinstance(one, Howl):
                self.guests.append(one.dog)
                one.dog.slot = 30 + 150 * (len([g for g in self.guests if g in self.pack]))
                self.pack.append(one.dog)
        for one in [s for s in self.standing if s.right < self.camera - 34]:
            self.standing.remove(one)
            one.remove()

    # ---- the song

    def say_now(self, text=None):
        """The line on top: what to do now, and how many are awake."""
        self.now = text or self.now
        if self.cracks:
            return
        self.call(self.now, "%d %s awake" % (self.lights, "is" if self.lights == 1 else "are") if self.lights else None)

    def new_rule(self, text):
        """What's different from here on also hangs at his voice for a moment, because that's where he's looking."""
        self.news.text, self.news_until = text, self.time + 3
        self.news.y = self.beside()
        self.news.pop(1.2)

    def beside(self):
        """Over his voice or under it, wherever the key isn't."""
        return clamp(self.tip.y + (46 if self.tip.y < 130 else -50), 66, 250)

    def update(self, dt):
        if self.news.text:
            self.news.y += (self.beside() - self.news.y) * min(1, 5 * dt)
            if self.time > self.news_until or self.square_time:
                self.news.text = ""
        for f, first, fast in self.snow:
            f.y = (first + self.time * fast) % 620 - 5
        for one, first in self.close:
            at = (first + 700 - self.camera * 1.5) % 1900 - 160
            if at < 740:
                one.x = self.camera + at
                # nothing goes by in front of him before he has sung into a window
                one.alpha = clamp(one.alpha + (dt if self.lights and not self.square_time else -dt), 0, 1)
        if self.the_end:
            return
        if self.square_time:
            return self.draw_garland(dt)
        # nobody walks on and nothing starts before he's in the first window
        if self.lights or self.camera < self.first - TIP - 5:
            self.camera += FAR / self.pace * dt
        x = self.camera + TIP
        while self.parts and x > self.parts[0][0]:
            self.begin(self.parts.pop(0)[1])
        while self.hums and x > self.hums[0][0]:
            self.hum(*self.hums.pop(0)[1:])
        self.build(x)
        if x > self.end - 640 and not self.bulbs:
            self.set_up_square()
        for one in self.standing:
            one.update(self, dt)
        self.walk(dt)
        self.calm_down(dt)
        self.steer_voice(x, dt)
        self.sing(x)
        self.help(x, dt)
        if x > self.end:
            self.square_time = True
            self.run(self.square())

    def way(self, x):
        """Which way he has to go for what comes next, -1 is up and 1 is down."""
        here = self.raw if self.wanted is None else self.wanted
        howl = next((h for h in self.standing if hasattr(h, "at") and h.x - 50 < x < h.right - 30), None)
        if howl:
            off = howl.at(max(howl.x, x + 24)) - here
        else:
            one = next((w for w in self.ahead if w.mine and not w.past and (w.kind != "baby" or abs(w.y - here) < 34) and w.x + w.half > x + 6), None)
            if not one or one.x - one.half > x + 130:
                return 0
            if one.kind == "baby":
                return 1 if one.y < 150 else -1
            off = one.y - here
        return 0 if abs(off) < 15 else 1 if off > 0 else -1

    def help(self, x, dt):
        """The key he needs hangs at the end of his voice, until he has hit a few windows, and again after he misses one."""
        way = 0 if self.auto else self.way(x)
        self.stuck = self.stuck + dt if way else 0
        if way and (self.needs_hint > 0 or self.stuck > 1.5):
            self.hint.show("up" if way < 0 else "down", "Higher" if way < 0 else "Lower")
        else:
            self.hint.show()
        self.hint.x, self.hint.y = x - 24, clamp(self.tip.y + (-22 if way < 0 else 54), 72, 300)

    def walk(self, dt):
        """Everybody he woke up stands there until the choir comes by, and then they walk along."""
        for one, slot in zip(self.choir + [self.thor], (20, 44, 66, 98)):
            one.x = self.camera + slot
        for one in self.guests:
            if self.camera + one.slot > one.x:
                one.x = self.camera + one.slot
                if one in self.pack:
                    # a dog walks in front of everybody, or nobody sees him
                    one.picture = "dog"
                    one.y = min(298, one.y + 30 * dt)
        beat = int((self.camera - self.first) / FAR + 100)
        if beat != self.beat:
            self.beat = beat
            if self.lights > 7:
                self.drum("triangle", 0.18)
            for w in [w for h in self.standing if isinstance(h, House) for w in h.windows if w.lit and len(w.bits) > 1][beat % 2::2]:
                w.bits[1].hop(4, 0.24)

    def heard(self, y):
        """The note that belongs to a height. Close to a white key it stays on it, and between two it slides."""
        s = (G4 + STEP * self.low - y) / STEP
        n = math.floor(s)
        a, b = [67 + 12 * (k // 7) + (0, 2, 4, 5, 7, 9, self.sharp)[k % 7] for k in (n, n + 1)]
        return a + (b - a) * soft((s - n) * 2 - 0.5)

    def steer_voice(self, x, dt):
        """Up and down with the keys or the mouse, and a window that's close pulls a little."""
        self.tip.x, self.tip.y = x, self.raw
        if self.auto:
            near = [w for w in self.ahead if w.kind != "baby" and w.mine and not w.past and w.x + w.half > x + 4]
            if near:
                self.tip.y += clamp(near[0].y - self.tip.y, -300 * dt, 300 * dt)
        elif self.arrows[1] or not self.mouse_moved and self.wanted is not None:
            # with the keys he goes from note to note, and quickly when he keeps one down
            if self.arrows[1] and self.time > self.again:
                self.step(self.arrows[1], 0.1)
            if self.wanted is not None:
                self.tip.y += clamp(self.wanted - self.tip.y, -440 * dt, 440 * dt)
        else:
            self.wanted = None
            # a voice slides, so with the mouse he has to look ahead too. only the dog's line is so steep that he gets to be quicker
            steep = any(hasattr(h, "at") and h.x - 30 < x < h.right for h in self.standing)
            self.tip.steer(320 if steep else 240, (x, HIGH, x, LOW))
        moved = abs(self.tip.y - self.raw) > 0.5
        self.steered = self.time if moved or self.arrows[1] else self.steered
        if self.lights and self.time - self.steered > 6 and not self.auto:
            # nobody can hold a note forever without doing anything, so it gets lower and lower
            self.tip.y += 60 * dt
            self.wanted = None if self.wanted is None else self.tip.y
        self.raw = clamp(self.tip.y, HIGH, LOW)
        # whoever steers and is nearly there gets a little help
        near = [w for w in self.ahead if not w.past and w.mine and w.kind != "baby" and -12 < w.x - x < 30 and abs(w.y - self.raw) < 20 + self.lost * 1.5 + self.near_by]
        if near and self.time - self.steered < (0.6 if self.wanted is None else 1.4):
            self.pull += clamp(near[0].y - self.raw - self.pull, -100 * dt, 100 * dt)
        else:
            self.pull -= clamp(self.pull, -100 * dt, 100 * dt)
        self.tip.y = self.raw + self.pull
        if self.crying > self.time:
            self.tip.y += 13 * math.sin(self.time * 23)

    def step(self, way, wait):
        """One note higher or lower."""
        here = self.tip.y if self.wanted is None else self.wanted
        self.wanted = clamp(LOW - STEP * (round((LOW - here) / STEP) - way), 62, LOW)
        self.again = self.time + wait

    def press(self, key):
        if self.square_time:
            return
        if key in ("up", "down"):
            self.step(-1 if key == "up" else 1, 0.22)
            if key != self.turned[0] and self.time - self.turned[1] < 0.35:
                self.hurry += 1
            self.turned = key, self.time
        elif key not in ("w", "s", "enter"):
            self.hurry += 1
        if self.hurry > 3.5 and not self.cracks:
            # hitting everything at once doesn't wake anybody up
            self.hurry, self.cracks = 5, True
            self.ribbon.color = self.ribbon.glow.color = SHAKY
            self.call("One key at a time, up or down")

    def calm_down(self, dt):
        """A voice that cracked is fine again after three seconds without hitting everything."""
        self.hurry = clamp(self.hurry - dt, 0, 5)
        if self.cracks and self.hurry < 2:
            self.cracks = False
            self.ribbon.color = self.ribbon.glow.color = GOLD
            self.say_now()

    def courses(self, x):
        """Where the two voices belong right now: straight through a window, and then over to the next one."""
        while len(self.pairs) > 1 and self.pairs[1][0] <= x:
            self.pairs.pop(0)
        a, b = self.pairs[0], self.pairs[min(1, len(self.pairs) - 1)]
        k = soft((x - a[0] - 14) / max(1, b[0] - a[0] - 28))
        return a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k

    def sing(self, x):
        y, now = self.tip.y, {}
        if self.two:
            # when he's too high she's too low, so he steers both of them
            his, hers = self.courses(x)
            # but only a little, so nobody thinks the wrong line is his
            self.hers = clamp(hers + clamp(his - y, -26, 26), HIGH - 20, LOW + 8)
        for w in list(self.ahead):
            if w.x - w.half + 2 > x:
                if w.x > x + 300:
                    break
                continue
            here = y if w.mine else self.hers
            if x < w.x:
                w.off = here - w.y
            much = {"window": 17, "lamp": 15, "baby": 20}[w.kind] + self.lost * 0.6 + (self.near_by if w.kind != "baby" else 0) + (0 if self.lights else 10)
            if not w.lit and not w.past and (w.mine or self.two) and abs(here - w.y) < much and not self.cracks:
                getattr(self, w.kind + "_lit")(w)
            if w.lit and w.kind == "window" and abs(here - w.y) < 19 + self.lost:
                now[w.mine] = w
                if w.half > 16:
                    self.stay(w, x)
            if w.x < x - w.half + (2 if w.lit or w.kind != "window" else -6):
                w.past = True
                self.ahead.remove(w)
                if not w.lit and w.kind == "window":
                    self.window_missed(w)
        self.draw(x, y, now)

    def draw(self, x, y, now):
        """The ribbon goes from his mouth to its end, over everything he has just sung."""
        for trail, at in ((self.trail, y), (self.trail2, self.hers)):
            if trail and trail[-1][0] == x:
                trail.pop()
            if trail is self.trail or self.two:
                trail.append((x, at))
            while trail and trail[0][0] < x - 190:
                trail.pop(0)
        points = self.path(self.thor.mouth, self.trail)
        self.ribbon.show(points, wide=9 if now else 6)
        self.core.points, self.core.wide = points, 3 if now else 2
        self.tip.scale = 0.62 if now else 0.5
        # in a window it's exactly the note, and louder
        self.mine.sing(pitch(now[True].note) if True in now and now[True].note != "howl" else self.heard(y), 0.9 if True in now else 0.5)
        if self.two:
            self.second.show(self.path(self.choir[2].mouth, self.trail2), wide=8 if False in now else 5)
            self.other.sing(pitch(now[False].note) if False in now else self.heard(self.hers), 0.7 if False in now else 0.35)
        for v, on in ((self.line_of_the_baby, self.crying > self.time),) if self.crying else ():
            if on:
                bx, by = self.baby_at
                v.wave(bx, by, x, y, 5, self.time * 40, 22, 12)
                self.cry.sing(75 + 1.6 * math.sin(self.time * 16), 0.34)
            else:
                v.hide()
                self.cry.quiet()
                self.crying = 0

    def path(self, mouth, trail):
        mx, my = mouth
        out = [(mx, my)]
        for i, (x, y) in enumerate(trail):
            if i % 5 == 0 or i == len(trail) - 1:
                k = soft((x - mx - 10) / 110)
                if x > mx + 6:
                    out.append((round(x, 1), round(my + (y - my) * k + 2.5 * math.sin(self.time * 9 - x / 14), 1)))
        return out

    # ---- what a voice does

    def window_lit(self, w):
        w.lit = True
        self.lights += 1
        self.score = self.lights
        self.lost = max(0, self.lost - 1)
        self.chain += 1
        self.needs_hint -= w.mine
        w.box.picture = w.look + "_lit"
        w.box.pop(1.12)
        self.leans(w, w.x if w.half == 16 else w.x - w.half + 18)
        self.burst("stars", (w.x if w.half == 16 else self.tip.x, w.y), 4 + min(6, self.chain // 4))
        self.note(pitch(w.note) + 12 if w.note != "howl" else round(self.heard(w.y)) + 12, 0.4, "xylophone", 0.45)
        self.say_now()
        if self.lights % 5 == 0 and len(self.guests) < 12:
            self.come_along(w)

    def leans(self, w, x):
        """Somebody opens the window to see who's singing."""
        self.faces = (self.faces + 5) % 12
        who = Actor("leaning%d" % self.faces, x, BASE + 2, z=BASE - 16 - w.y, scale=0.8, shadow=False)
        w.bits.append(who)
        who.hop(6, 0.25)

    def stay(self, w, x):
        """The longer he stays in a wide window, the more of them come."""
        n = int((x - w.x + w.half - 18) / 34)
        if n > w.held and n * 34 < 2 * w.half - 30:
            w.held = n
            self.leans(w, w.x - w.half + 18 + 34 * n)
            self.burst("stars", (x, w.y), 3)

    def come_along(self, w):
        """They put on a coat and walk along with the choir."""
        n = len(self.guests)
        who = Caroler(AT_HOME[n * 5 % 12], w.x, 271 + n * 3 % 7, face="east", scale=0.95, speed=300)
        who.slot = (126, 8, 152, 34, 178, 58, 204, 84, 228, 112, 140, 190)[n % 12]
        who.hop(10)
        self.guests.append(who)
        self.sound("door_open")

    def window_missed(self, w):
        """Whoever is in there goes back to bed."""
        self.lost = min(5, self.lost + 1)
        self.chain = 0
        w.box.picture = w.look + "_gone"
        self.sound("cloth")
        if w.frame:
            w.frame.alpha = 0.3
        if w.mine:
            # the key comes back, and a word says what was wrong
            self.needs_hint = max(self.needs_hint, 3)
            word = "Too low" if w.off > 17 else "Too high" if w.off < -17 else "Too late"
            # "Too high" next to a key that says Higher is about two windows, and nobody knows which one to listen to
            ahead = next((n for n in self.ahead if n.mine and not n.past and n is not w), None)
            goes = ahead.y - w.y - w.off if ahead else 0
            if not (word == "Too high" and goes < -15 or word == "Too low" and goes > 15):
                self.float(word, (w.x, max(66, w.y - 8)), "bad")

    def lamp_lit(self, w):
        w.lit = True
        w.box.picture = "lamp_lit"
        w.box.pop(1.5)
        self.lamps += 1
        self.note(pitch(w.note) + 12, 0.5, "xylophone", 0.5)
        self.burst("sparks", (w.x, w.y), 6)
        for wires in [s for s in self.standing if isinstance(s, Wires) and w in s.lamps and all(n.lit for n in s.lamps)]:
            self.all_nine(wires)

    def all_nine(self, wires):
        """Every lamp of a fa la la is on, so the whole choir answers."""
        for i, lamp in enumerate(wires.lamps):
            lamp.box.pop(1.8)
            self.burst("stars", (lamp.x, lamp.y), 5)
            self.note(pitch(lamp.note) - 12 * (i % 2), 0.22, "ooh", 0.5, 0.1 + 0.13 * i)
        self.float("All nine!", (self.tip.x + 30, 60), "good")
        self.cheer(self.choir + [g for g in self.guests if g not in self.pack], 1.2)

    def baby_lit(self, w):
        """One voice too many, and now the baby sings too."""
        w.lit = w.past = True
        self.babies += 1
        w.box.picture = "baby_lit"
        self.shake(3)
        self.sound("gasp")
        self.chain = 0
        w.box.say("Waaah!", 2)
        self.crying, self.baby_at = self.time + 3, (w.x, w.y)
        if self.babies == 1:
            self.line_of_the_baby, self.cry = Ribbon("#c9a4ff", 2), Sung(self, "B4 D5")

    # ---- one song after the other

    def begin(self, part):
        if part == "falala":
            self.say_now("Fa la la! Follow the lamps")
            self.new_rule("Follow the lamps")
        elif part == "babies":
            self.say_now("Babies sleep in the moons. Go around!")
            self.new_rule("Go around the moons")
            self.after(7 * self.pace, self.say_now, "Sing into the dark windows")
        elif part == "dogs":
            self.say_now("Stay on the dog's line, up and down")
            self.new_rule("Stay on the dog's line")
            self.needs_hint = 5
        elif part == "wish":
            self.low, self.sharp, self.two = 1, 10, True
            self.trail2, self.hers = [], self.pairs[0][2]
            self.say_now("A duet! You sing into the gold windows")
            self.new_rule("Only the gold windows")
            self.needs_hint = 5
        elif part == "cross":
            self.say_now("Now your gold windows are down low")
            self.new_rule("Your windows are low now")
            self.needs_hint = 5
            self.after(1.1 * self.pace, self.cross)
        else:
            self.say_now("Sing into the dark windows")

    def cross(self):
        self.burst("sparks", (self.tip.x, (self.tip.y + self.hers) / 2), 26)
        self.sound("whoosh")
        self.shake(3)

    def hum(self, chord, beats):
        """The men are always there, and for every eight windows one more voice hums along."""
        for i, n in enumerate(CHORDS[chord].split()[:1 + min(5, self.lights // 8)]):
            self.note(n, beats * self.pace + 0.05, "ooh", 0.5 if i == 0 else 0.26)

    # ---- Post & Pour

    def set_up_square(self):
        """In front of Post & Pour stands a tree, and nobody has turned it on."""
        c = self.square_at
        self.cafe = Actor("cafe", c + 160, BASE - 1, shadow=False, tint=SHADOW)
        Actor("tree", c + 470, BASE + 8, shadow=False, tint="#8fa0d8")
        for i, (high, wide) in enumerate(BRANCHES):
            self.bulbs += [Actor("bulb", c + 470 + ((k / (6 - i) * 2 - 1) * wide if i < 6 else 0), BASE + 10, z=high - 7 + 3 * (k % 2), shadow=False) for k in range(7 - i)]
        self.star = Actor("tree_star_off", c + 470, BASE + 11, z=209, scale=0.6, joint="middle", shadow=False)

    def square(self):
        """Everybody is there. For the first time his voice goes wherever he wants, and it stays on the tree."""
        c = self.square_at
        if not self.bulbs:
            self.set_up_square()
        self.two = self.cracks = False
        self.ribbon.color = self.ribbon.glow.color = GOLD
        self.other.quiet()
        self.second.hide()
        self.say_now("Move the mouse over the bulbs" if self.mouse and self.wanted is None else "Light the bulbs with the arrow keys")
        for i, one in enumerate(self.guests + self.choir):
            one.go_to(c + (40, 200, 90, 250, 140, 300, 330, 60, 180, 360, 230, 110, 280, 20, 160)[i % 15], 268 + i * 5 % 12)
        self.pen, self.rung = Line([], GOLD, 3), 0
        self.hint.show()
        began = self.time
        while self.time - began < 13 and self.rung < 28:
            yield 0.05
        self.say_now("Up to the star!")
        self.home = True
        for b in [b for b in self.bulbs if b.picture == "bulb"]:
            self.ring(b)
            yield 0.04
        self.tip.glide(c + 470, BASE - 199, 0.8)
        yield 0.8
        yield from self.last_chord()

    def draw_garland(self, dt):
        if self.auto or self.home:
            pass
        else:
            c = self.square_at
            self.tip.steer(300, (c + 360, 50, c + 590, 252))
        # it stays on the branches, also when he sings a bit beside them, so no end of it hangs in the air
        middle, far = self.square_at + 470, branch(BASE + 10 - self.tip.y)
        beside = self.tip.x - middle
        if self.home or abs(beside) < far + 26:
            self.pen.add(round(middle + clamp(beside, -far, far)), round(clamp(self.tip.y, BASE - 199, BASE + 10 - BRANCHES[0][0])))
        else:
            self.pen.up()
        for b in self.bulbs:
            if b.picture == "bulb" and abs(b.x - self.tip.x) < 17 and abs(b.y - b.z - 8 - self.tip.y) < 17:
                self.ring(b)
        self.mine.sing(self.heard(clamp(self.tip.y, 62, 216)), 0.6)
        mx, my = self.thor.mouth
        self.ribbon.wave(mx, my, self.tip.x, self.tip.y, 3, self.time * 9)
        self.core.points = self.ribbon.points

    def ring(self, b):
        """Every lamp is one note higher than the last one."""
        b.picture = "bulb%d" % (self.rung % 5)
        b.pop(1.7)
        self.note(67 + self.rung, 0.5, "xylophone", 0.5)
        self.burst("sparks", (b.x, b.y - b.z - 8), 4)
        self.rung += 1

    def last_chord(self):
        """Everybody he woke up sings the last one."""
        c = self.square_at
        self.the_end = True
        self.call()
        x, y = c + 470, BASE - 206
        self.star.picture, self.star.scale, self.cafe.picture, self.cafe.tint = "tree_star", 0.8, "cafe_lit", None
        self.burst("stars", (x, y), 16)
        self.shake(3)
        self.mine.quiet()
        self.ribbon.hide()
        self.core.points = []
        self.tip.alpha = 0
        everybody = [self.thor] + self.choir + [g for g in self.guests if g not in self.pack]
        ribbons = [Ribbon(RAINBOW[i % 5], 4) for i in range(len(everybody))]
        for i, n in enumerate(("G2", "D3", "G3", "B3", "D4", "G4", "B4", "D5")[:4 + self.lights // 14]):
            self.note(n, 3, "aah" if i % 2 else "ooh", 0.6)
        began = self.time
        while self.time - began < 3:
            k = min(1, (self.time - began) * 1.8)
            for i, (one, r) in enumerate(zip(everybody, ribbons)):
                mx, my = one.mouth
                r.wave(mx, my, mx + (x - mx) * k, my + (y - my) * k, 4, self.time * 8 + i, n=10)
            yield 0.03
        for r in ribbons:
            r.hide()
        yield 0.6
        yield from self.valley(everybody)

    def valley(self, everybody):
        """They heard it down in the valley too."""
        c = self.square_at
        # a little town on the other side of the lake, and a few cabins in the woods
        lights = [(208 + 236 * random.random() if k % 5 else 480 + 140 * random.random(), k) for k in range(40)]
        for i, one in enumerate(everybody):
            one.go_to(c + 560 + 350 * ((i * 5 + 3) % 17) / 17, 274 + 6 * (i % 3))
        began, was = self.time, self.camera
        while self.time - began < 2.2:
            self.camera = was + 330 * soft((self.time - began) / 2.2)
            yield 0.016
        for one in everybody:
            one.face = "north"
        for x, k in lights:
            Actor("far_light", self.camera + x, 200, z=17 * (k / 40) - 5 + 14 * (x > 470), scale=0.9 - k / 90, layer="floor", shadow=False)
            if k % 3 == 0:
                self.note(("G4", "B4", "D5", "G5")[k // 3 % 4], 0.4, "xylophone", 0.2)
            yield 0.09
        dogs = [g for g in self.guests if g in self.pack]
        if dogs:
            dogs[0].picture = "dog-tilt"
            dogs[0].say("Awoooo!", 1.6)
            howl = Sung(self, "G#3 B3 Eb4", "ooh")
            began = self.time
            while self.time - began < 1.4:
                howl.sing(59 + 4 * math.sin((self.time - began) * 2.2), 0.6)
                yield 0.03
            howl.quiet()
        self.cheer(everybody, 1)
        yield 0.8
        self.finish("The whole street is up!" if self.lights > 60 else "Some of them slept through it.", "%d windows woke up." % self.lights,
                    "On the wires between the houses you lit %d of 18 lamps." % self.lamps if self.lamps else "Next time sing along the wires, and the lamps on them come on.",
                    *(["You also woke %s. Go around the moons, they sleep in there." % ("a baby" if self.babies == 1 else "%d babies" % self.babies)] if self.babies else []))

    def demo(self):
        self.auto = True
        yield 9
