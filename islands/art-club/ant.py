"""Year 2. An ant walks around whatever's on the table, and his pencil goes where it goes. Everybody sees his paper except him."""
import math
import random

from edges import EDGES, LOW, RAIL, SIZES, SPANS
from minigame import Actor, Game, KeyPlate, Line, clamp, people, pictures
from moment import becomes, spray

ROWS, STEP = 12, 6
for _name, (_wide, _tall, _rows, _canvas_wide, _canvas_tall, _low) in SIZES.items():
    pictures(_name + "_rows.png", _wide, ROWS, ["%s_r%d" % (_name, n) for n in range(_rows)], whole=True)
pictures("ants.png", 38, 36, "ant_0 ant_1 ant_2", whole=True)
pictures("thor_hang.png", 44, 84, ["hang_" + color for color in "clean yellow blue red green orange purple teal brown".split()], whole=True)
FRIENDS = people("boy-teal-sweater girl-curls")

TABLE = 327, 243                               # where things stand under the lamp
LAMP = 327, -12                                # where it hangs from
WALL = 108, 132                                # where a new picture hangs, the middle of it
THOR = 526, 292
# how the ribbon's winner is called on the last card
WINS = {"cactus": "your cactus", "walrus": "the captain", "dragon": "the dragon", "artist_up": "the artist", "together": "all three of them"}
ROPE = 604                                     # where the rope comes down that he pulls his pictures in with
LOW_SIGN = 318                                 # while he steers the line stands down at the table, the ant walks where it usually is
MIDDLE, HOOK = 122, -8                         # how low the pictures hang in the end, and where their rope runs
GOLD = "#ffd968"
# what the others say when they look at his paper, and he can't
SAYS = {
    "cactus": ["Is that an arm?", "Don't tell him.", "It's leaning."],
    "walrus": ["Which side is the front?", "He's getting wider.", "Are those teeth?"],
    "dragon": ["Is that a crown?", "Now it's a saw.", "Wait, it has a tail."],
    "artist": ["That's not where his ear is.", "Keep going.", "I'd frame that."],
    "together": ["Who's who?", "They're all one thing now.", "I can't look."],
}
# what somebody says about every picture when it hangs there in the end
ABOUT = {"cactus": "It's a cactus, right?", "walrus": "That's me!", "dragon": "I'd buy that one.", "artist_up": "Is that my neck?",
         "panther": "That one's by me.", "together": "Everybody's on it."}


def far(x, y):
    return math.sqrt(x * x + y * y)


class Way:
    """The edge of a thing on the table: a spot every three pixels, and how far next to it he was there."""

    def __init__(self, name, x, y, low=0):
        self.name, self.x, self.y = name, x, y
        dots = [(a, b) for a, b in EDGES[name] if b < -low]
        self.dots = []
        for (a, b), (c, d) in zip(dots, dots[1:]):
            n = max(1, round(far(c - a, d - b) / 3))
            for k in range(n):
                self.dots.append((x + a + (c - a) * k / n, y + b + (d - b) * k / n))
        self.off = [None] * len(self.dots)
        self.at = 0
        self.off[0] = 0

    def across(self, n):
        """Which way is away from the edge at a spot."""
        (a, b), (c, d) = self.dots[max(0, n - 2)], self.dots[min(len(self.dots) - 1, n + 2)]
        long = far(c - a, d - b) or 1
        return (d - b) / long, (a - c) / long

    def gold(self):
        """How much of the edge he stayed on, from 0 to 1."""
        return len([off for off in self.off if off is not None and abs(off) <= 6]) / len(self.off)


