"""Running with the ball: how Thor runs, fakes, shoots and dunks, and how the one who guards him keeps up.

It's a real rule that nobody can dribble twice. Whoever has run with the ball and then fakes has to shoot from there.
"""
import random

from court import HOOPS, THREE, Court
from minigame import Actor, chance, clamp, people
from team import FLOOR, Player

STORM = "boy-letterman girl-braids girl-curls boy-teal-hat girl-headscarf boy-knit-hat girl-blond-curls boy-teal-sweater".split()
people(STORM)

TAP = 0.17                                             # whoever lets go sooner than that only wanted to fake
FAST = 215                                             # how fast Thor runs
DUNK = 100                                             # from this close he goes up to the ring himself
PUSH = 150                                             # how fast he pushes somebody who stands in his way


class Guard(Player):
    """Stays between somebody and the hoop. He only sees where they were a moment ago and guesses the rest, so whoever stops all of a sudden gets rid of him."""
    eyes, quick = 0.25, 235
    rise, hang, fall = 0.26, 0.3, 0.26
    space, body, reach = 52, 36, 60                    # how far away he stands, how close he can be pushed, and from how far away he blocks a shot
    seen = ()

    def watch(self, x, hoop, dt):
        """One step to where he thinks they are."""
        late = int(self.eyes * 60)
        self.seen = (list(self.seen) + [x])[-late - 7:]
        then = self.seen[max(0, len(self.seen) - 1 - late)]
        guess = then + clamp((then - self.seen[0]) * 10, -FAST, FAST) * self.eyes
        side = 1 if hoop > x else -1
        self.face = "west" if side > 0 else "east"
        if not self.since:
            step = clamp(guess + side * self.space - self.x, -self.quick * dt, self.quick * dt)
            if step * side > 0 or (self.x + step - x) * side > self.body:      # he never runs into them
                self.x = clamp(self.x + step, 64, 576)

    def blocks(self, who):
        return self.up and abs(self.x - who.x) < self.reach


