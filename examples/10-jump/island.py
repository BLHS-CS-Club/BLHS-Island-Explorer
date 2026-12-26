"""Example 10: press a key at the right moment. press runs every time the player presses one."""
import random

from grape import island
from minigame import Actor, Game


class BarrelJump(Game):
    title = "Barrel jump"
    how = "Jump over the barrels, but not too early. They get faster and faster, and it's over when you get hit three times."
    controls = [("space", "jump")]
    scene = "deck"
    goals = (150, 400, 800)
    lives = 3

    def start(self):
        self.thor = Actor("thor", 120, 180, face="east")
        self.barrel = Actor("barrel", 700, 180)
        self.speed = 5

    def press(self, key):
        if key == "space":
            self.thor.jump()
            # a jump takes 42 steps. when the barrel needs longer than that, he's back on the floor before it gets here
            if self.barrel.x - self.thor.x > self.speed * 42:
                self.bad(self.thor, "Too early", minus=10)

    def update(self, dt):
        self.barrel.x = self.barrel.x - self.speed
        self.barrel.angle = self.barrel.angle - self.speed * 2
        # z is how high up Thor is, so under 20 he's still too low
        if self.barrel.near(self.thor, 25) and self.thor.z < 20:
            self.bad(self.thor, "Ouch!")
            self.lives = self.lives - 1
            self.barrel.x = 700
        elif self.barrel.x < 60:
            self.good(self.thor, 10)
            self.speed = self.speed + 0.4
            self.barrel.x = random.randint(660, 1000)


island(host="host", game=BarrelJump, hello=["The barrels got loose and they're rolling this way!"])
