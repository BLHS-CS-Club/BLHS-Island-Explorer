"""Year 1. The sail is so big that no brush fits, so he jumps into the paint and is the brush himself."""
import math
import random

from alive import HOW as MIX, Alive
from minigame import Actor, Game, KeyPlate, Line, Words, chance, clamp, people, pictures
from moment import becomes, spray

PAINT = {"yellow": "#eda51f", "blue": "#2f6fc0", "red": "#d8432f", "green": "#4f9e46", "orange": "#e5793a",
         "purple": "#8a55b4", "teal": "#1f9c92", "brown": "#7a5236"}
COLORS = "clean yellow blue red green orange purple teal brown".split()
# what comes out when these are on him together
MIXED = {"y": "yellow", "b": "blue", "r": "red", "yb": "green", "yr": "orange", "br": "purple", "ybr": "brown"}
pictures("thor_star.png", 88, 88, ["star_" + c for c in COLORS], whole=True)
pictures("thor_hang.png", 44, 84, ["hang_" + c for c in COLORS], whole=True)
pictures("thor_ball.png", 60, 46, ["ball_" + c for c in COLORS], whole=True)
pictures("toes.png", 96, 100, "toe_mask toe_firs toe_ball toe_notes", whole=True)
pictures("toes_line.png", 96, 100, "line_mask line_firs line_ball line_notes", whole=True)
pictures("stains.png", 16, 14, "stain_0 stain_1 stain_2 stain_3", whole=True)
STRIP = 36
pictures("sail.png", STRIP, 214, ["sail_%d" % n for n in range(12)], whole=True)
FRIENDS = people("boy-teal-sweater girl-curls")

# the sail in the painting: its left and top edge, how wide and how tall
LEFT, TOP, WIDE, TALL = 134, 24, 372, 186
# the ship gets smaller around this spot when it sails away
FAR = 320, 240
SUN = 118, 142                                 # where the ship sails to
DECK = 295                                     # where everybody stands on the pier
LAST = 50                                      # seconds for the four toes
FREE = 24                                      # and for everything that comes alive after that
HO = 1.2                                       # so long he can still pull after they say "Ho!"
# what's missing in the paw, what color it has to be, where it is on the sail and how it's turned
TOES = [("mask", "yellow", 232, 48, -9), ("firs", "green", 298, 99, -26), ("ball", "orange", 140, 48, 9), ("notes", "purple", 74, 99, 26)]
# which buckets a color takes, in the order that's the shortest way
TAKES = {"yellow": ["yellow"], "blue": ["blue"], "red": ["red"], "green": ["yellow", "blue"], "orange": ["red", "yellow"],
         "purple": ["blue", "red"], "teal": ["blue", "yellow", "blue"]}
LOW = 324                                      # the line saying what to do is down on the pier, so nothing on the sail is under it
# what his print covers, seven pixels a letter
PRINT = ["..########..", "..########..", "..########..", "############", "############", "############",
         "...######...", "..######..#.", "..##########", "..#########.", "......##....", "......###..."]


def still_needs(color, has):
    """The buckets he still has to jump into for this color. None when what's on him already can't turn into it."""
    left = TAKES[color][:]
    for one in has:
        if one not in left:
            return None
        left.remove(one)
    return left


def oval(x, y, wide, tall):
    """True inside of an oval around 0, 0."""
    return (x / wide * 2) ** 2 + (y / tall * 2) ** 2 <= 1


def leans(turn):
    """Toes are longer than they're wide, and each one points somewhere else."""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return lambda x, y: oval(x * c - y * s, x * s + y * c, 72, 86)


def paw(x, y):
    """True inside of the big pad."""
    return oval(x, y + 14, 118, 70) or oval(x + 51, y - 16, 72, 60) or oval(x, y - 26, 66, 50) or oval(x - 51, y - 16, 72, 60)


