"""The court: the ball, the two hoops, the button, and the people who watch. It's on the roof, or in our gym."""
import math
import random

from minigame import Actor, Game, Words, clamp, people, pictures
from team import FLOOR, OVER, Player

HOOPS = 74, 566                                        # the middle of the ring on the left and on the right
RING = 138                                             # how high a ring is
WIDE = 20                                              # half as wide as a ring
BOARD = 28                                             # how far behind the middle of the ring its board is
BALL = 10                                              # half as wide as the ball
FALL = 620                                             # how fast the ball falls
THREE = 320                                            # a basket from the other half of the court is worth three
PERFECT = 0.06                                         # that many seconds early or late is still perfect
TITLE = 68                                             # where the big words start in a gym, right under the clock
WALL = 163                                             # the top of the brick wall on the roof, and they stand behind it
# who watches on the roof, where they stand and what they wave. nobody stands behind a net or behind a post of the score board
FANS = [("boy-backpack", 111, None), ("girl-braids", 158, "flag-teal"), ("boy-letterman", 201, "balloon-teal"), ("girl-curls", 240, None), ("boy-teal-hat", 290, None),
        ("girl-headscarf", 333, "flag-teal"), ("boy-knit-hat", 402, "megaphone"), ("girl-blond-curls", 441, None), ("boy-teal-sweater", 480, "flag-teal"), ("girl-red-braids", 522, None)]
people([name for name, x, thing in FANS])
# the people in the gym, in what they wear on a theme night. they sit in four rows, on the left, in the middle and on the right,
# and every row is two pictures, so that half of them can jump while the other half sits
THEMES = "home white pink neon dark away sumner".split()
PARTS = ("left", 108), ("middle", 320), ("right", 532)
pictures("crowd.png", 264, 28, ["%s-%s-%d-%d" % (theme, part, row, half) for theme in THEMES for row in range(4) for half in (0, 1) for part, x in PARTS], whole=True)
# the seats in front of the first three rows, because they hide the legs of whoever sits behind them
pictures("seats.png", 688, 14, ["seats-%d" % row for row in (1, 2, 3)] + ["seats-away-%d" % row for row in (1, 2, 3)], whole=True)


def in_lines(text):
    """A long text in two lines, cut after a sentence or a comma when there's one near the middle."""
    if len(text) < 36:
        return [text]
    cuts = [i for i, letter in enumerate(text) if letter == " "]
    at = min(cuts, key=lambda i: abs(i - len(text) / 2) - (14 if text[i - 1] in ".!?" else 6 if text[i - 1] == "," else 0))
    return [text[:at], text[at + 1:]]


class Ball(Actor):
    """It flies, bounces off the ring, the board and the floor, and knows when it went in."""
    flying = scored = touched = out = False            # touched is True once it hit something, and out when it can't go in
    old = False                                        # somebody has the next one already
    bounces = 0

    def __init__(self, x, z=0, **settings):
        Actor.__init__(self, "basketball", x, FLOOR + 1, z=z, **settings)

    def shoot(self, hoop, late=0, room=0.2):
        """Off it goes. With late=0 it goes right in, too early flies too far and too late falls short. room is how much of that still goes in."""
        far = hoop - self.x
        seconds = 0.75 + abs(far) / 900
        self.out = abs(late) > room
        off = clamp(late * 210, -90, 90) if self.out else late / room * 9
        self.across = (far - off * (1 if far > 0 else -1)) / seconds
        self.up = (RING - BALL - self.z) / seconds + FALL * seconds / 2
        self.hoop, self.flying, self.touched, self.scored, self.old, self.bounces = hoop, True, False, False, False, 0

    def fly(self, dt):
        """One step. Gives back the last thing it hit: "in", "ring", "board" or "floor"."""
        hit = None
        for i in range(3):
            hit = self.part(dt / 3) or hit
        self.angle += self.across * dt * 2
        return hit

    def part(self, dt):
        was = self.z + BALL
        self.x += self.across * dt
        self.z += self.up * dt
        self.up -= FALL * dt
        high = self.z + BALL
        side = 1 if self.hoop > 320 else -1            # the board is on the far side of the ring
        for x, z in ((self.hoop - WIDE, RING), (self.hoop + WIDE, RING), (self.hoop + side * BOARD, RING + 46)):
            dx, dz = self.x - x, high - z
            far = math.sqrt(dx * dx + dz * dz)
            if 0 < far < BALL + 1:
                dx, dz = dx / far, dz / far
                into = self.across * dx + self.up * dz
                if into < 0:
                    self.across -= 1.6 * into * dx
                    self.up -= 1.6 * into * dz
                    self.x, self.z = x + dx * (BALL + 1), z + dz * (BALL + 1) - BALL
                    if abs(self.up) < 40:              # so it doesn't get stuck between the ring and the board
                        self.across += 40 if self.x < self.hoop else -40
                    return "ring"
        if RING - 4 < high < RING + 46 and abs(self.x - self.hoop - side * BOARD) < BALL and self.across * side > 0:
            self.across *= -0.6
            return "board"
        if was >= RING > high and abs(self.x - self.hoop) < WIDE:
            if self.out:                               # it spins round the ring and comes out again
                self.across, self.up = -side * 90, 110
                self.z = RING + 2 - BALL
                return "ring"
            self.across *= 0.2
            self.up *= 0.4
            return "in"
        if self.z < 0 and self.up < 0:
            self.z = 0
            self.up *= -0.6
            self.across *= 0.8
            self.bounces += 1
            return "floor"


