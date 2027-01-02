"""The first part of AP Research. It's dark in the old library, everybody has a lantern, and whoever sees the clipboard coming runs."""
import math
import random

from minigame import Actor, Game, KeyPlate, Words, chance, clamp, people, pick, pictures, shuffled

GRADES = ("9th", "10th", "11th", "12th")
NUMBERS = ("9", "10", "11", "12")
# whole=True, or the soft edge of a light gets cut off and it's a box
for n in NUMBERS:
    pictures("light_%s.png" % n, 100, 58, "light_" + n, whole=True)
    for kind in ("wall_", "wall_dark_", "lamp_", "dark_"):
        pictures(kind + n + ".png", 64, 64, kind + n, whole=True)
pictures("glow_hall.png", 440, 440, "glow_hall", whole=True)
pictures("shade_thor.png", 256, 256, "shade_thor", whole=True)
# what he wants to know, and how many out of a hundred in each grade say yes
QUESTIONS = [
    (("Do people walk", "faster to lunch?"), "Do you walk faster to lunch?", (90, 80, 50, 20)),
    (("Does everybody get stuck", "on the black stairs?"), "Do you get stuck on the black stairs?", (90, 90, 80, 80)),
    (("Does anybody read", "the posters in the hall?"), "Do you read the posters?", (80, 50, 20, 10)),
]
EXCUSES = ("I'm late!", "I have a test!", "My shoe!", "Not today!", "I can't hear you!", "I have to go!")
STUDENTS = people("boy-sweater boy-hoodie girl-braids boy-red-hair girl-headscarf boy-backpack girl-curls boy-knit-hat boy-black-hoodie boy-teal-sweater "
                  "boy-gray-jersey girl-goggles girl-red-braids boy-green-hoodie girl-black-headscarf boy-teal-shirt girl-blond-curls boy-teal-hat")
SENIOR = people("boy-letterman")[0]
FAST, REACH = 190, 60
WALKS = ("up", "down", "left", "right", "w", "a", "s", "d", "shift")          # keys that don't make any noise
LANES = (222, 254, 288)
AHEAD, SPOT, SEEN, HIDES = 42, (46, 27), 0.7, 5         # how far in front of them the light is, how big, and when they've seen him
RAILS, RAIL_FOOT = (126, 157, 188, 219), 134             # where the four rows of lanterns hang on the wall, over everybody's head
CANDLES = (80, 114, 242, 404, 558)


class Somebody:
    """One of them with a lantern. look is which way the light goes."""

    def __init__(self, picture, grade, x, y, way, speed):
        self.picture, self.grade, self.way, self.look, self.speed = picture, grade, way, way, speed
        self.stops, self.seen, self.state, self.t, self.pair, self.music = 0, 0, "walks", random.uniform(0, 2), None, False
        self.body = Actor(picture, x, y, face="east" if way > 0 else "west")
        self.lamp = Actor("hand_" + NUMBERS[grade], x + 16 * way, y + 1, z=16, shadow=False, shines=50)
        self.light = Actor("light_" + NUMBERS[grade], x + AHEAD * way, y + 27, layer="floor", shadow=False, shines=46)
        self.number = Actor("num_" + NUMBERS[grade], x + AHEAD * way, 900, layer="floor", shadow=False, z=900 - y - 7)      # over every light

    def leaves(self):
        for one in (self.body, self.lamp, self.light, self.number):
            one.remove()


