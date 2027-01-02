"""How somebody plays the four stores, year 1 to 4. tools/people.py says what me can do. The browser only gets this one file, so all of it is in here."""
import math
import random

from chips import END, FRONT, PILE, ROWS
from ladder import BOARDS, FAST, PLACES, PUSH
from lot import PLAN, SEWS


def chips(me, game):
    """Money that's nearly back comes first. Then he sends a train to the line that's the longest, or whose first one is about to leave."""
    cup, key = game.cup, "mouse" if me.clicks else "space"
    if cup:
        # he lets go a moment after it lights up
        return me.hold(key, "cocoa", till=(1.2 - cup.bar) * 0.7)
    if game.arm:
        left = PILE * (me.train - 1) + 0.06 - (game.time - game.since)
        return me.hold(key, "train", till=left) if left > 0 else None
    plans = []
    for row in game.tables:
        far = 0.15 * abs(row - game.row)
        cash = [coin for coin in game.coins if coin.row == row and coin.x < FRONT + 70 + 90 * abs(row - game.row)]
        line = [who for who in game.waiting(row) if FRONT < who.x < END - 6]
        if cash:
            plans.append((3 + 0.8 * sum(coin.worth for coin in cash) - far, row, 0, "cash"))
        if not line:
            continue
        if line[0].wants == "cocoa":
            plans.append((3.4 - far, row, 1, line[0]))
            continue
        many = 0
        for who in line:
            if who.wants == "cocoa":
                continue
            many += 1
        has = 6 if game.stock is None else len(game.stock)
        many = min(6, many) if line[0].sells else min(has, many)
        if not many:
            who = next((who for who in line if who.sells), None)
            if not who:
                continue
            many, line = 1, [who]                      # nothing left, so the money goes to whoever sells more
        ferry = game.sails and row == 0
        soon = not ferry and getattr(line[0], "waits", 9) < 1.9 and line[0].x < 170
        if not me.knows("a long line brings more", 0.75):
            plans.append((2 + 0.1 * many + 3 * soon - far, row, 1, line[0]))
        elif many >= min(5, has) or soon or ferry or line[0].sells or line[0] is game.first:
            plans.append((1.5 + 0.9 * many + 2.5 * soon - far, row, many, line[0]))
    if not plans:
        return
    much, row, many, who = max(plans, key=lambda plan: plan[0])
    if me.clicks:
        me.aim(320, ROWS[row] - 12)
        if row != game.row:
            return
    elif row != game.row:
        return me.press("down" if row > game.row else "up", (game.row, row))
    if many and me.thinks(who, 0.3):
        if who.wants == "cocoa":
            return me.hold(key, "cocoa", till=0.8)
        wrong = random.random() < {"slow": 0.3, "normal": 0.12, "good": 0.03}[me.name]
        me.train = max(1, min(6, many + (random.choice((-1, 1)) if wrong and many > 1 else 0)))
        me.hold(key, "train", till=PILE * (me.train - 1) + 0.06)


def rolls(me, game, x, why):
    """Pushes the ladder and lets go when it gets there by itself. He has a feeling for how long that is."""
    far, slips = x - game.ladder.x, game.slips
    side = 1 if far > 0 else -1
    far, fast = abs(far), game.speed * side
    key, other = ("right", "left") if side > 0 else ("left", "right")
    if fast > 60 and fast ** 2 / (2 * slips) > far + 30:
        # too fast, so he brakes
        me.down.pop(key, None)
        return me.hold(other, (why, "brakes"), till=(fast - math.sqrt(2 * slips * far)) / PUSH / 1.5)
    k = 1 + PUSH / slips
    more = fast * fast * k * k - 2 * PUSH * k * (fast * abs(fast) / (2 * slips) - far)
    push = (-fast * k + math.sqrt(more)) / (PUSH * k) if more > 0 else 0
    if fast + push * PUSH > FAST:
        most = (FAST - fast) / PUSH
        push = most + (far - fast * most - PUSH * most ** 2 / 2 - FAST ** 2 / (2 * slips)) / FAST
    if me.down.get(key, 0) > me.now or far > 24 and push > 0.05:
        me.hold(key, why, till=push)


def goes(me, game, x, board, why, y=None):
    """To a place on the shelves with the keys. With the mouse one click does all of it."""
    if me.clicks:
        return me.click((x, y or BOARDS[board] - 14), why)
    if board != game.board:
        me.press("up" if board < game.board else "down", (why, game.board))
    rolls(me, game, x, why)


def now(me, game, x, from_x, why, wide=36):
    """Presses Space when it's right. When the ladder rolls he sees it coming."""
    gap, fast = x - from_x, game.speed
    if me.clicks:
        return
    if abs(fast) > 40:
        into = gap / fast
        if -0.2 < into < 0.8:
            me.press("space", why, into=into)
    elif abs(gap) < wide:
        me.press("space", why)


