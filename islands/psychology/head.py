"""The seven places in Thor's head, from his eye down to his paw. Every one has its own light and one thing that's new."""
import math
import random

from minigame import Actor, Words, clamp, distance
from way import HASTY, Arm, Cell, Drift, Lane, Way

APART = 4587      # from the start of one place to the next. every picture starts at its left edge again after so many steps
Q, L = 0.48, 0.95      # a short wait and a long one. short short short long


class Place:
    """One place in the head. set_up() builds it, and leave() takes away everything it brought."""
    back = "nerves"           # the picture behind it
    tree = "cell_violet"      # what its cells look like
    near = None               # what goes by right in front of us
    tint = None               # and its color
    air = ("gold_spark", 6, 9, -8)      # what floats around in there: which pictures, how many, how fast to the side and down, how fast it turns
    spot = 0, 0               # where it is in the small brain
    cap = 99                  # whoever has been in here this long goes on with the last cell
    slower = 1                # how fast the pencil falls meanwhile
    safe = False              # True is so far along that the pencil can't land any more
    stays = False             # True goes on in the same place as the one before

    def __init__(self, game, start):
        self.game, self.start = game, start
        self.mine = []
        self.time = 0
        self.was = None
        self.ride = None
        self.drift = Drift(self, self.air[0].split(), *self.air[1:])
        self.close = [self.add(Actor(self.near, 0, 314, layer="air", shadow=False, flip=i == 1, tint=self.tint)) for i in range(2 if self.near else 0)]
        self.set_up()

    def add(self, thing):
        self.mine.append(thing)
        return thing

    def way(self, rows, first=(225, 180), **more):
        """Builds the cells. Every row is how far to the right, how high up, and what its arm does."""
        x, y = self.start + first[0], first[1]
        cells = [Cell(self, x, y, *rows[0][2:])]
        for i, row in enumerate(rows[1:]):
            x, y = x + rows[i][0], rows[i][1]
            cells.append(Cell(self, x, y, *row[2:]))
        cells.append(Cell(self, x + rows[-1][0], rows[-1][1]))
        return Way(self, cells, **more)

    # what happens in there. a place writes the ones it needs
    def set_up(self): pass
    def lands(self, cell, n): pass
    def misses(self, cell): pass
    def fired(self, cell): pass
    def gap(self, lane, n): pass
    def bumps(self, thor): return 0

    def press(self):
        self.ride.press()

    def through(self):
        return self.ride.done

    def look(self):
        """How far the view should have moved."""
        return max(self.start, self.game.thor.x - 235)

    def update(self, dt):
        self.time += dt
        self.ride.update(dt)
        self.drift.update(dt)
        cam = self.game.camera
        if self.close and cam != self.was:
            self.was = cam
            for i, a in enumerate(self.close):
                a.x = round(cam - 364 + (688 * (1 - i) - (cam - self.start) * 0.6) % 1376, 1)

    def run(self):
        """Goes on until he's through, or until the pencil has landed."""
        while not self.through() and not self.game.landed:
            if self.time > self.cap and getattr(self.ride, "on", 0) >= 4 and not self.ride.flies and len(self.ride.cells) - self.ride.on > 2:
                self.cap = 999
                self.ride.shorten()
            yield
        yield 0.25

    def leave(self):
        for thing in self.mine:
            thing.remove()


class Eye(Place):
    """Everything is slow in here, so he finds out how it works."""
    back, tree, near, hasty = "eye", "cell_violet", "near_eye", False
    spot = 4, 40
    ROWS = [(145, 178, "sway", 1.0, 30, 2.6), (140, 140, "sway", 0.85, 36, 2.4), (145, 125, "sway", 0.8, 42, 2.3), (150, 158, "sway", 0.75, 46, 2.2)]

    def set_up(self):
        self.ride = self.way(self.ROWS, first=(232, 196), ring=True)
        self.game.call("Wait for your arm, then jump!", "Space or a click, when it points at the next cell.")
        # under him, because his arm is everywhere else
        self.game.show_key("space", self.add(Actor(None, self.start + 232, 270, shadow=False)))

    def lands(self, cell, n):
        self.hasty = False
        self.game.call("Wait for your arm, then jump!", "In your eye everything is upside down.")

    def misses(self, cell):
        self.hasty = self.ride.tries >= HASTY
        if self.hasty:
            self.game.call("Don't press yet.", "Wait until your arm points at the ring.")
        else:
            self.game.call("Wait for your arm, then jump!", "Too %s. Press when it points at the ring." % ("late" if self.ride.late else "early"))

    def update(self, dt):
        Place.update(self, dt)
        ride = self.ride
        if self.hasty and not ride.flies and ride.out <= 0 and ride.age >= ride.cell.lead:
            self.hasty = False
            self.game.call("Press now!", "Your arm points at the ring.")


