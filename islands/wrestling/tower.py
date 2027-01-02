"""Year 2. Panther Junior Wrestling. All the little kids climb on the mascot, and he swings them over to the ropes."""
import math
import random

from minigame import Actor, KeyPlate, Words, clamp, pictures

from mat import Mat, Wrestler

HOLDS, SWING = 46, 13                                  # how far somebody on his back leans before they let go, and how far one push goes
GRIP, GROUND = 66, 272                                 # the same for the little ones, and where the floor is in here
JUMPS, UPWARD, FALLS = 2.0, 175, 520                   # how much faster than the tower they leave, how fast they go up, and how fast they come down again
BASE, STEP, KICK = 67, 13, 0.45                        # how high the first one sits, how much higher the next one, and how much the tower kicks back after a throw
TOP, SKY = 92, 168                                     # how much higher the last one may sit, so the sign isn't in front of anybody, and how much when all of them are up there
ROPE, LOW, BELL, FULL = 225, 66, 158, 7                # how far away the ropes hang, where they begin, where the bell is, and how many fit on one
CLIMBS, SLIDES, RUNS, SITS = 95, 260, 230, 0.8         # how fast they climb, slide down and run, and how long they sit there after a plop
MOST = ((0, 6), (24, 8), (44, 10), (62, 11))           # from this second on so many want to be up there
WHISTLES, STILL = (24, 50, 70), 3.5                    # nobody moves until the next one, and how long he gets to hold the tower still
ORANGES, DARK, LONG = 38, 60, 82                       # when there are orange slices, when it's night, and when everybody climbs up
SLOW, CALM = 1.4, 24                                   # so much slower it sways at first, and how long it's that slow
OPEN = 1.6                                             # once the sign says Space, it stays at least that long, and Space counts all that time
PAYS = (0, 5, 20, 50, 100)                             # one, two, three or four on the rope with one throw
KIDS = ["kid-" + who for who in "flower-braids parted braids messy scarf red-braids short curls blond round brown blond-curls dark dark-scarf".split()]
pictures("gold_kids.png", 42, 56, KIDS, turns=True)
pictures("gold_kids_walk.png", 42, 56, ["%s-%d" % (who, i) for who in KIDS for i in range(1, 9)], whole=True)
pictures("gold_kids_arms.png", 42, 66, ["%s-%s" % (who, does) for who in KIDS for does in ("up", "hugs")], whole=True)
pictures("gold_kids_fly.png", 60, 58, [who + "-flies" for who in KIDS], whole=True)
pictures("thor_lifts.png", 40, 79, "thor-lifts", whole=True)
pictures("front_row.png", 720, 58, "heads_1 heads_2", whole=True)
SAYS = ["Again!", "Me first!", "It's my turn!", "Higher!", "I can see Mount Rainier!", "Mom, look!", "I lost my shoe.", "Go faster!"]
# what the light does to them, from the gold evening to the night
EVENING = ((255, 236, 220), (255, 206, 190), (212, 194, 232), (176, 192, 234))


def between(a, b, k):
    return "#%02x%02x%02x" % tuple(int(x + (y - x) * k) for x, y in zip(a, b))


class Swing:
    """Something that sways on Thor's back. Going along with it makes it more, and going against it only a little less."""
    sway = speed = pushed = 0
    pushes, strong, against = 0, 1, 0.25

    def swing(self, way, beat, dt):
        self.pushed = self.pushed + dt if way and way == self.pushes else 0
        self.pushes, fast = way, 2 * math.pi / beat
        # a key that's only touched doesn't move anybody, and holding one down forever only leans to that side
        push = SWING * self.strong * way * (1 if way * self.speed >= 0 or self.pushed > 0.6 * beat else self.against) if self.pushed > 0.09 else 0
        self.speed += ((push - self.sway) * fast * fast - 2 * (0.05 if push else 0.2) * fast * self.speed) * dt
        self.sway += self.speed * dt

    def along(self):
        """The key that goes along with it."""
        return "right" if self.speed > 0 else "left"


class Kid(Wrestler):
    """One of the little ones. act is "waits", "runs", "hops", "on", "flies", "climbs", "slides", "sits" or "script"."""
    act, clock, fx, fz, rope, after_, sat = "waits", 0, 0, 0, 0, 0, 0

    def __init__(self, who, x, y, face):
        Wrestler.__init__(self, who, x, y, face)
        self.home = y


class Rope:
    """A thick rope with a bell at its top. It swings when somebody grabs it."""

    def __init__(self, game, side):
        self.game, self.side, self.x, self.tilt, self.turning, self.them, self.rung = game, side, 320 + ROPE * side, 0.0, 0.0, [], 0.0
        self.line = Actor("rope", self.x, -22, joint="top", shadow=False)
        self.bell = Actor("bell", self.x, -21, joint="top", shadow=False)

    def spot(self, z):
        """Where the rope is that high over the floor."""
        return self.x - math.sin(math.radians(self.tilt)) * (GROUND + 22 - z)

    def update(self, dt):
        self.turning += (-self.tilt * 26 - self.turning * 1.7) * dt
        self.tilt += self.turning * dt
        self.rung = max(0, self.rung - dt)
        self.line.angle = self.tilt
        self.bell.angle = 26 * self.rung * math.sin(self.game.time * 24) + self.tilt * 0.4

    def rings(self):
        self.rung = 1.0
        self.game.sound("rope_bell")
        self.game.burst("sparks", (self.x, 70), 6)


