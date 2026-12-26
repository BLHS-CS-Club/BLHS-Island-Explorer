"""How somebody plays the lighthouse. tools/people.py says what me can do."""
from minigame import distance

# how many pixels the light goes in a second while he holds an arrow key
SPEED = 240


def plays(me, game):
    light = game.light
    if game.darkness == 0:
        return
    # every ship has a lantern, so he always sees where it is. The color of its sails he only sees in the light
    known = me.__dict__.setdefault("known", {})
    for ship in game.ships:
        if distance(ship, light) < light.shines:
            known.setdefault(ship, game.time)
    friends = [s for s in game.ships if not (s in known and s.picture == "pirate" and game.time - known[s] > me.sees)]
    monster = game.monster
    if monster and monster.picture == "monster" and any(distance(s, monster) < 70 for s in friends):
        return shine(me, game, monster)
    if getattr(me, "ship", None) not in friends:
        # the one that's close to the rocks, and not far from where the light is
        rock = lambda s: min(distance(s, r) for r in game._all if r.picture == "rock")
        me.ship = min(friends, key=lambda s: rock(s) + distance(s, light) / 2) if friends else None
    if me.ship:
        shine(me, game, me.ship)


def shine(me, game, thing):
    """Half of them hold the light with the mouse, and the others with the arrow keys."""
    if me.clicks:
        return me.aim(thing.x, thing.y)
    # a key that's down stays down until the light is about there, or until it can't go any farther
    held, light = me.__dict__.setdefault("held", {}), game.light
    if (light.x, light.y) != me.__dict__.get("was"):
        me.was, me.since = (light.x, light.y), game.time
    for ways, far in ((("left", "right"), thing.x - light.x), (("up", "down"), thing.y - light.y)):
        key = held.get(ways) if game.time - me.since < 0.2 else None
        key = key or abs(far) > 16 and ways[far > 0]
        if key:
            held[ways] = me.hold(key, "light", till=(far if key == ways[1] else -far) / SPEED) and key
