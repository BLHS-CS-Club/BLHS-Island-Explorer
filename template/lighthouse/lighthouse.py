"""Bring the ships home. A ship in the light finds the harbor, and a ship in the dark drifts to the rocks."""
import random

from minigame import Actor, Game, chance


class Lighthouse(Game):
    title = "Bring the ships home"
    how = {
        1: "Hold the light on a ship until it's in the harbor. In the dark they drift onto the rocks.",
        2: "Bring in all the ships except for the pirates. They have black sails.",
    }
    my_rule = "After a minute a sea monster opens its eye. It eats ships, and it's scared of the light."
    controls = [("mouse", "move the light"), ("arrows", "move the light")]
    scene = "stage"
    darkness = 0.85
    clock = {1: 90, 2: 120}
    goals = (100, 200, 350)

    def start(self):
        self.ships = []
        self.saved = 0
        self.monster = None
        self.mouse_was = None
        for x in [60, 180, 460, 580]:
            Actor("rock", x, 246, shadow=False)
        for x in [286, 352]:
            Actor(None, x, 300, shines=12)
        self.light = Actor(None, 320, 130, shines=66, solid=True)
        # the first ship starts in the light, so everybody sees what that does
        self.new_ship()
        self.ships[0].x = 290
        self.point(self.ships[0])
        self.every(2, self.new_ship)
        self.after(30, self.fog)
        self.after(60, self.wake_up)
        if self.level >= 2:
            self.after(90, self.storm)

    def new_ship(self):
        # where it comes in, and which rock it drifts to
        x, rock = random.choice([(-20, 60), (-20, 180), (660, 460), (660, 580)])
        ship = Actor("ship", x, random.randint(70, 150), flip=x > 0, shines=6, shadow=False)
        ship.rock = rock
        if self.level >= 2 and self.time > 0 and chance(0.35):
            ship.picture = "pirate"
        self.ships.append(ship)

    def update(self, dt):
        # in the morning nothing moves anymore
        if self.darkness == 0:
            return
        self.move_light()
        for ship in list(self.ships):
            if ship.near(self.light, self.light.shines):
                if ship.toward(320, 262, 2.2):
                    self.home(ship)
            # the better it goes, the faster they drift
            elif ship.toward(ship.rock, 250, 0.3 + 0.1 * self.times):
                self.lost(ship, "Crash!")
                ship.picture = "wreck"
                ship.shines = 30
                self.after(3, ship.remove)
        if self.monster:
            self.hunt()

    def move_light(self):
        self.light.move(self.arrows[0] * 4, self.arrows[1] * 4)
        # only when the mouse has moved, or the arrow keys wouldn't work anymore
        if self.mouse and self.mouse != self.mouse_was:
            if self.light.toward(self.mouse[0], self.mouse[1], 8):
                self.mouse_was = self.mouse

    def home(self, ship):
        if ship.picture == "ship":
            self.good(ship, 10)
            self.saved += 1
        else:
            self.bad(ship, "Pirates!")
            self.score = max(0, self.score - 10)
        self.ships.remove(ship)
        ship.remove()

    def lost(self, ship, text):
        # a pirate on the rocks is fine
        if ship.picture == "ship":
            self.bad(ship, text)
            self.score = max(0, self.score - 10)
        self.ships.remove(ship)

    def fog(self):
        self.banner("Fog", "The light doesn't reach as far now.")
        self.light.shines = 48
        for x in [80, 200, 320, 440, 560]:
            Actor("fog", x, random.randint(100, 210), alpha=0.3, layer="screen")

    def wake_up(self):
        self.banner("What is that?")
        self.monster = Actor("monster", 530, 110, shines=20, shadow=False)
        self.hungry = 0

    def hunt(self):
        monster = self.monster
        if monster.near(self.light, self.light.shines):
            monster.picture = "monster_scared"
            monster.say("Eek!", 1)
            self.hungry = self.time + 3
        # it goes back to where it came from until it's hungry again
        if self.time < self.hungry:
            monster.toward(530, 110, 2)
        elif self.ships:
            monster.picture = "monster"
            ship = self.ships[0]
            if monster.toward(ship.x, ship.y, 1):
                self.lost(ship, "Burp!")
                ship.remove()
                monster.scale += 0.1
                self.hungry = self.time + 3

    def storm(self):
        self.banner("A storm", "When there's lightning, you can see everything.")
        self.mother = Actor("mother", 320, 190, layer="floor", shadow=False)
        self.lightning()
        self.every(7, self.lightning)

    def lightning(self):
        self.shake()
        self.darkness = 0.2
        self.after(0.3, self.dark_again)

    def dark_again(self):
        self.darkness = 0.85

    def time_up(self):
        # the sun comes up, and two seconds later it's over
        self.clock = None
        self.darkness = 0
        self.monster.picture = "monster_asleep"
        if self.level >= 2:
            self.mother.say("Time for bed!", 2)
        self.after(2, self.finish, "The sun's up", "You got " + str(self.saved) + " ships home.")
