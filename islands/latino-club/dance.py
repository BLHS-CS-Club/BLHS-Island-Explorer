"""The last year. It's dark on the plaza, he has the only light, and everybody he walks past gets in line behind him."""
import math
import random

from minigame import Actor, Game, KeyPlate, Words, clamp, people, pictures, shuffled

from giants import Puppet, fade

STEP, GAP = 3, 8                                       # he leaves a spot every 3 pixels, and there are 8 of them between two people
X, Y = 688, 200                                        # the tree, right where the two pictures of the plaza meet
BENCH, WIDE, TALL = 205, 88, 38                        # the stone bench around it. its foot is a bit lower than the trunk
LEFT, TOP, RIGHT, BOTTOM = 34, 146, 1342, 290         # any higher and his head is behind the line on top
WHO = ("girl-curls boy-green-hoodie girl-braids boy-red-hair girl-headscarf boy-teal-sweater girl-red-braids boy-knit-hat girl-goggles boy-gray-jersey "
       "girl-blond-curls boy-backpack boy-letterman girl-black-headscarf boy-sweater boy-teal-shirt boy-black-hoodie girl-blue-rain-jacket boy-hoodie "
       "boy-blond-letterman girl-rain-jacket boy-teal-hat")
people(WHO + " judge-woman judge-man judge-woman-green judge-man-gray sister cousin friend brother")
# the little ones, six of them, four pictures for every way they walk
pictures("littles.png", 28, 42, " ".join("little%d%s%d" % (i, way, n) for i in range(6) for way in "ewsn" for n in range(4)), whole=True)
pictures("fireworks.png", 96, 96, " ".join("rocket%d%d" % (color, n) for color in range(3) for n in range(8)), whole=True)
pictures("hostess.png", 48, 66, "hostess", turns=True)
FAMILY = "judge-woman cousin judge-man friend judge-woman-green brother"
# the other lines: when they come, who's in them, how fast they walk, and what the line on top says
LINES = [(22, "kids", 122), (44, "seniors", 100), (66, "families", 70)]
FRONT = 228                                            # a giant is so tall that it never goes further back than this
STREET = (636, 740, 348, 1028, 230, 1146, 101, 1275)   # where the lamps stand in front of the houses, the ones in the middle first
NAMES = {"kids": "The little kids have their own line!", "seniors": "That's your class over there!", "families": "Here come the families!"}


def outside(x, y, much=1):
    """Not on the bench around the tree."""
    return ((x - X) / WIDE) ** 2 + ((y - BENCH) / TALL) ** 2 > much


def around_it(x, y):
    """Along the bench instead of over it."""
    if outside(x, y):
        return x, y
    a = math.atan2((y - BENCH) / TALL, (x - X) / WIDE)
    return X + math.cos(a) * WIDE * 1.02, BENCH + math.sin(a) * TALL * 1.02


def in_front(x, y):
    """Where a giant walks. Further back the top of the picture cuts its head off, and it goes around the bench on our side."""
    k = (x - X) / WIDE
    return max(y, FRONT, BENCH + TALL * 1.02 * math.sqrt(1 - k * k) if -1 < k < 1 else 0)


class Little(Actor):
    """One of the kids from the elementary schools."""

    def __init__(self, n, x, y, **how):
        self.n, self.walked, self.way = n, 0, "s"
        super().__init__("little%ds0" % n, x, y, **how)

    def moved(self, dx, dy):
        self.walked += abs(dx) + abs(dy)
        if abs(dx) + abs(dy) > 0.2:
            self.way = ("e" if dx > 0 else "w") if abs(dx) > abs(dy) * 0.7 else "s" if dy > 0 else "n"
        self.picture = "little%d%s%d" % (self.n, self.way, int(self.walked / 9) % 4)


