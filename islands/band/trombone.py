"""Your first year. You play the trombone, and the slide goes wherever your mouse goes. With the keys one press is enough for the next note."""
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
    whole = 175
    goals = ("Light 3 lamps", "Light 6 lamps", "Light all 10")
    first_star = ("Light 2 lamps",)
    need = 3
    # the first lamps are cheap, so he sees early that the notes light them
    costs = (5, 11, 17, 27, 43, 62, 68, 73, 78, 82)
    enough = 0.7
    helps = True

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
        # a hand on a mouse is never quite still
        self.reach = 0.85 if self.by_mouse else CLOSE
        Brass.update(self, dt)
        self.thor.show(SLIDES[round(clamp(self.step, 0, 8))])

    # ---- the concert

    def play(self):
        yield from self.tune_up()
        for piece in (BUNS, ODE, SAINTS):
            yield self.banner(piece.name, piece.by, 2.2)
            song = self.begin(piece.band, piece.speed)
            self.write(self.notes_of(piece.mine))
            if piece is BUNS:
                self.run(self.tell("Hold it down and go to every note.", 6))
            if piece is SAINTS:
                self.run(self.solo())
            yield song
            self.last = None
            if piece is not SAINTS:
                yield self.clap()
        yield from self.bow("What a concert!")

    def tune_up(self):
        """Two long notes to find first, one higher and one lower, with no hurry."""
        self.begun = self.camera
        yield from self.find("D3*4", "Move the slide up to the note.")
        yield from self.find("Bb2*4", "This one is lower. Move the slide down.")
        self.call()
        self.float("In tune!", (self.camera + self.line, 112), "good")
        for instrument, name in (("clarinet", "Bb3"), ("flute", "D5"), ("horn", "F3"), ("tuba", "Bb1")):
            self.note(name, 1.8, instrument, 0.4)
        yield 1.6

    def solo(self):
        """The middle of the last song is his, and everybody else gets quieter."""
        first, last = SOLO
        self.scatter(SOLO_TUNE, first)
        yield self.until(lambda: self.song.beat > first - 12)
        self.row = 0
        yield from self.tell("Your solo is next.", first - 5)
        self.run(self.tell("Hold it and catch the gold notes.", first + 14))
        self.song.loud = 0.3
        yield self.until(lambda: self.song.beat > last)
        self.song.loud = 0.45
        self.drum("cheer", 0.5)
