"""Cheer, the second year. Four of them throw him, four more catch him higher up, and that goes on until there's no more hill.

It goes in counts, like every stunt: five they go down, six they throw him, seven he's at the top, eight somebody has him."""
import math
import random

from minigame import Actor, Game, Key, KeyPlate, Words, clamp, pictures, shuffled

POSES = ("down", "up", "ready")
LOOKS = 12
pictures("hill_docks.png", 190, 430, "dock_rock dock_fir dock_tank", whole=True)
pictures("hill_walls.png", 200, 372, "wall_low wall_high", whole=True)
pictures("hill_team.png", 64, 100, " ".join("%s_%d" % (pose, who) for who in range(LOOKS) for pose in POSES), whole=True)
pictures("hill_minis.png", 60, 52, " ".join("mini_%s_%d" % (pose, who) for pose in ("down", "up") for who in range(4)), whole=True)
pictures("hill_signs.png", 40, 59, "sign_B sign_L sign_H sign_S", whole=True)
pictures("hill_lake.png", 160, 28, "lake_0 lake_1 lake_2", whole=True)
pictures("hill_glow.png", 160, 160, "hill_glow", whole=True)
pictures("hill_water.png", 110, 224, "fall_0 fall_1 fall_2 fall_3", whole=True)

FALLS = 1383                      # how fast he gets faster on his way down
LOW, FULL, QUICK = 530, 795, 571  # thrown out of the wrists, out of the knees, and on every second beat
STEP = 150                        # from one dock to the next
BENT, HOLDS, REACH = 14, 36, 84   # how high their hands are over the dock
FLOOR = 276                       # where the dock he's on is on the screen
LEG = 150                         # how far down they hand him every time
TOP = 98                          # that's when the last dock comes
CLOSE = 0.3                       # so much too early or too late still counts once, and right at the top counts twice
WAITS = {"night": 1.1, "gorge": 1.1, "signs": 1.1, "crack": 0.9, "last": 0.3}   # how long he hangs at the top when he hasn't pressed yet, everywhere else it's WAIT
WAIT = 0.9

# when it begins, its name, how far to the side the next dock is, and how far they walk around on it
PARTS = [(0, "night", 0, 0), (13, "gorge", 100, 0), (30, "signs", 160, 12), (45, "crack", 130, 0), (57, "clouds", 140, 0),
         (73, "wind", 180, 14), (86, "gold", 200, 20), (TOP, "last", 60, 0)]
NAMES = [p[1] for p in PARTS]
# the light: what color the team gets, what color everything gets they stand on, and the walls
LIGHT = {"night": ("#b4bcf0", "#7c86c8", "#4c588e"), "gorge": ("#f2e6f4", "#b8a8cc", "#a89ac0"), "signs": ("#fbeaf0", "#c4b2cc", "#b8a6c4"), "crack": ("#e4dcf4", "#a294c0", "#6a5e92"),
         "clouds": ("#c8cce4", "#9298b8", "#8a90b4"), "wind": ("#ffe4d0", "#d0a8a4", None), "gold": ("#ffe8c8", "#e4b496", None), "last": ("#fff0d4", "#eabc96", None),
         "home": ("#ffe8c4", "#dcae90", "#e0aa88")}


def put(thing, x, y):
    """Its y says who is in front, so z is what moves it up and down."""
    if thing.x != x:
        thing.x = x
    if thing.z != thing.y - y:
        thing.z = thing.y - y


class Mate:
    """Somebody on the team, in one place on a dock."""

    def __init__(self, look, dx, dy, order, tint, picture="%s_%d"):
        self.look, self.dx, self.dy, self.names = look, dx, dy, picture
        self.pose, self.hops, self.beat = "ready", 0, random.uniform(0, 6)
        name = picture % ("ready" if picture == "%s_%d" else "down", look) if "%" in picture else picture
        self.actor = Actor(name, 0, order, shadow=False, tint=tint, flip=dx > 0)

    def does(self, pose):
        if pose != self.pose:
            self.pose = pose
            if "%" in self.names:
                self.actor.picture = self.names % (pose, self.look)


