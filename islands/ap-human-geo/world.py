"""The map on the screen: where a place is on it, how far it is between two spots, and which country is where."""
import math

from borders import NAMES, ROWS, SIGNS

# where the bottom middle of the postcard lies on the map, and how big it is
CARD_X = 106
CARD_Y = 299
WIDE = 192
TALL = 128

# how many pixels one degree is
DEGREE = 560 / 360
# where 170 degrees west and the equator are on the screen
WEST = 72
EQUATOR = 165
# where the first letter of the borders is
LEFT = -24
TOP = -12


def spot(lat, lon):
    """Where a place is on the screen. The farther from the equator, the more the map stretches, like in class."""
    if lon < -170:
        lon += 360
    up = math.degrees(1.25 * math.log(math.tan(math.pi / 4 + 0.4 * math.radians(lat))))
    return WEST + (lon + 170) * DEGREE, EQUATOR - up * DEGREE


def on_earth(x, y):
    """The other way round: the latitude and longitude of a spot on the screen."""
    up = math.radians((EQUATOR - y) / DEGREE)
    lat = math.degrees((math.atan(math.exp(up / 1.25)) - math.pi / 4) / 0.4)
    return lat, (x - WEST) / DEGREE - 170


def miles(a, b):
    """How many miles it is from one spot on the screen to another, going round the earth."""
    lat1, lon1 = [math.radians(n) for n in on_earth(*a)]
    lat2, lon2 = [math.radians(n) for n in on_earth(*b)]
    bend = math.sin(lat1) * math.sin(lat2) + math.cos(lat1) * math.cos(lat2) * math.cos(lon2 - lon1)
    return 3959 * math.acos(max(-1, min(1, bend)))


def country(x, y):
    """The country a spot is in and the continent it's on. Both are empty in the sea."""
    row = int(y) - TOP
    if not 0 <= row < len(ROWS):
        return "", ""
    line = ROWS[row]
    end = LEFT
    # every three letters are a country and how many pixels wide it is there
    for i in range(0, len(line), 3):
        end += SIGNS.index(line[i + 2])
        if x < end:
            number = SIGNS.index(line[i]) * len(SIGNS) + SIGNS.index(line[i + 1])
            if number:
                name, continent = NAMES[number - 1].split(", ")
                return name, continent
            break
    return "", ""


def nearest(x, y):
    """The country there, or the closest one when the spot is just off the coast."""
    for far in (0, 2, 4, 7, 10):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (0.7, 0.7), (-0.7, 0.7), (0.7, -0.7), (-0.7, -0.7)):
            found = country(x + dx * far, y + dy * far)
            if found[0]:
                return found
    return "", ""


def called(land):
    """The way you say it in a sentence."""
    return "the " + land if land in ("United States", "United Kingdom", "Netherlands", "Philippines") else land


def on_card(x, y):
    """The postcard lies on the map, so nothing can go under it."""
    return x < CARD_X + WIDE / 2 + 4 and y > CARD_Y - TALL - 2


def with_comma(n):
    """1234 is "1,234"."""
    return "%d,%03d" % (n // 1000, n % 1000) if n >= 1000 else str(n)
