"""Year 2, medical spelling. Somebody says a word, and you spell it. The bear has a fever, so you fly through him
on a thermometer, and every letter you pick up in the right order cools him down."""
import math
import random

from giant import Bits, Face, soft
from minigame import Actor, Box, Game, KeyPlate, Line, Words, clamp, pictures
from places import Eye, Heart, Lungs

ABC = "abcdefghijklmnopqrstuvwxyz"
pictures("beads.png", 28, 28, " ".join(["bead-" + c for c in ABC] + ["gold-" + c for c in ABC]))
pictures("glasses.png", 100, 18, "glass-1 glass-2 glass-3 glass-4 glass-5 glass-6 glass-7 glass-8")
# how it sounds, what it is, where he's looking for it, and the wrong letters that float there
WORDS = {
    "FEVER": ("FEE vur", "when you're too hot", Lungs, ""),
    "COUGH": ("koff", "it clears your lungs", Lungs, "KFAW"),
    "PNEUMONIA": ("noo MOAN yuh", "when your lungs are sick", Lungs, "WYKD"),
    "ASTHMA": ("AZ muh", "when it's hard to breathe", Lungs, "ZEDF"),
    "RHYTHM": ("RITH um", "what your heart keeps", Heart, "IUWE"),
    "CARDIOLOGIST": ("kar dee OL uh jist", "the heart doctor", Heart, "KJEY"),
    "OPHTHALMOLOGIST": ("off thul MOLL uh jist", "the eye doctor", Eye, "FJEU"),
}
# whoever is through with this one before that second gets one more word there
MORE = {"PNEUMONIA": (46, "ASTHMA"), "RHYTHM": (56, "CARDIOLOGIST")}
# what you find out when a word is done, and which of its letters light up in teal for that
LEARN = {
    "FEVER": ("Now find them before they turn gold", ()),
    "COUGH": ("The G and the H sound like an F", (3, 4)),
    "PNEUMONIA": ("You can't hear the P", (0,)),
    "ASTHMA": ("You can't hear the T and the H", (2, 3)),
    "RHYTHM": ("The Y is the only vowel in it", (2,)),
    "CARDIOLOGIST": ("cardio means heart", (0, 1, 2, 3, 4, 5)),
    "OPHTHALMOLOGIST": ("The P and the H sound like an F", (1, 2)),
}
# half of the longest one, and what it means
HALVES = {("PNEUMONIA", 6): "pneumo means lungs", ("OPHTHALMOLOGIST", 9): "ophthalmo means eye"}
HOT, FINE = 104.0, 98.6
FAST = 250
BED = 272       # that's where his head is on the pillow
HELP = 2.9, 2.3, 1.7, 1.2       # so long he has to find a letter by himself, and then it turns gold. it's shorter after a lost round
EASIER = 1, 1.05, 1.09, 1.15    # and every letter cools the bear down more then
WAITS = 8.5     # so long nobody helps him with one letter. till then the white cells come to the edge one by one
# when a word should be through. after that the cells don't wait that long anymore, so nobody is in here for five minutes
DUE = {"FEVER": 24, "COUGH": 45, "PNEUMONIA": 80, "ASTHMA": 66, "RHYTHM": 92, "CARDIOLOGIST": 96, "OPHTHALMOLOGIST": 105}
THEFTS = 2      # more than that no word loses to the germs
LATE = 66       # after that he only flies through the heart, and there's no word in there
LONG = 112      # if the last word would take longer than that, its end is on the board already


class Bead(Actor):
    """A letter that floats around till somebody picks it up."""

    def __init__(self, letter, x, y):
        self.letter, self.vx, self.vy, self.new = letter, random.uniform(-12, 12), 0, 0.5
        Actor.__init__(self, "bead-" + letter.lower(), x, 200, z=200 - y, joint="middle", shadow=False, scale=0.2)

    def floats(self, dt, wind, him):
        """One step of it. The wind takes it along, and so does whoever flies by, but he only pushes the wrong ones."""
        x, y = self.x, 200 - self.z
        if self.new > 0:
            self.new -= dt
            self.scale = min(1, 1.15 - self.new * 1.9)
        wx, wy = wind[0] * 0.8, wind[1] * 0.8
        if him.wants != self.letter and not him.bonk:
            for (tx, ty), near, much in ((him.tip, 50, 215), ((him.x, him.y), 40, 120)):
                dx, dy = x - tx, y - ty
                far = math.sqrt(dx * dx + dy * dy) or 1
                if far < near:
                    wx, wy = wx + dx / far * much, wy + dy / far * much
                    self.vx, self.vy = self.vx + dx / far * 160 * dt, self.vy + dy / far * 160 * dt
        self.vx += ((14 if x < 70 else -14 if x > 570 else 0) - self.vx * 0.9) * dt
        self.vy += (9 * math.sin(him.time * 1.3 + self._id) - self.vy * 0.9) * dt
        self.x = clamp(x + (self.vx + wx) * dt, 46, 594)
        self.z = 200 - clamp(y + (self.vy + wy) * dt, 82, 266 if him.time > him.reads else 246)
        self.angle = 7 * math.sin(him.time * 1.7 + self._id * 2)


