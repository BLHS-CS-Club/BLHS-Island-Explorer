"""Year 2. JV in the rain, in the evening. Thor is the catcher: he picks where the ball goes, and he makes it look good."""
import math
import random

from minigame import Actor, KeyPlate, Words, chance, clamp, pictures

from plate import Field, coming, fade_words, leaving, mix, whole

BOX = 322, 156                                         # the middle of the strike box
WIDE, TALL = 60, 58                                    # half of it
MOUND = 322, 150
SECOND, FIRST, THIRD = (336, 124), (600, 146), (26, 148)
CATCH, POP = 50, 17                                    # that close to the middle of the glove he has it, and that close it makes a really good noise
EMPTY, FULL = 950, 680                                 # how fast the glove gets around, and how fast with a ball in it
STEP = 92, 88                                          # an arrow key takes it this much further
DEEP = 2.7
RUN = 3.9                                              # so many seconds the runner needs
HOME = 186                                             # there the feet of whoever slides are on the plate
BATTER = 126                                           # where they stand
OUTS = 6                                               # two innings
STARS = 2, 5, 6
BESIDE = 396, 176                                      # there it says what was off, right of the box
AIR, FRONT = 380, 400                                  # the glove, and what's in front of it
GOLD, WHITE, RED = "#ffd84a", "#f4f0e2", "#ff7a5c"

whole(100, 104, "jv_mate_set jv_mate_up jv_mate_over jv_mate_side jv_mate_done jv_mate_mud")
whole(290, 262, "jv_red jv_braids jv_braids_high jv_braids_low jv_short")
whole(340, 330, "jv_giant jv_giant_swing")
whole(100, 96, "jv_mitt jv_mitt_ball")
whole(352, 352, "jv_rain jv_gust")
pictures("jv_runner.png", 36, 54, "run_1 run_2 run_3 run_4 run_5 run_6", whole=True)
pictures("jv_near.png", 50, 77, "near_1 near_2 near_3 near_4 near_5 near_6", whole=True)
pictures("jv_bits.png", 16, 16, "bit_1 bit_2 bit_3 bit_4 bit_5 bit_6")
pictures("jv_beams.png", 640, 300, "beam_1 beam_2 beam_3 beam_4 beam_5 beam_6", whole=True)
pictures("jv_beams_one.png", 640, 300, "lone_1 lone_2 lone_3 lone_4 lone_5 lone_6", whole=True)

# where the ball gets to when the batter only watches, counted from the middle of the box. Every one is outside of it
SPOTS = [(94, 10), (-14, -88), (86, 66), (-72, 86), (96, -44), (20, 92), (-78, -84)]
SCARED = ["Whoa!", "Not my face!", "Is it over?", "I closed my eyes."]
# who leans over him at the end, where, and what he says. The first two are upright enough to read them well
PALS = [(1, 150, 240, "Did he get it?"), (6, 500, 240, None), (4, 70, 142, None), (3, 574, 142, "He got it!"), (2, 172, 52, None), (5, 472, 52, None)]
MISSED = [(who, x, y, "Almost!" if who == 3 else says) for who, x, y, says in PALS]
WHAT = ["That was outside!", "What?", "Are you serious?", "No way."]


class Flight:
    """One ball on its way to the glove. At the end it gets big fast, and it pulls a bit of light behind it."""

    def __init__(self, hand, to, seconds, bend=(0, 0)):
        self.hand, self.to, self.goal, self.seconds, self.bend = hand, list(to), to, seconds, bend
        self.time, self.speed = 0, 1                   # speed is slow motion, only for the ball
        self.over = self.touched = False
        self.drag = 300                                # so fast it can still change where it goes
        self.dirt = None                               # where it jumps to when it hits the ground first
        self.past = []
        self.tail = [hang(Actor("baseball", shadow=False, layer="air", alpha=0.32 - 0.09 * k, tint="#ffe2a0"), *hand, FRONT - 1) for k in range(3)]
        self.ball = hang(Actor("baseball", shadow=False, layer="air"), *hand, FRONT)
        self.place()

    @property
    def far(self):
        return self.time / self.seconds

    def step(self, dt):
        self.time += dt * self.speed
        for i in (0, 1):                               # the wind takes it along bit by bit
            self.to[i] += clamp(self.goal[i] - self.to[i], -self.drag * dt, self.drag * dt)
        self.place()

    def place(self):
        f = clamp(self.far, 0, 1)
        k, size = coming(f, DEEP)
        if self.touched:                               # from the bat on it's right in front of us
            k, size = f, 0.8 + 0.25 * f
        late = max(0, 1 - f ** 3) * k
        self.x, self.y = mix(self.hand[0], self.to[0], k) + self.bend[0] * late, mix(self.hand[1], self.to[1], k) + self.bend[1] * late
        self.past = (self.past + [(self.x, self.y, size)])[-10:]
        self.ball.scale, self.ball.angle = size, self.time * 700
        hang(self.ball, self.x, self.y + 14 * size, FRONT)
        for i, one in enumerate(self.tail):
            x, y, size = self.past[max(0, len(self.past) - 1 - 3 * (i + 1))]
            one.scale = size * (0.92 - 0.12 * i)
            hang(one, x, y + 14 * one.scale, FRONT - 1)

    def ends(self):
        self.over = True
        for one in self.tail + [self.ball]:
            one.remove()


def hang(actor, x, y, front):
    """Puts something at a place on the screen, and front says who it's in front of. With a joint in the middle the place is its middle."""
    actor.x, actor.y, actor.z = x, front, front - y
    return actor


