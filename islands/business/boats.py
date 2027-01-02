"""Year 3. The student store is open at the harbor tonight, on four boats, and Thor throws his people over to them."""
import math
import random

from minigame import Actor, Game, KeyPlate, Line, clamp, people, pictures, shuffled

CREW = ("boy-red-hair", "girl-curls", "girl-blond-curls", "boy-knit-hat")
SELLING = ("boy-red-hair", "girl-curls")               # these two have a move for it, the others hop
GUESTS = ("girl-braids girl-headscarf boy-letterman boy-backpack boy-black-hoodie boy-teal-sweater girl-goggles girl-red-braids "
          "boy-gray-jersey girl-black-headscarf boy-blond-letterman boy-teal-shirt girl-rain-jacket boy-green-hoodie "
          "girl-blue-rain-jacket boy-teal-hat boy-sweater boy-hoodie neighbor fisherman").split()
people(GUESTS)
people(CREW)
people(["judge-woman"])
pictures("fireworks.png", 96, 96, " ".join("%s%d" % (c, i) for c in ("gold", "pink", "teal") for i in range(8)), whole=True)
pictures("fireworks_water.png", 96, 56, " ".join("%s%d_water" % (c, i) for c in ("gold", "pink", "teal") for i in range(8)), whole=True)
pictures("fire_basket.png", 49, 58, "fire0 fire1 fire2 fire3 fire4 fire5", whole=True)

DOCK = 288                                             # where Thor runs. The dock begins at 252, and behind it is the water
FRONT, BACK = 241, 171                                 # the two rows of boats
BOATS = ((112, FRONT, "teal"), (392, FRONT, "wine"), (206, BACK, "gold"), (474, BACK, "cream"))
SIDE = 112                                             # how far right of a boat its customers tie up
ROOF, PEEKS, STAND = 86, 72, 1                         # how high an awning is, how high he stands behind it when he's done, and behind the counter
HEAD, SITS = 50, 40                                    # how high the first one sits on Thor, and how much higher the next one
SPEED, SLOWER = 270, 0.09                              # how fast he runs, and how much of that everybody on his head costs
NEAR, WAY = 276, 146                                   # where the light starts, and how far out it goes
DARK = "#4c4a72"                                       # the inside of a boat where nobody works
REACH = 1.25                                           # seconds until it's behind the last boats
STAYS, PASSES = 0.3, 0.6                               # how slow the light gets over the boat he should throw to, and over another one where somebody waits
CLOSE = 26                                             # how far next to the middle of a boat the light still counts, up or down
SHORT = 0.5                                            # the boat only lights up after this, and a shorter press throws nobody, so hitting Space all the time gets nobody anywhere
SELL = 0.55                                            # seconds for one thing over the counter
PRICES = {"cocoa": 4, "chips": 3, "hoodie": 12}
DECK, RAIL, ROOFTOP = 31, (-50, -5, 89, 137), 105      # the ferry: how high its deck is, where they look out, and how high the roof over it is
WHEE = ["Wheee!", "Yeees!", "Higher!", "Woohoo!", "I can fly!", "Watch this!"]
AGAIN = ["Again!", "Me next!", "Over here!", "One more time!", "Do it again!"]


