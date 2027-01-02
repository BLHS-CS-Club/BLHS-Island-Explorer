"""Year 4. The state final, at night, on TV. He's the best pitcher there is, but nobody can throw more than 105 times a day."""
import math
import random

from minigame import Actor, Box, KeyPlate, Line, Words, clamp, crowd, people, pictures

from plate import Field, mix, whole

people("boy-teal-shirt boy-teal-sweater boy-letterman boy-teal-hat boy-blond-letterman boy-sweater boy-gray-jersey boy-red-hair boy-black-hoodie")
whole(200, 150, "star_ready star_high star_low star_done star_broken")
whole(200, 200, "ace_set ace_up ace_throw ace_done rookie_set rookie_throw")
whole(62, 40, "ace_cap")
whole(54, 93, "lamps_off")
whole(26, 40, "lamps_lit")
whole(266, 42, "hung_board")
whole(150, 70, "swoosh")
whole(200, 200, "soft_light")
whole(330, 330, "beam")
whole(660, 70, "phones_1 phones_2")
whole(688, 384, "shadow_plate shadow_ace")
whole(26, 200, "left_pole")
pictures("letters.png", 22, 30, "card_1 card_2 card_3 card_4 card_5 card_6", whole=True)
pictures("ours_waving.png", 92, 112, " ".join(["ours_%d_down" % n for n in range(5)] + ["ours_%d_up" % n for n in range(5)]), whole=True)
pictures("them_waving.png", 92, 112, " ".join(["them_%d_down" % n for n in range(5)] + ["them_%d_up" % n for n in range(5)]), whole=True)
pictures("thor_air.png", 112, 92, "air_tuck air_up air_wide air_yes air_sit", whole=True)
pictures("fireworks.png", 96, 96, " ".join("fire_%d_%d" % (c, n) for c in range(3) for n in range(8)), whole=True)

FIRST, LAST = 80, 105
CAPS = {"boy-teal-shirt": -53, "boy-letterman": -53}      # their eyes are higher up than the others'
ACE = 112, 300
HAND = 172, 140                                        # where the ball leaves his hand
HIGH, LOW, FAR = (402, 128), (402, 170), (346, 150)    # the two spots a bat gets to, and the one that's too far away
REACH, LATE, RIGHT = 0.17, 0.06, 0.06                  # that far from the right moment is a clean hit, and that close is perfect
EARLIER, LATER = 0.36, 0.27                            # so much too early or too late still touches the ball, and that's half the points
# everything happens on the beat: he stands there, he lifts his knee, he throws, and one or two beats later the ball is there
BEATS = {"fast": 1, "hide": 1, "shake": 1, "slow": 2, "curve": 2, "last": 3}
# what the camera sees behind his back, and what the TV puts next to it
SEES = {"slow": ("grip_slow", "sign_slow"), "fast": ("grip_fast", "sign_fast"), "curve": ("grip_curve", "sign_drop"), "shake": ("grip_fast", None), "hide": ("grip_glove", None),
        "last": ("grip_slow", "sign_slow")}
# number 80 to 104. + is a high one, - is a low one, and ! is too far away, so he shouldn't swing at all
PLAN = ("slow+ slow- fast+ fast- slow+ "
        "curve- fast+ curve- slow! slow- fast+ curve- "
        "slow+ fast! fast- shake+ hide- slow! "
        "fast+ curve- slow+ fast- hide+ curve- fast+").split()
GOOD = len([what for what in PLAN if what[-1] != "!"]) + 1
# When he swings decides where it goes. This is the camera in the outfield, so left and right are the other way round:
# early goes to third base, and that's on the right, late goes to first base, on the left, and right on time goes straight back
EARLY = "pizza lamp car seeds lamp popcorn car lamp popcorn lamp".split()
TOO_LATE = "letters balloon letters lamp letters balloon popcorn lamp balloon lamp lamp".split()
ON_TIME = "up_high cap lens umpire dust gull bat rocket water lens".split()
LUCKY = "drops_it his_eye a_bird his_phone his_shoe".split()
CREAM, GOLD, RED = "#f4ead6", "#ffc94f", "#ff5a4a"
POLE = 316                                             # where it stands in the last picture but one


class Throw:
    """One ball on its way. A curve looks like a high one until it's almost there."""

    def __init__(self, n, kind, high, seconds, lob=8, out=False):
        self.n, self.kind, self.high, self.seconds, self.lob, self.out = n, kind, high, seconds, lob, out
        self.time = 0
        self.over = self.swung = self.hit = self.perfect = self.clean = False
        self.off = 0
        self.ball = Actor("baseball", HAND[0], HAND[1], scale=0.75, shadow=False, layer="air")

    @property
    def left(self):
        return self.seconds - self.time

    @property
    def spot(self):
        return FAR if self.out else HIGH if self.high else LOW

    def step(self, dt):
        self.time += dt
        f = self.time / self.seconds
        x, to = self.spot
        if self.kind == "curve":
            k = clamp((f - 0.5) / 0.5, 0, 1)
            to = mix(HIGH[1] - 10, LOW[1], k * k)
        b = self.ball
        # nobody hit it, so it flies on into his glove
        k = min(f, 1 + 14 / (x - HAND[0]))
        b.x, b.y = mix(HAND[0], x, k), mix(HAND[1], to, min(1, f)) - self.lob * math.sin(math.pi * min(1, f)) + 8
        b.scale, b.angle = mix(0.8, 0.55, min(1, f)), f * 900


