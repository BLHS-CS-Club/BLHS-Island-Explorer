"""What Thor swings on in year one, and how he flies. The dots show where he'd go, and the number on top of them says how many flips fit in there."""
import math

from minigame import Actor, Box, KeyPlate, Words, clamp, pictures

from hall import ARMS, LATE, Girl

pictures("thor_hangs.png", 72, 81, "hang1 hang2 hang3 hang4 hang5", whole=True)      # his legs all the way back, straight, all the way forward

G = 520                                                # how fast he falls
BACK = -65                                             # how far back he is when he gets hold of a bar
LOW, HIGH, MAT, FOAM = 168, 128, 236, 262              # how high up the two bars are, the mats and the foam
NEEDS = (0.42, 0.70, 0.95, 1.2)                        # one flip takes that many seconds, and two, three and four
COLORS = ("#ffffff", "#fff0b8", "#ffd23f", "#ff9a3c", "#ff6fa8")
GOOD = 16, 84                                          # let go between these and it's right, and that's when the plate is bright
MOST = 9                                               # after so many times around on the clock nobody can hold on any more
FEET = {"thor": 34, "thor_tuck": 21}                   # how far his feet are from his middle, and 38 when he hangs


def heap(x, first):
    """A few cubes in front of something, so it stands in the foam and not on it."""
    return Actor("foam_a" if first else "foam_b", x, 262, z=-34 if first else -38, shadow=False)


def bird(game, x, y, far, seconds=2.4):
    """A pigeon on its way."""
    it = Actor("pigeon-up", x, 252, z=252 - y, flip=far < 0, shadow=False)

    def flaps():
        while not it.gone:
            it.picture = "pigeon-down" if it.picture == "pigeon-up" else "pigeon-up"
            yield 0.1
    game.run(flaps())
    it.toss(x + far, 252, seconds, 60, z=252 - y + 70)
    game.after(seconds, it.remove)


class Post:
    """A bar on a steel post. The low one and the high one take turns, like the real ones."""
    lands, does = False, "swings"
    AIR = ((16, 0.42), (42, 0.70), (64, 0.95), (84, 1.2))        # how far around he is, and how long he's in the air then
    far = 60                                                     # when he falls he lands at most this far to the left of it

    def __init__(self, game, x, y=LOW):
        self.game, self.x, self.y, self.wide = game, x, y, 0
        self.things = [Actor("post_low" if y == LOW else "post_high", x, 246, z=-22, shadow=False), heap(x + 4, y == LOW)]

    def at(self, later=0):
        """Where the bar is in so many seconds."""
        return self.x, self.y

    def spot(self, later=0):
        """Where his middle has to be to get hold of it."""
        x, y = self.at(later)
        return x - ARMS * 0.9, y + ARMS * 0.43

    def flips(self, rounds, seconds):
        """The later he lets go, the longer he flies, and the more fit in."""
        return sum(seconds >= n for n in NEEDS)

    def sits(self):
        """Somebody was here first."""
        self.bird = Actor("pigeon", self.x, 247, z=247 - self.y + 7, shadow=False)
        self.things.append(self.bird)

    def comes(self):
        """He's on his way over here."""
        if self.bird:
            self.things.remove(self.bird)
            self.bird.remove()
            bird(self.game, self.x, self.y - 8, 260, 1.5)
            self.bird = None
            self.game.sound("flap")

    bird = None

    def taken(self):
        self.things[0].wiggle()

    def step(self, dt):
        """The ones that move do it in here."""

    def remove(self):
        for thing in self.things:
            thing.remove()


class Mat(Post):
    """Something soft and orange to stand on."""
    lands, does = True, "stands"

    def __init__(self, game, x, deep=True):
        self.game, self.x, self.y = game, x, MAT
        self.things = [Actor("mat", x, 249, z=-17, shadow=False)] + ([heap(x - 44, True), heap(x + 40, False)] if deep else [])

    def spot(self, later=0):
        return self.x - 18, MAT - 38


