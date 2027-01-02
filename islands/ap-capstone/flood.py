"""The end of the first year. Everybody believes there's a pool on the third floor, so the water really comes, and he dives from house to house."""
import math
import random

from minigame import Actor, Box, Key, Line, Words, chance, shuffled

from swing import HOUSE, LOWER, SEA, UPPER, dive
from town import ANYWHERE, HINT, Town, her

RUMOR = "There's a pool on the third floor!"
HOW = "Hold Space to dive, let go to come up"
BLOCK = 230                                             # from one house to the next, and there are no lamps any more
HIGHEST, EAVE = 116, 42                                 # the water stands over the roof of the second floor, and there he hangs when it comes
START, ALL, NEED = 10, 40, 15                           # who believes it at first, how many people live here, how many he needs
MORE = 5                                                # how many more believe it after a wrong window
FRIENDS = ("boy-red-hair", "girl-goggles", "boy-letterman", "girl-braids", "boy-knit-hat", "girl-blond-curls")
# where they float and where they sit in the end, first the six of them, then the girl with the clipboard, then Thor. Nobody ever covers a face,
# and on the left there's room for the signs of the floors
FLOATS = (56, 131, 206, 431, 506, 581, 286, 356)
SITS = (97, 169, 241, 386, 531, 603, 314, 458)
SIGNS = 40


class School:
    kind = "school"

    def __init__(self, x):
        self.x, self.parts, self.only, self.rooms = x, [], None, []


