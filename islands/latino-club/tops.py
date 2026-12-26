"""The second year. A ring on the plaza, a snowy night and wooden tops. He jumps up with his and slams it down, and the kids throw theirs right back."""
import math
import random

from minigame import Actor, Game, Key, Line, clamp, people, pictures, shuffled

TURNS, WAYS = 6, "ewsn"
TOPS = "mine blue wine pink green violet white".split()
pictures("tops.png", 64, 84, " ".join("%s%d" % (t, n) for t in TOPS for n in range(TURNS)), whole=True)
pictures("fat_top.png", 104, 104, " ".join("fat%d" % n for n in range(TURNS)), whole=True)
pictures("big_top.png", 140, 160, " ".join("giant%d" % n for n in range(TURNS)), whole=True)
pictures("ring_kids.png", 28, 42, " ".join("kid%d%s%d" % (i, w, n) for i in range(9) for w in WAYS for n in range(4)), whole=True)
pictures("ring_robot.png", 52, 52, "robot", turns=True)
pictures("hostess.png", 48, 66, "hostess", turns=True)
pictures("winter_girl.png", 40, 66, " ".join("winter%d" % n for n in range(10)), whole=True)      # she walks to the left, 8 and 9 are how she stands
people("girl-goggles")

CX, CY, R, FLAT = 320, 196, 232, 0.4            # the ring is a circle of 232, and we look at it from the side
NIGHT = "#cdd0f2"
NAMES = ["Potato", "Spaghetti", "Turbo", "Meatball", "Cupcake", "Waffle"]
GLOW = {"mine": "#5fe3d2", "blue": "#6fa8ff", "wine": "#ff7a8c", "pink": "#ffb0dc", "fat": "#a5e86a", "green": "#8ff0a0", "violet": "#c79bff", "white": "#fff3cf", "robot": "#ffd27a"}
MANY = ((8, 2), (24, 3), (42, 4))               # how many of the kids' tops are in the ring from when on
FAT, ROBOT, DARK, LAST = 38, 54, 62, 78
WIDE, CHARGE, BASE, MORE, CHASE, BOWL, RIM, SCARED = 88, 0.55, 100, 430, 260, 2.4, 60, 400


class Top:
    """One top. u and v are where it is on the flat floor, a and b how fast it goes, and z how high up it is."""

    def __init__(self, look, u, v, r=22, m=0.65, bowl=None, slow=0.55, rim=None):
        self.look, self.u, self.v, self.r, self.m, self.slow = look, u, v, r, m, slow
        self.bowl, self.rim = BOWL if bowl is None else bowl, RIM if rim is None else rim
        self.a, self.b, self.z, self.spin, self.turn, self.gone, self.air = 0., 0., 0., 1., random.random() * TURNS, False, False
        self.pic = Actor(look if look == "robot" else look + "0", CX + u, CY + v * FLAT)
        self.way, self.path, self.name, self.shy, self.turn_ = 0., [], "", 0, random.uniform(0, 6)

    def show(self, dt, now):
        p = self.pic
        p.x, p.y, p.z = CX + self.u, CY + self.v * FLAT, self.z
        if self.look == "robot":
            if abs(self.a) + abs(self.b) > 14:
                p.face = ("east", "south-east", "south", "south-west", "west", "north-west", "north", "north-east")[int(math.atan2(self.b * 0.6, self.a) / (math.pi / 4) + 8.5) % 8]
            return
        self.turn = (self.turn + (4 + 13 * self.spin) * dt) % TURNS
        p.picture = self.look + str(int(self.turn))
        tired = max(0, 0.5 - self.spin) * 26                          # a tired one starts to lean and goes round on its tip
        self.way += (3 + 6 * self.spin) * dt
        p.angle = clamp(self.a * 0.06, -15, 15) + math.sin(self.way) * tired


def ellipse(u, v, r, n=20):
    out = []
    for i in range(n + 1):
        w = i * 2 * math.pi / n
        out.append((CX + u + math.cos(w) * r, CY + (v + math.sin(w) * r) * FLAT))
    return out


