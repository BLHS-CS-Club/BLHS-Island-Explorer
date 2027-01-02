"""Year 1, Where's My Passport?  Everybody put theirs in the big suitcase, and somebody has to go in there.

Arrows dig, and whatever is soft flies out behind him. Space kicks what's hard. Which way is down keeps
changing, because the suitcase falls over, floats, and ends up on a rope under a seaplane.
"""
import math
import random

from hints import tell
from minigame import Actor, Game, KeyPlate, Words, chance, clamp, people, pictures

LINE = people("boy-knit-hat girl-goggles boy-gray-jersey girl-red-braids boy-green-hoodie girl-rain-jacket boy-red-hair girl-curls")
people("sailor")
HEADS = ["head-%d" % i for i in range(8)]
PHOTOS = ["photo-%d" % i for i in range(9)]
pictures("heads.png", 44, 40, HEADS)
pictures("photos.png", 104, 83, PHOTOS)
RAISED = ["star-%d" % i for i in range(8)]
pictures("eight_star.png", 64, 128, RAISED, whole=True)
ICE = ["ice-%d" % i for i in range(16)]       # a ball of ice in sixteen turns
pictures("hail.png", 64, 64, ICE, whole=True)
pictures("fly_passports.png", 104, 127, ["fly-%d-%d" % (i, wings) for wings in range(4) for i in range(9)], whole=True)
FLAPS = (0, 1, 2, 1, 0, 3)                    # how an open passport beats its two covers

WIDE, TALL, CELL = 17, 6, 36                  # the heap is 17 by 6 cells, and this is the middle of the first one
LEFT, TOP = 32, 98
CRAWL, DIG, KICK, FALL = 0.15, 0.22, 0.26, 0.1      # seconds for one cell: through nothing, through something soft, for a kick, for what falls
WOBBLE = 0.4                                  # what wants to fall shakes this long first
DOWN, UP, LEFTWARD, RIGHTWARD = (0, 1), (0, -1), (-1, 0), (1, 0)
KEYS = {"left": LEFTWARD, "right": RIGHTWARD, "up": UP, "down": DOWN}
TURNS = {RIGHTWARD: 0, DOWN: 90, UP: -90, LEFTWARD: 0}

# wide, tall, how many of them, and what lies there in that size
SOFT = (
    (2, 2, 5, "soft_quilt soft_flannel soft_pack soft_sweater"), (3, 1, 3, "soft_roll"),
    (2, 1, 12, "soft_towel soft_jeans soft_shirt"), (1, 2, 4, "soft_towel_up"),
    (1, 1, 9, "soft_bag soft_blanket soft_hat soft_hat_2 soft_scarf soft_sock soft_sock_2"),
)
SMALL = SOFT[-1][3].split()
DYES = {"soft_sweater": ("#ffffff", "#e0b0d8", "#a8d8e0"), "soft_flannel": ("#ffffff", "#b8c8ff"), "soft_shirt": ("#ffffff", "#a8d0c0", "#ffd0a0"),
        "soft_towel": ("#ffffff", "#ffc0b0"), "soft_scarf": ("#ffffff", "#b0e0b8"), "soft_jeans": ("#ffffff", "#d8b8a0")}
HARD = ("hard_boot", "hard_boot", "hard_boot", "hard_clock", "hard_clock", "hard_duck", "hard_duck", "hard_shampoo", "hard_shampoo", "hard_ukulele", "hard_rock")

STARS = (5, 7, 8)                             # passports in his paws at the end


def middle(c, r):
    """Where the middle of a cell is."""
    return LEFT + CELL * c, TOP + CELL * r


class Stuff(Actor):
    """Something in the heap. c and r are the cell of its upper left corner, and it covers wide by tall of them."""
    hard = shot = False
    shaking = falling = fell = 0
    way = DOWN

    def home(self):
        x, y = middle(self.c, self.r)
        return x + CELL * (self.w - 1) / 2, y + CELL * (self.h - 1) / 2


