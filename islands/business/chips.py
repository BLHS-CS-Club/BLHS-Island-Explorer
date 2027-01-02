"""Year 1. Thor sells chips on the old ferry pier. The bags slide down long wet counters, and the money slides back to him."""
import math
import random

from minigame import Actor, KeyPlate, chance
from till import STUDENTS, TOWN, Till

ROWS = (162, 217, 272)                                 # the planks behind each counter
THOR, FRONT, END = 78, 138, 604                        # where Thor stands, and where a counter begins and ends
FIRST, GAP = 156, 36                                   # the first one in a line, and how far the next one stands behind him
TOPS = 21                                              # how high a counter is
PAYS = (1, 1, 2, 2, 3, 3)                              # in a train every bag brings a little more, because they all saw the one in front get his
PILE, APART = 0.14, 0.07                               # one more bag on his arm, and how far apart they go off
SPARE = 0.8                                            # how long he can hold on after everybody has one, before he takes a bag too many
EDGE = 2.2                                             # how long the money lies at the end of a counter
BAGS, STOOL, SEAT = 5, 38, 19                          # what he has in the morning, and the stool it lies on
WAITS = 3.4                                            # how long the first one in a line waits
WATER, SIDE, DECK = 150, 151, 119                      # how low the ferry is in the water, how far back its side is, and where people stand on it
SPOTS = (-172, -44, -4, 36, 78, 118, 160, 200)         # where they look out, from the middle of the ferry
SELLS = {"crate_chips": "A box of chips", "counter": "Another counter", "poster": "A sign", "cocoa_machine": "Hot cocoa"}
FOG = ((0, 470, 0, 6), (1, 130, 0, 9), (2, 300, 6, 13), (1, 560, 10, 16))      # which cloud, where, how much higher, how fast


