"""Year 4, Mat Classic in the Tacoma Dome. Three matches, and every one is emptier, darker and quieter than the one before. In the last one a lamp makes two giants out of them, on an old sail as big as a house."""
import math
import random

from minigame import Actor, Box, KeyPlate, Words, clamp, pictures

from feet import LINE, MISS, REACH, Feet
from mat import FLOOR, Mat, Wrestler
from tie import FLIES, Tie

pictures("sail.png", 86, 200, ["sail-%d" % i for i in range(8)], whole=True)
pictures("shadows.png", 230, 196, ["shade-%d" % i for i in range(31)], whole=True)
pictures("far_pairs.png", 60, 40, ["far-%d" % i for i in range(6)], whole=True)
pictures("front_row.png", 720, 58, "heads_1 heads_2", whole=True)
pictures("thor_champion.png", 66, 69, "thor-champion", whole=True)
pictures("thor_in.png", 62, 62, ["thor-in-%d" % i for i in range(7)], whole=True)
pictures("him_arms.png", 48, 74, "him_arms", whole=True)
# every banner in eight lengths, so it can roll down from its rod
pictures("banner_teal.png", 52, 103, ["teal-%d" % i for i in range(8)], whole=True)
pictures("banner_gold.png", 84, 115, ["gold-%d" % i for i in range(8)], whole=True)

MATS = 480                                             # how far one mat is from the next
# who wrestles on the first four mats, and how: holding on, one on top of the other, or rolling around
PAIRS = (("purple-parted", "red-messy2", "holds"), ("red-red-braids", "purple-braids", "throws"), ("purple-brown", "red-short", "holds"), ("red-curls", "green-blond-curls", "rolls"))
RUN = 285                                              # how fast he runs to his mat
BACK = FLOOR - 30                                      # where the referee stands
LAMP = .8                                              # and only this much of it while Thor carries somebody, or the sail wouldn't be high enough
BIG, FLOATS = 2.1, .8                                  # how much bigger a shadow is, and how much further it goes
HOLDS, SWING = 44, 13                                  # how far he sways up there before a hand slips, and how far one push goes
BEAT, EARLY = 2.4, .35                                 # how long it takes there and back, and how early the arrow says the other way
OUTS = (1.1, .9, .75, .6)                              # how long it takes the other one to get out from under him, every time faster

# everybody from Bonney Lake who won state so far
TITLES = (("2017", "Team"), ("2025", "Boys"), ("2025", "Girls"), ("2026", "Girls"))


def between(a, b, k):
    return "#%02x%02x%02x" % tuple(int(x + (y - x) * k) for x, y in zip(a, b))


# which shadow goes with which picture, and how big that picture is
SHADE = {"thor-stands": (9, 84), "thor-in-6": (28, 62), "thor-champion": (29, 69), "purple-blond-low": (8, 88), "purple-blond-grabs": (22, 88), "purple-blond-reaches": (23, 88),
         "purple-blond-back": (24, 44), "purple-blond-rolls": (25, 44), "purple-blond": (26, 74)}
for n in range(8):
    SHADE["thor-runs%d" % (n + 1)] = 10 + n, 84
    SHADE["purple-blond-comes%d" % (n + 1)] = SHADE["purple-blond-%d" % (n + 1)] = n, 88
for n in range(4):
    SHADE["thor-dives%d" % (n + 1)] = 18 + n, 84
    SHADE["thor-tie-%d" % n] = 27, 68
SHADE["thor-in-0"], SHADE["thor-lifts"] = (28, 62), (30, 79)


class Sail:
    """An old sail as big as a house, sewn together out of eight strips. The lamp in front of it shines the two of them on it, and there they're giants."""
    DARK, LIT = (52, 44, 62), (255, 255, 255)

    def __init__(self, game):
        self.game, self.up, self.light, self.on, self.fell, self.middle = game, 240.0, 0.0, True, None, game.thor.x
        # when one of them is up on the other one the lamp goes a step back, or he'd be over the edge of the sail
        self.size, self.wants = 1.0, 1.0
        self.strips = [Actor("sail-%d" % i, 19 + 86 * i, 246, layer="floor", joint="bottom", shadow=False) for i in range(8)]
        self.two = [Actor("shade-9", -500, 247 + i / 2, layer="floor", joint=(115, 196), shadow=False, alpha=0) for i in range(2)]

    def down(self):
        """A rope creaks and it comes down."""
        game, began = self.game, self.game.time
        game.sound("rope")
        while self.up > 0:
            u = (game.time - began) / 1.7
            self.up = max(0, 240 * (1 - u * u * (3 - 2 * u))) if u < 1 else 0
            if u > .5 and u - game.dt / 1.7 <= .5:
                game.sound("rope")
            yield
        game.shake(4, .3)
        game.sound("sand")
        for x in range(60, 640, 100):
            game.burst("dust", (x, 214), 5)

    def falls(self):
        """The rope lets go, first in the middle."""
        self.fell = self.game.time
        self.game.sound("whoosh")
        yield .75
        self.on = False
        for one in self.strips + self.two:
            one.remove()

    def update(self, dt):
        if not self.on:
            return
        t = self.game.time
        for i, strip in enumerate(self.strips):
            down = 0
            if self.fell is not None:
                late = max(0, t - self.fell - .045 * abs(i - 3.5))
                down = 460 * late * late * 2
                strip.angle = (i - 3.5) * 2.4 * late
                strip.alpha = clamp(1.7 - down / 130, 0, 1)
            strip.z = 34 + self.up - down + 1.3 * math.sin(t * 1.3 + i * .8)
            strip.tint = between(self.DARK, self.LIT, self.light)
        self.shadows()

    def shadows(self):
        """Everything the two of them do, 2.1 times as big. They stand further apart than the lamp would do it, or it would only be one big spot."""
        game = self.game
        thor, him = game.thor, game.him
        if self.fell is not None or self.light < .1:
            for one in self.two:
                one.alpha = max(0, one.alpha - game.dt * 6)
            return
        # at first Thor is alone, and his giant doesn't jump to the side when somebody comes
        self.middle += ((thor.x + him.x) / 2 - self.middle if him else thor.x - self.middle) * min(1, game.dt * 9)
        self.size += (self.wants - self.size) * min(1, game.dt * 9)
        middle, big, carried = self.middle, BIG * self.size, self.wants < 1
        for shade, one in zip(self.two, (thor, him)):
            if not one:
                continue
            name = "thor-in-6" if one is thor and (game.paws.alpha or one.picture == "thor" and abs(one.angle) > 45) else one.picture
            cell, high = SHADE.get(name, (9, 84) if one is thor else (26, 74))
            shade.picture = "shade-%d" % cell
            joint, lift = (115, 196), 0
            if one.joint is None:
                # it turns around its own middle
                joint, lift = (115, 196 - high * BIG / 2), high * BIG / 2
            elif isinstance(one.joint, tuple):
                joint = (115 + (one.joint[0] - one.wide_ / 2) * BIG, 196 - (high - one.joint[1]) * BIG)
            shade.joint, shade.angle, shade.flip = joint, one.angle, one.flip or (one is thor and name == "thor" and one.face == "west")
            shade.scale = self.size
            # in a pin Thor's giant sits right in the middle, so you see a head and feet on both sides of him
            x = him.x if one is thor and game.paws.alpha and him and him.alpha else one.x
            shade.x = 320 + (middle - 320) * FLOATS + (x - middle) * big
            shade.z = 41 + lift * self.size + one.z * (big if carried or isinstance(one.joint, tuple) else 2)
            shade.alpha = .86 * min(1, self.light)