class Tower(Swing):
    """Everybody who's on Thor right now, from the bottom to the top, and everybody who's on the way."""

    def __init__(self, game):
        self.game, self.x, self.on, self.act, self.grip, self.jumps = game, 320, [], None, GRIP, JUMPS
        self.next, self.last, self.quiet, self.beat_, self.low, self.swung = 0.0, -9, 0, None, False, -9
        self.wrong = -9
        self.flown = 0.0                               # when somebody flew the last time
        self.open = self.sure = 0                      # so long the sign says Space, and he pressed it while it did
        self.lets, self.keeps = 0, False               # he pressed Space and they go in a moment, and in the lesson they don't stop swinging

    def swing(self, way, beat, dt):
        """A hand on a mouse is always a little late, so it pushes harder, until it's enough. And when nobody may move, leaning against it stops them sooner."""
        if self.game.frozen:
            against = way * self.speed < 0
            self.speed *= 1 - min(1, (2.4 if against else 1.1) * dt)
            # a mouse is always somewhere, so for it hands off means that nothing pushes
            way = 0 if against or self.game.by_mouse else way
        if self.lets or self.keeps:
            # they're about to fly, so it goes on by itself until they do
            fast = 2 * math.pi / beat
            self.speed -= self.sway * fast * fast * dt
            if self.keeps and not self.ready(1):
                # somebody else climbed up, so it takes a little more
                self.speed *= 1 + dt
            self.sway += self.speed * dt
            self.pushed = 0
            return
        self.against = 0 if self.game.by_mouse or self.game.calm() else 0.25
        self.strong = 1 if not self.game.by_mouse else 1.7 if self.sway ** 2 + (self.speed * beat / 6.3) ** 2 < 2700 else 0.5
        was = self.fastest()
        if self.says() and way and (way * self.speed < 0 or was * beat / 6.3 > self.grip - 12):
            way = 0                                    # whoever reads the sign can't push them out of it any more
        Swing.swing(self, way, beat, dt)
        now = self.fastest()
        if self.says() and now < was:
            k = was / max(1, now) * (1 + dt if self.act == self.throw and not self.reaches(1, 0.92 * was) else 1)
            self.speed, self.sway = self.speed * k, self.sway * k
        if abs(self.sway) > 22:
            self.swung = self.game.time

    def beat(self):
        """How long it takes them to sway there and back. More of them take longer, and for somebody who has trouble it's slower."""
        return self.beat_ or (0.95 + 0.07 * len(self.on)) * self.pace()

    def says(self):
        """If the sign says Space right now. Then they keep swinging until he has read it."""
        return not self.game.frozen and self.game.time < self.open

    def pace(self):
        """How much slower it is than for somebody who knows it, and when nobody flew for a while it gets slow again. They fly just as far."""
        waited = clamp((self.game.time - self.flown - 7) / 4, 0, 1) if self.game.began else 0
        return max(1, self.game.ease) * (1 + (SLOW - 1) * max(self.game.early(), waited))

    def fastest(self):
        """How fast they are in the middle when it goes on like this."""
        return math.sqrt(self.speed ** 2 + (self.sway * 2 * math.pi / self.beat()) ** 2)

    def heading(self, ahead=0):
        """The side they'll move to that many seconds from now."""
        fast = 2 * math.pi / self.beat()
        return 1 if self.speed * math.cos(fast * ahead) - self.sway * fast * math.sin(fast * ahead) >= 0 else -1

    def ready(self, side):
        """If Space gets them to the rope on that side."""
        return len(self.on) > 3 and self.reaches(side, 0.92 * self.fastest()) and self.room(side)

    def step(self):
        """With many of them they sit closer together."""
        return min(STEP, (SKY if self.beat_ else TOP) / max(1, len(self.on) - 1))

    def upward(self, i):
        """Whoever starts lower because of that jumps a little higher, and gets just as far."""
        return UPWARD + 1.1 * (STEP - self.step()) * i

    def many(self):
        """So many fly at once: the upper third."""
        return max(2, int(len(self.on) / 3 + 0.5))

    # ---- his hands

    def space(self):
        if self.act:
            self.act()

    def throw(self, gift=False):
        """He lets go. They fly when they're the fastest, so whoever is early only waits a moment."""
        game, now = self.game, self.game.time
        if game.frozen or self.lets or len(self.on) < 3 or now - self.last < 0.45:
            return
        self.sure = self.says()
        if not self.keeps and not self.sure and not self.reaches(1, self.fastest()):
            # much too slow, so they only giggle, and whoever does it again and again shakes them out of the swing
            if now - self.wrong < 2:
                self.speed, self.sway = self.speed * 0.3, self.sway * 0.5
            self.last, self.wrong = now - 0.2, now
            for kid in self.on:
                kid.hop(4, 0.15)
            game.sound("cloth")
            game.missed("Swing them more first!")
            return
        far = self.fastest() * self.beat() / (2 * math.pi)
        if self.sway * self.speed < 0 or (self.sure or game.calm()) and abs(self.sway) > 0.5 * far:
            self.lets = 1 if self.sway * self.speed < 0 else 2
            self.gift = gift
            return
        self.off(gift, abs(self.sway) > 0.7 * far)

    def off(self, gift=False, late=False):
        """The upper third jumps off, each of them with the speed they have right then, so they fan out."""
        game, on = self.game, self.on
        way, n = self.heading(), len(on)
        fast = way * (abs(self.speed) if late else max(abs(self.speed), 0.92 * self.fastest()))
        while self.sure and fast * way < 400 and not self.reaches(way, abs(fast)):
            fast *= 1.04                               # the sign said Space, so they get there
        why = "Too late!" if late else "" if self.room(way) else "That rope is full!"
        many, self.last, self.lets, self.keeps, self.open = self.many(), game.time, 0, False, 0
        group = {"way": way, "left": many, "got": 0, "tall": n, "double": game.night_side == way, "gift": gift, "why": why}
        for i in range(n - many, n):
            self.lets_fly(on[i], self.fling(i, fast), self.upward(i), group)
        self.on, self.flown = on[:n - many], game.time
        game.shots, game.flew = game.shots + 1, game.flew + many
        self.speed *= -KICK
        self.sway *= 0.6
        game.sound("whoosh")
        self.shout(random.choice(self.on or [game.thor]), ("Whee!", "Me too!", "Now me!"), 0.25)

    def fling(self, i, fast):
        """How fast the one at that place leaves, when the top of the tower is that fast."""
        return self.jumps * self.pace() * fast * ((i + 1) / len(self.on)) ** 1.3

    def lets_fly(self, kid, fx, fz, group):
        kid.act, kid.fx, kid.fz, kid.group, kid.does = "flies", fx, fz, group, "flies"
        kid.past = False

    # ---- every step

    def update(self, dt):
        game = self.game
        way = game.way(self.x) if self.act else 0
        was = self.sway
        self.swing(way, self.beat(), dt)
        if game.frozen or self.act != self.throw:
            self.lets = 0
        elif self.lets and was * self.sway <= 0 and (self.room(self.heading()) or not self.room(-self.heading())):
            # when one rope is full, they wait for the other one
            self.off(self.gift)
        if self.act == self.throw and not game.frozen:
            self.fills(dt)
            if self.on and abs(self.sway) > self.grip and not self.lets and not self.keeps and game.time - self.last > 0.2:
                # the one on top can't hold on any more
                self.last = game.time - 0.25
                kid = self.on.pop()
                side = 1 if self.sway > 0 else -1
                self.lets_fly(kid, 150 * side, 120, None)
                self.sway *= 0.93
                self.shout(kid, ("Aaah!", "Oops."), 0.5)
        self.stand(dt)
        for kid in game.kids:
            getattr(self, "is_" + kid.act)(kid, dt)
        for rope in game.ropes:
            rope.update(dt)

    def stand(self, dt):
        """Puts everybody where they are on the tower, left and right in turns, so that every face can be seen. The ones at the top sway the most."""
        thor, on, step, soon = self.game.thor, self.on, self.step(), min(1, dt * 14)
        for i, kid in enumerate(on):
            part, side = (i + 1) / len(on), -1 if i % 2 else 1
            kid.does, kid.face = "hugs", "west" if side > 0 else "east"
            kid.x += (self.x + self.sway * part ** 1.3 + 13 * side - kid.x) * soon
            kid.z += ((44 if self.low else BASE) + step * i - kid.z) * soon
            # whoever is further up stands behind the others
            kid.y, kid.angle = GROUND - 1 - i / 50, self.sway * 0.5 * part - 4 * side
        if self.act and self.act != self.game.escape:
            # both paws up, and he looks to where they lean
            thor.picture, thor.x, thor.angle = "thor-lifts", self.x + self.sway * 0.1, self.sway * 0.14
            if abs(self.sway) > 8:
                thor.flip = self.sway < 0

    def fills(self, dt):
        """There's always somebody who wants to climb up."""
        game = self.game
        self.next -= dt
        coming = len([k for k in game.kids if k.act in ("runs", "hops")])
        if self.next < 0 and not self.keeps and len(self.on) + coming < game.most():
            ready = [k for k in game.kids if k.act == "waits"]
            if ready:
                self.next = 0.25
                kid = min(ready, key=lambda k: abs(k.x - self.x))
                kid.act, kid.does, kid.angle, kid.z = "runs", None, 0, 0

    def shout(self, kid, lines, often):
        """One after the other, or nobody can read any of it. Once the tower is up at the line at the top nobody on it talks, and while a bell rings nobody does."""
        high = GROUND - self.on[-1].z if self.on else 999
        if self.game.time > max(self.quiet, self.game.word_till) and kid.y - kid.z > 114 and high > 114 and random.random() < often:
            self.quiet = self.game.time + 1.6
            kid.say(random.choice(lines), 1.2)

    # ---- what each of them is doing

    def is_waits(self, kid, dt):
        if not self.game.frozen and random.random() < dt * 0.5:
            kid.hop(8, 0.25)

    def is_script(self, kid, dt):
        """Somebody else moves this one."""

    def is_on(self, kid, dt):
        """On the tower."""

    def is_runs(self, kid, dt):
        """To Thor, and then up."""
        if self.game.frozen:
            return
        to = self.x + (44 if kid.x > self.x else -44)
        kid.z += (self.game.soft(kid.x) - kid.z) * min(1, dt * 16)
        kid.face = "west" if kid.x > self.x else "east"
        kid.y += (GROUND + 3 - kid.y) * min(1, dt * 8)
        kid.x += clamp(to - kid.x, -RUNS * dt, RUNS * dt)
        if abs(to - kid.x) < 2:
            kid.act, kid.clock, kid.does, kid.from_ = "hops", 0, "flies", (kid.x, kid.z)

    def is_hops(self, kid, dt):
        """In one big jump on top of whoever is up there."""
        kid.clock += dt / 0.26
        k, top = min(1, kid.clock), BASE + self.step() * len(self.on)
        kid.x = kid.from_[0] + (self.x + self.sway - kid.from_[0]) * k
        kid.z = kid.from_[1] + (top - kid.from_[1]) * k + 120 * k * (1 - k)
        if k == 1:
            if not self.act:
                kid.act, kid.fx, kid.fz, kid.group, kid.past = "flies", 60, 0, None, True
                return
            kid.act = "on"
            self.on.append(kid)
            self.game.sound("cloth")
            self.shout(kid, SAYS, 0.16)

    def is_flies(self, kid, dt):
        """Through the sun, with the arms out. At the rope they hold on, and otherwise there's a soft mat."""
        game, before = self.game, kid.x
        kid.fz -= FALLS * dt
        kid.x += kid.fx * dt
        kid.z += kid.fz * dt
        kid.y = GROUND - 2
        kid.face = "east" if kid.fx > 0 else "west"
        # their faces are to us, so nobody lies flat in the air, and they wobble a little
        kid.angle = clamp(0.75 * math.degrees(math.atan2(kid.fx, max(30, kid.fz + 120))), -56, 56) + 7 * math.sin(game.time * 11 + kid.home)
        side = 1 if kid.fx > 0 else -1
        rope = game.ropes[0 if side < 0 else 1]
        at = rope.spot(kid.z)
        if kid.group and not kid.past and (kid.x - at) * side >= -8:
            kid.past = True
            if kid.z > BELL - 6 and kid.z < BELL + 66:
                # right into the bell, with the head
                rope.rings()
                game.rang(kid, 20)
                kid.group["got"] += 1
                kid.fx, kid.fz, kid.x = -kid.fx * 0.15, 40, before
                self.decided(kid.group)
            elif kid.z > LOW - 26 and len(rope.them) < FULL:
                self.grabs(kid, rope)
                kid.group["got"] += 1
                self.decided(kid.group)
        floor = game.soft(kid.x)
        if kid.z <= floor and kid.fz < 0:
            self.plops(kid, floor)

    def grabs(self, kid, rope):
        kid.act, kid.rope, kid.z, kid.angle, kid.does = "climbs", rope, max(kid.z, LOW - 8), 0, "hugs"
        kid.face = "east" if rope.side > 0 else "west"
        kid.turned = 6 * rope.side * (-1 if len(rope.them) % 2 else 1)
        rope.them.append(kid)
        rope.turning -= 0.16 * kid.fx
        self.game.sound("rope")

    def is_climbs(self, kid, dt):
        """Up the rope, and with the head against the bell."""
        game, rope = self.game, kid.rope
        if not game.frozen:
            over = [k for k in rope.them if k is not kid and 0 <= k.z - kid.z < 17 and k.act == "climbs"]
            if not over or over[0].z == kid.z:
                kid.z += CLIMBS * dt
        kid.x, kid.y = rope.spot(kid.z + 20) - 9 * rope.side, GROUND - 3 - kid.z / 400
        # hand over hand
        kid.angle = 7 * math.sin(kid.z / 7) + rope.tilt
        if kid.z > BELL:
            rope.rings()
            game.rang(kid)
            kid.act = "slides"

    def is_slides(self, kid, dt):
        rope = kid.rope
        kid.z -= SLIDES * dt
        kid.x, kid.y, kid.angle = rope.spot(kid.z + 20) + 11 * rope.side, GROUND - 4, rope.tilt
        if kid.z < 60:
            rope.them.remove(kid)
            kid.fx, kid.fz, kid.group, kid.act, kid.past, kid.does = -120 * rope.side, 60, None, "flies", True, "flies"

    def plops(self, kid, floor):
        """Onto the soft mat, and it bounces."""
        game = self.game
        kid.act, kid.z, kid.angle, kid.clock, kid.does = "sits", floor, 0, SITS if kid.group is not None or kid.fz < -260 else 0.12, None
        kid.face = "south"
        kid.pop(1.18)
        kid.hop(12, 0.25)
        game.sound("kid_lands")
        game.burst("dust", (kid.x, GROUND - floor), 4)
        kid.x = clamp(kid.x, 22, 618)
        if kid.group:
            self.decided(kid.group)

    def is_sits(self, kid, dt):
        """Looks at him for a moment."""
        kid.clock -= dt
        if kid.clock < 0 and not self.game.frozen:
            kid.act = "waits"
            x = clamp(kid.x + random.choice((-34, 34)), 40, 600)
            x = x if abs(x - 320) > 84 else 320 + (92 if x > 320 else -92)
            kid.toss(x, kid.home, 0.28, 12, z=self.game.soft(x))

    def decided(self, group):
        """When the last one of a throw has landed somewhere, it counts how many are on the rope."""
        group["left"] -= 1
        if group["left"] == 0:
            self.game.counted(group)

    def right(self):
        """The key somebody presses who knows how it goes."""
        if not self.act:
            return None
        if self.act == self.game.escape:
            return "space"
        if self.game.frozen:
            return None if abs(self.sway) < 8 else "left" if self.speed > 0 else "right"
        if self.act == self.throw and len(self.on) >= 5 and self.fits():
            return "space"
        if self.act == self.game.all_of_them and len(self.on) > 20 and abs(self.speed) > 95 and abs(self.sway) < 16:
            return "space"
        far = math.sqrt(self.sway ** 2 + (self.speed * self.beat() / 6.28) ** 2)
        return None if far > self.grip - 10 else self.along()

    def fits(self):
        """If all of them would get to the rope right now."""
        side = 1 if self.speed > 0 else -1
        return abs(self.sway) <= 30 and self.reaches(side, abs(self.speed), self.sway) and self.room(side)

    def reaches(self, side, fast, sway=0):
        """If all of them get to the rope on that side with that speed."""
        n = len(self.on)
        if fast * self.pace() < 45:
            return False
        for i in range(n - self.many(), n):
            t = (ROPE - sway * ((i + 1) / n) ** 1.3 * side) / max(1, self.fling(i, fast))
            if BASE + self.step() * i + self.upward(i) * t - FALLS / 2 * t * t < LOW - 16:
                return False
        return True

    def room(self, side):
        return len(self.game.ropes[0 if side < 0 else 1].them) + self.many() <= FULL


