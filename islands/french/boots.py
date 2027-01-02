"""French IV. He's Puss in Boots, and the ogre turns into every word that hits him."""
import math
import random

from feast import ROOMS, Feast
from minigame import Actor, KeyPlate, Words, clamp, people, pictures, shuffled

FLOOR, FIRE, TRAP, WINDOW = 270, "fire", "trap", "window"
AWAKE = ("walks", "winds", "sneezes")                  # that's when he's himself, and when a word can hit him
WINDS = 0.8                                            # he lifts his foot for so long before it comes down
HIGH = 110                                             # the lower edge of a page, right over his crown and under the line on top, so nothing ever covers a word
LAST = 548                                             # he stops before the big chair
NEAR, RUNS = 128, 215                                  # how close the ogre comes, and how fast the dust runs that comes out from under his foot
ZONE = {FIRE: (0, 216), TRAP: (240, 386), WINDOW: (400, 640)}          # where he has to stand for it
SPOT, FLAME = {FIRE: 92, TRAP: 320, WINDOW: 556}, 16
# what's on the pages, what he looks like then, and the place that gets rid of it. None is nowhere
NOUNS = [("un éléphant", "elephant", TRAP), ("un piano", "piano", TRAP), ("un rocher", "boulder", TRAP), ("un fromage", "ogre_cheese", FIRE), ("une bougie", "candle", FIRE), ("une glace", "ice_cream", FIRE),
         ("un bonhomme de neige", "snowman", FIRE), ("une plume", "feather", WINDOW), ("un ballon", "balloon", WINDOW), ("un parapluie", "big_umbrella", WINDOW)]
# after the storm the book doesn't say anymore what it is, only what it's like
LINES = [("Il est gris et très lourd.", "elephant", TRAP), ("Personne ne peut le porter.", "boulder", TRAP), ("On en joue avec dix doigts.", "piano", TRAP), ("Il fond au soleil.", "snowman", FIRE),
         ("Elle est froide et sucrée.", "ice_cream", FIRE), ("On l'allume le soir.", "candle", FIRE), ("Il sent fort, mais il est bon.", "ogre_cheese", FIRE), ("Le vent l'emporte.", "feather", WINDOW),
         ("On l'ouvre quand il pleut.", "big_umbrella", WINDOW), ("Il monte dans le ciel.", "balloon", WINDOW), ("Il rugit et il a faim.", "lion", None), ("Il crache du feu.", "dragon", None),
         ("C'est un lion, mais tout petit.", "small_lion", None)]
BOOK = {text: (picture, place) for text, picture, place in NOUNS + LINES}
ORDER = [text for text, _, _ in NOUNS + LINES]
BAD, SMALL = ORDER[-3:-1], ORDER[-1]
THERE = {FIRE: "To the fire", TRAP: "To the trapdoor", WINDOW: "To the window"}
WHY = {FIRE: "That melts. To the fire!", TRAP: "That's heavy. To the trapdoor!", WINDOW: "That's light. To the window!"}
# every line has one word in red that gives it away, and the first time it comes she says what that one means
RED = dict(zip(ORDER[len(NOUNS):], (("lourd", "Lourd means heavy."), ("porter", "Porter means to carry."), ("doigts", "Doigts means fingers."), ("fond", "Fond means it melts."), ("froide", "Froide means cold."),
                                    ("allume", "Allume means you light it."), ("sent", "Sent means it smells."), ("vent", "Vent means wind."), ("pleut", "Il pleut means it's raining."), ("ciel", "Ciel means sky."),
                                    ("rugit", "Rugit means it roars."), ("feu", "Feu means fire."), ("petit", "Petit means small."))))
pictures("pages.png", 216, 60, " ".join("page_%d" % n for n in range(10)), whole=True)
pictures("page_lines.png", 220, 60, " ".join("line_%d" % n for n in range(len(ORDER))), whole=True)
pictures("our_cloths.png", 84, 120, "cloth_0 cloth_1 cloth_2", whole=True)
pictures("page_letters.png", 48, 60, "letter_S letter_O letter_U letter_R letter_I", whole=True)
people("girl-red-braids")
MOUSE = "SOURIS"
LOW, HIDERS = 347, (("boy-teal-hat", 96), ("girl-blond-curls", 140), ("sister", 178), ("neighbor", 446), ("girl-goggles", 488))
# what some of the words sound like when he turns into them
HOMES = (60, 130, 200, 428, 492, 552)                  # where the six letters float, and none of them in front of his face


