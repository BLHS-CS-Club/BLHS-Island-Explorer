"""Example 11: remember an order. for goes through a list and does the same thing with everything in it."""
import random

from grape import island
from minigame import Actor, Game


class Noises(Game):
    title = "Who was that?"
    how = "Watch which ones make a noise, and then click them in the same order."
    controls = [("mouse", "click the one that made it")]
    scene = "deck-dusk"
    goals = (40, 80, 170)

    def play(self):
        # this runs from top to bottom like a talk does, and yield waits
        dog = Actor("dog", 170, 192, clicks=True, noise="bark")
        ball = Actor("ball", 270, 192, clicks=True, noise="ball")
        camera = Actor("camera", 370, 192, clicks=True, noise="shutter")
        crate = Actor("crate", 470, 192, clicks=True, noise="crate")
        order = []
        while len(order) < 10:
            order.append(random.choice([dog, ball, camera, crate]))
            yield 0.8
            for thing in order:
                self.ring(thing)
                yield 0.6
            for thing in order:
                clicked = yield self.clicked()
                self.ring(clicked)
                if clicked != thing:
                    self.finish("That was the wrong one")
            self.good(clicked, 10)
        self.finish("You remembered all ten!")

    def ring(self, thing):
        thing.hop(30)
        # it comes from the side the thing is on
        thing.sound(thing.noise)


island(host="host", game=Noises, hello=["Everything on this deck makes a noise. Can you do it back in the same order?"])