class Rack:
    """The word he's spelling, big, on a board that hangs under the sign. Every letter he picks up comes out in its slot."""

    def __init__(self, game, word, sounds="", given=0):
        self.game, self.word, self.many, self.empty = game, word, len(word), len(word) - given
        self.board = Actor("rack-%d" % self.many, 320, 300, joint="top", layer="screen", shadow=False)
        self.here = Actor("soft_glow", 0, 301, joint="middle", tint="#ffe080", scale=0.55, alpha=0, layer="screen", shadow=False)
        # the letter he's looking for, once it's gold in there too
        self.next = Actor(None, 0, 301.5, joint="middle", alpha=0, layer="screen", shadow=False)
        self.tiles, self.falls = [], []
        self.high, self.fast, self.tilt, self.spin, self.leaves, self.t = -96, 0, 0, 0, False, 0
        # how it sounds stands in the empty slots till he has the first letter
        self.sounds = Words(sounds, 320, 340, z=420, size=2, color="#ffd24a", layer="screen", plate=True) if sounds else None
        # when it's late the end of a long word is in there already
        self.given = [Actor("gold-" + word[i].lower(), 0, 302 + i, joint="middle", layer="screen", shadow=False) for i in range(self.empty, self.many)]
        for tile in self.given:
            tile.up = 0
        self.step(0)

    def slot(self, i):
        """Where the middle of this slot is on the screen."""
        a = math.radians(self.tilt)
        u, v = (i - (self.many - 1) / 2) * 30, 58
        return 320 + u * math.cos(a) - v * math.sin(a), self.high - 18 + u * math.sin(a) + v * math.cos(a)

    def fills(self, mine=True):
        """The next letter of the word, so there's never a wrong one in there. What a white cell brought stays gray."""
        i = len(self.tiles)
        tile = Actor("bead-" + self.word[i].lower(), 0, 302 + i, joint="middle", layer="screen", shadow=False, scale=1.9)
        tile.mine, tile.hot, tile.up, tile.tint = mine, 0, 0, None if mine else "#a49cb4"
        self.tiles.append(tile)
        self.spin += (i - (self.many - 1) / 2) * 1.1
        self.fast += 34

    def loses(self):
        """A germ has the last one, so it falls out."""
        if self.tiles:
            tile = self.tiles.pop()
            self.falls.append([tile, tile.x, self.slot(len(self.tiles))[1], random.uniform(-40, 40), -60, 0])

    def refuses(self, letter):
        """The wrong one is in there for a moment too, red, so you see what was wrong. Then it falls out again."""
        i = len(self.tiles)
        if i < self.empty:
            x, y = self.slot(i)
            tile = Actor("bead-" + letter.lower(), x, 330, z=330 - y, joint="middle", layer="screen", shadow=False, tint="#ff7466", scale=1.25)
            self.falls.append([tile, x, y, random.choice((-50, 50)), -30, 0.45])
            self.spin += random.choice((-46, 46))

    def lights(self, i, teal=False):
        """Done. The letter turns gold, or teal when it's the one you don't hear."""
        tile = self.tiles[i]
        if tile.mine:
            tile.picture = ("bead-" if teal else "gold-") + self.word[i].lower()
            tile.tint = "#86f4e6" if teal else None
        tile.up, tile.scale = 1, 1.5
        tile.flash("#ffffff")

    def step(self, dt):
        """It drops in on its threads and swings a little, and every letter gives it a push."""
        self.t += dt
        to = -130 if self.leaves else 0
        self.fast += ((to - self.high) * (60 if self.leaves else 150) - self.fast * 13) * dt
        self.high += self.fast * dt
        self.spin += (-self.tilt * 90 - self.spin * 5) * dt
        self.tilt += self.spin * dt
        self.board.z, self.board.angle = 300 + 18 - self.high, self.tilt
        for i, tile in enumerate(self.tiles):
            x, y = self.slot(i)
            tile.up = max(0, tile.up - dt * 3)
            tile.scale = soft(tile.scale, 1, dt, 11)
            tile.x, tile.z, tile.angle = x, tile.y - y + 8 * math.sin(math.pi * tile.up), self.tilt
        for i, tile in enumerate(self.given):
            x, y = self.slot(self.empty + i)
            tile.up = max(0, tile.up - dt * 3)
            tile.x, tile.z, tile.angle = x, tile.y - y + 8 * math.sin(math.pi * tile.up), self.tilt
        n = len(self.tiles)
        if self.sounds:
            x, y = self.slot((self.empty - 1) / 2)
            self.sounds.x, self.sounds.z, self.sounds.angle = x, 327 - y, self.tilt
            if n or self.t > 2.6 or self.leaves:
                self.sounds.remove()
                self.sounds = None
        wants = n < self.empty and not self.leaves and self.game.wants and not self.sounds
        self.here.alpha = soft(self.here.alpha, 0.5 + 0.35 * math.sin(self.t * 6) if wants else 0, dt, 9)
        if n < self.empty:
            x, y = self.slot(n)
            self.here.x, self.here.z = x, 301 - y
            self.next.picture = "gold-" + self.word[n].lower()
            self.next.x, self.next.z, self.next.angle = x, 301.5 - y, self.tilt
        self.next.alpha = soft(self.next.alpha, 0.6, dt, 9) if wants and self.game.told else 0
        for it in self.falls[:]:
            tile, x, y, vx, vy, stays = it
            if stays > 0:
                # it shakes in its slot for a moment, so you can read what was wrong
                it[5] = stays - dt
                tile.x, tile.z, tile.angle = x + 2 * math.sin(stays * 70), tile.y - y - self.high, self.tilt + 9 * math.sin(stays * 45)
                continue
            it[1], it[2], it[4] = x + vx * dt, y + vy * dt, vy + 620 * dt
            tile.x, tile.z, tile.angle = it[1], tile.y - it[2], tile.angle + 200 * dt
            if it[2] > 330:
                self.falls.remove(it)
                tile.remove()

    def go(self):
        for thing in [self.board, self.here, self.next] + self.tiles + self.given + [it[0] for it in self.falls] + ([self.sounds] if self.sounds else []):
            thing.remove()


class Germ(Actor):
    """It's after the last letter on his string."""

    def __init__(self, x, y):
        Actor.__init__(self, "germ", x, 198, z=198 - y, joint="middle", shadow=False)
        self.loot = None


