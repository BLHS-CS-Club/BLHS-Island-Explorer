"""AAPI Club, year 4: Thor has the drum. No bus runs in the snow, so the big boat takes everybody to the celebration, and all twenty do what he does, right where he did it."""
import math
import random

from canal import DRUM, FIRST, GAP, HEAD, Boat, slides_by, smooth
from minigame import Actor, Game, KeyPlate, Line, chance, clamp, pictures

pictures("little_kids.png", 64, 64, ["little%d_%d" % (i, f) for i in range(3) for f in range(8)], whole=True)
STANDS, KIDS = ("rest", "right", "left", "up", "down"), 27
pictures("kids.png", 96, 88, ["kid%d_%s" % (k, p) for p in ("rest", "right", "left", "up", "down", "look", "asleep") for k in range(KIDS)] + ["kid%d_s%s" % (k, p) for p in STANDS for k in range(KIDS)], whole=True)
pictures("row_thor.png", 96, 96, ["me_" + p for p in STANDS] + ["me_s" + p for p in STANDS], whole=True)
pictures("row_signs.png", 232, 132, "sign_sea sign_birds sign_low sign_canoe", whole=True)
# the people on the snow steps around the bay. with every new move of his one more of the fifteen parts comes along, and the first ones stand
# next to the boat. part, picture, its middle, its top and how far down their feet are. all of it comes out of bay.py in the engine half
ROWS = ((0, "rows0", 414, 148, 190), (1, "hill0", 136, 149, 224), (2, "rows1", 578, 193, 231), (2, "rows2", 650, 193, 232), (3, "rows3", 385, 129, 170), (4, "hill1", 100, 142, 224),
        (5, "rows4", 371, 113, 152), (6, "rows5", 601, 157, 196), (6, "rows6", 585, 181, 216), (7, "hill2", 80, 132, 216), (8, "rows7", 349, 94, 134), (9, "rows8", 70, 121, 164),
        (10, "rows9", 568, 142, 176), (10, "rows10", 461, 123, 156), (10, "rows11", 522, 122, 156), (11, "rows12", 338, 72, 115), (12, "rows13", 120, 122, 155), (12, "rows14", 180, 122, 156),
        (12, "rows15", 55, 107, 146), (13, "rows16", 34, 86, 124), (13, "rows17", 270, 50, 86), (13, "rows18", 360, 51, 89), (14, "rows19", 48, 62, 100), (14, "rows20", 641, 64, 105))
LOOKS = ("dark", "wait", "with", "with2", "up", "up2", "gold", "gold2")
pictures("bay_rows.png", 116, 46, ["rows%d_%s" % (n, p) for n in range(21) for p in LOOKS])
pictures("bay_hill.png", 92, 92, ["hill%d_%s" % (n, p) for n in range(3) for p in LOOKS])
pictures("bay_rows_glow.png", 176, 106, ["rows%d_glow" % n for n in range(21)], whole=True)
pictures("bay_hill_glow.png", 152, 152, ["hill%d_glow" % n for n in range(3)], whole=True)
pictures("star_glow.png", 72, 72, ["star_glow"], whole=True)
DUCK, UP = -1, 1
MOVES = (("up", "Arms up", True), ("left", "Left", True), ("space", "Drum", True), ("right", "Right", True), ("down", "Down", True))
LINE = 250                                              # where the boat meets the water
WIDE = 32                                               # half of a bridge
PLATE = 124                                             # the key over Thor's head
QUAY = 156                                              # the snow the little kids run on
SLOPPY = (4.5, 3.2, 2.2, 1.6)                           # so many pixels less exact with every row further back, and less after every lost round
CROWD = (12, 11, 21, 3, 10, 24, 1, 14, 26, 22, 16, 19, 8, 13, 17, 23, 25, 2, 20, 0)


class Gate:
    """A bridge to duck under or ice to lift the paddles over. x is its middle, counted from where the boat began."""

    def __init__(self, x, need, parts):
        self.x, self.need, self.parts, self.row, self.fine, self.dived, self.through = x, need, parts, 9, None, False, 0
        self.told = False                              # he already knows if he was too late or too early


class Row:
    """Some of the 650. Their pictures are in the bay where bay.py cut them out, and they do what he does as soon as it gets to them."""

    def __init__(self, part, name, x, y, feet):
        self.part, self.name, self.x, self.y, self.shift = part, name, x, y, 30
        self.glow = None                               # the light around them, as soon as they have one
        self.body = Actor(name + "_dark", -400, 21 + feet * 0.01, joint="top", shadow=False)
        self.todo, self.look, self.to, self.dx, self.dy, self.light, self.shown = [], "dark", (0, 0), 0, 0, 0, "dark"
        self.left, self.beat, self.still = None, None, False

    def does(self, when, look, to=(0, 0)):
        """From then on they look like that. Whatever was planned for later is off."""
        self.todo = [t for t in self.todo if t[0] < when] + [(when, look, to)]

    def step(self, now, left, dt):
        if self.todo and self.todo[0][0] <= now:
            when, self.look, self.to = self.todo.pop(0)
            self.still = False
        beat = int(now * 5 + self.x * 0.37)
        if self.still and left == self.left and beat == self.beat:                # most of the time nothing is new, and a Chromebook is glad about that
            return
        k, want = min(1, 15 * dt), {"dark": 0, "wait": 0.28}.get(self.look, 1)
        self.dx += (self.to[0] - self.dx) * k
        self.dy += (self.to[1] - self.dy) * k
        self.light += (want - self.light) * min(1, 7 * dt)
        self.still = abs(self.dx - self.to[0]) + abs(self.dy - self.to[1]) + abs(self.light - want) * 9 < 0.4
        self.left, self.beat = left, beat
        look = self.look + "2" if self.look in ("with", "up", "gold") and beat % 2 else self.look
        if look != self.shown:
            self.shown, self.body.picture = look, self.name + "_" + look
        self.body.x, self.body.z = left + self.x + round(self.dx), self.body.y + 42 - self.y + round(self.dy)
        if not self.glow:
            if self.look == "dark":
                return
            self.glow = Actor(self.name + "_glow", left + self.x, 20.5, z=20.5 + 42 + self.shift - self.y, joint="top", shadow=False, alpha=0)
        self.glow.alpha = round(self.light * (0.9 + 0.1 * math.sin(now * 3 + self.x)), 2)


