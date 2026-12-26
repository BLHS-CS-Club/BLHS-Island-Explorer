"""Step 2. Now there's something to do with it: animals swim by, and the net catches them."""
import random

from grape import island
from minigame import Actor, Game

TOP, BOTTOM = 100, 290                           # how far up and how far down the net goes
DEPTH = {"herring": 150, "squid": 210, "octopus": 270}
MANY = 18                                        # how many animals there are


class DeepNet(Game):
    title = "The deep net"
    how = "Hold Space to let the net down, and let go to pull it up."
    scene = "stage"
    bounds = (0, TOP, 640, 300)

    def start(self):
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
        for animal in list(self.animals):
            animal.x += animal.speed * dt
            if abs(animal.x - 320) > 400:
                animal.x = 640 - animal.x        # it swam away, and it comes back on the other side
            elif animal.near(self.net, 32):
                self.animals.remove(animal)
                self.net.lift(animal)            # it's in the net now, on top of the others


island(host="host", game=DeepNet, hello=["What do you think is down there?"])
