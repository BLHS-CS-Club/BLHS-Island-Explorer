"""International Club, the third year. A winter morning here is a summer evening at his friend's home, and Space trades the two streets."""
import math
import random

from minigame import Actor, Game, Key, Line, chance, clamp, people, pictures

from course import BLOCKS, CELL, COURSE, MORE

HERE, THERE = 0, 1
GROUND, SEEN = 244, 216                                # where his feet are, and how far from the left edge of the picture he runs
RUN, HIGH, AIR = 240, 100, 0.7                         # how fast he runs, how high he jumps and how long that takes
GRAVITY, LEAP = 8 * HIGH / AIR ** 2, 4 * HIGH / AIR
FAR = 0.34, 0.3                                        # how much of the other street he can see: ours from hers, and hers from ours
DYE = "#8fc4ff", "#ffc890"
FRIEND = people("girl-red-braids")[0]
HELLO = [("baker", "Salut!"), ("sister", "Merhaba!"), ("boy-teal-shirt", "Hola!"), ("fisherman", "Hej!"), ("girl-curls", "Kumusta!"), ("cook", "Ciao!"), ("cousin", "Annyeong!"),
         ("boy-red-hair", "Hallo!"), ("girl-headscarf", "Sain uu!"), ("neighbor", "Namaste!"), ("brother", "Pryvit!"), ("girl-braids", "Hello!")]
KIDS = people("boy-letterman girl-rain-jacket boy-knit-hat boy-green-hoodie")
FOLKS = people(" ".join(who for who, _ in HELLO))
pictures("stamps_small.png", 24, 30, "stamp_fish stamp_boat stamp_sun stamp_gull stamp_flower stamp_mountain stamp_palm stamp_anchor")
STAMPS = "stamp_fish stamp_boat stamp_sun stamp_gull stamp_flower stamp_mountain stamp_palm stamp_anchor".split()

# picture, how wide it is for him, how high, and what it does
THINGS = {
    "F": ("fence", 92, 120, "wall"), "P": ("snow_pile", 84, 112, "wall"), "C": ("crates", 58, 108, "wall"), "S": ("stand", 96, 86, "throws"),
    "T": ("arch_fir", 128, 126, "throws"), "b": ("rowboat", 122, 6, "floats"), "i": ("floe", 124, 6, "floats"), "L": ("washing", 150, 116, "throws"),
    "W": ("plow_pile", 80, 0, "stops"), "A": ("low_bridge", 90, 0, "stops"),
}
DECK, SEAT = 40, 54                                    # how high he stands on the ferry and sits in the bus
BOWS = {"-": [(-22, 34), (22, 34)], "n": [(-36, 74), (0, 96), (36, 74)], "/": [(-34, 58), (2, 84), (36, 100)], "^": [(-36, 100), (-2, 84), (34, 58)], "D": [(-22, 74), (22, 74)],
        "N": [(-52, 116), (0, 142), (52, 116)], "w": [(-34, 40), (0, 68), (34, 94)], "m": [(-34, 104), (0, 84), (34, 52)]}
THROW = {"S": 720, "T": 690, "L": 430}                 # how fast they throw him up
# the painted rows behind both roads: how wide each one is, and where its lower edge is
ROWS = {"woods": (809, 272), "town": (684, 286), "old_street": (704, 274), "old_harbor": (688, 286), "one_street": (660, 274)}
# where smoke comes out of them, and how high over the lower edge
CHIMNEYS = {"woods": [(162, 186), (403, 184)], "town": [(449, 206), (676, 208)], "old_street": [(178, 262), (354, 262)], "old_harbor": [], "one_street": [(114, 340), (386, 318), (337, 260)]}
pictures("woods.png", 809, 300, "woods", whole=True)
pictures("creek.png", 86, 92, ["creek%d" % n for n in range(8)], whole=True)
pictures("canal.png", 86, 73, ["canal%d" % n for n in range(8)], whole=True)
for end in ("snow_left", "snow_right", "stone_left", "stone_right"):
    pictures(end + ".png", 96, 96, end, whole=True)