class Held(Post):
    """One post is loose, so two of the team hold it up, and they can't stand still."""

    def __init__(self, game, x, y=146):
        self.game, self.home, self.x, self.y, self.since = game, x, x, y, game.time
        self.post = Actor("post_low", x, 245, z=245 - y - 100, shadow=False)
        self.girls = [Girl(who, x + d, at, z=6, shadow=False) for who, d, at in (("team_braids", -20, 243), ("team_curls", 20, 247))]
        self.heap = heap(x, True)
        self.things = [self.post, self.heap] + self.girls

    def at(self, later=0):
        return self.home + 30 * math.sin((self.game.time - self.since + later) * 1.5), self.y

    def taken(self):
        self.girls[0].hop(5)
        self.girls[1].hop(5)

    def step(self, dt):
        was, self.x = self.x, self.at()[0]
        for girl, d in zip(self.girls, (-20, 20)):
            girl.x, girl.flip = self.x + d, self.x < was
            girl.play("walk", 0.7, again=True)
        self.post.x = self.heap.x = self.x


class Pendulum(Post):
    """The pendulum of the clock. Its bar swings over the pit, tick, tock."""
    LONG, TOP = 196, -62

    def __init__(self, game, x):
        self.game, self.x, self.y = game, x, self.TOP + self.LONG
        self.rod = Actor("pendulum", x, 244, z=244 - self.TOP, joint="top", shadow=False)
        self.things, self.side = [self.rod], 1

    def turned(self, later=0):
        return 0.38 * math.sin((self.game.time + later) * 2.6)

    def at(self, later=0):
        a = self.turned(later)
        return self.x + self.LONG * math.sin(a), self.TOP + self.LONG * math.cos(a)

    def taken(self):
        pass

    def step(self, dt):
        self.rod.angle = -math.degrees(self.turned())
        side = 1 if math.cos(self.game.time * 2.6) > 0 else -1
        if side != self.side and 0 < self.x - self.game.camera < 640:
            self.game.sound("tock")
        self.side = side


class Wheel(Post):
    """A big brass wheel with four bars on its rim. Whoever hangs on rides up, and from the top there's time for more."""
    RIM, TURNS = 62, 58

    def __init__(self, game, x):
        self.game, self.x, self.y, self.mine = game, x, 122, 0
        self.pic = Actor("big_wheel", x, 243, z=243 - self.y, joint="middle", shadow=False)
        self.cat = Actor("cat-asleep", x, 244, z=244 - self.y, joint="middle", shadow=False)
        self.things = [self.pic, self.cat]

    def angle(self, bar, later=0):
        return ((self.game.time + later) * self.TURNS + 90 * bar) % 360

    def rim(self, bar, later=0):
        a = math.radians(self.angle(bar, later))
        return self.x + self.RIM * math.sin(a), self.y - self.RIM * math.cos(a)

    def closest(self, later=0):
        """The one that comes up on his side."""
        return min(range(4), key=lambda i: abs(self.angle(i, later) - 262))

    def at(self, later=0):
        return self.rim(self.mine, later)

    def spot(self, later=0):
        x, y = self.rim(self.closest(later), later)
        return x - ARMS * 0.9, y + ARMS * 0.43

    def taken(self):
        self.mine = self.closest()

    def step(self, dt):
        self.pic.angle = self.cat.angle = self.angle(0)


class Flyer(Actor):
    """Thor. be() puts his middle somewhere, and he turns around it."""

    def __init__(self, depth=250, alpha=1):
        Actor.__init__(self, "thor", 0, depth, joint="bottom", face="east", shadow=False, alpha=alpha)

    def be(self, x, y, turned=0, look="thor"):
        """turned is how far around he is, and 0 is feet down."""
        if self.picture != look:
            self.picture = look
        a, low = math.radians(turned), FEET.get(look, 38)
        self.mx, self.my, self.turned, self.angle = x, y, turned, -turned
        self.x, self.z = x + low * math.sin(a), self.y - y - low * math.cos(a)


