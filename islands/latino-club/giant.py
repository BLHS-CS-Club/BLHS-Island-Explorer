"""The third year. He's inside of a giant out of paper, it wants to fall over all the time, and everybody wants a high five from it."""
import math
import random

from minigame import Actor, Game, Key, KeyPlate, clamp, crowd, people, pictures, shuffled

from giants import GROUND, Puppet, fade

TALL = 190                                             # how high up the spot is that falls over
RUN = 140
PULL = 1.1
WIND = 1.4                                             # how hard it pushes him on when he's on the left
HIGH, LOW = 88, 232                                    # how high the hands are, on the balconies and down on the street
BALCONY, STREET = 119, 294                             # up there they lean over the railing, so nobody ever stands behind bars
WIDE = 754                                             # one piece of the street
UPSTAIRS = people("judge-woman judge-man-gray judge-woman-green judge-man girl-braids boy-teal-sweater girl-curls boy-knit-hat")
DOWNSTAIRS = "sister cousin friend brother girl-headscarf boy-red-hair boy-teal-shirt girl-red-braids boy-gray-jersey girl-blue-rain-jacket".split()
pictures("wavers.png", 44, 72, " ".join("down-%s-%s" % (who, side) for side in "rl" for who in DOWNSTAIRS), whole=True)
# everybody's arm, once to the right and once to the left
pictures("waves.png", 44, 40, " ".join("wave-%s-%s" % (who, side) for side in "rl" for who in UPSTAIRS[:6] + DOWNSTAIRS[:6] + UPSTAIRS[6:] + DOWNSTAIRS[6:]), whole=True)
pictures("rail.png", 754, 74, "rail", whole=True)
KIDS = ("sister", "cousin", "friend", "brother")
SPOTS = (67, 183, 311, 435, 568, 694)                  # the balconies in one piece of the street
LEAN = 8                                               # how much two giants lean on each other
# a paw is up that many beats before its beat, and that many seconds after it still hit it. From the moment its key is bright it counts
EARLY, LATE = 1.5, 0.36
# a key always gets here a bit late,
RIGHT_ON = 0.06, 0.075                                 # so right on the beat is 0.06 after it, and that close to it a paw counts double
# who dances on his left and on his right, and which paw goes up when. l and r are paws, b is both, - is a rest
# it starts slow with a rest after every paw, and the sloth needs one too because it's always half a beat late
SETS = [("frog", "axolotl", "l - r - l - r - l r l r"), ("toucan", "capybara", "r - l - r - l - r r l l"),
        ("frog", "sloth", "l r - l r - l r - l r"), ("toucan", "axolotl", "r r l l r l r l"), ("capybara", "frog", "b b b b b b b b")]


