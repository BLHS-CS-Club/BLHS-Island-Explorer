"""Year 3, Biotechnology: somebody ate the fish and left one hair. He copies its DNA by running on it, and finds out who it was.

The DNA is a ladder of 48 columns. self.col is the column under his feet, and it goes by the clock, so every copy has its own speed.
"""
import math
import random

from minigame import Actor, Box, KeyPlate, Words, clamp, people, pictures, shuffled
from top import Top

OPPOSITE = {"left": "right", "right": "left", "up": "down", "down": "up"}
LETTERS = {"left": "A", "right": "T", "up": "C", "down": "G"}         # they're painted on the blocks, green, red, blue and yellow like in a real lab
LESSON = (2, 3, 5, 6)                                               # the four holes that wait for him, and with them he has had every letter
WAYS = ("left", "right", "up", "down")
# the half that's there: a letter, and how many columns it takes
STRAND = "A C A C A T G T A*3 T A A T*3 A C T T*3 A A C A C A T G T A*3 T A A T*3 A T T A*4".split()
# where the spots of a leopard are on his face, and the last thing the lamp finds. run_parts.py says where they are
SPOTS = ((240, 44), (267, 38), (268, 52), (301, 52), (328, 43), (245, 66), (267, 75), (302, 75), (323, 65), (223, 71), (212, 87), (270, 94), (299, 94), (360, 87),
         (349, 71), (197, 120), (215, 155), (199, 174), (214, 202), (374, 120), (357, 156), (372, 174), (339, 177), (241, 260), (229, 278), (331, 260), (342, 278))
FISH = (324, 238)
TANK = 392                                                          # the middle of the big tank
KINDS = {1: "one", 2: "two", 4: "four"}                             # how big the spirals in it are, and from eight on they're only threads
STRIKES = ((20,), (8, 32), (8, 20, 44), (8, 20, 32, 44))            # in these columns there's lightning
WIDE, HERE, STEP, BACK = 62.5, 252, 212, 0.27                       # a column, where he runs, how high his feet are, how tight the spiral is
# the same ladder four times, a little faster every time, so he knows it by heart in the end. in the last one only the quick parts keep half of their blocks
# late is how many seconds beside it still counts, and with helps the answer hangs in the first so many holes. whoever steps into one sees it again for the next three
COPIES = ({"beat": 0.44, "late": 0.34, "helps": 99, "holes": "bars"}, {"beat": 0.37, "late": 0.3, "helps": 5, "holes": "even"},
          {"beat": 0.33, "late": 0.25, "helps": 1, "holes": "even", "cuts": (2, 8, 20, 26, 38, 44)}, {"beat": 0.3, "late": 0.2, "helps": 0, "holes": "runs"})
QUICK = (1, 3, 5, 7, 25, 27, 29, 31)
LAG = 0.05                                                          # the picture and the keys are that late, so he gets it for free
LANES = [116, 201, 280, 364, 447, 532]                              # the six open pockets in the painting, run_parts.py says where they are
TOP, EDGE = 74, 212                                                 # where the pieces start in the jelly, and where they fall out
SUSPECTS = ("house_cat", "gull-standing", "cook", "small_robot")
RUNS = ["thor-run-%d" % i for i in range(9)] + ["thor-crouch-%d" % i for i in range(6)] + ["thor-leap-%d" % i for i in range(5)] \
    + ["thor-long-%d" % i for i in range(12)] + ["thor-high-%d" % i for i in range(16)] + ["thor-win-%d" % i for i in range(12)]
people("cook")
pictures("runner.png", 96, 88, RUNS, whole=True)
pictures("rungs.png", 24, 104, ["rung-%s-%d" % (way, i) for way in WAYS for i in range(12)], whole=True)
pictures("halves.png", 24, 104, ["%s-%s" % (part, way) for way in WAYS for part in ("top", "low")], whole=True)
pictures("twist_one.png", 148, 75, ["one-%d" % i for i in range(16)], whole=True)
pictures("twist_two.png", 111, 56, ["two-%d" % i for i in range(16)], whole=True)
pictures("twist_four.png", 109, 48, ["four-%d" % i for i in range(16)], whole=True)
pictures("little.png", 57, 27, ["little-%d" % i for i in range(12)], whole=True)
pictures("tank_rays.png", 237, 110, "tank_rays", whole=True)
pictures("tank_glass.png", 237, 110, "tank_glass", whole=True)
pictures("panes.png", 92, 144, ["%s-%d" % (pane, i) for pane in ("pane-left", "pane-middle", "pane-right") for i in range(9)], whole=True)
pictures("flames.png", 24, 40, ["%s-%d" % (fire, i) for fire in ("fire", "candle") for i in range(4)], whole=True)
pictures("thor_big.png", 384, 320, "thor_big", whole=True)
pictures("thor_eyes.png", 160, 44, "eyes-ahead eyes-aside eyes-shut", whole=True)
pictures("fish_tail.png", 60, 52, "fish_tail", whole=True)
pictures("hair_lit.png", 44, 34, "hair_lit", whole=True)
pictures("thor_spots.png", 32, 32, ["spot-%d" % i for i in range(len(SPOTS))], whole=True)
pictures("lab_boils.png", 688, 384, "lab_boils", whole=True)
pictures("bands.png", 64, 22, ["%s-%d" % (kind, i) for kind in ("band", "gold") for i in range(4)], whole=True)
pictures("glass.png", 40, 40, "glass-left glass-right glass-up glass-down glass-gold glass-clear glass-broken", whole=True)


def far_off(x, y):
    """how far that is, straight across. the browser's Python has no hypot"""
    return math.sqrt(x * x + y * y)


