"""Soccer, the fourth year. The state final is 0 to 0, and Thor stands in the goal. Like on TV it's seen from three sides: from behind our goal, from the front and from the side."""
import math
import random

from minigame import Actor, Ball, KeyPlate, Line, Words, clamp, pictures

from pitch import Trail, ring
from run import LANES, Run

SIDE = ["red1", "red2", "red3", "red4", "red_keeper", "black1", "black2", "black3", "black4"]
pictures("boys-run.png", 48, 70, ["%s_%d" % (look, n) for look in SIDE for n in range(9)], whole=True)
pictures("reds.png", 48, 66, ["%s_%d_%d" % (look, size, n) for look in ("front1", "front2", "front3") for size in range(4) for n in range(7)], whole=True)
pictures("kicker.png", 48, 70, "ten ten_sees_left ten_sees_right ten_goes_left ten_goes_right", whole=True)
BACKS = ["back", "back2", "back3", "back4"]
pictures("back.png", 42, 63, BACKS)
pictures("heads.png", 118, 46, "yearbook1 yearbook2", whole=True)
DARK = ["dark%d" % n for n in range(12)]
pictures("fans-dark.png", 76, 72, DARK, whole=True)
pictures("goal_net.png", 339, 123, " ".join("net_%d" % i for i in range(21)), whole=True)
# what moves in the stadium by itself, all of it cut out of the painting
pictures("cloths-red.png", 688, 160, ["cloths_red_%d" % n for n in range(6)], whole=True)
pictures("cloths-night.png", 688, 160, ["cloths_night_%d" % n for n in range(6)], whole=True)
pictures("candles.png", 688, 126, "candles_0 candles_1 candles_2", whole=True)
pictures("towers.png", 688, 130, "towers_red towers_night", whole=True)
pictures("lamps.png", 688, 112, "lamps_on", whole=True)
pictures("clouds.png", 80, 24, "cloud_0 cloud_1", whole=True)
pictures("fires.png", 26, 36, ["fire_%d" % n for n in range(9)], whole=True)
BOWLS = 50, 113, 176, 258, 331, 425, 508, 578, 673      # where the fires burn on the wall
LIGHT = {"goal": 0, "front": 0.5, "side": 0.3}          # how dark it is, and then the fires shine

LEFT, RIGHT, LINE = 160, 480, 274                       # our goal, and we look out of it from behind
FAR = 320, 180                                          # their goal, all the way at the other end
SPOTS = (232, 217), (330, 210), (416, 219)              # where the three of them kick from. The one in the middle is number 10
FRONT = 194                                             # where the goal stands when we look at it from the front
MANY = 12, 23                                           # how many stops the first star and the last one need
CANDLES = (9, 111), (82, 124), (569, 126), (595, 129), (624, 131), (276, 133), (113, 134), (43, 136), (396, 137), (265, 138), (208, 140), (308, 141), (439, 142), (408, 145), (44, 152), (589, 152), (72, 155), (618, 156), (499, 157), (133, 160)
FLAGS = ["Offside! That goal doesn't count", "Handball! That goal doesn't count", "Offside again. It doesn't count", "He pushed somebody. It doesn't count"]
GROANS = ["Ow.", "That's your job.", "My stomach.", "Hello?", "You owe me one."]


