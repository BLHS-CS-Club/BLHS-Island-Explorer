"""The first year. A vampire who has never seen himself finds a mirror, and Thor is in it."""
import math
import random

from minigame import Actor, Game, KeyPlate, chance, clamp, people, pictures, shuffled

LEAD = "boy-black-hoodie"                              # the main actor. he's the count tonight
CLASS = people("boy-sweater boy-hoodie girl-braids boy-red-hair girl-headscarf boy-letterman girl-rain-jacket boy-backpack girl-curls boy-knit-hat "
               "boy-teal-sweater boy-gray-jersey girl-goggles girl-red-braids boy-green-hoodie girl-black-headscarf boy-blond-letterman "
               "girl-blue-rain-jacket boy-teal-shirt girl-blond-curls boy-teal-hat")
people(LEAD)
pictures("eyes.png", 106, 44, "eyes_mid eyes_left eyes_right eyes_up eyes_down eyes_cross eyes_half eyes_shut", whole=True)

GLASS = (147, 25, 346, 186)                            # the inside of the golden frame
INSIDE, OUTSIDE = 206, 288                             # where their feet are, in the mirror and in front of it
WEST, EAST = 196, 444
FLAMES = [(28, 137), (50, 126), (72, 137), (558, 137), (580, 126), (602, 137)]      # the tops of the six candles
HIGH, LOW = 104, 232                                   # where the pointer has to be so he jumps or ducks
HEADS = {"up": (0, -56), "side": (-15, -56), "shout": (0, -58), "balance": (-2, -70), "tuck": (4, -34)}      # where the hat sits when he's silly
STEP = {"jump": "up", "duck": "down", "cape": "space", "blow": "space"}
DOES = {"jump": "Jump", "duck": "Duck", "cape": "Cape", "blow": "Blow"}
# how fast they dance and how slow it gets, how far apart they still look like one, and how many seconds he doesn't notice.
# the second row is for whoever lost a round, and the third one for whoever lost two
EASIER = ((132, 112, 30, 1.6), (114, 98, 38, 2.1), (100, 88, 46, 2.7))
# the same for somebody who plays with the mouse
MOUSED = {"Press your key when it lights up!": "Do it when the sign lights up!", "Meow back!": "Click to meow back!", "Duck!": "Duck! Point far down",
          "He can't see you! Press every key": "He can't see you! Click and wave", "Your eyes shine. Press the arrows!": "Your eyes shine. Move the mouse!",
          "Be her reflection. Hold down and walk": "Be her reflection. Point at the cat", "Walk him to the cake and press down!": "Go to the cake, then point down!",
          "Walk him to each thing. Press its key!": "Go to each thing and do its sign!"}
FAR = {"jump": "Point further up", "duck": "Point further down", "cape": "Click"}
KINDS = {"cake": "duck", "lamp": "jump", "tower": "cape", "cat": "cape"}
SAYS = ((("I didn't know I had ears like that.", "And look at my no"), ("Whiskers. They suit me.", "I could stand here all ni")),
        (("Is that a tail? Very nice.", "Not many people ha"), ("I look so tall in this.", "It has to be the ha")),
        (("My teeth are so white.", "I brush them every ni"),))


class Doll:
    """A person with a cape and a hat. Both of them are made the same way, so whatever he does, the other one can do too."""

    def __init__(self, who, cape, hat, x, y, front, layer=None):
        self.who, self.cloth, self.x, self.y, self.front = who, cape, x, y, front
        self.z = self.fall = self.up = 0
        self.low = self.open = False
        self.lean = self.puff = self.snap = self.sink = self.tip = 0       # tip is his hat, just before he ducks
        self.goal, self.speed = x, 200
        self.silly, self.until = None, 0
        look = {"layer": layer, "shadow": False}
        self.body = Actor(who, x, y, face="south" if front else "north", layer=layer)
        self.cape = Actor(cape + "_closed_back", x, y, **look)
        self.hat = Actor(hat, x, y, **look)
        self.top = None                                # what he carries over his head
        self.shape = self.was = None
        self.dress()

    def dress(self):
        """The right cape, and the hat where the head is. When he ducks there's only a head on a heap."""
        shape = "wide" if self.silly else "heap" if self.low else "wide" if self.open else "flare" if self.z > 3 else "closed"
        now = shape, self.front, self.silly
        self.shape = shape
        if now == self.was:
            return
        self.was, self.snap = now, 1
        side = "front" if self.front else "back"
        heap = shape == "heap"
        self.up = 11 if heap else 0
        self.cape.picture = "%s_%s_%s" % (self.cloth, shape, side)
        self.body.picture = "%s_head_%s" % (self.cloth, side) if heap else self.who
        self.body.face = "south" if self.front else "north"
        self.cape.alpha = 0 if self.silly == "tuck" else 1
        x, y = HEADS.get(self.silly, (0, -56))
        self.wear(self.cape, 0, self.up)
        self.wear(self.hat, x, -31 if heap else y)
        if self.top:
            self.wear(self.top, 0, (-31 if heap else y) - 24)
        # from the front an open cape hangs behind him
        if self.front and shape in ("wide", "flare"):
            self.cape.part_of = -self.body._id

    def wear(self, part, x, y):
        """attach() lets go of it first, and then his own lean and size go into it. Without this the hat hung half off his head after a minute."""
        had = part.angle, part.scale, part.flip
        self.body.attach(part, x, y)
        part.angle, part.scale, part.flip = had

    def clowns(self, what, seconds):
        self.silly, self.until, self.puff = what, seconds, 0.14
        self.dress()

    def calm(self):
        """And he looks like nothing ever happened."""
        if self.silly:
            self.silly = None
            self.body.stop()
            self.body.angle, self.body.flip = 0, False
            self.dress()

    def layers(self, layer):
        for part in (self.body, self.cape, self.hat, self.top):
            if part:
                part.layer = layer

    def jump(self):
        if self.z <= 0 and not self.low:
            self.fall, self.z, self.puff = 300, 1, 0.1
            return True

    def step(self, dt, ground=0):
        """Falls down, leans, and puts everything where it belongs. True in the moment he lands."""
        lands = False
        if self.z > 0:
            self.z += self.fall * dt
            self.fall -= 1090 * dt
            if self.z <= 0:
                self.z, self.puff, lands = 0, -0.12, True
        body, quick = self.body, min(1, dt * 15)
        self.dress()
        self.puff -= self.puff * quick
        self.snap = max(0, self.snap - dt * 6)
        body.x, body.y, body.z = self.x, self.y, self.z + self.up - self.sink
        body.scale = 1 + self.puff
        body.angle += (self.lean - body.angle) * quick
        self.cape.scale = 1 + 0.16 * math.sin(self.snap * math.pi)
        self.hat.angle += (self.tip - self.hat.angle) * quick
        return lands

    def walks(self, dt):
        """Goes to where it wants to be. That's only for the count."""
        far = self.goal - self.x
        self.x += clamp(far, -self.speed * dt, self.speed * dt)
        return abs(far) < 1


