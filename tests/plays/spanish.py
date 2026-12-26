"""How somebody plays the market: he reads what a person wants, gets it and hands it over. tools/people.py says what me can do."""
import random


def plays(me, game):
    if not game.me:
        return
    if game.party:
        return party(me, game)
    cat = next((a for a in game._all if str(a.picture).startswith("cat-") and a.carrying), None)
    if cat and me.knows("cats are fun", 0.8):
        return me.go(cat.x, near=0)
    waiting = [p for p in game.places if p and p.bar is not None and p.wants]
    if getattr(me, "who", None) not in waiting:
        ones = [p for p in waiting if understands(me, game, p)]
        me.who = min(ones, key=lambda p: p.bar) if ones else None
    who = me.who
    if not who:
        # he reads it again, and thinks about it
        return me.thinks("what they said", 999) if waiting else None
    words = who.bubble[0] if who.bubble else ""
    if not me.thinks((who._id, words), 0.8 + 0.35 * len(words.split())):
        return
    wants = {me.guess[who._id]: 1} if who._id in me.guess and not who.shown else who.wants
    carried = [t.good for t in game.me.carrying]
    for good, n in wants.items():
        if carried.count(good) < n and good in game.crates:
            return me.use(game.crates[good])
    me.use(who, key="up")


def understands(me, game, who):
    """A picture tells everybody what it is. The words he has to know, and when he doesn't he waits until they say it in an easier way."""
    me.guess = getattr(me, "guess", {})
    good = list(who.wants)[0]
    if who.shown:
        for one in who.wants:
            if me.knows(("remembers", one), 0.85):
                me.learns(one)
        return True
    if game.level == 3 and not who.easy and not game.rush:
        return me.knows((who._id, "guesses it from what they say"), 0.8)
    if game.level == 4 and not me.knows((who._id, who.words, "reads to the end"), 0.9):
        me.guess[who._id] = random.choice([g for g in game.goods if g not in who.wants])
        return True
    if all(me.knows(one, (0.5, 0.75, 0.8, 0.85)[game.level - 1]) for one in who.wants):
        return True
    if who.easy and me.knows((who._id, "tries it anyway"), 0.6):
        me.guess[who._id] = random.choice(game.goods)
        return True
    return False


def party(me, game):
    star = [s for s in game._spots if s.picture == "pinata"]
    candy = [a for a in game._all if str(a.picture).startswith("candy-") and not a.z]
    if star:
        me.use(star[0])
    elif candy:
        me.go(min(candy, key=lambda a: abs(a.x - game.me.x)).x)