class Run:
    """The way to his mat. Other matches roll out of theirs, and he jumps over them."""

    def __init__(self, game, to, comes, limit):
        self.game, self.to, self.limit = game, to, limit
        # the first time everything comes slower, and after a lost round both times
        self.fast = RUN * (.86 if to > game.X else 1) / (1 + .12 * game.lost_rounds)
        self.waited, self.jumped, self.clock = 0, 0, 0
        self.way = 1 if to > game.X else -1
        self.over, self.fell, self.time, self.steps, self.speed, self.clean = False, 0, 0, 0.0, 0.0, 0
        # everybody who's going to be in the way, and where he is by then
        self.next, self.things = list(comes), []

    def comes(self, what):
        game, way = self.game, self.way
        x = game.thor.x + 420 * way
        if what == "cart":
            thing = Actor("small_cart", x, FLOOR + 1, joint="bottom", flip=way > 0)
            thing.goes, thing.tall = -70 * way, 26
        else:
            # somebody rolls from the mat behind him right onto the way
            thing = game.wrestler(what, x, FLOOR - 26, does="rolls")
            thing.goes, thing.tall = -110 * way, 18
        thing.hit, thing.done, thing.rolls = False, False, what != "cart"
        self.things.append(thing)

    def near(self):
        """How far it is to whatever he has to jump over next."""
        far = [(one.x - self.game.thor.x) * self.way for one in self.things if not one.hit and not one.done]
        return min([one for one in far if one > 20] or [999])

    def hints(self, dt):
        """The key for it, and the first one waits until he has pressed it."""
        far, free = self.near(), self.fell <= 0 and self.game.thor.z < 1
        now = free and far < .64 * (self.fast + 70)     # from there on he gets over it, however fast he is
        self.game.key_for("up" if free and far < 420 else None, "Jump", now)
        if now and not self.jumped and self.way > 0 and self.waited < 5:
            self.waited += dt
            return .05
        return 1

    def update(self, dt):
        game, thor, way = self.game, self.game.thor, self.way
        dt *= self.hints(dt)
        self.time += dt
        self.fell -= dt
        left = (self.to - game.X) * way
        wants = 0 if self.fell > 0 else self.fast + 60 * (game.way(thor.x, 24) == way)
        self.speed += (wants - self.speed) * min(1, dt * 7)
        step = min(self.speed * dt, left)
        game.X += step * way
        self.steps += step / 14
        thor.x += ((222 if way > 0 else 418) - thor.x) * min(1, dt * 3)
        if self.fell <= 0:
            thor.angle, thor.joint, thor.flip = 0, "bottom", way < 0
            thor.picture = "thor-runs%d" % (int(self.steps) % 8 + 1) if thor.z < 1 else "thor-runs3"
        while self.next and (game.X - self.next[0][0]) * way > 0:
            self.comes(self.next.pop(0)[1])
        for thing in self.things[:]:
            thing.x += thing.goes * dt - step * way
            if thing.rolls:
                thing.angle += thing.goes * 3.2 * dt
                thing.y = min(FLOOR + 1, thing.y + 40 * dt)
            far = (thing.x - thor.x) * way
            if not thing.hit and not thing.done and self.fell < 0 and abs(far) < 22 and thor.z < thing.tall:
                thing.hit, self.fell = True, .6
                # like this he turns around his own middle and not around his feet
                thor.picture, thor.joint = "thor-dives1", None
                thor.turn(360 * way, .45)
                thor.hop(30, .45)
                game.bad()
                game.sound("knock")
                if thing.rolls:
                    # he rolls on below Thor, and says it when he's out of his face again
                    game.after(.4, thing.say, "Hey!", .8)
            elif not thing.hit and not thing.done and far < -30:
                thing.done = True
                self.clean += 1
                game.good((thor.x + 64 * way, FLOOR - 58), 10)
            if abs(thing.x - 320) > 460 and far < 0:
                self.things.remove(thing)
                if thing in game.cast:
                    game.cast.remove(thing)
                thing.remove()
        if left <= 0 and not self.over:
            self.over = True
            game.key_for()
            thor.picture = "thor-stands"
            early = int(clamp(self.limit - self.time, 0, 3) * 10)
            if early:
                game.good((thor.x, FLOOR - 110), early, "In time!")
            for thing in self.things:
                # whoever is still here gets off the mat
                if thing.rolls:
                    thing.does, thing.angle, thing.joint = None, 0, "bottom"
                    thing.face = "west" if thing.x < thor.x else "east"
                thing.glide(thing.x + (-440 if thing.x < thor.x else 440), FLOOR - 24 if thing.rolls else FLOOR + 1, 2.2)
                game.after(2.3, game.gone, thing)

    def space(self):
        if self.fell <= 0 and self.game.thor.z < 1:
            self.jumped += 1
            # long enough that it works the moment the key gets bright
            self.game.thor.jump(high=74, seconds=.8)

    def right(self):
        thor = self.game.thor
        if any(not one.hit and not one.done and thor.z < 1 and 20 < (one.x - thor.x) * self.way < 88 for one in self.things):
            return "up"
        return "right" if self.way > 0 else "left"


class OnFeet(Feet):
    """The same as in year 1, only that it's always the same one and he comes back every time."""
    time = still = waited = 0
    ready = done = False                               # ready is when he may get pinned
    wide = 225

    def __init__(self, game, who, moves, x=230):
        Feet.__init__(self, game, x)
        self.list, self.did, self.lies = list(moves), set(), 0
        self.one = game.him = self.add(who, 1, x=420)
        self.one.act = "hides"

    def go(self):
        """The whistle."""
        self.one.act = "walk"
        self.plans()

    def plans(self):
        """High, low, or he only looks like he's going low."""
        what = self.list.pop(0) if self.list else random.choice(("high", "low", "fakes"))
        self.one.low, self.one.fakes = what != "high", what == "fakes"

    def under(self):
        return Feet.under(self) if self.ready else []

    def goes_home(self, one):
        if one.act in ("down", "pinned"):
            if self.done:
                # he stays there until the referee has said it
                one.act = "script"
                return
            self.rolls_off(one, 250)
            if not self.done:
                self.game.after(.36, self.again, one)

    def again(self, one):
        if one.act == "script" and not self.done:
            one.act, one.clock = "back", .8
            self.plans()

    def hears(self):
        """Somebody blows a whistle on another mat, and he thinks it was theirs."""
        one = self.one
        if one.act not in ("walk", "back", "hides"):
            return False
        one.act, self.still, one.does, one.face = "script", 2.2, None, "south"
        self.game.after(.7, setattr, one, "face", "north")
        return True

    def moves(self, one, dt):
        if self.still > 0 and one.act == "script":
            self.still -= dt
            one.x = one.spot
            if self.act == "dive" and self.clock > MISS and abs(one.spot - self.x) < REACH + 6:
                self.hit, self.clock, self.still = True, .22, 0
                self.run(self.goes_over(one))
            elif self.still <= 0:
                one.act = "walk"
            return
        Feet.moves(self, one, dt)
        if one.act == "off" and (abs(one.spot - 320) > 150 or self.act != "down"):
            one.act, one.clock = "back", .2
            self.plans()

    def next_to(self, way, far):
        one = self.one
        return Feet.next_to(self, way, far) or self.still > 0 and one.act == "script" and 0 < (one.spot - self.x) * way < far

    def update(self, dt):
        """The first one of everything waits for him, and the key for it always hangs over his head."""
        self.time += dt
        key, word, now = self.next_key()
        new = now and word in ("Dive", "Jump") and ("takedown" if word == "Dive" else "sprawl") not in self.did
        if new and word == "Dive":
            new = abs(self.one.spot - self.x) < 112
        elif new:
            new = self.one.act == "dive" or self.one.clock < .16
        self.waited = self.waited + dt if new else 0
        easy = now and (self.lost or self.game.lost_rounds)
        self.rate = .05 if new and self.waited < 2.6 else .65 if easy else 1
        self.game.key_for(key, word, now)
        Feet.update(self, dt)

    def next_key(self):
        """What helps him next, what it does, and if it's time for it or only soon."""
        one = self.one
        far = abs(one.spot - self.x)
        if self.act == "pin":
            return "space", "Hold", True
        if self.act:
            return None, "", False
        if one.act in ("sink", "dive") and not one.fakes:
            return "up", "Jump", True
        if one.act == "script" and self.still > 0 and far < 150 or one.act == "walk" and not one.low and far < 262:
            return "space", "Dive", 40 < far < 150
        if one.act == "walk" and one.low and not one.fakes and far < 262:
            return "up", "Jump", False
        if self.ready and (one.act == "down" or one.act == "fly" and far < 80):
            return "space", "Hold him", True
        return None, "", False

    # ---- what the referee says to it

    def wins(self, one, how):
        game = self.game
        self.did.add(how)
        game.takedowns += 1
        game.good((clamp(one.spot, 90, 550), LINE - 88), 30, "Takedown!" if how == "takedown" else "Sprawl!")
        game.slam(one, 6)
        game.lifts("green")

    def loses(self, one, how):
        game = self.game
        game.bad(minus=10)
        game.easier(.06)
        game.lifts("red")
        game.sound("mat")
        game.shake(4, .2)

    def began_pin(self, one):
        self.counting = self.game.run(self.game.counts(one.spot, self.game.her_side(one.spot)))

    def ended_pin(self):
        self.game.cancel(self.counting)
        self.game.number.text = ""

    def pinned(self, one, them):
        game = self.game
        self.done = True
        game.number.text = ""
        game.good((one.spot, LINE - 96), 100, "Pin!")
        game.slam(one, 8)

    def good_ones(self):
        """How many times he was down."""
        return self.downs

    def right(self):
        if self.ready and self.one.act in ("down", "pinned"):
            return "space"
        return Feet.right(self)


