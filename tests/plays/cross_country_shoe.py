"""How somebody runs the first race of cross country: rests behind people, and then runs past them."""


def across(me, game, lane):
    """Gets to that part of the trail, with the arrow keys or with the mouse."""
    him = game.thor
    if me.clicks:
        me.aim(him.x + 60, lane - him.lane + him.y - him.z)
        return
    far = lane - him.lane
    for key, way in (("down", far), ("up", -far)):
        if way > 5:
            me.hold(key, "lane", till=way / 160)


def free(game, him):
    """The part of the trail where nobody and nothing is in his way for the next moment."""
    things = [(o.far - him.far, o.lane, 0.5) for o in game.others if 10 < o.far - him.far < 170 and not o.off]
    things += [(p.far - him.far, p.lane, 1.6) for p in game.pumpkins if -10 < p.far - him.far < 230 and p.soft]
    best = None
    for lane in (217, 227, 237, 247, 257, 266):
        if game.wet_at(him.far + 60) and lane < 246 or game.wagon and abs(game.wagon.far - him.far - 40) < 160 and lane < 246:
            continue
        cost = abs(lane - him.lane) * 0.8 + sum((240 - gap) * much for gap, there, much in things if abs(there - lane) < 14)
        if best is None or cost < best[0]:
            best = cost, lane
    return best[1]


def shoe(me, game):
    if not game.going:
        return
    him, key = game.thor, "mouse" if me.clicks else "right"
    ahead = [o for o in game.others if 20 < o.far - him.far < 150 and not o.off and not o.spot]
    tired = {"slow": 0.4, "normal": 0.27, "good": 0.2}[me.name] + (0.1 if game.steep(him.far) else 0)
    full = {"slow": 0.97, "normal": 0.88, "good": 0.9}[me.name]
    going, room = getattr(me, "going", False), game.roomy(him.far + 20)
    last = him.far > game.home - 1450 and not (me.name == "good" and game.leads)
    if going:
        if game.breath < tired and (ahead or game.breath < tired * 0.6) and not last or game.tired or game.swims:
            going = False
        elif me.name == "good" and not game.fast and game.breath < 0.7 and not last and any(40 < o.far - him.far < 100 and abs(o.lane - him.lane) < 15 for o in ahead):
            going = False                              # he only needs a moment behind somebody, and then he shoots again
    elif game.breath > full or last or me.name == "good" and game.hid > 0.62 and game.breath > 0.4:
        going = True
    if game.chasing and him.far - game.giant.far < 135 and game.breath > 0.12:
        going = True
    if not room and me.name != "slow":
        going = False
    me.going = going
    if going:
        me.hold(key, "push")
        across(me, game, free(game, him))
    elif ahead:
        near = min(ahead, key=lambda o: o.far - him.far + 2 * abs(o.lane - him.lane))
        across(me, game, near.lane)
