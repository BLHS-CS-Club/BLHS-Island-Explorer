"""The moment all of Art Club's games are about: it was only wet paint, and now it's a painting."""
import math
import random

from minigame import Actor


def spray(game, x, y, color, count=8, far=48, high=34, size=1):
    """Drops of paint that fly off to all sides."""
    for n in range(count):
        way = (n + random.random()) * 6.283 / count
        off = far * random.uniform(0.6, 1.25)
        drop = Actor("drop_white", x, y, tint=color, joint="middle", layer="air", shadow=False,
                     angle=math.degrees(way) + 90, scale=size * random.uniform(0.6, 1.2))
        drop.toss(x + math.cos(way) * off, y + math.sin(way) * off * 0.7 + 12, 0.5, high)
        game.after(0.5, drop.remove)


def becomes(game, thing, color, big=None, size=1, drops=8):
    """The painted picture is there: white for a blink, a bit too big, and then it settles.

    big(1.15) makes it that much bigger. Leave it out when nothing else looks after its size."""
    def grow(k):
        thing.scale = size * k
    grow = big or grow
    thing.flash("#ffffff")
    game.sound("right")
    spray(game, thing.x, thing.y - thing.z, color, drops)
    for n in range(1, 8):
        grow(0.8 + 0.05 * n)
        yield
    for n in range(1, 11):
        grow(1.15 - 0.015 * n)
        yield
