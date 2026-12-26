"""Step 3. Now you can win: there's a clock, and what comes up in the net gets you points."""
import random

from grape import island
from minigame import Actor, Game

TOP, BOTTOM = 100, 290                           # how far up and how far down the net goes
DEPTH = {"herring": 150, "squid": 210, "octopus": 270}
MANY = 18                                        # how many animals there are


class DeepNet(Game):
    title = "The deep net"
    how = "Hold Space to let the net down, and let go to pull it up."
    controls = [("hold space", "let the net down")]
    scene = "stage"
    bounds = (0, TOP, 640, 300)
    clock = 45
    goals = (500, 1500, 2500)

    def start(self):
        self.boat = Actor("boat", 320, 84, scale=2)
        self.net = Actor("net", 320, TOP)
        self.animals = []
        for i in range(MANY):
            self.comes(random.choice(list(DEPTH)), random.randint(-40, 680))

    def comes(self, name, x):
        """Somebody new swims in at x, and from there to the other side."""
        animal = Actor(name, x, DEPTH[name], speed=random.randint(60, 120))
        if x > 320:
            animal.speed = -animal.speed         # less than 0 is to the left
        self.animals.append(animal)

    def update(self, dt):
        if self.held("space"):
            self.net.y = min(self.net.y + 240 * dt, BOTTOM)
        else:
            self.net.y = max(self.net.y - 240 * dt, TOP)
        if self.net.y == TOP and self.net.carrying:
            self.comes_up(self.net.drop())
        for animal in list(self.animals):
            animal.x += animal.speed * dt
            if abs(animal.x - 320) > 400:
                animal.x = 640 - animal.x        # it swam away, and it comes back on the other side
            elif animal.near(self.net, 32):
                self.animals.remove(animal)
                self.net.lift(animal)            # it's in the net now, on top of the others

    def comes_up(self, animals):
        self.good(self.net, 5 * len(animals) * len(animals))         # so two at once are worth four times as much
        self.go_away(animals, self.boat)

    def go_away(self, animals, where):
        """They all fly over there, and new ones come for them."""
        for i, animal in enumerate(animals):
            self.after(0.08 * i, animal.fly_into, where)
            self.comes(random.choice(list(DEPTH)), random.choice([-60, 700]))


island(host="host", game=DeepNet, hello=["What do you think is down there?"])
