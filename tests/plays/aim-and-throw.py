"""How somebody plays the hungry cats. tools/people.py says what me can do."""


def plays(me, game):
    fish = getattr(game, "fish", None)
    if not fish or fish.gone or fish.z != 30:
        return me.thinks("the fish that flies", 99)
    if getattr(me, "fish", None) is not fish:
        me.fish, me.cat = fish, sorted(game.cats, key=lambda c: abs(c.x - 380))[len(game.cats) // 3]
    full = (me.cat.x - 120) / 490
    me.hold("space", fish, till=(full - (game.thor.bar or 0)) * 1.6)
