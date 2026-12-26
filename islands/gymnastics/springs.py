"""The floor with springs under it. It throws him up by itself, always for a whole number of beats, and up there he rolls up and opens again."""
import math

from minigame import Actor

LOW = {"swing": 36, "tuck": 21, "balance": 42, "cheers": 39, "sits": 33, None: 34}      # how far his feet are from his middle in every pose
DIP = 0.22                                             # how much of the first beat the springs take to go down and up again
PULL = 444                                             # how fast he falls
QUICK = 0.5                                            # the first flip can be this much of a beat and not shorter
LATE = 0.075                                           # the screen and the keys are this many seconds late, and that's not his fault
BACK, ON = 85, 230                                     # less than BACK past his feet he turns back, more than that he goes on turning, ON degrees a second
GOOD, CROOKED = 52, 115                                 # this many degrees can be missing when he comes down


class Gymnast(Actor):
    """Thor. be() puts his middle somewhere, and he turns around it."""

    def __init__(self, x, y, depth):
        Actor.__init__(self, "thor", x, depth, joint="bottom", face="south", shadow=False)
        self.be(x, y - LOW[None])

    def be(self, x, y, angle=0, pose=None, way=1):
        if pose:
            self.play(pose, 0.07, stay=True)
        elif self.playing:
            self.stop()
        turned, low = math.radians(angle), LOW[pose]
        self.mx, self.my, self.angle, self.flip = x, y, angle, way < 0
        self.x = x - low * math.sin(turned)
        self.z = self.y - y - low * math.cos(turned)


class Springs:
    """state is "air" from one landing to the next one, "sits", or "stands" while the floor waits. landed(how, flips) says how many beats come next."""

    def __init__(self, x, landed, flipped, left=34, right=606, speed=182):
        self.x, self.vx, self.left, self.right, self.speed = x, 0, left, right, speed
        self.landed, self.flipped = landed, flipped
        self.beat, self.tempo, self.start, self.long, self.state = 0, 96, 0, 2, "air"
        self.h, self.dip, self.turn, self.rolled, self.fresh, self.way = 0, 0, 0, False, True, 1
        self.whole, self.done, self.fast, self.wobbles, self.jumps, self.deep, self.told, self.did = 1, 0, 360, False, 0, 0, 0, 0
        self.target = 0                                # this many degrees and he's on his feet again
        self.glad = None                               # only for the end: True and he jumps for joy, False and he sits there first

    @property
    def per(self):
        return 60 / self.tempo

    @property
    def since(self):
        """Beats since he was on the floor."""
        return self.beat - self.start

    def until(self):
        """Seconds until he's on the floor again."""
        return (self.start + self.long - self.beat) * self.per

    def high(self, since=None):
        """How high he is so many beats after the floor threw him."""
        k = ((self.since if since is None else since) - DIP) / (self.long - DIP)
        return 4 * PULL * ((self.long - DIP) * self.per) ** 2 / 8 * k * (1 - k) if 0 < k < 1 else 0

    def update(self, dt, way, hold):
        """way is where he steers, from -1 to 1."""
        self.beat += dt * self.tempo / 60
        if self.since >= self.long:
            self.comes_down()
        self.dip = 9 * min(1.6, 0.5 + self.long / 5) * math.sin(math.pi * self.since / DIP) if self.since < DIP else 0
        if not hold:
            self.fresh = True
        if self.state == "stands":
            self.vx, self.h, self.dip = 0, 24 * abs(math.sin(math.pi * self.beat)) if self.glad else 0, self.deep
        elif self.state == "sits":
            self.vx *= max(0, 1 - 2.6 * dt)
            k = (self.since - self.long + 0.7) / 0.7
            self.h = 4 * 26 * k * (1 - k) if k > 0 else 0
        else:
            want = way * self.speed if self.since > DIP else 0
            self.vx += (want - self.vx) * min(1, dt * (11 if want else 7))
            self.h = self.high()
            self.turns(dt, hold)
        self.x = max(self.left, min(self.right, self.x + self.vx * dt))

    def turns(self, dt, hold):
        """Rolled up it's one flip on every beat, so whoever lets go on the beat is always the right way up."""
        since = self.since
        if not self.turn:
            self.way = -1 if self.vx < -20 else 1 if self.vx > 20 else self.way
        rolls = hold and self.fresh and since > DIP + 0.06
        if rolls:
            if not self.rolled:
                self.whole = int(self.turn // 360) + 1
                left = 360 * self.whole - self.turn
                self.done = math.ceil((since + left / 360 * QUICK) * 2 - 0.02) / 2
                self.fast = left / (self.done - since)
            while since >= self.done:
                self.tell(self.whole)
                self.whole, self.done, self.fast = self.whole + 1, self.done + 1, 360
            self.turn = 360 * self.whole - (self.done - since) * self.fast
        else:
            if self.rolled:
                self.opens(self.turn - self.fast * LATE / self.per)      # he let go a moment before the game heard about it
            if self.turn > self.target:
                self.turn = max(self.target, self.turn - 330 * dt)
            elif self.turn < self.target:
                self.turn = min(self.target, self.turn + ON * dt)
                if self.turn == self.target:
                    self.tell(self.target // 360)
        self.rolled = rolls

    def opens(self, turn):
        """He stretches. Just past his feet he turns back to them, and otherwise he goes on to the next time they're down."""
        whole = int(turn // 360)
        self.target = 360 * (whole if turn - 360 * whole <= BACK else whole + 1)
        self.rolled = False

    def tell(self, flip):
        if flip > self.told:
            self.told = flip
            self.flipped(flip)

    def missing(self):
        """How many flips he has, and how many degrees he's away from standing."""
        if self.rolled:
            return int(self.turn // 360), 360
        return self.target // 360, abs(self.target - self.turn)

    def comes_down(self):
        flips, miss = self.missing()
        self.did = flips                               # also when he sits down
        if self.state != "air":
            how, flips = "up", 0
        elif self.rolled or miss > CROOKED:
            how, flips = "sits", 0
        else:
            how = "crooked" if miss > GOOD else "good"
        self.start += self.long
        self.jumps += 1
        self.turn, self.target, self.rolled, self.wobbles, self.told = 0, 0, False, how == "crooked", 0
        if how == "sits":
            self.fresh = False
        self.state = "sits" if how == "sits" else "air"
        self.long = 2
        self.long = self.landed(how, flips) or 2

    def pose(self):
        """Which picture he is right now, and how far it's turned."""
        since, left = self.since, self.long - self.since
        if self.state == "stands":
            return None if self.glad is None else "cheers" if self.glad else "sits", 0
        if self.state == "sits":
            return ("cheers", 0) if left < 0.6 else ("sits", 9 * math.sin(since * 11) * max(0, 1 - since))
        if self.rolled:
            return "tuck", self.way * self.turn
        over = self.turn % 360
        if over:
            return ("swing" if min(over, 360 - over) < 62 else "tuck"), self.way * self.turn
        if self.wobbles and since < 1.2 and self.turn == 0:
            return "balance", 15 * math.sin(since * 15)
        if self.turn or since < 0.75 or left < 0.6 or self.long < 3:
            return "cheers", self.vx * 0.05
        return "balance", self.vx * 0.06

    def show(self, thor, y):
        """Puts him there. y is where the floor is on the screen right now."""
        pose, angle = self.pose()
        flat = pose in ("cheers", "balance", "sits", None)
        up = LOW[pose] if flat else 36
        thor.be(self.x, y + self.dip - self.h - up, angle, pose, self.way if not flat else 1 if pose != "balance" or math.sin(self.since * 15) > 0 else -1)
