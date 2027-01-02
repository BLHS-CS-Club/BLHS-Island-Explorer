"""Choir, the third year. Vocal Persuasion sings in a big hotel in Seattle, and every step of the stairs is a note."""
import random

from minigame import Actor, Game, KeyPlate, clamp, crowd, people, pictures

# the floor and the eight steps, from C4 at the bottom to C5 in front of the window: where his feet are, the edge the lights run
# along, where its picture ends and how far it goes to each side. late.py has them from the painting
FEET = (283, 245, 220, 199, 179, 161, 146, 131, 114)
EDGE = (0, 250, 225, 203, 183, 164, 149, 133, 119)
LOW = (0, 271, 238, 214, 193, 174, 157, 142, 128)
WIDE = (0, 187, 180, 175, 168, 164, 158, 153, 146)
NOTES = (0, 60, 62, 64, 65, 67, 69, 71, 72)
RIGHT, EARLY, LATE = 0.17, 0.42, 0.32                   # right on the beat, and how much too early or too late still gets one point
READY = 0.28                                            # so long before the beat the key over him gets bright
AHEAD = 3.2                                             # so many beats before it the lights set off
TEAL, ROSE = "#8ff0e0", "#ffa8d8"
RAINBOW = (None, "#ffd36b", "#ffb45e", "#ff9a7a", "#ff8fb8", "#d59bff", "#9fb0ff", "#7fd6f0", "#8ff0c8")
FRIENDS = ["girl-curls", "boy-green-hoodie", "girl-black-headscarf", "boy-knit-hat", "girl-red-braids", "boy-gray-jersey"]
PLACES = (40, 84, 128, 512, 556, 600)
MORE = ["girl-blond-curls", "boy-teal-hat", "girl-goggles", "grandmother", "boy-red-hair", "dancer", "judge-man-gray", "girl-braids", "boy-letterman", "sailor", "neighbor",
        "girl-blue-rain-jacket", "judge-woman", "boy-backpack", "baker", "sister", "fisherman"]
BAGS = ["suitcase", "violin_case", "teal_trunk", "yellow_case"]
people(" ".join(FRIENDS + MORE + ["boy-blond-letterman"]))
pictures("rain.png", 300, 104, "rain0 rain1 rain2 rain3", whole=True)
pictures("glass_door.png", 64, 104, "door_shut door_half door_open", whole=True)

HOP = "Hop when the two lights meet"

# beat:step. the small notes in between come by themselves when he runs over them
SCALE = "0:1 2:2 4:3 6:4 8:5 9:6 10:7 11:8"
JOY = "0:8 2:7 4:5 7:4 8:3 10:2 12:1 15:5 16:6 19:6 20:7 23:7 24:8 27:8 28:8 29:7 30:6 31:5 32:5 34:3 35:8 36:8 37:7 38:6 39:5 40:5 42:3 43:3 " \
      "44:3 45:3 46:3 47:3 48:5 52:2 53:2 54:2 55:2 56:4 60:1 61:8 63:6 64:5 66:3 67:4 68:3 70:2 72:1"
ROW = "0:1 1:1 2:1 3:3 4:3 5:3 6:5 8:8 9:5 10:3 11:1 12:5 13:3 14:1"
DOWN = "0:8 2:7 3:6 4:5 6:4 7:3 8:2 10:1"
# what the bass walks for a chord of four beats
WALK = {"C": "C2 E2 G1 A1", "F": "F1 A1 C2 D2", "G": "G1 B1 D2 F1"}


def sign(n):
    return (n > 0) - (n < 0)


def on_beats(song):
    """A song as pairs of a beat and a step."""
    return [(float(b), int(s)) for b, s in (word.split(":") for word in song.split())]


class Note:
    """One note of a song: the beat it's on, its step, and the two lights that run to the middle until then."""

    def __init__(self, beat, step, kind=None):
        self.beat, self.step, self.kind = beat, step, kind
        self.lamps, self.wrong = [], 0

    def away(self):
        for lamp in self.lamps:
            lamp.remove()
        self.lamps = []


