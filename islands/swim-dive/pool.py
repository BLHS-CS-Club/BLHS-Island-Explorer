"""What all four years have: water that goes up when something falls in, and a cat who gets wet in it."""
import random

from minigame import Actor, Game, Key, clamp


class Pool(Game):
    controls = [("space", "jump"), ("click", "does it too")]

    quiet, had, said = 0, 0, None
    lag = 0.06          # a screen shows everything a moment late, and a press gets here a moment after the finger

    def learns(self, late):
        """Every computer is late in its own way, so it finds out how much. late is how far behind the right moment a press was."""
        if -0.1 < late < 0.24:
            self.lag = clamp(self.lag + 0.16 * (late - self.lag), 0, 0.14)

    def off_by(self, early):
        """How much too early a press was, and below 0 too late. As late as this computer always is counts as right on time."""
        return early if early > 0 else min(0, early + self.lag)

    def call(self, text=None, sub=None, seconds=None, over=None):
        """A piece of news stands at the top for its time, and one without a time stays until the next one."""
        self.said, self.quiet = None, self.time + (seconds or 9999 if text else 0)
        Game.call(self, text, sub, seconds, over)

    def on_top(self):
        """While there's no news it says what there is to do. A new star gets its time first."""
        stars = len([g for g in self.goals if self.score >= g])
        if stars > self.had:
            self.had, self.said, self.quiet = stars, None, max(self.quiet, self.time + 2.4)
        now = self.what_now()
        if now != self.said and self.time >= self.quiet and not self.over:
            self.said = now
            Game.call(self, now)

    def what_now(self):
        """What there is to do right now."""

    def splash(self, x, y, size=1, noise=None):
        """Water goes up and comes down again. 0.4 is hardly anything, 1 is somebody who fell in, and 1.5 is for everybody."""
        full = 0.6 if size < 0.5 else 1                 # painted in three sizes, so nobody's water has bigger pixels than somebody else's
        water = Actor("crown" if size < 0.7 else "splash_1" if size < 1.25 else "splash_2", x, y + 8, scale=0.25, shadow=False, layer="air")
        water.grow(full, 0.13)
        self.after(0.16 + 0.06 * size, water.grow, 0.3, 0.22 + 0.1 * size)
        self.after(0.4 + 0.16 * size, water.remove)
        self.burst("drops", (x, y - 10), int(4 + 9 * size))
        self.sound(noise or ("splash_big" if size > 1.2 else "splash" if size > 0.5 else "plop"))

    def soak(self, who, seconds=2.5):
        """He's wet, and everybody can see it."""
        who.picture = "soaked_thor"
        self.after(seconds, self.dry_off, who)
        for i in range(int(seconds * 3)):
            self.after(i / 3, self.drip, who)

    def key_until(self, there, who=None, x=0, y=0):
        """Shows space next to somebody until it's happened, with the key or with a click."""
        key = Key("space", x, y)
        while not there():
            if who:
                key.x, key.y = who.x + x, who.y - who.z + y
            yield
        key.remove()

    def drip(self, who):
        if who.picture == "soaked_thor":
            self.burst("drops", (who.x + random.randint(-12, 12), who.y - who.z - 20), 1)

    def dry_off(self, who):
        """A cat shakes, and then it's dry."""
        if not who.gone:
            who.picture = "thor"
            who.wiggle()
            self.burst("drops", (who.x, who.y - who.z - 30), 8)
