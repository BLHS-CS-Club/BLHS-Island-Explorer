"""The assembly. The stand is much too quiet, and a cannon full of T-shirts wakes it up one letter at a time."""
import random

from minigame import Actor, Box, people, pick, shuffled

from stand import QUIET, ROWS, STUDENTS, Stand, place

TEACHER, PRINCIPAL = "judge-man", "principal"
people([TEACHER, PRINCIPAL])
# how a letter looks with three shirts across and five down, the top row first
LETTERS = {
    "B": "110 101 110 101 110", "L": "100 100 100 100 111", "H": "101 101 111 101 101", "S": "011 100 010 001 110",
    "T": "111 010 010 010 010", "O": "111 101 101 101 111", "R": "110 101 110 101 101", "I": "111 010 010 010 111",
    "U": "101 101 101 101 111", "D": "110 101 101 101 110", "E": "111 100 110 100 111", "A": "010 101 111 101 101",
}
# what the shirts spell, one word after the other
WORDS = ("BLHS", "THOR", "HILL", "LOUD", "TEAL", "BLHS", "THOR", "HILL")
SEAT = 0, 4, 8, 12              # where each block of the stand begins


class Assembly(Stand):
    title = "The assembly"
    how = "You have a T-shirt cannon, and whoever catches a shirt wakes up. Get the whole gym up as often as you can before the bell rings."
    goals = "Wake up 12 sections", "Wake up 15 sections", "Wake up 19 sections"
    each = 12, 15, 19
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

    def start(self):
        self.fill([(row, first + i) for first in SEAT for row in range(ROWS) for i in range(3)])
        # Principal Clarke sits in front, and he needs a shirt too
        self.sits[0, 6].picture = PRINCIPAL
        self.bring()
        self.quiet_down()
        # the first section has a line around it and an arrow over it, until one of them is up
        self.ring = Box(self.blocks[1][1].x, 242, 132, 178, None, line="#fff6d6", layer="air")
        self.goal(0, self.each[0])

    def play(self):
        self.run(self.claps())
        self.point(self.blocks[1][13])
        yield self.until(lambda: self.begun)
        # he has ten seconds to find out how it works, and after that the clock starts in any case
        yield self.until(lambda: self.done, 10)
        self.burst_at = 1.5
        self.clock = self.long
        self.run(self.bell())
        yield self.until(lambda: self.done)
        self.ring.remove()
        self.point()
        self.tell("That's the first letter!", "When everybody is up, the shirts spell BLHS.")
        while True:
            yield self.until(lambda: self.done == 4)
            yield from self.show()
            self.word += 1
            self.quiet_down()

    def time_up(self):
        self.put_down()
        self.sound("school_bell")
        self.finish("The bell rang!", "You woke up %d sections." % self.sections, "The shirts spelled %s." % " and ".join(self.spelled) if self.spelled else "Nobody could read the shirts yet.")

    # ---- the people

    def quiet_down(self):
        """Everybody sits, and from the second word on some of them look at their phone."""
        self.done = 0
        self.blocks = [[self.sits[row, first + i] for row in range(ROWS) for i in range(3)] for first in SEAT]
        self.up = [False] * 4
        for who in self.crowd:
            who.fixed = who.phone = who.teacher = False
            self.sit(who)
            if who.picture == TEACHER:
                who.picture = random.choice(STUDENTS)
            who.holds = None
        for n, block in enumerate(shuffled(self.blocks) if self.word else ()):
            if n < self.word - 1 and not self.last:
                # not at the edge, because there it's too easy to shoot around him
                who = block[random.choice((4, 7, 10))]
                who.teacher, who.picture, who.holds, who.tint = True, TEACHER, "notebook", None
            for who in pick([who for who in block if not who.teacher and who.picture != PRINCIPAL], min(3, 1 + self.word // 2)):
                who.phone = True
                who.say(None, None, "phone")
        self.meet([who for who in self.crowd if who.teacher])
        self.look_around()
        if self.word == 1:
            self.tell("They sat down again!", "Phones keep people down, so get those first.", 4)
        elif self.word == 2 and not self.last:
            self.tell("Don't wake up the teacher!", "He's grading tests, and he makes everybody around him sit down.", 4)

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
        now = "Get the ones with phones up first!" if self.phones else "Get everybody up again!" if self.word else "Get everybody up!"
        return now, "%d of %d are up" % (self.awake, self.most)

    def sit(self, who):
        who.loud, who.tint = False, QUIET
        who.y = place(who.row, 0)[1] + 5

    def stand(self, who):
        if not who.loud:
            who.loud, who.tint = True, None
            who.y = place(who.row, 0)[1]
            who.hop(14)
        if who.phone:
            who.phone = False
            who.hush()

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
        # nobody feels alone when more than half of the block is up
        alone = [len([who for who in block if who.loud]) < 8 for block in self.blocks]
        for who in self.crowd:
            loud = len([o for o in who.next if o.loud])
            if who.fixed:
                who.hop(8)
            elif who.loud:
                who.hop(14)
                if loud < 3 and alone[who.seat // 4]:
                    down.append(who)
            elif who.phone:
                near = [o for o in who.next if o.loud and not o.fixed]
                if near:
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
        self.float("Everybody's up!", (block[7].x, 120), "good")
        if self.sections in self.each:
            self.earn(self.each.index(self.sections) + 1)
        self.sound("right")
        self.burst("confetti", (block[7].x, 130), 14)
        for i, who in enumerate(block):
            who.fixed = True
            teal = rows[ROWS - 1 - who.row][i % 3] == "1"
            who.shows = Actor("shirt" if teal else "white_shirt", who.x, who.y + 1, z=42, shadow=False)
            who.shows.pop(1.4)

    def show(self):
        """The whole word is up. They stomp three times, and the clock waits for them."""
        self.showing = True
        self.spelled = list(self.spelled) + [WORDS[self.word]]
        self.tell("The whole gym is up!", "Their shirts spell %s." % WORDS[self.word], 3)
        yield 0.35
        self.cheer([])                                 # nobody jumps, you only hear them
        for i in range(3):
            self.shake(3, 0.2)
            for who in self.crowd:
                who.hop(18, 0.3)
                who.shows.hop(18, 0.3)
            for n in range(4):
                self.burst("confetti", (68 + 168 * n, 90), 8)
            yield 0.45
        yield 0.4
        for who in self.crowd:
            who.shows.toss(who.x + random.randint(-30, 30), 300, 0.5, 30)
        if not self.word:
            # and one of them never comes down again
            Actor("shirt", 236, 112, z=42, shadow=False, angle=16).toss(362, 38, 0.7, 50)
        yield 0.5
        for who in self.crowd:
            who.shows.remove()
        self.showing = False

    def update(self, dt):
        super().update(dt)
        if self.showing and self.clock:
            self.clock += dt
        if not self.showing:
            self.line(*self.what_now())

    # ---- what happens on the way

    def bell(self):
        yield self.until(lambda: self.clock < 46 and not self.showing)
        yield self.banner("Announcements", "Please sit down. There's a white Subaru in the bus lane.", 2)
        for who in self.crowd:
            if not who.fixed:
                self.sit(who)
        self.look_around()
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
        teacher.teacher, teacher.holds = False, None
        self.stand(teacher)
        self.meet()
