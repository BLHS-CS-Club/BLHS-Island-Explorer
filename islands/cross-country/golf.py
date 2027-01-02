"""The golf course where state is: where the trail goes, where the flags stand, and who else is out there."""
import math
import random

from minigame import Actor, clamp, pictures
from runners import GOLDS, OTHERS, OURS, REDS, THEIRS, Runner

MIDDLE, HALF, FLAT = 200, 28, 0.72                       # the middle of the trail, half of it, and how flat the ground looks
FOG, SUN, SLALOM, LAST, FINISH = 8060, 14900, 24490, 27190, 30840                # where every part of the race begins, and where it ends
BENDS = {"wide": (460, 58), "short": (300, 50), "long": (540, 60), "quick": (270, 48)}         # how long and how high
STRAIGHT = 280

pictures("state_trail.png", 544, 160, [kind + side for kind in ("trail_wide", "trail_short", "trail_long", "trail_quick", "trail_straight") for side in ("_up", "_down")], whole=True)
pictures("state_flags.png", 60, 126, ["flag_%s_%d" % (color, n) for color in ("red", "yellow", "blue") for n in range(4)], whole=True)
for color in ("red", "yellow", "blue"):
    pictures("state_glow_%s.png" % color, 230, 230, "glow_" + color, whole=True)
pictures("state_glow_sun.png", 520, 300, "glow_sun", whole=True)
pictures("state_fog.png", 900, 520, "fog_ring", whole=True)
for n in (1, 2):
    pictures("state_bank_%d.png" % n, 760, 110, "fog_bank_%d" % n, whole=True)


class Flag:
    """One flag on the inside of a bend. way is 1 when the trail goes up around it, and then he has to run over it, not under it."""

    def __init__(self, x, y, color, way):
        self.x, self.y, self.color, self.way = x, y, color, way
        self.swing = self.hit = self.flare = 0
        self.pole = self.light = None

    def show(self, game):
        self.pole = Actor("flag_%s_0" % self.color, self.x, self.y, tint=game.lamps, joint=(17, 124), shadow=False)
        self.light = Actor("glow_" + self.color, self.x + 6, 0, layer="screen", shadow=False)

    def hide(self):
        for thing in (self.pole, self.light):
            if thing:
                thing.remove()
        self.pole = self.light = None

    def move(self, game, dt, bright):
        """The cloth flies, and a pole that got hit swings until it's quiet again."""
        self.swing *= 1 - 2.6 * dt
        self.hit += dt
        self.pole.picture = "flag_%s_%d" % (self.color, int(game.time * 9 + self.x) % 4)
        self.pole.angle = self.swing * math.sin(self.hit * 17)
        self.light.x = self.x + 26 - game.camera
        self.light.y = self.y + 38
        self.flare = max(0, self.flare - 1.3 * dt)                      # the lantern flares up when somebody runs past right next to it, most of all in the dark
        big = self.flare * self.flare * max(0, bright - 0.3)
        near = clamp(1.4 - abs(self.x - game.thor.x) / 100, 0, 1)       # the light lies over everything, so next to it you couldn't see him or his key
        self.light.alpha = min(1, bright * (0.86 + 0.14 * math.sin(game.time * 5 + self.x)) + 0.6 * big) * (1 - 0.5 * near)
        self.light.scale = 1 + big
        self.light.y += 86 * big