class Part:
    """One part of the paw. It knows what color is on every little piece of it."""

    def __init__(self, name, color, u, v, wide, tall, inside):
        self.name, self.color, self.u, self.v = name, color, u, v
        self.dots = [(x, y) for y in range(-tall // 2 + 5, tall // 2, 10) for x in range(-wide // 2 + 5, wide // 2, 10) if inside(x, y)]
        self.on = [None] * len(self.dots)
        self.hole = None                       # where its biggest hole is, until the next splat
        self.tries = self.paid = 0             # how many splats it took, and the points it gave so far
        self.open = self.done = False
        self.prints = []

    def gets(self, u, v, color, angle, size):
        """Somebody hit the sail at u, v. Says how many pieces that covered."""
        turn, hit = -math.radians(angle), 0
        self.hole = None
        for n, (x, y) in enumerate(self.dots):
            x, y = (self.u + x - u) / size, (self.v + y - v) / size
            across = int((x * math.cos(turn) - y * math.sin(turn) + 42) // 7)
            down = int((x * math.sin(turn) + y * math.cos(turn) + 42) // 7)
            if 0 <= across < 12 and 0 <= down < 12 and PRINT[down][across] == "#":
                hit += 1
                if self.on[n] != self.color:   # what's right already stays right
                    self.on[n] = color
        return hit

    def ready(self):
        """How much of it has the right color, from 0 to 1."""
        return self.on.count(self.color) / len(self.on)

    def bare(self):
        """The middle of the biggest hole in the paint, on the sail."""
        if self.hole:
            return self.hole
        squares = {}                           # how many bare pieces are in every square of 20 by 20
        for (x, y), on in zip(self.dots, self.on):
            if on != self.color:
                here = squares.setdefault((x // 20, y // 20), [0, 0, 0])
                here[0], here[1], here[2] = here[0] + 1, here[1] + x, here[2] + y
        best = 1, 0, 0
        for across, down in squares:
            near = [squares[a, d] for a in (across - 1, across, across + 1) for d in (down - 1, down, down + 1) if (a, d) in squares]
            many = sum([n for n, x, y in near])
            if many > best[0]:
                best = many, sum([x for n, x, y in near]), sum([y for n, x, y in near])
        self.hole = self.u + best[1] / best[0], self.v + best[2] / best[0]
        return self.hole


class Bucket:
    """A bucket of paint on a long rope. It swings when somebody jumps in."""

    def __init__(self, color, x, y):
        self.color, self.x, self.y = color, x, y
        self.home = x
        self.angle = self.push = 0
        self.long = y + 70
        self.wood = Actor("bucket", x, 240, joint="top", shadow=False)
        self.paint = Actor("bucket_paint", x, 240.01, joint="top", shadow=False, tint=PAINT[color])
        self.ropes = Line([], "#6b4a35", 2, layer="floor")
        self.lay()

    def lay(self):
        turn = math.radians(self.angle)
        x, y = self.home + math.sin(turn) * self.long, self.y - (1 - math.cos(turn)) * self.long
        self.x, self.low = x, y
        for part in (self.wood, self.paint):
            part.x, part.z, part.angle = x, part.y - (y - 10), -self.angle * 0.6
        self.ropes.points = [(x - 31, y - 2), (self.home, y - 70), None, (x + 31, y - 2), (self.home, y - 70), None, (self.home, y - 70), (self.home, -30)]

    def leaves(self):
        """Somebody pulls it up."""
        for n in range(50):
            self.y -= n * 0.3
            self.lay()
            yield
        for part in (self.wood, self.paint, self.ropes):
            part.remove()

    def step(self, dt, wind):
        self.push += (wind - self.angle) * 14 * dt - self.push * 1.6 * dt
        self.angle += self.push * dt
        if abs(self.push) + abs(self.angle) > 0.05:
            self.lay()


class Brush(Game):
    title = "You're the brush"
    how = "The sail is too big for a brush, so you're the brush. Jump into the paint, splat on the sail and fill the whole paw. The arrow shows you where to go next."
    controls = [("arrows", "climb, and steer in the air"), ("space", "jump"), ("mouse", "or click where you want to land")]
    arrows_by = "mouse"
    scene = "harbor"
    goals = (280, 520, 640)
    called = "the sail"
    part = "first"                             # first, toes, free, pad, heave and end
    looked = 0                                 # when the arrow was last checked
    moves = ["birds", ("glitter", 62, 214, 100, 116)]
    school = "Art Club meets on {days} from {time} in {where}."
    paints = PAINT
    sounds_like = "atlas"

    def start(self):
        self.hung, self.order = [], 100        # everything that's on the sail, and what's in front of what
        self.wind = self.time_of_wind = 0
        self.lasts = LAST + 8 * min(2, self.lost_rounds)
        self.enough = 0.84 - 0.05 * min(2, self.lost_rounds)     # how much of a circle has to be full
        self.size, self.where = 1, list(FAR)   # how big the ship is, and where
        self.wave = None                       # where the last splat was and how long ago
        self.part = "first"
        self.windy = self.late = False
        self.ship = Actor("stern", FAR[0], 90, joint=(80, 44), layer="floor", shadow=False, z=90 - FAR[1])
        self.pier = Actor("pier", 320, 282, z=-54, shadow=False)
        self.cloth = [self.put_up("sail_%d" % n, n * STRIP + STRIP / 2 - 30, 91) for n in range(12)]
        self.toes = [Part(name, color, u, v, 90, 90, leans(turn)) for name, color, u, v, turn in TOES]
        self.pad = Part("pad", "teal", 186, 138, 180, 104, paw)
        for toe in self.toes:
            toe.line = self.put_up("line_" + toe.name, toe.u, toe.v, alpha=0.55)
            toe.dot = None
        self.pad.line = self.put_up("pad_line", self.pad.u, self.pad.v, alpha=0.4)
        self.pots = [Bucket("yellow", 58, 128)]
        self.artist = Actor("artist", 106, DECK, face="north-east")
        self.friends = [self.artist, Actor(FRIENDS[0], 482, DECK, face="north-west"), Actor(FRIENDS[1], 530, DECK, face="north-west", holds="flag-teal")]
        self.gulls, self.flock = [], []        # who sits up there, and what color the ones have that flew off
        self.alive = {}                        # what came alive so far, one for every color
        # him: where he is, how far away from the sail, and what's on him
        self.x, self.y, self.far = 288, 118, 0
        self.vx = self.vy = self.up = 0
        self.state = "hang"
        self.paint, self.load, self.dips = "clean", 0, []
        self.wants, self.since, self.began = -1, 0, 0
        self.mouse_leads = self.bounced = False
        self.goes = None                       # where he clicked
        self.three = self.off = self.ho = None # when everybody jumps, how far off he was, and when everybody pulls
        self.help = None                       # somebody flies there by himself, whatever he presses
        self.shade = Actor("star_clean", 0, 180, joint="middle", layer="floor", shadow=False, tint="#241022", alpha=0)
        self.rope = Line([], "#8a6a48", 2, layer="floor")
        self.body = Actor("hang_clean", self.x, 250, joint="middle", shadow=False)
        # the low sun, the lanterns on the ship and the windows over there. they take over when it gets dark
        for x, y, far in ((88, 140, 150), (578, 178, 40), (598, 136, 40), (516, 176, 30)):
            Actor(None, x, y, shines=far, shadow=False)
        self.lamps = [Actor(None, x, y, shines=far, shadow=False) for x, y, far in ((278, 262, 46), (362, 262, 46), (320, 252, 40))]
        self.lanterns, self.glow = [], None
        self.painted_ones = self.jump_nr = 0
        # what he has to do next: where, with which key, and how long ago he last got something right
        self.next_spot = self.pointed = self.line = None
        self.needed = []                       # the colors of all the buckets that help him now
        self.guided = False
        self.presses = 0
        self.went_well, self.well_at = 0, 0
        self.tip = KeyPlate(None, "", self.body)
        self.tip.HIGH = 48                     # further down than the clock
        self.show()

    def call(self, text=None, sub=None, seconds=None):
        if (text, sub) != self.line:
            self.line = text, sub
            Game.call(self, text, sub, seconds, LOW)

    # ---- what comes next

    def has(self):
        return self.dips if self.load else []

    def next_color(self):
        """The color he's working on, and the buckets it still takes."""
        if self.part in ("first", "toes"):
            parts = self.parts()
            if not parts:
                return None, []
            color = parts[0].color
            left = still_needs(color, self.has())
            return color, TAKES[color] if left is None else left
        best = None, []
        for color in TAKES:
            left = still_needs(color, self.has()) if color not in self.alive else None
            if left is not None and (best[0] is None or len(left) < len(best[1])):
                best = color, left
        return best

    def guide(self):
        """The arrow, the line and the key over his head always say the one next thing."""
        if not self.guided:
            return
        color, left = self.next_color()
        self.needed = left
        pot = [pot for pot in self.pots if left and pot.color == left[0]]
        parts = self.parts()
        spot = thing = None
        mouse = self.mouse_leads
        if pot:
            thing, spot = pot[0].wood, (pot[0].x, pot[0].low)
            line = ("Now into the %s bucket" if self.has() and len(left) < len(TAKES[color]) else "Jump into the %s bucket") % left[0]
            sub = MIX[color][0].upper() + MIX[color][1:] + " make " + color if len(TAKES[color]) > 1 else "Click on it" if mouse else "Space to jump, arrows to steer"
        elif color and parts and parts[0].color == color:
            thing, spot = parts[0].dot, self.sail_at(*parts[0].bare())
            line = "Fill the rest of the circle" if parts[0].tries else "Splat on the %s circle" % color
            sub = "Click where it's still empty" if mouse and parts[0].tries else "Click on it" if mouse else "Space to jump, arrows to steer"
        elif self.part == "free":
            line, sub = "Splat anywhere on the sail", "Every new color comes alive"
        else:
            line = sub = None
        if self.part == "free" and pot and len(TAKES[color]) == 1:
            sub = "Every new color comes alive"
        elif self.part == "free" and pot and self.how_many() == self.had:
            sub = "Then splat anywhere, and the new color comes alive"   # until he has done it once
        self.next_spot = spot
        if thing is not self.pointed:
            self.pointed = thing
            self.point(thing)
        if line:
            self.call(line, sub)
        # after a few good ones he knows the keys, and they come back when nothing works for a while
        if mouse or self.went_well > 7 and self.time - self.well_at < 5:
            return self.tip.show()
        if self.state == "hang":
            self.tip.show("space", "Jump")
        elif self.state == "air" and spot and not self.help:
            dx, dy = spot[0] - self.x, spot[1] - self.y
            if abs(dx) > 34:
                self.tip.show("right" if dx > 0 else "left", "Steer")
            elif abs(dy) > 34:
                self.tip.show("down" if dy > 0 else "up", "Steer")
            else:
                self.tip.show()
        else:
            self.tip.show()

    def well(self):
        self.went_well, self.well_at = self.went_well + 1, self.time

    # ---- the sail and what's on it

    def put_up(self, picture, u, v, size=1, **more):
        """Fixes a picture to the sail, over everything that's there already."""
        self.order += 0.01
        thing = Actor(picture, 0, self.order, joint="middle", layer="floor", shadow=False, **more)
        thing.spot = [u, v, size]
        self.hung.append(thing)
        self.lay(thing)
        return thing

    def take_off(self, thing):
        if thing in self.hung:
            self.hung.remove(thing)
        thing.remove()

    def lay(self, thing):
        """Puts it where its spot on the sail is right now."""
        u, v, size = thing.spot
        if self.wave:
            at, since = self.wave
            off = abs(u - at)
            v += 5 * math.exp(-since * 4 - off / 170) * math.sin(since * 26 - off / 16) * min(1, since * 12)
        thing.x = self.where[0] + (LEFT + u + self.wind - FAR[0]) * self.size
        thing.z = thing.y - self.where[1] - (TOP + v - FAR[1]) * self.size
        thing.scale = size * self.size

    def bigger(self, thing, size):
        """For becomes(): a picture on the sail swells up where it hangs."""
        def grow(k):
            thing.spot[2] = size * k
            self.lay(thing)
        return grow

    def blow(self, dt):
        """The wind pushes the sail and the buckets, and a splat goes through the cloth like a wave."""
        was = self.wind
        bob = FAR[1] + round(1.4 * math.sin(self.time * 1.2)) if self.part not in ("heave", "end") else self.where[1]
        rises = bob != self.where[1]
        if rises:
            self.where[1] = bob
            self.ship.z = self.ship.y - bob
        if self.clock:
            self.darkness = 0.2 * (1 - self.clock / self.lasts) if self.part == "toes" else 0.2 + 0.14 * (1 - self.clock / FREE)
        if self.windy:
            self.time_of_wind += dt
            self.wind = 34 * math.sin(self.time_of_wind * 2.1) * min(1, self.time_of_wind / 2)
        elif self.wind:
            self.wind *= 1 - 3 * dt
            if abs(self.wind) < 0.3:
                self.wind = 0
        if self.wave:
            self.wave[1] += dt
            if self.wave[1] > 0.9:
                self.wave = None
        if self.wind != was or self.wave or rises:
            for thing in self.hung:
                self.lay(thing)
        for pot in self.pots:
            pot.step(dt, self.wind * 0.35)
        return self.wind - was

    # ---- him

    def update(self, dt):
        moved = self.blow(dt)
        dx, dy = self.arrows
        if dx or dy:
            self.mouse_leads = False
        elif self.mouse_moved or self.mouse_down:
            self.mouse_leads = True
        if self.state == "hang":
            self.x += moved
            self.steer(dx, dy, 150, 0.06, dt)
            self.x = clamp(self.x, LEFT + self.wind + 22, LEFT + WIDE + self.wind - 22)
            self.y = clamp(self.y, TOP + 34, TOP + TALL - 26)
            if self.part != "pad" and self.time > self.since:
                if self.time - self.wants < 0.25:
                    self.off_he_goes()
                elif self.goes:
                    # a click he made in the air counts too, and when it was too far he jumps once more by himself
                    there = abs(self.goes[0] - self.x) + abs(self.goes[1] - self.y) < 70
                    if self.again and self.mouse_leads and not there and self.time - self.wants < 4:
                        self.again = False
                        self.off_he_goes()
                    else:
                        self.goes = None
        elif self.state == "air":
            self.fly(dx, dy, dt)
        elif self.state == "stick":
            self.x += moved
        if self.load and self.state == "hang" and chance(dt * min(self.load, 5) * 0.9):
            self.run(self.drip())
        self.show()
        if self.time - self.looked > 0.06:     # often enough, and four times less to calculate
            self.looked = self.time
            self.guide()

    def drip(self):
        """The more paint he still has, the more he drips."""
        drop = Actor("drop_white", self.x + random.randint(-12, 12), 251, z=251 - self.y - 40, tint=PAINT[self.paint], joint="middle", shadow=False, scale=0.9)
        for n in range(26):
            drop.z -= 1 + n * 0.4
            yield
        drop.remove()

    def steer(self, dx, dy, speed, slow, dt):
        """Goes where the arrows say or after the mouse, and needs a moment to get going."""
        if self.help:
            dx, dy = self.toward(*self.help())
        elif self.mouse_leads and self.goes and self.state == "air":
            dx, dy = self.toward(*self.goes)   # a click is where he lands, wherever the pointer goes meanwhile
        elif self.mouse_leads and self.mouse and self.mouse != self.dipped:
            dx, dy = self.toward(*self.mouse)
        elif dx and dy:
            dx, dy = dx * 0.707, dy * 0.707
        k = min(1, dt / (0.04 if self.mouse_leads or self.help else slow))
        if dx or dy:
            self.steered = True
        elif self.state == "air" and self.bounced and not self.steered:
            k *= 0.15                          # out of the bucket he flies toward the sail until he presses something
        self.vx += (dx * speed - self.vx) * k
        self.vy += (dy * speed - self.vy) * k
        self.x += self.vx * dt
        self.y += self.vy * dt

    def toward(self, x, y):
        dx, dy = x - self.x, y - self.y
        far = math.sqrt(dx * dx + dy * dy)
        return dx / max(far, 36), dy / max(far, 36)

    def leap(self, up=1.0, bounced=False, floats=False):
        self.floats = floats                   # a jump that's as far as it has to be, and he only steers
        self.presses = 0                       # whoever hammers on the keys in the air gets nothing for this one
        self.state, self.up, self.far, self.bounced = "air", up, 0.01, bounced
        self.began, self.most, self.steered = self.time, 0, False
        self.wants = -1
        self.spin = random.choice([-1, 1])
        self.sound("whoosh" if bounced else "rope")

    def fly(self, dx, dy, dt):
        if self.bounced or self.floats and self.up <= 0:
            pull = 2.6
        elif self.floats:
            pull = 2.3 if self.held("space") else 2.6
        else:
            pull = 2.0 if self.up > 0 and (self.held("space") or self.mouse_down) else 3.4
        self.up -= pull * dt
        self.far += self.up * dt
        self.most = max(self.most, self.far)
        self.steer(dx, dy, 280 if self.mouse_leads or self.help else 255, 0.07, dt)
        self.x, self.y = clamp(self.x, 14, 626), clamp(self.y, 24, 262)
        if LEFT + self.wind - 14 < self.x < LEFT + self.wind + WIDE + 14:
            self.y = min(self.y, TOP + TALL)   # in front of the sail he can't miss it, only on both sides there's water
        if self.up < 0 and not self.help:
            # close to a bucket or to the last bare spot it pulls him in a little
            pot = self.next_pot(135 + 15 * min(2, self.lost_rounds)) or self.pot_near(self.x, self.y, self.pull_of_a_bucket())
            goal = (pot.x, pot.low + 4) if pot else self.sticky()
            if goal:
                k = min(1, dt * (6 if pot or not self.mouse_leads else 4.5))
                self.x += (goal[0] - self.x) * k
                self.y += (goal[1] - self.y) * k
        for gull in self.gulls[:]:
            if not gull.up and abs(gull.x - self.x) < 34 and abs(gull.y - gull.z - self.y) < 40:
                self.run(self.scare(gull))
        if self.far <= 0:
            self.far = 0
            self.help = None
            pot = self.next_pot(66) or self.pot_near(self.x, self.y, min(50, self.pull_of_a_bucket()))
            if pot:
                self.run(self.dive(pot))
            elif self.on_sail(self.x, self.y):
                self.run(self.splat())
            else:
                self.run(self.swim())

    def pot_near(self, x, y, reach):
        for pot in self.pots:
            if abs(pot.x - x) < reach * 0.9 and abs(pot.low + 4 - y) < reach:
                return pot

    def pull_of_a_bucket(self):
        """With the keys it's easy to fall into the wrong one, so it has to be right under him when another one is next."""
        if self.mouse_leads:
            return 66
        return 34 if self.pointed in [pot.wood for pot in self.pots] else 88

    def next_pot(self, reach):
        """With the keys the bucket under the arrow pulls him in from further away, unless he steers away from it.
        The other one the color takes is just as right, so it pulls him in a little too."""
        if self.mouse_leads:
            return
        other = None
        for pot in self.pots:
            far = reach if pot.wood is self.pointed else reach * 0.65 if pot.color in self.needed else 0
            if abs(pot.x - self.x) < far and abs(pot.low - self.y) < far and self.arrows[0] * (pot.x - self.x) >= 0:
                if pot.wood is self.pointed:
                    return pot
                other = pot
        return other

    def on_sail(self, x, y):
        return LEFT + self.wind - 14 < x < LEFT + self.wind + WIDE + 14 and y < TOP + TALL + 8

    def sticky(self):
        """The bare spot in the part he's about to hit, when he has the right color for it."""
        for part in self.parts():
            if part.color == self.paint and self.load:
                u, v = part.bare()
                x, y = self.sail_at(u, v)
                far = 1 if self.mouse_leads else 1.4    # it's harder with the keys, so it pulls him in from further away
                if abs(x - self.x) < 62 * far and abs(y - self.y) < 56 * far:
                    return x, y

    def sail_at(self, u, v):
        """A spot on the sail, the way it's on the screen right now."""
        return LEFT + u + self.wind, TOP + v

    def parts(self):
        """What he can paint right now."""
        return [part for part in self.toes + [self.pad] if part.open and not part.done]

    def show(self):
        """Puts his picture where he is."""
        if self.part in ("heave", "end"):
            return
        body, off = self.body, self.far
        flying = self.state == "air"
        look = "ball_" if flying and self.up > 0.25 else "star_" if flying or self.state == "stick" else "hang_"
        if body.picture != look + self.paint:
            body.picture = look + self.paint
        # he never hides the spot that's still missing
        hole = False
        for part in self.parts() if self.state == "hang" and self.part != "pad" else ():
            if part.tries:
                x, y = self.sail_at(*part.bare())
                hole = hole or abs(x - self.x) < 40 and abs(y - self.y) < 52
        body.alpha += ((0.45 if hole else 1) - body.alpha) * 0.2 if body.alpha else 0
        body.scale = 1 + 1.1 * off
        body.x = self.x
        body.z = body.y - (self.y - 46 * off)
        if look == "ball_":
            body.angle += 13 * self.spin
        elif flying:
            body.angle = clamp(self.vx * 0.06, -16, 16)
        elif self.state == "hang":
            body.angle = clamp(self.vx * 0.05, -9, 9) + 2.5 * math.sin(self.time * 2.4)
        shade = self.shade
        shade.alpha = 0.34 if flying and self.on_sail(self.x, self.y) else 0
        if flying:
            shade.x, shade.z, shade.scale = self.x + 14 * off, shade.y - self.y - 10 * off, 1 - 0.45 * off
        hand = self.y - 46 * off - 34
        self.rope.points = [(self.x * 0.8 + 64, -20), (self.x, max(hand, 4))]

    def press(self, key):
        if key in ("space", "enter"):
            self.asks()

    def click(self, x, y, thing):
        self.mouse_leads = True
        self.goes, self.again = (x, y), True
        self.asks()

    first_pull, dipped, again = False, None, False
    had = 0                                    # so many colors were alive when everything began to come alive

    def asks(self):
        """He wants to jump. When he's still stuck to the sail, it counts a moment later."""
        self.wants = self.time
        self.presses += 1
        if self.part == "pad":
            if self.three and self.off is None and self.state == "hang" and not self.jump_nr and self.time < self.three - 0.35:
                self.float("Wait for three", self.under_him())
            elif self.three and self.off is None and self.state == "hang":
                self.off = self.time - self.three
                self.leap(1.5 if self.jump_nr == 2 else 1.2, True)
        elif self.part == "heave":
            if self.ho and self.first_pull and self.time < self.ho:
                self.float("Wait for Ho", (300, 208))
            elif self.ho and self.pulled is None:
                self.pulled = self.time - self.ho
        elif self.state == "hang":
            self.off_he_goes()

    def off_he_goes(self):
        """With the mouse he jumps just as far as he clicked. With the keys it's far enough for the arrow, and he only steers."""
        if self.mouse_leads and self.goes:
            dx, dy = self.goes[0] - self.x, self.goes[1] - self.y
            self.leap(clamp(0.5 + math.sqrt(dx * dx + dy * dy) / 165, 0.95, 2.1), True)
        elif self.next_spot:
            dx, dy = self.next_spot[0] - self.x, self.next_spot[1] - self.y
            ax, ay = self.arrows
            if ax * dx + ay * dy < 0:
                self.leap()                    # he wants to go somewhere else
            else:
                self.leap(clamp(0.5 + math.sqrt(dx * dx + dy * dy) / 165, 1.3, 1.9), floats=True)
        else:
            self.leap()

    # ---- what happens when he comes down

    def mix(self, color):
        if not self.load:
            self.dips = []
        if self.part == "toes" and self.parts():
            # as long as he learns how to mix, a bucket too many does nothing and a wrong one only starts it over
            needs = TAKES[self.parts()[0].color]
            if color not in needs or [one for one in self.dips if one not in needs]:
                self.dips = []
            elif color in self.dips:
                self.dips.remove(color)
        self.dips.append(color)
        has = "".join([c[0] for c in ("yellow", "blue", "red") if c in self.dips])
        # more blue than yellow is the teal of our school
        self.paint = "teal" if has == "yb" and self.dips.count("blue") > self.dips.count("yellow") else MIXED[has]
        self.load = 4

    def dive(self, pot):
        """Into the bucket, and out again like from a trampoline."""
        self.goes, self.dipped = None, self.mouse  # the pointer is still on the bucket, so it says nothing until it moves
        self.state = "busy"
        self.body.alpha = 0
        color = PAINT[pot.color]
        if self.next_color()[1][:1] == [pot.color]:
            self.well()
        pot.push += clamp(self.vx, -160, 160) * 0.12 + random.choice([-9, 9])
        self.sound("splash")
        crown = Actor("crown_splash", pot.x, 241, z=241 - pot.low + 2, tint=color, scale=0.5, shadow=False)
        crown.grow(1.15, 0.14)
        spray(self, pot.x, pot.low - 6, color, 6)
        self.freeze(0.04)
        self.mix(pot.color)
        yield 0.24
        crown.remove()
        spray(self, pot.x, pot.low - 14, PAINT[self.paint], 6, high=70)
        self.body.alpha = 1
        self.x, self.y = pot.x, pot.low - 6
        self.vx, self.vy = clamp((LEFT + WIDE / 2 - pot.x) * 0.7, -170, 170), 0
        self.leap(1.36, True)
        self.sound("pop")
        self.float("Mud!" if self.paint == "brown" else self.paint[0].upper() + self.paint[1:] + "!", (pot.x, pot.low - 40), "good")
        if self.paint == "brown":
            self.artist.say("That's all three. Now you're mud.", 2)

    def splat(self):
        """Flat against the sail with his arms and legs out."""
        u, v = self.x - LEFT - self.wind, self.y - TOP
        # with the keys he can't jump as far as with a click, so his print is a little bigger
        size, angle = 0.83 + 0.4 * self.most + (0 if self.bounced else 0.14) + 0.07 * min(2, self.lost_rounds), clamp(self.vx * 0.06, -16, 16)
        self.state, self.vx, self.vy = "stick", 0, 0
        self.body.angle = angle
        self.wave = [u, 0]
        self.freeze(0.05)
        self.shake(3, 0.2)
        self.sound("plop" if self.load else "cloth")
        if self.load:
            color = self.paint
            wanted = self.next_color()[0]
            if self.part != "toes" or color == wanted:
                self.load -= 1                 # half of a mixed color stays on him until he has the other half
            mark = self.put_up("thor_print", u, v, size, tint=PAINT[color], angle=angle, alpha=0.96 if self.load else 0.75)
            spray(self, self.x, self.y, PAINT[color], 7, 60)
            # a color that doesn't belong into a circle is just next to it
            hits = [part for part in self.parts() if part.color == color and part.gets(u, v, color, angle, size)]
            for part in hits:
                part.prints.append(mark)
                part.tries += 1
                if part is not self.pad:
                    self.pays(part)
            if not hits:
                if self.part in ("first", "toes") and self.parts():
                    self.how_far_off(color == wanted)
                self.run(self.swims_off(mark, color, self.steered and self.presses < 4))
            if chance(0.25):
                random.choice(self.friends).hop()
            if self.part == "free" and not [one for one in TAKES if one not in self.alive and one != color and still_needs(one, self.dips) is not None]:
                self.load = 0                  # nothing new can come out of this one
        elif self.part in ("toes", "free"):
            self.float("No paint on you", self.under_him())
        yield 0.14
        self.sound("rim")
        for n in range(8):
            self.y += 1.4
            yield
        if not self.load:
            self.paint = "clean"
        self.since = self.time
        self.state = "hang"

    def under_him(self):
        """A word comes up right under his feet, because the key hangs over his head."""
        return self.x, self.y + 72

    def pays(self, part):
        """Every splat on a circle gives points for what it covered, and the last one for being quick about it."""
        self.well()
        ready = min(1, part.ready() / self.enough)
        if self.presses < 4:
            self.score += int(60 * ready) - part.paid
        part.paid = int(60 * ready)
        if ready > 0.93:                       # a few dots nobody can see don't need one more jump
            self.run(self.gets_done(part))
            return
        self.float("%d percent" % (100 * ready) if self.presses < 4 else "Press it only once", self.under_him(), "good" if self.presses < 4 else "bad")
        # the blot goes where the biggest hole is
        self.take_off(part.dot)
        u, v = part.bare()
        part.dot = self.put_up("blot", u, v, 0.42, tint=PAINT[part.color])

    def how_far_off(self, right_color):
        """He didn't hit the circle, or he did and the color isn't ready. A word says which one it was."""
        part = self.parts()[0]
        x, y = self.sail_at(part.u, part.v)
        dx, dy = self.x - x, self.y - y
        if not right_color:
            if abs(dx) < 70 and abs(dy) < 70:
                self.float("Not %s yet" % part.color, self.under_him(), "bad")
            return
        where = ("right" if dx > 0 else "left") if abs(dx) > abs(dy) else "low" if dy > 0 else "high"
        self.float("Too far " + where if where in ("left", "right") else "Too " + where, self.under_him(), "bad")

    def swim(self):
        """Next to everything is only water. It washes him, so sometimes that's just what he needs."""
        self.state = "busy"
        x = clamp(self.x, 30, 610)
        self.body.alpha = 0
        self.sound("splash_big")
        self.burst("drops", (x, 262), 14)
        yield 0.55
        self.paint, self.load = "clean", 0
        wet = Actor("soaked_thor", clamp(x, 190, 450), DECK)
        wet.hop(20)
        self.sound("splash")
        yield 0.25
        wet.wiggle()
        for friend in self.friends:
            friend.hop(5)
        self.burst("drops", (wet.x, wet.y - 40), 16)
        yield 0.45
        self.x, self.y = clamp(wet.x, LEFT + 30, LEFT + WIDE - 30), TOP + TALL - 30
        wet.remove()
        self.body.alpha = 1
        self.vx = self.vy = 0
        self.since = self.time
        self.state = "hang"

    def gets_done(self, part, his=True):
        """THE MOMENT. All the prints pull together, and there's a real painting."""
        part.done = True
        for n in range(9):
            for mark in part.prints:
                mark.spot[0] += (part.u - mark.spot[0]) * 0.16
                mark.spot[1] += (part.v - mark.spot[1]) * 0.16
                mark.spot[2] *= 0.95
                self.lay(mark)
            yield
        for mark in part.prints:
            self.take_off(mark)
        for old in (part.line, part.dot):
            if old:
                self.take_off(old)
        painted = self.put_up("toe_" + part.name if part is not self.pad else "pad", part.u, part.v)
        if his:
            self.painted_ones += 1
            self.goal(self.painted_ones, 5)
        if his and part is not self.pad:
            self.score += clamp(85 - 15 * part.tries, 10, 40) if self.presses < 4 else 0        # three splats are enough
            # the last of his paint went into it
            self.load = 0
            random.choice(self.friends).hop(20)
        yield from becomes(self, painted, PAINT[part.color], self.bigger(painted, 1))

    def swims_off(self, mark, color, aimed=True):
        """If it's next to the line, it comes alive, and it's another animal for every color."""
        yield 0.4
        new = color not in self.alive
        if new:
            self.alive[color] = None
            for n in range(6):
                mark.spot[2] *= 0.84
                self.lay(mark)
                yield
            u, v = clamp(mark.spot[0], 30, 340), clamp(mark.spot[1], 24, 160)
            self.take_off(mark)
            self.alive[color] = Alive(self, color, u, v)
            if color != "brown" and aimed:
                self.score += 20 if self.part == "free" else 10
                self.float("%d of 7 alive" % self.how_many() if self.part == "free" else "Alive!", (u + LEFT + self.wind, v + TOP + 72), "good")
            random.choice(self.friends).hop(20)
            return
        # there's one of these already, so it only runs down and drips off
        for n in range(34):
            mark.spot[1] += 0.2 + n * 0.09
            mark.alpha = 0.9 - n * 0.026
            self.lay(mark)
            yield
        self.take_off(mark)

    def crew_hops(self):
        for n, friend in enumerate(self.friends):
            self.after(n * 0.08, friend.hop, 18)

    def how_many(self):
        """How many colors came alive. Mud doesn't count."""
        return len([color for color in self.alive if color != "brown"])

    # ---- the round

    def play(self):
        self.since = 0
        yield from self.first()
        yield from self.four()
        yield from self.comes_alive()
        yield from self.big_one()
        yield from self.heave()
        yield from self.away()

    def opens(self, part):
        part.open = True
        part.line.alpha = 0.95
        part.dot = self.put_up("blot", part.u, part.v, 0.42, tint=PAINT[part.color], alpha=0.9)

    def first(self):
        """No clock yet, and the first jump can't miss."""
        mask, pot = self.toes[0], self.pots[0]
        self.opens(mask)
        self.call("Jump into the yellow paint", "Space, or click on the bucket")
        self.point(pot.wood)
        self.tip.show("space", "Jump")
        self.help = lambda: (pot.x, pot.low)
        self.state = "ready"
        yield self.until(lambda: self.time - self.wants < 0.2 and self.wants >= 0, 25)
        self.leap(1.36, True)
        yield self.until(lambda: self.load)
        self.point()
        self.tip.show()
        self.call("Now you fly to the circle")
        self.point(mask.dot)
        self.help = lambda: (LEFT + mask.u, TOP + mask.v)
        yield self.until(lambda: self.state == "stick")
        self.guided = True
        yield self.until(lambda: mask.done, 24)
        self.guided = False
        self.nothing_next()
        if not mask.done:
            self.artist.say("I'll help you.")
            yield 0.6
            self.run(self.gets_done(mask, False))
        yield 1

    def nothing_next(self):
        self.next_spot = self.pointed = None
        self.point()
        self.tip.show()

    def four(self):
        """The other three, one after the other. Every one of them takes two buckets."""
        self.part = "toes"
        self.clock = self.lasts
        self.guided = True
        firs, ball, notes = self.toes[1:]
        for toe, color in (firs, "blue"), (ball, "red"), (notes, None):
            if self.late:
                break
            if color:
                self.comes(Bucket(color, *((584, 112) if color == "blue" else (592, 220))))
            if toe is ball:
                self.run(self.two_gulls())
            self.opens(toe)
            if toe is notes and not self.lost_rounds:
                self.after(3, self.gets_windy)
            yield self.until(lambda: toe.done or self.late)

    def gets_windy(self):
        if self.windy or self.part == "pad":
            return
        self.windy = True
        self.sound("sail")
        self.artist.say("Hold on, it's getting windy.")

    def comes_alive(self):
        """Now he can splat wherever he wants, and every color he hasn't mixed yet comes alive."""
        self.had = self.how_many()
        self.part, self.late = "free", False   # a toe that isn't done yet can still be painted
        for color, x, y in ("blue", 584, 112), ("red", 592, 220):
            if color not in [pot.color for pot in self.pots]:
                self.comes(Bucket(color, x, y))
        self.artist.say("Now splat anywhere! Every new color comes alive.", 3)
        if not self.windy and not self.lost_rounds:
            self.after(3, self.gets_windy)
        # the clock waits until he has read it and done it once
        yield self.until(lambda: self.load and self.state == "stick", 12)
        self.clock = FREE
        while not self.late and self.how_many() < 7:
            yield 0.2
        self.clock = None
        self.guided = False
        self.nothing_next()
        if self.how_many() == 7:
            self.call("All seven are alive!")
            self.score += 20
            self.cheer(self.friends)
            self.sound("win")
            yield 1.6

    def comes(self, pot):
        """The next bucket swings in from the side."""
        pot.angle, pot.push = (-50 if pot.x < 320 else 50), 0
        self.pots.append(pot)
        self.sound("rope")

    def two_gulls(self):
        for x in (208, 432):
            gull = Actor("gull-standing", x, 252, z=252 - 17, shadow=False)
            gull.up = False
            self.gulls.append(gull)
            gull.pop()
            yield 1.4

    def scare(self, gull):
        """He flew into it, so now it has his color."""
        if gull not in self.gulls:
            return
        self.gulls.remove(gull)
        gull.up = True
        self.sound("gull")
        if self.load:
            gull.tint = PAINT[self.paint]
        gull.picture = "gull-flap"
        self.flock.append(gull.tint)
        yield gull.glide(gull.x + random.choice([-90, 90]), gull.y - 70, 0.8)
        gull.remove()

    def demo(self):
        yield 0.5
        yield self.tap("space")
        yield self.until(lambda: self.state == "stick", 4)
        yield 0.4
        yield self.tap("space")
        yield 0.9
        yield self.tap("space")
        yield 2.2

    def time_up(self):
        self.late, self.clock = True, None

    # ---- too big for one

    def big_one(self):
        """The pad takes all of them: they light the lanterns, one bucket goes over everybody, and on three they jump together."""
        self.part, self.windy = "pad", False
        yield self.until(lambda: self.state == "hang", 3)
        self.call("One more, and it's too big for one!", "All of you jump together on three")
        self.goal(self.painted_ones, 5)
        self.artist.say("We're coming up!", 1.6)
        pots, self.pots = self.pots, []
        for pot in pots:
            self.run(pot.leaves())
        self.run(self.lights_up())
        # what he didn't get done they do on the way up
        for part in self.toes:
            part.open = False
            if not part.done:
                self.run(self.gets_done(part, False))
                yield 0.35
        self.opens(self.pad)
        self.sound("rope")
        self.lines = []
        for friend, x, y in zip(self.friends, (252, 392, 446), (150, 150, 128)):
            friend.spot = x, y
            friend.shadow, friend.face = False, "south"
            friend.toss(x, y, 0.8, 50)
            self.lines.append(Line([], "#8a6a48", 2, layer="floor"))
        self.run(self.holds_on())
        yield 1.1
        pot = Actor("bucket", 320, 245, z=330, joint="middle", shadow=False)
        inside = Actor("bucket_paint", 320, 245.01, z=330, joint="middle", shadow=False, tint=PAINT["teal"])
        for n in range(20):
            pot.z = inside.z = 330 - n * 6
            yield
        self.sound("splash_big")
        for n in range(16):
            pot.angle = inside.angle = n * 9
            if n > 6:
                inside.alpha = 0
            spray(self, 240 + n * 13, 40, PAINT["teal"], 2, 40, 10, 1.4)
            yield
        for who in self.friends:
            self.stains(who, ["teal"], 5)
            who.wiggle()
        self.paint, self.load, self.dips = "teal", 99, ["blue", "blue", "yellow"]
        self.body.flash(PAINT["teal"])
        self.shake(3)
        random.choice(self.friends[1:]).say("It's cold!", 1.2)
        yield 0.35
        pot.remove()
        inside.remove()
        # they swing out to the sides, so everybody sees the sail
        for friend, x, y in zip(self.friends, (128, 512, 560), (158, 150, 196)):
            friend.spot = x, y
            friend.glide(x, y, 0.6)
        for turn in range(3):
            yield from self.all_jump(turn)
        self.three = None
        # he swings to the side, or he'd hang right in front of it
        self.state = "busy"
        fx, fy = self.x, self.y
        for n in range(1, 25):
            k = n / 24
            self.x, self.y = fx + (478 - fx) * k, fy + (196 - fy) * k + 18 * math.sin(k * 3.14)
            yield
        self.run(self.gets_done(self.pad))
        self.shake(6, 0.5)
        self.sound("win")
        yield 0.7
        for thing in [thing for thing in self.hung if thing.picture.startswith("toe_")]:
            thing.flash("#ffffff")
            self.run(self.swells(thing))
            yield 0.16
        self.burst("confetti", (320, 120), 24)
        self.cheer(self.friends)
        yield 1

    def lights_up(self):
        """The lanterns on the ship go on one after the other, and the sail gets warm."""
        for u, v in ((8, 40), (362, 40), (-14, 150), (386, 150)):
            lamp = self.put_up("lantern-orange", u, v, shines=112)
            lamp.swings = 7
            self.lanterns.append(lamp)
            self.sound("mark")
            lamp.pop(1.5)
            yield 0.14
        self.glow = Actor(None, 320, 128, shines=10, shadow=False)
        for n in range(45):
            self.glow.shines = 10 + n * 4.4
            self.darkness = 0.34 + n * 0.003
            yield

    def holds_on(self):
        """Their ropes go where they go."""
        while self.part == "pad":
            for friend, line in zip(self.friends, self.lines):
                line.points = [(friend.x, friend.y - friend.z - 58), (friend.x * 0.8 + 64, -20)]
            yield

    def stains(self, who, colors, n):
        """Paint on their clothes, and never on a face."""
        for k in range(n):
            spot = ((-9, -14), (8, -22), (-3, -27), (11, -10), (-12, -24), (2, -12))[k % 6]
            who.attach(Actor("stain_%d" % random.randint(0, 3), tint=PAINT[random.choice(colors)], joint="middle", shadow=False,
                             angle=random.choice([0, 90, 180])), spot[0] + random.randint(-1, 1), spot[1])

    def swells(self, thing):
        for n in range(16):
            self.bigger(thing, 1)(1 + 0.18 * math.sin(n / 15 * 3.14))
            yield

    def all_jump(self, turn):
        """One, two, three. Whoever is on time and picks a bare spot gets the points. The first time all of them wait for him."""
        yield self.until(lambda: self.state == "hang", 2)
        if turn == 2:
            # for the last one everybody climbs up to the beam
            self.call("Last one, from the very top!")
            self.state = "busy"
            self.sound("rope")
            for friend in self.friends:
                friend.glide(friend.spot[0], 96, 0.5)
            fy = self.y
            for n in range(1, 31):
                self.y = fy + (TOP + 40 - fy) * n / 30
                yield
            self.state = "hang"
        self.call(("Jump when they say three", "Again, jump on three", "Last one, from the very top")[turn], "Splat where the arrow is")
        self.take_off(self.pad.dot)
        u, v = self.pad.bare()
        self.pad.dot = self.put_up("blot", u, v, 0.42, tint=PAINT["orange"])
        self.point(self.pad.dot)
        self.off, self.jump_nr = None, turn
        self.three = self.time + (1.9 if turn else 3)
        ring, sign = Line([], "#ffe28a", 2), None
        said = 0
        while self.time < self.three + (0.3 if turn else 12) and self.off is None:
            left = self.three - self.time
            if left < -0.8:
                self.call("Jump now!", "They're waiting for you")
            if said < 3 and left < 1.1 - said * 0.55:
                if sign:
                    sign.remove()
                sign = Words(("One", "Two", "Three!")[said], 320, 78, 3, "#ffe28a", plate=True)
                sign.pop(1.3)
                self.sound("one_two" if said < 2 else "three")
                said += 1
            self.tip.show("space", "Jump", now=left < 0.12)
            wide = 27 + 55 * max(0, left)
            ring.points = [(self.x + wide * math.cos(n * 0.3927), self.y + wide * math.sin(n * 0.3927)) for n in range(17)] if left < 1.2 else []
            yield
        ring.remove()
        self.tip.show()
        self.point()
        asleep = self.off is None
        if asleep:
            self.off = 1
            self.leap(1.5 if turn == 2 else 1.2, True)
        elif not turn:
            self.off = min(self.off, 0.35)
        elif self.off < -0.3:
            self.artist.say("Not yet!", 1)
            random.choice(self.friends[1:]).say("Ha!", 1)
            yield self.until(lambda: self.time >= self.three)
        spots = [((-58, 12), (58, 12), (0, -26)), ((-30, -14), (32, -16), (0, 24)), ((-72, 10), (72, 10), (6, -2))][turn]
        was = self.pad.on.count("teal")
        for friend, spot in zip(self.friends, spots):
            self.run(self.friend_jumps(friend, spot, 1.5 if turn == 2 else 1))
        self.slow(0.8 if turn == 2 else 0.45, speed=0.4)
        yield self.until(lambda: self.state != "air", 2)
        mine = self.pad.on.count("teal") - was
        self.shake(12 if turn == 2 else 8, 0.5)
        self.sound("hull")
        for lamp in self.lanterns:
            lamp.pop(1.3)
        if turn == 2:
            # the ship goes down so hard that the water comes up on both sides
            self.sound("splash_big")
            for off, big, wait in ((110, 1.25, 0), (158, 1, 0.09), (200, 0.75, 0.18), (238, 0.5, 0.27)):
                for x in (320 - off, 320 + off):
                    self.after(wait, self.water_up, x, big)
            for x in (196, 444):
                spray(self, x, 262, "#cfe3dc", 9, 90, 70)
        for gull in self.gulls[:]:
            self.run(self.scare(gull))
        on_time, place = clamp(1.25 - abs(self.off) / (0.5 + 0.1 * min(2, self.lost_rounds)), 0, 1), clamp(mine / 9, 0, 1)
        points = int(on_time * (38 + 22 * place))      # together is what counts, and somebody who only hammers never is
        self.score += 0 if asleep else min(60, points)
        if sign:
            # the word comes up right where the count was
            sign.remove()
        self.float("Perfect!" if abs(self.off) < 0.08 else "Together!" if on_time > 0.4 else "Too early" if self.off < 0 else "Too late", (320, 70), "good" if on_time > 0.4 else "plain")
        yield 0.5

    def water_up(self, x, big):
        """Water that shoots up between the ship and the pier and falls back down."""
        wave = Actor("crown_splash", x, 276, z=-10, scale=0.4 * big, shadow=False, tint="#e6e4c8" if x < 320 else "#9cc3c4")
        wave.grow(big, 0.15)
        self.run(self.falls_back(wave))

    def falls_back(self, wave):
        yield 0.26
        for i in range(18):
            wave.z -= 0.3 * i
            wave.alpha = 1 - i / 20
            yield
        wave.remove()

    def friend_jumps(self, friend, spot, high=1):
        """They fly toward us and splat like he does."""
        x, y = LEFT + self.pad.u + spot[0], TOP + self.pad.v + spot[1]
        fx, fy = friend.x, friend.y
        for n in range(1, 56):
            k = n / 55
            up = 0.3 * high * 4 * k * (1 - k)
            friend.x, friend.y, friend.z = fx + (x - fx) * k, fy + (y + 30 - fy) * k, 46 * up
            friend.scale, friend.angle = 1 + 1.1 * up, (18 if x > fx else -18) * math.sin(k * 3.14)
            yield
        friend.scale, friend.z = 1, 0
        u, v = x - LEFT - self.wind, y - TOP
        # the prints of the others are a bit bigger than his, and turned over
        self.pad.prints.append(self.put_up("thor_print", u, v, 1.22, tint=PAINT["teal"], angle=random.uniform(-40, 40), flip=chance(0.5)))
        self.pad.gets(u, v, "teal", 0, 1.1)
        self.sound("plop")
        spray(self, x, y, PAINT["teal"], 4, 50)
        yield 0.2
        yield friend.toss(friend.spot[0], friend.spot[1], 0.45, 30)

    # ---- and off it goes

    def heave(self):
        """Everybody pulls up the anchor."""
        self.part, self.state = "heave", "busy"
        self.body.alpha = 0
        self.rope.points = []
        for line in self.lines:
            line.remove()
        self.thor = Actor("thor", self.x, self.y + 40, face="east")
        self.stains(self.thor, ["teal"], 6)
        self.thor.toss(196, DECK, 0.7, 40)
        for friend, x in zip(self.friends, (92, 144, 48)):
            friend.toss(x, DECK, 0.7, 40)
            friend.face, friend.shadow = "east", True
        yield 0.9
        chain = Line([], "#3a3440", 3)
        anchor = None
        self.call("Pull up the anchor", "Space or click on every Ho")
        self.tip.who, self.tip.aside = self.thor, (0, 0)
        for n in range(4):
            self.pulled, self.first_pull = None, not n  # the first time all of them wait for him
            self.ho = self.time + 0.95
            top = 236
            chain.points = [(self.thor.x + 14, DECK - 26), (top, 218), (top, 268 - n * 6)]
            yield 0.4
            self.artist.say("Heave...", 0.6)
            self.tip.show("space", "Pull", now=False)
            yield self.until(lambda: self.pulled is not None or self.time >= self.ho, 2)
            # the word and the bright key come at the same moment, and then there's time to see them and press
            self.artist.say("Ho!", HO + 0.3 if n else 12, big=True)
            self.tip.show("space", "Pull")
            yield self.until(lambda: self.pulled is not None, HO if n else 12)
            self.tip.show()
            good = self.pulled is not None and self.pulled > -0.35
            self.score += 5 if good else 0
            self.float("+5" if good else "Too late" if self.pulled is None else "Too early", (300, 208), "good" if good else "plain")
            self.sound("metal")
            self.burst("drops", (top, 268), 8)
            for who in [self.thor] + self.friends:
                who.hop(8, 0.25)
                who.x -= 5
            if n == 1:
                boot = Actor("boot", top, 268, shadow=False)
                boot.toss(top + 70, DECK, 0.7, 70)
                self.sound("splash")
                self.artist.hush()
                self.friends[1].say("That's a boot.", 1.3)
                yield 1.1                      # everybody looks at it, and only then it goes on
            if n == 2:
                anchor = Actor("anchor", top, 270, z=4, shadow=False)
                self.sound("splash")
            if anchor:
                anchor.z += 16
                chain.points = [(self.thor.x + 14, DECK - 26), (top, 218), (top, 262 - anchor.z)]
            yield 0.35
            self.artist.hush()
        self.ho = None
        yield 0.3
        chain.remove()
        anchor.remove()

    def away(self):
        """The wind fills the sail, and the ship gets small and sails into the sun."""
        self.part = "end"
        self.call("There it goes!")
        self.darkness = 0.2
        self.glow.remove()
        for lamp in self.lamps:
            lamp.remove()
        self.sound("sail")
        for who in [self.thor] + self.friends:
            who.face = "north"
        fx, fy = self.where
        behind = [Actor("gull-flap", random.randint(420, 600), 260, z=random.randint(60, 160), tint=tint, shadow=False, flip=True) for tint in self.flock + [None, None]]
        for n in range(300):
            k = n / 299
            k = k * k * (3 - 2 * k)
            self.size = 1 - 0.8 * k
            self.where = [fx + (SUN[0] - fx) * k, fy + (SUN[1] - fy) * k]
            self.ship.x, self.ship.z, self.ship.scale = self.where[0], self.ship.y - self.where[1], self.size
            for thing in self.hung:
                self.lay(thing)
            for lamp in self.lanterns:
                lamp.shines = 112 * self.size
            for one in self.alive.values():
                if one and one.free:
                    one.leaving = True
                    one.goes_with(self.where[0], self.where[1], self.size, n)
            for i, gull in enumerate(behind):
                gull.x += (self.where[0] + 26 + i * 15 * self.size - gull.x) * 0.012
                gull.z += (gull.y - self.where[1] + 150 * self.size + 8 * math.sin(n * 0.07 + i * 2) - gull.z) * 0.02
                gull.scale = 0.35 + 0.65 * self.size
            if n == 90:
                self.cheer([self.thor] + self.friends, 2)
            yield
        yield from self.shakes_himself()
        n = self.how_many()
        self.finish("The sail is done!", "You painted %d of 5 parts." % self.painted_ones,
                    "One color came alive." if n == 1 else "%d colors came alive." % n if n else "Next time splat next to the paw too.")

    def shakes_himself(self):
        """Now everybody has dots in every color."""
        self.thor.wiggle()
        self.sound("splash")
        for color in ("yellow", "red", "teal", "blue"):
            spray(self, self.thor.x, self.thor.y - 40, PAINT[color], 5, 80, 40)
        yield 0.3
        for friend in self.friends:
            self.stains(friend, ["yellow", "red", "blue", "orange", "purple"], 4)
            friend.hop()
        self.artist.say("Every time.", 1.6)
        yield 1.2
