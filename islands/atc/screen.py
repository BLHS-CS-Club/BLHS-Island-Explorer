"""The little game on the big screen. Thor runs to the flag by himself, the way the code says."""
import random

from minigame import Actor, Box, Words, pictures

# the places the little game can be in. Each one has a painting with the same name
WORLDS = ("beach", "jungle", "harbor", "snow")
# thirteen pieces of ground for the top row of each world, and thirteen for the row under it
pictures("ground.png", 32, 38, [world + row + str(n) for world in WORLDS for row in ("-top-", "-under-") for n in range(13)])
pictures("props.png", 84, 72, """beach-box jungle-box harbor-box snow-box wave wave-2 flag flag-2 flag-3
    red-light green-light rolling-barrel gate white-duck white-duck-hop sitting-duck falling-duck king-duck
    beetle beetle-2 beetle-hop beetle-down beetle-front crab crab-2 shell beach-grass sandcastle
    parrot parrot-up parrot-down fern jungle-flower idol rope fish-barrel ship-lamp pelican anchor
    snowman snowy-pine fox skis berries""")
# what stands around in each world, and the animal that lives there
STUFF = {
    "beach": ("beach-grass", "sandcastle", "shell"),
    "jungle": ("fern", "idol", "jungle-flower"),
    "harbor": ("rope", "ship-lamp", "fish-barrel"),
    "snow": ("snowy-pine", "snowman", "berries"),
}
ANIMALS = {"beach": ("crab", "crab-2"), "jungle": ("parrot", "parrot"), "harbor": ("pelican", "pelican"), "snow": ("fox", "fox")}
FLAG = ("flag", "flag-2", "flag-3", "flag-2")

# where the screen is on the wall, how big a block is, and how many fit across
LEFT = 20
TOP = 54
BOTTOM = 246
TILE = 32
ACROSS = 12
RIGHT = LEFT + TILE * ACROSS
MIDDLE = (LEFT + RIGHT) / 2
# how far down the ground is, and how much air is over it
FLOOR = 226
AIR = FLOOR - TOP
# how high he can jump before his ears touch the top of the screen
TOP_JUMP = 104
# how big Thor is when he runs into things
TALL = 56
HALF = 9
# this fast he can't stop at the flag any more
TOO_FAST = 8
# how many steps late or early a jump still counts
LATE = 6
# half as wide as it is, where its bottom is and where its top is, for the things he can stand on
CRATE = (16, 0, 32)
DUCK = (8, 2, 15)
AFLOAT = (8, 2, 18)
PLANK = (32, 4, 12)
# how many steps the light stays the same
LIGHT = 150


