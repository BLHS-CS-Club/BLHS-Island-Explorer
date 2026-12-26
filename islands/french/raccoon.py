"""French II. A raccoon took the key to the palace of ice and everybody's stuff. People shout in French what he did, and what he's going to do."""
import math
import random

from minigame import Actor, Game, Key, Line, Words, clamp, people, pictures, shuffled

FLOORS = (283, 195, 97)                         # how far down the screen the three floors are, the ground first
BAYS = (69, 344, 656)                           # where the doors are: on the left, in the middle and on the right
EDGES = ((26, 121), (290, 395), (616, 676))     # up there every balcony goes from here to here, and between them is only air
FAST, SECONDS = 300, 0.4                        # how fast Thor runs, and how long he takes for one floor
UP, DOWN, LEFT, RIGHT = "up", "down", "left", "right"
DID = {UP: "Il est|monté !", DOWN: "Il est|descendu !", LEFT: "Il est parti|à gauche !", RIGHT: "Il est parti|à droite !"}
WILL = {UP: "Il va|monter !", DOWN: "Il va|descendre !", LEFT: "Il va partir|à gauche !", RIGHT: "Il va partir|à droite !"}
# he sneaks around to this, and it gets faster when it's dark
PLACES = [(floor, bay) for floor in (0, 1, 2) for bay in (0, 1, 2)]
WHO = {(0, 0): "boy-knit-hat", (0, 1): "girl-red-braids", (0, 2): "girl-rain-jacket", (1, 0): "boy-teal-hat", (1, 1): "girl-goggles", (1, 2): "boy-green-hoodie",
       (2, 0): "girl-blue-rain-jacket", (2, 1): "boy-letterman", (2, 2): "girl-black-headscarf"}
people("boy-knit-hat girl-red-braids girl-rain-jacket boy-teal-hat girl-goggles boy-green-hoodie girl-blue-rain-jacket boy-letterman girl-black-headscarf")
STAND = (105, 383, 627)                         # where they stand, next to the door
RAILS = (("l3", 73, 100), ("m3", 342, 100), ("r3", 650, 104), ("l2", 73, 198), ("m2", 342, 198), ("r2", 650, 212))
STOLEN = ["burger", "whistle", "chips", "apple", "pizza", "chocolate", "taco", "gold-whistle", "straw-hat", "lemonade", "notebook", "ball", "camera", "drum",
          "banana", "fries", "juice", "shirt", "cereal", "orange", "spaghetti", "cheese", "megaphone", "strawberry"]
pictures("raccoon.png", 96, 104, "coon coon_low coon_dizzy coon_sorry coon_run", whole=True)
pictures("fireworks.png", 96, 96, [color + "-" + str(n) for color in ("gold", "pink", "teal") for n in range(1, 9)])
pictures("sacks.png", 56, 56, "sack_1 sack_2 sack_3 sack_4", whole=True)
pictures("front_hats.png", 100, 88, "front_1 front_2 front_3", whole=True)
pictures("snow_bits.png", 32, 28, "snow_0 snow_1 snow_2 snow_3 snow_4", whole=True)
# this light lies right on the stones of the painting, so its empty edges have to stay or it slides off them
pictures("lantern_light.png", 688, 133, "on_the_pillars", whole=True)
for floor, tall in enumerate((127, 123, 98)):
    pictures("glow_%d.png" % floor, 688, tall, "in_the_doors_%d" % floor, whole=True)
ROWS = (100, 156, 212)                          # what they shout hangs in the two big windows, and there's room for three of them, one under the other


def feet(floor, x):
    """How far down the screen his feet are there. On the right the balconies go up and down a little."""
    far = clamp(x - 614, 0, 58)
    return FLOORS[floor] + (0.08, 0.2, -0.3)[floor] * far


class Door:
    """Only a place. There's nothing to look at, and the fewer things there are, the easier it is on a slow laptop."""

    def __init__(self, x, y):
        self.x, self.y = x, y


