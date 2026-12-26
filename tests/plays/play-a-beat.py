"""How somebody plays the duck parade. tools/people.py says what me can do."""


def plays(me, game):
    for duck in game.ducks:
        seconds = (duck.start + 4 - game.beat) * 0.6
        if seconds < 1.5:
            me.press("right" if duck.side == 1 else "left", duck, into=seconds)
