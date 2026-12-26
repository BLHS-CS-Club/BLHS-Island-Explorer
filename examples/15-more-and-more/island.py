"""Example 15: more and more of the same thing. every runs a function again and again, and a list remembers all of them."""
import random

from grape import island
from minigame import Actor, Game


class PizzaParty(Game):
    title = "Pizza party"
    how = "The bugs want our pizza. Click on them before they get there."
    controls = [("mouse", "click the bugs")]
    scene = "clubhouse"
    clock = 30
    goals = (100, 300, 600)

    def start(self):
        self.pizza = Actor("pizza", 210, 200, scale=2)
        self.bugs = []
        self.step = 1
        # the name of the function goes in there without brackets, because it should run later and not now
        self.every(1, self.new_bug)
        self.after(15, self.hungry)

    def new_bug(self):
        bug = Actor("bug", random.choice([0, 420]), random.randint(90, 280), clicks=True)
        # a picture remembers what you write down on it, and this one remembers how fast it is
        bug.fast = random.choice([1, 1.5])
        self.bugs.append(bug)

    def hungry(self):
        self.banner("Now they're really hungry!")
        self.step = 2

    def update(self, dt):
        # list makes a copy, so nothing goes wrong when we take one out on the way
        for bug in list(self.bugs):
            # toward is True when it's there
            if bug.toward(self.pizza.x, self.pizza.y, self.step * bug.fast):
                self.bad(self.pizza, "Yum!")
                self.pizza.scale = self.pizza.scale * 0.9
                self.take_away(bug)

    def click(self, x, y, thing):
        if thing in self.bugs:
            self.good(thing, 10)
            self.take_away(thing)

    def take_away(self, bug):
        self.bugs.remove(bug)
        bug.remove()


island(host="host", game=PizzaParty, hello=["The pizza is finally here. Can you keep the bugs away from it?"])
