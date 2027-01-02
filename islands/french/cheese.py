"""French I. The biggest cheese of the night market got loose, and a friend shouts in French what to do about it."""
import math
import random

from minigame import Actor, Game, KeyPlate, Words, clamp, people, pictures, shuffled

TOP, STEEP = 222, 8                             # where the street comes in on the left, and how far it goes until it's one pixel lower
BIG = 88                                        # from the middle of the cheese to its rind
HERE, AHEAD = 300, 520                          # where he is on the screen in the beginning, and where she rides
WALL = -26                                      # where the houses stand, seen from where he runs
SAUTE, BAISSE, STOP, COURS, ATTRAPE, MONTE = "Saute !", "Baisse-toi !", "Arrête-toi !", "Cours !", "Attrape !", "Monte !"
KEYS = {SAUTE: "up", BAISSE: "down", STOP: "left", COURS: "right", MONTE: "up"}
MEANS = {SAUTE: "Jump", BAISSE: "Duck", STOP: "Stop", COURS: "Run", MONTE: "Jump on"}
ARMS = {SAUTE: "ride_up", BAISSE: "ride_low", STOP: "ride_stop", ATTRAPE: "ride_open", MONTE: "ride_up"}
COUNT = "Un ! Deux ! Trois ! Quatre ! Cinq ! Six ! Sept ! Huit ! Neuf ! Dix !".split(" ! ")
pictures("trike.png", 96, 112, "ride ride_up ride_low ride_stop ride_open", whole=True)
pictures("crates.png", 64, 64, "tomatoes oranges bananas loaves cheeses fish eggs apples carrots lemons pineapples flowers berries grapes corn potatoes")
pictures("window_people.png", 40, 32, " ".join("window_%d" % n for n in range(8)), whole=True)
GUESTS = people("boy-letterman girl-braids boy-red-hair grandmother girl-blond-curls boy-sweater girl-headscarf boy-knit-hat")
LOOK = ["window_%d" % n for n in range(8)]
SIGNS = ["boot", "sign_key", "sign_fish", "sign_scissors"]
ASIDE = "#8f9cba"                               # what only stands along the street is darker than what's about to get him
FULL = ["tomatoes", "oranges", "loaves", "cheeses", "eggs", "apples", "carrots", "lemons", "grapes", "potatoes"]


def loaves(n):
    return "1 loaf" if n == 1 else "%d loaves" % n


class Scare:
    """Something that's about to get him: what she shouts, what it is, and in how many seconds it's there."""

    def __init__(self, word, kind, when):
        self.word, self.kind, self.when = word, kind, when
        self.did, self.thing, self.done = None, None, False