def ladder(me, game):
    """He gets what they want, up to three things at once, and drops them on the way."""
    x = game.ladder.x
    held = next((thing for thing in game.arm if thing.crate), None)
    smart = me.knows("what lies next to it sells too", 0.9)
    if held:
        free = [(c, b) for b in range(3) for c in range(6) if game.is_free((c, b))]
        if not free or not me.thinks(held, 0.4):
            return
        by = smart and [place for place in free if game.next_to_chips(place)] or free
        if getattr(me, "spot", None) not in by:
            me.spot = min(by, key=lambda p: abs(PLACES[p[0]] - x) + 40 * abs(p[1] - game.board))
        c, b = me.spot
        goes(me, game, PLACES[c], b, (held, me.spot))
        if game.board == b:
            now(me, game, PLACES[c], x, (held, "put", me.spot))
        return
    if game.crates:
        crate = min(game.crates, key=lambda it: abs(it.x - x))
        goes(me, game, crate.home, 2, crate, 236)
        if game.board == 2:
            now(me, game, crate.x, x, (crate, "take"))
        return
    line = [who for who in game.line if who and not who.served]
    have, left, need = [thing.what for thing in game.arm], [thing.what for thing in game.arm], []
    for who in sorted(line, key=lambda who: who.left):
        if who.wants in left:
            left.remove(who.wants)
        else:
            need.append(who.wants)
    plans = []
    useful = [who for who in line if who.wants in have]
    if need and (not useful or len(have) < (3 if me.knows("three at once", 0.9) else 1)):
        for place, row in game.shelf.items():
            if row and row.what in need[:3]:
                far = abs(PLACES[place[0]] - x) + 45 * abs(place[1] - game.board)
                plans.append((far - (80 if smart and game.beside(place) else 0), place, row.what))
    for who in line:
        if who.wants in have:
            plans.append((abs(who.x - x) + (0 if len(have) > 1 else 40), None, who))
    if not plans:
        return
    if getattr(me, "plan", None) not in [plan[1:] for plan in plans]:
        me.plan = min(plans, key=lambda plan: plan[0])[1:]
    place, what = me.plan
    why = (place or what, len(have), game.count)
    if not me.thinks(why, 0.6 if game.dark and place else 0.08):
        return
    if place:
        goes(me, game, PLACES[place[0]], place[1], why)
        if game.board == place[1]:
            now(me, game, PLACES[place[0]], x, (why, "take"))
    else:
        goes(me, game, what.x, game.board, why, 275)
        now(me, game, what.x, game.lands()[0], (why, "drop"))


