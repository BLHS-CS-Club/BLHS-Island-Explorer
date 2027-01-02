"""Year 2. Halftime in November, and the fog is so thick that nobody in the stands sees the field. But there's one row of floodlights down on the grass, and
whoever runs in front of it throws a shadow into the fog as high as the light towers. Thor's is a real panther."""
import random

from minigame import Actor, Game, Key, KeyPlate, Words, chance, clamp, people, pictures

FOOT, GRASS = 212, 289                                 # where the giants stand, and where Thor runs
TIERS = ((151, 212), (101, 151), (51, 101))            # the three terraces of the stand from top to bottom, the lowest one first
ACROSS, WIDE = 16, 40                                  # so many blocks of people next to each other, and how wide one is
RUN, PUSH, UP, FALL, FLOAT, LONGEST = 262, 1900, 330, 1150, 455, 0.42    # how he runs and leaps. he falls slower as long as Space is down
SIDE, SEEN = 24, 26                                    # how far to the side people see him, and how much of a row he has to cover
HALF, MOST = 20, 36                                    # so many blocks for one paw and for two
READY = 0.26                                           # a giant needs this long on the ground before it can leap again, or it's only a small hop
HIGH, TOP = 55, 95                                     # so high up everybody yells, and right at the top is one more paw. a tap is only worth one
LATE, EARLY = 0.3, 0.8                                 # a leap that starts this much after the 8 is still right, and one that's over this much before it brings one paw
HOPS = 4                                               # whoever leaps more often than this between two 8s isn't counting
TEMPO = 104
JOB = "Run past the people, then leap on 8!"
# who comes back, where they stand, what they remember, and what they say when they step into the light
TEAM = (("judge-woman-green", 110, "kick", "KICK!", "I drove three hours for this."), ("girl-rain-jacket", 530, "pom", "POM!", "It rained back then too."),
        ("girl-red-braids", 250, "march", "MILITARY!", "Where do I stand?"), ("girl-blond-curls", 390, "freeze", "HIP HOP!", "Hold on, my kid's up there."))
AFTER = ("My knee!", "I still got it.", "One more!", "Mom, did you see that?", "My back!")
# what somebody in the stand calls out after a good 8, and what a kid calls after a dance
CALLS = ("Is that a panther?", "Do that again!", "It jumped right over us!", "I can see the whole team!", "That's my sister!", "I was asleep.", "Look how big it is!")
CROWD = """judge-woman-green girl-rain-jacket girl-red-braids girl-blond-curls dance-braids dance-red-hair dance-blond dance-curls dance-letterman dance-glasses dance-auburn-curls
dance-black-headscarf""".split()
# how they crowd around him, and how they stand in the last picture. the ones in the back are in the gaps
HEAP = ((-30, -8), (30, -8), (-58, -5), (58, -5), (-15, -20), (15, -20), (-44, -19), (44, -19), (-73, -17), (73, -17), (-88, -7), (88, -7))
ENDS = ((-44, -2), (44, -2), (-84, 0), (84, 0), (-22, -22), (22, -22), (-64, -20), (64, -20), (-106, -18), (106, -18), (-126, -1), (126, -1))
people(CROWD)
RUNS, STANDS, BIGS = ["cat_%d" % k for k in range(16)], ["still_%d" % k for k in range(8)], ["big_%d" % k for k in range(8)]
HEADS, PUFFS = ["head_%d" % k for k in range(4)], ["puff_%d" % k for k in range(3)]
SHUT = (72, 48, 22, 0)                                 # so many pixels its chin is higher up in each of the four heads, from teeth that are shut to a real roar
pictures("fog_cat.png", 176, 112, RUNS + STANDS, whole=True)
pictures("fog_big.png", 380, 184, BIGS, whole=True)
pictures("fog_old.png", 250, 190, "old_stand old_kick old_pom old_march old_freeze", whole=True)
pictures("fog_moth.png", 232, 142, "wings_0 wings_1 wings_2", whole=True)
pictures("fog_blocks.png", 44, 60, ["up_%d_%d_%d" % (t, c, f) for t in range(3) for f in (0, 1) for c in range(ACROSS)], whole=True)
pictures("fog_lamps.png", 42, 22, "lamp_off lamp_on", whole=True)
pictures("fog_paws.png", 30, 27, "paw_off paw_on", whole=True)
pictures("fog_head.png", 256, 256, HEADS, whole=True)
pictures("fog_puff.png", 92, 64, PUFFS, whole=True)
for soft, wide, tall in (("fog_halo", 300, 210), ("fog_ring", 260, 170), ("fog_band", 46, 100), ("fog_bank_a", 888, 74), ("fog_bank_b", 888, 64)):
    pictures(soft + ".png", wide, tall, soft, whole=True)

# the drums say when he leaps: three short ones, and the big one is on 8
COUNT = {"bass-drum": "x - x - - - - x", "snare": "- - - - x x x -"}


class Block(Actor):
    """A few rows of people. They get up when a giant goes by, and after the 8 they sit down again."""

    def __init__(self, tier, across):
        self.looks = ["up_%d_%d_%d" % (tier, across, f) for f in (0, 1)]
        Actor.__init__(self, self.looks[0], (across + 0.5) * WIDE, (189, 139, 89)[tier], alpha=0, shadow=False, tier=tier, across=across, awake=False, counted=False, yells=0)