class Screen:
    """One room, drawn with letters. The last row is the ground.

    T Thor   F the flag   C a box   D a duck   # ground   ~ water   | a gate   = a plank that moves   L a light
    """

    def __init__(self, game, room, world="beach", builds=None, ruler=False, bridges=False, tidy=False, **more):
        self.game = game
        self.world = world
        self.box = world + "-box"
        # turns the numbers in the code into the places for the crates
        self.builds = builds
        # True when the numbers on the ground are what it's about
        self.ruler = ruler
        # what the code can change
        self.speed = 3
        self.jump = 0
        self.jumps = 1
        self.gravity = 3
        self.ducks = 0
        self.deletes = "duck"
        self.stops = None
        self.sign = ">="
        self.turns = 0
        self.rise = self.gap = self.rows = self.across = 1
        self.runs_on = None
        self.catch = None
        self.bridge = None
        # True when ducks that don't fit on the water stay away
        self.tidy = tidy
        # what's in the room
        self.blocks = {}
        self.water = []
        self.loose = []
        self.line = []
        self.built = []
        self.pits = []
        self.barrels = []
        self.bugs = []
        self.beetle = None
        self.touches = 0
        # where the mouse sends him
        self.to = None
        # how close he has to be to a duck. With the mouse it's easier, because he has to click every single one
        self.reach = 18
        self.animal = None
        self.flag = self.door = self.plank = self.light = None
        self.won = False
        self.drives = False
        self.away = False
        self.stands = False
        self.rest = 0
        self.gone = None
        self.since = 99
        self.asked = 99
        self.time = 0
        self.sky = Actor(world, MIDDLE, 1, z=1 - BOTTOM, layer="behind", shadow=False)
        self.night = Box(MIDDLE, FLOOR, TILE * ACROSS, AIR, "#1b1d30", layer="behind", alpha=0)
        self.all = [self.night]
        rows = [row + " " * (ACROSS - len(row)) for row in room.strip("\n").split("\n")]
        for r, row in enumerate(rows):
            for c in range(ACROSS):
                if row[c] == "#":
                    self.ground(rows, r, c)
                else:
                    self.put(row[c], c, len(rows) - 2 - r)
        self.dress(rows)
        if bridges:
            self.pits = [self.solid_thing("plank", LEFT + c * TILE + 32, 66, PLANK) for c in range(ACROSS) if self.pit(c) and not self.pit(c - 1)]
        if self.plank:
            c = int((self.plank.x - LEFT) // TILE)
            while self.pit(c):
                c += 1
            self.bank = LEFT + c * TILE
        if ruler:
            for x in (100, 200, 300):
                self.all.append(Words(str(x), LEFT + x, FLOOR + 11, color="#fff4d6", layer="behind"))
        for name, value in more.items():
            self.set(name, value)
        self.back()

    def pit(self, c):
        return 0 <= c < ACROSS and (c, -1) not in self.blocks

    def ground(self, rows, r, c):
        """One piece of ground. The ones next to a hole have an edge on that side."""
        left = c > 0 and rows[r][c - 1] != "#"
        right = c < ACROSS - 1 and rows[r][c + 1] != "#"
        piece = 12 if left and right else 0 if left else 11 if right else 1 + c % 10
        row = "-under-" if r and rows[r - 1][c] == "#" else "-top-"
        high = len(rows) - 2 - r
        self.blocks[c, high] = self.add(self.world + row + str(piece), LEFT + c * TILE + 16, high * TILE, 2)

    def dress(self, rows):
        """Puts a few things from this world where nothing else is, and its animal. They're only there to look at."""
        free = [c for c in range(2, ACROSS - 1) if rows[-1][c] == "#" and all(row[c] == " " for row in rows[:-1])]
        for name, c in zip(STUFF[self.world], free[::4]):
            self.add(name, LEFT + c * TILE + 16, 0, 3).tint = "#cdbfc4"
        if len(free) > 3:
            self.animal = self.add(ANIMALS[self.world][0], LEFT + free[2] * TILE + 16, 0, 3)

    def put(self, what, c, high):
        x = LEFT + c * TILE + 16
        z = high * TILE
        if what == "T":
            # a step in from the edge, so the frame isn't over his back
            self.home = (x + 6, z)
            self.thor = self.add("thor", x + 6, z)
            self.thor.y += 1
        elif what == "F":
            self.flag = self.add("flag", x - 20, z)
        elif what == "D":
            self.loose.append(self.add("white-duck", x, z))
        elif what == "C":
            self.blocks[c, high] = self.add(self.box, x, z)
        elif what == "~":
            self.water.append(self.add("wave", x, z, 1))
        elif what == "|":
            self.door = self.add("gate", x, z, 1)
            self.shut = True
        elif what == "L":
            self.light = self.add("red-light", x, z, 1)
        elif what == "=":
            self.water.append(self.add("wave", x, z, 1))
            self.plank = self.solid_thing("plank", x + 16, z + 20, PLANK)
            self.plank.way = 1

    def add(self, picture, x, z, back=0):
        """One thing on the screen. back is how far behind the others it stands."""
        one = Actor(picture, x, FLOOR - back, z=z - back, layer="behind", shadow=False)
        one.home = (x, z - back)
        one.box = None
        self.all.append(one)
        return one

    def solid_thing(self, picture, x, z, box):
        one = self.add(picture, x, z)
        one.box = box
        self.built.append(one)
        return one

    def clear(self):
        for one in self.all + [self.sky]:
            one.remove()

    # ---- what the code can change

    def set(self, name, value):
        setattr(self, name, value)
        if name == "ducks":
            self.line_up(value)
        elif name == "bridge" and self.pits:
            self.over(0.1)
        elif name == "jumps" and self.stands:
            self.left = value
        elif name in ("rise", "gap", "rows", "across"):
            self.build(self.builds(self))
        if self.away or (self.gone and name == "deletes"):
            # this try was over anyway, so the next one starts right now
            self.back()
            self.rest = 12
        if name == "jump" and self.stands and self.gravity > 0:
            # he jumps where he is, so you can see how high that is
            self.leap()
            self.rest = int(13 * value / self.gravity) + 3

    def build(self, spots):
        """Puts a crate at each of these spots, and takes the ones from before away."""
        old = [b for b in self.built if b.picture == self.box]
        while len(old) > len(spots):
            gone = old.pop()
            self.built.remove(gone)
            self.all.remove(gone)
            gone.remove()
        for i, (x, z) in enumerate(spots):
            if i < len(old):
                old[i].x = LEFT + x
                old[i].z = z
                old[i].home = (LEFT + x, z)
            else:
                self.solid_thing(self.box, LEFT + x, z, CRATE).hop(14)

    def line_up(self, n):
        """Ducks across the water, one after the other, and then on top of each other behind it."""
        while len(self.line) > n:
            gone = self.line.pop()
            self.built.remove(gone)
            self.all.remove(gone)
            gone.remove()
        while len(self.line) < n:
            i = len(self.line)
            start = self.water[0].x - 8
            wide = len(self.water) * 2
            if i >= wide and self.tidy:
                break
            if i < wide:
                duck = self.solid_thing("duck", start + i * 16, -18, AFLOAT)
                if self.tidy:
                    # he walks on these, and the white ones are the ones to catch
                    duck.tint = "#a89aa0"
            else:
                i -= wide
                duck = self.solid_thing("duck", start + (wide + i // 8) * 16, i % 8 * 14 - 6, DUCK)
            duck.hop(14)
            self.line.append(duck)
        if n >= 30:
            self.game.broke("Too many ducks.")

    @property
    def pace(self):
        """How far he goes in a step. The slowest he can be is still fast enough to play with."""
        n = abs(self.speed)
        if not n:
            return 0
        far = 2.4 + 0.5 * n if n < TOO_FAST else n + 1
        return far if self.speed > 0 else -far

    # ---- starting over

    def back(self):
        """Puts everything back where it was and starts Thor from the beginning."""
        t = self.thor
        t.alpha = 1
        t.angle = 0
        t.flip = False
        t.face = "east"
        for one in self.all:
            if one is not self.night and isinstance(one, Actor) and not isinstance(one, Words):
                one.x, one.z = one.home
                one.alpha = 1
                one.fall = None
        self.night.alpha = 0
        self.sky.z = 1 - BOTTOM
        for b in self.barrels:
            self.all.remove(b)
            b.remove()
        self.barrels = []
        self.up = 0
        self.rest = 20
        self.stands = True
        self.tried = False
        self.away = False
        self.gone = None
        self.still = 0
        self.falls_up = 0
        self.left = self.jumps
        self.score = 0
        self.time = 0
        if self.plank:
            self.plank.way = 1
        if self.door:
            self.shut = True
            self.swing(not self.opens())
        if self.bridge:
            self.drop_bridges()

    def over(self, seconds=0.7):
        """This try is over, and the next one starts in a moment."""
        self.away = True
        self.rest = int(seconds * 60)

    def bonk(self, text):
        t = self.thor
        t.wiggle()
        self.game.burst("stars", (t.x, FLOOR - t.z - 50), 6)
        self.game.sound("pop")
        self.game.broke(text)
        self.over()

    # ---- what's solid

    def solid(self, x, z):
        if x < LEFT:
            return True
        if (int((x - LEFT) // TILE), int(z // TILE)) in self.blocks and self.gone != "ground":
            return True
        for b in self.built:
            half, low, high = b.box
            if -half <= x - b.x < half and b.z + low <= z < b.z + high:
                return True
        return False

    def at_door(self, x):
        return self.door and self.shut and abs(x - self.door.x) < 10 + HALF

    def wall(self, x, way=0):
        side = x + (HALF if (way or self.speed) > 0 else -HALF)
        z = self.thor.z
        return self.at_door(x) or self.solid(side, z + 4) or self.solid(side, z + 20) or self.solid(side, z + 36) or self.solid(side, z + TALL - 4)

    def under(self, x, z):
        """How high the ground right under him is, or None."""
        if x > RIGHT:
            return 0
        if self.gone == "ground":
            return None
        best = None
        for side in (x - 8, x + 8):
            c = int((side - LEFT) // TILE)
            high = int((z + 0.5) // TILE) - 1
            if (c, high) in self.blocks:
                best = max(-99 if best is None else best, (high + 1) * TILE)
            for b in self.built:
                top = b.z + b.box[2]
                if -b.box[0] <= side - b.x < b.box[0] and top <= z + 0.5:
                    best = max(-99 if best is None else best, top)
        return best

    def ahead(self):
        """True when something he has to jump over is close."""
        t = self.thor
        if self.gone == "ground":
            return False
        far = HALF + abs(self.pace) * 8 + 6
        way = 1 if self.speed > 0 else -1
        for d in range(HALF, int(far), 6):
            if self.solid(t.x + way * d, t.z + 6):
                return True
        side = t.x + way * (HALF + abs(self.pace) * 2)
        ground = self.under(side, t.z)
        return self.jump > 0 and side < RIGHT and (ground is None or ground < t.z - TILE)

    # ---- one step of the game

    def step(self):
        self.time += 1
        self.live()
        if self.gone == "ground":
            self.crumble()
        if self.gone == "sky":
            self.sky.z -= 4
        if self.door:
            self.door.z += -7 if self.shut and self.door.z > self.door.home[1] else 3 if not self.shut and self.door.z < 62 else 0
        if self.rest:
            self.rest -= 1
            if not self.rest and self.away:
                if abs(self.thor.x - self.home[0]) > 20 or not self.thor.alpha:
                    self.game.burst("smoke", (self.home[0], FLOOR - self.home[1] - 20), 5)
                self.back()
                return
        if self.plank:
            self.slide()
        if self.light:
            self.shine()
        if self.catch:
            self.run_away()
        if self.bugs:
            self.fly()
        if self.beetle:
            self.run_off()
        if self.drives:
            self.float_down()
        if self.away:
            return
        if self.won:
            self.cheer()
        elif self.drives:
            self.steer()
        elif not self.rest:
            self.run()
        self.fall()
        self.meet()

    def wait(self, text, seconds=1):
        """He stands still. After a moment that's one more way to break it."""
        self.still += 1
        if self.still == int(seconds * 60):
            self.thor.face = "south"
            self.thor.say("?", 1.4)
            self.game.broke(text)
            self.over(1.4)

    def run(self):
        t = self.thor
        if not self.speed:
            return self.wait("He won't move.")
        if self.runs_on and self.runs_on != '"%s"' % self.now:
            return self.wait("He never starts running.", 6)
        if self.stops is not None and t.x - LEFT >= self.stops:
            return self.wait("He stopped on the wrong screen." if t.x > RIGHT else "He stopped before he got to the flag.")
        if self.plank and self.edge():
            return
        self.still = 0
        t.face = "east" if self.speed > 0 else "west"
        if self.gravity < 0:
            t.x += self.pace
            if t.x > 690:
                self.over(0.4)
            return
        blocked = self.wall(t.x + self.pace)
        if self.stands and self.at_door(t.x + self.pace):
            self.bonk("The door is shut.")
        elif self.stands and self.jump and self.left > 0 and not self.tried and (blocked or self.ahead()):
            self.leap()
        elif self.stands and blocked:
            self.bonk("He ran the wrong way." if self.speed < 0 else self.what_hit())
        elif not blocked:
            t.x += self.pace
            if self.stands and not self.ahead():
                self.tried = False
        if t.x > 690:
            self.game.broke("He ran right out of the game!" if self.gone != "flag" else "You deleted the flag.")
            self.over(0.4)

    def edge(self):
        """True when his next step would be off the edge."""
        ground = self.under(self.thor.x + self.pace * 2, self.thor.z)
        return ground is None or ground < self.thor.z - 8

    def what_hit(self):
        if self.line:
            return "The ducks are in his way."
        if self.thor.z < self.home[1]:
            return "He's stuck in the hole."
        if self.world == "snow":
            return "He ran into the ice."
        return "He ran into the crates." if self.built or len(self.blocks) > ACROSS else "He ran into something."

    def steer(self):
        """The arrow keys run him, and up makes him jump. With the mouse he runs to where he clicked."""
        t = self.thor
        game = self.game
        way = game.arrows[0]
        self.asked += 1
        if game.mouse_down and game.mouse:
            self.to = game.mouse
        if way:
            self.to = None
            self.reach = 18
        elif self.to:
            self.reach = 30
            x, y = self.to
            way = 0 if abs(x - t.x) < 6 else 1 if x > t.x else -1
            above = y < FLOOR - t.z - 60 and abs(x - t.x) < 60
            blocked = way and self.wall(t.x + abs(self.pace) * way, way)
            hole = way and self.stands and self.under(t.x + 22 * way, t.z) is None
            if above or blocked or hole:
                self.asked = 0
            if not way:
                self.to = None
        if way:
            t.face = "east" if way > 0 else "west"
            far = abs(self.pace) * way
            if not self.wall(t.x + far, way) and t.x + far < RIGHT - 8:
                t.x += far
        self.since = 0 if self.stands else self.since + 1
        if self.asked < LATE and self.since < LATE:
            self.since = self.asked = 99
            self.leap()

    def leap(self):
        self.tried = True
        self.stands = False
        self.up = self.jump
        self.leapt = self.thor.z
        self.left -= 1
        self.game.sound("whoosh")

    def fall(self):
        t = self.thor
        pull = self.gravity * 0.15
        if self.gravity < 0:
            self.up = min(9, self.up - pull)
            t.z = min(AIR - 67, t.z + self.up)
            t.angle = 180
            t.flip = True
            self.stands = False
            self.falls_up += 1
            if self.falls_up == 40:
                self.game.broke("Now he falls up.")
            return
        if t.angle:
            t.angle = 0
            t.flip = False
            self.up = 0
        ground = self.under(t.x, t.z)
        if self.stands and (ground is None or ground < t.z - 1):
            self.stands = False
        if self.stands:
            return
        self.up -= pull
        if self.up < 0 and ground is not None and t.z + self.up <= ground:
            t.z = ground
            self.up = 0
            self.stands = True
            self.left = self.jumps
            self.tried = self.tried and ground <= self.leapt and self.wall(t.x + self.pace)
            return
        t.z += self.up
        if self.up < 0 and self.left > 0 and self.jumps > 1 and not self.drives and (self.jumps > 9 or self.solid(t.x + 30, t.z + 6)):
            self.leap()
            t.pop(1.12)
        if t.z > TOP_JUMP and self.up > 0:
            if self.jump >= 13 or not self.gravity or self.jumps > 9:
                if t.z > TOP_JUMP + 76:
                    self.game.broke("He floated away." if not self.gravity else "He jumped right out of the game!")
                    self.over()
            else:
                self.up = -1
                if self.jump > 8 and not self.drives:
                    self.game.shake(3)
                    self.game.burst("stars", (t.x, TOP + 8), 6)
                    self.game.broke("He hit the top of the screen.")
        elif t.z < -40:
            if self.gone != "ground":
                self.game.burst("drops" if self.water else "dust", (t.x, FLOOR), 12)
                self.game.sound("pop")
                self.game.broke("He fell in the water." if self.water else "He fell in the hole.")
            self.over()

    # ---- what he touches

    def meet(self):
        t = self.thor
        for duck in self.loose:
            if duck.alpha and abs(duck.x - t.x) < self.reach and abs(duck.z - t.z) < 40:
                self.touch(duck)
                break
        for b in self.barrels:
            if abs(b.x - t.x) < 20 and t.z < 24 and not self.won:
                self.hit()
                return
        for g in self.bugs:
            if not self.rest and abs(g.x - t.x) < 20 and -10 < g.z - t.z < TALL:
                self.rest = 30
                self.up = 5
                self.stands = False
                self.game.lost_duck(t)
        flag = self.flag
        if self.won or not flag or not flag.alpha or abs(self.speed) >= TOO_FAST:
            return
        near = 40 if self.stops is not None else 8
        if abs(flag.x - t.x) < near and -30 < t.z - flag.z < 60:
            if self.stops is not None and t.x - LEFT < self.stops:
                return
            if any(d.alpha for d in self.loose):
                if not self.rest:
                    t.say("?", 1)
                    self.over(1)
                return
            self.won = True
            self.game.burst("confetti", flag, 16)

    def touch(self, duck):
        what = self.deletes
        game = self.game
        if what == "duck":
            duck.alpha = 0
            self.score += 1
            game.burst("stars", duck)
            game.sound("right")
            if self.drives:
                game.got_duck(duck)
            if self.door:
                self.swing(not self.opens())
            return
        if self.gone:
            return
        self.gone = what
        game.sound("pop")
        if what == "thor":
            game.burst("smoke", self.thor, 10)
            self.thor.alpha = 0
            game.broke("You deleted Thor.")
            self.over(0.9)
        elif what == "flag":
            game.burst("smoke", self.flag, 10)
            self.flag.alpha = 0
        elif what == "sky":
            game.broke("You deleted the sky.")
        elif what == "ground":
            game.shake(4)
            game.broke("You deleted the ground.")
            for one in self.all:
                one.fall = -random.randint(0, 20)

    def narrow(self, x):
        """True over a hole that's only one block wide. He could hardly get in there, so no duck goes there."""
        c = int((x - LEFT) // TILE)
        high = max([h for at, h in self.blocks if at == c] + [-1]) + 1
        return (c - 1, high) in self.blocks and (c + 1, high) in self.blocks

    def drop_duck(self, x):
        """A duck on a parachute. When it lands it stands there like the others."""
        self.loose.append(self.add("falling-duck", x, AIR - 40))

    def float_down(self):
        for duck in self.loose:
            if duck.picture == "falling-duck":
                duck.z -= 1.1
                duck.angle = 5 if self.time // 20 % 2 else -5
                ground = self.under(duck.x, duck.z)
                if ground is not None and duck.z - 1.1 <= ground:
                    duck.picture = "white-duck"
                    duck.angle = 0
                    duck.z = ground
                    duck.hop(6)

    def crumble(self):
        for one in self.all:
            if one is self.thor or one is self.night:
                continue
            one.fall += 1
            if one.fall > 0:
                one.z -= one.fall * 0.4

    def cheer(self):
        if self.stands:
            self.thor.face = "south"
            self.stands = False
            self.up = 4.5

    # ---- the door, the plank, the light, the bridges and the duck that runs away

    def opens(self):
        n = self.score
        return {">": n > 3, ">=": n >= 3, "==": n == 3, "<": n < 3, "!=": n != 3}[self.sign]

    def swing(self, shut):
        if shut != self.shut:
            self.game.sound("drop")
            if shut and self.time > 30:
                self.game.shake(2)
                self.game.broke("The door shut right in front of him.")
        self.shut = shut

    def slide(self):
        """The plank goes across and back, and takes him with it."""
        p = self.plank
        t = self.thor
        rides = self.stands and abs(t.x - p.x) < 38 and abs(t.z - (p.z + PLANK[2])) < 2
        p.x += 2.4 * p.way
        if rides:
            t.x += 2.4 * p.way
        if p.way > 0 and p.x - LEFT > self.turns:
            p.way = -1
            if rides and p.x + 52 < self.bank:
                self.game.broke("It turned around too soon.")
        elif p.way < 0 and p.x < p.home[0]:
            p.way = 1
        if p.x > 590 and not self.away:
            self.game.broke("The plank left the game.")
            self.over(0.3)

    def shine(self):
        """Red, then green, then red again. Barrels come through while it's red."""
        red = self.time // LIGHT % 2 == 0
        self.now = "red" if red else "green"
        self.light.picture = self.now + "-light"
        if red and self.time % 50 == 10 and self.time % LIGHT < 80:
            b = self.add("rolling-barrel", RIGHT + 20, 0)
            self.barrels.append(b)
        for b in list(self.barrels):
            b.x -= 4.2
            b.angle -= 14
            if self.solid(b.x - 14, 8):
                self.game.burst("dust", (b.x, FLOOR - 10), 5)
                self.barrels.remove(b)
                self.all.remove(b)
                b.remove()

    def hit(self):
        t = self.thor
        self.game.burst("stars", t, 8)
        self.game.sound("pop")
        self.game.shake(3)
        t.angle = -90
        self.game.broke("A barrel ran him over.")
        self.over(0.9)

    def drop_bridges(self):
        """for b in bridges, the way the code has it."""
        which = self.bridge
        if which == "bridges[3]":
            self.night.alpha = 1
            self.game.crash("IndexError: list\nindex out of range")
            return self.over(2.6)
        for i, b in enumerate(self.pits):
            name = "b" if which == "b" else "bridges[%d]" % i
            if which == name:
                b.z = -12
                b.hop(26)

    def send_bug(self, z):
        """A bug that flies across and back the whole time."""
        g = self.add("beetle-hop", RIGHT - 20, z)
        g.way = -1.7
        self.bugs.append(g)

    def fly(self):
        for g in self.bugs:
            g.x += g.way
            if not LEFT + 14 < g.x < RIGHT - 14:
                g.way = -g.way
            g.flip = g.way < 0
            g.angle = 6 if self.time // 6 % 2 else -6

    def live(self):
        """The flag waves, the water moves, and the animal does something now and then."""
        if self.flag:
            self.flag.picture = FLAG[self.time // 9 % 4]
        for one in self.water:
            one.picture = "wave" if self.time // 26 % 2 else "wave-2"
        if self.animal:
            self.animal.picture = ANIMALS[self.world][self.time // 14 % 2]
            if self.time % 170 == 60:
                self.animal.hop(9)

    # ---- the bug that got out of the computer

    def let_out(self, beetle_x, touches):
        """Puts the bug on the ground. Thor has to touch it that many times."""
        self.beetle = self.add("beetle", beetle_x, 0)
        self.touches = touches
        self.since_out = self.time
        self.beetle.up = 0
        self.beetle.way = 1
        self.beetle.safe = 30
        self.touched = 0

    def run_off(self):
        """It runs away from Thor, stops now and then to rest, and jumps over him when there's no room left.

        Every time he touches it, it gets slower, and it gets tired by itself too.
        """
        b = self.beetle
        t = self.thor
        if self.touched == self.touches:
            b.picture = "beetle-down"
            b.z = max(0, b.z - 4)
            return
        far = b.x - t.x
        b.safe -= 1
        if b.z > 0 or b.up > 0:
            b.up -= 0.3
            b.z = max(0, b.z + b.up)
            if not b.z:
                b.up = 0
        else:
            if self.time % 130 > 105:
                b.way = 0
            elif abs(far) < 130:
                b.way = 1 if far > 0 else -1
            stuck = b.x + b.way * 24 > RIGHT or b.x + b.way * 24 < LEFT
            if stuck and abs(far) < 90:
                b.way = -b.way
                b.up = 5.6
            elif stuck:
                b.way = 0
        tired = 0.08 * self.touched + 0.02 * (self.time - self.since_out) / 60
        b.x += b.way * abs(self.pace) * max(0.3, 0.85 - tired)
        if b.way:
            b.flip = b.way < 0
        b.picture = "beetle-hop" if b.z else "beetle-2" if b.way and self.time // 5 % 2 else "beetle"
        if b.safe < 0 and abs(b.x - t.x) < 24 and abs(b.z - t.z) < 44:
            self.touched += 1
            b.safe = 45
            b.up = 6
            b.way = 1 if t.x < MIDDLE else -1
            self.game.touched_bug(b, self.touched)

    def run_away(self):
        """The duck he can't catch, and what the line of code does to it."""
        duck = self.loose[0]
        t = self.thor
        if not duck.alpha or t.x > duck.x or self.rest:
            return
        if self.catch == "+=":
            duck.x += 4
        elif self.catch == "-=":
            duck.x -= 4
        elif self.catch == "*=":
            duck.x += (duck.x - LEFT) * 0.2
        elif duck.x > LEFT + 8:
            duck.x = LEFT + 4
            self.game.broke("The duck jumped to x = 4.")
        if duck.x > RIGHT + 20:
            self.game.broke("The duck got away." if self.catch == "+=" else "The duck flew out of the game.")
            self.over(0.5)
