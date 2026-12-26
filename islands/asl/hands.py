"""The two big hands. Whatever Thor signs, they sign it too, and then it's real."""
from minigame import Actor, Game, Key, clamp


def both(picture, x, up=0):
    """The left hand does the same as the right one, the other way round. We see them from the front, so the right one is on our left."""
    return (picture, x, up, False), (picture, -x, up, True)


# every sign is a few ways to hold both hands, and the order they come in when somebody signs it.
# a hand is its picture, how far to the side, how high, and if it's turned over. the first of the two is in front.
# where each one comes from: handspeak.com/word/<number>/ and lifeprint.com/asl101/pages-signs/<first letter>/<word>.htm
SIGNS = {
    # 609: two B hands, palms out, edges together. the right one swings open and shut, round its little finger
    "door": ((both("hand_door", -24), (("hand_door_open", -54, 3, False), ("hand_door", 24, 0, True))), (0, 1, 0, 1, 0)),
    # 208: two half bent hands, the little fingers together. they go forward over two waves
    "boat": (tuple((("hand_boat", x, up, False), ("hand_boat_far", x, up + 8, False)) for x, up in ((0, 0), (12, 13), (24, 0), (36, 13), (48, 0))), (0, 1, 2, 3, 4, 4)),
    # 1889: a flat hand, palm down, claps twice on the other palm
    "school": (tuple((("hand_school", -9, up, False), ("hand_school_low", 24, 0, False)) for up in (66, 22)), (0, 1, 0, 1, 0)),
    # 2003: open hands, palms down, sink from head height and the fingers never hold still. they don't go up again, or it's RAIN
    "snow": (tuple((("hand_snow", sway - 41, 72 - 10 * i, False), ("hand_snow", sway + 41, 72 - 10 * i, True)) for i, sway in enumerate((0, 9, 0, -9, 0, 9))), (0, 1, 2, 3, 4, 5)),
    # 292: crossed at the wrists, the thumbs hooked, palms to whoever signs it. the fingers bend twice
    "butterfly": ((both("hand_wing", 15), both("hand_wing_2", 7, 1)), (0, 1, 0, 1, 0)),
    # 210: the palms look up, the little fingers stay together, and it opens twice
    "book": ((both("hand_book", -25), both("hand_book_shut", -8, -1)), (1, 0, 1, 0, 0)),
    # 4213: Deaf people clap with both hands up in the air, and turn them at the wrists
    "applause": ((both("hand_palm", -51, 1), both("hand_back", -67)), (0, 1, 0, 1, 0)),
}


class Hands:
    """sign is what they are right now, and far says which way they're held, so 0.5 is halfway to the second one."""

    def __init__(self, x, y):
        self.x, self.y, self.z = x, y, 0
        self.both = [Actor("hand_palm", x, y, joint="bottom", shadow=False) for hand in range(2)]
        self.lean = self.old = 0
        self.be("applause")

    def be(self, sign):
        self.sign, self.far, self.takes = sign, 0, 0
        self.at = [[hand[1], hand[2]] for hand in SIGNS[sign][0][0]]
        for hand in self.both:
            hand.pop(1.15)

    def say(self, seconds):
        """They sign it, from the beginning to the end."""
        self.since, self.takes = 0, seconds
        self.far = SIGNS[self.sign][1][0]

    def show(self, much):
        for hand in self.both:
            hand.alpha = much

    def step(self, dt):
        ways, order = SIGNS[self.sign]
        self.old += dt
        if self.takes:
            self.since += dt
            i = int(self.since / self.takes * len(order))
            self.far = order[min(i, len(order) - 1)]
            if i >= len(order):
                self.takes = 0
        k = clamp(int(self.far), 0, len(ways) - 2)
        part = self.far - k
        quick = min(1, dt * 22)
        for i, (hand, at) in enumerate(zip(self.both, self.at)):
            a, b = ways[k][i], ways[k + 1][i]
            hand.picture, x, up, hand.flip = a if part < 0.5 else b
            if self.sign == "snow" and int(self.old * 7) % 2:
                hand.picture = "hand_snow_2"
            for n in (0, 1):
                at[n] += (a[n + 1] + (b[n + 1] - a[n + 1]) * part - at[n]) * quick
            # the first hand is the one in front, so people in the boat are between the two
            hand.x, hand.y = self.x + at[0], self.y + 1 - 2 * i
            hand.z, hand.angle = self.z + at[1] + hand.y - self.y, self.lean


class Part:
    """One sign and what it's good for."""
    sign = word = place = how = tip = None
    seconds = 20
    # the keys it needs. each one hangs next to the hands until he has pressed it
    keys = ("space",)
    # where the hands show the sign before it starts, and the spots it goes to when it isn't free to go anywhere
    middle, spots = (320, 214), ()

    def __init__(self, game):
        self.game, self.hands, self.over = game, game.hands, False

    def begin(self):
        pass

    def step(self, dt):
        pass

    def press(self):
        pass

    def count(self):
        """How far he is, as a number with a word. It stands under what there is to do as soon as something counts."""

    def end(self):
        yield 0.6


