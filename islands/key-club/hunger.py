"""Year 3. Hunger himself sits behind the old wall on Halloween, and he's only scary because he's empty."""
import math
import random

from minigame import Actor, Box, Game, KeyPlate, Line, Words, chance, clamp, pick, pictures

from street import CANS, FRIENDS, SEAT, WHEELS, under_the_line

RUN, STAND, STEP, LEAP, ARMS, HURL, BACK, HIDE, WIN = 0, 9, 10, 11, 16, 19, 20, 27, 28      # where his moves begin in the picture
pictures("hunger_thor.png", 96, 84, ["night_thor_%d" % i for i in range(39)], whole=True)
pictures("hunger_faces.png", 88, 96, "face_hungry face_tired face_no face_open face_chew face_sleep", whole=True)
pictures("hunger_heads.png", 88, 96, "head_hungry head_tired head_no head_open head_chew head_sleep", whole=True)
pictures("hunger_big.png", 200, 230, "big_no big_open", whole=True)
pictures("hunger_body.png", 256, 256, "hunger_body", whole=True)
pictures("hunger_gold.png", 256, 256, "hunger_gold", whole=True)
pictures("hunger_arm.png", 112, 360, "hunger_arm", whole=True)
pictures("hunger_slope.png", 332, 294, "hunger_slope", whole=True)
pictures("square_front.png", 688, 384, "square_front", whole=True)
pictures("square_front_dawn.png", 688, 384, "square_front_dawn", whole=True)
pictures("square_windows.png", 28, 48, ["window_%d" % i for i in range(11)], whole=True)
pictures("hunger_rain.png", 688, 300, "hunger_rain", whole=True)
pictures("hunger_rings.png", 33, 16, ["ring_%d" % i for i in range(10)], whole=True)
pictures("hunger_shadow.png", 112, 30, "hunger_shadow", whole=True)
pictures("hunger_shine.png", 150, 130, "hunger_shine", whole=True)
pictures("hunger_warm.png", 220, 220, "hunger_warm", whole=True)
pictures("hunger_pool.png", 340, 90, "hunger_pool", whole=True)
pictures("hunger_beam.png", 176, 88, "hunger_beam", whole=True)

LINE = 284                                          # where he runs
LEFT, RIGHT = 44, 604
HOME = 492                                          # where Hunger sits
FOOT = 246                                          # and how far down he goes behind the wall
FACES = ((-2, 78), (42, 126), (-36, 158))             # where his faces are: how far beside his middle, and how far down
MOST = 8                                            # so many cans go on his head
CLIMB = 0.8                                         # in so many seconds the dots go from the lowest mouth to the highest
LAMPS = (204, 334, 604)
SIDE, UP = 252 / 300.67, 164 / 300.67               # which way his arm goes when it's a hill, and how long one piece of it is
PIECE = 300.67
CANDLES = ((48, 270), (158, 288), (236, 272), (432, 270), (568, 274), (632, 304))      # the pumpkins with a candle in them
WINDOWS = ((12, 146), (-16, 142), (91, 164), (130, 162), (187, 164), (214, 166), (108, 92), (611, 92), (603, 168), (626, 162), (254, 190))
TRUCKS = ("pickup", "hunger_truck_blue", "hunger_truck_gold", "hunger_truck_green")
BAG = "hunger_bag"                                  # everybody's food in one bag
FULL = 62                                           # with so many cans in him he shines all over


def flat(picture, x, y, order, **more):
    """Something that lies on the painting. y is where its lower edge is, and whoever has the bigger order is in front."""
    return Actor(picture, x, order, z=order - y, layer="floor", shadow=False, **more)


def truck(i, x, y):
    """The truck from street.py in another color."""
    it = Actor(None, x, y, shadow=False)
    it.attach(Actor(TRUCKS[i]), 96, 0)
    it.wheels = [Actor("wheel", joint="middle") for far in WHEELS]
    for wheel, far in zip(it.wheels, WHEELS):
        it.attach(wheel, far, -16)
    it.inside = Box(x + SEAT, y - 2, 40, 36, "#1d1a24", z=60, shadow=False)
    return it




class Face(Actor):
    """One of his three faces. At first one only sees what's light in it, and the more he has eaten the more one sees of the rest."""

    def __init__(self, game, i, x):
        self.game, self.i = game, i
        self.home, self.deep = x + FACES[i][0], FACES[i][1]
        self.glow = flat("hunger_shine", self.home, self.deep + 65, 253, alpha=0)
        self.fur = flat("head_tired", self.home, self.deep + 50, 253 + i * .2, alpha=0)
        Actor.__init__(self, "face_tired", self.home, 253.1 + i * .2, layer="floor", shadow=False, alpha=0)
        self.mood, self.open, self.coming, self.got = "tired", False, 0, 0
        self.shivers = self.asleep = False
        self.seen = 0                               # how much of it one can see
        self.off_x = self.off_y = 0
        self.step(0)

    @property
    def mouth(self):
        """How high over the street its mouth is."""
        return LINE - self.deep - self.off_y - 21

    def step(self, dt):
        game = self.game
        far = clamp((game.thor.x - self.home) / 40, -5, 4)
        self.off_x += (far - self.off_x) * min(1, dt * 4)
        self.off_y += (math.sin(game.time * 1.7 + self.i) * 2 - self.off_y) * min(1, dt * 4)
        shake = random.uniform(-2, 2) if self.shivers else math.sin(game.time * 22) * 4 if self.mood == "no" and game.time % 2 < .8 else 0
        self.x = self.fur.x = self.home + self.off_x + shake
        low = self.deep + self.off_y + 50
        self.z, self.fur.z = self.y - low, self.fur.y - low
        self.picture, self.fur.picture = "face_" + self.mood, "head_" + self.mood
        self.alpha = self.seen
        self.fur.alpha = self.seen * clamp((game.eaten - 6) / 34, .0, 1)
        self.fur.scale = self.scale
        self.glow.x, self.glow.z = self.x, 253 - self.deep - self.off_y - 65
        self.glow.alpha = self.seen * (1 if self.open else .75 if self.shivers else .15 if self.asleep else .3)

    def goes_away(self):
        for thing in (self.glow, self.fur, self):
            thing.remove()


