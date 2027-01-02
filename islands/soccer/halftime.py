"""Soccer, the second year. Halftime at the harbor: Thor is the dinosaur, the little kids in yellow hang on to his tail, and every one of them makes the next goal worth more."""
import math
import random

from minigame import Actor, Ball, KeyPlate, Line, Words, clamp, distance, pictures

from pitch import Soccer

# measured on the painting (places12.py): where the grass is, the deck of the ship and the lanterns
LEFT, RIGHT, UP, DOWN, MOUTH = 44, 596, 186, 282, 232
AREA = 100, UP, 540, DOWN                                # how far the dinosaur gets, and his face never ends up behind a goal
DECK = 114
LAMPS = (124, 226, 328, 430, 532)
KIDS = 8                                                # so many different ones there are, each of them in yellow and in teal
pictures("kids.png", 50, 54, " ".join("%s_%d_%d" % (team, k, i) for k in range(KIDS) for team in ("yellow", "teal") for i in range(10)), whole=True)
pictures("fans.png", 96, 78, " ".join("fans_%d" % i for i in range(10)), whole=True)
pictures("dino_walks.png", 100, 92, " ".join("dino_%d" % i for i in range(9)), whole=True)
YAY = ["Rawr!", "Wheee!", "Faster!", "Got the tail!", "Me too!", "Is he real?", "Hold on!"]
HA = ["Mine!", "Thanks!", "Ha!", "Too slow!"]


def worth(n):
    """What a goal is worth with n kids on his tail: 1, 2, 4, 7, 11, 16, 22, 29, and from then on one more for each."""
    return n * (n + 1) // 2 + 1 if n < 8 else 22 + n


class Kid(Actor):
    """A little kid with eight steps. The picture looks to the right, so to the left it's turned over."""

    def __init__(self, team, x, y, n, does="roams"):
        Actor.__init__(self, "%s_%d_0" % (team, n % KIDS), x, y)
        self.team, self.n, self.does, self.till, self.far, self.was = team, n % KIDS, does, 0, 0, (x, y)
        self.gx, self.gy, self.fast, self.rolls, self.pulls = x, y, random.uniform(0.9, 1.1), 0, 0

    def steps(self, runs=False):
        x, y = self.x - self.was[0], self.y - self.was[1]
        far = math.sqrt(x * x + y * y)
        self.was = self.x, self.y
        self.far = self.far + far if far > 0.15 or runs else 0
        if runs:
            self.far += 2.4
        if abs(x) > 0.25:
            self.flip = x < 0
        self.picture = "%s_%d_%d" % (self.team, self.n, 1 + int(self.far / 6) % 8 if self.far else 0)