class Final(Run):
    title = "State final"
    how = "You're our goalkeeper in the state final, and it's 0 to 0. Stop everything that comes. At the end you get a chance to win it."
    controls = [("arrows", "run"), ("space", "dive that way"), ("mouse", "run there, click to dive")]
    arrows_by = "mouse"
    goals = ("Stop 12 balls", "Win the final", "Win it with 23 stops")
    backs = [("stands-sky", -57, 0.2), ("stands-stone", 6, 0.75), ("stands-grass", 160, 1)]
    bounds = (0, 150, 30000, 298)
    sounds_like = "stadium"
    school = "The boys won state in 2013, 1 to 0. It was the first state title this school ever won."
    moves = ()
    others = ["red1", "red2", "red3", "red4"]
    spray = "dust"
    water = {"alpha": 0.45, "tint": "#0a1228"}
    lead, early = 250, 1.55

    def start(self):
        # the stadium in the evening and at night, a bit wider than the glass on every side
        self.stadium = [Actor(name, 320, -60 + n / 4, z=-402 + n / 4, layer="floor", shadow=False, alpha=0) for n, name in enumerate(("stadium-red", "stadium-night"))]
        self.view, self.night = "goal", False
        self.thor = Actor("thor", 320, LINE, face="north")
        self.them_far = [Actor(look + "_0_0", x, y, look=look, spot=(x, y), was=(x, y), size=0) for look, (x, y) in zip(("front1", "front2", "front3"), SPOTS)]
        self.posts = [Actor(look, x, 256, spot=(x, 256)) for look, x in (("back", LEFT - 30), ("back2", RIGHT + 30))]
        self.keeper = Actor("rival_keeper", FAR[0], FAR[1] + 2, scale=0.3, shadow=False)
        self.frame = Actor("goal", 320, 280, shadow=False)
        self.net = Actor("net-behind", 320, 281, layer="air", shadow=False)
        self.kids = [Actor("yearbook1", 56, 312, layer="air", shadow=False), Actor("yearbook2", 586, 312, layer="air", shadow=False)]
        self.lives_there()
        self.ours = [self.thor]
        for one in [self.thor] + self.them_far + self.posts:
            one.shadow = False
            self.wet(one, **self.water)
        self.ball = Ball("soccer_ball", 334, 214, gravity=260, springy=0.5, scale=0.45)
        self.ring = ring(20, "#ffe14d", 3)
        self.ring.alpha = 0
        self.trail = Trail("#fff3cf", 3, 0.3)
        self.angles = [Line([], "#fff3cf", 2, layer="floor", alpha=0) for _ in range(2)]
        self.stand(DARK, "stands-wall", 148, "#9a90a8")
        # the yearbook kids again, right at the edge of the field
        self.near = [Actor("yearbook%d" % (1 + n % 2), 0, 328 + 4 * (n % 2), layer="air", shadow=False) for n in range(4)]
        self.fires = [Actor("fire_0", 0, 162, z=39, shadow=False, shines=34) for _ in range(12)]
        self.only = {"goal": self.them_far + self.posts + self.kids + self.life + self.clouds + [self.keeper, self.frame, self.net], "side": self.fans + self.fence + self.fires}
        self.state, self.out, self.shown, self.lane, self.flying = "waits", False, True, 1, False
        self.stops = self.misses = self.balls = self.lies = self.flags = self.stays = self.again = 0
        self.comes_to, self.high, self.lands, self.rescue, self.from_y = 320, 30, 0, None, 214
        self.them, self.groups, self.won, self.hurt, self.gap = [], [], False, 0, 170
        # after every lost round it starts slower, and the key he needs hangs there for longer
        self.easy = min(3, self.lost_rounds)
        self.help, self.clean, self.came, self.slow_ones = 0.3 * self.easy, 0, 0, 0
        self.tired = 0
        self.tip = KeyPlate(None, "", self.thor, 0, -24)
        self.why, self.why_till = Words("", 320, 180, size=2, plate=True, color="#ff9d8a", layer="air", alpha=0), 0
        self.sees_from("goal")

    def sees_from(self, view):
        """Another camera. Whoever can only be seen from the other one is gone until it's their turn again."""
        self.view = view
        for name in self.only:
            for one in self.only[name]:
                one.alpha = 1 if name == view or name == "side" and view == "front" else 0
        for one in self.flashes:
            one.alpha = 0
        self.thor.shines = 0 if view == "goal" else 74
        for one in self.near:
            one.alpha = 1 if view == "side" else 0
        behind = view == "goal"
        for n, one in enumerate(self.stadium):
            one.alpha = 1 if behind and self.night == bool(n) else 0
        for name in ("stands-sky", "stands-stone", "stands-grass"):
            self.fade(name, 0 if behind else 1, 0)

    def black(self, view, seconds=0.35):
        self.darkness = 1
        yield seconds
        self.sees_from(view)
        self.darkness = LIGHT[view]

    # ---- what moves by itself

    def lives_there(self):
        """The cloths, the lights in the stand, the lamps and the clouds, each one right where it is in the painting."""
        def piece(name, order, low, **more):
            return Actor(name, 320, order, z=order - low, layer="floor", shadow=False, **more)
        self.clouds = [Actor("cloud_%d" % (n % 2), 0, -59, z=-59 - y, layer="floor", shadow=False, flip=n > 1, begins=x, quick=quick) for n, (x, y, quick) in enumerate([(300, 40, 5), (120, 58, 9), (660, 24, 4), (470, 50, 8)])]
        self.towers = [piece("towers_" + light, -58.5 + n / 4, 88) for n, light in enumerate(("red", "night"))]
        self.lamps = piece("lamps_on", -57, 70)
        self.cloths = [piece("cloths_%s_0" % light, -56.5 + n / 4, 168) for n, light in enumerate(("red", "night"))]
        self.candles = [piece("candles_%d" % n, -55, 194) for n in range(3)]
        self.life = [self.lamps] + self.towers + self.cloths + self.candles
        self.flashes = [Actor("flash", 0, -54, layer="floor", shadow=False, alpha=0, till=0) for _ in range(4)]

    def goes_on(self):
        """A windy evening, and nobody up there sits still."""
        now = self.time
        # the sun goes down while they play, and in the second half it's dark
        dusk = 1 if self.night else 0.7 * clamp((now - 10) / 30, 0, 1)
        for red, dark in (self.stadium, self.towers, self.cloths):
            red.alpha, dark.alpha = 1 if dusk < 1 else 0, dusk
        for one, light in zip(self.cloths, ("red", "night")):
            one.picture = "cloths_%s_%d" % (light, int(now * 7) % 6)
        self.lamps.alpha = 0.3 + 0.2 * math.sin(now * 2.1) + 0.15 * math.sin(now * 13)
        for n, one in enumerate(self.candles):
            one.alpha = 1 if math.sin(now * (11 if self.joy else 3.6) + n * 2.1) > 0 else 0
        for one in self.clouds:
            one.x, one.tint = (one.begins + now * one.quick) % 800 - 80, "#%02x%02x%02x" % tuple(int(255 - c * dusk) for c in (165, 160, 107))
        for one in self.flashes:
            if one.alpha and now > one.till:
                one.alpha = 0
            elif not one.alpha and random.random() < self.dt * (5 if self.joy else 0.35):
                x, y = random.choice(CANDLES)
                one.x, one.z, one.alpha, one.till = x + random.randint(-9, 9), -54 - y - random.randint(-4, 4), 1, now + 0.09
        for n, one in enumerate(self.kids):
            # they can't sit still either
            one.y = 312 + 1.6 * math.sin(now * 2.6 + n * 2)

    def burns(self):
        """Every bowl on the wall has a fire that never looks the same twice."""
        off = self.camera * 0.75
        for one in self.fires:
            one.alpha = 0
        for n, f in enumerate(self.fence):
            i = int(off // 688) + n
            for j, x in enumerate(BOWLS):
                x = f.x + (344 - x if f.flip else x - 344)
                if -40 < x - self.camera < 680:
                    one, step = self.fires[(i * 9 + (8 - j if f.flip else j)) % 12], int(self.time * 11 + j * 3.7)
                    one.x, one.picture, one.flip, one.alpha = x, "fire_%d" % ((step * 5 + j) % 9), (step + j) % 3 == 0, 1

    # ---- the key he needs right now hangs over his head

    def luck(self, went_well):
        self.clean = self.clean + 1 if went_well else 0
        self.help = clamp(self.help + (-0.12 if went_well else 0.2), -0.35 + 0.22 * self.easy, 1)

    def because(self, text):
        """What went wrong, big enough to read, over his head for a moment."""
        self.why.text, self.why.alpha, self.why_till = text, 1, self.time + 1
        self.why.x, self.why.y = clamp(self.thor.x, 220, 420), self.thor.y - (98 if self.view == "goal" else 78)

    def tells(self):
        """Once he can do it the key goes away, and it comes back when he misses one."""
        key, word, now = None, "", True
        self.tip.aside = 0, 0
        if self.time > self.why_till or self.state == "runs":
            self.why.alpha = 0
        if self.why.alpha:
            pass
        elif self.view == "side":
            if self.state == "ready":
                key, word = "space", "Kick"
            elif self.state == "runs" and self.came < 4:
                key, word, now = self.around_him()
        elif self.view == "front":
            # the first one is something new, so there he always gets to see it
            if self.leans and not self.jumped and (self.kick == 0 or self.clean < 1 or self.help > 0):
                key, word = "left" if self.side < 0 else "right", "Dive"
        elif self.time > self.lies and (self.clean < 4 or self.help > 0.2):
            key, word = self.to_the_ball()
        if self.by_mouse and key:
            key = self.for_the_mouse(key)
        self.tip.show(key, word, now)

    def for_the_mouse(self, key):
        """Whoever plays with the mouse sees a click, and it hangs where he has to click."""
        if self.view == "front":
            self.tip.aside = 96 * self.side, 53
        elif self.view == "goal" and key != "space":
            return key                                  # he goes after the mouse, and the arrow says which way
        elif key == "down":
            self.tip.aside = 0, 105
        return "click"

    def in_words(self, keys, mouse):
        return mouse if self.by_mouse else keys

    def to_the_ball(self):
        t, b, left = self.thor, self.ball, self.lands - self.time
        if self.state == "flies":
            far, up = self.comes_to - t.x, 0
            if abs(far) > 22 and left < 0.6 and abs(far) - 22 > 285 * max(0, left - 0.1):
                return "space", "Dive"
        elif self.state == "runner":
            far, up = b.x - t.x, t.y - b.y - 12
            if self.is_near():
                return "space", "Dive"
        elif self.state == "high":
            far, up = self.spot[0] - t.x, t.y - self.spot[1]
        else:
            return None, ""
        if abs(far) < 22 and abs(up) < 16:
            return None, ""
        if abs(far) > abs(up):
            return "left" if far < 0 else "right", "Run"
        return "up" if up > 0 else "down", "Run"

    def who_comes(self, lane):
        """The next one in this lane, and how long it takes."""
        soon, who = 9, None
        for r in self.them:
            when = self.when(r)
            if not r.beaten and -0.05 < when < soon and (r.lane == lane or r.kind == "follows" and not r.down):
                soon, who = when, r
        return soon, who

    def around_him(self):
        soon, who = self.who_comes(self.lane)
        if not who or self.thor.z > 2 or soon > self.early + 0.8 * max(0, self.help):
            return None, "", True
        best = max((i for i in range(3) if abs(i - self.lane) == 1), key=lambda i: min(2, self.who_comes(i)[0]))
        if who.kind != "follows" and self.who_comes(best)[0] > soon + 0.25:
            return "up" if best < self.lane else "down", "Go around", True
        return "space", "Hop", soon < 0.55

    # ---- the whole match

    def play(self):
        self.job("Keep the ball out of our goal!", "Run to the ring and stop it")
        yield 0.6
        self.whistle()
        # the first one is slow and comes nearly right at him
        yield from self.kicked(self.them_far[1], self.thor.x + 46, 30, 2)
        yield from self.kicked(self.them_far[0], 256, 44, 1.6)
        self.job("Keep the ball out of our goal!", self.in_words("Space dives that way", "Click where he should dive"))
        for n in range(3):
            yield from self.kicked(self.them_far[n], self.away(), random.randint(24, 72), 1.6 - 0.06 * n, random.choice([-50, 50]))
        self.shown = False
        self.job("Keep the ball out of our goal!", "Minute 71, still 0 to 0")
        for n in range(5):
            yield from self.passed()
        yield from self.alone()
        yield from self.penalty()
        yield from self.corners()
        yield from self.the_run()

    def away(self):
        """Somewhere in the goal where he'd have to run."""
        side = random.choice([-1, 1]) if abs(self.thor.x - 320) < 40 else 1 if self.thor.x < 320 else -1
        return 320 + side * random.uniform(56, 140)

    # ---- they kick from far away

    def kicked(self, who, x, z, seconds, bend=0, close=False):
        """One of them kicks, and we wait until it's over. What only bounces off his gloves gets kicked right back."""
        b = self.ball
        if self.state == "waits":
            b.put(who.x + 8, who.y + 2)
            b.scale = 0.45
        yield 0.2 if close else 0.4
        who.hop(9)
        yield 0.1
        self.flies(x, z, seconds * (1 + 0.45 * self.help), bend)
        yield self.until(lambda: self.state == "waits", 6)
        if self.again:
            yield from self.kicked_again()
        yield 0.1

    def kicked_again(self):
        """It's lying right in front of somebody."""
        self.again = 0
        b = self.ball
        who = min(self.them_far, key=lambda one: abs(one.x - b.x))
        yield who.glide(b.x - 8, b.y - 3, 0.16)
        self.state = "passes"
        side = -1 if self.thor.x > 320 else 1
        yield from self.kicked(who, 320 + side * random.uniform(20, 104), random.randint(16, 60), 0.95, 0, True)
        who.glide(who.spot[0], who.spot[1], 0.7)

    def passed(self):
        """It goes to somebody else first, and the kick comes right away."""
        b, n = self.ball, random.randint(0, 2)
        b.put(self.them_far[n].x + 8, self.them_far[n].y + 2)
        b.scale, self.state = 0.45, "passes"
        yield 0.18
        for _ in range(random.randint(1, 2)):
            n = random.choice([i for i in range(3) if i != n])
            to = self.them_far[n]
            self.sound("pass")
            yield b.glide(to.x + 8, to.y + 2, 0.34)
        yield from self.kicked(self.them_far[n], self.away(), random.randint(16, 72), 1.3, random.choice([-50, 0, 50]))

    def flies(self, x, z, seconds, bend=0):
        b = self.ball
        self.balls, self.state, self.rescue = self.balls + 1, "flies", None
        self.comes_to, self.high, self.from_y = x, z, b.y
        b.curl = 2 * bend / seconds / seconds
        b.send(x, LINE, seconds, z)
        self.lands = self.time + seconds
        self.sound("kick")
        self.burst("dust", b, 4)

    # ---- his hands

    by_mouse = False                                    # what he used last, so the keys he sees are the ones he has

    def update(self, dt):
        if self.arrows[0] or self.arrows[1]:
            self.by_mouse = False
        elif self.mouse_moved and self.state not in ("ready", "bends"):
            self.by_mouse = True
        self.trail.follows(self.ball if self.state in ("flies", "high", "bends") else None, dt)
        if self.view == "goal":
            self.in_the_goal(dt)
            self.joy = max(0, self.joy - dt)
            self.goes_on()
        else:
            self.stand_goes()
            self.burns()
            for n, one in enumerate(self.near):
                # they're closer than the grass, so they go by faster
                one.x = self.camera + (n * 236 + 40 * (n % 2) - self.camera * 1.3) % 944 - 140
        self.tired = max(0, self.tired - 0.35 * dt)
        if self.view == "side":
            self.runs(dt)
        self.copies_go()
        self.tells()

    def they_shuffle(self, dt):
        """Nobody on a field ever stands still."""
        b = self.ball
        if self.state in ("waits", "passes", "flies", "over") and not self.out:
            for n, one in enumerate(self.them_far):
                if not one.angle and abs(b.x - one.x) > 26:
                    # whoever hasn't got the ball looks for a better spot
                    one.x += clamp(one.spot[0] + 15 * math.sin(self.time * 0.8 + 2.4 * n) - one.x, -26 * dt, 26 * dt)
            for n, one in enumerate(self.posts):
                one.z = one.z if one.z > 3 else 1.5 * abs(math.sin(self.time * 3.1 + n))
            self.keeper.x = FAR[0] + 9 * math.sin(self.time * 1.7)
        for n, one in enumerate(self.them_far):
            moved = abs(one.x - one.was[0]) + abs(one.y - one.was[1])
            one.was = one.x, one.y
            if self.state not in ("runner", "scene") and not one.angle:
                one.picture = "%s_%d_%d" % (one.look, one.size, int(self.time * 10 + n * 2) % 6 + 1 if moved > 0.2 else 0)
        if self.state in ("waits", "passes", "flies", "over") and not self.out:
            for one in self.posts:
                if not one.angle:
                    one.x += clamp(one.spot[0] + clamp((b.x - one.spot[0]) * 0.12, -22, 22) - one.x, -30 * self.dt, 30 * self.dt)

    def in_the_goal(self, dt):
        t, b = self.thor, self.ball
        self.they_shuffle(dt)
        if self.time > self.lies and self.state not in ("over", "scene"):
            x, to = t.x, self.comes_to
            t.steer(285, (LEFT, min(LINE - 6, b.y + 10) if self.state == "runner" else 236 if self.out else LINE, RIGHT, LINE))
            if self.state in ("flies", "high") and self.arrows[0] and (x - to) * (t.x - to) <= 0 and x != to:
                # with the keys he stops for a moment right where it's coming, or he'd always run too far
                self.stays = self.time + 0.15
            if self.time < self.stays and self.state in ("flies", "high"):
                t.x = to
        if self.state == "flies":
            left = self.lands - self.time
            b.scale = 0.45 + 0.55 * clamp((b.y - self.from_y) / max(1, LINE - self.from_y), 0, 1)
            if self.shown or self.help > 0 or left < 0.7:
                self.ring.x, self.ring.y, self.ring.layer = self.comes_to, LINE - self.high, "air"
                self.ring.alpha = 1
            if left < 0.16 and not self.rescue:
                self.somebody_helps(left)
            if left <= 0:
                self.arrives()
        elif self.state == "high" and self.time >= self.lands:
            self.comes_down()

    def press(self, key):
        self.touched, self.by_mouse = key, False
        if self.state in ("ready", "bends", "asks"):
            return self.kicks_it(key)
        if self.view == "side":
            if key == "up":
                self.goes_to(self.lane - 1)
            elif key == "down":
                self.goes_to(self.lane + 1)
            elif key == "space":
                self.hops()
        elif self.view == "front" and key in ("left", "right"):
            self.dive(-1 if key == "left" else 1)
        elif key == "space":
            self.dive(self.arrows[0])

    def click(self, x, y, thing):
        self.touched, self.by_mouse = "click", True
        if self.state in ("ready", "bends", "asks"):
            return self.kicks_it("space")
        if self.view == "side":
            # on Thor himself, or on the sign over him while it says to hop
            high, wide = (106, 44) if self.tip.text == "[click] Hop" else (70, 24)
            if abs(x - self.thor.x) < wide and self.thor.y - high < y <= self.thor.y:
                return self.hops()
            i = 0 if y < 191 else 1 if y < 232 else 2
            if i == self.lane:
                return self.hops()
            return self.goes_to(self.lane + (1 if i > self.lane else -1))
        far = x - self.thor.x
        self.dive(0 if abs(far) < 26 else 1 if far > 0 else -1)

    def dive(self, way):
        t = self.thor
        if self.time < self.lies or self.state in ("over", "scene"):
            return
        front = self.view == "front"
        if front:
            return self.dives_at_it(way)
        coming = self.state in ("flies", "high") and self.lands - self.time < 0.6
        if not coming and self.state != "runner":
            # whoever just keeps jumping around doesn't get any help
            self.help = max(-0.35, self.help - 0.12)
            self.tired += 1
        to = self.ball.x if self.state == "runner" else self.comes_to
        if not way and (self.state == "runner" and self.is_near() or self.state == "flies" and coming and abs(to - t.x) > 26 and self.tired < 2):
            # without an arrow he throws himself to where the ball is
            way = 1 if to > t.x else -1
        if not way:
            self.lies = self.time + 0.12
            t.jump(48, 0.6)
            return
        far = (self.comes_to - t.x) * way
        # he throws himself as far as he has to when the ball's on that side
        far = clamp(far, 46, 128) if coming and far > 0 else 104
        self.throws_himself(way, clamp(t.x + way * far, LEFT - 8, RIGHT + 8), clamp(self.high - 14, 8, 58) if coming else 22, 0.62 if coming else 0.95)

    def throws_himself(self, way, x, high, lies):
        t = self.thor
        self.lies = self.time + lies
        t.stop()
        t.face = "east" if way > 0 else "west"
        t.play("duck", stay=True)
        t.toss(x, t.y, 0.3, high)
        self.sound("whoosh")
        self.after(0.31, self.burst, "dust", t, 7)
        self.after(lies - 0.03, self.stands_up)

    def stands_up(self):
        self.thor.stop()
        self.thor.face = {"goal": "north", "front": "south", "side": "east"}[self.view]
        self.thor.z = 0

    # ---- the ball gets there

    def extra(self):
        """How much bigger his hands are when it goes badly. Jumping around all the time doesn't count as that."""
        return 0 if self.tired > 2 else max(0, self.help)

    def covers(self, x, z):
        """Whether he's in the way. Flat in the air he's wide and not very high."""
        t, more = self.thor, 1 + 0.45 * self.extra()
        if t.playing:
            return abs(x - t.x) < 46 * more and z < 50 + t.z
        return abs(x - t.x) < 25 * more and z < 74 + t.z

    def arrives(self):
        b, x, z = self.ball, self.comes_to, self.high
        b.curl = self.ring.alpha = 0
        if self.covers(x, z):
            return self.stopped(x, z, not self.thor.playing)
        self.says_why(self.time < self.lies)
        self.luck(False)
        self.streak, self.misses = 0, self.misses + 1
        self.state = "over"
        if self.rescue == "post":
            self.off_the_post(x, z)
        elif self.rescue and self.rescue != "flag":
            m = self.rescue
            self.sound("knock")
            m.say(GROANS[self.misses // 3 % len(GROANS)], 1.3)
            self.falls(m, 1 if m.x < 320 else -1, 0.8)
            m.glide(m.spot[0], m.spot[1], 1)
            b.send(x + random.choice([-80, 80]), 216, 0.7)
        else:
            self.sound("net")
            self.sound("groan")
            b.toss(x, LINE + 6, 0.3, 4)
            self.whistle()
            self.news(FLAGS[self.flags % len(FLAGS)], 1.8)
            self.flags += 1
        self.after(0.75, self.waits)

    def says_why(self, early):
        """What went wrong, right over his head, and after two in a row the line on top says what helps."""
        self.because("Too early!" if early else "Too late!")
        self.slow_ones += 1
        if self.slow_ones == 2 and not self.out:
            self.job("Run as soon as the ring is there!", self.in_words("Too far away? Then dive with Space", "Too far away? Then click to dive"))

    def off_the_post(self, x, z):
        self.sound("clang")
        self.shake(6)
        self.why.text += " But it hit the post"
        self.burst("sparks", (x, LINE - z), 8)
        self.ball.send(clamp(x, 230, 410), 210, 0.7)

    def somebody_helps(self, left):
        """When he won't get there, it hits the post or somebody else, or it was offside. It stays 0 to 0 until the end."""
        t, x = self.thor, self.comes_to
        self.rescue = "flag"
        if abs(x - t.x) < 44:
            return
        if self.misses % 3 == 1 and abs(x - 320) > 60:
            self.rescue, self.comes_to = "post", LEFT if x < 320 else RIGHT
            self.ball.curl = 0
            self.ball.send(self.comes_to, LINE, max(0.05, left), self.high)
        elif self.misses % 3 != 0:
            self.rescue = self.posts[x > 320]
            self.rescue.glide(x, LINE - 4, 0.14)

    def waits(self):
        if self.state == "over":
            self.state = "waits"
            self.ball.stop()

    def counts(self, at, text):
        """One more that didn't go in."""
        self.stops += 1
        self.slow_ones = 0
        self.luck(True)
        self.score = self.stops
        self.good(at, 1, text)
        self.score = self.stops
        if self.stops == MANY[0]:
            self.earn(1)
        self.goal(min(self.stops, MANY[1]), MANY[0] if self.stops < MANY[0] else MANY[1])
        self.joy = 0.8
        kid = random.choice(self.kids)
        if self.view == "goal":
            # one of the yearbook kids takes a picture
            self.burst("stars", (kid.x + random.randint(-30, 30), 266), 9)
        self.sound("shutter")

    def stopped(self, x, z, holds):
        """He has it, or he got a hand on it."""
        b, t = self.ball, self.thor
        self.state = "over"
        self.counts((x, LINE - z - 16), "Got it!" if holds else random.choice(["Out!", "No!", "Fingertips!"]))
        self.sound("catch" if holds else "knock")
        self.freeze(0.05 if holds else 0.09)
        self.shake(3 if holds else 5, 0.2)
        self.burst("stars", (x, LINE - z), 8)
        if self.stops % 6 == 0:
            random.choice(self.them_far).say(random.choice(["Come on.", "Who is that?", "Again?"]), 1.2)
        if holds:
            b.put(t.x + 4, t.y - 2, 34)
            self.after(0.24, self.throws)
            self.after(0.62, self.waits)
        else:
            self.again = not self.shown and self.view == "goal" and not self.out
            b.send(clamp(x + (1 if x > t.x else -1) * random.randint(10, 60), 200, 440), 228, 0.45)
            self.after(0.46, self.waits)

    def throws(self):
        """Back out to the field."""
        if self.state == "over":
            self.thor.hop(8)
            self.ball.grow(0.4, 0.45)
            self.ball.toss(random.randint(240, 400), 200, 0.5, 60)

    # ---- somebody comes all alone

    def alone(self):
        """He runs out, and the goal behind him gets smaller and smaller."""
        self.job("Run out and make the goal small!", "Dive when he's right in front of you")
        self.sound("runners")
        self.out = True
        for n, side in enumerate((-1, 1, -1)):
            yield from self.comes_alone(self.them_far[1 + side], side, (2.9, 2.3, 2)[n] + 0.6 * max(0, self.help), n == 2)
        for a in self.angles:
            a.alpha = 0

    def is_near(self):
        """Close enough to take the ball off his feet."""
        t, b, more = self.thor, self.ball, 1 + 0.35 * max(0, self.help)
        return abs(t.x - b.x) < 58 * more and abs(t.y - b.y) < 34 * more

    def comes_alone(self, who, side, seconds, last):
        t, b = self.thor, self.ball
        # he has to be on his feet again, or the last dive would count for this one too
        yield self.until(lambda: not t.playing, 1.2)
        self.state, gone = "runner", 0
        x0, y0, x1, y1 = 320 + side * 150, 214, 320 + side * 46, 258
        who.x, who.y = x0, y0
        b.scale = 0.6
        self.grabbed = False
        while gone < seconds:
            gone += self.dt
            k = gone / seconds
            who.x, who.y = x0 + (x1 - x0) * k + 10 * math.sin(gone * 6), y0 + (y1 - y0) * k
            who.size = min(3, int(k * 4))
            who.picture = "%s_%d_%d" % (who.look, who.size, 1 + int(gone * 11) % 6)
            b.x, b.y, b.z, b.scale = who.x - side * 6, who.y + 7, 2 * abs(math.sin(gone * 9)), 0.6 + 0.35 * k
            for a, post in zip(self.angles, (LEFT, RIGHT)):
                a.points, a.alpha = [(post, LINE), (b.x, b.y - 4)], 0.8
            if t.playing and self.is_near():
                self.grabbed = True
                break
            if t.playing and self.time > self.lies - 0.5:
                # too early, and it goes right over him
                break
            yield
        for a in self.angles:
            a.alpha = 0
        self.state = "over"
        if self.grabbed:
            b.x, b.y, b.z = t.x, t.y - 1, 12
            self.sound("catch")
            self.counts((b.x, b.y - 50), "It's yours!")
            self.freeze(0.09)
            self.burst("dust", t, 10)
            if last:
                yield from self.over_his_tail(who, side)
                return
            who.jump(46, 0.6)
            who.glide(who.x - side * 90, who.y - 6, 0.6)
        else:
            # into the bigger half, and whoever stands far out covers more of it
            way = 1 if RIGHT - t.x > t.x - LEFT else -1
            to = (RIGHT if way > 0 else LEFT) - way * 14
            who.hop(8)
            self.sound("kick")
            wide = 34 + (LINE - t.y) * 1.1
            stands = abs((b.x + (to - b.x) * 0.5) - t.x)
            if stands < wide * (1 + 0.4 * max(0, self.help)) and not t.playing:
                yield b.toss(t.x, t.y, 0.2, 8, z=20)
                self.sound("knock")
                self.counts((b.x, b.y - 50), "Blocked!")
                self.freeze(0.08)
                b.send(b.x - way * 120, 214, 0.6)
            else:
                yield b.toss(LEFT if way < 0 else RIGHT, LINE, 0.4, 20, z=30)
                self.misses += 1
                self.says_why(t.playing)
                self.luck(False)
                self.off_the_post(LEFT if way < 0 else RIGHT, 30)
            if last:
                yield from self.over_his_tail(who, side)
                return
        yield 0.5
        who.size, who.picture = 0, who.look + "_0_0"
        who.glide(who.spot[0], who.spot[1], 0.8)
        yield 0.25

    def over_his_tail(self, who, side):
        """A real rule: with a yellow card everybody has to leave the field, and only the goalkeeper can stay."""
        t = self.thor
        yield who.glide(t.x - side * 44, t.y + 6, 0.3)
        who.angle = -80 * side
        who.thump(4)
        self.whistle(2)
        who.say("The tail!", 1.4)
        c = Actor("yellow-card", t.x + side * 34, t.y, z=66, layer="screen", shadow=False)
        c.pop(1.7)
        self.news("Yellow card! Only keepers can stay", 1.7)
        yield 1.7
        self.news("But they get a penalty", 1.4)
        yield 0.9
        c.remove()
        who.angle, who.size, who.picture = 0, 0, who.look + "_0_0"
        who.x, who.y = who.spot
        self.out = False

    # ---- the penalty, seen from the other side

    def penalty(self):
        t, b = self.thor, self.ball
        self.night = True
        yield from self.black("front")
        self.state = "scene"
        t.stop()
        t.x, t.y, t.face, t.z = 320, FRONT, "south", 0
        self.net_front = Actor("net_0", 320, FRONT - 1, shadow=False)
        self.goal_front = Actor("goal", 320, FRONT, shadow=False)
        # the lines on the grass, the way they are in front of every goal
        self.chalk = [Line(points, "#c3d3c4", 2, layer="floor", alpha=0.5) for points in ([(-30, 197), (670, 197)], [(112, 197), (84, 236), (556, 236), (528, 197)], [(312, 262), (328, 262)])]
        self.kicker = k = Actor("ten", 320, 296, joint="bottom", shadow=False, shines=66)
        self.wet(k, **self.water)
        self.job("Penalty! Dive where he leans", self.in_words("Left or right, but wait until he leans", "Click left or right of you, but wait until he leans"))
        b.stop()
        b.x, b.y, b.z, b.scale = 320, 262, 0, 1
        self.beats = True
        self.run(self.heart())
        side = random.choice([-1, 1])
        yield k.glide(320 - side * 26, 306, 0.9)
        for n in range(3):
            yield from self.kicks_a_penalty(side, n)
            side = -side if random.random() < 0.7 else side
        self.beats = False
        yield 0.3
        for one in [self.net_front, self.goal_front, k] + self.chalk:
            one.remove()

    beats = leans = False
    kick = 0
    jumped = None

    def heart(self):
        """You hear it, and with every beat it gets darker around the two of them for a moment."""
        fast = 0.9
        while self.beats:
            self.sound("heartbeat")
            self.darkness = LIGHT["front"] + 0.14
            yield 0.2
            if self.beats:
                self.darkness = LIGHT["front"]
            yield fast - 0.2
            fast = max(0.42, fast - 0.05)

    def kicks_a_penalty(self, side, n):
        t, b, k = self.thor, self.ball, self.kicker
        self.state, self.jumped, self.side = "penalty", None, side
        # whoever just missed one gets more time to see where he leans
        self.kick, lean = n, (1.1 if self.clean < 1 else (1.05, 0.9, 0.75)[n]) + 0.3 * max(0, self.help)
        self.kick_at = self.time + lean + (0.75, 0.5, 0.45)[n]
        x = k.x
        while self.time < self.kick_at:
            left = self.kick_at - self.time
            self.leans = left < lean
            if left < lean + 0.4:
                # he looks where it doesn't go
                k.picture = "ten_sees_right" if side < 0 else "ten_sees_left"
            if left < lean:
                k.picture = "ten_goes_left" if side < 0 else "ten_goes_right"
                # his body already knows where it's going
                k.angle += (13 * side - k.angle) * 0.2
                k.x = x + (320 - 6 * side - x) * (1 - left / lean)
                k.y = 306 - 18 * (1 - left / lean)
            if self.jumped and self.jumped[1] < self.kick_at - lean:
                # too early, and he can still change his mind
                self.side = side = -self.jumped[0]
            yield
        self.leans = False
        self.sound("kick")
        k.hop(8)
        self.burst("dust", b, 8)
        to, high = 320 + side * 112, 40
        self.state = "over" if self.jumped else "penalty"
        self.slow(0.7, b, 0.5)
        b.toss(to, FRONT, 0.55, 20, z=high)
        b.grow(0.72, 0.55)
        yield 0.5
        well = self.jumped and self.jumped[0] == side
        self.state = "over"
        if well:
            self.sound("knock")
            self.freeze(0.13)
            self.shake(6, 0.3)
            self.burst("stars", (to, FRONT - 40), 12)
            self.counts((to, FRONT - 66), ("Fingertips!", "Again!", "And again!")[n])
        else:
            self.misses += 1
            self.luck(False)
            self.sound("clang")
            self.shake(7, 0.3)
            self.burst("sparks", (320 + side * 160, FRONT - 40), 8)
            self.because("Too late!" if not self.jumped else "Too early!" if self.jumped[1] < self.kick_at - lean else "The other way!")
        if n < 2:
            b.grow(1, 0.5)
            b.toss(320 + side * 20, 264, 0.55, 40)
            k.angle, k.picture = 0, "ten"
            k.glide(320 + side * 20, 304, 0.5)
            yield 0.42
            self.stands_up()
            t.glide(320 + side * 20, FRONT, 0.25)
            self.job("He kicks it again!", "Dive where he leans")
        else:
            b.toss(320 + side * 330, 230, 0.7, 60)
            k.angle, k.picture = 0, "ten"
            k.say("How?", 1)
            yield 0.8
            self.stands_up()

    def dives_at_it(self, way):
        if self.jumped or self.state != "penalty":
            return
        if not way:
            way = -1 if self.mouse and self.mouse[0] < 320 else 1
        self.jumped = way, self.time
        self.throws_himself(way, 320 + way * 96, 34, 1.1)

    # ---- corners at night

    def corners(self):
        yield from self.black("goal")
        t, b = self.thor, self.ball
        t.stop()
        t.x, t.y, t.face = 320, LINE, "north"
        b.stop()
        self.out, self.state, self.shown = True, "waits", True
        self.job("Corner kick! Run to the ring", "Only you can catch it with your hands")
        for n in range(8):
            yield from self.corner(1.75 - 0.075 * n, n)
        yield from self.the_last_one()

    def corner(self, seconds, n):
        """It comes from the side and high, and the ring shows where it's coming down."""
        b, side = self.ball, 1 if n % 2 else -1
        x, y = clamp(self.thor.x + random.choice([-1, 1]) * random.randint(70, 130), 205, 435), random.randint(240, 264)
        b.curl, b.scale = 0, 0.8
        b.put(320 + side * 350, 240, 10)
        self.balls, self.state, self.spot = self.balls + 1, "high", (x, y)
        seconds *= 1 + 0.35 * self.help
        b.send(x, y, seconds, 62)
        self.lands, self.comes_to = self.time + seconds, x
        self.sound("kick")
        self.ring.x, self.ring.y, self.ring.alpha, self.ring.layer = x, y, 1, "floor"
        # all of them run there, and everybody jumps
        for i, one in enumerate(self.them_far + self.posts):
            one.glide(x + (-34, 6, 42, -72, 78)[i], 232 + (-4, -12, -6, 0, -1)[i], seconds)
            if one.picture[:5] == "front":
                one.picture = "%s_1_0" % one.look
            self.after(seconds - 0.2, one.jump, 26, 0.5)
        self.header = self.them_far[0]
        yield self.until(lambda: self.state == "waits", 6)
        self.ring.alpha = 0
        yield 0.12

    def comes_down(self):
        """He has to be right there, or one of them gets it with his head."""
        t, b = self.thor, self.ball
        x, y = self.spot
        self.ring.alpha = 0
        near = 36 * (1 + 0.35 * self.extra()) * (0.6 if t.playing else 1)
        if abs(t.x - x) < near and abs(t.y - y) < near * 0.8:
            t.jump(14, 0.4)
            return self.stopped(x, LINE - y + 52, True)
        self.sound("knock")
        self.shown = True
        self.because("Too late!")
        self.from_y, self.high = y, random.randint(20, 60)
        self.comes_to = clamp(x + (1 if t.x < x else -1) * random.uniform(20, 60), LEFT + 14, RIGHT - 14)
        self.state, self.rescue = "flies", None
        b.send(self.comes_to, LINE, 0.6 + 0.2 * max(0, self.help), self.high)
        self.lands = self.time + 0.6 + 0.2 * max(0, self.help)

    def the_last_one(self):
        """Their goalkeeper comes along too, and so nobody is in their goal."""
        t, b, k = self.thor, self.ball, self.keeper
        self.state = "scene"
        self.whistle()
        self.job("Look, their goalkeeper left his goal!")
        k.glide(352, 232, 1.6)
        k.grow(0.9, 1.6)
        for i, one in enumerate(self.them_far):
            one.glide(230 + 74 * i, 226 + 6 * (i % 2), 1.2)
        yield 1.5
        b.scale = 0.85
        b.put(-30, 240, 10)
        self.sound("kick")
        x, y = clamp(t.x, 240, 400), clamp(t.y, 250, 264)
        t.go_to(x, y)
        b.send(x + 8, y, 1.7, 56)
        self.after(0.9, self.slow, 1.4, b, 0.35)
        yield 1.25
        for one in self.them_far + self.posts + [k]:
            one.jump(30, 0.7)
        t.jump(18, 0.7)
        yield 0.45
        b.stop()
        self.sound("catch")
        self.freeze(0.2)
        self.shake(5, 0.3)
        self.counts((t.x, t.y - 80), "GOT IT!")
        t.lift(b)
        yield 0.5
        k.say("Oh no.", 1.4)
        self.job("Nobody's in their goal!")
        yield 1

    # ---- the goalkeeper runs over the whole field

    def the_run(self):
        t, b, k = self.thor, self.ball, self.keeper
        yield from self.black("side")
        t.drop()
        b.stop()
        b.scale, b.z, b.shadow = 1, 0, True
        self.state, self.lane, self.far, self.pace, self.hurt = "runs", 1, 250, 150, 0
        if self.stops < MANY[0] - 2:
            # whoever stopped only a few has them right behind him, so nobody wins it without looking
            self.hurt = 2
        self.jumped_at = self.moved = -9
        self.from_lane = LANES[1]
        t.face, t.z, t.y = "east", 0, LANES[1]
        self.goal_at = 99999
        self.friend = None
        self.pack, self.lines_there = [], []
        for i in range(7):
            look = ("red_keeper", "red1", "red2", "red3", "red4", "red2", "red1")[i]
            y = (LANES[1], LANES[0] - 2, LANES[2] + 2, LANES[1] - 14, LANES[0] + 14, LANES[2] - 12, LANES[1] + 10)[i]
            m = Actor(look + "_1", 0, y, look=look, far=0, was=(0, y), back=(0, 30, 18, 58, 86, 74, 104)[i], beat=random.uniform(0, 6), shadow=False)
            self.pack.append(m)
            self.wet(m, **self.water)
        self.gap = 178
        self.job("Run! Kick it into the empty goal", self.in_words("Up and down go around them, Space hops", "Click a free row, or click Thor to hop"))
        self.chalks([(330, 0)])
        self.sound("gasp")
        self.run(self.roars())
        for n, one in enumerate(self.waves()):
            if one:
                self.comes(*one)
                self.came += 1
                yield 1.2 - 0.025 * n + 0.35 * max(0, self.help)
            else:
                yield from self.one_two()
            if self.state == "caught":
                return
        yield 0.5
        self.goal_at = self.far + 900
        self.chalks([(self.goal_at - 330, 0)])
        self.goal_side = Actor("goal-side", self.goal_at + 34, LANES[2] + 9, shadow=False)
        yield self.until(lambda: self.far > self.goal_at - 470 or self.state == "caught", 14)
        if self.state != "caught":
            yield from self.empty_goal()

    def chalks(self, where):
        """The lines on the grass, so you see how far he has come: our box, the halfway line with its circle, and their box."""
        for old in [one for one in self.lines_there if one.points and max(p[0] for p in one.points if p) < self.camera - 60]:
            self.lines_there.remove(old)
            old.remove()
        for x, wide in where:
            low = [(x + 14, 169), (x - 26, 312)]
            if wide:
                low += [None] + [(x - 6 + wide * math.cos(n * math.pi / 14), 240 + 42 * math.sin(n * math.pi / 14)) for n in range(29)]
            self.lines_there.append(Line(low, "#c3d3c4", 3, layer="floor", alpha=0.5))

    lines_there = ()

    def waves(self):
        """Who comes toward him. Nobody of ours is up there to pass to, so he has to do it himself."""
        return [[("stays", 0, 0)], [("stays", 0, 0), ("stays", 1, 0.05)], [("follows", 0, 0)], [("stays", 0, 0), ("stays", 1, 0), ("stays", 2, 0.04)], [("stays", 0, 0), ("stays", 2, 0.05)],
                None, [("follows", 0, 0), ("stays", 1, 0.1)], [("stays", 0, 0), ("stays", 1, 0.03)], [("follows", 0, 0)], [("stays", 0, 0), ("stays", 1, 0), ("stays", 2, 0.04)], [("stays", 0, 0), ("stays", 1, 0.04)]]

    def one_two(self):
        """Four of them stand there like a wall. A friend of his gets the ball for a moment, and Thor goes over all of them."""
        t, b = self.thor, self.ball
        yield self.until(lambda: not self.them or self.state != "runs", 2)
        if self.state != "runs":
            return
        top = self.lane != 0
        y = LANES[0] - 6 if top else LANES[2] + 4
        f = self.friend = Actor("black1_0", self.camera - 60, y, look="black1", far=0, was=(0, 0), shadow=False)
        self.wet(f, **self.water)
        f.say("Here!", 0.9)
        gone, ahead = 0, self.camera - 60 - self.far
        while gone < 0.9:
            # he comes from behind and runs faster than everybody
            gone += self.dt
            k = min(1, gone / 0.9)
            f.x = self.far + ahead + (96 - ahead) * k * (2 - k)
            self.steps(f, ["black1_%d" % n for n in range(9)], 11)
            yield
        # they leave the edge open where his friend runs
        wall = [Actor(look + "_0", self.far + 660 + 12 * i, (222 if top else 184) + 22 * i, look=look, flip=True, joint="bottom", shadow=False) for i, look in enumerate(("red2", "red1", "red3", "red4"))]
        for w in wall:
            self.wet(w, **self.water)
        self.state, self.typed, went, self.passed_it = "asks", None, None, False
        # they wait for him right at the halfway line
        self.chalks([(self.far + 700, 118)])
        self.job("Pass it and jump over them!", self.in_words("Space, before you're there", "Click, before you're there"))
        sign = KeyPlate("space", "Pass", f)
        while wall[0].x > self.far + 16:
            f.x = self.far + 96
            if went:
                sign.show()
            self.steps(f, ["black1_%d" % n for n in range(9)], 11)
            if self.typed and went is None:
                went, self.passed_it = self.time, True
                self.sound("pass")
                self.luck(True)
            if went:
                self.friend_has_it(went)
            if went and self.leaps == 1 and wall[0].x < self.far + 170:
                # he takes off so that he's right over them when he's at the top
                self.leaps, self.jumped_at = 1.7, self.time
                t.play("up")
                self.sound("whoosh")
                self.burst("dust", t, 14)
                self.after(0.12, self.slow, 1.3, t, 0.4)
            yield
        sign.remove()
        if went is None:
            self.loses(None)
        else:
            self.sound("whoosh")
            self.joy = 2
            self.float("What a jump!", (t.x, t.y - 100), "good")
        while self.state == "asks" and t.z > 6:
            f.x = self.far + 96
            self.steps(f, ["black1_%d" % n for n in range(9)], 11)
            if went:
                self.friend_has_it(went)
            yield
        self.leaps = 1
        if self.state == "asks":
            if went:
                self.sound("pass")
                yield b.glide(self.far + 70, t.y + 3, 0.16)
            self.state = "runs"
        self.run(self.goes_home(f, wall))
        if self.state != "caught":
            self.job("Run! Kick it into the empty goal", self.in_words("Up and down go around them, Space hops", "Click a free row, or click Thor to hop"))

    leaps = 1

    def friend_has_it(self, since):
        """The ball goes over to his friend, and then it stays at his feet."""
        b, f, k = self.ball, self.friend, clamp((self.time - since) / 0.28, 0, 1)
        x, y = self.far + 32, LANES[self.lane] + 3
        b.x, b.y, b.z = x + (f.x + 27 + 5 * abs(math.sin(self.time * 9)) - x) * k, y + (f.y + 4 - y) * k, 40 * k * (1 - k)

    def goes_home(self, f, wall):
        """The friend can't run that fast for long."""
        gone = 0
        while f.x > self.camera - 70:
            gone += self.dt
            f.x += 60 * self.dt
            self.steps(f, ["black1_%d" % n for n in range(9)], 9)
            yield
        for one in [f] + wall:
            one.remove()

    def roars(self):
        """The whole stadium stays on its feet."""
        while self.state in ("runs", "asks", "ready", "bends"):
            self.joy = 1
            yield 2.6

    turns, rash, rashes = 0, -9, 0

    def goes_to(self, lane):
        if self.state != "runs" or not 0 <= lane <= 2 or self.time < self.moved + 0.1:
            return
        for r in self.them:
            if not r.beaten and r.lane == self.lane and 0 < self.when(r) < 0.36:
                r.close = True
        self.turns += 1
        if self.turns > 3:
            # nobody can zigzag that much with a ball at his feet
            self.turns = 0
            self.float("Too many turns!", (self.thor.x, self.thor.y - 90), "bad")
            return self.loses(None)
        self.from_lane, self.moved, self.lane = self.thor.y, self.time, lane
        self.sound("pass")
        self.burst("dust", self.thor, 4)

    def hops(self):
        if self.state != "runs" or self.time < self.jumped_at + 0.95:
            return
        soon = 9
        for r in self.them:
            if not r.beaten and (r.lane == self.lane or r.kind == "follows"):
                soon = min(soon, max(0, self.when(r)))
                if 0 < self.when(r) < 0.4:
                    r.close = True
        if soon > 0.8:
            # whoever hops all the time gets slower, and they come closer
            self.rashes = self.rashes + 1 if self.time < self.rash + 3 else 0
            self.hurt += 0.6 + 0.4 * self.rashes
            self.rash = self.time
            self.pace *= 0.7
            self.float("Too early!", (self.thor.x, self.thor.y - 70), "bad")
        self.jumped_at = self.time
        self.sound("whoosh")
        self.burst("dust", self.thor, 6)

    def runs(self, dt):
        t, b = self.thor, self.ball
        if self.state == "scene" and not self.won:
            return
        fast = {"runs": (330 - 15 * self.easy) * (1 - 0.2 * max(0, self.help)), "asks": 330, "ready": 210, "bends": 60, "scene": 0}.get(self.state, 0)
        self.pace += clamp(fast - self.pace, -900 * dt, 420 * dt)
        self.turns = max(0, self.turns - 1.2 * dt)
        if self.pace > 100:
            # eight people run right behind him, and you can hear that
            self.heard("feet", 0.13)
        self.far = min(self.far + self.pace * dt, self.goal_at - 236)
        self.camera = min(self.far - self.lead, self.goal_at - 566)
        k = clamp((self.time - self.moved) / 0.14, 0, 1)
        self.flying = k < 1
        t.x, t.y = self.far, self.from_lane + (LANES[self.lane] - self.from_lane) * k
        up = clamp((self.time - self.jumped_at) / (0.6 if self.leaps == 1 else 0.85), 0, 1)
        t.z = 210 * self.leaps * up * (1 - up)
        if self.state in ("runs", "ready") or self.state == "asks" and not self.passed_it:
            b.x, b.y, b.z = t.x + 32 + 7 * abs(math.sin(self.time * 9)), t.y + 3, t.z * 0.9
        if self.state != "caught":
            self.gap += (150 + 28 * math.sin(self.time * 0.9) - 26 * self.hurt - self.gap) * min(1, dt * 2)
        for m in self.pack:
            if self.won:
                m.x -= 34 * dt
                m.picture, m.flip = m.look + "_%d" % (1 + int(self.time * 7 + m.beat) % 8), True
                continue
            m.x = self.far - self.gap - m.back + 6 * math.sin(self.time * 3 + m.beat)
            self.steps(m, [m.look + "_%d" % n for n in range(9)], 12)
        ahead, hurt = [one for one in self.them if not one.beaten], self.hurt
        self.they_come(dt)
        if self.hurt == hurt and self.state == "runs" and any(one.beaten for one in ahead):
            self.gets_past()
        if random.random() < dt * 10:
            self.burst("dust", (t.x - 10, t.y), 1)

    def gets_past(self):
        """Every one he gets past puts him a bit further ahead again."""
        if self.time > self.rash + 2:
            # somebody who only hops around stays where he is
            self.hurt = max(0, self.hurt - 0.4 - 0.1 * self.easy)

    def was_close(self, r):
        self.float("Close!", (self.thor.x + 50, self.thor.y - 100), "good")
        self.joy = 1
        self.sound("tap")

    def loses(self, r):
        """He stumbles, and all of them get closer."""
        t = self.thor
        self.hurt += 1
        self.came = 0
        self.help = min(1, self.help + 0.3)
        self.pace = 120
        self.freeze(0.06)
        self.shake(6, 0.25)
        self.sound("knock")
        t.wiggle()
        self.float("Whoa!", (t.x, t.y - 70), "bad")
        self.burst("dust", t, 10)
        if self.hurt > 4 + self.easy:
            self.state = "caught"
            self.run(self.caught())

    def caught(self):
        t, b = self.thor, self.ball
        self.sound("groan")
        b.toss(b.x + 120, b.y, 0.8, 30)
        t.play("duck", stay=True)
        for m in self.pack:
            m.hop(20)
        yield 1
        self.whistle(3)
        yield 0.8
        self.finish("0 to 0 after 80 minutes.", "It went into overtime, and then they won it.", "You stopped %d of their balls." % self.stops, stars=int(self.stops >= MANY[0]))

    def demo(self):
        for n in range(4):
            yield self.until(lambda: self.state == "flies", 3)
            t, dives = self.thor, n % 2
            way, far = "left" if self.comes_to < t.x else "right", abs(self.comes_to - t.x)
            yield self.hold(way, max(0.02, far - 70 if dives else far + 6) / 285)
            if dives:
                yield self.until(lambda: self.lands - self.time < 0.4, 2)
                self.hold(way, 0.3)
                yield 0.05
                yield self.tap("space")
            yield self.until(lambda: self.state != "flies", 3)

    # ---- the empty goal

    def empty_goal(self):
        """The last one runs back onto the line, and the ball has to go around him."""
        t, b = self.thor, self.ball
        for r in self.them:
            r.beaten = True
        self.last = m = Actor("red1_0", self.goal_at + 40, LANES[self.lane], look="red1", far=0, was=(0, 0), flip=True, shadow=False)
        self.wet(m, **self.water)
        m.glide(self.goal_at - 8, LANES[self.lane], 0.5)
        for again in (True, False):
            self.state, self.typed = "ready", None
            self.job("Kick it, and turn it around him!" if again else "Once more! Turn it around him!", self.in_words("Space, then up or down", "Click, then move the mouse up or down"))
            yield self.until(lambda: self.typed, 2.4 + self.easy)
            yield from self.bends_it(m)
            if abs(b.y - m.y) > 17:
                self.won = True
                yield from self.champions()
                return
            self.sound("knock")
            if again:
                # it bounces off him, right back to Thor
                self.state = "scene"
                self.float("Turn it more!", (m.x - 50, m.y - 84), "bad")
                yield b.toss(t.x + 34, t.y + 3, 0.7, 40)
        self.state = "over"
        m.say("Not today.", 1.4)
        b.toss(b.x - 140, b.y + 20, 0.7, 40)
        self.sound("groan")
        yield 1.4
        self.whistle(3)
        yield 0.6
        self.finish("0 to 0 after 80 minutes.", "It went into overtime, and then they won it.", "You stopped %d of their balls." % self.stops, stars=int(self.stops >= MANY[0]))

    def bends_it(self, m):
        """The ball flies slowly, and up and down bend it while it does."""
        t, b = self.thor, self.ball
        self.state, self.bent = "bends", 0
        t.hop(12)
        self.sound("kick")
        self.burst("dust", b, 10)
        x0, y0, x1, gone, long = b.x, b.y, self.goal_at + 22, 0, 1.25
        self.after(0.1, self.slow, 2.6, b, 0.42)
        sign = KeyPlate("up" if m.y > 236 else "down", "Turn it", b, 0, -34)
        while gone < long:
            gone += self.dt
            k = gone / long
            # with the mouse it bends to wherever that is
            want = self.arrows[1] or (clamp((self.mouse[1] - b.y) / 14, -1, 1) if self.mouse and self.by_mouse else 0)
            if want:
                self.bent += want * 105 * self.dt
            b.x, b.y = x0 + (x1 - x0) * k, clamp(y0 + self.bent, LANES[0] - 12, LANES[2] + 6)
            b.z = 46 * k * (1 - k) + 14 * k
            m.y += clamp(b.y - m.y, -34 * self.dt, 34 * self.dt) * (1 - 0.15 * self.easy)
            yield
        sign.remove()

    def fireworks(self):
        """Over the whole stadium, until the card comes."""
        for n in range(16):
            x = self.camera + random.randint(40, 600)
            self.burst(("stars", "sparks", "confetti")[n % 3], (x, random.randint(20, 90)), 16)
            self.burst("confetti", (self.camera + random.randint(60, 580), random.randint(40, 120)), 10)
            if n % 2 == 0:
                self.sound("firework")
            self.joy = 1
            yield 0.24

    def kicks_it(self, key):
        if key in ("space", "enter"):
            self.typed = True

    def champions(self):
        """There's no speaker in this stadium that growls, so Thor does it himself."""
        t, b, m = self.thor, self.ball, self.last
        self.state = "scene"
        # every light in the stadium goes on
        self.darkness = 0
        self.earn(2)
        if self.stops >= MANY[1]:
            # one after the other, or the row on top says he still has to win
            self.after(1.7, self.earn, 3)
        self.freeze(0.16)
        self.sound("net")
        self.cheer([])                                 # nobody jumps yet, you only hear them
        self.shake(9, 0.6)
        self.goal_side.wiggle()
        b.toss(b.x + 6, b.y, 0.4, 12)
        m.angle = 80
        self.joy = 9
        self.job("")
        self.banner("1 TO 0!", "We won state", 1.6)
        self.run(self.fireworks())
        yield 0.9
        t.play("shout", stay=True)
        t.say("GRRRRR", 1.6, big=True)
        self.sound("growl")
        friends = []
        for i in range(8):
            f = Actor("black%d_0" % (1 + i % 4), self.camera - 40 - 34 * i, LANES[i % 3], look="black%d" % (1 + i % 4), far=0, was=(0, 0), shadow=False)
            friends.append(f)
            self.wet(f, **self.water)
            to = t.x + (-52, 54, -22, 88, -84, 24, 118, -112)[i]
            f.flip = False
            f.glide(to, LANES[1] + (-26, -20, 26, 12, 14, 32, -18, -8)[i], 1 + 0.1 * i)
        for n in range(34):
            for f in friends:
                if n < 20 + 2 * friends.index(f):
                    self.steps(f, [f.look + "_%d" % i for i in range(9)], 11)
                else:
                    f.picture, f.flip = f.look + "_0", f.x > t.x
            if n % 6 == 0:
                self.shake(3, 0.15)
            yield 0.05
        t.stop()
        t.play("up", again=True)
        self.job("We won state!")
        for n in range(4):
            # a goalkeeper who scores gets thrown up in the air
            for f in friends:
                f.jump(16, 0.3)
            t.jump(64 + 16 * n, 0.66)
            self.shake(3, 0.12)
            yield 0.7
        self.whistle(3)
        yield 0.5
        self.finish("We won state!", "1 to 0, and the goalkeeper scored.", "You stopped %d of their balls." % self.stops)