class Dock:
    """Four of them on a small wooden dock with a lantern, and what it stands on."""

    def __init__(self, game, n, x, h, part, kind, looks, order=None):
        self.n, self.x, self.h, self.part, self.kind = n, x, h, part, kind
        self.off = self.speed = self.flare = 0
        self.far = False
        self.hands = HOLDS
        self.walks, self.phase = PARTS[NAMES.index(part)][3] if part in NAMES else 0, random.uniform(0, 6)
        self.order = order = 1000 - 10 * n if order is None else order
        skin, wood, _ = LIGHT[part]
        self.tower = Actor("hill_ledge" if kind == "ledge" else "dock_" + kind, x, order, shadow=False, tint=wood, alpha=1 if h - game.view < 430 else 0)
        self.under = 27 if kind == "ledge" else 373
        self.foot, self.wood = None, wood
        self.goats, self.boxes = looks == "goats", []
        if self.goats:
            self.team = [Mate(0, -44, -5, order + 1, skin, "goat_sit"), Mate(0, 46, -5, order + 1, skin, "goat_sit"), Mate(0, 0, 0, order + 3, skin, "goat_chew")]
        else:
            # two in front, and two behind them on one of the boxes they stand on at our football games
            four = [(-14, 30, 1.2), (14, 30, 1.2), (-36, 0, 3), (36, 0, 3)]
            twelve = [(-46, 60, 0.8), (-15, 60, 0.8), (15, 60, 0.8), (46, 60, 0.8), (-62, 30, 1.2), (-31, 30, 1.2), (31, 30, 1.2), (62, 30, 1.2), (-66, 0, 3), (-36, 0, 3), (36, 0, 3), (66, 0, 3)]
            self.team = [Mate(look, dx, -up, order + front, skin) for look, (dx, up, front) in zip(looks, twelve if len(looks) > 4 else four)]
            if looks:
                spots = [(-31, 0, 1.3), (31, 0, 1.3), (-31, 30, 1), (31, 30, 1)] if len(looks) > 4 else [(0, 0, 1.3)]
                self.boxes = [Actor("paw_box", x, order + front, shadow=False, tint=skin, dx=dx, up=up) for dx, up, front in spots]
        self.light = Actor("hill_glow", x, 1600, shadow=False, tint="#ffb45c", alpha=0.4)
        self.lamps = []
        if part == "clouds" and not self.goats:
            self.lamps = [(Actor("hill_glow", x, 1600, shadow=False, tint="#ffc46a", alpha=0.5), Actor("hill_lamp", x, 1601, shadow=False), dx) for dx in (-62, 62)]
        self.flag = Actor("flag-teal", x, order + 0.5, shadow=False, tint=wood) if part in ("wind", "gold", "last") else None

    def spot(self):
        """Where the middle of the four is right now."""
        return self.x + self.off

    def all(self, pose):
        for mate in self.team:
            mate.does(pose)

    def hop(self, much=1.0):
        for mate in self.team:
            mate.hops = max(mate.hops, much * random.uniform(0.7, 1))
        self.flare = 1

    def show(self, view, t, dt, shaking=0):
        y = FLOOR - (self.h - view)
        put(self.tower, self.x, y + self.under)
        # you see a tower long before its dock, so it comes out of the haze and doesn't just pop up
        clear = 1 if self.h - view < 430 else 0
        if self.tower.alpha != clear:
            self.tower.alpha = clamp(self.tower.alpha + (dt if clear else -dt) * 6, 0, 1)
        # what it stands on goes on until it's out of the picture
        if self.kind != "ledge" and y + self.under < 346:
            if not self.foot:
                self.foot = Actor("hill_foot", self.x, self.order - 0.5, shadow=False, tint=self.wood)
            put(self.foot, self.x + 3, y + self.under + 370)
            if self.foot.alpha != self.tower.alpha:
                self.foot.alpha = self.tower.alpha
        self.flare = max(0, self.flare - dt * 1.4)
        # nobody sees the people up there or down there right now
        far, self.far = self.far, not -150 < y < 470
        if self.far and far:
            return
        lit = 0 if self.goats else 0.36 + 0.05 * math.sin(t * 9 + self.phase) + 0.03 * math.sin(t * 23 + self.phase) + 0.5 * self.flare
        put(self.light, self.x + 62, y - 36 + 80 * (1 + 0.5 * self.flare))
        self.light.alpha, self.light.scale = min(1, lit), 1 + 0.5 * self.flare
        for glow, lamp, dx in self.lamps:
            swing = 2 * math.sin(t * 2.2 + dx + self.phase)
            put(lamp, self.x + dx + swing, y - 10)
            put(glow, self.x + dx + swing, y - 36 + 80 * (1.1 + 0.4 * self.flare))
            glow.scale, glow.alpha = 1.1 + 0.4 * self.flare, min(1, lit + 0.35)
        if self.flag:
            put(self.flag, self.x - 68, y - 12)
        for box in self.boxes:
            put(box, self.x + (self.off if len(self.boxes) < 2 else 0) * 0.5 + box.dx, y - box.up + 1)
        for mate in self.team:
            up = 0
            if mate.hops > 0:
                mate.hops = max(0, mate.hops - dt * 2.2)
                up = 14 * abs(math.sin(mate.hops * 3.14 * 2))
            elif mate.pose != "down":
                up = 3 if math.sin(t * 4 + mate.beat) > 0.35 else 0 if math.sin(t * 4 + mate.beat) < -0.35 else 1
            put(mate.actor, self.x + self.off * (0.5 if mate.dy else 1) + mate.dx + (random.uniform(-1, 1) if shaking else 0), y + mate.dy - up)

    def seen(self, view, low=140, high=430):
        return -low < self.h - view < high

    def remove(self):
        for mate in self.team:
            mate.actor.remove()
        for glow, lamp, _ in self.lamps:
            glow.remove()
            lamp.remove()
        for one in [self.tower, self.foot, self.light, self.flag] + self.boxes:
            if one:
                one.remove()


class Thing:
    """Something that stands or floats next to the way up. It's only there while he can see it."""

    def __init__(self, picture, x, h, order, rate=1.0, sway=0, side=0, **looks):
        self.picture, self.x, self.h, self.order, self.rate, self.sway, self.side, self.looks = picture, x, h, order, rate, sway, side, looks
        self.phase, self.actor = random.uniform(0, 6), None

    def show(self, view, t, shut=0):
        """shut is how close the two sides of the crack are to each other."""
        y = 300 - (self.h - view * self.rate)
        if -46 < y < 760:
            if not self.actor:
                self.actor = Actor(self.picture, self.x, self.order, shadow=False, **self.looks)
            put(self.actor, self.x + self.sway * math.sin(t * 0.5 + self.phase) + self.side * (1 - shut) * 240, y)
        elif self.actor:
            self.actor.remove()
            self.actor = None
        return y


