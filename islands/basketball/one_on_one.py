"""Year 2. One on one at night. He says what he thinks Thor will do, so Thor does the other thing. After a minute it's his ball."""
import random

from court import HOOPS, THREE, Ball, Court
from minigame import Key, clamp
from team import FLOOR, Player

SPOTS = 240, 300, 372, 424                             # where somebody gets the ball
NEXT = 54                                              # how far away the other one stands
TAP = 0.17                                             # whoever lets go sooner than that only wanted to fake
THINKS = "You're just going to jump.", "You're going to fake first."


class OneOnOne(Court):
    title = "One on one"
    how = "It's you against one guy. He says what he thinks you'll do, so do the other thing, and score more than he does."
    controls = [("tap space", "fake"), ("hold space", "jump"), ("click", "does the same")]
    sides = ("You", "Him")
    goals = (22, 42, 70)
    last_game = "20 WINS", "5 LOSSES"                  # the boys, in the season of 2025 and 2026

    def set_up(self):
        self.thor = Player("thor", 240, face="east", speed=350)
        self.guard = Player("red", 240 + NEXT, face="west", speed=390, guards=True)
        self.did = []                                  # what Thor did every time: True for a fake first
        self.his_plan = 0                              # how many fakes the other one does when it's his ball
        self.turns = self.hot = 0
        self.can_run = self.double = self.ran = False
        self.arrow = Key("right", 0, FLOOR + 30, alpha=0)

    def play(self):
        yield from self.first_turn()
        self.clock = 112
        while self.clock > 78:
            yield from self.turn()
        self.can_run = True
        self.news("He's getting tired", "When he jumps, run right under him.")
        yield 1
        while self.clock > 48:
            yield from self.turn()
        self.call()
        self.news("Now it's his ball", "Jump when he jumps.")
        yield 1
        yield from self.his_turn()
        self.his_plan = 1
        self.news("Now he's faking too", "If it's just a little hop, stay down.", 2.8)
        yield 1
        while self.clock > 20:
            yield from self.his_turn()
        self.double = True
        self.news("Twenty seconds left", "Everything counts double now.", 1.8)
        while self.clock > 0:
            yield from self.turn() if self.turns % 2 else self.his_turn()
        yield self.until(lambda: not self.balls or self.balls[-1].touched, 2)
        yield 0.6
        yield from self.good_game()
        self.finish("That's the game", "You beat him %d to %d." % (self.score, self.theirs) if self.score > self.theirs else "He got %d." % self.theirs)

    def good_game(self):
        """They walk up to each other and slap hands."""
        thor, him = self.thor, self.guard
        self.call()
        self.tell()
        self.write()
        him.guards = False
        yield self.landed(thor, him)
        thor.speed = him.speed = 190
        middle, side = clamp((thor.x + him.x) / 2, 280, 400), 20 if thor.x < him.x else -20
        thor.go_to(middle - side, FLOOR)
        yield him.go_to(middle + side, FLOOR)
        yield self.until(lambda: not thor._trip, 2)
        thor.face, him.face = ("east", "west") if side > 0 else ("west", "east")
        yield 0.2
        thor.high, him.high = 10, 20                   # he's shorter, so he has to jump higher
        for who in thor, him:
            who.rise, who.hang, who.fall = 0.18, 0.3, 0.2
            who.leap()
            who.threw = who.since                      # one arm goes up, like after a shot
        yield 0.2
        self.sound("catch")
        self.burst("stars", (middle, FLOOR - 98), 6)
        yield self.landed(thor, him)
        him.say("Good game.", None, big=True)
        yield 1.4
        him.hush()

    def demo(self):
        yield self.until(lambda: self.thor.ball and self.guard.bubble)
        yield 0.5
        yield self.tap("space")
        yield 0.5
        yield self.hold("space", self.thor.rise + 0.15)

    # ---- Thor has the ball

    @property
    def expects(self):
        """True when he thinks there's a fake coming: what Thor did after a time like the last one, or else the same thing again."""
        last = self.did[-1]
        for was, then in list(zip(self.did, self.did[1:]))[::-1]:
            if was == last:
                return then
        return last

    def first_turn(self):
        """He waits for a fake, so shooting works. The next time he waits for that."""
        self.start_turn(240, True)
        self.call("Hold Space, or hold the mouse button.", "He thinks you'll fake, so don't.")
        ball = yield from self.shoot_first(self.thor, worth=3)
        self.remember(False)
        yield self.until(lambda: ball.scored)
        yield 0.5

    def start_turn(self, x, expects):
        thor, guard = self.thor, self.guard
        self.turns += 1
        guard.guards, guard.high = True, Player.high
        guard.rise, guard.hang, guard.fall = (0.36, 0.55, 0.3) if self.can_run else (0.26, 0.3, 0.26)      # he comes down slower when he's tired
        thor.face, guard.face = "east", "west"
        self.one_ball()
        thor.take(Ball(x, 24))
        self.take_down()
        guard.say(THINKS[expects], None, big=True)
        guard.bar = 1
        self.pressed = False

    def turn(self):
        """One time that Thor has the ball. He says what he's waiting for, and only the other thing works."""
        thor, guard = self.thor, self.guard
        yield self.landed(thor, guard)
        x = random.choice([s for s in SPOTS if abs(s - thor.x) > 40])
        guard.go_to(x + NEXT, FLOOR)
        yield thor.go_to(x, FLOOR)
        yield self.until(lambda: not guard._trip and not guard.since and not thor.since and not self.reads, 2)
        expects = self.expects
        self.start_turn(x, expects)
        self.tell("Hold [space]" if expects else "Tap [space]", now=self.turns == 2)
        if self.turns == 2:
            self.call("Now he knows that one.", "Tap Space and he'll jump. Then hold it and let go.")
        elif self.turns > 2:
            self.call("Do the opposite of what he says", "Tap Space to fake, or hold it to jump.")
        faked = False
        while True:
            yield
            guard.bar -= self.dt / (12 if self.turns == 2 else 4.5)
            if guard.bar <= 0:
                return self.lost("Too slow, he took it", expects)
            if self.can_run and faked and guard.since and self.asked_to_run():
                return (yield from self.dunk())
            if thor.since or not self.pushed():
                continue
            thor.leap()
            if not expects and not faked:
                self.after(0.1, guard.leap)
            yield self.until(lambda: not self.down or thor.since > TAP)
            if thor.since > TAP:
                break
            thor.fake()
            if expects or faked:
                yield 0.12
                return self.lost("He saw that coming" if not faked else "Too late, he's back down", True)
            faked = True
            self.tell("Now hold [space]" if not self.can_run else "Run [right]", now=self.turns == 2)
        yield self.until(lambda: not self.down or not thor.since)
        if not thor.since:
            return self.lost("You landed with it", faked)
        if guard.up or not (expects or faked):
            guard.pop(1.1)
            return self.lost("He blocked it" if self.turns > 2 else "He knew that was coming", faked)
        self.remember(faked)
        ball = self.let_go(thor, worth=3 if x < THREE else 2)
        self.ease(not ball.out)
        if ball.out:
            self.float("Too early" if ball.late < 0 else "Too late", (thor.x, 130), "bad")
        yield 0.5

    def remember(self, faked):
        """That one is over, and he keeps it in mind."""
        self.guard.hush()
        self.guard.bar = None
        self.tell()
        self.did.append(faked)

    def lost(self, why, faked):
        """The guard has the ball, and he never misses."""
        self.remember(faked)
        self.ease(False)
        self.hot = 0
        self.call()
        self.sound("wrong")
        self.float(why, self.thor, "bad")
        ball, self.thor.ball = self.thor.ball, None
        ball.who, ball.worth = self.guard, 2
        ball.x, ball.z, ball.alpha = self.guard.x + 5, 100, 1
        ball.shoot(HOOPS[1])
        self.balls.append(ball)

    def asked_to_run(self):
        return self.arrows[0] > 0 or (self.mouse_down and self.mouse and self.mouse[0] > self.guard.x + 40)

    def dunk(self):
        """Right under him, and up to the ring."""
        thor = self.thor
        self.ran = True
        self.pace = 1
        yield thor.go_to(HOOPS[1] - 80, FLOOR)
        thor.high = 74
        thor.leap()
        yield thor.glide(HOOPS[1] - 24, FLOOR, 0.4)
        if self.guard.bar is not None:
            self.remember(True)
        thor.high = Player.high
        self.let_go(thor, worth=2, dunk=True)
        self.shake(6, 0.3)
        self.float("Dunk!", (HOOPS[1], 90), "good")
        yield 0.4

    # ---- he has the ball

    def his_turn(self):
        """Thor stands in his way. If he jumps when there's nothing to jump at, he gets run past. What works for him he does again."""
        thor, him = self.thor, self.guard
        self.turns += 1
        yield self.landed(thor, him)
        him.guards, him.high = False, 58
        him.rise, him.hang, him.fall = 0.5 + 0.12 * self.help, 0.3, 0.3
        x = random.choice([s for s in SPOTS if abs(s - him.x) > 40])
        thor.go_to(x + NEXT, FLOOR)
        yield him.go_to(x, FLOOR)
        yield self.until(lambda: not thor._trip and not thor.since and not self.reads, 2)
        thor.face, him.face = "west", "east"
        self.one_ball()
        him.take(Ball(x, 24))
        self.tell("Hold [space] when he jumps")
        self.call("Don't let him score", "Jump when he jumps.")
        self.pressed = False
        for n in range(self.his_plan + 1):
            wait = self.time + 0.4 + random.random() * 0.5
            while self.time < wait:
                yield
                if self.jumped():
                    return (yield from self.past())
            him.leap()
            if n < self.his_plan:
                self.after(0.1, him.fake)
                while him.since:
                    yield
                    if self.jumped():
                        return (yield from self.past())
                x = yield from self.somewhere_else(x)
        while him.late < 0.1:
            yield
            self.jumped()
        ball = self.let_go(him, worth=2 if x >= THREE else 3, late=0)
        self.ease(thor.z > 15)
        if thor.z > 15:
            self.his_plan = (self.his_plan + 1) % 3
            self.balls.remove(ball)
            thor.pop(1.1)
            self.sound("spike")
            self.shake(3, 0.2)
            self.float("Blocked!", thor, "good")
            self.cheer(0.4)
            yield self.until(lambda: not thor.since)
            thor.take(ball)
            thor.face = "east"
            return (yield from self.dunk())
        self.float("He was wide open", him, "bad")
        yield self.until(lambda: not ball.flying or ball.touched, 1)

    def somewhere_else(self, x):
        """After a fake he runs off with it, and Thor stays with him."""
        thor, him = self.thor, self.guard
        x = random.choice([s for s in SPOTS if 40 < abs(s - x) < 140])
        thor.go_to(x + NEXT, FLOOR)
        yield him.go_to(x, FLOOR)
        yield self.until(lambda: not thor._trip, 1)
        thor.face, him.face = "west", "east"
        self.pressed = False
        return x

    def jumped(self):
        """True when he jumps in this step."""
        if self.pushed() and not self.thor.since:
            self.thor.leap()
            return True
        return False

    def past(self):
        """Thor was up in the air for nothing, so the other one runs right past him."""
        him = self.guard
        self.float("That was a fake" if him.since else "Too early", self.thor, "bad")
        self.sound("wrong")
        yield self.until(lambda: not him.since)
        yield him.go_to(HOOPS[1] - 70, FLOOR)
        him.leap()
        yield him.glide(HOOPS[1] - 24, FLOOR, 0.4)
        self.let_go(him, worth=2, dunk=True)
        yield 0.5

    # ---- what happens in every step

    def move(self, dt):
        thor, guard = self.thor, self.guard
        ready = self.can_run and thor.ball and guard.guards and guard.since and not thor.since
        self.arrow.x, self.arrow.alpha = guard.x + 50, 1 if ready else 0
        self.pace = 0.35 if ready and not self.ran else 1      # the first time there's a lot of time to see it
        if thor.since and guard.bubble:
            guard.hush()                               # what he thought would hide the ball now
        thor.show(dt)
        guard.show(dt)

    def basket(self, ball):
        worth = ball.worth * (2 if self.double else 1)
        if ball.who is self.guard:
            self.theirs += worth
            return self.float("+%d for him" % worth, (HOOPS[1], 140), "bad")
        self.call()
        self.score += worth
        self.hot += 1
        self.sound("right")
        self.float("+%d" % worth, (HOOPS[1], 140), "good")
        self.burst("stars", (HOOPS[1], 140))
        if self.hot > 2:
            self.cheer(0.3)
