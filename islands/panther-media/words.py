"""Year 2. What Would You Do? What people say flies out of their mouths, everybody's words in another way, and he catches it with the microphone."""
import math
import random

from minigame import Actor, Game, Line, Words, clamp, people, pictures

people("boy-green-hoodie boy-knit-hat boy-letterman girl-braids girl-curls girl-blond-curls girl-red-braids boy-red-hair girl-goggles boy-backpack")
HOME = people("boy-teal-shirt girl-rain-jacket boy-teal-hat girl-headscarf boy-blond-letterman girl-blue-rain-jacket boy-gray-jersey girl-curls")
SEATS = "abcdefghi"
pictures("row.png", 50, 72, ["row-%s-%s" % (who, way) for who in SEATS for way in ("back", "left", "right", "front")])
FLOOR = 250                                          # where people stand
GOLD, RED = "#ffd98a", "#d8553d"
LOUD, FINE = 0.75, 1.6                               # so many seconds a word is loud, and so many it's still good
STEPS = [(397 + 17.6 * i, 137 + 13.75 * i) for i in range(9)]    # the black stairs, from the top to the bottom
CIRCLE = [(math.cos(k * math.pi / 16), math.sin(k * math.pi / 16)) for k in range(33)]
ROWDY = ("ACHOO", "HONK", "CLANG", "WOOF", "RIIING", "LA LA LA")
NOISY = "#ff8a6a"
CALM, BIG, SMALL, QUICK, SUNG, HIGHUP, GREY = "#fff3d6", "#ffcf5a", "#9fd8ff", "#ffffff", "#ff9ecb", "#ffb27a", "#a9a3b5"


def wide(text):
    """How many pixels a line of size 2 takes, because an I is thinner than an M."""
    return sum([6 if c == "I" else 4.5 if c in ".," else 9 for c in text])


class Caption:
    """What people read at home. Everything he caught is white, and every noise in it is orange."""
    def __init__(self, y, lead="LIVE"):
        self.y, self.lead, self.long, self.loud = y, lead, 0, []
        self.line = Words("", 320, y, 2, "#fff6e2", plate=True)
        self.live = Words(lead, 0, y, 2, "#ff6a55", plate=True, alpha=0)

    def show(self, said):
        for one in self.loud:
            one.remove()
        self.loud, words = [], [w for w in said if w]
        while wide(" ".join(words)) > 470:               # when it gets too long, the first words go
            words.pop(0)
        self.line.text = " ".join(words)
        self.long = wide(self.line.text)
        x = 320 - self.long / 2
        self.live.x, self.live.alpha = x - 30, 1 if words and self.lead else 0
        for word in words:
            if word in ROWDY:
                self.loud.append(Words(word, x + wide(word) / 2, self.y + 0.2, 2, NOISY, z=0.2, plate=True))
            x += wide(word) + 9

    def pops(self):
        for one in self.loud:
            one.pop(1.5)
            one.wiggle()