class Tops(Game):
    title = "Winter Night"
    how = "Hold Space and your top jumps up, let go and it slams down. Push the others out of the ring before they push you out."
    controls = [("arrows", "move"), ("space", "hold, then let go"), ("mouse", "does both")]
    scene = "ring"
    goals = (11, 17, 24)
    sounds_like = "kids"
    moves = []

    def start(self):
        self.mode, self.chases, self.outs, self.news, self.shocks, self.warn = "first", False, 0, 0, [], []
        self.up, self.power_, self.wait, self.hits, self.guest, self.lost = None, 0., 0., 0, None, 0
        self.tired = 0
        self.snow = [Actor(n, 320, 342 - 384 * i, layer="screen", shadow=False, alpha=0.9) for n in ("snow_far", "snow_near") for i in (0, 1)]
        self.thor = Actor("thor", 74, 306, face="north-east", tint=NIGHT)
        self.host = Actor("hostess", 590, 306, face="north-west", tint=NIGHT)
        self.kids = []
        for i in range(9):
            w = math.pi * (1.09 + 0.82 * i / 8)
            k = Actor("kid%ds0" % i, CX + math.cos(w) * 274, CY + math.sin(w) * 112 + 6, i=i, shown="s", shadow=True, tint=NIGHT)
            k.home = k.x, k.y
            self.kids.append(k)
        self.string = Line([], "#f3dcb0", 1, layer="floor")
        self.mark = Line([], "#fff0c0", 2, layer="floor")
        self.dark, self.rings = Line([], "#ff9a6b", 2, layer="floor"), Line([], "#fff3d8", 2, layer="floor")
        self.trails = {look: Line([], c, 2, layer="floor", alpha=0.3) for look, c in GLOW.items()}
        self.me_ = Top("mine", 66, 26, 26, 1)
        self.easy = Top("violet", 142, 44, 22, 0.3, bowl=0.5, rim=20)       # the first one stands right next to him and can't be missed
        self.tops = [self.me_, self.easy]
        self.lights = []

    # ---- his top

    def hands(self, dt):
        """The arrows or the mouse move it. While Space is down it's up in the air, and when he lets go it comes down hard."""
        me = self.me_
        across, down = self.arrows
        kx = ky = 0.
        if across or down:
            self.chases = False
            n = math.sqrt(across * across + down * down)
            kx, ky = across / n, down / n
        elif self.mouse_moved:
            self.chases = True
        if self.chases and self.mouse and not (across or down):
            dx, dy = self.mouse[0] - CX - me.u, (self.mouse[1] - CY) / FLAT - me.v
            d = math.sqrt(dx * dx + dy * dy)
            if d > 5:
                k = min(1, d / 50)
                kx, ky = dx / d * k, dy / d * k
        self.wait -= dt
        press = self.held("space") or self.mouse_down
        if not press:
            self.tired = 0
        elif self.tired:                                            # he held it too long, so first he has to let go
            press = False
            self.tired += dt
            if self.tired > 1.6:
                self.tired = 0.01
                self.float("Let go first", (CX + me.u, CY + me.v * FLAT - 46), "bad")
        if me.gone:
            return
        if self.up is None:
            me.a += kx * 460 * dt
            me.b += ky * 460 * dt
            if press and self.wait <= 0:
                self.up, self.power_ = 0., 0.
                me.air = True
                self.sound("whoosh")
        else:
            self.up += dt
            self.power_ = min(1, self.up / CHARGE)
            me.z += (74 - me.z) * min(1, 14 * dt)
            me.a = me.b = 0
            self.quick = min(1, self.quick + 3.2 * dt) if kx or ky else 0.3
            me.u += kx * 380 * self.quick * dt
            me.v += ky * 500 * self.quick * dt
            d = math.sqrt(me.u * me.u + me.v * me.v)
            if d > R - 16:
                me.u, me.v = me.u / d * (R - 16), me.v / d * (R - 16)
            if not press and self.up > 0.1 or self.up > 2.4:
                if press:                                           # nobody stays up there forever, and this way down is only a small one
                    self.power_, self.tired = 0.25, 0.01
                self.slam()

    def slam(self):
        me, c = self.me_, self.power_
        self.up, self.wait, me.air, me.z, me.spin = None, 0.22 if c > 0.4 else 0.7, False, 0, 1.      # whoever only taps the key wobbles
        self.hits += 1
        n, go = 0, max(0, c - 0.25) / 0.75                          # a short hop hardly pushes anybody
        for t in self.tops:
            if t is me or t.gone or t.air:
                continue
            dx, dy = t.u - me.u, t.v - me.v
            d = math.sqrt(dx * dx + dy * dy) or 1
            near = d - max(0, t.r - 22) * 0.8
            if near < WIDE:
                f = (20 + BASE * go + MORE * go * (1 - max(near, 0) / WIDE)) / t.m ** 0.55
                t.a += dx / d * f
                t.b += dy / d * f
                n += 1
        self.sound("slam" if c > 0.5 else "tock")
        self.shocks.append([me.u, me.v, 14, WIDE * (0.5 + 0.6 * c)])
        self.shake(2 + 3 * c, 0.15)
        if n:
            self.freeze(0.06)
        else:
            self.wait = 0.8                                         # nobody there, so it wobbles before it can jump again
        me.pic.pop(1.15)
        self.burst("dust", (CX + me.u, CY + me.v * FLAT), 4)

    # ---- the ring

    def step(self, dt):
        """Everything slides back to the middle, bends with its spin and bumps into the others."""
        tops, me = self.tops, self.me_
        for t in tops:
            if t.air or t.gone or self.mode == "first" and t.pic.x and not self.hits:
                continue
            t.spin = max(0, t.spin - dt / 20)
            bend = 0 if t.look == "robot" else 1.1 * t.spin
            if t is not me and not me.gone and t.look != "robot":
                dx, dy = me.u - t.u, me.v - t.v
                d = math.sqrt(dx * dx + dy * dy) or 1
                if me.air and d < 130 and t.look != "fat":            # they see his circle coming and run away from it
                    ax, ay, r = -dx / d, -dy / d, math.sqrt(t.u * t.u + t.v * t.v)
                    far = (ax * t.u + ay * t.v) / r if r > R * 0.55 else 0
                    if far > 0:                                         # but never over the edge by themselves, they slip away along it
                        ax, ay = ax - far * t.u / r, ay - far * t.v / r
                    t.a += ax * SCARED * dt
                    t.b += ay * SCARED * dt
                elif t.shy:                                             # this one keeps away from him and goes round near the edge
                    w = self.time * t.shy + t.turn_
                    dx, dy = math.cos(w) * 158 - t.u, math.sin(w) * 158 - t.v
                    t.a += dx * 5 * dt
                    t.b += dy * 5 * dt
                elif not me.air:
                    t.a += dx / d * CHASE * dt
                    t.b += dy / d * CHASE * dt
            t.a, t.b = t.a + (-t.bowl * t.u - t.slow * t.a - bend * t.b) * dt, t.b + (-t.bowl * t.v - t.slow * t.b + bend * t.a) * dt
            t.u += t.a * dt
            t.v += t.b * dt
            d = math.sqrt(t.u * t.u + t.v * t.v)
            if d > R - t.r * 0.5:
                nx, ny = t.u / d, t.v / d
                go = t.a * nx + t.b * ny
                if go > t.rim:
                    self.out(t, nx, ny, go)
                elif go > 0:
                    t.a -= 1.6 * go * nx
                    t.b -= 1.6 * go * ny
        if self.big and not me.air and self.lean < 26:                 # nobody gets past the big one
            du, dv = me.u - (self.big.x - CX), me.v - (self.big.y - CY) / FLAT
            d = math.sqrt(du * du + dv * dv) or 1
            if d < 74:
                me.u, me.v = me.u + du / d * (74 - d), me.v + dv / d * (74 - d)
                me.a, me.b = du / d * 260, dv / d * 260
                self.sound("tock")
        for i, p in enumerate(tops):
            if p.air or p.gone:
                continue
            for q in tops[i + 1:]:
                if q.air or q.gone:
                    continue
                dx, dy, far = q.u - p.u, q.v - p.v, p.r + q.r
                if abs(dx) < far and abs(dy) < far:
                    d = math.sqrt(dx * dx + dy * dy) or 0.01
                    if d < far:
                        self.bump(p, q, dx / d, dy / d, far - d)

    def bump(self, p, q, nx, ny, over):
        rel, m = (p.a - q.a) * nx + (p.b - q.b) * ny, p.m + q.m
        p.u -= nx * over * q.m / m
        p.v -= ny * over * q.m / m
        q.u += nx * over * p.m / m
        q.v += ny * over * p.m / m
        w = 1 / p.m + 1 / q.m
        j = max(0, rel) * 1.9 / w + 95 * (p.spin + q.spin) / 2 / w * (1 if rel > 0 else 0.3)
        p.a -= j * nx / p.m
        p.b -= j * ny / p.m
        q.a += j * nx / q.m
        q.b += j * ny / q.m
        p.spin -= 0.03
        q.spin -= 0.03
        if rel > 60:
            self.sound("tock")
            at = CX + (p.u + q.u) / 2, CY + (p.v + q.v) / 2 * FLAT - 14
            self.burst("sparks", at, 5)
            if rel > 260:
                self.freeze(0.04)
                self.shake(2, 0.1)

    def out(self, t, nx, ny, go):
        """Over the edge it goes and sticks in the snow, upside down."""
        t.gone = True
        self.run(self.flies_out(t, nx, ny, go))
        if t is self.me_:
            self.lost += 1
            self.cheer(self.kids, 1.4)
            random.choice(self.kids).say("We got the panther!", 1.6)
            self.sound("aww")
            return
        self.outs += 1
        self.score = self.outs
        self.sound("right")
        self.float("Out!", (CX + t.u * 0.94, CY + t.v * FLAT - 40), "good")
        self.thor.hop(10)
        self.tell()

    def flies_out(self, t, nx, ny, go):
        p = t.pic
        x, y = CX + nx * (R + 34 + go * 0.05), CY + ny * (R + 40) * FLAT + (10 if ny < 0 else 4)
        p.joint = "middle"
        p.y -= 34
        p.turn(p.angle + (560 if nx > 0 else -560), 0.55)
        self.sound("whoosh")
        yield p.toss(x, y - 24, 0.55, 46)
        p.angle = 172
        p.y += 10
        p.pop(1.2)
        self.sound("plop")
        self.burst("smoke", (x, y - 6), 6)
        yield 0.9
        if t is self.me_:
            yield 0.2
            p.joint, p.angle = None, 0
            t.u, t.v, t.a, t.b, t.gone, t.air, t.z = 0., 120., 0., 0., False, True, 74.
            self.up, self.power_ = 0.12, 1.
            return
        who = min(self.kids, key=lambda k: abs(k.x - x) + abs(k.y - y))
        who.hop(14)
        yield p.fly_into(who, 0.3)
        p.remove()
        if t in self.tops:
            self.tops.remove(t)

    # ---- the kids

    def comes(self, look, r=22, m=0.65, name="", at=None, **more):
        """A kid throws one at him. First there's a circle on the floor, and then it comes down in it."""
        who = random.choice(self.kids)
        me = self.me_
        u, v = at or ((me.u + random.uniform(-50, 50), me.v + random.uniform(-50, 50)) if self.time_() > 20 and not me.gone else (random.uniform(-120, 120), random.uniform(-90, 40)))
        d = math.sqrt(u * u + v * v)
        if d > 185:
            u, v = u / d * 185, v / d * 185
        t = Top(look, u, v, r, m, **more)
        t.air, t.name = True, name
        if look != "fat" and random.random() < 0.55:
            t.shy = random.choice((-0.7, 0.7))
        t.pic.shines = r + 26 if self.darkness > 0.6 else 0
        self.tops.append(t)
        if name:
            who.say("Go, %s!" % name, 1.4)
        who.hop(14)
        self.sound("whoosh")
        spot = [u, v, 74, 0.]
        self.warn.append(spot)
        x0, y0, s = who.x, who.y - 30, 0.
        while s < 0.78:
            s += self.dt
            f = min(1, s / 0.78)
            t.u, t.v = (x0 - CX) * (1 - f) + u * f, (y0 + 30 - CY) / FLAT * (1 - f) + v * f
            t.z = 30 * (1 - f) + math.sin(f * math.pi) * 96
            spot[3] = f
            yield
        self.warn.remove(spot)
        t.u, t.v, t.z, t.air = u, v, 0., False
        self.sound("tock")
        self.shocks.append([u, v, 10, 74])
        for o in self.tops:
            if o is t or o.gone or o.air:
                continue
            dx, dy = o.u - u, o.v - v
            d = math.sqrt(dx * dx + dy * dy) or 1
            if d < 74 and o is me:
                f = 260 + 560 * (1 - d / 74)
                o.a += dx / d * f
                o.b += dy / d * f
                self.shake(3, 0.15)

    def time_(self):
        return self.time - self.since if self.since is not None else 0

    since, quick, big = None, 0.3, None

    def tell(self, text=None, seconds=0):
        """What to do, and how many are out."""
        if text:
            self.news = self.time + seconds
            self.call(text)
        elif self.time >= self.news and self.mode == "ring":
            self.call("Push the others out of the ring!", "%d %s out" % (self.outs, "is" if self.outs == 1 else "are"))

    def play(self):
        self.call("Hold Space, then let go!")
        self.point(self.easy.pic)
        key = Key("space", 128, 268)
        yield self.until(lambda: self.hits > 0, 15)
        key.remove()
        self.point()
        yield 0.7
        self.mode, self.since = "ring", self.time
        self.tell()
        yield 1.5
        looks, names, n = shuffled(["blue", "wine", "pink", "violet", "white"]), shuffled(NAMES), 0
        back, fat, robot = [], False, False
        while self.time_() < LAST:
            t = self.time_()
            here = sum(1 for o in self.tops if o is not self.me_ and not o.gone and o.look not in ("robot", "fat"))
            owed = [k for s, k in MANY if t >= s - 6][-1:] or [0]
            if here + len(back) < owed[0]:
                back.append(t + (0.2 if n < 2 else random.uniform(1.4, 2.4)))
            for b in back[:]:
                if t >= b:
                    back.remove(b)
                    self.run(self.comes(looks[n % 5], name=names[n % 6] if n < 6 or random.random() < 0.4 else ""))
                    n += 1
            if t > FAT and not fat and not any(o.look == "fat" for o in self.tops):
                fat = True
                self.run(self.comes("fat", 42, 1.8, "Dentist", bowl=0.3, slow=0.9, rim=90))
                self.after(1, self.cheer, self.kids)
            if fat and t > DARK + 4 and fat != 2 and not any(o.look == "fat" for o in self.tops):
                fat = 2
                self.run(self.comes("fat", 42, 1.8, "Dentist", bowl=0.3, slow=0.9, rim=90))
            if t > ROBOT and not robot:
                robot = True
                self.run(self.falls_in())
            if t > DARK and self.darkness == 0:
                self.lights_out()
            yield 0.1
        yield from self.wakes()

    def falls_in(self):
        """Robotics has the table next to this one."""
        t = self.guest = Top("robot", 20, -10, 30, 4, bowl=0., slow=1.7, rim=20)
        t.air, t.z = True, 230.
        self.tops.append(t)
        spot = [t.u, t.v, 60, 0.]
        self.warn.append(spot)
        while t.z > 0:
            t.z -= 330 * self.dt
            spot[3] = min(1, 1 - t.z / 230)
            yield
        self.warn.remove(spot)
        t.z, t.air = 0., False
        self.sound("metal")
        self.shake(5, 0.3)
        self.shocks.append([t.u, t.v, 10, 90])
        self.run(self.robotics(t))
        way = random.uniform(0, 6.3)
        while not t.gone and self.mode == "ring":                    # its wheels are still going
            way += random.uniform(-1.4, 1.4)
            for _ in range(20):
                t.a += math.cos(way) * 150 * self.dt
                t.b += math.sin(way) * 150 * self.dt
                yield

    def robotics(self, t):
        """Somebody from Robotics comes running after it."""
        one = Actor("girl-goggles", 668, 226, face="west", tint=NIGHT)
        one.speed = 210
        yield one.glide(604, 226, 0.6)
        one.say("Sorry! That's ours.", 2.2)
        yield self.until(lambda: t.gone or self.mode != "ring")
        yield 0.9
        one.hop(18)
        one.say("Thanks!", 1.2)
        yield 1.4
        yield one.glide(680, 226, 0.8)
        one.remove()

    def lights_out(self):
        self.darkness = 0.8
        self.sound("lamps")
        for k in self.kids:
            k.hop(8)
        self.kids[2].say("Ooooh!", 1.4)
        for line in self.trails.values():
            line.alpha, line.wide, line.layer = 0.8, 3, "screen"
        for t in self.tops:
            t.pic.shines = t.r + 26
        for i, (x, y) in enumerate(self.LANTERNS):
            self.lights.append(Actor("glow", x, y + 6, layer="floor", scale=1.3, alpha=0, shadow=False))
            self.lights.append(Actor("hand-lantern", x, y, alpha=0, shines=1))
            self.run(self.lit(*self.lights[-2:], 0.25 * i))

    LANTERNS = ((34, 180), (606, 180), (116, 294), (546, 294))       # four people brought one, and it stands in the snow next to them

    def lit(self, glow, lantern, late):
        yield late
        t = 0.
        while t < 1:
            t = min(1, t + self.dt * 2.5)
            lantern.alpha, lantern.shines, glow.alpha = t, 1 + 47 * t, t
            yield

    # ---- the last one

    def wakes(self):
        self.mode = "last"
        self.call()
        self.darkness = 0.42
        for t in self.tops[:]:
            if t is not self.me_:
                self.run(self.home(t))
        self.tops = [self.me_]
        yield 0.9
        girl = Actor("winter2", 660, 262, shines=30)
        big = self.big = Actor("giant0", 700, 236, shadow=True, shines=120)
        self.girl, self.shut = girl, 0
        girl.glide(548, 262, 2.2)
        self.run(self.walks(girl))
        self.sound("rumble")
        big.glide(CX, CY + 22, 2.4)
        self.run(self.turns())
        yield 2.4
        self.shake(4, 0.4)
        self.sound("slam")
        self.sound("top")
        girl.say("It's a trompo. My grandpa made it.", 2.4)
        yield 2.6
        girl.say("Shh. It's asleep.", 1.8)
        yield 1.6
        self.cheer(self.kids, 1.2)
        self.kids[4].say("WAKE UP!", 1.4, big=True)
        yield 0.7
        self.mode = "all"
        self.call("All together! Hold Space, then let go.")
        for n, lean in enumerate((4, 9, 16, 26)):
            was, since = self.hits, self.time
            yield self.until(lambda: self.hits > was, 4.5 if n == 0 else 3.5)
            yield from self.together(lean, n)
        yield from self.over_it_goes()

    lean = 0

    def walks(self, girl):
        while girl.x > 549:
            girl.picture = "winter%d" % (2, 5, 6, 7)[int(self.time * 7) % 4]
            yield
        girl.picture = "winter8"

    def home(self, t):
        t.gone = True
        k = random.choice(self.kids)
        t.pic.z = 0
        yield t.pic.fly_into(k, 0.45)
        t.pic.remove()

    def turns(self):
        """It's so fast that it looks like it's standing still, until it gets tired."""
        t = 0.
        while not self.over and self.lean < 80:
            t += self.dt
            self.big.picture = "giant%d" % (int(t * (5 + self.lean * 0.3)) % TURNS)
            self.big.angle = math.sin(t * (3 + self.lean * 0.05)) * self.lean
            yield

    def together(self, lean, n):
        """Nine little ones come down with his."""
        for i, k in enumerate(self.kids):
            k.hop(12)
            look = ("blue", "wine", "pink", "violet", "white")[i % 5]
            t = Top(look, 0, 0)
            t.pic.x, t.pic.y = k.x, k.y - 20
            w = math.pi * 2 * i / 9
            self.run(self.lands(t, CX + math.cos(w) * 104, CY + 22 + math.sin(w) * 42))
        yield 0.42
        self.lean = lean
        self.sound("slam")
        self.shake(5 + n * 2, 0.4)
        self.freeze(0.1)
        self.shocks.append([0, 50, 30, 210])
        yield 0.9

    def lands(self, t, x, y):
        t.air = True
        yield t.pic.toss(x, y, 0.4, 80)
        yield 0.35
        yield t.pic.toss(random.choice(self.kids).x, 110, 0.4, 60)
        t.pic.remove()

    def over_it_goes(self):
        """It runs in bigger and bigger circles, once around behind the kids, and then it lies down."""
        self.call()
        self.sound("rumble")
        big, s, x0, y0 = self.big, 0., self.big.x, self.big.y
        while s < 4.2:
            s += self.dt
            f = min(1, s / 3.4)
            w = 1.57 + s * 2.3 + s * s * 0.16
            big.x, big.y = CX + (x0 - CX) * (1 - f) + math.cos(w) * 262 * f, (y0 - 8 * f) + math.sin(w) * 98 * f * (0.86 if math.sin(w) > 0 else 1.06)
            self.lean = 14 + 12 * f
            for k in self.kids:
                if abs(k.x - big.x) < 46 and big.y < 170 and not k.z:
                    k.hop(24)
            if int(s * 2.2) != int((s - self.dt) * 2.2):
                self.shake(3, 0.2)
                self.sound("rumble")
            yield
        self.lean = 99
        yield big.glide(404, 236, 0.7)
        yield big.turn(88, 0.45)
        self.sound("slam")
        self.shake(8, 0.5)
        self.darkness = 0
        self.burst("smoke", (470, 240), 14)
        self.cheer(self.kids, 2)
        self.thor.hop(20)
        self.sound("win")
        yield 1
        self.girl.say("Again.", 2)
        yield 1.3
        self.done()

    def done(self):
        self.finish("Winter Night", "You pushed %d of them out of the ring." % self.outs if self.outs else "None of theirs went out this time.")

    # ---- everything you see

    def update(self, dt):
        self.hands(dt)
        if self.mode in ("ring", "first", "all", "last"):
            self.step(dt)
        now = self.time
        for t in self.tops:
            if not t.gone:
                t.show(dt, now)
                if not t.air:
                    t.path.append((CX + t.u, CY + t.v * FLAT - 1))
                elif t.path and t.path[-1]:                           # up in the air it doesn't draw a line
                    t.path.append(None)
            if len(t.path) > (60 if self.darkness > 0.6 else 16) or t.gone and t.path:
                t.path.pop(0)
        me = self.me_
        for look, line in self.trails.items():
            pts = []
            for t in self.tops:
                if t.look == look and len(t.path) > 2:
                    n = len(t.path)
                    pts += [p for i, p in enumerate(t.path) if not p or i % 3 == 0 or i == n - 1 or not t.path[i + 1]] + [None]
            line.points = pts
        self.mark.points = ellipse(me.u, me.v, 26 + 40 * self.power_) if self.up is not None and not me.gone else []
        pts = []
        for u, v, r, f in self.warn:
            pts += ellipse(u, v, r * (0.35 + 0.65 * f)) + [None]
        self.dark.points = pts
        pts = []
        for s in self.shocks[:]:
            s[2] += (s[3] - s[2]) * 9 * dt + 30 * dt
            if s[2] > s[3]:
                self.shocks.remove(s)
            else:
                pts += ellipse(s[0], s[1], s[2]) + [None]
        self.rings.points = pts
        if self.up is not None and not me.gone:
            x, y = CX + me.u, CY + me.v * FLAT - me.z - 30
            hx, hy = self.thor.x + 14, self.thor.y - 44
            self.string.points = [(hx + (x - hx) * i / 6, hy + (y - hy) * i / 6 + 60 * i / 6 * (1 - i / 6)) for i in range(7)]
        else:
            self.string.points = []
        for i, s in enumerate(self.snow):
            s.y += (18 if i < 2 else 46) * dt
            if s.y > 342 + 384:
                s.y -= 768
        self.blink = getattr(self, "blink", 0) + 1
        if self.blink % 8 == 0:
            self.look()

    def look(self):
        """Every kid watches the top that's closest to going out."""
        some = [t for t in self.tops if not t.gone]
        t = max(some, key=lambda t: t.u * t.u + t.v * t.v) if some else self.me_
        x = CX + t.u
        for k in self.kids:
            way = "e" if x - k.x > 90 else "w" if k.x - x > 90 else "s"
            if way != k.shown:
                k.shown, k.picture = way, "kid%d%s0" % (k.i, way)

    def demo(self):
        yield 0.6
        while True:
            yield self.hold("space", 0.7)
            yield 0.5
            yield self.hold(random.choice(("left", "right", "up", "down")), 0.5)
