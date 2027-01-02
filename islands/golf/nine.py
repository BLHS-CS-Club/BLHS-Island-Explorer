"""Year 1: nine little holes, from a bay up into the woods, and the last one goes down the tallest cedar."""
import math
import random

from cedar import EASIER, STARS, Cedar
from clubs import Golf
from flight import FALLS, GRASS, HARD, PUTT, Flight, mouth_open
from minigame import Actor, KeyPlate, Line, Words, clamp, people, pictures

people("boy-teal-hat boy-red-hair girl-red-braids boy-green-hoodie girl-headscarf boy-backpack")
pictures("n_host.png", 106, 70, " ".join("n_host%d" % i for i in range(13)))
pictures("n_thor.png", 128, 128, " ".join("n_swing%d" % i for i in range(9)), whole=True)
# soft light keeps its edges, or there's a hard square around every lamp
for one, wide, high in (("n_light", 128, 128), ("n_lamps0", 234, 60), ("n_lamps1", 234, 60), ("n_night", 688, 384)):
    pictures(one + ".png", wide, high, one, whole=True)

PULL, FULL = 110, 1.45                                   # pixels to pull back, or seconds to hold Space, for the hardest hit
SLOWER = 0.58                                            # once the ball comes down it takes its time, so he can press when it's over the hole
TURNS = 32                                               # so many degrees a second while up or down is held
REACH = 46                                               # this close to the hole a press still gets it in
NEXT = 760                                               # one place is a screen wide, and the next one begins this far to the right
LATE = 86                                                # so many seconds until it gets dark, and then the next hole is the last one
LEAST = 60                                               # but from hole 3 on he always has this long, no matter how slow the first two were
LONG = 40                                                # how far behind the ball he stands with the long club
REST = 22                                                # how the club hangs when nothing happens

PLACES = ["bay", "gorge", "temple", "cedars"]
# the grass he can stand on: from where to where, and how high it is
GROUND = {"bay": [(-60, 175, 214), (425, 700, 196)],
          "gorge": [(-60, 140, 236), (208, 318, 181), (450, 700, 160)],
          "temple": [(-60, 150, 236), (478, 700, 236)],
          "cedars": [(-60, 190, 222), (450, 700, 222)]}
# "good" is a hit that works from the start: how steep, and how hard
HOLES = {
    1: dict(place="bay", tee=120, cup=530, good=(45, 0.575), say="Pull back, or hold Space, and let go"),
    2: dict(place="bay", tee=470, cup=112, good=(45, 0.713), say="Hit it back"),
    3: dict(place="gorge", tee=120, cup=545, good=(45, 0.812), say="Wake up the sheep with the ball"),
    4: dict(place="gorge", tee=526, cup=262, good=(45, 0.775), falls=(346, 374), say="The hole is behind the waterfall"),
    5: dict(place="temple", tee=120, cup=548, good=(21, 0.637), quick=360, water=250, head=(320, 112, 84), say="Hit it low, under its chin"),
    6: dict(place="temple", tee=526, cup=320, good=(57, 0.55), water=250, mouth=(320, 122, 186, 25), say="Drop it in its mouth"),
    7: dict(place="cedars", tee=120, cup=548, good=(42, 0.838), trunk=(254, 386, 320, 128, 36), say="Hit it through the tree"),
    8: dict(place="cedars", tee=526, cup=92, good=(45, 0.688), trunk=(254, 386, 320, 128, 36), wind=90, say="The wind moves your ball"),
    9: dict(place="cedars", tee=150, cup=548, good=(40, 0.7), say="Get in the bucket"),
}
NAMES = {1: "Hole in one!", 2: "Birdie!", 3: "Par", 4: "Bogey", 5: "Double bogey"}


def slowly(t):
    return t * t * (3 - 2 * t)


