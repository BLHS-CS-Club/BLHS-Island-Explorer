"""What the trombone and the trumpet have in common.

He moves up and down the paper with the mouse, and holds it down to blow.
"""
from minigame import Actor, clamp, pitch

from concert import BOTTOM, GAP, UNHAPPY, Concert, Note, read, staff

# how far off he can be, in steps of the staff, before it counts against him
CLOSE = 0.5


class Brass(Concert):
    controls = [("mouse up down", "go to the note"), ("click space", "hold down to blow")]
    sign = "right"
    # every note he can play: how high it is on the paper, its color, and the name that is on it
    steps = {}
    instrument = "trumpet"
    # this much of a note is enough, so there's time to breathe
    enough = 0.8
    unhappy = UNHAPPY + ("Is that a goose?",)

    def start(self):
        Concert.start(self)
        self.places = sorted(self.steps)
        self.step = self.goal = self.places[2]
        self.ring = Actor("ring", self.line, staff(self.step) + 10, layer="screen", shadow=False)
        self.sound_of = self.voice(self.instrument)
        self.last_mouse = None
        self.blowing = False
        self.last = None
        self.breath = self.held_for = self.dotted = 0
        self.row = 0
        self.gold = []

    # ---- up and down

    def press(self, key):
        if key in ("up", "down"):
            self.held_for = 0
            self.one_step(1 if key == "up" else -1)

    def one_step(self, way):
        """To the next note up or down."""
        near = min(self.places, key=lambda place: abs(place - self.goal))
        at = self.places.index(near) + way
        self.goal = self.places[clamp(at, 0, len(self.places) - 1)]

    def slide(self, dt):
        # the paper goes by under the mouse, so only up and down says that he moved it
        at = self.mouse[1] if self.mouse else None
        if at != self.last_mouse:
            if at is not None and self.last_mouse is not None:
                self.goal = clamp((BOTTOM - at) / GAP, self.places[0] - 0.4, self.places[-1] + 0.4)
            self.last_mouse = at
        if self.arrows[1]:
            self.held_for += dt
            if self.held_for > 0.3:
                self.held_for -= 0.1
                self.one_step(-self.arrows[1])
        self.step += (self.goal - self.step) * min(1, dt * 22)
        self.ring.y = staff(self.step) + 10

    # ---- blowing

    def pitch_now(self):
        """The note he would play right now."""
        return 60

    def close(self, note):
        """1 when he's on the note, and less and less the further off he is."""
        return clamp(1 - (abs(self.step - note.step) - CLOSE) / 0.6, 0, 1)

    def blow(self, dt):
        self.breath -= dt
        self.blowing = (self.held("space") or self.mouse_down) and self.breath <= 0
        if self.blowing and self.song and not self.song.over:
            self.tries += dt
        self.sound_of.note = self.pitch_now()
        self.sound_of.loud = 1 if self.blowing else 0
        self.ring.scale = 1.15 if self.blowing else 1

    # ---- the notes

    def notes_of(self, line, late=0):
        """A line of music as notes for the paper, this many beats further on."""
        out = []
        for beat, long, note in read(line):
            for step, (name, color, word) in self.steps.items():
                if pitch(name) == note:
                    out.append(Note(self.across(beat + late), beat + late, long, step, color, word))
        return out

    def update(self, dt):
        Concert.update(self, dt)
        self.slide(dt)
        self.blow(dt)
        if not self.song or self.song.over:
            return
        beat = self.song.beat
        while self.notes and beat >= self.notes[0].end:
            self.judge(self.notes.pop(0))
        now = self.notes[0] if self.notes and beat >= self.notes[0].start else None
        if now and now is not self.last:
            # a new note starts, so his tongue stops the last one for a moment
            if self.blowing and self.last:
                self.breath = 0.035
            self.last = now
        if now and self.blowing:
            now.off += (self.step - now.step) * dt
            now.got += dt * self.song.speed / 60 * self.close(now)
        self.dots(now)
        self.catch(beat)

    def dots(self, note):
        """Leaves a line of dots behind, to show what he really played."""
        if not self.blowing or self.time - self.dotted < 0.06:
            return
        self.dotted = self.time
        right = self.gold or note and self.close(note) > 0.6
        dot = Actor("dot", self.camera + self.line - 4, staff(self.step) + 5, layer="floor", shadow=False,
                    scale=0.7, tint=None if right else "#d0563c")
        self.after(1.7, dot.remove)

    def judge(self, note):
        """One of his notes is over."""
        part = min(1, note.got / (note.end - note.start) / self.enough)
        self.played(part, min(2, note.end - note.start))
        if part > 0.7:
            note.shine()
            self.row += 1
            if self.row % 10 == 0:
                self.float("%d in a row!" % self.row, (self.camera + self.line, 112), "good")
            return
        self.row = 0
        note.dim()
        if abs(note.off) > 0.12:
            self.float("Too high" if note.off > 0 else "Too low", (self.camera + self.line, staff(note.step) - 8), "bad")

    # ---- a solo, where nothing is wrong and the gold notes are worth something

    def scatter(self, line, late):
        """Puts gold notes on the paper. They make a tune, but he can leave out any of them."""
        for note in self.notes_of(line, late):
            # from the middle line up, the stem of a note points down
            picture, low = ("gold-down", 21) if note.step > 3 else ("gold-note", 7)
            note.gold = Actor(picture, note.x + 12, staff(note.step) + low, layer="floor", shadow=False)
            self.gold.append(note)
            self.others.append(note)

    def catch(self, beat):
        """He gets the gold notes he blows through."""
        while self.gold and beat > self.gold[0].start + 0.35:
            missed = self.gold.pop(0).gold
            missed.alpha = 0.35
            self.after(1.5, missed.remove)
        if not self.gold:
            return
        note = self.gold[0]
        if self.blowing and beat > note.start - 0.1 and abs(self.step - note.step) < 1.1:
            self.gold.pop(0)
            note.gold.remove()
            self.burst("sparks", (self.camera + self.line, staff(note.step)), 7)
            self.played(1)

    # ---- behind the start sign

    def demo(self):
        """He moves to every note and blows for as long as it lasts."""
        while self.time < 20:
            coming = self.notes[0] if self.notes else None
            step = coming.step if coming else self.places[2]
            if abs(step - self.goal) > 0.4:
                self.tap("up" if step > self.goal else "down")
                yield 0.08
            elif coming is None or self.song.beat >= coming.start - 0.1:
                yield self.hold("space", 0.1)
            else:
                yield 0.05
