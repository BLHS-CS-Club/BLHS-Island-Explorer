"""The three students who play the game with him. First they do what he did a moment ago, and at the end each of them jumps their own way."""
from minigame import Actor, people

from legs import Legs

# who it is, how fast they run and how strong they jump. nobody jumps as far as Thor, only the girl always jumps too far
MATES = (("boy-teal-hat", 180, 460), ("girl-braids", 238, 460), ("boy-backpack", 150, 460))

people("boy-teal-hat girl-braids boy-backpack")


class Mate:
    def __init__(self, game, n, x, y):
        name, speed, power = MATES[n]
        self.game = game
        self.n = n
        self.legs = Legs(x, y, speed, power)
        self.body = Actor(name, 0, 236 - n, face="east", shadow=False)
        self.late = 10 + 10 * n
        # "trail" follows Thor, "own" jumps alone, "whale" sits on her back, "back" flies back with Thor
        self.does = "trail"
        self.go = False
        self.wait = 0
        self.hop = 0
        # which rock he didn't get, and his way back when Thor didn't get it either
        self.missed = self.arc = None
        self.show()

    def show(self):
        legs = self.legs
        self.body.x = legs.x - self.game.eye
        self.body.z = self.body.y - legs.y - self.game.lift

    def step(self, dt):
        game, legs = self.game, self.legs
        self.hop = max(0, self.hop - dt)
        if self.does == "trail":
            if len(game.trail) > self.late:
                legs.x, legs.y, legs.on = game.trail[-1 - self.late]
        elif self.does == "own":
            self.own(dt)
        elif self.does == "back":
            a, b, ledge, gone = self.arc
            self.arc[3] = gone = min(1, gone + dt / 0.8)
            goal = ledge.x + ledge.wide - 40 - 25 * self.n
            legs.x = a + (goal - a) * gone
            legs.y = b + (ledge.y - b) * gone - 200 * gone * (1 - gone)
            if gone == 1 and not game.tossed:
                legs.vx = legs.vy = 0
                legs.on, self.does, self.go = ledge, "own", False
        elif self.does == "whale":
            whale = game.ride
            legs.x = whale.wx - 34 + 26 * self.n
            legs.y = whale.wy - 52
        self.show()
        if self.hop:
            self.body.z += 14 * abs((self.hop * 5) % 2 - 1)

    def own(self, dt):
        """He runs to the edge when Thor has jumped, and jumps there. On the next rock he makes room."""
        legs, game = self.legs, self.game
        way = 0
        if legs.on:
            edge = legs.on.x + legs.on.wide
            if legs.on is not game.legs.on and legs.on is not game.goal_ledge:
                self.wait += dt
                self.go = self.wait > 0.06 + 0.07 * self.n
            else:
                self.go = False
                self.wait = 0
            if self.go:
                way = 1
                if legs.x > edge - 3:
                    legs.ask()
            else:
                want = edge - 34 - 25 * self.n - (24 if legs.on is game.goal_ledge else 0)
                way = (want > legs.x + 5) - (want < legs.x - 5)
        else:
            way = 1
        legs.step(dt, way, True, game.ledges)
        if legs.landed:
            game.burst("dust", (legs.x - game.eye, legs.y), 4)
            if legs.landed is game.goal_ledge:
                # his dots said he gets it, so he doesn't slide over the end now
                legs.vx, legs.x = 0, min(legs.x, legs.on.x + legs.on.wide - 8)
        if legs.y > 306 and legs.vy > 0 and game.ride:
            self.does = "whale"
            self.missed = game.goal_ledge
            game.sound("splash")

    def comes_back(self, ledge):
        """The whale throws him back to where he jumped."""
        self.missed = None
        self.does = "back"
        self.arc = [self.legs.x, self.legs.y, ledge, 0]

    def way(self):
        """Where he's going to land: from here when he's in the air, and else from the edge."""
        legs, goal = self.legs, self.game.goal_ledge
        if self.does != "own":
            return None
        stands = legs.on
        if not stands:
            way = legs.path(self.game.ledges, 11)
            if way[1] in (None, goal):
                return way
            # he's still on his way to the rock before, so it's the jump after that one that counts
            stands = way[1]
        if stands is goal:
            return None
        ghost = Legs(stands.x + stands.wide, stands.y, legs.speed, legs.power)
        ghost.vx = legs.speed
        ghost.leap(legs.power)
        return ghost.path(self.game.ledges, 11)
