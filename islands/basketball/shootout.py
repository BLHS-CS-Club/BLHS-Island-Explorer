"""Year 1. Five racks of balls, the players from the bench, shots on the run, and one last ball from the other end of the roof."""
from court import BALL, HOOPS, THREE, Ball, Court
from minigame import Actor, Box, chance
from team import FLOOR, OVER, Player

RACKS = 466, 400, 334, 268, 202                        # where Thor stands for each rack
SHELVES = [(-10, 12), (10, 12), (-18, 41), (0, 41), (18, 41)]       # where the five balls are on a rack. the last one's yellow
# who comes off the bench: how high they jump, how many seconds it takes them to get up there, and what they say
BENCH = [("girl", 28, 0.36, "I jump kind of fast."), ("boy", 64, 0.8, "Mine takes a while."), ("kid", 44, 0.56, "I'm just normal.")]


class Shootout(Court):
    title = "The three point contest"
    how = "Hold Space to jump, and let go of the ball at the top. Make as many as you can. The yellow ones count double."
    controls = [("hold space", "jump"), ("click", "does the same")]
    goals = (45, 120, 225)
    last_game = "BLHS 50", "SUMNER 47"

    def set_up(self):
        self.racks = [Actor("ball_rack", x - 42, FLOOR - 24, shadow=False) for x in RACKS]
        for rack in self.racks:
            rack.balls = [Actor("basketball", rack.x + x, FLOOR - 23, z=z, shadow=False, tint="#ffe04a" if x == 18 else None) for x, z in SHELVES]
        self.thor = Player("thor", RACKS[0], face="east", speed=330)
        self.line = []                                 # the players from the bench
        self.top = Box(0, FLOOR + 30, 30, 2, "#fff0b8", alpha=0)
        self.runs = 0                                  # 1 or -1 while he runs up and down
        self.talks = 0
        self.told = None                               # what the line on top says he has made so far

    def play(self):
        self.call("Hold Space, or hold the mouse button.", "Let go when the ball gets to the line.")
        yield from self.five_racks()
        yield from self.fifth_quarter()
        yield from self.on_the_run()
        yield from self.last_ball()

    def demo(self):
        yield self.until(lambda: self.shooter.ball)
        yield 0.4
        yield self.hold("space", self.shooter.rise + 0.15)
        yield 0.5

    def legs(self):
        """The farther away the hoop is, the higher he has to jump, and that takes longer."""
        far = (HOOPS[1] - self.thor.x - 100) / 264
        self.thor.high, self.thor.rise = 30 + 36 * far, 0.4 + 0.34 * far

    def shot(self, who, ball, worth=1, **more):
        """Waits until he holds the button, and shoots when he lets go."""
        self.shooter = who
        who.take(ball)
        if self.clock is None:
            ball = yield from self.shoot_first(who, worth=worth)
            self.call()
            self.clock = 90
            return ball
        self.tell("Hold [space]")
        self.pressed = False
        while True:
            yield self.until(lambda: self.pushed() or self.blown)
            if self.blown:
                return
            who.leap()
            yield self.until(lambda: not self.down or not who.since)
            if not who.since or who.since > who.rise * 0.55:
                break
            who.fake()                                 # that was only a tap, so he keeps the ball
            self.float("Hold it longer", who, "bad")
            yield self.until(lambda: not who.since)
            self.pressed = False
        if not who.since:
            self.float("Let go up there", who, "bad")
            self.sound("wrong")
            self.streak = 0
            self.ease(False)
            who.ball.remove()
            who.ball = None
            return
        if worth == "far":
            worth = 3 if who.x < THREE else 2
        flying = self.let_go(who, worth=worth, **more)
        self.ease(not flying.out)
        if flying.late == 0:
            flying.worth += 1
            self.float("Perfect!", (who.x, 130))
        elif flying.out:
            self.float("Too early" if flying.late < 0 else "Too late", (who.x, 130), "bad")
            yield 0.7                                  # he looks after it for a moment

    # ---- the four parts of it

    def five_racks(self):
        for x, rack in zip(RACKS, self.racks):
            if x != RACKS[0]:
                yield self.landed(self.thor)
                yield self.thor.go_to(x, FLOOR)
                self.thor.face = "east"
            self.legs()
            while rack.balls:
                ball = rack.balls.pop(0)
                ball.remove()
                yield from self.shot(self.thor, Ball(ball.x, ball.z, tint=ball.tint), worth=1 if rack.balls else 2)
                if self.clock < 57:
                    return
                yield 0.3

    def fifth_quarter(self):
        self.tell()
        yield self.landed(self.thor)
        self.thor.go_to(120, FLOOR - 24)
        for rack in self.racks:
            for one in [rack] + rack.balls:
                one.glide(one.x - 640, one.y, 1.4)
        self.news("The fifth quarter", "Only the bench plays now, and they all jump a little different.", 2.6)
        yield 0.8
        self.line = [Player(name, -40 - 56 * i, high=high, rise=rise, says=says, speed=280) for i, (name, high, rise, says) in enumerate(BENCH)]
        turn = 0
        while self.clock > 32:
            who = self.line[turn % 3]
            for i in (1, 2):
                self.line[(turn + i) % 3].go_to(300 - 54 * i, FLOOR)
            yield who.go_to(300, FLOOR)
            who.face = "east"
            if turn < 3:
                self.take_down()                       # the sign over the last one hangs where this one talks
                who.say(who.says, 1.8)
            yield from self.shot(who, Ball(who.x, 24))
            turn += 1
            yield self.landed(who)

    def on_the_run(self):
        """Now he runs up and down by himself, and the others throw him the balls."""
        self.tell()
        thor = self.shooter = self.thor
        for i, who in enumerate(self.line):
            who.go_to(210 + 130 * i, FLOOR - 40)
        thor.go_to(150, FLOOR)
        self.news("Now you run", "The running goes by itself, so you just jump. It's three points from behind the middle line.", 2.8)
        yield 0.5
        yield self.until(lambda: not thor._trip)
        self.runs, turn = 1, 0
        while self.clock > 11:
            friend = self.line[turn % 3]
            ball = Ball(friend.x, 40)
            friend.hop(8)
            self.sound("whoosh")
            ball.toss(thor.x + self.runs * 40, FLOOR + 1, 0.35, 30, 30)
            yield 0.35
            self.sound("catch")
            yield from self.shot(thor, ball, worth="far")
            turn += 1
            yield self.until(lambda: not thor.since)
        self.runs = 0

    def last_ball(self):
        thor = self.shooter = self.thor
        yield thor.go_to(106, FLOOR)
        thor.face = "east"
        self.legs()
        self.clock = max(self.clock, 7)
        self.news("One last ball", "It's worth twenty if it goes in.", 2)
        yield from self.shot(thor, Ball(thor.x, 24, tint="#ffd35a"), worth=20, easy=1.6)
        yield self.until(lambda: not self.balls)
        self.tell()
        self.time_up()
        self.clock = None
        self.call()
        yield 0.8
        self.finish("That's all five racks", "You made %d of %d." % (self.made, self.shots))

    # ---- what happens in every step

    def move(self, dt):
        thor = self.thor
        if self.runs and not thor.since:
            thor.x += self.runs * 165 * dt
            if thor.x > 470 or thor.x < 130:
                self.runs = -1 if thor.x > 300 else 1
            thor.face = "east" if self.runs > 0 else "west"
            self.legs()
        elif thor.since:
            thor.face = "east"
        for who in self.line:                          # they look after the ball, or at Thor
            if self.shooter is thor and not who._trip:
                flies = [ball for ball in self.balls if not ball.touched]
                who.face = "east" if (flies[-1] if flies else thor).x > who.x else "west"
        for who in [thor] + self.line:
            who.show(dt)
        who = self.shooter
        ready = who.ball and not who._trip
        self.top.x, self.top.z = who.x + 4, who.high + OVER + 2 * BALL + 32
        self.top.alpha = 0.9 if ready and (not who.since or who.late < who.hang / 2) else 0
        told = "You made %d of %d" % (self.made, self.shots)
        if self.clock and told != self.told:
            self.told = told
            self.call("Make as many as you can", told)
        self.pace = 0.4 if any(b.worth > 19 and b.x > 440 and not b.touched for b in self.balls) else 1
        for ball in self.balls:
            if self.streak > 2 and not ball.touched and chance(0.4):
                self.burst("sparks", (ball.x, ball.y - ball.z - 8), 2)

    def bench(self, went_in):
        """The three who stand behind him jump when it goes in, and when it doesn't they hope for the next one."""
        if self.shooter is not self.thor or not self.line:
            return
        for i, who in enumerate(self.line):
            if went_in:
                self.after(0.08 * i, who.hop, 18 + 6 * (i % 2))
                self.after(0.08 * i + 0.4, who.hop, 12)
            else:
                self.after(0.05 * i, who.wiggle)
        self.talks = (self.talks + 1) % 3              # another one says something every time
        words = ("Yes!", "Okay!", "Again!", "No way!") if went_in else ("So close.", "Ohhh.", "Higher!")
        self.line[self.talks].say(words[self.made % 4 if went_in else self.shots % 3], 1)

    def basket(self, ball):
        self.bench(True)
        if ball.worth > 19:
            self.score += 20
            self.float("+20", self.nets[1], "good")
            self.burst("confetti", (HOOPS[1], 140), 50)
            self.shake()
            self.sound("win")
            return self.cheer(1)
        self.good((HOOPS[1], 140), ball.worth)
        if self.streak in (1, 3, 6) or self.streak % 10 == 0:
            self.cheer(0.3)

    def miss(self, ball):
        self.bench(False)
        self.streak = 0
