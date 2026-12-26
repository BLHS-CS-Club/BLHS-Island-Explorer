"""Year 2. A stone panther spits out numbers. Thor jumps on them until only primes are left, and those are his."""
import math
import random

from job import Job, counted
from minigame import Actor, Game, Key, Words, clamp, people, pictures, shuffled
from numbers_of import BIG, CROWN, NUMBERS, PARTS
from stones import FLOOR, Runner, Stone, halves, primes_of, push_apart

MIDDLE = 320                                           # the head hangs there, and later it lies there
MOUTH = 176                                            # how high its mouth is
SUNK = 408                                             # where the bottom of it is when only its forehead looks out
GOLD, BAD = "#ffd76a", "#ffab8a"
# what a prime counts when he knew it himself. A gold one is always 1
WORTH = {"small": 1, "middle": 2, "large": 3, "big": 4}
HOP = 3                                                # so many primes hop out of his pockets when he jumps on one that can't break
FALLS = 12                                             # so often he can fall before it costs a point every time
REST = 0.6                                             # with every fall he's left alone this much longer after it, up to three seconds
FRIENDS = people("boy-backpack girl-braids boy-teal-hat")
SEATS = ((29, 118), (59, 118), (621, 118))             # where they stand, high up on the broken columns

pictures("y2_small_halves.png", 35, 70, "small_left small_right", whole=True)
pictures("y2_middle_halves.png", 45, 89, "middle_left middle_right", whole=True)
pictures("y2_large_halves.png", 48, 95, "large_left large_right", whole=True)
pictures("y2_big_halves.png", 67, 134, "big_left big_right", whole=True)
pictures("y2_head.png", 130, 264, "head_left head_right", whole=True)
pictures("y2_eye_left.png", 260, 264, "eye_left", whole=True)
pictures("y2_eye_right.png", 260, 264, "eye_right", whole=True)
pictures("y2_splash.png", 32, 32, "splash_1 splash_2 splash_3 splash_4 splash_5", whole=True)
pictures("y2_slabs.png", 34, 20, "slab_1 slab_2 slab_3", whole=True)
pictures("y2_numbers.png", 60, 30, " ".join(["number_%d" % n for n in NUMBERS] + ["gold_%d" % n for n in NUMBERS]), whole=True)
pictures("y2_crown.png", 100, 30, " ".join(["crown_%d" % n for n in CROWN]), whole=True)
pictures("thor_slide.png", 92, 58, "slide_1 slide_2 slide_3 slide_4", whole=True)


class Whole:
    """One of the numbers out of the head, and which of its primes he has already."""

    def __init__(self, n):
        self.n, self.mine = n, []
        self.all = primes_of(n)

    def text(self):
        if len(self.all) == 1:
            return "%d is a prime" % self.n
        return "%d = %s" % (self.n, " x ".join([str(p) for p in sorted(self.mine)] + ["?"] * (len(self.all) - len(self.mine))))