class Suitcase(Game):
    title = "Where's My Passport?"
    how = "Everybody's passport is in the big suitcase. Dig through the clothes and get all eight out. Later they fly away, and you have to catch them again."
    controls = [("arrows", "dig, later fly"), ("space", "kick"), ("mouse", "dig and fly with it, click to kick")]
    arrows_by = "mouse"
    scene = "dock_evening"
    clock = None
    ringer = None
    fresh = False
    had, had_at = -1, 0
    goals = ("Have 5 passports at the end", "Have 7 passports at the end", "Have all 8 at the end")
    first_star = ("Have 5 passports at the end", "Have 4 passports at the end")
    sounds_like = "summit"
    moves = []

    def start(self):
        self.need = STARS[0]
        if self.lost_rounds > 1:
            self.need = STARS[0] - 1
        self.easy = (0, 2, 3, 3)[min(3, self.lost_rounds)]
        self.told = None
        self.rocks = 0                        # when the suitcase hit the water
        self.place = "outside"
        self.down = DOWN
        self.flat = self.busy = self.lean = self.leans = self.wave_at = self.quiet = 0.0
        self.held_now = []                    # whose passports he has got
        self.cells = [[None] * WIDE for _ in range(TALL)]
        self.stuff, self.passes, self.coins, self.friends, self.flying = [], [], [], [], []
        self.c = self.r = self.c2 = self.r2 = 0
        self.going = None                     # the way he's crawling, and how far he has got
        self.gone_by = 0.0
        self.takes = CRAWL
        self.faces = RIGHTWARD
        self.wants = []                       # which arrow he pressed last
        self.speed_x = self.speed_y = 0.0
        self.spin = 0.0
        self.missed = []
        self.bumped = self.later_kick = self.lunge = 0
        self.found_at = self.still = self.flown = 0.0
        self.target = self.hopeless = None    # which passport the key over him leads to, and what a kick didn't move
        self.kicked = 0
        self.stirred = True                   # something in the heap has moved
        self.loose = []
        self.by_mouse = False
        if self._acting:
            self.inside()
            self.fill((), first=True)

    # ------------------------------------------------------------ the whole trip

    def play(self):
        if not self._acting:
            yield from self.on_the_dock()
        yield from self.look_for(2, 15, DOWN, None)
        yield from self.look_for(2, 13, RIGHTWARD, "It's falling over! Keep digging!")
        yield from self.wakes_up()
        yield from self.look_for(2, 14, DOWN, "We're on the water! Keep digging!", waves=2.2)
        yield from self.look_for(2, 15, LEFTWARD, "We're flying! Keep digging!", swings=4.2)
        yield from self.nothing_weighs()
        yield from self.sky()
        yield from self.splash_down()

    def demo(self):
        """Behind the start sign he digs straight to a passport and gets it."""
        yield self.until(lambda: self.passes and not self.busy, 3)
        yield 0.5
        for n in range(14):
            near = [p for p in self.passes if p.c < 12]
            if not near:
                break
            across, down = near[0].c - self.c, near[0].r - self.r
            way = ("right" if across > 0 else "left") if abs(across) >= max(1, abs(down)) else "down" if down > 0 else "up"
            there = self.at_cell(self.c + KEYS[way][0], self.r + KEYS[way][1])
            yield self.hold(way, DIG)
            if there not in (None, "wall") and there.hard:
                yield self.tap("space")
                yield 0.3
        yield 1.6

    def count(self, do):
        self.doing = do
        tell(self, do, self.so_far())

    def so_far(self):
        n = len([i for i in self.held_now if i < 8])
        if self.place != "sky":
            # nobody should think he's done as soon as he has enough for a star
            return "%d of 8 passports%s" % (n, ", get more, because some can still fly away" if self.need <= n < 8 else "")
        return "%d of %d back" % (n, self.flew) + (", %d got away" % self.lost_ones if self.lost_ones else "")

    def says_for(self, what, then, seconds=2):
        """The line on top says what's happening for two seconds, and then what to do again."""
        self.told = None
        self.call(what, self.so_far())
        self.after(seconds, lambda: self.count(then) if self.told is None and self.place != "sky" else None)

    # ------------------------------------------------------------ outside, before he goes in

    def on_the_dock(self):
        self.case = Actor("big_case", 250, 292, shadow=False)
        self.plane = Actor("seaplane", 540, 250, hovers=4, shadow=False)
        self.crew = []
        for i, name in enumerate(LINE):
            self.crew.append(Actor(name, 128 + 35 * i, 291, z=132 + (i % 2) * 6, face="south", shadow=False))
        self.pilot = Actor("sailor", 446, 288, face="west")
        self.thor = Actor("thor", 60, 292, face="east")
        yield 0.5
        self.pilot.say("Passports, please.", 1.6)
        yield 1.1
        for who in self.crew:
            who.hop(5, 0.2)
        self.crew[6].say("They're all in the suitcase!", 1.8)
        yield 1.0
        self.call("Get in there and find them!")
        self.show_key("space", self.thor)
        self.dive = False
        yield self.until(lambda: self.dive, 6)
        self.call()
        self.sound("whoosh")
        self.thor.picture = "thor_star"
        self.thor.shadow = False
        yield self.thor.toss(300, 200, 0.45, high=70)
        self.sound("cloth")
        self.burst("dust", self.thor, 6)
        for who in self.crew:
            who.hop(16, 0.35)
        self.thor.picture = "thor_tuck"
        yield self.thor.toss(300, 262, 0.2, high=6)
        self.shake(3, 0.2)
        for one in self.crew + [self.pilot, self.plane, self.case, self.thor]:
            one.remove()
        self.inside()
        self.fill((), first=True)

    # ------------------------------------------------------------ inside: the heap

    def inside(self):
        """The place in there, with everything that hangs in front of it."""
        self.place = "heap"
        self.darkness = 0.45
        self.back = Actor("case_inside", 320, 342, layer="floor", shadow=False)
        self.teeth = Actor("zipper", 320, 500, z=431, layer="air", shadow=False)
        self.glow = Actor(None, 320, 50, shines=170)
        self.lantern = Actor("lit_lantern", 320, 66, layer="air", joint="top", shadow=False, shines=70)
        self.c, self.r = self.c2, self.r2 = WIDE // 2, 0
        x, y = middle(self.c, self.r)
        self.thor = Actor("thor", x, y, layer="air", joint=(66, 56), shadow=False, shines=120, lit=True)
        self.thor.play("digs", again=True)
        self.lamp = Actor(None, x + 50, y, shines=62)
        self.tip = KeyPlate(None, "", self.thor)

    def free(self, c, r):
        return 0 <= c < WIDE and 0 <= r < TALL and self.cells[r][c] is None

    def at_cell(self, c, r):
        return self.cells[r][c] if 0 <= c < WIDE and 0 <= r < TALL else "wall"

    def lay(self, thing, c, r):
        thing.c, thing.r = c, r
        for a in range(thing.w):
            for b in range(thing.h):
                self.cells[r + b][c + a] = thing

    def take_out(self, thing):
        self.stirred = True
        for a in range(thing.w):
            for b in range(thing.h):
                if self.at_cell(thing.c + a, thing.r + b) is thing:
                    self.cells[thing.r + b][thing.c + a] = None

    def fill(self, spots, first=False):
        """Packs the whole heap again. What lies in there slides to a new place, and the rest gets pushed in from above."""
        old = self.stuff
        self.stuff = []
        self.cells = [[None] * WIDE for _ in range(TALL)]
        keep = {(self.c + a, self.r + b) for a in (-1, 0, 1) for b in (0,)} | {(self.c2, self.r2)}
        for r in range(TALL):
            for c in range(WIDE):
                if (c, r) in keep:
                    self.cells[r][c] = "keep"
        for c, r in spots:
            self.cells[r][c] = "under"
        plan = []
        for w, h, many, names in SOFT:
            tries = many * 4
            while many and tries:
                tries -= 1
                c, r = random.randint(0, WIDE - w), random.randint(0, TALL - h)
                if self.fits(c, r, w, h):
                    many -= 1
                    plan.append((w, h, c, r, random.choice(names.split())))
                    for a in range(w):
                        for b in range(h):
                            self.cells[r + b][c + a] = "soft"
        for c, r in spots:                    # nobody sees a passport lying there in the open
            if self.cells[r][c] == "under":
                plan.append((1, 1, c, r, random.choice(SMALL)))
        left = [(c, r) for r in range(TALL) for c in range(WIDE) if self.cells[r][c] is None]
        for i in range(len(left) - 1, 0, -1):
            j = random.randint(0, i)
            left[i], left[j] = left[j], left[i]
        hard = [s for s in old if s.hard]
        names = list(HARD)
        for s in hard:
            if s.picture in names:
                names.remove(s.picture)
        holes = 9
        for i, (c, r) in enumerate(left):
            if i < len(HARD):
                plan.append((1, 1, c, r, "hard"))
            elif i < len(HARD) + holes:
                self.change(c, r)
            else:
                plan.append((1, 1, c, r, random.choice(SMALL)))
        self.cells = [[None] * WIDE for _ in range(TALL)]
        soft = [s for s in old if not s.hard]
        for w, h, c, r, name in plan:
            if name == "hard":
                thing = hard.pop() if hard else None
                if thing is None:
                    thing = self.new(random.choice(names) if names else "hard_boot", 1, 1)
                    if thing.picture in names:
                        names.remove(thing.picture)
            else:
                thing = next((s for s in soft if s.w == w and s.h == h), None)
                if thing is not None:
                    soft.remove(thing)
                else:
                    thing = self.new(name, w, h)
            thing.shaking = thing.falling = 0
            self.lay(thing, c, r)
            self.stuff.append(thing)
            x, y = thing.home()
            if first:
                thing.x, thing.y = x, y
            elif thing.x is None:
                thing.x, thing.y = x - 60 * self.down[0], -40 - random.randint(0, 60)
                thing.glide(x, y, 0.35 + 0.03 * r)
            else:
                thing.glide(x, y, 0.3 + random.random() * 0.25)
        self.stirred = True
        for s in soft + hard:
            s.remove()

    def fits(self, c, r, w, h):
        for a in range(w):
            for b in range(h):
                if self.cells[r + b][c + a] is not None and not (self.cells[r + b][c + a] == "under"):
                    return False
        return True

    def new(self, name, w, h):
        thing = Stuff(name, None, 0, joint="middle", shadow=False)
        thing.w, thing.h, thing.kind = w, h, name
        thing.hard = name in HARD
        thing.flip = chance(0.5)
        thing.tint = random.choice(DYES.get(name, ("#ffffff",)))
        if w * h == 1:
            thing.angle = random.randint(-9, 9)
        return thing

    def change(self, c, r):
        """Somebody's change. It glitters in a hole."""
        if len(self.coins) < 7:
            x, y = middle(c, r)
            coin = Actor("coin", x + random.randint(-5, 5), y + 4, joint="middle", shadow=False, shines=14)
            coin.c, coin.r = c, r
            coin.worth = random.choice((1, 1, 5, 5, 10))
            self.coins.append(coin)

    # ------------------------------------------------------------ one part of it: so many passports, and that way is down

    def look_for(self, n, longest, down, says, waves=0, swings=0):
        self.busy = 0.55
        self.had = -1
        self.doing_first = not says
        if says:
            self.says_for(says, "Get everybody's passport out!")
            self.tips_over(down)
            yield 0.25
        want = [i for i in range(8) if i not in self.held_now and i not in self.missed]
        spots, whose = [], []
        for k in range(n):
            whose.append(want.pop(random.randrange(len(want))))
            best = (-1, 0, 0)
            for _ in range(14):
                # as far away from him and from each other as they can be, only the first one is close
                c, r = random.randint(1, 10 if self._acting else WIDE - 2), random.randint(2 if says or not k else 3, TALL - 1)
                far = min([abs(c - self.c) + abs(r - self.r) / 2] + [abs(c - a) for a, _ in spots])
                best = max(best, (far if says or k else 9 - abs(abs(c - self.c) + r - 4), c, r))
            spots.append(best[1:])
        for coin in self.coins:
            coin.remove()
        self.coins = []
        self.fill(spots, first=not says)
        self.found_at, self.target, self.hopeless = self.time, None, None
        for i, (c, r) in zip(whose, spots):
            self.somebodys(i, c, r)
        yield 0.55
        if not says:
            self.count("Get everybody's passport out!")
        until = self.time + longest + 0.3 * self.easy
        next_wave, next_swing = self.time + 1.2, self.time + swings
        while self.time < until and self.passes:
            if waves and self.time > next_wave:
                next_wave = self.time + waves
                self.wave()
            if swings and self.time > next_swing:
                next_swing = self.time + swings
                self.tips_over(RIGHTWARD if self.down == LEFTWARD else LEFTWARD)
            yield 0
        if self.passes:
            for p in self.passes:
                self.missed.append(p.whose)
                self.float("It slid away!", (clamp(p.x, 70, 570), p.y - p.z), "bad")
                p.remove()
            self.passes = []
        for who in self.friends:
            who.leaves = True
        yield 0.35

    def wakes_up(self):
        """The crash has set off an alarm clock, and it doesn't stop until somebody kicks it out of the suitcase."""
        best = None
        for s in self.stuff:
            if s.hard and s.w * s.h == 1 and s.picture != "hard_rock" and not (s.gone or s.shot or s.falling):
                far = abs(abs(s.c - self.c) + abs(s.r - self.r) - 8) + (0 if s.picture == "hard_clock" else 5)
                if best is None or far < best[0]:
                    best = far, s
        if best is None:
            return
        clock = self.ringer = best[1]
        clock.picture, clock.lit, clock.shines = "hard_clock", True, 120
        self.told = None
        self.call("Kick the alarm clock out!")
        ears = [Actor(HEADS[i], x, 10, layer="air", joint="middle", angle=180, shadow=False) for i, x in ((4, 196), (1, 454))]
        for who, what in zip(ears, ("Who brought an alarm clock?", "Make it stop!")):
            who.at_x, who.leaves, who.asleep = who.x, False, False
            who.words = Words(what, who.x, 122, plate=True)
            who.says = self.time + 2.2
            self.friends.append(who)
        until, rings = self.time + 13, 0
        glow = [Actor("glow_gold", clock.x, clock.y, layer="air", joint="middle", shadow=False) for _ in range(2)]
        while self.time < until and not clock.shot and not clock.gone:
            for one in glow:
                one.x, one.y, one.alpha = clock.x, clock.y, 0.62 + 0.38 * math.sin(self.time * 11)
            if self.time > rings:
                rings = self.time + 0.66
                self.sound("alarm")
                clock.wiggle()
                self.burst("sparks", (clock.x, clock.y - 12), 5)
                for s in self.stuff:
                    if s is not clock and abs(s.c - clock.c) < 3 and abs(s.r - clock.r) < 3:
                        s.hop(9, 0.22)
            yield 0
        for one in glow:
            one.remove()
        if clock.shot:
            self.told = None
            self.call("Finally!")
            yield 0.9
        else:
            clock.lit, clock.shines = False, 0
        self.ringer = None
        for who in ears:
            who.leaves = True
        yield 0.3

    def out_it_goes(self, clock, way):
        """Past everybody's ears, out of the suitcase and into the lake."""
        clock.shot = True
        self.cells[clock.r][clock.c] = None
        self.stuff = [s for s in self.stuff if s is not clock]
        self.stirred = True
        clock.layer = "air"
        self.sound("whoosh")
        clock.turn(clock.angle + 900, 0.8)
        yield clock.toss(clamp(clock.x + way[0] * 150, 60, 580), -40, 0.8, high=30)
        self.sound("splash_big")
        clock.remove()

    def somebodys(self, i, c, r):
        """A passport somewhere in the heap, and right above it hangs the one it belongs to."""
        x, y = middle(c, r)
        p = Actor("passport", x, y + 60, z=60, joint="middle", shadow=False, shines=34, alpha=0.6, lit=True)
        p.c, p.r, p.whose = c, r, i
        self.passes.append(p)
        who = Actor(HEADS[i], x, 10, layer="air", joint="middle", angle=180, shadow=False)
        who.at_x, who.leaves, who.asleep = x, False, i == 0
        self.friends.append(who)
        who.words = Words(random.choice(("Dig here!", "Down here!", "Under me!")), clamp(x, 66, 574), 126, size=2, plate=True)
        who.says = self.time + 2.6

    def tips_over(self, down):
        self.down = down
        self.stirred = True
        self.leans += 260 * down[0] + (0 if down[0] else 60 * random.choice((-1, 1)))
        self.sound("hull")
        self.shake(4, 0.3)
        self.lantern.turn(-60 * down[0], 0.35)

    def wave(self):
        self.wave_at = self.time
        self.stirred = True
        self.sound("splash_big")
        self.shake(3, 0.25)
        for k in range(3):
            self.burst("drops", (random.randint(40, 600), 84), 6)
        for s in self.stuff:
            if s.hard and not s.falling and self.free(s.c, s.r - 1) and (s.c, s.r - 1) != (self.c, self.r):
                self.cells[s.r][s.c] = None
                s.r -= 1
                self.cells[s.r][s.c] = s

    # ------------------------------------------------------------ his hands

    def press(self, key):
        if key == "space":
            if self.place == "outside":
                self.dive = True
            elif self.place == "heap":
                self.kick()
        elif key in KEYS:
            if key in self.wants:
                self.wants.remove(key)
            self.wants.append(key)
            if self.place == "floats":
                self.push(KEYS[key])

    def click(self, x, y, thing):
        self.press("space")

    def wish(self):
        """Which way he wants to go: the last arrow he pressed and still holds, or toward the mouse."""
        ax, ay = self.arrows
        if ax or ay:
            self.by_mouse = False
            for key in reversed(self.wants):
                dx, dy = KEYS[key]
                if (dx and dx == ax) or (dy and dy == ay):
                    return dx, dy
            return (ax, 0) if ax else (0, ay)
        if self.mouse and (self.mouse_moved or self.by_mouse):
            self.by_mouse = True
            x, y = middle(self.c, self.r)
            dx, dy = self.mouse[0] - x, self.mouse[1] - y
            if max(abs(dx), abs(dy)) < 24:
                return None
            if abs(dx) > abs(dy):
                return (1 if dx > 0 else -1), 0
            return 0, (1 if dy > 0 else -1)
        return None

    def digs(self, dt):
        self.busy = max(0, self.busy - dt)
        if self.flat > 0:
            self.flat -= dt
            if self.flat <= 0:
                self.thor.scale = 1
                self.thor.tint = None
            return
        if self.busy:
            return
        if self.going is None:
            way = self.wish()
            if way is None:
                self.quiet += dt
                return
            turned, self.faces = way != self.faces, way
            self.fresh = turned or self.quiet > 0
            c, r = self.c + way[0], self.r + way[1]
            there = self.at_cell(c, r)
            if there == "wall":
                return
            if there is not None and there.hard:
                self.bumps(there)
                return
            self.quiet = 0
            self.going = way
            self.c2, self.r2 = c, r
            self.gone_by = 0.0
            self.takes = DIG + (0.09 if turned else 0) if there else CRAWL        # it is tight in there, so turning around takes a moment
            if len(self.held_now) != self.had:
                self.had, self.had_at = len(self.held_now), self.time
            if self.time > self.had_at + 6 and [p for p in self.passes if abs(p.c - self.c) < 4]:
                self.takes *= 1.7              # he's been close to one for a while, so he gets more time to turn
        self.gone_by += dt / self.takes
        if self.gone_by > 0.35:
            there = self.at_cell(self.c2, self.r2)
            if there is not None and there != "wall" and not there.hard:
                self.plop(there)
        if self.gone_by >= 1:
            self.c, self.r = self.c2, self.r2
            self.stirred = True
            self.going = None
            self.picks_up()
            left = self.gone_by - 1
            if self.fresh and self.wish() == self.faces:
                self.busy = 0.11               # one short tap is one step, so nobody slides past the spot where he has to turn
                return
            if self.wish():
                self.digs(left * self.takes)

    def bumps(self, thing):
        """Something hard is in the way, so he shows that it can be kicked."""
        self.quiet += 0.016
        if self.quiet > 0.1 and self.time > self.bumped:
            self.bumped = self.time + 0.5
            self.sound("tap")
            thing.wiggle()

    def plop(self, thing, way=None):
        """It's out, and the hole is his."""
        self.take_out(thing)
        if thing in self.stuff:
            self.stuff.remove(thing)
        self.sound("cloth")
        self.burst("dust", (thing.x, thing.y), 3 + thing.w * thing.h)
        thing.layer = "air"
        self.run(self.flies_out(thing, way or self.faces))

    def flies_out(self, thing, way):
        head = next((w for w in self.friends if not w.leaves and abs(w.x - thing.x) < 150 and not getattr(w, "wears", None)), None)
        x = head.x if head else clamp(thing.x - way[0] * random.randint(60, 150) + random.randint(-30, 30), 20, 620)
        spin = random.choice((-1, 1)) * random.randint(160, 340)
        thing.turn(thing.angle + spin, 0.5)
        yield thing.toss(x, 84 if head else 10, 0.46, high=34)
        if head and not head.gone and thing.w * thing.h < 4:
            head.wears = thing
            head.words.text, head.says = "Hey!", self.time + 1
            self.sound("pick")
            thing.y, thing.x = 102, head.x
            thing.angle = 180
            yield 1.2
            if not head.gone:
                head.wears = None
            yield thing.toss(thing.x + random.choice((-60, 60)), 10, 0.3, high=20)
        thing.remove()

    def picks_up(self):
        for p in list(self.passes):            # his arms are as long as one cell, and they go around the corner too
            if abs(p.c - self.c) < 2 and abs(p.r - self.r) < 2:
                there = self.at_cell(p.c, p.r)
                if there not in (None, "wall") and not there.hard:
                    self.plop(there, (p.c - self.c, p.r - self.r))
                self.passes.remove(p)
                self.got(p)
        for coin in list(self.coins):
            if abs(coin.c - self.c) < 2 and abs(coin.r - self.r) < 2 and self.at_cell(coin.c, coin.r) is None:
                self.coins.remove(coin)
                self.pays(coin)

    def pays(self, coin):
        self.score += coin.worth
        self.float("+%d" % coin.worth, coin, "good")
        self.sound("pick")
        coin.remove()

    def got(self, p):
        """He has it. It opens in the corner, and the photo is terrible."""
        self.held_now.append(p.whose)
        self.found_at = self.time
        self.sound("right")
        self.freeze(0.06)
        self.burst("stars", (p.x, p.y - p.z), 10)
        self.count(self.doing)
        for who in self.friends:
            if who.picture == HEADS[p.whose]:
                who.words.text, who.says = "Thank you!", self.time + 1
                who.leaves = True
        p.layer, p.y, p.z, p.shines = "air", p.y - p.z, 0, 60
        self.run(self.shows(p))

    def shows(self, p):
        p.alpha = 1
        p.turn(360, 0.35)
        yield p.toss(570, 110, 0.35, high=30)
        self.sound("page")
        photo = Actor(PHOTOS[p.whose], 576, 156, layer="screen", shadow=False)
        photo.pop(1.3)
        p.remove()
        yield 1.25
        yield photo.glide(760, 140, 0.22)
        photo.remove()

    # ------------------------------------------------------------ the kick

    def beside_the_clock(self):
        clock = self.ringer
        return bool(clock) and not clock.gone and not clock.shot and abs(clock.c - self.c) < 2 and abs(clock.r - self.r) < 2

    def kick(self):
        if self.flat > 0 or self.busy or self.going is not None:
            self.later_kick = self.time + 0.15
            return
        clock = self.ringer if self.beside_the_clock() else None
        if clock:                              # that one he always hits, around the corner too
            self.faces = (clock.c - self.c, 0) if clock.c != self.c else (0, 1 if clock.r > self.r else -1)
        dc, dr = self.faces
        c, r = self.c + dc, self.r + dr
        thing = clock or self.at_cell(c, r)
        if thing is None and self.at_cell(c + dc, r + dr) not in (None, "wall") and self.at_cell(c + dc, r + dr).hard:
            thing = self.at_cell(c + dc, r + dr)
        if thing in (None, "wall"):
            self.sound("whoosh")
            return
        self.busy = KICK
        self.lunge = 1.0
        if not thing.hard:
            self.busy = 0.55                  # his foot gets caught in it, so digging is faster
            self.plop(thing)
            return
        self.kicked += 1
        self.sound("kick")
        self.freeze(0.05)
        self.shake(4, 0.2)
        self.burst("sparks", (thing.x, thing.y), 7)
        if thing is self.ringer:
            self.run(self.out_it_goes(thing, (dc, dr)))
            return
        self.hopeless = thing                 # when it still lies there after this, the key shows him another way
        self.run(self.shoots(thing, (dc, dr), 99 if thing.picture == "hard_rock" else 4))

    def shoots(self, thing, way, through):
        """It goes through up to four soft things in a row, and pushes on whatever is hard behind them."""
        dc, dr = way
        thing.shaking = 0
        thing.falling = 0
        thing.shot = True
        while True:
            c, r = thing.c + dc, thing.r + dr
            there = self.at_cell(c, r)
            if there == "wall" or (c, r) == (self.c, self.r):
                break
            if there is not None:
                if there.hard:
                    if thing.picture == "hard_shampoo":
                        break
                    if not there.shot:
                        self.sound("crate")
                        self.shake(2, 0.1)
                        self.run(self.shoots(there, way, 2))
                    break
                if not through:
                    break
                through -= 1
                self.plop(there, way)
            self.stirred = True
            self.cells[thing.r][thing.c] = None
            thing.c, thing.r = c, r
            self.cells[r][c] = thing
            x, y = thing.home()
            thing.angle += 60 * (dc or 1)
            yield thing.glide(x, y, 0.035)
            if thing.gone:
                return
        thing.shot = False
        self.lands(thing, way)

    def lands(self, thing, way):
        """Everybody hears which one it was."""
        name = thing.picture
        x, y = thing.home()
        if name == "hard_clock":
            self.sound("alarm")
            thing.wiggle()
            for s in self.stuff:
                if s is not thing and abs(s.c - thing.c) < 3 and abs(s.r - thing.r) < 3:
                    s.hop(12, 0.25)
        elif name == "hard_shampoo":
            self.sound("bottle")
            self.sound("splash")
            self.cells[thing.r][thing.c] = None
            if thing in self.stuff:
                self.stuff.remove(thing)
            thing.remove()
            self.burst("smoke", (x, y), 14)
            self.shake(5, 0.3)
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    there = self.at_cell(thing.c + a, thing.r + b)
                    if there not in (None, "wall") and not there.hard:
                        self.plop(there, (a, b))
        elif name == "hard_duck":
            self.sound("knock")
        elif name == "hard_ukulele":
            self.sound("board")
        elif name == "hard_rock":
            self.sound("stone")
            self.shake(5, 0.25)
        else:
            self.sound("hurdle")
            self.shake(2, 0.1)
        self.burst("dust", (x, y + 12), 4)

    # ------------------------------------------------------------ what falls

    def falls(self, dt):
        # only when something has moved does anybody have to look whether it still lies on something
        if self.stirred:
            self.stirred = False
            self.loose = [s for s in self.stuff if s.hard]
        busy = []
        for s in self.loose:
            if s.gone or s.shot:
                continue
            busy.append(s)
            dc, dr = self.down
            if s.picture == "hard_duck":
                dc, dr = -dc, -dr
            if s.falling:
                s.falling += dt / FALL
                if s.falling < 2:
                    continue
                s.falling = 0
                s.fell += 1
            elif not s.shaking:
                s.fell = 0
            c, r = s.c + dc, s.r + dr
            there = self.at_cell(c, r)
            if there is not None and s.picture == "hard_rock" and s.fell and there != "wall" and not there.hard:
                self.plop(there, (dc, dr))
                there = None
            if there is not None:
                if s.fell:
                    s.fell = 0
                    self.stirred = True
                    self.lands(s, (dc, dr))
                    if s.gone:
                        return
                s.shaking = 0
                busy.pop()
                continue
            if (c, r) in ((self.c, self.r), (self.c2, self.r2)):
                if s.fell and self.flat <= 0:
                    self.knock(s)
                s.fell = 0
                s.shaking = 0
                continue
            if not s.fell:
                s.shaking += dt
                s.angle = 9 * math.sin(self.time * 40)
                if s.shaking < WOBBLE:
                    continue
                s.angle = 0
            s.shaking = 0
            self.cells[s.r][s.c] = None
            s.c, s.r = c, r
            self.cells[r][c] = s
            s.falling = 1
            self.stirred = True
            x, y = s.home()
            s.glide(x, y, FALL)
        if not self.stirred:
            self.loose = busy

    def knock(self, thing):
        """Flat for a moment. Only his tail sticks out."""
        self.flat = 0.8
        self.going = None
        self.c2, self.r2 = self.c, self.r
        self.sound("stick")
        self.shake(5, 0.25)
        self.thor.pop(0.8)
        self.thor.flash()
        self.burst("stars", self.thor, 7)

    # ------------------------------------------------------------ every moment

    def update(self, dt):
        if self.place == "heap":
            self.digs(dt)
            if self.later_kick > self.time and self.going is None and not self.busy:
                self.later_kick = 0
                self.kick()
            self.falls(dt)
            self.heap_moves(dt)
            self.draws_him(dt)
        elif self.place == "floats":
            self.floats(dt)
        elif self.place == "sky":
            self.falling_down(dt)
        elif self.place == "lake":
            self.floats_there()

    def heap_moves(self, dt):
        """The whole heap groans and slides over, or a wave runs through it."""
        was = abs(self.lean) > 0.3 or abs(self.leans) > 2 or self.time - self.wave_at < 1.3
        self.leans += (-150 * self.lean - 9 * self.leans) * dt
        self.lean += self.leans * dt
        if was:
            for s in self.stuff:
                if s.falling or s._trip:
                    continue
                x, y = s.home()
                s.x = x + self.lean * (1 - 0.4 * s.r / TALL)
                s.y = y - self.hop_at(x)
        long = self.time - self.found_at       # the longer he looks for one, the easier it is to see
        for p in self.passes:
            x, y = middle(p.c, p.r)
            p.x = x + self.lean
            p.z = 60 + self.hop_at(x)
            covered = self.cells[p.r][p.c] is not None
            # only his lamp makes them glow through the clothes. until then he has to go by who hangs above it
            far = abs(p.x - self.thor.x) + abs(p.y - 60 - self.thor.y)
            seen = 1 if self.doing_first else clamp((250 + 90 * max(0, long - 5) - far) / 90, 0, 1)
            p.alpha = seen * (0.8 + 0.2 * math.sin(self.time * 5 + p.c)) if covered else 1
            p.shines = (32 + 6 * math.sin(self.time * 5 + p.c)) * (seen if covered else 1)
        for who in list(self.friends):
            if long > 5 and not who.leaves and not self.ringer and self.time > who.says:
                who.words.text, who.says = "Dig here!", self.time + 2
            under = abs(self.thor.x - who.words.x) < 112 and self.thor.y < 160      # nobody talks across his face
            behind = who.words.x > 420 and not who.leaves and self.time < self.found_at + 1.9     # the passport lies open there, so he says it after that
            if behind and self.time < who.says:
                who.says += self.dt
            who.words.alpha = 1 if self.time < who.says and not under and not behind else 0
            goal = 20 if who.leaves else 84 + 3 * math.sin(self.time * 5 + who.at_x)
            who.y += (goal - who.y) * min(1, 9 * dt)
            who.x = who.at_x + self.lean * 0.6
            who.angle = 180 + 5 * math.sin(self.time * 3 + who.at_x) - 24 * self.down[0]
            if who.leaves and who.y < 30:
                self.friends.remove(who)
                who.words.remove()
                who.remove()

    def hop_at(self, x):
        t = self.time - self.wave_at - x / 900
        return 26 * math.sin(math.pi * t / 0.42) if self.wave_at and 0 < t < 0.42 else 0

    def draws_him(self, dt):
        k = min(1, self.gone_by) if self.going else 0
        x, y = middle(self.c, self.r)
        if self.going:
            x += self.going[0] * CELL * k
            y += self.going[1] * CELL * k
        thor = self.thor
        lunge = self.lunge
        if lunge:
            self.lunge = max(0, lunge - dt * 6)
            x += self.faces[0] * 14 * lunge
            y += self.faces[1] * 14 * lunge
        thor.x = x + self.lean * 0.8
        thor.y = y - self.hop_at(x)                   # he lies right in his row, so nothing of him is cut off in the lowest one
        if self.faces == LEFTWARD:
            thor.flip = True
        elif self.faces == RIGHTWARD:
            thor.flip = False
        want = TURNS[self.faces]
        if thor.flip:
            want = -want
        d = want - thor.angle
        thor.angle += d * min(1, 16 * dt)
        self.shows_the_key()
        # his headlamp comes a bit late
        lx, ly = x + self.faces[0] * 62, y + self.faces[1] * 62
        self.lamp.x += (lx - self.lamp.x) * min(1, 7 * dt)
        self.lamp.y += (ly - self.lamp.y) * min(1, 7 * dt)

    def shows_the_key(self):
        """Over him hangs the key he needs: all the time until he has the first passport, and later when he can't find the next one."""
        c, r = self.c, self.r
        ahead = self.at_cell(c + self.faces[0], r + self.faces[1])
        hard = self.going is None and ahead not in (None, "wall") and ahead.hard
        kick = hard and self.kicked < 3 and ahead is not self.hopeless or self.beside_the_clock()
        key, word = None, ""
        helps = not self._acting and (self.ringer or not self.held_now or self.time > self.found_at + 5)
        if helps and not self.by_mouse:
            if self.target not in self.passes:
                self.target = min(self.passes, key=lambda p: abs(p.c - c) + abs(p.r - r)) if self.passes else None
            key = self.way_there(self.ringer or self.target)
            if key:
                kick = hard and KEYS[key] == self.faces or self.beside_the_clock()
                word = "Dig"
        if kick:
            key, word = ("click" if self.by_mouse else "space"), "Kick"
        # never in front of him, of where he's going or behind the line on top
        if self.faces[0]:
            self.tip.aside = (0, 0) if r > 1 and key != "up" else (0, 131)
            if key == "down" and r < 2:
                self.tip.aside = (108 if self.target and self.target.c < c else -108), 128      # lower than what the heads up there say
        else:
            self.tip.aside = (84 if self.target and self.target.c < c else -84), 85 if r > 1 else 128
        self.tip.show(key, word)

    def way_there(self, goal):
        """The arrow that brings him closer: first up or down, then to the side."""
        if goal is None:
            return None
        across, down = goal.c - self.c, goal.r - self.r
        ways = []
        if abs(down) > 1:
            ways.append("down" if down > 0 else "up")
        if abs(across) > 1:
            ways.append("right" if across > 0 else "left")
        for key in ways + ["left", "right"]:
            there = self.at_cell(self.c + KEYS[key][0], self.r + KEYS[key][1])
            if there != "wall" and (there is None or there is not self.hopeless):
                return key if ways else None
        return None

    # ------------------------------------------------------------ the rope slips, and nothing weighs anything

    def nothing_weighs(self):
        """Everything hangs in the air, him too, and two of the ones he missed drift by once more."""
        self.call()
        self.sound("rope")
        self.sound("cork_pop")
        self.busy = 9
        self.leans += 200
        self.shake(5, 0.4)
        yield 0.7
        self.place = "floats"
        self.still, self.flown = 3.0, 0.0
        self.lantern.stop()
        self.lantern.turn(-170, 2.5)
        self.thor.stop()
        self.thor.picture, self.thor.joint, self.thor.flip, self.thor.scale, self.thor.tint = "thor_star", "middle", False, 1, None
        self.speed_x, self.speed_y = random.choice((-40, 40)), 30
        self.next_push = 0
        for coin in self.coins:
            coin.vx, coin.vy = random.uniform(-30, 30), random.uniform(-24, 24)
        for i, s in enumerate(list(self.stuff)):
            s.stop()
            far = 1 if s.hard or i % 5 else 3
            s.vx, s.vy = random.uniform(-26, 26) * far, random.uniform(-22, 22) * far
            s.turning = random.uniform(-40, 40)
        self.passes = []
        for i in self.missed[:max(2, min(4, self.need - len(self.held_now)))] + [8]:
            x = random.choice((random.randint(60, 220), random.randint(420, 580)))
            p = Actor("passport" if i < 8 else "claw_passport", x, random.randint(130, 270), layer="air", joint="middle", shadow=False, shines=40)
            p.whose, p.vx, p.vy, p.turning = i, random.uniform(-20, 20), random.uniform(-16, 16), random.uniform(-50, 50)
            self.passes.append(p)
        self.says_for("Nothing weighs anything! Fly!", "Grab the ones you missed!" if self.missed else "There's a ninth one! Get it!", 1.6)
        until = self.time + 9
        while self.time < until and (self.passes or self.time < until - 4):
            yield 0
        for p in self.passes:
            p.remove()
        self.passes = []

    def push(self, way):
        """One stroke through the air."""
        if self.time < self.next_push:
            return
        self.next_push = self.time + 0.22
        self.speed_x = clamp(self.speed_x + way[0] * 150, -240, 240)
        self.speed_y = clamp(self.speed_y + way[1] * 150, -240, 240)
        self.sound("cloth")

    def shows_how_to_fly(self, dt, flies):
        """The arrows hang over him until he has flown for a second, and again when he stays in one spot for three."""
        if flies:
            self.flown += dt
            if self.flown > 0.9:
                self.still = 0
        else:
            self.still += dt
        # with the mouse he goes wherever that is
        if self.still >= 3 and self.passes and not self.by_mouse:
            self.tip.aside = 0, 0
            self.tip.show("left", "[up] [down] [right] Fly")
        else:
            self.tip.show()

    def floats(self, dt):
        way = self.wish()
        self.shows_how_to_fly(dt, way)
        if way and self.time > self.next_push + 0.12:
            self.push(way)
        k = 1 - 0.75 * dt
        self.speed_x *= k
        self.speed_y *= k
        thor = self.thor
        thor.x += self.speed_x * dt
        thor.y += self.speed_y * dt
        if not 40 < thor.x < 600:
            self.speed_x = -self.speed_x * 0.6
            thor.x = clamp(thor.x, 40, 600)
        if not 112 < thor.y < 268:
            self.speed_y = -self.speed_y * 0.6
            thor.y = clamp(thor.y, 112, 268)
        thor.angle += (self.speed_x * 0.45 + 12) * dt
        self.c, self.r = int(clamp((thor.x - 14) // CELL, 0, WIDE - 1)), int(clamp((thor.y - 80) // CELL, 0, TALL - 1))
        self.lamp.x, self.lamp.y = thor.x, thor.y
        for s in self.stuff:
            s.x += s.vx * dt
            s.y += s.vy * dt
            s.angle += s.turning * dt
            if not 24 < s.x < 616:
                s.vx = -s.vx
                s.x = clamp(s.x, 24, 616)
            if not 96 < s.y < 286:
                s.vy = -s.vy
                s.y = clamp(s.y, 96, 286)
            dx, dy = s.x - thor.x, s.y - thor.y
            if abs(dx) < 34 + 10 * s.w and abs(dy) < 36 + 8 * s.h:
                s.vx += (dx * 1.4 + self.speed_x * 0.4) * dt * 8
                s.vy += (dy * 1.4 + self.speed_y * 0.4) * dt * 8
                s.vx, s.vy = clamp(s.vx, -170, 170), clamp(s.vy, -170, 170)
        for p in self.passes + self.coins:
            p.x += p.vx * dt
            p.y += p.vy * dt
            if not 30 < p.x < 610:
                p.vx = -p.vx
            if not 110 < p.y < 280:
                p.vy = -p.vy
            if abs(p.x - thor.x) < 40 and abs(p.y - thor.y) < 42:
                if p in self.coins:
                    self.coins.remove(p)
                    self.pays(p)
                else:
                    self.passes.remove(p)
                    self.got(p)
                break

    # ------------------------------------------------------------ SPROING, and he has to catch every one of them again

    def sky(self):
        """The locks jump open. He falls through a huge evening sky, the suitcase falls next to him with everybody in it, and their passports fly around like birds."""
        self.flew, self.lost_ones = len([i for i in self.held_now if i < 8]), 0
        self.told = None
        self.call("The suitcase broke open!", "Catch your passports again, or they're gone" if self.held_now else None)
        self.sound("chest")
        self.sound("teeth_open")
        self.freeze(0.15)
        self.shake(8, 0.5)
        x, y = self.thor.x, self.thor.y
        for one in (self.back, self.teeth, self.lantern, self.glow, self.lamp):
            one.remove()
        for who in self.friends:
            who.words.remove()
            who.remove()
        self.friends = []
        for coin in self.coins:
            coin.remove()
        self.coins = []
        self.place = "sky"
        self.darkness = 0
        self.spins = self.fallen = 0.0
        self.heaven = Actor("tall_sky", 320, 1000, z=240, layer="floor", shadow=False)
        # far clouds first. they all lie in front of the sky and behind everybody
        self.clouds = []
        for name, x0, y0, fast, deep in (("fall_fog_0", 130, 260, 60, 1001), ("fall_fog_1", 500, 420, 90, 1002), ("fall_clouds_near", 320, 640, 150, 1003), ("fall_bank", 320, 1500, 330, 1030)):
            cloud = Actor(name, x0, deep, z=deep - y0, layer="floor", shadow=False)
            cloud.fast, cloud.deep, cloud.at_y = fast, deep, y0
            self.clouds.append(cloud)
        self.lid = Actor("open_case", 320, 1010, layer="floor", joint=(209, 255), shadow=False)
        self.others = [Actor(RAISED[i], 0, 1011 + 0.1 * (i % 2), layer="floor", joint=(32, 100), shadow=False) for i in range(8)]
        self.wall = Actor("open_case_front", 320, 1013, layer="floor", joint=(209, 5), shadow=False)
        self.case_x, self.case_y, self.tilt, self.case_to = 320.0, 236.0, 0.0, (400, 270)
        self.case_goes(0)
        plane = Actor("seaplane", 380, 1006, z=932, layer="floor", shadow=False)
        plane.glide(820, 1006, 3.4)
        plane.turn(-9, 1)
        self.thor.shines = 70
        self.thor.angle = 0
        self.burst("stars", self.thor, 16)
        self.slow(0.9, speed=0.4)
        for s in self.stuff:
            dx, dy = s.x - x, s.y - y
            far = max(30, math.sqrt(dx * dx + dy * dy))
            s.layer = "air" if chance(0.4) else None
            s.glide(s.x + dx / far * 700, s.y + dy / far * 500 - 200, 0.9 + random.random() * 0.5)
        flock = [i for i in self.held_now if i < 8] + [i for i in self.held_now if i == 8]
        self.cloud, self.waits, self.drops, self.hails, self.dropped, self.slipped, self.gentle = False, [], [], False, 0, [], False
        self.next_boot, self.next_sock = self.time + 4, 0
        self.out = self.catching = len(flock)
        self.held_now = []
        self.still, self.flown = 3.0, 0.0
        self.rubbish, self.rain, self.gull = [], [], None
        self.speed_x = self.speed_y = 0
        self.passes = []
        for k, i in enumerate(flock):
            self.flies(i, k, len(flock))
        yield 1.4
        for s in self.stuff:
            self.after(0.6, s.remove)
        self.stuff = []
        # some of them fly away under the stars, some in the thundercloud, and the last two when the lake is already there
        many = len(flock)
        self.gentle = many < 7 or self.easy > 0        # whoever hasn't got them all yet doesn't lose another one to the ice, and they fly away slower
        last = 2 if many > 4 else 1 if many > 1 else 0
        storm = max(1, (many - last) // 2)
        yield from self.under_the_stars(last + storm)
        if many:
            yield from self.in_the_cloud(storm)
            yield from self.over_the_lake()
        yield 0.45
        self.call()

    def under_the_stars(self, stay):
        """One after the other leaves the others and flies off, and whoever isn't caught by then is gone."""
        self.count("Fly and catch them all again!")
        begun = self.time
        leaves = begun + 1.5
        while len(self.passes) > stay:
            self.case_to = ((430, 262), (208, 288))[min(1, int((self.time - begun) / 6.5))]
            left = [p for p in self.passes if not p.off]
            if left and self.time > leaves and len(self.passes) - len(left) + stay < len(self.passes):
                leaves = self.time + 1.9 + 0.2 * self.easy
                # it's always the one that's furthest away from him
                self.flies_off(max(left, key=lambda p: abs(p.x - self.thor.x)))
            self.things_come_up(2)
            yield 0

    def things_come_up(self, often):
        """Boots from below, and all their clothes."""
        if self.time > self.next_boot:
            self.next_boot = self.time + often + random.uniform(-0.4, 0.4)
            self.junk_comes_up()
        if self.time > self.next_sock:
            self.next_sock = self.time + 0.17
            self.blows_out()

    # ------------------------------------------------------------ the thundercloud

    def cloud_goes_by(self, behind_it, tint="#ffffff"):
        """A whole bank of clouds goes up in front of everything, and behind it is another part of the sky."""
        self.sound("whoosh")
        bank = [Actor("fall_bank", 320, 450 + 62 * i, layer="screen", shadow=False, flip=i % 2 == 1, tint=tint) for i in range(9)]
        for one in bank:
            one.glide(320, one.y - 1000, 1.1)
            self.after(1.15, one.remove)
        yield 0.5
        behind_it()
        yield 0.4

    def goes_dark(self):
        """In the cloud it's so dark that nobody sees anything but what glows, and the rain stands still, because he falls as fast as it does."""
        self.waits = [p.whose for p in self.passes]
        for p in self.passes:
            p.glow.remove()
            p.remove()
        self.passes = []
        self.cloud, self.bright = True, 0.0
        self.inner = Actor("storm_sky", 320, 1000.5, z=606, layer="floor", shadow=False)
        self.drops = [Actor("rain", 320, 300 * i, layer="screen", alpha=0.55, shadow=False) for i in range(3)]
        for cloud in self.clouds:
            cloud.tint = "#5a6884"
        self.lid.shines = 150

    def gets_light(self):
        """Out of the cloud, and it's a golden evening over the lake."""
        self.cloud = False
        self.darkness = 0
        self.inner.remove()
        for one in self.drops:
            one.remove()
        self.drops = []
        for cloud in self.clouds:
            cloud.tint = "#ffffff"
        self.lid.shines = 0
        self.fallen = 14.5

    def flash(self, x):
        """Lightning, and for a moment you see everything."""
        self.bright = 1.0
        bolt = Actor("storm_bolt", clamp(x + random.randint(-30, 30), 40, 600), 1000.7, z=random.randint(796, 846), layer="floor", flip=chance(0.5), shadow=False)
        self.after(0.16, bolt.remove)
        self.sound("thunder")
        self.shake(5, 0.25)

    def in_the_cloud(self, many):
        """They hide in the cloud. It rumbles where the next one is, and then it shoots out over his head and falls back in."""
        self.told = None
        self.call("Into the thundercloud!")
        yield from self.cloud_goes_by(self.goes_dark, "#6a7690")
        self.case_to = (320, 306)
        waiting, self.waits = self.waits[:many], self.waits[many:]
        self.flash(320)
        yield 0.5
        self.count("Fly to the light and catch it!")
        side = 1 if self.thor.x < 320 else -1
        again = 4                                  # so many times one of them comes out once more
        hailed = twice = False
        while waiting:
            # the last two come out at the same time, one on each side
            two = len(waiting) == 2 and many > 2 and not twice
            if two:
                twice, self.told = True, None
                self.call("Two at once! Catch both!")
            for _ in range(2 if two else 1):
                whose = waiting.pop(0)
                x = clamp(320 + side * random.randint(170, 230), 60, 580)
                side = -side
                spot = Actor("glow_gold", x, 262, layer="air", joint="middle", shadow=False, scale=0.4, alpha=0.8, lit=True, shines=120)
                spot.grow(1.0, 0.8)
                yield 0.85 + 0.08 * self.easy
                spot.remove()
                self.flash(x)
                self.shoots_up(whose, x)
                if two:
                    yield 0.25
            if two:
                self.told = None
                self.after(0.8, lambda: self.count("Fly to the light and catch it!") if self.told is None and self.cloud else None)
            since = self.time
            while [p for p in self.passes if p.arc]:
                for p in list(self.passes):
                    if p.arc and self.time - p.since > 1 and p.y > 312:
                        if again > 0:
                            again -= 1
                            self.passes.remove(p)
                            waiting.append(p.whose)
                            p.glow.remove()
                            p.remove()
                        else:
                            self.is_gone(p)
                self.things_come_up(2.4)
                yield 0
            yield 0.35 if self.time - since < 2 else 0.1
            if not hailed:
                hailed = True
                yield from self.hail()
        self.told = None

    def hail(self):
        """Balls of ice as big as he is. There's always one way through, and whoever gets hit drops a passport."""
        self.told = None
        self.call("Hail! Fly between the balls of ice!", None if self.gentle else "Whoever gets hit drops a passport")
        self.flash(320)
        self.hails = True
        yield 0.3
        gap = clamp(self.thor.x, 130, 510)
        for k in range(9):
            if self.dropped:                       # it has done enough, now he needs the time to get it back
                break
            gap = clamp(gap + random.choice((-1, 1)) * random.randint(35, 95), 100, 540)
            for x in (60, 164, 268, 372, 476, 580):
                x += random.randint(-22, 22)
                if abs(x - gap) > 104 and chance(0.68):
                    s = Actor(ICE[0], x, 340 + random.randint(0, 40), layer="air", joint="middle", shadow=False, lit=True)
                    s.rises, s.turning, s.hit, s.ice = 215 + 8 * k - 20 * self.easy, 0, False, True
                    self.rubbish.append(s)
            if k % 3 == 1:
                self.flash(random.randint(80, 560))
            yield 0.49
        yield self.until(lambda: not self.passes and not [s for s in self.rubbish if s.ice], 5)
        self.hails = False
        self.count("Fly to the light and catch it!")

    def drops_one(self):
        """The ice hits him, and one of the passports he had slips out of his paws. It isn't gone yet."""
        mine = [i for i in self.held_now if i < 8]
        if not mine or self.dropped or self.gentle:
            return
        self.dropped += 1
        whose = random.choice(mine)
        self.held_now.remove(whose)
        p = self.flies(whose, 0, 1)
        p.x, p.y = self.thor.x, self.thor.y - 20
        self.flies_off(p, says=False)
        p.middle, p.from_y, p.rises, p.born = clamp(self.thor.x + random.choice((-90, 90)), 96, 544), max(150, self.thor.y), 34, self.time - 1
        self.float("Oh no!", (self.thor.x, self.thor.y - 40), "bad")
        self.told = None
        self.count("You dropped one! Get it back!")

    def shoots_up(self, whose, x):
        p = self.flies(whose, 0, 1)
        p.arc = x, (320 - x) * random.uniform(0.12, 0.3), 306, -290
        p.x, p.y, p.since, p.born = x, 306, self.time, self.time - 2
        p.picture = "fly-%d-1" % whose
        self.burst("sparks", (x, 288), 10)
        self.sound("whoosh")

    # ------------------------------------------------------------ and out of it

    def over_the_lake(self):
        """The last two, and the gull wants one of them."""
        self.call("We're through the cloud!")
        yield from self.cloud_goes_by(self.gets_light)
        self.case_to = (430, 296)
        for k, whose in enumerate(self.waits):
            p = self.flies(whose, k, len(self.waits))
            p.x, p.y = -40 if k else 680, 110
        many, self.waits = len(self.passes), []
        if many == 2:
            self.count("Get the last two!")
            self.after(1.1, lambda: self.run(self.steals(random.choice(self.passes))) if len(self.passes) == 2 else None)
        begun, slowly = self.time, False
        while self.passes:
            left = [p for p in self.passes if not p.off and not p.stolen]
            if many == 2 and len(self.passes) == 2 and left and self.time > begun + 5.5:
                self.flies_off(left[0])
            if len(self.passes) == 1 and not slowly and not self.passes[0].stolen and (many < 2 or not self.passes[0].off):
                slowly = True
                self.last_one(self.passes[0])
            self.things_come_up(1.9)
            yield 0

    def flies(self, whose, k, many):
        """One passport out of the flock. It flaps with its two covers and goes around the suitcase in its own circle."""
        p = Actor("fly-%d-0" % whose, self.thor.x, self.thor.y, joint="middle", shadow=False, lit=True, shines=64)
        p.whose, p.off, p.stolen, p.arc, p.born = whose, False, None, None, self.time
        p.around = 2 * math.pi * (k * 2 % max(1, many) + (k * 2 // max(1, many)) * 0.5 if many % 2 == 0 else k * 2 % many) / max(1, many)
        p.wide, p.high = (244, 214)[k % 2], (78, 60)[k % 2]
        p.beats, p.shy_x, p.shy_y = random.random() * 6, 0.0, 0.0
        p.glow = Actor("glow_gold", p.x, 1040, z=1040 - p.y, layer="floor", joint="middle", shadow=False, alpha=0.9)
        self.passes.append(p)
        return p

    def flies_off(self, p, says=True):
        """It has seen enough and goes home. That's the one he should catch now."""
        # it stays on its side of him, so nobody gets it by waiting
        away = max(170, abs(p.x - self.thor.x)) * (1 if p.x > self.thor.x else -1)
        p.off, p.since, p.middle = True, self.time, clamp(self.thor.x + away, 96, 544)
        p.from_y, p.rises = clamp(p.y, 150, 236), (27 if self.gentle else 36) - 2.5 * self.easy + 1.7 * min(14, self.fallen)
        self.sound("cloth")
        if p.whose < 8 and says:
            self.others[p.whose].say(random.choice(("That one's mine!", "Mine's flying away!", "Not mine!", "Get that one!")), 1.2)

    def last_one(self, p):
        """Only one is left, and everything gets slow."""
        p.off, p.since, p.middle, p.from_y, p.rises = True, self.time + 0.4, 320, 176, 17
        self.slow(1.5, speed=0.45)
        self.told = None
        self.count("Get the last one!")

    def steals(self, p):
        """A gull takes one of them along. It lets go when he bumps into it."""
        gull = self.gull = Actor("gull-flap", 690, 96, layer="air", joint="middle", shadow=False)
        self.sound("gull")
        since = self.time
        while not p.gone and p in self.passes and self.time < since + 3:
            dx, dy = p.x - gull.x, p.y - 30 - gull.y
            far = math.sqrt(dx * dx + dy * dy)
            if far < 14:
                break
            gull.x, gull.y, gull.flip = gull.x + dx / far * 330 * self.dt, gull.y + dy / far * 330 * self.dt, dx > 0
            gull.picture = "gull" if int(self.time * 9) % 2 else "gull-flap"
            yield 0
        if p in self.passes and not p.off:
            p.stolen, way = gull, 1 if gull.x < 320 else -1
            self.sound("gull")
            if p.whose < 8:
                self.others[p.whose].say("Hey! That's mine!", 1.4)
            gull.flip = way > 0
            while p in self.passes and -40 < gull.x < 680:
                gull.x += way * 92 * self.dt
                gull.y += (112 + 26 * math.sin(self.time * 2) - gull.y) * min(1, 3 * self.dt)
                gull.picture = "gull" if int(self.time * 9) % 2 else "gull-flap"
                yield 0
            if p in self.passes:
                self.is_gone(p)
            else:
                self.sound("gull")
        gull.flip = gull.x < 320
        yield gull.glide(-60 if gull.x < 320 else 700, 20, 0.9)
        gull.remove()

    def blows_out(self):
        """The wind blows their clothes out of the suitcase, and some of them come from further down."""
        if len(self.rain) > 13:
            return
        name = random.choice(("soft_sock", "soft_sock_2", "soft_hat", "soft_scarf", "soft_shirt", "soft_jeans", "soft_towel", "soft_hat_2", "soft_sock", "soft_sock_2", "soft_scarf"))
        inside = chance(0.6)
        s = Actor(name, self.case_x + random.randint(-150, 150) if inside else random.randint(20, 620), 1020, layer="floor", joint="middle", shadow=False)
        s.z = 1020 - (self.case_y - 10 if inside else 350)
        s.tint = random.choice(DYES.get(name, ("#ffffff",)))
        s.rises, s.vx, s.turning, s.angle = random.randint(120, 230), random.randint(-70, 70), random.randint(-150, 150), random.randint(0, 360)
        self.rain.append(s)

    def junk_comes_up(self):
        s = Actor(random.choice(("hard_boot", "hard_boot", "hard_duck", "hard_clock")), random.randint(60, 580), 340, layer="air", joint="middle", shadow=False)
        s.rises, s.turning, s.hit = random.randint(120, 175), random.choice((-1, 1)) * random.randint(120, 220), False
        s.ice = False
        self.rubbish.append(s)

    def case_goes(self, dt):
        """The giant suitcase rocks from side to side, and all eight have their arms up like on a roller coaster."""
        t = self.time
        self.case_x += (self.case_to[0] - self.case_x) * min(1, 0.9 * dt)
        self.case_y += (self.case_to[1] - self.case_y) * min(1, 0.9 * dt)
        x, y = self.case_x + 26 * math.sin(t * 0.9), self.case_y + 9 * math.sin(t * 1.7)
        self.tilt = 6.5 * math.sin(t * 1.15)
        c, s = math.cos(math.radians(self.tilt)), math.sin(math.radians(self.tilt))
        for part in (self.lid, self.wall):
            part.x, part.z, part.angle = x, part.y - y, self.tilt
        for i, who in enumerate(self.others):
            across, down = -157 + 45 * i, 12 + 3.5 * math.sin(t * 7 + i * 1.9) - (4 if i % 2 else 0)
            who.x, who.z, who.angle = x + across * c - down * s, who.y - (y + across * s + down * c), self.tilt + 4 * math.sin(t * 5 + i)

    def falling_down(self, dt):
        """He falls and steers with all four paws, and whatever weighs less than a panther comes up from below."""
        if self.cloud:
            self.bright = max(0, self.bright - 2.4 * dt)
            self.darkness = 0.56 * (1 - min(1, self.bright * 1.3))
            self.inner.z = min(650, self.inner.z + 3 * dt)
            for one in self.drops:
                one.y -= 150 * dt
                if one.y < -20:
                    one.y += 900
        else:
            self.fallen += dt
            k = clamp(self.fallen / 19, 0, 1)
            self.heaven.z = 240 + 430 * k * k * (3 - 2 * k)   # from the stars down to where the sun still is
            self.darkness = 0.36 * (1 - k)
        self.case_goes(dt)
        for cloud in self.clouds:
            cloud.at_y -= cloud.fast * dt
            if cloud.at_y < -10:
                cloud.at_y += 620 if cloud.fast < 200 else 2100
                if cloud.fast < 100:
                    cloud.x = random.randint(80, 560)
            cloud.z = cloud.deep - cloud.at_y
        thor = self.thor
        dx, dy = self.arrows
        if not (dx or dy) and self.mouse and self.mouse[1] > 0:
            mx, my = self.mouse[0] - thor.x, self.mouse[1] - thor.y
            far = math.sqrt(mx * mx + my * my)
            if far > 6:
                k = min(1, far / 30)
                dx, dy = mx / far * k, my / far * k
        elif dx and dy:
            dx, dy = dx * 0.75, dy * 0.75
        if self.spins > 0:
            self.spins -= dt
            thor.angle += 900 * dt
            dx = dy = 0
        else:
            thor.angle += (dx * 24 + 5 * math.sin(self.time * 4) - thor.angle % 360 + (360 if thor.angle % 360 > 180 else 0)) * min(1, 9 * dt)
        self.shows_how_to_fly(dt, dx or dy)
        k = min(1, 9 * dt)
        self.speed_x += (dx * 285 - self.speed_x) * k
        self.speed_y += (dy * 245 - self.speed_y) * k
        thor.x = clamp(thor.x + self.speed_x * dt, 40, 600)
        thor.y = clamp(thor.y + self.speed_y * dt, 84, 262)
        for p in list(self.passes):
            self.flaps(p, dt)
            reach = 60 if p.arc else 54
            if self.time - p.born > 1.6 and self.spins <= 0 and abs(p.x - thor.x) < reach and abs(p.y - thor.y) < reach - 2:
                self.caught(p)
            elif p.off and p.y < 28 and p.from_y - p.rises * (self.time - p.since) < 34:
                self.is_gone(p)
        for s in list(self.rubbish):
            s.y -= s.rises * dt
            s.angle += s.turning * dt
            if s.ice:
                s.picture = ICE[int(self.time * 15 + s.x) % 16]
            near = 42 if s.ice else 34
            if not s.hit and self.spins <= 0 and abs(s.x - thor.x) < near and abs(s.y - thor.y) < near:
                s.hit = True
                self.spins = 0.7
                self.sound("stick")
                self.shake(4, 0.2)
                if s.ice:
                    self.drops_one()
                self.burst("stars", self.thor, 6)
                s.turning *= 3
            if s.y < -40:
                self.rubbish.remove(s)
                s.remove()
        for s in list(self.rain):
            s.z += s.rises * dt
            s.x += s.vx * dt
            s.angle += s.turning * dt
            y = s.y - s.z
            if abs(s.x - thor.x) < 40 and abs(y - thor.y) < 40:           # they get out of his way
                s.vx += (260 if s.x > thor.x else -260) * dt * 6
            if y < -50:
                self.rain.remove(s)
                s.remove()

    def flaps(self, p, dt):
        """Where it flies, and how its covers beat. In the flock it glides, and when it's off it has to work."""
        p.beats += dt * (13 if p.off or p.stolen else 8)
        p.picture = "fly-%d-%d" % (p.whose, FLAPS[int(p.beats) % len(FLAPS)])
        t = self.time - p.born
        if p.arc:                                  # out of the cloud on one side, over his head, and into it again on the other
            s = self.time - p.since
            x, y = p.x, p.y
            p.x, p.y = p.arc[0] + p.arc[1] * s, p.arc[2] + p.arc[3] * s + 107 * s * s
            p.angle = clamp((p.x - x) / max(dt, 0.001) * 0.16, -24, 24)
            p.glow.x, p.glow.z, p.glow.alpha, p.shines = p.x, 1040 - p.y, 1, 130 + 14 * math.sin(self.time * 9)
            return
        if p.stolen:
            goal = p.stolen.x, p.stolen.y + 34
        elif p.off:
            s = max(0, self.time - p.since)
            goal = p.middle + 52 * math.sin(1.9 * s), p.from_y - p.rises * s + 9 * math.sin(3.8 * s)
        else:
            a = p.around + 0.62 * t + 0.16 * math.sin(t * 0.9 + p.around * 3)
            goal = 320 + 34 * math.sin(t * 0.5) + p.wide * math.cos(a), 148 + p.high * math.sin(a) + 9 * math.sin(t * 2.3 + p.around)
            # like birds they get out of his way, but he's faster
            dx, dy = p.x - self.thor.x, p.y - self.thor.y
            far = max(1, math.sqrt(dx * dx + dy * dy))
            if far < 165 and t > 1.4:
                p.shy_x += dx / far * (165 - far) * 25 * dt
                p.shy_y += dy / far * (165 - far) * 25 * dt
        calm = max(0, 1 - (4 if p.off else 1.1) * dt)
        p.shy_x, p.shy_y = p.shy_x * calm, p.shy_y * calm
        if not p.stolen:
            goal = goal[0] + p.shy_x, clamp(goal[1] + p.shy_y, 20 if p.off else 52, 268)
        k = min(1, (3.2 if t < 1.6 else 8) * dt)
        dx = (clamp(goal[0], 44, 596) - p.x) * k
        p.x += dx
        p.y += (goal[1] - p.y) * k
        p.angle += (clamp(dx / max(dt, 0.001) * 0.1, -22, 22) - p.angle) * min(1, 6 * dt)
        p.glow.x, p.glow.z = p.x, 1040 - p.y
        p.glow.alpha = (0.8 + 0.2 * math.sin(self.time * 9)) if p.off else 0.45
        p.shines = 104 + 10 * math.sin(self.time * 9) if p.off else 60

    def is_gone(self, p):
        self.passes.remove(p)
        self.float("Gone!", (clamp(p.x, 60, 580), 58), "bad")
        self.sound("whoosh")
        self.missed.append(p.whose)
        self.lost_ones += p.whose < 8
        self.count(self.doing)
        p.glow.remove()
        p.remove()

    def caught(self, p):
        if p.arc and p.whose not in self.slipped:  # it's wet from the rain, so the first time it slips out of his paws
            self.slipped.append(p.whose)
            p.since, p.born = self.time, self.time - 1.25
            y = min(p.y, 210)
            p.arc = p.x, (90 if p.x < 320 else -90) * random.uniform(0.7, 1.2), y, -2 * math.sqrt(107 * clamp(y - 92, 26, 90))
            self.float("Slippery!", (clamp(p.x, 60, 580), max(96, p.y - 46)))
            if len(self.slipped) < 3:
                again = "It's wet and slips! Catch it again!"
                self.count(again)
                self.after(1.8, lambda: self.count("Fly to the light and catch it!") if self.doing == again and self.cloud else None)
            self.sound("plop")
            self.burst("drops", (p.x, p.y), 8)
            self.thor.pop(1.1)
            return
        self.passes.remove(p)
        self.held_now.append(p.whose)
        self.sound("page")
        self.freeze(0.05)
        self.burst("stars", (p.x, p.y), 12)
        self.thor.pop(1.14)
        self.count(self.doing)
        p.glow.remove()
        p.fly_into(self.thor, 0.16, 10)
        if p.whose < 8:
            self.others[p.whose].hop(14, 0.3)

    # ------------------------------------------------------------ the lake

    def floats_there(self):
        """The suitcase swims, and everybody on it goes up and down with it."""
        t = self.time - self.rocks
        up = self.boat + 2.5 * math.sin(self.time * 2.1) - (16 * math.exp(-3 * t) * math.cos(9 * t) if self.rocks else 0)
        self.case.z = up
        for i, who in enumerate(self.crew):
            who.z = up + 131 + 6 * (i % 2)


    def splash_down(self):
        """A cloud goes over everything, and behind it is the lake again. The suitcase comes down first, and then the bear catches him."""
        self.place = "falls"
        self.tip.show()
        self.darkness = 0
        self.sound("whoosh")
        bank = [Actor("fall_bank", 320, 450 + 62 * i, layer="screen", shadow=False, flip=i % 2 == 1) for i in range(9)]
        for one in bank:
            one.glide(320, one.y - 1000, 1.1)
        self.thor.glide(self.thor.x, 400, 0.5)
        yield 0.5
        for one in self.clouds + [self.heaven, self.lid, self.wall] + self.others + self.rubbish + self.rain + ([self.gull] if self.gull and not self.gull.gone else []):
            one.remove()
        self.clouds, self.others, self.rubbish, self.rain = [], [], [], []
        self.bear = Actor("teddy_swims", 100, 226, shadow=False)
        self.waves = [Actor("bow_wave", 24 + 25 * i, 232 + i % 2 * 3, shadow=False, hovers=2, flip=i % 2 == 0) for i in range(7)]
        self.plane = Actor("seaplane", 566, 250, hovers=3, shadow=False)
        self.pilot = Actor("sailor", 436, 288, face="west")
        self.case = Actor("big_case", 336, 236, z=330, shadow=False)
        self.crew = [Actor(RAISED[i], 336 - 123 + 35 * i, 236.1 + 0.1 * (i % 2), joint=(32, 114), shadow=False) for i in range(8)]
        self.boat = 330.0
        self.floats_there()
        thor = self.thor
        thor.stop()
        thor.layer, thor.joint, thor.angle, thor.lit = None, "middle", 0, False
        thor.x, thor.y, thor.picture = 100, -90, "thor_tuck"
        yield 0.25
        self.place = "lake"
        while self.boat > 0:                   # down comes the suitcase, with everybody on it
            self.boat = max(0, self.boat - 900 * self.dt)
            yield 0
        self.sound("splash_big")
        self.sound("hull")
        self.shake(8, 0.4)
        self.rocks = self.time
        for x in (200, 270, 340, 410, 480):
            self.burst("drops", (x, 226), 9)
        self.foam = [Actor("bow_wave", 196 + 28 * i, 243 + i % 2 * 3, shadow=False, hovers=2, flip=i % 2 == 0) for i in range(11)]
        yield 0.35
        yield thor.glide(100, 104, 0.34)
        self.bear.pop(1.16)
        self.sound("ball")
        self.shake(6, 0.3)
        for x in (30, 100, 170):
            self.burst("drops", (x, 214), 10)
        thor.turn(720, 0.95)
        yield thor.toss(352, 262, 0.95, high=150)
        thor.remove()
        self.thor = thor = Actor("thor", 352, 288, face="east")
        thor.thump(3)
        self.sound("step_wood")
        n = len([i for i in self.held_now if i < 8])
        self.tells = (self.out, n)
        # one after the other goes to the pilot, and he counts
        yield 0.25
        for k in range(n):
            p = Actor("passport", 360, 250, layer="air", joint="middle", shadow=False)
            p.turn(360, 0.24)
            p.toss(430, 250, 0.24, high=26)
            self.sound("passport")
            self.after(0.26, p.remove)
            self.pilot.say(str(k + 1), 0.6)
            yield 0.2
        if n < 8:
            fish = Actor("big_fish", 300, 232, joint="middle", layer="air", shadow=False, angle=-50, flip=True)
            self.sound("splash")
            self.burst("drops", (300, 224), 10)
            fish.turn(60, 0.7)
            yield fish.toss(430, 226, 0.7, high=80)
            fish.remove()
            self.pilot.say("And the fish has the last one." if n == 7 else "And the fish has the rest.", 1.6)
            yield 1.3
        elif 8 in self.held_now:
            self.pilot.say("Nine?", 1.2)
            yield 0.7
            page = Actor(PHOTOS[8], 320, 190, layer="screen", shadow=False)
            page.pop(1.3)
            self.sound("page")
            yield 1.7
            page.glide(320, -40, 0.3)
        yield 0.4
        if n >= self.need:
            self.earn(1)
        if n >= STARS[1]:
            self.earn(2)
        if n >= STARS[2]:
            self.earn(3)
        if n >= self.need:
            self.cheer()
            for who in self.crew:
                who.hop(14, 0.35)
        how = "Everybody can come along!" if n > 7 else "Most of them can come along!" if n >= self.need else "We're still looking for the rest!"
        self.finish(how, "You held on to %d of 8 passports." % n,
                    *["There %s in that suitcase, too." % ("was 1 cent" if self.score == 1 else "were %d cents" % self.score)] * (self.score > 0))
