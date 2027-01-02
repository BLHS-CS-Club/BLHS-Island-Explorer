"""How the numbers roll and break, and how Thor runs and jumps between them."""
import math

FLOOR = 262                                            # how far down the floor is
LEFT, RIGHT = 26, 614                                  # and where the walls are
ROOM = 0.96                                            # how close two stones can lie, and 1 is when they just touch
FALL = 560                                             # the stones fall slowly, so everybody sees where they come down
# up to which number, which stone, how wide it is, how high it hops, and how far over its middle the number stands
SIZES = ((9, "small", 70, 46, 11), (39, "middle", 90, 60, 15), (99, "large", 96, 66, 16), (999999, "big", 134, 24, 28))


def prime(n):
    return all(n % d for d in range(2, int(math.sqrt(n)) + 1))


def halves(n):
    """The two numbers that make it when you multiply them, as close together as possible: 90 is 9 x 10."""
    d = int(math.sqrt(n) + 0.001)
    while n % d:
        d -= 1
    return d, n // d


def primes_of(n):
    """All the primes in it. 12 is 2, 2 and 3."""
    found, d = [], 2
    while n > 1:
        while n % d == 0:
            found.append(d)
            n //= d
        d += 1
    return found


class Stone:
    """A round stone with a number on it."""

    def __init__(self, n, x, y, vx, vy):
        self.n, self.prime = n, prime(n)
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.size, self.wide, self.high, self.plate = [row[1:] for row in SIZES if n <= row[0]][0]
        self.r = self.wide / 2
        self.calm = 1                                  # a prime hops lower every time, until it only lies there
        self.tilt = 0
        self.age = 0
        self.seen = 0                                  # how long it has been in the hall, and no bump sets it back
        self.known = False                             # everybody has seen that it can't break
        self.cruise = abs(vx)                          # how fast it likes to roll

    def step(self, dt):
        """Gives back how hard it hit the floor, or 0."""
        self.age += dt
        self.vy += FALL * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        # it leans the way it goes
        self.tilt += (self.vx * 0.12 - self.tilt) * 4 * dt
        if self.x < LEFT + self.r / 2 or self.x > RIGHT - self.r / 2:
            self.x = min(max(self.x, LEFT + self.r / 2), RIGHT - self.r / 2)
            self.vx = -self.vx
        if self.y < FLOOR - self.r:
            return 0
        hard, self.y = self.vy, FLOOR - self.r
        self.vy = -math.sqrt(2 * FALL * self.high * self.calm)
        if self.prime:
            self.calm *= 0.55
            self.vx *= 0.7
        else:                                          # after a bump it slowly gets back to how it rolled before
            self.vx += (math.copysign(self.cruise, self.vx) - self.vx) * 0.4
        return hard

    def hides(self, other):
        """True when it lies in front of one of the digits of the other one."""
        far, y = 9 * (len(str(other.n)) - 1), other.y - other.plate - self.y
        x = max(abs(other.x - self.x) - far, 0)
        return x * x + y * y < (self.r + 2) ** 2

    def pushed_by(self, him):
        """It bounces off him, and when he runs after it, it hops along in front of him."""
        self.vx = max(abs(self.vx), abs(him.vx) * 0.9, 80) * (1 if self.x > him.x else -1)
        if him.vy < 0:
            self.vy, him.vy = -260, him.vy * 0.6
        elif abs(him.vx) > 130:
            self.vy, him.vx = -190, him.vx * 0.3
        self.age = 0.1

    def kick(self, vx):
        self.vx, self.vy, self.calm, self.age = vx, -330, 1, 0


def push_apart(stones, dt):
    """Two of them that touch push each other away like bubbles, so every number can be read."""
    for i, a in enumerate(stones):
        for b in stones[i + 1:]:
            x, y, room = b.x - a.x, b.y - a.y, (a.r + b.r) * ROOM
            if abs(x) >= room or abs(y) >= room or x * x + y * y >= room * room:
                continue
            far = max(math.sqrt(x * x + y * y), 1)
            deep, x, y = room - far, x / far, y / far
            if abs(x) < 0.5:                           # nobody stays lying on top of somebody else
                x, y = math.copysign(0.5, x or b.vx - a.vx), math.copysign(0.87, y)
            light = b.r * b.r / (a.r * a.r + b.r * b.r)  # the big one hardly moves, and the small one flies
            step, hit = deep * min(1, 9 * dt), max(0, (a.vx - b.vx) * x + (a.vy - b.vy) * y) * 1.6 + deep * 14 * dt
            for one, much in (a, -light), (b, 1 - light):
                one.x += x * step * much
                one.y += y * step * much
                one.vx += x * hit * much
                one.vy += y * hit * much


