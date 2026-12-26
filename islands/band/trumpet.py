"""Your third year. You're in Jazz Band with a trumpet, and there's a solo."""
from minigame import pitch

from brass import Brass
from concert import Note, Thor, read, thor_with
from songs import ALONE, BLUES, BLUES_SOLO, HER_TURN, HERS, LAST_BARS, SOLO_CHORUS

thor_with("trumpet", 3)

# the color of the clarinet's notes, which aren't his to play
HERS_COLOR = "#a89c86"


class Trumpet(Brass):
    how = "Listen to the clarinet, and then play the same thing back. The more notes you get right, the more lamps light up."
    instrument = "trumpet"
    silent = ("I can't hear the trumpet.", "Psst! You have to blow into it!", "Did the trumpet fall asleep?")
    scene = "deck-dusk"
    # no letters this year, and there are bigger jumps between the notes. music for a
    # trumpet is written one step higher than it sounds, so the first one looks like a C
    steps = {
        -2: ("Bb3", "#2f7f9c", None), 0: ("Db4", "#2f8a72", None), 1: ("Eb4", "#6f8f3a", None), 2: ("F4", "#b98a2c", None),
        4: ("Ab4", "#c0562f", None), 5: ("Bb4", "#a8405a", None), 7: ("Db5", "#8a4a7c", None), 8: ("Eb5", "#5b6fae", None),
    }
    whole = 84
    enough = 0.6
    # a little lower, so nobody's hair is in front of his lowest note
    seats = 351

    def start(self):
        Brass.start(self)
        self.thor = Thor("trumpet", self.line)
        self.now_on = self.step
        self.slot = None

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

    def update(self, dt):
        Brass.update(self, dt)
        self.thor.show(0 if self.step < 3 else 1 if self.step < 6 else 2)

    # ---- the concert

    def play(self):
        yield self.banner(BLUES.name, BLUES.by, 2.6)
        song = self.begin(BLUES.band, BLUES.speed)
        hers = [Note(self.across(beat + HER_TURN), beat + HER_TURN, long, self.step_of(note), HERS_COLOR) for beat, long, note in read(HERS)]
        self.write(self.notes_of(BLUES.mine), hers)
        self.scatter(BLUES_SOLO, SOLO_CHORUS)
        self.run(self.say_whose_turn())
        yield song
        yield from self.bow("What a solo!")

    def step_of(self, note):
        for step, (name, _, _) in self.steps.items():
            if pitch(name) == note:
                return step

    def say_whose_turn(self):
        """Mr. Cain tells him when to play, and the band stops in the middle of his solo."""
        song = self.song
        yield self.until(lambda: song.beat > HER_TURN - 6)
        yield from self.tell("The clarinet plays something, and then you play it back.", HER_TURN + 6)
        for turn in range(6):
            yield self.until(lambda: song.beat > HER_TURN + 16 * turn + 6.5)
            self.director.say("Now you!", 1.2)
        yield self.until(lambda: song.beat > SOLO_CHORUS - 8)
        yield from self.tell("Your solo is next. Play anything you want, and catch the gold notes.", SOLO_CHORUS)
        self.banner("Your solo!", None, 1.6)
        song.loud = 0.3
        yield self.until(lambda: song.beat > ALONE)
        yield from self.tell("The band stopped, so keep going!", ALONE + 8)
        yield self.until(lambda: song.beat > LAST_BARS)
        song.loud = 0.5
