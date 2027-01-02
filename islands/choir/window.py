"""Choir, the fourth year. Four voices are four rings of a big window, and when all of them fit there's a fifth one nobody sings."""
import math
import random

from minigame import Actor, Game, KeyPlate, Words, chance, clamp, pictures

X, Y = 320, 132                                         # the middle of the window
RIM = (104, 89, 74, 59, 44)                             # how far out every ring goes, and the ship is what's left in the middle
PANES = 10                                              # pieces of glass in every ring
FAST, PUSH, BRAKE = 130, 430, 540                       # a ring is heavy: it needs a moment to get going, and it rolls on when he lets go
BRIGHT = 80                                             # with so many points all 40 panes are lit
ASTRAY = 40                                             # whoever turns a ring further the wrong way gets nothing for it
PULL = 12                                               # so close it falls into its place by itself
CHORDS = {"C": (48, 55, 60, 64), "F": (53, 57, 60, 65), "G": (55, 59, 62, 67)}
# My Bonnie lies over the ocean, in bits, with the chord under each of them
VERSE = [("C", "G4 E5 D5 C5"), ("F", "D5 C5 A4 G4 E4"), ("C", "G4 E5 D5 C5"), ("G", "C5 B4 C5 D5"),
         ("C", "G4 E5 D5 C5"), ("F", "D5 C5 A4 G4 E4"), ("F", "G4 A4 D5 C5"), ("G", "B4 A4 B4 C5")]
CHORUS = [("C", "G4*3"), ("C", "C5*3"), ("F", "A4*3"), ("F", "D5*3"), ("G", "B4 B4 B4"), ("G", "B4 A4 B4"), ("C", "C5*2 D5"), ("C", "E5*3")]
# who sings which ring, from the outside to the inside, and where they stand: two on each side, so they can hear each other
FOUR = [("thor", 86), ("boy", 551), ("scarf", 146), ("braids", 493)]
STAGE = 253                                             # where their feet are
LAMP = (336, 246)                                       # the green lamp on the judge's desk
DECK = 84                                               # the ship flies 34 over its spot, so it's always in front of the window, and its middle is 50 higher
NIGHT, SHADOW, WHITE = "#938cb4", "#4a4462", "#ffffff"

for n, r in enumerate(RIM[:4]):
    pictures("ring%d.png" % n, 2 * r, 2 * r, "ring%d ring%d_gold" % (n, n), whole=True)
    pictures("panes%d.png" % n, 2 * r, 2 * r, " ".join("panes%d_%d" % (n, i + 1) for i in range(PANES)), whole=True)
pictures("ship.png", 88, 88, "ship_dark ship_lit ship_gone", whole=True)
pictures("singers.png", 64, 78, " ".join("%s_%s" % (who, how) for who in ("thor", "scarf", "boy", "braids") for how in ("hum", "aah", "ooh", "up")), whole=True)
pictures("heads.png", 92, 112, " ".join("head%d%s" % (n, up) for up in ("", "_up") for n in range(10)), whole=True)
pictures("boxes.png", 180, 34, " ".join("box%d_%d" % (n, look) for n in range(6) for look in range(3)), whole=True)
pictures("judge.png", 48, 72, "judge_writes judge_left judge_right", whole=True)
# light has soft edges, so nobody may cut them off
for name, wide, tall in (("rays_a", 688, 384), ("rays_b", 688, 384), ("halo", 400, 400), ("glass_floor", 330, 30), ("flames_a", 688, 230), ("flames_b", 688, 230)):
    pictures(name + ".png", wide, tall, name, whole=True)


