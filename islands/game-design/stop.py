"""The stop. He holds E, the whole game stands still in the middle of a jump, and he pulls on one thing in it."""
from minigame import Actor, Line, Words, clamp

GOLD = "#ffd257"
GREEN = "#66f2d2"
ARROWS = {"x": ("left", "right"), "y": ("down", "up")}


class Handle:
    """What he can pull on right now: a number, and what it does to the world.

    axis is "x" or "y", spot() is where its sign hangs, put(value) changes the world, and text(value) is the sign.
    """

    # how much faster it gets while he holds the arrow
    grows = 5
    # good() is True when he could stop here. then the sign tells him to let go as soon as he leaves the arrows alone
    good = None

    def __init__(self, value, low, high, axis, spot, put, text, tap=4, fast=240, px=1, flips=False, needed=None, right=None, can=None, sticks=None):
        self.value = value
        self.first = value
        self.low = low
        self.high = high
        self.axis = axis
        self.spot = spot
        self.put = put
        self.text = text
        self.tap = tap
        self.fast = fast
        self.px = px
        self.flips = flips
        # needed() is True when nothing works before he pulls on it, and then the sign says so
        self.needed = needed or (lambda: False)
        # right() is a value that works, for somebody who has missed it four times
        self.right = right or (lambda: value)
        # can() is False when pulling on it wouldn't help him any more
        self.can = can or (lambda: True)
        # sticks() is True as soon as it's good, and then it stops there and the sign says he can let go
        self.sticks = sticks or (lambda: False)

    def move(self, by):
        now = clamp(self.value + by, self.low, self.high)
        if now != self.value:
            self.value = now
            self.put(now)
            return True


