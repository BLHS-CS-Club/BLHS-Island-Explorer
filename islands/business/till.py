"""What the first two years share: who comes by, the money, and the line on top that says what to do."""
from minigame import Game, people, shuffled

STUDENTS = ("girl-braids boy-red-hair girl-headscarf boy-letterman girl-curls boy-backpack boy-black-hoodie boy-teal-sweater girl-goggles "
            "girl-red-braids boy-gray-jersey girl-black-headscarf boy-blond-letterman girl-blond-curls boy-teal-shirt boy-hoodie boy-sweater "
            "girl-rain-jacket boy-knit-hat boy-green-hoodie girl-blue-rain-jacket boy-teal-hat").split()
TOWN = "grandmother neighbor fisherman sister cousin cook baker brother friend dancer singer judge-woman-green judge-man-gray".split()
people(STUDENTS)
people(TOWN)


class Till(Game):
    who_comes = STUDENTS
    asks = "Make money: $%d so far"
    day = 100                                          # how long the clock runs
    praise = "You made money the whole day."
    quiet = had = 0

    def start(self):
        self.faces = shuffled(self.who_comes)          # whoever is here isn't in there, so nobody is there twice
        self.mistakes = []
        self.set_up()

    def when(self, left):
        """yield self.when(60) goes on when there are 60 seconds left."""
        yield self.until(lambda: self.clock is not None and self.clock <= left)

    # ---- the money

    def earns(self, at, dollars, text=None):
        """Money on the counter."""
        self.score += dollars
        self.sound("money")
        self.float(text or "+$%d" % dollars, at, "good")
        self.what_now()

    def loses(self, at, why, tip, dollars=0):
        """Something went wrong. The tip for what went wrong most often is on the card at the end."""
        self.sound("wrong")
        if why or dollars:
            self.float((why + (" -$%d" % dollars if dollars else "")).strip(), at, "bad")
        self.score = max(0, self.score - dollars)
        self.mistakes.append(tip)
        self.what_now()

    def ahead(self):
        """1 when he's on his way to three stars, and -1 when it won't even be one."""
        done = 1 - (self.clock or 0) / self.day
        return (self.score > self.goals[2] * done) - (self.score < self.goals[0] * done)

    # ---- the line on top

    def news(self, title, sub=None, seconds=4):
        self.call(title, sub)
        self.quiet = self.time + seconds
        self.after(seconds + 0.05, self.what_now)

    def what_now(self):
        """While there's no news it says what to do and how much money that has made. A new star gets its time first."""
        stars = len([g for g in self.goals if self.score >= g])
        if stars > self.had:
            self.had, self.quiet = stars, self.time + 2.4
            self.after(2.45, self.what_now)
        elif self.time >= self.quiet and self.clock and not self.over:
            self.call(self.asks % self.score)

    def time_up(self):
        """Nothing yet. play() ends the day when the last ones are gone."""

    def closes(self, title, line):
        """The end of the day."""
        self.call()
        tips = self.mistakes
        self.finish(title, line, max(tips, key=tips.count) if len(tips) > 2 else self.praise)
