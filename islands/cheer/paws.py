"""Year 4. State, in the dome in Yakima, and we see it through Thor's own eyes: a new girl stands on his two paws."""
import math
import random

from minigame import Actor, Box, Game, KeyPlate, Words, clamp, pictures

COUNT = 60 / 132                      # one count of the music, in seconds
FEET = 214                            # where her shoes are while she stands on both paws
SIDES = (-1, 1)                       # his left paw and his right one
APART = 33                            # how far each paw is from the middle
POSES = ("hips", "vee", "lib", "woba", "wobb", "heel", "fist")
TRICKS = ("dip", "fly", "toe", "caught")             # up there we see her from closer
WORDS = ("BUILD", "THE", "HILL")
BOTH = ("dark", "dip", "air", "under")                      # then he needs both paws, and the mouse can press anywhere
EIGHT = ("FIVE", "SIX", "SEVEN", "EIGHT!")
HOPS = (4, 4, 4, 3, 3, 2, 2, 2, 2, 1, 1, 2, 2, 1, 1)       # counts from one hop to the next, slow until he knows it
CAUGHT = ("I'm okay. Again!", "Good catch. Put me back up.", "That was close.", "Thanks. One more time!", "I'm fine, keep going.")
SAME = (4, 9, 12)                                           # here she comes down on the same paw again
RING = 38                                                   # how high the ring of lamps hangs
LAMPS = ((0, 22), (-59, 7), (59, 7), (-44, -13), (44, -13))  # the lamps in the ring that can turn, seen from its middle
UNDER = (0, 1, 3, 2, 4, 5)                                  # who holds whom
PALMS = 268                                                 # the key lies there, under her shoes and on his sleeves
VIEW = 104                                                  # so far we look up while the hill is there, and the judges are out of the picture

pictures("state_flyer.png", 144, 132, ["g_%s%d%s" % (p, i, f) for p in POSES for f in ("", "b") for i in range(5)], whole=True)
pictures("state_tricks.png", 184, 132, ["g_" + p for p in TRICKS], whole=True)
pictures("state_others.png", 144, 132, ["o%d_%s" % (n, f) for n in range(6) for f in ("left", "mid", "right", "woba", "wobb", "fist", "clap")], whole=True)
pictures("state_catchers.png", 92, 112, ["c%d_%s" % (n, f) for f in ("up", "down") for n in range(5)], whole=True)
pictures("state_lifters.png", 92, 138, ["h%d_%d" % (n, k) for n in range(6) for k in range(7)], whole=True)
pictures("state_cone.png", 150, 250, ["state_beam"], whole=True)
pictures("state_glow.png", 72, 72, ["state_glow"], whole=True)
pictures("state_judges.png", 64, 60, ["judge_writes", "judge_thinks", "judge_leans", "judge_yawns", "judge_wow"], whole=True)


