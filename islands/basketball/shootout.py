"""Year 1. Five racks of balls, the players from the bench, shots on the run, and one last ball from the other end of the roof."""
from court import BALL, HOOPS, THREE, Ball, Court
from minigame import Actor, Box, KeyPlate, chance, clamp
from team import FLOOR, OVER, Player

RACKS = 466, 400, 334, 268, 202                        # where Thor stands for each rack
SHELVES = [(-10, 12), (10, 12), (-18, 41), (0, 41), (18, 41)]       # where the five balls are on a rack. the last one's yellow
# who comes off the bench: how high they jump, how many seconds it takes them to get up there, and what they say
BENCH = [("girl", 42, 0.36, "I jump kind of fast."), ("boy", 54, 0.8, "Mine takes a while."), ("kid", 48, 0.56, "I'm just normal.")]


class Gold(Ball):
    """A yellow one, and it counts more. Whoever holds it has it drawn over the orange one that's painted in his hands."""
    def __init__(self, x, z=0, **settings):
        Ball.__init__(self, x, z, tint="#ffffff", **settings)
        self.picture = "gold-ball"


class Shootout(Court):
    title = "The three point contest"
    how = "Hold Space to jump. Let go when the ball gets to the yellow line. The yellow balls count double."
    controls = [("hold space", "jump"), ("click", "does the same")]
    goals = (45, 120, 225)
    word_size = 2
    sign = "left"                                      # Thor starts on the right, and the start sign would hang over him
    last_game = "BLHS 50", "SUMNER 47"

    def set_up(self):
        self.racks = [Actor("ball_rack", x - 42, FLOOR - 24, shadow=False) for x in RACKS]
        for rack in self.racks:
            rack.balls = [Actor("gold-ball" if x == 18 else "basketball", rack.x + x, FLOOR - 23, z=z, shadow=False) for x, z in SHELVES]
        self.thor = Player("thor", RACKS[0], face="east", speed=330)
        self.line = []                                 # the players from the bench
        # the line where he lets go. it's in front of everybody, and the dark one behind it makes it stand out from the sky
        self.edge = Box(0, FLOOR + 30, 50, 9, "#14100c", alpha=0)
        self.top = Box(0, FLOOR + 31, 46, 5, "#ffd21f", alpha=0)
        self.key = KeyPlate()                          # Hold under him, and Let go over the line
        self.learned = 0                               # how many good ones in a row. after three he knows it, and the key goes away
        self.stood = 0                                 # how long somebody has had the ball and nothing happens
        self.runs = 0                                  # 1 or -1 while he runs up and down
        self.talks = 0
        self.help = min(1, 0.3 + 0.3 * self.lost_rounds)
        self.now = None                                # the line on top, one thing at a time

    def play(self):
        self.call("Hold Space, or hold the mouse button")
        yield from self.five_racks()
        yield from self.fifth_quarter()
        yield from self.on_the_run()
        yield from self.last_ball()

    def demo(self):
        yield self.until(lambda: self.shooter.ball)
        yield 0.4
        yield self.hold("space", self.shooter.rise + 0.15)
        yield 0.5

    def tell(self, tip=None, now=False):
        """The key plate says it here, so the small sign of the other years stays away."""
        Court.tell(self)

    def ease(self, went_well):
        """After a lost round the game never stops helping all the way."""
        self.learned = self.learned + 1 if went_well else 0
        Court.ease(self, went_well)
        self.help = max(self.help, min(0.7, 0.35 * self.lost_rounds))
        self.thor.hang = 0.26 + 0.2 * self.help

    def float(self, text, at, tone="plain"):
        """What was off hangs beside the yellow line, because he needs the line again right away."""
        who = self.shooter
        if text[0] != "+" and at in (who, (who.x, 130)):
            at = who.x - 84, 131
        Court.float(self, text, at, tone)

    def says_now(self, text):
        """The one line on top. It comes in every part, and it stays until something else is right."""
        if text != self.now:
            self.now = text
            self.call(text)

    def legs(self):
        """The farther away the hoop is, the higher he has to jump, and that takes longer."""
        far = (HOOPS[1] - self.thor.x - 100) / 264
        self.thor.high, self.thor.rise = 43 + 11 * far, 0.4 + 0.34 * far

    def shot(self, who, ball, worth=1, **more):
        """Waits until he holds the button, and shoots when he lets go."""
        self.shooter = who
        who.take(ball)
        if self.clock is None:
            ball = yield from self.shoot_first(who, worth=worth)
            self.says_now("Let go when the ball is at the line")
            self.clock = 90
            return ball
        self.pressed = False
        while True:
            yield self.until(lambda: self.pushed() or self.blown)
            if self.blown:
                return
            who.leap()
            who.hush()                                 # what he says would hide the line now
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
                self.says_now("Let go when the ball is at the line" if rack.balls else "A yellow ball. It counts double.")
                yield from self.shot(self.thor, (Ball if rack.balls else Gold)(ball.x, ball.z), worth=1 if rack.balls else 2)
                if self.clock < 57:
                    return
                yield 0.3

    def fifth_quarter(self):
        yield self.landed(self.thor)
        self.learned = 0
        self.says_now("Now you throw for the bench")
        self.thor.go_to(120, FLOOR - 24)
        for rack in self.racks:
            for one in [rack] + rack.balls:
                one.glide(one.x - 640, one.y, 1.4)
        self.news("The fifth quarter", "You throw for the bench now, and each of them jumps a little differently.", 2.6)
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
        thor = self.shooter = self.thor
        self.learned = 0
        self.says_now("Throw when Thor has the ball")
        for who, x in zip(self.line, (112, 158, 496)):     # next to where he runs, so nobody is behind him
            who.go_to(x, FLOOR - 40)
        thor.go_to(230, FLOOR)
        self.news("Now Thor runs", "He runs by himself. From the left half a basket counts three.", 2.4)
        yield self.until(lambda: not thor._trip and not self.reads)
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
        self.learned = 0
        self.says_now("The last ball counts 20 points")
        for who, x in zip(self.line, (190, 240, 290)):
            who.go_to(x, FLOOR - 40)
        yield thor.go_to(106, FLOOR)
        thor.face = "east"
        self.legs()
        self.clock = max(self.clock, 7)
        self.news("One last ball", "It counts 20 points if it goes in.", 2)
        yield from self.shot(thor, Gold(thor.x, 24), worth=20, easy=1.6)
        yield self.until(lambda: not self.balls)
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
            if thor.x > 440 or thor.x < 215:
                self.runs = -1 if thor.x > 320 else 1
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
        self.show_the_line(dt)
        if self.clock:                                 # what he has made so far is on the score board, under the line on top
            self.board[0].text, self.board[1].text = "MADE %d OF %d" % (self.made, self.shots), ""
            self.board[0].y = 72
        self.pace = 0.4 if any(b.worth > 19 and b.x > 440 and not b.touched for b in self.balls) else 1
        for ball in self.balls:
            if self.streak > 2 and not ball.touched and chance(0.4):
                self.burst("sparks", (ball.x, ball.y - ball.z - 8), 2)

    def show_the_line(self, dt):
        """The line where he lets go, and the key that says what to do now. Whoever has it right three times only sees the line."""
        who, key = self.shooter, self.key
        ready = who.ball and not who._trip and not self.blown
        up = who.since and not who.faking
        self.stood = self.stood + dt if ready and not up else 0
        # a bit before the middle of the top it gets bright, and the ball still goes in until he comes down
        there = up and -who.hang / 2 - 0.035 < who.late < who.hang / 2
        self.edge.x = self.top.x = who.x + 4
        self.edge.z = self.top.z = who.high + OVER + 2 * BALL + 32
        self.edge.alpha = self.top.alpha = 1 if ready and (not up or who.late < who.hang / 2) else 0
        self.top.color = "#ffffff" if there else "#ffd21f"
        if not self.top.alpha or (self.learned > 2 and self.stood < 3):
            return key.show()
        key.x = clamp(who.x + 4, 60, 580)
        key.y = self.top.y - self.top.z - 12 if up else 292
        key.show("space", "Let go" if up else "Hold", now=there or not up)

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
        if self.reads:                                 # they'd talk right over the big words
            return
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
        if self.streak in (3, 6):
            self.float("3 in a row, x2" if self.streak == 3 else "6 in a row, x3", (520, 84), "good")
        if self.streak in (1, 3, 6) or self.streak % 10 == 0:
            self.cheer(0.3)

    def miss(self, ball):
        self.bench(False)
        self.streak = 0