class Drummer(Game):
    title = "They Do What You Do"
    sign = "left"
    how = "You have the drum, and twenty people do what you do. Duck under the bridges so nobody bumps their head."
    controls = [("space", "drum"), ("down", "duck"), ("up", "paddles up"), ("mouse", "click to drum, low to duck, high for paddles up")]
    goals = (225, 375, 525)
    scene = "town_back"
    bounds = (0, 0, 640, 300)
    instruments = "bass-drum"
    sounds_like = "plaza"
    school = "Every winter the Asia Pacific New Year Celebration is in the Tacoma Dome, with more than 20 performances."

    def start(self):
        self.way, self.fast, self.bx, self.part = 0, 0, 8, "quay"
        self.pose, self.posed, self.track, self.echoes = 0, 9, [(-999, 0)], [(-9, 0)]
        self.gates, self.next_at, self.made, self.gates_on = [], 0, 0, False
        self.ready, self.last, self.flow, self.hits, self.asks = 0.74, -9, 0, 0, 0
        self.with_mouse, self.asked, self.asked_for, self.lost = False, 0, 0, 0
        self.kids, self.funny, self.tried, self.rival, self.behind, self.copy = [], 0, [], None, -720, 0
        self.gate_x, self.gate_down, self.shut = None, 0, False
        self.heads = 0
        self.standing, self.done, self.with_us, self.last_move, self.rows, self.crew = False, 0, 20, None, [], []
        self.bay, self.slid = None, self.bx
        self.sloppy = SLOPPY[min(3, self.lost_rounds)]
        self.knows, self.tries_left, self.waited = {DUCK: False, UP: False}, {DUCK: 3, UP: 3}, 0
        self.over_ice = False
        self.strokes, self.fast_told = 0, -9          # how many times he hit the drum when it was time
        self.town = [Actor(name, 0, i + 2 * n, joint="top", shadow=False, alpha=1 - n) for n, name in enumerate(("town_dusk", "town_night")) for i in range(2)]
        self.snows = [Actor("snow_far" if i < 2 else "snow_near", 320, 178, shadow=False, alpha=0.9) for i in range(4)]
        self.bus = Actor("school_bus", 0, 8, shadow=False)
        self.drifts = [Actor("pile_dusk", 0, 9, shadow=False, flip=bool(i)) for i in range(2)]
        self.front = [Actor("fence_snow", 0, 340, shadow=False, tint="#d8a0a4", flip=bool(i % 2)) for i in range(3)]
        self.streaks = [Line([(0, 0), (1, 0)], "#c9dcff", 2, layer=None, y=290, z=290, alpha=0) for i in range(6)]
        self.boat = Boat(self, self.bx, LINE, True, "thor_paddles")
        self.boat.boss.lit = True
        self.tip = KeyPlate(x=self.bx + DRUM, y=PLATE)
        self.looks(0)

    # ---- the story

    def play(self):
        """First everything once, while the boat still lies next to the bus that's stuck."""
        self.sound("motor")
        self.call("No buses today, so we go by boat", seconds=3)
        yield 2.2
        self.boat.boss.say("Do what I do!", 1.6)
        yield 0.6
        yield from self.asks_for(DUCK, "Hold Down, and they all duck")
        yield from self.asks_for(UP, "Hold Up, and the paddles go up")
        self.asks = "drum"
        self.call("Hit the drum with Space")
        hits = self.hits
        yield self.until(lambda: self.hits > hits + 1, 6)
        self.asks, self.part = None, "town"
        self.fast = max(self.fast, 120)
        began = self.time
        self.gates_on, self.next_at = True, self.way + DRUM + 560
        self.call("Drum, and duck under the bridges")
        yield self.until(lambda: self.time > began + 24)
        yield from self.little_kids()
        self.next_at = self.way + DRUM + 420
        self.gates_on = True
        yield self.until(lambda: self.time > began + 40)
        self.red_boat()
        yield self.until(lambda: self.time > began + 64)
        yield from self.to_the_gate()
        yield from self.the_bay()

    def asks_for(self, pose, text):
        self.asks = pose
        self.call(text)
        t = 0
        while t < 0.45:
            t = t + self.dt if self.pose == pose else 0
            self.lost += self.dt
            if self.lost > 5:
                self.lost = 0
                break
            yield
        self.lost = 0
        self.asks = 0
        yield 0.9

    # ---- the key over his head

    def far(self):
        """So far before and behind the middle he has to be down, or the last row still bumps into it."""
        return WIDE - 10 + self.sloppy * 9

    def says_it(self):
        """The line on top is about the bridges, and only while ice comes it's about the ice."""
        if self.part != "town" or self.funny or not self.gates:
            return
        at, far = self.way + DRUM, self.far()
        soon = next((g for g in self.gates if at <= g.x + far), None)
        ice = soon is not None and soon.need == UP and soon.x - far - at < 2 * max(120, self.fast)
        if ice != self.over_ice:
            self.over_ice = ice
            self.call("Lift the paddles over the ice" if ice else "Drum, and duck under the bridges")

    def shows_key(self):
        """What he needs next, pale when it's coming and bright when it's time."""
        self.tip.x, self.tip.y = self.bx + DRUM, PLATE
        key, word, now = self.next_key()
        if key and self.with_mouse:
            word = {"Duck": "Go low", "Paddles up": "Go high", "Keep holding": "Stay there", "Let go": "Back to the middle", "Arms up": "Click high", "Down": "Click low", "Left": "Click left",
                    "Right": "Click right"}.get(word, word)
            key = "mouse"
        self.tip.show(key, word, now)

    def next_key(self):
        if self.part == "bay":
            if self.last_hit:
                return "space", "Drum", True
            if self.moves_on and self.time - self.last > 0.5:
                return MOVES[self.done % 5] if MOVES[self.done % 5][0] != self.last_move else MOVES[(self.done + 1) % 5]
        elif self.asks in (DUCK, UP):
            return self.pose_key(self.asks)
        elif self.asks == "drum":
            return "space", "Drum", self.time - self.last > self.ready
        elif self.asks == 0:
            pass
        elif self.part == "sprint":
            return "space", "Drum fast", True
        elif self.funny:
            last = self.tried[-1] if self.tried else ""
            if last != "drum":
                return "space", "Drum", True
            return ("up", "Paddles up", True) if self.tried[-2:-1] == ["duck"] else ("down", "Duck", True)
        elif self.part == "town":
            at, far = self.way + DRUM, self.far()
            for gate in self.gates:
                if at > gate.x + far:
                    if self.pose == gate.need and at < gate.x + far + 220:
                        return "down" if self.pose == DUCK else "up", "Let go", True
                    continue
                soon = (gate.x - far - at) / max(120, self.fast)
                if soon < 2:
                    key, word, now = self.pose_key(gate.need)
                    return key, word, soon < 0.8 or self.pose == gate.need
                break
            if self.strokes < 6 or self.time - self.last > 2.2:
                return "space", "Drum", self.time - self.last > self.ready
        return None, "", True

    def pose_key(self, need):
        return "down" if need == DUCK else "up", "Keep holding" if self.pose == need else "Duck" if need == DUCK else "Paddles up", True

    def waits_for_him(self, dt):
        """In front of the first bridge and the first ice the boat waits until he does it, so nobody bumps a head before he knows how."""
        at = self.way + DRUM
        for gate in self.gates:
            left = gate.x - self.far() - 14 - at
            if self.knows[gate.need] or left < -40 or left > 260:
                continue
            if self.pose == gate.need:
                self.fast = clamp(self.fast, 200, 260)
            elif self.waited < 6:
                self.fast = min(self.fast, max(0, left * 2))
                if left < 60:
                    self.waited += dt
            return

    def little_kids(self):
        """Little kids run along next to the water and want to see something funny. Whatever he does counts."""
        self.gates_on = False
        yield self.until(lambda: not self.gates, 5)
        self.over_ice = False
        self.kids = [Actor("little%d_0" % i, -130 + 44 * i, QUAY, scale=0.8, hops=False, shadow=True) for i in range(3)]
        self.funny, self.tried = 1, []
        self.kids[0].say("Do something funny!", 2.6, big=True)
        self.call("Do something funny for the kids!")
        yield self.until(lambda: len(self.tried) >= 7, 8.5)
        self.funny = 0
        self.kids[0].say("Again!", 1.4)
        self.call("Drum, and duck under the bridges")

    def red_boat(self):
        """Somebody else is late too. They copy him as well, but they are half a boat behind, so they duck too early."""
        self.rival = Boat(self, -720, LINE - 42, False, "red-20")
        self.sound("clack")
        self.call("The red boat only copies you", seconds=4)
        self.after(4.2, self.call, "Drum, and duck under the bridges")
        self.copy = 1

    def to_the_gate(self):
        self.gates_on = False
        yield self.until(lambda: not self.gates, 4)
        self.part, self.copy = "sprint", 0
        self.call("The gate's closing! Drum fast!")
        began = self.time
        for row in ROWS:                                # they stand there already, one part in every step so nothing gets stuck
            self.rows.append(Row(*row))
            yield
        yield self.until(lambda: self.time > began + 8.5)
        self.gate_x = self.way + DRUM + 560
        self.tower = Actor("tower", 0, 176, shadow=False)
        self.door = [Actor("door", 0, y, shadow=False, joint="bottom") for y in (LINE - 14, 300)]
        self.asks = DUCK
        self.call("Duck under the gate!")
        self.fast = max(self.fast, 330)
        self.part = "gate"
        # the points come down behind him row by row, and the last row has a hand's width left
        while self.way + 20 < self.gate_x:
            gone = clamp((self.way + HEAD - self.gate_x + 60) / HEAD, 0, 1)
            self.gate_down = 0.62 * smooth(gone)
            self.fast = max(self.fast, 300)
            yield
        self.asks = None
        self.gate_down, self.shut = 1, True
        self.sound("door_close")
        self.sound("metal")
        self.shake(8, 0.5)
        self.burst("dust", (self.sx(self.gate_x), 270), 18)
        self.call()

    # ---- the bay

    def the_bay(self):
        """No sound at all, and then 650 lights go on. From now on nothing can go wrong, and everybody does what he does."""
        self.part = "bay"
        self.kids = [k.remove() for k in self.kids] and []
        yield self.until(lambda: self.arrived, 6)
        yield 0.8
        self.cheer([])
        for row in self.rows:
            on = self.time + 0.07 * row.part
            row.does(on, "with", (0, 7))
            row.does(on + 0.2, "with")
        yield 1.5
        self.stands_up()
        yield 0.9
        # now they hold their lights down until it's their turn
        for row in self.rows:
            row.does(self.time + 0.03 * (14 - row.part), "wait")
        self.call(self.which_moves(), "650 people are watching you")
        yield 0.5
        self.moves_on = True
        yield self.until(lambda: self.with_us >= 650, 17)
        yield 0.8
        self.moves_on = False
        self.thor.picture = "me_sup"
        for row in self.rows:
            row.does(self.time + 0.02 * row.part, "wait")
        self.call("Everybody holds their breath")
        self.sound("gasp")
        yield 1.1
        self.last_hit = True
        self.call("Now hit the drum!")
        yield self.until(lambda: not self.last_hit, 3)
        self.call()
        self.last_hit = False
        yield from self.boom()

    arrived, moves_on, last_hit, nods = False, False, False, 0

    def stands_up(self):
        """They climb up on the benches, two rows of them."""
        self.standing = True
        boat, x = self.boat, self.boat.x
        for one in boat.all:
            for p in one.parts():
                p.remove()
        boat.all, boat.near, boat.back = [], [], []
        boat.boss.alpha = boat.steers.alpha = 0
        for i, who in enumerate(CROWD):
            far = i % 2
            kid = Actor("kid%d_srest" % who, x + FIRST + 4 + i * 15.6, LINE - (12 if far else 3), z=12 + 14 * far, shadow=False, hops=False, who=who, high=12 + 14 * far)
            kid.hop(8, 0.25)
            self.crew.append(kid)
        self.thor = Actor("me_srest", x + DRUM + 4, LINE - 2, z=16, shadow=False, hops=False, high=16, lit=True)
        self.sound("board")

    def moves_all(self, what):
        """One move of his. The boat does it at once, and half a beat later the hills do it too."""
        if self.time - self.last < 0.2:
            return
        self.last = self.time
        pose = {"left": "left", "right": "right", "up": "up", "down": "down"}.get(what, "up")
        self.thor.picture = "me_s" + pose
        self.shown = self.nodded = self.time
        self.nods = {"left": 0.6, "right": -0.6, "down": -1}.get(what, 1)
        for one in self.crew:
            self.after(abs(one.x - self.thor.x) / 900, self.shows, one, pose)
        was = self.with_us
        if what != self.last_move:
            self.done += 1
            self.with_us = min(650, 20 + self.done * 42)
        self.last_move = what
        self.call(self.which_moves(), "%d of 650 are with you" % self.with_us)
        for row in self.rows:
            if row.part < self.done:
                on = self.time + 0.12 + 0.03 * row.part
                row.does(on, "up" if what in ("up", "space") else "with", {"left": (-7, 0), "right": (7, 0), "up": (0, 4), "down": (0, -5)}.get(what, (0, 10)))
                if what == "space":
                    row.does(on + 0.18, "up")
                row.does(on + 0.75, "with")
                if row.part == self.done - 1 and self.with_us > was:
                    self.after(on - self.time, self.burst, "sparks", (row.x - 24, row.y - 22), 5)
        self.sky_shows({"left": "sign_sea", "right": "sign_sea", "up": "sign_birds", "down": "sign_low"}.get(what, "sign_canoe"), what == "left")
        if what == "space":
            self.drum("bass-drum")
            self.beat = 1
        else:
            self.sound("whoosh")
            self.after(0.24, self.sound, "cloth")

    def which_moves(self):
        return "Click anywhere, they all copy you" if self.with_mouse else "Press arrows, they all copy you"

    def shows(self, one, pose):
        if one.gone:
            return
        one.picture = "kid%d_s%s" % (one.who, pose)
        if pose == "up":
            one.hop(9, 0.25)

    def sky_shows(self, name, turned):
        if self.sign_now:
            self.sign_now.remove()
        self.sign_now = Actor(name, 320, 30, z=30 - 142, shadow=False, flip=turned, born=self.time)

    sign_now, shown, nodded, slides, beat, warm, golden = None, -9, -9, 0, 0, 0, False

    def boom(self):
        """And all the snow slides off all the firs at once."""
        self.moves_on = False
        self.thor.picture = "me_sdown"
        for one in self.crew:
            self.shows(one, "up")
        self.with_us = 650
        for row in self.rows:
            for n in range(8):                          # first all at once, and then everybody the way they like
                on = self.time + 0.02 * row.part + n * (0.42 + 0.02 * (row.part % 5))
                row.does(on, "gold", (0, max(5, 13 - 2 * n)))
                row.does(on + 0.2, "gold")
        self.drum("bass-drum")
        self.shake(9, 0.6)
        self.beat, self.nodded, self.nods = 1.6, self.time, 1.8
        self.sound("cheer_kids")
        self.sound("leaves")
        self.firs.alpha = self.falls.alpha = 1
        for x, y in ((44, 40), (212, 34), (338, 34), (626, 40), (246, 150), (272, 152), (548, 122), (196, 190)):
            self.after(0.25 + 0.0005 * x, self.burst, "dust", (x, y), 5)
        t = 0
        while t < 0.9:
            t += self.dt
            self.slides += (10 + 190 * t) * self.dt
            self.falls.alpha = 1 - clamp((t - 0.3) / 0.55, 0, 1)
            yield
        self.falls.alpha = 0
        for one in self.crew:
            for n in range(3):
                self.after(random.uniform(0, 0.4) + 0.7 * n, one.hop, 14 - 3 * n)
        yield 2.1
        self.finish("You got everybody there!", "%d heads made it under the bridges." % self.heads if self.heads else "Next time duck under the bridges, so nobody gets a bump.", "And then 650 people did what you did.")

    # ---- what's in the way

    def adds_gates(self):
        """Bridges and ice at fixed places, so a fast boat gets to more of them."""
        while self.gates_on and self.next_at < self.way + 1400:
            self.made += 1
            far = self.next_at
            need = (DUCK, DUCK, UP, DUCK)[self.made - 1] if self.made < 5 else UP if chance(0.33) and self.gates and self.gates[-1].need == DUCK else DUCK
            self.gate(far, need)
            self.next_at += random.choice((560, 620, 700)) if far < 6000 else random.choice((400, 520, 600)) if far < 12000 else random.choice((320, 340, 560))

    def gate(self, x, need):
        if need == DUCK:
            n = self.made % 3
            parts = [Actor("bridge_%d_back" % n, -200, 190, shadow=False), Actor("bridge_%d" % n, -200, 302, shadow=False)]
        else:
            parts = [Actor("ice", -200, 303, shadow=False), Actor("gull-standing", -200, 303.1, shadow=False)]
            if chance(0.5):
                parts[1].flip = True
        self.gates.append(Gate(x, need, parts))

    def passes(self, gate):
        """Thor gets there first. What he does at that spot is what everybody does there, one row after the other."""
        way, boat, need = self.way, self.boat, gate.need
        if need == DUCK and not gate.dived and way + HEAD + 70 > gate.x + WIDE + 24:
            gate.dived = True
            boat.shakes()
        if gate.fine is None and way + DRUM > gate.x + WIDE - 4:
            gate.fine = self.did(gate.x - WIDE + 6, gate.x + WIDE - 6, need)
            if gate.fine:
                self.sound("right")
            else:
                self.sound("bonk" if need == DUCK else "clack")
                self.burst("stars", (boat.x + DRUM, 176), 5)
                boat.boss.wiggle()
                if need == UP:
                    gate.parts[0].picture = "ice_broken"
                    self.sound("crate")
        if not gate.told and way + DRUM > gate.x + self.far() + 2:
            gate.told = True
            self.tells(gate)
        while gate.row >= 0 and way + FIRST + GAP * gate.row > gate.x + WIDE * 0.4:
            self.row_goes(gate, gate.row)
            gate.row -= 1
        if gate.row < 0 and self.sx(gate.x) < -90:
            self.gates.remove(gate)
            for part in gate.parts:
                part.remove()

    def tells(self, gate):
        """Right away one word about what was off, so he knows why some of them get snow on their heads."""
        need, far = gate.need, self.far()
        fine = self.did(gate.x - far, gate.x + far, need)
        self.tries_left[need] -= 1
        self.knows[need] = self.knows[need] or fine or self.tries_left[need] < 1
        self.waited = 0
        if fine:
            return
        late, early, was = True, True, None
        for spot, pose in self.track:
            if pose == need and spot < gate.x + far:
                was = spot
                late = spot > gate.x - far
                early = False
            elif was is not None and pose != need and gate.x - far < spot < gate.x + far:
                early = True
        if was is None:
            word = "Nobody ducked" if need == DUCK else "Paddles weren't up"
        elif late and early:
            word = "Hold it longer"
        elif late:
            word = "Too late"
        else:
            word = "Up too early" if need == DUCK else "Down too early"
        self.float(word, (self.boat.x + DRUM, 98), "bad")

    def row_goes(self, gate, n):
        """The further back a row sits, the later it ducks and the sooner it comes up again."""
        room = WIDE - 10 + self.sloppy * (9 - n)
        if self.did(gate.x - room, gate.x + room, gate.need):
            gate.through += 1
            self.score += 2
            self.heads += 2 if gate.need == DUCK else 0
            if gate.through == 10:
                self.fast += 40
                self.sound("wave")
                self.float("All twenty! +20", (self.boat.x + 200, 112), "good")
        else:
            for one in self.boat.all:
                if one.n == n:
                    one.tilt = random.choice((-20, 18))
                    self.after(0.5, setattr, one, "tilt", 0)
            self.sound("bonks")
            self.burst("stars", (self.boat.x + FIRST + GAP * n, 180), 2)
            if gate.need == DUCK:
                self.boat.snow_on(n)
        if n == 0 and 0 < gate.through < 10:
            self.float("%d of 20 +%d" % (2 * gate.through, 2 * gate.through), (self.boat.x + 200, 112))
        if n == 0 and gate.through < 5:
            self.fast *= 0.75
            self.flow = max(0, self.flow - 3)

    def did(self, x, to, need):
        """If he was in that pose all the way from x to there."""
        if self.track[0][0] > x:
            return False
        now = 0
        for i, (spot, pose) in enumerate(self.track):
            if spot <= x:
                now = pose
            elif spot < to and pose != need:
                return False
            elif spot < to and now != need:
                return False
        return now == need

    # ---- the drum

    def press(self, key):
        if self.moves_on and key in ("left", "right", "up", "down", "space"):
            return self.moves_all(key)
        if key == "space":
            self.hit()

    def click(self, x, y, thing):
        self.with_mouse = True
        if self.moves_on:
            return self.moves_all("up" if y < 110 else "down" if y > 236 else "left" if x < 210 else "right" if x > 430 else "space")
        self.hit()

    def hit(self):
        """They need a moment until their paddles are in front again, and whoever drums faster than that gets a mess."""
        since = self.time - self.last
        if self.last_hit:
            self.last_hit = False
            return
        if self.pose or since < 0.09 or self.part in ("gate", "bay") or self.asks in (DUCK, UP, 0):
            return
        self.last, boat = self.time, self.boat
        self.hits += 1
        boat.swing = 1
        self.tries("drum")
        self.drum("bass-drum", 1)
        if self.part == "sprint":
            boat.beat = 0.3
            boat.stroke()
            self.fast = min(560, self.fast + 58)
            if self.hits % 3 == 0:
                self.burst("drops", (boat.x + 480, 258), 6)
        elif since < self.ready * 0.62:
            self.flow = max(0, self.flow - 4)
            self.fast += 12 if since > self.ready * 0.4 else -10                  # a bit early still helps a bit, drumming like crazy only gets the paddles tangled
            self.sound("clack")
            self.strokes = min(self.strokes, 4)
            if self.time - self.fast_told > 2.5:
                self.fast_told = self.time
                self.float("Too fast", (boat.x + DRUM, 98), "bad")
            for one in boat.all:
                one.late = random.uniform(0, 0.4)
                one.tilt = random.choice((-18, -9, 10, 18))
                self.after(0.6, setattr, one, "tilt", 0)
        else:
            self.flow = min(10, self.flow + 1) if since < 3 else 1
            self.strokes += 1
            boat.beat = self.ready
            boat.stroke()
            self.sound("stroke")
            self.fast += 72 + 14 * self.flow
            self.ready = max(0.52, self.ready - 0.004)
            self.burst("drops", (boat.x + 480, 258), 1 + self.flow // 2)

    def tries(self, what):
        """For the kids who watch: every move counts that isn't the one he just did."""
        if self.funny and (not self.tried or self.tried[-1] != what):
            self.tried.append(what)
            self.score += 4
            self.float("+4", (self.kids[0].x - 34, 112), "good")
            self.sound("pop")
            for kid in self.kids:
                self.after(0.25, kid.hop, 16)

    # ---- every step

    def sx(self, x):
        return x - self.way + self.bx

    def update(self, dt):
        boat = self.boat
        if self.arrows[1]:
            self.with_mouse = False
        elif self.mouse_moved:
            self.with_mouse = True
        pose = UP if self.arrows[1] < 0 else DUCK if self.arrows[1] > 0 else 0
        if self.with_mouse and self.mouse:
            pose = UP if self.mouse[1] < 134 else DUCK if self.mouse[1] > 208 else 0
        # nobody can hold a paddle up or his head down for long, so staying there doesn't help
        self.asked, self.asked_for = pose, self.asked_for + dt if pose == self.asked else 0
        if self.asked_for > 3 and self.asks is None or self.standing or self.part == "bay":
            pose = 0
        self.posed += dt
        if pose != self.pose:
            self.pose, self.posed = pose, 0
            self.track.append((self.way + DRUM, pose))
            self.echoes.append((self.time, pose))
            self.echoes = self.echoes[-12:]
            if pose:
                self.tries("duck" if pose == DUCK else "up")
                self.sound("whoosh")
        # what's behind the last row doesn't matter to anybody any more
        while len(self.track) > 1 and self.track[1][0] < self.way - 60:
            self.track.pop(0)
        self.adds_gates()
        for gate in list(self.gates):
            self.passes(gate)
        self.fast = max(self.fast * max(0, 1 - (0.25 if self.pose else 0.8) * dt), 120 if self.part != "quay" else 0)
        self.waits_for_him(dt)
        if self.part == "bay":
            self.fast = 190 if not self.arrived else 0
        self.way += self.fast * dt
        want = 8 - clamp((self.fast - 130) * 0.36, 0, 84) if self.part != "bay" else 26
        self.slid += (want - self.slid) * min(1, 1.6 * dt)
        self.bx = boat.x = int(self.slid)
        self.boat_moves(dt)
        self.looks(dt)
        self.says_it()
        self.shows_key()

    def does(self, off, n=0):
        """What somebody does who sits there: at the beginning a moment after him, and later at the spot where he did it."""
        now = 0
        if self.arrived:                                # they all sit up and look
            return 0
        if self.part == "quay" or self.funny or self.part == "gate":
            at = self.time - (DRUM - off) / 520
            for t, pose in self.echoes:
                if t > at:
                    break
                now = pose
            return now
        then, room = 0, self.sloppy * n
        for spot, pose in self.track:
            if spot <= self.way + off - room:
                now = pose
            if spot <= self.way + off + room:
                then = pose
        return now if now == then else 0

    def boat_moves(self, dt):
        boat, k = self.boat, min(1, 14 * dt)
        boat.rise = 1 if self.fast > 330 else 0
        boat.swing = max(0, boat.swing - 5 * dt)
        boat.wave.scale, boat.wave.alpha = clamp(self.fast / 230, 0.3, 1.5), clamp((self.fast - 40) / 80, 0, 1)
        boat.duck += ((self.pose == DUCK) - boat.duck) * k
        boat.arms += ((self.pose == UP) - boat.arms) * k
        for one in boat.all:
            does = self.does(one.off, 9 - one.n)
            one.low += ((does == DUCK) - one.low) * k
            one.arms += ((does == UP) - one.arms) * k
            if abs(one.low) < 0.01:
                one.low = 0
            if abs(one.arms) < 0.01:
                one.arms = 0
        # the dragon gets there first, so whoever watches it knows what comes
        nose, low, high = self.way + HEAD + 74, self.part == "gate" and self.way + HEAD - 80 < (self.gate_x or 0), False
        for gate in self.gates:
            if nose > gate.x - WIDE - 26 and self.way + HEAD - 6 < gate.x + WIDE:
                low, high = low or gate.need == DUCK, high or gate.need == UP
        if self.standing:                              # it does what he does too
            high = self.nods if self.time - self.nodded < 0.55 else 0
            low, high = max(0, -high) * 0.3, max(0, high)
        boat.dive += (low - boat.dive) * min(1, 11 * dt)
        boat.yawn += (high - boat.yawn) * min(1, 9 * dt)
        boat.low_tail += ((self.does(44) == DUCK) - boat.low_tail) * k
        boat.step(dt)
        if self.rival:
            self.next_to_us(dt, k)

    def next_to_us(self, dt, k):
        """Twenty more who look over at Thor and do what he does, and a moment later the bridge gets to them."""
        boat = self.rival
        # it stays half a boat behind, so its head never gets close to ours. the slower he drums, the more it catches up
        want = -184 - clamp((self.fast - 200) * 0.3, 0, 70) if self.copy else -900
        self.behind += clamp((want - self.behind) * 1.4, -230, 170) * dt
        boat.x = int(self.bx + self.behind)
        for one in boat.all:
            one.low += ((self.copy and self.pose == DUCK) - one.low) * k * 0.6
            one.arms += ((self.copy and self.pose == UP) - one.arms) * k * 0.6
        if self.time - self.last < dt * 1.5:
            boat.beat = self.boat.beat
            boat.stroke(0.12)
        for gate in self.gates:
            # nobody over there ducks for the right bridge, because they do it when he does it
            if gate.need == DUCK and self.behind > -300:
                for one in boat.all:
                    if abs(self.sx(gate.x) - boat.x - one.off) < 6 and one.low < 0.5 and not one.tilt:
                        one.tilt = random.choice((-16, 16))
                        self.after(0.45, setattr, one, "tilt", 0)
                        self.burst("dust", (boat.x + one.off, 146), 1)
        boat.step(dt)
        if boat.x < -640 and not self.copy:
            boat.remove()
            self.rival = None

    def looks(self, dt):
        """What goes by: the town half as fast as the bridges, and the snow close to us faster."""
        way, time = self.way, self.time
        night = clamp((time - 18) / 45, 0, 1)
        self.boat.snow = "#d9d2e2" if night > 0.4 else "#ecd8e0" if night > 0.1 else "#ffdfe0"
        for i, one in enumerate(self.town):
            one.x, one.z = round(slides_by(way * 0.5, i % 2) - 24), one.y + 42
            if i > 1:
                one.alpha = night
        for i, one in enumerate(self.snows):
            one.z = 178 - ((time * (26 if i < 2 else 44) + 384 * (i % 2)) % 768 - 40)
            one.x = 320 + 14 * math.sin(time * 0.5 + i)
        for i, one in enumerate(self.front):
            one.x, one.z = round((i * 330 + 90 - way * 1.35) % 990 - 120), 340 - 319
            if not self.golden and (one.x < -60 or one.x > 700):
                one.tint = "#a9b6d8" if night > 0.4 else "#c0a4bc" if night > 0.1 else "#d8a0a4"
        # the faster they are, the longer the water next to the boat gets
        seen = clamp((self.fast - 180) / 260, 0, 0.8) if self.part != "bay" else 0
        for i, one in enumerate(self.streaks):
            if seen or one.alpha:
                x, y = round((i * 137 - way * (1.1 + 0.07 * i)) % 780 - 100), 264 + 6 * (i * 5 % 6)
                one.points, one.alpha = [(x, y), (x + round(self.fast * 0.17), y)], round(seen, 2)
        if self.bus:
            x = 128 - way * 0.5
            self.bus.x, self.bus.z = x + (random.choice((-1, 1)) if time < 1.4 else 0), 8 - 172
            for i, one in enumerate(self.drifts):
                one.x, one.z = x - 44 + 92 * i, 9 - 181 - 5 * i
            if x < -150:
                for one in [self.bus] + self.drifts:
                    one.remove()
                self.bus = None
        for gate in self.gates:
            x = round(self.sx(gate.x))
            back, front = gate.parts[:2]
            if gate.need == DUCK:
                back.x, back.z, front.x, front.z = x, 190 - 200, x, 302 - 291
            else:
                back.x, back.z, front.x, front.z = x, 303 - 306, x + 12, 303 - 276
        for i, kid in enumerate(self.kids):
            # up on the snow, over everybody's heads and left of the dragon's horns
            to = self.bx + 250 + 40 * i if self.part == "town" and not self.rival else -90 - 40 * i
            kid.x += clamp((to - kid.x) * 2, -190, 400) * dt
            kid.picture = "little%d_%d" % (i, int(time * 13 + 3 * i) % 8)
        if self.gate_x is not None:
            self.gate_looks(dt)

    def gate_looks(self, dt):
        """Left of the tower is the town and right of it the bay, so it comes in like through a door."""
        x = round(self.sx(self.gate_x))
        if self.door:
            self.tower.x, self.tower.z = x, 176 - 214
        for i, one in enumerate(self.door):
            one.x, one.z = x + 4, one.y - ((46 if i else 34) + 192 * self.gate_down)
        if not self.bay:
            self.bay = Actor("bay_dark", 0, 20, joint="top", shadow=False)
            self.gold = Actor("bay_gold", 0, 20.05, joint="top", shadow=False, alpha=0)
            self.firs = Actor("bay_firs", 0, 20.1, joint="top", shadow=False, alpha=0)
            self.falls = Actor("bay_falls", 0, 20.2, joint="top", shadow=False, alpha=0)
            self.shine = [Actor(name, 0, 19.5 + 0.1 * i, joint="top", shadow=False, alpha=0) for i, name in enumerate(("bay_shine", "bay_shine2"))]
            self.waters = [Actor(name, 0, 19 + 0.1 * i, joint="top", shadow=False, alpha=1 - i) for i, name in enumerate(("bay_water", "bay_water2"))]
            self.blaze = [Actor(name, 0, 19.7 + 0.1 * i, joint="top", shadow=False, alpha=0) for i, name in enumerate(("bay_blaze", "bay_blaze2"))]
        left = max(-24, x + 6)
        self.bay.x, self.bay.z = left + 344, 20 + 42
        self.firs.x, self.firs.z, self.falls.x, self.falls.z = left + 344, 20.1 + 42, left + 344, 20.2 + 42 - self.slides
        self.gold.x, self.gold.z = left + 344, 20.05 + 42
        for one in self.waters + self.shine + self.blaze:
            one.x, one.z = left + 344, one.y - 200
        if left == -24 and x < -200 and not self.arrived:
            self.arrived = True
            for one in self.town + [self.tower] + self.door + self.streaks:           # nobody sees them again
                one.remove()
            self.town, self.door, self.streaks = [], [], []
            for one in self.snows[:2]:
                one.alpha = 0
        light = 0
        for row in self.rows:
            row.step(self.time, left, dt)
            light += row.light
        # their lights lie in the black water too, and every beat of the drum runs through it
        self.beat = max(0, self.beat - 1.6 * dt)
        # with everybody who comes along it gets a bit warmer, and at the very end all of it is gold
        self.warm = min(1, self.warm + 2.6 * dt) if self.slides else 0
        self.gold.alpha = round(max(self.warm, 0.34 * clamp((light / len(ROWS) - 0.3) / 0.7, 0, 1)), 2)
        bright, turn = clamp(light / len(ROWS) * 0.85 + 0.5 * self.beat, 0, 1), 0.5 + 0.5 * math.sin(self.time * 2.4)
        self.waters[1].alpha = round(turn, 2)
        soft = bright * (1 - self.warm)             # the golden water has stripes of its own
        self.shine[0].alpha, self.shine[1].alpha = round(soft * (1 - turn), 2), round(soft * turn, 2)
        self.blaze[0].alpha, self.blaze[1].alpha = round(self.warm * (1 - turn), 2), round(self.warm * turn, 2)
        if self.warm and not self.golden:               # the light is on all of them now
            self.golden = True
            for one in self.crew + [self.thor]:
                one.tint = "#ffe6c0"
            for one in (self.boat.hull, self.boat.head, self.boat.tail):
                one.tint = "#fff0d6"
            for one in self.front:
                one.tint = "#e8b070"
        if self.sign_now:
            self.sign_now.alpha = clamp(2 - (self.time - self.sign_now.born) * 1.3, 0, 1)
        if self.crew and self.moves_on and self.time - self.shown > 0.75:
            self.shown = self.time + 99
            self.thor.picture = "me_srest"
            for one in self.crew:
                self.shows(one, "rest")

    def demo(self):
        yield 0.6
        self.part, self.gates_on, self.next_at, self.fast = "town", True, DRUM + 700, 200
        while True:
            soon = [g for g in self.gates if g.fine is None and g.x - WIDE - self.way - DRUM < self.fast * 0.22]
            if soon:
                need, gone = soon[0], self.fast
                yield self.hold("down" if need.need == DUCK else "up", (need.x + WIDE - self.way - DRUM) / max(80, gone) + 0.12)
            elif self.time - self.last > self.ready:
                yield self.tap("space")
            yield 0.03
