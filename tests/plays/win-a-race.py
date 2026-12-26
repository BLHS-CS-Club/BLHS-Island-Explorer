"""How somebody plays the street race. tools/people.py says what me can do."""


def plays(me, game):
    him = game.thor
    me.won = him.x > game.captain.x
    if him.x > 8000 - 1500:
        return me.mash("left" if game.foot == "right" else "right")
    me.thinks("the street", 99)
    ahead = [t for t in game.street if 25 < t.x - him.x < 480]
    if not ahead:
        return
    first = min(ahead, key=lambda t: t.x)
    lanes = {250: 0, 270: 0, 290: 0}
    for t in ahead:
        lanes[min(lanes, key=lambda y: abs(y - t.y))] += (1 if t.picture == "chili" else -2) * 100 / (t.x - him.x + 40)
    best = max(lanes, key=lambda y: (lanes[y], -abs(y - game.lane)))
    if best != game.lane:
        me.press("up" if best < game.lane else "down", (first._id, best))