class Stop:
    """flow is how fast the world goes: 1, and 0 while he holds E."""

    def __init__(self, game):
        self.game = game
        self.flow = 1
        self.lazy = 1
        self.on = False
        self.mouse = None
        self.handle = None
        self.stale = set()
        self.long = 0
        self.held = 0
        self.ticks = 0
        # how long he has left the arrows alone
        self.quiet = 0
        self.pulls = 0
        # how long he can hold it, None is as long as he wants
        self.limit = None
        # how fast the world may still go when he stops it. somebody who falls stops before it's too late
        self.brakes = lambda: 1
        self.tired = False
        self.stuck = False
        # the arrows he was still pulling with when the yellow bar was empty. they don't make him run before he lets go of them
        self.late = set()
        self.stood = 0
        self.told = False
        # what the line on top says again when he lets go, after it was about the yellow bar
        self.line = None
        self.rest = Line([], GOLD, 3)
        self.rest_says = Words("time left", -60, -60, size=1, color=GOLD, plate=True, alpha=0)
        self.moved = False
        self.left = None
        self.sign = Words("", 320, -60, size=2, plate=True, alpha=0)
        self.lights = [Actor(None, -200, 0, shines=0) for i in range(3)]
        self.dots = [Line([], GOLD, 4) for i in range(4)]

    def press(self, key):
        """A tap on an arrow is one small step. True when the arrow was for this and not for his legs."""
        if self.on and key in ("left", "right", "up", "down"):
            self.stale.discard(key)
            self._pull(key, self.handle.tap)
            self.long = self.quiet = 0
            return True
        return self.on

    def click(self, x, y):
        """He took the thing itself with the mouse."""
        if self.handle and not self.on:
            sx, sy = self.handle.spot()
            if abs(x - sx) < 96 and -50 < y - sy < 80:
                self.mouse = (x, y)
                return True
        return False

    def _pull(self, key, by):
        less, more = ARROWS[self.handle.axis]
        way = (key == more) - (key == less)
        if self.handle.flips:
            way = -way
        if way and self.handle.move(way * by):
            self.moved = True
            return True

    def step(self, dt):
        game, h = self.game, self.handle
        if not game.mouse_down:
            self.mouse = None
        if self.late:
            # only as long as he's in the air and until he has looked where he is, or whoever keeps holding it would stand there forever
            self.stood = self.stood + dt if game.legs.on else 0
            self.late = {key for key in self.late if game.held(key) and self.stood < 0.5}
        wants = bool(h) and (game.held("e") or self.mouse is not None) and (self.on or game.can_stop()) and not self.tired
        if not (game.held("e") or self.mouse):
            self.tired = False
        if wants and not self.on:
            self.begin()
        elif self.on and not wants:
            self.end()
        goal = 0 if self.on else self.lazy
        self.flow += (goal - self.flow) * min(1, dt * (18 if goal < self.flow else 9))
        if abs(goal - self.flow) < 0.03:
            self.flow = goal
        if self.on and self.flow:
            self.flow = min(self.flow, self.brakes())
        if self.on:
            self.held += dt
            if self.limit and self.held > self.limit:
                self.tired = True
                self.late = {key for key in ("left", "right", "up", "down") if game.held(key)}
                game.float("Time's up", game.thor, "bad")
            self.ticks += dt
            if self.ticks > 0.5:
                self.ticks = 0
                game.sound("tap")
            # an arrow he was still running with doesn't count, unless he keeps holding it
            self.stale = {key for key in self.stale if game.held(key)} if self.held < 0.7 else set()
            down = [key for key in ("left", "right", "up", "down") if game.held(key) and key not in self.stale]
            self.long = self.long + dt if down else 0
            self.quiet = 0 if down or self.mouse else self.quiet + dt
            if not h.sticks():
                # he has to let go of the arrow once before it goes on
                self.stuck = self.stuck and bool(down)
            elif not self.stuck and self.moved:
                self.stuck = True
                game.sound("pop")
            if self.long > 0.16 and not self.stuck:
                for key in down:
                    self._pull(key, min(self.handle.fast, self.handle.tap * 10 * (1 + self.handle.grows * self.long)) * dt)
            if self.mouse and game.mouse:
                x, y = game.mouse
                far = x - self.mouse[0] if h.axis == "x" else self.mouse[1] - y
                if abs(far) >= h.px:
                    if h.flips:
                        far = -far
                    if h.move(far / h.px):
                        self.moved = True
                    self.mouse = (x, y)
        self.signs()

    def begin(self):
        self.on = True
        self.moved = False
        self.held = self.long = self.ticks = self.quiet = 0
        self.stuck = False
        self.stale = {key for key in ("left", "right", "up", "down") if self.game.held(key)}
        self.game.sound("tap")
        if self.limit and not self.told:
            self.told = True
            self.game.call("Pull it before the yellow bar is empty.")
        self.game.stopped(True)

    def end(self):
        self.on = False
        self.mouse = None
        if self.moved:
            self.pulls += 1
        if self.told and self.line:
            self.game.call(self.line)
            self.line = None
        self.game.stopped(False)

    def signs(self):
        """The sign on the thing: what it is, its number and the arrows, or which key stops everything."""
        h, sign = self.handle, self.sign
        if self.on:
            x, y = h.spot()
            less, more = ARROWS[h.axis]
            if h.flips:
                less, more = more, less
            ends = ("[left]", "[right]") if h.axis == "x" else ("[down]", "[up]")
            sign.text = "%s  %s  %s" % (ends[0], h.text(h.value), ends[1])
            sign.alpha = sign.scale = 1
            if self.stuck and h.sticks() or h.good and h.good() and self.moved and self.quiet > 1.1:
                sign.text = "Good! Let go of [e]"
        elif h and h.needed():
            x, y = h.spot()
            sign.text = "Hold [e]"
            # it's the one key he needs now, so it's always bright and beats a little
            sign.alpha = 1
            sign.scale = 1.1 if self.game.time % 0.6 < 0.16 else 1
        else:
            sign.alpha = self.rest_says.alpha = 0
            self.rest.points = []
            return
        half = 9 * len(sign.text.replace("[left]", "xx").replace("[right]", "xx").replace("[up]", "xx").replace("[down]", "xx").replace("[e]", "xx")) / 2 + 12
        sign.x = clamp(x, half + 6, 634 - half)
        sign.y = clamp(y, 46, 292)
        left = 1 - self.held / self.limit if self.on and self.limit else 0
        self.rest.points = [(round(sign.x - half * left), round(sign.y + 5)), (round(sign.x + half * left), round(sign.y + 5))] if left > 0 else []
        # what the yellow bar is
        self.rest_says.alpha = 1 if left > 0 else 0
        self.rest_says.x, self.rest_says.y = sign.x, sign.y - 36

    def light(self, spots):
        """Where it stays bright while everything stands still."""
        dark = 0.42 if self.on else 0
        if self.game.darkness != dark:
            self.game.darkness = dark
        for i, one in enumerate(self.lights):
            if self.on and i < len(spots) and spots[i]:
                one.x, one.y, one.shines = spots[i]
            else:
                one.shines = 0

    def show(self, ways):
        """The dots, one row for everybody who's in the air: (points, does he land)."""
        for i, line in enumerate(self.dots):
            if i < len(ways) and ways[i]:
                points, lands = ways[i]
                row = []
                for x, y in points:
                    if -20 < x < 660 and y > -20:
                        row += [(round(x) - 1, round(y)), (round(x) + 1, round(y)), None]
                if lands and points:
                    # and right here he comes down
                    x, y = points[-1]
                    row += [(round(x) - 7, round(y)), (round(x) + 7, round(y)), None]
                line.points = row
                line.color = GREEN if lands else GOLD
            elif line.points:
                line.points = []
