"""The ten ends of games in year 3: who they're against, what he has to do, and the ones that need more than running and shooting."""
import random

from court import HOOPS, Ball
from live import Live
from minigame import clamp
from team import FLOOR

# who it's against and who guards him, our points and theirs, what he has to do, and where the two start. he reads what in big
# letters, and the clock only runs when he does. again is what helps next time.
# wear is the theme night: what everybody has on, what it's called, and what's true about it
ENDINGS = [
    dict(team="Curtis", who="gray", us=51, them=52, what="Nobody's on you. Run to the hoop and jump.", x=170, guard=84, tip="Run [right]", quick=180,
         again="Run all the way to the hoop before you jump."),
    dict(team="South Kitsap", who="red", us=60, them=60, what="Run to the cross, catch the ball and shoot right away.", x=230, guard=130, eyes=0.3, quick=125, spot=420, left=1.8, tip="Run to the cross", catch=True,
         again="Get to the cross first, then hold it till you're at the top.",
         wear=("white", "Whiteout", None)),
    dict(team="Puyallup", who="gray-b", us=44, them=46, what="You need a three. Run to the cross, stop there and shoot the ball.", x=90, guard=176, eyes=0.4, spot=276, tip="Run [right]",
         again="Stop at the cross and shoot the ball before he's back.",
         wear=("pink", "Pink Out", None)),
    dict(team="Olympia", who="gray-c", us=57, them=58, what="Two free throws, and you need both of them.", x=434, guard=330, free=2, tip="Hold [space]",
         again="Let go when you're all the way up.",
         wear=("neon", "Neon Night", None)),
    dict(team="Graham-Kapowsin", who="gray", us=38, them=39, what="Tap to fake. When he jumps, run right under him.", x=300, guard=352, eyes=0.05, tip="Tap [space]", under=True,
         again="Just tap it, and run while he's in the air.",
         wear=("dark", "Lights Out", None)),
    dict(team="Spanaway Lake", who="gray-b", us=48, them=49, what="If it doesn't go in, get up there and put it back.", x=250, guard=392, friend=340, putback=True, tip="Run to the hoop",
         again="Wait till it comes off the rim, then jump."),
    dict(team="Bethel", who="gray", us=45, them=46, what="They're just running out the clock. Take it when the ball's on your side.", x=150, guard=330, left=6, steal=True, tip="Run [right]",
         again="Wait till he turns around, then take it.",
         wear=("dark", "Blackout", None)),
    dict(team="Yelm", who="gray-b", us=53, them=54, what="You're not getting through. Pass it to her when she's open.", x=210, guard=262, friend=420, other=384, left=6, mate=True, tip="Pass [space]",
         again="Wait till she calls for it, then pass right away."),
    dict(team="Rogers", who="gray-c", us=55, them=57, what="One second left, and you're way back here. Just throw it.", x=112, guard=250, left=1, tip="Hold [space]", heave=True,
         wear=("white", "Everybody's standing", None),
         again="Let go at the top, same as always."),
    # this one is real: January 8, 2026, at home, and their last shot was too short
    dict(team="Sumner", who="purple", us=50, them=47, what="They need a three. Stay close, and only jump when he really does.", x=330, guard=530, eyes=0.1, theirs=True, tip="Stay close to him",
         again="Stay right on him, and jump when he does.",
         wear=("home", "Sumner's here", "Both sides are full tonight.")),
]