class Raccoon(Game):
    title = "Who Has the Key?"
    how = "A raccoon took the key to the ice palace and everybody's stuff. People shout where he went and where he's going. Every time you catch him he drops something, and 15 things is good."
    controls = [("arrows", "run, up and down a floor"), ("click", "or click where to go")]
    goals = (7, 15, 23)
    backs = [("view_night", -42, 0.7), ("view_dusk", -42, 0.7), ("view_sun", -42, 0.7), ("hall_night", -42, 1), ("hall_dusk", -42, 1), ("hall_sun", -42, 1)]
    bounds = (0, 0, 688, 300)
    sounds_like = "room"
    moves = []
    sign = "left"
    school = "In French II you still act things out in class."

    def start(self):
        self.camera = 30                                                        # the hall is 48 wider than the screen, and the view goes along with him a little
        self.rails = [Actor("rail_%s_sun" % name, x, y, shadow=False, name=name) for name, x, y in RAILS]
        self.glow = [Actor("in_the_doors_%d" % f, 344, (333, 233, 117)[f], layer="floor", shadow=False, alpha=0) for f in (0, 1, 2)]
        self.lanterns = [Actor("hall_lantern", x, 112, layer="floor", joint="top", shadow=False, swings=5) for x in (139, 266, 419, 587)]
        self.lantern_light = Actor("on_the_pillars", 344, 111, z=-90, layer="floor", shadow=False, alpha=0.25)     # behind the lanterns
        self.panther = Actor("ice_panther", 203, 277, shadow=False)
        self.doors = {at: Door(BAYS[at[1]], feet(at[0], BAYS[at[1]])) for at in PLACES}
        self.eyes = [Actor("coon_eyes", BAYS[at[1]], FLOORS[at[0]] - 12, at=at, layer="floor", shadow=False, alpha=0) for at in PLACES if at[1] < 2]
        self.folk = {at: Actor(WHO[at], STAND[at[1]], feet(at[0], STAND[at[1]]) - 1, face=("west", "west", "east")[at[1]]) for at in PLACES}
        self.plates = {}                                                        # what somebody shouts stands next to their head
        self.coon = Actor("coon", 203, 278, z=112, at_place=(0, 1), shadow=False)
        self.sack = Actor("sack_4", 0, 0, joint="bottom", shadow=False)
        self.coon.attach(self.sack, -20, -14, behind=True)
        self.thor = Actor("thor", 292, FLOORS[0], floor=0, shines=74)
        # the light comes in from behind them, so their shadows lie long on the snow in front of them
        self.shades = [Actor(who.picture, 0, 0, layer="floor", joint="bottom", shadow=False, angle=180, tint="#1a1226", alpha=0, of=who) for who in (self.thor, self.coon)]
        self.vx, self.flying, self.aims_at, self.hint, self.stood = 0, 0, None, None, 0
        self.after_him = self.was_at = self.first = None                        # where he is right now, where Thor was when they shouted, and where he went first
        self.lamps, self.taken, self.heard, self.stole = [], shuffled(STOLEN), {}, len(STOLEN)
        self.has_key = self.chase = False
        self.began = self.lying = self.sister = None
        self.surprise = random.randint(0, 2)
        self.help = 0.2                                 # somebody slow gets a little more time after every one he missed
        self.wanted = "Follow what they shout!"
        self.hats = [Actor("front_%d" % (1 + i % 3), 0, 340 + 5 * (i % 2), from_x=x, layer="air", shadow=False, tick=random.random() * 6) for i, x in enumerate((150, 238, 470, 562))]
        self.snow = [Actor(random.choice(("flake", "small_flake")), 0, random.randint(40, 240), layer="floor", shadow=False, hole=i % 2,
                           across=random.random(), falls=random.randint(16, 34), swing=random.random() * 6) for i in range(18)]
        self.run(self.ice_breaks())
        self.run(self.they_freeze())

    # ---- the way through the palace

    def play(self):
        yield from self.steals()
        steps = 2
        while self.clock > 78:
            got = yield from self.chases(steps)
            steps = min(5, steps + 1) if got else max(2, steps - 1)             # somebody slow gets shorter ways
        self.now_he("Be there before he is!", "Il va means he's about to.")
        self.later("sun", "dusk", 0.12)
        yield from self.comes_out()
        while self.clock > 54:
            yield from self.about_to()
        self.now_he("Where is he going?", "Il est means he did. Il va means he's about to.")
        self.later("dusk", "night", 0.35)
        while self.clock > 30:
            yield from self.was_or_will()
        yield from self.the_key()

    def now_he(self, wanted, how=None):
        """The line on top: what there is to do now."""
        self.wanted = wanted
        self.told = stamp = self.time
        self.call(wanted, how)
        if how:
            self.after(4.5, self.only_wanted, stamp)

    def later(self, gone, now, dark):
        """The sun goes down, in here and out there."""
        self.fade("view_" + gone, 0, 3)
        self.fade("hall_" + gone, 0, 3)
        self.darkness = dark
        if now == "dusk":                               # the sky never gets darker than it's painted, so now the light comes in through the windows
            for x, wide in ((203, 84), (502, 112)):
                for y in (105, 195):
                    Actor(None, x, y, shines=wide)
        self.after(1.4, self.rails_too, now)
        self.run(self.lanterns_on(0.65 if now == "dusk" else 1))

    def lanterns_on(self, much):
        """It gets dark, so you see the light of the lanterns more and more."""
        while self.lantern_light.alpha < much:
            self.lantern_light.alpha = min(much, self.lantern_light.alpha + self.dt / 5)
            yield
        for one in self.lanterns:
            one.shines = 58

    def rails_too(self, now):
        for one in self.rails:
            one.picture = "rail_%s_%s" % (one.name, now)
        for one in self.hats:
            one.tint = "#c79cc0" if now == "dusk" else "#6c7cb4"

    def steals(self):
        """He sits on the panther with the key, laughs, and is gone. The first time goes slowly."""
        c = self.coon
        c.say("Coucou !", 1.6)
        self.sound("laugh")
        yield 1.2
        self.shout((0, 1), "Le raton laveur|a la clé !")
        yield 1.4
        c.picture = "coon_run"
        yield c.toss(300, FLOORS[0], 0.45, 40)
        yield c.toss(BAYS[1], FLOORS[1], 0.45, 60)
        self.dives((1, 1))
        self.now_he(self.wanted)
        # the clock hasn't started yet, so he has all the time he wants for his first one
        got = yield from self.gets_there((0, 1), (1, 1), UP, DID, 30)
        yield from self.found((1, 1)) if got else self.gets_away((1, 1))

    # ---- what they shout

    def shout(self, at, text):
        """Somebody shouts, and it hangs in the window next to them. Down on the ground it hangs over their heads, or everybody would run through words."""
        self.hush_there(at)
        who, side = self.folk[at], -1 if at[1] == 2 else 1
        plate = Words(text.replace("|", "\n"), who.x + side * 27, 0, size=2, plate=True, align="left" if side > 0 else "right")
        tail = [Line([], color, wide) for color, wide in (("#101e29", 3), ("#b98a4e", 2))]
        self.plates[at] = (text, [plate] + tail)
        # whoever stands further up has their words further up too, and nobody's words are on top of somebody else's
        free = [0, 1, 2]
        for one in sorted(p for p in self.plates if (p[1] > 0) == (at[1] > 0)):
            want = (2 if at[1] else 1, 1, 0)[one[0]]                            # on the left the panther sits in the lowest row
            row = [r for r in (want, want - 1, want - 2, want + 1, want + 2) if r in free][0]
            free.remove(row)
            self.plates[one][1][0].row = ROWS[row]
        plate.y = plate.row
        self.hangs(at)
        who.hop(10, 0.22)

    def hangs(self, at):
        """The words glide to their row when somebody else needs their place, and a tail goes down to whoever shouts."""
        who, side = self.folk[at], -1 if at[1] == 2 else 1
        plate, dark, edge = self.plates[at][1]
        far = plate.row - plate.y
        plate.y = plate.row if abs(far) < 1 else plate.y + far * min(1, 16 * (self.dt or 0.016))
        x, low, mouth = plate.x + side * 3, plate.y - 4, who.y - 47
        if low - 40 > mouth:                            # over it, next to it or under it
            a, b = (x + side * 6, low - 44), (x + side * 18, low - 44)
        elif low < mouth + 8:
            a, b = (x + side * 6, low), (x + side * 18, low)
        else:
            a, b = (x, mouth - 5), (x, mouth + 5)
        tip = who.x + side * 16, mouth
        dark.points = [p for k in (0.1, 0.3, 0.5, 0.7, 0.9) for p in ((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k), tip, None)]
        edge.points = [a, tip, b]

    def hush_there(self, at):
        if at in self.plates:
            for one in self.plates.pop(at)[1]:
                one.remove()

    def quiet(self):
        """Nobody shouts anymore."""
        for at in list(self.plates):
            self.hush_there(at)

    # ---- where he went

    def next(self, at, way):
        """Which place that is from there, or None when it doesn't go any further."""
        to = (at[0] + (way == UP) - (way == DOWN), at[1] + (way == RIGHT) - (way == LEFT))
        return to if 0 <= to[0] <= 2 and 0 <= to[1] <= 2 else None

    def dives(self, at):
        """He's in there."""
        c = self.coon
        c.alpha = self.sack.alpha = 0
        c.at_place = at
        self.burst("dust", (self.doors[at].x, self.doors[at].y), 10)
        self.sound("wardrobe_close")

    def comes_up(self, at, picture="coon"):
        """And there he is again."""
        c, door = self.coon, self.doors[at]
        c.stop()
        c.x, c.y, c.z, c.at_place, c.picture = door.x, door.y - 0.5, 0, at, picture
        c.alpha = self.sack.alpha = 1

    def ways_from(self, here, not_back=None):
        """Where he can go from there, and not right back to where he came from."""
        back = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}.get(not_back)
        return [w for w in (UP, DOWN, LEFT, RIGHT) if self.next(here, w) and w != back]

    def chases(self, steps):
        """He runs through the ice behind the doors. Whoever he got past shouts where he went, and when Thor is there the next one does, faster and faster."""
        here, last = self.coon.at_place, None
        self.comes_up(here)
        self.coon.hop(30, 0.3)
        self.sound("laugh")
        yield 0.35
        self.dives(here)
        for i in range(steps):
            self.quiet()
            last = random.choice(self.ways_from(here, last))
            to = self.next(here, last)
            got = yield from self.gets_there(here, to, last, DID, self.harder(1.5, 0.9) - 0.08 * i)
            here = to
            if not got:
                yield from self.gets_away(to)
                return False
            self.folk[to].hop(9, 0.2)
        yield from self.found(here, 2 if steps > 3 else 1)
        return True

    def gets_there(self, here, to, way, words, think):
        """Somebody shouts where he went, and Thor runs after him. True when he's there in time."""
        t = self.thor
        self.was_at, self.after_him, self.first = (t.floor, self.bay(t.x)), to, None
        self.shout(here, words[way])
        self.rustles()
        new = (words is WILL, way) not in self.heard
        left = self.far(to) + think + self.help + (3.2 if new else 0)
        waited = 0
        while left > 0 and not self.lands_on(to):
            left -= self.dt
            waited += self.dt
            # nobody has to know a word before. the first time the key for it shows up after a moment
            if new and waited > (0.7 if self.began else 0.2) and not self.hint and t.floor == self.was_at[0]:
                self.teach(way if t.floor != to[0] or way in (LEFT, RIGHT) else way)
            if not self.began:
                left = think
            yield
        self.learned()
        self.after_him = None
        if left <= 0:
            return False
        self.heard[words is WILL, way] = True
        return True

    def rustles(self):
        """Somebody looks out of a few of the doors, and it's hardly ever him."""
        for one in self.eyes:
            if random.random() < 0.35:
                self.after(random.random() * 0.5, self.blinks, one)

    def blinks(self, one):
        for k in (0.5, 1, 1, 1, 1, 0.2, 1, 1, 1, 0.5, 0):
            one.alpha = k
            yield 0.07

    def found(self, at, much=1):
        """He runs right into him and drops something. After a long way it's two things."""
        self.quiet()
        self.burst("dust", (self.doors[at].x, self.doors[at].y), 12)
        self.sound("chest")
        self.comes_up(at)
        yield from self.caught(much=much)

    def gets_away(self, at):
        """Too slow. He looks out of the door where he really is."""
        self.quiet()
        self.comes_up(at)
        self.coon.hop(34, 0.4)
        self.coon.say("Coucou !", 1.1)
        self.sound("laugh")
        self.help = min(2.2, self.help + 0.55)
        yield 1

    def caught(self, dizzy=0.75, much=1):
        """Bump! He sees stars, and something falls out of his sack."""
        c = self.coon
        c.stop()
        c.z, c.picture = 0, "coon_dizzy"
        left, right = EDGES[c.at_place[1]] if c.at_place[0] else (40, 660)
        x = clamp(c.x + (24 if c.x < 344 else -24), left + 18, right - 10)
        c.toss(x, feet(c.at_place[0], x), 0.3, 34)
        self.shake(5, 0.2)
        self.sound("pin")
        self.burst("stars", c, 8)
        self.freeze(0.05)
        self.gives_back(much)
        self.cheer([who for at, who in self.folk.items() if self.apart(at, c.at_place) < 2], 0.6)
        self.stole = max(0, self.stole - much)
        self.sack.picture = "sack_%d" % clamp(1 + self.stole // 7, 1, 4)        # it gets thinner every time
        self.sack.pop(1.4)
        for i in range(much):
            self.after(0.18 * i, self.goes_home, self.taken.pop() if self.taken else "apple", c.x, c.y)
        yield dizzy
        c.picture = "coon"

    def goes_home(self, what, x, y):
        """What he took flies back to whoever it belongs to."""
        it = Actor(what, x, y, z=50, layer="air", shadow=False)
        it.pop(1.6)
        yield 0.3
        owner = min(self.folk.values(), key=lambda who: abs(who.y - y) + abs(who.x - x) + random.randint(0, 300))
        yield it.toss(owner.x, owner.y, 0.5, 60, z=40)
        it.remove()
        owner.hop(20, 0.4)
        if owner.y > 110:                               # up there it would be under the line on top
            owner.say("Merci !", 0.9)

    def gives_back(self, n):
        self.score = max(0, self.score + n)
        if n > 0:
            self.help = max(-0.2, self.help - 0.15)
            self.sound("right")
            self.float("+%d" % n, self.thor, "good")
        self.call_again()

    def call_again(self):
        """What he's got back so far stands there for a moment, and then only what there is to do, so there's room for what they shout."""
        self.told = stamp = self.time
        self.call(self.wanted, "%d thing%s back" % (self.score, "" if self.score == 1 else "s") if self.score else None)
        if self.score:
            self.after(1.3, self.only_wanted, stamp)

    def only_wanted(self, stamp):
        if self.told == stamp and self.clock:
            self.call(self.wanted)

    def occupied(self, at):
        """Somebody else is in there, and they aren't happy about it."""
        door, t = self.doors[at], self.thor
        voice = Actor(None, door.x, door.y, z=(74, 74, 44)[at[0]], shadow=False)        # over the door, so his face stays free
        voice.say("Occupé !", 1.1)
        self.after(1.3, voice.remove)
        self.sound("knock")
        self.gives_back(-1)
        self.surprise = (self.surprise + 1) % 3
        if self.surprise == 0:
            self.run(self.snowed_in())
        else:
            it = Actor(("goose_wide", "cat")[self.surprise - 1], door.x, door.y + 1, shadow=False)
            it.flip = door.x > 344
            self.sound("flock" if self.surprise == 1 else "purr")
            it.toss(door.x + (150 if door.x < 344 else -150), 330, 0.9, 80)
            self.after(0.9, it.remove)
        self.flies(clamp(t.x + (-20 if door.x < 344 else 20), *EDGES[at[1]]), at[0], 0.25, 18)

    def snowed_in(self):
        """The snow over the door comes down on his head, and he wears it until he shakes it off."""
        t = self.thor
        it = Actor("snow_heap", t.x, t.y + 1, z=118, scale=0.6, shadow=False)
        while it.z > t.z + 50:
            it.x, it.y, it.z = t.x, t.y + 1, it.z - 260 * self.dt
            yield
        self.sound("crate")
        self.shake(3, 0.2)
        t.attach(it, 0, -47)
        self.powder(6)
        yield 0.75
        t.wiggle()
        yield 0.15
        it.remove()
        self.sound("slide")
        self.powder(10)

    def powder(self, many):
        """Little lumps of snow fly off his head."""
        t = self.thor
        for n in range(many):
            it = Actor("snow_%d" % (2 + n % 3), t.x + random.randint(-12, 12), t.y + 2, z=t.z + 56, shadow=False)
            it.toss(it.x + random.randint(-46, 46), t.y + 2, random.uniform(0.35, 0.6), random.randint(8, 34))
            self.after(0.62, it.remove)

    def too_late(self, minus):
        self.coon.say("Trop tard !", 1)
        self.sound("laugh")
        self.help = min(2.2, self.help + 0.55)
        if minus:
            self.gives_back(-1)
        yield 0.8

    # ---- where he's going

    def comes_out(self):
        self.comes_up(self.coon.at_place)
        self.coon.hop(30, 0.3)
        yield 0.3

    def far(self, at):
        """How long Thor needs to get there."""
        return abs(BAYS[at[1]] - self.thor.x) / FAST + abs(at[0] - self.thor.floor) * SECONDS + 0.12

    def lands_on(self, at):
        """Is Thor standing where he comes down?"""
        return self.thor.floor == at[0] and abs(self.thor.x - BAYS[at[1]]) < 64 and self.flying < 0.15

    def about_to(self):
        """He crouches, somebody sees what he's up to, and then he jumps, right into Thor's arms or not."""
        c, here = self.coon, self.coon.at_place
        ways = self.ways_from(here)
        way = random.choice([w for w in ways if self.far(self.next(here, w)) > 0.3] or ways)
        to = self.next(here, way)
        c.picture = "coon_low"
        c.flip = (way != LEFT) if self.score > 6 else (way == LEFT)             # later his eyes lie
        c.wiggle()
        self.quiet()
        got = yield from self.gets_there(here, to, way, WILL, self.harder(1.5, 0.75))
        if got and self.first == to:
            yield 0.12
        yield from self.jumps_to(to)
        self.quiet()
        if self.lands_on(to):
            yield from self.caught(0.4)
        else:
            yield from self.too_late(False)

    def jumps_to(self, to):
        c, door = self.coon, self.doors[to]
        c.picture = "coon_run"
        c.flip = door.x < c.x
        self.sound("whoosh")
        yield c.toss(door.x, door.y - 0.5, 0.5, 16 if door.y < 120 else 40)
        c.at_place = to
        c.picture = "coon"
        self.burst("dust", c, 6)

    def was_or_will(self):
        """Two shout at once. One saw where he was, and the other one sees where he's going."""
        c = self.coon
        c.alpha = self.sack.alpha = 0
        self.burst("smoke", c, 8)
        every = [(a, w, self.next(a, w), v, self.next(self.next(a, w), v)) for a in PLACES for w in self.ways_from(a) for v in self.ways_from(self.next(a, w), w)]
        good = [t for t in every if 0.4 < self.far(t[4]) < 1.7 and self.far(t[2]) > 0.3] or every
        was, way, here, will, to = random.choice(good)
        self.quiet()
        if random.random() < 0.5:                       # the first one who shouts isn't always the wrong one
            self.shout(was, DID[way])
            got = yield from self.gets_there(here, to, will, WILL, self.harder(1.9, 1.0))
        else:
            self.after(0.25, self.shout, was, DID[way])
            got = yield from self.gets_there(here, to, will, WILL, self.harder(1.9, 1.0))
        fooled = self.first in (here, was)              # whoever ran after the wrong one finds nobody there
        self.comes_up(here)
        yield from self.jumps_to(to)
        self.quiet()
        if self.lands_on(to):
            yield from self.caught()
        else:
            yield from self.too_late(fooled)

    # ---- the key

    def the_key(self):
        """His sack is empty, and now the key falls out too. The palace needs it three times, once on every floor."""
        self.darkness = 0.62
        self.quiet()
        c, t = self.coon, self.thor
        self.comes_up((t.floor, self.bay(t.x)), "coon_dizzy")
        self.sack.picture = "sack_1"
        key_x = c.x
        self.key = Actor("ice_key", key_x, c.y, z=40, layer="air", shines=90, shadow=False)
        self.key.pop(1.8)
        self.sound("keys_fall")
        self.wanted = "Light all three floors!"
        self.call(self.wanted, "Hold the key in the lanterns.")
        yield 0.8
        self.key.fly_into(t, 0.3)
        yield 0.3
        self.key = Actor("ice_key", t.x, t.y, layer="air", shines=104, shadow=False)
        self.has_key = True
        self.lamps = [Actor("ice_lamp", x, feet(f, x) - 1, floor=f, full=0, shines=30) for f, x in ((0, 502), (1, 42), (2, 306))]
        self.sack.remove()
        c.picture = "coon_low"
        far = (2 - t.floor if t.floor != 1 else 2, 2 if t.x < 344 else 0)
        door = self.doors[far]
        self.sister = Actor("coon_low", door.x, door.y - 0.5, tint="#9cc4ff", at_place=far, off_to=far, shadow=False)
        c.off_to = c.at_place
        self.chase = True
        self.run(self.hunts(c, "Il"))
        self.run(self.hunts(self.sister, "Elle"))
        yield self.until(lambda: all(l.full >= 1 for l in self.lamps), max(1, self.clock - 4))
        self.chase = False
        for l in self.lamps:
            if l.full < 1:
                l.full = 1
                self.lights_up(l)
                yield 0.6
        yield from self.roar()

    def hunts(self, c, who):
        """They want the key back, and somebody always shouts what they're going to do."""
        yield random.uniform(0.6, 1.4)
        while self.chase:
            here, other = c.at_place, self.sister if c is self.coon else self.coon
            ways = [w for w in WILL if self.next(here, w) and self.next(here, w) not in (other.at_place, other.off_to)]
            if not ways:                                # the two never sit in the same door
                yield 0.3
                continue
            mine = (self.thor.floor, self.bay(self.thor.x))
            closer = [w for w in ways if self.apart(self.next(here, w), mine) < self.apart(here, mine)]
            way = random.choice(closer or ways)
            c.picture, c.off_to = "coon_low", self.next(here, way)
            self.shout(here, WILL[way].replace("Il", who))
            yield 1.25
            self.hush_there(here)
            if not self.chase:
                break
            door = self.doors[self.next(here, way)]
            c.picture = "coon_run"
            c.flip = door.x < c.x
            yield c.toss(door.x, door.y - 0.5, 0.5, 16 if door.y < 120 else 40)
            c.at_place = self.next(here, way)
            c.picture = "coon_low"
            yield self.harder(0.9, 0.5)

    def apart(self, a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def loses_key(self):
        """They got him, and the key flies to another floor."""
        self.has_key = False
        self.sound("metal")
        self.shake(4, 0.2)
        self.thor.say("Aïe !", 0.8)
        at = random.choice([a for a in PLACES if a[0] != self.thor.floor])
        door = self.doors[at]
        self.key.toss(door.x, door.y, 0.7, 70, z=26)
        self.lying, self.since = at, self.time

    def lights_up(self, lamp):
        """A lamp goes on behind every door of that floor."""
        self.sound("win")
        self.sound("glass")
        self.run(self.warms(self.glow[lamp.floor]))
        self.darkness = max(0.2, self.darkness - 0.14)
        lamp.shines = 96
        for at, who in self.folk.items():
            if at[0] == lamp.floor:
                who.hop(16, 0.4)
                who.shines = 88
        self.call(self.wanted, "%d of 3 floors" % sum(l.full >= 1 for l in self.lamps))

    def warms(self, glow):
        for k in (0.25, 0.1, 0.5, 0.3, 0.7, 0.85, 1):
            glow.alpha = k
            yield 0.07

    def roar(self):
        """The light runs down into the panther, he opens his eyes and roars."""
        self.clock = None
        self.quiet()
        self.call("On l'a !")
        self.panther.shines = 120
        yield 0.9
        self.darkness = 0
        self.panther.play("roar", 1.6)
        self.panther.pop(1.15)
        self.shake(9, 1)
        self.sound("hull")
        for c in (self.coon, self.sister):
            c.stop()
            c.z, c.picture = 0, "coon_dizzy"
            c.hop(40, 0.5)
        for x, y in ((470, 120), (540, 84), (206, 96), (500, 74), (240, 110)):
            self.run(self.firework(x, y))
            self.cheer(list(self.folk.values()) + [self.thor], 0.8)
            yield 0.42
        yield 0.9
        self.finish("On l'a !", "You got %d things back, and the whole palace is lit." % self.score, "Il est monté means he went up. Il va monter means he's going to.")

    def firework(self, x, y):
        self.sound("firework")
        color = random.choice(("gold", "pink", "teal"))
        burst = Actor(color + "-1", x, y + 48, layer="floor", shadow=False, shines=90)
        for n in range(2, 9):
            yield 0.1
            burst.picture = "%s-%d" % (color, n)
        burst.remove()

    # ---- what goes on by itself

    def alive(self, dt):
        """It snows out there, everybody in front of us moves a little, and the light in the doors flickers."""
        for one in self.snow:
            one.y += one.falls * dt
            left, wide = ((158, 90), (442, 122))[one.hole]
            one.x = left + one.across * wide + 5 * math.sin(self.time * 1.3 + one.swing)
            if one.y > 244:
                one.y, one.across = 44 if one.hole else 62, random.random()
        for one in self.hats:
            one.x = one.from_x - (self.camera - 31) * 0.8
            one.z = 2 * math.sin(self.time * 2.2 + one.tick) + (6 * abs(math.sin(self.time * 9 + one.tick)) if self.streak > 2 or not self.clock and self.began else 0)
        for one in self.glow:
            if one.alpha > 0.94:
                one.alpha = 0.97 + 0.03 * math.sin(self.time * 11 + one.y)
        for one in self.shades:
            who = one.of
            one.x, one.y, one.picture, one.flip, one.face = who.x, FLOORS[0] + 2, who.picture, not who.flip, who.face
            one.alpha = 0.4 * who.alpha if who.y > 270 and who.z < 50 else 0
        for at, (text, (plate, *tail)) in self.plates.items():
            if plate.y != plate.row:
                self.hangs(at)
        c = self.coon
        c.angle = 3 * math.sin(self.time * 5) if c.picture in ("coon", "coon_low") else 0

    def ice_breaks(self):
        """Every now and then an icicle cracks off."""
        while True:
            yield random.uniform(1.6, 3.6)
            floor = random.choice((0, 1))
            it = Actor("icicle", random.choice((36, 112, 300, 388, 622)), FLOORS[floor + 1] + 46, layer="floor", shadow=False)
            for i in range(24):
                it.angle = 5 * math.sin(i * 1.5)
                yield
            it.angle = down = 0
            while it.y < FLOORS[floor] + 3:
                down += 900 * self.dt
                it.y += down * self.dt
                yield
            self.burst("drops", it, 5)
            it.remove()

    def they_freeze(self):
        """It's cold in there, and you see their breath."""
        while True:
            yield random.uniform(0.5, 1.1)
            at = random.choice(PLACES)
            who = self.folk[at]
            self.run(self.breath(who.x, who.y - 40, 1 if who.face == "east" else -1))
            if at not in self.plates and random.random() < 0.4:
                who.wiggle()

    def breath(self, x, y, side):
        it = Actor("puff", x + 14 * side, y + 6, alpha=0.5, scale=0.35, shadow=False)
        while it.alpha > 0.04:
            it.x, it.y, it.scale, it.alpha = it.x + 13 * side * self.dt, it.y - 7 * self.dt, it.scale + 0.45 * self.dt, it.alpha - 0.42 * self.dt
            yield
        it.remove()

    # ---- what he has never done before

    def teach(self, key):
        self.learned()
        self.hint = Key(key, 0, 0)

    def learned(self):
        if self.hint:
            self.hint.remove()
        self.hint = None

    # ---- his keys

    def begins(self):
        """Nothing runs out before he has done something."""
        if not self.began:
            self.began, self.clock = self.time, 106

    def press(self, key):
        if key in (UP, DOWN, LEFT, RIGHT):
            self.begins()
            self.aims_at = None
        if key in (UP, DOWN) and not self.flying:
            self.floor_by(1 if key == UP else -1)

    def click(self, x, y, thing):
        """A click is a place in the palace, and he finds the way."""
        self.begins()
        floor = min((0, 1, 2), key=lambda f: abs(FLOORS[f] - 34 - y))
        if floor:
            left, right = EDGES[self.bay(x)]
            x = clamp(x, left + 6, right - 6)
        self.aims_at = (clamp(x, 40, 668), floor)

    def bay(self, x):
        """Which of the three parts of the hall that is."""
        return 0 if x < 206 else 1 if x < 506 else 2

    def way(self):
        """Which way he runs, and with the mouse he also changes the floor by himself."""
        if self.aims_at:
            x, floor = self.aims_at
            if floor != self.thor.floor:
                if not self.flying:
                    self.floor_by(1 if floor > self.thor.floor else -1)
                return 0
            far = x - self.thor.x
            if abs(far) < 6 + abs(self.vx) * 0.1:
                self.aims_at = None
                self.vx *= 0.3
                return 0
            return clamp(far / 30, -1, 1)
        return ("right" in self.holding) - ("left" in self.holding)

    def floor_by(self, n):
        t, to = self.thor, self.thor.floor + n
        if not 0 <= to <= 2:
            return
        x = clamp(t.x + self.vx * SECONDS * 0.5, 40, 668)
        if to:
            left, right = EDGES[self.bay(x)]
            x = clamp(x, left + 8, right - 8)
        self.flies(x, to, SECONDS, 40 if n > 0 else 14)
        self.sound("whoosh")

    def flies(self, x, floor, seconds, high):
        self.thor.floor = floor
        self.thor.toss(x, feet(floor, x), seconds, high)
        self.flying = seconds

    def leaps(self, bay):
        """Right out over the edge, past the window, and onto the next balcony."""
        t = self.thor
        x = EDGES[bay][0] + 16 if bay > self.bay(t.x) else EDGES[bay][1] - 16
        self.burst("dust", t, 5)
        self.sound("whoosh")
        self.vx = FAST if x > t.x else -FAST
        self.flies(x, t.floor, abs(x - t.x) / 390, 44 if t.floor == 1 else 26)

    # ---- 60 times a second

    def update(self, dt):
        t = self.thor
        if self.flying:
            self.flying = max(0, self.flying - dt)
            if not self.flying:
                self.burst("dust", t, 4)
        way = self.way()
        if not self.flying:
            # it's ice, so he gets going fast and doesn't stop right away
            quick = (1600 if way else 700) * dt
            self.vx += clamp(way * FAST - self.vx, -quick, quick)
            here = self.bay(t.x)
            door = BAYS[here] - t.x
            if not way and self.after_him == (t.floor, here) and abs(door) < 66:
                self.vx = clamp(door * 8, -FAST, FAST)                          # he holds on to the door frame, so nobody has to stop exactly there
            x = t.x + self.vx * dt
            if t.floor:
                left, right = EDGES[here]
                if not left <= x <= right:
                    over = here + (1 if x > right else -1)
                    if way and abs(self.vx) > 60 and 0 <= over <= 2:
                        self.leaps(over)
                    else:
                        x, self.vx = clamp(x, left, right), 0
            if not self.flying:
                t.x = clamp(x, 40, 668)
                t.y = feet(t.floor, t.x)
        self.camera += (clamp(31 + (t.x - 344) * 0.07, 14, 48) - self.camera) * min(1, 3.5 * dt)
        self.looks_into(dt)
        self.alive(dt)
        if self.hint:
            self.hint.x, self.hint.y = t.x, t.y - t.z - 78
        if self.chase or self.has_key:
            self.carries(dt)

    def looks_into(self, dt):
        """Whoever stops at a door that's the wrong one gets to know who's really in there."""
        t = self.thor
        at = (t.floor, self.bay(t.x))
        if self.flying or not self.after_him or at == self.was_at or abs(t.x - BAYS[at[1]]) > 70:
            self.stood = 0
            return
        self.first = self.first or at
        if at != self.after_him and not self.way():
            self.stood += dt
            if self.stood > 0.32:
                self.was_at, self.stood = at, 0
                self.occupied(at)

    def carries(self, dt):
        t = self.thor
        if self.has_key:
            self.key.x, self.key.y, self.key.z = t.x, t.y + 1, t.z + (70, 70, 48)[t.floor] + 3 * math.sin(self.time * 5)
            lamp = next((l for l in self.lamps if l.floor == t.floor and abs(l.x - t.x) < 40 and l.full < 1), None)
            for l in self.lamps:
                l.bar = l.full if 0 < l.full < 1 else None
            if lamp and not self.flying:
                lamp.full += dt / 0.9
                if lamp.full >= 1:
                    self.score += 1
                    self.lights_up(lamp)
            if self.chase and any(abs(c.x - t.x) < 30 and abs(c.y - c.z - t.y + t.z) < 40 for c in (self.coon, self.sister)):
                self.loses_key()
        elif self.lying and t.floor == self.lying[0] and abs(self.key.x - t.x) < 36 and self.time > self.since + 0.75:
            self.has_key, self.lying = True, None
            self.sound("pick")

    def demo(self):
        yield 4.6
        yield self.tap(UP)
        yield 0.6
        yield self.hold(RIGHT, 0.2)
        yield 3
