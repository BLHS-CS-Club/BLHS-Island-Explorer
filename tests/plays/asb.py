"""How somebody plays ASB. tools/people.py says what me can do."""
import random


def plays(me, game):
    if not game.over:
        {"Assembly": assembly, "Parade": parade, "PackTheGym": pack, "BothSides": sumner}[type(game).__name__](me, game)


# ---- the cannon

def spot(row, seat):
    return 26 + 42 * seat, 244 - 28 * row - 48


def point(me, game, row, seat):
    """Gets the bright line onto somebody. True once it's there."""
    if me.clicks:
        # when the line is around somebody next to them, he moves the mouse a little
        x, y = spot(row, seat)
        lit = spot(game.row, game.seat)
        if (game.row, game.seat) != (row, seat) and abs(lit[0] - x) + abs(lit[1] - y) < 80 and me.thinks(("not yet", row, seat), 0.5):
            # and when that wasn't enough, a little more every second
            if getattr(me, "off_by", (None,))[0] != (row, seat):
                me.off_by = (row, seat), me.now
            more = 0.25 * (1 + min(4, int(me.now - me.off_by[1])))
            x, y = x + (x - lit[0]) * more, y + (y - lit[1]) * more
        me.aim(x, y)
    else:
        for ways, far in ((("left", "right"), seat - game.seat), (("down", "up"), row - game.row)):
            key = ways[far > 0]
            if abs(far) > 6:
                # one press for every seat, and the gaps go by themselves
                me.hold(key, ("far", row, seat), till=0.2 + (abs(far) * 0.5 - 3) * 0.07)
            elif far:
                me.mash(key, ("near", row, seat))
    return (game.row, game.seat) == (row, seat)


def shoot(me, game, row, seat, seconds):
    """Points at somebody, holds it that long and lets go."""
    there = point(me, game, row, seat)
    key = "mouse" if me.clicks else "space"
    if there or game.push is not None:
        me.hold(key, ("shoot", me.shot), till=seconds - (game.push or 0) if game.push is not None else None)


# ---- year 1