class Cells:
    """Five white blood cells. When he looks for one letter for a long time they come to the edge, one after the other,
    and when the last one is there, one of them flies in and brings him that letter. Only that one, the next is his again."""

    def __init__(self, game):
        self.game, self.runs, self.asked = game, None, False
        self.all = [Actor("cell", 690, 220 + i, z=220 + i - 104 - 35 * i, joint="middle", shadow=False, scale=1.25) for i in range(5)]
        self.has = None         # the letter one of them is carrying

    def patience(self):
        """How long they look at him. Whoever only sits there gets the next ones faster and faster."""
        game = self.game
        late = clamp(1 - (game.time - DUE[game.word]) / 12, 0.2, 1)
        return max(0.7, (WAITS + 2 if game.word == "FEVER" else WAITS) * late * (0.6 ** game.brought if self.sits() else 1))

    def sits(self):
        """He hasn't touched anything for a while."""
        return self.game.time - self.game.touched > 2.5

    def step(self, dt):
        game = self.game
        here = 0
        if game.part == "word" and game.wants:
            waited, patience = game.time - game.since, self.patience()
            here = 5 if game.brought > 2 and self.sits() else int(clamp((waited / patience - 0.4) * 9, 0, 5))
            if waited > patience and not self.runs:
                self.runs = self.all[min(4, max(0, int((self.sees()[1] - 86) / 35)))]
                game.run(self.brings(self.runs, game.word, game.n))
        for i, cell in enumerate(self.all):
            if cell is self.runs:
                continue
            was = cell.x
            cell.x = soft(cell.x, 619 + 3 * math.sin(game.time * 5 + i * 1.7) if i >= 5 - here else 690, dt, 7)
            cell.angle = 9 * math.sin(game.time * 3 + i)
            if cell.x > was > 650 and cell.bubble:
                # nobody's there anymore, so nobody asks anything
                cell.hush()
            if was > 650 >= cell.x:
                game.sound("plop")
                if not self.asked:
                    self.asked = True
                    cell.say("I can bring it to you", 1.8)

    def sees(self):
        """The letter he needs, and where it is right now, also when a germ has it."""
        game = self.game
        for bead in game.free + [germ.loot for germ in game.germs if germ.loot]:
            if bead.letter == game.wants:
                return bead, 200 - bead.z
        return None, 150

    def goes(self, cell, x, y, fast):
        """One step of a cell toward x, y on the screen. True when it's there."""
        dx, dy = x - cell.x, y - cell.y + cell.z
        far = math.sqrt(dx * dx + dy * dy)
        step = min(1, fast / 60 / far) if far > 1 else 1
        cell.x, cell.z = cell.x + dx * step, cell.z - dy * step
        cell.angle += dx * step * 1.5
        for germ in self.game.germs[:]:
            if abs(germ.x - cell.x) < 24 and abs(germ.y - germ.z - cell.y + cell.z) < 24:
                self.game.puffs(germ)
        return far < 12

    def brings(self, cell, word, n):
        """It gets the letter and hangs it on his string. He can still be there first."""
        game = self.game
        fast = 620 + 160 * min(3, game.brought)

        def still():
            return game.part == "word" and game.word == word and game.n == n

        while still():
            bead, y = self.sees()
            if bead is None:
                game.refills()
            elif self.goes(cell, bead.x, y, fast) and bead in game.free:
                game.free.remove(bead)
                self.has, bead.y = bead, 226
                break
            yield
        if self.has:
            cell.say("Here's the " + self.has.letter, 1)
            game.sound("mark")
            there = False
            while still() and not there:
                last = game.string[-1] if game.string else None
                there = self.goes(cell, last.x if last else game.x - 40 * game.way, 200 - last.z if last else game.y, fast)
                self.has.x, self.has.z = cell.x - 20, 226 - cell.y + cell.z - 8
                yield
            bead, self.has = self.has, None
            bead.y, bead.z = 200, bead.z - 26
            if still():
                game.gets(bead, False)
            else:
                # he found another one of these in the meantime
                game.lets_go(bead)
        # and it's off again
        for i in range(26):
            self.goes(cell, 700, cell.y - cell.z - 1, 760)
            yield
        self.runs = None

    def go(self):
        for cell in self.all:
            cell.remove()


