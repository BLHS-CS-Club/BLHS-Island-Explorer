"""Before the Pencil Lands, the second year of Psychology. It's one click on a key, seen from inside of Thor's head."""
import math
import random

from head import APART, PLACES
from minigame import Actor, Board, Box, Game, KeyPlate, Line, Words, pictures
from way import Light, Petals

pictures("cells.png", 112, 112, "cell_violet cell_green cell_red cell_gold cell_violet_bloom cell_green_bloom cell_red_bloom cell_gold_bloom", whole=True)
pictures("light.png", 96, 96, "light_sit light_shut light_duck light_leap light_glide light_cheer light_laugh", whole=True)
pictures("light_glow.png", 184, 184, "light_glow", whole=True)      # or its soft edge gets cut off square

SCREEN = 2000     # so far down is in front of everything else that's on the screen
FALL = 116        # seconds until the pencil lands
HIGH = 28         # and so many inches it has to fall
BACKS = "eye lane streaks nerves_dark nerves_lines nerves_gray nerves cave canyon terrace shaft exam"


class Pencil(Game):
    """He's the signal in Thor's head. He has to be down at the paw before the pencil is on the floor."""
    title = "Before the Pencil Lands"
    how = "You're the signal in Thor's head. Jump from cell to cell, from his eye to his paw, before the pencil lands."
    controls = [("space", "jump"), ("click", "jump")]
    goals = ("Click before the pencil lands", "Click while it's 9 inches up", "Click while it's 17 inches up")
    backs = [(name, -70 if name == "exam" else -40, 0.3) for name in BACKS.split()]
    windows = [(400, 0, 50, 162), (540, 0, 50, 157), (592, 0, 96, 178)]      # whoever sits in the back is only there down to the edge of his desk
    sounds_like = "class"
    moves = []

    def start(self):
        self.place = None       # the part of the head he's in
        self.fall = 0           # how long the pencil has been falling
        self.still = 0          # it stands still for so long
        lost = min(2, self.lost_rounds)
        self.easy = (1, 0.9, 0.8)[lost]             # how fast all arms go. a hit makes them faster, a miss slower
        self.lingers = (0.4, 0.3, 0.2)[lost]        # how fast an arm still is when it points at the next cell
        self.knows = 0          # how many he got right in a row
        self.presses = 0
        self.last, self.pause = -9, 9       # when he pressed the last time, and how long it was since the one before
        self.pressed = self.landed = False
        # all of them, because the start card was somewhere in his head just now
        for name in BACKS.split():
            self.fade(name, 1 if name == "exam" else 0, 0)
        self.desk()
        self.petals = Petals()
        self.tip = KeyPlate()   # the next key, right at the spot where he has to look
        self.thor = Actor("light_sit", 0, -90, joint="middle", shadow=False, alpha=0)
        self.light = Light(self.thor)
        # what stays on the screen: the pencil in slow motion, and where he is right now
        self.frame = Actor("falling", 38, 134, layer="screen", shadow=False, alpha=0)
        self.small = Actor("pencil", 42, 140, z=88, joint="middle", layer="screen", shadow=False, alpha=0)
        self.inches = Words("28 in", 38, 158, size=2, plate=True, layer="screen", alpha=0)
        self.brain = Actor("brain", 602, 78, layer="screen", shadow=False, alpha=0)
        self.dot = Actor("gold_spark", 0, 0, joint="middle", layer="screen", shadow=False, alpha=0, hovers=2)
        self.white = Box(320, 330, 760, 380, "#fff3cf", layer="screen", shadow=False, alpha=0)
        self.gap = Words("", 320, SCREEN, size=2, color="#3a2f45", z=SCREEN - 175, layer="screen")

    # ---- the exam

    def desk(self):
        """The last question, the pencil and everybody else who's still writing."""
        self.sheet = Board([["Which part of the brain"], ["saves new memories?"], ["A  Amygdala"], ["B  Cerebellum"], ["C  Hippocampus"], ["D  Spinal cord"]],
                           140, 128, title="Question 75 of 75")
        self.boy = Actor("boy-red-hair", 612, 206, face="west", layer="behind", shadow=False)
        self.others = [Actor("girl-curls", 425, 188, face="south", layer="behind", shadow=False), Actor("boy-teal-shirt", 566, 184, face="south", layer="behind", shadow=False)]
        self.floats()
        self.pencil = Actor("pencil", 408, 216, joint="middle", shadow=False)
        self.writer = Actor("thor", 349, 309, face="north", shadow=False)
        self.props = [self.sheet, self.boy, self.pencil, self.writer] + self.others

    def floats(self):
        """The dust in the sun."""
        self.dust = [Actor("gold_spark", 60 + i * 47, 60 + i * 83 % 200, joint="middle", shadow=False, alpha=0.8, scale=0.6, hovers=8 + i % 3 * 4) for i in range(9)]

    def play(self):
        yield from self.exam()
        for n, place in enumerate(PLACES):
            if self.landed:
                break
            yield from self.enter(place, (n + 1) * APART)
            yield from self.place.run()
        yield from self.ending()

    def exam(self):
        self.call("Click before the pencil lands!", "Space or a click.")
        self.show_key("space", self.writer)
        self.boy.say("Ah... ah...", None)
        self.pencil.turn(300, 1.3)
        yield self.pencil.glide(458, 212, 1.3)
        self.pencil.turn(420, 1.4)
        self.pencil.glide(470, 236, 1.4)
        yield self.until(lambda: self.pressed, 1.4)
        # he sees the question, and what he sees turns into the signal. that's who you are from now on
        self.pencil.stop()
        self.sound("mark")
        self.call("You're the signal!", "From his eye through his brain to his paw.")
        self.sheet.pop(1.08)
        glow = Actor("light_glow", 150, SCREEN - 1, z=SCREEN - 131, joint="middle", layer="screen", shadow=False)
        me = Actor("light_leap", 150, SCREEN, z=SCREEN - 130, joint="middle", layer="screen", shadow=False, scale=0.2)
        for i in range(18):
            # out of the question and down onto the desk
            k = (i + 1) / 18
            me.x, me.z = 150 + 74 * k, SCREEN - (130 + 47 * k - 30 * 4 * k * (1 - k))
            me.scale, glow.x, glow.z = min(1, 0.2 + k), me.x, me.z - 1
            yield
        me.picture = "light_cheer"
        me.pop(1.3)
        self.burst("sparks", (224, 170), 10)
        yield 0.7
        me.picture = "light_duck"
        face = Actor("thor_big", 320, 330, layer="screen", shadow=False, alpha=0)
        for _ in range(12):
            face.alpha = min(1, face.alpha + 0.1)
            yield
        yield 0.25
        # one leap, and he's in the left eye
        me.picture, me.angle = "light_leap", -24
        self.sound("whoosh")
        for i in range(20):
            k = (i + 1) / 20
            me.x, me.z = 224 + 47 * k, SCREEN - (177 - 37 * k - 42 * 4 * k * (1 - k))
            me.scale = 1 - 0.75 * k * k
            glow.x, glow.z, glow.alpha = me.x, me.z - 1, 1 - k * 0.6
            yield
        me.remove()
        glow.remove()
        for i in range(22):
            # straight into his left eye. it's 49 to the left of his middle and 190 over the lower edge
            face.scale = big = 1 + (i / 21) ** 2 * 6
            face.x = 271 + 49 * min(1, i / 12) + 49 * big
            face.y = 140 + 10 * min(1, i / 12) + 190 * big
            yield
        self.face = face
        for thing in self.props + self.dust:
            thing.remove()

    def enter(self, place, start):
        """A flash of light, and he's in the next part of the head."""
        if place.stays:
            self.old = self.place
            self.place = place(self, self.place.start)
            return
        if self.place:
            self.sound("dive")
        for _ in range(6):
            self.white.alpha = min(1, self.white.alpha + 0.2)
            yield
        was = self.place
        self.place = None
        if was:
            was.leave()
            if was.stays:
                self.old.leave()
        else:
            self.face.remove()
            for thing in (self.frame, self.small, self.inches, self.brain, self.dot):
                thing.alpha = 1
        self.camera = start
        for name in BACKS.split():
            self.fade(name, 1 if name == place.back else 0, 0)
        self.place = place(self, start)
        self.dot.x, self.dot.y = 602 - 32 + place.spot[0], 78 - 52 + place.spot[1]
        self.run(self.fades_light())

    def fades_light(self):
        while self.white.alpha > 0:
            self.white.alpha = max(0, self.white.alpha - 0.06)
            yield

    # ---- on the way

    def press(self, key):
        if key in ("space", "enter"):
            self.tapped()

    def click(self, x, y, thing):
        self.tapped()

    def tapped(self):
        self.presses += 1
        self.last, self.pause = self.time, self.time - self.last
        self.pressed = True
        if self.place:
            self.place.press()

    def hit(self):
        self.sound("blooms")

    def missed(self):
        self.sound("wrong")

    def middle(self, cell):
        """Right in the middle, and for a moment even the pencil stands still."""
        self.still = 0.3
        self.small.pop(1.4)
        self.freeze(0.03)

    def blank(self, seconds):
        """His mind is empty for a moment, and it says why."""
        self.white.color = "#f4f1ea"
        self.white.alpha = 1
        self.gap.text = "The bear got you. Your mind is blank!"

        def comes_back():
            self.gap.text = ""
            self.run(self.fades_light())
        self.after(seconds, comes_back)

    def up(self):
        """How many inches the pencil is still up."""
        return HIGH * (1 - (min(self.fall, FALL) / FALL) ** 1.25)

    def falls(self, dt):
        if self.still > 0:
            self.still -= dt
            return
        # whoever has made it to the answer gets there in time
        self.fall = min(self.fall + dt * self.place.slower, FALL * 0.982 if self.place.safe else FALL)
        up = self.up()
        self.small.angle = int(self.fall * 14) * 5
        self.small.z = 27 + round(up * 62 / HIGH)
        text = "%d in" % max(0 if self.fall >= FALL else 1, int(up))
        if text != self.inches.text:
            self.inches.text = text
            self.inches.color = "#ff9d7a" if up < 5 else "#ffffff"
        if self.fall >= FALL:
            self.landed = True

    def update(self, dt):
        self.petals.update(dt)
        self.light.update(dt)
        self.tip.show()
        if self.place:
            self.place.update(dt)
            self.place.ride.hints()
            self.falls(dt)
            left = self.place.look() - self.camera
            if abs(left) > 0.4:
                self.camera += left * min(1, dt * 7)

    # ---- the click

    def ending(self):
        for _ in range(6):
            self.white.alpha = min(1, self.white.alpha + 0.2)
            yield
        for thing in (self.place, getattr(self, "old", None)):
            if thing:
                thing.leave()
        self.place = None
        self.gap.text = ""
        for thing in (self.frame, self.small, self.inches, self.brain, self.dot, self.thor):
            thing.alpha = 0
        self.camera = 0
        for name in BACKS.split():
            self.fade(name, 1 if name == "exam" else 0, 0)
        self.desk()
        self.boy.say("Ah... ah...", None)
        up = self.up()
        self.pencil.x, self.pencil.y, self.pencil.angle = 474, 270 - up * 2, 200
        self.run(self.fades_light())
        self.call("Press!", "The pencil was faster, but press anyway." if self.landed else "You made it down to his paw.")
        self.pressed = False
        self.show_key("space", self.writer)
        yield self.until(lambda: self.pressed, 5)
        self.writer.hop(10)
        self.sound("mouse")
        self.shake(3, 0.2)
        # the answer is on the screen of his laptop
        glow = Actor("light_glow", 350, 196, joint="middle", shadow=False)
        answer = Words("C", 350, 208, size=2, color="#ffd05a")
        self.sheet.lit = 4
        self.call("Click!", "The pencil was already down there." if self.landed else "The pencil is still %.1f inches up." % (int(up * 10) / 10))
        self.petals.puff(350, 190, 12, 170)
        self.run(self.arrives())
        for n, inches in enumerate((0, 9, 17)):
            if not self.landed and up > inches:
                self.earn(n + 1)
        yield 2.2
        dark = Box(320, 330, 760, 380, "#0b0a18", layer="screen", shadow=False, alpha=0)
        face = Actor("thor_big", 320, 331, layer="screen", shadow=False, alpha=0)
        for _ in range(8):
            face.alpha = min(1, face.alpha + 0.13)
            dark.alpha = min(0.6, dark.alpha + 0.08)
            yield
        self.call("This is how long it really took.")
        yield 0.9
        # the whole way once more in a quarter of a second: from his eye over the top of his head and down his neck
        way = [(143, 139), (128, 104), (134, 66), (160, 38), (196, 30), (232, 44), (252, 80), (256, 130), (248, 190), (240, 250), (236, 318)]
        run, lights = Line([], "#ffe9b0", 3, layer="screen"), []
        for i, (x, y) in enumerate(way):
            run.add(128 + x, 11 + y)
            lights.append(Actor("gold_spark", 128 + x, 332 + i, z=321 + i - y, joint="middle", layer="screen", shadow=False))
            lights[-1].pop(1.8)
            yield 0.025
        yield 1.4
        for thing in lights + [run, face, dark]:
            thing.remove()
        yield from self.time_goes_on()
        if self.landed:
            self.finish("The pencil was faster!", "From the eye to the paw it takes a quarter of a second.")
        else:
            self.finish("Click!", "The pencil was still %.1f inches up." % (int(up * 10) / 10), "You pressed %d times." % self.presses)

    def arrives(self):
        """The signal is there, and out of the key comes the one you've been all the time."""
        me = Actor("light_cheer", 350, 176, joint="middle", layer="air", shadow=False, scale=0.4)
        glow = Actor("light_glow", 350, 175, joint="middle", layer="air", shadow=False)
        for i in range(132):
            me.scale = min(1, me.scale + 0.08)
            me.y = max(112, me.y - 4)
            glow.y = me.y - 1
            me.angle = math.sin(i * 0.25) * 7
            if i > 108:
                me.alpha = glow.alpha = max(0, me.alpha - 0.045)
            if i % 26 == 8:
                self.burst("sparks", (me.x, me.y), 5)
            yield
        me.remove()
        glow.remove()

    def is_back(self):
        """Out of the laptop once more and onto the desk where he started. He stays there till the end."""
        me = Actor("light_leap", 350, 186, joint="middle", layer="air", shadow=False, flip=True, scale=0.3)
        glow = Actor("light_glow", 350, 186, joint="middle", layer="air", shadow=False)
        for i in range(24):
            k = (i + 1) / 24
            me.x, me.y, me.scale = 350 - 126 * k, 186 - 9 * k - 176 * k * (1 - k), min(1, 0.3 + k)
            glow.x, glow.y = me.x, me.y - 1
            yield
        me.flip, me.picture = False, "light_duck" if self.landed else "light_cheer"
        me.pop(1.3)
        self.burst("sparks", (me.x, me.y), 8)
        while not self.landed:
            yield 0.75
            me.hop(9)

    def time_goes_on(self):
        """The pencil lands, he sneezes, and the whole hall is full of paper."""
        self.boy.hush()
        self.boy.say("CHOO!", 1.6, big=True)
        self.sound("sneeze")
        self.shake(6, 0.4)
        self.pencil.turn(self.pencil.angle + 400, 0.4)
        self.pencil.glide(478, 274, 0.35)
        for i in range(12):
            sheet = Actor("exam_sheet", 584 - i % 3 * 7, 186 + i % 4 * 5, joint="middle", shadow=False, scale=0.5)
            sheet.grow(1, 0.35)
            sheet.turn(random.randint(-260, 260), 2.6)
            self.run(self.blows(sheet, 40 + i * 48, 90 + i * 67 % 190))
        for who in self.others + [self.writer]:
            who.hop(12)
        self.run(self.is_back())
        yield 0.4
        self.sound("stick")
        self.sound("school_bell")
        self.sheet.alpha = 0
        self.writer.face = "south"
        for who in self.others:
            who.face = "east" if who.x < self.boy.x else "west"
        self.call("Your own head did this %d times." % self.presses, "Once for every press.")
        yield 3.6

    def blows(self, sheet, x, y):
        """One sheet of paper: up into the light, and then it sails down."""
        yield sheet.glide(x + 60, y - 50, 0.5)
        yield sheet.glide(x + 20, y, 0.9)
        yield sheet.glide(x + 50, y + 40, 1.1)
        yield sheet.glide(x + 10, y + 80, 1.3)

    def demo(self):
        while True:
            ride = self.place.ride if self.place else None
            if not self.place and self.time < 6:
                yield self.tap("space") if self.time > 1.5 and not self.pressed else 0.1
            elif ride and hasattr(ride, "cells") and not ride.flies and ride.out <= 0 and -0.12 < ride.into() < -0.02:
                yield self.tap("space")
            yield
            if self.time > 13:
                return
