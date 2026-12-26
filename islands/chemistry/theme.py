"""AP Chemistry. It's theme week, everybody comes in a white shirt, and Thor makes the color for all of them."""
import random

from minigame import Actor, Box, Words, clamp, people, shuffled

from flex import AISLE, Flex, mix
from molecules import MODELS

people("girl-rain-jacket girl-curls boy-blond-letterman girl-headscarf boy-teal-hat girl-red-braids boy-green-hoodie girl-blond-curls boy-knit-hat girl-braids boy-teal-sweater")
LINE_UP = ["girl-curls", "boy-blond-letterman", "girl-headscarf", "boy-teal-hat", "girl-red-braids", "boy-green-hoodie", "girl-blond-curls",
           "boy-knit-hat", "girl-braids", "boy-teal-sweater"]
CLEAR, PINK, DARK, BLACK = "#dcebf0", "#ff6fb5", "#8e1258", "#1d1b28"
NEON = ["#6dff4a", "#ffb01f", "#ff4fd8"]
GLASSES = [146, 296, 446]
BEHIND, CHEST = 238, 14                                # where they stand behind the table, and how high they hold the shirt
# the three photos: the number on every glass, and how many seconds one count is
PHOTOS = [((6, 4, 2), 1), ((3, 5, 1), 1), ((5, 6, 2), 0.8)]


class Place:
    """One of the three places at the table: a tube, a glass under it, and somebody who holds up a white shirt."""

    def __init__(self, x):
        self.x = x
        Actor("lab_stand", x - 14, 261, z=36, shadow=False)
        self.tube = Actor("burette", x, 262, z=88, shadow=False, scale=1.5)
        self.stream = Box(x, 262, 4, 46, CLEAR, z=40, alpha=0)
        self.liquid = Box(x, 263, 30, 6, CLEAR, z=39, alpha=0.9)
        self.glass = Actor("clear_glass", x, 264, z=36, shadow=False, scale=1.5)
        self.number = Words("", x, 265, size=2, z=48)
        self.who = self.shirt = None
        self.fresh()

    def fresh(self):
        self.got = self.blush = self.idle = self.out = 0
        self.slow, self.count, self.open, self.low = random.uniform(1.5, 2.5), None, False, True


