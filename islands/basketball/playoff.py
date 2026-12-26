"""Year 4. The game before state, at Emerald Ridge. Two minutes are left, both hoops count, and Thor guards somebody too.

After the timeout somebody from the bench runs with him. He passes to her, their player runs after the ball, and once Thor has
got away from him she throws it back.
"""
import random

from court import HOOPS, THREE, Ball
from live import Guard, Live
from minigame import Actor, Words, clamp
from team import FLOOR, Player

THEIRS, OURS = HOOPS                                   # the hoop they shoot at, and the one we do
KNOWS = 46                                             # this close to where Thor shot the last time, their player is ready for it
BENCH = 208                                            # where our bench stands, behind the court
RIM = 505                                              # from here on he's under the hoop
FREE = 128                                             # when their player is this far away from Thor, she throws it back
WHAT = {"ours": ("Your hoop's on the right.", "Run at him, stop short, and let it go."),
        "theirs": ("They've got the ball now.", "Stay right on him, and jump when he does."),
        "pass": ("Tap Space to pass it to her.", "He'll run after the ball, and then you're open."),
        "hers": ("She's got it.", "Get away from him, and she'll throw it back.")}
# and what stays there once he knows how it's done
JOBS = {"ours": "Score on the right", "theirs": "Don't let them score", "pass": "Pass it to her", "hers": "Get away from him"}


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
    how = "You're behind, and there are two minutes left. Score on the right, block the ball on the left, and win the game."
    controls = [("left right", "run"), ("space", "jump, fake and block"), ("mouse", "point where to run, and hold")]
    sides = ("Bonney Lake", "Emerald Ridge")
    goals = ("Score 14 points", "Tie the game", "Win the game")

    def set_up(self):
        self.wear("away", "home")
        self.ours = ("right",)                         # only the people on the right came with us
        self.bench = [Mate(who, 392 + 40 * i, BENCH - 8, face="east", shadow=False) for i, who in enumerate(("girl", "boy", "kid"))]
        Actor("team_bench", 432, BENCH, shadow=False)
        self.thor = Guard("thor", 110, face="east", speed=300)
        self.them = Guard("green", 270, FLOOR - 4, face="west", eyes=0.27, guards=True, speed=300, space=78, body=64, reach=90)
        self.friend = None                             # she comes in after the timeout
        Actor("clock", 320, 74, layer="floor", shadow=False)
        self.big = Words("30", 320, 62, size=2, color="#ffd35a", layer="floor")
        self.score, self.theirs = 44, 50
        self.state = "stop"                            # "ours", "hers", "theirs", "past", "loose" or "stop"
        self.turn = self.shot_clock = self.shut = self.has_had = self.returns = 0
        self.overtime = self.knew = False
        self.spot = -99                                # where Thor shot from the last time
        self.gone_at = 0                               # from when on somebody can have a loose ball
        self.place = 340                               # where she waits for the ball
        self.flies = None                              # a pass on its way: the ball, who it's for, where it started, how high it goes, how far it is
        self.told = []                                 # what it said at the top so far
        self.guests = []

    # ---- the whole game

    def play(self):
        self.have_it()
        self.write("%s %s" % WHAT["ours"])
        self.tell("Run [right]", True)
        yield self.until(lambda: self.way() or self.pressed)
        self.write()
        self.tell("Stop, and hold [space]")
        self.clock = 104
        yield self.until(lambda: self.clock < 56 and self.our_ball)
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
        return self.state == "ours" and not self.thor.since or self.state == "stop" and self.balls and self.balls[-1].who is self.them

    def timeout(self):
        """Everybody goes back to where they start, and she comes in while he reads what's new."""
        self.tell()
        self.call()
        self.horn()
        self.state = "stop"
        self.turn += 1
        self.news("Timeout", "Tap Space to pass it to her. Get away from him, and she'll throw it back.", 3.4)
        self.friend = her = self.bench.pop(0)
        her.speed, her.shadow = 230, True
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
            self.finish("They won %d to %d" % (self.theirs, self.score), "Stay close when they have the ball.")

    def round_him(self, team):
        """Our team runs to wherever he is, and everybody else stands behind them."""
        x = self.thor.x
        for i, who in enumerate([one for one in self.guests if one not in team]):
            who.go_to(clamp(x, 200, 440) + (i - 3.5) * 46, who.y)
        side = 1 if x < 320 else -1                    # where there's more room
        for who, far in zip(team, (58, 112, -58 if 140 < x < 500 else 166)):
            who.speed, who.shadow = 260, True
            who.go_to(x + far * side, FLOOR - 5)

    def unroll(self):
        """The banner everybody here dreams of comes down from the roof."""
        self.sound("whoosh")
        self.cheer(1)
        self.after(0.3, self.big.remove)               # it hangs right in front of the clock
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
        self.them.guards, self.them.rise = True, 0.26
        if self.friend:
            self.what("pass")
            self.tell("Tap [space] to pass")
            self.place = random.choice([x for x in (320, 360, 400) if x != self.place])
            self.ask()
        else:
            self.what("ours")
            self.tell("Stop, and hold [space]")

    def what(self, now):
        """What to do right now, at the top. Twice it says how, and after that only what."""
        self.told.append(now)
        self.call(*WHAT[now] if self.told.count(now) < 3 else [JOBS[now]])

    def their_ball(self):
        if self.done:
            return
        self.set_off(self.them)
        self.what("theirs")
        if self.told.count("theirs") == 1:
            self.news("Their ball", WHAT["theirs"][1], 2.2)
        self.state, self.them.guards = "theirs", False
        self.them.rise = clamp(0.5 - 0.016 * self.lead, 0.34, 0.6) + 0.12 * self.help      # he shoots faster when we're ahead
        self.plan = random.randint(150, 320)           # where he wants to shoot from
        self.tricks = random.randint(0, 2) if self.clock and self.clock < 80 else 0      # how many fakes he does first
        self.wait = self.push = 0
        self.tell("Stay close, and jump when he does")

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
        if close <= 0 or self.state in ("theirs", "past") or them.since or thor.since:
            return
        if self.state == "hers":                       # he runs past Thor when she's on the other side
            side = 1 if self.friend.x + them.space > thor.x else -1
        else:                                          # and round him when he stands still
            side = 1 if gap > 0 or self.state == "ours" and abs(self.vx) < 40 and thor.x < RIM else -1
        them.x = clamp(them.x + side * min(close, 330 * dt), 64, 604)

    def play_ours(self, did, dt):
        """He has the ball, and their best player guards him."""
        thor, them, her = self.thor, self.them, self.friend
        knows = abs(thor.x - self.spot) < KNOWS
        if knows and not self.knew and not thor.since:
            self.knew = True
            self.quiet_now()
            them.say("Not again.", 1.6)
        if thor.x > RIM and them.x < thor.x:           # Thor's all alone under the hoop, and nobody fits in between
            them.x = min(them.x + 120 * dt, max(them.x, thor.x - them.body))
        else:
            them.watch(thor.x, OURS, dt)
        them.eyes = 0.06 if knows else 0.5 if self.turn == 1 else clamp(0.28 - 0.02 * self.lead, 0.14, 0.36) + 0.1 * self.help
        if did == "leap":
            self.quiet_now()
            self.jump_with(them, 0.15 + 0.08 * self.help, clamp(0.6 - 0.05 * self.lead, 0.2, 0.9))
        if did == "fake" and her:
            return self.pass_to_her()
        if self.stuck:
            self.shut += dt
            if self.shut > 3 and not thor.since:
                return self.turnover("He took it")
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
        elif self.shot_clock > 30:
            self.turnover("That's 30 seconds")
        elif 20 < self.shot_clock < 20 + dt * 1.5:
            self.call("You've got ten seconds", None, 2)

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
        self.friend.say(random.choice(("Over here!", "I'm open!", "Here!")), 1.5)
        self.friend.waves = 1.5

    def pass_to_her(self):
        """A tap throws it over to her, and their player runs after it."""
        thor = self.thor
        self.state, self.has_had = "hers", 0
        self.tell()
        self.quiet_now()
        self.what("hers")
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
        ball.z = z + (to.z + 40 - z) * k + high * 4 * k * (1 - k)
        ball.angle += 9 * (1 if to.x > x else -1)
        if k < 1:
            return
        self.flies = None
        self.sound("catch")
        to.take(ball)
        if to is self.thor and self.state == "hers":
            self.state, self.ran, self.stuck, self.shut = "ours", False, False, 0
            self.returns += 1
            self.call()
            self.tell("Hold [space]", self.returns < 3)

    def play_hers(self, did, dt):
        """She has the ball, and their player runs after it. Once Thor has got away from him, he gets it back."""
        thor, them, her = self.thor, self.them, self.friend
        them.eyes = 0.2
        them.watch(her.x, OURS, dt)
        if not her.ball:
            return
        self.has_had += dt
        gap, side = them.x - thor.x, 1 if thor.x > her.x else -1
        if self.has_had > 0.25 and (gap > FREE or gap < -44) and not thor.since or self.has_had > 4:
            her.face = "east" if side > 0 else "west"
            her.say("Shoot!" if gap > 0 else "Go!", 1.2)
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
        if did == "leap" and near and not them.real:
            self.float("That was a fake" if them.since else "Too early", thor, "bad")
            self.state = "past"
            return
        if them.since:
            if them.faking or them.late < 0.08:
                if not them.faking and them.since > 0.1:
                    # when they're behind he leans back while he shoots, and then Thor has to be right in front of him
                    them.x = min(them.x + clamp(9 * self.lead - 9, 0, 54) * dt, 560)
                return
            self.state = "loose"
            if thor.z > 15 and thor.since < them.since and abs(thor.x - them.x) < them.reach:
                self.float("Blocked!", thor, "good")
                self.cheer(0.5)
                self.loose = self.knocked(them, thor)
                return
            far = abs(them.x - THEIRS)
            odds = clamp((0.4 if abs(thor.x - them.x) < 120 else 0.65) + 0.035 * self.lead, 0.12, 0.85)      # the further ahead we are, the better he hits
            self.loose = self.let_go(them, THEIRS, worth=3 if far > OURS - THREE else 2, dunk=far < 45, late=0 if random.random() < odds else random.choice((-0.3, 0.3)))
            return
        if self.wait > 0:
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
            them.leap()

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
        if self.tip:
            self.tell()
        if ball.gone:
            # it flew out of the court, so the other team gets it
            self.loose = None
            return self.next_one(ball.who is self.them)
        far = ball.x - them.x
        boxed = (thor.x - them.x) * far > 0 and abs(thor.x - them.x) < them.body + 4      # Thor stands between him and the ball
        if not them.since and not boxed:
            them.x += clamp(far, -165 * dt, 165 * dt)
        for who in (thor, her, them):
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
        if self.score >= 58:
            self.earn(1)
        if self.score >= self.theirs:
            self.earn(2)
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
