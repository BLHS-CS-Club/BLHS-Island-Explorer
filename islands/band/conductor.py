"""Your last year. You're the conductor, and the band only goes on when you move your arms."""
from minigame import clamp

from concert import Concert, Press, Thor, staff, thor_with
from songs import FATE, ODE_AGAIN, POMP

thor_with("conductor", 5)

# where his arms go on one, two, three and four, and which of his pictures that is
ARMS = ("down", "left", "right", "up")
SHOTS = {"down": 1, "left": 2, "right": 3, "up": 4}
# how many seconds early or late is still right on the beat, and how long a key press takes to get here
CLOSE = 0.11
LATE = 0.035
# the band stops this far past a beat and waits for him, and after this many seconds it goes on alone
WAIT = 0.5
ALONE = 3
# how far he has to move the mouse for his arm to move
WAVE = 18


class Conductor(Concert):
    how = "When an arrow gets to the orange line, move your arm that way. The better you keep the beat, the more lamps light up."
    silent = ("Who's in charge up there?", "Psst! Move your arms!", "Did the conductor fall asleep?")
    controls = [("arrows", "move your arm"), ("mouse", "or wave it the same way")]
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
        self.row = 0
        # where the mouse has been in the last moment, and when he last moved it
        self.trail = []
        self.seen = None
        self.moved = 0

    # ---- moving his arms

    def click(self, x, y, thing):
        if self.notes:
            self.press(self.notes[0].key)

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
        if note and far[note.key] > max(WAVE, far[way] * 0.6) and self.behind(note) > -0.25:
            self.trail = []
            self.press(note.key)
        elif not self.holds:
            self.thor.show(SHOTS[way])

    def press(self, key):
        if key not in SHOTS:
            return
        self.thor.show(SHOTS[key])
        if self.song:
            self.tries += 1
        note = self.notes[0] if self.notes else None
        if not note or self.holds or self.behind(note) < -0.35:
            return
        self.alone = False
        if key != note.key:
            self.thor.wiggle()
            self.row = 0
            self.like(-1)
            return
        self.notes.pop(0)
        good = abs(self.behind(note)) < CLOSE
        self.follow(note)
        self.played(1 if good else 0.6)
        if good:
            self.burst("sparks", (self.camera + self.line, staff(note.step)), 5)
        self.row += 1
        if self.row % 20 == 0:
            self.float("%d in a row!" % self.row, (self.camera + self.line, 112), "good")
        if note.long:
            self.run(self.hold_on(note))
        else:
            note.remove()

    def behind(self, note):
        """How many seconds ago he should have pressed it."""
        return (self.song.beat - note.start) * 60 / self.tempo - LATE

    def follow(self, note):
        """The band takes its speed from how long he took since the last beat."""
        if self.last and note.start - self.last[1] == 1 and self.waited == 0:
            his = 60 / max(0.1, self.time - self.last[0])
            self.tempo += (clamp(his, self.speed * 0.75, self.speed * 1.35) - self.tempo) * 0.35
        self.last = (self.time, note.start)
        if self.waited:
            self.call()
        self.waited = 0
        # over the next beat they catch up with him, or let him catch up
        ahead = self.song.beat - note.start - LATE * self.tempo / 60
        self.song.speed = self.tempo * clamp(1 - ahead * 0.8, 0.6, 1.4)

    def update(self, dt):
        Concert.update(self, dt)
        self.wave()
        if not self.song or self.song.over or self.holds or not self.notes:
            return
        note = self.notes[0]
        past = self.song.beat - note.start
        if self.alone:
            if past > 0.3:
                self.miss(note)
        elif past > 0.2:
            # nobody plays the next note until he moves
            self.song.speed = self.tempo * clamp((WAIT - past) / (WAIT - 0.2), 0.001, 1)
            if past > WAIT - 0.05:
                if self.waited == 0:
                    self.call("The band is waiting. Move your arm %s." % note.key)
                self.waited += dt
                if self.waited > ALONE:
                    self.run(self.tell("They started without you.", self.song.beat + 4))
                    self.alone = True
                    self.waited = 0
                    self.miss(note)
                    self.song.speed = self.speed

    def miss(self, note):
        self.notes.remove(note)
        note.miss()
        self.row = 0
        self.last = None
        self.played(0)

    def hold_on(self, note):
        """The band stays on this one until he lets go, or until he waves the mouse again."""
        song = self.song
        self.holds = True
        self.chord(note.chord, 0.32)
        begun = self.time
        waved = begun - self.moved < 0.05
        yield self.until(lambda: song.beat > note.start + 1)
        song.speed = 0.01
        while (self.held(note.key) or self.mouse_down or (waved and self.moved < begun + 0.6)) and self.time - begun < 6:
            self.note(note.chord[-1], 0.4, "timpani", 0.35)
            yield 0.11
        self.chord(note.chord, 0)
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
            self.speed = self.tempo = piece.speed
            self.last = None
            song = self.begin(piece.band, piece.speed, 7)
            self.write(self.arrows_for(piece))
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
            out.append(note)
            beat += long or 1
        return out

    def four_notes(self):
        """Beethoven's Fifth starts with four notes, and he says how long the last one is."""
        self.call("Hold the down arrow or the mouse button. The band plays until you let go.")
        self.begun = self.camera
        for short, long in FATE:
            key = Press(self.across(0), 0, "down", "key-down", 4, 4)
            key.draw()
            yield self.until(self.pressing, 9)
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
