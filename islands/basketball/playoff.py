"""Year 4. The game before state, at Emerald Ridge. Two minutes are left, both hoops count, and Thor guards somebody too.

After the timeout somebody from the bench runs with him. He passes to her, their player runs after the ball, and once Thor has
got away from him she throws it back.
"""
import random

from court import HOOPS, THREE, Ball
from live import TAP, Guard, Live
from minigame import Actor, KeyPlate, Words, clamp
from team import FLOOR, Player

THEIRS, OURS = HOOPS                                   # the hoop they shoot at, and the one we do
KNOWS = 46                                             # this close to where Thor shot the last time, their player is ready for it
BENCH = 208                                            # where our bench stands, behind the court
RIM = 505                                              # from here on he's under the hoop
FREE = 128                                             # when their player is this far away from Thor, she throws it back
START = 110                                            # this far he runs with the ball before he can stop and throw
# the one thing to do right now, at the top
WHAT = {"ours": "Run right, then stop and throw",
        "open": "You're open, so throw it now",
        "break": "He's behind you, so run to the hoop",
        "stuck": "Tap Space, and he'll jump at nothing",
        "up": "Let go when you're all the way up",
        "theirs": "Stay close, and jump when he jumps",
        "pass": "Press Space to pass it to her",
        "hers": "Run away from him, she'll pass it back",
        "loose": "Get the ball"}
CHANGES = "ours", "open", "break", "stuck"              # these come and go while he runs around with the ball


class Mate(Player):
    """Somebody from our team. One arm goes up when she wants the ball, and on the bench it does when something goes well."""
    waves = 0                                          # for how many more seconds
    goes = False                                       # she's on her way somewhere

    def show(self, dt, bounce=False):
        self.waves -= dt
        Player.show(self, dt, bounce)

    def pose(self, runs, bounce):
        if self.ball or self.since or runs or self.waves <= 0:
            return Player.pose(self, runs, bounce)
        return "flick-1" if self.z > 2 else "land"


