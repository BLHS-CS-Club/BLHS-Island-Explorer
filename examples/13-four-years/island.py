"""Example 13: all four school years. self.level is 1 the first year somebody plays it, and then 2, 3 and 4."""
import random

from grape import island
from minigame import Actor, Game


class FourYearsOfApples(Game):
    title = "Falling apples"
    how = "Catch as many apples as you can."
    controls = [("arrows", "run")]
    scene = {1: "market", 2: "market-2", 3: "market-3", 4: "market-4"}
    clock = 30
    goals = {1: (200, 400, 600), 2: (300, 600, 900)}

    def start(self):
        self.thor = self.player(320, 250, speed=300)
        self.things = [Actor("apple", 200, 250, z=300)]
        if self.level >= 2:
            self.things.append(Actor("apple", 400, 250, z=500))
        if self.level >= 3:
            self.things.append(Actor("chili", 100, 250, z=400))

    def update(self, dt):
        for thing in self.things:
            thing.z = thing.z - 4
            if self.level >= 4:
                thing.x = thing.x + 1
            if thing.z < 50 and thing.near(self.thor, 30):
                if thing.picture == "chili":
                    self.bad(self.thor, "Too hot!")
                else:
                    self.good(thing, 10)
                thing.z = 0
            if thing.z <= 0:
                thing.x = random.randint(40, 520)
                thing.z = 300


island(host="host", game=FourYearsOfApples, hello={
    1: ["The apples are coming down again."],
    2: ["This year they fall two at a time."],
    3: ["Somebody planted chilis next to the apples. Don't catch those."],
    4: ["Isn't it windy today?"],
})