class Boats(Game):
    title = "The night on the boats"
    how = "You're the manager. Throw your people onto the boats where somebody waits, and run by below them to pick them up again."
    controls = [("arrows", "run"), ("hold space", "aim, let go to throw"), ("mouse", "he runs to it, hold the button to aim, let go to throw")]
    arrows_by = "mouse"
    goals = (190, 430, 620)
    scene = "harbor_dock"
    school = "As a Retail Manager you lead the student store. You have to be invited for that class."
    darkness = dark = 0.34
    moves = [("glitter", 476, 78, 84, 56), ("steam", 105, 20), ("steam", 241, 32), ("steam", 371, 26)]
    sounds_like = "fair"
    night = 104

    def start(self):
        self.guests = shuffled(GUESTS)
        self.thor = Actor("thor", 112, DOCK, face="north", speed=SPEED)
        self.tower, self.crew, self.boats = [], [], []  # who sits on his head, everybody who works for him, and what's open
        self.reach, self.lean, self.runs, self.pressed = 0, 0, 0, 0
        self.thrown = self.served = self.gone_home = self.fell = self.checked = 0
        self.wind = self.gust = 0
        self.told, self.line_now = 0, None
        self.judge = None
        self.last = False
        self.lesson, self.wanted, self.asks = True, None, None        # the first two throws come one at a time
        self.can, self.since, self.free = {}, 0, 2    # what he did right how often, since when he has to do the same thing, and how many falls cost nothing
        self.tip = KeyPlate("space", "Hold", self.thor)
        self.tip.show()
        self.ring = Line([], "#ffd98a", 2, alpha=0)
        self.glow = Actor(None, 0, 0)
        self.snow = [Actor(picture, x, 342, layer="air", shadow=False, alpha=a, falls=falls)
                     for picture, a, falls in (("snow_far", 0.8, 34), ("snow_near", 0.9, 62)) for x in (320, 1008)]
        Actor("harbor_town", 220.5, 4, z=-110, shadow=False)           # the houses and the dock once more, so the sky is behind them and the water too
        Actor("harbor_edge", 320, 251, z=-91, shadow=False)
        self.fire_light = Actor("fire_light", 579.5, 251.5, z=-78.5, shadow=False)
        self.fire = Actor("fire0", 604, 272, shines=80, shadow=False, turns=0)
        self.flash = 0
        self.opens(0)
        self.hires(0)

    # ---- the boats

    def opens(self, i):
        """One more boat with its lantern off, because nobody works there yet."""
        x, y, color = BOATS[i]
        boat = Actor("boat_" + color, x, y, shadow=False, back=y == BACK, crew=[], guests=None, work=0, wakes=0, beat=i * 1.7, checks=False, served=False)
        boat.inside = Actor("boat_inside", x, y - 0.8, shadow=False, tint=DARK)
        boat.mirror = Actor("boat_mirror", x, y + 54, layer="floor", alpha=0.5, shadow=False) if y == BACK else None
        self.boats.append(boat)
        self.run(self.customers(boat))
        return boat

    def customers(self, boat):
        """Rowboats come out of the dark as long as the night lasts."""
        while not self.last:
            if len(self.guests) < 2 or self.lesson and boat.served or not self.has_room():     # all of them are on the water already, or it's another boat's turn
                yield
                continue
            yield from self.comes(boat)
            yield self.until(lambda: boat.guests is None)
            yield random.uniform(0.3, 0.8) if self.rush else random.uniform(0.6, 1.2) if self.time < 26 else random.uniform(1.2, 2.6)

    def has_room(self):
        """From the third boat on there's only a line at two of them, sometimes at three, so he has to look where. Everybody comes when the ferry's there."""
        if self.rush or len(self.boats) < 3:
            return True
        if random.random() > self.dt * 1.5:            # every boat gets its turn, and not always the first one
            return False
        lines = len([boat for boat in self.boats if boat.guests])
        return lines < 2 or lines < 3 and random.random() < 0.05

    rush = False                                       # the ferry is here, and everybody pays double

    def comes(self, boat):
        """Two or three people in a rowboat, who all want the same thing."""
        many = min(len(self.guests), 3 if self.rush or random.random() < 0.4 else 2)
        way = -1 if boat.x < 320 else 1
        hull = Actor("rowboat_west" if way > 0 else "rowboat_east", 320 + way * 420, boat.y + 2, shadow=False, beat=boat.beat + 1, there=False, tint="#c4b2c0")
        hull.attach(Actor(None, 0, 0, shines=46), -56 * way, -40)
        hull.sells, hull.left, hull.boat, hull.way = self.wants(), many, boat, way
        hull.people = [Actor(self.guests.pop(0), 0, 0, face="west", shadow=False) for i in range(many)]
        for i, who in enumerate(hull.people):
            hull.attach(who, (i - (many - 1) / 2) * 27, -13, behind=True)
        boat.guests, boat.served = hull, True
        yield hull.glide(boat.x + SIDE, boat.y + 2, 1.1)
        hull.there = True
        hull.people[many // 2].say(None, None, hull.sells, many)
        if self.served:
            self.run(self.patience(hull, (14 if self.time < 52 else 11) + 4 * self.lost_rounds))

    def wants(self):
        if self.wind:
            return "cocoa"
        return random.choice(("cocoa", "cocoa", "chips", "hoodie"))

    def patience(self, hull, seconds):
        """The bar over them only runs down while nobody works on their boat."""
        who, left = hull.people[0], seconds
        while hull.there and left > 0:
            if not hull.boat.crew:
                left -= self.dt
                who.bar = left / seconds
            else:
                who.bar = None
            yield
        if hull.there:
            self.gone_home += 1
            hull.people[-1].say("We're cold", 2)
            self.sound("leave")
            yield from self.leaves(hull)

    def leaves(self, hull):
        """They row away, and somebody new takes their place."""
        hull.there = False
        for who in hull.people:
            who.bar = None
            who.face = "west" if hull.way < 0 else "east"
        hull.people[len(hull.people) // 2].hush()
        hull.boat.guests = None
        hull.picture = "rowboat_east" if hull.way > 0 else "rowboat_west"
        yield hull.glide(320 + hull.way * 440, hull.y + 5, 1.6)
        for who in hull.people:
            self.guests.append(who.picture)
            who.remove()
        hull.remove()

    def sell(self, boat, who):
        """One thing goes over the counter, and somebody in the rowboat is happy."""
        hull = boat.guests
        if not hull or not hull.left:
            return
        hull.left -= 1
        guest = hull.people[hull.left]
        thing = Actor(hull.sells, boat.x + 34, boat.y + 3, z=40, shadow=False)
        if who.picture in SELLING:
            who.play("sell")
        else:
            who.hop(8, 0.25)
        dollars = PRICES[hull.sells] * (2 if self.rush else 1)
        yield thing.toss(guest.x, boat.y + 4, 0.3, 30, 34)
        thing.remove()
        guest.holds = hull.sells
        guest.hop(10, 0.3)
        self.earns(dollars, guest)
        who.sold = True
        self.served += 1
        if hull.left:
            hull.people[len(hull.people) // 2].say(None, None, hull.sells, hull.left)
        elif hull.there:
            yield 0.15
            self.sound("right")
            self.run(self.leaves(hull))

    def earns(self, dollars, at):
        self.score += dollars
        self.float("$%d" % dollars, at, "good")
        self.sound("coin")

    # ---- the people who work for him

    def hires(self, i):
        """The first one sits on his head already, and the others come running."""
        who = Actor(CREW[i], self.thor.x, DOCK, shadow=False, boat=None, waits=False, works=False, quick=False, sold=False, alone=False, beat=0)
        self.crew.append(who)
        if i == 0:
            self.tower.append(who)
        else:
            who.x = -40 if i % 2 else 680
            who.shadow = True
            self.run(self.arrives(who))
        return who

    def arrives(self, who):
        yield who.glide(210 if who.x < 0 else 440, 270, 1.3)
        who.face = "south"
        self.is_ready(who)

    def is_ready(self, who):
        """He hops and calls until Thor runs by."""
        who.waits = who.hops = True
        self.sound("ready")
        if not who.boat or not who.boat.back:
            who.say(random.choice(AGAIN) if self.thrown else "Hi!", 1.8)

    def picks_up(self):
        """Whoever waits jumps onto his head when he runs by below."""
        for who in self.crew:
            if who.waits and len(self.tower) + self.jumping < 3 and abs(who.x - self.thor.x) < (44 if who.boat else 34):
                self.run(self.jumps_on(who))

    jumping = 0
    shows = None                                       # where the arrow is

    def jumps_on(self, who):
        who.waits = who.hops = False
        who.hush()
        self.does("pick")
        self.jumping += 1
        if who.boat:
            who.boat.crew.remove(who)
            who.boat = None
        self.sound("jump")
        who.layer, who.shadow = "air", False
        x, y, z, gone = who.x, who.y, who.z, 0
        while gone < 1:
            gone = min(1, gone + self.dt / 0.42)
            up = HEAD + SITS * len(self.tower)
            who.x, who.y = x + (self.thor.x - x) * gone, y + (DOCK - y) * gone
            who.z = z + (up - z) * gone + 150 * gone * (1 - gone)
            who.angle = 360 * gone * (1 if x > self.thor.x else -1)
            yield
        who.layer, who.angle = None, 0
        self.jumping -= 1
        self.tower.append(who)
        self.sound("lands")
        self.thor.pop(1.06)
        if who.sold:                                   # a tip, but not for somebody who only fell in
            who.sold = False
            self.earns(2, (self.thor.x + (44 if self.thor.x < 570 else -44), DOCK - 22))      # beside him, or it hides who just landed

    def stacks(self, dt):
        """They sit on each other's shoulders, and the whole tower leans the other way when he runs."""
        self.lean += (clamp(self.runs / SPEED, -1, 1) - self.lean) * min(1, dt * 7)
        for i, who in enumerate(self.tower):
            up = i + 1
            who.x = self.thor.x - self.lean * up * up * 2.6 + math.sin(self.time * 3 + i) * up * 0.6
            who.y = DOCK - 0.1 * up
            who.z = HEAD + SITS * i + abs(math.sin(self.time * 13)) * 3 * abs(self.lean)
            who.angle = -self.lean * up * 4
            who.face = "south" if not self.reach else "north"
            who.alpha = 0.6 if self.reach else 1       # so he sees the boat behind them

    def topples(self, who):
        """He turned around too fast with three people on his head."""
        self.tower.remove(who)
        who.layer, who.alpha = "air", 1
        who.say("Whoa!", 1)
        self.sound("throw")
        yield from self.path(who, clamp(self.thor.x + (70 if self.lean > 0 else -70), 30, 590), 268, 0, 0.6, 30, 1 if self.lean > 0 else -1)
        who.layer, who.shadow = None, True
        self.sound("lands")
        self.burst("dust", who, 6)
        yield 0.3
        self.is_ready(who)

    # ---- throwing

    def where(self):
        """Where the light is on the water right now. It slides out, comes back and slides out again."""
        k = self.reach / REACH % 2
        k = k if k < 1 else 2 - k
        return self.thor.x + self.gust, NEAR - WAY * k

    def under(self, x, y):
        """The boat that belongs to this spot. Its customers count too, because they hand him over."""
        for boat in self.boats:
            if abs(boat.y - 7 - y) < CLOSE and boat.x - 68 < x < boat.x + (SIDE + 46 if boat.guests and boat.guests.there else 68):
                return boat

    def winds_up(self, dt):
        for boat in self.boats:
            boat.lit = False
        pressing = (self.held("space") or self.mouse_down) and not self.last
        if pressing and self.tower:
            over = self.under(*self.where())
            self.reach += dt * self.slows(over)
            self.pressed += dt
            x, y = self.where()
            boat = self.under(x, y)
            if boat:
                boat.lit = self.pressed >= SHORT or not self.thrown
                y = boat.y - 7
                if not self.thrown:
                    self.reach = (NEAR - y) / WAY * REACH      # the first time the light waits on the boat
            wide = 34 if boat else 26
            self.ring.points = [(x + math.cos(a * 0.3927) * wide, y + math.sin(a * 0.3927) * wide * 0.36) for a in range(17)]
            self.ring.color = "#fff2b8" if boat else "#c9a65c"
            self.ring.alpha = 1
            self.glow.x, self.glow.y, self.glow.shines = x, y, 60
            self.aim(self.tower[-1], x, y, self.high(y), ROOF if boat else 0)
        else:
            if self.reach and self.tower:
                if not self.thrown:
                    self.reach = max(self.reach, (NEAR - self.boats[0].y + 7) / WAY * REACH)      # a tap is enough the first time
                if self.thrown and self.pressed < SHORT:
                    self.float("Hold it longer", (self.thor.x, 236))
                else:
                    self.throws(*self.where())
            self.reach = self.pressed = self.ring.alpha = self.glow.shines = 0

    def slows(self, boat):
        """The light waits a moment on a boat where somebody has to go, and longer after a lost round."""
        if not boat or boat.crew:
            return 1
        return max(0.1, STAYS - 0.1 * self.lost_rounds) if boat is self.wanted else PASSES if boat.guests else 1

    def high(self, y):
        return 46 if y > 190 else 64

    def throws(self, x, y):
        who, boat = self.tower.pop(), self.under(x, y)
        who.alpha = 1
        self.thrown += 1
        self.sound("throw")
        self.thor.pop(1.08)
        if y > 190:                                    # on the way to the back he flies up to the line on top, and there are no words free
            who.say(random.choice(WHEE), 0.9)
        self.run(self.flies(who, boat, x, y) if boat else self.falls_in(who, x, y))

    def path(self, who, x, y, z, seconds, high, turns=0):
        """Through the air from where he is to there."""
        x0, y0, z0, gone = who.x, who.y, who.z, 0
        while gone < 1:
            gone = min(1, gone + self.dt / seconds)
            who.x, who.y = x0 + (x - x0) * gone, y0 + (y - y0) * gone
            who.z = z0 + (z - z0) * gone + high * 4 * gone * (1 - gone)
            who.angle = 360 * turns * gone
            yield
        who.angle = 0

    def flies(self, who, boat, x, y):
        who.layer, who.boat = "air", boat
        self.does("far" if boat.back else "near")
        self.does("run")
        boat.crew.append(who)
        # nobody's there and nobody's coming, and it isn't for DECA either
        who.alone = len(self.boats) > 2 and not boat.guests and not (self.judge and self.judge.visits is boat)
        way = 1 if x > self.thor.x else -1
        hull = boat.guests
        if x > boat.x + 62:
            # he comes down in the middle of the customers, and they hand him over
            yield from self.path(who, x, boat.y + 3, 26, 0.62 if y > 190 else 0.8, self.high(y), way)
            self.sound("lands")
            if hull:
                hull.people[0].say("Hello", 1)
            yield 0.25
            yield from self.path(who, boat.x + 30, boat.y + 1, ROOF, 0.4, 30, -1)
        else:
            who.quick = abs(x - boat.x) < 15
            yield from self.path(who, clamp(x, boat.x - 40, boat.x + 40), boat.y + 1, ROOF, 0.62 if y > 190 else 0.8, self.high(y), way)
        # boing, and down behind the counter
        self.sound("boing")
        boat.wakes = 1
        self.burst("dust", (who.x, boat.y - ROOF), 6)
        if who.quick:
            self.float("Perfect!", (boat.x, boat.y - ROOF - 26), "good")
            self.burst("stars", (boat.x, boat.y - ROOF), 10)
        yield from self.path(who, boat.x - 8, boat.y + 1, ROOF - 6, 0.42, 44 if who.quick else 30, way)
        who.layer, who.face = None, "east" if boat.guests else "south"
        yield from self.path(who, boat.x + (-22 if boat.crew[0] is who else 6), boat.y - 0.5, STAND, 0.16, 0)
        who.works = True
        self.sound("counter")

    def climbs(self, who, boat, cold=False):
        """Everybody has what they wanted, so he's back on the awning and wants to fly again. If there never was anybody, he's cold first."""
        who.face = "south"
        if self.lesson and not self._acting:
            # the first time he comes all the way back, so he has to be picked up
            boat.crew.remove(who)
            who.boat, who.layer = None, "air"
            yield from self.path(who, boat.x + 158, 268, 0, 0.7, 40, 1)
            who.layer, who.shadow = None, True
            return self.is_ready(who)
        yield from self.path(who, boat.x + (28 if boat.crew[0] is not who else -14), boat.y - 0.9, PEEKS, 0.25, 12)
        if cold:
            yield from self.warms_up(who, "Nobody's buying here", 2.4 if self.lost_rounds else 4.8)
        self.is_ready(who)

    def warms_up(self, who, why, seconds):
        """He takes a cocoa, and somebody has to pay for it."""
        who.holds = "cocoa"
        who.say(why, 1.6)
        who.wiggle()
        if self.free > 0:
            self.free -= 1
        elif self.score:
            self.score = max(0, self.score - PRICES["cocoa"])
            self.float("Cocoa -$%d" % PRICES["cocoa"], who, "bad")
        yield seconds
        who.holds = None

    def falls_in(self, who, x, y):
        """Too short, too far or between two boats."""
        who.layer = "air"
        self.fell += 1
        self.can = {"pick": self.can.get("pick", 0)}   # the keys come back
        why = self.what_was_off(x, y)
        yield from self.path(who, x, y, 0, 0.35 + (262 - y) / 260, self.high(y), 1)
        self.sound("falls_in")
        self.burst("drops", (x, y), 14)
        self.float(why, (x, y - 24), "bad")
        name, who.layer, who.alpha = who.picture, None, 0
        yield 0.5
        who.picture, who.alpha, who.beat = "swims_" + name.replace("-", "_"), 1, 1
        self.sound("comes_up")
        self.burst("drops", (x, y), 6)
        yield who.glide(x, 250, 0.7 + (250 - y) / 140)
        who.picture = name
        yield from self.path(who, clamp(x, 30, 560), 268, 0, 0.3, 26)
        who.shadow = True
        yield from self.warms_up(who, "Brrr, I need a cocoa", 1.6)
        self.is_ready(who)

    def what_was_off(self, x, y):
        boat = self.wanted
        if not boat:
            return "No boat there"
        if abs(boat.y - 7 - y) >= CLOSE:
            return "Let go too early" if y > boat.y else "Held too long"
        return "Too far left" if x < boat.x else "Too far right"

    # ---- what he has to do next

    def does(self, what):
        self.can[what] = self.can.get(what, 0) + 1

    def looks_for(self):
        """The boat where somebody has to go. It stays the same one until somebody's there."""
        if self.judge and self.judge.looks and not self.judge.visits.crew:
            return self.judge.visits
        if not self.thrown:
            return self.boats[0]
        need = [boat for boat in self.boats if boat.guests and boat.guests.there and not boat.crew]
        if self.wanted in need:
            return self.wanted
        if need:
            return min(need, key=lambda b: (b.guests.people[0].bar or 1) + abs(b.x - self.thor.x) / 300)

    def next_thing(self):
        """What it is, the key and the word for it, where that hangs, and the line on top."""
        boat = self.wanted = self.looks_for()
        if self.tower and boat:
            far = boat.x - self.gust - self.thor.x
            what = "far" if boat.back else "near"
            if self.reach:
                return what, "space", "Let go" if boat.lit else "Hold", boat, "Let go when the boat lights up"
            if abs(far) < 44:
                return what, "space", "Hold", boat, "Hold longer for a boat in the back" if boat.back else "Hold Space until the boat lights up"
            return "run", "right" if far > 0 else "left", "Run here", boat, "Run to the boat where somebody waits"
        ready = [who for who in self.crew if who.waits]
        if ready and len(self.tower) < 3:
            # first whoever stands on a boat where somebody waits again
            who = min(ready, key=lambda w: abs(w.x - self.thor.x) - (200 if w.boat and w.boat.guests else 0))
            return "pick", "right" if who.x > self.thor.x else "left", "Pick up", who, "Run by below them to pick them up"
        return None, None, "", None, "The next people are coming" if self.tower else "They're selling, so wait a moment"

    def helps(self):
        """The key for it hangs right there. When he did it three times it's gone, and it comes back after a miss or when he needs more than three seconds."""
        if self._acting or self.last or self.over:
            return self.tip.show()
        what, key, word, at, line = self.next_thing()
        if (what, at) != self.asks:
            self.asks, self.since = (what, at), self.time
        if what and (self.can.get(what, 0) < 3 or self.lost_rounds or self.judge and self.judge.looks or self.time - self.since > 3):
            if self.follows:
                key = "click" if key == "space" else "mouse"
            # over the awning, behind the counter or on the dock, wherever it covers nobody's face
            if at not in self.boats:
                at.hush()
                low = 0 if at.boat else 126
            elif what != "run" and len(self.tower) > 1:
                at, low = self.thor, 105
            else:
                low = 77 if at.back else 0
            self.tip.who, self.tip.aside = at, (0, low)
            self.tip.show(key, word)
        else:
            at = self.tip.show()
        if self.judge and self.judge.looks:
            # the arrow shows her boat as long as the key for it isn't there
            arrow = None if at is self.judge.visits or self.judge.visits.crew else self.judge.visits
            if arrow is not self.shows:
                self.shows = arrow
                self.point(arrow)
        # it waits a moment, so it doesn't flicker when he runs by somebody. With a key to hold it's right there
        if not self.told and line != self.line_now and (key in ("space", "click") or self.time - self.since > 0.3):
            self.line_now = line
            self.call(line)

    # ---- the night

    def play(self):
        if self._acting:
            return                                     # behind the start sign demo() does all of it
        yield self.until(lambda: self.thrown)
        self.tells("He sells one thing after the other", 99)
        yield self.until(lambda: self.crew[0].waits)
        self.told = 0
        self.clock = self.night
        yield self.until(lambda: not self.crew[0].waits, 12)
        self.opens(1)
        yield self.until(lambda: self.boats[1].crew, 12)
        self.lesson = False
        self.hires(1)
        yield self.until(lambda: self.clock < self.night - 18)
        self.opens(2)
        self.hires(2)
        self.tells("Hold Space longer for the back boats", 4)
        yield self.until(lambda: self.clock < self.night - 25)
        self.opens(3)
        yield self.until(lambda: self.clock < self.night - 40)
        self.hires(3)
        self.run(self.storm())
        yield self.until(lambda: self.clock < self.night - 61)
        yield from self.inspection()
        yield self.until(lambda: self.clock < 24)
        yield from self.ferry()

    def demo(self):
        """The ferry's here and two boats in the back sell already. One throw onto a boat, and one jump back onto his head."""
        self.lesson = False
        self.launch().x = 270
        self.point(self.boats[0])
        for i in (2, 3):
            boat = self.opens(i)
            who = Actor(CREW[i - 1], boat.x - 22, boat.y - 0.5, z=STAND, face="east", shadow=False, boat=boat, waits=False, works=True, quick=False, sold=False, alone=False, beat=0)
            self.crew.append(who)
            boat.crew.append(who)
        yield self.until(lambda: self.boats[0].guests and self.boats[0].guests.there, 3)
        yield self.hold("space", 0.34)
        self.point()
        yield self.until(lambda: self.crew[0].waits, 6)
        yield 0.3
        yield self.hold("right", 0.2)
        yield self.hold("left", 0.2)
        yield self.until(lambda: self.tower, 2)
        yield 0.8

    def storm(self):
        """It snows harder, and the wind pushes the light to the side. The snow shows it first."""
        self.tells("The wind pushes them to the side", 4)
        way = 1
        for i in range(4):
            self.wind = way * 260
            self.sound("wind")
            yield 0.5
            self.gust = way * (58 - 14 * self.lost_rounds)
            yield 4.2
            self.wind = way * 60
            self.gust = 0
            yield 1.2
            way = -way
        self.wind = 0

    def inspection(self):
        """DECA checks student stores. Somebody has to be on the boat before the bar over her is empty."""
        ship = self.judge = Actor("motorboat", 740, 200, shadow=False, lift=0, beat=0, visits=None, looks=False)
        who = Actor("judge-woman", 0, 0, shadow=False, face="west")
        ship.attach(who, 6, -12, behind=True)
        self.tells("The business club checks your boats", 99)
        self.sound("boat_horn")
        ship.flip = False
        yield ship.glide(590, 212, 1)
        who.say("I'm from DECA", 1.6)
        yield 1.3
        self.tells("Throw somebody where the woman stops", 99)
        for i in range(3):
            empty = [boat for boat in self.boats if not boat.crew] or self.boats
            boat = random.choice([b for b in empty if b is not ship.visits] or empty)
            ship.visits, ship.looks = boat, True
            ship.flip = boat.x > ship.x
            yield ship.glide(boat.x - 96, boat.y + 8, 1.2)
            boat.checks, left = True, 3.4
            who.say("Is anybody here?", 1.6)
            while left > 0:
                left -= self.dt
                who.bar = left / 3.4
                boat.shines = 110
                yield
            who.bar, boat.checks, ship.looks = None, False, False
            self.shows = None
            self.point()
            if boat.crew:
                self.checked += 1
                who.play("write")
                who.say("Good", 1.2)
                self.earns(15, boat)
            else:
                who.say("Nobody's here.", 1.6)
                self.sound("wrong")
            yield 1.1
        self.told = 0
        if self.checked == 3:
            self.boats[0].paper = Actor("certificate", self.boats[0].x + 36, self.boats[0].y + 0.3, z=40, shadow=False)
            self.boats[0].paper.hop(20, 0.5)
            yield self.banner("Certified", "DECA gave your store a certificate", 2.2)
            self.earns(40, self.thor)
        yield ship.glide(-120, 200, 1.6)
        ship.remove()
        self.judge = None

    def ferry(self):
        """The ferry out of the first year stops for ten minutes. Everybody wants something, and its wave goes under all the boats."""
        self.rush = True
        self.sound("ship_horn")
        self.launch().glide(250, 130, 9)
        self.tells("The ferry is here: double money!", 5)
        yield 1.5
        self.wave = 0
        yield 3
        self.wave = None

    def launch(self):
        """The whole ship, its side once more for in front of whoever is on it, and what the water shows of it."""
        self.ship = Actor("night_ferry", 900, 130, shadow=False, shines=170)
        self.ship.side = Actor("night_side", 900, 130.1, shadow=False)
        self.ship.mirror = Actor("night_mirror", 900, 190, layer="floor", alpha=0.75, shadow=False)
        return self.ship

    wave = ship = None
    aboard = ()                                        # who goes up and down with the ferry

    def time_up(self):
        self.clock = None
        if not self.last:
            self.last = True
            self.run(self.the_end())

    def the_end(self):
        """The boats go home and the ferry comes to the dock. First he throws all of them at once, and then himself."""
        self.reach = self.ring.alpha = self.glow.shines = 0
        self.gust = self.wind = 0
        self.tells("Everybody wants to be on the ferry", 99)
        for boat in self.boats:
            if boat.guests:
                self.run(self.leaves(boat.guests))
        yield self.until(lambda: not [who for who in self.crew if not who.waits and who not in self.tower], 5)
        for who in list(self.crew):
            if who not in self.tower:
                self.run(self.jumps_on(who))
                yield 0.18
        ship = self.ship or self.launch()
        for boat in self.boats:
            self.run(self.goes_home(boat))
        self.sound("ship_horn")
        yield ship.glide(306, 226, 2.6)
        self.tells("Throw all of them at once!", 99, "Press Space")
        self.final = 1
        yield self.until(lambda: self.final != 1, 7)
        self.final = 0
        yield from self.all_at_once(ship)
        self.tells("Nobody's left, so jump yourself!", 99, "Press Space")
        self.final = 2
        yield self.until(lambda: self.final != 2, 6)
        self.final = 0
        self.call()
        self.sound("throw")
        self.thor.say("Wheee!", 1.4)
        self.thor.layer, self.flying = "air", True
        self.slow(1.3, self.thor, 0.45)
        yield from self.path(self.thor, ship.x + 112, ship.y + 0.5, ROOFTOP, 1.0, 70, 1)
        self.thor.layer, self.thor.face = None, "south"
        self.sound("boing")
        self.shake(5)
        self.dark = 0.22
        self.aboard = self.crew + [self.thor]
        # over the open water on the right, and behind the roofs on the left, so all of them are in the sky
        for x, y, color, wait in ((500, 22, "gold", 0.45), (330, 6, "teal", 0.3), (590, 26, "pink", 0.45), (445, 14, "teal", 0.3), (130, 2, "gold", 0.3), (545, 18, "gold", 0.3),
                                  (230, 0, "pink", 0.7), (470, 24, "teal", 0), (500, 12, "gold", 0.1), (590, 14, "gold", 0), (390, 4, "pink", 0.1), (545, 28, "pink", 0.1), (620, 24, "teal", 0),
                                  (290, 0, "gold", 0.1), (430, 20, "gold", 0.1), (70, 4, "teal", 0.1), (520, 10, "teal", 0.35)):
            self.run(self.rocket(x, y, color))
            self.cheer(self.crew + [self.thor])
            yield wait
        self.finish("Everybody's on the ferry!", "You threw your people %d times and made $%d." % (self.thrown, self.score),
                    "A manager looks where the line is and gets the right people there.")

    final, flying = 0, False

    def goes_home(self, boat):
        for thing in (boat, boat.inside, boat.mirror, getattr(boat, "paper", None)):
            if thing:
                thing.glide(thing.x + (-420 if boat.x < 320 else 420), thing.y, 2.4)
        boat.shines = 0
        yield 2.4

    def all_at_once(self, ship):
        """The four of them in front of the moon, and then at the rail of the ferry."""
        for who in self.tower:
            who.alpha = 0
        self.thrown += len(self.tower)
        self.tower = []
        self.sound("throw")
        self.shake(3)
        self.call()
        them = Actor("flying", self.thor.x - 60, 340, layer="air", shadow=False, angle=-22)
        them.say("Wheeeeee!", 1.8)
        self.slow(1.4, None, 0.6)
        x, y, gone = them.x, them.y, 0
        while gone < 1:
            gone = min(1, gone + self.dt / 1.3)
            them.x = x + (880 - x) * gone
            them.y = y - 210 * math.sin(gone * 1.9)
            them.angle = -22 + 30 * gone
            yield
        them.remove()
        yield 0.25
        far, gone = Actor("flying_far", 700, 74, shadow=False, flip=True, angle=5), 0
        while gone < 1:
            if gone < 0.27 <= gone + self.dt / 1.9:
                self.slow(0.9, None, 0.4)              # the moon is just big enough for two of them
            gone = min(1, gone + self.dt / 1.9)
            far.x, far.y = 700 - 470 * gone, 74 - 79 * gone
            yield
        far.remove()
        for i, who in enumerate(self.crew):
            who.x, who.y, who.z, who.alpha, who.layer, who.face = ship.x + 150, ship.y - 0.4, 260, 1, None, "south"
            self.run(self.path(who, ship.x + RAIL[i], ship.y - 0.4 + i / 100, DECK, 0.55, 20, 1))
            yield 0.12
        yield 0.6
        self.sound("lands")
        self.burst("dust", (ship.x + 16, ship.y - 50), 8)

    def rocket(self, x, y, color):
        """A spark goes up from the other side of the town. Then the whole harbor is bright for a moment, and the water shows it too."""
        it = Actor(color + "0", x, 3, z=-120, shadow=False)
        while it.z < -y - 45:
            it.z = min(-y - 45, it.z + 260 * self.dt)
            yield
        self.sound("rocket")
        self.flash = 1
        shows = Actor(color + "0_water", x, 158 - y * 0.4, layer="floor", alpha=0.55, shadow=False)
        for i in range(8):
            it.picture = "%s%d" % (color, i)
            shows.picture = "%s%d_water" % (color, i)
            yield 0.1
        it.remove()
        shows.remove()

    # ---- every step

    def press(self, key):
        if key == "space":
            self.final = 0

    def click(self, x, y, thing):
        self.final = 0

    def update(self, dt):
        before = self.runs
        if not self.flying:
            self.moves_him(dt, SPEED * (1 - SLOWER * len(self.tower)))
            self.thor.face = None if abs(self.runs) > 12 else "north"
            if len(self.tower) > 2 and self.runs * before < 0 and abs(self.lean) > 0.8:
                self.run(self.topples(self.tower[-1]))
        self.floats(dt)
        self.stacks(dt)
        self.winds_up(dt)
        self.picks_up()
        for boat in self.boats:
            workers = [who for who in boat.crew if who.works]
            if workers and boat.guests and boat.guests.there and boat.guests.left:
                boat.work += dt * (sum(1.8 if who.quick else 1 for who in workers))
                if boat.work >= SELL:
                    boat.work = 0
                    self.run(self.sell(boat, workers[0]))
            elif workers and not (boat.guests and boat.guests.left) and (self.served or self._acting):
                for who in workers:
                    who.works = False
                    self.run(self.climbs(who, boat, who.alone and not boat.guests and not boat.checks))
        for flake in self.snow:
            flake.y += flake.falls * dt
            flake.x += (self.wind * 0.7 - 12) * dt * flake.falls / 50
            if flake.y > 726:
                flake.y -= 384
            flake.x = flake.x - 1376 if flake.x > 1008 else flake.x + 1376 if flake.x < -368 else flake.x
        if self.told and self.time > self.told:
            self.told = 0
        self.helps()

    def moves_him(self, dt, fast):
        """A short tap is a small step, and he slides a little when he stops. With the mouse he stays below it."""
        boat = self.wanted
        if self.tower and boat and abs(boat.x - self.gust - self.thor.x) < 50:
            fast *= max(0.3, 0.6 - 0.15 * self.lost_rounds)        # he gets slower below the boat he has to throw to, so nobody runs past it
        want = self.arrows[0] * fast
        if self.arrows[0]:
            self.follows = False
        elif self.mouse_moved or self.mouse_down:
            self.follows = True
        if self.follows and self.mouse:
            want = clamp((clamp(self.mouse[0], 24, 616) - self.thor.x) * 14, -fast, fast)
        self.runs += clamp(want - self.runs, -dt * 2400, dt * 2400)
        was, self.thor.x = self.thor.x, clamp(self.thor.x + self.runs * dt, 24, 616)
        if self.thor.x == was:
            self.runs = 0

    follows = False

    def tells(self, text, seconds, sub=None):
        """Something new on top for a while, and after that it's what he has to do next again."""
        self.told, self.line_now = self.time + seconds, None
        self.call(text, sub)

    def floats(self, dt):
        """Everything on the water goes up and down, and so does everybody on it. The fire flickers, and rockets make the night bright."""
        k = math.sin(self.time * 11) * math.sin(self.time * 4.3)
        self.fire.shines = 84 + 9 * k
        self.fire_light.alpha = 0.8 + 0.18 * k
        if self.time > self.fire.turns:
            self.fire.picture, self.fire.turns = "fire%d" % random.randrange(6), self.time + 0.11
        if random.random() < dt * 1.4:
            self.burst("sparks", (604, 222), 1)
        self.flash = max(0, self.flash - dt * 2.6)
        self.darkness = max(0, self.dark - 0.2 * self.flash)
        if self.ship:
            up = 1.5 * math.sin(self.time * 1.3)
            for thing in [self.ship.side] + list(self.aboard):
                thing.z += up - self.ship.z
            self.ship.z = up
            if self.aboard and random.random() < dt * 5:
                self.burst("smoke", (self.ship.x + 36, self.ship.y - 172), 1)
            self.ship.side.x, self.ship.side.y = self.ship.x, self.ship.y + 0.1
            self.ship.mirror.x, self.ship.mirror.y = self.ship.x, self.ship.y + 60
        if self.wave is not None:
            self.wave += dt
        for boat in self.boats:
            up = math.sin(self.time * 1.7 + boat.beat) * 2
            if self.wave is not None:
                k = self.wave * 1.4 - (640 - boat.x) / 640
                up += 16 * math.sin(k * math.pi) if 0 < k < 1 else 0
            down = boat.wakes * math.sin(boat.wakes * 9) * 5
            boat.wakes = max(0, boat.wakes - dt * 1.6)
            change = up - down - boat.z
            boat.z += change
            for who in boat.crew:
                if who.works or who.waits:
                    who.z += change
            boat.inside.z = boat.z
            busy = [who for who in boat.crew if who.works or who.waits]
            boat.inside.tint = None if busy else DARK
            if not boat.checks:
                boat.shines = 96 if busy else 0
            if boat.guests:
                boat.guests.z = up * 0.8