class Cheese(Game):
    title = "The Runaway Cheese"
    how = "You run from a giant cheese. Your friend shouts in French what to do, and at first her arms show you what it means. Every word you get right is a loaf of bread, a hit costs one, and 28 loaves is good."
    controls = [("arrows", "run, jump and duck"), ("mouse", "click over him to jump, under him to duck")]
    arrows_by = "click"
    goals = (13, 28, 40)
    backs = [("night_market", -22, 0), ("moon_roofs", -42, 0.08, True), ("roofs", -42, 0.08, True)]
    bounds = (0, 250, 90000, 290)
    darkness = 0.3
    sounds_like = "rain"
    moves = ["leaves"]
    sign = "left"
    school = "French I is for every grade, and you don't need anything before it."

    def start(self):
        self.camera, self.sx, self.cx, self.up, self.fast = 1000, HERE, 74, 0, 0
        self.faces, self.street, self.curb, self.stuck, self.basket = [], [], [], [], []        # what stands in the street, what can fall over, what's on the cheese, his breads
        self.known, self.said, self.shown = [], {}, {}
        self.built, self.houses, self.stairs = 900, [], None
        self.scare = self.spot = self.around = self.bar = None
        self.up_there = []                                  # what he has already done once on top of the cheese
        self.help, self.since, self.hurt = {}, 0, False
        self.began = self.riding = self.standing = self.go_on = self.caught = self.flat = self.with_mouse = self.behind_card = False
        self.low = self.lunge = self.air = self.lean = self.hang = self.bump = self.safe = 0
        self.geese, self.down = [], None
        self.dealt = []                                     # who and what was there last, so nobody looks out of two houses at once
        self.lead, self.away, self.oops, self.splashes, self.due, self.first = 2.2, 0, 0, 0, None, None
        self.starred = self.slipped = False                 # has he had his first star yet, and did he ever slip on top of the cheese
        self.paving = [Actor("street_1", layer="floor"), Actor("street_2", layer="floor")]
        self.wheel = Actor("cheese", 0, 0, joint="middle", shadow=False, angle=20)
        self.shade = Actor("cheese_shade", 0, 0, joint="middle", shadow=False)
        self.thor = Actor("thor", 0, 0, shines=54)
        self.girl = Actor("ride", 0, 0, shines=84)
        self.shouted = Words("", 0, 0, size=3, color="#ffe08a", plate=True, layer="air", alpha=0)
        self.told = Words("", 0, 0, size=2, plate=True, layer="air", alpha=0)
        self.told_until = 0
        self.tip = KeyPlate(None, "", self.thor)
        self.rain = [Actor("rain", 0, 0, layer="air", alpha=0.55, shadow=False) for _ in range(2)]
        self.build()
        self.place()

    # ---- the street

    def ground(self, x):
        """How far down the screen the street is, at a place in the street."""
        return TOP + round(x / STEEP) - round(self.camera / STEEP) + round(self.up)

    def stand(self, picture, x, low=0, **settings):
        """Something that stands in the street. low is how far in front of him it is."""
        it = Actor(picture, x, 0, low=low, **settings)
        self.street.append(it)
        return it

    def build(self):
        """New houses come in on the right, and what's far behind the cheese gets taken away."""
        while self.built < self.camera + 700:
            if not self.houses:
                self.houses = shuffled(["house_1", "house_2", "house_3", "house_4", "house_5"])
            x, house = self.built, self.houses.pop()
            self.built += 122
            if self.riding or self.flat:
                self.stand("lamp_post", x + 60, WALL + 4, layer="floor", shadow=False)
                self.stand(None, x + 38, WALL, z=119, shines=80)
                continue
            self.stand(house, x + 58, WALL + 10, layer="floor", shadow=False)
            self.stand(None, x + 74, WALL, z=36, shines=60)
            if random.random() < 0.6:
                it = self.stand(random.choice(FULL), x + 30, -13, can=(SAUTE, BAISSE), what="stack", tint=ASIDE)
                it.top = self.stand(random.choice(FULL), x + 32, -12.5, z=27, tint=ASIDE)
            else:
                self.stand("cellar", x + 34, WALL + 9, layer="floor", shadow=False)
                it = self.stand("wine_barrel", x + 34, WALL + 12, can=(SAUTE, BAISSE), what="barrel", tint=ASIDE)
            it.fresh = True
            self.curb.append(it)
            sign = len(self.houses) % 2
            if sign:
                self.stand("lamp_post", x + 24, WALL + 17, z=0, layer="floor", shadow=False)
                self.stand(None, x + 2, WALL, z=119, shines=96)
                self.stand("warm_spot", x + 2, WALL + 24, layer=None, joint="middle", shadow=False)
                self.curb.append(self.stand(self.deals(SIGNS, 2), x + 48, WALL + 14, z=36, can=(BAISSE,), what="sign", fresh=True, tint=ASIDE, shadow=False))
            if not sign:                                        # the iron bar of a sign hangs right in front of the window
                self.faces.append(self.stand(self.deals(LOOK, 6), x + 57, WALL + 11, z=109, layer="floor", shadow=False, scared=False))
            for old in [t for t in self.street if t.x < self.camera - 72]:
                self.street.remove(old)
                old.remove()
            self.curb = [t for t in self.curb if not t.gone and t.fresh]
            self.faces = [t for t in self.faces if not t.gone]

    def deals(self, things, apart):
        """One of them, like a card, and not one of the last few again."""
        last = [t for t in self.dealt if t in things][-apart:]
        one = random.choice([t for t in things if t not in last])
        self.dealt.append(one)
        return one

    # ---- the way down

    def play(self):
        self.call("Run away from the cheese!")
        yield from self.gets_loose()
        self.call("Do what she shouts!")
        for word in (SAUTE, BAISSE):
            yield from self.shout(word)
            yield 0.4
        while self.clock > 80:
            yield from self.shout(random.choice((SAUTE, BAISSE)))
        self.call("Do what she shouts!", "Pumpkins!", 4)
        while self.clock > 66:
            yield from self.shout(random.choice((SAUTE, BAISSE)), "pumpkin")
        first = True
        while self.clock > 52:
            if first or random.random() < 0.5:
                yield from self.bakes(1 if first else random.choice((1, 2)))
                first = False
            yield from self.shout(*random.choice(((COURS, "lunge"), (BAISSE, "pillow"), (SAUTE, "street"))))
        yield from self.lights_out()
        yield from self.shout(STOP, "geese")
        while self.clock > 30:
            yield from self.shout(*random.choice(((COURS, "lunge"), (BAISSE, "pillow"), (SAUTE, "pumpkin"), (BAISSE, "pumpkin"))))
        yield from self.on_top()
        yield from self.to_the_table()

    def gets_loose(self):
        """The cheese stands there and shakes, and nothing happens before he runs."""
        self.wheel.swings = 2
        self.cries(COURS)
        yield self.until(lambda: self.began)
        self.quiet()
        self.wheel.swings = 0
        self.shake(8, 0.5)
        self.sound("hull")
        self.sound("rock")
        self.bump = 1
        self.run(self.heart())
        yield 1.2

    def heart(self):
        """You only hear it when the cheese is close, and then it beats faster."""
        while not self.flat:
            far = max(0, self.sx - self.cx - BIG)
            if far < 80:
                self.sound("heartbeat")
            yield 0.5 + far / 300

    def ducks_in(self, face):
        for n in range(8):
            face.low += 1.6
            face.alpha = 1 - n / 7
            yield

    def lights_out(self):
        """Thunder, and every lamp goes out. Now there's only her lantern and what she shouts."""
        self.call("Read what she shouts!")
        self.sound("thunder")
        self.shake(5, 0.4)
        self.darkness = 0.93
        self.wheel.shines = 150                             # you always see all of it, or it looks like it broke
        flashes = self.run(self.lightning())
        while self.clock > 38:
            yield from self.shout(random.choice((SAUTE, BAISSE)), random.choice(("street", "street", "pumpkin")))
        self.cancel(flashes)
        self.darkness = 0.3
        self.wheel.shines = 0
        self.call("Do what she shouts!")

    def lightning(self):
        while True:
            yield random.uniform(2.6, 4)
            self.darkness = 0.1
            yield 0.14
            self.darkness = 0.93
            yield 0.5
            self.sound("thunder")

    # ---- what she shouts

    def shout(self, word, kind="street"):
        """She shouts, and a moment later it gets him if he hasn't done it."""
        yield self.until(lambda: not self.caught and not self.standing)
        s = self.scare = Scare(word, kind, self.lead)
        self.cries(word)
        yield self.until(lambda: s.done or self.caught)
        s.done = True
        self.scare = None
        self.quiet()
        # after a mistake he gets a moment to read what it meant
        yield random.uniform(0.25, 0.5) + 0.2 * self.lead + (0.9 if self.hurt else 0)
        self.hurt = False

    def quiet(self):
        self.shouted.text, self.shouted.alpha = "", 0
        self.girl.picture = "ride"

    def cries(self, word):
        self.shouted.text, self.shouted.alpha, self.shouted.scale = word, 1, 1.15
        self.since = self.time
        if self.told.text.endswith("."):
            self.told_until = 0                             # what the last word meant would only mix him up now
        self.shown[word] = self.shown.get(word, 0) + 1
        # after three times she needs both hands to steer, and there's only the word
        if self.shown[word] <= 3 and word in ARMS:
            self.girl.picture = ARMS[word]

    def comes(self, s):
        """Shows it, a little closer in every step."""
        if s.kind == "lunge":
            return
        if not s.thing:
            if s.did or s.when < 0.36:
                self.picks(s)
            return
        if s.kind == "geese":
            return
        k, it = 1 - s.when / s.began, s.thing
        if s.kind == "pumpkin":
            it.x = self.thor.x - s.when * 270
            it.z = 44 * abs(math.sin(s.when * 7.5)) if s.word == SAUTE else 62 * abs(math.cos(s.when * 6.3))
            it.angle += 9
        elif s.kind == "pillow":
            it.x, it.z = self.thor.x + s.when * 430, 50 + 30 * max(0, s.when)
            it.angle -= 5
        elif it.what == "barrel":
            it.low, it.angle = (WALL + 12) * (1 - k), -300 * k
            it.z = 26 * abs(math.sin(k * 6.3)) if s.word == SAUTE else 58 * abs(math.sin(k * 1.57))
        elif it.what == "sign":
            it.low, it.z, it.angle = (WALL + 14) * (1 - k), 36 + 8 * k, 26 * math.sin(k * 9)
        else:
            top = it.top
            if s.word == SAUTE:
                it.low = -13 * (1 - k)
                top.low, top.x, top.z, top.angle = -12 * (1 - k), it.x - 24 * k, max(0, 27 + 30 * k - 57 * k * k), -80 * k
            else:
                top.low, top.z, top.x, top.angle = -12 * (1 - k), 27 + 24 * k, it.x + 10 * (1 - k), -30 * k

    def picks(self, s):
        """Of all the things along the street it's the one he gets to in the middle of his jump."""
        if s.kind == "pumpkin":
            s.when = min(s.when, 0.4)
            s.thing = self.stand("pumpkin_big", self.thor.x - 110, 1)
        elif s.kind == "pillow":
            s.when = min(s.when, 0.42)
            s.thing = self.stand("pillow", self.thor.x + 180, 1)
        elif s.kind == "geese":
            # they come out of the dark between two houses and go slanted over the street, one behind the other, right past his nose
            s.thing = s
            stops = self.thor.x + (self.fast * self.fast / 2200 if s.did else self.fast * max(0.2, s.when))
            gap = 897 + 122 * math.ceil((stops + 120 - 897) / 122)
            self.geese = [self.stand("goose_walk", gap, WALL - 2, came=-0.36 * i, gap=gap, to=stops - 40 - gap, alpha=0, tint="#20304a", flip=True) for i in range(5)]
            for g in self.geese:
                self.run(self.waddles(g, g is self.geese[-1]))
            self.sound("flock")
        else:
            want = min(s.when, 0.38)
            near = [t for t in self.curb if t.fresh and s.word in t.can and 0.16 < (t.x - self.thor.x) / self.full() < 0.62]
            if near:
                it = min(near, key=lambda t: abs((t.x - self.thor.x) / self.full() - want))
            else:
                it = self.stand(random.choice(FULL), self.thor.x + self.full() * want, -13, can=(), what="stack")
                it.top = self.stand(random.choice(FULL), it.x, -12.5, z=27)
            it.fresh, it.tint = False, None
            if it.what == "stack":
                it.top.tint = None
            s.thing, s.when = it, max(0.05, (it.x - self.thor.x) / self.full())
            self.sound("crate")
        s.began = s.when

    def meets(self, s):
        """It's there. Did he do it?"""
        s.done = True
        if s.word == COURS:
            self.lunge = 0.001
            if self.sx > 362 or s.did and self.way() > 0.5:
                return self.right(s.word)
            self.tells(s)
            return
        if s.word == STOP:
            if not s.did:
                self.sound("flock")
                self.ouch(s)
                self.thor.lift(self.geese.pop())
                self.after(2.5, self.shakes_off)
                self.scatter()
            return
        # what he did first counts, so pressing everything at once doesn't help anybody
        if s.did == KEYS[s.word] and (self.thor.z > 14 if s.word == SAUTE else self.low > 0):
            self.right(s.word)
            if s.kind == "pumpkin":
                self.run(self.rolls_on(s.thing, s.word == BAISSE))
        else:
            self.sound({"pumpkin": "fruit", "pillow": "cloth"}.get(s.kind, "crate"))
            if s.kind == "pumpkin":
                self.breaks(s.thing)
            self.ouch(s)

    def rolls_on(self, it, high):
        """A pumpkin that missed him hops on down the street."""
        gone = 0
        while it.x < self.camera + 720 and not it.gone:
            gone += self.dt
            it.x += (self.fast + 270) * self.dt
            it.z = 44 * abs(math.sin(gone * 7.5)) if not high else 62 * abs(math.cos(gone * 6.3))
            it.angle += 9
            yield

    def breaks(self, it):
        for i in range(5):
            bit = self.stand("pumpkin_bit", it.x, 2, z=it.z + 10)
            bit.toss(it.x + random.randint(20, 150), 0, 0.5, 40)
            self.after(0.7, self.gone_from_street, bit)
        self.gone_from_street(it)

    def gone_from_street(self, it):
        for things in (self.street, self.stuck):
            if it in things:
                things.remove(it)
        it.remove()

    # ---- the loaves

    def right(self, word, n=1):
        """One loaf more in the basket on his back."""
        self.score += n
        self.starred = self.starred or self.score >= self.goals[0]
        self.streak += 1
        self.oops = 0
        self.said[word] = self.said.get(word, 0) + 1
        self.help[word] = self.help.get(word, 5) - 1
        if word not in self.known and (self.said[word] > 1 or word not in (SAUTE, BAISSE)):
            self.known.append(word)
        self.sound("right")
        self.float("+%d" % n, self.thor, "good")
        for _ in range(n):
            if len(self.basket) < 7:
                self.basket.append(Actor("bread", self.thor.x, self.thor.y, shadow=False, angle=random.randint(-14, 14)))
                self.basket[-1].pop(1.6)
        self.away = min(60, self.away + 16)
        self.lead = max(1.15 + 0.2 * self.lost_rounds, self.lead - 0.03)
        self.top()

    def top(self):
        self.call("Read what she shouts!" if self.darkness > 0.6 else "Stay on top!" if self.riding else "Do what she shouts!", loaves(self.score))

    def tell(self, text):
        """What he reads over his head after a mistake."""
        self.told.text, self.told.alpha = text, 1
        self.told_until = self.time + 1.7

    def tells(self, s):
        """What he should have done, and the key for it is back from the start for the next three times."""
        self.help[s.word], self.hurt = 3, True
        self.tell("%s%s means %s." % ("Two in a row! " if self.oops and self.starred else "" if s.did else "Too late! ", s.word[:-2], MEANS[s.word].lower()))

    def ouch(self, s):
        """He trips, the cheese gets closer, and a loaf falls out."""
        self.streak = 0
        self.sound("wrong")
        self.shake(4, 0.2)
        self.tells(s)
        learning = self.clock is not None and self.clock > 80
        self.sx -= 25 if learning else 50 - 8 * self.lost_rounds
        self.lead = min(2.8, self.lead + 0.2)
        if not learning:                                    # while the words are new it costs nothing
            self.loses(2 if self.oops and self.starred else 1)          # two in a row cost more once he has a star
        self.oops += 1

    def loses(self, n):
        if self.score:
            # down where the loaf falls out, because what the word means stands over his head
            self.float("-%d" % min(n, self.score), self.thor if self.riding or self.caught else (self.thor.x - 48, self.thor.y - 12), "bad")
        self.score = max(0, self.score - n)
        self.top()
        for _ in range(n):
            if self.basket:
                it = self.basket.pop()
                it.toss(it.x - 90, it.y + 6, 0.5, 40)
                self.after(0.5, it.remove)

    def bakes(self, n):
        """Somebody throws a warm loaf out of a window, and its light on the stones shows where it comes down."""
        yield self.until(lambda: not self.caught and not self.standing)
        self.call("Run to the light and catch the bread!", loaves(self.score))
        self.cries(ATTRAPE)
        for i in range(n):
            # never where he already stands, so the key over him always says which way
            here = random.choice([x for x in [clamp(self.sx + far, 216, 424) for far in (-90, 80, 110)] if abs(x - self.sx) > 60] or [320])
            spot = self.spot = Actor("warm_spot", 0, 0, joint="middle", shadow=False, scale=0.4)
            it = Actor("bread", 0, 0, scale=1.5, shines=40, shadow=False)
            left = whole = 2.1 + 0.2 * self.lost_rounds
            while left > 0:
                left -= self.dt * self.slowly(ATTRAPE, left)
                k = 1 - left / whole
                it.x, it.z = self.camera + 620 + (here - 620) * k, 155 + 60 * k - 185 * k * k      # over what she shouts
                it.y = self.ground(it.x) + 1
                it.angle += 7
                spot.x, spot.scale = self.camera + here, 0.4 + 0.6 * k
                spot.y = self.ground(spot.x) + 2
                yield
            spot.remove()
            self.spot = None
            if abs(self.sx - here) < 36 and not self.caught:
                it.fly_into(self.thor, 0.12, 6)
                self.right(ATTRAPE)
            else:
                it.toss(self.camera + self.cx + 60, it.y, 0.6, 30)
                self.after(0.6, it.remove)
                self.sound("drop")
        self.known.append(ATTRAPE)
        self.quiet()
        self.call("Do what she shouts!", loaves(self.score))
        yield 0.4

    # ---- the geese

    def waddles(self, g, last):
        """One goose crosses the street. The last one stops in the middle, looks at him and honks."""
        stops = 0.6 if last else 0
        while g in self.geese and g.low < 96:
            g.came += self.dt
            if stops and g.low > 14:
                if stops == 0.6:
                    g.picture = "goose_wide"
                    g.say("Honk !", 0.6)
                    self.sound("flock")
                stops = max(0, stops - self.dt)
                if not stops:
                    g.picture = "goose_walk"
            elif g.came > 0:
                g.low += 62 * self.dt
                k = (g.low - WALL) / 122
                g.x = g.gap + g.to * k
                g.alpha = min(1, g.came * 5)
                g.tint = "#20304a" if g.low < WALL + 7 else "#8c9ab8" if g.low < WALL + 14 else None
                g.angle = 5 * math.sin(g.came * 13)
                g.z = 2.5 * abs(math.sin(g.came * 13))
            yield

    def waits_for_geese(self):
        """He stands still, the geese take their time, and the cheese doesn't."""
        self.standing = True
        self.sound("slide")
        self.burst("dust", self.thor, 8)
        self.call("Wait for the geese!")
        yield self.until(lambda: self.geese or self.caught)
        last = self.geese[-1] if self.geese else None
        yield self.until(lambda: self.caught or last.low > 40)
        if self.caught:
            return
        self.right(STOP)
        self.cries(COURS)
        self.go_on = True
        self.call("Now run!", loaves(self.score))
        yield self.until(lambda: self.way() > 0.5 or self.caught)
        self.go_on = False
        self.quiet()
        self.standing = False
        if not self.caught:
            self.right(COURS)
        self.call("Do what she shouts!", loaves(self.score))
        self.scatter()

    def scatter(self):
        self.sound("flock")
        for g in self.geese:
            self.run(self.flies_off(g))
        self.geese = []

    def flies_off(self, g):
        g.picture, g.alpha, g.tint, g.flip = "goose_wide", 1, None, False
        for i in range(60):
            g.z += 3.4
            g.x += 3 + self.fast * self.dt * 0.8
            g.angle = 9 * math.sin(i * 0.9)
            yield
        self.gone_from_street(g)

    def shakes_off(self):
        for g in self.thor.drop():
            g.remove()

    # ---- on top of it

    def on_top(self):
        """The street turns into stairs, and there's only one way left: up."""
        yield self.until(lambda: not self.caught and not self.standing)
        s = self.scare = Scare(MONTE, "up", 2.2)
        self.call("Jump, and you land on the cheese!")
        self.cries(MONTE)
        # whoever doesn't jump gets picked up by the cheese a few seconds later
        yield self.until(lambda: s.did or s.when < 0 or self.caught, 5)
        s.done, self.scare = True, None
        yield self.until(lambda: not self.caught)
        if s.did:
            self.right(MONTE)
        self.quiet()
        self.riding = True
        self.sound("whoosh")
        self.lean, self.air = 0, 0.001
        for it in self.stuck[1:]:
            self.wheel.drop(it)
            self.after(0.6, it.remove)
            it.toss(it.x - 80, it.y, 0.6, 60)
        self.stuck = self.stuck[:1]
        self.fade("roofs", 0, 1.5)
        self.call("Stay on top!", loaves(self.score))
        yield 3                                             # first he only has to stay up there
        while self.clock > 7:
            self.due = None
            if random.random() < 0.6:
                yield from self.comes_round()
            else:
                yield from self.over_his_head()
            yield self.until(lambda: not self.hang, 1.2)    # time to read what the word meant
            yield 0.3

    def comes_round(self):
        """What sticks to the cheese comes round again, twice, and then it falls off."""
        it = self.stuck[0] if self.stuck else self.sticks(self.stand(random.choice(FULL + ["pumpkin_big"]), self.wheel.x, 0), 205)
        self.due, self.around = SAUTE, it
        self.cries(SAUTE)
        for _ in range(2):
            self.first = None
            yield self.until(lambda: 90 < self.turned(it) < 300)
            yield self.until(lambda: self.turned(it) > 352 + self.lean or self.turned(it) < 60)
            if self.air_z() > 12 and self.first != "down":
                self.up_there.append(SAUTE)
                self.right(SAUTE)
            elif not self.hang:
                self.slips(SAUTE)
        self.around = None
        self.quiet()
        if it in self.stuck:
            self.stuck.remove(it)
            self.wheel.drop(it)
            it.toss(it.x + 120, it.y, 0.5, 50)
            self.after(0.5, it.remove)

    def over_his_head(self):
        """What comes from the front is behind his back."""
        self.due, self.first = BAISSE, None
        self.cries(BAISSE)
        x = self.bar = self.camera + 900
        self.stand("gate_far", x + 50, WALL, layer="floor", shadow=False)
        self.stand("gate_near", x - 50, 12, shadow=False)
        yield self.until(lambda: x < self.thor.x + 14)
        if self.low > 0 and self.first != "up":
            self.up_there.append(BAISSE)
            self.right(BAISSE)
        else:
            self.sound("metal")
            self.slips(BAISSE)
        self.bar = None
        self.quiet()

    def slips(self, word=None):
        """He hangs on the edge by his paws, and a loaf falls out. Without a star the first time is free, and he gets longer to find the middle again."""
        if self.hang or self.time < self.safe:
            return
        self.hang, self.safe = 1, self.time + (3 if self.starred else 5)
        self.sound("wrong")
        self.tell("%s means %s." % (word[:-2], MEANS[word].lower()) if word else "Stay in the middle!")
        if word in self.up_there:
            self.up_there.remove(word)
        self.shake(4, 0.2)
        if self.starred or self.slipped:
            self.loses(1)
        self.slipped = True

    def turned(self, it):
        """Where on the cheese it is right now, 0 is on top and 270 is on the left."""
        return (it.where + self.wheel.angle) % 360

    def air_z(self):
        k = self.air / 0.7
        return 4 * 40 * k * (1 - k) if 0 < self.air < 0.7 else 0

    # ---- the end

    def to_the_table(self):
        """One last jump, and the cheese falls over and is a table."""
        self.clock = None
        self.call("À table !")
        self.darkness = 1
        self.shake(8, 0.6)
        self.sound("hull")
        yield 0.5
        self.flat = True
        for it in self.street + self.paving + self.stuck + self.rain + [self.shade, self.tip, self.shouted, self.told]:
            it.remove()
        self.street = []
        self.fade("moon_roofs", 0, 0.1)
        self.darkness = 0.1
        self.camera = 0
        self.thor.face, self.wheel.joint, self.wheel.angle, x = "south", "bottom", 0, 262          # on the right there's the river
        self.thor.stop()
        self.wheel.x, self.wheel.y = x, 286
        self.girl.x, self.girl.y = 56, 284
        for i, tall in enumerate((160, 128, 160, 128, 96, 128, 96, 70, 96, 70, 52)):
            self.wheel.picture = "coin_%d" % {160: 1, 128: 2, 96: 3, 70: 4, 52: 5}[tall]
            self.wheel.angle = 0
            self.thor.x, self.thor.y, self.thor.z = x, 287, tall - 6
            self.sound("tap")
            yield 0.24 - i * 0.016
        self.shake(8, 0.4)
        self.sound("hull")
        self.burst("dust", self.wheel, 20)
        self.girl.say("À table !", 2.5, big=True)
        self.thor.toss(x + 118, 290, 0.5, 60)
        guests = [Actor(who, x + 40 * i - 140, 330, face="south") for i, who in enumerate(GUESTS)]
        for i, who in enumerate(guests):
            who.y, who.alpha = 262 if i else 284, 0
            self.after(0.1 * i, self.sits_down, who)
        yield 1.1
        won = self.score
        for i in range(won):
            it = self.basket.pop() if self.basket else Actor("bread", self.thor.x, 288, z=40, shadow=False)
            it.y = 289 + i * 0.01
            it.toss(x - 62 + (i * 47) % 124, it.y, 0.25, 40, z=36 + 6 * (i // 5) if i < 30 else 66)
            if i < 10:
                self.girl.say(COUNT[i].replace(" !", "") + " !", 0.5, big=True)
            if i < 10:
                self.sound("piece")
            guests[i % len(guests)].hop(12, 0.25)
            yield 0.36 if i < 10 else 0.09
        self.cheer(guests + [self.thor], 1.4)
        self.burst("confetti", (x, 120), 20)
        yield 0.8
        self.finish("À table !", "You got %s for the market." % loaves(won),
                    "You know these now: " + ", ".join(w[:-2].lower() for w in (SAUTE, BAISSE, ATTRAPE, STOP, COURS, MONTE) if self.said.get(w, 0) > 1) + ".")

    def sits_down(self, who):
        who.alpha = 1
        who.hop(26, 0.35)
        self.sound("drop")

    # ---- what he has never done before

    def soon(self):
        """Up on the cheese: what he has to do next, and in how many seconds."""
        if self.around:
            return SAUTE, (360 + self.lean - self.turned(self.around)) % 360 / (self.full() / (BIG * 6.283) * 360)
        if self.bar:
            return BAISSE, (self.bar - 14 - self.thor.x) / self.full()
        return None, 9

    def hints(self):
        """The key he needs hangs over his head. Once he knows a word it only comes when he's slow."""
        key, word, now = None, "", True
        s = self.scare
        if self.caught or self.hang:
            pass
        elif not self.began or self.go_on:
            key, word = "right", "Run"
        elif self.riding:
            what, when = self.soon()
            if what and 0 < when < 1.3 and not self.air and not self.low:
                key, word, now = KEYS[what], MEANS[what], when < 0.62
            elif abs(self.lean) > 15 and not self.air:
                key, word = "left" if self.lean > 0 else "right", "Run"
        elif self.spot:
            off = self.spot.x - self.camera - self.sx
            if abs(off) > 24:
                key, word = "right" if off > 0 else "left", "Catch"
        elif s and not s.done and s.word in KEYS and (not s.did or s.word == COURS and self.sx < 370):
            if self.help.get(s.word, 5) > 0 or self.time - self.since > 0.7:
                key, word = KEYS[s.word], MEANS[s.word]
        side, low = 0, -7 * max(0, len(self.basket) - 5)           # over the bread on his back
        if self.riding:
            side, low = 84, 57                              # up there the line on top is right over his head
        if key and self.with_mouse:
            if key == "down" and not self.riding:
                low = 101                                   # right where he has to click
            key, word = ("click", word) if key in ("up", "down") else ("Mouse", "Go " + key)
        self.tip.aside = side, low
        self.tip.show(key, word, now)
        if self.told.text and (key or self.time > self.told_until):
            self.told.text, self.told.alpha = "", 0
        elif self.told.text:
            half = len(self.told.text) * 4.5 + 8
            # over his head, and up on the cheese next to him
            self.told.x = self.thor.x + 40 + half if self.riding else max(self.camera + half + 4, self.thor.x)
            self.told.y = self.thor.y - self.thor.z - (16 if self.riding else 62)

    def slowly(self, word=None, when=9):
        """The first times of every word go slowly until he has done it right. Gives back how fast everything is."""
        if self.riding:
            what, when = self.soon()
            return 0.1 if what and what not in self.up_there and 0.2 < when < 0.5 and not self.air and not self.low and not self.hang else 1
        s = self.scare
        if word is None:
            word, when = (s.word, s.when) if s and not s.did and not s.done else (None, 9)
        if word and word not in self.known and when < 0.62 and not self.caught and word != ATTRAPE:
            return 0.07
        return 0.6 if word == ATTRAPE and word not in self.known else 1

    # ---- his keys

    def way(self):
        """Which way he wants to go, from -1 to 1."""
        if self.with_mouse and self.mouse:
            return clamp((self.mouse[0] - self.thor.x) / 24, -1, 1)
        return ("right" in self.holding) - ("left" in self.holding)

    def press(self, key):
        if key not in ("up", "down", "left", "right"):
            return
        self.with_mouse = False
        self.does(key)

    def click(self, x, y, thing):
        self.with_mouse = True
        self.does("right" if not self.began or self.standing else "up" if y < self.thor.y - self.thor.z - 24 else "down")

    def does(self, key):
        if not self.began:
            if key == "right":
                self.began, self.clock = True, 104
            return
        if self.flat or self.caught:
            return
        s = self.scare
        if key in ("up", "down"):
            self.first = self.first or key                  # pressing both at once doesn't help up there either
        if key in ("up", "down") and not self.riding and (not s or s.did):
            self.sx -= 20                                   # whoever hops around without a reason gets slower
        if key == "up":
            if self.riding:
                self.air = self.air or 0.001
                self.lean += 0 if self.due == SAUTE else 14     # hopping around up there for no reason ends badly
            elif not self.thor.z and not self.standing:
                self.thor.jump(84, 0.8)
            self.low = 0
            self.sound("whoosh")
        elif key == "down" and not self.thor.z:
            self.lean += 0 if self.due == BAISSE or not self.riding else 14
            self.low = 0.62
            self.sound("cloth")
        if s and not s.did and not s.done and key in ("up", "down") and s.word in (SAUTE, BAISSE, MONTE):
            s.did = key                                     # what falls over comes now, whether he did the right thing or not

    # ---- 60 times a second

    def update(self, dt):
        if self.flat:
            return
        if self.began:
            self.goes(dt * self.slowly())
        self.build()
        self.place()

    def goes(self, dt):
        s = self.scare
        if self.caught:
            return
        if s and not s.done and s.word != MONTE:
            s.when -= dt
            if not s.did and (self.way() > 0.5 if s.word == COURS else self.way() < -0.5 and s.word == STOP):
                s.did = KEYS[s.word]
            if s.kind == "geese":
                if not s.thing and (s.did or s.when < 0.4):
                    self.picks(s)
                if s.did and s.thing and not s.done:
                    s.done = True
                    self.run(self.waits_for_geese())
            self.comes(s)
            if s.when <= 0 and not s.done:
                self.meets(s)
        elif s and s.word == MONTE:
            s.when -= dt
        want = 0 if self.standing else self.full()
        self.fast += clamp(want - self.fast, -1100 * dt, 700 * dt)
        self.camera += self.fast * dt
        self.low = max(0.08 if self.low and "down" in self.holding else 0, self.low - dt)
        self.splashes -= dt * self.fast / 300
        if self.splashes < 0 and not self.riding:
            self.splashes = 0.16
            self.burst("drops", (self.camera + self.cx + 16, self.ground(self.camera + self.cx) + 4), 2)
            if not self.thor.z:
                self.burst("drops", (self.thor.x - 6, self.thor.y + 1), 1)
        near = (282 if self.behind_card else 74) - self.away * 0.5
        if self.standing:
            # it comes right up to his neck, but it only gets him when he stays there after the geese are gone
            self.sx += clamp(270 - self.sx, 0, 90 * dt)
            near = self.sx - BIG - (58 if self.geese and self.geese[-1].low < 40 else 0)
        if self.lunge:
            self.lunge += dt
            near += 150 * max(0, 1 - abs(self.lunge - 0.25) / 0.3)
            if self.lunge > 0.6:
                self.lunge = 0
        if self.riding:
            near = 205                                      # left of the line on top, or he jumps right into it
            self.up = min(60, self.up + 110 * dt)
            self.balances(dt)
        elif not self.standing:
            self.sx = clamp(self.sx + self.way() * 190 * dt, 190, 430)
        self.cx += clamp(near - self.cx, -260 * dt, ((24 if self.go_on else 60) if self.standing else 420) * dt)
        self.away = max(0, self.away - 4 * dt)
        self.wheel.angle += self.fast * dt / (BIG * 6.283) * 360
        self.bump = max(0, self.bump - dt * 3)
        if not self.riding and self.sx - self.cx - BIG < 26:
            self.caught = True
            self.run(self.round_and_round())
        for it in list(self.street):
            if it.layer is None and it.x < self.camera + self.cx + 58 and it.picture and it.picture not in ("warm_spot", "gate_near", "goose_walk", "goose_wide") and not getattr(it, "eaten", False) and not (self.scare and it is self.scare.thing):
                it.eaten = True
                self.smashes(it)

    def full(self):
        return 410 - 40 * self.lost_rounds if self.riding else self.harder(280, 360)

    def balances(self, dt):
        """The cheese turns under his feet and carries him to the right, so he runs to the left."""
        if self.air:
            self.air += dt
            if self.air > 0.7:
                self.air = 0
                self.lean += 9                                  # it shakes under him every time he comes down
        if self.hang:
            self.hang = max(0, self.hang - dt)
            if not self.hang:
                self.lean = 0
            return
        # it bumps down the stairs, so it carries him to the right most of the time and to the left now and then
        pull = (8 + 24 * math.sin(self.time * 1.3)) * clamp(self.score / 20, 0.5, 1.1) if self.time > self.safe else -2 * self.lean
        pull *= 0.5 if self.due else 1 - 0.2 * self.lost_rounds
        self.lean = clamp(self.lean + (pull + self.way() * 105) * dt, -56, 56)
        if abs(self.lean) > 54:
            self.slips()

    # ---- the cheese

    def smashes(self, it):
        """Whatever the cheese rolls over breaks, and some of it sticks to it and goes round with it."""
        self.bump = 1
        self.shake(3, 0.15)
        self.sound("hurdle" if it.picture in FULL or it.picture == "wine_barrel" else "metal" if it.picture in SIGNS else "stick")
        self.burst("dust", it, 6)
        if len(self.stuck) < 6 and it.picture not in ("pumpkin_bit", "bread") and not self.riding:
            self.sticks(it, 118)
        else:
            self.gone_from_street(it)

    def sticks(self, it, at):
        """at is where on the cheese, seen from the top."""
        if it in self.street:
            self.street.remove(it)
        it.where = (at - self.wheel.angle) % 360
        a = math.radians(it.where)
        it.stop()
        it.scale = 0.9 if it.picture in FULL else 1
        self.wheel.attach(it, (BIG - 10) * math.sin(a), -(BIG - 10) * math.cos(a), behind=True)
        it.angle = it.where
        self.stuck.append(it)
        return it

    def round_and_round(self):
        """The cheese has got him, and he goes round with it twice until it throws him off again."""
        self.scare = None
        self.standing = False
        self.go_on = False
        self.thor.stop()
        self.sound("hull")
        self.low = turn = 0
        self.loses(1)
        while turn < 2:
            turn += self.dt * 1.1
            self.fast = 200
            self.camera += self.fast * self.dt
            self.wheel.angle += 396 * self.dt
            self.cx += clamp(60 - self.cx, -200 * self.dt, 200 * self.dt)       # it falls back a little, or it would have him again right away
            a = turn * 6.283 + 1.9
            self.thor.x = self.wheel.x + (BIG - 6) * math.sin(a)
            self.thor.y = self.wheel.y + BIG
            self.thor.z = BIG - 30 + (BIG - 6) * math.cos(a)
            self.thor.angle = turn * 360 + 109
            yield
        self.thor.angle = 0
        self.thor.z = 0
        self.sx = 330
        self.thor.jump(90, 0.7)
        self.caught = False

    # ---- where everything is on the screen

    def place(self):
        n = math.floor((self.camera - 24) / 688)
        for i, it in enumerate(self.paving):
            it.x = (n + i) * 688 + 344
            it.y = self.ground((n + i) * 688) + WALL + 254
            it.picture = "%s_%d" % ("stairs" if self.riding else "street", (n + i) % 2 + 1)
        # hundreds of these every second, so only what really has to move gets moved
        down = TOP - round(self.camera / STEEP) + round(self.up)
        if down != self.down:
            self.down = down
            for it in self.street:
                it.y = down + it.x // STEEP + it.low
        else:
            for it in self.street[-30:] if self.scare or self.geese else ():
                it.y = down + it.x // STEEP + it.low
        w = self.wheel
        w.x = self.camera + self.cx
        w.y = self.ground(w.x) - BIG - round(7 * abs(math.sin(self.bump * 3.1)))
        self.shade.x, self.shade.y = w.x, w.y + 0.5
        if not self.caught:
            t = self.thor
            if self.riding:
                a = self.lean / BIG * (1.6 if self.hang else 1)
                t.x, t.y = w.x + BIG * math.sin(a), w.y + BIG + 1
                t.z = BIG + (BIG - 3) * math.cos(a) + self.air_z() - (30 if self.hang else 0)
                t.face, t.angle = "west", a * 30
            else:
                t.x = self.camera + self.sx
                t.y = self.ground(t.x)
                t.face = None if not self.standing else "west"
            if self.low:
                t.play("duck", 0.2, stay=True)
            elif t.playing == "duck":
                t.stop()
        for i, it in enumerate(self.basket):
            it.x = self.thor.x - (13 if not self.riding else -13) + 1.6 * math.sin(self.time * 9 - i * 0.5) * (1 + i * 0.35)
            it.y = self.thor.y - 0.4 + i * 0.01
            it.z = self.thor.z + (16 if self.low else 26) + i * 7
        for f in self.faces:
            # they pull their heads in when the cheese goes by
            if not f.gone and f.x < w.x + 190 and not f.scared:
                f.scared = True
                self.run(self.ducks_in(f))
        g = self.girl
        g.x = self.camera + AHEAD + (40 if self.riding else 62 if self.behind_card else 0) + 5 * math.sin(self.time * 1.7)
        g.y = self.ground(g.x) + (WALL if self.riding else 3)
        g.z = 1.5 * abs(math.sin(self.time * 13)) * min(1, self.fast / 200)
        half = len(self.shouted.text) * 6.6 + 4
        right = g.x + 8 if self.riding or self.caught else max(g.x + 8, self.thor.x + (66 if self.with_mouse else 44) + half)       # the key over him never covers her first letters
        self.shouted.x, self.shouted.y = clamp(right, self.camera + 90, self.camera + 636 - half), g.y - 104
        self.shouted.scale = max(1, self.shouted.scale - self.dt * 2)
        self.hints()
        for i, it in enumerate(self.rain):
            it.x = self.camera + 344 - (self.time * 260) % 24
            it.y = 300 + ((self.time * 620 + i * 300) % 600) - 300

    def demo(self):
        # the start card stands on the left, where the cheese is, so everybody moves over
        self.behind_card, self.cx, self.sx = True, 282, 430
        yield self.tap("right")
        while True:
            s = self.scare
            if s and not s.did and not s.done:
                yield self.tap(KEYS.get(s.word, "up"))
            yield 0.05