class Boots(Feast):
    title = "Puss in Boots"
    how = "You're Puss in Boots, and you want the ogre's castle for your best friend. Catch a word and throw it at him, and he turns into it. The fire, the trapdoor or the wind gets rid of him, and then one of his %d rooms is yours. Sixteen is good." % ROOMS
    controls = [("arrows", "run, jump, duck"), ("space", "throw"), ("mouse", "point where he should go"), ("click", "a page to jump for it, the ogre to throw")]
    arrows_by = {"left": "mouse", "right": "mouse", "up": "click", "down": "click"}
    goals = (7, 16, 21)
    clock = 100
    scene = "ogre_hall"
    bounds = (30, 250, 610, 290)
    sounds_like = "rain"
    moves = [("hang", 548, 166, 42, 64), ("hang", 622, 166, 28, 62)]      # the curtains at the open window
    darkness = 0.12
    school = "Four credits of French can get you the Seal of Biliteracy, and so can a test."

    def start(self):
        self.cat = Actor("puss", 430, FLOOR + 6)
        self.vx, self.vz, self.down, self.stun, self.has, self.goal_x, self.throws, self.early = 0, 0, False, 0, None, None, 0, 0
        self.ogre = Actor("ogre", 320, FLOOR, crowned=True)
        self.mood, self.timer, self.speed, self.form, self.angry = "laughs", 0, 92, None, 0
        self.rests, self.said, self.said_at, self.did, self.doing, self.since, self.flubs, self.flat = False, None, 0, set(), None, 0, 0, 0
        self.pages, self.waves, self.flying, self.bag, self.seen, self.part = [], [], [], [], {}, 0
        self.wrong, self.tries, self.slips, self.misses, self.row = 0, 0, 0, 0, 0
        self.clock = None                                  # it starts with the first thing he does
        self.wind, self.next_page, self.beaten, self.knew, self.letters = 38, 0, 0, [], []
        self.trap = Actor("trapdoor", 320, FLOOR + 22, layer="floor", shadow=False)
        self.chair = Actor("big_chair", 630, 340, layer="air", shadow=False)
        self.girl = Actor("girl-red-braids", 619, 341, face="south-west", layer="air", shadow=False)
        self.flame = Actor("hall_fire", FLAME - 2, 284, layer="floor", shadow=False)
        self.flash = Actor("lightning", 608, 234, layer="floor", shadow=False, alpha=0)
        self.candles = [Actor("candles", x, 262, layer="floor", shadow=False) for x in (222, 452)]
        self.fires = [Actor(None, FLAME, 220, shines=210), Actor(None, 600, 170, shines=120), Actor(None, 222, 178, shines=130), Actor(None, 452, 178, shines=130), Actor(None, 160, 214, shines=70)]
        # three hangings on his wall, and with every third room one of them is ours
        self.cloths = [Actor("cloth_%d" % n, x, 88, layer="floor", joint="top", shadow=False, alpha=0) for n, x in enumerate((236, 324, 467))]
        self.tip = KeyPlate(None, "", self.cat)
        self.no_till, self.puzzled, self.hold_at, self.catches, self.waited, self.easy = 0, False, 0, 0, 0, min(3, self.lost_rounds)
        self.hat = Actor("cat_hat", 0, 0, alpha=0, under=False)
        self.hunting, self.stands, self.caught = False, False, 0
        self.held_page = Actor("page_small", 0, FLOOR + 7, shadow=False, alpha=0, swings=6, comes=0)
        self.lamp_ = Actor("chandelier", 320, -6, layer="floor", joint="top", shadow=False, swings=1.2)
        self.torch = Actor("torch", 164, 236, layer="floor", shadow=False)
        # they hide from him behind the table, right in front of us, and he never looks there
        self.hides = [Actor(name, x, LOW, face="north", layer="air", shadow=False, tint="#8f86a8", low=0, n=n) for n, (name, x) in enumerate(HIDERS)]
        self.mouth = Actor(None, 0, 0)                     # his words hang next to his head and never over a page
        self.marks = {FIRE: Actor(None, 52, 158), TRAP: Actor(None, 320, 226), WINDOW: Actor(None, 586, 96)}
        # what every place is good for, and it only hangs there while he has a word in his paws
        self.good_for = [Words(text, x, y, size=2, plate=True, layer="air", alpha=0) for text, x, y in (("Melts", 52, 190), ("Heavy", 320, 302), ("Light", 586, 150))]
        self.in_hall = self.good_for + [self.trap, self.flame, self.flash, self.lamp_, self.torch, self.ogre, self.held_page, self.mouth] + self.hides + self.cloths + list(self.marks.values())
        self.here, self.scenery, self.hop_, self.said, self.rat, self.last_word = None, [], 0, None, None, None
        self.does, self.outdoors, self.wants_, self.stamped, self.stamped_high = None, False, None, 0, 0
        self.top, self.BOOK_, self.spelled, self.lesson, self.shown = ("", None), BOOK, 0, None, None
        self.acts, self.now_in, self.leads = 0, None, None
        self.knocks = 0
        self.alone, self.sure = 0, {FIRE: 0, TRAP: 0, WINDOW: 0}              # the rooms he won without the lesson, and how often in every place
        self.stands_outside()

    # ---- the story

    def play(self):
        yield from self.outside()
        self.says_it("Je peux tout devenir !", 2.4)
        yield 1.1
        # the first one is a gift: he stands on the trapdoor already, and there's only one word
        self.page("un éléphant", self.cat.x, still=True)
        self.top = ("Jump and catch the word!", None)
        yield self.until(lambda: self.has)
        self.top = ("Throw it at him!", None)
        yield self.until(lambda: self.mood == "word")
        self.top = ("An elephant is heavy!", None)
        yield self.until(lambda: self.mood == "walks", 9)
        self.began = True
        self.part = 1
        for word in ("un fromage", "une plume"):
            self.top = ("Jump and catch the next word!", None)
            self.lesson, self.waited = word, 0
            for p in list(self.pages):
                self.drop_page(p)
            self.has, self.held_page.alpha = None, 0
            before, end = self.beaten, self.time + 30
            while self.beaten == before and self.time < end:
                # the same word comes again until it has worked once
                if not self.pages and not self.has and self.time > self.next_page and self.mood in AWAKE:
                    p = self.page(word, self.cat.x + (110 if self.cat.x < 320 else -110), still=True)
                    self.burst("sparks", (p.x, p.y - 24), 8)
                    self.sound("paper")
                yield 0.2
        self.lesson = None
        self.hold_at = self.time
        self.shows_way(None)
        self.part = 2
        self.top = ("Heavy, light, or does it melt? Pick one!", None)
        self.timer, self.wind = 4 + self.easy, 48 - 5 * self.easy            # first he can catch one in peace
        for x in (610, 844):                               # there's something to pick right away
            self.page(self.words_next(), x)
        self.next_page = self.time + 468 / self.wind
        yield self.until(lambda: self.clock < 64)
        yield from self.storm()
        yield self.until(lambda: self.clock < 40)
        yield from self.impossible()
        yield from self.chase()

    def stands_outside(self):
        """First the castle from outside, so everybody knows what this is about."""
        self.outdoors = True
        self.indoors = [self.ogre, self.chair, self.girl] + self.hides
        for a in self.indoors:
            a.alpha = 0
        self.was = [f.shines for f in self.fires]
        for f in self.fires:
            f.shines = 0
        self.castle = [Actor("castle_night", 320, 342, layer="floor", shadow=False), Actor(None, 74, 92)]
        self.castle += [Actor(None, x, y, shines=s) for x, y, s in ((64, 96, 70), (30, 214, 64), (97, 214, 64), (128, 60, 130))]
        self.cat.x, self.cat.y, self.cat.flip, self.darkness = 600, 290, True, 0.42
        self.top = ("The ogre's castle would be a fine home", None)

    def outside(self):
        yield 0.5
        for n in range(3):
            if n == 1:
                self.castle[1].say("Ha ha ha !", 1.5, big=True)
            self.sound("ogre_step")
            self.shake(2, 0.2)
            yield 0.32
        yield 0.7
        for a in self.castle[2:]:
            a.shines = 0
        self.darkness = 1
        yield 0.32
        self.goes_in()
        yield 0.1

    def goes_in(self):
        for a in self.castle:
            a.remove()
        for a in self.indoors:
            a.alpha = 1
        for f, n in zip(self.fires, self.was):
            f.shines = n
        self.cat.stop()
        self.cat.x, self.cat.y, self.cat.flip, self.does, self.outdoors, self.darkness = 204, FLOOR + 6, False, None, False, 0.12
        self.top = ("Get rid of the ogre!", None)

    def on_the_path(self, dt):
        """He comes up the path to the castle by himself."""
        c = self.cat
        runs = c.x > 318 and self.time > 0.2
        if runs:
            c.x -= 205 * dt
        c.flip = True
        want = "run" if runs else None
        if want != self.does:
            self.does = want
            if want:
                c.play("run", again=True, seconds=0.6)
            else:
                c.stop()
        if self.top[0]:
            self.call(self.top[0])

    def storm(self):
        """The wind blows the candles out, and now there are words in the book that nobody wants to meet."""
        self.part = 3
        self.wind = 54 - 5 * self.easy
        for p in list(self.pages):
            self.drop_page(p)
        self.top = ("Read a page and catch it!", None)
        self.bag = shuffled([LINES[0][0], LINES[3][0], LINES[7][0]])
        self.page(self.bag.pop(0), 690)
        self.next_page = self.time + 164 / self.wind
        self.sound("blow")
        self.darkness = 0.6
        self.cat.shines, self.ogre.shines = 96, 84
        self.fires[2].shines = self.fires[3].shines = 0
        for c in self.candles:
            c.tint = "#7f86a8"
            self.burst("smoke", (c.x, 170), 4)
        self.flash.alpha = 1
        self.run(self.thunder())
        self.lamp_.tint, self.lamp_.swings = "#7f86a8", 5
        self.torch.alpha = self.fires[4].shines = 0
        self.shake(4, 0.6)
        yield 0.1

    def thunder(self):
        while self.part in (3, 9):
            yield random.uniform(2.5, 5)
            self.flash.alpha = 1
            self.fires[1].shines = 330
            self.sound("thunder")
            yield 0.16
            self.fires[1].shines = 120

    # ---- the pages

    def page(self, word, x=None, still=False, low=0):
        """A page of the book flies through the hall, from the window to the fire."""
        n = ORDER.index(word)
        new = not self.seen.get(word)
        p = Actor("page_%d" % n if n < 10 and new else "line_%d" % n, 760 if x is None else x, HIGH, layer="screen", shadow=False, word=word, still=still, born=self.time, sways=random.uniform(0, 6), shines=84, low=low)
        p.help = RED[word][1] if new and word in RED else None
        p.free = self.time + (0.55 if low else 0)
        self.pages.append(p)
        return p

    def drop_page(self, p):
        p.remove()
        if p in self.pages:
            self.pages.remove(p)

    def words_next(self):
        """Which word comes next. One out of three fits every place, and every word comes back."""
        if not self.bag:
            some = LINES[:10] if self.part >= 3 else NOUNS
            by = [shuffled([w for w, _, there in some if there == place and w != self.last_word]) for place in (FIRE, TRAP, WINDOW)]
            for n in range(2):
                self.bag += shuffled([by[k][n] for k in range(3) if n < len(by[k])])
            if self.part >= 3:
                self.bag.insert(1, SMALL)
                if not self.easy:
                    self.bag.insert(4, random.choice(BAD))
        self.last_word = self.bag.pop(0)
        return self.last_word

    def blow(self, dt):
        for p in list(self.pages):
            if p.still:
                # the first ones come to him, so he only has to jump
                p.x += clamp(clamp(self.cat.x, 130, 510) - p.x, -90 * dt, 90 * dt)
            else:
                p.x -= self.wind * dt
            t = self.time - p.born
            p.low = max(0, p.low - 150 * dt)
            p.y, p.angle = HIGH + p.low + 1.5 * math.sin(t * 1.9 + p.sways), 1.2 * math.sin(t * 1.4)
            if p.help and p.x < 560:
                self.girl.say(p.help, 3.4, big=True)
                p.help = None
            if p.x < 40:
                self.burst("sparks", (p.x, p.y - 26), 8)
                self.sound("paper")
                self.drop_page(p)
            elif not self.has and self.time > p.free and abs(p.x - self.cat.x) < 90 + 5 * self.easy and self.cat.z + 92 > FLOOR - p.y + 2:
                self.catch(p)
        if self.part in (2, 3) and self.time > self.next_page:
            self.page(self.words_next())
            self.next_page = self.time + 234 / self.wind

    def catch(self, p):
        self.has, self.hold_at = p.word, self.time
        self.catches += 1
        self.burst("sparks", (p.x, p.y - 30), 6)
        self.sound("page")
        self.cat.pop(1.08)
        self.held_page.comes = 1                           # it comes down into his paws
        self.drop_page(p)

    def throw(self):
        if not self.has or self.stun > 0 or self.form or self.mood in ("gone", "laughs2"):
            return
        here, want = self.where(), BOOK[self.has][1]
        if want and abs(self.ogre.x - clamp(self.ogre.x, *ZONE[want])) < 24:
            here = want                                    # one step too early still counts
        if self.lesson and here != BOOK[self.has][1]:
            # while he learns it, he can't throw it away in the wrong place
            if self.time > self.no_till:
                self.no_till = self.time + 1.5
                self.float("Too early. Lead him " + THERE[BOOK[self.has][1]].lower() + "!", (self.cat.x, FLOOR - 150), "bad")
            return
        word, self.has, self.hold_at = self.has, None, self.time
        self.held_page.alpha = 0
        self.next_page = max(self.next_page, self.time + 1)
        way = 1 if self.ogre.x > self.cat.x else -1
        self.cat.flip = way < 0
        self.cat.play("throw")
        self.does = None
        it = Actor("page_small", self.cat.x + 20 * way, FLOOR + 8, z=50 + self.cat.z, shadow=False, swings=20)
        self.sound("whoosh")
        self.throws += 1
        self.run(self.flies(it, word, here))

    def flies(self, it, word, here):
        for k in range(14):
            it.x += (self.ogre.x - it.x) / (14 - k)
            it.z += (90 - it.z) / (14 - k)
            it.angle += 34
            yield
        it.remove()
        if self.mood in ("gone", "word"):
            return
        self.turns_into(word, here)                        # where he stood when it was thrown, and not where his next step took him

    # ---- the ogre

    def where(self, x=None):
        x = self.ogre.x if x is None else x
        return FIRE if x < 216 + 6 * self.easy else WINDOW if x > 400 - 4 * self.easy else TRAP if 240 < x < 386 else None

    def turns_into(self, word, here=None):
        """Poof, and he's something else."""
        picture, place = BOOK[word]
        self.seen[word] = self.seen.get(word, 0) + 1
        x = self.ogre.x
        self.steps(None)
        self.ogre.alpha = 0
        self.mood = "word"
        self.burst("smoke", (x, FLOOR - 80), 16)
        self.burst("stars", (x, FLOOR - 90), 8)
        self.shake(4, 0.25)
        self.sound("cloth")
        self.freeze(0.07)
        self.form = Actor(picture, x, FLOOR)
        self.crown_ = Actor("small_crown", 0, 0, shadow=False)
        self.crowns()
        self.form.pop(1.3)
        here = here or self.where(x)
        if place and place == here:
            self.run(self.works(word, here))
        else:
            self.run(self.fails(word, place))

    def says_it(self, text, seconds):
        """What the ogre says hangs next to his head, on the side where the cat isn't."""
        o, m = self.ogre, self.mouth
        m.x, m.y = clamp(o.x + (-104 if self.cat.x > o.x else 104), 74, 566), 228 if self.letters else 178
        m.say(text, seconds, big=True)

    def wins(self, at=None):
        """One more room is his, and with every third one there's one more of our cloths on the wall."""
        Feast.wins(self, at)
        if self.table:
            return
        n = self.score // 3 - 1
        if self.score in (3, 6, 9) and not self.cloths[n].alpha:
            self.run(self.hangs(self.cloths[n]))

    def learns(self, word):
        """What he has read right goes on the card at the end, the last one last."""
        word = RED[word][0] if word in RED else word
        if word in self.knew:
            self.knew.remove(word)
        self.knew.append(word)

    def hangs(self, cloth):
        yield 0.5
        cloth.alpha = 1
        self.sound("cloth")
        self.burst("dust", (cloth.x, 96), 8)
        for k in range(40):
            cloth.angle = 9 * math.cos(k * 0.42) * (1 - k / 40)
            yield
        cloth.angle = 0

    def crowns(self):
        """Whatever he is, he still has his crown on."""
        f = self.form
        if f and not f.gone:
            k = self.crown_
            k.x, k.y, k.z, k.angle, k.alpha, k.scale = f.x, f.y + 1, f.z + self.tall(f) * f.scale - 8, f.angle, f.alpha, f.scale

    def tall(self, f):
        return {"elephant": 120, "piano": 121, "boulder": 100, "ogre_cheese": 90, "candle": 96, "ice_cream": 121, "snowman": 170, "feather": 113, "balloon": 124,
                "big_umbrella": 112, "lion": 128, "dragon": 88, "small_lion": 60}.get(f.picture, 100)

    def works(self, word, place):
        f = self.form
        yield 0.55
        if place == TRAP:
            for _ in range(2):
                self.sound("hull")
                f.wiggle()
                self.burst("dust", (320, FLOOR + 6), 4)
                yield 0.3
            self.trap.picture = "trapdoor_open"
            self.sound("crate")
            if abs(self.cat.x - 320) < 64 and self.stun <= 0:
                # a cat gets off a trapdoor in time
                self.vx, self.vz, self.cat.z, self.stun = 340 if self.cat.x >= 320 else -340, 330, max(1, self.cat.z), 0.2
            self.sound("splash_big")
            for k in range(16):
                f.z -= 3 + k * 1.6
                f.x += (320 - f.x) * 0.2
                f.scale = 1 - k * 0.045
                f.alpha = 1 if k < 10 else (16 - k) / 6
                self.crowns()
                yield
            self.shake(9, 0.5)
            self.burst("dust", (320, FLOOR), 14)
        elif place == FIRE:
            self.sound("burner")
            self.fires[0].shines = 340
            for k in range(44):
                f.scale = 1 - k * 0.019
                f.x += (SPOT[FIRE] - 6 - f.x) * 0.03
                if k % 5 == 0:
                    self.burst("drops", (f.x, FLOOR - 30), 5)
                    self.burst("smoke", (f.x, FLOOR - 60), 2)
                self.crowns()
                yield
            f.alpha = 0
            self.sound("splash")
        else:
            self.sound("blow")
            self.sound("sail")
            for k in range(46):
                q = k / 45
                f.x += (592 - f.x) * 0.06 + 2
                f.z = 118 * q + 14 * math.sin(k * 0.3)
                f.angle += 7
                f.scale = 1 - 0.72 * q
                self.crowns()
                yield
            f.alpha = 0
            self.burst("stars", (598, 130), 6)
        self.beaten += 1
        self.row, self.puzzled = 0, False
        if self.part > 1:
            self.alone += 1
            self.sure[place] += 1
        self.wins((SPOT[place], 150))
        self.learns(word)
        self.sound("page")
        self.clear_form()
        self.mood = "gone"
        yield 0.65
        self.trap.picture = "trapdoor"
        yield from self.comes_back()

    def fails(self, word, place):
        """It only looks funny, and after that he's himself again."""
        f = self.form
        if word in BAD:
            yield from self.roars(word)
        elif word == SMALL:
            f.say("Miaou.", 1.4, big=True)
            self.beaten += 1
            self.wins((f.x, 150))
            self.learns(word)
            self.sound("page")
            way = 1 if f.x > self.cat.x else -1
            while -60 < f.x < 700:
                f.x += way * 4
                f.z = abs(math.sin(self.time * 9)) * 14
                self.crowns()
                yield
            self.clear_form()
            self.mood = "gone"
            yield 1.2
            yield from self.comes_back()
            return
        else:
            f.hop(14, 0.3)
            yield 0.5
            # the first mistake is free, the next two cost one, and whoever only throws around pays two
            self.wrong += 1
            self.sure[place] = 0
            self.puzzled = True                            # the next word comes with a key that shows him where
            self.row += 1
            self.girl.say(WHY[place], 2.6, big=True)
            if self.row > 2:
                # three in a row, so she shuts the book for a moment
                self.row = 0
                self.girl.say("Lis d'abord ! Read first!", 2.6, big=True)
                for p in list(self.pages):
                    self.drop_page(p)
                self.next_page = self.time + 5
            self.loses(0 if self.wrong == 1 else 1 if self.wrong < 4 else 2, (f.x, 150))
            self.sound("wrong")
            yield 1.7
        x = self.form.x
        self.clear_form()
        self.ogre.x, self.ogre.alpha, self.ogre.angle = clamp(x, 90, 560), 1, 0
        self.burst("smoke", (x, FLOOR - 60), 10)
        self.says_it(random.choice(("Ha ha !", "Raté !", "Même pas mal !")), 1.6)
        self.mood, self.timer = "walks", 1.6

    def roars(self, word):
        """A real lion in the hall. He runs after him until it's over."""
        f = self.form
        self.loses(1, (f.x, 150))
        f.say("Grrr !", 1.2, big=True)
        for k in range(200):
            way = 1 if self.cat.x > f.x else -1
            f.flip = way < 0
            f.x += way * 2.6
            f.z = abs(math.sin(k * 0.2)) * 10
            self.crowns()
            if abs(f.x - self.cat.x) < 50 and self.cat.z < 40:
                self.hit(way)
            yield

    def clear_form(self):
        for a in (self.form, self.crown_):
            a.remove()
        self.form = None

    def comes_back(self):
        """Somewhere up those stairs he turns back, and his crown comes down first."""
        o = self.ogre
        k = Actor("small_crown", 148, 262, z=44)
        if abs(self.cat.x - 200) < 115 and self.stun <= 0:
            # he jumps out of the way, or the two of them stand in the same spot
            right = self.cat.x > 150
            self.vx, self.vz, self.cat.z, self.stun = 330 if right else -330, 330, max(1, self.cat.z), 0.45 if right else 0.2
        self.sound("door_open")
        for x, y, high in ((152, 264, 26), (158, 266, 10), (172, 268, 0), (196, FLOOR, 0)):
            yield k.toss(x, y, 0.14, 12, high)
            self.sound("tap")
        k.remove()
        o.x, o.y, o.alpha, o.angle, o.scale = 200, FLOOR, 1, 0, 1
        self.burst("smoke", (200, FLOOR - 70), 14)
        self.sound("cloth")
        o.pop(1.12)
        self.speed = min(142, self.speed + 7)
        self.mood, self.timer = "walks", 2.2

    def walks(self, dt):
        """He comes after him with heavy steps, and every few steps he stamps on the floor."""
        o, far = self.ogre, self.cat.x - self.ogre.x
        near = NEAR * o.scale
        if self.part == 9 and abs(o.x - 320) > 8:
            far, near = 320 - o.x, 6                       # for the letters he stands in the middle, and they hang left and right of him
        elif self.part == 9:
            near = 999
        if abs(far) > 6 and self.mood == "walks":
            o.flip = far > 0
        self.timer -= dt
        if self.part in (2, 3) and (not self.alone or self.has and self.alone < 2 + 2 * self.easy) or self.letters and (self.easy or self.spelled < 3):
            self.timer = max(self.timer, 0.9)              # one thing at a time: he stays calm until you know how this goes
        if self.mood == "walks":
            if abs(far) > near:
                self.steps("walk", True)
                o.x += math.copysign(self.speed * dt, far)
                if int(self.time * 2.1) != int((self.time - dt) * 2.1):
                    self.sound("ogre_walk")
            elif abs(far) < 84 and self.part < 9 and 110 < o.x < 530:
                # he steps back to get a look at him, so nobody stands in front of his belly
                self.steps("walk", True)
                o.x -= math.copysign(75 * dt, far)
            else:
                self.steps(None)
            # as long as he learns where the words go he only walks, and from then on he stamps
            if self.timer <= 0 and self.part == 3 and self.acts % 2 == 0:
                self.acts += 1
                self.run(self.sneezes())
            elif self.timer <= 0 and self.part > 0 and not self.lesson:
                self.acts += self.part == 3
                self.mood, self.timer = "winds", WINDS
                o.play("stamp", seconds=WINDS / 0.7, at=7, do=self.stamps)

    def sneezes(self):
        """He can't stand cats. It comes at the height of his head, so he has to get down."""
        o, way, first = self.ogre, 1 if self.cat.x > self.ogre.x else -1, not self.stamped_high
        self.mood, self.stamped_high = "sneezes", self.stamped_high + 1
        self.steps(None)
        self.says_it("Ah... ah...", 1)
        long = 74 if first else 58
        for k in range(long):
            if self.mood != "sneezes":
                o.angle = 0
                return
            o.angle = -9 * way * k / long
            yield
        way = 1 if self.cat.x > o.x else -1
        self.says_it("Atchoum !", 1.1)
        self.sound("sneeze")
        self.shake(6, 0.35)
        self.stamped += 1
        w = Actor(None, o.x + 34 * way, FLOOR + 6, way=way, size=1, n=self.stamped, high=True)
        w.puffs = [Actor(kind, w.x, FLOOR + 7, shadow=False, back=n * 15, up=46 + 13 * (n % 3)) for n, kind in enumerate(("puff-big", "puff", "puff-big", "puff", "puff-gone", "puff-gone"))]
        self.waves.append(w)
        for k in range(24):
            o.angle = 11 * way * (1 - k / 24)
            self.lamp_.swings = 1.2 + 6 * (1 - k / 24)
            yield
        o.angle = 0
        if self.mood == "sneezes":
            self.mood, self.timer = "walks", 3.8
            if first:
                self.says_it("Ça sent le chat !", 1.6)

    def stamps(self):
        if self.mood != "winds":
            return
        o, way = self.ogre, 1 if self.cat.x > self.ogre.x else -1
        o.thump(round(7 * o.scale))
        self.sound("ogre_step")
        self.mood, self.timer = "walks", 4.4 if self.part < 3 else 3.6
        self.wave(o.x + 26 * way * o.scale, way, o.scale)

    def wave(self, x, way, size=1):
        """Dust and stones that run along the floor. A small ogre only makes a small one."""
        self.stamped += 1
        w = Actor(None, x, FLOOR + 6, way=way, size=size, n=self.stamped, high=False)
        w.puffs = [Actor("puff-big", x, FLOOR + 6 + n % 2, shadow=False, back=n * 13) for n in range(4)]
        self.waves.append(w)

    def hit(self, way):
        """It knocks him over, and whatever he was holding is gone."""
        if self.stun > 0 or self.time < getattr(self, "safe", 0):
            return
        self.stun, self.safe = 0.7, self.time + 1.8
        self.knocks += 1
        self.timer = max(self.timer, 5 + self.easy + min(5, 1.5 * self.knocks))          # and then he gets some time to do his thing, more every time
        self.vx, self.vz = 190 * way, 200
        self.sound("knock")
        self.cat.flash("#ffffff")
        self.shake(5, 0.25)
        if self.has:
            # the page flies out of his paws and hangs there, so he can jump for it again
            word, self.has, self.held_page.alpha = self.has, None, 0
            x = clamp(self.cat.x + 50 * way, 130, 510)
            for p in list(self.pages):
                if abs(p.x - x) < 170:
                    self.burst("sparks", (p.x, p.y - 26), 6)
                    self.drop_page(p)
            self.page(word, x, low=84)

    # ---- him

    def wakes(self):
        if self.part == 0 and self.clock is None and not self.over:
            self.clock = Boots.clock

    def press(self, key):
        if self.outdoors:
            return
        self.wakes()
        if key == "up":
            self.jump()
        if key == "space":
            if self.hunting:
                self.run(self.throws_hat())
            elif self.table:
                self.did.add("space")
            else:
                self.throw()

    def on_him(self, x, y):
        """Is that the cat, or the plate over his head?"""
        c, tip = self.cat, self.tip
        return abs(x - c.x) < 40 and -84 < y - c.y + c.z < 8 or tip.text and abs(x - tip.x) < 74 and abs(y - tip.y) < 20

    def does_it(self):
        """A click on him or on his plate does what the plate says."""
        key = self.tip.text[1:].partition("]")[0]
        if key == "space":
            self.throw()
        elif key == "up" or not key and not self.has:
            self.jump()
        elif key in ("left", "right") and self.has:
            self.leads = self.goes_for(BOOK[self.has][1])
        elif key in ("left", "right"):
            some = [w for w in self.letters if w.says_ == MOUSE[self.spelled]] if self.letters else [p for p in self.pages if 80 < p.x < 600 and p.word not in BAD]
            self.wants_ = min(some, key=lambda p: abs(p.x - self.cat.x)) if some else None

    def click(self, x, y, thing):
        if self.outdoors:
            return
        self.wakes()
        self.leads = None
        if self.hunting:
            self.run(self.throws_hat())
        elif self.on_him(x, y) and (not self.table or "[up]" in self.tip.text):
            self.does_it()
        elif self.table:
            if y < 186:
                self.jump()
        elif self.has and abs(x - (self.form or self.ogre).x) < 90 and y < 262:
            self.throw()
        elif any(abs(w.x - self.cat.x) < 190 and not w.high for w in self.waves):
            self.jump()                                    # the dust is almost here, so every click is a jump
        elif y < 215:
            # a click on a page that's far away takes him there, and then he jumps for it
            far = [p for p in self.pages + self.letters if abs(p.x - x) < (90 if p in self.pages else 34) and abs(p.x - self.cat.x) > 50]
            self.wants_ = far[0] if far and not self.has else None
            if not self.wants_:
                self.jump()

    def jump(self):
        if self.rests:
            return
        if self.cat.z <= 0 and self.stun <= 0:
            self.vz, self.cat.z, self.early = 470, 1, 0
            self.sound("tap")
        elif self.vz < 0 and self.cat.z < 46:
            self.early = self.time + 0.16                  # he pressed it a moment too soon, and it still counts

    def steps(self, what, again=False):
        """His painted moves, when they're there."""
        if self.ogre.playing != what:
            if what:
                self.ogre.play(what, again=again)
            else:
                self.ogre.stop()

    def moves_him(self, dt):
        c = self.cat
        self.stun = max(0, self.stun - dt)
        way = self.held("right") - self.held("left")
        if self.part == 0 and self.clock:
            self.tries += dt
            if self.tries < 25:
                self.clock = Boots.clock                   # and it stands until he can catch and throw
        if self.lesson and self.clock:
            # somebody slow doesn't lose his time while he learns it
            self.waited += dt
            if self.waited < 6:
                self.stood = self.clock
            elif self.waited < 18:
                self.clock = self.stood
        if self.wants_ and (way or self.has or self.wants_.gone):
            self.wants_ = None
        if way or not self.has or self.leads and abs(self.leads - c.x) < 6:
            self.leads = None
        if self.leads:
            self.goal_x = self.leads
        elif self.wants_:
            self.goal_x = self.wants_.x
            if abs(self.goal_x - c.x) < 34:
                self.wants_ = None
                self.jump()
        elif way or self.mouse is None:
            self.goal_x = None
        elif self.mouse_moved or self.mouse_down:
            self.goal_x = self.mouse[0]
        if self.goal_x is not None and not way:
            way = clamp((self.goal_x - c.x) / 18, -1, 1) if abs(self.goal_x - c.x) > 5 else 0
        low = self.mouse_down and self.mouse and (self.mouse[1] > 256 and abs(self.mouse[0] - c.x) < 70 or "[down]" in self.tip.text and self.on_him(*self.mouse))      # with the mouse he gets down when it's held at his feet
        self.down = (self.held("down") or low) and c.z <= 0 and self.stun <= 0
        if self.stun <= 0:
            self.vx += ((0 if self.down else way * 218 * self.looks_up()) - self.vx) * min(1, dt * 14)
        c.x = clamp(c.x + self.vx * dt, 34, LAST)
        if c.z > 0:
            c.z += self.vz * dt
            self.vz -= 1050 * dt
            if c.z <= 0:
                c.z, self.vz = 0, 0
                self.burst("dust", (c.x, FLOOR + 6), 2)
                if self.early > self.time:
                    self.jump()
        if abs(way) > 0.2 and self.stun <= 0:
            c.flip = way < 0
        c.angle = -20 * (1 if self.vx > 0 else -1) if self.stun > 0.2 else 0
        want = "duck" if self.down else None if self.stun > 0 else "jump" if c.z > 6 else "run" if abs(self.vx) > 60 else None
        if want != self.does and not (c.playing == "throw" and want != "duck"):
            self.does = want
            if want:
                c.play(want, again=want == "run", stay=want != "run", seconds={"run": 0.6, "jump": 0.5, "duck": 0.25}[want])
            elif c.playing:
                c.stop()

    def looks_up(self):
        """Under a page he could catch, or under the right letter, he gets slower, so nobody runs past it all the time."""
        if self.letters:
            return 0.5 if any(w.says_ == MOUSE[self.spelled] and abs(w.x - self.cat.x) < 76 for w in self.letters) else 1
        return 0.55 if not self.has and any(p.word not in BAD and abs(p.x - self.cat.x) < 84 for p in self.pages) else 1

    def update(self, dt):
        if self.table:
            return self.on_table(dt)
        if self.outdoors:
            return self.on_the_path(dt)
        self.moves_him(dt)
        if self.mood in ("walks", "winds"):
            self.walks(dt)
        self.blow(dt)
        for w in list(self.waves):
            w.x += w.way * (300 if w.high else RUNS) * (1 - 0.1 * self.easy) * dt
            for n, q in enumerate(w.puffs):
                if w.high:
                    q.x, q.z, q.scale, q.angle = w.x - w.way * q.back, q.up + 6 * math.sin(self.time * 11 + n), 1.5 - n * 0.1, w.x * 2
                else:
                    q.x, q.z, q.scale = w.x - w.way * q.back * w.size, 5 * abs(math.sin(self.time * 13 + n)), (1.7 - n * 0.28) * max(0.55, w.size)
            if abs(w.x - self.cat.x) < 24:
                if w.high and self.cat.z < 84 and not self.down or not w.high and self.cat.z < 16:
                    self.hit(w.way)
            if not -20 < w.x < 660:
                for q in w.puffs:
                    q.remove()
                w.remove()
                self.waves.remove(w)
        if self.has:
            h = self.held_page
            h.comes = max(0, h.comes - dt * 5)
            h.x, h.z, h.alpha = self.cat.x, self.cat.z + 98 + 26 * h.comes, 1
        self.shows_the_place()
        self.fires[0].shines += (210 + 12 * math.sin(self.time * 13) - self.fires[0].shines) * min(1, dt * 3)
        for n in (2, 3, 4):                                # a candle never burns the same way twice
            if self.fires[n].shines:
                self.fires[n].shines = (130, 130, 70)[n - 2] + 5 * math.sin(self.time * (9 + n * 2.3)) + 3 * math.sin(self.time * 23 + n)
        self.flame.flip = int(self.time * 7) % 2 == 1
        self.flame.scale = 1 + 0.05 * math.sin(self.time * 11) + 0.4 * clamp((self.fires[0].shines - 225) / 60, 0, 1)
        self.torch.flip = int(self.time * 6) % 2 == 1
        self.flash.alpha = max(0, self.flash.alpha - dt * 4)
        for h in self.hides:
            # they go down when he stamps or comes close, and jump up when he's gone
            scared = self.mood in ("winds", "sneezes") or self.ogre.alpha and abs(h.x - self.ogre.x) < 100
            want = -9 if scared else 7 + 9 * abs(math.sin(self.time * 8 + h.n)) if self.mood == "gone" else 0
            h.low += (want - h.low) * min(1, dt * 12)
            h.y = LOW - h.low
        self.tells()

    def tells(self):
        """The line on top always says the one thing that's next, and the key for it hangs over his head."""
        place = BOOK[self.has][1] if self.has else None
        there = self.mood in AWAKE and (place is None or self.where() == place)
        for w in self.good_for:
            w.alpha = 1 if self.has and self.part in (1, 2, 3) and (w.y > 290 or abs(w.x - self.cat.x) > 120) else 0      # and it makes room for his key
        self.helps(place, there)
        if self.lesson:
            self.shows_way(place if self.has and not there else None)
            if self.has:
                return self.call("Now throw it at him!" if there else "Run to the %s! He's behind you." % place, "The fire melts a cheese." if place == FIRE else "The wind takes a feather.")
        if self.has and self.part > 1:
            self.call(self.has)
        elif self.top[0]:
            self.call(self.top[0], self.top[1])

    def helps(self, place, there):
        """The key he needs next. When he knows a place it stays away, and it comes back after a mistake or when he takes too long."""
        c, o, tip = self.cat, self.ogre, self.tip
        tip.aside = 0, -20 if self.has else 0
        if self.stun > 0:
            return tip.show()
        high = [w for w in self.waves if w.high and -20 < (c.x - w.x) * w.way]
        if high or self.mood == "sneezes":
            return tip.show("down", "Duck", bool(high))
        low = [(c.x - w.x) * w.way for w in self.waves if not w.high and 0 < (c.x - w.x) * w.way < 400]
        if low or self.mood == "winds":
            return tip.show("up", "Jump", bool(low) and min(low) < 165)
        if c.z > 20 and not self.has:
            return tip.show()                              # in the air it would hang on the pages
        if self.letters:
            tip.aside = 78 if c.x < 420 else -78, 52         # beside him, over him hang the letters
            # which letter is next, and where it hangs
            far = min([w.x - c.x for w in self.letters if w.says_ == MOUSE[self.spelled]] or [0], key=abs)
            return tip.show("up", "Jump") if abs(far) < 54 else tip.show("right" if far > 0 else "left", "To the " + MOUSE[self.spelled])
        late = self.time - self.hold_at > 2.5
        if self.has:
            if c.z > 46:
                return tip.show()                          # up there it would hang on the line on top
            if self.part == 0 or place is None:
                return tip.show("space", "Throw it")
            if not (self.lesson or self.easy or self.puzzled or late or self.part == 2 and not self.sure[place]):
                return tip.show()
            goal = self.goes_for(place)
            if there or abs(goal - c.x) < 24:
                return tip.show("space", "Throw it", there)
            return tip.show("right" if goal > c.x else "left", THERE[place])
        some = [p.x - c.x for p in self.pages if 80 < p.x < 600 and p.word not in BAD]
        if some and (self.part == 0 or self.lesson or self.easy or late or self.catches < 8):
            far = min(some, key=abs)
            return tip.show("up", "Jump") if abs(far) < 76 else tip.show("right" if far > 0 else "left", "To the page")
        tip.show()

    def goes_for(self, place):
        """Where the cat has to stand so that the ogre ends up in this place."""
        return {FIRE: 60, WINDOW: 540, TRAP: 320 + (NEAR if self.ogre.x < 320 else -NEAR)}[place]

    def shows_way(self, place):
        """An arrow over the place he has to lead him to."""
        if place != self.shown:
            self.shown = place
            self.point(self.marks[place] if place else None)

    def shows_the_place(self):
        """When he stands where something could happen, you see it: the fire goes up, the boards glow, the wind blows in."""
        here = self.where() if self.ogre.alpha and self.mood in AWAKE else None
        if here != self.here:
            self.here = here
            self.trap.lit = here == TRAP
            if here == TRAP:
                self.sound("hull")
        if here == FIRE:
            self.fires[0].shines = max(self.fires[0].shines, 262)
        elif here == WINDOW:
            self.flash.alpha = max(self.flash.alpha, 0.35)

    # ---- the mouse

    def impossible(self):
        """The cat says he can't do it, and he falls for it. With every letter he gets a bit smaller, and so does his voice."""
        self.part = 9
        yield self.until(lambda: self.mood == "walks", 6)
        for p in list(self.pages):
            self.drop_page(p)
        self.has, self.wants_, self.held_page.alpha, self.timer = None, None, 0, 7 + 2 * self.easy
        self.top = ("Spell mouse in French: S, O, U, R, I, S", None)
        self.cat.say("Une souris ? Impossible !", 2, big=True)
        yield 1.9
        self.says_it("Impossible ? Vous allez voir !", 1.9)
        yield 1.3
        self.spelled = self.slips = 0
        self.slots = [Actor("letter_" + MOUSE[n], 194 + n * 50, 114, layer="screen", shadow=False, alpha=0.16) for n in range(6)]
        # they hang all over the hall, and the next one is never right beside the last one
        for _ in range(60):
            homes = shuffled(HOMES)
            steps = [abs(homes[n] - homes[n - 1]) for n in range(1, 6)]
            if min(steps) > 100 and 820 < sum(steps) < 1500 - 150 * self.easy:
                break
        for k, x in enumerate(homes):
            self.letters.append(Actor("letter_" + MOUSE[k], x, 178, layer="air", shadow=False, k=k, says_=MOUSE[k], home=x))
            self.burst("sparks", (x, 150), 5)
            self.sound("paper")
            yield 0.07
        end = self.time + 18 + 2 * self.easy
        while self.spelled < 6 and self.time < end:
            for w in list(self.letters):
                t = self.time * 1.7 + w.k * 1.9
                w.tint = None if w.says_ == MOUSE[self.spelled] else "#8d8496"      # the next one is the bright one
                w.x, w.y, w.angle = w.home + 7 * math.sin(t * 0.6), 178 + 7 * math.sin(t), 5 * math.sin(t * 1.3)
            # the bright one is easy to reach, and whoever gets it doesn't pay for the one right next to it
            near = [w for w in self.letters if abs(w.x - self.cat.x) < (36 if w.tint else 62) and self.cat.z + 92 > FLOOR - w.y + 12]
            for w in [w for w in near if not w.tint][:1] or near:
                was = self.spelled
                self.takes(w)
                if self.spelled > was:
                    for other in near:
                        other.no = self.time + 0.7         # he's still up there
            yield
        if self.spelled >= 3 and self.slips < 4:
            self.wins((self.cat.x, 180))                   # half the word is worth something too
            yield 0.3
        if self.spelled == 6 and self.slips < 6:
            self.beaten += 1
            self.wins((self.cat.x, 180))
        for w in self.letters:
            w.remove()
        self.letters = []
        for s in self.slots:
            s.alpha = 1
        self.clock = None
        yield 0.5
        for s in self.slots:
            s.glide(self.ogre.x, 190, 0.4)
        yield 0.45
        for s in self.slots:
            s.remove()
        self.mood = "gone"
        self.ogre.alpha = 0
        self.burst("smoke", (self.ogre.x, FLOOR - 70), 18)
        self.shake(8, 0.5)
        self.sound("cloth")
        # there he goes, up onto his own table
        m = Actor("mouse", self.ogre.x, FLOOR + 4)
        m.attach(Actor("small_crown", scale=0.6), 9, -23)
        m.say("Hihi !", 1.2, big=True)
        self.shows_mouse(m)
        yield 0.9
        self.sound("runners")
        for k in range(50):
            m.x, m.z = m.x + 7, 7 * abs(math.sin(k * 0.5))
            yield
        m.remove()

    def takes(self, w):
        """A letter is only right when it's the next one."""
        if w.says_ == MOUSE[self.spelled]:
            slot, o = self.slots[self.spelled], self.ogre
            slot.alpha = 1
            slot.pop(1.5)
            self.spelled += 1
            self.sound("card")
            self.burst("stars", (w.x, w.y - 16), 5)
            w.remove()
            self.letters.remove(w)
            if self.spelled < 6:
                o.grow(1 - 0.125 * self.spelled, 0.3)
                self.burst("smoke", (o.x, FLOOR - 90 * o.scale), 6)
                if self.spelled in (2, 4):
                    self.says_it("Hé !" if self.spelled == 2 else "Oh non !", 1.2)
        elif self.time > getattr(w, "no", 0):
            w.no = self.time + 1
            self.slips += 1
            w.wiggle()
            self.sound("deny")

    def shows_mouse(self, m):
        m.flip = False

    def time_up(self):
        """The mouse doesn't care what time it is."""
        self.clock = None
        if self.part == 0:
            self.finish("Fin", "The ogre still has his castle.")

    def demo(self):
        yield 4.4
        yield self.tap("up")
        yield 1
        yield self.tap("space")
        yield 3
