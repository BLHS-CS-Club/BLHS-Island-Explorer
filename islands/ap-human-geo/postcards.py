"""Where is this? Old students send Mr. Frederick postcards, and you put a pin in the map where each one is from.

places.py has the postcards, world.py knows the map, plane.py and gull.py fly over it and sea.py moves the water.

The first time there are five famous places. Every time he does well the next ones are harder:
2 is places most people don't know, 3 is two at a time that look alike, and 4 comes covered in stamps.
"""
import math
import random

from borders import LANDS
from gull import surprise
from minigame import Actor, Button, Game, Key, KeyPlate, Words, chance, clamp, pictures, shuffled
from places import CARDS, EASY, HALVES, HARD, LAST_PAIR, PAIRS, PLACES
from plane import fly, whole_trip
from sea import come_alive, splash
from world import CARD_X, CARD_Y, TALL, WIDE, called, country, miles, nearest, on_card, spot, with_comma

STAMPS = "stamp-fish stamp-boat stamp-sun stamp-gull stamp-flower stamp-mountain stamp-palm stamp-anchor".split()

pictures("cards.png", 195, 131, CARDS)
pictures("halves.png", 97, 131, ["half-" + name for name in HALVES])
pictures("stamps.png", 44, 56, STAMPS)
pictures("pins.png", 32, 32, "pin-red pin-blue pin-gold dot")
pictures("penguin.png", 48, 48, "penguin penguin-happy penguin-hiding")
# the countries that light up
pictures("lands.png", 168, 108, [name for name, x, y in LANDS])

GOALS = {1: (100, 300, 460), 2: (100, 300, 470), 3: (100, 330, 510), 4: (100, 350, 540)}

# a guess this many miles away is a hit, and one this many miles away is close
HIT = 100
CLOSE = 300
# a quick guess is worth this much more, and it's all gone after this many seconds
QUICK = 20
QUICK_SECONDS = 15
# what every stamp that's still on the card is worth, and knowing two places but mixing them up
STAMP = 5
BOTH = 50
# where the button for the next postcard stands
NEXT_Y = 292
# where a new pin goes when he has no mouse, and it's faster the longer an arrow key is down
MIDDLE = (290, 130)
SLOW = 45
FAST = 290

# whoever drops the pin sooner than this hasn't looked at the postcard, so only a close one counts
TOO_FAST = 1
# this many miles don't count after a lost round
EASIER = 200
# how long he thinks before the penguin helps, and after one, two and three lost rounds
HELP = (14, 6, 1.2, 1.2)
# how many stamps he takes off the first postcard before he gets a pin
PRACTICE = 3

HOWS = {
    3: "Two postcards that look alike. The red pin goes where the left one is from, and the blue pin where the right one is from.",
    4: "There are stamps all over the postcard. Take some off until you know the place, then put the pin there.",
}

# the postcards he has had already, so he gets new ones the next time
had = []
# the keys he knows, so they aren't round the pin all the time
knows = set()
# what was on the table in the last round, because after a lost one he gets the same ones again
last = {}


def points_for(far, same_continent):
    """100 when you hit it, and 1 less for every 25 miles. The right continent is worth 50 at least."""
    return max(50 if same_continent else 0, 100 - int(max(0, far - HIT) / 25))


def same_continent(a, b):
    return bool(nearest(*a)[1]) and nearest(*a)[1] == nearest(*b)[1]


