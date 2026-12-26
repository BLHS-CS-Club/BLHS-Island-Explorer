"""The floor. He jumps on the beat, and every press while he's in the air is one more flip."""
import math

from minigame import Actor, Box

from hall import LATE, LOW

FLIP = 0.4                                            # seconds for one flip
MEANT, ON = 0.13, 0.17                                 # a press this short before he lands is for the next jump, and how late it still counts
SHORT = 85                                             # how many degrees of the last flip can be missing when he lands
HIGH = {1: 26, 2: 70, 3: 118, 4: 162}                  # how high a jump goes that takes so many beats
PASS, REST = 9, 3                                      # beats across the floor, and beats to breathe


class Floor:
    """Thor on the floor. state is what he does: rests, air or sits. A beat is the same for him, the music and everybody who claps."""

    def __init__(self, game, thor, left=92, right=548, y=262):
        self.game, self.thor, self.y, self.x, self.way = game, thor, y, left, 1
        self.step = (right - left) / PASS
        self.beat, self.tempo, self.starts, self.passes, self.easy = 0, 100, 4, 0, True
        self.state, self.jumps, self.flips, self.turn, self.z, self.total, self.falls = "rests", 0, 0, 0, 0, 0, 0
        self.start, self.long, self.better, self.left, self.wish, self.hit = 0, 2, 3, PASS, False, True
        self.landed, self.sat, self.ordered, self.across = None, None, None, None
        self.dots = [Box(0, 0, 5, 5, "#ffffff", line="#171a22", layer="air", alpha=0) for _ in range(16)]
        self.spot = Actor("floor_spot", left, y + 8, layer="floor", shadow=False)
        self.ring = Actor("floor_spot", left, y + 8, layer="floor", shadow=False)

    def remove(self):
        for thing in self.dots + [self.spot, self.ring]:
            thing.remove()

    @property
    def per(self):
        return 60 / self.tempo

    def until(self):
        """Seconds until his feet are on the floor again."""
        return ((self.start + self.long if self.state == "air" else self.starts) - self.beat) * self.per

    def room(self):
        """Seconds that are left once all the flips he asked for are done."""
        return self.until() - (self.flips * 360 - self.turn) / 360 * FLIP

    def press(self):
        """On the beat it's a higher jump, and in the air it's one more flip."""
        left = self.until()
        if self.state == "sits":
            return
        if self.state == "air" and not self.hit and (self.beat - self.start) * self.per < ON + LATE:
            self.hit, self.long = True, self.better                   # a little late, so he goes up now
            self.up()
        elif left < MEANT:
            self.wish = True
        elif self.state == "air" and (self.room() > FLIP or not self.easy):
            self.flips += 1
            self.ordered(self.flips)

    def up(self):
        self.game.sound("whoosh")
        self.game.burst("dust", (self.x, self.y), 4 + 2 * self.long)

    # ---- what he does

    def update(self, dt):
        self.beat += dt * self.tempo / 60
        getattr(self, self.state)(dt)
        self.show_way()

    def rests(self, dt):
        """He stands in the corner until the music gets there, and hops with it."""
        self.z = 5 * abs(math.sin(math.pi * self.beat))
        fresh = self.passes and self.starts - self.beat > REST - 1.2
        self.thor.be(self.x, self.y - LOW["swing" if fresh else None] - self.z, 0, "swing" if fresh else None, self.way)
        if self.beat >= self.starts:
            self.left, self.hit = PASS, False
            self.jump(1, 2)

    def jump(self, last, least=1):
        """last is how many beats the one before it took. On the beat it's one more, and off the beat it's only a hop."""
        self.jumps += 1
        self.hit, self.wish = self.wish, False
        self.better = min(max(3, last + 1), 4, self.left)
        self.start, self.state, self.flips, self.turn, self.from_x = self.starts + PASS - self.left, "air", 0, 0, self.x
        self.long = self.better if self.hit else min(2 if self.easy else least, self.left)
        self.up()

    def air(self, dt):
        wants = self.flips * 360
        self.turn = min(wants, self.turn + 360 / FLIP * dt)
        k = min(1, (self.beat - self.start) / self.long)
        self.z += (4 * HIGH[self.long] * k * (1 - k) - self.z) * min(1, dt * 22)
        self.x = self.from_x + self.way * self.step * k * self.long
        pose = "tuck" if self.turn < wants else "swing"
        self.thor.be(self.x, self.y - LOW["swing"] - self.z, self.way * self.turn, pose, self.way)
        if k == 1:
            self.comes_down()

    def comes_down(self):
        self.left -= self.long
        if self.flips * 360 - self.turn > SHORT:
            self.state, self.wish, self.at = "sits", False, self.beat
            self.left -= 2
            self.falls += 1
            return self.sat(self.flips)
        self.total += self.flips
        self.landed(self.flips, self.wish)
        if self.left > 0:
            self.jump(self.long)
        else:
            self.end_of_pass()

    def sits(self, dt):
        """One too many. He comes down on the seat of his pants and slides."""
        t = (self.beat - self.at) / 2
        self.x += self.way * 60 * max(0, 0.6 - t) * dt
        self.x = max(60, min(580, self.x))
        self.z = 40 * t * (1 - t) if t > 0.8 else 0
        self.thor.be(self.x, self.y - 21, -self.way * 40, "tuck", self.way)
        if t >= 1:
            if self.left > 0:
                self.jump(1, 2)
            else:
                self.end_of_pass()

    def end_of_pass(self):
        self.way, self.passes, self.state = -self.way, self.passes + 1, "rests"
        self.starts += PASS + REST
        self.wish = False
        self.across(self.passes)

    # ---- what shows him when

    def show_way(self):
        """The dots are the way down. The yellow part is flips he asked for, and red means that's more than he has time for."""
        flying, left = self.state == "air", self.until()
        busy = left - self.room() if flying else 0
        for i, dot in enumerate(self.dots):
            k = (i + 1) / 4 / self.long
            later = (self.start + (i + 1) / 4 - self.beat) * self.per
            dot.alpha = 0
            if flying and k <= 1 and later > 0.04:
                dot.x, dot.y = self.from_x + self.way * self.step * k * self.long, self.y - LOW["swing"] - 4 * HIGH[self.long] * k * (1 - k)
                dot.alpha, dot.color = (1, "#ff5a4a") if busy > left + 0.08 else (1, "#ffd23f") if later < busy else (0.65, "#ffffff")
        x = self.from_x + self.way * self.step * self.long if flying else self.x
        soon = self.state != "sits" and left < 1.3
        self.spot.x = self.ring.x = x
        self.spot.alpha, self.ring.alpha = 0.9 if soon else 0, 0.8 if soon else 0
        self.ring.scale = 1 + 1.5 * max(0, left)