def assembly(me, game):
    if game.showing:
        return
    if not hasattr(me, "shot"):
        me.shot, me.target, me.pushing, me.sent = 0, None, False, {}
    # the shirt is out, so he looks for the next one
    if me.target and game.push is None and me.pushing:
        me.sent[me.target[1] // 4] = me.now
        me.target = None
        me.shot += 1
    me.pushing = game.push is not None
    if me.pushing and game.tip.text.endswith(("Hold", "Let go")):
        # the key next to him says what to do until nine people light up
        me.learns("nine")
    if not me.target:
        me.target = next_one(me, game)
    if me.target:
        row, seat, seconds = me.target
        shoot(me, game, row, seat, seconds)


def next_one(me, game):
    """Where the next shirts go: into the middle of a block that sleeps, or onto a phone, or onto somebody who is left over."""
    best = None
    for n, block in enumerate(game.blocks):
        if game.up[n]:
            continue
        asleep = [who for who in block if not who.loud and not who.teacher]
        teacher = [who for who in block if who.teacher]
        phones = [who for who in asleep if who.phone]
        near = abs(block[7].seat - game.seat) / 15
        if me.now - me.sent.get(n, -9) < 0.7:
            # his shirts are still on the way there
            near += 3
        if len(asleep) > 9 and not (teacher and me.knows("teacher", 0.5)):
            hold = 0.68 if me.knows("nine", 0.6) else 0.35
            it = 3 - near, random.choice((1, 2, 3)), block[7].seat, hold
        elif len(asleep) > 6 and teacher:
            # the side of the block, so the shirts go past him
            row = random.choice([r for r in range(5) if abs(r - teacher[0].row) > 1])
            it = 2.5 - near, row, block[7].seat, 0.35
        elif phones:
            who = phones[0]
            it = 2 - near, who.row, who.seat, 0.33 if len(asleep) > 3 else 0.05
        elif asleep:
            who = min(asleep, key=lambda who: len([o for o in who.next if o.loud]))
            # they get up by themselves in a moment
            if len([o for o in who.next if o.loud]) >= 3:
                continue
            it = 1 - near, who.row, who.seat, 0.33 if len(asleep) > 2 else 0.05
        else:
            continue
        if best is None or it > best:
            best = it
    return best and best[1:]


# ---- year 2

def parade(me, game):
    """He walks to the next ones who wave, goes around whoever would cost him some, and squeezes until all of his are past."""
    him = game.me
    GATE = __import__("parade").GATE
    if game.inside is not None:
        # first in front of the door, and then straight through it with everybody in a line behind him
        me.hold("mouse" if me.clicks else "space", "through")
        front = him.x > GATE - 50 or abs(him.y - 226) < 22 and me.thinks("line", 1)
        return walk(me, game, GATE + 150 if front else GATE - 80, 226)
    many = len(game.crowd)
    # he looks at one thing after the other, and the closest one comes first
    if not hasattr(me, "seen"):
        me.seen = set()
    new = [it for it in map(place, game.groups + game.pets + game.lines) if it not in me.seen and him.x - 60 < it[0] < game.camera + 620]
    if new and me.thinks(("sees", min(new)), 0.7):
        me.seen.add(min(new))
    # an arrow over him says that he walks right at a dog or a food truck, so then he knows it's there
    if game.danger and "Go around" in game.tip.text and me.thinks(("around", int(game.danger.x)), 0.6):
        me.seen.update(place(it) for it in game.pets + game.lines if it is game.danger or isinstance(it, list) and it[1][0] is game.danger)
    groups = [one for one in game.groups if place(one) in me.seen]
    # what costs him somebody: numbers over people, dogs and the ones in front of a food truck
    bad = [(one.x, one.y - 6) for one in groups if not one.waves and one.left] + [(dog.x, dog.y) for dog in game.pets if dog.left and place(dog) in me.seen]
    bad += [(line[0], y) for line in game.lines if line[2] and place(line) in me.seen for y in (180, 200, 215)]
    # he looks at Thor, and not everybody thinks of the ones at the back
    back = 26 + many // 4 * 11 if me.knows("the back", 0.5) else 40
    # a group with a number only minds when Thor walks into it himself
    if [1 for x, y in bad[len([one for one in groups if not one.waves and one.left]):] if him.x - back - 20 < x < him.x + 60 and abs(y - game.path.get(int(x) // 8, him.y)) < 54 + 7.5 * many ** 0.5]:
        me.hold("mouse" if me.clicks else "space", "squeeze")
    # the key hangs over the next dog or food truck, and whoever reads it holds it until they're past
    if game.danger and game.tip.text and me.thinks(("plate", int(game.danger.x)), 0.5):
        me.hold("mouse" if me.clicks else "space", "squeeze")
    ahead = [one for one in groups if one.waves and one.who and one.x > him.x - 50]
    one = ahead and min(ahead, key=lambda one: abs(one.x - him.x) + abs(one.y - him.y) * 1.3)
    x, y = (one.x, one.y - 4) if one else (game.camera + 330, 226)
    # around whatever is right in front of him first, and then around the next thing
    first = [by for bx, by in bad if him.x - 34 < bx < him.x + 52]
    then = [by for bx, by in bad if him.x + 52 <= bx < him.x + 130]
    if first or then:
        y = min(range(170, 290, 6), key=lambda to: len([1 for by in first if abs(by - to) < 40]) * 1000 + len([1 for by in then if abs(by - to) < 40]) * 60 + abs(to - y))
        if [1 for bx, by in bad if him.x < bx < him.x + 60 and abs(by - him.y) < 28]:
            # it's right in his way, so he lets it come closer while he goes around
            x = him.x - 60
        elif one and abs(y - one.y) > 26:
            x = max(him.x, min(x, game.camera + 420))
    walk(me, game, x, y)


def place(it):
    """Where something stands. That's how he knows it again."""
    return (int(it[0]), 0) if isinstance(it, list) else (int(it.x), int(it.y))


def walk(me, game, x, y):
    if me.clicks:
        me.aim(x, y)
    else:
        me.go(x, y)


# ---- year 3

def pack(me, game):
    """He looks for the row that gets full with them, and if there is none, for one that leaves room for somebody else."""
    if not game.line or not game.marks:
        return
    group = game.line[0]
    if getattr(me, "group", None) is not group:
        me.group, me.goes = group, None
    if not me.thinks(("group", id(group)), 1.2):
        return
    if me.goes is None:
        me.goes = best_row(me, game, group)
    row, seat = me.goes
    if me.clicks:
        x, y = 46 + 40 * seat, 194 - 28 * row            # the frames
        me.aim(x, y)
        # the seats in the row he wants light up under his hand. When another row lights up, he moves it a bit
        there = game.row == row and (not game.room() or abs(game.seat - seat) < 2)
        me.beside = getattr(me, "beside", 0)
        if not there and me.thinks(("beside", id(group), me.beside), 1):
            me.beside += 1
            me._moved = None
        if there and me.thinks(("sits", id(group)), 0.15):
            me.click((x, y), id(group))
    else:
        there = True
        for ways, far in ((("down", "up"), row - game.row), (("left", "right"), seat - game.seat)):
            if far:
                there = False
                me.mash(ways[far > 0], (id(group), "go"))
        if there:
            me.press("space", id(group))


def best_row(me, game, group):
    """Every part of a row between two tubas, and how many seats would be left there."""
    best = None
    for row in range(5):
        stays = [who.seat for who in game.rows[row] if who.stays]
        low = 0
        for high in stays + [15]:
            free = high - low - len([who for who in game.rows[row] if not who.stays and low <= who.seat < high])
            left = free - group.seats
            if left >= 0:
                whole = 15 - game.taken(row) - group.seats
                good = 9 if whole == 0 else {1: -3, 2: 1, 3: 2}.get(whole, 0)
                if game.purple and me.knows("both", 0.7):
                    kinds = {who.purple for who in game.rows[row]}
                    good += 2 if kinds and (True not in kinds) == group.purple else 0
                good += random.uniform(0, {"slow": 5, "normal": 3, "good": 1}[me.name])
                good -= abs(row - game.row) * 0.3
                if best is None or good > best[0]:
                    middle = (low + high - 1) // 2
                    best = good, row, game.seat if low <= game.seat < high and not me.clicks else middle
            low = high + 2
    return best[1:] if best else (game.row, game.seat)


# ---- year 4

def sumner(me, game):
    """He shoots at the edge of his own side, where the most people would come over."""
    if game.round and not game.playing:
        return
    if not hasattr(me, "shot"):
        me.shot, me.target, me.pushing = 0, None, False
    if "Wave" in game.tip.text:
        # the key for it hangs next to him
        me.learns("wave")
    if game.button and me.knows("wave", 0.9):
        return me.click(game.button) if me.clicks else me.press("e", "wave")
    if me.target and game.push is None and me.pushing:
        me.target = None
        me.shot += 1
    me.pushing = game.push is not None
    if me.pushing and game.tip.text.endswith(("Hold", "Let go")):
        me.learns("nine")
    if not me.target:
        hold = 0.68 if me.knows("nine", 0.7) else 0.34
        shape = [(r, s) for r in (-1, 0, 1) for s in (-1, 0, 1) if hold > 0.5 or not r or not s]
        best = None
        for row in range(5):
            for seat in range(15):
                worth = 0
                for r, s in shape:
                    who = game.sits.get((row + r, seat + s))
                    if who and who.side != 1:
                        worth += 1 + 0.5 * len([o for o in who.next if o.side == 1])
                worth += random.uniform(0, {"slow": 8, "normal": 5, "good": 2}[me.name]) - abs(seat - game.seat) * 0.25
                if game.here == (row, seat):
                    # there's a gold frame around them
                    worth += 6
                if best is None or worth > best[0]:
                    best = worth, row, seat, hold
        me.target = best[1:]
    shoot(me, game, *me.target)
