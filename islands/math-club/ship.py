"""Year 3. Solve for X: Thor hangs on a crane and loads an old ship, and it only stays level when both sides count the same."""
import math
import random

from job import Job, counted
from minigame import Actor, Game, KeyPlate, Line, Words, chance, clamp, people, pictures, shuffled

pictures("y3_crates.png", 40, 44, ["crate_%d" % n for n in range(1, 10)] + ["crate_x", "crate_open"])
people("boy-teal-hat girl-goggles")

MIDDLE, HEEL, DECK = 320, 286, 100      # the ship leans round this spot in the water, and the deck is so far over it
STEP, RAIL = 40, 218                   # from mark to mark, and where the deck ends
PAWS, LEGS = 50, 76                    # how high his paws hang, and how far under them his feet are
LIP = 8                                # so much of the deck is in front of the crates
TOP = -70                              # up there the rope comes off the crane
LEAN, STIFF, CALM = 0.45, 2.6, 0.3     # degrees for every point one side has more, how fast she leans, how fast she calms down
TIPS, ALONE = 1.25, 0.4                # how much faster she tips over in the storm, and how much of him counts before the water comes
SLIDES = 17                             # from here on the crates slide down the deck
LAMPS = -160, 160, -112, 112, -64, 64          # the lamps on the ropes, each one goes on when a load is level
TOWER = {"bear_awake": 46, "y3_goat": 28, "y3_octopus": 30}  # how much higher the next one sits. everybody holds on to the one in front of him
TALL = {n: 30 if n < 4 else 34 if n < 7 else 38 for n in range(1, 10)}
# who sleeps in the box, how much X is, and on which mark it belongs. from the arrow's own mark it never slides
BOXES = ("bear_awake", "It's a bear", 9, 2), ("y3_goat", "It's a goat", 5, 4), ("y3_octopus", "It's an octopus", 8, 2)
ORDER = {2: "second", 4: "fourth"}
SIDES = {-1: "left", 1: "right"}


class Crate:
    """One crate. On the ship it has a mark, 1 to 5 on the right side and -1 to -5 on the left."""

    def __init__(self, n, name=None, arrow=None):
        self.n, self.name = n, name                    # name is who sleeps in it, and then nobody knows how much it is
        self.arrow = arrow                             # the mark he gets shown right away, or "other" for the one across from the last crate
        self.tall = 40 if name else TALL[n]
        self.look = Actor("crate_x" if name else "crate_%d" % n, 0, -60, joint="bottom", shadow=False)
        self.mark = self.x = self.up = self.vx = self.vy = self.turns = 0
        self.does = "comes"

    def again(self):
        """The same one, wet."""
        return Crate(self.n, self.name, self.arrow)

    @property
    def counts(self):
        return self.n * abs(self.mark)

    def term(self):
        """What it is in the equation: 3 x 4, or 2X."""
        return "%dX" % abs(self.mark) if self.name else "%d x %d" % (self.n, abs(self.mark))


class Wave:
    """The wave on one side. It comes up out of the sea, leans over the ship and falls on it, and then the spray flies."""

    def __init__(self, side):
        self.side, self.counts = side, 40
        self.up = self.over = 0                        # how far it's out of the water, and how far it has fallen onto the ship
        self.look = Actor("y3_wave", 0, 900, joint="bottom", shadow=False, flip=side > 0)
        self.spray = Actor("y3_spray", 0, 900, joint="bottom", shadow=False, flip=side > 0, alpha=0)
        self.foam = Actor("y3_foam", 0, 900, joint="bottom", shadow=False, flip=side > 0, alpha=0)
        self.spot = 0, 0                               # where its number is

    def moves(self, sways):
        """The more it counts, the higher it gets. The water in front of the ship is always in front of its foot."""
        up = self.up * self.up * (3 - 2 * self.up)
        x = MIDDLE + self.side * (204 + 110 * (1 - up) - 40 * self.over) + 3 * math.sin(sways * 2.2)
        y = 488 - (85 + 2.92 * self.counts) * up + 45 * self.over
        angle = self.side * (7 * (1 - up) - 13 * self.over)
        puts(self.look, x, y, 345, angle)
        s, c = math.sin(math.radians(angle)), math.cos(math.radians(angle))
        far, high = self.side * 62, 92
        self.spot = x + far * c + high * s, min(262, y + far * s - high * c)

    def sprays(self, game):
        """It shoots up at the end of the ship and falls back into the sea."""
        t, self.spray.alpha = 0, 1
        while t < 1:
            t = min(1, t + game.dt / 1.05)
            rise, fall = 1 - (1 - min(1, t / 0.28)) ** 3, max(0, t - 0.28) / 0.72
            self.spray.scale = 0.6 + 0.4 * rise
            low = 300 + (40 - self.counts) * 2.2
            puts(self.spray, MIDDLE + self.side * 172, low + 90 * (1 - rise) + 245 * fall * fall, 345.5, self.side * 4 * fall)
            yield
        self.spray.alpha = 0

    def goes_down(self, game):
        while self.up > 0:
            self.up = max(0, self.up - game.dt / 0.6)
            yield
        self.over = 0


def puts(thing, x, y, row, angle=0):
    """row says who is in front of it, like y does for everybody else."""
    thing.x, thing.y, thing.z, thing.angle = x, row, row - y, angle


