"""The paper plane. It flies from his pin to the right place and counts the miles, and at the end it flies the whole trip."""
import math

from minigame import Actor, Words, clamp
from world import CARD_X, CARD_Y, TALL, WIDE, with_comma


def fly(game, a, b, far):
    """A paper plane flies from his pin to the right place, and counts the miles."""
    dx = b[0] - a[0]
    dy = b[1] - a[1]
    long = max(1, math.sqrt(dx * dx + dy * dy))
    plane = Actor("plane", a[0], a[1], layer="air")
    # the picture points up and to the right
    plane.angle = math.degrees(math.atan2(dy, dx)) + 35
    count = Words("", a[0], a[1] - 30, layer="air", plate=True)
    game.litter.append(count)
    game.count = count
    game.sound("whoosh")
    seconds = clamp(long / 260, 0.35, 1.5)
    since = game.time
    dots = 0
    k = 0
    while k < 1:
        k = min(1, (game.time - since) / seconds)
        plane.x = a[0] + dx * k
        plane.y = a[1] + dy * k
        plane.z = 6 + 14 * math.sin(k * math.pi)
        while dots < int(k * long / 9):
            i = (dots + 0.5) * 9 / long
            game.litter.append(Actor("dot", a[0] + dx * i, a[1] + dy * i + 2, layer="floor"))
            dots += 1
        count.text = with_comma(int(far * k)) + " miles off"
        count.x = clamp(plane.x, 50, 590)
        count.y = max(22, plane.y - 34)
        yield
    # half way along, so it doesn't cover the gold pin
    count.x = clamp((a[0] + b[0]) / 2, 50, 590)
    middle = (a[1] + b[1]) / 2
    count.y = max(60, middle + 22) if middle < 230 else middle - 40
    if count.y > CARD_Y - TALL - 8:
        # next to the postcard and not over its edge
        count.x = max(count.x, CARD_X + WIDE / 2 + 38)
    plane.remove()


def whole_trip(game):
    """The plane flies the whole trip once more, and then it's home."""
    game.call("That's all of them.", None, 6)
    at = (game.thor.x, game.thor.y - 60)
    plane = Actor("plane", *at, layer="front")
    for title, there, gold in game.found:
        dx = there[0] - at[0]
        dy = there[1] - at[1]
        long = math.sqrt(dx * dx + dy * dy)
        plane.angle = math.degrees(math.atan2(dy, dx)) + 35
        for i in range(int(long / 12)):
            k = (i + 0.5) * 12 / long
            game.run(dot_on_the_way(at[0] + dx * k, at[1] + dy * k, k * 0.5))
        game.sound("whoosh")
        yield plane.glide(there[0], there[1] - 10, 0.5)
        game.sound("pick")
        gold.hop(14)
        game.burst("stars", gold, 6)
        at = there
    plane.angle = math.degrees(math.atan2(game.thor.y - 60 - at[1], game.thor.x - at[0])) + 35
    yield plane.glide(game.thor.x, game.thor.y - 50, 0.6)
    plane.remove()
    game.thor.hop(24)
    game.penguin.picture = "penguin-happy"
    game.penguin.hop(20)
    game.burst("confetti", game.thor, 20)
    yield 0.7


def dot_on_the_way(x, y, wait):
    yield wait
    Actor("dot", x, y + 2, layer="floor")