class Theme(Flex):
    title = "Three Fridays"
    how = "You're dyeing everybody's white shirts for theme night. Pour until the color is right, and stop before it's too much."
    controls = [("left right", "next glass"), ("space", "hold to pour"), ("click", "hold to pour")]
    goals = (600, 1600, 3000)
    stops = GLASSES
    school = "The AP exam is in May, with 60 questions and seven where you write."

    def start(self):
        self.furnish()
        for jar, model in zip(self.shelves("full_jar"), MODELS):
            jar.tint = model[3]
        self.places = [Place(x) for x in GLASSES]
        self.big = Words("", 320, 78, size=5)
        self.line, self.shirts, self.act, self.here, self.poured, self.photos, self.asked = shuffled(LINE_UP), 0, "pink", [], 0, 0, False
        self.flash = Box(320, 300, 700, 320, "#ffffff", layer="screen", alpha=0)

    def play(self):
        """Three theme nights, and each of them is something else to do with the same three tubes."""
        self.call("It's Pink Out. Pour until it stays pink!", "Hold Space or the mouse button, and let go when it's pink.")
        self.comes(self.places[1])
        self.point(self.places[1].glass)
        self.places[1].slow = 2.6
        yield self.until(lambda: self.shirts)
        self.clock = 106
        self.point()
        for p in (self.places[0], self.places[2]):
            self.comes(p)
        yield self.until(lambda: self.clock < 74)
        yield from self.blackout()
        yield from self.neon_night()
        self.time_up()

    # ---- people with shirts

    def comes(self, p):
        """The next one stands behind the table with a white shirt."""
        side = -40 if p.x < 300 else 680
        p.fresh()
        p.shirt = Actor("white_shirt", side, BEHIND + 1, z=CHEST, shadow=False)
        p.who = Actor(self.line.pop(0), side, BEHIND, shirt=p.shirt)
        self.here.append(p.who)
        p.who.glide(p.x + 48, BEHIND, abs(p.x + 48 - side) / 330)
        self.after(abs(p.x + 48 - side) / 330, setattr, p, "open", True)

    def leaves(self, p):
        who, p.who, p.open = p.who, None, False
        if who:
            side = -40 if p.x < 300 else 680
            who.glide(side, BEHIND, abs(who.x - side) / 260)
            self.after(abs(who.x - side) / 260, self.gone, who)

    def gone(self, who):
        self.line.append(who.picture)
        self.here = [w for w in self.here if w is not who]
        who.shirt.remove()
        who.remove()

    def jump(self, who, high=12):
        who.hop(high)
        who.shirt.hop(high)

    def oops(self, p, why):
        """It costs a bit, so nobody gets a star by pouring all the time."""
        self.score = max(0, self.score - 20)
        self.bad(p, why)

    def dye(self, p, color):
        p.shirt.tint = color
        p.shirt.pop(1.3)
        self.jump(p.who)

    # ---- pink out: stop when it stays pink

    def pink(self, p, dt, down):
        """The color goes away again until there's enough in the glass. After that it only gets darker."""
        p.idle = 0 if down else p.idle + dt
        if p.idle > 9 and not self.asked:
            self.asked = True
            p.who.say("I've been here since lunch.", 2)
        if down:
            p.got += dt / p.slow
            p.blush = max(p.blush, clamp(p.got, 0, 1) ** 3)
        elif p.got < 1:
            p.blush = max(0, p.blush - 1.4 * dt)
        p.liquid.color = mix(CLEAR, PINK, p.blush) if p.got < 1 else mix(PINK, DARK, (p.got - 1) * 2)
        p.liquid.tall = min(34, 8 + 14 * p.got)
        if p.got > 1.8 or p.got >= 1 and p.idle > 0.5:
            self.pinked(p, p.got - 1)

    def pinked(self, p, over):
        self.dye(p, p.liquid.color)
        if over > 0.5:
            self.oops(p.glass, "Way too much!")
            self.burst("drops", p.glass, 16)
            self.sound("splash")
            p.who.say("This was my good shirt.", 1.6)
            self.thor.tint = PINK
            self.after(3, setattr, self.thor, "tint", None)
        else:
            self.shirts += 1
            self.good(p.who, 40 if over < 0.12 else 25 if over < 0.3 else 10, "Perfect!" if over < 0.12 else "A bit dark" if over > 0.3 else None)
        self.leaves(p)
        if self.act == "pink":
            self.after(0.5, self.again, p)

    def again(self, p):
        if self.act == "pink" and not p.who:
            self.comes(p)

    # ---- blackout: all of them at zero

    def blackout(self):
        self.act, self.friday = "wait", 2
        for p in self.places:
            self.leaves(p)
        self.banner("Friday number two: Blackout", "All the shirts have to turn black at zero, for the photo.", 2.6)
        self.camera_girl = Actor("girl-rain-jacket", 680, 284)
        self.camera_girl.glide(598, 284, 0.9)
        self.lens = Actor("camera", 680, 285, z=22, shadow=False)
        self.lens.glide(590, 285, 0.9)
        yield 1.4
        self.camera_girl.face = "west"
        for numbers, beat in PHOTOS:
            for p, n in zip(self.places, numbers):
                self.comes(p)
                p.number.text, p.n = str(n), n
                p.liquid.color, p.liquid.tall = CLEAR, 22
            yield 1.2
            self.act = "black"
            for self.now in range(max(numbers) + (1 if beat == 1 else 2), -1, -1):
                self.big.text = str(self.now)
                self.big.pop(1.3)
                self.sound("tap")
                for p in self.places:
                    if p.count is not None:
                        p.count -= 1
                        if p.count == 0:
                            self.blacked(p)
                yield beat if self.now else 0.1
            self.photo()
            yield 1.4
            for p in self.places:
                self.leaves(p)
            yield 0.5
        self.act = "wait"
        for one in (self.camera_girl, self.lens):
            one.glide(700, one.y, 0.9)
            self.after(0.9, one.remove)

    def black(self, p):
        """One push lets all of it in, and then it takes as many counts as the number says."""
        if p.count is None and p.open:
            p.count = p.n
            p.liquid.color = "#c9d2c0"
            p.stream.alpha = 1
            self.after(0.3, setattr, p.stream, "alpha", 0)
            p.number.color = "#ffe066"
            p.glass.pop(1.2)
            self.sound("plop")

    def blacked(self, p):
        p.liquid.color = BLACK
        self.dye(p, BLACK)
        self.sound("whoosh")
        if self.now:
            self.oops(p.glass, "Too early!")

    def photo(self):
        """The camera goes off at zero. Whoever has a black shirt then is in it."""
        self.sound("shutter")
        self.lens.pop(1.3)
        self.flash.alpha = 1
        self.run(self.dims())
        right = [p for p in self.places if p.count == 0 and p.n == p.pushed]
        for p in self.places:
            p.number.text, p.number.color = "", "#ffffff"
            if p in right:
                self.shirts += 1
                self.good(p.who, 40)
            elif p.count != 0:
                self.oops(p.who, "Still white!")
        if len(right) == 3:
            self.good((320, 110), 60, "All at once!")
        self.after(0.5, self.hang, [(p.who.picture, p.shirt.tint) for p in self.places])

    def hang(self, them):
        """The photo goes up on the window, and whoever was still white stays white in it."""
        self.big.text = ""
        x = (190, 450, 320)[self.photos]
        self.photos += 1
        Box(x, 60, 104, 64, "#f4f1e8", z=-34).pop(1.2)
        Box(x, 61, 96, 48, "#7f8da0", z=-25).pop(1.2)
        for i, (who, color) in enumerate(them):
            Actor(who, x + 30 * i - 30, 62, z=-23, scale=0.6, shadow=False, face="south")
            Actor("white_shirt", x + 30 * i - 30, 63, z=-14, scale=0.6, shadow=False, tint=color)

    def dims(self):
        while self.flash.alpha > 0.02:
            self.flash.alpha = max(0, self.flash.alpha - 3 * self.dt)
            yield

    # ---- neon night: keep all three of them glowing

    def neon_night(self):
        self.friday = 3
        self.banner("Friday number three: Neon Night", "All three glasses have to keep glowing.", 2.6)
        for p, color in zip(self.places, shuffled(NEON)):
            self.comes(p)
            p.color, p.got, p.fades = color, 0.55, random.uniform(0.09, 0.13)
            p.shirt.tint = color
        for i in range(10):
            self.darkness = 0.09 * (i + 1)
            yield 0.12
        self.act = "neon"
        self.sound("switch")
        yield self.until(lambda: self.clock < 24)
        self.tell("Here comes the student section!", "Everybody takes some of the color for their own shirt.")
        self.sound("crowd")
        while self.clock > 3.5:
            if self.line:
                self.run(self.takes(self.line.pop(0)))
            yield random.uniform(0.7, 1) if self.clock < 12 else random.uniform(1, 1.5)
        yield self.until(lambda: self.clock < 0.6)
        self.act = "wait"

    def takes(self, who):
        """Somebody runs through with a white shirt, and it takes the color of a glass that glows."""
        way = random.choice([-1, 1])
        one = Actor(who, 320 - way * 350, AISLE, shirt=Actor("white_shirt", 320 - way * 350, AISLE + 1, z=CHEST, shadow=False, shines=18))
        self.here.append(one)
        for p in self.places[::way][random.randint(0, 2):]:
            yield one.glide(p.x, AISLE, abs(p.x - one.x) / 260)
            if p.got > 0.2:
                p.got -= 0.12
                one.shirt.tint, one.shirt.shines = p.color, 34
                one.shirt.pop(1.3)
                self.jump(one, 16)
                self.shirts += 1
                self.good(one, 10)
                break
        else:
            one.say("Mine's still white.", 1.4)
        yield one.glide(320 + way * 350, AISLE, abs(320 + way * 350 - one.x) / 260)
        self.gone(one)

    def neon(self, p, dt, down):
        """The light goes down all the time. It has to get filled up again, but not over the edge."""
        p.out = max(0, p.out - dt)
        p.idle = 0 if down else p.idle + dt
        if not p.out:
            was = p.got
            # it only runs well after a moment, so quick little pushes don't fill it
            p.got = max(0, p.got + ((0.9 if self.poured > 0.18 else 0.2) * dt if down else -p.fades * dt))
            if p.got > 1.04:
                p.got, p.out, p.low = 0, 1.5, True
                self.oops(p.glass, "Too much!")
                self.burst("smoke", p.glass, 12)
                self.sound("splash")
            elif was and not p.got:
                self.bad(p.who, "It went out!")
            elif p.got > 0.74 and p.low and p.idle > 0.25:
                p.low = False
                self.good(p.glass, 25)
                self.jump(p.who, 14)
            elif p.got < 0.6:
                p.low = True
        p.liquid.color, p.liquid.tall = p.color, 3 + 30 * min(1, p.got)
        p.liquid.shines = 16 + 60 * p.got
        p.shirt.shines = 10 + 50 * p.got if p.got else 0
        p.shirt.alpha = 1

    # ---- what stands at the top

    friday = 1

    def what_now(self):
        """What there is to do, and that's something else on each of the three Fridays."""
        if self.friday == 2:
            return "Pour when the count gets to the number on the glass!", "Then the shirt turns black at zero."
        if self.friday == 3:
            return "Keep all three glasses glowing!", "Fill them up again, but don't let them run over."
        return "Pour until it stays pink, then let go!", "%d shirts are done" % self.shirts if self.shirts > 1 else "1 shirt is done"

    # ---- Thor

    def press(self, key):
        self.step(key)

    def update(self, dt):
        self.steer(dt)
        if self.clock:
            self.top_line(*self.what_now())
        self.thor.shines = 38 if self.darkness else 0
        for who in self.here:
            who.shirt.x = who.x
        near = min(self.places, key=lambda p: abs(p.x - self.thor.go))
        down = self.held("space") or self.mouse_down
        if down and not self.arrows[0]:
            self.thor.go = near.x
        there = abs(near.x - self.thor.x) < 26
        self.thor.face = "north" if down and there else None
        self.poured = self.poured + dt if down and there else 0
        for p in self.places:
            pours = down and there and p is near and p.open
            if self.act == "black" and pours and p.count is None:
                p.pushed = self.now
                self.black(p)
            elif self.act in ("pink", "neon"):
                p.stream.alpha = 0.9 if pours else 0
                if p.open:
                    (self.pink if self.act == "pink" else self.neon)(p, dt, pours)

    def ending(self):
        self.darkness = 0
        for p in self.places:
            if p.who:
                self.jump(p.who, 20)
                self.burst("confetti", p.who, 10)
        self.sound("crowd")
        yield 1.2
        self.finish("%d people got a shirt!" % self.shirts)

    def demo(self):
        yield 0.8
        while self.places[1].got < 1:
            yield self.hold("space", 0.2)
        yield 2
