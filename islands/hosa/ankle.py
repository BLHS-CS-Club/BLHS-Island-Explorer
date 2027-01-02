"""Year 1. The bear from the island slipped on the ice, and his ankle is as big as a car.
First aid for an ankle has four letters, RICE, and every letter is something else for your hands."""
import math
import random

from giant import Bits, Face, Leg, soft
from minigame import Actor, Game, KeyPlate, Line, clamp, pictures, people
from ride import Ride

pictures("strips.png", 124, 24, "strip-1 strip-2 strip-3 strip-4 strip-5 strip-6 strip-7 strip-8")
FRIENDS = people("boy-teal-hat girl-rain-jacket boy-knit-hat girl-curls boy-red-hair")
PLACES = ((44, 262), (78, 276), (112, 262), (60, 290), (140, 288))
# what's hot on the ankle: to the side of its middle, and up from the sole
SPOTS = [(x, y) for y in (78, 102, 126) for x in (-34, 0, 34)]
WRAPS, FIRST, STEP = 7, 92, 13
# how long the ring of snow needs from his foot to Thor
RING = 0.45
pictures("caps.png", 64, 44, "cap-1 cap-2 cap-3", whole=True)


class Ankle(Game):
    title = "The Biggest Ankle"
    how = "The bear twisted his ankle. Rest it, ice it, wrap it, and then hold it up all the way down the mountain."
    controls = [("arrows", "move"), ("space", "hold on, throw, jump, pull"),
                ("mouse", "he follows it, click or hold the button like Space")]
    arrows_by = "mouse"
    goals = (370, 620, 840)
    scene = "pass"
    darkness = 0.06
    school = "HOSA meets in {where} on {days} from {time}."
    sounds_like = "summit"
    moves = []

    def start(self):
        self.snow = [Actor("flakes_far", 320, 343, layer="floor", shadow=False) for i in range(2)] + [Actor("flakes_near", 320, 500, layer="air", shadow=False) for i in range(2)]
        self.dents = [Actor("dent", x, 400, layer="floor", alpha=0.5, shadow=False) for x in (350, 520)]
        self.other = Leg(520, 222, 20, "sun")
        self.leg = Leg(350, 242, 0, "sun")
        self.face = Face(500, 246, "sun", z=330)
        self.down = 330                         # how high his chin should be
        self.pole = Actor("pole", 74, 232, shadow=False)
        self.flag = Actor("paw_flag", 78, 233, z=114, shadow=False, swings=4, joint="left")
        self.lantern = Actor("lit_lantern", 66, 233, z=84, shadow=False, shines=80, swings=5, joint="top")
        self.window = Actor(None, 608, 150, shines=90)
        self.ices, self.earned = {}, ""
        for i, c in enumerate("rice"):
            self.ices[c] = Actor("block_" + c, 226 + i % 2 * 35, 344, z=344 - 92 - i // 2 * 36, layer="floor", tint="#7fa6cc", alpha=0.9, shadow=False)
        self.names = FRIENDS
        self.friends = [Actor(p, x, y, face="east") for p, (x, y) in zip(FRIENDS, PLACES)]
        self.tips = [Actor("close_tip", x, 330, layer="air", flip=x > 300, shadow=False) for x in (-6, 646)]
        self.bits = Bits("snow_bit", 26)
        self.thor = Actor("thor", 226, 266, face="east")
        self.hanger = Actor("thor_hangs", 0, 268, joint="top", alpha=0, shadow=False)
        self.tuck = Actor("thor_tuck", 0, 268, joint="middle", alpha=0, shadow=False)
        self.mark = Actor(None, 262, 172)
        self.arrow = Actor(None, 350, 250, z=60)
        self.part, self.t = "wait", 0
        self.hang, self.reach, self.roll, self.way = None, 0, 0, 1
        self.swing = self.rising = self.turn = self.hung = self.lag = 0
        self.lift = self.jolt = 0
        self.ramp, self.follows = 90, False
        self.ride = None
        self.tip = KeyPlate(None, "", self.thor)
        self.learned = self.missed = 0

    def play(self):
        for part in (self.resting, self.icing, self.wrapping, self.tipping, self.riding):
            yield from part()

    # ---- what every part needs

    def points(self, n, at, text=None):
        self.score += n
        self.float(text or "+%d" % n, at, "good")

    def shows(self, key=None, word="", now=True, who=None, x=0, y=0):
        """The key he needs next, over his head or over somebody else."""
        self.tip.who, self.tip.aside = who or self.thor, (x, y)
        self.tip.show(key, word, now)

    def pops(self, c):
        """A letter is done. It jumps out of the ice and shines."""
        block = self.ices[c]
        self.earned += c
        self.sound("glass")
        self.sound("right")
        block.tint, block.alpha, block.shines, block.lit = None, 1, 34, True
        block.pop(1.9)
        self.bits.spray(block.x, block.y - block.z - 14, 345, 6, 110, 120)
        self.cheer(self.friends)

    def holds_on(self):
        return self.held("space") or self.mouse_down

    def press(self, key):
        if key == "space":
            self.act()

    def click(self, x, y, thing):
        self.act()

    def act(self):
        if self.ride:
            self.ride.heave()
        elif self.part == "rest" and self.hang is None and not self.roll and not self.thor.z:
            self.thor.jump(46, 0.55)
            self.reach = 0.5
        elif self.part == "ice":
            self.throw()
        elif self.part == "wrap" and not self.roll and not self.thor.z:
            self.thor.jump(50, 0.8)
            self.sound("whoosh")

    def tumbles(self, way, seconds=0.75):
        """He rolls through the snow and can't do anything for a moment."""
        self.roll, self.way = seconds, way
        self.sound("sand")
        self.bits.spray(self.thor.x, self.thor.y - 14, self.thor.y + 2, 7, 90, 150, way * 90)

    def rolling(self, dt):
        """One step of that. True while he rolls."""
        self.tuck.alpha, self.thor.alpha = (1, 0) if self.roll else (0, 1)
        if not self.roll:
            return False
        self.roll = max(0, self.roll - dt)
        self.thor.x = clamp(self.thor.x + self.way * 170 * dt, 40, 600) if self.part == "rest" else self.thor.x
        self.tuck.x, self.tuck.y, self.tuck.z = self.thor.x, self.thor.y, 20 + 16 * abs(math.sin(self.roll * 9))
        self.tuck.angle += self.way * 620 * dt
        if not self.roll:
            self.tuck.alpha, self.thor.alpha = 0, 1
        return True

    def update(self, dt):
        self.t += dt
        for i, flakes in enumerate(self.snow):
            fast = 26 if i < 2 else 58
            flakes.z = 384 - (self.t * fast + i % 2 * 384) % 768 + (flakes.y - 342)
            flakes.x = 320 + 12 * math.sin(self.t * 0.6 + i // 2)
        self.bits.step(dt)
        if self.ride:
            return self.ride.step(dt)
        getattr(self, self.part)(dt)
        self.jolt = max(0, self.jolt - dt * 4)
        self.leg.z = 256 + self.lift + 5 * math.sin(self.jolt * 20) * self.jolt
        self.face.z = soft(self.face.z, self.down, dt, 5)
        self.face.look(self.thor.x, self.thor.y - 40, dt)
        for leg, dent in ((self.leg, self.dents[0]), (self.other, self.dents[1])):
            x, y = leg.spot(0, 6)
            dent.x, dent.z, dent.scale = x, 400 - leg.y - 14, clamp(1 - (leg.y - y) / 160, 0.4, 1)

    def wait(self, dt):
        pass

    # ---- R, REST: the foot swings, and whoever hangs on it slows it down

    def resting(self):
        self.part = "rest"
        self.call("REST.  Jump and hold on to his foot")
        self.point(self.arrow)
        held = 0
        # the first one is a small swing, and it waits till he has held on once
        for swing, seconds in ((11, 11), (18, 6.5), (26, 6.5)):
            self.rising, self.mine = swing, 0
            yield 0.5
            yield self.until(lambda: not self.rising and self.swing < 2.5, seconds)
            if self.swing >= 2.5:
                self.friends[2].say("We've got it" if self.mine else "We'll stop it for you", 1.5)
                while self.swing >= 2.5:
                    self.swing *= 0.94
                    yield
            self.lets_go()
            self.point()
            if self.mine > 0.5:
                held += 1
                self.points(20 if self.mine > 0.9 else 10, self.arrow)
            self.swing, self.jolt = 0, 1
            self.shake(4)
            self.sound("stone")
            self.bits.spray(self.leg.x, 238, 260, 10, 160, 120)
            yield 0.35
        if held:
            self.pops("r")
        self.shows()
        yield 0.5

    def rest(self, dt):
        leg, thor = self.leg, self.thor
        self.arm = 74 + 12 * self.lost_rounds   # so far away he can still grab it
        if self.rising:
            self.swing = min(self.rising, self.swing + 24 * dt)
            if self.swing == self.rising:
                self.rising = 0
        self.turn += dt * 2.42
        leg.lean(self.swing * math.sin(self.turn))
        fast = -10 * self.swing * math.cos(self.turn)          # the foot, pixels a second to the right
        x, y = leg.spot(0, 40)
        self.arrow.x = x
        if self.hang is not None:
            self.swing *= 1 - 0.85 * dt
            self.hung += dt
            self.mine += dt
            self.lag = soft(self.lag, clamp(fast * 0.34, -78, 78), dt, 7)
            u, v = leg.spot(self.hang, 60)
            self.hanger.x, self.hanger.z, self.hanger.angle = u, 268 - v, self.lag
            if abs(fast) > 70 and self.t % 0.08 < dt:
                a = math.radians(self.lag)
                self.bits.fly(u - 74 * math.sin(a), min(266, v + 74 * math.cos(a)), 270, fast * 0.5, -80, 0.5)
            self.shows("space", "Hold on", who=self.hanger, x=-92, y=115)
            if self.hung > 0.6 and not self.holds_on():
                if self.swing > 2.5:
                    self.float("Hold the key down", (self.hanger.x, 190))
                self.lets_go()
        elif self.reach > 0 and abs(x - thor.x) < self.arm:
            self.hang, self.hung, self.reach, self.lag = clamp(thor.x - x, -60, 60), 0, 0, 0
            thor.stop()
            thor.alpha, thor.z, self.hanger.alpha = 0, 0, 1
            self.learned += 1
            self.sound("rope")
            self.point()
        elif not self.rolling(dt):
            tried = self.reach
            self.reach = max(0, self.reach - dt)
            thor.steer(190, (30, 240, 610, 290))
            off = self.leg.x - thor.x
            if tried and not self.reach:
                self.float("Too far left" if off > 90 else "Too far right" if off < -90 else "Too early", (thor.x, 176))
            if abs(off) > 90:
                self.shows("right" if off > 0 else "left", "Go to his foot")
            elif self.holds_on() and self.learned and not thor.z:   # he still holds it from the last time, and only a new press is a jump
                self.shows("space", "Let go")
            else:
                self.shows("space", "Jump", now=self.swing > 2.5 and abs(x - thor.x) < self.arm)
            # only the last swing is big enough to knock him over, and never somebody who hasn't held on yet
            if self.swing > 20 and self.learned and not self.lost_rounds and abs(x - thor.x) < 34 and abs(fast) > 75 and y > 170 and not thor.z and not self.reach:
                self.float("Jump before it gets to you", (thor.x, 176))
                self.tumbles(1 if fast > 0 else -1)
        else:
            self.shows()

    def lets_go(self):
        if self.hang is None:
            return
        self.hang, self.hanger.alpha = None, 0
        self.thor.alpha, self.thor.x, self.thor.y = 1, clamp(self.hanger.x, 40, 600), 268
        self.thor.jump(16, 0.3)

    # ---- I, ICE: snow on what's red, and it melts

    def icing(self):
        self.part = "ice"
        self.cover, self.minutes, self.sticks, self.ready, self.cold, self.thrown, self.hung_up = [0] * 9, 0, [], 0, 0, 0, 0
        self.heat = [Actor("soft_glow", 0, 243, joint="middle", tint="#ff4a30", alpha=0, shadow=False) for s in SPOTS]
        self.swollen = Actor("soft_glow", 0, 243, joint="middle", tint="#ff5a34", scale=2.6, alpha=0.7, shadow=False)
        self.hand, self.icicle, self.snowman, self.mad = Actor(None, 0, 0, z=46), None, None, False
        self.down = 82
        self.minute = -1
        self.mark.x, self.mark.y = self.leg.spot(0, 102)
        self.hits = self.quiet = 0
        self.climbs = None
        self.sound("burner")
        self.point(self.arrow)
        self.run(self.icicles())
        yield self.until(lambda: self.minutes >= 20, 21)
        self.part = "wait"
        self.shows()
        self.thaws()
        self.aim(self.hand, 0, -90)
        if self.minutes >= 10:
            self.pops("i")
        self.face.feels("happy", 1.5)
        self.face.says("Ahhh", 1.2)
        for glow in self.heat + [self.swollen]:
            glow.remove()
        for stick in self.sticks:
            stick[0].remove()
            self.bits.spray(stick[0].x, stick[0].y - stick[0].z, 250, 1, 60, 60)
        if self.icicle:
            self.icicle.remove()
        yield 0.9

    def throw(self):
        if self.snowman:
            return self.shakes()
        if self.t < self.ready:
            return
        self.ready, self.thrown, self.quiet = self.t + 0.5, self.thrown + 1, 0
        if self.icicle and (abs(self.icicle.x - self.mark.x) >= 24 or self.mark.y >= 84):
            # he threw at something else, so the icicle doesn't pull the dots over any more
            self.climbs = None
        self.thor.play("throw", 0.3)
        self.run(self.snowball(self.mark.x, self.mark.y))

    def snowball(self, x, y):
        ball = Actor("snowball", self.hand.x, 262, z=self.hand.z, shadow=False, scale=1.2)
        self.sound("whoosh")
        yield ball.toss(x, 262, 0.3, 30, 262 - y)
        ball.remove()
        if self.part == "ice":
            self.lands(x, y)

    def lands(self, x, y):
        """A snowball has got to x, y. It hits the icicle, his face, his leg or only the wall."""
        side, up = self.leg.back(x, y)
        if self.icicle and abs(self.icicle.x - x) < 24 and y < 84:
            self.run(self.crash())
        elif abs(side) < 72 and up > 40:
            self.splat(side, up)
            self.hits += 1
            for i, (u, v) in enumerate(SPOTS):
                far = math.sqrt((u - side) ** 2 + (v - up) ** 2)
                if far < 46:
                    self.cover[i] = min(1, self.cover[i] + 1.15 * (1 - far / 46) + 0.12)
        elif (x - 500) ** 2 / 100 ** 2 + (y - self.face.y + self.face.z + 100) ** 2 / 90 ** 2 < 1:
            self.face.feels("shut", 0.9)
            self.run(self.blows())
        elif self.icicle and y < 84:
            self.float("Too far left" if x < self.icicle.x else "Too far right", (x, max(70, y)), "bad")
        else:
            self.float("Aim at the red spot", (x, max(70, y)), "bad")
        self.bits.spray(x, y, 264, 5, 110, 130)
        self.sound("sand")

    def splat(self, side, up, size=1):
        stick = Actor("cap-%d" % random.randint(1, 3), 0, 244, joint="middle", shadow=False, scale=size * random.uniform(0.85, 1.15), angle=random.uniform(-14, 14))
        stick.pop(1.4)
        self.sticks.append([stick, side, up, 1])
        if len(self.sticks) > 12:
            self.sticks.pop(0)[0].remove()

    def ice(self, dt):
        thor, leg = self.thor, self.leg
        leg.lean(2.6 * math.sin(self.t * 1.5))
        if self.cold:
            self.cold = max(0, self.cold - dt)
            if not self.cold:
                self.thaws()
        else:
            self.aims(dt)
            before = thor.x
            thor.toward(clamp(self.mark.x - 104 if self.mark.x > 190 else self.mark.x + 104, 40, 600), 282, 230 * dt)
            if abs(thor.x - before) < 0.5:
                thor.face = "north-east" if self.mark.x > thor.x else "north-west"
            else:
                thor.face = "east" if thor.x > before else "west"
        self.hand.x, self.hand.y, self.hand.z = thor.x + (26 if self.mark.x > thor.x else -26), 262, 34
        self.says_how(dt)
        self.aim(self.hand, self.mark.x, 262, high=30, z=262 - self.mark.y)
        self.arrow.x, self.arrow.z = leg.spot(0, 104)[0], 250 - leg.spot(0, 150)[1]
        # it melts, quickly at first. six of nine spots under snow, and the minutes go by
        hot = (0.17 - 0.07 * self.minutes / 20) * (1 - 0.15 * self.lost_rounds)
        for i, (u, v) in enumerate(SPOTS):
            self.cover[i] = max(0, self.cover[i] - hot * dt)
            x, y = leg.spot(u, v)
            glow = self.heat[i]
            glow.x, glow.z, glow.alpha = x, 243 - y, (1 - self.cover[i]) * (0.75 + 0.2 * math.sin(self.t * 5 + i))
        under = len([c for c in self.cover if c > 0.12])
        x, y = leg.spot(0, 102)
        self.swollen.x, self.swollen.z, self.swollen.alpha = x, 243 - y, 0.75 - under * 0.07
        self.swollen.scale = 2.7 - 0.9 * self.minutes / 20 + 0.1 * math.sin(self.t * 5)
        for stick in self.sticks[:]:
            part, side, up, left = stick
            left = stick[3] = left - hot * 0.8 * dt
            stick[2] = up - 5 * dt
            x, y = leg.spot(side, up)
            part.x, part.z, part.alpha = x, 244 - y, clamp(left * 3, 0, 1)
            if left < 0:
                self.sticks.remove(stick)
                part.remove()
        if under >= 2:
            # with only a little snow on it the minutes go by slowly
            if under >= 6:
                self.point()
            was, self.minutes = self.minutes, min(20, self.minutes + (1.35 if under >= 6 else 0.8 if under >= 4 else 0.4) * dt)
            if int(was) < int(self.minutes):
                self.score += 5
                if int(self.minutes) in (5, 10, 15):
                    self.shiver()
        if int(self.minutes) != self.minute:
            self.minute = int(self.minutes)
            self.call("ICE.  Cover the red spot with snow", "%d of 20 minutes" % self.minute)

    def says_how(self, dt):
        """Which key it is right now: aim back at the red spot, or throw."""
        self.quiet += dt
        x, y = self.leg.spot(0, 102)
        across, up = x - self.mark.x, self.mark.y - y
        if self.snowman:
            return self.shows("space", "Shake it off", who=self.snowman)
        if self.icicle and self.icicle.lit:
            # first beside it, then up to it. the dots stay there when he lets go
            beside = self.icicle.x - self.mark.x
            if abs(beside) > 20:
                return self.shows("right" if beside > 0 else "left", "Aim at the icicle")
            if self.mark.y > 80:
                return self.shows("up", "Aim at the icicle")
        elif abs(across) > 74:
            return self.shows("right" if across > 0 else "left", "Aim at the red spot")
        elif abs(up) > 64:
            return self.shows("down" if up < 0 else "up", "Aim at the red spot")
        # he knows it after a few, and it comes back when he stands still
        self.shows("space", "Throw snow", now=self.hits < 5 or self.quiet > 2)

    def aims(self, dt):
        """The end of the dots. With the keys it starts slowly, so a short press is a small step. The mouse is there right away."""
        across, down = self.arrows
        if across or down:
            self.ramp, self.follows = min(240, self.ramp + 420 * dt), False
            if down > 0 or not self.icicle:
                self.climbs = None
            elif down < 0:
                self.climbs = "up"
            elif self.climbs is None and across * (self.icicle.x - self.mark.x) > 20:
                self.climbs = "beside"
            was = self.mark.x
            self.mark.x = clamp(was + across * self.ramp * dt, 30, 600)
            if self.climbs and (was - self.icicle.x) * (self.mark.x - self.icicle.x) <= 0:
                # whoever holds the key too long would fly past it, so they stop under the icicle
                self.mark.x = self.icicle.x
            self.mark.y = clamp(self.mark.y + down * self.ramp * dt, 24, 228)
            return
        self.ramp = 90
        self.follows = self.follows or self.mouse_moved
        if self.follows and self.mouse:
            self.mark.x, self.mark.y = clamp(self.mouse[0], 30, 600), clamp(self.mouse[1], 24, 228)
            return
        if self.icicle and self.climbs:
            # he was on his way to the icicle, so they slide over to that and not back to the red
            self.mark.x = soft(self.mark.x, self.icicle.x, dt, 9)
            if self.climbs == "up":
                self.mark.y = soft(self.mark.y, 50, dt, 9)
            return
        # once he lets go of the keys, the dots slide over to the reddest place close by
        best, near = None, 240
        for (u, v), c in zip(SPOTS, self.cover):
            x, y = self.leg.spot(u, v)
            far = abs(x - self.mark.x) + abs(y - self.mark.y) + 50 * min(1, c)
            if far < near:
                best, near = (x, y), far
        if best:
            self.mark.x, self.mark.y = soft(self.mark.x, best[0], dt, 9), soft(self.mark.y, best[1], dt, 9)

    def shiver(self):
        """Brrr, and the snow on one side falls off."""
        side = random.choice((-1, 1))
        self.face.says("Brrr", 1)
        self.sound("flock")
        self.jolt = 1
        self.shake(3)
        self.cover = [0 if s[0] * side > 0 else c for c, s in zip(self.cover, SPOTS)]
        for stick in self.sticks[:]:
            if stick[1] * side > 8:
                self.sticks.remove(stick)
                self.bits.spray(stick[0].x, 244 - stick[0].z, 246, 4, 60, 40)
                stick[0].remove()

    def icicles(self):
        """Three times a big one hangs right over his ankle."""
        for minute in (3, 9, 15):
            yield self.until(lambda: self.minutes >= minute or self.part != "ice")
            if self.part != "ice":
                return
            if self.icicle:
                continue
            self.icicle = Actor("icicle", random.choice((312, 350, 388)), 249, joint="top", z=300, shadow=False, swings=3)
            self.icicle.glide(self.icicle.x, 249, 0.01)
            for i in range(20):
                # he can hit it while it's still coming down
                # and it hangs low enough that the sign on top doesn't hide it
                if not self.icicle:
                    break
                self.icicle.z -= 3.8
                yield
            if not self.icicle:
                continue
            self.icicle.lit, self.hung_up = True, minute

    def crash(self):
        """The icicle comes down on the ankle, and everything is cold."""
        it, self.icicle, self.climbs = self.icicle, None, None
        it.swings = 0
        self.sound("glass")
        while it.z > 140:
            it.z -= 9
            yield
        it.remove()
        self.freeze(0.06)
        self.shake(7)
        self.sound("glass")
        self.points(20, (it.x, 120), "+20")
        self.cover = [1.5] * 9
        for side, up in ((-36, 116), (0, 128), (36, 114), (-18, 92), (20, 90)):
            self.splat(side, up, 1.15)
        self.bits.spray(it.x, 140, 252, 14, 220, 240)
        self.face.says("Yes!", 1)

    def blows(self):
        """Nobody throws snow in his face. It costs something, and he blows it right back."""
        if self.mad or self.snowman:
            return
        self.mad = True
        # the first one is for free
        lost = min(15, self.score) if self.missed else 0
        self.missed += 1
        if not lost:
            self.float("Not in his face", (500, self.face.y - self.face.z - 70), "bad")
        else:
            self.score -= lost
            self.float("-%d" % lost, (500, self.face.y - self.face.z - 70), "bad")
        self.face.says("Hey", 0.8)
        yield 0.8
        self.sound("blow")
        for i in range(8):
            self.bits.fly(500 + random.uniform(-14, 14), 246 - self.face.z - 40, 270, (self.thor.x - 500) * 1.6, 60, 0.6, 1.3)
            yield 0.04
        self.mad = False
        if self.part == "ice":
            self.cold = 1.6
            self.snowman = Actor("snowman", self.thor.x, 283, shadow=False)
            self.snowman.pop()
            self.thor.alpha = 0
            self.sound("sand")

    def shakes(self):
        """He's in the snowman, and every press shakes some of it off."""
        self.cold = max(0, self.cold - 0.3)
        self.snowman.angle = 9 if self.snowman.angle <= 0 else -9
        self.snowman.pop(1.1)
        self.bits.spray(self.thor.x, 240, 284, 4, 90, 130)
        self.sound("sand")
        if not self.cold:
            self.thaws()

    def thaws(self):
        """He's out of the snowman, also when the ice is over before he got out by himself."""
        if self.snowman:
            self.snowman.remove()
            self.snowman, self.cold, self.thor.alpha = None, 0, 1
            self.bits.spray(self.thor.x, 250, 280, 8, 120, 160)

    # ---- C, COMPRESSION: round and round, and every lap in front leaves a strip

    def wrapping(self):
        self.part = "wrap"
        self.p = self.turns = self.coast = 0
        self.wraps, self.strip = [], None
        self.reel = Actor("roll", 0, 0, joint="middle", shadow=False)
        self.band = Line([], "#efe6d2", 5)
        self.due = []                           # when a ring gets to him
        self.ring, self.wave = Actor("snow_ring", 350, 400, z=400 - 262, layer="floor", joint="middle", alpha=0, shadow=False), 0
        self.down = 96
        self.thor.x, self.thor.y = 220, 254
        self.bits.spray(self.thor.x, 250, 262, 8)
        self.shown = -1
        self.still = self.most = self.tripped = 0
        self.run(self.stomps())
        yield self.until(lambda: len(self.wraps) >= WRAPS, 34)
        done, self.part = len(self.wraps), "wait"
        self.shows()
        while len(self.wraps) < WRAPS:
            self.winds(1)
            self.winds(8)
            yield 0.2
        self.lift = 0
        for thing in (self.reel, self.band, self.ring):
            thing.remove()
        if done >= 4:
            self.pops("c")
        if done == WRAPS:
            self.points(40, self.arrow)
        self.face.says("Not too tight.", 1.8)
        self.face.feels("happy", 1.8)
        for i in range(24):
            self.leg.lean(4 * math.sin(i * 0.8))
            yield 0.03
        self.leg.lean(0)
        self.thor.alpha, self.tuck.alpha, self.roll = 1, 0, 0

    def winds(self, k):
        """The strip he's laying right now is open this far, from 1 to 8."""
        if not self.strip:
            self.strip = Actor("strip-1", 0, 243, joint="middle", shadow=False, angle=-4 if len(self.wraps) % 2 else -2)
            self.strip.k = 0
        if k > self.strip.k:
            self.strip.k = k
            self.strip.picture = "strip-%d" % k
        self.place()
        if k >= 8:
            self.wraps.append(self.strip)
            self.strip.pop(1.08)
            self.strip = None
            self.sound("cloth")

    def place(self):
        """The strips go where the leg goes. Each one lies on the one before, so there's never a hole when one came loose."""
        for i, strip in enumerate(self.wraps + ([self.strip] if self.strip else [])):
            strip.up = FIRST + STEP * i
            x, y = self.leg.spot(0, strip.up)
            strip.x, strip.z = x, 243 - y

    def wrap(self, dt):
        thor = self.thor
        s, c = math.sin(self.p), math.cos(self.p)
        if not self.rolling(dt):
            # only the part of the key that goes along the circle counts, and at both ends he slides on for a moment
            across, down = self.arrows
            pull = (across * s if abs(s) > 0.35 else max(0, across * c)) + down * c
            if self.mouse_moved:
                self.follows = True
            if across or down:
                self.follows = False
            elif self.follows and self.mouse:
                dx, dy = self.mouse[0] - thor.x, (self.mouse[1] - thor.y + 20) * 2
                far = math.sqrt(dx * dx + dy * dy)
                pull = (dx * s + dy * c) / far if far > 14 else 0
            if abs(pull) > 0.35:
                self.coast, go = 0.4, 1 if pull > 0 else -0.6
            elif self.coast > 0:
                self.coast -= dt
                go = 1 if self.turns > 0.4 else 0
            else:
                go = 0
            self.turns = soft(self.turns, go * (2 + 0.09 * len(self.wraps)), dt, 9)
        else:
            self.turns = 0
        low = math.floor(self.p / 6.2832) * 6.2832 if self.p % 6.2832 > 3.1416 else 0
        # in the air he doesn't get any further with the band
        self.p = max(low + (3.1416 if low else 0), self.p + self.turns * dt * (0.2 if thor.z > 6 else 1))
        lap = self.p % 6.2832
        thor.x, thor.y = 350 - 130 * math.cos(self.p), 254 + 38 * math.sin(self.p)
        front = lap < 3.1416
        if abs(self.turns) > 0.5:
            thor.face = "east" if front == (self.turns > 0) else "west"
        if front and self.turns > 0:
            self.winds(clamp(int(lap / 3.1416 * 8.3) + 1, 1, 7))
        elif not front and self.strip:
            self.winds(8)
            # one that came loose before is worth less
            if len(self.wraps) > self.most:
                self.most = len(self.wraps)
                self.score += 45
                self.float("+45", (430, 120), "good")
            else:
                self.score += 15
                self.float("+15", (430, 120), "good")
            self.sound("pick")
        if self.strip:
            self.place()
        # the band goes from the leg to the roll on his back
        self.reel.x, self.reel.y, self.reel.z = thor.x - (16 if front else -16), thor.y + (1 if front else -1), thor.z + 30
        self.reel.angle += self.turns * 160 * dt
        self.reel.scale, self.reel.alpha = 1 - 0.06 * len(self.wraps), thor.alpha
        up = FIRST + STEP * len(self.wraps)
        side = 1 if thor.x > 350 else -1
        x, y = self.leg.spot(56 * side, up)
        hidden = not front and abs(thor.x - 350) < 74
        self.band.points = [] if hidden else [(x, y), (self.reel.x, self.reel.y - self.reel.z)]
        if len(self.wraps) != self.shown:
            self.shown = len(self.wraps)
            self.call("COMPRESSION.  Run around his leg", "%d of %d" % (self.shown, WRAPS))
        # which key it is right now, until he has gone round twice, and again when he stands still
        self.still = 0 if self.turns > 0.5 else self.still + dt
        ring = min([d - self.t for d in self.due if d > self.t - 0.05] or [9])
        if self.roll:
            self.shows()
        elif ring < 1.15:
            self.shows("space", "Jump over the snow")
        elif self.p < 12.5 or self.still > 1.5:
            self.shows("right" if front else "left", "Run")
        else:
            self.shows()
        self.waves(dt)

    def stomps(self):
        """It tickles. From the third lap on he stamps his foot, and later twice."""
        yield self.until(lambda: len(self.wraps) >= 2)
        while self.part == "wrap":
            self.face.feels("happy", 0.8)
            self.face.says(random.choice(("Hee hee", "That tickles", "Haha")), 0.9)
            self.sound("laugh")
            # his foot stays up for a while, so there's time to see what comes
            up = 90 if len(self.wraps) < 4 or self.lost_rounds else 60
            self.due = [self.t + up / 60 + 0.12 + RING]
            for i in range(up):
                self.lift = soft(self.lift, 30, 1 / 60, 9)
                yield
            yield 0.12
            for n in range(2 if len(self.wraps) >= 4 else 1):
                if self.part != "wrap":
                    return
                if n:
                    self.lift = 22
                    self.due.append(self.t + 1.1 + RING)
                    yield 1.1
                self.lift, self.jolt, self.wave = 0, 1, 0.01
                self.thump_there()
            yield 3

    def thump_there(self):
        self.shake(7)
        self.sound("stone")
        self.bits.spray(350, 244, 262, 9, 200, 130)

    def waves(self, dt):
        """The ring of snow that runs out from his foot. Whoever is in the air gets over it."""
        if not self.wave:
            return
        self.wave += dt
        wide = 40 + 90 / RING * self.wave
        self.ring.scale, self.ring.alpha = wide / 90, clamp(2.4 - self.wave * 2, 0, 1)
        if abs(wide - 130) < 10 and not self.roll and self.thor.z < 9 and self.wave < 1:
            self.tumbles(1 if self.turns >= 0 else -1, 0.8)
            self.shake(3)
            # the first time he only falls over, and after that a strip comes loose
            self.tripped += 1
            if self.wraps and self.tripped > 1 + self.lost_rounds:
                loose = self.wraps.pop()
                self.run(self.falls_off(loose))
            self.float("Jump over it next time", (self.thor.x, 160))
        for i, friend in enumerate(self.friends):
            if abs(wide - (350 - friend.x)) < 8 and not friend.z:
                friend.jump(30, 0.5)
        if self.wave > 1.25:
            self.wave, self.ring.alpha = 0, 0

    def falls_off(self, strip):
        for i in range(40):
            strip.z -= 2 + i * 0.12
            strip.angle += 3
            strip.alpha = 1 - i / 40
            yield
        strip.remove()

    # ---- his foot has to be higher than his heart, so he has to lie down

    def tipping(self):
        self.pushed, self.part = 0, "push"
        self.call("Push him over so he lies down")
        for friend, x, y in zip(self.friends, (372, 418, 342, 394, 308), (254, 250, 258, 276, 268)):
            friend.glide(x, y, 0.9)
        self.point(self.other)
        yield self.until(lambda: self.pushed >= 1, 6)
        self.part = "wait"
        self.shows()
        self.point()
        self.face.feels("look")
        self.face.says("Whoa", 0.7)
        for i in range(26):
            self.other.lean(-20 + i * 1.7)
            self.leg.lean(i * 1.1)
            self.place()
            yield
        self.down = 420
        self.sound("whoosh")
        for i in range(22):
            for leg in (self.leg, self.other):
                leg.z += 6 + i * 1.6
            self.lift += 6 + i * 1.6
            self.place()
            yield
        self.freeze(0.1)

    def push(self, dt):
        thor = self.thor
        right = self.arrows[0] > 0 or self.mouse_down and self.mouse and self.mouse[0] > 440
        self.pushed += dt * (0.17 + (0.27 if right and thor.x > 440 else 0))
        self.shows("right", "Push", now=not right)
        thor.toward(462 + 12 * self.pushed, 262, 220 * dt)
        thor.face = "east"
        # he goes back, comes forward again, and then he tips
        back = self.pushed + 0.16 * math.sin(self.pushed * 14)
        self.other.lean(-22 * clamp(back, 0, 1))
        for friend in self.friends:
            friend.x += 14 * dt * self.pushed
            friend.angle = 8 + 3 * math.sin(self.t * 9 + friend.y)
        if self.t % 0.2 < dt:
            self.bits.spray(thor.x - 12, 262, 270, 2, 50, 50, -60)

    # ---- E, ELEVATION: down the mountain, and his foot stays up

    def riding(self):
        for thing in [self.pole, self.leg, self.other, self.flag, self.lantern, self.window, self.thor, self.hanger, self.tuck] + self.dents + self.wraps + self.tips:
            thing.remove()
        self.face.go()
        self.ride = Ride(self)
        yield from self.ride.story()

    def demo(self):
        """He holds on till the foot stops, gets out of the way, and catches the next swing too."""
        yield self.hold("right", 0.35)
        yield 0.4
        yield self.tap("space")
        yield self.hold("space", 2)
        yield self.hold("left", 0.5)
        yield self.until(lambda: self.swing > 10 and abs(self.arrow.x - self.thor.x) < 62, 4)
        yield self.tap("space")
        yield self.hold("space", 2.6)