class Nine(Cedar, Golf):
    title = "Nine Little Holes"
    how = "You play nine holes for the golf team before it gets dark. Get the ball into every hole with as few hits as you can."
    controls = [("mouse", "pull back and let go"), ("up down", "aim higher or lower"),
                ("space", "hold it to hit, press again to drop the ball")]
    scene = "n_bay"
    goals = None
    first_star = tuple(["%d hits or less" % (STARS[0] + EASIER * lost) for lost in (1, 2, 3)])
    sounds_like = "garden"
    bounds = (0, 0, NEXT * 4 + 640, 300)

    def start(self):
        self.card, self.count = [], 0            # card is what every finished hole took, and count is this one
        self.state, self.since, self.hand, self.much, self.turn = "wait", 0, None, 0, 45
        self.filled = self.idle = self.held_for = 0
        self.keys, self.early, self.paw = False, None, None
        self.pace, self.full = 1, FULL * (1 + 0.15 * self.lost_rounds)
        self.tip = KeyPlate()                                   # the one key he needs now, hanging where he looks
        self.here, self.moving, self.swing_u = [], [], None
        self.fall = self.goal = self.stays = self.posed = None
        self.build(0)
        self.hero()
        self.tee_up(1)
        self.update(0)              # everybody is in place before the 3, 2, 1

    # ---- the four places

    def put(self, picture, x, y, order=None, **more):
        """Something that belongs to this place. order is what it stands in front of, when that isn't its feet."""
        more.setdefault("shadow", False)
        if order is not None:
            more["z"] = order - y
            y = order
        one = Actor(picture, self.ox + x, y, **more)
        self.here.append(one)
        return one

    def build(self, n):
        """Puts up one of the places. The first painting is there already."""
        self.where, self.ox = PLACES[n], n * NEXT
        name, ground = self.where, GROUND[self.where]
        left, right = ground[0], ground[-1]
        if n:
            self.put("n_" + name, 320, 342, layer="floor")
        self.put("n_wipe", 700, 344, layer="air")
        self.put("n_%s_l" % name, left[1] - 146, left[2] + 222, layer="floor")
        self.put("n_%s_r" % name, right[0] + 146, right[2] + 222, layer="floor")
        for x, turn in ((4, 24), (640, -24)):
            self.put("n_branch", x, -44, layer="air", angle=turn, swings=1.6, joint="top")
        self.rope = Line([(self.ox + 312, -20), (self.ox + 312, 96)], "#a07a52", 2, layer=None, y=0)
        self.here.append(self.rope)
        getattr(self, "at_" + name)()
        self.watch = [self.put("n_host0", 628, right[2] + 1), self.put("boy-teal-hat", 18, left[2] + 1, face="east")]

    def at_bay(self):
        self.waves(300, "#ffffff")
        self.birds = [self.put("n_bird1", 120 + i * 90, 70 + i * 24, order=8 + i) for i in range(3)]

    def at_gorge(self):
        self.water = self.put("n_falls0", 358, 204, order=60)
        self.glow = self.put("n_light", 262, 289, scale=1.5, alpha=0.5)

    def at_temple(self):
        """The old stone panther. It looks after the ball, and on the way back it opens its mouth."""
        self.head = self.put("n_head_m", 320, 204, order=20)
        self.jaw = self.put("n_jaw", 320, 180, order=21)
        self.chews = 0
        self.waves(296, "#7fd0b4")

    def at_cedars(self):
        self.put("n_through", 320, 168, layer="floor", order=690)
        self.put("n_holed", 320, 342, layer="floor", order=700)

    def waves(self, y, color):
        for i in range(2):
            self.put("n_wave%d" % i, 320, y + 6 + i * 8, tint=color, layer="air" if i else None)

    def lamp(self, x, y, size):
        self.put("n_light", x, y + size * 0.8, scale=size / 64, alpha=0.7)

    # ---- one hole

    def tee_up(self, n):
        """The next ball lies there, the flag is up, and he knows where he has to go."""
        self.n, self.tries, self.count, self.since, self.finished = n, 0, 0, 0, False
        h = self.hole = dict(HOLES[n])
        h["ground"], h["reach"] = GROUND[h["place"]], REACH + 12 * self.lost_rounds
        self.bx, self.side = h["tee"], 1 if h["cup"] > h["tee"] else -1
        self.high = self.top(h["tee"])
        self.by = self.high
        self.turn = 45
        under = h["mouth"][2] - 6 if "mouth" in h else self.top(h["cup"])
        self.cup_y = under
        self.stuff = [self.put("n_light", h["cup"], under + 48, scale=0.55, alpha=0.7), self.put("n_hole", h["cup"], under + 5),
                      self.put("n_flag_red0", h["cup"] + 24, under + 2)]
        self.light, self.pit, self.flag = self.stuff
        self.shakes = self.idle = 0
        self.state, self.goal = "aim", None
        self.seat()
        getattr(self, "hole_%d" % n, lambda: None)()
        self.top_line()

    def top_line(self):
        """The line on top. In the first two holes it says what he has to do right now, with the key he plays with."""
        say = self.hole["say"]
        if self.n < 3 and self.state == "fly":
            say = ("Press Space" if self.by_keys() else "Click") + " when it's over the hole"
        elif self.n == 2:
            say += ": hold Space, then let go" if self.by_keys() else ": pull the mouse, then let go"
        elif "%s" in say:
            say = say % ("Press Space" if self.by_keys() else "Click")
        self.tell(say, self.counted())

    def by_keys(self):
        return self.keys or not self.count and not self.card

    def hits(self):
        """All of them so far. Water costs one more, and no hole costs more than five."""
        return sum(self.card) + min(5, self.count)

    def counted(self):
        n = self.hits()
        most = self.stars_cost()[0]
        return "Hole %d of 9, %d hit%s%s" % (self.n, n, "" if n == 1 else "s", ", %d or less gets a star" % most if n <= most else "")

    def top(self, x):
        for a, b, high in self.hole["ground"]:
            if a <= x <= b:
                return high
        return 240

    def hole_2(self):
        """Two boys carry the start back while he stands on it. That really happened to our hole 2."""
        self.mat = self.put("n_mat", 500, self.high + 5)
        self.stuff.append(self.mat)
        self.state = "wait"
        self.run(self.move_the_start())

    def move_the_start(self):
        boys = [self.put(name, 690 + i * 30, self.high + 3, face="west") for i, name in enumerate(("boy-red-hair", "boy-green-hoodie"))]
        self.stuff += boys
        for boy, x in zip(boys, (506, 434)):
            boy.speed = 300
            self.run(self.goes(boy, x, 0.55))
        self.goal = 486
        yield self.until(lambda: abs(self.tx - 486) < 3, 3)
        self.goal = None
        boys[1].face = "east"
        self.watch[0].say("They moved the start back.", 2.6)
        self.sound("rope")
        t = 0
        while t < 1:
            t = min(1, t + self.dt / 1.25)
            up, x = min(1, t * 6, (1 - t) * 6) * 15, 470 + 56 * slowly(t)
            self.mat.x, self.mat.z, self.carried = self.ox + x, up, up
            self.bx, self.tx = x, x + 16
            for boy, off in zip(boys, (40, -40)):
                boy.x = self.ox + x + off
            yield
        self.sound("drop")
        self.carried, self.hole["tee"] = 0, 526
        self.state = "aim"
        for boy in boys:
            self.run(self.goes(boy, 720, 0.9))

    def goes(self, who, x, seconds):
        who.face = None
        yield who.glide(self.ox + x, who.y, seconds)

    def hole_3(self):
        self.sheep = self.put("n_sheep_lies", self.hole["cup"], self.cup_y + 6)
        self.stuff.append(self.sheep)
        self.hole["sheep"] = self.hole["cup"]
        self.hole["bowl"] = 34

    def hole_6(self):
        """No hole in the grass this time. It holds the flag between its teeth."""
        self.pit.alpha = self.light.alpha = 0

    def hole_7(self):
        self.hole["gull"] = True
        self.gull = self.put("n_gull", 320, 164, flip=True)
        self.stuff.append(self.gull)

    def hole_8(self):
        self.leaves = [self.put(("maple-leaf", "red-leaf", "yellow-leaf")[i % 3], random.randint(0, 640), random.randint(20, 280), order=500) for i in range(9)]
        self.stuff += self.leaves

    # ---- aiming

    def hero(self):
        self.tx, self.legs, self.carried, self.after_hit = 0, "stand", 0, 0
        self.thor = Actor("thor", 0, 0)
        self.big = Actor("n_swing2", 0, 0, joint=(62, 119), shadow=False, alpha=0)          # him again, with the long club
        self.feet = Actor("n_under", 0, 0, shadow=False, alpha=0, scale=2.2)
        self.club = Actor("club", 0, 0, joint="top", shadow=False, angle=REST)
        self.ball = Actor("n_ball", 0, 0, shadow=False)
        self.dark = Actor("n_under", 0, 0, shadow=False, alpha=0.5)
        self.dots = Line([], "#fff2cf", 3)
        self.band = Line([], "#ffd65a", 2)
        self.tail = Line([], "#fff6dc", 2, alpha=0.55)
        self.way = []

    def seat(self):
        """At a new start he stands there right away, or he's carried along when the places change."""
        self.tx = self.stands_at()
        self.stand = self.ledge(self.bx)

    def stands_at(self):
        """The long club needs some room behind the ball. For a short roll or next to an edge he takes the small one."""
        a, b, high = self.ledge(self.bx)
        x = self.bx - self.side * LONG
        if self.putting() or not max(a + 14, 34) <= x <= min(b - 14, 606):
            return self.bx - self.side * 16
        return x

    def ledge(self, x):
        """The piece of grass under this spot, or the closest one."""
        return min(self.hole["ground"], key=lambda one: max(one[0] - x, x - one[1], 0))

    def putting(self):
        """On the green he only rolls it."""
        return abs(self.hole["cup"] - self.bx) < 170 and self.ledge(self.bx)[2] == self.cup_y

    def good_hit(self):
        """A hit from here that would work: how steep and how hard."""
        away = abs(self.hole["cup"] - self.bx)
        if self.putting():
            return 0, clamp((away + 4) / PUTT, 0.05, 1)
        steep, much = self.hole["good"]
        return steep, clamp(much * away / abs(self.hole["tee"] - self.hole["cup"]), 0.05, 1)

    def helped(self):
        """The more often he has tried, the more his aim gets pulled toward a good one, so nobody gets stuck."""
        steep, much = (0 if self.putting() else self.turn), self.much
        help = min(0.85, 0.25 * self.tries + 0.1 * self.lost_rounds + {1: 0.6, 5: 0.2}.get(self.n, 0))          # under the chin there's hardly any room
        a, m = self.good_hit()
        return steep + (a - steep) * help, much + (m - much) * help

    def press(self, key):
        if self.fall:
            return self.fall_press(key)
        if key == "space" and self.state == "fly":
            self.drops()
        elif key == "space" and self.state == "aim":
            self.keys, self.filled = True, 0.001
        elif key in ("up", "down") and self.state == "aim":
            self.keys, self.turn = True, clamp(self.turn + (2 if key == "up" else -2), 4, 80)

    def click(self, x, y, thing):
        if self.fall:
            return self.fall_press("click")
        if self.state == "fly":
            self.drops()
        elif self.state == "aim":
            self.keys, self.hand = False, self.mouse

    def aiming(self, dt):
        """The mouse pulls back and lets go. The arrows turn, and Space held down is how hard."""
        self.idle += dt
        if self.hand or self.filled:
            self.idle = min(self.idle, 12)                      # he's busy with it, so nobody picks his ball up
        if self.hand and not self.filled:
            if self.mouse:
                dx, dy = abs(self.hand[0] - self.mouse[0]), abs(self.hand[1] - self.mouse[1])
                far = math.sqrt(dx * dx + dy * dy)
                self.much = min(1, far / PULL)
                if far > 8:
                    self.turn = clamp(math.degrees(math.atan2(dy, dx)), 0, 84)
            if not self.mouse_down:
                self.hand = None
                if self.much > 0.05:
                    self.lets_go()
                self.much = 0
        elif self.filled:
            self.filled += dt
            t = self.filled / self.full
            self.much = t if t < 1 else max(0.05, 2 - t) if t < 1.95 else 0.05
            if t >= 1.95:
                self.filled = 0.05
            if not self.held("space"):
                self.filled = 0
                if self.much > 0.09:
                    self.lets_go()
                self.much = 0
        # a tap turns it a little, and held down it keeps going
        self.held_for = self.held_for + dt if self.held("up") or self.held("down") else 0
        if self.held_for > 0.28:
            self.turn, self.idle = clamp(self.turn + (TURNS if self.held("up") else -TURNS) * dt, 4, 80), 0
        self.show()
        self.hangs()

    def hangs(self):
        """The key at the ball, or the mouse: hold it, and let go when the dots get to the flag."""
        new, (a, m) = self.n < 3 or self.tries or self.idle > 3, self.good_hit()
        mouse = self.hand or not self.by_keys()
        off = 0 if self.putting() or self.where == "top" or mouse and not self.much else self.turn - a
        if not (new or abs(off) > 14) or self.early:
            return self.tip.show()
        # the hand that shows how it's done pulls back behind the ball, so the key goes to the other side of it
        self.tip.x, self.tip.y = self.ox + clamp(self.bx + (74 * self.side if self.paw else 0), 80, 560), self.by + 44
        if abs(off) > 14 and not self.filled:
            key = "mouse" if mouse else "down" if off > 0 else "up"
            return self.tip.show(key, "Aim lower" if off > 0 else "Aim higher")
        busy = self.much if mouse else self.filled
        far = busy and self.helped()[1] > m * 0.95
        more = ("Pull back", "Keep pulling") if mouse else ("Hold", "Keep holding")
        self.tip.show("mouse" if mouse else "space", "Let go" if far else more[1] if busy else more[0], now=far or not busy)

    def explains(self, dt):
        """Whoever does nothing sees a hand that pulls back and lets go, or the keys do it."""
        wait = 0.8 if not self.tries and (self.n == 1 or self.n == 2 and not self.by_keys()) else 5
        on = self.idle > wait and not self.much and not self.early and abs(self.tx - self.stands_at()) < 3
        if on and not self.paw:
            self.paw = Actor("pointer", 0, 0, shadow=False, layer="air")
        if not on:
            if self.paw:
                self.paw.remove()
                self.paw = None
            return
        u = (self.idle - wait) % 1.9
        pull = slowly(min(1, u / 0.9)) if u < 1.25 else 0
        c, s = self.side * 0.76, 0.65
        x, y = self.bx - c * 78 * pull, self.by - 6 + s * 78 * pull
        self.paw.x, self.paw.y, self.paw.alpha = self.ox + x + 12, y + 30, 1 if u < 1.4 else max(0, 1 - (u - 1.4) * 4)
        if pull:
            self.band.points = [(self.ox + self.bx, self.by - 6), (self.ox + x, y)]

    def lets_go(self):
        self.early = self.helped()
        self.idle = 0

    def way_of(self, steep, much):
        """How fast to the side and how fast up."""
        if self.putting():
            return self.side * math.sqrt(2 * GRASS * PUTT * much), 0
        fast = HARD * math.sqrt(max(0, much))
        return self.side * fast * math.cos(math.radians(steep)), -fast * math.sin(math.radians(steep))

    def show(self):
        """The gold line is how far he pulls, and the dots are where the ball goes first."""
        x, y = self.bx, self.by - 6
        if not self.much:
            self.band.points = []
            self.dots.points = self.arrow() if self.keys and not self.early else []
            return
        steep, much = self.helped()
        c, s = math.cos(math.radians(steep)) * self.side, math.sin(math.radians(steep))
        self.band.points = [(self.ox + x, y), (self.ox + x - c * 64 * much, y + s * 64 * much)]
        vx, vy = self.way_of(steep, much)
        dots = []
        if vy == 0:
            far = PUTT * much
            for i in range(1, 9):
                dots += [(self.ox + x + self.side * far * i / 8, y + 3), (self.ox + x + self.side * (far * i / 8 + 2), y + 3), None]
        else:
            low = self.hole.get("water", self.cup_y)
            long = (-vy + math.sqrt(max(0, vy * vy + 2 * FALLS * (low - self.by)))) / FALLS
            part = 1 if self.tries or self.n < 3 or self.lost_rounds else 0.6
            wind = Flight(self.hole, 0, 0, 0, 0, self.since).wind()
            for i in range(1, 15):
                t = long * part * i / 14
                px, py = self.ox + x + vx * t + wind * t * t / 2, y + vy * t + FALLS * t * t / 2
                dots += [(px, py), (px + 2, py), None]
        self.dots.points = dots

    def arrow(self):
        steep = 0 if self.putting() else self.turn
        c, s = math.cos(math.radians(steep)) * self.side, math.sin(math.radians(steep))
        dots = []
        for i in range(3, 9):
            dots += [(self.ox + self.bx + c * i * 8, self.by - 6 - s * i * 8), (self.ox + self.bx + c * i * 8 + 2, self.by - 6 - s * i * 8), None]
        return dots

    def hit(self):
        self.awake = True
        steep, much = self.early
        self.early = None
        vx, vy = self.way_of(steep, much)
        self.count += 1
        self.tries += 1
        self.flight = Flight(self.hole, self.bx, self.by - 1, vx, vy, self.since)
        self.state, self.after_hit, self.way, self.old = "fly", 0.5, [], (self.bx, self.by)
        self.posed = self.tx if abs(self.tx - self.bx) > 30 else None
        self.band.points = self.dots.points = []
        self.tip.show()
        self.sound("putt" if vy == 0 else "tee")
        if vy:
            self.sound("whoosh")
            self.freeze(0.04)
            self.burst("dust", (self.ox + self.bx, self.by), 5)
        self.top_line()

    # ---- in the air

    def drops(self):
        f = self.flight
        if f.heavy or f.rolls or f.held or f.over or self.after_hit > 0.36:
            return
        off = (f.cup() - f.x) * (1 if f.vx > 0 else -1)
        f.drop()
        if not f.falls_in:
            self.float("Too early" if off > 0 else "Too late", (self.ox + clamp(f.x, 50, 590), max(60, f.y - 24)))
        self.off_key()
        self.sound("drops")
        ring = Actor("n_ring", self.ox + f.x, 600, z=600 - f.y - 26, shadow=False, scale=0.9)
        self.run(self.fades(ring, 0.35, 0.3))
        self.freeze(0.05)

    def fades(self, one, seconds, to):
        size = one.scale
        t = 0
        while t < 1:
            t = min(1, t + self.dt / seconds)
            one.alpha, one.scale = 1 - t, size + (to - size) * t
            yield
        one.remove()

    def flying(self, dt):
        f = self.flight
        self.spare = getattr(self, "spare", 0) + dt * self.pace
        while self.spare >= 1 / 60:
            self.spare -= 1 / 60
            word = f.step(1 / 60)
            if word:
                getattr(self, "it_" + word)(f)
            if f.over:
                break
        self.bx, self.by = f.x, f.y
        self.shows_when(f)

    def shows_when(self, f):
        """The key hangs over the hole while the ball comes, and a line down from the ball shows when it's time."""
        if f.rolls or f.over or f.held or f.heavy or self.n == 1 and self.count < 2 and not f.calm:
            return self.off_key()
        now, low = f.over_it(), self.cup_y - 6
        self.tip.x, self.tip.y = self.ox + f.cup(), 226 if "mouth" in self.hole else max(76, self.cup_y - 112)
        if self.stays:                                          # the start sign is in the way over there
            self.tip.x -= 130
        self.tip.show("space" if self.keys or self.stays else "click", "Drop it", now=now)
        self.plumb(f.x, f.y, low, now)

    def plumb(self, x, y, low, now):
        """A dotted line straight down from the ball. It's gold when that's where it should fall."""
        self.band.color = "#ffd65a" if now else "#c9d3dd"
        points = []
        while y < low - 8:
            y += 12
            points += [(self.ox + x, y), (self.ox + x, y + 4), None]
        self.band.points = points

    def off_key(self):
        self.tip.show()
        self.band.points, self.band.color = [], "#ffd65a"

    def it_land(self, f):
        self.sound("lands")
        self.burst("dust", (self.ox + f.x, f.y), 3)

    def it_rock(self, f):
        self.sound("tock")
        self.burst("dust", (self.ox + f.x, f.y), 5)
        self.shake(2, 0.12)

    def it_teeth(self, f):
        self.it_rock(f)
        self.jaw.pop(1.1)

    def it_trunk(self, f):
        self.it_rock(f)

    def it_bush(self, f):
        self.sound("rustle")

    def it_wool(self, f):
        self.sound("wool")
        self.sheep.pop(1.08)

    def it_pole(self, f):
        self.sound("pole")
        self.shakes = 1

    def it_falls(self, f):
        self.sound("splashes")
        self.burst("drops", (self.ox + f.x, f.y), 9)

    def it_skip(self, f):
        self.sound("plop")
        self.ripple(f.x, f.y)

    def ripple(self, x, y, size=0.35):
        one = Actor("n_ripple", self.ox + x, y + 8, shadow=False, scale=size)
        self.run(self.fades(one, 0.6, size * 3))

    def it_sheep(self, f):
        self.sound("wool")
        self.run(self.wakes())

    def wakes(self):
        """Up she gets, looks at him for a long time, and lies down again right next to it."""
        s, h = self.sheep, self.hole
        h["sheep"] = None
        s.picture = "n_sheep_baa"
        s.hop(12, 0.25)
        s.say("Baaa!", 1.4)
        self.sound("sheep")
        self.tell("Now it's free", self.counted())
        yield s.glide(self.ox + h["cup"] + 58, s.y, 0.5)
        s.picture = "n_sheep_up"
        s.flip = True
        yield 1.1
        s.flip, s.picture = False, "n_sheep_eye"
        if self.hole is h:
            h["sheep"] = h["cup"] + 58
        yield 2
        s.picture = "n_sheep_lies"


    def it_gull(self, f):
        """The fat gull has it. She thinks about it, and then she doesn't want it."""
        self.run(self.spits(f))

    def spits(self, f):
        g = self.gull
        self.sound("wings")
        g.pop(1.15)
        f.x, f.y = 320, 128
        self.ball.alpha = 0
        yield 0.7
        self.sound("gull")
        g.say("Mine!", 0.8)
        yield 0.5
        self.ball.alpha = 1
        f.held, f.x, f.y, f.vx, f.vy = 0, 340, 126, 158, -120
        self.sound("whoosh")
        yield g.glide(self.ox + 420, g.y, 0.4)
        yield g.toss(self.ox + 760, 60, 1.2)

    def it_wet(self, f):
        """In the water. That's one more, and the ball comes back to where it was."""
        self.sound("splash")
        self.burst("drops", (self.ox + f.x, f.y), 10)
        self.ripple(f.x, f.y - 4, 0.5)
        self.count += 1
        self.costs("Water, one extra hit", f.x, f.y - 46)
        self.state = "wait"
        self.top_line()
        self.off_key()
        self.run(self.comes_back())

    def costs(self, text, x, y):
        """Says on a dark plate why there's a hit more on his card."""
        self.run(self.stays_a_bit(Words(text, self.ox + clamp(x, 110, 530), y, 2, "#ffb49a", plate=True, layer="air")))

    def stays_a_bit(self, one):
        yield 1.5
        one.remove()

    def comes_back(self):
        self.ball.alpha = 0
        yield 0.45
        self.bx, self.by = self.old
        self.ball.alpha = 1
        self.ball.pop(1.5)
        self.can_go_on()

    def it_rest(self, f):
        self.off_key()
        self.high = f.y
        self.can_go_on()

    def can_go_on(self):
        """After four hits he picks it up, and that counts as five."""
        if self.tries >= 4:
            self.count = 5
            self.watch[0].say("Pick it up, that counts as five.", 2.2)
            self.state = "wait"
            self.run(self.picks_up())
            return
        cup = self.hole["cup"]
        self.side = 1 if cup > self.bx else -1
        self.state = "aim"
        self.idle, self.turn = 0, 45
        self.top_line()

    def picks_up(self):
        yield self.ball.toss(self.ox + self.tx, self.ball.y, 0.4, 30)
        self.finished = True

    def it_in(self, f):
        self.off_key()
        self.state, self.shakes, self.posed = "wait", 1.2, None
        self.sound("sink")
        self.run(self.says_how_many(f.cup()))
        self.burst("sparks" if self.tries > 1 else "stars", (self.ox + f.cup(), self.cup_y - 4), 10)
        self.ball.alpha = 0
        self.tell("It's in", self.counted())
        for who in self.watch:
            who.hop(18, 0.35)
        self.cheer([self.thor], 0.6)
        if self.n == 6:
            self.chews = 0.9
            self.sound("tock")
            self.head.pop(1.04)
        if self.n % 2 and self.n < 9 and not self.stays:
            self.goal = HOLES[self.n + 1]["tee"] + LONG          # the next start is on this side, so he's on his way already
        self.run(self.is_in())

    def says_how_many(self, cup):
        """Big and next to the flag: hole in one, birdie, par."""
        name = NAMES[min(5, self.count)]
        aside = 26 + len(name) * 7
        if "mouth" in self.hole:
            x = cup
        else:
            x = cup - aside if cup > 320 or "falls" in self.hole else cup + 54 + aside
        big = Words(name, self.ox + x, max(84, self.cup_y - 84), 3, "#ffe08a", layer="air", plate=True)
        big.pop(1.3)
        yield 0.9
        while big.alpha > 0:
            big.alpha = max(0, big.alpha - self.dt * 4)
            yield
        big.remove()

    def is_in(self):
        yield 1.1 if self.n == 6 else 0.75
        self.finished = not self.stays

    # ---- his legs

    def walks(self, dt):
        """He runs after the ball, and where there's no ground he takes the rope."""
        t, goal = self.thor, self.goal if self.goal is not None else self.stands_at()
        self.after_hit = max(0, self.after_hit - dt)
        if self.swing_u is not None:
            return self.swings(dt)
        moves = self.goal is not None or self.state == "aim" or (self.state == "fly" and self.flight.rolls)
        if moves and not self.after_hit:
            to = self.ledge(goal)
            if to == self.stand:
                self.runs(goal, dt)
            else:
                right = to[0] > self.stand[0]
                edge = self.stand[1] - 8 if right else self.stand[0] + 8
                if self.runs(edge, dt):
                    self.swing_u, self.sx, self.sy, self.to = 0, self.tx, self.stand[2], to
                    self.sound("rope")
        x, y = self.tx, self.stand[2] + 3
        t.x, t.y, t.z = self.ox + x, y, self.carried
        if abs(self.tx - goal) < 2:
            t.face = "east" if self.side > 0 else "west"
        if self.early and self.state == "aim" and abs(self.tx - goal) < 3:
            self.hit()

    def runs(self, x, dt):
        step = 400 * dt
        if abs(x - self.tx) <= step:
            self.tx = x
            return True
        self.tx += step if x > self.tx else -step
        self.thor.face = "east" if x > self.tx else "west"
        return False

    def swings(self, dt):
        """Over the gap on a rope."""
        t, a = self.thor, self.sx
        to = self.to
        right = to[0] > a
        b = to[0] + 18 if right else to[1] - 18
        self.swing_u = min(1, self.swing_u + dt / 0.75)
        u = self.swing_u
        e = slowly(u)
        x, y = a + (b - a) * e, self.sy + (to[2] - self.sy) * u + 22 * math.sin(3.14 * u) - 6
        middle = (a + b) / 2
        self.tx = x
        t.picture = "n_hangs"
        t.flip, t.x, t.y, t.z = not right, self.ox + x, 420, 420 - y
        t.angle = clamp((middle - x) * 0.16, -24, 24)
        self.rope.points, self.rope.y = [(self.ox + middle, -20), (self.ox + x, y - 74)], 419
        self.rope.z = 419                                     # y says who is in front, and z brings it back up
        if u >= 1:
            self.rope.y = self.rope.z = 0
            self.swing_u, self.stand = None, to
            t.picture, t.angle, t.flip = "thor", 0, False
            self.rope.points = [(self.ox + 312, -20), (self.ox + 312, 96)]
            self.burst("dust", (self.ox + x, to[2]), 4)
            self.sound("lands")

    def holds_club(self):
        """With the long club he's painted: up behind him, through the ball, and he looks after it. The small one hangs in his hand."""
        c, t, s = self.club, self.thor, self.side
        if self.posed is not None and (abs(self.tx - self.posed) > 2 or self.state == "aim" or self.swing_u is not None):
            self.posed = None
        ready = self.state == "aim" and self.goal is None and abs(self.tx - self.bx) > 30 and abs(self.tx - self.stands_at()) < 3
        paints = (ready or self.posed is not None) and self.swing_u is None
        self.big.alpha, self.feet.alpha, t.alpha = (1, 0.4, 0) if paints else (0, 0, 1)
        for who in self.watch:                                    # whoever stands behind him leans out of the way of the long club
            far = who.x - t.x
            lean = (28 if far > 0 else -28) if paints and far * s < 0 and abs(far) < 80 and (self.much > 0.06 or not ready) else 0
            if abs(lean - who.angle) > 0.5:
                who.angle += (lean - who.angle) * min(1, self.dt * 14)
        if paints:
            since = 0.5 - self.after_hit
            k = (3 if self.much > 0.06 else 2) if ready else 4 if since < 0.05 else 5 if since < 0.2 else 6 if self.after_hit else 7
            self.big.picture, self.big.flip, self.big.x, self.big.y, self.big.z = "n_swing%d" % k, s < 0, t.x, t.y, self.carried
            self.feet.x, self.feet.y, c.alpha = t.x, t.y + 3, 0
            return
        up = REST + 128 * (self.helped()[1] if self.much and not self.putting() else self.much * 0.4)
        if self.after_hit:
            u = 1 - self.after_hit / 0.5
            up = -118 if u > 0.2 else REST + 120 - (REST + 238) * u / 0.2
        c.alpha = 0 if self.swing_u is not None else 1
        c.x, c.y, c.z, c.angle = t.x + s * 9, t.y + 0.5, t.z + 32, up * s
        c.flip = s < 0

    # ---- every step

    def update(self, dt):
        # once the ball comes down everything takes its time, the wind and the stone mouth too
        calm = self.state == "fly" and not self.fall and self.flight.calm and not self.flight.rolls and not self.flight.heavy
        slow = SLOWER - 0.06 * self.lost_rounds if calm else 1
        self.pace = max(slow, self.pace - dt * 2) if self.pace > slow else min(slow, self.pace + dt * 4)
        self.since += dt * self.pace
        if self.fall:
            return self.falling(dt)
        if self.state == "aim":
            self.aiming(dt)
            self.explains(dt)
            if self.idle > (20 if self.n < 3 else 13) and self.where != "top":
                self.tries = 4                  # nobody is there, so it goes on without them
                self.can_go_on()
        elif self.state == "fly":
            self.flying(dt)
        self.walks(dt)
        self.holds_club()
        self.lives_here(dt)
        self.gets_dark(dt)
        self.shows_ball()

    def shows_ball(self):
        b = self.ball
        b.x, b.y, b.z = self.ox + self.bx, 440, 440 - self.by - 1 + self.carried
        if self.state == "fly":
            self.way.append((b.x, self.by - 6))
            self.way = self.way[-16:]
        elif self.way:
            self.way = self.way[2:]
        self.tail.points = list(self.way)
        under = None
        for a, c, high in self.hole["ground"]:
            if a <= self.bx <= c:
                under = high
        self.dark.alpha = 0.45 if under and self.by < under + 6 and b.alpha else 0
        self.dark.x, self.dark.y = b.x, (under or 0) + 3

    def lives_here(self, dt):
        t = self.time
        self.shakes = max(0, self.shakes - dt)
        self.flag.picture = "n_flag_red%d" % (int(t * (14 if self.shakes else 5)) % 3)
        self.flag.angle = math.sin(t * 40) * 5 * self.shakes
        self.light.alpha = 0.55 + 0.2 * math.sin(t * 3)
        if self.where == "temple":
            self.panther(t, dt)
        if self.n == 3:
            self.sheep.scale = 1 + 0.02 * math.sin(t * 2.4)
        if self.n == 8:
            w = Flight(self.hole, 0, 0, 0, 0, self.since).wind()
            for i, leaf in enumerate(self.leaves):
                leaf.x += (w * 2.6 + math.sin(t * 2 + i) * 12) * dt
                leaf.z -= (26 + i * 3) * dt
                leaf.angle += (w + 20) * 2 * dt
                if leaf.z < 200:
                    leaf.z = 500
                if leaf.x > self.ox + 660:
                    leaf.x -= 680
                if leaf.x < self.ox - 20:
                    leaf.x += 680
            self.flag.flip, self.flag.x = w < 0, self.ox + self.hole["cup"] + (-24 if w < 0 else 24)
        if self.where == "gorge":
            self.water.picture = "n_falls%d" % (int(t * 12) % 6)
            self.glow.alpha = 0.42 + 0.12 * math.sin(t * 2.2)
        for i, w in enumerate(one for one in self.here if one.picture in ("n_wave0", "n_wave1")):
            w.x = self.ox + 320 + math.sin(t * 0.7 + i * 2) * 20
        if self.where == "bay":
            for i, b in enumerate(self.birds):
                b.x += (20 + i * 5) * dt
                b.z += math.sin(t * 1.4 + i * 2) * 5 * dt
                b.picture = "n_bird%d" % (int(t * 4 + i) % 5 == 0)
                if b.x > self.ox + 690:
                    b.x = self.ox - 40
        far = self.ball.x
        for who in self.watch[1:]:
            face = "west" if far < who.x - 20 else "east"
            if who.face != face:
                who.face = face

    def panther(self, t, dt):
        far = self.bx - 320
        self.head.picture = "n_head_l" if far < -80 else "n_head_r" if far > 80 else "n_head_m"
        self.chews = max(0, self.chews - dt)
        shut = 0 if self.n == 6 and mouth_open(self.since) else 1 if self.n == 6 else 0.6 + 0.2 * math.sin(t * 1.3)
        if self.chews:
            shut = 0.5 + 0.5 * math.sin(self.chews * 26)
        self.jaw.shut = getattr(self.jaw, "shut", 1) + (shut - getattr(self.jaw, "shut", 1)) * min(1, dt * 12)
        self.jaw.z = 21 - 192 + 13 * self.jaw.shut
        if self.n == 6:
            self.flag.x, self.flag.z, self.flag.angle = self.ox + 380, self.flag.y - 192 + 8 * (1 - self.jaw.shut), 74 + self.flag.angle

    # ---- the whole round

    # ---- the evening

    night = warned = evening = awake = False
    still = 0

    def time_up(self):
        """It's dark, and the hole he's on is the last one before the tree."""
        self.night, self.clock = True, None

    def gets_dark(self, dt):
        """In the last 45 seconds the light goes a little at a time, and somebody says what that means."""
        if self.where == "top" or self.n > 8 or self.clock is None and not self.night:
            return
        left = self.clock or 0
        self.still = self.still + dt if self.state == "aim" and not self.finished else 0
        # not while the next place is still coming, or nobody reads it
        if left < 30 and not self.warned and self.n < 8 and not self.night and self.still > 0.6:
            self.warned = True
            self.watch[0].say("It gets dark in %d seconds. Every hole we skip counts 4 hits." % math.ceil(left), 4)
        dim = int(clamp(1 - left / 45, 0, 1) * 12)
        color = "#%02x%02x%02x" % (255 - 7 * dim, 255 - 10 * dim, 255 - 6 * dim)
        for one in self.here + self.stuff:
            if isinstance(one, Actor) and one.picture and one.tint != color and (dim or one.tint):
                one.tint = color

    def turn_in(self):
        self.card.append(max(1, min(5, self.count)))
        self.count = 0

    def play(self):
        for n in range(1, 9):
            if n > 1:
                yield from self.goes_on(n)
            if n > 2 and self.awake and not self.evening:
                # the first two holes, where he learns it, have all the time in the world
                self.evening, self.clock = True, max(LEAST, LATE - self.time)
                self.watch[0].say("When the clock is at zero, it's too dark to play.", 4)
            yield self.until(lambda: self.finished)
            self.turn_in()
            if self.night and n < 8:
                for _ in range(8 - n):
                    self.card.append(4)
                self.watch[0].say("It gets dark, so we skip hole 8. That counts 4 hits." if n == 7 else
                                  "It gets dark, so we skip to hole 9. A skipped hole counts 4 hits.", 5)
                self.tell("It's dark, so hole 9 is next", self.counted())
                yield 3.5                       # so he can read it before the picture moves on
                break
        self.clock = None
        yield from self.up_the_tree()

    def goes_on(self, n):
        """The next flag in the same place, or the next place slides in."""
        old, last, at = self.stuff, self.ox, self.tx
        if n % 2 == 0:
            for one in old:
                self.away(one)
            self.ball.alpha = 1
            self.tee_up(n)
            self.tx, self.stand = at, self.ledge(at)
            return
        gone = self.here
        self.here = []
        self.build(PLACES.index(HOLES[n]["place"]))
        self.tee_up(n)
        self.state = "wait"
        self.ball.alpha, self.tail.points, self.way = 1, [], []
        self.sound("whoosh")
        a, t, goal, high, low = last + at, 0, self.tx, self.thor.y, self.stand[2] + 3
        self.leaps = True
        while t < 1:
            t = min(1, t + self.dt / 0.85)
            e = slowly(t)
            self.camera = last + (self.ox - last) * e
            self.tx = a + (self.ox + goal - a) * e - self.ox
            self.carried = math.sin(3.14 * t) * 60 + (low - high) * (1 - t)
            yield
        self.carried, self.leaps = 0, False
        for one in gone:
            one.remove()
        self.state = "aim"

    def away(self, one):
        if one in self.here:
            self.here.remove(one)
        one.remove()

    def demo(self):
        """On the start sign the flag stands closer, so the sign isn't in front of it. The second ball goes too far, so he drops it."""
        self.stays, self.camera = True, 16
        self.watch[1].alpha = 0
        for steep, much, drop in ((51, 0.69, 0), (45, 0.84, 435)):
            if self.state == "wait":
                for one in self.stuff:
                    self.away(one)
                self.tee_up(1)
                self.ball.alpha = 1
            self.idle, spot = -9, self.ox + 446
            self.hole["cup"], self.hole["good"] = 446, (steep, much)
            self.light.x = self.pit.x = spot
            self.flag.x, self.flag.flip = spot - 24, True
            yield 0.4
            x, y, far, a = self.ox + self.bx, self.by - 6, PULL * much, math.radians(steep)
            yield self.swipe((x, y), (x - far * math.cos(a), y + far * math.sin(a)), seconds=0.8)
            if drop:
                self.tell("Press Space when it's over the hole", self.counted())
                yield self.until(lambda: self.bx > drop, 4)
                yield self.tap("space")
            yield self.until(lambda: self.state == "wait", 5)
            yield 1.2