class Flood(Town):
    part, need = "waits", NEED

    def start(self):
        self.water, self.believe, self.right_ones, self.late, self.told, self.speed_now = [], START, 0, 0, None, 0
        self.pulls, self.was_down, self.wetness, self.boats = 0, False, 0, []
        self.need = NEED - 2 * min(2, self.lost_rounds)
        super().start()

    def floods(self, stop, up):
        """The clock is at zero. The lamps go out, somebody says it, and the water comes up the street."""
        self.part, self.clock, self.case = "water", None, None
        self.out_of_reach(*[n for n in (1, 2) if n not in self._done])
        self.unpin_all()
        self.run(self.the_water(stop, stop.rooms[0 if up else 1] if stop.rooms else None))

    def _next(self):
        """The corner says what this part is about. Windows in the water don't count for the first two stars any more."""
        if self.part in ("waits", "swings"):
            return super()._next()
        if 3 in self._missed:
            return None                                  # and then it says that there are no more stars
        if 3 in self._done:                              # with nothing in there the corner says he has all three
            return "You stopped the rumor" if len(self._done) < 3 else None
        return "Get %d right in time" % self.need

    def clears(self, stop):
        """What belongs to the claim before is gone: the next house that was up already, the two papers, the card, and the arms that point there."""
        for one in list(self.street):
            gone = one.x > stop.x
            for paper, words in one.papers:
                for part in [paper] + words:
                    part.remove()
            for part in one.parts:
                name = part.picture or ""
                if gone or name == "card" or one is stop and (name.startswith("arm_") or getattr(part, "color", None) == HINT):
                    part.remove()
            if gone:
                self.street.remove(one)
        for light in self.lamps:                         # and the lamps that would hang in front of the new house
            if light.x > stop.x + HOUSE + BLOCK - 40:
                light.glow.remove()
                light.remove()
        self.ahead = None

    def strikes(self):
        """So bright that nobody sees how the street changes, and then it's dark."""
        white = Box(320, 900, 760, 420, "#e4eaff", layer="screen", alpha=1, z=560)
        for k in range(26):
            yield
            white.alpha = max(0, 1 - ((k + 1) / 26) ** 0.6)
        white.remove()

    def unpin_all(self):
        self.pinned = []
        self.trail.points = self.dots.points = self.thread.points = []

    def the_water(self, stop, told):
        man = self.man
        x = stop.x + HOUSE
        self.call(None)
        self.run(self.strikes())
        self.run(self.lightning())
        self.clears(stop)
        for light in self.lamps:
            self.after(random.uniform(0.1, 0.9), self.goes_out, light)
        self.run(self.climbs(x + 9))
        self.ahead = self.flood_house(x + BLOCK)
        yield 0.9
        for room in self.ahead.rooms:
            room.lit = True
        self.sound("switch")
        first = next(r for r in self.ahead.rooms if r.role == "way")
        if told and told.who:                            # whoever he's with right now has it from there, too
            self.arm(told, first)
        first.face.say(None, 3, "says-dots") if first.up else first.face.say(RUMOR, 3)
        self.goal(0, self.need)
        self.call(RUMOR, HOW)
        yield 0.5
        self.pour()
        self.sound("wash")
        for k in range(66):
            self.sea = 330 - (330 - SEA) * (1 - (1 - k / 65) ** 2)
            if k % 16 == 0:
                self.sound("wave")
                self.shake(2, 0.2)
            yield
        self.part, self.speed_now, self.man.y, self.man.vy, self.late, self.houses = "dives", 280, UPPER, -210, 0, 0
        self.row = 0
        self.splash(man.x)
        self.every(0.8, self.one_more)

    def goes_out(self, light):
        light.dark, light.tint, light.glow.alpha = True, "#565a70", 0
        self.sound("tap")

    def climbs(self, x):
        """He grabs the edge of the roof, or the wire when there's no house, and watches it come up to his feet."""
        man, thor = self.man, self.thor
        x0, y0 = man.x, man.y
        thor.picture, thor.joint = "ball_thor", "middle"
        for k in range(20):
            q = (k + 1) / 20
            man.x, man.y = x0 + (x - x0) * q, y0 + (EAVE + 35 - y0) * q - 26 * math.sin(math.pi * q)
            thor.x, thor.z = man.x, 270 - man.y
            thor.angle += 18
            yield
        self.sound("rope")
        thor.picture, thor.joint, thor.flip, thor.x, thor.z = "hang", (20, 4), False, x, 270 - EAVE
        man.x, man.y = x, EAVE + 35
        while self.part == "water":
            thor.angle = 8 * math.sin(self.age * 5)
            yield

    def pour(self):
        self.sea = 330
        self.water = [Actor("below", 0, 265, shadow=False, alpha=0.46, z=-300, n=i % 2) for i in range(2)]      # behind him, and a little of it in front
        self.water += [Actor("below", 0, 265, layer="air", shadow=False, alpha=0.2, z=-300, n=i % 2) for i in range(2)]
        for one in self.brollies:
            one.alpha = 0

    def one_more(self, many=1):
        if self.part != "dives":
            return
        self.believe = min(ALL - 1 if self.right_ones >= self.need else ALL, self.believe + many)
        if self.houses in (1, 2):                        # first the key, then what it's for, and then how it goes
            sub = "Get %d right before all %d believe it" % (self.need, ALL)
        else:
            sub = "%d of %d believe it" % (self.believe, ALL) if self.houses else HOW
        self.call(RUMOR, sub)
        if self.believe >= ALL and self.ahead.kind != "school":
            self.late = 1

    def flood_house(self, x):
        """Upstairs it's dry, downstairs they wear goggles, and somebody in every house has it from somebody."""
        up = chance(0.5)
        kinds = shuffled(ANYWHERE)
        two = [dict(kind=kinds[i], role="way" if (i == 0) == up else "wrong", who=self.dry_one()) for i in range(2)]
        home = self.house(x, two[0], two[1])
        for room in home.rooms:
            room.lit = True
            if not room.up:
                home.parts.append(self.put("goggles_teal", room.face.x, 248 - 40, 253))
        boat = self.put("boat_%d" % random.randint(1, 6), x - BLOCK / 2 + random.randint(-20, 20), SEA + 12, 262, bobs=random.uniform(0, 6), hops_up=False)
        if chance(0.35):
            boat.attach(Actor("gull-standing", shadow=False), 0, -26, behind=True)
        self.boats.append(boat)
        home.parts.append(boat)
        return home

    def dry_one(self):
        """Nobody with a headscarf has to sit in the water."""
        who = self.someone()
        while "headscarf" in who:
            who = self.someone()
        return who

    # ---- the dive

    def wet(self, dt):
        if self.part == "dives":
            self.dives(dt)
        elif self.part == "school":
            self.pulling()
        if self.part in ("water", "dives"):
            self.camera += (self.man.x - (250 if self.part == "water" else 210) - self.camera) * min(1, dt * 9)
        self.waves()

    def waves(self):
        top = self.sea + 2 * math.sin(self.age * 2.4)
        for one in self.water:
            one.x = self.camera + 344 - 24 + 688 * one.n - (self.camera * 0.6) % 688
            one.z = one.y - top - 204
        for one in self.boats:                           # umbrellas, upside down
            if not one.gone:
                one.z, one.angle = one.y - top - 12 - 3 * math.sin(self.age * 2 + one.bobs), 5 * math.sin(self.age * 1.6 + one.bobs)
                if abs(one.x - self.man.x) < 26 and abs(self.man.y - SEA) < 30 and self.part == "dives" and not one.hops_up:
                    one.hops_up = True
                    one.hop(30, 0.45)
                    self.sound("plop")

    def dives(self, dt):
        man, thor = self.man, self.thor
        was, high = man.x, man.y
        if self.inside:
            now = self.inside
            man.x += self.speed_now * dt
            man.y += (now["to"] - man.y) * min(1, dt * 14)
            if man.x >= now["stop"].x + HOUSE:
                self.inside, man.vy = None, -210 if now["up"] else 0
                self.sound("whoosh" if now["up"] else "blow")
        else:
            man.x += self.speed_now * dt
            man.y, man.vy = dive(man.y, man.vy, dt, self.pressing())
            if (high > SEA) != (man.y > SEA):
                self.splash(man.x)
            if was < self.ahead.x <= man.x:
                self.comes_to(self.ahead)
        under = man.y > SEA + 6
        thor.joint, thor.x, thor.z = "middle", man.x, 270 - man.y
        if self.inside and self.inside["up"] or not under:
            thor.picture = "ball_thor"
            thor.angle += 15
        else:
            thor.picture = "swim_thor_1" if self.age % 0.3 < 0.15 else "swim_thor_2"
            thor.angle = max(-40, min(40, man.vy / 7))
            if chance(0.16):
                self.run(self.bubbles(man.x - 24, man.y))

    def bubbles(self, x, y):
        one = Actor("bubble", x, 271, z=271 - y, shadow=False, scale=random.choice((0.6, 1, 1)))
        for _ in range(60):
            one.z += 1.6
            one.x += math.sin(one.z / 6) * 0.5
            if 271 - one.z < self.sea + 6:
                break
            yield
        one.remove()

    def splash(self, x):
        jet = Actor("splash_jet", x, 273, z=273 - SEA - 8, shadow=False, scale=0.8)
        self.sound("splash")
        self.burst("drops", (x, SEA), 10)
        self.after(0.28, jet.remove)

    def comes_to(self, stop):
        if stop.kind == "school":
            self.part = "arrives"
            return self.run(self.at_school(stop))
        man = self.man
        self.houses += 1
        up = man.y < 168
        room = stop.rooms[0 if up else 1]
        self.inside = {"t": 0, "of": 1, "from": man.y, "to": UPPER if up else LOWER, "clean": True, "up": up, "stop": stop}
        self.speed_now = min(380, self.speed_now + 7)
        self.here = stop
        self.crash(room, True)
        good = room.role == "way"
        if good:
            self.right_ones += 1
            self.row += 1
            self.goal(min(self.right_ones, self.need), self.need)
            if self.right_ones >= self.need:             # the last one counts, even when it was that close
                self.late, self.believe = 0, min(self.believe, ALL - 1)
            self.good((stop.x + 22, room.middle + 14), 10)          # beside what the one in there says
        else:
            self.bad(self.thor)
            self.row = 0
            self.one_more(MORE)
            self.float("%d more believe it" % MORE, (stop.x - 6, room.middle + 14), "bad")
            room.lit = False
        x = stop.x + HOUSE + BLOCK
        if self.right_ones >= self.need or self.late:
            if self.late:                                # all of them believe it, so the rumor won
                self.out_of_reach(3)
            self.ahead = self.school_at(x)
        else:
            self.ahead = self.flood_house(x)
            to = next(r for r in self.ahead.rooms if r.role == "way")
            room.face.say(("She" if her(to.who) else "He") + " told me!", 1.6)
            self.arm(room, to)

    # ---- our school, and what's on its third floor

    def school_at(self, x):
        self.sound("wave")
        school = School(x)
        left = school.left = x - 60                      # where the picture begins when he's there
        middle = left + FLOATS[6]
        school.wall = self.put("school", left + 320, 322, 240)
        school.parts.append(school.wall)
        for i, who in enumerate(FRIENDS):
            face = self.put("face_" + who, left + FLOATS[i], SEA + 4, 262, bobs=i)
            ring = self.put("ring_%d" % (i + 1), face.x, SEA + 30, 263)
            face.ring = ring
            school.rooms.append(face)
            school.parts += [face, ring]
        host = school.host = self.put("face_girl-curls", middle, SEA + 6, 260, bobs=2.5)
        host.ring = self.put("ring_5", middle, SEA + 30, 261)
        board = self.put("has_clipboard", middle + 29, SEA + 38, 268)
        host.board = board
        school.plug = self.put("plug", middle + 6, 306, 266)
        school.chain = Line([(middle + 20, 246), (middle + 8, HIGHEST + 16)], "#d8ad4c", 3)
        school.parts += [host, host.ring, board, school.plug, school.chain]
        for k in range(4):
            self.lamp(school, x + 10 + 165 * k)
        self.wire(school, x - 80, x + 600, 34)
        self.street.append(school)
        return school

    def at_school(self, school):
        """The whole town floats where the third floor would be, and the girl with the clipboard is in the middle."""
        man, thor, host = self.man, self.thor, school.host
        in_time = not self.late
        self.call(RUMOR, "all %d believe it" % ALL if self.late else "%d of %d believe it" % (self.believe, ALL))
        if self.late:
            self.sound("wave")
            self.shake(5, 0.5)
        self.run(self.pans(school.left, 0.9))
        x, y, sea = man.x, man.y, self.sea
        for k in range(56):                              # over the second floor the water goes up some more, and he dives through under their rings
            q = k / 55
            self.sea = sea + (HIGHEST - sea) * q
            man.x, man.y = x + (school.left + FLOATS[7] - x) * q, y + (self.sea + 4 - y) * q + 74 * math.sin(math.pi * q)
            thor.picture, thor.angle, thor.x, thor.z = "swim_thor_1" if k % 12 < 6 else "swim_thor_2", 0, man.x, 270 - man.y
            self.bob(school)
            yield
        self.call(None)                                  # what she says is what it's all about, so nothing hangs in front of it
        host.say("I made it up. It's for my paper.", 5)
        self.sound("mark")
        self.part = "school"
        self.space = Key("space", school.plug.x + 84, 296)
        self.school = school
        self.run(self.bobbing(school))
        tried = self.pulls
        for _ in range(4):
            yield self.until(lambda: self.pulls >= 3 or self.pulls > tried, 3)
            if self.pulls >= 3:
                break
            if self.pulls == tried:                      # he only looks, so she does it herself
                self.pull()
            tried = self.pulls
        while self.pulls < 3:
            self.pull()
            yield 0.4
        yield from self.plop(school, in_time)

    def pans(self, x, seconds):
        was = self.camera
        for k in range(int(seconds * 60)):
            q = (k + 1) / int(seconds * 60)
            self.camera = was + (x - was) * q * q * (3 - 2 * q)
            yield

    def pulling(self):
        down = self.pressing()
        if down and not self.was_down and self.pulls < 3:
            self.pull()
        self.was_down = down

    def pull(self):
        self.pulls += 1
        plug = self.school.plug
        plug.pop(1.12)
        plug.wiggle()
        self.thor.hop(8, 0.2)
        self.sound("metal")
        self.shake(1 + 2 * self.pulls, 0.2)
        for _ in range(3 * self.pulls):
            self.run(self.bubbles(plug.x + random.randint(-50, 50), 262))

    def bob(self, school):
        for one in school.rooms + [school.host]:
            one.z = one.y - (self.sea - 4 + (3 * math.sin(self.age * 2.4 + one.bobs)))
            one.ring.z = one.ring.y - (self.sea + 30 + (3 * math.sin(self.age * 2.4 + one.bobs)))
        school.host.board.z = school.host.board.y - self.sea - 38 - 3 * math.sin(self.age * 2.4 + 2.5)

    def bobbing(self, school):
        while self.part == "school":
            self.bob(school)
            yield

    def plop(self, school, in_time):
        """PLOP. Everybody goes around three times, and then it's quiet."""
        plug, thor = school.plug, self.thor
        self.part = "drains"
        self.sound("plug")
        self.freeze(0.12)
        self.shake(7, 0.4)
        if in_time:
            self.earn(3)
            self.good((plug.x, 200), 50)
        self.call("PLOP!")
        self.space.remove()
        school.chain.remove()
        self.run(self.flies_off(plug))
        everybody = school.rooms + [school.host]
        middle, turns = plug.x, 150
        for i, one in enumerate(everybody):
            one.a0, one.x0 = math.pi - math.pi * i / 3.5, one.x      # they spread out around the plug
        self.sound("wash")
        for k in range(turns):
            q = k / (turns - 1)
            self.sea = HIGHEST + (312 - HIGHEST) * q * q
            for one in everybody + [thor]:
                if one is thor:
                    a, r = 2.2 + q * 17, 120 * (1 - 0.55 * q)
                    foot = min(262, self.sea + 14)
                    thor.x, thor.z, thor.picture = middle + math.cos(a) * r, 270 - foot - 10 * math.sin(a), "swim_thor_2"
                    thor.angle = 0
                    thor.flip = math.sin(a) > 0
                    continue
                a, r, near = one.a0 + q * 17, 250 * (1 - 0.5 * q), min(1, k / 24)
                foot = min(272, self.sea - 4)
                one.x = one.x0 + (middle + math.cos(a) * r - one.x0) * near
                one.y = 262 + 3 * math.sin(a) * near     # who is in front of whom
                one.ring.y = one.y + 1
                one.z = one.y - foot - 26 * math.sin(a) * near
                one.ring.x, one.ring.z = one.x, one.z - 33
            school.host.board.x, school.host.board.z = school.host.x + 29, school.host.board.y - min(302, school.host.y - school.host.z + 38)
            if k % 26 == 0:
                self.sound("splash")
            yield
        for one in self.water:
            one.remove()
        self.water, self.sea = [], 400
        for one in self.brollies:
            one.alpha = 0
        yield from self.two_floors(school, in_time)

    def flies_off(self, plug):
        self.run(self.spins(plug))
        yield plug.toss(plug.x + 420, plug.y, 1.3, high=190)
        self.sound("metal")
        plug.alpha = 0

    def two_floors(self, school, in_time):
        """They all sit on the wet lawn, and the lights go on, one floor after the other."""
        thor = self.thor
        everybody = school.rooms + [school.host]
        for one, seat in zip(everybody, SITS):
            one.goal = school.left + seat
        for k in range(18):
            for one in everybody:
                one.x += (one.goal - one.x) * 0.25
                one.z += (one.y - 272 - one.z) * 0.3
                one.ring.x, one.ring.z = one.x, one.ring.y - 308
            yield
        thor.picture, thor.joint, thor.angle, thor.flip = "soaked_thor", "bottom", 0, False
        thor.x, thor.z = school.left + SITS[7], 270 - 304
        school.host.board.x, school.host.board.z = school.host.x + 29, school.host.board.y - 304
        self.call(None)
        yield 1.1
        for n, word in enumerate(("1st floor", "2nd floor")):
            lit = self.put("school_lit_%d" % (n + 1), school.wall.x, 322, 241)
            school.parts.append(lit)
            self.sound("switch")
            self.sound("mark")
            plate = Words(word, school.left + SIGNS, 256 - 76 * n, size=1, plate=True, color="#ffd9a0")
            school.parts.append(plate)
            yield 0.8
        up = Words("3rd floor", school.left + SIGNS, 104, size=1, plate=True, color="#8fa0c8")
        school.parts.append(up)
        self.sound("switch")
        yield 1.1
        duck = self.put("rubber_duck", thor.x, 248, 300)       # all that's left of the pool lands on his head
        z = 380
        while z > 52:
            z -= 9
            duck.z = max(z, 52)
            yield
        self.sound("duck")
        self.burst("drops", (thor.x, 244), 10)
        duck.pop(1.3)
        thor.wiggle()
        yield 0.5
        school.rooms[1].say("We only have two floors!", 5)               # not the one next to the signs
        yield 1.2
        for one in school.rooms[3::2]:                   # and now the others get it, too
            one.say("Oh.", 4)
            yield 0.3
        self.sound("laugh")
        yield 0.9
        self.best("found out", self.found)
        self.finish("The pool is gone!", "You got %d right." % self.found,
                    "%d of %d people believed in the pool." % (self.believe, ALL))
