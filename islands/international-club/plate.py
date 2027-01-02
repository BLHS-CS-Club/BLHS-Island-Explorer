"""International Club, the last year. Everybody brought something, all of it goes on one paper plate, and Thor walks under it like somebody with a broom on his hand."""
import math
import random

from minigame import Actor, Game, KeyPlate, Line, Words, chance, clamp, people, pictures

DECK, HEAD, SEEN = 258, 63, 236                        # where his feet are, how high his plate is, and how far from the left he is in the picture
FAST, PUSH = 118, 480                                  # how fast he walks, and how quickly he gets there
DRAG, BACK, HELP = 2.2, 0.22, 4.0                      # how much the air holds the pile, how much of it stays behind when he starts, and how much walking under it helps
BEAT = 1.1                                             # how often the stage boat jumps
PULL, CALM = 0.4, 0.72                                 # how much every dish over five pulls the pile down, and how much less it does while he's walking
REACH, LOW = 58, 318                                   # how close to the middle of the light is close enough, and where the line goes when the pile is in its way
FREE, FAR = 5, 36                                      # so many dishes stand by themselves, and so far the top can lean out
BOWLS = ["p_pho", "b_green", "b_red", "b_yellow", "b_white", "b_blue", "b_clay", "b_copper", "b_black"]
BITES = ["p_rolls", "p_flatbread", "p_dumplings", "p_delight", "p_melon", "p_tacos"]
FOOD = {"p_flatbread": 8, "p_rolls": 10, "p_dumplings": 10, "p_delight": 9, "p_melon": 9, "p_tacos": 9, "cake_9": 28}   # how much higher the next one stands, and a bowl is 11
ORDER = "boobooboobooboob"                             # b is a bowl and o is something without one, and that way seventeen dishes just fit under the sky
# what lies in the harbor: a name, where it begins and ends, what it does to a pile of food, and how far down its picture goes under the deck
PLACES = [("dock", -60, 330, None, 0), ("steamer", 336, 556, "rolls", 28), ("skiff", 846, 986, "tips", 20), ("skiff_two", 1040, 1180, "tips", 20), ("houseboat", 1198, 1437, None, 26),
          ("stage_boat", 1450, 1660, "jumps", 32), ("raft", 1892, 2292, "rocks", 0), ("pier", 2578, 3162, None, 0), ("float", 3214, 3324, "tips", 54), ("float", 3376, 3486, "tips", 54), ("pier", 3538, 5700, None, 0)]
SAILS = {"steamer": (240, 40, 46), "stage_boat": (216, 34, 64), "raft": (280, 34, 70)}  # these take him across: how far, how fast, and how far he has to be on board
# who has something for him: a picture, where he has to stand, how far from there and how high they are, and how many dishes they have
GIVERS = [("girl-headscarf", 250, 36, 0, 1), ("boy-red-hair", 376, 28, 0, 1), ("girl-curls", 444, 28, 0, 1), ("boy-teal-shirt", 512, 26, 0, 1), ("girl-braids", 910, 40, 0, 1),
          ("girl-black-headscarf", 1104, 40, 0, 1), ("boy-sweater", 1248, 20, 44, 1), ("girl-goggles", 1300, 20, 44, 1), ("boy-green-hoodie", 1352, 20, 44, 1), ("boy-gray-jersey", 1498, 26, 0, 1),
          ("girl-rain-jacket", 1612, 26, 0, 1), ("grandmother", 2062, 40, 108, 3), ("boy-backpack", 2776, 34, 0, 1), ("girl-blond-curls", 3036, 34, 0, 1), ("boy-black-hoodie", 3916, 34, 0, 1)]
GUESTS = people("cook-knit-hat chef-woman chef-white-hat sister baker")
PEOPLE = people(" ".join(g[0] for g in GIVERS))
DANCERS = people("girl-blue-rain-jacket boy-knit-hat boy-teal-hat")
BOY = people("boy-letterman")[0]
TABLE, TOWER, LAST = 4926, 5078, 4626                  # where the plate goes, where the tower stands, and how far the picture goes
STRINGS = [1406, 3756]                                 # where lanterns hang on a rope, one dish too low
GUSTS = [(2856, 1, 88), (3616, -1, 96)]                # where the wind gets to him, which way it blows and how hard
OUT = 4026                                             # and where it puts out the lanterns
pictures("warm_light.png", 240, 240, ["warm_light"], whole=True)      # its soft edge has to stay
pictures("fireworks.png", 96, 96, [c + "-" + str(n) for c in ("gold", "pink", "teal") for n in range(1, 9)], whole=True)


class Thing:
    """Something in the harbor that knows where it is. It only gets built while it's close to the picture."""

    def __init__(self, left, right, make=None):
        self.left, self.right, self.make, self.actor = left, right, make, None

    def near(self, left, right):
        if self.left < right and self.right > left:
            if not self.actor and self.make:
                self.actor = self.make()
        elif self.actor:
            self.actor.remove()
            self.actor = None


class Giver(Thing):
    """Somebody who brought something, and the light he has to stop in to get it."""

    def __init__(self, who, spot, far, high, food):
        Thing.__init__(self, spot + far - 30, spot + far + 30, self.comes)
        self.who, self.spot, self.x, self.high, self.food, self.ready, self.mark, self.dish = who, spot, spot + far, high, food, 0.0, None, None
        self.kinds, self.missed = [], False

    def comes(self):
        roof = self.high > 90                          # she looks out of the hatch in the roof of the bus, so the bus is in front of her
        who = Actor(self.who, self.x, DECK - (16 if roof else 12), z=self.high, shadow=self.high == 0, face="south", **({"layer": "floor"} if roof else {}))
        if roof:
            who.attach(Actor("hatch", shadow=False, angle=-66), 27, -30, behind=True)
        self.shows(who)
        return who

    def shows(self, who):
        """They hold up what they brought, so he sees it from far away."""
        if self.food and who:
            self.dish = Actor(self.kinds[self.food - 1], 0, 0, shadow=False)
            who.attach(self.dish, *((-24, -24) if "headscarf" in self.who else (0, -66)))

    def near(self, left, right):
        if self.dish and self.actor and not (self.left < right and self.right > left):
            self.dish.remove()
            self.dish = None
        Thing.near(self, left, right)

    def say(self, text, seconds):
        if self.actor:
            self.actor.say(text, seconds)


