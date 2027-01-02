"""The last three holes at state, in numbers. Everything is measured in balls: z is how far down the green, x how far to the side."""
import math

FLAT, EYE = 132, 116                                    # the row of the horizon, and how many rows under it the ball lies
TEE, TOP, STOP = 3.4, 4.4, 0.75                         # how fast a hit makes it, how fast light grass lets it get, and under STOP it lies still
FAST, SLOW = 0.6, 1.35                                  # how quickly light grass makes it faster, and what dark grass takes away in a second
LEAN, HILL, CALM = 560, 300, 3.2                        # what leaning does, what a hill does, and how soon it calms down
EDGE = 300                                              # here the short grass ends on both sides
MOST, ROLLS = 5, 3.6                                    # after so many hits on one hole it doesn't stop any more, and never gets slower than that
WAYS = {16: 74, 17: 58, 18: 58}                         # half as wide as the light way is

# rows of the light way from far to near: (how many rows under the horizon it starts, how high it is)
ROWS, _y = [], 6
for _high in (6, 8, 9, 9, 10, 10, 10, 10, 10, 10, 11, 11, 11, 11, 11, 11, 12):
    ROWS.append((_y, _high))
    _y += _high
FEW = 6                                                 # the first six are far away and have a sheet of their own
LOOP, STEPS = 0.9, 12                                   # so long is the piece of grass that repeats, and in so many pictures it goes by

BIG, LESS, MANY = 1.6, 0.86, 20                         # everything that comes closer is there in 20 sizes
SIZES = [BIG * LESS ** k for k in range(MANY)]

HOLES = [
    {"name": 16, "long": 52, "way": (130, 7.0, 0, 3.0, 0), "hills": [(22, 38, -0.6)], "down": [], "dents": [], "leaves": [], "jets": [], "frog": None},
    {"name": 17, "long": 88, "way": (165, 6.2, 55, 3.4, 1), "hills": [(10, 24, 0.75), (31, 44, -0.9), (56, 66, 0.7)], "down": [(36, 48, 0.5)],
     "dents": [(17, 60), (24, -110), (37, 120), (45, -60), (58, 95), (62, -90)], "leaves": [28, 50], "jets": [], "frog": 70},
    {"name": 18, "long": 126, "way": (185, 5.9, 65, 3.2, 2), "hills": [(8, 22, -0.85), (46, 54, 0.8), (62, 72, -1), (74, 84, 1), (86, 94, -1), (95, 102, 0.9)], "down": [(58, 102, 1)],
     "dents": [(12, 90), (54, -60)], "leaves": [], "jets": [(20, 2.6, 0), (27, 2.6, 0.5), (34, 2.2, 0.2), (41, 2.2, 0.7)], "frog": None},
]


def soft(z, a, b, much, over=3):
    """0 outside of a to b, much in the middle, and in between it comes and goes softly."""
    return much * max(0, min(1, (z - a) / over, (b - z) / over))


def way(hole, z):
    """Where the middle of the light grass is."""
    a, one, b, two, turned = hole["way"]
    much = min(1, max(0, (z - 7) / 8)) * min(1, max(0, (hole["long"] - z) / 9))
    return much * (a * math.sin(z / one + turned) + b * math.sin(z / two))


def hill(hole, z):
    """Which way the green falls there. Under 0 is to the left."""
    return sum(soft(z, a, b, much) for a, b, much in hole["hills"])


def down(hole, z):
    """How much it goes downhill."""
    return sum(soft(z, a, b, much, 4) for a, b, much in hole["down"])
