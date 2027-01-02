"""The last part of AP Research. Three people ask him about his paper, and his answers hang in the air as lanterns."""
import math
import random

from minigame import Actor, Box, clamp, crowd, pictures, shuffled

from library import GRADES, NUMBERS, QUESTIONS
from shelves import Shelves

pictures("lie_thor.png", 92, 58, "lie_1 lie_2 lie_3 lie_4")
for file, wide, high in (("shade_1", 297, 342), ("shade_2", 312, 348), ("shade_3", 300, 342)):
    pictures(file + ".png", wide, high, file, whole=True)

AREA = (34, 62, 606, 206)
ASKING = (244, 334, 424)                                # where the three sit, and their candle stands left of them
MIDDLE = (334, 86)                                      # the heart of the shadow
ENOUGH = 6                                              # with fewer answers somebody in the front row puts a hand up
HANDS = ((210, "boy-green-hoodie", "Ask me, too!"), (430, "girl-black-headscarf", "Me, too!"), (120, "girl-blue-rain-jacket", "And me!"),
         (520, "girl-red-braids", "I have an answer!"), (298, "woman-blue-wrap", "Me!"))    # whose arm has the skin and the sleeve of the back next to it

# where a lantern can hang: left and right of the three, never behind them, and so far from each other that you can read every number
SPOTS = [(x, y) for x, rows in ((48, (68, 112, 156)), (84, (90, 134, 178)), (120, (68, 112, 156)), (158, (86,)),
                                (478, (84,)), (512, (68, 112, 156)), (548, (90, 134, 178)), (584, (68, 112, 156))) for y in rows]
MORE = [(48, 200), (120, 200), (512, 200), (548, 46), (84, 46)]                     # and for somebody who asked more than twenty people