class Old(Actor):
    """Somebody who danced here once, and her shadow, which hasn't gotten a day older."""

    def __init__(self, picture, x, dance, name, line):
        Actor.__init__(self, picture, -40 if x < 320 else 680, GRASS - 7, home=x, dance=dance, name=name, line=line, ready=False, busy=False)
        self.giant, self.tag = Actor("old_stand", self.x, FOOT - 1, shadow=False, alpha=0, thin=1), None
        self.star = Actor("floor_star", x, GRASS + 1, layer="floor", alpha=0, shadow=False, scale=1.5)


class Giants(Game):
    title = "Giants in the Fog"
    how = "Your shadow is a giant, and whoever sees it gets up. Wake up the stands, and be up in the air on every 8, then they yell. 28 paws is good."
    controls = [("arrows", "run"), ("space", "leap, hold it to leap higher"), ("mouse", "run there, press to leap")]
    arrows_by = "mouse"
    scene = "fog_stand"
    goals = (16, 28, 41)
    first_star = (12, 11, 11)                           # less than that would be a star for hitting all keys
    school = "In November everybody who used to be on the dance team comes back to a football game and dances along at halftime."
    instruments = "bass-drum snare"
    sounds_like = "stadium"
    moves = []

    def start(self):
        self.stand = [[Block(t, c) for c in range(ACROSS)] for t in range(3)]
        self.blocks = [b for row in self.stand for b in row]
        self.lamps = [Actor("lamp_off", 320 + (k - 3.5) * 72, 232, layer="floor", shadow=False) for k in range(8)]
        # a wide screen shows a bit more than the 16 blocks, so there's half a one more at both ends that does what its neighbor does
        self.ends = [(row[c], Actor(row[c].picture, x, row[c].y, alpha=0, shadow=False, flip=True)) for row in self.stand for c, x in ((0, -20), (15, 660))]
        self.board = Actor("fog_board", 320, 209, z=147, shadow=False)
        self.paws = [Actor("paw_off", 320 + 34 * k, 210, z=153, shadow=False) for k in (-1, 0, 1)]
        self.banks = [Actor(name, 320 + 12 * way, y, z=z, shadow=False, way=way) for name, y, z, way in (("fog_bank_a", 217, -21, 6), ("fog_bank_b", 200, -8, -5), ("fog_bank_b", 50, -2, 4))]
        self.floods = [Actor("fog_flood", x, 340 - up, shadow=False, flip=x > 320) for x, up in ((4, 26), (154, 8), (486, 8), (636, 26))]
        self.thor = Actor("thor", 320, GRASS, face="north")
        self.band = Actor("fog_band", 320, GRASS - 2, layer="floor", shadow=False)
        self.halo = Actor("fog_halo", 320, FOOT - 1, shadow=False)
        self.cat = Actor("still_0", 320, FOOT, shadow=False)
        self.team, self.together, self.fading, self.moth, self.song, self.jumped = [], [], [], None, None, 0
        self.speed_x = self.speed_z = self.up_for = self.gone_far = self.top = self.landed = self.hops = self.stood = self.shown = 0
        # after a lost round the drums are slower and fewer people are enough
        self.tempo, self.half, self.most = TEMPO - 7 * self.lost_rounds, HALF - 3 * self.lost_rounds, MOST - 4 * self.lost_rounds
        # slower drums mean fewer 8s, so the third star costs less then
        self.goals = (self.goals[0], self.goals[1], Giants.goals[2] - (0, 0, 5, 7)[min(3, self.lost_rounds)])
        self.counting, self.learns, self.stays = False, True, None
        self.tip = KeyPlate(None, "", self.cat)
        self.spot = KeyPlate()
        self.number = Words("", 320, 170, size=3, color="#ffe27a", layer="air", alpha=0)
        self.verdict = Words("", 320, 95, size=2, plate=True, layer="air", alpha=0)
        self.wants_leap, self.chases, self.mine, self.big, self.skip, self.rears = -9, False, False, False, False, 0
        self.quiet = 0
        self.last, self.began, self.eights, self.empty, self.said, self.rang = -1, 0, 0, 0, None, -1
        self.darkness, self.cat.alpha = 0.72, 0

    # ---- the story

    def demo(self):
        self.skip = True
        yield 0.6
        while True:
            yield self.hold("space", 0.45)
            for way in ("left", "right", "right", "left"):
                yield self.hold(way, 0.5)
                yield self.hold("space", 0.1 if chance(0.4) else 0.4)
                yield self.hold(way, 0.6)

    def play(self):
        self.count_on(self.tempo - 14)
        yield 0.25
        if not self.skip:
            self.tells("Wait for the light!")
            yield from self.finds_out()
        self.darkness, self.cat.alpha = 0, 1
        self.mine = True
        if not self.skip:
            yield from self.learns_it()
        self.learns, self.counting = False, True
        self.tells(JOB)
        yield self.until(lambda: self.time > 22)
        self.count_on(self.tempo)
        for who in TEAM:
            self.run(self.arrives(*who))
            yield 9.6
        yield self.until(lambda: self.time > 60)
        yield from self.moth_sits_down()
        yield from self.all_together()

    def finds_out(self):
        """It's dark, somebody asks where the field is, and then the light goes on. He jumps, it jumps, and a whole block of people is on its feet."""
        self.voice_from(210, 130, "Where's the field?", 1.9)
        yield 1.2
        self.voice_from(440, 100, "I can't see anything.", 1.9)
        yield 1.5
        self.sound("breaker")
        self.darkness, self.cat.alpha = 0, 1
        self.shake(2, 0.15)
        self.tells("That giant is your shadow!")
        yield 1
        self.leaps(0.2)
        yield 0.75
        self.voice_from(470, 100, "Whoa!", 1.4)
        yield 0.9

    def calls(self, text):
        """Somebody calls down out of a gap between the giants, on the side where he isn't. One at a time, or nobody can read it."""
        if self.time > self.quiet and not self.moth:
            self.quiet = self.time + 2.6
            self.voice_from(180 if self.cat.x > 320 else 460, 88, text, 2.2)

    def voice_from(self, x, y, text, seconds):
        """Somebody in the stand says something."""
        who = Actor(None, x, y + 24, shadow=False)
        who.say(text, seconds)
        self.after(seconds + 0.3, who.remove)

    def learns_it(self):
        """First he only runs, until enough people are up, and they stay up. Then he only leaps, until they have yelled once."""
        self.tells("Run past the people!")
        yield self.until(lambda: self.awake() >= self.half, 12)
        if self.awake() >= self.half:
            self.sound("right")
        self.tells("Now leap when the count says 8!")
        yield self.until(lambda: self.last % 8 < 4)
        self.counting = True
        yield self.until(lambda: self.score, 14)
        yield 1.2

    def awake(self):
        return len([b for b in self.blocks if b.awake])

    def hints(self):
        """What he needs next hangs right at the giant: an arrow when too many people still sit, and Space when the 8 comes. The count is on the giant itself."""
        cat, n, now = self.cat, self.last % 8 + 1, self.time
        plays = self.mine and not self.rears
        if abs(self.speed_x) > 60 or cat.z:
            self.stood = now
        # the count
        said = now < self.shown
        if plays and self.counting and not self.moth and n > 4 and not said:
            if self.number.text != str(n):
                self.number.text, self.number.scale = str(n), 1.5
            self.number.scale = max(1, self.number.scale - self.dt * 3)
            self.number.color = "#ffffff" if n < 7 else "#ffe27a"
            self.number.alpha = 1
            self.number.x, self.number.y = clamp(cat.x, 30, 610), FOOT - cat.z - (90 if self.big else 34)          # on its dark belly, not between the legs
        else:
            self.number.alpha = 0
        # what came out of the last 8. it hangs where the count was, so the count makes room
        self.verdict.alpha = 1 if said else 0
        if said:
            self.verdict.x, self.verdict.y = clamp(cat.x, 100, 540), 95
        # the place where he has to leap
        it, tip = None, None
        if plays and self.moth:
            it = self.moth
            self.spot.x, self.spot.y = it.x, it.y - it.z - 86
        elif plays and self.stays and self.stays.ready:
            it = self.stays
            self.spot.x, self.spot.y = it.x, it.y - 78
        here = it and abs(it.x - cat.x) < 42
        key = "mouse" if self.chases else "space"
        self.spot.show(key if it else None, "Leap here", now=here)
        # the key over the giant
        few = self.awake() < self.half
        if plays and not cat.z and not said:
            if it and not here:
                if abs(it.x - cat.x) > 135:                                 # closer than that the two signs would touch
                    tip = it.x > cat.x, "Run", True
            elif it:
                pass
            elif self.big or self.counting and not few:
                if self.counting and n > 4:
                    tip = None, "Leap", n > 6
            elif few and (self.learns or now > self.stood + 1):
                tip = len([b for b in self.blocks if not b.awake and b.x > cat.x]) > len([b for b in self.blocks if not b.awake and b.x < cat.x]), "Run", True
        if not tip:
            self.tip.show()
        elif tip[0] is None:
            self.tip.show(key, tip[1], now=tip[2])
        else:
            self.tip.show("right" if tip[0] else "left", tip[1])

    def says_so(self, text, good=True):
        """One word at the giant that says what the 8 brought, and what was off about it."""
        self.verdict.text, self.verdict.color, self.shown = text, "#ffe27a" if good else "#ffb49a", self.time + 1.3

    def tells(self, text):
        self.goal_line = text
        self.on_top()

    def on_top(self):
        if self.goal_line != self.said:
            self.said = self.goal_line
            self.call(self.goal_line)

    def count_on(self, tempo):
        """The drums start again right where they are, so the count never stops."""
        if self.song:
            self.began += int(self.song.beat + 0.5)
            self.song.stop()
        self.song = self.music(COUNT, tempo, again=True)

    # ---- the count

    def update(self, dt):
        beat = self.began + int(self.song.beat) if self.song else self.last
        if beat != self.last:
            self.last = beat
            self.counts(beat % 8 + 1)
        self.he_runs(dt)
        for b in list(self.fading):
            if b.awake:
                b.alpha = min(1, b.alpha + dt * 9)
                done = b.alpha == 1
            else:
                if self.time > b.yells:
                    b.alpha = max(0, b.alpha - dt * 3.4)
                done = not b.alpha
            if done:
                self.fading.remove(b)
        moved = self.fading or self.jumped
        if self.jumped and self.time > self.jumped:
            self.jumped = 0
            for b in self.blocks:
                if b.z:
                    b.z = 0
        if moved:
            for b, end in self.ends:
                end.alpha, end.z, end.picture = b.alpha, b.z, b.picture
        for o in self.team:
            g = o.giant
            g.x = o.x
            if g.alpha != g.thin and o.home == o.x or g.thin < 1:
                g.alpha = max(g.thin, g.alpha - dt * 1.6) if g.alpha > g.thin else min(g.thin, g.alpha + dt * 1.2)
            if o.tag:
                o.tag.x = clamp(o.x, 60, 580)
        for b in self.banks:
            b.x += b.way * dt
            if abs(b.x - 320) > 18 and self.song:
                b.way = -abs(b.way) if b.x > 320 else abs(b.way)
        if self.moth:
            self.moth_flaps(dt)
        self.hints()

    def counts(self, n):
        for k, lamp in enumerate(self.lamps):
            lamp.picture = "lamp_on" if k < n else "lamp_off"
        for b in self.blocks:
            if b.awake:
                b.picture = b.looks[(n + b.across) % 2]
                b.z = 3 if n < 8 else 8
        self.jumped = self.time + (0.13 if n < 8 else 0.22)
        if n == 3:
            for p in self.paws:
                p.picture = "paw_off"
        for k, o in enumerate(self.team):
            if not o.busy and o.ready:
                # on 8 all of them throw their arms up, so everybody sees when it is
                o.giant.picture = "old_pom" if n == 8 else "old_stand"
                o.giant.hop(9 if n == 8 else 3, 0.26)
                o.hop(9 if n == 8 else 3, 0.26)
                if (n + 2 * k) % 8 == 1:
                    o.giant.flip = not o.giant.flip
        if n == 8:
            if self.mine and self.counting and not self.moth:
                self.run(self.on_eight())
            else:
                self.hops = 0                                               # leaps at the moth or next to her don't count as hopping around

    def on_eight(self):
        """Whoever is up now yells, but only for somebody who leaps. One that starts a moment after the 8 is still right, and close to it is worth one paw."""
        enough, since, cat = self.is_enough(), self.time, self.cat
        high, best = (24, 32) if self.big else (HIGH, TOP)                  # the big one doesn't get that high, or its head would be out of the picture
        self.lights(enough)
        for b in self.blocks:
            b.counted = b.awake
        early = not cat.z and since - self.landed < EARLY and self.eights + self.hops > 0
        while not cat.z and self.time < since + LATE and not self.rears:
            yield
        up = 0
        while cat.z and up <= best and cat.z >= up and not self.rears:
            up = max(up, cat.z)
            yield
        hops, self.hops = self.hops, 0
        self.eights += 1
        n, top, text = 0, False, None
        if self.rears:
            top = self.rears > 0.8
            n = enough + top if top else 0
            text = "+%d" % n if n else None
        elif not up and not early:
            text = "Leap on 8!"
        elif not enough:
            text = "Not enough people!"
        elif hops > HOPS:
            text = "Only leap on 8!"
        elif up > high:
            top = up > best
            n = enough + top
            text = "+%d" % n
        else:
            n = 1
            text = "Too early! +1" if early or self.top > high else "Hold it longer! +1"
        if n:
            self.score += n
            if n > 1 and self.eights % 2 and not self.big and self.time > 9:
                self.calls(random.choice(CALLS))
        else:
            self.sound("cloth")
        if text and self.mine:
            self.says_so(text, n and text[0] == "+")
        if top and enough:
            self.paws[2].picture = "paw_on"
            self.paws[2].pop(1.5)
            if self.mine and not self.rears:
                self.photo()
        # they sit down when they've yelled, and until then they wait for him
        for b in self.blocks:
            if n and b.counted and b.awake and self.mine:
                self.sits(b, 0.4)
        self.on_top()

    def is_enough(self):
        up = self.awake()
        return (up >= self.half) + (up >= self.most)

    def photo(self):
        """Up there right on 8. He stays in the fog for a second."""
        still = Actor(self.cat.picture, self.cat.x, self.cat.y, z=self.cat.z, flip=self.cat.flip, alpha=0.3 if self.big else 0.75, shadow=False)
        self.burst("stars", (self.cat.x, FOOT - self.cat.z - 40), 12)
        self.sound("shutter")
        self.run(self.fades(still, 1.1))

    def fades(self, it, seconds, stays=0.3):
        yield stays
        was, since = it.alpha, self.time
        while self.time < since + seconds:
            it.alpha = was * (1 - (self.time - since) / seconds)
            yield
        it.remove()

    def lights(self, n):
        for k in range(2):
            on = "paw_on" if k < n else "paw_off"
            if self.paws[k].picture != on:
                self.paws[k].picture = on
                if on == "paw_on":
                    self.paws[k].pop(1.4)

    # ---- the people in the stand

    def gets_up(self, b):
        if b.awake:
            return
        b.awake, b.z = True, 6
        self.jumped = self.jumped or self.time + 0.13
        if b not in self.fading:
            self.fading.append(b)
        if self.rang < self.time - 0.25:                # shoes on the bleachers, because they all get up
            self.rang = self.time
            self.sound("step_metal")
        if self.awake() in (self.half, self.most):
            self.lights(self.is_enough())

    def sits(self, b, soon=0):
        b.awake, b.yells = False, self.time + soon
        if b not in self.fading:
            self.fading.append(b)

    def sees(self, left, right, top, bottom):
        """Everybody behind this part of the picture gets up."""
        for t, (a, b) in enumerate(TIERS):
            if min(bottom, b) - max(top, a) > SEEN:
                for c in range(max(0, int(left // WIDE)), min(ACROSS, int(right // WIDE) + 1)):
                    self.gets_up(self.stand[t][c])

    def ring(self, x, y, far):
        for b in self.blocks:
            if (b.x - x) ** 2 + (b.y - 22 - y) ** 2 < far * far:
                self.gets_up(b)

    # ---- him and his shadow

    def press(self, key):
        if key in ("space", "up"):
            self.wants_leap = self.time

    def click(self, x, y, thing):
        self.wants_leap = self.time

    def holds_on(self):
        return self.held("space") or self.held("up") or self.mouse_down

    def leaps(self, hold=None, ready=1):
        self.speed_z, self.up_for, self.top, self.wants_leap = (205 if self.big else UP) * (0.5 + 0.5 * ready), LONGEST * (1 - ready), 0, -9
        self.cat.z = 0.1
        self.hops += 1
        self.for_long = hold
        self.sound("whoosh")

    for_long = None

    def he_runs(self, dt):
        cat, way = self.cat, 0
        if self.mine:
            way = self.arrows[0]
            if way:
                self.chases = False
            elif self.mouse_moved or self.mouse_down:
                self.chases = True
            if self.chases and self.mouse and not way:
                way = clamp((self.mouse[0] - cat.x) / 22, -1, 1)
            if self.rears:
                way = 0
            if cat.z == 0 and not self.rears:
                ready = min(1, (self.time - self.landed) / READY)
                if self.time - self.wants_leap < 0.13 and (ready == 1 or not self.holds_on()):
                    self.leaps(ready=ready)
                elif self.holds_on() and self.time - self.wants_leap < 0.13 + READY:
                    self.wants_leap = max(self.wants_leap, self.time - 0.1)     # he held it a little too early, so it goes off as soon as it can
        self.speed_x += clamp(way * RUN - self.speed_x, -PUSH * dt, PUSH * dt)
        room = 150 if self.big else 24
        cat.x = clamp(cat.x + self.speed_x * dt, room, 640 - room)
        if cat.x in (room, 640 - room):
            self.speed_x = 0
        if cat.z and not self.rears:
            up = self.speed_z > 0 and self.up_for < LONGEST and (self.up_for < self.for_long if self.for_long else self.holds_on())
            self.up_for = self.up_for + dt if up else 9
            self.speed_z -= (FLOAT if up else FALL) * dt
            cat.z = max(0, cat.z + self.speed_z * dt)
            self.top = max(self.top, cat.z)
            if not cat.z:
                self.lands()
        if self.big and not self.mine:
            return
        self.looks(dt)
        if self.mine and not self.rears:
            wide, tall = (115, 96 + 2 * cat.z) if self.big else (SIDE, 60 if cat.z else 70)
            self.sees(cat.x - wide, cat.x + wide, FOOT - (0 if self.big else cat.z) - tall, FOOT - (0 if self.big else cat.z))

    def looks(self, dt):
        """The right picture of him and of the giant."""
        cat, thor, fast = self.cat, self.thor, abs(self.speed_x)
        if fast > 20:
            cat.flip = self.speed_x < 0
        self.gone_far += fast * dt
        if self.rears:
            pass                                                            # roars() looks after its head
        elif cat.z:
            if self.big:
                cat.picture = BIGS[1 if self.speed_z > -60 else 6]
            else:
                cat.picture = RUNS[1 if self.speed_z > 60 else 0 if self.speed_z > -160 else 13]
            cat.angle = clamp(self.speed_z / 26, -13, 13) * (1 if cat.flip else -1)
        elif self.big:
            cat.picture = BIGS[int(self.gone_far / 38) % 8] if fast > 30 else BIGS[0]
        else:
            cat.picture = RUNS[int(self.gone_far / 13) % 16] if fast > 40 else STANDS[int(self.time * 7) % 8]
        if cat.z <= 0:
            cat.angle = 0
        thor.x, thor.z = cat.x, max(0, cat.z) / 3
        self.halo.x, self.halo.z, self.halo.alpha = cat.x, cat.z - (20 if self.big else 60), cat.alpha
        thor.face = "north" if fast < 40 else None
        if not self.band.gone:
            self.band.x, self.band.alpha = cat.x, max(0, 1 - cat.z / 40)
        for who in self.together:
            if self.big:
                who.x, who.y, who.z = cat.x + who.dx, GRASS + who.dy + 6 * self.rears, max(0, cat.z) / 4

    def lands(self):
        self.landed = self.time
        cat, on = self.cat, self.song and abs((self.song.beat + 0.5) % 1 - 0.5) < 0.17
        self.shake(2 if self.top < 80 else 4, 0.18)
        self.sound("giant_lands")
        self.burst("dust", (cat.x - 30, FOOT), 5)
        self.burst("dust", (cat.x + 30, FOOT), 5)
        self.burst("dust", (self.thor.x, GRASS), 3)
        self.splashes(cat.x, min(1, self.top / 110), 130 if self.big else 44)
        if self.top > 80:
            for side in (-1, 1):
                it = Actor(random.choice(("pom_teal", "pom_white")), cat.x + side * 34, 200, shadow=False)
                it.toss(cat.x + side * random.randint(50, 90), 204, 0.8, random.randint(50, 80))
                self.run(self.fades(it, 0.2, 0.65))
        self.ring(cat.x, 185, (SIDE + 0.42 * self.top) * (1.35 if on else 1))
        for o in self.team:
            if o.ready and abs(o.x - cat.x) < 42 and not self.big:
                self.run(self.remembers(o))

    def splashes(self, x, much, wide):
        """the fog flies up on both sides where something that heavy comes down. it's behind the giants, because nothing lies on a shadow"""
        for side in (-1, 1):
            for k in range(1 + (much > 0.6)):
                it = Actor(random.choice(PUFFS), x + side * (wide + 16 * k), FOOT - 3, z=2, shadow=False, alpha=0.9, scale=0.4 + 0.3 * much, flip=side < 0)
                it.toss(x + side * (wide + 40 + 60 * much + 26 * k), FOOT - 3, 0.75, 16 + 44 * much * (1 - 0.5 * k))
                it.grow(0.8 + 0.6 * much, 0.7)
                self.run(self.fades(it, 0.5, 0.2))

    # ---- the old team

    def arrives(self, *who):
        o = Old(*who)
        for other in self.team:
            other.hush()                                                    # only one of them talks at a time
        self.quiet = self.time + 4.5
        self.team.append(o)
        self.run(self.comes_up(o.giant))
        o.glide(o.home, GRASS - 7, 1.5)
        self.run(self.says_hello(o))
        yield 1.5
        o.face = "north"
        o.ready = True
        o.star.alpha = 1
        if len(self.team) == 1:
            self.tells("Leap right next to her!")
            self.counting = False                                           # only one thing at a time, so the 8 waits
            yield 1.6                                                       # the sign waits until she has said her line
            self.stays = o
            yield self.until(lambda: o.busy or self.time > 32)
            self.stays = None
            self.tells(JOB)
            yield self.until(lambda: self.last % 8 < 4)
            self.counting = True

    def says_hello(self, o):
        """Not while somebody dances, or the name of the dance hangs on top of her words."""
        yield 0.7                                                           # when she's still at the edge, half of her words are cut off
        yield self.until(lambda: not any(other.busy for other in self.team), 4)
        if not any(other.busy for other in self.team) and not self.moth:
            self.quiet = max(self.quiet, self.time + 3)
            o.say(o.line, 3)

    def comes_up(self, giant):
        while giant.alpha < 1:
            giant.alpha = min(1, giant.alpha + 0.02)
            yield

    def remembers(self, o):
        """She does the dance she remembers, and so does her giant."""
        step, o.ready, o.busy, o.star.alpha = 60 / self.tempo, False, True, 0.25
        o.hush()                                                            # the name of the dance comes where her words are
        o.tag = Words(o.name, o.x, 208, size=2, color="#ffe27a", plate=True)          # over her own head, so it's never on the giant that dances
        yield from getattr(self, "does_" + o.dance)(o, step)
        o.tag.remove()
        o.tag = None
        o.giant.picture = "old_stand"
        if chance(0.35):
            self.calls("Mom, I can see you!")
        elif chance(0.7) and self.time > self.quiet:
            self.quiet = self.time + 2.3
            o.say(random.choice(AFTER), 2)
        o.busy = False
        yield 6.5
        if self.moth or self.big:
            return
        o.ready = True
        o.star.alpha = 1
        o.hop()

    def does_kick(self, o, step):
        for way in (False, True, False):
            o.giant.picture, o.giant.flip = "old_kick", way
            o.hop(10, 0.3)
            self.sees(o.x - 50, o.x + 50, 40, 212)
            yield step * 0.7
            o.giant.picture = "old_stand"
            yield step * 0.3

    def does_pom(self, o, step):
        o.giant.picture = "old_pom"
        for k in range(6):
            o.giant.flip = k % 2 == 1
            o.giant.hop(5, 0.2)
            self.ring(o.x, 110, 45 + 16 * k)
            if k % 2:
                o.hop(8, 0.25)
            yield step / 2

    def does_march(self, o, step):
        way = 1 if o.x < 320 else -1
        o.giant.picture = "old_march"
        for k in range(8):
            o.giant.flip = k % 2 == 1
            o.glide(o.home + way * 42 * (k + 1), o.y, step / 2)
            self.sees(o.x - 20, o.x + 20 + way * 20, 158, 212)
            self.sound("step_grass")
            yield step / 2
        self.run(self.goes_back(o))

    def goes_back(self, o):
        yield o.glide(o.home, o.y, 1.6)
        o.face = "north"

    def does_freeze(self, o, step):
        o.giant.picture = "old_freeze"
        for k in range(6):
            o.glide(o.home - 32 * (k + 1), o.y, step / 2)
            o.giant.hop(10, step / 2)
            self.sees(o.x - 45, o.x + 45, 112, 212)
            yield step / 2
        self.run(self.goes_back(o))

    # ---- the moth

    def moth_sits_down(self):
        """A moth sits down on one of the lamps, and its shadow is as wide as a third of the field. Whoever is behind it sits down again."""
        self.tells("Leap at the moth!")
        for o in self.team:
            o.ready, o.giant.thin, o.star.alpha = False, 0.22, 0.25
        self.moth = Actor("wings_0", -110, FOOT + 1, z=30, shadow=False, hits=0, flaps=0, safe=0)
        self.sound("wings")
        yield self.moth.glide(200, FOOT + 1, 1.4)
        yield self.until(lambda: self.moth.hits >= 3, 17)
        yield from self.on_his_nose()

    def moth_flaps(self, dt):
        m = self.moth
        m.flaps += dt * 7
        m.picture = ("wings_0", "wings_1", "wings_2", "wings_1")[int(m.flaps) % 4]
        high = m.y - m.z - 70
        for b in self.blocks:
            if b.awake and abs(b.x - m.x) < 88 and abs(b.y - 22 - high) < 52:
                self.sits(b)
        if self.cat.z and self.time > m.safe and abs(self.cat.x - m.x) < 52 and abs(FOOT - self.cat.z - 30 - high) < 46:
            self.hits_moth()

    def hits_moth(self):
        m = self.moth
        m.hits += 1
        self.score += 1
        self.says_so("+1")
        m.safe = self.time + 1.2
        self.shake(4)
        self.sound("wings")
        self.sound("right")
        self.burst("smoke", (m.x, m.y - m.z - 70), 10)
        x, z = ((474, 42), (166, 26), (166, 26))[m.hits - 1]                # never in the middle, because the board hangs there
        m.wiggle()
        was = m.x, m.y - m.z - 70
        self.after(0.05, self.ring, was[0], was[1], 125)
        m.toss(x, FOOT + 1, 1, 24, z)

    def on_his_nose(self):
        """The moth flies off the lamp and gets as small as it is, and then it sits down right on his nose."""
        m, self.moth, self.mine, thor = self.moth, None, False, self.thor
        self.goal_line = None
        self.tells("The moth sits down on your nose!")
        m.grow(0.12, 0.8)
        yield m.glide(thor.x, GRASS, 0.8)
        m.remove()
        thor.face = "south"
        self.little = Actor("fog_tiny", thor.x, GRASS + 1, z=26, shadow=False)
        self.sound("pop")
        yield 0.5
        self.sound("aww")
        for b in self.blocks:
            self.gets_up(b)
        self.floats((self.cat.x, 120), "Awww!")
        yield 1.3
        self.little.toss(thor.x + 60, 180, 1.2, 40)
        self.run(self.fades(self.little, 0.6, 0.6))
        thor.face = "north"

    def floats(self, at, text):
        self.float(text, at, "good")

    # ---- everybody together

    def all_together(self):
        """The lamps flicker, everybody crowds around him, and the shadow of all of them is one panther as big as the stand."""
        self.mine = False
        self.tells("Everybody together! Leap on 8!")
        for o in self.team:
            self.run(self.fades(o.giant, 0.5, 0))
            o.star.remove()
            o.ready = False
        self.run(self.fades(self.cat, 0.5, 0))
        for dark in (0.7, 0.25, 0.8):
            self.darkness = dark
            self.sound("switch")
            yield 0.16
        old, self.team = self.team, []
        for k, (dx, dy) in enumerate(HEAP):
            side = -1 if dx < 0 else 1
            who = old[k] if k < len(old) else Actor(CROWD[k], 320 + side * 370, GRASS + dy)
            who.dx, who.dy = dx, dy
            self.together.append(who)
            self.run(self.joins(who))
        self.speed_x = 0
        self.thor.glide(320, GRASS, 0.8)
        yield 1.1
        self.count_on(self.tempo + 6)
        self.darkness = 0
        self.cat = Actor("big_0", 320, FOOT, shadow=False, scale=0.4)
        self.sound("breaker")
        self.sound("gasp")
        yield self.cat.grow(1, 0.4)
        self.shake(6, 0.4)
        self.big = self.mine = True
        self.hops = 0
        self.tip.who, self.tip.aside = self.cat, (0, 56)
        # the board hung behind the giants so far, but behind this one nobody would see it anymore
        for it in [self.board] + self.paws:
            it.y, it.z = it.y + 5, it.z + 5
        first = self.eights
        yield self.until(lambda: self.eights >= first + 4)
        yield from self.roars()

    def joins(self, who):
        yield who.glide(320 + who.dx, GRASS + who.dy, random.uniform(0.7, 1.05))
        who.face = "north"

    def roars(self):
        """They all go closer to the lamp for as long as he holds on, so the shadow gets bigger and bigger, until only its head fits into the fog. On 8 it roars, and the fog flies away."""
        self.tells("Hold Space!")
        key = Key("space", 320, 190)
        while self.last % 8 > 1 or self.cat.z:
            key.x, key.alpha = self.cat.x + 48, 0 if self.holds_on() else 1
            yield
        # the big one turns around to us. the board would hang right in front of its head
        self.rears, self.speed_x, body = 0.01, 0, self.cat
        self.cat = head = Actor("head_0", body.x, FOOT + 1, shadow=False, alpha=0, scale=0.3)
        body.grow(0.6, 0.45)
        for it in [body, self.board] + self.paws:
            self.run(self.fades(it, 0.4, 0))
        while self.last % 8 != 7:
            near = self.rears
            if self.holds_on():
                self.rears = min(1, near + self.dt / 2.2)
            head.alpha = min(1, head.alpha + self.dt * 3)
            self.is_big(0, 0.4 + 0.42 * near)
            head.x += clamp(320 - head.x, -170 * self.dt, 170 * self.dt)
            key.x, key.y, key.alpha = head.x + 60 + 60 * near, 186, 0 if self.holds_on() else 1
            if near > 0.2:
                self.sees(320 - 620 * near, 320 + 620 * near, FOOT - 170 * near, FOOT)
            if near > 0.4:
                self.shake(1 + 2 * near, 0.1)
            yield
        self.mine, self.goal_line, much = False, None, 0.62 + 0.26 * self.rears
        key.remove()
        self.song.stop()
        self.song = None
        self.freeze(0.1)
        yield
        self.sound("roar")
        self.shake(10, 1.3)
        flash = Actor("fog_halo", 320, FOOT + 2, z=-40, shadow=False, scale=0.3)
        flash.grow(2.4, 0.5)
        self.run(self.fades(flash, 0.5, 0.05))
        self.run(self.fades(self.halo, 0.7, 0.3))
        for k in (1, 2, 3):
            self.is_big(k, 0.82 * self.rears + much * (1 - self.rears))
            yield 0.04
        for k, b in enumerate(self.banks):
            b.way = 560 if k % 2 else -560
        for k in range(4):
            self.run(self.blows(k * 0.2))
        for b in self.blocks:
            self.after(0.1 + abs(b.x - 320) / 700, b.hop, 12, 0.34)
        for k in range(12):
            self.after(0.05 * k, self.flies, k)
        clear = Actor("fog_clear", 320, 342, layer="floor", shadow=False, alpha=0)
        since, wide = self.time, head.scale
        while self.time < since + 1.35:
            k = self.time - since
            self.is_big(2 if int(k * 24) % 4 == 3 else 3, wide + (much - wide) * min(1, k * 8) + 0.03 * k)      # its jaw trembles
            head.x = 320 + random.uniform(-2, 2)
            clear.alpha = clamp((k - 0.45) / 0.9, 0, 1)
            yield
        self.band.remove()
        self.run(self.fades(head, 0.6, 0))
        clear.alpha = 1
        for b in self.blocks:
            self.gets_up(b)
        # nobody says anything for a second, and then all of them do
        yield 1.3
        yield from self.last_picture()

    def is_big(self, k, size):
        """one of the four heads, that big. its chin always stays down in the fog"""
        self.cat.picture, self.cat.scale, self.cat.z, self.cat.flip = HEADS[k], size, -SHUT[k] * size - 7, False

    def flies(self, k):
        """what the roar takes along: clouds from behind the head, and pom-poms and hats out of the first row"""
        way, cloud = -1 if k % 2 else 1, k % 3 > 0
        it = Actor(random.choice(PUFFS) if cloud else random.choice(("pom_teal", "pom_white", "straw-hat")), 320 + way * 60, FOOT - 1 if cloud else FOOT + 4, z=60, shadow=False, alpha=0.9, scale=0.7)
        it.toss(320 + way * random.randint(220, 440), it.y, 0.8, random.randint(40, 110))
        it.grow(1.3 if cloud else 1, 0.8)
        self.run(self.fades(it, 0.4, 0.45))

    def blows(self, wait):
        yield wait
        ring = Actor("fog_ring", 320, 190, shadow=False, alpha=0.7, scale=0.2)
        self.run(self.fades(ring, 0.7, 0.1))
        yield ring.grow(2.6, 0.8)

    def last_picture(self):
        self.voice_from(470, 100, "There you are!", 2.2)
        for k, who in enumerate(self.together):
            side = 1 if who.dx > 0 else -1
            who.glide(320 + ENDS[k][0], GRASS + ENDS[k][1], 0.5)
        self.thor.glide(320, GRASS, 0.5)
        yield 0.5
        self.thor.face = "south"
        for who in self.together:
            who.face = "south"
        self.cheer(self.together + [self.thor], 3.4)
        for k in range(16):
            self.after(0.08 * k, self.throws)
        for back in (False, True, False):
            for c in range(ACROSS):
                for t in range(3):
                    self.stand[t][15 - c if back else c].hop(13, 0.36)
                yield 0.05
        # somebody in the back row, or the bubble would lie on their heads
        min(self.together, key=lambda who: (who.y, abs(who.x - 320))).say("Same time next year?", 2.4)
        yield 1.4
        self.finish("Everybody saw you!" if self.score >= self.goals[0] else "At least the moth likes you!", "You got %s." % ("1 paw" if self.score == 1 else "%d paws" % self.score))

    def throws(self):
        """Pom-poms and hats fly down out of the stand."""
        x = random.randint(60, 580)
        it = Actor(random.choice(("pom_teal", "pom_white", "straw-hat")), x, random.randint(100, 190), shadow=False)
        it.toss(x + random.randint(-60, 60), random.randint(226, 262), 0.9, 60)
