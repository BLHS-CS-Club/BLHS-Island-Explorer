"""AP Chemistry. It's theme week, everybody comes in a white shirt, and Thor makes the color for all of them."""
import random

from minigame import Actor, Box, KeyPlate, Words, clamp, people, shuffled

from flex import Flex, mix
from molecules import MODELS

people("girl-rain-jacket girl-curls boy-blond-letterman girl-headscarf boy-teal-hat girl-red-braids boy-green-hoodie girl-blond-curls boy-knit-hat girl-braids boy-teal-sweater")
LINE_UP = ["girl-curls", "boy-blond-letterman", "girl-headscarf", "boy-teal-hat", "girl-red-braids", "boy-green-hoodie", "girl-blond-curls",
           "boy-knit-hat", "girl-braids", "boy-teal-sweater"]
CLEAR, BLACK = "#dcebf0", "#1d1b28"
PINK, TOO_MUCH = "#ff6fb5", "#8e1258"
NEON = ["#6dff4a", "#ffb01f", "#ff4fd8"]
GLASSES = [146, 296, 446]
BEHIND, CHEST = 238, 14                                # where they stand behind the table, and how high they hold the shirt
# the three photos: the number on every glass
PHOTOS = [(6, 4, 2), (3, 5, 1), (5, 6, 2)]
BEATS = 1.1, 1.3, 1.05                                 # how many seconds one count is, and in the first photo it waits for him too
FILLS, EDGE = 0.7, 1.2                                 # how fast a neon glass gets full, and when it runs over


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
        self.slow, self.count, self.open, self.low = random.uniform(1.8, 2.6), None, False, True