class Street(Game):
    title = "Trading Places"
    how = "Press Space to trade your street for hers, also in the middle of a jump. Run to dinner, and pick up stamps so you two can write letters."
    controls = [("left right", "run"), ("up", "jump"), ("space", "trade streets")]
    backs = [("dawn_sky", -80, 0.0005), ("there_sky", -42, 0.015)]
    goals = (70, 105, 155)
    rode = False                                       # True once he sat in the bus
    bounds = (0, 200, 99999, 300)
    moves = []
    sounds_like = "plaza"

    def start(self):
        self.there, self.both, self.rows, self.extras, self.names = HERE, False, [], {}, {}
        self.town = {}
        for n, (name, (wide, foot)) in enumerate(ROWS.items()):
            tiles = [Actor(name, 0, foot + n * 0.2, z=n * 0.2, layer="floor", shadow=False, alpha=0) for k in range(2 if wide > 683 else 3)]
            self.town[name] = [tiles, wide, foot + n * 0.2, 0.0, 0.0, 9.0]            # the pictures, the size, how much of it you see, how much you should see, how fast
        self.lights(0)
        for name, words in COURSE:
            self.names[len(self.rows)] = name
            for word in words.split():
                self.extras[len(self.rows)] = MORE.get(word, [])
                self.rows += zip(*BLOCKS[word])
        self.shared = min(n for n, name in self.names.items() if name == "both")          # from here on it's one road
        self.x, self.z, self.vx, self.vz, self.lift, self.ground = 244.0, 0.0, 0.0, 0.0, 0.0, None
        self.thor = Actor("thor", self.x, GROUND, face="east")
        self.ball = Actor("thor_ball", self.x, GROUND, alpha=0, shadow=False, joint="middle")
        self.friend = Actor(FRIEND, self.x - 40, GROUND - 2, alpha=0.4, face="east", street=None)
        self.near, self.stamps, self.built, self.folks = [], [], 0, 0
        self.part, self.riding, self.fast, self.along, self.line, self.guests, self.aims, self.strikes = None, False, 0.0, [], [], [], None, 0.0
        self.bus = self.ferry = self.supper = None
        self.trail = [(self.x, 0.0)] * 90
        self.left, self.jumps, self.trades, self.fell, self.taken, self.hellos = 9.0, -9.0, 0, 0, 0, []
        self.way, self.by, self.up, self.point_at = 0, "keys", False, None
        self.busy, self.held_up, self.wobble = False, 0.0, 0.0
        self.flakes = [Actor("flake", random.randint(0, 700), 0, z=0, layer="air", shadow=False, high=random.randint(0, 300), sinks=random.uniform(26, 60), goes=random.uniform(10, 40)) for n in range(16)]
        self.smoke = [Actor("puff", 0, 0, layer="floor", shadow=False, alpha=0, age=n / 6) for n in range(6)]
        self.branch = [Actor(name, 0, 0, layer="air", shadow=False, alpha=0, at_x=500 + 900 * n, joint="top", swings=2) for n, name in enumerate(("bent_fir", "blossoms"))]
        self.gull = Actor("gull", -100, 60, layer="floor", shadow=False, alpha=0)
        self.looks(1)
        self.shows()

    # ---- the way home, one part after the other. every part of the course has a function here with its name

    def demo(self):
        yield 0.9
        for n in range(4):
            yield self.tap("space")
            yield 1.2

    def play(self):
        self.lights(0)
        self.call("Trade streets", "Hers is the one you can see through.")
        self.friend.say("Dinner's ready! Are you coming?", 2.6)
        key = Key("space", 430, 90)
        yield self.until(lambda: self.trades, 12)
        key.remove()
        self.counts()

    def counts(self):
        self.call("Run to dinner!", "%d stamps" % self.taken if self.taken != 1 else "1 stamp")

    def at_learn(self):
        self.friend.say("It's summer at home right now.", 2.2)
        yield 1

    def at_beat(self):
        yield 5
        self.friend.say("We take our shoes off at the door.", 2.2)

    def at_boats(self):
        self.friend.say("Trade in the middle of the jump!", 2)
        yield 1

    def at_trees(self):
        self.friend.say("Jump on the roof of the fruit stand!", 2.2)
        yield 1

    def at_ride(self):
        yield self.until(lambda: self.riding or self.part != "ride")
        self.rode = True
        self.lights(1.6)
        self.friend.say("I only knew that bus from movies!", 2)

    def at_bells(self):
        """Our school bell and her clock tower ring, and with every stroke the streets trade by themselves."""
        self.friend.say("The bells! Jump when the ring closes.", 2.4)
        yield 0.6
        while self.part == "bells":
            self.strikes = self.time + 1
            ring = Line([], ("#bfe4ff", "#ffd48a")[1 - self.there], 2)
            for n in range(60):
                far = 92 - 72 * n / 60
                x, y = self.x, self.thor.y - self.z - 34
                ring.points = [(x + far * math.cos(k * math.pi / 12), y + far * math.sin(k * math.pi / 12)) for k in range(25)]
                yield
            ring.remove()
            self.sound("bell")
            jumped = self.z > 0
            self.trade(True)
            if jumped:                                 # up in the air when it rang, so two more stamps fly over
                self.taken += 2
                self.score = self.taken
                self.counts()
                self.burst("stars", (self.x, self.thor.y - self.z - 30), 10)
            elif not self.busy and self.time > 14:     # he was still standing, so the stroke throws him up and he loses some
                self.vz, self.z, self.ground, self.left = LEAP * 0.8, 1, None, 0
                self.loses(2)
            yield 1.1

    def at_both(self):
        """The streets don't trade any more, they're one street now. Everybody who got taken along comes, too."""
        self.both = True
        self.shows()
        self.lights(1.2)
        self.friend.alpha, self.friend.tint = 1, None
        self.friend.say("There you are!", 2)
        self.sound("win")
        self.burst("confetti", (self.x, 120), 20)
        for who in (self.along + [w for w in ("baker", "boy-letterman", "sister", "girl-rain-jacket", "fisherman") if w not in self.along])[:5]:
            self.line.append(Actor(who, self.camera - 40, GROUND - 3 - len(self.line), face="east"))
        yield 4
        self.line[2].say("Where are we?", 2)

    def at_table(self):
        yield 0

    def sits(self):
        """One long table, and it stands in both streets."""
        self.busy = True
        self.spins(False)
        middle = self.supper.x
        for n, who in enumerate([self.friend] + self.line):
            who.face = None
            seat = middle + (24 if n == 0 else (-1) ** n * (58 + 34 * (n // 2)))
            who.glide(seat, GROUND - 16, 0.7 + 0.08 * n)
        self.thor.face = None
        x, z = self.x, self.z
        for n in range(40):
            k = n / 39
            self.x, self.z = x + (middle - 24 - x) * k, z * (1 - k) + 24 * k + 80 * math.sin(math.pi * k)
            self.aims = middle - 320
            for who in [self.friend] + self.line:
                who.z += (15 - who.z) * 0.12
            yield
        self.x, self.z, self.thor.face = middle - 24, 24, "south"
        self.sound("win")
        for who in self.guests:
            who.hop(16)
        self.friend.face = "south"
        self.call()
        self.friend.say("You have to come for real next time.", 2.4)
        self.cheer()
        for n in range(6):
            self.burst("confetti", (middle - 260 + 104 * n, 60 + 20 * (n % 2)), 10)
            yield 0.28
        yield 1.2
        words = "%d ways to say hello" % len(self.hellos) if len(self.hellos) != 1 else "1 way to say hello"
        self.finish("There you are!", "%d stamps are enough for a lot of letters." % self.taken if self.taken > 1 else "No stamps, but dinner's still warm.", "You heard %s." % words)

    # ---- what he does

    def press(self, key):
        if key == "up":
            self.by, self.jumps = "keys", self.time
        elif key == "space" and self.both:
            self.jumps = self.time
        elif key == "space":
            self.trade()

    def click(self, x, y, thing):
        self.press("space")

    def steers(self):
        """The arrow keys, or he runs after the pointer and jumps when it's high over his head."""
        if self.arrows[0] or self.held("up"):
            self.by = "keys"
        elif self.mouse and self.mouse_moved:
            self.by, self.point_at = "mouse", (self.mouse[0] - self.camera, self.mouse[1])
        if self.by == "keys":
            self.way, self.up = self.arrows[0], self.held("up")
        elif self.point_at:
            far = self.point_at[0] + self.camera - self.x
            self.way = 0 if abs(far) < 14 else 1 if far > 0 else -1
            up = self.point_at[1] < GROUND - self.z - 110
            if up and not self.up:
                self.jumps = self.time
            self.up = up

    def trade(self, by_itself=False):
        """His street for hers. When there's something in the way he slips past it, or it knocks."""
        if self.busy:
            return
        other = 1 - self.there
        wall = self.inside(other)
        if wall:
            out = min((wall.x - wall.wide / 2 - 11 - self.x, wall.x + wall.wide / 2 + 11 - self.x), key=abs)
            if abs(out) > 18:
                wall.flash()
                wall.wiggle()
                self.sound("knock")
                return
            self.x += out
        self.there = other
        self.trades += 1
        self.takes_along()
        self.shows()
        self.lights(0.12)
        self.freeze(0.05)
        self.burst("sparks", (self.x, self.thor.y - self.z - 34), 14)
        self.sound("whoosh")
        if self.ground is None:
            self.held_up = 0.2
        self.thor.pop(1.12)

    def takes_along(self):
        """Every third time somebody who stands next to him ends up in the wrong street."""
        if self.trades % 3 or self.riding:
            return
        for who in self.near:
            if who.kind == "hello" and who.street != self.there and abs(who.x - self.x) < 110:
                who.street = self.there
                who.say(random.choice(("Where am I?", "It's cold here!" if self.there == HERE else "It's warm here!", "Huh?")), 1.6)
                who.hop(18)
                self.along.append(who.picture)
                return

    def bumps(self, it):
        """The bus drove into the snow, or the ferry went under a bridge that's too low."""
        self.shake(6)
        self.sound("crate")
        self.burst("smoke" if it.kind == "W" else "dust", (it.x - 30, GROUND - 50), 12)
        self.loses(3)
        self.fast *= 0.55
        self.trade(True)

    def loses(self, most):
        for n in range(min(most, self.taken)):
            it = Actor(random.choice(STAMPS), self.x, GROUND, z=40, layer="air", shadow=False)
            it.toss(self.x + random.randint(-90, 90), GROUND + 60, 0.7, 90)
            self.after(0.7, it.remove)
            self.taken -= 1
        self.score = self.taken
        self.counts()

    def inside(self, street):
        for it in self.near:
            if it.street == street and it.does != "floats" and abs(it.x - self.x) < it.wide / 2 + 10 and self.z < it.high - 14 and (it.does == "wall" or it.kind == "S"):
                return it

    # ---- how he runs and falls

    def update(self, dt):
        if self.busy:
            self.looks(dt)
            return
        name = self.names.get(int(self.x // CELL))
        if name and name != self.part:
            self.part = name
            if hasattr(self, "at_" + name):
                self.run(getattr(self, "at_" + name)())
        self.steers()
        if self.riding:
            self.rolls(dt)
        else:
            self.runs(dt * (0.5 if self.held_up > 0 else 1))
        self.held_up -= dt
        self.takes()
        self.looks(dt)
        if self.supper and self.x > self.supper.x - 250 and self.z < 20:
            self.run(self.sits())
        elif self.time > 118 and not self.both:
            self.cuts()
        if self.time > 160 and not self.busy:
            self.finish("Dinner's over!", "Trade streets with Space whenever yours is blocked.")

    def free(self, street, x):
        """There's road under him and nothing in his way."""
        return all(self.road(street, x + f) for f in (-14, 14)) and not any(i.street == street and i.does == "wall" and abs(i.x - x) < i.wide / 2 + 12 for i in self.near)

    def road(self, street, x):
        """True when there's road under him."""
        n = int(x // CELL)
        return n < 0 or n >= len(self.rows) or self.rows[n][street] != "."

    def runs(self, dt):
        most = RUN if not self.both else 300
        self.vx += clamp(self.way * most - self.vx, -RUN / 0.15 * dt, RUN / 0.15 * dt)
        x = self.x + self.vx * dt
        for it in self.near:                           # what he can't walk through
            if it.street == self.there and (it.does == "wall" or it.kind == "S") and self.z < it.high - it.reach and not self.both:
                reach = it.wide / 2 + 10
                if abs(x - it.x) < reach:
                    x = it.x + (reach if self.x > it.x else -reach)
                    self.vx = 0
        self.x = max(self.camera + 24, x)
        self.left += dt
        if self.by == "mouse" and self.way and self.left < 0.1 and self.edge(self.x + 26 * self.way):
            self.jumps, self.up = self.time, True
        if self.time - self.jumps < 0.12 and self.left < 0.1 and self.vz <= 0:
            self.vz, self.left, self.jumps, self.ground = LEAP, 9, -9, None
            self.sound("cloth")
        self.vz -= GRAVITY * dt * (2.0 if self.vz > 0 and not self.up and self.ball.alpha == 0 else 1)
        was, self.z = self.z, self.z + self.vz * dt
        self.ground = None
        if self.vz <= 0:
            for it in self.near:
                if (it.street == self.there or self.both) and it.high and abs(it.x - self.x) < it.wide / 2 + 6 and was >= it.high - it.reach and self.z <= it.high:
                    self.lands(it)
                    break
            else:
                if self.z <= 0 and was > -14 and self.road(self.there, self.x):
                    self.lands(None)
        if self.z < -58:
            self.run(self.pulled())
        if self.bus and not self.riding and self.part == "ride" and self.x > self.bus.x - 20 and not self.bus.done:
            self.riding, self.vz, self.z = True, 0, 0
            self.shows()
            self.spins(False)
            self.sound("motor")
            self.thor.face = "east"

    def rolls(self, dt):
        """The bus and the ferry drive side by side. In the bus he only looks out of the window, but the bus can jump, too."""
        self.fast += (335 - self.fast) * min(1, dt * (0.5 if self.fast < 240 else 0.12))
        self.bus.x += self.fast * dt
        self.ferry.x = self.bus.x
        self.seats.x, self.seats.z = self.bus.x, self.z * 0.3
        self.x = self.bus.x + 4
        if chance(0.25):
            self.burst("smoke" if chance(0.4) else "dust", (self.bus.x - 184 + random.choice((0, 90, 330)), GROUND - 4), 2) if not self.there else self.burst("drops", (self.bus.x + 96, GROUND + 24), 3)
        if self.time - self.jumps < 0.12 and self.z <= 0:
            self.vz, self.jumps = LEAP, -9
            self.sound("cloth" if self.there else "motor")
        self.vz -= GRAVITY * dt * (1.6 if self.vz > 0 and not self.up else 1)
        self.z = max(0, self.z + self.vz * dt)
        self.bus.z = self.z * 0.3
        self.ferry.at = GROUND + 34 + 2 * math.sin(self.time * 3)
        for it in self.near:
            if it.does == "stops" and not it.done and it.x < self.x + (106 if it.street else 170):
                it.done = True
                if it.street == self.there:
                    self.bumps(it)
        if self.x > self.bus.till:
            self.riding, self.bus.done, self.vz, self.z = False, True, LEAP, (DECK if self.there else SEAT)
            self.vx, self.ground, self.left = 300, None, 9
            self.shows()
            self.friend.say("That was a real yellow bus!", 2)

    def cuts(self):
        """It's getting late, so the last part starts right behind the edge of the picture."""
        last = min(n for n, name in self.names.items() if name == "both")
        if self.built < last and not self.riding:
            away = last - self.built
            self.shared -= away
            del self.rows[self.built:last]
            self.names = {n - away if n >= last else n: name for n, name in self.names.items() if n < self.built or n >= last}
            self.extras = {n - away if n >= last else n: more for n, more in self.extras.items() if n < self.built or n >= last}

    def edge(self, x):
        """Whoever plays with the mouse only trades. He jumps by himself where the road ends, and onto the fruit stand."""
        if hasattr(self.ground, "wide"):
            return abs(x - self.ground.x) > self.ground.wide / 2 - 6
        return not self.road(self.there, x) or any(i.kind == "S" and i.street == self.there and -40 < i.x - i.wide / 2 - x < 34 for i in self.near)

    def lands(self, it):
        self.z, self.left = it.high if it else 0, 0
        if it and it.does == "throws":
            self.vz, self.left, self.ground = THROW[it.kind], 9, None
            self.run(self.squashed(it))
            self.spins(True)
            return
        if self.vz < -480:                             # from high up, so the snow or the dust flies
            self.burst("smoke" if self.there == HERE else "dust", (self.x, GROUND - self.z), 6)
            self.sound("puff" if self.there == HERE else "clack")
            self.shake(2, 0.12)
        self.ground = it or "road"
        self.vz = 0
        self.spins(False)

    def squashed(self, it):
        self.sound("sand" if it.kind == "T" else "sail")
        self.burst("dust" if it.kind != "T" else "smoke", (it.x, it.y - it.high), 8)
        for high in (0.72, 1.12, 0.95, 1):
            it.scale = high
            yield 0.05

    def spins(self, on):
        self.ball.alpha, self.thor.alpha = (1, 0) if on else (0, 1)
        self.ball.angle = 0

    def takes(self):
        for it in self.stamps:
            up = self.z + 34 + ((DECK if self.there else SEAT) if self.riding else 0)
            if (it.street == self.there or self.both) and abs(it.x - self.x) < 30 and abs(it.z + 15 - up) < 48:
                self.stamps.remove(it)
                self.taken += 1
                self.score = self.taken
                self.sound("stamp_in")
                self.burst("stars", (it.x, it.y - it.z - 15), 4)
                it.street = None
                it.fly_into(self.thor if self.thor.alpha else self.ball, 0.12, 6)
                self.counts()
                return
        for who in self.near:
            if who.kind == "hello" and self.there == THERE and not who.said and abs(who.x - self.x) < 120:
                who.said = True
                who.say(who.word, 1.5)
                who.hop(12)
                self.hellos.append(who.word)

    def pulled(self):
        """He's in the water, and his friend pulls him out on her side."""
        self.busy = True
        self.fell += 1
        self.spins(False)
        self.burst("drops", (self.x, GROUND + 26), 14)
        self.sound("splash")
        self.shake(3)
        self.thor.alpha = 0
        if self.time > 14:
            self.loses(5)
        yield 0.45
        x, street, over = self.x, 1 - self.there, None  # always a bit further on, so nobody falls into the same hole twice
        while True:
            for street in (1 - self.there, self.there):
                over = next((i for i in self.near if i.street == street and i.does == "floats" and abs(i.x - x) < 8), None)
                if over or self.free(street, x):
                    break
            else:
                x += 6
                continue
            break
        far = x - self.x
        for n in range(12):
            self.x += far / 12
            yield
        self.there = street
        self.shows()
        self.lights(0.12)
        self.thor.alpha = 1
        self.burst("sparks", (self.x, GROUND - 20), 12)
        self.sound("whoosh")
        self.friend.say("Got you!", 1)
        for n in range(22):
            self.z = 70 * math.sin(math.pi * n / 21) + (over.high if over else 0)
            self.thor.x, self.thor.z = self.x, self.z
            yield
        self.z, self.vz, self.vx, self.left, self.ground = over.high if over else 0, 0, 0, 0, over or "road"
        self.busy = False

    # ---- the two streets

    def lights(self, seconds):
        """Hers is painted over ours, so only hers comes and goes. The bus and the ferry take him to the other end of both towns."""
        now = "one_street" if self.both else (("woods", "town"), ("old_street", "old_harbor"))[self.there][self.rode]
        for name, row in self.town.items():
            row[4], row[5] = float(name == now), 1 / seconds if seconds else 0
            if not seconds:
                row[3] = row[4]
        self.fade("there_sky", 0.45 if self.both else self.there, seconds)

    def scrolls(self, dt):
        """The houses and the woods go by slowly, and down when the view goes up. Not as far as the road, because they're further away."""
        for tiles, wide, foot, shown, to, fast in self.town.values():
            if not shown and not tiles[0].alpha:
                continue
            first = int((self.camera * 0.25 - 22) // wide)
            for n in range(first, first + len(tiles)):
                it = tiles[n % len(tiles)]
                it.x = self.camera * 0.75 + (n + 0.5) * wide
                it.y = foot + self.lift * 0.74
                it.alpha = shown

    def breathes(self, dt):
        """Smoke comes out of the chimneys, a gull flies over the harbor, and now and then a branch hangs into the picture."""
        name = "one_street" if self.both else ("woods", "town")[self.rode] if self.there == HERE else ("old_street", "old_harbor")[self.rode]
        tiles, wide, foot, shown = self.town[name][:4]
        pipes = CHIMNEYS[name]
        for n, p in enumerate(self.smoke):
            p.age += dt * 0.3
            if p.age > 1 or not pipes:
                p.age, p.pipe = p.age % 1, n
            x, high = pipes[getattr(p, "pipe", n) % len(pipes)] if pipes else (0, 0)
            at = self.camera * 0.75 + ((x - self.camera * 0.25 + 60) % wide) - 60
            p.x = at + 10 * p.age + 4 * math.sin(p.age * 9 + n)
            p.y = foot + 0.1 + self.lift * 0.74
            p.z, p.scale = high + 44 * p.age, 0.6 + 0.7 * p.age
            p.alpha = 0.5 * shown * min(1, p.age * 6) * (1 - p.age) if pipes and shown > 0.9 else 0
        for street, it in enumerate(self.branch):
            x = (it.at_x - self.camera * 1.3) % 1500 - 200
            it.x, it.y, it.z = self.camera + x, 299, 299 + (36, 18)[street]
            it.alpha = 1 if x < 860 and self.there == street and not self.both and not self.rode and self.lift < 4 else 0
        g = self.gull
        far = self.time * 46 % 900 - 90
        g.x, g.y, g.z = self.camera + 640 - far, 286.9, 286.9 - 74 + 9 * math.sin(self.time * 0.9) - self.lift * 0.5
        g.picture = ("gull", "gull-flap")[int(self.time * 5) % 2 if self.time % 4 < 1.6 else 0]
        g.alpha = 1 if self.there and not self.both else 0

    def melts(self, dt):
        for row in self.town.values():
            if row[3] != row[4]:
                row[3] = clamp(row[4], row[3] - row[5] * dt, row[3] + row[5] * dt)

    def shows(self):
        """His own street is solid, and hers is something he can see through."""
        for it in self.near + self.stamps:
            self.show(it)
        for n, f in enumerate(self.flakes):
            f.picture = "petal" if self.there and (n % 2 or not self.both) else "flake"
        if not self.both:
            self.friend.tint = DYE[1 - self.there]

    def show(self, it):
        mine = it.street in (self.there, None) or self.both
        it.tint = None if mine else DYE[it.street]
        it.alpha = 1 if mine else 0.5 if it.kind == "stamp" else FAR[it.street]
        if it.kind == "water":
            it.alpha = 1 if mine else 0
        elif it.kind in ("bus", "ferry", "seats") and not mine and self.riding:
            it.alpha = 0
        elif it.kind == "road" and not mine and self.rows[it.cell][self.there] != ".":
            it.alpha = 0

    def builds(self):
        """What comes into the picture gets put there, and what's gone is taken away."""
        while self.built * CELL < self.camera + 740 and self.built < len(self.rows):
            n, x = self.built, self.built * CELL
            row = self.rows[n]
            for street in (HERE, THERE):
                self.lays(street, n, x)
                if row[street] in THINGS:
                    self.stands(row[street], street, x + CELL / 2)
                self.hangs(BOWS.get(row[2 + street], ()), street, x + CELL / 2)
            for letter, street, far, *more in self.extras.get(n, ()):
                if letter == "bow":
                    high, fast, since, till, many = more
                    ts = [since + (till - since) * k / (many - 1) for k in range(many)]
                    self.hangs([(RUN * t, high + fast * t - GRAVITY / 2 * t * t + 19) for t in ts], street, x + far)
                else:
                    self.stands(letter, street, x + far)
            if n in self.names:
                self.sets(self.names[n], n, x)
            if n % 5 == 3 and row[THERE] == "=" and self.folks < len(HELLO) and not self.late(n):
                who, word = HELLO[self.folks]
                self.put(Actor(FOLKS[self.folks], x + 60, GROUND - 5, face="south", word=word, said=False), "hello", THERE, 0, 0, None)
                self.folks += 1
            self.built += 1
        for it in self.near + self.stamps:
            if it.x < self.camera - 130:
                (self.stamps if it in self.stamps else self.near).remove(it)
                it.remove()

    def lays(self, street, n, x):
        """One piece of the road. Where it ends it has its corner, and where there's none he looks down on the water."""
        if n < self.shared:
            mine, gone, whose = self.rows[n][street] != ".", [k for k in (n - 1, n + 1) if 0 <= k < self.shared and self.rows[k][street] == "."], street
        else:                                          # one road for both of them, and every few steps there's snow on it
            far = n - self.shared
            mine, whose = street == THERE or far // 4 % 2 == 0, None
            gone = [k for k in (n - 1, n + 1) if street == HERE and (k - self.shared) // 4 % 2]
        if not mine and whose is not None:
            if street == HERE:
                it = Actor("creek%d" % (n % 8), x + CELL / 2, GROUND + 71, z=-17, layer="floor", shadow=False, cell=n)
            else:
                it = Actor("canal%d" % (n % 8), x + CELL / 2, GROUND + 71, z=-3, layer="floor", shadow=False, cell=n)
            self.put(it, "water", street, 0, 0, "road")
        elif mine:
            if whose is not None and n + 1 in gone:    # somebody put up a cone, and in her street there's a lamp
                it = Actor(("cone", "street_lamp")[street], x + CELL - (15, 17)[street], GROUND - 7, shadow=False)
                self.put(it, "edge", street, 0, 0, None)
            name, foot = ("snow", "stone")[street], GROUND + ((80, 88) if whose is not None else (88.5, 88))[street]
            ends = [("%s_left" % name, 38) if k < n else ("%s_right" % name, 48) for k in gone] or [("%s_road_%d" % (name, n % 3), CELL / 2)]
            for picture, at in ends:
                self.put(Actor(picture, x + at, foot, z=foot - GROUND - (80, 88)[street], layer="floor", shadow=False, cell=n), "road", whose, 0, 0, "road")

    def late(self, n):
        return any(name in ("ride", "both", "table") and at <= n < at + 60 for at, name in self.names.items())

    def sets(self, name, n, x):
        """What only one part of the way has: the bus and the ferry, and the table at the end."""
        if name == "ride":
            till = x + CELL * (len(BLOCKS["ride"][0]) - 2) - 60
            self.bus = Actor("big_bus", x + 290, GROUND + 6, shadow=False, done=False, till=till)
            self.seats = Actor("bus_seats", x + 290, GROUND - 1, shadow=False)
            self.put(self.seats, "seats", HERE, 0, 0, None)
            self.ferry = Actor("ferry", x + 290, GROUND + 34, shadow=False)
            self.put(self.bus, "bus", HERE, 0, 0, "ride")
            self.put(self.ferry, "ferry", THERE, 0, 0, "ride")
            for k, who in enumerate(KIDS):
                self.put(Actor(who, x + 20 + 34 * k, GROUND - 5 - k % 2 * 3, face=("south", "east")[k % 2]), "kid", HERE, 0, 0, None)
        elif name == "table":
            middle = x + 5 * CELL
            self.supper = Actor("long_table", middle, GROUND + 8, shadow=False)
            self.put(self.supper, "table", None, 0, 0, None)
            for k, food in enumerate("cake_9 dumplings red_soup p_delight p_flatbread p_melon pho salad p_tacos".split()):
                self.put(Actor(food, middle - 212 + 53 * k, GROUND + 9, z=39, shadow=False), "food", None, 0, 0, None)
            seats = [middle + side * (79 + 34 * k) for k in range(5) for side in (-1, 1)]
            self.guests = [self.put(Actor(who, seat, GROUND - 18 - n % 2 * 2, z=16, face="south"), "guest", None, 0, 0, None) for n, (who, seat) in enumerate(zip(FOLKS[1:3] + FOLKS[4:12], seats))]

    def put(self, it, kind, street, wide, high, does):
        it.kind, it.street, it.wide, it.high, it.does, it.at = kind, street, wide, high, does, it.y
        it.done, it.reach = getattr(it, "done", False), 44 if kind == "S" else 12      # a small jump is enough for the fruit stand
        self.near.append(it)
        self.show(it)
        return it

    def stands(self, letter, street, x):
        picture, wide, high, does = THINGS[letter]
        low = 22 if does == "floats" else 56 if letter == "A" else -3
        self.put(Actor(picture, x, GROUND + low, shadow=False), letter, street, wide, high, does)

    def hangs(self, spots, street, x):
        for far, high in spots:
            it = Actor(STAMPS[int(x + far) % 8], x + far, GROUND - 1, z=high - 15, shadow=False, hovers=2)
            it.kind, it.street, it.at = "stamp", street, it.y
            self.stamps.append(it)
            self.show(it)

    def looks(self, dt):
        """The view goes along with him, and up when he's high over the roofs."""
        to = self.x - SEEN if self.aims is None else self.aims
        self.camera += max(0 if self.aims is None else -999, (to - self.camera) * min(1, dt * (9 if self.aims is None else 3)))
        lift = clamp((self.z - 96) * 0.8, 0, 120)
        self.lift += (lift - self.lift) * min(1, dt * 7)
        if self.lift < 0.4:
            self.lift = 0
        self.melts(dt)
        self.scrolls(dt)
        self.breathes(dt)
        self.builds()
        self.thor.x, self.thor.y, self.thor.z = self.x, GROUND + self.lift, self.z + ((DECK if self.there else SEAT + self.bus.z) if self.riding else 0)
        self.ball.x, self.ball.y, self.ball.z = self.x, self.thor.y, self.z + 14
        self.ball.angle += 620 * dt if self.ball.alpha else 0
        for it in self.near + self.stamps:
            it.y = it.at + self.lift
        self.trail = [(self.x, self.z)] + self.trail[:89]
        if self.busy and self.both:
            pass                                       # they all look for a seat at the table
        elif self.both:
            for n, who in enumerate([self.friend] + self.line):
                x, z = self.trail[min(89, 8 + 7 * n)]
                who.x += (x - 26 * (n + 1) - who.x) * min(1, dt * 14)
                who.y, who.z = GROUND - 2 - n + self.lift, z
        else:
            back = self.x - 52
            self.friend.x, self.friend.y = back, GROUND - 2 + self.lift
            self.friend.z = (SEAT if self.there else DECK) if self.riding else self.leaps(1 - self.there, back)
        for f in self.flakes:
            f.high += f.sinks * dt
            f.x -= f.goes * dt
            if f.high > 306 or f.x < self.camera - 24:
                f.high, f.x = (random.randint(-20, 0) if f.high > 306 else f.high), self.camera + random.randint(0, 700)
            f.y = f.high

    def leaps(self, street, x):
        """His friend knows her way, so she just jumps over whatever's in her street."""
        high = 0
        for it in self.near:
            if it.street == street and it.does == "wall" and abs(it.x - x) < 90:
                high = max(high, (it.high + 14) * math.cos((it.x - x) / 90 * math.pi / 2))
        if not self.road(street, x):
            a = b = int(x // CELL)
            while a > 0 and self.rows[a - 1][street] == ".":
                a -= 1
            while b < len(self.rows) - 1 and self.rows[b + 1][street] == ".":
                b += 1
            high = max(high, 70 * math.sin(math.pi * clamp((x - a * CELL) / ((b + 1 - a) * CELL), 0, 1)))
        return high