class Juniors(Mat):
    title = "Little Wrestlers"
    how = "Swing the tower of kids left and right with the arrow keys. Then press Space. The top ones fly to the ropes and ring the bells."
    controls = [("left right", "swing"), ("space", "let them fly"), ("mouse", "swing them with it, click to let them fly")]
    arrows_by = "mouse"
    scene = "window"
    goals = (900, 3900, 6100)
    school = "Panther Junior Wrestling is for kids from five on, and it practices at Mountain View Middle School."
    sounds_like = "kids"
    moves = [("dust", 216, 40, 208, 214)]
    frozen, night_side, evening, rung, stood, began, key_there, big = False, 0, 0.0, 0, 0, None, False, False
    shots, flew, double = 0, 0, None
    go_side = 1                                        # where the sign with Space hangs
    fine, told = 0, -9                                 # so many good throws in a row, and when he last read what was wrong

    def start(self):
        self.furnish()
        self.spot.remove()
        self.lamp.remove()
        # the same window later in the evening
        self.later = [Actor(name, 320, 342, layer="floor", alpha=0, shadow=False) for name in ("window_red", "window_violet", "window_night")]
        self.ropes = [Rope(self, -1), Rope(self, 1)]
        self.mats = [Actor("soft_mats", 320 + ROPE * side, 236, z=-38, joint="bottom", shadow=False, flip=side > 0) for side in (-1, 1)]
        self.fans = [Actor("heads_%d" % i, 320, 322 + i, layer="air", joint="bottom", shadow=False) for i in (1, 2)]
        self.ref.x, self.ref.y, self.ref.face = 226, 243, "east"
        self.thor.x, self.thor.y, self.thor.face = 320, GROUND, "south"
        self.kids = []
        for i, who in enumerate(KIDS):
            side = -1 if i % 2 else 1
            # some of them wait on the mats, like on stairs
            x = 320 + side * (90 + 27 * (i // 2))
            # the first one on each side looks at Thor, and the ones behind him look at us
            kid = Kid(who, x, GROUND - 8 + (i * 5) % 9, "south" if i > 1 else "west" if side > 0 else "east")
            kid.z = self.soft(x)
            self.cast.append(kid)
            self.kids.append(kid)
        self.tower = self.now = Tower(self)
        # the gym's cat sits in the window
        self.cat = Actor("cat", 420, 344, z=135, layer="floor", joint="bottom", shadow=False)
        self.run(self.naps())
        self.ease = 1 + 0.12 * self.lost_rounds
        # one key on each side of the tower, and the one that's right just now is bright
        self.tips = {side: KeyPlate(x=320 + 92 * side, y=150) for side in (-1, 1)}

    # ---- the help

    def early(self):
        """1 in the lesson and until the first whistle, and then less and less."""
        return 1 - clamp((self.time - self.began - CALM) / 30, 0, 1) if self.began else 1

    def calm(self):
        """At first, after a lost round and after something went wrong, a late Space counts for the next swing."""
        return self.early() == 1 or self.lost_rounds > 0 or self.fine < 1

    def missed(self, why):
        """Says what was wrong, but not all the time."""
        self.fine = 0
        if self.time - self.told > 1.6:
            self.told = self.time
            self.float(why, (320, 290), "bad")

    def hints(self):
        """The arrow they swing to, or Space when they'd get to the rope. It's gone once he knows how it goes."""
        tower, tips = self.tower, self.tips
        last = tower.act == self.all_of_them
        if self.over or self.frozen or tower.lets or not last and (tower.act != tower.throw or self.fine > 3 and self.time - tower.last < 4):
            for tip in tips.values():
                tip.show()
            return
        # a little ahead, because nobody presses right away
        side = tower.heading(0 if tower.keeps else 0.2)
        go = len(tower.on) > 20 and tower.fastest() > 75 if last else tower.keeps or tower.ready(side)
        if not tower.keeps:
            if not tower.says():
                # it stays where it is as long as one of the ropes has room, and at night it hangs on the side with the bell that counts twice
                more = tower.open and tower.ready(-side)
                self.go_side = self.night_side or (self.go_side if tower.open and go else side if go else -side)
                tower.open = self.time + OPEN if go or more else 0
            go, side = tower.says(), self.go_side if tower.says() else side
        for s, tip in tips.items():
            tip.x = 320 + (122 if go else 92) * s      # a wide sign hangs further out, so nobody's head swings into it
        if go:
            tips[side].show("click" if self.by_mouse else "space", "Let go!")
            tips[-side].show()
        else:
            tips[side].show("right" if side > 0 else "left", "Swing")
            tips[-side].show("left" if side > 0 else "right", "Swing", now=False)

    # ---- the place

    def soft(self, x):
        """How high the mats are there. They lie like stairs under the ropes."""
        far = abs(abs(x - 320) - ROPE)
        return 66 if far < 42 else 44 if far < 64 else 22 if far < 86 else 0

    def most(self):
        """How many want to be up there."""
        gone = self.time - self.began if self.began else 0
        return [m for a, m in MOST if a <= gone][-1] if self.began else 6

    def update(self, dt):
        Mat.update(self, dt)
        self.hints()
        # the sun goes down while they play
        part = self.evening
        for i, late in enumerate(self.later):
            late.alpha = clamp(part - i, 0, 1)
        i = min(2, int(part))
        light = between(EVENING[i], EVENING[i + 1], round((part - i) * 8) / 8)
        for kid in self.kids:
            kid.tint = light
        self.ref.tint = self.thor.tint = self.cat.tint = light
        for rope in self.ropes:
            rope.line.tint = rope.bell.tint = light
        for i, row in enumerate(self.fans):
            row.z = 1.5 * abs(math.sin(self.time * 1.6 + i * 1.3))

    def naps(self):
        """The cat licks its paw, jumps when somebody rings a bell, and sleeps at night, until all the bells ring at the same time."""
        cat, heard, awake, i = self.cat, 0, False, 0
        while True:
            if self.big and not awake:
                awake, cat.picture = True, "cat"
                for _ in range(5):
                    yield cat.hop(11, 0.24)
                heard = self.rung + 20
            elif self.evening > 2.9 and not awake:
                cat.picture = "cat-asleep"
                yield 0.3
            elif self.rung > heard:
                heard, cat.picture = self.rung, "cat"
                yield cat.hop(6, 0.2)
                yield 0.9
            else:
                i += 1
                for look in ("cat-lick", "cat-blink") * 4 if i % 4 == 0 else ("cat-blink", "cat"):
                    cat.picture = look
                    yield 0.18
                cat.picture = "cat"
                yield 0.8

    def getting_dark(self, to, seconds):
        """The sun is that far down now."""
        was = self.evening
        for i in range(int(seconds * 10)):
            self.evening = was + (to - was) * (i + 1) / (seconds * 10)
            yield 0.1

    # ---- what it counts

    def rang(self, kid, points=0):
        """Somebody was at the bell."""
        self.rung += 1
        if points:
            # next to the bell and not on it, and only one at a time
            words = self.time > self.word_till
            self.good((206 if kid.x < 320 else 434, 60) if words else None, points, "Right into the bell!")
            if words:
                self.word_till = self.time + 1.5
                for one in self.kids:
                    one.hush()

    word_till = 0                                      # so long the words next to a bell are there

    def counted(self, group):
        """All of them have landed somewhere, and it's better when many are on the rope."""
        got, tower = group["got"], self.tower
        x = 320 + ROPE * group["way"]
        if not got:
            self.streak = 0
            self.easier(0.04)
            self.missed(group["why"] or "Too short!")
            return
        self.fine += 1
        points = 0 if group["gift"] else PAYS[min(4, got)] * (2 if group["double"] else 1)
        self.good((x, 166 if self.double and self.double.alpha and abs(self.double.x - x) < 90 else 128), points, {1: "", 2: "Two!", 3: "Three at once!"}.get(got, "Four at once!") if got > 1 else None)
        if got > 1:
            self.lifts("green")
        for row in self.fans:
            row.hop(5 + 3 * got, 0.3)
        if got > 2:
            self.shake(2, 0.15)
            self.cheer([])
        if self.night_side and group["way"] == self.night_side:
            self.night_side = -self.night_side
            self.shine_on()

    def shine_on(self):
        """At night one of the bells glows, and there everybody counts twice."""
        for rope in self.ropes:
            rope.bell.lit = rope.side == self.night_side
            if rope.bell.lit:
                rope.bell.pop(1.3)
        self.double.x = 320 + ROPE * self.night_side
        self.double.alpha = 1

    # ---- the round

    def escape(self):
        """Space, for the first time. He gets up with everybody on him."""
        self.up = True

    def play(self):
        tower = self.tower
        yield from self.on_the_bottom()
        yield from self.first_throw()
        self.clock, self.began = LONG, self.time
        self.wants("Swing, then click!" if self.by_mouse else "Swing, then press Space!", lambda: "Bells so far: %d" % self.rung)
        self.run(self.getting_dark(1, 24))
        yield from self.whistle_at(WHISTLES[0])
        yield self.until(lambda: self.gone_by(ORANGES))
        yield from self.oranges()
        self.run(self.getting_dark(2, 14))
        yield from self.whistle_at(WHISTLES[1])
        yield self.until(lambda: self.gone_by(DARK - 2))
        self.run(self.getting_dark(3, 3))
        yield self.until(lambda: self.gone_by(DARK))
        self.night_side = 1
        self.double = Words("x2", 0, 60, 2, "#ffe08a", alpha=0)
        self.shine_on()
        self.sound("switch")
        self.tell("One bell is glowing!", "%s when they swing to that side. It counts twice." % ("Click" if self.by_mouse else "Press Space"), 4.5)
        yield from self.whistle_at(WHISTLES[2])
        yield self.until(lambda: self.clock < 0.5)
        self.clock = None
        yield from self.everybody()

    def gone_by(self, seconds):
        return self.time - self.began >= seconds

    def on_the_bottom(self):
        """That's how one of the two starts in the second period of a match."""
        tower, thor = self.tower, self.thor
        thor.play("pins", 0.2, stay=True)
        tower.on = self.kids[1:4]
        for i, kid in enumerate(tower.on):
            kid.act, kid.x, kid.z = "on", 320, 44 + 14 * i
        self.up, tower.act, tower.low = False, self.escape, True
        self.call("You're on the bottom. Get up!", "Press Space when she blows the whistle.")
        yield 1.4
        self.up = False
        self.whistle(0.5)
        key = KeyPlate("space", "Get up", x=320, y=138)
        self.key_there = True
        yield self.until(lambda: self.up, 5)
        key.remove()
        thor.stop()
        thor.hop(26, 0.3)
        self.sound("whoosh")
        for kid in tower.on:
            kid.hop(20, 0.35)
        self.good((320, 120), 10 if self.up else 0, "Escape!")
        self.lifts("green")
        self.shake(3, 0.2)
        tower.act, tower.low = tower.throw, False
        yield 0.7

    def first_throw(self):
        """First only the swinging, and then only Space. Nothing can go wrong in here."""
        tower = self.tower
        self.call("Swing them left and right!", "Move the mouse to the bright arrow." if self.by_mouse else "Press the arrow key that's bright.")
        began = self.time
        yield self.until(lambda: tower.ready(tower.heading()), 22)
        if tower.ready(tower.heading()):
            # now they swing by themselves, until he has done it once
            self.call("Now let them fly!", "Click." if self.by_mouse else "Press Space.")
            tower.keeps = True
            yield self.until(lambda: tower.last > began and not tower.lets, 12)
            if tower.keeps:
                tower.throw(True)
                yield self.until(lambda: not tower.keeps, 2)
            tower.keeps = False
            self.call("There they go!", "Everybody on the rope rings the bell.")
        yield self.until(lambda: self.rung, 4)
        self.call()

    def whistle_at(self, seconds):
        """When it blows, nobody moves until it blows again. He has to hold the tower still."""
        tower = self.tower
        yield self.until(lambda: self.gone_by(seconds))
        yield self.until(lambda: len(tower.on) >= 3, 3)
        self.whistle(0.5)
        self.frozen, since, still, moving = True, self.time, 0, self.time - tower.swung < 3
        self.tell("Freeze!", "Take your hands off the keys until the next whistle.", 4)
        got = False
        while self.time - since < STILL * max(1, self.ease) and not got:
            still = still + 0.05 if abs(tower.sway) < 13 and abs(tower.speed) < 75 else 0
            got = still > 1.1
            yield 0.05
        if got and not moving:
            self.float("Nobody moved.", (self.ref.x, 150))
        elif got:
            self.stood += 1
            self.good((self.ref.x, 150), 60 // self.times, "Nobody moved!")
            self.lifts("green")
        else:
            self.float("Somebody moved.", (self.ref.x, 150), "bad")
            self.lifts("red")
        self.whistle(0.5)
        self.frozen = False
        self.tell("Swing, then click!" if self.by_mouse else "Swing, then press Space!", None, 0.1)

    def oranges(self):
        """Every practice has them. After that all their hands stick to him."""
        tower = self.tower
        crate = Actor("oranges", 700, GROUND + 8, joint="bottom")
        self.sound("paper")
        self.tell("Orange slices!", "Their hands are sticky now, so they hold on longer.", 4)
        yield crate.glide(430, GROUND + 8, 0.8)
        for kid in self.kids:
            if kid.act in ("on", "waits"):
                slice_ = Actor("orange", crate.x, GROUND - 20, layer="air", shadow=False)
                self.run(self.to_mouth(slice_, kid))
                yield 0.09
        tower.grip, tower.jumps = 88, 1.65
        yield 0.6
        yield crate.glide(700, GROUND + 8, 0.9)
        crate.remove()

    def to_mouth(self, slice_, kid):
        yield slice_.toss(kid.x, kid.y, 0.4, 40, z=kid.z + 22)
        self.sound("pick")
        slice_.remove()
        kid.hop(6, 0.2)

    # ---- the end

    def everybody(self):
        """All of them and their little brothers and sisters. One swing takes forever, and then they all let go at once."""
        tower = self.tower
        self.night_side = 0
        self.double.remove()
        for rope in self.ropes:
            rope.bell.lit = False
        self.wants()
        # the sign hangs at the bottom now, because the tower gets as high as the hall
        self.call("Everybody!", "The little brothers and sisters are coming too.", over=318)
        self.whistle(0.4)
        yield 0.4
        for i in range(12):
            kid = Kid(KIDS[1 + i], (-40, 680)[i % 2] + (i - 6) * 9, GROUND + 3, "east" if i % 2 == 0 else "west")
            kid.act = "waits"
            self.cast.append(kid)
            self.kids.append(kid)
        small = self.kids[0]
        if small in tower.on:
            tower.on.remove(small)
        for kid in self.kids:
            if kid.act not in ("on",) or kid is small:
                kid.act, kid.does, kid.angle, kid.z = "script", None, 0, 0 if kid.act not in ("climbs", "slides", "flies") else kid.z
        for rope in self.ropes:
            rope.them = []
        tower.on.insert(0, small)
        small.act = "on"
        tower.act, tower.grip, tower.beat_ = self.all_of_them, 999, 2.6
        self.big = False
        them = [k for k in self.kids if k.act == "script"]
        them.sort(key=lambda k: abs(k.x - 320))
        for i, kid in enumerate(them):
            self.after(i * 0.13, self.up_he_goes, kid)
        yield self.until(lambda: len(tower.on) >= len(self.kids) - 1 or tower.says(), 7)
        yield 0.1
        end, said, seen = self.time + 13, None, -9
        while not self.big and self.time < end:
            # the same thing the sign next to them says
            if tower.says():
                seen = self.time
            go = self.time - seen < 0.4        # it's gone for a blink between two swings
            if go != said:
                said = go
                if go:
                    self.call("Now let all of them fly!", "Click." if self.by_mouse else "Press Space.", over=318)
                else:
                    self.call("Swing all of them!", "Move the mouse to the bright arrow." if self.by_mouse else "Press the arrow key that's bright.", over=318)
            yield
        self.call()
        yield from self.all_fly(small)
        yield from self.little_one(small)

    def up_he_goes(self, kid):
        """Runs there and climbs up all the others."""
        to = 320 + (40 if kid.x > 320 else -40)
        kid.face = "west" if kid.x > 320 else "east"
        kid.does = None
        yield kid.glide(to, GROUND + 3, abs(kid.x - to) / 420)
        kid.act, kid.clock, kid.does, kid.from_ = "hops", 0, "flies", (kid.x, kid.z)

    def all_of_them(self):
        """Space, with all of them on him."""
        tower = self.tower
        if len(tower.on) > 20 and (abs(tower.speed) > 60 or tower.says()):
            self.big = True

    def all_fly(self, small):
        """Both ropes full from top to bottom, and both bells go like crazy. Whoever never let go only gets a pile of kids."""
        tower = self.tower
        way, them, great = 1 if tower.speed > 0 else -1, [k for k in tower.on if k is not small], self.big
        tower.act, tower.on = None, [small]
        tower.sway = tower.speed = 0
        self.thor.angle = 0
        if great:
            self.slow(1.5, speed=0.4)
            self.sound("whoosh")
        else:
            self.sound("groan")
        for i, kid in enumerate(reversed(them)):
            side = way if i % 2 == 0 else -way
            kid.act, kid.does = "script", "flies"
            kid.face = "east" if side > 0 else "west"
            self.after(i * 0.03, self.one_flies, kid, side, i // 2, great)
        self.shake(5, 0.4)
        yield 1.7 if great else 1.2
        if great:
            self.good((320, 96), 100, "All of them!")
            self.rung += 14
            self.cheer([])
            for i in range(12):
                self.ropes[i % 2].rings()
                for row in self.fans:
                    row.hop(9, 0.25)
                yield 0.14
        yield 0.5

    def one_flies(self, kid, side, i, great):
        kid.turn(52 * side, 0.2)
        if great and i < FULL:
            # one under the other on the rope
            rope, z = self.ropes[0 if side < 0 else 1], 188 - 17 * i
            yield kid.toss(rope.x - 9 * side, GROUND - 3 - z / 400, 0.95 + i * 0.05, 60, z=z)
            kid.does, kid.angle = "hugs", 0
            kid.swings = 4
            rope.turning -= 14 * side
        else:
            x = 320 + side * random.uniform(120, 290)
            yield kid.toss(x, GROUND + random.randint(-8, 12), 0.8 + i * 0.03, 50, z=self.soft(x))
            kid.angle, kid.does, kid.face = 0, None, "south"
            kid.pop(1.15)
            self.sound("kid_lands")

    def little_one(self, small):
        """Then it's quiet. Something is still sitting on his head."""
        thor, tower = self.thor, self.tower
        for kid in self.kids:
            if kid is not small:
                kid.y = min(kid.y, GROUND - 6)
                if kid.does == "hugs":
                    kid.swings = 0
        self.now = None
        # whoever stands around on the floor makes room for the two of them
        for i, kid in enumerate([k for k in self.kids if k is not small and k.does != "hugs" and 140 < k.x < 350]):
            self.run(self.makes_room(kid, 372 + 27 * (i % 4), i * 0.12))
        small.act, small.does, small.face, small.angle = "script", "hugs", "east", 0
        small.stop()
        # he's dizzy
        thor.angle = 0
        self.run(self.out_of_his_way())
        for i, x in enumerate((286, 306, 262, 290, 248, 262)):
            thor.glide(x, GROUND, 0.42)
            thor.turn((9, -9)[i % 2], 0.4)
            small.glide(x + (5, -5)[i % 2], GROUND - 1, 0.42)
            if i % 2 == 0:
                self.burst("stars", (x, GROUND - 74), 3)
            yield 0.42
        thor.turn(0, 0.2)
        thor.picture, thor.flip, thor.face = "thor", False, "east"
        small.does, small.face = None, "east"
        yield small.toss(322, GROUND + 2, 0.4, 18)
        small.does, small.angle, small.z, small.face = None, 0, 0, "west"
        thor.face = "east"
        yield 0.5
        # she jumps up and pokes his nose with one finger
        yield small.glide(312, GROUND + 2, 0.4)
        yield 0.4
        small.does = "hugs"
        self.sound("whoosh")
        small.toss(303, GROUND + 2, 0.36, 40)
        yield 0.18
        thor.turn(-88, 0.4)
        # far enough to the left, because the card with the points comes into the middle
        yield thor.toss(216, GROUND, 0.4, 12, z=12)
        thor.thump(7)
        self.sound("mat")
        self.shake(6, 0.35)
        for row in self.fans:
            row.hop(12, 0.3)
        small.does, small.face = "hugs", "west"
        # she kneels behind him and has both hands on his shoulder
        yield small.toss(168, GROUND - 5, 0.4, 44, z=12)
        self.him_y = GROUND
        self.run(self.flop(180, -1))
        yield 0.75
        number = Words("", 178, 128, 3, "#ffe08a")
        for word in ("ONE!", "TWO!"):
            self.ref.shows = "ref-hand"
            yield 0.35
            number.text = word
            number.pop(1.6)
            self.slap(word == "TWO!")
            for kid in self.kids:
                if kid is not small and kid.does != "hugs":
                    kid.hop(14, 0.3)
            yield 0.4
        self.whistle(0.6)
        number.remove()
        # and now she's the biggest of them all
        small.does, small.face = None, "south"
        small.z = 32
        self.run(self.jumps_on_him(small))
        self.good((184, 150), 0, "Pin!")
        self.stands_up()
        self.ref.x, self.ref.y = 122, GROUND + 3
        self.lifts("green", 9)
        self.burst("confetti", (184, 130), 26)
        self.cheer(self.kids, 2.5)
        yield 2.6
        self.finish("Pinned by a five year old", "The bells rang %d times." % self.rung)

    def out_of_his_way(self):
        """The referee sees him coming, and he'll fall over right where she stands."""
        yield 0.5
        self.ref.face = "west"
        yield self.ref.glide(66, GROUND - 2, 1.3)
        self.ref.face = "east"

    def makes_room(self, kid, x, wait):
        yield wait
        kid.act, kid.face, kid.z = "script", "east" if x > kid.x else "west", 0
        yield kid.glide(x, GROUND - 6 + 3 * (int(x) % 3), abs(x - kid.x) / 230)
        kid.face = "west"

    def jumps_on_him(self, small):
        while True:
            yield small.hop(16, 0.34)
            yield 0.12