class Rope(Thing):
    """Lanterns on a rope between two posts, and they hang exactly one dish too low."""

    def __init__(self, x, deep):
        Thing.__init__(self, x - 60, x + 60)
        self.x, self.deep, self.low, self.hit, self.lanterns, self.rest = x, deep, 150, False, [], []

    def near(self, left, right):
        close = self.left < right and self.right > left
        if close and not self.lanterns:
            self.rest = [Actor("tall_post", self.x + d, DECK - 15, z=-self.deep, shadow=False, layer="floor") for d in (-40, 40)] + [Line([], "#6b4a3c", 2, layer="floor")]
            self.lanterns = [Actor("lantern-orange", self.x - 24 + 12 * n, DECK + 4, z=self.low, shadow=False, scale=0.7) for n in range(5)]
        elif self.lanterns and not close:
            for it in self.lanterns + self.rest:
                it.remove()
            self.lanterns, self.rest = [], []

    def hangs(self, swing):
        top = DECK - 15 + self.deep - 206
        points = [(self.x - 40, top)]
        for n, lamp in enumerate(self.lanterns):
            lamp.z = self.low - 6 * (1 - ((n - 2) / 2) ** 2)
            lamp.angle = swing
            points.append((lamp.x, lamp.y - lamp.z - 20))
        self.rest[2].points = points + [(self.x + 40, top)]


