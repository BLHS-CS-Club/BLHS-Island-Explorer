"""The story he tells in year 2. The moon falls asleep, it gets dark, and he runs from A to Z to wake it up."""
import math
import random

from hands import Part
from minigame import Actor, KeyPlate, Words, clamp
from theater import FEET, MIDDLE, SLOTS, X

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
# what comes, after how many seconds of running, and how much of it: seconds of wind, pixels of sea, or how high a castle is
WAY = (("wind", 2.4, 0.6), ("wind", 2.2, 0.6), ("sea", 2.4, 300), ("sea", 2.7, 380), ("wind", 2.9, 0.5), ("castle", 2.2, 34), ("castle", 1.8, 34), ("sea", 1.9, 300),
       ("wind", 2.5, 0.5), ("castle", 1.8, 56), ("sea", 2.0, 380), ("wind", 2.9, 0.5), ("castle", 1.6, 56), ("sea", 1.5, 300), ("castle", 2.2, 34), ("wind", 1.9, 0.5),
       ("wind", 2.1, 0.4), ("sea", 1.6, 300), ("castle", 2.2, 56), ("wind", 1.7, 0.4), ("sea", 1.6, 380), ("castle", 2.4, 56))
SLOW, FAST = 236, 292                   # how fast he runs, in the beginning and after 40 seconds
FLAP, FALL, TOP = 210, 470, 80          # one flap, how fast he comes down, and how high the hands can carry him
QUICK, SHUT = 0.09, 1.4                 # the hands need this long to get there, and a door opens by itself after that
KNOT = "Your hands are in a knot!"
GALE = 300                              # how much faster than him the wind is
KEYS = {"front": "right", "under": "down", "over": "up"}
DOES = {"front": "Door", "under": "Boat", "over": "Fly"}
MISSED = {"front": "No door!", "under": "No boat!", "over": "Too low!"}
# the three signs of the story, before anything can go wrong
TRY = (("over", "Up is BUTTERFLY.", "You fly over things with it."), ("under", "Down is BOAT.", "It takes you over the sea."), ("front", "Right is DOOR.", "It keeps the wind out."))
DARK = 0.44                             # how dark it is while the moon sleeps
# the four clouds in front of the moon: where on the screen, and how high he stands on them
CLOUDS = (104, 28), (196, 34), (288, 40), (380, 46)
# the way back in full light: how many pixels on, what's there, and how high it is or how wide
DREAM = tuple((360 + 62 * i, "star", 40 + 22 * i) for i in range(5)) + ((470, "castle", 34), (700, "sea", 380)) + tuple((940 + 62 * i, "star", (92, 104, 100, 84, 60)[i]) for i in range(5)) + (
    (1290, "castle", 56),) + tuple((1430 + 66 * i, "star", (36, 62, 84, 96)[i]) for i in range(4)) + ((1690, "castle", 34),)
SIGN = {"front": "door", "under": "boat", "over": "butterfly", None: "butterfly"}


class Letter:
    """One letter of the story in a round lamp. It hangs on a string, or the wind carries it."""

    def __init__(self, night, letter, x, z, string=True):
        self.night, self.letter, self.string = night, letter, string
        self.lamp = Actor("night_globe_string" if string else "night_globe", x, FEET + 2, z=z, shadow=False, shines=46)
        self.sign = Words(letter, x, FEET + 2, 3, "#5a2440")
        self.put(x, z)

    def put(self, x, z):
        """z is how high the lamp hangs, and its string goes all the way up."""
        self.x, self.z = x, z
        self.lamp.x, self.lamp.z = x, z
        self.sign.x, self.sign.y = x, FEET - 6 - z

    def remove(self):
        self.lamp.remove()
        self.sign.remove()


class Piece:
    """What's in the way of one letter. ahead says how many pixels until it's there."""
    needs = None

    def __init__(self, night, letter, x, much):
        self.night, self.game = night, night.game
        # x is where it is on the stage, and that's X further than he has run when he gets there
        self.letter, self.x, self.much = letter, x + X, much
        self.done, self.lamp, self.parts, self.flaps = False, None, [], 0
        self.build()

    def build(self):
        pass

    @property
    def ahead(self):
        return self.x - X - self.night.far

    def got(self):
        """He has it. The lamp jumps into the row in front, and from now on it's a little brighter."""
        if self.lamp:
            self.night.take(self.letter, self.lamp)
            self.night.rights[self.needs] = self.night.rights.get(self.needs, 0) + 1
            self.lamp = None
        self.done = True

    def lost(self):
        """It's gone, high up over his head."""
        night = self.night
        night.rights[self.needs] = 0
        if self.needs in night.known and night.helps > 0:
            # the next one like it waits for him again
            night.helps -= 1
            night.known.remove(self.needs)
        if self.lamp:
            night.tell(MISSED[self.needs])
            self.game.run(self.night.fly_off(self.lamp))
            self.lamp = None
        self.done = True

    def remove(self):
        for part in self.parts:
            part.remove()
        if self.lamp:
            self.lamp.remove()
        self.parts, self.lamp = [], None


