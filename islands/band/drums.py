"""Your second year. You're in Percussion, and the whole band listens to your drums."""
from minigame import Actor, KeyPlate, Words, clamp

from concert import Concert, Press, Thor, read, staff, thor_with
from songs import CANCAN, KING, TELL

thor_with("drums", 5)

# the key of every drum, how high it is on the paper, and the two pictures of Thor hitting it
DRUMS = {
    "right": ("cymbal", 7.5, 3, 4),
    "left": ("snare", 4, 1, 2),
    "down": ("bass-drum", 0.5, 0, 0),
}
TOKENS = {"cymbal": "note-cymbal", "snare": "note-snare", "bass-drum": "note-bass"}
LOUD = {"cymbal": 0.9, "snare": 0.7, "bass-drum": 0.75}
# how many seconds early or late is right on the beat, is still good, and counts half. And how long a key press takes to get here
ON_TIME = 0.07
CLOSE = 0.13
HALF = 0.27
LATE = 0.06
# a click never hits the wrong drum, so it has to be this much closer
EASIER = 0.03
# how fast the songs are, next to how fast a real band plays them
TEMPO = 0.88
# the drums he tries first, one after the other, and what the line on top says
FIRST = (("left", "Snare", "Hit the snare when it's on the line."), ("down", "Bass", "Now the bass drum."), ("right", "Cymbal", "And the cymbal."))
# the beats of the last song where he can hit everything
ROLL = (85, 93)
# the beat of the first song where the snare starts, after how many good ones in a row he doesn't need the signs, and how
# many pixels a second the drums go that he tries first
ALONE = 16
SURE = 8
SLOW = 130