class SolveForX(Job, Game):
    title = "Solve for X"
    how = "Drop the crates so both sides count the same, and the ship stays level. Far from the mast counts more."
    controls = [("left", "move the crane"), ("right", "move the crane"), ("space", "let go"), ("mouse", "the crane follows it, click to let go")]
    arrows_by = "mouse"
    backs = [("y3_storm", -42, 0), ("y3_harbor", -42, 0)]
    goals = (200, 640, 1150)
    sounds_like = "sea"
    moves = ["birds"]
    school = "Math Club practices for contests, and in one of them a team works on the same problem for months."

    def start(self):
        self.lean, self.turns, self.rolls, self.sways = 0, 0, 1, 0
        self.slant, self.draws = (1, 0), 0             # cos and sin of how she leans, so it's only worked out once
        self.crates, self.loose = [], []               # what stands on the ship, and what is in the air
        self.levels, self.opened, self.part = 0, [], "load"
        self.wave = None                               # which side the water is on, and how much it counts
        self.water = {-1: 0, 1: 0}
        self.ship = Actor("y3_ship", MIDDLE, HEEL, joint=(220, DECK - LIP), shadow=False)
        self.deck = Actor("y3_deck", 0, 0, joint=(216, 46), shadow=False)
        self.mast = Actor("y3_mast", 0, 0, joint="bottom", shadow=False)
        self.terms = {}
        for mark in range(-5, 6):
            self.terms[mark] = Words("", 0, 0, 2, "#fff1cf")
            self.ship.attach(self.terms[mark], mark * STEP, 34 - DECK)
        self.sums = {}
        for side in (-1, 1):
            self.sums[side] = Words("0", 0, 0, 3, "#ffd98a")
            self.ship.attach(self.sums[side], side * 150, 78 - DECK)
        self.team = [Actor(name, 0, 0, joint="bottom", shadow=False, on_deck=x) for name, x in (("girl-goggles", -205), ("boy-teal-hat", 205))]
        self.ropes = [Line([], "#33231f", 1, layer="floor") for _ in range(2)]
        self.lamps = [Actor("lantern-orange", 0, 0, joint="top", shadow=False, tint="#4b4a5c") for _ in LAMPS]
        self.sea = Actor("y3_water", MIDDLE, 346, shadow=False, alpha=0.86)
        self.ripples = Actor("y3_ripples", MIDDLE, 347, shadow=False)
        # the crane, and everything that hangs on it
        # he starts beside the mast, so the 3, 2, 1 isn't in front of him and his first press isn't a crash
        self.crane, self.speed, self.swing, self.swings = MIDDLE + 2 * STEP, 0, 0, 0
        self.by_mouse = False
        self.goes, self.again, self.rests = 0, 0, 2    # which way he holds the key, when it goes on to the next mark, and the one where it stops
        self.rope = Line([(0, 0), (0, 1)], "#3b2a22", 2, layer="front")
        self.hook = Actor("crane_hook", 0, 0, joint="bottom", shadow=False)
        self.thor = Actor("thor_hangs", 0, 0, joint="top", shadow=False)
        self.lifted = 0
        self.load = None
        self.aims = Actor(None, 0, -99, shadow=False)
        self.whale = Actor("small_whale", MIDDLE, 600, joint="bottom", shadow=False, tint="#d6c0c9")
        self.out, self.stays = 0, 0                    # how far it's out of the water, and until when it stays there
        self.feet = self.under = MIDDLE, 150
        self.counts = 0
        self.hangs(Crate(4, arrow=-3))
        self.task = self.asks(self.load), None
        self.shows_mark, self.landed, self.gone_in, self.too_far = None, None, None, 0
        self.sunk = None                               # the box with the X, when it slid into the sea
        self.stormy = Actor("y3_storm_water", MIDDLE, 346, shadow=False, alpha=0)
        self.waves = {side: Wave(side) for side in (-1, 1)}
        self.lies = 0                                  # 0 as long as the wave's number rides on it, 1 when it's on the deck
        self.rains = [Actor("rain", MIDDLE, 300 * n, layer="air", shadow=False, alpha=0) for n in (1, 2)]
        self.runner = self.number = self.mine = None
        self.walks = 0
        self.tip = KeyPlate()                          # the key he needs next, beside him
        self.hung, self.slips = 0, 0                   # since when this crate hangs there, and how many drops or waves in a row went wrong
        self.fade("y3_harbor", 1, 0)                   # the round before this one may have stopped in the storm
        self.settle(0)
        self.dangles(0)                                # so he hangs there already when it says 3, 2, 1

    # ---- the ship

    def on_ship(self, x, up=0):
        """Where a spot of the ship is right now: so far right of the mast, and so far over the deck."""
        c, s = self.slant
        return MIDDLE + x * c + (DECK + up) * s, HEEL + x * s - (DECK + up) * c

    def from_ship(self, x, y):
        """The other way round."""
        c, s = self.slant
        x, y = x - MIDDLE, y - HEEL
        return x * c + y * s, x * s - y * c - DECK

    def side(self, side):
        """What this side counts."""
        return sum(c.counts for c in self.crates if c.mark * side > 0)

    @property
    def more(self):
        """How much more the right side counts."""
        return self.side(1) - self.side(-1)

    def stands(self, mark):
        """How high the crates on a mark are."""
        return sum(c.tall for c in self.crates if c.mark == mark)

    def leans(self, dt):
        self.sways += dt
        wants = clamp(LEAN * self.pull(), -27, 27) + self.rolls * math.sin(self.sways * 1.9)
        self.turns += (STIFF * STIFF * (wants - self.lean) - 2 * CALM * STIFF * self.turns) * dt
        self.lean += self.turns * dt
        self.slant = math.cos(math.radians(self.lean)), math.sin(math.radians(self.lean))

    def pull(self):
        """What makes her lean. In the storm it's only the water and he, because the crates stand the same on both sides."""
        if self.part == "load":
            return self.more
        # as long as there's no water he counts less, so whoever waits on the right mark early doesn't tip her over himself
        wet = max(self.water.values()) / max(1, self.counts)
        mine = 8 * self.walks / STEP * (ALONE + (1 - ALONE) * wet)
        return (TIPS - 0.12 * self.lost_rounds) * (self.water[1] - self.water[-1] + (mine if self.part == "storm" else 0))

    def settle(self, dt):
        """Puts everything where it belongs, because the ship moves all the time."""
        self.ship.angle = self.lean
        x, y = self.on_ship(0, -LIP)
        puts(self.deck, x, y, 188, self.lean)
        x, y = self.on_ship(0, 7)
        puts(self.mast, x, y, 190, self.lean)
        for who in self.team:
            x, y = self.on_ship(who.on_deck)
            puts(who, x, y, 196, -self.lean * 0.3)
            # they watch the wave when there is one, and him when there isn't
            who.face = "east" if (self.wave or -who.on_deck) > 0 else "west"
        for rope, side in zip(self.ropes, (-1, 1)):
            rope.points = [self.on_ship(0, 232), self.on_ship(side * RAIL, 4)]
        for n, (lamp, far) in enumerate(zip(self.lamps, LAMPS)):
            x, y = self.on_ship(far, 232 - abs(far) * 228 / RAIL)
            puts(lamp, x, y, 189, -self.turns * 0.5)
        ups = {}
        for crate in self.crates:
            far = crate.mark * STEP - crate.x
            crate.x += clamp(far, -300 * dt, 300 * dt)
            up = ups.get(crate.mark, 0)
            ups[crate.mark] = up + crate.tall
            crate.up = up if crate.up <= up else max(up, crate.up - 260 * dt)
            x, y = self.on_ship(crate.x, crate.up)
            puts(crate.look, x, y, 200 + crate.up * 0.01, self.lean)
        self.tower(dt)
        self.swims(dt)
        # in the storm it goes away when he's there, or it's right in front of his face
        if self.shows_mark and not (self.part == "storm" and abs(self.walks - self.shows_mark * STEP) < STEP / 2):
            self.aims.x, self.aims.y = self.on_ship(self.shows_mark * STEP, self.stands(self.shows_mark))
            self.point(self.aims)
        elif self.aims.y > 0:
            self.aims.y = -99
            self.point()
        self.weather(dt)
        self.sea.x = MIDDLE + 7 * math.sin(self.sways * 0.8)
        self.sea.y = 346 + 2 * math.sin(self.sways * 1.3)
        self.ripples.x, self.ripples.z = MIDDLE + 5 * math.sin(self.sways * 0.8 + 1), 71 + 1.5 * math.sin(self.sways * 2.1)
        self.stormy.y, self.stormy.z = 346, 4 + 4 * math.sin(self.sways * 1.7)
        self.draws += 1
        if self.draws % 4 == 1:
            self.equation()

    def weather(self, dt):
        """Rain, black water and the waves. In the harbor there's none of it."""
        self.stormy.alpha = clamp(self.stormy.alpha + dt * (0.7 if self.part == "storm" else -0.7), 0, 0.92)
        # the sun from the harbor isn't on the water in the storm
        self.sea.alpha = 0.86 * (1 - self.stormy.alpha / 0.92)
        self.ripples.alpha = 0.6 * self.sea.alpha
        if not self.stormy.alpha and self.rains[0].alpha == 0:
            return
        self.stormy.x = MIDDLE - 7 * math.sin(self.sways * 1.4)
        for rain in self.rains:
            rain.alpha = self.stormy.alpha * 0.5
            rain.y = 300 + (rain.y - 300 + 620 * dt) % 600
        for side, wave in self.waves.items():
            wave.moves(self.sways)
            wave.foam.alpha = min(1, 1.6 * self.water[side] / wave.counts)
            if wave.foam.alpha:
                x, y = self.on_ship(side * (118 + 14 * math.sin(self.sways * 3)), -9)
                puts(wave.foam, x, y, 253, self.lean)
        if self.number:
            # it rides on the wave, it's gone in the spray, and then it lies on the deck with the water
            self.number.x, self.number.y = self.on_ship(self.wave * 122, 38) if self.lies else self.waves[self.wave].spot
            self.number.x = clamp(self.number.x, 26, 614)
            self.number.alpha = 0 if 0 < self.lies < 1 else 1

    def equation(self):
        """The equation on the side of the ship: every crate has its part of it right under it."""
        # what's under water is hard to see
        for mark, word in self.terms.items():
            word.alpha = 1 if self.on_ship(mark * STEP, 34 - DECK)[1] < 274 else 0.5
        for side, word in self.sums.items():
            word.alpha = 1 if self.on_ship(side * 150, 78 - DECK)[1] < 286 else 0.6
        if self.part in ("storm", "calm"):
            return self.storm_equation()
        for mark in range(-5, 6):
            here = [c for c in self.crates if c.mark == mark]
            if mark:
                # an empty mark only says which one it is, and nobody finds out here how much X is
                m, known, text = abs(mark), sum(c.n for c in here if not c.name), str(abs(mark))
                if [c for c in here if c.name]:
                    text = "%dX+%d" % (m, known * m) if known else "%dX" % m
                elif known:
                    text = "%dx%d" % (known, m)
                self.terms[mark].text = text
                self.terms[mark].color = "#fff1cf" if here else "#4f8f8d"
        if self.load and self.load.does == "hangs":
            # what it would be if he let go now
            on = self.from_ship(*self.under)[0]
            mark = clamp(round(on / STEP), -5, 5)
            if mark and abs(on) <= RAIL and not self.stands(mark):
                self.terms[mark].text = "%dX" % abs(mark) if self.load.name else "%dx%d" % (self.load.n, abs(mark))
                self.terms[mark].color = "#7fd6c6"
        left, right = self.side(-1), self.side(1)
        self.terms[0].text = "<" if left < right else ">" if left > right else "="
        self.terms[0].color = "#ffd86b" if left == right and left else "#fff1cf"
        for side in (-1, 1):
            hidden = [c for c in self.crates if c.name and c.mark * side > 0]
            self.sums[side].text = "?" if hidden else str(self.side(side))

    def storm_equation(self):
        """He counts himself now, so his number goes along over his head. Where the wave stands nobody can read the ship."""
        mark = clamp(round(self.walks / STEP), -5, 5) if self.part == "storm" else 0
        for m, word in self.terms.items():
            word.text = str(abs(m)) if m and m * (self.wave or 0) <= 0 else ""
            word.color = "#fff1cf" if m == mark else "#4f8f8d"
        for word in self.sums.values():
            word.text = ""
            if m and m == self.shows_mark:
                word.color = "#ffd86b"
        fits = self.wave and mark == self.there
        self.mine.text = "8 x %d = %d" % (abs(mark), 8 * abs(mark)) if mark else ""
        self.mine.color = "#8ff0e0" if fits else "#ffd98a"

    # ---- the crane

    def mark_at(self, x, way=0):
        """The mark that's closest to there, or the next one that way. The mast hasn't got one."""
        mark = clamp(round((x - self.on_ship(0)[0]) / STEP), -5, 5) + way
        return clamp(mark or way or (1 if x > MIDDLE else -1), -5, 5)

    def drives(self, dt):
        """One tap is one mark. When he holds the key it runs on from mark to mark, and it always stops over one."""
        across = self.arrows[0]
        if across:
            self.again -= dt
            if across != self.goes or self.again <= 0:
                self.again = 0.22 if across != self.goes else 0.12
                self.rests = clamp(self.rests + across, -5, 5) or across
            self.by_mouse = False
        elif self.mouse_moved:
            self.by_mouse = True
        self.goes = across
        if self.by_mouse and self.mouse:
            wants = clamp((self.mouse[0] - self.crane) * 6, -270, 270)
            self.rests = self.mark_at(self.crane)
        else:
            wants = clamp((self.on_ship(self.rests * STEP)[0] - self.crane) * 8, -330, 330)
        fast = 900 if self.by_mouse else 1600
        push = clamp(wants - self.speed, -fast * dt, fast * dt)
        self.speed += push
        # it goes a bit farther than the last mark, so he gets to every arrow, also when she leans
        at = clamp(self.crane + self.speed * dt, MIDDLE - 216, MIDDLE + 216)
        if at != self.crane + self.speed * dt:
            push -= self.speed
            self.speed = 0
        self.crane = at
        # what hangs on it comes along a little late and swings
        self.swings += -push * (0.55 if self.by_mouse else 0.36) - (14 * self.swing + 2.4 * self.swings) * dt
        self.swing += self.swings * dt

    def dangles(self, dt):
        """The rope, the hook, Thor and the crate under his feet are one line from the crane down."""
        tall = self.load.tall if self.load else 0
        # over a high deck the crane pulls him up a little, so nothing scrapes, but never out of the picture
        mark = clamp(round((self.crane + self.swing - MIDDLE) / STEP), -5, 5)
        room = self.on_ship(mark * STEP, self.stands(mark))[1] - 8 - (PAWS + LEGS + tall)
        self.lifted += clamp(clamp(-room, 0, 36) - self.lifted, -160 * dt, 160 * dt)
        angle = math.atan2(self.swing, PAWS + LEGS + tall - TOP)
        s, c, down = math.sin(angle), math.cos(angle), PAWS - self.lifted - TOP

        def at(far):
            return self.crane + (down + far) * s, TOP + (down + far) * c
        x, y = at(0)
        self.rope.points = [(self.crane, -14), (x, y - 26)]
        puts(self.hook, x, y + 8, 249, -math.degrees(angle))
        puts(self.thor, x, y, 250, -math.degrees(angle))
        self.feet = at(LEGS)
        self.under = at(LEGS + tall)
        if self.load and self.load.does == "hangs":
            puts(self.load.look, self.under[0], self.under[1], 251, -math.degrees(angle))

    def hangs(self, crate):
        self.load, crate.does = crate, "hangs"
        self.hung = self.time

    def keys(self):
        """The key he needs next hangs beside him. Once a few loads are level it only comes back when he's stuck."""
        mouse = "mouse" if self.by_mouse else None
        if self.part == "storm":
            far = self.shows_mark * STEP - self.walks if self.shows_mark else 0
            way = 1 if far > 0 else -1
            near = abs(far) < 2.6 * STEP
            if abs(far) < STEP / 2 or near and self.speed * way > 150:
                return self.tip.show()
            self.tip.show(mouse or SIDES[way], "Run")
            # beside him and as low as the crates, so his face and the sum over him stay free. close to the arrow there's
            # no room in front of him, and then it hangs behind him
            if near and self.walks * way > 0:
                way = -way
            self.tip.x = clamp(self.runner.x + way * (64 if mouse else 58), 44, 596)
            self.tip.y = self.on_ship(self.walks + way * 58, 3)[1]
            return
        crate, mark = self.load, self.shows_mark
        first = not mark and not self.crates           # an empty ship, and every mark is right
        if self.part != "load" or not crate or crate.does != "hangs" or not (mark or first):
            return self.tip.show()
        if self.levels > 2 and not self.slips and self.time < self.hung + 3:
            return self.tip.show()
        far = self.on_ship(mark * STEP)[0] - self.under[0] if mark else 0
        side = 1 if far > 0 else -1
        if abs(far) < STEP / 2:
            self.tip.show("click" if mouse else "space", "Let go")
            side = 1 if self.crane < MIDDLE else -1
        else:
            self.tip.show(mouse or SIDES[side], "Move")
        # beside him and over the crate, so the arrow and the number stay free
        self.tip.x, self.tip.y = clamp(self.crane + side * 74, 60, 580), 112

    def comes(self, crate, wait=0.12):
        """The whale brings the next one: it comes up under him and spits it onto his feet."""
        yield wait
        x, y = clamp(self.crane + self.speed * 0.3, 90, 550), 262
        if self.part == "load":
            self.whale_at(x, 0.5)
            yield 0.16
        if self.part != "load":
            # the storm is there, so this one stays in the sea
            return crate.look.remove()
        self.sound("blow")
        self.burst("drops", (x, 240), 12)
        before, self.load, crate.does = self.load, crate, "comes"
        if before:
            # there's only room for one, so the other one gets knocked off
            self.sinks(before, 150 if self.crane < x else -150, -300)
            self.sound("crate")
        self.task = self.asks(crate), None
        t = 0
        while t < 1 and self.part == "load":
            t = min(1, t + self.dt / 0.36)
            goal = self.under
            puts(crate.look, x + (goal[0] - x) * t, y + (goal[1] - y) * t - 70 * t * (1 - t), 330, 360 * t * t)
            yield
        if self.part != "load":
            return
        self.hangs(crate)
        self.sound("rope")
        self.swings += random.choice((-30, 30))

    def whale_at(self, x, seconds):
        """It comes up there, with the hole on its back right under x, and dives again by itself."""
        self.whale.flip = x > MIDDLE
        self.whale.x = x + (-14 if self.whale.flip else 14)
        self.stays = self.time + seconds

    def swims(self, dt):
        self.out = clamp(self.out + (6.5 if self.time < self.stays else -2.6) * dt, 0, 1)
        up = self.out * self.out * (3 - 2 * self.out)
        # behind the water, so what's under it looks like it's under it
        puts(self.whale, self.whale.x, 344 - 66 * up + 2 * math.sin(self.sways * 6), 340, (14 - 22 * up) * (1 if self.whale.flip else -1))

    def asks(self, crate):
        """What the line on top says as long as this one hangs there."""
        if crate.name:
            return "Drop the X on the %s mark" % ORDER[abs(self.belongs(crate))]
        if crate.arrow == "other":
            return "Now the same on the other side"
        if crate.arrow:
            return "Drop the crate on the third mark"
        more = self.more
        if not more:
            return "Drop this one anywhere"
        if self.boxed:
            return "How much is X? Load the %s side" % SIDES[-1 if more > 0 else 1]
        return "Put %d more on the %s side" % (abs(more), SIDES[-1 if more > 0 else 1])

    def lets_go(self):
        crate = self.load
        if not crate or crate.does != "hangs" or self.part != "load" or self.over:
            return
        self.load = None
        crate.does, crate.vx, crate.vy = "falls", self.speed + self.swings, 40
        self.loose.append(crate)
        self.sound("whoosh")

    def falls(self, crate, dt):
        """It flies on the way it was swinging, until it hits the ship or the sea."""
        look = crate.look
        crate.vy += 1500 * dt
        x, y = look.x + crate.vx * dt, look.y - look.z + crate.vy * dt
        on, up = self.from_ship(x, y)
        mark = round(on / STEP)
        if getattr(crate, "keeps", 0):
            mark, on = crate.keeps, crate.keeps * STEP
            x = self.on_ship(on, max(0, up))[0]
        if not mark and crate.does == "falls" and up <= 44:
            self.bounces(crate, 1 if on > 0 else -1)
        elif abs(on) <= RAIL and crate.does == "falls" and up <= self.stands(clamp(mark, -5, 5)):
            self.loose.remove(crate)
            self.lands(crate, clamp(mark, -5, 5), on, max(up, self.stands(clamp(mark, -5, 5))))
            return
        # what goes into the sea falls past the ship on our side of it
        puts(look, x, y, 251 if crate.does == "falls" and y < HEEL else 330, look.angle + crate.turns * dt)
        if y > 318:
            self.loose.remove(crate)
            self.sound("splash_big")
            self.burst("drops", (x, 288), 14)
            self.lost(crate)

    def bounces(self, crate, way):
        """The mast is in the way, so it jumps over the railing."""
        self.sinks(crate, way * 190, -420)
        self.sound("crate")
        self.shake(3, 0.15)
        self.gone_in = crate
        self.costs()
        self.float("That's the mast", (crate.look.x, crate.look.y - crate.look.z - 40), "bad")

    def sinks(self, crate, vx, vy, does="sinks"):
        """It tumbles past the ship into the sea, and nothing it hits on the way counts anymore."""
        crate.does, crate.vx, crate.vy, crate.turns = does, vx, vy, vx * 2.4
        if crate not in self.loose:
            self.loose.append(crate)

    def lands(self, crate, mark, x, up):
        before = abs(self.more)
        crate.mark, crate.x, crate.up, crate.does = mark, x, up, "stands"
        self.crates.append(crate)
        worse = self.part == "load" and not crate.name and before and abs(self.more) > before
        if worse:
            self.costs()
        self.turns += (1 if mark > 0 else -1) * min(crate.counts, 30) * 0.3
        where = self.on_ship(x, up)
        self.sound("crate")
        self.after(0.1, self.sound, "hull")
        self.burst("dust", where, 8)
        self.shake(2 + crate.n * 0.3, 0.15)
        if self.part == "load":
            # what X counts is what he has to find out
            text = crate.term() + (" = ?" if crate.name else " = %d" % crate.counts)
            if worse:
                self.float("Wrong side", (where[0], where[1] - crate.tall), "bad")
            else:
                self.run(self.counts_out(crate, text))
            self.slips = self.slips if worse else 0
        for who in self.team:
            who.hop(10)
        self.landed = crate

    def counts_out(self, crate, text):
        """What the crate counts stays over it long enough to read, and it goes along when the ship leans."""
        word, t = Words(text, 0, -60, 2, "#ffe28a", layer="air", plate=True), 0
        while t < 1.5 and crate.does == "stands" and self.part == "load":
            t += self.dt
            # not so far out that it covers whoever stands at the end
            word.x, word.y = self.on_ship(clamp(crate.x, -148, 148), crate.up + crate.tall + 4)
            yield
        word.remove()

    def lost(self, crate):
        crate.look.remove()
        if self.part != "load" or crate.does == "sinks":
            return
        if crate.does == "falls":
            self.gone_in = crate                       # the whale brings it back
        self.costs()
        self.float("Overboard!", (clamp(crate.look.x, 70, 570), 250), "bad")

    def costs(self):
        """A crate in the sea or on the wrong side. The streak is over then, so dropping them anywhere gets him nothing."""
        self.streak = 0
        self.slips += 1
        self.score = max(0, self.score - 10)

    def slides(self):
        """She leans too far, so everything goes one mark down the deck."""
        way = 1 if self.lean > 0 else -1
        for crate in list(self.crates):
            crate.mark += way
            if not crate.mark:
                crate.mark = way
            if abs(crate.mark) > 5:
                self.overboard(crate, way)
        self.sound("slide")

    def overboard(self, crate, way):
        self.crates.remove(crate)
        self.sinks(crate, way * 100, -120, "slides" if crate.name else "sinks")
        if crate.name:
            self.sunk = crate.again()
            self.task = "The whale brings your X back", None

    # ---- his hands

    def press(self, key):
        if key == "space":
            self.lets_go()

    def click(self, x, y, thing):
        self.lets_go()

    def update(self, dt):
        # the lamps say how many loads are level, so nothing has to stand in front of his face
        self.job(*self.task)
        self.leans(dt)
        if self.part == "load":
            self.drives(dt)
        self.settle(dt)
        self.dangles(dt)
        if self.runner:
            self.runs(dt)
        self.keys()
        for crate in list(self.loose):
            self.falls(crate, dt)
        self.too_far = self.too_far + dt if abs(self.lean) > SLIDES else 0.25
        if self.too_far > 0.5:
            self.too_far = 0
            self.slides()

    # ---- what hangs on the hook next

    def fits(self):
        """Something that makes both sides the same when he finds the right mark, if there is such a thing."""
        far = abs(self.more)
        side = -1 if self.more > 0 else 1
        # never on the first mark, because then he could stay in the middle and just press
        good = [n for n in range(1, 10) if far % n == 0 and 2 <= far // n <= 5]
        free = [n for n in good if not self.stands(far // n * side)]
        if far and (len(self.crates) > 1 or self.boxed or self.levels < 2 or chance(0.4)):
            if good:
                return random.choice(free or good)
            if far == 1:
                return 1
            if far < 10:
                return far                             # only the first mark is left
            # nothing fits yet, so it's the one after which something fits, no matter where he puts it
            return max(range(2, 10), key=lambda n: sum(1 for m in range(1, 6) if self.easy(abs(far - n * m))))
        return random.randint(3, 7)

    def easy(self, far):
        """Whether one single crate can make up for that much."""
        return far > 1 and any(far % m == 0 and far // m < 10 for m in range(2, 6))

    @property
    def boxed(self):
        """The box nobody knows the number of, when there's one on the ship."""
        return next((c for c in self.crates if c.name), None)

    def answer(self, n):
        """The mark where it fits, or None."""
        far = abs(self.more)
        if not far or far % n or far // n > 5:
            return None
        return far // n * (-1 if self.more > 0 else 1)

    def helps(self, n):
        """The mark for the arrow: where it fits, or where it gets closest."""
        far, side = abs(self.more), -1 if self.more > 0 else 1
        return self.answer(n) or (side * min(range(1, 6), key=lambda m: abs(far - n * m)) if far else None)

    def belongs(self, crate):
        """Where the arrow hangs for it. An X goes to its own mark, on the side that counts less."""
        if crate.name:
            mark = next(box[3] for box in BOXES if box[0] == crate.name)
            return mark * (-1 if self.more > 0 else 1 if self.more < 0 else random.choice((-1, 1)))
        if crate.arrow == "other":
            return -self.crates[-1].mark if self.crates else 3
        return crate.arrow

    def one_load(self, *first, most=18):
        """Crate after crate, until both sides count the same. After the first ones it's always one that helps."""
        first, tries, till, self.sunk = list(first), 0, self.time + most, None
        while self.part == "load":
            if not self.load or self.sunk:
                # without the X there's nothing to find out, so when it slid into the sea it's the next one
                crate = self.sunk or (first.pop(0) if first else Crate(self.fits()))
                wait, self.sunk = 0.5 if self.sunk else 0.12, None
                yield from self.comes(crate, wait)
                if self.part != "load":
                    return
            self.landed, self.gone_in = None, None
            # the first loads are for learning, and after that he gets a moment to find it out himself
            looks = max(0.3, (1 if self.levels < 2 else 4) - tries - self.lost_rounds - self.slips)
            self.shows_mark = self.belongs(self.load)
            while not self.landed and not self.gone_in and not self.sunk and self.part == "load":
                if self.time > self.hung + looks and self.load and self.shows_mark is None:
                    # he has looked at it long enough, or it didn't work a few times, so the arrow helps him
                    self.shows_mark = None if self.load.name or self.load.does != "hangs" else self.helps(self.load.n)
                yield
            self.shows_mark, tries = None, tries + 1
            if self.gone_in:
                first.insert(0, self.gone_in.again())
                if self.gone_in.name:
                    self.task = "The whale brings your X back", None
            yield 0.1
            if self.sunk:
                continue
            if len(self.crates) > 1 and not self.more:
                if (yield from self.both_same(tries)):
                    return
            elif self.landed and self.time > till and self.part == "load":
                return (yield from self.gives_up())

    def both_same(self, tries):
        """The bell. When something slides away in the last moment it isn't level, and the load goes on."""
        yield self.until(lambda: abs(self.lean) < 4, 0.6)
        if self.more or self.part != "load":
            return False
        self.levels += 1
        for lamp in self.lamps[:self.levels]:
            if lamp.tint:
                lamp.tint, lamp.shines = None, 60
                lamp.pop()
        box, crates, self.crates = self.boxed, self.crates, []
        self.sound("bell")
        text = " = ".join(self.adds_up([c for c in crates if c.mark * side > 0]) for side in (-1, 1))
        # the fewer he drops, the better, also when they went overboard. so dropping them anywhere until it fits gets him nothing
        # the line on top says what happened, so beside him there are only the points
        self.good((clamp(self.thor.x + (56 if self.thor.x > MIDDLE else -56), 50, 590), 96), max(5, 70 - 10 * tries) + (10 if box else 0))
        if box:
            self.news("X is %d. %s!" % (box.n, BOXES[len(self.opened)][1]), text, 3)
            self.opens(box)
            self.task = "Here comes the next crate", None
        else:
            self.news("That's level!", text, 1.6)
        for n, crate in enumerate(c for c in crates if c is not box):
            self.run(self.down_the_hatch(crate, n * 0.12))
        for who in self.team:
            who.hop(18)
        yield 0.3
        return True

    def adds_up(self, crates):
        """One side of the equation. When it gets too long, it only says how much the numbers are together."""
        words = [c.term() for c in crates]
        if len(words) > 3:
            words = [c.term() for c in crates if c.name] + [str(sum(c.counts for c in crates if not c.name))]
        return " + ".join(words)

    def gives_up(self):
        """This load takes too long, so he gets another one. The box opens by itself, because everybody should see who's in there."""
        box, crates, self.crates = self.boxed, self.crates, []
        if box:
            self.news("X was %d. %s!" % (box.n, BOXES[len(self.opened)][1]), None, 3)
            self.opens(box)
            self.task = "Here comes the next crate", None
        else:
            self.team[1 if self.crane < MIDDLE else 0].say("Let's try other crates!", 1.8)
        for n, crate in enumerate(c for c in crates if c is not box):
            self.run(self.down_the_hatch(crate, n * 0.08))
        yield 0.5

    def down_the_hatch(self, crate, wait):
        """It goes into the ship, right where it stands."""
        yield wait
        t = 0
        while t < 1:
            t = min(1, t + self.dt / 0.25)
            x, y = self.on_ship(crate.x, crate.up - (crate.tall + crate.up + 6) * t * t)
            puts(crate.look, x, y, 199, self.lean)
            yield
        self.sound("drop")
        crate.look.remove()

    def opens(self, box):
        """X wakes up and climbs onto the others at the mast, because there nothing counts."""
        x, y = box.look.x, box.look.y - box.look.z
        on, high = self.from_ship(x, y)
        self.burst("sparks", (x, y - 20), 14)
        self.sound("crate")
        box.look.remove()
        up = sum(TOWER[a.picture] for a in self.opened)
        animal = Actor(box.name, x, y, joint="bottom", shadow=False, up=up, x_on=on, up_on=high, way=0)
        self.opened.append(animal)

    def tower(self, dt):
        """The bear holds the goat, and the goat holds the octopus."""
        for n, animal in enumerate(self.opened):
            animal.way = min(1, animal.way + dt / 0.7)
            t = animal.way
            x, y = self.on_ship(animal.x_on * (1 - t), animal.up_on * (1 - t) + animal.up * t + 150 * t * (1 - t))
            bob = abs(math.sin(self.sways * 5 + n)) * 3 if t == 1 else 0
            puts(animal, x, y - bob, 197 - n * 0.2, self.lean + 4 * math.sin(self.sways * 2.5 + n))

    # ---- the storm, and now he counts himself

    def storm(self):
        self.part, self.clock = "storm", 37 + 3 * self.lost_rounds
        self.shows_mark, self.slips = None, 0
        # the thunder wakes whoever still sleeps in a box, and what hangs or flies falls past the ship and doesn't count
        box = next((c for c in self.crates + self.loose + [self.load] if c and c.name), None)
        for crate in self.loose + [self.load]:
            if crate and crate is not box:
                self.sinks(crate, random.choice((-120, 120)), -160)
        for crate in self.crates:
            if crate is not box:
                self.run(self.down_the_hatch(crate, 0))
        self.load, self.crates, self.loose = None, [], [c for c in self.loose if c is not box]
        if box:
            self.opens(box)
        self.rolls = 1.6
        self.fade("y3_harbor", 0, 1.6)
        self.stormy.glide(MIDDLE, 346, 0.1)
        self.news("A storm is coming!", "You count 8 now. Run away from every wave.", 2.6)
        self.sound("thunder")
        x, y = self.on_ship(self.crane + self.swing - MIDDLE)
        self.walks = clamp(self.crane + self.swing - MIDDLE, -180, 180)
        self.runner = Actor("thor", self.thor.x, y, shadow=False)
        self.runner.high = y - (self.thor.y - self.thor.z) - LEGS
        self.mine = Words("", self.thor.x, -60, 2, "#ffd98a")
        self.thor.alpha = self.hook.alpha = self.rope.alpha = 0
        numbers = shuffled((3, 4, 5, 6))
        for n, mark in enumerate((1, -1, 2, -2, 3, -3, 4, -4)):
            crate = Crate(numbers[abs(mark) - 1])
            crate.does, crate.vx, crate.vy, crate.keeps = "falls", 0, 200, mark
            puts(crate.look, *self.on_ship(mark * STEP, 230 + n * 40), 251)
            self.loose.append(crate)
        yield 0.8
        self.darkness = 0.45
        self.run(self.flashes())
        yield 1.1
        self.on_board = len(self.crates)
        waves = 8
        for n in range(waves):
            last = n == waves - 1
            counts = 40 if last else random.choice((16, 24) if n < 2 else (24, 32) if n < 5 else (16, 24, 32, 40))
            if n % 3 == 1 or last:
                self.run(self.flashes())
            side = -self.side_was if chance(0.65) else self.side_was
            self.side_was = side
            yield from self.breaks(side, counts, n, last)
        yield from self.calm()

    side_was, waved, there, rests = 1, False, 0, 0

    def breaks(self, side, counts, n, last):
        """A wave comes up on one side, breaks, and its water lies on that half of the deck for a while."""
        # the first one takes its time, so he can read what to do
        warn = (2.2 if last else 2 - 0.13 * n if self.waved else 3.2) + 0.4 * self.lost_rounds
        # the arrow is there right away for the first two, and as long as he gets them wrong. later he has to work it out
        self.there, close = -side * counts // 8, 0
        helped = 0 if n < 2 or self.slips or self.lost_rounds > 1 else 0.6 * warn
        self.wave, self.counts, self.hit, self.lies, there = side, counts, 0, 0, False
        wave = self.waves[side]
        wave.counts, wave.up, wave.over = counts, 0, 0
        self.number = Words(str(counts), 0, -60, 3, "#eafff8")
        self.sound("wave")
        near = self.team[::side][1]
        if last:
            near.say("That's a huge one!", 1.3)
        self.waved, t = True, 0
        while t < warn:
            t += self.dt
            if t >= helped and not self.shows_mark:
                self.shows_mark = self.there
            self.task = self.where_to(), self.kept()
            wave.up = min(1, t / (warn - 0.2))
            wave.over = max(0, (t - warn + 0.26) / 0.26) ** 2
            yield
        if last:
            self.slow(1.2, None, 0.45)
        self.sound("splash_big")
        self.shake(3 + counts / 8, 0.35)
        self.burst("drops", self.on_ship(side * 170, 20), 22)
        self.run(wave.sprays(self))
        self.run(wave.goes_down(self))
        self.turns += side * counts * 0.3
        near.hop(12)
        stays, gone = 2.2 if last else 1.4, 0
        while gone < stays:
            gone += self.dt
            self.water[side] = counts * min(1, gone / 0.25, (stays - gone) / 0.3)
            self.lies = min(1, gone / 0.65)
            if chance(9 * self.dt):
                self.burst("drops", self.on_ship(side * random.uniform(50, 205), 8), 5)
            # he has to stay there, running through it isn't enough
            at = round(self.walks / STEP)
            self.task = self.where_to(), self.kept()
            self.hit = self.hit + self.dt if at == self.there else 0
            close += self.dt if at * -side > 0 and abs(at - self.there) == 1 else 0
            if self.hit >= 0.35 and not there:
                there = True
                self.good((self.mine.x, self.mine.y - 44), 20, "Level!")
            yield
        self.slips = 0 if there else self.slips + 1
        if not there:
            at, self.streak = round(self.walks / STEP), 0
            if close >= 0.35:
                self.score += 10
            self.float("Close!" if close >= 0.35 else "Wrong side" if at * side > 0 else "Too far out" if abs(at) > abs(self.there) else "Farther out",
                       (self.mine.x, self.mine.y - 24), "plain" if close >= 0.35 else "bad")
        self.shows_mark = None
        self.water[side] = 0
        self.number.remove()
        self.wave = self.number = None
        yield 0.35

    def where_to(self):
        """The line on top names the place and never the way, because the mark can be to his left or to his right."""
        side = SIDES[1 if self.there > 0 else -1]
        if not self.shows_mark:
            return "On the %s side, 8 times what is %d?" % (side, self.counts)
        # only when he stands there, because somebody who runs across it couldn't read a line that changes twice
        self.rests = self.rests + self.dt if round(self.walks / STEP) == self.there else 0
        if self.rests >= 0.25:
            return "Stay on the %d" % abs(self.there)
        return "Run to the %d on the %s side" % (abs(self.there), side)

    def flashes(self):
        """Lightning, and the thunder comes a bit later."""
        self.darkness = 0
        yield 0.09
        self.darkness = 0.45
        yield 0.07
        self.darkness = 0.1
        yield 0.05
        self.darkness = 0.45
        yield 0.3
        self.sound("thunder")

    def kept(self):
        return "%d of 8 crates on board" % len(self.crates)

    def runs(self, dt):
        """He runs along the deck, uphill a bit slower and downhill a bit faster."""
        across = self.arrows[0]
        if across:
            self.by_mouse = False
        elif self.mouse_moved:
            self.by_mouse = True
        wants = across * 330
        if self.by_mouse and self.mouse:
            wants = clamp((self.mouse[0] - MIDDLE - self.walks) * 9, -330, 330)
        self.speed += clamp(wants - self.speed, -2600 * dt, 2600 * dt)
        self.walks = clamp(self.walks + (self.speed + self.lean * 3) * dt, -RAIL + 6, RAIL - 6)
        self.runner.high = max(0, self.runner.high - 420 * dt)
        x, y = self.on_ship(self.walks, self.runner.high)
        puts(self.runner, x, y, 252, self.lean * 0.5)
        # X and his friends stand at the mast, so it stays beside them
        side = 1 if self.walks > 0 else -1
        self.mine.x = clamp(MIDDLE + side * max(104, side * (x - MIDDLE)), 60, 580)
        self.mine.y = max(84, y - 75)
        if across:
            self.runner.face = "east" if across > 0 else "west"

    def calm(self):
        """The clouds open, and everybody who's still there is happy."""
        self.clock = None
        self.part = "calm"
        self.task = "The ship made it", self.kept()
        self.rolls = 1
        self.fade("y3_harbor", 1, 1.4)
        self.darkness = 0
        yield 1.2
        self.score += 10 * len(self.crates)
        self.cheer(self.team, 2)
        self.runner.hop(20)
        # and one more time the whale says hello
        x = 190 if self.walks > 0 else 450
        self.whale_at(x, 1.6)
        self.after(0.25, self.sound, "blow")
        self.after(0.25, self.burst, "drops", (x, 240), 14)
        yield 1.4
        names = [BOXES[n][1].split()[-1] for n in range(len(self.opened))]
        self.finish("The ship is safe!" if self.crates else "The storm took every crate", "%d of 8 crates are still on board." % len(self.crates),
                    "X was %s." % " and ".join(("an " if n == "octopus" else "a ") + n for n in names) if names else "%s level." % counted(self.levels, "load was", "loads were"))

    # ---- the whole story

    def play(self):
        self.job(*self.task)
        self.after(30, self.clock_on)
        yield from self.one_load(Crate(4, arrow="other"), most=26)
        self.clock_on()
        self.task = "Here comes the next crate", None
        while self.clock > 40 and self.part == "load":
            yield from self.one_load()
        self.rolls = 1.8
        while self.part == "load":
            yield from self.one_load(*[Crate(n, who) for who, _, n, _ in BOXES[len(self.opened):][:1]], most=22)

    def clock_on(self):
        """It starts after the first load, or when that one takes forever."""
        if self.clock is None and self.part == "load":
            self.clock = 60

    def time_up(self):
        """Then the storm comes, and that one ends by itself."""
        # what he let go in time still lands, and when it makes her level the bell still rings
        lands = any(crate.does == "falls" for crate in self.loose)
        if self.part == "load" and not lands and not (self.landed and len(self.crates) > 1 and not self.more):
            self.part = "over"
            self.run(self.storm())

    def demo(self):
        """Drops the first two where the arrow is."""
        while self.time < 9:
            yield 0.1
            if self.load and self.load.does == "hangs" and self.shows_mark:
                far = self.aims.x - self.crane
                if abs(far) > 6:
                    yield self.hold("right" if far > 0 else "left", max(0.05, abs(far) / 270))
                    yield 0.9
                else:
                    yield 0.4
                    yield self.tap("space")
                    yield 0.6