class Waltz:
    """One two three, one two three. The two of them dance to it, and speed is how many beats go by in a minute."""

    def __init__(self, game, speed):
        self.game, self.speed, self.was, self.since = game, speed, 0, game.time

    @property
    def beat(self):
        return self.was + (self.game.time - self.since) * self.speed / 60

    def goes(self, speed):
        """Faster or slower from now on."""
        self.was, self.since = self.beat, self.game.time
        self.speed = speed

    def begins(self):
        """And one."""
        self.was, self.since = 0, self.game.time


class Mirror(Game):
    title = "The Vampire's Mirror"
    how = "You're a vampire's reflection, so do what the vampire does. The key you need is always over your head. When he can't see you, go crazy!"
    controls = [("left right", "walk"), ("up", "jump"), ("down", "duck"), ("space", "open the cape"),
                ("mouse", "you walk to it, jump when it's far up, duck when it's far down, and a click opens the cape")]
    arrows_by = {"left": "mouse", "right": "mouse", "up": "[mouse] Far [up]", "down": "[mouse] Far [down]"}
    goals = (450, 1400, 2050)
    scene = "hall"
    sounds_like = "hall"
    school = "Beginning Acting is one semester, and there's nothing you have to take first."
    moves = []
    windows = [GLASS]

    def start(self):
        self.starts_at = {}
        self.lost = min(2, self.lost_rounds)
        self.tempo, self.slowest, self.reach, self.patience = EASIER[self.lost]
        low = GLASS[1] + GLASS[3] + 12                 # the lowest rows of the room are under the edge of the frame
        self.sky = Actor("moonsky", 317, -9, z=-9 - low + 78, layer="behind", shadow=False)
        self.clouds = [Actor("night_cloud", 240 + 110 * i, -8 + i, z=-128 + 26 * i, layer="behind", shadow=False, flip=i == 1, alpha=0.85) for i in range(3)]
        self.room = Actor("moonroom", 320, 0, z=-low, layer="behind", shadow=False)
        self.gold = Actor("gold", 320, 1, z=1 - low, layer="behind", shadow=False, alpha=0)
        self.flames = [Actor("flame", x, 120, z=120 - y, shadow=False, swings=5) for x, y in FLAMES]
        self.fire = [Actor("flame", 430 + 7 * i, 2, z=-198 - 2 * (i % 2), layer="behind", shadow=False) for i in range(4)]
        self.moth = Actor("butterfly", 90, 121, shadow=False, tint="#b8a890", scale=0.6)
        self.thor = Doll("thor", "thorc", "shade", 320, INSIDE, True, "behind")
        self.count = Doll(LEAD, "count", "feather_hat", 320, OUTSIDE, False)
        self.mouth = Actor(None, 320, OUTSIDE + 4)     # where his bubble hangs when he talks to the class
        self.heads = [Actor(name, 20 + 50 * i, 346 + 5 * (i % 2), face="north", shadow=False, tint="#4a4066") for i, name in enumerate(shuffled(CLASS)[:13])]
        self.mode = "first"                            # first waltz free nose cat cake dark hug lead end
        self.soon = None                               # (what, where, at what time) as soon as he can know it. without a time it waits for him
        self.ones = self.cracks = self.apart = self.pair = self.alike = 0
        self.broken, self.due, self.starts = [], [], {}
        self.on_time = self.moved = self.pot = self.next_laugh = 0
        self.kinds, self.quick, self.high, self.lowered = [], False, False, False
        self.told = None
        self.pressed = []
        self.tail = Actor("tail", 320, INSIDE + 18, layer="behind", shadow=False, alpha=0, swings=9)
        self.waltz = Waltz(self, self.tempo)
        self.helps, self.by_itself = KeyPlate(), False

    # ---- the story

    def play(self):
        """Fool him until the sun comes up, and the end is the other way round."""
        yield from self.first_look()
        yield from self.phrase(4 if self.lost < 2 else 3, 3)
        yield from self.brags(0)
        yield from self.phrase(4)
        yield from self.brags(1, feint=True)
        yield from self.cat_walks()
        yield from self.birthday()
        yield from self.doubts()
        yield from self.hugs()
        yield from self.leads()
        yield from self.sunrise()

    def first_look(self):
        """He goes left, and he waits until the mirror does it too. It can't go wrong."""
        count, thor = self.count, self.thor
        self.point(thor.body)
        self.job("Do what he does, at the same time")
        yield 1
        for what, x in (("go", 250), ("go", 380), ("jump", 0), ("duck", 0), ("cape", 0)):
            self.shows(what, x)
            yield 0.35
            self.begins(what, x)
            self.point()                               # he knows who he is by now, and his first key hangs in the same place
            self.soon = what, x, None
            tries = self.starts.get(what, 0)
            end = self.time + 9

            def there():
                count.until = max(count.until, self.time + 0.2)
                return self.time > end or (abs(thor.x - count.goal) < 20 if what == "go" else self.starts.get(what, 0) > tries)
            yield self.until(there)
            self.soon = None
            count.until = self.time + 0.35
            if self.time < end:
                self.good((thor.x, 150), 5)
                self.laughs_at(2)
            yield 0.55 if what != "go" else 0.25
        count.body.say("I'll go slow today. My knees hurt." if self.lost else "At last. I'm beautiful.", 1.8)
        self.mode = "waltz"
        self.waltz.begins()
        yield 0.9

    def phrase(self, many, times=2):
        """He does it twice. The first time you read him, and the second time you know it. With times=3 he does it once more for whoever got it wrong."""
        self.mode = "waltz"
        steps, x, poses = [], self.count.x, shuffled(["jump", "duck", "cape"])
        for i in range(many):
            if i % 2 == 0:
                x = random.choice([p for p in (220, 270, 320, 370, 420) if 50 <= abs(p - x) <= 110])
                steps.append(("go", x))
            else:
                steps.append((poses[i // 2 % 3], 0))
        if many > 4:
            steps[3], steps[4] = (poses[1], 0), (poses[2], 0)
        self.job("Press your key when it lights up!")
        for again in range(times):
            if again == 2 and self.got * 2 > len(steps):
                break
            if again:
                self.job("The same again. Do it with him!" if again == 1 else "One more time. You've almost got it!", 2.4)
            self.got = 0
            for what, x in steps:
                yield from self.does(what, x, 50 / self.tempo)
                if self.cracks >= 3:
                    yield from self.nose()
            yield self.until(lambda: not self.due, 1)
        self.soon = None
        yield 0.7

    def does(self, what, x, lead, lies=None):
        """One move. His key hangs there first, then the count shows what it's going to be, and he does it on the one."""
        yield self.until(lambda: not self.due)         # the last one comes first
        if self.till_one() < min(0.55, 105 / self.waltz.speed):          # and nobody can do it in less than that
            n = self.ones
            yield self.until(lambda: self.ones > n)
        n = self.ones
        self.moves_shown += 1
        self.soon, self.lit = (what, x, self.time + self.till_one()), False
        self.due.append([what, x, None, self.time])
        yield self.until(lambda: self.ones > n or self.till_one() <= lead)
        self.shows(what, lies if lies is not None else x)
        self.lights_up()
        yield self.until(lambda: self.ones > n)
        self.begins(what, x)
        yield 0.22

    def till_one(self):
        return (3 - self.waltz.beat % 3) * 60 / self.waltz.speed

    def lights_up(self):
        """Now is the time for his key."""
        self.lit = True

    def shows(self, what, x):
        """What gives him away: he leans, he sinks, his hat tips or his elbows come up."""
        count = self.count
        if what == "go":
            count.lean = 7 if x > count.x else -7
            self.sound("hull")
        elif what == "jump":
            count.puff = -0.16
            self.sound("knees")
        elif what == "duck":
            count.puff, count.tip = 0.1, 16
            self.sound("hat")
        else:
            count.puff = 0.12
            self.sound("cloth")

    def begins(self, what, x):
        count = self.count
        count.lean = count.tip = 0
        if what == "go":
            count.goal = x
        elif what == "jump":
            count.jump()
        else:
            count.low, count.open = what == "duck", what == "cape"
            count.until = self.time + max(0.55, 66 / self.waltz.speed)
            self.sound("sail" if what == "cape" else "cloth")
        for one in self.due:                           # now it's sure when he has to be there
            one[2] = self.time + (abs(x - count.x) / count.speed if what == "go" else 0)
            self.soon = what, x, self.time

    # ---- he turns round and tells the class about himself, and you can do what you want

    def brags(self, n, feint=False):
        count, thor = self.count, self.thor
        first, cut = random.choice(SAYS[n])
        self.apart, self.due = 0, []
        self.turns(True)
        self.free = True
        self.mode, self.pot, self.kinds = "free", 0, []
        self.job("He can't see you! Press every key")
        count.speed = 62
        count.goal = clamp(count.x + random.choice((-1, 1)) * random.randint(60, 90), WEST + 14, EAST - 14)
        self.mouth.say(first, None)
        yield 2.1
        if feint:
            # he almost looks
            self.mouth.hush()
            count.lean = 8
            yield 0.4
            count.lean = 0
        self.mouth.say(cut, None)
        yield 1.7
        count.goal = count.x
        self.mouth.say(cut + "-", None)
        count.lean = -8
        self.free = False
        self.sound("hull")
        self.job("He's turning round! Stand where he is")
        thor.until = min(thor.until, self.time + 0.25)
        yield 1.4 + 0.3 * self.lost
        count.lean, count.speed = 0, 200
        self.mouth.hush()
        self.turns(False)
        self.mode = "waltz"
        self.job("Press your key when it lights up!")
        yield 0.1
        if thor.silly or thor.shape != "closed" or abs(thor.x - count.x) > self.reach + 4:
            self.sees_it()
            yield 1
        elif self.pot:
            self.good((thor.x, 140), self.pot)
            self.laughs_at(6)
            count.body.say("Hm.", 0.8)
            yield 0.8
        self.pot = 0
        yield 0.2

    def turns(self, front):
        self.count.front = front
        self.count.puff = 0.08
        self.sound("cloth")

    def sees_it(self):
        self.crack()
        self.bad(self.thor.body, "He saw that")
        self.thor.calm()
        self.count.puff = 0.2
        self.count.body.say("Hm?", 1.1, big=True)

    def clowns(self, key):
        """Every key is something silly now, and whatever he hasn't done yet counts more."""
        thor = self.thor
        what = {"up": "up", "down": "tuck", "left": "side", "right": "side"}.get(key) or ("balance" if thor.silly == "shout" or "shout" in self.kinds and "balance" not in self.kinds else "shout")
        if what == "side":
            thor.body.flip = key == "left"
        else:
            thor.body.flip = False
        thor.body.stop()
        thor.clowns(what, self.time + (0.75 if what != "side" else 0.45))
        if what not in self.kinds:
            much = 8 + 2 * len(self.kinds)
            self.kinds.append(what)
            self.pot += much
            self.float("+%d" % much, (thor.x + 40, 130), "good")
            self.laughs_at(3 + len(self.kinds))
            if self.time > self.next_laugh:
                self.next_laugh = self.time + 1.6
                self.sound("laugh")
        else:
            self.laughs_at(1)
        if what == "up":
            thor.fall, thor.z = 190, max(thor.z, 1)
        thor.body.play(what, seconds=0.7 if what != "side" else 0.5, again=what == "side", stay=True)

    # ---- three cracks, and he comes very close

    def crack(self):
        self.cracks += 1
        # one wrong step is nothing, but whoever only hits all the keys breaks the whole mirror
        self.score = max(0, self.score - (5 if self.time > self.cracked + 3 else 15))
        self.cracked = self.time
        # one on the left, one on the right, and the third one right in the middle
        x, y = ((206, 112), (438, 108), (318, 104))[(self.cracks - 1) % 3]
        one = Actor("crack%d" % ((self.cracks - 1) % 3 + 1), x + random.randint(-12, 12), INSIDE + 35, z=INSIDE - 55 - y, layer="behind", shadow=False)
        one.scale = 0.3
        one.grow(1, 0.14)
        self.broken.append(one)
        self.sound("glass")
        self.shake(3)

    def glass_falls(self):
        """All of it comes down, and then there's a new one."""
        for one in self.broken:
            one.glide(one.x, one.y + 150, 0.5)
            self.burst("sparks", (one.x, 150), 8)
            self.after(0.5, one.remove)
        if self.broken:
            self.sound("glass")
        self.broken, self.cracks, self.apart = [], 0, 0

    def heals(self):
        """The last crack goes away again, because they were one for a while."""
        self.cracks -= 1
        one = self.broken.pop()
        one.grow(0.05, 0.4)
        self.after(0.4, one.remove)
        self.burst("sparks", (one.x, 110), 10)

    def nose(self):
        count, thor = self.count, self.thor
        before = self.now
        self.mode, self.due, self.soon = "nose", [], None
        count.speed = 260
        count.goal = thor.x
        self.job("Don't move!")
        for i in range(20):
            count.y = OUTSIDE - 1.6 * i
            yield
        count.lean = 9
        count.body.say("...", None)
        yield 0.35
        self.moved, self.still = False, True
        yield self.until(lambda: self.moved, 1.1)
        self.still = False
        count.lean = 0
        if self.moved:
            count.body.say("AAAH!", 1.1, big=True)
            self.sound("gasp")
            self.shake(7, 0.4)
            count.jump()
            self.laughs_at(9)
            yield 0.6
        else:
            count.body.say("It's just me.", 1.1)
            self.good((thor.x, 140), 10)
            yield 0.5
        for i in range(20):
            count.y = OUTSIDE - 32 + 1.6 * i
            yield
        self.glass_falls()
        self.mode = "waltz"
        self.job(before)
        count.speed = 200
        yield self.until(lambda: self.till_one() < 0.12)

    # ---- his cat

    def cat_walks(self):
        """She walks along the mirror, so the mirror needs a cat too."""
        count, thor = self.count, self.thor
        if self.cracks > 2:
            yield from self.nose()
        elif self.cracks:                              # the cat and the cake need a mirror you can look into
            self.glass_falls()
            yield 0.4
        self.mode, self.due, self.soon = "cat", [], None
        count.goal = 226
        cat = self.cat = Actor("cat-right", 96, OUTSIDE + 6)
        cat.hops = True
        self.stands = True
        count.body.say("That's my cat.", 1.8)
        along, first = "Be her reflection. Hold down and walk", True
        self.job(along)
        for x, meows in ((262, False), (352, True), (432, False), (330, True), (560, False)):
            way = "right" if x > cat.x else "left"
            cat.picture = "cat-" + way
            while cat and abs(cat.x - x) > 3:
                cat.x += clamp(x - cat.x, -1.6, 1.6)
                yield
            if x == 560:
                break
            cat.picture = "cat"
            yield 0.35
            if meows:
                self.asks, n = True, self.starts.get("cape", 0)
                cat.say("Meow.", 1.2)
                self.sound("meow")
                self.soon = "cape", 0, None
                self.job("Meow back!")
                yield self.until(lambda: self.starts.get("cape", 0) > n and self.tail.alpha, 2.6 if first else 1.7 + 0.3 * self.lost)
                self.job(along)
                self.asks, self.soon, first = False, None, False
                if self.starts.get("cape", 0) > n and self.tail.alpha:
                    thor.body.say("Meow.", 0.9)
                    self.sound("thor_meows")
                    self.good((thor.x, 160), 10)
                    self.burst("hearts", cat, 5)
                    self.laughs_at(5)
                    yield 0.5
        cat.remove()
        self.cat, self.stands = None, False
        self.thor.sink = self.tail.alpha = 0

    # ---- he's 400 today

    def birthday(self):
        count, thor = self.count, self.thor
        self.mode = "cake"
        count.body.say("I'm 400 today.", 1.6)
        self.job("Walk with him. Don't drop your cake!")
        self.sound("chest")
        self.cakes = []
        for doll in (count, thor):
            doll.tips = doll.spin = doll.went = 0
            doll.before = doll.x
            doll.cake = doll.top = Actor("cake", 0, 0, layer=doll.body.layer, shadow=False, scale=0.2)
            doll.was = None
            doll.dress()                               # whatever gets fixed to somebody stops growing, so it grows in balances()
        for i in range(54):                            # he steps back a little, or his cake is right in front of Thor's face
            count.y = OUTSIDE + min(14, i * 0.5)
            yield
        count.speed = 150
        for x in (380, 300, 400, 240, 320):
            if abs(x - count.x) < 30:
                continue
            self.shows("go", x)
            self.soon = "go", x, self.time + 0.35
            yield 0.35
            self.begins("go", x)
            yield self.until(lambda: abs(count.x - count.goal) < 2)
            self.soon = None
            yield 0.25
            if thor.cake and abs(thor.x - count.x) < self.reach + 8:
                self.good((thor.x, 130), 5)
        self.stands = True
        self.job("Blow out the candles with him!")
        began = self.time
        for i, word in enumerate(("Three", "Two", "One")):
            self.heads[(3, 9, 6)[i]].say(word, 0.6, big=True)
            if i == 2:                                 # his key comes with the last one, so nobody blows too early
                self.soon = "blow", 0, self.time + 0.6
            yield 0.6
        now = self.time
        count.puff = 0.2
        self.sound("whoosh")
        blew = self.starts_at.get("cape", 0)
        if began < blew < now - 0.6:
            self.bad(thor.body, "Too early")
        else:
            yield self.until(lambda: self.starts_at.get("cape", 0) > now - 0.6, 0.9)
            blew = self.starts_at.get("cape", 0)
            if blew > now - 0.6 and not self.hasty():
                self.good((thor.x, 130), 20 if abs(blew - now) < 0.3 else 10)
        self.soon = None
        yield from self.lights_out()
        self.stands = False
        count.speed = 200

    def lights_out(self):
        """It's dark, and only two green eyes shine. They look wherever he wants them to."""
        count, thor = self.count, self.thor
        self.mode = "dark"
        self.darkness = 0.97
        count.y = OUTSIDE
        for doll in (count, thor):
            if doll.cake:
                doll.cake.remove()
                doll.cake = doll.top = None
        self.eyes, self.looks, self.cross = Actor("eyes_shut", thor.x, INSIDE - 30, layer="screen", shadow=False), [], 0
        self.opens = self.time + 0.7
        self.job("Your eyes shine. Press the arrows!")
        yield 1.05
        count.speed, count.goal = 70, 236
        self.mouth.say("Who turned off my face?", 1.6)
        self.hears = "left"
        yield 1.75
        count.goal = 404
        self.hears = "right"
        self.mouth.say("Hello? Me?", 1.3)
        yield 1.35
        # he finds a match
        self.sound("burner")
        fire = Actor("flame", count.x + 12, OUTSIDE, z=52, layer="screen", shadow=False, scale=1.6)
        self.hears = "down"
        yield 0.5
        self.darkness = 0
        self.eyes.remove()
        self.eyes = None
        fire.remove()
        count.speed = 200
        count.goal = count.x
        count.body.say("There I am.", 1)
        yield 0.8

    def looks_around(self):
        """His eyes in the dark. They follow the keys or the pointer, they cross when he presses Space, and once in a while they blink."""
        a, eyes, t = self.arrows, self.eyes, self.time
        way = "left" if a[0] < 0 else "right" if a[0] > 0 else "up" if a[1] < 0 else "down" if a[1] > 0 else None
        if self.mouse_drives and self.mouse and not way:
            dx, dy = self.mouse[0] - eyes.x, self.mouse[1] - (INSIDE - 52)
            way = "mid" if abs(dx) < 40 and abs(dy) < 30 else ("left" if dx < 0 else "right") if abs(dx) > 2 * abs(dy) else "up" if dy < 0 else "down"
        if self.held("space") or self.mouse_down:
            way = "cross"
        if way and way != "mid" and way not in self.looks and t > self.opens:
            self.looks.append(way)
            self.good((eyes.x + 74, INSIDE - 62), 2 + len(self.looks), "HA")
            self.laughs_at(4)
        shut = t < self.opens or t % 1.7 < 0.1
        eyes.picture = "eyes_" + ("shut" if shut else way or self.hears)

    eyes, hears, opens = None, "mid", 0

    # ---- now he wants to know

    def doubts(self):
        """Every move comes only once, and he lies."""
        count = self.count
        self.job("He's testing you. Do what he does!")
        yield from self.nose()
        self.mode = "waltz"
        self.quick = True
        last, i, end = "", -1, self.time + 11.5
        while self.time < end:
            i += 1
            what = random.choice([w for w in ("go", "jump", "duck", "cape", "dive") if w != last])
            last, lies = what, None
            x = random.choice([p for p in (216, 268, 320, 372, 424) if 45 <= abs(p - count.x) <= (110 if self.tempo < 150 else 170)])
            if what == "go" and i > 3 and chance(0.4):
                lies = 2 * count.x - x
            if what == "dive":
                # he ducks, and pops up somewhere else
                yield from self.does("duck", 0, 36 / self.tempo)
                count.until = self.time + 0.5
                count.goal = x
                yield self.until(lambda: not self.due)
                self.soon = "go", x, None
            else:
                yield from self.does(what, x, 36 / self.tempo, lies=lies)
            if self.cracks >= 3:
                yield from self.nose()
        self.soon = None
        yield 0.5
        self.quick = False

    def hugs(self):
        """He wants to hug himself, and there's nothing in between."""
        count, thor = self.count, self.thor
        self.mode, self.due, self.stands = "hug", [], True
        self.apart = 0
        self.waltz.goes(180)
        count.body.say("I'd like to hug myself.", 1.5)
        yield 0.6
        self.job("Duck!")
        self.soon = "duck", 0, None
        yield 0.3 + 0.2 * self.lost
        count.goal = thor.x
        yield 0.35
        count.open, count.until = True, self.time + 3
        for i in range(24):
            count.y = OUTSIDE + 0.5 * i
            count.goal = count.x = thor.x
            yield
        self.sound("whoosh")
        # through the glass
        x = count.x
        for i in range(30):
            k = i / 30
            count.y = OUTSIDE + 12 - 84 * k
            count.z = 1 + 130 * k * (1 - k) + 40 * k
            count.fall = 40
            count.body.angle = 40 * k
            count.lean = 60 * k
            if i == 15:
                count.layers("behind")
                self.sound("glass")
                self.glass_falls()                     # and from here on there's nothing in the frame any more
                self.shake(6, 0.4)
                self.burst("sparks", (x, 150), 12)
                missed = not thor.low
            yield
        self.soon, self.stays = None, False
        if missed:
            count.body.say("I'm so soft.", 1.2)
            thor.puff = -0.3
        else:
            self.good((thor.x, 150), 30)
        self.sound("parts")
        self.shake(8, 0.4)
        self.laughs_at(12)
        self.sound("laugh")
        count.y, count.open, count.low, count.until = INSIDE, False, True, self.time + 1.4
        count.lean = 0
        count.x = count.goal = clamp(x + 70, WEST, EAST) if x < 330 else clamp(x - 70, WEST, EAST)
        yield 0.8
        # and he climbs out to us
        self.job("You're out! Now he has to copy you")
        thor.layers(None)
        for i in range(24):
            k = i / 24
            thor.y, thor.z = INSIDE + (OUTSIDE - INSIDE) * k, 1 + 200 * k * (1 - k)
            thor.fall = 0
            yield
        thor.y, thor.z, thor.front = OUTSIDE, 0, False
        thor.puff = -0.15
        self.sound("cloth")
        count.low, count.front = False, True
        count.body.say("Oh no. Now I'm the reflection.", 2)
        yield 1.2

    # ---- the best part: he has to do what you do

    def leads(self):
        self.mode, self.stands = "lead", False
        self.tape, self.things, self.hits, self.row = [], [], 0, 0
        self.wears = None
        self.waltz.goes(270)
        kinds = ["cake", "lamp", "tower", "bucket", "cat"]
        order = kinds + ["cake", "tower", "lamp", "bucket"] * 4
        seen, end = [], self.time + 24
        self.job("Walk him to the cake and press down!")
        while self.time < end:
            gone = 24 - (end - self.time)
            most = 1 if self.hits < 1 and gone < 7 else 2 if gone < 11 or self.lost else 3
            if len(self.things) < most and order:
                kind = order.pop(0)
                if kind == "cat" and self.wears:
                    continue
                self.brings(kind, kind not in seen)
                seen.append(kind)
            yield 0.25

    def brings(self, kind, new):
        """Somebody pushes a thing into the count's room."""
        taken = [t.goes for t in self.things] + [self.count.x]
        x = max(range(214, 430, 12), key=lambda p: min(abs(p - q) for q in taken) + random.randint(0, 30))
        side = GLASS[0] - 40 if x < 320 else GLASS[0] + GLASS[2] + 40
        picture = {"cake": "cake", "lamp": "lamp", "tower": "tower", "bucket": "bucket", "cat": "cat-asleep"}[kind]
        it = Actor(picture, x if kind == "lamp" else side, INSIDE - 1, layer="behind", shadow=False)
        it.kind, it.goes, it.new, it.ready = kind, x, new, False
        if kind == "lamp":
            it.z = 190
            it.swings = 4
        key, does = {"cake": ("down", "Duck"), "lamp": ("up", "Jump"), "tower": ("space", "Cape"), "cat": ("space", "Cape"), "bucket": (None, "")}[kind]
        it.sign = KeyPlate(key, does if new else "", x=x) if key else None
        self.things.append(it)
        self.sound("slide")

    def misses(self, it):
        """He did something else right there, so it's gone, and the next ones are worth less again."""
        self.things.remove(it)
        if it.sign:
            it.sign.remove()
        self.wrongs += 1
        minus = (10, 20, 40)[min(2, self.wrongs - 1)]      # one wrong key is nothing, but pressing all of them is
        self.score = max(0, self.score - minus)
        self.row = 0
        self.float("-%d" % minus, (it.x, 130), "bad")
        self.sound("knock")
        self.count.body.say("Close one.", 0.9)
        it.glide(it.x + (240 if it.x > 320 else -240), it.y, 0.6)
        self.after(0.6, it.remove)

    def hit(self, it):
        """It went exactly the way it had to."""
        count = self.count
        self.things.remove(it)
        if it.sign:
            it.sign.remove()
        self.hits += 1
        self.wrongs = 0
        self.hit_at = self.time
        if self.hits == 1:
            self.job("Walk him to each thing. Press its key!")
        self.row += 1
        won = min(55, 15 + 4 * self.row)
        self.score += won
        self.sound("right")
        self.burst("stars", (it.x, 130), 8)
        self.float("+%d" % won, (it.x, 120), "good")
        self.laughs_at(4 + self.hits)
        if self.time > self.next_laugh:
            self.next_laugh = self.time + 2
            self.sound("laugh")
        count.puff = -0.2
        if it.kind == "cake":
            self.sound("splash")
            self.burst("smoke", (it.x, INSIDE - 20), 10)
            cream = Actor("puff-big", 0, 0, layer="behind", shadow=False)
            count.body.attach(cream, 0, -12 if count.low else -28)
            self.after(3, cream.remove)
            count.body.say("This is normal.", 1.3)
            it.remove()
        elif it.kind == "lamp":
            self.sound("metal")
            self.shake(5)
            it.swings = 22
            count.body.say("I meant to do that.", 1.3)
            self.after(1.4, it.remove)
        elif it.kind == "tower":
            self.sound("parts")
            self.shake(7, 0.4)
            self.burst("stars", (it.x, INSIDE - 40), 12)
            it.remove()
            for i in range(4):
                bit = Actor(("bucket", "drum")[i % 2], self.count.x, INSIDE, z=40, layer="behind", shadow=False, rolls=True)
                bit.toss(clamp(self.count.x + (-1 if i % 2 else 1) * random.randint(60, 130), 170, 470), INSIDE + 10, 0.6, high=70)
                self.after(1.1, bit.remove)
        elif it.kind == "bucket":
            self.sound("metal")
            it.remove()
            self.clanks = self.time + 3
            count.body.say("Why am I doing this?", 1.3)
        else:
            it.picture = "cat"
            self.wears = count.top = it
            self.sound("meow")
            count.was = None
            count.body.say("Ow. Hello.", 1.3)

    def sunrise(self):
        """Everything is gold, and he looks terrible in the morning."""
        count, thor = self.count, self.thor
        self.mode, self.soon = "end", None
        thor.low = thor.open = count.low = count.open = False      # both of them stand up straight first, or nobody sees the bow
        for it in list(self.things):
            it.glide(it.x + (200 if it.x > 320 else -200), it.y, 0.7)
            if it.sign:
                it.sign.remove()
        self.things = []
        self.job("The sun's up. Take a bow!")
        self.stands = True
        self.waltz.goes(130)
        count.body.say("I look terrible in the morning.", 1.9)
        yield 1.9
        n = self.starts.get("duck", 0)
        count.goal = thor.x
        self.soon = "duck", 0, None
        yield self.until(lambda: self.starts.get("duck", 0) > n, 3)
        self.soon = None
        for doll in (count, thor):
            doll.low, doll.until = True, self.time + 0.9
        self.cheer([])                                 # nobody jumps, you only hear them
        self.laughs_at(13)
        self.burst("confetti", (200, 120), 20)
        self.burst("confetti", (440, 120), 20)
        yield 1.6
        times = {0: "You were never right on time", 1: "You were right on time once"}.get(self.on_time, "You were right on time %d times" % self.on_time)
        things = {0: "he didn't walk into anything", 1: "he walked into one thing"}.get(self.hits, "he walked into %d things" % self.hits)
        self.finish("He still thinks that was him!" if self.score >= self.goals[0] else "I think he noticed something!", "%s, and %s." % (times, things))

    # ---- everybody who watches

    def laughs_at(self, many=3):
        for head in shuffled(self.heads)[:many]:
            head.hop(random.randint(6, 12), 0.24)
        for i in range(min(3, 1 + many // 4)):
            head = random.choice(self.heads)
            self.float("HA", (head.x, 268), "plain")

    def job(self, text, seconds=None):
        """What he does right now. With seconds it's something that only just happened."""
        self.now = text if seconds is None else self.now
        self.busy = self.time + (seconds or 0)
        self.told = None
        if seconds:
            self.call(text)

    def line(self):
        if self.time < self.busy or self.over:
            return
        n = len([g for g in self.goals if self.score >= g])
        now = MOUSED.get(self.now, self.now) if self.mouse_drives else self.now
        text = now, self.score
        if text != self.told:
            self.told = text
            self.call(now, "%d laughs" % self.score if n > 2 else "%d of %d laughs" % (self.score, self.goals[n]))

    # ---- his hands

    free, still, stands, asks, cat = False, False, False, False, None
    wears, clanks, now, busy = None, 0, "", 0

    def began(self, what):
        """He started one of the three just now."""
        self.starts[what] = self.starts.get(what, 0) + 1
        self.starts_at[what] = self.time
        self.pressed = [t for t in self.pressed if t > self.time - 1.5] + [self.time]

    def hasty(self):
        """Whoever presses everything all the time doesn't look like a reflection."""
        return len([t for t in self.pressed if t > self.time - 1.5]) > 3

    def press(self, key):
        self.moved = True
        self.mouse_drives, self.wandered = False, 0    # he's on the keys, so a mouse that gets bumped does nothing
        if self.mode == "free":
            if key in ("up", "down", "space") or key in ("left", "right") and self.free:
                self.clowns(key)
            elif key in ("left", "right"):
                self.thor.calm()                       # he's on his way back, so that's a step and nothing silly
        elif key == "up":
            self.jumps()

    def jumps(self):
        if self.mode in ("first", "waltz", "lead", "cake") and self.thor.jump():
            self.began("jump")
            self.sound("whoosh")

    def click(self, x, y, thing):
        self.moved = True
        if self.mode == "free":
            self.clowns("space")
        elif self.mode in ("first", "waltz", "lead"):
            # a click over his head or at his feet isn't about the cape, and close to it counts when that's what he needs
            what = self.wanted()
            up, down = y < (170 if what == "jump" else 128), y > (160 if what == "duck" else 200)
            if what not in ("cape", "blow") and (up or down):
                self.meant = True
                if self.lowered if down else self.thor.z > 0:
                    self.pressed.append(self.time)     # he's in the middle of it already, so that's one click too many
                if up:
                    self.jumps()
                else:
                    self.dips = self.time + 0.6

    def wanted(self):
        """What he needs right now: jump, duck, cape or go."""
        if self.mode == "lead":
            near = [it for it in self.things if it.ready and it.kind in KINDS and abs(it.x - self.thor.x) < 60]
            return KINDS[min(near, key=lambda it: abs(it.x - self.thor.x)).kind] if near else None
        now = self.due[0] if self.due else self.soon
        return now[0] if now else None

    def update(self, dt):
        count, thor = self.count, self.thor
        self.hands(dt)
        one = int(self.waltz.beat // 3)
        if one != self.quick_one:
            self.quick_one = one
            self.ones += 1
            self.beats()
        # the count
        if count.low or count.open:
            if self.time > count.until and self.mode not in ("hug", "lead"):
                count.low = count.open = False
        if self.mode == "lead":
            self.copies(dt)
        elif self.mode != "hug":
            count.walks(dt)
        self.mouth.x = count.x + (92 if count.x < 320 else -92)
        for doll in (count, thor):
            if doll.step(dt):
                self.sound("board")
                self.burst("dust", (doll.x, doll.y), 3)
        if self.mode in ("waltz", "first"):
            self.compares(dt)
        elif self.mode == "cat":
            self.like_a_cat(dt)
        elif self.mode == "cake":
            self.balances(dt)
        elif self.mode == "end":
            self.gold.alpha = min(1, self.gold.alpha + dt * 0.5)
            if thor.low and self.time > thor.until:
                thor.low = False
        elif self.mode == "lead":
            self.gold.alpha = min(0.45, self.gold.alpha + dt * 0.02)
        self.lives_on()
        self.hints(dt)
        self.line()

    quick_one = 0

    def needs(self):
        """The key he needs right now and what it does. When he has to walk it's the arrow that goes there."""
        thor, mode, to = self.thor, self.mode, None
        now = self.due[0] if self.due else self.soon if mode != "waltz" else None
        if mode == "hug" and self.stays:
            return None                                # he's down already
        if mode == "cat" and self.cat:                 # two keys at once, so both of them are on the sign
            to = clamp(self.cat.x, WEST, EAST)
            if self.mouse_drives:
                return ("click", "Meow") if self.asks and thor.low else ("mouse", "Point at the cat")
            way = "[left]" if to < thor.x else "[right]"
            return "down", "Hold + " + ("[space] Meow" if self.asks else way + " Walk") if self.asks or abs(to - thor.x) > 20 else "Hold"
        elif now and now[0] != "go":
            return STEP[now[0]], {"cat": "Meow", "end": "Bow"}.get(mode, DOES[now[0]])
        else:
            to = self.belongs()
        if to is not None and abs(to - thor.x) > {"first": 16, "lead": 20}.get(mode, self.reach - 4):
            return "left" if to < thor.x else "right", "Walk"

    def belongs(self):
        """Where he has to stand now, or None when he can walk around."""
        mode, now = self.mode, self.due[0] if self.due else self.soon
        if mode in ("waltz", "first", "cake") and now and now[0] == "go":
            return now[1]
        if mode in ("waltz", "cake") or mode == "free" and not self.free:
            return self.count.goal
        if mode == "lead" and (self.hits < 2 or self.lost):
            return min([it.x for it in self.things if it.ready] or [None], key=lambda x: abs(x - self.thor.x) if x else 0)

    def hints(self, dt):
        """That key hangs over his head, or next to him once he's on this side of the glass. It's pale until it's time."""
        thor, need, sign = self.thor, self.needs(), self.helps
        if not need:
            sign.show()
            return
        sign.show(need[0], need[1], self.lit or not self.due)
        if thor.y > INSIDE + 40:
            sign.x, sign.y = thor.x + (-78 if need[0] == "left" or need[0] != "right" and thor.x > 400 else 78), 262
        else:
            # the start sign stands on the right while the game plays itself
            sign.x, sign.y = clamp(thor.x, 200, 320 if self.by_itself else 440), (82 if self.mode == "cake" and thor.cake else 108) - max(0, thor.z)

    def beats(self):
        """On every one you hear their shoes on the stage, and the whole class nods."""
        if self.mode in ("waltz", "lead", "cake"):
            self.sound("step_wood")
            for i, head in enumerate(self.heads):
                if (i + self.ones) % 2:
                    head.hop(3, 0.2)

    def hands(self, dt):
        thor, mode = self.thor, self.mode
        body = thor.body
        if thor.silly:
            if thor.silly == "tuck":
                body.angle += dt * 500 * (self.arrows[0] or 0.5)
            if self.time > thor.until:
                thor.calm()
        if mode == "dark" and self.eyes:
            if self.mouse_moved:
                self.mouse_drives = True
            elif self.arrows[0] or self.arrows[1]:
                self.mouse_drives = False
            self.looks_around()
        if mode in ("nose", "hug", "dark", "end") and mode != "hug":
            if self.arrows[0]:
                self.moved = True
            if mode != "end":
                return
        mouse = self.mouse if self.mouse_drives else None
        if self.mouse_moved and self.mouse:
            was, self.was_at = self.was_at or self.mouse, self.mouse
            self.wandered += abs(self.mouse[0] - was[0]) + abs(self.mouse[1] - was[1])
            if self.wandered > 24:
                self.mouse_drives = True
        elif self.arrows[0] or self.arrows[1]:
            self.mouse_drives = False
        x = thor.x
        if mode not in ("hug", "end"):
            body.x = x
            body.steer(230, (WEST - 10, thor.y, EAST + 10, thor.y))
            thor.x = body.x
            # he stops where he has to be, so nobody runs past it who lets go too late. after that the arrow goes on as always
            to, way = self.belongs(), self.arrows[0]
            if way != self.halted or to is None or abs(x - to) > 3:
                self.halted = 0
            if way and to is not None and (self.halted or (x - to) * way < 0 <= (thor.x - to) * way):
                self.halted, thor.x = way, to
            # close is good enough. the last few steps he slides there by himself, like a real reflection
            far = self.count.x - thor.x if mode != "lead" else min([it.x - thor.x for it in self.things if it.ready] or [99], key=abs)
            if mode in ("waltz", "first", "cake", "lead") or mode == "free" and not self.free:
                if thor.x != x:
                    self.steps_at = self.time          # but only when he walked there himself
                if thor.x == x and not mouse and abs(far) < 44 and self.time < self.steps_at + 1:
                    thor.x += clamp(far, -110 * dt, 110 * dt)
                elif mouse and abs(x + far - mouse[0]) < 44:          # and pointing next to him is close enough too
                    thor.x = x + clamp(far, -230 * dt, 230 * dt)
        going = thor.x - x
        thor.lean = clamp(going * 2, -7, 7)
        if mode == "free":
            if mouse and not thor.silly:
                if mouse[1] < HIGH and "up" not in self.kinds:
                    self.clowns("up")
                elif mouse[1] > LOW and "tuck" not in self.kinds:
                    self.clowns("down")
            return
        spot = self.rests(mouse)
        low = self.held("down") or spot == "down" or self.time < self.dips
        if mode == "hug":                              # one press is enough, he stays down until it's over
            low = self.stays = low or self.stays
        if spot == "up":
            if not self.high:
                self.jumps()
            self.high = True
        else:
            self.high = False
        self.meant = self.meant and self.mouse_down
        wide = (self.held("space") or self.mouse_down and not self.meant) and (not low or mode == "cat")    # down there it's a meow
        if low and not self.lowered:
            self.began("duck")
            self.sound("cloth")
        self.lowered = low
        if wide and not self.wide:
            self.began("cape")
            if mode != "cat":
                self.sound("sail")
        self.wide = wide
        if mode == "end":
            return
        thor.low = low
        thor.open = wide and mode != "cat"

    def rests(self, mouse):
        """Where the pointer is, far up or far down. Most people leave it there after a jump or a duck, so he gets up by himself and does it again when the sign says so."""
        spot = "up" if mouse and mouse[1] < HIGH else "down" if mouse and mouse[1] > LOW else None
        if spot != self.spot:
            self.spot, self.spot_at = spot, self.time
        if self.mode not in ("first", "waltz"):
            return spot
        need = self.needs()
        key = need[0] if need and (self.lit or self.mode == "first") else None
        if key != self.asked:
            self.asked, self.asked_at = key, self.time
        if spot and spot == key and self.spot_at < self.asked_at < self.time - 0.4 and self.thor.z <= 0:
            self.spot_at = self.time
            self.lowered = self.high = False
        if spot == "down" and self.time > self.spot_at + 0.9 and not self.count.low:
            return None
        return spot

    spot = asked = None
    spot_at = asked_at = -9
    mouse_drives = wide = stays = meant = False
    dips = -9
    was_at, wandered, wrongs, got, steps_at, lit, halted = None, 0, 0, 0, -9, False, 0

    def lives_on(self):
        """What moves by itself: the flames, a moth, the clouds, and the room, which is really behind the glass."""
        t = self.time
        self.room.x = self.gold.x = 320 + (320 - self.thor.x) * 0.06
        self.sky.x = self.room.x - 3
        for i, c in enumerate(self.clouds):
            c.x = 210 + (t * (7 + 3 * i) + 90 * i) % 220
        for i, f in enumerate(self.flames):
            f.scale = 1 + 0.16 * math.sin(t * 11 + 2 * i) + 0.1 * math.sin(t * 17 + i)
        for i, f in enumerate(self.fire):
            f.x = self.room.x + 113 + 6 * i + 2 * math.sin(t * 5 + 2 * i)
            f.scale = 1.25 + 0.4 * math.sin(t * 9 + 1.7 * i)
        m = self.moth
        m.picture = "butterfly" if int(t * 9) % 2 else "butterfly-shut"
        m.x, m.z = 72 + 26 * math.sin(t * 1.7) + 9 * math.sin(t * 4.1), -4 + 17 * math.sin(t * 2.3)

    # ---- are they one

    def compares(self, dt):
        count, thor = self.count, self.thor
        if thor.shape == count.shape:
            self.alike = self.time
        same = abs(thor.x - count.x) <= self.reach and self.time - self.alike < 0.3
        if self.mode == "first":
            return
        for one in list(self.due):
            what, x, when, since = one
            # that's a bit less than half of the time until the next one. a hand on a mouse has a way to go first, but not when it only clicks all over
            calm = len([t for t in self.pressed if t > self.time - 1.5]) < 2
            late = (100 if self.mouse_drives and calm else 82) / self.waltz.speed
            if when is None:                           # the dance gets faster and slower, so when it's time does too
                self.soon = what, x, self.time + self.till_one()
            if what == "go":
                if when and self.time >= when - 0.15:
                    there = abs(thor.x - x) <= self.reach
                    if there or self.time > when + late:
                        self.did(one)
                        self.judge(there and self.time < when + 0.14, there, "late" if there else "Too late")
            elif self.starts_at.get(what, -9) >= since:
                # a little early or late counts too, only not as much
                off = self.time - when if when else self.till_one()
                self.did(one)
                self.judge(off <= 0.14, True, "late" if when else "early")
            elif when and self.time > when + late:
                self.did(one)
                self.judge(False, False, FAR[what] if self.mouse_drives and what in FAR else "Wrong key" if self.pressed and self.pressed[-1] > since else "Too late")
        want = self.tempo * (1.32 if self.quick else 1)
        if same:
            self.pair += dt
            self.apart = max(0, self.apart - dt * 0.8)
            self.whole += dt
            if self.whole > 7 and self.broken:         # as long as they're one it heals
                self.whole = 0
                self.heals()
            if self.pair > 0.5:
                self.pair -= 0.5
                self.score += 1
        elif not self.due:                             # as long as he can still make it nothing happens
            self.apart += dt
            self.whole = max(0, self.whole - 2 * dt)
            want *= 0.9
            if self.apart > self.patience:
                self.apart = 0
                self.crack()
        self.waltz.goes(self.waltz.speed + (want - self.waltz.speed) * min(1, dt * 4))

    def did(self, one):
        """That one is over, so its key goes away."""
        self.due.remove(one)
        self.soon = None

    def judge(self, exact, close, says=""):
        """Right on time is the best, close is all right, and the better he gets the faster they dance."""
        if close and self.hasty():
            exact, close, says = False, False, "One key at a time"
        beside = self.thor.x + (52 if self.thor.x < 400 else -52), 140       # over his head is where the next key hangs
        if exact:
            self.on_time += 1
            self.tempo = min(182, self.tempo + 8)
            self.good(beside, 10)
        elif close:
            row = self.streak                          # it doesn't end his row, but only what's right on time makes it longer
            self.good(beside, 5, "+%d %s" % (5 * self.times, says))
            self.streak = row
        else:
            self.tempo = max(self.slowest, self.tempo - 10)
            self.bad(None)
            self.float(says, beside, "bad")
        self.got += close

    def like_a_cat(self, dt):
        """Only his tail looks over the edge."""
        thor, cat = self.thor, self.cat
        thor.sink += ((78 if thor.low else 0) - thor.sink) * min(1, dt * 14)
        self.tail.x, self.tail.alpha = thor.x, 1 if thor.sink > 60 else 0
        if not cat:
            thor.sink = 0
            self.tail.alpha = 0
            return
        if self.tail.alpha and abs(thor.x - cat.x) < 34:
            self.pair += dt
            if self.pair > 0.25:
                self.pair = 0
                self.score += 1

    def balances(self, dt):
        """The cakes lean away from where they go."""
        for doll in (self.count, self.thor):
            if not doll.cake:
                continue
            speed = doll.went + ((doll.x - doll.before) / max(dt, 0.001) - doll.went) * min(1, dt * 14)
            doll.before = doll.x
            turn = speed - doll.went
            doll.went = speed
            doll.spin += -turn * 0.66
            doll.spin += (-38 * doll.tips - 3.2 * doll.spin) * dt
            doll.tips += doll.spin * dt
            doll.cake.angle = doll.tips
            doll.cake.scale += (1 - doll.cake.scale) * min(1, dt * 11)
            if abs(doll.tips) > 52 + 8 * self.lost and doll is self.thor:
                self.falls()
                return

    def falls(self):
        """His cake is on the floor, so the count looks at his own and throws it down too."""
        count, thor = self.count, self.thor
        self.bad(thor.body, "Your cake!")
        for doll in (thor, count):
            cake, doll.cake, doll.top = doll.cake, None, None
            doll.body.drop(cake)
            cake.toss(doll.x + (60 if cake.angle > 0 else -60), doll.y, 0.5 if doll is thor else 0.9, high=30 if doll is thor else 70)
            self.after(0.95, cake.remove)
        self.sound("splash")
        self.laughs_at(9)
        if self.now.endswith("cake!"):
            self.job("Walk with him")
        count.body.say("Okay. No cake.", 1.4)

    def copies(self, dt):
        """The count does what Thor did a moment ago, whatever stands there."""
        count, thor = self.count, self.thor
        self.tape.append((thor.x, thor.z, thor.low, thor.open))
        if len(self.tape) > 15:
            x, count.z, count.low, count.open = self.tape.pop(0)
            if count.z > 0:
                count.fall = 0
            if self.clanks > self.time and int(abs(x - count.x)) and int(self.time * 5) != self.clank:
                self.clank = int(self.time * 5)
                self.sound("metal")
                count.puff = 0.06
            count.x = count.goal = x
        pose = "duck" if count.low else "jump" if count.z > 14 else "cape" if count.open else None
        fresh, self.posed = pose and pose != self.posed, pose
        for it in list(self.things):
            if it.kind == "lamp":
                it.z += clamp(118 - it.z, -3, 3)
                it.ready = it.z < 124
            else:
                it.x += clamp(it.goes - it.x, -4, 4)
                it.ready = abs(it.x - it.goes) < 2
            if it.sign:
                it.sign.x, it.sign.y, it.sign.alpha = it.x, INSIDE - 104, 1 if it.ready else 0
            if it.ready and abs(count.x - it.x) < (24 + 6 * self.lost if self.hits else 36):       # the first one is easy
                does = {"cake": count.low, "lamp": count.z > 14, "tower": count.open and not count.low, "bucket": count.z <= 0, "cat": count.open and not count.low}[it.kind]
                if does and not self.hasty():
                    self.hit(it)
                elif fresh:
                    self.misses(it)
        if fresh and not [it for it in self.things if abs(count.x - it.x) < 38] and self.time > self.hit_at + 0.1:
            self.row = 0                               # nothing stands there, so nobody laughs
            if count.body.bubble is None:
                count.body.say("What was that for?", 0.9)

    clank, posed, cracked, hit_at, row, moves_shown, whole = 0, None, -9, -9, 0, 0, 0

    # ---- the game that plays itself with the start sign over it

    def demo(self):
        """He does what the key over his head says, and goes crazy when he can."""
        self.by_itself = True
        while not self.free and self.time < 30:
            need = self.needs()
            if need and (self.lit or not self.due):
                yield 0.2
                yield self.hold(need[0], abs((self.belongs() or 0) - self.thor.x) / 230 if need[1] == "Walk" else 0.45)
            yield 0.1
        for key in ("up", "space", "down"):
            yield 0.3
            yield self.tap(key)
            yield 0.4
        yield 2
