"""Your first year. You play the trombone, and the slide goes wherever your mouse goes."""
from minigame import clamp, pitch

from brass import CLOSE, Brass
from concert import Thor, thor_with
from songs import BUNS, ODE, SAINTS, SOLO, SOLO_TUNE

thor_with("trombone", 5)

# which of his pictures has the slide where it is for each of the notes
SLIDES = (1, 3, 4, 0, 1, 2, 4, 1, 3)


class Trombone(Brass):
    how = "Move the slide to each note and blow for as long as it lasts. The more notes you get right, the more lamps light up."
    instrument = "trombone"
    silent = ("I can't hear the trombone.", "Psst! You have to blow into it!", "Did the trombone fall asleep?")
    steps = {
        0: ("G2", "#8a6cae", "G"), 1: ("A2", "#5b6fae", "A"), 2: ("Bb2", "#2f7f9c", "Bb"), 3: ("C3", "#2f8a72", "C"), 4: ("D3", "#6f8f3a", "D"),
        5: ("Eb3", "#b98a2c", "Eb"), 6: ("F3", "#c0562f", "F"), 7: ("G3", "#a8405a", "G"), 8: ("A3", "#8a4a7c", "A"),
    }
    whole = 172

    def start(self):
        Brass.start(self)
        self.thor = Thor("trombone", self.line)

    def pitch_now(self):
        """The note the slide is at. Close to a real one it is pulled right onto it."""
        near = round(clamp(self.step, 0, 7))
        off = self.step - near
        at = clamp(near + 2 * off * abs(off), 0, 8)
        low = min(7, int(at))
        return self.high(low) + (self.high(low + 1) - self.high(low)) * (at - low)

    def high(self, step):
        return pitch(self.steps[step][0])

    def update(self, dt):
        Brass.update(self, dt)
        self.thor.show(SLIDES[round(clamp(self.step, 0, 8))])

    # ---- the concert

    def play(self):
        yield from self.tune_up()
        for piece in (BUNS, ODE, SAINTS):
            yield self.banner(piece.name, piece.by, 2.2)
            song = self.begin(piece.band, piece.speed)
            self.write(self.notes_of(piece.mine))
            if piece is SAINTS:
                self.run(self.solo())
            yield song
            self.last = None
            if piece is not SAINTS:
                yield self.clap()
        yield from self.bow("What a concert!")

    def tune_up(self):
        """One long note to find first, with no hurry."""
        self.call("Tune up first. Put the slide on Bb, and hold the mouse or space down to blow.")
        self.begun = self.camera
        note = self.notes_of("Bb2*4")[0]
        note.draw()
        done = 0
        said = None
        while done < 1:
            off = self.step - 2
            if self.blowing and abs(off) < CLOSE:
                done += self.dt
            says = None if not self.blowing or abs(off) < CLOSE else "Too high" if off > 0 else "Too low"
            if says != said:
                said = says
                if says:
                    self.thor.say(says, None)
                else:
                    self.thor.hush()
            yield
        self.call()
        note.shine()
        self.sound("right")
        self.float("In tune!", (self.camera + self.line, 112), "good")
        for instrument, name in (("clarinet", "Bb3"), ("flute", "D5"), ("horn", "F3"), ("tuba", "Bb1")):
            self.note(name, 1.8, instrument, 0.4)
        yield 1.8
        note.remove()

    def solo(self):
        """The middle of the last song is his, and everybody else gets quieter."""
        first, last = SOLO
        self.scatter(SOLO_TUNE, first)
        yield self.until(lambda: self.song.beat > first - 12)
        yield from self.tell("Your solo is next. Play anything you like, and catch the gold notes.", first)
        self.banner("Your solo!", None, 1.6)
        self.song.loud = 0.3
        yield self.until(lambda: self.song.beat > last)
        self.song.loud = 0.45
        self.drum("cheer", 0.5)
