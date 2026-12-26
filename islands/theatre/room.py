"""What the speech and the forest have in common: the line on top that says what to do right now."""
from minigame import Game, Key, people

LEAD = "boy-black-hoodie"
people(LEAD + " judge-woman judge-man judge-woman-green")


class Room(Game):
    painted = moves = []
    sounds_like = "hall"
    now, busy = (None, None), 0                        # what there is to do, and until when something else stands up there

    def job(self, text=None, sub=None):
        """What he does right now. It stays on top while it's true, and comes back after everything else up there."""
        if (text, sub) != self.now:
            self.now = text, sub
            if self.time >= self.busy:
                self.call(text, sub)

    def tell(self, text, sub=None, seconds=3):
        """Something that just happened, and then the job is there again."""
        self.call(text, sub)
        self.busy = self.time + seconds
        self.after(seconds + 0.05, self.job_again)

    def job_again(self):
        if self.time >= self.busy and not self.over:
            self.call(*self.now)

    def hint(self, key, who, done):
        """Shows the key next to somebody until done() says so, because he could be using the mouse."""
        self.run(self.hints(Key(key, layer="air"), who, done))

    def hints(self, sign, who, done):
        while not done() and not self.over:
            sign.x, sign.y, sign.z = who.x + 46, who.y, who.z + 24
            yield
        sign.remove()

    def time_up(self):
        if self.clock is not None:
            self.clock = None
            self.run(self.ending())