class Ring:
    """One voice. angle is how far its part of the window is turned: below 0 it's too low, above 0 too high."""

    def __init__(self, game, n, who, voice):
        self.game, self.n, self.who, self.voice = game, n, who, voice
        self.angle, self.speed, self.sits, self.shakes = 0, 0, True, random.random() * 6
        self.note, self.quiet, self.jump = 60, 1, None
        self.astray, self.won, self.why = 0, -9, ""     # how far he turned it the wrong way, when he brought it back, and why that was no point
        self.middle = (RIM[n] + RIM[n + 1]) / 2
        self.glass = Actor("ring%d" % n, X, Y, joint="middle", layer="screen", shadow=False)
        # the panes that are lit already, all of them in one picture
        self.panes = Actor("panes%d_1" % n, X, Y, joint="middle", layer="screen", shadow=False, alpha=0)
        self.glass.attach(self.panes)

    def lights(self, many):
        """That many of its panes have their real color."""
        self.panes.picture, self.panes.alpha = "panes%d_%d" % (self.n, many), 1
        self.panes.flash()

    def goes_off(self, angle, seconds=0.28):
        """It slips out of its place, and somebody has to turn it back."""
        if self.sits:
            # whoever taps before anything jumps out gets nothing for the next one
            self.astray, self.why = (ASTRAY, "Too early") if self.game.early else (0, "Wrong way first")
            self.game.early = False
        self.sits, self.speed, self.jump = False, 0, [0, seconds, self.angle, angle]

    def off(self):
        """How far it's turned, or where it's sliding to right now."""
        return 0 if self.sits else self.jump[3] if self.jump else self.angle

    def fits(self, loud=True):
        """Clack."""
        self.sits, self.angle, self.speed, self.jump = True, 0, 0, None
        if loud:
            self.glass.pop(1.04)
            self.game.clack(self)

    def turn(self, way, dt):
        """Pushes it to the left (-1) or to the right (1), or lets it roll (0)."""
        if self.sits or self.jump:
            return
        if way:
            self.speed = clamp(self.speed + way * PUSH * dt, -FAST, FAST)
        else:
            self.speed -= clamp(self.speed, -BRAKE * dt, BRAKE * dt)
            if abs(self.angle) < self.game.pull and abs(self.speed) < 75:
                self.speed = -80 * sign(self.angle)
                if abs(self.angle) < 2:
                    return self.fits()
        before = self.angle
        self.angle += self.speed * dt
        if way * before > 0:
            self.astray += abs(self.speed) * dt
        # it can't roll past the top while he holds the right key, so he only has to hold it until it clacks
        if way * before < 0 and before * self.angle <= 0:
            self.fits()

    def step(self, dt):
        if self.jump:
            j = self.jump
            j[0] += dt
            k = min(1, j[0] / j[1])
            self.angle = j[2] + (j[3] - j[2]) * k * (2 - k)
            if k == 1:
                self.jump = None
        self.angle = (self.angle + 180) % 360 - 180
        off = abs(self.angle)
        # far off it rattles fast, close it's slow, and right is still. his voice shakes along
        self.shakes += dt * 6.283 * min(8, 0.8 + off / 9)
        shake = 0 if self.sits else math.sin(self.shakes)
        self.glass.angle = self.angle + 1.3 * shake
        self.voice.note = round(self.note + clamp(self.angle / 25, -3, 3), 2)
        self.voice.loud = round(self.quiet * (0.34 if self.sits else 0.4 + 0.22 * shake), 2)
        # and so does he, on tiptoe when he's too high. when it fits all of them sway the same way
        still = self.game.hush_now or not self.quiet
        self.who.angle = 0 if still else round(1.5 * math.sin(self.game.time * 2.2), 1) if self.sits else round(shake * min(5, 1 + off / 16), 1)
        self.who.z = 0 if self.sits else int(clamp(self.angle / 8, 0, 8))


class Moth(Actor):
    """It never stays anywhere for long, and its wings only rest while it sits."""

    def __init__(self, x, high):
        Actor.__init__(self, "moth_open", x, STAGE + 9, z=STAGE + 9 - high, layer="screen", shadow=False)
        self.sits_on = None                             # the ring of whoever has it on their nose
        self.place, self.beats, self.fast = (x, high), 0, 200

    def flies(self, dt):
        """A bit closer to where it wants to be, up and down on the way. True once it's there."""
        dx, dy = self.place[0] - self.x, self.place[1] - self.y + self.z
        far = math.sqrt(dx * dx + dy * dy)
        self.beats += dt
        if far < 3:
            self.angle, self.picture = 0, "moth_open" if self.beats % 1.3 < 0.1 else "moth"
            return True
        go = min(1, self.fast * dt / far)
        self.x += dx * go
        self.z -= dy * go + 70 * dt * math.cos(self.beats * 12)
        self.angle = round(clamp(dx * 0.25, -16, 16))
        self.picture = "moth_open" if self.beats % 0.18 < 0.09 else "moth"
        return False


def sign(n):
    return (n > 0) - (n < 0)


def mix(a, b, k):
    """A color between two others."""
    return "#" + "".join("%02x" % int(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k) for i in (1, 3, 5))


