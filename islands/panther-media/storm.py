"""Year 3. The news is about the big windstorm, and the reporter hangs on his microphone cable over the van like a kite."""
import math
import random

from minigame import Actor, Game, KeyPlate, Line, Words, clamp, people, pictures

pictures("thor_storm.png", 128, 72, ["fly%d" % n for n in range(8)], whole=True)
pictures("thor_coat.png", 72, 84, "coat coat_talks coat_side", whole=True)
pictures("audience.png", 50, 72, ["seat%d_%d" % (n, way) for n in range(29) for way in range(4)], whole=True)
pictures("headlight.png", 170, 58, "headlight", whole=True)     # light fades out, so the game may not cut its thin edges off
pictures("spot.png", 230, 92, "spot", whole=True)
pictures("theater_glow.png", 420, 260, "theater_glow", whole=True)
pictures("theater_beam.png", 300, 104, "theater_beam", whole=True)
pictures("players.png", 84, 84, ["cards%d%s" % (n, w) for n in range(3) for w in ("", "_wave")], whole=True)
pictures("lineman.png", 64, 84, "lineman lineman_2", whole=True)
pictures("on_air.png", 60, 60, "on_air", whole=True)
pictures("off_air.png", 60, 60, "off_air", whole=True)
pictures("bulbs.png", 17, 17, "bulb_on bulb_off", whole=True)
people("girl-red-braids boy-knit-hat")

GOOD, BAD, TOLD = "#ffd98a", "#ff6b4f", "#ffcf5c"        # the golden corners are the picture people see at home, the same ones in all four years
DRUM = (252, 175)                                        # the drum on the van, where his cable comes from
ROAD = 268                                               # and where its wheels are
CLOUDS = 538                                             # and the clouds after this many
LONG = 660                                               # the street goes on after this many pixels
# where the light of each of the six houses is, counted from the middle of the street and its lower edge. late.py says it
LIGHTS = [(-280.0, -152), (-163.5, -10), (-51.5, -104), (65.5, -9), (172.0, -7), (287.0, -104)]

# what he says, how long there's time for it, how much of that he has to be in the picture, and how big the picture is
STORIES = [
    ("I'M LIVE, AND I'M FLYING.", 22, .2, 190, 138),
    ("THERE'S A TRAMPOLINE IN A TREE.", 10, .5, 196, 124),
    ("THE THIRD TRASH CAN IS WINNING.", 10.4, .58, 196, 122),
    ("THIS GOOSE IS FLYING BACKWARDS.", 8.5, .72, 210, 124),
    ("LOTS OF HOMES HAVE NO POWER.", 8, .74, 180, 118),
    ("SOME PLAY CARDS, SOME FIX THE POWER ALL NIGHT.", 11.4, .66, 270, 136),
    ("WHO LEFT THE LAUNDRY OUT?", 12, .46, 184, 114),
    ("WHO LOST A GIANT TURKEY?", 10, .54, 188, 116),
    ("THERE'S ONE LIGHT LEFT. LET'S LOOK.", 11, .62, 180, 116)]
# the small line on top: what's different in this story
NOTES = ["You only talk while you're inside.", "The trampoline throws you back up.", "The trash cans can't hurt you.", "Stay beside the goose. She's friendly.",
         "The wind pushes you. Push back.", "The van does the driving here.", "Fly under the laundry, then over it.", "The turkey is coming. Fly over it.",
         "The cable is off. You're really flying."]
FREE = {0: 1.6, 6: 1.6, 7: 1}                            # so many seconds outside cost nothing where the picture jumps away by itself
MORE = 3                                                 # a story that's half told gets this many seconds more
EDGE = (20, 16)                                          # so much of him still has to be in the picture
LAST = "AND THE SCHOOL PLAY OPENS THIS WEEK."