class Hopper(Actor):
    """Somebody on the stairs, who leaps from step to step."""

    def __init__(self, picture, x, step, **more):
        more.setdefault("face", "south")
        Actor.__init__(self, picture, x, FEET[step], **more)
        self.stair, self.home, self.path = step, x, None
        self.deep = 0                                   # how far behind the others he stands on the same step

    def leap(self, step, seconds=0.12, high=15, x=None):
        self.path = [0, seconds, self.x, self.y, self.home if x is None else x, FEET[step] - self.deep]
        self.stair = step
        self.jump(high, seconds + 0.05)

    def goes(self, dt):
        p = self.path
        if p:
            p[0] += dt
            k = min(1, p[0] / p[1])
            self.x, self.y = p[2] + (p[4] - p[2]) * k, p[3] + (p[5] - p[3]) * k
            if k == 1:
                self.path = None


class Echo:
    """Three friends who do what he did, so many beats later. That's all a round is."""

    def __init__(self, game, who, later, color, low):
        self.game, self.who, self.later, self.low = game, who, later, low
        self.next, self.on = 0, False
        self.light = game.light(1, color)

    def comes(self, places):
        """They jump onto the stairs, and from now on they copy him."""
        self.on, self.next = True, len(self.game.past)
        for one, x in zip(self.who, places):
            one.home = x
            one.leap(1, 0.4, 40)

    def goes_home(self, places):
        self.on = False
        for one, x in zip(self.who, places):
            one.home = x
            one.leap(0, 0.5, 30)

    def listens(self, dt):
        self.light.alpha = max(0, self.light.alpha - dt * 1.8)
        past = self.game.past
        while self.on and self.next < len(past) and past[self.next][0] + self.later <= self.game.beat:
            step = past[self.next][1]
            self.next += 1
            for i, one in enumerate(self.who):
                one.leap(step, 0.11 + 0.03 * i, 13)
            if step:
                self.light.picture, self.light.y, self.light.alpha = "step%d" % step, LOW[step], 0.8
                self.game.note(NOTES[step] - self.low, 0.4, "aah", 0.4)