class Halftime(Soccer):
    title = "Halftime"
    how = "You're the dinosaur. Run past the kids in yellow and they hang on to your tail. Then kick the ball in. Every kid makes the goal worth more."
    controls = [("arrows", "run"), ("space", "kick"), ("mouse", "run there, click to kick")]
    arrows_by = "mouse"
    goals = (80, 250, 460)
    school = "At some halftimes big kids in costumes really do play against little kids from the town's soccer club."
    backs = [("harbor", -42, 0)]
    sounds_like = "kids"

    def start(self):
        self.fans = [Actor("fans_%d" % i, 29 + 66 * i, DECK, shadow=False, home=DECK) for i in range(10)]
        Actor("railing", 320, DECK + 1, shadow=False)
        self.goal_of = {}
        for side, x in ((-1, 36), (1, 604)):
            g = self.goal_of[side] = Actor("small_goal", x, 244, flip=side > 0, shadow=False)
            g.goalie = Kid("teal", x - 6 * side, 238, 2 if side > 0 else 5, "goalie")
            g.goalie.flip = side > 0
        self.lamps = [Actor("paper_lantern", x, 6, joint="top", swings=5, shadow=False, layer="air") for x in LAMPS]
        for x in (4, 636):
            Actor("lantern_post", x, 322, shadow=False, flip=x < 320)
        # it stands there from the beginning, and one day it tips over
        self.bag = Actor("ball_bag", 178, 324, shadow=False)
        # the start sign hangs in front of the right goal, so behind the sign he plays to the left
        x, self.way = (396, -1) if self._acting else (130, 1)
        self.dino = Actor("dino_0", x, MOUTH, wide=30, far=0, flip=self.way < 0)
        self.side, self.tail, self.spots = self.way, [], [(x - 3 * i * self.way, MOUTH) for i in range(300)]
        self.kids, self.teal, self.balls, self.lead = [], [], [], 30
        self.number = Words("", 0, 0, 2, "#ffe27a", plate=True, layer="air")
        self.chicken, self.line_of, self.quiet, self.keeps, self.flying = None, [], 0, False, None
        # in the middle, or the growl hangs in front of the dinosaur's face
        self.speakers = [Actor(None, 320, 150, shadow=False)]
        self.tip = KeyPlate("right", "Run", self.dino, 0, 121)
        self.help = min(1, 0.35 * self.lost_rounds)
        self.new_ball(x + 36 * self.way, MOUTH).who = self.dino
        self.grabs(self.kid("yellow", x - 40 * self.way, MOUTH), False)

    def kid(self, team, x, y, does="roams"):
        k = Kid(team, x, y, len(self.kids) + len(self.teal), does)
        (self.kids if team == "yellow" else self.teal).append(k)
        return k

    def new_ball(self, x, y):
        b = Ball("soccer_ball", x, y, gravity=420, springy=0.45, who=None, late=0, extra=False)
        self.balls.append(b)
        return b

    # ---- what happens at halftime

    def play(self):
        self.call("Kick the ball into that goal!")
        self.point(self.goal_of[self.side])
        g = self.goal_of[self.side].goalie
        # who still hasn't got it after a while plays anyway, and the keys stay there
        yield self.until(lambda: self.made or self.there()[2], 45)
        # now he's there, so the bubble can take the arrow's place
        if not self.made:
            g.say("Look, a butterfly.", 1.5)
        yield self.until(lambda: self.made, max(1, 45 - self.time))
        self.started, self.clock = True, 84
        for i in range(6):
            self.comes_in("yellow", 150 + 62 * i, random.randint(UP + 6, DOWN - 8))
        yield 1.2
        self.news("Run past the kids in yellow!", 3)
        yield self.until(lambda: self.before(70))
        for x in (300, 420)[:1 if self.lost_rounds else 2]:
            self.comes_in("teal", x, 200)
        self.news("Kids in teal take the ball. Turn away!", 4)
        yield self.until(lambda: self.before(56))
        yield from self.a_chicken()
        yield self.until(lambda: self.before(34))
        yield from self.the_bag()
        yield self.until(lambda: self.before(16))
        yield from self.the_whole_club()

    started = False
    made = 0

    def comes_in(self, team, x, y):
        """Over the railing and down onto the grass."""
        k = self.kid(team, x, DECK + 40, "flies")
        k.z = 60
        k.toss(x, y, 0.6, 30)
        self.after(0.62, self.lands, k)
        self.sound("whoosh")
        return k

    def lands(self, k):
        if k.does == "flies":
            k.does, k.angle, k.z = "roams" if k.team == "yellow" else "hunts", 0, 0
            k.gx, k.gy = k.x, k.y

    def line(self):
        """The one thing to do right now, and how many points are missing."""
        if self.over or self.ends or not self.started:
            return
        n = len([g for g in self.goals if self.score >= g])
        if self.owns(self.dino):
            what = "Kick all of them in!" if self.keeps else "Now kick it in over there!" if len(self.tail) > 2 else "Get kids in yellow on your tail"
        elif [k for k in self.teal if k.does == "has"] and not self.keeps:
            what = "They have the ball! Run into them"
        else:
            what = "Get a ball!" if self.keeps else "Get the ball!"
        if what != self.what:
            # only when it's still true a moment later, or the line jumps back and forth
            self.what, self.since = what, self.time
        if self.time > self.since + 0.3 or not self.now[0]:
            self.job(what, "%d points" % self.score if n > 2 else "%d of %d points" % (self.score, self.goals[n]))

    what, since = None, 0

    def keys(self):
        """The key he needs next, at his feet."""
        d, mine = self.dino, self.owns(self.dino)
        if self.mouse_moved:
            self.by_mouse = True
        elif self.arrows[0] or self.arrows[1]:
            self.by_mouse = False
        # the pointer is at his feet, so with the mouse it hangs behind him
        self.tip.aside = (-96 * self.way, 60) if self.by_mouse else (0, 121)
        if self.moved < 30 and not self.made:
            return self.tip.show("right" if self.side > 0 else "left", "Run")
        if mine and self.there()[2] and self.fell < self.time:
            # after a few goals it's pale, and when he waits too long it's back
            self.waited += self.dt_now
            return self.tip.show("click" if self.by_mouse else "space", "Kick", now=self.made < 4 or self.waited > 1.5)
        self.waited = 0
        self.tip.show()

    moved = waited = dt_now = fell = 0

    def a_chicken(self):
        """Somebody in a chicken costume who can't see where he's going, with five kids of his own."""
        if self.lost_rounds < 2:
            self.comes_in("teal", 360, 260)
        self.news("Run through the chicken's kids!", 4)
        c = self.chicken = Actor("chicken", -30, 210, wide=26)
        c.spots = [(-30 - 3 * i, 210) for i in range(120)]
        self.line_of = [self.kid("yellow", -60 - 20 * i, 210, "follows") for i in range(5)]
        for i in range(8):
            x, y = (520, random.randint(UP + 6, DOWN - 4)) if i % 2 == 0 else (110, random.randint(UP + 6, DOWN - 4))
            trip = c.glide(x, y, abs(x - c.x) / 150)
            c.flip = x < c.x
            yield self.until(lambda: trip.over or self.ends)
            if self.ends:
                break
            c.angle = 70 if i % 2 == 0 else -70
            self.sound("knock")
            c.say(random.choice(["Which way is it?", "I can't see anything.", "Sorry!", "Was that a kid?"]), 1.3)
            yield 0.7
            c.angle = 0
            if self.before(20):
                break
        c.flip = False
        for k in list(self.line_of):
            k.does = "roams"
        self.line_of = []
        yield c.glide(690, 230, 1.6)
        self.chicken = None
        c.remove()

    def the_bag(self):
        """The bag tips over, every ball counts, and nobody lets go any more."""
        self.whistle()
        self.keeps = True
        bag = self.bag
        for i in range(12):
            bag.angle = (4 + i) * (1 if i % 2 else -1)
            yield 0.05
        bag.turn(78, 0.25)
        yield 0.25
        bag.thump(5)
        self.point()
        self.news("Kick all of them in, both goals count!", 4)
        for i in range(8):
            b = self.new_ball(200, 296)
            b.extra = True
            b.send(150 + 52 * i + random.randint(-14, 14), random.randint(UP + 4, DOWN - 4), 0.5 + 0.06 * i)
            self.sound("ball")
            yield 0.09

    def the_whole_club(self):
        """The rest of them were waiting on the ship."""
        self.whistle(2)
        self.news("Here comes the whole club!", 3)
        self.shake(5, 0.6)
        for i in range(12):
            self.comes_in("yellow", 60 + 46 * i, random.randint(UP + 4, DOWN - 4))
            yield 0.09
        self.comes_in("teal", 200, 270)

    # ---- the tail

    def grabs(self, k, loud=True):
        """One more hangs on, and a goal is worth more."""
        k.does, k.angle, k.z, k.bubble = "hangs", 0, 0, None
        k.stop()
        self.tail.append(k)
        n = len(self.tail)
        self.number.text = "+%d" % worth(n)
        if loud:
            self.number.pop(1.3)
            k.pop(1.2)
            self.sound("cloth")
            # once he's on the tail, or the bubble hangs in front of the number
            self.after(0.4, self.shouts, k, random.choice(YAY))

    def let_go(self, falls=True, stay=0):
        """They let go and roll over the grass. The first few can stay."""
        for i, k in enumerate(self.tail[stay:]):
            if falls:
                self.tumbles(k)
            else:
                k.does, k.till = "cheers", self.time + 1.2 + 0.05 * i
        self.tail = self.tail[:stay]
        self.number.text = "+%d" % worth(stay)

    def tumbles(self, k, far=46):
        k.does, k.rolls = "flies", random.choice([-1, 1])
        k.toss(clamp(k.x + random.randint(-far, far), 70, 570), clamp(k.y + random.randint(-26, 26), UP, DOWN), 0.45, 26)
        self.after(0.47, self.sits, k)

    def sits(self, k):
        if k.does == "flies":
            k.does, k.angle, k.till, k.z = "sits", 80 * k.rolls, self.time + random.uniform(0.6, 1), 0

    def free_grass(self, far):
        """Where the dinosaur was so many pixels ago."""
        return self.spots[min(len(self.spots) - 1, int(far / 3))]

    def swings(self, dt):
        """Everybody on the tail goes where he went, a little to the side of it, like a rope."""
        for i, k in enumerate(self.tail):
            x, y = self.free_grass(38 + 21 * i)
            y += 4 * math.sin(self.time * 9 - i * 0.9)
            k.x, k.y = k.x + (x - k.x) * min(1, 16 * dt), k.y + (y - k.y) * min(1, 16 * dt)
            k.z = 3 + 3 * math.sin(self.time * 11 + i * 1.7)
            k.steps(True)

    def shouts(self, k, text):
        """One of them at a time, or nobody can read any of it."""
        if self.time > self.quiet:
            if self.ends:
                return
            self.quiet = self.time + 1.4
            self.talker = k
            k.say(text, 1)

    # ---- everybody else

    def runs_around(self, dt):
        mine = self.owns(self.dino)
        for k in self.kids + self.teal:
            if k.does == "roams":
                if self.time > k.till and k.toward(k.gx, k.gy, 44 * k.fast * dt):
                    k.till = self.time + random.uniform(0.2, 1.4)
                    k.gx, k.gy = clamp(k.x + random.randint(-90, 90), 84, 556), clamp(k.y + random.randint(-36, 36), UP + 2, DOWN - 2)
                if self.time > self.shy and (distance(k, self.dino) < 36 or self.tail and distance(k, self.tail[-1]) < 22):
                    self.grabs(k)
                    continue
            elif k.does == "cheers":
                k.z = 10 * abs(math.sin(self.time * 9 + k.n))
                k.toward(k.gx, k.gy, 60 * dt)
                if self.time > k.till:
                    k.does, k.z = "roams", 0
            elif k.does == "sits":
                if self.time > k.till:
                    k.does, k.angle = "roams" if k.team == "yellow" else "hunts", 0
                continue
            elif k.does == "flies":
                k.angle += 700 * k.rolls * dt
                continue
            elif k.does == "hunts":
                self.hunts(k, mine, dt)
            elif k.does == "has":
                self.runs_off(k, dt)
            elif k.does in ("hangs", "follows"):
                continue
            k.steps()

    def hunts(self, k, mine, dt):
        """Straight at the ball. Whoever runs into the tail instead has to hang on too."""
        free = [b for b in self.balls if not b.who and b.z < 10 and b.late < self.time]
        goal = mine or (min(free, key=lambda b: abs(b.x - k.x) + abs(b.y - k.y)) if free else None)
        if not goal:
            goal = next((b for b in self.balls if b.who), self.dino)
        fast = 104 * k.fast * (1 - 0.4 * self.help) * (1 if not free or mine else 0.85)
        k.toward(goal.x, goal.y, fast * dt)
        for t in self.tail:
            if abs(t.x - k.x) < 15 and abs(t.y - k.y) < 11:
                self.grabs(k)
                self.shouts(k, "Wait, what?")
                return
        near = goal in self.balls and abs(goal.x - k.x) < 14 and abs(goal.y - k.y) < 10 and goal.who in (None, self.dino) and self.time > self.safe
        k.pulls = k.pulls + dt if near else max(0, k.pulls - 2 * dt)
        if near and goal.who is self.dino:
            # first they only pull at it, so there's time to turn away
            k.lit = True
            k.angle = 7 * math.sin(self.time * 30)
            if k.pulls < 0.4 + 0.3 * max(0, self.help) + 0.15 * self.lost_rounds:
                self.shouts(k, "Give me that!")
                return
        else:
            k.lit, k.angle = False, 0
        if near:
            self.steals(k, goal)

    safe = 0

    def steals(self, k, b):
        ours = b.who is self.dino
        k.pulls, k.lit, k.angle = 0, False, 0
        b.stop()
        b.who, b.z, k.does, k.till = k, 0, "has", self.time + 0.7
        self.sound("ball")
        if ours or not b.extra:
            self.shouts(k, random.choice(HA))
        if ours:
            self.luck(False)
            self.streak = 0
            if self.tail:
                self.sound("cloth")
                self.shake(3)
                # half of them hang on, and he reads what it cost him
                stay = len(self.tail) // 2
                less = len(self.tail) - stay
                self.float("-%d kid%s" % (less, "" if less == 1 else "s"), (self.dino.x - 74 * self.way, self.dino.y - 74), "bad")
                self.let_go(stay=stay)
            self.dino.wiggle()

    def runs_off(self, k, dt):
        """Off to the other goal with it, and out of breath after a while."""
        b = next((b for b in self.balls if b.who is k), None)
        if not b:
            k.does = "hunts"
            return
        x = LEFT + 14 if self.side > 0 else RIGHT - 14
        k.toward(x, MOUTH, 92 * (1 - 0.35 * self.help) * dt)
        way = -1 if x < k.x else 1
        b.x, b.y, b.z = k.x + 14 * way, k.y + 1, 0
        b.angle += 400 * way * dt
        if distance(b, self.dino) < 32 and self.time > k.till:
            # he gets it back
            b.who = None
            self.takes(b)
            self.tumbles(k)
            self.shouts(k, "Hey!")
        elif abs(k.x - x) < 4:
            self.balls.remove(b)
            b.toss(b.x + 10 * way, MOUTH, 0.3, 4)
            self.after(1, b.remove)
            self.waves()
            k.does, k.till = "cheers", self.time + 1.4
            self.after(0.1, self.back_to_hunting, k)
            self.after(0.5, self.throws_it_back)

    def back_to_hunting(self, k):
        k.does, k.till, k.angle = "sits", self.time + 1.3, 0

    def follows_the_chicken(self, dt):
        c, d = self.chicken, self.dino
        if not c:
            return
        if math.sqrt((c.x - c.spots[0][0]) ** 2 + (c.y - c.spots[0][1]) ** 2) > 3:
            c.spots.insert(0, (c.x, c.y))
            del c.spots[140:]
        if not c.angle:
            c.z = 5 * abs(math.sin(self.time * 12))
        for i, k in enumerate(self.line_of):
            x, y = c.spots[min(len(c.spots) - 1, int((34 + 21 * i) / 3))]
            k.x, k.y = k.x + (x - k.x) * min(1, 14 * dt), k.y + (y - k.y) * min(1, 14 * dt)
            k.steps(True)
            if abs(k.x - d.x) < 26 and abs(k.y - d.y) < 16:
                # everybody from here on likes the dinosaur better
                gone, self.line_of = self.line_of[i:], self.line_of[:i]
                for one in gone:
                    self.grabs(one)
                self.float("+1 kid" if len(gone) < 2 else "+%d kids" % len(gone), (d.x, max(88, d.y - 122)), "good")
                self.sound("right")
                return
        if self.time > self.safe:
            for i, t in enumerate(self.tail):
                if abs(t.x - c.x) < 14 and abs(t.y - c.y) < 11 and t.team == "yellow":
                    gone, self.tail = self.tail[i:], self.tail[:i]
                    self.line_of += [k for k in gone if k.team == "yellow"]
                    for k in gone:
                        k.does = "follows" if k.team == "yellow" else "hunts"
                    self.number.text = "+%d" % worth(len(self.tail))
                    self.shouts(gone[0], "Bye, dino!")
                    self.safe = self.time + 0.6
                    break

    # ---- the ball

    def owns(self, who):
        return next((b for b in self.balls if b.who is who), None)

    def takes(self, b):
        b.stop()
        b.who, b.z = self.dino, 0
        self.lead = clamp(b.x - self.dino.x, -30, 30)
        self.safe = self.time + 0.8 + 0.5 * max(0, self.help)
        self.sound("ball")

    def rolls(self, dt):
        d = self.dino
        mine = self.owns(d)
        for b in self.balls:
            # with nine of them on the grass he has to see which one is his
            b.lit = self.keeps and b is mine
            if b.who is d:
                # it goes round in front of him when he turns
                self.lead += clamp(32 * self.way - self.lead, -260 * dt, 260 * dt)
                was = b.x
                b.x, b.y = clamp(d.x + self.lead, LEFT + 8, RIGHT - 8), d.y + 3 + 7 * (1 - abs(self.lead) / 32)
                b.angle += 9 * (b.x - was)
                b.z = 0
            elif not b.who and not b.extra or not b.who and b.z < 4:
                if b.y < UP - 8 or b.y > DOWN + 4:
                    b.y, b.vy = clamp(b.y, UP - 8, DOWN + 4), -b.vy
                if not b.extra and not LEFT + 28 < b.x < RIGHT - 28:
                    b.x, b.vx = clamp(b.x, LEFT + 28, RIGHT - 28), -b.vx * 0.6
            if not b.who and not mine and b.late < self.time and b.z < 16 and abs(b.x - d.x) < 36 and abs(b.y - d.y) < 20:
                self.takes(b)
                mine = b

    talker = None

    def by_his_face(self, who):
        """A bubble over this one would hang in front of the dinosaur's head."""
        return abs(who.x - self.dino.x) < (90 if who is self.chicken else 56) and -20 < who.y - self.dino.y < 70

    def there(self):
        """How far it is to the goal, and True when he's close enough that nobody catches it."""
        if self.keeps:
            self.side = self.way
        x = RIGHT if self.side > 0 else LEFT
        far = abs(x - self.dino.x)
        return x, far, far < 160

    def kicks(self):
        b = self.owns(self.dino)
        if self.ends or self.fell > self.time:
            return
        if not b:
            return self.misses()
        x, far, close = self.there()
        self.sound("kick")
        self.burst("dust", b, 5)
        self.dino.hop(10)
        b.who, b.late = None, self.time + 0.35
        if self.way == self.side or close:
            # at the goal, and from far away the little one in there has time to get it
            seconds = max(0.16, far / 460)
            self.freeze(0.04)
            b.send(x, MOUTH, seconds, 14 if far > 60 else 6)
            self.balls.remove(b)
            self.trail_of = b
            self.after(seconds, self.arrives, b, close)
        else:
            x, y = self.arrows if self.arrows[0] or self.arrows[1] else (self.way, 0)
            b.send(clamp(self.dino.x + x * 170, 70, 570), clamp(self.dino.y + y * 70, UP, DOWN), 0.5)

    def misses(self):
        """Once or twice is nothing. Whoever kicks the air all the time lands on his belly, and half the kids let go."""
        self.air = [t for t in self.air if t > self.time - 2.5] + [self.time]
        if len(self.air) < 5:
            return
        # and for a moment nobody wants to hang on to somebody who falls over
        self.air, self.fell, self.shy = [], self.time + 1.3, self.time + 5
        self.dino.angle = 80 * self.way
        self.dino.thump(4)
        self.sound("knock")
        self.let_go(stay=0 if self.keeps else len(self.tail) // 2)
        self.news("You can only kick with a ball", 2.5)

    air, shy = (), 0
    trail_of = None

    def arrives(self, b, close):
        g = self.goal_of[self.side]
        self.trail_of = None
        if self.ends:
            return
        if not close:
            # he's very proud of it
            self.sound("catch")
            g.goalie.hop(16)
            g.goalie.say(random.choice(["I got it!", "Mine!", "I stopped a dinosaur!"]), 1.2)
            self.balls.append(b)
            b.late = self.time + 0.2
            b.send(clamp(self.dino.x + 60 * self.side, 120, 520), clamp(self.dino.y + random.randint(-30, 30), UP, DOWN), 0.55)
            if len(self.tail) > 1:
                self.let_go(stay=len(self.tail) - 1)
            return self.news("Too far away! Run closer, then kick", 2.5)
        n = len(self.tail)
        points = worth(n)
        self.made += 1
        self.sound("net")
        g.pop(1.12)
        g.goalie.hop(8)
        b.toss(b.x + 6 * self.side, MOUTH + 4, 0.25, 5)
        self.after(1.4, b.remove)
        self.streak = 0
        self.good((g.x - 4 * self.side, 150), points)
        self.burst("confetti" if n > 3 else "stars", (g.x, 200), 6 + 2 * n)
        self.growl()
        self.waves()
        self.luck(True)
        if self.made == n == 1:
            self.news("1 goal and 1 kid. That's 2 points!", 2.6)
        elif self.made < 4 and n and not self.keeps:
            # the number over him drops now, and this is why
            self.news("%d points! Now get new kids" % points, 2.4)
        else:
            self.line()
        if not self.keeps:
            self.let_go(False)
        if self.balls:
            if not b.extra:
                self.after(0.8, self.throws_it_back)
        else:
            self.after(0.6, self.throws_it_back)
        self.side = -self.side
        self.point(None if self.keeps else self.goal_of[self.side])

    def throws_it_back(self):
        """Somebody on the ship has the next one."""
        if self.ends or self.over or [b for b in self.balls if not b.extra]:
            return
        x = clamp(self.dino.x + 90 * self.side, 130, 510)
        b = self.new_ball(clamp(x + random.randint(-60, 60), 60, 580), DECK + 40)
        b.z = 60
        b.late = self.time + 0.5
        b.send(x, clamp(self.dino.y, UP + 6, DOWN - 6), 0.7)

    def waves(self):
        """A wave goes through everybody on the ship."""
        for i, f in enumerate(self.fans):
            self.after(0.06 * i, f.hop, 13, 0.34)
        self.cheer([])                                 # they hop by themselves, so this is only what you hear

    # ---- the dinosaur

    def update(self, dt):
        if self.over:
            return
        d = self.dino
        if self.flying:
            self.flies(dt)
        elif not self.ends:
            self.walks(d, dt)
            self.runs_around(dt)
            self.swings(dt)
            self.follows_the_chicken(dt)
            self.rolls(dt)
            self.dt_now = dt
            self.keys()
            self.line()
            # a light edge shows which goal it is, and with lots of balls only once he's close to one
            close = self.there()[2]
            for way in (-1, 1):
                self.goal_of[way].lit = way == self.side and bool(self.owns(d)) and (close or not self.keeps)
            for who in (self.chicken, self.talker):
                if who and self.by_his_face(who):
                    who.hush()
        self.number.x, self.number.y = d.x, d.y - d.z - 88
        if self.flying and self.number.y < 74:
            # up there it would hang in front of the line on top
            self.number.y += 110
        for i, f in enumerate(self.fans):
            f.y = f.home + (1 if math.sin(self.time * 2.2 + i * 1.3) > 0.4 else 0)
        for g in self.goal_of.values():
            g.goalie.steps()

    def walks(self, d, dt):
        if self.fell > self.time:
            return
        n = len(self.tail)
        x, y = d.x, d.y
        speed = 138 if self.owns(d) else 186
        d.steer(max(104 if self.keeps else 84, speed * 0.96 ** n), AREA)
        far = math.sqrt((d.x - x) ** 2 + (d.y - y) ** 2)
        if abs(d.x - x) > 0.3:
            self.way = 1 if d.x > x else -1
        d.flip = self.way < 0
        d.far = d.far + far if far > 0.1 else 0
        self.moved += far
        d.picture = "dino_%d" % (1 + int(d.far / 8) % 8) if d.far else "dino_0"
        d.angle = 4 * math.sin(d.far / 10) if d.far else 0
        if self.keeps and n > 9 and far and random.random() < 0.04:
            self.shake(2, 0.1)
        if math.sqrt((d.x - self.spots[0][0]) ** 2 + (d.y - self.spots[0][1]) ** 2) > 3:
            self.spots.insert(0, (d.x, d.y))
            del self.spots[320:]

    def press(self, key):
        if key == "space":
            self.pushes() if self.flying else self.kicks()

    def click(self, x, y, thing):
        self.pushes() if self.flying else self.kicks()

    # ---- the plug: he flies over the raft like a balloon somebody let go of

    def ending(self):
        d = self.dino
        self.point()
        self.job()
        self.tip.show()
        for b in self.balls:
            b.remove()
        self.balls = []
        for k in self.kids + self.teal:
            k.stop()
            k.angle = k.z = 0
            k.lit = False
        k = next((k for k in self.kids + self.teal if k not in self.tail), None) or self.kid("yellow", d.x - 60, d.y)
        d.angle, self.number.alpha = 0, 0
        if k.does != "hangs":
            k.glide(d.x - 46 * self.way, d.y, 0.5)
        yield 0.6
        k.say("What's this plug for?", 1.5)
        yield 1.3
        self.sound("cork_pop")
        # everybody who's still on the grass hangs on
        self.tail = [k] + [t for t in self.tail if t is not k]
        for one in self.kids + self.teal:
            if one not in self.tail and len(self.tail) < 18:
                self.tail.append(one)
            elif one not in self.tail:
                one.does = "looks"
        for one in self.tail:
            one.does = "hangs"
        self.prize = 6 + len(self.tail)
        self.number.alpha, self.number.text = 1, "+%d" % self.prize
        self.hung = []
        spots = [(110 + 105 * (i % 5) + (50 if i > 4 else 0), (118, 78)[i % 2] + (100 if i > 4 else 0)) for i in range(10)]
        for i, (x, y) in enumerate(spots):
            x = clamp(x, 60, 590)
            cord = Line([(x, -14), (x, y - 40)], "#8a6a44", 1, alpha=0)
            one = Actor("paper_lantern", x, y - 40 - 150, joint="top", swings=7, shadow=False, tint="#8d7f9c", lights=False, cord=cord, layer="air")
            one.glide(x, y - 40, 0.8)
            self.after(0.8, self.shows, cord)
            self.hung.append(one)
        self.flying, self.heading, self.push, self.blown = 9.5, -math.pi / 2.6 if self.way > 0 else -math.pi + math.pi / 2.6, 0, self.time
        self.run(self.flutters())
        self.job("Steer him through the lanterns!", "Use the arrows or the mouse")
        self.shake(6, 0.4)
        yield self.until(lambda: self.flying is not None and self.flying < 3.2, 14)
        self.side = 1 if d.x < 320 else -1
        self.job("Now land in the goal!")
        self.point(self.goal_of[self.side])
        yield self.until(lambda: not self.flying, 8)
        yield from self.comes_down()

    def shows(self, cord):
        cord.alpha = 1

    prize, hung, heading, push, blown = 0, (), 0, 0, 0

    def flutters(self):
        """The air comes out of him the whole time he's up there."""
        while self.flying:
            self.sound("balloon_air")
            yield 3

    def pushes(self):
        """One more push out of the hole."""
        if self.push <= 0:
            self.push = 0.5
            self.sound("whoosh")
            self.burst("smoke", self.dino, 4)

    def flies(self, dt):
        d = self.dino
        self.flying -= dt
        self.push = max(0, self.push - dt)
        # he turns toward the arrows or toward the mouse, and he can't stop
        x, y = self.arrows
        if not x and not y and self.mouse and self.mouse_moved:
            self.by_mouse = True
        elif x or y:
            self.by_mouse = False
        if self.by_mouse and self.mouse:
            x, y = self.mouse[0] - d.x, self.mouse[1] - (d.y - d.z - 40)
            if abs(x) + abs(y) < 14:
                x = y = 0
        turn = 0
        if x or y:
            turn = (math.atan2(y, x) - self.heading + math.pi) % (2 * math.pi) - math.pi
            turn = clamp(turn, -4.4 * dt, 4.4 * dt)
        self.heading += turn + 0.5 * math.sin(self.time * 5) * dt
        speed = 205 + 120 * (self.push > 0)
        px, py = d.x + math.cos(self.heading) * speed * dt, d.y - d.z + math.sin(self.heading) * speed * dt
        # off the edges he bounces like a balloon
        if not 40 < px < 600:
            self.heading = math.pi - self.heading
            px = clamp(px, 41, 599)
        if not 62 < py < 262:
            self.heading = -self.heading
            py = clamp(py, 63, 261)
        d.x, d.y, d.z = px, 290, 290 - py
        d.flip = math.cos(self.heading) < 0
        d.angle = (math.degrees(self.heading) + (180 if d.flip else 0) + 90) % 360 - 90 + 14 * math.sin(self.time * 17)
        if random.random() < 0.3:
            self.burst("smoke", (d.x - 34 * math.cos(self.heading), py - 34 - 20 * math.sin(self.heading)), 1)
        self.spots.insert(0, (px, py))
        del self.spots[260:]
        for i, k in enumerate(self.tail):
            n = min(len(self.spots) - 1, 9 + int(6.4 * i))
            sx, sy = self.spots[n]
            bx, by = self.spots[max(0, n - 4)]
            k.x, k.y, k.z = sx, 289 - i * 0.1, 289 - i * 0.1 - sy - 8 - 6 * math.sin(self.time * 13 - i)
            k.flip = bx < sx
            k.angle = clamp(math.degrees(math.atan2(by - sy, abs(bx - sx) + 0.01)), -80, 80) * (-1 if k.flip else 1)
            k.far += 3
            k.picture = "%s_%d_%d" % (k.team, k.n, 1 + int(k.far / 6) % 8)
        for one in self.hung:
            if not one.lights and abs(one.x - px) < 44 and abs(one.y + 24 - (py - 38)) < 44:
                one.lights, one.tint, one.swings = True, None, 26
                one.pop(1.4)
                self.prize += 3
                self.number.text = "+%d" % self.prize
                self.number.pop(1.4)
                self.sound("right")
                self.burst("sparks", (one.x, one.y + 26), 6)
                self.fans[int(clamp(one.x / 66, 0, 9))].hop(12)
        if self.flying <= 0:
            self.flying = None

    by_mouse = False

    def comes_down(self):
        """The air is out. Whoever comes down in the goal gets all of it."""
        d, g = self.dino, self.goal_of[self.side]
        self.point()
        x = clamp(d.x + math.cos(self.heading) * 60, 50, 590)
        inside = abs(x - g.x) < 84
        if inside:
            x = g.x - 22 * self.side
        py = d.y - d.z
        d.y, d.z = 236, 236 - py
        d.toss(x, 236, 0.5, 20)
        self.sound("whoosh")
        yield 0.5
        d.angle, d.z = 84 * (1 if not d.flip else -1), 0
        d.thump(8)
        self.shake(8, 0.5)
        for i, k in enumerate(self.tail):
            k.y, k.z = 238 + i % 3, 0
            k.toss(clamp(x + (i % 6 - 2.5) * 17, 30, 610), 238 + i % 3, 0.3 + 0.03 * i, 60, z=15 * (i // 6) + 12)
            k.angle = random.randint(-40, 40)
        points = self.prize if inside else self.prize // 3
        self.score += points
        self.number.alpha = 0
        yield 0.5
        self.float("+%d" % points, (x, 150), "good")
        self.sound("win" if inside else "groan")
        if inside:
            self.growl()
            self.burst("confetti", (x, 170), 24)
        self.waves()
        yield 1
        d.say("Is it over?" if inside else "Ow. Almost.", 1.6)
        yield 1.2
        self.whistle(3)
        self.finish("You got %d points!" % self.score, ("You scored one goal." if self.made == 1 else "You scored %d goals." % self.made) + " Now the team needs its field back.")

    def demo(self):
        # two more stand in his way, so the goal is worth 7 when he gets there
        for x, y in ((306, MOUTH + 12), (232, MOUTH - 14)):
            self.kid("yellow", x, y).till = 99
        yield 0.3
        self.hold("left", 1.8)
        yield self.until(lambda: self.there()[1] < 130, 3)
        yield self.tap("space")
        yield 1.8