class Theme(Flex):
    title = "Three Fridays"
    how = "You're dyeing everybody's white shirts for theme night. Pour until the color is right, and stop before it's too much."
    controls = [("left right", "next glass"), ("space", "hold to pour"), ("click", "hold to pour")]
    goals = (1200, 2600, 4000)
    stops = GLASSES
    school = "The AP exam is in May, with 60 questions and seven where you write."

    def start(self):
        self.furnish()
        for jar, model in zip(self.shelves("full_jar"), MODELS):
            jar.tint = model[3]
        self.places = [Place(x) for x in GLASSES]
        self.big = Words("", 320, 104, size=4, plate=True)
        self.tip = KeyPlate("space", "", x=320, y=160)
        self.tip.show()
        self.sure, self.still, self.used, self.with_mouse, self.hung_at, self.hides_till = 0, 0, False, False, None, 0
        self.line, self.shirts, self.act, self.here, self.poured, self.photos, self.asked = shuffled(LINE_UP), 0, "pink", [], 0, 0, False
        self.flash = Box(320, 300, 700, 320, "#ffffff", layer="screen", alpha=0)

    def play(self):
        """Three theme nights, and each of them is something else to do with the same three tubes."""
        self.call("Pink Out! Pour until it stays pink.", "Hold Space or the mouse button. Let go when it's pink.")
        self.comes(self.places[1])
        self.places[1].slow = 2.8
        yield self.until(lambda: self.shirts)
        self.clock = 116
        for p in (self.places[0], self.places[2]):
            self.comes(p)
        yield self.until(lambda: self.clock < 80)
        yield from self.blackout()
        yield from self.neon_night()
        self.time_up()

    # ---- people with shirts

    def comes(self, p):
        """The next one stands behind the table with a white shirt."""
        side = -40 if p.x < 300 else 680
        p.fresh()
        p.slow *= 1 + 0.2 * self.lost_rounds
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
        self.sure = 0
        self.bad(p, why, 20)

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
        p.liquid.color = mix(CLEAR, PINK, p.blush) if p.got < 1 else mix(PINK, TOO_MUCH, (p.got - 1) * 2)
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
            self.sure += 1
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
        self.sure = 0
        for turn, numbers in enumerate(PHOTOS):
            for p, n in zip(self.places, numbers):
                self.comes(p)
                p.number.text, p.n, p.pushed = str(n), n, None
                p.liquid.color, p.liquid.tall = CLEAR, 22
            yield 1.2
            self.act = "black"
            for self.now in range(max(numbers) + (2 if turn else 1), -1, -1):
                self.big.text = "Count %d" % self.now
                self.big.pop(1.3)
                self.sound("tap")
                for p in self.places:
                    if p.count is not None:
                        p.count -= 1
                        if p.count == 0:
                            self.blacked(p)
                yield BEATS[turn] * (1 + 0.15 * self.lost_rounds) if self.now else 0.1
                if not turn:
                    # the first time the count waits until he has poured
                    yield self.until(lambda: not [p for p in self.places if p.pushed is None and p.n == self.now], 6)
            self.act = "wait"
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
        """One push lets all of it in, and then it takes as many counts as the number says. One beside it is still okay."""
        if p.pushed is not None or not p.open:
            return
        off = self.now - p.n
        if off > (1 if self.photos else 0):
            # nothing goes in yet, so he can still get it right
            self.sure = 0
            self.bad(p.glass, "Wait for the %d!" % p.n, 20 if self.photos else 0)
            return
        p.pushed, p.count = self.now, p.n
        p.liquid.color = "#c9d2c0"
        p.stream.alpha = 1
        self.after(0.3, setattr, p.stream, "alpha", 0)
        p.number.text = ""
        p.glass.pop(1.2)
        self.sound("plop")
        self.sure = self.sure + 1 if not off else 0
        self.float("On time!" if not off else "A bit early" if off > 0 else "A bit late" if off == -1 else "Too late!", (p.x, 150), "bad" if off < -1 else "good")

    def blacked(self, p):
        p.liquid.color = BLACK
        self.dye(p, BLACK)
        self.sound("whoosh")

    def photo(self):
        """The camera goes off at zero. Whoever has a black shirt then is in it."""
        self.sound("shutter")
        self.lens.pop(1.3)
        self.flash.alpha = 1
        self.run(self.dims())
        done = [p for p in self.places if p.pushed is not None and abs(p.pushed - p.n) < 2]
        for p in self.places:
            p.number.text, p.number.color = "", "#ffffff"
            if p in done:
                if p.count:
                    self.blacked(p)
                self.shirts += 1
                self.good(p.who, 40 if p.pushed == p.n else 20)
            else:
                # the shirt is still white, and that's enough
                self.sure = 0
                self.bad(p.who, "Still white!")
        if len(done) == 3:
            self.good((320, 110), 60 if all(p.pushed == p.n for p in done) else 30, "All at once!")
        self.after(0.5, self.hang, [(p.who.picture, p.shirt.tint) for p in self.places])

    def hang(self, them):
        """The photo goes up on the window, and whoever was still white stays white in it."""
        self.big.text = ""
        x = (190, 450, 320)[self.photos]
        self.photos += 1
        # under the line at the top, so everybody can be seen
        Box(x, 94, 104, 64, "#f4f1e8", z=-34).pop(1.2)
        Box(x, 95, 96, 48, "#7f8da0", z=-25).pop(1.2)
        for i, (who, color) in enumerate(them):
            Actor(who, x + 30 * i - 30, 96, z=-23, scale=0.6, shadow=False, face="south")
            Actor("white_shirt", x + 30 * i - 30, 97, z=-14, scale=0.6, shadow=False, tint=color)

    def dims(self):
        while self.flash.alpha > 0.02:
            self.flash.alpha = max(0, self.flash.alpha - 3 * self.dt)
            yield

    # ---- neon night: keep all three of them glowing

    def neon_night(self):
        self.friday, self.sure = 3, 0
        self.banner("Friday number three: Neon Night", "All three glasses have to keep glowing.", 2.6)
        for p, color in zip(self.places, shuffled(NEON)):
            self.comes(p)
            p.color, p.got, p.fades = color, 0.8, random.uniform(0.9, 1.1)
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
        # they run behind the table, so nobody is in front of a glass
        one = Actor(who, 320 - way * 350, BEHIND - 4, shirt=Actor("white_shirt", 320 - way * 350, BEHIND - 3, z=CHEST, shadow=False, shines=18))
        self.here.append(one)
        for p in self.places[::way][random.randint(0, 2):]:
            yield one.glide(p.x, one.y, abs(p.x - one.x) / 260)
            if p.got > 0.2:
                p.got -= 0.12
                one.shirt.tint, one.shirt.shines = p.color, 34
                one.shirt.pop(1.3)
                self.jump(one, 16)
                self.shirts += 1
                self.good(one, 10)
                break
        else:
            one.say("I didn't get any color.", 1.4)
        yield one.glide(320 + way * 350, one.y, abs(320 + way * 350 - one.x) / 260)
        self.gone(one)

    def fading(self):
        """It starts slow and gets quicker until the end."""
        return (0.06 + 0.06 * (1 - clamp((self.clock or 0) / 44, 0, 1))) * (1 - 0.15 * self.lost_rounds)

    def neon(self, p, dt, down):
        """The light goes down all the time. It has to get filled up again, but not over the edge."""
        p.out = max(0, p.out - dt)
        p.idle = 0 if down else p.idle + dt
        if not p.out:
            was = p.got
            # it only runs well after a moment, so quick little pushes don't fill it
            p.got = max(0, p.got + ((FILLS if self.poured > 0.18 else 0.2) * dt if down else -p.fades * self.fading() * dt))
            if p.got > EDGE:
                p.got, p.out, p.low = 0, 1.5, True
                self.oops(p.glass, "Too much!")
                self.burst("smoke", p.glass, 12)
                self.sound("splash")
            elif was and not p.got:
                self.sure = 0
                # over the key, so nobody's face and no glass is behind it
                self.bad(p.glass)
                self.float("It went out!", (p.x, 130), "bad")
            elif p.got > 0.74 and p.low and p.idle > 0.25:
                p.low = False
                self.sure += 1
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
            p = self.next()
            if self.act == "black" and p:
                return "Pour glass %d when the count says %d!" % (p.n, p.n) if self.now >= p.n else "Quick, pour glass %d now!" % p.n, "Then the shirt turns black at zero."
            return "Every shirt has to turn black at zero!", "The number on the glass says when to pour."
        if self.friday == 3:
            return "Keep all three glasses glowing!", "Fill them up again, but don't let them run over."
        return "Pour until it stays pink, then let go!", "%d shirts are done" % self.shirts if self.shirts > 1 else "1 shirt is done"

    def next(self):
        """The glass that's next, or None."""
        if self.act == "black":
            return max([p for p in self.places if p.pushed is None and p.open and p.n <= self.now + 1], key=lambda p: p.n, default=None)
        if self.act == "neon":
            return min([p for p in self.places if not p.out], key=lambda p: p.got, default=None)
        return min([p for p in self.places if p.open and p.who], key=lambda p: abs(p.x - self.thor.go) - (9 if p is self.hung_at else 0), default=None) if self.act == "pink" else None

    def hints(self, dt, near, down, there):
        """The next key hangs over the next glass until he has done it right a few times. It's back when he misses or stands still."""
        self.still = 0 if down or self.arrows[0] else self.still + dt
        p = near if down and there and self.act != "black" and near.open else self.next()
        for one in self.places:
            one.number.color = "#ffe066" if one is p else "#ffffff"
        if not p or self.sure >= (4 if self.act == "black" else 2) and self.still < 3:
            return self.tip.show()
        if p is not self.hung_at:
            # gone for a blink, or the new words would still hang over the old glass
            self.hung_at, self.tip.x, self.hides_till = p, p.x, self.time + 0.06
        if self.time < self.hides_till:
            return self.tip.show()
        pour = "click" if self.with_mouse else "space"
        full = p.got >= (1 if self.act == "pink" else 0.65)
        if self.act != "black" and full and not down:
            return self.tip.show()
        if p is not near:
            self.tip.show("click" if self.with_mouse else "left" if p.x < near.x else "right", "Go here")
        elif self.act == "black":
            self.tip.show(pour, "Pour now" if self.now <= p.n else "Wait for %d" % p.n, now=self.now <= p.n)
        else:
            self.tip.show(pour, "Let go" if full else "Hold")

    # ---- Thor

    def press(self, key):
        self.with_mouse = False
        self.step(key)

    def update(self, dt):
        # the plate shows what he plays with
        if self.mouse_down or self.mouse_moved:
            self.with_mouse = True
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
        self.used = self.used and down
        self.hints(dt, near, down, there)
        for p in self.places:
            pours = down and there and p is near and p.open
            if self.act == "black":
                # one push is one glass, so nobody gets through by holding it down
                if pours and not self.used:
                    self.used = True
                    self.black(p)
            elif self.act in ("pink", "neon"):
                p.stream.alpha = 0.9 if pours else 0
                if p.open:
                    (self.pink if self.act == "pink" else self.neon)(p, dt, pours)

    def ending(self):
        self.darkness = 0
        self.tip.show()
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
