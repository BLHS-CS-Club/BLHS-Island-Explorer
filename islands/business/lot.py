"""Year 4. The plan of Thor's own store stands on an empty lot in lines out of gold, and every piece the money hits gets real."""
import math
import random

from minigame import Actor, Game, KeyPlate, Line, Words, clamp, people, pictures, shuffled

GUESTS = ("girl-braids boy-red-hair boy-letterman girl-curls boy-backpack boy-black-hoodie boy-teal-sweater girl-goggles girl-red-braids "
          "boy-gray-jersey boy-blond-letterman girl-blond-curls boy-teal-shirt girl-rain-jacket boy-knit-hat boy-green-hoodie "
          "girl-blue-rain-jacket boy-teal-hat").split()
people(GUESTS)
people("girl-headscarf girl-black-headscarf judge-man judge-woman-green")
LEFT, HIS, GROUND = 118, 372, 262                      # where his store begins, where the other one begins, and what both stand on
WIDE, TALL = 240, 168
ON_ROOF = GROUND - TALL + 11                           # where the giant hoodie stands, with a little sky over its hood
EDGES = (16, 48, 72, 96, 120, 144, 168, 192, 224)      # where the pieces of a row begin and end


def row(top, bottom):
    """A row of eight pieces, as left, top, right and bottom in the picture of the store."""
    return [(EDGES[i], top, EDGES[i + 1], bottom) for i in range(8)]


# what the plan is made of: what it costs, which rows of the store it is, and its pieces. empty_lot.py cuts the pictures the same way
PLAN = (("front", 32, 103, 168), ("awning", 64, 79, 103), ("sign", 72, 61, 79), ("beams", 80, 0, 61), ("upstairs", 144, 0, 61), ("lamps", 144, 0, 61))
PIECES = {
    "front": row(135, 168) + row(103, 135),
    "awning": row(79, 103),
    "sign": row(61, 79),
    "beams": row(0, 61),
    "upstairs": row(31, 61) + row(0, 31),
    "lamps": row(0, 61),
}
BIT = 48                                               # how wide the picture of a piece is
for _name, _cost, _top, _bottom in PLAN:
    if _name == "lamps":
        pictures("bits_lamps.png", BIT, 61, " ".join("lamps_%d_4" % i for i in range(8)), whole=True)
    else:
        _tall = max(b - t for l, t, r, b in PIECES[_name])
        pictures("bits_%s.png" % _name, BIT, _tall, " ".join("%s_%d_%d" % (_name, i, k) for i in range(len(PIECES[_name])) for k in range(5)), whole=True)
        pictures("store_%s.png" % _name, WIDE, _bottom - _top, "store_%s_0 store_%s_1" % (_name, _name), whole=True)
        if _name != "beams":                           # he never thought of those
            pictures("his_%s.png" % _name, WIDE, _bottom - _top, " ".join("his_%s_%d" % (_name, i) for i in range(10)), whole=True)
pictures("pigs.png", 84, 68, "pig_0 pig_1 pig_2 pig_3", whole=True)
pictures("hoodie_grows.png", 154, 105, " ".join("big_%d" % i for i in range(7)), whole=True)
for _file, _wide, _tall in (("store_lit", 240, 168), ("lot", 688, 384), ("lot_night", 688, 384), ("lot_firs", 688, 384), ("rain_sheet", 688, 384), ("lot_flash", 688, 384),
                            ("light_lamp", 120, 96), ("light_foot", 132, 60), ("light_window", 264, 60)):
    pictures(_file + ".png", _wide, _tall, _file, whole=True)

# what the line on top says about each part: when it gets built, and when it was already there once
ASKS = {"awning": ("Build the awning", "Put the awning back up"), "sign": ("Hang up the sign", "Put the sign back up"),
        "beams": ("Build the beams before the storm", ""), "upstairs": ("Build the second floor", "Build the second floor again"),
        "lamps": ("Turn on the lights upstairs", "Turn the lights on again")}
CALLED = {"front": "front", "awning": "awning", "sign": "sign", "beams": "beams", "upstairs": "second floor", "lamps": "lights"}
HOODIE, SALE, FIRST_DAY, STOCK = 10, 30, 50, 6         # what a hoodie costs, what somebody pays for it, what they pay on opening day, and how many fit on the pile
AIR = (30, 480, 670)                                   # what the giant hoodie costs for every second that's left when it comes, and the least and the most
LEAST, MOST, SHARE = 2, 42, 0.3                        # coins a second, and how much of what's in the pig comes out in one
SAVES = 5                                              # what an empty pig still has for the sewing machine and for everything the storm shakes
FLIES = 0.36                                           # seconds a coin is in the air
COINS = 18                                              # how many are in the air at the most
SPILLS, KINDER = 0.4, 0.6                              # how often a coin that hits a finished piece still rolls into the next one, and how often when he's behind
KEYS = 520                                             # how fast the keys push the ring, in pixels a second
NAIL = 6                                               # what it costs to hold something in the storm
POOR = 14                                              # with less than this in the pig nothing gets built, and then it's time to sew
RENT, KEPT = 30, 30                                    # what the lot costs, and what the pig has hidden for the storm
NIGHTS, STORMY = 0.3, 0.38                             # how dark the night is, and how dark the storm
HAT, WARNING, STORM, CALM = 39, 47, 61, 79             # when the man next door begins, when the clouds come, when it blows and when it's over
SETS, UP = 212, 146                                    # where the sun is at night, and where in the morning
SEWS = (182, 228)                                      # the sewing machine on the counter
PILE = (250, 241)
LINE = 288                                             # where people stand


def between(a, b, k):
    """A color on the way from one to the other."""
    k = clamp(k, 0, 1)
    return "#%02x%02x%02x" % tuple([int(a[i] + (b[i] - a[i]) * k) for i in range(3)])


CIRCLE = [(math.cos(a * 0.5236), math.sin(a * 0.5236)) for a in range(13)]


def ring(x, y, wide):
    return [(int(x + a * wide), int(y + b * wide)) for a, b in CIRCLE]


class Piece:
    """One piece of the plan. It has no picture before the first coin hits it."""

    def __init__(self, i, box, cost):
        self.i, self.cost, self.paid, self.actor = i, cost, 0, None
        self.box = (LEFT + box[0], GROUND - TALL + box[1], LEFT + box[2], GROUND - TALL + box[3])
        self.x, self.y = (self.box[0] + self.box[2]) / 2, (self.box[1] + self.box[3]) / 2

    @property
    def full(self):
        return self.paid >= self.cost


class Inside:
    """A part of the plan that has no picture of its own: the lights."""
    picture, x, alpha = None, LEFT + 120, 1


