"""Year 4. Kick, at state in the SunDome in Yakima. Lights roll along the stage, and whoever kicks one on the count sends it up into the sun.

Everything goes in eights. A dance is a list of phrases with sixteen counts each, and "l4" is the left leg on count 4.
l r  one leg, everybody at once     L R  a wave that starts at the left or the right end, and he's in the middle of it
J    both legs, everybody jumps     W    two waves that meet at him, and he jumps
"""
from minigame import Actor, Game, KeyPlate, Words, clamp, pictures

SHEET = "thor braids headscarf auburn-curls dark-hair red-braids blond-curls red-hair curls black-headscarf letterman sweater glasses".split()
POSES = "stand duck knee-l hip-l mid-l up-l knee-r hip-r mid-r up-r jump split look-l look-r".split()
LINE = "braids headscarf auburn-curls dark-hair red-braids blond-curls thor red-hair curls black-headscarf letterman sweater glasses".split()
# kick_poses.py puts them together: the legs are painted, and under everybody's feet are 60 rows of the same one upside down, for the polished floor
pictures("y4_line.png", 96, 144, " ".join("%s-%s" % (who, pose) for who in SHEET for pose in POSES), whole=True)
pictures("y4_lamps.png", 40, 52, "foot_off foot_on", whole=True)
pictures("y4_judges.png", 64, 60, "judge_a judge_b judge_c", whole=True)
pictures("y4_lights.png", 44, 52, "roll_l roll_r roll_b", whole=True)
pictures("y4_phones.png", 86, 144, " ".join("held_up_%d" % n for n in range(16)), whole=True)
pictures("y4_stands.png", 688, 200, "stand_0 stand_1 stand_2 stand_3 stand_a stand_b", whole=True)
pictures("y4_lamp_row.png", 640, 52, "foot_row foot_row_on", whole=True)
pictures("y4_sun.png", 150, 150, "dome_sun", whole=True)
for name, size in (("crown_1", 300), ("crown_2", 300), ("crown_3", 340), ("glow", 220)):
    pictures("y4_%s.png" % name, size, size, "dome_" + name, whole=True)
for name in ("rays_a", "rays_b"):
    pictures("y4_%s.png" % name, 688, 384, "dome_" + name, whole=True)

MID, FLOOR, WIDE, ME = 320, 246, 46, 6                 # Thor's place, and how far the next one is
EDGE = 212                                             # where the floor begins, and the sun comes up behind it
LOW, HIGH = 262, 108                                   # how high the sun is with no light in it and with all of it
UPS = 11, 12, 3, 4, 10, 13, 2, 5, 9, 14, 1, 6, 8, 15, 0, 7    # the parts of the stands, in the order they hold up their lights
FAR, STEP = 75, 0.3                                    # how far a light rolls in a count, and how much later the next one in a wave kicks
SHARP, NEAR = 0.1, 0.3                                 # a kick this close to the count is worth two lights, and this close is worth one
NOW = 0.2                                              # so long before the count his key lights up. That's about how long a finger takes
FOOT = 26                                              # how far from his middle a light is when it's at his foot, and there's the key for it

BEAT = {"bass-drum": "x - ", "snare": "- x "}
# counts a minute, the kicks, and which way the line is turned
FIRST = [(104, "l4 r8 l11 r14", 0), (110, "r1 l4 r6 l8 l10 r12 r14", 0), (118, "l0 r2 r4 l6 l7 r9 r11 l12 r14", 1),
         (126, "r0 l2 r3 l5 r8 r9 l11 l12 r14 l15", -1), (128, "L2 R6 L10 R14", 0), (132, "l0 r1 J4 l6 r7 l8 l9 J12 r14 l15", 0)]
LAST = [(146, "r3 l4 r5 l6 r7 l8 r9 l10 r11 L14", 0), (154, "l0 r1 l2 l3 r4 l5 r6 r7 l8 r9 l10 r11 W14", 1),
        (162, "l0 r1 l2 r3 l4 l5 r6 l7 r8 r9 l10 r11 R14", -1), (170, "l0 r1 l2 r3 l4 l5 r6 l7 r8 r9 l10 r11 W14", 0)]


def between(a, b, t):
    return a + (b - a) * t