class FastLane(Place):
    """A nerve with sleeves on it. Nothing to aim at, only the beat."""
    back, near = "lane", "near_nerves"
    spot, air, tint = (24, 34), ("gold_spark", 6, -240, 0), "#6f86e0"

    def set_up(self):
        self.ride = Lane(self, self.start + 150, 190, 15, 0.5, 0.29)
        self.sign = self.add(Words("2 miles an hour", 0, 250, size=2, plate=True))
        self.game.call("Press on every gap!", "Every right one makes you faster.")

    def look(self):
        return max(self.start, self.game.thor.x - 200)

    def gap(self, lane, n):
        fast = 2 + round(min(1, lane.good / 11) * 240)
        self.sign.text = "%d miles an hour" % fast
        self.sign.pop(1.2)
        if lane.good == 6:
            self.game.fade("streaks", 1, 1)
            self.game.call("Press on every gap!", "Some nerves outrun a race car.")

    def update(self, dt):
        Place.update(self, dt)
        self.sign.x = self.game.thor.x


class Sight(Place):
    """The back of the head puts the picture together: first the lines, then how far away it is, the colors and what moves."""
    back, tree, near = "nerves_dark", "cell_violet", "near_nerves"
    spot, cap, tint = (56, 28), 24, "#55508c"
    ROWS = [(125, 158, "sway", L, 50, 2.6), (120, 127, "sway", Q, 50, 1.9), (125, 149, "sway", Q, 52, 1.9), (125, 182, "round", Q, 360, 1.9),
            (145, 214, "sway", L, 52, 2.6), (125, 231, "round", Q, 360, 1.9), (125, 202, "sway", Q, 52, 1.9), (150, 165, "round", Q, 360, 1.9),
            (125, 133, "big", 0, 5), (125, 117, "sway", L, 54, 2.6), (125, 143, "round", Q, 360, 1.9), (125, 176, "sway", Q, 54, 1.9),
            (145, 213, "round", Q, 360, 1.9), (125, 191, "sway", L, 55, 2.6), (140, 160, "round", Q, 360, 1.9)]
    # after which cell, which picture, and what these cells are for
    PARTS = [(3, "nerves_lines", "These cells only see lines."), (6, "nerves_gray", "These ones see what's near and what's far."),
             (10, "nerves", "These ones see colors."), (12, None, "And these only see what moves.")]

    def set_up(self):
        self.ride = self.way(self.ROWS, first=(225, 190))
        self.parts = 0
        self.lamps = []
        self.game.call("Light up the picture! (0 of 4)", "You see with the back of your head.")

    def lands(self, cell, n):
        while self.parts < 4 and n >= self.PARTS[self.parts][0]:
            _, picture, words = self.PARTS[self.parts]
            self.parts += 1
            if picture:
                self.game.fade(picture, 1, 0.5)
                if picture == "nerves":
                    for a in self.close:
                        a.tint = None
            else:
                self.moves()
            self.game.call("Light up the picture! (%d of 4)" % self.parts, words)
            self.game.sound("lamp_on")
        if cell.kind == "big":
            self.game.show_key("space", self.game.thor)
            self.game.call("Press fast until it lets go!", "A cell only fires at -55 millivolts.")

    def fired(self, cell):
        self.game.call("Light up the picture! (%d of 4)" % self.parts, "It's always all or nothing.")

    def moves(self):
        """All at once it's snowing petals."""
        for a in self.drift.all:
            a.remove()
        self.drift = Drift(self, ["petal", "blossom"], 12, -50, 46, 120)
        self.game.petals.puff(self.game.thor.x, self.game.thor.y, 12, 200)