class Library(Game):
    scene = "stage"
    bounds = (48, 206, 592, 296)                         # the dark bookcases on both sides never hide him
    darkness = 0.42

    def start(self):
        self.part, self.asked, self.yes, self.no, self.rows, self.ran = "picks", [0, 0, 0, 0], 0, 0, 0, 0
        self.crowd, self.waiting, self.names, self.wall, self.stuff = [], [], [], [], []
        self.up = self.still = self.age = 0
        self.question = self.table = None
        self.both, self.was = 0, (230, 266)
        self.place = self.ground("library_fall")
        self.thor = self.player(230, 266, speed=FAST)      # between two of the books, so he covers no question
        self.tip = KeyPlate(who=self.thor)
        self.board = Actor("has_clipboard", scale=0.6, shadow=False, alpha=0)
        self.book = Actor("hide_book", shadow=False, alpha=0)
        self.thor.attach(self.board, 0, -66)
        self.thor.attach(self.book, 2, -20)
        self.shade = Actor("shade_thor", 330, -50, layer="floor", shadow=False, alpha=0, z=-50 - 205)
        self.behind = Actor("glow_hall", 320, -61, layer="floor", z=-61 - 330, alpha=0, shadow=False)     # the light his shadow stands in
        self.furnish()

    def ground(self, name):
        """A place to be in, under everybody."""
        return Actor(name, 320, -100, layer="floor", z=-442, shadow=False)

    def here(self, thing):
        """Everything that's gone when the next part starts."""
        self.stuff.append(thing)
        return thing

    def furnish(self):
        for x in CANDLES:
            self.here(Actor(None, x, 99, shines=44))
        self.here(Actor(None, 482, 150, shines=74))
        self.here(Actor("his_desk", 64, 228, shadow=False, shines=52))
        self.here(Actor("low_case_1", 590, 226, shadow=False))
        for i, x in enumerate((-6, 646)):
            self.here(Actor("case_%d" % (i + 1), x, 340, layer="air", tint="#2c2638", shadow=False))
        for i, x in enumerate(RAILS):
            self.here(Actor("plate_" + NUMBERS[i], x, -80, layer="floor", z=-80 - RAIL_FOOT - 17, shadow=False, shines=20))

    # ---- which question it is

    def choose(self):
        self.call("Walk to the question you want to ask")
        books = []
        for i, x in enumerate((130, 330, 530)):
            book = Actor("open_book", x, 290, shadow=False, shines=54, n=i)
            words = [Words(row, x, 203 + 17 * k, plate=True, color="#fff2cf", layer="air") for k, row in enumerate(QUESTIONS[i][0])]
            books.append((book, words))
        t = 0
        while self.question is None:
            t += self.dt
            for book, _ in books:
                far = abs(book.x - self.thor.x) + abs(book.y - 14 - self.thor.y) * 1.2
                if far < 40 or t > 7 and book is min(books, key=lambda b: abs(b[0].x - self.thor.x))[0]:
                    self.question = book.n
            near = min(books, key=lambda b: abs(b[0].x - self.thor.x) + (b[0].n == 0))[0]
            if abs(near.x - self.thor.x) > 75:
                self.leads(near.x, self.thor.y, "Walk")
            else:
                self.tip.show()                          # or it lies on the question
            yield
        self.tip.show()
        for book, words in books:
            for word in words:
                word.remove()
            if book.n != self.question:
                book.remove()
            else:
                mine = book
        self.sound("book_close")
        self.good(self.thor, 10)
        mine.fly_into(self.thor, 0.4)
        yield 0.5

    def leads(self, x, y, word):
        """The arrow key that brings him closer hangs over his head."""
        dx, dy = x - self.thor.x, y - self.thor.y + self.thor.z
        self.tip.who, self.tip.aside = self.thor, (0, 0)
        self.tip.show(("right" if dx > 0 else "left") if abs(dx) > abs(dy) else "down" if dy > 0 else "up", word)

    def can_ask(self, who):
        """Space hangs over whoever he can ask right now."""
        self.tip.who, self.tip.aside = who.body, (0, 0)
        self.tip.show("space", "Ask", now=self.rows == 0)        # whoever had one of every grade knows it

    def first_one(self):
        """One big senior all alone, who looks the other way. The arrow stands behind his back, and the key he needs hangs over one of them."""
        if self.shows:                                   # behind the start sign it's only the three from demo()
            yield 99
        who = Somebody(SENIOR, 3, 470, 254, 1, 0)
        who.state = "stands"
        self.crowd.append(who)
        there = Actor(None, who.body.x - 38, who.body.y + 6)
        self.part, t, was = "learns", 0, None
        while who.state != "asked" and t < 12:
            t += self.dt
            now = "light" if self.sees(who) else "there" if self.near(who) else "far"
            if now != was:
                was = now
                self.call(*{"light": ("Get out of his light", "walk to his back"), "there": ("Now press Space", "he can't see you here"),
                            "far": ("Walk to his back", "where the arrow is")}[now])
                self.point(None if now == "there" else there)    # it stands where he stands then
            if now == "there" and who.state == "stands":
                self.can_ask(who)
            elif who.state == "stands":
                self.leads(there.x, there.y, "Walk")
            yield
        if who.state != "asked":
            self.asks([who])
        self.call(None)
        self.point()
        self.tip.show()
        there.remove()
        yield 2.3

    def demo(self):
        """Behind the start sign he sneaks up behind two of them, and their lanterns fly to his wall."""
        self.part, self.question, self.shows = "asks", 0, True
        for name, grade, x, y in zip(pick(list(STUDENTS), 3), (1, 3, 0), (170, 250, 200), (256, 282, 232)):
            who = Somebody(name, grade, x, y, 1, 44)
            who.state = "walks"
            self.crowd.append(who)
            self.thor.x, self.thor.y = x - 130, y + 3
            yield self.hold("right", 0.62)
            yield 0.15
            yield self.tap("space")
            yield 2.6

    # ---- a round

    def asking(self):
        yield from self.choose()
        yield from self.first_one()
        self.part = "asks"
        self.tells()
        self.waiting = [0, 0.2, 0.7, 1.4, 2.2]
        yield 11.5 + self.lost_rounds
        self.season("library_winter")
        self.waiting.append(0.5)
        yield 11.5 + self.lost_rounds
        self.season("library_april")
        yield from self.friends()
        yield from self.last_ones()
        if 1 not in self._done:                        # the library's closed
            self.out_of_reach(1)

    def last_ones(self):
        """Whoever has three of the four grades gets one more chance, and after a lost round two are enough for that. The library closes, and the ones he still needs walk out slowly."""
        if sum(1 for n in self.asked if n) not in range(max(1, 3 - self.lost_rounds), 4):
            return
        self.closing, self.waiting = True, [0, 1.2]
        self.tells()
        t = 0
        while t < 9 and not all(self.asked):
            yield 0.1
            t += 0.1
        if all(self.asked):
            yield 1.6
        self.closing = False

    def season(self, name):
        """A new view out of the window, and it gets a little colder or wetter."""
        new = self.ground(name)
        new.alpha = 0
        old, self.place = self.place, new
        new.y = -99
        new.z = -441

        def comes():
            for k in range(40):
                new.alpha = (k + 1) / 40
                yield
            old.remove()
            new.y, new.z = -100, -442
        self.run(comes())
        self.sound("page")

    def tells(self):
        need = [GRADES[i] for i in range(4) if not self.asked[i]]
        self.call("Keep going, ask as many as you can" if not need else "The library closes soon!" if self.closing else "Ask people from every grade",
                  "you still need %s grade" % (need[0] if len(need) == 1 else ", ".join(need[:-1]) + " and " + need[-1]) if need else "%d so far" % sum(self.asked))

    def wanted(self):
        """The grade he has the fewest of comes four out of five times, and shortly before the library closes only the ones he still needs."""
        if self.closing:
            return random.choice([g for g in range(4) if not self.asked[g]] or [0, 1, 2, 3])
        if 0 in self.asked or chance(0.8):
            there = [sum(1 for w in self.crowd if w.grade == g and w.state == "walks") for g in range(4)]
            return min(range(4), key=lambda g: (self.asked[g] + there[g], random.random()))
        return random.randrange(4)

    def comes(self, pair=None):
        if len(self.names) < 3:
            self.names = [n for n in shuffled(STUDENTS) if n not in [w.picture for w in self.crowd]]
        way = pair.way if pair else random.choice((-1, 1))
        x = -30 if way > 0 else 670
        if pair:                                         # two friends walk next to each other, and the one further back is a step ahead, so you see both numbers
            y = LANES[1] if pair.body.y != LANES[1] else random.choice((LANES[0], LANES[2]))
            x = pair.body.x + (14 if y < pair.body.y else -14) * way
        else:
            busy = [w.body.y for w in self.crowd if w.state == "walks"]
            y = min(shuffled(LANES), key=busy.count)
        who = Somebody(self.names.pop(), self.wanted(), x, y, way, pair.speed if pair else 40 if self.closing else random.uniform(44, 64))
        who.pair = pair
        who.music = self.yes + self.no > 4 and not self.pizza and pair is None
        if who.music:
            self.pizza = True
            who.phones = Actor("notes", shadow=False)
            who.body.attach(who.phones, 0, -74)
        self.crowd.append(who)
        return who

    pizza = laughing = shows = closing = False
    noise = hush = shouts = 0
    group = ()

    def sees(self, who, x=None, y=None):
        if self.laughing and who in self.group:          # eyes shut
            return False
        a, b = who.body.x + AHEAD * who.look, who.body.y
        x, y = self.thor.x if x is None else x, self.thor.y if y is None else y
        return ((x - a) / SPOT[0]) ** 2 + ((y - b) / SPOT[1]) ** 2 < 1

    def near(self, who):
        if not 44 < who.body.x < 596:                    # still half behind the dark bookcase
            return False
        dx, dy = who.body.x - self.thor.x, (who.body.y - self.thor.y) * 1.4
        return dx * dx + dy * dy < (REACH + 8 * self.lost_rounds) ** 2

    # ---- Space

    def press(self, key):
        if key in ("space", "enter"):
            self.shows_it()
        elif key not in WALKS:
            self.loud(1)

    def click(self, x, y, thing):
        if any(abs(w.body.x - x) < 34 and -8 < w.body.y - y < 84 and self.near(w) for w in self.crowd if w.state in ("walks", "stands")):
            self.me.stop()
            self.shows_it()

    def shows_it(self):
        """The clipboard shoots up, and so does his shadow on the wall."""
        if self.part not in ("asks", "learns", "table") or self.up > 0:
            if self.up > 0:
                self.loud(0.8)                           # once too often is nothing, but not all the time
            return
        if self.part == "asks" and self.noise > 0.6:     # whoever is hitting all the keys gets no answer with them
            self.loud(1)
            return
        self.up = 0.5
        self.board.alpha, self.book.alpha = 1, 0
        self.shade.x, self.shade.alpha = clamp(self.thor.x, 130, 510), 0.85
        self.behind.x, self.behind.alpha = self.shade.x, 0.85
        self.sound("whoosh")
        there = [w for w in self.crowd if w.state in ("walks", "stands")]
        hit = [w for w in there if self.near(w) and not self.sees(w) and (self.laughing or w not in self.group)]     # the four only when they laugh
        if self.laughing and any(w in self.group for w in hit):
            hit = [w for w in there if w in self.group or w in hit]
        full = [w for w in hit if w not in self.group and self.asked[w.grade] > min(self.asked) + 2 and self.part == "asks"]
        for who in full:
            self.float("You have enough from %s grade" % GRADES[who.grade], (who.body.x, who.body.y - 74))
        fine = [w for w in hit if w not in full]
        if fine:
            self.asks(fine)
        elif not full:
            self.thor.say("Got two minutes?", 0.8)
            for who in there if self.part == "learns" else ():
                if self.sees(who):                       # right in his light, and he only laughs about it
                    self.after(0.5, who.body.say, "I can see you!", 1.6)
                    self.after(0.5, who.body.hop, 10, 0.25)
            self.up = 0.9                                # and there he stands with his clipboard in the air
            if self.loud(1):
                return
        for who in there:                                # whoever looks at it from the front is gone
            if who not in hit and self.part != "learns" and abs(who.body.x - self.thor.x) < 190 and (self.thor.x - who.body.x) * who.look > 0 \
                    and abs(who.body.y - self.thor.y) < 75 and not self.laughing:
                self.runs_off(who)

    def loud(self, much):
        """It's still a library. Whoever keeps on yelling at nobody or rattles with all the keys is alone pretty soon."""
        self.noise += much
        if self.noise < 1.6 or self.part != "asks":
            return False
        self.shouts += 1
        self.noise, self.hush = 0.9, 2 + self.shouts       # and for three seconds nobody wants to come in, and then for four
        for who in self.crowd:
            if who.state in ("walks", "stands"):
                self.runs_off(who, "Shhh!")
        return True

    def first_ask(self, who):
        """The first time he says it before anybody screams, and next to the senior's face."""
        side = -1 if who.body.x >= self.thor.x else 1
        words = Words("Got two minutes?", clamp(self.thor.x + 42 * side, 70, 570), self.thor.y - 62, plate=True, color="#fff2cf", layer="air")
        who.state, who.t = "asked", 0
        yield 0.7
        words.remove()
        self.scares([who])

    def asks(self, them):
        if self.part == "learns":
            self.run(self.first_ask(them[0]))
        else:
            self.scares(them)

    def scares(self, them):
        self.sound("gasp")
        self.freeze(0.06)
        self.shake(3, 0.2)
        if len(them) > 1:
            self.both += 1
            self.float("Both at once!" if len(them) == 2 else "All of them!", (self.thor.x, self.thor.y - 96), "good")
        for i, who in enumerate(them):
            who.state, who.t = "asked", 0
            self.run(self.answers(who, 30 if len(them) > 1 else 20, i))

    def answers(self, who, points, i):
        """AAAH! ... Oh. Okay. Then the face pops up, and the lantern flies to the wall."""
        body = who.body
        first = min(self.asked)
        said = random.random() * 100 < QUESTIONS[self.question][2][who.grade]
        if self.yes + self.no >= 5 and not self.no:
            said = False
        if who.music:
            said = False
        refuses = self.part == "asks" and not who.music and self.asked[who.grade] > 0 and chance(0.1)      # never the only one he could get
        body.say("AAAAAAH!" if who.speed == 0 else "AAAH!", 0.5)
        body.hop(34, 0.34)
        if not refuses:
            self.asked[who.grade] += 1
            self.yes, self.no = self.yes + said, self.no + (not said)
        row = min(self.asked) > first
        yield 0.55 + 0.12 * i
        if refuses:
            body.say("No, thanks.", 1)
            self.thor.say("Okay, thanks anyway!", 1.2)
            self.good(body, 5)
            who.state = "goes"
            return
        x, y = clamp(body.x, 40, 600), body.y - 66 - 40 * (i % 2)
        face = Actor("face_" + who.picture, x, 296 + i, z=296 + i - y, scale=0.4, shadow=False, shines=54)
        face.grow(1, 0.12)
        word = Words("Pizza." if who.music else "Yes" if said else "No", x, y + 20, size=2, plate=True, color="#8be39a" if said else "#ffb0a0")
        self.good((x, y - 64), points)
        self.sound("mark")
        self.hangs(who, said)
        yield 0.95
        face.remove()
        word.remove()
        who.state = "goes"
        if row:
            self.row_done()
        self.tells()

    def hangs(self, who, said):
        """Whoever answers gives him their light for his wall. Yes is bright and No stays dark, and both count."""
        g, n = who.grade, sum(1 for one in self.wall if one.grade == who.grade)
        lamp = Actor(("wall_" if said else "wall_dark_") + NUMBERS[g], who.body.x + 14 * who.look, 280, z=280 - who.body.y + 8, shadow=False, grade=g, said=said, shines=28 if said else 22)
        self.wall.append(lamp)
        who.lamp.alpha = who.light.alpha = who.light.shines = who.number.alpha = 0
        who.lamp.shines = 30
        foot = RAIL_FOOT + 12 - n * (24 if n < 4 else 12)

        def flies():
            x, z, top = lamp.x, lamp.z, 280 - foot
            for k in range(36):
                q = (k + 1) / 36
                lamp.x, lamp.z = x + (RAILS[g] - x) * q, z + (top - z) * q + 60 * math.sin(math.pi * q)
                yield
            lamp.y, lamp.z = 208, 208 - foot
            lamp.pop(1.3)
            self.sound("lamp")
        self.run(flies())

    def row_done(self):
        self.rows += 1
        self.good(self.thor, 40, "One of every grade!")
        for lamp in self.wall:
            lamp.pop(1.2)
        self.burst("stars", (172, 110), 14)
        self.earn(1)

    def runs_off(self, who, text=None):
        who.state, who.way = "runs", 1 if who.body.x > self.thor.x else -1
        who.look = who.way
        who.body.say(text or random.choice(EXCUSES), 1.2)
        self.ran += 1
        self.bad(who.body)
        self.sound("runners")

    # ---- four friends at a table

    def friends(self):
        """Four friends around one table with their lights in all directions. When one tells a joke, they all shut their eyes and laugh."""
        self.part, self.waiting = "asks", []             # with everybody else around them you couldn't get to the table
        table = self.table = self.here(Actor("round_table", 392, 246, shadow=False, shines=60, scale=0.8))
        spots = ((-76, 4, -1), (76, 4, 1), (-42, 38, -1), (44, 38, 1))
        for who in self.crowd:                           # everybody else hurries home, so there's only the table to look at
            who.speed = 120
        names = pick([n for n in STUDENTS if n not in [w.picture for w in self.crowd]], 4)
        self.group = []
        for i, (dx, dy, look) in enumerate(spots):
            who = Somebody(names[i], i, table.x + dx, table.y + dy, look, 0)
            who.state = "stands"
            self.group.append(who)
            self.crowd.append(who)
        self.laughing = False
        self.call("Walk to the table", "wait there until they laugh")
        self.point(table)
        t = 0
        while t < 13 and any(w.state == "stands" for w in self.group):
            yield 1.5
            if not any(w.state == "stands" for w in self.group):
                break
            teller = random.choice(self.group)
            teller.body.say("So a panther walks in...", 1)
            yield 0.9
            self.laughing = True
            self.call("They laugh, ask now!", "their eyes are shut")
            self.sound("laugh")
            for who in self.group:
                if who.state == "stands":
                    who.body.say("Haha!", 1.7)
                    who.body.hop(8, 0.25)
                    who.light.alpha, who.light.shines, who.number.alpha = 0.2, 12, 0.5
            yield 2.2 + 0.5 * self.lost_rounds
            self.laughing = False
            if any(w.state == "stands" for w in self.group):
                self.call("Wait until they laugh", "now they would see you")
            for who in self.group:
                if who.state == "stands":
                    who.light.alpha, who.light.shines, who.number.alpha = 1, 46, 1
            t += 4.6
        self.point()
        yield 1.8
        self.group = []

    # ---- sixty times a second

    def walks(self, dt):
        """Everybody with a lantern, and him."""
        me, moved = self.thor, False
        dx, dy = me.x - self.was[0], me.y - self.was[1]
        moved = abs(dx) + abs(dy) > 0.4
        self.was = (me.x, me.y)
        self.still = 0 if moved else self.still + dt
        self.noise = max(0, self.noise - dt / 3)
        if self.up > 0:
            self.up -= dt
            self.shade.alpha = max(0, min(0.85, self.up * 3))
            self.behind.alpha = self.shade.alpha
            if self.up <= 0:
                self.board.alpha = 0
        self.book.alpha = 1 if self.still > 0.12 and self.up <= 0 and self.part in ("asks",) else 0
        if self.still > HIDES and self.part == "asks" and self.still - dt <= HIDES and any(self.sees(w) for w in self.crowd if w.state == "walks"):
            me.say("That's upside down.", 1.4)
        self.hush -= dt
        if self.part == "asks" and self.hush <= 0:
            for i in range(len(self.waiting) - 1, -1, -1):
                self.waiting[i] -= dt
                if self.waiting[i] <= 0:
                    self.waiting.pop(i)
                    one = self.comes()
                    if self.place.picture != "library_fall" and len(self.crowd) < 4 and not self.closing and chance(0.6):
                        self.comes(one)
        for who in list(self.crowd):
            self.one_moves(who, dt)
        self.spreads()
        if self.part == "asks":
            self.shows_the_key()
        for who in self.crowd:
            if who.body.bubble and self.on_the_key(who, who.body.bubble[0]):
                who.body.hush()

    def on_the_key(self, who, text):
        """What somebody says would cover the plate with the key."""
        tip = self.tip
        if not tip.text:
            return False
        x, y = (clamp(tip.who.x, 52, 588), tip.who.y - 76) if tip.who else (tip.x, tip.y)
        return abs(who.body.x - x) < 64 + 3.5 * len(text or "") and abs(who.body.y - 84 - y) < 34

    def shows_the_key(self):
        """Space hangs over somebody who is close enough and looks the other way, and over the table when he's there."""
        if [w for w in self.group if w.state == "stands"]:
            there = any(self.near(w) for w in self.group)
            if there:
                self.point()
            if there and self.up <= 0:
                self.tip.who, self.tip.x, self.tip.y = None, self.table.x, 128
                self.tip.show("space", "Ask all four", now=self.laughing)
            else:
                self.tip.show()
            return
        fine = [w for w in self.crowd if w.state == "walks" and self.near(w) and not self.sees(w) and self.asked[w.grade] <= min(self.asked) + 2]
        if fine and self.up <= 0:
            self.can_ask(min(fine, key=lambda w: abs(w.body.x - self.thor.x)))
        else:
            self.tip.show()

    def spreads(self):
        """Two numbers never lie on top of each other. The one further back goes up a bit and the one in front goes down."""
        there = sorted([w for w in self.crowd if w.number.alpha], key=lambda w: w.light.y)
        ups = [0] * len(there)
        for _ in range(3):                               # whoever moves away from one of them can end up on the next one
            for j, front in enumerate(there):
                for i in range(j):
                    close = clamp((52 - abs(there[i].light.x - front.light.x)) / 16, 0, 1)
                    short = (19 - (front.light.y + ups[j] - there[i].light.y - ups[i])) * close
                    if short > 0:
                        ups[i], ups[j] = ups[i] - short / 2, ups[j] + short / 2
        for who, up in zip(there, ups):
            who.number.x, who.number.z = who.light.x, 900 - who.light.y + 20 - up

    def one_moves(self, who, dt):
        body, state = who.body, who.state
        who.t += dt
        if state == "walks":
            who.look = -who.way if who.pair and who.t % 2.6 > 2 else who.way
            friend = who.pair if who.pair and who.pair.state == "walks" else None
            if friend:                                   # when one of them stops, the other one waits
                who.stops = friend.stops
            elif who.stops > 0:
                who.stops -= dt
            if who.stops <= 0:
                body.x += who.way * who.speed * dt
                if not friend and random.random() < 0.004:
                    who.stops = random.uniform(0.8, 1.6)
            if self.sees(who) and (self.still < 0.15 or self.still > HIDES):
                if who.seen == 0:                        # now he still has a moment to get out of the light or to stand still
                    if self.on_the_key(who, "Hm?"):
                        who.body.hop(7, 0.2)             # never over the key
                    else:
                        who.body.say("Hm?", 0.7)
                who.seen += dt
            else:
                who.seen = max(0, who.seen - dt)
            if who.seen > SEEN + 0.25 * self.lost_rounds:
                self.runs_off(who)
        elif state == "stands" and who.speed == 0 and who in self.group:
            if not self.laughing and self.sees(who) and self.still < 0.15:
                who.seen += dt
                if who.seen > SEEN:
                    for one in self.group:
                        if one.state == "stands":
                            self.runs_off(one, "Clipboard!")
        elif state == "runs":
            body.x += who.way * 270 * dt
        elif state == "goes":
            body.x += who.way * 150 * dt
        body.face = "east" if who.look > 0 else "west"
        who.lamp.x, who.lamp.y, who.lamp.z = body.x + 15 * who.look, body.y + 1, 14 + 2 * math.sin(who.t * 5) + body.z
        who.light.x, who.light.y = body.x + AHEAD * who.look, body.y + 27
        if body.x < -44 or body.x > 684:
            who.leaves()
            self.crowd.remove(who)
            if self.part == "asks" and len(self.crowd) + len(self.waiting) < (2 if self.closing else 4 if self.place.picture == "library_fall" else 5) and not self.group:
                self.waiting.append(random.uniform(0.2, 0.7))

    def everybody_goes(self):
        for who in self.crowd:
            who.leaves()
        self.crowd, self.waiting = [], []
