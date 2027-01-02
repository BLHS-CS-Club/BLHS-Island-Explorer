"""Your last year. You're the conductor, and the band only goes on when you move your arms."""
from minigame import KeyPlate, Words, clamp

from concert import Concert, Press, Thor, staff, thor_with
from songs import FATE, ODE_AGAIN, POMP

thor_with("conductor", 5)

# where his arms go on one, two, three and four, and which of his pictures that is
ARMS = ("down", "left", "right", "up")
SHOTS = {"down": 1, "left": 2, "right": 3, "up": 4}
# how many seconds early or late is still right on the beat, and is still half. And how long a key press takes to get here
CLOSE = 0.11
HALF = 0.27
LATE = 0.035
# the band stops this far past a beat and waits for him, and after this many seconds it goes on alone. The very first
# arrows wait longer
WAIT = 0.5
ALONE = 3
FIRST = 12
# after how many good ones in a row he doesn't need the signs
SURE = 8
# how far he has to move the mouse for his arm to move
WAVE = 18


class Conductor(Concert):
    how = "Press each arrow when it gets to the orange line. The better you keep the beat, the more lamps light up."
    goals = ("Light 3 lamps", "Light 6 lamps", "Light all 10")
    first_star = ("Light 2 lamps",)
    need = 3
    # the first lamps are cheap, so he sees early that his arms light them
    costs = (6, 13, 22, 32, 42, 52, 62, 72, 81, 90)
    advice = "Press each arrow right when it's on the orange line."
    silent = ("Who's in charge up there?", "Psst! Move your arms!", "Did the conductor fall asleep?")
    controls = [("arrows", "move your arm"), ("mouse", "click, or wave it where the arrow points")]
    arrows_by = {"down": "click"}
    sign = "right"
    scene = "deck-night"
    line = 320
    without = ("director",)
    spread = 1.35
    whole = 104

    def start(self):
        Concert.start(self)
        self.thor = Thor("conductor", self.line)
        # five people who can hold a note for as long as he wants
        self.long_notes = [self.voice(name) for name in ("trumpet", "clarinet", "horn", "trombone", "tuba")]
        self.speed = self.tempo = 100
        self.last = None
        self.holds = False
        self.waited = 0
        self.alone = False
        # how many he got in a row, and how many he pressed wrong
        self.row = self.wrong = 0
        self.by_mouse = False
        self.close, self.half, self.slower = CLOSE, HALF, 1
        if self.lost_rounds:
            # easier than the last time: one lamp less, slower, and he can be further off
            self.need = 2
            self.close = CLOSE + 0.02 * min(2, self.lost_rounds)
            self.half = HALF + 0.03
            self.slower = 1 - 0.08 * min(2, self.lost_rounds)
        # in front of the line and of the heads
        self.tip = KeyPlate(None, "", None, self.line, 350, layer="screen", z=66)
        # how the last one was, on the empty paper behind the line
        self.word = Words("", self.line - 130, staff(4) + 9, size=2, plate=True, layer="screen", alpha=0)
        self.word_till = 0
        # where the mouse has been in the last moment, and when he last moved it
        self.trail = []
        self.seen = None
        self.moved = 0

    # ---- moving his arms

    def click(self, x, y, thing):
        self.by_mouse = True
        if self.notes:
            self.move_arm(self.notes[0].key)

    def wave(self):
        """With a mouse, his arm goes the way he moves it."""
        if not self.mouse or self.mouse is self.seen:
            return
        self.seen = self.mouse
        x, y = self.mouse[0] - self.camera, self.mouse[1]
        self.trail = [spot for spot in self.trail if spot[0] > self.time - 0.3] + [(self.time, x, y)]
        across = [spot[1] for spot in self.trail]
        down = [spot[2] for spot in self.trail]
        far = {"left": max(across) - x, "right": x - min(across), "up": max(down) - y, "down": y - min(down)}
        way = max(ARMS, key=far.get)
        if far[way] < WAVE:
            return
        self.moved = self.time
        note = self.notes[0] if self.notes and self.song and not self.holds else None
        # nobody moves in a straight line, so nearly that way is enough
        if note and far[note.key] > max(WAVE, far[way] * 0.6) and self.behind(note) > -0.2:
            self.trail = []
            self.by_mouse = True
            self.move_arm(note.key)
        elif not self.holds:
            self.thor.show(SHOTS[way])

    def press(self, key):
        if key in SHOTS:
            self.by_mouse = False
            self.move_arm(key)

    def move_arm(self, key):
        self.thor.show(SHOTS[key])
        if self.song:
            self.tries += 1
        note = self.notes[0] if self.notes else None
        if not note or self.holds:
            return
        off = self.behind(note)
        if off < -self.half:
            self.slip("Too early")
            return
        self.alone = False
        if key != note.key:
            self.thor.wiggle()
            self.slip("Wrong arrow")
            return
        if note.late:
            # the band has stopped for him, so the music doesn't know how late he is
            off = max(off, self.time - note.late)
        self.notes.pop(0)
        good = abs(off) < self.close
        self.follow(note)
        self.played(1 if good else 0.5 if off < self.half else 0.3)
        if good:
            self.burst("sparks", (self.camera + self.line, staff(note.step)), 5)
            self.wrong = max(0, self.wrong - 1)
            self.row += 1
            if self.row <= SURE:
                self.say_how("On time")
            if self.row % 20 == 0:
                self.float("%d in a row!" % self.row, (self.camera + self.line, 112), "good")
        else:
            self.say_how("Too early" if off < 0 else "Too late")
        if note.long:
            self.run(self.hold_on(note))
        else:
            note.remove()

    def slip(self, text):
        """One wrong press costs little, and a lot of them in a row cost more."""
        self.say_how(text)
        self.row = 0
        self.wrong += 1
        if self.song.beat > 0:
            self.like((-0.4 if self.by_mouse else -0.2) * min(5, self.wrong))

    def say_how(self, text):
        self.word.text = text
        self.word_till = self.time + 0.8

    def played(self, part, beats=1):
        """A missed one costs less than a wrong note, because the next one is there so fast."""
        self.gone_by += 1
        if part or self.song.beat > 0.6:
            self.like(beats * (1.25 * part - 0.25) * 120 / self.whole)

    def behind(self, note):
        """How many seconds ago he should have pressed it."""
        return (self.song.beat - note.start) * 60 / self.tempo - LATE

    def follow(self, note):
        """The band takes its speed from how long he took since the last beat."""
        if self.last and note.start - self.last[1] == 1 and self.waited == 0:
            his = 60 / max(0.1, self.time - self.last[0])
            self.tempo += (clamp(his, self.speed * 0.8, self.speed * 1.15) - self.tempo) * 0.35
        self.last = (self.time, note.start)
        if self.waited:
            self.call()
        self.waited = 0
        # over the next beat they catch up with him, or let him catch up
        ahead = self.song.beat - note.start - LATE * self.tempo / 60
        self.song.speed = self.tempo * clamp(1 - ahead * 0.8, 0.6, 1.2)

    def update(self, dt):
        Concert.update(self, dt)
        self.wave()
        self.word.alpha = clamp((self.word_till - self.time) * 4, 0, 1)
        if not self.song:
            return
        self.hint()
        if self.song.over or self.holds or not self.notes:
            return
        note = self.notes[0]
        past = self.song.beat - note.start
        if past > 0 and not note.late:
            note.late = self.time
        if self.alone:
            if past > 0.45:
                self.miss(note)
        elif past > 0.2:
            # nobody plays the next note until he moves
            self.song.speed = self.tempo * clamp((WAIT - past) / (WAIT - 0.2), 0.001, 1)
            if past > WAIT - 0.1:
                if self.waited == 0:
                    self.row = 0
                    self.call("The band waits. %s." % self.what_to_do(note))
                self.waited += dt
                if self.waited > (ALONE if note.start >= 0 else FIRST):
                    self.run(self.without_him())
                    self.miss(note)

    def what_to_do(self, note):
        return ("Hold the mouse" if note.long else "Click now") if self.by_mouse else "%s %s" % ("Hold" if note.long else "Press", note.key)

    def without_him(self):
        """He didn't move for so long that the band goes on, until he's back."""
        self.alone = True
        self.waited = 0
        self.song.speed = self.speed
        self.call("They went on. %s the next arrow." % ("Click on" if self.by_mouse else "Press"))
        till = self.time + 6
        yield self.until(lambda: not self.alone or self.time > till or self.song.over)
        self.call()

    def hint(self):
        """The next arrow gets bigger when it's time. Under it is what to do with it, until he got a few in a row."""
        if self.holds:
            return
        note = self.notes[0] if self.notes and self.notes[0].parts and not self.song.over else None
        if not note:
            self.tip.show()
            return
        off = self.behind(note)
        note.parts[-1].scale = 1 + 0.3 * clamp(1 - abs(off) / 0.3, 0, 1) if not self.waited else 1.3
        if off < -2.2 or self.row >= SURE and not note.long:
            self.tip.show()
            return
        self.tip.x = clamp(note.x - self.camera, self.line, 560)
        self.tip.show("click" if self.by_mouse else note.key, "Hold" if note.long else "" if self.by_mouse else "Press", now=off > -0.25)

    def miss(self, note):
        self.notes.remove(note)
        note.miss()
        self.say_how("Missed")
        self.row = 0
        self.last = None
        self.played(0)

    def nothing_near(self, one):
        """The paper is always full in front of everybody else."""
        return one.x < 110

    def in_the_way_of_nobody(self):
        return [one for one in self.crowd[1:] if one.x < 110]

    def hold_on(self, note):
        """The band stays on this one until he lets go, or until he waves the mouse again."""
        song = self.song
        self.holds = True
        note.light()
        if song.beat > 0:
            self.call("Hold it. They play until you let go.")
        self.chord(note.chord, 0.32)
        begun = self.time
        waved = begun - self.moved < 0.05
        yield self.until(lambda: song.beat > note.start + 1)
        song.speed = 0.01
        while (self.held(note.key) or self.mouse_down or (waved and self.moved < begun + 0.6)) and self.time - begun < 6:
            self.note(note.chord[-1], 0.4, "timpani", 0.35)
            yield 0.11
        self.chord(note.chord, 0)
        self.call()
        note.remove()
        self.last = None
        self.holds = False
        self.thor.show(0)
        song.speed = self.tempo
        if not self.notes:
            song.stop()

    def chord(self, notes, loud):
        for voice, note in zip(self.long_notes, notes):
            voice.note = note
            voice.loud = loud

    # ---- the concert

    def count(self, beat):
        """Nobody counts out loud, because he shows them the first four beats."""

    def play(self):
        yield from self.four_notes()
        for piece in (ODE_AGAIN, POMP):
            yield self.banner(piece.name, piece.by, 2.2)
            self.speed = self.tempo = piece.speed * self.slower
            self.last = None
            song = self.begin(piece.band, self.speed, 7)
            self.write(self.arrows_for(piece))
            if piece is ODE_AGAIN:
                self.run(self.tell("Click when an arrow is on the line." if self.by_mouse else "Press each arrow on the orange line.", -3.7))
            yield song
            if piece is ODE_AGAIN:
                yield self.clap()
        yield from self.bow("That was your concert!")

    def arrows_for(self, piece):
        """An arrow for every beat, and one bar of them before anybody plays."""
        out = []
        beat = -4
        while beat < piece.length:
            key = ARMS[beat % 4]
            chord = piece.holds.get(beat)
            long = 0
            if chord:
                long = 2 if beat + 2 < piece.length - 2 else 4
            note = Press(self.across(beat), beat, key, "key-" + key, 4, long)
            note.chord = chord
            # when it was time for it
            note.late = None
            out.append(note)
            beat += long or 1
        return out

    def four_notes(self):
        """Beethoven's Fifth starts with four notes, and he says how long the last one is."""
        self.begun = self.camera
        for again, (short, long) in enumerate(FATE):
            self.call("Do that one more time." if again else "Hold the down arrow or the mouse.")
            self.tip.show("down", "Hold")
            key = Press(self.across(0), 0, "down", "key-down", 4, 4)
            key.draw()
            yield self.until(self.pressing, 9)
            if self.pressing():
                self.call("Let go when you want them to stop.")
            self.tip.show()
            key.light()
            self.thor.show(1)
            for i in range(3):
                for instrument, note in zip(("trumpet", "clarinet", "horn", "trombone", "tuba"), short):
                    self.note(note, 0.13, instrument, 0.7, i * 0.15)
            yield 0.45
            self.chord(long, 0.45)
            begun = self.time
            yield 0.7
            yield self.until(lambda: not self.pressing() or self.time - begun > 5)
            self.chord(long, 0)
            key.remove()
            self.thor.show(0)
            yield 0.5
        self.call()
        yield self.clap(1.8)

    def pressing(self):
        return self.held("down") or self.mouse_down

    def demo(self):
        """He moves his arms on every beat, and holds the long ones."""
        while self.time < 20:
            if not self.song:
                yield 0.3
                yield self.hold("down", 1.2)
                yield 0.4
            elif self.notes and self.behind(self.notes[0]) > -0.02:
                if self.notes[0].long:
                    yield self.hold(self.notes[0].key, 2)
                else:
                    self.tap(self.notes[0].key)
            yield
