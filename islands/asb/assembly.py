"""The assembly. The stand is much too quiet, and a cannon full of T-shirts wakes it up one letter at a time."""
import math
import random

from minigame import Actor, Box, KeyPlate, people, pick, pictures, shuffled

from stand import FLOOR, QUIET, ROWS, STUDENTS, WARM, Stand, place

TEACHER, PRINCIPAL = "judge-man", "principal"
people([TEACHER, PRINCIPAL])
pictures("paper.png", 640, 150, "paper paper_turned", whole=True)
# how a letter looks with three shirts across and five down, the top row first
LETTERS = {
    "B": "110 101 110 101 110", "L": "100 100 100 100 111", "H": "101 101 111 101 101", "S": "011 100 010 001 110",
    "T": "111 010 010 010 010", "O": "111 101 101 101 111", "R": "110 101 110 101 101", "I": "111 010 010 010 111",
    "U": "101 101 101 101 111", "D": "110 101 101 101 110", "E": "111 100 110 100 111", "A": "010 101 111 101 101",
}
# what the shirts spell, one word after the other
WORDS = ("BLHS", "THOR", "HILL", "LOUD", "TEAL", "BLHS", "THOR", "HILL")
SEAT = 0, 4, 8, 12              # where each block of the stand begins
GLOW = "#a8c6ee"                # the light of a phone on somebody's face