class Memory(Place):
    """The cells bloom once, one after the other, and then he has to find the same way in the dark."""
    back, tree, near = "cave", "cell_green", "near_cave"
    spot, cap = (32, 38), 18
    ROWS = [(74, y, "round", 0.72, 360, 2.3) for y in (232, 170, 170, 146, 146, 170)]

    def set_up(self):
        self.start += 160       # further to the right, where the sea horse is
        self.game.camera = self.start
        self.ride = self.way(self.ROWS, first=(50, 232), skips=False, ahead=7)
        self.ride.stuck = True
        self.lid = self.add(Actor("eyelid", self.start + 590 - 48, 172, joint="middle", layer="floor", shadow=False))
        for c in self.ride.cells:
            c.tree.scale = 0.8
        self.game.call("Remember the way!", "About seven things fit.")
        self.game.run(self.show())

    def look(self):
        return self.start

    def show(self):
        cells = self.ride.cells
        yield 0.3
        for c in cells[1:]:
            c.tree.picture = "cell_green_bloom"
            c.tree.pop(1.2)
            self.game.sound("blooms")
            yield 0.36
        yield 0.35
        for c in cells[1:]:
            c.tree.picture = "cell_green"
            c.tree.alpha = 0
        self.ride.age = 0
        self.ride.stuck = False
        self.game.call("The same way again, in the dark!", "This is the hippocampus. It saves new memories.")

    def misses(self, cell):
        cell.tree.alpha = 0.55

    def lands(self, cell, n):
        if n == 4:
            self.game.call("The same way again, in the dark!", "Hippocampus means sea horse.")
        if n == len(self.ride.cells) - 1:
            self.lid.alpha = 0
            self.game.burst("sparks", (self.lid.x, self.lid.y), 8)
            self.game.sound("blow")


class Fear(Place):
    """Something black comes after him and puts out every tree. Every miss lets it come closer."""
    back, tree, near = "canyon", "cell_red", "near_canyon"
    spot, cap, air = (26, 42), 23, ("red-leaf thin-leaf curled-leaf", 7, 230, 40, 300)
    HIGH = 207, 234, 202, 165, 133, 118, 144, 181, 214, 231, 199, 162, 130, 118, 147, 185, 219, 187
    ROWS = [(150 if i % 4 == 0 else 130, y, "sway" if i % 4 == 0 else "round", L if i % 4 == 0 else Q, 56 if i % 4 == 0 else 360, 2.6 if i % 4 == 0 else 1.8) for i, y in enumerate(HIGH)]

    def set_up(self):
        self.ride = self.way(self.ROWS, first=(240, 180))
        self.smoke = self.add(Actor("smoke", self.start - 160, 290, layer="air", shadow=False))
        self.lead = 1.9         # so many cells it's behind him
        self.blanked = 9999     # when he got caught, and then the line says so for a while
        self.beat = 0
        self.game.call("Get away before it all goes blank!", "What if you forget it all?")

    def lands(self, cell, n):
        self.lead = min(1.7, self.lead + 0.3)
        if n == 4 or n > 4 and self.game.time > self.blanked + 4:
            self.blanked = 9999
            self.game.call("Get away before it all goes blank!", "This is the amygdala. It sounds the alarm.")

    def misses(self, cell):
        self.lead -= 0.7

    def update(self, dt):
        Place.update(self, dt)
        ride, smoke = self.ride, self.smoke
        self.lead -= dt * 0.16
        goal = ride.cell.x - 80 - self.lead * 105
        smoke.x += (goal - smoke.x) * min(1, dt * 3)
        smoke.y = 296 + math.sin(self.time * 2.4) * 5
        for c in ride.cells[max(0, ride.on - 4):ride.on]:
            if c.lit and c.x < smoke.x + 60:
                c.wither()
                c.tree.tint = "#4a4048"
        self.beat -= dt
        if self.beat <= 0:
            near = clamp(self.lead / 1.7, 0, 1)
            self.beat = 0.36 + 0.5 * near
            self.game.sound("heartbeat")
        if self.lead < 0.35 and not ride.done and not ride.flies:
            self.caught()

    def look(self):
        return max(self.start, self.game.thor.x - 300)

    def caught(self):
        """For a moment there's nothing at all, and then he's two cells further."""
        self.lead = 1.7
        self.game.blank(0.6)
        self.game.fall += 2
        self.blanked = self.game.time
        self.game.call("Get away before it all goes blank!", "Blank. That cost two seconds.")
        ride = self.ride
        ride.tries = 1
        ride.flies = None
        ride.land(min(ride.on + 2, len(ride.cells) - 1), False)