class Final(Field):
    title = "One Hundred and Five"
    how = "You're batting in the state final. Hit every good ball until their pitcher has thrown 105. After that he has to stop."
    controls = [("up", "swing high"), ("down", "swing low"), ("click", "high or low, he swings there")]
    arrows_by = {"up": "[click] [up]", "down": "[click] [down]", "right": "[mouse] [right]"}
    goals = (18, 34, 44)
    scene = "final"
    darkness = 0.42
    sounds_like = "stadium"
    school = "A pitcher can throw 105 pitches a day and not one more. The state final is at Everett Memorial Stadium."

    def start(self):
        self.part = "bat"
        self.tails, self.pops_up = [], []              # what a ball leaves behind it, and everything that takes turns
        self.stadium()
        self.judge = Actor("judge", 380, 184)
        self.catcher = Actor("squat", 404, 190)
        self.thor = Actor("star_ready", 470, 214, shadow=False)
        self.cut = Actor("swoosh", 452, 172, shadow=False, alpha=0, layer="air")
        Actor("shadow_plate", 320, 342, layer="floor", shadow=False)
        self.dim = Actor("shadow_ace", 320, 342, layer="floor", shadow=False)
        self.mates = []
        for x, who in ((548, "boy-teal-shirt"), (584, "boy-teal-sweater"), (620, "boy-letterman")):
            one = Actor(who, x, 178, face="south")
            one.cap = Actor("cap_on", shadow=False)
            one.attach(one.cap, 0, CAPS.get(who, -49))
            self.mates.append(one)
        self.ace = Actor("ace_set", *ACE, shadow=False)
        self.his = Actor("ace_cap", shadow=False)
        self.pose("ace_set")
        self.mitt = Actor("target", HIGH[0], HIGH[1] + 15, shadow=False)
        self.ring = Actor("round", HIGH[0], HIGH[1] + 22, shadow=False, alpha=0, layer="air")
        self.grip = Actor("grip_slow", 262, 294, shadow=False)
        self.icon = Actor("sign_slow", 314, 226, shadow=False)
        self.on_tv()
        self.tip = KeyPlate("up", "High", self.thor, y=34)
        self.tip.show()
        self.leave = Words("Let it go", 470, 92, size=2, color=RED, plate=True, layer="air", alpha=0)
        self.reason, self.reads = Words("", 424, 262, size=2, plate=True, layer="air", alpha=0), 0
        self.coming = None                             # the key for the next ball, or "no" for one that's too far away
        self.least = 0.5 * min(2, self.lost_rounds)
        self.aid = 2 * self.least                      # goes up when he misses. With more of it the balls are slower, and he sees the key
        self.pitch, self.why, self.flying, self.moving = None, "", None, None
        self.pops = self.busy = self.hits = self.chances = self.misses = self.streaks = self.lucky = self.broken = self.signs = self.cars = self.bad_ones = 0
        self.lunch = self.hat = self.crack = self.fallen = self.jumps = None
        self.jokes, self.sinks, self.side = [], [], 0
        self.reach = REACH
        self.first, self.last = True, True             # the first two balls wait for him, and space swings where he swung before
        self.early, self.late, self.dead_on = list(EARLY), list(TOO_LATE), list(ON_TIME)
        self.when = 0                                  # the next beat
        self.drift = 0

    def stadium(self):
        """The lamps, everybody in the stands, and what they hold up."""
        self.lamps, self.beams = [], []
        for k, x in enumerate((34, 606)):
            Actor("lamps_off", x, 117, layer="floor", shadow=False)
            for at in (8, 19, 35, 46):
                lamp = Actor("lamps_lit", x - 27 + at, 57, shadow=False, shines=46)
                lamp.side = k
                self.lamps.append(lamp)
            self.beams.append(Actor("beam", 169 if k == 0 else 471, 344, flip=k == 1, layer="floor", shadow=False, alpha=0.5))
        self.far = [crowd("far", rows=3, colors="#6a4aa0 #f0c34a #8b74bd", x=128, y=54, wide=118), crowd("far", rows=3, colors="panthers", x=512, y=54, wide=118)]
        self.fans = [crowd("stand", rows=3, colors="#6a4aa0 #f0c34a #8b74bd", x=150, y=112, wide=330), crowd("stand", rows=3, colors="panthers", x=486, y=112, wide=330)]
        self.cards = [Actor("card_%d" % (n + 1), 24 + 24 * n, 113, z=24, shadow=False, hovers=1.5) for n in range(6)]
        self.balloons = [Actor("balloon-gold", x, y, shadow=False, hovers=3) for x, y in ((172, 96), (208, 104), (240, 92))]
        self.lights = [Actor(None, 424, 190, shines=250, shadow=False), Actor(None, 112, 200, shines=150, shadow=False), Actor(None, 584, 150, shines=110, shadow=False), Actor(None, 262, 246, shines=90, shadow=False), Actor(None, 86, 78, shines=120, shadow=False)]
        self.phones = []
        self.glows, self.out = [], False
        # two of ours at the fence, right in front of the camera
        self.near = [Actor("ours_1_down", 566, 340, shadow=False), Actor("ours_0_down", 632, 330, shadow=False)]

    def on_tv(self):
        """What it says on the board all the time."""
        self.board = tv = Actor("hung_board", 320, 12, shadow=False, joint="top")
        self.count = Words(str(FIRST), size=2, color=GOLD)
        self.dots = [Box(0, 0, 5, 5, "#3b4560", shadow=False) for _ in range(5)]       # three bad balls on top, two strikes under them
        tv.attach(self.count, 108, 40)
        for n, dot in enumerate(self.dots):
            tv.attach(dot, 18 + 9 * (n % 3), 24 if n < 3 else 33)

    # ---- the story

    def play(self):
        yield 0.2
        self.job("Press up for a high ball")
        for i, what in enumerate(PLAN):
            n = FIRST + i
            if n == 81:
                self.job("Press down for a low one")
            elif n == 82:
                self.job("Hit the good ones until pitch 105")
                self.tell("Two fingers! This one's fast", None, 2.4)
            elif n == 83:
                self.tell("Swing when the ring is small", None, 3)
            elif n == 85:
                self.tell("It looks high, but it drops!", None, 3.2)
            elif n == 88:
                self.tell("Too far away. Let that one go", None, 3)
            elif n == 90:
                self.catcher.say("It's still up there.", 1.5)
            elif n == 95:
                yield from self.rally()
            elif n == 98:
                yield from self.lights_out()
            elif n == 100:
                short = self.goals[0] - self.score
                self.tell("Five more! You need %d points" % short if short > 1 else "That's 100. Five more!", None, 2.4)
            elif n == 101:
                self.tell("22! The big league record is 21", None, 3)
            yield from self.throw(n, what[:-1], what[-1])
        self.job("The last one he's allowed to throw")
        self.count.pop(2)
        yield 0.9
        yield from self.throw(LAST, "fast", "+")
        if self.score < self.goals[0]:
            yield from self.not_enough()
            return
        yield from self.he_goes()
        yield from self.somebody_else()

    def number(self, n):
        self.count.text = str(n)
        self.count.pop(1.3)

    def pose(self, name):
        """His cap goes where his head goes, as long as he has it."""
        self.ace.picture = name
        if self.his:
            self.ace.attach(self.his, -10 + {"ace_throw": 8, "ace_done": -12}.get(name, 0), -152)

    def pace(self, n):
        """How long one beat is. He gets faster, and waits a little for somebody who misses a lot or lost before."""
        beat = 0.64 if n < 85 else 0.57 if n < 92 else 0.53 if n < 98 else 0.5
        return 0.8 if n == LAST else beat * (1 + 0.13 * self.aid)

    def stomp(self, loud=0.5):
        """Everybody in the stands, with both feet, and louder when he's almost at 105."""
        self.sound("stands_stomp" if loud > 0.5 else "stands_stomp_soft")
        for one in self.fans + self.far:
            one.hop(3, 0.16)

    def shows(self, kind):
        grip, icon = SEES[kind]
        self.grip.picture = grip
        self.grip.pop(1.12)
        # from number 95 on nobody says what's coming, so he has to look at the hand
        told = icon and (self.hat is None or self.reach > REACH or self.aid > 0)
        self.icon.alpha = 1 if told else 0
        if told:
            self.icon.picture = icon
            self.icon.pop(1.3)

    def till(self, when):
        """Waits for a beat. They're counted from the first one, so he never gets late."""
        while self.time < when:
            yield

    def glove(self, spot, seconds=0.12):
        """Where the catcher holds his glove, that's where the ball is going to be."""
        self.mitt.glide(spot[0], spot[1] + 15, seconds)
        self.catcher.glide(372 if spot is FAR else 404, 190, seconds + 0.06)

    def throw(self, n, kind, where):
        beat = self.pace(n)
        yield from self.till(self.when)
        t = max(self.when, self.time - 0.05)
        loud = 0.35 + 0.35 * (n - FIRST) / (LAST - FIRST)
        high, out = where == "+", where == "!"
        spot = FAR if out else HIGH if high else LOW
        self.number(n)
        self.pose("ace_set")
        self.shows(kind)
        self.stomp(loud)
        self.glove({HIGH: LOW, LOW: HIGH}[spot] if kind == "shake" else spot)
        key = "no" if out else "up" if high else "down"
        self.coming = key if kind != "shake" else None
        yield from self.till(t + beat)
        if kind == "shake":
            self.ace.wiggle()
            self.ace.say("No.", 0.7)
            self.stomp(loud)
            t += beat
            yield from self.till(t + beat * 0.5)
            self.glove(spot)
            self.coming = key
            self.sound("cloth")
            yield from self.till(t + beat)
        if self.out and n != LAST:                     # in the dark he hurries and leaves out the knee
            t -= beat
        else:
            self.pose("ace_up")
            self.stomp(loud)
        yield from self.till(t + 2 * beat - 0.1)
        self.pose("ace_throw")
        yield from self.till(t + 2 * beat)
        self.sound("whoosh")
        flies = BEATS[kind] * beat * (1.5 if n == LAST else 1)
        self.pitch = p = Throw(n, kind, high, flies, out=out)
        self.tail(p.ball, "#ffd98a" if kind in ("fast", "hide", "shake") else "#cfe6ff", 7)
        self.after(0.2, self.pose, "ace_done")
        if BEATS[kind] > 1:
            self.after(beat, self.stomp, loud)         # a slow one needs a beat more
        if not out:
            self.chances += 1
        yield self.until(lambda: p.over)
        self.ring.alpha = 0
        self.coming = None
        self.when = t + (3 + BEATS[kind]) * beat
        if p.hit:
            self.foul(p)
        elif p.out and not p.swung:
            self.too_far(p)
        else:
            yield from self.missed(p)
            self.when = max(self.when, self.time)
        if n == LAST:
            yield 1

    # ---- the bat

    def press(self, key):
        if self.part == "wave":
            if key in ("right", "space", "enter"):
                self.blow()
        elif self.part == "plate":
            self.leaps()
        elif self.part == "clap":
            self.clap()
        elif key in ("up", "down"):
            self.swing(key == "up")
        elif key in ("space", "enter"):
            self.swing(self.last)

    def click(self, x, y, thing):
        if self.part == "wave":
            self.blow()
        elif self.part == "plate":
            self.leaps()
        elif self.part == "clap":
            self.clap()
        else:
            self.swing(y < 150)

    def swing(self, high):
        if self.busy > 0 or self.over or self.part != "bat":
            return
        self.busy, self.last = 0.42, high
        self.sound("whoosh")
        self.poses((0.17, "star_high" if high else "star_low"), (0.2, "star_done"))
        self.cut.y = 170 if high else 206
        self.cut.alpha = 0.9
        p = self.pitch
        if not p or p.over or p.swung:
            return
        off = p.time - p.seconds - LATE                # less than 0 is early
        good = not p.out and high == p.high
        if good and (abs(off) < self.reach or -min(EARLIER, p.seconds / 2) < off < LATER):
            p.over = p.hit = p.swung = True
            p.off, p.perfect, p.clean = off, abs(off) < RIGHT, abs(off) < self.reach
        elif self.first:                               # nothing counts yet, and the ball stays there
            self.how_it_was("Too early. Wait for the ring" if good else "That one's high. Press up" if p.high else "That one's low. Press down", RED, 1.6)
        else:
            p.swung = True
            self.why = "Too far away" if p.out else "That one was high" if p.high and not high else "That one was low" if high and not p.high else "Too early" if off < 0 else "Too late"

    def how_it_was(self, text, color=CREAM, seconds=1.1):
        """How his swing was. It's on the ground between him and the ball, where he's looking anyway."""
        self.reason.text, self.reason.color, self.reason.alpha = text, color, 1
        self.reads = self.time + seconds

    def hints(self):
        """The key for the next ball is over his head: for the first ones, and again after a miss. It's pale until it's time."""
        p = self.pitch if self.pitch and not self.pitch.over else None
        key = self.coming if not (p and p.swung) else None
        self.leave.alpha = 1 if key == "no" and (self.aid > 0 or self.bad_ones == 0) else 0
        if key in ("up", "down") and (self.hits < 3 or self.aid > 0):
            self.tip.show(key, "High" if key == "up" else "Low", self.out or bool(p) and p.left < 0.4)   # pale is too dark without the lamps
            self.tip.alpha = max(0.9, self.tip.alpha)  # and a whole crowd sits right behind it
        else:
            self.tip.show()

    def poses(self, *those):
        self.cancel(self.moving)

        def go():
            for seconds, picture in those:
                self.thor.picture = picture
                yield seconds
            self.thor.picture = "star_ready"
        self.moving = self.run(go())

    def update(self, dt):
        self.follow_tails()
        if self.part == "wave":
            self.waving(dt)
        if self.reason.alpha and self.time > self.reads:
            self.reason.alpha = 0
        if self.part != "bat":
            return
        self.hints()
        self.busy = max(0, self.busy - dt)
        self.cut.alpha = max(0, self.cut.alpha - dt * 6)
        if self.out and len(self.phones) > 1:
            k = 0.5 + 0.5 * math.sin(self.time * 2.4)
            self.phones[0].alpha, self.phones[1].alpha = 0.35 + 0.65 * k, 1 - 0.65 * k
        p = self.pitch
        if not p or p.over:
            return
        p.step(dt)
        if self.first and p.left < -0.05:
            p.time = p.seconds + 0.05
            if self.time > self.pops:
                self.pops = self.time + 0.8
                self.tip.pop(1.3)
        x, y = p.spot
        self.ring.scale = clamp(0.5 + p.left * 1.6, 0.5, 2.4)
        self.ring.tint = RED if p.out else None
        self.ring.x, self.ring.y = x, y + 22 * self.ring.scale
        self.ring.alpha = 0.95 if p.left > -0.06 else 0
        if p.left < -max(self.reach, LATER) - LATE:
            p.over = True

    # ---- what a ball leaves behind it

    def tail(self, ball, color=CREAM, long=9):
        line = Line([], color, 4, layer="air", alpha=0.55)
        self.tails.append([line, ball, long, []])

    def follow_tails(self):
        for one in list(self.tails):
            line, ball, long, dots = one
            if not ball.gone:
                dots.append((round(ball.x, 1), round(ball.y - ball.z - 14 * ball.scale, 1)))
            if dots and (ball.gone or len(dots) > long):
                dots.pop(0)
            if ball.gone and len(dots) < 2:
                line.remove()
                self.tails.remove(one)
            else:
                line.points = list(dots)

    def goes(self, b, x, y, seconds, high, size=0.35):
        b.grow(size, seconds)
        return b.toss(x, y, seconds, high)

    # ---- when he misses, and when he's right not to swing

    def strike(self):
        """Two of them light up. After that a ball he hits into the stands doesn't count any more, that's how it is in baseball."""
        for dot in self.dots[3:]:
            if dot.color != RED:
                dot.color = RED
                dot.pop(1.8)
                return True
        return False

    def too_far(self, p):
        """A bad one, and he let it go. With four of them he'd get to walk to first base."""
        self.sound("glove")
        p.ball.remove()
        self.mitt.pop(1.3)
        dot = self.dots[min(self.bad_ones, 2)]
        dot.color = "#6fe08a"
        dot.pop(2)
        self.bad_ones += 1
        self.judge.say("Ball!" if self.bad_ones < 3 else "Ball three!", 0.9)
        self.mates[self.bad_ones % 3].hop(14)
        self.float("Good eye!", (560, 116), "good")
        if self.bad_ones == 3:
            self.after(1, self.tell, "One more and you walk to first", None, 2.4)

    def missed(self, p):
        self.misses += 1
        self.aid = min(3, self.aid + 1)
        self.streaks = 0
        self.sound("glove")
        p.ball.remove()
        self.mitt.pop(1.2)
        self.how_it_was(self.why if p.swung else "You didn't swing", RED)
        self.why = ""
        self.bad(self.thor)
        if self.strike():
            self.judge.say("Strike!", 0.9)
            yield 0.7
            return
        # it would be his third one, but he's lucky, and every time it's something else
        lucky = getattr(self, LUCKY[self.lucky % len(LUCKY)])
        self.lucky += 1
        yield from lucky()

    def drops_it(self):
        b = Actor("baseball", self.mitt.x, self.mitt.y, scale=0.5)
        b.toss(356, 208, 0.5, 26)
        self.sound("plop")
        self.catcher.wiggle()
        self.judge.say("He dropped it!", 1.1)
        yield 1.2
        b.remove()

    def his_eye(self):
        self.judge.say("Something's in my eye.", 1.4)
        self.judge.wiggle()
        yield 1.4

    def his_phone(self):
        self.sound("his_phone")
        self.judge.say("Sorry, that's my phone.", 1.3)
        yield 1.3

    def his_shoe(self):
        self.judge.picture = "judge_stop"
        self.judge.say("Wait, my shoe's open.", 1.3)
        yield 1.3
        self.judge.picture = "judge"

    def a_bird(self):
        bird = Actor("gull-standing", 300, 214, scale=0.9)
        self.sound("gull")
        self.judge.picture = "judge_stop"
        self.judge.say("Time! There's a bird.", 1.3)
        for x in (330, 360, 388):
            yield bird.toss(x, 214, 0.28, 12)
        yield 0.3
        bird.picture = "gull-flap"
        bird.glide(700, 30, 1.2)
        self.after(1.3, bird.remove)
        self.judge.picture = "judge"

    # ---- everything he hits

    def foul(self, p):
        """He's too good for a real hit, so all of them go somewhere else, and something gets broken. The next throw doesn't wait for it."""
        self.hits += 1
        self.score += 2 if p.clean else 1
        self.misses = 0
        self.aid = max(self.least, self.aid - 0.5)
        self.first = self.first and self.hits < 2
        self.streaks += 1
        self.strike()
        b = p.ball
        b.scale = 0.55
        self.sound("crack")
        self.freeze(0.07 if p.perfect else 0.04)
        self.shake(5 if p.perfect else 3, 0.2)
        self.burst("sparks", (b.x, b.y - 8), 12 if p.perfect else 6)
        self.how_it_was("Perfect! +2" if p.perfect else "Good hit! +2" if p.clean else "A bit early +1" if p.off < 0 else "A bit late +1", GOLD if p.clean else CREAM)
        self.good(None, 0)
        self.streak = 0                                # every one counts the same, so there's no x2 on top
        self.run(self.they_cheer())
        self.judge.picture = "judge_foul"
        self.after(0.5, self.calm)
        those = self.dead_on if p.perfect else self.early if p.off < 0 else self.late
        self.side = 1 if p.off < 0 else 0
        if self.hits == 1:
            those, name = None, "up_high"              # the first one goes up, and he meets it again at the very end
            self.dead_on.remove(name)
        elif p.n == LAST:
            those, name = None, "tv"
        if those is not None:
            name = those.pop(0) if those else "caught"
        self.jokes.append(self.run(getattr(self, name)(b)))

    def they_cheer(self):
        for n, one in enumerate(self.near):
            one.picture = "ours_%d_up" % (1 - n)
            one.hop(14, 0.3)
        yield 0.55
        for n, one in enumerate(self.near):
            one.picture = "ours_%d_down" % (1 - n)

    def calm(self):
        if self.judge.picture == "judge_foul":
            self.judge.picture = "judge"

    def crumbs(self, x, y, wide=52, tint=None, n=12):
        for _ in range(n):
            bit = Actor("popcorn", x, y, layer="air", shadow=False, tint=tint)
            bit.toss(x + random.uniform(-wide, wide), y + 16 + random.uniform(-10, 24), random.uniform(0.6, 1), random.uniform(30, 80))
            self.after(1.1, bit.remove)

    def popcorn(self, b):
        x = random.choice((520, 586)) if self.side else random.choice((46, 160))
        yield self.goes(b, x, 88, 0.55, 60)
        b.remove()
        self.sound("paper")
        self.broken += 1
        self.crumbs(x, 86)
        self.float("My popcorn!", (x, 62))

    def seeds(self, b):
        """That's what they eat on every bench. The ball lands right in the bag."""
        x = self.mates[1].x
        yield self.goes(b, x, 150, 0.5, 60)
        b.remove()
        self.sound("paper")
        self.broken += 1
        self.crumbs(x, 146, 44, "#8d7350", 16)
        for one in self.mates:
            one.hop(12)
        self.mates[1].say("My sunflower seeds!", 1.2)

    def caught(self, b):
        """Nothing's left over there, so somebody catches it and holds it up."""
        x = random.randrange(500, 620) if self.side else random.randrange(30, 180)
        yield self.goes(b, x, 80, 0.55, 60, 0.45)
        self.sound("catch")
        self.fans[self.side].wave()
        self.float("I got it!", (x, 58))
        for _ in range(4):
            yield b.hop(10, 0.28)
        b.remove()

    def lens(self, b):
        """Right into the camera. Two balls later the TV takes another one."""
        x, y = (590, 270) if self.crack is None else (24, 262)
        b.grow(6, 0.4)
        yield b.glide(x, y, 0.4)
        self.freeze(0.08)
        self.shake(9, 0.3)
        self.sound("glass")
        self.broken += 1
        b.remove()
        self.crack = Actor("crack", x, y + 80, layer="air", shadow=False, alpha=0.85, flip=x < 320)
        self.float("The camera!", (clamp(x, 60, 580), 210))
        yield 3.6
        self.sound("switch")
        self.shake(3, 0.1)
        self.crack.alpha = 0

    def pizza(self, b):
        """Somebody was eating that."""
        yield self.goes(b, 500, 84, 0.5, 40)
        b.remove()
        self.sound("paper")
        self.broken += 1
        self.float("My pizza!", (500, 60))
        slice_ = Actor("pizza", 500, 84, shadow=False, layer="air")
        slice_.turn(700, 0.7)
        yield slice_.toss(self.judge.x, self.judge.y - 84, 0.7, 60)
        slice_.remove()
        self.sound("plop")
        self.lunch = Actor("pizza", shadow=False)
        self.judge.attach(self.lunch, 0, -72)
        self.judge.say("Is that pepperoni?", 1.2)

    def balloon(self, b):
        one = self.balloons.pop()
        yield self.goes(b, one.x, one.y - 14, 0.5, 30)
        self.sound("cork_pop")
        self.burst("sparks", (one.x, one.y - 16), 10)
        one.remove()
        self.broken += 1
        b.toss(b.x - 30, 110, 0.4, 8)
        yield 0.4
        b.remove()

    def lamp(self, b):
        """One light less, and it really gets darker on that side."""
        those = [lamp for lamp in self.lamps if lamp.side == self.side]
        side = self.side
        if not those or self.out:
            yield from self.popcorn(b)
            return
        lamp = random.choice(those)
        self.lamps.remove(lamp)
        yield self.goes(b, lamp.x, lamp.y - 14, 0.58, 30)
        b.toss(b.x + random.choice((-20, 20)), 100, 0.4, 10)
        self.sound("breaker")
        self.burst("sparks", (lamp.x, lamp.y - 16), 14)
        lamp.remove()
        self.broken += 1
        self.beams[side].alpha = 0.5 * (len(those) - 1) / 4
        self.darkness = min(0.62, self.darkness + 0.03)
        yield 0.4
        b.remove()

    def letters(self, b):
        """First it says UMNER, then UMN, and in the end only UM."""
        those = ((0,), (4, 5), (3,))[min(self.signs, 2)]
        self.signs += 1
        gone = [self.cards[n] for n in those]
        yield self.goes(b, gone[0].x + 8, 78, 0.55, 50)
        b.remove()
        self.sound("board")
        self.broken += 1
        for k, card in enumerate(gone):
            card.hovers = 0
            card.turn(random.choice((-200, 200)), 0.7)
            card.toss(card.x + 14 * k - 4, 172, 0.7, 40)
        yield 1.1
        for card in gone:
            card.remove()

    def cap(self, b):
        """Right back at him. He keeps his head, but not his cap."""
        cap, self.his = self.his, None
        yield self.goes(b, 100, 146, 0.24, 4, 0.8)
        self.ace.drop(cap)
        self.sound("cloth")
        self.fallen = cap
        cap.turn(-360, 0.9)
        cap.toss(30, 298, 0.9, 120)
        b.toss(-60, 90, 0.3, 10)
        self.ace.wiggle()
        self.ace.say("Hey!", 1)
        self.broken += 1
        yield 0.95
        b.remove()

    def up_high(self, b):
        """Straight up, so high that it doesn't come down any more, and he stands there with his glove."""
        c = self.catcher
        self.flying = True
        c.picture = "squat_up"
        yield b.glide(b.x + 6, -60, 0.5)
        b.remove()
        c.say("I've got it!", 1)
        yield 1.2
        c.picture = "squat"

    def car(self, b):
        """Out of the stadium, and then it's quiet for a moment."""
        yield self.goes(b, 676, 40, 0.6, 90, 0.15)
        b.remove()
        yield 0.3
        self.sound("glass")
        self.shake(2, 0.2)
        self.broken += 1
        self.cars += 1
        self.judge.say("That's my car." if self.cars == 1 else "My wife's car too.", 1.4)

    def umpire(self, b):
        """Straight back into his mask."""
        yield self.goes(b, self.judge.x, self.judge.y, 0.16, 6, 0.6)
        b.z = 60
        self.sound("metal")
        self.freeze(0.06)
        b.toss(self.judge.x - 44, 200, 0.5, 40)
        self.judge.picture = "judge_dizzy"
        self.burst("stars", (self.judge.x, 110), 9)
        self.broken += 1
        for a in (14, -16, 12, -10, 0):
            yield self.judge.turn(a, 0.16)
        b.remove()
        self.judge.picture = "judge"

    def dust(self, b):
        """Into the bag with the white powder that keeps his fingers dry."""
        yield self.goes(b, 178, 292, 0.3, 8, 0.7)
        b.remove()
        self.sound("plop")
        self.broken += 1
        for k in range(5):
            puff = Actor("puff-big", 178 - 14 * k, 292 - 9 * k, scale=1.4, shadow=False, layer="air", alpha=0.9)
            puff.glide(178 - 34 * k, 250 - 26 * k, 1)
            puff.grow(2.4, 1)
            self.after(1, puff.remove)
        yield 0.45
        self.ace.say("Achoo!", 0.9)
        self.ace.hop(6)

    def gull(self, b):
        """She's been waiting for one of these all night."""
        bird = Actor("gull-flap", 700, 60, layer="air", shadow=False, flip=True)
        bird.glide(300, 92, 0.6)
        yield self.goes(b, 300, 86, 0.6, 40, 0.5)
        self.sound("gull")
        bird.glide(-60, 40, 1)
        yield b.glide(-60, 34, 1)
        bird.remove()
        b.remove()
        self.broken += 1

    def rocket(self, b):
        """The box with the fireworks for after the game."""
        yield self.goes(b, 236, 70, 0.5, 40)
        b.remove()
        self.sound("firework")
        self.broken += 1
        self.run(self.boom(236, 66, 0))
        yield 0.5
        self.judge.say("Those are for later!", 1.2)

    def water(self, b):
        """It hits the sprinkler, and that one goes around twice before it stops."""
        x, y = 566, 250
        yield self.goes(b, x, y, 0.4, 40, 0.5)
        self.sound("metal")
        b.toss(x + 60, 330, 0.5, 30)
        self.sound("wash")
        self.broken += 1
        arcs = [Line([], c, 2, alpha=0.75, layer="air") for c in ("#bfe6ff", "#8fc6ee", "#e6f6ff")]
        t = 0
        while t < 2.4:
            t += self.dt
            for n, arc in enumerate(arcs):
                far = 86 * math.cos(t * 5 + n * 0.16)
                arc.points = [(x + far * k / 9, y - 60 * math.sin(math.pi * k / 9) * (1 - 0.1 * n) + 10 * k / 9) for k in range(1, 10) if (k + int(t * 30) + n) % 4]
            yield
        for arc in arcs:
            arc.remove()
        b.remove()

    def tv(self, b):
        """Number 105 goes right into the board, and that's how everybody sees it."""
        yield self.goes(b, 420, 48, 0.5, 30, 0.7)
        self.sound("metal")
        self.freeze(0.08)
        self.shake(6, 0.3)
        self.burst("sparks", (426, 40), 16)
        b.toss(330, 330, 0.8, 20)
        self.broken += 1
        self.count.color = RED
        if self.out:
            self.run(self.lights_on())
        for a in (-7, 5, -5, 2, -3):                   # and there it stays, a little crooked
            yield self.board.turn(a, 0.14)
        b.remove()

    def bat(self, b):
        """It breaks, and somebody throws him another one."""
        self.cancel(self.moving)
        self.busy = 1.2
        self.thor.picture = "star_broken"
        self.sound("stick")
        self.broken += 1
        half = Actor("half_bat", 392, 150, layer="air", shadow=False)
        half.turn(900, 0.9)
        half.toss(214, 236, 0.9, 90)
        b.toss(330, 330, 0.7, 40)
        one = self.mates[0]
        one.hop(16)
        one.say("Take mine!", 1)
        yield 0.35
        new = Actor("loose_bat", one.x, one.y - 20, shadow=False, layer="air")
        new.turn(720, 0.5)
        yield new.toss(self.thor.x + 20, 176, 0.5, 70)
        new.remove()
        self.sound("catch")
        self.thor.picture = "star_ready"
        self.busy = 0
        yield 0.3
        b.remove()
        half.remove()

    def boom(self, x, y, color, light=None):
        """One rocket from the first spark to the last."""
        light = light or ("#ffb04a", "#ff5fb0", "#6fe6ff")[color]
        glow = Actor("soft_light", x, y + 100, tint=light, alpha=0.6, shadow=False, layer="air", scale=1.2)
        fire = Actor("fire_%d_0" % color, x, y + 48, shadow=False, layer="air")
        self.sinks += [glow, fire]
        for n in range(8):
            fire.picture = "fire_%d_%d" % (color, n)
            glow.alpha = 0.6 * (1 - n / 8)
            yield 0.085
        for one in (glow, fire):
            if one in self.sinks:
                self.sinks.remove(one)
            one.remove()

    # ---- number 95, number 100, number 105 and what comes after that

    def rally(self):
        """Everybody turns his cap inside out, because that's how you get runs."""
        self.tell("Caps inside out, for luck!", None, 2.2)
        self.after(2.3, self.tell, "No more signs. Watch his hand", None, 3)
        for one in self.mates:
            one.hop(20)
            one.cap.picture = "cap_in"
            one.cap.pop(1.5)
            self.sound("cloth")
            yield 0.16
        self.thor.hop(16)
        self.hat = Actor("cap_in", shadow=False)
        self.thor.attach(self.hat, 4, -88)
        self.hat.pop(1.6)
        self.fans[1].wave()
        self.cheer([])                                 # a wave goes through them, so this is only what you hear
        yield 0.7
        self.when = self.time

    def lights_out(self):
        """Too many balls in the lamps. Now they only have the light of a hundred phones."""
        self.out = True
        self.job("Hit the good ones until pitch 105")
        for k in (0.25, 1, 0):                         # it flickers once, and then it's gone
            self.sound("switch" if k else "breaker")
            for lamp in self.lamps:
                lamp.alpha = k
                lamp.shines = 46 if k == 1 else 0
            for beam in self.beams:
                beam.alpha = 0.5 * k
            self.darkness = 0.94 if k < 1 else 0.42
            yield 0.16
        self.sound("gasp")
        for one, wide in zip(self.lights, (60, 44, 0, 30, 0)):
            one.shines = wide
        yield 0.6
        self.tell("The lights are out! Phones up!", None, 2.6)
        self.cheer([])
        for n in (0, 1):
            self.sound("switch")
            self.phones.append(Actor("phones_%d" % (n + 1), 320, 112, shadow=False, layer="screen"))
            self.darkness = 0.9 - 0.04 * n
            for fans in (self.fans[n], self.far[n]):
                fans.wave()
            yield 0.3
        for x in (52, 190, 470, 598):
            self.glows.append(Actor("soft_light", x, 172, tint="#bcd6ff", alpha=0.3, shadow=False, layer="screen"))
        for x, y, wide in ((424, 190, 150), (424, 190, 106), (112, 200, 150), (112, 200, 106), (584, 150, 64), (262, 246, 78), (268, 196, 140)):
            self.glows.append(Actor(None, x, y, shines=wide, shadow=False))   # more rings, so the light fades out
        for one, wide in zip(self.lights, (128, 128, 50, 62, 0)):
            one.shines = wide
        self.when = self.time

    def lights_on(self):
        """Number 105 hits the box they all hang on, and that repairs it."""
        self.out = False
        for k in (1, 0, 1):
            for lamp in self.lamps:
                lamp.alpha = k
                lamp.shines = 46 * k
            for beam in self.beams:
                beam.alpha = 0.7 * k
            self.darkness = 0.24 if k else 0.7
            self.sound("switch")
            yield 0.1
        for one, wide in zip(self.lights, (260, 170, 120, 90, 120)):
            one.shines = wide
        for one in self.phones + self.glows:
            one.remove()
        self.phones, self.glows = [], []

    def not_enough(self):
        """Without a star they never get to the next pitcher, so he can't win and lose at once."""
        self.job()
        if self.out:
            yield from self.lights_on()
        self.judge.picture = "judge_stop"
        self.judge.say("Three outs. That's the game.", 1.6)
        self.sound("groan")
        yield 1.8
        yield self.banner("3 to 0", "Sumner wins, and you're second in the whole state.", 2.4)
        self.finish("Second in the state", "You hit %d of %d good balls." % (self.hits, GOOD), "Hit a few more, and you bat against the next pitcher.")

    def he_goes(self):
        """That's the rule, and he knows it. He was so good that both sides clap for him."""
        self.job()
        if self.out:                                   # he missed the last one, but nobody plays on in the dark
            yield from self.lights_on()
        self.grip.alpha = self.icon.alpha = 0
        self.judge.picture = "judge_stop"
        self.judge.say("105. You have to go.", 1.2)
        self.count.color = RED
        self.count.pop(2)
        self.pose("ace_set")
        yield 1.2
        self.ace.say("One more?", 0.7)
        yield 0.75
        self.judge.say("No.", 0.8)
        yield 0.4
        cap = self.his or self.fallen
        if self.his:
            self.ace.drop(cap)
            self.his = None
        cap.angle = 0
        self.ace.picture = "ace_throw"
        yield cap.toss(172, 158, 0.35, 20)
        self.part = "clap"
        self.job("He was that good. Clap for him!")
        self.tip.show("space", "Clap")
        self.clap()
        for k in range(8):
            cap.hop(9, 0.28)
            if k % 2 == 0:
                for one in self.fans:
                    one.hop(4, 0.2)
            yield 0.3
        self.part = "bat"
        self.tip.show()
        self.job("This one's slow. Wait for it")
        self.judge.picture = "judge"
        self.ace.picture = "ace_set"
        self.his = cap
        self.pose("ace_set")
        self.ace.hops = True
        self.run(self.walks_off())

    def clap(self):
        """Every press is a clap, and everybody else claps along, on both sides."""
        self.sound("stands_clap")
        for n, one in enumerate(self.near):
            one.hop(12, 0.26)
            one.picture = "ours_%d_up" % (1 - n)
        self.thor.hop(8, 0.2)
        for one in self.mates:
            one.hop(random.uniform(6, 14), 0.26)
        side = random.choice((0, 1))
        self.fans[side].wave(0.8)
        self.burst("stars", (random.randrange(60, 300) + 300 * side, 96), 3)

    def walks_off(self):
        yield self.ace.glide(-130, 300, 0.7)
        self.ace.remove()

    def somebody_else(self):
        """The one who has to throw now is a lot smaller, and it takes a while until it gets there."""
        self.reach = 0.32
        self.new = Actor("rookie_set", -110, 300, hops=True, shadow=False)
        self.sound("runners")
        self.count.text, self.count.color = "0", GOLD
        for n, one in enumerate(self.near):
            one.picture = "ours_%d_down" % (1 - n)
        yield 0.3
        yield self.new.glide(ACE[0], 300, 0.8)
        self.new.say("Hi.", 0.8)
        yield 0.3
        for n in range(1, 4):
            self.number(n)
            self.new.picture = "rookie_set"
            self.shows("last")
            self.grip.alpha = 1
            self.glove(HIGH)
            self.coming, self.aid = "up", 1              # so he sees the key
            yield 0.6
            self.new.picture = "rookie_throw"
            self.sound("whoosh")
            for k in range(6):
                self.after(0.4 * k, self.stomp, 0.3 + 0.12 * k)
            self.pitch = p = Throw(LAST + n, "last", True, 2.4, lob=78)
            self.tail(p.ball, "#fff2c4", 14)
            yield self.until(lambda: p.over)
            self.ring.alpha = 0
            if p.hit:
                yield from self.goes_out(p.ball)
                yield from self.at_the_pole()
                yield from self.home_plate()
                return
            p.ball.remove()
            self.sound("glove")
            self.coming = None
            self.how_it_was(self.why if p.swung else "You didn't swing", RED)
            self.why = ""
            self.bad(self.thor)
            self.judge.say(("Strike one!", "Strike two!", "Strike three!")[n - 1], 1)
            yield 1
        self.sound("groan")
        self.job()
        yield self.banner("3 to 0", "Sumner wins, and you're second in the whole state.", 2.4)
        self.finish("Second in the state", "You hit %d of %d good balls." % (self.hits, GOOD))

    def goes_out(self, b):
        """Everybody hears right away that this one's different."""
        self.coming = None
        self.job()
        self.sound("crack")
        self.freeze(0.22)
        self.shake(9, 0.4)
        self.burst("sparks", (b.x, b.y - 8), 20)
        self.good((300, 156), 0, "That's gone!")
        for one in self.fans + self.far:
            one.hop(9, 0.3)
        b.grow(0.9, 0.6)
        yield b.glide(330, -60, 0.6)
        b.remove()
        yield 0.35

    def clear(self):
        """The TV goes to another camera, so nothing from here can stay."""
        for one in self.jokes:
            self.cancel(one)
        self.jokes, self.tails, self.sinks = [], [], []
        for one in list(self._all):
            if not one.gone:
                one.remove()
        self.phones = []

    # ---- left field: it's on its way out, and everybody waves

    def at_the_pole(self):
        """It goes along right over the line. All night it was good when they went out, but this one has to stay in, so both teams wave at it."""
        self.clear()
        self.part = "wave"
        self.darkness = 0
        self.sound("switch")
        Actor("pole", 320, 342, layer="floor", shadow=False)
        self.boat = Actor("boat_1", 506, 211, shadow=False, hovers=1)
        Actor("soft_light", 506, 252, tint="#ffc46a", alpha=0.5, scale=0.7, shadow=False, layer="floor")
        self.post = Actor("left_pole", POLE, 226, shadow=False, joint="bottom")
        self.them, self.us = [], []
        for n, x in enumerate((26, 96, 164, 232)):
            self.them.append(Actor("them_%d_up" % n, x - 260, 330 + n % 2 * 8, shadow=False))
        for n, x in enumerate((398, 468, 540, 612)):
            self.us.append(Actor("ours_%d_up" % n, x + 260, 330 + n % 2 * 8, shadow=False))
        self.rider = Actor("thor", 434 + 260, 254, face="north", shadow=False)
        for one in self.them:
            one.glide(one.x + 260, one.y, 0.45)
        for one in self.us + [self.rider]:
            one.glide(one.x - 260, one.y, 0.45)
        self.halo = Actor("soft_light", POLE + 60, 190, tint="#fff0c8", alpha=0.42, scale=0.62, shadow=False)
        self.sky = Actor("baseball", POLE + 60, 60, shadow=False, joint="middle")
        self.bits = []
        for n in range(14):
            bit = Actor("popcorn", random.uniform(10, 630), random.uniform(50, 230), shadow=False, layer="air")
            bit.wind = 0
            self.bits.append(bit)
        self.lean, self.t_wave, self.t_gust, self.held_for, self.was_at = [0, 0], 0, 0, 0, None
        self.off_by, self.seen_at, self.pull, self.blowing, self.dongs = 60, 60, 1, False, None
        self.key = KeyPlate("right", "Wave", self.sky, y=94)
        self.job("Wave it to the right of the pole!")
        self.cheer([])                                 # both teams move by themselves here
        yield 0.5
        for again in range(3):
            long = 7 if again == 0 else 5
            self.off_by, self.t_wave, self.t_gust, self.blowing = 60, 0, 0, True
            yield self.until(lambda: self.t_wave > long or self.off_by < -62)
            self.blowing = False
            if self.off_by > 0:
                break
            self.pull = 0.5 if again == 0 else 0
            yield from self.once_more()
        yield from self.dong()

    def blow(self):
        """One wave with both arms."""
        if not self.blowing:
            return
        self.off_by = min(150, self.off_by + 12)
        self.lean[1] = 1
        self.sound("cloth")
        self.key.pop(1.3)
        self.wind(1)

    def wind(self, side):
        way = 1 if side else -1
        for bit in self.bits:
            bit.wind = clamp(bit.wind + way * random.uniform(40, 90), -220, 220)
        self.run(self.gust(self.sky.x - 34 * way, self.sky.y + random.uniform(-22, 22), way))

    def gust(self, x, y, way):
        arc = Line([], "#e8f4ff" if way > 0 else "#d9b8ff", 2, layer="air", alpha=0.8)
        for k in range(8):
            arc.points = [(x + way * (k * 5 + 9 * math.cos(a / 4)), y + 4 * a) for a in range(-4, 5)]
            arc.alpha = 0.8 - 0.1 * k
            yield 0.03
        arc.remove()

    def waving(self, dt):
        """The ball can't decide. Purple pulls all the time, and hard every 0.8 seconds."""
        self.t_wave += dt
        if self.blowing:
            if self.held("right") or self.held("space"):
                self.held_for += dt
                if self.held_for > 0.33:
                    self.held_for = 0
                    self.blow()
            else:
                self.held_for = 0
            if self.mouse and self.mouse_moved:
                if self.was_at is None or self.mouse[0] < self.was_at:
                    self.was_at = self.mouse[0]
                elif self.mouse[0] > self.was_at + 40:
                    self.was_at = self.mouse[0]
                    self.blow()
            k = self.pull * (0.5 if self.off_by < 0 else 1.35 if self.off_by > 80 else 1)
            self.off_by -= 22 * k * dt
            self.t_gust += dt
            if self.t_gust > 0.8:
                self.t_gust = 0
                self.off_by -= 24 * k
                self.lean[0] = 1
                self.wind(0)
        self.seen_at += (self.off_by - self.seen_at) * min(1, dt * 9)
        if self.sky and not self.sky.gone and self.dongs is None:
            self.sky.x = POLE + self.seen_at
            self.sky.y = 84 + 5 * self.t_wave + 6 * math.sin(self.time * 3)
            self.sky.angle += dt * 200
            self.halo.x, self.halo.y = self.sky.x, self.sky.y + 62
        for side, row in enumerate((self.them, self.us)):
            self.lean[side] = max(0, self.lean[side] - dt * 3.4)
            k = math.sin(min(1, self.lean[side]) * math.pi)
            for n, one in enumerate(row + ([self.rider] if side else [])):
                one.angle = (9 if side else -9) * k
                one.z = 9 * k * (0.7 + 0.3 * math.sin(n * 2.1)) + (self.jumps[side] * abs(math.sin(self.time * 8 + n * 1.1)) if self.jumps else 0)
        for bit in self.bits:
            bit.wind *= max(0, 1 - 1.6 * dt)
            bit.x += (bit.wind + 6 * math.sin(self.time * 2 + bit.y * 0.05)) * dt
            bit.y += 16 * dt
            bit.angle += bit.wind * dt * 2
            if bit.y > 240 or not -20 < bit.x < 660:
                bit.x, bit.y = random.uniform(10, 630), 40
        if self.dongs is not None:
            self.dongs += dt
            self.post.angle = 7 * math.sin(self.dongs * 34) * math.exp(-self.dongs * 2.2)

    def once_more(self):
        """It's over there, but it isn't down yet, and the gull likes our side better."""
        self.sound("groan")
        self.float("Too far left!", (POLE - 90, 120), "bad")
        bird = Actor("gull-flap", -40, 60, layer="air", shadow=False)
        low = self.off_by
        yield bird.glide(self.sky.x, self.sky.y - 6, 0.5)
        self.sound("gull")
        self.tell("The bird's on our side!", None, 1.6)
        t = 0
        while t < 0.9:
            t += self.dt
            self.off_by = self.seen_at = mix(low, 60, min(1, t / 0.9))
            bird.x, bird.y = self.sky.x, self.sky.y - 10
            yield
        bird.glide(700, 20, 0.8)
        self.after(0.9, bird.remove)

    def dong(self):
        """All of purple blows at once, it shoots over to the left, and then there's the pole."""
        self.key.remove()
        self.job()
        for one in self.them:
            one.turn(8, 0.3)
        self.sound("gasp")
        yield 0.45
        self.lean[0] = 1
        for k in range(5):
            self.run(self.gust(self.sky.x + 40, self.sky.y - 24 + 12 * k, -1))
        self.sound("sail")
        self.dongs = 0
        self.sky.turn(self.sky.angle - 700, 0.2)
        yield self.sky.glide(POLE + 11, self.sky.y, 0.2)
        self.dongs = 0
        self.sound("foul_pole")
        self.freeze(0.16)
        self.shake(10, 0.5)
        self.burst("sparks", (POLE + 6, self.sky.y), 22)
        self.halo.alpha = 0.7
        self.halo.x = POLE
        self.sky.turn(self.sky.angle + 1400, 1.6)
        self.sky.glide(POLE + 70, -50, 1)
        yield 1.1
        self.judge = Actor("judge_stop", 700, 338, shadow=False, layer="air")
        self.lunch = Actor("pizza", shadow=False)
        self.judge.attach(self.lunch, 0, -72)
        yield self.judge.glide(598, 338, 0.3)
        self.judge.say("It hit the pole. That's a home run!", 1.8)
        yield 1.1
        self.jumps = [0, 14]
        self.cheer([])
        for n, one in enumerate(self.them):
            one.picture = "them_%d_down" % n
        self.sky.stop()
        self.sky.x, self.sky.y = 534, -20
        self.boat.picture = "boat_1_up"
        yield self.sky.glide(524, 170, 0.45)
        self.sky.remove()
        self.halo.alpha = 0
        self.sound("splash")
        self.sound("hull")
        self.burst("drops", (516, 200), 12)
        self.boat.hop(16, 0.4)
        self.judge.glide(720, 338, 0.3)
        self.boat.say("Not again.", 1.3)
        for k in range(2):
            self.burst("confetti", (430 + 110 * k, 90), 14)
        yield 1.3
        self.jumps = None

    # ---- and now he only has to step on it

    def home_plate(self):
        """The whole team waits there. He could walk, but nobody does that in a final."""
        self.clear()
        self.part = "run"
        self.sound("switch")
        self.darkness = 0
        self.rise = self.risen = 0
        self.fans = [crowd("stand", rows=2, colors="#6a4aa0 #f0c34a #8b74bd", x=96, y=100, wide=250), crowd("stand", rows=2, colors="panthers", x=544, y=100, wide=250),
                     crowd("stand", rows=3, colors="#6a4aa0 #f0c34a", x=164, y=168, wide=160), crowd("stand", rows=3, colors="panthers", x=476, y=168, wide=160)]
        self.ours = Words("0", 366, 62, size=2, color=GOLD)
        words = [Words("SUMNER", 300, 42, color=CREAM), Words("3", 366, 42, color=CREAM), Words("BONNEY LAKE", 300, 58, color=CREAM), self.ours]
        self.mates = []
        for n, (x, y, who) in enumerate(((142, 224, "boy-teal-shirt"), (187, 215, "boy-letterman"), (232, 208, "boy-teal-sweater"), (394, 208, "boy-sweater"), (440, 215, "boy-teal-hat"), (486, 224, "boy-blond-letterman"))):
            one = Actor(who, x, y, face="south")
            if n in (0, 1, 2, 3):
                one.cap = Actor("cap_in", shadow=False)
                one.attach(one.cap, 0, CAPS.get(who, -49))
            else:
                one.cap = None
            self.mates.append(one)
        self.judge = Actor("judge_foul", 84, 236)
        self.lunch = Actor("pizza", shadow=False)
        self.judge.attach(self.lunch, 0, -72)
        self.crew = [Actor("ours_%d_up" % n, x, y, shadow=False) for n, x, y in ((0, 48, 352), (1, 134, 362), (2, 508, 362), (3, 594, 352))]
        self.sinks = [Actor("home", 320, 338, layer="floor", shadow=False)] + self.fans + words + self.mates + [self.judge] + self.crew
        self.job("Jump onto home plate!")
        self.jumped = False
        self.run(self.they_jump())
        for n, who in enumerate(("boy-red-hair", "boy-black-hoodie", "boy-gray-jersey")):
            one = Actor(who, 560, 330, face="west")
            self.sinks.append(one)
            self.run(self.comes_home(one, n))
            yield 0.42
        self.thor = Actor("thor", 610, 338, face="west")
        self.hat = Actor("cap_in", shadow=False)
        self.thor.attach(self.hat, 0, -50)
        yield self.thor.glide(396, 268, 0.85)
        self.part = "plate"
        self.thor.drop(self.hat)
        self.hat.toss(452, 290, 0.9, 120)
        self.hat.turn(720, 0.9)
        self.sinks.append(self.hat)
        tip = KeyPlate("space", "Jump", self.thor)
        yield self.until(lambda: self.jumped, 3)
        tip.remove()
        yield from self.the_jump(296 if self.jumped else 200)

    def leaps(self):
        self.jumped = True

    def they_jump(self):
        """The ones in front have their arms up, and they can't stand still."""
        while True:
            for n, one in enumerate(self.crew):
                one.angle = 4 * math.sin(self.time * 5 + n * 1.7)
                one.z = abs(math.sin(self.time * 6 + n)) * 7
            yield

    def comes_home(self, one, n):
        yield one.glide(332, 244, 0.8)
        self.ours.text = str(n + 1)
        self.ours.pop(1.4)
        self.sound("right")
        self.burst("dust", one, 5)
        one.glide((276, 350, 532)[n], (203, 203, 234)[n], 0.5)       # nobody behind the ball he holds up
        one.face = "south"

    def sink(self, much):
        """He goes up, so everything else goes down."""
        by = much - self.risen
        self.risen = much
        for one in self.sinks:
            one.y += by

    def the_jump(self, high):
        self.part = "air"
        self.job()
        x0, y0 = self.thor.x, self.thor.y
        self.thor.alpha = 0
        self.thor.x = 800
        me = self.flyer = Actor("air_up", x0, y0, shadow=False, layer="air")
        self.sound("whoosh")
        self.burst("dust", (x0, y0), 8)
        found = Actor("baseball", 372, 96 - high, shadow=False) if self.flying else None
        if found:
            self.sinks.append(found)
        t, rockets = 0, 0
        spots = ((120, 100, 0), (520, 84, 2), (236, 60, 1), (456, 158, 0), (70, 190, 2), (580, 176, 1), (196, 150, 2), (420, 52, 1), (110, 70, 1), (540, 60, 0), (250, 100, 0), (480, 110, 2))
        up, stay, down = 1.0, 1.8, 0.62
        bits = [Actor("popcorn", random.uniform(30, 610), random.uniform(20, 280) - high, shadow=False, layer="air", swings=30, hovers=4) for _ in range(16)]
        self.sinks += bits
        took = False
        while t < up + stay + down:
            t += self.dt
            if t < up:
                k = 1 - (1 - t / up) ** 2.2
                self.sink(high * k)
                me.x, me.y = mix(x0, 330, k), mix(y0, 176, k)
            elif t < up + stay:
                me.picture = "air_yes" if took else "air_wide"
                me.y = 176 + 5 * math.sin((t - up) * 4)
                me.angle = 7 * math.sin((t - up) * 3)
                if found:
                    found.angle += 6
                    if not took and t > up + 0.55:
                        took = True
                        self.sound("catch")
                        self.sinks.remove(found)
                        me.attach(found, 2, -80)
                        self.float("There it is!", (330, 66), "good")
            else:
                k = min(1, (t - up - stay) / down)
                me.picture = "air_tuck" if k < 0.8 else "air_wide"
                me.angle = 720 * k if k < 0.8 else 0
                self.sink(high * (1 - k ** 2))
                me.x, me.y = mix(330, 320, k), mix(176, 246, k ** 2)
            if t > 0.4 + rockets * 0.19 and rockets < len(spots) and t < up + stay:
                x, y, c = spots[rockets]
                rockets += 1
                self.sound("firework")
                self.run(self.boom(x, y, c))
            yield
        self.sink(0)
        me.angle = 0
        yield from self.four_to_three()

    def four_to_three(self):
        me = self.flyer
        me.x, me.y, me.picture = 320, 246, "air_wide"
        me.thump(6)
        self.shake(10, 0.5)
        self.freeze(0.12)
        self.ours.text = "4"
        self.ours.pop(1.4)
        caps = [one.cap for one in self.mates if one.cap]
        for n, cap in enumerate(caps):
            self.mates[n].drop(cap)
            cap.toss(cap.x + random.uniform(-40, 40), cap.y + 60, 1.7, 150)
            cap.turn(random.choice((-720, 720)), 1.7)
        for one in self.fans:
            one.wave()
        self.cheer()
        for k in range(3):
            self.burst("confetti", (160 + 160 * k, 100), 18)
        self.run(self.party())
        yield 0.35
        me.picture = "air_yes"
        yield 0.7
        self.job("4 to 3. Bonney Lake wins state!")
        for k in range(6):
            me.hop(12, 0.36)
            yield 0.45
        self.finish("4 to 3, you win state!", "You hit %d of %d good balls." % (self.hits, GOOD), "%d things got broken." % self.broken)

    def party(self):
        """Rockets, and everybody jumps until the end."""
        n = 0
        while True:
            x, y, c = ((90, 60, 0), (560, 52, 2), (210, 44, 1), (470, 66, 0), (150, 84, 2), (520, 90, 1))[n % 6]
            n += 1
            self.run(self.boom(x, y, c))
            self.sound("firework")
            for one in self.mates:
                one.hop(random.uniform(12, 22), 0.4)
            yield 0.42

    def demo(self):
        # the start sign covers the place where he stands, so the camera goes over to the right
        self.camera = 146
        Actor("final", 1007, 342, layer="floor", shadow=False, flip=True)
        for _ in range(4):
            yield self.until(lambda: self.pitch and not self.pitch.over and self.pitch.left < 0.02, 6)
            if self.pitch and not self.pitch.out:
                self.tap("up" if self.pitch.high else "down")
            yield 1.2
