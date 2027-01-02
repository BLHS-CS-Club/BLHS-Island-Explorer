"""AAPI Club, year 2: Tinikling, the dance from the Philippines between bamboo poles. They go open, open, shut, and only what he takes out with him counts."""
import math
import random

from minigame import Actor, Game, KeyPlate, Words, clamp, people, pictures

HOLD = ("open", "shut", "happy")
pictures("poles_back.png", 80, 76, ["back%d_%s" % (n, p) for p in HOLD for n in range(7)], whole=True)
pictures("poles_front.png", 80, 76, ["front%d_%s" % (n, p) for p in HOLD for n in range(7)], whole=True)
pictures("poles_bamboo.png", 16, 126, "bamboo bamboo_red bamboo_teal bamboo_gold bamboo_glows_red", whole=True)
pictures("poles_thor.png", 100, 84, "thor_ouch thor_tail thor_lands thor_apart", whole=True)
pictures("poles_bird.png", 40, 40, "bird bird_pecks bird_up bird_down", whole=True)
RUNNERS = people("boy-hoodie boy-black-hoodie girl-braids boy-letterman girl-curls girl-red-braids boy-green-hoodie girl-headscarf boy-backpack girl-goggles")

SIDES = ("south", "south-east", "east", "north-east", "north", "north-west", "west", "south-west")
PAIRS, FIRST, WIDE = 7, 44, 92                         # the middle of the first pair, and how far apart they are
FLOOR = 226                                            # where his feet are
APART, SHUT = 18, 5                                    # how far each pole is from the middle
HOP, TURN, AIR = 0.14, 0.27, 0.34
WORTH = (2, 3, 4, 5)                                   # what the first turn in a pair is worth, the second, the third and every one after it
# when, how long open open shut takes, and how many beats later the next pair opens
PARTS = ((0, 2.7, 0), (18, 2.4, 2), (36, 2.1, 2), (54, 1.8, 2), (72, 1.6, 2))
RUN = 86
LOW = 264                                              # where the keys and what went wrong hang: on the floor in front of his feet, where nobody has a face
HIGH = 104                                             # and what went right, over the heads
# like a traffic light: what the poles look like while they're open, in the last beat before they shut, and shut
DAY = (("bamboo", None), ("bamboo", "#ffae54"), ("bamboo_glows_red", None))
NIGHT = (("bamboo_teal", None), ("bamboo_gold", None), ("bamboo_glows_red", None))
GLOW = ("#5fe6d6", "#ffd36b", "#ff6a5a")
# the way over the pier. o is a pair that's open, and over x he has to jump
PIER = "ooooxoooxooxoxoooxxooxoo"


class Pair:
    """Two bamboo poles and the two people who hold them. They knock on the floor twice, and then they clap them together."""

    def __init__(self, game, n, x):
        self.game, self.n, self.x, self.late = game, n, x, 0
        self.poles = [Actor("bamboo", x + s * APART, 300, layer="floor", shadow=False) for s in (-1, 1)]
        self.back = Actor("back%d_open" % (n % 7), x, 178, shadow=False, hops=False)
        self.front = Actor("front%d_open" % ((n * 3 + 1) % 7), x, 326, shadow=False, hops=False)
        self.apart, self.jumps, self.rests, self.red, self.count, self.light, self.held = APART, 0, 0, False, 0, 0, "open"
        self.glow = None

    def part(self):
        """Where it is in its own three beats, from 0 to 3."""
        return (self.game.phase * 3 - self.late * self.n) % 3

    def left(self):
        """In how many seconds it shuts, or less than nothing while it's shut."""
        return (2 - self.part()) * self.game.beat

    def open(self):
        return self.rests > self.game.time or self.part() < 2 or not self.game.moves_on

    def step(self, dt):
        game, part = self.game, self.part()
        if not game.moves_on or self.rests > game.time:
            want, high = SHUT if game.shown == 2 else APART, 0
        elif part < 2:
            want = APART - (1.6 * math.sin(game.time * 70) if self.left() < 0.17 else 0)
            high = 6 * abs(math.sin((part % 1) * 3.14))
        else:
            want, high = SHUT, 0
        self.apart += clamp(want - self.apart, -330 * dt, 190 * dt)
        for s, pole in zip((-1, 1), self.poles):
            pole.x, pole.z = self.x + s * self.apart, high
        light = game.shown if not game.moves_on else 0 if self.rests > game.time else min(2, int(part))
        if light != self.light:
            self.looks(light)
        held = "happy" if self.rests > game.time else "open" if self.apart > 11 else "shut"
        if held != self.held:
            self.held = held
            self.back.picture = "back%d_%s" % (self.n % 7, held)
            self.front.picture = "front%d_%s" % ((self.n * 3 + 1) % 7, held)
        self.back.z = self.front.z = high * 0.35
        count = int(part)
        if count != self.count and game.moves_on and self.rests <= game.time:
            self.count = count
            game.knocks(self, count)

    def looks(self, light):
        """Yellow is open, orange is the last beat, and red is shut."""
        self.light = light
        for pole in self.poles:
            pole.picture, pole.tint = (NIGHT if self.game.dark else DAY)[light]
        if self.glow:
            self.glow.tint = GLOW[light]

    def away(self):
        for one in self.poles + [self.back, self.front] + ([self.glow] if self.glow else []):
            one.remove()