class Stairs(Game):
    title = "Vocal Persuasion"
    how = "Two lights run together on a step. Hop onto it when they meet. The closer you are, the more people stop to listen."
    controls = [("up", "higher"), ("down", "lower"), ("space", "the same step"), ("mouse", "click on a step")]
    arrows_by = "click"
    goals = (90, 190, 285)
    instruments = "aah ooh bass ride sticks trumpet tuba timpani cymbal horn bass-drum"
    called = "the concert"
    scene = "hotel"
    moves = [("sway", 62, 20, 80, 150), ("sway", 545, 20, 80, 150)]
    school = "Vocal Persuasion is the jazz choir at Bonney Lake."

    def start(self):
        self.lights = [None] + [self.light(i) for i in range(1, 9)]
        self.rain = Actor("rain0", 320, 105, layer="floor", shadow=False)
        self.door = Actor("door_shut", 320, 106, layer="floor", shadow=False)
        self.lamps = [Actor("lamp_glow", x, y, z=-22, layer="floor", shadow=False, alpha=0.5) for x, y in LAMPS]
        self.soldiers = [Actor("soldier", 320 + d, 112, flip=d > 0) for d in (-133, 133)]
        self.easy = min(3, self.lost_rounds)            # after a lost round the songs are slower, and a bit off is fine
        self.counts = RIGHT + 0.02 * self.easy, EARLY + 0.03 * self.easy, LATE + 0.03 * self.easy
        self.beat, self.tick = -1.5, -2
        self.sings_at(100)
        self.notes, self.past, self.hoppers, self.rows = [], [], [], []
        self.patient, self.waited, self.row, self.late = 3, 0, 0, -9
        self.free, self.falls, self.slot, self.told = False, 0, None, ""
        self.flare, self.stay = [0] * 9, [0] * 9
        self.wild, self.wrongs = False, 0
        self.last_hop, self.last_key, self.last_wrong, self.stumbles = -9, -9, -9, 0
        self.king = self.hat = None
        self.mics = [Actor("mic", x + 4, 297) for x in (62, 578)]
        self.friends = [self.someone(p, x, 0) for p, x in zip(FRIENDS, PLACES)]
        self.thor = self.someone("thor", 320, 0)
        self.left = Echo(self, [self.friends[i] for i in (2, 1, 0)], 4, TEAL, 0)
        self.others = Echo(self, self.friends[3:], 8, ROSE, 12)
        # nobody sits in the middle, or their heads hide the lights on the lowest steps
        self.fans = [crowd("hall", full=0, colors="mixed", x=x, wide=190, mix=mix) for x, mix in ((95, 1), (545, 4))]
        self.tip = KeyPlate(who=self.thor)
        self.tip.HIGH = 54                                      # higher up than that it goes next to him, off the line on top
        self.beats = [[Actor("spark", 0, 0, layer="air", shadow=False, alpha=0) for _ in (0, 1)] for _ in range(3)]
        self.climbs = True                                  # which way his solo goes, when he does what the key says

    def light(self, step, color=None):
        """The same step once more with gold light on it, and nobody sees it yet."""
        return Actor("step%d" % step, 320, LOW[step], layer="floor", alpha=0, tint=color, shadow=False)

    def someone(self, picture, x, step, **more):
        one = Hopper(picture, x, step, **more)
        self.hoppers.append(one)
        return one

    # ---- the beat

    def sings_at(self, tempo):
        self.tempo = tempo * (1 - 0.06 * self.easy)

    def seconds_to(self, beat):
        return (beat - self.beat) * 60 / self.tempo

    def wait(self, beat):
        return Game.until(self, lambda: self.beat >= beat)

    def put(self, song, at):
        """Lays a song on the stairs, so it starts at that beat."""
        self.notes += [Note(at + beat, step) for beat, step in on_beats(song)]
        self.notes.sort(key=lambda n: n.beat)

    def band(self, parts, at, loud=1):
        """What plays beside him, from that beat on."""
        song = self.music(parts, self.tempo, loud)
        song.beat = self.beat - at
        return song

    def swing(self, chords, at, loud=0.8):
        """Bass and ride under so many chords, four beats each."""
        return self.band({"bass": " ".join(WALK[c] for c in chords), "ride": " ".join(["x x*0.67 x*0.33 x x*0.67 x*0.33"] * len(chords))}, at, loud)

    # ---- the evening

    def play(self):
        yield from self.scale()
        yield from self.joy()
        yield from self.round()
        yield from self.solo()
        yield from self.mouse_king()
        yield from self.big_stairs()
        self.finish("The whole hotel stopped!" if self.score >= self.goals[2] else "That was Vocal Persuasion.", "%d people stopped to listen." % self.score)

    def tells(self, text):
        self.told = text
        self.call(text, "%d people stopped" % self.score if self.score != 1 else "1 person stopped")

    def scale(self):
        """The first eight notes, one step after the other. The first three wait until he has done it."""
        self.tells(HOP)
        self.put(SCALE, 0)
        yield self.wait(5)
        self.band({"bass": "C2 E2 G1 A1 C2 E2 G1 -"}, 8, 0.7)
        yield self.wait(13)

    def joy(self):
        """Joy to the World goes from the top step to the bottom one in its first line, and never needs a ninth."""
        self.sings_at(114)
        at = self.at_joy = 15
        self.put(JOY, at)
        for n in self.notes:
            beat = n.beat - at
            n.kind = "case" if 44 <= beat <= 47 or 52 <= beat <= 55 else "spring" if beat == 60 else None
        self.swing("CCCCFGCCCCCCCGGCCGC", at)
        yield self.wait(at + 15)
        # the second line: the three on the left hum along, and the three on the right in the third
        self.band({"ooh": "- C4*3 | - D4*3 | - E4*3", "ooh 2": "- A3*3 | - B3*3 | - C4*3"}, at + 16, 0.5)
        yield self.wait(at + 28)
        self.band({"ooh": "E4*4 E4*4 E4*4 E4*4", "ooh 2": "C4*4 C4*4 C4*4 C4*4"}, at + 28, 0.4)
        self.run(self.bellboy(at + 36))
        for i in range(8):
            self.run(self.suitcase(at + (44 + i if i < 4 else 48 + i), 3 if i < 4 else 2, BAGS[i % 4]))
        yield self.wait(at + 42)
        self.tells("Hop over every suitcase")
        self.run(self.hat_box(at + 60))
        yield self.wait(at + 56)
        self.tells(HOP)
        yield self.wait(at + 73)

    def bellboy(self, at):
        """He comes in with far too many suitcases."""
        yield self.wait(at - 1)
        self.door.picture = "door_half"
        yield 0.1
        self.door.picture = "door_open"
        boy = self.someone("boy-blond-letterman", 320, 8)
        boy.y = 108
        for i, bag in enumerate(BAGS):
            boy.lift(Actor(bag, boy.x, boy.y))
        yield self.wait(at + 1)
        boy.wiggle()
        yield self.wait(at + 2)
        for bag in boy.drop():
            bag.remove()
        self.door.picture = "door_shut"
        # over there the line on top isn't over what he says
        yield boy.glide(462, 146, 0.8)
        boy.say("Uh oh.", 1.4)
        yield self.wait(at + 22)
        boy.say("Sorry!", 1.5)
        yield self.wait(at + 26)
        self.door.picture = "door_open"
        yield boy.glide(320, 106, 0.8)
        self.hoppers.remove(boy)
        boy.remove()
        self.door.picture = "door_shut"

    def suitcase(self, beat, step, picture):
        """It takes two steps a beat, and it's on his step at exactly the beat."""
        way = [s for s in range(8, -1, -1) if (s - step) % 2 == 0]
        first = beat - way.index(step)
        yield self.wait(first - 0.9)
        case = self.someone(picture, 320 + random.randint(-6, 6), 8)
        for i, s in enumerate(way):
            case.leap(s, 60 / self.tempo * 0.9, 26, 320 + random.randint(-6, 6))
            yield self.wait(first + i)
            self.drum("sticks", 0.4)
            if s == step and self.thor.stair == s and self.last_hop < beat - 0.8:
                # he can still get up in the last moment
                yield self.counts[2] - 0.05
                if self.last_hop < beat - 0.8 and self.thor.stair == s and not self.falls:
                    self.run(self.slides_down())
        self.hoppers.remove(case)
        yield case.glide(320 + random.choice((-1, 1)) * 130, 290, 0.5)
        yield 0.6
        case.remove()

    def slides_down(self):
        """He sits on a suitcase and goes down the stairs, and every step he hits sings."""
        self.falls, self.row = 1, 0
        self.sound("whoosh")
        for s in range(self.thor.stair - 1, -1, -1):
            self.thor.leap(s, 0.13, 5)
            self.sings(s, 0.5)
            self.past.append((self.beat, s))
            yield 0.13
        self.shake(3, 0.2)
        self.burst("dust", self.thor, 6)
        yield 0.2
        self.falls = 0

    def hat_box(self, at):
        """The last one stays on the lowest step, and there's a spring in it."""
        yield self.wait(at - 8)
        self.hat = self.someone("hat_box", 320, 8)
        for s in range(8, 0, -1):
            self.hat.leap(s, 60 / self.tempo * 0.9, 20)
            yield self.wait(at - s + 0.4)
        yield self.wait(at + 8)
        self.hoppers.remove(self.hat)
        self.hat.remove()

    def springs(self):
        """From the lowest step over all the others to the highest one, and his voice goes along."""
        self.hat.pop(1.7)
        self.sound("pop")
        self.falls = 1
        far = max(0.35, self.seconds_to(self.at_joy + 61))
        self.thor.leap(8, far, 50)
        for s in range(2, 8):
            self.note(NOTES[s], 0.1, "aah", 0.7, far * s / 8)
        yield far
        self.falls = 0
        self.shake(3, 0.2)
        n = self.first()
        if n and n.beat == self.at_joy + 61:
            self.sings(8, 1)
            self.past.append((self.beat, 8))
            self.right(n)

    def round(self):
        """Row, row, row your boat. Three do what he did four beats ago, and the others eight beats ago."""
        self.sings_at(122)
        at = self.at_round = self.at_joy + 76
        self.tells("Keep hopping! Your friends copy you")
        self.put(ROW, at)
        self.put(ROW, at + 16)
        self.swing("CCCCCCCCC", at, 0.6)
        yield self.wait(at - 1)
        self.left.comes((246, 211, 177))
        yield self.wait(at + 3)
        self.others.comes((394, 429, 463))
        yield self.wait(at + 32)

    def solo(self):
        """All the steps glow, and every one is right as long as it's on the beat."""
        self.sings_at(128)
        at = self.at_solo = self.at_round + 34
        self.free = True
        for s in range(1, 9):
            self.lights[s].tint = RAINBOW[s]
        self.tells("Your solo! Hop when the lights meet")
        self.swing("CFGCCFGC", at - 2, 0.9)
        self.band({"trumpet": " ".join(["-*1.67 E4*0.33 G4/2 -/2 -", "-*1.67 A4*0.33 G4/2 E4/2 -"] * 3)}, at + 2, 0.45)
        yield self.wait(at + 28)
        self.free = False
        for s in range(1, 9):
            self.lights[s].tint = None
        self.left.goes_home([PLACES[i] for i in (2, 1, 0)])
        self.others.goes_home(PLACES[3:])

    def idea(self, step):
        """A note of his solo. On the beat it counts, and the same step a third time doesn't."""
        slot = round(self.beat)
        if self.time < self.stumbles or self.wild:
            return
        if slot == self.slot:
            return
        off = (self.beat - slot) * 60 / self.tempo
        if abs(off) > self.counts[0]:
            self.row = 0
            return self.word("Too late" if off > 0 else "Too early")
        self.row = self.row + 1 if self.slot in (slot - 1, slot - 2) else 1
        self.slot = slot
        if [s for _, s in self.past[-3:]] == [step] * 3:
            return
        self.flare[step] = 1.3
        self.burst("sparks", (self.thor.x, FEET[step]), 5)
        self.stops(3 if self.row >= 5 else 2)

    def mouse_king(self):
        """The doors fly open, and here come the people from The Nutcracker. His belly is as good as a trampoline."""
        at = self.at_king = self.at_solo + 32
        self.tells("The Mouse King! Bounce on his belly")
        self.door.picture = "door_open"
        self.burst("drops", (320, 60), 12)
        self.king = self.someone("mouse_king", 320, 8)
        self.band({"tuba": " ".join(["C2 G1"] * 8 + ["C2*2"]), "ride": " ".join(["x x*0.67 x*0.33"] * 8)}, at, 0.8)
        self.notes += [Note(at + 2 * i + 1, 8 - i, "king") for i in range(8)]
        for i in range(8):
            yield self.wait(at + 2 * i - 0.5)
            self.king.leap(8 - i, 0.5 * 60 / self.tempo, 22)
            yield self.wait(at + 2 * i)
            self.shake(3, 0.15)
            self.note("C3", 0.4, "timpani", 0.8)
            self.burst("dust", self.king, 4)
            self.door.picture = "door_shut" if i > 1 else "door_open"
            if self.thor.stair == self.king.stair:
                self.bounces()
        yield self.wait(at + 17)
        # beside the carpet, so his head isn't where the lights meet
        self.king.leap(0, 0.4, 30, 190)
        yield 0.7
        self.king.say("Laaa", 1.7, big=True)
        self.note("E2", 1.8, "aah", 1)
        self.shake(2, 1.4)
        yield 1.9

    def bounces(self):
        """Off he goes, three steps up or three steps down."""
        k = self.king.stair
        up = k <= 3 or (k <= 5 and random.random() < 0.5)
        to = k + 3 if up else k - 3
        self.king.pop(1.35)
        self.sound("pop")
        for i in range(1, 4):
            self.note(NOTES[k + sign(to - k) * i], 0.12, "aah", 0.7, 0.05 * i)
        self.thor.leap(to, 0.34, 38)

    def big_stairs(self):
        """The love song from The Nutcracker is the same eight steps, only slow and huge, and everybody takes them with him."""
        self.notes = []
        self.darkness = 0.35
        self.thor.shines = 150
        # the six and he in the front row, the guests behind them, and the Mouse King at the back
        rows = [self.friends[:]] + [[self.someone(MORE[r * 6 + i], 0, 8, alpha=0) for i in range(6)] for r in range(2)]
        rows.append([self.king] + [self.someone(p, 0, 8, alpha=0) for p in MORE[12:17]])
        for r, row in enumerate(rows):
            for i, one in enumerate(row):
                one.home = 320 + (-1 if i % 2 else 1) * (52 + 40 * (i // 2)) if r < 3 else 320 + (i + 1) // 2 * (-44 if i % 2 else 44)
        self.rows = rows[:1]
        self.tells("Everybody up!")
        yield from self.up_again()
        self.beat, self.tick, self.past = 0, -1, []
        self.sings_at(84)
        for again in (0, 1):
            self.rows = rows if again else rows[:3]
            at = 2 + again * 17
            self.tells("Lead everybody down the stairs")
            self.put(DOWN, at)
            self.band({"aah": "E4*2 D4 C4 B3*2 A3 G3 G3*2 E3*2", "aah 2": "G4*2 G4 E4 E4*2 C4 C4 B3*2 G3*2", "tuba": "C2*2 G2 A2 E2*2 F2 C2 G2*2 C2*2",
                       "horn": "E3*2 D3 E3 E3*2 F3 E3 D3*2 E3*2"}, at, 0.6 + 0.4 * again)
            if again:
                self.band({"trumpet": "C5*2 B4 A4 G4*2 F4 E4 D4*2 C4*2", "timpani": "C3 - D3 C3 B2 - C3 C3 D3 D3/2 D3/2 C3*2"}, at, 0.9)
            for beat, step in on_beats(DOWN):
                yield self.wait(at + beat)
                self.all_take(step, 2 + 2 * again)
            yield self.wait(at + 12)
            if not again:
                self.tells("Everybody up!")
                yield from self.up_again()
        self.falls = 1
        self.drum("cymbal", 1)
        self.darkness = 0
        self.stay = [1] * 9
        self.cheer(None, 3)
        self.sound("crowd")
        for x in (150, 320, 490):
            self.burst("confetti", (x, 90), 14)
        yield 3

    def up_again(self):
        """Everybody runs up to the window, and that's the scale from the beginning, only fast."""
        self.falls = 1
        self.stay = [0] * 9
        for s in range(1, 9):
            self.flare[s] = 1
            self.thor.leap(s, 0.12, 12)
            self.sings(s, 0.8)
            self.all_take(s)
            yield 0.15
        self.falls = 0

    def all_take(self, step, hard=0):
        """All of them take that step together, the first row next to him and the others behind."""
        for r, row in enumerate(self.rows):
            for i, one in enumerate(row):
                s = min(8, step + r)
                new, deep = not one.alpha and step + r <= 8, max(0, step + r - 8) * 4
                moves, one.deep = one.stair != s or one.deep != deep, deep
                if new:
                    # whoever wasn't there yet starts on that step, at his own place
                    one.x, one.y, one.alpha = one.home, FEET[s], 1
                if new or moves:
                    one.leap(s, 0.2 + 0.01 * i, 14)
        if hard:
            self.stay[step] = 1
            self.shake(hard, 0.15)
            self.drum("bass-drum", 0.7)

    # ---- what he does

    def first(self):
        return self.notes[0] if self.notes else None

    def press(self, key):
        if key in ("up", "down", "space"):
            self.hands()
            self.wants({"up": 1, "down": -1, "space": 0}[key])

    def hands(self):
        """Whoever hits everything at once stumbles, and for a second nothing counts. No song is so fast that two keys come right after each other."""
        if self.time - self.last_key < 0.06 and not self.patient:
            self.stumbles = self.time + 1
        self.wild = self.time - self.last_key < 0.2 and not self.patient
        self.last_key = self.time

    def click(self, x, y, thing):
        """A click on a step takes him there. When a light is about to be there it has to be that step, or close to it."""
        self.hands()
        if self.falls or self.over:
            return
        n, t = self.first(), self.thor
        on = min(range(1, 9), key=lambda s: abs(FEET[s] + 5 - y))
        stairs = abs(x - 320) < WIDE[on] + 20 and LOW[8] - 36 < y < LOW[1] + 14
        himself = abs(x - t.x) < 24 and t.y - 60 < y < t.y + 8
        if n and self.seconds_to(n.beat) < self.counts[1]:
            low = LOW[n.step] + 14
            king = n.kind == "king" and abs(x - 320) < 45 and low - 90 < y < low
            if stairs and low - 50 < y < low or king or himself and n.step == t.stair:
                return self.takes(n.step, n)
            self.wrong(n, "Click on the step" if not stairs else "Too low" if y > low - 25 else "Too high")
            if self.patient:
                return
        if himself:
            self.takes(t.stair)
        elif stairs:
            self.takes(on)

    def wants(self, way):
        """Higher, lower or the same again. When a light is about to be there, that's where he goes, and if not it's one step."""
        if self.falls or self.over:
            return
        n, step = self.first(), self.thor.stair
        if n and self.seconds_to(n.beat) < self.counts[1]:
            if way == sign(n.step - step):
                return self.takes(n.step, n)
            self.wrong(n, "Wrong key")
            if self.patient:
                return
        self.takes(clamp(step + way, 1, 8))

    def wrong(self, note, text):
        """The wrong key or the wrong step. While he only learns it that costs nothing."""
        self.word(text, "bad")
        if not self.patient:
            note.wrong += 1
            self.last_wrong = self.time
            self.wrongs = min(5, self.wrongs + 1)

    def word(self, text, tone="plain"):
        """What was off, beside the carpet and never on a face or on the lights that meet."""
        self.float(text, (self.thor.home + (0 if self.rows else 104), FEET[self.thor.stair] + 22), tone)

    def takes(self, step, note=None):
        """He leaps there and sings every step on the way."""
        if self.patient and not note:
            # he only learns it now, so he stays where he is
            return self.word("Too early", "bad")
        old, way = self.thor.stair, sign(step - self.thor.stair)
        far = abs(step - old)
        self.last_hop = self.beat
        self.thor.leap(step, 0.1 + 0.012 * far, 13 + 4 * far, 320 + (random.choice((-9, 9)) if step == old else 0))
        for i in range(1, far):
            self.note(NOTES[old + way * i], 0.08, "aah", 0.45, 0.025 * i)
        self.past.append((self.beat, step))
        off = self.seconds_to(note.beat) if note else 9
        counts = note and note.wrong < 2 and self.time > self.stumbles and not self.wild
        if counts and self.wrongs > 2:
            # three wrong keys in a row, so he's only hitting something. It counts again after one or two right ones
            counts = False
            self.word("Look at the key", "bad")
        if note:
            self.wrongs = max(0, self.wrongs - 1)
        hit = counts and abs(off) <= self.counts[0] and not note.wrong
        self.sings(step, 1 if hit else 0.6)
        if hit:
            self.right(note)
        elif self.free:
            self.idea(step)
        elif counts:
            self.close(note, off)
        elif note or self.last_wrong == self.time:
            pass                                        # he already read that it was the wrong key
        elif self.time - self.late < 0.4:
            self.word("Too late", "bad")
        elif self.notes and self.seconds_to(self.notes[0].beat) < 1:
            self.word("Too early", "bad")

    def sings(self, step, loud):
        if step:
            self.note(NOTES[step], 0.42, "aah", loud)
            self.flare[step] = max(self.flare[step], 0.35)

    def right(self, note):
        """On the beat and on the right step: it lights up, and somebody stops to listen."""
        self.notes.remove(note)
        note.away()
        self.row += 1
        self.flare[note.step] = 1.4
        self.burst("sparks", (self.thor.x, FEET[note.step]), 6)
        # when it's right somebody sings along an octave lower
        self.note(NOTES[note.step] - 12, 0.5, "aah", 0.35)
        self.stops(4 if note.kind == "king" else 3 if self.row >= 5 else 2)
        self.lands(note)

    def close(self, note, off):
        """A bit too early or too late is still one point, and he reads which one it was."""
        self.notes.remove(note)
        note.away()
        self.flare[note.step] = 0.8
        self.row //= 2
        if not note.wrong:
            self.word("A bit early" if off > 0 else "A bit late")
        self.stops(1)
        self.lands(note)

    def lands(self, note):
        if note.kind == "spring":
            self.run(self.springs())
        elif note.kind == "king":
            self.bounces()

    def stops(self, n):
        self.score += n
        for side in self.fans:
            side.full = min(1, self.score / 280)
        self.tells(self.told)

    def missed(self, note):
        note.away()
        self.row, self.late = 0, self.time

    # ---- every step

    def update(self, dt):
        n = self.first()
        # the first three notes wait until he's found the key
        if len(self.past) >= self.patient or self.waited > 15:
            self.patient = 0
        if self.patient and n and self.beat >= n.beat - 0.02:
            self.waited += dt
        else:
            self.beat += dt * self.tempo / 60
        now = int(self.beat // 1)
        if now != self.tick:
            self.tick = now
            self.ticks(now)
        while self.notes and self.too_late():
            self.missed(self.notes.pop(0))
        # held down he runs, but never when a light is close
        way = self.held("up") - self.held("down")
        if way and self.time - self.last_key > 0.3 and (self.beat - self.last_hop) * 60 / self.tempo > 0.1 and not self.falls:
            if not (self.notes and self.seconds_to(self.notes[0].beat) < 0.6) and 1 <= self.thor.stair + way <= 8:
                self.takes(self.thor.stair + way)
        for one in self.hoppers:
            one.goes(dt)
        self.left.listens(dt)
        self.others.listens(dt)
        self.shine(dt)

    def too_late(self):
        """A light is over when the next one is closer, or after a third of a second."""
        ago = -self.seconds_to(self.notes[0].beat)
        return ago > self.counts[0] and (ago > self.counts[2] or len(self.notes) > 1 and self.seconds_to(self.notes[1].beat) < ago)

    def ticks(self, beat):
        """Everybody snaps on two and four, and the lamps swell up."""
        if beat % 2 and beat > 0 and self.tempo > 90:
            self.drum("sticks", 0.4)
            for one in self.friends:
                if not one.stair:
                    one.hop(4, 0.16)
            for s in self.soldiers:
                s.hop(3, 0.14)

    def shine(self, dt):
        """The lights on the way to the middle, how much every step glows, and the rain."""
        near = [0] * 9
        for i, n in enumerate(self.notes):
            left = max(0, (n.beat - self.beat) / AHEAD)
            if left > 1:
                break
            if not n.lamps:
                n.lamps = [Actor("spark", 0, 0, layer="air", shadow=False) for _ in (0, 1)]
            # right above him they meet at both sides of his head, so they never run over his eyes
            gap = 30 if 0 < n.step - self.thor.stair < 4 else 12
            for side, lamp in zip((-1, 1), n.lamps):
                lamp.x, lamp.y = 320 + side * (gap + (WIDE[n.step] - gap) * left), EDGE[n.step] + 6
                lamp.alpha, lamp.scale = (1, 1.6) if i == 0 else (0.55, 0.8)
            near[n.step] = max(near[n.step], 0.35 + 0.4 * (1 - left) if i == 0 else 0.2)
        pulse = 0.3 + 0.35 * (1 - self.beat % 1) if self.free else 0
        for s in range(1, 9):
            self.flare[s] = max(0, self.flare[s] - dt * 2.6)
            a = round(min(1, max(self.flare[s], near[s], pulse, 0.75 * self.stay[s])), 2)
            if self.lights[s].alpha != a:
                self.lights[s].alpha = a
        self.rain.picture = "rain%d" % (int(self.time * 11) % 4)
        swell = round(0.45 + 0.4 * max(0, 1 - self.beat % 2) ** 2, 2)
        for lamp in self.lamps:
            lamp.alpha = swell
        self.hints()

    def hints(self):
        """The key he needs next hangs over his head. It's pale while the lights run, and bright when they meet."""
        n, at = self.first(), self.thor.stair
        solo = self.free and not self.falls
        for i, pair in enumerate(self.beats):
            # nothing is written for his solo, so the beat runs along the step he's on
            left = (i + 1 - self.beat % 1) / 3
            for side, lamp in zip((-1, 1), pair):
                lamp.alpha = 0 if not solo or not at else 1 if i == 0 else 0.55
                lamp.x, lamp.y, lamp.scale = 320 + side * (12 + 150 * left), EDGE[at] + 6, 1.6 if i == 0 else 0.8
        if solo:
            self.climbs = at < 2 or self.climbs and at < 8
            return self.tip.show("up" if self.climbs else "down", "Any step", (1 - self.beat % 1) * 60 / self.tempo < 0.2)
        # high over the top steps the key would be behind the line on top, so it waits until he's down again
        high = self.thor.y - self.thor.z < (104 if at == 8 else 116) + (30 if self.thor.path else 0)
        if not n or self.falls or high or self.seconds_to(n.beat) > 1.6:
            return self.tip.show()
        # the Mouse King's face is right above him, so then it hangs beside him
        self.tip.aside = (104, 22) if n.kind == "king" else (0, 0)
        way, left = sign(n.step - at), self.seconds_to(n.beat)
        word = "Bounce" if n.kind == "king" else "Hop over" if n.kind == "case" and not way else {1: "Higher", -1: "Lower", 0: "Hop"}[way]
        # whoever can do it only gets it pale, until he misses one
        self.tip.show({1: "up", -1: "down", 0: "space"}[way], word, left < READY and self.row < 12)
        # the stairs are dark, so the pale one is still easy to read
        self.tip.alpha = max(self.tip.alpha, 0.9)

    def demo(self):
        keys = {1: "up", -1: "down", 0: "space"}
        while True:
            n = self.first()
            if n and self.seconds_to(n.beat) < 0.04:
                yield self.tap(keys[sign(n.step - self.thor.stair)])
            yield


# the round lamps on the posts of the railing
LAMPS = ((97, 152), (543, 152), (158, 52), (482, 52), (11, 152), (629, 152))
