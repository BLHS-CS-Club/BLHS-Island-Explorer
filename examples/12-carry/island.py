"""Example 12: pick things up and carry them. spot is like @on_talk, but for the things in your game."""
import random

from grape import island
from minigame import Actor, Game


class BlueOrRed(Game):
    title = "Blue or red"
    how = "Bring every pom-pom to the flag with the same color. You can carry as many as you want."
    controls = [("arrows", "run"), ("space", "pick up and put down")]
    scene = "arena"
    clock = 40
    goals = (200, 400, 700)

    def start(self):
        self.thor = self.player(320, 200, speed=200)
        # color is a word we made up, so we can check later if the two match
        self.spot(Actor("flag-blue", 110, 200, color="blue"), self.put_down)
        self.spot(Actor("flag-red", 530, 200, color="red"), self.put_down)
        for color in ["blue", "red", "blue", "red"]:
            self.new_pom(color)

    def new_pom(self, color):
        pom = Actor("pom-" + color, random.randint(180, 460), random.randint(165, 245), color=color)
        self.spot(pom, self.pick_up)

    def pick_up(self, pom):
        self.thor.lift(pom)

    def put_down(self, flag):
        for pom in self.thor.drop():
            if pom.color == flag.color:
                self.good(flag, 10)
            else:
                self.bad(flag, "Wrong color!")
            pom.remove()
            self.new_pom(pom.color)


island(host="host", game=BlueOrRed, hello=["Somebody left all the pom-poms on the floor. Can you sort them?"])