class Playoff(Live):
    title = "One win from state"
    how = "You're six points behind, and there are two minutes left. Score on the right, block their throws on the left, and win."
    controls = [("left right", "run"), ("space", "hold to jump, let go to throw"), ("mouse", "point where to run, and hold")]
    arrows_by = "mouse"
    sides = ("Bonney Lake", "Emerald Ridge")
    word_size = 2
    soon, asked = None, 0                              # the next line at the top, and since when it has been the right one
    goals = ("Score 6 points", "Win the game", "Win by 21 points")

    def set_up(self):
        self.wear("away", "home")
        self.ours = ("right",)                         # only the people on the right came with us
        self.bench = [Mate(who, 392 + 40 * i, BENCH - 8, face="east", shadow=False) for i, who in enumerate(("girl", "boy", "kid"))]
        for who in self.bench:
            who.scale = 0.82                           # they're further away than everybody who plays
        Actor("team_bench", 432, BENCH, shadow=False)
        self.thor = Guard("thor", 110, face="east", speed=300)
        self.them = Guard("green", 270, FLOOR - 4, face="west", eyes=0.27, guards=True, speed=300, space=78, body=64, reach=90)
        self.friend = None                             # she comes in after the timeout
        Actor("clock", 474, 74, layer="floor", shadow=False)
        self.big = Words("30", 474, 62, size=2, color="#ffd35a", layer="floor")
        self.score, self.theirs = 44, 50
        self.plate = KeyPlate()                        # the next key, right over him
        self.help = min(1, 0.4 + 0.3 * self.lost_rounds)
        self.hits = []                                 # when he pushed the button in the last few seconds, all of it
        self.began = 0                                 # where he started to run with the ball
        self.with_him = False                          # Thor jumped together with their player
        self.state = "stop"                            # "ours", "hers", "theirs", "past", "loose" or "stop"
        self.turn = self.shot_clock = self.shut = self.has_had = self.returns = 0
        self.overtime = self.knew = False
        self.spot = -99                                # where Thor shot from the last time
        self.gone_at = 0                               # from when on somebody can have a loose ball
        self.place = 340                               # where she waits for the ball
        self.flies = None                              # a pass on its way: the ball, who it's for, where it started, how high it goes, how far it is
        self.told = None                               # what it says at the top right now
        self.guests = []

    # ---- the whole game

    def play(self):
        self.have_it()
        yield self.until(lambda: self.state != "ours")      # the clock waits for his first throw
        self.clock = 104
        yield self.until(lambda: self.clock < 56 and self.our_ball or self.blown)
        if not self.blown:
            yield from self.timeout()
        yield self.until(lambda: self.clock < 25 or self.over)
        self.cheer(1)
        yield self.until(lambda: self.clock <= 0 and not self.balls)
        if self.score == self.theirs:
            self.overtime = True
            self.news("It's a tie", "Next basket wins.", 2)
            yield 0.5
            self.next_one(True)
            yield self.until(lambda: self.score != self.theirs)
        self.state = "stop"
        yield from self.the_end()

    def demo(self):
        yield self.until(lambda: self.thor.ball)
        yield self.hold("right", 1.2)
        yield self.hold("space", 0.4)
        yield 1

    @property
    def our_ball(self):
        """Only the team that has the ball can call a timeout."""
        return self.state == "ours" and not self.thor.since and self.shot_clock < 0.6 or self.state == "stop" and self.balls and self.balls[-1].who is self.them

    def timeout(self):
        """Everybody goes back to where they start, and she comes in while he reads what's new."""
        self.tell()
        self.call()
        self.horn()
        self.state = "stop"
        self.turn += 1
        self.news("Timeout", "Press Space to pass it to her. Run away from him, and she'll pass it back.", 3.4)
        self.friend = her = self.bench.pop(0)
        her.speed, her.shadow, her.scale = 230, True, 1
        yield self.landed(self.thor, self.them)
        self.walk_back(self.turn, True)
        yield her.go_to(her.x - 20, FLOOR - 7)
        yield her.go_to(self.place, FLOOR - 7)
        her.face = "west"
        her.waves = 1.6
        yield 0.9
        self.next_one(True)
        yield 0.1

    def the_end(self):
        thor, them, team = self.thor, self.them, [self.friend] + self.bench if self.friend else self.bench
        self.tell()
        self.call()
        yield 0.6
        if self.score > self.theirs:
            self.earn(2)
            if self.lead >= 21:
                self.earn(3)
            self.sound("win")
            for i in range(6):
                self.after(i * 0.5, self.burst, "confetti", (90 + 460 * (i % 2) + 12 * i, 120), 30)
            self.cheer(1)
            self.banner("You're going to state!", None, 2)
            self.walks_off(them)
            self.storm()
            for after in 0, 1.3:                       # he may run on a little, and then they come after him
                self.after(after, self.round_him, team)
            self.after(1.9, self.unroll)
            yield from self.celebrate_with(self.guests + team, 6.4)
            self.finish("You won %d to %d" % (self.score, self.theirs), "You're going to the Tacoma Dome.")
        else:
            yield 0.8
            self.finish("They won %d to %d" % (self.theirs, self.score), "Stay close when they have the ball, and jump when the key gets bright.")

    def round_him(self, team):
        """Our team runs to wherever he is, and everybody else stands behind them."""
        x = self.thor.x
        for i, who in enumerate([one for one in self.guests if one not in team]):
            who.go_to(clamp(x, 200, 440) + (i - 3.5) * 46, who.y)
        side = 1 if x < 320 else -1                    # where there's more room
        for who, far in zip(team, (58, 112, -58 if 140 < x < 500 else 166)):
            who.speed, who.shadow, who.scale = 260, True, 1
            who.go_to(x + far * side, FLOOR - 5)

    def unroll(self):
        """The banner everybody here dreams of comes down from the roof."""
        self.sound("whoosh")
        self.cheer(1)
        for sign in (Actor("dome_banner", 320, 0, layer="air", shadow=False), Words("TACOMA DOME", 320, -22, size=2, color="#fff0b8", layer="air")):
            sign.glide(sign.x, sign.y + 156, 0.7)

    # ---- whose ball it is

    @property
    def done(self):
        """True after the horn, but not in overtime."""
        return self.blown and not self.overtime

    @property
    def lead(self):
        """How many points we're ahead. They wake up when it gets too many."""
        return self.score - self.theirs

    def next_one(self, ours):
        """The game stands still, and everybody walks to where it goes on. Thor can run around meanwhile when it's their ball."""
        self.state = "stop"
        self.turn += 1
        self.call()
        self.tell()
        self.walk_back(self.turn, ours)
        self.after(0.4, self.go_on, self.turn, ours)

    def walk_back(self, turn, ours):
        """They only start walking once they're down on the floor again."""
        if turn != self.turn:
            return
        if self.them.since or ours and self.thor.since:
            self.after(0.05, self.walk_back, turn, ours)
            return
        if ours:
            self.thor.go_to(105, FLOOR)
        self.them.go_to(105 + 2 * self.them.space if ours else 540, self.them.y)

    def go_on(self, turn, ours):
        """Once they're there it goes on, unless something else has happened."""
        thor, them = self.thor, self.them
        if turn != self.turn or not self.clock and not self.overtime:
            return
        if thor._trip or them._trip or them.since or ours and thor.since:
            self.after(0.05, self.go_on, turn, ours)
        elif ours:
            self.have_it()
        else:
            self.their_ball()

    def have_it(self):
        """Thor has the ball."""
        if self.done:
            return
        self.set_off(self.thor)
        self.state, self.shut, self.knew = "ours", 0, False
        self.ran = self.stuck = False
        self.them.guards, self.them.lifts, self.them.rise = True, False, 0.26
        self.began, self.fallen = self.thor.x, 0
        self.thor.floats = False
        if self.friend:
            self.place = random.choice([x for x in (320, 360, 400) if x != self.place])
            self.ask()

    def tell(self, tip=None, now=False):
        """The key hangs over his head here, so there's only a sign at his feet when they've won."""
        if self.party or not tip:
            Live.tell(self, tip, now)

    def what(self, now=None):
        """What to do right now, at the top."""
        if now != self.soon:
            self.soon, self.asked = now, self.time
        if now in ("ours", "stuck") and self.told in CHANGES and self.time - self.asked < 0.3:
            return                                     # a line that's gone again right away only confuses him
        if now != self.told:
            self.told = now
            self.call(*[WHAT[now]] if now else [])

    # ---- the key over his head

    @property
    def gap(self):
        return self.them.x - self.thor.x

    @property
    def open(self):
        """True while their player can't get to the ball when Thor throws it."""
        return self.turn == 1 or self.fallen > 0 or self.gap > self.them.reach + 22 or self.gap < -12

    @property
    def warm(self):
        """True once he has run far enough with the ball. Then he can stop all of a sudden, and their player slides past."""
        return self.thor.x > min(self.began + START, RIM - 30) and self.thor.x > 190

    @property
    def knows(self):
        """True where Thor shot from the last time. Their player doesn't fall for that again."""
        return not self.lost_rounds and abs(self.thor.x - self.spot) < KNOWS

    def next_key(self):
        """Which key he needs next, what it does, if it's time already, and the line at the top. None when he only has to wait."""
        thor, them, gap = self.thor, self.them, self.gap
        if self.state == "theirs":
            if thor.since:
                return None, "theirs"
            if gap > them.reach - 8 or gap < 12:
                return ("right", "Get closer") if gap > 0 else ("left", "Run back"), "theirs"
            return ("space", "Jump", them.lifts or self.real and them.real), "theirs"
        if self.state == "hers":
            return ("right", "Run") if not thor.since and -44 <= gap <= FREE and thor.x < 560 else None, "hers"
        if self.state == "loose":
            ball = self.loose
            if not ball.touched or ball.scored or ball.gone:
                return None, None
            return ("right" if ball.x > thor.x else "left", "Run") if abs(ball.x - thor.x) > 20 else None, "loose"
        if self.state != "ours" or not thor.ball:
            return None, None
        if thor.since:
            if thor.faking:
                return None, None
            high = thor.late > -0.1 and not (them.up and 0 < gap < them.reach)
            return ("space", "Let go", high) if thor.since > TAP else None, "up"
        if gap < -12 and thor.x < RIM - 35 and not self.stuck and self.turn > 1:
            return ("right", "Run"), "break"
        if self.open and (self.warm or self.stuck or self.began < 0):
            return ("space", "Hold"), "ours" if self.turn == 1 else "open"
        if self.friend and not self.open:
            return ("space", "Pass"), "pass"
        if self.stuck or thor.x > RIM - 30 and 0 < gap:
            return ("space", "Tap"), "stuck"
        if self.warm and not (self.knows or not self.lost_rounds and 0 < self.spot - thor.x < 110):
            return ("space", "Hold"), "ours"
        return ("right", "Run"), "ours"

    def show_key(self):
        """It hangs over him, and next to his arms when they're up."""
        thor = self.thor
        key, line = self.next_key()
        up = thor.since > TAP and bool(thor.ball)
        side = 78 if thor.x < 138 else -78             # at the left edge it would cover the ball
        self.plate.x, self.plate.y = clamp(thor.x + (side if up else -8), 60, 580), max(60, 178 - thor.z)
        self.plate.show(*key or ())
        if self.reads is None and (line or self.state == "stop"):
            self.what(line)

    def their_ball(self):
        if self.done:
            return
        self.set_off(self.them)
        first, self.met = not self.met, True
        self.with_him = self.was_early = self.real = False
        self.state, self.them.guards = "theirs", False
        self.them.rise = clamp(0.48 - 0.016 * self.lead, 0.34, 0.58) + 0.02 * self.help     # he shoots faster when we're ahead
        self.plan = random.randint(150, 320)           # where he wants to shoot from
        self.tricks = random.randint(0, 2 - min(2, self.lost_rounds)) if self.clock and self.clock < 62 else 0      # how many fakes he does first
        self.wait = self.push = 0
        self.slow = 0.2 + 0.6 * self.help + 0.3 * first      # how long he holds the ball up high before he jumps

    beaten = 0                                         # until then their player only stands there
    met = False                                        # they've had the ball before
    was_early = real = False                           # Thor jumped too soon, and their player throws it for real now

    def set_off(self, who):
        """The ball he has already, the one he just picked up, or a new one."""
        self.shot_clock = 0
        self.turn += 1
        ball = who.ball or self.loose
        self.one_ball()
        if not ball:
            ball = Ball(who.x, 24)
            self.after(0.01, self.sound, "catch")
        self.loose = None
        who.take(ball)

    loose = None

    def turnover(self, why):
        """Thor loses the ball."""
        self.ease(False)
        self.float(why, self.thor, "bad")
        self.sound("wrong")
        self.thor.ball.remove()
        self.thor.ball = None
        self.their_ball()

    # ---- every step

    def move(self, dt):
        thor, them, her = self.thor, self.them, self.friend
        self.fallen -= dt
        if self.flies:
            self.fly(dt)
        if self.state != "stop":
            was = thor.x
            self.run_about(dt, them if self.state == "ours" else None)
            if self.state in ("theirs", "past") and was <= them.x - them.body + 2:
                thor.x = min(thor.x, them.x - them.body + 2)      # he can stand in his way, but not run right through him
            did = self.hands(OURS)
            self.shot_clock += dt
            self.big.text = "%d" % max(0, 30 - self.shot_clock)
            getattr(self, "play_" + self.state)(did, dt)
            self.make_room(dt)
            if her:
                self.she_runs(dt)
        elif self.party:
            self.partying(dt)
        elif self.clock:
            self.clock += dt
            if not thor._trip:
                self.run_about(dt)
        thor.floats = thor.floats and bool(thor.ball)  # he only waits up there as long as he has it
        self.show_key()
        for who in [thor, them, her] + self.bench:
            if who:
                who.show(dt, bounce=True)
        if self.state != "stop":
            for who in self.bench:                     # they look after the ball
                who.face = "east" if (self.loose or thor).x > who.x else "west"

    def make_room(self, dt):
        """There's always a body's width between Thor and their player. Only when one of them runs past the other they're next to each other for a moment."""
        thor, them = self.thor, self.them
        gap = them.x - thor.x
        close = them.body - abs(gap)
        if close <= 0 or self.state in ("theirs", "past") or self.time < self.beaten or them.since or thor.since:
            return
        if self.state == "hers":                       # he runs past Thor when she's on the other side
            side = 1 if self.friend.x + them.space > thor.x else -1
        else:                                          # and round him when he stands still
            side = 1 if gap > 0 or self.state == "ours" and abs(self.vx) < 40 and thor.x < RIM else -1
        them.x = clamp(them.x + side * min(close, 330 * dt), 64, 604)

    def play_ours(self, did, dt):
        """He has the ball, and their best player guards him."""
        thor, them, her = self.thor, self.them, self.friend
        knows = self.knows
        if knows and not self.knew and not thor.since:
            self.knew = True
            self.quiet_now()
            them.say("Not again.", 1.6, big=True)
        if thor.x > RIM and them.x < thor.x:           # Thor's all alone under the hoop, and nobody fits in between
            them.x = min(them.x + 120 * dt, max(them.x, thor.x - them.body))
        elif self.fallen > 0:                          # he's still sliding the way Thor was running
            if 0 < self.gap < 132:
                them.x = min(them.x + 190 * dt, 590)
        else:
            them.watch(thor.x, OURS, dt)
        them.quick = 235 if self.gap > 0 else 185      # he has to catch up first
        them.eyes = 0.06 if knows else 0.5 if self.turn == 1 else clamp(0.28 - 0.02 * self.lead, 0.14, 0.36) + 0.1 * self.help
        self.fast = max(self.vx, self.fast - 900 * dt)
        if not self.open and self.warm and not knows and not self.stuck and self.fast > 120 and (did == "leap" and not her or abs(self.vx) < 70):
            self.fallen = 0.8 + 0.4 * self.help + 0.2 * self.lost_rounds      # he stopped all of a sudden
            self.began = thor.x
            self.fast = 0
        if did == "leap":
            self.quiet_now()
            if her and not self.open:
                thor.since = 0
                self.holds = False
                return self.pass_to_her()
            thor.floats = not self.wild and self.returns + self.turn < (2, 7, 99)[min(2, self.lost_rounds)]
            if self.turn > 1:
                self.jump_with(them, 0.15 + 0.08 * self.help, clamp(0.6 - 0.05 * self.lead + 0.1 * self.lost_rounds, 0.2, 0.95))
        if did == "fake" and her:                      # a short push never leaves him standing there
            return self.pass_to_her()
        if self.stuck and self.turn > 1:
            self.shut += dt
            if self.shut > 3 + self.help + self.lost_rounds and not thor.since:
                return self.turnover("He took it")
        self.easy = 0.6 if self.wild else 1.3 + 0.25 * self.lost_rounds
        if did == "shot":
            self.state, self.spot = "loose", thor.x if thor.x < OURS - 100 else -99
            self.tell()
            if not thor.since:
                return self.turnover("You landed with it")
            if them.blocks(thor) and them.x > thor.x - 10:
                self.ease(False)
                self.float("He blocked it", thor, "bad")
                self.loose = self.knocked(thor, them)
            else:
                self.loose = self.shot(OURS)
            self.gone_at = self.time + 0.4             # nobody catches it right out of his hands again
        elif self.turn == 1:
            self.shot_clock = 0
        elif self.shot_clock > 30:
            self.turnover("That's 30 seconds")

    def click(self, x, y, thing):
        Live.click(self, x, y, thing)
        self.hits = [t for t in self.hits if t > self.time - 4] + [self.time]

    @property
    def wild(self):
        """True while he only hits the button as fast as he can. Nobody helps him then."""
        return len(self.hits) > 7 and self.hits[-8] > self.time - 4

    fast = 0                                           # how fast he was running a moment ago

    def he_jumps(self, guard, falls):
        was = guard.since
        Live.he_jumps(self, guard, falls)
        if guard.since and not was and self.thor.faking:      # he fell for it, so he needs a moment
            self.fallen = 1.3 + 0.4 * self.help + 0.2 * self.lost_rounds

    def quiet_now(self):
        """Nobody's words lie over somebody else's, or over the ball when he shoots."""
        for who in (self.them, self.friend):
            if who:
                who.hush()

    # ---- the two of them against him

    def she_runs(self, dt):
        """She's always a few steps away from Thor, so their player can't guard both of them. She goes after a loose ball too."""
        her, thor, them = self.friend, self.thor, self.them
        if her.ball or self.flies:
            return
        if self.state == "loose":
            ball = self.loose
            near = abs(her.x - ball.x) + 30 < min(abs(thor.x - ball.x), abs(them.x - ball.x))
            to = ball.x if near else clamp(ball.x + (110 if her.x > ball.x else -110), 80, 540)
        elif self.state in ("theirs", "past"):
            to = clamp(them.x + 150, 250, 480)         # she's the first one on the other side when we get the ball
        else:                                          # in front of him, or behind him once he's past the middle
            to = max(self.place, thor.x + 150) if thor.x < 270 else thor.x - 170
        far = to - her.x
        her.goes = her.goes if abs(far) > 5 else False   # once she stands there she doesn't shuffle after every step of his
        if her.goes or abs(far) > 34:
            her.goes = True
            her.x += clamp(far, -225 * dt, 225 * dt)
            her.face = "east" if far > 0 else "west"
        else:
            her.face = "east" if (thor if self.state == "ours" else self.loose or them).x > her.x else "west"

    def ask(self):
        """She wants the ball."""
        self.friend.say(random.choice(("Over here!", "I'm open!", "Here!")), 1.5, big=True)
        self.friend.waves = 1.5

    def pass_to_her(self):
        """A tap throws it over to her, and their player runs after it."""
        thor = self.thor
        self.state, self.has_had = "hers", 0
        self.quiet_now()
        self.throw(thor, self.friend, 34)

    def throw(self, who, to, high):
        ball, who.ball = who.ball, None
        side = 1 if to.x > who.x else -1
        self.sound("whoosh")
        ball.x, ball.z, ball.alpha = who.x + 20 * side, who.z + 48, 1
        self.flies = ball, to, ball.x, ball.z, high, 0.26 + abs(to.x - who.x) / 900
        self.flown = 0

    def fly(self, dt):
        """A pass always gets there, no matter how far they run meanwhile."""
        ball, to, x, z, high, seconds = self.flies
        self.flown += dt / seconds
        k = min(1, self.flown)
        ball.x = x + (to.x - x) * k
        ball.z = z + (to.z + 26 - z) * k + high * 4 * k * (1 - k)
        ball.angle += 9 * (1 if to.x > x else -1)
        if k < 1:
            return
        self.flies = None
        self.sound("catch")
        to.take(ball)
        if to is self.thor and self.state == "hers":
            self.state, self.ran, self.stuck, self.shut = "ours", False, False, 0
            self.returns += 1
            self.began, self.fast = -999, 0            # he's open right away
            self.fallen = 1 + 0.4 * self.help + 0.25 * self.lost_rounds

    def play_hers(self, did, dt):
        """She has the ball, and their player runs after it. Once Thor has got away from him, he gets it back."""
        thor, them, her = self.thor, self.them, self.friend
        them.eyes = 0.2
        them.watch(her.x, OURS, dt)
        if not her.ball:
            return
        self.has_had += dt
        gap, side = them.x - thor.x, 1 if thor.x > her.x else -1
        if self.has_had > 0.25 and (gap > FREE or gap < -44) and not thor.since or self.has_had > 4 - 0.7 * self.lost_rounds:
            her.face = "east" if side > 0 else "west"
            her.say("Shoot!" if gap > 0 else "Go!", 1.2, big=True)
            self.throw(her, thor, 34 if gap > 0 else 60)
        elif self.has_had > 0.3:                       # she runs away from Thor with it, and their player has to go with her
            was = her.x
            her.x = clamp(her.x - side * 170 * dt, 76, 520)
            her.face = "east" if her.x > was else "west" if her.x < was else her.face

    # ---- their ball

    def play_theirs(self, did, dt):
        """Their best player has it, and Thor is in his way. Whoever jumps at nothing gets run past."""
        thor, them = self.thor, self.them
        near = 0 < them.x - thor.x < them.reach
        if did == "leap" and near:
            if them.real or them.lifts and not self.wild:
                self.with_him = True
            else:
                self.float("That was a fake" if them.since else "Too early", thor, "bad")
                # the first times he only waits until Thor's down again, and later he runs right past him
                if (self.clock > 62 or self.lost_rounds) and not self.was_early and len(self.pushes) < 5:
                    self.was_early, self.wait = True, 1.3
                else:
                    self.state = "past"
                return
        if them.since:
            if them.faking or them.late < 0.08:
                if not them.faking and them.since > 0.1:
                    # when they're behind he leans back while he shoots, and then Thor has to be right in front of him
                    them.x = min(them.x + clamp(9 * self.lead - 9, 0, 54) * dt, 560)
                return
            self.state = "loose"
            if thor.z > 15 and (self.with_him or thor.since < them.since) and abs(thor.x - them.x) < them.reach:
                self.float("Blocked!", thor, "good")
                self.cheer(0.5)
                self.loose = self.knocked(them, thor)
                self.loose.across = 75                 # it comes down close by
                self.beaten = self.time + 1.9 + 0.5 * self.help      # he looks after it, and Thor can run and get it
                return
            far = abs(them.x - THEIRS)
            odds = clamp((0.4 if abs(thor.x - them.x) < 120 else 0.65) + 0.035 * self.lead - 0.1 * self.lost_rounds, 0.1, 0.85)      # the further ahead we are, the better he hits
            self.loose = self.let_go(them, THEIRS, worth=3 if far > OURS - THREE else 2, dunk=far < 45, late=0 if random.random() < odds else random.choice((-0.3, 0.3)))
            return
        if them.lifts:                                 # the ball's over his head, so this one's real
            self.slow -= dt
            if self.slow <= 0 or self.with_him:
                them.lifts = False
                them.leap()
        elif self.wait > 0:
            self.wait -= dt
        elif them.x > self.plan:
            them.face = "west"
            if 0 < them.x - thor.x < them.body and not thor.since:
                self.push += dt                        # Thor's in his way, so he pushes him back, but not for long
                thor.x = max(64, thor.x - 105 * dt)
                them.x = min(max(them.x - 165 * dt, thor.x + them.body - 1), them.x + 330 * dt)
                if self.push > 1.6:
                    self.plan = them.x
            else:
                them.x -= 165 * dt
        elif near and self.tricks:
            self.tricks -= 1
            self.wait = 0.45
            them.leap()
            self.after(0.1, them.fake)
        else:
            them.lifts = self.real = True

    def play_past(self, did, dt):
        """He runs right past Thor and dunks it."""
        them = self.them
        if them.x > THEIRS + 24:
            if them.x < THEIRS + 90 and not them.since:
                them.leap()
            them.face = "west"
            them.x -= 230 * dt
        elif them.late > 0 or not them.since:
            self.state = "loose"
            self.loose = self.let_go(them, THEIRS, worth=2, dunk=True)
            self.shake(5, 0.2)

    def play_loose(self, did, dt):
        """Whoever gets to it first has it, as soon as it has touched something."""
        ball, thor, them, her = self.loose, self.thor, self.them, self.friend
        if ball.gone:
            # it flew out of the court, so the other team gets it
            self.loose = None
            return self.next_one(ball.who is self.them)
        far = ball.x - them.x
        boxed = (thor.x - them.x) * far > 0 and abs(thor.x - them.x) < them.body + 4      # Thor stands between him and the ball
        slow = self.time < self.beaten
        if not them.since and not boxed and not slow:
            fast = (165 - 50 * self.help) * dt
            them.x += clamp(far, -fast, fast)
        for who in (thor, her, None if slow else them):
            if who and ball.touched and self.time > self.gone_at and abs(who.x - ball.x) < (26 if who is thor else 32) and who.z < ball.z + 20 < who.z + 100:
                if self.done:
                    self.state, self.loose = "stop", None      # overtime starts with another ball
                    return
                self.balls.remove(ball)
                self.sound("catch")
                if who is not her:
                    return self.have_it() if who is thor else self.their_ball()
                self.set_off(her)
                self.state, self.has_had, them.guards, them.rise = "hers", 0, True, 0.26
                return

    # ---- what a ball did

    def basket(self, ball):
        mine = ball.who is not self.them
        self.ease(mine)
        if mine:
            self.score += ball.worth
        else:
            self.theirs += ball.worth
        self.cheer(0.4, theirs=not mine)
        self.sound("right" if mine else "wrong")
        self.float("+%d" % ball.worth, (ball.hoop, 130), "good" if mine else "bad")
        self.burst("stars" if mine else "smoke", (ball.hoop, 140))
        if self.score >= 50:
            self.earn(1)
        if mine:
            self.they_jump_up()
        self.state, self.loose = "stop", None
        if not self.overtime and self.clock:
            self.next_one(not mine)

    def they_jump_up(self):
        """Nobody stays on the bench when we score."""
        for i, who in enumerate(self.bench + ([self.friend] if self.friend else [])):
            who.waves = 1.3
            for n in range(3):
                self.after(0.08 * i + 0.38 * n, who.jump, 20, 0.34)

    def partying(self, dt):
        Live.partying(self, dt)
        for who in self.bench + [self.friend]:
            if who and not who._trip:
                who.waves = 1

    def time_up(self):
        """The horn. Whoever still has the ball in his hands is too late."""
        if not self.blown and self.state in ("ours", "hers", "theirs", "past"):
            self.state = "stop"
        super().time_up()
