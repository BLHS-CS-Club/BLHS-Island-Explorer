"""How somebody plays the deep net. tools/people.py says what me can do."""


def plays(me, game):
    net, load = game.net, len(game.net.carrying)
    if net.y < 105:
        me.since = me.now
    # in how many seconds the seal is at the net
    comes = min([(net.x - a.x) / a.speed for a in game.animals if a.picture == "seal" and (net.x - a.x) / a.speed > -0.4], default=9)
    if comes < 1.1:
        # when it's down there already he waits until the seal is gone, because it swims over the net
        if net.y > 250:
            me.hold("space", "down")
        return me.thinks("the seal", 99)
    # he pulls it up when there's enough in it, or when nothing comes for a while
    if load < {"slow": 2, "normal": 3, "good": 4}[me.name] and (me.now - me.since < 2.5 or not load):
        me.hold("space", "down")
