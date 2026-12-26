"""Football. You draw a line for your receiver, he runs along it, you throw when he's open, and after a touchdown you kick."""
import math
import random

from fans import Cheerleader, Fans
from minigame import Actor, Box, Game, Words, chance, clamp
from players import EVERY, Guard, Line, Player

GOAL = 546                                             # where the end zone starts. Ten yards are 50 pixels
TOP, LOW, MIDDLE = 172, 292, 232                       # the sidelines and the middle of the field
OPEN, CLOSE = 24, 6                                    # how many pixels the guard is short when the ball gets there
LOOKS = 100                                            # how far a receiver runs before he looks for the ball
POSTS, SWING = 609, 37                                 # the middle of the goal posts, and how far to both sides of it a kick swings
SPOT = 488, 238                                        # where the ball stands for a kick

# what to do better the next time, for whatever went wrong most
BETTER = {
    "blind": "Wait till he says he's open.",
    "straight": "Put a sharp turn in his line.",
    "same": "They remember what worked, so go somewhere else.",
    "slip": "Draw round turns when it's raining.",
    "sack": "Throw it before somebody gets to you.",
    "jump": "Jump right before it comes down.",
    "dive": "Jump over the one who dives at you.",
}


class Football(Game):
    """The Black and White game. At halftime the Mini Panthers cheer, and then it rains and sharp turns are slippery."""
    title = "The Black and White game"
    how = "You're the quarterback. Draw where your receiver runs, and throw him the ball when nobody's close. Score touchdowns."
    controls = [("mouse", "draw a line, click to throw"), ("arrows", "draw a line"), ("space", "throw")]
    goals = (6, 13, 20)
    clock = 62
    sides = ("Black", "White")
    colors = ("#5b616d", "#f0ece0")
    scene = "stage"
    windows = [(-24, -42, 688, 156)]                   # what's over the fence, so the people in the stand are behind it
    moves = ["birds", ("sway", 456, 10, 60, 60), ("sway", 12, 4, 50, 60)]
    sounds_like = "stadium"
    crowd = "crowd"                                    # what the people in the stand wear
    board = ("BUILD", "THE HILL")                      # what it says on the scoreboard
    chalk = ("#ffffff",)                               # the color of each receiver's line
    olson = True                                       # Mr. Olson is in the announcer's booth
    chat = ("We won state this year!", "In grades.")   # what two cheerleaders say after the first touchdown

    begin = 170                                        # where a drive starts
    homes = (276,)                                     # how far down the field the receivers stand
    late = 1                                           # how many seconds a guard needs to see that somebody turned
    fast = 118                                         # how fast the guards are
    help = 0.27                                        # how much later than that he sees it for every play in a row that didn't work
    rush = None                                        # how many seconds after somebody is open the one who wants to get Thor comes
    dancing = False                                    # True while he can jump for joy
    kicking = None                                     # how long the line has been swinging past the goal posts, and how long it takes there and back
    decided = False                                    # True when the next touchdown wins it, so nobody needs a kick after that
    flagged = False                                    # True once the other team did something wrong in the last play
    waiting = False                                    # True while everybody stands still until he presses Space
    reminded = 0                                       # how often he was told that they remember a line
    trick = None                                       # what he should know before a play where he's the receiver
    tries = None                                       # how many plays they get to score, or None for as many as they want

    def start(self):
        self.last = None                               # what he pressed or where he clicked
        self.still = None                              # where the mouse was when he used the arrow keys
        self.live = False                              # True from the snap to the whistle
        self.stopped = True                            # the clock
        self.ended = False
        self.wet = False
        self.later = [(34, self.halftime)]             # what happens later, and at which second on the clock
        self.holder = None                             # who has the ball
        self.spot_x = self.begin                       # where the ball is on the field
        self.plays = self.touchdowns = self.misses = 0
        self.hot = 0                                   # how many throws in a row somebody caught
        self.wrong = {}                                # what went wrong, and how often
        self.blind = 0                                 # throws in a row to somebody who wasn't open
        self.since = 0                                 # plays since the last touchdown, without the ones like that
        self.looked = self.wild = 0                    # how often he saw what was going on, and how often he threw without looking
        self.slack = 0                                 # how much the guards let up in this play
        self.kicks = self.short = 0                    # how many kicks there were, and how many in a row were no good or, below 0, good
        self.tee = False                               # True while the ball stands on its tip
        self.rested = 0                                # when Thor can jump again
        self.tip = None                                # what he should know for the next play
        self.fans = Fans(self.crowd, self.board)
        Player.many = [0, 0]
        self.thor = self.passer = Player(None, self.begin - 58, MIDDLE, speed=126)
        self.thor.low = False
        self.blocker = Player("black_shirt", self.begin - 8, MIDDLE)
        self.rusher = Guard("white_shirt", self.begin + 24, MIDDLE, speed=105)
        self.receivers = [Player("black_shirt", self.begin, y, speed=126) for y in self.homes]
        self.wall = [Player(shirt, self.begin + far, y) for y in (MIDDLE - 28, MIDDLE + 28) for shirt, far in (("black_shirt", -8), ("white_shirt", 24))]
        self.team = [self.thor, self.blocker, self.rusher] + self.receivers + self.wall
        self.others = []                               # more people from the other team who can get the ball
        for who in self.receivers:
            who.guard = Guard("white_shirt", self.begin + 44, who.home)
            self.team.append(who.guard)
        self.ball = Actor("football", self.begin - 6, MIDDLE + 1, z=4)
        self.flew = None                               # where the ball was a moment ago
        self.cross = Actor("chalk_cross", 0, 0, layer="floor", shadow=False, alpha=0)
        self.run(self.loud())

    # ---- what he does

    def press(self, key):
        if key in ("space", "enter"):
            self.last = key

    def click(self, x, y, thing):
        self.last = (x, y)

    def asked(self):
        """What he pressed since the last time, or None."""
        last, self.last = self.last, None
        return last

    # ---- the whole game

    def play(self):
        while self.clock > 0:
            yield from self.drive()
        yield from self.the_end()

    def loud(self):
        """Everybody in the stand in the last ten seconds."""
        yield self.until(lambda: self.clock < 10)
        while not self.ended:
            self.fans.roar(0.3)
            yield 0.6

    def talk(self):
        """Two of the cheerleaders say something, but only once."""
        (first, second), self.chat = self.chat, None
        self.fans.squad[0].say(first, 3.2)
        yield 1.6
        self.fans.squad[3].say(second, 2.6)

    def tell(self, title, how, seconds):
        """What he should know before the next play. It's in the box at the top, so it never lies over the people."""
        self.call(title, how, seconds)
        yield seconds
        self.call()

    def announce(self, text, seconds=2.4):
        """Mr. Olson says it out of the window of his booth, but only at the Black and White game."""
        if self.olson:
            self.fans.says(text, seconds)

    def call(self, text=None, *rest):
        """The box at the top. It lies over the window of the booth, so Mr. Olson stops talking."""
        if text:
            self.fans.booth.hush()
        super().call(text, *rest)

    def went_wrong(self, what):
        self.wrong[what] = self.wrong.get(what, 0) + 1

    @property
    def all_three(self):
        """True once he has every star."""
        return self.score >= self.goals[2]

    @property
    def better(self):
        """One sentence about what to do better, or nothing for somebody who did it all."""
        return [BETTER[max(self.wrong, key=self.wrong.get)]] if self.wrong and not self.all_three else []

    ends = "That's the game"                           # what it says at the end
    won = True                                         # both teams are us in the first year, so we always win

    def whistle(self):
        """It's over, and if we won everybody goes crazy."""
        self.stopped = self.ended = True
        self.call()
        if self.won:
            self.burst("confetti", (320, 120), 60)
            self.cheer([])
            self.fans.roar(3)

    def the_end(self):
        yield 0.4
        self.whistle()
        self.banner(self.ends, None, 1.8)
        yield from self.party()
        self.finish(self.ends, "You scored %s touchdown%s." % (self.touchdowns or "no", "" if self.touchdowns == 1 else "s"), *self.better)

    def drive(self):
        """One play after the other, until they score, lose the ball or run out of time."""
        left = self.tries
        while self.clock > 0 or self.one_more_play():
            if not self.clock > 0:
                yield from self.flag()
            if self.later and self.clock < self.later[0][0]:
                self.stopped = True
                yield from self.later.pop(0)[1]()
            end = yield from self.next_play()
            if end in ("touchdown", "lost"):
                return end
            if left and end == "missed":
                left -= 1
                if not left:
                    return
                self.float("%d more tr%s" % (left, "y" if left == 1 else "ies"), (self.spot_x, 170))
            yield 0.3 if self.trick or self.later and self.clock < self.later[0][0] else 0.6

    def one_more_play(self):
        """True once, when the time is up and he's only one touchdown short. Whoever throws without looking doesn't get it."""
        if self.level == 1 or self.flagged or self.needs != 1 or self.looked <= self.wild:
            return False
        self.flagged = True
        return True

    def flag(self):
        """The other team did something wrong in the last play, so there's one more of them."""
        self.stopped = True
        cloth = Box(self.spot_x + 130, 160, 9, 7, "#ffd23c")
        cloth.toss(self.spot_x + 70, MIDDLE + 24, 0.5, 40)
        yield from self.tell("Flag on the play", "They held on to your receiver, so you get one more try.", 2.2)
        cloth.remove()

    def next_play(self):
        """One play, and what it says about how he's doing."""
        end = yield from self.one_play()
        self.live = False
        self.plays += 1
        self.hot = 0 if end in ("missed", "lost") else self.hot + 1
        if not self.blind and end != "lost":
            self.misses = self.misses + 1 if end == "missed" else 0
            self.since += 1
        return end

    def halftime(self):
        """The Mini Panthers cheer, and Thor can jump with them, until it starts to rain."""
        self.fans.shows("HALF", "TIME", 7)
        self.announce("Halftime, folks.", 1.2)
        small = [Cheerleader("mini_%d" % n, -30 - n * 40, 276 - n % 2 * 34, hops=True) for n in range(4)]
        for n, one in enumerate(small):
            one.glide(400 - n * 66, one.y, 1.9)
        self.clean(self.receivers[0])
        if self.receivers[0].old:
            self.receivers[0].old.fade(0)
        far = 680 - min(one.x for one in self.team)
        for one in self.team:
            one.lying = 0
            one.glide(one.x + far, one.y, 1.9)
        self.thor.glide(486, 262, 1.2)
        self.last = None
        yield 1.2
        self.call("Halftime", "Press Space to jump with the Mini Panthers.", 2.7)
        self.dancing = True
        for beat in range(10):
            if beat == 7:
                self.announce("Here comes the rain.", 1.2)
            for one in small[beat % 2::2] if beat > 1 else ():
                one.hops = False
                one.cheer(0.36)
            if beat == 2:
                self.sound("cheer_kids")
            for step in range(24):
                for one in small:
                    one.step(self.dt)
                yield
        self.dancing = False
        self.wet = True
        self.drops = [Box(random.randint(0, 680), 300, 1, 9, "#bcd6ee", alpha=0.6, layer="air", z=random.randint(0, 300)) for i in range(26)]
        for n, one in enumerate(small):
            one.picture = one.look
            one.hops = one.flip = True
            one.glide(-40 - n * 30, one.y, 1.7)
        self.places(1.5)
        self.call("It's raining", "Sharp turns are slippery now, so draw round ones.", 2.6)
        self.after(1.8, lambda: [one.remove() for one in small])
        yield 1.4

    def one_play(self):
        if self.trick:
            self.places()
            yield from self.tell("Trick play", self.trick, 2.2)
            self.trick = None
            return (yield from self.swap())
        return (yield from self.usual_play())

    def swap(self):
        """One play where Thor runs and a receiver throws the ball to him."""
        usual, others = self.receivers[0], self.receivers[1:]
        both, late = self.receivers, self.late
        for who in both:
            if who.old:
                who.old.fade(0)                        # it comes back after this play
        self.thor.guard, self.thor.home = usual.guard, usual.home
        self.passer, self.receivers, self.late = usual, [self.thor], 1.1
        for one in others:
            one.line_up(self.spot_x)
            one.guard.line_up(self.spot_x + 44)
        end = yield from self.usual_play()
        for line in (self.thor.line, self.thor.old):
            if line:
                line.wipe()
        self.thor.old = None
        self.passer, self.receivers, self.late = self.thor, both, late
        return end

    def usual_play(self):
        yield from self.line_up()
        for who in self.receivers:
            yield from self.draw(who)
            if not who.line.corners and who.line.long < 40:
                return "lost"                          # the game was over before he had a line
        return (yield from self.snap())

    def places(self, seconds=0.6):
        """Everybody goes to where the ball is, and so do the lines that worked. The others get wiped off."""
        x = self.spot_x
        self.thor.low = self.thor is not self.passer   # whoever throws the ball stands up straight
        self.passer.line_up(x - 58, MIDDLE, seconds)
        for one in self.wall + [self.blocker, self.rusher]:
            one.line_up(x + (24 if one.shirt == "white_shirt" else -8), None, seconds)
        for who in self.receivers:
            self.clean(who)
            if who.old:
                who.old.move_to(x)
            who.line_up(x, None, seconds)
            who.guard.line_up(x + 44, None, seconds)

    def line_up(self):
        """Before every play."""
        x = self.spot_x
        self.stopped = self.plays == 0                 # the clock starts with the first snap
        self.holder = None
        there = abs(self.blocker.x - x + 8) + abs(self.blocker.y - MIDDLE) < 4       # they're standing there already
        self.ball.stop()
        self.ball.z = 4
        self.ball.glide(x - 6, MIDDLE + 1, 0.2 if there else 0.5)
        self.places(0.2 if there else 0.6)
        self.slack = self.behind
        for who in self.receivers:
            who.guard.late = max(0.15, self.late + self.eased())
            who.guard.speed = self.fast * (1 - 0.1 * min(self.misses, 4)) if self.plays else 60
            who.guard.slide = 0.5 if self.wet else 0.12
        yield 0.25 if there else 0.65
        if self.clock <= 10 and self.plays and not self.decided:
            self.call("Last play")

    def eased(self):
        """How much later the guards see it now. When nothing works they let up a bit, and when everything works they watch better."""
        return min(self.misses, 4) * self.help - min(self.hot, 4) * 0.07 - min(self.ahead, 4) * 0.09 + self.slack * 0.3

    @property
    def needs(self):
        """How many more touchdowns he should get, or how many it takes to win."""
        return max(0, 2 - self.touchdowns if self.level == 1 else (self.theirs - self.score) // 7 + 1)

    @property
    def behind(self):
        """From 0 to 1, how late he is with his touchdowns. The game gets easier then, but only for somebody who looks where he throws."""
        return clamp((self.needs * 24 + 10 - self.clock) / 24, 0, 1) if self.looked > self.wild else 0

    @property
    def ahead(self):
        """How many touchdowns he has more than he needs."""
        return max(0, self.score - self.goals[2]) / 7

    def clean(self, who):
        """Wipes his line off the grass, unless it's one that worked."""
        if who.line and who.line is not who.old:
            who.line.wipe()

    def steer(self, who, to=None):
        """The arrow keys or the mouse say where he runs, whichever he used last. The keys only know eight ways, so with `to` he runs right to that when it's about where he's going."""
        if self.arrows != (0, 0):
            self.still = self.mouse
            across, down = self.arrows
            if to:
                x, y = to.x - who.x, to.y - who.y
                far = math.sqrt(x * x + y * y)
                if far < 8:
                    across = down = 0
                elif across * x + down * y > 0.5 * far * math.sqrt(across * across + down * down):
                    across, down = x / max(far, 40), y / max(far, 40)
            who.drive(across, down)
        elif self.mouse and self.mouse != self.still:
            self.still = None
            who.drive_to(*self.mouse)
        else:
            who.drive(0, 0)
        who.x = clamp(who.x, 14, 626)
        who.y = clamp(who.y, TOP, LOW)

    def draw(self, who):
        """He draws a line for one of them, with the mouse or with the arrow keys."""
        line = who.line = Line(who.x, who.y, self.chalk[self.receivers.index(who) % len(self.chalk)])
        who.lit = True
        if self.plays == 0:
            first = who is self.receivers[0]
            self.call("Draw where your receiver should run" if first else "Now draw one for the other guy", "Drag the mouse, or use the arrow keys and then Space.")
            self.point(who)
        elif self.tip:
            self.call(*self.tip, 6)
        # after that the box says what he's here for, as soon as Mr. Olson is done talking in the window behind it
        quiet = float("inf") if self.plays == 0 else self.time + (6 if self.tip else 0)
        self.tip = None
        self.last = None
        dragged = False
        idle, show = 0, 4 if self.plays else 1.2       # how long he hasn't done anything, and when he gets to see how it's done
        x, y = line.points[-1]                         # where the chalk is
        while True:
            yield
            if self.time > quiet and not self.fans.booth.bubble:
                quiet = float("inf")
                self.call("Score a touchdown", "Get the ball to the end zone on the right.")
            if line.long < EVERY:
                idle += self.dt
                if idle > show:
                    show = idle + 5
                    self.run(self.show_him(who))
                if idle > 25:
                    self.stopped = False
                    if not self.clock > 0:
                        break
            across, down = self.arrows
            if self.mouse_down and self.mouse:
                dragged = True
                x, y = self.mouse
            elif dragged and line.long > 40:
                break
            elif self.asked() in ("space", "enter") and line.long > 40:
                break
            elif across or down:
                step = 300 * self.dt * (0.72 if across and down else 1)
                x, y = x + across * step, y + down * step
            corners = len(line.corners)
            x, y = clamp(x, 14, 626), clamp(y, TOP, LOW)
            line.draw_to(x, y)
            if not line.chalk > 0:
                x, y = line.points[-1]
            if self.wet and len(line.corners) > corners:
                self.warn(line, line.corners[-1])
        who.lit = False
        self.point()

    def show_him(self, who):
        """A pointer draws a line for him, until he starts to draw one himself."""
        line, x, y = Line(who.x, who.y, self.chalk[self.receivers.index(who) % len(self.chalk)]), who.x, who.y
        hand = Actor("pointer", x, y, layer="air", shadow=False)
        for ax, ay in ((x + 100, y), (x + 106, y + (80 if y < MIDDLE else -80))):
            while who.lit and who.line.long < EVERY and not hand.toward(ax, ay, 150 * self.dt):
                line.draw_to(hand.x, hand.y)
                yield
        yield self.until(lambda: not who.lit or who.line.long >= EVERY, 0.7)
        hand.remove()
        line.wipe()

    def warn(self, line, corner):
        """Makes a corner red, because he'll slip there."""
        x, y = line.points[corner]
        for dot in line.dots:
            if abs(dot.x - x) + abs(dot.y - y) < 16:
                dot.color = "#ff5a4a"

    # ---- the play

    def snap(self):
        """From the snap to the whistle. Gives back how it ended: "touchdown", "tackled", "missed" or "lost"."""
        self.call(*("Throw it when nobody's close to him", "Click, or press Space.") if self.plays == 0 else ())
        self.sound("pick")
        self.ball.toss(self.passer.x + 10, MIDDLE + 1, 0.2, 6, 26)
        self.live, self.stopped, self.last = True, False, None
        if self.plays == 0:
            # in the first play nobody is anywhere near him, so it works with any line
            self.receivers[0].guard.fall(9)
            self.float("Oops", self.receivers[0].guard)
        gone = waited = opened = ready = 0
        while True:
            yield
            gone += self.dt
            last = self.asked()
            if last and gone > 0.25:
                return (yield from self.throw(self.wanted(last)))
            for who in self.receivers:
                self.shout(who)
            if self.touchdowns == 0 and self.level == 1:
                # the first times an arrow hangs over him when it's time to throw
                first = next((who for who in self.receivers if who.open), None)
                opened = opened + self.dt if first else 0
                if opened > 0.35 and self._aimed is not first:
                    self.point(first)
            if ready or any(who.open for who in self.receivers):
                ready += self.dt
            if self.rush and (ready > self.patient or gone > self.patient + 2.4) and self.rusher.sprint(self.passer.x + 14, self.passer.y, self.dt):
                return (yield from self.sack())
            if all(r.went > r.line.long for r in self.receivers):
                waited += self.dt
            if waited > 2:
                self.float("Too late", self.passer, "bad")
                self.sound("wrong")
                return "missed"

    @property
    def patient(self):
        """How long the one who wants to get Thor waits. He waits longer after every time he got him."""
        return self.rush + min(3, self.wrong.get("sack", 0)) * 0.4 + self.slack * 0.8

    def sack(self):
        self.live = False
        self.passer.fall(0.8)
        self.rusher.fall(0.8)
        self.shake()
        self.sound("wrong")
        self.went_wrong("sack")
        self.float("He got you", self.passer, "bad")
        self.ball.toss(self.passer.x + 20, MIDDLE + 14, 0.4, 14)
        self.spot_x = max(70, self.spot_x - 40)
        yield 0.8
        return "missed"

    def wanted(self, last):
        """Who he throws to: the one next to his click, or whoever is more open."""
        if isinstance(last, tuple):
            return min(self.receivers, key=lambda r: (r.x - last[0]) ** 2 + (r.y - 30 - last[1]) ** 2)
        return max(self.receivers, key=lambda r: self.aim(r)[3])

    def shout(self, who):
        """An open receiver lights up and says so."""
        if who.went > LOOKS and self.aim(who)[3] > OPEN:
            # it counts a moment longer, because nobody clicks as fast as he sees it
            who.until = self.time + 0.4
        opened = self.time < who.until
        if opened and not who.open:
            who.say("I'm open!", None)
        elif who.open and not opened:
            who.hush()
        who.open = who.lit = opened

    def aim(self, who):
        """Where the ball comes down if he throws it now, how long it takes, and how far away the guard still is then."""
        seconds = 0.7
        for i in range(3):
            x, y = who.line.at(who.went + who.speed * seconds)
            seconds = 0.45 + math.sqrt((x - self.passer.x) ** 2 + (y - self.passer.y) ** 2) / 620
        guard = who.guard
        gx, gy = guard.x + guard.vx * 0.2, guard.y + guard.vy * 0.2
        gap = math.sqrt((x - gx) ** 2 + (y - gy) ** 2) - guard.speed * max(0, seconds - max(0.2, guard.lying))
        for one in self.others:
            gap = min(gap, math.sqrt((x - one.x) ** 2 + (y - one.y) ** 2) - 16)
        if who.lying or (self.wet and any(who.went < c * EVERY < who.went + who.speed * seconds for c in who.line.corners)):
            gap = -30
        return x, y, seconds, gap

    def throw(self, who):
        """The clock stops while the ball is in the air."""
        x, y, seconds, gap = self.aim(who)
        sure = self.time < who.until + 0.25            # nobody has to be faster than his eyes
        waited = who.went >= max(LOOKS, who.line.long) # he ran all of his line, and nobody left him alone
        self.blind = 0 if sure or waited else self.blind + 1
        self.looked += sure
        self.wild += self.blind > 0
        self.stopped = True
        self.point()
        for r in self.receivers:
            r.hush()
            r.lit = r.open = False
        self.call()
        self.sound("whoosh")
        self.passer.hop(6)
        self.cross.x, self.cross.y, self.cross.alpha = x, y, 0.8
        self.after(0.2, setattr, who.guard, "goes_for", (x, y))
        yield self.ball.toss(x, y, seconds, 30 + 60 * seconds, 30)
        self.cross.alpha = 0
        self.live = self.stopped = False
        if sure or (waited and gap >= CLOSE and chance(0.5 + self.slack * 0.4)):
            return (yield from self.carry(who))
        who.jump(18, 0.4)
        who.guard.jump(26, 0.4)
        # once they only knock it down, but whoever does that again loses the ball
        if self.blind > 1:
            return (yield from self.intercepted(who.guard))
        self.went_wrong("blind" if not waited else "same" if who.line.sharp else "straight")
        if not who.line.sharp and not self.wet:
            self.tip = ("Put a sharp turn in his line.", "The guy on him can't turn that fast.")
        else:
            self.tip = ("Wait until he says he's open.", "Then click, or press Space.")
        self.sound("slap")
        self.announce("They knocked it down.")
        self.float("He wasn't open", who, "bad")
        self.ball.toss(x + 14, min(LOW, y + 12), 0.4, 10)
        yield 0.5
        return "missed"

    def intercepted(self, guard):
        self.holder = guard
        self.sound("wrong")
        self.call("They caught it", "He wasn't open. Wait till he yells.", 1.9)
        self.blind = 0
        guard.go_to(guard.x - 60, guard.y)
        yield 1.9
        self.spot_x = self.begin
        return "lost"

    def carry(self, who):
        """He has it, and runs for the end zone until somebody gets him."""
        self.caught(who)
        guard = who.guard
        while who.x < GOAL + 8:
            who.drive(1, 0)
            self.fans.follow(who.x)
            for one in [guard] + self.others:
                if not one.lying:
                    # he slows down for the place he runs to, so somebody very fast has to run closer to him
                    one.drive_to(who.x + min(40, 7500 / one.speed - 4), who.y)
                    if one.near(who, 17):
                        return (yield from self.tackle(who, one))
            yield
        yield from self.touchdown(who)
        return "touchdown"

    def caught(self, who):
        guard = who.guard
        self.holder = who
        self.stopped = False
        self.sound("catch")
        self.burst("stars", (who.x, who.y - 40))
        if guard.fooled:
            self.float("He fell for it", guard, "good")
        if not who.old and self.reminded < 2:
            self.reminded += 1
            self.tip = ("They remember that line now.", "Start it the same way, and then go somewhere else.")
        elif who.old and who.old is not who.line:
            who.old.wipe()
        who.old = who.line
        guard.speed = 172 - 40 * self.slack
        if self.plays == 0:
            # the first time he gets up again and catches him right before the end zone
            guard.lying = 0.1
            guard.speed = 126 + (abs(who.x - guard.x) + abs(who.y - guard.y)) / clamp((GOAL - 30 - who.x) / 126, 0.3, 1)
        who.vx, who.vy = who.speed, 0

    def leap(self, who, high=34, seconds=0.5):
        """Jumps. He needs a moment on the ground before he can do it again, and somebody who presses all the time never has one."""
        if self.time < self.rested:
            self.rested = self.time + 0.7
        else:
            self.rested = self.time + seconds + 0.25
            who.jump(high, seconds)

    def tackle(self, who, guard):
        who.fall(0.9)
        guard.fall(0.8)
        self.sound("pads")
        self.shake(3, 0.2)
        self.burst("dust", who)
        self.float("%d yards" % max(2, (who.x - self.spot_x) / 5), (who.x, who.y - 50), "good")
        self.announce("That's a gain of %d." % max(2, (who.x - self.spot_x) / 5))
        self.spot_x = clamp(who.x, 70, GOAL - 40)
        yield 0.6
        return "tackled"

    def touchdown(self, who):
        """Six points, a round sign over each of the cheerleaders, and one more point if the kick is good."""
        self.stopped = True
        self.touchdowns += 1
        self.since = -1
        self.score += 6
        self.freeze(0.12)
        self.shake(5, 0.4)
        self.cheer([])
        self.burst("confetti", (who.x, who.y - 40), 30)
        self.banner("Touchdown!", None, 1.2)
        self.announce("Touchdown!")
        self.fans.roar(2.2)
        self.fans.shows("TOUCH", "DOWN!", 3)
        # when the time is up, nobody kicks for a point that doesn't change anything
        kick = not self.decided and (self.clock > 0 or self.score + 1 in self.goals or 0 <= self.theirs - self.score < 2)
        if kick:
            self.line_up_to_kick(who)
        up = []
        yield from self.letters(up)
        if kick:
            yield from self.extra_point()
        else:
            yield 0.8
        for one in up:
            one.remove()
        if self.chat:
            self.run(self.talk())
        self.spot_x = self.begin

    def letters(self, up):
        """B, L, H and S go up over the cheerleaders and jump one after the other. All of them are in up then."""
        for letter, girl in zip("BLHS", self.fans.squad):
            up += [Actor("round_sign", girl.x, girl.y - 1, z=44, shadow=False, layer="front"), Words(letter, girl.x, girl.y, z=68, size=3, color="#0a7f86", layer="front")]
            up[-2].toss(girl.x, girl.y - 1, 0.15, 6, 74)
            up[-1].toss(girl.x, girl.y, 0.15, 6, 98)
        yield 0.2
        for n in range(0, 8, 2):
            up[n].pop(1.3)
            up[n + 1].pop(1.5)
            yield 0.2

    # ---- the end

    def party(self, beats=4):
        """Whoever won runs together and jumps, with Thor in the middle when it's us. The others walk off, or stand around him when they're ours."""
        thor, ball = self.thor, self.ball
        self.holder = self.last = None
        self.live = False
        ball.stop()
        ball.x = 700
        self.point()
        for who in self.receivers + [thor]:
            self.clean(who)
            if who.old:
                who.old.wipe()
                who.old = None
            who.hush()
        ours = [one for one in self.team if one is not thor and (one.shirt == "black_shirt" or self.level == 1)]
        others = [one for one in self.team if one.shirt == "white_shirt" and one not in ours]
        thor.low = False
        thor.line_up(clamp(thor.x, 200, 440), MIDDLE + 20, 0.7)
        middle = clamp(thor.x, 200, 440)
        # nobody stands in front of him
        places = [(-44, 8), (44, 8), (-24, -14), (24, -14), (-68, -10), (68, -10), (-92, 6), (92, 6)]
        for one, (x, y) in zip(sorted(ours, key=lambda one: abs(one.x - middle)), places):
            one.line_up(middle + x, MIDDLE + 12 + y, clamp(math.sqrt((one.x - middle - x) ** 2 + (one.y - MIDDLE) ** 2) / 170, 0.5, 1.4))
        if self.won:
            winners = ours + [thor]
            for one in others:
                one.lying = 0
                one.glide(740, one.y, (740 - one.x) / 62)
        else:
            winners = others
            for n, one in enumerate(others):
                one.line_up(560 + n % 3 * 26, MIDDLE - 24 + n * 9 % 50, 1)
        for one in winners:
            one.glad = True
        yield 1.1 if len(ours) < 8 else 1.5
        for beat in range(beats):
            for n, one in enumerate(winners):
                self.after(n % 3 * 0.07, one.jump, 26 if one is thor else 20, 0.42)
            if self.won:
                self.fans.roar(0.7)
                self.burst("confetti", (120 + beat * 173 % 400, 110), 16)
            yield 0.56

    # ---- the kick after a touchdown

    def line_up_to_kick(self, who):
        """The ball goes back to Thor, both teams stand between him and the goal posts, and everybody else gets out of the way."""
        self.holder = None
        self.ball.toss(*SPOT, 0.9, 50)
        for one in self.team:
            one.lying = 0
            if one is self.thor:
                one.low = False
                one.glide(SPOT[0] - 30, SPOT[1], 0.9)
            elif one in self.wall or one in (self.blocker, self.rusher):
                one.glide(550 if one.shirt == "white_shirt" else 526, one.home, 0.9)
            elif one is not who:
                one.glide(one.x, TOP + 4 if one.y < MIDDLE else LOW, 0.7)
        for one in self.receivers:
            self.clean(one)
            if one.old:
                one.old.fade(0)                        # it looks too much like the line he kicks along, and comes back after it

    def extra_point(self):
        """A line swings past the goal posts, and he kicks when it's between them."""
        ball, dots = self.ball, [Box(0, 0, 4, 4, "#ffffff", layer="air") for n in range(9)]
        posts = [Box(POSTS + side, 110, 3, 101, "#ffd75e", layer="air", alpha=0) for side in (-18, 18)]
        ghost = Actor("football", 0, 0, layer="air", shadow=False)
        swing = clamp(2.5 + 0.5 * max(0, self.short) + 0.15 * min(0, self.short) + 0.7 * self.behind - 0.1 * self.level, 1.7, 3.6)
        if self.kicks == 0:
            self.call("Kick it between the posts", "Press Space, or click.")
        self.tee = True
        self.last = None
        gone, late = 0, swing * (2.2 if self.kicks else 3.2)
        while True:
            self.kicking = gone, swing
            x = POSTS - SWING * math.cos(math.pi * 2 * gone / swing)
            good = abs(x - POSTS) < 16
            for n, dot in enumerate(dots + [ghost]):
                k = (n + 1) / 10
                dot.x, dot.y = SPOT[0] + (x - SPOT[0]) * k, SPOT[1] - 180 * k - 104 * k * (1 - k)
                if dot is not ghost:
                    dot.color = "#ffd75e" if good else "#ffffff"
            ghost.scale = 1.3 if good else 1
            for post in posts:
                post.alpha = 0.9 if good else 0.3
            yield
            gone += self.dt
            if self.asked() and gone > 0.3 or gone > late:
                break
        self.kicking = None
        self.call()
        for one in dots + posts + [ghost]:
            one.remove()
        self.kicks += 1
        if gone > late:
            self.short = max(1, self.short + 1)
            self.float("Too late", self.thor, "bad")
            yield 0.4
        else:
            yield from self.kick(x)
        self.tee = False
        ball.stop()
        ball.x = 700

    def kick(self, x):
        """The ball flies to that x. It's as wide as a post, so it can hit one and still go in."""
        ball, off = self.ball, abs(x - POSTS)
        yield self.thor.glide(SPOT[0] - 8, SPOT[1], 0.16)
        self.thor.jump(10, 0.3)
        self.sound("kick")
        self.burst("dust", SPOT, 5)
        self.tee = False
        for one in self.wall + [self.rusher]:
            if one.shirt == "white_shirt":
                one.jump(24, 0.55)
        yield ball.toss(x, 161, 0.7, 26, 103)
        good = off < 21
        self.short = min(-1, self.short - 1) if good else max(1, self.short + 1)
        if 15 < off < 21:
            self.sound("metal")
            self.shake(2, 0.15)
        if good:
            self.score += 1
            self.sound("right")
            self.fans.roar(0.8)
            self.fans.shows("IT'S", "GOOD!", 2)
            self.float("It's good" if off < 16 else "Off the post and in", (POSTS - 20, 60), "good")
            self.announce("The kick is good.")
        else:
            self.sound("wrong")
            self.float("No good", (POSTS - 20, 60), "bad")
        # it flies on over the fence
        ball.toss(x + (48 if x > POSTS - 21 else -30), 132, 0.5, 14, 66)
        for step in range(30):
            ball.scale -= 0.015
            yield
        ball.scale = 1

    # ---- every step

    def update(self, dt):
        if self.stopped:
            self.clock += dt
        if self.dancing and self.asked():
            self.thor.jump(34, 0.36, early=0)
            self.burst("stars", (self.thor.x, self.thor.y - 60), 4)
            self.fans.roar(0.3)
        if self.live:
            for who in self.receivers:
                self.run_line(who, dt)
                who.guard.watch(who, dt)
        if self.holder:
            h = self.holder
            self.ball.x, self.ball.y, self.ball.z = h.x + (-11 if h.flip else 11), h.y + 1, h.z + 24
        self.turn_ball()
        for one in self.wall + [self.blocker, self.rusher]:
            one.pushes = self.live
        for one in self.team:
            one.layer = None
            if not self.waiting:
                one.show(dt)
        self.in_front(self.thor)
        if self.holder:
            if self.holder.shirt != "white_shirt":
                self.in_front(self.holder)
            self.ball.layer = self.holder.layer
        else:
            self.ball.layer = None
        self.fans.step(dt)
        if self.wet:
            self.fall_down(dt)

    def in_front(self, who):
        """Puts whoever he plays in front of somebody who stands right before him, so he always sees his own feet."""
        for one in self.team:
            if 0 < one.y - who.y < 56 and abs(one.x - who.x) < 40:
                who.layer = "air"

    def turn_ball(self):
        """In the air its tip points to where it flies."""
        x, y = self.ball.x, self.ball.y - self.ball.z
        if self.holder or self.ball.z < 6 or not self.flew:
            self.ball.angle = 90 if self.tee else 0
        elif abs(x - self.flew[0]) + abs(y - self.flew[1]) > 0.5:
            angle = math.degrees(math.atan2(y - self.flew[1], x - self.flew[0]))
            self.ball.flip = abs(angle) > 90
            self.ball.angle = angle + (180 if angle < -90 else -180 if angle > 90 else 0)
        self.flew = x, y

    def run_line(self, who, dt):
        """One step along his chalk line."""
        x, y = who.x, who.y
        if not who.lying:
            who.went += who.speed * dt
            who.x, who.y = who.line.at(who.went)
        who.vx, who.vy = (who.x - x) / dt, (who.y - y) / dt
        if not who.line.corners or who.went < who.line.corners[0] * EVERY:
            return
        who.line.corners.pop(0)
        if not self.wet:
            if self.slack > 0.2 and not who.guard.lying and not (who.old and who.guard.knows):
                # whoever is behind gets a bit of luck, but not with a line the guard knows already
                who.guard.fall(0.6 + 0.8 * self.slack)
                self.float("Oops", who.guard)
        else:
            who.fall(1)
            who.guard.late = 0.4
            who.guard.slide = 0.12
            self.sound("whoosh")
            self.float("He slipped", who, "bad")
            self.went_wrong("slip")

    def fall_down(self, dt):
        """The rain."""
        for drop in self.drops:
            drop.z -= 520 * dt
            drop.x -= 60 * dt
            if drop.z < 0:
                drop.z = 300
                drop.x = random.randint(0, 680)

    def demo(self):
        """Behind the start sign he draws a line, waits until somebody is open, and throws."""
        for who in self.receivers:
            yield self.until(lambda: who.lit and who.line)
            yield 0.5
            up = 1 if who.y < MIDDLE else -1
            yield self.swipe((who.x, who.y), (who.x + 100, who.y), (who.x + 105, who.y + up * 105), seconds=1.1)
        yield self.until(lambda: any(who.open for who in self.receivers), 4)
        yield 0.25
        yield self.tap("space")
        yield 4

    def time_up(self):
        """Nothing stops here, because a play that has started always gets played to its end."""