def shade(a, b, t):
    """A color between two others."""
    return "#%02x%02x%02x" % tuple(int(between(p, q, t)) for p, q in zip(a, b))


class Dancer(Actor):
    """Somebody in the line. top is the moment when the leg is all the way up, and everything before and after it goes by that."""

    def __init__(self, who, i):
        Actor.__init__(self, who + "-stand", MID + WIDE * (i - ME), FLOOR, z=-60, shadow=False)
        self.book = dict((pose, "%s-%s" % (who, pose)) for pose in POSES)
        self.i, self.side, self.top, self.leaps, self.high, self.is_down, self.look = i, "l", -9, -9, 34, False, None
        self.todo, self.shown, self.sparks = [], "stand", False    # the next kicks: when the leg is up, which one, and what kind

    def pose(self, now, beat):
        d, u = now - self.top, (now - self.leaps) / 0.56
        if self.is_down:
            self.z = -60
            return "split"
        if 0 <= u < 1:
            self.z = 4 * self.high * u * (1 - u) - 60
            return "duck" if u < 0.1 or u > 0.92 else "jump"
        if self.z != -60:
            self.z = -60
        if -0.17 <= d < 0.26:
            step = "duck" if d < -0.11 else "knee" if d < -0.07 or d > 0.22 else "hip" if d < -0.035 or d > 0.18 else "mid" if d < 0 or d > 0.14 else "up"
            return step if step == "duck" else step + "-" + self.side
        if self.look:
            return self.look
        return "duck" if beat is not None and 0.42 < beat % 1 < 0.72 else "stand"


