"""How somebody plays the tallest sandwich. tools/people.py says what me can do."""
KEYS = {"tomato": "left", "cheese": "up", "meat": "right", "bread": "down"}


def plays(me, game):
    n = len(game.sandwich)
    if n >= len(game.order):
        return me.thinks("who's next", 99)
    part = game.order[n]
    # most people can remember about six things, and somebody slow forgets one now and then
    if all(shown.gone for shown in game.shown) and not me.knows((id(game.shown), n), 0.97):
        part = "cheese"
    me.press(KEYS[part], (id(game.shown), n))