class Hall(Game):
    title = "What Would You Do?"
    how = "You hold the microphone. Catch what people say, but keep the microphone out of the golden corners, or everybody at home sees it."
    controls = [("arrows", "move the microphone"), ("mouse", "moves it too")]
    scene = "hall1"
    goals = (31, 48, 64)
    moves = []
    sounds_like = "class"
    school = "What Would You Do? was a part of Good Morning Bonney Lake, our school's own show."

    def start(self):
        self.lights = [Actor("hall%d" % n, 320, n / 10, z=n / 10 - 342, layer="floor", shadow=False, alpha=0) for n in (2, 3)]
        self.evening = 0
        self.dust = [Actor("mote", random.uniform(0, 640), random.uniform(20, 240), layer="air", shadow=False) for _ in range(16)]
        # two people walk about on the gallery, behind the railing
        self.rail = Actor("rail", 265, 138, z=8, shadow=False)
        self.upstairs = [Actor(name, x, 136, shadow=False, tint="#9a86a4") for name, x in (("boy-gray-jersey", 176), ("boy-teal-hat", 300))]
        for one in self.upstairs:
            one.wait = 1 + 3 * random.random()
        self.horn = Actor("horn", 387, 186, z=0, shadow=False)
        self.tx, self.ty, self.x, self.y, self.vx, self.vy, self.long = 320, 150, 320, 150, 0, 0, 0
        self.used = None
        self.thor = Actor("thor", 320, 304, face="north", shadow=False)
        self.thor.attach(Actor("phones", shadow=False), 0, -38)
        self.pole = Actor("boom_pole", 320, 299, joint="top", shadow=False)
        self.mic = Actor("fluffy", 320, 165, joint=(29, 28), layer="air", shadow=False)
        self.chairs = [Actor("chairs_left", 82, 330, shadow=False), Actor("chairs_right", 536, 330, shadow=False)]
        self.heads = []
        for i, x in enumerate((36, 118, 190, 446, 522, 604)):
            one = Actor("row-%s-back" % SEATS[i], x, 324 + 4 * (i % 2), shadow=False)
            one.who, one.wait = SEATS[i], random.random()
            self.heads.append(one)
        self.air, self.rings, self.frames, self.said, self.tapes = [], [], [], [], []
        self.deaf, self.peek, self.saw, self.all, self.got, self.told = 0, 0, 0, 0, 0, False
        self.asked, self.inside = None, False
        self.live = Caption(299)

    # ---- the microphone hangs on a long pole that bends

    def update(self, dt):
        self.pulls(dt)
        self.swings_(dt)
        for f in self.frames:
            f.x, f.y = f.who.x, f.who.y - f.who.z - f.up
        self.watched(dt)
        for w in list(self.air):
            self.flies(w, dt)
        for r in list(self.rings):
            self.rises(r, dt)
        self.breathes(dt)

    def breathes(self, dt):
        """The sun goes down while they film, dust floats in the light, and the front row turns to whoever talks."""
        a, b = self.lights
        a.alpha += (max(min(0.8, self.time / 90), self.evening) + 0.05 * math.sin(1.3 * self.time) - a.alpha) * min(1, dt * 2)
        b.alpha += ((1 if self.evening > 1 else 0) - b.alpha) * min(1, dt * 1.6)
        for i, one in enumerate(self.dust):
            one.x += (5 + i % 4) * dt + 6 * math.sin(self.time * 0.7 + i) * dt
            one.y += (3 + i % 3) * dt
            if one.y > 244 or one.x > 650:
                one.x, one.y = random.uniform(-20, 600), random.uniform(0, 60)
            one.alpha = 0.35 + 0.3 * math.sin(self.time * (1 + 0.1 * i) + 2 * i)
        for one in self.upstairs:
            one.wait -= dt
            if one.wait < 0:
                one.wait = random.uniform(3.5, 7)
                one.glide(random.uniform(150, 330), one.y, 3)
        for one in self.heads:
            one.wait -= dt
            if one.wait < 0:
                one.wait = random.uniform(0.2, 1.1)
                to = self.frames[-1].x - one.x if self.frames else 0
                one.picture = "row-%s-%s" % (one.who, "back" if abs(to) < 80 else "right" if to > 0 else "left")

    def pulls(self, dt):
        """A short press is a small step, and the longer he holds it the faster it gets."""
        a, b = self.arrows
        if a or b:
            self.used, self.long = "keys", self.long + dt
            v = 140 + 760 * min(0.25, self.long)
            self.tx, self.ty = self.tx + a * v * dt, self.ty + b * v * dt
        else:
            self.long = 0
            if self.mouse and (self.mouse_moved or self.used == "mouse"):
                self.used = "mouse"
                dx, dy = self.mouse[0] - self.tx, self.mouse[1] - self.ty
                d = max(1, math.sqrt(dx * dx + dy * dy))
                step = min(d, 480 * dt)
                self.tx, self.ty = self.tx + dx / d * step, self.ty + dy / d * step
        if self.used == "keys":                         # whoever lets go slides out of the picture by himself
            for f in self.frames:
                w, h = f.w / 2 + 18 - abs(self.tx - f.x), f.h / 2 + 12 - abs(self.ty - f.y)
                if w > 0 and h > 0:
                    if w < h and not a:
                        self.tx += 170 * dt * (1 if self.tx > f.x else -1)
                    elif h <= w and not b:
                        self.ty += 170 * dt * (1 if self.ty > f.y else -1)
        self.tx, self.ty = clamp(self.tx, 36, 604), clamp(self.ty, 62, 262)

    def swings_(self, dt):
        """It hangs on a spring, so it feels heavy and soft."""
        self.vx += ((self.tx - self.x) * 170 - self.vx * 17) * dt
        self.vy += ((self.ty - self.y) * 170 - self.vy * 17) * dt
        self.x, self.y = self.x + self.vx * dt, self.y + self.vy * dt
        self.deaf = max(0, self.deaf - dt)
        shake = 3 * math.sin(60 * self.time) if self.deaf > 0 else 0
        x, y = self.x - 5 + shake, self.y + 13          # where the pole ends
        self.mic.x, self.mic.y, self.mic.angle = x, y, clamp(-self.vx * 0.05, -25, 25)
        self.thor.x += (clamp(self.x, 180, 460) - self.thor.x) * min(1, dt * 2.5)
        # the pole goes down to his hands and on behind him
        self.pole.x, self.pole.y, self.pole.z = x, 299, 299 - y + 3
        self.pole.angle = -math.degrees(math.atan2(self.thor.x + 11 - x, 292 - y))

    # ---- the golden corners are what people see at home, and nobody may see the microphone

    def shot(self, who, w=104, h=96, up=46):
        c = 14
        line = Line([q for a in (-1, 1) for b in (-1, 1) for q in ((a * w / 2, b * (h / 2 - c)), (a * w / 2, b * h / 2), (a * (w / 2 - c), b * h / 2), None)], GOLD, 2)
        line.who, line.w, line.h, line.up = who, w, h, up
        line.x, line.y = who.x, who.y - up
        self.frames.append(line)

    def cuts(self):
        for f in self.frames:
            f.remove()
        self.frames = []

    def sees(self, x, y):
        """The picture this spot is in, or None."""
        for f in self.frames:
            if abs(x - f.x) < f.w / 2 + 14 and abs(y - f.y) < f.h / 2 + 8:
                return f
        return None

    def watched(self, dt):
        now = self.sees(self.x, self.y)
        for f in self.frames:
            f.color = RED if f is now else GOLD
        self.inside = now is not None
        if not now:
            self.peek = 0
            return
        self.peek += dt
        self.saw += dt
        if not self.told and self.peek > 0.25:
            self.told = True
            now.who.say("I can see your microphone.", 1.8)
        if self.peek > 0.5:
            self.peek = 0
            self.sound("wrong")
            if self.score > 0:
                self.score -= 1
                self.float("-1", self.mic, "bad")
                self.count()

    # ---- words

    def talks(self, who, text, way, life, gap, color=CALM, size=2, waits=False, twice=False):
        """Somebody says something. way(i, t) is where word i is t seconds after it was said."""
        for i, word in enumerate(text.split()):
            self.said.append("")
            one = Words(word.replace("_", " "), 0, -80, size, color, alpha=0)
            one.who, one.n, one.t, one.life, one.waits = who, len(self.said) - 1, -gap * i, life, waits and i == 0
            one.way = self.bound(way, i)
            self.air.append(one)
            self.all += 1
            if one.waits:
                self.first = one

    def bound(self, way, i):
        return lambda t: way(i, t)

    def flies(self, w, dt):
        if w.t < 0 <= w.t + dt:
            w.who.hop(5, 0.16)
        w.t += dt
        if w.t < 0:
            return
        if w is self.first and w.t > 0.4 and not self.shown:
            self.shown = True
            self.point(w)
        if w.waits and w.t > 0.62:                      # the very first one waits until he has it
            w.waits -= dt / 5
            w.t = 0.62
            if w.waits <= 0:
                w.waits = False
        w.x, w.y = w.way(w.t)
        full = min(1, w.t / 0.12)
        w.scale = full * (1 + 0.1 * math.sin(7 * self.time) if w.waits else 1 if w.t < FINE else max(0.6, 1 - 0.5 * (w.t - FINE)))
        w.alpha = 1 if w.t < LOUD else 0.86 if w.t < FINE else 0.5
        if self.deaf <= 0 and not self.inside and abs(w.x - self.x) < 25 + 2.2 * len(w.text) * w.size and abs(w.y - 8 - self.y) < 18 + 3 * w.size:
            self.catches(w)
        elif w.t > w.life:
            self.air.remove(w)
            w.remove()
            self.said[w.n] = "..."
            self.shows()

    first, shown = None, False

    def catches(self, w):
        self.air.remove(w)
        if w is self.first:
            self.first = None
            self.point(None)
        clear = w.t < FINE
        self.said[w.n] = w.text if clear else w.text.lower()
        if clear:
            self.got += 1
            self.score += 1
            self.sound("mark")
            self.mic.pop(1.2)
        else:
            self.sound("tap")
        self.run(self.lands(w))

    def lands(self, w):
        """It runs down the pole and into the sentence."""
        w.grow(0.5, 0.2)
        yield w.glide(min(560, 320 + self.live.long / 2), 296, 0.2)
        w.remove()
        self.shows()
        self.count()

    def count(self):
        self.call("Catch what they say", "%d of %d words %s clear" % (self.score, TOTAL, "is" if self.score == 1 else "are"))

    def shows(self):
        self.live.show(self.said)

    # ---- noise

    def noise(self, word, who, up=52, ahead=0, r=74, wait=1.1, sound="gasp", lean=0, says=None):
        """Somebody gets loud. You see who it is, because they lean back first, and the ring goes where they go."""
        ring = Line([(0, 0), (1, 1)], NOISY, 2)
        ring.edge = Line([(c * r, d * r) for c, d in CIRCLE], NOISY, 1)
        ring.edge.alpha = 0.55
        ring.who, ring.up, ring.ahead, ring.lean = who, up, ahead, lean
        ring.full, ring.mid, ring.r, ring.wait, ring.word, ring.noise = 0, 0, r, wait, word, sound
        self.follows(ring)
        self.rings.append(ring)
        if says:
            who.say(says, wait)

    def follows(self, r):
        r.x = r.edge.x = r.who.x + r.ahead
        r.y = r.edge.y = r.mid = r.who.y - r.who.z - r.up

    def rises(self, r, dt):
        """The thin ring says how far it gets, and the other one grows until it's loud."""
        r.full += dt / r.wait
        self.follows(r)
        if r.lean:
            r.who.angle = r.lean * min(1, r.full * 1.3)
        far = r.r * min(1, r.full)
        r.points = [(c * far, d * far) for c, d in CIRCLE]
        if r.full < 1:
            return
        self.rings.remove(r)
        r.edge.remove()
        r.remove()
        self.sound(r.noise)
        self.shake(3)
        if r.lean:
            r.who.angle = -1.2 * r.lean
            self.after(0.35, self.stands, r.who)
        self.burst("dust", (r.x, r.mid), 6)
        for one in self.heads:
            if one is not r.who:
                one.hop(random.uniform(3, 8), 0.2)
        loud = Words(r.word, r.x, r.mid + 14, 3, NOISY)
        loud.pop(1.5)
        self.after(0.6, loud.remove)
        if math.sqrt((r.x - self.x) ** 2 + (r.mid - self.y) ** 2) < r.r + 10:
            self.deaf = 0.6
            self.score = max(0, self.score - 2)
            self.said.append(r.word)
            self.float("-2", self.mic, "bad")
            self.shows()
            self.count()

    def stands(self, who):
        who.angle = 0

    # ---- one question after the other

    def quiet(self):
        yield self.until(lambda: not self.air and not self.rings, 12)

    def asks(self, question):
        """The next question comes in from the side, where nobody's face is."""
        self.keeps()
        self.asked, self.saw = question, 0
        self.cuts()
        self.shows()
        self.sound("page")
        yield from self.asked_(question + " What would you do?")

    def asked_(self, text):
        sign = Words(text, -330, 66, 2, "#ffe2a0", plate=True)
        yield sign.glide(320, 66, 0.35)
        sign.pop(1.05)
        yield 1.7
        self.run(self.goes(sign))
        yield 0.2

    def goes(self, sign):
        yield sign.glide(990, 66, 0.4)
        sign.remove()

    def aired(self):
        """It's on TV now, and when something else got into it, everybody laughs."""
        yield from self.quiet()
        yield 0.35
        if any([w in ROWDY for w in self.said]):
            self.sound("laugh")
            for one in self.heads + self.upstairs:
                self.after(random.random() * 0.3, one.hop, random.uniform(6, 12), 0.25)
            self.live.pops()
        elif self.said and "..." not in self.said and self.saw < 0.1:
            self.sound("chime")
            self.float("Every word!", (320, 262), "good")
        yield 0.75

    def keeps(self):
        """Every answer gets remembered for the end."""
        for old in self.air + self.rings + [r.edge for r in self.rings]:
            old.remove()
        self.air, self.rings = [], []
        if self.said:
            self.tapes.append((self.asked, self.speaker, self.said, self.saw > 0.6))
        self.said = []

    speaker = None

    def comes(self, name, x, y=FLOOR, face=None):
        self.speaker = name
        return Actor(name, x, y, face=face)

    def leaves(self, *who):
        for one in who:
            one.remove()

    def demo(self):
        """Whoever plays behind the start card goes to where the next word comes out of the corners."""
        end = self.time + 8.6
        while self.time < end:
            near = [w for w in self.air if w.t > -0.2 and not self.sees(w.x, w.y - 8)]
            if not near:
                yield 0.05
                continue
            dx, dy = near[0].x - self.tx, near[0].y - 8 - self.ty
            if abs(dx) > 16:
                yield self.hold("right" if dx > 0 else "left", clamp(abs(dx) / 270, 0.08, 0.45))
            elif abs(dy) > 12:
                yield self.hold("down" if dy > 0 else "up", clamp(abs(dy) / 220, 0.08, 0.4))
            else:
                yield 0.05

    def play(self):
        self.count()
        yield from self.stairs_and_blanket()
        yield from self.sumner()
        yield from self.hallway()
        yield from self.rock()
        yield from self.dog()
        yield from self.pink_out()
        yield from self.bell()
        yield from self.lunch()
        yield from self.replay()

    def stairs_and_blanket(self):
        """Calm voices that just talk, one from each of the black stairs, and one of them has been there for too long."""
        yield from self.asks("You're stuck on the black stairs.")
        a = self.comes("boy-green-hoodie", 101, 206, face="east")
        self.shot(a)
        self.talks(a, "I_LIVE HERE NOW", lambda i, t: (128 + 66 * t, 163 - 5 * math.sin(3 * t)), 2.5, 0.9, waits=True)
        yield from self.aired()
        self.keeps()
        b = self.comes("boy-knit-hat", 484, 206, face="west")
        self.cuts()
        self.shot(b)
        self.talks(b, "SOMEBODY BRING ME A BLANKET", lambda i, t: (456 - 80 * t, 160 - (24 if i % 2 else -16) * min(1, t)), 2.2, 0.78)
        a.face = None
        yield a.glide(104, FLOOR, 0.5)
        yield a.glide(296, FLOOR, 1.2)
        a.face = "east"
        self.noise("ACHOO", a, 58, 8, lean=-15, says="Ah... ah...")
        yield from self.aired()
        self.leaves(a, b)

    def sumner(self):
        """A loud one whose words are so heavy that they bounce, somebody with too many plates, and a quiet one whose words fall down."""
        yield from self.asks("Somebody from Sumner sits down next to you.")
        c = self.comes("boy-letterman", 130, face="east")
        self.shot(c)
        self.talks(c, "GIVE HIM A FRY BUT ONLY ONE", self.heavy, 3, 0.74, BIG, 3)
        waiter = Actor("boy-gray-jersey", 700, FLOOR + 6, face="west")
        self.run(self.plates(waiter, 330))
        yield from self.aired()
        self.keeps()
        d = self.comes("girl-braids", 700, face="west")
        self.cuts()
        yield d.glide(412, FLOOR, 1)
        self.shot(d)
        self.talks(d, "SAY HI AND THEN LEAVE", lambda i, t: (384 - 34 * math.sin(2 * i) * t, 206 + 50 * t), 1.6, 0.8, SMALL, 2)
        yield from self.aired()
        self.leaves(c, d, waiter)

    def plates(self, who, x):
        """He carries more plates than anybody should, and you can see what's coming."""
        stack = Actor("dishes", shadow=False)
        who.attach(stack, -20, -30)
        yield who.glide(x + 34, who.y, (who.x - x) / 150)
        self.noise("CLANG", who, 30, -34, 72, 0.95, "parts", says="Whoa!")
        for k in range(8):
            stack.angle = (-1) ** k * (4 + 2 * k)
            who.x += (-1) ** k * 2
            yield 0.11
        if stack.gone or who.gone:
            return
        who.drop(stack)
        for k in range(5):
            one = Actor("dish", stack.x, FLOOR + 8, z=40 + 6 * k, shadow=False)
            one.turn(random.choice((-1, 1)) * 400, 0.7)
            one.toss(x - 60 + 26 * k, FLOOR + 4 + 4 * (k % 3), 0.5 + 0.06 * k, 46)
            self.after(0.95, one.remove)
        stack.remove()
        yield 0.5
        who.say("Sorry!", 1.1)
        yield 0.6
        if not who.gone:
            yield who.glide(-60, who.y, 2.6)

    def heavy(self, i, t):
        y, v = 196, -165 + 40 * (i % 2)
        x = 156 + (88 + 14 * (i % 3)) * t
        while True:
            hit = (-v + math.sqrt(v * v + 1040 * (258 - y))) / 520
            if t < hit:
                return x, y + v * t + 260 * t * t
            t, y, v = t - hit, 258, -0.62 * (v + 520 * hit)
            if v > -40:
                return x, 258

    def hallway(self):
        """A fast one. She's walking, so the corners walk along, and the tuba comes the other way."""
        yield from self.asks("You have to get past a class in the hallway.")
        e = self.comes("girl-curls", 60, face="east")
        self.shot(e)
        e.glide(560, FLOOR, 9)
        self.talks(e, "JUST WALK REALLY FAST AND LOOK AT THE FLOOR AND NOBODY SEES YOU", lambda i, t: (e.x + 30 + 108 * t, 190 - 60 * math.sin(1.9 * t + i * 0.4)), 2.6, 0.5, QUICK)
        tuba = Actor("tuba-boy", 690, FLOOR + 10)
        tuba.glide(-60, FLOOR + 10, 8)
        for k in range(4):
            yield 1.4
            self.noise("HONK", tuba, 66, -8, 60, 0.7, "blow")
        yield from self.aired()
        self.leaves(e, tuba)

    def rock(self):
        """She sings it, so her words go up and down, and up on the gallery somebody sings along."""
        yield from self.asks("The big rock is pink today.")
        s = self.comes("girl-blond-curls", 170, face="east")
        self.shot(s)
        self.talks(s, "GO GET THE TEAL PAINT AND PAINT IT BACK", lambda i, t: (196 + 96 * t, 178 - 66 * math.sin(2.6 * t - 0.4)), 3, 0.8, SUNG)
        fan = self.upstairs[1]
        fan.wait, fan.face = 20, "south"
        yield fan.glide(330, fan.y, 1.6)
        for x in (330, 246):
            yield fan.glide(x, fan.y, 1.4)
            self.noise("LA LA LA", fan, 40, 0, 84, 1.2, "laugh", says="Oh, I know that one!" if x == 330 else None)
            for k in range(4):
                fan.hop(7, 0.24)
                yield 0.3
            yield 0.5
        yield from self.aired()
        fan.wait, fan.face = 2, None
        self.leaves(s)

    def dog(self):
        """From the top of the stairs the words hop down, one step at a time, and the dog hops after them."""
        f, dog = Actor("girl-red-braids", 372, 140, face="east"), Actor("dog_sits", 334, 140)
        self.speaker = "girl-red-braids"
        yield from self.asks("There's a teal dog in your class.")
        self.shot(f, up=56)
        self.talks(f, "HE GETS BETTER GRADES THAN ME", self.steps, 2.9, 0.66, HIGHUP)
        yield from self.down(dog, 1, 5)
        self.noise("WOOF", dog, 40, 8, 62, sound="bark", lean=-12)
        yield from self.aired()
        self.keeps()
        self.speaker = "girl-red-braids"
        self.talks(f, "ASK HIM WHO KNOCKED OVER THE PAINT", self.steps, 2.9, 0.52, HIGHUP)
        yield 0.5
        yield from self.down(dog, 5, 8)
        self.noise("WOOF", dog, 40, 8, 62, sound="bark", lean=-12)
        yield from self.aired()
        self.leaves(f, dog)

    def down(self, dog, a, b):
        """He hops down the stairs, two steps at a time."""
        for k in range(a, b + 1):
            x, y = STEPS[k]
            yield dog.toss(x, y + 8, 0.24, 14)
            self.sound("tap")

    def steps(self, i, t):
        k = min(len(STEPS) - 2, int(t / 0.3))
        u = min(1, t / 0.3 - k)
        (x, y), (x2, y2) = STEPS[k], STEPS[k + 1]
        return x + (x2 - x) * u, y + (y2 - y) * u - 44 * u * (1 - u) - 6

    def pink_out(self):
        """Two friends who finish each other's sentence, and in the front row somebody has a cold. It's catching."""
        yield from self.asks("It's Pink Out tonight, and you forgot.")
        g, h = self.comes("boy-red-hair", 140, face="east"), Actor("girl-headscarf", 500, FLOOR, face="west")
        self.shot(g)
        self.shot(h)
        self.talks(g, "HOLD A FLAMINGO THE WHOLE GAME AND BLUSH UNTIL IT IS OVER", lambda i, t: (166 + 72 * t if i % 2 == 0 else 474 - 72 * t, 198 - 28 * math.sin(2.4 * t)), 1.9, 0.68)
        for i, w in enumerate(self.air):
            w.who = h if i % 2 else g
        yield 3
        self.sneezes(self.heads[3])
        yield 2.6
        self.sneezes(self.heads[2])
        yield from self.aired()
        self.leaves(g, h)

    def sneezes(self, head):
        """Somebody in the front row, from behind."""
        head.wait, head.picture = 2, "row-%s-back" % head.who
        self.noise("ACHOO", head, 56, 0, 88, 1.2, lean=11, says="Ah... ah...")

    def bell(self):
        """Everybody goes home at once, and everybody wants to be on TV."""
        self.keeps()
        self.cuts()
        self.sound("bell")
        self.shake(4)
        self.evening = 1
        self.run(self.asked_("That's the bell! Get as many as you can."))
        self.speaker = HOME[0]
        who = [Actor(name, -40 - 60 * i if i % 2 else 680 + 60 * i, FLOOR + 6 * (i % 3), face="south") for i, name in enumerate(HOME)]
        for i, one in enumerate(who):
            one.glide(70 + 72 * i, one.y, 1.6 + 0.2 * i)
        order = [i % 8 for i in (3, 6, 1, 4, 7, 2, 5, 0, 3, 6, 2, 7, 1)]

        def up(i, t):
            x = 70 + 72 * order[i // 2] + (28 if i % 2 else -28)
            return x + (320 - x) * 0.2 * t, 190 - 82 * t + 34 * t * t
        self.talks(who[0], "HI MOM " * 13, up, 2.4, 0.4, CALM)
        for i, w in enumerate(self.air):
            w.who = who[order[i // 2]]
        cart = Actor("plate_cart", -60, FLOOR + 22, joint="bottom")
        yield 3
        cart.glide(700, FLOOR + 22, 5)
        yield 1.4
        self.noise("CLANG", cart, 40, 0, 80, 1, "parts", lean=-9)
        yield 2.6
        for k in range(5):
            self.after(0.18 * k, self.horn.hop, 4, 0.14)
        self.noise("RIIING", self.horn, 26, 0, 84, 1.1, "bell")
        yield from self.aired()
        for i, one in enumerate(who):
            one.glide(-50 if i < 4 else 690, one.y, 1.2)
        yield 1.1
        self.leaves(cart, *who)

    def lunch(self):
        """The hall is empty, and there's one more answer."""
        self.keeps()
        self.evening = 2
        for one in self.heads + self.upstairs:
            one.alpha = 0
        yield from self.asks("Somebody's sitting alone at lunch.")
        s = self.comes("girl-braids", 400, face="west")
        self.shot(s, 72, 84, 42)
        self.talks(s, "I WOULD SIT DOWN NEXT TO THEM", lambda i, t: (380 - 26 * t, 206 + 5 * math.sin(2 * t + i) + 4 * t), 2.9, 1.05, SMALL, 2)
        yield from self.quiet()
        yield 1.2
        self.keeps()
        self.leaves(s)

    # ---- what people heard at home

    def funny(self, tape):
        return sum([2 if w in ROWDY else 1 if w == "..." else 0 for w in tape[2]]) + 2 * tape[3]

    def replay(self):
        """The two funniest ones, and then hers, just the way he caught it."""
        self.cuts()
        self.live.show(())
        self.mic.alpha = self.pole.alpha = 0
        self.call("And this is what people heard:")
        for one in self.heads:
            one.alpha = 1
        best = sorted(self.tapes[:-1], key=lambda tape: -self.funny(tape))[:2] + self.tapes[-1:]
        self.tv = Actor("tv_hall", 320, 0.5, z=-226, layer="air", shadow=False)
        for n, (question, name, words, seen) in enumerate(best):
            one = Actor(name, 320, 1, z=-196, layer="air", shadow=False, face="south")
            bad = Actor("fluffy", 352, 2, z=-150, layer="air", shadow=False, swings=5) if seen else None
            line = Caption(262, "")
            words = words[-12:]                         # nobody wants to hear HI MOM thirteen times
            for i, word in enumerate(words):
                line.show(words[:i + 1])
                one.hop(5, 0.14)
                self.sound("wrong" if word in ROWDY else "tap")
                yield 0.2 if n < 2 else 0.42
            yield 0.9
            if n < 2:
                self.sound("laugh")
            line.show(())
            one.remove()
            if bad:
                bad.remove()
        yield 0.5
        for k in range(9):
            self.after(0.18 * k, self.heads[k % 6].hop, 12, 0.3)
        self.finish("That's a wrap!", "%d of %d words %s clear." % (self.score, TOTAL, "is" if self.score == 1 else "are"))


TOTAL = 100                                          # so many words get said
