"""The cat that takes the baton right before the relay. meet is the whole game, from meet.py."""
import math

from minigame import Actor, Words
from runners import HOP, LANES, LINE, STRIDE

# what he runs over: a dot is a paw, and ^ is a hurdle somebody forgot on the track
PATH = "...^..^^..^.^.^^..^.^..^^.^.^^..^.^.^^.^..^.^^.^.^^..^"
# how far ahead of him the cat starts, and how close he has to be to grab it
AHEAD = 260
CLOSE = 40
# how much a good step brings him closer, and how much the cat gets away when he's out of step
GAINS = 15
LOSES = 26
# when he's this close the cat notices him and jumps this far away. it does that twice
NOTICED = (110, 90)
JUMPS = (170, 200)
# after this many seconds the cat gets tired
TIRED = 7


class Cat(Actor):
    """Only its walk is painted, so it hops along when it runs."""

    def __init__(self, x):
        super().__init__("cat", x, LANES[3] - 2)
        self.baton = Actor("baton", x, self.y + 1, shadow=False)
        self.far = 0

    def sit(self, picture="cat"):
        self.picture = picture
        self.z = self.angle = 0

    def run_to(self, x):
        self.far += abs(x - self.x)
        self.x = x
        self.picture = "cat-right"
        self.z = 9 * abs(math.sin(self.far / 26))
        self.angle = -9 * math.cos(self.far / 26)

    def carry(self):
        """The baton is in its mouth."""
        if self.baton:
            runs = self.picture == "cat-right"
            self.baton.x, self.baton.z = self.x + (13 if runs else 6), self.z + (15 if runs else 12)


def cat_chase(meet):
    yield from meet.next_up()
    cat = meet.cat = Cat(LINE + 170)
    for r in meet.others:
        r.alpha = 0
    mate = meet.others[1]
    mate.alpha = 1
    mate.x = LINE - 70
    mate.say("Where's our baton?", 2)
    yield 1.1
    cat.hop(10)
    meet.call("That cat has our baton!", "Catch it before the relay starts.")
    meet.in_lanes = (3,)
    meet.hurdles = [LINE + STRIDE * n + HOP / 2 for n, what in enumerate(PATH) if what == "^"]
    meet.set_off([(LINE + STRIDE * n, "jump" if what == "^" else "paw") for n, what in enumerate(PATH)])
    meet.end = LINE + 99999
    meet.top = 350
    meet.pressed = None
    meet.tell("Press", "key", "to run")
    yield meet.until(lambda: meet.pressed, 2.5)
    meet.go()
    meet.step_on()
    yield from follow(meet, cat)
    # it wanted to play the whole time
    meet.doing = "done"
    meet.put_away()
    meet.sound("purr")
    meet.burst("hearts", (cat.x, cat.y - 30), 8)
    meet.float("Got it!", meet.thor, "good")
    cat.sit("cat-blink")
    cat.baton, meet.baton = None, cat.baton
    meet.call("You got the baton back!", "I think it just wanted to play.")
    meet.roar(2)
    yield meet.until(lambda: meet.v < 60, 0.9)
    yield from meet.proud(True, 1.4)
    meet.top = 395
    yield from meet.go_dark()
    meet.in_lanes = range(4)
    meet.baton.remove()
    meet.baton = None


def follow(meet, cat):
    """The cat stays ahead of him, and every step on time brings him a little closer."""
    ahead = want = cat.x - meet.thor.x
    sign = Words("Catch it!", cat.x, 160, size=2, layer="air", plate=True)
    right, wrong = meet.right, meet.missed
    began = meet.time
    tricks = 0
    while ahead > CLOSE:
        want -= GAINS * (meet.right - right)
        want += LOSES * (meet.missed - wrong)
        right, wrong = meet.right, meet.missed
        if meet.time - began > TIRED:
            want -= 60 * meet.dt
        if tricks < 2 and ahead < NOTICED[tricks]:
            want = ahead + JUMPS[tricks]
            cat.say("!", 0.8)
            meet.sound("whoosh")
            meet.burst("dust", (cat.x, cat.y), 8)
            meet.call(*(("So close!", "It saw you coming."), ("Again!", "It thinks this is a game."))[tricks])
            tricks += 1
        # it never gets so far away that he can't see it
        want = min(want, 330)
        ahead += (want - ahead) * 4 * meet.dt
        cat.run_to(meet.thor.x + ahead)
        cat.carry()
        sign.x, sign.y = cat.x + 6, cat.y - 52
        yield
    sign.remove()
