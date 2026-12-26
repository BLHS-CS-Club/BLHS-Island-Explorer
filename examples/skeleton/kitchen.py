"""The game of this island. Every school year adds one rule, and those are the lines with self.level in them."""
import random

from minigame import Actor, Game, shuffled

DISHES = {
    "burger": ["bread", "meat", "tomato"],
    "pizza": ["cheese", "tomato", "garlic"],
    "taco": ["meat", "onion", "chili"],
    "salad": ["avocado", "tomato", "onion"],
    "soup": ["carrot", "potato", "onion"],
}
FOOD = ["bread", "meat", "tomato", "cheese", "garlic", "onion", "chili", "avocado", "carrot", "potato"]


class Kitchen(Game):
    title = "Dinner time"
    how = {
        1: "Click everything that goes into the dish.",
        2: "The recipe goes away after two seconds, so remember what goes into the dish.",
        3: "The food changes places after every dish.",
        4: "Click the food in the order of the recipe, from left to right.",
    }
    controls = [("mouse", "click the food")]
    scene = {1: "market", 2: "market-2", 3: "market-3", 4: "market-4"}
    clock = 45
    goals = {1: (200, 400, 700), 2: (150, 350, 600)}

    def start(self):
        self.counter = []
        x = 105
        for name in FOOD:
            self.counter.append(Actor(name, x, 184, clicks=True))
            x = x + 46
        self.dish = Actor("burger", 215, 120)
        self.new_dish()

    def new_dish(self):
        self.dish.picture = random.choice(list(DISHES))
        self.recipe = []
        x = 290
        for name in DISHES[self.dish.picture]:
            self.recipe.append(Actor(name, x, 120))
            x = x + 50
        self.seconds = 0
        if self.level >= 3:
            places = shuffled([food.x for food in self.counter])
            for food in self.counter:
                food.x = places.pop()

    def update(self, dt):
        self.seconds = self.seconds + dt
        if self.level >= 2 and self.seconds > 2:
            for food in self.recipe:
                # alpha 0 means nobody can see it
                food.alpha = 0

    def click(self, x, y, thing):
        if thing not in self.counter:
            return
        missing = self.recipe
        if self.level >= 4:
            missing = self.recipe[:1]
        for food in missing:
            if food.picture == thing.picture:
                self.good(thing, 10)
                food.remove()
                self.recipe.remove(food)
                if len(self.recipe) == 0:
                    self.new_dish()
                return
        # a wrong one costs something, or somebody who clicks everything would win
        self.bad(thing, "Not that one", minus=20)