class Court(Game):
    """What all four games have: one button, the people who watch, and what happens to a ball."""
    scene = {1: "stage", 2: "stage-night", 3: "stage-gym", 4: "stage-away"}
    painted = [("harbor and brick roofs", 0, 50, 640, 113), ("water tower", 72, 20, 68, 143), ("score board", 240, 36, 160, 71), ("low brick wall", 0, WALL, 640, 41),
               ("hoop", 3, 78, 49, 183), ("hoop", 588, 78, 49, 183), ("court", 0, 212, 640, 84)]
    # they stand behind the wall, and nothing of them is seen in front of the posts of the score board
    windows = [(92, 104, 167, 59), (271, 107, 98, 56), (383, 104, 221, 59)]
    moves = [("glitter", 548, 104, 40, 56), "birds"]
    says = ["Take it!", "Nice!", "Let's go!"]
    last_game = ()                                     # what the score board still says
    pace = 1                                           # how fast time goes by
    inside = False                                     # True in a gym
    sounds_like = "kids"                               # they stand around the court on the roof
    tip = shooter = None                               # what the next push is for, and who does it
    quiet = 0                                          # how many seconds he hasn't done anything
    help = 0.3                                         # how much the game helps him right now, from 0 to 1. it never says so
    pushes = ()                                        # when he pushed the button in the last few seconds
    was_down = slips = False                           # the button was down a moment ago, and he pushed another one while it still was
    fidget = 1                                         # when somebody in the seats moves the next time
    loose_for = 0                                      # how long he has touched no button
    word_size = 1                                      # how big those words are
    said = None                                        # the dark sign over somebody, and there's only one at a time

    def start(self):
        self.balls = []
        self.pressed = self.blown = False
        self.made = self.shots = 0
        self.crowd, self.seats, self.ours = [], [], ("left", "middle", "right")
        if self.inside:
            for row in range(4):
                y = 108 + 14 * row                     # the bottom of this row
                if row:
                    Actor("seats-%s%d" % ("away-" if self.scene == "stage-away" else "", row), 320, y - 1, z=-1, layer="floor", shadow=False)
                for part, x in PARTS:
                    for half in (0, 1):
                        who = Actor("home-%s-%d-%d" % (part, row, half), x, y, layer="floor", shadow=False)
                        who.sits = part, row, half
                        self.seats.append(who)
            for x in (27.5, 612.5):                    # the hoops are in front of the people
                Actor("hoop", x, 261, layer="floor", shadow=False, flip=x < 320)
        else:
            self.crowd = [Actor(name, x, 200, layer="behind", face="south", holds=thing) for name, x, thing in FANS]
        self.nets = [Actor("net", x + (4 if x > 320 else -4), FLOOR, z=RING - 37, layer="air", shadow=False, flip=x > 320) for x in HOOPS]
        self.board = [Words(text, 320, y, size=2, color="#ffd35a", layer="floor") for text, y in zip(self.last_game, (82, 102))]
        self.sign = Words("", 320, 292, size=2, plate=True, layer="air", alpha=0)
        self.big_words = []                            # what's written over the people right now
        self.reads = None
        Player.heard = self.sound
        self.set_up()
        self.shooter = self.shooter or self.thor

    # ---- the one button

    @property
    def down(self):
        """True while he holds Space or the mouse button."""
        return self.held("space") or self.mouse_down

    def press(self, key):
        if key == "space":
            self.click(0, 0, None)

    def click(self, x, y, thing):
        self.pressed = True
        self.slips = self.slips or self.was_down       # whoever pushes everything at once can't hold on to the ball

    def pushed(self):
        """True once for every time he pushes the button."""
        was, self.pressed = self.pressed, False
        if was:
            self.pushes = [t for t in self.pushes if t > self.time - 4] + [self.time]
        return was

    def ease(self, went_well):
        """Whoever misses a lot hangs up there a little longer the next time, and whoever never does a little shorter.

        That's only for somebody who tries. Whoever pushes the button all the time gets no help.
        """
        self.help = clamp(self.help - 0.12 if went_well or len(self.pushes) > 5 else self.help + 0.3, 0, 1)
        self.thor.hang = 0.26 + 0.2 * self.help

    def tell(self, tip=None, now=False):
        """What the next push is for, like "Hold [space]". It comes up under him when he does nothing for four seconds, or right now."""
        self.tip, self.quiet = tip, 9 if now else 0

    def write(self, text=None):
        """Something he has to know, over the people and big enough to read. With nothing it goes away."""
        for line in self.big_words:
            line.remove()
        self.reads, lines = text, in_lines(text) if text else []
        if self.time < 0.9 and lines:                  # the kit still says "Go!" there
            self.big_words = []
            return self.after(0.9 - self.time, lambda: self.reads == text and self.write(text))
        self.big_words = [Words("\n".join(lines), 320, (108 if self.inside else 98) + 21 * len(lines), size=2, plate=True, layer="air")] if lines else []

    def news(self, title, text, seconds=2.4):
        """Something new happens: what it's called, and under it what he does now. The game goes on meanwhile."""
        self.banner(title, None, seconds)
        self.write(text)
        self.score_board(0)                            # the title goes right over it
        self.after(seconds, lambda: self.reads == text and self.write())
        self.after(seconds + 0.5, self.score_board, 1)

    def banner(self, text, sub=None, seconds=2):
        """In a gym the big words start under the clock, and on the roof they go right over the score board."""
        if not self.inside:
            return Game.banner(self, text, sub, seconds)
        self._fx("banner", text, sub, seconds, TITLE)
        return seconds

    def finish(self, *words, **more):
        """Nothing that was only for playing is still there next to the card."""
        self.tell()
        self.sign.alpha = 0
        self.write()
        self.take_down()
        Game.finish(self, *words, **more)

    def score_board(self, alpha):
        """What's written on the score board on the roof comes and goes."""
        for line in self.board:
            line.alpha = alpha

    def shoot_first(self, who, **more):
        """The very first shot. He stays up there until he lets go, so it can only go in, and it shows how all the others work."""
        self.tell("Hold [space]", True)
        self.pressed = False
        yield self.until(self.pushed)
        who.floats = True
        who.leap()
        yield self.until(lambda: who.late > -0.01)
        self.tell("Let go", True)
        yield self.until(lambda: not self.down)
        self.tell()
        who.floats = False
        return self.let_go(who, **more)

    # ---- the ball

    def let_go(self, who, hoop=HOOPS[1], worth=1, dunk=False, easy=1, late=None):
        """The ball leaves the hands, and how far from the top of the jump that was decides where it goes. easy=2 forgives twice as much."""
        ball, who.ball = who.ball, None
        late = who.late if late is None else late
        late = late if abs(late) > PERFECT and not dunk else 0
        if self.slips and who is self.shooter:
            late, dunk = -0.4, False
            self.float("It slipped", who, "bad")
        who.threw = who.since
        ball.x, ball.z, ball.alpha = who.x + (4 if hoop > who.x else -4), who.z + OVER, 1
        ball.worth, ball.late, ball.who = worth, late, who
        ball.shoot(hoop, late, (who.hang / 2 + 0.035) * easy)
        if dunk:
            ball.x, ball.z, ball.across, ball.up = hoop, RING, 0, -200
        self.balls.append(ball)
        self.shots += 1
        return ball

    def update(self, dt):
        self.was_down = self.down
        self.loose_for = 0 if self.down else self.loose_for + dt
        if self.loose_for > 0.1:
            self.slips = False
        self.quiet = 0 if self.quiet < 9 and (self.down or self.arrows[0]) else self.quiet + dt
        self.sign.alpha = clamp(self.sign.alpha + (0.15 if self.tip and self.quiet > 4 else -0.15), 0, 1)
        self.sign.text = self.tip or self.sign.text
        half = 8 + 4.3 * len(self.sign.text)           # a long one never goes over the edge
        self.sign.x = clamp(self.shooter.x, half, 640 - half)
        self.fidget -= dt
        if self.seats and self.fidget < 0:             # somebody always moves a little
            self.fidget = random.uniform(0.15, 0.5)
            random.choice(self.seats).hop(2)
        dt *= self.pace
        for ball in list(self.balls):
            hit = ball.fly(dt)
            ball.touched = ball.touched or bool(hit)
            if hit == "in" and not ball.scored:
                ball.scored = True
                self.made += 1
                self.sound("net")
                self.nets[ball.hoop > 320].wiggle()
                self.basket(ball)
            elif hit == "ring":
                self.sound("rim")
            elif hit == "board":
                self.sound("backboard")
            elif hit == "floor" and ball.bounces == 1:
                self.sound("ball")
                if not ball.scored:
                    self.miss(ball)
            if ball.old and ball.bounces:
                ball.alpha -= dt * 6
            if ball.flying and (ball.bounces > 3 or ball.alpha <= 0 or not -30 < ball.x < 670):
                self.lose(ball)
        self.move(dt)

    def lose(self, ball):
        """It's gone. One that flew off the roof falls into the harbor."""
        self.balls.remove(ball)
        ball.remove()
        if not ball.bounces:
            self.miss(ball)
            if not self.inside:
                self.after(0.5, self.sound, "splash")

    def landed(self, *who):
        """Put yield in front of it, and nobody gets sent somewhere while he's still up in the air."""
        return self.until(lambda: not any(one.since for one in who), 1)

    def one_ball(self):
        """Nobody plays with two balls. When somebody gets the next one, the last one is gone as soon as it's on the floor."""
        for ball in self.balls:
            ball.old = True

    def float(self, text, at, tone="plain"):
        """Points fly up by themselves. Words get a dark sign over him, because nobody can read them in front of all the people."""
        if text[0] == "+":
            return Game.float(self, text, at, tone)
        self.take_down()
        x, y = at if isinstance(at, tuple) else (at.x, at.y - at.z - 118)
        high = 126 + 7 * self.word_size if self.board and 180 < x < 460 else 70      # it never covers what's on the score board
        half = max(105, 14 + 4.3 * self.word_size * len(text))
        self.said = sign = Words(text, clamp(x, half, 640 - half), max(y, high), size=self.word_size, plate=True, color="#c8f5cf" if tone == "good" else "#ffd9c9", layer="air")
        sign.glide(sign.x, sign.y - 12, 0.3)
        self.after(1.5, sign.remove)

    def take_down(self):
        """Takes that sign down."""
        if self.said:
            self.said.remove()

    # ---- the people

    def wear(self, theme, right=None):
        """What everybody in the gym wears. right is for the people on the right, when they're with the other team."""
        for who in self.seats:
            who.picture = "%s-%s-%d-%d" % ((right if right and who.sits[0] == "right" else theme,) + who.sits)

    def cheer(self, loud=0.4, theirs=False):
        """Everybody who's with us jumps, or everybody who's with them. When it's something big they scream too."""
        if loud > 0.7:
            Game.cheer(self, [])                      # that's what you hear, because the people here jump in their own way
        for who in self.crowd:
            self.after((who.x % 7) / 20, who.hop, 14)
        for who in self.seats:
            part, row, half = who.sits
            if (part in self.ours) != theirs:
                for n in range(1 + int(loud * 4)):
                    self.after(0.17 * half + 0.05 * row + random.random() * 0.1 + n * 0.36, who.hop, 5)

    def time_up(self):
        """The horn, but only once. A ball that's in the air already still counts."""
        if not self.blown:
            self.blown = True
            self.horn()

    def horn(self):
        """A ship down in the harbor blows its horn when the time is up, and in the gym it's the one on the wall."""
        self.sound("buzzer" if self.inside else "ship_horn")

    # ---- what every year does its own way

    def set_up(self):
        """Puts everybody on the court."""

    def move(self, dt):
        """Runs 60 times a second."""

    def basket(self, ball):
        """This ball went in."""

    def miss(self, ball):
        """This one didn't."""
