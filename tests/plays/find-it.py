"""How somebody plays hide and seek. tools/people.py says what me can do."""
AWAY = {"#ff8066": 1, "#ffcf66": 2, "#8cc4ff": 3}


def far(a, b):
    return min(3, abs(a.row - b.row) + abs(a.column - b.column))


def plays(me, game):
    him = game.thor
    cats = len(him.carrying)
    if getattr(me, "cats", None) == cats and game.home is not me.home and far(game.home, me.home) == 1:
        # a box moved, and most of the time he saw which one
        me.saw = game.home if me.knows((cats, game.home._id), 0.8) else None
    elif getattr(me, "cats", None) != cats:
        me.saw = None
    me.cats, me.home = cats, game.home
    looked = [b for b in game.boxes if b.tint]
    # he only looks where the cat can be, by what the boxes say so far
    can = [b for b in game.boxes if not b.tint and all(far(b, a) == AWAY[a.tint] for a in looked)]
    if game._aimed or me.saw:
        can = [game._aimed or me.saw]
    sees = tuple(b._id for b in looked), cats, me.saw and me.saw._id
    if can and me.thinks(sees, 0.5):
        if getattr(me, "sees", None) is None or getattr(me, "was", None) != sees or me.box not in can:
            me.was, me.box = sees, min(can, key=lambda b: abs(b.x - him.x) + abs(b.y - him.y))
        me.use(me.box)