class Bent:
    """The painting of a thing, as crooked as he steered. It's cut into strips, and every strip goes where his line went."""

    def __init__(self, way):
        self.name = way.name
        self.wide, self.tall, self.count, self.across, self.down, self.low = SIZES[way.name]
        self.way, self.rows, self.parts, self.up, self.hook = way, [], [], [], None

    def think(self):
        """Works it out while the lamp is off. It rests in between, so a slow laptop keeps up."""
        way = self.way
        line, ex, ey, wx, wy, last = [], 0, 0, 0, 0, way.at
        for n, (x, y) in enumerate(way.dots):
            nx, ny = way.across(n)
            off = way.off[n] if way.off[n] is not None else 0
            wx, wy = wx * 0.94 + random.uniform(-0.2, 0.2), wy * 0.94 + random.uniform(-0.15, 0.15)
            # he can't see his paper, so every mistake stays in there and the next one comes on top
            ex = clamp(ex * 0.985 + nx * off * 0.55 + wx * 0.9, -58, 58)
            ey = clamp(ey * 0.985 + ny * off * 0.3 + wy * 0.6, -30, 30)
            if n > last + 3:
                # he never got here, and this side of the picture is as flat as a pancake
                k = min(1, (n - last) / 20)
                line.append((x - way.x, (y - way.y) * (1 - 0.8 * k)))
            else:
                line.append((x - way.x + ex + nx * off, y - way.y + ey + ny * off))
            if n % 40 == 0:
                yield
        edge = [(x - way.x, y - way.y) for x, y in way.dots]
        rows = []
        for n in range(self.count):
            y = n * STEP + ROWS / 2 - self.tall
            here = sorted([(x, k) for k, (x, b) in enumerate(edge) if abs(b - y) < 9])
            if len(here) < 2:
                rows.append(None)
                continue
            k = max(1, len(here) // 4)
            left, right = [i for x, i in here[:k]], [i for x, i in here[-k:]]
            x0, x1 = sum([edge[i][0] for i in left]) / k, sum([edge[i][0] for i in right]) / k
            u0, u1 = sum([line[i][0] for i in left]) / k, sum([line[i][0] for i in right]) / k
            size = clamp((u1 - u0) / (x1 - x0), 0.5, 1.7) if x1 - x0 > 14 else 1
            drop = sum([line[i][1] - edge[i][1] for i in left + right]) / k / 2
            rows.append([(u0 + u1) / 2 - (x0 + x1) / 2 * size, size, drop])
            if n % 6 == 0:
                yield
        good = [row for row in rows if row]
        for n in range(len(rows)):
            if rows[n] is None:
                rows[n] = rows[n - 1] if n else good[0]
        for again in range(3):
            rows = [[sum([rows[clamp(n + d, 0, len(rows) - 1)][c] for d in (-1, 0, 1)]) / 3 for c in range(3)] for n in range(len(rows))]
            yield
        # whoever hangs it up puts it in the middle again, but it stays as crooked as it is
        middle = sum([row[0] for row in rows]) / len(rows)
        for row in rows:
            row[0] -= middle * 0.75
        # it's a crooked drawing and not a torn one, so no strip sticks out far next to its neighbor
        for n in range(len(rows) - 2, -1, -1):
            rows[n][0] = clamp(rows[n][0], rows[n + 1][0] - 5, rows[n + 1][0] + 5)
        self.rows = [self.inside(n, *row) for n, row in enumerate(rows)]

    def inside(self, n, across, size, drop):
        """However crooked it is, it stays on its canvas, and its feet stay on the ground."""
        left, right = SPANS[self.name][n]
        room = self.across / 2 + RAIL - 2
        size = min(size, 2 * room / max(1, right - left))
        across = clamp(across, -room - left * size, room - right * size)
        drop *= min(1, (self.count - 1 - n) / 5)
        return across, size, max(drop, self.tall - n * STEP - self.down + self.low - RAIL + 3)

    def crooked(self):
        """How bent it is. The one with the most gets the ribbon."""
        return sum([abs(x) + 60 * abs(size - 1) for x, size, drop in self.rows]) / len(self.rows)

    def hang(self, x, y):
        """Hangs it up with its middle at x, y: the canvas, what he drew, and the golden frame over all of it."""
        self.x, self.y = x, y
        def part(picture, at):
            return Actor(picture, x, at, joint="middle", shadow=False)
        self.back = part("canvas_" + self.name, 150)
        self.parts = [part("%s_r%d" % (self.name, n), 150.01 + n * 0.001) for n in range(self.count)]
        self.frame = part("frame_" + self.name, 150.1)
        self.lay()

    def lay(self, k=1):
        for thing in (self.back, self.frame):
            thing.x, thing.z, thing.scale = self.x, thing.y - self.y, k
        # a portrait goes on below the edge of the canvas, everything else stands on the ground
        low = self.y + (self.down / 2 - self.low + (0 if self.low else 2)) * k
        for n, part in enumerate(self.parts):
            across, wide, drop = self.rows[n]
            part.x = self.x + across * k
            part.z = part.y - (low + (n * STEP + ROWS / 2 - self.tall + drop) * k)
            part.scale = wide * k

    def ropes_up(self, x):
        """Hangs it on the long rope, all in one piece, so it can swing."""
        self.hang(x, MIDDLE)
        self.hook = Actor(None, x, 150, z=150 - HOOK, shadow=False)
        for part in [self.back] + self.parts + [self.frame]:
            self.hook.attach(part, part.x - x, part.y - part.z - HOOK)
        self.up = [Line([], "#6b4a35", 2, layer="floor") for side in (0, 1)]
        self.lean = self.push = 0

    def swings(self, x, jerk, dt):
        """Every pull and every stop makes it swing."""
        self.push += jerk * 0.1 - (52 * self.lean + 2.4 * self.push) * dt
        self.lean = clamp(self.lean + self.push * dt, -13, 13)
        self.hook.x, self.hook.angle = x, self.lean
        turn, low = math.radians(self.lean), MIDDLE - HOOK - self.down / 2 - 8
        for side, line in zip((-1, 1), self.up):
            across = side * self.across * 0.32
            line.points = [(x + across, HOOK - 14), (x + across * math.cos(turn) - low * math.sin(turn), HOOK + low * math.cos(turn) + across * math.sin(turn))]

    def remove(self):
        for part in self.parts + [self.frame, self.back] + self.up:
            part.remove()
        if self.hook:
            self.hook.remove()
        self.parts, self.up, self.hook = [], [], None

    def half(self):
        """How far it goes to each side, with its frame."""
        return self.across / 2 + RAIL


class NoPeeking(Game):
    title = "No peeking"
    how = ("You can't see your paper, but your pencil goes where the ant goes. The closer the ant stays to the edge, the more points you get. "
           "It still comes out crooked, and that's the fun.")
    controls = [("arrows", "steer the ant"), ("mouse", "or show it where to go, click to pull"), ("space", "pull the chain and the rope")]
    scene = "art_room"
    goals = (330, 520, 640)
    called = "the pictures"
    moves = [("flow", 452, 74, 104, 162), ("dust", 280, 112, 140, 150)]
    school = "Art Club meets on {days} from {time} in {where}."
    sounds_like = "class"
    darkness = 0.6

    def start(self):
        self.lamp = Actor("big_lamp", LAMP[0], 236, joint=(40, -22), shadow=False)
        self.cord = Line([], "#17131c", 2)
        self.high, self.lift, self.lean, self.push = 0, 0, 0, 0  # how far up the lamp should be, where it is, and how it swings
        self.shine = Actor(None, TABLE[0], 130, shines=175, shadow=False)
        self.beam = Actor("cone_top", 326, 50, layer="floor", shadow=False, alpha=0)  # the light between the lamp and the wall, when it hangs high
        self.table = Actor("table", 344 - 24 + 8, 272, shadow=False)
        self.table.z = 2
        self.thing = Actor("still_cactus", *TABLE, shadow=False)
        self.thor = Actor("thor", *THOR, face="west")
        self.artist = Actor("artist", 476, 290, face="south-east")
        self.friends = [self.artist, Actor(FRIENDS[0], 572, 290, face="south-west"), Actor(FRIENDS[1], 612, 291, face="south-west")]
        self.easel = Actor("easel_back", 524, 350, shadow=False)
        self.easel_light = Actor(None, 540, 250, shines=78, shadow=False)
        self.pencil = Actor("pencil", 520, 349, joint="bottom", shadow=False)
        self.trail, self.glow = Line([], GOLD, 3, layer="screen"), Line([], "#ffae42", 9, layer="screen", alpha=0.22)
        self.under, self.hints = Line([], "#17131c", 5, layer="screen", alpha=0.75), Line([], "#a5ecff", 3, layer="screen")
        self.thread = Line([], "#d8d2e0", 1, layer="screen")
        self.ant = Actor("ant_0", 0, 300, joint=(19, 34), layer="air", shadow=False, shines=26)
        self.pictures = []
        self.drawn = 0
        self.help = None                       # in the demo the ant knows where to go
        self.shown = None                      # what hangs on the wall now
        self.state = "rest"                    # walk, falls or rest
        self.late = self.pulled = self.looks = False
        self.shows_how = False                 # behind the start sign, where nobody talks
        self.careful = self.cues = self.pulls = 0      # the number of the cue he has to hold still for right now, and how often he pulled
        self.rested = 9                        # how long his mouse hasn't moved
        self.hurry = 1                         # how much of its time every thing gets
        self.three = []                        # the ones who sit there together in the end
        self.mouse_leads = False
        self.vx = self.vy = self.turn = self.walked = 0
        self.dashes = None
        self.stands, self.was_at = 0, 0        # how long the ant hasn't come any further
        self.bend = None
        self.sits("cactus")

    # ---- the ant

    def sits(self, name, slow=44, fast=70, up=4, low=0, y=None):
        """Something is on the table, and the ant starts at its left foot."""
        self.way = Way(name, TABLE[0], y or TABLE[1], low)
        # after a lost round it never gets that fast again
        self.slow_, self.most, self.up = slow, max(slow, fast * (1 - 0.09 * self.lost_rounds)), up
        self.fast = slow
        self.x, self.y = self.way.dots[0]
        self.vx = self.vy = 0
        self.turn = -90
        self.late = False
        self.ticks = self.stands = self.was_at = 0
        for line in (self.trail, self.glow, self.hints, self.under):
            line.points = []
        self.dashes = None

    def update(self, dt):
        self.rested = 0 if self.mouse_moved else self.rested + dt
        self.push += -self.lean * 9 * dt - self.push * 0.7 * dt
        self.lean += self.push * dt
        lamp = self.lamp
        lamp.angle = self.lean
        self.lift += (self.high - self.lift) * min(1, dt * 5)
        lamp.z = lamp.y - LAMP[1] + self.lift
        self.beam.alpha = clamp((self.lift - 14) / 14, 0, 1)
        turn = math.radians(self.lean)
        self.cord.points = [(LAMP[0], -30), (LAMP[0] - math.sin(turn) * 22, LAMP[1] - self.lift + math.cos(turn) * 23)]
        self.shine.x = TABLE[0] - math.sin(turn) * 150
        if self.state == "walk":
            self.walks(dt)
            self.guides(dt)
        self.show()

    def wants(self):
        """Which way he wants the ant to go."""
        if self.help:
            dx, dy = self.help[0] - self.x, self.help[1] - self.y
            long = far(dx, dy) or 1
            return dx / long, dy / long
        dx, dy = self.arrows
        if dx or dy:
            self.mouse_leads = False
        elif self.mouse_moved or self.mouse_down:
            self.mouse_leads = True
        if self.mouse_leads and self.mouse:
            if self.careful and self.rested > 0.12:
                return 0, 0                    # with the mouse, letting go means that his hand stops
            dx, dy = self.mouse[0] - self.x, self.mouse[1] - self.y
            long = far(dx, dy)
            return (dx / long, dy / long) if long > 4 else (0, 0)
        return (dx * 0.707, dy * 0.707) if dx and dy else (dx, dy)

    def walks(self, dt):
        way = self.way
        dx, dy = self.wants()
        self.moving = bool(dx or dy)
        k = min(1, dt / 0.09)
        self.vx += (dx * self.fast - self.vx) * k
        self.vy += (dy * self.fast - self.vy) * k
        self.x += self.vx * dt
        self.y += self.vy * dt
        # the spot on the edge that's closest, but it never jumps ahead
        near, best = way.at, 1e9
        for n in range(max(0, way.at - 2), min(len(way.dots) - 1, way.at + 9) + 1):
            a, b = way.dots[n]
            # in a corner the next spot counts as a bit closer, or the ant would never get out of there
            here = (a - self.x) * (a - self.x) + (b - self.y) * (b - self.y) - 7 * (n - way.at)
            if here < best:
                near, best = n, here
        a, b = way.dots[near]
        nx, ny = way.across(near)
        off = (self.x - a) * nx + (self.y - b) * ny
        if abs(off) < 16:
            pull = min(1, 2.6 * dt)
            self.x -= nx * off * pull
            self.y -= ny * off * pull
        if near > way.at:
            for n in range(way.at + 1, near + 1):
                way.off[n] = off
            way.at = near
            self.draws_on(a, b, off)
        long = far(self.vx, self.vy)
        self.walked += long * dt
        if abs(off) < 8 and long > 20:
            self.fast = min(self.most, self.fast + self.up * dt)
        else:
            self.fast = max(self.slow_, self.fast - 30 * dt)
        if long > 12:
            want = math.degrees(math.atan2(self.vy, self.vx))
            self.turn += ((want - self.turn + 180) % 360 - 180) * min(1, dt * 9)
        if best > 900:
            self.run(self.falls(a, b))
        elif way.at >= len(way.dots) - 4:
            self.state = "done"

    def guides(self, dt):
        """Little dashes show where the edge goes on: at the start of everything, and when the ant got lost."""
        at = self.way.at
        self.stands = 0 if at != self.was_at or self.careful else self.stands + dt
        self.was_at = at
        if at < 14:
            first, last = 4, 34
        elif self.stands > 1 or far(self.x - self.way.dots[at][0], self.y - self.way.dots[at][1]) > (9 if self.hints.points else 13):
            first, last = at + 3, at + 24
        elif at > 30 or self.stands > 0.5:
            first = last = 0
        else:
            return
        if (first, last) != self.dashes:
            self.dashes, way = (first, last), self.way
            spots = []
            for n in range(first, min(last, len(way.dots) - 2), 5):
                # a bit outside, or nobody sees them on a white shoe
                nx, ny = way.across(n + 1)
                spots += [(x + nx * 4, y + ny * 4) for x, y in (way.dots[n], way.dots[n + 2])] + [None]
            self.hints.points = self.under.points = spots

    def draws_on(self, x, y, off):
        """The gold line stays where the ant was close to the edge."""
        if abs(off) <= 6:
            self.trail.points = self.trail.points + [(round(x), round(y))]
            self.glow.points = self.trail.points
            if self.way.at // 18 > self.ticks:
                self.ticks = self.way.at // 18
                self.spark(x, y)
        elif self.trail.points and self.trail.points[-1]:
            self.trail.points = self.trail.points + [None]
        if self.way.at % 9 == 0:
            self.sound("pencil")

    def spark(self, x, y):
        dot = Actor("drop_white", x, y, tint=GOLD, scale=0.6, joint="middle", layer="air", shadow=False)
        dot.toss(x + random.randint(-14, 14), y + random.randint(-4, 18), 0.4, 16)
        self.after(0.4, dot.remove)

    def falls(self, a, b):
        """Too far away from the edge. It hangs on a thread, kicks, and climbs back up."""
        self.state = "falls"
        self.sound("whoosh")
        if self.trail.points and self.trail.points[-1]:
            self.trail.points = self.trail.points + [None]
        fx, fy, went = self.x, self.y, 0
        for n in range(54):
            went += 1
            k = n / 53
            hang = min(1, k * 4) * (1 if k < 0.6 else (1 - k) / 0.4)
            self.x = fx + (a - fx) * k + 9 * math.sin(n * 0.28) * hang
            self.y = fy + (b - fy) * k + 44 * hang
            self.turn = 40 * math.sin(n * 0.5)
            self.thread.points = [(a, b), (self.x, self.y - 16)]
            yield
        self.thread.points = []
        self.x, self.y, self.vx, self.vy = a, b, 0, 0
        self.fast = self.slow_
        self.state = "walk"

    def show(self):
        ant = self.ant
        ant.alpha = 1 if self.state in ("walk", "falls", "asleep", "ready") else 0
        shake = random.uniform(-1.3, 1.3) if self.most > 100 and self.state == "walk" else 0
        ant.x, ant.z, ant.angle = self.x + shake, ant.y - self.y, self.turn
        ant.picture = "ant_2" if self.state == "falls" or self.careful else "ant_%d" % (self.walked // 7 % 2)
        # his pencil does over there what the ant does here
        self.pencil.x = 516 + (self.x - TABLE[0]) * 0.16 + (2 * math.sin(self.time * 23) if self.state == "walk" else 0)
        self.pencil.z = 349 - 262 - (self.y - 150) * 0.05

    def press(self, key):
        if key in ("space", "enter"):
            self.pulled = True

    def click(self, x, y, thing):
        self.mouse_leads = True
        self.pulled = True

    def time_up(self):
        self.clock = None
        self.late = True

    def asks(self, text, sub):
        """What to walk around now. It comes back after everything he has to hold still for."""
        self.wanted = text, sub
        self.call(text, sub, over=LOW_SIGN)

    def hold_still(self, text, sub):
        """Something's about to happen. The sign says so, the ant is scared, and somebody next to it says it too."""
        self.cues += 1
        self.careful = self.cues
        self.call(text, sub, over=LOW_SIGN)

    def goes_on(self):
        self.careful = 0
        if self.state in ("walk", "falls"):
            self.asks(*self.wanted)

    def a_voice(self, who, x, y):
        """What somebody says comes from beside his head, or it covers the ant."""
        who.voice = Actor(None, who.x, who.y, shadow=False)
        who.attach(who.voice, x, -y)
        return who

    # ---- the lamp, and the picture

    def light(self, on):
        self.darkness = 0.6 if on else 0.96
        self.shine.shines = 175 if on else 0
        self.easel_light.shines = 78 if on else 0
        self.sound("switch")

    def goes_around(self, seconds):
        """Until the ant is on the other side, or the time is over."""
        self.state = "walk"
        self.clock = seconds and max(5, (seconds + 2 * self.lost_rounds) * self.hurry)
        yield self.until(lambda: self.state == "done" or self.late)
        self.clock = None
        self.state = "rest"
        if self.way.at < len(self.way.dots) * 0.35:
            self.hurry *= 0.6                  # he isn't really doing it, so the rest doesn't take forever
        self.score += int(100 * self.way.gold() * self.worth)

    def lamp_off(self):
        self.light(False)
        self.push += 40
        for line in (self.trail, self.glow, self.hints, self.under):
            line.points = []
        if self.shown:
            self.shown.remove()
            self.shown = None

    def reveal(self, words, seconds=2.3, other=None):
        """THE MOMENT. The lamp goes out, he pulls the chain, and there hangs a painting, exactly as crooked as he steered."""
        self.lamp_off()
        bent = Bent(self.way)
        self.pictures.append(bent)
        yield from bent.think()
        if other:
            self.pictures.append(other)
            yield from other.think()
        yield 0.35
        self.sound("rope")
        self.call("Pull the chain!", "Space, or click")
        self.pulled = False
        yield self.until(lambda: self.pulled, 2.4)
        self.push += 90
        x = max(WALL[0], bent.half() + 6)
        bent.hang(x, WALL[1])
        self.light(True)
        self.shown = bent
        self.spot_on = Actor(None, x, WALL[1], shines=150, shadow=False)
        self.drawn += 1
        self.goal(self.drawn, 8)
        self.call(words, "%d%% on the edge" % round(100 * self.way.gold()))
        self.run(becomes(self, bent.frame, GOLD, bent.lay))
        if other:
            self.thing.remove()
            self.artist.alpha = 1
            other.hang(394, 122)
            self.spot_too = Actor(None, 394, 122, shines=190, shadow=False)
            self.run(becomes(self, other.frame, GOLD, other.lay))
        for n, friend in enumerate(self.friends):
            self.after(0.15 + n * 0.13, friend.hop, 18)
        self.cheer(self.friends, 1)
        yield seconds
        self.spot_on.remove()
        if other:
            self.spot_too.remove()
            other.remove()

    def talk(self, name, every=3.4):
        """Behind his back they see what he can't."""
        lines, here = SAYS[name], self.way
        for n, line in enumerate(lines):
            yield self.until(lambda: here.at > len(here.dots) * (n + 0.6) / 3.4 or here is not self.way)
            if here is not self.way or self.state not in ("walk", "falls") or self.shows_how:
                return
            self.friends[1 + n % 2 if name in ("artist", "together") else (n + 1) % 3].say(line, 2)

    # ---- the round

    def demo(self):
        self.shows_how = True
        yield 0.4
        while not self.shown:
            way = self.way
            self.help = way.dots[min(len(way.dots) - 1, way.at + 7)] if self.state in ("ready", "walk") else None
            yield
        self.help = None
        yield 2

    def play(self):
        yield from self.the_cactus()
        yield from self.the_walrus()
        yield from self.in_the_dark()
        yield from self.too_much_cake()
        yield from self.each_other()
        yield from self.everybody()
        yield from self.the_wall()

    worth = 1

    def the_cactus(self):
        self.state = "ready"
        self.asks("Walk around the cactus", "steer with arrows or mouse")
        self.guides(0)
        yield self.until(lambda: self.wants() != (0, 0), 12)
        self.run(self.talk("cactus"))
        self.run(self.goes_around(None))
        self.state = "walk"
        yield self.until(lambda: self.way.at > 30 or self.state == "rest", 12)
        yield self.until(lambda: self.state == "rest", 16)
        if self.state != "rest":
            self.late = True
            yield 0.1
        yield from self.reveal("Everybody saw it except you")

    def the_walrus(self):
        """He comes in out of the storm, sits down on the table and has a cold."""
        self.thing.remove()
        self.thunder()
        self.high = 36
        self.thing = Actor("walrus", -120, 262, shadow=False, hops=True)
        self.call("Somebody wants his picture done")
        self.sound("door_open")
        yield self.thing.glide(TABLE[0], 262, 1.5)
        yield self.thing.toss(TABLE[0], TABLE[1], 0.35, 40)
        self.thing.hops = False
        self.thing.thump(5)
        self.push += 60
        self.sits("walrus", 54, 94, 6)
        self.asks("Walk around the captain", "let go when he sneezes")
        self.run(self.talk("walrus"))
        captain = self.a_voice(self.thing, 106, 118)
        self.run(self.cold(self.way, [(0.2, captain, True), (0.47, captain, True), (0.74, captain, False)]))
        yield from self.goes_around(22)
        yield from self.reveal("He'd like to keep it")

    def cold(self, way, sneezes):
        """Aah, aah: let go of everything, or the sneeze blows the ant away. Everybody who's in there sneezes when the ant gets that far."""
        for part, who, real in sneezes:
            yield self.until(lambda: way.at > len(way.dots) * part or way is not self.way)
            if way is not self.way or self.state not in ("walk", "falls"):
                return
            self.hold_still("Let go!", "until it's over")
            who.voice.say("Aah...", 0.55, big=True)
            who.wiggle()
            if who.picture == "artist_low":
                who.picture = "artist_low_up"  # his eyes get big
            yield 0.55
            who.voice.say("Aaah...", 0.6, big=True)
            who.grow(1.06, 0.5)
            yield 0.45
            moved = False
            for k in range(22):
                moved = moved or self.state == "walk" and self.wants() != (0, 0)
                yield
            who.scale = 1
            if who.picture == "artist_low_up":
                who.picture = "artist_low"
            if self.state == "rest":
                return self.goes_on()
            if real:
                who.voice.say("CHOO!", 0.8, big=True)
                self.sneezes(who)
                if who.picture == "dragon_awake":
                    self.run(self.fire(1.4, 0.6, who.x - 78, who.y - who.z - 36))
            else:
                who.voice.say("Never mind.", 1.2, big=True)
            if moved and real:
                for k in range(way.at, min(len(way.dots), way.at + 6)):
                    way.off[k] = 26
                a, b = way.dots[way.at]
                if self.state == "walk":
                    self.run(self.falls(a, b))
            elif not moved:
                self.score += 20
                self.float("Good hold!", (self.x + (60 if self.x > self.thing.x else -60), max(104, self.y - 20)), "good")
            self.goes_on()

    def sneezes(self, who):
        """Everybody jumps."""
        self.shake(7, 0.4)
        self.sound("big_sneeze")
        self.push += 120
        x, y = who.x, who.y - who.z
        self.burst("drops", (x + 30, y - 90), 12)
        for friend in self.friends + [one for one in self.three if one is not who]:
            friend.hop(24)

    def in_the_dark(self):
        """Nobody knows what's on the table, not even him. It's asleep, and it snores fire."""
        self.lamp_off()
        self.thunder()
        self.thing.remove()
        self.thing = Actor("dragon", *TABLE, shadow=False)
        self.high = 44
        self.asks("Walk around it", "the ant has a little light")
        yield 0.8
        self.sits("dragon", 44, 80, 5)
        self.ant.shines = 44
        self.run(self.talk("dragon"))
        self.run(self.snores(self.way))
        yield from self.goes_around(24)
        self.ant.shines = 26
        self.run(self.wakes_up())
        yield from self.reveal("It was a dragon!", 3)
        self.high = 0

    def fire(self, big=1.0, seconds=0.5, x=TABLE[0] - 78, y=TABLE[1] - 36):
        """A little fire comes out of its nose, and for a moment you see a bit more."""
        self.sound("burner")
        flame = Actor("flame", x, 245, z=245 - y, joint="right", layer="air", shadow=False, scale=0.3 * big, shines=30)
        for n in range(round(seconds * 60)):
            k = math.sin(3.14 * n / seconds / 60)
            flame.scale = big * (0.3 + 0.7 * k) * random.uniform(0.9, 1.08)
            flame.shines = 30 + 105 * big * k
            yield
        flame.remove()
        puff = Actor("puff", x - 14, 245, z=245 - y, tint="#8d8494", shadow=False, layer="air")
        for n in range(40):
            puff.x -= 0.3
            puff.z += 0.7
            puff.alpha = 1 - n / 40
            yield
        puff.remove()

    def snores(self, way):
        """Never when the ant is right in front of its nose."""
        for part in (0.36, 0.6, 0.84):
            yield self.until(lambda: way.at > len(way.dots) * part or way is not self.way)
            if way is not self.way or self.state not in ("walk", "falls"):
                return
            self.thing.say("Zzz...", 1.2)
            yield 0.4
            self.run(self.fire())
            for friend in self.friends[1:]:
                friend.hop(10)

    def wakes_up(self):
        """The lamp is on, and it opens its eyes."""
        yield self.until(lambda: self.shown)
        dragon = self.thing
        yield 0.9
        for look, seconds in (("dragon_blinks", 0.14), ("dragon_awake", 0.5), ("dragon_blinks", 0.12), ("dragon_awake", 0)):
            dragon.picture = look
            yield seconds
        for friend in self.friends:
            friend.hop(26)
        self.thor.hop(26)
        self.artist.say("Nobody move.", 1.4)
        yield 0.7
        yield from self.fire(1.15, 0.6)

    def thunder(self, loud=1):
        self.sound("thunder")
        self.shake(3 * loud, 0.5)

    def too_much_cake(self):
        """The dragon leaves, and somebody left cake next to the ant."""
        self.run(self.flies_off(self.thing))
        cake = Actor("cake", TABLE[0] + 30, TABLE[1], shadow=False)
        self.x, self.y, self.turn = TABLE[0] - 40, TABLE[1], 0
        self.state = "ready"
        self.call("The ant ate the cake", "now it's faster, steer it the same way")
        for n in range(26):
            self.x += 1.6
            self.walked += 2
            yield
        for n in range(10):
            cake.scale = 1 - n * 0.09
            if n % 3 == 0:
                self.sound("pop")
                self.burst("dust", (cake.x, cake.y - 14), 4)
            yield 0.05
        cake.remove()
        self.ant.pop(1.6)
        yield 0.4
        self.worth = 0.4
        three = []
        for name in ("hat", "mitten", "sneaker"):
            self.thing = Actor(name, TABLE[0], TABLE[1], shadow=False)
            self.thing.pop()
            self.sound("whoosh")
            self.sits(name, 84, 130, 14)
            self.asks("Around the %s!" % name, "stay on the edge")
            # a moment to see where the ant starts again
            self.state = "ready"
            self.ant.pop(1.8)
            self.guides(0)
            yield 0.5
            yield from self.goes_around(8)
            three.append(self.way)
            spray(self, TABLE[0], 180, GOLD, 5)
            self.call()
            self.thing.fly_into(self.thor, 0.3)
            yield 0.25
        self.worth = 1
        self.lamp_off()
        self.call("Pull the chain!", "Space, or click")
        new = [Bent(way) for way in three]
        for bent in new:
            yield from bent.think()
        self.pulled = False
        yield self.until(lambda: self.pulled, 2)
        self.light(True)
        self.push += 90
        self.drawn += 3
        self.goal(self.drawn, 8)
        self.call("Three in a row!", "%d%% on the edge" % round(100 * sum([way.gold() for way in three]) / 3))
        light = Actor(None, 230, 124, shines=240, shadow=False)
        self.high = 70
        for n, bent in enumerate(new):
            bent.hang((78, 222, 386)[n], (116, 130, 114)[n])
            self.run(becomes(self, bent.frame, GOLD, bent.lay))
            yield 0.2
        self.cheer(self.friends, 1)
        yield 1.5
        light.remove()
        for bent in new:
            bent.remove()
        self.pictures.extend(new)

    def flies_off(self, dragon):
        self.sound("wings")
        yield dragon.toss(-110, 150, 0.9, 60)
        dragon.remove()

    def each_other(self):
        """The artist sits down in the light and draws him at the same time. When he looks up, hold still."""
        self.artist.alpha = 0
        self.high = 36
        self.thing = self.a_voice(Actor("artist_down", TABLE[0], 240, z=8, shadow=False), 96, 106)
        self.thing.pop()
        self.asks("Now draw each other", "stop when he looks up")
        yield 1
        self.sits("artist_up", 46, 80, 5, 12, 232)
        self.spikes = 0
        self.run(self.talk("artist"))
        self.run(self.watched(self.way))
        yield from self.goes_around(30)
        self.looks = False
        # what the artist drew: him, with a spike for every time he moved
        his = Way("panther", 0, 0)
        for n in range(1, len(his.off)):
            his.off[n] = random.uniform(-3, 3)
        for n in range(self.spikes):
            spot = random.randint(10, len(his.off) - 12)
            for k in range(6):
                his.off[spot + k] = 24
        his.at = len(his.dots)
        self.high = 90
        yield from self.reveal("Neither of you peeked", 3.4, Bent(his))

    def watched(self, way):
        for n in range(6):
            was = way.at
            yield random.uniform(1.2, 2.1)
            if way is not self.way or self.state not in ("walk", "falls"):
                return
            self.looks = True
            self.hold_still("Hold still!", "he's looking at you")
            self.thing.picture = "artist_up"
            self.thing.voice.say("Hold still.", 1.2, big=True)
            self.sound("tap")
            yield 0.85                         # everybody needs a moment to see it and to let go
            moved = False
            for k in range(random.randint(40, 65)):
                moved = moved or self.state == "walk" and self.wants() != (0, 0)
                yield
            self.looks = False
            self.goes_on()
            self.thing.picture = "artist_down"
            if self.state == "rest":
                return
            if moved:
                self.spikes += 1
                for k in range(way.at, min(len(way.dots), way.at + 5)):
                    way.off[k] = 18
                self.thing.voice.say("You moved!", 1, big=True)
            elif way.at > was + 5:
                self.score += 16
                self.float("Good hold!", (self.x + (60 if self.x > self.thing.x else -60), max(104, self.y - 20)), "good")

    def everybody(self):
        """All three of them want to be in one picture. By now everybody has the captain's cold."""
        self.light(False)
        self.thunder()
        self.high, self.artist.alpha = 90, 0
        if self.shown:
            self.shown.remove()
            self.shown = None
        x, low = TABLE[0], 232
        captain = self.a_voice(Actor("walrus_low", x + LOW["walrus_low"][0], 239, z=7, shadow=False), -112, 64)
        artist = self.a_voice(Actor("artist_low", x + LOW["artist_low"][0], 240, z=8, shadow=False), 92, 72)
        yield 0.7
        self.light(True)
        self.push += 60
        self.call("They want one with everybody")
        for who in (captain, artist):
            who.pop(1.15)
        yield 0.5
        dx, up = LOW["dragon_awake"]
        dragon = self.a_voice(Actor("dragon_awake", -90, 150, shadow=False), -104, 50)
        self.sound("wings")
        yield dragon.toss(x + dx, low - up, 0.8, 60)
        dragon.y, dragon.z = 241, 241 - low + up
        captain.thump(5)
        self.shake(4, 0.2)
        self.sound("hull")
        yield 0.3
        self.three = [captain, artist, dragon]
        self.thing = captain
        self.sits("together", 54, 96, 6, 12, low)
        self.asks("Walk around all three", "let go at every sneeze")
        self.run(self.talk("together"))
        self.run(self.cold(self.way, [(0.16, captain, True), (0.46, dragon, True), (0.78, artist, True)]))
        yield from self.goes_around(26)
        yield from self.reveal("Everybody's on it", 3)
        self.lamp_off()
        for who in self.three:
            who.remove()
        self.three = []

    def the_wall(self):
        """The storm is over. He pulls his pictures in on a long rope, and he pins the ribbon on the most crooked one."""
        self.easel.alpha = self.pencil.alpha = 0
        self.easel_light.x = ROPE - 24
        self.high, self.artist.alpha = 90, 1
        show = [bent for bent in self.pictures if bent.name in ABOUT]
        best = max([bent for bent in show if bent.name != "panther"], key=lambda bent: bent.crooked())
        # the last one is the one that wins, and the first one he ever drew only comes when it does
        show = [bent for bent in show if bent is not best and bent.name != "cactus"] + [best]
        # the ones who sat for him came to look
        captain = self.a_voice(Actor("walrus", 66, 372, shadow=False), 84, 160)
        dragon = Actor("dragon_awake", 262, 326, shadow=False, flip=True)
        for friend, x in zip(self.friends, (462, 506, 548)):
            friend.x, friend.face = x, "north-west"
        self.thor.x, self.thor.face = ROPE - 10, "west"
        self.puller = Actor("hang_clean", ROPE - 10, THOR[1], flip=True, alpha=0, shadow=False)
        self.rope = [Line([], "#2a1a1c", 6), Line([], "#a87a4c", 4), Line([], "#6b4a35", 4)]
        yield 0.5
        self.light(True)
        # the rest stays dark, so every picture comes out of the dark into the light
        self.darkness, self.shine.shines = 0.62, 0
        spots = [Actor(None, x, y, shines=far, shadow=False) for x, y, far in ((320, 118, 215), (66, 246, 84), (268, 292, 84))]
        self.call("Pull your pictures in!", "Space or click, and take your time")
        self.tip = KeyPlate("space", "Pull", x=ROPE - 52, y=170)
        self.line, self.runs, self.tug = 0, 0, 9
        # one of the fast ones hangs behind the winner, or that side of the wall is empty in the end
        fast = max([bent for bent in self.pictures if bent.name in ("hat", "mitten", "sneaker")], key=lambda bent: bent.crooked())
        rope, home = show + [fast], 320
        for n, bent in enumerate(rope):
            home += bent.half() + (rope[n - 1].half() + 40 if n else 24)
            bent.home = home
        told = None
        for n, bent in enumerate(show):
            yield from self.pulls_in(bent, rope, 0 if n else -1.2)
            if n == 1:
                self.sound("laugh")
            spray(self, 320, MIDDLE, GOLD, 6, 90)
            bent.frame.flash()
            who = {"walrus": captain.voice, "panther": self.artist, "artist_up": self.artist}.get(bent.name, self.friends[1 + n % 2])
            if told:
                told.hush()
            who.say(ABOUT[bent.name], 1.7, big=True)
            told = who
            if bent.name == "walrus":
                captain.hop(16)
            elif bent.name == "dragon":
                self.run(self.fire_up(dragon))
            for friend in self.friends:
                friend.hop(12)
            yield from self.hangs_there(rope, bent.home, 0.55)
        told.hush()
        yield from self.pins_it(best, rope, dragon, captain)
        for spot in spots:
            spot.remove()
        self.finish("Pencils down!", "You never looked at your paper.", "The ribbon goes to %s." % WINS[best.name])

    def pulls_in(self, bent, rope, idle):
        """Every Space is one pull on the rope. Big pictures are heavy, and when he doesn't pull, the others do."""
        kick = clamp(640 - 1.2 * bent.half(), 400, 540)
        while True:
            dt = self.dt
            idle += dt
            left = bent.home - self.line
            self.tip.show("space", "Pull", now=left > 64 and self.tug > 0.34)
            # a pull in the last bit is kept for the next one, or whoever hammers pulls everything past its place
            if left > 64 and (self.pulled or idle > 1.3):
                self.runs = min(760, self.runs + (kick if self.pulled else 700))
                self.pulled, idle, self.tug = False, 0, 0
                self.pulls += 1
                self.sound("rope")
            self.all_hang(rope, bent.home, dt)
            if left < 12 and self.runs < 170:
                return
            yield

    def all_hang(self, rope, home, dt):
        """The rope runs on by itself for a bit, and the last bit every picture slides into its place."""
        was, left = self.runs, home - self.line
        self.runs -= self.runs * 2.5 * dt
        if left < 64:
            self.runs += (left * 34 - self.runs * 9) * dt
        self.line += self.runs * dt
        if self.line > home + 14:
            self.line, self.runs = home + 14, min(0, self.runs)
        for bent in rope:
            self.hangs(bent, 320 - bent.home + self.line, self.runs - was, dt)
        self.pulls_down(dt)

    def hangs(self, bent, x, jerk, dt):
        """It only exists while you can see it."""
        if x > 660 + bent.half():
            if bent.hook:
                bent.remove()
        elif x > -20 - bent.half():
            if not bent.hook:
                bent.ropes_up(x)
            bent.swings(x, jerk, dt)

    def hangs_there(self, rope, home, seconds):
        for n in range(round(seconds * 60)):
            self.all_hang(rope, home, self.dt)
            yield

    def pulls_down(self, dt):
        """Thor jumps up, grabs the rope and comes down with it."""
        self.tug += dt
        k = min(1, self.tug / 0.34)
        self.puller.alpha, self.thor.alpha = (1, 0) if k < 1 else (0, 1)
        self.puller.z = 46 * (1 - k * k)
        hand = THOR[1] - (76 + self.puller.z if k < 1 else 34)
        self.rope[0].points = self.rope[1].points = [(ROPE, -20), (ROPE, hand), (ROPE + 3, 240), (ROPE - 1, 284)]
        if k == 1 and abs(self.runs) < 1 and self.rope[2].points:
            return
        dots = []
        for n in range(20):
            y = -20 + (n * 16 + self.line) % 304
            if y < 278:
                dots += [(ROPE, y), (ROPE, y + 4), None]
        self.rope[2].points = dots

    def pins_it(self, best, rope, dragon, captain):
        """The ribbon swings over the picture, and where he presses, it stays."""
        self.call("Pin the ribbon on it!", "Space or click, it looks good anywhere")
        ribbon = Actor("ribbon", 320, 290, z=290 - MIDDLE, joint="middle", layer="air", shadow=False, scale=1.2)
        ribbon.pop(1.5)
        self.sound("whoosh")
        self.tip.show("space", "Pin it")
        across, down, t = best.across * 0.4, best.down * 0.32, 0
        self.pulled = False
        while not self.pulled and t < 5:
            t += self.dt
            ribbon.x, ribbon.z = 320 + across * math.sin(2.3 * t), 290 - MIDDLE - down * math.sin(3.7 * t + 0.4)
            ribbon.angle = 26 * math.sin(3.1 * t + 1)
            self.all_hang(rope, best.home, self.dt)
            yield
        self.tip.show()
        for n in range(6):
            ribbon.scale = 1.9 - 0.15 * n
            yield
        x, y, lean = ribbon.x, 290 - ribbon.z, ribbon.angle
        ribbon.layer = None
        best.hook.attach(ribbon, x - 320, y - HOOK)
        best.push += 70 if x < 320 else -70
        self.sound("board")
        self.sound("clap_hall")
        self.darkness = 0.4
        self.shake(5, 0.25)
        self.burst("stars", (x, y), 10)
        self.burst("confetti", (320, 90), 26)
        best.frame.flash()
        self.run(self.fire_up(dragon))
        self.artist.say("Even the ribbon is crooked. Perfect." if abs(lean) > 7 else "At least the ribbon is straight.", 2.6, big=True)
        self.cheer(self.friends + [self.thor, captain], 2)
        yield from self.hangs_there(rope, best.home, 2.8)

    def fire_up(self, dragon):
        """It likes the winner."""
        yield 0.5
        dragon.hop(12)
        self.sound("burner")
        flame = Actor("flame", dragon.x + 78, dragon.y + 2, z=38, joint="left", flip=True, layer="air", shadow=False, shines=110)
        for n in range(36):
            flame.scale = 0.4 + 0.7 * math.sin(n / 36 * 3.14)
            yield
        flame.remove()
