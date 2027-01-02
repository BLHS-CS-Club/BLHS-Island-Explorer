"""The gull, who likes postcards too. He comes once in the middle of every game."""
import math

from minigame import Actor
from world import CARD_Y, TALL


def surprise(game, *cards):
    """The gull comes in the middle of every game, but only if he takes a moment to think."""
    yield 1.2
    if game.dropped:
        return
    if game.year == 4:
        yield from eat_stamps(game, cards[0])
    else:
        yield from steal(game, *cards)


def steal(game, *cards):
    """The gull flies off with the postcard. When there are two of them, he brings a friend."""
    quick = game.quick
    game.robbed = len(cards)
    for i, card in enumerate(cards):
        game.run(rob(game, card, i * 0.6))
    # the first one is there in 0.8 seconds
    yield game.until(lambda: game.dropped, 0.8)
    if not game.dropped:
        game.sound("wrong")
        if len(cards) == 1:
            game.call("Hey! That's our postcard!", "Click the gull or press Space.", 5)
        else:
            game.call("Oh no, he brought a friend!", "Click the gulls or press Space.", 5)
    while game.robbed and not game.dropped:
        # nobody can guess while the pictures fly about, so it doesn't count
        game.quick = quick
        yield
    # back to what he had to do before
    game.call()
    if game.pin and not game.dropped:
        game.ask(*game.asked)


def rob(game, card, wait):
    """One gull and one postcard, until he gets it back or the gull is bored of it."""
    home = card.x
    yield wait
    gull = Actor("gull", 700, 60, layer="front", flip=True)
    game.sound("wings")
    yield gull.glide(home + 10, CARD_Y - TALL + 6, 0.8)
    if game.dropped:
        # he was quicker than the gull
        game.run(fly_off(game, gull))
        game.robbed -= 1
        return
    game.gulls.append(gull)
    card.clicks = gull.clicks = True
    mark = getattr(card, "mark", None)
    if mark:
        mark.alpha = 0
    gull.flip = False
    since = game.time
    while gull in game.gulls and game.time < since + 5.5:
        k = (game.time - since) / 5.5
        gull.x = home + 10 + 470 * k
        gull.y = CARD_Y - TALL + 6 - 100 * math.sin(k * math.pi * 0.8) + 4 * math.sin(game.time * 9)
        gull.picture = "gull-flap" if int(game.time * 7) % 2 else "gull"
        card.x = gull.x
        card.y = gull.y + TALL - 6
        card.angle = 6 * math.sin(game.time * 5)
        yield
    card.clicks = gull.clicks = False
    if gull in game.gulls:
        game.gulls.remove(gull)
    else:
        game.got_back()
        gull.flash()
    game.burst("smoke", gull, 8)
    game.run(fly_off(game, gull))
    game.run(game.turn(card, 360, 0.6))
    yield card.toss(home, CARD_Y, 0.6, 40)
    card.angle = 0
    if mark:
        mark.alpha = 1
    game.sound("drop")
    game.shake(2, 0.15)
    game.robbed -= 1


def eat_stamps(game, card):
    """In the fourth year he likes the stamps more."""
    gull = Actor("gull", 700, 60, layer="front", flip=True)
    game.sound("wings")
    yield gull.glide(card.x + 50, card.y - TALL + 40, 0.9)
    game.sound("wrong")
    game.call("Hey! Those are our stamps!", None, 3)
    for i in range(4):
        gull.hop(12, 0.2)
        game.peel()
        yield 0.3
    gull.flip = False
    game.run(fly_off(game, gull))
    yield game.until(lambda: game.dropped, 1.8)
    if game.pin and not game.dropped:
        game.ask(*game.asked)


def fly_off(game, gull):
    since = game.time
    while gull.y > -30:
        gull.x += 3
        gull.y -= 2.4
        gull.picture = "gull-flap" if int((game.time - since) * 14) % 2 else "gull"
        yield
    gull.remove()