class Hunger(Game):
    title = "We Scare Hunger"
    how = "Catch the food people throw, and throw it into his mouth when it's open."
    controls = [("arrows", "run and jump"), ("space", "hold, let go to throw"), ("mouse", "run there, click a mouth to throw")]
    arrows_by = "mouse"
    scene = "square"
    clock = None
    goals = (24, 52, 72)
    moves = ()
    sounds_like = "summit"
    school = "Key Club meets {days} from {time} in {where}."
    bounds = (0, 250, 640, 298)

    # ---- the place

    def start(self):
        self.showing = False
        self.whose = 0
        self.stage = "wakes"
        self.eaten, self.score = 0, 0
        self.stack, self.cans, self.hands = [], [], []
        self.gust = self.wind = 0
        self.aiming = None
        self.throws = 0
        self.hurls = 0
        self.busy = None                            # what keeps him from running
        self.up = self.fall = 0
        self.fast = 0
        self.ran = 0
        self.inside = 4                             # how many cans are in the bag up there
        self.by_mouse, self.old_mouse = False, None
        self.told = None
        self.told_at = -9
        self.feeding = self.slapping = self.giving = self.sucks = False
        self.dark_to = 0
        self.word = None
        self.town = 0
        self.deck = pick([name for name in FRIENDS if name != "boy-knit-hat"], 7)      # the ghost has a job of its own
        self.thor = Actor("night_thor_%d" % STAND, 236, LINE)
        self.build()
        self.rain = [Actor("hunger_rain", 320, 300, layer="air", shadow=False, alpha=.5), Actor("hunger_rain", 320, 0, layer="air", shadow=False, alpha=.5)]
        self.sign_board = Actor("street_sign", 88, 20, z=60, layer="screen", shadow=False)
        self.homes = [flat("window_%d" % i, x, y, 344) for i, (x, y) in enumerate(WINDOWS)]
        self.tip = KeyPlate("right", "", self.thor, 90, 34)
        self.tip.show()
        self.letting = KeyPlate("space", "Let go", None, HOME, 236)
        self.letting.show()
        self.slapped = 0
        self.fine = 0                               # how many throws in a row were right, and then he knows the keys
        self.still = 0                              # how long he hasn't moved
        self.handing = False                        # a hand is coming, and no mouth opens until it's gone
        self.plate = Words("", 88, -48, size=2, color="#fff1cf", layer="screen")
        self.hangs(-52)
        self.update(0)

    def build(self):
        """The old square, and Hunger behind its wall."""
        self.back = flat("square", 320, 342, 1)
        self.bolt = flat("square_flash", 320, 342, 2, alpha=0)
        self.body = flat("hunger_body", HOME, FOOT, 251)
        self.gold = flat("hunger_gold", HOME, FOOT, 252, alpha=0)
        self.warm = flat("hunger_warm", HOME, FOOT + 20, 252.5, alpha=0)
        self.faces = [Face(self, i, HOME) for i in range(3)]
        self.front = flat("square_front", 320, 342, 342)
        self.moon = flat("hunger_shine", 511, 100, 2.5, scale=1.1)
        self.cat = flat("cat", 283, 206, 345)
        self.rings = [flat("ring_9", 0, 0, 343.2) for i in range(5)]
        for i, ring in enumerate(self.rings):
            ring.age = i * .23
        self.lamps = []
        for x in LAMPS:
            lamp = Actor("lamp", x, 262, shadow=False)
            lamp.pool = flat("hunger_pool", x, 316, 343)
            lamp.glow = Actor("hunger_warm", x, 263, z=0, shadow=False, alpha=.8, shines=130)
            lamp.glow.z = 263 - (262 - 108) - 110
            self.lamps.append(lamp)
        self.truck = None
        self.crew, self.helpers = [], []
        self.candles = [flat("hunger_warm", x, y + 40, 343.5, scale=.42, shines=54) for x, y in CANDLES]

    @property
    def cans_so_far(self):
        return "%d can%s" % (self.eaten, "" if self.eaten == 1 else "s")

    def float(self, text, at, tone="plain"):
        """Small words stop below the line on top."""
        Game.float(self, text, under_the_line(at), tone)

    def tell(self):
        """What to do right now, and how many cans are in him."""
        ready = [f for f in self.faces if f.open or f.shivers]
        if self.stage == "wakes":
            now = "Run and catch the can" if not self.stack else "Hold Space, and let go at his mouth"
        elif self.stage == "eats" and self.over_him:
            now = "Run, his hand is coming down"
        elif self.sucks:
            now = "Run left, he's breathing in"
        else:
            now = {
                "bag": "The last mouth says no", "climbs": "Jump over the pumpkins", "flies": "Steer into the cans, he still says no",
                "bites": "Now press Space and drop the bag", "full": "He's full", "home": "He's full", "morning": "Not one can is open"}.get(
                    self.stage, "Pick up cans" if not self.stack or not ready else "Throw them into the open mouth")
        if self.by_mouse and self.stack and self.stage in ("wakes", "eats") and not self.sucks and ready and not self.over_him:
            now = "Click on a mouth that's open"
        elif self.by_mouse and self.stage == "bites":
            now = "Now click and drop the bag"
        before = self.told[0] if self.told else now
        if now != before:
            # he can read it before it changes again, only what's in a hurry doesn't wait
            if self.stage in ("wakes", "eats") and self.time - self.told_at < 1.2 and now in ("Pick up cans", "Run and catch the can"):
                now = before
            else:
                self.told_at = self.time
        now = now, "%d cans in your bag" % self.inside if self.stage in ("flies", "bites") and not self.lets_go else "He ate %s" % self.cans_so_far
        if now != self.told:
            self.told = now
            self.call(*now)

    @property
    def over_him(self):
        """The hand that would hit him right now."""
        for hand in self.hands:
            if hand.falls and abs(hand.x - self.thor.x) < 66:
                return hand
        return None

    def hints(self, dt):
        """The key he needs next hangs beside him. Once he can throw it's only there when he's in danger or stuck."""
        him, key, word, now = self.thor, None, "", True
        self.still = 0 if abs(self.fast) > 30 or self.up > 0 or self.aiming is not None else self.still + dt
        knows = self.fine >= 4 and self.still < 3
        let = False
        if self.stage in ("wakes", "eats") and self.busy is None:
            hand = self.over_him
            if hand:
                # away from it, and not into the end of the street
                key = "left" if him.x < hand.x and him.x > 130 or him.x > 500 else "right"
                word = "Run"
            elif self.sucks and him.x > 330:
                key, word = "left", "Run"
            elif self.aiming is not None:
                let = True
                there = self.aims_at[0] is not None
                self.letting.show("space", "Let go" if there else "Keep holding", now=there)
            elif self.stack and not self.by_mouse and any(f.open for f in self.faces):
                if not knows:
                    key, word = "space", "Hold"
            elif not self.stack and (self.stage == "wakes" or self.still > 3):
                near = [c for c in self.cans if c.state in ("falls", "lies")]
                if near:
                    can = min(near, key=lambda c: abs(c.goal - him.x))
                    if abs(can.goal - him.x) > 20:
                        key, word = "right" if can.goal > him.x else "left", "Catch"
        elif self.stage == "climbs":
            for it in self.rolls_:
                far = it.far - self.far_up
                if it.what != "can" and not it.hit and 24 < far:
                    key, word, now = "up", "Jump", far < (it.fast_ + 135) * .75
                    break
        elif self.stage == "flies":
            # the can that's been up the longest, until it has fallen past him
            near = [c for c in self.flying if c.speed_ > 0 or c.y - c.z < self.fly_y + 50]
            if near and abs(near[0].x - self.fly_x) > 26:
                key, word = "right" if near[0].x > self.fly_x else "left", "Steer"
        elif self.stage == "bites" and not self.lets_go and not self.lost:
            key, word = "space", "Drop it"
        if not let:
            self.letting.show()
        side = -1 if self.stage in ("climbs", "bites") or key == "left" else 1
        self.tip.aside = side * (48 + 9 * len(word)), 34 if self.stage in ("wakes", "eats") else 44
        self.tip.show(key, word, now)
        self.letting.x = HOME if him.x < 380 else 300

    # ---- what happens when

    def play(self):
        yield .25                                   # the demo says so in its first moment
        if self.showing:
            return
        self.run(self.leaves_blow())
        yield from self.wakes_up()
        self.feeding = self.slapping = self.giving = True
        self.run(self.mouths())
        self.run(self.food())
        yield from self.drives_in("Brookside")
        self.after(5, self.slaps)
        yield 20
        yield from self.drives_in("Falling Water")
        self.falls_asleep(2)
        for i in range(2):
            yield 3
            yield from self.breathes_in()
        yield 3.5
        yield from self.drives_in("Tehaleh")
        yield from self.eats_the_lamps()
        self.run(self.slaps())
        self.run(self.brings_light())
        yield 21
        self.falls_asleep(1)
        yield 1
        yield from self.ends()

    def wakes_up(self):
        """Two pale eyes open over the wall, then two more, then two more."""
        self.throw_can(330, 1.1)
        self.run(self.lights_out())
        for i in (0, 1, 2):
            self.run(self.opens_eyes(self.faces[i]))
            yield .55
        self.speaks("Hungry.")
        face = self.faces[2]
        face.mood, face.open = "open", True
        yield self.until(lambda: self.eaten and not face.coming, 20)
        self.stage = "eats"
        face.open, face.mood = False, "chew"
        self.speaks("More.")
        yield .8
        face.mood = "tired"

    def lights_out(self):
        for i in (7, 2, 5, 0, 8, 6, 3, 10, 1, 9, 4):
            self.homes[i].alpha = 0
            yield .16
        for one in self.homes:
            one.remove()

    def opens_eyes(self, face):
        self.sound("teeth_open")
        for i in range(12):
            face.seen = (i + 1) / 12
            yield

    def speaks(self, text):
        """He only knows three words."""
        if self.word and not self.word.gone:
            self.word.remove()
        word = self.word = Words(text, self.body.x - 142, 118, size=3, color="#d8f4c8", layer="screen")
        word.pop(1.3)
        self.sound("growl")
        self.shake(2, .4)
        self.after(1.5, self.falls_silent, word)

    def falls_silent(self, word):
        if not word.gone:
            word.remove()

    def ends(self):
        """The last mouth says no, so he gets the biggest bag of the night, and it comes flying."""
        self.feeding = self.slapping = self.giving = False
        yield from self.gets_the_bag()
        yield from self.climbs()
        yield from self.flight()
        yield from self.dawn()
        self.finish("He's full!", "You fed him %s." % self.cans_so_far, "Not one of them is open, so the food bank gets them all.")

    def gets_the_bag(self):
        """Everybody's food goes into one bag, and then he picks up Thor to see what's in it."""
        him, top = self.thor, self.faces[0]
        top.mood, top.open, top.shivers = "no", False, False
        yield from self.drives_in("Sky Island")
        self.stage = "bag"
        self.bag = Actor(BAG, self.truck.x + 52, 270, z=44, shadow=False)
        self.busy, self.aiming = "bag", None
        for can in self.cans + self.stack:
            if not can.gone and can.state != "flies":
                can.state = "bag"
                can.stop()
                can.shadow = False
                self.run(self.into_bag(can))
                yield .05
        self.cans, self.stack = [], []
        yield .5
        yield self.bag.toss(him.x, LINE + 1, .5, 70, 72)
        self.sound("metal")
        hand = flat("hunger_shadow", him.x, LINE + 14, 344)
        yield .5
        arm = Actor("hunger_arm", him.x, LINE + 6, z=330, shadow=False)
        for z in (260, 200, 140, 90, 52):
            arm.z = z
            yield
        self.sound("pop")
        self.shake(5, .3)
        him.picture = "night_thor_%d" % ARMS
        self.bag.z = 0
        yield .3
        hand.remove()
        # up they go, and the whole town falls away under them
        self.sky = [flat("hunger_sky", 320, 342, .5)]
        self.big = flat("big_no", 560, 326, 3, scale=1)
        self.big.shine = flat("hunger_shine", 560, 340, 2, scale=2.4, shines=170)
        self.big_x, self.big_y, self.says, self.peeks = 560, 260, "no", 0
        ground = [self.back, self.moon, self.cat, self.bolt] + self.rings + [ self.body, self.gold, self.warm, self.front, self.truck, self.truck.inside] + self.candles + self.crew + self.helpers
        for face in self.faces:
            ground += [face, face.fur, face.glow]
        self.sound("whoosh")
        fast, down = 0, 0
        while down < 420:
            fast += .32
            down += fast
            self.big_y += (0 - self.big_y) * (.0 if down < 150 else .06)
            self.big_looks(0)
            for thing in ground:
                thing.z -= fast
            him.x += (210 - him.x) * .05
            him.z += (70 - him.z) * .05
            self.bag.x, self.bag.z = him.x - 4, him.z - 28 if down < 330 else self.bag.z + (him.z + 58 - self.bag.z) * .3
            arm.x, arm.z = him.x, him.z + 54 + max(0, down - 330) * 4
            yield
        for thing in ground:
            thing.remove()
        arm.remove()
        self.truck, self.crew, self.helpers = None, [], []

    def into_bag(self, can):
        yield can.toss(self.bag.x, 271, .5, 60, 60)
        can.remove()
        self.inside += 1
        self.bag.pop(1.2)
        self.sound("pick")

    # ---- up his arm

    def climbs(self):
        """His arm is a hill. Pumpkins roll down it, and so do cans."""
        self.stage, self.busy = "climbs", None
        him = self.thor
        self.hill = [flat("hunger_slope", 0, 0, 5) for i in range(5)]
        self.far_up, self.up, self.fall, self.trips = 0, 0, 0, 0
        self.rolls_ = []
        begun, soon = self.time, .5
        plan = [("can", .3), ("pumpkin", 1.3), ("can", 1.7), ("can", 2.3), ("pumpkin", 3), ("can", 3.35), ("pumpkin", 4.2), ("pumpkin", 4.75), ("can", 5.1), ("can", 5.6), ("pumpkin", 6.2), ("can", 6.6)]
        while self.time - begun < 9:
            while plan and self.time - begun > plan[0][1]:
                self.rolls_down(plan.pop(0)[0])
            yield
        for thing in self.rolls_:
            thing.remove()
        self.rolls_ = []

    def rolls_down(self, what):
        thing = Actor(what if what == "can" else "hunger_pumpkin", 700, LINE - 1, shadow=False, joint="middle" if what != "can" else None)
        if what == "can":
            thing.tint = random.choice(CANS)
        else:
            thing.shines = 60
        thing.what, thing.far, thing.fast_, thing.hit = what, self.far_up + 440, 90 if what == "can" else random.uniform(150, 180), False
        self.rolls_.append(thing)

    def hill_moves(self, dt):
        """Where everything on his arm is. far is how many pixels up the arm."""
        him = self.thor
        speed = 135 + 60 * max(0, self.arrows[0]) - 50 * max(0, -self.arrows[0])
        if self.trips > 0:
            self.trips = max(0, self.trips - dt)
            speed = 20
        self.far_up += speed * dt
        self.falls_down(dt)
        x0, y0 = 210, 214
        for i, piece in enumerate(self.hill):
            along = (i - 1) * PIECE - self.far_up % PIECE
            piece.x, piece.z = x0 + along * SIDE + 166, 5 - (y0 - along * UP + 122)
        for thing in list(self.rolls_):
            thing.far -= thing.fast_ * dt
            along = thing.far - self.far_up
            thing.x = x0 + along * SIDE
            hop = abs(math.sin(thing.far / 26)) * 34 if thing.what == "can" else 0
            thing.z = LINE - 1 - (y0 - along * UP) + hop + (4 if thing.what == "can" else 0)
            thing.angle -= dt * 400
            if abs(along) < 24 and not thing.hit:
                if thing.what == "can" and abs(hop - self.up) < 60:
                    thing.hit = True
                    self.inside += 1
                    self.bag.pop(1.15)
                    self.sound("right")
                    self.float("+1", him, "good")
                elif thing.what != "can" and self.up < 24 and self.trips <= 0:
                    thing.hit = True
                    self.trips = .7
                    self.inside = max(4, self.inside - 2)
                    self.wrong_()
                    self.shake(4, .2)
                    self.burst("stars", him, 5)
            if thing.hit and thing.what == "can" or along < -330:
                self.rolls_.remove(thing)
                thing.remove()
        him.x, him.z = x0, LINE - y0 + self.up
        him.flip = False
        him.angle = -14 if not self.trips else random.uniform(-26, -8)
        cell = BACK + 1 if self.trips > .2 else LEAP + (1 if self.fall > 60 else 2 if self.fall > -120 else 3) if self.up > 0 else RUN + int(self.far_up / 13) % 9
        him.picture = "night_thor_%d" % cell
        self.bag.x, self.bag.y = him.x - 12, LINE - 1
        self.bag.z = him.z + 50 + math.sin(self.time * 9) * 2
        self.bag.angle = -10 + math.sin(self.time * 7) * 5
        for sky in self.sky:
            sky.z = .5 - 342 - min(240, self.far_up * .16)
        self.big_y += (math.sin(self.time * 1.6) * 6 - self.big_y) * min(1, dt * 3)
        self.big_looks(math.sin(self.time * 7) * 10 if self.time % 3 < 1 else 0)

    def big_looks(self, shake):
        """His head up close. It goes along with Thor a little, and it shakes for a no."""
        self.big.x, self.big.z = self.big_x + shake, self.big.y - 326 - self.big_y
        self.big.picture = "big_" + self.says
        self.big.shine.x, self.big.shine.z = self.big.x, self.big.shine.y - 340 - self.big_y

    def falls_down(self, dt):
        if self.fall or self.up > 0:
            self.up += self.fall * dt
            self.fall -= 920 * dt
            if self.up <= 0:
                self.up = self.fall = 0

    # ---- the airplane

    def flight(self):
        """He opens the second bag and glides in front of a very big face. It says no at first."""
        him = self.thor
        self.sail = Actor("hunger_chute", him.x, LINE - 2, z=him.z + 90, shadow=False, scale=.3)
        self.sail.grow(1, .3)
        self.sound("sail")
        self.fly_x, self.fly_y, self.go_x, self.go_y = him.x, 150, 60, -120
        self.lets_go, self.lost = False, 0
        self.dark_to = .12
        self.stage = "flies"
        self.ropes = [Line([], "#cfd6e6", 1), Line([], "#cfd6e6", 1), Line([], "#cfd6e6", 1)]
        self.flying = []
        self.after(.5, him.say, "Here comes the airplane!", 2.4, None, 1, True)
        begun, plan = self.time, [.8, 1.3, 2, 2.4, 3.1, 3.7]
        while self.time - begun < 10.5 and self.lets_go is not True:
            t = self.time - begun
            self.big_x += ((505 if t < 9.5 else self.fly_x + 40) - self.big_x) * .045
            says = "open" if 3.3 < t < 3.7 or 4.6 < t < 5 or t > 5.8 else "no"
            if says != self.says:
                self.says = says
                self.big.pop(1.05)
                self.sound("teeth_open" if says == "open" else "teeth_shut")
            if t > 5.8:
                self.stage = "bites"
            while plan and t > plan[0]:
                plan.pop(0)
                self.can_flies_up()
            yield
        if self.lets_go is not True:
            self.inside = max(3, self.inside // 2)
        yield from self.gulps()

    def can_flies_up(self):
        can = Actor("can", random.uniform(70, 340), LINE + 2, z=-40, tint=random.choice(CANS), shadow=False)
        can.speed_ = random.uniform(330, 410)
        self.flying.append(can)

    def air_moves(self, dt):
        him = self.thor
        way, tall = self.arrows
        here = self.mouse[:2] if self.mouse else None
        if way or tall:
            self.by_mouse = False
        elif here and self.old_mouse and here != self.old_mouse:
            self.by_mouse = True
        self.old_mouse = here
        if self.by_mouse and here:
            way, tall = clamp((here[0] - self.fly_x) / 30, -1, 1), clamp((here[1] - self.fly_y) / 30, -1, 1)
        self.go_x += (way * 210 - self.go_x) * min(1, dt * 5)
        self.go_y += (tall * 190 + 14 - self.go_y) * min(1, dt * 5)
        self.fly_x = clamp(self.fly_x + self.go_x * dt, 60, 390)
        self.fly_y = clamp(self.fly_y + self.go_y * dt, 96, 200)
        sway = math.sin(self.time * 2.6) * 5
        him.x, him.z, him.angle, him.flip = self.fly_x, LINE - self.fly_y - 20, self.go_x * .07 + sway, False
        him.picture = "night_thor_%d" % (ARMS + int(self.time * 4) % 3)
        self.sail.x, self.sail.z = self.fly_x - self.go_x * .03, LINE - 2 - self.fly_y + 58
        self.sail.angle = sway
        self.lost = max(0, self.lost - dt)
        if self.lets_go is False:
            swing = 60 * math.sin(math.pi * self.lost / .7) if self.lost else 0
            self.bag.x = self.fly_x - self.go_x * .12 - sway * 1.5 + swing * 2
            self.bag.y, self.bag.z, self.bag.angle = LINE + 1, LINE + 1 - self.fly_y - 94 + swing * .5, -self.go_x * .06
        if self.ropes:
            up = self.fly_y - 82
            self.ropes[0].points = [(self.sail.x - 46, up), (self.fly_x - 7, self.fly_y - 58)]
            self.ropes[1].points = [(self.sail.x + 46, up), (self.fly_x + 7, self.fly_y - 58)]
            self.ropes[2].points = [(self.fly_x, self.fly_y + 14), (self.bag.x, LINE + 1 - self.bag.z - 66)] if self.lets_go is False else []
        for can in list(self.flying):
            can.speed_ -= 330 * dt
            can.z += can.speed_ * dt
            can.angle += 300 * dt
            y = can.y - can.z
            if abs(can.x - self.fly_x) < 34 and -50 < self.fly_y - y < 70 or can.speed_ < 0 and y > 330:
                if y < 320:
                    self.inside += 1
                    self.bag.pop(1.15)
                    self.sound("right")
                    self.float("+1", him, "good")
                self.flying.remove(can)
                can.remove()
        # his head follows, and it shakes for a no
        self.big_y += ((self.fly_y - 150) * .1 - self.big_y) * min(1, dt * 3)
        self.big_looks(math.sin(self.time * 7) * 12 if self.says == "no" and self.stage != "full" else 0)
        for i, sky in enumerate(self.sky):
            sky.x = 320 - (self.fly_x - 200) * .05
        for piece in self.hill:
            piece.x -= 170 * dt
            piece.z -= 330 * dt

    def drops_bag(self):
        """Space up here lets go of the bag. When his mouth is shut it comes back on its rope."""
        if self.lost or self.lets_go:
            return
        self.sound("whoosh")
        if self.stage != "bites":
            self.lost = .7
            self.after(.35, self.sound, "metal")
            if self.inside > 3:                     # and one falls out of the bag
                self.inside -= 1
                self.float("-1", self.bag, "bad")
            return
        self.lets_go = True

    def gulps(self):
        """The whole bag at once."""
        him, bag = self.thor, self.bag
        self.lets_go = True
        mouth = self.big_x, LINE + 1, LINE + 1 - (self.big_y + 268)
        yield bag.toss(mouth[0], mouth[1], .45, 40, mouth[2])
        bag.remove()
        self.stage = "full"
        self.says = "no"
        self.freeze(.1)
        self.shake(9, .5)
        self.sound("splash_big")
        self.burst("sparks", (self.big_x, 200), 14)
        for i in range(self.inside):
            self.eaten += 1
            self.score = self.eaten
            if i % 2 == 0:
                self.sound("right")
            yield .05
        yield .3

    # ---- in the morning

    def dawn(self):
        """He's full, so he gets small, and then one can see who that was."""
        him = self.thor
        flash = Box(320, 320, 720, 360, "#ffe9a8", layer="screen", alpha=0)
        for i in range(10):
            flash.alpha = (i + 1) / 10
            yield
        for thing in self.sky + self.hill + self.ropes + self.flying + [self.big, self.big.shine] + self.rain:
            thing.remove()
        self.sky, self.hill, self.ropes, self.flying, self.rain = [], [], [], [], []
        self.dark_to = self.darkness = 0
        self.build()
        for lamp in self.lamps:
            lamp.glow.remove()
            lamp.pool.remove()
            lamp.remove()
        self.lamps = []
        for face in self.faces:
            face.asleep, face.mood, face.seen = True, "sleep", 1
            face.step(0)
        self.gold.alpha = self.warm.alpha = 1
        day = flat("square_dawn", 320, 342, 2, alpha=0), flat("square_front_dawn", 320, 342, 342.5, alpha=0)
        self.stage = "home"
        self.fly_x, self.fly_y = 190, 30
        him.angle = 0
        for i in range(24):
            flash.alpha = 1 - (i + 1) / 24
            self.lands(i / 90)
            yield
        flash.remove()
        self.speaks("Full.")
        for i in range(24, 91):
            self.lands(i / 90)
            yield
        self.sail.remove()
        him.picture, him.z = "night_thor_%d" % STAND, 0
        him.shadow = True
        # smaller and smaller, and the sun comes up
        for i in range(100):
            k = (i + 1) / 100
            k = k * k * (3 - 2 * k)
            small = 1 - .61 * k
            up = 36 * k
            for thing, order in ((self.body, 251), (self.gold, 252)):
                thing.scale, thing.z = small, order - FOOT + up
            self.warm.scale, self.warm.alpha = small, 1 - .5 * k
            for face in self.faces:
                face.scale, face.alpha, face.glow.alpha = small, 1 - k * .7, .2 * (1 - k)
                face.fur.scale, face.fur.alpha = small, 1 - k * .4
                face.x = face.fur.x = HOME + FACES[face.i][0] * (1 - k) * small
                high = up + (FOOT - face.deep - 50) * small - FOOT
                face.z, face.fur.z = face.y + high, face.fur.y + high
            for picture in day:
                picture.alpha = k
            if i % 9 == 0:
                self.burst("smoke", (HOME + random.uniform(-70, 70) * small, 150 + 50 * k), 3)
            yield
        for thing in (self.body, self.gold, self.warm):
            thing.remove()
        for face in self.faces:
            face.goes_away()
        self.burst("smoke", (HOME, 180), 14)
        self.sound("pop")
        lamp = Actor("lamp", HOME + 38, 263, z=44, shadow=False)
        coat = Actor("coat", HOME, 264, z=46, shadow=False)
        yield .7
        coat.say("Burp.", 1.3, big=True)
        coat.hop(10, .25)
        self.sound("burp")
        yield 1.1
        self.truck = truck(3, -260, 268)
        self.sound("motor")
        for i in range(48):
            k = 1 - (1 - (i + 1) / 48) ** 2
            self.park(self.truck, [], -260 + 712 * k)
            yield
        coat.picture = "coat_empty"
        self.sound("cloth")
        coat.toss(HOME + 120, 264, 1.2, 60, 400)
        yield from self.pours_out()

    def lands(self, k):
        him = self.thor
        him.x, him.z = 190 + math.sin(k * 7) * 12, 230 * (1 - k) ** 1.4
        self.sail.x, self.sail.z = him.x, him.z + 78

    def pours_out(self):
        """Every can he has eaten is still shut, and all of them go into the truck."""
        him = self.thor
        hill = []
        for row, n in enumerate((6, 5, 4, 3)):
            for i in range(n):
                can = Actor("can", HOME, 269 + row * .1, z=70, tint=CANS[(row + i) % 4], shadow=False)
                can.toss(HOME + (i - (n - 1) / 2) * 15 + 2, 269 + row * .1, .5, 50, 40 + row * 17)
                hill.append(can)
                if i % 2 == 0:
                    self.sound("metal" if i % 4 == 0 else "tap")
                yield .06
        them = []
        for x, up in ((-30, 74), (32, 74), (2, 108)):
            one = Actor("raccoon", HOME, 271, z=90, shadow=False, flip=x > 0)
            one.toss(HOME + x, 271, .6, 60, up)
            them.append(one)
            yield .2
        yield .5
        them[2].say(None, 1.5, "can")
        for i in range(3):
            them[2].wiggle()
            self.sound("tap")
            yield .3
        self.stage = "morning"
        some = [Actor(name, -40 - 34 * i, 278 + i % 2 * 8) for i, name in enumerate(self.deck[:5])]
        for one, x in zip(some, (60, 122, 250, 314, 376)):
            one.play("trick", .6, again=True)
            one.glide(x, one.y, 1.2)
        yield 1.25
        for one in some:
            one.play("wait", 1.6, again=True)
        some[2].say("Great costume!", 2)
        for i in range(5):
            for n, one in enumerate(some):
                one.hop(10 + n % 3 * 4, .3)
            self.sound("laugh") if i == 0 else None
            for k in range(20):
                him.picture = "night_thor_%d" % (WIN + (i * 20 + k) // 5 % 11)
                yield

    # ---- the neighborhoods

    def drives_in(self, name):
        """The next truck from Kiwanis. The old one drives across the square and away."""
        self.town += 1
        self.stage = "eats"
        self.run(self.lightning())
        old = self.truck
        if old:
            self.run(self.drives_off(old, self.crew))
        self.truck = truck(self.town - 1, -250, 268)
        self.crew = []
        for i in range(2):
            friend = Actor(self.deck[((0, 1), (2, 3), (4, 5), (1, 2))[self.town - 1][i]], -250, 267 + i, z=44, shadow=False)
            friend.sits = 30 + 44 * i
            friend.play("wait", 1.6, again=True)
            self.crew.append(friend)
        self.sound("motor")
        self.plate.text = name
        self.sound("banner")
        for i in range(46):
            k = 1 - (1 - (i + 1) / 46) ** 2
            self.park(self.truck, self.crew, -250 + 226 * k)
            self.hangs(-52 + 122 * (1 - (1 - min(1, k * 1.2)) ** 2 * math.cos(k * 9)))
            yield
        self.after(4.5 if self.town < 4 else 3, self.lifts_sign)

    def leaves_blow(self):
        while self.stage in ("wakes", "eats"):
            leaf = Actor(random.choice(("red-leaf", "yellow-leaf", "maple-leaf", "curled-leaf")), -14, random.choice((262, 296)), z=random.uniform(0, 26), shadow=False)
            leaf.turn(random.choice((-900, 900)), 3.4)
            self.run(self.blows_over(leaf))
            yield random.uniform(1, 2)

    def blows_over(self, leaf):
        for x in range(4):
            yield leaf.toss(leaf.x + random.uniform(130, 220), leaf.y, random.uniform(.7, 1), random.uniform(12, 40), random.uniform(0, 14))
        leaf.remove()

    def lightning(self):
        """The sky lights up behind him, twice, and then it rumbles."""
        for bright in (.9, .5, .2, 0, 0, .7, .5, .35, .2, .1, 0):
            self.bolt.alpha = bright
            yield .04
        self.sound("thunder")

    def hangs(self, y):
        """The green sign with the name of the neighborhood. y is its lower edge."""
        self.sign_board.z = 20 - y
        self.plate.y = y - 8

    def lifts_sign(self):
        for i in range(30):
            self.hangs(70 - 4 * i)
            yield

    def park(self, truck, crew, x):
        for wheel in truck.wheels:
            wheel.angle += (x - truck.x) * 3.4
        truck.inside.x += x - truck.x
        truck.x = x
        for friend in crew:
            friend.x = x + friend.sits

    def drives_off(self, truck, crew):
        x, speed = truck.x, 60
        while x < 700:
            speed += 9
            x += speed / 60
            self.park(truck, crew, x)
            yield
        for thing in crew + [truck.inside, truck]:
            thing.remove()

    def falls_asleep(self, i):
        """One of the three is full. It sleeps, and its mouth doesn't open any more."""
        face = self.faces[i]
        face.asleep, face.shivers, face.open, face.mood = True, False, False, "sleep"
        self.sound("snore")
        self.float("Full", (face.x, face.deep), "good")

    # ---- the food

    def food(self):
        """The friends on the truck throw cans, and quicker when there's nothing left to catch."""
        while self.giving:
            if len(self.cans) < 9 and self.crew:
                for i in range(2 if chance(.55) else 1):
                    last = self.cans[-1].goal if self.cans else 0
                    x = random.uniform(170, 560 if not self.gust else 420)
                    if abs(x - last) < 50:
                        x = x + 90 if x < 380 else x - 90
                    self.throw_can(x, random.uniform(.95, 1.25))
                    yield .22
            yield random.uniform(.75, 1.05) if len(self.cans) < 3 else random.uniform(1.2, 1.8)

    def throw_can(self, x, seconds):
        friend = random.choice(self.crew) if self.crew else None
        can = Actor("can", friend.x + 10 if friend else -10, LINE + 1, z=96 if friend else 90, tint=random.choice(CANS), shines=14)
        can.goal, can.lain, can.push, can.state = x, 0, 0, "falls"
        self.cans.append(can)
        if friend:
            friend.hop(8, .25)
        self.run(self.comes_down(can, x, seconds, random.uniform(50, 100) if friend else 120))      # the first one flies over his head
        return can

    def comes_down(self, can, x, seconds, high):
        can.state, can.goal = "falls", clamp(x, 60, 590)
        yield can.toss(can.goal, LINE + random.uniform(-3, 5), seconds, high)
        if can.gone or can.state != "falls":
            return
        self.sound("tap")
        yield can.toss(can.goal + random.uniform(-12, 12), can.y, .24, 14)
        if can.gone or can.state != "falls":
            return
        can.state, can.lain, can.angle = "lies", 0, 0

    def cans_lie(self, dt):
        him = self.thor
        top = him.z + 72 + 17 * len(self.stack)
        for can in list(self.cans):
            if can.gone:
                self.cans.remove(can)
                continue
            if can.state == "falls":
                can.angle += 420 * dt
            elif can.state == "lies":
                if self.stage != "wakes":           # the first one waits for him
                    can.lain += dt
                can.x += self.wind * .55 * dt
                can.alpha = 1 if can.lain < 5.6 or int(can.lain * 9) % 2 else .35
                if can.lain > 7 or can.x > 630:
                    self.cans.remove(can)
                    can.remove()
                    continue
            if self.busy is None and len(self.stack) < MOST and abs(can.x - him.x) < 25 and him.z - 12 < can.z < top + 6:
                self.catches(can)

    def catches(self, can):
        self.cans.remove(can)
        can.stop()
        can.state, can.alpha, can.push, can.angle = "held", 1, 0, 0
        can.shadow = False
        self.stack.append(can)
        can.pop(1.3)
        self.sound("can")

    def stack_moves(self, dt):
        """The cans on his head are a tower, and it lags behind when he runs."""
        him = self.thor
        x, z = him.x + (-4 if him.flip else 4), him.z + (78 if self.aiming is not None else 67)
        for i, can in enumerate(self.stack):
            can.push = (can.push + (x - can.x) * 300 * dt) * max(0, 1 - 12 * dt)
            can.x = clamp(can.x + can.push * dt, x - 6, x + 6)
            can.z = max(z, can.z - 400 * dt)
            can.y = LINE + 2 + i * .01
            can.angle = (can.x - x) * 2.2
            x, z = can.x, can.z + 17

    # ---- throwing

    def press(self, key):
        if key == "up":
            self.jumps()
        elif key == "space":
            if self.stage == "climbs":
                self.jumps()
            elif self.stage in ("flies", "bites"):
                self.drops_bag()
            else:
                self.lifts_arms()

    def lifts_arms(self):
        if self.busy is None and self.stack and self.aiming is None:
            self.aiming = 0
        elif self.busy is None and not self.stack and self.hurls <= 0:
            self.hurls = -.7                        # nothing up there, and he looks for it
            self.sound("deny")

    def click(self, x, y, thing):
        if self.stage in ("flies", "bites"):
            return self.drops_bag()
        if self.stage == "climbs":
            return self.jumps()
        near = min(self.faces, key=lambda f: (LINE - f.mouth - y) ** 2 + (f.x - x) ** 2)
        if (LINE - near.mouth - y) ** 2 + (near.x - x) ** 2 > 40 ** 2:
            near = None
        if near is None and y > 210:
            self.jumps()
        elif self.busy is None and self.stack and self.stage in ("wakes", "eats"):
            self.throw(near, near.x if near else x, near.mouth if near else LINE - y)

    def jumps(self):
        if self.busy is None and self.up <= 0 and self.fall == 0:
            self.fall = 390 if self.stage == "climbs" else 300
            self.sound("cloth")

    @property
    def aims_at(self):
        """Which mouth it would be right now, and how high that is."""
        k = self.aiming / CLIMB % 2
        k = k if k < 1 else 2 - k
        a, b = (self.faces[2], self.faces[1]) if k < .5 else (self.faces[1], self.faces[0])
        k = k * 2 % 1 if k < 1 else 1
        x, z = a.x + (b.x - a.x) * k, a.mouth + (b.mouth - a.mouth) * k
        for face in self.faces:
            if face.open and abs(face.mouth - z) < 17:
                return face, face.x, face.mouth
        return None, x, z

    def aims(self, dt):
        if self.aiming is None:
            return
        if self.busy or not self.stack:
            self.aiming = None
            return
        if not self.held("space"):
            face, x, z = self.aims_at
            self.aiming = None
            self.throw(face, x, z)
            return
        # it hurries over the ones that are shut and sticks to a mouth that's open, so letting go isn't luck
        self.aiming += dt * ((0 if self.stage == "wakes" else .3) if self.aims_at[0] else 1.3)
        face, x, z = self.aims_at
        for one in self.faces:
            one.lit = one is face
        self.aim(self.stack[-1], x, LINE + 1, 46, z)

    def throw(self, face, x, z):
        cans, self.stack = self.stack, []
        self.throws += 1
        self.hurls = .34
        self.thor.flip = x < self.thor.x
        if face:
            face.coming += len(cans)
            face.lit = False
            self.fine += 1
        else:
            self.fine = 0
            wide = [f for f in self.faces if f.open]
            word = "He's shut" if not wide else "Too low" if z < wide[0].mouth else "Too high"
            self.float(word, (HOME - 130, 118), "bad")
            self.run(self.is_bonked())
        for n, can in enumerate(reversed(cans)):
            can.state = "flies"
            self.run(self.flies(can, face, x, z, n, len(cans)))

    def is_bonked(self):
        """He threw at a mouth that's shut. The first can comes right back down on his head, and that takes a moment."""
        yield .5
        if self.busy or self.stage not in ("wakes", "eats"):
            return
        him = self.thor
        self.busy, self.aiming = "bonked", None
        can = Actor("can", self.body.x - 40, LINE + 3, z=120, tint=random.choice(CANS), shadow=False)
        can.turn(-500, .35)
        yield can.toss(him.x, LINE + 3, .34, 50, 66)
        self.wrong_()
        self.burst("stars", (him.x, LINE - 66), 5)
        can.toss(him.x - 60, LINE + 3, .5, 40)
        him.picture = "night_thor_%d" % HIDE
        yield .5
        can.remove()
        yield .3
        self.busy = None

    def flies(self, can, face, x, z, n, of):
        yield .04 + n * .07
        self.sound("whoosh")
        can.shadow = True
        spin = self.run(self.spins(can))
        yield can.toss(x + random.uniform(-7, 7), LINE + 1, .44, 46, z + random.uniform(-5, 5))
        self.cancel(spin)
        if face:
            face.coming -= 1
        if can.gone:
            return
        if face and face.open:
            self.eats(face, can, n, of)
        else:
            self.sound("metal")
            if n % 2:                               # every other one falls behind the wall and is gone
                can.shadow = False
                yield can.toss(can.x + 30, 256, .5, 30)
                can.remove()
                return
            self.cans.append(can)
            self.run(self.comes_down(can, can.x - random.uniform(70, 200), .7, 20))

    def spins(self, can):
        while not can.gone:
            can.angle += 15
            yield

    def eats(self, face, can, n, of):
        can.remove()
        self.eaten += 1
        self.score = self.eaten
        face.got += 1
        face.pop(1.05)
        self.sound("right")
        self.burst("sparks", (face.x, face.deep + 14), 4)
        if n == of - 1:
            self.float("+%d" % face.got, (min(face.x - 66, HOME - 108), face.deep), "good")
            if face.got >= 5:
                self.shake(4, .3)
                self.sound("plop")

    # ---- him

    def mouths(self):
        """One of them shivers and gets huge eyes, and then its mouth opens."""
        last = None
        while self.feeding:
            awake = [f for f in self.faces if not f.asleep and f is not last]
            if self.town < 2 and not (self.town == 1 and self.eaten > 12):
                awake = [f for f in awake if f.i] or [self.faces[2]]
            if not awake:
                awake = [f for f in self.faces if not f.asleep]
            if self.sucks or self.handing or not awake:
                yield .1
                continue
            last = random.choice(awake)
            yield from self.opens(last)
            yield .35

    def opens(self, face):
        face.mood, face.shivers = "hungry", True
        self.sound("growl")
        yield .75
        face.shivers = False
        if self.sucks or face.asleep or not self.feeding:
            return
        face.mood, face.open, face.got = "open", True, 0
        self.sound("teeth_open")
        wide, begun = 2.5 - .2 * self.town + .5 * self.lost_rounds, self.time
        # as long as he's holding Space on this one it waits a little for him
        while (self.time - begun < wide or face.coming > 0 or self.time - begun < wide + 1 and self.aiming is not None and self.aims_at[0] is face) and not self.sucks:
            yield
        if not self.sucks:
            yield from self.shuts(face)

    def shuts(self, face):
        face.open = False
        self.sound("teeth_shut")
        if face.asleep:
            return
        if face.got:
            face.mood = "chew"
            for i in range(3):
                face.hop(3, .16)
                yield .18
            self.sound("plop")
        face.mood = "tired"

    def breathes_in(self):
        """For five seconds everything on the square flies to him, and all his mouths are wide open."""
        yield self.until(lambda: not self.hands, 4)      # never his breath and his hand at the same time
        self.sucks = True
        self.gust = 150
        self.sound("wash")
        self.run(self.blows())
        up = [f for f in self.faces if not f.asleep]
        for face in up:
            face.mood, face.open, face.got, face.shivers = "open", True, 0, False
        yield 5
        self.gust = 0
        self.sucks = False
        for face in up:
            self.run(self.shuts(face))

    def blows(self):
        """Leaves and paper fly into his mouths, and the ghost holds on to a lamp post like a flag."""
        ghost = Actor("boy-knit-hat", LAMPS[0] + 30, 263, z=58, shadow=False, angle=74, alpha=0)
        ghost.play("wait", 1.6, again=True)
        n = 0
        while self.sucks or self.wind > 60:
            n += 1
            ghost.alpha = min(1, ghost.alpha + .2)
            ghost.angle = 78 + math.sin(self.time * 11) * 9
            if n % 7 == 0:
                up = [f for f in self.faces if f.open]
                if up:
                    face = random.choice(up)
                    leaf = Actor(random.choice(("red-leaf", "yellow-leaf", "maple-leaf", "curled-leaf", "paper-ball")), -20, 287, z=random.uniform(10, 200), shadow=False)
                    leaf.turn(900, 1.1)
                    self.run(self.into_mouth(leaf, face))
            if n % 46 == 0:
                self.sound("sail")
            yield
        for i in range(10):
            ghost.angle -= 7
            ghost.z -= 4
            yield
        for i in range(40):
            ghost.x -= 5
            yield
        ghost.remove()

    def into_mouth(self, leaf, face):
        yield leaf.toss(face.x, 287, random.uniform(.8, 1.2), random.uniform(-20, 40), face.mouth + 3)
        leaf.remove()

    def is_eaten(self):
        """Too close while he breathes in. He gets chewed for a moment and comes out with fur on him that isn't his."""
        him = self.thor
        face = max([f for f in self.faces if f.open], key=lambda f: f.i)
        self.busy, self.aiming = "eaten", None
        self.up = self.fall = 0
        cans, self.stack = self.stack, []
        for can in cans:
            self.cans.append(can)
            can.shadow = True
            self.run(self.comes_down(can, him.x - random.uniform(60, 220), .7, 50))
        him.picture = "night_thor_%d" % (BACK + 2)
        him.turn(-300, .45)
        self.sound("whoosh")
        yield him.toss(face.x, LINE, .45, 20, face.mouth)
        him.alpha = 0
        self.sound("teeth_shut")
        for i in range(4):
            face.open, face.mood = False, "chew"
            face.hop(3, .16)
            self.sound("tap")
            yield .2
        him.alpha, him.angle = 1, 0
        face.mood = "no"
        self.sound("pop")
        self.burst("dust", (face.x, face.deep), 8)
        him.turn(-360, .7)
        yield him.toss(230, LINE, .7, 30)
        him.angle = him.z = 0
        for i in range(3):
            fur = Actor("puff", 0, 0, tint="#8d8799", scale=.9, shadow=False)
            him.attach(fur, -14 + 14 * i, -30 - 12 * (i % 2))
            self.after(4 + i * .4, fur.remove)
        him.say("Fur?", 1.6, big=True)
        face.mood = "tired"
        if self.sucks:
            face.open, face.mood = True, "open"
        self.busy = None

    def brings_light(self):
        """Two friends come with flashlights, and the light goes to the next can."""
        self.helpers = []
        for name, x, way in ((self.deck[6], 172, 1), (self.deck[0], 610, -1)):
            friend = Actor(name, -30 if way > 0 else 670, 264, flip=way < 0, shadow=False)
            friend.play("trick", .6, again=True)
            friend.glide(x, 264, 1.1)
            friend.beam = Actor("hunger_beam", x, 330, layer="screen", shadow=False, joint="left", alpha=0)
            friend.lamp = Actor("flashlight", x, 283.5, shadow=False, joint="left", alpha=0)
            friend.spot_ = Actor(None, x + 90 * way, 290, shines=56, shadow=False)
            friend.way = way
            self.helpers += [friend, friend.beam, friend.lamp, friend.spot_]
        them = [self.helpers[0], self.helpers[4]]
        yield 1.15
        for one in them:
            one.play("wait", 1.6, again=True)
            one.beam.alpha, one.lamp.alpha = .85, 1
        while self.giving:
            for one in them:
                near = [c for c in self.cans if (c.goal < 390) == (one.way > 0)]
                goal = near[0].x if near else one.x + (130 + 50 * math.sin(self.time * 1.3)) * one.way
                one.spot_.x += clamp(goal - one.spot_.x, -6, 6)
                hand_x, hand_y = one.x + 16 * one.way, 232
                way = math.atan2(286 - hand_y, one.spot_.x - hand_x)
                one.lamp.angle = one.beam.angle = math.degrees(way)
                one.lamp.x, one.lamp.z = hand_x, one.lamp.y - hand_y - 8
                one.beam.x, one.beam.z = hand_x + 19 * math.cos(way), one.beam.y - hand_y - 8 - 19 * math.sin(way)
                one.beam.scale = clamp(math.sqrt((one.spot_.x - hand_x) ** 2 + 54 ** 2) / 150, .4, 1)
            yield

    def eats_the_lamps(self):
        """One street lamp after the other, and then the only light comes from him and from the friends."""
        for lamp in self.lamps:
            arm = Actor("hunger_arm", lamp.x, 264, z=380, shadow=False)
            for i in range(8):
                arm.z = 380 - 290 * (i + 1) / 8
                yield
            self.sound("crate")
            self.shake(3, .2)
            yield .12
            lamp.glow.remove()
            lamp.pool.remove()
            self.dark_to += .15
            for i in range(12):
                arm.z += 26
                lamp.z += 26
                yield
            arm.remove()
            lamp.remove()
            self.sound("teeth_shut")
        self.lamps = []

    def slaps(self):
        while self.slapping:
            yield random.uniform(2.2, 3.2) - .3 * self.town
            if self.slapping and not self.sucks:
                # one thing after the other: the hand waits for the mouth, and the next mouth waits for the hand
                self.handing = self.town < 3 or self.lost_rounds > 0
                if self.handing:
                    yield self.until(lambda: self.sucks or not any(f.open or f.shivers for f in self.faces), 5)
                if self.slapping and not self.sucks:
                    yield from self.slap()
                self.handing = False

    def slap(self):
        """His hand comes down where Thor stands. The shadow is there first, and the fingers hang over him."""
        him = self.thor
        hand = flat("hunger_shadow", him.x, LINE + 14, 344, alpha=0)
        hand.falls = True
        self.hands.append(hand)
        self.slapped += 1
        arm = Actor("hunger_arm", hand.x, LINE + 6, z=330, shadow=False)
        warn, t = (1.7 if self.slapped < 3 else 1.25 - .08 * self.town) + .25 * self.lost_rounds, 0
        while t < warn:
            t += 1 / 60
            if t < warn * .6:
                hand.x += clamp(him.x - hand.x, -4, 4)
            hand.alpha = .25 + .75 * t / warn
            hand.scale = .5 + .5 * t / warn
            arm.x, arm.z = hand.x, 330 - 130 * min(1, t / warn * 2) + math.sin(t * 9) * 3
            yield
        for z in (150, 100, 50, 0):
            arm.z = z
            yield
        hand.falls = False
        if any(f.open and abs(f.x - hand.x) < 90 for f in self.faces):
            arm.alpha = .5                          # nobody throws at a mouth he can't see
        self.shake(7, .28)
        self.cat.hop(9, .3)
        self.sound("board")
        self.burst("dust", (hand.x - 40, LINE + 4), 6)
        self.burst("dust", (hand.x + 40, LINE + 4), 6)
        far = abs(him.x - hand.x)
        if self.busy is None and far < 54 and him.z < 60:
            self.run(self.is_flat())
        for can in self.cans:
            if can.state == "lies" and abs(can.x - hand.x) < 130:
                self.run(self.comes_down(can, can.x + random.uniform(-26, 26), .62, 74))
        yield .4
        self.hands.remove(hand)
        for i in range(16):
            arm.z += 4 + i * 3
            hand.alpha = max(0, hand.alpha - .07)
            yield
        arm.remove()
        hand.remove()

    def wrong_(self):
        self.sound("wrong")
        self.thor.flash("#ff8a70")

    def is_flat(self):
        """Under the hand. The tower on his head falls down, and he needs a moment."""
        him = self.thor
        self.busy, self.aiming = "flat", None
        self.up = self.fall = 0
        self.wrong_()
        cans, self.stack = self.stack, []
        for n, can in enumerate(cans):
            self.cans.append(can)
            can.shadow = True
            self.run(self.comes_down(can, him.x + (-1) ** n * (34 + 22 * n), .55, 40))
        self.burst("stars", him, 6)
        for i in range(7):
            him.picture = "night_thor_%d" % (BACK + 6 - min(6, i))
            yield .05 if i else .65
        yield .12
        self.busy = None

    # ---- Thor

    def thor_moves(self, dt):
        him = self.thor
        way = self.arrows[0]
        here = self.mouse[:2] if self.mouse else None
        if way or self.aiming is not None:
            self.by_mouse = False
        elif here and self.old_mouse and here != self.old_mouse:
            self.by_mouse = True
        self.old_mouse = here
        if self.by_mouse and here and here[1] > 205 and abs(here[0] - him.x) > 7:
            way = 1 if here[0] > him.x else -1
        if self.busy or self.hurls < 0:
            way = 0
        want = way * (120 if self.aiming is not None else 245)
        self.fast += clamp(want - self.fast, -2200 * dt, 2200 * dt)
        if self.busy != "eaten":
            him.x = clamp(him.x + (self.fast + self.wind * (1 if self.busy is None else .3)) * dt, LEFT, RIGHT)
        if self.fall or self.up > 0:
            self.up += self.fall * dt
            self.fall -= 920 * dt
            if self.up <= 0:
                self.up = self.fall = 0
                self.burst("dust", him, 3)
        if self.busy != "eaten":
            him.z = self.up
        if self.hurls > 0:
            self.hurls = max(0, self.hurls - dt)
        elif self.hurls < 0:
            self.hurls = min(0, self.hurls + dt)
        if self.busy:
            return
        if self.sucks and him.x > 452:
            self.run(self.is_eaten())
            return
        if way and self.hurls <= 0:
            him.flip = way < 0
        self.ran += abs(self.fast) * dt
        if self.hurls > .16:
            cell = HURL
        elif self.hurls > 0:
            cell = LEAP + 3
        elif self.aiming is not None:
            cell = ARMS + int(self.time * 6) % 3
        elif self.up > 0:
            cell = LEAP + (1 if self.fall > 60 else 2 if self.fall > -120 else 3)
        elif abs(self.fast) > 30:
            cell = RUN + int(self.ran / 13) % 9
        elif self.wind > 40:
            cell = RUN + int(self.time * 12) % 9
            him.flip = True
        elif self.hurls < 0:
            cell = HIDE
        else:
            cell = STAND
        him.picture = "night_thor_%d" % cell

    # ---- everything that moves by itself

    def breathes(self):
        k = min(1, self.eaten / FULL)
        self.body.scale = self.gold.scale = 1 + math.sin(self.time * 1.5) * .008 + self.wind * .0002
        self.gold.alpha = k * .92
        self.warm.alpha = min(1, k * 1.2)
        self.warm.shines = 30 + 130 * k if self.dark_to else 0
        self.thor.shines = 40 if self.dark_to else 0
        for i, candle in enumerate(self.candles):
            candle.alpha = .5 + .2 * math.sin(self.time * 7 + i * 1.7) * math.sin(self.time * 4.1 + i)
        for i, lamp in enumerate(self.lamps):
            lamp.glow.alpha = .72 + .1 * math.sin(self.time * 9 + i * 2) * math.sin(self.time * 5.3 + i)

    def small_things(self, dt):
        """The rain on the stones, the light round the moon, and a cat on the wall who isn't scared of anything."""
        self.moon.alpha = .5 + .3 * math.sin(self.time * .9)
        for ring in self.rings:
            ring.age += dt * 1.6
            if ring.age > 1:
                ring.age = 0
                ring.x, ring.z = random.uniform(20, 620), ring.y - random.uniform(268, 304)
            ring.picture = "ring_%d" % min(9, int(ring.age * 10))
            ring.alpha = .4 * (1 - ring.age)
        t = self.time % 9
        self.cat.picture = "cat-lick" if 3 < t < 5 and int(t * 5) % 2 else "cat-blink" if t % 2.7 < .15 else "cat"

    def update(self, dt):
        self.wind += clamp(self.gust - self.wind, -160 * dt, 160 * dt)
        self.darkness += clamp(self.dark_to - self.darkness, -.6 * dt, .6 * dt)
        for i, sheet in enumerate(self.rain):
            fell = (self.time * 330 + i * 300) % 600
            sheet.y = fell
            sheet.x = 320 + (self.time * self.wind * .4) % 24
        if self.stage in ("wakes", "eats"):
            self.thor_moves(dt)
            self.aims(dt)
            self.cans_lie(dt)
            self.stack_moves(dt)
            # he and what only looks nice take turns, so a slow Chromebook doesn't get everything in one picture
            self.whose = (self.whose + 1) % 4
            if self.whose % 2:
                for face in self.faces:
                    face.step(dt * 2)
                    face.shines = (70 if face.open or face.shivers else 48) if self.dark_to and face.seen else 0
            elif self.whose:
                self.breathes()
            else:
                self.small_things(dt * 4)
        elif self.stage == "climbs":
            self.hill_moves(dt)
        elif self.stage in ("flies", "bites", "full"):
            self.air_moves(dt)
        if not self.showing:
            self.hints(dt)
            self.tell()

    def demo(self):
        """A can comes down, he catches it, and a mouth opens and eats it."""
        self.showing = True
        lamp = self.lamps.pop(1)                    # it would stand right in front of the mouth
        for thing in (lamp, lamp.glow, lamp.pool):
            thing.remove()
        for thing in (self.body, self.gold, self.warm):
            thing.x = 356
        for face in self.faces:
            face.home, face.seen = 356 + FACES[face.i][0], 1
        self.thor.x = 90
        self.stage = "eats"
        low = self.faces[2]
        for x in (150, 196):
            self.throw_can(x, .8)
            yield .25
        yield .5
        yield self.hold("right", .5)
        low.mood, low.shivers = "hungry", True
        yield .7
        low.mood, low.shivers, low.open, low.got = "open", False, True, 0
        yield .3
        yield self.hold("space", .1)
        yield 1
        yield from self.shuts(low)
        yield .8
