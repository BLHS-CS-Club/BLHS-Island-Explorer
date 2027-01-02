"""Year 3, "Hold Still". A giant panther out of scrap metal gets welded together, and she wakes up before she's done."""
import math
import random

from iron import BOX, DOTS, JOINT, MIDDLE, SEAM
from minigame import Actor, Game, KeyPlate, Line, clamp, pictures

pictures("w3_glow.png", 160, 160, "w3_glow", whole=True)
pictures("w3_dot.png", 17, 17, "w3_dot", whole=True)
pictures("w3_looks.png", 66, 28, "eyes eyes_big eyes_slit eyes_shut eyes_happy", whole=True)
pictures("w3_puffs.png", 32, 28, "puff_1 puff_2 puff_3 puff_4 puff_5")

# where the top left corner of her painting is while she sits
LEFT, TOP = 190, 50
# seconds of flame until a dot is white, until it drips through (before she's awake, and after), and until it's cold again.
# PULL is how near is near enough, with the keys and with the mouse
WHITE, DRIPS, COOLS, PULL = 0.62, (1.5, 1.3), 1.4, (21, 34)
# how far the flame gets in a second: after the mouse, with the arrows, and with the arrows while it burns
MOUSE, KEYS, SLOW = 420, 250, 120
# seconds of light until her paw comes (when she wakes up, and in the end), until she has forgotten it, how long the paw takes, and how long he's dizzy
WANTS, FORGETS, STRIKES, DIZZY = (1.6, 1.15), 1.15, 0.32, 1.5
# so often her paw gets him before it also costs a dot, and after so many dots he knows which key it is
FREE, KNOWS = 2, 10
LAST, BELLY, COLLAR, ROUND = 34, (58, 72), 76, 94
# where the crane's hook has him, in his own picture
HOOK = (22, 28)
TEAL, HEAT = "#7dfff0", ("#8c2418", "#e0521c", "#ff9a2a", "#ffe06a")
# the plates in the order they lie on each other, from the back to the front
PLATES = ("tail", "leg_r", "chest", "neck", "leg_l", "shoulder", "head", "ear_r", "ear_l")

# what everybody at school gave away for her: picture, what it sits on and where, how it leans, its dots counted from its middle
THINGS = [
    ("w3_hat", "head", 177, 13, 3, [(-24, 14), (25, 6)]),
    ("w3_toaster", "base", 82, 106, -24, [(-22, 14), (0, 24), (23, 5)]),
    ("w3_bell", "tail", 38, 70, -6, [(-17, 14), (18, 14), (-3, -18)]),
    ("w3_horn", "chest", 224, 146, 4, [(-20, 16), (-6, 22), (20, -8)]),
    ("w3_gear", "shoulder", 136, 136, 0, [(-22, 6), (22, 6), (0, -22)]),
    ("w3_pan", "base", 126, 212, -8, [(-25, 6), (-3, 23), (22, -20)]),
    ("w3_megaphone", "tail", 20, 168, 0, [(-23, 0), (20, 14), (-6, 20)]),
    ("w3_chair", "base", 116, 80, -30, [(-16, 16), (16, 16), (0, -14)]),
    ("w3_wheel", "base", 66, 214, 0, [(-11, -8), (12, 7)]),
    ("w3_racket", "neck", 142, 98, -50, [(0, -13), (0, 13)]),
]
TICKLES = [
    ("w3_clock", "chest", 180, 172, 8, [(-20, 9), (20, 9), (0, -20)]),
    ("w3_spring", "leg_r", 197, 206, 78, [(0, -20), (0, 20)]),
    ("w3_anchor", "base", 96, 216, 110, [(-15, -19), (-17, 17), (17, 1)]),
    ("w3_cup", "base", 58, 150, -40, [(-22, -9), (22, -9), (0, 21)]),
]
RIM = ("w3_rim_paw", "neck", 176, 128, 0, [(-22, -9), (-15, 18), (14, 19), (22, -9)])


def turned(x, y, angle):
    """where a spot lands when everything turns by so many degrees"""
    a = angle * math.pi / 180
    c, s = math.cos(a), math.sin(a)
    return x * c - y * s, x * s + y * c


def far(dx, dy):
    return math.sqrt(dx * dx + dy * dy)


def quarter(angle):
    """in steps nobody can see. Everything that's fixed to her head has to be sent again whenever it turns"""
    return round(angle * 4) / 4


class Dot:
    """One spot he has to weld. hot is how many seconds of flame are in it."""

    def __init__(self, x, y):
        self.px, self.py = x, y
        self.x = self.y = 0
        self.hot = 0
        self.warm = 0
        self.holes = 0
        self.fast = False
        self.shown = None

    def step(self, on, dt, drips):
        if on:
            self.hot += dt
            if drips and self.hot >= drips + (0.25 if self.holes else 0):
                self.hot = self.warm = 0
                self.holes += 1
                return "plop"
        elif self.hot >= WHITE:
            self.fast = True
            return "ping"
        else:
            self.hot = max(self.warm, self.hot - dt * WHITE / COOLS)
            self.warm = max(0, self.warm - dt * 0.12)
        return None


class Piece:
    """Something that hangs on a chain in front of its place until all of its dots hold."""

    def __init__(self, name, actor, on, place, lean, dots, joint, swing, takes):
        self.name, self.actor, self.on = name, actor, on
        self.place, self.lean, self.joint = place, lean, joint
        self.dots = [Dot(x, y) for x, y in dots]
        self.swing, self.takes = swing, takes
        self.phase = random.uniform(0, 6)
        self.age = 0
        self.comes = 1.3
        self.still = False
        self.beads = []
        self.chain = None
        self.done = False
        self.loose = False
        self.mid = sum(d.px for d in self.dots) / len(self.dots) - joint[0], sum(d.py for d in self.dots) / len(self.dots) - joint[1]

    @property
    def open(self):
        return [d for d in self.dots if not d.fast]