class Chain:
    """Somebody walks in front, and everybody else goes exactly where that one went."""

    def __init__(self, first, way, speed, turn=4.6, gap=GAP):
        self.first, self.way, self.speed, self.turn, self.gap, self.people = first, way, speed, turn, gap, []
        self.tail = None                               # a giant that has to skip along at the very end
        c, s = math.cos(way) * STEP, math.sin(way) * STEP
        self.path = [(first.x - c * i, first.y - s * i, 0) for i in range(14 * gap, -1, -1)]

    def go(self, want, dt, k=1):
        off = (want - self.way + math.pi) % (2 * math.pi) - math.pi
        self.way += clamp(off, -self.turn * dt, self.turn * dt)
        one, far = self.first, self.speed * k * dt
        x, y = around_it(one.x + math.cos(self.way) * far, one.y + math.sin(self.way) * far * 0.8)
        one.x, one.y = clamp(x, LEFT, RIGHT), clamp(y, TOP, BOTTOM)
        if isinstance(one, Puppet):
            one.y = in_front(one.x, one.y)
        last = self.path[-1]
        if abs(one.x - last[0]) + abs(one.y - last[1]) >= STEP:
            self.path.append((one.x, one.y, one.z))
            keep = (len(self.people) + 3) * self.gap
            if len(self.path) > keep + 300:
                self.path = self.path[-keep:]

    def trail(self, dt, beat, k=1):
        """Everybody runs to their own spot in the line, and hops along on it."""
        path, end, far = self.path, len(self.path) - 1, 330 * k * dt
        for i, one in enumerate(self.people + [self.tail] if self.tail else self.people):
            x, y, z = path[max(0, end - (i + 1) * self.gap)]
            if one is self.tail:
                y = in_front(one.x, y)
            dx, dy = clamp(x - one.x, -far, far), clamp(y - one.y, -far, far)
            one.x, one.y = one.x + dx, one.y + dy
            one.z = z + abs(math.sin(beat - i * 0.5)) * 3
            if isinstance(one, Little):
                one.moved(dx, dy)
            elif isinstance(one, Puppet):
                one.sways(beat)

    def hit(self, x, y, many=99, a=15, b=11):
        for one in self.people[:many]:
            if abs(one.x - x) < a and abs(one.y - y) < b:
                return one