class Plate(Game):
    title = "One Paper Plate"
    how = "Every dish on your plate counts, but only if it gets to the big table. Walk under the pile to keep it up, and take as many as you dare."
    controls = [("left right", "walk"), ("space", "hop"), ("down", "duck"), ("mouse", "he walks to it, click to hop, far down to duck")]
    arrows_by = "mouse"
    backs = [("harbor_evening", -42, 0.012), ("harbor_night", -42, 0.012)]
    goals = (5, 10, 15)
    school = "Students from our school have danced a Mongolian dance at the district's Cultural Celebration."
    bounds = (0, 200, 5700, 300)
    moves = []
    sounds_like = "school"

    def start(self):
        self.fade("harbor_night", 0, 0)
        self.x, self.v, self.push, self.z, self.vz, self.low, self.front = 110.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0
        self.lean, self.slip, self.gust, self.shiver = 0.0, 0.0, 0.0, 0.0
        self.pile, self.coming = [], []
        self.boats = [self.boat(*p) for p in PLACES]
        self.wood = [Thing(x - 73, x + 73, lambda x=x, n=n: Actor("pier", x, DECK + 57, shadow=False, layer="floor", flip=n % 2 == 1)) for n, x in enumerate(list(range(13, 330, 146)) + list(range(2651, 3162, 146)) + list(range(3611, 5700, 146)))]
        self.wood += [Thing(1892, 2292, lambda: Actor("raft", self.boats[6].middle, DECK + 54, shadow=False, layer="floor")), Thing(1906, 2278, lambda: Actor("spring_bus", self.boats[6].middle, DECK - 14, shadow=False, layer="floor"))]
        self.thor = Actor("thor", self.x, DECK, face="east")
        self.plate = Actor("paper_plate", self.x, DECK + 1, z=HEAD, shadow=False)
        self.givers = [Giver(PEOPLE[n], x, far, high, many) for n, (who, x, far, high, many) in enumerate(GIVERS)]
        self.serves()
        self.by, self.way, self.point_at, self.far_off, self.duck, self.hops = "keys", 0, None, False, False, -9.0
        self.edge, self.flies, self.sails_on, self.sailed = 0.0, 0.0, [], {}
        self.lost, self.most, self.over_now, self.gull, self.nights = 0, 0, False, None, 0.0
        self.part, self.hopped, self.jumps_at, self.line, self.down, self.plate_at = "dock", -9.0, -9.0, [], False, None
        self.lamps = [Thing(x - 20, x + 20, lambda x=x: Actor("lantern-orange", x, DECK - 6, z=91, shines=0, shadow=False, joint="top")) for x in list(range(2600, 3156, 156)) + list(range(3572, TABLE - 60, 156))]
        self.wood = [Thing(t.left - 12, t.right, lambda x=t.left + 9: Actor("lamp_stand", x, DECK - 16, shadow=False)) for t in self.lamps] + self.wood
        self.wind, self.air, self.lit, self.risky, self.near_end, self.still, self.out, self.turn = 0, 0, 0, 0.0, None, 0.0, False, 0
        self.ropes = [Rope(x, 34 if n == 0 else 0) for n, x in enumerate(STRINGS)]
        self.string, self.been, self.blown = self.ropes[0], [], False
        self.dancers = [Thing(1510 + 32 * n, 1540 + 32 * n, lambda who=who, n=n: Actor(who, 1524 + 32 * n, DECK - 12, face="south")) for n, who in enumerate(DANCERS)]
        self.camera, self.top = 0, HEAD
        self.glow, self.flame, self.cake = Actor(None, self.x, DECK - 90, shines=0), Actor(None, self.x, 40, shines=0), None
        self.warm = Actor("warm_light", self.x, 40, layer="floor", alpha=0, shadow=False, joint="middle")
        self.close = [[Thing(0, 0, lambda flip=flip: Actor("blossoms", 0, 62, layer="air", shadow=False, flip=flip)), x] for x, flip in ((690, False), (1560, True), (2350, False))]
        self.built = -9
        self.here_sign = Words("", 0, 283, size=2, plate=True, layer="air", alpha=0)
        self.tip, self.tip_word = KeyPlate(None, "", self.thor, 60, 34), ""
        self.on_top, self.top_since, self.top_free, self.back_to, self.back_till, self.waits_since, self.saves = None, -9.0, 0.0, None, 0.0, 0.0, False
        self.easier = 1 - 0.18 * self.lost_rounds      # after a lost round the pile falls slower and the wind is softer
        self.rows_along()
        self.builds()
        self.run(self.life())

    def serves(self):
        """Who brings what. Every bowl and everything else comes once before anything comes twice, and the last one is the cake."""
        bowls, bites, order = ["p_pho"] + self.mixes(BOWLS[1:])[:5], self.mixes(BITES) + self.mixes(BITES), list(ORDER)
        bowls = self.mixes(bowls)
        for g in self.givers[:-1]:
            g.kinds = [(bowls if order.pop(0) == "b" else bites).pop(0) for n in range(g.food)]
            g.kinds.reverse()
        self.givers[-1].kinds = ["cake_9"]

    def mixes(self, things):
        things, out = list(things), []
        while things:
            out.append(things.pop(random.randint(0, len(things) - 1)))
        return out

    def rows_along(self):
        """The boy with the letterman jacket rows along in front of everybody. Whatever falls on his side is his dinner."""
        self.back_of, self.rower, self.front_of = [Actor(p, 74, DECK + 46 + n / 2, z=z, shadow=False) for n, (p, z) in enumerate((("skiff_two_back", 0), (BOY, 4), ("skiff_two_front", 0)))]
        self.rower.face, self.full = "east", 0.0

    def rows(self):
        x, up = self.camera + 74 + 9 * math.sin(self.time * 1.1), 1.8 * math.sin(self.time * 2.1)
        for it, z, dx in ((self.back_of, 0, 0), (self.rower, 5, -8), (self.front_of, 0, 0)):
            it.x, it.z = x + dx, z + up

    def boat(self, name, left, right, does, foot):
        """Every boat is two pictures, so he can duck behind its front edge."""
        middle, floats = (left + right) / 2, name not in ("dock", "pier", "raft")
        b = Thing(left - 20, right + 20, (lambda: Actor(name + "_front", middle, DECK + foot, shadow=False)) if floats else None)
        b.behind = Thing(left - 20, right + 20, lambda: Actor(name + "_back", middle, DECK + foot, shadow=False, layer="floor")) if floats else None
        b.name, b.left, b.right, b.does, b.middle, b.tilt, b.up, b.floats = name, left, right, does, middle, 0.0, 0.0, floats
        return b

    def builds(self):
        """Only what's close to the picture is there. What's behind him goes away again."""
        for it, x in self.close:                       # branches close to us, so they go by faster than everything else
            if it.actor:
                it.actor.x = x - 0.4 * self.camera
        if self.time < self.built + 0.12:              # looking at all of it in every picture is too much for a small laptop
            return
        self.built = self.time
        left, right = self.camera - 60, self.camera + 700
        for t in self.wood + self.lamps + self.dancers + self.givers + self.boats + self.ropes:
            t.near(left, right)
        for b in self.boats:
            if b.behind:
                b.behind.near(left, right)
        for it, x in self.close:
            it.left, it.right = x - 0.4 * self.camera - 100, x - 0.4 * self.camera + 100
            it.near(self.camera - 20, self.camera + 660)
        if self.camera > LAST - 470 and not self.near_end:
            self.near_end = self.table()

    def life(self):
        """What the harbor does by itself: gulls, sparks on the water, and smoke out of the pots."""
        for n in range(200):
            yield random.uniform(0.5, 1.1)
            if n % 3 == 0 and self.nights < 0.6:
                gull = Actor("gull-flap", self.camera - 30, random.randint(36, 96), layer="air", shadow=False, scale=0.6)
                self.run(self.flaps(gull, self.camera + 760, random.uniform(5, 8)))
            petal = Actor("blossom" if n % 2 else "petal", self.camera + random.randint(60, 700), -8, layer="air", shadow=False, scale=0.8)
            petal.glide(petal.x - random.randint(60, 220), random.randint(200, 290), random.uniform(3, 5))
            self.after(5, petal.remove)
            if self.pile and self.pile[-1].picture in ("p_pho", "p_dumplings", "p_tacos"):
                self.burst("smoke", (self.top_x(), DECK - self.top), 2)

    def flaps(self, gull, to, seconds):
        since, x, y = self.time, gull.x, gull.y
        while self.time < since + seconds:
            k = (self.time - since) / seconds
            gull.x, gull.y = x + (to - x) * k, y + 12 * math.sin(k * 9)
            gull.picture = "gull" if math.sin(k * 9) > 0.4 else "gull-flap" if int(self.time * 7) % 2 else "gull"
            yield
        gull.remove()

    # ---- the story

    def play(self):
        self.fade("harbor_night", 0, 0)
        yield self.until(lambda: len(self.pile) == 6, 120)
        yield self.until(lambda: self.tip_word not in ("Duck", "Hop"), 6)
        if len(self.pile) > FREE:
            self.tells("Walk to where the pile leans!", "From now on it doesn't stand by itself.", 4)

    def tells(self, text, sub=None, seconds=3):
        """On top for a moment. When the pile is up there already, it's all the way at the bottom."""
        self.on_top, self.top_free = None, self.time + seconds
        self.call(text, sub, seconds, None if self.top - self.z < 176 else LOW)

    # ---- what he reads: the line on top, the sign under the light and the key beside him

    def next_one(self):
        """Who has something for him and is the closest, a bit behind him or in front of him."""
        ahead = [g for g in self.givers if g.food and g.actor and -REACH < g.spot - self.x < 340]
        return min(ahead, key=lambda g: g.spot) if ahead else None

    def guides(self, dt):
        n, g, b = len(self.pile), self.next_one(), self.here(self.x)
        sails = b and b.name in self.sails_on
        for it in self.givers:                         # he walked past somebody, so he hears it once as long as he doesn't have much
            if it.food and it.actor and not it.missed and self.x > it.spot + REACH + 8:
                it.missed = True
                if n < 9 and b and b.left <= it.spot <= b.right:
                    self.back_to, self.back_till = it, self.time + 2.8
        if self.back_to and (self.time > self.back_till or not self.back_to.food or not b or not b.left <= self.back_to.spot <= b.right):
            self.back_to = None
        if self.back_to and not self.coming:
            g = self.back_to
        at = g and abs(g.spot - self.x) < REACH
        stays = at and (self.coming or abs(self.v) < 30)
        self.waits_since = self.waits_since + dt if abs(self.v) < 12 and not self.coming else 0.0
        self.saves = n > FREE and abs(self.lean) > (6 if self.saves else 11)
        rope, line = self.string, "Walk right to the big table"
        key, word, now = None, "", True
        if self.waits_since > (0.1 if self.time < 4 and not n else 2.5) and not at and not sails:
            key, word = "right", "Walk"
        if stays:
            line = "Stay in the light until it lands"
        elif sails and (not g or g.spot > b.right):
            line = "Wait, the boat takes you across"
        elif g:
            line = "Stop in the light to get a dish"
        elif self.out:
            line = "Bring the candles to the table" if self.cake in self.pile else "Keep going, the table is close"
        if b and not sails and self.z <= 0 and not at and 0 <= b.right - self.x < 60 and not self.here(b.right + 20) and self.x < TABLE - 200:
            key, word, now, line = "space", "Hop", b.right - self.x < 36, "Hop over the water"
        if self.back_to and not self.coming:
            key, word, now, line = "left", "Go back", True, "You walked past a dish, go back"
        if self.part == "stage_boat" and n > FREE and not at:
            key, word, now, line = "space", "Hop", BEAT - self.time % BEAT < 0.5, "Hop when they hop"
        if self.saves:
            key, word, now, line = "right" if self.lean > 0 else "left", "Walk", True, "Walk to where the pile leans"
        if n > 1 and not rope.hit and -36 < rope.x - self.x < 150:
            key, word, now, line = "down", "Duck", rope.x - self.x < 84, "Hold Down under the lanterns"
        if self.gull and not self.gull.gone and self.gull.picture == "gull-standing":
            key, word, now, line = "space", "Hop", True, "Hop, the gull wants your food"
        self.here_sign.alpha = 1 if g and self.top - self.z < 176 and not self.saves and not (word == "Duck" and now) else 0
        if self.here_sign.alpha:                       # never two things at once, and not when the line is down there
            self.here_sign.text = "Stay here" if stays else "Stop here"
            self.here_sign.x = g.spot
        side = 72 if key == "right" or word == "Duck" else -72
        if word != self.tip_word:
            self.tip_word, self.tip.aside = word, (side, 57)
        elif key in ("left", "right"):
            self.tip.aside = side, 57
        self.tip.show(key, word, now)
        line = line, None if self.top - self.z < 176 else LOW
        soon = now and word in ("Duck", "Hop")           # that can't wait until another line is over
        if (soon or self.time > self.top_free) and line != self.on_top and self.time > self.top_since + 0.7:
            self.on_top, self.top_since = line, self.time
            self.call(line[0], None, None, line[1])

    def demo(self):
        yield 0.3
        yield self.hold("right", 1.1)
        yield 1.6
        yield self.hold("right", 0.7)
        yield 1.4

    def counts(self):
        n = len(self.pile)
        self.most = max(self.most, n)
        if n != self.score:                            # he sees what came and what fell
            self.float("%+d" % (n - self.score), (self.x - 44, DECK - 84), "good" if n > self.score else "bad")
        self.score = n

    def at_steamer(self):
        yield self.until(lambda: "steamer" in self.sails_on, 20)
        self.givers[0].say("Careful, the boat rolls!", 1.8)

    def at_houseboat(self):
        """Somebody saw all of that food from far away."""
        yield self.until(lambda: len(self.pile) > 2 and self.x > 1270, 14)
        g = self.gull = Actor("gull-flap", self.x + 320, DECK + 3, z=260, layer="air", shadow=False, wide=20)
        for n in range(70):
            k = n / 69
            g.x, g.z = self.top_x() + 320 * (1 - k), self.top + 120 * (1 - k)
            g.picture = "gull-flap" if n // 6 % 2 else "gull"
            yield
        g.picture = "gull-standing"
        self.sound("gull")
        since = self.time
        while self.z <= 0 and self.time < since + 7:
            side = math.sin((self.time - since) * 2.6)
            g.x, g.z, g.flip = self.top_x() + 11 * side, self.top - 2, math.cos((self.time - since) * 2.6) < 0
            self.gust = 34 * side
            yield
        self.gust = 0
        g.picture = "gull-flap"
        self.sound("wings")
        if self.time >= since + 7 and len(self.pile) > 1:
            it = self.pile.pop()
            g.attach(it, 0, 8)
            self.lost += 1
        self.counts()
        yield g.glide(g.x + 420, DECK - 200, 1.6)
        g.remove()

    def at_stage_boat(self):
        """They dance, and the whole boat jumps along. Whoever hops with them has it easier."""
        yield 0.4
        if self.dancers[2].actor:
            self.dancers[2].actor.say("Hop with us!", 2)
        while self.part == "stage_boat":
            yield max(0.02, BEAT - self.time % BEAT)
            for who in self.dancers + self.givers[9:11]:
                if who.actor:
                    who.actor.hop(16, 0.4)
            self.sound("stomp")
            self.boats[5].up += 5
            if self.z > 0 and self.time - self.hopped < 0.3 or self.time - self.jumps_at < 0.2:
                self.lean, self.slip = self.lean * 0.5, self.slip * 0.3
                self.burst("stars", (self.x, DECK - 20), 6)
            elif self.z <= 0 and len(self.pile) > FREE:
                self.slip += random.choice((-1, 1)) * 16
                self.shiver = min(1, self.shiver + 0.5)

    def at_raft(self):
        """Nobody says no to somebody's grandma."""
        lines = ["You have to try this.", "This too.", "Take one more."]
        g = self.givers[11]
        while self.part == "raft" and lines:
            many = g.food
            yield self.until(lambda: g.food < many or self.part != "raft")
            if self.part == "raft":
                g.say(lines.pop(0), 1.3)

    def at_pier(self):
        """It's night, everybody comes along with a lantern, and the wind gets up. The lanterns ahead always swing first."""
        self.run(self.come_along())
        for n, (x, way, much) in enumerate(GUSTS):
            yield self.until(lambda x=x: self.x > x)
            if not n:
                self.tells("Here comes the wind!", "Walk to where the pile leans." if len(self.pile) > FREE else None, 2)
            yield from self.blows(way, much)
        yield self.until(lambda: self.x > OUT)
        yield from self.lights_out()
        yield self.until(lambda: self.x > OUT + 340)
        yield from self.blows(1, 62)

    def blows(self, way, much, seconds=0.6):
        """First everything ahead of him swings, then it gets to him."""
        self.wind = way
        self.sound("sail")
        yield 0.9
        self.sound("leaves")
        for n in range(12):
            petal = Actor("petal", self.camera + (-20 if way > 0 else 660), random.randint(60, 250), layer="air", shadow=False)
            petal.glide(self.camera + (700 if way > 0 else -60), random.randint(60, 270), random.uniform(0.7, 1.3))
            self.after(1.4, petal.remove)
        self.gust, self.air = much * way * self.easier, 38 * way
        yield seconds
        self.gust = self.air = 0
        yield 0.4
        self.wind = 0

    def lights_out(self):
        """The wind puts out one lantern after the other, and it comes closer. After that there are only the candles on the cake."""
        self.wind = -1
        self.sound("sail")
        self.tells("The wind puts out the lanterns!", None, 2.4)
        self.blown = True
        ahead = [t.actor for t in self.lamps if t.actor]
        ahead.sort(key=lambda lamp: -lamp.x)
        for lamp in ahead + [g.lamp for g in self.line]:
            self.goes_out(lamp)
            yield 0.13
        self.out = True
        self.darkness = 0.84
        self.sound("leaves")
        self.gust, self.air = -98 * self.easier, -38
        yield 0.6
        self.gust = self.air = self.wind = 0
        if self.line:
            self.line[0].say("Follow the cake!" if self.cake in self.pile else "I still have a light.", 2.4)

    def goes_out(self, lamp):
        lamp.shines, lamp.tint = 0, "#4a3f52"
        self.burst("smoke", lamp, 3)
        self.sound("tap")

    def goes_on(self, lamp, far):
        lamp.shines, lamp.tint = far, None
        self.burst("sparks", lamp, 4)

    def come_along(self):
        for n, who in enumerate([g.who for g in self.givers[:11] if not g.food][-6:]):
            g = Actor(who, self.camera - 60 - 34 * n, DECK - 10 + n % 3 * 2, face="east")
            g.lamp = Actor("lantern-orange", shines=46)
            g.attach(g.lamp, 14, -26)
            self.line.append(g)
        yield 0

    # ---- what he does

    def press(self, key):
        if key in ("space", "up"):
            self.hops = self.time

    def click(self, x, y, thing):
        self.hops = self.time

    def steers(self):
        if self.arrows[0] or self.arrows[1]:
            self.by = "keys"
        elif self.mouse and self.mouse_moved:
            self.by, self.point_at, self.far_off = "mouse", (self.mouse[0], self.mouse[1], self.camera), abs(self.mouse[0] - self.x) > 130
        if self.by == "keys":
            self.way, self.duck = self.arrows[0], self.held("down")
        elif self.point_at:                            # he walks to where the mouse points and stops there. When it's far away from him it pulls him along, also when it rests
            x, y, was = self.point_at
            self.way, self.duck = clamp((x + (self.camera - was if self.far_off else 0) - self.x) / 26, -1, 1), y > 284

    def here(self, x):
        """The boat he stands on, or None when there's only water."""
        for b in self.boats:
            if b.left <= x <= b.right:
                return b

    def update(self, dt):
        self.rows()
        self.shows(dt)
        if self.over_now:
            self.stacks(dt)
            return
        self.steers()
        self.builds()
        self.sails(dt)
        self.rocks(dt)
        self.walks(dt)
        self.leans(dt)
        self.stacks(dt)
        self.gives()
        self.guides(dt)
        self.camera += (clamp(self.x + 40 * self.way - SEEN, 0, LAST) - self.camera) * min(1, dt * 3)
        b = self.here(self.x)
        if b and b.name != self.part:
            self.part = b.name
            if hasattr(self, "at_" + b.name) and b.name not in self.been:
                self.been.append(b.name)
                self.run(getattr(self, "at_" + b.name)())
        self.hangs()
        if self.x > TABLE - 96 or self.time > 185:
            self.over_now = True
            self.tip.show()
            self.here_sign.alpha = 0
            self.run(self.sets_down() if self.pile and self.time <= 185 else self.too_late())

    def sails(self, dt):
        """The ferry and the raft really take him across, and everybody on board comes along."""
        b = self.here(self.x)
        if b and b.name in SAILS and b.name not in self.sailed and self.x > b.left + SAILS[b.name][2]:
            self.sailed[b.name] = 0.0
            self.sails_on.append(b.name)
            self.sound("bell")
        for b in self.boats:
            if b.name not in self.sails_on:
                continue
            far, fast, _ = SAILS[b.name]
            gone = self.sailed[b.name]
            step = min(fast * min(1, 0.15 + gone / 30, 0.15 + (far - gone) / 30) * dt, far - gone)
            self.sailed[b.name] = gone + step
            on = [b, b.behind] if b.behind else [b] + self.wood[-2:]
            on += [g for g in self.givers if b.left <= g.spot <= b.right]
            for t in on + (self.dancers if b.name == "stage_boat" else []):
                t.left, t.right = t.left + step, t.right + step
                if t.actor:
                    t.actor.x += step
            b.middle += step
            for g in on[2 if b.behind else 3:]:
                g.spot, g.x = g.spot + step, g.x + step
                if g.mark:
                    g.mark.x += step
            self.x += step
            if chance(0.2):
                self.burst("drops", (b.right - 4, DECK + 36), 2)
            if far - gone - step < 0.5:
                self.sails_on.remove(b.name)
                self.sound("knock")
                self.shake(2)
                self.slip += 14

    def shows(self, dt):
        """The sun goes down while he walks, and every lamp he comes to goes on."""
        k = clamp((self.x - 1600) / 1100, 0, 1)
        if k > self.nights + 0.04 or k == 1 != self.nights:
            self.nights = k
            self.darkness = 0.46 * k
            self.fade("harbor_night", k, 0.6)
        n, far = self.nights, 0.55 if self.out else 1
        self.glow.x, self.glow.y, self.glow.shines = self.plate.x, DECK - (self.top + HEAD) / 2, 104 * n * far
        self.plate.shines = 96 * n * far               # the boy in the boat holds up his light, so everybody can see the pile
        burns = n > 0 and self.cake in self.pile
        if burns:                                      # the candles flicker when the pile leans
            wild = 1 if abs(self.lean) > 22 else 0.3
            self.flame.x, self.flame.y = self.cake.x, self.cake.y - self.cake.z - 26
            self.flame.shines = (128 if self.out else 56) - 34 * (wild == 1) + 9 * wild * math.sin(self.time * 23)
            self.warm.x, self.warm.y, self.warm.scale = self.flame.x, self.flame.y, self.flame.shines / 110
            self.warm.alpha += ((0.9 if self.out else 0.4) - self.warm.alpha) * min(1, dt * 3)
        elif self.flame.shines:
            self.flame.shines = self.warm.alpha = 0
        for n, t in enumerate(self.lamps):
            lamp = t.actor
            if not lamp:
                continue
            if not lamp.shines and self.nights > 0.2 and lamp.x < self.x + 260 and not self.blown:
                lamp.shines = 78
                if n >= self.lit:
                    self.lit = n + 1
                    self.sound("tap")
            lamp.angle += (16 * self.wind + (3 + 9 * abs(self.wind)) * math.sin(self.time * (2 + 5 * abs(self.wind)) + n) - lamp.angle) * min(1, dt * 6)
        for n, g in enumerate(self.line):
            g.x += clamp(min(self.x, TABLE - 64) - 74 - 33 * n - g.x, -150 * dt, 150 * dt)
            if n == self.turn and not g.z and not self.here(g.x + 6):
                g.hop(20, 0.5)
            g.angle += (5 * self.wind - g.angle) * min(1, dt * 5)
        self.turn = (self.turn + 1) % 6


    def hangs(self):
        """The ropes with lanterns hang exactly one dish too low, and whoever doesn't duck leaves something there."""
        s = self.string = next((r for r in self.ropes if r.x > self.x - 70), self.ropes[-1])
        if abs(s.x - self.x) > 74:
            s.low = clamp(self.top - 13, 120, 204)
        for r in self.ropes:
            if r.lanterns:
                r.hangs(8 * math.sin(self.time * 2) + 16 * self.wind)
        for lamp in s.lanterns:
            if self.pile and not s.hit and abs(lamp.x - self.top_x()) < 9 and self.top > lamp.z + 6:
                s.hit = True
                it = self.pile.pop()
                it.layer, it.wind = "air", 0
                it.glide(lamp.x, it.y, 0.1)
                lamp.attach(it, 0, 6)
                self.lost += 1
                self.sound("knock")
                self.shiver = 1
                self.slip -= 30
                self.givers[8].say("One for the lantern!", 2)
                self.counts()

    def walks(self, dt):
        """He gets going and stops softly. Where there's water he has to hop."""
        most = (FAST - 2.6 * len(self.pile)) * (0.75 if self.duck else 1)
        self.push = clamp((self.way * most + self.air - self.v) * 12, -PUSH, PUSH)
        self.v += self.push * dt
        if self.flies and self.z > 0:                  # over the water he gets exactly as far as he has to
            self.v = self.flies
        elif self.flies:
            self.v, self.flies = clamp(self.v, -most, most), 0.0
        x = self.x + self.v * dt
        b = self.here(self.x)
        self.edge = self.edge + dt if self.z <= 0 and b and not self.here(x + (14 if self.v > 0 else -14)) and self.way else 0.0
        if self.z <= 0 and b and not self.here(x) and not self.here(x + (26 if self.v > 0 else -26)):
            x, self.v, self.push = self.x, 0.0, 0.0    # nobody walks into the water
        if self.edge > 0.3 and b.name not in self.sails_on:                            # whoever stands at the edge and still wants to go on hops over by himself
            self.hops = self.time
        sea = b and b.name in self.sails_on
        if not self.pile:                              # the first one is there to learn it, so nobody gets past her without her dish
            first = self.givers[0].spot + 40
            if x > first >= self.x:
                x, self.v = first, 0.0
        self.x = clamp(x, max(30, b.left + 8) if sea else 30, b.right - 8 if sea else TABLE)
        if sea and self.x != x:                        # the railing stops him, and then he's standing, also when he still holds the key
            self.v = self.push = 0.0
        if self.time - self.hops < 0.12 and self.z <= 0:
            self.hops, self.vz, self.hopped, self.edge = -9.0, 360, self.time, 0.0
            to = min((b.left + 14 for b in self.boats if b.left > self.x), default=0) if self.way > 0 else max([b.right - 14 for b in self.boats if b.right < self.x] or [0])
            over = b and b.name not in self.sails_on and self.way and abs(to - self.x) < 130 and abs((b.right if self.way > 0 else b.left) - self.x) < 46 and not self.here((b.right if self.way > 0 else b.left) + 20 * (1 if self.way > 0 else -1))
            self.flies = (to - self.x) / 0.43 if over and to else 0.0
            self.sound("cloth")
            for n, it in enumerate(self.pile):         # what's on top flies highest and lands last
                it.up, it.jumps = 0.0, 360 + 9 * (n + 1)
        if self.vz or self.z > 0:
            self.vz -= 1650 * dt
            self.z += self.vz * dt
            if self.z <= 0:
                self.z = self.vz = 0
                self.jumps_at = self.time
                self.shiver = min(1, self.shiver + 0.5)
                if not self.here(self.x):              # too short, so he pulls himself up onto the next one
                    self.x = min((e for b in self.boats for e in (b.left + 8, b.right - 8)), key=lambda e: abs(e - self.x))
                    self.slip += 30 * (1 if chance(0.5) else -1)
                    self.sound("splash")
        self.low += ((26 if self.duck and self.z <= 0 else 0) - self.low) * min(1, dt * 14)

    # ---- the pile

    def leans(self, dt):
        """With five dishes it comes back by itself. With more than that it falls, unless he walks to where it leans."""
        n = len(self.pile)
        pull = PULL * (n - FREE) if n > FREE else -2.5 * (FREE + 1 - n)
        if n > FREE:
            goes = min(1, abs(self.v) / 80)
            if self.lean * self.v > 0:                 # he walks under it, so it comes back up
                pull -= (HELP + 0.6 * (n - FREE)) * goes
            else:                                      # it's like a bicycle, as long as he keeps going it stays up longer
                pull *= 1 - CALM * goes
            if self.duck:                              # and with his knees bent it's even calmer
                pull *= 0.4 if pull > 0 else 1
        if pull > 0:
            pull *= self.easier
        b = self.here(self.x)
        self.slip += (pull * self.lean - BACK * self.push - DRAG * self.slip + (self.deck(b) if b and self.z <= 0 else 0) + self.gust) * dt
        self.lean = clamp(self.lean + self.slip * dt, -56, 56)
        if n <= FREE:
            self.lean = clamp(self.lean, -40, 40)
        elif abs(self.lean) > FAR:                     # it hangs out over the edge for a moment, and that's when he can still save it
            if self.risky == 0:
                self.sound("cloth")
                self.thor.say("Whoa!", 0.6)
            self.risky += dt
            self.shiver = min(1, self.shiver + dt * 5)
            if self.risky > 0.55:
                self.risky = 0.0
                self.breaks()
        elif self.risky and abs(self.lean) < 26:
            self.risky = 0.0
            self.burst("stars", (self.top_x(), DECK - self.top), 8)

    def deck(self, b):
        """How hard the boat pushes the pile."""
        if b.does == "rolls":
            return (70 if b.name in self.sails_on else 40) * math.sin(self.time * 2 * math.pi / 5)
        if b.does == "tips":
            return b.tilt * 9
        if b.does == "rocks":
            return 44 * math.sin(self.time * 2 * math.pi / 3.4)
        return 0

    def rocks(self, dt):
        """The boats go up and down, and they tip."""
        for n, b in enumerate(self.boats):
            if not b.floats or not b.actor:
                continue
            on = b.left <= self.x <= b.right and self.z <= 0
            to = {"rolls": 2.6 * math.sin(self.time * 2 * math.pi / 5), "tips": 7 * clamp((self.x - b.middle) / 70, -1, 1) if on else 0, "rocks": 1.6 * math.sin(self.time * 2 * math.pi / 3.4)}.get(b.does, 0)
            b.tilt += (to - b.tilt) * min(1, dt * (5 if b.does == "tips" else 9))
            b.up = 1.6 * math.sin(self.time * 1.7 + n) - (3 if on else 0)
            for part in (b.actor, b.behind.actor):
                if part:
                    part.angle, part.z = b.tilt, b.up

    def deck_at(self, x):
        """How far up or down the deck is at this spot."""
        b = self.here(x)
        return b.up - math.tan(math.radians(b.tilt)) * (x - b.middle) if b and b.floats else 0

    def stacks(self, dt):
        """Every dish stands on the one under it, a bit more to the side the higher it is."""
        feet = self.deck_at(self.x) if self.z <= 0 else 0
        self.thor.x, self.thor.z = self.x, self.z + feet - self.low - self.front
        self.plate.x, self.plate.z = self.plate_at if self.down else (self.x, self.thor.z + HEAD)
        self.shiver = max(0, self.shiver - dt * 1.4)
        n, high, was, lift = len(self.pile), self.plate.z + 5, self.plate.x, self.z
        tall = min(1, (n + 1) / 9)                     # two dishes can't lean out as far as twelve
        for i, it in enumerate(self.pile):
            k = (i + 1) / n
            it.x = self.plate.x + self.lean * tall * k ** 1.35 + it.o + self.shiver * 3 * math.sin(self.time * 26 - i * 0.7) * k
            if it.jumps is not None:
                it.jumps -= 1650 * dt
                it.up += it.jumps * dt
                if it.up <= lift:
                    if it.jumps < 0:
                        it.jumps = None
                        self.sound("tap")
            gap = max(0, it.up - lift) if it.jumps is not None else 0
            it.y, it.z = DECK + 2 + i * 0.1, high + gap
            it.angle = clamp((it.x - was) * 4, -14, 14)
            was, high = it.x, it.z + it.h
        self.top = high

    def top_x(self):
        return self.pile[-1].x if self.pile else self.x

    def breaks(self):
        """Half of what's over five comes down, and always from the top."""
        n = len(self.pile)
        stay = FREE + (n - FREE) // 2
        gone, self.pile = self.pile[stay:], self.pile[:stay]
        way = 1 if self.lean > 0 else -1
        for k, it in enumerate(gone):
            self.after(0.04 * k, self.drops, it, way)
        self.lost += len(gone)
        self.lean, self.slip = self.lean * 0.35, 0.0
        self.shake(4)
        self.sound("plate")
        self.bad(self.thor)
        self.counts()

    def drops(self, it, way):
        """On his left the boy in the boat catches it, on his right it's gone."""
        it.layer = "air"
        it.turn(way * random.randint(180, 400), 0.7)
        if way < 0:
            it.toss(self.rower.x + random.randint(-14, 30), DECK + 44, 0.75, 40, z=52)
            self.after(0.75, self.catches, it)
        else:
            it.toss(it.x + random.randint(36, 120), DECK + 34, 0.7, 26)
            self.after(0.7, self.splashes, it)

    def catches(self, it):
        self.rower.hop(8)
        self.sound("pick")
        self.burst("dust", it, 4)
        it.remove()
        if self.time > self.full:
            self.full = self.time + 4
            self.rower.say(random.choice(["Got it!", "Mine!", "Thanks!"]), 1.4)

    def splashes(self, it):
        self.burst("drops", it, 7)
        self.sound("plop")
        it.remove()

    # ---- the people

    def gives(self):
        """Whoever stops in the light gets something. Whoever walks on doesn't."""
        near = None
        self.still = self.still + 1 / 60 if abs(self.v) < 0.7 * (FAST - 2.6 * len(self.pile)) and self.z <= 0 else 0
        for g in self.givers:
            if g.actor and g.food and abs(g.spot - self.x) < 260:
                if not g.mark:
                    g.mark = Actor("stand_here", g.spot, DECK + 62, z=59, layer="floor", shadow=False, alpha=0)
                g.mark.alpha += (0.86 + 0.14 * math.sin(self.time * 5) - g.mark.alpha) * 0.2
                g.mark.shines = 44 * self.nights
                if abs(g.spot - self.x) < REACH and self.time > g.ready and self.still > 0.05:
                    near = g
            elif g.mark:
                g.mark.alpha = max(0, g.mark.alpha - 0.05)
                if g.mark.alpha <= 0 or not g.actor:
                    g.mark.remove()
                    g.mark = None
            if g.actor:
                g.actor.z = g.high + self.deck_at(g.x)
        if near and not self.coming:
            near.ready = self.time + 1.5
            self.run(self.hands(near))

    def hands(self, g):
        """They hold it over the pile and let go."""
        g.food -= 1
        kind = g.kinds[g.food]
        if g.dish:
            g.dish.remove()
            g.dish = None
        it = Actor(kind, g.x, DECK + 6, z=g.high + 60, layer="air", shadow=False, o=0.0, h=FOOD.get(kind, 11), up=0.0, jumps=None)
        self.coming.append(it)
        g.actor.hop(10)
        self.sound("pick")
        yield it.toss(g.spot, DECK + 6, 0.36, 26, z=self.top + 30)
        fall, far = 0.0, 99
        while it.z > self.top and it.z > 40:
            fall += 900 / 60
            it.z -= fall / 60
            it.x += clamp(g.spot + clamp(self.top_x() - g.spot, -62, 62) - it.x, -4, 4)
            yield
        self.coming.remove(it)
        far = it.x - self.top_x()
        if abs(far) > 34:                              # he walked away from under it, so it goes back
            it.toss(g.x, DECK - 12, 0.4, 20, z=g.high + 50)
            self.after(0.4, it.remove)
            g.food += 1
            g.ready = self.time + 0.6
            self.after(0.4, g.shows, g.actor)
            return
        it.layer = None
        it.o = clamp(far, -10, 10) * 0.4
        self.pile.append(it)
        if kind == "cake_9":
            self.cake = it
        self.lean += far * 0.2
        self.slip += far * 0.5
        self.shiver = min(1, self.shiver + 0.4)
        self.sound("tap")
        self.burst("sparks" if abs(far) < 8 else "dust", (it.x, it.y - it.z), 5)
        g.ready = self.time + 0.3
        g.shows(g.actor)
        self.counts()

    # ---- the end

    def table(self):
        """The end of the pier: the big table, everybody who's already there, and behind them the tower of bowls."""
        tower = Actor("tower", TOWER, DECK + 28, shadow=False, layer="floor")
        table = Actor("feast", TABLE + 160, DECK - 1, z=-11, shadow=False)
        self.guests = [Actor(who, TABLE - 40 + x, DECK - 14, z=22, shadow=False, face="west") for who, x in zip(GUESTS, (110, 172, 240, 306, 368))]
        self.floors = [Actor(None, TOWER, DECK - 40 - 58 * n, shines=0) for n in range(4)]
        self.candles = [Actor(None, TABLE - 40 + x, DECK - 84, shines=0) for x in (78, 141, 206, 273, 337)]
        return tower, table

    def too_late(self):
        """Nobody waits forever, and an empty plate doesn't feed anybody."""
        self.call()
        self.v = self.push = self.gust = self.way = 0
        self.sound("bell")
        yield 0.8
        self.finish("They ate without you!" if self.pile else "Your plate's empty!", "Stop in the light in front of somebody, and they give you what they brought.", stars=0)

    def sets_down(self):
        """Left, right, left, and it stands. Then the light climbs up the tower next to it, one dish at a time."""
        self.call()
        n, x = len(self.pile), self.x
        self.v = self.push = self.gust = self.wind = self.air = 0
        for k in range(50):
            self.x = x + (TABLE - 64 - x) * k / 49
            self.lean *= 0.94
            self.camera += (LAST - self.camera) * 0.08
            yield
        self.down = True
        self.slow(1.4, on=self.plate)
        for k in range(60):
            t = k / 59
            self.plate_at = self.x + (TABLE - self.x) * t, HEAD + (45 - HEAD) * t + 22 * math.sin(math.pi * t)
            self.lean = 24 * math.sin(t * 9) * (1 - t)
            yield
        self.lean = 0
        self.sound("crate")
        self.shiver = 0.6
        yield 0.5
        self.run(self.comes_round())
        dark = [(lamp, 50) for lamp in self.candles] + [(g.lamp, 46) for g in self.line] + [(t.actor, 78) for t in self.lamps if t.actor]
        for k, it in enumerate(list(self.pile)):       # one after the other, from the plate to the top, and every one of them lights something
            self.call("You made it to the big table!", "%d dishes" % (k + 1) if k else "1 dish", None, LOW)
            self.score = k + 1
            it.up, it.jumps = 0.0, 130
            self.burst("stars", (it.x, DECK - it.z), 3)
            up = int((it.z - 20) / 58)
            if 0 <= up < 4 and not self.floors[up].shines:
                self.floors[up].shines = 74
                self.sound("switch")
            while dark and len(dark) > len(self.candles + self.line + self.lamps) * (1 - (k + 1) / n):
                self.goes_on(*dark.pop(0))
            self.darkness = 0.84 - 0.44 * (k + 1) / n if self.out else 0.4
            yield 0.16
        for lamp in dark:
            self.goes_on(*lamp)
        self.out = False
        yield 0.4
        boy = self.rower                               # the boy from the boat climbs up, because he still has his one dumpling
        boy.layer, self.rower = None, Actor(BOY, 0, 0, alpha=0, shadow=False)
        dumpling = Actor("dumplings", 0, 0, shadow=False, scale=0.7)
        boy.attach(dumpling, 0, -66)
        boy.y, boy.z = DECK + 2, 0
        self.sound("crate")
        boy.hop(30, 0.4)
        yield boy.glide(TABLE - 30, DECK + 2, 1.3)
        self.guests[0].say("No, no, no.", 1.2)
        boy.drop(dumpling)
        dumpling.layer = "air"
        boy.jump(60, 0.7)
        yield dumpling.toss(TABLE, DECK + 5, 0.7, 40, z=self.top)
        self.sound("tap")
        self.shiver, self.lean = 0.9, 6
        yield 0.8
        self.lean = 0
        self.call()
        for lamp in self.floors:
            lamp.shines = lamp.shines or (74 if n >= 15 else 0)
        for k in range(8 if n >= 10 else 4):           # and up in the sky it goes off
            self.run(self.goes_off(random.choice(("gold", "pink", "teal")), self.camera + random.randint(40, 600), random.randint(74, 150)))
            for g in self.line + self.guests:
                if chance(0.4):
                    g.hop(14)
            yield 0.24
        self.sound("win")
        self.cheer()
        yield 0.8
        self.finish("Everybody got some of everything!", "%d dishes on one paper plate, and you dropped %d." % (n, self.lost))

    def comes_round(self):
        """He walks round to our side of the table, because he wants to see it too."""
        x = self.x
        for k in range(56):
            t = k / 55
            self.x, self.front = x + (TABLE + 46 - x) * t, 11 * min(1, t * 3)
            yield
        self.thor.face = "west"

    def goes_off(self, color, x, y):
        self.sound("far_firework")
        burst, light = Actor(color + "-1", x, y, layer="floor", shadow=False), Actor(None, x, y - 48, shines=90)
        for n in range(2, 9):
            yield 0.09
            burst.picture = "%s-%d" % (color, n)
        burst.remove()
        light.remove()

    def note_line(self):
        return "x %5.0f lean %5.1f slip %5.1f pile %2d lost %2d z %3.0f all %d" % (self.x, self.lean, self.slip, len(self.pile), self.lost, self.z, len(self._all))