class Deciding(Place):
    """The front of the head. Lunch, sleep and a goose get in the way, and then he needs the right answer."""
    back, tree, near = "terrace", "cell_gold", "near_terrace"
    spot, cap, air = (6, 22), 17, ("petal blossom", 7, -46, 30, 140)
    ROWS = [(140, y, "round", 0.62, 360, 2.0) for y in (160, 136, 158, 190, 166, 192, 158, 172)]
    WAITS = [None, "dream_donut", "dream_pillow", "dream_goose", None, "dream_clock", "dream_donut", "dream_pillow", None]
    SAYS = {"dream_donut": "Donuts!", "dream_pillow": "Yawn!", "dream_clock": "Hurry!", "dream_goose": "Honk!"}

    def set_up(self):
        self.ride = self.way(self.ROWS, first=(225, 178))
        cells = self.ride.cells
        self.things = []
        for i, name in enumerate(self.WAITS):
            if name and i < len(cells) - 1:
                a = self.add(Actor(name, (cells[i].x + cells[i + 1].x) / 2, 0, joint="middle", shadow=False))
                a.way, a.name, a.turned = i, name, i * 1.3
                self.things.append(a)
        self.game.call("Which part saves new memories?", "Get past what else is on his mind.")

    def update(self, dt):
        Place.update(self, dt)
        ride = self.ride
        for a in self.things:
            c, to = ride.cells[a.way] if a.way < len(ride.cells) else None, ride.cells[a.way + 1] if a.way + 1 < len(ride.cells) else None
            if not to:
                a.alpha = 0
                continue
            # it goes round and round across his way. it's a little faster or slower so it's out of the way when the arm points right
            fast = (0.8 if ride.flies else 1.5) * math.pi * self.game.easy
            if a.way == ride.on and not ride.flies and ride.out <= 0:
                left = (c.lead - ride.age) % c.turn / self.game.easy
                if left > 0.05:
                    free = math.pi / 2 + math.pi * round((a.turned + fast * left) / math.pi - 0.5)
                    fast = (free - a.turned) / left
            a.turned += fast * dt
            turn = a.turned
            dx, dy = to.x - c.x, to.y - c.y
            far = math.sqrt(dx * dx + dy * dy)
            along, up = math.cos(turn) * 24 / far, math.sin(turn) * 62 / far
            a.x, a.y = (c.x + to.x) / 2 + dx * along - dy * up, (c.y + to.y) / 2 + dy * along + dx * up
            a.angle = self.time * 60 if a.name == "dream_donut" else math.sin(self.time * 5) * 14

    def bumps(self, thor):
        for a in self.things:
            if a.way == self.ride.on and a.alpha and distance(a, thor) < 27:
                a.pop(1.4)
                self.game.float(self.SAYS[a.name], (a.x, min(a.y, thor.y) - 50))
                self.game.sound("gull" if a.name == "dream_goose" else "aww")
                return 0.8
        return 0