class Swinger:
    """Thor on his way over the pit. state is what he does: stands, jumps, swings, flies, drops, sticks or climbs."""

    def __init__(self, game, thor):
        self.game, self.thor = game, thor
        self.state, self.t, self.on, self.ahead = "stands", 0, None, []
        self.lets, self.fallen, self.easy, self.speed = 0, 0, 2 + min(2, game.lost_rounds), 120
        self.turn, self.rounds, self.sure, self.flips = 0, 0, False, 0
        self.shadows = [Flyer(249, 0), Flyer(248, 0)]
        self.was = []
        self.dots = [Box(0, 0, 3, 3, "#ffffff", layer="air", alpha=0) for _ in range(10)]
        self.more = []                                                 # the way from the clock to the mat is longer, so there are more of them
        self.number = Words("", 0, 0, size=2, alpha=0, plate=True)
        self.tip = KeyPlate()                                          # the key he needs, at the bar where he needs it
        self.why = Words("", 0, 0, size=2, color="#ffd23f", alpha=0, plate=True)
        self.lost = min(2, game.lost_rounds)
        self.early = self.grabs = False
        self.count = Words("", 0, 0, size=2, color="#ffd23f", alpha=0)
        self.shown, self.arms, self.sock = 0, 0, None                  # there's more in the foam than foam
        self.why_till = self.wrong = self.hasty = 0                    # hasty is how often in a row he let go too early
        self.helps = 12                                                # so many more times he sees the key, and after a mistake five more
        self.daze, self.late = 0.7, 0                                  # so long he sticks in there, and how often he went around when it was morning already

    # ---- where he'd fly

    def flight(self, turn, later=0):
        """If he let go this far around: how fast to the side, how fast up, for how long, and how many flips. No flips is the foam."""
        up = math.radians(turn)
        bx, by = self.on.at(later)
        x, y = bx + ARMS * math.sin(up), by + ARMS * math.cos(up)
        air = self.on.AIR
        if self.on.does == "swings" and GOOD[1] < turn <= self.latest():        # a bit late still gets him over, but he's only got time for one
            air = (GOOD[1], 0.55), (self.latest(), 0.5)
        if not air[0][0] <= turn <= air[-1][0]:
            return 210 * math.cos(up), 210 * math.sin(up), 9, 0
        for (a, s), (b, more) in zip(air, air[1:]):
            if a <= turn <= b:
                usual = s + (more - s) * (turn - a) / (b - a)
        seconds = usual
        for _ in range(3):
            tx, ty = self.ahead[0].spot(later + seconds)
            seconds = clamp(usual + 0.0015 * (ty - y + 11), 0.42, 1.45)        # there's more time when it goes down
        return (tx - x) / seconds, (y - ty) / seconds + G * seconds / 2, seconds, 1 if air is not self.on.AIR and self.on.does == "swings" else self.on.flips(self.rounds, seconds)

    def latest(self):
        """So far around is still early enough, and that's further in the first days and after a lost round."""
        return GOOD[1] + (60 if self.game.gone < 7 else 40) + 20 * self.lost

    def show_way(self):
        """The dots, and the number of flips on top of them. When it's too late they're gone."""
        for dot in self.dots + self.more:
            dot.alpha = 0
        self.number.alpha = 0
        if self.state == "turns":
            return self.show_there()
        turn = self.turn % 360
        if turn > 180:
            self.shown = 0
        if self.state != "swings" or not self.ahead or not self.on.AIR[0][0] - 24 < turn < self.latest():
            return
        vx, vy, seconds, flips = self.flight(turn)
        top = min(seconds, max(0, vy / G))
        for i, dot in enumerate(self.dots):
            t = min(seconds, 0.7) * (i + 1) / (len(self.dots) + 1)
            dot.x, dot.y = self.thor.mx + vx * t, self.thor.my - vy * t + G * t * t / 2
            dot.alpha, dot.color = 1 if flips and dot.y < FOAM else 0.5 if dot.y < FOAM else 0, COLORS[min(4, flips)]
        if flips:
            self.number.text, self.number.color, self.number.alpha = str(flips), COLORS[min(4, flips)], 1
            if flips > self.shown:
                self.game.one_more(flips)
            self.shown = flips
            self.number.x, self.number.y = self.thor.mx + vx * top, max(64, self.thor.my - vy * top + G * top * top / 2 - 10)

    def show_there(self):
        """On the clock the way over to the mat is there all the time, and it gets bright whenever it's right to let go."""
        if not self.ahead or not self.ahead[0].lands:
            return
        right, many = self.on.right(self.turn, self.rounds), self.on.flips(self.rounds, 0)
        (x, y), (vx, vy, seconds, _) = self.on.hangs(45), self.flight(45)
        if not self.more:
            self.more = [Box(0, 0, 3, 3, "#ffffff", layer="air", alpha=0) for _ in range(10)]
        dots = self.dots + self.more
        for i, dot in enumerate(dots):
            t = seconds * (i + 1) / (len(dots) + 1)
            dot.x, dot.y = x + vx * t, y - vy * t + G * t * t / 2
            dot.alpha, dot.color = (1, COLORS[2]) if right else (0.45, COLORS[0])
        top = vy / G
        self.number.text, self.number.color, self.number.alpha = str(many), COLORS[min(4, (many + 1) // 2)], 1
        self.number.x, self.number.y = x + vx * top, max(58, y - vy * top + G * top * top / 2 - 10)

    def show_key(self):
        """Hold or let go, pale when it's coming and bright when it's now. Whoever knows it only gets it back when he needs it."""
        tip, state, holds = self.tip, self.state, self.game.hands()
        knows = self.helps < 1 and not self.sure and not self.rounds
        key = word = None
        now, left = True, self.game.camera
        if state == "stands" and self.ahead and (self.t > 0.25 or self.lets < 1):
            key, word, x, y = "space", "Hold", self.thor.mx, MAT - 96
        elif state == "swings":
            turn, (x, y) = self.turn % 360, self.on.at()
            x, y = x - 66, y - 34
            key, word = "space", "Hold"
            if not self.sure:
                now = GOOD[0] - 6 <= turn <= GOOD[1]
                word = "Let go" if now or turn > 250 or turn < GOOD[0] else "Hold"
                key = None if knows else key
        elif state == "flies" and not self.ahead[0].lands and not (knows and self.t < self.due):
            key, word, now, (x, y) = "space", "Hold", not holds, self.ahead[0].at()
            y -= 30
        elif state == "turns":
            key, x, y = "space", self.on.at()[0], 224
            now = self.rounds > 2 and self.on.right(self.turn, self.rounds) or self.on.last()
            word = "Let go" if self.rounds > 2 or now else "Hold"
        if key:
            tip.x, tip.y = clamp(x, left + 60, left + 580), max(72, y)
        tip.show(key, word, now)
        if self.why.alpha and self.game.time > self.why_till:
            self.why.alpha = 0

    def says(self, text, x, y):
        """What was off, big enough to read it."""
        self.why.text, self.why.alpha, self.why_till = text, 1, self.game.time + 1.6
        self.helps = max(self.helps, 5)
        self.why.x, self.why.y = clamp(x, self.game.camera + 140, self.game.camera + 500), y
        self.why.pop(1.2)

    # ---- what he does

    def update(self, dt):
        self.t += dt
        if self.on:
            self.on.step(dt)
        for station in self.ahead:
            station.step(dt)
        getattr(self, self.state)(dt)
        self.show_way()
        self.show_key()
        self.trail()

    def trail(self):
        """Two pale copies come after him in the air, and his flips get counted over his head."""
        self.count.x, self.count.y = self.thor.mx, max(66, self.thor.my - 30)
        self.count.alpha = 1 if self.state == "flies" and self.done else 0
        self.was = [(self.thor.mx, self.thor.my, self.thor.turned, self.thor.picture)] + self.was[:7]
        for i, shadow in enumerate(self.shadows):
            old = self.was[min(len(self.was) - 1, 3 * i + 3)]
            shadow.alpha = (0.35, 0.15)[i] if self.state == "flies" and self.t > 0.05 * (i + 1) or self.state == "turns" and self.rounds > 2 + i else 0
            shadow.be(*old)

    def go(self, state):
        self.state, self.t = state, 0

    def climb(self, ahead):
        """Out of wherever he is and over to somewhere else."""
        self.ahead, self.start = ahead, (self.thor.mx, self.thor.my, 0)
        self.go("climbs")

    def press(self):
        if self.state == "stands" and self.t > 0.25 and self.ahead:
            self.jump()

    def stands(self, dt):
        """Whoever holds on already goes right on."""
        if self.t < self.arms:                                        # both arms up, that's how you end it
            self.thor.be(self.x, MAT - 38, 0, "hang3")
        else:
            self.thor.be(self.x, MAT - FEET["thor"])
        if self.t > 0.45 and self.ahead and self.game.hands():
            self.jump()

    def jump(self):
        """Up to whatever comes next."""
        self.start = self.thor.mx, self.thor.my, 0
        self.go("jumps")
        self.game.sound("whoosh")

    def jumps(self, dt, seconds=0.34, high=46):
        """Up to the next bar, or up on the next mat."""
        k, (tx, ty), (x, y, turned) = min(1, self.t / seconds), self.ahead[0].spot(), self.start
        mat = self.ahead[0].lands
        self.thor.flip = tx < x - 40
        self.thor.be(x + (tx - x) * k, y + (ty - y) * k - 4 * high * k * (1 - k), turned + ((0 if mat else BACK) - turned) * k, "hang3" if k < 0.8 else "hang2")
        if k == 1:
            self.arrive(0)

    def climbs(self, dt):
        self.jumps(dt, 0.5, 60)

    def arrive(self, flips):
        """He's there, and he holds on or stands."""
        self.thor.flip = False
        self.game.leaves(self.on)
        self.on = self.ahead.pop(0)
        if self.on.lands:
            self.x, self.arms = self.thor.mx, 0.45 if flips else 0
            self.go("stands")
            self.game.landed(flips)
        else:
            if not self.grabs:
                self.on.taken()
            self.turn, self.rounds, self.late, self.early, self.grabs = BACK, 0, 0, False, False
            self.sure = (self.easy > 0 or not flips) and not self.game.hands()          # from a mat or out of the foam he holds on by himself
            self.go(self.on.does)
            self.hang()
            self.game.burst("dust", self.on.at(), 7)
            self.game.caught(flips)

    def fast(self, turn, gone):
        """How fast he goes around. He's the fastest at the bottom, and he needs a moment to get going."""
        return self.speed * (1 + 0.35 * math.cos(math.radians(turn))) * min(1, 0.6 + 0.8 * gone)

    def until(self, turn, now=None):
        """How many seconds until he's that far around."""
        now, seconds = self.turn if now is None else now, 0
        while now < turn:
            seconds += 2 / self.fast(now, self.t + seconds)
            now += 2
        return seconds

    def turns(self, dt):
        """He hangs on the clock and goes around and around, faster and faster, and nobody can hold on forever."""
        clock = self.on
        self.turn += clock.fast(self.rounds) * min(1, 0.4 + self.t) * dt
        if self.turn > 360 * (self.rounds + 1):
            if self.rounds and clock.last():                           # it's morning, so it doesn't get faster any more
                self.turn, self.late = self.turn - 360, self.late + 1
            else:
                self.rounds += 1
            self.game.circle(self.rounds)
        self.hang()
        slips = self.late > 2 or self.turn > 360 * MOST + 90
        if not slips and (self.rounds < 1 or self.game.hands()):
            return
        turn = (self.turn + 180) % 360 - 180
        if slips and not clock.last():
            self.says("My hands! Let go sooner", self.on.at()[0], 74)
            self.daze = 1.7
            self.falls_off(turn)
        elif not clock.right(turn - clock.fast(self.rounds) * LATE, self.rounds):
            self.falls_off(turn)
        elif turn >= 6:                                                # a bit too early is fine too, then he holds on until it's right
            self.turn = turn
            self.let_go(turn)

    def falls_off(self, turn):
        """He let go of the clock when it was wrong, so off he goes, and the faster it was the further."""
        self.turn, up, fast = turn, math.radians(turn), 200 + 22 * self.rounds
        self.let_go(turn, (fast * math.cos(up), fast * math.sin(up), 9, 0))

    def swings(self, dt):
        self.turn += self.fast(self.turn, self.t) * dt
        if self.turn > 300:
            self.turn -= 360
            self.rounds += 1
        self.hang()
        holds = self.game.hands()
        if self.sure:
            self.sure = not holds
            return
        if holds and self.rounds < 4:
            return
        turn = self.turn - self.fast(self.turn, 1) * LATE
        if self.rounds < 4 and (turn < GOOD[0] or turn > 230):          # too early, so he holds on until it's right, and there's only time for one
            self.early = self.early or not -4 < turn < 230
            return
        nothing = False
        if not self.early:
            self.hasty = 0
        else:
            self.early, turn = False, clamp(turn, GOOD[0] + 4, 30)
            if self.wrong > 1 + self.lost and self.easy < 1:           # once or twice is fine, but nobody gets across by hitting the key all the time
                self.wrong = 0
                self.let_go(turn, (70, 90, 9, 0))
                self.says("Too early! Wait for the way up", self.on.at()[0], 74)
                return
            self.wrong += 2
            self.hasty += 1 if self.easy < 1 or self.fallen else 0     # the first time is still a flip, and after that he only gets across
            nothing = self.hasty > 1
            self.says("Too early again, no flip" if nothing else "Too early, only 1 flip", self.on.at()[0], 74)
        if self.easy > 0:
            if self.easy > 1 or not self.fallen:                       # the first two can't go wrong at all
                if not 24 <= self.turn <= 70 and self.rounds < 4:
                    return
                turn = clamp(turn, 24, 66)
            elif 0 < turn < 100:
                turn = clamp(turn, 24, 66)
        self.let_go(turn)
        if nothing:
            self.flips, self.all = 0, (0 if self.ahead[0].lands else BACK) - self.turn
        self.wrong = max(0, self.wrong - 1)
        if self.rounds < 4 and turn > GOOD[1]:
            self.says("Too late, only 1 flip" if self.flips else "You let go too late", self.on.at()[0], 74)

    def hang(self):
        up, (x, y) = math.radians(self.turn), self.on.at()
        turn = (self.turn + 90) % 360 - 90
        bent = 1 if turn < -35 else 2 if turn < 0 else 4 if turn < 35 else 5 if turn < 95 else 3
        self.thor.be(x + ARMS * math.sin(up), y + ARMS * math.cos(up), self.turn, "hang%d" % bent)

    def let_go(self, turn, way=None):
        self.vx, self.vy, self.due, self.flips = way or self.flight(turn)
        self.start, self.done, self.lets, self.helps = (self.thor.mx, self.thor.my, self.turn), 0, self.lets + 1, self.helps - 1
        self.all = 360 * self.flips - (0 if self.ahead[0].lands else -BACK) - self.turn if self.flips else 0
        if self.rounds > 3 and self.on.does == "swings":
            self.says("My hands! Let go sooner", self.on.at()[0], 74)
            self.flips = self.all = 0
        self.go("flies" if self.flips else "drops")
        self.ahead[0].comes()
        if self.sock:
            self.sock.remove()
            self.sock = None
        self.game.sound("whoosh")
        self.game.burst("dust", self.on.at(), 5)
        self.game.let_go()

    def flies(self, dt):
        """Rolled up he turns fast, and shortly before he's there he gets long again."""
        if self.grabs:
            return self.dangles()
        t, k = self.t, min(1, self.t / self.due)
        x, y = self.start[0] + self.vx * t, self.start[1] - self.vy * t + G * t * t / 2
        turned = self.start[2] + self.all * (k - 0.09 * math.sin(2 * math.pi * k))
        long = "hang4" if t < 0.08 else "hang2" if self.due - t < 0.13 or not self.flips else None
        self.thor.be(x, y, turned, long or "thor_tuck")
        if self.done < self.flips and turned > 180 + 360 * self.done:
            self.done += 1
            self.count.text, self.count.color = str(self.done), COLORS[min(4, self.done)]
            self.count.pop(1.5)
            self.game.flipped(self.done)
        if t < self.due:
            return
        if self.ahead[0].lands or self.game.hands():
            self.easy -= 1
            self.arrive(self.flips)
        elif t > self.due + 0.1:                                      # a little late is all right
            self.ahead[0].taken()
            self.grabs = True

    def dangles(self):
        """He's got it with the tips of his fingers. Whoever holds now is still on, for half the flips, and the first times he gets all the time he needs."""
        over, (x, y) = self.t - self.due - 0.1, self.ahead[0].at()
        first = self.easy > 1 or self.easy == 1 and not self.fallen
        x, y = x - ARMS * 0.9 + 1.5 * math.sin(over * 40), y + ARMS * 0.43 + min(7, 9 * over)
        self.thor.be(x, y, BACK, "hang1")
        if self.game.hands():
            if not first and self.flips > 1:
                self.says("Late catch, half the flips", x, 74)
                self.flips //= 2
            self.easy -= 1
            self.arrive(self.flips)
        elif over > (8 if first else (0.6 if self.game.gone < 7 else 0.4) + 0.15 * self.lost):
            self.grabs = False
            self.bonk(x, y)

    def bonk(self, x, y):
        """He forgot to hold on, so that was his head."""
        self.start, self.vx, self.vy = (x, y, self.thor.turned), -30, 60
        self.go("drops")
        self.game.burst("stars", (x, y), 8)
        self.game.sound("bonk")
        self.says("Hold Space to catch it", x, 74)

    def drops(self, dt):
        """Slowly around once, and down into the foam."""
        x, y = self.start[0] + self.vx * self.t, self.start[1] - self.vy * self.t + G * self.t * self.t / 2
        self.thor.be(x, y, self.start[2] + 190 * self.t, "hang3" if self.t < 0.1 else "thor_tuck")
        if y > FOAM - 12:
            self.stuck = clamp(x, self.on.at()[0] - self.on.far, self.ahead[0].spot()[0] - 10), self.thor.turned
            self.fallen, self.easy = self.fallen + 1, 1
            self.go("sticks")
            self.game.splash(self.stuck[0], FOAM)
            self.game.fell()

    def sticks(self, dt):
        """However he went in, that's how he sticks in the foam."""
        self.thor.be(self.stuck[0], FOAM + 4 + 3 * math.sin(self.t * 30) * max(0, 0.5 - self.t), 180, "hang%d" % (2 + int(self.t * 10) % 3))
        if self.daze > 1 and int(self.t * 3) != int((self.t - dt) * 3):
            self.game.burst("stars", (self.stuck[0], FOAM - 70), 3)    # everything's still turning
        if self.t > self.daze:
            self.daze = 0.7
            self.climb(self.ahead)
            if self.fallen % 3 == 1 and not self.sock:
                self.sock = Actor("sock", 0, 0, joint="middle", angle=-24, shadow=False)
                self.thor.attach(self.sock, -9, -58)
            self.game.splash(self.stuck[0], FOAM, 5)


class Axle(Post):
    """The axle of the clock. Whoever hangs on it turns the whole sky, and every time around is faster and counts right away."""
    does, far = "turns", 285
    FAST = (230, 300, 380, 470, 570, 680, 800, 930, 1060)
    SPARE = (0.10, 0.2, 0.35, 0.5)                               # so many seconds next to the bell are fine too, and more after every fall

    def __init__(self, game, x, y):
        self.game, self.x, self.y, self.things, self.falls = game, x, y, [], 0

    @property
    def AIR(self):
        """The more often he went around, the higher he flies, but never up behind the line on top."""
        seconds = min(1.12, 0.92 + 0.04 * self.game.bars.rounds)
        return (0, seconds), (180, seconds)

    def hangs(self, turn):
        up, (x, y) = math.radians(turn), self.at()
        return x + ARMS * math.sin(up), y + ARMS * math.cos(up)

    def fast(self, rounds):
        return self.FAST[min(rounds, len(self.FAST) - 1)]

    def last(self):
        """The time's up, so from now on every way of letting go is right."""
        return self.game.left <= 0

    def right(self, turn, rounds):
        """If he gets over to the mat from there. It's right when the bell rings, and a bit before and after that."""
        fast, spare, turn = self.fast(rounds), self.SPARE[min(self.falls + self.game.bars.lost, 3)], (turn + 180) % 360 - 180
        early, late = min(80 + 40 * self.falls, fast * spare), min(140 + 40 * self.falls, max(84, fast * (spare + 0.08)))       # whoever waits for the bell is late
        return self.last() or -early <= turn <= late

    def flips(self, rounds, seconds):
        return 1 if self.game.bars.late > 2 else max(3 if self.last() else 1, rounds)

    def taken(self):
        pass
