"""What goes on out on the water while you look for places: waves, surf on the shores, ships and a fish now and then."""
import math
import random

from borders import OPEN_SEA, SHORES
from minigame import Actor, pictures
from world import country

pictures("waves.png", 80, 32, ["wave-%s-%d" % (kind, i) for kind in "abc" for i in range(6)])
pictures("surf.png", 18, 6, ["surf-%s-%d" % (kind, i) for kind in "abcd" for i in range(3)])
pictures("splash.png", 32, 32, "splash-0 splash-1 splash-2 splash-3 splash-4")


def come_alive(game):
    """Starts all of it."""
    for i in range(9):
        game.run(wave("wave-" + "abc"[i % 3], OPEN_SEA, (0, 1, 2, 3, 4, 5), 0.17, i * 0.35))
    for i in range(26):
        game.run(wave("surf-" + "abcd"[i % 4], SHORES, (0, 1, 2, 2, 1, 0), 0.16, i * 0.07))
    game.run(ship(game, 300, 222, 1, 6))
    game.run(ship(game, 560, 158, -1, 5))
    game.run(fish(game))


def wave(kind, spots, steps, seconds, wait):
    """One wave. It rolls up somewhere, breaks, and does it again in another place."""
    yield wait
    it = Actor(kind + "-0", -100, 0, layer="floor")
    while True:
        it.x, it.y = random.choice(spots)
        it.alpha = 1
        for step in steps:
            it.picture = "%s-%d" % (kind, step)
            yield seconds
        it.alpha = 0
        yield random.random() * 0.8


def ship(game, x, y, way, speed):
    """A small ship that sails until there is land in front of it, and then turns round."""
    it = Actor("ship", x, y, layer="floor", flip=way < 0)
    foam = Actor("surf-a-1", x, y, layer="floor", alpha=0.8)
    while True:
        ahead = it.x + way * 26
        if country(ahead, it.y - 2)[0] or not 215 < ahead < 630:
            way = -way
            it.flip = way < 0
        it.x += way * speed * 0.1
        it.y = y + 1.2 * math.sin(game.time * 1.6 + x)
        it.angle = 2.5 * math.sin(game.time * 1.3 + x)
        foam.x = it.x - way * 13
        foam.y = y + 1
        foam.picture = "surf-a-%d" % (int(game.time * 3) % 3)
        yield 0.1


def fish(game):
    """A fish that jumps out of the water, far enough from the postcard to be a surprise."""
    while True:
        yield 5 + random.random() * 5
        x, y = random.choice([(x, y) for x, y in OPEN_SEA if y < 240])
        it = Actor("fish", x - 14, y, layer="floor", angle=-70)
        game.run(splash(x - 14, y))
        yield it.toss(x + 14, y, 0.7, 30)
        it.remove()
        game.run(splash(x + 14, y))


def splash(x, y):
    """Water that jumps up."""
    it = Actor("splash-0", x, y + 2, layer="floor")
    for i in range(5):
        it.picture = "splash-%d" % i
        yield 0.07
    it.remove()