class Lamps:
    """Four paper lamps round the last cell. The arm goes from one to the next, and the one it points at lights up."""

    def __init__(self, place, cell):
        self.place, self.game, self.cell = place, place.game, cell
        self.turn = -75
        self.flies = None
        self.out = 0
        self.done = False
        self.arm = Arm(place)
        self.lamps = []
        for word, dx, dy in place.LAMPS:
            a = place.add(Actor("paper_lantern", cell.x + dx, cell.y + dy, joint="middle", shadow=False, tint="#8d7c84", swings=4))
            a.word, a.way = word, math.degrees(math.atan2(dy, dx))
            place.add(Words(word, a.x, a.y + 53, size=2, plate=True))
            a.pop(1.4)
            self.lamps.append(a)

    def at(self):
        """The lamp the arm points at, or None."""
        for a in self.lamps:
            if a.alpha == 1 and abs((self.turn - a.way + 180) % 360 - 180) < 19:
                return a

    def into(self):
        """In how many seconds it points at the right one."""
        return ((self.lamps[2].way - self.turn + 40) % 360 - 40) / (135 * self.game.easy)

    def press(self):
        if self.done or self.flies or self.out > 0:
            return
        a = self.at()
        way = math.radians(a.way if a else self.turn)
        self.flies = math.cos(way), math.sin(way), a
        self.went = 0
        self.arm.hide()
        self.game.light.leaps(*self.flies[:2])
        self.game.sound("whoosh")

    def update(self, dt):
        thor, c = self.game.thor, self.cell
        if self.done:
            return
        if self.flies:
            dx, dy, a = self.flies
            thor.x += dx * 430 * dt
            thor.y += dy * 430 * dt
            self.went += 430 * dt
            self.game.light.leave()
            if a and distance(thor, a) < 20 or self.went > 165:
                self.lands(a)
            return
        if self.out > 0:
            self.out -= dt
            return
        thor.x += (c.x - thor.x) * min(1, dt * 14)
        thor.y += (c.y - thor.y) * min(1, dt * 14)
        self.game.light.rests(dt)
        was = self.at()
        self.turn += 135 * self.game.easy * dt
        now = self.at()
        self.arm.points(c.x, c.y, self.turn)
        if now and now is not was:
            self.game.sound("lantern")
            now.pop(1.2)
        for a in self.lamps:
            a.tint = None if a is now else "#8d7c84"

    def lands(self, a):
        self.flies = None
        if a is self.lamps[2]:
            self.done = True
            a.tint = None
            a.pop(1.6)
            self.game.petals.puff(a.x, a.y, 14, 190)
            self.game.hit()
            return
        self.out = 0.35
        self.game.light.lands()
        self.game.easy = max(0.6, self.game.easy * 0.9)
        self.game.missed()
        if a:
            # a wrong one goes out for good, so everybody finds the right one in the end
            a.wiggle()
            a.alpha = 0.35
            self.game.float("Nope!", a)


class Answer(Place):
    """Four lamps, four words. He was in the right place half a minute ago."""
    back, tree, spot, stays = "terrace", "cell_gold", (6, 22), True
    air, safe = ("petal blossom", 7, -46, 30, 140), True
    LAMPS = [("Amygdala", -122, -58), ("Cerebellum", 122, -58), ("Hippocampus", -122, 46), ("Spinal cord", 122, 46)]

    def set_up(self):
        for a in self.game.place.things:
            a.glide(a.x, -60, 0.6)          # nothing on his mind any more but the question
        self.ride = Lamps(self, self.game.place.ride.cell)
        self.game.call("Which part saves new memories?", "Jump when it points at the right one.")

    def look(self):
        return self.ride.cell.x - 320


class Shaft(Place):
    """The cell that moves his right paw, and then all the way down his back."""
    back, tree, spot, slower = "shaft", "cell_gold", (40, 12), 0.5
    air, safe = ("petal gold_spark", 8, 0, -210, 160), True

    def set_up(self):
        x = self.start + 320
        self.walls = [self.add(Actor("shaft_wall", x, -20, joint="middle", layer="floor", shadow=False, angle=180 * i, flip=i == 1)) for i in range(2)]
        self.ride = Way(self, [Cell(self, x, 160, "big", 0, 12)])
        self.ride.idle = 0
        self.ride.told(self.ride.cell)
        self.went = 0
        self.scroll()
        self.game.show_key("space", self.game.thor)
        self.game.call("Press fast until it lets go!", "The left half moves his right paw.")

    def look(self):
        return self.start

    def through(self):
        return self.ride.done and isinstance(self.ride, Lane)

    def scroll(self):
        for i, wall in enumerate(self.walls):
            wall.z = -20 - (150 + (i * 380 - self.went + 370) % 760 - 370)

    def update(self, dt):
        Place.update(self, dt)
        ride = self.ride
        if ride.done and isinstance(ride, Way):
            cell = ride.cell.tree
            cell.glide(cell.x, -120, 0.5)
            ride.number.alpha = 0
            self.ride = Lane(self, self.start + 320, 145, 26, 0.42, 0.2, 100, down=True)
            self.game.call("Down to the paw!", "Press on every gap, faster and faster.")
        elif not isinstance(ride, Way):
            self.went = (ride.n + max(0, ride.part)) * 100
            self.drift.dy = -90 / ride.long
            for bead in ride.beads:
                bead.tint = "#ffdc8c" if bead.y < ride.y else None
            self.scroll()

    def gap(self, lane, n):
        if n % 6 == 0:
            self.game.shake(2, 0.15)
        if n == 12:
            self.game.call("Down to the paw!", "This is the spinal cord.")


PLACES = [Eye, FastLane, Sight, Memory, Fear, Deciding, Answer, Shaft]
