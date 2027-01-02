"""The third year: winter night. Little kids stand outside the big window, and whatever he draws on the foggy glass turns into a painting and is really theirs."""
import math
import random

from glass import Drawing, Finger, Rail, Wet, far, frame, long, looks_like, path, reads
from minigame import Actor, Game, KeyPlate, chance, clamp, pictures
from moment import spray

pictures("kids.png", 112, 136, "yellow green purple orange teal white red tiny", whole=True)
pictures("faces.png", 40, 40, "yellow_face green_face purple_face orange_face teal_face white_face red_face tiny_face", whole=True)
pictures("arm_finger.png", 298, 326, "arm_finger", whole=True)
pictures("dabs.png", 16, 8, "dab_0 dab_1 dab_2", whole=True)
GIRLS = "yellow", "purple", "white", "tiny"
FLOOR = 256                                    # their boots, a bit below the sill
GLASS = 34, 20, 606, 240                       # where a finger can draw
HEAD = 586, 944                                # where his own head is, with z=600 so it's in front of everything
ON_TOP = "crown", "ears", "antlers"            # these sit on a head, so they fall down onto it
ARM = 144, 324                                 # how far the middle of the arm's lower edge is from the tip of the finger
GOOD = 45                                      # percent, and then you can tell what it is
ENOUGH = 32, 22, 16, 12                        # and that's enough the first, the second and the third time somebody tries, and a lost round counts like a try
CLOSE = 25                                     # the points for one that's only close
MORE = 8                                       # so many seconds longer a kid waits at the most when he's drawing
QUICK = 360                                    # how much a quick line is worth with the keys
HALF = 20                                      # and for one that was half done when the time was up
PARKED, BUS = 586, 452                         # where the school bus stands, and where it drives when it gets wings
WAITS = 14                                     # how many seconds a kid waits until the artist draws it
# what they ask for, what stands on top of the screen, where it goes from the middle of their feet, if it's in front of them, and what they say when they have it
WISHES = {
    "crown": ("I want to be a king.", "Draw a crown on %s head", 0, -114, True, "I'm the king!"),
    "wings": ("I want wings.", "Draw two wings behind %s", 0, -20, False, "I'm flying!"),
    "rocket": ("I want to fly a rocket.", "Draw a rocket around %s", 0, 2, True, "Bye, everybody!"),
    "snowman": ("Can I be a snowman?", "Draw a snowman around %s", 0, 2, True, "I'm not even cold!"),
    "ears": ("Can I have bunny ears?", "Draw bunny ears on %s head", 0, -112, True, "Look how high I can jump!"),
    "balloon": ("Can I have a balloon?", "Draw a balloon over %s hand", 50, -66, True, "It's lifting me up!"),
    "mustache": ("I want a big mustache.", "Draw a mustache under %s nose", 0, -38, True, "Good evening."),
    "antlers": ("I want to be a reindeer.", "Draw antlers on %s head", 0, -112, True, "Where's my sleigh?"),
    "duck": ("I want to ride a duck.", "Draw a big duck in front of %s", 0, 0, True, "Go, duck!"),
    "cactus": ("Can I be a cactus?", "Draw a cactus around %s", 0, 2, True, "Nobody hug me."),
}
# the color that flies off when it turns into a painting
PAINTS = {"crown": "#ffc93c", "wings": "#ffffff", "rocket": "#f0503c", "snowman": "#e6f2ff", "ears": "#ffb3cf", "balloon": "#f0503c", "mustache": "#4a4a63",
          "antlers": "#b9803f", "duck": "#ffd93c", "cactus": "#5fc25a"}
PUSHES = {"right": (1, 0), "left": (-1, 0), "down": (0, 1), "up": (0, -1)}
CALLED = {"wings": "wings", "ears": "ears", "antlers": "antlers"}


def his(who, wish):
    """The words for it, with him or her."""
    word = WISHES[wish][1]
    she = who in GIRLS
    if "head" in word or "hand" in word or "nose" in word:
        return word % ("her" if she else "his")
    return word % ("her" if she else "him")


