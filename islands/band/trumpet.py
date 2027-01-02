"""Your third year. You're in Jazz Band with a trumpet, and there's a solo."""
from minigame import Words, pitch

from brass import Brass
from concert import Note, Thor, read, thor_with
from songs import ALONE, BLUES, BLUES_SOLO, HER_TURN, HERS, LAST_BARS, SOLO_CHORUS

thor_with("trumpet", 3)

# the color of the clarinet's notes, which aren't his to play
HERS_COLOR = "#a3a3a3"
# a note shorter than this many beats is a quick one
QUICK = 0.5


class Trumpet(Brass):
    how = "Play the colored notes. The gray ones are the clarinet's, so you only listen and then play them back. Right notes light up the lamps."
    instrument = "trumpet"
    silent = ("I can't hear the trumpet.", "Psst! You have to blow into it!", "Did the trumpet fall asleep?")
    scene = "deck-dusk"
    # no letters this year, and there are bigger jumps between the notes. music for a
    # trumpet is written one step higher than it sounds, so the first one looks like a C
    steps = {
        -2: ("Bb3", "#2f7f9c", None), 0: ("Db4", "#2f8a72", None), 1: ("Eb4", "#6f8f3a", None), 2: ("F4", "#b98a2c", None),
        4: ("Ab4", "#c0562f", None), 5: ("Bb4", "#a8405a", None), 7: ("Db5", "#8a4a7c", None), 8: ("Eb5", "#5b6fae", None),
    }
    whole = 96
    enough = 0.45
    # a little lower, so nobody's hair is in front of his lowest note
    seats = 356
    helps = True
    goals = ("Light 3 lamps", "Light 6 lamps", "Light all 10")
    first_star = ("Light 2 lamps",)
    need = 3
    # the first lamps are cheap, so he sees early that the notes light them
    costs = (3, 5, 7, 20, 36, 52, 58, 64, 69, 74)
    # he has to be right on a gold note, and there are so many that each of them is only worth half
    gold_reach = 0.6
    gold_worth = 0.5
    # his highest note would be in front of it any lower
    sign_at = 203
    advice = "The sign over the line says which key comes next."

    def start(self):
        Brass.start(self)
        self.thor = Thor("trumpet", self.line)
        self.now_on = self.step
        self.slot = None
        self.hers = []
        self.presses = []
        self.butted_in = self.oopses = 0
        self.listen = Words("", self.line, self.sign_at, size=2, plate=True, layer="screen")

    def pitch_now(self):
        """The nearest note. It only changes on the beat or on the swung half of it, so whatever he makes up swings."""
        near = min(self.places, key=lambda place: abs(place - self.step))
        beat = self.song.beat if self.song else self.time * 2
        slot = (int(beat), beat % 1 > 0.64)
        coming = (self.notes or self.gold or [None])[0]
        written = coming and beat > coming.start - 0.05 and near == coming.step
        if slot != self.slot or written or not self.sound_of.loud:
            self.slot = slot
            self.now_on = near
        return pitch(self.steps[self.now_on][0])

    def close(self, note):
        """There's nothing between two notes on a trumpet, so it's the right one or it isn't."""
        return 1 if self.now_on == note.step else 0

    def press(self, key):
        """One press goes all the way to the next note, so a whole row of them only makes noise."""
        Brass.press(self, key)
        self.presses = [at for at in self.presses if self.time - at < 1.5] + [self.time]
        if len(self.presses) > 7:
            self.presses = []
            self.oops("One press is enough")

    def oops(self, text):
        """Mr. Cain says what was off."""
        self.director.say(text, 1.6)
        if self.song and not self.song.over:
            # the first time costs little, and every time after that a bit more
            self.oopses += 1
            self.like(-3 * self.oopses)

    def played(self, part, beats=1):
        """Until he has his first star a wrong note only costs a little, and the gold ones can't get it for him alone."""
        if self.lit < self.need:
            if part < 1 / 3 or beats == self.gold_worth:
                beats *= 0.3
        Brass.played(self, part, beats)

    def quiet_please(self, dt):
        """He can come in a bit early or stop a bit late, but the clarinet's part isn't his, and the band's isn't either."""
        song = self.song
        empty = song and not song.over and not self.gold and self.notes and self.notes[0].start - song.beat > 2
        if not self.listen.text and not empty:
            self.butted_in = 0
        elif self.blowing:
            before = self.butted_in
            self.butted_in += dt
            if before <= 0.8 < self.butted_in:
                # once every time is enough to tell him
                self.oops("Only listen now" if self.listen.text else "No notes here, let go")

    def update(self, dt):
        Brass.update(self, dt)
        self.quiet_please(dt)
        self.thor.show(0 if self.step < 3 else 1 if self.step < 6 else 2)

    def hint(self):
        """While the clarinet plays there is no key to press, and it says so."""
        song = self.song
        while self.hers and song and song.beat > self.hers[0].end:
            self.hers.pop(0)
        hers = self.hers and (not song or song.beat > self.hers[0].start - 2)
        self.listen.text = "Listen" if hers else ""
        self.listen.alpha = 1 if hers else 0
        if hers:
            self.tip.show()
        else:
            Brass.hint(self)

    def judge(self, note):
        """The quickest notes are over before anybody can fix them, so they're worth something and never cost anything."""
        if note.end - note.start < QUICK and note.got < 0.7 * self.enough * (note.end - note.start):
            note.dim()
        else:
            Brass.judge(self, note)

    def my_notes(self):
        """What he plays, and after a lost round without the quickest notes: the one before is a bit longer."""
        notes = self.notes_of(BLUES.mine)
        if not self.lost_rounds:
            return notes
        out = []
        for note in notes:
            if note.end - note.start >= QUICK:
                out.append(note)
            elif out and note.start - out[-1].end < 0.1:
                last = out.pop()
                out.append(Note(last.x, last.start, note.end - last.start, last.step, last.color))
        return out

    # ---- the concert

    def play(self):
        yield from self.warm_up()
        yield self.banner(BLUES.name, BLUES.by, 2.6)
        # slower after a lost round, so there's more time to get to every note
        song = self.begin(BLUES.band, BLUES.speed * (1 - 0.09 * min(2, self.lost_rounds)))
        hers = [Note(self.across(beat + HER_TURN), beat + HER_TURN, long, self.step_of(note), HERS_COLOR) for beat, long, note in read(HERS)]
        self.write(self.my_notes(), hers)
        self.hers = list(hers)
        self.scatter(BLUES_SOLO, SOLO_CHORUS)
        self.run(self.say_whose_turn())
        yield song
        yield from self.bow("What a solo!")

    def warm_up(self):
        """The clarinet plays one long note and waits until he has played it too, first a higher one and then a lower one."""
        self.begun = self.camera
        for name, first, then in (("Ab4", "Gray is the clarinet. You only listen.", "Your turn! Move up to the note."),
                                  ("Db4", "The clarinet plays a lower one. Listen.", "Your turn! Move down to the note.")):
            note = Note(self.across(0), 0, 4, self.step_of(pitch(name)), HERS_COLOR)
            self.hers = [note]
            note.draw()
            self.call(first)
            yield 0.6
            self.note(name, 1.8, "clarinet", 0.6)
            yield 2.2
            note.remove()
            self.hers = []
            yield from self.find(name + "*4", then)
        self.call()
        self.float("In tune!", (self.camera + self.line, 112), "good")
        yield 0.8

    def step_of(self, note):
        for step, (name, _, _) in self.steps.items():
            if pitch(name) == note:
                return step

    def say_whose_turn(self):
        """The line at the top and Mr. Cain say who plays now, and the band stops in the middle of his solo."""
        song = self.song
        yield from self.tell("The colored notes are yours.", 8)
        yield self.until(lambda: song.beat > HER_TURN - 6)
        for turn in range(6):
            yield from self.tell("Listen to the clarinet." if turn else "The clarinet plays first. You listen.", HER_TURN + 16 * turn + 6)
            self.director.say("Now you!", 1.2)
            yield from self.tell("Your turn! Play the same notes.", HER_TURN + 16 * turn + 14 if turn < 5 else SOLO_CHORUS - 2)
        self.row = 0
        self.banner("Your solo!", None, 1.6)
        song.loud = 0.3
        yield from self.tell("Hold it and catch the gold notes.", SOLO_CHORUS + 20)
        yield self.until(lambda: song.beat > ALONE)
        yield from self.tell("The band stopped, so keep going!", ALONE + 8)
        yield self.until(lambda: song.beat > LAST_BARS)
        self.row = 0
        song.loud = 0.5
