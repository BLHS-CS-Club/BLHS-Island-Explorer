"""Example 14: follow the mouse. self.mouse is where it is, and toward goes one step of the way there."""
import random

from grape import island
from minigame import Actor, Game, distance


class GoodDog(Game):
    title = "Good dog"
    how = "The dog runs after your mouse. Bring it to the ball, but don't wake up the cat."
    controls = [("mouse", "call the dog")]
    scene = "market"
    clock = 30
    goals = (100, 300, 600)

    def start(self):
        self.dog = Actor("dog", 320, 280)
        self.ball = Actor("ball", 100, 270)
        self.cat = Actor("cat-asleep", 500, 260)

    def update(self, dt):
        # self.mouse is None until somebody moves the mouse over the game
        if self.mouse:
            # self.mouse[0] is how far right it is, self.mouse[1] is how far down, and 4 is how big the step is
            self.dog.toward(self.mouse[0], self.mouse[1], 4)
        # distance is how far apart two of them are
        if distance(self.dog, self.ball) < 25:
            self.good(self.ball, 10)
            self.go_away(self.ball)
        if distance(self.dog, self.cat) < 35:
            self.bad(self.cat, "Hiss!")
            self.go_away(self.cat)

    def go_away(self, thing):
        thing.x = random.randint(40, 600)
        thing.y = random.randint(245, 290)


island(host="host", game=GoodDog, hello=["My dog needs to run around. Can you play with him?"])
