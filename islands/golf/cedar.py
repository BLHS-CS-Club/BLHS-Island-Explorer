"""Hole 9 of year 1. A bucket takes him up the tallest cedar, and the ball falls down all of it, from bough to bough."""
import math
import random

from flight import Flight
from minigame import Actor, Line, Words, clamp

LEFT, RIGHT = 168, 472                                   # where the boughs throw it from
DOWN = 190                                               # one bough is this far under the last one
BELL = 150                                               # and the bell hangs this far under the bough he comes from
ACROSS = 1.62                                            # seconds from one bough to the next
STARS = (22, 13, 9)           # this many hits or less for one star, two and three
EASIER = 3                                               # after a lost round the first star costs this many hits more
CATCH = 40                                               # a press this close to a bell still rings it
MIDDLE = 320
LAWN = 272                                               # how high the grass is down at the bottom
BARK, FOOT = 190, 90                                     # one piece of the trunk, and how far under the top of the last picture its roots begin
SPOTS = [0.5, 0.5, 0.4, 0.6, 0.44, 0.62, 0.38, 0.56, 0.42, 0.6, 0.5, 0.36, 0.62, 0.5]
TEAM = [("boy-red-hair", 62, 268), ("girl-headscarf", 126, 280), ("boy-green-hoodie", 184, 266), ("n_host0", 238, 262), ("boy-teal-hat", 502, 280), ("girl-red-braids", 546, 267)]


def slowly(t):
    return t * t * (3 - 2 * t)