class Ride:
    """He jumps up on Thor, and Thor carries him over his head with both paws. Three big swings, and he flies off."""
    HIGH, SIDE = 57, -12                               # how high up he lies there, and a little to one side, so everybody sees his face

    def __init__(self, game, him):
        self.game, self.him, self.home = game, him, clamp(game.thor.x, 250, 390)
        self.sway = self.speed = self.pushed = self.time = self.pushes = self.slid = 0.0
        self.left, self.act, self.over = 3, "comes", False
        self.wants, self.since = 1, 0.0                # where the arrow shows, and for how long
        game.run(self.come())

    def come(self):
        game, him, thor = self.game, self.him, self.game.thor
        thor.stop()
        thor.picture, thor.joint, thor.angle, thor.z, thor.flip = "thor-stands", "bottom", 0, 0, False
        thor.glide(self.home, FLOOR, .3)
        # they stand face to face, and whoever is on the wrong side gets there over Thor's head
        if him.does == "back" or him.x < self.home + 50:
            yield from him.gets_up(self.home + 88, FLOOR, .45, 96)
        else:
            him.does, him.face = None, "west"
            yield him.glide(self.home + 88, FLOOR, .45)
        him.face = "west"
        yield .1
        # one big jump, and Thor catches him
        game.sail.wants = LAMP
        game.sound("whoosh")
        him.does, him.angle, him.z = "rolls", 0, 14
        him.turn(-360, .42)
        going = him.toss(self.home + self.SIDE, FLOOR - 1, .42, 56, z=self.HIGH)
        yield .24
        thor.picture = "thor-lifts"
        yield going
        him.does, him.angle, him.face = "back", 0, "east"
        game.slam(thor, 5)
        self.act = "holds"

    def update(self, dt):
        self.time += dt
        if self.act != "holds":
            return
        game, thor, him = self.game, self.game.thor, self.him
        way, beat = game.way(self.home, 12), BEAT * max(1, game.ease)
        self.pushed = self.pushed + dt if way and way == self.pushes else 0
        self.pushes, fast = way, 2 * math.pi / beat
        # the arrow turns a little before they do, because nobody's finger is as fast as his eyes
        self.since += dt
        soon = self.speed * math.cos(fast * EARLY) - self.sway * fast * math.sin(fast * EARLY)
        if soon * self.wants < 0 and abs(soon) > 4 and self.since > .3 * beat:
            self.wants, self.since = -self.wants, 0.0
        # going along with him makes it more, and going against him hardly takes anything away
        push = SWING * way * (1 if way * self.speed >= 0 or self.pushed > .7 * beat else .1) if self.pushed > .05 else 0
        self.speed += ((push - self.sway) * fast * fast - 2 * (.03 if push else .12) * fast * self.speed) * dt
        self.sway += self.speed * dt
        k = self.sway / HOLDS
        thor.x, thor.angle, thor.z = self.home + 16 * k, 14 * k, 2 * abs(k)
        if abs(k) > .2:
            # he looks to where they lean
            thor.flip = k < 0
        # he lies on both paws, so he goes where they go, and he slides and tips a little more than Thor does
        lean, side = math.radians(thor.angle), self.SIDE + self.slid + 9 * k
        him.x = thor.x + side * math.cos(lean) + self.HIGH * math.sin(lean)
        him.z = thor.z + self.HIGH * math.cos(lean) - side * math.sin(lean)
        him.angle, him.y = thor.angle + 15 * k, FLOOR - 1
        if abs(k) > .9:
            self.slips(1 if k > 0 else -1)

    def slips(self, way):
        """He slides a little further, and three times is too much."""
        game = self.game
        self.left -= 1
        self.sway *= .5
        self.speed *= -.3
        if self.left <= 0:
            self.act = "flies"
            game.run(self.flies(way))
            return
        game.sound("rope")
        self.slid = 5 * way
        self.him.hop(10, .2)
        game.shake(3, .15)
        game.good((self.home, FLOOR - 134), 10, "Two more!" if self.left == 2 else "One more!")
        game.burst("dust", (self.home, FLOOR), 6)

    def flies(self, way):
        game, him, thor = self.game, self.him, self.game.thor
        thor.flip, thor.angle, thor.z = way < 0, 0, 0
        thor.hop(16, .25)
        game.after(.3, setattr, thor, "picture", "thor-stands")
        game.sail.wants = 1
        him.does, him.angle, him.z = "rolls", 0, self.HIGH + 20
        game.sound("whoosh")
        him.turn(540 * way, .6)
        x = clamp(self.home + 130 * way, 110, 530)
        yield him.toss(x, FLOOR, .6, 60)
        him.lie(x, way)
        game.slam(him, 8)
        game.good((clamp(x, 90, 550), FLOOR - 100), 10, "Escape!")
        yield .5
        him.rise(.2)
        yield .3
        self.over = True

    def space(self):
        pass

    def right(self):
        if self.act == "holds":
            return "right" if self.wants > 0 else "left"


class Roll:
    """Both of them tumble over the whole mat. He turns Thor over, and Thor turns him over, faster every time. Whoever has the other one down is behind him with both hands on him, like in every pin."""

    def __init__(self, game, him):
        self.game, self.him = game, him
        self.x, self.a, self.to, self.way, self.on, self.turns, self.time = 320.0, 0.0, 0.0, 1, 0.0, 0, 0.0
        self.over, self.clock = False, 0
        thor = game.thor
        thor.stop()
        him.alpha = 0
        him.does = None
        # here he's a picture of his own, because both of them turn around the same spot
        self.body = game.him = Actor("purple-blond-back", 320, FLOOR, joint="bottom", flip=True, shadow=False)
        self.arms = Actor("him_arms", 320, FLOOR + 1, joint="bottom", alpha=0, shadow=False)
        self.turn()

    def turn(self):
        self.way = -1 if self.x > 440 else 1 if self.x < 200 else self.way
        self.to += math.pi * self.way
        self.game.sound("whoosh")

    def top(self):
        """Is Thor on top?"""
        return math.cos(self.to) > 0

    def update(self, dt):
        game, thor, body = self.game, self.game.thor, self.body
        self.time += dt
        was = self.a
        self.a += clamp(self.to - self.a, -9.5 * dt, 9.5 * dt)
        self.x += (self.a - was) * 26
        still = abs(self.to - self.a) < .01
        if still and was != self.a:
            thor.thump(3)
            body.thump(3)
            game.sound("mat")
            game.shake(3, .1)
            game.burst("dust", (self.x, FLOOR + 1), 6)
            if self.top():
                self.turns += 1
                game.good((self.x, FLOOR - 104), 10, "Reversal!")
                if self.turns >= len(OUTS):
                    self.over = True
        self.on = self.on + dt if still else 0
        out = OUTS[min(self.turns, len(OUTS)) - 1] if self.turns else .3
        if still and self.top() and self.on > out and not self.over:
            self.turn()
        shakes = math.sin(self.time * 60) * 1.2 if still and self.on > out - .35 and self.top() else 0
        self.place(self.x + shakes)

    def place(self, x):
        """Somebody is down and the other one is behind him, or they're in the middle of a turn, and then both of them are only a bundle."""
        game, thor, body, a = self.game, self.game.thor, self.body, self.a
        turns = abs(self.to - a) > .3
        self.arms.alpha = 0 if turns or self.top() else 1
        if turns or not self.top():
            game.let_go()
        thor.flip = False
        if turns:
            for one, picture, joint, wide, side in ((thor, "thor-dives1", (50, 52), 100, 1), (body, "purple-blond-rolls", (22, 22), 44, -1)):
                one.picture, one.joint, one.wide_, one.angle = picture, joint, wide, math.degrees(a)
                one.x, one.y, one.z = x - 18 * side * math.sin(a), FLOOR + (side < 0), 36 + 18 * side * math.cos(a)
        elif self.top():
            body.picture, body.joint, body.flip, body.angle, body.x, body.y, body.z = "purple-blond-back", "bottom", True, 0, x, FLOOR, -6
            thor.picture, thor.joint = "thor", "bottom"
            game.paws_on(x + 8, FLOOR, 9, -10)
        else:
            # Thor is on his back, and the other one has both hands on him from behind, the same way Thor does it
            thor.picture, thor.face, thor.joint, thor.angle, thor.x, thor.y, thor.z = "thor", "south", "bottom", -88, x + 31, FLOOR, 12
            body.picture, body.joint, body.flip, body.face, body.angle, body.x, body.y, body.z = "purple-blond", "bottom", False, "south", 0, x - 4, FLOOR - 9, 0
            self.arms.x, self.arms.y, self.arms.z = x - 4, FLOOR + 1, 10

    def space(self):
        if abs(self.to - self.a) < .8 and not self.over:
            self.turn()

    def ends(self):
        """Both of them get up again."""
        game, him, thor = self.game, self.him, self.game.thor
        self.body.remove()
        self.arms.remove()
        game.let_go()
        game.him = him
        thor.joint, thor.picture, thor.angle, thor.z = "bottom", "thor-stands", 0, 0
        him.alpha, him.x, him.y, him.angle, him.z, him.does, him.face = 1, self.x + 42, FLOOR, 0, 0, None, "west"
        thor.x, thor.y, thor.flip = self.x - 42, FLOOR, False
        him.here = (him.x, him.y)
        for one in (thor, him):
            one.hop(16, .25)

    def right(self):
        return "space" if not self.top() and abs(self.to - self.a) < .01 else None