class Wind(Piece):
    """First the moon breathes in, and then the wind comes with a letter in it. It wants a door."""
    needs = "front"

    def build(self):
        self.state, self.curl, self.guests = "far", None, []

    def step(self, dt):
        night = self.night
        trip = 480 / (night.speed + GALE)
        if self.state == "far" and self.ahead < night.speed * (trip + 0.8):
            self.state = "in"
            night.house.breathe(1, 0.8 + 0.1)
            self.game.sound("snore")
        if self.state == "in" and self.ahead < night.speed * trip:
            self.state = "out"
            night.house.breathe(-1, trip + self.much)
            self.curl = Actor("night_wind", night.far + 680, FEET + 1, shadow=False)
            self.parts = [self.curl]
            self.lamp = Letter(night, self.letter, self.curl.x, 60, False)
            if self.letter == "P":
                self.guests = [Actor("night_bat_up", self.curl.x, FEET + 3, shadow=False) for i in range(3)]
                self.parts += self.guests
            elif self.letter == "Q":
                self.guests = [Actor("gull", self.curl.x, FEET + 3, scale=1.5, shadow=False, flip=True)]
                self.parts += self.guests
            self.game.sound("sail")
        if self.state == "out":
            self.fly(dt)
        elif self.state == "push":
            self.push(dt)

    def fly(self, dt):
        night, curl = self.night, self.curl
        curl.x -= GALE * dt
        curl.angle = 6 * math.sin(self.game.time * 14)
        self.carry(curl.x - 4, 62 + 6 * math.sin(self.game.time * 9))
        for i, guest in enumerate(self.guests):
            guest.x, guest.z = curl.x + 26 - 44 * i, 74 + 14 * math.sin(self.game.time * 8 + i * 2)
            guest.picture = ("night_bat_up", "night_bat_down")[int(self.game.time * 9 + i) % 2] if self.letter == "P" else ("gull", "gull-flap")[int(self.game.time * 9) % 2]
        gap = curl.x - night.thor.x
        if night.where == "front" and gap < 168:
            self.state, self.left = "push", self.much
            self.game.sound("knock")
            self.game.shake(3, 0.2)
            night.hands.both[0].flash()
            if self.game.time - night.when < 0.28:
                night.just_in_time()
        elif gap < 26:
            night.spin()
            self.blow_out()
            self.lost()

    def push(self, dt):
        """It blows against the door, and the door has to stay shut."""
        night, curl = self.night, self.curl
        self.left -= dt
        curl.x = night.hands.x + 76 + 4 * math.sin(self.game.time * 40)
        self.carry(night.hands.x + 40, 58 + 3 * math.sin(self.game.time * 30))
        night.hands.lean = 2.5 * math.sin(self.game.time * 36)
        for i, guest in enumerate(self.guests):
            guest.x, guest.z = night.hands.x + 44 - 34 * i, (150 if self.letter == "P" else 120)
            guest.picture = "night_bat_hang" if self.letter == "P" else "gull"
        if random.random() < dt * 14:
            self.game.burst("dust", (night.hands.x + 40, FEET - 20 - random.random() * 90), 2)
        if self.left <= 0:
            night.hands.lean = 0
            self.blow_out()
            self.got()
        elif night.where != "front":
            night.hands.lean = 0
            night.spin()
            self.blow_out()
            self.lost()

    def carry(self, x, z):
        if self.lamp:
            self.lamp.put(x, z)

    def blow_out(self):
        self.state = "over"
        self.night.house.scatter(self.curl.x - self.game.camera, FEET - 60)
        self.curl.remove()
        for guest in self.guests:
            self.game.run(self.leave(guest))
        self.parts = []

    def leave(self, guest):
        """Whoever came along with it flies off."""
        yield 0.35
        for i in range(24):
            guest.x += 9
            guest.z += 7
            if self.letter == "P":
                guest.picture = ("night_bat_up", "night_bat_down")[i // 3 % 2]
            yield 0.03
        guest.remove()


class Sea(Piece):
    """Four rows of painted waves on cranks. The letter swims on it, and only a boat can fish it out."""
    needs = "under"
    # which row, how far down the screen it stands, and how much of it you can see. he's between the first and the others
    ROWS = ("night_swell_%d_a", -6, 52), ("night_foam_%d_a", 6, 24), ("night_foam_%d_b", 12, 13)

    def build(self):
        self.rows = [Actor(name % self.much, self.x + self.much / 2, FEET + y, shadow=False) for name, y, up in self.ROWS]
        self.parts = list(self.rows)
        self.lamp = Letter(self.night, self.letter, self.x + self.much * 0.7, 22, False)
        self.wet = self.jet = None
        self.whale = None
        if self.letter == "K":
            self.whale = Actor("night_whale", self.x + self.much * 0.55, FEET + 3, z=-30, shadow=False, flip=True)
            self.parts.append(self.whale)

    def step(self, dt):
        night, now = self.night, self.game.time
        for i, (row, (name, y, up)) in enumerate(zip(self.rows, self.ROWS)):
            row.x = self.x + self.much / 2 + 9 * math.sin(now * 2.6 + i * 2.1)
            row.z = up - (68 if i == 0 else 54) + y + 3 * math.sin(now * 3.4 + i * 1.7)
        if self.lamp:
            self.lamp.put(self.x + self.much * 0.7 + 4 * math.sin(now * 2.2), (92 if self.whale else 20) + 3 * math.sin(now * 3.4))
        if self.whale and not self.jet:
            self.whale.z = -26 + 4 * math.sin(now * 3) + clamp(300 - self.ahead, 0, 160) * 0.12
        into = -self.ahead
        if -8 < into < self.much - 6:
            self.inside(into, dt)
        elif into >= self.much - 6 and not self.done:
            self.lost()
            self.done = True

    def inside(self, into, dt):
        night = self.night
        boat = night.where == "under" and night.there
        if boat:
            if self.wet:
                self.wet.remove()
                self.wet = None
            night.floats = True
            if self.whale and not self.jet and into > self.much * 0.36:
                self.fountain()
            if self.lamp and abs(into - self.much * 0.7 + 40) < 26 and (not self.whale or night.high > 20):
                self.got()
            elif self.lamp and into > self.much * 0.7 - 20:
                self.got()
        elif self.done:
            # the letter is in the row already, so he only gets wet feet
            night.sink = 12
        elif night.high < 8:
            if not self.wet:
                # splash, and Monday's duck sits on his head
                self.game.sound("splash")
                self.game.burst("drops", (self.game.camera + X, FEET - 16), 12)
                self.game.bad(None)
                self.wet = Actor("duck", night.thor.x, FEET + 2, shadow=False)
                self.parts.append(self.wet)
            night.drag, night.sink = 0.5, 26
            self.wet.x, self.wet.z = night.thor.x + 2, 38 + 2 * math.sin(self.game.time * 7)

    def fountain(self):
        """A wooden whale is under the boat, and it blows."""
        self.jet = Actor("night_jet", self.night.thor.x, FEET + 2, shadow=False)
        self.parts.append(self.jet)
        self.game.sound("blow")
        self.game.shake(3, 0.3)
        self.night.up = 330
        self.night.rides = 0.5
        self.game.run(self.squirt())

    def squirt(self):
        night, jet = self.night, self.jet
        for i in range(34):
            if jet.gone:
                return
            jet.x, jet.z = night.thor.x, night.high - 88
            self.game.burst("drops", (self.game.camera + X + random.randint(-14, 14), FEET - night.high), 1)
            yield 0.03
        jet.remove()

    def remove(self):
        super().remove()


class Castle(Piece):
    """A castle out of wood. One flap of the butterfly is enough for a low one, and a high one takes two."""
    needs = "over"

    def build(self):
        self.wall = Actor("night_castle", self.x, FEET - 3, z=self.much - 86 + 3, shadow=False)
        self.parts = [self.wall]
        self.lamp = Letter(self.night, self.letter, self.x, self.much + 58)

    def step(self, dt):
        night, gap = self.night, self.ahead
        if self.lamp:
            self.lamp.put(self.x, self.much + 58 + 2 * math.sin(self.game.time * 2 + self.x))
        if self.done or gap > 34:
            return
        if gap < -34:
            self.lost()
            self.done = True
        elif night.high < self.much - 9:
            # bonk, and he climbs over it
            night.bonk(self.much)
            self.lost()
        elif gap < 6:
            self.got()


KINDS = {"wind": Wind, "sea": Sea, "castle": Castle}


class Night(Part):
    sign, word, place, seconds, middle = "book", "BOOK", "story", None, (MIDDLE, 222)
    how, tip = "Open the book!", "Press Space."
    keys = ()

    def begin(self):
        game = self.game
        self.house, self.thor = game.house, game.thor
        self.phase, self.time, self.opened = "opening", 0, 0
        # far is how far he has run, high how high the hands carry him, and up how fast that goes
        self.far = self.high = self.up = self.sink = self.stun = self.turned = self.lift = 0
        self.speed, self.ran, self.drag, self.rides, self.floats = SLOW, 0, 1, 0, False
        # where he is on the screen, what he stands on, how high he can fly and how heavy he is
        self.at, self.ground, self.top, self.heavy = X, 0, TOP, FALL
        self.dreams, self.stars, self.flashes = [], 0, 0
        # where the hands are: over him, under him or in front of him. by is the key that holds them there
        self.where, self.by, self.when, self.there, self.tired = None, None, 0, False, False
        self.pieces, self.known, self.waits, self.afloat = [], [], 0, False
        self.lit, self.just, self.rights = 0, 0, {}
        # which sign he tries out, and how often something still waits for him after a miss
        self.asks = self.tried = self.began = 0
        self.helps = 3 + 2 * game.lost_rounds
        # after a lost round he runs slower
        self.calm = 1 - 0.07 * min(2, game.lost_rounds)
        # how long his hands are still in a knot, and when he changed them the last few times
        self.knot, self.changed, self.last, self.before = 0, [], None, None
        self.hands.far = 1
        # one spotlight on the shut curtain, and it's on his hands
        game.darkness = 0.5
        self.why = Words("", X - 120, 112, 2, "#ff9c8c", plate=True, layer="screen", alpha=0)
        self.told = 0
        self.plate = KeyPlate("space", "Open", x=MIDDLE + 116, y=214, layer="screen")

    def count(self):
        return self.phase == "running" and self.knot <= 0 and self.lit and "%d of 26 letters" % self.lit or None

    def line(self, how, tip=None):
        """What stands at the top."""
        self.how, self.tip = how, tip
        self.game.counted = self.count()
        self.game.call(how, self.game.counted or tip)

    def tell(self, why):
        """Why he didn't get that letter."""
        self.why.text, self.why.alpha, self.told = why, 1, 1.3

    def step(self, dt):
        self.time += dt
        self.told -= dt
        if self.told < 0:
            self.why.alpha = 0
        self.drag, self.afloat, self.floats = 1, self.floats, False
        getattr(self, self.phase)(dt)
        if self.knot > 0:
            self.pull(dt)
        self.house.step(dt, self.far, self.speed)

    # ---- what he presses

    def press(self):
        self.turn_to("up", "space")

    def turn_to(self, key, by=None):
        if self.phase == "opening":
            if by or key in ("up", "down"):
                self.opened += 1
                self.time = 0
                self.game.run(self.open_up(self.opened))
        elif self.phase == "flashing":
            if by or key == "up":
                self.flash()
        elif self.phase == "closing":
            self.time = 9
        elif key in ("up", "down", "right"):
            self.send({"up": "over", "down": "under", "right": "front"}[key], by or key)

    def put(self, x, y):
        """The mouse says it with a spot: over him, under him or in front of him."""
        x, y = x - self.game.camera - self.at, y - (FEET - 36 - self.high)
        if self.phase in ("opening", "flashing", "closing") or y < -34 and x < 150:
            self.turn_to("up", "mouse")
        elif y > 34:
            self.turn_to("down", "mouse")
        elif x > 10:
            self.turn_to("right", "mouse")

    def send(self, where, by):
        """There's only one pair of hands, so the last key wins."""
        if self.knot > 0:
            # pulling at it makes it tighter
            self.knot = min(1.2, self.knot + 0.25)
            return
        if where != self.last and self.phase != "trying":
            self.last = where
            self.changed = [t for t in self.changed if self.game.time - t < 1.1] + [self.game.time]
            if len(self.changed) > 3:
                self.tangle()
                return
        if where != self.where:
            self.hands.be(SIGN[where])
            self.game.sound({"front": "door_close", "under": "hull", "over": "wings"}[where])
            self.when, self.there = self.game.time, False
        elif where == "over":
            self.game.sound("wings")
        self.where, self.by, self.tired = where, by, False
        piece = self.phase == "running" and self.next_one()
        if piece and piece.needs == where:
            self.learned(where)
            piece.flaps += 1
        if where == "over" and not self.stun:
            self.flap()

    def tangle(self):
        """Somebody pressed everything at once, and now the two hands are stuck in each other."""
        self.knot, self.changed = 1, []
        if self.where:
            self.let_go()
        self.game.sound("rope")
        self.game.bad(None)
        self.game.shake(3, 0.2)

    def pull(self, dt):
        self.knot -= dt
        if self.how != KNOT:
            self.before = self.how, self.tip
            self.line(KNOT, "Let go, and they come loose.")
        self.hands.lean, self.hands.far = 16 * math.sin(self.game.time * 31), 0.5 + 0.5 * math.sin(self.game.time * 47)
        if self.knot <= 0:
            self.hands.lean = 0
            self.game.sound("pop")
            self.line(*self.before)

    def holds(self):
        return self.game.mouse_down if self.by == "mouse" else self.game.held(self.by)

    def let_go(self):
        self.where, self.there = None, False
        self.hands.be("butterfly")
        self.hands.lean = 0

    # ---- how he runs

    def ride(self, dt):
        """One step of the way: how fast he runs, how high he is, and where his hands are."""
        self.ran += dt
        self.speed = self.calm * (SLOW + (FAST - SLOW) * min(1, self.ran / 40))
        self.grip(dt)
        if self.stun:
            self.drag *= 0.4
        elif self.where == "under" and self.there and not self.floats and self.high <= 0:
            # a boat on dry boards is a sled
            self.drag *= 0.85
            self.up = 34
            if random.random() < dt * 9:
                self.game.burst("dust", (self.game.camera + X - 50, FEET + 6), 2)
        self.far += self.speed * self.drag * dt
        self.fall(dt)
        self.place_all(dt)

    def grip(self, dt):
        """The hands stay where they are as long as he holds the key, and the butterfly as long as he's in the air."""
        since = self.game.time - self.when
        self.stun = max(0, self.stun - dt)
        if self.where in ("front", "under"):
            self.there = since > QUICK
            if self.where == "front" and self.there:
                self.drag *= 0.6
                self.tired = self.tired or since > SHUT
            if not self.fits() and (self.tired or not self.holds()):
                self.let_go()
        elif self.where == "over" and self.high <= self.ground and self.up <= 0:
            self.let_go()

    def fall(self, dt):
        """Up in the air. With the boat he comes down twice as fast."""
        if self.high <= self.ground and self.up <= 0:
            return
        self.high = min(self.high + self.up * dt, 150 if self.rides else self.top)
        self.up -= self.heavy * (2.2 if self.where == "under" and not self.rides else 1) * dt
        if self.where == "over" and self.fits():
            # the butterfly holds him up until he's over the castle
            self.up = max(self.up, 0)
        self.rides = max(0, self.rides - dt)
        if self.high >= self.top and not self.rides:
            self.up = min(self.up, 0)
        if self.high <= self.ground:
            self.high, self.up = self.ground, 0
            self.game.sound("step_wood")

    def place_all(self, dt):
        """Thor, his lamp and the hands."""
        game, thor, now = self.game, self.thor, self.game.time
        game.camera = self.far
        here = self.far + self.at
        bob = 4 * math.sin(now * 3.4) if self.floats else 0
        if self.drag != 0.5:
            self.sink *= 0.86
        # in the boat he sits so high that he looks over the edge
        self.lift += ((40 if self.where == "under" else 0) - self.lift) * min(1, dt * 20)
        thor.x, thor.y, thor.z = here, FEET, max(-26, self.high + bob - self.sink + self.lift)
        thor.angle = 0
        if self.turned > 0:
            self.turned = max(0, self.turned - dt)
            thor.angle = -720 * self.turned / 0.7
        self.house.lamp_at(here - 24 - 3 * math.sin(now * 5), 26 + self.high + bob + self.lift, 10 * math.sin(now * 5 + 1), self.lit)
        hands = self.hands
        if self.where == "front":
            x, z, y = 98, self.ground, FEET
        elif self.where == "under":
            x, z, y = 4, self.high - 16 + bob, FEET
        else:
            x, z, y = 2, self.high + 56 + 3 * math.sin(now * 4), FEET + 1
        quick = min(1, dt * 34)
        hands.x += (here + x - hands.x) * quick + self.speed * self.drag * dt * (1 - quick)
        hands.z += (z - hands.z) * quick
        hands.y = y
        # they flap once for every press, and slowly by themselves when nobody presses anything
        if self.where == "over":
            hands.far = clamp(hands.far - dt * 3.4, 0, 1)
        elif not self.where:
            hands.far = 0.5 + 0.5 * math.sin(now * 6)

    def spin(self):
        """The wind has him, and he turns round twice."""
        self.stun, self.turned = 0.7, 0.7
        self.game.sound("whoosh")
        self.game.bad(None)
        self.game.shake(4, 0.25)
        self.house.duck(0.6)

    def bonk(self, high):
        self.stun, self.high, self.up = 0.8, high, 60
        self.where = self.where and self.let_go()
        self.game.sound("crate")
        self.game.bad(None)
        self.game.shake(4, 0.25)
        self.game.burst("stars", (self.game.camera + X + 6, FEET - 80 - high), 7)

    # ---- the letters

    def take(self, letter, lamp):
        """The lamp goes down into the front row."""
        game, i = self.game, LETTERS.index(letter)
        self.lit += 1
        game.letters += 1
        game.score += 20
        # up in the sky while he runs, because the floor goes by and takes the words along over his hands. at the moon they come behind him
        game.float("+20", (game.camera + X + 60, 76) if self.phase == "running" else (game.camera + self.at - 86, 100), "good")
        game.burst("stars", (lamp.x, FEET - lamp.z - 14), 8)
        game.sound("lamp")
        game.darkness = max(0.24, DARK - 0.01 * self.lit)
        self.house.brighter(self.lit / 26)
        lamp.lamp.picture = "night_globe"
        game.run(self.into_the_row(lamp, i))

    def into_the_row(self, lamp, i):
        game = self.game
        x, z = lamp.x - game.camera, lamp.z
        lamp.lamp.layer, lamp.lamp.shines = "screen", 0
        lamp.sign.alpha = 0
        for k in range(1, 13):
            part = k / 12
            lamp.lamp.x = x + (SLOTS[i] - x) * part
            lamp.lamp.z = z + (-26 - z) * part + 50 * math.sin(part * math.pi)
            lamp.lamp.scale = 1 - 0.5 * part
            yield
            yield
        lamp.remove()
        self.house.light(i, LETTERS[i])

    def fly_off(self, lamp):
        """One he didn't get. Its light goes out, and it goes up on its string or over his head with the wind."""
        lamp.lamp.shines, lamp.lamp.tint = 0, "#6a6078"
        lamp.sign.alpha = 0.4
        for i in range(24):
            lamp.put(lamp.x - (0 if lamp.string else 5), lamp.z + 9)
            yield
        lamp.remove()

    def just_in_time(self):
        self.just += 1
        self.game.score += 5
        self.game.float("Just in time!", (self.game.camera + X + 110, 76), "good")


    def opening(self, dt):
        self.hands.x, self.hands.z = MIDDLE, 0
        self.hands.both[0].shines = 150 + 5 * math.sin(self.game.time * 4)
        if self.time > 4 and self.opened < 2:
            self.turn_to("up", "nobody")

    def open_up(self, times):
        game, hands = self.game, self.hands
        if times > 2:
            return
        hands.far = 0
        game.sound("book_open")
        game.burst("stars", (self.game.camera + MIDDLE, 190), 8)
        self.house.tug(0.3 if times == 1 else 1)
        if times == 1:
            self.line("Open the book!", "One more time.")
            yield 0.32
            if self.opened < 2:
                hands.far = 1
            return
        self.plate.show()
        yield 0.5
        # the stage is there, and he runs already
        self.thor.x, self.thor.y = MIDDLE, FEET
        game.on_stage, self.thor.face, game.darkness = True, "east", 0
        hands.both[0].shines = 0
        hands.be("butterfly")
        self.phase, self.began = "trying", game.time
        self.ask(0)

    # ---- 2, the whole stage in full light, and one sign after the other

    def show_key(self, where, now=True, word=None):
        """The key for a sign and what it does. It hangs in front of him, and at the moon under him, where nothing else is."""
        plate = self.plate
        plate.x, plate.y = (max(self.at, 60), 260) if self.phase in ("climbing", "breathing") else (self.at + 142, 64)
        plate.show(KEYS[where], word or DOES[where], now)

    def learned(self, where):
        """He knows that one now, and the next one doesn't wait for him."""
        if where not in self.known:
            self.known.append(where)
        self.waits = 0

    def trying(self, dt):
        # from the middle of the stage he falls back to where he runs from now on
        self.house.moon_at(500, 118)
        self.ride(dt)
        self.at = MIDDLE + (X - MIDDLE) * min(1, (self.game.time - self.began) / 0.6)
        where = TRY[self.asks][0]
        if self.tried:
            self.tried += dt
        elif self.where == where:
            self.tried = dt
            self.game.sound("pop")
            self.plate.show()
        else:
            self.show_key(where)
        # he sees what it does, and then comes the next one
        if self.tried > 0.6 or self.time > 4:
            self.ask(self.asks + 1)

    def ask(self, which):
        """One sign after the other. Nothing can happen to him here."""
        self.asks, self.time, self.tried = which, 0, 0
        if which < len(TRY):
            self.line(*TRY[which][1:])
            return
        self.plate.show()
        self.phase = "dozing"
        self.game.sound("snore")
        self.house.sleep()
        self.line("The moon fell asleep!", "Nobody can see your hands in the dark.")
        self.game.darkness = DARK

    def dozing(self, dt):
        """Its eyes fall shut, it gets dark, and the ropes pull it away."""
        self.ride(dt)
        self.house.moon_at(500 + max(0, self.time - 1) ** 2 * 170, 118)
        if self.time > 1.9:
            self.phase, self.time, self.ran = "running", 0, 0
            self.build()
            self.line("Run to the moon and wake it up!", "A key pops up for everything in your way. Press it!")

    def build(self):
        """Where every letter of the way is, counted in the pixels he runs."""
        x, time = self.far, 0
        self.way = []
        for letter, (kind, wait, much) in zip(LETTERS, WAY):
            for i in range(int(wait * 19)):
                x += self.calm * (SLOW + (FAST - SLOW) * min(1, time / 40)) / 20
                time += 0.05
            self.way.append((letter, kind, x, much))
        self.long = x

    # ---- 3, from A to V in the dark

    def running(self, dt):
        # the moon he runs to comes closer, and from the middle of the way on he can see it
        self.house.moon_at(860 - 196 * min(1, self.far / self.long), 112)
        dt *= self.teach(dt)
        self.ride(dt)
        while self.way and self.way[0][2] - self.far < 900:
            letter, kind, x, much = self.way.pop(0)
            self.house.chapter = 0 if letter < "I" else 1 if letter < "Q" else 2
            self.pieces.append(KINDS[kind](self, letter, x, much))
        for piece in list(self.pieces):
            piece.step(dt)
            if piece.x + (piece.much if piece.needs == "under" else 0) - self.far < -90:
                piece.remove()
                self.pieces.remove(piece)
        if not self.way and all(piece.done for piece in self.pieces) and (not self.pieces or self.pieces[-1].ahead < -120):
            self.phase, self.time = "climbing", 0
            self.game.run(self.climb())

    def next_one(self):
        """What he needs his hands for next, as soon as he can see it."""
        for piece in self.pieces:
            if not piece.done:
                return piece if (piece.state != "far" if piece.needs == "front" else piece.ahead < 430) else None

    def fits(self):
        """The right sign stays until it has done its work. He doesn't have to hold the key."""
        if self.where == "under" and self.afloat:
            return True
        if self.phase == "trying":
            return self.asks < len(TRY) and self.where == TRY[self.asks][0]
        if self.phase == "breathing":
            return self.where == "front" and self.breath == "out"
        piece = self.phase == "running" and self.next_one()
        return bool(piece) and piece.needs == self.where

    def teach(self, dt):
        """The key hangs there for everything that comes. The first time, and after a miss, all of it waits for him, but never longer than two seconds or so."""
        piece = self.next_one()
        if not piece or self.knot > 0:
            self.plate.show()
            return 1
        needs = piece.needs
        if self.where != needs:
            # who got three of them in a row knows it, and then the key is pale
            self.show_key(needs, self.rights.get(needs, 0) < 3 or self.game.lost_rounds > 0)
        elif needs == "over" and piece.much > 40 and piece.flaps < 2:
            self.show_key(needs, True, "Once more")
        else:
            self.plate.show()
        if needs in self.known:
            return 1
        if piece.ahead < {"over": 118, "under": 74}.get(needs, 0) or needs == "front" and piece.state == "out" and piece.curl.x - self.thor.x < 290:
            self.waits += dt
            if self.waits < 1.9:
                return 0.12
            self.learned(needs)
        return 1

    def flap(self):
        self.hands.far = 1
        if self.phase == "breathing":
            self.up = 120
            self.flaps += 1
        elif self.phase == "flying":
            self.up = 125
            self.plate.show()
        else:
            self.up = FLAP

    # ---- 4, over the clouds to the moon

    def climb(self):
        """The moon comes back, four clouds come down on their ropes, and the butterfly carries him up by itself."""
        house, stop = self.house, self.far + 300
        self.phase, self.time, self.speed, self.top = "climbing", 0, 0, 200
        self.plate.show()
        if self.where:
            self.let_go()
        house.moon.y = -870
        self.clouds = [Actor("night_cloud", stop + x, FEET - 2, z=up - 35 + 230, shadow=False) for x, up in CLOUDS]
        self.lamps = [Letter(self, letter, stop + 150 + 92 * i, 108 + 6 * i) for i, letter in enumerate("WXY")]
        self.line("Fly over the clouds to the moon!")
        self.game.sound("rope")
        start, at = self.far, self.at
        while self.time < 1.5:
            part = self.time / 1.5
            part = part * part * (3 - 2 * part)
            self.far, self.at = start + (stop - start) * part, at + (CLOUDS[0][0] - at) * part
            self.high = CLOUDS[0][1] * part + 60 * math.sin(part * math.pi)
            house.moon_at(664 - 178 * part, 112 - 4 * part)
            for cloud, (x, up) in zip(self.clouds, CLOUDS):
                cloud.z = up - 35 + 230 * (1 - part)
            yield
        self.high = self.ground = CLOUDS[0][1]
        self.up = 0
        self.phase, self.time, self.on, self.turns = "breathing", 0, 0, 0
        self.next_breath("in")

    def climbing(self, dt):
        self.place_all(dt)

    def next_breath(self, way):
        self.turns += 1
        self.breath, self.left, self.flaps, self.sails, self.hit = way, 2 if way == "in" else self.rolls() + 0.3, 0, False, False
        self.house.breathe(1 if way == "in" else -1, 9)
        if way == "in":
            self.line("It breathes in. Fly!", "The air takes you to the next cloud.")
        self.game.sound("snore" if way == "in" else "sail")
        if way == "out":
            self.came = 0
            self.line("It breathes out. Shut the door!", "Or the wind blows you back.")
            self.gale = Actor("night_wind", self.far + 484, FEET + 1, z=self.ground + 6, shadow=False)

    def rolls(self):
        """So many seconds the wind needs from its mouth to him. The first part of it, it only grows."""
        return 1.15 + 0.2 * min(2, self.game.lost_rounds)

    def breathing(self, dt):
        """In and out. In carries him to the next cloud, and out blows him back when there's no door."""
        for i, (cloud, (x, up)) in enumerate(zip(self.clouds, CLOUDS)):
            cloud.x, cloud.z = self.far + x + self.house.air * 5, up - 35 + 2 * math.sin(self.game.time * 2 + i)
        need = "over" if self.breath == "in" else "front"
        enough = 1 if self.game.lost_rounds else 2
        if self.sails or self.where == need and (need == "front" or self.flaps >= enough):
            self.plate.show()
        else:
            self.show_key(need, True, "Once more" if need == "over" and self.flaps else None)
        # the first one of each waits for him
        if (need, "moon") not in self.known:
            if (self.where == need and (need == "front" or self.flaps >= enough)) or self.time > 3:
                self.known.append((need, "moon"))
            else:
                self.left = max(self.left, 0.6)
                if self.breath == "out":
                    self.came = min(self.came, self.rolls() - 0.48)
        self.left -= dt
        self.grip(dt)
        if not self.sails:
            self.fall(dt)
        if self.turns > 9 and not self.sails and self.breath == "in":
            # the butterfly has seen enough, and it brings him there
            self.sails = True
            self.game.run(self.sail(1))
        if self.breath == "in":
            if self.flaps >= enough and not self.sails:
                self.sails = True
                self.game.run(self.sail(1))
            elif self.left <= 0 and not self.sails:
                self.time = 0
                self.next_breath("out")
        else:
            self.blow(dt)
        self.place_all(dt)

    def blow(self, dt):
        """The wind rolls out of its mouth, always as long as the last time, and then the door has to be there."""
        gale, door = self.gale, self.where == "front" and self.there
        self.came += dt
        if not self.hit:
            part = clamp(1 - (self.rolls() - self.came) / 0.5, 0, 1)
            gale.scale = clamp(self.came / 0.3, 0.2, 1)
            stops = self.at + 172
            gale.x = self.far + 484 + (self.at + 26 - 484) * part
            gale.angle = 6 * math.sin(self.game.time * 14)
            if door and gale.x < self.far + stops and part > 0:
                gale.x = self.far + stops + 4 * math.sin(self.game.time * 40)
                self.hands.lean = 2.5 * math.sin(self.game.time * 36)
                if random.random() < dt * 14:
                    self.game.burst("dust", (self.game.camera + self.at + 140, FEET - 40 - random.random() * 90), 2)
            elif part == 1:
                self.hit = True
                self.spin()
                gale.remove()
                if self.on and not self.sails:
                    self.sails = True
                    self.game.run(self.sail(-1))
        if self.left <= 0 and not self.sails:
            self.hands.lean = 0
            gale.remove()
            self.time = 0
            self.next_breath("in")

    def sail(self, way):
        """Over to the next cloud and through its letter, or one back."""
        (x, up), (to, high) = CLOUDS[self.on], CLOUDS[self.on + way]
        gap = self.on
        for i in range(1, 37):
            part = i / 36
            self.at = x + (to - x) * part
            self.high = up + (high - up) * part + (44 if way > 0 else 26) * math.sin(part * math.pi)
            if i == 18 and way > 0 and self.lamps[gap]:
                # whoever has to be carried there doesn't get the letter
                if self.flaps:
                    self.take(self.lamps[gap].letter, self.lamps[gap])
                else:
                    self.game.run(self.fly_off(self.lamps[gap]))
                self.lamps[gap] = None
            yield
            yield
        self.on += way
        self.ground = self.high = CLOUDS[self.on][1]
        self.up, self.sails = 0, False
        self.game.sound("step_wood")
        if self.on == 3:
            self.arrive()
        elif self.breath == "in":
            self.time = 0
            self.next_breath("in" if self.turns > 9 else "out")

    def arrive(self):
        self.phase, self.time = "flashing", 0
        self.house.breathe(0, 0)
        if self.where:
            self.let_go()
        self.line("Flash your light two times!", "That's how you get a whole room to look.")
        self.plate.x, self.plate.y = self.at - 92, 160
        self.plate.show("space", "Flash")

    # ---- 5, he flashes his light, and that's how you get everybody to look

    def flashing(self, dt):
        self.grip(dt)
        self.place_all(dt)
        if self.time > 5 and self.flashes < 2:
            self.flashes = 2
            self.game.run(self.wake(False))

    def flash(self):
        self.flashes += 1
        if self.flashes < 3:
            self.game.run(self.blink(self.flashes))

    def blink(self, times):
        game, house = self.game, self.house
        dark = game.darkness
        self.time = 0
        game.sound("switch")
        house.bright = 640
        game.darkness = 0.05
        yield 0.2
        house.bright = 0
        if times == 1:
            game.darkness = dark
            house.moon.picture = "night_moon_half"
            house.moon.wiggle()
            self.line("Flash your light two times!", "One more time.")
        else:
            yield from self.wake(True)

    def wake(self, seen):
        """Both eyes open. The Z hops out of its mouth, but only when somebody has flashed the light."""
        game, house = self.game, self.house
        self.plate.show()
        house.moon.picture = "night_moon_awake"
        house.moon.wiggle()
        game.sound("win")
        game.darkness = 0
        game.call()
        self.phase = "waking"
        house.moon_says("I'm up, I'm up!")
        if seen:
            z = Letter(self, "Z", self.far + 484, 60, False)
            for i in range(20):
                z.put(z.x - 1.6, z.z + 5 * math.cos(i / 20 * math.pi))
                yield
                yield
            game.score += 10
            self.take("Z", z)
        yield 0.7
        self.wake_up()

    def waking(self, dt):
        self.grip(dt)
        self.place_all(dt)

    # ---- 6, back through the whole story in full light

    def wake_up(self):
        self.phase, self.time, self.ground, self.heavy, self.top = "flying", 0, 0, 200, 112
        self.up = 120
        for lamp in self.lamps:
            if lamp:
                self.game.run(self.fly_off(lamp))
        # it hangs there until he has flapped once
        self.show_key("over", True, "Flap")
        self.line("It's awake! Grab the tin stars!", "Up is one flap.")
        self.house.awake()
        start = self.far
        for x, kind, much in DREAM:
            if kind == "star":
                thing = Actor("night_star", start + x, FEET + 1, z=much, shadow=False)
            elif kind == "castle":
                thing = Actor("night_castle", start + x, FEET - 3, z=much - 83, shadow=False)
                thing.flag = Actor("flag-teal", start + x + 8, FEET - 4, z=much - 24, shadow=False)
            else:
                thing = Dream(self, "sea", start + x, much)
            thing.kind, thing.at = kind, start + x
            self.dreams.append(thing)
        self.friends = [Actor("night_bat_up", self.far + 700, FEET + 3, shadow=False) for i in range(3)] + [Actor("gull", self.far + 760, FEET + 3, scale=1.5, shadow=False)]
        self.duck = Actor("duck", 0, FEET + 4, shadow=False)

    def flying(self, dt):
        """Six seconds, and nothing can hit him."""
        game, now = self.game, self.game.time
        self.speed += (315 - self.speed) * min(1, dt * 3)
        self.at += (X - self.at) * min(1, dt * 1.6)
        # the key stays behind him, or it hangs right in the face of the moon
        self.plate.x, self.plate.y = self.at - 92, 160
        self.house.moon_at(self.house.moon.at + (520 - self.house.moon.at) * min(1, dt * 1.5), self.house.moon.up + (100 - self.house.moon.up) * min(1, dt * 1.5))
        self.far += self.speed * dt
        self.grip(dt)
        self.fall(dt)
        self.place_all(dt)
        me = self.far + self.at
        for thing in list(self.dreams):
            if thing.kind == "star":
                thing.angle = 14 * math.sin(now * 4 + thing.at)
                if abs(thing.x - me) < 34 and -44 < thing.z - self.high - 24 < 58:
                    self.star(thing)
            elif thing.kind == "sea":
                thing.step(dt)
                if not self.rides and not thing.used and me > thing.x + thing.much * 0.42:
                    thing.used = True
                    self.rides, self.up = 0.55, 260
                    thing.squirt_at()
            else:
                thing.flag.z = min(thing.flag.z + 40 * dt, thing.z + 84)
        for i, friend in enumerate(self.friends):
            # three bats do loops over him, and the gull comes along behind him with the duck on its back
            turn, near = now * 3 + i * 2.1, min(1, self.time / 1.6)
            friend.x = self.far + (700 - 372 * near + 58 * math.cos(turn) if i < 3 else -60 + 150 * near)
            friend.z = 164 + (15 if i < 3 else 8) * math.sin(turn)
            friend.picture = (("night_bat_up", "night_bat_down") if i < 3 else ("gull", "gull-flap"))[int(now * 9 + i) % 2]
        self.duck.x, self.duck.z = self.friends[3].x, self.friends[3].z + 18
        if self.time > 6.4:
            self.the_end()

    def star(self, thing):
        game = self.game
        self.dreams.remove(thing)
        thing.remove()
        game.score += 3
        game.sound("tin")
        game.burst("stars", (thing.x, FEET - thing.z - 10), 7)
        self.stars += 1

    # ---- 7, "The End"

    def the_end(self):
        self.phase, self.time, self.speed = "closing", 0, 0
        self.game.call()
        self.plate.show()
        self.sheet = Actor("night_board", self.far + MIDDLE, FEET + 6, z=260, shadow=False)
        self.words = Words("The End", MIDDLE, -60, 2, "#ffe9b0", layer="screen")
        self.game.sound("rope")
        self.shutting = False

    def closing(self, dt):
        self.sheet.z += (86 - self.sheet.z) * min(1, dt * 7)
        self.words.y = FEET + 6 - self.sheet.z - 10
        self.at += (MIDDLE - self.at) * min(1, dt * 4)
        self.grip(dt)
        self.fall(dt)
        self.place_all(dt)
        if self.time > 1.3 and not self.shutting:
            self.shutting = True
            self.game.run(self.snap())

    def snap(self):
        """His hands shut like a book, and it's dark."""
        game, hands = self.game, self.hands
        self.phase = "shut"
        hands.be("book")
        hands.x, hands.y, hands.z, hands.far = game.camera + MIDDLE, FEET + 10, 0, 0
        yield 0.35
        hands.far = 1
        game.sound("book_close")
        game.shake(5, 0.25)
        yield 0.12
        game.darkness = 1
        hands.show(0)
        hands.both[0].shines = 0
        self.sheet.alpha = self.words.alpha = 0
        self.house.go_dark(True)
        yield 0.4
        self.house.empty_hall()
        yield 0.6
        self.over = True

    def shut(self, dt):
        pass

    def end(self):
        """Everything of the story goes, and the stage stays. It's still dark when the moon moves to the middle."""
        for thing in self.pieces + self.dreams + self.friends + self.clouds + [self.duck, self.sheet, self.words, self.plate, self.why]:
            if hasattr(thing, "flag"):
                thing.flag.remove()
            thing.remove()
        self.game.camera, self.hands.x, self.hands.z = 0, MIDDLE, 0
        self.thor.face, self.thor.z, self.thor.angle = "south", 0, 0
        self.thor.x, self.thor.y = MIDDLE, FEET
        self.game.house.open_for(True)
        yield


class Dream(Sea):
    """The sea with the whale once more, but now everything is awake and nobody gets wet."""
    letter = None

    def __init__(self, night, letter, x, much):
        super().__init__(night, "K", x - X, much)
        self.lamp.remove()
        self.lamp, self.used = None, False

    def step(self, dt):
        super().step(dt)
        self.whale.z = 4 + 16 * math.sin(self.game.time * 2.4)

    def inside(self, into, dt):
        pass

    def squirt_at(self):
        self.fountain()

    def lost(self):
        pass