class OnYourPaws(Game):
    """She tips and he pushes, she hops from paw to paw, he throws her up into the roof, and in the end six others hang on to her."""
    title = "On Your Paws"
    how = "A new girl stands on your paws in front of the whole dome. Push on the side she tips to. The longer she stands still, the more points."
    controls = [("left", "left paw"), ("right", "right paw"), ("space", "both"),
                ("mouse", "click left or right of the paws, or on them for both")]
    arrows_by = "click"
    scene = "state_dome"
    goals = (48, 72, 91)
    instruments = "bass-drum"
    sounds_like = "gym"

    # ---- the place

    def start(self):
        self.world, self.still, self.was_up = [], [], None  # everything that slides down when she flies up, and what does nothing else
        self.beat, self.last = 0.0, 0
        self.got = 0.0                                      # points like from a judge
        self.tilt = self.turning = self.gust = self.pull = 0.0
        self.wild, self.easier, self.rock = 0.0, 1.0, 1.0
        self.part, self.falling, self.lesson = "dark", False, 0
        self.up = self.high = self.side = 0.0               # how far up we look, how high she is over his paws, and which way we lean
        self.look = self.looking = 0.0                      # with the hill we look up a little more, and the judges sink out of the picture
        self.fists = 0.0
        self.size = 1.0
        self.feet, self.foot = 262.0, 0.0                   # her shoes, and how far from the middle she stands
        self.hands, self.bend = 320.0, 0.0
        self.lifts = {-1: 0.0, 1: 0.0}
        self.least = {-1: 0.0, 1: 0.0}
        self.free = {-1: 0.0, 1: 0.0}                       # a paw that only holds her ankle is up there
        self.gripped = self.grip_at = self.let_go = None
        self.both_at, self.both_was = -9.0, -9.0
        self.pressed = {-1: (-9.0, -9.0), 1: (-9.0, -9.0)}
        self.mood, self.tries, self.falls, self.used = 0.15, 0, 0, {-1: 0, 0: 0, 1: 0}
        self.pose = "hips"
        self.line, self.hop, self.land = None, None, None
        self.kick = False                                   # the drum that tells him where the counts are
        self.near, self.party = [], []
        self.log = []                                       # how well every throw and every catch went

        self.dome = self.puts(Actor("state_dome", 320, 0, layer="floor", shadow=False), 320, 342, 0.45, still=True)
        self.roof = self.puts(Actor("state_roof", 320, 1, layer="floor", shadow=False), 320, -42, 0.45, still=True)
        self.seats = [self.puts(Actor("state_crowd" if n > 1 else "state_crowd_back", x, 8 + n, shadow=False, tint=color), x, y, 0.45, late=late)
                      for n, (x, y, color, late) in enumerate(((330, 148, "#6d79ad", 0.3), (312, 177, "#97a4d6", 0.7), (334, 207, "#aab6e4", 0.1), (318, 238, None, 0.55)))]
        self.puts(Actor("state_rail_back", 320, 9.5, shadow=False), 320, 178, 0.45, still=True)
        self.puts(Actor("state_rail", 320, 13, shadow=False), 320, 260, 0.45, still=True)
        self.runners = [self.puts(Actor("state_glow", 320, 14, shadow=False, alpha=0, scale=0.55), 320, 60, 0.45) for i in range(3)]
        self.table = self.puts(Actor("state_table", 320, 30, shadow=False), 320, 289, 0.45, still=True, sinks=1.1)
        self.judges = [self.puts(Actor("judge_" + who, x, 31, shadow=False), x, 259, 0.45, sinks=1.1)
                       for who, x in (("writes", 160), ("thinks", 210), ("leans", 250), ("yawns", 430), ("wow", 481))]
        spots = (138, 186, 236, 405, 455)
        for x in spots:
            self.puts(Actor("state_lamp_off", x, 32, shadow=False), x, 262, 0.45, still=True, sinks=1.1)
        self.lamps = [self.puts(Actor("state_lamp", x, 33, shadow=False, alpha=0), x, 262, 0.45, still=True, sinks=1.1) for x in spots]
        self.halos = [self.puts(Actor("state_glow", x, 34, shadow=False, alpha=0), x, 282, 0.45, still=True, sinks=1.1) for x in spots]
        self.beams = []
        for i, (x, y) in enumerate(LAMPS):
            beam = Actor("state_beam", 320 + x, 40, joint="top", shadow=False, alpha=0, tint="#a6f2ea")
            beam.dot = Actor("state_glow", 320 + x, 41, shadow=False, alpha=0, scale=0.5, tint="#a6f2ea")
            beam.hangs, beam.to_x, beam.to_y = RING + y, 320 + 3 * x, 260
            beam.goal_x, beam.goal_y, beam.bright, beam.down = beam.to_x, beam.to_y, 0.0, None
            self.beams.append(beam)
        self.catchers = {}
        for side, n in ((-1, 0), (1, 1)):
            self.catchers[side] = self.puts(Actor("h%d_3" % UNDER[n], 320, 193, shadow=False), 320 + 130 * side, 388, 1)
        self.girl = Actor("g_hips2", 320, 200, joint="bottom", shadow=False)
        self.paw = {side: Actor("state_paw_left" if side < 0 else "state_paw_right", 320, 196 + side, shadow=False) for side in SIDES}
        self.light = Actor(None, 320, 201, shines=82, shadow=False)
        self.next_key = KeyPlate(x=320, y=PALMS)             # the key he needs next, right on the paw that has to push
        self.wobbly = 0                                     # the side she needs his paw on right now
        self.teaching = False                               # in the first seconds she can't fall
        self.easier = 1 - 0.13 * self.lost_rounds           # she wobbles less when he already lost here
        self.said = Words("", 320, 80, size=2, plate=True, alpha=0)
        self.big = Words("", 320, 86, size=3, color="#ffd98a", plate=True, alpha=0)
        self.chant = [Words(w, x, 69, size=3, color="#7ff0e0", alpha=0) for w, x in zip(WORDS, (214, 320, 420))]
        self.darkness = 0.96
        self.places(0)

    def puts(self, thing, x, y, deep, **more):
        """Something of the place. y is where its lowest row is on the screen, and deep says how much it slides when we look up."""
        thing.hx, thing.hy, thing.deep, thing.bob, thing.late = x, y, deep, 0, more.get("late", 0)
        thing.sinks = more.get("sinks", 0.4 if deep == 0.45 else 0)
        (self.still if more.get("still") else self.world).append(thing)
        return thing

    def places(self, dt):
        """Puts everything where it is right now. The order on the screen is y, and z lifts it to its real place."""
        up, look = self.up, self.look
        if (up, look) != self.was_up:                       # what only stands around doesn't have to be told every time
            self.was_up = up, look
            for t in self.still:
                t.z = t.y - t.hy - up * t.deep - look * t.sinks
        for t in self.world:
            x, z = t.hx + (self.side if t.deep == 1 else 0), t.y - t.hy - t.bob - up * t.deep - look * t.sinks
            if t.x != x:
                t.x = x
            if t.z != z:
                t.z = z
        shoes = self.feet + 14 * self.bend + self.up
        if self.quiet_now:
            shoes += 0.9 * math.sin(self.time * 43)           # his arms are tired by now
        elif self.part == "dark":
            shoes += 2.5 * math.sin(self.time * 2.6)          # somebody breathes
        for side in SIDES:
            paw = self.paw[side]
            paw.x = self.hands + side * (APART + 10 * self.free[side])
            paw.z = paw.y - (shoes + self.paw_tall - 10 * self.lifts[side] - 16 * self.free[side])     # higher up you'd see where his arm ends
            paw.angle = side * 7 * self.free[side]
        her = self.girl
        her.x = self.hands + self.foot + self.side
        her.z = her.y - (shoes - 5 * (self.lifts[-1] + self.lifts[1]) * (self.high <= 0) - self.high)
        her.scale = self.size
        her.angle = self.tilt + 2.5 * (self.lifts[-1] - self.lifts[1]) * (self.part == "stand")
        self.light.x, self.light.z = her.x, her.z + 60
        self.shines_on(dt)

    def shines_on(self, dt):
        """The lamps in the ring turn after whoever they're for."""
        down = self.up * 0.45 + self.look * 0.4
        for beam in self.beams:
            if beam.alpha != beam.bright:
                beam.alpha = beam.bright if dt == 0 else beam.alpha + clamp(beam.bright - beam.alpha, -4 * dt, 4 * dt)
                beam.dot.alpha = min(1, beam.alpha * 1.4)
            if not beam.alpha:
                continue
            far_x, far_y = beam.goal_x - beam.to_x, beam.goal_y - beam.to_y
            if down == beam.down and abs(far_x) < 0.4 and abs(far_y) < 0.4:
                continue                                    # it hangs still, and nothing has to be worked out again
            near, beam.down = min(1, dt * 14), down
            beam.to_x += far_x * near
            beam.to_y += far_y * near
            y = beam.hangs + down
            z, angle = beam.y - y, -math.degrees(math.atan2(beam.to_x - beam.x, beam.to_y - y))
            if z != beam.z:
                beam.z, beam.dot.z = z, beam.dot.y - y - 18
            if abs(angle - beam.angle) > 0.2:
                beam.angle = angle

    def points(self, i, x, y=FEET, bright=None, color=None):
        """Turns one of the lamps to a place."""
        beam = self.beams[i]
        beam.goal_x, beam.goal_y = x, y
        if bright is not None:
            beam.bright = bright
        if color:
            beam.tint = beam.dot.tint = color

    paw_tall = 129                    # from under her shoe down to the end of his arm in the picture

    # ---- his paws

    def ways(self):
        """Which paws he pushes up right now, the left one and the right one."""
        left, right, both = self.held("left"), self.held("right"), self.held("space")
        if self.mouse_down and self.mouse:
            far = 0 if self.part in BOTH else self.mouse[0] - self.hands
            left, right, both = left or far < -45, right or far > 45, both or abs(far) <= 45
        return (left or both or self.time < self.least[-1]), (right or both or self.time < self.least[1])

    def press(self, key):
        if key in ("left", "right", "space"):
            self.pushes({"left": -1, "right": 1}.get(key, 0))

    def click(self, x, y, thing):
        far = x - self.hands
        if self.hop and self.part == "hops":
            # a hand on the mouse can't jump from side to side that fast, so only the moment counts
            return self.pushes(self.hop[0])
        self.pushes(0 if abs(far) <= 45 or self.part in BOTH else -1 if far < 0 else 1)

    def pushes(self, side):
        """Even a short press moves the paw."""
        self.used[side] += 1
        for s in SIDES:
            if side in (0, s):
                self.least[s] = self.time + 0.09
                self.pressed[s] = self.time, self.pressed[s][0]
        other = self.pressed[-1 if side > 0 else 1][0] if side else self.time
        if self.time - other < 0.09:
            self.both_at, self.both_was = self.time, self.both_at
        if self.part == "stand" and not self.falling:
            self.sound("cloth")

    def update(self, dt):
        self.beat += dt / COUNT
        left, right = self.ways()
        for side, on in ((-1, left), (1, right)):
            self.lifts[side] += ((1 if on and self.part in ("stand", "hops") else 0) - self.lifts[side]) * min(1, dt * 24)
        grip = left and right
        if grip and self.gripped is None:
            self.gripped, self.grip_at = True, self.beat
        elif not grip and self.gripped:
            self.gripped = None
            if self.part == "dip" and (self.beat - self.grip_at) * COUNT > 0.35:
                self.let_go = self.beat
        if self.part in ("dark", "dip"):
            self.bend += ((1 if grip else 0) - self.bend) * min(1, dt * 14)
        elif self.part != "air" or self.high <= 0:
            self.bend += (0 - self.bend) * min(1, dt * 9)
        if self.part == "stand" and not self.falling:
            self.tips(dt, left, right)
        self.side += (clamp(-self.tilt * 0.12, -3, 3) - self.side) * min(1, dt * 4)
        if int(self.beat) != self.last:
            self.last = int(self.beat)
            if self.kick:
                self.drum("bass-drum", 0.5)
            self.counts()
        if self.look != self.looking:
            self.look += (self.looking - self.look) * min(1, dt * 4)
            if abs(self.look - self.looking) < 0.2:
                self.look = self.looking
        self.turn = not self.turn
        if self.turn:
            self.alive(dt * 2)                              # the crowd and the judges are fine with every other step
        self.looks()
        self.places(dt)
        if not self.turn:
            self.hints()                                    # and the key with the other one

    def hints(self):
        """The key he needs right now, on the paw that has to push. It's pale as long as it's only coming."""
        part, key, word, now, x = self.part, None, "", True, self.hands
        if part in ("dark", "dip"):
            key, word = "space", "Let go" if self.gripped else "Hold"
            if part == "dip":
                now = not self.gripped or self.beat > self.eight - 0.3
                if self.let_go is not None and self.beat > self.eight - 0.8:
                    key = None
        elif part == "stand" and not self.falling:
            leans = self.tilt + 0.25 * self.turning
            if self.lesson:
                self.wobbly = self.lesson
            elif abs(leans) > (7 if self.used[-1] + self.used[1] < 12 or self.quiet_now else 10):
                self.wobbly = 1 if leans > 0 else -1
            elif leans * self.wobbly < 3:
                self.wobbly = 0
            if self.wobbly:
                key, word, x = "left" if self.wobbly < 0 else "right", "Push", x + 46 * self.wobbly
        elif part == "hops" and self.hop:
            side, at, i = self.hop
            key, word, x = "left" if side < 0 else "right", "Push", x + 46 * side
            now = self.beat > at - 0.35
        elif part == "air" and self.land and self.beat > self.land - 2.2:
            key, word, now = "space", "Catch", self.beat > self.land - 0.35
        elif part == "under":
            far = self.light_x - self.hands
            # first he has to get there, and in the last moment the catch is all that counts
            if abs(far) > (22 if self.beat < self.land - 2.2 else 38 if self.beat < self.land - 0.6 else 80):
                key, word, x = "left" if far < 0 else "right", "Move", x + (46 if far > 0 else -46)
            elif self.beat > self.land - 2.2:
                key, word, now = "space", "Catch", self.beat > self.land - 0.35
        self.next_key.aside = x, PALMS
        self.next_key.x = x
        self.next_key.show(key, word, now)

    def writes(self, text, at, well=False):
        """How that went, big enough to read while she's in the air."""
        said = self.said
        said.text, said.color, said.alpha = text, "#ffd98a" if well else "#ff9d7a", 1
        said.x, said.y = at
        said.pop(1.3)
        self.said_at = self.time
        self.after(1.1, self.says_nothing)

    def says_nothing(self):
        if self.time > self.said_at + 1:
            self.said.alpha = 0

    said_at = 0

    def tips(self, dt, left, right):
        """She's a broom that stands on his paws: the more she tips, the faster she tips."""
        if self.lesson:
            # the first two times she tips slowly, and waits for his paw
            goal = 15 * self.lesson
            if (right if self.lesson > 0 else left) and abs(self.tilt) > 5 and self.tilt * self.lesson > 0:
                self.lesson, self.turning = 0, -30 * self.lesson
            else:
                self.tilt += (goal - self.tilt) * min(1, dt * 2.2)
                self.turning = 0
            return
        speed = (1.7 + 3.8 * self.wild) * self.easier
        music = self.rock * (12 + 26 * self.wild) * math.sin(math.pi * self.beat / 2)
        self.gust += (random.uniform(-1, 1) * (70 + 150 * self.wild) * self.easier - self.gust) * min(1, dt * 7)
        push = 110 * (left - right)
        self.turning += (speed * self.tilt * (1.7 if left and right else 1) - 2 * self.turning + push + music + self.gust + self.pull) * dt
        self.tilt += self.turning * dt
        if self.teaching and 14 < abs(self.tilt) < 20:
            self.tilt, self.turning = math.copysign(14, self.tilt), 0
        if abs(self.tilt) > 19 and self.time > self.gasped + 2.5:
            self.gasped = self.time
            self.sound("gasp")
        if abs(self.tilt) > 27:
            self.run(self.comes_down())

    def counts(self):
        """On every count she stands still or she doesn't, and that's what the judges look at."""
        if self.part == "stand" and not self.lesson and self.scoring:
            if self.falling:
                return
            how = 1 if abs(self.tilt) < 10 else 0.4 if abs(self.tilt) < 17 else 0
            self.gets(40 / 110 * how)
            self.mood = clamp(self.mood + (0.05 if how == 1 else -0.08), 0.2, 1)

    scoring, gasped, turn, other_way = False, 0, False, False

    def gets(self, points):
        self.got = min(100, self.got + points)
        self.score = int(self.got + 0.001)
        self.tells()

    def says_top(self, text):
        """The line on top. It's always the one thing to do right now."""
        self.line = text
        self.tells()

    def tells(self):
        if self.line:
            self.call(self.line)

    # ---- what moves by itself

    def alive(self, dt):
        for seat in self.seats:
            beat = (self.beat / 2 + seat.late) % 1
            seat.bob = -abs(math.sin(math.pi * beat)) * 7 * self.mood
        for one in self.party:
            one.shown = min(1, one.shown + dt * 2.4)
            late = (1 - one.shown) ** 2
            if one.runs:                                    # from the side, and the others jump up right in front of us
                one.hx = one.stops + one.runs * 200 * late
                one.bob = -abs(math.sin(self.beat * 2.2 + one.jumps * 3)) * 15
            else:
                one.bob = late * 170 - abs(math.sin(self.beat * 2.2 + one.jumps * 3)) * 15 * one.shown
        on = 0 if self.darkness > 0.5 else 0.95
        for i, light in enumerate(self.runners):
            a = self.beat / 16 * 2 * math.pi * (1 + self.mood) / 2 + i * 2.0944
            light.hx, light.hy, light.alpha = 320 + 62 * math.cos(a), 44 + 23 * math.sin(a) + 14, on
        # the judge in the middle can't see a thing with these paws in front of her
        judge, there = self.judges[2], 246 if self.time % 11 < 5.5 else 394
        judge.hx += (there - judge.hx) * min(1, dt * 3)
        judge.flip = there < 320
        duck = 9 if abs(self.tilt) > 15 and (self.tilt > 0) == (there > 320) else 0
        for i, one in enumerate(self.judges):
            # when she comes flying at them they all go down behind their table
            low = self.falling and not self.near and (one.hx > 320) == (self.tilt > 0)
            if low != (one.y < 30):
                one.y = 29.5 if low else 31
            down = 31 if low else duck if i == 2 else 1 if math.sin(self.time * (1.1 + i * 0.3) + i) > 0.6 else 0
            one.bob = one.bob + (down - one.bob) * min(1, dt * 13) if low or one.bob > 1.5 or i == 2 else down
        if self.part != "dark" and not self.quiet_now and random.random() < dt * 0.9:
            self.one_flash()
        for i, one in enumerate(self.near):
            one.shown = min(1, one.shown + dt * 2.2)
            ease = 1 - (1 - one.shown) ** 3
            one.bob = (1 - ease) * 190 + 1.6 * math.sin(math.pi * self.beat + i) * self.mood
            goal = one.tips * 12 + (5 * math.sin(math.pi * self.beat / 2 + i) if self.rock else 0) + self.tilt * (0.35 if one.next else 0.2)
            one.angle += (clamp(goal, -16, 16) - one.angle) * min(1, dt * 7)
            pose = "fist" if self.time < self.fists else "wob" + "ab"[int(self.time * 7) % 2] if one.tips else "left" if one.angle < -5 else "right" if one.angle > 5 else "mid"
            if pose != one.pose:
                one.pose, one.picture = pose, "o%d_%s" % (one.n, pose)
            # whoever holds her goes up and down with her, and each hand stays under its shoe
            one.hy = one.low + self.feet - FEET + 14 * self.bend
            under = one.under
            under.hy, under.bob = one.hy + 125, one.bob
            hands = 3 + int(clamp(round(one.angle * 0.1745), -3, 3))              # her shoes are 20 from the middle, and a picture is 2 rows
            if hands != one.hands:
                one.hands, under.picture = hands, "h%d_%d" % (UNDER[one.n], hands)

    def looks(self):
        """Her picture: which pose it is, and how far her head stays behind."""
        pose, her = self.pose, self.girl
        if self.part == "stand" and abs(self.tilt) > 14 and not self.falling and pose in ("hips", "vee"):
            pose = "wob" + "ab"[int(self.time * 7) % 2]
        lean = int(clamp(round(-self.turning / 26 - self.tilt / 14), -2, 2)) if self.part == "stand" else 0
        her.flip = pose == "lib" and self.foot > 0 or pose == "heel" and self.foot < 0 or pose == "caught" and self.tilt > 0 or pose == "toe" and self.other_way
        name = "g_" + pose if pose in TRICKS else "g_%s%d%s" % (pose, 2 - lean if her.flip else 2 + lean, "b" if self.time * 2.6 % 1 < 0.4 else "")
        if her.picture != name:
            her.picture = name

    # ---- the show

    def play(self):
        yield from self.wakes_up()
        yield from self.stands()
        yield from self.one_paw()
        yield from self.tick_tock()
        yield from self.basket(460, 4, 3)
        yield from self.basket(980, 6, 0, VIEW)
        yield from self.the_hill()
        yield from self.quiet()
        yield from self.last_throw()
        yield from self.the_end()

    def on(self, many=4, least=0.3):
        """Waits for the next count that begins a group of that many."""
        goal = math.ceil((self.beat + least) / many) * many
        yield self.until(lambda: self.beat >= goal)
        return goal

    def wakes_up(self):
        """Black. She stands low on his paws, and the first push up brings the light."""
        self.says_top("Hold Space, then let go")
        yield self.until(lambda: self.gripped)
        yield self.until(lambda: not self.gripped, 2.5)
        self.part = "air"
        self.sound("whoosh")
        began, was = self.time, self.feet
        while self.time < began + 0.5:
            t = (self.time - began) / 0.5
            self.feet = was + (FEET - was) * (1 - (1 - t) ** 3)
            yield
        self.feet, self.bend = FEET, 0.6
        self.sound("breaker")
        self.cheer([])
        self.darkness, self.mood = 0, 1
        self.shake(3)
        self.points(0, 320, bright=0.75)
        self.beat, self.last = 0.0, 0
        self.kick = True

    def stands(self):
        """Both feet on both paws. First she tips slowly and waits for him, then the beat rocks her."""
        self.part = "stand"
        self.teaching = True
        self.says_top("Push on the side she tips to")
        yield 0.5
        for side in SIDES:
            self.lesson = side
            yield self.until(lambda: not self.lesson)        # it only goes on when he has done it once
            self.writes("Yes!", (320 + 112 * side, 172), True)
            self.sound("right")
            yield 0.55
        goal = yield from self.on(4)
        self.scoring, self.wild = True, 0.05
        yield self.until(lambda: self.beat >= goal + 8)
        self.teaching = False
        self.pose, self.wild = "vee", 0.12
        yield self.until(lambda: self.beat >= goal + 16)

    def one_paw(self):
        """That's a liberty: one knee up, eight counts on the left paw and eight on the right one."""
        yield self.until(lambda: not self.falling)
        for side in SIDES:
            goal = yield from self.on(2)
            self.says_top("One paw! Push where she tips" if side < 0 else "The other paw! Push where she tips")
            self.sound("whoosh")
            self.pose = "lib" if side < 0 else "heel"
            self.turning = self.tilt = 0
            self.wild = 0.2
            self.run(self.steps_to(side * APART, 14))
            self.run(self.lifts_paw(-side))
            self.points(0, 320 + side * APART)
            yield self.until(lambda: self.beat >= goal + 8)
            yield self.until(lambda: not self.falling)
            self.free[-1] = self.free[1] = 0.0

    def steps_to(self, foot, high):
        began, was = self.time, self.foot
        while self.time < began + 0.28:
            t = (self.time - began) / 0.28
            self.foot, self.high = was + (foot - was) * t, high * 4 * t * (1 - t)
            yield
        self.foot, self.high = foot, 0

    def lifts_paw(self, side):
        began = self.time
        while self.time < began + 0.25 and self.pose in ("lib", "heel"):
            self.free[side] = (self.time - began) / 0.25
            yield

    def tick_tock(self):
        """She hops from paw to paw, and the paw has to push when she lands."""
        self.pose, self.free[-1], self.free[1] = "heel", 0.0, 0.0
        self.scoring = False
        self.part, self.tilt, self.turning = "hops", 0, 0   # from here on she can't tip over
        goal = yield from self.on(4)
        self.says_top("Push the paw she lands on")
        gaps = [max(gap, 2) for gap in HOPS] if self.lost_rounds else HOPS
        side, at = 1 if self.foot > 0 else -1, goal + gaps[0]
        good_hops = 0
        for i, gap in enumerate(gaps):
            side = side if i in SAME else -side
            self.hop = side, at, i                          # the lamp and the key are there before she jumps
            self.points(0, 320 + side * 46, color="#8ff0ff" if side < 0 else "#ffe09a")
            yield self.until(lambda: self.beat >= at - min(gap, 1.5 if gap < 3 else 2))
            began, was = self.beat, self.foot
            self.sound("whoosh")
            high = 34 if gap > 1 else 22
            while self.beat < at:
                t = (self.beat - began) / (at - began)
                self.foot, self.high = was + (side * APART - was) * t, high * 4 * t * (1 - t)
                self.tilt = 9 * side * math.sin(math.pi * t) * (0.4 if side * was > 0 else 1)
                self.pose = "lib" if 0.15 < t < 0.7 else "heel"         # she pulls the other leg up while she's in the air
                yield
            self.foot, self.high, self.tilt = side * APART, 0, 0
            just, near = 0.15 + 0.04 * self.lost_rounds, 0.35
            late = 0.2 if i + 1 < len(gaps) and gaps[i + 1] == 1 else near          # the next hop can't wait
            yield self.until(lambda: self.on_time(side, at, near) or self.beat > at + late / COUNT)
            well = 1 if self.on_time(side, at, just) else 0.5 if self.on_time(side, at, near) else 0
            good_hops += well == 1
            if well:
                self.gets(18 / len(gaps) * well)
            self.lands(side, at, well)
            at += gaps[i + 1] if i + 1 < len(gaps) else 0
        self.hop = None
        self.hops_good = good_hops
        yield 0.5
        self.points(0, 320, color="#a6f2ea")

    def on_time(self, side, at, near):
        """True when he pushed this paw just when she landed. Somebody who only mashes has his paw up too early every time."""
        now, before = self.pressed[side]
        other = self.pressed[-side][0]
        when = self.time + (at - self.beat) * COUNT
        return abs(now - when) <= near and now - before > 0.3 and abs(other - when) > 0.2

    def lands(self, side, at, well):
        paw = self.paw[side]
        self.sound("hand" if well else "slips")
        self.bend = 0.45 if well else 1
        x, y = paw.x, self.feet
        when = self.time + (at - self.beat) * COUNT
        mine, other = self.pressed[side][0], self.pressed[-side][0]
        if well:
            self.burst("sparks", (x, y), 5 if well == 1 else 2)
            self.mood = min(1, self.mood + 0.06)
        else:
            self.tilt = 14 * side
            self.mood = max(0.2, self.mood - 0.15)
        text = "Yes!" if well == 1 else ("A bit early" if mine < when else "A bit late") if well else \
            "Other paw" if abs(other - when) < 0.5 and mine < when - 0.5 else "Too early" if mine > when - 0.6 else "Too late"
        self.writes(text, (320 + 124 * side, y - 42), well == 1)

    # ---- throwing her up

    def dips(self, first):
        """Both paws down, and on EIGHT he lets go. Gives back how well he did that: 1, 0.5 or 0."""
        yield self.until(lambda: not self.falling)
        start = yield from self.on(4)
        self.part, self.tries, self.let_go, self.eight = "dip", self.tries + 1, None, start + first + 3
        self.tilt = self.turning = self.foot = 0
        self.free[-1] = self.free[1] = 0.0
        self.pose = "hips"
        for word in self.chant:
            word.alpha = 0                                  # the counting needs their place
        self.says_top("Hold Space, let go on EIGHT")
        for i, word in enumerate(EIGHT):
            at = start + first + i
            yield self.until(lambda: self.beat >= at or self.let_go is not None and self.let_go > self.eight - 0.75)
            if i == 3:
                break
            self.shouts(word)
        late = self.eight + 0.35 / COUNT
        yield self.until(lambda: self.let_go is not None and self.let_go > self.eight - 0.75 or self.beat > late)
        self.shouts(EIGHT[3])
        off = 9 if self.let_go is None else abs(self.let_go - self.eight) * COUNT
        more = 0.02 * self.lost_rounds
        well = 1 if off < 0.09 + more else 0.75 if off < 0.18 + more else 0.5 if off < 0.36 else 0
        late = self.let_go is None or self.let_go > self.eight
        self.writes("Perfect!" if well == 1 else "Good" if well == 0.75 else ("A bit late" if late else "A bit early") if well else "Too late" if late else "Too early",
                  self.free_spot(), well > 0.5)
        self.sound("whoosh")
        self.log.append(well)
        return well

    def free_spot(self):
        """Where a word can fly up without anybody behind it."""
        return (525, 80) if self.look > 50 else (470, 92)

    def shouts(self, word):
        """The whole team counts, and you can read it."""
        self.big.text, self.big.alpha = word, 1
        self.big.pop(1.3)
        self.after(0.42 if word != "EIGHT!" else 0.7, self.is_quiet, word)

    def is_quiet(self, word):
        if self.big.text == word:
            self.big.alpha = 0

    def basket(self, high, counts, first, look=0):
        """The basket toss. The view goes up with her, and then he needs both paws again."""
        well = yield from self.dips(first)
        self.gets(3 * well)
        self.part, began, self.land = "air", self.beat, self.eight + counts
        high *= 0.55 + 0.45 * well
        self.mood = 1
        self.says_top("Catch her! Space when she lands")
        calm = False
        while self.beat < self.land:
            t = (self.beat - began) / (self.land - began)
            self.high = high * (1 - abs(2 * t - 1) ** 2.4)
            self.up = max(0, self.high - 26)
            # the two lamps on the sides of the ring look after her, all the way up
            self.points(0, 320, bright=clamp(0.75 - self.up / 60, 0, 0.75))
            for lamp in (1, 2):
                self.points(lamp, 320, self.feet + self.up - self.high - 70, 0.7 if t < 0.85 else 0)
            if look and self.up > 300:
                self.look = self.looking = look             # up there nobody sees the judges go
            self.pose = "toe" if 0.34 < t < 0.66 and (high < 600 or not 0.48 < t < 0.53) else "fly"
            self.other_way = high > 600 and t > 0.5
            self.pose = self.pose if self.pose == "toe" else "fly" if 0.08 < t < 0.9 else "vee"
            self.size = clamp(0.7 + 0.3 * min(t - 0.08, 0.9 - t) / 0.24, 0.7, 1) if 0.08 < t < 0.9 else 1.0
            if t > 0.42 and not calm:
                calm = True
                self.slow(0.5, speed=0.4)
                self.flashes(7)
            yield
        self.high, self.up, self.size, self.pose, self.other_way = 0, 0, 1.0, "hips", False
        yield from self.catches(3)

    def catches(self, worth, near=0.18, share=1):
        """Both paws, just when she lands. A bit early or late is half of the points, and share is how well he stands under her."""
        when = self.time + (self.land - self.beat) * COUNT
        wide = 0.36
        near += 0.03 * self.lost_rounds
        off = lambda: abs(self.both_at - when) if self.both_at - self.both_was > 0.35 else 9
        yield self.until(lambda: share and off() <= wide, max(0.01, when + wide - self.time) if share else 0.01)
        far, late = off(), self.both_at > when or self.both_at < when - 1
        self.log.append(bool(share and far <= wide))
        if self.log[-1]:
            self.gets(worth * share * (1 if far <= near else 0.5))
            self.part, self.bend = "caught", 1
            self.writes("Got her!" if far <= near else "A bit late" if late else "A bit early", self.free_spot(), far <= near)
            self.sound("mat")
            self.shake(4)
            self.burst("stars", (320, FEET), 8)
            yield 0.3
        else:
            self.writes(("Too late" if late else "Too early") if share else "Too far left" if self.hands < self.light_x else "Too far right", self.free_spot())
            self.tilt = random.choice((-20, 20))
            yield from self.comes_down()
        return self.log[-1]

    def comes_down(self):
        """She falls, and the one next to him has her. Nobody ever lands on the mat."""
        if self.falling:
            return
        self.falling = True
        self.falls += 1
        side = 1 if self.tilt > 0 else -1
        began, was, pose, foot = self.time, self.tilt, self.pose, self.foot
        self.sound("mat")
        self.mood = 0.2
        self.high = self.up = 0
        # in the hill the others have their hands full, so she drops into his own two paws. before that the one next to him steps in
        far, friend = (0, None) if self.near else (94, self.catchers[side])
        while self.time < began + 0.35:
            t = (self.time - began) / 0.35
            self.tilt = was + (side * (58 if friend else 40) - was) * t
            self.foot = foot + (side * far - (0 if friend else foot)) * t
            self.high = 60 * t * (1 - t) - (13 * t if friend else 0)
            if friend:
                friend.bob, friend.hx = -34 * t, self.hands + side * (130 - 36 * t)
            yield
        self.pose, self.tilt, self.high = "caught", side * (12 if friend else 5), -13 if friend else 0
        self.foot = side * far
        if friend:
            friend.bob, friend.hx = -34, self.hands + side * 94
        else:
            self.bend = 1
        self.sound("mat")
        head = Actor(None, self.hands + side * far, 201, z=201 - self.feet + self.high + 108, shadow=False)     # her head, so nobody's face is behind the words
        head.say(CAUGHT[self.falls % len(CAUGHT)], 1.2)
        self.after(1.4, head.remove)
        yield 0.8
        began = self.time
        self.pose = "hips"
        self.sound("whoosh")
        while self.time < began + 0.3:
            t = (self.time - began) / 0.3
            self.foot, self.high = side * far * (1 - t) + foot * t, 70 * t * (1 - t) - (13 * (1 - t) if friend else 0)
            self.tilt = side * 12 * (1 - t)
            if friend:
                friend.bob, friend.hx = -34 * (1 - t), self.hands + side * (94 + 36 * t)
            yield
        self.pose, self.foot, self.high = pose, foot, 0
        self.tilt = self.turning = self.gust = 0
        if friend:
            friend.bob, friend.hx = 0, self.hands + side * 130
        self.easier *= 0.8
        self.rock *= 0.7
        self.bend = 0.6
        self.falling = False

    def flashes(self, many):
        for i in range(many):
            self.after(random.uniform(0, 1.2), self.one_flash)

    def one_flash(self):
        it = Actor("state_flash", random.randint(20, 620), 12, shadow=False, scale=random.uniform(0.5, 0.9))
        it.z = 12 - random.randint(96, 190) - self.up * 0.45 - self.look * 0.4
        self.after(0.12, it.remove)

    # ---- the hill

    def the_hill(self):
        """Two others come up next to her and take her hands. Then the dome shouts BUILD, THE, HILL, and it gets higher every time."""
        self.pose, self.part, self.scoring = "vee", "stand", True
        self.easier, self.rock = max(self.easier, 0.55), 1.0
        self.wild = 0.32
        self.says_top("Push where she tips")
        self.grows(0)
        self.run(self.tugs())
        self.big.y = 82                                     # the ring is lower now, and the words fit into it
        goal = yield from self.on(4)
        yield self.until(lambda: self.beat >= goal + 16)
        for i in range(3):
            well = yield from self.dips(1)
            self.gets(6 * well)
            self.part = "lift"
            for word in self.chant[:i + 1]:
                word.alpha = 1
            self.chant[i].pop(1.5)
            self.big.alpha = 0
            if i < 2:
                self.sound("stomping")
            else:
                self.cheer([])
            self.mood = 1
            for beam in self.beams:
                beam.alpha = max(beam.alpha, 1 if beam.bright else 0)
            self.flashes(5 + 6 * i)
            began, was, to = self.time, self.feet, FEET - (8, 16, 26)[i]
            self.pose = "vee" if i < 2 else "fist"
            self.looking = VIEW + (12, 24, 40)[i]
            if i < 2:
                self.grows(i + 1)
            else:
                self.fists = self.time + 3.6
                for k in range(1, 5):                       # all the light goes to the top of the hill
                    was_there = self.beams[k].goal_x, self.beams[k].goal_y
                    self.points(k, 320, 120, 1)
                    self.after(2.2, self.points, k, was_there[0], was_there[1], 0.8)
                self.burst("confetti", (150, 70), 12)
                self.burst("confetti", (490, 70), 12)
            self.says_top("Push where she tips")
            while self.time < began + 0.35:
                t = (self.time - began) / 0.35
                self.feet = was + (to - was) * t - 10 * math.sin(math.pi * t) * (1 if well else 0.3)
                yield
            self.feet = to
            self.part, self.wild = "stand", 0.36 + 0.06 * i
            self.turning = 0 if well else random.choice((-24, 24))
            goal = self.beat
            yield self.until(lambda: self.beat >= goal + 8)
        yield self.until(lambda: not self.falling)

    def grows(self, step):
        """Two more come up on the hands of the team, one left and one right."""
        for side in SIDES:
            n = step * 2 + (side > 0)
            x, low = 320 + side * (104 + 82 * step), (228, 243, 257)[step]
            one = self.puts(Actor("o%d_mid" % n, 320, 190 - step, joint="bottom", shadow=False), x, low, 1)
            one.n, one.tips, one.shown, one.next, one.side, one.low = n, 0, 0.0, step == 0, side, low
            one.under = self.puts(Actor("h%d_3" % UNDER[n], 320, 193, shadow=False), x, low + 125, 1)
            one.bob = one.under.bob = 190
            one.pose, one.hands = "mid", 3
            self.near.append(one)
            self.points((1 if side < 0 else 2) if step == 0 else 3 if side < 0 else 4, x, low - 40, 0.8)
        if step == 0:
            for side in SIDES:
                self.catchers[side].alpha = 0               # that's who has the first two now

    def tugs(self):
        """When one of them wobbles, you see it first, and then she pulls."""
        while self.near:
            yield random.uniform(1.5, 2.6)
            if self.part != "stand" or self.falling or self.quiet_now:
                continue
            side = random.choice(SIDES)
            for one in self.near:
                if one.next and one.side == side:
                    one.tips = side
                    yield 0.45
                    self.pull = side * (42 + 50 * self.wild)
                    yield 0.7
                    self.pull = 0
                    one.tips = 0
                    break

    quiet_now = False

    def quiet(self):
        """The drum stops and the lights go out. Sixteen counts, and nobody makes a sound."""
        goal = yield from self.on(4)
        self.quiet_now = True
        self.kick = False
        self.sound("breaker")
        self.darkness, self.mood = 0.9, 0
        self.says_top("Hold her still")
        for i in range(1, 5):
            self.points(i, 320, bright=0)
        for word in self.chant:
            word.alpha = 0
        self.wild, self.rock = 0.45, 0.35
        self.pose = "heel"
        self.run(self.steps_to(APART, 14))
        self.tilt = self.turning = 0
        for i in range(8):
            yield self.until(lambda: self.beat >= goal + 2 * i)
            if i == 4:
                Actor(None, 96, 13, z=-150, shadow=False).say("Achoo!", 1.2)
                self.sound("sneeze")
                for one in self.near:
                    one.tips = random.choice(SIDES)
                self.turning += random.choice((-34, 34)) * self.easier
            if i == 5:
                for one in self.near:
                    one.tips = 0
        yield self.until(lambda: self.beat >= goal + 16)
        yield self.until(lambda: not self.falling)
        self.quiet_now = False

    # ---- one throw left

    def last_throw(self):
        """She flies out of the picture, and this time we stay down here with him."""
        self.scoring = False
        self.sound("breaker")
        self.darkness, self.mood = 0, 0.8
        near, self.near = self.near, []
        self.run(self.climbs_down(near + [one.under for one in near]))
        self.kick = True
        for side in SIDES:
            self.catchers[side].hx, self.catchers[side].alpha = 320 + 130 * side, 1
        self.run(self.tells_him(self.catchers[-1]))
        began, was = self.time, self.feet
        self.part, self.pose, self.tilt = "caught", "hips", 0
        self.says_top("One throw left. It's 12 points")
        while self.time < began + 0.6:
            self.feet = was + (FEET - was) * (self.time - began) / 0.6
            yield
        self.feet, self.foot = FEET, 0
        well = yield from self.dips(4)
        began, at, side = self.beat, self.beat + 10, random.choice(SIDES)
        self.spot = 320 + side * random.randint(62, 86)
        self.pose, self.land, self.part = "fly", at, "under"
        self.says_top("Keep your paws in the light")
        self.guide = Actor(None, self.hands, 200, shadow=False)
        ribbon = Actor("state_ribbon", 320, 280, z=300, shadow=False, swings=18)
        self.mood = 0
        self.kick = False
        way = ((0, 320), (0.1, 320), (0.32, 320 + side * 58), (0.58, 320 - side * 46), (0.8, self.spot), (1, self.spot))
        while self.beat < at:
            t = (self.beat - began) / (at - began)
            i = max(n for n in range(5) if way[n][0] <= t)
            (t0, a), (t1, b) = way[i], way[i + 1]
            light = a + (b - a) * (0.5 - 0.5 * math.cos(math.pi * (t - t0) / (t1 - t0)))
            self.light_x = light
            self.points(0, light)
            self.beams[0].to_x, self.beams[0].down = light, None        # it can't be late, he has to stay in it
            self.high = 380 * t / 0.06 if t < 0.06 else 330 * (1 - t) / 0.07 if t > 0.93 else 900
            self.size = 1.0
            self.pose = "vee" if t < 0.06 or t > 0.93 else "fly"
            self.guide.steer(200, (216, 0, 424, 300))
            self.hands = self.guide.x
            self.foot = 0 if t < 0.5 else self.spot - self.hands
            ribbon.x, ribbon.z = light + 16 * math.sin(t * 13), 290 - 172 * t
            for s in SIDES:
                self.catchers[s].hx = self.hands + 130 * s
            if t > 0.8:
                self.says_top("Now both paws, when she lands!")
            yield
        ribbon.remove()
        self.high, far = 0, abs(self.hands - self.spot)
        self.foot = clamp(self.spot - self.hands, -34, 34)
        self.pose = "hips"
        self.caught = yield from self.catches(12, 0.24, 1 if far < 38 else 0.5 if far < 80 else 0)
        self.line = None
        self.call()
        if self.caught:
            self.foot, self.pose = 0, "caught"
            self.slow(0.9, on=self.girl, speed=0.35)
            self.burst("confetti", (self.hands, 150), 20)
            self.cheer([])

    def tells_him(self, friend):
        """One of the two next to him says it from left of the table, so it isn't on a judge's face, and then he comes closer again."""
        friend.hx = 78
        yield 0.5
        friend.say("We missed state by 1.1 points once.", 3.4)
        yield 3.4
        while friend.hx < 190 and self.part != "under":
            friend.hx = min(190, friend.hx + 6)
            yield

    guide, light_x = None, 320
    caught = False

    def climbs_down(self, who):
        for i in range(24):
            for one in who:
                one.bob += 9
            yield 0.02
        for one in who:
            one.remove()
            if one in self.world:
                self.world.remove(one)
        self.looking, self.big.y = 0, 86                    # and there are the judges again

    def reached(self):
        """How many stars that is, so the lamps and the place always say the same as the card."""
        return sum([self.score >= goal for goal in self.goals])

    def the_end(self):
        """Everybody runs in, the lamps on the judges' table go on one after the other, and then somebody takes a picture."""
        self.part, self.mood = "caught", 0.6
        yield 0.5
        self.comes_running()
        many = 2 + self.reached()
        for i in range(many):
            self.lamps[i].alpha, self.halos[i].alpha = 1, 0.9
            self.halos[i].pop(1.6)
            self.sound("right")
            self.mood = 0.5 + 0.1 * i
            yield 0.38 if i < 3 else 0.85
        self.mood = 1
        self.cheer([])
        for i, x in enumerate((self.hands, 150, 490, 40, 600)):
            self.points(i, x, 250, 0.8)
        self.shake(3)
        for x in (110, 320, 530):
            self.burst("confetti", (x, 60), 14)
        self.flashes(10)
        yield 1.5
        # and there's the photo
        white = Box(320, 320, 720, 340, "#ffffff", layer="screen")
        self.sound("shutter")
        photo = Actor("state_photo", 320, 262, layer="screen", shadow=False, angle=-2)
        photo.pop(1.08)
        for i in range(10):
            white.alpha = 1 - i / 10
            yield 0.03
        white.remove()
        yield 2
        place = ("Sixth place", "Fourth place", "Second place!", "First place!")[self.reached()]
        self.finish(place, "The judges gave you %d of 100 points." % self.score,
                    "She never fell." if not self.falls else "She fell once, and somebody caught her." if self.falls == 1 else "She fell %d times, and somebody always caught her." % self.falls)

    def comes_running(self):
        """The whole team jumps up around him."""
        for i, x in enumerate((-236, -178, 178, 236)):
            one = self.puts(Actor("c%d_up" % (i + (i > 1)), 320, 236 + i % 2, shadow=False), clamp(self.hands + x, 30, 610), 372 + 14 * (i % 2 == 0), 1)
            one.jumps, one.shown, one.runs = i * 0.35, 0.0, 0
            self.party.append(one)
        for i, x in enumerate((-270, 270, -218, 218)):
            one = self.puts(Actor("o%d_%s" % (i, "fist" if i < 2 else "clap"), 320, 192, joint="bottom", shadow=False), 320 + 3 * x, 272 - 8 * (i < 2), 1)
            one.jumps, one.shown, one.runs, one.stops = i * 0.6, 0.0, -1 if x < 0 else 1, 320 + x
            self.party.append(one)

    def demo(self):
        yield 0.6
        yield self.hold("space", 0.8)
        while True:
            if self.part == "stand" and abs(self.tilt) > (12 if self.lesson else 5):
                yield self.hold("right" if self.tilt > 0 else "left", 0.12)
            yield 0.1
