"""How somebody plays the lost and found. tools/people.py says what me can do."""


def plays(me, game):
    dog = [a for a in game._all if a.picture == "dog"]
    # what the dog sits on he only finds when he still knows what's under it
    wanted = [t for t in game.things if t.owner and t.owner.bubble
              and (not any(abs(d.x - t.x) < 20 for d in dog) or me.knows((t._id, "is under the dog"), 0.6))]
    if getattr(me, "thing", None) not in wanted:
        me.thing = min(wanted, key=lambda t: t.owner.bar or 0) if wanted else None
    if me.thing and me.thinks((me.thing._id, "what they say"), 1.8):
        me.use(me.thing)