class Lot(Game):
    title = "Your own store"
    how = "The gold lines are the plan for your own store. Steer the money over them to make it real, and sell hoodies so it doesn't run out. Get all 7 parts done by morning."
    controls = [("arrows", "steer the money"), ("space", "hold it, then a lot comes at once"), ("mouse", "the money follows it, hold the button for a lot at once")]
    arrows_by = "mouse"
    goals = (3, 6, 7)
    first_star = (3, 2, 2)                             # the lesson alone is one part already, so that can't be a star
    scene = "lot"
    school = "In Entrepreneurship you write the plan for a store of your own."
    painted = [("mountain", 430, 20, 200, 120)]
    day = 106
    sounds_like = "workshop"
    moves = ["leaves"]

    def start(self):
        self.faces = shuffled(GUESTS)
        # a small laptop feels every thing on the stage, so whatever isn't there yet gets made when it comes
        self.night = Actor("lot_night", 320, 342.5, layer="floor", shadow=False)
        self.firs = Actor("lot_firs", 320, 2, z=-340, shadow=False)
        self.view = self.sun = self.shine = self.big = None
        self.glow = Actor(None, LEFT + 98, GROUND - 44, shines=0)
        self.warm = Actor("light_window", LEFT + 98, 343, z=23, layer="floor", alpha=0, shadow=False)   # what the window throws on the street
        self.foot = Actor("light_foot", 30, 343.1, z=23, layer="floor", shadow=False)
        self.post = Actor("lot_lamp", 22, 266)
        self.bulb = Actor(None, 12, 124, shines=90)
        self.halo = Actor("light_lamp", 12, 266.1, z=94, shadow=False)
        self.light = 0                                 # 0 is night and 1 is day
        self.dye = "#ffffff"
        self.parts, self.his = {}, {}
        for name, cost, top, bottom in PLAN:
            self.parts[name] = self.draws("store", name, cost, top, bottom, LEFT)
        self.plan_big = Actor("hoodie_plan", LEFT + 120, ON_ROOF, shadow=False, alpha=0.35)
        self.pumped, self.air, self.at_big = 0, 300, (LEFT + 120, GROUND - TALL - 12)
        self.price = Words("", 0, 0, color="#ffe9b0", plate=True, align="left")
        self.thor = Actor("thor", 40, 283, face="east")
        self.pig = Actor("pig_1", 88, 284, joint="bottom")
        self.inside, self.breath, self.saved, self.gush, self.due = 60, 0, 0, 0, 0
        self.money = Words("", 86, 222, color="#ffe9b0", plate=True)
        self.ring = Actor(None, 330, 288, shines=40)   # on the street, so nothing counts before he steers
        self.mark = Line([], "#ffe7a8", 2)
        self.frame = Line([], "#ffd36a", 2, alpha=0)   # goes around everything of the next part that still needs money
        self.steer = KeyPlate(None, "", self.ring, 0, -16)       # which way the money has to go
        self.hold_it = KeyPlate(None, "", self.thor, 18, -6)
        self.lesson = 0                                # 1 as long as he hasn't saved up with Space yet
        self.trail = Line([], "#e8a83c", 3, layer="air", alpha=0.5)
        self.coins = []
        self.touched = self.follows = False
        self.stock, self.paid_in, self.pile, self.queue = 0, 0, [], []
        self.sold = self.missed = 0
        self.machine = self.bag = self.renter = None
        self.loose = []
        self.windy = self.ending = 0
        self.now = 0                                   # seconds since the first hoodie was sold
        self.told, self.line_now, self.about = 0, 0, None       # until when a line stays, which one it is, and what it's about
        self.asked, self.finger, self.off_for, self.thinks, self.sewing = "front", None, 0, 0, False
        self.on = self.on_bit = None                   # what the money lands on right now
        self.rate, self.paid_at, self.steered_at, self.steered = 0, -9, -9, 330
        self.wet = None
        self.cat = Actor("cat", 384, 270)
        self.man = Actor("judge-man", 610, 278, face="west")
        self.stand = Actor("hat_stand", 574, 280)
        self.worn = {}
        self.run(self.cat_looks())
        self.dyes(0)

    def cat_looks(self):
        """She lives here. The storm is too loud for her, and in the morning she's on the roof."""
        while not self.over:
            if STORM - 6 < self.now < STORM:
                yield self.cat.glide(690, 262, 1.6)
                yield self.until(lambda: self.now > CALM + 5)
                self.cat.x, self.cat.y, self.cat.z = LEFT + 188, GROUND + 1, TALL - 6
            self.cat.picture = random.choice(("cat-blink", "cat-lick", "cat-left", "cat-right"))
            yield random.uniform(0.3, 1.2)
            self.cat.picture = "cat"
            yield random.uniform(0.6, 2)

    def draws(self, whose, name, cost, top, bottom, x):
        """One part of the plan. It's only lines until the money has hit it."""
        part = Inside() if name == "lamps" else Actor("%s_%s_0" % (whose, name), x + 120, GROUND, shadow=False)
        part.y, part.z = GROUND - 2 + top / 1000, TALL - bottom - 2
        part.name, part.cost, part.paid, part.done, part.shown = name, cost, 0, False, name != "beams"
        if name == "beams":                            # in front of the wall, and nobody sees them before the clouds come
            part.y, part.alpha = GROUND - 1.2, 0
        part.again = False                             # it was there once, and somebody took it
        part.box = (x, GROUND - TALL + top, x + WIDE, GROUND - TALL + bottom)
        many = len(PIECES[name])
        part.bits = [Piece(i, box, cost / many) for i, box in enumerate(PIECES[name])] if whose == "store" else []
        return part

    # ---- the money

    def flow(self):
        """How many coins come out in a second. The more people buy, the more it is, and an empty pig only drips."""
        return clamp(self.inside * SHARE, SAVES if self.at_work or self.loose or self.bag or self.sheets and self.on is self.parts["beams"] else LEAST, MOST)

    def aims(self, dt):
        """The arrows push the ring around, or it follows the mouse."""
        across, down = self.arrows
        if across or down:
            self.follows, self.touched, self.eases, self.still = False, True, 0.7, 0
            self.push = min(KEYS, self.push + 2600 * dt)   # a short tap is a small step
            self.going = min(self.push, self.slows(across))
            step = self.going * dt * (0.7071 if across and down else 1)
            self.ring.x, self.ring.y = clamp(self.ring.x + across * step, 60, 630), clamp(self.ring.y + down * step, 6, 292)
        else:
            self.push = self.going = 120
            if self.mouse_moved:
                self.follows = self.touched = True
        if self.follows and self.mouse:
            self.ring.x, self.ring.y = clamp(self.mouse[0], 60, 630), clamp(self.mouse[1], 6, 292)
        elif self.touched and not (across or down):
            self.eases -= dt
            self.still += dt
            # whoever stands still next to it for a moment gets brought over once, and the first lesson never leaves anybody alone
            if self.goal and 2.5 < self.still < (6 if self.clock else 999):
                self.ring.toward(self.goal[0], self.goal[1], 160 * dt)
            self.settles(dt)
        if abs(self.ring.x - self.steered) > 20:
            self.steered, self.steered_at = self.ring.x, self.time
        self.turns = (self.turns + 1) % 4
        if self.turns % 2 == 0:                        # every second frame is enough, and a small laptop has less to do
            x, y = self.ring.x, self.ring.y
            thing, bit = self.on, self.on_bit = self.what_is_at(x + self.blown(), y)   # it lights up when the money really lands on something
            if thing is None:
                thing, bit = self.on, self.on_bit = self.close_by(x + self.blown(), y)
            self.at_work = thing is self.machine and thing is not None
            self.mark.points = ring(x, y, 12 + math.sin(self.time * 6) * 1.5)
            self.mark.color = "#fff6d8" if thing and not (bit and bit.full) else "#b98a4e"

    push, going, eases, turns, at_work = 120, 120, 0, 0, False
    still, goal = 0, None                              # how long he didn't press an arrow, and where the ring should go when it isn't there

    def slows(self, across):
        """With the keys the ring goes along a row just as fast as the money can fill it. Up and down is quicker, and over what's paid for it flies."""
        thing, bit = self.what_is_at(self.ring.x + self.blown(), self.ring.y)
        if not thing or bit and (bit.full or self.breath > 0 or self.loose or self.bag):
            return KEYS
        if not bit:                                    # the machine, her bag, the hoodie, or something the wind has loosened
            return 150
        if not across or self.rate < 6:
            return 260
        return clamp((bit.box[2] - bit.box[0]) * self.rate / (bit.cost - bit.paid + 1), 60, 320)

    def settles(self, dt):
        """With the keys nobody stops exactly right, so the ring slides on to the next thing that needs money by itself."""
        x, y, best, side = self.ring.x, self.ring.y, None, self.blown()
        thing, bit = self.what_is_at(x + side, y)
        if thing and not (bit and bit.full):
            if thing is self.bag or thing is self.big:          # they don't stand still, and he helps a little there too
                to = self.at_big if thing is self.big else (self.bag.x, self.bag.y - 14)
                self.ring.toward(to[0] - side, to[1], 80 * dt)
            return
        for to, reach in self.targets() if self.eases > 0 else ():
            far = math.sqrt((to[0] - side - x) ** 2 + (to[1] - y) ** 2) - reach
            if far < 0 and (best is None or far < best[0]):
                best = far, to
        if best:
            self.ring.toward(best[1][0] - side, best[1][1], 320 * dt)

    def blown(self):
        """How far the wind moves the money right now. After holding its breath the pig spits so hard that it doesn't matter."""
        return 0 if self.breath > 0 or self.gush > 0 else self.windy

    def targets(self):
        """The middle of everything that takes money right now, and from how far away the ring slides there."""
        out = [((flap.x_mid, flap.y_mid), 70) for flap in self.loose]
        if self.bag:
            out.append(((self.bag.x, self.bag.y - 14), 60))
        if self.machine and self.stock < STOCK:
            out.append(((SEWS[0], SEWS[1] - 14), 52))
        if self.big and self.pumped < self.air:
            out.append((self.at_big, 64))
        for name, cost, top, bottom in PLAN:
            part = self.parts[name]
            if self.open(part):
                out += [((bit.x, bit.y), 48) for bit in part.bits if not bit.full]
        return out

    def open(self, part):
        """If this part takes money. The front comes first, and the lights need walls to hang on."""
        if part.name != "front" and self.clock is None:
            return False
        return part.shown and not part.done and (part.name != "lamps" or self.upstairs_done())

    def nose(self):
        a = math.radians(self.pig.angle)
        big = (28 + 3.5 * self.fat()) * self.pig.scale
        up = (22 + 2 * self.fat()) * self.pig.scale
        return self.pig.x + math.cos(a) * big + math.sin(a) * up, self.pig.y - math.cos(a) * up + math.sin(a) * big

    def fat(self):
        """0 is a thin pig and 3 is one that's nearly a ball."""
        return 0 if self.inside < 24 else 1 if self.inside < 65 else 2 if self.inside < 115 else 3

    def holds_breath(self, dt):
        """While he holds Space nothing comes out, and then everything at once. After too long it sneezes."""
        pressing = self.held("space") or (self.mouse_down and self.touched)
        rate = self.flow()
        if self.hiccups > 0:                           # he hit Space over and over, and for a moment nothing comes out
            self.hiccups -= dt
            self.breath = 0
            return 0
        if pressing and self.breath >= 0:
            self.breath += dt
            self.saved += rate * dt
            self.pig.scale = 1 + min(0.32, self.breath * 0.15)
            self.pig.x = 88 + math.sin(self.time * 60) * self.breath * 0.9
            if self.breath > 2.6:
                self.sneezes()
            return 0
        if not pressing and self.breath:
            if self.breath > 0.4:
                self.lesson = 0
            if self.breath > 0.2:
                self.gush = self.saved
                self.sound("gush")
            if 0 < self.breath < 0.35 and self.clock:
                self.taps = [at for at in self.taps if self.time - at < 4] + [self.time]
                if len(self.taps) > 4:
                    self.taps, self.hiccups, self.gush = [], 2, 0
                    self.pig.say("Hic!", 1.2)
                    self.sound("coughs")
                    self.tells("Hold Space for a second, then let go", "Short taps give the pig hiccups", 3)
            self.breath = self.saved = 0
            self.pig.x = 88
        self.pig.scale += (1 - self.pig.scale) * min(1, dt * 9)
        if self.gush > 0:
            self.gush -= rate * 2.6 * dt
            return rate * 2.6
        return rate

    taps, hiccups = (), 0                              # when he only tapped Space, and how long nothing comes out because of it

    def sneezes(self):
        """It held its breath too long."""
        self.breath = -0.01
        self.inside = max(0, self.inside - self.saved * 0.6)
        self.saved = 0
        self.sound("sneeze")
        self.shake(4)
        self.pig.say("Achoo!", 1)
        self.burst("sparks", self.nose(), 16)
        for i in range(8):
            self.spits(random.randint(150, 460), random.randint(150, 290), 0, False)

    def flows(self, dt):
        rate = self.rate = self.holds_breath(dt)
        self.inside = max(0 if self.parts["front"].done else 30, self.inside - rate * dt)   # the first try can't go wrong
        self.pig.picture = "pig_%d" % self.fat()
        x, y = self.nose()
        want = clamp(math.degrees(math.atan2(self.ring.y - 60 - y, max(40, self.ring.x - x))), -44, 16)
        self.pig.angle += (want - self.pig.angle) * min(1, dt * 8)
        # the more comes out the harder it pushes, and with a full pig he hangs on it like on a fire hose
        shakes, flies = math.sin(self.time * 40), clamp((rate - 30) / 14, 0, 1)
        self.thor.angle = -clamp(rate / 9, 0, 6) + shakes * rate / 40 - flies * 16
        self.thor.z = flies * (6 + 4 * math.sin(self.time * 13))
        self.thor.x = 40 - flies * 5
        if self.breath <= 0:
            self.pig.x = 88 - clamp(rate / 14, 0, 5) + shakes * flies * 1.5
        worth = 1 if rate <= 24 else 2 if rate <= 48 else 3
        self.due += rate * dt
        self.trail.wide = 2 if rate < 9 else 3 if rate < 20 else 4 if rate < 40 else 6
        while self.due >= worth:
            self.due -= worth
            self.spits(self.ring.x + random.uniform(-5, 5), self.ring.y + random.uniform(-5, 5), worth, self.gush > 0)
        if self.inside < 3 and self.clock and self.breath <= 0:
            self.empty += dt
            if self.empty > 1.1:                       # there's hardly anything in it, and it lets him know
                self.empty = 0
                self.pig.scale = 0.88
                self.burst("dust", (x, y), 3)
                self.sound("coughs")
        many = int(self.inside + 0.5)
        if many != self.many:
            self.many, self.money.text = many, "Money $%d" % many
            self.money.color = "#ffe9b0" if many > 12 else "#ff9a86"

    many, empty = None, 0

    def spits(self, x, y, worth, strong):
        coin = next((c for c in self.coins if c.on_way > 1), None)
        if not coin:
            if len(self.coins) >= COINS:
                return
            coin = Actor("coin", 0, 0, layer="air", shadow=False)
            self.coins.append(coin)
        coin.on_way, coin.worth, coin.strong, coin.start, coin.end = 0, worth, strong, self.nose(), (x, y)
        coin.wind = 0 if strong else self.windy
        coin.high = 26 + math.sqrt((x - coin.start[0]) ** 2 + (y - coin.start[1]) ** 2) * 0.16
        coin.picture = "coin" if worth < 2 else random.choice(("bill", "coin"))
        coin.alpha = 1
        coin.scale = 0.62 if coin.picture == "coin" else 0.7

    def coins_fly(self, dt):
        """They're all on their way at the same time, so when the ring moves the whole stream bends."""
        way = []
        for coin in self.coins:
            if coin.on_way > 1:
                continue
            coin.on_way += dt / FLIES
            k = min(1, coin.on_way)
            coin.x = int(coin.start[0] + (coin.end[0] - coin.start[0]) * k + coin.wind * k * k)
            coin.y = int(coin.start[1] + (coin.end[1] - coin.start[1]) * k - coin.high * 4 * k * (1 - k) + 5)
            coin.angle = int(k * 10) * 30
            if coin.on_way > 1:
                coin.alpha = 0
                if coin.worth:
                    self.lands(coin, coin.end[0] + coin.wind, coin.end[1], coin.worth)
            elif coin.worth:
                way.append((k, coin.x, coin.y - 5))
        if self.turns % 2:
            way.sort()
            self.trail.points = [self.nose()] + [(x, y) for k, x, y in way] if len(way) > 1 else []

    def what_is_at(self, x, y):
        """What a coin hits there, the most important thing first, and which piece of it."""
        for flap in self.loose:
            if abs(x - flap.x_mid) < 22 and abs(y - flap.y_mid) < 20:
                return flap, None
        if self.bag and abs(x - self.bag.x) < 22 and abs(y - self.bag.y + 14) < 22:
            return self.bag, None
        if self.machine and abs(x - SEWS[0]) < 30 and abs(y - SEWS[1] + 14) < 20:
            return self.machine, None
        if self.big and self.pumped < self.air and abs(x - self.at_big[0]) < 34 and abs(y - self.at_big[1]) < 30:
            return self.big, None
        full = None
        for name, cost, top, bottom in PLAN:
            part = self.parts[name]
            if self.open(part) and part.box[1] - 4 <= y < part.box[3] + 4:
                for bit in part.bits:
                    if bit.box[0] - 3 <= x < bit.box[2] + 3 and bit.box[1] - 4 <= y < bit.box[3] + 4:
                        if not bit.full:
                            return part, bit
                        full = full or (part, bit)
        return full or (None, None)

    def upstairs_done(self):
        """The whole store stands, and only the lights and the beams can still be missing."""
        return self.parts["upstairs"].done and self.parts["sign"].done and self.parts["awning"].done

    def lands(self, coin, x, y, worth):
        thing, bit = self.what_is_at(x, y)
        if thing is None:
            thing, bit = self.close_by(x, y)
        if thing is None:
            self.missed += worth
            if y > 236:
                self.burst("sparks", (x, y), 2)
            else:
                self.bounces(coin, x, y)
            return
        self.clinks += 1
        if thing is self.machine:
            self.sews(coin, worth)
        elif thing is self.big:
            self.pumps(worth)
        elif bit:
            behind = self.clock and self.score < self.now / 17
            if bit.full and (random.random() > (KINDER if behind else SPILLS) or not self.next_to(thing, bit)):
                self.missed += worth
                self.bounces(coin, x, y)
                return
            self.paid_at = self.time
            self.pays(thing, bit, worth)
        else:                                          # her bag, or something the wind has loosened
            thing.left -= worth
        if self.clinks % 3 == 0:
            self.burst("sparks", (x, y), 1)

    clinks = 0

    def close_by(self, x, y):
        """A bit beside it counts, too. In the first lesson it can be further away, and after a lost round even more."""
        if not self.touched:                           # nothing counts before he steers
            return None, None
        near = 20 if self.clock else 40 + 6 * self.lost_rounds
        for to, reach in self.targets():
            if abs(x - to[0]) < near + 12 and abs(y - to[1]) < near + 12:
                thing, bit = self.what_is_at(*to)
                if thing and not (bit and bit.full):
                    return thing, bit
        return None, None

    def bounces(self, coin, x, y):
        """There's nothing to pay for, so the coin falls down on the street."""
        if len(self.coins) < COINS - 4 or len([c for c in self.coins if c.on_way > 1]) > 4:
            coin.on_way, coin.worth, coin.wind, coin.alpha = 0, 0, 0, 1
            coin.start, coin.end, coin.high = (x, y), (x + random.randint(-46, 46), random.randint(268, 290)), 16

    def next_to(self, part, bit):
        """The pieces right next to this one that still need money. So nobody can pay for all of it from one place."""
        return [b for b in part.bits if not b.full and abs(b.x - bit.x) < 34 and abs(b.y - bit.y) < 34]

    def pays(self, part, bit, worth):
        """A coin in one piece. What's left over rolls into the piece next to it."""
        while worth > 0 and not part.done:
            if bit.full:
                empty = self.next_to(part, bit)
                if not empty:
                    self.missed += worth
                    return
                bit = random.choice(empty)
            some = min(worth, bit.cost - bit.paid)
            worth -= some
            bit.paid += some
            part.paid += some
            if bit.cost - bit.paid < 0.01:
                bit.paid = bit.cost
            self.grows(part, bit)
            if bit.full:
                self.sound("piece")
                if all(b.full for b in part.bits):
                    self.stands(part)

    def grows(self, part, bit):
        """What the money hits gets real, from the middle of the piece out to its edges."""
        k = bit.paid / bit.cost
        if not bit.actor:
            l, t, r, b = PIECES[part.name][bit.i]
            bit.actor = Actor("%s_%d_4" % (part.name, bit.i), bit.x, GROUND, shadow=False)
            bit.actor.y, bit.actor.z = part.y + (0.6 if part.name == "lamps" else 0.0005), TALL - b - 2
        if part.name == "lamps":                       # the windows go on one after the other
            bit.actor.alpha = 1 if bit.full else 0.15 + k * 0.4
            if bit.full:
                self.sound("switch")
        else:
            bit.actor.picture = "%s_%d_%d" % (part.name, bit.i, int(k * 4))
        if bit.full:
            bit.actor.pop(1.15)

    def stands(self, part):
        """Boom. This part is real now."""
        part.done, part.paid = True, part.cost
        if self.about == part.name:                    # the line on top was about this one
            self.told, self.line_now = 0, 0
        self.counts()
        self.clears(part)
        if part.picture:
            part.picture, part.alpha = "store_%s_1" % part.name, 1
        x, y = (part.box[0] + part.box[2]) / 2, part.box[3]
        self.freeze(0.05)
        self.shake(4)
        self.sound("boom")
        for i in range(5):
            self.burst("dust", (part.box[0] + 20 + i * 50, y), 4)
        self.praise((x, part.box[1] + 14), {"front": "Your front!", "beams": "Strong!", "lamps": "Lights on!"}.get(part.name, "Done!"))
        for who in self.queue:
            who.hop(12, 0.3)
        if part.name == "front":
            self.glow.shines, self.warm.alpha = 130, 1
            self.machine = Actor("cloth", SEWS[0], SEWS[1], shadow=False)
            self.machine.y, self.machine.z = GROUND - 1, GROUND - 1 - SEWS[1]
            self.machine.hop(12, 0.3)
        elif part.name == "sign":
            name = (self.name or "").upper()
            part.word = Words(("%s'S HOODIES" % name) if 0 < len(name) <= 10 else "MY STORE", LEFT + 120, part.box[1] + 16, color="#ffe6a6")
        elif part.name == "lamps":
            self.run(self.lights_go_on())
            self.run(self.smokes())
        elif part.name == "beams":
            self.run(self.hides_beams())
        if self.now < HAT and part.name in ("awning", "sign", "upstairs"):
            self.man.say(None, 1.6, "says-dots")       # he's been looking over here the whole time
        if part.name != "beams" and self.now >= HAT and self.now < STORM:
            self.after(2.5, self.copies, part.name)

    def praise(self, at, text):
        """Something went right. Points don't count here, so nothing gets multiplied."""
        self.float(text, at, "good")
        self.sound("right")

    def counts(self):
        self.score = len([p for p in self.parts.values() if p.done]) + (self.pumped >= self.air)

    def clears(self, part):
        """The whole part gets one picture again."""
        for bit in part.bits:
            if bit.actor:
                bit.actor.remove()
                bit.actor = None

    def lights_go_on(self):
        if not self.shine:
            self.shine = Actor("store_lit", LEFT + 120, GROUND, shadow=False, alpha=0)
            self.shine.y = GROUND - 1.5
        for seconds, on in ((0.1, 1), (0.12, 0), (0.1, 1), (0.3, 0.2), (0.1, 1)):
            if not self.parts["lamps"].done:           # the wind can take them while they still flicker
                break
            self.shine.alpha = on
            self.sound("switch")
            yield seconds
        self.shine.alpha = 1 if self.parts["lamps"].done else 0

    def smokes(self):
        """Somebody made a fire upstairs."""
        while self.parts["upstairs"].done and not self.over:
            self.burst("smoke", (LEFT + 58, GROUND - TALL - 4), 2)
            yield random.uniform(0.7, 1.1)

    # ---- the store sells

    def sews(self, coin, worth):
        """Every ten coins a hoodie jumps out and onto the pile."""
        if self.stock >= STOCK:
            self.missed += worth
            self.bounces(coin, SEWS[0], SEWS[1] - 14)
            return
        self.paid_in += worth
        if self.clinks % 4 == 0:
            self.sound("clink")
        if self.paid_in >= HOODIE:
            self.paid_in -= HOODIE
            self.stock += 1
            it = Actor("hoodie", SEWS[0], GROUND - 0.5, z=GROUND - SEWS[1] + 8, shadow=False, ready=False)
            self.pile.append(it)
            self.machine.pop(1.15)
            self.sound("sews")
            self.run(self.piles(it, len(self.pile) - 1))

    def piles(self, it, i):
        yield it.toss(PILE[0] + i % 2 * 5, GROUND - 0.5 + i / 100, 0.3, 30, GROUND - PILE[1] + i * 6)
        it.ready = True

    def customers(self):
        """The more of the store they can see, the more people come."""
        while not self.over:
            many = len([p for p in self.parts.values() if p.done and p.name != "beams"])
            wait = 1 / (0.36 + 0.1 * many) if self.now < CALM else 1 / (0.95 + 0.09 * many)
            if STORM - 2 < self.now < CALM or self.ending:
                # in the storm somebody only comes when the pig is empty, so there's always a way to get money again
                if self.sheets and self.inside < POOR and not self.queue and (self.loose or self.next_part()):
                    self.arrives(True).say("I need a hoodie", 2.4)
                yield 0.5
                continue
            if len(self.queue) < (6 if self.now < CALM else 9) and self.faces:
                self.arrives()
            yield wait * random.uniform(0.7, 1.3)

    def arrives(self, wet=False):
        face = next((name for name in self.faces if wet and "rain" in name), self.faces[0])
        self.faces.remove(face)
        who = Actor(face, 690, LINE, waits_for=12 + 3 * self.parts["awning"].done, there=False, looks=0, tint=self.dye)
        self.queue.append(who)
        return who

    def lines_up(self, dt):
        """Everybody moves up, and the first one buys as soon as there's a hoodie on the pile."""
        for i, who in enumerate(self.queue):
            x = 292 + i * 33
            if abs(who.x - x) > 3:
                fast = 420 if self.ending else 190
                who.x += clamp(x - who.x, -fast * dt, fast * dt)
                who.face = "west" if x < who.x else "east"
            else:                                      # at the end they turn around to us
                who.face, who.there = "south" if self.ending else "north", True
        for who in list(self.queue):
            if who.there and self.now > 0 and self.now < STORM - 2:
                who.waits_for -= dt
                who.bar = who.waits_for / 15 if who.waits_for < 6 else None
                if who.waits_for <= 0:
                    self.queue.remove(who)
                    who.bar = None
                    who.say("I'm cold", 1.4)
                    self.run(self.goes(who, 700))
            if who.there and self.his and self.his["front"].done and not self.stock and self.now < STORM - 2:
                who.looks += dt
                if who.looks > 3 and who in self.queue:
                    self.queue.remove(who)
                    who.bar = None
                    self.run(self.buys_hat(who))
        first = self.queue[0] if self.queue else None
        self.dry = self.dry + dt if first and first.there and not self.stock and self.clock else 0
        self.next_sale -= dt
        if self.queue and self.next_sale <= 0 and not self.ending:   # in the last picture nobody leaves the row
            who = self.queue[0]
            ready = [it for it in self.pile if it.ready]
            if who.there and ready:
                self.next_sale = 0.42 if self.now < CALM else 0.3
                self.queue.pop(0)
                self.pile.remove(ready[-1])
                self.stock -= 1
                self.run(self.buys(who, ready[-1]))

    next_sale, dry, poor = 0, 0, 0                     # until the next one can buy, how long there was nothing to buy, and how long the pig has been empty

    def buys(self, who, it):
        """It's on in a second, and the money flies back into the pig."""
        who.bar = None
        yield it.toss(who.x, who.y + 0.5, 0.26, 22, 14)
        it.remove()
        on = Actor("hoodie_on", 0, 0, shadow=False)
        who.attach(on, 0, -12)
        who.hop(14, 0.3)
        self.sold += 1
        self.sound("right")
        self.run(self.pays_back(who.x))
        yield 0.35
        yield from self.goes(who, 700)

    def buys_hat(self, who):
        """There's nothing to buy here, and next door there's nobody in line."""
        yield who.glide(HIS + 150, who.y - 9, abs(HIS + 150 - who.x) / 190)
        yield 0.5
        who.attach(Actor("straw-hat", 0, 0, shadow=False), 0, -55)
        who.hop(12, 0.3)
        self.sound("deny")
        self.float("$20", (560, 214), "bad")
        yield from self.goes(who, 700)

    def pays_back(self, x):
        bill = Actor("bill", x, 246, layer="air", shadow=False)
        yield bill.toss(92, 256, 0.45, 60)
        bill.remove()
        price = SALE if self.now < CALM else FIRST_DAY
        self.inside += price
        self.pig.scale = 1.2
        self.sound("gulp")
        if self.sold < 4 or self.sold % 5 == 0:
            self.float("$%d" % price, (96, 214), "good")

    def goes(self, who, x):
        name = who.picture
        who.face = "east" if x > who.x else "west"
        yield who.glide(x, who.y - 12, abs(x - who.x) / 170)
        self.faces.append(name)
        who.remove()

    # ---- what happens in this night

    def play(self):
        self.run(self.helps())
        self.tells("Steer the money over the gold lines", None, 99)
        yield self.until(lambda: self.parts["front"].done)
        yield 0.7
        self.tells("Now into the sewing machine", "A hoodie costs $%d and sells for $%d" % (HOODIE, SALE), 99)
        self.arrives()
        self.asked = "machine"
        self.point(self.machine)
        yield self.until(lambda: self.sold)
        self.point()
        self.clock = self.day
        self.run(self.customers())
        self.tells("Every hoodie you sell fills the pig", "The pig pays for your store", 3)
        yield self.until(lambda: self.now > 13 and self.inside > 15 or self.now > 17)
        self.lesson = 1
        self.tells("Hold Space for a second, then let go", "A lot comes at once, and that's good when it has to be fast", 7)
        yield self.until(lambda: self.now > 24 or not self.told)
        self.lesson = 0
        yield self.until(lambda: self.now > 24)
        yield from self.rent(RENT)
        yield self.until(lambda: self.now > HAT)
        self.run(self.next_door())
        yield self.until(lambda: self.now > WARNING)
        self.warns()
        yield self.until(lambda: self.now > STORM)
        yield from self.storm()
        yield from self.morning()

    def demo(self):
        """The front comes out of the gold lines, piece by piece, and somebody buys the first hoodie."""
        yield 0.4
        bits = self.parts["front"].bits
        for bit in bits[7::-1] + bits[8:]:             # along the bottom to the left, and back over it to the right
            while not bit.full:
                yield from self.drives(bit.x, bit.y)
        yield self.until(lambda: self.queue, 3)
        if self.queue:
            self.queue[0].x = 420
        yield from self.drives(SEWS[0], SEWS[1] - 14)
        yield self.until(lambda: self.sold, 4)
        yield 1.4

    def drives(self, x, y):
        """Only for the demo. It holds the arrow keys until the ring is there."""
        for i in range(40):
            if abs(x - self.ring.x) > 11:
                yield self.hold("right" if x > self.ring.x else "left", 0.07)
            elif abs(y - self.ring.y) > 9:
                yield self.hold("down" if y > self.ring.y else "up", 0.07)
            else:
                break
        yield 0.05

    def helps(self):
        """Whoever just looks at it gets shown where the money should go, and that every piece needs some."""
        yield self.until(lambda: self.touched, 4)
        if not self.touched:
            self.point(self.parts["front"])
            yield self.until(lambda: self.touched)
            self.point()
        stuck, before = 0, -1
        while not self.parts["front"].done:
            paid = self.parts["front"].paid
            stuck = 0 if paid - before > 0.5 else stuck + 0.5
            before = paid if paid - before > 0.5 else before
            if stuck > 2.4:
                left = [bit for bit in self.parts["front"].bits if not bit.full]
                self.tells("Every piece needs money, so keep moving", None, 99)
                self.point(Actor(None, left[0].x, left[0].y))
                stuck = 0
            yield 0.5

    def rent(self, much):
        """The woman who owns the lot wants her rent. She walks up and down while she waits, and she doesn't wait long."""
        who = self.renter = Actor("judge-woman-green", -40, 294, tint=self.dye)
        who.face = "east"
        yield who.glide(150, 294, 1.4)
        self.bag = Actor("rent_bag", 176, 294.5, z=12, shadow=False, left=much)
        label = Words("Rent $%d" % much, 176, 249, color="#ffe9b0", plate=True)
        self.tells("Rent! Steer the money into her bag", "If she leaves without it, she takes a part of your store", 7, "bag")
        self.sound("rent")
        who.say("Rent, please", 2)
        long = 13 + 2 * self.lost_rounds
        left, way = long, 1
        while left > 0 and self.bag.left > 0:
            left -= self.dt * (0.4 if self.poor > 0.8 else 1)     # while he's sewing with an empty pig she's patient
            who.x += way * 38 * self.dt
            if not 136 < who.x < 270:
                who.x, way = clamp(who.x, 136, 270), -way
            who.face = "east" if way > 0 else "west"
            self.bag.x = label.x = who.x + 24 * way
            who.bar = left / long
            label.text = "Rent $%d" % max(0, self.bag.left)
            yield
        who.bar, paid = None, self.bag.left <= 0
        label.remove()
        self.bag.remove()
        self.bag = None
        if paid:
            self.praise(who, "Paid!")
            self.sound("coins")
            who.say("Thank you", 1.4)
        else:
            self.loses(self.newest(), "She took your %s", who)
        yield 0.6
        who.face = "west"
        yield who.glide(-60, 294, 2)
        who.remove()
        self.renter = None

    def newest(self):
        built = [self.parts[name] for name, *_ in PLAN if self.parts[name].done and name not in ("front", "beams")]
        return built[-1] if built else None

    def loses(self, part, text, who=None, sub="Putting it back up costs half"):
        """This part is only a drawing again. The boards are still lying around somewhere, so putting it back up costs half."""
        if not part or not part.done:
            return
        # without a second floor there's no wall for the lights to hang on, so they go along, also the ones that were only half paid
        for gone in [part] + ([self.parts["lamps"]] if part.name == "upstairs" else []):
            self.clears(gone)
            if gone.done and not gone.again:
                gone.again, gone.cost = True, gone.cost / 2
            gone.done, gone.paid = False, 0
            for bit in gone.bits:
                bit.paid, bit.cost = 0, gone.cost / len(gone.bits)
        self.counts()
        if part.picture:
            flying = Actor(part.picture, part.x, GROUND + 1, z=part.z, shadow=False, layer="air")
            part.picture = "store_%s_0" % part.name
            self.run(self.carried(flying, who))
        if part.name == "sign":
            part.word.remove()
        if self.shine and not self.parts["lamps"].done:
            self.shine.alpha = 0
        self.sound("wrong")
        self.tells(text % CALLED[part.name], sub, 3)
        self.shake(3)

    def carried(self, part, who):
        """She walks away with it over her head, or the wind takes it."""
        if who:
            yield part.toss(who.x, 296, 0.4, 20, 70)
            while not who.gone and who.x > -50:
                part.x = who.x
                yield
        else:
            self.run(self.spins(part))
            yield part.toss(760, 200, 1.1, 90, 120)
        part.remove()

    def spins(self, part):
        while not part.gone:
            part.angle += 300 * self.dt
            yield

    def next_door(self):
        """The man from the hat store has a pig now too, and the same plan."""
        self.tells("The hat man builds a store of his own", "People who wait too long for a hoodie buy a hat from him", 5)
        self.man.say("I had the same idea!", 2)
        for name, cost, top, bottom in PLAN:
            if name not in ("beams", "lamps"):
                part = self.his[name] = self.draws("his", name, cost, top, bottom, HIS)
                part.alpha, part.tint = 0, "#8f9ccc"   # only Thor's own plan is out of gold
        self.his_pig = Actor("pig_1", 690, 281, flip=True, tint="#b98a5c")
        self.run(self.brings_pig())
        for k in range(10):
            for part in self.his.values():
                part.alpha = k / 9 * 0.6
            yield 0.05
        yield 0.8
        for name in ("front", "awning", "sign", "upstairs"):
            if self.parts[name].done:
                self.copies(name)
                yield 1.6

    def brings_pig(self):
        self.his_pig.glide(566, 281, 1.2)
        yield self.stand.glide(690, 280, 0.8)
        self.stand.remove()

    def copies(self, name):
        if name in self.his and self.now < STORM + 4:
            self.run(self.fills_his(self.his[name]))

    def fills_his(self, part):
        """Whatever Thor has he has a moment later."""
        if part.done:
            return
        part.done, part.alpha, part.tint = True, 1, None
        x, y = part.x, (part.box[1] + part.box[3]) / 2
        for k in range(10):
            part.picture = "his_%s_%d" % (part.name, k)
            coin = Actor("coin", 544, 254, layer="air", shadow=False, scale=0.62)
            self.run(self.his_coin(coin, x + random.randint(-70, 70), y))
            yield 0.14
        self.sound("boom")
        self.burst("dust", (x, part.box[3]), 6)
        if part.name == "sign":
            part.word = Words("THE HAT STORE", HIS + 120, part.box[1] + 16, color="#ffe6a6")

    def his_coin(self, coin, x, y):
        yield coin.toss(x, y, 0.4, 50)
        coin.remove()

    def warns(self):
        """The beams are inside of the wall, so nobody will ever see them."""
        self.parts["beams"].shown = True
        self.tells("A storm is coming. Build the beams", "They hold up the store, and nobody will ever see them", 4, "beams")
        self.sound("thunder")

    def hides_beams(self, first=0.7):
        """They're in the wall now. You only see them again when they have to hold."""
        beams = self.parts["beams"]
        beams.alpha = 1
        yield first
        for i in range(12):
            beams.alpha = 1 - (i + 1) / 12
            yield 0.05

    def storm(self):
        """Rain, wind, and things that come loose."""
        self.sheets = [Actor("rain_sheet", x, y, layer="air", shadow=False) for x in (320, 1008) for y in (342, -42)]
        self.tells("Hold Space for a second, then let go", "The wind can't blow a lot of money to the side", 5)
        self.sound("thunder")
        self.darkness = STORMY
        self.wet = Actor("store_front_1", LEFT + 120, 342.8, z=343.8 - GROUND, angle=180, flip=True, joint="bottom", layer="floor", alpha=0, shadow=False)
        self.dyes(0)
        for who in list(self.queue):
            self.queue.remove(who)
            self.run(self.goes(who, 720))
        self.run(self.lightning())
        self.run(self.flies_by())
        if self.inside < KEPT:                         # with nothing in the pig nobody could save anything
            self.float("$%d" % KEPT, (96, 200), "good")
            self.pig.say("I hid some for the storm", 2.2)
            self.inside += KEPT
            self.pig.scale = 1.2
            self.sound("gulp")
        yield 1.2
        yield from self.rattles(self.parts["awning"], (7,), 4.8)
        yield 0.3
        yield from self.rattles(self.parts["sign"], (4,), 4.8)
        self.run(self.falls_apart())
        yield 0.5
        yield from self.rattles(self.parts["upstairs"], (9, 14), 5.8)
        while self.now < CALM - 5.4:                   # whoever is quick gets one more after the other
            built = [self.parts[name] for name in ("awning", "sign", "upstairs") if self.parts[name].done]
            yield 0.4
            if built:
                part = random.choice(built)
                yield from self.rattles(part, (random.randint(1, len(part.bits) - 1),), 3.4)
        yield self.until(lambda: self.now > CALM - 1.6)
        beams = self.parts["beams"]
        self.shake(6, 0.7)
        self.sound("rattle")
        if beams.done:
            self.run(self.hides_beams(1.2))
            self.praise((LEFT + 120, 150), "The beams hold!")
            yield 1.6
        else:
            top = self.parts["upstairs"] if self.parts["upstairs"].done else self.newest()
            self.loses(top, "The wind took your %s", None, "The beams would have held it")
            yield 1.6
            self.clears(beams)
        beams.shown, beams.alpha = beams.done, 0
        self.windy, self.darkness = 0, NIGHTS
        self.firs.x = 320
        for sheet in self.sheets:
            sheet.remove()
        self.sheets = []

    sheets = ()

    def blows(self):
        """The wind comes in gusts."""
        return (44 + 34 * math.sin(self.now * 1.7)) * (1 - 0.2 * self.lost_rounds) if STORM < self.now and self.sheets else 0

    def lightning(self):
        """Far away behind the trees. For a moment the whole view is as bright as by day, but blue, and the thunder comes a bit later."""
        self.bright = Actor("lot_flash", 320, 342.6, layer="floor", alpha=0, shadow=False)
        for x, wait in ((350, 3), (420, 4.8), (566, 3.7), (404, 9)):
            far = Actor("bolt", x, 1, z=random.randint(-128, -112), flip=x > 410, shadow=False)
            for k in (1, 1, 0.2, 0.2, 1, 1, 0.8, 0.55, 0.3, 0.12, 0):
                self.lights_up(k)
                far.alpha = 1 if k > 0.5 else 0
                yield 0.045
            far.remove()
            yield 0.4
            self.sound("thunder")
            self.shake(3, 0.4)
            yield wait
        self.bright.remove()
        self.bright = None

    bright = None

    def lights_up(self, k):
        """How much of the lightning there is, from 0 to 1. The dark goes away and everything out there turns pale blue."""
        if not self.bright or self.sun:
            return
        self.bright.alpha = k
        self.darkness = 0 if k > 0.5 else STORMY
        self.paints(between((150, 160, 214), (236, 243, 255), k), between((66, 80, 142), (58, 70, 122), k))

    def flies_by(self):
        """What the wind has found in the other streets."""
        for i in range(30):
            if not self.sheets:
                return
            it = Actor(random.choice(("planks", "paper-ball", "maple-leaf", "basket")), -20, 200, layer="air", shadow=False)
            self.run(self.spins(it))
            self.run(self.crosses(it, random.randint(130, 292)))
            yield random.uniform(0.35, 0.8)

    def crosses(self, it, y):
        it.y = y
        yield it.toss(680, y + random.randint(-50, 30), random.uniform(0.9, 1.5), random.randint(20, 80))
        it.remove()

    def rattles(self, part, which, seconds):
        """The wind gets under a piece of it. Money holds it down, and when it goes, all of it goes."""
        if not part.done:
            return
        seconds *= 1 + 0.15 * self.lost_rounds
        for i in which:
            bit = part.bits[i]
            l, t, r, b = PIECES[part.name][i]
            flap = Actor("%s_%d_4" % (part.name, i), bit.x, GROUND - 0.6, z=TALL - b, shadow=False, shines=36, left=NAIL, x_mid=bit.x, y_mid=bit.y)
            flap.circle = Line(ring(bit.x, bit.y, 17), "#ffd98a", 2)
            self.loose.append(flap)
        self.tells("The %s is coming off!" % CALLED[part.name], "Money on the loose piece, fast" if len(which) < 2 else "Money on both loose pieces, fast", seconds, "loose")
        self.sound("rattle")
        left = seconds
        while left > 0 and self.loose:
            left -= self.dt
            for flap in list(self.loose):
                flap.angle = math.sin(self.time * 34 + flap.x) * 13
                flap.y = GROUND - 0.6 + abs(math.sin(self.time * 22)) * 0.1
                flap.circle.points = ring(flap.x_mid, flap.y_mid, 15 + left / seconds * 10)
                if flap.left <= 0:
                    self.loose.remove(flap)
                    self.praise((flap.x_mid, flap.y_mid), "It holds!")
                    self.sound("knock")
                    self.ends(flap)
            yield
        if self.loose:
            for flap in self.loose:
                self.ends(flap)
            self.loose = []
            self.loses(part, "The wind took your %s")

    def ends(self, flap):
        flap.circle.remove()
        flap.remove()

    def falls_apart(self):
        """Nobody ever told him about the beams."""
        parts = [p for p in self.his.values()]
        for k in range(20):
            for part in parts:
                part.angle = math.sin(k * 1.3) * k * 0.12
            yield 0.05
        self.sound("crash")
        self.shake(7, 0.6)
        self.man.say("The beams!" if self.parts["beams"].done else "Oh no", 2)
        self.his = {}
        for part in parts:
            if part.name == "sign" and part.done:
                part.word.remove()
            self.burst("dust", (part.x, GROUND - 20), 12)
            self.run(self.flies_off(part))
            yield 0.12
        for i in range(12):
            self.run(self.hat(i))
            yield 0.07
        self.run(self.puts_on(self.pig, 100, 226, "pig"))
        self.run(self.puts_on(self.thor, 40, 222, "thor"))

    def puts_on(self, who, x, y, name):
        """One hat comes down on somebody and stays there."""
        it = Actor("straw-hat", 420, 60, layer="air", shadow=False)
        self.run(self.spins(it))
        yield it.toss(x, y, 1.3, 60)
        it.remove()
        self.worn[name] = Actor("straw-hat", x, y, shadow=False, tint=self.dye)
        self.worn[name].pop(1.2)
        self.sound("cloth")

    def wears(self):
        """The hats go along with the two of them, also when the pig gets fatter."""
        for name, hat in self.worn.items():
            who = self.pig if name == "pig" else self.thor
            up = (43 + 4 * self.fat()) * self.pig.scale if name == "pig" else 60
            a = math.radians(who.angle)
            hat.x, hat.y, hat.z = who.x + math.sin(a) * up + (12 if name == "pig" else 1), who.y + 0.1, up * math.cos(a) - (4 if name == "pig" else 0)
            hat.angle, hat.tint = who.angle, self.dye

    def flies_off(self, part):
        self.run(self.spins(part))
        part.layer = "air"
        yield part.toss(random.randint(500, 900), GROUND + 90, 1.2, 60, 40)
        part.remove()

    def hat(self, i):
        it = Actor("straw-hat", 440 + random.randint(-60, 60), 230, layer="air", shadow=False)
        self.run(self.spins(it))
        yield it.toss(random.choice((720, 700, 40, 88)), random.randint(120, 280), random.uniform(0.9, 1.6), random.randint(40, 140))
        it.remove()

    def morning(self):
        """The sun comes up right where his store was. First everything goes back up that's missing, and only when the store stands there's a roof for the hoodie."""
        self.sound("birds")
        self.run(self.gulls())
        self.faces = ["girl-headscarf", "girl-black-headscarf"] + self.faces   # they didn't stand in the rain
        self.view = Actor("lot", 320, 342, layer="floor", shadow=False)
        self.sun = Actor("sun", 381, 1, z=-SETS, shadow=False, alpha=0)
        self.run(self.helps_too())
        if not self.upstairs_done():
            part = self.next_part()
            if self.inside < 14 and not self.stock:
                self.tells("Opening day! A hoodie costs $%d now" % FIRST_DAY, "Sew some first, so there's money for the %s" % CALLED[part.name], 5)
            else:
                self.tells("Opening day! " + ASKS[part.name][part.again], "When the store stands, the giant hoodie goes on its roof", 5, part.name)
            yield self.until(self.upstairs_done)
            yield 0.5
        yield from self.hoodie_comes()

    def hoodie_comes(self):
        """The last part of the plan. It falls down flat, and then it wants air."""
        self.plan_big.alpha = 1
        flat = Actor("big_0", LEFT + 120, ON_ROOF, z=150, shadow=False)
        self.sound("whoosh")
        yield flat.toss(LEFT + 120, ON_ROOF, 0.5, 0, 0)
        flat.remove()
        if self.ending:
            return
        # whoever kept the whole store in the storm has more time, so there's more air to pay for
        self.air = int(clamp((self.clock - 4) * AIR[0], AIR[1], AIR[2]) / 10) * 10
        self.big = Actor("big_0", LEFT + 120, ON_ROOF, shadow=False)
        self.big.pop(1.2)
        self.shake(4)
        self.sound("boom")
        self.burst("dust", (LEFT + 60, GROUND - TALL + 2), 6)
        self.burst("dust", (LEFT + 180, GROUND - TALL + 2), 6)
        self.cat.hop(14, 0.3)
        self.tells("Now fill the giant hoodie on the roof", "It won't hold still, so stay on it", 5)

    def helps_too(self):
        """He has copied everything the whole night, and now he copies where the money goes. It's only one store, so that helps."""
        yield self.until(lambda: self.big or self.now > CALM + 7)
        yield 1
        self.man.say("What are you building?", 2)
        yield 2
        said = False
        while not self.ending:
            part = self.next_part()
            if part and part.name == "lamps" and not self.big:
                part = None
            if not said:
                said = True
                self.man.say("I'll pay for the lights!" if part and part.name == "lamps" else "I want to help!", 2)
            if self.time - self.paid_at < 1.5 and self.time - self.steered_at < 3:   # he only does it when he sees somebody do it
                worth = 1
                if part:
                    bit = random.choice([b for b in part.bits if not b.full])
                    worth = 3 if part.name == "lamps" else 1
                    self.after(0.4, self.his_money, part, bit, worth)
                    x, y = bit.x, bit.y
                else:
                    x, y = self.at_big
                    if self.big:
                        self.pumps(1)
                if part or self.big:
                    coin = Actor("coin" if worth < 2 else "bill", 544, 254, layer="air", shadow=False, scale=0.62)
                    self.run(self.his_coin(coin, x + random.randint(-6, 6), y))
            yield 0.16

    def his_money(self, part, bit, worth):
        """Where his coin comes down, if that part still needs it."""
        if not part.done and not self.ending:
            self.pays(part, bit, worth)

    def gulls(self):
        """They're the first ones who are awake."""
        for i in range(4):
            bird = Actor("gull", -30, 40 + i % 3 * 26, layer="air", shadow=False)
            self.run(self.flaps(bird))
            bird.glide(690, 20 + i % 2 * 40, random.uniform(6, 8))
            yield random.uniform(2, 5)

    def flaps(self, bird):
        while not bird.gone and bird.x < 680:
            bird.picture = "gull-flap" if bird.picture == "gull" else "gull"
            yield 0.22
        bird.remove()

    def dances(self):
        """The more air it has, the more it dances on the roof. at_big is where the money has to go."""
        k = self.pumped / self.air
        far = math.sin(self.time * 1.5) * (14 + 26 * k) + math.sin(self.time * 2.7) * 9
        self.big.angle = far * 0.35
        self.at_big = LEFT + 120 + far, GROUND - TALL - 10 - 42 * k

    def pumps(self, worth):
        """It lies on the roof, and with every coin it gets a bit rounder."""
        if self.pumped >= self.air or self.ending:
            return
        self.paid_at = self.time
        self.pumped = min(self.air, self.pumped + worth)
        self.big.picture = "big_%d" % int(self.pumped / self.air * 6)
        if self.clinks % 4 == 0:
            self.sound("clink")
        if self.pumped >= self.air:
            self.counts()
            self.praise((480, 64), "It stands!")
            self.sound("boom")
            self.shake(6, 0.5)
            self.run(self.opens())

    def opens(self):
        """The last picture. The money stops, the sun stands over the trees, and everybody in the street gets a hoodie and jumps."""
        if self.ending:
            return
        self.ending, self.clock = 1, None
        full = self.pumped >= self.air
        self.call()
        self.point()
        self.told = 0
        self.plan_big.alpha = 0
        self.steer.show()
        self.hold_it.show()
        for thing in [self.mark, self.frame, self.trail, self.price, self.money] + self.coins:
            thing.alpha = 0
        if self.big:
            self.big.angle = 0 if full else 10
        if full:
            self.big.pop(1.05)
            self.big.swings = 3
            self.sound("cheer_kids")
            self.pig.say("Burp", 1.2)
        self.pig.angle = self.thor.angle = self.thor.z = 0
        self.pig.scale, self.pig.x, self.thor.x = 1, 88, 40
        self.thor.face = "south"
        good = self.score > 2
        while good and len(self.queue) < 8 and self.faces:   # the whole street comes to look
            self.arrives().x = 660 + 26 * len(self.queue)
        crowd = self.queue = self.queue[:8]
        for i in range(8):
            if full:
                self.burst("confetti", (60 + i * 75, 30 + i % 3 * 26), 9)
            for who in crowd[i:i + 1] if good else ():
                who.bar = None
                who.attach(Actor("hoodie_on", 0, 0, shadow=False), 0, -12)
                who.pop(1.15)
                self.sound("cloth")
            if i == 3 and good:
                self.man.face = "south"
                self.man.attach(Actor("hoodie_on", 0, 0, shadow=False), 0, -12)
                self.man.say("I bought one, too", 2.5)
            if good:
                self.cheer(crowd[:i + 1] + [self.thor], 0.6)
            yield 0.55
        self.finish("Your store is open!" if good else "The sun is up!", "You built %d of 7 parts and sold %d hoodie%s." % (self.score, self.sold, "" if self.sold == 1 else "s"),
                    "First the plan, then the money. The most important part is one that nobody sees.")

    def paints(self, dye, firs):
        """Everything that isn't out of gold gets the color of the hour, and the trees have their own."""
        self.dye, self.firs.tint = dye, firs
        for one in [self.thor, self.pig, self.cat, self.man, self.post] + self.queue:
            one.tint = dye

    def dyes(self, k):
        """How dark it is, from the night to the day."""
        storm = self.sheets and not self.sun
        self.night.tint = "#b9c0e0" if storm else None
        self.paints(between((150, 160, 214), (255, 255, 255), k), between((66, 80, 142) if storm else (86, 104, 176), (255, 255, 255), k))
        if self.sun:
            self.night.alpha = self.halo.alpha = self.foot.alpha = 1 - k
            self.warm.alpha = 1 - k
            if self.wet:                               # the street gets dry
                self.wet.alpha = max(0, 0.34 - k)
            self.sun.z, self.sun.alpha = -SETS + (SETS - UP) * k, min(1, k * 5)
            self.sun.tint = between((255, 150, 90), (255, 255, 255), k)
            if k >= 1:                                 # it's day, and nobody needs these any more
                for one in (self.night, self.halo, self.foot, self.warm, self.glow, self.bulb):
                    one.remove()
                self.wet = self.wet and self.wet.remove()
        self.darkness = NIGHTS * (1 - k) if not storm else STORMY

    # ---- every step

    def update(self, dt):
        if self.clock is not None:
            self.now = self.day - self.clock
        if self.sun and self.light < 1:
            self.light = min(1, self.light + dt / (3 if self.ending else 17))
            self.dyes(self.light)
        self.lines_up(dt)
        if self.worn:
            self.wears()
        if self.ending:
            return
        gust = self.windy
        self.windy = self.blows()
        if gust < 44 <= self.windy:
            self.sound("wind")
        self.aims(dt)
        self.flows(dt)
        self.coins_fly(dt)
        if self.big:
            self.dances()
        self.shows(dt)
        for sheet in self.sheets:                      # four of them take turns, so there's rain everywhere
            sheet.y += 640 * dt
            sheet.x += (150 + self.windy * 3) * dt
            if sheet.y > 726:
                sheet.y -= 768
            if sheet.x > 1008:
                sheet.x -= 1376
        if self.sheets:
            self.firs.x = 320 + math.sin(self.time * 5) * 2
            self.wet.alpha = min(0.34, self.wet.alpha + 0.15 * dt)
            self.drip -= dt
            if self.drip < 0:                          # where the rain comes down on the street
                self.drip = 0.07
                self.burst("drops", (random.randint(0, 640), random.randint(222, 298)), 2)
        if self.told and self.time > self.told:
            self.told, self.line_now = 0, 0
        self.thinks -= dt
        if self.thinks < 0:
            self.thinks = 0.2
            if self.clock:
                self.says_what()
            else:
                self.first_steps()

    drip = 0

    def next_part(self):
        """What the plan needs next, from the ground up. Only the beams can't wait."""
        if self.parts["beams"].shown and not self.parts["beams"].done:
            return self.parts["beams"]
        return next((self.parts[name] for name, *_ in PLAN if self.open(self.parts[name])), None)

    def says_what(self):
        """The line on top names the one thing the money should go to now. When it goes somewhere else for a while, there's an arrow on it."""
        part, morning, first = self.next_part(), self.now >= CALM, self.queue[0] if self.queue else None
        # an empty pig and nothing to sell, then nothing else helps
        self.poor = self.poor + 0.2 if self.inside < (4 if self.bag else POOR) and not self.stock else 0
        if self.about == "loose" and not self.loose or self.about in ("bag", "beams") and self.poor > 0.8:
            self.told, self.about = 0, None            # that's over, or there's no money for it
        if self.poor > 0.8 or self.bag or self.sheets and not self.parts["beams"].done:
            self.sewing = self.poor > 0.8
        elif STORM - 3 < self.now < CALM:
            self.sewing = self.inside < POOR and self.stock < STOCK
        elif self.sewing:
            self.sewing = self.stock < 3 and self.inside < 70
        elif not self.stock:
            self.sewing = self.dry > 3 or self.inside < POOR and (morning or first is not None and first.there)
        line, over = ("Sew hoodies and fill up the pig", "Everything in the plan is built"), SEWS[1] - 34
        if self.sheets and self.stock >= STOCK:
            line = "Save the money for the morning", "Hold Space, and the pig keeps it"
        self.asked, wanted, at = "machine", self.machine, SEWS[0]
        if self.loose:
            self.asked, wanted, at, over = "loose", self.loose[0], self.loose[0].x_mid, self.loose[0].y_mid - 20
        elif self.bag and not self.sewing:
            self.asked, wanted, at, over = "bag", self.bag, self.bag.x, 240
            line = "Rent! Steer the money into her bag", "If she leaves without it, she takes a part of your store"
        elif self.sewing:
            line = "Sew hoodies, people want to buy them", "One costs $%d and sells for $%d" % (HOODIE, FIRST_DAY if morning else SALE)
            if self.bag:
                line = "The pig is empty, so sew a hoodie", "Somebody buys it for $%d, and then you can pay the rent" % SALE
            elif self.sheets and (part or self.stock < 1):
                line = "The pig is empty, so sew a hoodie", "Somebody comes through the rain and buys it for $%d" % SALE
            elif self.sheets:
                line = "Sew hoodies for the morning", "People will be waiting when the sun comes up"
        elif self.big and self.pumped < self.air:
            self.asked, wanted, at, over = "big", self.big, self.at_big[0], self.at_big[1] - 18
        elif part:
            side = self.blown()
            bit = min([b for b in part.bits if not b.full], key=lambda b: abs(b.x - side - self.ring.x) + abs(b.y - self.ring.y))
            self.asked, wanted, at, over = part.name, part, bit.x, bit.y - 14
            line = ASKS[part.name][part.again], "%d of 7 parts built so far" % self.score
            if part.name == "beams" and self.sheets:
                line = "Build the beams now", "Without them the wind takes what's on top"
        if self.big:                                   # the hoodie stands where the line is, and its price says enough
            line = None
        if not self.told and line != self.line_now:
            self.line_now = line
            self.call(*(line or ()))
        hits = self.on is wanted and not (self.on_bit and self.on_bit.full) or self.loose and self.on in self.loose
        self.off_for = 0 if hits else self.off_for + 0.2
        if self.loose:
            self.leads(at, self.loose[0].y_mid, hits)
        elif wanted is not None:
            self.leads(at - self.blown(), self.bag.y - 14 if wanted is self.bag else self.at_big[1] if wanted is self.big else over + 14 if wanted is part else SEWS[1] - 14, hits)
        if self.off_for > (0.3 if morning or self.loose else 0.8 if self.bag or self.sewing else 1.2):
            if not self.finger:
                self.finger = Actor(None, at, over)
                self.point(self.finger)
            self.finger.x, self.finger.y = at, over
        elif self.finger:
            self.point()
            self.finger = self.finger.remove()

    def first_steps(self):
        """The front and the first hoodie have no clock yet, and the keys show up there, too."""
        front, x, y = self.parts["front"], self.ring.x, self.ring.y
        if front.done:
            return self.leads(SEWS[0], SEWS[1] - 14, self.on is self.machine or self.paid_in >= HOODIE or self.stock or self.sold)
        bit = min([b for b in front.bits if not b.full], key=lambda b: abs(b.x - x) + abs(b.y - y))
        self.leads(bit.x, bit.y, self.on is front and not self.on_bit.full)

    def leads(self, x, y, hits):
        """The arrow key that brings the money there hangs at the ring, and when it's time for Space it hangs over Thor."""
        far, down = x - self.ring.x, y - self.ring.y
        fast = self.loose and abs(far) < 22 and abs(down) < 20
        there = hits or fast or max(abs(far), abs(down)) < 12
        self.goal = None if there else (x, y)
        if there or self.follows:
            self.steer.show()
        elif abs(far) > abs(down):
            self.steer.show("right" if far > 0 else "left", "Steer")
        else:
            self.steer.show("down" if down > 0 else "up", "Steer")
        if (self.lesson or fast) and self.gush <= 0 and not self.steer.text:
            self.hold_it.show("mouse" if self.follows else "space", "Let go" if self.breath > 0.6 else "Hold")
        else:
            self.hold_it.show()

    def around(self, part):
        """Everything of the next part that still needs money is inside of one frame, and it gets smaller and smaller."""
        left = [bit.box for bit in part.bits if not bit.full] if part and self.asked == part.name and not self.big else []
        self.frame.alpha = 0.65 + 0.35 * math.sin(self.time * 5) if left else 0
        if left:
            l, t, r, b = min([q[0] for q in left]), min([q[1] for q in left]), max([q[2] for q in left]), max([q[3] for q in left])
            self.frame.points = [(l, t), (r, t), (r, b), (l, b), (l, t)]

    def shows(self, dt):
        """The next part of the plan shines the most, and next to it hangs what it still costs."""
        next_up = self.next_part()
        if self.turns == 0:
            self.around(next_up)
        for name, cost, top, bottom in PLAN:
            part = self.parts[name]
            if part.picture and not part.done and part.shown:
                part.alpha = 0.86 + 0.14 * math.sin(self.time * 4) if part.paid or part is next_up else 0.55 if self.clock else 0.35
        if next_up and not self.big and (self.sold or next_up.name == "front"):
            self.price.text = "%s $%d" % (CALLED[next_up.name][0].upper() + CALLED[next_up.name][1:], next_up.cost - next_up.paid + 0.5)
            self.price.x, self.price.y, self.price.alpha = LEFT + WIDE + 8, (next_up.box[1] + next_up.box[3]) / 2 + 8, 1 if self.asked in (next_up.name, "front") else 0.5
        elif self.big and self.pumped < self.air:
            self.price.text, self.price.x, self.price.y, self.price.alpha = "Hoodie $%d" % (self.air - self.pumped), LEFT + WIDE + 8, 76, 1
        else:
            self.price.alpha = 0

    def tells(self, text, sub, seconds, about=None):
        """Something new on top for a while, and after that it's what counts again. When it's about a part, it's over as soon as that stands."""
        self.told, self.line_now, self.about = self.time + seconds, 0, about
        self.call(text, sub)

    def time_up(self):
        if not self.ending:
            self.run(self.opens())