def the_strand():
    """every column of the ladder: its letter, or None where the last one goes on"""
    row = []
    for text in STRAND:
        letter, long = (text.split("*") + ["1"])[:2]
        row += [letter] + [None] * (int(long) - 1)
    return row


class Run(Top):
    title = "Who Ate the Fish?"
    how = "Run on the DNA. One half is missing, so press the opposite arrow before you step in the hole."
    controls = [("arrows", "the opposite arrow, and the lamp"), ("space", "cut the gold ones")]
    sounds_like = "class"
    scene = "lab"
    goals = (650, 1500, 3300)
    darkness = 0.5

    def start(self):
        self.strand = the_strand()
        # every new game some letters may be swapped, so it stays new
        over = random.random() < 0.5, random.random() < 0.5
        self.ways = {}
        for way, letter in LETTERS.items():
            swap = over[0] if way in ("left", "right") else over[1]
            self.ways[letter] = OPPOSITE[way] if swap else way
        self.col, self.mode, self.copy = -7, "wait", 0
        self.long, self.began = None, 0        # how many seconds one column takes, and when this copy started
        self.hot = Actor("lab_hot", 320, 342, layer="floor", shadow=False, alpha=0)
        self.columns, self.rungs, self.spares, self.twists = {}, [], [], []
        self.misses, self.helps, self.sinks, self.hangs, self.jumps = 0, 0, 0, 0, 0
        self.lights = [Actor(None, x, y, shines=far, shadow=False) for x, y, far in ((6, 204, 110), (224, 204, 120), (556, 160, 90), (391, 104, 260), (HERE, 190, 130), (470, 250, 170))]
        self.alive = [Actor("pane-%s-0" % name, x, 166, shadow=False) for name, x in (("left", 26), ("middle", 182), ("right", 650))]
        self.fires = [Actor("fire-0", 5, 219, shadow=False), Actor("candle-0", 224, 217, shadow=False)]
        self.rays, self.glow = Actor("tank_rays", TANK, 52, joint="top", shadow=False, alpha=0.3), 0
        self.pane = Actor("tank_glass", TANK, 163, shadow=False)
        self.alive += self.fires + [self.rays, self.pane, Actor(None, 182, 120, shines=0)]
        self.struck, self.bright = None, 0
        self.crowd_ = []
        for i, name in enumerate(SUSPECTS):
            who = Actor(name, 348 + i * 68, 220, shadow=False)
            who.home, who.shift = who.y, i * 0.7
            self.crowd_.append(who)
        self.hero = Actor("thor-run-0", HERE, STEP, shadow=False, layer="air")
        self.right_now, self.exact, self.all_right = 0, 0, 0
        self.heat, self.power_, self.strip = 0, 0, None
        self.spots, self.light = [], None
        self.frame = Box(HERE, STEP + 84, 46, 88, None, line="#ffd778", alpha=0)
        self.tip = KeyPlate(None, "", self.hero)
        self.why, self.why_till = Words("", 150, 196, size=2, plate=True, color="#ffb49a", layer="air", alpha=0), 0
        self.easy = 0
        self.lay(-7, 48, set())

    # ---- the room ----

    def room_lives(self, dt):
        """Rain runs down the windows, the two fires flicker, and the tank gets brighter with every hole he fills."""
        hot = self.hot.alpha if self.mode == "heat" else 0
        self.bright = max(0, self.bright - dt)
        flash = 0.3 < self.bright or 0.05 < self.bright < 0.2
        for pane, name in zip(self.alive[:3], ("left", "middle", "right")):
            pane.picture = "pane-%s-%d" % (name, 8 if flash else int(self.time * 15) % 8)
            pane.alpha = (1 if flash else 0.8) * (1 - hot)
        self.alive[-1].shines = 230 if flash else 0
        for i, (fire, name) in enumerate(zip(self.fires, ("fire", "candle"))):
            fire.picture = "%s-%d" % (name, (int(self.time * 9) * 3 + i) % 4)
        for light, far, i in zip(self.lights, (110, 120), (0, 1)):
            light.shines = far + 7 * math.sin(self.time * 11 + i * 2) + 5 * math.sin(self.time * 27 + i)
        self.glow = max(0, self.glow - dt * 1.7)
        self.rays.alpha = (0.3 + 0.12 * math.sin(self.time * 0.9) + (0.58 if len(self.twists) < 8 else 0.3) * self.glow) * (1 - hot) if self.mode != "dark" else 0
        self.pane.alpha = 1 - hot

    def strikes(self):
        """Lightning, and a moment later the thunder."""
        self.bright = 0.4
        self.after(0.35, self.sound, "thunder")

    def air_goes_up(self):
        """Small bubbles rise in the tank, and when it's hot they are many."""
        while self.mode in ("wait", "learn", "copy", "heat"):
            x, long = TANK + random.randint(-104, 104), random.uniform(1.8, 2.8)
            it = Actor("bubble_pale", x, 152, joint="middle", shadow=False, alpha=0.8, scale=random.choice((0.5, 0.7, 1)))
            it.glide(x + random.randint(-7, 7), 64, long * (0.5 if self.mode == "heat" else 1))
            self.after(long * (0.5 if self.mode == "heat" else 1), it.remove)
            yield 0.05 if self.mode == "heat" else 0.42

    def places(self, many):
        """Where they swim in the tank: one in the middle, two next to each other, then a square, and from eight on four in a row."""
        if many < 8:
            across, wide, first, down, low = 1 if many == 1 else 2, 112, {1: 108, 2: 108, 4: 83}[many], 49, {1: 37, 2: 28, 4: 24}[many]
        else:
            across, wide, first, down, low = 4, 56, 84 if many == 8 else 71, 48 if many == 8 else 24, 13
        return [(TANK + (i % across - (across - 1) / 2) * wide, first + i // across * down + low) for i in range(many)]

    def turns(self):
        """They turn, and they float up and down a little."""
        for i, twist in enumerate(self.twists):
            which = KINDS.get(len(self.twists), "little")
            twist.picture = "%s-%d" % (which, int(self.time * (8 if which != "little" else 10) + i * 5) % (12 if which == "little" else 16))
            twist.z = 2 + 2 * math.sin(self.time * 1.5 + i * 2.1)

    # ---- the ladder ----

    def way_of(self, i):
        """which key the hole in this column wants"""
        return self.ways[self.strand[i]]

    def lay(self, first, last, holes, cuts=()):
        """A new ladder. Below every hole is a block with an arrow, and the other half is missing."""
        for i in list(self.columns):
            self.takes(i)
        self.first, self.last, self.holes, self.cuts = first, last, set(holes), set(cuts)
        self.last_hole = first - 9
        self.done, self.shown = {}, set()                           # shown are the holes with the answer in them

    def spare(self):
        it = self.spares.pop() if self.spares else Actor(None, -99, 0, shadow=False)
        it.alpha, it.angle, it.z, it.scale, it.tint, it.layer = 1, 0, 0, 1, None, None
        return it

    def takes(self, i):
        for it in self.columns.pop(i):
            if it:
                it.alpha, it.x = 0, -99
                self.spares.append(it)

    def puts(self, i):
        """The column comes into the picture."""
        low, top = self.spare(), None
        if i in self.holes:
            # whoever has just stepped into two of them gets more room between the next ones
            if self.easy > 0 and self.long and (i - self.last_hole) * self.long < 0.95:
                self.holes.discard(i)
                self.cuts.discard(i)
            else:
                self.easy, self.last_hole = self.easy - 1, i
        if i in self.cuts:
            low.picture = "glass-clear"
            top = self.spare()
            top.picture = "glass-gold"
        elif i in self.holes:
            low.picture = "glass-" + OPPOSITE[self.way_of(i)]
        else:
            low.picture = "glass-clear"
            top = self.spare()
            top.picture = "glass-clear"
        self.columns[i] = [low, top]

    def moves_ladder(self):
        first = max(self.first, int(math.ceil(self.col - 0.5)))
        last = min(self.last - 1, int(self.col + (662 - HERE) / WIDE))
        for i in list(self.columns):
            if i < first or i > last:
                self.takes(i)
        for i in range(first, last + 1):
            if i not in self.columns:
                self.puts(i)
            low, top = self.columns[i]
            x = HERE + (i - self.col) * WIDE
            low.x, low.y = x, STEP + 82
            if top:
                top.x, top.y = x, STEP + 41
            elif self.helps > 0 and i in self.holes and i not in self.done:
                ghost = self.spare()
                ghost.picture = "glass-" + self.way_of(i)
                self.columns[i][1] = ghost
                ghost.x, ghost.y = x, STEP + 41
                self.shown.add(i)
            if i in self.shown:
                # the answer blinks and is the bright one of the two, until it sits
                waits = i not in self.done
                low.tint = "#77779a" if waits else None
                if waits:
                    self.columns[i][1].alpha = 0.75 + 0.2 * math.sin(self.time * 9)
        # behind him it's pushed together and winds itself up
        far = 0
        for n in range(14):
            i = int(math.ceil(self.col - 0.5)) - 1 - n
            if len(self.rungs) <= n:
                self.rungs.append(Actor(None, -99, 0, shadow=False))
            it = self.rungs[n]
            if i < self.first or self.mode == "heat":
                it.alpha = 0
                continue
            back = self.col - i
            x = HERE - back * WIDE * BACK - 12
            turn = (back - 0.5) * 0.62
            bad = self.done.get(i) in ("wrong", "missed")
            way = OPPOSITE[self.way_of(i)] if i >= 0 and self.strand[i % 48] else WAYS[i % 4]
            it.picture = "rung-%s-%d" % (way, int(turn / 6.2832 * 12 + 0.5) % 12)
            it.alpha, it.x, it.y = 0.35 if bad else 1, x, STEP + 94

    def next_key(self):
        """The key of the next hole hangs over his head: pale when it's coming, bright as long as it counts."""
        if self.mode == "learn" and self.wants is not None and self.wants not in self.done:
            self.tip.show(self.way_of(self.wants), "Fill")
            return
        soon = [i for i in self.holes | self.cuts if i not in self.done and i > self.col - 2] if self.mode == "copy" and self.hangs <= 0 else []
        i = min(soon) if soon else None
        into = (i - self.col) * self.long if soon else 9
        if into > 1.3 or i not in self.cuts and i not in self.shown:
            self.tip.show()
        elif i in self.cuts:
            self.tip.show("space", "Cut", now=into < self.late)
        else:
            self.tip.show(self.way_of(i), "Fill", now=into < self.late)

    # ---- Thor on it ----

    def runs(self, dt):
        hero = self.hero
        if self.mode in ("wait", "heat"):
            return
        self.sinks = max(0, self.sinks - dt * 3.4)
        if self.hangs > 0:
            hero.picture, hero.y, hero.z = "thor-long-3", STEP + 46, 0
            return
        if self.jumps > 0:
            self.jumps = max(0, self.jumps - dt / 0.42)
            hero.picture = "thor-leap-%d" % int(clamp((1 - self.jumps) * 5, 0, 4))
            hero.y, hero.z = STEP + 4, 46 * math.sin(math.pi * self.jumps)
            return
        if self.sinks > 0.45:
            hero.picture = "thor-long-2"
        else:
            hero.picture = "thor-run-%d" % (int(self.col * 4.5) % 9)
        hero.y, hero.z = STEP + 4 + 18 * self.sinks, 0

    def update(self, dt):
        if self.mode in ("copy", "learn", "wait", "heat"):
            if self.mode == "copy" and self.long:
                self.col = (self.time - self.began) / self.long - 4
                strike = (self.copy, int(self.col))
                if strike[1] in STRIKES[self.copy] and strike != self.struck:
                    self.struck = strike
                    self.strikes()
                self.looks_down()
            self.moves_ladder()
            self.runs(dt)
            self.next_key()
            if self.time > self.why_till:
                self.why.alpha = 0
        elif self.mode == "gel":
            self.runs_down(dt)
        elif self.mode == "who":
            self.pulls(dt)
        elif self.mode == "lamp":
            self.shines_on(dt)
        if self.uprights:
            self.behind_him()
        self.turns()
        if self.alive:
            self.room_lives(dt)
        beat = self.col if self.mode == "copy" else self.time * 2.4
        for who in self.crowd_:
            who.z = 5 * abs(math.sin((beat / 3 + who.shift) * math.pi))

    def looks_down(self):
        """Every hole he runs past without a block is a step into nothing."""
        for i in range(max(0, int(self.col) - 1), min(48, int(self.col) + 2)):
            if i in self.holes and i not in self.done and (self.col - i) * self.long > self.late + LAG:
                self.done[i] = "missed"
                if self.hangs <= 0:
                    self.says_why("Too late" if i != self.too_soon else "Too early")
                    self.steps_in()

    too_soon, slips = None, 0

    def says_why(self, text):
        """What was wrong, next to him on the dark wall where he can read it."""
        self.why.text, self.why.alpha, self.why_till = text, 1, self.time + 0.9

    def steps_in(self):
        self.sinks, self.misses, self.all_right = 1, self.misses + 1, 0
        self.streak = 0
        self.sound("plop")
        self.helps = max(self.helps, 3)
        if self.misses >= 2:
            self.easy = max(self.easy, 10)
        if self.misses >= 4:
            self.misses = 0
            self.run(self.falls_through())

    def falls_through(self):
        """Four in a row and he hangs there by his hands. The ladder goes on, and so does he."""
        self.hangs = 1
        self.sound("crate")
        self.shake(5)
        for who in self.crowd_[:1]:
            who.say("Hm.", 1.2)
        yield 0.7
        self.hangs = 0
        self.hero.hop(20)

    mutated = False

    def fills(self, way):
        """A key. If a hole is under him it counts, and only the first key does."""
        if self.hangs > 0:
            return
        now = self.col - LAG / self.long
        near = [i for i in self.holes if i not in self.done and abs(i - now) * self.long < self.late]
        if not near:
            soon = [i for i in self.holes if i not in self.done and 0 < (i - now) * self.long < self.late + 0.3]
            if soon:
                self.too_soon = min(soon)
            return
        i = min(near, key=lambda n: abs(n - now))
        wanted = "space" if i in self.cuts else self.way_of(i)
        if way != wanted:
            self.done[i] = "wrong"
            self.slams(i, "glass-broken")
            self.says_why("Press Space" if wanted == "space" else "The opposite!" if way == OPPOSITE[wanted] else "Wrong key")
            self.steps_in()
            self.slips += 1
            self.bad(minus=10 if self.slips > 2 else 0)             # a row of wrong keys costs something, so nobody gets a star by hitting everything
            self.sound("wrong")
            if not self.mutated:
                self.mutated = True
                self.news("A mistake in a copy is a mutation", 2.6)
            return
        off = abs(i - now) * self.long
        self.done[i] = "right"
        self.misses, self.slips, self.all_right = 0, 0, self.all_right + 1
        if self.all_right >= 5:
            self.easy = 0                                           # he's got it, so he gets every hole again
        if self.helps > 0:
            self.helps -= 1
        self.sound("block")
        spot = (HERE + (i - self.col) * WIDE, STEP + 6)
        self.glow = 1
        if i in self.cuts:
            self.snips(i, spot)
            return
        self.slams(i, "glass-" + way)
        if off < 0.19:
            self.wins(spot, 15 if off < 0.07 else 10)
        else:
            self.wins(spot, 5)
            self.says_why("A bit early" if i > now else "A bit late")
        self.burst("sparks", spot, 6 if off < 0.07 else 3)

    def wins(self, spot, points):
        """The stars are at the hole, and the number is in front of him, or it lies on him while he runs."""
        won = self.good(None, points)
        self.burst("stars", spot)
        self.float("+%d" % won, (306, 190), "good")

    def slams(self, i, picture):
        """The missing half comes in from below and sits."""
        if i not in self.columns:
            return
        if self.columns[i][1] is None:
            self.columns[i][1] = self.spare()
        it = self.columns[i][1]
        it.picture, it.alpha, it.y, it.x = picture, 1, STEP + 41, HERE + (i - self.col) * WIDE
        it.flash()
        it.pop(1.3)

    def snips(self, i, spot):
        """The golden ones get cut: he jumps, and the piece behind him comes off."""
        self.jumps = 1
        self.sound("tape")
        self.wins(spot, 20)
        self.burst("stars", spot, 6)
        piece = Actor("four-0", spot[0] - 70, 280, shadow=False)
        self.run(self.floats_up(piece))

    def floats_up(self, piece):
        yield piece.glide(random.randint(330, 450), random.randint(100, 150), 0.9)
        piece.remove()
        self.glow = 1

    # ---- the story ----

    showing = False

    def play(self):
        self.run(self.air_goes_up())
        yield 0.25                                                  # demo() starts after 0.2
        if self.showing:
            return                                                  # behind the start sign only demo() plays
        yield from self.finds_the_hair()
        yield from self.learns_it()
        for number, copy in enumerate(COPIES):
            yield from self.runs_a_copy(number, copy)
        yield from self.gel()
        yield from self.who_was_it()
        yield from self.turns_the_light_on()

    def finds_the_hair(self):
        """One black hair next to the bones. It goes into the machine, and the ladder rolls out of it."""
        self.job("Somebody ate the fish. One hair's left")
        hero = self.hero
        hero.picture, hero.x, hero.y = "thor-win-0", 150, 222
        self.col = -14                                              # the ladder only comes out of the machine when the hair is in it
        bones, hair = Actor("bones", 92, 224, shadow=False), Actor("hair_lit", 112, 214, shadow=False, shines=40)
        yield 0.7
        hair.shines = 60
        yield hair.glide(162, 178, 0.7)
        yield 0.5
        self.sound("whoosh")
        yield hair.toss(391, 110, 0.7, high=60)
        hair.remove()
        self.burst("sparks", (391, 100), 10)
        self.sound("switch")
        self.shake(3)
        self.twists = [Actor("one-0", *self.places(1)[0], shadow=False)]
        self.twists[0].flash()
        self.glow = 1
        self.lay(-7, 48, LESSON)
        self.col = -14
        self.mode = "learn"
        while self.col < -3:
            self.col = min(-3, self.col + self.dt * 9)
            if self.col > -8 and hero.x < HERE and hero.picture == "thor-win-0":
                hero.picture = "thor-leap-2"
                hero.toss(HERE, STEP + 4, 0.5, 40)
            yield
        bones.remove()
        hero.x = HERE

    def learns_it(self):
        """The first four holes wait for him, with the key over his head, and he sees which letters go together."""
        self.frame.alpha, self.helps, patient = 0.9, 99, 20
        for i in LESSON:
            while self.col < i - 0.02:
                self.col = min(i, self.col + self.dt / 0.36)
                yield
            self.wants, way = i, self.way_of(i)
            self.job("Press the opposite arrow", "%s always goes with %s" % (("A", "T") if way in ("left", "right") else ("C", "G")))
            yield self.until(lambda: i in self.done, patient)
            if i not in self.done:
                self.teaches(i, self.way_of(i))
                patient = 3
            yield 0.25
        self.wants = None
        while self.col < 11:
            self.col += self.dt / 0.3
            yield

    wants = None

    def teaches(self, i, way):
        if way != self.way_of(i):
            self.sound("wrong")
            self.hero.wiggle()
            self.says_why("The opposite!" if way == OPPOSITE[self.way_of(i)] else "Wrong key")
            return
        self.done[i] = "right"
        self.slams(i, "glass-" + way)
        self.sound("block")
        self.burst("sparks", (HERE, STEP + 6), 6)

    def runs_a_copy(self, number, copy):
        self.copy = number
        starts = [i for i, letter in enumerate(self.strand) if letter]
        holes = [i for i in starts if copy["holes"] == "runs" and i not in QUICK or i % 2 == 0 and copy["holes"] == "even" or i % 3 == 2 and copy["holes"] == "bars"]
        self.lay(-10, 49, holes, copy.get("cuts", ()))
        lost = min(2, self.lost_rounds)
        self.late = copy["late"] + 0.03 * lost
        self.col, self.mode, self.frame.alpha = -4, "copy", 0.9
        self.misses, self.helps = 0, 99 if number < lost + 1 else copy["helps"] + 3 * lost
        if number:
            self.easy = max(self.easy, 5 * lost)
        self.job("Fill holes with the opposite arrow", "%d cop%s" % (2 ** number, "ies" if number else "y"))
        if copy.get("cuts"):
            self.news("Press Space at the gold scissors", 4)
        self.long, self.began = copy["beat"] * (1, 1.07, 1.14)[lost], self.time
        yield self.until(lambda: self.col >= 47.4, 40)
        yield from self.gets_hot(number)

    def gets_hot(self, number):
        """Heat opens the DNA like a zipper. Both halves swim up into the tank, and then there are twice as many."""
        self.mode, self.frame.alpha = "heat", 0
        self.sound("burner")
        self.hero.picture, self.hero.y, self.hero.z = "thor-win-4", STEP + 4, 0
        self.hot.alpha = 1
        many = 2 ** (number + 1)
        self.job("Heat opens the DNA and doubles it", "%d copies" % many)
        spots = self.places(many)
        halves = []
        for rung in self.rungs:
            rung.alpha = 0
            if rung.x < -20:
                continue
            way = rung.picture.split("-")[1]
            for part, up in (("top", -24), ("low", 18)):
                half = Actor("%s-%s" % (part, way), rung.x, rung.y, shadow=False)
                half.glide(rung.x, rung.y + up, 0.22)
                halves.append(half)
            yield 0.03
        yield 0.25
        self.sound("whoosh")
        for i, half in enumerate(halves):
            x, y = spots[i % 2 * (many // 2)]
            half.glide(x + random.randint(-30, 30), y + 40, 0.4)
        for i, (x, y) in enumerate(spots[:len(self.twists)]):
            self.twists[i].glide(x, y, 0.5)
        yield 0.42
        for half in halves:
            half.remove()
        for x, y in spots[len(self.twists):]:
            self.twists.append(Actor("one-0", x, y, shadow=False))
        for twist in self.twists:                                   # now that there are more of them they're smaller, and from eight on they're only threads
            twist.flash()
        self.turns()
        self.glow = 1
        self.burst("sparks", (TANK, 100), 10)
        for step in range(8):
            self.hot.alpha = 0.88 - step * 0.12
            yield 0.05
        self.hot.alpha = 0
        self.darkness = (0.34, 0.26, 0.18, 0.1)[number]

    # ---- the gel: short pieces run farther than long ones ----

    def gel(self):
        """Six lanes in glowing jelly. Power makes the pieces run, and too much of it is no good."""
        self.sound("breaker")
        self.shake(6)
        self.darkness, self.mode = 0.93, "dark"
        for twist in self.twists:                                   # the power is out, and only the copies still glow
            twist.layer = "screen"
        for light in self.lights[2:]:
            light.shines = 0
        self.job("The copies go into a gel", "it sorts the pieces by how long they are")
        self.hero.picture = "thor-win-0"
        yield 1.1
        for thing in self.rungs + self.spares + self.alive + [self.hot]:
            thing.remove()
        for i in list(self.columns):
            for it in self.columns.pop(i):
                if it:
                    it.remove()
        self.rungs, self.alive = [], []
        self.big = Actor("lab_dark", 320, 342, layer="floor", shadow=False)
        self.boils = Actor("lab_boils", 320, 342, layer="floor", shadow=False, alpha=0)
        for light in self.lights[:2]:
            light.shines = 0
        self.lights[-1].x, self.lights[-1].y, self.lights[-1].shines = 324, 170, 400
        self.darkness = 0.14
        his = [1] + sorted(shuffled(range(2, 11))[:4])
        rest = [n for n in range(2, 11) if n not in his]
        self.rows = [his, [his[2]] + rest[:3], rest[:4], [his[1], his[4]] + rest[2:4], [], his]
        self.lines = [[Actor("band-0", x, TOP, joint="middle", shadow=False, alpha=0) for n in row] for x, row in zip(LANES, self.rows)]
        self.close = False
        self.stands = [Actor("hair_lit", LANES[0], 294, shadow=False)] + self.crowd_ + [self.hero]
        self.hero.picture, self.hero.z, self.hero.layer = "thor-win-0", 0, None
        for x, who in zip(LANES, self.stands):
            who.x, who.y, who.home = x, 296, 296
        self.whose = Words("the hair", LANES[0], 298, plate=True, color="#ffe2a8")
        self.stands[0].y = 281
        self.sound("whoosh")
        for i, twist in enumerate(self.twists):                     # they swim into the pockets, only the one of the robot stays empty
            twist.glide(LANES[(0, 1, 2, 3, 5)[i % 5]], TOP + 8, 0.45 + 0.02 * i)
            twist.grow(0.45, 0.6)
        yield 0.75
        for twist in self.twists:
            twist.remove()
        self.twists = []
        self.hero.say("Mine too. Just to be fair.", 2)
        self.mode, self.ran, self.heat, self.melted, self.lost, self.rest_, self.left = "gel", 0, 0, 0, False, 0, 13
        self.job("Hold Space, and the pieces run", "stop before the short one falls out")
        self.run(self.bubbles())
        self.run(self.shows_hold())
        yield self.until(lambda: self.left <= 0 or self.lost or self.rest_ > 1.4 and self.ran > 0.72, 15)
        self.mode = None
        self.boils.alpha = 0
        won = max(0, int(300 * min(1, self.ran) ** 2) - 60 * self.melted - (110 if self.lost else 0))
        if won > 60:
            self.score += won // 10 * 10
            self.float("+%d" % (won // 10 * 10), (320, 150), "good")
        # whoever let it run only a little gets to see the rest of it
        while self.ran < 0.8:
            self.ran += self.dt * 0.7
            self.draws_lines()
            yield
        yield 0.6

    def shows_hold(self):
        """The key hangs in the lane of the robot, which stays empty. It says when it's too hot and when it's far enough."""
        sign, lets = KeyPlate("space", "Hold", x=LANES[4] - 4, y=216), False
        while self.mode == "gel":
            lets = self.close or self.heat > (0.3 if lets else 0.7)
            sign.show("space", "Let go" if self.close else "Too hot, let go" if lets else "Hold")
            yield
        sign.remove()

    def bubbles(self):
        """The jelly is never still, and with the power on it bubbles a lot."""
        while self.mode in ("gel", "who") or self.big.picture == "lab_dark" and self.mode is None:
            hot = self.mode == "gel" and self.heat
            x, long = random.choice(LANES) + random.randint(-34, 34), random.uniform(1.6, 2.4) - 0.8 * hot
            it = Actor(random.choice(("bubble_1", "bubble_1", "bubble_2")), x, 226, joint="middle", shadow=False, alpha=0.75, tint="#ffb8f4", scale=random.choice((0.6, 0.8, 1)))
            it.glide(x + random.randint(-8, 8), random.randint(96, 130), long)
            self.after(long, it.remove)
            yield 0.34 - 0.24 * hot

    def how_far(self, n):
        return TOP + (EDGE - TOP) * self.ran / (1 + (n - 1) * 0.36)

    def draws_lines(self):
        clear = min(1, self.ran)
        for row, lines in zip(self.rows, self.lines):
            for n, line in zip(row, lines):
                line.y = self.how_far(n)
                line.picture = "band-%d" % min(3, int(clear * 4.4))
                line.alpha = 0.6 + 0.4 * clear
        if self.ran > 0.84 and self.mode == "gel":
            # nearly over the edge, and everybody can see it
            for lines in (self.lines[0], self.lines[5]):
                lines[0].picture = "gold-1" if int(self.time * 9) % 2 else "band-2"

    def runs_down(self, dt):
        self.left -= dt
        on = self.held("space") or self.mouse_down
        self.rest_ = 0 if on else self.rest_ + dt
        if on and self.heat < 1:
            self.ran += dt * 0.125
            self.heat += dt / 2.5
        else:
            self.heat = max(0, self.heat - dt / 1.1)
        self.boils.alpha = self.heat * 0.85
        self.lights[-1].shines = 400 + (30 * math.sin(self.time * 24) + 50 if on else 0)
        if self.ran > 0.84 and not self.close:
            self.close = True
            self.job("Stop! It's close to the edge", "let go before it falls out")
        if self.heat >= 1 and on:
            self.heat = 0.5
            self.melted += 1
            self.sound("plop")
            self.shake(4)
            self.news("Too hot! The jelly melts", 1.6)
            for x in LANES:
                self.burst("smoke", (x, 190), 2)
        if self.ran > 1.02 and not self.lost:
            self.lost = True
            self.sound("wrong")
            self.news("The short one fell out", 1.6)
            for lines in (self.lines[0], self.lines[5]):
                lines[0].glide(lines[0].x, 330, 0.5)
            return
        if not self.lost:
            self.draws_lines()

    # ---- who was it ----

    def who_was_it(self):
        """The lines of the hair come loose, and he holds them next to everybody else's."""
        for lines in self.lines:
            for line in lines:
                line.picture = "band-3"
        self.strip = [Actor("gold-2", LANES[0], line.y, joint="middle", shadow=False, layer="air") for line in self.lines[0]]
        self.strip_x, self.tried, self.mode, self.pulled_to = LANES[0], [], "who", None
        self.job("Pull the lines of the hair to the right", "whoever has all five ate the fish")
        self.arrows_by = "mouse"                                    # the arrows are only mixed up in his lessons, from here on the mouse can do it too
        pull = KeyPlate("right", "Pull", x=LANES[0] + 20, y=250)
        yield self.until(lambda: self.tried, 5)
        pull.remove()
        yield self.until(lambda: 5 in self.tried, 9)
        while 5 not in self.tried:
            self.pulled_to = None                                   # a mouse that stands still doesn't hold the lines back
            self.strip_x = min(LANES[5], self.strip_x + 5)
            self.sees_whose()
            yield
        self.mode = None
        yield 0.5
        for who in self.crowd_:
            who.flip = False
            who.say("!", 1.4)
            who.hop(14)
        self.job("It was you!")
        yield 1.4

    def pulls(self, dt):
        across = self.arrows[0]
        if self.mouse and self.mouse_moved:
            self.pulled_to = self.mouse[0]
        if across:
            self.strip_x += across * 260 * dt
            self.pulled_to = None
        elif self.pulled_to is not None:
            # it keeps coming after the mouse stands still
            self.strip_x += clamp(self.pulled_to - self.strip_x, -420 * dt, 420 * dt)
        self.strip_x = clamp(self.strip_x, LANES[0], LANES[5])
        self.sees_whose()

    def sees_whose(self):
        """Every line that fits turns gold."""
        for line in self.strip:
            line.x = self.strip_x
        for i in range(1, 6):
            if i in self.tried or abs(self.strip_x - LANES[i]) > 9:
                continue
            self.tried.append(i)
            same = [n for n in self.rows[0] if n in self.rows[i]]
            for n, line in zip(self.rows[i], self.lines[i]):
                if n in same:
                    line.picture, line.alpha = "gold-3", 1
            who = self.stands[i]
            if i == 5:
                self.good((LANES[5], 150), 30)
                self.sound("win")
                self.shake(5)
                self.burst("stars", (LANES[5], 150), 12)
            else:
                who.hop(8)
                who.say(("Only one of mine.", "None of mine.", "Two. I only cook them!", "Robots don't have DNA.")[i - 1], 1.8)

    # ---- the last part ----

    def turns_the_light_on(self):
        """It's pitch dark, and he finds out in the light of his own lamp who he is."""
        self.sound("breaker")
        self.job()
        self.darkness = 1
        yield 0.35
        for line in [line for lines in self.lines for line in lines] + self.strip:
            line.remove()
        for thing in self.lights + [self.hero, self.boils, self.whose, self.stands[0]]:
            thing.remove()
        self.stands_close()
        self.darkness = 0.97
        self.light = Actor("lamp", 540, 90, shines=96, layer="front", shadow=False)
        self.spots, self.left, self.mode, self.found = list(SPOTS), 14, "lamp", 0
        self.lamp_job()
        self.shows_how = Words("[left] [right] [up] [down] Move the lamp", 500, 186, size=2, plate=True, layer="screen")
        self.last = self.time
        yield self.until(lambda: not self.spots or self.left <= 0, 17)
        self.shows_how.alpha = 0
        self.job("Black panthers have spots too")
        for spot in list(self.spots):                               # what he didn't get to lights up by itself, so everybody sees all of it
            if spot in self.spots:
                self.lights_up(spot, False)
                yield 0.05
        yield 0.5
        self.job("What's that in your mouth?", "light it up")
        self.spots, self.left = [FISH], 5
        while self.spots and self.left > 0:
            self.burst("sparks", (FISH[0] + 6, FISH[1]), 3)
            yield self.until(lambda: not self.spots or self.left <= 0, 0.8)
        self.mode = None
        yield 0.4
        yield from self.got_caught()

    def stands_close(self):
        """He's as high as the screen now, and behind him is the same room. The others stand at the tank and look at him."""
        self.big.picture = "lab_close"
        self.alive, self.fires = [], [Actor("fire-0", 41, 243, shadow=False)]
        self.wet = [Actor("pane-left-0", x, 190, shadow=False, alpha=0.6) for x in (62, 44)]
        self.uprights = [Actor("two-0", 478 + side * 27, 124, joint="middle", angle=90, shadow=False) for side in (-1, 1)]
        for who, x in zip(self.crowd_, (460, 516, 562, 615)):
            who.x, who.y, who.home, who.z, who.flip = x, 262, 262, 0, False
            who.hush()
        self.face = Actor("thor_big", 288, 320, shadow=False)
        self.looks = Actor("eyes-ahead", 284, 154, shadow=False, layer="air")
        self.tail = Actor("fish_tail", 302, 219, joint=(4, 5), shadow=False, layer="air")
        self.gold = {spot: Actor("spot-%d" % i, spot[0], spot[1], joint="middle", shadow=False, layer="screen", alpha=0) for i, spot in enumerate(SPOTS)}
        self.stares = [Actor("eyes", who.x + dx, who.y - up, shadow=False, layer="screen", scale=much) for who, (dx, up, much) in zip(self.crowd_, ((0, 25, 0.7), (-6, 14, 0.4), (0, 45, 0.8)))]

    def lamp_job(self):
        self.job("Find your spots with the lamp", "%d of %d" % (self.found, len(SPOTS)))

    def lights_up(self, spot, his=True):
        """One of his spots gets golden."""
        self.spots.remove(spot)
        it = self.gold[spot]
        it.alpha = 1
        it.pop(1.5)
        self.found += 1
        if his:
            self.score += 5
            self.burst("sparks", spot, 3)
            self.last = self.time
            self.lamp_job()

    def shines_on(self, dt):
        self.left -= dt
        lamp = self.light
        across, down = self.arrows
        if self.mouse and self.mouse_moved:
            lamp.to = self.mouse
        if across or down:
            lamp.x, lamp.y = lamp.x + across * 300 * dt, lamp.y + down * 300 * dt
            lamp.to = None
        elif getattr(lamp, "to", None):
            lamp.toward(lamp.to[0], lamp.to[1] + 12, 420 * dt)
        lamp.x, lamp.y = clamp(lamp.x, 40, 620), clamp(lamp.y, 20, 305)
        if self.found > 2:
            self.shows_how.alpha = 0
        if self.time - self.last > 1.2 and FISH not in self.spots and self.spots:
            # he hasn't found one for a moment, so the nearest one sparkles in the dark
            self.last = self.time - 0.6
            self.burst("sparks", min(self.spots, key=lambda s: far_off(s[0] - lamp.x, s[1] - lamp.y)), 4)
        lamp.shines = 96 + 3 * math.sin(self.time * 13)
        for spot in list(self.spots):
            if far_off(spot[0] - lamp.x, spot[1] - lamp.y + 13) > (30 if spot == FISH else 34):
                continue
            if spot == FISH:
                self.spots.remove(spot)
                self.good(spot, 25)
                self.sound("splash")
                self.tail.wiggle()
            else:
                self.lights_up(spot)
        # in the dark you only see the eyes of the others, and in the light who they belong to
        for i, stare in enumerate(self.stares):
            blinks = (self.time * 0.7 + i * 0.37) % 1.9 < 0.09
            stare.alpha = 0 if blinks or far_off(stare.x - lamp.x, stare.y - lamp.y) < 90 else 0.85

    def got_caught(self):
        """The light goes on, and there he is. For a moment he's a leopard, then he's a black panther again, and then he eats the evidence."""
        for dark, long in ((0.4, 0.07), (0.95, 0.12), (0, 0)):      # an old lamp, it flickers first
            self.sound("switch")
            self.darkness = dark
            yield long
        self.light.remove()
        for stare in self.stares:
            stare.remove()
        self.sound("win")
        self.shake(3)
        for i in range(0, len(SPOTS), 3):
            self.burst("stars", SPOTS[i], 2)
        self.job("It was you!")
        for i, who in enumerate(self.crowd_):
            who.hop(14)
            who.say("!", 1.6)
        yield 1
        for step in range(12):
            for it in self.gold.values():
                it.alpha = 1 - (step + 1) / 12
            yield 0.06
        for shut in (0.1, 0.16, 0.1):                               # he blinks twice
            self.looks.picture = "eyes-ahead" if self.looks.picture == "eyes-shut" else "eyes-shut"
            yield shut
        self.looks.picture = "eyes-aside"
        yield 0.5
        # and in it goes
        self.tail.turn(-24, 0.12)
        yield 0.14
        self.sound("cork_pop")
        self.tail.glide(294, 217, 0.16)
        yield self.tail.grow(0.1, 0.16)
        self.tail.remove()
        for thing in (self.face, self.looks):
            thing.hop(4, 0.2)
        yield 0.35
        Words("Okay. It was a really good fish.", 288, 292, size=2, plate=True, color="#ffe2a8")
        yield 1.1
        cat = self.crowd_[0]
        cat.joint = "bottom"
        cat.turn(90, 0.3)
        self.sound("crate")
        cat.thump(2)
        self.crowd_[1].hop(26, 0.4)
        yield 2
        self.finish("Case closed", "It was you. The DNA from the hair is the same as yours.", "After 30 rounds of copying, a lab has a billion copies of one piece.")

    uprights = ()

    def behind_him(self):
        """What still moves behind his back: the fire, and the DNA in the tank."""
        self.fires[0].picture = "fire-%d" % (int(self.time * 9) * 3 % 4)
        for i, pane in enumerate(self.wet):
            pane.picture = "pane-left-%d" % (int(self.time * 15 + i * 3) % 8)
        for i, twist in enumerate(self.uprights):
            twist.picture = "two-%d" % (int(self.time * 8 + i * 6) % 16)

    # ---- keys ----

    def press(self, key):
        if self.mode == "learn" and self.wants is not None and key in WAYS:
            self.teaches(self.wants, key)
        elif self.mode == "copy" and (key in WAYS or key == "space"):
            self.fills(key)

    def demo(self):
        """The first holes, and every time the opposite block."""
        self.showing = True
        self.twists = [Actor("one-0", *self.places(1)[0], shadow=False)]
        self.lay(-7, 48, LESSON)
        self.col, self.mode, self.frame.alpha = -1, "learn", 0.9
        self.run(self.learns_it())
        for i in LESSON:
            yield self.until(lambda: self.wants == i, 4)
            yield 0.7
            yield self.tap(self.way_of(i))
        yield 1.2
