"""Cheer, the first year. The stand yells a word down, Thor catches it in his megaphone and shouts back. He never sees the game."""
import random
from math import sin

from minigame import Actor, Game, KeyPlate, Line, Words, clamp, people, pick, pictures

people("girl-braids boy-teal-sweater girl-headscarf boy-teal-shirt counselor")

BEAT = 60 / 116
ALL = 56
ROWS = ((13, 110), (14, 143), (15, 176), (14, 209))        # how many people stand in a row, and how low their feet are
# who stands where, from the top left to the bottom right. nobody stands next to somebody who looks like them
SEATS = (6, 15, 33, 3, 38, 24, 4, 9, 26, 0, 40, 30, 1, 1, 35, 16, 39, 11, 41, 31, 42, 10, 36, 28, 39, 11, 20, 31,
         12, 37, 20, 8, 27, 17, 18, 22, 13, 32, 16, 37, 24, 15, 29, 14, 5, 30, 34, 23, 2, 7, 25, 3, 19, 21, 5, 33)
WHO = ["fan%d" % n for n in range(43)]
pictures("stand_fans.png", 64, 80, WHO + ["empty"] + [w + "up" for w in WHO] + ["empty-up"], whole=True)
pictures("stand_cards.png", 40, 46, ["calm%d" % n for n in range(ALL)] + ["roar%d" % n for n in range(ALL)], whole=True)
pictures("stand_superfan.png", 89, 89, ["super%d" % n for n in range(8)], whole=True)

BOXES = [103 + 62 * n for n in range(8)]
FLOOR, GRIP, BELL = 263, 49, 163                           # the top of the boxes, his paws over it, and where the megaphone opens
REACH, SPEED = 38, 310
ASLEEP, DIM = "#3a4068", "#66719c"
FLAGS = "flag-teal", "flag-gold", "flag-teal"
GOLD, TEAL, WHITE, PALE = "#ffd66b", "#7ff5e0", "#ffffff", "#e6edff"

GO, DEFENSE, HUSH, LETTERS, HILL = (("GO!", "PANTHERS!"),), (("DE!", "FENSE!"),), (("DE!", "fense"),), (("B!", "L!"), ("H!", "S!")), (("BUILD!", "BUILD"), ("THE!", "THE"), ("HILL!", "HILL"))
# from which beat to which, how long a bar is, the beats in it a word comes down on, how many beats it's in the air,
# how far away the next box is, and what they yell. BUILD THE HILL is slow two times, and then it gets fast
PARTS = ((4, 24, 4, (0,), 4, 2, GO), (24, 50, 4, (0, 2), 3, 2, DEFENSE), (54, 75, 4, (0, 2), 3, 3, HUSH), (82, 104, 4, (0, 2), 3, 3, LETTERS),
         (104, 127, 4, (0, 2, 3), 3, 3, LETTERS), (130, 147, 4, (0, 2), 3, 3, HUSH), (156, 172, 8, (0, 2, 4), 3, 3, HILL), (172, 187, 4, (0, 1, 2), 3, 3, HILL))


def flight(x0, y0, x, small, t):
    """Where a word is and how big, from whoever yells it (0) to the megaphone (1) and on to the box."""
    if t < 1:
        # never so high up that it's behind the line on top
        return x0 + (x - x0) * t, max(62, y0 + (BELL - y0) * t - 110 * t * (1 - t)), small + (1 - small) * t
    return x, BELL + (t - 1) * 2 * BEAT * 270, 1


def covers(text, size, x, y, scale):
    """The part of the picture that a word lies on."""
    half, tall = (1 + 2.3 * len(text)) * size * scale, 13.7 * size * scale
    return x - half, y - tall, x + half, y


class Word:
    """A word on its way down from somebody in the stand to a box."""

    def __init__(self, game, beat, box, who, shout, text, whisper, air=2, turn=0, row=None):
        self.beat, self.box, self.who, self.shout, self.whisper = beat, box, who, shout, whisper
        self.air, self.turn, self.row = air, turn, turn if row is None else row      # row is the first one of three that come down in a row
        self.x, self.x0, self.y0 = BOXES[box], who.x, who.y - 58
        self.small = 0.75 if whisper else 0.6
        self.sign = Words(text, self.x0, self.y0, 2 if whisper else 3, PALE if whisper else TEAL, scale=self.small, plate=True)
        self.spot = Actor("stand_spot", self.x, FLOOR + 4, shadow=False, alpha=0, scale=1.5, layer="screen")

    def way(self, now):
        """0 is up there with whoever yells it, 1 is the megaphone, and after that it falls on the box."""
        late = now - self.beat
        return clamp(1 + late / self.air, 0, 1) if late < 0 else min(2, 1 + late / 2)

    def moves_on(self, now, first=True):
        """Down to the megaphone, and then on to the box. True once it has hit it. Only the spot he needs first is bright."""
        t = self.way(now)
        self.spot.alpha, self.spot.scale = min(1, t * 5) * (1 if first else 0.35), 1.6 - 0.6 * min(1, t)
        self.sign.x, self.sign.y, self.sign.scale = flight(self.x0, self.y0, self.x, self.small, t)
        return self.sign.y > FLOOR - 4

    def room(self, now):
        """What it covers at a moment that's still to come."""
        return covers(self.sign.text, self.sign.size, *flight(self.x0, self.y0, self.x, self.small, self.way(now)))

    def goes(self):
        self.sign.remove()
        self.spot.remove()