class Giant(Game):
    title = "Don't Let It Fall"
    how = "Run where the giant leans so it doesn't fall. Hold Space for the high hands and let go for the low ones."
    controls = [("arrows", "run"), ("space", "arms up"), ("mouse", "he runs to it, hold the button for arms up")]
    backs = [("harbor", -42, 0), ("street", -42, 1, True)]
    bounds = (0, 250, 640, 290)
    goals = (58, 135, 165)
    instruments = "bass-drum"
    sounds_like = "fair"
    moves = ["petals"]

    def start(self):
        self.hands = self.falls = 0
        self.feet, self.quick = 320, 0                 # where he runs on the screen, and how fast
        self.top, self.tipping = 320, 0                # where the top of the giant is, and how fast it goes over
        self.fall, self.easy, self.push, self.gust, self.shove = 1.1, 1, 0, 2, 0
        self.up, self.raised, self.rested, self.strong = 0, False, 9, False
        self.scroll, self.mode, self.lying, self.side, self.tilted = 0, "held", 0, 1, 0
        self.low, self.by_mouse, self.ahead = 0, False, 0
        self.todo, self.gone_by, self.papers, self.rails, self.keys = [], [], [], [], []
        self.giant, self.pal = Puppet("panther", 320), None
        self.friends = [Actor("girl-goggles", 235, 272, face="east"), Actor("boy-green-hoodie", 400, 272, face="west")]
        self.rails = [Actor("rail", WIDE * n + WIDE / 2, 200, z=32, shadow=False) for n in (0, 1)]
        self.dealt, self.free = ([], []), []
        self.people_until(700)
        self.light = Actor("sunbeams", 320, 342, layer="floor", shadow=False)
        self.long = Actor("long-shadow", 320, 0, layer="floor", joint=(170, 29), shadow=False)
        self.fans = crowd("hall", 1, "mixed", 320, 436, 700, layer="screen")
        self.pals, self.beats, self.song = [], [], None
        self.tip, self.learned, self.sure, self.touched_at = KeyPlate(), 0, 0, 0
        self.runs_to, self.next_one, self.duck, self.warned, self.lesson = 0, None, False, 0, None
        self.pressed, self.in_a_row = -9, 0
        self.busy = 0                                  # when he did something the last time
        self.steady, self.props = 1, False             # how much it helps him to keep it up, and if the two friends hold it
        self.early, self.late = EARLY + 0.1 * self.lost_rounds, LATE + 0.03 * self.lost_rounds
        self.gull, self.sits = Actor("gull", -90, 60, shadow=False, layer="air"), 0
        self.stumble, self.hit, self.met, self.spin, self.girl = 0, [9, 9], [-9, -9], 9, None
        self.now, self.first, self.helps, self.missed, self.gone_past, self.landed_at, self.praised = 0, None, 0, 0, (-9, 0), -9, False

    # ---- the street

    def people_until(self, x):
        """There's somebody on every second balcony, and kids stand down on the street between them."""
        while self.ahead < x:
            n = self.ahead // WIDE
            # right where he starts nobody wants anything from him yet
            up = sorted(shuffled(SPOTS)[:4]) if n else [67, 183] + sorted(shuffled((435, 568, 694))[:2])
            self.free += [n * WIDE + u for u in SPOTS if u not in up]
            for u in up:
                self.somebody(n * WIDE + u, True)
            for u in sorted(shuffled((125, 247, 372, 500, 630, 740))[:4]):
                if n or u > 500 or u < 140:
                    self.somebody(n * WIDE + u + random.randint(-14, 14), False)
            self.ahead += WIDE

    def deals(self, high):
        """Deals them out like cards, so nobody waves twice in the same picture. The smallest girl waits for him at the harbor."""
        who, dealt = UPSTAIRS if high else DOWNSTAIRS[1:], self.dealt[high]
        one = random.choice([w for w in who if w not in dealt[2 - len(who):]])
        dealt.append(one)
        return one

    def somebody(self, x, high, way=None):
        """Whoever stands there holds a hand out and waves it. Upstairs they lean over the railing, and a cloth hangs down in front of them."""
        who, way = self.deals(high), way or random.choice((-1, 1))
        old, side = who.startswith("judge"), "r" if way > 0 else "l"
        one = Actor(who if high else "down-%s-%s" % (who, side), x, BALCONY + 7 * old if high else STREET, face="south" if high else None, shadow=not high)
        up = 32 + 6 * old if high else 29 if who in KIDS else 34
        one.out = 8 + old if high else 12
        one.arm = Actor("wave-%s-%s" % (who, side), x + way * one.out, 201 if high else STREET - 0.1, shadow=False,
                        joint=(3, 32) if way > 0 else (40, 32), angle=way * (34 if high else -48), swings=9)
        one.arm.z = one.arm.y - one.y + up
        one.gap = 99
        one.high, one.way, one.reach_x, one.reach_y = high, way, x + way * (41 if high else 18), HIGH if high else LOW
        self.todo.append(one)

    def leans_out(self):
        """The closer the giant comes, the further they lean out to it."""
        for one in self.todo:
            if one.high:
                far = (self.camera + self.feet - one.x) * one.way
                k = clamp((210 - far) / 110, 0, 1) if far > 0 else max(0, abs(one.angle) / 8 - 3 * self.dt)
                one.angle, one.arm.x = 8 * k * one.way, one.x + one.way * (one.out + 5 * k)
                one.reach_x = one.x + one.way * (41 + 5 * k)

    def smack(self, one, n=1):
        """A paw got it."""
        self.todo.remove(one)
        self.gone_by.append(one)
        one.arm.swings = 0
        one.arm.turn(one.arm.angle + one.way * (40 if one.high else -30), 0.12)
        self.after(0.3, one.arm.turn, one.way * (4 if one.high else -60), 0.3)
        if one.high:
            one.turn(0, 0.8)
        one.hop(10 if one.high else 18, 0.4)
        one.arm.hop(10 if one.high else 18, 0.4)
        self.sure, self.touched_at, self.next_one = self.sure + 1, self.time, None
        if self.lesson == ("high" if one.high else "low"):
            self.lesson = None
        self.touched((one.reach_x, one.reach_y), n)
        if n > 1 + bool(self.pal):
            self.burst("stars", (one.reach_x, one.reach_y), 4)

    def touched(self, at, n=1, word=""):
        self.hands += n
        self.score = self.hands
        self.streak += 1
        self.sound("smack")
        self.sound("right")
        self.burst("confetti", at, 8)
        self.float("+%d%s" % (n, word), at, "good")
        self.cheer(self.fans, 0.5)
        self.shake(2, 0.12)
        self.freeze(0.04)

    def told(self):
        if self.lying > 0:                             # until it stands again the line says something else
            return
        says = self.says
        if self.warned and self.mode == "street":      # that comes first, whatever else there is to do
            says = "It's falling! Run %s!" % ("right" if self.warned > 0 else "left")
        self.call(says)

    says = "Touch as many hands as you can!"

    # ---- what he does

    def update(self, dt):
        self.camera += self.scroll * dt
        if self.mode == "street":
            self.balance(dt)
            self.leans_out()
            self.reach()
            self.passes()
        elif self.mode == "dance":
            self.dances(dt)
        elif self.mode == "fall":
            self.falls_down(dt)
        self.show(dt)

    def balance(self, dt):
        if self.lying > 0:
            return self.lies(dt)
        way = self.arrows[0]
        self.by_mouse = not (way or self.arrows[1]) and (self.by_mouse or self.mouse_moved)
        duck = self.held("down")
        if self.by_mouse and self.mouse:
            way = clamp((self.mouse[0] - self.camera - self.feet) / 26, -1, 1)
            duck = self.mouse[1] > 262
        arms = (self.held("space") or self.mouse_down) and not duck
        if way or arms or duck:
            self.busy = self.time
        self.quick += clamp(way * RUN * (0.8 if arms else 1) - self.quick, -1200 * dt, 1200 * dt)
        lean = abs(self.leans())
        if lean > 4:
            self.tilted = 1
        elif lean < 3 and self.tilted:                 # that's one time he has caught it
            self.tilted, self.learned = 0, self.learned + 1
        warned = (1 if self.top > self.feet else -1) if lean > (9 if self.warned else 17) else 0
        if warned != self.warned:
            self.warned = warned
            self.told()
        # the view comes along when he runs to one side, so there's no wall, and whoever leans forward gets through the street faster
        along = PULL * (self.feet - 320) * dt
        self.camera += along
        self.top -= along
        self.feet += self.quick * dt - along
        self.low = clamp(self.low + (260 if duck else -200) * dt, 0, 42)
        if arms != self.raised:
            self.raised, self.strong, self.rested = arms, self.rested > 0.5 and not self.low and not duck, 0      # ducking is no swing
            self.sound("whoosh")
        self.rested += dt
        self.up = clamp(self.up + (4.5 if arms else -3.5) * dt, 0, 1)
        if self.time > self.gust:
            self.gust, self.push = self.time + random.uniform(1.2, 3), random.uniform(-45, 45)
        self.shove = max(0, self.shove - dt)
        # and whoever runs back the way he came has the wind against him, or the street would stand still
        pull = self.push - (120 if self.shove else 0) + (WIND * max(0, 325 - self.feet) if self.scroll else 0)
        # nearly straight it stands by itself for a moment, and when he stops or runs too far it comes along with him
        falls = self.fall * self.easy * (1 + 0.6 * self.up) * (1 - 1.2 * self.steady * max(0, 1 - lean / 12))
        self.tipping += (falls * (self.top - self.feet) - 0.55 * self.tipping + pull) * dt
        if not way and lean < 14 or self.quick * (self.feet - self.top) > 0:
            self.tipping += (self.quick - self.tipping) * min(1, 5 * self.steady * dt)
        self.top += self.tipping * dt
        most = TALL * math.tan(math.radians(22))
        if self.props and abs(self.top - self.feet) > most:     # the two friends hold it until he knows how it goes
            self.top, self.tipping = self.feet + (most if self.top > self.feet else -most), 0
        if abs(self.leans()) > 42:
            self.goes_down()

    def leans(self):
        return math.degrees(math.atan2(self.top - self.feet, TALL))

    def reach(self):
        """A paw that waits as high as the hand touches it when it goes by. Swinging it up or down right at the hand counts double.
        But whoever fidgets with the arms or does nothing at all gets nothing."""
        if self.lying > 0:
            return
        swings = self.strong and self.rested <= 0.36 and (self.up >= 0.5 if self.raised else self.up <= 0.5)
        for side, who in ((0, self.giant), (1, self.pal or self.giant)):
            x, y = who.paw(side)
            for one in list(self.todo):
                if one.high != self.raised:
                    one.gap = 99
                    continue
                gap = abs(one.reach_x - x)
                if gap < 26 and abs(one.reach_y - y) < 26:
                    if swings:
                        self.smack(one, 4 if self.pal else 2)
                    elif gap > one.gap + 1.5 and self.rested > 0.5 and self.time - self.busy < 4:
                        self.smack(one, 2 if self.pal else 1)
                    one.gap = min(one.gap, gap)

    def passes(self):
        """What the street brings, and what's behind him now."""
        self.people_until(self.camera + 700)
        for one in list(self.todo) + list(self.gone_by):
            if one.x < self.camera - 170:
                (self.todo if one in self.todo else self.gone_by).remove(one)
                one.arm.remove()
                one.remove()
        for i, rail in enumerate(self.rails):
            n = int(self.camera // WIDE) + i
            rail.x, rail.flip = WIDE * n + WIDE / 2, False
        head = self.giant.spot(0, 170)[0] if not self.pal else 0
        for one in list(self.papers):
            if head and not one.caught and self.lying <= 0 and self.low < 24 and abs(one.x - head) < 58:
                self.tangled(one)
            elif one.x < self.camera - 120:
                self.papers.remove(one)
                one.remove()

    # ---- the strings of paper over the street

    def strings(self):
        """They only hang in front of balconies where nobody stands, so they never cover a face."""
        last = 0
        for n, seconds in enumerate((4.5, 4.5, 4.2, 3.6)):
            self.people_until(self.camera + 1500)
            x = last = next((x for x in self.free if x > max(self.camera + 720, last + 200)), self.camera + 760)
            one = Actor("papers", x, 92, layer="air", shadow=False, caught=False)
            self.papers.append(one)
            self.run(self.says_duck(one, n == 0))
            yield seconds

    def says_duck(self, one, first):
        """When the first one gets close he sees what to do, until it's behind him. And again whenever the last one got him."""
        ahead = lambda: one.x - self.camera - self.feet
        yield self.until(lambda: one.gone or ahead() < 200)
        if one.gone or self.pal or not (first or self.giant.hung):
            return
        self.says = "Duck! Mouse to the bottom!" if self.by_mouse else "Duck! Hold the down key!"
        self.told()
        while not one.gone and ahead() > -70 and not self.pal:
            self.duck = True
            yield
        self.duck = False
        if not self.pal:
            self.says = Giant.says
            self.told()

    def tangled(self, one):
        """It hangs on the ears, and the street pulls the head back."""
        one.caught = True
        self.papers.remove(one)
        self.shove = 0.4
        self.streak = 0
        self.sound("rustle")
        self.shake(3, 0.2)
        one.remove()
        # the first one is a scarf, and the others hang on the ears and on the belly
        n = len(self.giant.hung)
        out, up, turned = ((0, 158, 0), (-50, 240, -20), (54, 236, 24), (4, 66, 4))[n % 4]
        self.giant.hung.append((Actor("papers-flag" if n in (1, 2) else "papers-bit", 0, 0, joint="top", shadow=False), out, up, turned))

    # ---- the tired one

    def capybara(self):
        """It comes out of a side street, and from there on the two of them hold each other."""
        self.pal = pal = Puppet("capybara", self.camera + 800, inside="boy-knit-hat")
        pal.meets = 0
        self.call("Here comes a tired one")
        for i in range(90):
            pal.x += (self.camera + self.feet + 156 - pal.x) * min(1, self.dt * 3)
            pal.lean = 10 * math.sin(i * 0.12)
            pal.meets = i / 90
            yield
        pal.meets = 1
        self.sound("smack")
        self.burst("hearts", pal.spot(-40, 170), 4)
        self.says = "Run where they lean!"
        self.told()
        self.friends[0].say("Every hand counts double now!", 3)
        for n in range(5):
            yield 2.2
            pal.face.wiggle()
            pal.head.wiggle()
            pal.face.say(("Whoops!", "Sorry!", "My feet hurt.", "Again!", "So sorry.")[n], 1.3)
            yield 0.45
            side = random.choice((-1, 1))
            for _ in range(27):
                self.tipping += side * (150 - 25 * self.lost_rounds) * self.dt
                yield
        self.told()

    # ---- the harbor

    def harbor(self):
        """The street opens, and there's the sea. From here on they dance."""
        self.mode, self.clock = "walk", None
        self.fade("street", 0, 1.4)
        fade(self, self.light, 0, 1.4)
        fade(self, self.long, 0, 1.4)
        self.call("The harbor!")
        for one in self.todo + self.gone_by + self.rails + self.papers:
            one.stop()
            self.run(self.goes_out(one))
        pal, self.pal = self.pal, None
        for i in range(90):
            self.scroll = max(0, self.scroll - 60 * self.dt)
            self.feet += (320 - self.feet) * min(1, self.dt * 4)
            self.top = self.feet + (self.top - self.feet) * (1 - min(1, self.dt * 5))
            self.giant.lean = self.leans()
            self.up = max(0, self.up - self.dt * 3)
            pal.x += 260 * self.dt
            pal.lean *= 0.95
            pal.settle()
            yield
        pal.remove()
        self.scroll = 0
        yield from self.first_two()
        self.beat_it()

    def goes_out(self, one):
        for i in range(40):
            one.alpha = 1 - i / 40
            if getattr(one, "arm", None):
                one.arm.alpha = one.alpha
            yield
        if getattr(one, "arm", None):
            one.arm.remove()
        one.remove()

    def first_two(self):
        """The first two paws stay up until he has smacked them, so he knows how it goes before there's a beat."""
        self.mode, self.up, self.song, self.now = "dance", 0, None, 0
        self.says = "Smack the paw that goes up!"
        self.told()
        self.changes("frog", "axolotl")
        self.keys = [KeyPlate(None, "", None, self.camera + x, 66) for x in (222, 418)]
        yield 0.7
        for side in (0, 1):
            self.first = side
            yield self.until(lambda: self.first is None, 6)
            self.first = None
            yield 0.4

    def beat_it(self):
        """And now somebody next to him holds a paw up on every beat."""
        at, self.sets = 4, []
        for left, right, paws in SETS:
            if at > 4:
                self.sets.append((at - 2.4, left, right, paws[0] == "b"))
            for paw in paws.split():
                if paw != "-":
                    late = 0.5 if right == "sloth" and paw == "r" else 0
                    self.beats.append([at + late, "lrb".index(paw), set()])
                at += 1
            at += 2
        self.last_beat, self.helps = at - 1, 8
        self.song, self.now = self.music({"bass-drum": "x x x x"}, 96, 1, True), 0

    def dances(self, dt):
        beat = 60 / self.song.speed if self.song else 0.6
        if not self.song and int(self.now + dt / beat) > int(self.now):
            self.drum("bass-drum", 0.7)
        self.now += dt / beat
        now = self.now
        if self.song:
            self.song.speed = 92 + (26 - 7 * self.lost_rounds) * clamp(now / self.last_beat, 0, 1)
            if self.sets and now > self.sets[0][0]:
                self.changes(*self.sets.pop(0)[1:])
            if self.beats and now > self.beats[0][0] + self.late / beat:
                self.goes_past()
        ups = [self.up_now(i) for i in (0, 1)]
        for i, pal in enumerate(self.pals):
            up = ups[i][1]
            if self.time - self.met[i] < 0.18:         # it stays up there for the smack, and then it goes down before it comes again
                up = 1
            elif self.time - self.met[i] < 0.34:
                up = 0
            arm = pal.arm[1 - i]
            pal.arm[1 - i] = clamp(up, arm - 5 * dt, arm + 5 * dt)
            pal.arm[i] = 0.12 + 0.12 * math.sin(now * math.pi)
            to = self.camera + (124, 516)[i]
            pal.x += clamp(to - pal.x, -420 * dt, 420 * dt)
            pal.lean = 5 * math.sin(now * math.pi) + (4, -4)[i] * pal.arm[1 - i]      # they lean over for it
            pal.low = 5 * abs(math.sin(now * math.pi))
            pal.settle()
        keys = ("click", "click", "click") if self.by_mouse else ("left", "right", "space")
        word = "Smack" if self.first is not None or self.helps > 0 else ""
        beats = self.song and any(now - dt / beat < at <= now for at, side, done in self.beats[:2])
        for i, key in enumerate(self.keys):
            wants = ups[i][0]
            if wants and ups[i][2] != 2 and self.time - self.met[i] > 0.34:
                key.show(keys[i], word, now=wants == 2)
            else:
                key.show()
        self.tip.x, self.tip.y = self.camera + 320, 254
        if 2 in (ups[0][2], ups[1][2]):
            self.tip.show(keys[2], "Both paws" if self.helps > 0 else "", now=max(ups[0][0], ups[1][0]) == 2)
        else:
            self.tip.show()
        for key in self.keys + [self.tip] if beats else []:
            if key.now and key.scale <= 1:             # the key jumps when it's right on the beat
                key.scale = 1.3
        g = self.giant
        for i in (0, 1):
            self.hit[i] += dt
            g.arm[i] = clamp(self.hit[i] / 0.07, 0, 1) if self.hit[i] < 0.2 else max(0.05, 1 - (self.hit[i] - 0.2) * 5)
        self.spin += dt
        g.turns(self.spin / 0.42)
        self.stumble = max(0, self.stumble - dt)
        g.lean = -5 * math.sin(now * math.pi) + 7 * (g.arm[1] - g.arm[0]) + (14 * math.sin(self.time * 22) * self.stumble * 2 if self.stumble else 0)
        self.low = 5 * abs(math.sin(now * math.pi))
        if self.song and now > self.last_beat:
            self.lets_go()

    def up_now(self, i):
        """What the one on this side does. 2 is a paw that's up and counts, 1 is one that comes next and 0 is none. Then how high it is, and whose turn it is."""
        if self.first is not None:
            return (2, 1, i) if self.first == i else (0, 0, None)
        now, beats = self.now, self.beats
        if len(beats) > 1 and now - beats[0][0] > 0.3 and beats[1][0] - now < 1.2:
            beats = beats[1:]                          # he let that one go, so he sees the next one already
        for n, (at, side, done) in enumerate(beats[:2] if self.song else []):
            if side in (i, 2) and i not in done:
                left = at - now
                if n == 0 and left < self.early:       # it goes up quickly, and the last bit right on the beat
                    return 2, clamp((self.early - left) / 0.5, 0, 0.85) + 0.15 * clamp(1 - left / 0.3, 0, 1), side
                if left < self.early + 0.4:
                    return 1, 0.35 * clamp((self.early + 0.4 - left) / 0.4, 0, 1), side
                return 0, 0, None
        return 0, 0, None

    def goes_past(self):
        """Nobody smacked that one. After two in a row the keys are back."""
        at, side, done = self.beats.pop(0)
        self.gone_past, self.streak = (self.time, side), 0
        self.missed, self.helps = self.missed + 1, max(self.helps, 3)
        if self.missed == 2:
            self.pals[side % 2].face.say("Up here!", 1)

    def changes(self, left, right, both=False):
        for old in self.pals:
            self.run(self.walks_off(old))
        self.pals = [Puppet(left, self.camera - 100, GROUND - 1, "girl-curls"), Puppet(right, self.camera + 740, GROUND - 1, "boy-backpack")]
        if both:
            self.says, self.helps = "Both paws at once!", 4
            self.told()

    def walks_off(self, pal):
        way = -1 if pal.x < self.camera + 320 else 1
        for _ in range(50):
            pal.x += way * 420 * self.dt
            pal.settle()
            yield
        pal.remove()

    def smacks(self, side):
        """Left, right or both at once."""
        if self.mode != "dance" or self.first is None and not self.song:
            return
        for i in (0, 1):
            if side in (i, 2):
                self.hit[i] = 0.03
        if self.first is not None:
            if side != self.first:
                return self.misses("Other side!", self.first)
            self.first = None
            return self.lands([side], 1)
        hurried, self.pressed = self.time - self.pressed < (0.4 if self.by_mouse else 0.25), self.time
        beat = 60 / self.song.speed
        if not self.beats or self.beats[0][0] - self.now > self.early:
            return                                     # nobody holds a paw up yet
        fits = lambda it: side == it[1] or it[1] == 2
        if len(self.beats) > 1 and not fits(self.beats[0]) and fits(self.beats[1]) and -0.9 < self.beats[0][0] - self.now < -0.1 and self.beats[1][0] - self.now < self.early:
            self.goes_past()                           # he let that one go and is at the next one already
        at, wants, done = self.beats[0]
        early = (at - self.now) * beat
        if hurried and not (wants == 2 and side < 2):  # whoever hits all the keys gets nothing
            self.beats.pop(0)
            return self.misses("One at a time!", wants)
        if side == wants or wants == 2:
            paws = [i for i in (0, 1) if side in (i, 2) and i not in done]
            done.update(paws)
            if wants != 2 or len(done) == 2:
                self.beats.pop(0)
                self.missed, self.helps = 0, self.helps - 1
            off = early + RIGHT_ON[0]
            return self.lands(paws, 2 if abs(off) < RIGHT_ON[1] else 1, " Early" if off > 0 else " Late")
        when, last = self.gone_past
        if self.time - when < 0.25 and last in (side, 2):
            return self.misses("Late!", side)
        if self.time - self.landed_at > 0.15:          # and the paw goes down again, so hitting all the keys gets him nowhere
            self.beats.pop(0)
            self.misses("Other side!", wants)

    def lands(self, paws, n, word=""):
        """SMACK, and every one of them turns him around once. Right on the beat it counts double."""
        self.landed_at, self.in_a_row = self.time, max(0, self.in_a_row - 1)      # so whoever hits everything doesn't get away with it
        for i in paws:
            self.spin, self.met[i] = 0, self.time
            self.touched((self.giant.x + (-91, 91)[i], self.giant.y - 178), n, word if n == 1 else "")
            if n == 2:
                self.burst("stars", self.giant.spot((-91, 91)[i], 178), 4)
        if n == 2 and not self.praised:                # so he knows where the two came from
            self.praised = True
            self.pals[paws[0]].face.say("Right on the beat!", 1.6)

    def misses(self, why, side):
        """It stumbles, and he sees what was wrong. From the third one on it costs a point, and every right one makes up for a wrong one, but never a star he has."""
        self.stumble, self.streak, self.in_a_row = 0.35, 0, self.in_a_row + 1
        if self.in_a_row > 2 and self.hands > 0 and self.hands not in self.goals:
            self.hands -= 1
            self.score, why = self.hands, why + " -1"
        self.sound("rustle")
        self.float(why, (self.camera + (218, 422)[side % 2], 100), "bad")      # between the two heads, so it's on nobody's face

    def press(self, key):
        if key in ("left", "right", "space"):
            self.by_mouse = self.by_mouse and self.mode != "dance"
            self.smacks(("left", "right", "space").index(key))

    def click(self, x, y, thing):
        if self.mode == "dance":                       # with the mouse it's only about the beat
            self.by_mouse = True
            self.smacks(self.first if self.first is not None else self.beats[0][1] if self.beats else 2)

    # ---- the end

    def lets_go(self):
        """He has caught it all the time, and now there's somebody it has to fall for."""
        self.song.stop()
        for key in self.keys + [self.tip]:
            key.remove()
        for old in self.pals:
            self.run(self.walks_off(old))
        self.pals, self.keys, self.mode = [], [], "fall"
        self.giant.turns(0)
        self.feet, self.top, self.tipping, self.quick, self.easy, self.tipped_for = 320, 320, 0, 0, 1, 0
        self.grandpa = Actor("judge-man-gray", self.camera + 720, 288, face="south")
        self.girl = Actor("sister", 0, 0, face="south", shadow=False)
        self.hand = Actor("wave-sister-l", 0, 0, joint=(40, 32), shadow=False, angle=-6, swings=8)
        self.grandpa.attach(self.girl, 0, -46, behind=True)
        self.grandpa.attach(self.hand, -10, -76)
        self.grandpa.glide(self.camera + 574, 288, 1.6)
        self.call("Let it fall.", "Don't press anything")

    def falls_down(self, dt):
        """It tips over to her by itself. Whoever keeps running holds it up a little longer."""
        self.tipped_for += dt
        if self.tipped_for < 2:
            return
        lean = self.leans()
        if lean < 26 and self.tipped_for < 10:
            way = self.arrows[0]
            self.quick += clamp(way * RUN - self.quick, -1200 * dt, 1200 * dt)
            self.feet = clamp(self.feet + self.quick * dt, 250, 390)
            self.tipping += (1.1 * (self.top - self.feet) - 0.55 * self.tipping + 34) * dt
            self.top = max(self.feet - 30, self.top + self.tipping * dt)
            self.giant.lean = self.leans()
            return
        self.mode = "caught"
        self.run(self.caught())

    def caught(self):
        g, lean, x = self.giant, self.giant.lean, self.feet
        self.call()
        self.slow(2.2, self.girl, 0.4)
        helpers = [Actor(who, self.camera - 40 - 30 * i, 293, face="south") for i, who in enumerate(("girl-braids", "boy-backpack", "girl-curls"))]
        for i, one in enumerate(helpers + self.friends):
            one.glide(self.camera + (448, 412, 378, 302, 340)[i], 293 - i % 2, 0.9)
        for i in range(66):
            k = (i + 1) / 66
            g.lean, self.feet, g.nod = lean + (50 - lean) * k * k, x + (330 - x) * k, 0
            yield
        self.sound("right")
        self.burst("hearts", self.girl, 8)
        self.shake(2, 0.2)
        for one in helpers + self.friends:
            one.hop(10)
        yield 0.6
        self.burst("confetti", (self.camera + 320, 60), 30)
        self.sound("crowd")
        yield 1.4
        self.finish("Still standing", "Your high fives were worth %s." % ("1 point" if self.hands == 1 else "%d points" % self.hands))

    # ---- when it's down

    def goes_down(self):
        self.lying, self.side = 1.9, 1 if self.top > self.feet else -1
        self.falls += 1
        self.tilted = 0
        self.easy *= 0.9
        self.streak = 0
        self.learned, self.warned = min(self.learned, 1), 0      # and the arrow is back right away for a while. It only costs him time
        self.call("It fell over!", "Two of us push it up again")
        self.sound("gasp")
        self.landed = False

    def lies(self, dt):
        """It falls flat on the street, and two friends come and push it up again."""
        self.lying -= dt
        t = 1.9 - self.lying
        self.up = max(0, self.up - 3 * dt)
        if t < 0.3:
            lean = 42 + 42 * (t / 0.3) ** 2
        elif t < 1.1:
            if not self.landed:
                self.landed = True
                self.sound("crash")
                self.shake(7, 0.35)
                self.burst("confetti", (self.camera + self.feet + self.side * 120, 270), 18)
                self.burst("dust", (self.camera + self.feet + self.side * 150, 284), 10)
            lean = 84 + 3 * math.sin(t * 40) * max(0, 0.6 - t)
        else:
            k = (t - 1.1) / 0.8
            lean = 84 * (1 - k * k * (3 - 2 * k))
        self.giant.lean = lean * self.side
        if self.lying <= 0:
            self.top, self.tipping, self.quick = self.feet + self.side * -6, 0, 0
            self.rested = 9
            self.told()

    # ---- how it looks

    def visits(self, dt):
        """Whoever holds still for a while gets a gull on the head, and it stays until things get too wild."""
        gull, (x, y) = self.gull, self.giant.spot(0, 238 - self.low)
        wild = self.lying > 0 or abs(self.giant.lean) > 17 or self.low > 6 or self.mode != "street" or bool(self.pal)
        if self.sits > 0 and not wild:
            self.sits += dt
            gull.picture, gull.x, gull.y, gull.flip = "gull-standing", x, y + 4, False
        elif self.sits > 0:
            self.sits = -9                             # it's off again, and it takes a while until it trusts him
            self.sound("gull")
        elif wild or self.sits < 0 or self.time < 14:
            self.sits = min(0, self.sits + dt)
            gull.picture = "gull" if self.time * 5 % 2 < 1 else "gull-flap"
            gull.x += clamp(self.camera - 80 - gull.x, -170 * dt, 170 * dt)
            gull.y += clamp(40 - gull.y, -60 * dt, 60 * dt)
        else:
            gull.picture = "gull" if self.time * 5 % 2 < 1 else "gull-flap"
            gull.x += clamp(x - gull.x, -190 * dt, 190 * dt)
            gull.y += clamp(y - 6 - gull.y, -70 * dt, 70 * dt)
            if abs(gull.x - x) < 5 and abs(gull.y - y + 6) < 6:
                self.sits = 0.01
                self.float("Hi!", (x, y - 20), "plain")

    def hints(self):
        """One key at a time. Where to run when it leans, and if it stands well, what the next hand needs."""
        if self.mode != "street" or self.lying > 0:
            if self.mode != "dance":
                self.tip.show()
            return
        x, lean, tip = self.camera + self.feet, self.leans(), self.tip
        apart = 78 * self.pal.meets if self.pal else 0
        if abs(lean) > (17 if self.lesson else 4 if self.learned < 3 else 12):     # while he learns the hands the key says the same as the line on top
            self.runs_to = 1 if lean > 0 else -1
        elif abs(lean) < 3 or lean * self.runs_to < 0:
            self.runs_to = 0
        if self.duck:
            return self.hangs("down", "Duck", x, 268)
        if self.runs_to:
            return self.hangs("right" if self.runs_to > 0 else "left", "Go here" if self.by_mouse else "Run", x + self.runs_to * (124 + apart), 186)
        one = self.wanted(x, apart) if self.learned > 1 and (self.lesson or self.sure < 6 or self.time - self.touched_at > 3) else None
        if one and (one.high or self.raised):
            return self.hangs("space", "Hold" if one.high else "Let go", one.reach_x if one.high or abs(one.reach_x - x) > 92 else x + (92 if one.reach_x > x else -92), 150 if one.high else 190)
        tip.show()

    def hangs(self, key, word, x, y):
        self.tip.x, self.tip.y = clamp(x, self.camera + 60, self.camera + 580), y
        self.tip.show(key if not self.by_mouse else "click" if key == "space" else "mouse", word)

    def wanted(self, x, apart):
        """The hand that's next. He stays with it until a paw has been there."""
        def far(one):
            out = (84 if one.high else 49) + apart
            return min((abs(d) for d in (one.reach_x - x + out, one.reach_x - x - out) if -16 < d < 100), default=999)
        if self.next_one in self.todo and far(self.next_one) < 999:
            return self.next_one
        some = [one for one in self.todo if far(one) < 999 and self.lesson in (None, "high" if one.high else "low")]
        self.next_one = min(some, key=far) if some else None
        return self.next_one

    def show(self, dt):
        self.hints()
        self.visits(dt)
        g, pal = self.giant, self.pal
        apart = 78 * pal.meets if pal else 0
        g.x = self.camera + self.feet - apart
        if self.lying <= 0 and self.mode == "street":
            g.lean = self.leans() + (LEAN * pal.meets if pal else 0)
        if pal and pal.meets == 1:
            pal.x, pal.arm = self.camera + self.feet + apart, [0, self.up]
            pal.lean = g.lean - 2 * LEAN if self.lying <= 0 else g.lean
            pal.low = self.low
        if pal:
            pal.settle()
        g.low = self.low
        g.nod = 0.12 * self.quick / RUN * 40 - g.lean * 0.15
        wild = max(0, abs(g.lean) - 26) / 16 if self.lying <= 0 else 0
        for side in (0, 1) if self.mode != "dance" else ():     # while it dances the paws go up when he hits something
            g.arm[side] = self.up + min(1, wild) * 0.45 * (1 + math.sin(self.time * 17 + side * 2.6)) * (1 - self.up)
        g.settle()
        self.long.x, self.long.y, self.long.angle = g.x, GROUND + 3, g.lean * 0.12
        self.light.x = self.camera + 320
        # the two who walk along
        for i, one in enumerate(self.friends if self.mode != "caught" else ()):
            if self.lying > 0:
                x, y = g.spot((-18, 18)[i], 90 + 40 * i)
                to, dy = clamp(x, self.camera + 20, self.camera + 620), GROUND - 2 + 4 * i
            else:
                to, dy = g.x + (-104, 104)[i] * (0.75 if self.props and g.lean * (i - 0.5) > 8 else 1), 270
            one.x += clamp(to - one.x, -330 * dt, 330 * dt)
            one.y += clamp(dy - one.y, -90 * dt, 90 * dt)

    # ---- the round

    def play(self):
        self.call("Run right, under its head!")
        yield 0.8
        self.mode, self.easy, self.gust, self.props = "street", 0.55, 99, True
        for side in (1, -1):                           # first once to each side, and it can't fall yet
            self.says = "Run %s, under its head!" % ("right" if side > 0 else "left")
            self.told()
            self.steady, self.tipping, self.learned = 0, 90 * side, 0
            yield self.until(lambda: self.leans() * side > 9, 2)
            yield self.until(lambda: self.quick * side > 30, 8)
            self.steady = 1
            yield self.until(lambda: abs(self.leans()) < 4, 4)
            yield 0.5
        self.learned = max(self.learned, 2)
        self.scroll = 60
        for self.lesson, says in (("high", "Hold %s for the high hands!"), ("low", "Let go of %s for the low hands!")):
            self.says = says % ("the button" if self.by_mouse else "Space")
            self.told()
            yield self.until(lambda: not self.lesson, 9)
        self.lesson, self.says = None, Giant.says
        self.told()
        self.clock, self.easy, self.gust, self.props = 58, 1 - 0.12 * self.lost_rounds, 0, False
        self.after(9, self.friends[0].say, "Swing right at a hand, that counts double!", 3)
        while self.clock > 34:
            k = (58 - self.clock) / 24
            self.fall = 1.1 + 0.6 * k
            self.steady = min(1, 0.8 - 0.35 * k + 0.15 * self.lost_rounds + 0.08 * min(3, self.falls))
            yield
        yield from self.strings()
        yield self.until(lambda: self.clock < 17.5 and self.lying <= 0)
        self.fall = 1.2
        yield from self.capybara()
        yield self.until(lambda: self.lying <= 0 and self.clock < 1)
        yield from self.harbor()

    def time_up(self):
        self.clock = 0.01

    def demo(self):
        """It leans and he runs under it. Then the paws go up to a hand on a balcony, and down to one on the street."""
        self.somebody(311, True, 1)
        self.somebody(405, False, 1)
        high, low = self.todo[-2:]
        while self.time < 6.4:
            soon = self.leans() + math.degrees(self.tipping / TALL) * 0.35
            if self.time > 1.5 and abs(soon) > 3:
                self.hold("right" if soon > 0 else "left", 0.1)
            here = self.camera + self.feet
            if high in self.todo and abs(high.reach_x - here + 84) < 34 or self.raised and low in self.todo and abs(abs(low.reach_x - here) - 49) > 12 and self.time < 5:
                self.hold("space", 0.15)
            yield 0.1