class Catcher(Field):
    title = "Behind the Plate"
    how = "Catch the ball and pull it into the box before the umpire looks. Three strikes and he's out. Get all 6 out!"
    controls = [("mouse", "your glove, click to throw"), ("arrows", "your glove"), ("space", "throw to second")]
    goals = tuple("Get %d of them out" % n if n < OUTS else "Get all %d out" % n for n in STARS)
    scene = "jv_night"
    sounds_like = "rain"
    school = "On JV and the C team one extra person can bat."
    moves = [("sway", 40, 0, 90, 134), ("sway", 356, 30, 60, 104), ("sway", 452, 0, 70, 134), ("sway", 560, 0, 90, 134), ("glitter", 440, 180, 190, 24), ("glitter", 40, 180, 130, 24)]

    def start(self):
        self.pitcher = Actor("jv_mate_set", *MOUND, shadow=False)
        self.second = Actor("jv_kid_set", *SECOND, shadow=False)
        self.batter = Actor("jv_red", BATTER, 330, shadow=False)
        self.corners = []
        for i, (a, b) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            it = hang(Actor("corner", shadow=False, joint="middle", angle=90 * i), BOX[0] + a * WIDE, BOX[1] + b * TALL, 160 if b < 0 else 240)
            it.way = a, b
            self.corners.append(it)
        self.umpire = Actor("jv_ump_open", 576, 298, layer="screen", shadow=False)
        self.board = Actor("jv_board", 556, 95, shadow=False)
        rows = (("BALLS", 3, 49), ("STRIKES", 2, 63), ("OUTS", OUTS, 77))
        self.says = [Words(t, 502, y, color="#cfe6da") for t, n, y in rows]
        self.bulbs = {t: [hang(Actor("jv_bulb", shadow=False), 531 + 12 * i, y - 2, 96) for i in range(n)] for t, n, y in rows}
        self.number = Words("7", 611, 71, size=2, color="#ffe9b0")
        self.x, self.y = 322, 236
        self.cell = [0, 1]                             # where the arrow keys have put it, counted from the box
        self.mitt = hang(Actor("jv_mitt", layer="air", shadow=False), 322, 282, AIR)
        self.arm = Actor("jv_arm", shadow=False, joint="top")
        self.mitt.attach(self.arm, 3, -22, behind=True)
        self.arc = hang(Actor("jv_arc", layer="air", shadow=False, alpha=0, joint="middle"), 322, 124, 20)
        self.ring = hang(Actor("jv_ring", layer="air", shadow=False, alpha=0, joint="middle"), 322, 236, AIR - 1)
        self.drops = [hang(Actor("jv_rain", layer="air", shadow=False), -400, 0, FRONT + 5) for _ in range(6)]
        self.beam = hang(Actor("beam_1", layer="air", shadow=False), 320, 300, 10)
        self.ball = self.held = self.runner = self.thrown = None
        self.mousing = self.learned = self.hides = False
        self.part = "wait"                             # what there is to do right now: frame, choose, touch, throw, wind or sky
        self.zone = None                               # high or low, where the batter is going to swing
        self.swung = self.result = None
        self.balls = self.strikes = self.outs = 0
        # 0 is as it is, 4 is a lot slower. Every miss makes it slower, and every strike a bit less so
        self.lost = self.missed = min(2, self.lost_rounds)
        self.taps = []                                 # when he pressed a key
        self.can = {}                                  # how often in a row he got each thing right
        self.aimed = self.shown = None                 # where the next ball gets to, and where the ring is if he sees one
        self.mark = hang(Actor("jv_ring", layer="air", shadow=False, alpha=0, joint="middle"), 322, 236, AIR - 2)
        self.tip = KeyPlate("space", "Throw")
        self.tip.show()
        self.reason, self.told = Words("", *BESIDE, size=2, plate=True, layer="air", alpha=0), 0
        self.tick, self.fast, self.fallen, self.gusty, self.push = 0, 0, 0, 0, [0, 0]
        self.blink = 1.0
        self.glasses = False
        for k in range(4):
            self.after(k * 0.23, self.run, self.puddles())
        self.run(self.breath())
        self.run(self.thunder())
        self.falls(0)

    # ---- the evening

    def falls(self, dt):
        """The rain is six pieces that fit onto each other. The wind blows it almost flat."""
        self.tick += dt
        if self.hides:
            return
        self.fallen = f = (self.fallen + 1.25 * dt) % 1
        slant = 3.2 * self.gusty if self.gusty else -0.22
        for n, one in enumerate(self.drops):
            i, j = n % 3, n // 3
            one.picture, one.flip = "jv_gust" if self.gusty else "jv_rain", self.gusty < 0
            hang(one, slant * 352 * (j + f) % 352 - 176 + 352 * i, 352 * (j + f), FRONT + 5)
        self.beam.picture = (self.rays + "_%d") % (int(self.tick * 15) % 6 + 1)

    def puddles(self):
        while True:
            x, y = random.choice(((90, 188), (60, 160), (210, 146), (150, 170), (430, 146), (500, 194), (560, 190), (470, 200), (610, 162), (200, 240), (330, 239)))
            ring = hang(Actor("ring", scale=0.12, alpha=0 if self.hides else 0.6, layer="floor", shadow=False), x + random.randint(-36, 36), y + 6, 343)
            ring.grow(0.5, 0.55)
            for k in range(6):
                yield 0.09
                ring.alpha *= 0.66
            ring.remove()
            yield random.uniform(0, 0.3)

    def breath(self):
        """It's cold, so you can see it."""
        while True:
            for who, dx, dy in ((self.pitcher, 6, -44), (self.batter, 34, -148)):
                if not self.hides and who.alpha:
                    puff = hang(Actor("puff", shadow=False, scale=0.5, alpha=0.4, tint="#c8d4ee"), who.x + dx, who.y + dy, who.y + 1)
                    puff.glide(puff.x + 14, puff.y - 9, 0.9)
                    puff.grow(1, 0.9)
                    self.after(0.45, setattr, puff, "alpha", 0.2)
                    self.after(0.9, puff.remove)
                yield random.uniform(0.7, 1.2)

    def thunder(self):
        while True:
            yield random.uniform(9, 14)
            if not self.hides:
                yield from self.lightning()

    def lightning(self, name="jv_flash"):
        bolt = Actor(name, 320, 342, layer="floor", shadow=False)
        for a in (0.95, 0.25, 0.8, 0.4, 0.15):
            bolt.alpha = a
            yield 0.06
        bolt.remove()
        self.after(0.5, self.sound, "storm")

    # ---- what helps him

    def helps(self, what):
        """He sees the ring and the key until he has done it twice, and again after every miss."""
        return self.can.get(what, 0) < 2 + 2 * self.lost

    def did(self, what, right):
        self.can[what] = self.can.get(what, 0) + 1 if right else 0
        self.missed = max(self.lost, self.missed - 1) if right else min(4, self.missed + 2)

    def slower(self):
        return 1 + 0.15 * self.missed + 0.1 * self.lost

    def why(self, text, seconds=1.5):
        """What was off, right next to the box, because that's where he looks."""
        self.reason.text, self.reason.color, self.reason.alpha = text, "#ffe3b8", 1
        self.reason.x = BESIDE[0] + 8 + len(text) * 4.5
        self.told = self.time + seconds

    @property
    def wild(self):
        """Somebody who hits every key. Nobody catches anything with a glove that does that."""
        return len(self.taps) > 3 and self.time - self.taps[-4] < 0.6

    def beside_it(self, to):
        """Where the glove was, next to where it should have been."""
        x, y = self.x - to[0], self.y - to[1]
        if self.wild:
            self.why("One key at a time")
        elif abs(x) > abs(y):
            self.why("Glove too far %s" % ("right" if x > 0 else "left"))
        else:
            self.why("Glove too %s" % ("low" if y > 0 else "high"))

    def wanted(self):
        """Where the glove should go now, what the key for it is called, and if there's a ring around that place."""
        b, part = self.ball, self.part
        if part == "sky":
            return (self.spot, "Move", False) if self.dot.scale > 0.12 else None
        if self.held:
            if part == "frame" and self.helps("pull") and not self.inside():
                return BOX, "Pull in", False
            if part == "home" and self.slider:
                return (clamp(self.slider.x + 60, 230, 260), 250), "Tag him", True
            return None
        if part == "choose" and not self.swung:
            if self.zone and self.helps("choose"):
                return ((322, 244), "Hold low", True) if self.zone == "high" else ((322, 80), "Hold high", True)
        elif b and not b.over:
            if b.touched or part == "wind" or part != "choose" and not b.dirt and self.helps("catch"):
                return b.goal, "Move", True
        elif self.aimed and self.helps("catch"):
            return self.aimed, "Move", True
        return None

    def hints(self):
        """A ring where the glove should be, and the arrow key that gets it there. With the mouse the ring is enough."""
        if self.told and self.time > self.told:
            self.told = self.reason.alpha = 0
        want = None if self.center else self.wanted()
        self.shown = want[0] if want and want[2] else None
        if self.shown:
            x, y = self.shown
            b = self.ball
            left = 1 - b.far if b and not b.over else 1
            near = math.sqrt((x - self.x) ** 2 + (y - self.y) ** 2) < CATCH
            self.mark.alpha, self.mark.tint = 0.95, GOLD if near else None
            self.mark.scale = 0.5 + 0.2 * left
            self.mark.angle += 1
            hang(self.mark, x, y, AIR - 2)
        elif self.mark.alpha:
            self.mark.alpha = 0
        key = None
        if self.held and self.part == "throw":
            key, word = "space", "Throw"
        elif want and not self.mousing:
            word = want[1]
            x, y = (int(clamp(round((a - b) / c), -1, 1)) for a, b, c in zip(want[0], BOX, STEP))
            x, y = x - self.cell[0], y - self.cell[1]
            key = "right" if x > 0 else "left" if x < 0 else "down" if y > 0 else "up" if y < 0 else None
        if key:
            self.tip.show(key, word)
            # on the side he has to go to, and below the face of the pitcher
            self.tip.x = self.x + (-88 if key == "left" else 88)
            self.tip.y = clamp(self.y + 8, 158, 186 if self.tip.x > 440 else 260)
        else:
            self.tip.show()

    # ---- the story

    def play(self):
        yield 0.3
        yield from self.scared()
        yield from self.swinger()
        yield from self.stealing()
        for _ in range(4 - self.outs - self.safe_ones):     # the one on first base never ran, so nobody got him
            self.got_away()
        yield from self.steals_home()
        yield from self.giant()
        got = yield from self.straight_up()
        yield from self.the_end(got)

    def comes(self, picture, number):
        """The next one steps up to the plate."""
        self.balls = self.strikes = 0
        self.zone = self.swung = None
        self.count()
        if self.batter.picture != picture:
            self.batter.x, self.batter.picture = -90, picture
            self.number.text = number
            self.number.pop(1.5)
            wait = self.new_star()
            yield self.batter.glide(BATTER, self.batter.y, 0.45)
            yield max(0.05, wait - 0.45)

    def goes(self, out, text):
        """And he leaves again."""
        if out:
            self.out(text)
        else:
            self.got_away()
        yield 0.75
        self.batter.picture = self.batter.picture.split("_h")[0].split("_l")[0]
        self.batter.angle = 0
        yield self.batter.glide(-130, self.batter.y, 0.4)

    def out(self, text):
        self.outs += 1
        self.what = "Catch the ball"                   # that one's done, whatever it was
        self.goal_line()
        self.count()
        self.stamp(text, GOLD)
        self.umpire.picture = "jv_ump_call"
        self.umpire.hop(16)
        self.after(0.25, self.sound, "infield")        # they need a moment to see it too
        self.pitcher.hop(14)
        self.second.hop(10)
        self.log = self.log + (self.who,)

    def got_away(self):
        """One of the six is safe, so getting all of them out doesn't work any more this round."""
        self.safe_ones += 1
        self.out_of_reach(*[n + 1 for n, many in enumerate(STARS) if many > OUTS - self.safe_ones])

    safe_ones = 0
    log, who = (), None                                # everybody who's out, and who's at bat

    def new_star(self):
        """Its big sign lies in front of everything, so it waits for a moment when nothing happens, and then nothing happens until it's gone.
        The last out comes right before the card, so its star does too."""
        new = [n for n in (1, 2, 3) if self.outs >= STARS[n - 1] and n not in self._done]
        for n in new:
            self.earn(n)
            self.lost = 0                              # somebody who lost before has his star now, so bit by bit it's as hard as for everybody
        return 2.1 if new else 0.05

    times = 1                                          # only outs count here, so there's no x2 next to the stars

    def goal_line(self, text=None):
        if self.center:
            return
        self.what = text or self.what
        outs = "%d of %d out" % (self.outs, OUTS)
        self.job(self.what, "strike %d of 3, %s" % (self.strikes, outs) if 0 < self.strikes < 3 else outs)

    what = "Catch the ball"
    rays = "beam"                                      # the rain in the light of both lamps, or only of one

    def count(self):
        if self.hides:
            return
        self.goal_line()
        for name, n, color in (("BALLS", self.balls, "green"), ("STRIKES", self.strikes, "amber"), ("OUTS", self.outs, "red")):
            for i, one in enumerate(self.bulbs[name]):
                want = "jv_bulb_" + color if i < n else "jv_bulb"
                if one.picture != want:
                    one.picture = want
                    if i < n:
                        one.pop(1.6)

    def stamp(self, text, color=WHITE):
        """One big word over the box."""
        last = self.center                             # the very last one is bigger and stays
        word = Words(text, 322, 258 if last else 92, size=5 if last else 3, color=color)
        word.pop(1.5)
        self.after(2.2 if last else 0.8, word.remove)

    # ---- one ball

    def holds_still(self):
        """Our pitcher only throws to a glove that's up or down and doesn't run around."""
        still, tries = 0, 0
        while still < 0.22:
            clear = abs(self.y - BOX[1]) > 34
            still = still + 1 / 60 if self.fast < 60 and clear else 0
            tries += 1 / 60
            if tries > 1.6 and tries - 1 / 60 <= 1.6:
                self.pitcher.say("Hold still!" if clear else "Up or down?", 1.2)
            if tries > 3.2:
                return False
            yield 1 / 60
        return True

    def pitch(self, to, seconds, curve=False, wait=0.3, runs=False, dirt=None):
        """From his windup until it's in the glove or behind it. Without a to it goes where the glove is."""
        self.result, self.held = None, None
        self.umpire.picture = self.face("open")
        self.pitcher.picture = "jv_mate_set"
        yield wait
        self.pitcher.picture = "jv_mate_up"
        self.pitcher.hop(5, 0.4)
        self.aimed = None if dirt else to              # somebody new sees it before it even flies
        if self.part == "frame":
            self.goal_line("Put your glove on the ring" if self.helps("catch") else "Catch the ball")
        if runs:
            self.steals()
        yield 0.42
        if not to and not (yield from self.holds_still()):
            self.pitcher.picture, self.ring.alpha = "jv_mate_set", 0
            return "nothing"
        self.pitcher.picture = "jv_mate_side" if curve else "jv_mate_over"
        yield 0.1
        self.sound("whoosh")
        if not to:
            to = self.x + random.uniform(-12, 12), self.y + random.uniform(-10, 10)
            self.ring.alpha = 0
        hand = (MOUND[0] + 42, MOUND[1] - 44) if curve else (MOUND[0] + 21, MOUND[1] - 74)
        bend = (-130 if to[0] > BOX[0] else 130, -50) if curve else (0, 0)
        slow = self.slower() if self.missed else 0.92 if self.streak > 7 else 1
        self.ball = b = Flight(hand, to, seconds * slow, bend)
        b.dirt = dirt
        self.swung = None
        yield 0.16
        self.pitcher.picture = "jv_mate_done"
        yield self.until(lambda: b.over)
        return self.result

    def arrives(self, b):
        b.ends()
        far = math.sqrt((b.to[0] - self.x) ** 2 + (b.to[1] - self.y) ** 2)
        if far > CATCH or self.wild:                                # it goes by, and somebody stands behind him
            self.result = "missed"
            self.umpire.picture = "jv_ump_hit"
            self.umpire.wiggle()
            self.umpire.say("Ow!", 0.8)
            self.sound("metal")
            self.shake(5, 0.25)
            self.bad(self.umpire, None)
            self.did("catch", False)                   # the next ones are slower
            self.beside_it(b.to)
            return
        self.result = self.held = "caught"
        self.did("catch", True)
        self.mitt.picture = "jv_mitt_ball"
        self.mitt.pop(1.22)
        self.freeze(0.05)
        self.shake(3, 0.12)
        self.sound("glove" if far < POP else "glove_soft")
        self.burst("drops", (self.x, self.y), 12)
        self.push = [(b.to[0] - b.hand[0]) * 0.5, 160]  # it pushes the glove a bit further
        if far < POP and self.learned:                 # the very first one comes by itself
            self.good((self.x, self.y - 26), 5, "Pop!")

    def looks(self, blink):
        """It was so loud that he shut his eyes. When they're open again, all he sees is where the glove is right now."""
        self.part = "frame"
        self.goal_line("Pull it into the box")
        self.umpire.picture = self.face("shut")
        blink *= self.slower()
        if not self.learned:
            yield from self.pull_it_in()
        else:
            yield blink * 0.68
            self.umpire.picture = self.face("peek")
            yield blink * 0.32
        self.part = "wait"
        if self.held is None:                          # he threw it away in the meantime
            return False
        moved, inside = self.fast > 170 or self.wild, self.inside()
        self.held = None
        self.umpire.picture = self.face("open")
        self.umpire.pop(1.15)
        for c in self.corners:
            c.tint = GOLD if inside and not moved else RED
            c.pop(1.5)
        self.after(0.5, self.plain)
        good = inside and not moved
        if good:
            self.umpire.picture = "jv_ump_call"
            self.umpire.hop(12)
            self.sound("board")
            self.strikes += 1
            self.good(self.umpire, 20, "In the box!")
            self.did("pull", True)
            if self.strikes < 3:
                self.stamp("STRIKE!", WHITE)
        else:
            self.balls += 1
            self.umpire.picture = "jv_ump_squint" if inside else self.face("open")
            self.bad(self.umpire, None)
            self.did("pull", False)
            self.stamp("He saw it move!" if inside else "BALL", RED)
            self.why("Hold the glove still" if inside else "Not in the box")
        self.count()
        yield 0.5
        self.mitt.picture = "jv_mitt"
        return good

    def pull_it_in(self):
        """The first time nobody looks before it's in there."""
        told = -9
        while not self.inside() or self.fast > 60:
            if self.time > told + 5:
                told = self.time
                self.tell("Now pull it into the box!", "he isn't looking", 3)
            yield
        self.learned = True
        self.news = self.time                          # it's in there, so nobody has to tell him any more
        self.job_again()
        yield 0.25

    def plain(self):
        for c in self.corners:
            c.tint = None

    def face(self, how):
        return ("jv_ump_glasses_" if self.glasses else "jv_ump_") + how

    def inside(self):
        return abs(self.x - BOX[0]) < WIDE and abs(self.y - BOX[1]) < TALL

    # ---- 1. red hair. He never swings, so all that counts is how it looks

    def scared(self):
        self.who = "red"
        n = 0
        while self.strikes < 3 and self.balls < 4:
            self.part = "frame"
            spot = (0, 86) if n == 0 else SPOTS[(n - 1) % 7]
            self.run(self.jumps_back(n))
            yield from self.pitch((BOX[0] + spot[0], BOX[1] + spot[1]), 1.45 if n == 0 else 1.2 - 0.04 * min(n, 3), wait=0.2)
            n += 1
            if self.held:
                yield from self.looks(self.blink)
            else:
                yield from self.nobody()
        if self.strikes > 2:
            self.batter.say("Finally.", 1.2)
            yield from self.goes(True, "OUT!")
        else:
            self.tell("Four balls, so he walks to first base")
            yield from self.goes(False, None)

    def nobody(self):
        """Nobody caught it, so it's a ball."""
        self.balls += 1
        self.count()
        self.stamp("BALL", RED)
        yield 0.6

    def jumps_back(self, n):
        yield self.until(lambda: self.ball and not self.ball.over and self.ball.far > 0.62)
        b = self.batter
        b.say(SCARED[n % 4], 0.9)
        b.hop(26, 0.35)
        b.turn(-13, 0.12)
        yield b.glide(BATTER - 50, 330, 0.2)
        yield 0.65
        b.turn(0, 0.2)
        yield b.glide(BATTER, 330, 0.3)

    # ---- 2. long braids. He shows where he's going to swing, and the ball goes where the glove is

    fouls = 0                                          # how often he hit it. After a lost round the first ones are never a real hit
    touching = False                                   # he's going to tip this one

    def swinger(self):
        yield from self.comes("jv_braids", "8")
        self.who = "braids"
        last, same, tipped = None, 0, False
        while self.strikes < 3 and self.result != "hit":
            zone = "high" if last is None else random.choice(("high", "low"))
            if zone == last and same:
                zone = "low" if last == "high" else "high"
            same, last = zone == last, zone
            self.zone, self.swung = zone, None
            self.part = "choose"
            self.goal_line("He swings high. Keep your glove low!" if zone == "high" else "He swings low. Keep your glove high!")
            yield from self.practice(zone)
            self.ring.alpha = 0 if self.helps("choose") else 0.9
            self.ring.scale = 1
            slow = (1 if self.balls or self.result == "foul" else 0.62) + 0.15 * self.missed
            self.ring.grow(0.5, slow + 0.4)
            self.touching = self.strikes == 2 and not tipped
            tipped = tipped or self.touching
            how = yield from self.pitch(None, 0.95, wait=slow)
            self.part = "wait"
            if how == "nothing":                       # nobody can throw to that, so it's a ball
                self.touching = False
                self.balls += 1
                self.count()
                self.stamp("BALL", RED)
                self.bad(self.mitt, None)
                self.did("choose", False)
                self.why("Glove up or down")
                if self.balls > 3:
                    self.result = "hit"
                    break
                yield 0.5
                continue
            if how == "hit":
                break
            if how == "foul":
                self.strikes = min(2, self.strikes + 1)
                self.count()
            elif how == "away":                        # he only touched it, and nobody got it
                self.stamp("FOUL", RED)
            else:
                self.strikes += 1
                self.count()
                if self.strikes < 3:
                    self.stamp("STRIKE!", WHITE)
                    self.umpire.picture = "jv_ump_call"
                    self.umpire.hop(10)
                    self.sound("board")
                    if how == "caught":
                        self.good((self.x, self.y - 26), 20, "He missed it!")
            yield 0.55
            self.held, self.mitt.picture, self.batter.picture = None, "jv_mitt", "jv_braids"
            self.arc.alpha = 0
        self.arc.alpha = 0
        if self.strikes > 2:
            yield from self.goes(True, "OUT!")
        else:
            yield from self.runs_off()

    def practice(self, zone):
        """One swing through the air, so everybody can see how high it is."""
        b = self.batter
        b.picture = "jv_braids"
        yield b.glide(BATTER + 14, 330, 0.12)
        b.picture = "jv_braids_" + zone
        self.swish(zone, 0.55)
        yield 0.38
        b.picture = "jv_braids"
        b.glide(BATTER, 330, 0.15)

    def swish(self, zone, alpha):
        self.sound("whoosh")
        self.arc.flip, self.arc.angle = False, 0 if zone == "high" else 14
        hang(self.arc, 330, 122 if zone == "high" else 212, 20)
        self.arc.alpha = alpha
        self.arc.pop(1.15)

    def swings(self, b):
        """He swings at every one. The rest is where the ball is."""
        zone, y = self.zone, b.to[1]
        self.swung = zone
        self.batter.picture = self.batter.picture.split("_h")[0].split("_l")[0] + "_" + zone
        self.batter.glide(BATTER + 30, 330, 0.08)
        self.swish(zone, 0.9)
        self.after(0.25, setattr, self.arc, "alpha", 0)
        self.after(0.5, self.batter.glide, BATTER, 330, 0.2)
        if (y < BOX[1] + 14) if zone == "high" else (y > BOX[1] - 14):
            self.after(0.07, self.crack, b)
        elif self.touching:
            self.after(0.05, self.touches, b)

    def crack(self, b):
        """Straight back into the mask."""
        if b.over:
            return
        b.ends()
        self.sound("crack")
        self.freeze(0.07)
        self.did("choose", False)
        self.why("Glove too low" if self.zone == "low" else "Glove too high")
        self.fouls += 1
        if self.strikes > 1 and self.fouls > self.lost:                           # a foul is never the third strike, so this one is a real hit
            self.result = "hit"
            self.shake(5, 0.3)
            self.stamp("He hit it!", RED)
            self.run(self.flies_off(b.x, b.y))
            self.bad(self.mitt, None)
            return
        self.result = "foul"
        self.stamp("FOUL", RED)
        self.bad(self.mitt, None)
        self.run(self.in_the_mask())

    def in_the_mask(self):
        bars = Actor("jv_bars", 320, 342, layer="screen", shadow=False)
        self.sound("metal")
        self.shake(12, 0.45)
        self.burst("stars", (322, 170), 12)
        for k in range(9):
            bars.x, bars.y = 320 + random.randint(-7, 7) * (9 - k) / 9, 342 + random.randint(-7, 7) * (9 - k) / 9
            yield 0.05
        for k in range(6):
            bars.alpha = 1 - k / 6
            yield 0.04
        bars.remove()

    def touches(self, b):
        """He only touches it. It turns away, everything's slow, and whoever catches it has him out."""
        if b.over:
            return
        self.part = "touch"
        self.sound("tipped")
        self.burst("sparks", (b.x, b.y), 8)
        self.shake(3, 0.12)
        side = 1 if self.x < 340 else -1
        b.hand, b.bend, b.touched = (b.x, b.y), (0, 0), True
        b.goal = b.to = [clamp(self.x + side * random.randint(92, 112), 210, 500), clamp(self.y + random.choice((-1, 1)) * random.randint(48, 84), 70, 250)]
        b.time, b.seconds, b.past = 0, 0.95, []
        self.tell("He touched it! Catch it!", None, 1.6)

    def flies_off(self, x, y):
        ball = hang(Actor("baseball", layer="air", shadow=False), x, y, 12)
        for k in range(1, 40):
            f = k / 39
            far, size = leaving(f, 8)
            ball.scale = max(0.12, size)
            hang(ball, mix(x, 470, far), mix(y, 92, far) - 150 * f * (1 - f), 12)
            yield 1 / 40
        ball.remove()

    def runs_off(self):
        """It was a hit, so he's off to first base, right past us."""
        self.tell("That was a hit. He's on first base")
        self.sound("step_dirt")
        b = self.batter
        b.picture = "jv_braids"
        b.hop(12, 0.3)
        yield b.glide(-130, 330, 0.7)

    # ---- 3. somebody's on first base, and the umpire finds his glasses

    def stealing(self):
        self.run(self.leads_off())
        yield from self.comes("jv_short", "9")
        self.part = "wait"
        self.umpire.picture = "jv_ump_shut"
        self.umpire.say("Where are my glasses?", 1.3)
        yield 1.2
        self.who = "short"
        self.glasses, self.blink = True, 0.68
        self.umpire.picture = self.face("open")
        self.umpire.pop(1.4)
        self.sound("mark")
        self.tell("He sees better now. Pull it in faster", None, 2)
        n = 0
        while self.strikes < 3 and self.balls < 4:
            runs = n == 1
            if n == 2:
                yield from self.in_the_dirt()
                n += 1
                continue
            spot = (random.choice((-20, 16)), -84 if self.y > BOX[1] else 84) if runs else SPOTS[(n * 3 + 1) % 7]
            self.part = "throw" if runs else "frame"
            how = yield from self.pitch((BOX[0] + spot[0], BOX[1] + spot[1]), 1.24, curve=not runs, runs=runs)
            n += 1
            if runs:
                yield from self.catch_him()
            elif how == "caught":
                yield from self.looks(self.blink)
                if self.strikes < 3 and chance(0.5):
                    self.batter.say(random.choice(WHAT), 1)
            else:
                yield from self.nobody()
        if self.strikes > 2:
            yield from self.goes(True, "OUT!")
        else:
            self.tell("Four balls, so he walks to first base")
            yield from self.goes(False, None)
        if self.runner:
            self.leaves()

    def in_the_dirt(self):
        """This one lands in the puddle first. Nobody knows where it jumps to, so he has to be fast."""
        self.part = "dirt"
        side = random.choice((-1, 1))
        how = yield from self.pitch((BOX[0] + side * 24, 236), 0.92, dirt=(BOX[0] + side * random.randint(60, 96), random.randint(96, 150)))
        if how == "caught":
            self.good((self.x, self.y - 26), 20, "Caught!")
            self.stamp("Got it!", GOLD)
        yield 0.75
        self.held, self.mitt.picture, self.part = None, "jv_mitt", "wait"

    def splashes(self, b):
        self.sound("splash")
        self.shake(8, 0.25)
        self.burst("drops", (b.x, b.y), 16)
        for k in range(16):
            bit = hang(Actor("bit_%d" % random.randint(1, 6), layer="air", shadow=False, scale=random.uniform(1, 2.4)), b.x, b.y, FRONT + 8)
            bit.glide(b.x + random.randint(-190, 190), bit.y, 0.5)
            self.run(self.lands(bit, b.y, b.y - random.randint(40, 190)))
        b.hand, b.bend, b.touched = (b.x, b.y), (0, 0), True
        b.goal = b.dirt
        b.to, b.time, b.seconds, b.past, b.dirt = list(b.dirt), 0, 0.8, [], None
        self.tell("It jumped up! Catch it!", None, 1)

    def leads_off(self):
        self.thief = hang(Actor("run_1", shadow=False, flip=True, fast=0), *THIRD, THIRD[1])
        self.runner = r = Actor("run_1", 700, FIRST[1], shadow=False, on_base=True, out=False, fast=1)
        yield r.glide(*FIRST, 0.8)
        r.fast = 0

    def steals(self):
        """He goes when the pitcher lifts his leg."""
        r = self.runner
        r.on_base, r.fast = False, 1
        r.glide(SECOND[0] + 14, SECOND[1] + 2, RUN * self.slower())
        self.goal_line("He's running! Catch it, then throw it")
        self.sound("runners")
        self.second.picture = "jv_kid_up"

    def catch_him(self):
        """The throw has to be there before he is."""
        r = self.runner
        if self.held:
            self.goal_line("Click to throw it to second!" if self.mousing else "Press Space to throw it to second!")
        yield self.until(lambda: self.held is None or r.x <= SECOND[0] + 16)
        if self.held:                                  # he held on to it for too long
            self.held, self.mitt.picture = None, "jv_mitt"
            self.bad(r, "Safe!")
            self.why("Throw it sooner")
            self.sound("slide_in")
        elif self.thrown:
            yield self.until(lambda: r.on_base or r.out)
        else:
            yield self.until(lambda: r.x <= SECOND[0] + 16)
            self.bad(r, "Safe!")
        self.goal_line("Catch the ball")
        yield 0.7
        self.second.picture = "jv_kid_set"
        self.leaves()

    def leaves(self):
        """Whoever is out walks off. Whoever is safe goes on to third."""
        r, self.runner = self.runner, None
        r.angle, r.fast = 0, 1
        r.flip = r.out
        r.glide(720 if r.out else -40, 146, 1.5)
        self.after(1.5, r.remove)

    def release(self):
        """Throws to second. With nobody on the way there the pitcher has to look out."""
        if not self.learned:
            self.mitt.pop(1.15)
            return
        self.held, self.mitt.picture = None, "jv_mitt"
        self.sound("whoosh")
        self.thrown = self.runner if self.runner and not self.runner.on_base and not self.runner.out else None
        self.run(self.throws(self.x, self.y, self.thrown))

    def throws(self, x, y, runner):
        ball = hang(Actor("baseball", layer="air", shadow=False), x, y, 12)
        for k in range(1, 23):
            f = k / 22
            far, size = leaving(f, 3.2)
            ball.scale = max(0.28, size)
            hang(ball, mix(x, SECOND[0] - 6, far), mix(y, SECOND[1] - 18, far) - 60 * f * (1 - f), 12)
            if k == 13 and not runner:
                ball.remove()
                self.pitcher.picture = "jv_mate_mud"
                self.pitcher.say("Hey!", 1)
                self.sound("splash")
                self.burst("drops", self.pitcher, 14)
                self.bad(self.pitcher, None)
                self.why("Nobody's running")
                return
            yield 1 / 30
        ball.remove()
        self.sound("glove_soft")
        if runner.gone or runner.on_base:
            return
        if runner.x > SECOND[0] + 18:
            runner.out = True
            runner.stop()
            runner.fast = 0
            self.burst("dust", runner, 12)
            runner.angle = -78
            self.good(runner, 30, "Out!")
            self.who = "second"
            self.out("OUT!")
            self.who = "short"
        else:
            runner.on_base = True
            self.got_away()
            self.bad(runner, "Safe!")
            self.why("Throw it sooner")

    # ---- nobody's at bat for a moment, and the one on third base runs home

    thief = slider = None

    def steals_home(self):
        """Our pitcher throws it to him, and he has to touch him with the ball before he's on the plate."""
        self.who = "home"
        self.held, self.mitt.picture, self.part = None, "jv_mitt", "home"
        self.umpire.picture = self.face("open")
        self.balls = self.strikes = 0                  # whoever they were for isn't at bat any more
        self.what = "Catch the ball"
        self.count()
        t = self.thief
        yield 0.2
        yield self.new_star()
        t.say("Nobody's looking.", 1.2)
        yield 1.1
        t.fast = 1
        self.sound("runners")
        self.goal_line("He's stealing home! Catch the ball!")
        self.after(0.15, self.lightning_now)
        self.run(self.runs_round(t))
        self.pitcher.picture = "jv_mate_over"
        yield 0.35
        self.sound("whoosh")
        to = random.randint(376, 420), random.randint(76, 104)
        slow = self.slower()
        self.result = None
        self.ball = b = Flight((MOUND[0] + 21, MOUND[1] - 74), to, 0.95 * slow)
        yield 0.16
        self.pitcher.picture = "jv_mate_done"
        yield self.until(lambda: b.far > 0.86 or b.over)
        s = self.slider = hang(Actor("jv_slide", layer="air", shadow=False, flat=0), -170, 306, AIR - 8)
        self.sound("slides_home")
        self.run(self.digs())
        self.goal_line("Tag him with the ball!")
        long, out = 1.55 * slow, False
        for k in range(1, int(long * 60) + 1):
            f = k / (long * 60)
            s.x = mix(-170, HOME, 1 - (1 - f) ** 1.7)
            s.angle = math.sin(f * 9) * 2
            if self.held and self.touches_him(s):
                out = True
                break
            yield 1 / 60
        self.part = "wait"
        if out:
            self.freeze(0.1)
            self.burst("stars", (self.x, self.y), 12)
            self.sound("glove")
            self.shake(10, 0.35)
            self.good((self.x, self.y - 30), 40, "Got him!")
            self.out("OUT!")
            s.turn(-28, 0.2)                           # he drops onto his back, and that has to be on the ground
            s.glide(s.x + 16, s.y + 32, 0.25)
        else:
            self.sound("splash")
            self.shake(5, 0.2)
            self.stamp("SAFE!", RED)
            self.got_away()
            self.bad(self.mitt, None)
            if self.held:
                self.why("The glove has to reach him")
            self.sound("groan")
        yield 0.95
        self.held, self.mitt.picture = None, "jv_mitt"
        self.slider = None
        yield s.glide(-330, s.y, 0.45)
        s.remove()

    def lightning_now(self):
        self.run(self.lightning())

    def runs_round(self, t):
        """Down the line, until he's too close to see him that small."""
        t.near = True
        yield hang(t, *THIRD, THIRD[1]).glide(-60, 214, 0.95)
        t.remove()
        self.thief = None

    def digs(self):
        """Mud flies up where he slides."""
        while self.slider and self.part == "home":
            s = self.slider
            for k in range(2):
                bit = hang(Actor("bit_%d" % random.randint(1, 6), layer="air", shadow=False, scale=1.4), s.x + 92, 296, AIR - 7)
                bit.toss(s.x + random.randint(110, 210), AIR - 7, 0.5, random.randint(30, 90), z=AIR - 7 - 310)
                self.after(0.5, bit.remove)
            yield 0.05

    def touches_him(self, s):
        if self.wild:
            return False
        for dx, y in ((86, 262), (30, 250), (-30, 216)):
            if math.sqrt((s.x + dx - self.x) ** 2 + (y - self.y) ** 2) < 62:
                return True
        return False

    # ---- 4. number ten, and the wind of his swing

    def giant(self):
        self.what = "Catch the ball"
        self.part = "wait"
        self.umpire.picture = self.face("open")
        b = self.batter
        b.picture, b.y, b.x = "jv_giant", 352, -190
        self.balls = self.strikes = 0
        self.count()
        yield self.new_star()
        for k in range(4):
            self.after(k * 0.36, self.stomp)
        b.glide(96, 352, 1.45)
        yield 0.9
        self.number.text = "10"
        self.number.pop(1.8)
        yield 0.6
        self.tell("Number ten?", None, 1.1)
        yield 1.0
        self.tell("On JV one extra person can bat", None, 1.8)
        b.say("Hi.", 1)
        yield 1.2
        self.goal_line("He makes wind. Follow the ring!")
        for n, (spot, blown) in enumerate((((-30, 30), (104, -34)), ((40, -40), (-84, 74)))):
            self.part = "wind"
            self.blown = BOX[0] + blown[0], BOX[1] + blown[1]
            how = yield from self.pitch((BOX[0] + spot[0], BOX[1] + spot[1]), 1.5, wait=0.3)
            self.part = "wait"
            self.strikes += 1
            self.count()
            self.stamp("STRIKE!", WHITE)
            self.umpire.picture = "jv_ump_call"
            self.sound("board")
            if how == "caught":
                self.good((self.x, self.y - 26), 30, "Caught!")
            yield 0.6
            b.picture = "jv_giant"
            self.held, self.mitt.picture, self.pitcher.picture = None, "jv_mitt", "jv_mate_set"
        self.blown = None
        yield from self.the_lamp()

    def the_lamp(self):
        """He hits this one, but it's a foul, and a foul is never the third strike. It only costs a lamp."""
        self.goal_line("Two strikes. One more!")
        self.umpire.picture = self.face("open")
        yield from self.his_swing()
        x, y = BOX[0], BOX[1] - 10
        ball = hang(Actor("baseball", layer="air", shadow=False), x, y, 12)
        for k in range(1, 27):
            f = k / 26
            far, size = leaving(f, 5)
            ball.scale = max(0.2, size)
            hang(ball, mix(x, 446, far), mix(y, 38, far) - 50 * f * (1 - f), 12)
            yield 1 / 60
        ball.remove()
        self.sound("glass")
        self.sound("breaker")
        self.shake(6, 0.4)
        self.burst("sparks", (440, 40), 22)
        self.dark = Actor("jv_dark", 320, 342, layer="floor", shadow=False)
        self.rays = "lone"
        self.stamp("FOUL", RED)
        for k in range(5):                             # it goes on and off before it's dead
            self.dark.alpha = (1, 0.2, 1, 0.45, 1)[k]
            self.burst("sparks", (random.randint(424, 468), 42), 9)
            yield 0.09
        self.pitcher.hop(18)
        self.batter.say("Oops.", 1.1)
        self.umpire.say("Who pays for that?", 1.6)
        yield 1.5
        self.batter.picture = "jv_giant"

    dark = None

    def his_swing(self):
        """One more ball, right down the middle, and this time he hits it."""
        self.pitcher.picture = "jv_mate_set"
        yield 0.3
        self.pitcher.picture = "jv_mate_up"
        yield 0.42
        self.pitcher.picture = "jv_mate_over"
        yield 0.1
        self.sound("whoosh")
        b = self.ball = Flight((MOUND[0] + 21, MOUND[1] - 74), (BOX[0], BOX[1] - 10), 0.95)
        yield self.until(lambda: b.far > 0.8)
        self.pitcher.picture = "jv_mate_done"
        self.batter.picture = "jv_giant_swing"
        self.swish("high", 1)
        yield 0.05
        b.ends()
        self.sound("crack")
        self.freeze(0.1)
        self.shake(12, 0.35)
        self.burst("sparks", (BOX[0], BOX[1] - 10), 14)
        self.after(0.25, setattr, self.arc, "alpha", 0)

    def stomp(self):
        self.shake(7, 0.22)
        self.sound("giant_step")
        self.batter.hop(6, 0.18)

    def blows(self, b):
        """He's much too early, and the wind takes everything along."""
        self.batter.picture = "jv_giant_swing"
        self.swung = "giant"
        way = 1 if self.blown[0] > BOX[0] else -1
        self.sound("whoosh")
        self.sound("sail")
        self.shake(9, 0.5)
        self.swish("high" if way > 0 else "low", 1)
        self.after(0.3, setattr, self.arc, "alpha", 0)
        self.push = [way * 1500, -500 * way]
        self.gusty = way
        b.goal, b.speed = self.blown, 0.62
        self.umpire.wiggle()
        self.pitcher.picture = "jv_mate_mud"
        self.pitcher.toss(MOUND[0] + way * 34, MOUND[1], 0.4, 24)
        self.after(1.1, self.pitcher.glide, *MOUND, 0.2)
        self.second.toss(SECOND[0] + way * 40, SECOND[1], 0.5, 40)
        self.after(1.1, self.second.glide, *SECOND, 0.3)
        self.after(0.75, setattr, self, "gusty", 0)

    # ---- the ball goes straight up

    def straight_up(self):
        self.part, self.who = "wait", "giant"
        self.blown = None
        yield from self.his_swing()
        yield 0.3
        self.look_up()
        self.goal_line("It's right over you! Follow the ring")
        return (yield from self.comes_down())

    def look_up(self):
        """He throws his head back, and there's nothing but rain and one white dot."""
        self.hides = True
        self.sky = Actor("jv_up", 320, 356, layer="floor", shadow=False, scale=1.06)   # a bit bigger, or you see its edge when everything shakes
        if self.dark:
            self.dark.alpha = 0
        for a in (self.pitcher, self.second, self.batter):
            a.alpha = 0
        for a in [self.board, self.beam, self.number] + self.corners + self.says + self.drops + [b for row in self.bulbs.values() for b in row]:
            a.remove()                                 # nobody comes back from here
        self.falling = [hang(Actor("rain_drop", layer="air", shadow=False, at=random.random(), way=random.uniform(0, 6.28), joint="middle"), -50, 0, 30) for _ in range(22)]
        self.run(self.mask_off())

    def mask_off(self):
        """The first thing a catcher does then is throw his mask away."""
        bars = Actor("jv_bars", 320, 342, layer="screen", shadow=False)
        yield 0.3
        self.sound("cloth")
        yield bars.toss(1100, 200, 0.5, 40)
        bars.remove()

    def rains_down(self, dt):
        """From down there it comes at you from the middle to every side."""
        for d in self.falling:
            d.at += dt * 1.5
            if d.at > 1:
                d.at, d.way = 0, random.uniform(0, 6.28)
            r = 26 + 380 * d.at ** 2
            d.scale, d.alpha = 0.4 + 1.3 * d.at, min(0.75, d.at * 2) * self.wet
            d.angle = math.degrees(d.way) + 90
            hang(d, 322 + math.cos(d.way) * r, 150 + math.sin(d.way) * r * 0.75, 30)

    wet = 1

    def comes_down(self):
        self.part = "sky"
        self.spot = [random.choice((210, 440)), random.randint(90, 210)]
        spots = [(random.choice((230, 250, 270)), 200), (random.choice((390, 420)), 110)]
        if self.spot[0] < 320:
            spots.reverse()
        dot = self.dot = hang(Actor("baseball", layer="air", shadow=False, joint="middle"), 322, 150, FRONT)
        ring = hang(Actor("jv_ring", layer="air", shadow=False, joint="middle", alpha=0), 322, 150, FRONT - 2)
        t, up, down = 0, 0.9, 4.9
        winds = [(0.36, spots[0]), (0.64, spots[1])]
        goal = self.spot[:]
        while t < up + down:
            t += 1 / 60
            if t < up:
                f = t / up
                dot.scale = mix(1.2, 0.1, f ** 0.5)
                x, y = 322 + math.sin(f * 9) * 8, mix(210, 150, f)
            else:
                f = (t - up) / down
                if winds and f > winds[0][0]:
                    goal = list(winds.pop(0)[1])
                    self.gusty = 1 if goal[0] > self.spot[0] else -1
                    self.after(0.6, setattr, self, "gusty", 0)
                    self.run(self.lightning("jv_up_flash"))
                    self.sound("sail")
                for i in (0, 1):
                    self.spot[i] += clamp(goal[i] - self.spot[i], -190 / 60, 190 / 60)
                turn = f * 13
                wide = 62 * math.sin(math.pi * f)
                k = f ** 0.8
                x, y = mix(322, self.spot[0], k) + math.cos(turn) * wide, mix(150, self.spot[1], k) + math.sin(turn) * wide * 0.7
                dot.scale = 0.1 + 1.0 * f ** 2.2
                ring.alpha = clamp((f - 0.12) * 4, 0, 0.85)
                ring.scale = 0.42 + 0.6 * (1 - f)
                ring.angle += 1
                hang(ring, *self.spot, FRONT - 2)
            dot.angle += 7
            hang(dot, x, y, FRONT)
            yield 1 / 60
        ring.remove()
        dot.remove()
        return math.sqrt((self.spot[0] - self.x) ** 2 + (self.spot[1] - self.y) ** 2) < CATCH + 4 and not self.wild

    # ---- on his back in the mud

    def the_end(self, got):
        """He falls over, and one after the other they lean over him from every side."""
        self.part = "wait"
        self.now = None, None
        self.call()
        self.center = True                             # the glove goes to the middle by itself
        if got:
            self.mitt.picture = "jv_mitt_ball"
            self.mitt.pop(1.45)
            self.freeze(0.12)
            self.sound("glove")
            self.burst("drops", (self.x, self.y), 20)
            self.good((self.x, self.y - 30), 60, "Caught!")
        else:
            self.sound("plop")
            self.got_away()
            self.bad(self.mitt, None)
        self.shake(9, 0.3)
        self.umpire.glide(760, 298, 0.5)
        yield 0.55
        self.falls_over()
        yield 0.9
        for n, (who, x, y, says) in enumerate(PALS if got else MISSED):
            self.leans_in("jv_pal_%d" % who, x, y, says, n)
            yield 0.42 if n < 2 else 0.3
        yield 0.75
        boss = self.leans_in("jv_ump_calm", 322, 56, None, 7)
        yield 0.75
        boss.picture = "jv_ump_head"
        boss.pop(1.25)
        if got:
            self.out("OUT!")
        else:
            self.stamp("SAFE!", RED)
            self.sound("groan")
        self.shake(8, 0.4)
        self.run(self.rain_stops())
        yield 0.2
        for k in range(3 if got else 1):
            for one in self.pals:
                self.after(random.uniform(0, 0.1), self.jumps, one)
            yield 0.42
        yield 0.9
        self.new_star()
        self.finish("The last one's out!" if got else "The ball's in the mud!", "You got %d of %d out." % (self.outs, OUTS))

    center = False
    pals = ()

    def falls_over(self):
        """Splash. The mud jumps up around him."""
        self.sound("splash_big")
        self.shake(14, 0.5)
        for k in range(34):
            way = 2 * math.pi * k / 34 + random.uniform(-0.1, 0.1)
            x, y = 322 + math.cos(way) * 370, 150 + math.sin(way) * 200
            bit = hang(Actor("bit_%d" % random.randint(1, 6), layer="air", shadow=False, scale=random.uniform(1, 2)), x, y, FRONT + 8)
            far = random.uniform(0.25, 0.75)
            bit.glide(mix(x, 322, far), bit.y, random.uniform(0.25, 0.45))
            self.run(self.lands(bit, y, mix(y, 150, far)))

    def lands(self, bit, y0, y1):
        for k in range(1, 40):
            f = min(1, k / 20)
            hang(bit, bit.x, mix(y0, y1, f) + (k - 20) ** 2 * 0.2 * (k > 20), FRONT + 8)
            bit.alpha = 1 if k < 24 else 1 - (k - 24) / 16
            yield 1 / 60
        bit.remove()

    def leans_in(self, picture, x, y, says, n):
        """The top of every head points to the middle, because that's how it looks from down there."""
        dx, dy = 322 - x, 150 - y
        far = math.sqrt(dx * dx + dy * dy)
        one = hang(Actor(picture, layer="air", shadow=False, joint="middle", angle=math.degrees(math.atan2(dx, -dy))), x - dx / far * 150, y - dy / far * 150, AIR + 6 + n)
        one.home = x, y
        one.dir = dx / far, dy / far
        one.swings = 0
        self.pals = tuple(self.pals) + (one,)
        self.sound("fall_grass")
        self.shake(2, 0.1)
        self.run(self.arrives_there(one, says))
        return one

    def arrives_there(self, one, says):
        x, y = one.home
        z = one.y - y
        for k in range(1, 17):                         # a bit too far, and back
            f = k / 16
            k2 = 1 - (1 - f) ** 3 + 0.16 * math.sin(math.pi * f)
            hang(one, x - one.dir[0] * 150 * (1 - k2), y - one.dir[1] * 150 * (1 - k2), one.y)
            yield 1 / 60
        hang(one, x, y, one.y)
        if says:
            one.say(says, 1.3)

    def jumps(self, one):
        x, y = one.home
        for k in range(1, 22):
            up = 17 * math.sin(math.pi * k / 21)
            hang(one, x + one.dir[0] * up, y + one.dir[1] * up, one.y)
            yield 1 / 60

    def rain_stops(self):
        """The last drops, and then it's gold."""
        gold = Actor("jv_gold", 320, 345, layer="floor", shadow=False, alpha=0)
        rays = hang(Actor("jv_rays", layer="floor", shadow=False, alpha=0, joint="middle"), 322, 150, 346)
        for k in range(1, 46):
            f = k / 45
            self.wet, gold.alpha, rays.alpha = 1 - f, f, f * 0.9
            yield 1 / 45
        while True:
            rays.angle += 0.12
            rays.alpha = 0.75 + 0.2 * math.sin(self.tick * 2.2)
            yield

    # ---- the glove

    def update(self, dt):
        self.falls(dt)
        self.glove(dt)
        if self.hides:
            self.rains_down(dt)
        b = self.ball
        if b and not b.over:
            if self.part == "choose" and b.far < 0.45 and not b.touched:
                b.goal, b.drag = (self.x, self.y), 520  # he may still move it a little
            b.step(dt)
            if self.part in ("choose",) and self.zone and not self.swung and b.far > 0.8:
                self.swings(b)
            self.aimed = None
            if self.part == "wind" and not self.swung and b.far > 0.46:
                self.blows(b)
            if b.dirt and b.far >= 1:
                self.splashes(b)
            elif b.far >= 1 and not b.over:
                touched = b.touched
                self.arrives(b)
                if touched and self.result == "missed":
                    self.result = "away"
        if self.runner:
            self.runner.picture = "run_%d" % (int(self.tick * 12) % 6 + 1 if self.runner.fast else 1)
            if not self.runner.fast and not self.runner.out:
                self.runner.z = abs(math.sin(self.tick * 7)) * 4
        if self.thief:
            self.thief.picture = ("near_%d" if self.thief.fast else "run_%d") % (int(self.tick * 13) % 6 + 1 if self.thief.fast else 1)
            if self.thief.fast:
                self.thief.flip = False
            else:
                self.thief.z = abs(math.sin(self.tick * 6 + 1)) * 4
        if self.batter.picture in ("jv_red", "jv_braids", "jv_short", "jv_giant") and self.batter.x > 80:
            self.batter.angle = math.sin(self.tick * 3.2) * 1.3
        self.hints()
        glow = self.held and self.part == "frame"
        for i, c in enumerate(self.corners):
            c.alpha = 0 if self.hides else 1 if glow or c.tint else 0.55
            if glow:
                c.tint = GOLD if self.inside() else "#ffe9b0"

    def glove(self, dt):
        x, y = self.x, self.y
        speed = EMPTY if not self.held else FULL
        if self.mouse and self.mouse_moved:
            self.mousing = True
        to = self.mouse if self.mousing and self.mouse else (BOX[0] + self.cell[0] * STEP[0], BOX[1] + self.cell[1] * STEP[1])
        b = self.ball
        if b and not b.over and self.part != "choose":
            near = 58 if not self.mousing else 34
            if not self.learned:                       # the very first one can't go wrong
                to = mix(to[0], b.to[0], clamp(b.far * 2 - 0.6, 0, 1)), mix(to[1], b.to[1], clamp(b.far * 2 - 0.6, 0, 1))
            elif b.far > 0.8 and abs(b.to[0] - to[0]) < near and abs(b.to[1] - to[1]) < near:
                to = mix(to[0], b.to[0], 0.75), mix(to[1], b.to[1], 0.75)      # he reaches for it a bit
        if self.part == "frame" and not self.held and not self.mousing and self.cell[1] == 0 and (not b or b.over):
            to = to[0], BOX[1] + 44                    # while he waits it hangs lower, so he sees the pitcher over it
        if self.part == "sky" and not self.mousing and abs(self.spot[0] - to[0]) < 60 and abs(self.spot[1] - to[1]) < 60:
            to = mix(to[0], self.spot[0], 0.8), mix(to[1], self.spot[1], 0.8)
        if self.center:                                # he's on his back now, and it hangs over him
            to, speed = (322, 178 + 3 * math.sin(self.tick * 2)), 260
        dx, dy = to[0] - self.x, to[1] - self.y
        far = math.sqrt(dx * dx + dy * dy)
        if far > 0.5:
            step = min(far, speed * dt, far * 16 * dt + 0.5)
            self.x += dx / far * step
            self.y += dy / far * step
        for i in (0, 1):
            self.push[i] *= max(0, 1 - 7 * dt)
        self.x, self.y = clamp(self.x + self.push[0] * dt, 130, 540), clamp(self.y + self.push[1] * dt, 60, 262)
        gone = math.sqrt((self.x - x) ** 2 + (self.y - y) ** 2) / max(dt, 0.001)
        self.fast += (gone - self.fast) * min(1, dt * 16)
        self.mitt.angle += (clamp((self.x - x) * 1.6 + (self.x - BOX[0]) * 0.06, -22, 22) - self.mitt.angle) * min(1, dt * 14)
        hang(self.mitt, self.x, self.y + 46, AIR)
        # his shoulder is somewhere below the picture, and the arm goes there from the glove
        self.arm.angle = -math.degrees(math.atan2(430 - self.x, 400 - self.y)) - self.mitt.angle
        if self.ring.alpha:
            hang(self.ring, self.x, self.y, AIR - 1)

    def press(self, key):
        """One arrow key is one step, so to the right to catch it and to the left to pull it back in."""
        self.taps = self.taps[-5:] + [self.time]
        way = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}.get(key)
        if way:
            if self.mousing:
                self.mousing = False
                self.cell = [round((self.x - BOX[0]) / STEP[0]), round((self.y - BOX[1]) / STEP[1])]
            self.cell = [int(clamp(c + w, -1, 1)) for c, w in zip(self.cell, way)]
        elif key in ("space", "enter") and self.held and self.part in ("frame", "throw"):
            self.release()

    def click(self, x, y, thing):
        if self.held and self.part in ("frame", "throw"):
            self.release()

    def demo(self):
        self.umpire.x = 408                            # the start card would lie on his cap
        for _ in range(3):
            yield self.until(lambda: self.ball and not self.ball.over, 4)
            b = self.ball
            if b:
                yield self.swipe((self.x, self.y), b.goal, seconds=0.5)
                yield self.until(lambda: b.over, 2)
                yield self.swipe((self.x, self.y), BOX, seconds=0.45)
            yield 0.8
