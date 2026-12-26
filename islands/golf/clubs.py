"""What all four golf games share: Thor with a club in his hand."""
from minigame import Actor, Game, Key

REST = 22                                              # how the club hangs when nothing happens


class Golf(Game):
    def golfer(self, x, y, **more):
        self.thor = Actor("thor", x, y, **more)
        self.club = Actor("club", joint="top", shadow=False, angle=REST)
        self.thor.attach(self.club, 9, -30)

    def hint(self, key=None, who=None):
        """Shows a key next to somebody, and hint() without anything takes it away again."""
        if getattr(self, "hinted", None):
            self.hinted.remove()
        self.hinted = Key(key, who.x + 42, who.y - 24) if key else None

    def tell(self, what=None, count=None):
        """The line on top: the one thing to do now, and what he has got so far. Only when it's something new."""
        if getattr(self, "told", None) != (what, count):
            self.told = what, count
            self.call(what, count)

    def lift_club(self, much):
        """The further back he pulls, the higher the club goes."""
        self.club.angle = REST + 118 * much

    def swing(self):
        self.run(self._swing())

    def _swing(self):
        yield self.club.turn(-95, 0.09)
        yield 0.14
        yield self.club.turn(REST, 0.25)