class Trail:
    """The whole trail, one piece after the other. Only the pieces and flags that are close to the picture are really there."""

    def __init__(self):
        self.pieces, self.flags, self.out, self.near = [], [], [], []
        self.way = 1
        x = self.straight(-420, 4)
        for i in range(16):
            x = self.bend(x, "wide")
        for i in range(6):
            for kind in ("short", "short", "long"):
                x = self.bend(x, kind)
        for i in range(7):
            for n in range(3):
                x = self.bend(x, "quick")
            x = self.straight(x, 2)
        for i in range(10):                                             # the slalom, as quick as the trail gets
            x = self.bend(x, "quick")
        for n in range(12):                                             # blue is for straight on, so they stand on both sides
            way = 1 if n % 2 else -1
            self.flags.append(Flag(x + 150 + 290 * n, MIDDLE + way * (HALF + 2), "blue", way))
        self.straight(x, 17)
        self.first = self.coming = 0
        # which piece is where, in steps of 100, so nobody has to look through all of them
        self.find, n = [], 0
        for at in range(0, 33000, 100):
            while n < len(self.pieces) - 1 and self.pieces[n][0] + self.pieces[n][1] <= at:
                n += 1
            self.find.append(n)

    def straight(self, x, many):
        for n in range(many):
            self.pieces.append((x, STRAIGHT, 0, 0, "trail_straight_" + ("up" if n % 2 else "down")))
            x += STRAIGHT
        return x

    def bend(self, x, kind):
        long, high = BENDS[kind]
        way, self.way = self.way, -self.way
        self.pieces.append((x, long, high, way, "trail_%s_%s" % (kind, "up" if way > 0 else "down")))
        self.flags.append(Flag(x + long // 2, MIDDLE - way * (high - HALF - 2), "yellow" if way > 0 else "red", way))
        return x + long

    def middle(self, x):
        """Where the middle of the trail is."""
        n = self.find[int(clamp(x, 0, 32900)) // 100]
        start, long, high, way, look = self.pieces[n]
        if x >= start + long and n < len(self.pieces) - 1:
            start, long, high, way, look = self.pieces[n + 1]
        if not way or x < start:
            return MIDDLE
        return MIDDLE - way * high * math.sin((x - start) / long * math.pi)

    def bend_at(self, x):
        """1 where the trail goes up around a flag, -1 where it goes down around one, and 0 where it's straight."""
        n = self.find[int(clamp(x, 0, 32900)) // 100]
        if x >= self.pieces[n][0] + self.pieces[n][1] and n < len(self.pieces) - 1:
            n += 1
        return self.pieces[n][3]

    def show(self, game, dt, bright, color):
        """Puts down what comes into the picture and takes away what's gone."""
        left, right = game.camera - 80, game.camera + 760
        for one in self.out[:]:
            if one[0][0] + one[0][1] < left:
                one[1].remove()
                self.out.remove(one)
        while self.first < len(self.pieces) and self.pieces[self.first][0] < right:
            start, long, high, way, look = piece = self.pieces[self.first]
            foot = MIDDLE + 42 + (high if way < 0 else 0)
            self.out.append((piece, Actor(look, start + long / 2, 8, z=8 - foot, layer="floor", shadow=False, tint=color)))
            self.first += 1
        while self.coming < len(self.flags) and self.flags[self.coming].x < right:
            self.flags[self.coming].show(game)
            self.near.append(self.flags[self.coming])
            self.coming += 1
        while self.near and self.near[0].x < left - 40:
            self.near.pop(0).hide()
        for flag in self.near:
            flag.move(game, dt, bright)
        if game.new_light:
            for piece, actor in self.out:
                actor.tint = color
            for flag in self.near:
                flag.pole.tint = game.lamps


class Pack:
    """Everybody else. They run down the middle and swing out in every bend, so there is always room next to the flag."""

    def __init__(self, game):
        self.game, self.all = game, []
        self.looks = []
        self.next = 0

    def deal(self):
        """The next look, like from a pile of cards, so there are never two of the same next to each other."""
        if not self.looks:
            self.looks = [who for some in (OTHERS, REDS, GOLDS, THEIRS, OURS[1:3]) for who in some]
            for i in range(len(self.looks)):
                j = random.randrange(len(self.looks))
                self.looks[i], self.looks[j] = self.looks[j], self.looks[i]
        return self.looks.pop()

    def add(self, far, lane, speed, fast=0):
        """fast is how much too fast she starts."""
        one = Runner(self.deal(), far, lane, speed=0)
        one.pace, one.fast, one.bumped, one.own, one.aside, one.sinks = speed, fast, 0, None, 0, 0
        one.x, one.y = far, self.game.trail.middle(far) + lane
        self.all.append(one)
        return one

    def run(self, dt, color):
        game, him = self.game, self.game.thor
        for one in self.all[:]:
            if one.sinks:
                one.y, one.z, one.sinks, one.shadow = one.y + one.sinks, 0, 0, True
            if game.new_light or not one.tint:
                one.tint = color
            if one.own:                                                 # somebody in a hurry to a golf flag
                continue
            one.fast = max(0, one.fast - 22 * dt)
            one.bumped = max(0, one.bumped - dt)
            much = (one.pace + one.fast) * dt * (0.5 if one.bumped else 1)
            one.far += much
            one.legs(much)
            way = game.trail.bend_at(one.far)
            middle = game.trail.middle(one.far)
            goes, gap = middle + one.lane - way * 9, one.far - him.x
            if him.x > LAST:                                            # on the last straight they only make a bit of room
                if 0 < gap < 80 and abs(one.y - him.y) < 17:
                    one.aside += ((22 if one.y > him.y else -22) - one.aside) * min(1, dt * 5)
                else:
                    one.aside *= 1 - min(1, dt * 1.5)
            elif -46 < gap < 130 and him.y - 12 < goes < him.y + 46:    # before that nobody runs where he'd be hidden: they hear him, and go to the edge
                edge = middle + HALF + 16
                goes = min(edge, him.y + 46) if edge - him.y > 38 else him.y - 26
                one.aside += (goes - (middle + one.lane - way * 9) - one.aside) * min(1, dt * 7)
            else:
                one.aside *= 1 - min(1, dt * 1.5)
            one.x = one.far
            one.y += (middle + one.lane + one.aside - way * 9 - one.y) * min(1, dt * 6)
            low = one.y - him.y
            if abs(one.x - him.x) < 46 and -1 < low < 60:                            # she runs closer to us, but he's in front of her in the picture, so nobody hides him
                one.sinks, one.shadow = low + 1, False
                one.y, one.z = him.y - 1, -one.sinks
            if one.far < game.camera - 70 or one.far > game.camera + 2600:
                one.remove()
                self.all.remove(one)

    def fill(self, dt, many):
        """There are always some more in front of him, in small groups."""
        game = self.game
        if not many:
            self.next = game.thor.x + 300
        ahead = [one.far for one in self.all if one.far > game.camera + 560]
        if game.thor.x > self.next and len(ahead) < many:
            far = game.camera + 700
            for n in range(random.randint(1, many)):
                self.add(far, (-13, 9, -2, 15)[n % 4] + random.uniform(-3, 3), random.uniform(222, 256))
                far += random.randint(34, 60)
            self.next = game.thor.x + random.randint(640, 1080)


class Scenery:
    """What stands next to the trail, sorted from the start to the finish. It's only there while it's close to the picture."""

    def __init__(self, game):
        self.game, self.list, self.out, self.first = game, [], [], 0

    def put(self, x, y, look, **more):
        self.list.append((x, y, look, more))

    def ready(self):
        self.list.sort(key=lambda one: one[0])

    def show(self, color):
        left, right = self.game.camera - 150, self.game.camera + 790
        while self.first < len(self.list) and self.list[self.first][0] < right:
            x, y, look, more = self.list[self.first]
            self.first += 1
            if x > left:
                one = Actor(look, x, y, **more)
                self.out.append(one)
                self.dye(one, color)
                if more.get("glows"):                                   # a lantern in the grass
                    one.light = Actor("glow_yellow", x, y + 1, z=-86, alpha=0.5, shadow=False, layer="air", scale=0.8)
        for one in self.out[:] if self.game.new_light else self.out[self.game.beat % 4::4]:          # nobody's in a hurry to leave
            if one.x < left or one.gone:
                if getattr(one, "light", None):
                    one.light.remove()
                one.remove()
                self.out.remove(one)
            elif self.game.new_light:
                self.dye(one, color)

    def dye(self, one, color):
        """What stands right in front of us is nearly black, and a lantern has a light of its own."""
        one.tint = self.game.lamps if getattr(one, "glows", False) else self.game.dark if getattr(one, "front", False) else color
