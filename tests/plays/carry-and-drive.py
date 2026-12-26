"""How somebody plays pizza on ice. tools/people.py says what me can do."""


def plays(me, game):
    him = game.thor
    load = len(him.carrying)
    # everybody knows that more at once is worth more, but nobody waits for the fourth one
    most = {"slow": 2, "normal": 3, "good": 3}[me.name]
    ball = min([b for b in game.balls if -20 < b.x < 660], key=lambda b: abs(b.x - him.x), default=None)
    if load and ball and abs(ball.x - him.x) < 150 and abs(ball.y - him.y) < 34:
        # he gets out of the way
        return me.go(him.x, 170 if ball.y > 208 else 250, near=6)
    lying = [p for p in game.pizzas if not p.z]
    if load < most and lying:
        if getattr(me, "pizza", None) not in lying:
            me.pizza = min(lying, key=lambda p: abs(p.x - him.x) + abs(p.y - him.y))
        return me.go(me.pizza.x, me.pizza.y)
    me.go(game.hungry.x, game.hungry.y)
