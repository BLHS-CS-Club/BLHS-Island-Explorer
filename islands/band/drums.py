"""Your second year. You're in Percussion, and the whole band listens to your drums."""
from minigame import Actor, clamp

from concert import Concert, Press, Thor, read, staff, thor_with
from songs import CANCAN, KING, TELL

thor_with("drums", 5)

# the key of every drum, how high it is on the paper, and the two pictures of Thor hitting it
DRUMS = {
    "right": ("cymbal", 7, 3, 4),
    "left": ("snare", 3.5, 1, 2),
    "down": ("bass-drum", 0, 0, 0),
}
TOKENS = {"cymbal": "note-cymbal", "snare": "note-snare", "bass-drum": "note-bass"}
LOUD = {"cymbal": 0.9, "snare": 0.7, "bass-drum": 0.75}
# how many seconds early or late still counts, and how long a key press takes to get here
CLOSE = 0.12
LATE = 0.035
# the beats of the last song where he can hit everything
ROLL = (85, 93)


class Drums(Concert):
    how = "When a drum gets to the orange line, press its arrow or click. The more you hit on time, the more lamps light up."
    silent = ("I can't hear any drums.", "Psst! You have to hit them!", "Did the drums fall asleep?")
    controls = [("left", "snare"), ("down", "bass drum"), ("right", "cymbal"), ("click", "hits the next one")]
    sign = "right"
    without = ("snare-girl", "bass-boy", "cymbal-boy")
    whole = 250
    how_loud = 0.6

    def start(self):
        Concert.start(self)
        self.thor = Thor("drums", self.line - 14)
        self.keys = {}
        for key, (drum, step, _, _) in DRUMS.items():
            self.keys[key] = Actor("key-" + key, self.line - 28, staff(step) + 16, layer="screen", shadow=False, clicks=True)
        self.tried = []
        self.hits = 0
        self.row = 0
        self.free = True

    # ---- hitting a drum

    def press(self, key):
        if key not in DRUMS:
            return
        self.tried.append(key)
        drum, step, first, then = DRUMS[key]
        self.keys[key].pop(1.2)
        self.hits += 1
        if self.song:
            self.tries += 1
        self.thor.show(first)
        self.after(0.07, self.swing, self.hits, then)
        self.after(0.2, self.swing, self.hits, 0)
        note = self.due(key)
        if note:
            # a bit early still sounds right on the beat
            self.drum(drum, LOUD[drum], clamp(-LATE - self.behind(note), 0, 0.06))
            self.right(note)
            return
        self.drum(drum, LOUD[drum])
        if self.free:
            self.like(0.25 if self.song else 0)
            self.burst("sparks", (self.camera + self.line, staff(step)), 4)
        elif self.song and self.song.beat > 0:
            self.row = 0
            self.like(-0.5)

    def click(self, x, y, thing):
        """A click hits what's at the line, even two drums at once. With nothing there it's the drum he's closest to."""
        here = sorted(self.notes[:4], key=lambda note: abs(self.behind(note)))
        if here and abs(self.behind(here[0])) < CLOSE:
            keys = [note.key for note in here if note.start == here[0].start]
        else:
            keys = [min(DRUMS, key=lambda key: abs(staff(DRUMS[key][1]) - y))]
        for key in keys:
            self.press(key)

    def swing(self, hit, shot):
        """The next picture of the swing, if he hasn't hit something else since."""
        if hit == self.hits:
            self.thor.show(shot)

    def behind(self, note):
        """How many seconds ago he should have hit it."""
        return (self.song.beat - note.start) * 60 / self.song.speed - LATE

    def due(self, key):
        """The next one of those on the paper, if it's close enough to the line."""
        for note in self.notes:
            if note.key == key:
                return note if abs(self.behind(note)) < CLOSE else None

    def right(self, note):
        self.notes.remove(note)
        note.remove()
        good = abs(self.behind(note)) < 0.07
        self.played(1 if good else 0.7)
        if good:
            self.burst("sparks", (self.camera + self.line, staff(note.step)), 5)
        self.row += 1
        if self.row % 25 == 0:
            self.float("%d in a row!" % self.row, (self.camera + self.line, 112), "good")

    def update(self, dt):
        Concert.update(self, dt)
        if not self.song or self.song.over:
            return
        while self.notes and self.behind(self.notes[0]) > CLOSE:
            note = self.notes.pop(0)
            note.miss()
            self.row = 0
            self.played(0)

    # ---- the concert

    def play(self):
        self.call("Try all three first. Press their arrows or click them.")
        yield self.until(lambda: all(key in self.tried for key in DRUMS))
        yield 0.5
        self.call()
        self.free = False
        for piece in (CANCAN, TELL, KING):
            yield self.banner(piece.name, piece.by, 2.2)
            song = self.begin(piece.band, piece.speed)
            self.write(self.drum_part(piece.mine))
            if piece is KING:
                self.run(self.faster(song))
            yield song
            if piece is not KING:
                yield self.clap()
        yield from self.bow("That was loud!")

    def drum_part(self, parts):
        """His part of a song, as drums for the paper."""
        out = []
        for key, (drum, step, _, _) in DRUMS.items():
            for beat, _, _ in read(parts.get(drum, "")):
                out.append(Press(self.across(beat), beat, key, TOKENS[drum], step))
        return sorted(out, key=lambda note: note.start)

    def faster(self, song):
        """The Mountain King starts slowly and gets twice as fast, and it ends with a drum roll."""
        slow = song.speed
        first, last = ROLL
        while song.beat < first:
            song.speed = slow * 2 ** clamp(song.beat / 72, 0, 1)
            yield
        song.speed = 150
        self.free = True
        self.run(self.tell("Hit everything!", last))
        # it gets louder and louder until the last note
        for i in range(52):
            self.drum("snare-soft", 0.15 + i * 0.01, i * 0.06)
            if i % 2:
                self.note("F#2", 0.2, "timpani", 0.2 + i * 0.012, i * 0.06)
        self.drum("cymbal-swell", 0.9, 2.1)
        for one in self.crowd:
            self.run(self.jump_about(one, 2.7, False))
        before = self.hits
        yield self.until(lambda: song.beat > last - 0.1)
        self.free = False
        many = self.hits - before
        if many:
            self.float("1 hit!" if many == 1 else "%d hits!" % many, (self.camera + self.line, 112), "good")
        yield self.until(lambda: song.beat > last)
        self.drum("cannon", 0.9)
        self.shake(5, 0.4)
        for x in (0.15, 0.85):
            self.burst("confetti", (self.camera + 640 * x, 120), 24)

    def demo(self):
        """He hits everything right on time."""
        for key in DRUMS:
            yield 0.35
            yield self.tap(key)
        while self.time < 20:
            for note in self.notes[:3]:
                if self.song and self.behind(note) > -0.02:
                    self.tap(note.key)
            yield
