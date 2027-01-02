"""What every concert has: the stage, the band, the people watching and the paper with the music on it.

The paper goes by in time with the music, and a note has to be played when it gets to
the orange line. A beat is BEAT pixels long, and GAP is one step up the staff.
"""
import math
import random

from minigame import Actor, Box, Game, Words, clamp, pictures, tune

BEAT = 80
BOTTOM = 269
GAP = 7

# who is in the band, which instruments are theirs, and where they stand
BAND = (
    ("tuba-boy", "tuba bass", 236, 168), ("horn-girl", "horn trombone", 298, 168), ("horn-boy", "horn trumpet", 356, 168),
    ("cymbal-boy", "cymbal ride cymbal-short", 480, 168), ("bass-boy", "bass-drum timpani cannon", 548, 168),
    ("flute-girl", "flute", 264, 192), ("flute-boy", "flute bells", 324, 192),
    ("clarinet-girl", "clarinet", 458, 192), ("clarinet-boy", "clarinet", 512, 192), ("snare-girl", "snare snare-soft", 598, 192),
)
pictures("shadows.png", 160, 30, [who[0] + "-shadow" for who in BAND] + ["director-shadow"], whole=True)
pictures("lamps.png", 15, 22, "lamp-off lamp-on lamp-low", whole=True)
# where the middle of everybody in the front row is
HEADS = (-4.5, 40.5, 94.5, 130.5, 165, 197.5, 235, 273, 310.5, 356.5, 403, 459, 514, 572, 624, 654)
LAMPS = 10
# how much they have to like it for every lamp, when 100 is the most
EACH = 9.5
# how long the bars on the paper can be, in hundredths of a beat
SIZES = (33, 50, 67, 100, 150, 200, 300, 400)
HAPPY = ("Wow!", "I love this song.", "They're so good.", "That's my friend up there!", "This is great.")
UNHAPPY = ("What was that?", "My ears!", "Was that on purpose?")
# this much has to come from him, or it wasn't his concert: seconds of blowing, or how often he hit a drum or moved his arm
TRIED = 5


def staff(step):
    """How far down the screen a step of the staff is. 0 is the bottom line."""
    return BOTTOM - GAP * step


def read(line):
    """A line of music as a list of (beat, how long, note)."""
    return tune(line)[0]


def thor_with(name, many):
    """Cuts up the pictures of Thor with one of the instruments."""
    pictures("thor-%s.png" % name, 128, 112, ["%s-%d" % (name, n) for n in range(many)], whole=True)
    pictures("thor-%s-shade.png" % name, 203, 9, ["%s-%d-shade" % (name, n) for n in range(many)], whole=True)


class Thor(Actor):
    """Thor with his instrument, and his shadow."""

    def __init__(self, name, x, y=196):
        Actor.__init__(self, name + "-0", x, y, layer="screen", shadow=False)
        self.name = name
        self.shade = Actor(name + "-0-shade", x - 37, 1, z=-y - 7, layer="screen", shadow=False)

    def show(self, n):
        """Which of his pictures it is."""
        shot = "%s-%d" % (self.name, n)
        if shot != self.picture:
            self.picture = shot
            self.shade.picture = shot + "-shade"


class Note:
    """One note on the paper, drawn as a bar as long as it lasts."""

    def __init__(self, x, beat, long, step, color, name=None):
        self.x = x
        self.start = beat
        self.end = beat + long
        self.step = step
        self.color = color
        self.name = name
        self.size = min(SIZES, key=lambda size: abs(size - long * 100))
        self.parts = []
        self.word = None
        self.got = 0
        self.off = 0

    def draw(self):
        y = staff(self.step) + 7
        middle = self.x + self.size * BEAT / 200 - 2
        self.parts = [Actor("bar-%d" % self.size, middle, y, layer="floor", tint=self.color, shadow=False)]
        if self.step == -2:
            # a note this low has a short line of its own
            self.parts.append(Box(middle, staff(-2) + 1, self.size * BEAT / 100 + 5, 1, "#432b22", layer="floor"))
        if self.name and self.size > 34:
            self.write(self.name)

    def write(self, text):
        """Puts a word on it."""
        self.word = Words(text, self.parts[0].x, staff(self.step) + 11, size=2, layer="floor")
        self.parts.append(self.word)

    def shine(self):
        """He got it right."""
        if self.parts:
            self.parts[0].picture = "lit-%d" % self.size
            self.parts[0].tint = None

    def say(self, text):
        """A word on it instead of its name, once it's over."""
        if self.word:
            self.word.text = text
            self.word.alpha = 1
        elif self.parts:
            self.write(text)

    def dim(self):
        for part in self.parts:
            part.alpha = 0.4

    def remove(self):
        for part in self.parts:
            part.remove()


