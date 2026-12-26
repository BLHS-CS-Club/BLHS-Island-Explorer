"""Example 8: your first game. It goes in a class, and a name with self. in front works in all of its functions."""
import random

from grape import island
from minigame import Actor, Game


class CatchTheBug(Game):
    title = "Catch the bug"
    how = "Click the bug as many times as you can."
    controls = [("mouse", "click the bug")]
    scene = "clubhouse"
    clock = 20
    goals = (100, 300, 500)

    def start(self):
        # this runs once and puts the bug 210 from the left and 160 from the top
        self.bug = Actor("bug", 210, 160, clicks=True)

    def click(self, x, y, thing):
        # this runs every time the player clicks, and thing is what they clicked on
        if thing == self.bug:
            self.good(self.bug, 10)
            # randint picks a random number between the two
            self.bug.x = random.randint(50, 370)
            self.bug.y = random.randint(90, 230)
        else:
            self.bad(self.bug, "Missed!")


island(host="host", game=CatchTheBug, hello=["There's a bug in our code. Can you catch it?"])
