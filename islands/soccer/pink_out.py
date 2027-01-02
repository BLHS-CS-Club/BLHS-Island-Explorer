"""Soccer, the third year. It rains on Pink Out Night, the girls are two goals behind, and you're the ball."""
import math
import random

from minigame import Actor, Box, KeyPlate, Line, clamp, pictures

from pitch import opens, ring
from run import LANES, Run

FANS = ["fans%d" % n for n in range(12)]
pictures("fans-pink.png", 76, 72, FANS, whole=True)
# how both goalkeepers throw themselves at a ball: off the grass, four in the air, coming down and flat on the grass
pictures("girls-dive.png", 96, 64, ["%s_dive_%d" % (look, n) for look in ("their_keeper", "our_keeper") for n in range(7)], whole=True)

OFF = 88, 0, 76, -74                                       # how far each of the three is ahead of Thor

FIELD = 4400                                            # how far it is from our goal to theirs
KEEPS = 92                                              # where our own goalkeeper stands
STAND, FRONT = 153, 326                                 # where the feet of the first row are, and the umbrellas of the people in front of us


class PinkOut(Run):
    title = "Pink Out"
    how = "Our team is two goals behind. You move the ball: pass it right before somebody gets to you, and kick it in at the other end."
    controls = [("up down", "pass the ball"), ("space", "kick it in, or lift it over them"), ("mouse", "click on whoever should get it")]
    arrows_by = "click"
    goals = ("Tie the game", "Win the game", "Win by 3 goals")
    sides = ("Panthers", "Visitors")
    colors = ("#f28ab2", "#e8e4d8")
    theirs = 2
    sounds_like = "stadium"
    backs = [("pink-sky", -30, 0.2), ("pink-stand", 21, 0.75), ("pink-grass", 160, 1)]
    bounds = (0, 150, 20000, 298)
    moves = ()
    school = "On Pink Out Night in 2025 it rained from start to finish, and the stands were full anyway."

    def start(self):
        self.water = {"alpha": 0.24}
        self.them, self.wets, self.flown, self.groups = [], [], [], []
        self.stand(FANS, "pink-fence", STAND, "#c9b4cc")
        self.near = [Actor("umbrella-big", 0, FRONT + 42, shadow=False, beat=random.uniform(0, 6)) for n in range(4)]
        # the lanterns in the wet grass are pretty, but the ball has to be brighter than they are
        self.dims = Box(320, FRONT + 40, 760, FRONT + 40 - 166, "#0d2420", layer="floor", alpha=0.42)
        self.thor = Actor("thor", 170, LANES[1], face="east")
        self.ours = [Actor("mate1_0", 170 + OFF[0], LANES[0], look="mate1"), self.thor, Actor("mate2_0", 170 + OFF[2], LANES[2], look="mate2")]
        for m in self.ours:
            m.far, m.was = 0, (m.x, m.y)
            m.shadow, m.clicks = False, (30, 6, 10)
            self.wet(m, **self.water)
        self.goal_side = Actor("goal-side", 0, LANES[2] + 9, shadow=False)
        self.line = Line([(-6, LANES[0] - 8), (24, LANES[2] + 8)], "#d7e6dc", 3, layer="floor", alpha=0.5)
        self.box = Actor("speaker", 0, 178, shadow=False)
        self.speakers = [self.box]
        self.goalie = Actor("their_keeper_0", 0, LANES[1], flip=True, joint="bottom", shadow=False, was=(0, 0), far=0, until=0, look="their_keeper")
        self.wet(self.goalie, **self.water)
        self.ball = Actor("soccer_ball", 200, LANES[1], rolls=True)
        self.tail = Line([], "#ffe3ec", 3, alpha=0.55)
        self.mark = ring(20, "#ffe9a8", 3)
        self.mark.layer = "floor"
        self.way = Line([(236, 53), (404, 53)], "#8f6f93", 2, layer="screen")
        self.here = Actor("soccer_ball", 236, 59, scale=0.5, layer="screen", shadow=False)
        # our own goal is where every attack begins, and where the others go when they've got the ball twice
        self.home = Actor("goal-side", 26, LANES[2] + 9, flip=True, shadow=False)
        Line([(66, LANES[0] - 8), (36, LANES[2] + 8)], "#d7e6dc", 3, layer="floor", alpha=0.5)
        self.spot_there = ring(24, "#ffe14d", 3)
        self.spot_there.layer, self.spot_there.alpha = "floor", 0
        self.keeper = Actor("our_keeper_0", KEEPS, LANES[1], joint="bottom", shadow=False, was=(KEEPS, LANES[1]), far=0, until=0, look="our_keeper")
        self.wet(self.keeper, **self.water)
        self.rains()
        self.lane, self.state, self.pace, self.heat, self.part = 1, "waits", 0, 0, 1
        self.passed = self.lifted = -9
        self.left = 0, 0
        self.shots = self.row = self.losses = self.closes = self.many = self.wait = self.seen = self.visits = self.stops = 0
        self.post, self.tied, self.runner = 1, False, None
        self.last = self.met = False
        self.trace, self.warned = [], {}
        self.starts_at(0, 5000)
        # whoever lost here before gets slower girls, a shorter way and a goalkeeper who's later
        self.easy = min(3, self.lost_rounds)
        self.help = 0.25 * self.easy
        self.slides = 0.44 + 0.06 * self.easy
        # how many more times he sees the key for it. after a lost ball he sees all of them again for a while
        self.shown = {"pass": 7, "lift": 3}
        self.again = 0
        self.tip = KeyPlate("down", "Pass", self.thor, now=False)
        # everything is already where it belongs while he still hears 3, 2, 1
        self.goes_by()
        self.rain_falls()

    def starts_at(self, x, long):
        """Another attack: they stand at x, and the goal is that far away."""
        self.far, self.goal_at, self.long = x + self.lead, x + self.lead + long, long
        for r in self.them:
            r.remove()
        for w in self.wets:
            w.remove()
        self.them, self.wets, self.groups, self.wait = [], [], [], 0.2
        self.goal_side.x, self.line.x, self.goalie.x, self.goalie.y = self.goal_at + 34, self.goal_at, self.goal_at - 12, LANES[1]
        self.box.x = self.goal_at - 66
        self.goalie.was = self.goalie.x, self.goalie.y
        self.trace = []

    # ---- what happens when

    def play(self):
        self.job("Pass before she gets to you!")
        yield 0.5
        self.whistle()
        self.state = "runs"
        yield 0.3
        # these slip all by themselves, so nothing can go wrong until he has passed it away from two of them
        right = 0
        for n in range(4):
            many, r = self.many, self.comes(("slips", 0, 0), quick=40)[0]
            yield self.until(lambda: r.beaten or r.gone, 6)
            right += self.many > many
            if right > 1:
                break
        # nobody can see the goal from here, so it can come closer
        self.goal_further(self.far + 760 - self.goal_at)
        yield self.until(lambda: self.score, 14)
        self.part = 2
        self.wins()
        self.clock = 82
        yield self.until(lambda: (self.clock or 0) < 62 and self.state != "theirs")
        self.part = 3
        self.news("Puddles! The ball stops in them", 2.5)
        yield self.until(lambda: (self.clock or 0) < 45 and self.state == "runs")
        yield from self.storm()
        self.part = 4
        yield self.until(lambda: (self.clock or 0) < 24 and self.state != "theirs")
        self.part = 5
        self.news("Umbrellas! Pass into one and it flies", 3)

    def wins(self):
        """How it stands, all the time on top, and what happens when they get the ball once more."""
        need = self.theirs - self.score
        if self.state == "box":
            return self.job("Pass, then click to kick it in!" if self.by_mouse else "Pass, then kick it in with Space!", "Their goalkeeper follows the ball")
        if self.row and need < 1 and not self.last:
            return self.job("Pass before they get to you", "Lose the ball again and they run to our goal")
        self.job("Last chance! Pass the ball early" if self.last else "Pass before they get to you", "One more goal and it's tied" if need == 1 else "It's tied, so score one more" if not need else "We're %d goals behind" % need if need > 0
                 else "We're winning %d to %d" % (self.score, self.theirs))

    def long_way(self):
        """The first goal is close. After that it's a real field, longer once we're ahead, and a bit shorter for somebody it goes badly for."""
        return (FIELD + 300 * min(3, self.score) + 1500 * (self.score > self.theirs)) * (1 - 0.1 * self.easy) * (1 - 0.3 * max(0, self.help))

    def storm(self):
        """The lanterns go out, and everybody only sees who wears white. That's not us."""
        for n in range(2):
            self.flashes()
            self.darkness = 0.86
            if not n:
                self.sound("thunder")
                self.news("The lights are out! Keep on passing", 2.6)
                self.after(0.7, self.ours[2 if self.lane != 2 else 0].say, "Where is everybody?", 1.4)
            yield 3
            self.flashes()
            self.darkness = 0
            yield 1.4
        yield self.until(lambda: self.state == "runs" and [r for r in self.them if r.down and r.beaten and r.x > self.camera + 60], 6)
        if self.state == "runs":
            yield from self.too_late()

    def too_late(self):
        """The ball was gone already. With a yellow card she has to leave, and for a while there's one less of them."""
        down = [r for r in self.them if r.down] or self.them
        if not down:
            return
        r = max(down, key=lambda r: r.x)
        self.them.remove(r)
        self.whistle()
        r.stop()
        r.angle = 0
        r.picture = r.look + "_0"
        c = Actor("yellow-card", r.x + 4, r.y, z=78, layer="air", shadow=False)
        c.pop(1.6)
        self.news("Yellow card! She has to leave the field", 3)
        self.fewer = self.time + 7
        yield 0.5
        r.say("What?", 1.2)
        r.flip = False
        c.glide(c.x - 60, c.y, 2)
        yield r.glide(r.x - 160, r.y - 10, 1.6)
        c.remove()
        r.remove()

    fewer = easy = ones = 0

    def flashes(self):
        f = Box(320, 340, 740, 420, "#efe4ff", layer="screen", alpha=0.65)
        self.after(0.05, f.remove)
        self.shake(4, 0.3)

    # ---- his hands

    def press(self, key):
        self.touched = key
        self.by_mouse = False
        if key == "up":
            self.passes(-1)
        elif key == "down":
            self.passes(1)
        elif key in ("space", "enter"):
            self.kicks()

    drag = 0
    by_mouse = False                                    # what he used last, so the keys he sees are the ones he has
    aims = 1                                            # who should get the ball now, for whoever clicks on her
    clicked_it = False                                  # with the mouse everything takes a little longer

    def click(self, x, y, thing):
        self.touched = "click"
        self.clicked_it, self.by_mouse, self.early = True, True, 1.65
        if self.state in ("box", "cross") and (x > self.goal_at - 110 or self.state == "cross"):
            return self.kicks()
        # it only matters how high up he clicks: 0 is as high as the one furthest away
        i = self.ours.index(thing) if thing in self.ours[:3] else 0 if y < 191 else 1 if y < 232 else 2
        if self.state == "theirs":
            # here he clicks on the grass where she should stand, or on the ring
            self.post = 0 if y < 208 else 1 if y < 249 else 2
            return
        if thing not in self.ours[:3]:
            # the ball is whoever has it, and the plate is whoever it hangs over
            if abs(x - self.ball.x) < 18 and abs(y - self.ball.y + 10) < 16:
                i = self.lane
            elif self.tip.text and abs(x - self.tip.x) < 50 and -28 < y - self.tip.y < 6:
                i = self.aims
        if i == self.lane:
            return self.kicks()
        way = 1 if i > self.lane else -1
        self.passes(way)
        if i != self.lane:
            self.after(0.12, self.passes, way)

    def nearly(self):
        """Whoever is almost at the ball right now slides past it. A pass that nobody needed makes everybody slower, and too many of them are a lost ball."""
        near = False
        for r in self.them:
            t = self.when(r)
            if not r.beaten and (r.lane == self.lane or r.kind == "follows") and -0.05 < t < 1:
                near = True
                if r.kind != "between" and 0 < t < 0.36 and r.lane == self.lane:
                    r.close = True
        near = near or [u for u in self.flown if abs(u.x - self.ball.x) < 420]
        if near or self.state != "runs" or self.last or not self.score:
            return True
        self.drag += 0.24
        if self.drag < 0.8:
            return True
        self.slips("Too many passes! Wait until they're close")
        return False

    def slips(self, why):
        """Nobody even came close, and it's gone anyway. That costs a lot of ground."""
        self.drag = 0
        self.news(why, 2)
        self.goal_further(260)
        self.loses(None)

    def passes(self, step):
        to = self.lane + step
        if self.state == "theirs":
            # now the same two keys move our goalkeeper
            if 0 <= self.post + step <= 2:
                self.post += step
                self.sound("wet_feet")
            return
        if self.state not in ("runs", "box") or not 0 <= to <= 2 or self.time < self.passed + 0.11:
            return
        if not self.nearly():
            return
        if self.tip.text and self.tip.now:
            self.shown["pass"] -= 1
        self.left, self.passed, self.lane = (self.ball.x - self.far, self.ball.y), self.time, to
        self.many += 1
        self.sound("pass")
        self.burst("drops", self.ball, 4)

    def kicks(self):
        if self.state == "cross":
            self.header()
        elif self.state == "box":
            # right away, or a key and a click at the same time are two goals
            self.state = "flies"
            self.run(self.shot())
        elif self.state == "runs" and self.time < self.lifted + self.up + 0.5:
            # it's still up there, so whoever keeps on hammering the key trips over it
            self.drag += 0.2 if self.score else 0
            if self.drag > 0.8:
                self.slips("One kick is enough! Wait until they're near")
        elif self.state == "runs":
            if not self.nearly():
                return
            if "space" in self.tip.text:
                self.shown["lift"] -= 1
            self.lifted = self.time
            self.many += 1
            self.sound("kick")
            self.burst("drops", self.ball, 6)

    up = 0.74                                           # how long a lifted ball stays in the air

    # ---- the key he needs next

    def soon(self, lane):
        """In how many seconds somebody gets the ball in this lane, or a puddle does."""
        least = 9
        for r in self.them:
            t = self.when(r)
            if not r.beaten and r.kind not in ("between", "back") and t > -0.05 and r.lane == lane:
                least = min(least, t)
        for w in self.wets:
            t = (w.x - self.ball.x - 44) / max(60, self.pace)
            if not w.used and w.lane == lane and t > -0.1:
                least = min(least, t)
        return least

    def needs(self):
        """Which key, what it does and if it's time. Nothing when he knows it already."""
        i, more = self.lane, max(0, self.help)
        if self.state == "theirs" and self.runner:
            y = self.spot_there.y + 3 if self.spot_there.alpha else self.ball.y
            to = self.aims = min(range(3), key=lambda n: abs(LANES[n] - y))
            return (None, "", False) if to == self.post else ("down" if to > self.post else "up", "Move", True)
        if self.state == "box":
            if self.score > 2 and self.time > self.again:
                return None, "", False
            if abs(LANES[i] - self.goalie.y) > 30:
                self.aims = i
                return "space", "Kick it in", True
            self.aims = i + 1 if i < 2 else 1
            return "down" if i < 2 else "up", "Pass", True
        if self.state != "runs":
            return None, "", False
        always = self.easy or self.time < self.again or self.part == 1 or self.last
        t = self.soon(i)
        for u in self.flown:
            if u.lane != i and -10 < u.x - self.ball.x < 330 and t > 0.3:
                self.aims = u.lane
                return "down" if u.lane > i else "up", "Pass", True
        if t > self.early + 0.8 * more or self.darkness > 0.4:
            return None, "", False
        # the lane where nobody comes, and rather the one next to him
        to = max([n for n in range(3) if n != i], key=lambda n: (min(2, self.soon(n)), -abs(n - i)))
        if self.soon(to) < t + 0.15:
            if not always and self.shown["lift"] < 1:
                return None, "", False
            self.aims = i
            return "space", "Lift it", t < self.up - 0.06
        if not always and self.shown["pass"] < 1:
            return None, "", False
        # whoever stands between two lanes gets every pass that goes by her
        blocked = [r for r in self.them if r.kind == "between" and not r.beaten and -0.05 < self.when(r) < 0.25]
        # and whoever follows the ball only slides at the very end
        late = self.slides + 0.15 if [r for r in self.them if r.kind == "follows" and not r.beaten and not r.down and self.when(r) < t + 0.1] else 1
        self.aims = to
        return "down" if to > i else "up", "Pass", t < late and not blocked

    def shows_the_key(self):
        """Over whoever has the ball, or over our goalkeeper. Whoever has the mouse sees it where he should click."""
        if self.state in ("cross", "over"):
            return
        key, word, now = self.needs()
        self.tip.who = self.keeper if self.state == "theirs" else self.ours[self.lane]
        if self.by_mouse and key:
            key = "click"
            self.tip.who = None if self.state == "theirs" else self.ours[self.aims]
            if not self.tip.who:
                self.tip.x, self.tip.y = KEEPS + 62, LANES[self.aims] - 24
        # Thor is a good bit taller out here than on an island, and nothing may hang in front of his ears
        self.tip.aside = 0, 0
        if self.by_mouse and self.tip.who is self.ours[2]:
            # next to her, because over her head it would hang on the girl behind her
            self.tip.aside = -78, 46
        self.tip.show(key, word, now)

    # ---- everything moves

    def update(self, dt):
        self.rain_falls()
        self.heat = max(0, self.heat - dt / 3.2)
        self.drag = max(0, self.drag - dt * 0.45)
        if self.row and self.state == "runs" and self.time > self.lost_at + 9:
            # that one is forgotten
            self.row = 0
            self.wins()
        if self.state in ("runs", "box", "carried", "cross"):
            fast = (236 + 9 * self.part) * (1 + 0.08 * self.heat) * (1 - 0.38 * max(0, self.help))
            if self.state == "box":
                fast = 170
            elif self.state == "runs":
                fast *= 1 - self.drag
            elif self.state == "carried":
                fast *= 1.6
            self.pace += clamp(fast - self.pace, -700 * dt, 420 * dt)
        elif self.state != "whips":
            self.pace = max(0, self.pace - 520 * dt)
        self.far = min(self.far + self.pace * dt, self.goal_at - 196)
        if self.state not in ("whips", "theirs"):
            to = min(self.far - self.lead, self.goal_at - 560)
            self.camera = max(0, to if abs(to - self.camera) < 40 else self.camera + (to - self.camera) * min(1, dt * 5))
        if self.pace > 120:
            self.heard("wet_feet", 0.42)
        for r in self.them:
            # white jerseys are all you can see when the lights are out
            r.shines = 36 if self.darkness > 0.4 else 0
        self.they_run(dt)
        self.rolls(dt)
        if self.state in ("runs", "box", "carried"):
            self.they_come(dt)
            if self.state == "runs":
                self.puddles_and_umbrellas(dt)
                self.flow(dt)
                if self.ball.x > self.goal_at - 400:
                    self.at_the_box()
        elif self.state != "whips":
            self.they_come(dt)
        self.guards(dt)
        self.keeps(dt)
        self.shows_the_key()
        self.goes_by()
        self.copies_go()

    def they_run(self, dt):
        for i, m in enumerate(self.ours):
            if self.meets:
                self.under_the_ball(m, self.places[i], dt)
            else:
                to = self.far + OFF[i] + 9 * math.sin(self.time * 1.3 + 2 * i)
                m.x = to if abs(to - m.x) > 300 else m.x + (to - m.x) * min(1, dt * 14)
            if i != 1:
                self.steps(m, [m.look + "_%d" % n for n in range(9)], 11)
            m.lit = i == self.lane and self.state in ("runs", "box") and not self.darkness
        if self.pace > 100 and random.random() < dt * 9:
            m = random.choice(self.ours)
            self.burst("drops", (m.x - 6, m.y), 1)

    def under_the_ball(self, m, to, dt):
        """While the last ball is in the air everybody runs to a place of their own, and they get there right before it does. After that nobody pulls at them."""
        if self.state == "cross":
            k = min(1, dt / max(dt, self.meets - 0.15 - self.time))
            m.x += (to[0] - m.x) * k
            m.y += (to[1] - m.y) * k

    def rolls(self, dt):
        """The ball is always at somebody's foot, on the way to somebody or up in the air."""
        b = self.ball
        if self.state in ("runs", "box"):
            k = clamp((self.time - self.passed) / 0.16, 0, 1)
            self.flying = k < 1
            h = self.ours[self.lane]
            x, y = h.x + 28 + 6 * abs(math.sin(self.time * 8)), LANES[self.lane] + 3
            fx, fy = self.far + self.left[0], self.left[1]
            b.x, b.y = fx + (x - fx) * k, fy + (y - fy) * k
            up = clamp((self.time - self.lifted) / self.up, 0, 1)
            b.z = 190 * up * (1 - up) + 26 * k * (1 - k)
        if self.state in ("runs", "box", "flies", "cross", "carried"):
            self.trace.append((self.time, self.lane))
            self.seen += dt
            if self.seen > 0.03:
                self.seen = 0
                self.tail.points = self.tail.points[-7 - int(3 * self.heat):] + [(b.x, b.y - 11 - b.z)]
            self.tail.wide = 2 + int(self.heat + 0.5)
        else:
            self.tail.points = []
        self.mark.x, self.mark.y = b.x, b.y - 3
        b.shines = 44 if self.darkness > 0.4 else 0
        self.mark.alpha = 0.8 if self.state in ("runs", "box", "carried") else 0
        k = clamp(1 - (self.goal_at - 60 - b.x) / self.long, 0, 1)
        self.here.x = 236 + 168 * k

    def throws_herself(self, g, x, y, seconds, high=8, z=0):
        """Off the grass with both gloves ahead, through the air as long as the ball is on its way, and down into the water."""
        g.until, g.angle = self.time + seconds + 0.9, 0
        g.toss(x, y, seconds, high, z=z)
        self.run(self.in_the_air(g, seconds))

    def in_the_air(self, g, seconds):
        g.picture, gone, n = g.look + "_dive_0", 0.05, 1
        yield 0.05
        while gone < seconds:
            g.picture = g.look + "_dive_%d" % n
            n = min(4, n + 1)
            yield 0.08
            gone += 0.08
        g.picture = g.look + "_dive_5"
        if g.z:
            g.toss(g.x, g.y, 0.12, z=0)
        yield 0.12
        g.picture = g.look + "_dive_6"
        self.burst("drops", g, 12)

    def keeps(self, dt):
        """Our own goalkeeper goes where he wants her to stand."""
        g = self.keeper
        if g.x < self.camera - 60:
            return
        if self.time > g.until:
            g.y += clamp(LANES[self.post] - g.y, -440 * dt, 440 * dt)
        if self.time > g.until:
            self.steps(g, ["our_keeper_%d" % n for n in range(9)], 8)
        for one in (g, self.runner):
            if one:
                one.shines = 36 if self.darkness > 0.4 else 0

    def goes_by(self):
        """The stand is further away than the field, and the umbrellas in front of us are closer."""
        cam = self.camera
        self.dims.x = cam + 320
        self.stand_goes()
        for n, u in enumerate(self.near):
            u.x = cam + (n * 214 + 40 * (n % 2) - cam * 1.4) % 856 - 100
            u.z = 3 * math.sin(self.time * 2.4 + u.beat)

    # ---- who comes when

    def flow(self, dt):
        self.wait -= dt
        if self.part < 2 or self.wait > 0 or self.goal_at - self.ball.x < 980:
            return
        slowly = 1.35 if self.part < 3 else 1.15 if self.part < 4 else 1
        if self.score > self.theirs + 1:
            # whoever is that far ahead gets all of them
            slowly *= 0.82
        self.wait = self.pattern() * slowly * (1 + (0.95 if self.help > 0 else 0.25) * self.help)

    def pattern(self):
        many = [self.one, self.one, self.two]
        if self.time < self.fewer:
            many = [self.one, self.one]
        elif self.part > 2:
            many = [self.one, self.two, self.three, self.wet_one, self.tall, self.between]
        if self.part > 4:
            # three in a row who follow the ball are too much for the last attack
            many = [self.two, self.three, self.tall, self.one if self.last else self.follow_me, self.blows, self.blows]
            if self.last and self.help > 0:
                # and whoever has lost it a lot gets the ones he only has to pass it away from
                many = [self.one, self.one, self.two, self.blows]
        n = random.choice(many)
        if n == self.warned.get("was"):
            n = random.choice(many)
        self.warned["was"] = n
        return n()

    def one(self):
        # the first few choose a lane and stay there
        self.ones += 1
        follows = self.ones > 4 - self.easy // 2 and random.random() < 0.5
        if follows and not self.warned.get("follows"):
            self.warned["follows"] = True
            self.news("She follows the ball! Pass late", 3)
        self.comes(("follows" if follows else "stays", 0, 0))
        return 1.25

    def two(self):
        self.comes(("stays", 0, 0), ("stays", 1, random.uniform(0, 0.1)))
        return 1.4

    def three(self):
        if not self.warned.get("three"):
            self.warned["three"] = True
            self.news("Nobody's free! Click the ball to lift it" if self.by_mouse else "Nobody's free! Space lifts it over them", 3)
            # the first three slip, so he can try it once
            self.comes(("slips", 0, 0), ("slips", 1, 0.03), ("slips", 2, 0.06))
            return 2
        self.comes(("stays", 0, 0), ("stays", 1, 0.03), ("stays", 2, 0.06))
        return 1.6

    def tall(self):
        self.comes(("tall", 0, 0), ("stays", 2 if self.lane == 1 else 1, 0.05))
        return 1.45

    def between(self):
        self.comes(("between", 0, 0), ("stays", 0, 0.45))
        return 1.7

    def follow_me(self):
        for n in range(3):
            self.comes(("follows", 0, 0.8 * (1 + 0.7 * max(0, self.help)) * n))
        return 2.7 + 0.6 * max(0, self.help)

    def wet_one(self):
        w = Actor("pond", self.camera + 740, LANES[self.lane] + 14, layer="floor", shadow=False, lane=self.lane, used=False, x0=round(self.camera))
        self.wets.append(w)
        w.duck = None
        if not self.warned.get("duck"):
            self.warned["duck"] = True
            w.duck = Actor("duck", w.x + 20, w.y - 8, flip=True, hovers=1, shadow=False)
        self.after(0.55, self.comes, ("stays", 1, 0.1))
        return 1.7

    def blows(self):
        """An open umbrella out of the stand. It carries the ball over everybody."""
        u = Actor("umbrella-big", self.camera + 720, LANES[1], angle=180, joint="middle", shadow=True, lane=1, z=20, where=1, quick=100)
        self.flown.append(u)
        self.groups.append([u])
        self.after(0.35, self.comes, ("stays", 0, 0), ("stays", 1, 0.03), ("stays", 2, 0.06))
        return 2.3

    def puddles_and_umbrellas(self, dt):
        b = self.ball
        for w in list(self.wets):
            if not w.used and w.lane == self.lane and abs(w.x - b.x) < 44 and b.z < 5 and not self.flying:
                w.used = True
                self.sound("splash")
                self.burst("drops", w, 14)
                if w.duck:
                    self.run(self.quack(w))
                else:
                    self.loses(None)
            if w.x < self.camera - 80:
                self.wets.remove(w)
                w.remove()
                if w.duck:
                    w.duck.remove()
        for u in list(self.flown):
            u.x -= u.quick * dt
            u.y += clamp(LANES[u.lane] - u.y, -200 * dt, 200 * dt)
            u.angle = 180 + 14 * math.sin(self.time * 5)
            # right before the last ball there's no room for a ride anymore
            if u.lane == self.lane and abs(u.x - b.x) < 26 and self.state == "runs" and not (self.last and self.goal_at - self.far < 560):
                self.flown.remove(u)
                self.run(self.carried(u))
            elif u.x < self.camera - 40:
                self.flown.remove(u)
                u.remove()

    def quack(self, w):
        """She doesn't want a ball in her puddle, so she pushes it back out."""
        self.state, b, d = "lost", self.ball, w.duck
        b.z = 0
        yield 0.35
        d.say("Quack.", 1.2)
        yield d.glide(b.x + 14, b.y - 2, 0.35)
        self.sound("pass")
        d.hop(10)
        yield b.toss(self.ours[self.lane].x + 28, b.y - 3, 0.3, 12)
        self.left, self.passed, self.state = (b.x - self.far, b.y), self.time, "runs"

    def carried(self, u):
        """Up it goes, over everybody's heads and down again."""
        b, t, over = self.ball, 0, 1.5
        self.state = "carried"
        if self.last:
            # or it carries them right into their goal. from here nobody can see that the goal moves
            self.goal_further(max(0, self.far + 1650 - self.goal_at))
        self.sound("whoosh")
        self.float("Wheee!", u, "good")
        x0, y0 = b.x - self.far, b.y
        while t < over:
            t += self.dt
            k = t / over
            h = self.ours[self.lane]
            y = y0 + (h.y - y0) * k
            b.x, b.y = self.far + x0 + (h.x + 28 - self.far - x0) * k, y + 3
            b.z = 20 + 78 * math.sin(math.pi * k)
            u.x, u.y, u.z, u.angle = b.x, b.y + 1, b.z + 4, 180 + 24 * math.sin(t * 7)
            for r in self.them:
                if not r.beaten and abs(r.x - b.x) < 60 and not r.z:
                    r.beaten = True
                    r.jump(40, 0.6)
            yield
        u.glide(u.x + 200, u.y - 20, 1)
        u.toss(u.x + 260, u.y - 10, 1, 90, z=160)
        self.after(1, u.remove)
        self.heat = min(4, self.heat + 1.5)
        self.passed = self.lifted = -9
        self.state = "runs"
        self.sound("splash")
        self.burst("drops", b, 10)

    # ---- close, and too late

    def was_close(self, r):
        self.closes += 1
        self.heat = min(4, self.heat + 1)
        self.sound("slide_in")
        # over everybody's heads, because it stays with the ground while they run on
        self.float("Just in time!", (r.x + 40, 122), "good")
        self.joy = max(self.joy, 0.5)
        self.luck(True)
        if self.closes % 5 == 0:
            r.say(random.choice(["Hey!", "Whoa.", "How?", "Bye."]), 1)

    def luck(self, went_well):
        self.help = clamp(self.help + (-0.09 if went_well else 0.24), -0.35 + 0.2 * self.easy, 1)

    tried = late = lost_at = 0

    def loses(self, r):
        self.losses += 1
        self.row += 1
        self.lost_at, self.again = self.time, self.time + 12
        self.heat = 0
        self.luck(False)
        self.state = "lost"
        self.freeze(0.07)
        self.shake(5, 0.25)
        self.sound("knock")
        self.run(self.lost(r))

    def lost(self, r):
        b, m = self.ball, self.ours[self.lane]
        if r:
            self.news("Too late! Our last chance goes on" if self.last else "Too late! She got the ball", 1.8)
            m.hop(12)
            self.burst("drops", b, 10)
            b.toss(self.camera - 90, b.y - 10, 0.65, 70)
        else:
            m.say("Ugh.", 1)
        yield 0.75
        self.late += 1 if self.last else 0
        if self.late > (1 if self.losses > 25 else 2):
            yield from self.free_kick()
            return
        if self.row >= 2 and self.theirs <= self.score and not self.last:
            # they're never more than one ahead, so the last attack always counts
            yield from self.counter()
            return
        self.wins()
        # one of us gets it back, but the goal is 20 meters further away
        self.goal_further(380 - 90 * self.easy)
        b.stop()
        b.x, b.y, b.z = self.camera - 30, LANES[self.lane], 0
        self.left, self.passed = (b.x - self.far, b.y), self.time
        self.state = "runs"
        self.wait = 1.2 if self.last else 0.4
        for r in self.them:
            # whoever is on the way already comes too late for this one
            r.beaten = True

    # ---- now they have the ball, and for one kick he's our goalkeeper

    def counter(self, says="They have the ball! Stop it at the ring"):
        """They got it twice, so they run at our goal. Up and down move our goalkeeper now, and she only has to stand where the ball goes."""
        self.row, self.visits = 0, self.visits + 1
        yield from self.whips(they=True)
        self.busy = 0
        self.job(says, "Click where our goalkeeper should stand" if self.by_mouse else "Up and down move our goalkeeper")
        s, b, g, t = self.runner, self.ball, self.keeper, 0
        lane = s.lane
        # she changes her mind once on the way, and the second time she comes she kicks to another side than she runs on
        turns, there = 0.45, random.choice([i for i in range(3) if i != lane])
        aim = there if self.visits < 2 else random.choice([i for i in range(3) if i != there])
        for m in self.ours:
            m.flip = m is not self.thor
        self.thor.face = "west"
        while t < 1.25:
            t += self.dt
            if t > turns:
                s.lane = there
            if self.visits == 1:
                # the first time the ring is there all the time, and later it's only there right before she kicks
                self.shows_where(s.lane)
            elif t > 1:
                self.shows_where(aim)
            s.x -= (290 + 20 * self.visits) * self.dt
            s.y += clamp(LANES[s.lane] - s.y, -230 * self.dt, 230 * self.dt)
            # all three of us run after her and don't get there
            self.far = s.x + 64
            b.x, b.y, b.z = s.x - 26 - 5 * abs(math.sin(t * 9)), s.y + 3, 0
            self.steps(s, [s.look + "_%d" % n for n in range(9)], 10)
            yield
        self.shows_where(aim)
        self.sound("kick")
        s.hop(12)
        self.burst("drops", b, 12)
        self.trace = []
        over = 0.72 + 0.2 * max(0, self.help)
        self.after(over - 0.2, self.goes_for_it, over - 0.2)
        yield b.toss(g.x + 44, LANES[aim] + 3, over, 14, z=14)
        if abs(g.y - LANES[aim]) < 21:
            yield from self.stopped(aim)
        else:
            yield from self.they_score(aim)
        self.spot_there.alpha = 0
        # she throws it to Thor, and it goes the other way again
        s.beaten = True
        self.them.append(s)
        self.runner = None
        for m in self.ours:
            m.flip = False
        self.thor.face = "east"
        self.lane, self.passed, self.lifted = 1, -9, -9
        self.sound("pass")
        yield b.toss(self.thor.x + 28, LANES[1] + 3, 0.4, 44)
        self.left, self.state, self.wait = (b.x - self.far, b.y), "runs", 0.3
        self.wins()

    def shows_where(self, lane):
        """The ring lies on the grass right in front of her, where the ball is going to be. Closer to her she'd stand on it with her head."""
        r = self.spot_there
        r.x, r.y, r.alpha = KEEPS + 50, LANES[lane] - 3, 0.95
        opens(24 + 3 * math.sin(self.time * 16), r)

    def goes_for_it(self, seconds):
        g = self.keeper
        self.throws_herself(g, KEEPS + 16, LANES[self.post], 0.2, 10, z=4)

    def stopped(self, aim):
        b, g = self.ball, self.keeper
        self.stops += 1
        self.sound("catch")
        self.freeze(0.08)
        self.shake(4, 0.2)
        self.joy = 2
        self.luck(True)
        self.burst("hearts", (g.x + 40, 150), 10)
        self.float("What a save!", (g.x + 60, g.y - 84), "good")
        b.stop()
        for n in range(48):
            b.x, b.y, b.z = g.x + 44, g.y + 1, g.z + 4
            yield
        g.until = 0

    def they_score(self, aim):
        b = self.ball
        self.theirs += 1
        self.sound("net")
        self.sound("groan")
        self.shake(5, 0.3)
        self.home.wiggle()
        b.toss(26, LANES[aim], 0.24, 4)
        self.whistle()
        self.runner.jump(24, 0.5)
        self.banner("They scored", "%d to %d" % (self.score, self.theirs), 1.1)
        yield 1.15
        self.keeper.until = 0

    def goal_further(self, x):
        self.goal_at += x
        self.long += x
        for one in (self.goal_side, self.line, self.goalie, self.box):
            one.x += x
        self.goalie.was = self.goalie.x, self.goalie.y

    # ---- the goal

    def at_the_box(self):
        if self.last:
            self.run(self.cross())
            return
        self.state, self.since = "box", self.time
        self.wins()
        for r in self.them:
            r.kind = "slips"

    def guards(self, dt):
        """Their goalkeeper is always where the ball was a moment ago."""
        g = self.goalie
        if self.state == "box":
            # after every ball she got she's a little later
            ago = self.time - ((0.95 if self.score < 2 else 0.6 if self.score < 3 else 0.42) + 0.2 * self.easy + 0.55 * max(0, self.help) + (0.5 if self.clicked_it else 0) if self.score else 1.1) - 0.3 * self.tried
            while len(self.trace) > 1 and self.trace[1][0] < ago:
                self.trace.pop(0)
            lane = self.trace[0][1]
            g.y += clamp(LANES[lane] - g.y, -180 * dt, 180 * dt)
            if self.time > self.since + (3.6 + self.easy if self.clock else 60):
                self.run(self.saved("Too slow! Their goalkeeper got it"))
        if self.state != "whips" and self.time > g.until:
            self.steps(g, ["their_keeper_%d" % n for n in range(9)], 9)

    def shot(self):
        b, g, m = self.ball, self.goalie, self.ours[self.lane]
        y = LANES[self.lane]
        self.shots += 1
        self.sound("kick")
        m.hop(12)
        self.burst("drops", b, 12)
        x, far = g.x, y - g.y
        self.throws_herself(g, x - 26, g.y + clamp(far, -15, 15), 0.3, 12, z=6)
        yield b.toss(self.goal_at + 24, y - 6, 0.3, 16, z=26)
        if abs(y - g.y) < 19:
            yield from self.saved("Saved! Kick right after the pass", x)
            return
        yield from self.scored()

    def scored(self):
        b, g = self.ball, self.goalie
        self.score += 1
        self.row = self.tried = 0
        self.luck(True)
        self.freeze(0.1)
        self.shake(7, 0.4)
        self.sound("net")
        self.cheer([])
        self.goal_side.wiggle()
        self.joy = 2
        self.growl()
        self.burst("hearts", (self.goal_at, 180), 14)
        self.burst("confetti", (self.goal_at - 80, 150), 14)
        b.toss(b.x + 4, b.y, 0.35, 10)
        for m in self.ours:
            m.jump(34, 0.5)
        self.banner("GOAL!", "%d to %d" % (self.score, self.theirs), 1)
        self.is_tied()
        self.wins()
        yield 1.15
        g.until = 0
        yield from self.whips()

    def saved(self, text, x=None):
        b, g = self.ball, self.goalie
        self.state = "saved"
        self.sound("catch")
        self.news(text, 2)
        self.again = self.time + 12
        b.stop()
        b.x, b.y, b.z = (g.x - 40, g.y + 1, 8) if x else (g.x - 16, g.y + 1, 30)
        self.tried += 1
        yield 0.55
        g.until, g.x = 0, x or g.x
        self.sound("kick")
        if not self.score and not self.clock:
            yield b.toss(self.thor.x + 28, LANES[1], 0.5, 40)
            self.lane, self.passed, self.lifted, self.trace = 1, -9, -9, []
            self.state = "box"
            return
        b.toss(self.camera - 160, LANES[1], 0.7, 130)
        yield 0.35
        yield from self.whips(max(0, self.camera - 1500))

    def whips(self, to=0, they=False):
        """The rain blows the whole picture back to our half, and off they go again. Or the others are the ones who have the ball there."""
        self.state, was, t = "whips", self.camera, 0
        self.sound("whoosh")
        new = True
        while t < 0.6:
            t += self.dt
            k = t / 0.6
            k = k * k * (3 - 2 * k)
            self.camera = was + (to - was) * k
            if new and k > 0.5:
                new = False
                if to:
                    self.far = to + self.lead
                else:
                    self.starts_at(0, self.long_way())
                self.pace = 120
                self.lane = self.post = 1
                self.keeper.x, self.keeper.y = KEEPS, LANES[1]
                if they:
                    self.pace, self.far = 0, 754
                    i = random.randint(0, 2)
                    self.runner = Actor(self.others[i] + "_0", 690, LANES[i], flip=True, joint="bottom", look=self.others[i], lane=i, kind="stays", where=0, quick=100, was=(690, LANES[i]), down=0,
                                        close=False, beaten=False, sees=0, far=0, x0=690, shadow=False)
                    self.wet(self.runner, **self.water)
                for i, m in enumerate(self.ours):
                    m.x = self.far + OFF[i]
                    m.was = m.x, m.y
                self.ball.stop()
                self.ball.x, self.ball.y, self.ball.z = self.far + 28 + 26 * they, LANES[1] + 3, 0
                self.passed = self.lifted = -9
            yield
        self.camera = to
        self.state = "theirs" if they else "runs"
        self.wait = 0.1
        if not they:
            self.wins()

    # ---- the last attack

    def ending(self):
        """Time is up, and there's always a bit more. Everybody runs along, our goalkeeper too."""
        yield self.until(lambda: self.state == "runs" and self.goal_at - self.ball.x > 900, 9)
        yield self.until(lambda: self.state == "runs", 6)
        self.time_is_up = True
        if self.score > self.theirs + 1:
            # whoever is two ahead has to hold on to that first
            self.whistle()
            yield from self.counter("Added time, and they have the ball!")
        self.last = True
        self.part = 5
        # the same speed as before, so the way is shorter. whoever is there already slips, so he has time to read that it's the last one
        self.goal_further(self.far + 2900 - self.goal_at)
        for r in self.them:
            if not r.down:
                r.kind = "slips"
        self.wait = 0.9
        self.whistle()
        self.wins()
        self.news("Added time! This is our last chance", 2.5)
        self.ours.append(Actor("our_keeper_0", self.camera - 60, 224, look="our_keeper", far=0, was=(0, 0), shadow=False))
        self.wet(self.ours[3], **self.water)
        self.joy = 2.5
        yield self.until(lambda: self.state in ("cross", "over"), 60)
        if self.state not in ("cross", "over"):
            self.result()

    def free_kick(self):
        """The last attack never just stops, or nobody would see the end. This one was a foul, and the free kick goes all the way to their goal."""
        b, m = self.ball, self.ours[0]
        self.state, self.lane = "free", 0
        self.they_run_back()
        self.whistle()
        self.news("Foul! One last free kick for us", 3)
        b.stop()
        b.x, b.y, b.z = self.camera - 30, LANES[0] + 3, 0
        yield self.until(lambda: not self.pace, 1)
        yield b.glide(m.x + 24, LANES[0] + 3, 0.6)
        # nobody can see their goal from here, so it can be a lot closer all of a sudden
        self.goal_further(self.far + 540 - self.goal_at)
        yield 0.5
        self.busy = 0
        yield from self.cross()

    def they_run_back(self):
        """Everybody of theirs who isn't past us yet turns around. Nobody slides into a free kick, and nobody stands where the last ball comes down."""
        self.groups = []
        for r in self.them:
            r.beaten = True
            if r.x > self.ball.x:
                r.kind, r.quick, r.flip, r.down, r.angle = "back", -560 / (1 - 0.5 * max(0, self.help)), False, 0, 0

    def cross(self):
        """It comes high from the side, in slow motion, and Thor throws himself at it."""
        b, t, g = self.ball, self.thor, self.goalie
        self.state = "cross"
        if self.lane:
            self.left, self.passed = (b.x - self.far, b.y), self.time
            yield b.glide(self.ours[0].x + 60, LANES[0] + 3, 0.22)
            self.lane = 0
        self.sound("kick")
        self.burst("drops", b, 8)
        self.ours[0].hop(12)
        self.job("Click when the ring closes!" if self.by_mouse else "Press Space when the ring closes!")
        self.there = self.goal_at - 104, 250
        far = 1.35
        self.meets = self.time + far
        self.they_run_back()
        # she stays where she kicked it, Thor is the only one at the ring, and the two others are a good bit behind him
        self.places = (self.ours[0].x + 8, LANES[0]), (self.there[0] - 20, self.there[1]), (self.goal_at - 232, LANES[2]), (self.goal_at - 350, 224)
        # the small pink one is where the ball comes down, and the yellow one closes around it. the dark one counts as further away, like in tryouts
        rings = ring(16, "#2a1630", 6), ring(16, "#ffe14d", 3)
        small = ring(16, "#ffd2e2", 2)
        for one, up in zip(rings + (small,), (40, 0, 60)):
            one.x, one.y, one.z = self.there[0], self.there[1] - 62 - up, -up
        self.tip.show()
        sign = KeyPlate("click" if self.by_mouse else "space", "Header", now=False, x=self.there[0], y=self.there[1] - 112)
        b.toss(self.there[0], self.there[1], far, 96, z=50)
        g.toss(g.x, 238, 0.8, 0)
        self.after(0.35, self.slow, 1.9, b, 0.4)
        self.head = None
        while self.time < self.meets + 0.3 + 0.05 * self.easy and self.head is None:
            opens(16 + 24 * clamp((self.meets - self.time) / far, 0, 1), *rings)
            sign.show("click" if self.by_mouse else "space", "Header", self.meets - self.time < 0.3)
            yield
        for one in rings + (small,):
            one.remove()
        sign.remove()
        if self.head is None or self.head > 0.36 + 0.05 * self.easy:
            yield from self.no_header()
        elif abs(self.head) < 0.2:
            yield from self.smash()
        else:
            yield from self.with_the_tail()
        self.result()

    meets, head, time_is_up, blown = 0, None, False, False

    def header(self):
        early = self.meets - self.time
        if self.head is None and early < 0.75:
            self.head = early

    def smash(self):
        """The best picture we have: the ball in the corner of the net, at night, in the rain."""
        b, t = self.ball, self.thor
        self.state = "over"
        self.job("What a header!")
        t.play("duck", stay=True)
        t.toss(self.there[0] - 20, self.there[1], 0.12, 10, z=34)
        # right in front of his forehead, or he's in the way of what he hits
        b.toss(self.there[0] + 14, self.there[1] + 3, 0.12, 0, z=52)
        yield 0.12
        self.sound("kick")
        self.freeze(0.12)
        self.flashes()
        self.score += 1
        big = Actor("net-night", 320, 342, layer="screen", shadow=False)
        self.sound("net")
        self.cheer([])
        self.shake(9, 0.6)
        self.speakers = [big]
        self.growl()
        yield 1.25
        big.remove()
        yield from self.in_the_net()

    def with_the_tail(self):
        """Too early or too late, and then it's his tail that does it. It rolls over the line very slowly."""
        b, t, g = self.ball, self.thor, self.goalie
        self.state = "over"
        self.job("Your tail got it!")
        t.play("duck", stay=True)
        t.toss(self.goal_at - 60, self.there[1] + 6, 0.5, 26)
        yield b.toss(self.there[0] + 4, self.there[1] + 4, 0.35, 0)
        self.sound("tap")
        self.float("The tail!", b, "good")
        self.throws_herself(g, g.x - 20, g.y - 6, 0.25, 6)
        g.until = self.time + 9
        g.thump(2)
        for n in range(5):
            self.sound("tap")
            yield b.toss(b.x + 27, b.y, 0.34, 5)
        self.score += 1
        self.cheer([])
        self.growl()
        self.banner("It's in!", "%d to %d" % (self.score, self.theirs), 1.2)
        yield from self.in_the_net()

    def no_header(self):
        b, g = self.ball, self.goalie
        self.state = "over"
        self.job("Too early!" if self.head else "Too late!")
        if self.head:
            self.thor.jump(26, 0.45)
        g.jump(20, 0.4)
        self.sound("catch")
        b.toss(g.x - 12, g.y, 0.2, 4, z=34)
        yield 1
        if self.score > self.theirs:
            # and it doesn't even matter
            self.whistle(3)
            self.blown = True
            self.job("We won anyway!")
            self.cheer([])
            yield from self.on_their_stomachs()

    def in_the_net(self):
        b, g = self.ball, self.goalie
        b.x, b.y, b.z = self.goal_at + 40, 246, 0
        g.x, g.y, g.z, g.until, g.picture = self.goal_at + 14, 262, 0, self.time + 99, "their_keeper_dive_6"
        self.goal_side.wiggle()
        for i, m in enumerate(self.ours):
            m.x = self.goal_at - 90 - 46 * i
        yield from self.on_their_stomachs()

    def on_their_stomachs(self):
        """All of them slide to the stand through the water."""
        self.joy = 4
        for i, m in enumerate(self.ours):
            m.stop()
            m.z, m.y = 0, 210 + 24 * i
            if i == 1:
                m.play("duck", stay=True)
            else:
                m.joint, m.angle, m.picture = "bottom", 80, m.look + "_6"
            m.glide(m.x - 130, m.y - 26 + 6 * i, 1.5)
            self.after(0.2 * i, self.burst, "drops", m, 10)
        for n in range(8):
            self.burst("hearts", (self.camera + random.randint(60, 580), random.randint(90, 170)), 6)
            self.burst("drops", (random.choice(self.ours).x, 230), 5)
            yield 0.22

    def is_tied(self):
        """The first star is his the moment nobody's ahead of him, and nobody takes it away again."""
        if self.score >= self.theirs and not self.tied:
            self.tied = True
            self.earn(1)

    def result(self):
        if self.over:
            return
        if not self.blown:
            self.whistle(3)
        more, n = self.score - self.theirs, self.earned()
        for i in range(n):
            self.earn(i + 1)
        self.finish(("We won %d to %d!" if more > 0 else "We lost %d to %d." if more else "It's a tie, %d to %d.") % (self.score, self.theirs),
                    self.in_words(), stars=n)

    def in_words(self):
        """Two of them can slide at the same ball, and that's still only one close pass."""
        n, close = self.many, min(self.closes, self.many)
        if n < 2:
            return "You passed the ball once." if n else "You never passed the ball."
        if self.tied and self.score < self.theirs:
            return "It was tied before that, so you keep the star. You passed the ball %d times." % n
        return "You passed the ball %d times, and %s really close." % (n, "%d of them were" % close if close > 1 else "one of them was" if close else "none of them was")

    def earned(self):
        more = self.score - self.theirs
        return 3 if more > 2 else 2 if more > 0 else 1 if self.tied or not more else 0

    # ---- behind the start sign

    def demo(self):
        yield self.until(lambda: self.state == "runs")
        for n in range(20):
            yield self.until(lambda: self.state != "runs" or [r for r in self.them if not r.beaten and r.lane == self.lane and 0 < self.when(r) < 0.3], 3)
            if self.state == "box":
                yield self.tap("up" if self.lane else "down")
                yield 0.1
                yield self.tap("space")
                yield 2
            else:
                yield self.tap(random.choice(["up", "down"]) if self.lane == 1 else "up" if self.lane else "down")
                yield 0.3