class Hill(Game):
    title = "Five, Six, Seven, Eight"
    how = "Hold Space, let go, and your team throws you up the hill. Press it again at the very top. That's called a hit."
    controls = [("space", "hold and let go, then press at the top"), ("arrows", "steer"),
                ("mouse", "he steers to it, hold the button like Space")]
    arrows_by = "mouse"
    scene = "hill_night"
    goals = (26, 68, 94)
    instruments = "sticks"
    sounds_like = "field"

    # ---- building the hill

    def start(self):
        self.t, self.view, self.begun, self.done = 0, 0, False, False
        self.hits = self.row = self.catches = self.throws = self.best_row = 0
        self.state, self.dip, self.idle, self.pull = "hands", None, 0, 0
        self.x, self.h, self.v, self.vx = 266, HOLDS, 0, 0
        self.worth, self.stood, self.plate_at = 0, 0, 1       # what this throw is worth, how long he's been at the top, and on which side of him the key hangs
        self.pace, self.hang, self.still, self.window = 1, 0, 0, 0.13
        self.tricked = self.clean = self.lost = self.byhand = self.ready_for_five = False
        self.asked = self.awake = self.ready_to_go = False
        self.steers, self.beside = 0, 0                    # how often he has steered to a dock, and on which side of him the next one is
        self.far_off = ""                                  # what they tell him when he didn't get to the next dock
        self.missed = 0                                    # how often in a row he hasn't got to the same dock
        self.homeward, self.poms_up, self.since, self.pressed = False, False, 0, False
        self.told, self.wind, self.shaking = 0, 0, 0
        self.looks, self.kinds, self.kind_was, self.many = [], [], None, 0
        self.skies = [Actor(name, 320, n, layer="floor", shadow=False, alpha=0 if n else 1) for n, name in enumerate(("hill_valley", "hill_gorge", "hill_dawn"))]
        self.sun = Actor("hill_sunrise", 320, 3, layer="floor", shadow=False, alpha=0)
        self.shine = Actor("hill_glow", 0, 3.5, layer="floor", shadow=False, alpha=0, tint="#fff0b0", scale=3)
        self.water = Actor("fall_0", 0, 1.5, layer="floor", shadow=False, alpha=0)
        self.lake = Actor("lake_0", 0, 0.5, layer="floor", shadow=False)
        # where one sky ends and the next one begins, in heights
        self.borders, self.zone_from = [1e9, 1e9], [0, 0, 0]
        self.spans, self.base, self.crack = (900, 3300, 2000), 0, (1e9, 1e9)
        self.things, self.wall_top, self.flyers, self.poms, self.path, self.kids = [], [-180, -90], [], [], [], []
        self.skip, self.leg, self.since_hands, self.slaps, self.pressed_at = None, 0, 0, 0, (0, -9)
        self.firs = [Actor("fir_front", x, 1900 + n, shadow=False, tint="#0c1020", home=x, low=low) for n, (x, low) in enumerate(((22, 350), (96, 392), (560, 372), (622, 348), (500, 420)))]
        self.docks = []
        self.on = self.new_dock(266, 0, "night")
        self.next = None
        self.build()
        self.ghosts = [Actor("fly_up", 0, 1990 + n, shadow=False, alpha=0) for n in range(2)]
        self.trail = []
        self.glow = Actor("hill_glow", 0, 1980, shadow=False, alpha=0, tint="#ffe9a8")
        self.thor = Actor("thor", self.x, 2000, face="south", shadow=False)
        self.gull = None
        self.word = Words("", 320, 100, size=3, color="#ffdf7e", alpha=0)
        self.word_for = 0
        self.arrow = Key("right", 0, 0, alpha=0, scale=2)
        self.tip = KeyPlate()
        self.look(0)
        self.tell()

    def tell(self):
        """The line on top always says what's right to do now."""
        part = self.on.part
        if self.state == "down":
            self.call("Left, right, all the way down", "%d catches" % self.catches)
        elif self.state == "hands":
            if self.skip or self.on.goats or self.quick() or self.homeward:
                self.call("Hold on, here you go")
            elif self.dip is not None and self.dip >= self.deep():
                self.call("Let go of Space!")
            else:
                self.call("One more, hold Space and let go" if part == "last" else "Hold Space, then let go")
        elif self.beside and self.tricked:
            self.call("Steer to the next dock")
        elif self.quick():
            self.call("Faster now. Press Space at the top")
        elif part == "clouds" and not self.on.goats:
            self.call("Press Space when they say seven")
        else:
            self.call("Press Space at the very top")

    def sideways(self):
        """Which way he has to steer to get to the next dock, as long as nobody can know yet that he does."""
        if self.steers > 4 and not self.missed and self.stood < 0.4 or not self.next or self.skip or self.lost or self.state not in ("hands", "air") or self.on.part == "last":
            return 0
        far = self.next.spot() - self.x
        # once he's nearly over it he has got it, and it only comes back when he drifts off again
        return 0 if abs(far) < (24 if self.beside else 40) else 1 if far > 0 else -1

    def part_at(self, t):
        return [p for p in PARTS if p[0] <= t][-1]

    def four(self, n=4):
        """The next ones who haven't been on a dock for the longest time, and nobody twice on one."""
        out = []
        while len(out) < n:
            if not self.looks:
                self.looks = shuffled(range(LOOKS))
            out.append(self.looks.pop())
        return out

    def new_dock(self, x, h, part, kind=None, looks=None, n=None, order=None):
        if kind is None:
            if not self.kinds:
                self.kinds = shuffled(["rock", "fir", "tank"])
                if self.kinds[-1] == self.kind_was:
                    self.kinds.reverse()
            kind = self.kind_was = self.kinds.pop()
        if part == "wind" or part == "gold" or part == "last":
            kind = "rock" if kind == "tank" else kind
        self.many += 1
        if looks is None:
            looks = self.four(12 if part == "last" else 4)
        dock = Dock(self, self.many - 1 if n is None else n, x, h, part, kind, looks, order)
        self.docks.append(dock)
        return dock

    def build(self):
        """There's always a dock higher up than he can see."""
        while self.docks[-1].part != "last" and self.docks[-1].h < self.view + 380:
            last = self.docks[-1]
            ahead = last.n - self.on.n + 1
            _, part, side, _ = self.part_at(self.t + (ahead - 0.5) * (1.2 if last.part == "crack" else 2.4))
            if last.n < 2:
                part, side = "night", 0
            if NAMES.index(part) < NAMES.index(last.part):
                part = last.part
                side = PARTS[NAMES.index(part)][2]
            # nobody skips a part, so everybody sees all of them
            if NAMES.index(part) > NAMES.index(last.part) + 1:
                part = NAMES[NAMES.index(last.part) + 1]
                side = PARTS[NAMES.index(part)][2]
            goats = part == "wind" and last.part == "clouds" and not last.goats
            if part == "crack":
                x, kind = 320 + (65 if last.x < 320 else -65), "ledge"
            else:
                kind = None
                way = -1 if last.x > 320 else 1
                if random.random() < 0.25 and 170 < last.x < 470:
                    way = -way
                x = clamp(last.x + way * side * random.uniform(0.6, 1), 112, 528) if side else last.x
            h = last.h + (STEP / 2 if part == "crack" else STEP * 2.2 if last.goats else STEP)
            if goats:
                self.new_dock(clamp(320 + (last.x - 320) * 0.4, 200, 440), h, "clouds", "rock", "goats")
                continue
            new = self.new_dock(x, h, part, kind)
            if new.part != last.part:
                self.border(last, new)
        self.next = self.skip or (self.docks[self.docks.index(self.on) + 1] if self.on is not self.docks[-1] else None)

    def border(self, last, new):
        """The sky changes while clouds go by, and before that the rock gets narrow."""
        if new.part == "gorge":
            self.borders[0] = new.h
            self.clouds("bank_night", new.h, (-60, 10, 80), 1, order=600)
        elif new.part == "crack":
            self.narrow(new.h, new.h + 720)
        elif new.part == "clouds":
            self.crack = self.crack[0], last.h - 60
            self.borders[1] = new.h + 480
            for k in range(1, 19):           # the first ones stay over the heads of the dock below
                self.clouds("bank_gray", new.h, [-130 + k * 52], 1, ("#646aa4", "#7476ac", "#8782b2", "#a08fb4", "#bd9fb2", "#dcb2aa")[min(5, k // 3)])
        elif new.part == "wind":
            self.clouds("bank_gold", new.h, (-330, -270, -210), 1)

    def clouds(self, picture, h, more, alpha, tint=None, order=1500):
        for up in more:
            self.things.append(Thing(picture, 320, h + up + 38, order - (h + up) * 0.001, 1, random.uniform(9, 20), alpha=alpha, tint=tint))

    def narrow(self, low, high, tint="#7a6ea4"):
        """The crack in the rock behind the waterfall."""
        self.crack = low, high
        h = low - 420
        k = 0
        while h < high + 60:
            for side in (-1, 1):
                self.things.append(Thing("wall_high", 320 + 197 * side, h + 90 * (side > 0), 90 - h * 0.001 - k * 0.01, 1, 0, side, layer="floor", tint=tint, flip=side < 0))
            h, k = h + 225, k + 1

    def wall(self, side, high, h, tint):
        in_ = -28 if high else 17       # the high one is wider at the bottom, and it must not stick out over the one below
        self.things.append(Thing("wall_high" if high else "wall_low", 582 - in_ if side else 58 + in_, h, 60 - h * 0.001, 0.5, layer="floor", tint=tint, flip=(not high) == bool(side)))

    def demo(self):
        """Two throws, slowly, and the keys next to him say what he does."""
        yield 0.7
        for _ in range(2):
            yield self.hold("space", 0.7)
            yield self.until(lambda: self.still > 0, 2)
            yield 0.6
            yield self.tap("space")
            yield self.until(lambda: self.state == "hands", 2)
            yield 0.8

    # ---- what he presses

    def wants(self):
        return "space" in self.holding or self.mouse_down

    def press(self, key):
        if key == "space":
            self.trick()
        elif key in ("left", "right") and self.state == "down":
            self.slap(-1 if key == "left" else 1)

    def click(self, x, y, thing):
        if self.state == "down":
            self.slap(-1 if x < self.thor.x else 1)
        else:
            self.trick()

    def trick(self):
        """Seven. He stands still up there for a moment, and that's when it's a hit."""
        if self.state != "air" or self.tricked or self.lost:
            return
        away = self.stood if self.still > 0 else abs(self.v) / FALLS + self.stood
        if away > CLOSE and self.nearly_there():
            return                      # that's already the next five
        self.tricked = True
        right = away <= (0.16 if self.on.part == "last" else self.window)
        if right or self.still > 0 or abs(self.v) / FALLS <= CLOSE:
            late = self.v <= 0
            self.worth = 2 if right else 1
            self.clean, self.still, self.hang, self.v = True, 0, 0.27, 0
            self.row += 1
            self.best_row = max(self.best_row, self.row)
            self.glow.alpha, self.glow.scale = 1, 0.7
            self.freeze(0.05)
            self.shake(2, 0.15)
            self.burst("stars", (self.x, self.y_of(self.h) - 40), 10)
            if right:
                self.shout("%d IN A ROW! +2" % self.row if self.row % 5 == 0 else "HIT! +2")
            else:
                self.shout("LATE +1" if late else "EARLY +1", "#fff4d6")
            self.sound("pom")
            for dock in self.docks:
                if dock.seen(self.view):
                    dock.hop(0.8)
                    if dock is not self.next:
                        dock.all("up")
            if self.on.part == "last":
                self.throw_poms(34)
            for one in self.flyers:
                self.burst("confetti", (one.x, one.y - one.z - 70), 5)
        else:
            self.row = 0
            self.shout("TOO EARLY" if self.v > 0 else "TOO LATE", "#ff9a62")
            self.sound("whoosh")
        self.tell()

    def nearly_there(self):
        """They have him in a moment, so Space means the next throw now."""
        return self.v < 0 and self.next and self.h - self.next.h - REACH < -self.v * 0.2

    def shout(self, text, color="#ffdf7e"):
        self.word.text, self.word.color, self.word_for, self.word_at = text, color, 0.9, None

    # ---- five, six, seven, eight

    def update(self, dt):
        if not self.awake:
            self.awake = True
            self.tell()
        if self.done:
            self.look(dt)
            return
        if self.on.part == "last" and self.state == "air":
            slow = 0.2 if -150 < self.v < 190 else 1
            self.pace += (slow - self.pace) * min(1, dt * 14)
        dt *= self.pace
        for pom in list(self.poms):
            pom.up -= 700 * dt
            pom.sky -= pom.up * dt
            pom.angle += pom.turns * dt
            put(pom, pom.x + pom.side * dt, pom.sky)
            if pom.sky > 420 and pom.up < 0:
                pom.remove()
                self.poms.remove(pom)
        if self.begun:
            self.t += dt
        if self.state == "hands":
            self.in_their_hands(dt)
        elif self.state == "air":
            self.in_the_air(dt)
        elif self.state == "down":
            self.going_down(dt)
        elif self.state == "kids":
            self.with_the_kids(dt)
        ready = self.state == "hands" and self.dip is not None and self.dip >= self.deep()
        if ready != self.ready_to_go:
            self.ready_to_go = ready
            if ready:
                self.tell()
        beside = self.sideways()
        if beside != self.beside:
            self.beside = beside
            self.tell()
        if not self.homeward:
            self.build()
            if self.state == "hands" and self.t > TOP + 5 and self.on.part != "last" and not self.skip and not self.on.goats:
                self.hurry()
        self.look(dt)

    def count(self, text, who=None, more=False):
        """The team counts out loud until he knows how it goes, and in the clouds, where he can't see them."""
        if self.told < 12 or self.on.part == "clouds" or more:
            self.told += 1
            dock = who or self.on
            if not dock.goats:
                dock.team[2 if dock.x > 320 else 3].actor.say(text, 0.55, big=len(text) < 7)

    def in_their_hands(self, dt):
        dock = self.on
        # their arms are a spring, so whoever lands in them sinks in and comes up again
        want = HOLDS if self.dip is None else HOLDS + (BENT - HOLDS) * min(1, self.dip / self.deep())
        dock.speed += ((want - dock.hands) * 380 - dock.speed * 27) * dt
        dock.hands += dock.speed * dt
        self.h = dock.h + dock.hands
        self.x += (dock.spot() - self.x) * min(1, dt * 16)
        self.idle += dt
        if self.dip is None:
            if self.homeward:
                if self.idle > 0.7:
                    self.go_down()
            elif self.skip:
                if self.idle > 0.8:
                    self.throw(math.sqrt(2 * FALLS * (self.skip.h - dock.h + 100)))
            elif dock.goats:
                if self.idle > 0.9:
                    self.goat()
            elif self.quick():
                if self.idle > 0.2:
                    self.throw(QUICK)
            elif self.idle > 0.12 and self.wants() or self.idle > (9 if not self.begun else 3.2):
                self.dip, self.begun, self.alone = 0, True, not self.wants()
                dock.all("down")
                self.count("5!")
            return
        self.dip += dt
        deep = self.deep()
        self.shaking = max(0, self.dip - deep - 0.4)
        if self.dip > deep + 1.45:
            self.throw(1210 if dock.part == "last" else LOW + 0.35 * (FULL - LOW))
        elif dock.part == "last":
            if self.dip >= deep and (not self.wants() or self.alone):
                self.throw(1210)
        elif not self.wants() and not self.alone and (self.dip >= deep or self.throws > 1):
            pull = min(1, self.dip / deep) if self.dip < deep + 0.4 else 0.8
            self.throw(LOW + pull * (FULL - LOW))
        elif self.alone and self.dip > 1.2:
            self.throw(LOW)

    def quick(self):
        """In the crack nobody bends their knees, they throw him on right away."""
        return self.on.part == "crack" and self.next and self.next.part == "crack"

    def deep(self):
        """How long it takes until they're all the way down. Twelve of them take their time."""
        return 1.8 if self.on.part == "last" else 0.55

    def throw(self, speed):
        dock = self.on
        self.state, self.dip, self.idle, self.shaking = "air", None, 0, 0
        self.tricked = self.clean = self.lost = False
        self.worth = self.stood = 0
        self.h, self.v, self.throws = dock.h + REACH, speed, self.throws + 1
        self.plate_at = self.key_side()
        dock.hands, dock.speed = REACH, 0
        dock.all("up")
        self.window = 0.08 if NAMES.index(dock.part) >= NAMES.index("clouds") else 0.1
        self.count("6!")
        self.sound("whoosh")
        up = speed / FALLS
        # three clicks on the way up, and the fourth one is him
        for k in range(3):
            self.drum("sticks", 0.3, up * k / 3)
        self.burst("dust", (dock.spot(), self.y_of(dock.h)), 6)
        if dock.part == "signs":
            self.friends(up)
        self.tell()

    def key_side(self):
        """On which side of him the key is up there: away from where he goes, and not on anybody's face."""
        side = -1 if self.next and self.next.x > self.on.x + 40 else 1
        top = self.h + self.v * self.v / 2 / FALLS
        on_faces = {}
        for way in (1, -1):
            x = self.x + way * 106
            on_faces[way] = not 56 < x < 584 or bool([1 for d in self.docks if -10 < top - d.h < 110 and abs(x - d.x) < 96])
        return -side if on_faces[side] and not on_faces[-side] else side

    def hurry(self):
        """It's morning, and whoever isn't up there yet gets thrown past everybody else."""
        while self.docks[-1].part != "last":
            last = self.docks[-1]
            self.new_dock(clamp(320 + (last.x - 320) * 0.3, 260, 380), last.h + STEP, "last")
            if last.part != "last" and NAMES.index(last.part) < NAMES.index("wind"):
                self.crack = self.crack[0], min(self.crack[1], last.h - 60)
                self.borders = [min(self.borders[0], last.h - 200), min(self.borders[1], last.h)]
                self.clouds("bank_gold", last.h, (-160, -90, -20, 50), 1)
        self.skip = self.next = self.docks[-1]
        self.on.team[3].actor.say("Hold on, this is a big one!", 1.4)

    def goat(self):
        """That wasn't one of us."""
        dock = self.on
        self.throw(1150)
        dock.team[2].actor.picture = "goat_run"
        self.sound("crate")
        self.shake(5, 0.3)
        self.shout("MEEEH!")
        self.sound("sheep")
        self.after(1.1, self.wrong_ones)

    def wrong_ones(self):
        self.next.team[2].actor.say("That wasn't one of us.", 1.6)

    def steer(self, dt):
        way = self.arrows[0]
        if way:
            self.byhand = False
        elif self.mouse_moved:
            self.byhand = True
        if not way and self.byhand and self.mouse:
            way = clamp((self.mouse[0] - self.x) / 24, -1, 1)
        want = way * 215 + (0 if self.still > 0 else self.wind)
        if self.next and abs(self.next.spot() - self.x) < 30 and self.v < 200:
            want *= 0.5                                    # over the next dock he gets slower, so he doesn't fly past it
        if self.missed > max(0, 2 - self.lost_rounds) and self.next:
            # nobody hangs on one dock for the whole round. after three times the wind blows him over a little more every time
            far = self.next.spot() - self.x
            want += clamp(far / 20, -1, 1) * 45 * min(4, self.missed - 2)
        self.vx += clamp(want - self.vx, -1700 * dt, 1700 * dt)
        self.x = clamp(self.x + self.vx * dt, 34, 606)

    def in_the_air(self, dt):
        up = self.next
        if self.still > 0:
            # everything waits for him up there, and he can already go to the side
            self.still -= dt
            self.stood += dt
            self.steer(dt)
            return
        if self.hang > 0:
            self.hang -= dt
        else:
            was = self.v
            self.v -= FALLS * dt
            self.h += self.v * dt
            if was > 0 >= self.v and not self.tricked:
                # he's at the top now, and whoever hasn't pressed yet gets a moment. the first two times it's a long one
                self.v = 0
                self.still = 3 if self.throws <= 2 and up else WAITS.get(self.on.part, WAIT) + 0.2 * min(2, self.lost_rounds)
                self.count("7!", up)
        if self.skip or self.on.part == "last":
            home = (self.skip or self.on).x
            self.x += (home - self.x) * min(1, dt * 2.5)
        if self.lost:
            home = self.on.spot()
            self.x += (home - self.x) * min(1, dt * 9)
        elif not self.skip:
            self.steer(dt)
        # they run to get under him
        for dock in (up, self.on):
            if dock and not dock.goats and (dock is self.on and self.lost or dock is up and self.v < 200):
                dock.off += clamp(clamp(self.x - dock.x, -28, 28) - dock.off, -150 * dt, 150 * dt)
        if self.v >= 0 or self.hang > 0:
            return
        if up and not self.lost and self.h <= up.h + REACH:
            if self.skip or self.h > up.h + REACH + self.v * dt * 1.5 and abs(self.x - up.spot()) <= self.wide():
                self.caught(up)
                return
            self.lost = True
            if self.h > up.h + 40:
                side = 1 if up.x > self.on.x else -1
                self.far_off = "Not that far!" if (self.x - up.spot()) * side > 0 else "More to the right!" if side > 0 else "More to the left!"
            else:
                self.far_off = ""
            if self.h > up.h + 40:
                self.sound("gasp")
                self.row = 0
        if self.h <= self.on.h + REACH:
            self.caught(self.on)

    def wide(self):
        """How far beside the middle they still get him."""
        return (42 if NAMES.index(self.on.part) < 4 else 37) + 6 * min(2, self.lost_rounds)

    def caught(self, dock):
        """Eight."""
        up = dock is not self.on
        last = dock.part == "last" and not up
        self.catches += 1
        self.pace, self.skip = 1, None
        self.state, self.idle, self.dip, self.hang = "hands", 0, None, 0
        dock.hands, dock.speed = REACH - 6, -260
        dock.all("ready")
        self.sound("cloth")
        self.burst("dust", (dock.spot(), self.y_of(dock.h)), 4)
        if up:
            if abs(dock.x - self.on.x) > 74 and not self.on.goats and self.missed < 3:
                self.steers += 1
            self.missed = 0
            self.on = dock
            if self.clean:
                self.hits += 1
                self.score += self.worth
            if not self.clean:
                self.row = 0
            self.count("8!")
            self.arrives(dock)
        elif last:
            if self.clean:
                self.hits += 1
                self.score += self.worth
            self.sound("cheer_gym")
            self.shake(4, 0.3)
            self.shout("EIGHT!")
            dock.hop(1)
            self.the_way_down()
        else:
            self.missed += self.lost
            dock.team[2].actor.say(self.lost and self.far_off or "Hold Space longer!", 1.4)
        self.tricked = self.clean = self.lost = False
        self.tell()

    def arrives(self, dock):
        """Something new begins where he is now."""
        self.wind = {"wind": 30, "gold": 44}.get(dock.part, 0)
        if dock.part == "wind" and not self.gull:
            self.gull = Actor("gull-flap", -60, 2001, shadow=False, way=0, top=0)

    # ---- the way down: they hand him from four to four, and at the bottom it's twelve very small ones

    def the_way_down(self):
        """Everybody who threw him up catches him once more, and the sun runs down the hill with him."""
        self.homeward = True
        self.skies[0].picture = "hill_morning"
        top, x, last = self.on, 320, -1
        names = ["gold"] * 4 + ["clouds"] * 2 + ["wind"] + ["crack"] * 5 + ["signs"] * 6 + ["night"] * 5
        h = top.h
        for k, part in enumerate(names):
            last = -last
            h -= LEG
            x = 320 + last * (65 if part == "crack" else random.uniform(88, 128))
            self.path.append((x, h, "home" if part in ("signs", "night", "crack") else part, "ledge" if part == "crack" else None))
        self.base = h - 330
        self.ground = 320, self.base
        a, b = self.base + 330 + 4 * LEG, top.h - 5 * LEG
        self.borders, self.spans = [a, b], (a - self.base, b - a, 700)
        self.things = [t for t in self.things if not t.actor or t.actor.remove()]
        self.things = []
        for up in (170, 100, 30, -40, -110):
            self.clouds("bank_gold", b, (up,), 1)
        self.clouds("bank_gold", a, (40, -30), 0.95, "#e8c0b0")
        low, high = top.h - 12 * LEG, top.h - 7 * LEG
        self.narrow(low, high, "#c49a94")
        for side in (0, 1):
            at, k = b * 0.5 - 260 + 60 * side, side
            while at > self.base * 0.5 - 420:
                self.wall(side, k % 2, at, "#e8b496" if at > a * 0.5 else "#b98a86")
                at -= 150 if k % 2 else 225
                k += 1
        for dock in list(self.docks):
            if dock is not top:
                dock.remove()
        self.docks = [top]
        self.path.reverse()

    def go_down(self):
        self.state, self.leg, self.idle = "down", 0, 0
        self.after_leg()
        self.tell()

    def after_leg(self):
        """From these hands to the next ones, a little lower and on the other side."""
        self.since = 0
        self.was = self.x, self.h
        dock = self.on
        dock.hands = REACH
        dock.all("up")
        self.pressed = False
        self.look_down()

    def look_down(self):
        """Who's next? The highest one that's lower than these."""
        below = [d for d in self.docks if d.h < self.on.h]
        self.next = max(below, key=lambda d: d.h) if below else None

    def going_down(self, dt):
        if not self.next:
            self.look_down()
            return
        self.since += dt
        goes = self.next
        long = 0.375 if goes.part != "kids" else 1.15
        if long > 1 and not self.asked and self.since > 0.12:
            self.asked = True
            self.shout("SEVEN...")
        k = min(1, self.since / long)
        x, h = self.was
        up = 26 if long < 1 else 60
        self.x = x + (goes.x - x) * k
        self.h = h + (goes.h + 60 - h) * k * k + up * 4 * k * (1 - k)
        if k < 1:
            return
        self.catches += 1
        if goes.part == "kids":
            self.into_the_kids()
            return
        self.on = goes
        self.leg += 1
        goes.hands, goes.speed = 60, -200
        goes.hop(0.6)
        self.sound("cloth")
        self.after_leg()
        if self.time - self.pressed_at[1] < 0.2:
            self.slap(self.pressed_at[0])
        self.tell()

    def slap(self, way):
        """A press to the side they hand him to is a slap from every one of them."""
        self.pressed_at = way, self.time
        goes = self.next
        if self.pressed or not goes or goes.part == "kids" or (goes.x > self.x) != (way > 0) or self.since > 0.24:
            return
        self.pressed = True
        self.pressed_at = 0, -9
        self.slaps += 1
        self.sound("slap")
        self.burst("sparks", (self.on.spot(), self.y_of(self.on.h) - 62), 8)
        self.on.flare = 1

    def into_the_kids(self):
        """Eight. They're really holding him. For a while."""
        self.on, self.next, self.state, self.idle = self.next, None, "kids", 0
        self.shout("EIGHT!")
        self.shake(4, 0.3)
        self.sound("cloth")
        self.sound("cheer_kids")
        self.burst("dust", (self.on.x, self.y_of(self.on.h)), 12)
        self.call()

    def with_the_kids(self, dt):
        self.idle += dt
        t, dock = self.idle, self.on
        # he sinks in up to his ears, they shake, and then the pile tips over
        want = 34 if t < 1.7 else 2
        dock.speed += ((want - dock.hands) * 200 - dock.speed * 16) * dt
        dock.hands = max(4, dock.hands + dock.speed * dt)
        self.h, self.x = dock.h + dock.hands, dock.x
        tip = clamp((t - 1.7) / 0.7, 0, 1)
        for n, kid in enumerate(self.kids):
            kid.lean = tip * (1 - clamp((t - 2.8 - 0.04 * (n * 5 % 12)) / 0.22, 0, 1))
        if t > 2.9 and not self.poms_up:
            self.poms_up = True
            self.sound("pop")
            self.kids[11].actor.say("Again!", 2.6, big=True)
            self.burst("dust", (dock.x, self.y_of(dock.h)), 10)
            self.after(0.3, self.throw_poms, 14)
        if t > 5.6 and not self.done:
            self.done = True
            self.finish("They caught you!", "%d %s on the way up" % (self.hits, "hit" if self.hits == 1 else "hits"), "The team caught you %d times." % self.catches)

    def throw_poms(self, n):
        """Everybody on the whole hill throws their poms."""
        for k in range(n):
            self.poms.append(Actor("pom_white" if k % 3 == 2 else "pom", random.uniform(24, 616), 2100 if k % 3 == 0 else 700, shadow=False, tint="#565c78" if k % 3 == 1 else None,
                                   sky=random.uniform(310, 400), up=random.uniform(560, 860), side=random.uniform(-40, 40), turns=random.uniform(-300, 300)))

    def friends(self, up):
        """Four others go up around him, one after the other, with the signs from our games."""
        # next to the docks and not behind them, or nobody can read it
        free = [x for x in range(34, 610, 6) if not [1 for d in self.docks if -20 < d.h - self.on.h < 320 and abs(x - d.x) < (96 if d.h < self.on.h + 200 else 60)]]
        # and not behind the key next to him
        key = self.x + self.plate_at * 106
        clear = [x for x in free if abs(x - key) > 66]
        free = clear if len(clear) > 22 else free
        places = [free[k * (len(free) - 1) // 3] for k in range(4)] if len(free) > 22 else (64, 206, 434, 576)
        for k, letter in enumerate("BLHS"):
            x = places[k]
            one = Actor("up_%d" % (k + 1), x, 1300 + k, shadow=False, since=self.t + 0.13 * k, long=up * 2 + 0.1)
            one.attach(Actor("sign_" + letter, shadow=False), 0, -74)
            put(one, x, 420)
            self.flyers.append(one)

    # ---- what you see

    def y_of(self, h):
        return FLOOR - (h - self.view)

    def look(self, dt):
        want = self.on.h
        if self.state == "down" or self.state == "kids":
            low = self.path_view()
            self.view += (low - self.view) * min(1, dt * 9)
        elif self.state == "air" and self.h - 166 > want:
            want = min(self.h - 166, self.next.h + 60 if self.next and self.v < 0 else 1e9)
            self.view = max(self.view, self.h - 166) if self.v > 0 else self.view + (want - self.view) * min(1, dt * 6)
        else:
            self.view += (want - self.view) * min(1, dt * 7)
        view, t = self.view, self.time
        while self.path and self.path[-1][1] > view - 170 and self.state == "down":
            x, h, part, kind = self.path.pop()
            self.many += 1
            self.new_dock(x, h, part, kind, None, self.many, 1000 + self.many * 10)
            if not self.path:
                self.kids_dock()
        for dock in list(self.docks):
            if (not self.homeward and dock.h < view - 175 or self.homeward and dock.h > view + 440) and dock is not self.on:
                dock.remove()
                self.docks.remove(dock)
                continue
            if dock.walks and dock is self.next and self.state == "hands":
                dock.off = dock.walks * math.sin(t * 1.7 + dock.phase)
            elif dock is not self.next and dock is not self.on:
                dock.off *= 0.9
            dock.show(view, t, dt, dock is self.on and self.shaking > 0)
        self.look_far(view, t, dt)
        if self.kids:
            self.look_kids(dt)
        self.look_thor(dt)

    def path_view(self):
        """On the way down he's high up in the picture, so he sees whose turn it is next."""
        return max(self.h - 192, self.base - 12) if self.state == "down" else self.base - 12

    def kids_dock(self):
        """The very first dock in the sun, and nobody's there. That's what it looks like."""
        self.many += 1
        dock = self.new_dock(320, self.base, "home", "rock", [], self.many, 3000)
        dock.part = "kids"
        for k in range(12):
            row = k % 2
            kid = Mate(k % 4, -66 + 24 * (k // 2) + 12 * row, -9 * row, 3003 - row, LIGHT["home"][0], "mini_%s_%d")
            kid.jumps, kid.lean = -0.045 * (k * 5 % 12), 0
            kid.actor.alpha = 0
            self.kids.append(kid)

    def look_kids(self, dt):
        dock = self.on if self.state == "kids" else self.next
        if not dock or dock.part != "kids":
            return
        y = self.y_of(dock.h)
        for kid in self.kids:
            # they jump up on it one after the other, just in time
            if self.state == "kids" or self.since > 0.5:
                kid.jumps += dt
            k = clamp(kid.jumps / 0.3, 0, 1)
            kid.actor.alpha = 1 if k > 0 else 0
            kid.does("up" if k > 0 and (self.state != "kids" or self.idle < 1.75 or self.idle > 2.6 and kid.lean < 0.5) else "down")
            way = 1 if kid.dx > 0 else -1
            shake = random.uniform(-1.6, 1.6) if self.state == "kids" and 0.4 < self.idle < 1.7 else 0
            lean = kid.lean * kid.lean
            kid.actor.angle = 82 * way * lean
            hop = 9 * abs(math.sin(self.idle * 8 + kid.dx)) * clamp((5.2 - self.idle) * 2, 0, 1) if self.state == "kids" and self.idle > 3.4 else 0
            put(kid.actor, dock.x + kid.dx * (1 + 0.1 * lean) + shake, y + kid.dy + 90 * (1 - k) - 60 * 4 * k * (1 - k) * (k < 1) - 8 * lean - hop)

    def look_far(self, view, t, dt):
        # the skies: every one slides down while he climbs through it
        a, b = self.borders
        k1, k2 = clamp((view - a + 160) / 110, 0, 1), clamp((view - b + 160) / 110, 0, 1)
        slides = (clamp((view - self.base) / self.spans[0], 0, 1), clamp((view - a) / self.spans[1], 0, 1), clamp((view - b) / self.spans[2], 0, 1))
        for sky, slide, alpha in zip(self.skies, slides, (1 if k1 < 1 else 0, k1 if k2 < 1 else 0, k2)):
            sky.alpha = alpha
            put(sky, 320, 342 + 60 * slide)
        # and at the end the sun comes up
        up = clamp((self.t - 85) / 12, 0, 1) * k2
        self.sun.alpha += clamp(up - self.sun.alpha, -dt, dt)
        put(self.sun, 320, 342 + 60 * slides[2])
        self.shine.alpha, self.shine.scale = self.sun.alpha * 0.4, 3 + 0.12 * math.sin(t * 1.3)
        put(self.shine, 60, 312 + 60 * slides[2] - 384 + 142 + 80 * self.shine.scale)
        self.lake.alpha = 0 if self.homeward else self.skies[0].alpha
        self.lake.picture = "lake_%d" % (int(t * 4) % 3)
        put(self.lake, -24 + 380, 312 + 60 * slides[0] - 94)
        self.water.alpha = self.skies[1].alpha * (1 if k2 <= 0 else 0)
        self.water.picture = "fall_%d" % (int(t * 9) % 4)
        put(self.water, -24 + 415, 312 + 60 * slides[1] - 9)
        # the walls go by half as fast as the docks
        part = self.docks[-1].part
        for side in (0, 1):
            while not self.homeward and self.wall_top[side] < view * 0.5 + 380 and part in ("night", "gorge", "signs", "crack"):
                high = (len(self.things) + side) % 2
                self.wall(side, high, self.wall_top[side], LIGHT[part][2])
                self.wall_top[side] += 225 if high else 150
        low, up = self.crack
        shut = clamp(min(view - low + 230, up + 330 - view) / 260, 0, 1)
        self.skies[1].tint = "#6f6a94" if shut > 0.6 else "#ffe6c8" if self.homeward else None
        for one in list(self.things):
            if one.show(view, t, shut) > 760 and not self.homeward:
                self.things.remove(one)
        for fir in self.firs:
            put(fir, fir.home + 2 * math.sin(t * 0.9 + fir.home), fir.low + view * 1.8)
        self.firs = [f for f in self.firs if f.z > f.y - 520 or f.remove()]
        for one in list(self.flyers):
            k = (self.t - one.since) / one.long
            if k > 1:
                one.remove()
                self.flyers.remove(one)
            else:
                put(one, one.x, 372 - 700 * max(0, k * (1 - k)))

    def look_thor(self, dt):
        thor, y = self.thor, self.y_of(self.h)
        if self.state == "kids":
            # he's sitting on top of all of them, and then he rolls over their heads and lands on his feet
            tip = clamp((self.idle - 1.7) / 0.7, 0, 1)
            rolls, high = 0 < tip < 1, 4 * tip * (1 - tip)
            thor.picture = "fly_tuck" if rolls else "thor"
            thor.y, thor.angle = 3002.6 if tip < 0.35 else 3004, 360 * tip if rolls else 0
            put(thor, self.x, y + 2 + 6 * tip - 44 * high)
        elif self.state == "down":
            thor.picture, thor.y = "fly_tuck", 2000
            thor.angle += 560 * dt * (1 if self.next and self.next.x > self.x else -1)
            put(thor, self.x, y)
        elif self.state == "hands":
            standing = self.dip is not None or self.idle > 0.2 or self.throws == 0
            thor.picture = "thor" if standing else "fly_tuck"
            thor.angle, thor.flip = 0, False
            foggy = self.on.part == "clouds"
            thor.y = 2000 if foggy else self.on.order + 2
            put(thor, self.x, y + (0 if standing else 6))
        else:
            thor.y = 2000
            if self.clean and (self.hang > 0 or self.v > -210):
                thor.picture, thor.angle = "fly_star", 0
                put(thor, self.x, y + 14)
            elif self.v < -120:
                thor.picture = "fly_tuck"
                thor.angle += (900 if self.lost else 520) * dt * (1 if self.vx >= 0 else -1)
                put(thor, self.x, y - 4)
            else:
                thor.picture, thor.angle = "fly_up", clamp(self.vx * 0.07, -16, 16)
                thor.flip = self.vx < -20
                put(thor, self.x, y + 6)
        thor.pose = thor.picture
        self.glow.alpha = max(0, self.glow.alpha - dt * 1.6)
        self.glow.scale += dt * 2.2
        put(self.glow, self.x, y - 36 + 80 * self.glow.scale)
        # when he's fast you still see where he was
        self.trail.append((self.x, self.h, thor.picture, thor.angle, thor.flip))
        self.trail = self.trail[-9:]
        fast = self.state == "air" and abs(self.v) > 330
        for ghost, back in zip(self.ghosts, (8, 4)):
            ghost.alpha = (0.16 if back == 8 else 0.3) if fast and len(self.trail) > back else 0
            if ghost.alpha:
                x, h, ghost.picture, ghost.angle, ghost.flip = self.trail[-1 - back]
                put(ghost, x, self.y_of(h) + 6)
        self.look_words(dt, y)

    def free_spot(self, half, y):
        """Next to him, and never on the faces of the ones who catch him."""
        busy = [(self.x - 48, self.x + 48)]
        for dock in self.docks:
            feet = self.y_of(dock.h)
            if dock.team and dock.part != "clouds" and feet - (150 if len(dock.team) > 4 else 100) < y + 10 and y - 10 < feet:
                busy.append((dock.spot() - 64, dock.spot() + 64))
            if feet - 60 < y + 10 and y - 10 < feet:
                busy += [(dock.x + dx - 20, dock.x + dx + 20) for _, _, dx in dock.lamps]
        ends = [x for a, b in busy for x in (a - half, b + half) if half + 8 < x < 632 - half]
        free = [x for x in ends if not [1 for a, b in busy if a < x + half - 1 and x - half + 1 < b]]
        # and not on the side he's on his way to
        way = self.next.x - self.x if self.next and self.state == "air" else 0
        return min(free or ends or [320], key=lambda x: abs(x - self.x) + (200 if (x - self.x) * way > 0 and abs(way) > 40 else 0)), y

    def look_words(self, dt, y):
        if self.word_for > 0:
            self.word_for -= dt / max(self.pace, 0.01)
            k = 0.9 - self.word_for
            self.word.alpha = clamp(self.word_for * 5, 0, 1)
            self.word.scale = 1.5 - 0.5 * min(1, k * 9)
            if not self.word_at:
                self.word_at = self.free_spot(7 * len(self.word.text) + 8, clamp(y - 30, 78, 200)) + (self.view,)
            x, up, view = self.word_at
            # when he flies towards it, it goes ahead of him and doesn't end up on his face
            half = 7 * len(self.word.text) + 8
            if abs(x - self.x) < half + 48:
                ahead = self.x + (half + 48 if x > self.x else -half - 48)
                x = ahead if half < ahead < 640 - half else x
            self.word_at = x, up, view
            self.word.x, self.word.y = x, up + self.view - view
        else:
            self.word.alpha = 0
        self.look_tip(y)
        goes = self.next if self.state == "down" and self.leg < 9 else None
        self.arrow.alpha = (1 if self.state == "air" else 0.5) if self.beside else 1 if goes and goes.part != "kids" else 0
        if self.beside:
            # on his way up it flies along on the side where the next dock is
            self.arrow.key = "right" if self.beside > 0 else "left"
            # and as long as they hold him it's beside the four of them, so it's on nobody's face
            far, up = (46, 18) if self.state == "air" else (80, 38)
            self.arrow.x, self.arrow.y = clamp(self.x + self.beside * (far + 4 * math.sin(self.time * 9)), 30, 610), max(y - up, 84)
        elif goes:
            way = 1 if goes.x > self.on.x else -1
            self.arrow.key = "right" if way > 0 else "left"
            self.arrow.x, self.arrow.y = self.on.x + way * 104, self.y_of(self.on.h) - 44
        if self.gull:
            self.look_gull(dt, y)

    def look_tip(self, y):
        """The key next to him says what to do now. On his way up it's pale, and at the top it's bright."""
        tip = self.tip
        if self.state == "hands" and not (self.on.goats or self.skip or self.homeward or self.quick()):
            # whoever knows how it goes only sees it again when he waits or has missed
            if self.dip is None and (self.throws < 4 or not self.row or self.idle > 1):
                tip.show("space", "Hold")
            elif self.dip is not None and self.dip >= self.deep():
                tip.show("space", "Let go!")
            elif self.dip is not None and self.throws < 4:
                tip.show("space", "Hold", now=False)
            else:
                tip.show()
            tip.x, tip.y = self.x + 112, y + 4
        elif self.state == "air" and not (self.tricked or self.lost or self.skip or self.nearly_there()) and self.v > -CLOSE * FALLS:
            # it stays bright as long as a late press still counts
            top = self.v <= 0
            tip.show("space", "Now!" if top else "Wait", now=top)
            # beside the lamps in the clouds, and over their heads where they only throw him a little
            part = self.next.part if self.next else self.on.part
            far = 128 if part == "clouds" else 106
            if not 56 < self.x + self.plate_at * far < 584:
                self.plate_at = -self.plate_at
            tip.x, tip.y = self.x + self.plate_at * far, max(y - 50, 46) if self.quick() else max(y - 6, 70)
        else:
            tip.show()

    def look_gull(self, dt, y):
        """It doesn't care what he does, it stays where it is."""
        gull, thor = self.gull, self.thor
        gull.way = min(1, gull.way + dt * 0.7)
        shift = 1 - gull.way
        head = {"thor": 64, "fly_up": 72, "fly_star": 72, "fly_tuck": 38}.get(thor.picture, 60)
        top = thor.y - thor.z - head
        busy = shift > 0 or self.state == "air" and (self.v < -60 or self.clean) or self.state == "down"
        gull.picture = ("gull-flap" if int(self.time * 9) % 2 else "gull") if busy else "gull-standing"
        gull.top = top if shift > 0 or not busy else gull.top + (top - gull.top) * min(1, dt * 14)
        x, y = self.x + 2 - 330 * shift, gull.top - 60 * shift - (5 if busy else 0)
        if self.state == "kids" and self.idle > 1.7:
            # that's too much for it, so it sits down on the post at the end of the dock
            k = clamp((self.idle - 1.7) / 0.9, 0, 1)
            gull.picture = "gull-standing" if k == 1 else "gull-flap" if int(self.time * 9) % 2 else "gull"
            gull.y = 3001
            x, y = x + (self.on.x - 77 - x) * k, y + (self.y_of(self.on.h) - 11 - y) * k - 90 * k * (1 - k)
        put(gull, x, y)