class Press:
    """A picture on the paper, and the key he has to press when it gets to the line."""

    def __init__(self, x, beat, key, picture, step, long=0):
        self.x = x
        self.start = beat
        self.end = beat + long
        self.key = key
        self.picture = picture
        self.step = step
        # how many beats to hold it down for
        self.long = long
        self.parts = []

    def draw(self):
        if self.long:
            self.parts.append(Actor("bar-%d" % (self.long * 100), self.x + self.long * BEAT / 2, staff(self.step) + 7, layer="floor", tint="#a8743a", shadow=False))
        self.parts.append(Actor(self.picture, self.x, staff(self.step) + 14, layer="floor", shadow=False))

    def light(self):
        """The bar behind it lights up while he holds it."""
        self.parts[0].picture = "lit-%d" % (self.long * 100)
        self.parts[0].tint = None

    def miss(self):
        """It falls off the paper."""
        for part in self.parts:
            part.alpha = 0.5
            part.glide(part.x - 10, part.y + 90, 0.6)

    def remove(self):
        for part in self.parts:
            part.remove()


class Concert(Game):
    title = "The concert"
    scene = "deck"
    backs = [("paper", 203, 1, True)]
    goals = ("Play in the concert", "Light 6 lamps", "Light all 10")
    school = "Symphonic Band plays at concerts, competitions, parades and games. Anybody from 9th to 12th grade can sign up."
    moves = [("flow", 383, 27, 32, 76), ("glitter", 566, 86, 60, 40), "birds"]
    instruments = ("trombone trumpet tuba horn clarinet flute bass bells timpani sticks snare snare-soft bass-drum "
                   "cymbal cymbal-short cymbal-swell ride cannon applause cheer claps")
    # where on the screen the orange line is
    line = 150
    # who isn't on stage this year, and how far apart the others stand
    without = ()
    spread = 1
    # how loud everybody else is, next to him
    how_loud = 0.42
    # how many beats of the whole concert are his
    whole = 100
    # how far down the screen the people watching are, and what they say when it sounds bad or when he doesn't play
    seats = 346
    unhappy = UNHAPPY
    silent = ("Is anybody up there?",)
    # what helps him the next time, when it wasn't enough lamps
    advice = "The sign over the slide says which key comes next."
    # how much they have to like it for each of the lamps, and how many lamps the first star costs. 0 is just playing
    costs = tuple([EACH * (i + 1) for i in range(LAMPS)])
    need = 0
    song = None
    begun = 0

    def start(self):
        self.players = {}
        self.band = []
        for who, instruments, x, y in BAND:
            if who not in self.without:
                self.come_on(who, instruments.split(), 640 - (640 - x) * self.spread, y)
        self.director = None if "director" in self.without else self.come_on("director", (), 402, 197)
        self.lamps = [Actor("lamp-off", 206 + 44 * i, 210, layer="screen", shadow=False) for i in range(LAMPS)]
        self.crowd = [Actor("head-%d" % i, x, self.seats, layer="screen", shadow=False) for i, x in enumerate(HEADS)]
        Actor("now", self.line, staff(0) + 20, layer="screen", tint="#ff8f2e", shadow=False)
        self.mood = 0
        self.last_mood = 0
        self.tries = self.last_tries = self.gone_by = 0
        self.said = None
        self.lit = self.most = 0
        self.notes = []
        self.others = []
        self.on_paper = []

    def come_on(self, who, instruments, x, y):
        """Somebody comes on stage and stays there."""
        one = Actor(who, x, y, layer="screen", shadow=False)
        Actor(who + "-shadow", x - 45, 1, z=-y - 28, layer="screen", shadow=False)
        for name in instruments:
            self.players.setdefault(name, []).append(one)
        return one

    # ---- how much they like it

    def played(self, part, beats=1):
        """Some of the music is over. part is how much of it he got right, from 0 to 1."""
        self.gone_by += 1
        self.like(beats * (1.5 * part - 0.5) * 120 / self.whole)

    def like(self, much):
        """The lamps in front of the stage light up one by one the more they like it."""
        self.mood = clamp(self.mood + much, 0, 100)
        while self.lit < LAMPS and self.mood >= self.costs[self.lit]:
            lamp = self.lamps[self.lit]
            lamp.pop(1.5)
            self.burst("sparks", (self.camera + lamp.x, 196), 6)
            self.lit += 1
            # up in the sky over it, because the paper goes by and takes the words along over the faces
            self.float("1 lamp" if self.lit == 1 else "%d lamps" % self.lit, (self.camera + lamp.x, 88), "good")
        # a lamp only goes out again when they like it a good bit less
        while self.lit and self.mood < self.costs[self.lit - 1] - 5:
            self.lit -= 1
        self.most = max(self.most, self.lit)
        self.glow()
        if self.need and self.lit >= self.need:
            self.earn(1)
        if self.lit >= 6:
            self.earn(2)
        if self.lit >= LAMPS:
            self.earn(3)

    def glow(self):
        """The lamps that are lit, and the next one glows a little once he's halfway there."""
        for i, lamp in enumerate(self.lamps):
            picture = "lamp-on" if i < self.lit else "lamp-off"
            if i == self.lit:
                low = self.costs[i - 1] if i else 0
                if self.mood > (low + self.costs[i]) / 2:
                    picture = "lamp-low"
            if lamp.picture != picture:
                lamp.picture = picture

    def on_beat(self, beat):
        """Runs on every beat of a song. They clap along on two and four once six lamps are lit."""
        if self.lit >= 6 and beat % 2:
            self.drum("claps", 0.4)
            for one in self.crowd:
                self.after(random.random() * 0.08, one.hop, 7, 0.2)
        if beat % 8 == 5 and beat > 8:
            self.talk()

    def talk(self):
        """Somebody says how the last part sounded, if they aren't in front of any notes."""
        better = self.mood - self.last_mood
        quiet = [one for one in self.crowd[1:14] if self.nothing_near(one)]
        asleep = self.tries - self.last_tries < 0.3
        if asleep and self.gone_by < 3:
            return
        self.gone_by, self.last_tries = 0, self.tries
        if asleep:
            quiet = quiet or self.in_the_way_of_nobody()
        if not quiet:
            return
        self.last_mood = self.mood
        if asleep:
            words = self.silent
        elif self.mood < 5 or better < -5:
            words = self.unhappy
        elif better > 0 or self.lit >= 9:
            words = HAPPY
        else:
            return
        self.said = random.choice([text for text in words if text != self.said])
        random.choice(quiet).say(self.said, 1.8)

    def in_the_way_of_nobody(self):
        """Who can talk while the paper is full. The notes behind the line are over, so nobody needs to see those."""
        return [one for one in self.crowd[1:] if one.x < self.line - 40]

    def nothing_near(self, one):
        """If the paper in front of somebody is empty, and will be for the next few beats."""
        here = (self.camera + one.x - self.across(0)) / BEAT
        return not any(note.end > here - 1 and note.start < here + 5 for note in self.notes + self.others)

    def clap(self, seconds=2.2, stand=False):
        """Everybody claps, and at the end of a great concert they stand up too."""
        self.drum("applause", 0.3 + self.mood / 140)
        if stand:
            self.drum("cheer", 0.9)
        for one in self.crowd:
            self.run(self.jump_about(one, seconds, stand))
        if self.song:
            self.after(0.3, self.talk)
        return seconds

    def jump_about(self, one, seconds, stand):
        yield random.random() * 0.3
        till = self.time + seconds
        if stand:
            yield one.glide(one.x, 324, 0.3)
        while self.time < till:
            one.hop(12 if stand else 6, 0.26)
            yield 0.3 + random.random() * 0.15

    # ---- the songs

    def note(self, note, seconds=0.5, instrument="trumpet", loud=1, wait=0):
        """Plays a note, and whoever has that instrument bounces a little."""
        Game.note(self, note, seconds, instrument, loud, wait)
        for one in self.players.get(instrument, ()):
            self.after(wait, one.hop, 3, 0.14)

    def across(self, beat):
        """How far along the paper a beat of the song is."""
        return self.line + self.begun + beat * BEAT

    def begin(self, parts, speed, count=4):
        """Starts the band, with this many beats counted out loud first."""
        self.begun = self.camera + count * BEAT
        self.song = self.music(parts, speed, self.how_loud)
        self.song.beat = -count
        self.last_beat = -count - 1
        self.bars = [self.across(b) - 6 for b in range(0, int(self.song.length) + 1, 4)]
        self.notes = []
        self.others = []
        self.to_draw = []
        return self.song

    def write(self, notes, others=()):
        """Puts his notes on the paper, and any that aren't his to play. They are drawn when they come close."""
        self.notes = list(notes)
        self.others = list(others)
        self.to_draw = sorted(self.notes + self.others, key=lambda note: note.x)

    def update(self, dt):
        song = self.song
        if not song or song.over:
            return
        self.camera = self.begun + song.beat * BEAT
        beat = math.floor(song.beat)
        if beat > self.last_beat:
            self.last_beat = beat
            if beat < 0:
                self.count(beat)
            else:
                self.on_beat(beat)
        near = self.camera + 690
        while self.bars and self.bars[0] < near:
            # as if it stood far back, so it never goes through a key or a drum
            self.on_paper.append(Actor("barline", self.bars.pop(0), 1, z=-staff(0), layer="floor", shadow=False))
        while self.to_draw and self.to_draw[0].x < near:
            note = self.to_draw.pop(0)
            note.draw()
            self.on_paper.append(note)
        while self.on_paper and self.on_paper[0].x < self.camera - 420:
            self.on_paper.pop(0).remove()

    def tell(self, text, till):
        """Says something at the top until the song gets to this beat."""
        self.call(text)
        yield self.until(lambda: self.song.beat > till)
        self.call()

    def count(self, beat):
        """One, two, three, four, before a song starts."""
        self.drum("sticks", 0.8)
        self.director.hop(5, 0.2)
        self.director.say(str(5 + beat), 0.4)

    def bow(self, title, *lines):
        """The end of the concert, however it went."""
        if self.tries < TRIED:
            yield from self.one_person_claps()
            self.finish("That was quiet.", "The band played the whole concert without you.")
            return
        if self.most < self.need:
            self.clap(2)
            yield 2.5
            self.finish("%s this time." % ("No lamps" if not self.most else "1 lamp" if self.most == 1 else "%d lamps" % self.most),
                        "You need %d for a star. %s" % (self.need, self.advice))
            return
        self.earn(1)
        great = self.lit >= 9
        self.clap(4, great)
        for i in range(12 if great else 4):
            self.after(0.2 + 0.2 * i, self.throw)
        if great:
            for x in (0.2, 0.5, 0.8):
                self.burst("confetti", (self.camera + 640 * x, 70), 30)
        yield 3
        self.finish(title, *lines)

    def one_person_claps(self):
        """He never played, so there are no flowers."""
        for _ in range(4):
            self.crowd[4].hop(6, 0.26)
            self.drum("claps", 0.2)
            yield 0.5
        self.crowd[8].say("Is it over?", 2)
        yield 2

    def throw(self):
        """Somebody throws flowers on the stage."""
        one = random.choice(self.crowd[1:14])
        flowers = Actor("flowers", one.x, 300, layer="screen", shadow=False)
        self.run(self.turn_over(flowers, random.choice((-9, 9))))
        flowers.toss(clamp(one.x + random.uniform(-120, 120), 40, 600), 200 + random.random() * 4, 0.8, 110)

    def turn_over(self, flowers, way):
        for i in range(48):
            flowers.angle += way
            yield