class Count:
    """The last two seconds. He gets a shoulder up for everything Thor lost before."""

    def __init__(self, game, him, x, way, ups):
        self.game, self.him, self.x, self.way, self.ups = game, him, x, way, ups
        self.on, self.said, self.time, self.over, self.won, self.up, self.let = 0.0, 0, 0.0, False, False, 0.0, False
        # Thor waits next to him, on the side where the referee isn't
        self.from_x, self.beside, self.k = game.thor.x, x - 66 * game.her_side(x), 0.0
        game.him_y = FLOOR
        him.lie(x, way)
        game.run(game.flop(x, game.her_side(x)))

    def update(self, dt):
        game, thor = self.game, self.game.thor
        if self.over:
            return
        self.time += dt
        self.up -= dt
        holds = game.held("space") or game.mouse_down
        self.let = self.let and holds
        if holds and not self.let and self.up <= 0:
            self.on += dt
            self.hops(self.k + dt / .12)
            now = int(self.on + .15)
            if now > self.said:
                self.said = now
                if now == 1 and self.ups:
                    self.kicks()
                elif now < 2:
                    game.counts_to("ONE", 1)
                else:
                    game.counts_to("TWO", 2)
                    self.over = self.won = True
        else:
            self.on = self.said = 0
            self.hops(self.k - dt / .12)
            self.him.angle = -8 * self.way * abs(math.sin(self.time * 9))
        if self.time > 13:
            self.over = True

    def hops(self, k):
        """Over to him and down with both paws, or back to where he waits. k is how far he is."""
        game, thor, self.k = self.game, self.game.thor, clamp(k, 0, 1)
        if self.k == 1:
            thor.picture, thor.flip, thor.joint = "thor", False, "bottom"
            return game.paws_on(self.x + 8 * self.way, FLOOR, 9, -10 + math.sin(self.time * 40) * .8)
        if game.paws.alpha:
            game.let_go()
        thor.joint, thor.angle, come = "bottom", 0, min(1, self.time / .2)
        waits = self.from_x + (self.beside - self.from_x) * come
        thor.x = waits + (self.x + 8 * self.way - waits) * self.k
        if self.k or come < 1:
            thor.picture, thor.flip, thor.y, thor.z = "thor-in-0", False, FLOOR - 9, 40 * math.sin(math.pi * (self.k or come))
        else:
            # ready to jump, and he looks at him
            thor.picture, thor.flip, thor.y, thor.z = "thor-stands", self.beside > self.x, FLOOR, 7 * abs(math.sin(self.time * 7))

    def kicks(self):
        """One shoulder is up."""
        game = self.game
        self.ups -= 1
        self.on, self.said, self.up, self.let = 0, 0, .5, True
        self.him.thump(4)
        game.shake(5, .2)
        game.sound("knock")
        game.float("One shoulder up!", (self.x, FLOOR - 112), "bad")
        game.ref.hop(8, .2)

    def space(self):
        pass

    def right(self):
        return None if self.let else "space"


class Alone:
    """Before the final he can walk around and jump, and as soon as the lamp is on the giant on the sail does it too."""
    LEFT, RIGHT, FAST = 104, 330, 165

    def __init__(self, game):
        self.game, self.steps, self.jumps = game, 0.0, 0

    def update(self, dt):
        game, thor = self.game, self.game.thor
        way = game.held("right") - game.held("left")
        if not way and game.mouse_down and game.mouse and abs(game.mouse[0] - thor.x) > 12:
            way = 1 if game.mouse[0] > thor.x else -1
        if way:
            thor.x = clamp(thor.x + way * self.FAST * dt, self.LEFT, self.RIGHT)
            thor.flip = way < 0
            self.steps = (self.steps + dt * 11) % 8
        thor.picture = "thor-runs3" if thor.z > 2 else "thor-runs%d" % (int(self.steps) + 1) if way else "thor-stands"

    def space(self):
        thor = self.game.thor
        if thor.z < 1:
            self.jumps += 1
            thor.jump(46, .55)
            self.game.sound("whoosh")

    def right(self):
        return None


class Rolled:
    """The last banner is still rolled up, and it's his. Space lets it down."""
    down = False

    def update(self, dt):
        pass

    def space(self):
        self.down = True

    def right(self):
        return None if self.down else "space"