class BackToTheGame(Game):
    title = "Back to the Game"
    how = "You're a cheerleader with your back to the game. Catch what they yell and shout back until all 56 people are up."
    controls = [("left right", "run"), ("space", "shout"), ("mouse", "run there, and click to shout")]
    arrows_by = "mouse"
    scene = "stand_night"
    goals = (12, 42, 54)
    instruments = "bass-drum"
    sounds_like = "stadium"
    moves = [("dust", 96, 62, 70, 70), ("dust", 258, 62, 70, 70), ("dust", 540, 62, 70, 70)]
    windows = ((467, 14, 69, 26),)

    def start(self):
        self.beat, self.box, self.off = 0, 4, False        # off is when he missed one, then the next one comes down close to him
        self.caught, self.sharp, self.shouted = 0, 0, 0                     # how many in a row he has caught, and shouted right on the beat
        self.words, self.full, self.fading = [], [], []    # what's in the air, what's in the megaphone, and what fades away
        self.cough, self.quiet, self.done, self.now, self.cards = 0, False, False, None, False
        self.pressed, self.got, self.pushed, self.row = False, 0, 0, 0
        self.ball = None
        self.extra = 0                                     # how many beats everything is later, because it waited for him
        self.patience = 7                                  # and how many seconds it waits for him in all
        self.warned, self.told = False, None
        self.easy = min(2, self.lost_rounds)
        self.reach = REACH + 5 * self.easy                 # after a lost round he catches more and hits the beat more easily
        self.near = 0.08 + 0.05 * self.easy
        self.takes = (5, 6, 2, 2) if self.easy else (3, 1, 1, 3)        # how many more get up with a wave, in the dark and with the superfan, and how many rows are far up
        self.grip, self.aside, self.lowers = GRIP, 0, False
        self.shows = False                                 # the start sign covers the boxes on the right
        self.lean, self.leaning, self.sunk, self.sinks, self.tilt, self.still = 0, 0, 0, 0, 0, 0
        self.song = self.hit = self.super = self.line = None
        self.plan, self.turn = [], 0
        for a, b, bar, beats, air, far, words in PARTS:
            if self.easy and words is LETTERS:
                beats = 0, 2
            if self.easy and words is HILL:
                bar, beats = 8, (0, 2, 4)
            self.plan += [(n, air, far, words, beats.index((n - a) % bar)) for n in range(a, b) if (n - a) % bar in beats]
        self.fans, self.rows, n = [], [], 0
        for row, (many, y) in enumerate(ROWS):
            line = []
            for i in range(many):
                x = 320 + (i - (many - 1) / 2) * 43
                line.append(Actor(WHO[SEATS[n]], x, y + 6, home=x, base=y, row=row, col=i, mood=0, seat=n, who=WHO[SEATS[n]], tint=ASLEEP, shadow=False, flip=n % 3 == 1))
                n += 1
            self.fans += line
            self.rows.append(line)
        self.sleeper = self.fans[0]
        # who holds which card at the end. there are 14 in every row then, so two people go up one row
        rows = [list(line) for line in self.rows]
        rows[1].append(rows[2].pop())
        rows[0].append(rows[1].pop(13))
        for row, line in enumerate(rows):
            for col, fan in enumerate(line):
                fan.card = row * 14 + col
        for n in (5, 18, 32, 47):
            self.fans[n].mood = 1
        for fan in self.fans:
            self.dress(fan)
        Actor("stand_rail", 320, 219, shadow=False)
        self.thor = Actor("stand_thor", BOXES[4], FLOOR, face="north")
        self.mega = Actor("stand_bell", BOXES[4], FLOOR - 1, z=GRIP, joint="bottom", shadow=False)
        self.many = Words("", 0, 0, 2, GOLD, alpha=0)
        self.key = KeyPlate(layer="screen")
        self.soon = []                                     # the two spots that come after BUILD
        self.team = [Actor(who, x, 303, face="north", home=x) for who, x in (("girl-braids", 16), ("boy-teal-sweater", 47), ("girl-headscarf", 593), ("boy-teal-shirt", 624))]
        for n, one in enumerate(self.team):
            one.pom = Actor("pom", shadow=False)
            one.attach(one.pom, 15 if n < 2 else -15, -34)
        self.moths = [Actor("butterfly", x, 22, tint="#d8c9a0", scale=0.5, shadow=False, base=x) for x in (121, 290, 578)]
        self.somebody = Actor("counselor", 486, 84, layer="behind", tint="#1d3346", shadow=False)
        self.tells()

    # ---- the stand

    def dress(self, fan):
        """What somebody looks like: asleep, awake, or up with both arms in the air."""
        fan.picture = fan.who + ("up" if fan.mood == 2 else "")
        fan.tint = None if fan.mood else ASLEEP
        fan.shines = 26 if fan.mood == 2 and self.darkness > 0.7 else 0
        fan.holds = FLAGS[fan.seat % 3] if fan.mood == 2 and fan.seat % 7 == 3 else None

    def lifts(self, fan, n):
        """Somebody gets shouted at. Once and they're awake, twice and they're up."""
        if fan is self.sleeper:
            return
        was, fan.mood = fan.mood, min(2, fan.mood + n)
        self.dress(fan)
        fan.hop(16 if fan.mood == 2 else 9, 0.32)
        if fan.mood == 2 and was < 2:
            self.burst("stars", (fan.x, fan.y - 50), 7)
        self.tells()

    def sits(self, some):
        """Somebody puts their arms down again, or sits down."""
        for fan in some:
            if fan.mood:
                fan.mood -= 1
                self.dress(fan)
        self.tells()

    def tells(self):
        self.score = sum(f.mood == 2 for f in self.fans)
        if self.line:
            self.call(self.line, "%d of 56 people are up" % self.score)

    def orders(self, line):
        self.line = line
        self.tells()

    def next_up(self, x, many):
        """Who a shout goes to: whoever is right over him and isn't up yet, from the front row to the top."""
        left = [f for f in self.fans if f.mood < 2 and f is not self.sleeper]
        left.sort(key=lambda f: (int(abs(f.home - x) / 32), -f.row, f.mood))
        return left[:many]

    def follows(self):
        """The whole stand looks after the ball. That's all anybody down here ever sees of the game."""
        way = 1
        while not self.done:
            yield random.uniform(2.6, 4)
            if self.quiet or self.beat > 150:
                continue
            way = -way if random.random() < 0.7 else way
            ball = Actor("stand_football", 320 - way * 380, 150, tint="#05070d", alpha=0.35, scale=2, layer="air", shadow=False, angle=20)
            ball.glide(320 + way * 400, 120, 1.5)
            self.leaning = way
            yield 1.3
            self.leaning = 0
            yield 0.4
            ball.remove()

    # ---- what he does

    def press(self, key):
        if key == "space":
            self.shouts()

    def click(self, x, y, thing):
        self.shouts()

    def shouts(self):
        self.pressed = True
        if self.done or self.time < self.cough:
            return
        if self.now:
            self.now = "yes"
            return
        if not self.full:
            # one wrong press is nothing, a row of them takes his voice away for longer
            self.cough = self.time + (2 if self.time - self.cough < 0.8 and self.shouted else 0.7)
            self.thor.say("Catch a word first!" if self.shouted < 3 else "Ahem!", 1 if self.shouted < 3 else 0.6)
            self.thor.wiggle()
            self.burst("smoke", (self.thor.x, BELL + 6), 4)
            self.sound("deny")
            return
        if self.quiet:
            return self.too_loud()
        late = (self.beat - round(self.beat)) * BEAT
        sharp = self.shouted < 2 or abs(late) <= self.near
        if not sharp:
            self.lets_him_know("A bit late" if late > 0 else "A bit early")
        elif self.shouted in (2, 3, 4):
            self.lets_him_know("On the drum!", GOLD)
        self.let_go(2 if sharp else 1)

    def hints(self):
        """The key he needs now, beside him in front of the wall, where it covers nobody."""
        self.key.show()
        if self.now or self.cards:
            if self.now != "yes" and not self.pressed:
                self.plate("space", "Shout", 1)
            return
        if self.done:
            return
        word = min(self.words, key=lambda w: w.beat) if self.words else None
        away = word.x - self.thor.x if word else 0
        # he can shout any time, but the word only comes down once
        if abs(away) > self.reach - 8 and (not self.full or self.quiet or self.beat > word.beat - 1.6):
            if self.caught < 6:
                self.plate("right" if away > 0 else "left", "Run", 1 if away > 0 else -1)
        elif self.full and not self.quiet and (self.sharp < 4 or self.beat - self.got > 2):
            self.plate("space", "Shout", 1)

    def lets_him_know(self, text, color=PALE):
        """What was off, or that it was right, on the other side of him than the key. It fades away by itself."""
        if self.told:
            self.told[0].remove()
            self.fading.remove(self.told)
        self.told = [Words(text, self.thor.x, 246, 2, color, plate=True, layer="screen"), 1.2, 0.4]
        self.fading.append(self.told)
        self.beside()

    def beside(self):
        """The word goes along with him, and never lies on the key."""
        half, key, side = 8 + 4.7 * len(self.told[0].text), self.key, 1 if self.key.text and self.key.x < self.thor.x else -1
        x = self.thor.x + (40 + half) * side
        if not half < x < 640 - half:
            x = self.thor.x - (40 + half) * side
            if key.text:
                x = key.x - ((54 if "Shout" in key.text else 36) + half) * side
        self.told[0].x = x

    def plate(self, key, word, side):
        x = self.thor.x + 88 * side
        self.key.x, self.key.y = x if 50 < x < 590 else self.thor.x - 88 * side, 246
        self.key.show(key, word)

    def let_go(self, much):
        """Everything that's in the megaphone goes up, one word for each person."""
        words, self.full = self.full, []
        self.shouted += 1
        who = self.next_up(self.thor.x, len(words))
        if self.super and abs(self.super.x - self.thor.x) < 46:
            who = [self.super] + who[1:]
        self.mega.pop(1.5)
        self.arcs(self.thor.x, GOLD if much == 2 else WHITE, much)
        # the word for the highest row goes first, so you can read all of them
        for n, (word, to) in enumerate(zip(words, who[::-1])):
            if n:
                self.after(0.1 * n, self.goes_up, word, to, much, n)
            else:
                self.goes_up(word, to, much)
        self.sound("hey")
        self.sharp = self.sharp + 1 if much == 2 else 0
        if much == 2:
            if self.sharp % 5 == 0:
                self.run(self.wave())
        self.counts()

    def wave(self):
        """Five shouts right on the beat start the wave. It goes through the stand from one side to the other and takes some of them with it."""
        self.cheer([])
        self.float("The wave!", (320, 60), "good")
        late = pick([f for f in self.fans if f.mood < 2 and f is not self.sleeper], self.takes[0])
        for col in range(16):
            for f in self.fans:
                if col * 43 - 24 <= f.home < col * 43 + 19:
                    if f in late:
                        self.lifts(f, 1)
                    elif f.mood:
                        f.hop(20, 0.36)
            yield 0.05

    def arrives(self, fan, much, sign):
        sign.remove()
        if fan not in self.fans:
            return self.throws_up(much)
        # whoever sits far up only hears half of it, so they wake up first. in the dark it's so quiet that everybody hears him
        self.lifts(fan, 1 if fan.row < self.takes[3] and self.darkness < 0.7 else much)
        if self.darkness > 0.7 and much == 2:
            # in the dark a whole block gets up behind him, from the front row to the top
            block = [f for f in self.fans if f is not fan and f.mood < 2 and abs(f.home - fan.home) < 34][-self.takes[1]:]
            for n, f in enumerate(sorted(block, key=lambda f: -f.row)):
                self.after(0.07 * n + 0.07, self.lifts, f, 1)
        self.hit = fan, self.beat
        for f in self.fans:
            if f is not fan and f.mood == 2 and abs(f.x - fan.x) < 60 and abs(f.row - fan.row) < 2:
                f.hop(8, 0.25)
        self.sound("step_metal")

    def goes_up(self, word, to, much, n=0):
        """One word flies out of the megaphone to the one it's for."""
        sign = Words(word, self.thor.x, BELL - 14, 3 if much == 2 else 2, GOLD if much == 2 else WHITE)
        sign.glide(to.x, to.y - 48, 0.26)
        sign.grow(0.6, 0.26)
        self.after(0.26, self.arrives, to, much, sign)
        if n:
            self.mega.pop(1.3)

    def arcs(self, x, color, much):
        """Three thin arcs that fly out of the megaphone."""
        points = []
        for r in (16, 26, 36)[:much + 1]:
            points += [(x + r * a, BELL - 22 - r * b) for a, b in ((-0.8, 0.45), (-0.45, 0.8), (0, 0.95), (0.45, 0.8), (0.8, 0.45))] + [None]
        line = Line(points, color, 3 if much == 2 else 2, layer="air")
        line.glide(0, -70, 0.35)
        self.fading.append([line, 0.35, 0.35])

    def too_loud(self):
        """He shouts while everybody is quiet. The first time they only tell him."""
        if not self.warned:
            self.warned = True
            self.sound("gasp")
            for n in (11, 20, 35, 50):
                self.fans[n].say("Shhh!", 1.2)
            self.thor.say("Not yet!", 1)
            self.cough = self.time + 0.5
            return
        self.full = []
        self.shake(5, 0.3)
        self.sound("gasp")
        for n in (11, 20, 35, 50):
            self.fans[n].say("Shhh!", 1.2)
        ups = [f for f in self.fans if f.mood == 2]
        ups.sort(key=lambda f: abs(f.x - self.thor.x))
        self.sits(ups[:4])
        self.cough = self.time + 0.8
        self.counts()

    def counts(self):
        """How many words are in the megaphone. It gets bigger with every one of them."""
        n = len(self.full)
        self.many.text, self.many.alpha = str(n), 1 if n > 1 else 0
        self.mega.picture = "stand_bell_full" if n else "stand_bell"
        self.mega.scale = 1 + min(0.36, 0.03 * n)

    def throws(self):
        """Somebody yells the next word. It's whoever just got shouted at, or somebody over the box it comes down on."""
        beat, air, far, words, n = self.plan[self.turn]
        beat += self.extra
        self.turn += 1
        hill = words is HILL
        if hill and n:
            self.box += self.way
        else:
            here = min(range(8), key=lambda k: abs(BOXES[k] - self.thor.x)) if self.off else self.box
            far = 1 if self.off else min(far, 1 + self.caught // 2)
            self.way = 1 if here < 3 else -1 if here > 4 else random.choice((-1, 1))
            can = [k for k in range(5 if self.shows else 8) if 1 <= abs(k - here) <= far and (not hill or 0 <= k + 2 * self.way < 8)]
            self.box = random.choice(can) if self.turn > 1 and can else here
            if hill and can:
                # the three words come down where most people still sit
                self.box = max(can, key=lambda k: sum(f.mood < 2 for f in self.fans if -40 < (f.home - BOXES[k]) * self.way < 164))
        self.off = False
        if hill:
            # all three spots are there from the start, so he sees which way it goes
            if not n:
                self.row = self.turn
                self.soon = [Actor("stand_spot", BOXES[self.box + k * self.way], FLOOR + 4, shadow=False, alpha=0.35, layer="screen") for k in (1, 2)]
            elif self.soon:
                self.soon.pop(0).remove()
        whisper = words is HUSH
        shout, text = words[n if hill else (self.turn - 1) % len(words)]
        near = [f for f in self.fans if abs(f.home - BOXES[self.box]) < 90 and f is not self.sleeper]
        near.sort(key=lambda f: (-f.mood, random.random()))
        if self.hit and self.beat - self.hit[1] < 1.9 and not hill:
            near.insert(0, self.hit[0])
        who = self.in_the_clear(near, beat, text, whisper, air)
        self.hit = None
        who.hop(10, 0.3)
        if not who.mood:
            who.mood = 1
            self.dress(who)
        self.words.append(Word(self, beat, self.box, who, shout, text, whisper, air, self.turn, self.row if hill else None))

    def in_the_clear(self, near, beat, text, whisper, air):
        """The first one whose word doesn't fly over a word that's on its way already."""
        size, small, x = 2 if whisper else 3, 0.75 if whisper else 0.6, BOXES[self.box]
        busy = [(k / 5, [w.room(beat - air + air * k / 5) for w in self.words if beat - air + air * k / 5 < w.beat + 0.3]) for k in range(5)]
        if not any(rooms for t, rooms in busy):
            return near[0]
        best, least = near[0], 1e9
        for f in near:
            much = 0
            for t, rooms in busy:
                a, b, c, d = covers(text, size, *flight(f.x, f.y - 58, x, small, t))
                for e, g, h, i in rooms:
                    much += max(0, min(c, h) - max(a, e)) * max(0, min(d, i) - max(b, g))
            if much < least:
                best, least = f, much
            if not much:
                break
        return best

    def catches(self, word):
        word.goes()
        self.words.remove(word)
        self.full.append(word.shout)
        self.caught += 1
        self.got = self.beat
        self.mega.pop(1.3)
        self.sound("catch")
        self.counts()

    def drops(self, word):
        """Nobody was there, and it goes splat."""
        if self.time >= self.cough:
            off = word.x - self.thor.x
            self.lets_him_know("Too late" if abs(off) > 130 else "Too far left" if off > 0 else "Too far right")
        word.goes()
        flat = Words(word.sign.text, word.x, FLOOR + 6, word.sign.size, word.sign.color, angle=random.choice((-14, 14)))
        self.fading.append([flat, 0.5, 0.5])
        self.words.remove(word)
        self.off, self.caught, self.sharp = True, 0, 0
        self.burst("dust", (word.x, FLOOR), 8)
        self.sound("splash")
        # whoever yelled it goes back to sleep. somebody who's up already only lets their arms hang for a moment
        if word.who.mood == 2:
            word.who.picture = word.who.who
            self.after(1.2, self.dress, word.who)
        else:
            self.sits([word.who])

    def update(self, dt):
        self.beat += dt / BEAT
        self.counted(int(self.beat) != int(self.beat - dt / BEAT))
        if self.done:
            self.hints()
            return self.carries(0)
        self.holds_on(dt)
        while self.turn < len(self.plan) and self.beat >= self.plan[self.turn][0] + self.extra - self.plan[self.turn][1]:
            self.throws()
        awake = self.time >= self.cough
        was = self.thor.x
        if awake:
            self.thor.steer(SPEED, (86, FLOOR, 554, FLOOR))
        go = self.thor.x - was
        self.stands_or_runs(go)
        for n, word in enumerate(list(self.words)):
            down = word.moves_on(self.beat, n == 0)
            if awake and self.beat >= word.beat - 0.12 and abs(word.x - self.thor.x) <= self.reach:
                self.catches(word)
            elif down:
                self.drops(word)
        self.carries(clamp(go * 3, -13, 13))
        self.hints()
        if self.told:
            self.beside()

    def holds_on(self, dt):
        """The first three words wait for him, until he's there and until he has shouted. Everything else gets later by whole beats, so the drum stays right."""
        if self.turn > 3 or self.patience <= 0:
            return
        if self.words and self.beat >= self.words[0].beat:
            self.patience -= dt
            self.words[0].beat += dt / BEAT                # it stays up there in front of the megaphone
            self.pushed += dt / BEAT
            while self.pushed > 0:
                self.pushed -= 1
                self.extra += 1
        elif self.full and self.turn < len(self.plan) and self.beat >= self.plan[self.turn][0] + self.extra - self.plan[self.turn][1]:
            self.patience -= BEAT
            self.extra += 1

    def stands_or_runs(self, go):
        """When he stands there he has both arms up. When he runs he needs them."""
        self.still = 0 if abs(go) > 0.5 else self.still + self.dt
        if go > 0.5 or go < -0.5:
            self.thor.picture, self.thor.face = "thor", "east" if go > 0 else "west"
        elif self.still > 0.05:
            self.thor.picture, self.thor.face = "stand_thor", "north"

    def carries(self, way):
        """The megaphone goes with him. It leans back a little when he runs, and it rattles when too many words are in it."""
        self.tilt += (-way - self.tilt) * min(1, self.dt * 14)
        rattles = sin(self.time * 46) * min(9, len(self.full)) if self.quiet or self.now else 0
        self.mega.shines = 14 + 7 * len(self.full) if self.quiet and self.full else 0
        if self.lowers:
            self.grip, self.aside = max(0, self.grip - 150 * self.dt), min(36, self.aside + 110 * self.dt)
            self.mega.y = FLOOR + 1
        self.mega.x, self.mega.z, self.mega.angle = self.thor.x + self.aside, self.grip, self.tilt + rattles
        if self.ball:
            self.ball.x, self.ball.y, self.ball.z = self.mega.x, self.mega.y - 0.5, self.mega.z + 44
        self.many.x, self.many.y = self.thor.x + 34, BELL + 2

    def counted(self, new):
        """Everything that goes along with the beat, and the stand that leans after the ball."""
        if new:
            n = int(self.beat)
            for f in pick([f for f in self.fans if not f.mood], 2):
                f.flip = not f.flip
            if self.full:
                self.mega.pop(1.14)
                if not self.quiet and "Shout" in self.key.text:
                    self.key.scale = 1.25                  # the key jumps on every drum, and that's when to press it
            for f in self.fans:
                if f.mood == 2 and not self.quiet and (f.row + n) % 2 == 0:
                    f.hop(5, 0.24)
            if not self.quiet:
                for k, one in enumerate(self.team):
                    if (k + n) % 2 == 0:
                        one.hop(8, 0.26)
        self.lean += (self.leaning - self.lean) * min(1, self.dt * 4)
        self.sunk += (self.sinks - self.sunk) * min(1, self.dt * 6)
        # one row in every step is enough, and nobody sees it
        for f in [] if self.cards else self.rows[int(self.time * 60) % 4]:
            f.x, f.y, f.angle = f.home + 4 * self.lean, f.base + self.sunk + (0 if f.mood else 6), 5 * self.lean
        for it in list(self.fading):
            it[1] -= self.dt
            it[0].alpha = clamp(it[1] / it[2], 0, 1)
            if it[1] <= 0:
                it[0].remove()
                self.fading.remove(it)
                if it is self.told:
                    self.told = None
        for n, m in enumerate(self.moths):
            m.x, m.y = m.base + 14 * sin(self.time * (2.1 + n)), 24 + 7 * sin(self.time * (3.3 + n))
            m.picture = "butterfly" if int(self.time * 9 + n) % 2 else "butterfly-shut"

    # ---- the evening

    def upto(self, beat):
        yield self.until(lambda: self.beat >= beat + self.extra)

    def drums(self, on=True):
        """The band's big drum on every count, because he has to shout right on it."""
        if self.song:
            self.song.stop()
        self.song = self.music({"bass-drum": "x x x x"}, speed=116, loud=0.6, again=True) if on else None

    def demo(self):
        """Behind the start sign he catches a few of them and shouts them back."""
        self.shows = True
        while True:
            yield self.until(lambda: self.words)
            word = self.words[0]
            far = word.x - self.thor.x
            if abs(far) > 12:
                yield self.hold("right" if far > 0 else "left", abs(far) / SPEED)
            yield self.until(lambda: self.full or word not in self.words)
            yield self.until(lambda: self.beat % 1 < 0.1)
            yield self.tap("space")

    def play(self):
        self.run(self.follows())
        self.run(self.snores())
        self.drums()
        yield from self.learns()
        self.orders("Catch every word and shout it back")
        yield from self.upto(22)
        self.orders("They have the ball. Keep shouting!")
        yield from self.upto(50)
        self.sound("whistle")
        self.fans[45].say("They couldn't hear a thing!", 1.8)
        self.cheer([f for f in self.fans if f.mood], 1.2)
        yield from self.upto(52)
        yield from self.hush(76)
        self.orders("Shout near the teal fan for more")
        self.drums()
        self.run(self.superfan())
        yield from self.upto(128)
        self.run(self.phone())
        yield from self.hush(148)
        self.run(self.flies())
        yield from self.dark()
        yield from self.upto(188)
        yield from self.roar()

    def learns(self):
        """One thing at a time: stand on the spot, shout, run to the next spot, shout."""
        for line in ("Stand on the yellow spot", "Run to the yellow spot"):
            self.orders(line)
            yield self.until(lambda: self.full or self.turn > 3)
            self.orders("Now shout it back on the drum")
            yield self.until(lambda: not self.full or self.turn > 3)

    def hush(self, end):
        """We have the ball, so everybody has to be quiet. He keeps every word until it's over."""
        self.quiet, self.sinks, self.darkness = True, 8, 0.42
        self.orders("Our ball! Catch words, but don't shout")
        self.warned = False
        for n in (2, 24, 38, 51):
            self.fans[n].say("Shhh!", 1.4)
        self.drums(False)
        yield from self.upto(end)
        self.now, self.sinks, self.darkness = "now", -4, 0
        self.quiet = False
        self.orders("Now! Shout!")
        self.pressed = False
        self.sound("whistle")
        for f in self.fans:
            if f.mood:
                f.hop(18, 0.4)
        yield self.until(lambda: self.now == "yes", 5 * BEAT)
        self.sinks = 0
        if self.now == "yes" and self.full:
            self.shake(8, 0.4)
            self.after(0.3, self.cheer, [])
            self.now = None
            self.let_go(2)
        elif self.full:
            self.thor.say("Gulp.", 1)
            self.full = []
            self.counts()
        self.now = None
        yield from self.upto(end + 3)

    def phone(self):
        """It's completely quiet, and then somebody's phone buzzes."""
        yield from self.upto(137)
        whose = self.fans[21]
        for n in range(3):
            self.sound("phone_buzz")
            whose.say(None, None if n < 2 else 0.8, "notes")
            whose.hop(8, 0.2)
            for f in self.fans:
                f.flip = f.x < whose.x
            yield 2 * BEAT
        whose.say("Sorry.", 1.4)

    def flies(self):
        """And then everything goes up in the air that somebody had in their hands."""
        for n, thing in enumerate(("chips", "straw-hat", "lemonade", "stand_shoe", "pizza", "straw-hat")):
            who = self.fans[(7 + 9 * n) % ALL]
            it = Actor(thing, who.x, who.y - 40, layer="air", shadow=False)
            it.toss(clamp(who.x + random.randint(-150, 150), 30, 610), 330, 1.3, 120)
            it.turn(random.choice((-500, 500)), 1.3)
            self.after(1.4, it.remove)
            yield 0.12

    def paces(self):
        """Whoever has the microphone up in the press box can't sit still either."""
        x = 518 if self.somebody.x < 500 else 486
        self.somebody.flip = x < 500
        self.somebody.glide(x, 84, 1.6)

    def snores(self):
        """The one at the top left sleeps through everything, and somebody always loses some popcorn over the railing."""
        while not self.done:
            yield 1.7
            self.paces()
            who = self.rows[3][random.randrange(14)]
            for n in range(3):
                corn = Actor("stand_popcorn", who.x + random.randint(-8, 8), who.y - 34, layer="air", shadow=False)
                corn.toss(corn.x + random.randint(-14, 14), 252, 0.8, 16)
                self.after(0.8, corn.remove)
            yield 1.7
            self.float("z", (self.sleeper.x - 4, self.sleeper.y - 62))

    def superfan(self):
        """He runs along the front row, and whatever he gets he throws up through everybody behind him."""
        self.super = Actor("super0", 40, 216, shadow=False, row=3, mood=0)
        way = 1
        while self.beat < 127 + self.extra:
            x = self.super.x + way * random.choice((62, 62, 124))
            if not 90 < x < 550:
                way = -way
                continue
            self.super.glide(x, 216, BEAT * 1.6)
            for n in range(8):
                self.super.picture = "super%d" % n
                yield BEAT * 0.25
        gone, self.super = self.super, None
        yield gone.glide(700, 216, 1)
        gone.remove()

    def throws_up(self, much):
        if not self.super:
            return
        x = self.super.x
        self.super.hop(24, 0.4)
        self.float("PANTHERS!", (self.super.x, self.super.y - 92), "good")
        for n, f in enumerate(sorted([f for f in self.fans if abs(f.home - x) < 24 and f is not self.sleeper], key=lambda f: -f.row)):
            self.after(0.09 * n, self.lifts, f, min(much, self.takes[2]))

    def dark(self):
        """Somebody turns off the lights, and only the phones are left."""
        self.orders("Catch BUILD, THE, HILL, then shout!")
        for n, much in enumerate((0.3, 0.55, 0.74)):
            self.darkness = much
            self.sound("breaker")
            self.shake(3, 0.15)
            yield BEAT
        self.fans[23].say("Who turned off the lights?", 1.8)
        for f in self.fans:
            self.dress(f)
        self.thor.shines = 56
        self.drums()

    def roar(self):
        """Nobody answers any more. Then everybody holds up a card."""
        self.done, self.line = True, None
        self.drums(False)
        self.call()
        for word in self.words:
            word.goes()
        self.words, self.full = [], []
        self.counts()
        way = 196 - self.thor.x
        self.thor.picture, self.thor.face = "thor", "east" if way > 0 else "west"
        yield self.thor.glide(196, FLOOR, 0.1 + abs(way) / SPEED)
        self.thor.picture, self.thor.face = "stand_thor", "north"
        yield 1.1
        self.leaning = self.lean = 0
        self.sound("page")
        self.cards = True
        for col in range(14):
            for f in self.fans:
                if f.card % 14 == col and f.mood:
                    self.holds_up(f, "calm")
            self.sound("card")
            yield 0.05
        self.pressed = False
        yield self.until(lambda: self.pressed, 3)
        self.pressed = True
        self.mega.pop(1.8)
        self.shake(12, 1.4)
        self.darkness = 0
        self.cheer([])
        self.run(self.blast())
        for col in range(14):
            for f in self.fans:
                if f.card % 14 == col and f.mood:
                    self.holds_up(f, "roar")
            yield 0.03
        # it goes through the cards two more times, like wind through a flag
        for turn in range(2):
            for col in range(14):
                for f in self.fans:
                    if f.card % 14 == col and f.mood:
                        f.hop(9, 0.26)
                yield 0.055
        yield 0.5
        # their kick comes down out of the dark, right into his megaphone
        ball = Actor("stand_football", 236, 140, z=170, scale=1.6, layer="air", shadow=False)
        ball.turn(700, 0.8)
        yield ball.toss(self.thor.x, BELL + 6, 0.8, 20)
        ball.layer, ball.angle = None, 70
        self.ball = ball
        self.sound("backboard")
        self.mega.pop(1.6)
        self.shake(4, 0.2)
        self.cards, self.sleeper.mood = False, 2
        for f in self.fans:
            f.x, f.y = f.home, f.base
            self.dress(f)
        self.tells()
        self.cheer([f for f in self.fans if f.mood], 3)
        yield 0.5
        self.lowers = True
        self.thor.picture, self.thor.face = "thor", "south"
        self.thor.say("Did we win?", 1.5)
        yield 1.7
        # he sits so high up that his bubble would be behind the stars, so he comes down a little first
        for _ in range(6):
            self.sleeper.base += 2
            yield
        self.sleeper.say("What did I miss?", 2)
        yield 2.1
        self.finish("That was the game!", "%d of 56 people got up." % self.score, "You didn't see a single play.")

    def blast(self):
        """Everything that's loose flies at us."""
        for n in range(9):
            for r in (30, 46, 62):
                line = Line([(320 + (r + 14 * n) * a, 176 + (r + 14 * n) * b) for a, b in ((-0.95, 0.3), (-0.7, 0.7), (-0.35, 0.93), (0, 1), (0.35, 0.93), (0.7, 0.7), (0.95, 0.3))], TEAL, 2, layer="air")
                self.fading.append([line, 0.22, 0.22])
            self.burst("confetti", (random.randint(40, 600), random.randint(60, 190)), 8)
            it = Actor(random.choice(("stand_popcorn", "pom", "straw-hat", "pom")), random.randint(120, 520), 190, layer="air", shadow=False)
            it.toss(it.x + (it.x - 320) * 1.2, 350, 1, 90)
            it.turn(random.choice((-400, 400)), 1)
            self.after(1, it.remove)
            yield 0.16

    def holds_up(self, fan, face):
        fan.picture, fan.tint, fan.angle, fan.flip, fan.holds = "%s%d" % (face, fan.card), None if fan.mood == 2 else DIM, 0, False, None
        fan.x, fan.y = 60 + 40 * (fan.card % 14), 90 + 46 * (fan.card // 14)
        fan.hop(6, 0.2)