class Endings(Live):
    """What's special about some of them. four_seconds.py goes through all of them."""

    def throw_in(self, x):
        """Somebody throws it from the other end, and he has to be where it comes down."""
        ball = Ball(60, 60)
        self.catching = True
        ball.toss(x, FLOOR + 1, 1.5, 150)
        yield self.until(lambda: ball.near(self.thor, 34) and ball.z < 90, 1.5)
        self.catching = False
        if ball.near(self.thor, 34):
            ball.stop()
            self.sound("catch")
            self.thor.take(ball)
        else:
            ball.worth, ball.late, ball.who = 0, 9, None
            ball.hoop, ball.across, ball.up, ball.flying = HOOPS[1], 120, 160, True
            self.balls.append(ball)

    def free_throws(self):
        """Nobody's in his way, and it gets very quiet."""
        thor = self.thor
        for n in range(2):
            thor.take(Ball(thor.x, 24))
            thor.face = "east"
            self.pressed = False
            yield self.until(self.pushed)
            self.write()
            thor.leap()
            yield self.until(lambda: not self.down or not thor.since)
            if not thor.since:
                self.float("You landed with it", thor, "bad")
                return self.lose_it()
            ball = self.let_go(thor, worth=1)
            yield self.until(lambda: ball.scored or ball.bounces)
            if not ball.scored:
                return
            yield 0.5

    def putting_back(self):
        """The ball comes off the ring and goes up again, and Thor has to be up there with it."""
        thor, ball = self.thor, self.balls[0] if self.balls else None
        if not ball or ball.who is thor:
            return
        if not self.bounced and ball.up < 0 and ball.x > HOOPS[1] - 24:
            self.bounced = ball.touched = True
            ball.across, ball.up = -34, 175
            self.sound("rim")
            self.tell("[space]", True)
        if not self.bounced and thor.since and thor.x > HOOPS[1] - 90 and ball.up < 60:
            self.balls.remove(ball)                    # that's another real rule: nobody touches a ball that's over the ring
            ball.remove()
            self.float("Too early", thor, "bad")
            return
        if self.bounced and thor.since and abs(ball.x - thor.x) < 62 and thor.z + 104 > ball.z > 60:
            self.balls.remove(ball)
            thor.take(ball)
            thor.stop()
            self.shot_from(HOOPS[1])

    def shot_from(self, hoop):
        """Right back in with it."""
        self.thor.x = hoop - 28
        self.let_go(self.thor, hoop, worth=2, dunk=True)
        self.shake(6, 0.3)

    def steal(self, dt):
        """They're ahead and wait for the horn. He keeps turning around, and the ball can only be taken when it's on Thor's side."""
        thor, him = self.thor, self.guard
        self.turn -= dt
        if self.turn < 0:
            him.face = "east" if him.face == "west" else "west"
            self.turn, self.turns = 0.8 if him.face == "east" else 1.1 + 0.4 * self.help, self.turns + 1
        him.x += (24 if him.face == "east" else -24) * dt
        if not self.pushed():
            return
        if him.x - thor.x > 72:
            self.float("Get closer", thor, "bad")
        elif him.face == "east":
            self.fouls += 1
            him.wiggle()
            self.sound("wrong")
            self.float("Wait for the ball" if self.fouls < 2 else "That's a foul", thor, "bad")
            self.missed = self.fouls > 1
        else:
            ball, him.ball = him.ball, None
            thor.take(ball)
            thor.pop(1.1)
            him.wiggle()
            self.sound("catch")
            self.float("You got it!", thor, "good")
            self.tell("Run to the hoop", True)

    def pass_on(self, dt):
        """Somebody's in front of Thor, and somebody else stays next to her. Now and then she gets away from him, and then she calls."""
        thor, her, other = self.thor, self.friend, self.other
        self.turn -= dt
        if self.turn < 0:
            self.free, self.turns = not self.free, self.turns + 1
            if self.free:
                her.go_to(her.x + (88 if her.x < 440 else -88), her.y)
                her.say("Here!", 1.2 + 0.4 * self.help, big=True)
                self.turn = 1.3 + 0.4 * self.help
            else:
                self.turn = random.uniform(0.7, 1.1)
        if not self.free:
            other.x += clamp(her.x - 34 - other.x, -260 * dt, 260 * dt)
        if not her._trip:
            her.face = "west"                          # she looks at him
        if abs(self.vx) < 20:
            thor.face = "east"
        if self.pushed():
            ball, thor.ball = thor.ball, None
            to, self.passing = her if self.free else other, True
            self.sound("whoosh")
            ball.x, ball.z, ball.alpha = thor.x + 20, 50, 1
            ball.toss(her.x if self.free else other.x, FLOOR + 1, 0.3, 24, 40)
            self.after(0.3, self.caught, to, ball)

    def caught(self, who, ball):
        """She shoots right away, but when he gets it that's it."""
        if not self.live:
            return ball.remove()
        self.sound("catch")
        who.stop()
        who.take(ball)
        if who is self.other:
            self.float("She wasn't open", who, "bad")
            self.missed = True
            return
        who.say(None)
        who.face = "east"
        who.leap()

    def last_shot(self, dt):
        """Sumner has the ball. He runs, fakes and shoots, and it only falls short when Thor is up there with him."""
        thor, him = self.thor, self.guard
        if not him.ball:
            return
        if thor.since and not him.real and not self.fell:
            self.fell = True
            self.float("That was a fake" if him.since else "Too early", thor, "bad")
        if him.since:
            if him.late > 0.1 and not him.faking:
                near = thor.since and abs(thor.x - him.x) < 84 and not self.fell
                ball = self.let_go(him, HOOPS[0], 3, late=0)
                if near:
                    ball.shoot(HOOPS[0], 0.32)
                    self.float("Short!", him)
                self.pace = 0.65
        elif self.fell:                                # Thor has jumped at nothing, so there's nobody in his way
            him.leap()
        elif self.path and not 0 < him.x - thor.x < 37:
            step = clamp(self.path[0] - him.x, -175 * dt, 175 * dt)
            him.x += step
            him.face = "west"
            if abs(self.path[0] - him.x) < 2:
                self.path.pop(0)
        elif self.wait > 0:
            self.wait -= dt
        elif self.fakes:
            self.fakes -= 1
            self.wait = 0.4
            him.leap()
            self.after(0.1, him.fake)
        else:
            him.leap()