class MatClassic(Mat):
    """Quarterfinal, semifinal, final."""
    title = "Mat Classic"
    how = "You run to the mat they call and wrestle there. Three matches, and the last one is the final."
    controls = [("left right", "run, push back, swing"), ("up", "jump"), ("space", "dive, throw, hold him down"), ("mouse", "hold it to run there, click to dive, over him to jump")]
    arrows_by = "click"
    goals = (1200, 2100, 2850)
    scene = None
    sounds_like = "gym"
    school = "The state tournament is called Mat Classic, and it's in the Tacoma Dome."
    him = sail = None
    glow = ()
    takedowns = throws = parts = 0
    pointing = False                                   # he plays with the mouse

    def start(self):
        # when the picture shakes something dark is behind the edge of it
        Box(320, -900, 900, 470, "#070512", layer="floor", z=-1270)
        self.furnish()
        self.spot.remove()
        self.lamp.remove()
        self.X, self.big, self.bright, self.round_ = 230.0, 5 * MATS, 1.0, 0
        self.dome, self.lit = [Actor(name, 320, -63 + i, layer="floor", joint="top", shadow=False) for i, name in enumerate(("dome", "dome_lit"))]
        self.lit.z = 1
        self.stands = [self.flat(("stands_back", "stands")[i], 320, 226 + 17 * i) for i in range(2)]
        for row in self.stands:
            row.alpha = 0
        self.far = [[60 + 190 * i, self.flat("far_mat", 0, 197), self.flat("far-%d" % (i % 6), 0, 198), random.uniform(0, 6)] for i in range(8)]
        for one in self.far:
            one[2].z = 19
        self.mid = []
        for i, (a, b, how) in enumerate(PAIRS):
            mat, two = self.flat("mid_mat", 0, 251), [self.flat(who, 0, 252) for who in (a, b)]
            sign = Words("Mat %d" % (i + 1), 0, 128, 1, "#ffe08a", plate=True)
            self.mid.append([(i + 1) * MATS, mat, two, how, sign, random.uniform(0, 6)])
        self.ring = self.flat("big_mat", 320, 308)
        self.fans = [Actor("heads_%d" % i, 320, 316 + i, layer="air", joint="bottom", shadow=False) for i in (1, 2)]
        self.chair = Actor("chair", 56, 300, layer="air", joint="bottom", shadow=False)
        self.voice = Actor("thor_paws", 128, 292, layer="air", joint="bottom", alpha=0, shadow=False)
        self.number = Words("", 320, 104, 3, "#ffe08a")
        self.thor.x, self.thor.y, self.thor.joint = 222, FLOOR, "bottom"
        self.lost, self.next_whistle = 0, 2.5
        self.ease = 1 + .12 * self.lost_rounds
        self.tip, self.asked = KeyPlate("up", "Jump", self.thor), None
        self.key_for()
        self.hall()

    def flat(self, name, x, y):
        return Actor(name, x, y, layer="floor", joint="bottom", shadow=False)

    # ---- the hall

    def hall(self):
        """Everything that goes by while he runs: the dome hardly, the mats far away a little, and the ones next to him as fast as he does."""
        X, t = self.X, self.time
        self.dome.x = self.lit.x = 370 - (X - 230) * .046
        for at, mat, two, seed in self.far:
            x = at - (X - 230) * .35 + 40
            seen = -90 < x < 730 and self.round_ < 2 and (self.round_ < 1 or at % 380 == 60)
            mat.alpha = two.alpha = 1 if seen else 0
            if seen:
                mat.x, two.x, two.angle = x, x + 10 * math.sin(t * 1.3 + seed), 6 * math.sin(t * 2.1 + seed)
        for at, mat, two, how, sign, seed in self.mid:
            x = at - X + 320
            seen = -260 < x < 900 and (self.round_ < 1 or at < MATS * 1.5) and self.round_ < 2
            mat.alpha = sign.alpha = two[0].alpha = two[1].alpha = 1 if seen else 0
            if not seen:
                continue
            mat.x = sign.x = x
            s = math.sin(t * 1.7 + seed)
            a, b = two
            if how == "holds":
                for one, side in ((a, -1), (b, 1)):
                    if not one.picture.endswith("grabs"):
                        one.picture, one.flip = one.picture + "-grabs", side > 0
                    one.x, one.z, one.angle = x + 26 * side + 16 * s, 16 + abs(math.sin(t * 6 + seed)) * 1.5, 7 * s - 5 * side
            elif how == "throws":
                # one of them throws the other one up in the air and catches her, over and over
                if not a.picture.endswith("rolls"):
                    a.picture, a.joint, b.picture = a.picture + "-rolls", None, b.picture + "-reaches"
                u = (t * .8 + seed) % 1
                b.x, b.z, b.angle = x + 62, 14, 4 * s
                a.x, a.z, a.angle = x + 60 + 3 * s, 104 + 4 * 44 * u * (1 - u), t * 240
            else:
                for one, side in ((a, -1), (b, 1)):
                    if not one.picture.endswith("rolls"):
                        one.picture, one.joint = one.picture + "-rolls", None
                    one.x, one.z, one.angle = x + 90 * s + 15 * side * math.cos(t * 5), 18 + 12 * (1 + side * math.sin(t * 5)), t * 200
        x = 320 + self.big - X
        self.ring.x, self.chair.x = x, x - 288
        for one in self.fans:
            one.x = 320 + (self.big - X) * 1.25
        if self.X != self.big:
            self.ref.x = x - 116
            self.ref.here = (self.ref.x, self.ref.y)

    def update(self, dt):
        Mat.update(self, dt)
        self.lit.alpha += (self.bright - self.lit.alpha) * min(1, dt * 7)
        k = self.dim + (self.dims[self.round_] - self.dim) * min(1, dt * 7)
        if abs(k - self.dim) > .004:
            self.dim = k
            self.dome.tint = between((96, 92, 138), (255, 255, 255), k)
            for one in self.far:
                one[1].tint = one[2].tint = self.dome.tint
        if self.round_ < 2:
            self.hall()
            self.next_whistle -= dt
            if self.next_whistle < 0:
                # somewhere there's always one
                self.next_whistle = random.uniform(2.4, 5) * (1 + self.round_)
                self.sound("whistle")
        if self.sail:
            self.sail.update(dt)
        ref = self.ref
        if not ref.shows and not self.counts_now and self.round_ < 3 and abs(ref.y - BACK) > .5:
            # after she has counted she goes back behind them, or she'd stand in front of the best part
            ref.y += clamp(BACK - ref.y, -70 * dt, 70 * dt)
        self.she_moves(dt)

    goes_to, dim, dims, counts_now, waits_for_it = 140, 1.0, (1, .25, .25, 1), False, False

    def flop(self, x, side):
        self.counts_now = True
        yield from Mat.flop(self, x, side)

    def stands_up(self):
        self.counts_now = False
        Mat.stands_up(self)

    def she_moves(self, dt):
        """The referee gets out of the way, and always looks at the two of them."""
        ref, thor, him = self.ref, self.thor, self.him
        if ref.shows or self.counts_now or self.round_ > 2 or self.X != self.big or not self.now and not self.waits_for_it:
            return
        middle = (thor.x + him.x) / 2 if him else thor.x
        if isinstance(self.now, Alone):
            # that's his moment, so she isn't anywhere near him
            if abs(self.goes_to - thor.x) < 130 or 130 < self.goes_to < 510:
                self.goes_to = 530 if thor.x < 320 else 110
        elif self.waits_for_it:
            # before the whistle she stands in the middle
            self.goes_to = 331
        elif not him:
            return
        elif min(abs(o.x - x) for o in (thor, him) for x in (ref.x, self.goes_to)) < 126:
            # a few steps away from both of them, and past them only when there's no room on her side
            two = thor.x, him.x
            self.goes_to = min((70, 110, 150, 200, 440, 490, 540), key=lambda x: abs(x - ref.x) + 900 * (min(abs(x - o) for o in two) < 134) + 500 * any((x - o) * (ref.x - o) < 0 for o in two))
        far = self.goes_to - ref.x
        if abs(far) > 3:
            fast = 170 if not him or min(abs(thor.x - ref.x), abs(him.x - ref.x)) > 120 else 290
            ref.x += clamp(far, -fast * dt, fast * dt)
            ref.face = "east" if far > 0 else "west"
        else:
            ref.face = "east" if middle > ref.x else "west"

    def slam(self, who, much=5):
        who.thump(much)
        self.freeze(.06)
        self.shake(much / 2, .15)
        self.sound("mat")
        self.burst("dust", (who.x, FLOOR + 2), 7)
        for row in self.fans:
            row.hop(much, .25)

    def press(self, key):
        self.pointing = False
        if isinstance(self.now, OnFeet):
            self.now.press(key)
        elif self.now and (key == "space" or key == "up" and isinstance(self.now, (Run, Alone))):
            # up is the jump everywhere, and where he can't dive Space jumps too
            self.now.space()

    def key_for(self, key=None, word="", now=True, x=None, y=0):
        """The key that helps right now and what it does, over Thor or at x and y."""
        tip = self.tip
        tip.who = self.thor if x is None else None
        if x is None:
            tip.aside = 0, 0
        else:
            tip.x, tip.y = clamp(x, 70, 570), y
        tip.show("click" if key in ("up", "space") and self.pointing else key, word, now)

    def asks(self, text, sub):
        """The line at the top, when it's another one than before."""
        if self.asked != (text, sub):
            self.do(text, sub)
            self.asked = text, sub

    def click(self, x, y, thing):
        self.pointing = True
        if isinstance(self.now, OnFeet):
            self.now.click(x, y)
        elif self.now:
            self.now.space()

    def do(self, text=None, sub=None):
        """What it is and what he has to do, at the top."""
        self.asked = None
        self.wants(text, (lambda: sub) if sub else None)

    def her_side(self, x):
        """She throws herself down on the side where she is, so she never has to fly over the two of them."""
        side = 1 if self.ref.x > x else -1
        return side if 40 < x + 130 * side < 600 else -side

    def counts(self, x, side):
        """She lies next to them and counts to two."""
        self.run(self.flop(x, side))
        yield .95
        self.counts_to("ONE", 1)
        yield .9
        self.counts_to("TWO", 2)

    def counts_to(self, word, n):
        self.number.text, self.number.x = word, self.thor.x
        self.number.pop(1.5)
        self.slap(n == 2)
        self.after(.7, setattr, self.number, "text", "")

    def demo(self):
        """Somebody plays it who knows how."""
        while self.time < 15:
            key = self.now and self.now.right()
            if key in ("space", "up"):
                yield self.tap(key)
                yield .3
            elif key:
                yield self.hold(key, .05)
            else:
                yield .04

    # ---- the three matches

    def play(self):
        yield from self.to_the_mat(5, ((420, "red-messy2"), (820, "purple-brown"), (1180, "red-curls"), (1560, "purple-parted"), (1850, "red-short")), 11)
        yield from self.quarterfinal()
        yield from self.to_the_mat(2, ((2180, "cart"), (1780, "purple-parted"), (1420, "cart")), 7)
        yield from self.semifinal()
        yield from self.lights_out()
        yield from self.final()

    def to_the_mat(self, number, comes, limit):
        self.do("Mat %d!" % number, "Run there and jump over them!" if number == 5 else "Back the other way!")
        # half of the lamps are out by the second time, but he has to see who rolls there
        self.bright = 1 if number == 5 else .5
        self.big = number * MATS
        if self.him:
            him, self.him = self.him, None
            him.act = "script"
        self.now = Run(self, self.big, comes, limit)
        self.sound("whistle_long")
        while not self.now.over:
            yield
        self.now = None

    def quarterfinal(self):
        self.do("Quarterfinal", "Dive at his legs. Jump when he dives.")
        fight = OnFeet(self, "orange-blond", ("high", "low", "high", "fakes"), self.thor.x)
        self.now = fight
        yield .7
        self.whistle(.4)
        fight.go()
        self.clock, self.late = 21, False
        heard = False
        while not fight.done and not self.late:
            if fight.time > 9 and not heard and not fight.act and fight.hears():
                heard = True
                self.sound("whistle")
                self.ref.say("That was mat 4's whistle. Keep going!", 2.2)
            if fight.time > 13 and not fight.ready:
                fight.ready = True
                self.do("Quarterfinal", "Get him down, then hold him there!")
            yield
        yield from self.is_over(fight, fight.good_ones())

    def is_over(self, fight, won):
        """The whistle. Somebody who didn't get anything done goes on too, because the other one falls over his own feet."""
        him = self.him
        self.clock = None
        self.key_for()
        if isinstance(fight, OnFeet):
            fight.done = True
            if fight.act == "pin":
                fight.lets_go()
            fight.stop_moves()
        self.now = None
        self.let_go()
        thor = self.thor
        thor.picture, thor.joint, thor.angle, thor.z = "thor-stands", "bottom", 0, 0
        self.whistle(.4)
        # Thor ends up on the left, because the other one goes home to the right
        to, lies = min(thor.x, 440), him.does == "back"
        if lies and him.x < thor.x + 84:
            to = clamp(min(thor.x, him.x - 62), 90, 440)
            thor.toss(to, FLOOR, .3, 44)
        elif to != thor.x:
            thor.glide(to, FLOOR, .2)
        if not won:
            him.act = "script"
            him.does, him.z = "rolls", 14
            him.turn(360, .5)
            yield him.toss(max(him.x + 40, to + 104), FLOOR, .5, 40 if him.x > thor.x else 110)
            him.lie(him.x, 1)
            self.slam(him, 5)
            him.say("My own foot!", 1.4)
            yield .8
        him.act, him.face = "script", "west"
        self.stands_up()
        if min(abs(self.ref.x - to), abs(self.ref.x - to - 100)) < 92:
            # she gets up where nobody else is
            self.ref.glide(to - 96 if to > 144 else to + 230, FLOOR - 30, .3)
        if him.does in ("back", "rolls"):
            self.run(him.gets_up(max(him.x + 30, to + 96), FLOOR, .38))
        yield .44
        him.does, him.angle, him.z = None, 0, 0
        self.lifts("green", 1.4)
        self.do(*(("You're in the semifinal!", "Only four are left.") if self.round_ == 0 else ("You're in the final!", "Only two are left.")))
        self.cheer(self.fans, 1)
        him.face = "west"
        him.say(random.choice(("Good match.", "You got me.")), 1.2)
        yield .7
        him.glide(him.x + 420, FLOOR - 20, 2.2)
        self.after(2.3, self.gone, him)
        self.him = None
        self.round_ += 1
        self.bright = 0
        self.sound("breaker")
        yield .5

    def gone(self, one):
        if one in self.cast:
            self.cast.remove(one)
        one.remove()

    def semifinal(self):
        self.asks("Semifinal", "He pushes you. Push back!")
        # most of the lamps are out by now, and the only ones that are still on hang over their mat
        self.glow = [Actor(None, x, y, shines=much) for x, y, much in ((320, 262, 150), (184, 254, 116), (456, 254, 116), (320, 118, 96), (240, 104, 60), (400, 104, 60))]
        self.bright, self.darkness = .8, .72
        self.sound("breaker")
        him = self.him = self.wrestler("blue-dark", 700, FLOOR, "west")
        tie = Tie(self, him)
        tie.comes(1.1)
        yield .9
        self.whistle(.4)
        self.now, self.clock, self.late = tie, 19, False
        while not self.late or tie.act in ("flies", "foot"):
            if self.now is not tie:
                break
            self.teaches(tie, "Semifinal")
            yield
        tie.over = True
        yield from self.is_over(tie, tie.throws)

    def teaches(self, tie, where):
        """The key for what comes next, the words for it at the top, and the first foot waits for him."""
        key, word, x = None, "", 318 + tie.x
        if tie.act == "push":
            key, word = "left" if tie.way > 0 else "right", "Push"
            self.asks(where, "He pushes you. Push back!")
        elif tie.act == "foot":
            key, word = "space", "Throw"
            self.asks(where, "His foot is up. Throw him!")
        elif tie.act == "flies":
            self.asks(where, "There he goes!")
        elif tie.act == "comes":
            self.asks(where, "Here he comes. Get ready to push!")
        if tie.act == "foot" and (not tie.taught or self.slowly):
            tie.shown += self.dt
            tie.rate = .06 if tie.shown < (2.6 if not tie.taught else 1.2) else 1
        if tie.act != "foot":
            tie.rate = 1
        self.key_for(key, word, True, x, FLOOR - 78)

    slowly = False

    def off_the_mat(self):
        self.whistle()
        self.lifts("red")
        self.bad(self.thor, "Out of bounds!", 10)
        self.easier(.05)

    def foot_is_up(self, tie):
        self.sound("tap")
        self.him.flash()
        self.burst("dust", (self.him.x + 16, FLOOR), 4)

    def threw(self, tie):
        self.throws += 1
        self.good((clamp(self.him.x, 90, 550), FLOOR - (118 if self.slowly else 88)), 20 + int(20 * tie.lean), "Takedown!")
        self.slam(self.him, 6 + 3 * tie.lean)
        self.lifts("green")
        self.easier(-.03)

    # ---- the final

    def lights_out(self):
        """Clack, clack, clack. Everything goes out, and the old sail comes down."""
        self.do()
        self.do("The final", "The whole dome only gets one mat now.")
        self.thor.picture, self.thor.flip = "thor-stands", False
        self.now, self.waits_for_it = Alone(self), True
        alone = self.now
        yield .2
        self.round_ = 2
        self.hall()
        for one in self.far + self.mid:
            for part in one[1:]:
                for thing in part if isinstance(part, list) else (part,):
                    if hasattr(thing, "alpha"):
                        thing.alpha = 0
        self.bright = 0
        for first, last in ((3, 6), (1, 3), (0, 1)):
            # the lamps in the roof, the edges of the mat, and at last the middle
            for one in self.glow[first:last]:
                one.remove()
            self.darkness = .74
            self.sound("breaker")
            self.shake(2, .1)
            yield .36
        self.sail = Sail(self)
        yield from self.sail.down()
        yield .3
        self.spot = Actor("spotlight", 586, 306, layer="air", joint="bottom", shadow=False)
        self.spot.hop(20, .3)
        yield .4
        self.sound("breaker")
        self.glow, self.darkness = (), 0
        for i in range(8):
            self.sail.light = (.7, .2, 1, .5, .8, .9, 1, 1)[i]
            yield .06
        self.run(self.his_heart(alone))
        self.do("The final", "That giant is you. Try a jump!")
        # a moment for him and his giant, and a little longer for somebody who has just found it
        yield self.until(lambda: alone.jumps > 1, 2.2)

    def his_heart(self, alone):
        """Nobody else makes a sound out there, so he hears his own heart until the other one comes."""
        while self.now is alone:
            self.sound("heartbeat")
            yield 1.1

    def final(self):
        him = self.him = self.wrestler("purple-blond", 700, FLOOR, "west")
        him.glide(430, FLOOR, 1.3)
        yield 1
        self.do("The final", "Three periods, and a pin ends it.")
        him.say("You again.", 1.1)
        yield 1.1
        him.say("No hill this time.", 1.2)
        yield .7
        thor = self.thor
        yield self.until(lambda: thor.z < 1, .7)
        self.now = None
        far = abs(thor.x - 232)
        thor.flip = thor.x > 232
        for i in range(int(far / 13) + 1):
            thor.picture = "thor-runs%d" % (i % 8 + 1)
            thor.x += clamp(232 - thor.x, -13, 13)
            yield .05
        thor.picture, thor.flip = "thor-stands", False
        yield .15
        self.gone(him)
        self.waits_for_it = False
        won = [(yield from self.first_period())]
        won.append((yield from self.second_period()))
        won.append((yield from self.third_period()))
        won.append((yield from self.ten_seconds()))
        yield from self.the_pin(4 - sum(won))

    def yells(self, text, x=128):
        """Somebody he knows, out of the front row."""
        self.voice.x = x
        self.voice.say(text, 1.4)
        self.cheer(self.fans, .5)

    def decides(self, part, won, then):
        """The whistle, and a moment later, when what just happened is over, the referee says whose period it was."""
        self.whistle(.3)
        left, self.clock = int(self.clock or 0), None
        yield .5
        self.do("%s won the %s period%s" % ("You" if won else "He", part, "!" if won else "."), then)
        self.lifts("green" if won else "red")
        if won:
            self.parts += 1
            # whoever is done early gets something for every second that's left
            self.good((320, 104), 90 + 10 * left, "%d seconds left!" % left if left > 1 else None)
            self.cheer(self.fans, .6)
        yield 1.2

    def next_part(self, text, sub, yells, seconds):
        self.do(text, sub)
        self.whistle(.4)
        self.after(1.2, self.yells, yells)
        self.clock, self.late = seconds, False

    def first_period(self):
        fight = OnFeet(self, "purple-blond", ("high", "low", "high", "low"), self.thor.x)
        fight.did = {"takedown", "sprawl"}
        self.now = fight
        fight.one.x = fight.one.spot = 430
        self.next_part("1st period", "Dive at his legs. Jump when he dives.", "Get his legs!", 12)
        fight.go()
        while not self.late and self.now.good_ones() < 2:
            yield
        won = fight.good_ones() >= 2
        while fight.act in ("dive", "jump", "over", "down") or fight.hops or fight.one.act == "fly":
            yield
        fight.done = True
        fight.stop_moves()
        self.now = None
        one = fight.one
        self.room(one)
        yield from self.decides("1st", won, "In the 2nd one you start on the bottom.")
        one.act = "script"
        if one.does != "back":
            one.does, one.angle, one.z = None, 0, 0
        self.him = one
        return won

    def second_period(self):
        him = self.him
        ride = Ride(self, him)
        self.now = ride
        self.next_part("2nd period", "Hold the arrow you see until he flies off!", "Shake him off!", 12 + 2 * self.lost_rounds)
        while not ride.over and not (self.late and ride.act == "holds"):
            self.key_for(ride.right(), "Swing", True, ride.home + 112 * ride.wants, FLOOR - 64)
            yield
        self.key_for()
        self.now = None
        if not ride.over:
            # the period is over, so he gets off by himself
            self.whistle()
            ride.act, self.sail.wants = "off", 1
            self.thor.angle, self.thor.z, self.thor.flip = 0, 0, False
            self.after(.2, setattr, self.thor, "picture", "thor-stands")
            yield from him.gets_up(ride.home + 96, FLOOR, .42, 26)
            him.face = "west"
        yield from self.decides("2nd", ride.left <= 0, "In the 3rd one you start on top.")
        return ride.left <= 0

    def third_period(self):
        him, thor = self.him, self.thor
        him.does, him.face = None, "west" if him.x > thor.x else "east"
        thor.picture, thor.flip = "thor-stands", him.x < thor.x
        self.do("3rd period", "When you're under him, turn him over!")
        side = 1 if him.x > thor.x else -1
        thor.glide(320 - 28 * side, FLOOR, .4)
        yield him.glide(320 + 28 * side, FLOOR, .4)
        roll = Roll(self, him)
        self.now = roll
        self.next_part("3rd period", "When you're under him, turn him over!", "Keep him down!", 11)
        while not roll.over and not self.late:
            under = not roll.top() and abs(roll.to - roll.a) < .01
            self.key_for("space" if under else None, "Turn", True, roll.x, FLOOR - 92)
            yield
        self.key_for()
        self.now = None
        won = roll.over
        yield .25
        roll.ends()
        yield from self.decides("3rd", won, "Ten seconds are left.")
        return won

    def ten_seconds(self):
        """He pushes, he pulls, he pushes for real, and then a shadow flies over the whole sail."""
        him = self.him
        self.slowly = True
        tie = Tie(self, him, [(-1, .9), (1, .8), (-1, 1.3)])
        self.next_part("Ten seconds left", "Here he comes. Get ready to push!", "Now, %s!" % self.name, 10)
        self.now = tie
        tie.throws = 5
        while tie.act != "lies" and not (self.late and tie.act in ("push", "comes")):
            self.teaches(tie, "Ten seconds left")
            if tie.act == "flies":
                # nobody makes a sound
                tie.rate = .36
            yield
        self.key_for()
        tie.over, self.now, self.slowly = True, None, False
        self.clock = None
        if tie.act == "lies":
            self.fell_at = tie.to, tie.way
            self.parts += 1
            self.score += 60
            return True
        self.whistle()
        him.does = "rolls"
        him.turn(360, .5)
        x = clamp(320 + tie.x + 86, 150, 540)
        self.thor.picture, self.thor.angle = "thor-stands", 0
        yield him.toss(x, FLOOR, .5, 44)
        him.lie(x, 1)
        self.slam(him, 6)
        self.fell_at = x, 1
        return False

    def the_pin(self, ups):
        x, way = self.fell_at
        self.asks("Pin him!", "Hold him down and don't let go!")
        pin = self.now = Count(self, self.him, x, way, ups)
        while not pin.over:
            self.asks("Pin him!", "Let go, then hold him again!" if pin.let else "Hold him down and don't let go!")
            self.key_for("space", "Let go" if pin.let else "Hold", True, x, FLOOR - 78)
            yield
        self.key_for()
        self.now = None
        self.do()
        yield .35
        self.whistle(.4)
        yield from self.everybody(pin.won)

    def everybody(self, won):
        """The sail falls, and the whole dome is behind it, on their feet."""
        thor, him = self.thor, self.him
        self.round_ = 3
        self.bright = 1.0
        for row in self.stands:
            row.alpha = 1
        self.run(self.sail.falls())
        yield .3
        self.cheer([])                                 # nobody jumps yet, you only hear them
        self.shake(6, .5)
        self.jumping = self.run(self.jump_for_him())
        self.let_go()
        self.stands_up()
        thor.picture, thor.joint, thor.flip, thor.angle, thor.z = "thor-stands", "bottom", False, 0, 0
        thor.y, him.face = FLOOR, "west"
        # one of them to the left and the other one to the right, so they look at each other when they're up again
        middle = clamp(him.x, 200, 440)
        thor.toss(middle - 52, FLOOR, .3, 30)
        self.run(him.gets_up(middle + 52, FLOOR, .34, 34))
        # she's between them the whole time, and a step behind
        self.ref.glide(middle, BACK, .24)
        self.lifts("green" if won else "red", .9)
        if won:
            self.good((thor.x, FLOOR - 104), 100, "Pin!")
        else:
            self.float("Second in the state!", (320, 130), "good")
        self.burst("confetti", (320, 90), 50)
        yield .7
        him.does, him.z, him.angle, him.face = None, 0, 0, "west"
        self.spot.glide(720, 306, .8)
        # they shake hands before anything else
        self.do()
        self.ref.shows = None
        self.ref.glide(319, BACK, .4)
        self.ref.face = "south"
        thor.glide(290, FLOOR, .4)
        yield him.glide(348, FLOOR, .4)
        thor.picture, him.does = "thor-tie-1", "grabs"
        self.sound("tap")
        # his words come up on the outside, because the referee's face is right next to his
        voice = Actor(None, 388, FLOOR, z=60, joint="bottom", shadow=False)
        voice.say("You're the best one here." if won else "That was close!", 1.4)
        self.after(1.6, voice.remove)
        yield 1.1
        him.does = None
        yield from self.whose_arm(won)
        yield from self.podium(won)
        yield from self.banners(won)
        self.looks_at_all()
        yield .15
        self.finish("State champion!" if won else "Second in the state!", "%s, %s." % (many(self.takedowns, "takedown"), many(self.throws, "throw")))

    def looks_at_all(self):
        """At the end the view moves in on Thor, and from up there it would cut off the first banner. So a second one stands on the podium, and the view goes to where nobody sees the first."""
        thor = self.thor
        Actor(thor.picture, thor.x, thor.y, z=thor.z, face="south", joint="bottom", shadow=False)
        thor.alpha, thor.x, thor.y, thor.z = 0, 290, 186, 0

    def whose_arm(self, won):
        """She stands between them and lifts the winner's arm. She does it for Thor too, and his feet come off the mat."""
        thor, him, ref = self.thor, self.him, self.ref
        ref.stop()
        ref.shows, ref.angle, ref.z = None, 0, 0
        # she steps in between
        ref.glide(329, BACK, .4)
        thor.picture, thor.flip = "thor-stands", False
        thor.glide(284, FLOOR, .4)
        yield him.glide(374, FLOOR, .4)
        ref.glide(326, FLOOR - 1, .14)
        thor.picture, thor.face = "thor", "south"
        him.face = "south"
        self.steps_up = Actor("podium", 760, 290, joint="bottom", shadow=False)
        self.steps_up.glide(528, 290, 1.5)
        self.sound("slide")
        yield .15
        self.lifts("green" if won else "red", 1.7)
        ref.say("Winner by pin!" if won else "He wins on points!", 1.6)
        if won:
            thor.picture, thor.flip = "thor-champion", True
            yield thor.toss(284, FLOOR, .2, 12, z=14)
        self.burst("confetti", (320, 96), 40)
        self.cheer(None, 1.4)
        began = self.time
        while self.time - began < 1.4:
            if won:
                # he hangs there on one arm
                thor.angle = 5 * math.sin((self.time - began) * 11)
            yield
        thor.angle = 0
        if won:
            yield thor.toss(284, FLOOR, .16, 2)

    def podium(self, won):
        """All three run over and hop up. The winner goes first and right over the other one's head, so nobody comes up behind anybody."""
        thor, him, ref = self.thor, self.him, self.ref
        ref.shows = None
        self.run(self.she_leaves())
        first, second = (thor, him) if won else (him, thor)
        third = self.wrestler("blue-dark", 700, FLOOR, "west")
        third.glide(612, FLOOR, .5)
        yield .16
        him.face, thor.flip = "east", False
        for i in range(12):
            thor.picture = "thor-runs%d" % (i % 8 + 1)
            for one, to in ((him, 446), (thor, 372)):
                one.x += clamp(to - one.x, -17, 17)
            yield .06
        for one, x, z, y in ((third, 30, 46, 291.6), (first, -1, 81, 291), (second, -40, 74, 290.4)):
            if one is thor:
                thor.picture = "thor-runs3"
                self.after(.4, self.looks_out, won)
            elif one is second:
                one.face = "south"
            else:
                # he turns to the people as soon as he stands on it
                self.after(.44, setattr, one, "face", "south")
            one.toss(528 + x, y, .45, 78 if one is first else 40, z=z)
            self.sound("whoosh")
            yield .3
        yield .25
        self.looks_out(won)
        him.face = third.face = ref.face = "south"
        self.sound("trophy")
        first.thump(2)

    def looks_out(self, won):
        """Thor turns to the people."""
        thor = self.thor
        thor.picture, thor.flip, thor.face, thor.joint = "thor-champion" if won else "thor", False, "south", "bottom"

    def she_leaves(self):
        """One step back first, and then along behind them."""
        yield self.ref.glide(self.ref.x, BACK - 2, .1)
        self.ref.glide(150, FLOOR - 28, 1.2)

    def jump_for_him(self):
        while True:
            for row in self.stands + self.fans:
                row.hop(random.uniform(5, 11), .3)
                yield .09
            yield .1

    def hangs(self, name, x, top):
        """Something that hangs from the roof, in front of the people in the stands. Its upper edge is that high."""
        return Actor(name, x, 250, z=250 - top, layer="floor", joint="top", shadow=False)

    def comes_down(self, things, seconds=.7):
        """All of it together out of the roof, and it bounces a little on its ropes."""
        self.sound("rope")
        began, first = self.time, [one.z for one in things]
        while self.time - began < seconds:
            u = (self.time - began) / seconds
            for one, z in zip(things, first):
                one.z = z - 120 * (1 - (1 - u) ** 3 * math.cos(u * 7))
            yield
        for one, z in zip(things, first):
            one.z = z - 120

    def unrolls(self, cloth, name, words, seconds=.3):
        """It rolls down from its rod, and what's on it comes out line by line."""
        self.sound("cloth")
        for i in range(1, 8):
            cloth.picture = "%s-%d" % (name, i)
            if i in (3, 5, 7) and words:
                words.pop(0).alpha = 1
            yield seconds / 7
        for up in (3, 5, 3, 0, -1, 0):
            cloth.z = 250 - 24 + up
            yield .03

    def banners(self, won):
        """One for every title somebody from here has won. Then the hall gets dark, and the last one is new."""
        cloth = [self.hangs("teal-0", 41 + 60 * i, -96) for i in range(4)]
        yield from self.comes_down([self.hangs("pole_long", 131, -148)] + cloth)
        for one, (year, who) in zip(cloth, TITLES):
            words = [Words(text, one.x, y, size, "#fff0c8", alpha=0) for text, y, size in (("STATE", 55, 1), (year, 78, 2), (who, 89, 1))]
            self.run(self.unrolls(one, "teal", words))
            yield .34
        yield .3
        if won:
            yield from self.his_banner()
        else:
            self.cheer(None, 2)
            yield 1.8

    def his_banner(self):
        """Nobody makes a sound until it's down."""
        self.cancel(self.jumping)
        cloth = self.hangs("gold-0", 528, -96)
        self.run(self.comes_down([self.hangs("pole_short", 528, -148), cloth], .5))
        lights = [Actor(None, x, y, shines=much) for x, y, much in ((528, 60, 84), (528, 210, 104))]
        self.darkness = .66
        self.do("One more banner!", "This one is new. Let it down!")
        rolled = self.now = Rolled()
        began = self.time
        while not rolled.down and self.time - began < 2.8:
            self.key_for("space", "Let it down", True, 528, 116)
            yield .075
        self.key_for()
        self.do()
        self.now = None
        name = self.name
        words = [Words(text, 528, y, size, "#fff6d8", alpha=0) for text, y, size in (("STATE", 56, 1), (name, 81 if len(name) < 8 else 75, 2 if len(name) < 8 else 1), ("CHAMPION", 93, 1))]
        self.run(self.unrolls(cloth, "gold", words, .34))
        self.darkness = 0
        yield .3
        for one in lights:
            one.remove()
        self.freeze(.06)
        self.shake(6, .4)
        for x, y in ((528, 100), (320, 80), (112, 90)):
            self.burst("confetti", (x, y), 40)
        self.jumping = self.run(self.jump_for_him())
        self.cheer(None, 2.2)
        for i in range(3):
            self.thor.hop(18, .4)
            yield .7
            self.burst("confetti", (130 + 380 * (i % 2), 90), 24)


def many(n, what):
    return "%d %s%s" % (n, what, "" if n == 1 else "s")