class Window(Game):
    title = "The Fifth Voice"
    how = "You're one of four singers at the state contest. When a voice is off, its ring of the window turns. Bring the gold note back to the top. Every ring you bring back is one point and lights up more of the glass."
    controls = [("left", "turn it left"), ("right", "turn it right"), ("mouse", "hold the left or right side")]
    arrows_by = "mouse"
    goals = (30, 50, 80)
    instruments = "aah ooh timpani cymbal horn"
    called = "the contest"
    school = "In 2025 a small group from Bonney Lake was second in the state."
    scene = "contest_hall"
    moves = []

    def start(self):
        self.hall()
        self.four = [Actor("%s_hum" % who, x, STAGE, layer="screen", shadow=False, clicks=(6, 6, 4)) for who, x in FOUR]
        self.thor = self.four[0]
        self.rings = [Ring(self, n, who, self.voice("aah")) for n, who in enumerate(self.four)]
        self.ship = Actor("ship_dark", X, Y, joint="middle", layer="screen", shadow=False)
        self.bright = Actor("ship_lit", X, Y, joint="middle", layer="screen", shadow=False, alpha=0)
        self.shade = Actor("shade", X, Y + 0.6, joint="middle", layer="screen", shadow=False, alpha=0)
        self.keys = {way: KeyPlate(way, "Hold", None, X + 152 * s, Y, layer="screen") for way, s in (("left", -1), ("right", 1))}
        # a gold note goes around with the ring he has, and a pale one shows where it belongs: at the top
        self.goal = Actor("gold_note", X, STAGE - 7, joint="middle", layer="screen", shadow=False, alpha=0)
        self.mark = Actor("gold_note", X, STAGE - 6, joint="middle", layer="screen", shadow=False, alpha=0)
        self.tip, self.notes = None, []
        # on a dark plate under the ship he reads what his last key was worth
        self.worth, self.read = Words("", X, Y + 78, size=2, plate=True, layer="screen", alpha=0), -9
        # after a lost round the rings fall into place from further away, and fewer of them slip
        self.lost = min(2, self.lost_rounds)
        self.pull, self.idle, self.neat, self.wrong, self.early = PULL + 3 * self.lost, 0, 0, False, False
        self.pick, self.grip, self.moved = 0, None, 0
        self.last_key, self.slips = -9, -9
        self.sailor, self.flies, self.flown, self.awake, self.wind, self.was_at = None, False, 0, [], [0, 0], None
        self.chord, self.going, self.told, self.rough, self.seen = 0, False, "", 0, None
        self.moth = self.bar = None
        self.dark, self.ringing, self.hush_now, self.noise, self.spark, self.ends = False, 0, False, 0, 0, False
        self.wonder = 0                                 # until when all four of them look at the window
        self.turn = 0
        self.quick, self.since = 3, 0                   # how many seconds he needs for a chord
        self.day = 0.5                                  # how much light comes through the window
        self.sway = 1                                   # how far the heads in front of us go from side to side
        self.tune_to("C")
        for ring in self.rings:
            ring.quiet = 0
        self.run(self.judges())

    def hall(self):
        """The hall is full, but it's too dark in the boxes to see that until the ship sails past them."""
        def light(name, z=0, **more):
            return Actor(name, 320, 342 + z, z=z, layer="floor", shadow=False, **more)
        self.lit, self.gold = light("hall_light", 1, alpha=0.4), light("hall_gold", 2, alpha=0)
        self.rays = [light("rays_a", 3, alpha=0.3), light("rays_b", 4, alpha=0.3)]
        self.flames = [Actor(name, 320, 384 + n, z=384 + n - 278, layer="floor", shadow=False, alpha=0.4) for n, name in enumerate(("flames_a", "flames_b"))]
        self.dust = [Actor("far_light", random.randint(150, 490), random.randint(60, 240), z=0, layer="air", shadow=False, alpha=0) for _ in range(9)]
        self.floor = Actor("glass_floor", X, 262, z=0, layer="air", shadow=False, alpha=0.4)
        self.halo = Actor("halo", X, Y - 1, joint="middle", layer="screen", shadow=False, alpha=0.4)
        self.frame = Actor("frame", X, Y - 0.8, joint="middle", layer="screen", shadow=False)
        self.boxes = [Actor("box%d_0" % n, 77 if n < 3 else 558, 350, z=350 - (69, 157, 227)[n % 3], layer="floor", shadow=False, alpha=0) for n in range(6)]
        self.heads = [Actor("head%d" % n, x, 350 + n % 3, layer="screen", shadow=False, tint=SHADOW)
                      for n, x in enumerate((14, 58, 103, 148, 193, 447, 492, 537, 582, 627))]
        self.desk = Actor("judge_desk", 316, 322, layer="screen", shadow=False)
        self.judge = Actor("judge_writes", 292, 324, layer="screen", shadow=False)
        # what the ship wakes up, and where that is: six rows of boxes, everybody in front of us and the judge
        self.seats = [[box] for box in self.boxes] + [self.heads[:5], self.heads[5:], [self.judge]]
        self.spots = [(77, 56), (77, 142), (77, 214), (558, 56), (558, 142), (558, 214), (104, 282), (536, 282), (316, 276)]
        # when the window is dark there are still the shells at their feet and a few candles
        self.shells = [Actor(None, x, y, shines=0) for x, y in ((140, 236), (500, 236), (108, 84), (532, 84))]

    def judges(self):
        """She looks at whoever sings, and then she writes again."""
        while True:
            yield random.uniform(1.4, 3)
            if not self.hush_now:
                self.judge.picture = random.choice(("judge_writes", "judge_left", "judge_right"))

    def tune_to(self, chord):
        for ring, note in zip(self.rings, CHORDS[chord]):
            ring.note = note

    # ---- the contest

    def play(self):
        yield from self.first_ring()
        yield from self.verse(7, 2)
        yield from self.verse(11, 3)
        self.run(self.moths(20))
        yield from self.verse(20, 2)
        yield from self.cloud()
        yield from self.chorus()
        yield from self.last_chord()
        yield from self.sails()
        yield from self.silence()

    def tells(self, text):
        self.told = text
        self.call(text)

    def first_ring(self):
        """Only the ring on the outside is off, and it's his."""
        self.tells("Turn the ring until the note is on top")
        self.going = True
        self.rings[0].quiet = 1
        self.rings[0].goes_off(-88, 0.01)
        # there's nothing else to do yet, so it waits for him
        yield self.until(self.everybody, 30)
        yield 0.5
        # they all turn around, because somebody sang and it was none of them
        self.tells("It fits! Every ring is 1 point")
        self.wonder = self.time + 1.5
        self.thor.say("I hear a fifth voice!", 1.8)
        yield 1.7
        self.four[3].say("It only comes when we all fit.", 2)
        yield 1.9
        self.tells("Turn the ring until the note is on top")
        # the other three breathe in and start, one after the other
        for ring, off in zip(self.rings[1:], (42, -35, 48)):
            ring.quiet = 1
            ring.who.hop(5, 0.2)
            ring.goes_off(off)
            ring.who.say("I'm too high" if off > 0 else "I'm too low", 1.4)
            self.choose()
            yield self.until(self.everybody, 8)
            yield 0.45

    def everybody(self):
        return all(r.sits for r in self.rings)

    def verse(self, seconds, many):
        """Every chord that fits is a bit of the song, and then some of the rings slip again."""
        end = self.time + seconds
        self.tells("Bring every note back to the top")
        while self.time < end:
            self.next_chord(many)
            yield self.until(self.everybody, 7)
            if not self.everybody():
                self.quick = min(9, self.quick + 3)
            yield 0.45

    def next_chord(self, many):
        """Up to so many rings slip. Whoever needed long for the last ones gets less of them."""
        self.tune_to(VERSE[self.chord % len(VERSE)][0])
        many = max(1, many - self.lost - (self.quick > 3.2) - (self.quick > 4.6))
        sitting, out = [r for r in self.rings if r.sits], []
        while sitting and len(out) < many:
            out.append(sitting.pop(random.randrange(len(sitting))))
        for k, ring in enumerate(out):
            ring.goes_off(random.choice((-1, 1)) * random.uniform(28, 72), 0.24 + 0.1 * k)
        self.since = self.time

    def clack(self, ring):
        """A ring falls into its place. When it was the last one, the whole window rings."""
        self.sound("breaker")
        self.shake(1.5, 0.1)
        if self.going:
            self.pays(ring)
        self.burst("sparks", (X, Y - RIM[ring.n] + 8), 5)
        ring.who.hop(4, 0.18)
        if self.bar is None and self.going and self.everybody():
            self.rings_out()
        self.choose()

    def pays(self, ring):
        """Every ring he brings back is a point. Whoever only turns it around and around gets nothing."""
        fair = ring.astray < ASTRAY
        ring.won = self.time
        self.shows("+1" if fair else ring.why, "#ffd86b" if fair else WHITE)
        if fair:
            had = self.panes()
            self.score += 1
            for n in range(had, self.panes()):
                self.rings[3 - n % 4].lights(n // 4 + 1)
            if had < 4 * PANES == self.panes():
                self.float("All 40!", (X, Y - 20), "good")

    def shows(self, text, color=WHITE):
        self.worth.text, self.worth.color, self.read = text, color, self.time
        self.worth.pop(1.2)

    def panes(self):
        """So many of the 40 panes are lit, from the inside to the outside and once around."""
        return min(4 * PANES, self.score * 4 * PANES // BRIGHT)

    def rings_out(self):
        """Whoom. The ship lights up, and a fifth voice sings that nobody has."""
        name, phrase = VERSE[self.chord % len(VERSE)]
        self.chord += 1
        self.rough = 0
        self.quick = (self.quick + self.time - self.since) / 2
        self.ringing = 1
        self.freeze(0.05)
        self.shake(3, 0.2)
        self.note("C3", 0.5, "timpani", 0.5)
        for i, note in enumerate(phrase.split()):
            self.note(note, 0.32, "ooh", 0.9, 0.08 + 0.29 * i)
        for who in self.four:
            self.run(self.sends(who))

    def sends(self, who):
        """What somebody sings flies into the window."""
        note = Actor("gold_note", who.x + 14 * sign(X - who.x), STAGE - 6, z=34, layer="screen", shadow=False)
        yield note.toss(X + random.uniform(-26, 26), STAGE - 6, random.uniform(0.35, 0.55), 40, z=STAGE - 6 - Y - random.uniform(-14, 22))
        note.remove()

    def moths(self, seconds):
        """It sits down on somebody's head, and nobody's allowed to wave at a contest."""
        end, last = self.time + seconds, None
        self.moth = Moth(X + 30, 60)
        self.moth.place = (X - 90, 150)
        yield 0.6
        self.tells("A moth! Turn the note back to the top")
        while self.time < end - 2:
            # it leaves the girl with the headscarf alone, and it never goes to somebody twice in a row
            ring = last = random.choice([r for r in self.rings if r is not last and r.who is not self.four[2]])
            self.moth.place = (ring.who.x + 5 * sign(X - ring.who.x), STAGE - 70)
            yield self.until(self.moth_sits, 2)
            # his shoulders shake, and until his ring is back where it was it doesn't leave him alone
            ring.goes_off(random.choice((-1, 1)) * random.uniform(24, 40), 0.3)
            ring.who.say("Hmpf.", 1)
            self.moth.sits_on = ring
            self.choose()
            yield 0.4
            yield self.until(lambda: ring.sits, 3.5)
            self.moth.sits_on = None
            self.moth.place = (X + random.choice((-150, 150)), random.uniform(120, 170))
            yield 0.4 + 1.5 * max(0, self.quick - 3)
        # from now on it only cares about the judge's lamp
        self.moth.place = None

    def moth_sits(self):
        return self.moth.picture == "moth" and self.moth.angle == 0

    def cloud(self):
        """A cloud in front of the sun. Now he has to listen, or follow the note, because that's the only thing that still shines."""
        self.dark = True
        self.tells("A cloud! Follow the note in the dark")
        end = self.time + 17
        while self.time < end - 5:
            self.next_chord(3)
            yield self.until(self.everybody, 6)
            yield 0.45
        self.dark = False
        self.tells("Bring every note back to the top")
        while self.time < end:
            self.next_chord(3)
            yield self.until(self.everybody, 6)
            yield 0.45

    def chorus(self):
        """Bring back my Bonnie. Now the song doesn't wait for anybody: in every bar a ring jumps out, and one tap the other way throws it back."""
        self.all_fit()
        self.tells("Rings jump out! Tap the key you see")
        self.bar, self.good_bars, self.neat = -1, 0, 0
        tempo = 138 - 14 * self.lost
        self.sway = 3.5
        yield 0.8
        for k in range(16):
            self.bar = k
            name, phrase = CHORUS[k % 8]
            self.tune_to(name)
            self.music({"ooh": phrase, "horn": "%s*3" % {"C": "C3", "F": "F3", "G": "G3"}[name]}, tempo, 0.9)
            self.note({"C": "C3", "F": "C3", "G": "D3"}[name], 0.6, "timpani", 0.7)
            out = [self.rings[k % 4]] + ([self.rings[(k + 2) % 4]] if k > 7 + 4 * self.lost else [])
            for ring in out:
                ring.goes_off(random.choice((-1, 1)) * 24, 0.08)
            self.choose()
            yield 180 / tempo
            if all(r.sits for r in out):
                self.good_bars += 1
                if self.good_bars % 2 == 0:
                    self.ringing = 1
            else:
                self.neat = 0
            self.all_fit()
        self.bar = None

    def all_fit(self):
        for ring in self.rings:
            ring.fits(False)

    def last_chord(self):
        """All four pull away, and he holds them for eight seconds while it gets brighter and brighter."""
        self.bar = 99
        self.tells("The last chord! Tap every ring back")
        self.tune_to("C")
        for k in range(16):
            for ring in self.rings:
                # never more than two at once, or nobody knows where to look
                if ring.sits and sum(r.sits for r in self.rings) > 2 and chance((0.35 if k < 8 else 0.5) - 0.1 * self.lost):
                    ring.goes_off(random.choice((-1, 1)) * random.uniform(18, 26), 0.15)
                    break
            self.choose()
            yield 0.5
            if k % 2 and sum(r.sits for r in self.rings) >= 3:
                self.ringing = max(self.ringing, 0.4 + 0.04 * k)
        self.all_fit()

    def sails(self):
        """The ship comes loose and takes the light along, and he steers it through the hall. Where it goes there are faces, and each time they sing the next note."""
        self.going, self.ringing, self.bar, self.bright.alpha = False, 0, None, 0
        self.ship.picture = "ship_gone"
        self.wonder = self.time + 3
        self.darkness = 0.86
        self.sailor = ship = Actor("glass_ship", X, Y + 74, z=34, scale=0.35, layer="screen", shadow=False)
        self.run(self.follows(Actor(None, X, Y, shines=60), ship))
        self.sing_along()
        self.sound("hull")
        ship.grow(0.7, 0.7)
        yield 0.5
        # his tune has nine notes, and one waits in every dark part of the hall
        self.notes = [Actor("gold_note", x, y, joint="middle", layer="screen", shadow=False, alpha=0.8) for x, y in self.spots]
        self.tip = KeyPlate("left", "Fly", None, ship.x, 346, layer="screen", z=346 - ship.y)
        self.flies, self.flown = True, self.time
        end = self.time + 10
        while self.time < end and len(self.awake) < 9:
            yield
        yield 0.3
        self.flies = False
        self.tip.show()
        for i in range(9):
            self.wakes(i)
            self.run(self.rises(*self.spots[i]))
        ship.grow(0.95, 1)
        yield ship.glide(790, 184, 1.7)
        ship.remove()

    def sing_along(self):
        self.call("Fly the ship to the gold notes", "%d of 9 sing along" % len(self.awake))

    def wakes(self, i):
        """My Bonnie lies over the ocean has nine notes, one for every part of the hall."""
        if i in self.awake:
            return
        x, y = self.spots[i]
        if self.flies:
            self.note("G4 E5 D5 C5 D5 C5 A4 G4 E4".split()[len(self.awake)], 0.7, "ooh", 0.9)
            self.burst("sparks", (x, y), 8)
        self.awake.append(i)
        self.notes[i].remove()
        self.darkness = 0.86 - 0.05 * len(self.awake)
        for one in self.seats[i]:
            one.hop(7, 0.25)
        self.run(self.rises(x, y))
        self.sing_along()

    def rises(self, x, y):
        """A note over somebody who sings along."""
        note = Actor("gold_note", x + random.uniform(-14, 14), y, layer="screen", shadow=False)
        note.glide(note.x + random.uniform(-14, 14), y - 32, 1.4)
        yield random.uniform(0.6, 1)
        while note.alpha > 0:
            note.alpha = max(0, round(note.alpha - 0.05, 2))
            yield
        note.remove()

    def dark_seats(self):
        """Where the closest ones sit that nobody can see yet."""
        ship = self.sailor
        left = [s for i, s in enumerate(self.spots) if i not in self.awake]
        return min(left, key=lambda s: abs(s[0] - ship.x) + abs(s[1] - ship.y + DECK)) if left else (ship.x, ship.y - DECK)

    def steers(self, dt):
        """The arrows or the mouse. When he does nothing it finds the next dark seats by itself, only slower."""
        ship, fast = self.sailor, 290
        x, y = self.held("right") - self.held("left"), self.held("down") - self.held("up")
        mouse = (self.mouse[0], self.mouse[1]) if self.mouse else self.was_at
        if mouse != self.was_at:
            self.was_at, self.moved = mouse, self.time
        if x or y:
            self.flown = self.time
        elif self.mouse and (self.mouse_down or self.time - self.moved < 0.8):
            x, y, self.flown = mouse[0] - ship.x, mouse[1] - ship.y + DECK, self.time
        elif self.time - self.flown > 1.2:
            (x, y), fast = self.dark_seats(), 150
            x, y = x - ship.x, y - ship.y + DECK
        far = math.sqrt(x * x + y * y)
        fast = 0 if not far else fast if far < 2 else min(fast, far * 6)
        for i, way in ((0, x), (1, y)):
            self.wind[i] += ((way / far * fast if far else 0) - self.wind[i]) * min(1, dt * 7)
        ship.x, ship.y = clamp(ship.x + self.wind[0] * dt, 50, 590), clamp(ship.y + self.wind[1] * dt, 168, 346)
        ship.angle = clamp(self.wind[0] * 0.03, -8, 8)
        # the key at the ship says which way the closest note is
        sx, sy = self.dark_seats()
        dx, dy = sx - ship.x, sy - ship.y + DECK
        self.tip.show(("right" if dx > 0 else "left") if abs(dx) > 50 else "down" if dy > 0 else "up", "Fly")
        # down by the audience it hangs over the sails, because their heads would be in front of it
        self.tip.x, self.tip.z = ship.x, 346 - (ship.y - 4 if ship.y < 272 else ship.y - 130)
        for i, note in enumerate(self.notes):
            if i not in self.awake:
                note.scale = round(1.2 + 0.2 * math.sin(self.time * 5 + i), 2)
        for i, (sx, sy) in enumerate(self.spots):
            if abs(sx - ship.x) < 88 and abs(sy - ship.y + DECK) < 42:
                self.wakes(i)

    def follows(self, light, ship):
        """All the light that came out of the window goes along with it."""
        self.halo.scale = 0.8
        while not ship.gone:
            light.x, light.y, light.shines = ship.x, ship.y - DECK, 70 + 90 * ship.scale
            self.halo.x, self.halo.y = ship.x, ship.y - 34 - 70 * ship.scale
            if chance(0.12):
                self.burst("sparks", (ship.x - 40 * sign(self.wind[0]), ship.y - 54), 2)
            yield
        light.remove()
        self.halo.x, self.halo.y, self.halo.scale = X, Y - 1, 1

    def silence(self):
        """After the last note nobody moves."""
        self.sailor, self.hush_now, self.noise = None, True, 0
        for ring in self.rings:
            ring.quiet = 0
        self.sway = 0
        self.darkness = 0.93
        self.tells("Shh. Don't move")
        yield 3.5
        self.hush_now = False
        self.judge.picture = "judge_writes"
        self.sound("pencil")
        yield 0.6
        self.darkness, self.ends = 0, True
        self.ship.picture = "ship_lit"
        for ring in self.rings:
            ring.lights(PANES)
        self.call()
        for n, head in enumerate(self.heads):
            head.picture = "head%d_up" % n
        self.cheer(self.four + self.heads + [self.judge], 3)
        self.sound("crowd")
        for x in (120, 320, 520):
            self.burst("confetti", (x, 120), 12)
        yield 3.2
        self.finish("Second in the state!" if self.score >= self.goals[2] else "That was the fifth voice.", "%d of 40 panes were lit." % self.panes())

    # ---- what he does

    def choose(self):
        """The golden rim goes to the ring that's off the most."""
        off = [r for r in self.rings if not r.sits]
        if off and self.rings[self.pick].sits:
            self.pick = max(off, key=lambda r: abs(r.off())).n

    def hands(self):
        """Whoever hits everything at once lets go of the ring, and for a second nothing turns."""
        if self.time - self.last_key < 0.06:
            if self.time > self.slips:
                self.thor.wiggle()
            self.slips = self.time + 1
        self.last_key = self.time

    def press(self, key):
        if self.hush_now:
            return self.squeaks()
        self.hands()
        if key in ("up", "down"):
            self.pick = (self.pick + (1 if key == "up" else -1)) % 4
        if key in ("left", "right") and self.bar is not None:
            self.taps(1 if key == "right" else -1)

    def click(self, x, y, thing):
        if self.hush_now:
            return self.squeaks()
        self.hands()
        if self.bar is not None:
            return self.taps(1 if x > X else -1)
        # a click on somebody takes their ring, and else it's the loose one that's closest to the mouse
        if thing in self.four:
            self.pick = self.four.index(thing)
            return
        far = math.sqrt((x - X) ** 2 + (y - Y) ** 2)
        loose = [r for r in self.rings if not r.sits]
        ring = min(loose, key=lambda r: abs(far - r.middle)) if loose else None
        on = ring is not None and abs(far - ring.middle) < 12
        if on:
            self.pick = ring.n
        self.grip = [x, y, self.time, None, on]

    def taps(self, way):
        """In the chorus one tap throws it back."""
        ring = self.rings[self.pick]
        if ring.sits and self.time - ring.won > 0.3 and not self.early:
            self.early = True
            self.shows("Too early")
        if ring.sits or self.time < self.slips:
            return
        angle = ring.off()
        if angle * way < 0:
            self.neat, self.wrong = self.neat + 1, False
            ring.fits()
        else:
            # one wrong key only rattles, and a second one right after it pushes the ring further out
            self.neat, ring.astray, ring.why = 0, ASTRAY, "Wrong way first"
            self.sound("deny")
            self.shows("Other way")
            if self.wrong:
                ring.goes_off(clamp(angle + way * 20, -70, 70), 0.1)
                self.good_bars = 0
            self.wrong = not self.wrong

    def squeaks(self):
        """Somebody moved, and everybody heard it."""
        if self.noise < 3:
            self.noise += 1
            self.sound("deny")
            self.heads[4 + self.noise % 2].say("Shh!", 1)

    def update(self, dt):
        way = self.held("right") - self.held("left")
        wheel = None
        if self.grip and self.mouse_down and self.mouse:
            way, wheel = self.hand(way)
        elif self.grip:
            self.grip = None
        if self.time < self.slips:
            way, wheel = 0, None
        for ring in self.rings:
            if wheel is not None and ring.n == self.pick:
                self.drags(ring, wheel, dt)
            else:
                ring.turn(way if ring.n == self.pick and self.going and self.bar is None else 0, dt)
            if self.moth and self.moth.sits_on is ring and not ring.sits and not ring.jump:
                ring.angle += 18 * dt * sign(ring.angle)
            ring.step(dt)
            gold = ring.n == self.pick and not ring.sits
            ring.glass.picture = "ring%d%s" % (ring.n, "_gold" if gold else "")
            ring.who.lit = gold
        self.worth.alpha = round(clamp((self.read + 1.1 - self.time) * 4, 0, 1), 2)
        self.choose()
        if self.flies:
            self.steers(dt)
        self.waits_long(dt)
        self.everybody_lives(dt)
        self.shines(dt)

    def waits_long(self, dt):
        """After a while without a chord the judge writes something down, and a key next to the window helps."""
        before, ring = self.rough, self.rings[self.pick]
        self.rough = 0 if self.everybody() or self.bar is not None or not self.going else self.rough + dt
        if int(self.rough / 6) > int(before / 6):
            self.judge.picture = "judge_writes"
            self.judge.hop(3, 0.2)
            self.sound("pencil")
            random.choice(self.heads[4:6]).say("Ahem.", 1)     # the two whose words don't cover a singer
        turns = self.held("left") or self.held("right") or self.mouse_down
        self.idle = 0 if turns or ring.sits or not self.going else self.idle + dt
        # bright until he can do it, then pale, and bright again when he stands still or taps the wrong one
        taps = self.bar is not None
        bright = self.neat < 4 if taps else self.chord < 6 or self.idle > 2 or self.rough > 5
        for way, key in self.keys.items():
            if not ring.sits and (ring.off() > 0) == (way == "left"):
                key.show(way, "Tap" if taps else "Hold", now=bright)
                key.alpha = max(key.alpha, 0.9)
            else:
                key.show()
        # the note rides on his ring, and when it's nearly there both of them grow
        self.mark.alpha, self.goal.alpha = (0, 0) if ring.sits or not self.going else (1, 0.65)
        turn = math.radians(ring.angle)
        far = min(ring.middle, 90)                      # or the line on top covers half of it
        self.mark.x, self.mark.z = X + far * math.sin(turn), STAGE - 6 - Y + far * math.cos(turn)
        self.goal.z = STAGE - 7 - Y + far
        self.mark.scale = self.goal.scale = 1.6 if abs(ring.angle) < self.pull else 1.3

    def mouth(self, ring):
        """Wide open when it's loud or wrong, small when somebody only holds a note, and shut when it's quiet."""
        if self.time < self.wonder:
            return "up"
        if self.ends:
            return "aah"
        if self.hush_now or not ring.quiet:
            return "hum"
        return "aah" if self.ringing > 0.3 or not ring.sits and math.sin(ring.shakes) > 0 else "ooh"

    def everybody_lives(self, dt):
        """Mouths, wings and everybody who is awake."""
        for ring, (who, x) in zip(self.rings, FOUR):
            ring.who.picture = "%s_%s" % (who, self.mouth(ring))
        # a third of the heads, of the dust and of the flames at a time, or a school laptop has too much to do
        self.turn = (self.turn + 1) % 3
        if self.turn < 2 and chance(0.4):
            self.flames[self.turn].alpha = round(random.uniform(0.25, 0.75), 2)
        for n in range(self.turn, 9, 3):
            mote, k = self.dust[n], (self.time * 0.16 + n * 0.37) % 1
            mote.alpha = round(math.sin(k * 3.14) * self.day, 1)
            if k < 0.03:
                mote.x, mote.y = random.randint(130, 510), random.randint(70, 250)
            mote.x += (n % 3 - 1) * 0.16
            mote.y -= 0.22
        for n in range(self.turn, 10, 3):
            self.heads[n].angle = round(2 * self.sway * math.sin(self.time * 2.5 + n * (0.12 if self.sway > 1 else 1.7))) / 2
        if self.moth:
            lamp = self.moth.place is None
            if lamp:
                # around the lamp, and when nobody moves it sits on it and doesn't move either
                t = self.time * 2.4
                self.moth.place = LAMP if self.hush_now else (LAMP[0] + 30 * math.cos(t), LAMP[1] + 4 + 11 * math.sin(2 * t))
            self.moth.flies(dt)
            if lamp:
                self.moth.place = None
        for i in self.awake:
            for one in self.seats[i]:
                if one.alpha < 1:
                    one.alpha = min(1, one.alpha + 3 * dt)
            if i < 6:
                self.boxes[i].picture = "box%d_%d" % (i, 0 if self.hush_now else int(self.time * (4 if self.ends else 1.6) + i * 0.7) % 3)

    def hand(self, way):
        """The mouse held down on one side of the window turns the ring that way. Whoever takes the ring itself and moves has it in his hand like a wheel."""
        x, y, since, last, on = self.grip
        mx, my = self.mouse[0], self.mouse[1]
        now = math.degrees(math.atan2(my - Y, mx - X))
        if not on or last is None and abs(mx - x) + abs(my - y) < 8:
            return (sign(mx - X) if self.time - since > 0.08 else way), None
        if last is None:
            last, self.moved = math.degrees(math.atan2(y - Y, x - X)), self.time
        self.grip[3] = now
        far = (now - last + 180) % 360 - 180
        if abs(far) > 0.3:
            self.moved = self.time
        elif self.time - self.moved > 0.3:
            # his hand has stopped, so from now on it's only the side that counts
            self.grip[4] = False
        return 0, far

    def drags(self, ring, far, dt):
        """It follows his hand, but it's heavy."""
        if not ring.sits and not ring.jump:
            ring.speed = clamp(far / dt, -260, 260)
            if ring.speed * ring.angle > 0:
                ring.astray += abs(ring.speed) * dt
            ring.angle += ring.speed * dt
            if abs(ring.angle) < 5:
                ring.fits()

    def shines(self, dt):
        """Nearly all the light in the hall comes through the window, and the more of the glass is lit the more of it there is."""
        self.ringing = max(1 if self.ends else 0, self.ringing - dt * 0.7)
        flash = min(1, self.ringing * 1.4)
        closed = self.dark or self.hush_now or self.sailor
        want = 1 if self.ends else 0 if closed else 0.5 + self.panes() * 0.008
        self.day += clamp(want - self.day, -dt * 1.4, dt * 0.9)
        light = min(1, self.day + flash * 0.55)
        self.lit.alpha = round(light, 2)
        self.floor.alpha = round(light * 0.9, 2)
        wave = 0.24 * math.sin(self.time * 1.1)
        self.rays[0].alpha, self.rays[1].alpha = round(light * (0.74 + wave), 2), round(light * (0.74 - wave), 2)
        self.halo.alpha = 0.75 if self.sailor else round(light * 0.55, 2)
        self.gold.alpha = round(clamp(self.gold.alpha + dt * (1.2 if self.ends else -1), 0, 1), 2)
        if self.going or self.ends:
            self.bright.alpha = round(flash, 2)
            self.bright.angle = self.ship.angle = round(3 * flash * math.sin(self.time * 2.6), 1)
        self.shade.alpha = round(self.shade.alpha + clamp((0.76 if closed else 0) - self.shade.alpha, -dt * 1.5, dt / (2.5 if self.hush_now else 0.8)), 2)
        if self.sailor is None and not self.hush_now:
            self.darkness = 0.66 if self.dark else 0
        for shell in self.shells:
            shell.shines = 92 if self.dark else 0
        self.tints(1 if self.ends else round(light * 8) / 8)
        # in the dark sparks fly from the rings that rattle, and the further off the faster
        self.spark += dt
        off = max(self.rings, key=lambda r: abs(r.angle))
        if self.dark and not off.sits and self.spark > 0.6 - min(0.45, abs(off.angle) / 120):
            self.spark = 0
            a = random.random() * 6.283
            self.burst("sparks", (X + (RIM[off.n] - 7) * math.cos(a), Y + (RIM[off.n] - 7) * math.sin(a)), 4)

    def tints(self, light):
        """Everybody close to us stands in the same light as the hall behind them."""
        now = light, len(self.awake), self.hush_now
        if now == self.seen:
            return
        self.seen = now
        self.frame.tint = mix("#6a5f78", WHITE, light)
        for who in self.four:
            who.tint = mix(NIGHT, WHITE, light)
        for i in (6, 7):
            for head in self.seats[i]:
                head.tint = mix(SHADOW, WHITE, 1 if self.ends else 0 if self.hush_now else 0.72 if i in self.awake else light * 0.45)

    def demo(self):
        while True:
            ring = self.rings[self.pick]
            if not ring.sits and not ring.jump:
                yield self.hold("left" if ring.angle > 0 else "right", max(0.05, (abs(ring.angle) - 14) / 125 + 0.12))
            yield 0.35