class BreakItDown(Job, Game):
    title = "Break It Down"
    how = "Jump on a number and it breaks in two, like 12 into 3 and 4. When it can't break, it's a prime, so grab it."
    controls = [("arrows", "run"), ("space", "jump"), ("mouse", "works too")]
    scene = "y2_hall"
    goals = (26, 40, 70)
    sounds_like = "maw"
    moves = []
    school = "Math Club meets in {where} on {days} from {time}."

    def start(self):
        self.gate = Actor("y2_gate", MIDDLE, 261, layer="floor", shadow=False, alpha=0)
        self.head = [Actor("head_left", MIDDLE, 262, joint=(130, 264), layer="floor", shadow=False),
                     Actor("head_right", MIDDLE, 262, joint=(0, 264), layer="floor", shadow=False)]
        self.jaw = Actor("y2_jaw", MIDDLE, 263, layer="floor", shadow=False)
        self.jaw.open = 0                              # how far its mouth is open
        self.eyes = [Actor("eye_left", MIDDLE, 262.1, joint=(130, 264), layer="floor", shadow=False),
                     Actor("eye_right", MIDDLE, 262.1, joint=(130, 264), layer="floor", shadow=False)]
        self.glare = 0                                 # how much its eyes light up right now
        self.fires = [Actor("y2_flame", x, 201, layer="floor", shadow=False, shines=120) for x in (128, 532)]
        self.bowls = [Actor("y2_bowl", x, 262, layer="floor", shadow=False) for x in (128, 532)]
        self.ground = Actor("y2_floor", MIDDLE, 342, layer="floor", shadow=False)
        self.friends = [Actor(who, x, y, face="east" if x < MIDDLE else "west", layer="floor", shadow=False)
                        for who, (x, y) in zip(FRIENDS, SEATS)]
        self.runner = Runner(230)
        self.thor = Actor("thor", 230, FLOOR + 2, face="east", shines=80)
        self.spin = 0
        self.stones, self.flying, self.bits, self.waves, self.splashes = [], [], [], [], []
        self.by_mouse, self.wants = False, 0           # wants is how long he still wants to jump
        self.smashed = self.clonks = self.trips = 0
        self.paid = []                                  # what every prime he has was worth
        self.chain, self.longest = 0, 0                # how many he broke without touching the floor
        self.whole = None                              # the number whose piece he touched last
        self.done_for = 0                              # and for how long he has had all of it
        self.mine = []                                 # every prime he has
        self.task = "Jump on the 6"
        self.gilded = True                             # in the beginning primes are gold
        self.burning, self.asleep = True, True
        self.crown = None                              # the number on the head, once it lies there
        self.rocks, self.crack = 0, 0                  # how much the head rocks, and how far apart its halves are
        self.ready = True                              # he has been on the floor since the last time
        self.struck = self.steady = False              # somebody came down on it, and everybody can stand on it
        self.leaving = False
        self.quiet_for, self.told = 0, False
        self.rubble = []                               # what broke when the head fell through the floor
        self.sign, self.many = None, 0                 # what just happened, on a small plate, and how many stones there were
        self.shown = {}                                # numbers somebody has explained to him already
        self.calm = 1                                  # when he falls over a lot, everything rolls slower

    # ---- what happens

    def play(self):
        # the first one lies still, and nothing can go wrong with it
        yield 0.4
        six = yield from self.spit(6, 1)
        self.point(six.ball)
        key = Key("space", 0, 0, layer="air")
        self.thor.attach(key, 0, -86)
        yield self.until(lambda: six not in self.stones, 9)
        if six in self.stones:                         # when he doesn't jump, somebody shows him how it goes
            self.friends[1].say("Like this!", 1.2)
            yield from self.jumps_in(self.friends[1], six)
        key.remove()
        self.task = "2 and 3 can't break. Run into them!"
        for stone in self.stones:
            self.point(stone.ball)
        yield self.until(lambda: len(self.mine) > 1, 12)
        self.point()
        self.task, self.asleep, self.clock = None, False, 80
        for part, (until, many, numbers) in enumerate(PARTS):
            yield from self.begin_part(part)
            row = shuffled(numbers)
            while self.clock and self.clock > until:
                whole = [s for s in self.stones if not s.prime]
                if len(whole) < (many if self.calm > 0.7 else many - 1) and len(self.stones) < 5 + many:
                    row = row or shuffled(numbers)
                    yield from self.spit(row.pop(0), random.choice((-1, 1)))
                yield 0.1

    def begin_part(self, part):
        """Something new every twenty seconds."""
        if part == 0:
            self.news("The head has more of them!", "Jump on what breaks, grab what doesn't.", 3)
        elif part == 1:
            self.gilded = False
            for stone in self.stones:
                self.gild(stone, False)
            self.news("The gold is gone. Now you have to know it!", "Run into the primes. Big ones count more.", 4)
        elif part == 2:
            self.burning = False
            self.sound("hiss")
            for fire in self.fires:
                self.burst("smoke", (fire.x, 190), 8)
                fire.shines = 0
            self.darkness = 0.62
            self.news("Some of these look like primes.", "51 isn't one. It's 3 times 17.", 4)
        else:
            self.burning, self.darkness = True, 0
            for fire in self.fires:
                self.burst("sparks", (fire.x, 180), 14)
                fire.shines = 120
            self.shake(4, 0.5)
            self.news("The big ones!", "Break them all the way down.", 3)
        yield 0.3

    def spit(self, n, side):
        """The head opens its mouth, and a number flies out."""
        self.jaw.open = self.glare = 1
        self.shake(1, 0.2)
        self.sound("grind")
        self.burst("dust", (MIDDLE, MOUTH), 6)
        yield 0.25
        stone = self.add(Stone(n, MIDDLE + 20 * side, MOUTH, side * random.uniform(60, 95) * self.calm, -120), Whole(n))
        stone.ball.scale = 0.3                         # it's far away in the mouth at first
        stone.ball.grow(1, 0.3)
        if n == 6:
            stone.vx, stone.cruise, stone.calm = 14, 14, 0.15
        self.quiet_for = 0
        return stone

    def add(self, stone, whole):
        """Puts a stone into the hall, with its number on it."""
        stone.whole = whole
        # the small ones roll in front of the big ones, and no two of them are equally far away
        self.many += 1
        stone.row = FLOOR + 0.3 * ("large", "middle", "small").index(stone.size) + 0.3 + self.many % 14 * 0.02 if stone.size != "big" else FLOOR + self.many % 14 * 0.02
        stone.ball = Actor("y2_" + stone.size, stone.x, stone.row, joint="middle", z=stone.row - stone.y, shines=46)
        stone.words = Actor("number_%d" % stone.n, joint="middle", shadow=False)
        stone.ball.attach(stone.words, 0, -stone.plate)
        if stone.prime and (self.gilded or stone.known):
            self.gild(stone)
        self.stones.append(stone)
        return stone

    def gild(self, stone, on=True):
        """Now everybody sees that it's a prime."""
        stone.ball.picture = "y2_" + stone.size + ("_gold" if on else "")
        stone.words.picture = ("gold_%d" if on else "number_%d") % stone.n

    def take(self, stone):
        """It's not in the hall any more."""
        self.stones.remove(stone)

    # ---- every step

    def press(self, key):
        if key in ("space", "up"):
            self.wants = 0.14

    def click(self, x, y, thing):
        self.wants, self.by_mouse = 0.14, True

    def update(self, dt):
        if not self.leaving:
            self.run_about(dt)
        push_apart(self.stones, dt)
        for stone in self.stones[:]:
            hard = stone.step(dt)
            if hard > 120:
                self.lands(stone, hard)
            self.meet(stone)
            stone.ball.x, stone.ball.z, stone.ball.angle = stone.x, stone.row - stone.y, stone.tilt
            # half a number would be a wrong one, so it's either there or it isn't
            stone.words.alpha = 0 if any([front.row > stone.row and front.hides(stone) for front in self.stones]) else 1
        self.fly(dt)
        self.move_hall(dt)
        self.quiet_for += dt
        if self.crown and not self.crown.gone:
            self.on_the_head(dt)
        if self.quiet_for > 3.5 and self.clock and not self.gilded and not self.told:
            self.help()
        if self.quiet_for > 6 and self.clock:          # somebody who doesn't dare to jump still gets something to grab
            self.quiet_for = 0
            breaks = [s for s in self.stones if not s.prime]
            if breaks:
                stone = min(breaks, key=lambda s: abs(s.x - self.runner.x))
                self.run(self.jumps_in(min(self.friends, key=lambda f: abs(f.x - stone.x)), stone))
        self.done_for = self.done_for + dt if self.whole and len(self.whole.mine) >= len(self.whole.all) else 0
        self.job(self.task or (self.whole.text() if self.whole and self.done_for < 3 else "Jump on the numbers"), counted(self.score, "point") if self.mine else None)

    def run_about(self, dt):
        him, way = self.runner, self.arrows[0]
        if way:
            self.by_mouse = False
        elif self.mouse and self.mouse_moved:
            self.by_mouse = True
        if self.by_mouse and self.mouse and not way:
            far = self.mouse[0] - him.x
            way = clamp(far / 20, -1, 1) if abs(far) > 5 else 0
        self.wants -= dt
        high = self.held("space") or self.held("up") or bool(self.mouse_down)
        if self.wants > 0 and him.jump():
            self.wants = 0
            self.sound("whoosh")
        him.drawn_to(self.stones, dt, 230 if self.by_mouse else 130)
        fell = him.vy
        if him.step(dt, way, high):
            self.chain = 0
            if fell > 300:
                self.burst("dust", (him.x, FLOOR), 3)
        self.show_thor(dt)

    def show_thor(self, dt):
        """In the air he turns over once, and comes down with both paws up."""
        him, thor = self.runner, self.thor
        thor.x, thor.z, thor.angle = him.x, thor.y - him.y, 0
        thor.alpha = 0.55 if him.safe > 0 and int(him.safe * 12) % 2 else 1
        if him.down > 0:
            thor.picture, thor.flip = "slide_%d" % clamp(int((Runner.SLIDE - him.down) * 12) + 1, 1, 4), him.vx < 0
        elif him.ground:
            thor.picture, thor.flip = "thor", False
            thor.face = "east" if him.vx > 20 else "west" if him.vx < -20 else thor.face
        else:
            thor.flip = thor.face == "west"
            if him.vx:
                thor.face, thor.flip = ("east", False) if him.vx > 0 else ("west", True)
            if him.vy < -90:
                self.spin += dt * 900
                thor.picture, thor.joint = "thor_tuck", "middle"
                thor.z += 34
                thor.angle = -self.spin % 360 if thor.flip else self.spin % 360
                return
            thor.picture = "thor_swing"
        self.spin, thor.joint = 0, "bottom"

    def lands(self, stone, hard):
        """A number came down in the water."""
        self.burst("dust", (stone.x, FLOOR), 2 if stone.wide < 80 else 4)
        if stone.wide > 100:
            self.shake(3, 0.15)
            self.sound("thud")

    def splash(self, x, far=0):
        """Water flies up there, or a little to both sides of it."""
        for side in (-1, 1) if far else (1,):
            self.splashes.append([Actor("splash_1", x + far * side, FLOOR + 5, layer="air", shadow=False), 0])

    def meet(self, stone):
        """He jumps on it, or he runs into it.

        Gold ones are his as soon as he touches them. With the others he has to say what they are:
        jump on it, or run into it. When he stands around or flies past, they only bounce off him.
        """
        him = self.runner
        how = him.meets(stone) if stone.age > 0.25 and him.down <= 0 else None
        if how == "on":
            self.quiet_for, self.told = 0, False
            self.whole = stone.whole
            (self.clonk if stone.prime else self.smash)(stone)
        elif not how:
            pass
        elif stone.prime and (him.runs_to(stone) or self.crown or "gold" in stone.ball.picture):
            self.quiet_for, self.told = 0, False
            self.grab(stone)
        elif not stone.prime and him.runs_into(stone) and him.safe <= 0 and not self.asleep:
            self.trip(stone)
        elif not self.asleep:                          # the first 6 waits for him
            stone.pushed_by(him)
            self.sound("tap")

    def smash(self, stone, him=True):
        """It breaks into the two numbers that make it when you multiply them."""
        a, b = halves(stone.n)
        self.take(stone)
        stone.ball.remove()
        self.smashed += 1
        self.chain += 1
        self.longest = max(self.longest, self.chain)
        self.freeze(0.05)
        self.shake(2 if stone.wide < 100 else 5, 0.15)
        self.sound("break")
        self.burst("dust", (stone.x, stone.y), 9)
        for side, half in ((-1, "left"), (1, "right")):
            piece = Actor(stone.size + "_" + half, stone.x + side * stone.r / 2, FLOOR - 2, joint="middle", z=FLOOR - 2 - stone.y, shadow=False)
            self.bits.append([piece, side * random.uniform(90, 150), -random.uniform(120, 200), side * 260])
        self.tell("%d = %d x %d" % (stone.n, a, b), stone.x, stone.y - stone.r - 6)
        if self.chain > 2:
            self.float("%d in a row!" % self.chain, (self.runner.x, max(self.runner.y - 78, 70)), "good")
        for n, side in ((a, -1), (b, 1)):
            self.add(Stone(n, stone.x + side * 14, stone.y, side * random.uniform(60, 95) * self.calm, -random.uniform(230, 300)), stone.whole)
        if him:                                        # and not one of his friends
            self.whole = stone.whole
            self.calm = min(1, self.calm + 0.05)
            self.runner.bounce(self.held("space") or self.held("up") or bool(self.mouse_down))

    def clonk(self, stone):
        """A prime can't break. He bounces off, lands on his back and loses one, and now everybody knows it's a prime."""
        him = self.runner
        side = 1 if him.x > stone.x else -1
        self.chain = 0
        self.clonks += 1
        him.bounce(False, 430)
        stone.kick(-250 * side)
        stone.known = self.shown[stone.n] = True
        self.gild(stone)
        self.sound("clonk")
        self.shake(3, 0.15)
        self.tell("%d is a prime" % stone.n, stone.x, stone.y - stone.r - 6, BAD)
        self.whisper("%d can't break. Run into it!" % stone.n)
        if not self.asleep and not self.crown:
            him.trip(side)
            for _ in range(HOP):
                self.lose_one()
            self.fell()

    def grab(self, stone):
        """It's his. It flies up into the line on top."""
        self.take(stone)
        self.mine.append(stone.n)
        worth = 1 if "gold" in stone.ball.picture else WORTH[stone.size]
        self.paid.append(worth)
        self.score += worth
        if worth > 1:
            self.float("+%d" % worth, (stone.x, stone.y - stone.r - 6), "good")
        self.whole = whole = stone.whole
        whole.mine.append(stone.n)
        self.gild(stone)
        stone.ball.shadow = False
        self.flying.append([stone, 0, stone.x, stone.y])
        self.sound("gold")
        self.burst("stars", (stone.x, stone.y), 5)
        if len(whole.mine) == len(whole.all):
            if len(whole.all) > 1:                     # all of it is his, and once the gold is gone that counts extra
                more = 0 if self.gilded else len(whole.all) if len(whole.all) > 2 else 1
                self.score += more
                self.tell(whole.text() + ("  +%d" % more if more else ""), MIDDLE, 154, GOLD, 2, 1.3)

    def trip(self, stone):
        """That one could still be broken. It knocks him over, and his last prime hops out of his pocket."""
        him = self.runner
        him.trip(1 if him.x > stone.x else -1)
        self.trips += 1
        him.safe += min(self.trips * REST, 3)
        self.chain = 0
        self.whole = stone.whole
        self.shown[stone.n] = True
        self.calm = max(0.5, self.calm - 0.12)
        self.freeze(0.06)
        self.shake(4, 0.25)
        self.sound("trip")
        self.burst("drops", (him.x, FLOOR), 14)
        a, b = halves(stone.n)
        self.tell("%d = %d x %d" % (stone.n, a, b), stone.x, stone.y - stone.r - 6, BAD)
        self.whisper("%d can still break. Jump on it!" % stone.n)
        if self.trips <= 4:                            # whoever falls all the time keeps the rest
            self.lose_one()
        self.fell()

    def fell(self):
        """Falling now and then is fine. Somebody who only presses keys falls all the time, and that costs points."""
        if self.clonks + self.trips > FALLS and not self.crown:
            self.score = max(0, self.score - 1)

    def lose_one(self):
        if self.mine and not self.crown:
            n, him = self.mine.pop(), self.runner
            lost = Stone(n, him.x, him.y - 60, random.choice((-1, 1)) * 60, -260)
            lost.known = True
            self.score -= self.paid.pop()
            if len(self.stones) < 11:                  # when the hall is full it's gone for good
                self.add(lost, Whole(n))

    def jumps_in(self, who, stone):
        """One of his friends jumps down on a number, breaks it and goes back up."""
        x, y = who.x, who.y
        who.layer = "air"
        yield who.toss(clamp(stone.x + stone.vx * 0.6, 40, 600), stone.y - stone.r, 0.6, 70)
        if stone in self.stones and abs(stone.x - who.x) < stone.r + 30:
            self.smash(stone, False)
        yield who.toss(x, y, 0.7, 90)
        who.layer = "floor"

    def help(self):
        """Somebody up on the columns says what the closest one is."""
        self.told = True
        near = sorted(self.stones, key=lambda s: abs(s.x - self.runner.x))[:1]
        for stone in near:
            self.shown[stone.n] = True
            who = min(self.friends, key=lambda f: abs(f.x - stone.x))
            if stone.prime:
                who.say("%d is a prime, grab it!" % stone.n, 2.5)
            else:
                who.say("%d is %d times %d, jump on it!" % ((stone.n,) + halves(stone.n)), 2.5)

    def tell(self, text, x, y, color=GOLD, size=None, seconds=1):
        """What just happened, on a small dark plate, and only the last one of them."""
        if self.sign:
            self.sign.remove()
        size = size or (2 if len(text) < 16 else 1)
        wide = 2.4 * size * len(text) + 8
        # high enough that the numbers under it can be read
        self.sign = Words(text, clamp(x, wide, 640 - wide), max(y - 70, 84), size, color, plate=True)
        self.sign.left = seconds if color == GOLD else seconds + 0.6
        self.sign.pop(1.2)

    def whisper(self, text):
        """What he should have done, on top for a moment."""
        if self.clock:
            self.task = text
            self.after(2, self.forget, text)

    def forget(self, text):
        if self.task == text:
            self.task = None

    # ---- what moves by itself

    def fly(self, dt):
        """The broken halves fall, and the primes he got fly up."""
        for one in self.splashes[:]:
            one[1] += dt * 14
            if one[1] >= 5:
                one[0].remove()
                self.splashes.remove(one)
            else:
                one[0].picture = "splash_%d" % (int(one[1]) + 1)
        for bit in self.bits[:]:
            piece, vx, vy, turns = bit
            bit[2] += 700 * dt
            piece.x += vx * dt
            piece.z -= vy * dt
            piece.angle += turns * dt
            if piece.z < -70:
                piece.remove()
                self.bits.remove(bit)
        for one in self.flying[:]:
            stone, k, x, y = one
            one[1] = k = k + dt / 0.45
            if k >= 1:
                stone.ball.remove()
                self.flying.remove(one)
                continue
            stone.ball.x = x + (MIDDLE - x) * k * k
            stone.ball.z = stone.row - (y + (44 - y) * (1 - (1 - k) * (1 - k)))
            stone.ball.scale = 1 - 0.6 * k
            stone.ball.angle = 0

    def move_hall(self, dt):
        t = self.time
        for n, fire in enumerate(self.fires):
            beat = int(t * 9 + n * 3)
            fire.flip, fire.scale = beat % 2 == 0, (1, 1.12, 0.94, 1.06, 0.9)[beat % 5]
            fire.alpha = 1 if self.burning else 0
        jaw = self.jaw
        jaw.open, self.glare = max(0, jaw.open - 1.6 * dt), max(0, self.glare - 1.2 * dt)
        if not self.crown and jaw.alpha:
            # it breathes, and it opens its mouth wide for the next number
            jaw.z = 37 + 1.5 * math.sin(t * 1.6) - 17 * min(1, jaw.open * 1.8)
        for eye in self.eyes:
            eye.alpha = 0 if eye.gone else 1 if self.crown or not self.burning else clamp(0.35 + 0.1 * math.sin(t * 2) + self.glare, 0, 1)
            eye.shines = 0 if self.burning or self.crown else 34
            if not self.crown:
                eye.x = MIDDLE + clamp((self.runner.x - MIDDLE) / 160, -1, 1)
        if self.sign:
            self.sign.left -= dt
            if self.sign.left < 0:
                self.sign.remove()
                self.sign = None
        for friend in self.friends:
            if self.stones and friend.z == 0 and min(abs(s.x - friend.x) + abs(s.y - friend.y + 30) for s in self.stones) < 70:
                friend.hop(10, 0.3)

    # ---- the end

    def time_up(self):
        self.clock = None
        self.run(self.finale())

    def finale(self):
        """The head tears itself out of the wall and falls into the water. It has a number on it too."""
        self.burning, self.task = True, "The head is moving!"
        for stone in self.stones[:]:
            self.take(stone)
            self.bits.append([stone.ball, clamp(stone.x - MIDDLE, -200, 200) * 1.5, -300, 300])
        self.sound("grind")
        self.shake(3, 1.4)
        self.glare = self.jaw.open = 3
        parts = self.head + self.eyes
        for tilt in (-4, 5, -7):
            for part in parts:
                part.turn(tilt, 0.3)
            self.burst("dust", (MIDDLE + random.randint(-110, 110), 40), 8)
            yield 0.35
        for part in parts:
            part.turn(0, 0.5)
        for n in range(30):
            for part in parts:
                part.x, part.z = MIDDLE, part.y - 262 + (262 - SUNK) * ((n + 1) / 30) ** 2
            yield
        # behind it is the way out, and the only light comes from there now
        self.gate.alpha = 1
        self.light = Actor(None, MIDDLE, 150, shines=205)
        self.darkness = 0.66
        for fire in self.fires:
            fire.shines = 56
        self.shake(9, 0.6)
        self.sound("thud")
        self.sound("fall")
        self.burst("drops", (MIDDLE, FLOOR), 30)
        self.jaw.alpha = 0
        for n, x in enumerate((186, 214, 250, 292, 340, 386, 424, 452)):
            # the floor broke open around it
            slab = Actor("slab_%d" % (n % 3 + 1), x, 268 + 5 * (n % 2), layer="floor", shadow=False, angle=(-24, 12, -8, 16, -12, 9, 20, 30)[n])
            slab.y, slab.z = 343, 343 - slab.y
            self.rubble.append(slab)
        self.crown = Actor("crown_%d" % BIG, MIDDLE, 262.2, layer="floor", joint="middle", shadow=False)
        self.whole = Whole(BIG)
        self.send_waves()
        self.friends[0].say("That's the biggest one!", 2)
        self.task = "Jump on the head!"
        yield 0.6
        left = BIG
        for small in (2, 3, 5, 7):
            yield from self.somebody_hits(6 if small == 2 else 5)
            left //= small
            self.crack += (1, 2, 3, 4)[(2, 3, 5, 7).index(small)]
            self.rocks = 4 + self.crack * 1.3
            self.crown.picture = "crown_%d" % left
            self.tell("%d = %d x %d" % (left * small, small, left), MIDDLE, 198, GOLD, 2, 2)
            self.add_prime(small)
            self.task = None
            self.send_waves()
        yield from self.together()
        yield from self.out_of_here()

    def somebody_hits(self, seconds):
        """Waits until he comes down on the head. When that takes too long, somebody from the columns does it."""
        self.struck = False
        yield self.until(lambda: self.struck, seconds)
        if not self.struck:
            who = random.choice(self.friends)
            x, y = who.x, who.y
            yield who.toss(MIDDLE, 152, 0.5, 60)
            self.strike(MIDDLE)
            yield who.toss(x, y, 0.5, 60)
        yield 0.05

    def strike(self, x):
        """Somebody came down on the head."""
        self.struck = True
        self.freeze(0.08)
        self.shake(8, 0.35)
        self.sound("break")
        self.sound("fall")
        self.burst("dust", (x, 150), 14)
        self.burst("sparks", (MIDDLE, 200), 8)

    def add_prime(self, n):
        side = 1 if self.runner.x > MIDDLE else -1
        small = Stone(n, MIDDLE + 30 * side, 140, 150 * side, -240)
        small.known = True
        self.add(small, self.whole)

    def send_waves(self):
        """The floor shakes so much that its slabs jump up, one after the other, away from the head on both sides."""
        for side in (-1, 1):
            self.waves.append([side, 118, 0])          # which way, how far it is, and how far the last splash was
        self.sound("grind")

    def forehead(self, x):
        """How high the top of the head is there, or the floor when it's not under him."""
        far = abs(x - MIDDLE)
        return 150 if far < 92 else 150 + (far - 92) * 3 if far < 128 else FLOOR

    def on_the_head(self, dt):
        him, top = self.runner, self.forehead(self.runner.x)
        self.rocks -= self.rocks * 1.8 * dt
        tilt = self.rocks * math.sin(self.time * 9)
        for part, side in zip(self.head + self.eyes, (-1, 1, -1, 1)):
            part.angle, part.x = tilt + side * self.crack * 0.12, MIDDLE + side * self.crack / 2
        self.crown.x = MIDDLE + 205 * math.sin(math.radians(tilt))
        self.crown.z, self.crown.angle = self.crown.y - SUNK + 205 * math.cos(math.radians(tilt)), tilt
        if self.steady and top < FLOOR and him.y < top + 30:
            him.floor = top
        else:
            him.floor = FLOOR
            self.ready = self.ready or him.ground
            if top < FLOOR and him.vy > 0 and top <= him.y < top + 60:
                # it throws him off to the side he came from
                side = 1 if him.x > MIDDLE or him.x == MIDDLE and him.vx < 0 else -1
                him.bounce(False, 430)
                him.vx, him.flung = 330 * side, 0.62
                if self.ready:
                    self.ready = False
                    self.strike(him.x)
            elif top < FLOOR and him.y > top + 34:
                him.x = MIDDLE + (128 if him.x > MIDDLE else -128)
        for wave in self.waves[:]:
            wave[1] += 240 * dt
            side, far, last = wave
            if far > last + 30:
                # one slab after the other jumps up
                wave[2] = far
                slab = Actor("slab_%d" % random.randint(1, 3), MIDDLE + side * far, FLOOR + 8)
                slab.hop(26, 0.36)
                self.after(0.36, slab.remove)
                self.burst("dust", (slab.x, FLOOR), 2)
            if abs(MIDDLE + side * far - him.x) < 14 and him.y > FLOOR - 18 and him.safe <= 0 and him.down <= 0:
                him.trip(side)
                self.trips += 1
                self.sound("trip")
                self.splash(him.x, 14)
            if far > 340:
                self.waves.remove(wave)

    def together(self):
        """143 is the last one, and it takes all four of them."""
        self.steady = True
        self.task = "Everybody on the head!"
        self.friends[0].say("Everybody together!", 1.5)
        yield 0.5
        for friend, x in zip(self.friends, (MIDDLE - 78, MIDDLE - 40, MIDDLE + 74)):
            friend.layer = None
            friend.toss(x, 150, 0.7, 90)
            self.sound("whoosh")
            yield 0.2
        yield 0.6
        yield self.until(lambda: self.runner.ground and self.runner.floor < FLOOR, 5)
        self.task = "Now all together: jump!"
        yield self.until(lambda: self.runner.vy < -300 and self.runner.y < 160, 3.5)
        him = self.runner
        if him.ground:
            him.jump()
        for friend in self.friends:
            friend.jump(74, 0.8)
        self.slow(0.9, speed=0.35)
        yield 0.75
        self.strike(MIDDLE)
        self.shake(12, 0.7)

    def out_of_here(self):
        """It falls apart, and all four run into the light with everything he got.

        These last primes are from the whole team, so they don't give him points.
        """
        self.crown.remove()
        self.steady, self.runner.floor = False, FLOOR
        self.whole.mine = list(self.whole.all)
        for stone in self.stones[:]:
            self.take(stone)
            self.flying.append([stone, 0, stone.x, stone.y])
            self.mine.append(stone.n)
        for half, side in zip(self.head + self.eyes, (-1, 1, -1, 1)):
            half.turn(62 * side, 1.1)
            half.glide(MIDDLE + 90 * side, half.y, 1.1)
            self.run(self.sinks(half))
        for n, side in ((11, -1), (13, 1)):
            self.mine.append(n)
            self.float(str(n), (MIDDLE + 60 * side, 130), "good")
        self.task = None
        self.splash(MIDDLE, 70)
        self.splash(MIDDLE, 40)
        self.sound("splash_big")
        for friend in self.friends:
            friend.glide(friend.x, FLOOR, 0.35)
        yield self.until(lambda: self.runner.ground and self.runner.down <= 0, 1)
        self.leaving, self.thor.z, self.thor.picture, self.thor.joint, self.thor.angle = True, 0, "thor", "bottom", 0
        self.thor.y = FLOOR
        self.run(self.numbers_fly())
        yield 0.7
        for n, one in enumerate(self.friends):
            one.glide(MIDDLE - 36 + 24 * n, FLOOR - 26, 1.3)
        for one in self.friends + [self.thor]:
            one.grow(0.6, 1.5)
            one.tint = "#6a4a44"                       # against the light they're only dark shapes
        self.thor.go_to(MIDDLE + 40, FLOOR - 26)
        yield 1.6
        self.best("broken in a row", self.longest)
        self.finish("Broken down!", "30,030 is 2 x 3 x 5 x 7 x 11 x 13, the first six primes.", "You got %s with %s." % (counted(self.score, "point"), counted(len(self.mine), "prime")))

    def sinks(self, half):
        for n in range(66):
            half.z -= 60 / 66
            yield

    def numbers_fly(self):
        """Every prime he got comes up out of the water and flies out through the gate."""
        for n in self.mine[-14:]:
            stone = Stone(n, random.randint(70, 570), FLOOR - 20, 0, 0)
            stone.known = True
            self.add(stone, self.whole)
            self.stones.remove(stone)
            stone.ball.layer, stone.ball.shadow, stone.ball.y, stone.ball.z = "air", False, stone.y, 0
            stone.ball.toss(MIDDLE + random.randint(-30, 30), 130 + random.randint(-20, 40), 0.9, 60)
            stone.ball.grow(0.2, 0.9)
            self.after(0.9, stone.ball.remove)
            yield 0.08

    def demo(self):
        """Jumps on the first three numbers and grabs what comes out of them."""
        yield 1.2
        while True:
            him, breaks = self.runner, [s for s in self.stones if not s.prime]
            prey = min(breaks or self.stones, key=lambda s: abs(s.x - him.x)) if self.stones else None
            if prey is None or him.down > 0:
                yield 0.1
                continue
            far = prey.x - him.x
            if not prey.prime and him.ground and abs(far) < 130:
                self.wants = 0.14
            if abs(far) > 12:
                yield self.hold("right" if far > 0 else "left", min(0.16, abs(far) / 235))
            else:
                yield 0.05
