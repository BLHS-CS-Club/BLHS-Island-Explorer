"""Example 9: make things move. update runs 60 times a second, so a small change in there looks like moving."""
import random

from grape import island
from minigame import Actor, Game


class FallingApples(Game):
    title = "Falling apples"
    how = "Catch the apples before they land. They get faster and faster, and it's over when you miss three."
    controls = [("arrows", "run")]
    scene = "market"
    goals = (100, 300, 500)
    lives = 3

    def start(self):
        self.thor = self.player(320, 250, speed=300)
        # z is how high up something is, and 300 is the top of the screen
        self.apple = Actor("apple", 320, 250, z=300)
        self.speed = 3

    def update(self, dt):
        self.apple.z = self.apple.z - self.speed
        if self.apple.z < 50 and self.apple.near(self.thor, 30):
            self.good(self.apple, 10)
            self.speed = self.speed + 0.1
            self.next_apple()
        elif self.apple.z < 0:
            self.bad(self.apple, "Splat!")
            self.lives = self.lives - 1
            self.next_apple()

    def next_apple(self):
        self.apple.x = random.randint(40, 600)
        self.apple.z = 300


island(host="host", game=FallingApples, hello=["The apples are coming down. Can you catch them?"])