class HoldStill(Game):
    title = "Hold Still"
    how = "You're the welder. Hold the flame on a dot until it's white, then let go. The more dots hold, the better."
    controls = [("arrows", "move the flame"), ("space", "hold it on"), ("mouse", "the flame follows it, hold the button to keep it on")]
    arrows_by = "mouse"
    scene = "w3_shed"
    clock = None
    goals = (13, 43, 54)
    darkness = 0.34
    moves = []
    sounds_like = "workshop"

    # ---- the shed, the panther and the people ------------------------------------------------------

    def start(self):
        self.t = 0
        self.stage_now = "first"
        self.quiet = False
        self.hands = True
        self.dizzy = 0
        self.burning = False
        self.by_mouse = False
        self.fx, self.fy = 290, 210
        self.tip = None
        self.row = 0
        self.wind = 0
        self.want = 0
        self.wants = WANTS[0]
        self.paw_at = None
        self.struck = 0
        self.back_in = 0
        self.awake = False
        self.lies = False
        self.shiver = 0
        self.purrs = 0
        self.look_now, self.look_for = "eyes", 0
        self.blink = 2
        self.wag = 0
        self.turn = 0
        self.nod = 0
        self.looks_to = 0
        self.roll = 0
        self.dx = self.dy = 0
        self.legs = [0, 0]
        self.stirs = None
        self.caught = self.missed = 0
        self.flight = None
        self.lands = self.bumped = False
        self.rope_up = 0
        self.told = None
        # the key that hangs at his dot, the dot the arrow is over, and how long he's been looking for one
        self.word = KeyPlate(layer="screen")
        self.aims_at = None
        self.seeks = self.on_it = 0
        self.lit_dot = None
        self.push, self.keys, self.stuck, self.heads_for = 0, (0, 0), 0, None
        self.near_at = 0, 0
        self.hangs = []
        self.dots_now = []
        self.on_her = []
        self.seams = []
        self.coals = Actor("w3_glow", 80, 196, joint="middle", layer="screen", tint="#ff6a2a", alpha=0.3, shines=54, scale=0.8)
        self.sky = Actor(None, 330, 30, shines=60)
        self.moonlit = Actor(None, 330, 262, shines=74)
        self.build_her()
        self.crew()
        self.hooks = []
        for x, y, wide in ((146, -30, 2.6), (512, -22, 2.1)):
            self.hooks.append((Actor("w3_hang", x, 230, z=230 - y, joint="top", shadow=False), wide))
        self.embers = [[Actor("w3_spark" if i else "w3_spark_b", 80, 200, layer="screen", shadow=False), random.uniform(0, 2)] for i in range(2)]
        self.drip = Actor("w3_flake_b", 487, 70, layer="screen", shadow=False, tint="#9fd8f4")
        self.flakes = []
        for i in range(8):
            one = Actor("w3_flake" if i % 3 else "w3_flake_b", 0, 0, layer="screen", shadow=False, alpha=0.8)
            self.flakes.append([one, random.uniform(-1, 1), random.uniform(0, 300), random.uniform(20, 38), random.uniform(0, 6)])
        self.bits = [[Actor("w3_spark" if i % 2 else "w3_spark_b", -50, 0, layer="screen", shadow=False, alpha=0), 0, 0, 0, 0, 0] for i in range(10)]
        self.next_bit = 0
        self.next_spark = 0
        self.crackled = 0
        # Thor on the hook of the crane, and his flame
        self.crane = 250
        self.tx, self.ty, self.vx, self.vy, self.side = 252, 214, 0, 0, 1
        self.rope = Actor("w3_chain", 0, 0, joint="bottom", shadow=False)
        self.welder = Actor("w3_thor", 0, 0, joint=HOOK, shadow=False)
        self.torch = Actor("w3_torch", joint=(8, 8), shadow=False)
        self.mask = Actor("w3_mask", joint=(7, 12), shadow=False, angle=-80)
        self.welder.attach(self.torch, 60 - HOOK[0], 42 - HOOK[1])
        self.welder.attach(self.mask, 45 - HOOK[0], 23 - HOOK[1])
        self.lamp = Actor("w3_glow", 0, 0, joint="middle", layer="screen", tint="#bfe6ff", alpha=0, shines=30)
        self.core = Actor("w3_arc", 0, 0, joint="middle", layer="screen", alpha=0)
        self.rays = Actor("w3_rays", 0, 0, joint="middle", layer="screen", alpha=0)
        self.halo = Actor("w3_glow", 0, 0, joint="middle", layer="screen", alpha=0, scale=0.3)
        for i in range(30):
            self.update(1 / 30)

    def build_her(self):
        """all of her is there from the start, but most of it can't be seen yet"""
        mid = lambda n: (JOINT[n][0] - BOX[n][0], JOINT[n][1] - BOX[n][1])
        bx, by = JOINT["base"]
        self.shade = Actor("w3_shadow", 0, 0, joint=(bx - 13, by - 20), shadow=False, alpha=0)
        self.base = Actor("w3_base", LEFT + bx, TOP + by, joint=mid("base"), shadow=False)
        self.body = {"base": self.base}
        self.fixed = {"base"}
        self.rods = {}
        for n in ("frame_tail", "frame"):
            box = BOX[n]
            rod = Actor("w3_" + n, joint=(0, 0), shadow=False)
            self.base.attach(rod, box[0] - bx, box[1] - by, behind=True)
            self.rods[n] = rod
        box = BOX["frame_head"]
        jx, jy = JOINT["head"]
        rod = self.rods["frame_head"] = Actor("w3_frame_head", joint=(jx - box[0], jy - box[1]), shadow=False)
        self.base.attach(rod, jx - bx, jy - by, behind=True)
        for n in PLATES:
            self.body[n] = Actor("w3_" + n, -300, 0, joint=mid(n), shadow=False, alpha=0)
        # her paw when it comes for him
        box = BOX["leg_l_on"]
        jx, jy = JOINT["leg_l"]
        self.paw = Actor("w3_leg_l_on", -300, 296, joint=(jx - box[0], jy - box[1]), shadow=False, alpha=0)
        self.coil = [Line([], "#141222", 7), Line([], "#9aa8c4", 3)]

    def crew(self):
        """the four who watch along the edge, and the shed's cat"""
        dark = "#7886ae"
        self.people = [Actor("cook", 22, 299, tint=dark), Actor("girl-black-headscarf", 62, 301, tint=dark), Actor("judge-man", 584, 299, tint=dark), Actor("judge-woman", 622, 301, tint=dark)]
        for one in self.people:
            one.face = "east" if one.x < 320 else "west"
        self.cat = Actor("cat-right", 150, 297, shadow=False)

    # ---- where everything is -------------------------------------------------------------------------

    def out(self, name, px, py):
        """where a spot of her painting is on the screen right now, when it's on this piece"""
        if name not in self.fixed:
            name = "head" if name in ("ear_l", "ear_r") and "head" in self.fixed else "base"
        one = self.body[name]
        angle = one.angle
        if name in ("ear_l", "ear_r"):
            angle += self.body["head"].angle
        if name != "base":
            angle += self.base.angle
        jx, jy = JOINT[name]
        dx, dy = turned(px - jx, py - jy, angle)
        return one.x + dx, one.y + dy, angle

    def bring(self, name, still=False):
        """one of her plates comes down on a chain"""
        on = "head" if name in ("ear_l", "ear_r") else "base"
        swing = {"leg_l": 8, "leg_r": 12, "head": 10, "ear_l": 8, "ear_r": 8}.get(name, 14)
        one = Piece(name, self.body[name], on, JOINT[name], 0, DOTS[name], JOINT[name], swing, 2.4 if name == "head" else 1.9)
        one.actor.alpha = 1
        one.top = BOX[name][1] - JOINT[name][1]
        return self.hang(one, still)

    def bring_thing(self, thing, still=False):
        """something from school comes down on a chain"""
        picture, on, x, y, lean, dots = thing
        actor = Actor(picture, -300, 0, joint="middle", shadow=False)
        said = {"w3_pan": (0, "That's my frying pan!"), "w3_bell": (1, "Is that the bell from our hallway?"), "w3_clock": (3, "So that's where the clock went.")}.get(picture)
        if said:
            self.after(1.2, self.talk, *said)
        one = Piece(picture, actor, on, (x, y), lean, dots, (0, 0), 16, 1.7)
        one.comes = 0.8
        one.top = -18
        return self.hang(one, still)

    def hang(self, one, still):
        one.still = still
        one.chain = Actor("w3_chain", -300, 0, joint="bottom", shadow=False)
        for d in one.dots[:1] if still else one.dots:
            self.light(d)
        self.hangs.append(one)
        self.swinging(one, 0)
        self.sound("rope")
        return one

    def light(self, d):
        d.shown = Actor("w3_arc", d.x or -300, d.y, joint="middle", layer="screen", tint=TEAL)

    def swinging(self, one, dt):
        """a piece on its chain swings, and once a dot holds it only turns around that one"""
        one.age += dt
        x, y, angle = self.out(one.on, *one.place)
        lean = angle + one.lean
        fixed = [d for d in one.dots if d.fast]
        sway = 0 if one.still else math.sin(one.phase + one.age * 2 * math.pi / one.takes) * one.swing * (1 + self.wind * 0.6)
        k = clamp(one.age / one.comes, 0, 1)
        if fixed:
            a = lean + sway * 0.55 / max(1, len(fixed))
            dx, dy = turned(fixed[0].px - one.joint[0], fixed[0].py - one.joint[1], lean)
            bx, by = turned(fixed[0].px - one.joint[0], fixed[0].py - one.joint[1], a)
            x, y = x + dx - bx, y + dy - by
        else:
            back = 1 - k
            a = lean + sway * 0.45 + back * 14 * math.sin(one.age * 7)
            # it tips around the middle of its dots, so none of them runs away
            mx, my = one.mid
            dx, dy = turned(mx, my, lean)
            bx, by = turned(mx, my, a)
            x += dx - bx + sway + back * 46 * math.sin(one.age * 5)
            y += dy - by
            y -= 300 * back * back * back + (6 if k < 1 else 6 * max(0, 1 - (one.age - one.comes) * 6))
        actor = one.actor
        actor.x, actor.angle = x, a
        actor.y, actor.z = 292, 292 - y
        k = a * math.pi / 180
        c, i = math.cos(k), math.sin(k)
        jx, jy = one.joint
        for d in one.dots:
            px, py = d.px - jx, d.py - jy
            d.x, d.y = x + px * c - py * i, y + px * i + py * c
        tx, ty = -one.top * i, one.top * c
        # a chain never hangs in front of her face
        front = 289.5 if self.body["head"].alpha and not self.lies and one.on != "head" and one.name != "head" and one.place[0] > 124 else 291.9
        one.chain.x, one.chain.y, one.chain.z = x + tx, front, front - (y + ty + 8)
        one.chain.angle = clamp(-sway * 0.25 - self.wind * 3, -12, 12)

    # ---- the flame --------------------------------------------------------------------------------------

    def update(self, dt):
        self.t += dt
        self.move_flame(dt)
        for one in self.hangs:
            self.swinging(one, dt)
        self.looks_for_dots()
        self.weld(dt)
        self.shows_how(dt)
        self.her(dt)
        self.him(dt)
        self.small(dt)

    def move_flame(self, dt):
        self.dizzy = max(0, self.dizzy - dt)
        dx = int(self.held("right")) - int(self.held("left"))
        dy = int(self.held("down")) - int(self.held("up"))
        hands = self.hands and self.dizzy <= 0
        self.burning = hands and bool(self.held("space") or self.mouse_down)
        if dx or dy:
            self.by_mouse = False
        elif self.mouse_down or self.mouse_moved:
            self.by_mouse = True
        if not hands:
            return
        if dx or dy:
            self.push = min(1, self.push + dt * 6)
            keys = dx, dy
            if keys != self.keys:
                self.keys, self.stuck = keys, 0
                self.heads_for = self.dot_that_way(dx, dy)
            to = self.heads_for
            if to and not to.shown:
                to = self.heads_for = None
            go = (SLOW if self.burning else KEYS) * (0.45 + 0.55 * self.push) * dt
            ux, uy = dx / far(dx, dy), dy / far(dx, dy)
            if to and not self.burning:
                # with the arrows the flame bends toward the next dot that way, and stays on it for a moment
                tx, ty = to.x - self.fx, to.y - self.fy
                d = far(tx, ty)
                if d < 7:
                    self.stuck += dt
                    self.fx, self.fy = to.x, to.y
                    if self.stuck > 0.6:
                        self.heads_for = self.dot_that_way(dx, dy)
                        self.stuck = 0
                    return
                ux, uy = ux * 0.25 + tx / d * 0.75, uy * 0.25 + ty / d * 0.75
                go = min(go * 1.25, d)
            self.fx += ux * go
            self.fy += uy * go
        else:
            self.push, self.keys = 0, (0, 0)
            if self.by_mouse and self.mouse:
                mx, my = self.mouse
                # while it burns it stays on its dot, as long as the hand is anywhere near
                if self.burning and self.tip and far(self.tip.x - mx, self.tip.y - my) < 44:
                    mx, my = self.tip.x, self.tip.y
                mx, my = mx - self.fx, my - self.fy
                d = far(mx, my)
                if d > 0.5:
                    go = min(1, MOUSE * dt / d)
                    self.fx += mx * go
                    self.fy += my * go
        self.fx, self.fy = clamp(self.fx, 40, 600), clamp(self.fy, 44, 288)

    def dot_that_way(self, dx, dy):
        """the next dot in the direction of the arrows"""
        best, how = None, 400
        for d in self.seen_dots():
            x, y = d.x - self.fx, d.y - self.fy
            away = far(x, y)
            if away < 9:
                continue
            same = (x * dx + y * dy) / away / far(dx, dy)
            if same > 0.45 and away / same < how:
                best, how = d, away / same
        return best

    def seen_dots(self):
        return self.dots_now

    def looks_for_dots(self):
        self.dots_now = [d for p in self.hangs if p.age > p.comes * 0.8 for d in p.dots if not d.fast and d.shown]

    def weld(self, dt):
        """the flame heats the dot it's on, and letting go while it's white makes it hold"""
        near = self.tip
        if near and near.shown and self.hands and (self.burning or not self.by_mouse):
            # the flame goes along with the dot it's on
            self.fx += near.x - self.near_at[0]
            self.fy += near.y - self.near_at[1]
        best, how = None, PULL[1 if self.by_mouse else 0]
        for d in self.seen_dots():
            away = far(d.x - self.fx, d.y - self.fy) - (8 if d is self.tip else 0)
            if away < how:
                best, how = d, away
        self.tip = best
        if best:
            self.near_at = best.x, best.y
            if best.hot >= WHITE and self.stage_now == "first" and self.told != "let go":
                self.told = "let go"
                self.call("Let go now")
        # in the beginning nothing can go wrong, and after a lost round there's more time
        drips = 0 if self.stage_now == "first" else DRIPS[1 if self.awake else 0] + 0.25 * self.lost_rounds
        was, self.lit_dot = self.lit_dot, best if self.burning else None
        if was and not self.burning and was.shown and 0.2 < was.hot < WHITE and self.want < 0.5 and self.hands:
            self.float("Too early", (was.x, was.y - 12), "plain")
        for one in list(self.hangs):
            for d in one.dots:
                if d.fast or not d.shown:
                    continue
                what = d.step(self.burning and d is best, dt, drips)
                if what == "ping":
                    self.ping(one, d)
                elif what == "plop":
                    self.plop(d)
                else:
                    self.show_dot(d, d is best)
        hot = best.hot if best and self.burning else 0
        # the flame crackles as long as he holds it on something
        if hot > 0 and self.time > self.crackled:
            self.crackled = self.time + 0.8
            self.sound("welding")

    def shows_how(self, dt):
        """the key and its word hang at the dot he's on, and when he isn't on one, the arrow is over the next one"""
        d = self.tip
        if not self.hands or self.dizzy > 0:
            self.word.show()
            self.aims(None)
            return
        if d:
            self.seeks = 0
            self.on_it = 0 if self.burning else self.on_it + dt
            self.aims(None)
            key = "click" if self.by_mouse else "space"
            # under the torch, where it's never in front of another dot or her eyes
            beside = 92 if d.y < 130 and not self.lies else 46
            x, y = d.x - beside * self.side, max(d.y, 54) + 46
            if self.by_mouse and self.mouse:
                # the pointer is as big as the plate, so that hangs below it, and left of it when there's no room down there
                y = max(y, self.mouse[1] + 50)
                if y > 294:
                    x = min(d.x, self.mouse[0]) - 58
            self.word.x, self.word.y = round(clamp(x, 60, 580)), round(min(294, y))
            if self.burning and (d.hot >= WHITE or self.want > 0.5):
                if "Let go" not in self.word.text:
                    self.word.scale = 1.3
                self.word.show(key, "Let go")
            elif not self.burning and (self.want > 0.35 or self.paw_at is not None):
                self.word.show(key, "Wait", now=False)
            elif self.score < KNOWS or self.on_it > 1.2:
                self.word.show(key, "Hold")
            else:
                self.word.show()
            return
        self.on_it = 0
        self.seeks += dt
        dots = self.seen_dots()
        if self.aims_at not in dots:
            self.aims(None)
        if dots and not self.aims_at and (self.score < KNOWS or self.seeks > 1.2):
            self.aims(min(dots, key=lambda q: far(q.x - self.fx, q.y - self.fy)))
        to = self.aims_at
        if to and self.score < 3 and not self.by_mouse:
            x, y = to.x - self.fx, to.y - self.fy
            way = ("right" if x > 0 else "left") if abs(x) > abs(y) else "down" if y > 0 else "up"
            self.word.x, self.word.y = self.fx, min(290, self.fy + 44)
            self.word.show(way, "Move")
        else:
            self.word.show()

    def aims(self, d):
        if d is not self.aims_at:
            self.aims_at = d
            self.point(d.shown if d else None)

    def show_dot(self, d, near):
        k = d.hot / WHITE
        one = d.shown
        one.x, one.y = d.x, d.y
        if k >= 1:
            one.tint = "#ffffff"
            one.scale = 1.1 + 0.1 * math.sin(self.t * 50)
            one.alpha = 1
        elif k > 0.03:
            one.tint = HEAT[min(3, int(k * 4))]
            one.scale = 1 + 0.5 * k
            one.alpha = 1
        else:
            one.tint = TEAL
            one.scale = 0.72 + 0.1 * math.sin(self.t * 4 + d.px)
            one.alpha = 1

    def ping(self, one, d):
        """it holds"""
        self.score += 1
        self.row += 1
        good = d.hot < WHITE + 0.16
        self.sound("pin")
        self.sparkle(d.x, d.y, 11 if good else 7)
        self.flash_at(d.x, d.y)
        d.shown.remove()
        d.shown = None
        bead = Actor("w3_bead", d.x, d.y, joint="middle", shadow=False)
        one.actor.attach(bead, d.px - one.joint[0], d.py - one.joint[1])
        one.beads.append(bead)
        left = one.open
        if not left:
            self.run(self.clang(one))
        elif self.stage_now == "first":
            if self.score == 1:
                self.talk(2, "Never look into the flame!")
            self.light(left[0])
            self.told = None
        elif good:
            # let go right when it turns white and the sparks jump over to the next one
            other = min(left, key=lambda q: far(q.x - d.x, q.y - d.y))
            other.hot = other.warm = max(other.hot, 0.24)
            self.run(self.jumps(d, other))
        self.top_line()

    def jumps(self, a, b):
        arc = Line([(a.x, a.y), ((a.x + b.x) / 2 + random.uniform(-8, 8), (a.y + b.y) / 2 - 10), (b.x, b.y)], "#ffe9a8", 2, layer="screen")
        yield 0.05
        arc.points = [(a.x, a.y), (a.x * 0.6 + b.x * 0.4, (a.y + b.y) / 2 + random.uniform(-9, 9)), (b.x, b.y)]
        yield 0.05
        arc.remove()

    def plop(self, d):
        self.row = 0
        self.sound("drop")
        self.float("Too long", (d.x, d.y - 12), "bad")
        for i in range(5):
            self.spark(d.x, d.y + 3, random.uniform(-25, 25), random.uniform(10, 60))

    def clang(self, one):
        """all of its dots hold, so the chain lets go and the seam runs along the edge by itself"""
        if one not in self.hangs:
            return
        one.done = True
        self.hangs.remove(one)
        self.on_her.append(one)
        on = one.on if one.on in self.body else "base"
        if one.name in PLATES:
            self.fixed.add(one.name)
        host = self.body[on]
        jx, jy = JOINT[on]
        one.actor.angle = one.lean
        host.attach(one.actor, one.place[0] - jx, one.place[1] - jy)
        self.sound("metal")
        self.shake(3, 0.18)
        self.shiver = 0.25
        self.run(self.lets_go(one.chain))
        if one.name == "leg_l" and not one.loose:
            self.after(0.5, self.talk, 1, "The dots first, then the whole seam.")
        if one.name == "head" or one.name == "tail" and not one.loose:
            self.rods.pop("frame_" + one.name).remove()
        for x in self.people:
            if random.random() < 0.5:
                x.hop(6)
        if one.name in MIDDLE and not one.loose:
            yield 0.12
            one.actor.picture, one.actor.joint = one.name + "_on", MIDDLE[one.name]
            one.actor.flash("#fff2c8")
            for bead in one.beads:
                bead.remove()
            one.beads = []
        if one.name in SEAM and one.name in self.body:
            points = SEAM[one.name]
            hot = Line([], "#fff6da", 3, layer="screen")
            n = 0
            glow = Actor("w3_glow", -300, 0, joint="middle", layer="screen", tint="#ffd9a0", scale=0.34, alpha=0.8, shines=40)
            while n < len(points):
                n = min(len(points), n + max(1, len(points) // 30))
                hot.points = [self.out(one.name, *p)[:2] for p in points[:n]]
                glow.x, glow.y = hot.points[-1]
                if random.random() < 0.4:
                    self.spark(glow.x, glow.y, random.uniform(-50, 50), random.uniform(-70, 10))
                yield
            glow.remove()
            if one.name not in self.body:
                hot.remove()
                return
            box = BOX[one.name + "_on"]
            one.actor.picture = "w3_%s_on" % one.name
            one.actor.joint = (jx_of(one.name) - box[0], JOINT[one.name][1] - box[1])
            for color in ("#ffd884", "#ff9a3a", "#d8501e"):
                hot.color = color
                hot.points = [self.out(one.name, *p)[:2] for p in points]
                yield 0.12
            hot.remove()
            for bead in one.beads:
                bead.remove()

    def on(self, name):
        return next((q.actor for q in self.on_her if q.name == name), None)

    def talk(self, who, text, seconds=None):
        """somebody along the edge says something, but never two at the same time"""
        if self.quiet or any(one.bubble for one in self.people):
            return False
        self.people[who].say(text, seconds or 1 + 0.36 * len(text.split()))
        return True

    def rattles(self, hit=False):
        """what everybody gave away for her does something when she moves"""
        bell, horn, toaster = self.on("w3_bell"), self.on("w3_horn"), self.on("w3_toaster")
        if bell:
            self.sound("door_bell")
            bell.wiggle()
        if horn and hit:
            self.sound("car_horn")
            horn.pop(1.2)
        if toaster:
            self.run(self.toasts(toaster))

    def toasts(self, toaster):
        t = Actor("bread", toaster.x, 296, z=296 - toaster.y + 10, shadow=False, scale=0.7)
        yield t.toss(t.x + random.choice((-50, 60)), 296, 0.8, 60, 0)
        yield 0.4
        t.remove()

    def lets_go(self, chain):
        y = chain.z
        yield chain.glide(chain.x + random.uniform(-14, 14), chain.y - 330, 0.42)
        chain.remove()

    # ---- the panther --------------------------------------------------------------------------------------

    def her(self, dt):
        """she breathes, looks after the flame, lifts her paw, and then it comes"""
        bx, by = JOINT["base"]
        self.shiver = max(0, self.shiver - dt)
        self.purrs = max(0, self.purrs - dt)
        self.wag += dt * (2.2 + 9 * max(0, self.want - 0.4) + (3 if self.purrs else 0))
        shake = math.sin(self.t * 70) * self.shiver * 9 + (math.sin(self.t * 80) * 0.9 if self.purrs else 0)
        hunts = self.awake and self.hands
        ready = clamp((self.want - 0.5) / 0.5, 0, 1) if hunts else 0
        shake += math.sin(self.t * 34) * 2.2 * ready
        self.base.x, self.base.y = LEFT + bx + self.dx + shake, TOP + by + self.dy
        self.base.angle = self.roll
        self.shade.alpha = 0.32 if self.burning else 0
        if self.burning:
            self.shade.x, self.shade.y, self.shade.angle = self.base.x + clamp((self.base.x - self.fx) * 0.2, -16, 16), self.base.y - 0.1, self.roll
            self.shade.z = clamp((self.fy - 170) * 0.1, -8, 8) - 0.1
        body = self.body
        if "tail" in self.fixed:
            body["tail"].angle = quarter(104 * clamp(self.roll / -118, 0, 1) + math.sin(self.wag) * (7 if self.awake else 0))
        head = body["head"]
        if self.awake:
            lx, ly = turned(self.fx - self.base.x, self.fy - self.base.y, -self.roll)
            to = clamp((lx + bx - 178) * 0.17, -16, 16) * (1 if self.burning else 0.35) if hunts else 0
            to += self.nod - (12 if self.lies else 0)
            self.looks_to += (to - self.looks_to) * min(1, dt * 7)
            head.angle = quarter(self.looks_to)
            self.show_eyes(dt, ready)
        if hunts:
            self.hunt(dt, ready)
        else:
            self.want = 0
        for i, n in enumerate(("leg_l", "leg_r")):
            if n in self.fixed:
                way = -1 if self.fx > self.base.x + 40 or self.lies else 1
                up = 30 * ready * way if i == 0 and self.paw_at is None else 0
                body[n].angle = self.legs[i] + up + (math.sin(self.t * 2.4 + i * 2) * 7 if self.lies else 0)

    def show_eyes(self, dt, ready):
        self.blink -= dt
        self.look_for = max(0, self.look_for - dt)
        if self.look_for <= 0:
            self.look_now = "eyes_big" if ready > 0 else "eyes"
            if self.blink < 0:
                self.look_now = "eyes_shut"
                if self.blink < -0.13:
                    self.blink = random.uniform(1.8, 4)
        self.eyes.picture = self.look_now
        lit = 0 if self.look_now in ("eyes_shut", "eyes_happy") else 1
        for one, spot in zip(self.gleam, ((177, 67), (217, 67))):
            one.x, one.y = self.out("head", *spot)[:2]
            one.alpha = lit * (0.3 + 0.3 * ready)
            one.shines = 30 * lit

    def looks(self, picture, seconds):
        self.look_now, self.look_for = picture, seconds

    def hunt(self, dt, ready):
        """light makes her want it more and more, and in the end her paw comes, right to where the flame is"""
        gone = ROUND - (self.clock or 0)
        self.wants = WANTS[0] + (WANTS[1] - WANTS[0]) * clamp((gone - 25) / 45, 0, 1) + 0.3 * self.lost_rounds
        if self.lies:
            self.wants *= 0.85
        if self.paw_at is None:
            if self.back_in > 0:
                self.back_in -= dt
                return
            self.want = max(0, self.want + (dt / self.wants if self.burning else -dt / FORGETS))
            if self.want >= 1:
                self.paw_at = 0
                self.struck = 0
                self.sound("whoosh")
                self.body["leg_l"].alpha = 0
                self.paw.alpha = 1
                self.paw_from = self.out("base", 169, 226)[:2]
        if self.paw_at is not None:
            if not self.struck:
                self.paw_at += dt / STRIKES
                self.paw_to = self.fx, self.fy
                if self.paw_at >= 1:
                    self.struck = 0.001
                    self.want = 0
                    if self.burning:
                        self.catch()
                    else:
                        self.clonk()
            else:
                self.struck += dt
                if self.struck > 0.24:
                    self.paw_at -= dt / 0.24
                if self.paw_at <= 0:
                    self.paw_at = None
                    self.back_in = 0.12
                    self.body["leg_l"].alpha = 1
                    self.paw.alpha = 0
                    self.paw.x = -300
                    for one in self.coil:
                        one.points = []
                    return
            k = clamp(self.paw_at, 0, 1)
            k = k * k * (3 - 2 * k)
            sx, sy, _ = self.out("base", 150, 146)
            x = self.paw_from[0] + (self.paw_to[0] - self.paw_from[0]) * k
            y = self.paw_from[1] + (self.paw_to[1] - self.paw_from[1]) * k - 26 * math.sin(k * math.pi)
            d = max(1, far(x - sx, y - sy))
            ux, uy = (x - sx) / d, (y - sy) / d
            jx, jy = x - ux * 80, y - uy * 80
            self.paw.x, self.paw.z = jx, self.paw.y - jy
            self.paw.angle = math.atan2(uy, ux) * 180 / math.pi - 77
            if d > 88:
                n = 9
                points = [(sx + (jx - sx) * i / n + (0 if i in (0, n) else uy * (5 if i % 2 else -5)), sy + (jy - sy) * i / n - (0 if i in (0, n) else ux * (5 if i % 2 else -5))) for i in range(n + 1)]
            else:
                points = []
            for one in self.coil:
                one.points = points

    def catch(self):
        """BONG. He flies on his chain across the picture and back"""
        self.caught += 1
        self.dizzy = DIZZY
        self.row = 0
        self.burning = False
        self.sound("metal")
        self.sound("stone")
        self.shake(8, 0.3)
        self.freeze(0.07)
        self.burst("stars", (self.fx, self.fy), 8)
        self.looks("eyes_happy", 1.1)
        self.purrs = 0.9
        way = 1 if self.fx < self.base.x + 30 else -1
        if self.fx < 200 or self.fx > 470:
            way = 1 if self.fx < 320 else -1
        self.flight = [0, self.tx, self.ty, way]
        self.sparkle(self.fx, self.fy, 10)
        open_now = [(p, d) for p in self.hangs for d in p.dots if d.fast]
        # the first times she only costs him time
        if not open_now or self.caught <= FREE + self.lost_rounds:
            self.float("Let go sooner", (self.fx, self.fy - 10), "bad")
        else:
            p, d = open_now[-1]
            d.fast, d.hot, d.warm = False, 0, 0
            self.light(d)
            if p.beads:
                p.beads.pop().remove()
            self.score = max(0, self.score - 1)
            self.float("She knocked a dot off", (d.x, d.y - 10), "bad")
        self.rattles(True)
        self.top_line()

    def clonk(self):
        """the flame was out in time, and all she hits is herself or the floor"""
        self.missed += 1
        self.sound("stone")
        self.shake(3, 0.15)
        self.shiver = 0.2
        self.looks("eyes_slit", 0.7)
        self.puff(self.fx, self.fy, 2)
        self.rattles()

    def puff(self, x, y, n=3):
        self.burst("dust", (x, y), n * 3)

    def one_piece(self):
        """what never moves on her any more becomes one picture, that's a lot less work for the computer"""
        if any(q.loose for q in self.on_her if q.name in ("chest", "neck", "shoulder")):
            return
        box = BOX["body"]
        self.base.picture = "w3_body"
        self.base.joint = (JOINT["base"][0] - box[0], JOINT["base"][1] - box[1])
        self.rods.pop("frame").remove()
        for name in ("chest", "neck", "shoulder"):
            self.body.pop(name).remove()
            self.fixed.discard(name)
        self.on_her = [q for q in self.on_her if q.name not in ("chest", "neck", "shoulder")]

    def wakes(self):
        """the head holds, and she isn't a pile of metal any more"""
        self.hands = False
        self.burning = False
        self.call("She moves")
        yield 0.5
        bx = BOX["eyes"]
        jx, jy = JOINT["head"]
        self.one_piece()
        self.eyes = Actor("eyes_shut", -300, 0, joint=(0, 0), shadow=False)
        self.mouth = Actor("w3_yawn", -300, 0, joint=(0, 0), shadow=False, alpha=0)
        self.gleam = [Actor("w3_glow", -300, 0, joint="middle", layer="screen", tint="#5ff0c8", alpha=0, scale=0.42) for i in range(2)]
        self.body["head"].attach(self.eyes, bx[0] - jx, bx[1] - jy)
        my = BOX["yawn"]
        self.body["head"].attach(self.mouth, my[0] - jx, my[1] - jy)
        self.awake = True
        self.looks("eyes_shut", 0.35)
        yield 0.35
        self.looks("eyes_slit", 0.3)
        yield 0.3
        self.looks("eyes_big", 1.4)
        self.cheer(self.people, 1)
        self.purrs = 2.4
        self.sound("purr")
        self.nod = -10 if self.tx < 320 else 10
        yield 0.5
        self.bring("ear_l")
        yield 0.4
        self.nod = 0
        self.hands = True
        self.top_line()

    def turn_over(self, down):
        """she falls on her back, all four paws in the air, or rolls up again"""
        self.stirs = True
        self.want = 0
        if down:
            self.mouth.alpha = 1
            self.looks("eyes_shut", 0.6)
            self.nod = -12
            self.sound("purr")
            yield 0.55
            self.mouth.alpha = 0
            self.nod = 0
        a = (0, 0, 0, 0, 0)
        b = (-118, 126, -88, -34, -14)
        if not down:
            a, b = b, a
        n = 30 if down else 26
        self.lies = down
        self.top_line()
        for i in range(n + 1):
            k = i / n
            k = k * k if down else 1 - (1 - k) * (1 - k)
            up = 34 * math.sin(math.pi * i / n)
            self.roll, self.dx, dy, self.legs[0], self.legs[1] = [p + (q - p) * k for p, q in zip(a, b)]
            self.dy = dy - up * (0.4 if down else 1)
            yield
        self.thud()
        for deg in (7, -4, 2, 0):
            self.roll = b[0] + deg
            yield 0.05
        self.stirs = None

    def thud(self):
        self.shake(9, 0.4)
        self.sound("parts")
        self.shiver = 0.4
        for x in (self.base.x - 90, self.base.x - 20, self.base.x + 50):
            self.burst("dust", (x, 288), 5)
        for one in self.people:
            one.hop(14, 0.35)
        for f in self.flakes:
            f[2] = random.uniform(-10, 70)
            f[1] = random.uniform(-1.3, 1.3)

    def him(self, dt):
        """Thor hangs next to the flame, on the side away from her, and swings after it"""
        middle = 320 if self.lies else 366 if self.fy < 178 or self.stage_now == "collar" else 328
        if self.fx < middle - 12:
            self.side = 1
        elif self.fx > middle + 12:
            self.side = -1
        sx, sy = self.fx - 64 * self.side, clamp(self.fy - 16, 76, 246)
        if self.lands:
            # the crane has put him down next to her
            self.side = -1
            sx, sy = 548 + (12 if self.bumped else 0), 262
            self.torch.alpha = max(0, self.torch.alpha - dt * 3)
            self.rope_up = min(400, self.rope_up + (260 * dt if abs(self.ty - sy) < 3 else 0))
        if self.flight:
            self.flight[0] += dt / DIZZY
            k, x0, y0, way = self.flight
            sx = x0 + way * 300 * math.sin(math.pi * min(1, k * 1.05))
            sy = y0 - 50 * math.sin(math.pi * k)
            self.tx, self.ty = clamp(sx, -40, 680), sy
            self.vx = way * 300 * math.cos(math.pi * k)
            if k >= 1:
                self.flight = None
                self.vx = 0
        self.vx += ((sx - self.tx) * 60 - self.vx * 9) * dt
        self.vy += ((sy - self.ty) * 60 - self.vy * 9) * dt
        self.tx += self.vx * dt
        self.ty += self.vy * dt
        self.crane += (self.tx - self.crane) * min(1, dt * (4 if self.lands else 1.6))
        me = self.welder
        me.flip = self.side < 0
        me.angle = clamp(self.vx * 0.05, -26, 26) + (0 if self.lands else 3 * math.sin(self.t * 1.7)) + (self.flight[0] * 720 * self.flight[3] if self.flight else 0)
        me.x, me.y, me.z = self.tx, 295, 295 - self.ty
        # behind her once he's on his way down, so it never hangs across her face
        deep = 289.5 if self.lands else 294.9
        self.rope.x, self.rope.y, self.rope.z = self.tx, deep, deep - self.ty + self.rope_up
        self.rope.angle = math.atan2(self.crane - self.tx, self.ty + 60) * 180 / math.pi
        # the flame itself sits on the dot when it's near one
        tip = self.tip if self.burning else None
        x, y = (tip.x, tip.y) if tip else (self.fx, self.fy)
        # his paw holds the torch, and the torch points at the flame
        hx, hy = turned((60 - HOOK[0]) * self.side, 42 - HOOK[1], me.angle)
        aim = math.atan2(y - self.ty - hy, x - self.tx - hx) * 180 / math.pi
        turn = aim + 22 - me.angle if self.side > 0 else me.angle - aim - 158
        self.torch.angle = (turn + 180) % 360 - 180
        if self.mask:
            up = 0 if self.burning or self.dizzy > 0 or self.lands else -78
            self.mask.angle += (up - self.mask.angle) * min(1, dt * 16)
        on = self.burning
        self.lamp.x, self.lamp.y = self.core.x, self.core.y = x, y
        self.lamp.shines = random.uniform(108, 128) if on else 62
        self.lamp.alpha = random.uniform(0.3, 0.42) if on else 0.12
        self.core.alpha = 1 if on else 0.55
        self.core.scale = random.uniform(0.55, 0.85) if on else 0.26
        self.core.angle = random.uniform(0, 360) if on else 0
        self.core.tint = "#e8f8ff" if on else "#7fd0ff"
        white = on and tip and tip.hot >= WHITE
        self.rays.alpha = 1 if white else 0
        if white:
            self.rays.x, self.rays.y = x, y
            self.rays.angle = int(self.t * 24) * 75 % 360
            self.rays.scale = 0.9
        heat = tip.hot / WHITE if tip else 0
        self.halo.alpha = 0.75 if heat > 0 else 0
        if heat > 0:
            self.halo.x, self.halo.y = x, y
            self.halo.tint = "#ffffff" if heat >= 1 else HEAT[min(3, int(heat * 4))]
            self.halo.scale = 0.2 + 0.24 * min(1.2, heat)

    # ---- small things ----------------------------------------------------------------------------------------

    def spark(self, x, y, vx, vy):
        one = self.bits[self.next_bit]
        self.next_bit = (self.next_bit + 1) % len(self.bits)
        one[0].x, one[0].y, one[0].alpha = x, y, 1
        one[1], one[2], one[3], one[4] = vx, vy, random.uniform(0.6, 1.2), 0
        one[5] = random.uniform(286, 298)

    def sparkle(self, x, y, n):
        for i in range(n):
            a = random.uniform(0, 6.28)
            v = random.uniform(50, 150)
            self.spark(x, y, math.cos(a) * v, math.sin(a) * v - 60)

    def flash_at(self, x, y):
        self.run(self.flashes(x, y))

    def flashes(self, x, y):
        big = Actor("w3_glow", x, y, joint="middle", layer="screen", scale=0.3, alpha=0.95)
        for k in range(9):
            big.scale += 0.07
            big.alpha = max(0, big.alpha - 0.1)
            yield
        big.remove()

    def small(self, dt):
        if self.burning:
            self.next_spark -= dt
            if self.next_spark <= 0:
                self.next_spark = 0.07
                self.spark(self.core.x, self.core.y, random.uniform(-60, 60), random.uniform(-90, 0))
        # what's only there to be pretty takes turns, because everything that moves costs time in every picture
        self.turn = (self.turn + 1) % 6
        half, long = self.turn % 2, dt * 2
        for one in self.bits[half::2]:
            if one[3] <= 0:
                continue
            one[3] -= long
            one[2] += 420 * long
            a = one[0]
            a.x += one[1] * long
            a.y += one[2] * long
            if a.y > one[5]:
                a.y = one[5]
                one[1] *= 0.6
                one[2] *= -0.38
                one[4] += 1
                if one[4] > 2:
                    one[3] = 0
            a.alpha = 0 if one[3] <= 0 else min(1, one[3] * 3)
        for f in self.flakes[half::2]:
            f[2] += f[3] * long * (1 + self.wind)
            if f[2] > 290:
                f[1], f[2] = random.uniform(-1, 1), -6
            f[0].x = 330 + f[1] * (66 + f[2] * 0.17) + 5 * math.sin(self.t + f[4]) - self.wind * f[2] * 0.4
            f[0].y = f[2]
        if self.turn % 3 == 0:
            self.coals.alpha = 0.26 + 0.07 * math.sin(self.t * 2.1) + 0.04 * math.sin(self.t * 5.3) + self.wind * 0.2
        for chain, wide in self.hooks if self.turn % 3 == 1 else ():
            chain.angle = wide * math.sin(self.t * 1.1 + chain.x) + self.wind * 5
        for one in self.embers[half::2]:
            one[1] += long
            k = one[1] / 2.2
            if k > 1:
                one[1], k = 0, 0
                one[0].x = random.uniform(70, 94)
            one[0].x += (8 * math.sin(self.t * 5 + one[0].x) + self.wind * 40) * long
            one[0].y, one[0].alpha = 206 - 96 * k, 1 - k
        d = self.drip
        d.y += (60 + (d.y - 70) * 3) * dt
        if d.y > 281:
            d.y = 70 - random.uniform(20, 120)
        # the shed's cat runs after the bright spot on the floor
        cat = self.cat
        to = clamp(self.core.x, 180, 460)
        if self.burning and abs(to - cat.x) > 10 or cat.z > 0:
            way = 1 if to > cat.x else -1
            cat.picture = "cat-right" if way > 0 else "cat-left"
            cat.x += way * 74 * dt
            cat.z = abs(math.sin(self.t * 11)) * 4 if self.burning and abs(to - cat.x) > 10 else 0
        elif cat.picture != "cat":
            cat.picture = "cat"
        for one in self.people:
            away = "north" if self.burning else ("east" if one.x < 320 else "west")
            if one.face != away:
                one.face = away

    def top_line(self):
        if self.stage_now == "end":
            return
        if self.stage_now == "first":
            self.told = None
            self.call("Hold the flame on the dot" if not self.score else "Now the next dot")
        elif self.stage_now == "collar":
            self.call("Weld the round collar under her chin")
        elif self.awake:
            self.call("Let go when she lifts her paw")
        else:
            self.call("Let go when the dot is white")

    def demo(self):
        """the first three dots, and the leg is on"""
        self.quiet = True
        yield 1.2
        for key, long in (("right", 0.3), ("down", 0.4), ("up", 0.45)):
            yield self.hold(key, long)
            yield 0.15
            yield self.hold("space", 0.8)
            yield 0.35
        yield 1.7

    # ---- the story ----------------------------------------------------------------------------------------------

    def gone_by(self):
        return ROUND - self.clock if self.clock is not None else 0

    def room(self, n):
        """there's room for another piece on the crane"""
        return len(self.hangs) < n and not self.stirs or not self.awake and self.gone_by() >= LAST

    def play(self):
        self.told = None
        first = self.bring("leg_l", still=True)
        self.top_line()
        # it only goes on when he has done it once
        yield self.until(lambda: self.score, 26)
        yield self.until(lambda: first.done, 16)
        self.stage_now = "plates"
        for d in first.dots:
            if not d.shown and not d.fast:
                self.light(d)
        self.clock = ROUND
        self.top_line()
        self.run(self.breeze())
        self.run(self.timetable())
        for name in ("leg_r", "chest", "shoulder", "neck", "tail", "head"):
            most = 1 if name == "head" else 2
            yield self.until(lambda: self.room(most))
            if self.gone_by() >= LAST:
                break
            self.bring(name)
            yield 2.2 if name != "tail" else 0.4
        yield self.until(lambda: not self.hangs or self.gone_by() >= LAST)
        yield from self.drops_all()
        yield from self.wakes()
        self.bring("ear_r")
        yield 0.7
        self.next_thing = self.next_tickle = 0
        while self.clock and self.clock > 3:
            yield self.until(lambda: self.room(2))
            if self.stage_now == "collar" and self.hangs:
                yield 0.1
                continue
            if not self.hands or not self.clock:
                yield 0.1
                continue
            if self.lies:
                thing = TICKLES[self.next_tickle % len(TICKLES)]
                self.next_tickle += 1
            else:
                thing = THINGS[self.next_thing % len(THINGS)]
                self.next_thing += 1
            if self.next_thing <= len(THINGS) and self.next_tickle <= len(TICKLES):
                self.bring_thing(thing)
            yield 1.5

    def drops_all(self):
        """the crane has had enough and lets go of whatever is missing on her"""
        left = [n for n in PLATES[:7] if not any(q.name == n for q in self.on_her)]
        for name in ("leg_l", "leg_r", "chest", "shoulder", "neck", "tail", "head"):
            if name not in left:
                continue
            one = next((q for q in self.hangs if q.name == name), None) or self.bring(name)
            for d in one.dots:
                if d.shown:
                    d.shown.remove()
                    d.shown = None
            one.loose = True
            self.run(self.clang(one))
            yield 0.22

    def breeze(self):
        """from second 12 on the wind comes in through the hole"""
        yield 12
        while self.clock is not None:
            for i in range(20):
                self.wind = i / 20
                yield 0.02
            yield 1.2
            for i in range(20):
                self.wind = 1 - i / 20
                yield 0.02
            self.wind = 0
            yield 3.4

    def timetable(self):
        """what comes by the clock, no matter how far he is"""
        yield self.until(lambda: self.gone_by() >= BELLY[0] and self.awake)
        self.float("Watch out!", (self.people[2].x - 10, 214), "plain")
        yield from self.turn_over(True)
        yield self.until(lambda: self.gone_by() >= BELLY[1])
        yield from self.turn_over(False)
        yield self.until(lambda: self.gone_by() >= COLLAR)
        for one in list(self.hangs):
            self.run(self.takes_back(one))
        self.stage_now = "collar"
        self.top_line()
        rim = self.bring_thing(RIM)
        yield self.until(lambda: rim.done)
        if self.stage_now == "end":
            return
        yield 0.5
        self.looks("eyes_happy", 2)
        self.purrs = 2
        self.sound("purr")
        self.cheer(self.people, 1.2)
        self.burst("hearts", self.out("head", 190, 60)[:2], 6)
        self.stage_now = "after"
        self.top_line()

    def takes_back(self, one):
        """a piece goes up again with the crane"""
        if one not in self.hangs:
            return
        self.hangs.remove(one)
        for d in one.dots:
            if d.shown:
                d.shown.remove()
                d.shown = None
        self.run(self.lets_go(one.chain))
        yield one.actor.glide(one.actor.x, one.actor.y - 330, 0.42)
        for bead in one.beads:
            bead.remove()
        if one.name in PLATES:
            one.actor.alpha = 0
            one.actor.x = -300
        else:
            one.actor.remove()

    # ---- the end -------------------------------------------------------------------------------------------------

    def time_up(self):
        self.clock = None
        self.hands = False
        self.burning = False
        self.run(self.ending())

    def ending(self):
        self.stage_now = "end"
        self.wind = 0
        self.call("Now let's see what holds")
        if self.paw_at is not None:
            yield self.until(lambda: self.paw_at is None, 1)
        for one in list(self.hangs):
            for d in one.dots:
                if d.shown:
                    d.shown.remove()
                    d.shown = None
            if any(d.fast for d in one.dots):
                one.loose = True
                self.run(self.clang(one))
            else:
                self.run(self.takes_back(one))
        # the crane puts him down, and the judge knocks on her
        self.lands = True
        judge = self.people[2]
        judge.z = 0
        hammer = Actor("w3_hammer", joint=(8, 18), shadow=False)
        judge.attach(hammer, -13, -26)
        yield judge.go_to(452, 298)
        judge.face = "west"
        yield 0.15
        yield hammer.turn(50, 0.25)
        yield hammer.turn(-70, 0.09)
        self.sound("metal")
        self.shiver = 0.8
        self.shake(3, 0.3)
        self.flash_at(430, 262)
        self.looks("eyes_big", 0.9)
        hammer.turn(0, 0.3)
        yield 0.7
        judge.go_to(606, 299)
        yield 0.35
        yield from self.shakes_off()
        yield 0.35
        # what holds lights up, one after the other
        holds = [q for q in self.on_her if not q.loose]
        self.call("1 dot holds" if self.score == 1 else "%d dots hold" % self.score)
        if self.base.picture == "w3_body":
            self.base.flash("#fff2c8")
        for one in holds[:16]:
            one.actor.flash("#fff2c8")
            yield 0.08
        yield 0.35
        yield from self.snow_falls()
        yield from self.says_thanks()
        yield 1.6
        self.finish(*self.how_it_went())

    def how_it_went(self):
        n = self.score
        things = len([q for q in self.on_her if not q.loose and q.name not in PLATES])
        if n == 0:
            return "She's still loose", "No dot holds yet."
        one = "1 dot holds." if n == 1 else "%d dots hold." % n
        two = "She's wearing 1 thing from school." if things == 1 else "She's wearing %d things from school." % things
        return ("She purrs", one, two) if things else ("She purrs", one)

    def snow_falls(self):
        """the snow on the roof slides through the hole, right onto her head"""
        caps = []
        for i, (px, py) in enumerate(((148, 34), (176, 24), (204, 32))):
            x, y, _ = self.out("head", px, py)
            cap = Actor("w3_cap", x, 291.5, z=291.5 + 30 + i * 9, shadow=False)
            caps.append((cap, y))
        self.sound("sand")
        for i in range(13):
            for cap, y in caps:
                cap.z = max(291.5 - y - 8, cap.z - 4 - i * 2.4)
            yield
        self.shake(5, 0.25)
        self.nod = 9
        self.looks("eyes_shut", 1.1)
        x, y, _ = self.out("head", 178, 40)
        for i in range(4):
            self.burst("dust", (x + random.uniform(-40, 40), y), 5)
        yield 0.75
        # and she sneezes
        self.nod = -14
        self.mouth.alpha = 1
        yield 0.4
        self.nod = 14
        self.sound("blow")
        self.shake(6, 0.3)
        for cap, y in caps:
            self.run(self.blows_off(cap))
        x, y, _ = self.out("head", 206, 100)
        for i in range(12):
            self.spark(x, y, random.uniform(80, 260), random.uniform(-80, 40))
        for px in (133, 226):
            ex, ey, _ = self.out("head", px, 26)
            self.burst("smoke", (ex, ey), 4)
        for one in self.people[2:]:
            one.hop(12)
        yield 0.25
        self.mouth.alpha = 0
        self.nod = 0
        self.looks("eyes_big", 0.6)
        yield 0.45

    def blows_off(self, cap):
        cap.turn(random.uniform(-90, 160), 0.5)
        yield cap.toss(cap.x + random.uniform(70, 190), 297, 0.55, 40, 0)
        self.burst("dust", (cap.x, 294), 5)
        cap.remove()

    def says_thanks(self):
        """two hops over to him, and she bumps her head against his, like cats do. The mask flies off"""
        for k in range(2):
            x = self.dx
            for i in range(15):
                self.dx = x + 33 * i / 14
                self.dy = -26 * math.sin(math.pi * i / 14)
                self.legs = [-20 * math.sin(math.pi * i / 14), -26 * math.sin(math.pi * i / 14)]
                yield
            self.shake(4, 0.2)
            self.sound("parts")
            self.rattles()
            yield 0.12
        self.looks("eyes_happy", 9)
        n = 26
        for i in range(n + 1):
            k = i / n
            k = k * k * (3 - 2 * k)
            self.roll, self.nod, self.legs = 23 * k, 19 * k, [-38 * k, -42 * k]
            yield
        self.sound("cork_pop")
        self.bumped = True
        mask = self.welder.drop(self.mask)[0]
        self.mask = None
        mask.y, mask.z = 297, 297 - mask.y
        mask.turn(540, 0.8)
        mask.toss(612, 297, 0.8, 70, 0)
        self.purrs = 9
        self.sound("purr")
        self.burst("hearts", (self.tx, self.ty - 40), 8)
        self.cheer(self.people, 1.6)
        for i in range(3):
            self.nod = 12
            yield 0.24
            self.nod = 20
            yield 0.24

    def shakes_off(self):
        """like a wet dog, and whatever doesn't hold flies away"""
        flies = [q for q in self.on_her if q.loose and q.name not in ("leg_l", "leg_r", "head")]
        self.shake(5, 1.6)
        self.sound("parts")
        for i in range(46):
            k = i / 45
            self.roll = 8 * math.sin(i * 0.95) * math.sin(math.pi * k)
            self.nod = -16 * math.sin(i * 0.95 + 0.8) * math.sin(math.pi * k)
            if i % 6 == 0 and flies:
                self.run(self.falls_off(flies.pop(0)))
            yield
            yield
        self.roll = self.nod = 0

    def falls_off(self, one):
        if one not in self.on_her:
            return
        self.on_her.remove(one)
        self.fixed.discard(one.name)
        actor = one.actor
        actor._whole.drop(actor)
        for bead in one.beads:
            bead.remove()
        x = random.uniform(96, 236)
        actor.y, actor.z = 293, 293 - actor.y
        self.sound("metal")
        actor.turn(random.choice((-1, 1)) * random.uniform(200, 420), 0.7)
        yield actor.toss(x, random.uniform(288, 296), 0.7, 90, 8)
        self.burst("dust", (x, 292), 4)
        self.sound("metal")


def jx_of(name):
    return JOINT[name][0]
