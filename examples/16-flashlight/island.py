"""Example 16: a game in the dark. darkness makes the whole place dark, and shines turns an Actor into a light."""
import random

from grape import island
from minigame import Actor, Game


class LightsOut(Game):
    title = "Lights out"
    how = "Find the batteries with your flashlight."
    controls = [("mouse", "move the flashlight")]
    scene = "clubhouse"
    # 0 is day and 1 is black
    darkness = 0.95
    clock = 30
    goals = (50, 150, 300)

    def start(self):
        # a light doesn't need a picture, so there's None, and it shines 45 pixels far
        self.flashlight = Actor(None, 320, 150, shines=45)
        self.battery = Actor("battery", 420, 230)
        # the cat shines a little bit too, so you can always see where it is
        self.cat = Actor("cat", 90, 262, shines=16)

    def update(self, dt):
        if self.mouse:
            self.flashlight.x = self.mouse[0]
            self.flashlight.y = self.mouse[1]
        # near is true when the two are closer to each other than 20 pixels
        if self.flashlight.near(self.battery, 20):
            self.good(self.battery, 10)
            self.battery.x = random.randint(40, 600)
            self.battery.y = random.randint(130, 280)

    def time_up(self):
        # somebody found the switch, so it's day again
        self.darkness = 0
        self.finish("The lights are back!")


island(host="host", game=LightsOut, hello=["The power is out. Can you find the batteries?"])