class Poles(Game):
    title = "Tinikling"
    how = "Hop in between the poles, turn around, and hop out before they shut. Every turn is worth more than the last one."
    controls = [("left right", "hop in and out"), ("space", "turn"), ("up", "jump over shut poles"), ("mouse", "click where he should go")]
    arrows_by = "click"
    goals = (40, 250, 440)
    sounds_like = "beach"
    backs = [("poles_sunset", -42, 0)]
    moves = []
    school = "At the Community Cultural Celebration in spring, the AAPI Club from Sumner danced Tinikling. It's named after a bird, the tikling."

    def start(self):
        self.hall = Actor("poles_hall", 320, -42, layer="floor", joint="top", shadow=False)
        self.hall_dark = Actor("poles_dark", 320, -41, layer="floor", joint="top", alpha=0, shadow=False)
        self.slower = 1
        self.tip, self.word, self.word_until, self.way, self.did = None, None, 0, 1, 0
        self.double, self.jump_tries = None, 0
        self.beat, self.easy, self.phase, self.moves_on, self.dark, self.running = 0.9, 1 + 0.15 * self.lost_rounds, 0.0, False, False, False
        self.pairs = [Pair(self, n, FIRST + WIDE * n) for n in range(PAIRS)]
        self.thor = Actor("thor", self.x_of(6), FLOOR, face="south")
        self.bird = Actor("bird", self.x_of(9), FLOOR + 4, shadow=True, hops=False, lit=True)
        self.spot, self.does_, self.until_, self.bank, self.turns, self.queue = 6, "stands", 0, 0, 0, None
        self.number, self.steps, self.taught, self.score = None, 0, 0, 0
        self.bird_spot, self.bird_next, self.dust, self.clock_from, self.red = 9, 0, [], None, None
        self.caught_n, self.friends, self.sneaker, self.best_one, self.lost_shoe = 0, [], None, 0, False
        self.gate = Actor("poles_gate", 482, -12, layer="floor", shadow=False)
        self.dusts = [Actor("puff", random.randint(300, 620), random.randint(60, 290), scale=0.14, alpha=0.5, tint="#ffd9a0", layer="floor", shadow=False) for n in range(16)]
        self.white = None
        self.tip = KeyPlate(None, "", None, self.thor.x, LOW)

    def tells(self, text, good=False):
        """What went right is over the heads, and what went wrong is where the key was."""
        if self.word:
            self.word.remove()
        self.word = Words(text, self.thor.x, HIGH if good else LOW, 2, "#ffe08a" if good else "#ffb09a", plate=True)
        self.in_front(self.word, len(text) * 4.3 + 12)
        self.word.pop(1.2)
        self.word_until, self.word_good = self.time + 1.1, good

    def in_front(self, words, half):
        """Right in front of him, and never over the edge of the picture."""
        words.x = self.camera + clamp(self.thor.x - self.camera, half, 640 - half)

    # ---- where things are

    def x_of(self, spot):
        """Odd spots are inside of a pair, and even ones are between two of them."""
        return FIRST + (spot - 1) * WIDE / 2

    def inside(self, spot=None):
        spot = self.spot if spot is None else spot
        n = (spot - 1) // 2
        return self.pairs[n] if spot % 2 and 0 <= n < len(self.pairs) else None

    # ---- his feet

    def press(self, key):
        if key == "down":
            key = "space"
        if key in ("left", "right", "up", "space"):
            self.slower, self.did = 1, self.time
            self.wants(key)

    def click(self, x, y, thing):
        self.did = self.time
        self.slower = 1.6                             # a mouse has a way to go before every click, so the poles give it time
        dx, dy = x + 0 - self.thor.x, y - self.thor.y
        if dy < -58 and abs(dx) < 60:
            self.wants("up")
        else:
            self.wants("space" if abs(dx) < 25 else "right" if dx > 0 else "left")

    def wants(self, key):
        """One step after the other. What he presses a moment too early waits for its turn."""
        if self.does_ in ("stands", "apart") or self.does_ == "turns" and self.until_ - self.time < 0.05:
            self.does(key)
        elif self.does_ in ("hops", "turns") and self.until_ - self.time < 0.2:
            self.queue = key

    def does(self, key):
        self.queue = None
        if self.running:
            return self.runs(key)
        pair = self.inside()
        if key in ("left", "right"):
            to = self.spot + (1 if key == "right" else -1)
            if not 1 <= to <= PAIRS * 2 - 1:
                return self.thor.wiggle()
            there = self.inside(to)
            if there and not there.open():
                return self.bounces(there, key)
            self.hops_to(to, key)
        elif key == "space" and pair and self.does_ != "apart":
            self.does_, self.until_ = "turns", self.time + TURN
            self.sound("feet")
            self.turns += 1
            if self.moves_on or self.turns == 1:       # as long as nothing can shut, turning isn't worth anything
                self.gets(WORTH[min(self.turns, 4) - 1])
        elif key == "up" and pair:
            self.does_, self.until_ = "jumps", self.time + AIR
            self.thor.jump(34, AIR)
            self.sound("feet")
        elif key in ("space", "up"):
            self.thor.hop(8, 0.2)

    def hops_to(self, to, key):
        was = self.inside()
        self.spot, self.does_, self.until_, self.from_ = to, "hops", self.time + HOP, was
        self.look("thor", "east" if key == "right" else "west")
        self.thor.glide(self.x_of(to), FLOOR, HOP)
        self.thor.hop(13, HOP)
        self.sound("feet")
        if was:
            left = was.left()
            if self.moves_on and was.rests < self.time and -self.beat * 0.6 < left < 0.1:
                self.the_tail(was)
            self.takes_out()

    def look(self, picture, face="south"):
        self.thor.picture = picture
        self.thor.face = face if picture == "thor" else None

    def bounces(self, there, key):
        """They're shut, and shut poles don't let anybody in."""
        self.does_, self.until_ = "sits", self.time + 0.55
        side = 1 if key == "right" else -1
        self.thor.toss(self.x_of(self.spot) + side * 12, FLOOR, 0.12, 8)
        self.after(0.14, self.thor.glide, self.x_of(self.spot), FLOOR, 0.14)
        self.look("thor", "south")
        self.thor.wiggle()
        self.sound("bump")
        self.bump("Red is shut!")

    def bump(self, why="Red is shut!"):
        """Now and then it's for free, but whoever just presses everything runs into poles all the time, and that costs more and more."""
        self.bumps += 1
        self.easy = min(1.7, self.easy + 0.05)
        self.clean = 0
        # the first star stays his once he has it, only not when he bumps into everything
        n = clamp(4 * int(self.bumps - 1), 0, min(20, max(0, self.steps - (self.goals[0] if self.most >= self.goals[0] and self.bumps < 4 else 0))))
        self.steps -= n
        self.score = self.steps
        self.tells(why + (" -%d" % n if n else ""))
        self.told()

    clean, bumps, most = 0, 0, 0                                # how many times in a row nothing went wrong, and how often it did

    def gets(self, n):
        """What he has in his paws so far. It isn't his before he's outside."""
        pair = self.inside()
        self.bank += n * (2 if pair and pair.red else 1)
        if not self.number:
            self.number = Words("", 0, 0, 2, "#ffe08a", plate=True)
        self.number.text = "+%d" % self.bank
        self.number.color = "#ffe08a" if self.bank < 14 else "#ffc23c"
        self.number.pop(1.3)

    def takes_out(self):
        pair = self.from_
        if self.steps and not self.moves_on:
            self.bank = 0                              # nothing can go wrong yet, so there's nothing to get either
        elif self.moves_on:
            self.bank = max(1, self.bank)              # in and out again is one step too
        if self.bank:
            self.clean += 1
            self.bank += min(self.clean - 1, 6)
            if self.clean in (4, 8, 16, 32):
                self.tells("%d in a row!" % self.clean, True)
            if self.number:
                self.number.text = "+%d" % self.bank
            self.steps += self.bank
            self.best_one = max(self.best_one, self.bank)
            self.score = self.steps
            self.told()
            if self.number:
                number, self.number = self.number, None
                number.glide(320, 40, 0.4)
                number.grow(0.6, 0.4)
                self.after(0.42, number.remove)
            self.sound("pick" if self.bank < 12 else "right")
            if self.bank >= 14:
                self.burst("stars", (self.thor.x, self.thor.y - 40), 8)
                self.cheers(pair)
            if self.turns > 2:
                self.easy = max(0.75, self.easy - 0.03)
            if pair.red:
                self.gives_red(pair)
        self.bank = self.turns = 0
        pair.jumps = 0

    def cheers(self, pair):
        pair.back.hop(8)
        pair.front.hop(6)

    def the_tail(self, pair):
        """Everything was out but the tail."""
        self.bank += 2
        self.tells("Close one! +2", True)
        self.sound("boing")
        self.look("thor_tail")
        self.until_ = self.time + 0.3
        self.freeze(0.05)

    def caught(self, pair):
        """The poles have his foot. Half of what he had is gone, and he hops on one leg."""
        self.caught_n += 1
        self.does_, self.until_ = "ouch", self.time + 1.1
        self.look("thor_ouch")
        self.thor.stop()
        self.sound("ouch")
        self.shake(4, 0.2)
        self.burst("dust", (self.thor.x, FLOOR), 8)
        if self.number:
            number, self.number = self.number, None
            number.color = "#ff8a7a"
            number.glide(number.x, FLOOR + 20, 0.35)
            self.after(0.4, number.remove)
        if self.jumps_now:
            self.jump_tries, self.jumps_now = self.jump_tries + 1, False
        half = self.bank // 2
        self.steps += half
        self.score = self.steps
        self.told()
        self.clean = self.bank = self.turns = 0
        self.easy = min(1.7, self.easy + 0.1)
        pair.jumps = 0
        to = self.spot + (1 if self.spot < PAIRS * 2 - 1 else -1)
        self.spot = to
        self.thor.glide(self.x_of(to), FLOOR, 0.3)
        for k in range(4):
            self.after(0.25 * k, self.thor.hop, 9, 0.22)
        self.tells("Too late! Half of it: +%d" % half if half else "Too late!")

    # ---- the poles

    def wood(self, word):
        """The poles are loud while he finds the beat, and softer the longer he dances."""
        self.sound(word + ("" if self.time < 20 else "_soft" if self.time < 50 else "_far"))

    def knocks(self, pair, count):
        """They hit the floor on one and on two, and on three they clap. Whoever is in there with both feet on the floor gets caught."""
        near = abs(pair.x - self.thor.x) < WIDE * 0.8
        if count == 2:
            if near or pair.late == 0 and pair.n == 3:
                self.wood("clack")
            self.puffs(pair)
            if self.inside() is pair and not self.running and self.does_ != "hops":
                if self.does_ == "jumps" and self.thor.z > 4:
                    self.over_it(pair)
                else:
                    self.pending = (pair, self.time + 0.12 + 0.05 * min(2, self.lost_rounds))
        elif near:
            self.wood("knock_low" if count == 0 else "knock_high")

    pending = None

    def puffs(self, pair):
        if not self.running and abs(pair.x - self.thor.x) < 150:
            self.burst("dust", (pair.x, 262), 3)

    def over_it(self, pair):
        """He jumped, and he comes down with one foot on each side of the shut poles."""
        pair.jumps += 1
        self.does_, self.until_ = "apart", self.time + self.beat
        self.after(max(0.02, self.thor.z / 300), self.look, "thor_apart")
        self.gets(3)
        self.sound("feet")
        self.taught = max(self.taught, 2)
        self.easy_pair = pair
        if pair.jumps == 3:
            pair.back.say("We can't anymore!", 1.5)
            pair.rests = self.time + 3.2
            self.after(0.5, self.throws_out, pair)

    def throws_out(self, pair):
        if self.inside() is pair and not self.running:
            self.does_ = "stands"
            self.hops_to(self.spot + (1 if self.spot < PAIRS * 2 - 1 else -1), "right" if self.spot < PAIRS * 2 - 1 else "left")

    def gives_red(self, was=None):
        """One pair counts twice, and when he has danced it, it's another one."""
        if was:
            was.red = False
        there = [p for p in self.pairs if p is not was and 1 < abs(p.x - self.thor.x) / WIDE < 5]
        self.red = random.choice(there)
        self.red.red = True
        if not self.double:
            self.double = Words("x2", 0, 0, 2, "#ffe08a", plate=True, layer="floor")
        self.double.x, self.double.y = self.red.x, 204
        self.double.alpha = 1
        self.double.pop(1.5)

    # ---- from the hall in the evening to the pier

    def told(self):
        if self.running:
            text = "Run right! Jump over the red poles"
        elif self.red and self.red.red:
            text = "Hop in, turn, hop out. x2 counts twice"
        else:
            text = "Hop in, turn, hop out before red"
        self.most = max(self.most, self.steps)
        self.call(text, "%d steps" % self.steps)

    def play(self):
        yield from self.first()
        self.told()
        self.moves_on, self.phase, self.clock_from = True, 2.0 / 3, self.time
        now = 0
        for n, (when, seconds, late) in enumerate(PARTS):
            yield self.until(lambda: self.time - self.clock_from >= when)
            if n == 1:
                yield from self.pause("Now one after the other!", late)
                self.teach = True
            for p in self.pairs:
                p.late = late
            self.period = seconds
            if n == 2:
                self.gives_red()
            if n == 3:
                yield from self.night()
        yield self.until(lambda: self.time - self.clock_from >= RUN)
        yield from self.the_run()

    period, teach = PARTS[0][1], False

    def pause(self, text, late):
        """Everybody takes a breath, and then they start together."""
        yield self.until(lambda: self.phase % 1 > 0.97 or self.phase % 1 < 0.03, 2)
        self.moves_on = False
        self.pairs[2].back.say(text, 1.6)
        yield 1.0
        for p in self.pairs:
            p.late, p.count = late, 0
        self.phase, self.moves_on = 0.0, True

    def first(self):
        """One pair, and nothing goes wrong before he has been in and out once. Then he sees them shut."""
        self.call("Hop in between the poles")
        pair = self.pairs[3]
        self.bird.say("Follow me!", 2.5)
        yield 0.5
        self.tip.show("right", "Hop in")
        yield self.until(lambda: self.spot == 7)
        self.tip.show()
        self.call("Turn around in there")
        yield 0.2
        self.tip.show("space", "Turn")
        yield self.until(lambda: self.turns or self.spot != 7)
        self.tip.show()
        self.call("And hop out")
        yield 0.3
        self.tip.show("right", "Hop out")
        yield self.until(lambda: self.spot % 2 == 0, 14)
        if self.spot % 2:
            self.hops_to(8, "right")
        self.tip.show()
        self.call("Red means shut")
        for light in (1, 2):
            self.shown = light
            self.sound("clack" if light > 1 else "knock_high")
            if light > 1:
                self.shake(3, 0.15)
            yield 0.9
        self.shown = 0

    def night(self):
        """The sun's gone, the gate falls shut, and the paint on the poles begins to glow."""
        self.moves_on = False
        for p in self.pairs:
            p.red = False
        self.double.alpha = 0
        self.gate.glide(482, 166, 0.22)
        yield 0.22
        self.sound("gate")
        self.shake(8, 0.4)
        self.hall_dark.alpha = 1
        self.dark = True
        for p in self.pairs:
            p.back.tint = p.front.tint = "#4a427c"
            for pole in p.poles:
                pole.alpha = 0
        self.thor.tint = "#d6d2f4"
        self.bird.tint = "#d4c4e0"
        for d in self.dusts:
            d.alpha = 0
        self.call()
        yield 1.3
        for n, p in enumerate(self.pairs):
            p.looks(0)
            p.glow = Actor("lamp_glow", p.x, 262, scale=2.4, alpha=0, layer="floor", tint=GLOW[0], shadow=False)
            for pole in p.poles:
                pole.alpha = 1
            p.glow.alpha = 0.6
            self.sound("knock_low" if n % 3 < 2 else "clack")
            yield 0.13
        self.gate.y = 166
        self.told()
        self.gives_red()
        for p in self.pairs:
            p.count = 0
        self.phase, self.moves_on = 0.0, True

    # ---- the run

    def the_run(self):
        """The gate bursts open and they're outside, and every pair shuts right behind him."""
        self.moves_on = False
        self.does_ = "waits"
        if self.number:
            self.number.remove()
            self.number = None
        self.call()
        self.red = None
        self.double.remove()
        for n in range(3):
            self.sound("gate")
            self.shake(4 + 2 * n, 0.2)
            yield 0.42
        self.white = Actor("puff", 320, 400, scale=60, layer="air", shadow=False)
        self.sound("burst")
        self.shake(9, 0.4)
        yield 0.1
        for p in self.pairs:
            p.away()
        for d in self.dusts:
            d.remove()
        self.dusts = []
        self.gate.remove()
        self.hall.remove()
        self.hall_dark.remove()
        self.pairs, self.running, self.dark = [], True, False
        self.thor.stop()
        self.thor.tint, self.bird.tint = "#ffd9c0", "#ffd9c0"
        self.bounds = (0, 100, 4200, 300)
        self.boards = [Actor("poles_pier", 255 + 558 * n, 170, layer="floor", joint="top", shadow=False) for n in range(6)]
        self.spot, self.x0 = 0, 180
        self.thor.x, self.thor.y = self.pier_x(0), 236
        self.look("thor", "east")
        self.bird.x, self.bird.y = self.thor.x + 92, 238
        self.follow(self.thor, 90)
        for n in range(8):
            self.builds(n)
        self.white.grow(0.1, 0.35)
        self.after(0.35, self.white.remove)
        self.does_, self.until_ = "stands", 0
        self.told()
        self.wave, self.pace, self.falls, self.passed = -2.4, 0.74 + 0.1 * self.lost_rounds, 0, 0
        while self.passed < len(PIER):
            yield
            self.chases()
        yield from self.the_end()

    def pier_x(self, spot):
        return self.x0 + spot * 46

    def builds(self, n):
        """The next pair on the pier. A shut one has to be jumped over."""
        if n >= len(PIER):
            return
        p = Pair(self, n, self.pier_x(n * 2 + 1))
        p.shut_ = PIER[n] == "x"
        p.back.tint = p.front.tint = "#ffd2b8"
        if p.shut_:
            p.apart = SHUT
            p.looks(2)
            p.back.picture = "back%d_shut" % (n % 7)
        self.pairs.append(p)

    def runs(self, key):
        """Right hops in and out again, and up jumps over a whole pair."""
        n = self.spot // 2
        there = next((p for p in self.pairs if p.n == n), None)
        if key == "up" and self.spot % 2 == 0:
            self.spot += 2
            self.does_, self.until_ = "hops", self.time + 0.26
            self.thor.glide(self.pier_x(self.spot), 236, 0.26)
            self.thor.jump(46, 0.26)
        elif key in ("right", "space", "up"):
            if self.spot % 2 == 0 and there and there.shut_:
                self.does_, self.until_ = "sits", self.time + 0.42
                self.thor.toss(self.thor.x + 14, 236, 0.1, 6)
                self.after(0.12, self.thor.glide, self.pier_x(self.spot), 236, 0.12)
                self.thor.wiggle()
                self.sound("bump")
                self.bump("Jump over red!")
                return
            self.spot += 1
            self.does_, self.until_ = "hops", self.time + 0.12
            self.thor.glide(self.pier_x(self.spot), 236, 0.12)
            self.thor.hop(12, 0.12)
        else:
            return
        self.look("thor", "east")
        self.sound("feet")
        while self.passed < self.spot // 2:
            self.passes(self.passed)
            self.passed += 1

    def passes(self, n):
        self.steps += 3
        self.score = self.steps
        self.told()
        who = Actor(RUNNERS[n % len(RUNNERS)], self.pier_x(n * 2) - 6, 210 + 18 * (n % 4), face="east", speed=190)
        who.lane, who.late = n % 4, 0.6 + 0.35 * (n % 5)
        who.jump(20, 0.35)
        self.friends.append(who)
        self.builds(n + 7)
        while self.pairs and self.pairs[0].n < n - 5:
            self.pairs.pop(0).away()

    def chases(self):
        """The clacks come closer from behind, one pair after the other."""
        self.wave += self.dt / self.pace
        self.pace = max(0.5, self.pace - 0.006 * self.dt)
        for p in self.pairs:
            if p.n <= self.wave and not getattr(p, "done", False):
                p.done = True
                self.wood("clack")
                self.shake(2, 0.08)
                self.burst("dust", (p.x, 262), 4)
                if p.n >= self.spot // 2 and self.passed < len(PIER):
                    self.gets_tail(p)
        self.wave = max(self.wave, self.spot / 2 - 3.2)

    def gets_tail(self, p):
        """They only get his tail, and it throws him two pairs further. Those two don't count."""
        self.falls += 1
        self.tells("Too slow!")
        self.pace += 0.1
        self.sound("boing")
        self.look("thor_tail")
        to = min(len(PIER) * 2, (p.n + 3) * 2)
        self.spot = to
        self.does_, self.until_ = "flies", self.time + 0.5
        self.thor.toss(self.pier_x(to), 236, 0.5, 60)
        self.shake(5, 0.2)
        while self.passed < to // 2:
            self.builds(self.passed + 7)
            self.passed += 1

    def the_end(self):
        """The last pair stays open, and all of them hop in together."""
        self.does_ = "waits"
        self.call()
        end = self.pier_x(len(PIER) * 2) + 90
        self.follow()
        last = Pair(self, 94, end)                      # somebody who isn't at one of the four pairs before it
        last.shut_ = False
        last.back.tint = last.front.tint = "#ffd2b8"
        self.pairs.append(last)
        self.bird.glide(end - 40, 238, 0.5)
        yield self.thor.go_to(end - 60, 238)
        yield 0.5
        for n, f in enumerate(self.friends):
            f.late = -1
        self.look("thor", "east")
        yield 0.5
        self.thor.toss(end, 236, 0.25, 30)
        yield 0.4
        self.look("thor_lands")
        self.cheer(None, 1.4)
        self.burst("confetti", (end, 150), 22)
        yield 0.6
        self.look("thor", "east")
        self.thor.toss(end + 66, 238, 0.25, 26)
        yield 0.5
        # the shoe somebody lost in the hall
        shoe = Actor("poles_sneaker", self.camera - 20, 220, rolls=True)
        yield shoe.toss(end, 262, 0.7, 90)
        for pole in last.poles:
            pole.glide(end + (4 if pole.x > end else -4), 300, 0.05)
        yield 0.05
        self.sound("clack")
        self.shake(4, 0.15)
        self.burst("dust", (end, 262), 8)
        yield 0.5
        yield self.bird.toss(self.thor.x, self.thor.y - 1, 0.5, 60, 62)
        self.finish("%d steps!" % self.steps, "Your best one was %d in one pair." % self.best_one if self.best_one else "In, in, out. That's the whole trick.")

    # ---- what goes on all the time

    def bird_goes(self, spot):
        if spot != self.bird_spot and not self.running:
            self.bird.flip = spot < self.bird_spot
            self.bird_spot = spot
            self.bird.toss(self.x_of(spot), FLOOR + 4, 0.2, 16)

    def update(self, dt):
        self.bumps = max(0, self.bumps - 0.09 * dt)    # after ten seconds a bump is forgotten
        now = self.time
        if self.moves_on:
            self.beat = self.period * self.easy * self.slower / 3
            self.phase += dt / (self.beat * 3)
        for p in self.pairs:
            if self.running:
                to = SHUT if getattr(p, "done", False) or p.shut_ else APART
                p.apart += clamp(to - p.apart, -330 * dt, 190 * dt)
                for s, pole in zip((-1, 1), p.poles):
                    pole.x = p.x + s * p.apart
            else:
                p.step(dt)
        self.his_steps(now)
        self.the_bird(now)
        self.keys(now)
        self.the_air(now, dt)

    def his_steps(self, now):
        if self.number:
            # in the gap next to him, because right over him it lies on the face of whoever holds the poles
            self.number.x, self.number.y = self.thor.x + (46 if self.thor.x < 560 else -46), FLOOR - 92
        if self.double and self.red and self.red.red and not self.running:
            self.double.alpha = 0 if self.inside() is self.red else 1           # it would lie on his face
        if self.pending and now >= self.pending[1]:
            pair, _ = self.pending
            self.pending = None
            if self.inside() is pair and self.does_ in ("stands", "turns", "jumps") and not self.running:
                if self.does_ == "jumps" and self.thor.z > 2:
                    self.over_it(pair)
                else:
                    self.caught(pair)
        if self.does_ == "turns":
            t = 1 - (self.until_ - now) / TURN
            self.look("thor", SIDES[int(clamp(t, 0, 0.99) * 8)])
        if now >= self.until_ and self.does_ not in ("stands", "waits"):
            pair = self.inside() if not self.running else None
            if self.does_ == "apart" and pair and not pair.open():
                return
            was, self.does_ = self.does_, "stands"
            self.look("thor", "south" if not self.running else "east")
            if was in ("hops", "turns", "apart") and self.queue:
                self.does(self.queue)
            if pair and self.does_ == "stands" and self.moves_on and not pair.open() and pair.rests < now and not self.pending and was == "hops":
                self.pending = (pair, now)

    def the_bird(self, now):
        """It's always one pair ahead of him, it does what's right, and it never gets caught."""
        if self.running:
            if self.bird.x < self.thor.x + 100 and self.bird._trip is None and self.does_ != "waits":
                self.bird.toss(self.bird.x + 92, 238, 0.3, 26)
        elif self.moves_on and now > self.bird_next:
            self.bird_next = now + 0.1
            want = clamp(self.spot + (self.way if self.spot % 2 == 0 else 2 * self.way), 1, PAIRS * 2 - 1)
            if want == self.spot:                       # he's in the last pair, so it waits where he hops out
                want -= self.way
            pair = self.pairs[(self.bird_spot - 1) // 2] if self.bird_spot % 2 else None
            if pair and 0 < pair.left() < 0.14 and pair.rests < now:
                self.bird.toss(self.bird.x, FLOOR + 4, 0.4, 34)
                self.bird_next = now + 0.4
            elif self.bird_spot != want and self.bird._trip is None:
                # where he is it would sit on his shirt, so from there it goes right away
                if want % 2 == 0 or self.bird_spot == self.spot or self.pairs[want // 2].left() > 0.4:
                    self.bird_goes(want)
        self.bird.picture = ("bird_up" if int(now * 11) % 2 else "bird_down") if self.bird.z > 3 else "bird_pecks" if self.does_ == "waits" and int(now * 3) % 5 == 0 else "bird"

    def keys(self, now):
        """The next key hangs in front of his feet. Once he has the hang of it it's gone, and it comes back when something goes wrong or he waits."""
        if self.word and now > self.word_until:
            self.word.remove()
            self.word = None
        self.in_front(self.tip, 56)
        if self.word:
            self.in_front(self.word, len(self.word.text) * 4.3 + 12)
        if self.running:
            return self.keys_outside(now)
        if not self.moves_on:
            if self.clock_from is not None:
                self.tip.show()
            return
        if self.red and self.red.red and self.spot % 2 == 0:
            self.way = 1 if self.red.x > self.thor.x else -1
        if not 1 <= self.spot + self.way <= PAIRS * 2 - 1:
            self.way = -self.way
        if self.word and not self.word_good or self.does_ not in ("stands", "turns", "hops"):
            return self.tip.show()
        pair, arrow = self.inside(), "right" if self.way > 0 else "left"
        helps = self.clean < 5 or now - self.did > 2.5
        # jumping over them is for somebody who can already do the rest
        jump = self.teach and self.taught < 2 and self.jump_tries < 2 and self.clean >= 5
        if not pair:
            there = self.inside(self.spot + self.way)
            self.jumps_now = jump
            self.tip.show(*((arrow, "Hop in", there.left() > self.beat * 0.9) if helps else ()))
        elif self.jumps_now and self.turns:
            self.tip.show("up", "Jump over them", pair.left() < 0.34)
        elif not helps and self.turns:
            self.tip.show()
        elif pair.left() > self.beat or not self.turns and pair.left() > self.beat * 0.6:
            self.tip.show("space", "Turn")
        else:
            self.tip.show(arrow, "Hop out")

    jumps_now, shown = False, 0                        # shown is how the poles look while nobody moves them

    def keys_outside(self, now):
        """Out on the pier it's only run and jump."""
        there = next((p for p in self.pairs if p.n == self.spot // 2), None)
        if self.does_ == "waits" or self.does_ == "flies" or self.word or not there:
            self.tip.show()
        elif there.shut_ and self.spot % 2 == 0:
            self.tip.show("up", "Jump")
        elif self.passed < 4 or self.falls or now - self.did > 1:
            self.tip.show("right", "Run")
        else:
            self.tip.show()

    def the_air(self, now, dt):
        for n, d in enumerate(self.dusts):
            d.x += (6 + n % 5) * dt
            d.y -= (4 + n % 3) * dt
            if d.y < 40:
                d.x, d.y = random.randint(300, 600), 290
        for p in self.pairs:
            if p.glow:
                p.glow.alpha = (0.75 if p.apart < 9 else 0.45) + 0.05 * math.sin(now * 5 + p.n)
        if self.friends:
            for n, f in enumerate(self.friends):
                f.late -= dt
                if f.late <= 0 and f.x < self.thor.x - 40 - 22 * (n % 9) - 6 * f.lane:
                    f.x = min(self.thor.x - 40 - 22 * (n % 9), f.x + 235 * dt)
            if len(self.friends) > 12:
                far = min(self.friends, key=lambda f: f.x)
                if far.x < self.camera - 60:
                    self.friends.remove(far)
                    far.remove()

    def demo(self):
        yield 1.2
        for key in ("right", "space", "right"):
            yield self.tap(key)
            yield 0.9
        way = "left"                                   # back and forth in the middle, so the sign is never in front of him
        while True:
            yield self.until(lambda: self.moves_on and self.pairs[3].part() < 0.3)
            for key in (way, "space", way):
                yield self.tap(key)
                yield 0.28
            way = "right" if way == "left" else "left"