class Signs(Game):
    """Every year is a few parts, one after the other, and each of them has its own sign."""
    parts = ()
    places = ()

    def start(self):
        # a place is a whole painting on the floor. all of them are there from the beginning, and only one can be seen
        self.shown = {name: Actor(name, 320, -900, z=-1242, layer="floor", shadow=False, alpha=0) for name in self.places}
        self.hands = Hands(320, 214)
        self.hands.be(self.parts[0].sign)
        self.hands.show(0)
        self.thor = Actor("thor", 320, 294, face="south", speed=190)
        self.part = self.pointer = self.was = None
        self.key, self.keys = Key("space", scale=1.6, layer="screen", alpha=0), []
        self.speed, self.on_stage, self.spot, self.again = 0, False, 0, 0
        self.counted, self.pressed = None, False
        self.go_to_place(self.parts[0].place)

    def go_to_place(self, name):
        for place, picture in self.shown.items():
            picture.alpha = 1 if place == name else 0

    def play(self):
        for kind in self.parts:
            yield from self.learn(kind)
            self.part = kind(self)
            self.streak = 0
            self.spot = len(kind.spots) // 2
            self.keys = list(kind.keys)
            # signing BOAT has moved the hands forward, and now he steers them from where they belong
            self.hands.far = 0
            self.part.begin()
            if kind is self.parts[0]:
                # nothing moves and the clock waits until he has pressed something, but not longer than twenty seconds
                yield self.until(lambda: self.pressed, 20)
                self.pressed = True
            self.clock = kind.seconds
            yield self.until(lambda: self.part.over)
            self.clock = None
            self.keys = []
            part, self.part = self.part, None
            yield from part.end()
        self.bye()

    def bye(self):
        self.finish()

    def learn(self, part):
        """The lights go off and on, because nobody here waits for a bell. Then he signs it, and the hands sign it too."""
        for much in (0.5, 0, 0.5, 0):
            self.darkness = much
            yield 0.16
        self.go_to_place(part.place)
        hands = self.hands
        hands.x, hands.y, hands.z, hands.lean = part.middle[0], part.middle[1], 0, 0
        hands.show(1)
        hands.be(part.sign)
        self.sound("whoosh")
        self.call()
        self.banner(part.word, seconds=1.7)
        self.thor.play("sign", 1.5)
        hands.say(1.6)
        yield 1.7
        self.call(part.how, part.tip)
        self.counted = None

    def time_up(self):
        self.clock = None
        if self.part:
            self.part.over = True

    def update(self, dt):
        # space or the button of the mouse, it's the same
        self.down = self.held("space") or self.mouse_down
        if self.part and not self.part.over and (self.pressed or type(self.part) is not self.parts[0]):
            self.part.step(dt)
            now = self.part.count()
            if now != self.counted:
                self.counted = now
                self.call(self.part.how, now or self.part.tip)
        self.hands.step(dt)
        self.key.alpha = 1 if self.keys else 0
        if self.keys:
            self.key.key, self.key.x, self.key.y = self.keys[0], self.hands.x - self.camera + 92, self.hands.y - 34
        # he runs along under them
        near = 320 + (self.hands.x - 320) * 0.4
        if not self.on_stage and abs(near - self.thor.x) > 12 and not self.thor._trip:
            self.thor.go_to(near, 294)

    def steer(self, dt, most, low, high, grip=1400):
        """The hands go to the mouse, or where the arrow keys say. Both ways are as fast. With less grip they slide longer."""
        way = self.arrows[0]
        if way:
            self.pointer = None
        elif self.mouse and self.mouse[:2] != self.was:
            self.pointer = self.mouse[0]
            self.knows("left", "right")
        self.was = self.mouse and self.mouse[:2]
        if self.pointer is not None:
            way = clamp((self.pointer - self.hands.x) / 40, -1, 1)
        self.speed += clamp(way * most - self.speed, -dt * grip, dt * grip)
        x = self.hands.x + self.speed * dt
        self.hands.x = clamp(x, low, high)
        if x != self.hands.x:
            self.speed = 0

    def along(self, dt, spots):
        """The hands go from one spot to the next. One press is one spot, and the mouse picks the one it points at."""
        way = self.arrows[0]
        if not way:
            self.again = 0.3
            if self.mouse and self.mouse[:2] != self.was:
                self.spot = min(range(len(spots)), key=lambda i: abs(spots[i] - self.mouse[0]))
                self.knows("left", "right")
        else:
            self.again -= dt
            if self.again <= 0:
                self.again = 0.12
                self.spot += way
        self.was = self.mouse and self.mouse[:2]
        self.spot = clamp(self.spot, 0, len(spots) - 1)
        self.hands.x += (spots[self.spot] - self.hands.x) * min(1, dt * 20)

    def knows(self, *keys):
        """He has pressed that one, so it doesn't have to hang there any more."""
        if self.keys and self.keys[0] in keys:
            self.keys.pop(0)

    def press(self, key):
        if not self.part or self.part.over:
            return
        if key in ("left", "right"):
            self.knows("left", "right")
            if self.part.spots:
                self.spot = clamp(self.spot + (1 if key == "right" else -1), 0, len(self.part.spots) - 1)
        if key in ("space", "enter"):
            self.do_it()

    def click(self, x, y, thing):
        if self.part and not self.part.over:
            self.do_it()

    def do_it(self):
        self.pressed = True
        self.knows("space")
        if not self.on_stage:
            self.thor.play("sign", 0.4)
        self.part.press()