class Defend(Shelves):
    def start(self):
        super().start()
        self.lamps, self.ring, self.right_ones, self.hands, self.goal_now, self.knew = [], [], [], [], None, 0
        self.burns, self.stunned, self.touched, self.glider = 0, 0, {}, None

    def plane_comes(self):
        thor = self.thor
        self.glider = Actor("plane", self.x, 268, z=268 - self.y, joint="middle", shadow=False, shines=80)
        thor.picture, thor.joint, thor.flip = "lie_4", "middle", False

    def hall(self):
        """The big quiet hall before sunrise. All his lanterns hang in the air."""
        self.part = "sits down"
        black = Box(320, 340, 760, 420, "#07060c", layer="screen", alpha=0)
        for k in range(14):
            black.alpha = (k + 1) / 14
            yield
        for one in self.tiles + self.floor + self.cases + self.pages + self.lights_up + [self.flash]:
            one.remove()
        self.tiles, self.floor, self.cases, self.pages, self.lights_up = [], [], [], [], []
        self.camera = 0
        self.darkness = 0.5
        self.call("Three people ask about your paper", "your lanterns are the answers")
        self.cancel(self.rains)
        self.place = self.ground("great_hall")
        self.bench = Actor("bench", 320, 262, shadow=False)
        self.three = [Actor("asks_%d" % (i + 1), x, 250 + i, z=250 + i - 217, shadow=False, shines=44, hovers=1) for i, x in enumerate(ASKING)]
        self.candle = Actor("big_candle", 174, 256, z=30, shadow=False, shines=70, alpha=0)
        self.heap = Actor("heap", 590, 264, shadow=False, shines=20)
        self.shadow = Actor("shade_1", MIDDLE[0], -60, layer="floor", z=-60 - 236, shadow=False, alpha=0, scale=0.5)
        self.warm = Actor("glow_hall", 320, -70, layer="floor", z=-70 - 330, alpha=0, shadow=False)
        self.heart = Actor(None, MIDDLE[0], 268, z=268 - MIDDLE[1])
        self.mark = Actor(None, 320, 268)
        self.fans = crowd("hall", colors="mixed")
        self.x, self.y = 334, 200                        # low, so nobody's face is behind him
        self.glider.x, self.glider.y, self.glider.z, self.glider.angle = 334, 268, 68, 0
        self.glider.scale = 0.72 + 0.28 * self.saved / 20    # a paper with 5 pages is a small plane
        self.hang_up()
        self.flies(0)
        for k in range(14):
            black.alpha = 1 - (k + 1) / 14
            yield
        black.remove()
        yield from self.hands_up()

    def hang_up(self):
        """Every answer he got hangs in the air, and not a single one more."""
        self.free = MORE + shuffled(SPOTS)               # the next free spot is always the last one
        for one in self.wall:
            self.hang(one.grade, one.said)

    def hang(self, grade, said):
        x, y = self.free.pop() if self.free else (random.choice(SPOTS))
        x, y = x + random.uniform(-3, 3), y + random.uniform(-3, 3)
        lamp = Actor(("lamp_" if said else "dark_") + NUMBERS[grade], x, 240, z=240 - y - 32, shadow=False, shines=40 if said else 8,
                     grade=grade, said=said, home=(x, y), n=random.uniform(0, 6), taken=False, down=False)
        self.lamps.append(lamp)
        return lamp

    def hands_up(self):
        """Fewer than six answers aren't enough for a paper, so the three ask if somebody else wants to say something. Whoever does puts a hand up,
        sends a lantern up to the others and counts like everybody else."""
        few = ENOUGH - len(self.lamps)
        if few <= 0 and self.no:
            return
        self.part = "listens"
        many = len(self.lamps)
        self.call("%s so far" % ("Only one answer" if many == 1 else "Only %d answers" % many), "a paper needs more than that")
        self.three[0].say("Only %s? Who else wants to say something?" % ("one answer" if many == 1 else "%d answers" % many), 2.2)
        yield 1.3
        arms = []
        for i in range(max(1, few)):
            x, who, says = HANDS[i % len(HANDS)]
            grade = min(range(4), key=lambda g: (self.asked[g], random.random()))
            said = random.random() * 100 < QUESTIONS[self.question][2][grade]
            if i == max(1, few) - 1 and not self.no:
                said = False
            arm = Actor("arm_" + who, x, 300, z=300 - 284, joint=(6, 17), angle=-90, scale=0.3, layer="screen", shadow=False, lit=True)    # behind the front row, and as bright
            arm.grow(1, 0.15)
            arms.append(arm)
            self.sound("whoosh")
            mouth = Actor(None, x, 440, z=440 - 206, shines=36)
            mouth.say(says, 1.3)
            arms.append(mouth)
            yield 0.35
            self.asked[grade] += 1
            self.yes, self.no = self.yes + said, self.no + (not said)
            lamp = self.hang(grade, said)                # it starts in the hand and finds its place among the others
            lamp.x, lamp.z = x, lamp.y - 214
            lamp.pop(1.3)
            self.float("Yes" if said else "No", (x + 70, 206), "good" if said else "plain")
            self.sound("lamp")
            self.call("Now it's %d answers" % len(self.lamps), "everybody counts")
            yield 0.3
        yield 0.7
        for one in arms:
            one.remove()

    # ---- the questions

    def defending(self):
        yield from self.hall()
        have = [sum(1 for q in self.lamps if q.grade == n) for n in range(4)]
        most = [n for n in range(4) if have[n] == max(have)]
        some = [n for n in range(4) if have[n] and most != [n]] or most      # the last one asks about the biggest one already
        few = min(some, key=lambda n: (abs(have[n] - 3), n))
        asks = [("Who did you ask in %s grade?" % GRADES[few], "Fly to every lantern with a %s" % NUMBERS[few], [q for q in self.lamps if q.grade == few], "So not only your friends. Good.", 0),
                ("Who said no?", "Fly to %s" % ("the dark lantern" if sum(not q.said for q in self.lamps) == 1 else "every dark lantern"), [q for q in self.lamps if not q.said], "You show those too. Good.", 1),
                self.biggest(most, few) + ("You know your own numbers.", 2)]
        self.thor.picture = "lie_4"
        for i, (text, job, right, praise, hands) in enumerate(asks):
            self.job = job
            yield from self.one_asks(i, text, right, praise, hands)
        yield from self.last_question()

    def biggest(self, most, few):
        """The third question. When two grades are the same there is no biggest one, so then they ask who said yes in one of them."""
        if len(most) == 1:
            return "Which grade did you ask the most?", "Fly to the grade you asked the most", [q for q in self.lamps if q.grade == most[0]]
        yes = [[q for q in self.lamps if q.said and q.grade == n] for n in range(4)]
        n = max(range(4), key=lambda g: (len(yes[g]) > 0, g != few, len(yes[g])))
        if yes[n]:
            return "Who said yes in %s grade?" % GRADES[n], "Fly to every bright lantern with a %s" % NUMBERS[n], yes[n]
        n = next(g for g in most if g != few)
        return "Who did you ask in %s grade?" % GRADES[n], "Fly to every lantern with a %s" % NUMBERS[n], [q for q in self.lamps if q.grade == n]

    def one_asks(self, i, text, right, praise, hands):
        """One of them lights a candle, and a shadow as big as the hall stands up behind them. It's only a nice person, but that's how it feels."""
        who = self.three[i]
        self.right_ones, self.ring, self.goal_now = right, [], text
        for lamp in self.lamps:
            lamp.taken, lamp.down = False, False
        self.shadow.picture, self.shadow.scale, self.shadow.alpha = "shade_%d" % (i + 1), 0.4, 0
        self.candle.z, self.candle.alpha = 30, 1
        for one in self.three:
            one.shines = 66 if one is who else 34
            one.hush()
        self.sound("burner")
        who.hop(8, 0.25)
        who.say(text, 3)
        self.hands = [Actor("shadow_hand", 0, 238, joint="left", flip=h == 1, shadow=False, alpha=0, n=h) for h in range(hands)]
        self.burns = self.whole = min(17, 8 + 1.5 * len(right) + hands) + (2 if i == 0 else -1.5) + 2 * self.lost_rounds
        self.t0 = 0
        self.part = "flies"
        self.first, self.shown, self.idle = i == 0, None, 0
        self.stands_out(right if i == 1 else [])
        yield self.until(lambda: self.goal_now is None or self.burns <= 0)
        self.point()
        self.tip.show()
        self.call(None)
        self.heart.shines = 0
        for hand in self.hands:
            hand.remove()
        self.hands = []
        if self.goal_now is None:
            self.knew += 1
            self.good((334, 226), 50 + 5 * int(self.burns))     # on the table, because over them is what they say
            who.say(praise, 2)
        else:
            self.out_of_reach(3)                       # one answer he didn't know is one too many
            self.sound("pen")
            who.say("Hm. Let's go on.", 1.6)
            self.goal_now = None
        self.part = "listens"
        self.run(self.sinks())
        self.stands_out([])
        for lamp in self.lamps:
            lamp.taken = lamp.down = False
        self.ring = []
        self.candle.alpha = 0
        yield 1.7

    def stands_out(self, dark):
        """An old dark lantern is hard to see on a dark wall, so while they ask about those, all the others are pale."""
        self.dark = dark
        for lamp in self.lamps:
            lamp.alpha = 0.35 if dark and lamp not in dark else 1
            lamp.scale = 1.3 if lamp in dark else 1
            lamp.shines = 46 if lamp in dark else 6 if dark else 40 if lamp.said else 8

    def sinks(self):
        for k in range(16):
            self.shadow.alpha = max(0, self.shadow.alpha - 0.07)
            yield

    def flies(self, dt):
        """The plane goes where the arrows or the mouse say, and the lanterns he took circle around him."""
        plane, thor = self.glider, self.thor
        fast = 285 if self.saved >= 16 else 230
        was = plane.x
        if dt and self.part in ("flies", "dark"):
            tx, ty = self.arrows
            if self.mouse_down or self.mouse is not None and self.mouse_moved and not (tx or ty):
                dx, dy = self.mouse[0] - self.x, self.mouse[1] - self.y
                far = math.sqrt(dx * dx + dy * dy)
                tx, ty = (dx / far, dy / far) if far > 7 else (0, 0)
            elif tx and ty:
                tx, ty = tx * 0.71, ty * 0.71
            v = fast if self.stunned <= 0 else 0
            self.stunned -= dt
            k = min(1, dt * 9)
            self.sx += (tx * v - self.sx) * k
            self.sy += (ty * v - self.sy) * k
            low = 240 if self.part == "dark" else AREA[3]
            self.x, self.y = clamp(self.x + self.sx * dt, AREA[0], AREA[2]), clamp(self.y + self.sy * dt, AREA[1], low)
        plane.x, plane.z = self.x, 268 - self.y - 2 * math.sin(self.age * 3)
        if abs(self.sx) > 30:
            plane.flip = self.sx < 0
        side = -1 if plane.flip else 1
        plane.angle = clamp(self.sy / 9, -24, 24) * side
        thor.flip, thor.angle = plane.flip, plane.angle
        thor.x, thor.y, thor.z = self.x - 8 * side, 270, 270 - self.y + 14 - 2 * math.sin(self.age * 3)
        thor.picture = "lie_4" if self.age % 0.6 < 0.3 else "lie_3"
        for lamp in self.lamps:
            if lamp in self.ring:
                a = self.age * 2.2 + 6.283 * self.ring.index(lamp) / max(1, len(self.ring))
                gx, gy = self.x + 66 * math.cos(a), self.y + 42 * math.sin(a)
                lamp.y = 272 if math.sin(a) > 0 else 264
            else:
                gx, gy = lamp.home[0] + 6 * math.cos(self.age * 1.05 + lamp.n), lamp.home[1] + 6 * math.sin(self.age * 1.05 + lamp.n)
                if lamp.down:
                    gy = 262
                lamp.y = 240
            k = min(1, dt * (9 if lamp in self.ring else 5))
            lamp.x += (gx - lamp.x) * k
            z = lamp.y - gy - 32
            lamp.z += (z - lamp.z) * k

    sx = sy = 0

    def asked_now(self, dt):
        """The candle burns down, the shadow grows, and what he touches is right or wrong."""
        self.burns -= dt
        self.t0 += dt
        k = 1 - max(0, self.burns) / self.whole
        self.shadow.alpha += (0.92 - self.shadow.alpha) * min(1, dt * 4)
        self.shadow.scale = 0.45 + 0.4 * k
        self.candle.z = 30 - 44 * k
        self.warm.alpha = 0.9 * min(1, self.t0)
        for lamp in self.lamps:
            if lamp in self.ring or lamp.down:
                continue
            far = math.sqrt((lamp.home[0] - self.x) ** 2 + (lamp.home[1] - self.y) ** 2)
            if lamp in self.right_ones and far < 32:
                self.ring.append(lamp)
                self.good(lamp, 10)
            elif lamp not in self.right_ones and far < 19 and self.age - self.touched.get(lamp._id, -9) > 1.2:
                self.touched[lamp._id] = self.age
                self.loses(lamp)
        wrong = [q for q in self.lamps if q not in self.right_ones and not q.down]
        if self.t0 > 4.5 and wrong and self.t0 > 4.5 + 0.45 * (len(self.lamps) - len(self.right_ones) - len(wrong)):
            wrong[0].down = True                         # the listeners help and take the wrong ones back down
            self.sound("mark")
        if len(self.ring) >= len(self.right_ones):
            if not self.heading:
                self.heading = True
                self.call("Now fly through the big shadow")
                self.point(self.heart)
                self.heart.shines, self.shown = 110, self.heart
                self.sound("page")
            if (self.x - MIDDLE[0]) ** 2 + ((self.y - MIDDLE[1]) * 1.2) ** 2 < 74 ** 2:
                self.tears()
        else:
            if self.heading:                             # a hand took one away from him again
                self.heading, self.shown, self.heart.shines = False, None, 0
                self.point()
            # the first time an arrow shows him where, also to the first dark one, and later when half of the candle is gone
            if self.first or self.dark and not self.ring or k > 0.5 - 0.2 * self.lost_rounds:
                left = [q for q in self.right_ones if q not in self.ring]
                next_one = min(left, key=lambda q: (q.home[0] - self.x) ** 2 + (q.home[1] - self.y) ** 2)
                if next_one is not self.shown:
                    self.shown = next_one
                    self.point(self.mark)
            elif self.shown:
                self.shown = None
                self.point()
            if self.shown:                                   # the tip of the arrow touches it, or it could mean the one above
                self.mark.x, self.mark.z = self.shown.x, 268 - (self.shown.y - self.shown.z - 32 - 18 * self.shown.scale)
            many = len(self.right_ones)
            self.call(self.job, "%d of %d" % (len(self.ring), many))
        for one in self.three:                           # the job is on the sign too, so after a moment the question doesn't hang on his face
            if one.bubble and self.t0 > 1.6 and self.y < 125 and abs(one.x - self.x) < 90:
                one.hush()
        self.idle = self.idle + dt if abs(self.sx) + abs(self.sy) < 20 else 0
        if self.goal_now and self.shown and (self.first and not self.ring or self.idle > 2.5):
            self.leads_to(self.shown)
        else:
            self.tip.show()
        for hand in self.hands:
            self.reaches(hand)

    heading = first = False
    dark = ()
    job, idle = "", 0

    def leads_to(self, thing):
        """The arrow key that brings him closer. Whoever stands still gets it again."""
        x, y = MIDDLE if thing is self.heart else getattr(thing, "home", (580, 214))
        dx, dy = x - self.x, y - self.y
        self.tip.who, self.tip.aside = self.thor, (0, 67 if self.y < 120 or abs(self.x - 334) < 150 else 0)     # under him at the top, because there is the sign, and in front of the three faces
        self.tip.show(("right" if dx > 0 else "left") if abs(dx) > abs(dy) else "down" if dy > 0 else "up", "Fly")
        for one in self.three:                           # the question is on the sign too, and here it would cover the key
            if one.bubble and self.y < 125 and abs(one.x - self.x) < 150:
                one.hush()

    def loses(self, thing):
        self.stunned = 0.28
        self.sx, self.sy = (self.x - thing.x) * 5, (self.y - (thing.y - thing.z)) * 4
        self.bad(self.thor)
        self.sound("metal")
        thing.wiggle()
        if self.ring:
            self.ring.pop()

    def reaches(self, hand):
        """A long shadow arm comes off the wall."""
        h, t = hand.n, self.t0
        x, y = 320 + (250 if h else -250) * math.cos(t * 0.9 + h * 2), 112 + 52 * math.sin(t * 1.3 + h)
        root = (680, 120) if h else (-40, 120)
        hand.alpha = min(0.9, t)
        hand.angle = math.degrees(math.atan2(y - root[1], (x - root[0]) * (-1 if h else 1))) * (-1 if h else 1)
        hand.x, hand.z = x + (190 if h else -190), 238 - y       # behind the lanterns, so it never covers one
        if (x - self.x) ** 2 + (y - self.y) ** 2 < 28 ** 2 and self.age - self.touched.get("hand%d" % h, -9) > 1.5:
            self.touched["hand%d" % h] = self.age
            self.stunned = 0.4
            self.bad(self.thor, "It got one!" if self.ring else None)
            self.ring = self.ring[:-1]
            self.sound("wrong")
            self.shake(4, 0.2)

    def tears(self):
        """With all his lights right through the middle of it."""
        self.goal_now, self.heading = None, False
        self.freeze(0.12)
        self.shake(6, 0.3)
        self.sound("rip")
        self.sound("win")
        self.burst("sparks", MIDDLE, 24)
        self.burst("smoke", MIDDLE, 14)
        self.shadow.alpha = 0.2

    # ---- and what went wrong

    def last_question(self):
        """They blow out the candles. No lantern is the answer to this one."""
        yield 0.3
        self.part = "dark"
        self.goal_now = "last"
        self.sound("blow")
        self.darkness = 0.9
        self.warm.alpha = 0
        for lamp in self.lamps:
            lamp.shines = 14
            lamp.alpha = 0.35
        for one in self.three:
            one.shines = 0
        self.glider.shines = 58
        big = [Actor("shade_%d" % (i + 1), x, -50, layer="floor", z=-50 - 250, shadow=False, alpha=0, scale=0.9) for i, x in enumerate((170, 320, 470))]
        for k in range(20):
            for one in big:
                one.alpha = 0.95 * (k + 1) / 20
            yield
        self.three[1].say("And what went wrong?", None)
        self.call("Fly to the page on the pile of books", "they want to know what went wrong")
        self.recipe = Actor("cookie_page", 588, 266, z=52, shadow=False, shines=46, hovers=3, swings=8)
        self.point(self.recipe)
        t, late = 0, False
        while abs(self.x - 580) + abs(self.y - 214) > 52:
            t += self.dt
            if t > 1.5:
                self.leads_to(self.recipe)
            if t > 10:
                late = True
                self.out_of_reach(3)
                self.x += (580 - self.x) * 0.06
                self.y += (214 - self.y) * 0.06
            yield
        self.point()
        self.tip.show()
        self.call(None)
        self.part = "says it"
        self.three[1].hush()
        self.sound("crash")
        self.shake(6, 0.4)
        self.burst("dust", (560, 250), 14)
        self.recipe.fly_into(self.thor, 0.3)
        what = "page 12 is a cookie recipe." if self.cookies else "%d pages are gone." % (20 - self.saved) if self.saved < 20 else "it nearly got me."
        self.thor.say("The window was open, the shelves fell over, and " + what, 3.4)
        yield 2.9
        for one in self.three:
            one.hop(12, 0.3)
        self.darkness = 0.4
        for one in self.three:
            one.shines = 56
        self.cheer(self.fans, 1.6)
        self.three[0].say("Finally somebody tells us.", 2.4)
        if not late:
            self.knew += 1
            self.good(self.thor, 50)
        if self.knew >= 4:
            self.earn(3)
        for k in range(40):                              # and the big shadow is as small as a mouse and runs away
            for one in big:
                one.scale *= 0.93
                one.z -= 3
                one.x += 4
            yield
        for one in big:
            one.remove()
        yield 0.8

    # ---- out into the morning

    def morning(self):
        """Everybody lets go of their lantern at once, and he flies up through the tower with them and out of the window."""
        self.part = "goes up"
        self.goal_now = None
        self.call("Your paper is done!", "%d people answered your question" % sum(self.asked))
        sky = self.ground("sky")
        sky.y, sky.z = -101, -443
        tower = self.ground("tower")
        tower.z = -442 + 384
        for lamp in self.lamps:
            lamp.shines, lamp.alpha = 40, 1
        self.darkness = 0.15
        for shade in (self.warm, self.shadow):
            shade.alpha = 0
        things, down = [self.bench, self.candle, self.heap] + self.three, 0
        self.sound("flock")
        for k in range(330):
            step = min(3.2, 0.04 * k) if k < 125 else 3.2 * max(0, (384 - down) / 90) if 384 - down < 90 else 3.2
            step = min(step, 384 - down)
            down += step
            for one in things + [self.place, tower]:
                one.z -= step
            self.fans.y += step
            self.x += (320 - self.x) * 0.03
            self.y += (138 - self.y) * 0.03
            for lamp in self.lamps:                      # everybody's light comes along
                a = self.age * 1.1 + lamp.n * 3
                lamp.home = (320 + (110 + 26 * lamp.n) * math.cos(a), 140 + (50 + 9 * lamp.n) * math.sin(a))
            if k > 200 and 384 - down < 1.5:
                break
            yield
        self.sound("teeth_open")                         # and out he goes
        self.burst("sparks", (320, 130), 20)
        self.darkness = 0
        for k in range(26):
            tower.alpha = 1 - (k + 1) / 26
            yield
        self.sound("win")
        self.burst("confetti", (320, 100), 24)
        for k in range(100):
            self.x += 0.5
            self.y -= 0.3
            yield
