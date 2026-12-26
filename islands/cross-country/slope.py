"""The farm the first race goes through: the ground with its hill, and everything that goes by further away and closer.

far is how many pixels somebody has run. The ground is one long row of pieces, and each one starts as high as the last one ended.
The view climbs along with him, so the trail stays in the middle of the screen, and what's far away sinks a little."""
from minigame import Actor, clamp

WIDE = 640                                             # every picture that goes by is this wide and starts over
STEP, DROP = 0.13, 0.17                                # how steep it goes up, and how steep it goes down behind it
LONG = WIDE // 2                                       # a bend is this long, a straight piece is twice that
EDGE, TALL = 40, 268                                   # this much of the ground is over the trail, and it's this tall altogether
UPPER = 186                                            # where the trail starts on the screen when it's flat
LOOK = 330                                             # the view is as high as the trail is here, seen from its left edge


def bend(a, b):
    """How high it is after x pixels when it's as steep as a in the beginning and as steep as b at the end."""
    return lambda x: a * x + (b - a) * x * x / (2 * LONG)


# how long a piece is and how high it goes
PIECES = {
    "farm_flat": (WIDE, lambda x: 0), "farm_flat_b": (WIDE, lambda x: 0),
    "farm_up_1": (LONG, bend(0, STEP)), "farm_up_2": (WIDE, lambda x: STEP * x), "farm_up_3": (LONG, bend(STEP, 0)),
    "farm_down_1": (LONG, bend(0, -DROP)), "farm_down_2": (WIDE, lambda x: -DROP * x), "farm_down_3": (LONG, bend(-DROP, 0)),
}
UP = ["farm_up_1"] + ["farm_up_2"] * 2 + ["farm_up_3"]
DOWN = ["farm_down_1"] + ["farm_down_2"] * 6 + ["farm_down_3"]


class Hills:
    """The trail. hills.at(far) says how high it is there, and show() puts the pieces on the screen that he can see."""

    def __init__(self, names, start):
        self.line, x, up = [], start, 0
        for name in names:
            long, high = PIECES[name]
            self.line.append((x, long, name, up, high))
            x, up = x + long, up + high(long)
        self.last, self.seen = 0, {}

    def piece(self, far):
        """Which one is there. Everybody asks for nearly the same place, so it starts with the last answer."""
        i, line = self.last, self.line
        while i > 0 and far < line[i][0]:
            i -= 1
        while i < len(line) - 1 and far >= line[i][0] + line[i][1]:
            i += 1
        self.last = i
        return i

    def at(self, far):
        x, long, name, up, high = self.line[self.piece(far)]
        return up + high(clamp(far - x, 0, long))

    def show(self, camera, view):
        first, last = self.piece(camera - 40), self.piece(camera + 700)
        for i in list(self.seen):
            if not first <= i <= last:
                self.seen.pop(i).remove()
        for i in range(first, last + 1):
            x, long, name, up, high = self.line[i]
            if i not in self.seen:
                self.seen[i] = Actor(name, x + long / 2, 0, layer="floor", shadow=False)
            self.seen[i].y = UPPER - EDGE + TALL - up - min(0, high(long)) + view


class Layer:
    """A picture that goes by further away or closer than the trail, and starts over. k is how much of the way it moves."""

    def __init__(self, picture, low, k, layer="floor", **more):
        self.low, self.k = low, k
        self.three = [Actor(picture, 0, low, layer=layer, shadow=False, **more) for i in range(3)]

    def show(self, camera, down=0, names=None):
        """names is for a picture that isn't the same everywhere: it gets the number of the piece and gives back which one goes there."""
        gone = camera * self.k - 30
        for i, one in enumerate(self.three):
            one.x, one.y = camera - 30 - gone % WIDE + WIDE * i + WIDE / 2, self.low + down
            if names:
                one.number = int(gone // WIDE) + i
                one.picture = names(one.number)