class Dance(Game):
    title = "The Long Line"
    how = "People you walk past get in line behind you. Catch the first one of another line, and they all come with you. Your longest line counts."
    controls = [("arrows", "walk"), ("space", "run, but not for long"), ("mouse", "he walks to it, hold the button to run")]
    arrows_by = "mouse"
    backs = [("square", -42, 1)]
    bounds = (0, 120, 1376, 292)
    darkness = 0.7
    sounds_like = "plaza"
    moves = ["petals"]
    goals = (14, 44, 60)                               # there are 64 people altogether
    says = "Get everybody into your line!"

    def start(self):
        self.warned, self.missed, self.all_in = 0, 0, False
        Actor("tree", X, Y, z=-45, shadow=False)       # whoever is further back walks behind it
        for i, side in enumerate((-196, 196, 0)):      # its branches hang over the whole middle of the plaza
            Actor("crown", X + side, Y - 3 + i, z=Y - (44, 48, 62)[i], flip=i == 1, shadow=False)
        self.thor = Actor("thor", 480, 250, shines=130)
        self.mine = Chain(self.thor, 0, 108)
        self.want, self.others, self.waiting, self.loose, self.ring, self.steps = 0, [], [], [], None, 0
        # over his head: the way to the first one, then what just went wrong, or where he is in a long line
        self.tip = KeyPlate("right", "Walk to her", self.thor, 0, -18)
        self.aside = KeyPlate("right", "This way", x=560, y=170)       # at the edge, when the one he has to catch is out of the picture
        self.aside.show()
        self.sign = Words("", self.thor.x, 0, size=2, plate=True, layer="air", alpha=0)
        self.told_him, self.pressed, self.sits = -1, -9, 0
        self.by_mouse, self.safe, self.tired, self.party, self.most = False, 0, 0, 1, 0
        self.todo, self.coming, self.awake = shuffled(WHO.split()), 38, 0
        # twelve lanterns are enough, because only the ones you can see are there. each one has its light on the wet stones
        self.lamps = [Actor("hand-lantern", -200, 0, joint="top", swings=5, shadow=False) for _ in range(12)]
        self.glows = [Actor("glow", -200, 0, layer="floor", alpha=0.6) for _ in range(12)]
        # the street lamps in the painting are out until enough people are there
        self.street = [Actor(None, x, 66) for x in STREET]
        self.follow(self.thor, 70)
        self.host = self.stand(604, 250, picture="hostess")
        for _ in range(7):
            self.more()

    def play(self):
        self.call("Walk past her", "She gets in line behind you")
        self.point(self.host)
        yield self.until(lambda: self.mine.people, 14)
        self.point()
        self.tip.show()
        self.clock = 90
        self.told()
        self.every((0.9 if len(self.mine.people) < 9 else 1.9), self.more)
        self.every(3.4, self.shouts)
        due = list(LINES)
        while self.clock > 0.02:
            t = 90 - self.clock
            if due and t > due[0][0]:
                self.comes(*due.pop(0)[1:])
            if self.party == 1 and 54 < t < 66:
                self.party = 1.35
                self.call("La hora loca!", "everybody's faster", 3)
                self.burst("confetti", (self.camera + 320, 90), 30)
                self.after(3, self.told)
            if t > 66:
                self.party = 1
            if self.clock > 4 and not (due or self.others or self.waiting or self.loose or self.coming):
                self.clock, self.all_in = 4, True      # nobody's left, so it doesn't have to go on
                self.sound("win")
                self.burst("confetti", (self.camera + 320, 90), 30)
                self.call("That's everybody!", "%d people" % len(self.mine.people))
            yield
        yield from self.around()

    def told(self):
        if self.all_in:
            return
        n = len(self.mine.people)
        self.says = self.catch() if self.others and n > 7 else Dance.says       # a short line looks for more people first
        self.call(self.says, "%d %s" % (n, "person" if n == 1 else "people"))

    def catch(self):
        """Who the arrow hangs over. The giant's so tall that you can't always see it, so it gets its name."""
        return "Catch the giant capybara!" if self.others[-1].who == "families" else "Catch the one with the arrow!"

    # ---- people

    def stand(self, x, y, walk=False, picture=None):
        if not self.todo:
            self.todo = shuffled(WHO.split())
        one = Actor(picture or self.todo.pop(0), x, y, face="south", swings=4, ready=not walk)
        self.waiting.append(one)
        if walk:
            one.alpha = 0
            fade(self, one, 1, 0.4)
            self.after(0.4, self.is_there, one)
        return one

    def is_there(self, one):
        one.ready = True

    def free(self, x, y, far=66):
        """Nobody and nothing is standing there."""
        close = [self.thor] + self.waiting + self.loose + [o for o in self.mine.people if abs(o.x - x) < 90]
        return outside(x, y, 1.4) and all(abs(o.x - x) + 1.5 * abs(o.y - y) > far for o in close)

    def more(self):
        if len(self.waiting) + len(self.loose) < 8 and self.coming and not self.ring:
            for _ in range(12):
                x, y = random.randint(LEFT + 20, RIGHT - 20), random.randint(TOP + 14, BOTTOM - 6)
                if self.free(x, y):
                    self.coming -= 1
                    return self.stand(x, y, True)

    def shouts(self):
        """Somebody who's standing in the dark tells him where."""
        far = [o for o in self.waiting if 150 < abs(o.x - self.thor.x) and 50 < o.x - self.camera < 590 and o.ready]
        if far and not self.ring:
            random.choice(far).say(random.choice(["Over here!", "I'm over here!", "Is that a light?", "Wait for me!"]), 1.6)

    def join(self, one):
        self.mine.people.append(one)
        one.swings = 0
        one.hop(12)
        n = len(self.mine.people)
        self.most = self.score = max(self.most, n)     # the longest line he ever had counts, so a star stays when somebody lets go
        self.sound("right")
        self.burst("sparks", one, 4)
        if n in (7, 16):
            one.say("Where are we going?", 1.6)
            self.after(1.7, self.mine.people[-2].say, "No idea!", 1.6)     # one after the other, they stand too close for two bubbles
        self.told()

    def lose(self, many, to=None):
        """The last ones let go. They either stand around or go with the others."""
        mine = self.mine.people
        many = min(many, max(0, len(mine) - 5))
        rest, self.mine.people = mine[len(mine) - many:], mine[:len(mine) - many]
        if to:
            to.people += rest
        else:
            for one in rest:
                one.z, one.swings, one.ready, one.alpha = 0, 4, False, 1
                self.loose.append(one)
                self.after(1.2, self.back, one)
        self.told()
        return many

    def back(self, one):
        if one in self.loose:
            self.loose.remove(one)
            self.waiting.append(one)
            one.ready = True

    # ---- the walk

    def update(self, dt):
        self.steps += dt * 5.4 * self.party
        if self.ring:
            return self.turn_round(dt)
        self.steer()
        k = self.party
        if (self.held("space") or self.mouse_down) and len(self.mine.people) > 4:
            k *= 1.4
            self.tired += dt
            if self.tired > 1.2:
                self.tired = 0
                if self.lose(1):
                    self.tell("Too fast for the last one!")
        self.safe -= dt
        self.awake = max(0, self.awake - dt)           # he only walks when somebody wants him to
        if self.awake:
            self.mine.go(self.want, dt, k)
        self.mine.trail(dt, self.steps, k)
        for one in list(self.waiting):
            if one.ready and abs(one.x - self.thor.x) < 30 and -26 < one.y - self.thor.y < 34:
                self.waiting.remove(one)
                self.join(one)
        for chain in list(self.others):
            self.wanders(chain, dt)
        self.lights()
        self.seen()

    def tell(self, text):
        """What just went wrong, big enough to read and right over his head."""
        self.sign.text, self.told_him, self.sits = text, self.time + 2.4, 0

    def arrow_over(self):
        """Where the tip of the gold arrow is, or None. It stays under the line on top."""
        if not self.others or len(self.mine.people) < 8:
            return None
        one = self.others[-1].first
        if isinstance(one, Puppet):
            x, y = one.head.x, one.head.y - 96
        else:
            x, y = one.x, one.y - one.z - (42 if isinstance(one, Little) else 66)
        return x, max(y, 112 if abs(x - self.camera - 320) < 140 else 46)

    def places(self, half, tip):
        """Where his sign can hang: over his head, left or right of the arrow, next to his head, over the arrow, or at his feet."""
        t = self.thor
        up, side, x = t.y - t.z - 72, half + 26, clamp(t.x, self.camera + half, self.camera + 640 - half)
        beside = [(tip[0] - side, up), (tip[0] + side, up)] if tip else [None, None]
        return [(x, up)] + beside + [(t.x + side, up + 40), (t.x - side, up + 40), (x, tip[1] - 48) if tip else None, (x, t.y + 32)]

    def readable(self, at, half, tip):
        """Nothing lies over a sign that hangs here, not the line on top and not the arrow."""
        if not at or abs(at[0] - self.thor.x) > half + 27 or not half <= at[0] - self.camera <= 640 - half:
            return False
        x, y = at
        if not 28 <= y <= 297 or y < 98 and abs(x - self.camera - 320) < half + 122:
            return False
        return not tip or abs(x - tip[0]) > half + 22 or y < tip[1] - 46 or y - 28 > tip[1]

    def hang_sign(self):
        """It stays where it is as long as you can read it there."""
        half, tip = len(self.sign.text) * 4.5 + 12, self.arrow_over()
        spots = self.places(half, tip)
        if not self.readable(spots[self.sits], half, tip):
            good = [i for i in range(7) if self.readable(spots[i], half, tip)]
            # of left and right of the arrow the one that's closer to him
            self.sits = 2 if good[:2] == [1, 2] and self.thor.x > tip[0] else good[0] if good else 0
        elif self.sits and self.sign.text == "You" and self.readable(spots[0], half + 20, tip):
            self.sits = 0
        self.sign.x, self.sign.y = spots[self.sits]

    def seen(self):
        """He's easy to find in a long line, and nobody stands in front of him or of the one he has to catch."""
        t, n = self.thor, len(self.mine.people)
        if self.time > self.told_him:
            self.sign.text = "You" if n > 9 else ""
        self.sign.alpha = 1 if self.sign.text else 0
        if self.sign.text:
            self.hang_sign()
        if not self.mine.people:
            dx, dy = self.host.x - t.x, self.host.y - t.y
            if self.clock is None or abs(dx) + abs(dy) < 300:
                self.tip.show(("right" if dx > 0 else "left") if abs(dx) > 24 else "down" if dy > 0 else "up", "Walk to her")
        away = [c.first.x - self.camera for c in self.others] if n > 7 else []
        if away and not -6 < away[0] < 646:
            self.aside.x, self.aside.y = self.camera + (72 if away[0] < 0 else 568), 170
            self.aside.show("left" if away[0] < 0 else "right", "This way")
        else:
            self.aside.show()
        show = [t] + ([c.first for c in self.others if not isinstance(c.first, Puppet)] if n > 7 else [])
        for chain in [self.mine] + self.others:
            for one in chain.people:
                over = any(abs(one.x - o.x) < 22 and 1 < one.y - o.y < 44 for o in show)
                if one.alpha != (0.45 if over else 1):
                    one.alpha = 0.45 if over else 1

    def press(self, key):
        """Somebody who hammers on the key pulls so hard that the last ones let go."""
        if key == "space" and not self.ring:
            if self.time - self.pressed < 0.7 and len(self.mine.people) > 4:
                self.tired += 0.7
            self.pressed = self.time

    def steer(self):
        dx, dy = self.arrows
        self.by_mouse = not (dx or dy) and (self.by_mouse or self.mouse_moved)
        if dx or dy or self.mouse_moved:
            self.awake = 4
        if dx or dy:
            self.want = math.atan2(dy, dx)
        elif self.by_mouse and self.mouse:
            dx, dy = self.mouse[0] - self.thor.x, self.mouse[1] - self.thor.y
            if abs(dx) + abs(dy) > 14:
                self.want = math.atan2(dy, dx)

    def lights(self):
        """Every third one carries a lantern, but only the ones you can see, or it gets too much for a small laptop."""
        lit = [(self.thor, 1 if math.cos(self.mine.way) > 0 else -1)]
        lit += [(c.first, 1 if math.cos(c.way) > 0 else -1) for c in self.others if not isinstance(c.first, Puppet)]
        for chain in [self.mine] + self.others:
            for i, one in enumerate(chain.people):
                on = i % 3 == 1 and len(lit) < 12 and -60 < one.x - self.camera < 700
                one.shines = 76 if on else 0
                if on:
                    lit.append((one, 1 if i % 2 else -1))
        self.hang(lit)
        n = len(self.mine.people)
        for i, lamp in enumerate(self.street):
            if n >= 5 * i + 5 and not lamp.shines:
                lamp.shines = 1
                self.sound("lamps")
            elif lamp.shines:
                lamp.shines = min(84, lamp.shines + 3)
        self.dark = 0.7 - 0.36 * min(1, n / 45)
        self.darkness = self.dark

    def hang(self, lit):
        """The lanterns hang next to whoever carries them."""
        for i, (lamp, glow) in enumerate(zip(self.lamps, self.glows)):
            if i < len(lit):
                one, side = lit[i]
                wide = 19 if one is self.thor else 15
                lamp.x, lamp.y, lamp.z = one.x + side * wide, one.y + 0.1, one.z + 27
                glow.x, glow.y = one.x + side * 8, one.y + 24
            else:
                lamp.x = glow.x = -200

    # ---- the other lines

    def comes(self, who, speed):
        side = 1 if self.thor.x < X else -1            # from the side where there's more room
        x, y = clamp(self.thor.x + side * 430, LEFT, RIGHT), random.randint(FRONT if who == "families" else 150, 270)
        way = math.pi if side > 0 else 0
        if who == "kids":
            crew = [Little(i, x, y) for i in range(6)]
            first = Little(0, x, y, shines=70)
        elif who == "seniors":
            crew = [Actor(self.somebody(), x, y) for _ in range(8)]
            first = Actor(self.somebody(), x, y, shines=80)
        else:
            crew = [Little(i % 6, x, y) if q == "little" else Actor(q, x, y) for i, q in enumerate(FAMILY.split() + ["little"] * 3)]
            first = Puppet("capybara", x, y, inside="boy-knit-hat")
            first.robe.shines = 120
        # whoever missed the last line, or lost a round, gets one that's slower and out of breath sooner
        chain = Chain(first, way, speed * (1 - 0.12 * self.missed - 0.08 * self.lost_rounds), 4.2, 6 if who == "kids" else GAP)
        chain.people, chain.who, chain.until, chain.look, chain.goal = crew, who, self.time + 22, 0, way
        chain.breath = chain.lungs = max(0.2, 1.6 - 0.6 * self.missed - 0.4 * self.lost_rounds)
        self.others.append(chain)
        self.call(NAMES[who], self.catch()[:-1] if len(self.mine.people) > 7 else "With 8 people in your line you can catch them", 4)
        self.after(4, self.told)
        self.sound("crowd")

    def somebody(self):
        if not self.todo:
            self.todo = shuffled(WHO.split())
        return self.todo.pop(0)

    def wanders(self, c, dt):
        """They go around by themselves, look where they walk, and try to get away when he's close."""
        one, me = c.first, self.mine
        near = abs(one.x - self.thor.x) + abs(one.y - self.thor.y) < 90
        if self.time > c.look:
            c.look = self.time + random.uniform(0.22, 0.45)
            a = c.way + (random.random() + random.random() - 1) * (2.2 if c.who == "kids" else 1)
            x, y = one.x + math.cos(a) * 70, one.y + math.sin(a) * 56
            if self.time > c.until:                    # home
                a = 0 if one.x > X else math.pi
            elif not (LEFT + 20 < x < RIGHT - 20 and (FRONT - 20 if isinstance(one, Puppet) else TOP + 12) < y < BOTTOM - 12):
                a = math.atan2((FRONT + 20 if isinstance(one, Puppet) else Y) + random.uniform(-60, 60) - one.y, random.uniform(LEFT + 60, RIGHT - 60) - one.x)
            for q in (30, 90):
                if self.blocked(c, a, q) and random.random() < 0.95:
                    ways = [c.way + d for d in (0.8, -0.8, 1.5, -1.5, 2.2, -2.2) if not self.blocked(c, c.way + d, q)]
                    if ways:
                        a = ways[0]
                        break
            c.goal = a
        c.breath = min(c.lungs, c.breath + (-dt if near and c.breath > 0 else dt * 0.5))
        k = self.party * (1.5 if near and c.breath > 0.1 else 1)
        c.go(c.goal, dt, k)
        if isinstance(one, Little):
            one.moved(math.cos(c.way) * 2 * k, math.sin(c.way) * 2 * k)
        elif isinstance(one, Puppet):
            one.sways(self.steps * 0.7)
        c.trail(dt, self.steps, k)
        self.point((one.head if isinstance(one, Puppet) else one) if len(me.people) > 7 else None)
        # right behind their first one is close enough, or somebody who dares to try it gets punished for nearly making it
        if self.awake and (me.hit(one.x, one.y, 4) or abs(one.x - self.thor.x) < 17 and abs(one.y - self.thor.y) < 12
                           or len(me.people) > 7 and c.hit(self.thor.x, self.thor.y, 2)):
            if len(me.people) > 7:
                return self.wins(c)
            if self.time > self.warned:                # a short line can't take anybody along yet
                self.warned = self.time + 2.5
                self.tell("You need %d more people first!" % (8 - len(me.people)))
        if self.safe < 0 and c.hit(self.thor.x, self.thor.y):
            self.safe = 3.5
            self.shake(4)
            self.sound("gasp")
            lost = self.lose(2 if self.lost_rounds else 3, c)
            self.tell("That's not the first one!")
            self.call(self.catch() if len(me.people) > 7 else Dance.says, "%d of yours went with them" % lost if lost else "Walk around the others", 3)
            self.after(3, self.told)
        if self.time > c.until + 1 and not self.camera - 60 < one.x < self.camera + 700 or self.time > c.until + 9:
            self.leaves(c)

    def blocked(self, c, a, q):
        x, y = c.first.x + math.cos(a) * q, c.first.y + math.sin(a) * q * 0.8
        return bool(self.mine.hit(x, y, 4, 20, 16)) or not (LEFT + 8 < x < RIGHT - 8 and TOP + 4 < y < BOTTOM - 4)

    def leaves(self, c):
        self.others.remove(c)
        self.missed += 1
        self.point()
        for one in c.people + [c.first]:
            one.remove()
        self.told()

    def wins(self, c):
        self.others.remove(c)
        self.point()
        self.told_him = -1
        self.freeze(0.1)
        self.sound("crowd")
        self.burst("confetti", (c.first.x, c.first.y - 30), 20)
        first = c.first
        for one in ([] if isinstance(first, Puppet) else [first]) + c.people:
            self.join(one)
        if isinstance(first, Puppet):
            self.mine.tail = first
        self.banner("%d more!" % (len(c.people) + (0 if isinstance(first, Puppet) else 1)), None, 1.2)
        self.told()

    # ---- the end

    def around(self):
        """The line closes into a ring, and he takes the hand of the last one in it. That's the smallest girl."""
        self.clock = None
        for chain in list(self.others):
            self.leaves(chain)
        self.sister = Actor("sister", clamp(self.camera + 700, LEFT, RIGHT), 262)
        self.giants = [self.mine.tail or Puppet("capybara", X + 420, 262, inside="boy-knit-hat")]
        self.giants.append(Puppet("panther", X - 460, 262, inside="girl-goggles"))
        line = self.mine.people + self.waiting + self.loose + [self.sister]
        self.waiting, self.loose, self.mine.people = [], [], []
        for one in line:
            one.swings, one.shines, one.alpha = 0, 0, 1
        self.sign.alpha = 0
        self.tip.show()
        self.aside.show()
        many = len(line) + 1
        # one ring when there are few of them, and two when there are many. he's in the outer one
        self.inner = line[1:-1:3] if many > 34 else []
        self.ring = [self.thor] + [one for one in line if one not in self.inner]
        self.wide, self.gap, self.spin, self.closed, self.asks, self.up = (262, 82) if many > 34 else (214, 72), 0.95, 0, False, False, []
        self.follow()
        self.call("Everybody joins in!")
        self.sound("crowd")
        yield 2.4
        self.asks = True
        self.call("Now take her hand!")
        self.point(self.sister)
        # everybody stands close together here, and only the floor in front of him is free
        self.tip.side, self.tip.aside = "under", (0, 0)
        self.tip.show("right", "Take her hand")
        yield self.until(lambda: self.closed, 9)
        self.closed, self.asks = True, False
        self.tip.show()
        self.point()
        self.call()
        self.freeze(0.12)
        self.sound("win")
        self.burst("hearts", self.sister, 8)
        yield 0.6
        yield from self.lanterns()

    def lanterns(self):
        """One lantern after the other goes up into the tree."""
        holders = shuffled(self.ring + self.inner)
        for i in range(20):
            one = holders[i % len(holders)]
            lamp = Actor("hand-lantern", one.x, one.y, z=60, layer="air", shadow=False, swings=6, shines=40 if i % 2 else 0)
            side = (i % 5 - 2) * 62 + random.randint(-14, 14)
            lamp.glide(X + side, 78 + (i * 37 % 46) - abs(side) * 0.12, 1.5)
            self.up.append(lamp)
            self.dark = 0.5 - 0.013 * i
            if i == 8:
                self.kite()
            yield 0.2
        self.sound("crowd")
        for i in range(7):
            self.run(self.rocket(self.camera + (90, 560, 200, 470, 60, 590, 320)[i], (70, 60, 44, 48, 110, 100, 30)[i], i % 3))
            yield 0.34
        yield 1.6
        self.finish("One line", "Your longest one had %d %s." % (self.most, "person" if self.most == 1 else "people"))

    def kite(self):
        """The big kite from the very first morning stands behind the tree, with a lamp behind it."""
        big = Actor("big_kite", X, 122, z=-60, scale=0.5, alpha=0, shines=190, shadow=False)
        big.grow(1, 1.6)
        fade(self, big, 1, 0.8)

    def rocket(self, x, y, color):
        one = Actor("rocket%d0" % color, x, y, z=-48, layer="air", shadow=False, shines=80)
        self.sound("firework")
        for i in range(8):
            one.picture = "rocket%d%d" % (color, i)
            yield 0.09
        one.remove()

    def turn_round(self, dt):
        """Everybody dances around the tree."""
        self.camera += (X - 320 - self.camera) * min(1, dt * 2.4)
        self.darkness = self.dark
        if self.closed:
            self.spin += dt * 0.42
            self.gap = max(0, self.gap - dt * 2)
        elif self.asks:
            way = self.arrows[0]
            if self.by_mouse or self.mouse_moved:
                self.by_mouse = True
                way = 1 if self.mouse and self.mouse[0] > self.thor.x + 8 else way
            self.gap = clamp(self.gap - way * dt * 0.62, 0, 0.95)
            self.closed = self.gap < 0.16
        many = len(self.ring)
        far, beat = 300 * dt, self.steps
        for ring, wide, tall, way in ((self.ring, self.wide[0], self.wide[1], 1), (self.inner, 166, 55, -1)):
            for i, one in enumerate(ring):
                # he's on the left of the gap in front, and the smallest girl is on the right of it
                open_ = self.gap if ring is self.ring else 0
                a = math.pi / 2 + open_ / 2 + (2 * math.pi - open_) * i / max(1, len(ring) - (1 if open_ else 0)) + way * self.spin
                x, y = X + math.cos(a) * wide, Y + 8 + math.sin(a) * tall
                dx, dy = clamp(x - one.x, -far, far), clamp(y - one.y, -far, far)
                one.x, one.y = around_it(one.x + dx, one.y + dy)
                one.z = abs(math.sin(beat + i * (0.8 if self.closed else 0.5))) * (9 if self.closed else 3)
                if isinstance(one, Little):
                    one.moved(dx, dy)
                one.shines = 60 if i % 5 == 0 and len(ring) > 0 else 0
        for i, one in enumerate(self.giants):
            to = X + (262, -262)[i]
            one.x += clamp(to - one.x, -200 * dt, 200 * dt)
            one.y += clamp(236 - one.y, -80 * dt, 80 * dt)
            one.sways(beat * 0.5 + i * 1.5)
        self.hang([(self.ring[i * many // 12], 1) for i in range(12 - min(12, len(self.up) * 2 // 3))])

    def time_up(self):
        self.clock = 0.01

    def demo(self):
        yield self.hold("right", 1.4)
        yield self.hold("up", 0.5)
        yield self.hold("right", 1.6)
        yield self.hold("down", 0.6)
        yield self.hold("left", 2)