class Drums(Concert):
    how = "When a drum gets to the orange line, press its arrow or click. The more you hit on time, the more lamps light up."
    goals = ("Light 3 lamps", "Light 6 lamps", "Light all 10")
    first_star = ("Light 2 lamps",)
    need = 3
    # the first lamps are cheap, so he sees early that the drums light them
    costs = (5, 9, 13, 25, 39, 53, 62, 68, 72, 75)
    advice = "Press the arrow right when the drum is on the orange line."
    silent = ("I can't hear any drums.", "Psst! You have to hit them!", "Did the drums fall asleep?")
    controls = [("right", "cymbal"), ("left", "snare"), ("down", "bass drum"), ("click", "hits the next one")]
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
            self.keys[key].alpha = 0.45
        self.tried = []
        self.hits = 0
        # how many he got in a row, and how many he didn't
        self.row = self.missed = self.wrong = 0
        self.free = False
        self.by_mouse = False
        self.half = HALF
        self.tempo = TEMPO
        if self.lost_rounds:
            # easier than the last time: one lamp less, slower, and only one drum at once
            self.need = 2
            self.half = HALF + 0.03 * min(3, self.lost_rounds)
            self.tempo = TEMPO - 0.04 * min(2, self.lost_rounds)
        self.tip = KeyPlate(None, "", None, 0, 58, layer="air")
        # how the last hit was, on the empty paper behind the keys
        self.word = Words("", 54, 0, size=2, plate=True, layer="screen", alpha=0)
        self.word_till = 0

    # ---- hitting a drum

    def press(self, key):
        if key in DRUMS:
            self.by_mouse = False
            self.strike(key)

    def strike(self, key):
        drum, step, first, then = DRUMS[key]
        self.keys[key].pop(1.2)
        self.hits += 1
        if self.song:
            self.tries += 1
        self.thor.show(first)
        self.after(0.07, self.swing, self.hits, then)
        self.after(0.2, self.swing, self.hits, 0)
        note = self.due(key)
        if note and not self.song and self.behind(note) < -CLOSE:
            # there's no hurry while he tries them, so it goes on to the line
            self.drum(drum, LOUD[drum])
            self.say_how("Too early", step)
            return
        if note:
            # a bit early still sounds right on the beat
            self.drum(drum, LOUD[drum], clamp(-LATE - self.behind(note), 0, 0.06))
            self.right(note)
            return
        self.drum(drum, LOUD[drum])
        if self.free:
            self.like(0.25)
            self.burst("sparks", (self.camera + self.line, staff(step)), 4)
            return
        coming = [one for one in self.notes[:4] if -0.7 < self.behind(one)]
        if coming and self.by_mouse:
            self.say_how("Too late" if self.behind(coming[0]) > 0 else "Too early", coming[0].step)
        elif any(one.key == key for one in coming):
            self.say_how("Too early", step)
        elif coming:
            self.say_how("Wrong drum", step)
        if self.song and self.song.beat > 0:
            # one wrong hit costs little, and a lot of them in a row cost more
            self.row = 0
            self.wrong += 1
            self.like((-0.35 if self.by_mouse else -0.15) * min(5, self.wrong))

    def click(self, x, y, thing):
        """A click hits what's at the line, even two drums at once. With nothing there it's the drum he's closest to."""
        self.by_mouse = True
        here = sorted(self.notes[:4], key=lambda note: abs(self.behind(note)))
        if here and abs(self.behind(here[0])) < self.half - EASIER:
            keys = [note.key for note in here if note.start == here[0].start]
        else:
            keys = [min(DRUMS, key=lambda key: abs(staff(DRUMS[key][1]) - y))]
        for key in keys:
            self.strike(key)

    def swing(self, hit, shot):
        """The next picture of the swing, if he hasn't hit something else since."""
        if hit == self.hits:
            self.thor.show(shot)

    def behind(self, note):
        """How many seconds ago he should have hit it."""
        if not self.song:
            return (self.across(0) - note.x) / SLOW
        return (self.song.beat - note.start) * 60 / self.song.speed - LATE

    def due(self, key):
        """The one of those that's closest to the line, if it's close enough."""
        near = [note for note in self.notes[:5] if note.key == key and abs(self.behind(note)) < self.half]
        return min(near, key=lambda note: abs(self.behind(note))) if near else None

    def right(self, note):
        self.notes.remove(note)
        note.remove()
        off = self.behind(note)
        good = abs(off) < CLOSE
        self.missed = 0
        if good:
            self.wrong = max(0, self.wrong - 1)
            self.burst("sparks", (self.camera + self.line, staff(note.step)), 5)
            if self.row < SURE:
                self.say_how("On time", note.step)
        else:
            self.say_how("Too early" if off < 0 else "Too late", note.step)
        if not self.song:
            self.tried.append(note.key)
            return
        self.played(1 if abs(off) < ON_TIME else 0.8 if good else 0.25 if self.by_mouse else 0.5, note.worth)
        if not good:
            return
        self.row += 1
        if self.row % 25 == 0:
            self.float("%d in a row!" % self.row, (self.camera + self.line, 112), "good")

    def update(self, dt):
        Concert.update(self, dt)
        self.word.alpha = clamp((self.word_till - self.time) * 4, 0, 1)
        self.hint()
        if not self.song or self.song.over:
            return
        while self.notes and self.behind(self.notes[0]) > self.half:
            note = self.notes.pop(0)
            note.miss()
            self.row = 0
            self.missed += 1
            self.played(0, note.worth)
            self.say_how("Missed", note.step)
            if self.missed % 5 == 0:
                self.run(self.tell("Click when a drum is on the line." if self.by_mouse else "Press its arrow when it's on the line.", self.song.beat + 6))

    def played(self, part, beats=1):
        """A missed drum costs less than a wrong note, because the next one is there so fast."""
        self.gone_by += 1
        self.like(beats * (1.25 * part - 0.25) * 120 / self.whole)

    def say_how(self, text, step):
        """Early, late or on time, next to the key it's about."""
        self.word.text = text
        self.word.y = staff(step) + 9
        self.word_till = self.time + 0.8

    def hint(self):
        """The key of the next drum goes along with it, until he got a few in a row."""
        then = [note for note in self.notes[:4] if note.parts and self.behind(note) < 0.12]
        if not then or self.row >= SURE or self.behind(then[0]) < -2.2:
            self.tip.show()
            return
        key, word = "click" if self.by_mouse else then[0].key, "" if self.song else self.called
        who = self.tip.who = then[0].parts[-1]
        # it stays on the right of the line, or the keys would cover it, and the one of the cymbal hangs under it
        half = (27 if self.by_mouse else 18) + 4.3 * len(word)
        right = clamp(self.camera + self.line + 4 + half - who.x, 0, half + 13)
        self.tip.aside = right, 52 if then[0].key == "right" else 8
        self.tip.show(key, word, now=self.behind(then[0]) > -0.25)

    def nothing_near(self, one):
        """Nobody ever talks in front of the keys."""
        return not 50 < one.x < 210 and Concert.nothing_near(self, one)

    def in_the_way_of_nobody(self):
        """The one with the tuba sits behind him, and has the best view of it."""
        return self.players["tuba"]

    # ---- the concert

    def play(self):
        yield from self.try_them()
        for piece in (CANCAN, TELL, KING):
            yield self.banner(piece.name, piece.by, 2.2)
            song = self.begin(piece.band, piece.speed * self.tempo)
            self.write(self.drum_part(piece))
            if piece is CANCAN:
                self.run(self.one_by_one())
            if piece is KING:
                self.run(self.faster(song))
            yield song
            if piece is not KING:
                yield self.clap()
        yield from self.bow("That was loud!")

    def try_them(self):
        """Every drum comes to the line once and waits there for him. After a while the concert starts anyway."""
        self.begun = self.camera
        for key, name, text in FIRST:
            drum, step, _, _ = DRUMS[key]
            self.keys[key].alpha = 1
            self.called = name
            self.call(text)
            note = Press(self.across(0) + 200, 0, key, TOKENS[drum], step)
            note.draw()
            self.notes = [note]
            since = self.time
            while self.notes and self.time - since < 14:
                note.x = max(self.across(0), note.x - SLOW * self.dt)
                note.parts[0].x = note.x
                yield
            if self.notes:
                self.notes = []
                note.miss()
            yield 0.6
        self.call()
        yield 0.3

    def one_by_one(self):
        """The first song starts with the bass drum only."""
        yield from self.tell("Hit every drum when it's on the line.", 8)
        yield self.until(lambda: self.song.beat > ALONE - 4)
        yield from self.tell("Now the snare comes too.", ALONE + 3)

    def drum_part(self, piece):
        """His part of a song, as drums for the paper. The first song is the easiest, and after a lost round all of them are."""
        out = []
        easy = piece is CANCAN or self.lost_rounds
        crashes = [beat for beat, _, _ in read(piece.mine.get("cymbal", ""))]
        for key, (drum, step, _, _) in DRUMS.items():
            for beat, _, _ in read(piece.mine.get(drum, "")):
                if easy and (beat % 1 or drum != "cymbal" and beat in crashes) or piece is CANCAN and drum == "snare" and beat < ALONE:
                    continue
                out.append(Press(self.across(beat), beat, key, TOKENS[drum], step))
        quick = [note.start for note in out if note.key == "left"]
        for note in out:
            # two quick ones count as much as one
            note.worth = 0.5 if note.key == "left" and (note.start - 0.5 in quick or note.start + 0.5 in quick) else 1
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
        self.run(self.tell("Hit any drum as fast as you can!", last))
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
        while self.time < 20:
            for note in self.notes[:3]:
                if self.behind(note) > -0.02:
                    self.tap(note.key)
            yield
