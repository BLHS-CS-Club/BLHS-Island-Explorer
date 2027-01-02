"""Year 2. One on one at night. He says what he thinks Thor will do, so Thor does the other thing. After a minute it's his ball."""
import random

from court import HOOPS, THREE, Ball, Court
from minigame import Box, KeyPlate, clamp
from team import FLOOR, Player

SPOTS = 240, 300, 372, 424                             # where somebody gets the ball
NEXT = 54                                              # how far away the other one stands
WIDE = 130                                             # how wide the bar is that says how long he has
TAP = 0.17                                             # whoever lets go sooner than that only wanted to fake
THINKS = "You'll throw it.", "You'll fake it."


class OneOnOne(Court):
    title = "One on one"
    how = "It's you against one guy. He says what he thinks you'll do, so do the other thing, and score more than he does."
    controls = [("tap space", "fake a throw"), ("hold space", "jump and throw"), ("click", "to fake, hold it to jump, or hold it far right to run"), ("right", "run")]
    arrows_by = "click"
    sides = ("You", "Him")
    goals = (32, 54, 76)
    word_size = 2
    last_game = "20 WINS", "5 LOSSES"                  # the boys, in the season of 2025 and 2026

    def set_up(self):
        self.thor = Player("thor", 240, face="east", speed=350)
        self.guard = Player("red", 240 + NEXT, face="west", speed=390, guards=True)
        self.did = []                                  # what Thor did every time: True for a fake first
        self.his_plan = 0                              # how many fakes the other one does when it's his ball
        self.turns = self.hot = 0
        self.can_run = self.double = self.ran = self.faked = False
        self.sure = 0                                  # how many he got right in a row, so he doesn't need the key any more
        self.can_fake = False                          # he did it once, and from then on the clock runs
        self.seconds = self.left = None                # how long he has for this one, and how much of that is left
        self.plate = KeyPlate()
        self.back = Box(0, FLOOR + 32, WIDE + 4, 12, "#131a24", layer="air", line="#e9dcb8", alpha=0)
        self.front = Box(0, FLOOR + 33, WIDE, 8, "#ffd35a", layer="air", alpha=0, z=3)

    def play(self):
        yield from self.first_turn()
        while not self.can_fake and self.turns < 6:
            yield from self.turn()
        self.clock = 112
        while self.clock > 78:
            yield from self.turn()
        self.can_run = True
        self.news("He's getting tired", "When he jumps, run past him.", 2.8)
        yield 1
        while self.clock > 48:
            yield from self.turn()
        self.call()
        self.news("Now it's his ball", "Jump when he holds it up high.", 2.8)
        yield 1
        yield from self.his_turn()
        self.his_plan = 1
        self.news("Now he's faking too", "Stay down when he only hops.", 2.8)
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
        yield 1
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
        for n in range(3):                             # it can only miss when it slips, and then he gets it back
            self.start_turn(240, True)
            self.call("He thinks you'll fake, so throw it.", "Hold Space or the mouse button.")
            ball = yield from self.shoot_first(self.thor, worth=3)
            self.remember(False)
            yield self.until(lambda: ball.scored or ball.bounces or ball not in self.balls)
            if ball.scored:
                break
            yield self.landed(self.thor)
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
        self.pressed = self.faked = False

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
        self.sure = min(self.sure, 2) if self.turns < 6 else self.sure
        if not self.can_fake:
            self.call("He thinks you'll throw, so fake it.", "Tap Space and he'll jump. Then hold Space.")
        else:
            self.call("Do the opposite of what he says", "Tap Space to fake it, or hold it to throw.")
            self.seconds = self.left = (7.5 if self.clock > 48 else 6) + self.lost_rounds
        while True:
            yield
            if self.left is not None:
                self.left -= self.dt
                if self.left <= 0:
                    return self.lost("Too slow, he took it", expects)
            if self.can_run and self.faked and guard.since and not self.wild and self.asked_to_run():
                return (yield from self.dunk())
            if thor.since or not self.pushed():
                continue
            thor.floats = self.turns < 5               # the first times he waits up there until the button is let go
            thor.leap()
            if not expects and not self.faked:
                self.after(0.1, guard.leap)
            yield self.until(lambda: not self.down or thor.since > TAP)
            if thor.since > TAP:
                break
            thor.fake()
            if expects:
                yield 0.12
                return self.lost("He wasn't fooled", True)
            self.faked = True
        yield self.until(lambda: not self.down or thor.late > thor.hang / 2 + 0.1)
        thor.floats = False
        if not (expects or self.faked):
            guard.pop(1.1)
            return self.lost("He blocked it", self.faked)
        right = self.faked
        self.can_fake = self.can_fake or right
        self.remember(right)
        ball = self.let_go(thor, worth=3 if x < THREE else 2, easy=0.5 if self.wild else 1.4 + 0.2 * self.lost_rounds)
        self.sure += 1
        self.ease(not ball.out)
        if ball.out:
            self.float("Let go sooner" if ball.late > 0 else "Hold it longer", (thor.x, 130), "bad")
        yield 0.5

    def remember(self, faked):
        """That one is over, and he keeps it in mind."""
        self.guard.hush()
        self.left = None
        self.did.append(faked)

    def lost(self, why, faked):
        """The guard has the ball. While Thor is still learning he only takes it, and later he throws it himself."""
        self.remember(faked)
        self.thor.floats = False
        self.sure = 0
        self.ease(False)
        self.hot = 0
        self.sound("wrong")
        self.float(why, self.thor, "bad")
        ball, self.thor.ball = self.thor.ball, None
        ball.who, ball.worth = self.guard, 2
        ball.x, ball.z, ball.alpha = self.guard.x + 5, 100, 1
        ball.shoot(HOOPS[1], 0 if self.he_scores() else 0.4)
        self.balls.append(ball)
        if not self.can_fake:
            self.did.pop()                             # the same one again, until it worked once

    def he_scores(self):
        """He misses while somebody still learns it, and when he's far ahead. Then it stays a game that can be won."""
        return self.can_fake and self.theirs - self.score < 6 - 2 * min(2, self.lost_rounds)

    def asked_to_run(self):
        return self.arrows[0] > 0 or (self.mouse_down and self.mouse and self.mouse[0] > self.guard.x + 40)

    def dunk(self):
        """Right under him, and up to the ring."""
        thor = self.thor
        self.ran = True
        self.pace = 1
        self.faked = False
        if self.left is not None:
            self.remember(True)
            self.sure += 1
        yield thor.go_to(HOOPS[1] - 80, FLOOR)
        thor.high = 74
        thor.leap()
        yield thor.glide(HOOPS[1] - 24, FLOOR, 0.4)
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
        self.hopped = False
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
        self.call("Don't let him score", "Jump when he holds the ball up high.")
        self.pressed = False
        for n in range(self.his_plan + 1):
            again = True
            while again:                               # one jump that's too early costs nothing but time
                again, wait = False, self.time + 0.7 + random.random() * 0.5
                while self.time < wait:
                    yield
                    if self.jumped():
                        if self.hopped:
                            return (yield from self.past())
                        self.hopped = again = True
                        self.float("Too early", thor, "bad")
                        yield self.landed(thor)
                        break
            if n < self.his_plan:
                him.low = True
                him.leap()
                self.after(0.1, him.fake)
                while him.since:
                    yield
                    if self.jumped():
                        return (yield from self.past())
                x = yield from self.somewhere_else(x)
        him.low, him.lifts = False, True
        wait = self.time + 0.4 + 0.15 * self.lost_rounds
        while him.late < 0.1:
            yield
            if self.time > wait and not him.since:
                him.leap()
            self.jumped()
            if thor.since > thor.rise + thor.hang:     # he stays up there until the ball comes
                thor.since = thor.rise + thor.hang
        him.lifts = False
        ball = self.let_go(him, worth=2 if x >= THREE else 3, late=0 if self.he_scores() else 0.4)
        self.ease(thor.z > 15)
        if thor.z > 15:
            self.sure += 1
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
        self.sure = 0
        self.float("Too late" if thor.since else "Jump with him", him, "bad")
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

    @property
    def wild(self):
        """True for somebody who only hits the button all the time. That way nobody blocks or wins anything."""
        return len([t for t in self.pushes if t > self.time - 4]) > 3

    def jumped(self):
        """True when he jumps in this step."""
        if self.pushed() and not self.thor.since:
            if self.wild:
                self.float("Only press once", self.thor, "bad")
                return False
            self.thor.leap()
            return True
        return False

    def past(self):
        """Thor was up in the air for nothing, so the other one runs right past him."""
        him = self.guard
        self.float("That was a fake" if him.since else "Too early", self.thor, "bad")
        self.sound("wrong")
        self.sure = 0
        yield self.until(lambda: not him.since)
        him.low = False
        if not self.he_scores():
            him.leap()
            yield self.until(lambda: him.late >= 0)
            self.let_go(him, worth=2, late=0.4)
            return (yield 1)
        yield him.go_to(HOOPS[1] - 70, FLOOR)
        him.leap()
        yield him.glide(HOOPS[1] - 24, FLOOR, 0.4)
        self.let_go(him, worth=2, dunk=True)
        yield 0.5

    # ---- what happens in every step

    def move(self, dt):
        thor, guard = self.thor, self.guard
        ready = self.can_run and thor.ball and guard.guards and guard.since and not thor.since
        self.pace = 0.35 if ready and not self.ran else 1      # the first time there's a lot of time to see it
        if thor.since and guard.bubble:
            guard.hush()                               # what he thought would hide the ball now
        thor.show(dt)
        guard.show(dt)
        self.show_key(ready)
        self.show_bar()

    def tell(self, tip=None, now=False):
        """The key hangs over his head here, so there's no sign down at his feet."""

    def show_key(self, ready):
        """The key he needs next, right over his head. Once he knows it, it only comes when he does nothing for three seconds."""
        thor, guard, plate = self.thor, self.guard, self.plate
        plate.x, plate.y = clamp(thor.x + (34 if guard.ball else -16), 60, 580), max(60, (164 if thor.z else 178) - thor.z)
        slow = self.left is not None and self.seconds - self.left > 3
        helps = self.sure < 3 or slow
        if guard.ball:
            real = guard.lifts and not thor.since
            return plate.show("space", "Jump", now=real) if real or self.sure < 3 and not thor.since else plate.show()
        if self.blown or not thor.ball or not (guard.bubble or self.faked or thor.since):
            return plate.show()
        if thor.since > TAP and not thor.faking:
            high = thor.late > -0.1
            return plate.show("space", "Let go", now=high) if helps else plate.show()
        if ready:
            return plate.show("right", "Run")
        if not helps or thor.since:
            return plate.show()
        if self.faked or guard.bubble[0] == THINKS[True]:
            return plate.show("space", "Hold")
        plate.show("space", "Tap")

    def show_bar(self):
        """How long he still has, under both of them."""
        left = self.left
        self.back.alpha = self.front.alpha = 0 if left is None or left <= 0 else 1
        if self.front.alpha:
            part = left / self.seconds
            self.back.x = (self.thor.x + self.guard.x) / 2
            self.front.wide = max(1, WIDE * part)
            self.front.x = self.back.x - WIDE / 2 + self.front.wide / 2
            self.front.color = "#ffd35a" if part > 0.35 else "#ff7a5c"

    def basket(self, ball):
        worth = ball.worth * (2 if self.double else 1)
        if ball.who is self.guard:
            self.theirs += worth
            return self.float("+%d for him" % worth, (HOOPS[1], 140), "bad")
        self.score += worth
        self.hot += 1
        self.sound("right")
        self.float("+%d" % worth, (HOOPS[1], 140), "good")
        self.burst("stars", (HOOPS[1], 140))
        if self.hot > 2:
            self.cheer(0.3)