class Postcards(Game):
    title = "Where is this?"
    called = "the postcards"
    how = "Look at the postcard, then put the pin where it's from. The closer you are, the more points you get."
    controls = [("arrows", "move the pin"), ("space", "drop it"), ("click", "or on the spot on the map")]
    scene = "world"
    goals = GOALS
    sign = "right"

    def which_year(self):
        """Which postcards he gets, and what the start sign says about them."""
        # the one that plays itself behind the start sign has no records, so it looks at his
        self.year = min(4, max(self.level, self._game.records.get("postcards", 1)))
        self.how = HOWS.get(self.year, Postcards.how)
        self.controls = ([("e", "take a stamp off")] if self.year == 4 else []) + Postcards.controls

    def _card(self):
        # the start sign gets its words before start() runs
        self.which_year()
        return Game._card(self)

    def start(self):
        self.which_year()
        self.goals = GOALS[self.year]
        self.showing = False
        self.thor = Actor("thor", 505, 297, face="south")
        # far enough away that what the penguin says isn't over Thor's face
        self.penguin = Actor("penguin", 588, 298)
        # the pin in his hand, the name of the country under it, and where he dropped it
        self.pin = None
        self.tag = None
        self.under = None
        self.dropped = None
        self.rush = 0
        self.last_mouse = None
        self.on_mouse = False
        self.held_for = 0
        self.out_of = None
        # the keys round the pin, until he knows them
        self.keys = []
        self.drop_key = KeyPlate()
        # if he has moved this pin yet, how long it has stood still, and how often he pressed Space too early
        self.moved = False
        self.still = 0
        self.early = 0
        # what a quick guess or a stamp is still worth
        self.quick = 0
        self.extra = Words("", CARD_X, CARD_Y - TALL - {3: 24, 4: 44}.get(self.year, 5), color="#f7ead0", layer="air", plate=True)
        self.stamps = []
        self.peel_key = KeyPlate(None, "", None, CARD_X, CARD_Y - TALL - 7)
        self.raining = False
        # what he got for catching the gulls, and how long it stays there
        self.caught = 0
        self.caught_until = 0
        # the postcards in front of him
        self.table = []
        # what comes down again before the next postcard
        self.litter = []
        # the sign that says what to do
        self.sign_up = False
        self.asked = ()
        self.next = None
        # the gulls that fly off with his postcards
        self.gulls = []
        self.robbed = 0
        # where the postcard on the table is from, and what the penguin says about it when he waits a long time
        self.aim = None
        self.hint = None
        # where every postcard was from, and his closest guess
        self.found = []
        self.closest = None
        come_alive(self)
        self.run(self.fidget(self.penguin))

    # ---- the story

    def play(self):
        yield 0.3
        if self.year == 3:
            yield from self.play_pairs()
        else:
            names = self.deal()
            self.goal(0, len(names))
            for n, name in enumerate(names):
                yield from self.postcard(name, n, len(names))
        yield from whole_trip(self)
        self.over_and_out()

    def deal(self):
        """Four postcards he hasn't had yet, and one that is always last."""
        if self.showing:
            return ["machu", "chichen", "lapaz", "newyork", "rainier"]
        if self.lost_rounds and self.year in last:
            return last[self.year]
        pile = EASY if self.year == 1 else HARD if self.year == 2 else EASY + HARD
        new = [name for name in shuffled(pile) if name not in had]
        if len(new) < 4:
            del had[:]
            new = shuffled(pile)
        had.extend(new[:4])
        last[self.year] = new[:4] + ["antarctica" if self.year == 2 else "rainier"]
        return last[self.year]

    def postcard(self, name, n, of):
        """One postcard, from when it lands until he has seen where it's from."""
        card = yield from self.throw_in(name, CARD_X)
        if self.year == 4:
            card.clicks = True
            yield from self.cover_up()
            if n == 0:
                # one thing at a time: first the stamps, then the pin
                self.ask("Take some stamps off first!", "Every stamp you leave on is worth %d points." % STAMP)
                full = len(self.stamps)
                yield self.until(lambda: len(self.stamps) <= full - PRACTICE, 12)
        self.ask("Where is this?", "Put the pin where the postcard is from." if n == 0 else None)
        self.take_pin("pin-red", name, CARD_X)
        self.quick = QUICK if self.year < 4 else 0
        if n == 2 and not self.showing:
            yield from surprise(self, card)
        yield self.until(lambda: self.dropped)
        pin = yield from self.land_pin()
        yield from self.uncover()
        far = yield from self.show_where(name, pin)
        self.goal(n + 1, of)
        if far <= CLOSE:
            yield from self.celebrate(card)
        self.tell(PLACES[name], guess=(pin.x, pin.y))
        yield from self.wait_for_next("Finish" if n + 1 == of else "Next postcard")
        yield from self.throw_out(card)

    def call(self, *what):
        """The signs are at the bottom here, because there are places to find all the way up to the top."""
        Game.call(self, *what, over=NEXT_Y)

    def tell(self, place, guess):
        """Says where it was and what he got for it."""
        name, points = place[0], self.won
        if points:
            # a long name only fits in one row without the last word
            title = "%s: +%d%s" % (name, points, " points" if len(name) < 23 else "")
        else:
            title = "Too %s: %s" % ("fast" if self.hasty else "far", name)
        self.call_beside(title, "Look at the picture before you drop the pin." if self.hasty else place[4], guess, self.found[-1][1])

    def call_beside(self, title, more, *spots):
        """The sign goes to the top when one of these spots is down where it always is."""
        if any(170 < x < 480 and y > 215 for x, y in spots) and not any(150 < x < 490 and y < 90 for x, y in spots):
            Game.call(self, title, more)
        else:
            self.call(title, more)

    def ask(self, *what):
        self.asked = what
        self.call(*what)
        self.sign_up = True

    def stop_asking(self):
        if self.sign_up:
            self.sign_up = False
            self.call()

    def throw_in(self, picture, x):
        """The card comes flying in and lands on the table."""
        card = Actor(picture, -130, 250, layer="air", angle=-50)
        self.sound("whoosh")
        self.run(self.turn(card, 0, 0.45))
        yield card.toss(x, CARD_Y, 0.45, 70)
        self.sound("drop")
        self.shake(1.5, 0.12)
        for side in (-0.4, 0.4):
            self.burst("dust", (x + side * WIDE, CARD_Y), 3)
        self.table.append(card)
        return card

    def throw_out(self, *cards):
        """It flies off again, and everything but the gold pins comes down."""
        for thing in self.litter:
            thing.remove()
        self.litter = []
        self.table = []
        self.penguin.picture = "penguin"
        self.sound("whoosh")
        for card in cards:
            self.run(self.turn(card, 40, 0.4))
            card.toss(card.x - 240, 260, 0.4, 50)
        yield 0.4
        for card in cards:
            card.remove()

    def turn(self, thing, end, seconds):
        """Turns a thing round until it is at an angle."""
        begin = thing.angle
        since = self.time
        while self.time < since + seconds and not thing.gone:
            thing.angle = begin + (end - begin) * (self.time - since) / seconds
            yield
        thing.angle = end % 360

    def wait_for_next(self, text):
        # not on top of a pin
        taken = any(thing.picture in ("pin-red", "pin-blue") and abs(thing.x - 320) < 65 and thing.y > 255 for thing in self.litter)
        button = Button(text, 400 if taken else 320, NEXT_Y, key="space", layer="front")
        self.next = button
        yield self.until(lambda: self.next is None, 14)
        self.next = None
        button.remove()
        self.call()

    # ---- two at a time, for the third time he plays

    def play_pairs(self):
        pairs = last.get(3) if self.lost_rounds else None
        if not pairs or self.showing:
            pairs = shuffled(PAIRS)[:2] + [LAST_PAIR]
        if not self.showing:
            last[3] = pairs
        self.goal(0, len(pairs))
        for n, (one, two, why) in enumerate(pairs):
            if chance(0.5):
                one, two = two, one
            yield from self.pair(one, two, why, n, len(pairs))

    def pair(self, one, two, why, n, of):
        """Two postcards that look alike, and a pin for each."""
        cards = []
        for name, x, pin in ((one, 51, "pin-red"), (two, 147, "pin-blue")):
            card = yield from self.throw_in("half-" + name, x)
            cards.append(card)
            card.mark = Actor(pin, x, CARD_Y - TALL + 6, layer="front")
            self.litter.append(card.mark)
        pins = []
        waited = []
        self.quick = QUICK
        for name, card, picture in zip((one, two), cards, ("pin-red", "pin-blue")):
            # the one it's about is bright, and the other one waits
            first = card is cards[0]
            for other in cards:
                other.tint = None if other is card else "#6f7c8c"
            card.hop(10)
            if first:
                self.ask("Red pin: the left postcard", "Put it where that one is from.")
            else:
                self.ask("Now the blue pin: the right postcard", "Put it where that one is from.")
            self.take_pin(picture, name, card.x)
            if n == 1 and card is cards[0]:
                yield from surprise(self, *cards)
            yield self.until(lambda: self.dropped)
            waited.append(self.held_for)
            pins.append((yield from self.land_pin()))
        for card in cards:
            card.tint = None
        quick = self.quick
        red, blue = [(pin.x, pin.y) for pin in pins]
        first, second = [spot(PLACES[name][1], PLACES[name][2]) for name in (one, two)]
        # only when he really knew both places. two pins that are far off everywhere are just far off
        mixed_up = (min(waited) >= TOO_FAST and miles(red, second) + miles(blue, first) < miles(red, first) + miles(blue, second)
                    and min(points_for(miles(red, second), same_continent(red, second)), points_for(miles(blue, first), same_continent(blue, first))) >= 50)
        for name, pin, card in zip((one, two), pins, cards):
            self.quick = quick / 2
            self.held_for = waited[len(self.found) % 2]
            far = yield from self.show_where(name, pin)
            x, y = self.found[-1][1]
            label = "%s\n%s" % (PLACES[name][0], "+%d points" % self.won if self.won else "0 points")
            if self.count:
                # the name and the miles go on one plate
                self.count.text = ""
                label += ", %s miles off" % with_comma(int(far))
            self.litter.append(Words(label, clamp(x, 60, 580), y - 34, layer="air", plate=True))
            if far <= CLOSE:
                card.hop(14)
        self.goal(n + 1, of)
        lands = called(PLACES[one][3]) + " and " + called(PLACES[two][3])
        self.call("You mixed them up! +%d for both" % BOTH if mixed_up else lands[0].upper() + lands[1:], why)
        if mixed_up:
            self.penguin.picture = "penguin-hiding"
            # he knew both places, so that's worth something
            self.score += BOTH
            self.float("+%d" % BOTH, (CARD_X, CARD_Y - TALL - 24), "good")
        yield from self.wait_for_next("Finish" if n + 1 == of else "Next postcards")
        yield from self.throw_out(*cards)

    # ---- the stamps, for the fourth time

    def cover_up(self):
        """Stamps rain down until there is hardly any picture left."""
        self.raining = True
        for i, (row, column) in enumerate(shuffled([(r, c) for r in range(3) for c in range(4)])):
            x = CARD_X - 70 + column * 47
            y = CARD_Y - TALL + 48 + row * 38
            stamp = Actor(STAMPS[i % 8], x, y - 90, layer="front", angle=random.randint(-9, 9))
            stamp.toss(x, y, 0.16, 0)
            self.stamps.append(stamp)
            self.sound("pick")
            yield 0.07
        yield 0.3
        for i in range(2 + 2 * min(2, self.lost_rounds)):
            self.peel()
        self.raining = False

    def peel(self):
        """Takes a stamp off, and it flutters away."""
        if self.stamps:
            stamp = self.stamps.pop()
            self.sound("page")
            self.run(self.flutter(stamp))

    def flutter(self, stamp):
        self.run(self.turn(stamp, random.choice((-200, 200)), 0.5))
        yield stamp.toss(stamp.x + random.randint(-60, 60), 340, 0.5, 60)
        stamp.remove()

    def uncover(self):
        """The rest of them come off once he has guessed."""
        self.quick = max(self.quick, len(self.stamps) * STAMP)
        while self.stamps:
            self.peel()
            yield 0.04

    def fidget(self, penguin):
        """The penguin can't stand still for long."""
        while True:
            yield 2 + 4 * random.random()
            penguin.flip = not penguin.flip
            penguin.hop(5, 0.18)

    # ---- the pin in his hand

    def take_pin(self, picture, name, x):
        """A new pin hops out of the postcard at x."""
        self.aim = spot(PLACES[name][1], PLACES[name][2])
        self.hint = "That's my house!" if name == "antarctica" else "I think it's in %s." % nearest(*self.aim)[1]
        self.dropped = None
        self.held_for = 0
        self.moved = False
        self.still = 0
        self.early = 0
        self.last_mouse = None
        self.under = Actor("dot", 0, 0, layer="floor")
        self.tag = Words("", 0, 0, layer="air", plate=True)
        self.pin = Actor(picture, x, CARD_Y - TALL, layer="air")
        self.out_of = (x, CARD_Y - TALL)
        self.sound("pin")

    def update(self, dt):
        if self.quick and not self.dropped and self.pin:
            self.quick = max(0, self.quick - dt * QUICK / QUICK_SECONDS)
        self.show_extra()
        self.show_what_to_press()
        pin = self.pin
        if not pin or self.dropped:
            return
        self.held_for += dt
        self.still += dt
        if self.out_of:
            # still on its way out of the postcard
            k = min(1, self.held_for / 0.4)
            x, y = self.mouse or MIDDLE
            self.move_pin(self.out_of[0] + (x - self.out_of[0]) * k, self.out_of[1] + (y - self.out_of[1]) * k)
            pin.z = 3 + 60 * math.sin(k * math.pi)
            if k == 1:
                self.out_of = None
                self.still = 0
                self.move_pin(pin.x, pin.y)
            else:
                # it's only flying over these countries
                self.tag.text = ""
            return
        dx, dy = self.arrows
        if dx or dy:
            self.moved = True
            self.on_mouse = False
            self.still = 0
            self.rush = min(1, self.rush + dt * 1.5)
            step = (SLOW + (FAST - SLOW) * self.rush) * dt
            self.move_pin(pin.x + dx * step, pin.y + dy * step)
            if "arrows" not in knows and self.rush > 0.25:
                self.learned("arrows")
        else:
            self.rush = 0
            if self.mouse and self.mouse != self.last_mouse:
                if self.last_mouse:
                    self.moved = self.on_mouse = True
                    self.still = 0
                    self.learned("arrows")
                    self.move_pin(*self.mouse)
                self.last_mouse = self.mouse
        pin.z = 3 + 1.5 * math.sin(self.time * 5)
        if pin.x > 510 and pin.y > 180:
            # he's looking for a place right where the words would be
            self.penguin.hush()
        elif self.held_for > HELP[min(3, self.lost_rounds)] and not self.robbed and not self.penguin.bubble:
            self.penguin.say(self.hint, None)

    def show_what_to_press(self):
        """The arrows hang round a pin that hasn't moved, and Space or a click under one that stands where he put it."""
        pin = self.pin
        ready = pin and not self.dropped and not self.out_of and not self.robbed
        # a little push isn't a guess yet
        away = ready and self.moved and abs(pin.x - MIDDLE[0]) + abs(pin.y - MIDDLE[1]) > 30
        move = ready and not away and ("arrows" not in knows or self.still > 3)
        if bool(move) != bool(self.keys):
            for key in self.keys:
                key.remove()
            self.keys = [Key(name, 0, 0, layer="air") for name in ("left", "right", "up", "down")] if move else []
            if ready:
                self.move_pin(pin.x, pin.y)
        if away and self.still > (3 if "space" in knows else 0.5):
            low = pin.y > 235
            self.drop_key.x = clamp(pin.x + (75 if low else 0), 265 if pin.y > 130 else 55, 585)
            self.drop_key.y = pin.y + (4 if low else 30)
            self.drop_key.show("click" if self.last_mouse and self.on_mouse else "space", "Drop it")
        else:
            self.drop_key.show()
        if self.stamps and not self.raining and not self.dropped:
            self.peel_key.show("e", "Take a stamp off", now=not pin)
        else:
            self.peel_key.show()

    def learned(self, about):
        if not self.showing:
            knows.add(about)

    def show_extra(self):
        """The line over the postcard that says what a quick guess is worth."""
        if self.time < self.caught_until:
            text = "You got %s back! +%d" % ("both" if self.caught > 10 else "it" if self.year < 3 else "one", self.caught)
        elif self.robbed:
            text = ""
        elif self.stamps and self.pin:
            text = "+%d for %d stamps left" % (len(self.stamps) * STAMP, len(self.stamps))
        elif self.quick >= 1 and self.pin:
            text = "+%d for a quick guess" % int(self.quick)
        else:
            text = ""
        self.extra.text = text

    def got_back(self):
        """Ten points for catching a gull. It says so where the postcard comes back to."""
        self.score += 10
        self.caught += 10
        self.caught_until = self.time + 2.2
        self.sound("right")

    def move_pin(self, x, y):
        pin = self.pin
        if not self.out_of and on_card(x, y):
            # nothing goes under the postcard, so the pin slides along its edge and round the corner
            if CARD_X + WIDE / 2 + 4 - x < max(16, y - (CARD_Y - TALL - 2)):
                x = CARD_X + WIDE / 2 + 4
            else:
                y = CARD_Y - TALL - 2
        pin.x = clamp(x, -10, 650)
        pin.y = clamp(y, 8, 299)
        self.under.x = pin.x
        self.under.y = pin.y + 2
        name = country(pin.x, pin.y)[0]
        self.tag.text = name
        self.tag.x = clamp(pin.x, 40, 600)
        self.tag.y = (pin.y - (56 if self.keys else 32)) if pin.y > 66 else pin.y + 20
        for key in self.keys:
            across, down = {"left": (-26, -8), "right": (26, -8), "up": (0, -36), "down": (0, 20)}[key.key]
            key.x = pin.x + across
            key.y = pin.y + down
        if pin.y > 220 and abs(pin.x - 320) < 120:
            # so the sign isn't in the way down there
            self.stop_asking()
        # Thor watches the pin, and the penguin is happy when it comes to his house
        side = pin.x - self.thor.x
        self.thor.face = "west" if side < -160 else "south-west" if side < -40 else "south" if side < 40 else "south-east" if side < 120 else "east"
        self.penguin.picture = "penguin-happy" if name == "Antarctica" else "penguin"

    def press(self, key):
        if self.gulls:
            if key == "space":
                self.gulls.pop(0)
        elif key == "e":
            self.peel()
        elif key == "space" and self.pin and not self.dropped and not self.out_of:
            self.early += 1
            if self.moved or self.early > 2:
                self.learned("space")
                self.dropped = (self.pin.x, self.pin.y)
            else:
                # he hasn't moved this pin, so show him what does that
                self.still = 9
                self.show_what_to_press()
                for arrow in self.keys:
                    arrow.hop(6)

    def click(self, x, y, thing):
        if thing and thing is self.next:
            self.next = None
        elif self.gulls:
            for gull in list(self.gulls):
                if abs(x - gull.x) < 110 and -40 < y - gull.y < 140:
                    self.gulls.remove(gull)
                    break
        elif on_card(x, y):
            if self.stamps:
                self.peel()
            elif self.table:
                min(self.table, key=lambda card: abs(card.x - x)).hop(8, 0.2)
                self.sound("page")
        elif self.pin and not self.dropped:
            self.out_of = None
            self.move_pin(x, y)
            self.dropped = (self.pin.x, self.pin.y)

    def land_pin(self):
        """It goes into the map, or into the water with a splash."""
        pin = self.pin
        self.pin = None
        for key in self.keys:
            key.remove()
        self.keys = []
        self.tag.remove()
        self.under.remove()
        self.penguin.hush()
        while pin.z > 0:
            pin.z = max(0, pin.z - 2.5)
            yield
        if country(pin.x, pin.y)[0]:
            self.sound("pin")
            self.burst("dust", pin, 5)
        else:
            self.sound("pop")
            self.run(splash(pin.x, pin.y))
        self.shake(1.5, 0.12)
        yield 0.3
        return pin

    # ---- where it is

    def show_where(self, name, pin):
        """Shows the right place, counts his points and gives back how many miles he was off."""
        self.stop_asking()
        title, lat, lon, land, why = PLACES[name]
        guess = (pin.x, pin.y)
        there = spot(lat, lon)
        self.count = None
        if land == "Antarctica" and country(*guess)[0] == land:
            there = guess
        far = miles(guess, there)
        same = same_continent(guess, there)
        self.hasty = far > CLOSE and self.held_for < TOO_FAST
        won = 0 if self.hasty else points_for(max(0, far - EASIER * self.lost_rounds), same)
        if far <= HIT:
            # right on it, so his own pin turns gold
            self.light_up(land)
            gold = pin
            gold.picture = "pin-gold"
            gold.flash()
            gold.hop(20)
        else:
            self.litter.append(pin)
            yield from fly(self, guess, there, far)
            self.light_up(land)
            gold = Actor("pin-gold", there[0], there[1], z=50, layer="front")
            while gold.z > 0:
                gold.z = max(0, gold.z - 5)
                yield
        self.found.append((title, there, gold))
        if self.closest is None or far < self.closest[1]:
            self.closest = (title, far)
        extra = int(self.quick) if won >= 50 else 0
        self.quick = 0
        self.won = won + extra
        self.score += self.won
        if won:
            self.float("+%d" % self.won, (there[0], there[1] - 26), "good" if won >= 50 else "plain")
        if won >= 50:
            self.sound("right")
            self.burst("stars", gold, 12 if far <= CLOSE else 6)
            self.thor.hop(16)
        else:
            self.sound("wrong")
            self.penguin.picture = "penguin-hiding"
        yield 0.4 if far <= CLOSE else 0.9
        gold.layer = "air"
        return far

    def celebrate(self, card):
        """A close one. The card does a flip and gets a stamp."""
        self.penguin.picture = "penguin-happy"
        self.penguin.hop(18)
        self.sound("whoosh")
        self.run(self.turn(card, 360, 0.5))
        yield card.toss(CARD_X, CARD_Y, 0.5, 60)
        card.angle = 0
        stamp = Actor(random.choice(STAMPS), CARD_X + 72, CARD_Y - TALL + 56, z=90, layer="front", angle=8)
        while stamp.z > 0:
            stamp.z = max(0, stamp.z - 9)
            yield
        self.litter.append(stamp)
        self.sound("win")
        self.shake(3, 0.2)
        card.hop(5, 0.2)
        stamp.hop(5, 0.2)
        self.burst("sparks", stamp, 10)

    def light_up(self, land):
        """The country shines on the map."""
        for name, x, y in LANDS:
            if name == land:
                it = Actor(land, x, y, layer="floor", alpha=0)
                self.litter.append(it)
                self.run(self.shine(it))

    def shine(self, land):
        """Three quick blinks, and then it glows."""
        for i in range(3):
            land.alpha = 1
            yield 0.12
            land.alpha = 0.25
            yield 0.1
        since = self.time
        while not land.gone:
            land.alpha = 0.85 + 0.15 * math.cos((self.time - since) * 4)
            yield 0.05

    # ---- the end

    def over_and_out(self):
        title, far = self.closest
        title = title.replace("The ", "the ")
        lines = ["Your best pin landed right on %s." % title if far < 40 else "Your best pin landed %s miles from %s." % (with_comma(int(far)), title)]
        # two stars are enough to get harder postcards the next time
        if self.score >= self.goals[1] and self.year < 4:
            self.best("postcards", self.year + 1)
            lines.append("The next postcards are harder.")
        self.finish("What a trip!", *lines)

    # ---- how it goes, behind the start sign

    def demo(self):
        self.showing = True
        if self.year == 4:
            yield self.until(lambda: len(self.stamps) == 12)
            yield 1.5
            for i in range(PRACTICE):
                yield self.tap("e")
                yield 0.3
        while True:
            yield self.until(lambda: self.pin and not self.dropped)
            yield 0.7
            x, y = self.aim
            for i in range(55):
                self.move_pin(self.pin.x + (x - self.pin.x) * 0.09, self.pin.y + (y - self.pin.y) * 0.09)
                yield
            yield self.tap((x, y))
            yield self.until(lambda: self.next, 8)
            yield 1.6
            yield self.tap("space")