class Runner:
    """Somebody who runs and jumps. x and y are his feet."""
    SPEED, JUMP = 235, 620
    SLIDE = 0.7                                        # so long he lies on his belly when something knocked him over

    def __init__(self, x):
        self.x, self.y, self.vx, self.vy = x, FLOOR, 0, 0
        self.ground = True
        self.down = self.safe = 0                      # how long he still lies there, and how long nothing can hit him
        self.late = 0                                  # how long ago he had ground under his feet
        self.flung = 0                                 # how long he can't steer
        self.floor = FLOOR                             # what's under his feet right here

    def jump(self):
        if self.down > 0 or self.late > 0.08:
            return False
        self.vy, self.ground, self.late = -self.JUMP, False, 1
        return True

    def bounce(self, high, vy=0):
        """Something threw him up. He never flies out of the picture."""
        self.vy = -min(vy or (640 if high else 500), math.sqrt(2700 * max(30, self.y - 78)))
        self.ground, self.late = False, 1

    def trip(self, side):
        self.down, self.safe, self.vx = self.SLIDE, self.SLIDE + 1.5, 230 * side

    def step(self, dt, way, high):
        """One step to the left or the right. True when he comes down on the floor."""
        self.safe -= dt
        self.down -= dt
        self.flung -= dt
        if self.down > 0:
            self.vx -= self.vx * 2.5 * dt
        elif self.flung <= 0:
            most = self.SPEED / 0.09 * dt
            self.vx += min(max(way * self.SPEED - self.vx, -most), most)
        self.x = min(max(self.x + self.vx * dt, LEFT), RIGHT)
        if self.ground and self.y > self.floor - 6:
            self.y, self.late = self.floor, 0
            return False
        self.ground = False
        self.late += dt
        # up it's slower than down, and with the key let go he doesn't get as high
        self.vy += (1900 if self.vy > 0 else 1350 if high or self.vy < -500 else 3000) * dt
        self.y += self.vy * dt
        if self.y < self.floor:
            return False
        self.y, self.vy, self.ground, self.late = self.floor, 0, True, 0
        return True

    def meets(self, stone):
        """How the two touch: "on" when he comes down on it, "beside" or None. Coming down counts from a little further away."""
        falls = not self.ground and self.vy > 0
        beside = max(abs(self.x - stone.x) - (17 if falls else 12), 0)
        over = stone.y - min(max(stone.y, self.y - 58), self.y)
        if beside * beside + over * over > (stone.r * (0.96 if falls else 0.84 if stone.prime else 0.72)) ** 2:
            return None
        # a prime he may also grab out of the air from the side, so only the top of it counts there
        return "on" if falls and self.y < stone.y + stone.r * (-0.3 if stone.prime else 0.6) else "beside"

    def runs_to(self, stone):
        """True when he's on his feet and on his way to it."""
        return self.ground and self.vx * (stone.x - self.x) > 0 and abs(self.vx) > 60

    def runs_into(self, stone):
        """The two come at each other fast, and that's when it knocks him over."""
        side = 1 if stone.x > self.x else -1
        return self.ground and self.vx * side > 130 and (self.vx - stone.vx) * side > 300

    def drawn_to(self, stones, dt, pull=130):
        """While he falls, what breaks pulls him a little, so he lands on what he was aiming for. With the mouse it pulls harder."""
        if self.ground or self.vy < 0:
            return
        near = [s for s in stones if not s.prime and abs(s.x - self.x) < s.r + 46 + (pull - 130) / 3 and s.y > self.y - 10]
        if near:
            far = min([s.x - self.x for s in near], key=abs)
            self.x += min(max(far * 5 * pull / 130, -pull), pull) * dt