class Cedar:
    # ---- things that hang in the tree. Y is how deep down it is, and view is how far down we look

    def hang(self, picture, x, y, order=500, **more):
        more.setdefault("shadow", False)
        one = Actor(picture, self.ox + x, order, z=order - (y - self.view), **more)
        one.deep = y
        self.hung.append(one)
        return one

    def looks(self, view):
        self.view = view
        for one in self.hung:
            one.z = one.y - (one.deep - view)
        self.woods.z = self.dusk.z = 300 - 594 + (view * 0.4) % 130
        self.dusk.alpha = clamp(1.25 - max(0, view - 390) / 900, 0, 1)
        # the trunk is three pieces that take turns. It begins under the clouds at 390, and it ends where its roots begin
        j = max(0, int((view - 390) // BARK))
        for m, one in enumerate(self.bark):
            one.z = one.y - (390 + (j + m + 1) * BARK - view)
            one.picture = "n_bark%d" % ((j + m) % 2)
            one.alpha = 1 if (j + m) * BARK + 390 < self.bark_to else 0

    def lose(self, one):
        if one in self.hung:
            self.hung.remove(one)
        one.remove()

    def tidy(self):
        for one in list(self.hung):
            if one.deep - self.view < -120:
                self.lose(one)

    # ---- up

    def up_the_tree(self):
        self.off_key()
        if self.where != "cedars":
            yield from self.goes_on(9)
        for one in self.stuff:
            self.away(one)
        self.ball.alpha, self.state, self.n = 0, "wait", 9
        self.hung, self.view, self.bark_to = [], 700, 580
        self.goal = None
        self.tell("Get in the bucket", self.counted())
        old = self.here
        self.here = []
        for one in old:
            one.stays = one.z
        self.woods = self.put("n_deep", 320, 300, layer="floor")
        self.dusk = self.put("n_dusk", 320, 300, layer="floor")            # up there the sun is still in the trees
        self.bark = [self.put("n_bark0", MIDDLE, 700, layer="floor") for _ in range(3)]
        self.put("n_top", 320, 342, layer="floor", z=700)
        self.sky = self.here[-1]
        self.hang("n_bark_low", MIDDLE, 710, 700, layer="floor")            # this end is in the clouds
        for i, y in enumerate((420, 545, 640)):
            self.hang("n_bough_r" if i % 2 else "n_bough_l", MIDDLE + 74 if i % 2 else MIDDLE - 74, y, 690, layer="floor", joint="left" if i % 2 else "right")
        for y in (372, 404, 676, 708):
            self.hang("n_fog", 320 + (y % 64) - 30, y + 42, 510)
        self.deck()
        # the bucket comes down on its rope, and he gets in
        mine, hers = 150, 236
        bucket = self.bucket = self.put("n_bucket", mine, 470, z=470 - 60)
        self.line_up = Line([], "#a07a52", 2, layer=None, y=469, z=469, alpha=0.9)          # the clouds hide it too
        her = self.hang("n_bucket", hers, 90, 472)
        sheep = self.hang("n_sheep_up", hers, 72, 471)
        self.looks(700)
        self.sky.z = 700
        t = 0
        floor = self.stand[2]
        while t < 1:
            t = min(1, t + self.dt / 0.6)
            bucket.z = 470 - (60 + (floor + 4 - 60) * slowly(t))
            self.ropes([(mine, 470 - bucket.z - 40)])
            yield
        self.sound("crate")
        self.goal = mine
        yield self.until(lambda: abs(self.tx - mine) < 3 and self.swing_u is None, 4)
        self.goal = None
        yield self.thor.jump(26, 0.35)
        self.riding = True
        self.sound("rope")
        self.tell("Up we go", self.counted())
        t, high = 0, floor + 4
        while t < 1:
            t = min(1, t + self.dt / 3.3)
            e = slowly(t)
            view = 700 * (1 - e)
            for one in old:
                one.z = one.stays - 700 * e
            self.sky.z = view
            up = high + (218 - high) * e
            bucket.z = 470 - up
            deep = 80 + 640 * e
            her.deep, sheep.deep = deep, deep - 18
            self.looks(view)
            if sheep.picture == "n_sheep_up" and abs(deep - view - up) < 90 and not sheep.bubble:
                sheep.say("Baaa.", 1.2)
                self.sound("sheep")
            self.rides(mine, up)
            self.ropes([(mine, up - 40), (hers, deep - view - 40)])
            yield
        for one in old:
            one.remove()
        for one in list(self.hung):
            if one.deep > 500:
                self.lose(one)
        self.riding = False
        self.line_up.points = []
        yield from self.on_top(bucket)

    def rides(self, x, y):
        """He stands in the bucket and holds on to it."""
        t = self.thor
        self.tx = x
        t.x, t.y, t.z, t.face = self.ox + x, 469, 469 - (y - 12), "south"
        self.club.alpha = 0

    def ropes(self, spots):
        points = []
        for x, y in spots:
            x += self.ox
            points += [(x, -20), (x, y - 12), None, (x - 17, y + 6), (x, y - 12), (x + 17, y + 6), None]
        self.line_up.points = points

    def deck(self):
        self.hang("n_pine", 40, 262, 150)
        for x, y in ((58, 398), (118, 410), (170, 402)):
            self.hang("n_pine", x, y, 155)              # the boards lie on the tips of the trees
        self.hang("n_deck", 112, 247, 160)
        self.hang("n_post", 46, 224, 170)
        self.hang("n_pine", MIDDLE, 420, 180)

    # ---- the last tee

    def on_top(self, bucket):
        """He hits it off the edge. Any hit is a good one."""
        self.where = "top"
        self.hole = dict(place="top", tee=150, cup=420, good=(40, 0.4), say="Hit it off the edge, anything works", ground=[(24, 200, 218)], edge=True)
        self.stand, self.stuff, self.side, self.cup_y = (24, 200, 218), [], 1, 900
        self.bx, self.by, self.tries, self.count, self.early = 166, 218, 0, 0, None
        self.tx, self.carried = self.stands_at(), 0
        self.thor.y, self.thor.z = 221, 0
        bucket.x, bucket.z = self.ox + 246, 470 - 236
        self.ropes([(246, 196)])
        self.ball.alpha = 1
        self.tell("Hit it off the edge, anything works", self.counted())
        self.state, self.idle = "aim", 0
        yield self.until(lambda: self.state == "fly", 9)
        if self.state != "fly":
            self.early = (40, 0.4)
            yield self.until(lambda: self.state == "fly")
        yield self.until(lambda: self.by > 240 and self.bx > 200)
        self.fall = "tree"
        self.starts_to_fall()
        yield self.until(lambda: not self.fall)
        yield self.until(lambda: self.finished)
        self.turn_in()
        yield from self.lights_on()

    # ---- down

    def starts_to_fall(self):
        self.posed = None                                     # he puts the long club away and gets in
        self.big.alpha, self.feet.alpha, self.thor.alpha = 0, 0, 1
        left = 98 - self.time
        self.many = int(clamp(left / 2.15, 6, 13))              # whoever was quick up to here gets more of the best part
        self.many += (self.many + 1) % 2                      # the last one is always on the left
        self.deep = [430 + i * DOWN for i in range(self.many + 1)]
        self.end = self.deep[-1] - 130
        self.bark_to, self.trail, self.owl, self.down, self.low = self.end + FOOT, [], None, 0, 0
        self.hang("n_night", 320, self.end + 342, 342, layer="floor")
        self.i, self.rang, self.made = 0, 0, 0
        self.fx, self.fy, self.fast, self.up, self.sinking = self.bx, self.by, 0, 0, False
        self.goes_to(RIGHT, self.deep[0], 1.0)
        self.bells = {}
        self.wide, self.catch = 20, CATCH + 8 * self.lost_rounds
        self.stage()
        self.state = "tree"
        self.pause, self.gentle = 0, 1
        self.tell(self.key_word() + " over the bells", "every bell makes the last hole bigger")
        for i in range(2):
            self.adds(i)

    def goes_to(self, x, y, seconds):
        """Off to the next bough, so that it's there after that many seconds."""
        self.fast = (x - self.fx) / seconds
        self.up = (y - self.fy) / seconds - 280 * seconds
        self.sinking = False
        self.lands_in = seconds

    def bough_x(self, i):
        return LEFT if i % 2 else RIGHT

    def adds(self, i):
        """One more bough, and under it a bell, a string of lanterns and a nest."""
        if i > self.many or i in self.bells:
            return
        y, right = self.deep[i], i % 2 == 0
        bough = self.hang("n_bough_r" if right else "n_bough_l", MIDDLE + 74 if right else MIDDLE - 74, y + 4, 690, layer="floor", joint="left" if right else "right")
        one = {"bough": bough}
        if i < self.many:
            a, b = self.bough_x(i), self.bough_x(i + 1)
            x = a + (b - a) * SPOTS[i % len(SPOTS)]
            one["x"] = one["at"] = x
            one["swings"] = 26 if i > 5 else 0
            one["lamps"] = self.hang("n_lamps0", MIDDLE, y + BELL + 29, 486)
            one["bell"] = self.hang("n_bell", x, y + BELL + 40, 495, joint="top")
            one["nest"] = None
            if i % 3 != 0:
                s = 1 if x < MIDDLE + 1 else -1
                one["nest"] = x + s * 58
                one["bird"] = self.hang("n_gull", x + s * 58, y + BELL + 26, 492, flip=s < 0, scale=0.8)
                one["home"] = self.hang("n_nest", x + s * 58, y + BELL + 42, 494)
        self.bells[i] = one

    def fall_press(self, key):
        if self.state == "tree" and not self.sinking and self.lands_in > 0.05 and self.i and not self.pause and not self.made:
            self.sinking = self.made = True
            one = self.bells[self.i - 1]
            if abs(self.fx - one["at"]) < self.catch:
                self.fast, one["swings"] = 0, 0
                one["under"] = True
            else:
                self.fast *= 0.04
                self.float("Too early" if (one["at"] - self.fx) * self.fast > 0 else "Too late", (self.ox + self.fx, self.fy - self.view - 24))
            self.up = max(self.up, 120)
            self.sound("drops")
            ring = Actor("n_ring", self.ox + self.fx, 600, z=600 - (self.fy - self.view) - 26, shadow=False, scale=0.9)
            self.run(self.fades(ring, 0.3, 0.3))

    def falling(self, dt):
        """The ball goes from bough to bough, and the picture comes along."""
        t = self.time
        self.gentle = (1 - 0.1 * self.lost_rounds) * (0.8 if self.i < 5 else 1)      # the first few bells come slower
        dt *= self.gentle
        if self.pause:
            self.pause = max(0, self.pause - dt)
        else:
            self.lands_in -= dt
            self.up = min(460 if self.sinking else 900, self.up + (1500 if self.sinking else 560) * dt)
            self.fx += self.fast * dt
            one = self.bells.get(self.i - 1)
            if self.sinking and one and "under" in one:          # close enough, so it goes over to the bell
                self.fx += (one["at"] - self.fx) * min(1, dt * 12)
            self.fy += self.up * dt
            self.meets()
        if not self.fall:
            return
        for i, one in self.bells.items():
            if "bell" in one and one["swings"] and one["bell"].picture == "n_bell":
                one["at"] = one["x"] + math.sin(t * 2.6 + i) * one["swings"]
                one["bell"].x = self.ox + one["at"]
        goal = self.fy - 120 if self.i == 0 else min(self.end, self.deep[self.i - 1] + (DOWN * (1 - clamp(self.lands_in / ACROSS, 0, 1)) if not self.made else DOWN * 0.8) - 106)
        self.looks(max(self.view, self.view + (goal - self.view) * min(1, dt * 6)))
        self.sky.z = self.view
        for i in range(self.i, self.i + 3):
            self.adds(i)
        self.tidy()
        self.bx, self.by = self.fx, self.fy - self.view
        self.shows_ball()
        self.dark.alpha = 0
        self.trail = (self.trail + [(self.ox + self.fx, self.fy - 6)])[-18:]
        self.tail.points = [(x, y - self.view) for x, y in self.trail]
        if self.i == 5 and not self.owl:
            self.owl = True
            self.run(self.owl_comes())
        # he goes down next to it in the bucket
        self.down = min(1, self.down + dt / 0.9)
        e = slowly(self.down)
        x, y = 246 + 344 * e, 236 - 80 * e + math.sin(t * 1.7) * 6 * (1 - self.low)
        if self.i >= self.many:                                  # down on the grass he gets out
            self.low = min(1, self.low + dt / 1.5)
            x, y = x + 26 * slowly(self.low), y + (LAWN + 4 - y) * slowly(self.low)
        self.rides(x, y)
        self.bucket.x, self.bucket.z = self.ox + x, 470 - y
        self.ropes([(x, y - 40)])
        self.shows_drop()

    def meets(self):
        one = self.bells.get(self.i - 1)
        if self.sinking and one:
            top = self.deep[self.i - 1] + BELL
            if self.fy >= top - 4 and not one.get("done"):
                off = abs(self.fx - one["at"])
                one["done"] = True
                if off < 25:
                    return self.rings(one)
                if one["nest"] and abs(self.fx - one["nest"]) < 32:
                    return self.sits(one)
            if self.fy >= top + 30:
                self.goes_to(self.bough_x(self.i), self.deep[self.i], 0.62)
                self.sound("tock")
            return
        if self.lands_in <= 0:
            self.on_bough()

    def on_bough(self):
        i = self.i
        self.fx, self.fy = self.bough_x(i), self.deep[i]
        bough = self.bells[i]["bough"]
        self.run(self.bends(bough, 1 if i % 2 == 0 else -1))
        self.sound("rustle")
        self.burst("dust", (self.ox + self.fx, self.fy - self.view), 5)
        if i >= self.many:
            return self.last_throw()
        if i:
            self.bells[i - 1]["bell"].alpha = 0.35               # that one is over, so he looks at the next one
        self.i, self.made = i + 1, False
        self.goes_to(self.bough_x(i + 1), self.deep[i + 1], ACROSS)

    def shows_drop(self):
        """A thin line down from the ball, and it's gold when there's a bell under it."""
        one = self.bells.get(self.i - 1)
        if not one or "at" not in one or self.made or self.pause:
            self.band.points = []
            self.tip.show()
            return
        low, now = self.deep[self.i - 1] + BELL - self.view, abs(self.fx - one["at"]) < self.catch
        self.plumb(self.fx, self.fy - self.view, low, now)
        self.tip.x, self.tip.y = self.ox + one["x"] + (-96 if one["nest"] and one["nest"] > one["x"] else 96), min(286, low + 18)
        self.tip.show("space" if self.keys else "click", "Drop it", now=now)

    def key_word(self):
        return "Press Space" if self.keys else "Click"

    def owl_comes(self):
        """An owl comes out of the dark, and flies right over us."""
        self.sound("wings")
        one = self.put("n_owl0", 250, 200, order=488)
        for i in range(5):
            one.picture = "n_owl%d" % i
            for _ in range(11):
                one.x += 26 * self.dt
                one.z += (14 + i * 30) * self.dt
                yield
        t = 0
        while t < 0.7:
            t += self.dt
            one.z += 420 * self.dt
            yield
        self.away(one)

    def bends(self, bough, side):
        t = 0
        while t < 1 and not bough.gone:
            t += self.dt / 0.8
            bough.angle = side * 11 * math.exp(-t * 3.4) * math.cos(t * 15)
            yield
        bough.angle = 0

    def rings(self, one):
        """DONG. The lanterns go on, and the hole at the bottom gets bigger."""
        self.rang += 1
        self.wide = min(150, self.wide + 160 / self.many)
        self.pit.scale, self.flag.x = self.wide / 150, self.ox + self.beside()
        self.sound("dong")
        one["lamps"].picture = "n_lamps1"
        one["bell"].pop(1.3)
        self.run(self.bends(one["bell"], 2))
        self.burst("stars", (self.ox + self.fx, self.fy - self.view), 9)
        self.freeze(0.06)
        self.tell(self.key_word() + " over the bells", "%d bell%s, the hole gets bigger" % (self.rang, "" if self.rang == 1 else "s"))
        self.goes_to(self.bough_x(self.i), self.deep[self.i], 0.75)

    def sits(self, one):
        """She thinks it's her egg."""
        self.count += 1
        self.fx, self.pause = one["nest"], 0.75
        self.fy += 6
        one["bird"].hop(10, 0.3)
        one["bird"].say("Mine!", 0.7)
        self.sound("gull")
        self.costs("One extra hit", one["nest"], self.fy - self.view - 64)
        self.goes_to(self.bough_x(self.i), self.deep[self.i], 0.6)

    # ---- the end

    def last_throw(self):
        """The last bough throws it high over everybody. One more press."""
        self.fall = None
        self.where = "night"
        self.looks(self.end)
        self.band.points, self.band.color = [], "#ffd65a"
        h = self.hole = dict(place="night", tee=LEFT, cup=MIDDLE, good=(0, 0.5), say="%s over the hole", wide=self.wide / 2, bowl=self.wide / 2 + 14, ground=[(-60, 700, LAWN)])
        self.cup_y, self.since, self.finished = LAWN, 0, False
        for one in self.hung:
            if one.picture == "n_bell":
                self.run(self.goes_up(one))
        for who in self.watch:
            who.shadow = True
        self.stand, self.tx, self.goal, self.carried = (-60, 700, LAWN), 616, 586, 0
        self.stuff = []
        self.bx, self.by = LEFT, 130
        self.side = 1
        self.flight = Flight(h, LEFT, 130, 150, -340)
        self.flight.calm = True                              # he gets time for this one
        self.state, self.after_hit, self.way = "fly", 0, []
        self.hole["reach"] = self.wide / 2 + 20
        self.tell(self.key_word() + " over the hole", self.counted())

    def beside(self):
        return MIDDLE + self.wide / 2 + 22

    def goes_up(self, bell):
        """The last bell gets out of the way."""
        while bell.deep - self.view > -40:
            bell.deep -= 420 * self.dt
            bell.z = bell.y - (bell.deep - self.view)
            yield
        self.lose(bell)

    def stage(self):
        """What the ball falls toward: the roots, the lawn, the whole team with lanterns, and a hole as big as the bells made it."""
        end = self.end
        self.hang("n_foot", MIDDLE, end + LAWN, 702, layer="floor")
        self.hang("n_lawn", 320, end + 354, 900, layer="floor")
        self.pit = self.hang("n_pit", MIDDLE, end + LAWN + 8, LAWN + 8, scale=self.wide / 150)
        self.light = self.hang("n_light", MIDDLE, end + LAWN + 91, LAWN + 60, scale=1.2, alpha=0.7)
        self.flag = self.hang("n_flag_red0", self.beside(), end + LAWN + 1, LAWN + 1)
        self.watch = []
        for name, x, y in TEAM:
            self.watch.append(self.hang(name, x, end + y, y))
            self.hang("n_lantern", x + 19, end + y - 14, y + 1)
            self.hang("n_light", x + 19, end + y + 28, y + 2, scale=0.6, alpha=0.7)
        self.sheep = self.hang("n_sheep_lies", 400, end + LAWN - 2, LAWN - 2)

    def lights_on(self):
        """In. Lantern after lantern goes on, all the way up."""
        self.state, self.goal = "wait", 458
        self.cheer(self.watch, 3)
        self.glade = self.put("n_glade", 320, 342, layer="floor", alpha=0)
        self.run(self.gets_light())
        self.sound("win")
        for i in range(8):
            self.sound("switch")
            one = self.put("n_lamps1", 110 + (i * 210) % 640, 74 + (i * 37) % 120, order=300)
            one.pop(1.3)
            yield 0.16
        self.sheep.picture = "n_sheep_up"
        self.run(self.fades(self.flag, 0.4, 1))                  # it would stand right in front of the nine
        yield self.sheep.glide(self.ox + max(366, MIDDLE + self.wide / 2 + 6), self.sheep.y, 0.5)
        yield from self.nine_flags()
        self.ends()

    def gets_light(self):
        while self.glade.alpha < 1:
            self.glade.alpha = min(1, self.glade.alpha + self.dt * 0.8)
            yield

    def nine_flags(self):
        for i, n in enumerate(self.card[:9]):
            x = 64 + i * 64
            one = self.put("n_flag_red%d" % (i % 3), x + 14, LAWN - 6, order=LAWN - 12, scale=0.75)          # they stand in the grass behind everybody
            one.pop(1.3)
            Words(str(n), self.ox + x + 6, 184, 2, "#fff2cf")
            self.sound("pop")
            yield 0.13
        yield 0.9

    def stars_cost(self):
        return (STARS[0] + EASIER * self.lost_rounds,) + STARS[1:]

    def _cheaper_next_time(self):
        # somebody who already has a star here keeps the old price, and after three lost rounds it stays where it is
        return self.lost_rounds < 3 and not (self._before is not None and self._before.stars)

    def ends(self):
        n = sum(self.card)
        first = len([c for c in self.card if c == 1])
        lines = ["Nine holes in %d hits." % n]
        if first:
            lines.append("%d hole%s in one." % (first, "" if first == 1 else "s"))
        cost = self.stars_cost()
        stars = len([most for most in cost if n <= most])
        if not stars and self._cheaper_next_time():
            lines.append("You needed %d or less. Next time %d is enough." % (cost[0], cost[0] + EASIER))
        elif stars < 3:
            lines.append("One hit on every hole gets three stars." if stars == 2 else
                         "%d or less gets %s." % (cost[stars], ("a star", "two stars")[stars]))
        self.finish("You're through!", *lines, stars=stars)