class Storm(Game):
    title = "Live in the Storm"
    how = "You're the reporter, and you're live. Stay inside the corners until the story is told."
    controls = [("arrows", "fly"), ("mouse", "he flies to it")]
    arrows_by = "mouse"
    scene = "storm_sky"
    goals = (110, 165, 189)
    sounds_like = "summit"

    def start(self):
        self.k, self.told, self.on_air, self.t = -1, 0, False, 0
        self.text, self.said, self.need, self.done = "", 0, 1, False
        self.fx, self.fy, self.wide_, self.tall = 220, 118, 190, 130
        self.behind = self.tried = 0                        # stories in a row that got away from him, and how long he really steered in this one
        self.outside, self.outs = 0, []                      # how long he was gone after he was in once
        self.shares, self.inside = [], 0                    # how much of every story he was in the picture, for the test
        self.near = self.free = self.up = self.dark = False
        self.px, self.py, self.vx, self.vy = 186, 240, 0, 0
        self.long, self.hurt, self.hand = 150, 0, None
        self.help_ = min(3, self.lost_rounds)               # after a lost round the picture is bigger and slower
        self.line_, self.line_at, self.out_ = None, 0, 0
        self.speed_, self.wants_, self.gust, self.sink = 0, 0, 0, 0
        self.fly, self.toys, self.sock, self.back_on = [], [], None, []
        # the sky, the street with the lights of its houses, the van
        self.skies = [Actor("storm_clouds", 200 + CLOUDS * n, 0.2, z=-215, layer="floor", shadow=False) for n in range(3)]
        self.sky_ = 200
        self.bolt = Actor("bolt0", 200, 0.4, z=-90, layer="floor", shadow=False, alpha=0)
        self.street, self.lights = [], []
        for n in range(3):                                                   # three of them, with two you see where the town ends for a moment
            road = Actor("street", 230 + LONG * n, 2 + n * 0.1, z=-300, layer="floor", shadow=False)
            road.at_ = road.x
            self.street.append(road)
            for i, (x, y) in enumerate(LIGHTS):
                one = Actor("lights%d" % i, 0, 0, layer="floor", shadow=False)
                road.attach(one, x, y)
                self.lights.append(one)
        self.headlight = Actor("headlight", 322, ROAD - 1, z=24, joint="left", shadow=False, alpha=0.9)
        self.van = Actor("news_van", 261, ROAD)
        self.flag = Actor("flag-teal", 0, 0, shadow=False, joint="bottom")
        self.van.attach(self.flag, 52, -92)
        self.spot = Actor("spot", 286, ROAD + 1, z=92, joint="left", shadow=False, alpha=0.85)
        self.cable = Line([DRUM, DRUM], "#a58d76", 2, layer="air")
        self.thor = Actor("coat_side", 150, ROAD, layer="air", shadow=False, joint="bottom")
        self.back = Line([], "#0d141c", 7, layer="screen", alpha=0, y=-1003)   # a dark edge, so you find the corners in front of every house
        self.corners = Line([], GOOD, 3, layer="screen", alpha=0, y=-1000)   # so far up that the key always lies over them, lies_at() brings them down
        self.bar = Line([], TOLD, 5, layer="screen", alpha=0, y=-1001)       # it hangs under the picture and says how much of the story is told
        self.empty = Line([], "#47606c", 5, layer="screen", alpha=0, y=-1002)
        self.tip = KeyPlate(None, "", self.thor, layer="screen")
        # the news runs along the bottom like on TV: a red lamp that says if he's on the air, the sentence, and a bulb for every story
        self.band = Actor("news_band", 320, 300, z=-45, layer="screen", shadow=False)
        self.lamp = Actor("off_air", 32, 301, z=-16, layer="screen", shadow=False)
        self.whole_ = Words("", 64, 303, 2, "#5f7078", align="left", layer="screen", z=-1)   # the whole sentence, pale, and what he said already on top of it
        self.news = Words("", 64, 303, 2, align="left", layer="screen", z=1)
        self.bulbs = [Actor("bulb_off", 492 + 14.8 * n, 302, z=3, layer="screen", shadow=False) for n in range(10)]
        self.rain = [Actor("rain", random.randint(0, 700), 50 + 130 * n, layer="air", shadow=False, alpha=0.8) for n in range(5)]
        self.firs = [Actor("fore_fir", 120 + 330 * n, 332, layer="front", shadow=False) for n in range(3)]
        self.leaves = [Actor(("thin-leaf", "curled-leaf")[n % 2], random.randint(0, 640), random.randint(30, 230), layer="air", shadow=False, scale=0.8) for n in range(4)]

    # ---- the wind and the cable

    def steers(self):
        """where he pushes: the arrows, or toward the mouse, whichever he used last"""
        a, b = self.arrows
        if a or b:
            self.hand = "keys"
            n = 900 if not (a and b) else 700
            return a * n, b * n
        if self.mouse and (self.mouse_moved or self.hand == "mouse"):
            self.hand = "mouse"
            x, y = (self.mouse[0] - self.px) * 20, (self.mouse[1] - self.py) * 20
            n = max(1, math.sqrt(x * x + y * y) / 1500)
            return x / n, y / n
        return 0, 0

    def flies(self, dt):
        t = self.time
        fx, fy = self.steers()
        still = not fx and not fy
        if self.arrows[0] or self.arrows[1] or self.mouse_moved:
            self.tried += dt
        if self.hurt > 0:
            self.hurt -= dt
            fx, fy = -500, 200 * math.sin(t * 20)
        # the van brakes and he swings forward, it drives off and he stays behind
        old = self.speed_
        self.speed_ += clamp(self.wants_ - self.speed_, -1100 * dt, 520 * dt)
        if not self.free:
            self.vx -= (self.speed_ - old) * (1.0 if self.speed_ < old else 0.5)
        calm = 0.4 if self.near else 1
        wind = 0 if self.free else -260 * calm - (460 if self.near else 520) * self.gust - (self.speed_ - 60) * 0.9 * calm
        # in the picture somebody holds the cable, so he nearly stops when he lets go. and with the mouse he stops where it points
        slow = 5 if self.hand == "mouse" and not still else 1.9 if self.free else 5 if self.near and still else 2.6
        self.vx += (fx + wind - slow * self.vx) * dt
        self.vy += (fy - (0 if self.free else 90 * calm) + 160 * self.gust * math.sin(t * 6) - slow * self.vy) * dt
        self.px += self.vx * dt
        self.py += self.vy * dt
        x, y = self.px - DRUM[0], self.py - DRUM[1]
        far = math.sqrt(x * x + y * y)
        if far > self.long and not self.free:                               # the cable is at its end, and he swings around it
            nx, ny = x / far, y / far
            self.px, self.py = DRUM[0] + nx * self.long, DRUM[1] + ny * self.long
            out = self.vx * nx + self.vy * ny
            if out > 0:
                self.vx, self.vy = self.vx - 1.1 * out * nx, self.vy - 1.1 * out * ny
        self.py = clamp(self.py, 62, 218)
        self.px = clamp(self.px, 40, 600)
        thor = self.thor
        thor.x, thor.y = self.px, self.py
        thor.picture = "fly%d" % (int(t * (15 + 8 * self.gust)) % 8)
        if self.hurt > 0:
            thor.angle += 900 * dt
        else:
            to = clamp(self.vy * 0.09, -30, 30) + 5 * math.sin(t * 5) - 6
            thor.angle = ((thor.angle + 180) % 360) - 180
            thor.angle += (to - thor.angle) * min(1, dt * 9)

    def cable_(self):
        """from the drum to his microphone, and it hangs through when he's close"""
        t, a = self.time, math.radians(self.thor.angle)
        mx, my = self.px + 47 * math.cos(a) - 8 * math.sin(a), self.py + 47 * math.sin(a) + 8 * math.cos(a)
        if self.free:
            self.cable.points = [(mx, my), (mx - 30, my + 26 + 5 * math.sin(t * 5)), (mx - 80, my + 30 + 9 * math.sin(t * 5 - 1)), (mx - 140, my + 22 + 14 * math.sin(t * 5 - 2)), (mx - 190, my + 30 + 18 * math.sin(t * 5 - 3))]
            return
        slack = max(0, self.long - math.sqrt((mx - DRUM[0]) ** 2 + (my - DRUM[1]) ** 2)) * 0.4 + 3
        shake = 3 * math.sin(t * 17)
        x, y = DRUM
        self.cable.points = [(x, y), (x + (mx - x) * 0.3, y + (my - y) * 0.3 + slack * 0.8 + shake), (x + (mx - x) * 0.65, y + (my - y) * 0.65 + slack - shake), (mx, my)]

    def world(self, dt):
        """everything goes by to the left, what's close goes by faster"""
        go = self.speed_ * dt
        # what nobody can see moving doesn't get moved, half a pixel is the least. that's half the work for a slow computer
        self.sky_ -= go * 0.1 + 9 * dt
        if self.skies and self.sky_ < -CLOUDS / 2 - 60:
            self.sky_ += CLOUDS
            self.skies.append(self.skies.pop(0))
        for n, sky in enumerate(self.skies):
            sky.x = int(self.sky_ * 2) / 2 + CLOUDS * n
            sky.z = -215 - self.sink * 0.24
        for road in self.street:
            road.at_ -= go
            if road.at_ < -LONG / 2 - 60:                                    # the browser shows a bit more on both sides than the 640 in here
                road.at_ += LONG * 3
            x = int(road.at_ * 2) / 2 if road.at_ < LONG / 2 + 740 else LONG / 2 + 740    # as long as nobody sees it, it stands still with all its lights
            if road.x != x:
                road.x = x
            road.z = -300 - self.sink
        for fir in self.firs:
            fir.x -= go * 1.7
            fir.z = -self.sink * 1.5
            if fir.x < -110:
                fir.x += random.randint(960, 1300)
        for one in self.rain:
            one.x -= (820 + self.speed_ * 0.4) * dt
            one.y += 270 * dt
            if one.x < -140:
                one.x, one.y = 700 + random.randint(0, 200), random.randint(-20, 330)
        for one in self.leaves:
            one.x -= (420 + 300 * self.gust + self.speed_) * dt
            one.y += 40 * math.sin(self.time * 4 + one.x * 0.02) * dt
            one.angle -= 400 * dt
            if one.x < -20:
                one.x, one.y = 660, random.randint(20, 240)
        self.van.angle = round(0.7 * math.sin(self.time * (11 if self.speed_ > 40 else 5)), 1)
        self.van.x = 261 + round(3 * math.sin(self.time * 2)) / 2
        a = math.degrees(math.atan2(self.py - ROAD + 91, self.px - 286))
        self.spot.angle = round(a * 2) / 2
        self.van.z = self.headlight.z = self.spot.z = 0
        self.van.z, self.headlight.z, self.spot.z = -self.sink, 24 - self.sink, 92 - self.sink

    # ---- the picture at home and what he says in it

    def show(self, dt):
        t, k = self.t, min(1, dt * 14)
        if self.text:
            x, y = getattr(self, "path%d" % self.k)(t)
            y = clamp(y, 42 + self.tall / 2, 272 - self.tall / 2)               # it never goes behind the sign on top or the news
            self.fx += (x - self.fx) * k
            self.fy += (y - self.fy) * k
        self.lies_at(self.fx, self.fy)
        inside = bool(self.text) and abs(self.fx - self.px) < self.wide_ / 2 - EDGE[0] and abs(self.fy - self.py) < self.tall / 2 - EDGE[1] and self.hurt <= 0
        if inside != self.near:
            self.near = inside
            if self.text and not self.done:
                self.sound("shutter" if inside else "switch")
        self.corners.color = GOOD if self.near or self.done else BAD
        self.lamp.picture = "on_air" if self.near else "off_air"
        if not self.text:
            return
        if self.near:
            self.inside += dt
            if not self.done:
                self.said += dt
        elif self.inside and not self.done:
            self.outside += dt
        n = min(len(self.text), int(len(self.text) * self.said / self.need + 0.001))
        if not self.done:
            shown = self.text[:n]
            if shown != self.news.text:
                self.news.text = shown
                if n % 3 == 0:
                    self.sound("key")
        self.fills(1 if self.done else self.said / self.need)
        if n >= len(self.text) and not self.done:
            self.done = True
            self.tells()
        self.says_line(dt)

    def lies_at(self, x, y):
        for one in (self.corners, self.back, self.bar, self.empty):
            one.x, one.z = x, one.y - y

    def fills(self, part):
        w = self.wide_ / 2 - 30
        full = int(w * 2 * min(1, part))
        if full != self.full_:
            self.full_ = full
            self.bar.points = [(-w, self.tall / 2), (-w + full, self.tall / 2)] if full else []

    full_ = 0

    def line(self, text, sub):
        if (text, sub) != self.line_:
            self.line_ = text, sub
            self.call(text, sub)

    def says_line(self, dt):
        """the one thing to do right now"""
        self.out_ = 0 if self.near else self.out_ + dt
        if self.done:
            return
        late = self.ends() - self.t < 3.5 and self.k
        if self.near:
            now = "Almost! Stay inside" if late else "Stay in until the bar is full"
        elif self.out_ > 0.1 or self.line_ is None:             # red corners and the line on top say the same
            now = "Quick, back into the corners" if late else "Fly into the corners"
        else:
            return
        if self.time > self.line_at or now[:4] != self.line_[0][:4]:
            self.line_at = self.time + 0.5
            self.line(now, NOTES[self.k])

    def tips(self):
        """the key he needs now, right at him"""
        tip = self.tip
        # over his head, or under him when the sign on top is in the way
        tip.aside = 0, (150 if self.py < 124 else 12)
        if not self.up or self.hurt > 0:
            return tip.show()
        for f in self.fly:
            if f.kind != "flies" and -f.half[0] < f.x - self.px < 300 + f.half[0] and abs(f.row - self.py) < f.half[1] + 8:
                up = f.row >= self.py if f.kind == "air" else f.row > 130
                if self.py < 84:
                    up = False
                if f.kind == "stuck":
                    return tip.show("up", "Over it") if up else tip.show("down", "Under it")
                return tip.show("up", "Dodge") if up else tip.show("down", "Dodge")
        if not self.text or self.near or self.done:
            return tip.show()
        x, y = self.fx - self.px, self.fy - self.py
        wide, tall = abs(x) - self.wide_ / 2 + EDGE[0], abs(y) - self.tall / 2 + EDGE[1]
        if wide > tall:
            return tip.show("right", "Right") if x > 0 else tip.show("left", "Left")
        return tip.show("down", "Down") if y > 0 else tip.show("up", "Up")

    def tells(self):
        """a story is told: a click, the news turns gold, and its bulb goes on"""
        bulb = self.bulbs[min(9, self.k)]
        self.told += 1
        # 10 for the story, and up to 10 more for staying in. a second outside costs 3
        extra = 10 if self.k > 8 else max(0, 10 - int(3 * max(0, self.outside - FREE.get(self.k, 0)) + 0.5))
        self.score += 10 + extra
        if self.k < 9:
            self.float("+%d" % (10 + extra) + (" You never left!" if extra == 10 else ""), (self.fx, self.fy - 20), "good")
        self.news.color = TOLD
        self.news.pop(1.06)
        bulb.picture = "bulb_on"
        bulb.pop(1.7)
        self.sound("switch")
        self.burst("stars", (self.fx, self.fy), 8)
        if self.k < 9:
            self.line("That story is told!", "Every second outside costs 3 points." if self.told == 1 else self.counts())
        else:
            self.line("You're in the school play!", self.counts())
        if self.k == 5:
            self.run(self.power_back())

    def counts(self):
        return "%d of 10 stories %s on the air" % (self.told, "is" if self.told == 1 else "are")

    def update(self, dt):
        self.t += dt
        if self.up:
            self.flies(dt)
            self.cable_()
            self.things(dt)
            self.show(dt)
        self.tips()
        self.world(dt)

    # ---- what flies around

    def throw(self, picture, row, fast, turns=True, half=(28, 28), kind="air"):
        one = Actor(picture, 720, row, layer="air" if kind == "air" else None, shadow=False, joint="middle", fast=fast, row=row, turns=random.choice((-200, 210, 280)) if turns else 0, half=half, kind=kind, seed=random.uniform(0, 6))
        self.fly.append(one)
        return one

    def things(self, dt):
        t = self.time
        for f in list(self.fly):
            f.x -= (f.fast + (self.speed_ if f.kind == "stuck" else 0)) * dt
            f.y = f.row + (10 * math.sin(t * 5 + f.seed) if f.kind == "air" else 0)
            f.angle += f.turns * dt
            if f.x < -140:
                self.fly.remove(f)
                f.remove()
            elif self.hurt <= 0 and not self.done_flying and abs(f.x - self.px) < f.half[0] + 18 and abs(f.y - self.py) < f.half[1]:
                self.hit(f)
        for toy in list(self.toys):
            toy.x -= (self.speed_ + toy.own) * dt
            if toy.x < -160:
                self.toys.remove(toy)
                toy.remove()
        more = getattr(self, "step%d" % self.k, None)
        if more and self.text:
            more(dt)

    done_flying = False

    def hit(self, f):
        self.hurt = 0.7
        self.shake(5)
        self.sound("knock")
        self.burst("stars", (self.px, self.py), 5)
        self.float("OOF", (self.px, self.py - 34), "bad")
        if f.kind == "stuck":                                             # the laundry stays where it is, and one sock comes along
            if not self.sock:
                self.sock = Actor("fly_sock", 0, 0, layer="air", shadow=False, joint="top", angle=20, scale=0.8)
                self.thor.attach(self.sock, 14, -30)
        else:
            self.fly.remove(f)
            f.toss(f.x - 120, 330, 0.7, 60)
            self.after(0.7, f.remove)

    def boing(self, much):
        self.vy = -much
        self.sound("sail")
        self.sound("whoosh")

    def blows(self, seconds=0.9):
        """you hear a gust a moment before it's there, and the flag on the van lies down flat"""
        self.sound("leaves")
        self.flag.turn(-82, 0.25)
        for one in self.leaves:
            one.x, one.y = random.randint(660, 900), random.randint(40, 220)
        yield 0.55
        self.gust = 1
        self.sound("sail")
        yield seconds
        self.gust = 0
        self.flag.turn(-14, 0.4)

    def flash(self, n=0):
        """lightning, and the thunder comes a little later"""
        bolt = self.bolt
        bolt.picture = "bolt%d" % n
        bolt.x = random.randint(90, 560)
        bolt.z = -random.randint(70, 110)
        for a in (1, 0.2, 0.9, 0.5, 0.2, 0):
            bolt.alpha = a
            for sky in self.skies:
                sky.tint = "#ffffff" if a > 0.6 else "#c8d4e4"
            yield 0.05
        for sky in self.skies:
            sky.tint = None
        yield random.uniform(0.3, 0.9)
        self.sound("thunder")

    def storms(self):
        """lightning once in a while, all the way through"""
        while not self.free:
            yield random.uniform(4, 7)
            if not self.free:
                self.run(self.flash(random.choice((0, 1, 2))))

    # ---- the stories. path is where the picture is, begin sets it up, step is what happens in every step

    def path0(self, t):
        """the first one teaches it, so the picture waits for him: to the right, to the left, and then up and down"""
        part = self.said / self.need
        if part < 0.34:
            return 340, 128
        if part < 0.67:
            return 170, 128
        return 272, 170

    def path1(self, t):
        u = math.cos(math.pi * t * self.slow() / 2.1)
        return 336 - 20 * u, 136 + 36 * u

    def slow(self):
        return 1 - 0.1 * self.help_

    def begin1(self):
        self.tree = Actor("tree", 366, 460, layer="air", shadow=False, angle=-13, own=0)
        self.toys.append(self.tree)
        self.tree.glide(366, 300, 0.5)

    def step1(self, dt):
        if not self.tree.gone and abs(self.tree.x - 10 - self.px) < 70 and 158 < self.py < 210 and self.vy > -40:
            self.boing(430)
            self.tree.y += 10
            self.tree.glide(self.tree.x, 300, 0.25)
            self.burst("dust", (self.px, 196), 6)

    def path2(self, t):
        u = t % 4.6
        return (380 - 230 * u / 3 if u < 3 else 150 + 230 * (u - 3) / 1.6), 152

    def step2(self, dt):
        if self.t % 4.6 < dt and self.t < 9:
            self.sound("metal")
            for n in range(3):
                can = Actor("fly_can", 560 + 74 * n, 256, layer="air", shadow=False, joint="middle", own=(118, 132, 196)[n], seed=n * 2.1)
                self.toys.append(can)
        for can in self.toys:
            if can.picture == "fly_can":
                hop = abs(math.sin(self.time * 5 + can.seed))
                can.y = 248 - 42 * hop
                can.angle -= 380 * dt
                if abs(can.x - self.px) < 34 and abs(can.y - self.py) < 38 and self.vy > -120:
                    self.vy = -300                                             # a can only bumps him up, that's funny and costs nothing
                    self.sound("knock")

    def path3(self, t):
        g = self.goose
        return (g.x - 50 if g and not g.gone else 280), (g.y - 2 if g and not g.gone else 96)

    goose = turkey = window = None

    def begin3(self):
        self.goose = Actor("fly_goose_storm", 700, 100, layer="air", shadow=False, joint="middle", back=0)
        self.run(self.blows_at(2.2, 5.3))
        self.after(4.2, self.honk)

    def blows_at(self, *times):
        for t in times:
            yield self.until(lambda: self.t >= t)
            self.run(self.blows())

    def honk(self):
        if self.goose and not self.goose.gone:
            self.goose.say("HONK", 1.2)
            self.sound("gull")

    def step3(self, dt):
        g, t = self.goose, self.t
        g.back += ((120 if self.gust else 0) - g.back) * min(1, dt * 5)
        g.x += (340 + 46 * math.sin(0.9 * t) - g.back - g.x) * min(1, dt * 4)
        g.y = 116 + 26 * math.sin(1.5 * t)
        g.angle = -8 + 15 * math.sin(t * (26 if self.gust else 19))

    def path4(self, t):
        return 214, 98

    def begin4(self):
        self.run(self.lights_out())
        self.run(self.blows_at(1.8, 4.6))

    def lights_out(self):
        """one house after the other, from the right to the left, and it comes at you like a wave"""
        yield 0.5
        order = sorted(self.lights, key=lambda a: -a.x)
        for one in order:
            if -60 < one.x < 700:
                self.sound("switch")
                for a in (0.2, 1, 0.1, 0.6, 0):
                    one.alpha = a
                    yield 0.045
            one.alpha = 0
        self.dark = True
        self.darkness = 0.42
        self.thor.shines, self.van.shines = 60, 80
        for n in (1, 4, 8):                                                 # a candle here and there
            self.run(self.candle(self.lights[n]))

    def candle(self, one):
        yield random.uniform(1, 2)
        while not self.free and one not in self.back_on:
            one.alpha = random.uniform(0.22, 0.36)
            yield random.uniform(0.08, 0.2)

    def path5(self, t):
        return (396, 118) if t < 4.6 else (396 + 22 * min(1, t - 4.6), 118 - 24 * min(1, t - 4.6))

    def home(self):
        """a house close to the road, and behind its big window three people, a lantern and a deck of cards"""
        w = self.window = Actor("near_house", 921, 250, layer="floor", shadow=False, own=0)
        self.toys.append(w)
        self.cards = []
        for n, x in ((0, 0), (1, -35), (2, 36)):
            one = Actor("cards%d" % n, 0, 0, layer="floor", shadow=False)
            w.attach(one, x, -48 if n else -51)
            self.cards.append(one)
        w.attach(Actor("near_table", 0, 0, layer="floor", shadow=False), 0, -62)
        w.attach(Actor("near_lantern", 0, 0, layer="floor", shadow=False, shines=84), -44, -30)
        self.run(self.plays_cards(w))

    def plays_cards(self, w):
        """they look at their cards, one after the other lifts them a little, and all the time the lantern flickers"""
        n = 0
        while not w.gone:
            yield random.uniform(0.3, 0.6)
            n = (n + 1) % 3
            if self.cards[n].picture == "cards%d" % n:
                self.cards[n].hop(3)

    def begin5(self):
        """first the ones who wait, and then the van drives on to the ones who put the power back on"""
        self.after(1.0, self.wave_, 0)
        self.after(1.5, self.wave_, 1)
        self.after(1.9, self.wave_, 2)
        self.after(1.9, self.cards[2].say, "Hi! We're okay!", 1.8)
        self.after(4.3, self.crew_)

    def wave_(self, n):
        self.cards[n].picture = "cards%d_wave" % n
        self.cards[n].hop(8)
        yield 1.6
        if not self.cards[n].gone:
            self.cards[n].picture = "cards%d" % n

    def crew_(self):
        self.wants_ = 340
        self.sound("motor")
        far = 350                                                            # so far he drives until he stands next to them
        pole = self.pole_ = Actor("power_pole", 574 + far, 254, layer="floor", shadow=False, own=0)
        truck = self.truck = Actor("repair_truck", 430 + far, 261, layer="floor", shadow=False, own=0, shines=70)
        self.toys += [pole, truck]
        self.zaps = []
        for n, (x, y) in enumerate(((-42, -171), (28, -183))):
            zap = Actor("sparks%d" % n, 0, 0, layer="air", shadow=False, shines=46)
            pole.attach(zap, x, y)
            self.zaps.append(zap)
        self.lineman = Actor("lineman", 0, 0, layer="floor", shadow=False, shines=40)
        truck.attach(self.lineman, 78, -146)
        truck.attach(Actor("lift_basket", 0, 0, layer="floor", shadow=False), 78, -142)
        self.run(self.sparks_(pole))
        yield 1.18
        self.wants_ = 0
        self.sound("hull")
        yield 1.0
        self.thor.say("Thank you!", 1.5)
        yield 0.8
        self.lineman.flip = True
        self.lineman.hop(5)
        self.lineman.say("Nearly done!", 1.5)
        yield 1.4
        self.lineman.flip = False

    def sparks_(self, pole):
        """it cracks and flashes up there, and now and then one falls down onto the road"""
        n = 0
        while not pole.gone and self.k == 5:
            for zap in self.zaps:
                zap.alpha = random.choice((0, 0, 1, 1, 0.6))
                zap.flip = random.random() < 0.3
                zap.shines = 60 if zap.alpha > 0.5 else 20
            n += 1
            if n % 5 == 0 and pole.x < 640:
                self.sound("tap")
                drop = Actor("spark_drop", pole.x + random.choice((-44, 24)), 254, z=196, layer="air", shadow=False)
                drop.toss(drop.x + random.randint(-46, 30), 256, 0.8, 10, 0)
                self.after(0.85, drop.remove)
            yield 0.07
        for zap in self.zaps:
            if not zap.gone:
                zap.alpha = 0

    def power_back(self):
        """somebody up there closes the right switch, and every second house has light again"""
        self.sound("breaker")
        self.shake(3)
        self.darkness = 0.2
        self.back_on = [one for n, one in enumerate(sorted(self.lights, key=lambda a: a.x)) if n % 3]
        for one in self.back_on:
            if -60 < one.x < 700:
                self.sound("switch")
                for a in (0.3, 1, 0.2):
                    one.alpha = a
                    yield 0.035
            one.alpha = 1

    def path6(self, t):
        return ((240, 196), (300, 104), (350, 196), (250, 104))[min(3, int(t / 3))]

    def begin6(self):
        self.long = 200
        self.shake(4)
        self.sound("rope")
        self.lines = 0

    def step6(self, dt):
        # one line for every time the picture changes its place, and it always hangs in the other half
        if self.lines < 4 and self.t > self.lines * 3 + 0.5:
            self.throw("fly_laundry", 204 if self.lines % 2 else 84, 110 - 15 * self.help_, turns=False, half=(112, 30), kind="stuck")
            self.lines += 1

    def path7(self, t):
        u = self.turkey
        return 262 + 84 * math.sin(1.05 * self.slow() * t), 100 if u and not u.gone and 190 < u.x < 600 else 158

    def begin7(self):
        self.after(0.1, self.gobble)
        self.after(3.1, self.gobble)
        self.after(6.0, self.gobble)

    def gobble(self):
        self.turkey = Actor("turkey", 760, 262, layer="air", shadow=False, joint="bottom", own=236, seed=0)
        self.toys.append(self.turkey)
        self.sound("whoosh")

    def step7(self, dt):
        u = self.turkey
        if not u or u.gone:
            return
        hop = abs(math.sin(u.x / 92))
        u.y = 270 - 54 * hop
        u.angle = 9 * math.sin(u.x / 60)
        x, y = self.px - u.x, self.py - (u.y - 74)
        if x * x + y * y < 84 * 84 and self.vy > -200:
            self.boing(400)
            u.pop(1.08)

    def path8(self, t):
        t *= self.slow()
        return 320 + 150 * math.sin(0.75 * t), 146 + 44 * math.sin(1.2 * t)

    def begin8(self):
        """the cable slips off the drum. no wind, nothing pulls any more, and the town sinks down"""
        self.free = True
        self.sound("breaker")
        self.sound("cork_pop")
        self.darkness = 0.1                                                  # the clouds up here are bright, and the town under them is black
        self.spot.alpha = self.headlight.alpha = 0
        for one in self.rain + self.leaves:
            one.alpha = 0
        self.beacon = Actor("theater_glow", 640, 1, layer="floor", shadow=False, alpha=0, shines=60)
        self.beams = [Actor("theater_beam", 640, 1.1 + n * 0.1, joint="left", layer="floor", shadow=False, alpha=0, angle=a) for n, a in enumerate((-64, -112))]

    beams = ()

    def step8(self, dt):
        self.sink += (150 - self.sink) * min(1, dt * 0.55)
        t = self.t
        # the one warm light is the theater on the night before its play opens: two lamps point up into the clouds
        x, y, bright = 590 - 17 * t, 232 + 14 * math.sin(t * 0.3), min(1, t / 3)
        self.beacon.x, self.beacon.z, self.beacon.alpha = x, 1 - y - 130, bright * (0.9 + 0.1 * math.sin(t * 9))
        for n, beam in enumerate(self.beams):
            beam.x, beam.z, beam.alpha = x + 14 * n - 7, 1 - y, bright
            beam.angle = (-66, -114)[n] + 13 * math.sin(t * 0.9 + n * 1.7)
        for one in self.lights:
            one.alpha = 0

    # ---- from one story to the next

    def ride(self, k):
        """the van drives off, he hangs far behind like a flag, and then it brakes and he swings forward over its roof"""
        self.text = ""
        self.hides()
        self.lost()
        if k == 5:
            self.home()
        self.goose = self.away(self.goose)
        self.wants_ = 340
        self.sound("motor")
        what, half = random.choice((("fly_umbrella", (26, 32)), ("fly_chair", (22, 34)), ("fly_news", (22, 28)), ("fly_hat", (20, 26))))
        self.throw(what, clamp(self.py + random.randint(-14, 14), 66, 210), 270 - 20 * self.help_, half=half)
        yield 1.5
        self.wants_ = 12
        self.sound("hull")
        yield 0.25

    def hides(self):
        self.corners.alpha = self.back.alpha = self.bar.alpha = self.empty.alpha = 0
        self.whole_.text = ""

    def lost(self):
        """a story he didn't get to tell: people at home see what TV shows when nothing comes in, and its bulb stays dark"""
        if not self.done:
            self.news.text, self.news.color = "PLEASE STAND BY.", "#b79a92"
            self.bulbs[min(9, max(0, self.k))].tint = "#c0563f"
            self.sound("switch")
            self.line("That story got cut off", "You were outside the corners too long.")

    def away(self, one):
        if one and not one.gone:
            one.own = 260
            self.toys.append(one)
        return None

    def lift_off(self):
        """three, two, one, and a gust takes him along"""
        thor = self.thor
        self.line("Hold on, the wind takes you up", "You steer when you're in the air.")
        thor.hop(6)
        for n in ("3", "2", "1"):
            word = Words("You're live in " + n, 261, 142, 2, plate=True, layer="air")
            self.sound("mark")
            yield 0.55
            word.remove()
        self.sound("leaves")
        self.sound("whoosh")
        self.gust = 1
        thor.joint = "middle"
        thor.picture = "fly0"
        thor.y = 228
        t = 0
        x0, y0 = thor.x, 228
        while t < 0.75:
            t += 1 / 60
            k = t / 0.75
            thor.x, thor.y = x0 + 8 * math.sin(k * 9), y0 - (y0 - 112) * k * k * (3 - 2 * k)
            thor.angle = -70 * math.sin(k * math.pi) + 360 * k
            thor.picture = "fly%d" % (int(t * 16) % 8)
            self.px, self.py = thor.x, thor.y
            self.cable_()
            yield
        thor.angle = 0
        self.gust = 0
        self.vx = self.vy = 0
        self.up = True

    def tell(self, k):
        text, secs, share, wide, tall = STORIES[k]
        self.k, self.t, self.said, self.done = k, 0, 0, False
        self.need = secs * share * (1 - 0.13 * min(2, self.behind))      # whoever chases the picture and still loses it has it a little easier next time
        self.inside = self.tried = self.outside = 0
        self.wants_ = 60 if k == 0 else 190 if k == 6 else 150 if k == 8 else 12
        begin = getattr(self, "begin%d" % k, None)
        if begin:
            begin()
        self.wide_, self.tall = wide, tall = int(wide * (1 + 0.1 * self.help_)), int(tall * (1 + 0.06 * self.help_))
        self.frame_it(wide, tall)
        x, y = getattr(self, "path%d" % k)(0)
        self.fx, self.fy = x, clamp(y, 42 + tall / 2, 272 - tall / 2)
        self.whole_.text, self.full_ = text, 0
        self.bar.points = []
        self.line_, self.line_at, self.out_ = None, 0, 1
        self.news.text, self.news.color = "", "#ffffff"
        self.corners.alpha = self.bar.alpha = self.empty.alpha = 1
        self.back.alpha = 0.75
        self.corners.pop(1.15)
        self.text = text
        yield self.until(lambda: self.t >= self.ends() or (self.done and (k == 0 or self.t > secs * 0.72 and k not in (5, 7, 8))))
        self.shares.append(round(self.inside / self.t, 2))
        self.outs.append(round(self.outside, 1))
        if self.done:
            self.behind = max(0, self.behind - 1)
        elif self.tried > self.t / 8:
            self.behind += 1

    def ends(self):
        """when the picture moves on. a story that's half told already gets a little more time"""
        return STORIES[self.k][1] + (MORE if self.k and not self.done and self.said > self.need / 2 else 0)

    def frame_it(self, wide, tall):
        w, h, c = wide / 2, tall / 2, 20
        self.corners.points = [p for sx in (-1, 1) for sy in (-1, 1) for p in ((sx * w, sy * (h - c)), (sx * w, sy * h), (sx * (w - c), sy * h), None)]
        self.back.points = self.corners.points + [(-w + 29, h), (w - 29, h)]
        self.empty.points = [(-w + 30, h), (w - 30, h)]

    def theater(self):
        """the one light is the theater, and in he goes, right into the middle of the school play"""
        thor = self.thor
        self.text = ""
        self.lost()
        self.hides()
        self.up = False
        self.k = 9
        self.sound("door_open")
        self.sound("whoosh")
        warm = Actor("theater_glow", 420, 330, layer="air", shadow=False, alpha=0)
        for n in range(24):                                                  # right into the light
            warm.alpha, warm.scale = min(1, n / 10), 1 + n * n / 60
            warm.y = 330 + n * n * 1.3
            thor.x, thor.y = thor.x + (430 - thor.x) * 0.1, thor.y + (200 - thor.y) * 0.1
            yield
        self.run(self.fades(warm))
        for one in self.skies + self.street + self.lights + self.firs + self.toys + self.fly + self.rain + self.leaves + [self.van, self.headlight, self.spot, self.bolt, self.cable, self.tip, self.back, self.bar, self.empty, self.beacon] + list(self.beams):
            if not one.gone:
                one.remove()
        self.skies, self.street, self.firs, self.toys, self.fly, self.rain, self.leaves = [], [], [], [], [], [], []
        self.news.text, self.news.color = "", "#ffffff"
        self.lamp.picture = "off_air"
        self.darkness = 0.0
        Actor("theater", 320, 1, z=-341, layer="floor", shadow=False)
        self.line("You're in the school play!", "You can let go now. Just watch.")
        cast = [Actor("girl-red-braids", 196, 142, face="east")]
        self.dragon = self.on_stage(504, 140)
        cast.append(self.dragon[0])
        crowd = []
        for row, (y, many, shift) in enumerate(((236, 11, 24), (270, 12, 0))):
            for n in range(many):
                crowd.append(Actor("seat%d_0" % ((n * 7 + row * 5) % 29), shift + n * 56, y + 36, z=20, shadow=False, who=(n * 7 + row * 5) % 29))
        thor.layer = None
        thor.x, thor.y, thor.z, thor.angle = -60, 146, 90, 10
        t = 0
        while t < 0.8:
            t += 1 / 60
            thor.picture = "fly%d" % (int(t * 16) % 8)
            thor.x = -60 + 390 * t / 0.8
            thor.z = 36 + 100 * (1 - t / 0.8) + 30 * math.sin(t * 5)
            thor.angle = 14 * math.sin(t * 6)
            for one in crowd:
                one.picture = "seat%d_%d" % (one.who, 0 if thor.x < one.x - 40 else 2)
            yield
        thor.joint, thor.picture, thor.angle, thor.z, thor.y = "bottom", "coat", 0, 0, 148
        thor.thump(5)
        self.sound("gasp")
        self.dragon[0].pop(1.05)
        self.jaw.turn(-4, 0.9)                                               # the dragon forgets the rest of his roar
        cast[0].hop(12)
        for one in crowd:
            one.picture = "seat%d_0" % one.who
        yield 1.3
        if self.sock:                                                       # nobody says a word, and he takes the sock off his ear
            thor.drop(self.sock)
            self.sock.glide(self.sock.x + 14, 150, 0.4)
            self.sound("pop")
            yield 0.7
        thor.picture = "coat_talks"
        self.wide_, self.tall = 170, 118
        self.frame_it(170, 118)
        self.fx, self.fy = 330, 104
        self.lies_at(330, 104)
        self.corners.color, self.corners.alpha = GOOD, 1
        self.lamp.picture = "on_air"
        for n in range(1, len(LAST) + 1):
            self.news.text = LAST[:n]
            if n % 3 == 0:
                self.sound("key")
            yield 0.055
        self.tells()
        self.sound("crowd")
        for n, one in enumerate(crowd):
            one.hop(6 + n % 5 * 3)
            self.after(0.3 + n % 7 * 0.07, one.hop, 12)
            self.after(0.8 + n % 5 * 0.09, one.hop, 14)
            self.after(1.3 + n % 6 * 0.08, one.hop, 12)
        thor.picture = "coat"
        self.burst("confetti", (320, 60), 30)
        for k in range(3):                                                   # now the dragon gets his roar after all
            self.jaw.turn(20, 0.12)
            self.dragon[0].hop(7)
            yield 0.3
            self.jaw.turn(-2, 0.12)
            yield 0.2
        yield from self.last_one(crowd)

    def last_one(self, crowd):
        """the goose flew backwards all night, and that's how she comes in too, right onto the dragon's nose"""
        head = self.dragon[0]
        self.jaw.turn(20, 0.3)                                               # he wanted to roar once more
        goose = Actor("goose_small", -50, 141, z=58, flip=True, shadow=False)
        self.sound("leaves")
        t = 0
        while t < 1.25:
            t += 1 / 60
            k = min(1, t / 1.25)
            goose.x = -50 + 503 * k
            goose.z = 58 + 22 * k * k * k + 9 * math.sin(k * 11) * (1 - k)      # right over his head
            goose.angle = 9 * math.sin(t * 24) * (1 - k * k)
            for one in crowd:
                one.picture = "seat%d_%d" % (one.who, 0 if goose.x < one.x - 40 else 2)
            yield
        goose.picture, goose.angle, goose.flip = "goose", 0, False
        head.attach(goose, 51, -77)
        head.pop(1.04)
        self.lid.alpha = 1                                                   # he looks at her, and she looks at him
        self.jaw.turn(-4, 0.15)
        self.sound("drop")
        yield 0.7
        goose.hop(5)
        honk = Words("HONK", 388, 52, 2, "#ffb347", plate=True, layer="air")
        honk.pop(1.5)
        self.sound("gull")
        yield 0.35
        self.sound("laugh")
        self.lid.alpha = 0
        for n, one in enumerate(crowd):
            one.picture = "seat%d_0" % one.who
            one.hop(8 + n % 4 * 3)
            self.after(0.4 + n % 6 * 0.08, one.hop, 13)
        self.burst("confetti", (320, 60), 30)
        yield 1
        honk.remove()

    def fades(self, one):
        while one.alpha > 0.04:
            one.alpha -= 0.04
            yield
        one.remove()

    def on_stage(self, x, y):
        """our dragon from the first year is in the school play, and he comes out of the wings"""
        parts = []
        for name, back in (("dragon_hump", 104), ("dragon_head", 0)):
            one = Actor(name, x + back, y + (0 if back else 1), z=2, flip=True, shadow=False)
            parts.append(one)
        head = parts[-1]
        self.jaw = Actor("dragon_jaw", 0, 0, joint=(10, 3), shadow=False, angle=18)
        head.attach(self.jaw, -18, -44)
        head.attach(Actor("dragon_snout", 0, 0, shadow=False), 11, -33)
        self.lid = Actor("dragon_lid", 0, 0, shadow=False, alpha=0)
        head.attach(self.lid, 1, -76)
        return [head] + parts[:1]

    def demo(self):
        """he flies after the picture"""
        while True:
            x, y = self.fx - self.px - self.vx * 0.25, self.fy - self.py - self.vy * 0.25
            if self.up and self.text and abs(x) > 14:
                yield self.hold("right" if x > 0 else "left", 0.12)
            if self.up and self.text and abs(y) > 10:
                yield self.hold("down" if y > 0 else "up", 0.12)
            yield 0.03

    def play(self):
        self.run(self.storms())
        yield from self.lift_off()
        for k in range(len(STORIES)):
            if k:
                yield from self.ride(k)
            yield from self.tell(k)
        yield from self.theater()
        yield 1.1
        self.finish("And back to the studio!", "%d of 10 stories %s on the air." % (self.told, "is" if self.told == 1 else "are"))