def lot(me, game):
    """Where does the money go now? Something loose first, then the rent, then the machine, and else the next piece of the plan.

    Somebody with me.obeys never decides anything. They only do what the line on top and the arrow say, like a stranger does it.
    """
    if game.ending:
        return
    line = [who for who in game.queue if who.there]
    parts = [game.parts[name] for name, *_ in PLAN if game.open(game.parts[name])]
    want = min(5, len(line) + (2 if game.now > 24 else 1))
    if game.inside < 14 and line and me.knows("only hoodies bring money", 0.8):
        want = max(want, 3)                            # with an empty pig nothing gets built anyway
    aim, bit = getattr(game, "me_aims", None), None
    if game.loose and me.knows("something loose", 0.85):
        aim = "loose"
    elif game.bag and me.knows("the rent", 0.85):
        aim = "bag"
    elif game.machine and game.stock < (want if aim == "machine" else 2 if game.inside < 14 else 1) and (game.sold < 3 or game.dry > 3 or me.knows("no more hoodies", 0.97)):
        aim = "machine"
    elif game.big and game.pumped < game.air:               # his neighbor pays for the lights now
        aim = "big"
    elif parts:
        aim = game.next_part().name               # it has a frame around it, and before the storm that's the beams
    else:
        aim = "machine"
    if game.poor > 1.6 and game.asked == "machine" and me.knows("the line says the pig is empty", 0.9):
        aim = "machine"                                # the line on top and the arrow both say it
    if aim == "machine" and game.inside > 100 and game.asked in game.parts and me.knows("the arrow is on the plan", 0.9):
        aim = game.asked                               # the pig is full, and the line and the arrow are on the next part
    if getattr(me, "obeys", False):
        aim = game.asked
    if aim == "loose" and not game.loose or aim == "bag" and not game.bag or aim in game.parts and game.parts[aim].done:   # it's over, and nothing says yet what's next
        return
    game.me_aims = aim
    if aim == "loose":
        x, y = game.loose[0].x_mid, game.loose[0].y_mid
    elif aim == "bag":
        x, y = game.bag.x, game.bag.y - 14
        if me.name != "slow" and game.renter:          # the coins land where she was a moment ago
            x += 12 if game.renter.face == "east" else -12
    elif aim == "machine":
        x, y = SEWS[0], SEWS[1] - 14
    elif aim == "big":
        x, y = game.at_big
    else:
        # he doesn't wait until a piece is full, because he sees what's on its way
        ahead = {"slow": 0.4, "normal": 0.8, "good": 1}[me.name]
        left = [b for b in game.parts[aim].bits if not b.full]
        left = [b for b in left if b.paid + ahead * sum(c.worth for c in game.coins if c.on_way < 1 and abs(c.end[0] + c.wind - b.x) < 12
                                                        and abs(c.end[1] - b.y) < 15) < b.cost] or left
        if me.clicks:
            bit = min(left, key=lambda b: abs(b.x - game.ring.x) + 1.4 * abs(b.y - game.ring.y))
        else:                                          # with the keys he goes along the whole row, back and forth
            high = min(left, key=lambda b: abs(b.y - game.ring.y)).y
            in_row = sorted([b.x for b in left if abs(b.y - high) < 9])
            way = getattr(me, "way", 1)
            if way > 0 and game.ring.x > in_row[-1] - 8 or way < 0 and game.ring.x < in_row[0] + 8:
                way = me.way = -way
            bit = min([b for b in left if abs(b.y - high) < 9], key=lambda b: abs(b.x - (in_row[-1] if way > 0 else in_row[0])))
        x, y = bit.x, bit.y
    # he sees the coins land next to it and aims against the wind, a bit late
    sees = getattr(me, "wind", 0)
    me.wind = sees + (game.windy - sees) * (0.05 if me.name == "slow" else 0.12)
    breath = game.windy and game.loose and me.knows("hold Space first", 0.5)
    if not breath:
        x -= me.wind
    if not me.thinks((aim, game.sold > 0), 0.3) or bit and me.clicks and not me.thinks((aim, bit.i), 0.1):
        return
    if breath and (game.breath < 0.45 or math.sqrt((x - game.ring.x) ** 2 + (y - game.ring.y) ** 2) > 14) and game.breath < 1.8 and game.gush <= 0:
        me.hold("mouse" if me.clicks else "space", "breath")
    if me.clicks:
        return me.aim(x, y)
    fast = max(60, game.going)
    for far, ways in ((x - game.ring.x, ("left", "right")), (y - game.ring.y, ("up", "down"))):
        held = next((way for way in ways if me.down.get(way, 0) > me.now and ("hold", way, "aim") in me._wants), None)
        if held or abs(far) > (9 if bit else 16):
            key = held or ways[far > 0]
            left = far if key == ways[1] else -far
            me.hold(key, "aim", till=left / fast if left > -26 else -9)   # he sees when he's past it


def boats(me, game):
    """Whoever has customers and nobody to serve them gets somebody. When nobody sits on his head, he runs to whoever waits."""
    key = "mouse" if me.clicks else "space"
    if game.final:
        return me.press("space", game.final)
    if game.last:
        return
    waiting = [who for who in game.crew if who.waits]
    need = [boat for boat in game.boats if boat.guests and boat.guests.there and not boat.crew]
    if game.judge and game.judge.visits and getattr(game.judge.visits, "checks", False) and not game.judge.visits.crew and me.knows("the light", 0.8):
        need = [game.judge.visits]
    elif game.wanted in need:
        need = [game.wanted]                           # the key hangs there
    if game.reach:
        boat = game.goes_to
        # the light has to be on the row of the boat, and he runs a little when it isn't over it
        # it waits there for a moment, so he lets go when he has seen that
        me.lit = boat.lit and (getattr(me, "lit", None) or me.now)
        me.hold(key, game.thrown, till=me.lit + me.sees - me.now if boat.lit else 9)
        return run(me, game, boat.x - game.gust)
    if game.tower and need:
        boat = min(need, key=lambda b: (b.guests.people[0].bar if b.guests and b.guests.people[0].bar is not None else 1) + abs(b.x - game.thor.x) / 300)
        game.goes_to = boat
        if not me.thinks(boat.guests or boat, 0.35):
            return
        if abs(boat.x - game.gust - game.thor.x) < (24 if me.clicks else 42):
            return me.hold(key, game.thrown, till=9)
        return run(me, game, boat.x - game.gust)
    if waiting and len(game.tower) < 3 and me.thinks(waiting[0], 0.1):
        return run(me, game, min(waiting, key=lambda who: abs(who.x - game.thor.x)).x)


def run(me, game, x):
    x = max(26, min(614, x))
    if me.clicks:
        return me.aim(x, 280)
    far = x - game.thor.x
    held = next((way for way in ("left", "right") if me.down.get(way, 0) > me.now and ("hold", way, "run") in me._wants), None)
    if held or abs(far) > 24:
        key = held or ("right" if far > 0 else "left")
        left = far if key == "right" else -far
        me.hold(key, "run", till=left / 240 if left > -40 else -9)


def plays(me, game):
    {"Chips": chips, "Ladder": ladder, "Boats": boats, "Lot": lot}[type(game).__name__](me, game)