class WinterNight(Game):
    title = "Winter night"
    how = "Little kids are outside the window. Draw what they want to be right on them, and it turns real. Try to get all ten."
    controls = [("mouse", "hold the button and follow the white marks"), ("space", "or put your finger on the glass"), ("arrows", "and push it along the marks")]
    arrows_by = "drag"
    goals = (250, 470, 580)
    scene = "yard"
    darkness = 0.16
    moves = []
    sounds_like = "kids"
    school = "In December 2025 Art Club helped at a winter night for elementary school kids."

    def start(self):
        Actor("window", 320, 342, shadow=False)
        # the lights: two lamps outside, the moon, the bus, the candle
        for x, y, far_ in ((340, 128, 70), (42, 150, 46), (493, 54, 60)):
            Actor(None, x, y, shines=far_, shadow=False)
        self.bus = Actor("bus", PARKED, 213, shadow=False)
        self.bus.attach(Actor(None, shines=44, shadow=False), 0, -40)
        self.bus_wings = []
        self.candle = Actor(None, 41, 236, shines=52, shadow=False)
        self.snow = [Actor("snow_far", 320 + 688 * i, 210, z=-90, shadow=False, layer=None, alpha=0.8) for i in (0, 1)]
        self.snow += [Actor("snow_near", 320 + 688 * i, 300, shadow=False) for i in (0, 1)]
        self.finger = Finger("arm", ARM, GLASS, self.mouse)
        # the arm fades while he draws, so he can see what's behind it, and only the finger stays
        self.solid = Actor("arm_finger", self.finger.x, self.finger.y, shadow=False, layer="front")
        self.head = Actor("head", HEAD[0], HEAD[1], z=600, layer="front", shadow=False)
        self.kids, self.others, self.lamps = [], [], []
        self.pen = self.sky = self.splat = None        # the line he's drawing right now, what he draws in the sky, and a snowball on the glass
        self.for_ = None                               # and the kid it's for
        self.up = False                                # his finger has to come off once before it draws again
        self.done = self.made = 0
        self.clear = self.touched = -9
        self.words = "Little kids want to be something"
        # whose drawing it is right now, the key that helps, and the ring where the line starts
        self.target, self.wishing, self.told, self.news = None, True, None, None
        self.tip = KeyPlate(x=320, y=200, layer="screen")
        self.ring = Drawing("#ffd24a", 3)
        self.ring.alpha = 0
        self.helped = 0                        # how many times an arrow key pushed the right way in a row, and then its plate gets pale
        self.stuck = 0                         # since when nothing moves

    # ---- the night, from the first kid to the last one

    def play(self):
        yield from self.one("orange", "crown", 320, 26)
        wishes = [("yellow", "wings"), ("red", "rocket"), ("white", "snowman")]
        for who, wish in wishes:
            yield from self.one(who, wish, 320, WAITS)
        # now they don't stand still
        yield 0.8
        # a snowball, and nobody else wants anything until the window is clean
        self.snowball()
        yield self.until(lambda: not self.splat)
        walks = [self.comes("purple", "ears", 190, 18, 70), self.comes("teal", "balloon", 430, 20, 70)]
        yield self.until(lambda: all([kid.happy for kid in walks]))
        # and now there are three of them at the same time, and whoever is happy makes room for the last one
        crowd = [self.comes("green", "mustache", 128, 19), self.comes("white", "antlers", 320, 19), self.comes("yellow", "duck", 512, 19)]
        yield self.until(lambda: any([kid.happy for kid in crowd]))
        yield 0.8
        free = next(kid for kid in crowd if kid.happy).home
        crowd.append(self.comes("red", "cactus", free, 18))
        yield self.until(lambda: all([kid.happy for kid in crowd]))
        yield 1.4
        if self.time < 68:
            # whoever is fast has time for one more
            yield from self.the_bus()
        yield from self.lights_out()
        yield from self.the_last_one()

    def demo(self):
        """Behind the start sign the first three get what they want."""
        for n in range(3):
            yield self.until(lambda: [kid for kid in self.kids if kid.here and not kid.happy])
            kid = [kid for kid in self.kids if kid.here and not kid.happy][0]
            yield 0.6
            for piece in kid.pieces:
                yield self.swipe(*(piece[::2] + piece[:1]), seconds=1.7)
                yield 0.2
            yield 1.5

    def the_bus(self):
        """There's still time, and one of them has an idea."""
        self.run(self.drives_up())
        kid = self.comes("purple", "wings", 214, 15, 0, (BUS, 228))
        yield self.until(lambda: kid.happy)
        yield self.until(lambda: kid.gone, 9)

    def drives_up(self):
        self.sound("bus_horn")
        yield 0.4
        speed = 0
        while self.bus.x > BUS + 1:
            speed = min(speed + 0.12, 3.2, (self.bus.x - BUS) * 0.05 + 0.2)
            self.bus.x -= speed
            self.bus.z = 1.5 * abs(math.sin(self.bus.x / 9))
            yield
        self.bus.z = 0

    def bus_flies(self, kid, thing):
        """The school bus takes off, and it goes past the moon like everybody else who has wings."""
        bus, size = self.bus, thing.scale
        x, y = thing.x - bus.x, thing.y - bus.y
        thing.remove()
        self.has_wings(size, x, y - 50 * size)
        self.sound("wings")
        self.tells(kid, "It's flying!", 2.2)
        self.after(0.5, self.sound, "bus_horn")
        gone = 0
        while bus.z < 330:
            gone += 1 / 60
            bus.z += max(0, gone - 0.6) * 2.3
            bus.x -= max(0, gone - 0.9) * 0.9
            bus.angle = 7 * math.sin(gone * 3) + min(14, gone * 6)
            if gone < 0.6:
                bus.x += math.sin(gone * 60) * 0.8
            if int(gone * 3) != int((gone - 1 / 60) * 3):
                self.sound("wings")
                self.burst("dust", (bus.x, 212), 3)
                kid.hop(16)
            yield
        self.run(self.leaves_and_goes(kid))
        bus.angle = 6
        yield from self.flies_by(bus, 720, -80, 70)

    def has_wings(self, size=1, x=0, y=-34):
        for name, side in (("wing_left", -1), ("wing_right", 1)):
            half = Actor(name, 0, 0, joint="right" if side < 0 else "left", scale=size, shadow=False)
            self.bus.attach(half, x, y, behind=True)
            half.side = side
            self.bus_wings.append(half)

    def leaves_and_goes(self, kid):
        yield from self.leaves(kid)
        self.goes(kid)

    def one(self, who, wish, x, waits):
        """One kid comes to the window and gets what they want. The next one is already on the way when this one runs off."""
        kid = self.comes(who, wish, x, waits)
        yield self.until(lambda: kid.happy)
        yield 1.1

    def comes(self, who, wish, x, waits, walks=0, spot=None):
        """Somebody comes up to the window and says what they want to be. With a spot it isn't for them, it's for something over there."""
        kid = self.somebody(who, -70 if x < 330 else 710)
        kid.wish, kid.home, kid.walks, kid.patience, kid.spot = wish, x, walks, waits, spot
        self.run(self.waits_for(kid))
        return kid

    def somebody(self, who, x):
        """One of the kids, and nobody has asked them anything yet."""
        kid = Actor(who, x, FLOOR, shadow=False)
        kid.who, kid.home, kid.walks = who, x, 0
        kid.happy = kid.here = kid.reading = kid.not_theirs = False
        kid.fog = kid.line = kid.hint = kid.under = kid.wish = kid.wide = kid.rail = None
        kid.covered = set()
        kid.more = MORE                        # how many seconds longer they wait at the most while he draws
        kid.had = 0                            # the most of it that was right once
        kid.halves, kid.tries, kid.beat = [], 0, random.uniform(0, 6)
        # what they say comes from beside them, so it never covers what he draws
        kid.voice = Actor(None, x, FLOOR)
        kid.attach(kid.voice, -78, -88)
        self.kids.append(kid)
        return kid

    def tells(self, kid, text, seconds=1.8):
        kid.voice.hush()
        kid.voice.say(text, seconds, big=True)

    def waits_for(self, kid):
        says, word, dx, dy, front, after = WISHES[kid.wish]
        kid.not_theirs = bool(kid.spot)
        kid.spot = kid.spot or (kid.home + dx, FLOOR + dy)
        dots = kid.outline = path(kid.wish, *kid.spot)
        kid.pieces = [[dots[0]]]
        for one, dot in zip(dots, dots[1:]):
            if far(one[0], one[1], dot[0], dot[1]) > 17:
                kid.pieces.append([])
            kid.pieces[-1].append(dot)
        kid.rail = Rail(kid.pieces)
        # somebody who's fast draws on them while they still hop in
        kid.wide = min([d[0] for d in dots]) - kid.home, max([d[0] for d in dots]) - kid.home
        yield from self.hops_to(kid, kid.home, 260)
        self.tells(kid, "The bus wants to fly too." if kid.not_theirs else says, 2.2)
        self.asks()
        # he breathes on the glass, and there's fog right where the drawing has to go
        x, y = sum([d[0] for d in dots]) / len(dots), sum([d[1] for d in dots]) / len(dots)
        kid.fog = Actor("fog", x, min(286, y + 118), z=0, alpha=0, scale=0.5, shadow=False)
        kid.fog.off = kid.fog.x - kid.x
        self.sound("breath")
        kid.here, kid.since = True, self.time
        kid.fog.grow(1.05, 0.5)
        # when it gets late nobody waits that long any more
        kid.patience *= (1 if self.time < 66 else 0.8 if self.time < 88 else 0.55) * (1 + 0.1 * self.lost_rounds)
        self.hints(kid)
        yield self.until(lambda: kid.happy or self.time - kid.since > kid.patience)
        if not kid.happy:
            # nobody goes home without it, so the artist draws it. but not while he's drawing the end of it
            yield self.until(lambda: not kid.reading and not (self.pen and self.for_ is kid and self.stuck < 0.8), 4)
            yield self.until(lambda: not kid.reading, 2)
            if not kid.happy:
                yield from self.artist_draws(kid)

    def hints(self, kid):
        """Snowflakes stick to the window right where the line has to go. The ones he has are gone."""
        if not kid.hint:
            # dark under white, so they can be seen in front of snowy trees too
            kid.under = Drawing("#0b1630", 4.5)
            kid.hint = Drawing("#ffffff", 2)
        dots = []
        for n, (x, y) in enumerate(kid.outline):
            if n not in kid.covered:
                big = 3.8 if n % 3 == 0 else 2.8
                dots += [(x - big, y), (x + big, y), None, (x, y - big), (x, y + big), None]
        kid.hint.points, kid.under.points = dots, list(dots)
        kid.hint.x = kid.under.x = kid.x - kid.home

    def asks(self):
        """The line on top says who wants what right now, and how long they still wait."""
        if not self.wishing:
            return
        done = "%d of 10 wishes" % self.done
        waiting = [kid for kid in self.kids if kid.wish and not kid.happy]
        kid = self.target if self.target in waiting else waiting[0] if waiting else None
        if self.splat:
            text, sub = "Rub the snow off the window", "hold the button and rub" if not self.finger.keys else done
        elif self.news and self.time < self.news[1]:
            text, sub = self.news[0], done
        elif kid:
            text, sub = "Draw two wings on the bus" if kid.not_theirs else his(kid.who, kid.wish), done
            left = math.ceil(kid.patience - self.time + kid.since) if kid.here else 99
            if left < 7:
                sub = "%d seconds left" % left if left > 1 else "1 second left"
            elif not self.done and not self.finger.known:
                sub = "hold the mouse button, or press Space"
            elif not self.done and not self.finger.keys:
                sub = "hold the button and follow the white marks"
        elif self.made or self.done:
            text, sub = "Now it's real", done
        else:
            text, sub = "Here comes the first kid", done
        if self.told != (text, sub):
            self.told = text, sub
            self.call(text, sub)

    def tells_all(self, text, seconds=2.6):
        self.news = text, self.time + seconds
        self.asks()

    def chooses(self):
        """Whose drawing is next: the one he's drawing on or pointing at, or else who waits the longest."""
        waiting = [kid for kid in self.kids if kid.here and not kid.happy]
        if self.for_ in waiting:
            self.target = self.for_
        elif self.finger.known and not self.finger.keys and self.closest(*self.finger.tip):
            self.target = self.closest(*self.finger.tip)
        elif self.target not in waiting:
            self.target = min(waiting, key=lambda kid: kid.patience + kid.since) if waiting else None

    def helps(self, dt):
        """The ring where the line starts, and the key he needs next, on the back of his hand where it covers nothing."""
        finger, kid = self.finger, self.target
        keys = finger.keys or not finger.known
        x, y = finger.tip
        x, low = clamp(x + 74, 90, 548), clamp(y + 74, 120, 296)
        if [one for one in self.kids if one.here and not one.happy and abs(one.x - x) < 90]:
            # lower, or somebody's face is behind it
            low = max(low, 250)
        self.tip.x, self.tip.y = x, self.tip.y + (low - self.tip.y) * min(1, dt * 12)
        x = finger.tip[0]
        was, self.ring.alpha = self.ring.alpha, 0
        if self.sky is not None:
            return self.tip.show("space", "Finger on the glass") if keys and not finger.down else self.tip.show()
        if self.splat:
            if not keys:
                return self.tip.show()
            if not finger.down:
                return self.tip.show("space", "Finger on the glass")
            left = self.tip.text.startswith("[left") and x > self.splat.x - 30 or x > self.splat.x + 30
            return self.tip.show("left" if left else "right", "Rub")
        if not kid or not kid.here or kid.happy or kid.reading:
            return self.tip.show()
        if not self.pen:
            # a gold ring pulses where the line starts
            new = int(self.time * 15) != int((self.time - dt) * 15)
            piece = self.next_line(kid) if new else None
            if not new:
                self.ring.alpha = was
            elif piece:
                big = 7 + 2.5 * math.sin(self.time * 6)
                a, b = kid.rail.dot(kid.rail.at) if finger.keys else piece[0]
                a += kid.x - kid.home
                self.ring.points = [(a + big * math.cos(i * 0.5236), b + big * math.sin(i * 0.5236)) for i in range(13)]
                self.ring.alpha = 1
        if not keys:
            return self.tip.show()
        if not finger.down:
            return self.tip.show("space", "Finger on the glass")
        key = kid.rail.best_key()
        if finger.flies or self.up:
            return
        # once he knows how it works it's pale, and it's bright again when he stands still
        self.tip.show(key, "Draw", now=self.helped < 4 or self.stuck > 0.5)

    def next_line(self, kid):
        """The first line of the outline where snowflakes are left."""
        i = 0
        for piece in kid.pieces:
            if [k for k in range(i, i + len(piece)) if k not in kid.covered]:
                return piece
            i += len(piece)

    # ---- drawing

    def press(self, key):
        finger = self.finger
        if not finger:
            return
        if key == "space":
            finger.down = not finger.down
            finger.keys = finger.known = True
            finger.still = self.mouse
            self.up = False
        elif key in PUSHES and finger.keys and self.sky is None and not self.splat:
            if finger.down and finger.rail:
                if finger.rail.slip(*PUSHES[key]):
                    self.sound("squeak")
                    self.helped = 0
                else:
                    self.helped += 1
            elif not finger.down:
                # with more than one of them, left and right go to the next one
                way = PUSHES[key][0]
                beside = [kid for kid in self.kids if kid.here and not kid.happy and self.target and (kid.home - self.target.home) * way > 40]
                if beside:
                    self.target = min(beside, key=lambda kid: abs(kid.home - self.target.home))

    def click(self, x, y, thing):
        if self.finger:
            self.finger.pressed = self.time, x, y

    def closest(self, x, y, here=True):
        """The kid whose drawing this could be, or None when it's somewhere else on the window. Without here it's one who's still on the way to that place."""
        best, how_far = None, 46
        for kid in self.kids:
            if kid.here == here and kid.wide and not kid.happy:
                at = kid.x if here else kid.home
                away = max(at + kid.wide[0] - x, x - at - kid.wide[1], 0)
                if away < how_far:
                    best, how_far = kid, away
        return best

    def update(self, dt):
        self.moves_on(dt)
        finger = self.finger
        if not finger:
            return
        # a short click leaves his finger on the glass, for everybody who draws on a touchpad
        if finger.pressed and not self.mouse_down:
            since, x, y = finger.pressed
            finger.pressed = None
            if self.time - since < 0.22 and self.mouse and far(x, y, *self.mouse) < 7:
                finger.down = not finger.down or finger.keys
                finger.keys = False
            else:
                finger.down = False
        self.chooses()
        kid = self.target if self.sky is None and not self.splat else None
        shift = kid.x - kid.home if kid else 0
        rest = None
        if self.splat:
            rest = self.splat.x + 20, self.splat.y - 60
        elif self.sky is None and (finger.keys or not finger.known):
            rest = (clamp(kid.home + 112, 150, 560) if kid else 440), 214
        was = finger.tip
        touches = finger.follow(self, dt, kid and kid.rail, shift, rest)
        self.stuck = 0 if touches and far(*was, *finger.tip) > 0.7 else self.stuck + dt
        for one in self.kids:
            if one.here and not one.happy:
                # nobody gets cold while he draws on them, and the keys take longer. and who isn't his turn waits longer too
                more = dt * (0 if self.stuck > 4 else 0.5 if one is not kid else 0.7 if finger.keys and self.stuck < 2 else 0.4 if self.stuck < 1 else 0)
                if one.more > 0:
                    one.more -= more
                    one.since += more
        if self.pen and not self.for_ and finger.rail:
            # he drew next to somebody, and now the finger sticks to that kid. that's a new line
            self.lifts()
        if int(self.time * 6) != int((self.time - dt) * 6):
            self.asks()
        self.helps(dt)
        self.solid.x, self.solid.y = finger.x, finger.y + 0.1
        looks = self.time - self.clear < 1.7 and not self.pen and not touches
        if touches or [one for one in self.kids if one.reading]:
            self.touched = self.time
        for part, much in ((finger, 0.25 if looks else 0.35 if self.time - self.touched < 0.7 else 0.6 if kid and finger.known and not finger.keys else 1), (self.solid, 0.25 if looks else 1)):
            part.alpha += (much - part.alpha) * min(1, dt * 14)
        self.head.x += (HEAD[0] + (finger.tip[0] - 320) * 0.06 - self.head.x) * min(1, dt * 5)
        if self.up:
            self.up = touches
            return
        if touches:
            self.draws(dt)
        elif self.pen:
            self.lifts()
        else:
            self.broke = True

    def draws(self, dt):
        x, y = self.finger.tip
        if self.splat and (self.rubs(x, y) or self.finger.keys):
            # with the keys he only rubs, or the way to the snowball would be a line too
            if self.pen:
                self.pen.up()
                self.pen.last = x, y
            return
        if self.sky is not None:
            return self.strings(x, y)
        if not self.pen:
            self.for_ = kid = self.target if self.finger.rail else self.closest(x, y)
            soon = None if kid or self.finger.keys else self.closest(x, y, False)
            if kid and kid.line and self.finger.rail and not kid.line.keys:
                # what he drew with the mouse is in the way now
                self.run(kid.line.runs_down())
                kid.line, kid.covered = None, set()
            self.pen = kid and kid.line or soon and soon.line or Wet(self)
            self.pen.soon = soon
            if kid or soon:
                (kid or soon).line = self.pen
            self.pen.began = x, y
            self.pen.much = self.pen.squeaks = 0
            if not self.pen.points:
                self.pen.keys, self.pen.whole, self.pen.seconds = bool(self.finger.rail), False, 0
            self.pen.last = x, y
            self.pen.part = self.finger.rail.n if self.finger.rail else 0
        pen, kid = self.pen, self.for_
        if pen.soon and pen.soon.here:
            self.for_, pen.soon = pen.soon, None
            kid = self.for_
        if kid:
            if kid.happy:
                self.pen = self.for_ = None
                self.comes_off()
                return
            pen.goes_with(kid.x - kid.home)
        if self.finger.flies:
            pen.last = pen.began = x, y
            return
        step = far(x, y, *pen.last)
        pen.last = x, y
        pen.much += step
        pen.seconds += dt
        pen.squeaks += step
        pen.add(x - pen.x, y)
        if pen.squeaks > 60:
            pen.squeaks = 0
            self.sound("squeak")
        if kid and self.covers(kid, x - pen.x, y):
            self.hints(kid)
        rail = self.finger.rail
        if kid and rail:
            # with the keys it hops to the next line all by itself
            if rail.whole:
                self.finger.down, pen.whole = False, True
                return self.lifts()
            if rail.n != pen.part:
                pen.up()
                pen.part = rail.n
                px, py = rail.dot(0)
                self.finger.touch(px + pen.x, py)
                pen.last = self.finger.tip
            return
        # back where he started, and it's a whole thing
        if pen.much > 120 and far(x, y, *pen.began) < 9 and kid and pen.much > 0.7 * long([path(kid.wish, 0, 0)]):
            self.lifts()
            self.comes_off()

    def covers(self, kid, x, y):
        """The snowflakes his finger goes over are gone, so he sees what's still missing."""
        news = [i for i, (a, b) in enumerate(kid.outline) if i not in kid.covered and abs(a - x) < 14 and abs(b - y) < 14]
        for i in news:
            kid.covered.add(i)
        return bool(news)

    def comes_off(self):
        """The drawing is done and his finger is still on the glass. It has to come off before the next one, and with the keys it does that by itself."""
        if self.finger and self.finger.keys:
            self.finger.down = False
        self.up = bool(self.finger and self.finger.down or self.mouse_down)

    def lifts(self):
        """His finger comes off, and now it counts."""
        pen, kid = self.pen, self.for_
        self.pen = self.for_ = None
        pen.up()
        pen.rests = self.time
        if kid and pen.keys and not pen.whole and self.finger.keys:
            # he only lifted his finger, and the line waits there until he goes on
            return
        if kid:
            # somebody who draws fast is done with the next line before the last one is read
            kid.again = kid.reading
            if not kid.reading:
                self.run(self.looks(kid, pen))
        elif pen.soon:
            self.run(self.early(pen.soon, pen))
        elif pen.much > 60:
            self.run(self.anywhere(pen))
        else:
            pen.remove()

    def early(self, kid, pen):
        """He was faster than the kid. It stays on the glass until they stand there, and then it counts."""
        yield self.until(lambda: kid.here)
        if kid.line is not pen or self.pen is pen or kid.happy or kid.reading:
            return
        pen.soon = None
        if long(pen.lines) < 60:
            kid.line = None
            pen.remove()
            return
        pen.rests = self.time
        yield from self.looks(kid, pen)

    def looks(self, kid, pen):
        """What did he draw on that kid?"""
        kid.reading = kid.again = True
        while kid.again:
            kid.again = False
            big = self.how_big(kid, pen)
            for found in reads(pen.lines, kid.wish, kid.spot, 1 if big > 0.72 else 0.72):
                yield
            if kid.happy:
                break
        kid.reading = False
        if kid.happy:
            return
        percent, x, y, size, tilt = found
        if pen.whole:
            # all the way round with the keys always counts, and every slip makes it a bit more crooked
            # and the line is always neat then, so here it's the quick ones that get more
            quick = long(kid.pieces) / Finger.speed / max(0.1, pen.seconds)
            percent, x, y, size, tilt = clamp(QUICK * (quick - 0.25) - 5 * kid.rail.slips, GOOD, 100), kid.spot[0], kid.spot[1], 1, 0
        if percent >= ENOUGH[min(kid.tries + self.lost_rounds, 3)]:
            yield from self.gets(kid, pen, percent, x, y, max(size, 0.72), tilt)
            return
        # there may be more to come. while he waits the game already thinks about the other things it could be, and then it runs down
        rests, wait = pen.rests, 0.8 if long(pen.lines) > 0.85 * long([path(kid.wish, 0, 0)]) else 3.5 if self.finger.keys else 2.2

        def goes_on():
            return kid.happy or self.pen is pen or pen.rests != rests or kid.line is not pen
        other = None
        if big > 0.6:
            for other in self.most_like(pen, kid.wish):
                if goes_on():
                    return
                yield
        yield self.until(goes_on, max(0.05, rests + wait - self.time))
        if goes_on():
            return
        word, stays = self.whats_off(kid, pen, big)
        if stays and not other:
            # it's right so far, so it stays and he only draws the rest
            self.sound("breath")
            self.tells(kid, word, 1.6)
            return
        self.keeps(kid, pen)
        kid.line, kid.covered = None, set()
        kid.tries += 1
        if other:
            thing = yield from self.turns_real(pen, *other)
            self.tells(kid, "That's %s!" % (CALLED.get(other[0]) or "a " + other[0]), 1.5)
            self.sound("laugh")
            yield 1.3
            self.falls(thing)
        else:
            self.sound("wrong")
            kid.wiggle()
            self.tells(kid, word, 1.8)
            yield from pen.runs_down()
        if not kid.happy:
            self.hints(kid)

    def keeps(self, kid, pen):
        """How much of it he had. A scribble all over them is nothing."""
        if long(pen.lines) < 1.5 * long(kid.pieces):
            kid.had = max(kid.had, len(kid.covered) / len(kid.outline))

    def whats_off(self, kid, pen, big):
        """What the kid says when it isn't right yet, and True when it only isn't finished."""
        mine, right = [frame([dot for line in lines for dot in line]) for lines in (pen.lines or [[(0, 0)]], [kid.outline])]
        over, down = mine[0] + mine[2] / 2 - right[0] - right[2] / 2, mine[1] + mine[3] / 2 - right[1] - right[3] / 2
        much, has = long(pen.lines) / long(kid.pieces), len(kid.covered) / len(kid.outline)
        if 0.3 < has < 0.8 and much < has + 0.25:
            return "Almost. A part is still missing.", True
        if big < 0.6:
            return "Bigger, please.", False
        if big > 1.45:
            return "That's too big. Smaller, please.", False
        if abs(over) > 20 and abs(over) >= abs(down):
            return "Too far %s." % ("right" if over > 0 else "left"), False
        if abs(down) > 20:
            return "Too low." if down > 0 else "Too high.", False
        return "Almost. Stay on the white marks.", False

    def how_big(self, kid, pen):
        """How big he drew it, next to how big it should be."""
        mine, right = [frame([dot for line in lines for dot in line]) for lines in (pen.lines or [[(0, 0)]], [kid.outline])]
        return math.sqrt(mine[2] * mine[3] / right[2] / right[3])

    def anywhere(self, pen):
        """He can draw on the lamp and on the moon too. It turns into a painting there, and when somebody wants exactly that, it's theirs."""
        best = None
        for best in self.most_like(pen):
            yield
        if not best:
            yield from pen.runs_down()
            return
        for kid in self.kids:
            if kid.wish == best[0] and not kid.happy:
                yield self.until(lambda: kid.here)
                if not kid.happy:
                    yield from self.gets(kid, pen, GOOD, *best[1:], flies=True)
                    return
        thing = yield from self.turns_real(pen, *best)
        thing.layer = "floor"
        self.others.append(thing)
        if len(self.others) > 3:
            self.others.pop(0).hurry = True
        yield from self.goes_off(thing, best[0])

    def goes_off(self, thing, name):
        """Nobody wanted it, so it doesn't stay in front of them. What can fly flies, and the rest slides down like wet paint."""
        gone, speed, flies = 0, 0, name in ("balloon", "rocket", "wings")
        thing.hurry = False
        yield self.until(lambda: thing.hurry, 1 if flies else 2.6)
        if name == "rocket":
            self.sound("burner")
        while -20 < thing.y < 420 and not thing.gone:
            gone += 1 / 60
            speed = min(speed + (0.09 if name == "rocket" else 0.03), 5 if name == "rocket" else 1.5 if flies else 3.4)
            thing.y += -speed if flies else speed
            if flies and name != "rocket":
                thing.x += math.sin(gone * 1.7) * 0.7
            elif flies and chance(0.4):
                self.burst("smoke", (thing.x, thing.y + 4), 2)
            yield
        if thing in self.others:
            self.others.remove(thing)
        thing.remove()

    def most_like(self, pen, but=None):
        """The one of the ten things that looks most like it, ready to be painted right there. None when it's nothing."""
        best = 0.68, None
        for name in WISHES:
            if name != but:
                for found in looks_like(pen.lines, name):
                    yield
                best = max(best, (found[0], name) + found[1:])
        if best[1]:
            much, name, x, y, size, tilt = best
            yield name, x + pen.x, y, size, tilt

    def turns_real(self, pen, name, x, y, size, tilt):
        """THE MOMENT. The line pulls itself together, flashes, and the painting is there."""
        pen.dries(PAINTS[name])
        dots = path(name, x - pen.x, y, size, tilt)
        yield from pen.becomes(dots, 0.14)
        # real brush strokes run round it, and then the inside is there too
        dabs = []
        for i, ((ax, ay), (bx, by)) in enumerate(zip(dots, dots[1:])):
            if far(ax, ay, bx, by) < 20:
                dabs.append(Actor("dab_%d" % (i % 3), (ax + bx) / 2 + pen.x, (ay + by) / 2 + 4, angle=math.degrees(math.atan2(by - ay, bx - ax)), joint="middle",
                                  tint=PAINTS[name], layer="air", scale=1.15, shadow=False))
            if i % 6 == 5:
                yield
        pen.remove()
        yield 0.05
        for dab in dabs:
            dab.remove()
        thing = Actor(name, x, y, scale=size * 1.18, angle=tilt, joint="bottom", shadow=False)
        thing.flash()
        thing.grow(size, 0.25)
        # his arm is in the way, so for a moment he can look through it
        self.clear = self.time
        self.sound("right")
        self.burst("sparks", (x, y - 40 * size), 10)
        spray(self, x, y - 50 * size, PAINTS[name], 9, 62)
        self.freeze(0.05)
        return thing

    def gets(self, kid, pen, percent, x, y, size, tilt, flies=False):
        """You can tell what it is, so now it's real. When he drew it somewhere else it flies over to them first."""
        if kid.line and kid.line is not pen:
            self.run(kid.line.runs_down())
        kid.happy, kid.line = True, None
        self.done += not kid.not_theirs
        points = CLOSE if percent < GOOD else 40 + int(20 * (percent - GOOD) / (100 - GOOD))
        self.score += points
        if self.pen is pen:
            self.pen = self.for_ = None
            self.comes_off()
        self.clears(kid)
        self.asks()
        shift = 0 if flies else kid.x - kid.home
        thing = yield from self.turns_real(pen, kid.wish, x + shift, y, size, tilt)
        if flies:
            yield 0.15
            self.sound("whoosh")
            yield thing.glide(kid.spot[0] + (0 if kid.not_theirs else kid.x - kid.home), kid.spot[1], 0.4)
        self.float("+%d" % points if points > CLOSE else "+%d Close" % points, (kid.x, FLOOR - 170), "good")
        yield from self.wears(kid, thing)

    def artist_draws(self, kid):
        """Nobody goes home without it. This one doesn't count for him, but what he had of it does."""
        if kid.line:
            self.keeps(kid, kid.line)
        half = kid.had >= 0.5
        if self.pen and self.for_ is kid:
            self.pen = self.for_ = None
            self.comes_off()
        if kid.line:
            self.run(kid.line.runs_down())
        kid.happy, kid.line = True, None
        if half:
            self.score += HALF
            self.float("+%d" % HALF, (kid.x, FLOOR - 170), "good")
        self.tells_all("You drew half, the artist did the rest" if half else "Time's up. The artist draws this one", 3)
        self.clears(kid)
        pen = Wet(self)
        dots = path(kid.wish, *kid.spot)
        pen.goes_with(kid.x - kid.home)
        for i, (x, y) in enumerate(dots):
            pen.add(x, y)
            if i % 3 == 0:
                yield
        thing = yield from self.turns_real(pen, kid.wish, kid.spot[0] + kid.x - kid.home, kid.spot[1], 1, 0)
        yield from self.wears(kid, thing)

    def clears(self, kid):
        """The fog and the snowflakes go away."""
        if kid.hint:
            kid.hint.remove()
            kid.under.remove()
            kid.hint = kid.under = None
        fog, kid.fog = kid.fog, None
        self.run(self.fades(fog))

    def fades(self, thing, seconds=0.6):
        was = thing.alpha
        for i in range(int(seconds * 30)):
            thing.alpha = was * (1 - i / seconds / 30)
            yield 0.03
        thing.remove()

    def falls(self, thing):
        thing.turn(thing.angle + random.choice((-80, 80)), 0.7)
        self.run(self.drops_out(thing))

    def drops_out(self, thing):
        speed = -60
        while thing.y < 480 and not thing.gone:
            speed += 14
            thing.y += speed / 60
            yield
        thing.remove()

    # ---- what they do with it

    def wears(self, kid, thing):
        """It's theirs now, and everybody does something else with it."""
        says, word, dx, dy, front, after = WISHES[kid.wish]
        if thing.gone or kid.gone:
            return
        if kid.not_theirs:
            self.made += 1
            yield from self.bus_flies(kid, thing)
            return
        if kid.wish in ON_TOP and thing.y < FLOOR + dy - 3:
            # he drew it a bit too high, so it drops onto the head, just as crooked
            yield thing.glide(clamp(thing.x, kid.x - 18, kid.x + 18), FLOOR + dy, 0.16)
            self.sound("plop")
            kid.hop(5, 0.16)
        if thing.gone or kid.gone:
            return
        kid.attach(thing, thing.x - kid.x, thing.y - kid.y + kid.z, behind=not front)
        kid.thing = thing
        self.made += 1
        self.tells(kid, after, 1.8)
        yield from getattr(self, "does_" + kid.wish)(kid, thing)
        self.goes(kid)

    def hops_to(self, kid, x, speed=200, high=12):
        """They don't walk, they hop."""
        start, gone = kid.x, 0
        way = 1 if x > start else -1
        while abs(x - kid.x) > 3 and not kid.gone:
            step = min(speed / 60, abs(x - kid.x))
            kid.x += way * step
            gone += step
            wave = abs(math.sin(gone / 22))
            kid.z = high * wave
            kid.angle = way * 5 * math.sin(gone / 22)
            yield
        kid.z = kid.angle = 0

    def leaves(self, kid, speed=230, high=12):
        return self.hops_to(kid, -120 if kid.x < 300 else 760, speed, high)

    def does_crown(self, kid, thing):
        self.sound("trophy")
        kid.hop(22)
        yield 0.5
        for other in self.kids:
            if other is not kid and other.here:
                other.hop(8)
        yield 0.9
        yield from self.hops_to(kid, 548, 200)
        # the king stays there and looks at everything until it gets full
        yield self.until(lambda: self.done > 3 or len(self.kids) > 2, 40)
        yield from self.leaves(kid)

    def does_wings(self, kid, thing):
        x, y, size, tilt = thing.x - kid.x, thing.y - kid.y, thing.scale, thing.angle
        kid.drop(thing)
        thing.remove()
        for name, side in (("wing_left", -1), ("wing_right", 1)):
            half = Actor(name, kid.x, kid.y, joint="right" if side < 0 else "left", scale=size, shadow=False)
            kid.attach(half, x, y - 50 * size, behind=True)
            half.side = side
            kid.halves.append(half)
        self.sound("wings")
        kid.flaps = self.time
        gone = 0
        while kid.y > -150:
            gone += 1 / 60
            kid.y -= max(0, gone - 0.5) * 2.2
            kid.x += math.sin(gone * 2) * 1.6
            if int(gone * 3) != int((gone - 1 / 60) * 3):
                self.sound("wings")
            yield
        yield from self.flies_by(kid, 700, -60, 74)

    def flies_by(self, kid, start, end, y):
        """Far away in the sky, past the moon."""
        kid.scale, kid.x, kid.y, kid.z = 0.36, start, 120, 120 - y - 24
        while abs(kid.x - end) > 6:
            kid.x += (1 if end > start else -1) * 2.6
            kid.z = 120 - y - 24 + 9 * math.sin(kid.x / 34)
            yield

    def does_rocket(self, kid, thing):
        face = Actor(kid.who + "_face", kid.x, kid.y, scale=thing.scale, shadow=False)
        kid.attach(face, thing.x - kid.x, thing.y - kid.y - 88 * thing.scale)
        kid.picture = None                     # the kid is inside now
        self.sound("burner")
        x = kid.x
        for i in range(48):
            kid.x = x + (i % 4 - 1.5) * 1.6
            if i % 8 == 0:
                self.burst("smoke", (x, 238), 5)
            yield
        self.shake(5, 0.6)
        self.sound("firework")
        speed = 0
        while kid.y > -60:
            speed += 0.16
            kid.y -= speed
            if chance(0.4):
                self.burst("smoke", (kid.x, min(238, kid.y + 6)), 2)
            yield
        yield 0.5
        # and once more, very small, past the moon
        kid.scale, kid.x, kid.y, kid.z = 0.3, 600, 130, 0
        kid.angle = -28
        while kid.z < 170:
            kid.z += 2.4
            kid.x -= 1.3
            yield

    def does_snowman(self, kid, thing):
        kid.picture = None                     # the kid is inside now
        yield 0.7
        for i in range(2):
            self.squash(kid)
            yield 0.5
        yield from self.leaves(kid, 190, 34)

    def squash(self, kid):
        kid.hop(26, 0.36)
        self.sound("plop")

    def does_ears(self, kid, thing):
        yield 0.5
        for high in (40, 76, 128):
            kid.hop(high, 0.3 + high / 260)
            self.sound("whoosh")
            yield 0.36 + high / 260
            self.burst("dust", (kid.x, 240), 5)
        yield from self.leaves(kid, 300, 46)

    def does_balloon(self, kid, thing):
        yield 0.6
        gone = 0
        while kid.y > -90:
            gone += 1 / 60
            kid.y -= min(1.1, gone * 0.7)
            kid.x += math.sin(gone * 1.7) * 0.8
            kid.angle = math.sin(gone * 1.7) * 7
            yield

    def does_mustache(self, kid, thing):
        yield 0.6
        kid.turn(10, 0.25)
        yield 0.45
        kid.turn(0, 0.25)
        yield 0.8
        yield from self.leaves(kid, 110, 5)

    def does_antlers(self, kid, thing):
        yield 0.5
        for x in (kid.x + (150 if kid.x < 320 else -150), kid.x):
            self.sound("step_snow")
            yield from self.hops_to(kid, x, 330, 26)
        self.sound("step_snow")
        yield from self.leaves(kid, 380, 26)

    def does_duck(self, kid, thing):
        # up on its back, and off they go
        kid.drop(thing)
        thing.angle = 0
        kid.hop(90, 0.5)
        yield 0.3
        thing.x, thing.y = kid.x, FLOOR + 4
        thing.attach(kid, -8, -58 * thing.scale, behind=True)
        self.sound("quack")
        yield 0.5
        yield from self.leaves(thing, 150, 8)
        thing.remove()

    def does_cactus(self, kid, thing):
        face = Actor(kid.who + "_face", kid.x, kid.y, scale=0.8 * thing.scale, shadow=False)
        kid.attach(face, thing.x - kid.x, thing.y - kid.y - 90 * thing.scale)
        kid.picture = None                     # the kid is inside now
        for other in self.kids:
            if other is not kid and other.here and not other.happy:
                other.hop(10)
        yield 2.2
        yield from self.leaves(kid, 150, 16)

    # ---- a snowball

    def snowball(self):
        """Somebody hits the window. It covers a part of it until he rubs it off."""
        self.splat = Actor("splat", 310, 176, layer="air", scale=1.5, shadow=False)
        self.splat.left = 170
        self.splat.last = None
        self.splat.pop(1.3)
        self.sound("snowball")
        self.shake(4, 0.2)
        self.asks()
        self.after(6, self.slides_off, self.splat)

    def slides_off(self, splat):
        """Nobody rubbed it off, and the window is warm."""
        if self.splat is splat:
            self.splat = None
            self.sound("plop")
            self.falls(splat)
            self.asks()

    def rubs(self, x, y):
        splat = self.splat
        if abs(x - splat.x) > 74 or abs(y - splat.y + 72) > 76:
            return False
        if splat.last:
            splat.left -= far(x, y, *splat.last)
        splat.last = x, y
        splat.alpha = clamp(splat.left / 170, 0.25, 1)
        if splat.left < 0:
            self.splat = None
            if self.finger.keys:
                self.finger.down = False
            self.sound("plop")
            self.burst("drops", (splat.x, splat.y - 60), 14)
            self.falls(splat)
            self.asks()
        return True

    # ---- the last part

    def lights_out(self):
        """The lights go out inside, everybody comes back, and he draws lamps into the sky."""
        self.wishing = False
        self.pen = self.for_ = None
        self.sound("switch")
        self.darkness = 0.72
        for thing in self.others:
            thing.hurry = True
        yield self.banner("Lights out", "Now draw lamps into the sky.", 1.6)
        self.sky, self.sky_line, self.broke = [], None, False
        self.cord = Drawing("#1b1730", 2, layer="floor")
        self.call("Draw lamps into the sky", "Space, then push with the arrow keys" if self.finger.keys else "hold the button and draw")
        self.run(self.parade())
        yield 14
        lamps = self.hung = self.sky
        self.sky = None
        self.up = True
        self.call()
        yield 0.3
        for lamp in lamps:
            lamp.pop(1.5)
        self.sound("switch")

    def strings(self, x, y):
        """One lamp every few steps along his line."""
        last = self.sky_line
        if last and far(x, y, *last) < 21 or len(self.sky) > 44:
            return
        self.sky_line = x, y
        n = len(self.sky)
        # a cord goes from lamp to lamp, and it hangs down a bit between them
        if last and far(x, y, *last) < 60 and not self.broke:
            self.cord.add((x + last[0]) / 2, (y + last[1]) / 2 + 3)
        else:
            self.cord.up()
        self.cord.add(x, y)
        self.broke = False
        lamp = Actor(("lantern-orange", "lantern-teal", "bulb")[n % 3], x, y + 16, shadow=False, scale=1.8, shines=44)
        lamp.grow(1.7 if n % 3 == 2 else 1, 0.25)
        lamp.swings = 6
        self.sky.append(lamp)
        self.sound("bulb")
        self.burst("sparks", (x, y), 3)

    def parade(self):
        """Everybody he helped comes by once more with what they got."""
        line = [("orange", "crown"), ("purple", "ears"), ("green", "mustache"), ("white", "snowman"), ("white", "antlers"), ("red", "cactus")]
        fly = self.somebody("yellow", 740)
        for name, side in (("wing_left", -1), ("wing_right", 1)):
            half = Actor(name, fly.x, fly.y, joint="right" if side < 0 else "left", shadow=False)
            fly.attach(half, 0, -70, behind=True)
            half.side = side
            fly.halves.append(half)
        self.run(self.loops(fly))
        if self.bus_wings:
            self.run(self.bus_again())
        for i, (who, wish) in enumerate(line):
            kid = self.somebody(who, -80 if i % 2 else 720)
            says, word, dx, dy, front, after = WISHES[wish]
            thing = Actor(wish, kid.x, kid.y, shadow=False)
            kid.attach(thing, dx, dy, behind=not front)
            self.run(self.marches(kid, 760 if i % 2 else -120, 150 + 20 * i, 14 + 5 * i))
            yield 1.7

    def bus_again(self):
        """The bus is still up there, and it honks."""
        yield 5
        bus = self.bus
        bus.scale, bus.x, bus.y, bus.z = 0.75, 780, 213, 110
        self.after(1.6, self.sound, "bus_horn")
        while bus.x > -150:
            bus.x -= 2.1
            bus.z = 118 + 16 * math.sin(bus.x / 60)
            bus.angle = 5 * math.cos(bus.x / 60)
            yield

    def marches(self, kid, x, speed, high):
        yield from self.hops_to(kid, x, speed, high)
        self.goes(kid)

    def goes(self, kid):
        if kid in self.kids:
            self.kids.remove(kid)
        kid.remove()

    def loops(self, kid):
        """She flies across the whole window, up and down."""
        gone = 0
        while kid.x > -140:
            gone += 1 / 60
            kid.x -= 1.5
            kid.z = 60 + 46 * math.sin(gone * 1.6)
            kid.angle = -10 * math.cos(gone * 1.6)
            yield
        self.goes(kid)

    def the_last_one(self):
        """The smallest one is still there, and she draws something for him. The card with the stars fits right between the two."""
        tiny = self.somebody("tiny", 740)
        self.darkness = 0.3
        yield from self.hops_to(tiny, 205, 210, 8)
        self.tells(tiny, "I want to draw too.", 2.4)
        yield 1.2
        arm, self.finger = self.finger, None
        self.tip.show()
        self.ring.remove()
        if self.pen:
            # he was still drawing, and that would stay on Thor's picture
            self.run(self.pen.runs_down())
            self.pen = self.for_ = None
        self.solid.remove()
        arm.alpha = 1
        arm.glide(arm.x, 760, 0.6)
        self.head.glide(760, 1010, 0.8)
        self.call("Breathe on the glass for her", "Space, or click")
        self.tip.x, self.tip.y = 446, 200
        self.tip.show("space", "Breathe")
        self.breathes = False
        self.press = self.breathe
        yield self.until(lambda: self.breathes or self.mouse_down, 6)
        self.press = lambda key: None
        self.tip.show()
        self.call()
        self.sound("breath")
        fog = Actor("fog", 446, 330, scale=1.2, alpha=0, shadow=False)
        him = Actor("mirror_thor", 446, 250, alpha=0, shadow=False)
        fog.grow(1.6, 0.8)
        # his lamps hang themselves up along the top, so there's room for the two of them
        self.cord.remove()
        for i, lamp in enumerate(self.hung):
            lamp.glide(46 + 548 * (i + 0.5) / len(self.hung), 31 + 14 * (i % 2), 0.9)
        for i in range(40):
            fog.alpha, him.alpha = i / 40 * 0.42, i / 40 * 0.85
            yield
        yield 0.4
        # her finger is very small, and the line is crooked
        pen = Wet(self)
        dots = [(x + 5 * math.sin(i * 1.9), y + 4 * math.cos(i * 1.3)) for i, (x, y) in enumerate(path("crown", 440, 96, 1.25, -7))]
        for i in range(1, len(dots)):
            (ax, ay), (bx, by) = dots[i - 1], dots[i]
            for k in range(3):
                pen.add(ax + (bx - ax) * k / 3, ay + (by - ay) * k / 3)
                yield 0.02
            if i % 5 == 0:
                self.sound("squeak")
        yield 0.25
        crown = yield from self.turns_real(pen, "crown", 440, 96, 1.25, -7)
        self.sound("win")
        self.burst("confetti", (440, 90), 24)
        self.tells(tiny, "Now you're a king too.", 3)
        tiny.hop(16)
        yield 2.6
        self.finish("Winter night", "%d of 10 kids got it from you." % self.done, "One of them drew you a crown.")

    def breathe(self, key):
        self.breathes = True

    # ---- everything that moves by itself

    def moves_on(self, dt):
        for i, flakes in enumerate(self.snow):
            near = i > 1
            flakes.x -= (16 if near else 7) * dt
            if flakes.x < -368:
                flakes.x += 1376
            flakes.y += 0
            flakes.z = (-90 if not near else -20) - (self.time * (34 if near else 15)) % 40
        self.candle.shines = 50 + 5 * math.sin(self.time * 9) + 3 * math.sin(self.time * 23)
        if int(self.time * 1.4) != int((self.time - dt) * 1.4):
            self.run(self.steam())
        for half in self.bus_wings + [half for kid in self.kids for half in kid.halves]:
            half.angle = half.side * (14 - 30 * abs(math.sin(self.time * 7)))
        for kid in self.kids:
            if not kid.here or kid.happy:
                continue
            since = self.time - kid.since
            if kid.walks and since > 2:
                # they walk up and down, stand still for a moment and walk on
                k = (since - 2) % 7
                if self.for_ is not kid:
                    side = math.sin(k / 7 * 2 * math.pi)
                    goes = kid.home + kid.walks * clamp(side * 1.3, -1, 1)
                    kid.angle = clamp((goes - kid.x) * 4, -5, 5)
                    kid.x += clamp(goes - kid.x, -1.2, 1.2)
            elif int(self.time * 0.9 + kid.beat) != int((self.time - dt) * 0.9 + kid.beat) and chance(0.4):
                kid.hop(7)
            if kid.line and self.pen is not kid.line:
                kid.line.goes_with(kid.x - kid.home)
            if kid.hint:
                # bright on the one whose turn it is
                kid.hint.x = kid.under.x = kid.x - kid.home
                kid.hint.alpha = 1 if kid is self.target else 0.45
                kid.under.alpha = 0.8 if kid is self.target else 0.25
            if kid.fog:
                kid.fog.x = kid.x + kid.fog.off
                # the fog goes away while they wait, and that's how you see how much time is left
                kid.fog.alpha = min(since * 1.6, 0.5, 0.16 + 0.42 * (1 - since / kid.patience))

    def steam(self):
        puff = Actor("puff", 92, 344, z=112, alpha=0.3, scale=0.5, shadow=False)
        for i in range(50):
            puff.z += 0.6
            puff.x += math.sin(i / 7) * 0.3
            puff.alpha = 0.3 * (1 - i / 50)
            yield 0.03
        puff.remove()
