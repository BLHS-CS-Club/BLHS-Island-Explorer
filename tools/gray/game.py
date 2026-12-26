"""The game on your island. Everything in it is a gray box until somebody has painted it."""
import random

from minigame import Actor, Game

# the same names are in paint.txt, so when you change one here, change it in there too
THINGS = ["first_thing", "second_thing", "third_thing"]


class MyGame(Game):
    title = "Your Place"
    how = "Click the same thing that you see at the top."
    controls = [("mouse", "click a thing")]
    # the gray room, until your game has a place of its own
    scene = "stage"
    clock = 30
    goals = (50, 100, 150)

    def start(self):
        # this runs once, and it puts three things in a row
        self.row = []
        x = 160
        for name in THINGS:
            self.row.append(Actor(name, x, 190, clicks=True))
            x = x + 160
        self.wanted = Actor(random.choice(THINGS), 320, 90)

    def click(self, x, y, thing):
        # this runs every time the player clicks, and thing is what they clicked on
        if thing not in self.row:
            return
        if thing.picture == self.wanted.picture:
            self.good(thing, 10)
            self.wanted.picture = random.choice(THINGS)
        else:
            # a wrong one costs something, or somebody who clicks everything would win
            self.bad(thing, "Not that one", minus=20)