class Live(Court):
    """A court in a gym, where Thor runs by himself."""
    vx = 0
    still = None                                       # where the mouse was when he used the arrow keys
    holds = False                                      # he pressed and hasn't let go yet
    ran = stuck = False                                # he has dribbled, and he has stopped and can't do it again
    fallen = 0                                         # how long the one who guards him still lies there
    easy = 1                                           # how much his throws forgive, and 2 is twice as much
    inside = True
    sounds_like = "gym"
    party = False                                      # True while everybody jumps because they won
    guests = ()                                        # who jumps with him then
    painted, windows, moves = [], [], []               # there's no harbor in here

    def way(self):
        """Which way he wants to run, from -1 to 1: the arrow keys, or toward the mouse."""
        if self.arrows[0]:
            self.still = self.mouse
            return self.arrows[0]
        if self.mouse and self.mouse != self.still:
            self.still = None
            return clamp((self.mouse[0] - self.thor.x) / 40, -1, 1)
        return 0

    def run_about(self, dt, wall=None):
        """One step of running. A guard who stands in the way slows him down."""
        thor = self.thor
        want = self.way() * FAST * (0.35 if thor.since else 1)
        if not thor.ball:
            self.ran = self.stuck = False
        elif self.stuck and not thor.since:
            if want and self.stuck is True:
                self.stuck = "told"
                self.float("You can't dribble twice", thor, "bad")
            want = 0
        self.vx += clamp(want - self.vx, -1700 * dt, 1700 * dt)
        x = clamp(thor.x + self.vx * dt, 64, 576)
        if wall and not wall.since and not thor.since:
            side = 1 if wall.x > thor.x else -1
            close = wall.body - (wall.x - x) * side
            if close > 0:
                wall.x = clamp(wall.x + side * min(close, PUSH * dt), 64, 576)
                x = min(x, max(thor.x, wall.x - wall.body)) if side > 0 else max(x, min(thor.x, wall.x + wall.body))
        thor.x = x
        if self.vx and abs(self.vx) > 20 and not thor.since:
            thor.face = "east" if self.vx > 0 else "west"
            self.ran = True

    def celebrate_with(self, guests, seconds):
        """They've won, and he can run around and jump with everybody until it's over."""
        self.guests, self.party = guests, True
        self.tell("Jump with them [space]", True)
        yield seconds
        self.party = False
        self.tell()

    def storm(self):
        """Everybody runs onto the court. They all stand behind Thor, so nobody's ever in front of him."""
        for i, name in enumerate(STORM):
            who = Actor(name, -30 - 26 * i if i % 2 else 670 + 26 * i, FLOOR - (10 if i % 4 < 2 else 28), speed=330, holds="flag-teal" if i % 3 == 0 else None)
            who.go_to(clamp(self.thor.x, 200, 440) + (i - 3.5) * 46, who.y)
            self.guests.append(who)
            for n in range(3):
                self.after(1.2 + i * 0.05 + n * 0.45, who.hop, 12)

    def walks_off(self, who):
        """The other team's player goes home, and he hangs his head."""
        side = 1 if who.x > 320 else -1
        who.guards, who.speed, who.angle = False, 95, 7 * side
        who.go_to(320 + 400 * side, who.y)

    def partying(self, dt):
        """One step of that. Every time he jumps, all of them jump."""
        self.run_about(dt)
        if chance(dt * 2):
            random.choice(self.guests).hop(14)
        if self.pushed() and not self.thor.since:
            self.thor.leap()
            self.cheer(0.4)
            self.burst("confetti", (self.thor.x, 150), 16)
            for i, who in enumerate(self.guests):
                self.after(0.06 + 0.03 * i, who.hop, 34, 0.5)

    def hands(self, hoop):
        """What his button does: a tap is a fake, and letting go up there is a shot. Gives back "leap", "fake", "shot" or None."""
        thor = self.thor
        if not self.holds:
            if self.pushed() and not thor.since:
                thor.leap()
                self.holds = True
                if thor.ball:
                    thor.face = "east" if hoop > thor.x else "west"
                    if abs(hoop - thor.x) < DUNK:
                        thor.glide(hoop - (24 if hoop > 320 else -24), FLOOR, 0.34)
                return "leap"
            return None
        if self.down and thor.since:
            return None
        self.holds = False
        if thor.ball and thor.since and thor.since < TAP and not thor._trip:
            thor.fake()
            self.stuck = self.stuck or self.ran
            return "fake"
        return "shot" if thor.ball else None

    def jump_with(self, guard, after=0.15, falls=1):
        """The one who guards him sees him go up, and jumps a moment later. falls is how often he falls for a fake."""
        if self.thor.ball and not guard.since:
            if abs(self.vx) > 60:                      # he's still running backwards, so he has to stop first
                after = max(after, guard.eyes + 0.1)
            self.after(after, self.he_jumps, guard, falls)

    def he_jumps(self, guard, falls):
        thor = self.thor
        fake = thor.faking or not thor.since
        if thor.ball and not guard.since and self.fallen <= 0 and 0 < guard.x - thor.x < guard.reach + 18 and (not fake or random.random() < falls):
            guard.leap()

    def shot(self, hoop):
        """Lets go of the ball, close to the ring as a dunk. He has to be up there for that one too."""
        thor = self.thor
        far = abs(hoop - thor.x)
        if far < 45 and thor.since < thor.rise * 0.85:
            self.float("Hold it till you're at the rim", thor, "bad")
            return self.let_go(thor, hoop, worth=2, late=-0.4)
        ball = self.let_go(thor, hoop, worth=3 if far > HOOPS[1] - THREE else 2, dunk=far < 45, easy=self.easy)
        if far < 45:
            self.shake(6, 0.3)
            self.float("Dunk!", (hoop, 90), "good")
        return ball

    def knocked(self, who, by):
        """A blocked shot flies back over everybody."""
        ball, who.ball = who.ball, None
        by.pop(1.1)
        self.sound("spike")
        self.shake(3, 0.2)
        ball.x, ball.z, ball.alpha = by.x, by.z + 80, 1
        ball.worth, ball.late, ball.who = 0, 9, who
        ball.shoot(HOOPS[ball.x > 320])
        ball.across, ball.up, ball.out = (-150 if by.face == "west" else 150), 160, True
        self.balls.append(ball)
        return ball