class Kick(Game):
    title = "Keep Counting"
    how = "The arrow keys are your legs. When a light is at your foot, its key lights up. Kick then! Right on time counts double."
    controls = [("left", "left leg"), ("right", "right leg"), ("space", "both legs"), ("mouse", "click on the left or the right side")]
    arrows_by = "click"
    goals = (60, 150, 195)
    scene = "y4_hall_off"
    school = "By 2024 the team had won state eleven times, and six of those were in kick."
    instruments = "snare bass-drum sticks"
    sounds_like = "gym"

    def start(self):
        self.halls = [Actor("y4_hall_" + name, MID, k + 1, z=k + 1 - 342, layer="floor", shadow=False, alpha=0) for k, name in enumerate(("low", "mid", "gold"))]
        self.waves = [Actor("stand_%d" % k, MID, 10, z=10 - 202, layer="floor", shadow=False, alpha=0) for k in range(4)]
        self.phones, self.lit_up = [], 0               # the lights they hold up in the dark, and how many parts of the stands do
        self.sky = [Actor("dome_" + name, MID, 20 + k, joint="middle", layer="floor", shadow=False, alpha=0) for k, name in enumerate(("rays_a", "rays_b", "glow", "crown_3", "crown_2", "crown_1", "sun"))]
        self.rays, self.glow, self.crowns, self.sun = self.sky[:2], self.sky[2], [self.sky[5], self.sky[4], self.sky[3]], self.sky[6]
        self.floors = [Actor("y4_floor_" + n, MID, EDGE + k, z=EDGE + k - 342, layer="floor", shadow=False, alpha=0 if k else 1) for k, n in enumerate(("off", "low", "mid", "gold"))]
        self.line = [Dancer(who, i) for i, who in enumerate(LINE)]
        self.thor = self.line[ME]
        self.thor.y += 0.3                             # a neighbor's shoe goes behind his head
        self.lamps, self.foot = Actor("foot_row", MID, 318, shadow=False), Actor("foot_on", MID, 318.5, shadow=False, alpha=0)
        self.judges = [Actor("judge_" + n, 256 + 64 * k, 332, shadow=False) for k, n in enumerate("abc")]
        self.sparks = []
        self.lights, self.song, self.plan, self.offset = [], None, [], 0
        self.bright = 0.0                              # how much of the light you see. It goes after the score, a little later
        self.slant = self.turned = 0
        self.stuck, self.dark, self.first_one, self.kicked = 0, False, None, 0
        self.hits, self.row, self.steady, self.most, self.pace, self.last = 0, 0, 0, 0, 60 / 136, None
        self.said, self.goal_line, self.flash, self.ease = None, None, 0, 0.24
        self.recent, self.calm, self.wrongs, self.told_at = [], False, 0, -9
        self.counting = False                          # the dark part, once it's his turn
        # his keys are on the floor, right under the spot where a light gets to his foot
        self.tips = {"l": KeyPlate("left", "", None, MID - FOOT, FLOOR + 40), "r": KeyPlate("right", "", None, MID + FOOT, FLOOR + 40),
                     "b": KeyPlate("space", "Jump", None, MID, FLOOR + 40)}
        for tip in self.tips.values():
            tip.show()
        self.shine = Actor("dome_glow", MID, FLOOR + 29, joint="middle", layer="floor", shadow=False, scale=0.5, alpha=0)    # the light around a key
        self.number = Words("", MID, 150, size=3, color="#d8ecff", alpha=0)
        self.draw(0)

    # ---- the clock is the drums

    def beat(self):
        return self.song.beat if self.song and not self.song.over else None

    def drums_for(self, phrases):
        """Starts the drums for a dance, and writes down on which count every kick is."""
        self.song = self.music({name: BEAT[name] * 8 * len(phrases) for name in BEAT}, phrases[0][0], loud=0.8)
        self.plan = []
        for n, (_, kicks, _) in enumerate(phrases):
            for word in kicks.split():
                self.plan.append((16 * n + int(word[1:]), word[0]))
        self.phrases = phrases

    def tempo(self, speed):
        self.song.speed = speed

    def toward(self, tempo):
        """A bit closer to how fast this part is. After a lost round everything is slower."""
        tempo *= 1 - 0.08 * min(3, self.lost_rounds)
        self.tempo(self.song.speed + clamp(tempo - self.song.speed, -0.2, 0.2))

    # ---- the dance

    def play(self):
        yield from self.walk_on()
        yield from self.first()
        yield from self.no_drums()
        yield from self.back()
        yield from self.splits()

    def walk_on(self):
        """The first two lights stop at his foot until he has kicked them."""
        self.goal_line = "Kick the light when it's at your foot!"
        self.song = self.music(BEAT, 112, again=True, loud=0.6)
        yield 0.4
        for side in "lr":
            light = self.roll(side, None)
            light.gap = 3.2
            self.first_one = light
            yield self.until(lambda: self.first_one is None, 15)
            if self.first_one:                         # nobody kicked, so it goes out and the dance starts anyway
                self.first_one = None
                self.clear()
            yield 0.5
        self.song.stop()
        self.goal_line = "Kick when your key lights up!"
        for n in (5, 6, 7, 8):
            self.shout(str(n) + ("!" if n == 8 else ""), n)
            yield 0.5

    def shout(self, text, n):
        self.line[5].say(text, 0.6)
        self.drum("sticks")
        self.lit = n
        for who in self.line:
            who.leaps = -9
            who.hop(3, 0.2)

    def first(self):
        self.calm = self.lost_rounds > 0
        self.drums_for(FIRST)
        while self.beat() is not None and self.beat() < 96:
            n = int(self.beat() // 16)
            tempo, way = FIRST[n][0], FIRST[n][2]
            self.toward(tempo)
            self.slant = way
            self.goal_line = "The wave! Kick when your key lights up" if n == 4 else "Two lights? Jump with Space!" if n == 5 else "Kick when your key lights up!"
            yield

    def no_drums(self):
        """The drums are gone in the middle of the dance. Now they go by him, and he keeps the count."""
        self.song.stop()
        self.clear()
        self.slant, self.dark, self.lit = 0, True, 0
        for wave in self.waves:
            wave.remove()
        self.waves = []
        self.sound("breaker")
        self.shake(5, 0.4)
        self.goal_line = None
        self.call()
        for who in self.line:
            who.look = "look-r" if who.i < ME else "look-l" if who.i > ME else None
        yield 1.1
        self.line[5].say("Keep going! We'll follow you.", 2.2)
        self.goal_line = "No drums! Left, right, left, right!"
        self.counting = True
        self.last = None
        until = self.time + 17
        while self.steady < 16 and self.time < until:
            if self.last and self.time - self.last > 1.5:
                self.last = None
                self.line[7].say("5, 6, 7, 8", 1.4)
                for n in range(4):
                    self.drum("sticks", 0.5, n * self.pace)
            yield
        self.comes_back = False
        yield self.until(lambda: self.comes_back, 1.2)

    def back(self):
        """Right on his kick the drums are back, as fast as he was."""
        side = "l" if self.thor.side == "r" else "r"
        self.dark, self.flash = False, 1.4
        for phone in self.phones:
            phone.remove()
        self.lit_up = 16
        self.phones = [Actor("stand_" + half, MID, 10, z=10 - 202, layer="floor", shadow=False, home=MID, late=k) for k, half in enumerate("ab")]
        self.counting = False
        for who in self.line:
            who.look = None
        speed = clamp(60 / self.pace, 104, 160)
        other = {"l": "r", "r": "l", "L": "R", "R": "L"}
        first = LAST[0]
        if side == "l":
            first = (first[0], " ".join(other.get(w[0], w[0]) + w[1:] for w in first[1].split()), first[2])
        self.drums_for([first] + LAST[1:])
        self.tempo(speed)
        self.sound("cheer_gym")
        self.shake(8, 0.5)
        for x in (90, 230, 410, 550):
            self.burst("confetti", (x, 90), 10)
        self.goal_line = "The drums are back! Every light!"
        while self.beat() is not None and self.beat() < 63.9:
            n = int(self.beat() // 16)
            self.toward(LAST[n][0])
            self.slant = LAST[n][2]
            yield

    def splits(self):
        """5, 6, 7, 8, one big jump, and everybody lands in the splits."""
        self.song.stop()
        self.clear()
        self.slant = 0
        self.goal_line = "The splits! Jump with Space on 8!"
        light = self.roll("b", None, "J")
        light.gap, light.slow = 4, True
        self.first_one = light
        for n in (5, 6, 7):
            self.shout(str(n), n)
            yield 0.62
        self.shout("8!", 8)
        yield self.until(lambda: self.first_one is None, 1.4)
        if self.first_one:
            self.first_one = None
            self.clear()
        for who in self.line:
            who.leaps, who.high = self.time, 62 if who is self.thor else 44
        self.goal_line = None
        self.call()
        yield 0.2
        self.slow(0.9, None, 0.25)
        yield 0.32
        self.sound("board")
        for k in range(ME, -1, -1):
            for i in {ME - k, ME + k}:
                self.line[i].is_down = True
                self.burst("dust", (self.line[i].x, FLOOR), 3)
            yield 0.05
        self.flash = 2.4
        self.shake(9, 0.5)
        self.sound("cheer_gym")
        for x in (60, 190, 320, 450, 580):
            self.burst("confetti", (x, 80), 14)
        # somebody's shoe goes on dancing without her
        shoe = Actor("y4_shoe", self.line[8].x + 40, FLOOR, z=20, layer="air", shadow=False)
        shoe.turn(700, 1.5)
        shoe.toss(self.judges[1].x + 4, 336, 1.5, 190)
        yield 1.0
        self.thor.say("I can't get up.", 2.6)
        yield 0.5
        shoe.remove()
        self.sound("drop")
        for judge in self.judges:
            judge.hop(9)
        self.judges[1].say("Whose shoe is this?", 2.6)
        for n in range(3):
            self.burst("confetti", (110 + 210 * n, 70), 12)
            yield 0.6
        won = len([g for g in self.goals if self.score >= g])
        self.finish(("The sun's still asleep", "The sun is up!", "The whole hall is gold!", "Brighter than the real sun!")[won],
                    "You kicked %d %s into the sun." % (self.hits, "light" if self.hits == 1 else "lights"),
                    "%d %s in a row without any drums." % (self.most, "kick" if self.most == 1 else "kicks"))

    # ---- the lights

    def roll(self, side, beat, kind=None):
        """A light that comes rolling along the stage. Two of them when it's for both legs."""
        light = Actor("roll_" + side, -60, FLOOR + 14, shadow=False, side=side, beat_at=beat, kind=kind or side, gap=9, half=None, half_at=0, slow=False, mate=None)
        if side == "b":
            light.mate = Actor("roll_b", 700, FLOOR + 14, shadow=False)
        self.lights.append(light)
        return light

    def clear(self):
        for light in self.lights:
            self.away(light)
        self.lights, self.plan = [], []
        for who in self.line:
            who.todo = []

    def away(self, light):
        if light.mate:
            light.mate.remove()
        light.remove()

    def lights_roll(self, dt):
        beat = self.beat()
        while self.plan and beat is not None and beat > self.plan[0][0] - 4.4:
            at, kind = self.plan.pop(0)
            if self.calm and at - self.rolled < 2 and kind in "lr":    # he misses a lot, so there are fewer of them for a while
                continue
            self.rolled = at
            self.roll("b" if kind in "JW" else kind.lower(), at, kind)
        for light in list(self.lights):
            fast = WIDE / STEP if light.kind in "LRW" else FAR
            if light.beat_at is None:
                light.gap = max(0, light.gap - dt * (1.7 if light.slow else 1.9))
            elif beat is not None:
                light.gap = light.beat_at - beat
            far = FOOT + max(-0.1, light.gap) * fast
            light.scale = 1.25 if light.gap * 60 / self.song.speed < NOW else 1    # it flares up together with its key
            if light.mate:
                light.mate.scale = light.scale
            light.x = MID + (-far if light.side != "r" else far)
            light.y = self.row_y(light.x) + 14
            if light.mate:
                light.mate.x, light.mate.y = MID + far, self.row_y(MID + far) + 14
            if light.beat_at is None:
                continue
            late = -light.gap * 60 / self.song.speed
            if not light.half and self.lead_in(light):
                self.everybody(light)
            if light.half and self.time - light.half_at > 0.17:
                self.hit(light, 1)
            elif late > self.near():
                self.missed(light)

    def near(self):
        """How far off a kick can be and still count. After a lost round it's more."""
        return NEAR + 0.03 * min(3, self.lost_rounds)

    def lead_in(self, light):
        return not getattr(light, "told", False) and light.gap < 2.4

    def everybody(self, light):
        """Tells the others when their leg has to be up."""
        light.told = True
        count = 60 / self.song.speed
        for who in self.line:
            k = who.i - ME
            if k:
                wait = light.gap + (k if light.kind == "L" else -k if light.kind == "R" else -abs(k) if light.kind == "W" else 0) * STEP
                who.todo.append((self.time + wait * count, light.side if light.side != "b" else "l" if k < 0 else "r", light.kind))

    def lifts(self, who, at, side, kind):
        if kind == "J":
            who.leaps = at - 0.05
        else:
            who.side, who.top, who.sparks = side, at, who.i % 3 == 0

    def fly(self, x, y, big, around=False):
        """A spark goes up into the sun. The two from a jump go around his head and meet over it."""
        self.sparks.append(Actor("roll_b" if big else "y4_spark", x, y, layer="air", shadow=False, t=0, of=(x, y), big=big, around=around))

    # ---- his legs

    def press(self, key):
        if key in ("left", "right"):
            self.kick("l" if key == "left" else "r")
        elif key in ("space", "up", "enter"):
            self.kick("b")

    def click(self, x, y, thing):
        """Left of him is his left leg and right of him the other one, and when two lights are there it's both."""
        light = self.nearest()
        self.kick("b" if light and light.side == "b" else "l" if x < MID else "r")

    def nearest(self, side=None):
        """The light that's the closest to his foot right now, if there's one he can still get. One for the leg he kicks with comes first."""
        if self.first_one:
            return self.first_one if self.first_one.gap < 0.5 else None
        beat = self.beat()
        if beat is None:
            return None
        near = [light for light in self.lights if abs(light.gap) * 60 / self.song.speed < self.near()]
        mine = [light for light in near if light.side == side] or [light for light in near if light.side == "b"] or near
        return min(mine, key=lambda light: abs(light.gap)) if mine else None

    def kick(self, side):
        if self.over or self.thor.is_down or self.time < self.stuck:
            return
        self.kicked += 1
        thor = self.thor
        if self.dark:
            return self.by_count(side) if self.counting else None
        light = self.nearest(side)
        if side == "b":
            thor.leaps, thor.high = self.time - 0.05, 46
        else:
            thor.side, thor.top = side, self.time + 0.036
        if light is None:
            return self.tangle(side, "Too early") if self.lights else None
        if light.side == "b" and side != "b":
            if light.half and light.half != side:
                thor.leaps, thor.high = self.time - 0.05, 46
                return self.hit(light, 2)
            light.half, light.half_at = side, self.time
            return
        if light.side != side:
            return self.tangle(side, "Two lights! Space!" if light.side == "b" else "The other leg!")
        off = light.gap * 60 / self.song.speed
        sharp = light is self.first_one or abs(off) < SHARP
        if not sharp:
            self.tell("A bit early" if off > 0 else "A bit late")
        self.hit(light, 2 if sharp else 1)

    def tell(self, text, tone="plain"):
        """What was off, over his head. Never two of them at once."""
        if self.time - self.told_at > 0.7:
            self.told_at = self.time
            self.float(text, (MID, 118), tone)

    def went(self, well):
        """Looks at his last six lights. When half of them got away fewer come, and when he has nearly all of them it's the whole dance again."""
        self.recent = self.recent[-5:] + [well]
        got = sum(self.recent)
        if len(self.recent) == 6 and got < 4:
            self.calm = True
        elif got == 6:
            self.calm = False

    def hit(self, light, worth):
        """It goes up into the sun."""
        both = light.side == "b"
        self.score += worth * (2 if both else 1)
        self.hits += 1
        self.row += 1
        self.wrongs = max(0, self.wrongs - 0.5)
        self.went(1)
        self.streak += 1
        x = self.thor.x + (0 if both else -20 if light.side == "l" else 20)
        for shoe in (-44, 44) if both else (0,):
            self.fly(x + shoe, FLOOR - (44 if both else 62), True, both)
        self.sound("whoosh" if worth > 1 else "swish")
        self.burst("sparks" if worth > 1 else "dust", (x, FLOOR - 14), 6 if worth > 1 else 3)
        if light is self.first_one:                        # the first ones, and everybody kicks with him
            self.first_one = None
            for who in self.line:
                if not both and who is not self.thor:
                    who.side, who.top = light.side, self.time + 0.08 + 0.01 * abs(who.i - ME)
        if self.row % 10 == 0:
            self.float("%d in a row!" % self.row, (MID, 150), "good")
            self.flash = max(self.flash, 0.35)
        self.away(light)
        self.lights.remove(light)

    def missed(self, light):
        """It rolls against his foot and goes out. That costs nothing but the light."""
        self.row = self.streak = 0
        self.went(0)
        self.tell("Missed")
        self.sound("switch")
        self.run(self.goes_out(light.x, light.y))
        self.away(light)
        self.lights.remove(light)

    def goes_out(self, x, y):
        """A bit of smoke where the light was. It stays down at his feet, so it's never in front of his face."""
        smoke = Actor("puff", x, y + 1, z=6, shadow=False, tint="#b8aed0")
        for picture in ("puff", "puff-big", "puff-gone"):
            smoke.picture = picture
            for _ in range(4):
                smoke.z += 1.6
                yield 0.03
        smoke.remove()

    def tangle(self, side, text):
        """The wrong leg, or no light there. Once costs nothing, but a few of them in a row cost light, and his leg gets caught in the next one's."""
        if self.first_one:
            if self.first_one.gap < 0.5:
                self.tell("The other leg!")
            return
        self.wrongs += 1
        cost = 0 if self.wrongs < 2 else 1 if self.wrongs < 4 else 2
        if not cost:
            return self.tell(text)
        self.row = self.streak = 0
        self.score = max(0, self.score - cost)
        self.stuck = self.time + 0.3
        self.sound("wrong")
        self.tell("%s  -%d" % (text, cost), "bad")
        for who in (self.thor, self.line[ME - 1 if side == "l" else ME + 1]):
            who.wiggle()
            who.hop(8, 0.3)

    def by_count(self, side):
        """Without the drums it's right when it's the other leg and as long after the last kick as that one was."""
        if side == "b":
            side = "l" if self.thor.side == "r" else "r"
        now, same = self.time, side == self.thor.side and self.last is not None
        self.thor.side, self.thor.top = side, now + 0.045
        gap = now - self.last if self.last else None
        self.last = now
        good = gap is not None and not same and 1 - min(0.3, self.ease) < gap / self.pace < 1 + self.ease * 1.2
        if gap is not None:                            # whoever isn't steady yet gets more room
            self.ease = clamp(self.ease + (-0.02 if good else 0.06), 0.22, 0.5)
            if not same and 0.32 < gap < 1:            # and his own speed is fine, as long as it stays the same
                self.pace = clamp(0.8 * self.pace + 0.2 * gap, 0.37, 0.57)
        if gap is None or good:
            for who in self.line:
                if who.i != ME:
                    who.side, who.top = side, now + 0.09 + 0.012 * abs(who.i - ME)
            self.sound("step_hall")
        if good:
            self.steady += 1
            self.row += 1
            self.most = max(self.most, self.row)
            self.score += 2
            self.lit = (self.steady - 1) % 8 + 1
            self.number.text, self.number.alpha = str(self.lit), 1
            if self.steady > 3:
                self.more_phones()
            self.comes_back = True
        elif gap is not None:
            self.row = 0
            self.line[5].say("The other leg!" if same else "Slower!" if gap < self.pace else "Faster!", 0.7)
            if same or gap < self.pace * 0.6:
                self.stuck = now + 0.3

    def more_phones(self):
        """One more part of the stands holds up its lights."""
        if self.lit_up < 16:
            n = UPS[self.lit_up]
            self.lit_up += 1
            x = 19 + 86 * (n % 8)
            self.phones.append(Actor("held_up_%d" % n, x, 10, z=10 - (108 if n < 8 else 202), layer="floor", shadow=False, alpha=0, home=x, late=n * 0.5))

    # ---- every step

    lit, comes_back, rolled = 0, False, -9

    def show_keys(self):
        """The key he needs next is pale, and it lights up when it's time to kick."""
        side, now = None, False
        if self.counting:
            side = "l" if self.thor.side == "r" else "r"
            since = self.time - self.last if self.last else 9
            now = since > self.pace - NOW
        elif self.lights and not self.dark:
            light = min(self.lights, key=lambda one: one.gap if one.gap * 60 / self.song.speed > -0.17 else 99)
            side = light.side
            now = light.gap < 0.12 if light is self.first_one else light.gap * 60 / self.song.speed < NOW
        for name, tip in self.tips.items():
            if not side or (name == "b") != (side == "b"):
                tip.show()
            elif name != side:
                tip.show("left" if name == "l" else "right", "", False)
                tip.alpha = 0.3
            else:
                tip.show("left" if name == "l" else "right" if name == "r" else "space", "Jump" if name == "b" else "Kick", now)
            if name != "b":                            # with its word it's wider, and the other one still has to fit next to it
                tip.x = MID + (-1 if name == "l" else 1) * (44 if name == side else FOOT)
        self.shine.alpha = 1 if now else 0
        if side:
            self.shine.x = self.tips[side].x

    def row_y(self, x):
        return FLOOR + self.turned * (x - MID) * 0.085

    def update(self, dt):
        beat = self.beat()
        if beat is not None and not self.dark:
            self.lit = int(beat) % 8 + 1
        self.turned += clamp(self.slant - self.turned, -dt * 0.7, dt * 0.7)
        self.lights_roll(dt)
        self.show_keys()
        self.draw(dt)
        now = self.goal_line, self.score
        if now != self.said and self.goal_line and not self.over:
            self.said = now
            self.call(self.goal_line, "Light: %d of %d" % (self.score, ([g for g in self.goals if g > self.score] or self.goals[-1:])[0]))

    def draw(self, dt):
        self.odd = not self.odd
        self.gone_by += dt
        if self.odd:
            self.scenery(self.gone_by)
            self.gone_by = 0
        beat, now, turned = self.beat(), self.time, self.turned
        for who in self.line:
            if turned != self.was_turned:
                who.x = MID + WIDE * (who.i - ME) * (1 - 0.05 * abs(turned))
                who.y = self.row_y(who.x) + (0.3 if who is self.thor else 0)
            if who.todo and now > who.todo[0][0] - 0.18 and not who.is_down:
                self.lifts(who, *who.todo.pop(0))
            if who.sparks and now > who.top:
                who.sparks = False
                self.fly(who.x + (-21 if who.side == "l" else 21), who.y - 62, False)
            pose = who.pose(now, beat)
            if pose != who.shown:
                who.shown, who.picture = pose, who.book[pose]
        self.was_turned = turned
        up = LOW + (HIGH - LOW) * self.bright
        for s in self.sparks[:]:
            s.t += dt / (0.34 if s.big else 0.46)
            s.x = between(s.of[0], MID, s.t ** (4 if s.around else 2))
            s.y = between(s.of[1], min(up, 168) + (-46 if s.around else 14), s.t) - 90 * s.t * (1 - s.t)
            if s.t > 1:
                self.sparks.remove(s)
                s.remove()
                if s.big:
                    self.sun.pop(1.05)

    odd, gone_by, was_turned, shade_now, lit_now = False, 0, 0, None, None

    def scenery(self, dt):
        """The hall, the sun and its light, the stands and the lamps."""
        beat = self.beat()
        full = self.goals[2] + 20
        goal = clamp(self.score / full, 0, 1)
        if self.time > 60 and not self.dark:
            goal = max(goal, 0.45)
        self.bright += clamp(goal - self.bright, -dt * 0.25, dt * 0.25)
        self.flash = max(0, self.flash - dt * 0.8)
        b = 0 if self.dark else clamp(self.bright + 0.55 * self.flash, 0, 1)
        up = LOW + (HIGH - LOW) * self.bright
        for thing in self.sky:
            thing.z = thing.y - up
        stars = len([g for g in self.goals if self.score >= g])
        heat = shade((44, 34, 62), (44, 34, 62), 0) if self.dark else shade((176, 120, 128), (255, 255, 255), min(1, b * 2))
        self.sun.alpha, self.sun.tint, self.glow.alpha = 1, heat, 0 if self.dark else 0.35 + 0.65 * b
        for k, crown in enumerate(self.crowns):
            on = k == 0 or stars > k or self.flash > 0.2
            crown.alpha += clamp((1 if on else 0) - crown.alpha, -dt * 2, dt * 2)
            crown.tint = heat
            crown.angle += dt * (0 if self.dark else (7, -5, 4)[k] * (1 + 2 * self.flash))
        wave = abs((self.time * 0.9) % 2 - 1)
        self.rays[0].alpha, self.rays[1].alpha = b * wave * 0.9, b * (1 - wave) * 0.9
        for k, hall in enumerate(self.halls):
            hall.alpha = 0 if self.dark else clamp(b * 3 - k + (1 if k == 0 else 0.6), 0, 1)
            self.floors[k + 1].alpha = hall.alpha
        swing = beat if beat is not None else self.time * 2
        for light in self.phones:
            light.alpha += clamp((1 if self.dark else 0.75) - light.alpha, -dt, dt * 3)
            light.tint = "#ffffff" if self.dark else "#ffe2a0"
            light.x = light.home + (1.6 if int(swing + light.late) % 2 else -1.6)
        for k, wave in enumerate(self.waves):          # the lights in the stands go along with the drums, one part after the other
            wave.alpha = max(0, 0.55 - abs((swing - k * 0.5) % 2 - 1))
            wave.tint = "#b9a2ff" if b < 0.2 else "#ffc0a0"
        tint = shade((104, 110, 170), (104, 110, 170), 0) if self.dark else shade((200, 186, 230), (255, 246, 228), int(min(1, b * 1.5) * 16) / 16)
        if tint != self.shade_now or self.lit_now != (self.lit, self.flash > 0.1):
            self.shade_now, self.lit_now = tint, (self.lit, self.flash > 0.1)
            for who in self.line:
                who.tint = "#ffffff" if who is self.thor and not self.dark else tint
            for judge in self.judges:
                judge.tint = tint
            all_on, n = self.flash > 0.1, self.lit - 1
            self.lamps.picture, self.lamps.tint = "foot_row_on" if all_on else "foot_row", "#ffffff" if all_on else tint
            self.foot.alpha = 1 if n >= 0 and not all_on else 0
            self.foot.x, self.foot.flip = 36 + 54 * n if n < 4 else 442 + 54 * (n - 4), n > 3
        for k, judge in enumerate(self.judges):
            judge.y = 332 + (1.5 if (swing + k) % 2 < 0.4 and beat is not None else 0)
        self.number.alpha = max(0, self.number.alpha - dt * 1.6)

    def demo(self):
        yield self.until(lambda: self.first_one and self.first_one.gap < 0.02, 6)
        yield 0.2
        yield self.tap("left")
        yield 0.4
        yield self.until(lambda: self.first_one and self.first_one.gap < 0.02, 6)
        yield 0.2
        yield self.tap("right")
        yield 1.2