class Fever(Game):
    title = "Open Wide"
    how = "The bear has a fever of 104. Fly through him and pick up the letters in the right order. One you find before it turns gold cools him down more."
    controls = [("arrows", "fly"), ("space", "dash"), ("mouse", "he flies to it, click to dash")]
    arrows_by = "mouse"
    goals = ("Get his fever under 102", "Get it under 100.4", "Get it down to a normal 98.6")
    scene = "bed"
    school = "At state in 2025 our school was 2nd in Medical Spelling."
    sounds_like = "room"
    moves = []

    def start(self):
        self.face = Face(BED, 230, z=-4)
        self.face.beside = (164, -118)
        self.cover = Actor("cover", 320, 236, z=-142, shadow=False)
        self.cheeks = [Actor("soft_glow", BED + k, 231, z=52, joint="middle", tint="#ff4a3a", scale=0.8, alpha=0.8, shadow=False) for k in (-78, 80)]
        self.mouth = Actor("giant_mouth", BED, 232, z=24, joint="middle", scale=0.1, alpha=0, shadow=False)
        self.x, self.y, self.vx, self.vy, self.way = 90.0, 90.0, 0.0, 0.0, 1
        self.glass = Actor("glass-8", 0, 211, joint="middle", shadow=False)
        self.thor = Actor("thor_flies_1", 0, 210, joint="middle", shadow=False)
        self.glow = Actor("soft_glow", 0, 199, joint="middle", tint="#ffe080", scale=0.9, alpha=0, shadow=False)
        self.path, self.last = [(90 - i * 5, 90) for i in range(100)], (90, 90)
        self.string, self.free, self.germs, self.done = [], [], [], []
        self.thread = Line([], "#e6d8f4", 1, layer="floor")
        self.temp, self.drawn, self.cooled = HOT, None, []
        self.says = Words("104.0", 0, 262, size=2, color="#ffd6c0", plate=True)
        self.space, self.puffed = None, 0       # the key that hangs at a germ till he has gotten rid of two
        self.fluff = Bits("fluff", 22, 60)
        self.white = Box(320, 900, 760, 420, "#ffffff", z=555, layer="screen", alpha=0)
        self.light = 0
        self.wind, self.wants, self.word, self.n = [0, 0], None, None, 0
        self.dash = self.rest = self.bonk = self.small = 0
        self.follows, self.free_to_go, self.part = False, True, "bed"
        self.place = self.arrow = self.rack = self.cells = None
        self.hits = self.brought = self.stolen = self.helped = self.many = 0
        self.spent = self.got = self.begun = self.touched = self.steered = 0
        self.aims, self.wrong = None, 0         # the letter the arrow hangs at, and how many wrong ones since the last right one
        self.reads = -1         # till then he can read what the word means, at the bottom, and nothing flies down there
        # out here he's in front of the bear, and in there he's behind the letters
        self.glass.y, self.thor.y = 252, 251

    def play(self):
        yield from self.opens()
        words = ["FEVER", "COUGH", "PNEUMONIA", "RHYTHM", "OPHTHALMOLOGIST"]
        while words:
            word = words.pop(0)
            if word == "RHYTHM" and self.time > LATE:
                yield from self.only_flies_by()
                continue
            yield from self.spells(word)
            early, more = MORE.get(word, (0, None))
            if self.time < early:
                words.insert(0, more)
        yield from self.sneezes()

    # ---- his hands

    def press(self, key):
        if key == "space":
            self.dashes()

    def click(self, x, y, thing):
        self.dashes()

    def dashes(self):
        """A short burst. That's how you get rid of a germ, but the wrong letters are in the way too."""
        if self.rest > 0 or self.bonk > 0 or not self.free_to_go:
            return
        far = math.sqrt(self.vx ** 2 + self.vy ** 2)
        if far < 30:
            self.vx, self.vy, far = self.way * 30.0, 0.0, 30.0
        self.vx, self.vy = self.vx / far * 560, self.vy / far * 560
        self.dash, self.rest = 0.2, 0.6
        self.sound("whoosh")
        for i in range(5):
            self.fluff.fly(self.x - self.way * 30, self.y + random.uniform(-8, 8), 209, -self.way * random.uniform(40, 160), random.uniform(-50, 50), 0.5)

    def flies(self, dt):
        """He's there fast and soft, with the arrows or toward the mouse."""
        across, down = self.arrows
        if across or down or self.mouse_moved:
            self.touched = self.time
        if down or self.mouse_moved:
            self.steered = self.time
        if across or down:
            self.follows = False
            k = 0.7071 if across and down else 1
            tx, ty = across * FAST * k, down * FAST * k
        else:
            self.follows = self.follows or self.mouse_moved
            tx = ty = 0
            if self.follows and self.mouse:
                dx, dy = self.mouse[0] - self.x, self.mouse[1] - self.y
                far = math.sqrt(dx * dx + dy * dy)
                if far > 6:
                    k = min(FAST, far * 5) / far
                    tx, ty = dx * k, dy * k
        if not self.free_to_go:
            tx = ty = 0
        self.dash, self.rest, self.bonk = max(0, self.dash - dt), max(0, self.rest - dt), max(0, self.bonk - dt)
        turn = 1.5 if self.dash else 2.5 if self.bonk else 7
        self.vx += (tx - self.vx) * min(1, turn * dt)
        self.vy += (ty - self.vy) * min(1, turn * dt)
        low, high = (30, 610) if self.free_to_go else (-100, 740)
        self.x = clamp(self.x + (self.vx + self.wind[0]) * dt, low, high)
        self.y = clamp(self.y + (self.vy + self.wind[1]) * dt, 90 if self.place else 50, 272 if self.time > self.reads else max(self.y - 90 * dt, 240))

    # ---- one step

    def update(self, dt):
        self.flies(dt)
        if self.place:
            self.place.step(dt)
        self.light = max(0, self.light - dt * 2)
        self.white.alpha = clamp(self.light, 0, 1)
        self.fluff.step(dt)
        if self.rack:
            self.rack.step(dt)
        self.lies(dt)
        self.trails(dt)
        if self.part == "bed":
            self.waits_for_him(dt)
        if self.part == "word":
            self.letters(dt)
        self.chase(dt)
        if self.cells:
            self.cells.step(dt)

    def lies(self, dt):
        """Thor on the glass. It tilts the way he flies, and it shows the fever."""
        if abs(self.vx) > 25:
            self.way = 1 if self.vx > 0 else -1
        tilt = clamp(math.degrees(math.atan2(self.vy, abs(self.vx) + 60)), -35, 35)
        self.tilt = soft(getattr(self, "tilt", 0), tilt, dt, 10)
        a = self.tilt * self.way + (self.bonk * 900 if self.bonk else 0)
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        size = 1 - 0.6 * self.small
        for thing, u, v in ((self.glass, 6 * self.way, 13), (self.thor, -8 * self.way, -6)):
            thing.x, thing.z = self.x + (u * c - v * s) * size, thing.y - self.y - (u * s + v * c) * size
            thing.angle, thing.flip, thing.scale = a, self.way < 0, size
        self.tip = self.x + 46 * self.way * c, self.y + 46 * self.way * s + 8
        self.thor.picture = "thor_flies_2" if self.time * (5 if self.dash else 3) % 1 > 0.5 else "thor_flies_1"
        k = int(clamp((self.temp - FINE) / (HOT - FINE), 0, 1) * 7 + 0.5) + 1
        self.glass.picture = "glass-%d" % k
        if self.part == "out":
            return
        self.under = self.y < (128 if getattr(self, "under", False) else 116) and self.rack is not None
        # in front of all the letters, so he can always read it
        self.says.x, self.says.z = clamp(self.x - 6 * self.way, 34, 606), 262 - (self.y + 47 if self.under else self.y - 26)
        told = "%.1f" % self.temp
        if told != self.drawn:
            self.drawn = told
            self.says.text = told
            self.says.color = "#ffd6c0" if self.temp >= 102 else "#ffe6a8" if self.temp >= 100.4 else "#fff6c8" if self.temp > FINE else "#8ff0d8"

    def trails(self, dt):
        """The string remembers where he flew, and every bead hangs a bit further back on that way."""
        lx, ly = self.last
        far = math.sqrt((self.x - lx) ** 2 + (self.y - ly) ** 2)
        while far >= 5:
            lx, ly = lx + (self.x - lx) / far * 5, ly + (self.y - ly) / far * 5
            self.path.insert(0, (lx, ly))
            far -= 5
        self.last = lx, ly
        del self.path[100:]
        slow = clamp(1 - math.sqrt(self.vx ** 2 + self.vy ** 2) / 120, 0, 1)
        points = []
        for k, bead in enumerate(self.string):
            tx, ty = self.path[min(99, 9 + 5 * k)]
            ty += slow * (4 + 1.2 * k) + 2 * math.sin(self.time * 4 - k * 0.6)
            bead.x += (tx - bead.x) * min(1, 15 * dt)
            bead.z += (200 - clamp(ty, 24, 288) - bead.z) * min(1, 15 * dt)
            bead.angle, bead.scale = 8 * math.sin(self.time * 3 - k), soft(bead.scale, 1, dt, 9)
            points.append((bead.x, 200 - bead.z))
        if points:
            points.insert(0, (self.x - 40 * self.way, self.y + 10))
        self.thread.points = points if len(points) > 1 else []

    # ---- the start: he's in bed, and his mouth is the way in

    def opens(self):
        self.free_to_go = False
        self.face.feels("shut", 0.8)
        self.face.says("Is it just me, or is it hot in here?", 1.7)
        self.sound("whoosh")
        for i in range(78):
            k = 1 - i / 77
            self.x, self.y, self.vx, self.vy = 96 - 190 * k * k, 104 - 130 * k * math.sin(k * 5), 260 * k, 190 * k * math.cos(k * 5)
            yield
        self.free_to_go = True
        self.call("Fly into his mouth")
        self.arrow = Actor(None, BED, 233, z=60)
        self.point(self.arrow)
        self.face.says("Aaaah", 3)
        self.mouth.alpha = 1
        self.mouth.grow(1, 0.6)
        self.sound("wardrobe_open")
        yield self.until(lambda: math.sqrt((self.x - BED) ** 2 + (self.y - 206) ** 2) < 74, 6)
        self.point()
        self.free_to_go = False
        self.sound("whoosh")
        x, y = self.x, self.y
        for i in range(26):
            k = i / 25
            self.x, self.y, self.small = x + (BED - x) * k, y + (212 - y) * k, k
            if k > 0.8:
                self.thor.alpha = self.glass.alpha = (1 - k) * 5
            yield
        self.light = 1.2
        yield 0.1
        for thing in self.cheeks + [self.mouth, self.arrow, self.cover]:
            thing.remove()
        self.face.go()
        self.glass.y, self.thor.y, self.glass.alpha, self.thor.alpha = 211, 210, 1, 1
        self.x, self.y, self.vx, self.small, self.free_to_go, self.part = 40.0, 120.0, 420.0, 0, True, "fly"
        self.path = [(40 - i * 5, 120) for i in range(100)]
        self.last = (40, 120)
        self.cells = Cells(self)

    def waits_for_him(self, dt):
        self.face.look(self.x, self.y, dt)
        for cheek in self.cheeks:
            cheek.alpha = 0.65 + 0.2 * math.sin(self.time * 5)
        self.mouth.z = 24 + 2 * math.sin(self.time * 6)
        if self.time % 0.45 < dt:
            self.fluff.fly(BED + random.choice((-120, 120)) + random.uniform(-20, 20), 100, 240, random.uniform(-14, 14), -70, 1.4, 1.5)

    # ---- a word

    def spells(self, word):
        """Somebody says it, and he looks for the letters one after the other."""
        sounds, means, where, wrong = WORDS[word]
        if not isinstance(self.place, where):
            yield from self.travels(where)
        given = 6 if where is Eye and self.time + len(word) * self.spent / self.got > LONG else 0
        self.word, self.n, self.many, self.clean, self.others = word, 0, len(word) - given, True, wrong
        self.stolen = self.helped = 0
        self.part, self.wants, self.told, self.since = "word", word[0], word == "FEVER", self.time
        self.slow = self.told   # he needed the gold for this one, so it counts less
        self.rack = Rack(self, word, sounds, given)
        self.sound("rope")
        self.spelled()
        # what it means stands at the bottom, where nobody flies while it's there
        self.reads = self.time + 3.4
        meaning = Words(means, 320, 330, size=2, color="#ffe6a8", plate=True)
        meaning.glide(320, 296, 0.3)
        self.after(3.4, meaning.remove)
        self.refills()
        for c in wrong:
            self.adds(c)
        self.place.begins(word)
        self.begun = self.time
        yield self.until(lambda: self.n >= self.many)
        self.spent, self.got = self.spent + self.time - self.begun, self.got + self.many
        self.point()
        self.glow.alpha = 0
        self.place.ends()
        self.done.append(word)
        if self.clean and not self.helped:
            self.cools(0.08)
        yield from self.is_right(word)

    def reminds(self, word):
        """The sign says the word again, if it's still the same one."""
        if self.part == "word" and self.word == word:
            self.spelled()

    def spelled(self):
        """What the judge said. What he has of it is on the board."""
        self.call('Spell  "%s"' % WORDS[self.word][0])

    def refills(self):
        """The next four letters of the word are always somewhere in here."""
        there = [b.letter for b in self.free] + [germ.loot.letter for germ in self.germs if germ.loot]
        for c in self.word[self.n:min(self.many, self.n + 4)]:
            if c in there:
                there.remove(c)
            else:
                self.adds(c)

    def adds(self, letter):
        """A new letter somewhere where he isn't."""
        best, most = None, -1
        for i in range(6):
            x, y = random.uniform(70, 570), random.uniform(90, 256)
            far = min([(x - self.x) ** 2 + (y - self.y) ** 2] + [(x - b.x) ** 2 + (y - 200 + b.z) ** 2 for b in self.free])
            if far > most:
                best, most = (x, y), far
        self.free.append(Bead(letter, best[0], best[1]))

    def letters(self, dt):
        """What floats around in here, and what he flies into."""
        tx, ty = self.tip
        hit = None
        # no letter ever lies on top of another one
        for i, bead in enumerate(self.free):
            for other in self.free[:i]:
                dx, dz = bead.x - other.x, bead.z - other.z
                if abs(dx) < 38 and abs(dz) < 38:
                    k, m = 60 * dt if dx > 0 else -60 * dt, 60 * dt if dz > 0 else -60 * dt
                    bead.x, bead.z, other.x, other.z = bead.x + k, bead.z + m, other.x - k, other.z - m
        for bead in self.free:
            bead.floats(dt, self.wind, self)
            far = math.sqrt((bead.x - tx) ** 2 + (200 - bead.z - ty) ** 2)
            if bead.letter == self.wants:
                near = far < 30 or math.sqrt((bead.x - self.x) ** 2 + (200 - bead.z - self.y) ** 2) < 26
                if near and not self.bonk:
                    hit = bead
            elif far < (25 if self.dash else 12) and not self.bonk and hit is None and bead.new <= 0:
                hit = bead
        if hit:
            if hit.letter == self.wants:
                self.picks(hit)
            else:
                self.bonks(hit)
        # when he looks for too long, or after a mistake, the right one turns gold, also when a germ has it
        right = self.cells.sees()[0] if self.wants else None
        looks, enough = self.time - self.since, HELP[min(3, self.lost_rounds)]
        if looks > enough:
            self.told = self.slow = True
        elif looks > 0.35 * self.cells.patience():
            # it's late, and the cells hurry. he still sees it before one of them goes, and it counts like his own
            self.told = True
        self.glow.alpha = soft(self.glow.alpha, 0.9 if right and self.told else 0, dt, 5)
        if right:
            self.glow.x, self.glow.z = right.x, right.z - 1
            self.glow.scale = 0.9 + 0.12 * math.sin(self.time * 6)
            tx, ty = self.tip[0] - right.x, self.tip[1] - 200 + right.z
            far = math.sqrt(tx * tx + ty * ty)
            if self.slow and 20 < far < 140 and self.time - self.steered < 4 and right in self.free and self.free_to_go:
                # and it comes to him a bit when he's close, but not when he only flies from one side to the other
                right.x, right.z = right.x + tx / far * 130 * dt, right.z - ty / far * 130 * dt
        for bead in self.free + [germ.loot for germ in self.germs if germ.loot]:
            bead.picture = ("gold-" if bead is right and self.told else "bead-") + bead.letter.lower()
        if self.aims is not (right if self.told else None):
            self.aims = right if self.told else None
            self.point(self.aims)

    def picks(self, bead):
        """The right one. It hangs behind him now, and the bear gets a bit cooler."""
        easy = self.word == "FEVER" or not self.slow
        self.free.remove(bead)
        # one he finds before it's gold counts a lot more, and the most in the last word
        was = int(self.temp * 10 + 0.5)
        self.cools(0.09 if self.word == "FEVER" or not easy else 0.165 if self.word == "OPHTHALMOLOGIST" else 0.13)
        less = was - int(self.temp * 10 + 0.5)
        if less > 0:
            # behind him, so he doesn't fly into it and both numbers can be read
            side = 1 if self.says.x < 90 else -1 if self.says.x > 550 else -self.way
            self.float("-0.%d" % less, (self.says.x + 52 * side, 268 - self.says.z), "good")
        self.burst("stars", (bead.x, 200 - bead.z), 5 if easy else 2)
        self.brought = max(0, self.brought - 2)
        self.gets(bead)

    def gets(self, bead, mine=True):
        """The next letter hangs on his string and stands on the board. What a white cell brought doesn't cool the bear down."""
        self.string.append(bead)
        bead.picture = "bead-" + bead.letter.lower()
        self.rack.fills(mine)
        bead.scale = 1.6
        self.sound("tap")
        if not mine:
            self.helped += 1
            self.brought += 1
        self.n += 1
        self.since, self.told = self.time, self.word == "FEVER"
        self.slow = self.told
        self.wants = self.word[self.n] if self.n < self.many else None
        self.point()
        self.aims, self.wrong = None, 0
        half = HALVES.get((self.word, self.n))
        if half:
            self.call(half)
            self.after(2, self.reminds, self.word)
        self.refills()
        self.place.cooler(self.n / self.many)

    def bonks(self, bead):
        """Straight into a wrong one. He spins, and it flies off."""
        self.clean, self.told, self.slow, self.bonk = False, True, True, 0.4
        self.hits += 1
        self.rack.refuses(bead.letter)
        self.vx, self.vy = -self.vx * 0.7, -self.vy * 0.7
        self.sound("wrong")
        self.shake(3)
        # two can happen to anybody, but whoever flies into everything gets him hotter
        self.wrong += 1
        much = 1 if self.wrong < 3 else 2
        self.temp = min(HOT, self.temp + much / 10)
        self.float("+0.%d" % much, (bead.x, 180 - bead.z), "bad")
        bead.vx, bead.vy = (bead.x - self.x) * 7, random.choice((-160, 160))

    def cools(self, much):
        much *= EASIER[min(3, self.lost_rounds)]
        if self.word != "OPHTHALMOLOGIST":
            # the last bit of his fever is hard to get, so the last word is always the one that does it
            much *= clamp((self.temp - 99.3) / 1.4, 0.2, 1)
        was, self.temp = self.temp, max(FINE, self.temp - much)
        for i, line in enumerate((102, 100.4, FINE + 0.04)):
            if i + 1 not in self.cooled and (was >= line > self.temp or i == 2 and self.temp <= FINE < was):
                self.cooled.append(i + 1)
                self.earn(i + 1)
                self.sound("win")

    def is_right(self, word):
        """His letters fly up to the board, the whole word lights up, and white cells clean up."""
        self.part, self.wants = "fly", None
        self.sound("win")
        says, teal = LEARN[word]
        self.call(says)
        for bead in self.free:
            self.run(self.pops(bead))
        string, self.string, self.free = self.string, [], []
        self.place.shines(1)
        cells = [Actor("cell", 680 + i * 26, 207, z=207 - 80 - i * 47 % 180, joint="middle", shadow=False, scale=0.8 + i % 3 * 0.2) for i in range(10)]
        for i in range(88 + 3 * len(word)):
            if i % 3 == 0 and i // 3 < len(string):
                self.run(self.comes_home(string[i // 3], i // 3, i // 3 in teal))
            if i == 44 + 3 * len(word):
                # the ones it's about hop once more
                for k, tile in enumerate(self.rack.tiles + self.rack.given):
                    if k in teal or not teal:
                        tile.up = 1
            for cell in cells:
                cell.x -= 15
                cell.z += 2.4 * math.sin(i * 0.2 + cell._id)
                cell.angle -= 6
                for germ in self.germs[:]:
                    if abs(germ.x - cell.x) < 20:
                        self.puffs(germ)
            yield
        for cell in cells:
            cell.remove()
        self.rack.leaves = True
        self.sound("rope")
        for i in range(16):
            yield
        self.rack.go()
        self.rack = None

    def comes_home(self, bead, k, teal):
        """One letter from his string flies up into its slot."""
        x, y = bead.x, 200 - bead.z
        for i in range(15):
            q = ((i + 1) / 15) ** 2
            u, v = self.rack.slot(k)
            bead.x, bead.z, bead.angle = x + (u - x) * q, 200 - y - (v - y) * q, bead.angle * 0.8
            yield
        bead.remove()
        self.rack.lights(k, teal)

    def pops(self, bead):
        """One bead is gone."""
        yield random.uniform(0, 0.2)
        self.fluff.fly(bead.x, 200 - bead.z, 205, random.uniform(-60, 60), -60, 0.5, 1.4)
        bead.remove()

    def travels(self, where):
        """On to the next part of him. Everything goes by, and then he's somewhere else."""
        self.part = "fly"
        old, self.place = self.place, where(self)
        if old:
            self.sound("wash")
            for i in range(46):
                k = i / 45
                k = k * k * (3 - 2 * k)
                old.slide, self.place.slide = -688 * k, 688 * (1 - k)
                # it goes by with everything that's in it, its lamps too
                old.step(1 / 60)
                self.wind[0] = -160 * math.sin(math.pi * k)
                self.fluff.fly(660, random.uniform(20, 280), 212, -900, random.uniform(-30, 30), 0.7, 1.6)
                yield
            old.go()
        self.wind, self.place.slide = [0, 0], 0

    def only_flies_by(self):
        """It's late, so nobody spells anything in the heart. Every beat pushes him through it, and all the fluff with him."""
        yield from self.travels(Heart)
        self.call("A heart beats 72 times a minute")
        for i in range(165):
            self.wind[0] = 60 + 330 * self.place.kick if self.x < 560 else 0
            if i % 5 == 0:
                self.fluff.fly(-10, random.uniform(40, 270), 212, 260 + 420 * self.place.kick, random.uniform(-50, 50), 1.3, 1.6)
            yield
        self.wind[0] = 0

    # ---- germs

    def germ_comes(self, i):
        """One more, from the side where he isn't."""
        if self.part == "word":
            self.germs.append(Germ(-20 if self.x > 320 else 660, 80 + 70 * i))
            self.sound("plop")

    def shows_space(self):
        """The key hangs at the first germs when they come close. Later he knows what it's for."""
        near = None
        if self.part == "word" and self.puffed < 2:
            near = next((g for g in self.germs if not g.loot and abs(g.x - self.x) < 130 and abs(g.y - g.z - self.y) < 110), None)
        if near and self.aims and abs(self.aims.x - near.x) < 70 and abs(self.aims.z - near.z) < 90:
            near = None         # the arrow hangs there already
        if near and (self.space is None or self.space.over_it is not near):
            if self.space:
                self.space.remove()
            self.space = KeyPlate("space", "Dash", near)
            self.space.over_it = near
        if self.space:
            if near:
                self.space.show("space", "Dash", now=self.rest <= 0)
            else:
                self.space.show()

    def chase(self, dt):
        self.shows_space()
        for germ in self.germs[:]:
            x, y = germ.x, germ.y - germ.z
            germ.angle = 14 * math.sin(self.time * 6 + germ._id)
            near = math.sqrt((x - self.tip[0]) ** 2 + (y - self.tip[1]) ** 2)
            if self.dash and near < 44 or near < 26 and germ.loot:
                self.puffs(germ, True)
                continue
            if germ.loot:
                # it swims off with the letter
                out = 1 if germ.out else -1
                germ.x += out * 74 * dt
                germ.z += 24 * math.sin(self.time * 4) * dt
                germ.loot.x, germ.loot.z = germ.x, germ.z - 10
                if not 0 < germ.x < 640:
                    letter = germ.loot
                    self.germs.remove(germ)
                    germ.remove()
                    letter.x = clamp(letter.x, 60, 580)
                    self.lets_go(letter)
                continue
            # two times in a word is enough, and nobody takes one while a white cell is bringing the next
            enough = self.stolen >= THEFTS or self.stolen and self.time - self.begun > 20 or self.brought
            last = self.string[-1] if self.string and self.part == "word" and not enough and not self.cells.has else None
            tx, ty = (last.x, 200 - last.z) if last else (320 + 200 * math.sin(self.time * 0.6 + germ._id), 150 + 70 * math.cos(self.time + germ._id))
            far = math.sqrt((tx - x) ** 2 + (ty - y) ** 2) or 1
            fast = 88 if last else 60
            germ.x += (tx - x) / far * fast * dt + self.wind[0] * 0.5 * dt
            germ.z -= (ty - y) / far * fast * dt + self.wind[1] * 0.5 * dt
            germ.picture = "germ_open" if last and far < 60 else "germ"
            if last and far < 15:
                self.steals(germ, last)

    def lets_go(self, bead):
        """A letter a germ had is free again. When the word is done nobody needs it any more."""
        if self.part == "word":
            bead.new = 0
            self.free.append(bead)
        else:
            bead.remove()

    def steals(self, germ, bead):
        self.stolen += 1
        self.string.remove(bead)
        self.rack.loses()
        germ.loot, germ.picture, germ.out = bead, "germ", germ.x > 320
        self.n -= 1
        # what it has glows, so he sees where it is
        self.wants, self.since, self.told = self.word[self.n], self.time, True
        self.slow = True
        self.sound("deny")
        germ.say("Mine!", 0.8)
        self.call("A germ has your %s. Fly into it!" % bead.letter)
        self.after(2.6, self.reminds, self.word)

    def puffs(self, germ, by_him=False):
        """Puff, and it's gone. What it had is free again."""
        self.sound("pop")
        self.burst("smoke", (germ.x, germ.y - germ.z), 6)
        if germ.loot:
            self.lets_go(germ.loot)
        if by_him:
            self.puffed += 1
            self.float("Puff", (germ.x, germ.y - germ.z - 14), "good")
        self.germs.remove(germ)
        germ.remove()

    # ---- the end

    def sneezes(self):
        """Something tickles. Three times it pulls, and then everything flies out of his nose."""
        self.part = "fly"
        self.says.alpha = 1
        self.call("It tickles. Hold on to your glass!")
        feather = Actor("feather", 690, 214, z=120, joint="middle", shadow=False, swings=16)
        self.sound("leaves")
        for i in range(50):
            feather.x -= 4.4
            feather.z += 1.6 * math.sin(i * 0.3)
            yield
        for n, text in enumerate(("Ah", "AH", "AAAH")):
            word = Words(text, 320, 150, size=3, color="#fff2d8")
            self.sound("sail")
            for i in range(38 + 8 * n):
                k = math.sin(math.pi * i / (38 + 8 * n))
                self.wind[0] = -(150 + 170 * n) * k
                self.place.pulls = 26 * k * (n + 1) / 2
                feather.x += (self.wind[0] * 0.5 + 60) / 60
                if i % 3 == 0:
                    self.fluff.fly(650, random.uniform(20, 280), 212, self.wind[0] * 2, random.uniform(-40, 40), 0.8, 1.5)
                yield
            self.wind[0] = 0
            word.remove()
            yield 0.16
        yield 0.55
        self.light = 2.6
        self.sound("big_sneeze")
        self.shake(13, 0.6)
        feather.remove()
        yield from self.flies_out()

    def flies_out(self):
        """It's morning. He flies out of the nose with everything that was in there."""
        self.place.go()
        self.cells.go()
        self.place, self.part, self.free_to_go, self.cells = None, "out", False, None
        self.darkness = 0
        for thing in (self.glass, self.thor, self.glow):
            thing.alpha = 0
        self.says.alpha = 0
        morning = Actor("bed_morning", 320, 342, layer="floor", shadow=False)
        self.face = Face(BED, 230, z=-4)
        self.face.beside = (150, -60)
        Actor("cover_gold", 320, 236, z=-142, shadow=False)
        self.face.feels("shut", 60)
        self.call("Bless you!")
        tuck = Actor("thor_tuck", BED, 262, z=150, joint="middle", shadow=False)
        flying = [[tuck, -60, -190, 1.0]]
        letters = "BLESSYOU" + "".join(self.done)[:15]
        for i, c in enumerate(letters):
            a = i * 2.4
            flying.append([Actor("bead-" + c.lower(), BED, 250, z=140, joint="middle", shadow=False, scale=0.5), 330 * math.cos(a), 210 * math.sin(a) - 60, 1.3])
        for i in range(9):
            a = i * 0.7 + 0.3
            flying.append([Actor("germ" if i % 2 else "cell", BED, 249, z=140, joint="middle", shadow=False, scale=0.5), 380 * math.cos(a), 230 * math.sin(a) - 40, 1.2])
        for i in range(12):
            self.fluff.fly(BED, 108, 251, random.uniform(-300, 300), random.uniform(-200, 100), 1.4, 2)
        for i in range(120):
            dt = 1 / 60
            slow = 1 if i < 8 else 0.28 if i < 74 else 1.1
            for it in flying:
                thing, vx, vy, big = it
                thing.x += vx * slow * dt
                thing.z -= vy * slow * dt
                it[2] += 330 * slow * slow * dt
                thing.scale = min(big, thing.scale + 1.6 * slow * dt)
                thing.angle += (260 if thing is tuck else 200) * slow * dt * (1 if vx > 0 else -1)
            self.face.look(tuck.x, 262 - tuck.z, dt)
            yield
        # he lands in the pillow, and the letters come down on the blanket
        tuck.remove()
        for it in flying[9:]:
            it[0].remove()
        thor = Actor("thor", 470, 262, z=250, face="south-west")
        yield thor.toss(470, 262, 0.35, 10)
        thor.thump(3)
        self.sound("cloth")
        for i, it in enumerate(flying[1:9]):
            bead = it[0]
            x, y = (BED - 72 + i * 36, 249) if i < 5 else (BED - 36 + (i - 5) * 36, 281)
            bead.scale, bead.angle, bead.y, bead.x, bead.z = 1.1, 0, 262 + i, x, 330
            bead.glide(x, 262 + i, 0.01)
            self.run(self.lands(bead, 262 + i - y))
            yield 0.09
        yield 0.7
        self.says = Words("%.1f" % self.temp, 508, 128, size=4, color="#8ff0d8" if self.temp < 100.4 else "#ffc070")
        self.sound("win" if self.temp < 102 else "right")
        self.face.feels("happy", 9)
        self.face.says("Ophthalmologist.", 2)
        yield 2.4
        if self.temp <= FINE + 0.04:
            title, line = "98.6, that's normal", "He doesn't have a fever anymore."
        elif self.temp < 100.4:
            title, line = "It isn't a fever anymore", "A fever starts at 100.4, and he's at %.1f." % self.temp
        else:
            title, line = "He's at %.1f" % self.temp, "A fever starts at 100.4, so he has to stay in bed."
        self.finish(title, line)

    def lands(self, bead, z):
        fast = 0
        while bead.z > z:
            fast += 14
            bead.z = max(z, bead.z - fast / 60)
            yield
        bead.pop(1.2)
        self.sound("tap")

    def demo(self):
        """Into his mouth, and then the first letters."""
        yield 1.4
        yield self.hold("right", 0.72)
        yield self.hold("down", 0.42)
        yield self.until(lambda: self.part == "word", 3)
        for i in range(8):
            right = next((b for b in self.free if b.letter == self.wants), None)
            if right:
                dx, dy = right.x - self.x, 200 - right.z - self.y
                if abs(dx) > 12:
                    yield self.hold("right" if dx > 0 else "left", abs(dx) / 250)
                if abs(dy) > 12:
                    yield self.hold("down" if dy > 0 else "up", abs(dy) / 250)
            yield 0.1
