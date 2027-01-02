"""AP Research. One question, one old library and one whole year: he asks everybody, saves his paper in a storm and defends it."""
from defend import Defend


class AskEverybody(Defend):
    title = "Ask Everybody"
    how = "You have one question for the whole school. Sneak up from behind and press Space to ask. If their light gets you, they run."
    controls = [("arrows", "walk, stand still to hide"), ("space", "ask, and later jump"), ("click", "where he should go, or on somebody to ask")]
    arrows_by = "click"
    goals = ("Ask somebody from every grade", "Save 4,000 words", "Know all four answers")
    school = "AP Research goes for a whole year. You write 4,000 to 5,000 words about your own question and then you defend it."
    sounds_like = "room"

    def _next(self):
        """The sign next to the stars says what this part is about, and not the first thing he hasn't got."""
        left = [n for n in range(3) if n + 1 not in self._done and n + 1 not in self._missed]
        now = 2 if self.glider else 1 if self.tops else 0
        return self.goals[min([n for n in left if n >= now] or left)] if left else None

    glider, tops = None, ()

    def play(self):
        yield from self.asking()
        yield from self.storm()
        yield self.until(lambda: self.part == "jumps off")
        yield 2.6
        yield from self.defending()
        yield from self.morning()
        self.best("words", self.saved * 250)
        many = sum(self.asked)
        self.finish("Good morning!", "You asked %s, and %d said yes." % ("one person" if many == 1 else "%d people" % many, self.yes), "Your paper has %s words." % self.words())

    def update(self, dt):
        self.age += dt
        part = self.part
        if part in ("picks", "learns", "asks", "night"):
            self.walks(dt)
        elif part in ("runs", "gets ready", "jumps off"):
            if part == "runs":
                self.runs(dt)
            elif part == "jumps off":
                self.camera += (self.x - 230 - self.camera) * min(1, dt * 6)
                self.falls(dt)
            self.backdrop(dt)
        elif self.glider:
            self.flies(dt)
            if part == "flies" and self.goal_now:
                self.asked_now(dt)