class Chips(Till):
    title = "Five bags of chips"
    scene = "pier_dawn"
    moves = [("glitter", 116, 104, 74, 54), "birds"]
    how = "You start a store with five bags of chips. Every person wants one bag, so count them before you slide. Get the money when it slides back. Can you make 80 dollars?"
    asks = "Sell chips! You have $%d so far"
    controls = [("up down", "go to another counter"), ("space", "slide one bag, or hold it for a long line"), ("click", "point at a counter, click to slide, or hold it for more")]
    arrows_by = "mouse"
    goals = (80, 160, 260)
    school = "In Intro to Business and Marketing you learn how a store works and why people buy things."
    day = 102
    who_comes = STUDENTS + TOWN
    sounds_like = "plaza"
    praise = "The longer the line, the more everybody wanted a bag."

    def set_up(self):
        self.thor = Actor("thor", THOR, ROWS[1] + 6, face="east")
        self.row, self.pointer = 1, None
        self.tables, self.lines, self.has = [], [[], [], []], []
        self.leaving, self.out, self.coins = [], [], []           # who's on the way back, and what's on the counters
        self.arm, self.since, self.cup, self.first = [], 0, None, None
        self.count = self.eaten = self.fat = 0
        self.open, self.sails, self.pace, self.most = True, 0, 1, 1
        Actor("stool", STOOL, ROWS[1] + 8)
        self.stock = [Actor("chips", STOOL, ROWS[1] + 8.1 + i / 100, z=SEAT + 9 * i, scale=0.9, shadow=False) for i in range(BAGS)]      # None when there's a whole box
        Actor("lantern", 13, ROWS[1] + 14)
        self.gold = [Actor("pier_day", 320, 100, z=-242, layer="floor", alpha=0, shadow=False)]
        self.ferry = Actor("ferry", 1000, WATER, layer="floor", shadow=False)
        self.side = Actor("ferry_side", 1000, SIDE, z=SIDE - WATER, shadow=False)
        # the fog is out on the water, between the ferry and the fence, so it's never in front of somebody on the pier
        self.fog = [Actor("fog_%d" % i, x, SIDE + 1 + n / 10, z=SIDE + 1 + n / 10 - 160 + up, alpha=0.82, shadow=False, fast=fast) for n, (i, x, up, fast) in enumerate(FOG)]
        # and a little of it is right in front of us, below everybody's feet
        self.fog += [Actor("fog_%d" % i, x, 322, layer="air", alpha=0.5, shadow=False, fast=fast) for i, x, fast in ((2, 150, 17), (0, 520, 21), (1, 840, 19))]
        for i, light in enumerate(("dawn", "day")):    # the store, the fence and the post are closer than the ferry
            self.gold.append(Actor("near_" + light, 320, SIDE + 2 + i / 10, z=SIDE + 2 + i / 10 - 214, alpha=1 - i, shadow=False))
        self.rail = {}                                 # who looks out where
        self.gull = Actor("gull-standing", END + 22, ROWS[1] + 6, flies=False, full=0, way=-1)
        self.tip = KeyPlate("space", "Slide", self.thor, -30, 0)
        self.tip.show()
        self.can, self.did, self.with_mouse, self.more_at = {}, 0, False, 0      # how often he got something right, and when he last did anything
        self.wasted = 0                                # how many rows in a line had a bag too many
        self.told_at = -9                              # when he last heard that nobody is there yet
        self.new = None                                # the counter he has never been at
        self.builds("counter")

    def builds(self, what):
        """What he bought gets put up."""
        if what == "counter":
            row = next(row for row in (1, 2, 0) if row not in self.tables)     # the one in the back is the last, because the line on top is in front of it
            self.tables = sorted(self.tables + [row])
            it = Actor("counter", (FRONT + END) / 2, ROWS[row] + 12, z=-13, shadow=False)
            if self.has:
                it.thump(4)
                self.new = row, "New counter"
            if row == 0:                               # they'd stand right behind the bags this line asks for
                for who in list(self.rail.values()):
                    self.ducks(who)
        elif what == "crate_chips":
            for bag in self.stock:
                bag.remove()
            self.stock = None                          # that's enough for the whole day
            Actor(what, STOOL - 4, ROWS[1] + 8.5, z=SEAT - 1, shadow=False).pop(1.4)
        else:
            Actor(what, 26, ROWS[0] + 6 if what == "poster" else ROWS[2] + 16).pop(1.5)
        self.has.append(what)

    # ---- the day

    def play(self):
        """Five bags for the first five, and with that money he buys a whole box. The clock starts with the first dollar."""
        if self._acting:
            return                                     # behind the start sign demo() does all of it
        self.first = self.comes(1, "chips", 480, stops=270)
        self.point(self.first)
        self.call("Press Space to slide a bag over")
        yield self.until(lambda: self.out)
        self.call("Wait for the money to slide back")
        yield self.until(lambda: self.count)
        self.point()
        self.first, self.clock = None, self.day
        self.run(self.ferry_comes())
        self.news("6:45", "The ferry's here, and everybody on it is hungry", 4)
        yield 1.8
        for i in range(BAGS - 1):
            self.comes(1, "chips", 668 + GAP * i, fast=150, waits=9)
        yield self.until(lambda: not self.lines[1] or self.lines[1][0].x < 330, 8)
        if self.lines[1]:                              # somebody fast has sold all five by now
            self.news("Hold Space for more bags", "Let go when there's one for everybody", 6)
        yield self.until(lambda: not self.stock and not self.arm and not self.out or not self.lines[1], 14)
        self.after(0.5, self.crowds)
        yield from self.offer(("crate_chips", 5), title="Somebody sells a whole box" if self.stock else "Your five bags are gone", sub="%s to pay the 5 dollars" % ("Click" if self.with_mouse else "Press Space"))
        yield from self.when(82)
        yield from self.offer(("counter", 5))
        self.pace = 0.95
        self.news("Now you have two counters", "Get the money at both, before it falls off", 6)
        self.after(9, self.news, "6:55", "A long line makes everybody want one even more", 4)
        yield from self.when(64)
        yield from self.offer(("poster", 10), ("cocoa_machine", 10))
        self.news("7:05", "The school buses are here, and everybody gets off at once", 5)
        self.most = 3
        yield from self.when(48)
        yield from self.offer(("counter", 10))
        self.sun_comes()
        self.news("7:15", "The sun's up, and school starts in ten minutes", 5)
        yield from self.when(24)
        yield from self.ferry_leaves()

    def crowds(self):
        """People come to every counter, first one by one and in threes when the school buses are here."""
        due = [2, 0, 0]
        while self.open:
            for row in self.tables:
                due[row] -= 0.1
                line = self.lines[row]
                if due[row] <= 0 and len(line) < (8 if self.sails else 12) and self.room(row) > 0 and len(self.faces) > (12 if self.sails else 4) and not (self.sails and row == 0):
                    many = min(random.choice((1, 1, 2, 3)) if self.most > 1 else 1, len(self.faces) - 4, self.room(row))
                    start = max([668] + [who.x + GAP for who in line])
                    for i in range(many):
                        self.comes(row, None, start + GAP * i)
                    due[row] = many * random.uniform(0.8, 1.4) * self.pace * (0.85 if "poster" in self.has else 1) * (1 - 0.12 * self.ahead())
            yield 0.1

    def room(self, row):
        """How many more fit into a line before the last one stands behind the end of the counter, where no bag gets to."""
        place = FIRST
        for who in self.lines[row]:
            place = max(place, who.stops) + GAP
        return int((END - place) // GAP) + 1

    def comes(self, row, wants=None, x=668, stops=0, fast=80, sells=None, waits=None):
        """Somebody who wants something walks up to a counter."""
        if not wants:
            wants = "cocoa" if "cocoa_machine" in self.has and chance(0.22) else "chips"
        waits = waits or WAITS + 0.7 * self.lost_rounds
        who = Actor(self.faces.pop(0), x, ROWS[row], face="west", row=row, wants=wants, coming=False, push=0, waits=waits, most=waits,
                    stops=stops, fast=fast, sells=sells, wish=None)
        self.wishes(who)
        self.lines[row].append(who)
        return who

    def wishes(self, who):
        """What he wants, over his head."""
        if not who.sells:
            who.wish = Actor(who.wants + "_wish", who.x, who.y, shadow=False)
            who.attach(who.wish, 0, -77)

    def offer(self, *things, title="Somebody sells things for your store", sub=None):
        """People come by who sell something for the store. He slides the money to the one he wants."""
        sellers = []
        for (what, dollars), row in zip(things, self.tables[-2:]):
            who = self.comes(row, "bill", stops=300 + 130 * len(sellers), fast=230, sells=what)     # two of them never stand in front of each other
            who.costs = dollars
            who.lift(Actor("table" if what == "counter" else what, who.x, who.y))
            who.say("%s, $%d" % (SELLS[what], who.costs), None, big=True)
            sellers.append(who)
        if not sub:
            sub = "Go to the one you want and pay for it" if len(things) > 1 else "Go over there and pay for it" if sellers[0].row != self.row else "%s to pay for it" % ("Click" if self.with_mouse else "Press Space")
        self.news(title, sub, 5)
        self.can["pay"] = 0
        bought = lambda: [who for who in sellers if who.sells is None]
        yield self.until(bought, 13)
        for who in sellers:
            if who.sells:
                if not bought():
                    # everybody sees the whole day, also somebody who doesn't get it
                    who.say("Just pay me now", 1.5)
                    self.gets_it(who)
                else:
                    self.goes_off(who, 190)
        yield 0.3

    def sun_comes(self):
        """The sun breaks through the fog, and the whole sea turns gold."""
        self.run(self.turns_gold())
        self.fog_goes = True

    def turns_gold(self):
        far, morning, near = self.gold
        while far.alpha < 1:
            far.alpha = near.alpha = min(1, far.alpha + 0.005)
            yield
        morning.remove()

    # ---- the ferry

    fog_goes = False

    def ferry_comes(self):
        self.sound("ship_horn")
        for part in (self.ferry, self.side):
            part.glide(414, part.y, 4.2)
        yield 4.2
        self.sound("hull")
        for spot in (1, 3, 6):
            self.run(self.looks_out(spot, False))
            yield 0.5

    def looks_out(self, spot, hungry):
        """Somebody pops up at the rail, and when he has his bag it's the next one's turn."""
        x = self.ferry.x + SPOTS[spot]
        who = Actor(self.faces.pop(0), x, SIDE - 1, z=SIDE - 1 - DECK - 46, face="south", shadow=False, push=0, spot=spot, down=False, wants="chips" if hungry else None, coming=False, wish=None, sells=None, row=0)
        self.rail[spot] = who
        for i in range(8):
            who.z += 5.75
            yield
        if hungry:
            # his hangs on the side of the ferry, because the line on top is right over his head
            who.wish = Actor("chips_wish", who.x, SIDE + 3, z=SIDE + 3 - DECK + 7, shadow=False)
            who.swings = 5
        return who

    def ferry_leaves(self):
        """It glides past behind the counter in the back, and everybody on it wants one last bag."""
        self.sails = 0.01
        for who in list(self.lines[0]):
            self.goes_off(who, 250)
        self.sound("ship_horn")
        self.shake(3, 0.6)
        self.news("Throw everybody on the ferry a bag", None, 6)
        for who in list(self.rail.values()):
            self.ducks(who)
        yield 1.2
        self.sails, self.pace = 10, 1.3
        if self.row:
            self.new = 0, "Ferry"
        for spot in range(8):
            self.run(self.fills(spot))
            yield 0.12
        self.after(3, self.gull_flies)
        yield from self.when(3.5)
        self.open = False
        yield from self.when(0.1)
        self.clock = None
        yield from self.last_one()

    def fills(self, spot):
        """One place at the rail. There's always somebody, as long as he's in front of the counter."""
        while True:
            x = self.ferry.x + SPOTS[spot]
            if x < FRONT + 6:
                break
            if x < END and self.faces:
                yield from self.looks_out(spot, True)
                yield self.until(lambda: spot not in self.rail)
                yield random.uniform(0.5, 1.4)
            else:
                yield 0.2

    def ducks(self, who):
        """Down behind the side of the ferry."""
        if self.rail.get(who.spot) is who:
            del self.rail[who.spot]
        if who.wish:
            who.wish.remove()
            who.wish = None
        who.down = True
        self.leaving.append(who)

    def gull_flies(self):
        self.gull.stop()
        self.gull.flies = True

    def last_one(self):
        """The gull sits down like a customer, too fat to fly, and he can even pay."""
        for line in self.lines:
            for who in list(line):
                self.goes_off(who, 200)
        yield 0.8
        gull = self.gull
        gull.flies, gull.flip = False, False
        gull.stop()
        self.fatter()
        gull.x, gull.y, gull.z = 660, ROWS[1], 14
        self.point(gull)
        self.call("One more customer", "The gull ate %d bags, and now he wants to pay" % self.eaten if self.eaten > 1 else "The gull's hungry, too")
        yield gull.glide(330, ROWS[1], 2.2)
        gull.row, gull.sells, gull.coming, gull.wants, gull.stops, gull.push, gull.waits, gull.fast = 1, None, False, "chips", 330, 0, 99, 10
        gull.wish = None
        self.first = gull
        self.lines[1].append(gull)
        bill = self.score
        yield self.until(lambda: self.score > bill, 7)
        self.point()
        yield 0.5
        self.sound("school_bell")
        yield self.banner("The first bell", "It's 7:25, and everybody has to go to class", 2)
        self.closes("The first bell", "You started with five bags of chips, and now you have $%d." % self.score)

    # ---- everything that moves

    def update(self, dt):
        if self.mouse and self.mouse != self.pointer:
            self.pointer = self.mouse
            self.goes(self.nearest(self.mouse[1]))
        self.thor.y += (ROWS[self.row] + 6 - self.thor.y) * min(1, dt * 22)
        # the ferry goes up and down a little in the water, and everybody on it too
        self.ferry.z = 1.6 * math.sin(self.time * 1.3)
        self.side.z = SIDE - WATER + self.ferry.z
        for fog in list(self.fog):
            fog.x -= fog.fast * dt * (9 if self.fog_goes else 1)
            if self.fog_goes:
                fog.alpha -= 0.12 * dt
                if fog.x < -200 or fog.alpha <= 0:
                    self.fog.remove(fog)
                    fog.remove()
            elif fog.x < -200:
                fog.x += 1060
        if self.sails:
            self.sails = min(46, self.sails + 1.6 * dt)
            for part in [self.ferry, self.side] + list(self.rail.values()):
                part.x -= self.sails * dt
                if getattr(part, "wish", None):
                    part.wish.x = part.x
        for who in list(self.rail.values()):
            if self.sails and who.x < FRONT + 4:
                self.ducks(who)
        if self.cup:
            self.pours(dt)
        elif self.arm:
            self.piles(dt)
        for row in self.tables:
            self.stand(row, dt)
        for who in list(self.leaving):
            self.walks_off(who, dt)
        for bag in list(self.out):
            self.slides(bag, dt)
        for coin in list(self.coins):
            self.comes_back(coin, dt)
        if self.gull and self.gull.flies:
            self.hunts(dt)
        self.helps()

    # ---- the key over his head

    def helps(self):
        """The next thing to do. What he can do by now only comes back after a mistake, or when he stands still."""
        what = None
        if not self.over and not self._acting:
            what = self.next_thing()
        if what and self.can.get(what[0], 0) >= 3 and self.time - self.did < 3:
            what = None
        self.shown = what and what[0]
        if what:
            key = what[1]
            if self.with_mouse:
                key = "click" if key == "space" else "mouse"
            self.tip.show(key, *what[2:])
        else:
            self.tip.show()

    def next_thing(self):
        """What he has to know it for, the key, the word, and if it's time."""
        if self.cup:
            return "cocoa", "space", "Let go" if self.cup.lit else "Hold"
        here = self.waiting(self.row)
        if self.arm:
            return "hold", "space", "Let go" if self.enough() else "Hold"
        falls = [coin for coin in self.coins if coin.x < FRONT + 40]
        if [coin for coin in falls if coin.row == self.row]:
            return None
        if falls:
            return "money", self.way(falls[0].row), "Money"
        if self.new and [who for who in self.waiting(self.new[0]) if who.x < END]:
            return "new", self.way(self.new[0]), self.new[1]
        for row in [self.row] + [row for row in self.tables if row != self.row]:
            sells = [who for who in self.waiting(row) if who.sells and who.x < 600]
            if sells:
                return ("pay", "space", "Pay $%d" % sells[0].costs) if row == self.row else ("go", self.way(row), "Pay")
        here = [who for who in here if who.x < END]
        if here:
            if here[0].wants == "cocoa":
                return "cocoa", "space", "Hold"
            if here[0] is self.first:
                return "slide", "space", "Slide"
            return "hold", "space", "Hold", len(here) > 3 or here[0].x < FIRST + 40
        rows = [row for row in self.tables if [who for who in self.waiting(row) if who.x < END]]
        return ("go", self.way(rows[0]), "Sell") if rows else None

    def way(self, row):
        return "up" if row < self.row else "down"

    def learns(self, what):
        self.can[what] = self.can.get(what, 0) + 1

    def forgets(self, what):
        self.can[what] = min(1, self.can.get(what, 0))

    def stand(self, row, dt):
        """A line moves up to the counter. On wet planks one bump goes through all of them."""
        stop, before = FIRST, None
        for who in [w for w in self.leaving if w.row == row and w.push > 0] + self.lines[row]:
            if before and before.push > who.push and who.x - before.x < 30:
                who.push, who.x = before.push * 0.94, max(who.x, before.x + 26)
                who.angle = 12
            if who.push > 0:
                who.x += who.push * dt
                who.push -= 950 * dt
                who.angle = max(0, who.push * 0.07)
            before = who
            if who not in self.leaving:
                stop = max(stop, who.stops)
                if who.push <= 0 and who.x > stop:
                    who.x = max(stop, who.x - who.fast * dt)
                    who.angle = 0
                stop += GAP
        line = self.lines[row]
        if line and line[0].x < FIRST + 4 and not line[0].coming and line[0] is not self.first and not line[0].sells:
            who = line[0]
            who.waits -= dt
            who.bar = max(0.1, who.waits / who.most)
            if who.waits < 0:
                who.say("Never mind", 1.2)
                self.forgets("go")
                self.loses(who, "", "People at the front of the line don't wait long, so be fast.")
                self.goes_off(who, 100)

    def walks_off(self, who, dt):
        if getattr(who, "down", False):
            who.z -= 190 * dt
            if who.z < -36 if who.y < SIDE else who.z < -60:
                self.is_gone(who)
        elif who.push <= 0:
            who.face = None
            who.angle = 0
            who.x += who.fast * dt
            if who.x > 684:
                self.is_gone(who)

    def is_gone(self, who):
        """He's off the pier, and later he can come back."""
        if getattr(who, "away", False):
            return
        who.away = True
        self.leaving.remove(who)
        self.faces.append(who.picture)
        for thing in list(who.carrying):
            thing.remove()
        who.remove()

    def goes_off(self, who, fast):
        """Back where he came from, behind the others."""
        if who in self.lines[who.row]:
            self.lines[who.row].remove(who)
            if who.wish:
                who.wish.remove()
                who.wish = None
            who.bar = None
            who.y -= 5
            who.fast = fast
            self.leaving.append(who)

    # ---- the bags and the money

    def slides(self, bag, dt):
        """Down the counter to whoever it's for."""
        if bag.flies:
            return
        bag.x += 390 * dt
        to = bag.to
        if to and to.gone:
            to = bag.to = None
        if not to:
            to = bag.to = next((who for who in self.waiting(bag.row) if who.x > bag.x and who.wants == bag.picture), None)
            if to:
                to.coming = True
        if to and bag.x >= to.x - 14:
            if to in self.rail.values():
                self.run(self.jumps_up(bag, to))
            else:
                self.out.remove(bag)
                self.gives(to, bag)
        elif bag.x > END:
            self.out.remove(bag)
            self.eats(bag)

    def jumps_up(self, bag, to):
        """Up into the hands of somebody on the ferry, if the gull isn't faster."""
        bag.flies = True
        yield bag.toss(to.x - self.sails * 0.34, SIDE + 4, 0.34, 30, 66)
        if bag not in self.out:
            return
        self.out.remove(bag)
        if self.rail.get(to.spot) is not to or not to.wish:
            return bag.remove()
        to.lift(bag)
        self.count += 1
        self.sound("sold")
        to.wish.remove()
        to.wish = None
        self.burst("stars", (to.x, DECK - 50), 3)
        money = Actor("bill", to.x, SIDE + 4, z=60, row=0, worth=3, age=0, shadow=False)
        self.after(0.8, self.ducks, to)
        yield money.toss(to.x - 14, ROWS[0] + 13, 0.36, 18, TOPS)
        self.coins.append(money)

    def hunts(self, dt):
        """The gull flies along the ferry and snaps bags out of the air. With one in his mouth he can't take another one."""
        gull = self.gull
        gull.full -= dt
        gull.x += gull.way * (70 if gull.full > 0 else 125) * dt
        if self.ferry.x + 170 < FRONT + 60:
            # the ferry is gone, so there's nothing left to stand on and he sits down where he sat before
            gull.flies, gull.flip = False, False
            self.fatter()
            gull.toss(END + 22, ROWS[1] + 6, 1.1, 40)
            return
        if gull.x > min(END - 20, self.ferry.x + 170) and gull.way > 0 or gull.x < FRONT + 40 and gull.way < 0:
            gull.way = -gull.way
        gull.flip = gull.way > 0
        gull.y, gull.z = ROWS[0] + 14, 66 + 6 * math.sin(self.time * 5)
        if not self.fat:
            gull.picture = "gull" if self.time * 5 % 1 < 0.5 else "gull-flap"
        if gull.full > 0:
            return
        for bag in list(self.out):
            if bag.flies and bag.z > 34 and abs(bag.x - gull.x) < 24 + 7 * self.fat:
                self.out.remove(bag)
                bag.stop()
                bag.to.coming = False
                bag.fly_into(gull, 0.08, 4)
                gull.full = 1.3
                self.eaten += 1
                self.fatter()
                gull.pop(1.4)
                self.loses((gull.x, max(48, gull.y - 90)), "Snap", "The gull can only eat one bag at a time, so send him one and the rest gets through.")
                break

    def gives(self, who, bag):
        """He has it, slides back on the wet planks and bumps everybody behind him."""
        if who is self.gull:
            return self.pays_at_last(bag)
        if who.sells:
            bag.remove()
            return self.gets_it(who)
        if bag.bar is not None and bag.bar < 0.8:
            bag.remove()
            who.say("It's empty", 1.4)
            self.loses(who, "", "Keep holding Space until the cocoa lights up.", 1)
            return self.goes_off(who, 100)
        if bag.bar is not None:
            self.learns("cocoa")
        bag.bar, bag.lit = None, False
        who.lift(bag)
        self.count += 1
        worth = 4 if who.wants == "cocoa" else bag.pays
        self.coins.append(Actor("bill" if worth > 1 else "coin", who.x - 16, ROWS[who.row] + 13, z=TOPS, row=who.row, worth=worth, age=0, shadow=False))
        nexts = [w for w in self.lines[who.row] if not w.coming and w is not who]
        if nexts and nexts[0].x < who.x + 60:
            nexts[0].hop(12, 0.3)                      # now he wants one even more
        self.goes_off(who, 150)
        who.push = 235

    def pays_at_last(self, bag):
        """He had a twenty under his wing the whole time."""
        self.lines[1].remove(self.gull)
        self.point()
        bag.fly_into(self.gull, 0.2, 20)
        self.after(0.3, self.gull.hop)
        bill = Actor("bill", self.gull.x - 16, ROWS[1] + 13, z=TOPS, row=1, worth=20, age=0, shadow=False)
        self.coins.append(bill)
        self.gull.say("Keep the change", 2)

    def gets_it(self, who):
        """He bought something for the store. Whoever doesn't have enough yet pays what he has."""
        pays = min(who.costs, self.score)
        self.score -= pays
        if pays:
            self.float("-$%d" % pays, who)
        for thing in who.drop():
            thing.remove()
        who.hush()
        if pays < who.costs:
            who.say("Pay me the rest later", 1.8)
        self.builds(who.sells)
        self.sound("crate")
        who.sells = None
        self.goes_off(who, 190)

    def comes_back(self, coin, dt):
        """The money. It lies on the edge for a moment, and then it rolls off the counter."""
        if coin.x > FRONT + 8:
            coin.x -= 300 * dt
            return
        coin.age += dt
        coin.lit = True
        if abs(self.thor.y - ROWS[coin.row]) < 16:
            self.coins.remove(coin)
            coin.toss(THOR, coin.y, 0.15, 14, 30)
            self.after(0.16, coin.remove)
            self.earns((THOR + 42, coin.y - 20), coin.worth)      # beside him, so his face stays free
        elif coin.age > EDGE + 0.5 * self.lost_rounds:
            self.coins.remove(coin)
            self.run(self.rolls_away(coin))

    def rolls_away(self, coin):
        """Over the edge of the pier. Down there somebody's happy about it."""
        self.forgets("money")
        coin.lit = False
        self.loses((coin.x + 14, coin.y - 26), "$%d fell off" % coin.worth, "Go back for the money before it rolls off the counter.")
        coin.rolls = coin.picture == "coin"
        yield coin.toss(FRONT - 16, coin.y + 10, 0.3, 12)
        yield coin.glide(FRONT + 20, 318, 0.7)
        self.sound("plop")
        x = coin.x
        coin.remove()
        yield 0.3
        fish = Actor("fish", x, 322, layer="air", shadow=False)
        fish.lift(Actor("coin"))
        yield fish.toss(x + 30, 326, 0.9, 64)
        for thing in list(fish.carrying):
            thing.remove()
        fish.remove()

    def eats(self, bag):
        """Nobody was there, so the gull gets it, and he's fatter after every bag."""
        if bag.to:
            bag.to.coming = False                      # whoever it was for still wants one
        self.eaten += 1
        self.forgets("hold")
        self.fatter()
        if not self.gull.flies:
            self.gull.glide(END + 22, ROWS[bag.row] + 6, 0.18)
        bag.toss(END + 18, ROWS[bag.row] + 7, 0.25, 16, 16)
        self.after(0.3, bag.remove)
        self.after(0.3, self.gull.pop)
        self.loses((END - 10, ROWS[bag.row]), "The gull got it", "Count the people in the line first, because the gull eats every bag that's left.", 2 if self.wasted < 3 else 4)

    def fatter(self):
        """A bigger gull after three, six and ten bags."""
        self.fat = len([n for n in (3, 6, 10) if self.eaten >= n])
        self.gull.picture = ("gull-standing", "gull_fat", "gull_fatter", "gull_huge")[self.fat]

    # ---- what he does

    def nearest(self, y):
        return min(self.tables, key=lambda row: abs(ROWS[row] - 10 - y))

    def goes(self, row):
        """To another counter."""
        if row in self.tables and row != self.row and not self.cup and not self.arm:
            self.learns("go")
            if [coin for coin in self.coins if coin.row == row]:
                self.learns("money")
            self.row, self.did = row, self.time
            if self.new and row == self.new[0]:
                self.new = None
            self.sound("step_wood")

    def press(self, key):
        self.with_mouse = False
        if key == "up":
            self.goes(max([row for row in self.tables if row < self.row] or [self.row]))
        elif key == "down":
            self.goes(min([row for row in self.tables if row > self.row] or [self.row]))
        elif key == "space":
            self.takes()

    def click(self, x, y, thing):
        self.with_mouse = True
        self.goes(self.nearest(y))
        self.takes()

    def waiting(self, row):
        """Whoever has nothing yet and nothing on the way, from the front to the back."""
        them = list(self.rail.values()) if self.sails and row == 0 else self.lines[row]
        # whoever sells something gets his money first, so he never has to take chips for everybody in front of him
        return sorted([who for who in them if not who.coming and (who.wish or who.sells or who is self.gull)], key=lambda who: who.x - 900 * bool(who.sells and who.x < 600))

    def takes(self):
        """The first bag on his arm, or a cup when the first one wants cocoa."""
        if self.cup or self.arm:
            return
        self.did = self.time
        them = self.waiting(self.row)
        if self.stock and not them:                    # the first five are to learn it with, so none of them gets lost
            if self.time > self.told_at + 1.5:
                self.told_at = self.time
                self.sound("deny")
                self.thor.wiggle()
                self.float(self.why_not(), (THOR + 50, self.thor.y - 76))
            return
        if them and them[0].wants == "cocoa":
            self.cup = Actor("cocoa", THOR + 28, ROWS[self.row] + 13, z=TOPS, row=self.row, to=None, pays=4, flies=False, bar=0, shadow=False)
            return
        self.since = self.more_at = self.time
        if not self.one_more():
            self.sound("deny")
            self.thor.wiggle()
            self.float("No bags left", (STOOL + 14, ROWS[1] - 40))

    def why_not(self):
        """Why no bag goes out right now, while he still has some of his first five."""
        if self.lines[self.row]:
            return "One bag for each person"           # everybody he sees here gets one already
        return "More people are coming" if self.clock else "Wait for somebody"

    def one_more(self):
        """The next thing on his arm. It comes off the stool, and for somebody who sells something it's money."""
        n = len(self.arm)
        if n and self.first and self.first is not self.gull:
            return False                               # only one for the very first one, so nothing can go wrong
        them = [who for who in self.waiting(self.row) if who.wants != "cocoa"]
        empty = self.stock is not None and not self.stock
        sells = n < len(them) and them[n].sells or empty and not n and [who for who in them if who.sells]
        if not sells and empty:
            return False
        if not sells and self.stock and n and n >= len(them):
            return False                               # and nobody gets two of them
        if not sells and self.stock:
            self.stock.pop().remove()
        z = SEAT + 9 * len(self.stock) if self.stock is not None else 40
        x, y = (THOR, self.thor.y + 3) if sells else (STOOL, ROWS[1] + 9)
        self.arm.append(Actor("bill" if sells else "chips", x, y, z=z, row=self.row, to=None, pays=PAYS[n], flies=False, shadow=False, scale=1 if sells else 0.9))
        self.sound("paper")
        return True

    def enough(self):
        """One for everybody who waits here, or he has no more."""
        n = len(self.arm)
        return n >= min(len(PAYS), len([who for who in self.waiting(self.row) if who.wants != "cocoa"])) or self.stock is not None and not self.stock

    def down(self):
        return self.held("space") or self.mouse_down

    def piles(self, dt):
        """One more bag as long as he holds the key, and when he lets go they go off like a train."""
        n = len(self.arm)
        for i, bag in enumerate(self.arm):
            k = min(1, dt * 26)
            bag.z += (24 + 10 * i - bag.z) * k
            bag.x += (THOR + 26 + math.sin(self.time * 9) * i * 0.7 - bag.x) * k
            bag.y = self.thor.y + 3 + i / 100
        if self.down():
            if n < len(PAYS) and self.time > self.more_at + (SPARE + 0.4 * self.lost_rounds if self.enough() else PILE):
                # on time, also when a picture takes longer
                self.more_at = self.time if self.enough() else self.more_at + PILE
                self.one_more()
        else:
            self.run(self.lets_go(self.arm))
            self.arm = []

    def lets_go(self, bags):
        """The train. Every bag finds its own customer."""
        self.thor.play("slide", 0.35)
        them = [who for who in self.waiting(bags[0].row) if who.wants != "cocoa"]
        self.did = self.time
        self.wasted = self.wasted + 1 if len(bags) > len(them) else 0
        if self.wasted == 2 and self.clock and self.time >= self.quiet:
            self.news("One bag for each person", "%s when there's a long line" % ("Hold the button" if self.with_mouse else "Hold Space"), 5)
        if len(them) >= len(bags) > 1:
            self.learns("hold")
        if len(bags) > 3 and len(them) >= len(bags):
            self.after(0.7, self.all_of_them, len(bags))
        for i, bag in enumerate(bags):
            bag.scale, bag.z, bag.x, bag.y = 1, TOPS, THOR + 30, ROWS[bag.row] + 13
            bag.to = next((who for who in them if who.wants == bag.picture), None)
            if bag.to:
                bag.to.coming = True
                them.remove(bag.to)
            self.out.append(bag)
            self.sound("whoosh" if i == 0 else "page")
            yield APART

    def all_of_them(self, many):
        """A long train, and nothing was left for the gull. The people on the ferry like that."""
        self.float("%d at once" % many, (THOR + 60, self.thor.y - 76), "good")
        self.cheer(list(self.rail.values()) + [self.thor], 1)

    def pours(self, dt):
        """Cocoa runs as long as he holds the key. It lights up when the cup is full, and then it runs over."""
        cup = self.cup
        cup.bar += dt / 0.7
        cup.lit = cup.bar >= 0.8
        if cup.bar > 2.2:
            self.cup = None
            self.burst("drops", cup)
            self.loses(cup, "All over the counter", "Let go when the cocoa lights up.", 1)
            cup.remove()
        elif not self.down():
            self.cup = None
            cup.bar = min(1, cup.bar)
            them = self.waiting(cup.row)
            if them:
                cup.to = them[0]
                cup.to.coming = True
            self.thor.play("slide", 0.35)
            self.sound("whoosh")
            self.out.append(cup)

    def demo(self):
        """The ferry is here, five people stand in line, and he has five bags."""
        for part in (self.ferry, self.side):
            part.x = 414
        for spot in (1, 3, 6):
            self.run(self.looks_out(spot, False))
        for i in range(BAGS):
            self.comes(1, "chips", FIRST + 60 + GAP * i, fast=120)
        yield 0.9
        yield self.hold("space", PILE * 4 + 0.1)
        yield 3.2
