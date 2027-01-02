"""Year 1. He moves the chalk up and down, and Thor rides on the line that comes out of it, off the board and up into the night."""
import math
import random

from board import GRAPHS, LOW, ROUND, TOP, TRAY, Chalkline, Dots, Ride, down, graph, hill, jump
from job import Job, counted
from minigame import Actor, Game, KeyPlate, Line, Words, clamp, pictures, shuffled

AHEAD = 220                                            # how far the chalk is in front of Thor
SPONGE, CIRCLE, RAIN, HILL = 31, 49, 57, 82            # when the next graph is the first one of a new part, in seconds
GAP = 130                                              # how wide a rain shower is
START = 236                                            # how high the line is before the first dot
CHALK, GOLD = "#f4f1e6", "#ffe9a8"
# what somebody drew on the board, one after the other, and it stays in the sky
TOWN = ("school", "firs", "goal", "rock", "mountain", "sign", "theater", "firs", "school", "goal", "mountain", "rock")
FOLD = 42                                              # so often a number gets doubled until it's as far as the moon
STARS = 9                                              # so many small graphs fit next to each other in the sky

pictures("y1_rider.png", 96, 96, "ride_sit ride_lean ride_up ride_wave", whole=True)


class BuildTheHill(Job, Game):
    title = "Build the Hill"
    how = "You draw a line with the chalk, and you ride on it in a chair. Go through as many dots as you can."
    controls = [("up", "chalk up"), ("down", "chalk down"), ("mouse", "the chalk goes up and down with it")]
    backs = [("y1_night", -42, 0), ("y1_clouds_night", 188, 0.22), ("y1_dusk", -42, 0), ("y1_clouds", 188, 0.22), ("board", -42, 1)]
    goals = (1200, 2300, 3800)
    sounds_like = "school"
    moves = []
    school = "Math Club meets in {where} on {days} from {time}."

    def start(self):
        self.line = Chalkline(-40, START)              # it comes from outside the picture and goes on under him
        self.line.draw_to(150 + AHEAD, START)
        self.ride = Ride(self.line, 150, START, 125, cruise=125)
        self.thor = Actor("ride_sit", 150, START, joint=(48, 95), shadow=False)
        self.pose, self.since = "ride_sit", 0          # how he sits there, and for how long
        self.chalk = Actor("chalk_piece", 150 + AHEAD, START, layer="air", joint=(2, 14), shadow=False)
        self.tip = KeyPlate()                          # the key he needs next, right at the chalk
        self.lessons = [-1, 1]                         # the first time up and the first time down it waits for him
        self.waited = 0
        self.sure = 0                                  # how many dots he got since the last one he missed
        self.near = 24 + 4 * min(self.lost_rounds, 2)  # how close to a dot is close enough
        self.hasty, self.last_way = [], 0              # when he pressed a key that does nothing, or turned the chalk round
        self.told = -9                                 # when he got told to go easy
        self.cruise = 150 - 10 * min(self.lost_rounds, 2)
        self.gulls = [Actor("gull", 0, -200, face="east", shadow=False, layer="air") for _ in range(3)]
        self.puffs = [Actor("y1_puff_%d" % n, 260 * n, 378, layer="air", shadow=False, alpha=0, tint="#8d5c7c") for n in (1, 2, 3)]
        self.lean = 0                                  # how steep the line gets drawn right now
        self.by_mouse = False
        self.hand = None
        self.town, self.drawn = [], 0
        self.graphs, self.bag = [], []
        self.free = 620                                # from here on there's room for the next one
        self.starts = {}                               # where the sponge, the circle, the rain and the hill begin
        self.many = 0
        self.whole, self.hits = 0, 0                   # how many graphs he got all of, and how many dots
        self.sky, self.kept = [], 0                    # small copies of the graphs he got all of, and how many there were
        self.task = "Draw the line through the dots"
        self.sponge = self.ring = None
        self.rain, self.path = [], []                  # the showers, and the way he's going to fly
        self.showers = 0                               # how many he has behind him
        self.wet = False                               # he fell off since the last shower
        self.top = 1e9                                 # where the last hill ends
        self.outside = self.night = self.flying = False
        self.dusk = 1                                  # how much of the evening light is still on him
        self.camera = 0
        for back in ("board", "y1_dusk", "y1_clouds"):
            self.fade(back, 1, 0)                      # the round before this one may have ended in the night

    # ---- what happens

    def play(self):
        yield 0.1
        first = self.graphs[0].dots[0]
        self.point(first)
        yield self.until(lambda: self.chalk.x > first.x)
        self.point()
        yield self.until(lambda: self.graphs[0].over)
        self.leave_the_board()
        yield self.until(lambda: self.chalk.x > self.starts.get("sponge", 1e9))
        self.news("Somebody's wiping the board!", "The dots make you faster.")
        self.task = "The dots keep the sponge away"
        self.sponge = Actor("sponge", self.camera - 60, 170, joint="middle", layer="air", shadow=False)
        yield self.until(lambda: self.chalk.x > self.starts.get("circle", 1e9))
        self.task = "This one draws itself. Hold on!"
        yield self.until(lambda: self.chalk.x > self.starts.get("rain", 1e9))
        self.news("The chalk can't draw where it rains", "Follow the dots, and you fly over it.", 5)
        while self.chalk.x <= self.starts.get("hill", 1e9):
            self.task = "Now down again, he lands there" if self.lands_first() else "Follow the dots up, over the rain"
            yield
        self.fall_night()
        small, big = [one for one in self.graphs if one.name == "y = 2^x"]
        while self.chalk.x <= small.x - 60:
            self.task = "Now down again, he lands there" if self.lands_first() else "Stay down here, the next hill is close"
            yield
        self.news("Every number is twice as big", "1, 2, 4, 8, 16 and so on. Follow them up.", 2.5)
        self.task = "Follow the numbers up"
        yield self.until(lambda: self.chalk.x > small.ends)
        self.task = "Down once more, then the last hill"
        yield self.until(lambda: self.chalk.x > big.x - 60)
        self.task = "The last hill! It doubles every step"

    def lands_first(self):
        """He's over the rain, or the chalk is still too high for the dots that come after it. Then it's down and not up."""
        x, y = self.chalk.x, self.chalk.y
        one = next((g for g in self.graphs if g.ends > x), None)
        if not one or x > one.x:
            return False
        return one.dots[0].y - y > 20 or bool(self.path) and x < self.path[-1].x

    def leave_the_board(self):
        """The blackboard turns to dust, and they're high over the clouds."""
        self.outside = True
        self.fade("board", 0, 1.6)
        self.sound("whoosh")
        self.sound("chalky")
        for n in range(16):
            self.after(n * 0.05, self.burst, "dust", (self.camera + random.randint(20, 620), random.randint(60, 280)), 5)
        for n in range(4):
            self.run(self.gull_by(0.3 + n * 0.35, 90 + 34 * n))
        for puff in self.puffs:
            puff.alpha = 1

    def gull_by(self, wait, y):
        yield wait
        one = Actor("gull", self.camera + 680, y, face="west", layer="floor", shadow=False)
        yield one.glide(self.camera + 60, y - 60 + random.randint(-20, 20), 3.2)
        one.remove()

    def fall_night(self):
        """The same clouds in the light of the moon."""
        self.night = True
        self.fade("y1_dusk", 0, 4)
        self.fade("y1_clouds", 0, 4)
        self.run(self.stars_out())

    def stars_out(self):
        """The small graphs fade away with the evening, so there's nothing in the sky but the moon."""
        seen = [(one, one.alpha) for one in self.sky]
        for n in range(150):
            for one, alpha in seen:
                one.alpha = alpha * (1 - (n + 1) / 150)
            yield
        for one in self.sky:
            one.remove()
        self.sky = []

    # ---- every step

    def update(self, dt):
        self.move_sky(dt)
        if self.flying:
            return
        self.whose_hand()
        while self.free < self.camera + 720 and self.top > 1e8:
            self.next_graph()
        if not self.waits_for_him(dt):
            self.move_chalk(dt)
            self.go(dt)
            if self.sponge:
                self.wipe(dt)
        self.show_the_key()
        self.job(self.task, counted(self.hits, "dot") if self.hits else None)

    def move_sky(self, dt):
        """What's close goes by fast, what's far away goes by slowly."""
        for n, puff in enumerate(self.puffs):
            if puff.x < self.camera - 110:
                puff.x = self.camera + 760 + random.randint(0, 260)
                puff.flip = not puff.flip
                if self.night:
                    puff.picture, puff.tint = "y1_puff_night_%d" % (n + 1), None
            puff.x -= (70 + 25 * n) * dt
        for one in self.town:
            one.x += (self.camera - self.last_camera) * 0.5 if self.outside else 0
        self.last_camera = self.camera
        if not self.town or self.town[-1].x < self.camera + 170 and "hill" not in self.starts:
            # there's always one of them in the sky, and the next one comes when it has gone by
            self.town.append(Actor("chalk_" + TOWN[self.drawn % len(TOWN)], self.camera + 800, 176, layer="floor", alpha=0.42, shadow=False))
            self.drawn += 1
            if len(self.town) > 2:
                self.town.pop(0).remove()
        for one in self.sky:
            one.x = self.camera + one.at
        for n, shower in enumerate(self.rain):
            for k, water in enumerate(shower.water):
                water.y = 132 + 104 * k + (self.time * 420 + 31 * n) % 104

    last_camera = 0

    # ---- the chalk

    def waits_for_him(self, dt):
        """At the first way up and at the first way down everything stands still until he presses the right key."""
        n = 2 - len(self.lessons)
        if not self.lessons or len(self.graphs) <= n or self.chalk.x < self.graphs[n].dots[0].x + 6:
            return False
        way = self.lessons[0]
        if not self.waited and abs(self.graphs[n].dots[0].y - self.chalk.y) > self.near:
            self.lessons.pop(0)                        # he isn't there, so this isn't the way he has to go
            return False
        right = self.arrows[1] == way
        if self.by_mouse and self.mouse:
            right = (self.mouse[1] - self.chalk.y) * way > 5 or self.points_at(self.next_spot())
        self.waited += dt
        if not right and self.waited < 6:
            return True
        self.lessons.pop(0)
        self.waited = 0
        return False

    def points_at(self, spot):
        """The pointer is about as high as this dot."""
        return spot and abs(self.mouse[1] - spot[1]) < 28

    def show_the_key(self):
        """Up or down, whatever the next dot needs. It hangs on the other side of the chalk, so it never covers a dot."""
        spot, chalk = self.next_spot(), self.chalk
        if self.line.last[1] is None:                  # in the rain it's always the way down to where he lands
            spot = 0, LOW - 10
        way = 0 if not spot or self.ring else spot[1] - chalk.y
        if self.lessons and self.waited:
            way = 40 * self.lessons[0]
        wanted = self.sure < 10 + 10 * self.lost_rounds or "rain" in self.starts and self.showers < 2 + self.lost_rounds
        if not wanted or abs(way) < 12:
            return self.tip.show()
        up = way < 0
        self.tip.show("mouse" if self.by_mouse else "up" if up else "down", "Up" if up else "Down")
        self.tip.x, self.tip.y = chalk.x + 16, chalk.y + (46 if up else -26)
        if self.by_mouse:                              # the pointer is there, so it hangs behind the chalk
            self.tip.x, self.tip.y = chalk.x - 64, chalk.y + (-24 if up else 44)
        if self.waited and self.waited % 1 < 0.05:
            self.tip.scale = 1.3

    def press(self, key):
        if key not in ("up", "down", "w", "s", "enter"):
            self.hasty.append(self.time)

    def too_wild(self):
        """Somebody who hits every key there is doesn't draw a line, so then only a dot right on the line counts."""
        way = self.arrows[1]
        if way and way == -self.last_way:
            self.hasty.append(self.time)
        self.last_way = way or self.last_way
        self.hasty = [t for t in self.hasty if self.time - t < 2]
        return len(self.hasty) > 5

    def whose_hand(self):
        """The keys or the mouse, whatever he moved last."""
        if self.arrows[1]:
            self.by_mouse = False
        elif self.mouse and self.hand is not None and abs(self.mouse[1] - self.hand) > 1:
            self.by_mouse = True
        self.hand = self.mouse[1] if self.mouse else None

    def move_chalk(self, dt):
        """The line gets steeper bit by bit, so it's always smooth."""
        chalk = self.chalk
        if self.ring and chalk.x >= self.ring[0]:
            self.draw_the_circle(dt)
            return
        turns, most = 11, 2.0 if self.top < 1e8 and chalk.x > self.top - 330 else 1.2
        if self.by_mouse and self.mouse:
            want, spot = clamp((self.mouse[1] - chalk.y) / 36, -0.75 * most, 0.75 * most), self.next_spot()
            if self.points_at(spot):
                # close to the right height is enough, then it goes just as steep as the dots do
                want = clamp((spot[1] - chalk.y) / (spot[0] - chalk.x), -most, most)
        else:
            want, spot = self.arrows[1] * 0.75 * most, self.next_spot()
            if spot and want * (spot[1] - chalk.y) > 0:
                # with the right key down it goes just as steep as the dots do
                want = clamp((spot[1] - chalk.y) / (spot[0] - chalk.x), -most, most)
            elif spot and want and abs(spot[1] - chalk.y) < 20:
                turns = 3                              # he let go a little too late, and that's fine
        self.lean += (want - self.lean) * min(1, turns * dt)
        if self.ring and self.ring[0] - chalk.x < 70:
            # the circle begins at the very bottom, so the chalk goes there by itself
            self.lean = (LOW - chalk.y) / max(self.ring[0] - chalk.x, 1)
        # after the circle it has to catch up with Thor again
        x = max(chalk.x, min(self.ride.x + AHEAD, chalk.x + 520 * dt, self.top + 3, self.ring[0] if self.ring else 1e9))
        if x > chalk.x:
            y = clamp(chalk.y + self.lean * (x - chalk.x), TOP, LOW)
            wet = next((w for w in self.rain if w.x - GAP / 2 < x < w.x + GAP / 2), None)
            if wet and self.line.last[1] is not None:
                self.show_path(wet)
            self.line.draw_to(x, None if wet else y)
            chalk.x, chalk.y = x, y
            wild = self.too_wild()
            if wild and self.time - self.told > 6:
                self.told = self.time
                self.float("Only up and down, and slowly", (x, y - 40 if y > 150 else y + 50), "bad")
            for one in self.graphs:
                was = one.next, one.lit
                one.touch(x, y, 5 if wild else self.near)
                if one.next > was[0]:
                    self.sure = self.sure + 1 if one.lit > was[1] else 0
                    if self.sure > 2:                  # from the third one in a row they're bigger and count more
                        one.dots[one.next - 1].worth = 8
                        one.dots[one.next - 1].scale = 1.3

    def next_spot(self):
        """The next dot the chalk gets to, or where Thor comes down after the rain."""
        x = self.chalk.x + 10
        dots = [d for one in self.graphs if one.ends > x and not one.loops for d in one.dots if d.x > x][:1]
        dots += [m for m in self.path if m.x > x and self.line.last[1] is None][:1]
        spot = min(dots, key=lambda d: d.x) if dots else None
        return (spot.x, spot.y + (5 if spot in self.path else 0)) if spot else None

    def show_path(self, wet):
        """The line stops here, so little marks show where he's going to fly."""
        self.ride.leap, spots = jump(self.ride, wet.x - GAP / 2)
        self.path = [Actor("mark", x, y, joint="middle", layer="floor", shadow=False) for x, y in spots]

    def draw_the_circle(self, dt):
        """x^2 + y^2 = 1. This one the chalk draws all by itself, once round."""
        x, y, drawn = self.ring
        if not drawn:
            self.loop = Line([(x, y + ROUND)], CHALK, 3, layer="floor")
        drawn = min(1, drawn + dt / 0.55)
        k = 2 * math.pi * drawn
        self.chalk.x, self.chalk.y = x + ROUND * math.sin(k), y + ROUND * math.cos(k)
        self.loop.points.append((round(self.chalk.x, 1), round(self.chalk.y, 1)))
        for n, dot in enumerate(self.round.dots):
            if dot.picture == "dot" and n / len(self.round.dots) <= drawn:
                dot.picture = "dot_lit"
                dot.pop(1.4)
        self.ring[2] = drawn
        if drawn >= 1:
            self.ring = None
            self.chalk.x, self.chalk.y, self.lean = x, LOW, 0
            x, y = x + ROUND + 74, y - 26
            self.round.words = [Words("x  + y  = 1", x, y, 2, GOLD, layer="floor"), Words("2", x - 38, y - 11, 1, GOLD, layer="floor"), Words("2", x + 7, y - 11, 1, GOLD, layer="floor")]

    # ---- what hangs in the sky

    def next_graph(self):
        """The next graph comes in on the right."""
        t, last = self.time, self.graphs[-1].dots[-1].y if self.graphs else 200
        self.many += 1
        if t > HILL:
            self.begins("hill")
            self.add("", down(self.free, LOW - 10), 90)    # down here, because that's where he lands after the rain
            self.add("y = 2^x", hill(self.free, 4), 30)
            self.number(self.graphs[-1])
            self.add("", down(self.free + 40, self.graphs[-1].dots[-1].y, 260), 100)
            self.add("y = 2^x", hill(self.free, 6), 400)
            self.number(self.graphs[-1])
            self.top = self.graphs[-1].ends
        elif t > RAIN:
            self.begins("rain")
            # it always begins down there, where he lands, and ends high up at the next shower
            name = "y = x" if self.many % 2 else "y = x^3"
            self.add(name, graph(name, self.free, LOW), GAP + 230)
            self.shower(self.graphs[-1].ends + 14 + GAP / 2)
        elif t > CIRCLE and "circle" not in self.starts:
            self.begins("circle")
            self.add("", down(self.free, last), 40)
            x, y = self.free, LOW - ROUND
            around = [(x + ROUND * math.sin(math.pi * n / 6), y + ROUND * math.cos(math.pi * n / 6)) for n in range(12)]
            self.add("x^2 + y^2 = 1", around, 0)
            self.round, self.ring, self.ride.ring = self.graphs[-1], [x, y, 0], (x, y)
            self.round.loops, self.round.x, self.round.ends = True, x, x + 1
            self.free = x + 250
        else:
            if t > SPONGE:
                self.begins("sponge")
            # the bag has every graph once, and the one that begins closest to the chalk comes first
            self.bag = self.bag or shuffled(sorted(GRAPHS))
            name = min(self.bag[:3], key=lambda g: abs(graph(g, 0, last)[0][1] - last)) if self.many > 2 else ("y = x", "y = |x|")[self.many - 1]
            if name in self.bag:
                self.bag.remove(name)
            # when it begins much higher or lower, there's more room to get there
            self.free += 0.8 * max(0, abs(graph(name, 0, last)[0][1] - last) - 30)
            self.add(name, graph(name, self.free, last), 130)

    def begins(self, part):
        if part not in self.starts:
            self.starts[part] = self.free - 100

    def add(self, name, spots, room):
        self.graphs.append(Dots(name, spots))
        self.graphs[-1].loops = False
        self.free = self.graphs[-1].ends + room
        while self.graphs[0].ends < self.camera - 60:
            self.graphs.pop(0).remove()

    def number(self, one):
        """What every dot of the last hill counts."""
        for n, dot in enumerate(one.dots):
            one.words.append(Words(str(2 ** n), dot.x - 4 - 3 * (n > 3), dot.y - 13, 2 if n < 4 else 3, GOLD, layer="floor", hopped=False))

    def shower(self, x):
        """A dark cloud and its rain. The chalk gets washed off there."""
        cloud = Actor("y1_puff_1", x, 108, layer="floor", shadow=False, tint="#4b4668")
        cloud.water = [Actor("y1_rain", x, 0, layer="floor", shadow=False, alpha=0.9) for _ in range(3)]
        self.rain.append(cloud)

    # ---- Thor

    def go(self, dt):
        ride, thor = self.ride, self.thor
        if ride.cruise < self.cruise and self.time > 14:
            ride.cruise += 4 * dt                      # it starts slowly
        ride.step(dt)
        thor.x, thor.y, thor.angle = ride.x, ride.y, ride.tilt
        self.sit(dt)
        if self.night:                                 # the moon makes everything blue
            self.dusk = max(0, self.dusk - dt / 4)
            thor.tint = "#%02x%02x%02x" % (int(150 + 105 * self.dusk), int(164 + 91 * self.dusk), int(226 + 29 * self.dusk))
        middle = ride.ring[0] if ride.where == "ring" else ride.x
        self.camera += (middle - 150 - self.camera) * min(1, 9 * dt)
        self.line.wipe(self.camera - 40)
        self.carry(ride.where == "gulls")
        for one in self.graphs:
            if one.loops:
                self.ride_round(one)
                continue
            if one.name == "y = 2^x":
                self.make_room(one)
            for dot in one.passed(ride.x, ride.y):
                self.hit(one, dot)
            if not one.over and ride.x > one.ends:
                one.over = True
                self.finished(one)
        if self.path and ride.x > self.path[0].x:
            self.path.pop(0).remove()
        dry = self.rain and ride.x > self.rain[0].x + GAP / 2
        if self.rain and abs(ride.x - self.rain[0].x) < 50 and random.random() < 0.2:
            self.burst("drops", (ride.x, ride.y - 60), 3)
        if dry:
            self.wet, was_wet = False, self.wet
            self.showers += 1
            cloud = self.rain.pop(0)
            for thing in cloud.water + [cloud]:
                self.after(3, thing.remove)
            if not was_wet:                            # only when he really jumped over it
                self.good((ride.x + 34, max(ride.y - 76, 68)), 30)
        if ride.where == "air" and ride.y > TRAY and ride.x < self.top:
            ride.where = "gulls"
            self.wet = True
            self.bad(thor, "Too low!" if self.rain and ride.x > self.rain[0].x - GAP / 2 else "Too high!", 10)
            self.burst("smoke", thor, 10)
            self.sound("gull")
        if ride.x > self.top:
            self.flying = True
            self.run(self.to_the_moon())

    def make_room(self, one):
        """The numbers hop over his head when he comes, and the 64 hops ahead of him."""
        for n, word in enumerate(one.words):
            if not word.hopped and word.x - self.ride.x < 52:
                word.hopped = True
                word.glide(*((word.x, word.y - 74) if n < 6 else (word.x + 62, word.y - 6)), seconds=0.2)

    def sit(self, dt):
        """He leans forward when it goes down, and in the air his paws go up and he waves."""
        ride, self.since = self.ride, self.since + dt
        if ride.where == "line":
            pose = "ride_lean" if ride.tilt > (10 if self.pose == "ride_lean" else 16) else "ride_sit"
            if self.since < 0.18:                      # he doesn't fidget
                return
        elif ride.where == "gulls":
            pose = "ride_up"
        else:
            pose = "ride_wave" if self.since > 0.16 and self.pose == "ride_up" else "ride_up" if self.since > 0.16 or self.pose not in ("ride_up", "ride_wave") else self.pose
        if pose != self.pose:
            self.thor.picture = self.pose = pose
            self.since = 0

    def hit(self, one, dot):
        """He rolls over a dot that's lit."""
        self.hits += 1
        self.ride.push = min(90, self.ride.push + 9)
        self.sound("digit")
        self.burst("sparks", (dot.x, dot.y), 2)
        if one.name == "y = 2^x":
            n = one.got - 1
            self.score += min(2 ** n, 30)
            word = one.words[one.behind - 1]
            word.pop(1.6)
            self.after(0.2, word.remove)
            self.ride.power, self.ride.speed = True, 140 + 3 * 2 ** n
        else:
            self.score += getattr(dot, "worth", 2)

    def finished(self, one):
        if one.name == "y = 2^x":
            self.ride.power = False
        if not one.name:
            return
        if not one.whole:
            if one.got * 4 < len(one.dots) * 3:
                self.streak = 0
            else:                                      # nearly all of them, that's worth something too
                self.score += 25
                self.float("Almost all +25", (self.ride.x + 50, max(self.ride.y - 76, 68)), "good")
            return
        self.whole += 1
        self.good((self.ride.x + 34, max(self.ride.y - 76, 68)), 30)
        self.keep([(d.x, d.y) for d in one.dots])

    def ride_round(self, one):
        """In the circle every dot is his."""
        if self.ride.where == "ring":
            while one.got < 12 and self.ride.way * 12 >= one.got:
                dot = one.dots[one.got]
                one.got += 1
                self.hits += 1
                self.score += 5
                self.sound("digit")
                self.burst("stars", (dot.x, dot.y), 2)
        elif one.got and not one.over:
            one.over = True
            self.whole += 1
            self.good((self.ride.x + 40, max(self.ride.y - 76, 68)), 50)
            self.keep([(d.x, d.y) for d in one.dots + one.dots[:1]])

    def keep(self, spots):
        """A small copy of a graph he got all of flies up and stays in the sky."""
        left, high = min(x for x, y in spots), min(y for x, y in spots)
        wide, tall = max(x for x, y in spots) - left, max(y for x, y in spots) - high
        # all of them get the same size, so he sees at once which one is x^2 and which one is |x|
        self.run(self.to_the_stars([((x - left) * (18 if wide == tall else 24) / wide, (y - high) * 18 / max(tall, 1)) for x, y in spots]))

    def to_the_stars(self, spots):
        """It flies up behind him, gets small and faint, and hangs there like a sign of the stars."""
        if self.night:
            return
        copy = Line(spots, GOLD, 1, layer="floor", alpha=0.9)
        place, self.kept = 222 + 45 * (self.kept % STARS), self.kept + 1
        copy.at, copy.y = 150, 150
        if len(self.sky) >= STARS:
            self.sky.pop(0).remove()
        self.sky.append(copy)
        for n in range(54):
            k = 1 - (1 - (n + 1) / 54) ** 2
            copy.at, copy.y, copy.alpha = 150 + (place - 150) * k, 150 - 94 * k, 0.9 - 0.45 * k
            yield

    def carry(self, on):
        """Three gulls hold the chair and flap like crazy."""
        for n, gull in enumerate(self.gulls):
            gull.x = self.thor.x - 26 + 26 * n
            gull.y = self.thor.y - 92 - 8 * (n == 1) if on else -200
            gull.picture = "gull-flap" if on and int(self.time * 14 + n) % 2 else "gull"

    def wipe(self, dt):
        """The sponge is never far behind, and it comes closer when he's slow."""
        sponge, gap = self.sponge, self.ride.x - self.sponge.x
        if self.ride.where == "ring":
            # it wants to go round too, and that's too much for it
            self.sponge = None
            self.run(self.dizzy(sponge))
            return
        sponge.x += clamp(150 + gap * 0.2, 165, 400) * self.ride.cruise / 160 * dt
        sponge.x = max(sponge.x, self.ride.x - 168)
        k = self.time * 1.6 % 2
        sponge.y = 120 + 110 * (k if k < 1 else 2 - k)
        self.line.wipe(sponge.x)
        if gap < 40:
            self.bad(self.thor, "Splash!", 20)
            self.burst("drops", self.thor, 14)
            sponge.x -= 120
            self.ride.push = 90

    def dizzy(self, sponge):
        yield 0.9
        x, y = self.ride.x, LOW - ROUND
        sponge.layer = "floor"                         # behind him, so he can see himself go round
        for n in range(60):
            k = n / 60 * 2 * math.pi * 1.4
            sponge.x, sponge.y, sponge.angle = x + 60 * math.sin(k), y + 60 * math.cos(k), -math.degrees(k)
            yield
        self.sound("splash")
        self.burst("drops", sponge, 16)
        sponge.turn(sponge.angle - 500, 1.4)
        yield sponge.toss(sponge.x - 180, 420, 1.4, 40)
        sponge.remove()

    # ---- the end

    def to_the_moon(self):
        """The line ends, but the number goes on, and so does he."""
        thor, ride = self.thor, self.ride
        self.call()
        self.sound("whoosh")
        self.slow(0.7, speed=0.5)
        self.chalk.toss(self.chalk.x + 40, 360, 1, 60)
        thor.picture = "ride_up"
        thor.glide(ride.x + 330, -60, 1.1)
        yield 1.1
        for one in self.graphs:
            one.remove()
        for part in self.line.parts:
            part.remove()
        self.line.parts = []
        for one in self.town:
            one.remove()
        # from far away: he goes past the moon, and the number under him doubles and doubles
        words = Words("64", self.camera + 320, 282, 3, GOLD, layer="air")
        self.task = None
        left, seconds, n, wait = self.camera, 6.8, 6, 0
        t = 0
        while t < seconds:
            t += self.dt
            k = t / seconds
            thor.x, thor.y = left - 70 + 800 * k, 286 - 130 * math.sin(math.pi * k)
            thor.angle = -26 + 52 * k
            thor.tint = "#343a66" if abs(thor.x - left - 400) < 185 else "#96a4e2"
            thor.picture = "ride_wave" if t * 6 % 2 < 1 else "ride_up"
            wait -= self.dt
            if wait <= 0 and n < FOLD:
                n += 1
                wait = max(0.05, 0.37 * 0.93 ** (n - 6))
                words.text = commas(2 ** n)
                words.pop(1.1)
                self.call("It doubles every step", "%d times doubled" % n)
            yield
        self.score += 50
        self.best("dots", self.hits)
        self.finish("All the way to the moon!", "You hit %s." % counted(self.hits, "dot"), "If you could fold a sheet of paper 42 times, it would reach the moon.")

    def demo(self):
        """Goes to the next dot, like somebody with quick hands."""
        while True:
            spot = self.next_spot()
            if spot and abs(spot[1] - self.chalk.y) > 5:
                yield self.hold("down" if spot[1] > self.chalk.y else "up", 0.1)
            else:
                yield 0.1


def commas(n):
    """4398046511104 is easier to read as 4,398,046,511,104."""
    text, out = str(n), ""
    while len(text) > 3:
        text, out = text[:-3], "," + text[-3:] + out
    return text + out
