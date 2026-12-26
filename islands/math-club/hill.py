"""Year 1. He moves the chalk up and down, and Thor rides on the line that comes out of it, off the board and up into the night."""
import math
import random

from board import GRAPHS, LOW, ROUND, TOP, TRAY, Chalkline, Dots, Ride, down, graph, hill, jump
from job import Job, counted
from minigame import Actor, Game, Key, Line, Words, clamp, pictures, shuffled

AHEAD = 220                                            # how far the chalk is in front of Thor
SPONGE, CIRCLE, RAIN, HILL = 31, 49, 57, 82            # when the next graph is the first one of a new part, in seconds
GAP = 130                                              # how wide a rain shower is
CHALK, GOLD = "#f4f1e6", "#ffe9a8"
# what somebody drew on the board, one after the other, and it stays in the sky
TOWN = ("school", "firs", "goal", "rock", "mountain", "sign", "theater", "firs", "school", "goal", "mountain", "rock")
FOLD = 42                                              # so often a number gets doubled until it's as far as the moon
STARS = 9                                              # so many small graphs fit next to each other in the sky

pictures("y1_rider.png", 96, 96, "ride_sit ride_lean ride_up ride_wave", whole=True)


class BuildTheHill(Job, Game):
    title = "Build the Hill"
    how = "You draw a line with the chalk, and you ride on it in a chair. Go through as many dots as you can."
    controls = [("up", "chalk up"), ("down", "chalk down"), ("mouse", "works too")]
    backs = [("y1_night", -42, 0), ("y1_clouds_night", 188, 0.22), ("y1_dusk", -42, 0), ("y1_clouds", 188, 0.22), ("board", -42, 1)]
    goals = (1100, 1600, 2300)
    sounds_like = "school"
    moves = []
    school = "Math Club meets in {where} on {days} from {time}."

    def start(self):
        self.line = Chalkline(-40, 200)                # it comes from outside the picture and goes on under him
        self.line.draw_to(150 + AHEAD, 200)
        self.ride = Ride(self.line, 150, 200)
        self.thor = Actor("ride_sit", 150, 200, joint=(48, 95), shadow=False)
        self.pose, self.since = "ride_sit", 0          # how he sits there, and for how long
        self.chalk = Actor("chalk_piece", 150 + AHEAD, 200, layer="air", joint=(2, 14), shadow=False)
        self.keys = [Key("up", layer="air"), Key("down", layer="air")]
        self.gulls = [Actor("gull", 0, -200, face="east", shadow=False, layer="air") for _ in range(3)]
        self.puffs = [Actor("y1_puff_%d" % n, 260 * n, 352, layer="air", shadow=False, alpha=0, tint="#8d5c7c") for n in (1, 2, 3)]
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
        self.task = "Move the chalk up and down to hit the dots"
        self.sponge = self.ring = None
        self.rain, self.path = [], []                  # the showers, and the way he's going to fly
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
        for key in self.keys:
            key.remove()
        self.keys = []
        self.task = "Draw the line through every dot"
        yield self.until(lambda: self.chalk.x > self.starts.get("sponge", 1e9))
        self.news("Somebody's wiping the board!", "The dots make you faster.")
        self.task = "Hit the dots to get away from the sponge"
        self.sponge = Actor("sponge", self.camera - 60, 170, joint="middle", layer="air", shadow=False)
        yield self.until(lambda: self.chalk.x > self.starts.get("circle", 1e9))
        self.task = "This one draws itself. Hold on!"
        yield self.until(lambda: self.chalk.x > self.starts.get("rain", 1e9))
        self.news("The chalk can't draw where it rains", "Go up right before it, and you jump over it.", 5)
        self.task = "Go up before the rain and jump"
        yield self.until(lambda: self.chalk.x > self.starts.get("hill", 1e9))
        self.fall_night()
        self.news("Every number is twice as big", "1, 2, 4, 8, 16 and so on. Follow them up.", 4)
        self.task = "The last hill! It doubles every step"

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
        self.move_chalk(dt)
        while self.free < self.camera + 720 and self.top > 1e8:
            self.next_graph()
        self.go(dt)
        if self.sponge:
            self.wipe(dt)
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

    def move_chalk(self, dt):
        """The line gets steeper bit by bit, so it's always smooth."""
        chalk = self.chalk
        if self.arrows[1]:
            self.by_mouse = False
        elif self.mouse and self.hand is not None and abs(self.mouse[1] - self.hand) > 1:
            self.by_mouse = True
        self.hand = self.mouse[1] if self.mouse else None
        if self.ring and chalk.x >= self.ring[0]:
            self.draw_the_circle(dt)
            return
        turns, most = 11, 2.0 if self.top < 1e8 and chalk.x > self.top - 330 else 1.2
        if self.by_mouse and self.mouse:
            want = clamp((self.mouse[1] - chalk.y) / 36, -0.75 * most, 0.75 * most)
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
            for one in self.graphs:
                one.touch(x, y)
        for key, y in zip(self.keys, (-34, 34)):
            key.x, key.y = chalk.x + 14, chalk.y + y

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
            self.add("", down(self.free, last), 90)
            self.add("y = 2^x", hill(self.free, 4), 30)
            self.number(self.graphs[-1])
            self.add("", down(self.free + 40, self.graphs[-1].dots[-1].y, 260), 100)
            self.add("y = 2^x", hill(self.free, 6), 400)
            self.number(self.graphs[-1])
            self.top = self.graphs[-1].ends
        elif t > RAIN:
            self.begins("rain")
            name = "y = x" if len(self.rain) % 2 else "y = x^2"
            self.add(name, graph(name, self.free, last), GAP + 200)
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
            name = min(self.bag[:3], key=lambda g: abs(graph(g, 0, last)[0][1] - last)) if self.many > 2 else ("y = x", "y = -|x|")[self.many - 1]
            if name in self.bag:
                self.bag.remove(name)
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
        was = ride.where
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
            cloud = self.rain.pop(0)
            for thing in cloud.water + [cloud]:
                self.after(3, thing.remove)
            if not was_wet:                            # only when he really jumped over it
                self.good((ride.x + 34, max(ride.y - 60, 84)), 30)
        if ride.where == "air" and ride.y > TRAY and ride.x < self.top:
            ride.where = "gulls"
            self.wet = True
            self.bad(thor, "Poof!", 20)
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
            self.score += 5

    def finished(self, one):
        if one.name == "y = 2^x":
            self.ride.power = False
        if not one.name:
            return
        if not one.whole:
            self.streak = 0
            return
        self.whole += 1
        self.good((self.ride.x + 34, max(self.ride.y - 60, 84)), 20)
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
            self.good((self.ride.x + 40, max(self.ride.y - 60, 84)), 50)
            self.keep([(d.x, d.y) for d in one.dots + one.dots[:1]])

    def keep(self, spots):
        """A small copy of a graph he got all of flies up and stays in the sky."""
        left, high = min(x for x, y in spots), min(y for x, y in spots)
        wide, tall = max(x for x, y in spots) - left, max(y for x, y in spots) - high
        # all of them get the same size, so he sees at once which one is x^2 and which one is |x|
        self.run(self.to_the_stars([((x - left) * (18 if wide == tall else 24) / wide, (y - high) * 18 / tall) for x, y in spots]))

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
        sponge.x += clamp(150 + gap * 0.2, 165, 400) * dt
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
        self.score += 100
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