class Assembly(Stand):
    title = "The assembly"
    how = "You have a T-shirt cannon, and whoever catches a shirt wakes up. Get the whole gym up as often as you can before the bell rings."
    goals = "Wake up 13 sections", "Wake up 17 sections", "Wake up 22 sections"
    first_star = "Wake up 11 sections", "Wake up 9 sections"
    each = 13, 17, 22
    long = 79                   # how many seconds there are after the first section
    burst_at = 99               # he can't do anything wrong with that one
    sections = 0                # how many he woke up so far
    awake = 0                   # how many people are up right now
    done = 0                    # how many letters of this word are up
    word = 0
    showing = False             # the whole word is up, and the clock waits
    spelled = ()
    last = False                # the last twenty seconds
    alone = False               # he has seen that they don't stay up alone
    fewest = 6                  # with that many up in a section, nobody in it feels alone
    claps_so_far = 0
    most_up, since = 0, 0       # how many were up at most, and when that was
    idle = 0                    # since when he hasn't pressed anything
    with_mouse = False
    too_short = False           # he let go long before nine people lit up, in a section that needs all nine

    def start(self):
        if self.lost_rounds:
            # after a lost round the first star costs less, and they don't sit down that fast
            self.each = (11 if self.lost_rounds == 1 else 9,) + self.each[1:]
            self.fewest = 4
        self.fill([(row, first + i) for first in SEAT for row in range(ROWS) for i in range(3)])
        for who in self.crowd:
            who.screen = who.red = who.red_2 = None             # his phone, and the red line around a teacher
        # Principal Clarke sits in front, and he needs a shirt too
        self.sits[0, 6].picture = PRINCIPAL
        self.bring()
        self.tip = KeyPlate(None, "", self.thor, 76, 59)
        self.quiet_down()
        # the first section has a line around it and an arrow over it, until one of them is up
        self.ring = Box(self.blocks[1][1].x, 254, 132, 192, None, line="#fff6d6", layer="air")
        self.goal(0, self.each[0])

    def play(self):
        self.run(self.claps())
        self.point(self.blocks[1][13])
        yield self.until(lambda: self.begun)
        # he has ten seconds to find out how it works, and after that the clock starts in any case
        yield self.until(lambda: self.done, 10)
        self.burst_at = 2.6
        self.clock = self.long
        self.run(self.bell())
        yield self.until(lambda: self.done)
        self.ring.remove()
        self.point()
        self.tell("That's the first letter!", "Aim at the next section. Together the shirts spell BLHS.")
        while True:
            yield self.until(lambda: self.done == 4)
            yield from self.show()
            self.word += 1
            self.quiet_down()

    def time_up(self):
        if not self.put_away:
            self.put_down()
            self.sound("school_bell")
            self.run(self.rang())

    def rang(self):
        """The shirts that are still in the air land first, so the card counts the same sections as the line on top."""
        yield 0.4
        self.finish("The bell rang!", "You woke up %d sections." % self.sections, "The shirts spelled %s." % " and ".join(self.spelled) if self.spelled else "Nobody could read the shirts yet.")

    # ---- the people

    def quiet_down(self):
        """Everybody sits, and from the second word on some of them look at their phone."""
        self.most_up, self.since = 0, self.time
        self.done = 0
        self.blocks = [[self.sits[row, first + i] for row in range(ROWS) for i in range(3)] for first in SEAT]
        self.up = [False] * 4
        for who in self.crowd:
            self.put_phone_away(who)
            who.fixed = who.teacher = False
            self.sit(who)
            if who.picture == TEACHER:
                who.picture = random.choice(STUDENTS)
            who.holds = None
        # one more teacher with every word, and after a lost round it stays at one
        teachers = 0 if self.last else min(self.word - 1, 1 if self.lost_rounds else 3)
        for n, block in enumerate(shuffled(self.blocks) if self.word else ()):
            if n < teachers:
                # not at the edge, because there it's too easy to shoot around him
                who = block[random.choice((4, 7, 10))]
                who.teacher, who.picture, who.holds, who.tint = True, TEACHER, "notebook", None
                # two lines right next to each other, so it's thick enough to see
                who.red = Box(who.x, who.y - 36, 44, 38, None, line="#ff6a55", layer="air")
                who.red_2 = Box(who.x, who.y - 37, 42, 36, None, line="#ff6a55", layer="air")
                if self.word == 2:
                    # he comes alone the first time, so there's only one new thing in his section
                    who.say("I'm grading tests.", 4)
                    continue
            # not in the first row, because Thor stands in front of the first one
            for who in pick([who for who in block if not who.teacher and who.row], 2 if self.word > 3 and not self.lost_rounds else 1):
                who.phone, who.tint = True, GLOW
                who.screen = Actor("phone", who.x + 13, who.y + 1, z=40, shadow=False, scale=0.9, angle=-8)
        self.meet([who for who in self.crowd if who.teacher])
        self.look_around()
        if self.word == 1:
            self.tell("The next word is THOR!", "They all sit down for it. Get the ones with phones up first.", 4.5)
        elif self.word == 2 and not self.last:
            self.tell("Don't wake up the teacher!", "He has a red frame. With a shirt he makes his section sit down.", 5)

    def look_around(self):
        self.awake = len([who for who in self.crowd if who.loud])
        self.most = len([who for who in self.crowd if not who.teacher])
        self.phones = len([who for who in self.crowd if who.phone])

    def what_now(self):
        """What there is to do right now, and how many are up."""
        if not self.sections:
            if not self.begun:
                return "Wake up this section!", "Hold Space, and let go when nine people light up."
            return "Wake up this section!", "%d of 15 are up" % len([who for who in self.blocks[1] if who.loud])
        up = "%d of %d are up" % (self.awake, self.most)
        if self.phones:
            return "Get the ones with phones up first!", "%d %s left, and %s" % (self.phones, "phone" if self.phones == 1 else "phones", up)
        return "Get everybody up again!" if self.word else "Get everybody up!", up

    def put_phone_away(self, who):
        who.phone = False
        for thing in who.screen, who.red, who.red_2:
            if thing:
                thing.remove()
        who.screen = who.red = who.red_2 = None

    def sit(self, who):
        who.loud, who.tint = False, QUIET
        who.y = place(who.row, 0)[1] + 5

    def stand(self, who):
        if not who.loud:
            who.loud, who.tint = True, WARM
            who.y = place(who.row, 0)[1]
            who.hop(14)
        if who.phone:
            self.put_phone_away(who)

    def fire(self):
        many = len([who for who in self.blocks[self.seat // 4] if not who.loud and not who.teacher])
        if self.push is not None and many > 9:
            self.too_short = self.push < self.nine
        super().fire()

    def hit(self, who):
        if who.fixed or self.showing:
            return
        if who.teacher:
            self.grading(who)
        else:
            self.stand(who)
            who.pop()
            self.count()

    def grading(self, teacher):
        """A teacher sits there and grades tests. When a shirt lands on him, everybody around him is quiet again."""
        teacher.say("I'm grading!", 1.6, big=True)
        self.bad(teacher)
        for who in self.blocks[teacher.seat // 4]:
            if who.loud:
                self.sit(who)
        self.look_around()

    def clap(self):
        """The loud ones jump, and three of them get somebody next to them up. Alone they sit down again, and a phone pulls somebody down."""
        up, down = [], []
        self.claps_so_far += 1
        alone = [len([who for who in block if who.loud]) < self.fewest for block in self.blocks]
        for who in self.crowd:
            loud = len([o for o in who.next if o.loud])
            if who.fixed:
                who.hop(8)
            elif who.loud:
                who.hop(14)
                if loud < 3 and alone[who.seat // 4]:
                    down.append(who)
            elif who.phone:
                # on every second clap he shows it to somebody, and they sit down
                near = [o for o in who.next if o.loud and not o.fixed]
                if near and self.claps_so_far % 2:
                    who.screen.pop(1.6)
                    down.append(random.choice(near))
            elif loud >= 3 and not who.teacher:
                up.append(who)
        if not self.sections:
            # in the section with the line around it nobody sits down again
            down = [who for who in down if who not in self.blocks[1]]
        elif down and not self.alone and not self.phones:
            self.alone = True
            self.tell("They sit down when they're alone.", "Get the people around them up too.")
        for who in down:
            self.sit(who)
        for who in up:
            self.stand(who)
        self.count()

    def count(self):
        """When a whole block is up, it holds up its shirts, and they are a letter."""
        for n, block in enumerate(self.blocks):
            if not self.up[n] and all([who.loud or who.teacher for who in block]):
                self.up[n] = True
                self.done += 1
                self.letter(n, block)
        self.look_around()

    def letter(self, n, block):
        rows = LETTERS[WORDS[self.word][n]].split()
        self.sections += 1
        self.goal(self.sections, ([n for n in self.each if n > self.sections] or [self.sections])[0])
        # over their heads, so nothing is in front of the letter
        self.float("+1", (block[7].x, 60), "good")
        if self.sections in self.each:
            self.earn(self.each.index(self.sections) + 1)
        self.sound("right")
        self.burst("confetti", (block[7].x, 140), 14)
        for i, who in enumerate(block):
            who.fixed = True
            teal = rows[ROWS - 1 - who.row][i % 3] == "1"
            who.shows = Actor("shirt" if teal else "white_shirt", who.x, who.y + 1, z=42, shadow=False, tint=WARM)
            who.shows.pop(1.4)

    def show(self):
        """The whole word is up. They stomp three times, and the clock waits for them."""
        self.showing = True
        self.spelled = list(self.spelled) + [WORDS[self.word]]
        self.tell("The whole gym is up!", "Their shirts spell %s." % WORDS[self.word], 3)
        yield 0.35
        self.cheer([])                                 # nobody jumps, you only hear them
        self.bright = 0.92
        for i in range(3):
            self.shake(3, 0.2)
            self.run(self.rain_paper(i))
            for who in self.crowd:
                who.hop(18, 0.3)
                who.shows.hop(18, 0.3)
            yield 0.45
        yield 0.4
        for who in self.crowd:
            who.shows.toss(who.x + random.randint(-30, 30), FLOOR + 6, 0.5, 30)
        if not self.word:
            # and one of them never comes down again
            Actor("shirt", *place(4, 5), z=42, shadow=False, angle=16).toss(374, 58, 0.7, 50)
        yield 0.5
        for who in self.crowd:
            who.shows.remove()
        self.showing, self.bright = False, Stand.bright

    def rain_paper(self, n):
        """Teal, white and gold paper comes down from the beams, behind the people so all the letters stay clear."""
        paper, fast = Actor("paper", 320, 1, z=10 + 15 * n, shadow=False, flip=n % 2 == 1), 190 + 30 * n
        while paper.z > -330:
            yield 0
            paper.z -= fast * self.dt
            paper.x = 320 + 8 * math.sin(self.time * 3 + n)
            paper.picture = "paper" if int(self.time * 7 + n) % 2 else "paper_turned"
        paper.remove()

    def update(self, dt):
        super().update(dt)
        self.help()
        if self.showing and self.clock:
            self.clock += dt
        if not self.showing:
            self.line(*self.what_now())

    def help(self):
        """The key he needs hangs next to him, and when he gets nowhere there's an arrow over who needs a shirt."""
        if self.arrows != (0, 0) or self.push is not None:
            self.idle = self.time
        if self.held("space") or self.arrows != (0, 0):
            self.with_mouse = False
        elif self.mouse_down:
            self.with_mouse = True
        if self.put_away or self.showing:
            self.tip.show()
            return
        if self.awake > self.most_up:
            self.most_up, self.since = self.awake, self.time
        lost = self.time - self.idle > 3
        who = self.who_next()
        if self.sections:
            self.point(who if lost or self.time - self.since > (4 if self.lost_rounds else 5.5) else None)
        space = "click" if self.with_mouse else "space"
        n = self.seat // 4
        if self.sections > 2 and not lost and not self.too_short:
            self.tip.show()
        elif self.push is not None:
            self.tip.show(space, "Let go" if self.push >= self.nine else "Hold")
        elif not self.sections and n != 1 and not self.with_mouse:
            # he walked away from the section with the line around it
            self.tip.show("left" if n else "right", "Aim")
        elif who and self.up[n] and not self.with_mouse:
            self.tip.show("right" if who.seat > self.seat else "left", "Aim")
        else:
            self.tip.show(space, "Hold" if self.nine else "Press")

    def who_next(self):
        """Who needs a shirt the most: somebody with a phone, or whoever sits in the middle of the ones who are down."""
        best = None
        for n, block in enumerate(self.blocks):
            down = [who for who in block if not who.loud and not who.teacher]
            if self.up[n] or not down:
                continue
            it = (bool([who for who in down if who.phone]), -len(down), -abs(block[7].seat - self.seat))
            if best is None or it > best[0]:
                best = it, down
        if best:
            return max(best[1], key=lambda who: (who.phone, len([o for o in who.next if not o.loud])))

    # ---- what happens on the way

    def bell(self):
        yield self.until(lambda: self.clock < 46 and not self.showing)
        yield self.banner("Announcements", "Please sit down. There's a white Subaru in the bus lane.", 2)
        # half of them listen, and the ones next to them get them up again
        for who in self.crowd:
            if who.loud and not who.fixed and random.random() < (0.3 if self.lost_rounds else 0.5):
                self.sit(who)
        self.look_around()
        self.most_up, self.since = 0, self.time
        yield self.until(lambda: self.clock < 20)
        self.tell("Twenty seconds left!", "You get nine shirts every time now.", 3)
        self.five = self.nine = 0
        self.last = True
        for who in self.crowd:
            if who.teacher and not who.fixed:
                who.say("Done!", 1.6, big=True)
                self.join_in(who)

    def join_in(self, teacher):
        """He's done with the tests, so he gets up like everybody else."""
        self.put_phone_away(teacher)
        teacher.teacher, teacher.holds = False, None
        self.stand(teacher)
        self.meet()
