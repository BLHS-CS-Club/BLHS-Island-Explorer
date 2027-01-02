"""How somebody plays low tide. tools/people.py says what me can do."""


def plays(me, game):
    if not game.me:
        # the wave has him
        return None
    him, load = game.thor, len(game.thor.carrying)
    # everybody grabs one more thing when the wave is on its way
    if not game.foam.lit and game.wave.y > 250:
        me.since = None
    else:
        if getattr(me, "since", None) is None:
            me.since = me.now
        if me.now - me.since > {"slow": 0.2, "normal": 0.5, "good": 0.45}[me.name]:
            if him.y > game.foam.y - 8:
                return me.go(him.x, game.foam.y - 16)
            return me.go(320, 118) if load else None
    if load >= {"slow": 2, "normal": 5, "good": 6}[me.name]:
        return me.go(320, 118)
    # an arrow and the key hang at the turtle
    if game.turtle and me.thinks(game.turtle, 1):
        return me.hold("space", game.turtle) if him.near(game.turtle, 46) else me.go(game.turtle.x, game.turtle.y - 8)
    lying = [t for t in game.trash if t.y < game.wave.y - 4 and 20 < t.x < 620]
    if getattr(me, "goal", None) not in lying:
        me.goal = min(lying, key=lambda t: abs(t.x - him.x) + abs(t.y - him.y), default=None)
    if me.goal:
        # a bag flies on while he runs there
        return me.go(me.goal.x + (20 if me.goal.picture == "bag" else 0), min(me.goal.y, 274))
    if load:
        me.go(320, 118)
